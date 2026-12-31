// ============================================================
// RASD 12 — EXPLORATORY candidate samples (not final-method 30 m data or verified flood labels)
// Supervisor target method (30 Dec 2026): 12 factors, 30 m, VIF<5, 5 weightings × 7 aggregations, AHP-GRA.
// This script does the Earth Engine part. It exports ONE table: every sample point with its 10 GEE factors
// (soil = FAO DSMW and lithology = SGS 1:250k are added in Python from the repo files → 12 factors).
//   Flood points: Sentinel-1 VH change detection (FFSM method, Usman et al. 2026) for
//     (a) 4 documented events and (b) the 3 wettest CHIRPS days 2017–2025 in each of 3 sub-regions
//     of the new area (north, east, south-east) — found automatically.
//   Background points: 15,000 UNLABELLED random locations + candidate S1 non-detections.
//   The simplified AOI, GLO30 DEM, 90 m MERIT and 1991–2020 rain differ from the supervisor target inputs.
//   S1 change threshold, same-orbit acquisitions and valid observation coverage must be reviewed.
//   No candidate may be used as a verified absence or event label before independent evidence review.
// Run: Code Editor → Tasks → RUN "RASD12_candidates_UNREVIEWED". Never train directly on this export.
// ============================================================
var aoi = ee.Geometry.MultiPolygon([[[[38.709,23.254],[38.638,23.506],[38.6,23.546],[38.685,23.635],[38.847,23.731],[38.983,23.78],[39.314,23.822],[40.207,23.832],[41.27,23.786],[41.614,23.734],[41.739,23.684],[41.742,23.655],[41.991,23.589],[42.238,23.611],[42.275,23.491],[42.335,23.443],[42.4,23.436],[42.41,23.283],[42.467,23.118],[42.714,23.073],[42.746,22.898],[42.865,22.898],[42.932,22.742],[43.236,22.689],[43.237,22.643],[43.161,22.623],[43.147,22.592],[43.227,22.498],[43.241,22.422],[43.315,22.432],[43.336,22.381],[43.378,22.356],[43.27,22.282],[43.332,22.203],[43.378,22.023],[43.464,22.001],[43.49,21.962],[43.496,21.79],[43.424,21.762],[43.469,21.717],[43.485,21.523],[43.667,21.405],[43.578,21.2],[43.569,21.125],[43.767,20.903],[43.83,20.723],[43.817,20.631],[43.716,20.412],[43.532,20.103],[43.308,19.841],[41.982,18.833],[41.422,18.498],[41.357,18.581],[41.294,18.583],[41.278,18.593],[41.283,18.598],[41.257,18.612],[41.205,18.717],[41.243,18.85],[41.19,18.86],[41.16,18.883],[41.149,18.939],[41.13,18.956],[41.144,18.973],[41.14,18.985],[41.167,19.04],[41.16,19.089],[41.098,19.104],[41.083,19.128],[41.072,19.12],[41.073,19.142],[41.04,19.196],[41.045,19.263],[41.012,19.32],[40.953,19.351],[40.963,19.497],[40.779,19.607],[40.802,19.599],[40.807,19.617],[40.794,19.733],[40.737,19.798],[40.727,19.792],[40.677,19.783],[40.649,19.793],[40.685,19.753],[40.649,19.763],[40.623,19.814],[40.587,19.829],[40.573,19.889],[40.536,19.904],[40.552,19.925],[40.539,19.967],[40.391,20.069],[40.286,20.1],[40.283,20.115],[40.274,20.117],[40.269,20.127],[40.263,20.13],[40.262,20.138],[40.25,20.151],[40.251,20.155],[40.249,20.156],[40.25,20.158],[40.231,20.158],[40.236,20.192],[40.169,20.191],[40.112,20.273],[40.064,20.288],[40.01,20.282],[39.991,20.253],[39.996,20.266],[39.992,20.264],[39.987,20.265],[39.975,20.281],[39.918,20.299],[39.913,20.289],[39.942,20.28],[39.954,20.267],[39.948,20.26],[39.731,20.392],[39.666,20.454],[39.653,20.514],[39.584,20.565],[39.587,20.583],[39.6,20.579],[39.618,20.557],[39.606,20.59],[39.581,20.585],[39.562,20.62],[39.533,20.641],[39.533,20.658],[39.523,20.666],[39.526,20.67],[39.514,20.686],[39.499,20.701],[39.486,20.727],[39.502,20.732],[39.498,20.764],[39.481,20.768],[39.483,20.773],[39.467,20.774],[39.46,20.789],[39.452,20.787],[39.459,20.763],[39.49,20.729],[39.456,20.745],[39.424,20.818],[39.455,20.799],[39.456,20.824],[39.422,20.821],[39.363,20.867],[39.371,20.902],[39.308,20.926],[39.271,20.98],[39.267,21.035],[39.19,21.102],[39.169,21.202],[39.15,21.189],[39.162,21.221],[39.103,21.309],[39.132,21.338],[39.125,21.342],[39.126,21.346],[39.126,21.349],[39.125,21.353],[39.128,21.359],[39.124,21.36],[39.136,21.365],[39.127,21.354],[39.129,21.345],[39.158,21.354],[39.169,21.363],[39.183,21.391],[39.19,21.412],[39.169,21.445],[39.154,21.431],[39.162,21.482],[39.154,21.469],[39.148,21.474],[39.152,21.475],[39.154,21.491],[39.177,21.481],[39.185,21.493],[39.159,21.499],[39.156,21.534],[39.141,21.535],[39.129,21.514],[39.134,21.526],[39.112,21.54],[39.115,21.544],[39.105,21.588],[39.1,21.662],[39.096,21.662],[39.098,21.664],[39.095,21.665],[39.098,21.667],[39.096,21.677],[39.089,21.701],[39.086,21.703],[39.095,21.706],[39.096,21.708],[39.097,21.715],[39.1,21.718],[39.114,21.72],[39.14,21.768],[39.161,21.778],[39.158,21.78],[39.132,21.765],[39.083,21.709],[39.085,21.711],[39.078,21.724],[39.072,21.732],[39.068,21.732],[39.069,21.735],[39.066,21.741],[39.061,21.744],[39.062,21.746],[39.052,21.756],[39.054,21.776],[39.051,21.78],[39.047,21.784],[39.045,21.784],[39.036,21.802],[39.038,21.805],[39.013,21.817],[39.019,21.824],[39.028,21.83],[39.025,21.834],[39.029,21.831],[39.039,21.838],[39.035,21.842],[39.02,21.831],[39.018,21.831],[39.019,21.829],[39.017,21.831],[39.012,21.82],[39.013,21.822],[39.01,21.826],[39.008,21.826],[39.008,21.823],[38.949,21.907],[38.947,21.924],[38.956,21.919],[38.968,21.918],[38.947,21.926],[38.958,21.932],[38.953,21.932],[38.953,21.942],[38.946,21.937],[38.943,21.94],[38.971,21.951],[38.965,21.967],[38.944,21.962],[38.93,22.012],[38.991,22.038],[38.973,22.027],[38.965,21.985],[38.971,21.979],[39.008,21.985],[39.019,22.009],[39.015,22.062],[39.053,22.062],[39.062,22.147],[39.053,22.153],[39.056,22.157],[39.056,22.161],[39.053,22.165],[39.036,22.098],[39.018,22.095],[39.041,22.203],[39.097,22.283],[39.104,22.304],[39.093,22.304],[39.092,22.327],[39.099,22.316],[39.108,22.337],[39.097,22.344],[39.095,22.335],[39.094,22.339],[39.089,22.341],[39.088,22.34],[39.09,22.35],[39.111,22.344],[39.143,22.407],[39.108,22.406],[39.123,22.379],[39.106,22.382],[39.096,22.36],[39.078,22.508],[39.113,22.526],[39.08,22.52],[39.079,22.58],[39.018,22.694],[38.991,22.722],[39.009,22.736],[39.003,22.744],[39.012,22.75],[39.012,22.76],[38.986,22.741],[38.942,22.812],[38.849,22.938],[38.888,22.923],[38.922,22.852],[38.958,22.842],[38.959,22.849],[38.973,22.861],[38.919,22.957],[38.831,22.998],[38.829,22.976],[38.79,23.028],[38.812,23.088],[38.791,23.175],[38.778,23.197],[38.78,23.184],[38.761,23.178],[38.709,23.254]]]]);
Map.centerObject(aoi, 7); Map.addLayer(aoi, {color: 'ffaa00'}, 'Expanded scope', true, 0.2);
var P30 = ee.Projection('EPSG:32637').atScale(30), P90 = ee.Projection('EPSG:32637').atScale(90);

// ---------- 10 factors computed in GEE (raw values, not ratings) ----------
var dem = ee.ImageCollection('COPERNICUS/DEM/GLO30').filterBounds(aoi).select('DEM').mosaic()
  .setDefaultProjection('EPSG:4326', null, 30).rename('elev');
var slope = ee.Terrain.slope(dem).rename('slope');
var curv = dem.convolve(ee.Kernel.fixed(3, 3, [[0, 1, 0], [1, -4, 1], [0, 1, 0]])).divide(900)
  .multiply(-100).rename('curv');                                   // ArcGIS-style curvature, 1/100 m
var mh = ee.Image('MERIT/Hydro/v1_0_1');
var upa = mh.select('upa');                                         // upstream area, km² (90 m)
var hand = mh.select('hnd').rename('hand');                         // Height Above Nearest Drainage, m
var tanb = ee.Terrain.slope(dem.reproject(P90)).multiply(Math.PI / 180).tan().max(0.001);
var twi = upa.multiply(1e6).divide(90).divide(tanb).log().rename('twi');
var streams = upa.gte(1);                                           // channels ≥ 1 km²
var major = upa.gte(500);                                           // major wadis ≥ 500 km²
var dist_stream = streams.selfMask().reproject(P90).fastDistanceTransform(256).sqrt().multiply(90).rename('dist_stream');
var dist_major = major.selfMask().reproject(P90).fastDistanceTransform(1024).sqrt().multiply(90).rename('dist_major');
// drainage density: share of channel pixels within 1 km × (0.09 km per pixel / 0.0081 km² per pixel) = km per km²
// (31 Dec fix: the first export returned 0 everywhere with reduceNeighborhood on the reprojected boolean)
var drain_dens = streams.unmask(0).toFloat().reproject(P90).focalMean(1000, 'circle', 'meters').reproject(P90)
  .multiply(0.09 / 0.0081).rename('drain_dens');
var rain = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY').filterDate('1991-01-01', '2021-01-01')
  .select('precipitation').sum().divide(30).rename('rain');         // mean annual mm
var lulc = ee.ImageCollection('ESA/WorldCover/v200').first().rename('lulc');
var F = ee.Image.cat([dem, slope, curv, twi, hand, dist_stream, dist_major, drain_dens, rain, lulc]).toFloat();
Map.addLayer(hand.clip(aoi), {min: 0, max: 60, palette: ['08306b', '4292c6', 'c6dbef', 'fff7bc', 'd95f0e']}, 'HAND (m)', false);
Map.addLayer(dist_major.clip(aoi), {min: 0, max: 20000, palette: ['c62828', 'fbc02d', 'e0f2f1']}, 'Distance to major wadis', false);

// ---------- Flood inventory (Sentinel-1) ----------
var nasadem = ee.Image('NASA/NASADEM_HGT/001').select('elevation');
var sl = ee.Terrain.slope(nasadem);
var permWater = ee.Image('JRC/GSW1_4/GlobalSurfaceWater').select('occurrence').gte(10).unmask(0);
var s1 = ee.ImageCollection('COPERNICUS/S1_GRD').filter(ee.Filter.eq('instrumentMode', 'IW'))
  .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VH')).select('VH');
var P250 = ee.Projection('EPSG:32637').atScale(250);
var DOC = ee.FeatureCollection([
  ee.Feature(ee.Geometry.Rectangle([40.05, 19.95, 40.95, 21.20]), {id: 'Lith_Nov2018a', date: '2018-11-03'}),
  ee.Feature(ee.Geometry.Rectangle([40.05, 19.95, 40.95, 21.20]), {id: 'Lith_Nov2018b', date: '2018-11-23'}),
  ee.Feature(ee.Geometry.Rectangle([39.10, 21.30, 39.50, 21.90]), {id: 'Jeddah_Nov2022', date: '2022-11-24'}),
  ee.Feature(ee.Geometry.Rectangle([40.00, 19.00, 41.60, 21.20]), {id: 'Coast_Aug2024', date: '2024-08-30'})]);
var SUB = [['North', [38.6, 22.9, 42.5, 23.9]], ['East', [41.8, 21.0, 43.9, 23.0]], ['SouthEast', [41.8, 18.4, 43.9, 21.0]]];
var chirps = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY').filterDate('2017-01-01', '2026-01-01').select('precipitation');
var AUTO = ee.FeatureCollection(SUB.map(function(s) {
  var box = ee.Geometry.Rectangle(s[1]).intersection(aoi, 1000);
  var days = chirps.map(function(im) {
    return ee.Feature(null, {r: im.reduceRegion(ee.Reducer.mean(), box, 5000).get('precipitation'), date: im.date().format('YYYY-MM-dd')}); });
  return days.filter(ee.Filter.notNull(['r'])).sort('r', false).limit(3).map(function(d) {
    return ee.Feature(box, {id: ee.String(s[0]).cat('_').cat(d.get('date')), date: d.get('date'), r: d.get('r')}); });
})).flatten();
print('Automatic events (wettest CHIRPS days):', AUTO.select(['id', 'r'], null, false));
var EVENTS = DOC.merge(AUTO);
function runEvent(e) {
  var roi = e.geometry(), d = ee.Date(e.get('date'));
  var b = s1.filterBounds(roi).filterDate(d.advance(-28, 'day'), d.advance(-3, 'day')).mean().focal_mean(50, 'circle', 'meters');
  var a = s1.filterBounds(roi).filterDate(d, d.advance(12, 'day')).min().focal_mean(50, 'circle', 'meters');
  var fl = a.divide(b).gt(1.25).and(a.lt(-18)).and(sl.lte(5)).and(permWater.not()).unmask(0).clip(roi);
  fl = fl.updateMask(fl.selfMask().connectedPixelCount(50, true).gte(8)).unmask(0).clip(roi);
  var f30 = fl.reproject({crs: 'EPSG:32637', scale: 30});
  var frac = f30.reduceResolution({reducer: ee.Reducer.mean(), maxPixels: 1024}).reproject(P250);
  var near = f30.fastDistanceTransform(64).sqrt().multiply(30).reproject(P250);
  var cls = ee.Image(0).where(frac.gte(0.25), 2).where(frac.eq(0).and(near.unmask(1e6).gt(1000)), 1)
    .updateMask(sl.lte(5).and(permWater.not()).reproject(P250)).selfMask().rename('cls').clip(roi);
  return cls.stratifiedSample({numPoints: 0, classBand: 'cls', region: roi, scale: 250, projection: P250,
      classValues: [1, 2], classPoints: [300, 400], seed: 42, geometries: true, tileScale: 8})
    .map(function(f) { return f.set({candidate_label: ee.Number(f.get('cls')).subtract(1), sample_kind: 'S1_CANDIDATE_UNREVIEWED', event: e.get('id')}); });
}
var s1pts = EVENTS.map(runEvent).flatten();
var bg = ee.FeatureCollection.randomPoints(aoi, 15000, 7).map(function(f) { return f.set({candidate_label: -1, sample_kind: 'UNLABELLED_BACKGROUND', event: 'random_background'}); });
var pts = s1pts.merge(bg).filterBounds(aoi);
var out = F.sampleRegions({collection: pts, properties: ['candidate_label', 'sample_kind', 'event'], scale: 30, projection: P30, tileScale: 8, geometries: true})
  .map(function(f) { var c = f.geometry().transform('EPSG:4326', 1).coordinates(); return f.set({lon: c.get(0), lat: c.get(1)}); });
print('Exploratory candidates only (-1 = unlabelled):', pts.aggregate_histogram('candidate_label'));
Export.table.toDrive({collection: out, description: 'RASD12_candidates_UNREVIEWED', folder: 'GEE_Exports', fileNamePrefix: 'RASD12_candidates_UNREVIEWED',
  fileFormat: 'CSV', selectors: ['lon', 'lat', 'candidate_label', 'sample_kind', 'event', 'elev', 'slope', 'curv', 'twi', 'hand', 'dist_stream',
  'dist_major', 'drain_dens', 'rain', 'lulc']});
