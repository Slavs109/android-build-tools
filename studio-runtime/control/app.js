const el=id=>document.getElementById(id)
function row(id,title,info,status=''){
 const r=document.createElement('div');r.className='row'
 for(const [tag,text] of [['b',title],['span',info],['strong',status]]){
  const node=document.createElement(tag);node.textContent=text
  if(tag==='strong')node.className=status
  r.append(node)
 }
 el(id).append(r)
}
async function refresh(){
 try{
 const s=await (await fetch('/state')).json()
 for(const id of ['repos','targets','inventory','runs','shots','apks','stats'])el(id).replaceChildren()
 el('stats').textContent=[s.device.join(', ')||'Emulator offline', (s.cpu??'—')+'% CPU',s.ram+' GB available RAM',s.disk+' GB free disk'].join('   ·   ')
 for(const p of s.repos){
 row('repos',p.name,p.branch+' / '+p.head.slice(0,8))
 for(const action of ['android','qa','godot']){
 const last=s.runs.find(r=>r.project===p.name&&r.action===action)
 if(last)row('repos',action,last.commit===p.head?'Latest recorded run':'Earlier commit '+last.commit.slice(0,8),last.status)
 }}
 for(const [repo,branch] of s.targets)row('targets',repo,branch)
 const [tasks,legacy]=s.tasks.split('\n<!--inventory-->')
 s.tasks=tasks
 if(!s.inventory&&legacy)s.inventory=JSON.parse(legacy)
 if(s.inventory){
 el('inventoryTitle').textContent='GitHub · '+s.inventory.projects.length+' repositories · '+new Date(s.inventory.date).toLocaleDateString()
 for(const p of s.inventory.projects)row('inventory',p.name,p.visibility+' · default '+p.branch+(p.archived?' · archived':''))
 }
 for(const r of s.runs)row('runs',r.project+' / '+r.action,new Date(r.date).toLocaleString()+' · '+r.commit.slice(0,8)+(r.dirty?' + edits':'')+(r.signals?.length?' · log review needed':''),r.status)
 for(const id of ['shots','apks'])for(const f of s[id]){
 const a=document.createElement('a');a.href=f.url
 if(id==='shots'){const i=document.createElement('img');i.alt=f.n;i.src=f.url;i.loading='lazy';a.append(i)}else a.textContent='↓ '+f.n
 el(id).append(a)
 }
 for(const id of ['review','tasks'])el(id).textContent=s[id]||'No evidence recorded'
 el('errors').textContent=s.errors.map(x=>x.id+' '+x.error).join('\n')
 el('updated').textContent='Local · '+new Date().toLocaleTimeString()
 if((await indexedDB.databases()).some(d=>d.name==='StudioArt')){
 const req=indexedDB.open('StudioArt')
 req.onsuccess=()=>{const db=req.result;const query=db.transaction('reviews').objectStore('reviews').getAll()
 query.onsuccess=()=>{if(query.result.length){el('art').replaceChildren();for(const r of query.result.reverse().slice(0,8))row('art',r.name,r.decision+' · '+new Date(r.time).toLocaleDateString())}db.close()}}
 }
 }catch{el('updated').textContent='Refresh failed · data may be stale'}
}
refresh();setInterval(refresh,20000)