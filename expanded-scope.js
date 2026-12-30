/* Expanded study reference only. Never changes HOME, D.boundary, weights or existing FSI. */
(function(){
 const labels=(a,b)=>t(a,b);
 async function init(){
   try{
     const [geo,report]=await Promise.all(['./data/web/expanded_scope_20261230.geojson','./data/gis-validation/expanded_scope_20261230.json'].map(p=>fetch(p).then(r=>{if(!r.ok)throw Error('scope source unavailable');return r.json()})));
     if(!geo.features?.length||!report.basins?.union_area_km2_utm37n)throw Error('invalid scope');
     const layer=L.geoJSON(geo,{style:{color:'#38bdf8',weight:2.6,fill:false,interactive:false}}).addTo(map);
     const bounds=layer.getBounds();if(!bounds.isValid())throw Error('invalid bounds');
     bnd.setStyle({color:'#fbbf24',weight:1.7,dashArray:'5 4',fillOpacity:0});
     if(window.outMask&&map.hasLayer(window.outMask))map.removeLayer(window.outMask);
     function fit(){map.setMinZoom(0);map.setMaxBounds(bounds.pad(.25));map.fitBounds(bounds,{padding:[15,15]});}
     document.getElementById('mapStudy').onclick=fit;
     if(document.getElementById('p-ov')?.classList.contains('on'))fit();
     let image=null,load=null;
     const c=L.control({position:'bottomleft'});
     c.onAdd=()=>{
       const el=L.DomUtil.create('div','rasd-scope-legend');
       el.style.cssText='background:rgba(7,25,43,.93);color:white;border:1px solid #5490b6;border-radius:7px;padding:6px 8px;font:11px/1.5 system-ui;max-width:215px';
       L.DomEvent.disableClickPropagation(el);L.DomEvent.disableScrollPropagation(el);
       const a=document.createElement('div'),b=document.createElement('div'),label=document.createElement('label'),check=document.createElement('input'),title=document.createElement('span'),key=document.createElement('div'),status=document.createElement('small');
       a.style.color='#7dd3fc';b.style.color='#fbbf24';label.style.cssText='display:flex;align-items:center;gap:5px;cursor:pointer';check.type='checkbox';label.append(check,title);key.hidden=true;key.style.cssText='display:flex;gap:6px;flex-wrap:wrap';key.style.display='none';
       [3,4,5,6,7,8].forEach((v,i)=>{const item=document.createElement('span');item.style.color=['#91c1d6','#37a05b','#f5b06a','#e0581d','#c11984','#a78bfa'][i];item.textContent='━ '+v;key.append(item);});
       function text(){a.textContent=labels('━ نطاق الدراسة الموسع: 202,593 كم²','━ Expanded study scope: 202,593 km²');b.textContent=labels('┄ حدود الحساب السابقة: 151,288 كم²','┄ Legacy calculation scope: 151,288 km²');title.textContent=labels('رتب الأودية 3–8 (معاينة 250م)','Stream orders 3–8 (250 m preview)');}
       text();document.getElementById('langBtn')?.addEventListener('click',()=>requestAnimationFrame(text));
       check.onchange=async()=>{
         if(!check.checked){if(image)map.removeLayer(image);key.style.display='none';status.textContent='';return;}
         try{
           if(!image){
             load=load||fetch('./data/web/stream_order_250m.b64').then(r=>{if(!r.ok)throw Error('preview unavailable');return r.text()}).then(s=>L.imageOverlay('data:image/png;base64,'+s.trim(),report.preview.bounds_lat_lon,{opacity:.9,interactive:false,zIndex:350}));
             image=await load;
           }
           if(check.checked){image.addTo(map);layer.bringToFront();bnd.bringToFront();key.hidden=false;key.style.display='flex';status.textContent=labels('أقصى رتبة في خلية العرض؛ ليست خريطة مسافات','Maximum order per display cell; not a distance raster');}
         }catch(e){load=null;check.checked=false;status.textContent=labels('تعذر تحميل المعاينة','Preview unavailable');}
       };
       el.append(a,b,label,key,status);return el;
     };c.addTo(map);
   }catch(e){console.warn('Expanded scope display not loaded',e);}
 }
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init();
})();
