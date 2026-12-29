const {chromium}=require('playwright-core')
const fs=require('node:fs')
const http=require('node:http')
const assert=require('node:assert/strict')
function animatedFixture(){
  const bin=Buffer.from(new Float32Array([0,0,0,1,0,0,0,1,0,0,1,0,0,0,0,1,0]).buffer)
  const data=JSON.stringify({
    asset:{version:'2.0'},scene:0,scenes:[{nodes:[0]}],nodes:[{mesh:0,name:'Helmet'}],
    meshes:[{primitives:[{attributes:{POSITION:0}}]}],
    buffers:[{byteLength:bin.length}],
    bufferViews:[[0,36],[36,8],[44,24]].map(([byteOffset,byteLength])=>({buffer:0,byteOffset,byteLength})),
    accessors:[{type:'VEC3',count:3,min:[0,0,0],max:[1,1,0]},{type:'SCALAR',count:2,min:[0],max:[1]},{type:'VEC3',count:2}]
      .map((a,bufferView)=>({...a,bufferView,componentType:5126})),
    animations:[{name:'Bounce',samplers:[{input:1,output:2}],channels:[{sampler:0,target:{node:0,path:'translation'}}]}]
  })
  const json=Buffer.from(data.padEnd(Math.ceil(data.length/4)*4))
  const words=(...n)=>Buffer.from(new Uint32Array(n).buffer)
  return Buffer.concat([words(0x46546c67,2,28+json.length+bin.length,json.length,0x4e4f534a),json,words(bin.length,0x004e4942),bin])
}
const server=http.createServer((req,res)=>{
  const file=req.url.slice(1)||'index.html'
  if(file==='favicon.ico')return res.writeHead(204).end()
  if(!['index.html','army-models.js','lab.js','lab.css'].includes(file))return res.writeHead(404).end()
  res.setHeader('content-type',file.endsWith('.js')?'text/javascript':file.endsWith('.css')?'text/css':'text/html')
  res.end(fs.readFileSync(__dirname+'/'+file))
})
server.listen(0,'127.0.0.1',async()=>{
  let browser
  try{
    browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
    const page=await browser.newPage()
    page.on('pageerror',e=>console.error(e))
    page.on('console',m=>{if(m.type()==='error') console.error(m.text())})
    await page.goto('http://127.0.0.1:'+server.address().port)
    const first=page.locator('section').first()
    await first.locator('output').filter({hasText:'Static'}).or(first.locator('output').filter({hasText:'bones'})).waitFor({timeout:15000})
    assert.equal(await page.locator('canvas').count(),2)
    await first.locator('summary').click()
    await first.locator('.parts input').first().uncheck()
    await first.locator('textarea').fill('Test only')
    await first.getByText('Pending',{exact:true}).click()
    await page.locator('li').waitFor()
    await page.reload()
    await page.locator('li').filter({hasText:'Test only'}).waitFor()
    await first.locator('output').filter({hasText:'bones'}).waitFor()
    await first.locator('.versions').selectOption('q')
    await first.locator('button').filter({hasText:'Approved'}).click()
    await page.locator('li').filter({hasText:'Queen'}).waitFor()
    await first.locator('input[type=file]').setInputFiles({name:'Helmet.glb',mimeType:'model/gltf-binary',buffer:animatedFixture()})
    await first.locator('output').filter({hasText:'1 clips'}).waitFor()
    await first.locator('.play').click()
    assert.equal(await first.locator('.play').textContent(),'Play')
    await page.reload()
    await first.locator('output').filter({hasText:'bones'}).waitFor()
    await first.locator('.versions').selectOption({index:6})
    await first.locator('output').filter({hasText:'1 clips'}).waitFor()
    console.log('PASS GLB import, animation pause and persisted version reload')
    console.log('PASS two model views, mesh control, persisted review, switched source and approved version in temporary profile')
  }catch(e){console.error(e);process.exitCode=1}
  finally{await browser?.close();server.close()}
})
