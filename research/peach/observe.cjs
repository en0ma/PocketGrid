// Public browser observations only; no credentials, response bodies or private endpoints.
const { chromium } = require('playwright');
const fs = require('node:fs');
(async () => {
 const browser = await chromium.launch({headless:true});
 try {
  const page = await browser.newPage();
  const responses = [];
  const modules = [];
  const pending = [];
  page.on('response', r => {
   const u = new URL(r.url());
   if (u.protocol !== 'https:' || !/(^|\.)peachsim\.com$|(^|\.)sootsim\.com$|(^|\.)rnxsim\.run$/.test(u.hostname)) return;
   responses.push({origin:u.origin,path:u.pathname,status:r.status(),type:r.request().resourceType()});
   if (u.pathname.endsWith('.wasm') && r.status() === 200 && pending.length < 100) {
    pending.push((async()=>{
     try {
      const b=await r.body();
      if(b.length>32*1024*1024) return;
      const m=await WebAssembly.compile(b);
      modules.push({path:u.pathname,bytes:b.length,sha256:require('node:crypto').createHash('sha256').update(b).digest('hex'),imports:WebAssembly.Module.imports(m),exports:WebAssembly.Module.exports(m),sections:Object.fromEntries(['peach.native-image-v1','peach.sdk-thunks','peach.lazy-code-v2','peach.lazy-dyld-v1','peach.lazy-data-v1','peach.dyld-table-v1','target_features'].map(n=>[n,WebAssembly.Module.customSections(m,n).map(b=>({bytes:b.byteLength,sha256:require('node:crypto').createHash('sha256').update(Buffer.from(b)).digest('hex')}))]))});
     } catch(e) { modules.push({path:u.pathname,error:e.name}); }
    })());
   }
  });
  let error = null;
  try { await page.goto('https://peachsim.com/app/bluesky',{waitUntil:'domcontentloaded',timeout:60000}); await page.waitForTimeout(30000); }
  catch(e) { error = e.name; }
  await Promise.race([Promise.allSettled(pending),new Promise(resolve=>setTimeout(resolve,20000))]);
  const frames = [];
  for (const frame of page.frames()) {
   try {
    const u = new URL(frame.url());
    frames.push({origin:u.origin,path:u.pathname,...await frame.evaluate(()=>({isolated:crossOriginIsolated,gpu:!!navigator.gpu,canvases:document.querySelectorAll('canvas').length}))});
   } catch {}
  }
  fs.mkdirSync('evidence',{recursive:true});
  fs.writeFileSync('evidence/peach.json',JSON.stringify({date:new Date().toISOString(),source:'https://peachsim.com/app/bluesky',error,responses,frames,modules},null,2));
  await page.screenshot({path:'evidence/peach.png',timeout:15000}).catch(()=>{});
  if(error || !responses.length) process.exitCode=1;
 } finally { await browser.close(); }
})().catch(e=>{console.error(e.name);process.exitCode=1});
