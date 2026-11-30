/**** RASD – WP2 Conditioning factors at 30 m, UTM 37N (exports GeoTIFFs to Google Drive)
 * DEM: Copernicus GLO-30 (default) or FABDEM (forest/building-removed – better in Jeddah/Makkah urban areas).
 * Hydrological derivatives (flow accumulation, TWI, SPI, streams, drainage density, distance to wadis)
 * are computed afterwards in Python with WhiteboxTools on a hydrologically conditioned DEM
 * (python/02_factors_whitebox.py) – GEE has no 30 m flow routing.
 ****/
var SA = require('users/YOUR_USERNAME/RASD:00_study_area');
var aoi = SA.aoi, crs = SA.crs, scale = SA.scale, folder = SA.folder;
var USE_FABDEM = false;
var dem = USE_FABDEM
  ? ee.ImageCollection('projects/sat-io/open-datasets/FABDEM').filterBounds(aoi).mosaic().rename('elev')
  : ee.ImageCollection('COPERNICUS/DEM/GLO30').filterBounds(aoi).select('DEM').mosaic().rename('elev');
dem = dem.setDefaultProjection('EPSG:4326', null, 30).clip(aoi);
var slope = ee.Terrain.slope(dem).rename('slope');

// Land cover (ESA WorldCover 2021, 10 m → mode to 30 m)
var lulc = ee.ImageCollection('ESA/WorldCover/v200').first().rename('lulc').clip(aoi);
// Soil texture fractions 0–5 cm (SoilGrids 250 m, g/kg) → USDA texture / hydrologic group done in Python
var clay = ee.Image('projects/soilgrids-isric/clay_mean').select('clay_0-5cm_mean').rename('clay');
var sand = ee.Image('projects/soilgrids-isric/sand_mean').select('sand_0-5cm_mean').rename('sand');
// NDVI (Sentinel-2 median of the last 3 years) and built-up fraction (GHSL 2020)
var ndvi = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED').filterBounds(aoi).filterDate('2023-01-01', '2026-01-01')
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20)).median().normalizedDifference(['B8', 'B4']).rename('ndvi').clip(aoi);
var built = ee.Image('JRC/GHSL/P2023A/GHS_BUILT_S/2020').select('built_surface').rename('built').clip(aoi);
// Rainfall factor: CHIRPS mean annual precipitation 1991–2020 (0.05°) – alternative to the gauge IDW map
var chirps = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY').filterDate('1991-01-01', '2021-01-01').select('precipitation')
  .sum().divide(30).rename('rain_chirps').clip(aoi);
// Max 1-day rainfall climatology (mean of annual maxima, CHIRPS) – an intensity-based rainfall factor
var years = ee.List.sequence(1991, 2020);
var amax = ee.ImageCollection(years.map(function(y) {
  return ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY').filterDate(ee.Date.fromYMD(y, 1, 1), ee.Date.fromYMD(ee.Number(y).add(1), 1, 1)).select('precipitation').max(); }))
  .mean().rename('rx1day_chirps').clip(aoi);

var out = {elev: dem, slope: slope, lulc: lulc, clay: clay.clip(aoi), sand: sand.clip(aoi), ndvi: ndvi, built: built, rain_chirps: chirps, rx1day_chirps: amax};
Object.keys(out).forEach(function(k) {
  var img = out[k];
  if (k === 'lulc') img = img.reduceResolution({reducer: ee.Reducer.mode(), maxPixels: 64});
  Export.image.toDrive({image: img.toFloat(), description: 'factor_' + k, folder: folder, region: aoi, scale: scale, crs: crs, maxPixels: 1e13, fileFormat: 'GeoTIFF'});
});
Map.addLayer(dem, {min: 0, max: 2500, palette: ['006837', 'fee08b', 'a50026', 'ffffff']}, 'DEM');
Map.addLayer(slope, {min: 0, max: 40}, 'Slope', false);
Map.centerObject(aoi, 8);
// Lithology: digitise/convert the SGS 1:250 000 geological maps in QGIS and rasterise with python/02_factors_whitebox.py
