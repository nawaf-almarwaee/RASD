from osgeo import ogr,osr,gdal
import numpy as np, pathlib, json, hashlib, collections
from pyproj import Geod
gdal.UseExceptions(); ogr.UseExceptions(); osr.UseExceptions()
p=pathlib.Path('intake')
def spatial(epsg):
 s=osr.SpatialReference();s.ImportFromEPSG(epsg);s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);return s
s4326=spatial(4326); s32637=spatial(32637); s6933=spatial(6933)
def read_union(path):
 ds=ogr.Open(str(path)); layer=ds.GetLayer(); s=layer.GetSpatialRef();s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);t=osr.CoordinateTransformation(s,s32637)
 multi=ogr.Geometry(ogr.wkbMultiPolygon); count=invalid=0; total=0; codes=collections.Counter()
 def add(g):
  if g.GetGeometryName()=='POLYGON':
   multi.AddGeometry(g)
  elif g.GetGeometryName() in ('MULTIPOLYGON','GEOMETRYCOLLECTION'):
   for i in range(g.GetGeometryCount()): add(g.GetGeometryRef(i))
 for f in layer:
  g=f.GetGeometryRef().Clone();count+=1
  if f.GetFieldIndex('gridcode')>=0:codes[f.GetField('gridcode')]+=1
  g.Transform(t)
  if not g.IsValid():invalid+=1;g=g.MakeValid()
  total+=g.GetArea();add(g)
 print('union start',path,count,invalid,flush=True)
 out=multi.UnionCascaded(); assert out is not None and out.IsValid()
 print('union done',path,out.GetArea()/1e6,flush=True)
 equal=out.Clone();equal.Transform(osr.CoordinateTransformation(s32637,s6933))
 return out,{'features':count,'invalid_after_projection':invalid,'gridcode_unique':len(codes),'sum_feature_area_km2_utm37n':round(total/1e6,3),'union_area_km2_utm37n':round(out.GetArea()/1e6,3),'union_area_km2_equal_area_6933':round(equal.GetArea()/1e6,3)}
new,bstat=read_union(p/'nwa/Basins.shp')
out=ogr.GetDriverByName('GPKG').CreateDataSource(str(p/'basin_union_derived.gpkg')); lyr=out.CreateLayer('basin_union',s32637,ogr.wkbMultiPolygon);f=ogr.Feature(lyr.GetLayerDefn());f.SetGeometry(ogr.ForceToMultiPolygon(new.Clone()));lyr.CreateFeature(f);out=None
result={'scope':'Incoming dataset audit; basin union is candidate analytical extent, not automatically official study boundary','basins':bstat}
oldpath=p/'previous/Study_Area_Corrected.shp'
if oldpath.exists():
 old,ostat=read_union(oldpath)
 inter=new.Intersection(old).GetArea()/1e6
 result['previous_boundary']={**ostat,'intersection_km2_utm37n':round(inter,3),'new_only_km2':round(new.GetArea()/1e6-inter,3),'old_only_km2':round(old.GetArea()/1e6-inter,3),'overlap_pct_of_new':round(100*inter/(new.GetArea()/1e6),4)}
def scan(path, expected):
 ds=gdal.Open(str(path));b=ds.GetRasterBand(1); counts=collections.Counter()
 for y in range(0,ds.RasterYSize,256):
  a=b.ReadAsArray(0,y,ds.RasterXSize,min(256,ds.RasterYSize-y))
  val,cnt=np.unique(a,return_counts=True);counts.update({int(k):int(v) for k,v in zip(val,cnt)})
 return {'size':[ds.RasterXSize,ds.RasterYSize],'geotransform':ds.GetGeoTransform(),'epsg':ds.GetSpatialRef().GetAuthorityCode(None),'nodata_metadata':b.GetNoDataValue(),'counts':dict(sorted(counts.items()))}
result['stream_order']=scan(p/'nwa/Stream_Order_1000.tif',range(1,9))
print('stream scan done',result['stream_order']['counts'],flush=True)
result['landcover_tiles']={x.name:scan(x,[10,20,30,40,50,60,70,80,90,95,100]) for x in sorted((p/'GEE_Exports').glob('*.tif'))}
total=collections.Counter()
for r in result['landcover_tiles'].values():total.update(r['counts'])
result['landcover_total_counts']=dict(sorted(total.items()))
# Compare valid surface coverage on equal 250m cell-centre UTM grid based on union.
e=new.GetEnvelope();res=250;x0=np.floor(e[0]/res)*res;y1=np.ceil(e[3]/res)*res;w=int(np.ceil((e[1]-x0)/res));h=int(np.ceil((y1-e[2])/res))
r=gdal.GetDriverByName('MEM').Create('',w,h,1,gdal.GDT_Byte);r.SetGeoTransform([x0,res,0,y1,0,-res]);r.SetProjection(s32637.ExportToWkt())
ds=ogr.Open(str(p/'basin_union_derived.gpkg'));gdal.RasterizeLayer(r,[1],ds.GetLayer(),burn_values=[1]);mask=r.ReadAsArray().astype(bool)
vrt=gdal.BuildVRT('',[str(x) for x in sorted((p/'GEE_Exports').glob('*.tif'))],options=gdal.BuildVRTOptions(srcNodata=0,VRTNodata=0))
lc=gdal.Warp('',vrt,format='MEM',dstSRS='EPSG:32637',outputBounds=(x0,y1-h*res,x0+w*res,y1),width=w,height=h,resampleAlg='near',srcNodata=0,dstNodata=0).ReadAsArray()
valid=np.isin(lc,[10,20,30,40,50,60,70,80,90,95,100]);result['landcover_union_preview_250m']={'inside_cells':int(mask.sum()),'valid_cells':int((mask&valid).sum()),'coverage_pct':round(100*(mask&valid).sum()/mask.sum(),4),'note':'nearest-neighbour diagnostic only; not full resolution coverage'}
result['source_archives_sha256']={x.name:hashlib.file_digest(x.open('rb'),'sha256').hexdigest() for x in sorted(pathlib.Path('upload').glob('*.zip'))}
(p/'audit.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='landcover_tiles'},indent=2))
