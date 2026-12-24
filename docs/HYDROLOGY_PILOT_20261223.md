# Hydrology pilot — 2026-12-23

The user approved proceeding with remaining experimentation without waiting for additional user files. The historical flood archive reports approximately **202,600 km²** for Study_Area_Corrected.shp; this remains the source-reported area, not a geometric claim. A user-mentioned approximate 251,000 km² has not been found in that report and is not substituted. Current repository boundary geometry is ~151,077 km². Keep both separate; no fabricated polygon, no recalibration or rescaling of FSI to a stated area.

## Reproduction (private local outputs)
- `gdalwarp -t_srs EPSG:32637 -tr 90 90 -tap -r average -srcnodata nan -dstnodata nan -co TILED=YES -co COMPRESS=LZW FABDEM_30m.tif dem90.tif`
- `g++ -O3 -std=c++17 research-toolkit/cpp/d8_priority_flood.cpp -o d8`
- `python research-toolkit/python/14_hydrology_pilot.py --dem dem90.tif --rain CHIRPS_Mean_Annual_Rainfall_1981_2025.tif --boundary research-toolkit/data/RASD_boundary.shp --soil research-toolkit/data/soil_DSMW.shp --geology /private/Geological_Map.shp --geology-classes research-toolkit/results_now/lithology_classes.csv --d8 ./d8 --out /private/new-pilot`
- `python tests/hydrology-pilot.py` (requires GDAL, NumPy, SciPy, C++ compiler).

Priority-flood fills depressions, D8 selects steepest downhill neighbour or the earlier flood parent on flats; outside/NaN edges are outlets. Accumulation includes the cell itself. Full DEM domain is routed before masking outputs. Check mass conservation at outlets. Provisional 90 m grid is a computational pilot; this does not replace the native 30 m slope previously generated or claim final 30 m hydrology. Large coastal flats and potential sea cells in source DEM can bias routed networks; compare to verified hydrography, official boundaries and land/water mask before scientific adoption. No raw or derived rasters are uploaded pending redistribution clearance.

Channel threshold 1 km² follows existing toolkit config. Density uses diagonal-aware link lengths per 990 m square window; incomplete windows are masked. TWI uses inclusive specific catchment area and tan slope floor 0.001; SPI uses log(1+sca*tan slope). Curvature uses the existing toolkit's sign and scale convention. CHIRPS is aligned by nearest neighbour, not treated as high-resolution rainfall. Soil uses the repository HSG codes; geology uses the exact legacy class lookup; ambiguous/unmatched lookup keys remain missing, and legacy default class 4 assignments remain provisional. Do not interpret numeric means for categorical direction/soil/lithology codes or aspect as a circular statistic.

No land cover raster, corrected polygon, independent geocoded historical positive/negative samples, or verified rainfall derivation was available in supplied data. No final FSI created. All existing AHP inputs and published results remain unchanged.
