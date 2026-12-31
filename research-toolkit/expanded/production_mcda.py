"""Disk-bounded, global 12-factor MCDA; approval and explicit data required.
No synthetic data are used by CLI. Nodata never turned into low susceptibility.
GDAL CLI for GeoTIFF input/output; numerical functions tested independently.
"""
import argparse,json,math,hashlib
from pathlib import Path
import numpy as np
import mcda12 as m

METHODS={"AHP","FAHP","CRITIC","ENTROPY","HYBRID"}
AGG={"WLC","WASPAS","TOPSIS","VIKOR","EDAS","GRA","PROMETHEE"}
def validate_recipe(r, require_class_breaks=True):
    if r.get("status")!="APPROVED" or not str(r.get("approval_reference") or "").strip():
        raise ValueError("Explicit documented expert approval required")
    if tuple(r.get("factors",[]))!=m.FACTORS:raise ValueError("factor order")
    rr=r.get("model_recipes",[])
    if len(rr)!=11 or len({str(v.get("id")) for v in rr})!=11 or any(not str(v.get("id","")).isalnum() for v in rr):raise ValueError("eleven unique alphanumeric model IDs required")
    pairs={(v.get("weights"),v.get("aggregation")) for v in rr}
    if len(pairs)!=11 or {v[0] for v in pairs}!=METHODS or {v[1] for v in pairs}!=AGG or ("AHP","GRA") not in pairs:raise ValueError("require eleven unique pairs covering five weights, seven aggregations and AHP-GRA")
    rules=r.get("ratings_by_factor",{})
    if set(rules)!=set(m.FACTORS):raise ValueError("complete rating rules required")
    for k,v in rules.items():
        if not isinstance(v,dict):raise ValueError("missing rating rule "+k)
        if v.get("kind")=="breaks":
            a=np.asarray(v.get("thresholds"),float)
            if a.shape!=(4,) or not np.isfinite(a).all() or not np.all(np.diff(a)>0) or v.get("direction") not in (1,-1):raise ValueError("invalid rating breaks "+k)
        elif v.get("kind")=="lookup":
            if not v.get("mapping") or any(i not in range(1,6) for i in v["mapping"].values()):raise ValueError("invalid lookup "+k)
        else:raise ValueError("unknown rating rule "+k)
    for k in ["major_wadi_definition","hand_channel_threshold","density_window","spatial_block_definition"]:
        if r.get(k) is None:raise ValueError("missing "+k)
    for v in rr:
        if require_class_breaks or v.get("class_breaks") is not None:
            b=np.asarray(v.get("class_breaks"),float)
            if b.shape!=(4,) or not np.isfinite(b).all() or not np.all(np.diff(b)>0):raise ValueError("four explicit classification breaks required per model")
        p=v.get("parameters")
        if not isinstance(p,dict):raise ValueError("explicit parameter object required")
        a=v["aggregation"]
        if a in ("WASPAS","VIKOR","GRA"):
            key={"WASPAS":"waspas_lambda","VIKOR":"vikor_v","GRA":"gra_zeta"}[a]
            z=p.get(key)
            if not isinstance(z,(int,float)) or not (0<=z<=1) or (a=="GRA" and z==0):raise ValueError("invalid "+key)
        if a=="PROMETHEE":
            q,p_=p.get("promethee_q"),p.get("promethee_p")
            if not isinstance(q,(int,float)) or not isinstance(p_,(int,float)) or not 0<=q<p_:raise ValueError("PROMETHEE thresholds required")
    m.ahp(r.get("ahp_matrix"));m.fuzzy_ahp(r.get("fuzzy_matrix"))
    a=r.get("hybrid_alpha")
    if not isinstance(a,(float,int)) or not 0<=a<=1:raise ValueError("hybrid alpha")
def rate(values,valid,rule):
    out=np.zeros(values.shape,np.uint8)
    if rule["kind"]=="breaks":
        a=1+np.searchsorted(rule["thresholds"],values[valid],side="right")
        out[valid]=a if rule["direction"]==1 else 6-a
    else:
        for k,v in rule["mapping"].items():out[valid&(values==float(k))]=v
    return out
class Stats:
    def __init__(self):self.n=0;self.hist=np.zeros((12,5),np.int64);self.cross=np.zeros((12,12),float)
    def update(self,x):
        x=np.asarray(x,dtype=float)
        if not len(x):return
        if x.ndim!=2 or x.shape[1]!=12 or not np.isin(x,[1,2,3,4,5]).all():raise ValueError("invalid ratings")
        self.n+=len(x);self.cross+=x.T@x
        for j in range(12):self.hist[j]+=np.bincount(x[:,j].astype(int)-1,minlength=5)
    def fit(self,r):
        if self.n<2:raise ValueError("not enough common cells")
        lev=np.arange(1,6);h=self.hist;n=self.n
        self.sum=h@lev;self.mean=self.sum/n;self.norm=np.sqrt(h@(lev**2))
        self.lo=np.argmax(h>0,axis=1)+1;self.hi=5-np.argmax((h>0)[:,::-1],axis=1);self.span=self.hi-self.lo
        cov=self.cross/n-np.outer(self.mean,self.mean);std=np.sqrt(np.maximum(np.diag(cov),0));active=self.span>0
        if active.sum()<2:raise ValueError("CRITIC requires variable factors")
        corr=cov[np.ix_(active,active)]/np.outer(std[active],std[active])
        c=np.zeros(12);c[active]=std[active]/self.span[active]*np.maximum(0,(1-np.clip(corr,-1,1)).sum(axis=1))
        p=lev[None,:]/self.sum[:,None];e=-(h*p*np.log(p)).sum(axis=1)/np.log(n)
        d=np.maximum(0,1-e);d[~active]=0
        a,cr=m.ahp(r["ahp_matrix"]);f,fcr=m.fuzzy_ahp(r["fuzzy_matrix"]);c=m.positive_weights(c)
        # VIF from whole-grid correlation, not from arbitrary tiles.
        vif=[None]*12
        if np.linalg.matrix_rank(corr)==len(corr):
            for j,v in zip(np.flatnonzero(active),np.diag(np.linalg.inv(corr))):vif[j]=float(v)
        else:
            for j in np.flatnonzero(active):vif[j]="singular"
        self.vif=vif;self.cr=cr;self.fuzzy_cr=fcr
        self.weights={"AHP":a,"FAHP":f,"CRITIC":c,"ENTROPY":m.positive_weights(d),"HYBRID":m.hybrid(a,c,r["hybrid_alpha"])}
        return self
class Model:
    def __init__(self,st,v):
        self.s=st;self.v=v;self.w=st.weights[v["weights"]];self.method=v["aggregation"];self.p=v["parameters"]
        self.ext=np.array([np.inf,-np.inf,np.inf,-np.inf])
        if self.method=="PROMETHEE":
            l=np.arange(1,6);d=l[:,None]-l[None,:];q=self.p["promethee_q"];p=self.p["promethee_p"];z=np.clip((d-q)/(p-q),0,1)
            self.flows=(st.hist@(z-z.T).T)/(st.n-1)
    def components(self,x):
        s,w=self.s,self.w
        if self.method=="VIKOR":
            d=np.divide(s.hi-x,s.span,out=np.zeros_like(x),where=s.span>0)*w
            return d.sum(axis=1),d.max(axis=1)
        d=(x-s.mean)/s.mean
        return np.maximum(d,0)@w,np.maximum(-d,0)@w
    def fit_extrema(self,x):
        if self.method not in ("EDAS","VIKOR") or not len(x):return
        a,b=self.components(x)
        self.ext=np.array([min(self.ext[0],a.min()),max(self.ext[1],a.max()),min(self.ext[2],b.min()),max(self.ext[3],b.max())])
    def score(self,x):
        x=np.asarray(x,float);s,w,p=self.s,self.w,self.p;u=(x-1)/4;a=self.method
        if a=="WLC":return u@w
        if a=="WASPAS":
            z=x/5;lam=p["waspas_lambda"];return lam*(z@w)+(1-lam)*np.exp(np.log(z)@w)
        if a=="TOPSIS":
            z=x/s.norm*w;best=np.linalg.norm(z-s.hi/s.norm*w,axis=1);worst=np.linalg.norm(z-s.lo/s.norm*w,axis=1)
            return np.divide(worst,best+worst,out=np.full(len(x),.5),where=best+worst>0)
        if a=="GRA":
            d=1-u;mn=(5-s.hi.max())/4;mx=(5-s.lo.min())/4;t=p["gra_zeta"]
            return ((mn+t*mx)/(d+t*mx) if mx>0 else np.ones_like(d))@w
        if a=="PROMETHEE":return (sum(w[j]*self.flows[j,x[:,j].astype(int)-1] for j in range(12))+1)/2
        c,d=self.components(x);c0,c1,d0,d1=self.ext
        if not np.isfinite(self.ext).all():raise ValueError("global extrema not fitted")
        if a=="EDAS":return .5*((c/c1 if c1>0 else np.full(len(x),.5))+(1-d/d1 if d1>0 else np.full(len(x),.5)))
        v=p["vikor_v"];return 1-(v*((c-c0)/(c1-c0) if c1>c0 else np.full(len(x),.5))+(1-v)*((d-d0)/(d1-d0) if d1>d0 else np.full(len(x),.5)))
def stability_variants(weight):
    # Explicit convention: one weight multiplied by 0.8 or 1.2 then renormalized;
    # factor removal sets it to zero and renormalizes, keeping common pixel support.
    cases=[]
    for j,k in enumerate(m.FACTORS):
        for mult,tag in ((.8,"minus20"),(1.2,"plus20"),(0,"remove")):
            v=weight.copy();v[j]*=mult
            if v.sum()>0:cases.append((k+"_"+tag,m.positive_weights(v)))
    return cases

def run(mask_file,manifest_file,recipe_file,out_dir,score_only=False):
    from osgeo import gdal,osr
    gdal.UseExceptions()
    recipe=json.loads(Path(recipe_file).read_text());validate_recipe(recipe,require_class_breaks=not score_only)
    manifest=json.loads(Path(manifest_file).read_text());mask=gdal.Open(str(mask_file));w,h=mask.RasterXSize,mask.RasterYSize;gt=mask.GetGeoTransform();srs=mask.GetSpatialRef()
    if srs.GetAuthorityCode(None)!="32637" or gt[1]!=30 or gt[5]!=-30 or gt[2] or gt[4]:raise ValueError("require north-up EPSG:32637 30 m mask")
    bands=[];coverage={k:0 for k in m.FACTORS};unknown={k:0 for k in m.FACTORS};datasets=[]
    for k in m.FACTORS:
        a=manifest[k]
        # A resampled 90 m pilot is explicitly rejected until a documented final-method source is supplied.
        if a.get("status")!="REVIEWED_FINAL_METHOD" or not a.get("method_reference") or not a.get("native_resolution_m") or a.get("pilot",True):raise ValueError("unreviewed factor "+k)
        f=Path(manifest_file).parent / a["path"];ds=gdal.Open(str(f))
        if (ds.RasterXSize,ds.RasterYSize)!=(w,h) or ds.GetGeoTransform()!=gt or not ds.GetSpatialRef().IsSame(srs):raise ValueError("grid mismatch "+k)
        datasets.append(ds);bands.append(ds.GetRasterBand(1))
    def chunks():
        for y in range(0,h,64):
            hh=min(64,h-y);inside=mask.ReadAsArray(0,y,w,hh)==1;layers=[];valids=[]
            for k,b in zip(m.FACTORS,bands):
                x=b.ReadAsArray(0,y,w,hh);nd=b.GetNoDataValue();valid=inside&np.isfinite(x)&(b.GetMaskBand().ReadAsArray(0,y,w,hh)>0)
                if nd is not None and np.isfinite(nd):valid&=x!=nd
                z=rate(x,valid,recipe["ratings_by_factor"][k]);layers.append(z);valids.append(valid)
            arr=np.stack(layers,axis=-1);ok=inside&(arr>0).all(axis=-1)
            yield y,inside,arr,ok,valids
    st=Stats();total=0
    for y,inside,arr,ok,valids in chunks():
        total+=int(inside.sum());st.update(arr[ok])
        for j,k in enumerate(m.FACTORS):coverage[k]+=int((arr[:,:,j]>0).sum());unknown[k]+=int((valids[j]&(arr[:,:,j]==0)).sum())
    st.fit(recipe)
    if any(not isinstance(z,(int,float)) or z>=5 for z in st.vif):raise ValueError("full rated-factor VIF not passed: "+str(st.vif))
    models=[Model(st,x) for x in recipe["model_recipes"]]
    for _,_,arr,ok,_ in chunks():
        x=arr[ok].astype(float)
        for v in models:v.fit_extrema(x)
    out=Path(out_dir);out.mkdir(parents=True,exist_ok=False)
    def raster(name,typ,nodata):
        ds=gdal.GetDriverByName("GTiff").Create(str(out/(name+".tif")),w,h,1,typ,options=["TILED=YES","COMPRESS=DEFLATE","BIGTIFF=IF_SAFER"])
        ds.SetGeoTransform(gt);ds.SetSpatialRef(srs);ds.GetRasterBand(1).SetNoDataValue(nodata);return ds
    if score_only:
        scores=[raster("score_"+str(v.v["id"]),gdal.GDT_Float32,-9999) for v in models]
        for y,inside,arr,ok,_ in chunks():
            x=arr[ok].astype(float)
            for model,d in zip(models,scores):
                a=np.full(inside.shape,-9999,np.float32);a[ok]=model.score(x);d.GetRasterBand(1).WriteArray(a,0,y)
        for d in scores:d.FlushCache()
        report={"status":"unclassified candidate scores only; class breaks and independent validation pending","study_cells":total,"complete_cells":st.n,"rated_coverage":coverage,"unknown_codes":unknown,"vif":st.vif,"AHP_CR":st.cr,"FAHP_modal_CR":st.fuzzy_cr,"weights":{k:v.tolist() for k,v in st.weights.items()},"recipe_sha256":hashlib.sha256(Path(recipe_file).read_bytes()).hexdigest(),"manifest_sha256":hashlib.sha256(Path(manifest_file).read_bytes()).hexdigest(),"models":[{"recipe":v.v} for v in models]}
        (out/"audit.json").write_text(json.dumps(report,indent=2,allow_nan=False))
        return report
    files=[(raster("score_"+str(v.v["id"]),gdal.GDT_Float32,-9999),raster("class_"+str(v.v["id"]),gdal.GDT_Byte,0)) for v in models]
    vote=raster("agreement_mode",gdal.GDT_Byte,255);agree=raster("agreement_fraction",gdal.GDT_Float32,-9999)
    counts=np.zeros((11,5),np.int64)
    retained=next(v for v in models if v.v["weights"]=="AHP" and v.method=="GRA")
    variants=stability_variants(retained.w);stab={name:{"absolute_sum":0.,"max_absolute":0.,"changed_classes":0} for name,_ in variants}
    for y,inside,arr,ok,_ in chunks():
        x=arr[ok].astype(float);c=[]
        for i,(v,(f,cl)) in enumerate(zip(models,files)):
            scores=v.score(x);classes=1+np.searchsorted(v.v["class_breaks"],scores,side="right")
            a=np.full(inside.shape,-9999,np.float32);a[ok]=scores;f.GetRasterBand(1).WriteArray(a,0,y)
            b=np.zeros(inside.shape,np.uint8);b[ok]=classes;cl.GetRasterBand(1).WriteArray(b,0,y);c.append(classes);counts[i]+=np.bincount(classes,minlength=6)[1:]
        if len(x):
            baseline=retained.score(x);base_cls=np.searchsorted(retained.v["class_breaks"],baseline,side="right");orig=retained.w
            for name,alternative in variants:
                retained.w=alternative
                a=retained.score(x);delta=np.abs(a-baseline);q=stab[name]
                q["absolute_sum"]+=float(delta.sum());q["max_absolute"]=max(q["max_absolute"],float(delta.max()))
                q["changed_classes"]+=int(np.count_nonzero(np.searchsorted(retained.v["class_breaks"],a,side="right")!=base_cls))
            retained.w=orig
        mode,frac=m.agreement(np.stack(c,axis=1));a=np.full(inside.shape,255,np.uint8);a[ok]=mode;vote.GetRasterBand(1).WriteArray(a,0,y)
        b=np.full(inside.shape,-9999,np.float32);b[ok]=frac;agree.GetRasterBand(1).WriteArray(b,0,y)
    for pair in files:
        for d in pair:d.FlushCache()
    vote.FlushCache();agree.FlushCache()
    report={"status":"candidate maps, not independently validated","study_cells":total,"complete_cells":st.n,"rated_coverage":coverage,"unknown_codes":unknown,"vif":st.vif,"AHP_CR":st.cr,"FAHP_modal_CR":st.fuzzy_cr,"weights":{k:v.tolist() for k,v in st.weights.items()},"models":[{"recipe":v.v,"class_counts":counts[i].tolist()} for i,v in enumerate(models)],"recipe_sha256":hashlib.sha256(Path(recipe_file).read_bytes()).hexdigest(),"manifest_sha256":hashlib.sha256(Path(manifest_file).read_bytes()).hexdigest(),"agreement_tie":0,"agreement_nodata":255}
    report["stability"]={"method":"one factor ±20% or removed; renormalized; fixed support and class breaks","model":"AHP-GRA","variants":{k:{"mean_abs_score_change":v["absolute_sum"]/st.n,"max_abs_score_change":v["max_absolute"],"changed_class_fraction":v["changed_classes"]/st.n} for k,v in stab.items()}}
    (out/"audit.json").write_text(json.dumps(report,indent=2,allow_nan=False))
if __name__=="__main__":
    a=argparse.ArgumentParser()
    for k in ["mask","manifest","recipe","out"]:a.add_argument("--"+k,required=True)
    a.add_argument("--score-only",action="store_true",help="produce unclassified candidate scores before class-break review")
    v=a.parse_args();run(v.mask,v.manifest,v.recipe,v.out,v.score_only)
