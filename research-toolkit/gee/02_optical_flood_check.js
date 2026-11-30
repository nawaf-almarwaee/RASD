/**** RASD – WP1 Optical check of flood extents (Sentinel-2 after 2017, Landsat 5/7 for 2009 & 2011)
 * MNDWI = (Green − SWIR1)/(Green + SWIR1). Water/wet ground → MNDWI > 0 (tune 0 to 0.2).
 * Use it to confirm SAR polygons and to digitise flood marks for 2009/2011 (then add points manually
 * with the Geometry tools and export). Clouds often cover the storm day – use the first clear scene.
 ****/
var SA = require('users/YOUR_USERNAME/RASD:00_study_area');
var aoi = SA.aoi;
var EVENTS = [
  {id: 'JED_2009_11_25', date: '2009-11-25', sensor: 'L5'},
  {id: 'JED_2011_01_26', date: '2011-01-26', sensor: 'L5'},
  {id: 'JED_2022_11_24', date: '2022-11-24', sensor: 'S2'},
  {id: 'JED_2025_12_07', date: '2025-12-07', sensor: 'S2'}
];
function l5(start, end) {
  return ee.ImageCollection('LANDSAT/LT05/C02/T1_L2').merge(ee.ImageCollection('LANDSAT/LE07/C02/T1_L2'))
    .filterBounds(aoi).filterDate(start, end).filter(ee.Filter.lt('CLOUD_COVER', 40))
    .map(function(i) { var sr = i.select(['SR_B2', 'SR_B5']).multiply(0.0000275).add(-0.2);
      return sr.normalizedDifference(['SR_B2', 'SR_B5']).rename('MNDWI').copyProperties(i, ['system:time_start']); });
}
function s2(start, end) {
  return ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED').filterBounds(aoi).filterDate(start, end)
    .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 40))
    .map(function(i) { return i.normalizedDifference(['B3', 'B11']).rename('MNDWI').copyProperties(i, ['system:time_start']); });
}
EVENTS.forEach(function(ev) {
  var d = ee.Date(ev.date), f = ev.sensor === 'S2' ? s2 : l5;
  var pre = f(d.advance(-60, 'day'), d.advance(-1, 'day')).median();
  var post = f(d, d.advance(10, 'day')).max();
  var wet = post.subtract(pre).gt(0.15).and(post.gt(0)).selfMask();
  Map.addLayer(post.clip(aoi), {min: -0.5, max: 0.5, palette: ['brown', 'white', 'blue']}, ev.id + ' MNDWI post', false);
  Map.addLayer(wet.clip(aoi), {palette: ['00ffff']}, ev.id + ' new water/wet');
  Export.image.toDrive({image: wet.unmask(0).toByte().clip(aoi), description: 'Optical_wet_' + ev.id, folder: SA.folder, region: aoi, scale: 30, crs: SA.crs, maxPixels: 1e13});
});
Map.centerObject(aoi, 8);
