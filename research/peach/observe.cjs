// Public browser observations only; no credentials, response bodies or private endpoints.
const { chromium } = require('playwright');
const fs = require('node:fs');
(async () => {
 const browser = await chromium.launch({headless:true});
 try {
  const page = await browser.newPage();
  const responses = [];
  page.on('response', r => {
   const u = new URL(r.url());
   if (u.protocol !== 'https:' || !/(^|\.)peachsim\.com$|(^|\.)sootsim\.com$/.test(u.hostname)) return;
   responses.push({origin:u.origin,path:u.pathname,status:r.status(),type:r.request().resourceType()});
  });
  let error = null;
  try { await page.goto('https://peachsim.com/app/bluesky',{waitUntil:'domcontentloaded',timeout:60000}); await page.waitForTimeout(30000); }
  catch(e) { error = e.name; }
  const frames = [];
  for (const frame of page.frames()) {
   try {
    const u = new URL(frame.url());
    frames.push({origin:u.origin,path:u.pathname,...await frame.evaluate(()=>({isolated:crossOriginIsolated,gpu:!!navigator.gpu,canvases:document.querySelectorAll('canvas').length}))});
   } catch {}
  }
  fs.mkdirSync('evidence',{recursive:true});
  fs.writeFileSync('evidence/peach.json',JSON.stringify({date:new Date().toISOString(),source:'https://peachsim.com/app/bluesky',error,responses,frames},null,2));
  await page.screenshot({path:'evidence/peach.png',timeout:15000}).catch(()=>{});
  if(error || !responses.length) process.exitCode=1;
 } finally { await browser.close(); }
})().catch(e=>{console.error(e.name);process.exitCode=1});
