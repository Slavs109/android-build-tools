'use strict'
// Shared state for the dashboard, dispatcher, runners and CLI. Every queue write takes the same file lock.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
const root=path.resolve(process.env.STUDIO_ROOT||'C:/GameStudio')
const at=(...p)=>path.join(root,...p)
const logs=(...p)=>at('Logs',...p)
const queue=logs('development-tasks.json')
const now=()=>new Date().toISOString()
const sleep=ms=>Atomics.wait(new Int32Array(new SharedArrayBuffer(4)),0,0,ms)
const parse=f=>JSON.parse(fs.readFileSync(f,'utf8').replace(/^\uFEFF/,''))
const json=(f,fallback=null)=>{try{return parse(f)}catch{return fallback}}
function write(file,data){
 fs.mkdirSync(path.dirname(file),{recursive:true})
 const tmp=file+'.'+crypto.randomUUID()
 fs.writeFileSync(tmp,typeof data==='string'?data:JSON.stringify(data,null,2))
 // Windows refuses a rename while a reader has the destination open.
 for(let i=0;;i++){
  try{return fs.renameSync(tmp,file)}
  catch(e){if(i>40||!['EPERM','EBUSY','EACCES'].includes(e.code)){fs.rmSync(tmp,{force:true});throw e}sleep(25)}
 }
}
function locked(fn){
 const lock=queue+'.lock'
 fs.mkdirSync(path.dirname(lock),{recursive:true})
 for(let i=0;;i++){
  try{fs.closeSync(fs.openSync(lock,'wx'));break}
  catch(e){
   if(!['EEXIST','EPERM'].includes(e.code)||i>400)throw e
   // Sections last milliseconds, so an old lock belongs to a dead process.
   try{if(Date.now()-fs.statSync(lock).mtimeMs>10000)fs.rmSync(lock,{force:true})}catch{}
   sleep(25)
  }
 }
 try{return fn()}finally{fs.rmSync(lock,{force:true})}
}
function readTasks(){
 if(!fs.existsSync(queue))return []
 try{return parse(queue)}catch{return parse(queue+'.bak')} // both unreadable: fail loudly, never start empty
}
function update(fn){
 return locked(()=>{
  const tasks=readTasks(),result=fn(tasks)
  if(result===false)return false
  if(fs.existsSync(queue)&&json(queue))fs.copyFileSync(queue,queue+'.bak')
  write(queue,tasks)
  return result
 })
}
function move(t,changes,note){
 t.history=t.history||[]
 t.history.push({agent:t.agent,stage:t.stage,updated:t.updated,note:t.note||''})
 if(t.history.length>60)t.history.splice(0,t.history.length-60)
 Object.assign(t,changes,{updated:now(),version:(t.version||1)+1,note:String(note||'').slice(0,600)})
}
// An owner's decision always wins: stop the run, clear the hold and start a fresh set of attempts.
function owner(t,changes,note){
 if(t.run)try{fs.writeFileSync(logs('agent-runs',t.run,'cancel'),'owner')}catch{}
 move(t,{...changes,...(t.auto?{run:null,worker:null,needs:changes.stage==='Queued'?null:t.needs,failedReset:(t.failed||[]).length,reviewTries:0,interruptions:0}:{})},note)
}
const defaults={
 maxAgents:2,perProvider:1,minFreeMiB:2500,minFreeDiskGiB:15,maxCpu:92,tickSeconds:15,
 idleMinutes:15,maxMinutes:60,verifyMinutes:20,maxAttempts:3,maxInterruptions:5,autoReview:true,
 // Stop starting work at this percentage of each allowance window; the rest stays with the owner.
 reserve:{codex:{five_hour:90,weekly:90},claude:{five_hour:80,weekly:90}},
 schedule:null,models:{},verify:{},jobs:{}
}
const config=()=>({...defaults,...json(at('studio-config.json'),{})})
const modes=['running','paused','stopped']
const control=()=>{const c=json(logs('studio-control.json'),{});return {mode:modes.includes(c.mode)?c.mode:'paused',by:c.by||'default',at:c.at||null}}
function setMode(mode,by){
 if(!modes.includes(mode))throw Error('mode')
 write(logs('studio-control.json'),{mode,by,at:now()})
}
function event(kind,message,extra={}){
 const file=logs('agent-events.jsonl')
 fs.mkdirSync(logs(),{recursive:true})
 try{if(fs.statSync(file).size>2097152)fs.renameSync(file,file+'.old')}catch{}
 fs.appendFileSync(file,JSON.stringify({at:now(),kind,message:String(message).slice(0,600),...extra})+'\n')
}
function events(count=40){
 try{return fs.readFileSync(logs('agent-events.jsonl'),'utf8').trim().split('\n').slice(-count).map(l=>{try{return JSON.parse(l)}catch{return null}}).filter(Boolean).reverse()}catch{return []}
}
const secret=/gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|\bsk-[\w-]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----|\bAIza[\w-]{30,}/
const redact=s=>String(s??'').replace(new RegExp(secret,'g'),'[redacted]')
const pipe=name=>'\\\\.\\pipe\\slavs109-'+name+'-'+crypto.createHash('sha256').update(root.toLowerCase()).digest('hex').slice(0,12)
module.exports={root,at,logs,now,sleep,json,write,readTasks,update,move,owner,config,modes,control,setMode,event,events,secret,redact,pipe}
