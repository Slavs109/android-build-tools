// Deterministic local evidence and checkpoint collection. No external requests.
const fs=require('node:fs'),path=require('node:path'),os=require('node:os')
const {execFileSync}=require('node:child_process')
const root=process.env.STUDIO_ROOT||'C:/GameStudio'
const at=(...p)=>path.join(root,...p)
const read=f=>{try{return JSON.parse(fs.readFileSync(at('Logs',f),'utf8').replace(/^\uFEFF/,''))}catch{return null}}
const write=(name,data)=>{
 const dest=at('Logs',name),tmp=dest+'.tmp'
 fs.writeFileSync(tmp,JSON.stringify(data,null,2))
 fs.renameSync(tmp,dest)
}
const runs=fs.readdirSync(at('Logs')).filter(f=>/^[\w.-]+-\d{8}-?\d{9}-[a-z]+\.json$/.test(f)).map(read).filter(Boolean).sort((a,b)=>b.date.localeCompare(a.date))
const last=read('checkpoint.json')
const summary={updated:new Date().toISOString(),availableMiB:Math.round(os.freemem()/1048576),latest:{},open:[],device:'offline',capture:last?.capture||null}
for(const r of runs){
 const key=r.project+'/'+r.action
 if(Object.hasOwn(summary.latest,key))continue
 summary.latest[key]={id:r.id,commit:r.commit,status:r.status,signals:r.signals||[]}
 if(['failed','interrupted','running'].includes(r.status)||r.signals?.length)summary.open.push(key+' · '+r.status+(r.signals?.length?' · inspect log lines '+r.signals.slice(0,8).join(', '):''))
}
summary.tasks=(read('development-tasks.json')||[]).filter(t=>t.stage!=='Done').map(t=>({id:t.id,stage:t.stage,agent:t.agent,version:t.version}))
const adb=path.join(process.env.ANDROID_HOME||at('SDK'),'platform-tools','adb.exe')
function call(...args){return execFileSync(adb,args,{windowsHide:true,timeout:12000,maxBuffer:8388608,stdio:['ignore','pipe','ignore']})}
try{
 const serial=['-s','emulator-5554']
 if(/^emulator-5554\s+device/m.test(call('devices'))&&String(call(...serial,'emu','avd','name')).split(/\s/)[0]==='Studio_API35'){
  summary.device='Studio_API35 connected'
  const focus=()=>String(call(...serial,'shell','dumpsys','window')).match(/mCurrentFocus=.*?\s(com\.example\.sudoku(?:\.studioqa)?)\//)?.[1]
  const pkg=focus()
  if(pkg){
   summary.device=pkg
   const memory=String(call(...serial,'shell','dumpsys','meminfo',pkg))
   summary.pssKiB=Number(memory.match(/TOTAL PSS:\s*(\d+)/)?.[1])||null
   const frames=String(call(...serial,'shell','dumpsys','gfxinfo',pkg))
   summary.jank=frames.match(/Janky frames: (.*)/)?.[1]
   summary.p95=frames.match(/95th percentile: (.*)/)?.[1]
   // Automatic captures only for the disposable QA package during a studio device run.
   if(pkg.endsWith('.studioqa')&&summary.latest['Sodoku/device']?.status==='running'&&
      (!last?.capture||Date.now()-Date.parse(last.capture)>180000)){
    const bytes=call(...serial,'exec-out','screencap','-p')
    if(focus()===pkg&&bytes.readUInt32BE(0)===0x89504e47){
     fs.writeFileSync(at('Previews','auto-studioqa.png'),bytes)
     summary.capture=summary.updated
    }
   }
  }
 }
}catch{summary.device='unavailable'}
if(process.platform==='win32')try{
 const out=execFileSync('powershell.exe',['-NoProfile','-NonInteractive','-Command',"((Get-Counter '\\GPU Engine(*engtype_3D)\\Utilization Percentage' -ErrorAction Stop).CounterSamples | Measure-Object CookedValue -Sum).Sum"],{windowsHide:true,timeout:20000,encoding:'utf8',stdio:['ignore','pipe','ignore']})
 const n=parseFloat(out);if(Number.isFinite(n))summary.gpu=Math.min(100,Math.round(n))
}catch{}
write('checkpoint.json',summary)