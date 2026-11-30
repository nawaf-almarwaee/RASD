/**** RASD – 00 Study area (run first)
 * 1. In the GEE Code Editor: Assets ▸ NEW ▸ Shape files ▸ upload the FINAL study-area boundary
 *    (zip with .shp/.shx/.dbf/.prj) and name it  RASD_boundary .
 * 2. Replace the asset path below with yours, then run. Every other script imports this file.
 ****/
var BOUNDARY = ee.FeatureCollection('users/YOUR_USERNAME/RASD_boundary');   // <-- edit
exports.aoi = BOUNDARY.geometry().dissolve();
exports.crs = 'EPSG:32637';      // UTM zone 37N – common projection for all layers
exports.scale = 30;              // metres – common resolution
exports.folder = 'RASD_GEE';     // Google Drive folder for exports
Map.centerObject(BOUNDARY, 7);
Map.addLayer(BOUNDARY, {color: 'red'}, 'Study area');
print('Area (km²):', exports.aoi.area(100).divide(1e6));
