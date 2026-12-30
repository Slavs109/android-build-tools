'use strict'
// One adapter per coding agent. Add an agent by adding an entry with the same functions.
// Only documented CLI flags and output are used. No adapter buys credits, upgrades or uses an API key.
const fs=require('node:fs'),path=require('node:path'),{spawn,execFile}=require('node:child_process')
const {redact}=require('./store.cjs')
const win=process.platform==='win32'
function which(name){
 const exts=win?(name.includes('.')?['']:['.exe','.cmd']):['']
 for(const dir of (process.env.PATH||process.env.Path||'').split(path.delimiter).filter(Boolean))
  for(const e of exts){const f=path.join(dir,name+e);try{if(fs.statSync(f).isFile())return f}catch{}}
 return null
}
// npm shims are .cmd files. Running the package's own script with node avoids a shell and quoting faults.
function npmScript(...parts){
 const f=path.join(process.env.APPDATA||'','npm','node_modules',...parts)
 return fs.existsSync(f)?f:null
}
const env=()=>{
 const e={}
 for(const [k,v] of Object.entries(process.env))
  if(!/^(CLAUDE|ANTHROPIC|OPENAI|CODEX_|GEMINI|GOOGLE_API|GH_|GITHUB_)/i.test(k))e[k]=v // subscription sign-in only
 return {...e,GIT_TERMINAL_PROMPT:'0',GCM_INTERACTIVE:'Never'}
}
const run=(cmd,args,timeout=20000)=>new Promise(res=>{
 const c=execFile(cmd,args,{env:env(),windowsHide:true,timeout,encoding:'utf8',maxBuffer:4194304},(e,out,err)=>res({ok:!e,out:String(out),err:String(err)}))
 c.stdin?.end()
})
const text=c=>typeof c==='string'?c:Array.isArray(c)?c.map(x=>x.text||'').join(''):''
const clock=s=>{ // "try again at 7:08 PM"
 const m=/(?:again at|resets(?: at)?) (\d{1,2})(?::(\d\d))? ?([ap]m)/i.exec(s||'')
 if(!m)return null
 const d=new Date();d.setHours(Number(m[1])%12+(/p/i.test(m[3])?12:0),Number(m[2]||0),0,0)
 if(d<=new Date())d.setDate(d.getDate()+1)
 return d.toISOString()
}
const limitText=/usage limit|hit your (?:\w+ )?limit|rate.?limit(?:ed| reached| exceeded)|quota exceeded|RESOURCE_EXHAUSTED/i
const iso=s=>s?new Date(s*1000).toISOString():null

const codexCommand=()=>{const js=npmScript('@openai','codex','bin','codex.js');return js?[process.execPath,js]:null}
function codexAllowance(){
 return new Promise(resolve=>{
  const cmd=codexCommand();if(!cmd)return resolve(null)
  const c=spawn(cmd[0],[...cmd.slice(1),'app-server'],{env:env(),windowsHide:true,stdio:['pipe','pipe','ignore']})
  let buf='',done=false
  const finish=v=>{if(done)return;done=true;clearTimeout(timer);try{c.stdin.end()}catch{}setTimeout(()=>{if(c.exitCode===null)kill(c.pid)},1500);resolve(v)}
  const timer=setTimeout(()=>finish(null),25000)
  const send=o=>{try{c.stdin.write(JSON.stringify(o)+'\n')}catch{}}
  c.stdin.on('error',()=>{});c.on('error',()=>finish(null));c.on('close',()=>finish(null))
  c.stdout.on('data',d=>{
   buf+=d;let i
   while((i=buf.indexOf('\n'))>=0){
    const line=buf.slice(0,i);buf=buf.slice(i+1)
    let m;try{m=JSON.parse(line)}catch{continue}
    if(m.id===1){send({method:'initialized'});send({id:2,method:'account/rateLimits/read'})}
    if(m.id===2){
     const r=m.result?.rateLimits;if(!r)return finish(null)
     const w=(name,x)=>x?{name,used:x.usedPercent,resetsAt:iso(x.resetsAt)}:null
     finish({at:new Date().toISOString(),source:'codex app-server',windows:[w('five_hour',r.primary),w('weekly',r.secondary)].filter(Boolean),
      blocked:m.result.ordinaryUsageAllowed===false||!!r.rateLimitReachedType})
    }
   }
  })
  send({id:1,method:'initialize',params:{clientInfo:{name:'slavs109_studio',title:'Studio supervisor',version:'1.0.0'}}})
 })
}
function kill(pid){if(!pid)return;try{if(win)require('node:child_process').execFileSync('taskkill',['/PID',String(pid),'/T','/F'],{windowsHide:true,stdio:'ignore',timeout:15000});else process.kill(pid,'SIGKILL')}catch{}}

const claudeTools={
 write:['Read','Glob','Grep','Edit','Write','Bash(git status:*)','Bash(git diff:*)','Bash(git log:*)','Bash(git show:*)','Bash(node:*)','Bash(npm test:*)','Bash(npm run:*)','Bash(python:*)'],
 read:['Read','Glob','Grep','Bash(git status:*)','Bash(git diff:*)','Bash(git log:*)','Bash(git show:*)']
}
const adapters={
 codex:{label:'Codex',
  locate:codexCommand,
  auth:async cmd=>{const r=await run(cmd[0],[...cmd.slice(1),'login','status']);return /logged in/i.test(r.out+r.err)&&!/not logged in/i.test(r.out+r.err)?'signed in':'signed out'},
  allowance:codexAllowance,
  launch(o){
   const cfg=['--json','-c','project_doc_max_bytes=65536','-c','sandbox_mode="'+(o.mode==='write'?'workspace-write':'read-only')+'"']
   if(o.model)cfg.push('-m',o.model)
   return o.session?['exec','resume',...cfg,o.session,'-']:['exec',...cfg,'-C',o.dir,'-']
  },
  parse(e,r){
   if(e.type==='thread.started')r.session=e.thread_id
   if(e.type==='item.completed'&&e.item?.type==='agent_message')r.message=e.item.text
   if(e.type==='turn.completed'){r.finished=true;r.usage={input:e.usage?.input_tokens,cached:e.usage?.cached_input_tokens,output:e.usage?.output_tokens}}
   const err=e.type==='turn.failed'?e.error?.message:e.type==='error'?e.message:null
   if(err){r.error=redact(err);if(limitText.test(err)){r.limit=true;r.resetsAt=clock(err)}}
  }},
 claude:{label:'Claude',
  locate:()=>{const f=which('claude');return f&&f.endsWith('.exe')?[f]:null},
  auth:async cmd=>{const r=await run(cmd[0],['auth','status']);try{return JSON.parse(r.out).loggedIn?'signed in':'signed out'}catch{return 'unknown'}},
  allowance:null, // reported only while a run is active; the last reported values are kept
  launch(o){
   const a=['-p','--output-format','stream-json','--verbose','--strict-mcp-config','--permission-mode',o.mode==='write'?'acceptEdits':'default',
    '--allowedTools',claudeTools[o.mode].join(','),'--disallowedTools','WebFetch,WebSearch,Agent'+(o.mode==='read'?',Edit,Write':'')]
   if(o.model)a.push('--model',o.model)
   if(o.session)a.push('--resume',o.session)
   return a
  },
  parse(e,r){
   if(e.session_id)r.session=e.session_id
   if(e.type==='assistant'){const t=text(e.message?.content);if(t)r.message=t}
   if(e.type==='rate_limit_event'){
    const i=e.rate_limit_info||{},u=i.unifiedWindows||{}
    const w=(name,x)=>x?{name,used:Math.round(x.utilization*100),resetsAt:iso(x.resetsAt)}:null
    r.allowance={at:new Date().toISOString(),source:'claude run',windows:[w('five_hour',u.five_hour),w('weekly',u.seven_day)].filter(Boolean),blocked:i.status==='rejected'}
    if(i.status==='rejected'){r.limit=true;r.resetsAt=iso(i.resetsAt)}
    if(i.isUsingOverage){r.limit=true;r.overage=true;r.resetsAt=iso(i.resetsAt)} // paid use is never authorized
   }
   if(e.type==='result'){
    r.finished=!e.is_error;r.message=e.result||r.message
    r.usage={input:e.usage?.input_tokens,cached:e.usage?.cache_read_input_tokens,output:e.usage?.output_tokens,reportedUsd:e.total_cost_usd}
    if(e.is_error){r.error=redact(e.result||e.subtype);if(e.api_error_status===429||limitText.test(r.error)){r.limit=true;r.resetsAt=r.resetsAt||clock(r.error)}}
   }
  }},
 gemini:{label:'Gemini',
  locate:()=>{const js=npmScript('@google','gemini-cli','dist','index.js')||npmScript('@google','gemini-cli','bundle','gemini.js');return js?[process.execPath,js]:null},
  auth:async()=>fs.existsSync(path.join(process.env.USERPROFILE||'','.gemini','oauth_creds.json'))?'signed in':'signed out',
  allowance:null,
  launch(o){const a=['--output-format','stream-json','--approval-mode',o.mode==='write'?'auto_edit':'default'];if(o.model)a.push('-m',o.model);return a},
  parse(e,r){
   if(e.type==='init')r.session=e.session_id
   if(e.type==='message'&&e.role==='assistant')r.message=e.delta?(r.message||'')+e.content:e.content
   if(e.type==='error'||(e.type==='result'&&e.status==='error')){r.error=redact(e.message||e.error?.message);if(limitText.test(r.error))r.limit=true}
   if(e.type==='result'&&e.status!=='error'){r.finished=true;r.usage={input:e.stats?.input_tokens,output:e.stats?.output_tokens}}
  }},
 opencode:{label:'OpenCode',
  locate:()=>{const f=which('opencode');return f&&f.endsWith('.exe')?[f]:null},
  auth:async cmd=>{const r=await run(cmd[0],['auth','list']);return r.ok&&/●|api|oauth/i.test(r.out)?'signed in':'signed out'},
  allowance:null,
  launch(o){const a=['run','--format','json'];if(o.model)a.push('-m',o.model);if(o.session)a.push('--session',o.session);return a},
  parse(e,r){
   if(e.sessionID)r.session=e.sessionID
   if(e.type==='text')r.message=e.part?.text
   if(e.type==='step_finish'){r.finished=true;const t=e.part?.tokens;if(t)r.usage={input:t.input,output:t.output}}
   if(e.type==='error'){r.finished=false;r.error=redact(JSON.stringify(e.error||e));if(limitText.test(r.error))r.limit=true}
  }},
 // A local model has no coding tools of its own, so Codex's documented --oss mode drives it.
 ollama:{label:'Ollama',local:true,
  locate:()=>which('ollama')&&codexCommand(),
  auth:async()=>{try{const r=await fetch('http://127.0.0.1:11434/api/tags',{signal:AbortSignal.timeout(3000)});return (await r.json()).models?.length?'signed in':'no model'}catch{return 'not running'}},
  allowance:null,
  launch:o=>['exec','--oss','--local-provider','ollama',...(o.model?['-m',o.model]:[]),'--json','-c','sandbox_mode="'+(o.mode==='write'?'workspace-write':'read-only')+'"','-C',o.dir,'-'],
  parse:(e,r)=>adapters.codex.parse(e,r)}
}
if(process.env.STUDIO_FAKE_PROVIDERS)Object.assign(adapters,require(process.env.STUDIO_FAKE_PROVIDERS)(adapters)) // fixtures only
module.exports={adapters,env,kill,which,limitText,clock,run}
