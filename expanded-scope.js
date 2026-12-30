/* Expanded study reference and presentation-only map keys.
   Never changes D.boundary, scientific ratings, weights, data, or FSI. */
(function(){
 const labels=(a,b)=>t(a,b);
 function installLegend(){
   const mapEl=map.getContainer(),stage=document.getElementById('stage');
   const style=document.createElement('style');
   style.textContent=`
     #map .leaflet-bottom.leaflet-left{bottom:var(--rasd-left-bottom,0px)}
     #map .rasd-map-legend{box-sizing:border-box;width:min(230px,43vw,var(--rasd-key-width,230px));background:rgba(7,25,43,.96);color:#e9f2f6;border:1px solid #48748f;border-radius:9px;box-shadow:0 2px 10px #0006;font:11px/1.4 system-ui;margin-top:3px;margin-bottom:3px;overflow:hidden}
     #map .rasd-map-legend.rasd-key-zoomed{width:min(185px,40vw,var(--rasd-key-width,185px));font-size:10px}
     #map .rasd-map-legend .rasd-key-toggle{display:flex;align-items:center;justify-content:space-between;gap:4px;width:100%;padding:5px 7px;background:#10334a;border:0;color:#bce7ff;font:inherit;font-weight:700;cursor:pointer;text-align:start}
     #map .rasd-map-legend .rasd-key-body{padding:4px 6px;max-height:var(--rasd-key-body-height,110px);overflow-y:auto;overflow-x:hidden;overscroll-behavior:contain;scrollbar-width:thin;scrollbar-color:#5687a1 transparent;box-sizing:border-box}
     #map .rasd-map-legend .rasd-key-body[hidden],#map .rasd-map-legend [hidden],#map .rasd-map-legend .legrow.off{display:none!important}
     #map .rasd-map-legend .legrow,#map .rasd-map-legend .legend{margin:0;justify-content:flex-start;align-items:flex-start;gap:3px 5px;line-height:1.4;font-size:inherit;color:inherit;text-align:start;white-space:normal;overflow-wrap:anywhere}
     #map .rasd-map-legend .rasd-key-body>.legrow,#map .rasd-map-legend .rasd-key-body>.legend,#map .rasd-map-legend .rasd-key-section{border-top:1px solid #335165;padding:4px 0}
     #map .rasd-map-legend .rasd-key-body>.legrow>b{flex:0 0 100%;color:#a9d9f4}
     #map .rasd-map-legend .map-key-label{display:none!important}
     #map .rasd-map-legend .legrow>span,#map .rasd-map-legend .legend>span{max-width:100%;min-width:0;white-space:normal}
     #map .rasd-map-legend .legrow i,#map .rasd-map-legend .legend i{flex-shrink:0}
     #map .rasd-map-legend .rlegend{display:flex;flex-wrap:wrap;justify-content:flex-start;gap:2px;font-size:9px;max-width:100%;color:#d7eaf5}
     #map .rasd-map-legend .rlegend i{width:16px;height:6px}
     #map .rasd-map-legend .legend .bar{width:58px;height:6px}
     #map .rasd-map-legend button:not(.rasd-key-toggle){font-size:inherit;white-space:normal}
     #map .rasd-map-legend .rasd-rank-label{display:flex;align-items:center;gap:5px;cursor:pointer}
     #map .rasd-map-legend .rasd-rank-key{display:flex;gap:5px;flex-wrap:wrap}
     #map .rasd-map-legend .rasd-scope-label{color:#7dd3fc;font-weight:600}
     @media(max-width:600px){#map .rasd-map-legend,#map .rasd-map-legend.rasd-key-zoomed{width:min(162px,42vw,var(--rasd-key-width,162px));font-size:10px}}
   `;
   document.head.appendChild(style);
   const ctl=L.control({position:'bottomleft'});
   let panel,body,toggle,scopeLabel,rankLabel,rankCheck,rankKey,rankStatus,terrainKey;
   ctl.onAdd=()=>{
     panel=L.DomUtil.create('div','rasd-map-legend leaflet-control');
     toggle=document.createElement('button');toggle.type='button';toggle.className='rasd-key-toggle';toggle.setAttribute('aria-controls','rasd-map-key-body');toggle.setAttribute('aria-expanded','true');
     body=document.createElement('div');body.className='rasd-key-body';body.id='rasd-map-key-body';
     scopeLabel=document.createElement('div');scopeLabel.className='rasd-scope-label';scopeLabel.hidden=true;
     const rankSection=document.createElement('div');rankSection.className='rasd-key-section';rankSection.hidden=true;
     const label=document.createElement('label');label.className='rasd-rank-label';rankCheck=document.createElement('input');rankCheck.type='checkbox';rankLabel=document.createElement('span');label.append(rankCheck,rankLabel);
     rankKey=document.createElement('div');rankKey.className='rasd-rank-key';rankKey.hidden=true;
     [3,4,5,6,7,8].forEach((v,i)=>{const item=document.createElement('span');item.style.color=['#91c1d6','#37a05b','#f5b06a','#e0581d','#c11984','#a78bfa'][i];item.textContent='━ '+v;rankKey.append(item);});
     rankStatus=document.createElement('small');rankSection.append(label,rankKey,rankStatus);
     terrainKey=document.createElement('div');terrainKey.className='rasd-key-section';terrainKey.hidden=true;
     panel.append(toggle,body);body.append(scopeLabel,rankSection,terrainKey);
     // Move the original live legend nodes, preserving IDs, listeners, content and style.display.
     const mc=stage.closest('.mapcard'),bar=mc.querySelector('.legbar');
     const rows=bar?[...bar.children]:[...mc.children].filter(e=>e.classList.contains('legrow')||e.id==='fsiLegend');
     rows.forEach(r=>body.append(r));if(bar)bar.remove();
     function renderTitle(){toggle.textContent=labels('مفتاح الخريطة','Map key')+(body.hidden?'  ▸':'  ▾');toggle.setAttribute('aria-expanded',String(!body.hidden));}
     function localize(){
       renderTitle();scopeLabel.textContent=labels('━ نطاق الدراسة الموسع: 202,593 كم²','━ Expanded study scope: 202,593 km²');scopeLabel.title=labels('حدود العرض الموسعة؛ النتائج السابقة لم تُعد حسابها على هذا النطاق.','Expanded display bounds; legacy results have not been recalculated for this scope.');rankLabel.textContent=labels('رتب الأودية 3–8 (معاينة 250م)','Stream orders 3–8 (250 m preview)');
       terrainKey.textContent=labels('التضاريس — خطوط الكنتور والتظليل الطبوغرافي (OpenTopoMap)','Terrain — contours and topographic shading (OpenTopoMap)');
     }
     localize();toggle.onclick=()=>{body.hidden=!body.hidden;renderTitle();layout();};
     document.getElementById('langBtn')?.addEventListener('click',()=>requestAnimationFrame(localize));
     // When selecting a mapped legend, reopen a collapsed panel; toggling off stays unobtrusive.
     document.getElementById('chips')?.addEventListener('click',e=>{const chip=e.target.closest('[data-l]');if(chip&&['geo','soil','geo_ref','soil_ref','elev','fsi','idw'].includes(chip.dataset.l))requestAnimationFrame(()=>{if(chip.classList.contains('on')||chip.getAttribute('aria-pressed')==='true'){body.hidden=false;renderTitle();layout();}});});
     document.getElementById('baseSeg')?.addEventListener('click',()=>requestAnimationFrame(()=>{terrainKey.hidden=mapEl.dataset.basemap!=='terrain';if(!terrainKey.hidden){body.hidden=false;renderTitle();layout();}}));
     terrainKey.hidden=mapEl.dataset.basemap!=='terrain';
     L.DomEvent.disableClickPropagation(panel);L.DomEvent.disableScrollPropagation(panel);
     panel._rankSection=rankSection;
     return panel;
   };
   ctl.addTo(map);
   const corner=panel.parentElement;
   function layout(){
     const wadi=[...corner.children].find(e=>e.querySelector('.wadictl'));
     const scale=[...corner.children].find(e=>e.classList.contains('leaflet-control-scale'));
     // Keep the key under the wadi flow/susceptibility control, above scale.
     if(wadi&&wadi.nextElementSibling!==panel)wadi.after(panel);
     else if(!wadi&&scale&&panel.nextElementSibling!==scale)corner.insertBefore(panel,scale);
     const r=mapEl.getBoundingClientRect();if(!r.height||!r.width)return;
     const p=document.getElementById('player')?.getBoundingClientRect();
     const offset=p&&p.height>0&&p.top<r.bottom&&p.bottom>r.top?Math.max(0,r.bottom-p.top+5):0;
     mapEl.style.setProperty('--rasd-left-bottom',offset+'px');
     const close=map.getZoom()>=9;panel.classList.toggle('rasd-key-zoomed',close);
     const wadiH=wadi?.getBoundingClientRect().height||0,scaleH=scale?.getBoundingClientRect().height||0;
     const room=Math.max(32,r.height-offset-wadiH-scaleH-76);
     panel.style.setProperty('--rasd-key-width',Math.max(96,Math.min(close?185:230,r.width*.43))+'px');
     panel.style.setProperty('--rasd-key-body-height',Math.max(26,Math.min(room-28,r.height*(close?.23:.34)))+'px');
   }
   let raf=0;const queue=()=>{if(!raf)raf=requestAnimationFrame(()=>{raf=0;layout();});};
   new MutationObserver(queue).observe(corner,{childList:true,subtree:true});
   if(typeof ResizeObserver==='function'){const ro=new ResizeObserver(queue);ro.observe(mapEl);const player=document.getElementById('player');if(player)ro.observe(player);}
   map.on('zoomend resize',queue);window.addEventListener('resize',queue);layout();
   return {setScope(layer,report){
     scopeLabel.hidden=false;panel._rankSection.hidden=false;
     let image=null,load=null;
     rankCheck.onchange=async()=>{
       if(!rankCheck.checked){if(image)map.removeLayer(image);rankKey.hidden=true;rankStatus.textContent='';return;}
       try{
         if(!image){load=load||fetch('./data/web/stream_order_250m.b64').then(r=>{if(!r.ok)throw Error('preview unavailable');return r.text()}).then(s=>L.imageOverlay('data:image/png;base64,'+s.trim(),report.preview.bounds_lat_lon,{opacity:.9,interactive:false,zIndex:350}));image=await load;}
         if(rankCheck.checked){image.addTo(map);layer.bringToFront();rankKey.hidden=false;rankStatus.textContent=labels('أقصى رتبة في خلية العرض؛ ليست خريطة مسافات','Maximum order per display cell; not a distance raster');}
       }catch(e){load=null;rankCheck.checked=false;rankStatus.textContent=labels('تعذر تحميل المعاينة','Preview unavailable');}
     };
     queue();
   }};
 }
 async function init(){
   let key;try{key=installLegend();}catch(e){console.warn('Map key not relocated',e);}
   try{
     const [geo,report]=await Promise.all(['./data/web/expanded_scope_20261230.geojson','./data/gis-validation/expanded_scope_20261230.json'].map(p=>fetch(p).then(r=>{if(!r.ok)throw Error('scope source unavailable');return r.json()})));
     if(!geo.features?.length||!report.basins?.union_area_km2_utm37n)throw Error('invalid scope');
     const layer=L.geoJSON(geo,{style:{color:'#38bdf8',weight:2.6,fill:false,interactive:false}}).addTo(map);
     const bounds=layer.getBounds();if(!bounds.isValid())throw Error('invalid bounds');
     // The historical boundary object remains intact for reproducibility, but is never drawn with the expanded scope.
     if(map.hasLayer(bnd))map.removeLayer(bnd);
     if(window.outMask&&map.hasLayer(window.outMask))map.removeLayer(window.outMask);
     window.rasdDisplayBounds=bounds;
     function fit(){map.setMinZoom(0);map.setMaxBounds(bounds.pad(.25));map.fitBounds(bounds,{padding:[15,15]});}
     document.getElementById('mapStudy').onclick=fit;
     if(document.getElementById('p-ov')?.classList.contains('on'))fit();
     if(key)key.setScope(layer,report);
   }catch(e){console.warn('Expanded scope display not loaded',e);}
 }
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init();
})();
