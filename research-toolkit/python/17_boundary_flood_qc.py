"""Read-only boundary and flood sample audit. Run with GDAL Python (osgeo)."""
import json, math, hashlib, collections
from pathlib import Path
from osgeo import ogr, osr

ROOT=Path(__file__).resolve().parents[2]
TOOL=ROOT/'research-toolkit'
COR=TOOL/'data/study_area_corrected/Study_Area_Corrected.shp'
OLD=TOOL/'data/RASD_boundary.shp'
PTS=ROOT/'data/web/flood_points_jed_2022.json'
NET=ROOT/'data/web/wadis.json'

def srs(epsg):
    s=osr.SpatialReference()
    s.ImportFromEPSG(epsg)
    s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    return s

def union(path,epsg):
    ds=ogr.Open(str(path)); assert ds,path
    layer=ds.GetLayer()
    src=layer.GetSpatialRef().Clone()
    src.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    tr=osr.CoordinateTransformation(src,srs(epsg))
    g=ogr.Geometry(ogr.wkbMultiPolygon)
    n=0
    for ft in layer:
        x=ft.GetGeometryRef().Clone()
        if not x.IsValid(): x=x.MakeValid()
        x.Transform(tr); n+=1
        if x.GetGeometryName()=='POLYGON': g.AddGeometry(x)
        elif x.GetGeometryName()=='MULTIPOLYGON':
            for j in range(x.GetGeometryCount()): g.AddGeometry(x.GetGeometryRef(j))
        else: raise ValueError('Unexpected geometry '+x.GetGeometryName())
    return g.UnionCascaded(),n

def km2(g): return round(g.GetArea()/1e6,3)
areas={}
for epsg in (32637,6933):
    c,n=union(COR,epsg); o,m=union(OLD,epsg)
    inter=c.Intersection(o); diff=c.SymmetricDifference(o)
    areas[str(epsg)]={'corrected_km2':km2(c),'computation_km2':km2(o),
        'intersection_km2':km2(inter),'corrected_only_km2':km2(c.Difference(o)),
        'computation_only_km2':km2(o.Difference(c)),
        'symmetric_difference_pct_of_corrected':round(100*diff.GetArea()/c.GetArea(),4),
        'corrected_features':n,'computation_features':m}
c,_=union(COR,32637); o,_=union(OLD,32637)
p=json.loads(PTS.read_text()); coords=p['pts']
assert all(len(q)==2 and -90<=q[0]<=90 and -180<=q[1]<=180 for q in coords)
tr=osr.CoordinateTransformation(srs(4326),srs(32637))
cells=collections.Counter(); projected=[]; in_c=0; in_o=0
for lat,lon in coords:
    x,y,_=tr.TransformPoint(lon,lat); projected.append((x,y))
    q=ogr.Geometry(ogr.wkbPoint); q.AddPoint_2D(x,y)
    in_c+=int(c.Intersects(q)); in_o+=int(o.Intersects(q))
    cells[(math.floor(x/2000),math.floor(y/2000))]+=1
nearest=[min(math.hypot(x-u,y-v) for j,(u,v) in enumerate(projected) if j!=i) for i,(x,y) in enumerate(projected)]
net=json.loads(NET.read_text()); features=net['features']
classes=collections.Counter(str(ft['properties'].get('c')) for ft in features)
report={'scientific_release':False,'source_hashes':{str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in (COR,OLD,PTS,NET)},'boundary':areas,
        'flood_sample':{'event':p['event'],'image_date':p['image_date'],'count':len(coords),'unique_coordinates':len(set(map(tuple,coords))),'inside_corrected':in_c,'inside_computation':in_o,'occupied_2km_blocks':len(cells),'largest_block_count':max(cells.values()),'min_nearest_m':round(min(nearest),2),'median_nearest_m':round(sorted(nearest)[len(nearest)//2],2),'independent_events':1,'negative_labels':0,'independent_regional_validation_eligible':False,'limitations':'Source-reported Sentinel-2 MNDWI positive candidates in one coastal event; water/sabkha and pre-event imagery checks required. Spatial blocks are descriptive, not independent events.'},
        'wadi_network':{'reaches':len(features),'systems':len(net['systems']),'fsi_class_counts':dict(classes),'source':net['source']},
        'limits':'Geometry and input QC only; no modifications to original sources, factors, weights or FSI. Area changes require documented grid alignment and scientific validation.'}
print(json.dumps(report,indent=2,ensure_ascii=False))
