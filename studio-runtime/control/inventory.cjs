// Fetch metadata and fixed branch refs only. Never checkout, merge or execute fetched content.
const {execFileSync}=require('node:child_process')
const path=require('node:path'),fs=require('node:fs')
const root=process.env.STUDIO_ROOT||'C:/GameStudio'
const options={encoding:'utf8',windowsHide:true,timeout:30000,stdio:['ignore','pipe','ignore'],
 env:{...process.env,GIT_TERMINAL_PROMPT:'0',GCM_INTERACTIVE:'Never',GH_PROMPT_DISABLED:'1'}}
const api=args=>execFileSync('gh',args,options).trim()
let projects
try{
 const raw=api(['repo','list','Slavs109','--limit','1000','--json','nameWithOwner,visibility,defaultBranchRef,isArchived'])
 projects=JSON.parse(raw).map(r=>({name:r.nameWithOwner,visibility:r.visibility,branch:r.defaultBranchRef?.name||'empty',archived:r.isArchived}))
}catch{console.error('GitHub inventory unavailable');process.exit(1)}
const sync=[]
for(const [name,branch] of [['Sodoku','puzzle-arcade'],['android-build-tools','main']]){
 const repo=path.join(root,'Repositories',name),remote='https://github.com/Slavs109/'+name+'.git'
 const git=(...args)=>execFileSync('git',['-C',repo,'-c','core.hooksPath=NUL',...args],options).trim()
 const entry={name,branch}
 try{
  if(![remote,remote.slice(0,-4)].includes(git('remote','get-url','origin')))throw Error()
  const ref='refs/remotes/origin/'+branch
  git('fetch','--no-tags','--no-recurse-submodules','--no-write-fetch-head','--no-auto-maintenance','origin','refs/heads/'+branch+':'+ref)
  entry.remote=git('rev-parse',ref)
  const [ahead,behind]=git('rev-list','--left-right','--count','HEAD...'+ref).split(/\s+/)
  entry.status=ahead+' ahead / '+behind+' behind'
 }catch{entry.status='Fetch unavailable';process.exitCode=1}
 sync.push(entry)
}
const data={date:new Date().toISOString(),projects,sync}
const dest=path.join(root,'Logs','inventory.json')
fs.writeFileSync(dest+'.'+process.pid,JSON.stringify(data))
fs.renameSync(dest+'.'+process.pid,dest)
console.log('Local inventory:',projects.length,sync)