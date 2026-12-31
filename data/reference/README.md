# RASD reference database, version 3.0 (30 December 2026)

Single source for the manuscript, the platform and the presentation. Research result, not an operational flood warning.

| File | Content |
|---|---|
| rasd_reference.json | Study area, factors, scores (1-5), pairwise matrix, weights of five methods, class limits and class areas of eleven models, AUC, flood / non-flood points, hazard, risk, towns, land cover change |
| overlays.json | Bounds and legends of the WebP layers for Leaflet `L.imageOverlay` |
| fsi_ahp_gra.webp | Retained susceptibility map (AHP-GRA), 5 classes |
| hazard_100yr.webp, risk.webp | Hazard for the 100-year daily rainfall; risk to built-up and cultivated land |
| agreement_11_models.webp | Number of models (0-11) giving a high or very high class |
| landcover_landsat_1990, 2000, 2010, 2022.webp | Land cover from Landsat (GLC_FCS30D, Zhang et al., 2024) |
| landcover_esri_2017, 2021, 2025.webp | Esri / Impact Observatory land cover |
| layers/ | Ten other models, scores of the twelve factors, base data; names, bounds and legends in layers.json |
| vector/ | Overlays of the map (generalised for display) |
| tables.json, figures.json, figures/ | Tables and figures of the manuscript |
| ../downloads/ | GeoTIFF, GeoPackage and Excel files; list in catalogue.json |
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

## Areas
202,393 km² is the area of the study limit on the WGS 84 ellipsoid. The class areas add up to 202,596 km² because they are counted as 30 m cells on the UTM 37N plane, where the scale factor exceeds 1 far from the central meridian (+0.1%). The area of the same polygon on that plane is 202,595 km².

Original 30 m rasters and sample-level training records were not independently reproduced in this web release.
