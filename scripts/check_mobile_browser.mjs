// Run against a disposable checkout only: this creates synthetic accounts.
// RR_PLAYWRIGHT_PATH can point to an existing Playwright installation.
import fs from 'node:fs/promises';
import {createRequire} from 'node:module';
import {randomUUID} from 'node:crypto';
const require = createRequire(import.meta.url);
const {chromium} = require(process.env.RR_PLAYWRIGHT_PATH || 'playwright');
const base = 'http://127.0.0.1:5180';
const browser = await chromium.launch({headless:true, channel:'chrome'});
const results = [];
const routes = ['dashboard','companies','stock-screener','sector-heatmap','market-news','my-portfolio','portfolio-analysis','watchlists','network','simulator','analytics','monte-carlo','ai-risk-predictor','reports','model-performance','data-coverage','settings','profile','help'];
try {
  const probe = await browser.newContext();
  let ready = false;
  for (let attempt=0; attempt<90; attempt++) {
    try { if ((await probe.request.get(base+'/api/health',{timeout:2000})).ok()) { ready=true; break; } } catch {}
    await new Promise(resolve=>setTimeout(resolve,1000));
  }
  await probe.close();
  if (!ready) throw Error('Disposable server did not become ready');
  for (const width of [320,390,768,1366]) {
    const context = await browser.newContext({viewport:{width,height:844},hasTouch:width<1024,isMobile:width<768});
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto(base+'/#login');
    await page.getByRole('heading',{name:'Welcome back',exact:true}).waitFor({timeout:60000});
    if(width<640 && await page.locator('input[type="email"]').evaluate(el=>parseFloat(getComputedStyle(el).fontSize))<16) throw Error('Phone input text is too small');
    const response = await context.request.post(base+'/api/auth/register',{headers:{Origin:base},data:{email:`mobile-${randomUUID()}@example.test`,password:randomUUID()+'Aa1'}});
    if (!response.ok()) throw Error('Synthetic account failed '+response.status());
    const user = await response.json();
    const saved = await context.request.put(base+'/api/auth/workspace',{headers:{Origin:base},data:{owner:user.id,revision:0,profile:'Mobile check',dark:false,format:'PDF',enabledAlerts:{high:true,watch:true,info:true},portfolios:[{id:'core',name:'Mobile test',market:'demo',holdings:[{id:'VYRA',shares:10},{id:'SURY',shares:20}]}],watchlists:[{id:'market',name:'Phone watchlist',symbols:['VYRA'],alerts:{}}]}});
    if (!saved.ok()) throw Error('Synthetic workspace failed '+saved.status());
    await page.reload();
    await page.evaluate(()=>{location.hash='#dashboard'});
    await page.getByRole('heading',{name:'Market overview',exact:true}).waitFor({timeout:60000});
    const checked = [];
    async function geometry(label) {
      const layout = await page.evaluate(() => {
        const width = document.documentElement.clientWidth;
        return {width,scroll:document.documentElement.scrollWidth,offenders:[...document.querySelectorAll('main *')].filter(el=>{
          const box=el.getBoundingClientRect();
          if(box.width===0 || box.right<=width+2) return false;
          for(let p=el.parentElement;p;p=p.parentElement)if(['auto','scroll','hidden','clip'].includes(getComputedStyle(p).overflowX))return false;
          return true;
        }).slice(0,5).map(el=>({tag:el.tagName,cls:el.className,text:el.textContent?.slice(0,70)}))};
      });
      if(layout.scroll>layout.width+2) throw Error(`${width}px ${label} page overflow: ${JSON.stringify(layout)}`);
      checked.push(label);
    }
    for (const route of routes) {
      await page.evaluate(route=>{location.hash='#'+route},route);
      await page.locator('main h1').waitFor();
      await page.waitForTimeout(route==='model-performance'?1800:350);
      await geometry(route);
      console.log(`${width}px ${route} passed`);
      if(route==='monte-carlo') {
        const chart = page.getByRole('slider',{name:/Inspect chart values/}).first();
        await chart.waitFor();
        await chart.focus();
        const before = await chart.inputValue();
        await chart.press('ArrowLeft');
        if(await chart.inputValue()===before) throw Error('Forecast chart slider did not update');
        const histogram = page.getByRole('slider',{name:/Inspect ending value range/});
        await histogram.focus();
        const beforeBin = await histogram.getAttribute('aria-valuetext');
        await histogram.press('ArrowRight');
        if(await histogram.getAttribute('aria-valuetext')===beforeBin) throw Error('Histogram values did not update');
        if(width<1024) {
          await chart.scrollIntoViewIfNeeded();
          const box = await chart.boundingBox();
          await page.touchscreen.tap(box.x+box.width*.3,box.y+box.height/2);
          if(await chart.inputValue()===before) throw Error('Touch chart slider did not update');
        }
      }
      if(route==='companies') {
        const region=page.getByRole('region',{name:'Scrollable stock results'});
        await region.waitFor();
        const scroll=await region.evaluate(el=>{el.scrollLeft=el.scrollWidth;return {at:el.scrollLeft,max:el.scrollWidth-el.clientWidth};});
        if(width<768 && scroll.at<=0) throw Error('Stock table cannot scroll horizontally');
        if(Math.abs(scroll.at-scroll.max)>2) throw Error('Last table columns are unreachable');
        await region.evaluate(el=>{el.scrollLeft=0});
        if(width===390) await page.screenshot({path:'.local/mobile-stocks-390.png',fullPage:true});
        await region.locator('tbody th button').first().click();
        await page.getByRole('button',{name:'Back to list',exact:true}).waitFor();
        await geometry('stock-details');
        await page.evaluate(()=>{location.hash='#companies'});
      }
      if(route==='model-performance') {
        await page.getByRole('heading',{name:'Market-regime model comparison',exact:true}).waitFor({timeout:90000});
        await geometry('loaded research models');
      }
      if(width===390 && route==='monte-carlo') await page.screenshot({path:'.local/mobile-forecast-390.png',fullPage:true});
    }
    if(width<1024) {
      await page.getByRole('button',{name:'Open navigation',exact:true}).click();
      await page.getByRole('dialog',{name:'RippleRisk AI'}).getByRole('link',{name:'Dashboard',exact:true}).click();
      if(await page.locator('#mobile-navigation').evaluate(el=>el.open)) throw Error('Mobile navigation did not close');
      checked.push('touch navigation');
    }
    await page.locator('header').getByRole('button',{name:'Open AI Assistant',exact:true}).click();
    await page.locator('#assistant-panel[open]').waitFor();
    await page.getByRole('textbox',{name:'Ask about your risk'}).fill('Explain this portfolio');
    const box=await page.getByRole('button',{name:'Send question',exact:true}).boundingBox();
    if(!box || box.x<0 || box.x+box.width>width+2 || box.width<44) throw Error('Assistant send control outside viewport');
    await page.getByRole('button',{name:'Close assistant',exact:true}).click();
    await page.getByRole('button',{name:'Use dark mode',exact:true}).click();
    await geometry('dark dashboard');
    // Resizing an already rendered chart must resize its Plotly canvas too.
    await page.evaluate(()=>{location.hash='#analytics'});
    await page.locator('.js-plotly-plot .main-svg').first().waitFor({timeout:30000});
    await page.setViewportSize({width:width<768?568:390,height:844});
    await page.waitForTimeout(450);
    await geometry('chart after rotation/resize');
    await page.goto(base+'/supplier-study.html');
    await page.locator('details').first().locator('summary').click();
    await geometry('expanded supplier study');
    if(errors.length) throw Error(errors.join('; '));
    results.push({width,passed:true,checks:checked});
    await context.close();
  }
} finally { await browser.close(); }
await fs.writeFile('documentation/mobile-browser-check.json',JSON.stringify({method:'Real Chrome with touch emulation; synthetic accounts in a disposable checkout on loopback port 5180',results},null,2)+'\n');
console.log(JSON.stringify(results,null,2));
