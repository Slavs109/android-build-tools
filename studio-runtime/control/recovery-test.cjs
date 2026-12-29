// Local fixtures only. No real Gradle crash, service termination or network.
const assert=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path')
const {spawnSync}=require('node:child_process'),{EventEmitter}=require('node:events'),vm=require('node:vm')
const root=fs.mkdtempSync(path.join(os.tmpdir(),'studio-recovery-'))
const local=path.join(root,'Repositories','Fixture'),origin=path.join(root,'origin')
fs.mkdirSync(path.join(root,'Logs'))
fs.mkdirSync(path.dirname(local))
function command(cmd,args,ok=true,env=process.env){
 const r=spawnSync(cmd,args,{cwd:root,windowsHide:true,encoding:'utf8',env,timeout:30000})
 if(r.error)throw r.error
 assert.equal(r.status===0,ok,r.stderr+r.stdout)
 return r.stdout.trim()
}
const git=(dir,...args)=>command('git',['-C',dir,'-c','user.name=Fixture','-c','user.email=fixture@localhost',...args])
command('git',['init','-b','qa',origin])
git(origin,'commit','--allow-empty','-m','base')
command('git',['clone',origin,local])
const run=(name,ok,env)=>command('powershell.exe',['-NoProfile','-ExecutionPolicy','RemoteSigned','-File',path.join(__dirname,'studio.ps1'),name,'-Root',root,'-Project','Fixture'],ok,env)
git(origin,'commit','--allow-empty','-m','fast-forward')
run('sync',true)
assert.equal(git(local,'rev-parse','HEAD'),git(origin,'rev-parse','HEAD'))
git(local,'commit','--allow-empty','-m','local')
git(origin,'commit','--allow-empty','-m','remote')
const head=git(local,'rev-parse','HEAD')
run('sync',false)
assert.equal(git(local,'rev-parse','HEAD'),head)
console.log('PASS local fast-forward and divergence refusal')
const mock=path.join(root,'gradle.cmd')
fs.writeFileSync(mock,'@echo off\r\necho %* >> "%~dp0calls.txt"\r\nif "%1"=="--no-daemon" exit /b 0\r\necho Gradle daemon disappeared\r\nexit /b 1\r\n')
const env={...process.env}
const key=Object.keys(env).find(k=>k.toLowerCase()==='path')
env[key]=root+';'+env[key]
run('android',true,env)
const calls=fs.readFileSync(path.join(root,'calls.txt'),'utf8').trim().split(/\r?\n/)
assert.equal(calls.length,2)
assert.match(calls[1],/^--no-daemon --max-workers=1/)
console.log('PASS simulated Gradle daemon loss retried once with one worker')
let child,exited=false,delay,again
const fixture={__dirname,require:id=>id==='node:child_process'?{spawn(){
 child=new EventEmitter();child.pid=7;child.stderr=new EventEmitter()
 child.kill=()=>{child.stopped=true;child.emit('close')}
 return child
}}:require(id),process:{env:{STUDIO_ROOT:root},execPath:process.execPath,exit(){exited=true;throw Error('fixture exit')}},
 AbortSignal,fetch:async()=>{throw Error('timeout')},setInterval(){},setTimeout(fn,ms){if(fn.name==='launch'){again=fn;delay=ms}}}
vm.runInNewContext(fs.readFileSync(path.join(__dirname,'service.cjs'),'utf8'),fixture)
;(async()=>{
 for(let i=0;i<4;i++){
  await fixture.probe();await fixture.probe()
  assert.ok(!child.stopped)
  try{await fixture.probe()}catch(e){if(i!==3||!exited)throw e}
  assert.ok(child.stopped)
  if(i<3){assert.equal(delay,2000*2**i);again()}
 }
 assert.ok(exited)
 assert.equal(JSON.parse(fs.readFileSync(path.join(root,'Logs','controller-health.json'))).state,'manual review')
 console.log('PASS simulated unresponsive server, 3 missed probes, exponential restart delay and fourth-exit stop')
})().catch(e=>{console.error(e);process.exitCode=1})