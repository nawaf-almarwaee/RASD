# RASD 3.0 — Interactive GIS and GeoAI development
User-approved concept, 2026-12-23. Existing scientific records and production remain unchanged.

## Phase 1 (implemented)
Research & validation > RASD GeoLab: choose all ten raw scenario weights via numeric drop-downs; immediately normalize to 100%; restore original values; optional ten classified ratings and live experimental single-cell WLC. Existing one-factor sensitivity perturbation also uses a drop-down. This is not a pairwise AHP consistency calculation, spatial FSI, nor probability.

## Next phases
1. Raster delivery: verified aligned pilot rasters, license and NoData checks, browser spatial index/Identify, tiled rendering and resolution metadata. Larger 202,600 km² boundary is a descriptive target only until actual polygon provided. Formal 30 m analysis is separate.
2. AHP: reciprocal pairwise matrix, principal weights and CR with tests; preserve approved baseline; spatial WLC and explicit class-break methodology.
3. GeoAI: verify independently located historical positive/negative observations; deduplicate, group spatially by basin/event, reserve spatial holdout before model choice; train Random Forest and evaluate only on holdout. Report ROC/AUC, confusion metrics, and permutation importance, no fabricated model or SHAP. Published susceptibility is not an operational forecast.
4. GIS utilities: layer controls, buffer, zonal statistics, scenario rainfall, export real georeferenced raster, reproducible metadata; preserve forecast/radar/atlas.
5. Compare maps, disagreement and uncertainty; scientific review, accessibility/mobile testing, then publish only approved results.

The supervisor meeting report records interface requests and scientific review goals; it does not establish that every new 3.0 feature was explicitly requested in the recording. The 3-second intro is the user's later preference rather than supervisor's reported direct-entry preference.


**2026-12-26 scope update:** Project owner adopted the existing analysis geometry (151,077 km²); this supersedes the earlier descriptive-area target and removes the need for a larger replacement polygon solely to match that target. Original historical source and earlier review findings remain preserved; independent scientific validation is still required. See [study-area scope decision](STUDY_AREA_SCOPE_20261226.md).
