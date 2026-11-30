"""WP2/§4.2-6 Reclassify every factor into 5 susceptibility ratings (1 = very low … 5 = very high) and DOCUMENT the method.
Edit RULES to change a method.  'jenks' = natural breaks (on a 20 000-pixel sample), 'quantile' = equal-count,
'fixed' = literature thresholds, 'map' = categorical lookup.  'dir': +1 if higher value → higher susceptibility.
Output: outputs/ratings/<factor>.tif and outputs/tables/Table_reclassification.csv
"""
import numpy as np, pandas as pd, rasterio, jenkspy
import config as C
FD = C.OUT / 'factors'; RD = C.OUT / 'ratings'; RD.mkdir(exist_ok=True); TD = C.OUT / 'tables'; TD.mkdir(exist_ok=True)
RULES = {
 'elev':        dict(m='jenks', dir=-1, why='Low-lying areas receive and accumulate runoff'),
 'dist_stream': dict(m='fixed', dir=-1, br=[100, 250, 500, 1000], why='Flood-prone strip along wadis (literature buffers 100–1000 m)'),
 'slope':       dict(m='fixed', dir=-1, br=[2, 5, 10, 20], why='Gentle slopes favour ponding (common thresholds in arid FSI studies)'),
 'drain_dens':  dict(m='jenks', dir=+1, why='Dense drainage concentrates runoff quickly'),
 'rain':        dict(m='jenks', dir=+1, why='More rainfall → more runoff'),
 'twi':         dict(m='jenks', dir=+1, why='High wetness index = convergent, saturated zones'),
 'curv':        dict(m='fixed', dir=-1, br=[-0.5, -0.05, 0.05, 0.5], why='Concave (negative) surfaces concentrate flow'),
 'spi':         dict(m='jenks', dir=+1, why='Erosive power of flow'),
 'tpi':         dict(m='jenks', dir=-1, why='Valley bottoms (negative TPI) flood first'),
 'ndvi':        dict(m='jenks', dir=-1, why='Bare ground produces more runoff'),
 'built':       dict(m='jenks', dir=+1, why='Impervious surfaces amplify runoff'),
 # categorical: value → rating
 'lulc': dict(m='map', map={10: 1, 20: 2, 30: 2, 40: 3, 50: 5, 60: 4, 70: 1, 80: 5, 90: 5, 95: 3, 100: 2},
              why='ESA WorldCover: built-up & bare/water highest runoff; trees lowest'),
 'soil': dict(m='map', map={1: 1, 2: 2, 3: 4, 4: 5}, why='Hydrologic soil group A→D (infiltration decreases)'),
 'litho': dict(m='map', map={1: 1, 2: 2, 3: 3, 4: 4, 5: 5}, why='Edit: 1 = permeable alluvium … 5 = impermeable crystalline basement (Arabian Shield)'),
}
rows = []
for f, r in RULES.items():
    p = FD / f'{f}.tif'
    if not p.exists(): continue
    with rasterio.open(p) as s: a = s.read(1); prof = s.profile
    v = a[np.isfinite(a)]
    if r['m'] == 'map':
        out = np.full(a.shape, np.nan, 'float32')
        for k, rt in r['map'].items(): out[a == k] = rt
        br_txt = '; '.join(f'{k}→{v}' for k, v in r['map'].items())
    else:
        if r['m'] == 'jenks':
            smp = np.random.default_rng(0).choice(v, min(20000, v.size), replace=False); br = jenkspy.jenks_breaks(smp, n_classes=5)[1:-1]
        elif r['m'] == 'quantile': br = list(np.quantile(v, [.2, .4, .6, .8]))
        else: br = r['br']
        cls = np.digitize(a, br) + 1.0                     # 1..5 low→high value
        out = np.where(np.isfinite(a), cls if r['dir'] > 0 else 6 - cls, np.nan).astype('float32')
        br_txt = ', '.join(f'{b:.3g}' for b in br)
    prof.update(dtype='float32', nodata=np.nan, compress='lzw')
    with rasterio.open(RD / f'{f}.tif', 'w', **prof) as d: d.write(out, 1)
    rows.append(dict(factor=f, method=r['m'], direction='+' if r.get('dir', 1) > 0 else '−', breaks=br_txt, justification=r['why']))
    print(f'✓ {f:12s} {r["m"]:8s} {br_txt}')
pd.DataFrame(rows).to_csv(TD / 'Table_reclassification.csv', index=False); print('→', TD / 'Table_reclassification.csv')
