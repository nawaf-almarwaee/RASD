# GIS validation intake — 2026-12-23

User approval authorizes ingest and experimental processing. This is not scientific approval of the spatial FSI or operational flood alerts. No main branch changes. The existing data script, AHP weights, thresholds, and calculation engines are unchanged.

## Reproduce
Keep the six provided original files in a local private directory. Use Python with GDAL and NumPy. From repo root:

```bash
python research-toolkit/python/13_gis_validation.py --inputs /path/to/private/extracted --boundary research-toolkit/data/RASD_boundary.shp --inventory data/historical-floods/inventory.json --out /path/to/new/output
python tests/gis-validation.py
node tests/gis-gate.cjs
node tests/research-regression.cjs
node tests/ui-regression.cjs
```

Output: a GeoTIFF slope in degrees (native WGS84 grid, masked to existing boundary; Horn 3×3 with ellipsoidal metric row spacing) plus validation.json. The source and 749 MiB derivative remain private; do not distribute raw or derived rasters until source licensing is verified. The output area is provisional, not an approved 30 m projected factor stack. The JSON reports file fingerprints and measured counts; no flood event coordinates are invented.

## Measured results
- Existing two valid repository polygons: equal-area union 151,076.957 km² versus about 202,600 km² stated in the flood report for Study_Area_Corrected.shp. Difference ~51,523 km². Corrected shapefile not located by exact-name search; no claim of boundary equivalence. Both raster extents contain current polygons; 5,269/5,269 CHIRPS and 181,362,333/181,362,333 DEM cell centres have finite values inside them.
- CHIRPS grids are identical cell-for-cell including NaN, CRS and affine transform. Treat as one candidate rainfall input; derivation/annual period cannot be proven from filenames. Need original export workflow or independent interannual variability raster if intended.
- Slope min 0°, max 78.025°, mean 5.0863° (cell arithmetic). 181,362,333 valid inside cells; thresholds 2/5/10/20° are the existing slope bins, only counted, not a new multi-factor score. No resampling of CHIRPS to pretend fine-scale observations.
- Historical inventory: 36 records, zero explicit incident lat/lon fields, no independent verified non-flood negatives. Retain as descriptive evidence; no AUC or alert verification metrics inferred. The existing WLC manual single-cell arithmetic is tested on complete ten-factor examples and incomplete/invalid inputs are rejected. No spatial FSI calculated with missing factors.
- Tests passed: four synthetic slope/metric cases, GIS gate including WLC and preserved data hash, existing UI and research regressions. Full browser runtime not available (Chromium executable missing); no end-to-end live forecast/map claim.

## Release blockers
Supply corrected boundary components (.shp/.shx/.dbf/.prj or GeoJSON), document rainfall derivation and licensing, align ten independently justified classified layers and validate with verified independent flood/non-flood samples. Preserve published results until those checks and end-to-end browser validation pass.
