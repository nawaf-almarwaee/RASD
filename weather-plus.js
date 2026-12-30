/* RASD mobile weather enhancements. Weather and place data never enter scientific FSI inputs. */
(function(){
'use strict';
const E=id=>document.getElementById(id), tr=(ar,en)=>t(ar,en), mk=(tag,txt)=>{const n=document.createElement(tag);if(txt!=null)n.textContent=txt;return n;};
const FKEY='rasd_favorite_places_v1',NKEY='rasd_rain_reminder_v1';
const safeGet=(key,d)=>{try{return JSON.parse(localStorage.getItem(key))??d}catch(e){return d}};
const safeSet=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v));return true}catch(e){return false}};
function validPlace(p){return p&&typeof p.name==='string'&&p.name.length<=150&&Number.isFinite(+p.lat)&&Number.isFinite(+p.lon)&&+p.lat>=15&&+p.lat<=34&&+p.lon>=33&&+p.lon<=57;}
let favs=safeGet(FKEY,[]);favs=Array.isArray(favs)?favs.filter(validPlace).slice(0,20):[];
let settings=safeGet(NKEY,{enabled:false,threshold:1,last:{}});if(!settings||typeof settings!=='object')settings={enabled:false,threshold:1,last:{}};settings.threshold=[.5,1,5,10].includes(+settings.threshold)?+settings.threshold:1;settings.enabled=settings.enabled===true;settings.last={};
let state=null,searchSeq=0,modelSeq=0,modelKey='',modelStatus='',modelRows=[],modelFirst='',modelLast='',modelFetched=0,modelCache=new Map();
const normalize=s=>String(s).toLowerCase().normalize('NFKD').replace(/[\u064b-\u065f\u0670]/g,'').replace(/[أإآ]/g,'ا');
const coords=p=>Number(p.lat).toFixed(4)+','+Number(p.lon).toFixed(4);
function selected(){
 if(rmwLocation)return {name:rmwLocation.name||tr('موقعي','My location'),lat:+rmwLocation.lat,lon:+rmwLocation.lon,gps:!rmwLocation.name};
 const c=CITIES[sel];return {name:CN(c),lat:c.lat,lon:c.lon,city:sel};
}
function choose(p){
 if(Number.isInteger(p.city)&&CITIES[p.city]&&coords(CITIES[p.city])===coords(p)){selectCity(p.city);return;}
 if(!validPlace(p))return;
 userPicked=true;rmwClearLocation();rmwLocation={lat:(+p.lat).toFixed(4),lon:(+p.lon).toFixed(4),name:p.name};rmwFetchLocation();
}
function renderFaves(){
 const p=selected(),saved=!p.gps&&favs.some(x=>coords(x)===coords(p));E('rplusStar').disabled=!!p.gps;E('rplusStar').textContent=saved?tr('★ إزالة','★ Remove'):tr('☆ حفظ','☆ Save');E('rplusStar').setAttribute('aria-pressed',String(saved));E('rplusCityReset').hidden=!rmwLocation;
 const box=E('rplusFavs');box.replaceChildren();
 if(!favs.length)box.append(mk('small',tr('لا توجد مدن محفوظة','No saved places')));
 for(const p of favs){const b=mk('button',p.name);b.type='button';b.onclick=()=>choose(p);box.append(b);}
}
E('rplusStar').onclick=()=>{const p=selected();if(p.gps)return;const i=favs.findIndex(x=>coords(x)===coords(p));if(i>=0)favs.splice(i,1);else if(favs.length<20)favs.push(p);else{toast(tr('الحد 20 موقعًا','Limit: 20 places'));return;}if(!safeSet(FKEY,favs))toast(tr('لم يتم حفظ التغيير بشكل دائم','Could not persist change'));renderFaves();};
E('rplusCityReset').onclick=()=>{userPicked=true;rmwClearLocation();renderMobileWeather()};
function candidate(q){const n=normalize(q);return CITIES.map((c,i)=>({name:CN(c),lat:c.lat,lon:c.lon,city:i,search:[c.ar,c.en]})).filter(c=>c.search.some(x=>normalize(x).includes(n))).slice(0,8);}
function appendResult(box,p,mapOnly=false){const b=mk('button',p.name+(p.admin?' · '+p.admin:''));b.type='button';b.onclick=()=>{if(mapOnly){box.style.display='none';E('gsQ').value=p.name;map.flyTo([+p.lat,+p.lon],10,{duration:1});L.popup().setLatLng([+p.lat,+p.lon]).setContent(mk('span',p.name)).openOn(map);}else{choose(p);box.replaceChildren();}};box.append(b)}
async function lookup(q){
 const u=new URL('https://geocoding-api.open-meteo.com/v1/search');u.search=new URLSearchParams({name:q,count:'8',countryCode:'SA',language:LANG==='en'?'en':'ar',format:'json'}).toString();
 const r=await fetch(u,{signal:AbortSignal.timeout(12000)});if(!r.ok)throw Error('HTTP '+r.status);const j=await r.json();
 return (Array.isArray(j.results)?j.results:[]).filter(x=>x.country_code==='SA').map(x=>({name:String(x.name||''),lat:x.latitude,lon:x.longitude,admin:String(x.admin1||'')})).filter(validPlace);
}
E('rplusSearch').onsubmit=async e=>{e.preventDefault();const q=E('rplusQuery').value.trim(),box=E('rplusResults'),seq=++searchSeq;box.replaceChildren();if(q.length<2){box.append(mk('small',tr('اكتب حرفين على الأقل','Enter at least two characters')));return;}
 const local=candidate(q);for(const p of local)appendResult(box,p);
 const msg=mk('small',tr('جارٍ البحث في السعودية…','Searching Saudi Arabia…'));box.append(msg);
 try{const rs=await lookup(q);if(seq!==searchSeq)return;msg.remove();for(const p of rs)if(!local.some(x=>coords(x)===coords(p)))appendResult(box,p);if(!box.children.length)box.append(mk('small',tr('لا توجد نتائج','No results')));}
 catch(e){if(seq!==searchSeq)return;msg.textContent=tr('البحث الخارجي غير متاح؛ المدن المحلية فقط','External search unavailable; local cities only');}
};
E('rplusQuery').addEventListener('input',()=>{searchSeq++;E('rplusResults').replaceChildren()});
let deskSearchSeq=0;E('gsQ').addEventListener('keydown',async e=>{if(e.key!=='Enter')return;e.preventDefault();const q=E('gsQ').value.trim(),seq=++deskSearchSeq;if(q.length<2)return;const box=E('gsRes'),msg=mk('small',tr('بحث مواقع إضافية…','Searching additional places…'));box.append(msg);box.style.display='block';try{const rs=await lookup(q);if(seq!==deskSearchSeq||E('gsQ').value.trim()!==q)return;msg.remove();rs.forEach(p=>appendResult(box,p,true));if(!rs.length)box.append(mk('small',tr('لا توجد مواقع إضافية','No additional places')));}catch(e){if(seq===deskSearchSeq)msg.textContent=tr('تعذر البحث الخارجي','External search unavailable');}});
E('gsQ').addEventListener('input',()=>deskSearchSeq++);
E('rmwMapGo').addEventListener('click',()=>{if(rmwLocation){const {lat,lon}=rmwLocation;setTimeout(()=>map.flyTo([+lat,+lon],10,{duration:1}),200)}});
function sky(c,fresh){if(!fresh||!Number.isFinite(c.weather_code))return 'neutral';let k=c.weather_code;if(k>=95)return 'storm';if([45,48].includes(k))return 'fog';if(k>=51)return 'rain';if(k>=1&&k<=3)return 'cloud';return c.is_day===0?'clear-night':'clear-day';}
function hourBounds(){const now=new Date(Date.now()+3*3600e3),start=Math.ceil(now.getTime()/3600000)*3600000;return Array.from({length:24},(_,i)=>new Date(start+i*3600000).toISOString().slice(0,16));}
const modelDefs=[['ECMWF','ecmwf_ifs025'],['GFS','gfs_seamless'],['ICON','icon_seamless']];
async function modelRequest(p,def,hours){const [name,model]=def;const u=new URL('https://api.open-meteo.com/v1/forecast');u.search=new URLSearchParams({latitude:p.lat,longitude:p.lon,hourly:'temperature_2m,precipitation',forecast_days:'3',timezone:'Asia/Riyadh',models:model,temperature_unit:'celsius'}).toString();const r=await fetch(u,{signal:AbortSignal.timeout(14000)});if(!r.ok)throw Error('HTTP '+r.status);const raw=await r.json(),h=(Array.isArray(raw)?raw[0]:raw)?.hourly;if(!Array.isArray(h?.time))throw Error('no model');const ps=h.precipitation??h['precipitation_'+model],ts=h.temperature_2m??h['temperature_2m_'+model],ix=new Map(h.time.map((v,i)=>[v,i])),indices=hours.map(v=>ix.get(v));if(!indices.every(i=>Number.isInteger(i)&&Number.isFinite(ps?.[i])&&ps[i]>=0&&Number.isFinite(ts?.[i])))throw Error('incomplete forecast');return {name,temp:ts[indices[0]],rain:indices.reduce((sum,i)=>sum+ps[i],0)}}
function renderModels(){
 const el=E('rplusModelOutput');el.replaceChildren();if(modelStatus==='loading'){el.textContent=tr('جارٍ جلب النماذج الثلاثة…','Loading three models…');return;}
 if(modelStatus!=='done'){el.textContent=tr('قارن توقع 24 ساعة للمدينة أو الموقع المختار.','Compare the next 24 hours for the selected place.');return;}
 const full=modelRows.filter(x=>Number.isFinite(x.rain)),table=mk('table'),thead=mk('thead'),h=mk('tr');[tr('النموذج','Model'),tr('حرارة أول ساعة °م','First-hour °C'),tr('مطر 24س ملم','24h mm')].forEach(x=>h.append(mk('th',x)));thead.append(h);table.append(thead);const body=mk('tbody');for(const v of modelRows){const row=mk('tr');row.append(mk('td',v.name),mk('td',Number.isFinite(v.temp)?v.temp.toFixed(1):'—'),mk('td',Number.isFinite(v.rain)?v.rain.toFixed(1):'—'));body.append(row)}table.append(body);el.append(table);
 const p=mk('strong');if(full.length===3){const spread=k=>Math.max(...full.map(x=>x[k]))-Math.min(...full.map(x=>x[k]));p.textContent=tr('فرق أعلى وأدنى نموذج: ','Model range: ')+spread('temp').toFixed(1)+'°C · '+spread('rain').toFixed(1)+' mm';}else p.textContent=tr('لا يمكن حساب اتفاق النماذج الثلاثة؛ بيانات ناقصة.','Three-model agreement unavailable: missing data.');el.append(p,mk('p',modelFirst+' → '+modelLast+' · '+tr('بتوقيت السعودية. فرق النماذج لا يقيس دقة التوقع أو خطر السيول.','Saudi time. Model spread is not accuracy or flood-risk probability.')));
}
E('rplusCompare').onclick=async()=>{const p=selected(),key=coords(p),hours=hourBounds(),cacheKey=key+'|'+hours[0],seq=++modelSeq;modelKey=key;const cached=modelCache.get(cacheKey);
 if(cached&&Date.now()-cached.ts<30*60000){modelRows=cached.rows;modelFirst=hours[0];modelLast=hours.at(-1);modelFetched=cached.ts;modelStatus='done';renderModels();return;}
 modelStatus='loading';renderModels();const rows=await Promise.all(modelDefs.map(def=>modelRequest(p,def,hours).catch(()=>({name:def[0]}))));if(seq!==modelSeq||coords(selected())!==key)return;modelRows=rows;modelFirst=hours[0];modelLast=hours.at(-1);modelStatus='done';modelFetched=Date.now();if(rows.every(x=>Number.isFinite(x.rain))&&!p.gps){modelCache.set(cacheKey,{rows,ts:modelFetched});if(modelCache.size>12)modelCache.delete(modelCache.keys().next().value)}renderModels();};
E('rplusThreshold').value=String(settings.threshold);
E('rplusThreshold').onchange=()=>{settings.threshold=+E('rplusThreshold').value;safeSet(NKEY,{enabled:settings.enabled,threshold:settings.threshold});if(state)render(state);};
E('rplusNotify').onclick=async()=>{settings.enabled=!settings.enabled;safeSet(NKEY,{enabled:settings.enabled,threshold:settings.threshold});if(settings.enabled&&'Notification' in window&&Notification.permission==='default'){try{await Notification.requestPermission()}catch(e){}}if(state)render(state)};
function rainReminder(s,p){
 let text=tr('التذكير يعمل أثناء فتح المنصة فقط؛ ليس إنذارًا رسميًا.','Reminder checks while the site is open only; not an official warning.');
 E('rplusNotify').textContent=settings.enabled?tr('إيقاف','Turn off'):tr('تفعيل','Enable');E('rplusNotify').setAttribute('aria-pressed',String(settings.enabled));
 if(!settings.enabled){E('rplusNotice').textContent=text;return;}
 if(!s.fresh||s.loading||!navigator.onLine||!Number.isFinite(s.rainfall)){E('rplusNotice').textContent=tr('بانتظار توقع حديث كامل؛ لن يُرسل تذكير من بيانات قديمة.','Waiting for complete recent forecast; no reminder from stale data.')+' '+text;return;}
 if(s.rainfall>=settings.threshold){
 const body=tr('توقع هطول لدى ','Forecast rain for ')+p.name+' · '+s.rainfall.toFixed(1)+' mm/24h';E('rplusNotice').textContent=body+' · '+text;
 const key=coords(p)+'|'+settings.threshold;const last=settings.last[key]||0;
 if(Date.now()-last>6*3600000){settings.last[key]=Date.now();toast(body);if('Notification' in window&&Notification.permission==='granted'){(async()=>{try{const reg=await navigator.serviceWorker?.getRegistration();if(reg)await reg.showNotification(tr('رصد · تذكير توقع المطر','RASD · rain forecast reminder'),{body,tag:'rasd-forecast-reminder'});else new Notification(tr('رصد · تذكير توقع المطر','RASD · rain forecast reminder'),{body});}catch(e){}})();}}
 }else E('rplusNotice').textContent=tr('التوقع دون حد التذكير المختار.','Forecast below your reminder threshold.')+' '+text;
}
function render(s){state=s;const p=selected();E('rmwCurrent').closest('.rmw-hero').dataset.sky=sky(s.cu,s.fresh);renderFaves();E('rplusPlacesTitle').textContent=tr('المدن والمواقع','Cities & places');E('rplusFavTitle').textContent=tr('المفضلة','Favorites');E('rplusQuery').placeholder=tr('مدينة أو موقع في السعودية','City or place in Saudi Arabia');E('rplusQuery').ariaLabel=E('rplusQuery').placeholder;E('rplusSearchBtn').textContent=tr('بحث','Search');E('rplusCityReset').textContent=tr('العودة إلى المدينة','Return to city');E('rplusOfficialTitle').textContent=tr('الإنذار المبكر الرسمي','Official early warnings');E('rplusOfficialStatus').textContent=tr('لا يتوفر اتصال مباشر موثّق حاليًا. راجع الإنذارات عند المصدر الرسمي؛ عدم العرض هنا لا يعني عدم وجود إنذار.','A verified live feed is not connected. Check official warnings at source; no display here does not mean no warning.');E('rplusNcm').textContent=tr('المركز الوطني للأرصاد ↗','National Center for Meteorology ↗');E('rplusModelTitle').textContent=tr('مقارنة النماذج الثلاثة','Three-model comparison');E('rplusCompare').textContent=tr('قارن','Compare');E('rplusRainTitle').textContent=tr('تذكير المطر المتوقع','Forecast rain reminder');E('rplusThresholdLabel').textContent=tr('الحد خلال 24 ساعة (ملم)','24-hour threshold (mm)');if(modelKey!==coords(p)){modelSeq++;modelKey=coords(p);modelStatus='';modelRows=[];}else if(modelStatus==='done'&&Date.now()-modelFetched>30*60000&&modelFetched){modelStatus='';}renderModels();rainReminder(s,p);const off=E('rplusOffline');off.hidden=navigator.onLine;off.textContent=tr('غير متصل: آخر بيانات المدن المحفوظة قديمة. الخرائط الخارجية والطقس الحي يتطلبان الإنترنت.','Offline: saved city forecasts may be old. External maps and live weather require internet.');}
window.RASDWeatherPlus={render};
window.addEventListener('online',()=>{renderMobileWeather();if(rmwLocation)rmwFetchLocation();else{wxForce=true;loadWX()}});window.addEventListener('offline',()=>renderMobileWeather());
if('serviceWorker' in navigator&&window.isSecureContext){navigator.serviceWorker.register('./rasd-sw.js').catch(()=>{});}
renderMobileWeather();
})();

/* Read-only GIS audit: linked directly from validation; no operational model change. */
(function(){
 const path='./data/gis-validation/deployed_grid_audit.json';
 let audit=null,started=false;
 function add(){
   const host=document.getElementById('rsContent');
   const active=host?.querySelector('[data-glvalidation="factors"].on');
   const warning=active&&host.querySelector('.rs-warning');
   if(!warning)return;
   const tr=(a,b)=>typeof t==='function'?t(a,b):a;
   let detail=warning.querySelector('[data-grid-audit]');
   if(!detail){
     detail=document.createElement('span');detail.dataset.gridAudit='1';
     detail.style.cssText='display:block;margin-top:5px;font-size:.9em;line-height:1.4';
     const summary=document.createElement('span');summary.dataset.gridAuditSummary='1';detail.append(summary);
     const link=document.createElement('a');link.href=path;link.target='_blank';link.rel='noopener';link.style.cssText='color:inherit;text-decoration:underline;margin-inline-start:.5em';
     link.textContent=tr('تفاصيل التدقيق (JSON) ↗','Audit details (JSON) ↗');detail.append(link);warning.append(detail);
   }
   const summary=detail.querySelector('[data-grid-audit-summary]');
   const f=audit?.flood_event,c=audit?.coverage;
   if(f&&c&&Number.isFinite(c.complete_pct)&&Number.isInteger(f.complete_points)&&Number.isInteger(f.unique_complete_250m_cells)){
     const msg=tr('تدقيق 250م داخل الحدود الحسابية السابقة: '+c.complete_pct.toFixed(2)+'% تغطية مشتركة؛ '+f.complete_points+' نقطة من حدث واحد في '+f.unique_complete_250m_cells+' خلايا مكتملة. ليست دقة تنبؤ.','250 m legacy-boundary audit: '+c.complete_pct.toFixed(2)+'% common coverage; '+f.complete_points+' one-event points in '+f.unique_complete_250m_cells+' complete cells. Not forecast accuracy.');
     if(summary.textContent!==msg)summary.textContent=msg;
   }
   if(!started){started=true;fetch(path,{cache:'no-cache'}).then(r=>{if(!r.ok)throw Error('audit unavailable');return r.json()}).then(j=>{audit=j;add()}).catch(()=>{});}
 }
 function init(){
   const host=document.getElementById('rsContent');if(!host)return;
   new MutationObserver(add).observe(host,{childList:true,subtree:true});add();
 }
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init();
})();
