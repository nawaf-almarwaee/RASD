# RASD reference database, version 3.0 (30 December 2026)

Single source for the manuscript, the platform and the presentation. Research result, not an operational flood warning.

| File | Content |
|---|---|
| rasd_reference.json | Study area, factors, scores (1-5), pairwise matrix, weights of five methods, class limits and class areas of eleven models, AUC, flood / non-flood points, hazard, risk, towns, land cover change |
| overlays.json | Bounds and legends of the WebP layers for Leaflet `L.imageOverlay` |
| fsi_ahp_gra.webp | Retained susceptibility map (AHP-GRA), 5 classes |
| hazard_100yr.webp, risk.webp | Hazard for the 100-year daily rainfall; risk to built-up and cultivated land |
| agreement_11_models.webp | Number of models (0-11) giving a high or very high class |
| landcover_esri_2021.webp, landcover_esri_2025.webp | Esri / Impact Observatory land cover |
| study_area_202393.geojson, main_basins.geojson, wadis.json | Vector layers; wadis carry the class and the grade of the retained map |

## Calculation

- Scores: twelve factors, 1 to 5, 5 = more favourable to flooding (water accumulation). Limits in `ahp.ratings`.
- AHP: row mean of the normalised matrix; CR = 0.009. Elevation shared 70/30 with HAND; distance to wadis shared 50/50 with distance to large wadis.
- Susceptibility: G = sum( w * 2 / ((5 - S) + 2) ), natural breaks.
- Runoff: Q = (P - 0.2 Sr)^2 / (P + 0.8 Sr), Sr = 25400/CN - 254, P = 100-year daily rainfall (GEV, 26 gauges).
- Hazard: HI = sqrt( S(G) * S(Q) ), S = rescaling from 1 to 5 between the 1st and 99th percentiles. Relative index, not a water depth.
- Risk: hazard class x exposure (2 cropland; 3, 4, 5 built-up by density). Uniform vulnerability.
- Agreement: count of the models giving class 4 or 5. It measures stability, not accuracy.

WebP layers are reduced display images (1893 × 2047 pixels); original model resolution is 30 m. The 30 m GeoTIFF files are distributed separately.

## Release verification
The reference reports 202,393 km²; the tabulated AHP–GRA class areas sum to 202,596 km². Both figures are retained as reported pending reconciliation of area calculation and raster mask. Original 30 m rasters and sample-level training records were not independently reproduced in this web release.
