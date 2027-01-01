/* Map legend: one panel inside the main map with the key of every displayed layer.
   It stands at the bottom left or at the bottom right, on the side that hides less of the study area.
   Presentation only: no data, class or rating is changed here. */
(function(){
 const $id=i=>document.getElementById(i), mapEl=map.getContainer(), stage=$id('stage'); if(!stage) return;
 const css=document.createElement('style'); css.textContent=`
 #map .rasd-legend{position:absolute;z-index:850;box-sizing:border-box;background:rgba(7,25,43,.94);color:#e9f2f6;border:1px solid #48748f;border-radius:9px;box-shadow:0 2px 10px #0006;font:11.5px/1.4 system-ui,sans-serif;overflow:hidden;cursor:default;display:flex;flex-direction:column}
 #map .rasd-legend .lg-head{display:flex;background:#10334a;flex:none}
 #map .rasd-legend .lg-head button{border:0;background:none;color:#bce7ff;font:inherit;font-weight:700;padding:5px 9px;cursor:pointer}
 #map .rasd-legend .lg-head button:hover{background:#1a4a69}#map .rasd-legend .lg-t{flex:1;text-align:start}
 #map .rasd-legend .lg-body{padding:1px 9px 5px;overflow:auto;overscroll-behavior:contain;scrollbar-width:thin;scrollbar-color:#5687a1 transparent}
 #map .rasd-legend .lg-body>*{margin:0!important;padding:5px 0;border-top:1px solid #335165}#map .rasd-legend .lg-body>* *{break-inside:avoid}#map .rasd-legend .lg-body>.lg-first{border-top:0}
 #map .rasd-legend.lg-two .lg-body{columns:2;column-gap:16px;column-rule:1px solid #335165}
 #map .rasd-legend [hidden],#map .rasd-legend .legrow.off,#map .rasd-legend .map-key-label{display:none!important}
 #map .rasd-legend .legrow,#map .rasd-legend .legend{justify-content:flex-start;align-items:center;gap:3px 9px;flex-wrap:wrap;font-size:inherit;color:inherit;text-align:start;white-space:normal;overflow-wrap:anywhere}
 #map .rasd-legend .legrow>b,#map .rasd-legend .legend>b,#map .rasd-legend .wadictl>b{display:block;flex:0 0 100%;color:#a9d9f4;font-size:inherit;font-weight:700}
 #map .rasd-legend .legrow>span,#map .rasd-legend .legend>span{max-width:100%;min-width:0;white-space:normal}
 #map .rasd-legend .legrow i,#map .rasd-legend .legend i{flex-shrink:0}
 #map .rasd-legend .wseg button{font-size:11px;padding:3px 4px}#map .rasd-legend .rlegend{flex-wrap:wrap;justify-content:flex-start;font-size:10px;color:inherit}#map .rasd-legend .rlegend i{width:21px;height:8px}
 #map .rasd-legend .wleg span{white-space:nowrap}#map .rasd-legend.lg-two .wleg i,#map .rasd-legend.lg-sm .wleg i{width:12px}#map .rasd-legend.lg-two .wleg span,#map .rasd-legend.lg-sm .wleg span{gap:4px}#map .rasd-legend.lg-two .wleg,#map .rasd-legend.lg-sm .wleg{gap:3px 4px}
 #map .rasd-legend.lg-two .rlegend i{width:17px}#map .rasd-legend.lg-sm .rlegend i{width:16px}#map .rasd-legend .legend .bar{width:110px;height:7px}#map .rasd-legend .infob{font-size:10.5px}
 #map .rasd-legend .lg-sym{display:inline-block;width:14px;text-align:center}`;
 css.textContent+=`
 #stage .lz-menu{position:absolute;z-index:900;display:flex;flex-direction:column;gap:3px;min-width:120px;max-height:80%;overflow:auto;padding:4px;background:#091a25f5;border:1px solid #38616d;border-radius:9px;box-shadow:0 2px 10px #0006;font:12px/1.3 system-ui,sans-serif}
 #stage .lz-menu[hidden]{display:none}#stage .lz-menu button{border:1px solid #38616d;border-radius:7px;background:#102b38;color:#e3f2f3;font:inherit;padding:5px 9px;text-align:start;cursor:pointer}#stage .lz-menu button:hover,#stage .lz-menu button:focus-visible{background:#176b69}#stage .lz-none{color:#cfe3e6;padding:4px 6px}`;
 document.head.appendChild(css);
 const el=(tag,cls)=>{const e=document.createElement(tag);e.className=cls||'';return e;};
 const panel=el('div','rasd-legend'), head=el('div','lg-head'), title=el('button','lg-t'), swap=el('button','lg-s'), body=el('div','lg-body');
 panel.dataset.legend='map'; title.type=swap.type='button'; body.id='rasdLegendBody'; title.setAttribute('aria-controls',body.id); head.append(title,swap); panel.append(head,body); mapEl.append(panel);
 L.DomEvent.disableClickPropagation(panel); L.DomEvent.disableScrollPropagation(panel);
 const on=k=>!!document.querySelector(`#chips .chip[data-l="${k}"]`)?.classList.contains('on');
 // existing live legend rows are moved, not copied: identifiers, listeners and content are kept
 const rows=['rLegRow','idwLegRow','fsiLegend','geoLegend','soilLegend','elevLegend','geoRefLegend','soilRefLegend'].map($id).filter(Boolean);
 const own=k=>stage.closest('.mapcard').querySelector(`[data-i="${k}"]`)?.closest('.legrow');
 const stRow=own('legSt'), riskRow=own('legRisk'), bar=stage.closest('.mapcard').querySelector('.legbar');
 const extra=el('div','legrow'), dem=el('div','legrow'), radar=el('div','legrow'), fsiT=el('b');
 [wadiKey,dem,...rows.filter(r=>r.id!=='rLegRow'),extra,$id('rLegRow'),radar,stRow,riskRow].filter(Boolean).forEach(r=>body.append(r)); if(bar) bar.remove();
 let open=mapEl.clientWidth>=600, side='left', manual=false;
 const pt=(c,x)=>`<span><span class="lg-sym">${c}</span> ${x}</span>`, dot=(f,b)=>`<svg width="12" height="12" style="vertical-align:middle"><circle cx="6" cy="6" r="4.5" fill="${f}" stroke="${b}" stroke-width="1.6"/></svg>`;
 function texts(){
   body.dir=LANG==='en'?'ltr':'rtl';
   const S=(e,h)=>{if(e.innerHTML!==h)e.innerHTML=h;};
   S(title,(open?'▾ ':'▸ ')+t('مفتاح الخريطة','Map legend')); title.setAttribute('aria-expanded',String(open));
   S(swap,'⇄'); swap.title=t('نقل المفتاح إلى الجهة الأخرى','Move the legend to the other side'); swap.setAttribute('aria-label',swap.title);
   S(extra,`<b>${t('رموز أخرى','Other symbols')}</b>`+pt('<svg width="14" height="8"><path d="M0 4h14" stroke="#9fd8ff" stroke-width="2.4"/></svg>',t('حدود منطقة الدراسة','Study area limit'))+
     (on('basin')?pt('<svg width="12" height="10"><rect x="1" y="1" width="10" height="8" fill="#3a8ade55" stroke="#4f9be6" stroke-width="1.4"/></svg>',t('الأحواض المائية','Drainage basins')):'')+
     (on('dam')?pt('<svg width="14" height="12" viewBox="0 0 20 17"><path d="M6 1.5h5l6 14H2.5z" fill="#ffd166" stroke="#1b2a33"/></svg>',t('سد','Dam')):'')+
     (on('fl')?pt('⚠',t('سيل تاريخي','Past flood'))+pt('💧',t('عاصفة مطرية شديدة','Extreme rainfall event')):''));
   S(dem,`<b>${t('الارتفاع عن سطح البحر (م) — FABDEM','Elevation (m) — FABDEM')}</b>${DEM_BAR()}`);
   S(radar,`<b>${t('الرادار الحي (RainViewer)','Live radar (RainViewer)')}</b><span style="display:inline-flex;align-items:center;gap:6px">${t('ضعيف','Light')} <i style="display:inline-block;width:110px;height:7px;border-radius:5px;background:linear-gradient(90deg,#88ddee,#0099cc,#005588,#ffee00,#ff4400,#c10000)"></i> ${t('شديد','Heavy')}</span>`);
   const F=$id('fsiLegend'); if(F&&F.childNodes.length&&!F.contains(fsiT)) F.prepend(fsiT); S(fsiT,t('قابلية السيول، AHP–GRA:','Flood susceptibility, AHP–GRA:'));
 }
 // share of a rectangle of the map that lies over the study area
 const rings=[]; D.boundary.features.forEach(ft=>{const g=ft.geometry;(g.type==='Polygon'?[g.coordinates]:g.coordinates).forEach(p=>{const q=Math.max(1,Math.floor(p[0].length/400));rings.push(p[0].filter((_,i)=>i%q===0));});});
 const inside=(x,y)=>rings.some(r=>{let c=false;for(let i=0,j=r.length-1;i<r.length;j=i++){const a=r[i],b=r[j];if((a[1]>y)!==(b[1]>y)&&x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0])c=!c;}return c;});
 const cover=(x,y,w,h)=>{let n=0;for(let i=0;i<8;i++)for(let j=0;j<8;j++){const q=map.containerPointToLatLng([x+w*(i+.5)/8,y+h*(j+.5)/8]);if(inside(q.lng,q.lat))n++;}return n/64;};
 function layout(){
   const M=mapEl.getBoundingClientRect(); if(!M.width||!M.height) return;
   const wide=M.width>=900, small=M.width<600, base=small?Math.min(214,M.width*.56):258;
   const pl=$id('player')?.getBoundingClientRect(), over=pl&&pl.height&&pl.top<M.bottom&&pl.bottom>M.top?M.bottom-pl.top+4:0, bottom=Math.max(over,26);
   // keep the legend header below the rain-start strip when the two share the same side, so it can always be clicked
   const A=$id('arrive')?.getBoundingClientRect(), capA=A&&A.height&&A.bottom>M.top&&A.top<M.bottom?A.bottom-M.top+6:10;
   const room=M.height-bottom-Math.max(10,capA), max=small?Math.min(room,M.height*.62):room;
   body.style.display=open?'':'none'; swap.style.display=small&&!open?'none':'';
   panel.classList.remove('lg-two'); panel.classList.toggle('lg-sm',small); panel.style.maxHeight='none'; panel.style.width=open?base+'px':'auto';
   let w=panel.offsetWidth, h=panel.offsetHeight; if(open&&wide&&h>max){panel.classList.add('lg-two'); panel.style.width=(w=Math.min(396,M.width*.4))+'px'; h=panel.offsetHeight;} h=Math.min(h,max); panel.style.maxHeight=max+'px';
   const T=$id('mapTools')?.getBoundingClientRect(), topY=M.bottom-bottom-h;
   const gapR=T&&T.width&&T.bottom>topY-6&&T.top<M.bottom&&T.right>M.left+M.width/2?M.right-T.left+8:10, gapL=T&&T.width&&T.bottom>topY-6&&T.right<M.left+M.width/2?T.right-M.left+8:10;
   if(!manual){const y=M.height-bottom-h,a=cover(gapL,y,w,h),b=cover(M.width-gapR-w,y,w,h);side=b<a-.12?'right':'left';}
   panel.dataset.side=side; panel.style.bottom=bottom+'px'; panel.style.left=side==='left'?gapL+'px':'auto'; panel.style.right=side==='right'?gapR+'px':'auto';
 }
 function refresh(){
   texts(); if(stRow)stRow.hidden=!on('st'); radar.hidden=!on('radar'); dem.hidden=mapEl.dataset.basemap!=='terrain'||on('elev'); const rr=$id('rLegRow'); if(rr)rr.hidden=(typeof rainMode!=='undefined'&&rainMode==='off')||!$id('rLegend')?.childNodes.length;
   let first=true; [...body.children].forEach(r=>{r.classList.remove('lg-first'); if(first&&!r.hidden&&getComputedStyle(r).display!=='none'){r.classList.add('lg-first');first=false;}}); layout();
 }
 let raf=0; const queue=()=>{if(!raf)raf=requestAnimationFrame(()=>{raf=0;mo.disconnect();try{refresh();}finally{watch();}});};
 const mo=new MutationObserver(queue);
 function watch(){mo.observe(body,{childList:true,subtree:true,attributes:true,attributeFilter:['style','hidden','class']});['chips','rainSeg','baseSeg'].forEach(i=>$id(i)&&mo.observe($id(i),{subtree:true,attributes:true,attributeFilter:['class']}));}
 // a popup that opens under the legend is moved beside it
 map.on('popupopen',e=>setTimeout(()=>{ const q=e.popup.getElement()?.getBoundingClientRect(),g=panel.getBoundingClientRect(); if(!q||!g.width||q.right<g.left||q.left>g.right||q.bottom<g.top||q.top>g.bottom) return; map.panBy([side==='left'?q.left-g.right-12:q.right-g.left+12,0]); },350));
 title.onclick=()=>{open=!open;queue();}; swap.onclick=()=>{side=side==='left'?'right':'left';manual=true;queue();};
 $id('chips')?.addEventListener('click',e=>{const c=e.target.closest('.chip');if(c&&c.classList.contains('on')&&mapEl.clientWidth>=600)open=true;queue();});
 $id('langBtn')?.addEventListener('click',()=>setTimeout(queue,60)); map.on('moveend zoomend resize',queue); window.addEventListener('resize',queue);
 if(typeof ResizeObserver==='function'){const ro=new ResizeObserver(queue);[mapEl,$id('player'),$id('mapTools')].forEach(x=>x&&ro.observe(x));}
 // Study area button: the whole area centred in the free part of the map (below the rain banner, above the timeline)
 let home=null, hq=0;
 function fitTo(B){
   const M=mapEl.getBoundingClientRect(); if(!M.width||!M.height) return; map.stop(); map.invalidateSize({animate:false,pan:false});
   const a=$id('arrive')?.getBoundingClientRect(), p=$id('player')?.getBoundingClientRect();
   const top=a&&a.height&&a.top<M.top+M.height/3&&a.bottom>M.top?a.bottom-M.top:0, bot=p&&p.height&&p.top<M.bottom&&p.bottom>M.top+M.height/2?M.bottom-p.top:0;
   map.setMinZoom(0); map.setMaxBounds(null); map.fitBounds(B,{maxZoom:12,paddingTopLeft:[12,top+12],paddingBottomRight:[12,bot+12],animate:false}); map.setMaxBounds(HOME.pad(1.2));
   home=null;
 }
 function fitStudy(){ fitTo(HOME); home={c:map.getCenter(),z:map.getZoom()}; }
 // Zoom to layer: the displayed layers are listed when there are several
 const zb=$id('mapZoomLayer'), menu=el('div','lz-menu'); menu.hidden=true; menu.setAttribute('role','menu'); stage.append(menu);
 function boundsOf(l){ const B=L.latLngBounds([]); (function add(x){ if(!x)return; if(x.getBounds){const b=x.getBounds();if(b.isValid())B.extend(b);} else if(x.getLatLng)B.extend(x.getLatLng()); else if(x.eachLayer)x.eachLayer(add); })(l); return B.isValid()?B:null; }
 const src={st:()=>stLayer,basin:()=>basinLayer,wadi:()=>wadiNet,fl:()=>flLayer,dam:()=>damLayer,idw:()=>idwMain,fsi:()=>fsiLayer,geo:()=>geoLayer,geo_ref:()=>sourceMapLayers.geo_ref,soil:()=>soilLayer,soil_ref:()=>sourceMapLayers.soil_ref,elev:()=>elevDem};
 function shown(){ return [...document.querySelectorAll('#chips .chip.on[data-l]')].map(c=>({name:c.querySelector('[data-i]')?.textContent||c.textContent.trim(),go(){let b=null;try{b=boundsOf(src[c.dataset.l]?.());}catch(e){} fitTo(b||HOME);}})); }
 function close(){menu.hidden=true;zb.setAttribute('aria-expanded','false');}
 if(zb){ zb.onclick=e=>{ e.stopPropagation(); if(!menu.hidden)return close(); const a=shown(); if(a.length===1)return a[0].go(); menu.replaceChildren();
     if(!a.length){const n=el('div','lz-none');n.textContent=t('لا توجد طبقة معروضة','No layer is displayed');menu.append(n);}
     a.forEach(x=>{const b=el('button');b.type='button';b.setAttribute('role','menuitem');b.textContent=x.name;b.onclick=()=>{close();x.go();};menu.append(b);});
     menu.hidden=false; zb.setAttribute('aria-expanded','true'); const S=stage.getBoundingClientRect(),R=zb.getBoundingClientRect(),T=$id('mapTools').getBoundingClientRect(); menu.style.right=(S.right-T.left+6)+'px'; menu.style.top=Math.max(6,Math.min(R.top-S.top,S.height-menu.offsetHeight-8))+'px'; menu.querySelector('button')?.focus(); };
   document.addEventListener('click',e=>{if(!menu.hidden&&!menu.contains(e.target))close();}); document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!menu.hidden){close();zb.focus();}}); }
 const atHome=()=>home&&map.getZoom()===home.z&&map.latLngToContainerPoint(home.c).distanceTo(map.getSize().divideBy(2))<3;
 const rehome=()=>{clearTimeout(hq);const h=atHome();hq=setTimeout(()=>{if(h)fitStudy();},150);};
 if($id('mapStudy')) $id('mapStudy').onclick=fitStudy;
 if(typeof ResizeObserver==='function'){const r2=new ResizeObserver(rehome);[mapEl,$id('arrive'),$id('player')].forEach(x=>x&&r2.observe(x));}
 const c0=map.getCenter(),z0=map.getZoom(); setTimeout(()=>{if(map.getZoom()===z0&&map.getCenter().distanceTo(c0)<30000)fitStudy();},400);
 window.rasdFitStudy=fitStudy; window.rasdLegend={refresh:queue,get side(){return side;}}; watch(); queue(); 
})();
