'use strict'
// Runs one agent or local job and records the result on disk. Detached, so a dispatcher restart loses nothing.
const fs=require('node:fs'),path=require('node:path'),{spawn}=require('node:child_process')
const S=require('./store.cjs'),P=require('./providers.cjs'),G=require('./gitwork.cjs')
const dir=process.argv[2],spec=S.json(path.join(dir,'run.json'))
const file=n=>path.join(dir,n)
let child,last=Date.now()
const beat=()=>{try{S.write(file('heartbeat.json'),{pid:process.pid,child:child?.pid||null,at:S.now(),output:new Date(last).toISOString()})}catch{}}
function execute(cmd,args,{input,log,line,idle,max,cwd}){
 return new Promise(resolve=>{
  const began=Date.now();let ended='',buf='',settled=false,awake=0,quiet=0,check=began
  last=began
  child=spawn(cmd,args,{cwd,env:P.env(),windowsHide:true,stdio:['pipe','pipe','pipe']})
  beat()
  const out=fs.createWriteStream(log,{flags:'a'})
  const stop=why=>{if(!ended){ended=why;P.kill(child.pid)}}
  const watch=setInterval(()=>{
   // Count at most a few seconds per check, so a sleeping laptop is not mistaken for a stalled agent.
   const step=Math.min(Date.now()-check,4000);check=Date.now()
   awake+=step;quiet=check-last<step+500?0:quiet+step
   if(fs.existsSync(file('cancel')))stop('cancelled')
   else if(awake>max)stop('timeout')
   else if(quiet>idle)stop('stalled')
  },2000)
  const done=code=>{if(settled)return;settled=true;clearInterval(watch);if(buf&&line)line(buf);child=null;out.end(()=>resolve({code,ended,seconds:Math.round((Date.now()-began)/1000)}))}
  child.stdin.on('error',()=>{});child.stdin.end(input||'')
  child.stdout.setEncoding('utf8')
  child.stdout.on('data',d=>{
   last=Date.now();out.write(S.redact(d))
   if(!line)return
   buf+=d;let i
   while((i=buf.indexOf('\n'))>=0){if(line(buf.slice(0,i))==='stop')stop('limit');buf=buf.slice(i+1)}
  })
  child.stderr.on('data',d=>{last=Date.now();out.write(S.redact(d))})
  child.on('error',e=>{out.write('\n'+e.message);done(-1)})
  child.on('close',done)
 })
}
const minutes=n=>n*60000
async function verify(){
 if(!spec.verify)return null
 const args=spec.verify.map(a=>a.replace('{out}',file('evidence')))
 const r=await execute(args[0]==='node'?process.execPath:args[0],args.slice(1),{cwd:spec.tree,log:file('verify.log'),idle:minutes(spec.verifyMinutes),max:minutes(spec.verifyMinutes)})
 return {passed:r.code===0&&!r.ended,command:spec.verify.join(' '),seconds:r.seconds,ended:r.ended||undefined}
}
async function main(){
 if(fs.existsSync(file('reaped')))return // given up on before it could start
 beat();const timer=setInterval(beat,5000)
 const result={outcome:'error',provider:spec.provider,started:S.now()}
 try{
  if(spec.kind==='job'){
   spec.verify=spec.command
   result.verify=await verify()
   result.outcome=result.verify.ended==='cancelled'?'cancelled':result.verify.passed?'completed':'failed'
  }else{
   const a=P.adapters[spec.provider],cmd=a.locate()
   if(!cmd)throw Error(a.label+' is not installed')
   const r={}
   const end=await execute(cmd[0],[...cmd.slice(1),...a.launch({...spec,dir:spec.tree})],{cwd:spec.tree,input:fs.readFileSync(file('prompt.md'),'utf8'),log:file('events.jsonl'),idle:minutes(spec.idleMinutes),max:minutes(spec.maxMinutes),
    line:l=>{let e;try{e=JSON.parse(l)}catch{return}a.parse(e,r);if(r.overage)return 'stop'}})
   Object.assign(result,{code:end.code,seconds:end.seconds,session:r.session,usage:r.usage,allowance:r.allowance,resetsAt:r.resetsAt,overage:r.overage,error:r.error,message:S.redact(r.message).slice(0,6000)})
   result.outcome=r.limit?'limit':end.ended?end.ended:end.code===0&&r.finished!==false?'completed':'failed'
   if(spec.mode==='write'){
    const c=G.checkpoint(spec.tree,(result.outcome==='completed'?'':'Checkpoint ('+result.outcome+'): ')+spec.title.slice(0,140)+'\n\nStudio-Task: '+spec.task+'\nStudio-Agent: '+a.label)
    Object.assign(result,{commit:c.commit,files:c.files?.length})
    if(c.error){result.outcome=result.outcome==='completed'?'failed':result.outcome;result.error=c.error}
    else result.changed=G.git(spec.tree,'rev-parse','HEAD')!==spec.base
    if(result.outcome==='completed'&&result.changed)result.verify=await verify()
   }
  }
 }catch(e){result.error=S.redact(e.message).slice(0,600)}
 clearInterval(timer)
 result.finished=S.now()
 S.write(file('result.json'),result)
}
main()
