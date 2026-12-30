# Expanded study scope — 2026-12-30

## Source intake and adoption
The project owner instructed adoption of the new map's extent and supplied `B_SO_nwaf.zip` and `GEE_Exports-20261110T112917Z-1-001 2.zip`. The union of the supplied basin polygons independently measures 202,593.293 km² in UTM 37N (EPSG:32637), consistent with the approximately 202,600 km² scope previously specified. Equal-area EPSG:6933 measures 202,391.136 km². The exact method and coordinate system must accompany the value. Forty-three invalid projected geometries were made valid in a derived copy solely for union; original archives are retained in the project owner's Library. The source contains 36,207 polygon features and 30,586 distinct gridcode values, not 36,207 officially named main basins.

The legacy 151,287.941 km² geometry is preserved. The overlap is 151,281.253 km²; the expansion adds 51,312.040 km² and excludes 6.688 km² of the legacy extent. The legacy experimental FSI and all source numerical results remain unchanged. No legacy coverage percentage may be extrapolated to the expanded extent.

## New public reference displays
- `data/web/expanded_scope_20261230.geojson`: derived display geometry simplified at 100 m in UTM and exported as WGS84; not the source polygons or analytical mask.
- `data/web/stream_order_250m.b64`: transparent PNG rendered in Web Mercator at 250 m by maximum stream order within each display cell. Orders 3–8 match the supervisor's illustration; source orders 1–8 remain in the audit. Zero and the undocumented sentinel -2147483647 are excluded from stream visualization. The pixel count is not a channel length estimate.
- `data/gis-validation/expanded_scope_20261230.json`: source SHA-256, raw class counts, geometry QC, overlap, and approximate 250 m land-cover coverage. Six supplied land-cover tiles yield 87.3744% coverage on the expanded scope sampled at 250 m; gaps remain NoData. Source pixel grid is geographic (0.000269494585°), not an aligned 30 m UTM grid.

## Reproduction
Extract the two original archives to `intake/nwa` and `intake/GEE_Exports`; keep archives in `upload`. Copy all sidecars of the legacy corrected shapefile into `intake/previous`. In a clean working directory with GDAL/OGR, NumPy and pyproj, run `python3 research-toolkit/python/30_expanded_scope_intake.py` then `python3 research-toolkit/python/31_stream_order_preview.py`. The first computes geometry, stream counts and land-cover QC; the second renders the preview. Export the derived union using `ogr2ogr -f GeoJSON -t_srs EPSG:4326 -simplify 100 -lco COORDINATE_PRECISION=5 ...`. The published audit additionally documents the adopted scope, preview metadata, and supervisor's target methodology. Never substitute the simplified display files for scientific inputs.

## Supervisor method target
12 factors including HAND and distance to major wadis, common 30 m UTM grid, VIF < 5, five weighting methods, seven aggregation methods, eleven model maps, independent spatial checks, AHP–GRA and agreement map. The supplied stream-order raster supports the hydrological inputs but does not alone define HAND or the major-wadi threshold. The source basin attribute table has no official names. No model results or naming have been invented.
