const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),http=require('node:http')
const {execFileSync}=require('node:child_process')
const root=process.env.STUDIO_ROOT||'C:/GameStudio',port=4179
const at=(...parts)=>path.join(root,...parts)
const read=f=>{try{const b=fs.readFileSync(f);return b.toString(b[0]===255?'utf16le':'utf8').replace(/^\uFEFF/,'')}catch{return ''}}
const json=f=>{try{return JSON.parse(read(f))}catch{return null}}
const list=d=>fs.readdirSync(at(d),{withFileTypes:true}).filter(e=>e.isFile()).map(e=>e.name)
function run(cmd,args){try{return execFileSync(cmd,args,{timeout:3000,windowsHide:true,encoding:'utf8',stdio:['ignore','pipe','ignore']}).trim()}catch{return 'unknown'}}
const targets=json(path.join(__dirname,'../targets.json')).targets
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
 const errors=runs.filter(r=>r.status==='failed').map(r=>({id:r.id,error:read(at('Logs',r.id+'.log')).trim().split(/\r?\n/).at(-1)?.slice(0,250).replace(/(token|bearer|secret|password|gh[pousr]_|github_pat_).*/ig,'[redacted]')}))
 const device=run('adb',['devices']).split('\n').filter(x=>/^emulator-\d+\s/.test(x))
 const free=fs.statfsSync(root)
 cache={repos,inventory:json(at('Logs','inventory.json')),targets:targets.map(t=>[t.repository,t.branch]),device,runs,errors,
 shots:links('Previews',/^[\w.-]+\.png$/i),apks:links('Builds',/^[\w.-]+\.apk$/i),
 review:read(at('Logs','REVIEW.md')),tasks:read(at('TASKS.md')),
 cpu:total?Math.round(100*(1-idle/total)):null,ram:Math.round(os.freemem()/2**30*10)/10,disk:Math.floor(free.bavail*free.bsize/2**30)}
 stamp=Date.now()
 return cache
}
const types={html:'text/html; charset=utf-8',css:'text/css',js:'text/javascript',png:'image/png',apk:'application/vnd.android.package-archive'}
http.createServer((req,res)=>{
 const u=req.url
 res.setHeader('Cache-Control','no-store')
 res.setHeader('X-Content-Type-Options','nosniff')
 res.setHeader('Content-Security-Policy',"default-src 'self'; frame-ancestors 'none'; object-src 'none'; img-src 'self' data: blob:; connect-src 'self' blob: data:; base-uri 'none'")
 if(req.method!=='GET'||req.headers.host!=='127.0.0.1:'+port||req.headers['sec-fetch-site']==='cross-site')return res.writeHead(403).end()
 try{
 if(u==='/state')return res.writeHead(200,{'Content-Type':'application/json'}).end(JSON.stringify(snapshot()))
 const staticFiles={'/':'index.html','/app.js':'app.js','/style.css':'style.css','/lab/':'lab/index.html','/lab/lab.css':'lab/lab.css','/lab/lab.js':'lab/lab.js','/lab/army-models.js':'lab/army-models.js'}
 const file=Object.hasOwn(staticFiles,u)?path.join(__dirname,staticFiles[u]):files.get(u)
 if(!file||!fs.lstatSync(file).isFile())return res.writeHead(404).end()
 const ext=path.extname(file).slice(1).toLowerCase()
 res.setHeader('Content-Type',types[ext])
 if(ext==='apk')res.setHeader('Content-Disposition','attachment')
 fs.createReadStream(file).on('error',()=>res.destroy()).pipe(res)
 }catch{res.writeHead(503).end()}
}).listen(port,'127.0.0.1')