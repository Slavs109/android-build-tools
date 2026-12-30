const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),http=require('node:http')
const {execFileSync}=require('node:child_process')
const root=process.env.STUDIO_ROOT||'C:/GameStudio',port=Number(process.env.STUDIO_PORT)||4180
const at=(...parts)=>path.join(root,...parts)
const read=f=>{try{const b=fs.readFileSync(f);return b.toString(b[0]===255?'utf16le':'utf8').replace(/^\uFEFF/,'')}catch{return ''}}
const json=f=>{try{return JSON.parse(read(f))}catch{return null}}
const list=d=>fs.readdirSync(at(d),{withFileTypes:true}).filter(e=>e.isFile()).map(e=>e.name)
function run(cmd,args){try{return execFileSync(cmd,args,{timeout:3000,windowsHide:true,encoding:'utf8',stdio:['ignore','pipe','ignore']}).trim()}catch{return 'unknown'}}
const targets=(json(path.join(__dirname,'targets.json'))||json(path.join(__dirname,'../targets.json'))).targets
const gallery=new Map()
for(const f of json(at('Assets','Gallery-sources.json'))||[]){
 if(!/^[\w-]+\.glb$/i.test(f.name))continue
 const file=at('Assets','Gallery',f.name)
 try{
 if(fs.lstatSync(file).isFile()&&fs.statSync(file).size<67108864&&require('node:crypto').createHash('sha256').update(fs.readFileSync(file)).digest('hex')===f.sha256)gallery.set(f.name,file)
 }catch{}
}
const actions=require('./actions.cjs')
const S=require('./agents/store.cjs')
let team,teamAt=0
function agents(){ // reported values only; missing data stays missing
 if(Date.now()-teamAt<4000)return team
 const commits=fs.readdirSync(at('Repositories')).filter(n=>fs.existsSync(at('Repositories',n,'.git'))).flatMap(n=>run('git',['-C',at('Repositories',n),'log','--branches','-4','--format=%h%x09%cI%x09%S%x09%s']).split('\n').filter(l=>l.includes('\t')).map(l=>{const [hash,date,ref,title]=l.split('\t');return {project:n,hash,date,ref:ref.replace('refs/heads/',''),title}})).sort((a,b)=>Date.parse(b.date)-Date.parse(a.date)).slice(0,10)
 team={state:json(at('Logs','agents.json')),control:S.control(),events:S.events(40),commits,
  approvals:S.readTasks().filter(t=>t.needs==='owner'||(t.stage==='Blocked')).map(t=>({id:t.id,title:t.title,project:t.project,note:t.note}))}
 teamAt=Date.now()
 return team
}
let cache,stamp=0,files=new Map(),cpu=os.cpus()
function snapshot(){
 if(Date.now()-stamp<7000)return cache
 const repos=fs.readdirSync(at('Repositories'),{withFileTypes:true}).filter(e=>e.isDirectory()&&fs.existsSync(at('Repositories',e.name,'.git'))).map(({name})=>{
 const git=(...args)=>run('git',['-C',at('Repositories',name),...args])
 return {name,branch:git('branch','--show-current')||'detached',head:git('rev-parse','HEAD')}
 })
 const logs=list('Logs'),runs=logs.filter(x=>/^[\w.-]+-\d{8}-?\d{9}-[a-z]+\.json$/.test(x)).map(x=>json(at('Logs',x))).filter(Boolean).sort((a,b)=>b.date.localeCompare(a.date))
 files.clear()
 const links=(dir,regex)=>list(dir).filter(n=>regex.test(n)).sort((a,b)=>fs.statSync(at(dir,b)).mtimeMs-fs.statSync(at(dir,a)).mtimeMs).map(n=>{const url='/file/'+encodeURIComponent(n);files.set(url,at(dir,n));return {url,n}})
 const next=os.cpus()
 const delta=next.map(({times},i)=>Object.keys(times).map(k=>times[k]-(cpu[i]?.times[k]||0)))
 const total=delta.flat().reduce((a,b)=>a+b,0),idle=next.reduce((a,c,i)=>a+c.times.idle-cpu[i].times.idle,0)
 cpu=next
 const errors=runs.filter(r=>r.status==='failed').map(r=>({id:r.id,error:'Failed · open local log '+r.id+'.log'}))
 const device=run('adb',['devices']).split('\n').filter(x=>/^emulator-\d+\s/.test(x))
 const free=fs.statfsSync(root)
 cache={repos,checkpoint:json(at('Logs','checkpoint.json')),health:json(at('Logs','controller-health.json')),inventory:json(at('Logs','inventory.json')),targets:targets.map(t=>[t.repository,t.branch]),device,runs,errors,
 shots:links('Previews',/^[\w.-]+\.png$/i),apks:links('Builds',/^[\w.-]+\.apk$/i),
 review:read(at('Logs','REVIEW.md')),tasks:read(at('TASKS.md')),
 cpu:total?Math.round(100*(1-idle/total)):null,ram:Math.round(os.freemem()/2**30*10)/10,disk:Math.floor(free.bavail*free.bsize/2**30)}
 stamp=Date.now()
 return cache
}
const types={glb:'model/gltf-binary',html:'text/html; charset=utf-8',css:'text/css',js:'text/javascript',png:'image/png',apk:'application/vnd.android.package-archive'}
const phone=require('./phone.cjs')
function handler(req,res){
 const u=req.url
 res.setHeader('Cache-Control','no-store')
 res.setHeader('X-Content-Type-Options','nosniff')
 res.setHeader('Content-Security-Policy',"default-src 'self'; frame-ancestors 'none'; object-src 'none'; img-src 'self' data: blob:; connect-src 'self' blob: data:; base-uri 'none'")
 const host=req.studioHost||'127.0.0.1:'+port
 if(req.headers.host!==host||['cross-site','same-site'].includes(req.headers['sec-fetch-site']))return res.writeHead(403).end()
 if(req.method!=='GET'&&!((u==='/actions'||(u==='/phone'&&!req.phoneIP))&&req.method==='POST'&&req.headers.origin==='http://'+host&&(req.headers['sec-fetch-site']==='same-origin'||(req.phoneIP&&!req.headers['sec-fetch-site']))&&req.headers['content-type']==='application/json'))return res.writeHead(403).end()
 try{
 if(u==='/phone')return phone.settings(req,res)
 if(u==='/health')return res.writeHead(200,{'Content-Type':'application/json'}).end(JSON.stringify({pid:process.pid}))
 if(u==='/actions'&&actions.handle(req,res,u))return
 if(u==='/agents')return res.writeHead(200,{'Content-Type':'application/json'}).end(JSON.stringify(agents()))
 if(u==='/gallery')return res.writeHead(200,{'Content-Type':'application/json'}).end(JSON.stringify([...gallery.keys()]))
 if(u==='/state')return res.writeHead(200,{'Content-Type':'application/json'}).end(JSON.stringify(snapshot()))
 const staticFiles={'/agents.js':'agents.js','/actions.js':'actions.js','/actions.css':'actions.css','/':'index.html','/app.js':'app.js','/style.css':'style.css','/lab/':'lab/index.html','/lab/lab.css':'lab/lab.css','/lab/lab.js':'lab/lab.js','/lab/army-models.js':'lab/army-models.js'}
 const file=u.startsWith('/gallery/')?gallery.get(u.slice(9)):Object.hasOwn(staticFiles,u)?path.join(__dirname,staticFiles[u]):files.get(u)
 if(!file||!fs.lstatSync(file).isFile())return res.writeHead(404).end()
 const ext=path.extname(file).slice(1).toLowerCase()
 res.setHeader('Content-Type',types[ext])
 if(ext==='apk')res.setHeader('Content-Disposition','attachment')
 fs.createReadStream(file).on('error',()=>res.destroy()).pipe(res)
 }catch{res.writeHead(503).end()}
}
http.createServer(handler).listen(port,'127.0.0.1',()=>{if(port===4180)phone.start(handler)}) // a test copy never opens the phone link