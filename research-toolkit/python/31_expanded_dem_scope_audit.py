from osgeo import gdal
import numpy as np,json,argparse
from pathlib import Path
gdal.UseExceptions();gdal.SetConfigOption('GDAL_PAM_ENABLED','NO')
parser=argparse.ArgumentParser();parser.add_argument('--source-dir',required=True);parser.add_argument('--mask',required=True);parser.add_argument('--out',required=True);args=parser.parse_args()
p=Path(args.source_dir);mask=gdal.Open(args.mask);m=mask.ReadAsArray()==1
gt=mask.GetGeoTransform();w,h=mask.RasterXSize,mask.RasterYSize
bounds=[gt[0],gt[3]+h*gt[5],gt[0]+w*gt[1],gt[3]]
r={'status':'coverage screen only; sampled at 250m cell centres; no new HAND/FSI','grid_epsg':32637,'sample_resolution_m':250,'study_cells':int(m.sum()),'sources':{}}
for x in ['FABDEM_30m.tif','CHIRPS_Mean_Annual_Rainfall_1981_2025.tif']:
 f=p/x
 src=gdal.Open(str(f));d=gdal.Warp('',src,format='MEM',dstSRS='EPSG:32637',outputBounds=bounds,width=w,height=h,resampleAlg='near',srcNodata=float('nan'),dstNodata=float('nan'),outputType=gdal.GDT_Float32)
 a=d.ReadAsArray();valid=m&np.isfinite(a)
 z=a[valid];r['sources'][x]={'source_shape':[src.RasterYSize,src.RasterXSize],'source_geotransform':src.GetGeoTransform(),'source_nodata_metadata':src.GetRasterBand(1).GetNoDataValue(),'valid_sample_cells':int(valid.sum()),'missing_sample_cells':int(m.sum()-valid.sum()),'valid_pct':100*float(valid.sum())/int(m.sum()),'minimum':float(z.min()),'maximum':float(z.max()),'mean':float(z.mean(dtype=np.float64)),'zero_samples':int((z==0).sum()),'negative_samples':int((z<0).sum())}
 print(x,r['sources'][x],flush=True)
Path(args.out).write_text(json.dumps(r,indent=2)+'\n')
