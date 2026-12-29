// Owner initiated, metadata only. Never cache URLs containing credentials.
const {execFileSync}=require('node:child_process')
const path=require('node:path'),fs=require('node:fs')
const raw=execFileSync('gh',['repo','list','Slavs109','--limit','1000','--json','nameWithOwner,visibility,defaultBranchRef,isArchived'],{encoding:'utf8',windowsHide:true})
const projects=JSON.parse(raw).map(r=>({name:r.nameWithOwner,visibility:r.visibility,branch:r.defaultBranchRef?.name||'empty',archived:r.isArchived}))
const data={date:new Date().toISOString(),projects}
fs.writeFileSync(path.join(process.env.STUDIO_ROOT||'C:/GameStudio','Logs','inventory.json'),JSON.stringify(data))
console.log('Local inventory:',projects.length)