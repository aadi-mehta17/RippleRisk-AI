// Synthetic accounts only, against the disposable marked checkout on port 5180.
import fs from 'node:fs/promises';
import {createRequire} from 'node:module';
import {randomUUID} from 'node:crypto';
const require=createRequire(import.meta.url);
const {chromium}=require(process.env.RR_PLAYWRIGHT_PATH||'playwright');
const base='http://127.0.0.1:5180';
const browser=await chromium.launch({headless:true,channel:'chrome'});
const results=[];
try {
  for(const width of [390,1366]) {
    const context=await browser.newContext({viewport:{width,height:844}});
    const page=await context.newPage();
    await page.clock.install();
    const errors=[];
    page.on('pageerror',error=>errors.push(error.message));
    await page.goto(base+'/#login');
    await page.getByRole('button',{name:'Forgot password?',exact:true}).waitFor();
    if(await page.getByText(/Use the account you created on this shared dashboard/).count())throw Error('Long shared-account explanation returned on login');
    const credentials={email:`share-refresh-${randomUUID()}@example.test`,password:randomUUID()+'Aa1'};
    const response=await context.request.post(base+'/api/auth/register',{headers:{Origin:base},data:credentials});
    if(!response.ok())throw Error('Disposable registration failed');
    const user=await response.json();
    const saved=await context.request.put(base+'/api/auth/workspace',{headers:{Origin:base},data:{owner:user.id,revision:0,profile:'Before refresh',dark:false,format:'PDF',enabledAlerts:{high:true,watch:true,info:true},portfolios:[{id:'core',name:'Retained portfolio',market:'exchange',holdings:[]}],watchlists:[{id:'market',name:'Saved list',symbols:[],alerts:{}}]}});
    if(!saved.ok())throw Error('Disposable workspace failed');
    await page.goto(base+'/#profile');
    await page.reload();
    await page.getByLabel('Display name',{exact:true}).waitFor({timeout:60000});
    await page.getByLabel('Display name',{exact:true}).fill('Unsaved refresh edit');
    await page.getByRole('button',{name:'Save profile',exact:true}).click();
    await page.getByRole('button',{name:'Save workspace',exact:true}).waitFor();
    let catalogs=0, polls=0;
    page.on('request',request=>{if(new URL(request.url()).pathname==='/api/workspace')catalogs++;});
    const health=await (await context.request.get(base+'/api/health')).json();
    // Simulate a newer backend revision to exercise real client refresh logic.
    await page.route('**/api/health',async route=>{polls++;await route.fulfill({json:{...health,revision:'newer-browser-fixture',reload_required:false}});});
    await page.clock.fastForward(61_000);
    await page.waitForFunction(()=>document.body.textContent.includes('Your workspace changes are retained.'));
    if(!polls||!catalogs)throw Error('Automatic revision check did not reload the catalog');
    if(await page.getByLabel('Display name',{exact:true}).inputValue()!=='Unsaved refresh edit')throw Error('Unsaved edit lost during refresh');
    await page.getByRole('button',{name:'Save workspace',exact:true}).click();
    await page.getByText('Workspace saved.',{exact:true}).waitFor();
    await page.unroute('**/api/health');
    await page.reload();
    if(await page.getByLabel('Display name',{exact:true}).inputValue()!=='Unsaved refresh edit')throw Error('Saved account changes lost after reload');
    const stored=await (await context.request.get(base+'/api/auth/workspace')).json();
    if(stored.owner!==user.id||stored.state.portfolios[0].name!=='Retained portfolio')throw Error('Saved portfolio did not persist');
    await context.request.post(base+'/api/auth/logout',{headers:{Origin:base},data:{}});
    const login=await context.request.post(base+'/api/auth/login',{headers:{Origin:base},data:credentials});
    if(!login.ok()||(await login.json()).id!==user.id)throw Error('Returning account login failed');
    const layout=await page.evaluate(()=>({width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}));
    if(layout.scroll>layout.width+2)throw Error('Horizontal overflow');
    if(errors.length)throw Error(errors.join('; '));
    results.push({width,passed:true,checks:['shared login guidance','automatic revision polling','catalog refetch','unsaved edit retained','workspace save and reload','returning password login','portfolio retained','no page errors or horizontal overflow']});
    await context.close();
  }
}finally{await browser.close();}
await fs.writeFile('documentation/shared-refresh-browser-check.json',JSON.stringify({method:'Real Chrome with synthetic isolated accounts; simulated newer health revision exercises the browser update path without inventing market prices',results},null,2)+'\n');
console.log(JSON.stringify(results));
