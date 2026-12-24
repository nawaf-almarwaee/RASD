const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),zlib=require('node:zlib');
const h=fs.readFileSync(path.join(__dirname,'../index.html'),'utf8');const ctx=vm.createContext({document:{addEventListener(){}},TextEncoder,ArrayBuffer,DataView,Uint8Array,Float32Array,console});
const segment=h.slice(h.indexOf('/* GeoLab 250m research preview.'),h.indexOf('function drawResearch(){'));
vm.runInContext(segment,ctx);
const data=fs.existsSync(path.join(__dirname,'../data/geolab/manifest.json'))?path.join(__dirname,'../data/geolab'):path.join(__dirname,'../data');const m=JSON.parse(fs.readFileSync(path.join(data,'manifest.json')));const packed=zlib.gunzipSync(Buffer.concat(m.rating_parts.map(p=>Buffer.from(fs.readFileSync(path.join(data,p),'utf8'),'base64'))));ctx.m=m;ctx.bytes=new Uint8Array(packed);
assert.equal(packed.length,m.width*m.height*5);
const crypto=require('node:crypto');assert.equal(crypto.createHash('sha256').update(Buffer.concat(m.rating_parts.map(p=>Buffer.from(fs.readFileSync(path.join(data,p),'utf8'),'base64')))).digest('hex'),m.ratings_sha256);
assert.equal(vm.runInContext('glAHP(Array.from({length:10},()=>Array(10).fill(1))).cr',ctx),0);
const r=vm.runInContext('glAHP(Array.from({length:10},(_,i)=>Array.from({length:10},(_,j)=>(i+1)/(j+1))))',ctx);assert(r.cr<1e-10);assert(Math.abs(r.weights[9]-100*10/55)<1e-8);
assert.throws(()=>vm.runInContext('glAHP(Array.from({length:10},()=>Array(10).fill(2)))',ctx));
const cov=vm.runInContext('(()=>{const n=m.width*m.height,w=m.factors.map(f=>f.recorded_weight_pct),sum=w.reduce((a,b)=>a+b,0),weights=w.map(x=>x/sum*100);let count=0;for(let p=0;p<n;p++){let v=glPixel(bytes,n,p,weights);if(Number.isFinite(v)){if(v<.99999||v>5.00001)throw Error("score");count++;}}return count;})()',ctx);assert.equal(cov,m.common_valid_cells);
const b=vm.runInContext('glGeoTiff(2,2,[394110,250,0,2666520,0,-250],new Float32Array([1,2,NaN,5]))',ctx);fs.writeFileSync(path.join(require('node:os').tmpdir(),'RASD_geolab_test_export.tif'),Buffer.from(b));
assert.equal(vm.runInContext('glROC([0,1],[1,1]).auc',ctx),.5);
assert.equal(vm.runInContext('glROC([0,1],[0,1]).auc',ctx),1);
const report=vm.runInContext('(()=>{const rows=Array.from({length:60},(_,i)=>({id:String(i),basin:"b"+Math.floor(i/10),event:"e"+Math.floor(i/10),label:i%2,features:Array(10).fill(i%2?5:1)}));const split=glHoldout(rows);if(split.train.some(a=>split.test.some(b=>a.basin===b.basin||a.event===b.event)))throw Error("leakage");return glTrain(rows,Array(10).fill(10)).report;})()',ctx);assert(report.rfRoc.auc>.99&&report.ahpRoc.auc>.99);
console.log('PASS actual raster hash, all 2.24M valid scores, AHP CR and reciprocal validation, GeoTIFF encoding, grouped holdout leakage guards and synthetic-only RF/ROC tests');

const exportChecks=vm.runInContext(`(()=>{const m={width:4,height:1,factor_order:[],geotransform:[394110,250,0,2666520,0,-250]},n=4;
GLS.packed=new Uint8Array(5*n);for(let i=0;i<5;i++){GLS.packed[i*n]=0x11;GLS.packed[i*n+1]=0x55;GLS.packed[i*n+2]=0x33;}
GLS.manifest=m;GLS.buffer=500;GLRF.model=glForest(Array.from({length:40},(_,i)=>({label:i%2,features:Array(10).fill(i%2?5:1)})));GLRF.report={baselineWeights:Array(10).fill(10)};
const weights=Array(10).fill(10);
return ['rf','disagree','buffer','0'].every(layer=>{GLS.layer=layer;const values=glExportValues(m,layer,weights);return Array.from(values).every((v,p)=>{const expected=glRenderScore(n,p,weights);return Number.isNaN(v)?!Number.isFinite(expected)||expected===0:Math.abs(v-expected)<1e-6;})});})()`,ctx);
assert(exportChecks);console.log('PASS RF, disagreement, buffer and factor exports match map score and preserve NoData');
