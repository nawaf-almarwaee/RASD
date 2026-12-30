"""30 m projected elevation, Horn slope and curvature candidate grids.
Uses DEM outside the mask for neighbour stencil; never modifies source.
"""
import argparse,json
from pathlib import Path
from osgeo import gdal
import numpy as np
gdal.UseExceptions();gdal.SetConfigOption('GDAL_PAM_ENABLED','NO');gdal.SetCacheMax(128*1024**2)
def derivatives(z,r):
    a=z[:-2,:-2];b=z[:-2,1:-1];c=z[:-2,2:];d=z[1:-1,:-2];e=z[1:-1,1:-1];f=z[1:-1,2:];g=z[2:,:-2];h=z[2:,1:-1];i=z[2:,2:]
    dx=(c+2*f+i-a-2*d-g)/(8*r);dy=(g+2*h+i-a-2*b-c)/(8*r)
    slope=np.degrees(np.arctan(np.hypot(dx,dy)))
    curv=-(b+d+f+h-4*e)*(100/r**2)
    return slope,curv
def run(dem,mask_path,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    m=gdal.Open(str(mask_path));w,h=m.RasterXSize,m.RasterYSize;gt=m.GetGeoTransform();r=gt[1]
    assert r==30 and gt[5]==-30 and m.GetSpatialRef().GetAuthorityCode(None)=='32637'
    opts=['TILED=YES','COMPRESS=DEFLATE','PREDICTOR=3','BIGTIFF=IF_SAFER','NUM_THREADS=2']
    # One-cell external halo keeps boundary derivative stencils valid.
    tmp=out/'elevation_halo.tif'
    d=gdal.Warp(str(tmp),str(dem),dstSRS='EPSG:32637',outputBounds=(gt[0]-r,gt[3]-(h+1)*r,gt[0]+(w+1)*r,gt[3]+r),width=w+2,height=h+2,resampleAlg='bilinear',dstNodata=float('nan'),outputType=gdal.GDT_Float32,creationOptions=opts,multithread=True,warpMemoryLimit=128)
    print('DEM aligned with halo',flush=True)
    output={};stats={}
    for k in ('elevation','slope','curvature'):
        t=gdal.GetDriverByName('GTiff').Create(str(out/(k+'.tif')),w,h,1,gdal.GDT_Float32,options=opts);t.SetGeoTransform(gt);t.SetProjection(m.GetProjection());t.GetRasterBand(1).SetNoDataValue(float('nan'));output[k]=t;stats[k]=[0,0.,float('inf'),-float('inf')]
    count=0
    for y in range(0,h,128):
        hh=min(128,h-y);z=d.ReadAsArray(0,y,w+2,hh+2);inside=m.ReadAsArray(0,y,w,hh)==1;count+=int(inside.sum());sl,cv=derivatives(z,r)
        for k,a in zip(output,(z[1:-1,1:-1].copy(),sl,cv)):
            good=inside&np.isfinite(a);v=a[good];s=stats[k];s[0]+=v.size
            if v.size:s[1]+=float(v.sum(dtype=np.float64));s[2]=min(s[2],float(v.min()));s[3]=max(s[3],float(v.max()))
            a[~good]=np.nan;output[k].WriteArray(a,0,y)
    for t in output.values():t.FlushCache()
    report={'status':'aligned raw terrain candidate factors; no FSI','resolution_m':r,'grid':{'shape':[h,w],'geotransform':gt,'epsg':32637,'study_cells':count},'method':{'elevation':'bilinear FABDEM on common grid','slope':'Horn 3x3 degrees','curvature':'negative five-point Laplacian times 100 (toolkit convention)','nodata':'no gap filling; neighbour stencil with halo'},'layers':{k:{'valid_cells':s[0],'coverage_pct':100*s[0]/count,'min':s[2],'max':s[3],'mean':s[1]/s[0]} for k,s in stats.items()}}
    (out/'audit.json').write_text(json.dumps(report,indent=2)+'\n');print(report,flush=True)
    d=None;tmp.unlink()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--dem',required=True);p.add_argument('--mask',required=True);p.add_argument('--out',required=True);a=p.parse_args();run(a.dem,a.mask,a.out)
