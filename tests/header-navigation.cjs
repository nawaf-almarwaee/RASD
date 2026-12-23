const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const html=fs.readFileSync(path.join(__dirname,'../index.html'),'utf8');
const app=[...html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/g)].map(x=>x[1]).find(x=>x.includes('const TEAM = ['));
const part=(a,b)=>app.slice(app.indexOf(a),app.indexOf(b,app.indexOf(a)));
assert.equal((html.match(/id="pageClose"/g)||[]).length,1);
const header=html.slice(html.indexOf('<header>'),html.indexOf('</header>'));assert(header.indexOf('id="pageClose"')>header.indexOf('id="printBtn"'));assert(!header.includes('id="pageBack"'));
assert(html.includes('#welcome .introLinks,#welcome .introActions,#welcome #introReset,#welcome .leaflet-control-container{display:none!important}'));
const elements={};const el=id=>elements[id]??={hidden:true,innerHTML:'',innerText:'',attrs:{},classList:{toggle(){},remove(){}},focus(){},setAttribute(k,v){this.attrs[k]=v;}};
const context=vm.createContext({$:el,document:{body:el('body'),querySelectorAll:()=>[],querySelector:()=>el('navov')},window:{scrollTo(){}},setTimeout(){},leaveHome(){},setDrawer(){},isCompactUI:()=>false,fitOv(){},map:{invalidateSize(){}},drawChart(){},drawRain(){},renderFloodArchive(){},drawMethod(){},drawTeamPage(){},drawGIS(){},drawResearch(){},showAtlas(){},showLab(){},syncControlStates(){},navMoreLbl(){}});
vm.runInContext("let curPage='ov';const pageTrail=[];let returningPage=false;"+part('function showPage(p){','/* ---------- gauge ---------- */'),context);
vm.runInContext("showPage('floods');showPage('method');showPage('research');$('pageBack').onclick();",context);assert.equal(vm.runInContext('curPage',context),'method');assert.equal(el('pageClose').hidden,false);
vm.runInContext("$('pageClose').onclick();",context);assert.equal(vm.runInContext('curPage',context),'ov');assert.equal(vm.runInContext('pageTrail.length',context),0);assert.equal(el('pageClose').hidden,true);
let timer,opened=0,hash=0,shown=0;
const splash=vm.createContext({URLSearchParams,location:{hash:''},window:{matchMedia:()=>({matches:false})},welcome:{hidden:false},setTimeout:(f,ms)=>{assert.equal(ms,3000);timer=f},openHome:()=>opened++,leaveHome(){},showPage:()=>shown++,applyHash:()=>hash++});
vm.runInContext(part('function startIntroSplash(){',"\nshowPage('ov'); startIntroSplash()"),splash);vm.runInContext('startIntroSplash()',splash);assert.equal(opened,1);timer();assert.equal(shown,1);splash.location.hash='#p=floods';vm.runInContext('startIntroSplash()',splash);assert.equal(hash,1);assert.equal(opened,1);
const credits=vm.createContext({$:el,fitOv(){},drawSources(){},tt:()=>'',AFF:[],VERSION:'',BUILD_DATE:''});
vm.runInContext(part('const TEAM = [','const $ = id')+"let LANG='ar';const t=(a,b)=>LANG==='ar'?a:b;"+part('function drawCredit(){','function drawTeamPage(){'),credits);
for(const lang of ['ar','en']){vm.runInContext("LANG='"+lang+"';drawCredit()",credits);const v=el('projBox').innerHTML;assert.equal((v.match(/class="p3 pteam"/g)||[]).length,1);assert.equal((v.match(/class="psup"/g)||[]).length,1);assert.equal((v.match(/class="pstu"/g)||[]).length,3);assert(v.includes('researchgate.net'));}
console.log('PASS previous/close navigation, splash 3000ms & deep link, bilingual credits and same-line markup');
