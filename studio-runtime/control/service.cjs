// Per-user supervisor. Only a child created here can be restarted.
const fs=require('node:fs'),path=require('node:path'),{spawn}=require('node:child_process')
const root=process.env.STUDIO_ROOT||'C:/GameStudio'
const logs=path.join(root,'Logs'),port=4180
const report=path.join(logs,'controller-health.json')
const events=path.join(logs,'controller-events.log')
let server,failures=0,bad=0,checking=false,started,refreshing=false
function event(message){
 if(fs.existsSync(events)&&fs.statSync(events).size>1048576)fs.renameSync(events,events+'.old')
 fs.appendFileSync(events,new Date().toISOString()+' '+message+'\n')
}
function status(state){
 fs.writeFileSync(report,JSON.stringify({state,pid:server?.pid,updated:new Date().toISOString(),failures}))
}
function launch(){
 started=Date.now();bad=0
 server=spawn(process.execPath,[path.join(__dirname,'server.cjs')],{windowsHide:true,cwd:__dirname,stdio:['ignore','ignore','pipe']})
 let collision=false
 server.stderr.on('data',data=>{if(data.toString().includes('EADDRINUSE'))collision=true})
 event('Started local server '+server.pid)
 server.on('error',()=>event('Unable to start server'))
 server.once('close',()=>{
  server=null
  if(collision){event('Port already occupied. Leaving existing process intact.');process.exit(1)}
  if(Date.now()-started>120000)failures=0
  failures++;status('recovering');event('Unexpected exit. Restart '+failures)
  if(failures>=4){status('manual review');event('Recovery limit reached');process.exit(1)}
  setTimeout(launch,2000*2**(failures-1))
 })
}
async function probe(){
 if(!server||checking)return
 checking=true
 const current=server
 try{
  const r=await fetch('http://127.0.0.1:'+port+'/health',{signal:AbortSignal.timeout(12000)})
  if(!r.ok||(await r.json()).pid!==current.pid)throw Error()
  bad=0;status('healthy')
 }catch{
  if(current===server&&++bad>=3){event('Three failed health checks');current.kill()}
 }finally{checking=false}
}
function refresh(){
 if(refreshing)return
 refreshing=true
 const job=spawn(process.execPath,[path.join(__dirname,'inventory.cjs')],{windowsHide:true,cwd:__dirname,stdio:'ignore',timeout:120000})
 job.on('error',()=>event('Inventory process unavailable'))
 job.on('close',code=>{refreshing=false;event(code===0?'Inventory synchronized':'Inventory refresh failed. Last snapshot retained.')})
}
let monitoring=false
function monitor(){
 if(monitoring)return
 monitoring=true
 const worker=spawn(process.execPath,[path.join(__dirname,'monitor.cjs')],{windowsHide:true,cwd:__dirname,stdio:'ignore',timeout:75000})
 worker.on('error',()=>event('Monitor unavailable'))
 worker.once('close',code=>{monitoring=false;if(code)event('Monitor failed. Retrying next interval.')})
}
launch()
setTimeout(monitor,7000);setInterval(monitor,120000)
setTimeout(probe,4000);setInterval(probe,30000)
setTimeout(refresh,30000);setInterval(refresh,30*60*1000)