"""Align source layers to the adopted expanded scope, preserving NoData.
No FSI ratings, weights, model maps or independent validation are claimed.
Requires GDAL/OGR and numpy. The mask is built from original basin polygons,
not the simplified web boundary. Use private input and output directories.
"""
import argparse, collections, csv, glob, hashlib, json, math
from pathlib import Path
import numpy as np
from osgeo import gdal, ogr, osr
gdal.UseExceptions(); ogr.UseExceptions()
gdal.SetConfigOption("GDAL_PAM_ENABLED","NO")
gdal.SetCacheMax(128*1024**2)
def crs():
    s=osr.SpatialReference();s.ImportFromEPSG(32637);s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);return s
def project(path, lookup=None):
    src=ogr.Open(str(path)); layer=src.GetLayer(); s=layer.GetSpatialRef().Clone()
    s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    tr=osr.CoordinateTransformation(s,crs())
    ds=ogr.GetDriverByName('Memory').CreateDataSource('')
    out=ds.CreateLayer('projected',crs(),ogr.wkbUnknown)
    out.CreateField(ogr.FieldDefn('code',ogr.OFTInteger))
    stats=collections.Counter()
    for f in layer:
        stats['input_features']+=1
        val=lookup(f) if lookup else 1
        if val is None:stats['unmatched_features']+=1;continue
        g=f.GetGeometryRef()
        if g is None:stats['missing_geometry']+=1;continue
        g=g.Clone();g.Transform(tr)
        if not g.IsValid():g=g.MakeValid();stats['repaired_projected_features']+=1
        if g.IsEmpty():stats['empty_features']+=1;continue
        obj=ogr.Feature(out.GetLayerDefn());obj.SetGeometry(g);obj.SetField('code',int(val));out.CreateFeature(obj)
        stats['burned_features']+=1
    return ds,out,dict(stats)

def run(a):
    out=Path(a.out);out.mkdir(parents=True,exist_ok=False)
    ds,l,bc=project(a.basins)
    e=l.GetExtent();r=a.res
    x0=math.floor(e[0]/r)*r;y0=math.floor(e[2]/r)*r
    x1=math.ceil(e[1]/r)*r;y1=math.ceil(e[3]/r)*r
    w=(x1-x0)//r;h=(y1-y0)//r
    gt=(x0,r,0,y1,0,-r);s=crs()
    opts=['TILED=YES','COMPRESS=DEFLATE','BIGTIFF=IF_SAFER','NUM_THREADS=2']
    def raster(name,typ,nodata):
        d=gdal.GetDriverByName('GTiff').Create(str(out/(name+'.tif')),w,h,1,typ,options=opts)
        d.SetGeoTransform(gt);d.SetProjection(s.ExportToWkt());d.GetRasterBand(1).SetNoDataValue(nodata);return d
    mask=raster('study_mask',gdal.GDT_Byte,0)
    gdal.RasterizeLayer(mask,[1],l,burn_values=[1]);mask.FlushCache();ds=None
    n=sum(int((mask.ReadAsArray(0,y,w,min(256,h-y))==1).sum()) for y in range(0,h,256))
    results={'status':'source alignment and coverage audit, not classified susceptibility factors or final FSI','grid':{'epsg':32637,'res_m':r,'shape':[h,w],'geotransform':gt,'study_cells':n,'area_km2':n*r*r/1e6},'basin_rasterization':bc,'layers':{}}
    print('grid',results['grid'],flush=True)
    def scan(name,d,allowed=None,meta=None):
        b=d.GetRasterBand(1);nd=b.GetNoDataValue();count=0;mn=float('inf');mx=-float('inf');sm=0.;cts=collections.Counter()
        for y in range(0,h,256):
            z=b.ReadAsArray(0,y,w,min(256,h-y));m=mask.ReadAsArray(0,y,w,z.shape[0])==1
            ok=m&np.isfinite(z)
            if nd is not None and np.isfinite(nd):ok&=z!=nd
            if allowed is not None:ok&=np.isin(z,allowed)
            v=z[ok];count+=v.size
            if v.size:
                mn=min(mn,float(v.min()));mx=max(mx,float(v.max()));sm+=float(v.sum(dtype=np.float64))
                if allowed is not None:
                    u,c=np.unique(v,return_counts=True);cts.update({int(k):int(j) for k,j in zip(u,c)})
            z[~ok]=nd;b.WriteArray(z,0,y)
        d.FlushCache()
        record={'valid_cells':count,'missing_cells':n-count,'coverage_pct':round(count/n*100,6),'min':mn if count else None,'max':mx if count else None}
        if allowed is None:record['mean']=sm/count if count else None
        else:record['category_counts']=dict(sorted(cts.items()))
        if meta:record.update(meta)
        results['layers'][name]=record
        print(name,record,flush=True)
        (out/'audit.json').write_text(json.dumps(results,indent=2)+'\n')
    def warp(name,source,typ,nodata,resample='near',srcnodata=None):
        kw=dict(format='GTiff',dstSRS='EPSG:32637',outputBounds=(x0,y0,x1,y1),width=w,height=h,resampleAlg=resample,dstNodata=nodata,outputType=typ,creationOptions=opts,multithread=True,warpMemoryLimit=128)
        if srcnodata is not None:kw['srcNodata']=srcnodata
        return gdal.Warp(str(out/(name+'.tif')),source,**kw)
    lc=gdal.BuildVRT('',sorted(glob.glob(a.landcover)),options=gdal.BuildVRTOptions(srcNodata=0,VRTNodata=0))
    if lc is None:raise ValueError('missing land-cover tiles')
    scan('landcover',warp('landcover',lc,gdal.GDT_Byte,0),[10,20,30,40,50,60,70,80,90,95,100],{'method':'nearest; source categories, no suitability ratings or gap filling'})
    scan('rain',warp('rain',str(a.rain),gdal.GDT_Float32,float('nan')),meta={'method':'nearest; original coarse CHIRPS grid, not new fine-resolution observations; annual derivation unverified'})
    lookup=collections.defaultdict(set)
    for row in json.loads(Path(a.soil_lookup).read_text()):lookup[row['FAOSOIL']].add(int(row['hsg']))
    def soil(f):
        v=lookup[str(f.GetField('DSMW_FAOSO')).strip()];return next(iter(v)) if len(v)==1 else None
    def polygon(name,path,fn,allowed):
        v,l,m=project(path,fn);d=raster(name,gdal.GDT_Byte,0)
        gdal.RasterizeLayer(d,[1],l,options=['ATTRIBUTE=code']);scan(name,d,allowed,m|{'method':'original geometry, exact legacy lookup; no default for unmatched units; provisional classes'})
    polygon('soil_hsg',a.soil,soil,[1,2,3,4])
    lith=collections.defaultdict(set);fields=['Symbol','Label','Litho_FMLY','Gross_Lith']
    def norm(x):return '' if x is None else str(x).strip()
    with open(a.lith_lookup) as f:
        for row in csv.DictReader(f):lith[tuple(norm(row[k]) for k in fields)].add(int(row['litho_class']))
    def geo(f):
        v=lith[tuple(norm(f.GetField(k)) for k in fields)];return next(iter(v)) if len(v)==1 else None
    polygon('lithology',a.geology,geo,[1,2,3,4,5])
    # Only source channel pixels are mapped. Sentinel means unknown/not mapped,
    # not a measured stream rank or absence of flooding.
    scan('stream_rank',warp('stream_rank',str(a.stream),gdal.GDT_Byte,255,'max',-2147483647),list(range(1,9)),{'method':'maximum mapped rank; no claim of network completeness'})
    if a.dem:
        scan('elevation',warp('elevation',str(a.dem),gdal.GDT_Float32,float('nan'),'bilinear'),meta={'method':'bilinear alignment of FABDEM; no routing or HAND'})
    # Common support across aligned base layers; categories only, not FSI.
    names=['landcover','rain','soil_hsg','lithology']+(['elevation'] if a.dem else [])
    dd=[gdal.Open(str(out/(k+'.tif'))) for k in names]
    common=raster('common_base_mask',gdal.GDT_Byte,0);total=0
    for y in range(0,h,256):
        hh=min(256,h-y);ok=mask.ReadAsArray(0,y,w,hh)==1
        for d in dd:
            b=d.GetRasterBand(1);z=b.ReadAsArray(0,y,w,hh);ok&=np.isfinite(z)
            nd=b.GetNoDataValue()
            if nd is not None and np.isfinite(nd):ok&=z!=nd
        total+=int(ok.sum());common.WriteArray(ok.astype('uint8'),0,y)
    common.FlushCache();results['common_base_support']={'layers':names,'valid_cells':total,'coverage_pct':round(100*total/n,6),'not_full_12_factor_support':True}
    (out/'audit.json').write_text(json.dumps(results,indent=2)+'\n')
    return results
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ['basins','landcover','rain','soil','soil-lookup','geology','lith-lookup','stream','out']:p.add_argument('--'+k,required=True)
    p.add_argument('--dem');p.add_argument('--res',type=int,default=30)
    run(p.parse_args())
