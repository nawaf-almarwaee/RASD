"""Rainfall factor = mean annual rainfall map by regression kriging (elevation drift + ordinary kriging of residuals).
Leave-one-station-out on the 26 gauges: RK R² 0.519 vs IDW 0.321 (see outputs/interp_cv.json) → RK is used.
Also writes the kriging standard-deviation map (rainfall uncertainty, used in WP8).
Input: data/gauges.csv (code, lat, lon, z, mean_annual_mm) and outputs/factors/elev.tif.  Output: data/rain_gauge_rk.tif, outputs/factors/rain_krig_sd.tif
"""
import numpy as np, pandas as pd, rasterio, warnings
from rasterio.warp import transform as wtransform
from pykrige.ok import OrdinaryKriging
import config as C
warnings.filterwarnings('ignore')
G = pd.read_csv(C.GAUGES).dropna(subset=['mean_annual_mm'])
with rasterio.open(C.OUT / 'factors' / 'elev.tif') as s:
    prof = s.profile; Z = s.read(1); tr = s.transform; crs = s.crs
x, y = wtransform('EPSG:4326', crs, G.lon.tolist(), G.lat.tolist()); x = np.array(x); y = np.array(y)
z = G.z.values.astype(float); v = G.mean_annual_mm.values.astype(float)
b = np.polyfit(z, v, 1); res = v - np.polyval(b, z)
ok = OrdinaryKriging(x / 1000, y / 1000, res, variogram_model='exponential', nlags=6)
print('Elevation regression: rain = %.4f·z + %.1f' % tuple(b)); print('Variogram parameters (sill, range km, nugget):', ok.variogram_model_parameters)
# krige residuals on a 1 km grid then bilinear to 30 m (fast, smooth enough for a 30-year climatology)
step = 1000; H, W = Z.shape
xs = np.arange(tr.c, tr.c + W * tr.a, step); ys = np.arange(tr.f, tr.f + H * tr.e, -step)
r1, ss = ok.execute('grid', xs / 1000, ys / 1000)
from scipy.ndimage import zoom
f = (H / r1.shape[0], W / r1.shape[1])
R = zoom(np.asarray(r1), f, order=1)[:H, :W]; S = np.sqrt(np.maximum(zoom(np.asarray(ss), f, order=1)[:H, :W], 0))
rain = np.where(np.isfinite(Z), np.maximum(np.polyval(b, Z) + R, 0), np.nan)
p = prof.copy(); p.update(dtype='float32', nodata=np.nan, compress='lzw')
with rasterio.open(C.DATA / 'rain_gauge_rk.tif', 'w', **p) as d: d.write(rain.astype('float32'), 1)
with rasterio.open(C.OUT / 'factors' / 'rain_krig_sd.tif', 'w', **p) as d: d.write(np.where(np.isfinite(Z), S, np.nan).astype('float32'), 1)
print('✓ data/rain_gauge_rk.tif  (re-run 01_factors_hydrology.py, or copy to outputs/factors/rain.tif)')
import shutil; shutil.copy(C.DATA / 'rain_gauge_rk.tif', C.OUT / 'factors' / 'rain.tif')
