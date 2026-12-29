// Requires the disposable checkout on port 5180. Never use an owner's database.
import fs from 'node:fs/promises';
import {createRequire} from 'node:module';
import {randomUUID} from 'node:crypto';
const require=createRequire(import.meta.url);
const {chromium}=require(process.env.RR_PLAYWRIGHT_PATH || 'playwright');
const base='http://127.0.0.1:5180';
const browser=await chromium.launch({headless:true,channel:'chrome'});
const results=[];
try {
  for(const width of [320,1366]) {
    const context=await browser.newContext({viewport:{width,height:844}});
    const page=await context.newPage();
    const errors=[];
    page.on('pageerror',error=>errors.push(error.message));
    const response=await context.request.post(base+'/api/auth/register',{headers:{Origin:base},data:{email:`price-status-${randomUUID()}@example.test`,password:randomUUID()+'Aa1'}});
    if(!response.ok())throw Error('Disposable account creation failed');
    const user=await response.json();
    const saved=await context.request.put(base+'/api/auth/workspace',{headers:{Origin:base},data:{owner:user.id,revision:0,profile:'Price status check',dark:false,format:'PDF',enabledAlerts:{high:true,watch:true,info:true},portfolios:[{id:'core',name:'Exchange test',market:'exchange',holdings:[]}],watchlists:[{id:'market',name:'Test list',symbols:[],alerts:{}}]}});
    if(!saved.ok())throw Error('Disposable workspace creation failed');
    const providers=await (await context.request.get(base+'/api/provider/status')).json();
    if(providers.quotes!==false)throw Error('Test server must not have a configured quote provider');
    await page.goto(base+'/#dashboard');
    await page.getByText('Live market feed unavailable.',{exact:true}).waitFor({timeout:60000});
    await page.evaluate(()=>{location.hash='#companies'});
    await page.getByText('Live quotes unavailable.',{exact:true}).waitFor({timeout:60000});
    const region=page.getByRole('region',{name:'Scrollable stock results'});
    await region.locator('tbody th button').first().click();
    await page.getByRole('heading',{name:'Live quotes unavailable',exact:true}).waitFor();
    await page.evaluate(()=>{location.hash='#data-sources'});
    await page.getByText('Saved exchange data · Separate demo examples',{exact:true}).waitFor();
    await page.evaluate(()=>{location.hash='#profile'});
    await page.getByText('Google sign-in is not configured on this installation. Use your email and password to sign in.',{exact:true}).waitFor();
    await page.getByText('SMTP delivery is unavailable on this installation.',{exact:true}).waitFor();
    const layout=await page.evaluate(()=>({width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}));
    if(layout.scroll>layout.width+2)throw Error('Phone overflow '+JSON.stringify(layout));
    if(errors.length)throw Error(errors.join('; '));
    results.push({width,passed:true,checks:['no quote provider configured','dashboard saved-price warning','stock table warning','stock details warning','mixed real/demo source labels','public Google/SMTP unavailable states','no page errors or page overflow']});
    await context.close();
  }
} finally { await browser.close(); }
await fs.writeFile('documentation/price-status-browser-check.json',JSON.stringify({method:'Real Chrome, synthetic accounts in a disposable checkout, no provider credentials',results},null,2)+'\n');
console.log(JSON.stringify(results));
