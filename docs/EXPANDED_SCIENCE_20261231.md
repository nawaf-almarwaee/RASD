# Expanded-scope scientific processing — 31 December 2026

Research-only candidates. Original source material remains unchanged. No legacy
FSI, GeoAI metrics, weather inputs, or approved layer values are replaced.
The supervisor's diagram specifies 12 factors, five distinct weighting
methods, seven aggregation rules and eleven model combinations, 30 m UTM 37N,
five rated classes, VIF < 5, spatial validation and a retained AHP–GRA map.

## Executed on the original inputs
- Union of source basin polygons: approximately 202,593.29 km². Common 30 m
  raster mask: 225,103,741 cells, 202,593.3669 km² (pixel-center approximation).
  43 geometries repaired in memory during reprojection, not in the source.
- FABDEM elevation, Horn slope and negative Laplacian curvature: 100% valid
  inside mask. Curvature convention requires alignment with official method.
- CHIRPS mean rainfall 99.99629%; ESA WorldCover 87.374424%; existing soil
  HSG lookup 99.882094%; strict existing lithology lookup 83.485343%.
  Four-layer common support 72.100385%; this is NOT full 12-factor support.
- Exact distance to mapped stream cells (all ranks) and rank >=5 candidate
  major streams: 100% within mask. 77 independent sampled pixel-center checks
  per scenario, max numerical errors under 0.001 m, zero monotonic violations.
  Numerical error does not imply geographic accuracy. Source stream completeness
  and the official major-wadi threshold are not established.
- Expanded 90 m D8 priority-flood experiment: mass conserved over 48,381,307
  routing cells; HAND 97.28%, TWI and drainage density 100% inside study mask.
  Negative HAND and no-downstream results remain NoData; not 30 m or MERIT Hydro.
- Exploratory lithology rule suggestions (no default class): 86.6595% coverage;
  2,270 features still unmatched/conflicting; 89 review units. No approval.
- Exploratory VIF on nine continuous mixed-resolution factors at 900 m:
  243,297 complete samples; max 2.4773. Final rated 12-factor VIF not done.
- Twelve-factor MCDA numerical kernels, five weighting and seven aggregation
  methods implemented; synthetic tests passed. No fabricated expert ratings,
  weights, eleven model pairings, classification breaks or final model map.
- Existing local/urban GeoAI validation is not a region-wide independent test.

## Reproduction
Use GDAL/OGR, NumPy, SciPy, C++17; keep copies of source data in private storage.
Run scripts with --help for required parameters. Run 32_expanded_grid.py on
original basin, land-cover tiles, CHIRPS, soil, geology and stream data plus
the existing exact-class lookups. Run 33_terrain30.py with original FABDEM
and the resulting study_mask.tif. Build exact_edt.cpp with g++ -O3 -std=c++17;
run 35_distance30.py with original stream raster, mask and compiled binary.
For 90 m pilot, warp full-domain FABDEM to a 90 m UTM 37N aligned grid with
external buffer, export float32 DEM (NaN NoData), use existing
d8_priority_flood.cpp for routing and 34_hand_pilot.cpp for HAND tracing, then
run 36_hydro90.py with routing inputs and study mask. See script input filenames
and audit for parameters; 90 m pilot is not a final hydrology workflow.
Run 37_continuous_vif.py against candidate directories and
38_lithology_candidate.py on original geology plus existing lookup.
Run python -m unittest test_mcda12.py (from the scripts directory).
Audit JSON records source archive SHA-256, numerical results and limits.

## Remaining evidence and approvals, not substitute assumptions
1. Fill missing land-cover source tiles; authoritative lithologic classes and
   ratings (prepared review tables), and remaining CHIRPS/soil gaps.
2. Obtain MERIT Hydro upstream area and finalize 30 m HAND, TWI, drainage
   density and major-stream definition. Verify coastal/external drainage.
3. Obtain the supervisor's actual 12-factor rating rules, reciprocal matrix
   (66 independent comparisons), fuzzy scale, hybrid mixing parameter and
   eleven specified model recipes, classification breaks and validation design.
   Blank templates provided; no scientific decisions were silently filled in.
4. Independent spatially representative flood/non-flood reference data,
   spatial-block validation, documented photographs and Sentinel evidence;
   then compute model comparison, stability/ablation, agreement and final FSI.
5. Confirm official basin names, source licensing/attribution (including
   FABDEM research/noncommercial terms), and independent weather validation.

Keep candidate rasters private pending redistribution/licensing review.
Do not interpret susceptibility as live probability or official warnings.
