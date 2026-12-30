(()=>{
 const panel=document.getElementById('agents');if(!panel)return
 const node=(tag,text='',cls='')=>{const e=document.createElement(tag);e.textContent=text;if(cls)e.className=cls;return e}
 const time=t=>t?new Date(t).toLocaleString([],{month:'short',day:'numeric',hour:'numeric',minute:'2-digit'}):''
 const local=location.hostname==='127.0.0.1'
 panel.innerHTML='<div class="ag-head"><h2>Development agents</h2><strong id="ag-mode"></strong></div><div class="ag-line" id="ag-controls"></div><small id="ag-note" role="status"></small><div id="ag-providers"></div><h3>Active now</h3><div id="ag-runs"></div><h3>Needs you</h3><div id="ag-needs"></div><details id="ag-assign"><summary>Assign to an agent</summary><form class="ag-line"></form></details><details open><summary>Activity and handoffs</summary><div id="ag-events"></div></details><details><summary>Latest commits</summary><div id="ag-commits"></div></details>'
 const get=id=>panel.querySelector('#ag-'+id)
 let nonce='',projects=[]
 async function post(body){
  try{
   const r=await fetch('/actions',{method:'POST',headers:{'Content-Type':'application/json','X-Studio-Nonce':nonce},body:JSON.stringify(body)}),d=await r.json()
   get('note').textContent=d.error||'Saved.';refresh();return r.ok
  }catch{get('note').textContent='No response. Check the status before trying again.';return false}
 }
 for(const [label,mode] of [['Start','running'],['Pause','paused'],['Stop','stopped']]){
  const b=node('button',label);b.type='button';b.dataset.mode=mode
  b.onclick=()=>{if(mode!=='stopped'||confirm('Stop active agents? Their work is saved.'))post({action:'mode',mode})}
  get('controls').append(b)
 }
 const form=panel.querySelector('form')
 if(local){
  form.innerHTML='<select name="project" aria-label="Project"></select><select name="agent" aria-label="Agent"><option>Any</option><option>Codex</option><option>Claude</option></select><select name="priority" aria-label="Priority"><option value="1">Urgent</option><option value="3">High</option><option value="5" selected>Normal</option><option value="7">Low</option></select><input name="role" aria-label="Role" placeholder="Role, optional" pattern="[a-z\\-]{3,40}"><input name="title" required maxlength="600" aria-label="Task" placeholder="What to change"><input name="accept" required maxlength="600" aria-label="Done when" placeholder="Done when…"><button>Assign</button>'
  form.onsubmit=async e=>{e.preventDefault();const d=Object.fromEntries(new FormData(form));if(await post({action:'assign',...d,priority:Number(d.priority)}))form.elements.title.value=form.elements.accept.value=''}
 }else get('assign').remove()
 const line=(title,info,status='')=>{const r=node('div','','row');r.append(node('b',title),node('span',info),node('strong',status,status));return r}
 const fill=(id,rows,empty)=>get(id).replaceChildren(...(rows.length?rows:[node('small',empty)]))
 async function refresh(){
  try{
   const [d,a]=await Promise.all([fetch('/agents').then(r=>r.json()),fetch('/actions').then(r=>r.json())])
   nonce=a.nonce
   if(local&&a.projects.join()!==projects.join()){projects=a.projects;form.elements.project.replaceChildren(...projects.map(p=>new Option(p,p)))}
   const s=d.state,stale=!s||Date.now()-Date.parse(s.updated)>120000
   get('mode').textContent=stale?'Not reporting'+(s?' since '+time(s.updated):''):{running:'Running',paused:'Paused',stopped:'Stopped'}[d.control.mode]+(s.resources?.hold?' · waiting: '+s.resources.hold:'')+(s.inSchedule?'':' · outside schedule')
   for(const b of get('controls').children)b.disabled=b.dataset.mode===d.control.mode
   fill('providers',(s?.providers||[]).map(p=>line(p.label,[p.allowance?.windows.map(w=>(w.name==='five_hour'?'5 hour':w.name)+' '+w.used+'% used, resets '+time(w.resetsAt)).join(' · '),p.allowance?'reported '+time(p.allowance.at):p.auth==='signed in'?'allowance not reported yet':'',p.reason].filter(Boolean).join(' · '),p.state+(p.until?' until '+time(p.until):''))),'No agent has been checked yet.')
   fill('runs',(s?.runs||[]).map(r=>line(r.title,[r.project,r.branch,'started '+time(r.started),'last output '+time(r.heartbeat)].filter(Boolean).join(' · '),r.provider+' '+r.mode)),'No agent is working.')
   fill('needs',d.approvals.map(t=>line(t.title,t.project+' · '+t.note)),'Nothing is waiting for you.')
   fill('events',d.events.map(e=>line(e.message,time(e.at),e.kind)),'No activity recorded.')
   fill('commits',d.commits.map(c=>line(c.title,c.project+' · '+c.ref+' · '+c.hash+' · '+time(c.date))),'No commits found.')
  }catch{get('mode').textContent='Connection lost. Retrying…'}
 }
 refresh();setInterval(refresh,8000)
})()
