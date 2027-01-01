/* RASD results page: models, factor scores, base data, overlays, tables, figures and database of the manuscript.
   Loaded before the page script of results.html; uses its globals (t, tb, R, LY, map, P). */
let TB=[],FGS=[],CAT=[],OVL={},opac=1;
const LX={},DL='data/downloads/',DLON=true;
const SEC=['map','weights','val','meth','tables','figures','data'];
const GRP=[['models',['النماذج الأحد عشر','The eleven models']],['scores',['درجات العوامل الاثني عشر','Scores of the twelve factors']],['inputs',['البيانات الأساسية وحدث 100 سنة','Base data and 100-year event']],['cover',['الغطاء الأرضي 1990–2025','Land cover 1990–2025']]];
const esc=x=>String(x??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'})[c]);
const LXI={
 i_elev:['نموذج FABDEM بدقة 30 م؛ أزيلت منه المباني والأشجار.','FABDEM at 30 m; buildings and trees removed.','2'],
 i_slope:['محسوب من FABDEM.','Calculated from FABDEM.',null],
 i_hand:['الارتفاع الرأسي فوق أقرب مجرى: القيم الصغيرة هي الأقرب إلى منسوب الوادي.','Vertical height above the nearest channel: low values are close to the level of the wadi bed.',null],
 i_rain:['CHIRPS للفترة 1981–2025 بعد تصحيحه بالمحطات الـ26.','CHIRPS 1981–2025 adjusted to the 26 gauges.','5'],
 i_p100:['توزيع GEV لأقصى مطر يومي سنوي في 26 محطة.','GEV distribution of the yearly maximum daily rainfall at 26 gauges.','23'],
 i_r100:['طريقة رقم المنحنى SCS-CN، ثم متوسط عمق الجريان في المساحة المصرّفة.','SCS curve number method, then mean runoff depth of the drained area.','23'],
 i_geol:['هيئة المساحة الجيولوجية السعودية، 1:250,000، مجمعة حسب السلوك الهيدرولوجي.','Saudi Geological Survey, 1:250,000, grouped by hydrological behaviour.','3'],
 i_soil:['خريطة FAO DSMW، مقياس 1:5,000,000.','FAO DSMW, 1:5,000,000.','4']};
function LXT(k){const x=LX[k];
 if(x.group==='models'){const q=R.classes_all_models_pct.find(z=>z.Model===x.model),mn=x.model.replace('Fuzzy AHP','FAHP').replaceAll('–','-'),A=R.auc.filter(a=>a.model===mn);
  return '</p>'+tb([t('الفئة','Class'),'%'],[...['Very low','Low','Moderate','High','Very high'].map((c,i)=>[t(...C5[i]),q[c].toFixed(1)]),['<b>'+t('عالية + عالية جداً','High + very high')+'</b>','<b>'+q['High + very high'].toFixed(1)+'</b>']])+'<h2 style="margin-top:12px">AUC</h2>'+tb([t('المنطقة','Zone'),t('النقاط','Points'),'AUC'],A.map(a=>[a.zone,a.points,a.auc.toFixed(2)]))+'<p>'+t('الخريطة المعتمدة هي AHP–GRA.','The retained map is AHP–GRA.')}
 if(x.group==='scores'){const M=R.weights_all_methods_pct;
  return t('الدرجة 5 تعني الأكثر ملاءمة للسيول.','Score 5 means the most favourable to flooding.')+'</p>'+tb([t('طريقة الوزن','Weighting method'),t('الوزن %','Weight %')],Object.keys(M).map(m=>[m,M[m][x.factor].toFixed(1)]))+'<p>'+t('حدود الدرجات في تبويب «العوامل والأوزان».','The limits of the scores are in the tab “Factors and weights”.')}
 const q=LXI[k];return t(q[0],q[1])+(q[2]?' '+t('الشكل ','Figure ')+q[2]+t(' في المخطوط.',' of the manuscript.'):'')}
const OV={
 basins:[['الأحواض الرئيسة','Main basins'],{color:'#ffffff',weight:1.8,dashArray:'5 4',fillOpacity:0}],
 wadis_order5up:[['الأودية (رتبة 5–8)','Wadis (order 5–8)'],f=>({color:['#fdae61','#e6550d','#c51b8a','#4a1486'][f.properties.strahler-5],weight:f.properties.strahler-3.6})],
 gauges:[['محطات الأمطار (26)','Rain gauges (26)'],'#2b8cff'],
 dams:[['السدود (12)','Dams (12)'],'#ffffff'],
 photo_localities:[['المواقع المصورة (22)','Photographed localities (22)'],'#ffd23f'],
 floods_allith_jeddah:[['سيول الليث 2018 وجدة 2022','Floods: Al-Lith 2018, Jeddah 2022'],f=>({color:f.properties.sensor==='both sensors'?'#00e5ff':'#1400c8',weight:.6,fillOpacity:.85})],
 floods_makkah:[['سيول مكة المكرمة (5 أحداث)','Floods in Makkah (5 events)'],{color:'#e0119d',weight:.8,fillOpacity:.8}],
 provinces:[['حدود المنطقتين','Province limits'],{color:'#c4007a',weight:1.8,fillOpacity:0}],
 roads:[['الطرق الرئيسة','Main roads'],{color:'#222',weight:1.3}]};
const BT={'Turabah':'Wadi Turabah','Ranyah':'Wadi Ranyah','Bisha':'Wadi Bishah','Fatimah':'Wadi Fatimah','Rabigh':'Wadi Rabigh','Khulais–Murwani':'Wadi Khulais','Al-Lith':'Wadi Al-Lith','Yiba':'Wadi Yiba',"Na'man–Uranah":"Wadi Na'man",'Qanuna':'Wadi Qanunah','Hali':'Wadi Hali'};
function pop(k,p){
 if(k==='basins'){const T=TB.find(x=>x.id==='4'),r=T&&T.rows.find(z=>z[0].replace('’',"'")===BT[p.name]);return '<b>'+esc(p.name)+'</b>'+(r?'<br>'+T.rows[0].slice(1).map((h,i)=>esc(h)+': '+esc(r[i+1])).join('<br>'):'')}
 if(k==='gauges')return `<b>${esc(p.name)} (${esc(p.code)})</b><br>${t('المتوسط السنوي','Annual mean')}: ${Math.round(p.mean_mm_yr)} mm<br>${t('مطر يومي، 10 سنوات','Daily rain, 10-year')}: ${p.P10_mm_day} mm<br>${t('مطر يومي، 100 سنة','Daily rain, 100-year')}: ${p.P100_mm_day} mm`;
 if(k==='dams'){const M=t('مليون م³','million m³');return `<b>${esc(t(p.ar,p.en))}</b><br>${t('سنة الإنشاء','Year')}: ${p.year??'—'}<br>${t('السعة','Capacity')}: ${p.cap==null?'—':p.cap+' '+M}<br>${t('حجم سيل 100 سنة (تقدير)','100-year flood (estimate)')}: ${p.flood} ${M}<br>${t('الجزء الذي يمكن تخزينه','Share that could be stored')}: ${p.share==null?'—':p.share>=100?t('السيل كاملاً','whole flood'):p.share+'%'}<br><small>${t('الجدول G3','Table G3')}</small>`}
 if(k==='photo_localities')return `<b>${esc(p.locality)}</b><br>${t('الفئتان العليان ضمن 3 كم','High + very high within 3 km')}: ${p.GRA_high_pct}%<br>${t('دقة الموقع','Precision')}: ${esc(p.precision_km)} km`;
 if(k==='wadis_order5up')return t('رتبة سترالر ','Strahler order ')+p.strahler;
 return esc(p.event?p.event+' – '+p.sensor:p.event_date||p.province||p.type||'')}
async function ovl(k,on){
 if(!on){if(OVL[k])map.removeLayer(OVL[k]);return}
 if(!OVL[k]){const r=await fetch(P+'vector/'+k+'.geojson');if(!r.ok)return;const g=await r.json(),st=OV[k][1];OVL[k]=L.geoJSON(g,typeof st==='string'?{pointToLayer:(f,q)=>L.circleMarker(q,{radius:5.5,color:'#111',weight:1.2,fillColor:st,fillOpacity:1})}:{style:st}).bindPopup(l=>pop(k,l.feature.properties))}
 OVL[k].addTo(map)}
function csv(i){const x=TB[i],b=new Blob(['\ufeff'+x.rows.map(r=>r.map(c=>'"'+String(c).replaceAll('"','""')+'"').join(',')).join('\n')],{type:'text/csv'}),a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='RASD_Table_'+x.id+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),4000)}
function zoom(n){const f=FGS[n];$('zm').innerHTML='<p style="color:#fff">'+t('الشكل ','Figure ')+f.n+'. '+esc(t(...f.title))+' — '+t('اضغط للإغلاق','click to close')+'</p>'+f.files.map(q=>`<img src="${P}figures/${q}" alt="${esc(f.title[1])}">`).join('<br>');$('zm').style.display='block'}
addEventListener('keydown',e=>{if(e.key==='Escape'&&$('zm'))$('zm').style.display='none'});
const TG=[['area',['منطقة الدراسة','Study area']],['method',['البيانات والطرق','Data and methods']],['result',['النتائج','Results']],['rasd',['المنصة','Platform']],['app',['الملاحق','Appendices']]];
const TBL=x=>x?'<div dir="ltr" style="text-align:left">'+tb(x.rows[0].map(esc),x.rows.slice(1).map(r=>r.map(esc)))+'</div>':'';
function drawT(q=''){q=q.trim().toLowerCase();
 $('tl').innerHTML=TG.map(([g,n])=>{const A=TB.map((x,i)=>[x,i]).filter(([x])=>x.group===g&&(!q||(x.id+' '+x.title.join(' ')+' '+x.rows.flat().join(' ')).toLowerCase().includes(q)));
  return A.length?'<h2 style="margin-top:16px">'+t(...n)+'</h2>'+A.map(([x,i])=>`<details><summary>${t('الجدول ','Table ')}${x.id}. ${esc(t(...x.title))}</summary><p dir="ltr" style="text-align:left">${esc(x.title[1])}</p>${TBL(x)}${DLON?`<button style="margin-top:8px" onclick="csv(${i})">CSV</button>`:''}</details>`).join(''):''}).join('')||'<p>'+t('لا نتائج','No result')+'</p>'}
const DG=[['results',['الخرائط النهائية (90 م)','Final maps (90 m)']],['models',['النماذج الأحد عشر (90 م)','The eleven models (90 m)']],['scores',['درجات العوامل (90 م)','Scores of the factors (90 m)']],['values',['قيم العوامل وحدث 100 سنة','Values of the factors and of the 100-year event']],['classes',['الجيولوجيا والتربة (فئات)','Geology and soils (classes)']],['vectors',['الطبقات المتجهة (GeoPackage)','Vector layers (GeoPackage)']],['tables',['الجداول','Tables']]];
function drawData(){
 $('tbls').innerHTML='<h2>'+t('جداول المخطوط','Tables of the manuscript')+` (${TB.length})</h2><input type="search" id="tq" placeholder="${t('بحث: مدينة، عامل، نموذج…','Search: town, factor, model…')}"><div id="tl"></div>`;$('tq').oninput=e=>drawT(e.target.value);drawT();
 $('figs').innerHTML='<h2>'+t('أشكال المخطوط','Figures of the manuscript')+` (${FGS.length})</h2><div class="fg">`+FGS.map((f,i)=>`<figure><img loading="lazy" src="${P}figures/${f.files[f.files.length-1]}" alt="${esc(f.title[1])}" onclick="zoom(${i})"><figcaption><b>${t('الشكل ','Figure ')}${f.n}.</b> ${esc(t(...f.title))}</figcaption></figure>`).join('')+'</div>';$('zm').onclick=()=>$('zm').style.display='none';
 $('dat').innerHTML='<h2>'+t('قاعدة البيانات','Database')+'</h2><p>'+t('الإحداثيات WGS 84 / UTM 37N. الشبكة الأصلية 30 م؛ نسخ الويب بدقة 90 أو 270 م. ملفات 30 م متاحة لدى فريق المشروع عند الطلب.','WGS 84 / UTM 37N. The original grid is 30 m; the web copies are at 90 or 270 m. The 30 m files are held by the project team and available on request.')+'</p><p>'+t('كل طبقة تبقى خاضعة لرخصة مصدرها. المشتقات من FABDEM برخصة CC BY-NC-SA 4.0. المضلعات الجيولوجية الأصلية تُطلب من هيئة المساحة الجيولوجية السعودية.','Each layer keeps the licence of its source. FABDEM derivatives are under CC BY-NC-SA 4.0. The original geological polygons must be requested from the Saudi Geological Survey.')+'</p>'+(DLON?'':'<div class="warn" style="margin:10px 0">'+t('هذه نسخة معاينة: ملفات التنزيل ستكون في الموقع العام.','This is a preview: the files will be downloadable on the public site.')+'</div>')
  +DG.map(([g,n])=>'<h2 style="margin-top:16px">'+t(...n)+'</h2>'+tb([t('الملف','File'),t('المحتوى','Content'),'MB'],CAT.filter(c=>c.g===g).map(c=>[DLON?`<a style="color:#6fe0d5" href="${DL+c.p}" download>${esc(c.f)}</a>`:esc(c.f),esc(c.d),Math.max(c.mb,.1).toFixed(1)]))).join('')
  +'<h2 style="margin-top:16px">'+t('مصادر البيانات (الجدول 6)','Data sources (Table 6)')+'</h2>'+TBL(TB.find(x=>x.id==='6'))}
function drawLayers(){
 $('ly').innerHTML=['fsi','haz','risk','agr'].map(k=>`<button data-k="${k}">${t(...LY[k].n)}</button>`).join('')+GRP.map(([g,n])=>`<select aria-label="${n[1]}"><option value="">${t(...n)}</option>${Object.entries(LY).filter(([k,o])=>o.g===g||(g==='cover'&&o.y)).map(([k,o])=>`<option value="${k}">${t(...o.n)}</option>`).join('')}</select>`).join('');
 $('ly').querySelectorAll('button').forEach(b=>b.onclick=()=>show(b.dataset.k));$('ly').querySelectorAll('select').forEach(q=>q.onchange=()=>q.value&&show(q.value));
 $('ovs').innerHTML=`<label>${t('وضوح الخريطة','Map opacity')} <input id="op" type="range" min="20" max="100" value="${opac*100}"></label>`+Object.entries(OV).map(([k,v])=>`<label><input type="checkbox" data-o="${k}">${t(...v[0])}</label>`).join('');
 $('op').oninput=e=>{opac=e.target.value/100;cur&&cur.setOpacity(opac)};$('ovs').querySelectorAll('[data-o]').forEach(c=>c.onchange=()=>{ovl(c.dataset.o,c.checked);mkOver()});drawData()}
function mark(k){$('ly').querySelectorAll('button').forEach(b=>b.classList.toggle('on',b.dataset.k===k));$('ly').querySelectorAll('select').forEach(q=>{q.value=[...q.options].some(z=>z.value===k)?k:'';q.classList.toggle('on',!!q.value)})}
function legend2(o){return o.r?`<span dir="ltr">${o.r.min}<i class="ramp" style="background:linear-gradient(to right,${o.r.stops.join(',')})"></i>${o.r.max} ${t(...o.r.unit)}</span>`:o.it.map(([c,a,e])=>`<span><i style="background:${c}"></i>${t(a,e)}</span>`).join('')}
function setData(lx,tx,fx,cx){TB=tx;FGS=fx;CAT=cx;lx.forEach(x=>{LX[x.id]=x;LY[x.id]={f:x.file,n:x.name,g:x.group,b:x.bounds,...(x.legend.type==='ramp'?{r:x.legend}:{it:x.legend.items})}})}
