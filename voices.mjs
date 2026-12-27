const U='https://narrapaper.pages.dev/',get=async p=>{const r=await fetch(U+p);return [r.status,await r.text()]};
const j=JSON.parse((await get('voice/index.json'))[1]),n={};for(const[k,x]of Object.entries(j))n[k.slice(0,2)+(x.v??1)]=(n[k.slice(0,2)+(x.v??1)]||0)+1;console.log('LINK recordings by version',JSON.stringify(n));
console.log('LINK frames',(await get('feeds/frames.json')).join(' '));for(const l of['ar','en']){const[s,t]=await get(`feeds/more-${l}.txt`);console.log('LINK more',l,s,(t.match(/<item>/g)||[]).length)}
const[p,q]=await get('phones');console.log('LINK phones',p,p===200?JSON.parse(q).length:'');
console.log('LINK beta left',/<small>Beta/.test((await get(''))[1]));console.log('LINK app',(await get('version.json')).join(' '));
// again
