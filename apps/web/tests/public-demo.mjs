import {chromium} from "playwright"
import assert from "node:assert/strict"
const browser=await chromium.launch({channel:'chrome'})
try{
const p=await browser.newPage({viewport:{width:1440,height:1000}})
p.setDefaultTimeout(18000)
p.on('response',r=>{if(r.status()>=400)console.log(r.status(),new URL(r.url()).pathname)})
const button=name=>p.getByRole('button',{name,exact:true})
const shot=async name=>{await p.screenshot({path:'../../phase10-'+name+'.png'});console.log(name)}
await p.goto('http://127.0.0.1:3000')
await button('Enter Demo').waitFor()
await shot('entry')
await button('Enter Demo').click()
await button('Start Product Tour').waitFor()
await shot('dashboard')
await button('Start Product Tour').click()
for(let i=1;i<=11;i++){
await p.getByText('Step '+i+' of 11',{exact:true}).waitFor()
if(i===1||i===8)await shot('step'+i)
if(i<11)await button('Next').first().click()
}
await p.getByText('386 / 400',{exact:true}).waitFor()
await shot('results')
await button('Finish').click()
await p.setViewportSize({width:390,height:844})
await shot('mobile')
assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),390)
await button('Reset Demo').click()
await p.getByRole('heading',{name:'Dashboard'}).waitFor()
console.log('PASS')
}finally{await browser.close()}
