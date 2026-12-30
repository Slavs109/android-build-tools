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
 el('stats').textContent=[s.device.join(', ')||'Emulator offline', (s.cpu??'—')+'% CPU',(s.checkpoint?.gpu??'—')+'% GPU',s.ram+' GB available RAM',s.disk+' GB free disk',s.health?.state||'Manual session'].join('   ·   ')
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
 for(const p of s.inventory.sync||[])row('inventory',p.name+' vs '+p.branch,p.status)
 for(const p of s.inventory.projects)row('inventory',p.name,p.visibility+' · default '+p.branch+(p.archived?' · archived':''))
 }
 for(const r of s.runs)row('runs',r.project+' / '+r.action,new Date(r.date).toLocaleString()+' · '+r.commit.slice(0,8)+(r.dirty?' + edits':'')+(r.signals?.length?' · log review needed':''),r.status)
 for(const id of ['shots','apks'])for(const f of s[id]){
 const a=document.createElement('a');a.href=f.url
 if(id==='shots'){const i=document.createElement('img');i.alt=f.n;i.src=f.url;i.loading='lazy';a.append(i)}else a.textContent='↓ '+f.n
 el(id).append(a)
 }
 for(const id of ['review','tasks'])el(id).textContent=s[id]||'No evidence recorded'
 const cp=s.checkpoint
 if(cp)el('checkpoint').textContent=[new Date(cp.updated).toLocaleString(),cp.device,cp.pssKiB?'PSS '+cp.pssKiB+' KiB · p95 '+cp.p95+' · jank '+cp.jank:'',...cp.open].filter(Boolean).join('\n')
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
async function pairing(){
 if(location.hostname!=='127.0.0.1')return
 const target=el('pair')
 try{
 const data=await (await fetch('/phone')).json()
 const title=document.createElement('h2')
 title.textContent='Private phone access'
 const locationText=document.createElement('p')
 locationText.textContent=data.valid?data.url:'Waiting for Tailscale'
 target.replaceChildren(title,locationText)
 if(!data.devices.length)target.append('Sign in to Tailscale on your phone with the same account, then connect it.')
 function button(label,id){
 const btn=document.createElement('button');btn.textContent=label
 btn.onclick=async()=>{
 if(!confirm(label+'?'))return
 const response=await fetch('/phone',{method:'POST',headers:{'Content-Type':'application/json','X-Studio-Pair':data.key},body:JSON.stringify({id})})
 if(!response.ok)alert('Access unchanged. Check device connectivity.')
 pairing()
 }
 target.append(btn)
 }
 for(const p of data.devices){
 const name=p.name+' · '+p.os+' · '+p.ip
 if(p.id===data.approved)target.append('Authorized '+name)
 else if(p.online&&data.valid)button('Allow '+name,p.id)
 else target.append('Offline '+name)
 }
 if(data.approved)button('Revoke phone access','')
 }catch{target.textContent='Phone service unavailable'}
}
pairing();setInterval(pairing,20000)
