/**** RASD – WP5 Daily satellite / reanalysis rainfall at the 26 gauges (1981–2025)
 * Upload data/gauges.csv as a table asset (columns code, lat, lon) → set GAUGES below.
 * Exports one CSV per product: date, code, value (mm/day).  Products:
 *   CHIRPS v2 daily 0.05° (1981–) · ERA5-Land daily (1950–) · GPM IMERG V07 (2000-06–, aggregated to days, UTC)
 ****/
var SA = require('users/YOUR_USERNAME/RASD:00_study_area');
var GAUGES = ee.FeatureCollection('users/YOUR_USERNAME/RASD_gauges');     // <-- edit
var START = '1981-01-01', END = '2026-01-01';

function sample(col, band, scaleM, factor, name) {
  var fc = col.map(function(img) {
    var v = img.select(band).multiply(factor);
    return v.reduceRegions({collection: GAUGES, reducer: ee.Reducer.first(), scale: scaleM})
      .map(function(f) { return ee.Feature(null, {date: img.date().format('YYYY-MM-dd'), code: f.get('code'), value: f.get('first')}); });
  }).flatten();
  Export.table.toDrive({collection: fc, description: 'rain_' + name, folder: SA.folder, fileFormat: 'CSV', selectors: ['date', 'code', 'value']});
}
sample(ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY').filterDate(START, END), 'precipitation', 5566, 1, 'CHIRPS');
sample(ee.ImageCollection('ECMWF/ERA5_LAND/DAILY_AGGR').filterDate(START, END), 'total_precipitation_sum', 11132, 1000, 'ERA5Land'); // m → mm
// IMERG half-hourly (mm/hr) → daily totals (×0.5 h)
var imerg = ee.ImageCollection('NASA/GPM_L3/IMERG_V07').select('precipitation');
var days = ee.List.sequence(0, ee.Date(END).difference(ee.Date('2000-06-01'), 'day').subtract(1));
var imergDaily = ee.ImageCollection(days.map(function(i) {
  var d0 = ee.Date('2000-06-01').advance(i, 'day');
  return imerg.filterDate(d0, d0.advance(1, 'day')).sum().multiply(0.5).set('system:time_start', d0.millis());
}));
sample(imergDaily, 'precipitation', 11132, 1, 'IMERG');
// TIP: if an export times out, split START/END into 10-year blocks and run several times.
