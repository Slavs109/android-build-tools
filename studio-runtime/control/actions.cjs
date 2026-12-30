'use strict'
const fs=require('node:fs'), path=require('node:path'), crypto=require('node:crypto')
const {execFileSync,spawn}=require('node:child_process')
const root=path.resolve(process.env.STUDIO_ROOT||'C:/GameStudio')
const at=(...p)=>path.join(root,...p)
const S=require('./agents/store.cjs')
const repo=at('Repositories','Sodoku')
const branch='puzzle-arcade', commit='8ad0a8e14d22f2401b114bd66792147d64d25cb2'
// Local approval includes exact checkout line endings. Change these only after code review.
const namesHash='163616f175715030a3890c204385950a14ea9a5e4075c14c2faee6338bef1f80'
const contentHash='8dbaf3aefa9efbafd5f4f212f87b44ff947d4467642172a742e2d7f472af3f55'
const nonce=crypto.randomBytes(32).toString('hex')
const git='C:/Program Files/Git/cmd/git.exe'
const now=()=>new Date().toISOString()
const agents=['Codex','Claude','Any']
const stages=['Queued','Working','Blocked','Review','Done']
let current=null,last=null

const readQueue=S.readTasks,writeJson=S.write
function projects(){
 return fs.readdirSync(at('Repositories'),{withFileTypes:true})
  .filter(d=>d.isDirectory()&&/^[\w.-]+$/.test(d.name)&&fs.existsSync(at('Repositories',d.name,'.git')))
  .map(d=>d.name).sort()
}
function state(){
 return {nonce,branch,commit,agents,stages,projects:projects(),tasks:readQueue(),current,last}
}
const exact=(x,fields)=>Object.keys(x).sort().join(' ')===fields && Object.keys(x).length===fields.split(' ').length
const safeText=s=>typeof s==='string'&&s.trim()&&s.length<=600&&!/[\x00-\x1f]|gh[pousr]_|github_pat_|sk-[\w-]{12,}|bearer\s|(?:password|secret|token)\s*[:=]/i.test(s)
function task(data,remote){return S.update(tasks=>change(tasks,data,remote))}
function change(tasks,data,remote){
 if(!agents.includes(data.agent))return false
 if(data.action==='create'&&exact(data,'action agent project title')&&projects().includes(data.project)&&safeText(data.title)){
  tasks.unshift({id:crypto.randomUUID(),title:data.title.trim(),project:data.project,agent:data.agent,stage:'Queued',updated:now(),version:1,history:[]})
 }else if(data.action==='assign'&&!remote&&exact(data,'accept action agent priority project role title')&&projects().includes(data.project)&&safeText(data.title)&&safeText(data.accept)&&(data.role===''||/^[a-z-]{3,40}$/.test(data.role))&&[1,3,5,7].includes(data.priority)){
  // Starts an agent on this computer, so it is accepted from this computer only.
  tasks.unshift(require('./agents/dispatcher.cjs').create({...data,auto:true}))
 }else if(data.action==='update'&&exact(data,'action agent id note stage version')&&stages.includes(data.stage)){
  const item=tasks.find(t=>t.id===data.id)
  if(!item||item.version!==data.version||!(safeText(data.note)||(data.note===''&&['Queued','Working'].includes(data.stage))))return false
  if(item.auto&&remote&&data.stage==='Queued')return false
  S.owner(item,{agent:data.agent,stage:data.stage},data.note.trim())
 }else return false
 return true
}

function environment(){
 const env={}
 for(const key of ['SystemRoot','WINDIR','TEMP','TMP','USERPROFILE','APPDATA','LOCALAPPDATA','ProgramData','ProgramFiles','ProgramFiles(x86)','JAVA_HOME','ANDROID_HOME','COMSPEC','PATHEXT','HOMEDRIVE','HOMEPATH','USERNAME']){
  if(process.env[key])env[key]=process.env[key]
 }
 env.PATH=[path.dirname(process.execPath),path.dirname(git),path.join(env.SystemRoot,'System32'),path.join(env.JAVA_HOME,'bin')].join(';')
 env.GIT_NO_LAZY_FETCH='1'
 env.GIT_TERMINAL_PROMPT='0'
 env.GIT_CONFIG_NOSYSTEM='1'
 env.GIT_CONFIG_GLOBAL='NUL'
 env.GIT_NO_REPLACE_OBJECTS='1'
 return env
}
function snapshot(env,dir){
 const query=(...args)=>execFileSync(git,['-C',repo,...args],{env,windowsHide:true,timeout:5000,stdio:['ignore','pipe','ignore']})
 if(query('symbolic-ref','HEAD').toString().trim()!=='refs/heads/'+branch||query('rev-parse','HEAD').toString().trim()!==commit)throw Error('revision')
 const list=query('ls-tree','-rz','--name-only',commit)
 if(crypto.hash('sha256',list)!==namesHash)throw Error('paths')
 const digest=crypto.createHash('sha256')
 for(const file of list.toString().split('\0').filter(Boolean)){
  const src=path.join(repo,file),out=path.join(dir,file)
  if(!fs.lstatSync(src).isFile()||fs.realpathSync.native(src).toLowerCase()!==src.toLowerCase()||fs.statSync(src).size>8388608)throw Error('file')
  const bytes=fs.readFileSync(src)
  digest.update(crypto.hash('sha256',bytes))
  fs.mkdirSync(path.dirname(out),{recursive:true})
  fs.writeFileSync(out,bytes,{flag:'wx'})
 }
 if(digest.digest('hex')!==contentHash)throw Error('content')
}
function execute(cmd,args,cwd,env,log){
 return new Promise((resolve,reject)=>{
  const fd=fs.openSync(log,'a')
  try {
   const child=spawn(cmd,args,{cwd,env,windowsHide:true,stdio:['ignore',fd,fd]})
   child.once('error',reject)
   child.once('close',code=>code===0?resolve():reject(Error('exit')))
  }finally{fs.closeSync(fd)}
 })
}
async function run(job){
 const {id,action}=job,log=at('Logs',id+'.log'),report=at('Logs',id+'.json')
 let message='Could not verify the approved local branch, commit and tracked files.'
 try {
  writeJson(report,job)
  const env=environment(),dir=fs.mkdtempSync(at('Cache','job-'))
  job.snapshot=path.basename(dir)
  snapshot(env,dir)
  fs.writeFileSync(log,'Verified '+commit+' in Cache/'+job.snapshot+'\n',{flag:'wx'})
  message='Local job failed. Review Logs/'+id+'.log and its evidence.'
  if(action==='android'){
   const launcher=at('Tools','gradle-8.9','lib','gradle-launcher-8.9.jar')
   await execute(path.join(env.JAVA_HOME,'bin','java.exe'),['-cp',launcher,'org.gradle.launcher.GradleMain','--offline','--no-daemon','--max-workers=2','testDebugUnitTest','lintDebug','assembleDebug'],dir,env,log)
   const apk=path.join(dir,'app/build/outputs/apk/debug/PuzzleArcade-2.0.1-preview.apk')
   fs.copyFileSync(apk,at('Builds',id+'-debug-preview.apk'),fs.constants.COPYFILE_EXCL)
  }
  if(action==='qa')await execute(process.execPath,['tests/local-qa.cjs',at('Logs',id)],dir,env,log)
  job.signals=fs.readFileSync(log,'utf8').split(/\r?\n/).flatMap((s,i)=>/NO-SOURCE|deprecated|^ERROR|^FAILURE:|^Warning:/i.test(s)?[i+1]:[])
  job.status='passed'
 }catch{
  job.status='failed'
  job.error=message
  try{fs.appendFileSync(log,'\n'+message+'\n')}catch{}
 }finally{
  job.finished=now()
  try{writeJson(report,job)}catch{job.status='failed';job.error='Cannot save build report.'}
  current=null
  last=job
 }
}
function handle(req,res,url){
 if((url?.pathname||url||req.url)!=='/actions')return false
 const reply=(code,data)=>res.writeHead(code,{'Content-Type':'application/json','Cache-Control':'no-store'}).end(JSON.stringify(data))
 if(req.method==='GET'){
  try{reply(200,state())}catch{reply(503,{error:'Queue unavailable'})}
  return true
 }
 if(req.method!=='POST'||req.headers['x-studio-nonce']!==nonce||!/^application\/json(?:;|$)/i.test(req.headers['content-type']||'')){
  reply(403,{error:'Refresh the dashboard before continuing.'})
  return true
 }
 let body='',size=0
 req.setEncoding('utf8')
 req.on('data',chunk=>{size+=Buffer.byteLength(chunk);if(size<=4096)body+=chunk})
 req.on('end',()=>{
  if(size>4096)return reply(413,{error:'Request too large.'})
  let data
  try{data=JSON.parse(body)}catch{}
  if(!data||typeof data.action!=='string')return reply(400,{error:'Invalid request.'})
  try{
   if(['android','qa','check'].includes(data.action)&&exact(data,'action')){
    if(current)return reply(409,{error:'Another job is running.'})
    const date=now(),action=data.action,id='Sodoku-'+date.replace(/\D/g,'')+'-'+action
    current={date,id,action,branch,commit,project:'Sodoku',status:'running'}
    reply(202,{id})
    setImmediate(run,current)
   }else if(data.action==='mode'&&exact(data,'action mode')&&S.modes.includes(data.mode)){
    S.setMode(data.mode,req.phoneIP?'phone':'dashboard');S.event('control','Mode set to '+data.mode);reply(200,{saved:true})
   }else if(task(data,!!req.phoneIP))reply(200,{saved:true})
   else reply(400,{error:'Invalid or stale request. Refresh and check task details. Omit credentials.'})
  }catch{reply(503,{error:'Local task storage unavailable.'})}
 })
 return true
}
module.exports={handle}
