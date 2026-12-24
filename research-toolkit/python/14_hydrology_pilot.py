"""Provisional 90 m metric pilot. Separate output; never emits final FSI.
Requires GDAL, numpy, scipy, compiled d8_priority_flood and original inputs.
"""
import argparse,csv,json,subprocess,os
from pathlib import Path
from osgeo import gdal,ogr,osr
import numpy as np
from scipy import ndimage
gdal.UseExceptions();gdal.SetConfigOption("GDAL_PAM_ENABLED","NO");gdal.SetCacheMax(256*1024*1024)

def same_grid(d): return (d.RasterXSize,d.RasterYSize,d.GetGeoTransform(),d.GetProjection())

def raster_like(d,typ=gdal.GDT_Byte):
    a=gdal.GetDriverByName("MEM").Create("",d.RasterXSize,d.RasterYSize,1,typ)
    a.SetGeoTransform(d.GetGeoTransform());a.SetProjection(d.GetProjection());return a

def projected_layer(path,d,field=None,lookup=None):
    src=ogr.Open(str(path),0);l=src.GetLayer();s=l.GetSpatialRef().Clone();s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);t=osr.SpatialReference(wkt=d.GetProjection());t.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    tx=osr.CoordinateTransformation(s,t);ds=ogr.GetDriverByName("Memory").CreateDataSource("");out=ds.CreateLayer("proj",t,ogr.wkbUnknown)
    out.CreateField(ogr.FieldDefn("value",ogr.OFTInteger));skipped=0;count=0
    for f in l:
        g=f.GetGeometryRef()
        if g is None:skipped+=1;continue
        val=lookup(f) if lookup else (f.GetField(field) if field else 1)
        if val is None:skipped+=1;continue
        geom=g.Clone()
        if not geom.IsValid():geom=geom.MakeValid()
        if geom.IsEmpty():skipped+=1;continue
        geom.Transform(tx);ft=ogr.Feature(out.GetLayerDefn());ft.SetGeometry(geom);ft.SetField("value",int(val));out.CreateFeature(ft);count+=1
    return ds,out,{"rasterized_features":count,"skipped_features":skipped}

def burn(path,d,field=None,lookup=None):
    ds,l,meta=projected_layer(path,d,field,lookup)
    m=raster_like(d);gdal.RasterizeLayer(m,[1],l,options=["ATTRIBUTE=value"])
    return m.ReadAsArray(),meta

def gradients(z,cs):
    gy=np.full_like(z,np.nan);gx=gy.copy()
    gy[1:-1,:]=(z[2:,:]-z[:-2,:])/(2*cs);gx[:,1:-1]=(z[:,2:]-z[:,:-2])/(2*cs)
    slope=np.arctan(np.hypot(gx,gy));aspect=(np.degrees(np.arctan2(-gx,gy))+360)%360
    aspect[(gx==0)&(gy==0)]=np.nan
    curv=np.full_like(z,np.nan);curv[1:-1,1:-1]=-(z[1:-1,2:]+z[1:-1,:-2]+z[2:,1:-1]+z[:-2,1:-1]-4*z[1:-1,1:-1])*(100/cs**2)
    return slope,aspect,curv

def main():
    p=argparse.ArgumentParser();p.add_argument("--dem",required=True,type=Path,help="90 m EPSG:32637 average-resampled DEM");p.add_argument("--rain",required=True,type=Path);p.add_argument("--boundary",required=True,type=Path);p.add_argument("--soil",required=True,type=Path);p.add_argument("--geology",required=True);p.add_argument("--geology-classes",required=True,type=Path);p.add_argument("--d8",required=True,type=Path);p.add_argument("--out",required=True,type=Path);p.add_argument("--routing-prefix",type=Path,help="optional already-computed routing outputs");args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    d=gdal.Open(str(args.dem));w,h,gt,pr=same_grid(d);cs=gt[1]
    if cs!=90 or gt[5]!=-90 or gt[2]!=0 or gt[4]!=0 or d.GetSpatialRef().GetAuthorityCode(None)!="32637":raise ValueError("expected 90 m square UTM 37N grid")
    z=d.ReadAsArray().astype(np.float32);valid=np.isfinite(z)
    prefix=args.routing_prefix or args.out/"routing"
    if args.routing_prefix:
        routing=json.loads((prefix.parent/"routing.json").read_text())
    else:
        z.tofile(args.out/"dem.raw")
        run=subprocess.run([str(args.d8.resolve()),str(w),str(h),str(args.out/"dem.raw"),str(prefix)],capture_output=True,text=True,check=True);routing=json.loads(run.stdout)
    dirs=np.fromfile(str(prefix)+"_dir.raw",dtype=np.uint8).reshape(h,w)
    acc=np.fromfile(str(prefix)+"_acc.raw",dtype=np.uint32).reshape(h,w)
    if not np.array_equal(dirs!=255,valid) or not np.array_equal(acc>0,valid) or routing["outlet_accumulation_total"]!=int(valid.sum()):raise ValueError("routing validation failed")
    mask,_=burn(args.boundary,d);inside=mask>0;inside_count=int(inside.sum())
    if not inside_count:raise ValueError("empty boundary")
    records={}
    def save(name,a,unit,extra=None):
        a=np.where(inside&valid&np.isfinite(a),a,np.nan).astype(np.float32)
        v=a[np.isfinite(a)];o=gdal.GetDriverByName("GTiff").Create(str(args.out/(name+".tif")),w,h,1,gdal.GDT_Float32,options=["TILED=YES","COMPRESS=LZW","PREDICTOR=3"])
        o.SetGeoTransform(gt);o.SetProjection(pr);b=o.GetRasterBand(1);b.SetNoDataValue(float("nan"));b.SetUnitType(unit);b.WriteArray(a);o.FlushCache();b=None;o=None
        rec={"unit":unit,"finite_inside_cells":int(v.size),"coverage_pct":100*v.size/inside_count,"min":float(v.min()) if v.size else None,"max":float(v.max()) if v.size else None,"mean":float(v.mean(dtype=np.float64)) if v.size else None}
        if extra:rec.update(extra)
        records[name]=rec;print(name,rec,flush=True)
    save("elev",z,"m");slope,aspect,curv=gradients(z,cs);save("slope",np.degrees(slope),"degrees");save("aspect",aspect,"degrees compass downslope",{"flat_cells_undefined":True});del aspect
    save("curv",curv,"100/m",{"method":"negative five-point Laplacian times 100, toolkit convention"});del curv
    save("flowdir",np.where(dirs==255,np.nan,dirs),"D8 code",{"outlet_code":0,"codes":"E=1,SE=2,S=4,SW=8,W=16,NW=32,N=64,NE=128"})
    area=acc.astype(np.float32)*(cs*cs/1e6);save("flowacc_km2",area,"km²",{"includes_source_cell":True})
    streams=valid&(area>=1.0);save("streams",streams,"binary",{"threshold_km2":1.0})
    if not streams.any():raise ValueError("no streams")
    distance=ndimage.distance_transform_edt(~streams,sampling=cs);save("dist_stream",distance,"m");del distance
    length=np.where(streams&(dirs!=0),np.where(np.isin(dirs,[2,8,32,128]),cs*np.sqrt(2),cs),0).astype(np.float32);win=int(round(1000/cs))|1
    dd=ndimage.uniform_filter(length,size=win,mode="constant",cval=0)*1e3/(cs*cs)
    full=ndimage.minimum_filter(valid.astype(np.uint8),size=win,mode="constant",cval=0)>0
    save("drain_dens",np.where(full,dd,np.nan),"km/km²",{"window_cells":win,"window_m":win*cs});del dd,length,full
    tan=np.maximum(np.tan(slope),0.001);sca=acc.astype(np.float32)*cs
    with np.errstate(divide="ignore",invalid="ignore"):
        save("twi",np.log(sca/tan),"dimensionless",{"tangent_floor":0.001})
        save("spi",np.log1p(sca*tan),"log index",{"uses_toolkit_formula":True})
    del tan,sca,slope,area
    # Rain uses the one unique grid. Nearest-neighbor replication is alignment, not new observations.
    rain=raster_like(d,gdal.GDT_Float32);rb=rain.GetRasterBand(1);rb.SetNoDataValue(float("nan"));rb.Fill(float("nan"))
    gdal.Warp(rain,str(args.rain),srcNodata=float("nan"),dstNodata=float("nan"),resampleAlg="near")
    save("rain",rain.ReadAsArray(),"source value",{"native_resolution":"0.05 degree","resampling":"nearest; no added information","derivation_verified":False})
    soil,sm=burn(args.soil,d,field="hsg");save("soil",np.where((soil>=1)&(soil<=4),soil,np.nan),"HSG code",sm)
    # Avoid inventing new classifications: reuse exact repository lookup keys and reject conflicting/unknown values.
    fields=["Symbol","Label","Litho_FMLY","Gross_Lith"];mapping={}
    def norm(v):return "" if v is None else str(v).strip()
    with args.geology_classes.open() as f:
        for r in csv.DictReader(f):
            k=tuple(norm(r[x]) for x in fields);mapping.setdefault(k,set()).add(int(r["litho_class"]))
    def lookup(f):
        k=tuple(norm(f.GetField(x)) for x in fields);v=mapping.get(k,set())
        return next(iter(v)) if len(v)==1 else None
    litho,lm=burn(args.geology,d,lookup=lookup);save("litho",np.where((litho>=1)&(litho<=5),litho,np.nan),"legacy lithology class",lm)
    factors=["elev","dist_stream","slope","drain_dens","rain","twi","lulc","soil","litho","curv"]
    report={"status":"provisional pilot; no scientific FSI","grid":{"epsg":32637,"resolution_m":90,"size":[w,h],"geotransform":gt,"inside_cells":inside_count},"routing":routing,"outputs":records,"fsi_candidate_factors_present":[x for x in factors if x in records],"missing_factors":[x for x in factors if x not in records],"fsi_computed":False,"boundary":"existing repository RASD_boundary.shp; corrected geometry not supplied","known_limits":["90 m pilot, not final 30 m stack","NaN/outer edges are open outlets; routing needs review against hydrology reference","rainfall derivation and lithology classification remain provisional","land-cover raster missing; no invented substitute","historic incident coordinates and independent negatives missing","data redistribution terms not verified"]}
    (args.out/"hydrology_validation.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
if __name__=="__main__":main()
