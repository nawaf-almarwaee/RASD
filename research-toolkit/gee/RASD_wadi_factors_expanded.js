// RASD — wadi hazard factors for the expanded study scope (202,593 km²), 31 Dec 2026
// Computes the same 8 terrain/rain/land-cover factors and rating breaks as the RASD FSI (03_reclassify.py,
// data/geolab/manifest.json) on every HydroSHEDS reach, and exports the mean rating per reach.
// Soil (FAO DSMW) and lithology (SGS 1:250k) are added afterwards in Python from the repo files.
// Run: paste in code.earthengine.google.com → Run → Tasks → RUN "RASD_wadi_factors_expanded".
var aoi = ee.Geometry.Rectangle([38.55, 18.45, 43.9, 23.9]);  // bounding box of the expanded scope; reaches are joined by REACH_ID
var rivers = ee.FeatureCollection('WWF/HydroSHEDS/v1/FreeFlowingRivers').filterBounds(aoi);
var prj = ee.Projection('EPSG:32637').atScale(90);
var dem = ee.ImageCollection('COPERNICUS/DEM/GLO30').filterBounds(aoi).select('DEM').mosaic()
  .setDefaultProjection('EPSG:4326', null, 30).reduceResolution(ee.Reducer.mean(), true, 1024).reproject(prj).rename('elev');
function cls(img, br, dir) {  // 1..5 low→high value; dir -1 reverses (same as np.digitize + 6-cls)
  var c = ee.Image(1).add(img.gte(br[0])).add(img.gte(br[1])).add(img.gte(br[2])).add(img.gte(br[3]));
  return (dir > 0 ? c : ee.Image(6).subtract(c)).updateMask(img.mask());
}
var slope = ee.Terrain.slope(dem);
var upa = ee.Image('MERIT/Hydro/v1_0_1').select('upa').reproject(prj);           // km²
var tanb = slope.multiply(Math.PI / 180).tan().max(0.001);
var twi = upa.multiply(1e6).divide(90).divide(tanb).log();
var lap = dem.convolve(ee.Kernel.fixed(3, 3, [[0, 1, 0], [1, -4, 1], [0, 1, 0]])).divide(90 * 90);
var curv = lap.multiply(-100);                                                       // ArcGIS-style, 1/100 m
var streams = upa.gte(1).selfMask();                                                 // channels ≥ 1 km²
var dist = streams.unmask(0).fastDistanceTransform(64).sqrt().multiply(90);
var dd = streams.unmask(0).reduceNeighborhood(ee.Reducer.sum(), ee.Kernel.circle(1000, 'meters'))
  .multiply(0.09).divide(Math.PI);                                                   // km of channel per km²
var rain = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY').filterDate('1991-01-01', '2021-01-01')
  .select('precipitation').sum().divide(30);
var wc = ee.ImageCollection('ESA/WorldCover/v200').first()
  .remap([10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 100], [1, 2, 2, 3, 5, 4, 1, 5, 5, 3, 2]);
var R = ee.Image.cat([
  cls(dem, [286.40, 716.11, 1133.59, 1589.94], -1).rename('r_elev'),
  cls(slope, [2, 5, 10, 20], -1).rename('r_slope'),
  cls(dist, [100, 250, 500, 1000], -1).rename('r_dist_stream'),
  cls(dd, [0.643, 1.720, 5.004, 11.558], 1).rename('r_drain_dens'),
  cls(rain, [74.08, 98.73, 121.11, 152.71], 1).rename('r_rain'),
  cls(twi, [7.942, 10.332, 12.725, 16.101], 1).rename('r_twi'),
  wc.rename('r_lulc'),
  cls(curv, [-0.5, -0.05, 0.05, 0.5], -1).rename('r_curv')
]).toFloat();
Map.centerObject(aoi, 7);
Map.addLayer(R.select('r_slope'), {min: 1, max: 5, palette: ['2e7d32', 'c0ca33', 'fbc02d', 'ef6c00', 'c62828']}, 'Slope rating');
var out = R.reduceRegions({collection: rivers.select(['REACH_ID']), reducer: ee.Reducer.mean(), crs: 'EPSG:32637', scale: 90, tileScale: 4});
print('Reaches:', rivers.size());
Export.table.toDrive({collection: out, description: 'RASD_wadi_factors_expanded', folder: 'GEE_Exports',
  fileNamePrefix: 'RASD_wadi_factors_expanded', fileFormat: 'CSV',
  selectors: ['REACH_ID', 'r_elev', 'r_slope', 'r_dist_stream', 'r_drain_dens', 'r_rain', 'r_twi', 'r_lulc', 'r_curv']});
