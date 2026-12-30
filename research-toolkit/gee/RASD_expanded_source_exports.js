// RASD source acquisition: candidate export only; no final FSI produced.
// Earth Engine Code Editor: Run, then start each export task in Tasks.
// Bounding rectangle is from the verified UTM 37N 30 m study mask audit,
// NOT a substitute for the actual polygon; clip to the private study_mask.tif later.
var xmin=459120, ymax=2636220, cols=18145, rows=19640, cell=30;
var xmax=xmin+cols*cell, ymin=ymax-rows*cell;
var crs='EPSG:32637';
var bbox=ee.Geometry.Rectangle([xmin,ymin,xmax,ymax],crs,false);
var buffer=bbox.buffer(10000); // includes context for local slope/density checks; not a drainage divide
var wc=ee.ImageCollection('ESA/WorldCover/v200').first().select('Map');
var merit=ee.Image('MERIT/Hydro/v1_0_1').select(['upa','hnd','dir','wat']);
Map.centerObject(bbox,6);
Map.addLayer(bbox,{},'Export bounds — not study polygon');
Map.addLayer(wc.clip(bbox),{},'WorldCover 2021 source',false);
print('WorldCover projection',wc.projection());
print('MERIT source projection',merit.select('upa').projection());
Export.image.toDrive({
  image:wc.unmask(255).toByte(),
  description:'RASD_WorldCover2021_expanded_30m_nearest_candidate',
  folder:'RASD_Expanded_Sources',region:bbox,crs:crs,
  crsTransform:[30,0,xmin,0,-30,ymax],maxPixels:1e10,
  fileDimensions:4096,fileFormat:'GeoTIFF',formatOptions:{cloudOptimized:true,noData:255}
});
// Retain the native geographic MERIT grid (3 arc-second). Never infer 30 m
// hydrologic detail from a 30 m resampling of this ~90 m source.
var native=merit.select('upa').projection().getInfo();
Export.image.toDrive({
  image:merit.toFloat().unmask(-9999),
  description:'RASD_MERIT_Hydro_native_source',
  folder:'RASD_Expanded_Sources',region:buffer,crs:native.crs,
  crsTransform:native.transform,maxPixels:1e10,fileDimensions:4096,
  fileFormat:'GeoTIFF',formatOptions:{cloudOptimized:true,noData:-9999}
});
// References and licensing: https://developers.google.com/earth-engine/datasets/catalog/ESA_WorldCover_v200
// https://developers.google.com/earth-engine/datasets/catalog/MERIT_Hydro_v1_0_1
// No external export task has been executed by this file alone.
