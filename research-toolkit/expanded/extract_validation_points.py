"""Read reviewed evidence points directly from final-method raster inputs and
matching MCDA score rasters. No label generation, no silent imputation.
Output is gated: rejected points and duplicate cells block validation export.
Run with GDAL and numpy; spatial_validation.py consumes the accepted CSV."""
import argparse,csv,hashlib,json,math
from pathlib import Path
from collections import Counter
import numpy as np
from osgeo import gdal,osr
from production_mcda import validate_recipe,rate
from mcda12 import FACTORS
gdal.UseExceptions()
META=['sample_id','source_ref','evidence_type','evidence_reviewed','event_id','label','partition']
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
    return h.hexdigest()
def run(mask,manifest,recipe,maps,points,point_epsg,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    manifest,recipe,mask,points=map(Path,(manifest,recipe,mask,points))
    maps=Path(maps);r=json.loads(recipe.read_text());validate_recipe(r)
    man=json.loads(manifest.read_text());audit=json.loads((maps/'audit.json').read_text())
    if audit['recipe_sha256']!=sha(recipe) or audit['manifest_sha256']!=sha(manifest):raise ValueError('recipe or manifest differs from model production audit')
    m=gdal.Open(str(mask));srs=m.GetSpatialRef();gt=m.GetGeoTransform();w,h=m.RasterXSize,m.RasterYSize
    if srs.GetAuthorityCode(None)!='32637' or gt[1:]!=(30.,0.,gt[3],0.,-30.):raise ValueError('expected north-up 30 m UTM37N grid')
    sources={};datasets={}
    for k in FACTORS:
        v=man[k]
        if v.get('status')!='REVIEWED_FINAL_METHOD' or v.get('pilot',True) or not v.get('method_reference') or not v.get('native_resolution_m'):raise ValueError('factor not reviewed: '+k)
        sources[k]=manifest.parent/v['path']
    scorekeys=['score_'+str(v['id']) for v in r['model_recipes']]
    for k in scorekeys:sources[k]=maps/(k+'.tif')
    for k,p in sources.items():
        d=gdal.Open(str(p))
        if (d.RasterXSize,d.RasterYSize,d.GetGeoTransform())!=(w,h,gt) or not d.GetSpatialRef().IsSame(srs):raise ValueError('raster grid mismatch: '+k)
        datasets[k]=d
    s=osr.SpatialReference();s.ImportFromEPSG(int(point_epsg));s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);transform=osr.CoordinateTransformation(s,srs)
    with points.open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        if not set(META+['x','y']).issubset(reader.fieldnames or []):raise ValueError('point CSV missing required fields')
        rows=list(reader)
    if not rows:raise ValueError('no evidence records')
    idcounts=Counter(row['sample_id'] for row in rows);accepted=[];rejected=[];cells=Counter()
    def pixel(d,col,row):
        b=d.GetRasterBand(1);value=float(b.ReadAsArray(col,row,1,1)[0,0]);nd=b.GetNoDataValue()
        if not math.isfinite(value) or value==nd or b.GetMaskBand().ReadAsArray(col,row,1,1)[0,0]==0:raise ValueError('missing raster pixel')
        return value
    for item in rows:
        try:
            if any(not item[k].strip() for k in META) or item['evidence_reviewed']!='yes':raise ValueError('unreviewed or incomplete provenance')
            if idcounts[item['sample_id']]!=1:raise ValueError('duplicate sample ID')
            if item['label'] not in ('0','1') or item['partition'] not in ('train','test'):raise ValueError('invalid reviewed label/partition')
            x,y=float(item['x']),float(item['y'])
            if not all(map(math.isfinite,[x,y])):raise ValueError('invalid coordinate')
            if int(point_epsg)==4326 and not (-180<=x<=180 and -90<=y<=90):raise ValueError('invalid lon/lat')
            e,n,*_=transform.TransformPoint(x,y)
            if not all(map(math.isfinite,[e,n])):raise ValueError('coordinate transform failed')
            col=math.floor((e-gt[0])/30);row=math.floor((gt[3]-n)/30)
            if not (0<=col<w and 0<=row<h) or pixel(m,col,row)!=1:raise ValueError('outside study mask')
            record={k:item[k] for k in META};record.update(easting=e,northing=n,grid_col=col,grid_row=row)
            for k in FACTORS:
                try:
                    z=pixel(datasets[k],col,row);rating=int(rate(np.array([z]),np.array([True]),r['ratings_by_factor'][k])[0])
                    if not rating:raise ValueError('unmapped rating')
                except ValueError as ex:raise ValueError(k+': '+str(ex))
                record[k]=rating
            for k in scorekeys:
                try:record[k]=pixel(datasets[k],col,row)
                except ValueError as ex:raise ValueError(k+': '+str(ex))
            cells[(col,row)]+=1;accepted.append(record)
        except (ValueError,RuntimeError,OverflowError) as ex:rejected.append(dict(sample_id=item.get('sample_id',''),reason=str(ex)))
    unique=[]
    for item in accepted:
        if cells[(item['grid_col'],item['grid_row'])]>1:rejected.append(dict(sample_id=item['sample_id'],reason='duplicate actual study raster cell'))
        else:unique.append(item)
    status='READY_FOR_SPATIAL_VALIDATION' if not rejected else 'BLOCKED_REVIEW_REJECTED_POINTS'
    with (out/'rejected.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=['sample_id','reason']);writer.writeheader();writer.writerows(rejected)
    # Fail closed: do not emit a validator-ready partial subset.
    if not rejected:
        with (out/'reviewed_points.csv').open('w',newline='',encoding='utf-8') as f:
            writer=csv.DictWriter(f,fieldnames=META+['easting','northing','grid_col','grid_row']+list(FACTORS)+scorekeys);writer.writeheader();writer.writerows(unique)
    result=dict(status=status,source_points=len(rows),accepted_count=len(unique),rejected_count=len(rejected),point_epsg=int(point_epsg),input_sha256={'mask':sha(mask),'manifest':sha(manifest),'recipe':sha(recipe),'points':sha(points),'production_audit':sha(maps/'audit.json'),**{k:sha(p) for k,p in sources.items()}},note='Point labels and partitions preserved; no inferred absences; model accuracy not assessed here.')
    (out/'extraction_audit.json').write_text(json.dumps(result,indent=2))
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ['mask','manifest','recipe','maps','points','out']:p.add_argument('--'+k,required=True)
    p.add_argument('--point-epsg',type=int,required=True)
    r=run(**vars(p.parse_args()));print(r['status']);raise SystemExit(0 if r['status']=='READY_FOR_SPATIAL_VALIDATION' else 2)
