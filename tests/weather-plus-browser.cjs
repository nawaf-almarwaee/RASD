const {chromium}=require('playwright'),path=require('path'),assert=require('node:assert/strict');
(async()=>{const b=await chromium.launch({...(process.env.PLAYWRIGHT_CHROME?{executablePath:process.env.PLAYWRIGHT_CHROME}:{}),headless:true,args:['--no-sandbox']});
const context=await b.newContext({viewport:{width:390,height:844},geolocation:{latitude:21.5433,longitude:39.1728,accuracy:18},permissions:['geolocation']});const p=await context.newPage();const err=[];let wadiCalls=0,gridCalls=0,modelCalls=0,locCalls=0,modelFail=false; p.on('pageerror',e=>{err.push(e.message);console.log('PAGEERROR',e.message)});
await context.route('https://geocoding-api.open-meteo.com/**',r=>r.fulfill({json:{results:[{name:'الرياض',country_code:'SA',latitude:24.6877,longitude:46.7219,admin1:'الرياض'},{name:'<img onerror="alert(1)">',country_code:'SA',latitude:24.6,longitude:46.7}]},headers:{'Access-Control-Allow-Origin':'*'}}));
await context.route('https://api.open-meteo.com/v1/forecast?**',async r=>{let u=new URL(r.request().url());let count=u.searchParams.get('latitude').split(',').length;
const base=new Date(Date.now()+3*3600e3),day=base.toISOString().slice(0,10),valid=base.toISOString().slice(0,13)+':00',time=Array.from({length:168},(_,i)=>new Date(Date.parse(day+'T00:00:00Z')+i*3600000).toISOString().slice(0,16)),daily=Array.from({length:7},(_,i)=>new Date(Date.parse(day+'T00:00:00Z')+i*86400000).toISOString().slice(0,10)),hr=v=>time.map((_,i)=>typeof v==='function'?v(i):v),dy=v=>daily.map((d,i)=>typeof v==='function'?v(i,d):v);
if(!u.searchParams.has('current')){if(count>1){gridCalls++;return r.abort()}modelCalls++;const m=u.searchParams.get('models');if(modelFail&&m==='icon_seamless')return r.abort();const v=m==='ecmwf_ifs025'?1:m==='gfs_seamless'?2:3;return r.fulfill({json:{hourly:{time,temperature_2m:hr(20+v),precipitation:hr(v/10)}},headers:{'Access-Control-Allow-Origin':'*'}})}
if(!u.searchParams.get('current').includes('weather_code'))return r.abort();if(count===1)locCalls++;
const arr=Array.from({length:count},(_,n)=>({current:{time:valid,temperature_2m:24+n,apparent_temperature:26+n,relative_humidity_2m:65,precipitation:0,weather_code:61,wind_speed_10m:13,wind_direction_10m:300,wind_gusts_10m:19,is_day:1,surface_pressure:1002},hourly:{time,precipitation:hr(.1),precipitation_probability:hr(60),temperature_2m:hr(25),weather_code:hr(61),is_day:hr(1),visibility:hr(10000),uv_index:hr(3)},daily:{time:daily,precipitation_sum:dy(2.4),precipitation_probability_max:dy(60),temperature_2m_max:dy(31),temperature_2m_min:dy(20),weather_code:dy(1),sunrise:dy((i,d)=>d+'T06:30'),sunset:dy((i,d)=>d+'T18:10'),uv_index_max:dy(6)}}));return r.fulfill({json:count===1?arr[0]:arr,headers:{'Access-Control-Allow-Origin':'*'}});});
p.on('request',r=>{if(r.url().includes('/data/web/wadis.json'))wadiCalls++});
await p.goto(process.env.RASD_TEST_URL||'http://127.0.0.1:8494/',{waitUntil:'domcontentloaded',timeout:50000});
await p.locator('.rmw-hour').first().waitFor({timeout:30000});await p.waitForFunction(()=>!!window.RASDWeatherPlus);
assert.equal(await p.locator('.rmw-hour').count(),24);assert.equal(await p.locator('.rmw-day').count(),7);assert.equal(gridCalls,0);assert.equal(wadiCalls,0);
assert.equal(await p.locator('.rmw-hero').getAttribute('data-sky'),'rain');console.log('mobile initial grid requests',gridCalls);
await p.locator('#rplusStar').click();assert.equal(await p.locator('#rplusFavs button').count(),1);
await p.locator('#rplusQuery').fill('الرياض');await p.locator('#rplusSearchBtn').click();await p.locator('#rplusResults button').filter({hasText:'الرياض'}).first().click();await p.locator('#rmwCurrent .rmw-place').filter({hasText:'الرياض'}).waitFor();await p.waitForFunction(()=>rmwPoint!==null);assert(locCalls>0);
await p.locator('#rplusStar').click();assert.equal(await p.locator('#rplusFavs button').count(),2);
await p.locator('#rplusCompare').click();await p.locator('#rplusModelOutput strong').filter({hasText:'فرق أعلى'}).waitFor();assert.equal(modelCalls,3);assert((await p.locator('#rplusModelOutput').innerText()).includes('4.8 mm'));
await p.locator('#rplusCompare').click();assert.equal(modelCalls,3); // cache works
await p.locator('#rplusNotify').click();await p.locator('#rplusNotice').filter({hasText:'توقع هطول'}).waitFor({timeout:10000});assert((await p.locator('#rplusNotice').innerText()).includes('ليس إنذارًا رسميًا'));
assert.equal(await p.locator('#rplusNcm').getAttribute('href'),'https://www.ncm.gov.sa/ar/early-warning');
for(let size of [[390,844],[360,640],[430,932]]){await p.setViewportSize({width:size[0],height:size[1]});await p.waitForTimeout(180);assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),size[0]);}
await p.setViewportSize({width:390,height:844});await p.locator('#rplusCityReset').click();await p.locator('#rplusFavs button').first().click();await p.locator('#rplusNotify').click();await p.locator('#rplusCompare').click();await p.locator('#rplusModelOutput strong').waitFor();await p.evaluate(()=>window.scrollTo(0,0));if(process.env.RASD_SCREENSHOT)await p.screenshot({path:process.env.RASD_SCREENSHOT,fullPage:true});
await p.locator('#rmwNav [data-rmw=map]').click();await p.locator('#stage').waitFor({state:'visible'});await p.waitForFunction(()=>!rmwWeatherActive());await p.waitForTimeout(500);assert(gridCalls>0);console.log('grid deferred until map',gridCalls);
await p.locator('.wadictl').waitFor({state:'visible',timeout:30000});
await p.locator('.wadictl [data-wm=fsi]').click();
assert.equal(await p.locator('.wadictl .wleg span').count(),6);
assert(await p.locator('.wadictl .wleg').isVisible());
assert.equal(await p.evaluate(()=>wadiNet.getLayers().length),6723);
assert.equal(await p.evaluate(()=>WADI_MODE),'fsi');
assert(await p.evaluate(()=>flLayer.getLayers().some(l=>l.getLayers&&l.getLayers().length===150)));
console.log('mobile wadi legend, 6723 reaches and 150 flood points verified');
await p.locator('#rmwNav [data-rmw=weather]').click();await p.setViewportSize({width:1366,height:768});await p.waitForTimeout(350);assert(!(await p.locator('#rmwWeather').isVisible()));assert(await p.locator('#stage').isVisible());assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),1366);console.log('desktop preserved');
await p.setViewportSize({width:390,height:844});await p.waitForFunction(()=>!!navigator.serviceWorker.controller,{timeout:20000});await context.setOffline(true);await p.reload({waitUntil:'domcontentloaded'});await p.waitForFunction(()=>!!window.RASDWeatherPlus);assert.equal(await p.locator('#rplusFavs button').count(),2);assert(await p.locator('#rplusOffline').isVisible());assert((await p.locator('#rmwState').innerText()).includes('قديمة'));assert.equal(err.length,0,err.join('\n'));console.log('offline reload, favorites retained, stale forecast labeled; no page errors');await b.close();
})().catch(e=>{console.error(e);process.exit(1)})
