// Tailscale Serve forwards encrypted tailnet traffic and supplies a PROXY v1 source address on loopback.
const fs=require('node:fs'),path=require('node:path'),net=require('node:net'),http=require('node:http')
const crypto=require('node:crypto'),{execFile}=require('node:child_process')
const key=crypto.randomBytes(24).toString('hex')
const file=path.join(__dirname,'phone-approval.json')
let host='',owner='',validUntil=0,peers=[],approved=''
try{approved=JSON.parse(fs.readFileSync(file,'utf8')).id||''}catch{}
function update(state){
 const self=state.Self
 if(state.BackendState!=='Running'||!self.Online||!self.UserID||!self.DNSName){validUntil=0;return}
 owner=String(self.UserID)
 host=self.TailscaleIPs?.find(ip=>net.isIPv4(ip))+':8080'
 if(host==='undefined:8080'){validUntil=0;return}
 peers=Object.values(state.Peer||{}).filter(p=>p.ID&&p.UserID&&String(p.UserID)===owner&&/^(android|ios)$/i.test(p.OS)&&!p.Tags?.length&&!p.Expired)
 validUntil=Date.now()+60000
}
function refresh(){
 execFile(path.join(process.env.ProgramFiles,'Tailscale','tailscale.exe'),['status','--json'],{windowsHide:true,timeout:12000},(e,data)=>{
  try{if(e)throw e;update(JSON.parse(data))}catch{validUntil=0}
 })
}
function allowed(ip){
 return !!approved&&Date.now()<validUntil&&peers.some(p=>p.ID===approved&&p.TailscaleIPs.includes(ip))
}
function settings(req,res){
 const reply=(status,obj)=>res.writeHead(status,{'Content-Type':'application/json'}).end(JSON.stringify(obj))
 if(req.phoneIP)return reply(403,{})
 if(req.method==='GET')return reply(200,{key,url:host?'http://'+host+'/':'',valid:Date.now()<validUntil,
  approved,devices:peers.map(p=>({id:p.ID,name:p.HostName,os:p.OS,online:p.Online,ip:p.TailscaleIPs[0]}))})
 if(req.method!=='POST'||req.headers['x-studio-pair']!==key)return reply(403,{})
 let body=''
 req.on('data',chunk=>{if(body.length<256)body+=chunk})
 req.on('end',()=>{
  let id
  try{id=JSON.parse(body).id}catch{}
  if(id!==''&&!(Date.now()<validUntil&&peers.some(p=>p.ID===id&&p.Online)))return reply(403,{})
  try{fs.writeFileSync(file,JSON.stringify({id}),{mode:0o600});approved=id;reply(200,{saved:true})}
  catch{reply(503,{})}
 })
}
function start(handler){
 refresh();setInterval(refresh,20000)
 const inbound=http.createServer((req,res)=>{
  const ip=req.socket.studioSource
  if(!allowed(ip)||req.headers.host!==host||['/phone','/health'].includes(req.url)){
   return res.writeHead(403,{'Cache-Control':'no-store','Content-Type':'text/plain'}).end('Device not approved. Open Studio on your PC and authorize this phone.')
  }
  if(req.url==='/state'&&req.method==='GET')res.once('finish',()=>{
   if(res.statusCode===200){
    try{fs.writeFileSync(path.join(process.env.STUDIO_ROOT||'C:/GameStudio','Logs','phone-last-view.json'),JSON.stringify({at:new Date().toISOString(),status:200}))}catch{}
   }
  })
  req.phoneIP=ip
  req.studioHost=host
  handler(req,res)
 })
 const listener=net.createServer(socket=>{
  socket.on('error',()=>{})
  socket.setTimeout(10000,()=>socket.destroy())
  let data=Buffer.alloc(0)
  function parse(chunk){
   data=Buffer.concat([data,chunk])
   const index=data.indexOf('\r\n')
   if(index<0){if(data.length>108)socket.destroy();return}
   const match=/^PROXY TCP([46]) ([a-f0-9:.]+) [a-f0-9:.]+ \d+ 4181$/i.exec(data.subarray(0,index).toString('ascii'))
   if(index>106||!match||net.isIP(match[2])!==Number(match[1]))return socket.destroy()
   socket.pause();socket.off('data',parse)
   socket.studioSource=match[2]
   if(data.length>index+2)socket.unshift(data.subarray(index+2))
   inbound.emit('connection',socket);socket.resume()
  }
  socket.on('data',parse)
 })
 listener.listen(4181,'127.0.0.1')
 return listener
}
module.exports={settings,start}