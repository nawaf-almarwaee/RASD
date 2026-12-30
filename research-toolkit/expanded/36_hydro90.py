"""Expanded-scope provisional 90 m HAND, TWI and drainage density.
Required inputs are full-domain DEM and validated priority-flood routing.
Never relabel as 30 m MERIT Hydro products or final model inputs.
"""
import argparse,json
from pathlib import Path
import numpy as np
from scipy.ndimage import uniform_filter,minimum_filter
from osgeo import gdal
gdal.UseExceptions();gdal.SetCacheMax(128*1024**2);gdal.SetConfigOption('GDAL_PAM_ENABLED','NO')
def run(p,mask_path):
 p=Path(p);d=gdal.Open(str(p/'dem.tif'));w,h=d.RasterXSize,d.RasterYSize;gt=d.GetGeoTransform();r=gt[1]
 assert r==90 and gt[5]==-90 and d.GetSpatialRef().GetAuthorityCode(None)=='32637'
 dims=(h,w);dem=np.memmap(p/'dem.raw',dtype='float32',mode='r',shape=dims);acc=np.memmap(p/'route_acc.raw',dtype='uint32',mode='r',shape=dims);dirs=np.memmap(p/'route_dir.raw',dtype='uint8',mode='r',shape=dims);hand=np.memmap(p/'hand.raw',dtype='float32',mode='r',shape=dims)
 route=json.loads((p/'routing.json').read_text());assert route['outlet_accumulation_total']==route['valid_cells']
 mask=gdal.Warp('',str(mask_path),format='MEM',dstSRS='EPSG:32637',outputBounds=(gt[0],gt[3]-h*r,gt[0]+w*r,gt[3]),width=w,height=h,resampleAlg='near',dstNodata=0,outputType=gdal.GDT_Byte)
 opts=['TILED=YES','COMPRESS=DEFLATE','PREDICTOR=3','NUM_THREADS=2']
 stats={};out={}
 for k in ('hand','twi','drain_density'):
  t=gdal.GetDriverByName('GTiff').Create(str(p/(k+'.tif')),w,h,1,gdal.GDT_Float32,options=opts);t.SetGeoTransform(gt);t.SetProjection(d.GetProjection());t.GetRasterBand(1).SetNoDataValue(float('nan'));out[k]=t;stats[k]=[0,0.,float('inf'),-float('inf')]
 count=0;window=11;halo=window//2+1
 for y in range(0,h,128):
  hh=min(128,h-y);lo=max(0,y-halo);hi=min(h,y+hh+halo);core=slice(y-lo,y-lo+hh);z=np.array(dem[lo:hi]);a=np.array(acc[lo:hi]);dr=np.array(dirs[lo:hi]);valid=np.isfinite(z)
  inside=mask.ReadAsArray(0,y,w,hh)==1;count+=int(inside.sum())
  gx=np.full_like(z,np.nan);gy=gx.copy();gx[:,1:-1]=(z[:,2:]-z[:,:-2])/(2*r);gy[1:-1]=(z[2:]-z[:-2])/(2*r)
  with np.errstate(divide='ignore',invalid='ignore'):twi=np.log(a.astype(np.float32)*r/np.maximum(np.hypot(gx,gy),.001))
  ch=(a>=124)&valid&(dr!=0);length=np.where(ch,np.where(np.isin(dr,[2,8,32,128]),r*np.sqrt(2),r),0).astype('float32')
  density=uniform_filter(length,size=window,mode='constant',cval=0)*1000/r**2
  density[minimum_filter(valid.astype('uint8'),size=window,mode='constant',cval=0)==0]=np.nan
  for k,v in [('hand',np.array(hand[y:y+hh])),('twi',twi[core]),('drain_density',density[core])]:
   ok=inside&np.isfinite(v);a=v[ok];s=stats[k];s[0]+=a.size
   if a.size:s[1]+=float(a.sum(dtype=np.float64));s[2]=min(s[2],float(a.min()));s[3]=max(s[3],float(a.max()))
   v[~ok]=np.nan;out[k].WriteArray(v,0,y)
 for t in out.values():t.FlushCache()
 report={'status':'experimental 90 m D8 hydrology, not final 30 m MERIT Hydro factors','epsg':32637,'resolution_m':90,'study_cells':count,'routing':route,'hand_routing_full_domain':json.loads((p/'hand_routing.json').read_text()),'method':{'HAND':'raw elevation minus first downstream channel elevation; channels accumulation >=124 cells (~1 km²); negative heights masked','TWI':'inclusive specific catchment area / tangent slope, natural logarithm; tangent floor 0.001','drain_density':'D8 link length in 990 m window, diagonal-aware; full finite neighbourhood required'},'layers':{k:{'valid_cells':s[0],'coverage_pct':100*s[0]/count,'min':s[2],'max':s[3],'mean':s[1]/s[0]} for k,s in stats.items()}}
 (p/'hydro_audit.json').write_text(json.dumps(report,indent=2)+'\n');print(report,flush=True)
if __name__=='__main__':
 q=argparse.ArgumentParser();q.add_argument('--routing-directory',required=True);q.add_argument('--mask',required=True);a=q.parse_args();run(a.routing_directory,a.mask)
