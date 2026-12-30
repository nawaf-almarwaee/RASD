# Expanded scientific workflow — execution guardrails, 31 Dec 2026
The expanded grid/terrain/stream-distance audits were previously executed on
original archives; the candidate GeoTIFF upload was not confirmed and the
temporary workspace was pruned. Original RASD source archives remain in the
user's Library. Do not treat missing candidate rasters as deployed.

## Delivered executable workflow
- production_mcda.py: requires reviewed, aligned 30 m inputs, explicit expert
  ratings and approval reference. Computes all five weighting methods, global
  12-factor VIF, 11 configured model scores/class GeoTIFFs with identical
  support, majority/agreement rasters, and 36 one-at-a-time AHP-GRA stability
  checks (weight ±20% and factor removal, renormalizing remaining weights).
  Global statistics and extrema are streamed across the entire grid; no
  per-tile normalization. Unmatched categories and NoData stay missing.
  VIF >=5, constant/singular columns, inconsistent AHP and unapproved recipes
  are rejected. Fixed reviewed class breaks are required; natural-break
  derivation/approval is still an explicit prerequisite.
- spatial_validation.py: evidence-referenced point table, explicit projected
  spatial blocks, distance buffer, event-disjoint training and holdout, training
  spatial CV, held-out ROC/AUC and average precision, block bootstrap CIs.
  Does not synthesize absence locations. All labelled samples require reviewed
  evidence. The caller must verify extraction from the actual rated rasters
  and model scores; do not use estimated wadi scores as labels.
- RASD_expanded_source_exports.js: export candidate ESA WorldCover 2021
  nearest-neighbour 30 m grid and source MERIT Hydro native ~90 m bands
  (upa, hnd, dir, wat); authenticated Earth Engine tasks must actually run.
  Native-scale hydrological data cannot become native 30 m merely by resampling.
  Exact 30 m hydrological derivation and the approved method are still required.
  Export rectangle is not the polygon; crop by the true study mask.
  Source links in script. No new export has been claimed.
- Templates: factor manifest, MCDA recipe, validation protocol and point
  inventory. No defaults silently approved.

## Run
With GDAL/NumPy Python:
  python production_mcda.py --mask study_mask.tif --manifest reviewed_factors.json --recipe approved_recipe.json --out candidate_maps
With NumPy/SciPy/scikit-learn:
  python spatial_validation.py --samples reviewed_points.csv --config approved_protocol.json --models score_1 score_2 --out heldout.json
Use all 11 score columns in the actual study. Store outputs privately until
source rights, independent validation and supervisor approval are checked.

## Tested
- Synthetic numerical unit checks: streamed scores match existing full-array
  kernels for all seven aggregation rules and all five weight methods.
- Synthetic spatial validation: deliberate event leakage rejected.
- Synthetic end-to-end GDAL raster run: 11 score/class rasters, agreement,
  NoData propagation, 36 stability variants; multi-stripe grid test passed.
- These tests demonstrate code functionality, not model accuracy in the
  actual study area.
- Main-branch wadi CSV and web inventory audit: 12,016 unique reach factor
  rows (8 ratings within range), 9,057 displayed features, of which 6,604
  legacy-derived and 2,453 estimated. 76 added basin display polygons, 53
  descriptive nearest-town labels and 23 names based on longest named wadi.
  No official-name claim. Existing estimated reach model uses a default
  lithology rating and renormalizes missing inputs; calibration to past model
  values is not independent flood validation. Keep prior values unchanged,
  flagged as estimates, and do not use as scientific truth.

## Remaining gate
Actual final maps cannot be computed until reviewed final-method inputs and
approved 12-factor recipe (including the 11 pairs, class breaks and rating
rules) are supplied; actual metrics require independent labelled points with
a spatially valid protocol. No 90 m pilot substitution or inferred absence.
