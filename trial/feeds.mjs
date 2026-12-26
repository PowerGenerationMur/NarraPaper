const U=`https://www.gov.uk/search/news-and-communications.atom?organisations[]=foreign-commonwealth-development-office
https://www.gov.uk/search/news-and-communications.atom?world_locations[]=iraq
https://www.nasa.gov/feed/
https://www.nasa.gov/news-release/feed/
https://agenciabrasil.ebc.com.br/en/rss/ultimasnoticias/feed.xml
https://ec.europa.eu/commission/presscorner/api/rss?language=en
https://theconversation.com/global/articles.atom
https://ar.globalvoices.org/feed/
https://www.scidev.net/mena/mena_rss.xml
https://globalvoices.org/-/world/middle-east-north-africa/iraq/feed/
https://ar.globalvoices.org/-/world/middle-east-north-africa/iraq/feed/
https://www.voanews.com/api/epiqq`.split('\n');
for(const u of U){try{const r=await fetch(u,{headers:{'user-agent':'Mozilla/5.0 (Android) NarraPaper/1.0'},signal:AbortSignal.timeout(20000)}),t=await r.text(),I=[...t.matchAll(/<(item|entry)[\s>][\s\S]*?<\/\1>/g)].map(m=>m[0]);
console.log('##',r.status,I.length,u);for(const x of I.slice(0,6))console.log('  ',x.match(/<(?:pubDate|updated|published|dc:date)>([^<]+)/)?.[1],x.length,x.match(/<title[^>]*>([\s\S]*?)<\/title>/)?.[1].slice(0,110));console.log(I[0]?.slice(0,900))}catch(e){console.log('!!',u,e.cause?.code||e.message)}}
