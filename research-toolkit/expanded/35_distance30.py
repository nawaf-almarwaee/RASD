"""Exact distances to mapped source stream ranks on supplied 30 m mask.
Threshold 5 is candidate, not a supervisor-approved definition of major wadi.
"""
import argparse,json,subprocess
from pathlib import Path
import numpy as np
from osgeo import gdal
gdal.UseExceptions();gdal.SetCacheMax(128*1024**2);gdal.SetConfigOption("GDAL_PAM_ENABLED","NO")
def run(stream,mask_path,edt,out):
 out=Path(out);out.mkdir(parents=True,exist_ok=False)
 m=gdal.Open(str(mask_path));w,h=m.RasterXSize,m.RasterYSize;gt=m.GetGeoTransform();r=gt[1]
 assert r==30 and gt[5]==-30 and m.GetSpatialRef().GetAuthorityCode(None)=='32637'
 opts=['TILED=YES','COMPRESS=DEFLATE','BIGTIFF=IF_SAFER','NUM_THREADS=2']
 d=gdal.Warp(str(out/'ranks_rectangle.tif'),str(stream),format='GTiff',dstSRS='EPSG:32637',outputBounds=(gt[0],gt[3]-h*r,gt[0]+w*r,gt[3]),width=w,height=h,resampleAlg='max',srcNodata=-2147483647,dstNodata=255,outputType=gdal.GDT_Byte,creationOptions=opts,multithread=True,warpMemoryLimit=128)
 raw=out/'ranks.bin'
 with raw.open('wb') as f:
  for y in range(0,h,256):d.ReadAsArray(0,y,w,min(256,h-y)).tofile(f)
 ranks=np.memmap(raw,dtype='uint8',mode='r',shape=(h,w));rng=np.random.default_rng(20261231)
 report={'status':'candidate distances to mapped stream cell centres in bounding rectangle; not final FSI; rank threshold 5 not approved','grid':{'epsg':32637,'resolution_m':r,'shape':[h,w],'geotransform':gt},'scenarios':{}}
 for rank in (1,5):
  binary=out/'distance.bin';subprocess.run([str(Path(edt).resolve()),str(w),str(h),str(rank),str(r),str(raw),str(binary)],check=True)
  b=np.memmap(binary,dtype='float32',mode='r',shape=(h,w));p=out/f'distance_ge{rank}.tif'
  z=gdal.GetDriverByName('GTiff').Create(str(p),w,h,1,gdal.GDT_Float32,options=opts+['PREDICTOR=3']);z.SetGeoTransform(gt);z.SetProjection(m.GetProjection());z.GetRasterBand(1).SetNoDataValue(-9999)
  n=0;sm=0.;mx=0.;tgt=0;samples=[]
  for y in range(0,h,256):
   hh=min(256,h-y);inside=m.ReadAsArray(0,y,w,hh)==1;v=np.array(b[y:y+hh]);target=(ranks[y:y+hh]>=rank)&(ranks[y:y+hh]<=8)&inside
   assert np.all(v[inside]>=0) and np.array_equal((v==0)&inside,target)
   vals=v[inside];n+=vals.size;tgt+=int(target.sum());sm+=float(vals.sum(dtype=np.float64));mx=max(mx,float(vals.max(initial=0)))
   iy,ix=np.where(inside)
   if len(ix):
    j=int(rng.integers(len(ix)));samples.append((y+int(iy[j]),int(ix[j]),float(v[iy[j],ix[j]])))
   v[~inside]=-9999;z.WriteArray(v,0,y)
  z.FlushCache();z=None;del b;binary.unlink()
  # Independently search all mapped targets within an inclusive radius around
  # every sampled nearest distance; outside that bounding box cannot be closer.
  err=[]
  for y,x,dist in samples:
   k=int(np.ceil(dist/r))+2;yl=max(0,y-k);xl=max(0,x-k)
   tile=ranks[yl:min(h,y+k+1),xl:min(w,x+k+1)];yy,xx=np.where((tile>=rank)&(tile<=8))
   assert len(xx)
   truth=float(np.sqrt(np.min((yy.astype('int64')+yl-y)**2+(xx.astype('int64')+xl-x)**2))*r)
   err.append(abs(truth-dist))
  assert max(err,default=0)<.02
  report['scenarios'][str(rank)]={'valid_cells':n,'target_cells_in_study':tgt,'mean_m':sm/n,'max_m':mx,'independent_sample_n':len(err),'max_abs_error_m':max(err)}
  print(rank,report['scenarios'][str(rank)],flush=True)
 a=gdal.Open(str(out/'distance_ge1.tif'));b=gdal.Open(str(out/'distance_ge5.tif'));viol=0
 for y in range(0,h,256):
  hh=min(256,h-y);x=a.ReadAsArray(0,y,w,hh);z=b.ReadAsArray(0,y,w,hh);viol+=int(((x>=0)&(x>z+.01)).sum())
 assert viol==0;report['monotonicity_violations']=viol
 (out/'audit.json').write_text(json.dumps(report,indent=2)+'\n');del ranks;raw.unlink()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stream',required=True);p.add_argument('--mask',required=True);p.add_argument('--edt',required=True);p.add_argument('--out',required=True);a=p.parse_args();run(a.stream,a.mask,a.edt,a.out)
