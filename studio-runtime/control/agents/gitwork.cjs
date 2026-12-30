'use strict'
// Git isolation. Agents get a worktree and never the owner's checkout. Nothing here pushes, or touches main.
const fs=require('node:fs'),path=require('node:path')
const {execFileSync}=require('node:child_process')
const S=require('./store.cjs')
const INTEGRATION='studio/integration'
const git=(dir,...args)=>execFileSync('git',['-C',dir,'-c','core.longpaths=true','-c','core.hooksPath=NUL',...args],
 {encoding:'utf8',windowsHide:true,timeout:120000,maxBuffer:67108864,stdio:['ignore','pipe','pipe'],env:{...process.env,GIT_TERMINAL_PROMPT:'0',GIT_EDITOR:'true'}}).trim()
const attempt=(...a)=>{try{return {ok:true,out:git(...a)}}catch(e){return {ok:false,out:String(e.stdout||'')+String(e.stderr||e.message)}}}
const repo=project=>S.at('Repositories',project)
const treeOf=(project,name)=>S.at('Worktrees',project,name)
const branchOf=task=>'studio/task-'+task.id.slice(0,8)
const has=(dir,ref)=>attempt(dir,'rev-parse','--verify','--quiet',ref+'^{commit}').ok
// Build output and credentials never enter an automatic commit, whatever the project ignores.
const excludes=['build/','.gradle/','.godot/','node_modules/','__pycache__/','*.apk','*.aab','*.jks','*.keystore','*.p12','*.pem','.env','local.properties','.studio-task.md']
function excludeFile(){
 const f=S.at('Cache','agent-excludes');fs.mkdirSync(path.dirname(f),{recursive:true})
 if(!fs.existsSync(f))fs.writeFileSync(f,excludes.join('\n')+'\n')
 return f.replace(/\\/g,'/')
}
function integration(project){
 const dir=treeOf(project,'integration'),src=repo(project)
 const head=git(src,'rev-parse','HEAD')
 if(!fs.existsSync(path.join(dir,'.git'))){
  git(src,'worktree','prune')
  git(src,'worktree','add',...(has(src,'refs/heads/'+INTEGRATION)?[dir,INTEGRATION]:['-b',INTEGRATION,dir,head]))
 }
 if(!attempt(dir,'merge-base','--is-ancestor',head,'HEAD').ok){ // the owner or an interactive session moved on
  const r=merge(dir,head,'Bring '+project+' up to date with '+head.slice(0,8))
  if(r!=='merged')S.event('conflict',project+' integration could not take the current checkout: '+r)
 }
 return dir
}
function merge(dir,ref,message){
 if(attempt(dir,'merge-base','--is-ancestor',ref,'HEAD').ok)return 'merged'
 if(git(dir,'status','--porcelain','--untracked-files=no'))return 'integration worktree has edits'
 const r=attempt(dir,'merge','--no-ff','-m',message,ref)
 if(r.ok)return 'merged'
 const files=attempt(dir,'diff','--name-only','--diff-filter=U').out
 attempt(dir,'merge','--abort')
 return 'conflict in '+(files.split('\n').join(', ')||'unknown files')
}
function worktree(task){
 const dir=treeOf(task.project,task.id.slice(0,8)),branch=branchOf(task),src=repo(task.project)
 const base=integration(task.project)
 if(!fs.existsSync(path.join(dir,'.git'))){
  git(src,'worktree','prune')
  git(src,'worktree','add',...(has(src,'refs/heads/'+branch)?[dir,branch]:['-b',branch,dir,INTEGRATION]))
 }else if(task.conflict&&!git(dir,'status','--porcelain','--untracked-files=no'))attempt(dir,'merge','--no-ff','-m','Merge verified work',git(base,'rev-parse','HEAD')) // leaves markers for the agent
 return {dir,branch}
}
// Saves whatever the agent left, including after a crash, so another agent can continue from it.
function checkpoint(dir,message){
 try{
  // Judge the tree the agent left before staging: git add would mark conflicts as resolved.
  const found=attempt(dir,'grep','-lE','^(<<<<<<<|>>>>>>>) '),both=found.ok?found.out:'' // exits 1 when nothing matches
  if(both&&attempt(dir,'rev-parse','--verify','--quiet','MERGE_HEAD').ok)return {error:'Conflict markers remain in '+both.split('\n').join(', ')}
  git(dir,'-c','core.excludesFile='+excludeFile(),'add','-A')
  const files=git(dir,'diff','--cached','--name-only').split('\n').filter(Boolean)
  const merging=attempt(dir,'rev-parse','--verify','--quiet','MERGE_HEAD').ok
  if(!files.length&&!merging)return {commit:git(dir,'rev-parse','HEAD'),files}
  const added=git(dir,'diff','--cached','-U0','--no-color').split('\n').filter(l=>l.startsWith('+')).join('\n')
  if(S.secret.test(added)){git(dir,'reset','-q');return {error:'Possible credential in the changes. Nothing was committed; review the worktree.'}}
  git(dir,'commit','-q','-m',message)
  return {commit:git(dir,'rev-parse','HEAD'),files}
 }catch(e){return {error:'Checkpoint failed: '+S.redact(e.stderr||e.message).slice(0,300)}}
}
// Only after its commits are merged. The branch stays.
function discard(project,dir){if(path.basename(path.dirname(path.dirname(dir)))==='Worktrees'&&path.basename(dir)!=='integration')attempt(repo(project),'worktree','remove','--force',dir)}
const summary=(dir,base)=>attempt(dir,'diff','--stat','--stat-count=40',base+'...HEAD').out
module.exports={git,attempt,repo,integration,merge,worktree,checkpoint,discard,summary,branchOf,treeOf,has,INTEGRATION}
