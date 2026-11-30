/**** RASD – WP1 Flood inventory from Sentinel-1 SAR (change detection + Otsu)
 * For each event: a "pre" composite (dry period before) and the first "post" acquisition(s) after the rain.
 * Water/wet surfaces lower VV/VH backscatter → strongly negative log-ratio (post − pre, dB).
 * Masks: permanent water (JRC GSW), slope > 5°, HAND > 15 m (MERIT Hydro), urban double-bounce zones flagged.
 * NOTE: Sentinel-1 starts Oct-2014 → Jeddah 2009 & 2011 must come from Landsat (script 02) and records.
 *       Revisit was 12 days in 2022–2024 (S1B lost) → flash floods may already have drained; record this
 *       as a limitation and complement with optical imagery, news photos and civil-defence reports.
 * OUTPUT: flood polygons (GeoJSON/SHP) + random points inside them (CSV) per event → Google Drive.
 ****/
var SA = require('users/YOUR_USERNAME/RASD:00_study_area');   // <-- path of script 00 in your repo
var aoi = SA.aoi;

// ---- Events: edit / add rows. Dates = day of the storm (local). Check each date against NCM/news first.
var EVENTS = [
  {id: 'JED_2022_11_24', date: '2022-11-24', preDays: 60, postDays: 12},
  {id: 'MAK_JED_2025_01_06', date: '2025-01-06', preDays: 60, postDays: 12},
  {id: 'JED_2025_12_07', date: '2025-12-07', preDays: 60, postDays: 12}
  // {id: 'XXX_2024_MM_DD', date: '2024-MM-DD', preDays: 60, postDays: 12},   // add the 2024 event(s)
];

var gsw = ee.Image('JRC/GSW1_4/GlobalSurfaceWater').select('occurrence').unmask(0);
var permWater = gsw.gt(50);
var dem = ee.ImageCollection('COPERNICUS/DEM/GLO30').select('DEM').mosaic().setDefaultProjection('EPSG:4326', null, 30);
var slope = ee.Terrain.slope(dem);
var hand = ee.Image('MERIT/Hydro/v1_0_1').select('hnd');
var urban = ee.ImageCollection('ESA/WorldCover/v200').first().eq(50);   // built-up class

function s1(start, end) {
  return ee.ImageCollection('COPERNICUS/S1_GRD')
    .filterBounds(aoi).filterDate(start, end)
    .filter(ee.Filter.eq('instrumentMode', 'IW'))
    .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VH'))
    .select(['VV', 'VH']);
}
function speckle(img) { return img.focalMedian(50, 'circle', 'meters').copyProperties(img, img.propertyNames()); }

// Otsu threshold on a histogram dictionary
function otsu(histogram) {
  var counts = ee.Array(ee.Dictionary(histogram).get('histogram'));
  var means = ee.Array(ee.Dictionary(histogram).get('bucketMeans'));
  var size = means.length().get([0]);
  var total = counts.reduce(ee.Reducer.sum(), [0]).get([0]);
  var sum = means.multiply(counts).reduce(ee.Reducer.sum(), [0]).get([0]);
  var mean = sum.divide(total);
  var indices = ee.List.sequence(1, size);
  var bss = indices.map(function(i) {
    var aCounts = counts.slice(0, 0, i);
    var aCount = aCounts.reduce(ee.Reducer.sum(), [0]).get([0]);
    var aMeans = means.slice(0, 0, i);
    var aMean = aMeans.multiply(aCounts).reduce(ee.Reducer.sum(), [0]).get([0]).divide(aCount);
    var bCount = total.subtract(aCount);
    var bMean = sum.subtract(aCount.multiply(aMean)).divide(bCount);
    return aCount.multiply(aMean.subtract(mean).pow(2)).add(bCount.multiply(bMean.subtract(mean).pow(2)));
  });
  return means.sort(bss).get([-1]);
}

EVENTS.forEach(function(ev) {
  var d = ee.Date(ev.date);
  var pre = s1(d.advance(-ev.preDays, 'day'), d.advance(-1, 'day')).map(speckle).median();
  var postCol = s1(d, d.advance(ev.postDays, 'day'));
  print(ev.id + ' – post images:', postCol.size(), postCol.aggregate_array('system:time_start').map(function(t){return ee.Date(t).format('YYYY-MM-dd HH:mm');}));
  var post = postCol.map(speckle).min();               // most "watery" post value
  var diff = post.select('VH').subtract(pre.select('VH')).rename('dVH');   // dB difference (data are in dB)
  var hist = diff.reduceRegion({reducer: ee.Reducer.histogram(255, 0.1), geometry: aoi, scale: 30, maxPixels: 1e10, bestEffort: true}).get('dVH');
  var thr = ee.Number(ee.Algorithms.If(hist, otsu(hist), -3));
  thr = thr.min(-2);                                    // never accept a threshold above −2 dB
  print(ev.id + ' – Otsu threshold (dB):', thr);
  var flood = diff.lt(thr)
    .and(permWater.not()).and(slope.lt(5)).and(hand.lt(15))
    .selfMask().rename('flood');
  // remove speckle: keep connected patches ≥ 10 pixels
  flood = flood.updateMask(flood.connectedPixelCount(50, true).gte(10));
  Map.addLayer(diff.clip(aoi), {min: -8, max: 4, palette: ['0000ff', 'ffffff', 'ff0000']}, ev.id + ' ΔVH', false);
  Map.addLayer(flood.clip(aoi), {palette: ['00ffff']}, ev.id + ' flood');
  Map.addLayer(urban.selfMask().clip(aoi), {palette: ['ff00ff']}, 'Urban (check manually – double bounce)', false);

  var polys = flood.clip(aoi).reduceToVectors({geometry: aoi, scale: 30, geometryType: 'polygon', eightConnected: true, maxPixels: 1e10, bestEffort: true})
    .map(function(f) { return f.set({event_id: ev.id, date: ev.date, source: 'Sentinel-1 GRD change detection (Otsu)', method: 'SAR', accuracy_m: 30}); });
  Export.table.toDrive({collection: polys, description: 'S1_flood_polygons_' + ev.id, folder: SA.folder, fileFormat: 'SHP'});
  var pts = ee.FeatureCollection.randomPoints({region: polys.geometry(), points: 100, seed: 1})
    .map(function(p) { var c = p.geometry().coordinates();
      return p.set({event_id: ev.id, date: ev.date, lon: c.get(0), lat: c.get(1), source: 'Sentinel-1 SAR', method: 'SAR', accuracy_m: 30, label: 1}); });
  Export.table.toDrive({collection: pts, description: 'S1_flood_points_' + ev.id, folder: SA.folder, fileFormat: 'CSV'});
});
Map.centerObject(aoi, 8);
