const U='https://narrapaper.pages.dev/',j=await fetch(U+'voice/index.json').then(r=>r.json()),a=Object.entries(j).filter(([k])=>k.startsWith('ar')),n={};for(const[,x]of a)n[x.v??1]=(n[x.v??1]||0)+1;console.log('LINK ar recordings by version',JSON.stringify(n));
const k=a.find(([,x])=>x.v===7);if(k){const r=await fetch(U+'voice/'+k[0]+'.mp3');console.log('LINK new one',r.status,r.headers.get('content-type'),(await r.arrayBuffer()).byteLength)}
const b=await fetch(U+'breaks/breaks.json').then(r=>r.json());console.log('LINK breaks',b.ar.map(x=>x.open.sec).join());
console.log('LINK app',await fetch(U+'version.json').then(r=>r.text()))
// again
// again
// again
