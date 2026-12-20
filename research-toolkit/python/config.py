"""RASD research toolkit – shared settings. Edit the paths, nothing else needs changing."""
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent          # toolkit/
DATA = ROOT / 'data'                                    # put GEE exports and your files here
OUT = ROOT / 'outputs'; OUT.mkdir(exist_ok=True)
FIG = OUT / 'figures'; FIG.mkdir(exist_ok=True)

CRS = 'EPSG:32637'           # UTM 37N
RES = 30                     # m
DEM = DATA / 'factor_elev.tif'                          # from gee/03_conditioning_factors.js
BOUNDARY = DATA / 'RASD_boundary.shp'                   # final study area
BASINS = DATA / 'watersheds.shp'                        # basin polygons (used for spatial CV folds)
LITHOLOGY = DATA / 'lithology_SGS.shp'                  # digitised SGS 1:250k map, field 'litho_class' (1–5)
LITHO_FIELD = 'litho_cls'   # shapefile field names are limited to 10 characters
SOIL_DSMW = DATA / 'soil_DSMW.shp'                     # from 00c_soil_dsmw.py (FAO DSMW, field 'hsg' 1–4)
GAUGES = DATA / 'gauges.csv'                            # code, name, lat, lon, z
STREAM_THRESHOLD_KM2 = 1.0   # contributing area that starts a wadi channel
RANDOM_STATE = 42

# Ten AHP factors (raster file stems in OUT/'factors') and the extra candidates suggested in WP2
AHP_FACTORS = ['elev', 'dist_stream', 'slope', 'drain_dens', 'rain', 'twi', 'lulc', 'soil', 'litho', 'curv']
EXTRA_FACTORS = ['spi', 'tpi', 'ndvi', 'built', 'dist_road']   # dist_road optional (OSM roads)
CATEGORICAL = ['lulc', 'soil', 'litho']
