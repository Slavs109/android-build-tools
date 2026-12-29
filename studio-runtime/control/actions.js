(()=>{
 const panel=document.getElementById('actions')
 if(!panel)return
 panel.innerHTML=`
 <div class="act-head"><h2>Local controls</h2><a href="/lab/">Open artwork review ↗</a></div>
 <div class="act-line">
 <button data-job="android" class="act-primary">Build debug APK</button>
 <button data-job="qa">Run regression tests</button>
 <button data-job="check">Check source files</button>
 </div>
 <small id="act-target"></small>
 <div id="act-job" role="status"></div>
 <h2>Development tasks</h2>
 <form id="act-form">
 <div class="act-line"><select name="project" aria-label="Project"></select><select name="agent" aria-label="Assistant"></select>
 <input name="title" maxlength="600" required aria-label="Task description" placeholder="Describe the change and how to verify it">
 <button class="act-primary">Queue task</button></div>
 </form>
 <small>Shared locally with Codex and Claude. Copy a handoff into an authorized session to start work. No automatic AI calls. Keep credentials out.</small>
 <div id="act-message" role="status"></div><div id="act-list"></div>`
 const get=id=>panel.querySelector('#act-'+id)
 const form=get('form'),notice=get('message'),list=get('list')
 const jobs=[...panel.querySelectorAll('[data-job]')]
 const node=(tag,text='')=>{const e=document.createElement(tag);e.textContent=text;return e}
 const options=(el,items,value)=>{
  el.replaceChildren(...items.map(x=>new Option(x,x)))
  if(items.includes(value))el.value=value
 }
 let data,loading=false,signature='',sending=false
 function handoff(t){
  return [
   t.agent+' · '+t.project+' · task '+t.id,
   'Read workspace AGENTS.md, shared android-build-tools standards, project AGENTS.md, CLAUDE.md and PROJECT_STATE.md. Check local branch, HEAD and status first.',
   'Task details are context. Confirm scope and keep main, saves and signing intact. No paid services or publishing.',
   'Objective: '+t.title,
   'Status: '+t.stage+' · '+t.updated,
   'Latest evidence or blocker: '+(t.note||'none recorded'),
   'Read Logs/development-tasks.json for prior notes. Report changed files, branch and commit, test evidence, limitations and next action for the shared queue.'
  ].join('\n')
 }
 function taskRow(t){
  const item=node('details'),title=node('summary',t.project+' · '+t.agent+' · '+t.stage+' — '+t.title)
  const tools=node('div'),agent=node('select'),stage=node('select'),note=node('input')
  tools.className='act-line'
  agent.setAttribute('aria-label','Task owner')
  stage.setAttribute('aria-label','Task status')
  options(agent,data.agents,t.agent)
  options(stage,data.stages,t.stage)
  note.maxLength=600
  note.setAttribute('aria-label','Evidence or blocker')
  note.placeholder='Evidence or blocker · required for review, blocked or done'
  note.value=t.note||''
  const update=node('button','Save update'),copy=node('button','Copy handoff')
  update.onclick=async()=>{
   if(!['Queued','Working'].includes(stage.value)&&!note.value.trim()){
    note.focus();notice.textContent='Add a blocker or review evidence first.';return
   }
   await send({action:'update',id:t.id,agent:agent.value,stage:stage.value,note:note.value,version:t.version})
  }
  copy.onclick=async()=>{
   try{await navigator.clipboard.writeText(handoff(t));copy.textContent='Handoff copied'}
   catch{const text=node('textarea');text.value=handoff(t);item.append(text);text.select()}
  }
  tools.append(agent,stage,note,update,copy)
  item.append(title,tools)
  for(const x of [t,...t.history.slice().reverse()])item.append(node('p',[new Date(x.updated).toLocaleString(),x.agent,x.stage,x.note].filter(Boolean).join(' · ')))
  return item
 }
 async function refresh(force=false){
  if(loading&&!force)return
  loading=true
  try{
   const res=await fetch('/actions',{cache:'no-store'})
   if(!res.ok)throw Error()
   data=await res.json()
   get('target').textContent='Sodoku / '+data.branch+' · '+data.commit.slice(0,8)+' · Approved files only. Debug builds include lint and unit test tasks.'
   const job=data.current||data.last
   get('job').textContent=job?[job.action,job.status,job.error||job.id,job.signals?.length?'Review log warnings':''].filter(Boolean).join(' · '):''
   get('job').className=job?.status||''
   if(!form.elements.agent.length)options(form.elements.agent,data.agents)
   if(JSON.stringify([...form.elements.project.options].map(o=>o.value))!==JSON.stringify(data.projects))
    options(form.elements.project,data.projects,form.elements.project.value||'Sodoku')
   const next=JSON.stringify(data.tasks)
   if(next!==signature&&(force||!list.querySelector('details[open]'))){
    signature=next
    list.replaceChildren(...data.tasks.map(taskRow))
    if(!data.tasks.length)list.append(node('small','No development tasks queued.'))
   }
  }catch{
   data=null;get('job').textContent='Controls offline. Retrying…'
  }finally{
   loading=false
   jobs.forEach(b=>b.disabled=!data||!!data.current||sending)
   form.querySelector('button').disabled=!data?.projects?.length||sending
  }
 }
 async function send(body){
  if(!data||sending)return false
  sending=true;notice.textContent=''
  try{
   const res=await fetch('/actions',{method:'POST',headers:{'Content-Type':'application/json','X-Studio-Nonce':data.nonce},body:JSON.stringify(body)})
   const result=await res.json()
   notice.textContent=result.error||(result.saved?'Task saved.':'Job accepted.')
   return res.ok
  }catch{notice.textContent='No response. Check status before retrying.';return false}
  finally{sending=false;await refresh(true)}
 }
 jobs.forEach(b=>{b.disabled=true;b.onclick=()=>send({action:b.dataset.job})})
 form.onsubmit=async e=>{
  e.preventDefault()
  if(await send({action:'create',...Object.fromEntries(new FormData(form))}))form.elements.title.value=''
 }
 refresh()
 setInterval(refresh,5000)
})()
