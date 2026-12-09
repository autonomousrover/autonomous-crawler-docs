const fs=require('node:fs'),fsp=fs.promises,http=require('node:http'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const {chromium}=require(process.env.R2_PLAYWRIGHT);
const [root,out]=process.argv.slice(2),prefix='https://raw.githubusercontent.com/pwdel/autonomous-crawler-lab/3c6a9e56c2b2158010849db401d04a96ad3782e5/results/mechanical-r2/056-run-01/';
const pins=JSON.parse(fs.readFileSync(path.join(root,'tools/r2-publication/data-pins.json'))),hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const audit={status:'running',source:process.env.GITHUB_SHA,run:process.env.GITHUB_RUN_ID,tools:{playwright:'1.65.2',node:process.version},data:[],controls:[],captures:[],errors:[],research_execution:false};
let browser,server;const pending=[];
const mime={'.html':'text/html','.js':'application/javascript','.css':'text/css','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.svg':'image/svg+xml'};
async function shot(locator,name){const b=await locator.screenshot({type:'jpeg',quality:35,timeout:30000});assert(b.length<220000);await fsp.writeFile(path.join(out,name),b);audit.captures.push({path:name,bytes:b.length,sha256:hash(b),captured_at:new Date().toISOString(),source:audit.source});}
async function observe(context){
 context.on('page',p=>p.on('pageerror',e=>audit.errors.push(String(e))));
 await context.route(prefix+'**',async route=>{
  const p=decodeURIComponent(route.request().url().slice(prefix.length));let r;
  try{assert(pins[p],'Unexpected dataset '+p);r=await route.fetch();assert.equal(r.status(),200);const b=await r.body();assert.equal(b.length,pins[p].bytes,p);assert.equal(hash(b),pins[p].sha256,p);audit.data.push({path:p,bytes:b.length,sha256:hash(b),verification:'Remote response verified before byte-identical browser delivery'});await route.fulfill({response:r,body:b});}
  catch(e){audit.errors.push(p+': '+String(e));await route.abort();}
  finally{if(r)await r.dispose();}
 });
}
async function ready(f,key='nominal-selected'){await f.locator('#status').filter({hasText:'Recorded case · '+key+' ·'}).waitFor({timeout:180000});await f.locator('#meshstate').filter({hasText:'objects'}).waitFor();assert.equal(await f.locator('canvas').count(),1);}
async function check(){
 server=http.createServer((req,res)=>{const decoded=decodeURIComponent(new URL(req.url,'http://localhost').pathname);let p=path.resolve(root,'.'+decoded);if(!p.startsWith(root+path.sep)&&p!==root){res.writeHead(403);res.end();return;}if(decoded.endsWith('/'))p=path.join(p,'index.html');fs.stat(p,(e,s)=>{if(e||!s.isFile()){res.writeHead(404);res.end();return;}res.setHeader('Content-Type',mime[path.extname(p)]||'application/octet-stream');fs.createReadStream(p).pipe(res);});});
 await new Promise(r=>server.listen(0,'127.0.0.1',r));const origin='http://127.0.0.1:'+server.address().port;
 browser=await chromium.launch({executablePath:process.env.MECHANICAL_R2_OWNED_BROWSER,headless:true,chromiumSandbox:true});audit.tools.chromium=browser.version();
 let context=await browser.newContext({viewport:{width:1280,height:900},serviceWorkers:'block'});await observe(context);let page=await context.newPage();await page.goto(origin+'/index.html',{waitUntil:'domcontentloaded'});
 assert.equal(await page.locator('#mechanical-r2').count(),1);await shot(page.locator('#mechanical-r2'),'homepage-section.jpg');
 await page.locator('[data-open-cad]').click();const frame=page.frameLocator('#homepage-r2 iframe');await ready(frame);audit.controls.push('homepage load creates actual recorded 3D frame');
 assert.equal(await frame.locator('#case option').count(),6);const rows=await frame.locator('#rows tr').count();assert(rows>100);audit.inventory_rows=rows;
 const canvas=frame.locator('canvas');await canvas.scrollIntoViewIfNeeded();const before=hash(await canvas.screenshot({type:'jpeg',quality:45})),b=await canvas.boundingBox();
 await page.mouse.move(b.x+b.width*.45,b.y+b.height*.5);await page.mouse.down();await page.mouse.move(b.x+b.width*.6,b.y+b.height*.55,{steps:12});await page.mouse.up();await page.waitForTimeout(300);assert.notEqual(before,hash(await canvas.screenshot({type:'jpeg',quality:45})));audit.controls.push('orbit drag changes rendered view');
 for(const view of ['inside','pack','exploded','complete']){await frame.locator('[data-view="'+view+'"]').click();assert.equal(await frame.locator('[data-view="'+view+'"]').getAttribute('aria-pressed'),'true');audit.controls.push('view '+view);}
 await frame.locator('#section').evaluate(el=>{el.value='45';el.dispatchEvent(new Event('input'));});assert.equal(await frame.locator('#section').inputValue(),'45');audit.controls.push('section plane');await frame.locator('#section').evaluate(el=>{el.value='100';el.dispatchEvent(new Event('input'));});
 await frame.locator('#search').fill('GEA352S60X6GT');assert((await frame.locator('#rows').innerText()).includes('GEA352S60X6GT'));await frame.locator('#rows button').first().click();await ready(frame);assert((await frame.locator('#properties').innerText()).includes('GEA352S60X6GT'));audit.controls.push('battery search locates actual part and MPN');
 await frame.locator('#search').fill('');assert.equal(await frame.locator('#rows tr').count(),rows);audit.controls.push('clear search restores complete parts register');
 for(const key of ['worst-supplier-print-tolerance','service-extraction','old-box-negative-control','commercial-comparator','larger-pack-adverse','nominal-selected']){await frame.locator('#case').selectOption(key);await ready(frame,key);audit.controls.push('case '+key);}
 await frame.locator('[data-view="inside"]').click();await shot(frame.locator('.workspace'),'desktop-viewer.jpg');
 await frame.locator('#visibility summary').click();const checkbox=frame.locator('#groups input').first();await checkbox.uncheck();assert.equal(await checkbox.isChecked(),false);await frame.locator('#reset').click();assert.equal(await checkbox.isChecked(),true);audit.controls.push('visibility and reset');
 await page.goto(origin+'/engineering/ai-mechanical-review.html');assert((await page.locator('main').innerText()).includes('does not demonstrate that a huge triangle mesh'));audit.controls.push('sourced analysis available');await context.close();
 context=await browser.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true,serviceWorkers:'block'});await observe(context);page=await context.newPage();await page.goto(origin+'/engineering/mechanical-r2/index.html');await ready(page);assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'mobile horizontal overflow');await page.locator('[data-view="inside"]').click();await shot(page.locator('.viewer'),'mobile-viewer.jpg');audit.controls.push('mobile rendered and inside control, no overflow');await context.close();
 await Promise.all(pending);assert(audit.data.some(x=>x.path==='mesh.json.gz'));assert.equal(audit.errors.length,0,JSON.stringify(audit.errors));audit.status='passed';
}
(async()=>{try{await check();}catch(e){audit.status='failed';audit.failure=String(e);process.exitCode=1;}finally{if(browser)await browser.close();if(server)await new Promise(r=>server.close(r));await fsp.writeFile(path.join(out,'capture-audit.json'),JSON.stringify(audit,null,2)+'\n');console.log(JSON.stringify({status:audit.status,controls:audit.controls.length,data:audit.data.length,captures:audit.captures.length}));}})();
