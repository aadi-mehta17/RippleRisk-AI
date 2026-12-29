// Read-only account UI checks; recovery API delivery is intercepted, not emailed.
import fs from 'node:fs/promises';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const {chromium}=require(process.env.RR_PLAYWRIGHT_PATH||'C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1221-1159-0_26.1221.1159.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/playwright');
const base=process.env.RR_LOGIN_REVIEW_URL||'http://127.0.0.1:5190';
const browser=await chromium.launch({headless:true,channel:'chrome'});
const results=[];
try{
 for(const width of [390,1366])for(const email of [false,true]){
  const context=await browser.newContext({viewport:{width,height:844}});
  const page=await context.newPage();const errors=[];let requests=0;
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/api/auth/providers',route=>route.fulfill({json:{email,google:false,password:true,shared:true}}));
  await page.route('**/api/auth/recovery',async route=>{
   requests++;
   if(route.request().method()!=='POST'||route.request().postDataJSON().email!=='recovery-ui-test@example.test')throw Error('Incorrect recovery request');
   await route.fulfill({json:{ok:true}});
  });
  await page.goto(base+'/#login');
  await page.getByRole('heading',{name:'Welcome back',exact:true}).waitFor({timeout:60000});
  const forgot=page.getByRole('button',{name:'Forgot password?',exact:true});await forgot.waitFor();
  if(await page.getByText(/Use the account you created on this shared dashboard/).count())throw Error('Long shared-account text remains');
  if(await page.getByText(/Google sign-in is not configured here/).count())throw Error('Provider diagnostics remain on login');
  if(await page.getByText(/Email password recovery is unavailable until a sender/).count())throw Error('Sender diagnostics remain on login');
  if(!email)await page.screenshot({path:`.local/login-clean-${width}.png`,fullPage:true});
  await forgot.click();
  await page.getByRole('heading',{name:'Reset password',exact:true}).waitFor();
  if(email){
   await page.getByLabel('Email',{exact:true}).fill('recovery-ui-test@example.test');
   await page.getByRole('button',{name:'Send reset link',exact:true}).click();
   await page.getByRole('status').filter({hasText:'If this address has a verified password account'}).waitFor();
   if(requests!==1)throw Error('Recovery request was not submitted once');
  }else{
   await page.getByText('Password recovery is currently unavailable. Please contact the dashboard owner.',{exact:true}).waitFor();
   if(await page.getByRole('button',{name:'Send reset link',exact:true}).count())throw Error('Unavailable delivery still has a submit action');
   if(requests)throw Error('Unavailable recovery sent a request');
  }
  const size=await page.evaluate(()=>({client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}));
  if(size.scroll>size.client+1)throw Error('Horizontal overflow');
  await page.getByRole('button',{name:'Back to sign in',exact:true}).click();
  await page.getByRole('button',{name:'Forgot password?',exact:true}).waitFor();
  if(errors.length)throw Error(errors.join('; '));
  results.push({width,email_configured_fixture:email,forgot_visible:true,recovery_behavior:'passed',horizontal_overflow:false,page_errors:0});
  await context.close();
 }
}finally{await browser.close();}
await fs.writeFile('documentation/login-recovery-browser-check.json',JSON.stringify({method:'Real Chrome at phone/desktop widths against the shared build; provider states and recovery delivery are browser-intercepted fixtures. No public accounts created and no real email sent.',results},null,2)+'\n');
console.log(JSON.stringify(results));
