'use strict'
// Fault tests in a disposable workspace. Real git, worktrees, runner processes and parsers. No model calls, network or live state.
const assert=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path')
const {execFileSync,spawn,spawnSync}=require('node:child_process')
const root=fs.mkdtempSync(path.join(os.tmpdir(),'studio-agents-'))
Object.assign(process.env,{STUDIO_ROOT:root,STUDIO_FAKE_PROVIDERS:path.join(__dirname,'fixture-agent.cjs'),ANTHROPIC_API_KEY:'fixture',OPENAI_API_KEY:'fixture',
 GIT_AUTHOR_NAME:'Fixture',GIT_AUTHOR_EMAIL:'f@localhost',GIT_COMMITTER_NAME:'Fixture',GIT_COMMITTER_EMAIL:'f@localhost'})
const S=require('./store.cjs'),D=require('./dispatcher.cjs'),P=require('./providers.cjs'),G=require('./gitwork.cjs')
const git=(dir,...a)=>execFileSync('git',['-C',dir,...a],{encoding:'utf8',stdio:['ignore','pipe','pipe']}).trim()
const wait=ms=>new Promise(r=>setTimeout(r,ms))
const config=o=>S.write(S.at('studio-config.json'),{minFreeMiB:0,minFreeDiskGiB:0,maxCpu:101,...o})
const script=o=>S.write(S.at('script.json'),o)
const get=id=>S.readTasks().find(t=>t.id===id)
const calls=()=>fs.existsSync(S.at('calls.jsonl'))?fs.readFileSync(S.at('calls.jsonl'),'utf8').trim().split('\n').map(JSON.parse):[]
function project(name){
 const dir=S.at('Repositories',name);fs.mkdirSync(dir,{recursive:true})
 git(dir,'init','-q','-b','dev');fs.writeFileSync(path.join(dir,'base.txt'),'base\n');git(dir,'add','.');git(dir,'commit','-qm','base');return dir
}
function add(title,p,o={}){const t=D.create({title,project:p,agent:'Codex',auto:true,...o});S.update(a=>{a.push(t)});return t.id}
async function until(check,what,seconds=150){
 for(const end=Date.now()+seconds*1000;Date.now()<end;){await D.tick();if(check())return;await wait(500)}
 throw Error('Timed out: '+what+'\n'+JSON.stringify(S.readTasks().map(t=>[t.title,t.stage,t.note]),null,1)+'\n'+JSON.stringify(S.events(12),null,1))
}
const done=(...ids)=>()=>ids.every(i=>get(i).stage==='Done')
const reset=()=>{for(const p of Object.values(D.providers))Object.assign(p,{limitedUntil:null,backoffUntil:null,failures:0,allowance:null,allowanceNext:null});fs.rmSync(S.at('codex-allowance.json'),{force:true});S.update(t=>{t.length=0});fs.rmSync(S.at('calls.jsonl'),{force:true});S.setMode('running','test');config({})}
const tests={
 async 'Codex limit: work saved, handed to Claude, Codex returns after its reset'(){
  const p=project('A'),head=git(p,'rev-parse','HEAD')
  script({'codex one':[{write:{'half.txt':'half\n'},end:'limit'}],'claude one':[{write:{'rest.txt':'rest\n'}}],'codex two':[{write:{'two.txt':'2\n'}}]})
  const one=add('one','A')
  await until(()=>calls().some(c=>c.key==='claude one'),'handoff')
  assert.equal(D.providers.codex.state,'limited');assert.ok(Date.parse(D.providers.codex.until)>Date.now())
  assert.ok(calls().find(c=>c.key==='claude one').handoff)
  await until(()=>get(one).stage==='Review'&&!get(one).run,'implementation')
  await D.tick();assert.equal(get(one).stage,'Review','no self review while the other agent is limited')
  Object.assign(D.providers.codex,{limitedUntil:new Date(Date.now()-1).toISOString()})
  const two=add('two','A',{paths:['two.txt']})
  await until(done(one,two),'recovery')
  assert.equal(get(two).implementer,'codex');assert.equal(get(one).review.provider,'codex');assert.equal((get(one).failed||[]).length,0)
  const tree=git(p,'ls-tree','--name-only',G.INTEGRATION);for(const f of ['half.txt','rest.txt','two.txt'])assert.match(tree,new RegExp(f))
  assert.equal(git(p,'rev-parse','HEAD'),head);assert.equal(git(p,'status','--porcelain'),'')
  assert.ok(calls().every(c=>!c.keys.length),'API keys never reach an agent')
 },
 async 'Claude limit: handed to Codex; paid overage is stopped'(){
  project('B');script({'claude one':[{write:{'x.txt':'x\n'},end:'limit'}],'codex one':[{write:{'y.txt':'y\n'}}],'claude paid':[{end:'overage'}]})
  const one=add('one','B',{agent:'Claude'})
  await until(()=>get(one).implementer==='codex','handoff');assert.equal(D.providers.claude.state,'limited')
  reset();const paid=add('paid','B',{agent:'Claude'})
  await until(()=>D.providers.claude.limitReason==='paid overage is not authorized'&&D.providers.claude.state==='limited','overage stop')
  assert.notEqual(get(paid).worker,'Claude')
 },
 async 'Reported allowance: reserve floor holds, expired window releases'(){
  const soon=new Date(Date.now()+3600000).toISOString(),old=new Date(Date.now()-1000).toISOString()
  const p={installed:true,auth:'signed in',allowance:{blocked:false,windows:[{name:'five_hour',used:91,resetsAt:soon}]}}
  D.judge('codex',p);assert.equal(p.state,'reserved')
  p.allowance.windows[0].resetsAt=old;D.judge('codex',p);assert.equal(p.state,'available')
  p.allowance={blocked:true,windows:[{name:'five_hour',used:100,resetsAt:soon},{name:'weekly',used:32,resetsAt:soon}]};D.judge('codex',p);assert.equal(p.state,'limited')
 },
 async 'Crash: other agent takes over, third failure stops for the owner'(){
  project('C');script({'codex bad':[{end:'crash'}],'claude bad':[{end:'crash'}]})
  const bad=add('bad','C');await until(()=>get(bad).stage==='Blocked','block')
  assert.deepEqual(get(bad).failed.map(f=>f.provider),['codex','codex','claude']);assert.equal(get(bad).needs,'owner')
  assert.ok(fs.existsSync(S.logs('handoffs',bad.slice(0,8)+'.md')))
 },
 async 'Restart: killed runner and agent recovered, partial work kept, not duplicated'(){
  const p=project('D');script({'codex long':[{write:{'part.txt':'part\n'},end:'hang'},{write:{'final.txt':'final\n'}}]})
  const id=add('long','D');await until(()=>calls().length===1&&S.json(S.logs('agent-runs',get(id).run||'-','heartbeat.json'))?.child,'start')
  await wait(500);const hb=S.json(S.logs('agent-runs',get(id).run,'heartbeat.json'));P.kill(hb.pid);P.kill(hb.child)
  await until(done(id),'recovery')
  assert.equal(calls().filter(c=>c.key==='codex long').length,2);assert.equal(get(id).interruptions,1);assert.equal((get(id).failed||[]).length,0)
  assert.match(git(p,'ls-tree','--name-only',G.INTEGRATION),/final.txt\npart.txt/)
 },
 async 'Dispatcher restart while an agent works: run adopted, not repeated'(){
  project('E');script({'codex slow':[{write:{'s.txt':'s\n'},wait:6000}]});const id=add('slow','E');S.setMode('paused','test')
  const launch=()=>spawn(process.execPath,[path.join(__dirname,'dispatcher.cjs')],{env:process.env,stdio:'ignore'})
  config({tickSeconds:1});S.setMode('running','test');let d=launch()
  for(let i=0;i<60&&!calls().length;i++)await wait(250)
  assert.equal(calls().length,1)
  const twin=spawnSync(process.execPath,[path.join(__dirname,'dispatcher.cjs')],{env:process.env,timeout:20000});assert.equal(twin.status,3,'second dispatcher refuses')
  d.kill('SIGKILL');await wait(500);d=launch()
  try{for(let i=0;i<120&&get(id).stage!=='Done';i++)await wait(250)}finally{d.kill('SIGKILL')}
  assert.equal(get(id).stage,'Done');assert.equal(calls().filter(c=>c.key==='codex slow').length,1);await wait(300)
 },
 async 'Concurrent agents: separate paths together, overlapping paths in turn'(){
  project('F');script({'codex a':[{write:{'a.txt':'a\n'},wait:4000}],'claude b':[{write:{'b.txt':'b\n'},wait:4000}],'claude c':[{write:{'a.txt':'c\n'}}]})
  const a=add('a','F',{paths:['a.txt'],priority:1}),b=add('b','F',{paths:['b.txt'],agent:'Claude',priority:2}),c=add('c','F',{paths:['*.txt'],agent:'Claude',priority:3})
  let both=false,bad=false
  await until(()=>{const r=S.readTasks().filter(t=>t.run&&t.stage==='Working').map(t=>t.id);both=both||(r.includes(a)&&r.includes(b));bad=bad||(r.includes(c)&&r.length>1);return done(a,b)()},'parallel work')
  assert.ok(both);assert.ok(!bad)
 },
 async 'Git conflict: nothing overwritten, agent resolves, both changes merged'(){
  const p=project('G');script({'codex left':[{write:{'base.txt':'left\n'}}],'claude right':[{write:{'base.txt':'right\n'},wait:100},{write:{'base.txt':'left\nright\n'}}]})
  config({autoReview:false});const r=add('right','G',{agent:'Claude'});await until(()=>get(r).stage==='Review'&&!get(r).run,'right')
  // The owner commits an incompatible change before the review merges.
  fs.writeFileSync(path.join(p,'base.txt'),'left\n');git(p,'commit','-qam','owner change');config({});await until(done(r),'resolution')
   assert.equal(git(p,'show',G.INTEGRATION+':base.txt'),'left\nright');assert.ok(S.events(60).some(e=>e.kind==='conflict'))
  assert.equal(git(p,'show','dev:base.txt'),'left')
 },
 async 'Failed job: classified, repaired by an agent, retried and passed'(){
  const p=project('H');fs.writeFileSync(path.join(p,'check.cjs'),"if(!require('fs').existsSync('fixed.txt')){console.error('AssertionError: missing');process.exit(1)}\n");git(p,'add','.');git(p,'commit','-qm','check')
  config({jobs:{H:{qa:['node','check.cjs']}}});script({'codex Repair the failing check "qa" (test)':[{write:{'fixed.txt':'ok\n'}}],'claude Repair the failing check "qa" (test)':[{write:{'fixed.txt':'ok\n'}}]})
  const id=add('Regression','H',{job:'qa'});await until(done(id),'repair')
  assert.equal(get(id).failed.length,1);assert.equal(S.readTasks().length,2)
 },
 async 'Checks and review gate: failing checks and a FAIL verdict both return the task'(){
  project('I');config({verify:{I:['node','-e',"process.exit(require('fs').existsSync('good.txt')?0:1)"]}})
  script({'codex gate':[{write:{'bad.txt':'1\n'}},{write:{'good.txt':'1\n'}},{write:{'better.txt':'1\n'}}],'claude review gate':[{message:'base.txt:1 wrong\nVERDICT: FAIL'},{message:'ok\nVERDICT: PASS'}]})
  const id=add('gate','I');await until(done(id),'gate')
  assert.equal(get(id).failed.length,2);assert.match(get(id).failed[0].note,/Checks failed/);assert.match(get(id).failed[1].note,/review/)
 },
 async 'Credential in the changes is never committed'(){
  const p=project('J');script({'codex leak':[{write:{'k.txt':'ghp_'+'a'.repeat(36)+'\n'}}],'claude leak':[{write:{'k.txt':'ghp_'+'a'.repeat(36)+'\n'}}]})
  const id=add('leak','J');await until(()=>get(id).stage==='Blocked','refusal')
  assert.equal(git(p,'log','--all','--format=%s','-S','ghp_'),'');assert.match(get(id).note,/credential/)
 },
 async 'Pause starts nothing; stop ends the agent and saves its work; resume continues it'(){
  const p=project('K');script({'codex ctl':[{write:{'w.txt':'w\n'},end:'hang'},{write:{'z.txt':'z\n'}}]});S.setMode('paused','test')
  const id=add('ctl','K');for(let i=0;i<4;i++)await D.tick();assert.equal(calls().length,0)
  S.setMode('running','test');await until(()=>calls().length===1,'start');await wait(500);S.setMode('stopped','test')
  await until(()=>get(id).stage==='Queued'&&!D.active().length,'stop');assert.match(git(p,'ls-tree','--name-only',get(id).branch),/w.txt/)
  S.setMode('running','test');await until(done(id),'resume');assert.ok(calls().find((c,i)=>i&&c.key==='codex ctl').resumed)
 },
 async 'An agent that changes nothing is not sent to review'(){
  project('N');script({'codex noop':[{}],'claude noop':[{}]})
  const id=add('noop','N');await until(()=>get(id).stage==='Blocked','refusal')
  assert.equal(get(id).failed.length,3);assert.match(get(id).failed[0].note,/without changing/);assert.ok(!calls().some(c=>/review/.test(c.key)))
 },
 async 'Stalled agent is ended'(){
  project('L');config({idleMinutes:.05});script({'codex stall':[{end:'hang'},{write:{'ok.txt':'1\n'}}]})
  const id=add('stall','L');await until(done(id),'stall');assert.match(get(id).failed[0].note,/stalled/)
 },
 async 'Queue: 24 simultaneous writers lose nothing; damaged file restored from its copy'(){
  project('M');S.setMode('paused','test')
  await Promise.all(Array.from({length:24},(_,i)=>new Promise((ok,no)=>spawn(process.execPath,[path.join(__dirname,'cli.cjs'),'add','writer '+i,'--project','M'],{env:process.env,stdio:'ignore'}).on('close',c=>c?no(Error('writer '+i)):ok()))))
  assert.equal(new Set(S.readTasks().map(t=>t.title)).size,24)
  fs.writeFileSync(S.logs('development-tasks.json'),'{broken');assert.ok(S.readTasks().length>=23)
 },
 async 'Schedule and wake from sleep'(){
  const at=h=>new Date(2026,0,1,h);const s={from:'20:00',to:'08:00'}
  assert.ok(D.inSchedule(s,at(23))&&D.inSchedule(s,at(3))&&!D.inSchedule(s,at(12))&&D.inSchedule(null,at(12)))
 }
}
;(async()=>{
 const only=process.argv[2];let failed=0
 if(!only){ // Every test has its own process, workspace and pipe, so three can run at once.
  fs.rmSync(root,{recursive:true,force:true})
  const names=Object.keys(tests)
  await Promise.all(Array.from({length:3},async()=>{for(let n;(n=names.shift());){
   const code=await new Promise(ok=>spawn(process.execPath,[__filename,n],{env:{...process.env,STUDIO_ROOT:'',STUDIO_FAKE_PROVIDERS:''},stdio:'inherit'}).on('close',ok))
   if(code)failed++
  }}))
  console.log(failed?failed+' failed':'All '+Object.keys(tests).length+' passed');process.exit(failed?1:0)
 }
 for(const [name,run] of Object.entries(tests)){
  if(only&&!name.toLowerCase().includes(only.toLowerCase()))continue
  try{await D.refreshProviders(true);reset();await run();console.log('PASS '+name)}
  catch(e){failed++;console.log('FAIL '+name+'\n'+(e.stack||e))}
  S.setMode('stopped','test');for(let i=0;i<20&&D.active().length;i++){await D.tick().catch(()=>{});await wait(400)}
 }
 try{fs.rmSync(root,{recursive:true,force:true,maxRetries:5})}catch{}
 process.exit(failed?1:0)
})()
