const {chromium}=require('playwright-core'),assert=require('node:assert/strict')
;(async()=>{
const b=await chromium.launch({executablePath:process.env.CHROME_BIN})
try{
 const p=await b.newPage({viewport:{width:1400,height:900}})
 const errors=[];p.on('pageerror',e=>errors.push(String(e)))
 await p.goto(process.argv[2]);await p.waitForSelector('#patch',{timeout:4000})
 await p.click('#issues');assert((await p.locator('tbody tr').count())>0)
 const first=await p.locator('tbody a').first().getAttribute('href');assert(first.includes('#page='))
 assert((await p.request.get(new URL(first,p.url()).href)).ok())
 const prompt=await p.evaluate(()=>{let dt=new DataTransfer();document.querySelector('#task').dispatchEvent(new DragEvent('dragstart',{dataTransfer:dt}));return dt.getData('text/plain')})
 assert.match(prompt,/PortableBroadcast\/go bc-/)
 await p.click('#patch');await p.waitForSelector('#download')
 await p.click('#fixed');assert((await p.locator('tbody tr').count())>4)
 const [download]=await Promise.all([p.waitForEvent('download'),p.click('#download')]);assert.equal(await download.failure(),null)
 await p.click('#all');await p.screenshot({path:process.argv[3]})
 console.log(await p.innerText('#kpis'));assert.deepEqual(errors,[])
}finally{await b.close()}
})()
