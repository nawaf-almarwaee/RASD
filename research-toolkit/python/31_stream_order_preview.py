from osgeo import gdal,osr
import numpy as np,json
gdal.UseExceptions();osr.UseExceptions()
s=gdal.Warp('', 'intake/nwa/Stream_Order_1000.tif',format='MEM',dstSRS='EPSG:3857',xRes=250,yRes=250,resampleAlg='max',srcNodata=-2147483647,dstNodata=0,outputType=gdal.GDT_Byte)
a=s.ReadAsArray()
# map figure depicts 3–8, lower orders intentionally omitted from visualization
a[a<3]=0
m=gdal.GetDriverByName('MEM').Create('',s.RasterXSize,s.RasterYSize,1,gdal.GDT_Byte)
m.SetGeoTransform(s.GetGeoTransform());m.SetProjection(s.GetProjection())
b=m.GetRasterBand(1);b.WriteArray(a)
pal=gdal.ColorTable()
for i,c in {0:(0,0,0,0),3:(145,193,214,255),4:(55,160,91,255),5:(245,176,106,255),6:(224,88,29,255),7:(193,25,132,255),8:(80,27,135,255)}.items():pal.SetColorEntry(i,c)
b.SetRasterColorTable(pal);b.SetNoDataValue(0)
gdal.GetDriverByName('PNG').CreateCopy('intake/stream_order_250m.png',m)
gt=s.GetGeoTransform();src=osr.SpatialReference();src.ImportFromEPSG(3857);dst=osr.SpatialReference();dst.ImportFromEPSG(4326);dst.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);tr=osr.CoordinateTransformation(src,dst)
w,n,_=tr.TransformPoint(gt[0],gt[3]);e,south,_=tr.TransformPoint(gt[0]+gt[1]*s.RasterXSize,gt[3]+gt[5]*s.RasterYSize)
r={'bounds_lat_lon':[[south,w],[n,e]],'resolution_m':250,'crs':'EPSG:3857','resampling':'maximum source order per display cell; orders 1–2 hidden; not a scientific length or distance raster','counts':{int(k):int(v) for k,v in zip(*np.unique(a,return_counts=True))}}
open('intake/stream_order_preview.json','w').write(json.dumps(r,indent=2)+'\n')
print(r)
