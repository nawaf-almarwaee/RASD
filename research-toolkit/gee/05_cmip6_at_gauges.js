/**** RASD – WP7 NEX-GDDP-CMIP6 daily precipitation at the gauges (0.25°, already bias-corrected by NASA (BCSD))
 * Historical 1985–2014 + SSP2-4.5 and SSP5-8.5 for 2041–2070 and 2071–2100.
 * Then run python/07_cmip6_design_storms.py (additional quantile mapping to the gauges + GEV design storms).
 ****/
var SA = require('users/YOUR_USERNAME/RASD:00_study_area');
var GAUGES = ee.FeatureCollection('users/YOUR_USERNAME/RASD_gauges');     // <-- edit
var MODELS = ['ACCESS-CM2', 'CNRM-ESM2-1', 'EC-Earth3', 'GFDL-ESM4', 'INM-CM5-0', 'IPSL-CM6A-LR', 'MIROC6', 'MPI-ESM1-2-HR', 'MRI-ESM2-0', 'NorESM2-MM'];
var RUNS = [
  {scen: 'historical', start: '1985-01-01', end: '2015-01-01'},
  {scen: 'ssp245', start: '2041-01-01', end: '2071-01-01'},
  {scen: 'ssp585', start: '2041-01-01', end: '2071-01-01'},
  {scen: 'ssp245', start: '2071-01-01', end: '2101-01-01'},
  {scen: 'ssp585', start: '2071-01-01', end: '2101-01-01'}
];
MODELS.forEach(function(m) {
  RUNS.forEach(function(r) {
    var col = ee.ImageCollection('NASA/GDDP-CMIP6').filter(ee.Filter.eq('model', m)).filter(ee.Filter.eq('scenario', r.scen))
      .filterDate(r.start, r.end).select('pr');
    var fc = col.map(function(img) {
      return img.multiply(86400).reduceRegions({collection: GAUGES, reducer: ee.Reducer.first(), scale: 27830})   // kg m-2 s-1 → mm/day
        .map(function(f) { return ee.Feature(null, {date: img.date().format('YYYY-MM-dd'), code: f.get('code'), pr: f.get('first')}); });
    }).flatten();
    Export.table.toDrive({collection: fc, description: 'cmip6_' + m + '_' + r.scen + '_' + r.start.slice(0, 4), folder: SA.folder, fileFormat: 'CSV', selectors: ['date', 'code', 'pr']});
  });
});
print('Exports queued:', MODELS.length * RUNS.length, '– open the Tasks tab and press RUN on each (or use the "Run all" browser snippet).');
