"""WP8 – Uncertainty maps: (1) AHP weight uncertainty (Monte-Carlo class stability), (2) ML model spread (SD of RF/XGB/LGBM
probabilities), (3) rainfall-interpolation uncertainty (kriging SD / distance to nearest gauge).  Each is rescaled 0–1 and
combined (equal weights) into a composite uncertainty index; figure with four panels.  Output: maps/Uncertainty_composite.tif, Fig_uncertainty.png"""
import numpy as np, rasterio, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from rasterio.warp import reproject, Resampling
import config as C
MD = C.OUT / 'maps'
with rasterio.open(C.OUT / 'factors' / 'elev.tif') as s: prof = s.profile; shp = s.shape; tr = s.transform; crs = s.crs
def load(p, invert=False):
    if not p.exists(): return None
    with rasterio.open(p) as s:
        out = np.full(shp, np.nan, 'float32'); reproject(s.read(1), out, src_transform=s.transform, src_crs=s.crs, dst_transform=tr, dst_crs=crs, resampling=Resampling.bilinear, src_nodata=s.nodata, dst_nodata=np.nan)
    lo, hi = np.nanpercentile(out, 2), np.nanpercentile(out, 98); z = np.clip((out - lo) / max(hi - lo, 1e-9), 0, 1); return 1 - z if invert else z
L = {'AHP weights (1 − class stability)': load(MD / 'AHP_MC_class_stability_pct.tif', invert=True),
     'ML model spread (SD)': load(MD / 'ML_ensemble_sd.tif'),
     'Rainfall interpolation (kriging SD)': load(C.OUT / 'factors' / 'rain_krig_sd.tif')}
L = {k: v for k, v in L.items() if v is not None}
comp = np.nanmean(np.stack(list(L.values())), 0)
p = prof.copy(); p.update(dtype='float32', nodata=np.nan, compress='lzw')
with rasterio.open(MD / 'Uncertainty_composite.tif', 'w', **p) as d: d.write(comp.astype('float32'), 1)
fig, ax = plt.subplots(1, len(L) + 1, figsize=(4.2 * (len(L) + 1), 4))
for a, (k, v) in zip(ax, list(L.items()) + [('Composite uncertainty', comp)]):
    im = a.imshow(v, cmap='magma_r', vmin=0, vmax=1); a.set_title(k, fontsize=10); a.axis('off')
fig.colorbar(im, ax=ax, shrink=.7, label='relative uncertainty (0–1)'); fig.savefig(C.FIG / 'Fig_uncertainty.png', dpi=200, bbox_inches='tight')
print('✓ composite from', list(L))
