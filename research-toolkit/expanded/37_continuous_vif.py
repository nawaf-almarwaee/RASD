"""Provisional collinearity screen for nine continuous raw factor candidates.
30 m and 90 m sources sampled at common 900 m cell centres. Excludes arbitrary
categorical codes. It is not the supervisor's final VIF on 12 rated factors.
"""
import argparse,json,math
from pathlib import Path
from osgeo import gdal
import numpy as np
gdal.UseExceptions()
def run(base,terrain,distance,hydro,out):
 base,terrain,distance,hydro=map(Path,[base,terrain,distance,hydro])
 m=gdal.Open(str(base/'study_mask.tif'));g=m.GetGeoTransform();res=900
 x0=math.floor(g[0]/res)*res;y0=math.floor((g[3]-30*m.RasterYSize)/res)*res;x1=math.ceil((g[0]+30*m.RasterXSize)/res)*res;y1=math.ceil(g[3]/res)*res
 def sample(path):
  d=gdal.Warp('',str(path),format='MEM',dstSRS='EPSG:32637',outputBounds=(x0,y0,x1,y1),xRes=res,yRes=res,resampleAlg='near',outputType=gdal.GDT_Float32,dstNodata=float('nan'));return d.ReadAsArray()
 mask=sample(base/'study_mask.tif')==1
 factors={'elev':terrain/'elevation.tif','slope':terrain/'slope.tif','curv':terrain/'curvature.tif','hand':hydro/'hand.tif','twi':hydro/'twi.tif','dist_stream':distance/'distance_ge1.tif','dist_major':distance/'distance_ge5.tif','drain_density':hydro/'drain_density.tif','rain':base/'rain.tif'}
 x=np.stack([sample(p)[mask] for p in factors.values()],axis=1);ok=np.isfinite(x).all(axis=1);x=x[ok];z=(x-x.mean(axis=0))/x.std(axis=0);v=[]
 for i in range(z.shape[1]):
  a=np.delete(z,i,axis=1);b=z[:,i];p=a@np.linalg.lstsq(a,b,rcond=None)[0];frac=np.sum((b-p)**2)/np.sum(b*b);v.append(None if frac<1e-12 else float(1/frac))
 report={'status':'exploratory 9 continuous factors, mixed resolution; not final 12 rated factor VIF','sample_resolution_m':res,'inside_sample_count':int(mask.sum()),'complete_samples':int(ok.sum()),'vif':dict(zip(factors,v)),'threshold':5,'requires_review':{k:j for k,j in zip(factors,v) if j is None or j>=5},'correlation':np.corrcoef(z,rowvar=False).tolist(),'factor_order':list(factors)}
 Path(out).write_text(json.dumps(report,indent=2)+'\n');print(report['vif'],flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for x in ('base','terrain','distance','hydro','out'):p.add_argument('--'+x,required=True)
 a=p.parse_args();run(a.base,a.terrain,a.distance,a.hydro,a.out)
