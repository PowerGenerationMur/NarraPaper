const O='https://narrapaper.pages.dev/', G='https://powergenerationmur.github.io/NarraPaper/';
const g=async(u,t='text')=>{const s=Date.now();try{const r=await fetch(u);const b=await r[t]();return{s:r.status,h:Object.fromEntries(r.headers),b,ms:Date.now()-s}}catch(e){return{s:0,h:{},b:'',e:String(e)}}};
console.log('LOG now',new Date().toISOString());
for(const l of['ar','en']){const r=await g(O+'live/'+l);const d=[...r.b.matchAll(/<pubDate>(.*?)<\/pubDate>/g)].map(x=>Date.parse(x[1])).filter(Boolean);console.log('LOG live',l,r.s,r.h['content-type'],r.b.length,r.ms+'ms','items',d.length,'newest',d.length?Math.round((Date.now()-Math.max(...d))/6e4)+' min':r.b.slice(0,200))}
for(const o of[O,G]){const b=await g(o+'build.json');const r=await g(o+'voice/index.json');let n='?';try{const j=JSON.parse(r.b);n=Object.keys(j.clips||j).length;}catch{}console.log('LOG build',o.slice(8,20),b.s,b.b.slice(0,100),'voices',r.s,n,'cors',r.h['access-control-allow-origin'],r.b.slice(0,250))}
const a='https://github.com/PowerGenerationMur/NarraPaper/releases/download/now/now.json';const w=await g(a);console.log('LOG now.json',w.s,w.b.length,w.b.slice(0,600));
try{const j=JSON.parse(w.b),k=Object.keys(j.clips||j).at(-1);const m=await g(O+'voice/'+k+'.mp3','arrayBuffer');console.log('LOG clip',k,m.s,m.h['content-type'],m.b.byteLength)}catch(e){console.log('LOG clip error',e.message)}
const h=await g(O);console.log('LOG page',h.s,h.b.length,'every 5:',(await g(O+'breaks/breaks.json')).b.slice(0,120));
