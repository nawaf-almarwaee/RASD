"""ESA WorldCover 2021 v200 pilot intake. No scientific approval is implied.
Run with GDAL Python: --tiles path/to/downloads --reference factors/elev.tif
--out path/to/output [--warped precomputed-mode-warp.tif].
Reference elevation finite mask is the existing pilot boundary; no corrected geometry.
"""
import argparse, hashlib, json
from pathlib import Path
from osgeo import gdal, osr
import numpy as np
gdal.UseExceptions()
CLASSES={10:"Tree cover",20:"Shrubland",30:"Grassland",40:"Cropland",50:"Built-up",60:"Bare/sparse vegetation",70:"Snow and ice",80:"Permanent water",90:"Herbaceous wetland",95:"Mangroves",100:"Moss and lichen"}
RATINGS={10:1,20:2,30:2,40:3,50:5,60:4,70:1,80:5,90:5,95:3,100:2}
BASE="https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/"
def sha(p):
    h=hashlib.sha256()
    with open(p,"rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()
def run():
    p=argparse.ArgumentParser();p.add_argument("--tiles",type=Path,required=True);p.add_argument("--reference",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--warped",type=Path);a=p.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    files=sorted(a.tiles.glob("*.tif"));assert files
    tiles=[]
    for f in files:
        d=gdal.Open(str(f));assert d.RasterXSize==36000 and d.RasterYSize==36000
        assert d.GetMetadataItem("algorithm_version")=="V2.0.0"
        name=f.stem if len(f.stem)==7 else f.stem.split("_")[-2]
        tiles.append(dict(tile=name,url=BASE+"ESA_WorldCover_10m_2021_v200_"+name+"_Map.tif" if len(name)==7 else BASE+"ESA_WorldCover_10m_2021_v200_"+f.stem+"_Map.tif",sha256=sha(f),bytes=f.stat().st_size))
    ref=gdal.Open(str(a.reference));gt=ref.GetGeoTransform();w,h=ref.RasterXSize,ref.RasterYSize
    if a.warped is None:
        vrt=gdal.BuildVRT(str(a.out/"worldcover.vrt"),[str(f) for f in files],srcNodata=0,VRTNodata=0);vrt=None
        wp=a.out/"lulc90_full.tif"
        ds=gdal.Warp(str(wp),str(a.out/"worldcover.vrt"),dstSRS=ref.GetProjection(),outputBounds=(gt[0],gt[3]+h*gt[5],gt[0]+w*gt[1],gt[3]),width=w,height=h,resampleAlg="mode",overviewLevel="NONE",srcNodata=0,dstNodata=0,outputType=gdal.GDT_Byte,creationOptions=["COMPRESS=LZW","TILED=YES"],warpMemoryLimit=256,multithread=True,warpOptions=["NUM_THREADS=2"]);ds=None
    else: wp=a.warped
    d=gdal.Open(str(wp));assert (w,h)==(d.RasterXSize,d.RasterYSize) and np.allclose(gt,d.GetGeoTransform(),atol=1e-8,rtol=0)
    assert osr.SpatialReference(wkt=ref.GetProjection()).IsSame(osr.SpatialReference(wkt=d.GetProjection()))
    inside=np.isfinite(ref.ReadAsArray());v=d.ReadAsArray();v[~inside]=0
    counts={int(k):int(n) for k,n in zip(*np.unique(v[inside],return_counts=True))}
    assert set(counts)<=set(CLASSES)|{0},counts
    path=a.out/"lulc.tif";o=gdal.GetDriverByName("GTiff").Create(str(path),w,h,1,gdal.GDT_Byte,options=["COMPRESS=LZW","TILED=YES"]);o.SetGeoTransform(gt);o.SetProjection(ref.GetProjection());o.GetRasterBand(1).SetNoDataValue(0);o.GetRasterBand(1).WriteArray(v);o.SetMetadataItem("SOURCE","ESA WorldCover 2021 v200; native source pixels, categorical mode; provisional existing boundary");o=None
    n=int(inside.sum());valid=n-counts.get(0,0)
    report=dict(status="provisional categorical factor; not final FSI",source="ESA WorldCover 2021 v200",doi="10.5281/zenodo.7254221",license="CC BY 4.0",attribution="ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium",tiles=tiles,output=dict(width=w,height=h,geotransform=gt,epsg=32637,resolution_m=90,source_resolution_nominal_m=10,aggregation="mode, native resolution, no overview",inside_cells=n,valid_cells=valid,coverage_pct=100*valid/n,missing_cells=n-valid,sha256=sha(path)),classes=[dict(code=k,label=CLASSES[k],existing_rating=RATINGS[k],cells=counts.get(k,0),area_km2=counts.get(k,0)*0.0081) for k in CLASSES],limits=["Existing repository boundary, not corrected shapefile", "2021 snapshot not an event-time map", "Ratings inherited from 03_reclassify.py, not independently calibrated","No FSI recomputation or publication"])
    (a.out/"worldcover_validation.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n");print(json.dumps(report["output"],indent=2))
if __name__=="__main__":run()
