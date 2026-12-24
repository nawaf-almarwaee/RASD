"""Read-only intake + provisional slope using the repo boundary. No FSI release."""
import argparse, hashlib, json, math
from pathlib import Path
import numpy as np
from osgeo import gdal, ogr, osr

gdal.UseExceptions()
gdal.SetConfigOption("GDAL_PAM_ENABLED", "NO")
gdal.SetCacheMax(256*1024*1024)

def sha(p):
    with open(p,"rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()

def open_grid(p):
    d=gdal.Open(str(p), gdal.GA_ReadOnly)
    gt=d.GetGeoTransform()
    if d.GetSpatialRef().GetAuthorityCode(None)!="4326" or gt[2]!=0 or gt[4]!=0 or gt[1]<=0 or gt[5]>=0:
        raise ValueError("Expected north-up geographic WGS84 grid")
    if d.RasterCount!=1: raise ValueError("Expected one band")
    return d

def boundary_info(layer):
    src=layer.GetSpatialRef().Clone()
    src.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    if src.GetAuthorityCode(None)!="4326": raise ValueError("Expected WGS84 boundary")
    dst=osr.SpatialReference(); dst.ImportFromEPSG(6933); dst.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    trans=osr.CoordinateTransformation(src,dst)
    features=[]; union=None
    for f in layer:
        g=f.GetGeometryRef()
        if g is None or not g.IsValid(): raise ValueError("Invalid boundary geometry")
        p=g.Clone(); p.Transform(trans); union=p if union is None else union.Union(p)
        features.append({"region":f.GetField("region"),"attribute_km2":f.GetField("area_km2"),"geometry_km2":p.GetArea()/1e6})
    layer.ResetReading()
    if not features: raise ValueError("Empty boundary")
    return {"features":features,"union_geometry_km2":union.GetArea()/1e6,"extent":list(layer.GetExtent())}

def mask_on_grid(d,layer):
    m=gdal.GetDriverByName("MEM").Create("",d.RasterXSize,d.RasterYSize,1,gdal.GDT_Byte)
    m.SetGeoTransform(d.GetGeoTransform());m.SetProjection(d.GetProjection())
    layer.ResetReading();gdal.RasterizeLayer(m,[1],layer,burn_values=[1]);layer.ResetReading()
    return m

def coverage(d,layer):
    gt=d.GetGeoTransform(); x,y=d.RasterXSize,d.RasterYSize
    xmin,xmax,ymin,ymax=layer.GetExtent()
    extent_contains=(gt[0]<=xmin and gt[0]+x*gt[1]>=xmax and gt[3]>=ymax and gt[3]+y*gt[5]<=ymin)
    if not extent_contains: raise ValueError("Boundary extends outside raster")
    mask=mask_on_grid(d,layer);inside=valid=0
    b=d.GetRasterBand(1)
    for j in range(0,y,256):
        h=min(256,y-j); a=b.ReadAsArray(0,j,x,h); m=mask.ReadAsArray(0,j,x,h)!=0
        inside+=int(m.sum());valid+=int((m&np.isfinite(a)).sum())
    if not inside: raise ValueError("No boundary cell centres")
    return {"extent_contains_boundary":extent_contains,"inside_cells":inside,"finite_inside_cells":valid,"finite_pct":100*valid/inside}

def horn(a,dx,dy):
    # Horn 3x3 gradient; rows run north to south. Invalid neighbours mask output.
    a=np.asarray(a,dtype=np.float64)
    if a.shape[0]<3 or a.shape[1]<3: raise ValueError("3x3 neighbourhood required")
    gx=(a[:-2,2:]+2*a[1:-1,2:]+a[2:,2:]-a[:-2,:-2]-2*a[1:-1,:-2]-a[2:,:-2])/(8*dx)
    gy=(a[2:,:-2]+2*a[2:,1:-1]+a[2:,2:]-a[:-2,:-2]-2*a[:-2,1:-1]-a[:-2,2:])/(8*dy)
    out=np.degrees(np.arctan(np.hypot(gx,gy)))
    valid=np.ones(out.shape,dtype=bool)
    for i in range(3):
        for j in range(3):valid &= np.isfinite(a[i:i+out.shape[0],j:j+out.shape[1]])
    return np.where(valid,out,np.nan)

def metrics(gt,rows):
    lat=np.radians(gt[3]+(rows+0.5)*gt[5]); a=6378137.; e2=0.0066943799901413165
    w=np.sqrt(1-e2*np.sin(lat)**2)
    return (a/w*np.cos(lat)*np.radians(gt[1]))[:,None], (a*(1-e2)/w**3*np.radians(abs(gt[5])))[:,None]

def slope(d,layer,path):
    gt=d.GetGeoTransform(); w,h=d.RasterXSize,d.RasterYSize
    xmin,xmax,ymin,ymax=layer.GetExtent()
    x0=max(1,math.floor((xmin-gt[0])/gt[1]));x1=min(w-1,math.ceil((xmax-gt[0])/gt[1]))
    y0=max(1,math.floor((ymax-gt[3])/gt[5]));y1=min(h-1,math.ceil((ymin-gt[3])/gt[5]))
    if x1<=x0 or y1<=y0: raise ValueError("Empty slope extent")
    cg=(gt[0]+x0*gt[1],gt[1],0,gt[3]+y0*gt[5],0,gt[5])
    out=gdal.GetDriverByName("GTiff").Create(str(path),x1-x0,y1-y0,1,gdal.GDT_Float32,options=["TILED=YES","COMPRESS=LZW","PREDICTOR=3","BIGTIFF=IF_SAFER"])
    out.SetGeoTransform(cg);out.SetProjection(d.GetProjection())
    m=mask_on_grid(out,layer);ob=out.GetRasterBand(1);ob.SetNoDataValue(float("nan"));ob.SetUnitType("degree")
    count=inside=0;total=0.;mn=90.;mx=0.;classes=np.zeros(5,dtype=np.int64)
    for j in range(y0,y1,128):
        n=min(128,y1-j)
        a=d.GetRasterBand(1).ReadAsArray(x0-1,j-1,x1-x0+2,n+2)
        dx,dy=metrics(gt,np.arange(j,j+n)); s=horn(a,dx,dy)
        mask=m.ReadAsArray(0,j-y0,x1-x0,n)!=0
        inside+=int(mask.sum());s=np.where(mask,s,np.nan).astype(np.float32);v=s[np.isfinite(s)]
        if v.size:
            count+=v.size;total+=v.sum(dtype=np.float64);mn=min(mn,float(v.min()));mx=max(mx,float(v.max()))
            classes+=np.bincount(np.digitize(v,[2,5,10,20]),minlength=5)
        ob.WriteArray(s,0,j-y0)
    out.FlushCache();ob=None;out=None
    return {"method":"Horn 3x3, WGS84 row-specific metric spacing; boundary cell-centre mask; NaN-neighbour exclusion","unit":"degrees","native_grid_size":[x1-x0,y1-y0],"inside_cells":inside,"valid_cells":count,"min":mn,"max":mx,"mean":total/count,"existing_slope_class_counts_low_to_high":classes.tolist(),"thresholds_deg":[2,5,10,20],"provisional":True,"sha256":sha(path)}

def main():
    p=argparse.ArgumentParser();p.add_argument("--inputs",type=Path,required=True);p.add_argument("--boundary",type=Path,required=True);p.add_argument("--inventory",type=Path,required=True);p.add_argument("--out",type=Path,required=True);args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    ds=ogr.Open(str(args.boundary),0);layer=ds.GetLayer()
    b=boundary_info(layer);print("boundary",b,flush=True)
    names=["CHIRPS_Mean_Annual_Rainfall_1981_2025.tif","CHIRPS_Interannual_Rainfall_1981_2025.tif","FABDEM_30m.tif"]
    grids=[open_grid(args.inputs/n) for n in names]
    a,c=[d.ReadAsArray() for d in grids[:2]]
    same=np.array_equal(a,c,equal_nan=True) and grids[0].GetGeoTransform()==grids[1].GetGeoTransform() and grids[0].GetSpatialRef().IsSame(grids[1].GetSpatialRef())==1
    print("rain duplicate",same,flush=True)
    rain=coverage(grids[0],layer);dem=coverage(grids[2],layer)
    print("coverage",rain,dem,flush=True)
    s=slope(grids[2],layer,args.out/"slope_provisional.tif"); print("slope",s,flush=True)
    inv=json.loads(args.inventory.read_text()); events=inv["events"]; coords=sum(isinstance(e.get("lat"),(int,float)) and isinstance(e.get("lon"),(int,float)) for e in events)
    report={"boundary":b,"boundary_status":"existing repository boundary; Study_Area_Corrected.shp not verified","boundary_sha256":{p.name:sha(p) for p in sorted(args.boundary.parent.glob(args.boundary.stem+".*"))},"input_sha256":{p.name:sha(p) for p in sorted(args.inputs.iterdir()) if p.is_file()},"rainfall":{"identical_grid_values":bool(same),"independent_factor_count":1 if same else None,"coverage":rain,"derivation_verified":False},"dem":{"coverage":dem,"slope":s},"historical_inventory":{"records":len(events),"records_with_explicit_lat_lon":coords,"inventory_sha256":sha(args.inventory),"independent_spatial_validation":"blocked: no incident coordinates or negative samples"},"fsi":{"spatial_release":False,"reason":["corrected study boundary not verified","rainfall derivation not verified","all ten aligned approved factor scores not available","independent verified spatial positive and negative events not available"]}}
    (args.out/"validation.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
if __name__=="__main__":main()
