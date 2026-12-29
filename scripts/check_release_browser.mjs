import fs from 'node:fs/promises';
import {createRequire} from 'node:module';
import {randomUUID} from 'node:crypto';
const require=createRequire(import.meta.url);
const {chromium}=require('C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1221-1159-0_26.1221.1159.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/playwright');
const browser=await chromium.launch({headless:true,executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe'});
const results=[];
const base='http://127.0.0.1:5180'; // Disposable checkout, never the user's account database.
const probe=await browser.newContext();
let ready=false;
for(let attempt=0;attempt<60;attempt++){
 try {const r=await probe.request.get(base+'/api/health',{timeout:2000}); if(r.ok()){ready=true;break;}}catch{}
 await new Promise(resolve=>setTimeout(resolve,1000));
}
await probe.close();
if(!ready){await browser.close();throw Error('Disposable server did not become ready');}
try {
 for(const width of [1366,390]) {
  const context=await browser.newContext({viewport:{width,height:900}});
  const page=await context.newPage(); const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto(base+'/#login',{waitUntil:'domcontentloaded'});
  await page.getByRole('heading',{name:'Welcome back',exact:true}).waitFor({timeout:60000});
  const response=await context.request.post(base+'/api/auth/register',{headers:{Origin:base},data:{email:`release-${randomUUID()}@example.test`,password:randomUUID()+'Aa1'}});
  if(!response.ok())throw Error('Isolated account creation failed: '+response.status());
  const user=await response.json();
  const saved=await context.request.put(base+'/api/auth/workspace',{headers:{Origin:base},data:{owner:user.id,revision:0,profile:'Release check',dark:false,format:'PDF',enabledAlerts:{high:true,watch:true,info:true},portfolios:[{id:'core',name:'Release test',market:'demo',holdings:[{id:'VYRA',shares:10}]}],watchlists:[]}});
  if(!saved.ok())throw Error('Isolated workspace failed: '+saved.status());
  await page.reload();
  await page.evaluate(()=>{location.hash='#dashboard'});
  await page.getByRole('heading',{name:'Market overview',exact:true}).waitFor({timeout:60000});
  await page.evaluate(()=>{location.hash='#model-performance'});
  for(const name of ['Prospective validation','Graph learning experiment','Supplier disruption study'])
    await page.getByRole('heading',{name,exact:true}).waitFor({timeout:60000});
  await page.getByRole('cell',{name:'Historical event rate',exact:true}).waitFor({timeout:30000});
  await page.getByRole('cell',{name:'Earlier-event guard',exact:true}).waitFor({timeout:30000});
  await page.getByRole('heading',{name:/2026 evaluation/}).waitFor({timeout:90000});
  await page.getByRole('heading',{name:'Market-regime model comparison',exact:true}).waitFor({timeout:60000});
  const size=await page.evaluate(()=>({width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}));
  if(size.scroll>size.width+2)throw Error('Horizontal overflow: '+JSON.stringify(size));
  await page.screenshot({path:`.local/release-browser-${width}.png`,fullPage:true});
  if(errors.length)throw Error(errors.join('; '));
  results.push({width,passed:true,checks:['authenticated temporary account','model page','prospective ledger','all four model labels','complete catalog and research loaded','no page errors','no page-level horizontal overflow']});
  await context.close();
 }
}finally{await browser.close();}
await fs.writeFile('documentation/browser-release-check.json',JSON.stringify({method:'Real headless Chrome via Playwright; temporary accounts in a disposable checkout on port 5180',results},null,2));
console.log(results);
