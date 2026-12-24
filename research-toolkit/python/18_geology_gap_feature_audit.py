import csv,sys,importlib.util,collections
from osgeo import gdal,ogr
import numpy as np
spec=importlib.util.spec_from_file_location("pilot","gis-dev/research-toolkit/python/14_hydrology_pilot.py");p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
path="hydro-dev-run/geology/Geological_Map/Geological_Map.shp"
ref=gdal.Open("hydro-dev-run/factors/elev.tif")
legacy=gdal.Open("hydro-dev-run/factors/litho.tif").ReadAsArray()
inside=np.isfinite(ref.ReadAsArray());gap=inside&~np.isfinite(legacy);del legacy,inside
src,lyr,meta=p.projected_layer(path,ref,lookup=lambda f:f.GetFID()+1)
m=p.raster_like(ref,gdal.GDT_Int32);gdal.RasterizeLayer(m,[1],lyr,options=["ATTRIBUTE=value"])
ids=m.ReadAsArray(); del m
n=np.bincount(ids[gap]); print('uncovered',n[0], 'gap count',sum(n),'features with gaps',np.count_nonzero(n[1:]),flush=True)
gdal.GetDriverByName('GTiff').CreateCopy('final-gis/geology-review/source_feature_id.tif',p.raster_like(ref,gdal.GDT_Int32)) if False else None
o=gdal.GetDriverByName('GTiff').Create('final-gis/geology-review/source_feature_id.tif',ref.RasterXSize,ref.RasterYSize,1,gdal.GDT_Int32,options=['COMPRESS=LZW','TILED=YES']);o.SetGeoTransform(ref.GetGeoTransform());o.SetProjection(ref.GetProjection());o.GetRasterBand(1).WriteArray(ids);o=None
ds=ogr.Open(path);layer=ds.GetLayer();fields=['Symbol','Label','Litho_FMLY','Gross_Lith','Main_Litho','Age','Reference']
rows=[]
for i in sorted(np.flatnonzero(n[1:])+1,key=lambda i:n[i],reverse=True):
 f=layer.GetFeature(int(i-1)); row={'source_fid':int(i-1),'gap_cells':int(n[i]),'gap_km2':float(n[i]*.0081)}
 for key in fields:
  if f.GetFieldIndex(key)>=0:row[key]=f.GetField(key)
 rows.append(row)
with open('final-gis/geology-review/gap_units.csv','w') as out:
 w=csv.DictWriter(out,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
for row in rows[:30]:print(row)
