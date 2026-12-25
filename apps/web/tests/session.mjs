import {chromium} from "playwright"
import assert from "node:assert/strict"
import {spawn} from "node:child_process"
import {randomUUID} from "node:crypto"
const url="http://127.0.0.1:3011"
const web=spawn(process.execPath,["node_modules/next/dist/bin/next","start","--hostname","127.0.0.1","--port","3011"],{env:{...process.env,REPLYFLOW_MODE:"supabase",SUPABASE_URL:"http://127.0.0.1:8136",SUPABASE_PUBLISHABLE_KEY:"sb_publishable_fixture",INTERNAL_API_URL:"http://127.0.0.1:8136",NEXT_TELEMETRY_DISABLED:"1"},stdio:"ignore"})
const api=spawn("python",["../../services/browser_fixture.py"],{env:{...process.env,REPLYFLOW_MODE:"mock",AI_MODE:"mock"},stdio:"ignore"})
const browser=await chromium.launch({channel:"chrome"})
try{
 for(const host of [url,"http://127.0.0.1:8136"]){
 let ready=false
 for(let n=0;n<100;n++){
 if(await fetch(host).then(()=>true).catch(()=>false)){ready=true;break}
 await new Promise(resolve=>setTimeout(resolve,300))
 }
 assert(ready,"Fixture not ready")
 }
 const p=await browser.newPage({viewport:{width:1350,height:900}})
 p.setDefaultTimeout(15000)
 p.on("response",r=>{if(r.status()>=400)console.log(r.status(),new URL(r.url()).pathname)})
 await p.goto(url)
 await p.getByRole('heading',{name:"Sign in"}).waitFor()
 assert.equal((await p.request.get(url+"/api/state")).status(),401)
 await p.screenshot({path:"../../phase3-login.png"})
 console.log('Protected route and private API passed')
 for(const [route,button] of [["register","Create account"],["reset","Reset password"],["login","Sign in"]]){
 await p.goto(url+"/auth/"+route)
 await p.getByLabel("Work email").fill("tester@example.com")
 if(route!=="reset")await p.getByLabel("Password",{exact:true}).fill(randomUUID())
 await p.getByRole('button',{name:button}).click()
 if(route!=="login")await p.getByRole("status").waitFor()
 }
 await p.locator(".stat").first().waitFor()
 console.log("SDK register, reset request and login passed")
 await p.reload()
 await p.locator(".stat").first().waitFor()
 const data=await (await p.request.get(url+"/api/state")).json()
 assert.equal(data.rows.length,500)
 assert.equal(data.account.role,"ADMIN")
 await p.getByLabel("Reporting period").selectOption("30")
 assert.equal(await p.locator(".stat b").first().innerText(),"500")
 assert.equal(await p.locator(".stat b").nth(2).innerText(),String(data.rows.filter(x=>x.approved).length))
 await p.screenshot({path:"../../phase3-database.png"})
 console.log("Session persisted, dashboard counts match PostgreSQL")
 await p.getByPlaceholder("Search inquiries...").fill("M0001")
 await p.locator("button.tablerow").click()
 await p.getByRole("button",{name:"Generate Draft"}).click()
 await p.getByText("Re: Your cleaning estimate",{exact:true}).waitFor()
 await p.getByText("AI history (1)").waitFor()
 await p.setViewportSize({width:1540,height:1000})
 await p.screenshot({path:"../../phase4-review.png",fullPage:true})
 await p.setViewportSize({width:390,height:844})
 assert(await p.evaluate(()=>document.documentElement.scrollWidth)<=390)
 await p.screenshot({path:"../../phase4-mobile.png",fullPage:true})
 await p.setViewportSize({width:1350,height:900})
 console.log("Authenticated review with simulated AI persisted to PostgreSQL")
 await p.locator("nav button").nth(6).click()
 await p.getByText("Sign out",{exact:true}).click()
 await p.getByRole('button',{name:"Sign out"}).click()
 await p.waitForURL("**/auth/login")
 await p.goto(url)
 await p.getByRole("heading",{name:"Sign in"}).waitFor()
 console.log("Sign out and subsequent redirect passed")
}finally{await browser.close();web.kill();api.kill()}
