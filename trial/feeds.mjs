const U=`https://gov.krd/arabic/
https://gov.krd/dmi-en/activities
https://gov.krd/dmi-ar/activities
https://gov.krd/dmi-ar/activities/news-and-press-releases/
https://gov.krd/dmi-en/activities/news-and-press-releases/
https://gov.krd/wp-json/wp/v2/posts?per_page=3
https://gov.krd/sitemap.xml
https://gov.krd/en/terms-and-conditions/
https://www.gov.uk/world/iraq/news
https://www.gov.uk/search/news-and-communications.atom?world_locations[]=iraq`.split('\n');
for(const u of U){try{const r=await fetch(u,{headers:{'user-agent':'Mozilla/5.0 (Android) NarraPaper/1.0'},signal:AbortSignal.timeout(20000)}),t=await r.text();
console.log('##',r.status,t.length,u,'\n  LINKS',[...new Set([...t.matchAll(/<a[^>]+href="([^"]*(?:2026|posts|news|activit)[^"]*)"[^>]*>([\s\S]*?)<\/a>/g)].map(m=>m[1]+' :: '+m[2].replace(/<[^>]+>/g,' ').replace(/\s+/g,' ').trim().slice(0,90)))].slice(0,14).join('\n   '),'\n  TEXT',t.replace(/<(script|style)[\s\S]*?<\/\1>/g,'').replace(/<[^>]+>/g,' ').replace(/\s+/g,' ').slice(0,500))}catch(e){console.log('!!',u,e.cause?.code||e.message)}}
const v=await (await fetch('https://www.voanews.com/api/epiqq')).text();console.log('VOA',v.length,'\n',v.match(/<item>[\s\S]*?<\/item>/)?.[0].slice(0,1800),'\n',[...v.matchAll(/<item>[\s\S]*?<\/item>/g)].map(m=>(m[0].match(/<author>(.*?)<\/author>/)?.[1]||'-')+' | '+m[0].match(/<title>(.*?)<\/title>/)?.[1]+' | '+m[0].match(/<pubDate>(.*?)<\/pubDate>/)?.[1]).join('\n'));
