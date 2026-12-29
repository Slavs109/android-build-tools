// Read-only. Never register a runner from the developer account or its checkout.
const {execFileSync}=require('node:child_process')
const repo=process.argv[2]
function requireCondition(pass,reason){if(!pass){console.error('BLOCKED '+reason);process.exit(1)}}
requireCondition(/^Slavs109\/[a-zA-Z0-9_-]+$/.test(repo),'Specify an owner-controlled repository')
function api(path){
 try{return JSON.parse(execFileSync('gh',['api','repos/'+repo+path],{encoding:'utf8',stdio:['ignore','pipe','ignore']}))}
 catch{requireCondition(false,'Unable to verify '+path)}
}
const r=api('')
requireCondition(r.private&&r.visibility==='private'&&!r.fork,'Runner must use a dedicated private non-fork repository')
requireCondition(r.full_name==='Slavs109/studio-runner-control','Unexpected controller repository')
requireCondition(!r.allow_forking,'Disable forking')
requireCondition(api('/branches/'+encodeURIComponent(r.default_branch)).protected,'Protect default branch')
const writers=api('/collaborators?per_page=100')
requireCondition(writers.length<100&&writers.every(c=>!c.permissions.push||c.login==='Slavs109'),'Review repository writers')
const workflows=api('/actions/workflows')
requireCondition(workflows.total_count===1&&workflows.workflows[0].path==='.github/workflows/studio.yml','Unexpected workflow inventory')
const path=workflows.workflows[0].path
const contents=Buffer.from(api('/contents/'+path).content,'base64')
const expected=require('node:fs').readFileSync(require('node:path').join(__dirname,'studio.yml.example'))
requireCondition(contents.toString().replaceAll('\r','')===expected.toString().replaceAll('\r',''),'Workflow differs from trusted template')
console.log('Repository checks passed. Requires manual review of refs, Actions permissions and isolated single-job VM before registration.')