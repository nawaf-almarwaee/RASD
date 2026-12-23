"""Make GeoLab 250m nearest-neighbor preview of the actual 90m candidate stack, with exact prior class rules.
NoData is 0 (ratings), no gap fill. Browser data are derived; official 90m/30m unchanged."""
from pathlib import Path
import json,gzip,base64,hashlib
import numpy as np
from osgeo import gdal,osr
gdal.UseExceptions()
root=Path('final-gis');out=Path('geolab-spatial/data');out.mkdir(parents=True,exist_ok=True)
report=json.loads((root/'revised-pilot/fsi_pilot_validation.json').read_text())
ref=gdal.Open(str(root/'revised-factors/elev.tif'));gt=ref.GetGeoTransform()
x0,y0=gt[0],gt[3];width=int(np.ceil(ref.RasterXSize*gt[1]/250));height=int(np.ceil(ref.RasterYSize*(-gt[5])/250));bounds=(x0,y0-height*250,x0+width*250,y0)
order=['elev','slope','dist_stream','drain_dens','rain','twi','lulc','soil','litho','curv']
directions={'elev':-1,'slope':-1,'dist_stream':-1,'curv':-1}
ratings=[];rawfiles=[];common=None;manifest={'status':'experimental sampled preview, not final FSI or hazard warning','epsg':32637,'width':width,'height':height,'geotransform':[x0,250,0,y0,0,-250],'factor_order':order,'source_resolution_m':90,'resolution_m':250,'sampling':'nearest neighbour to 90m source; original 90m values unchanged','source_report':'data/gis-validation/fsi_revised_validation.json','factors':[]}
for key in order:
 src=root/'lulc.tif' if key=='lulc' else root/'revised-factors'/f'{key}.tif'
 ds=gdal.Open(str(src));a=gdal.Warp('',ds,format='MEM',dstSRS=ref.GetProjection(),outputBounds=bounds,width=width,height=height,resampleAlg='near',outputType=gdal.GDT_Float32,dstNodata=float('nan')).ReadAsArray()
 valid=np.isfinite(a)
 if key=='lulc':valid&=a!=0
 if common is None:inside=valid.copy();common=inside.copy()
 valid&=inside
 rule=report['factors'][key]['class_rule']
 if isinstance(rule,dict) and 'jenks_breaks' not in rule:
  r=np.zeros(a.shape,np.uint8)
  for k,v in rule.items():r[a==int(k)]=v
  valid&=r>0
 else:
  cuts=rule['jenks_breaks'] if isinstance(rule,dict) else rule
  r=(np.digitize(a,cuts)+1).astype(np.uint8)
  if directions.get(key,1)<0:r=6-r
 r[~valid]=0;common&=valid;ratings.append(r)
 # Encode raw preview with factor-specific linear uint16 mapping. 0 is NoData.
 lo=float(a[valid].min());hi=float(a[valid].max());step=(hi-lo)/65534 if hi>lo else 1
 encoded=np.zeros(a.shape,dtype='<u2');encoded[valid]=np.clip(np.rint((a[valid]-lo)/step)+1,1,65535).astype('<u2')
 comp=gzip.compress(encoded.tobytes(),compresslevel=6,mtime=0)
 rawfile=out/f'{key}.raw.gz';rawfile.write_bytes(comp)
 manifest['factors'].append({'key':key,'valid_cells':int(valid.sum()),'min':lo,'max':hi,'raw_offset':lo,'raw_step':step,'raw_max_abs_quantization_error':step/2,'unit':ds.GetRasterBand(1).GetUnitType() or {'lulc':'WorldCover code','soil':'HSG code','litho':'proxy class'}.get(key,'source units'),'recorded_weight_pct':report['factors'][key]['recorded_weight_pct'],'class_rule':rule,'raw_sha256':hashlib.sha256(comp).hexdigest()})
 print(key,rawfile.stat().st_size,flush=True)
# interleaved or per-factor, choose 4-bit paired factors (0..5).
packed=b''.join((ratings[i]|(ratings[i+1]<<4)).tobytes() for i in range(0,10,2));comp=gzip.compress(packed,compresslevel=6,mtime=0);(out/'ratings.gz').write_bytes(comp)
manifest['ratings_sha256']=hashlib.sha256(comp).hexdigest();manifest['inside_cells']=int(inside.sum());manifest['common_valid_cells']=int(common.sum());manifest['coverage_pct']=100*int(common.sum())/int(inside.sum())
# Compare sampled baseline WLC against nearest-neighbor previous 90m FSI for identical rated pixel.
weights=np.array([f['recorded_weight_pct'] for f in manifest['factors']]);weights/=weights.sum()
s=np.zeros((height,width),np.float32)
for w,r in zip(weights,ratings):s+=w*r
old=gdal.Warp('',str(root/'revised-pilot/fsi_pilot.tif'),format='MEM',dstSRS=ref.GetProjection(),outputBounds=bounds,width=width,height=height,resampleAlg='near',dstNodata=float('nan')).ReadAsArray()
assert np.array_equal(common,np.isfinite(old));err=float(np.max(np.abs(s[common]-old[common])));assert err<1e-5
manifest['baseline_max_abs_error_vs_90m_nearest']=err;manifest['rating_format']='gzip; 5 planes of pair-packed uint8; low nibble even factor, high nibble odd; 0 NoData'
(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('RESULT',width,height,manifest['common_valid_cells'],manifest['coverage_pct'],len(comp),err)
