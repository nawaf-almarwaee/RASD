"""Recolour data/web/wadis.json with the RASD 3.0 retained susceptibility map (AHP-GRA, data/reference/fsi_ahp_gra.webp).
Each reach is sampled every ~500 m; pixel colours are matched to the 5 legend colours; the reach keeps the mean class
(f, 1-5) and its rounded class (c). Display image = 1893 x 2047 px (~290 m per pixel), so classes describe the reach neighbourhood."""
import json, math
from pathlib import Path
import numpy as np
from PIL import Image
from shapely.geometry import shape
ROOT = Path(__file__).resolve().parents[2]
ov = json.load(open(ROOT/'data/reference/overlays.json')); (S, W), (N, E) = ov['layers']['fsi_ahp_gra.webp']['bounds']
img = np.array(Image.open(ROOT/'data/reference/fsi_ahp_gra.webp').convert('RGBA')).astype(int); H, Wd = img.shape[:2]
LEG = np.array([[0x1A,0x78,0x37],[0x91,0xCF,0x60],[0xFF,0xFF,0x9B],[0xFC,0x8D,0x3C],[0xC8,0x14,0x19]])
merc = lambda lat: math.log(math.tan(math.pi/4 + math.radians(lat)/2))
yN, yS = merc(N), merc(S)
def cls_at(lon, lat):
    x = int((lon - W)/(E - W)*Wd); y = int((yN - merc(lat))/(yN - yS)*H)
    if not (0 <= x < Wd and 0 <= y < H): return None
    vals = []
    for dy in (-1,0,1):
        for dx in (-1,0,1):
            yy, xx = min(max(y+dy,0),H-1), min(max(x+dx,0),Wd-1); p = img[yy,xx]
            if p[3] > 128: vals.append(int(np.argmin(((LEG - p[:3])**2).sum(1))) + 1)
    return np.mean(vals) if vals else None
wp = ROOT/'data/web/wadis.json'; w = json.load(open(wp)); miss = 0
for f in w['features']:
    g = shape(f['geometry']); n = max(2, int(g.length/0.005))
    v = [c for c in (cls_at(*g.interpolate(i/(n-1), normalized=True).coords[0]) for i in range(n)) if c is not None]
    p = f['properties']
    for k in ('fe',): p.pop(k, None)
    if v: m = float(np.mean(v)); p['f'] = round(m, 2); p['c'] = int(min(5, max(1, round(m))))
    else: p.pop('f', None); p.pop('c', None); miss += 1
w['susceptibility_source'] = 'RASD 3.0 retained map AHP-GRA (data/reference/fsi_ahp_gra.webp), mean class along the reach'
wp.write_text(json.dumps(w, ensure_ascii=False, separators=(',',':')))
import collections; print('reaches', len(w['features']), 'no class', miss, collections.Counter(f['properties'].get('c') for f in w['features']))
