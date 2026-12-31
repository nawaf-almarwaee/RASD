/* Run: node tests/ui-regression.cjs [comparison index.html] */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const html = fs.readFileSync(path.join(__dirname,'../index.html'),'utf8');
const scripts = [...html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.trim());
for (const script of scripts) new vm.Script(script);
const app=scripts.find(x=>x.includes('const TEAM = ['));
const slice=(a,b)=>{const start=app.indexOf(a),end=app.indexOf(b,start);assert(start>=0&&end>start,a);return app.slice(start,end);};
if(process.argv[2]){
 const baseline=fs.readFileSync(process.argv[2],'utf8');
 const datasets=s=>[...s.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.includes('window.FD_BASINS='));
 assert(datasets(html).length>0);
 assert.deepEqual(datasets(html),datasets(baseline),'embedded scientific datasets unchanged');
 const raw=s=>s.slice(s.indexOf('const TEAM = ['),s.indexOf('const $ = id'));
 assert.equal(raw(html),raw(baseline),'team names and original links unchanged');
}
function button(on=false){return {attrs:{},classList:{contains:()=>on},setAttribute(k,v){this.attrs[k]=v;},removeAttribute(k){delete this.attrs[k]}};}
const baseButtons=[button(true),button(false)], navButtons=[button(true),button(false)];
const host={innerHTML:''};
const ctx=vm.createContext({console,document:{querySelectorAll:s=>s.startsWith('#nav')?navButtons:baseButtons},$:()=>host});
vm.runInContext("let LANG='ar'; const t=(ar,en)=>LANG==='en'?en:ar;"+slice('const TEAM = [','const $ = id')+slice('function drawTeamPage(){','\nfunction rerenderAll()')+slice('function syncControlStates(){','\nconst controlStateObserver='),ctx);
for(const lang of ['ar','en']){
 vm.runInContext("LANG='"+lang+"';drawTeamPage();syncControlStates();",ctx);
 assert.equal((host.innerHTML.match(/<article class="tcard/g)||[]).length,4);
 assert.equal((host.innerHTML.match(/<article class="tcard sup"/g)||[]).length,1);
 assert.equal((host.innerHTML.match(/class="tn-alt"/g)||[]).length,4);
 assert.equal((host.innerHTML.match(/class="cite-name"/g)||[]).length,4);
 assert(host.innerHTML.includes('نواف يحيى المروعي')&&host.innerHTML.includes('Nawaf Yahya Almarwaee'));
 assert.equal((host.innerHTML.match(/href="https:\/\/www.linkedin.com/g)||[]).length,1);
 assert(!host.innerHTML.includes('LinkedIn to be added'));
 assert.equal(baseButtons[0].attrs['aria-pressed'],'true');assert.equal(baseButtons[1].attrs['aria-pressed'],'false');
 assert.equal(navButtons[0].attrs['aria-current'],'page');assert(!navButtons[1].attrs['aria-current']);
}
const layers=[];
const fakeL={ImageOverlay:{extend:()=>class{constructor(url,bounds){this.url=url;this.bounds=bounds;}}},tileLayer:(url,options)=>({url,options}),featureGroup:items=>({items,addTo(m){m.active=this;return this;}}),control:{layers:(entries)=>({entries,addTo(){return this;},removeLayer(v){for(const k in this.entries)if(this.entries[k]===v)delete this.entries[k];},addBaseLayer(v,k){this.entries[k]=v;}})}};
const mapCtx=vm.createContext({L:fakeL,m:{}});
vm.runInContext("let LANG='ar';const t=(ar,en)=>LANG==='en'?en:ar;"+slice('const ESRI=','const map = L.map'),mapCtx);
vm.runInContext('baseSwitch(m);',mapCtx);
const initial=vm.runInContext('m.active',mapCtx);
assert.equal(initial.items[0].options.className,'rasd-imagery');
assert.deepEqual(Object.keys(vm.runInContext('secondaryBases[0].control.entries',mapCtx)),['قمر صناعي','تضاريس','هجين']);
vm.runInContext("LANG='en';updateBaseLabels()",mapCtx);
assert.deepEqual(Object.keys(vm.runInContext('secondaryBases[0].control.entries',mapCtx)),['Satellite','Terrain','Hybrid']);
assert.equal(vm.runInContext('m.active',mapCtx),initial,'language switch retains selected layer');
assert.equal(vm.runInContext('secondaryBases[0].B.terrain.items[0].options.className',mapCtx),'rasd-terrain');
assert.equal(vm.runInContext('secondaryBases[0].B.terrain.items[1].url',mapCtx),'data/web/dem_relief.webp');
assert.equal(vm.runInContext('secondaryBases[0].B.hybrid.items.length',mapCtx),3);
console.log('PASS: inline JS syntax, team rendering in AR/EN, accessible states, 3 basemap groups, localized labels and preserved active basemap.');

