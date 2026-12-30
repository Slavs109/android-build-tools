'use strict'
const fs=require('node:fs'),path=require('node:path')
const S=require('./store.cjs')
const [cmd='status',...rest]=process.argv.slice(2)
const flags={},words=[]
for(let i=0;i<rest.length;i++)if(rest[i].startsWith('--'))flags[rest[i].slice(2)]=rest[i+1]&&!rest[i+1].startsWith('--')?rest[++i]:true;else words.push(rest[i])
const list=v=>v&&v!==true?String(v).split(',').map(s=>s.trim()).filter(Boolean):[]
const local=t=>t?new Date(t).toLocaleString():''
const find=(tasks,id)=>{const m=tasks.filter(t=>id&&t.id.startsWith(id));if(m.length!==1)throw Error(m.length?'More than one task matches':'No such task');return m[0]}
const commands={
 start(){S.setMode('running','command');console.log('Running. Queued automatic tasks will be assigned.')},
 resume(){commands.start()},
 pause(){S.setMode('paused','command');console.log('Paused. Current runs finish; nothing new starts.')},
 stop(){S.setMode('stopped','command');console.log('Stopping. Active agents are ended and their work is saved. The dashboard stays available.')},
 status(){
  const a=S.json(S.logs('agents.json')),tasks=S.readTasks()
  const stale=!a||Date.now()-Date.parse(a.updated)>120000
  console.log('Mode        '+S.control().mode+(stale?'   (dispatcher is not reporting'+(a?' since '+local(a.updated):'')+')':'')+(a?.resources?.hold?'   waiting: '+a.resources.hold:'')+(a&&!a.inSchedule?'   outside schedule':''))
  if(a?.resources)console.log('Computer    '+(a.resources.cpu??'?')+'% CPU, '+a.resources.freeMiB+' MiB memory free, '+a.resources.freeDiskGiB+' GiB disk free')
  for(const p of a?.providers||[])console.log(p.label.padEnd(12)+(p.state||'')+(p.until?' until '+local(p.until):'')+(p.allowance?'   '+p.allowance.windows.map(w=>w.name+' '+w.used+'% used').join(', ')+' (reported '+local(p.allowance.at)+')':''))
  for(const r of a?.runs||[])console.log('Active      '+r.provider+' '+r.mode+': '+r.title+' ['+r.project+']')
  console.log('Tasks       '+['Queued','Working','Review','Blocked','Done'].map(s=>tasks.filter(t=>t.stage===s).length+' '+s.toLowerCase()).join(', '))
  for(const t of tasks.filter(t=>t.stage!=='Done'))console.log('  '+t.id.slice(0,8)+'  '+t.stage.padEnd(8)+(t.auto?'auto   ':'manual ')+t.project+' · '+t.title.slice(0,90)+(t.note?'\n            '+t.note.slice(0,160):''))
 },
 events(){for(const e of S.events(Number(words[0])||20).reverse())console.log(local(e.at)+'  '+e.kind.padEnd(12)+e.message)},
 add(){
  const title=words.join(' '),project=flags.project
  if(!title||!project||!fs.existsSync(S.at('Repositories',String(project),'.git')))throw Error('Usage: add "what to change" --project NAME [--accept "done when"] [--agent Codex|Claude|Any] [--role NAME] [--paths a,b] [--depends id] [--priority 1-9] [--job NAME] [--manual]')
  if(S.secret.test(title+flags.accept))throw Error('Remove the credential')
  const t=require('./dispatcher.cjs').create({title,project,agent:flags.agent,accept:flags.accept===true?'':flags.accept,role:flags.role===true?'':flags.role,paths:list(flags.paths),priority:Number(flags.priority)||5,job:flags.job,auto:!flags.manual})
  S.update(all=>{t.depends=list(flags.depends).map(d=>find(all,d).id);all.unshift(t)})
  console.log('Queued '+t.id.slice(0,8))
 },
 retry(){S.update(all=>{S.owner(find(all,words[0]),{stage:'Queued'},flags.note||'Requeued by the owner.')});console.log('Queued again')},
 accept(){S.update(all=>{S.owner(find(all,words[0]),{stage:'Done'},flags.note||'Accepted by the owner.')});console.log('Accepted. Any branch is left unmerged.')},
 block(){S.update(all=>{const t=find(all,words[0]);S.owner(t,{stage:'Blocked'},flags.note||'Held by the owner.');t.needs='owner'});console.log('Held')},
 async providers(){const d=require('./dispatcher.cjs');await d.refreshProviders(true);for(const p of Object.values(d.providers))console.log(p.label.padEnd(10)+p.state+(p.until?' until '+local(p.until):'')+(p.reason?' · '+p.reason:''))},
 help(){console.log('studio start | stop | pause | resume | status | events [n] | providers\nstudio add "task" --project NAME ... | retry ID | accept ID | block ID')}
}
;(async()=>{try{await (commands[cmd]||commands.help)()}catch(e){console.error(e.message);process.exitCode=1}})()
