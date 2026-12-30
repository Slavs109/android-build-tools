'use strict'
// Test stand-in. Emits the providers' real message shapes; the behavior comes from the test script. Never used live.
const fs=require('node:fs'),path=require('node:path')
if(require.main===module){
 const [,,provider,...args]=process.argv,root=process.env.STUDIO_ROOT
 const prompt=fs.readFileSync(0,'utf8'),review=prompt.includes('# Change under review')
 const title=prompt.split(review?'# Change under review\n':'# Task\n')[1].split('\n')[0]
 const key=provider+(review?' review ':' ')+title,script=JSON.parse(fs.readFileSync(path.join(root,'script.json')))
 const seen=path.join(root,'calls.jsonl'),n=fs.existsSync(seen)?fs.readFileSync(seen,'utf8').split('\n').filter(l=>l&&JSON.parse(l).key===key).length:0
 fs.appendFileSync(seen,JSON.stringify({key,resumed:args.includes('resume')||args.includes('--resume'),handoff:prompt.includes('## Handoff'),keys:Object.keys(process.env).filter(k=>/API_KEY/.test(k))})+'\n')
 const steps=script[key]||[review?{message:'Looks right.\nVERDICT: PASS'}:{}],s=steps[Math.min(n,steps.length-1)]
 for(const [f,c] of Object.entries(s.write||{}))fs.writeFileSync(f,c)
 const say=o=>fs.writeSync(1,JSON.stringify(o)+'\n'),message=s.message||'Done.',soon=Math.floor(Date.now()/1000)+(s.reset||3600)
 if(provider==='codex'){
  say({type:'thread.started',thread_id:'codex-session'})
  if(s.end==='limit'){const m="You've hit your usage limit. Upgrade to Pro or try again at 7:08 PM.";say({type:'error',message:m});say({type:'turn.failed',error:{message:m}});process.exit(1)}
 }else{
  say({type:'system',subtype:'init',session_id:'claude-session'})
  const w={utilization:.2,resetsAt:soon},info={status:s.end==='limit'?'rejected':'allowed',resetsAt:soon,isUsingOverage:s.end==='overage',unifiedWindows:{five_hour:s.end==='limit'?{utilization:1,resetsAt:soon}:w,seven_day:w}}
  say({type:'rate_limit_event',rate_limit_info:info})
  if(s.end==='limit'){say({type:'result',is_error:true,api_error_status:429,result:"You've hit your limit"});process.exit(1)}
 }
 if(s.end==='crash')process.exit(7)
 if(s.end==='hang'||s.end==='overage')setInterval(()=>{},1000)
 else setTimeout(()=>{
  if(provider==='codex'){say({type:'item.completed',item:{type:'agent_message',text:message}});say({type:'turn.completed',usage:{input_tokens:10,cached_input_tokens:2,output_tokens:3}})}
  else say({type:'result',is_error:false,result:message,usage:{input_tokens:10,cache_read_input_tokens:2,output_tokens:3},total_cost_usd:.01})
 },s.wait||50)
}else module.exports=real=>{
 const make=(id,allowance)=>({...real[id],locate:()=>[process.execPath,__filename,id],auth:async()=>'signed in',allowance})
 const none=id=>({...real[id],locate:()=>null})
 return {codex:make('codex',async()=>{try{return JSON.parse(fs.readFileSync(path.join(process.env.STUDIO_ROOT,'codex-allowance.json')))}catch{return null}}),
  claude:make('claude',null),gemini:none('gemini'),opencode:none('opencode'),ollama:none('ollama')}
}
