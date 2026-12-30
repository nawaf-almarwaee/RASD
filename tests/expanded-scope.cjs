const fs=require('node:fs'),assert=require('node:assert/strict'),vm=require('node:vm'),path=require('node:path');
const root=path.join(__dirname,'..');
const read=(p,local)=>fs.readFileSync(fs.existsSync(path.join(root,p))?path.join(root,p):path.join(__dirname,'../intake',local),'utf8');
const audit=JSON.parse(read('data/gis-validation/expanded_scope_20261230.json','audit.json'));
const geo=JSON.parse(read('data/web/expanded_scope_20261230.geojson','basin_extent_preview.geojson'));
const png=read('data/web/stream_order_250m.b64','stream_order_250m.b64').trim();
assert(Math.abs(audit.basins.union_area_km2_utm37n-202600)<10);
assert.equal(audit.basins.features,36207);assert.equal(audit.basins.invalid_after_projection,43);assert(audit.previous_boundary.new_only_km2>51000);assert.equal(audit.landcover_union_preview_250m.coverage_pct,87.3744);
assert.equal(geo.features[0].geometry.type,'MultiPolygon');assert.equal(Buffer.from(png,'base64').subarray(0,8).toString('hex'),'89504e470d0a1a0a');assert(Object.keys(audit.stream_order.counts).filter(k=>+k>=1&&+k<=8).length===8);
const els=[],ids={};
const make=(tag,cls='',id='')=>{
 const e={tag,style:{setProperty(k,v){this[k]=v}},children:[],dataset:{},attrs:{},handlers:{},hidden:false,className:cls,id,
   append(...xs){xs.forEach(x=>{x.remove();this.children.push(x);x.parentElement=this;})},
   appendChild(x){this.append(x);return x},prepend(x){x.remove();this.children.unshift(x);x.parentElement=this},
   remove(){if(this.parentElement){const a=this.parentElement.children;a.splice(a.indexOf(this),1);this.parentElement=null;}},
   after(x){const p=this.parentElement;x.remove();p.children.splice(p.children.indexOf(this)+1,0,x);x.parentElement=p},
   insertBefore(x,ref){x.remove();this.children.splice(this.children.indexOf(ref),0,x);x.parentElement=this},
   get nextElementSibling(){return this.parentElement?.children[this.parentElement.children.indexOf(this)+1]},
   classList:{contains(c){return e.className.split(' ').includes(c)},toggle(c,on){const a=new Set(e.className.split(' '));on?a.add(c):a.delete(c);e.className=[...a].join(' ')}},
   querySelector(sel){return this.children.find(x=>x.classList.contains(sel.slice(1)))||this.children.map(x=>x.querySelector(sel)).find(Boolean)},
   closest(sel){if(sel.startsWith('.')&&this.classList.contains(sel.slice(1)))return this;if(sel==='[data-l]'&&this.dataset.l)return this;return this.parentElement?.closest(sel)},
   addEventListener(n,f){(this.handlers[n]??=[]).push(f)},setAttribute(k,v){this.attrs[k]=v},getAttribute(k){return this.attrs[k]},getBoundingClientRect(){return this.rect||{width:100,height:44,top:0,bottom:44}}};
 els.push(e);if(id)ids[id]=e;return e;
};
const head=make('head'),mc=make('div','mapcard'),stage=make('div','','stage'),mapEl=make('div','','map'),corner=make('div','leaflet-bottom leaflet-left'),wadi=make('div','leaflet-control'),wadiChild=make('div','wadictl'),scale=make('div','leaflet-control-scale'),bar=make('div','legbar'),player=make('div','','player');
mc.append(stage,bar);stage.append(mapEl,player);mapEl.append(corner);corner.append(wadi,scale);wadi.append(wadiChild);mapEl.rect={width:760,height:500,top:0,bottom:500};player.rect={height:30,top:465,bottom:495};wadi.rect={height:70};scale.rect={height:15};
const rowIds=['rLegRow','idwLegRow','fsiLegend','geoLegend','soilLegend','geoRefLegend','soilRefLegend','elevLegend'];rowIds.forEach(id=>bar.append(make('div','legrow',id)));
['mapStudy','p-ov','langBtn','chips','baseSeg'].forEach(id=>make('div',id==='p-ov'?'on':'',id));
const map={layers:new Set(),fitCount:0,zoom:7,events:{},getContainer:()=>mapEl,getZoom(){return this.zoom},on(n,f){n.split(' ').forEach(k=>this.events[k]=f)},setMinZoom(){},setMaxBounds(){},fitBounds(){this.fitCount++},hasLayer(v){return this.layers.has(v)},removeLayer(v){this.layers.delete(v)}};
const layer=()=>({addTo(m){m.layers.add(this);return this},bringToFront(){},getBounds(){return {isValid:()=>true,pad(){return this}}},setStyle(v){this.style=v}});
const old=layer(),mask=layer();old.addTo(map);mask.addTo(map);
let rafs=[],obs=[];const flush=()=>{while(rafs.length){const a=rafs;rafs=[];a.forEach(f=>f());}};
const ctx={map,bnd:old,window:{outMask:mask,addEventListener(){}},console,t:(a,b)=>a,requestAnimationFrame:f=>(rafs.push(f),rafs.length),MutationObserver:class{constructor(f){obs.push(f)}observe(){}},ResizeObserver:class{observe(){}},document:{head,readyState:'complete',createElement:tag=>make(tag),getElementById:id=>ids[id]},fetch:async p=>({ok:true,json:async()=>p.includes('.geojson')?geo:audit,text:async()=>png}),L:{geoJSON:layer,imageOverlay:layer,control:()=>({addTo(){corner.prepend(this.onAdd());return this}}),DomUtil:{create:make},DomEvent:{disableClickPropagation(){},disableScrollPropagation(){}}}};
vm.runInNewContext(fs.readFileSync(process.argv[2]||path.join(root,'expanded-scope.js'),'utf8'),ctx);
(async()=>{await new Promise(r=>setImmediate(r));flush();assert.equal(map.fitCount,1);assert(!map.hasLayer(mask));assert(!map.hasLayer(old));assert.equal(old.style,undefined);assert.equal(map.layers.size,1);ids.mapStudy.onclick();assert.equal(map.fitCount,2);assert(ctx.window.rasdDisplayBounds);
const panel=els.find(x=>x.classList.contains('rasd-map-legend')),body=panel.children[1],toggle=panel.children[0];assert.equal(wadi.nextElementSibling,panel);assert.equal(panel.nextElementSibling,scale);assert.equal(bar.parentElement,null);rowIds.forEach(id=>assert.equal(ids[id].parentElement,body));
assert.equal(mapEl.style['--rasd-left-bottom'],'40px');assert.equal(panel.style['--rasd-key-width'],'230px');
map.zoom=11;map.events.zoomend();flush();assert(panel.classList.contains('rasd-key-zoomed'));assert.equal(panel.style['--rasd-key-width'],'185px');toggle.onclick();assert(body.hidden);toggle.onclick();assert(!body.hidden);
const chip=make('button','on');chip.dataset.l='geo';toggle.onclick();assert(body.hidden);ids.chips.handlers.click[0]({target:chip});flush();assert(!body.hidden);
const terrain=els.find(x=>x.textContent?.includes('OpenTopoMap'));assert(terrain.hidden);mapEl.dataset.basemap='terrain';ids.baseSeg.handlers.click[0]();flush();assert(!terrain.hidden);mapEl.dataset.basemap='sat';ids.baseSeg.handlers.click[0]();flush();assert(terrain.hidden);
const check=els.find(x=>x.tag==='input');check.checked=true;await check.onchange();assert.equal(map.layers.size,2);check.checked=false;await check.onchange();assert.equal(map.layers.size,1);
wadi.remove();const w2=make('div','leaflet-control');w2.append(make('div','wadictl'));corner.append(w2);obs.forEach(f=>f());flush();assert.equal(w2.nextElementSibling,panel);
mapEl.rect={width:360,height:320,top:0,bottom:320};player.rect={height:30,top:285,bottom:315};map.events.resize();flush();assert.equal(panel.style['--rasd-key-width'],'154.8px');assert(parseFloat(panel.style['--rasd-key-body-height'])<=320*.23);
console.log('PASS: source integrity, historical boundary hidden, map fit, live legend nodes, left stack, adaptive zoom/size, collapse, rank toggle, wadi re-add. DOM fixture, not live visual verification.');
})().catch(e=>{console.error(e);process.exitCode=1});
