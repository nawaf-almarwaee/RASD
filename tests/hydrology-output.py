"""Integration checks on actual private pilot files (pass output directory)."""
import json,sys
from pathlib import Path
import numpy as np
from osgeo import gdal
gdal.UseExceptions();gdal.SetConfigOption('GDAL_PAM_ENABLED','NO')
p=Path(sys.argv[1]);r=json.loads((p/'hydrology_validation.json').read_text());assert not r['fsi_computed'];assert r['missing_factors']==['lulc'];assert len(r['fsi_candidate_factors_present'])==9
assert r['routing']['valid_cells']==r['routing']['outlet_accumulation_total'];grid=r['grid'];n=grid['inside_cells']
expected={'soil':set(range(1,5)),'litho':set(range(1,6)),'streams':{0,1},'flowdir':{0,1,2,4,8,16,32,64,128}}
for key,meta in r['outputs'].items():
 d=gdal.Open(str(p/(key+'.tif')));assert [d.RasterXSize,d.RasterYSize]==grid['size'];assert list(d.GetGeoTransform())==grid['geotransform'];assert d.GetSpatialRef().GetAuthorityCode(None)=='32637';assert np.isnan(d.GetRasterBand(1).GetNoDataValue())
 count=0
 for y in range(0,d.RasterYSize,256):
  a=d.ReadAsArray(0,y,d.RasterXSize,min(256,d.RasterYSize-y));v=a[np.isfinite(a)];count+=v.size
  if key in expected:assert set(np.unique(v)).issubset(expected[key])
  if key=='aspect':assert np.all((v>=0)&(v<360))
  if key=='slope':assert np.all((v>=0)&(v<=90))
  if key in {'flowacc_km2','dist_stream','drain_dens'}:assert np.all(v>=0)
 assert count==meta['finite_inside_cells']<=n;print('PASS',key,count,flush=True)
print('PASS grid, NoData, valid counts, codes and scientific gate')
