// Isolated identity fixture, no network share or real approvals.
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net')
const {EventEmitter}=require('node:events'),assert=require('node:assert/strict')
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'phone-test-'))
const unit=path.join(dir,'phone.cjs')
fs.writeFileSync(unit,fs.readFileSync(path.join(__dirname,'phone.cjs'),'utf8').replace('listen(4181','listen(0'))
const cp=require('node:child_process')
cp.execFile=(...args)=>args.at(-1)(null,JSON.stringify({BackendState:'Running',Self:{Online:true,UserID:1,DNSName:'test.example.',TailscaleIPs:['100.66.0.3']},
 Peer:{a:{ID:'phone',OS:'android',Online:true,UserID:1,TailscaleIPs:['100.66.0.1']},b:{ID:'other',OS:'iOS',Online:true,UserID:2,TailscaleIPs:['100.66.0.2']}}}))
const phone=require(unit)
const listener=phone.start((req,res)=>res.end('authorized'))
function local(body,key){
 let result
 const req=Object.assign(new EventEmitter(),{method:body?'POST':'GET',headers:{'x-studio-pair':key}})
 phone.settings(req,{writeHead(code){result={code};return this},end(text){result.data=JSON.parse(text)}})
 if(body){req.emit('data',JSON.stringify(body));req.emit('end')}
 return result
}
function visit(addr,url='/'){
 return new Promise((resolve,reject)=>{
  const sock=net.connect(listener.address().port,'127.0.0.1',()=>sock.write('PROXY TCP4 '+addr+' 100.66.0.3 43000 4181\r\nGET '+url+' HTTP/1.1\r\nHost: 100.66.0.3:8080\r\nConnection: close\r\n\r\n'))
  let data='';sock.on('data',c=>data+=c);sock.on('error',reject);sock.on('end',()=>resolve(data))
 })
}
listener.on('listening',async()=>{
 try{
  const {key,devices}=local().data
  assert.equal(devices.length,1)
  assert.match(await visit('100.66.0.1'),/403/)
  assert.equal(local({id:'other'},key).code,403)
  assert.equal(local({id:'phone'},'bad').code,403)
  assert.equal(local({id:'phone'},key).code,200)
  assert.match(await visit('100.66.0.1'),/authorized/)
  assert.match(await visit('100.66.0.1','/phone'),/403/)
  assert.match(await visit('100.66.0.2'),/403/)
  local({id:''},key)
  assert.match(await visit('100.66.0.1'),/403/)
  console.log('PASS owner check, explicit device grant, wrong device, local-only settings and revocation')
  process.exit(0)
 }catch(err){console.error(err);process.exit(1)}
})