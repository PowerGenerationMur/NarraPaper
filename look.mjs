// Looks at the address clients get, as a phone would.
import { chromium, devices } from 'playwright-core';
const U='https://narrapaper.pages.dev/', say=(...a)=>console.log('LINK',...a), j=async p=>{try{const r=await fetch(U+p,{cache:'no-store'});return [r.status,await r.text()]}catch(e){return [0,e.message]}};
for(const p of['version.json','build.json','breaks/breaks.json','voice/index.json']){const [s,t]=await j(p);say(p,s,t.length,t.slice(0,220).replace(/\s+/g,' '))}
{const r=await fetch(U+'NarraPaper.apk',{method:'HEAD',redirect:'follow'});say('apk',r.status,r.url.slice(0,80),r.headers.get('content-length'),r.headers.get('content-type'))}
const b=await chromium.launch({channel:'chrome'});
for(const [n,d,l] of[['iphone',devices['iPhone 13'],'ar-IQ'],['android',devices['Pixel 7'],'ar-IQ']]){
 const c=await b.newContext({...d,defaultBrowserType:undefined,locale:l,timezoneId:'Asia/Baghdad'}),p=await c.newPage();p.on('pageerror',e=>say(n,'rror',e.message));
 await p.goto(U+'get');await p.waitForTimeout(1500);say(n,'get',(await p.innerText('body')).replace(/\s+/g,' ').slice(0,500));say(n,'hrefs',await p.$$eval('a',a=>a.map(x=>x.href).join(' ')),'github shown:',/github/i.test(await p.innerText('body')));
 await p.goto(U);await p.waitForFunction(()=>/\/\s*\d+|\d+\s*\//.test(document.body.innerText),null,{timeout:60000}).catch(()=>say(n,'no stories'));await p.waitForTimeout(4000);
 say(n,'app',(await p.innerText('body')).replace(/\s+/g,' ').slice(0,500));
 say(n,'alerts offered',await p.evaluate(()=>NP_LIVE.canAlert+' | '+document.getElementById('wq').textContent+' '+document.getElementById('wp').textContent));
 say(n,'marks',await p.evaluate(()=>JSON.stringify((NP_LIVE.cached().stories||[]).filter(s=>s.breaking||s.unsure||s.by).map(s=>[(s.ar||s.en).h,s.breaking,s.unsure,s.by?.en]))));
 say(n,'outlets',await p.evaluate(()=>{const x=window.NP_LIVE?.cached?.()?.stories||[],o={};x.forEach(s=>{const k=(s.ar?'ar ':'en ')+(s.region==='iraq'?'iraq ':'world ')+s.sources[0].name;o[k]=(o[k]||0)+1});return JSON.stringify(o)}))
}
await b.close();
