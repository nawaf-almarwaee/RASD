"""Experimental WLC using existing RASD weights and 03_reclassify.py rules.
Only common valid pixels, no gap fill. Not validated, not for production.
GDAL Python; compile cpp/jenks_1d.cpp first.
"""
import argparse,subprocess,json,hashlib
from pathlib import Path
from osgeo import gdal
import numpy as np
gdal.UseExceptions()
# factor order and recorded project weights (normalize rounded sum)
RULES={
"elev":(13.67,-1,"jenks"),"slope":(12.36,-1,[2,5,10,20]),
"dist_stream":(13.67,-1,[100,250,500,1000]),"drain_dens":(11.86,1,"jenks"),
"rain":(11.86,1,"jenks"),"twi":(10.77,1,"jenks"),
"lulc":(9.45,1,{10:1,20:2,30:2,40:3,50:5,60:4,70:1,80:5,90:5,95:3,100:2}),
"soil":(7.14,1,{1:1,2:2,3:4,4:5}),"litho":(5.09,1,{i:i for i in range(1,6)}),
"curv":(4.12,-1,[-.5,-.05,.05,.5])}
def main():
 p=argparse.ArgumentParser();p.add_argument("--factors",type=Path,required=True);p.add_argument("--lulc",type=Path,required=True);p.add_argument("--jenks",type=Path,required=True);p.add_argument("--out",type=Path,required=True);q=p.parse_args()
 ref=gdal.Open(str(q.factors/"elev.tif"));w,h=ref.RasterXSize,ref.RasterYSize;gt=ref.GetGeoTransform()
 inside=np.isfinite(ref.ReadAsArray());common=inside.copy();total=np.zeros((h,w),np.float32);weights=sum(x[0] for x in RULES.values());records={}
 for name,(weight,direction,method) in RULES.items():
  p=q.lulc if name=="lulc" else q.factors/(name+".tif");ds=gdal.Open(str(p));assert (ds.RasterXSize,ds.RasterYSize)==(w,h) and ds.GetGeoTransform()==gt and ds.GetProjection()==ref.GetProjection()
  a=ds.ReadAsArray();valid=np.isfinite(a)&inside
  if isinstance(method,dict):
   r=np.zeros(a.shape,np.uint8)
   for k,v in method.items():r[a==k]=v
   valid &= r>0; desc=method
  else:
   if method=="jenks":
    vec=a[valid];sam=np.random.default_rng(0).choice(vec,min(20000,len(vec)),replace=False);del vec
    result=subprocess.run([str(q.jenks.resolve()),"5"],input="\n".join(map(str,sam.astype(np.float64))),text=True,capture_output=True,check=True)
    br=list(map(float,result.stdout.split()));assert len(br)==4 and sorted(br)==br;desc={"jenks_breaks":br,"sample_n":len(sam),"seed":0}
   else:br=method;desc=br
   r=(np.digitize(a,br)+1).astype(np.uint8)
   if direction<0:r=6-r
  total[valid]+=r[valid]*(weight/weights);common &= valid
  records[name]={"recorded_weight_pct":weight,"normalized_weight":weight/weights,"class_rule":desc,"valid_inside_cells":int(valid.sum())}
  del a,r,valid
 total[~common]=np.nan;v=total[common];assert np.all((v>=1-1e-6)&(v<=5+1e-6))
 o=gdal.GetDriverByName("GTiff").Create(str(q.out/"fsi_pilot.tif"),w,h,1,gdal.GDT_Float32,options=["TILED=YES","COMPRESS=LZW","PREDICTOR=3"]);o.SetGeoTransform(gt);o.SetProjection(ref.GetProjection());o.GetRasterBand(1).SetNoDataValue(float("nan"));o.GetRasterBand(1).WriteArray(total);o.SetMetadataItem("STATUS","EXPERIMENTAL ONLY; not scientifically validated; no gap fill");o=None
 report={"status":"experimental 90 m weighted index only; not a validated FSI or hazard map","grid":list(gt),"weights_recorded_sum":weights,"inside_cells":int(inside.sum()),"common_valid_cells":int(common.sum()),"coverage_pct":100*float(common.sum())/inside.sum(),"score_min":float(v.min()),"score_max":float(v.max()),"score_mean":float(v.mean()),"factors":records,"limits":["Existing boundary, not corrected geometry","Rainfall derivation unverified","Lithology and soil classifications incomplete","2021 LULC not event time","No validated flood/no-flood samples or ROC","No final class boundaries or published science"]}
 (q.out/"fsi_pilot_validation.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2))
if __name__=="__main__":main()
