# Expanded study: major-wadi distance and elevation/rainfall coverage — 2026-12-30

Status: reproducible candidate analysis; not a new official susceptibility map. Existing FSI, ratings, weights, validation, results and UI are untouched.

## Source and grid

- Adopted reference union from supplied `Basins.shp`: 202,593.293 km² (UTM 37N). The 30 m cell-centre mask contains 225,103,741 cells (202,593.3669 km²); raster area differs from polygon area because of discretization.
- `Stream_Order_1000.tif`, supplied in `B_SO_nwaf.zip`: source stream ranks 1–8, zero and undocumented sentinel -2147483647. The aligned rank grid uses maximum overlapping source rank (preserves narrow mapped channels) and 255 for sentinel. The sentinel dominates cells between mapped streams; the network's completeness or the sentinel's semantics are not established. Euclidean distance is calculated to mapped rank targets, within the bounding rectangle, including cells with sentinel; it is **not** evidence of absence of unmapped streams. Exterior cells are NoData (-9999). Streams outside the supplied bounding rectangle are not included.
- Exact cell-centre distance in projected metres, not along-flow or true geographic stream-centreline distance. Source is angular; grid alignment is a derived raster, not increased source accuracy.
- Rank thresholds 5, 6, 7 are hypotheses, not supervisor decisions. The diagram distinguishes ordinary from major wadis but does not specify the cutoff.

## Measured results

| Scenario | Grid | Valid study cells | Mean distance | Maximum distance | Independent samples | Max abs. error |
|---|---:|---:|---:|---:|---:|---:|
| rank ≥5 | 30 m | 225,103,741 | 8.049 km | 42.223 km | 1,232 | 0.000955 m |
| rank ≥5 | 250 m | 3,241,516 | 8.011 km | 42.167 km | 152 | 0.001719 m |
| rank ≥6 | 250 m | 3,241,516 | 20.079 km | 71.922 km | 152 | 0.002843 m |
| rank ≥7 | 250 m | 3,241,516 | 75.950 km | 253.723 km | 152 | 0.007812 m |

All 250 m cells passed the monotonicity comparison D5 ≤ D6 ≤ D7. The 30 m solver passed 15 independent synthetic comparisons against SciPy and 1,232 independent nearest-neighbour checks. Errors refer to numerical distance calculations on the same raster, **not predictive flood accuracy or source positional accuracy**. 30 m thresholds 6 and 7 have not been processed in this run.

## Recovered original elevation and precipitation inputs

Original 7z parts reunited and extracted privately. SHA-256 matches the previous receiving audit:
- FABDEM_30m.tif: bf648d8789cdd1d0a64d9f11205856ae6b1ced4b29bee9427f8a2660c4b420fe
- CHIRPS_Mean_Annual_Rainfall_1981_2025.tif: 79f39933569dd1145c82541cb71172773d73c7181f26dc6e383793b59cf3c04f

250 m cell-centre coverage screening across the expanded scope: FABDEM finite in 3,241,516/3,241,516 cells; CHIRPS finite in 3,241,360/3,241,516 cells (99.99519%, 156 missing). Real coverage at 30 m still requires a full-grid audit; do not turn missing data into zeros. CHIRPS native resolution remains 0.05°, not 30 m. FABDEM zero and negative finite values retained. Raw sources are not uploaded to the public repository. Confirm license attribution and redistribution conditions before publication.

## Reproduce

Use a fresh output directory, exact boundary union in EPSG:32637, original stream-order source, GDAL, NumPy, SciPy; C++17/OpenMP optional. Run from repository root:

```sh
g++ -O3 -fopenmp -std=c++17 research-toolkit/python/exact_edt.cpp -o /tmp/exact_edt
OMP_NUM_THREADS=4 python research-toolkit/python/test_exact_edt.py /tmp/exact_edt
OMP_NUM_THREADS=4 python research-toolkit/python/30_major_wadi_distance.py --stream /path/Stream_Order_1000.tif --boundary /path/basin_union_derived.gpkg --out /path/fresh30 --orders 5 --exact-edt /tmp/exact_edt
python research-toolkit/python/30_major_wadi_distance.py --stream /path/Stream_Order_1000.tif --boundary /path/basin_union_derived.gpkg --out /path/fresh250 --res 250
python research-toolkit/python/31_expanded_dem_scope_audit.py --source-dir /path/originals --mask /path/fresh250/study_mask.tif --out /path/coverage.json
```

Derived rasters are private project artifacts; audit JSON and reproducibility scripts are in the branch. No raw source or derived scientific raster is posted publicly through this change. The exact 30 m threshold-5 calculation is a candidate, not the official factor rating. Next scientific work: agree on cutoff for large wadis and rating thresholds, derive HAND from hydrologically consistent flow direction/drainage and DEM, align full inputs and independently validate the 11-map framework (pairings not specified in diagram). Keep the legacy FSI separate until validation and supervisor approval.
