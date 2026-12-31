"""Inventory exact missing lithology keys within the 30 m study mask.
No new susceptibility ratings are assigned. Areas are pixel-grid coverage,
not analytic polygon areas. Source feature keys preserved, including case."""
import argparse, csv, json, collections
from pathlib import Path
import numpy as np
from osgeo import gdal, ogr, osr
from importlib import import_module
base=import_module('32_expanded_grid')
FIELDS=['Symbol','Label','Litho_FMLY','Gross_Lith']
def key(f):return tuple('' if f.GetField(k) is None else str(f.GetField(k)).strip() for k in FIELDS)
def run(geology,lookup,mask,existing,out):
    gdal.UseExceptions();ogr.UseExceptions()
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    known=collections.defaultdict(set)
    with open(lookup,encoding='utf-8-sig') as r:
        for row in csv.DictReader(r):known[tuple(row[k].strip() for k in FIELDS)].add(int(row['litho_class']))
    src=ogr.Open(geology);l=src.GetLayer();keys=collections.Counter(key(f) for f in l)
    missing=sorted(k for k in keys if len(known[k])!=1)
    ids={k:i+1 for i,k in enumerate(missing)}
    ds,layer,stats=base.project(geology,lambda f:ids.get(key(f)))
    m=gdal.Open(mask);e=gdal.Open(existing)
    if (m.RasterXSize,m.RasterYSize,m.GetGeoTransform())!=(e.RasterXSize,e.RasterYSize,e.GetGeoTransform()) or not m.GetSpatialRef().IsSame(e.GetSpatialRef()):raise ValueError('grid mismatch')
    w,h=m.RasterXSize,m.RasterYSize
    raster=gdal.GetDriverByName('GTiff').Create(str(out/'missing_geology_keys.tif'),w,h,1,gdal.GDT_UInt16,options=['TILED=YES','COMPRESS=DEFLATE','BIGTIFF=IF_SAFER'])
    raster.SetGeoTransform(m.GetGeoTransform());raster.SetSpatialRef(m.GetSpatialRef());raster.GetRasterBand(1).SetNoDataValue(0)
    gdal.RasterizeLayer(raster,[1],layer,options=['ATTRIBUTE=code'])
    hist=np.zeros(len(ids)+1,dtype=np.int64);total=0;gap=0
    for y in range(0,h,256):
        hh=min(256,h-y);inside=m.ReadAsArray(0,y,w,hh)==1
        z=e.ReadAsArray(0,y,w,hh);valid=np.isin(z,[1,2,3,4,5]);unknown=inside&~valid
        a=raster.ReadAsArray(0,y,w,hh);a[~unknown]=0
        hist+=np.bincount(a[unknown].astype(np.int64),minlength=len(ids)+1)
        raster.GetRasterBand(1).WriteArray(a,0,y);total+=int(inside.sum());gap+=int(unknown.sum())
    raster.FlushCache()
    rows=[]
    for k,i in ids.items():
        n=int(hist[i]);rows.append(dict(key_id=i,**dict(zip(FIELDS,k)),features=keys[k],missing_pixels=n,missing_km2=round(n*.0009,4),reason='ambiguous legacy mapping' if len(known[k])>1 else 'no exact legacy mapping',legacy_candidates=';'.join(map(str, sorted(known[k]))),approved_rating='',approval_reference=''))
    rows.sort(key=lambda r:(-r['missing_pixels'],r['key_id']))
    with open(out/'geology_review_queue.csv','w',encoding='utf-8-sig',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=list(rows[0]));wr.writeheader();wr.writerows(rows)
    audit=dict(status='classification review inventory only; no inferred ratings',study_pixels=total,missing_lithology_pixels=gap,unmatched_key_count=len(ids),keys_with_uncovered_study_pixels=sum(r['missing_pixels']>0 for r in rows),missing_pixels_attributed_to_keys=int(hist[1:].sum()),missing_pixels_without_mapped_unmatched_key=int(hist[0]),rasterization=stats,method='unmatched source polygons rasterized in input order; intersected with existing missing-class mask. Overlap resolved by raster order; not polygon area.')
    assert gap==int(hist.sum())
    (out/'gap_audit.json').write_text(json.dumps(audit,indent=2))
    print(json.dumps(audit,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ['geology','lookup','mask','existing','out']:p.add_argument('--'+k,required=True)
    run(**vars(p.parse_args()))
