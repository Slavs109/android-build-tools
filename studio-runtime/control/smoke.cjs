const {chromium}=require('playwright-core')
const assert=require('node:assert/strict')
const url='http://127.0.0.1:4180'
async function test(){
 const browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
 try{
 const page=await browser.newPage()
 const errors=[]
 page.on('pageerror',e=>errors.push(String(e)))
 page.on('console',m=>{if(m.type()==='error'&&!m.text().includes('404'))errors.push(m.text())})
 await page.goto(url)
 await page.locator('#repos .row').first().waitFor()
 await page.locator('#pair h2').waitFor()
 await page.locator('#act-form button:enabled').waitFor()
 const actions=await (await page.request.get(url+'/actions')).json()
 assert.equal(await page.locator('[data-job="check"]').isDisabled(),!!actions.current)
 assert.equal((await page.request.post(url+'/actions',{data:{action:'check'}})).status(),403)
 const state=await (await page.request.get(url+'/state')).json()
 if(state.runs.length)assert.equal(await page.locator('#runs .row').count(),state.runs.length)
 if(state.tasks.includes('<!--inventory-->')||state.inventory)assert.ok(await page.locator('#inventory .row').count())
 assert.equal((await page.request.get(url+'/state',{headers:{Host:'other.invalid'}})).status(),403)
 assert.equal((await page.request.post(url+'/state')).status(),403)
 assert.equal((await page.request.get(url+'/server.cjs')).status(),404)
 for(const width of [1280,375]){
 await page.setViewportSize({width,height:820})
 assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 }
 await page.setViewportSize({width:1280,height:800})
 await page.locator('header a').click()
 const first=page.locator('section').first()
 await first.locator('output').filter({hasText:/Static|bones/}).waitFor()
 assert.equal(await page.locator('canvas').count(),2)
 await first.locator('.pose summary').click()
 await first.getByText('Pending',{exact:true}).click()
 await page.locator('li').waitFor()
 await page.goto(url)
 await page.locator('#art .row').first().waitFor()
 assert.deepEqual(errors,[])
 console.log('PASS desktop, mobile, host, methods, file isolation, artwork request')
 }finally{await browser.close()}
}
test().catch(e=>{console.error(e);process.exitCode=1})