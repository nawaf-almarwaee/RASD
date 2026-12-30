"""Build data/web/wadis.json for the platform's wadi network layer.
Input: HydroSHEDS FreeFlowingRivers reaches exported from GEE (RASD_wadi_network_export.js),
the 70 named basins, and the GeoLab FSI grid. Usage: python 16_wadi_network_web.py <wadis.geojson>
"""
import sys, json, base64, gzip, pathlib, numpy as np
import shapely.geometry as sg
from shapely.ops import transform as stx
from pyproj import Transformer
ROOT = pathlib.Path(__file__).resolve().parents[2]
src = json.load(open(sys.argv[1]))
AR = {'Wadi Turabah':'وادي تربة','Wadi Ranyah':'وادي رنية','Wadi al Lith':'وادي الليث','Wadi Murwani':'وادي مرواني',
      'Wadi Yiba':'وادي يبة','Wadi Hali':'وادي حلي','Wadi al Hamd':'وادي الحمض','Wadi al Aqiq':'وادي العقيق','Wadi Harjab':'وادي هرجاب'}
# FSI grid
m = json.loads((ROOT/'data/geolab/manifest.json').read_text())
raw = b''.join(base64.b64decode((ROOT/'data/geolab'/p).read_text()) for p in m['rating_parts'])
B = np.frombuffer(gzip.decompress(raw), np.uint8); W,H = m['width'],m['height']; n=W*H
pl = B.reshape(5,n); rat = np.zeros((10,n),np.uint8)
for i in range(10): rat[i] = (pl[i//2]>>4) if i%2 else (pl[i//2]&15)
w = np.array([f['recorded_weight_pct'] for f in m['factors']],float); w/=w.sum()
valid = ((rat>=1)&(rat<=5)).all(0)
score = np.full(n,np.nan,np.float32); score[valid] = np.tensordot(w, rat[:,valid].astype(np.float32), axes=1)
st = json.loads((ROOT/'research-toolkit/results_now/fsi_stats_pilot151k/fsi_stats_sensitivity.json').read_text())
br = st['jenks_breaks']; gt = m['geotransform']
to_utm = Transformer.from_crs(4326,32637,always_xy=True).transform
def fsi_of(g):
    u = stx(to_utm, g); L = u.length; vals=[]
    for d in np.linspace(0, L, max(2,int(L/250)+1)):
        p = u.interpolate(d); c = int((p.x-gt[0])//250); r = int((gt[3]-p.y)//250)
        if 0<=c<W and 0<=r<H:
            v = score[r*W+c]
            if not np.isnan(v): vals.append(v)
    if not vals: return None, None
    s = float(np.mean(vals)); return round(s,2), int(np.digitize(s, br[1:-1])+1)
# named basins (project names) for systems without a HydroSHEDS name
bas = json.load(open(ROOT/'data/historical-floods/basin-naming-inventory.geojson'))
named = [(sg.shape(f['geometry']).buffer(0), f['properties']['ar'], f['properties']['en']) for f in bas['features'] if f['properties'].get('ar')]
feats = src['features']
# outlet reach (largest upstream area) per system
sysmax = {}
for f in feats:
    p = f['properties']; k = p['BB_ID']
    if k not in sysmax or p['UPLAND_SKM'] > sysmax[k]['properties']['UPLAND_SKM']: sysmax[k] = f
sysname = {}
# Project overrides: HydroSHEDS 'Wadi Murwani' is the Khulais system (outlet inside RASD basin 30 'Wadi Khulais';
# Kotb et al. 1988 / KAU: Murawani drains the Khulais plain)
OVR = {1241005: ('وادي خليص (مرواني)', 'Wadi Khulais (Murwani)', 'HydroSHEDS + RASD basin 30'),
       # Masoud et al. 2023 (Sustainability 15:2648): 41°05′–41°55′E, 19°05′–19°50′N, ~2,394 km², reaches the sea through Al-Qunfudhah
       1254291: ('وادي قنونا', 'Wadi Qanuna', 'Masoud et al. 2023 (extent and area match)'),
       # Uranah collects Nu'man, Ibrahim, Muhasser, Al-Sharaea, Al-Selouly and flows to the Red Sea (KAU studies); system passes 1.6 km from Arafat
       1250430: ('وادي نعمان (عرنة)', "Wadi Na'man (Uranah)", 'KAU studies on Wadi Uranah + HydroSHEDS connectivity')}
for k, f in sysmax.items():
    if k in OVR: sysname[k] = OVR[k]; continue
    p = f['properties']; en = p['BB_NAME'] or ''
    if en: sysname[k] = (AR.get(en, en), en, 'HydroSHEDS'); continue
    g = sg.shape(f['geometry']); pt = g.interpolate(0.5, normalized=True)
    for poly, ar, en2 in named:
        if poly.contains(pt): sysname[k] = (ar, en2, 'RASD basins'); break
out = []
for i, f in enumerate(feats):
    p = f['properties']; g = sg.shape(f['geometry'])
    if g.is_empty: continue
    gs = g.simplify(0.0015, preserve_topology=False)
    lines = [gs] if gs.geom_type=='LineString' else list(getattr(gs,'geoms',[]))
    coords = [[[round(x,3),round(y,3)] for x,y in ln.coords] for ln in lines if ln.length>0]
    if not coords: continue
    s, c = fsi_of(g)
    nm = sysname.get(p['BB_ID'])
    out.append({'type':'Feature','geometry':{'type':'MultiLineString','coordinates':coords},
      'properties':{k:v for k,v in {'s':p['BB_ID'],'o':p['RIV_ORD'],'L':round(p['LENGTH_KM'],1),'A':round(p['UPLAND_SKM']),
        'Q':round(p['DIS_AV_CMS'],3),'f':s,'c':c,'ar':nm[0] if nm else None,'en':nm[1] if nm else None,
        'ns':nm[2] if nm else None,'bas':(AR.get(p['BAS_NAME'],p['BAS_NAME']) if p['BAS_NAME'] else None),
        'sea':int(p['BB_OCEAN'] or 0)}.items() if v is not None}})
syst = {}
for ft in out:
    p = ft['properties']; k = p['s']; d = syst.setdefault(k, {'n':0,'L':0,'A':0})
    d['n'] += 1; d['L'] += p['L']; d['A'] = max(d['A'], p['A'])
res = {'type':'FeatureCollection','source':'HydroSHEDS Free Flowing Rivers (Grill et al. 2019; Lehner & Grill 2013), clipped to the expanded study scope (202,593 km², supervisor basins union, 30 Dec 2026); names: HydroSHEDS BB_NAME, then RASD named basins',
       'systems':{str(k):{'n':v['n'],'L':round(v['L']),'A':round(v['A'])} for k,v in syst.items()},'features':out}
p = ROOT/'data/web/wadis.json'; p.write_text(json.dumps(res, ensure_ascii=False, separators=(',',':')))
print(len(out), 'reaches,', p.stat().st_size//1024, 'KB; named reaches:', sum(1 for f in out if 'ar' in f['properties']),
      '; systems named:', len(sysname))
import collections; print(collections.Counter(f['properties'].get('ar') for f in out if 'ar' in f['properties']))
