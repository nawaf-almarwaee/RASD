"""Build data/web/wadis.json for the platform's wadi network layer.
Input: HydroSHEDS FreeFlowingRivers reaches exported from GEE (RASD_wadi_network_export.js),
the 70 named basins, and the GeoLab FSI grid. Usage: python 16_wadi_network_web.py <wadis.geojson>
"""
import sys, json, collections, base64, gzip, pathlib, numpy as np
import shapely.geometry as sg
from shapely.ops import transform as stx
from pyproj import Transformer
from shapely.ops import unary_union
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
       1250430: ('وادي نعمان (عرنة)', "Wadi Na'man (Uranah)", 'KAU studies on Wadi Uranah + HydroSHEDS connectivity'),
       # main stem passes 3 km from Bisha city (42.60E, 19.99N) and drains north (~42,600 km² upstream at the scope edge)
       1229888: ('وادي بيشة', 'Wadi Bishah', 'HydroSHEDS + location (main stem through Bisha)'),
       # main stem passes 4 km from Tabalah (42.38E, 19.97N); Tabalah is a left-bank tributary of Wadi Bishah
       1234069: ('وادي تبالة', 'Wadi Tabalah', 'HydroSHEDS + location (main stem through Tabalah)')}
for k, f in sysmax.items():
    if k in OVR: sysname[k] = OVR[k]; continue
    p = f['properties']; en = p['BB_NAME'] or ''
    if en: sysname[k] = (AR.get(en, en), en, 'HydroSHEDS'); continue
    g = sg.shape(f['geometry']); pt = g.interpolate(0.5, normalized=True)
    for poly, ar, en2 in named:
        if poly.contains(pt): sysname[k] = (ar, en2, 'RASD basins'); break
# Expanded-scope basins (HydroBASINS level 7) outside the 70 legacy RASD basins: named after the longest named
# wadi system inside them, otherwise described by the nearest town (descriptive label, not a toponym)
TOWNS = {'بيشة':(42.60,19.99),'الخرمة':(42.05,21.92),'رنية':(42.85,21.26),'تربة':(41.63,21.21),'ظلم':(42.17,22.70),
 'المويه':(41.75,22.43),'عفيف':(42.92,23.92),'مستورة':(38.83,23.10),'بدر':(38.79,23.78),'المسيجيد':(39.45,23.65),
 'السيل الكبير':(40.43,21.63),'عشيرة':(40.65,21.75),'الطائف':(40.41,21.27),'تبالة':(42.38,19.97),'سبت العلايا':(42.10,19.57),
 'الباحة':(41.47,20.01),'بلجرشي':(41.56,19.86),'المندق':(41.28,20.15),'العقيق':(41.65,20.27),'المخواة':(41.43,19.80),
 'قلوة':(41.31,19.82),'ثريبان':(41.08,19.48),'خليص':(39.32,22.15),'رابغ':(39.03,22.80),'مهد الذهب':(40.86,23.50),
 'صفينة':(40.56,23.17),'حاذة':(40.90,22.20),'الشفا':(40.35,21.07),'ميسان':(40.65,20.73),'أضم':(40.43,20.53),
 'المظيلف':(41.02,19.53),'تثليث':(43.52,19.53),'النماص':(42.12,19.12),'تنومة':(42.13,18.93),'بني عمرو':(42.05,19.03),
 'الحجرة':(41.07,19.95),'غامد الزناد':(41.62,19.35),'الخرمة الشمالية':(42.35,22.25),'العرضيات':(41.10,19.38),
 'الصفراء':(39.35,23.85),'الفريش':(39.70,23.95),'الحناكية':(40.50,24.88),'السيح':(42.75,20.55),'الحمر':(42.95,22.40)}
legacy_u = unary_union([sg.shape(f['geometry']).buffer(0) for f in bas['features']])
eb = json.load(open(ROOT/'research-toolkit/data/hydrosheds/RASD_basins_expanded.geojson'))['features']
reach_geo = [(sg.shape(f['geometry']), f['properties']['BB_ID'], f['properties']['LENGTH_KM']) for f in feats]
from shapely.strtree import STRtree
tree = STRtree([g for g,_,_ in reach_geo])
exp_basins = []
for f in eb:
    g = sg.shape(f['geometry']).buffer(0)
    if g.is_empty or g.intersection(legacy_u).area / g.area >= 0.5: continue
    tot = {}
    for j in tree.query(g):
        rg, k, L = reach_geo[j]
        if k in sysname and g.contains(rg.interpolate(0.5, normalized=True)): tot[k] = tot.get(k, 0) + L
    km2 = stx(to_utm, g).area / 1e6
    if tot:
        k = max(tot, key=tot.get); ar, en = 'حوض ' + sysname[k][0], sysname[k][1] + ' basin'; ns = 'longest named wadi inside (HydroSHEDS)'
    else:
        c = g.representative_point(); town = min(TOWNS, key=lambda t: (TOWNS[t][0]-c.x)**2 + (TOWNS[t][1]-c.y)**2)
        ar, en = 'حوض قرب ' + town, 'Basin near ' + town; ns = 'descriptive (nearest town)'
    exp_basins.append((g, ar, en, ns, round(km2), f['properties']['HYBAS_ID']))
cnt = collections.Counter(b[1] for b in exp_basins); seen = collections.Counter()
for i, b in enumerate(exp_basins):
    if cnt[b[1]] > 1:
        seen[b[1]] += 1; n = seen[b[1]]; exp_basins[i] = (b[0], f'{b[1]} ({n})', f'{b[2]} ({n})') + b[3:]
gj = {'type':'FeatureCollection','source':'HydroBASINS level 7 (Lehner & Grill 2013) clipped to the expanded scope; only basins outside the 70 legacy RASD basins',
      'features':[{'type':'Feature','properties':{'id':h,'ar':ar,'en':en,'ns':ns,'km2':km2},
                   'geometry':json.loads(json.dumps(sg.mapping(g.simplify(0.004)), default=list))} for g,ar,en,ns,km2,h in exp_basins]}
def rnd(o): return [rnd(x) for x in o] if isinstance(o,(list,tuple)) and not (len(o)==2 and isinstance(o[0],float)) else ([round(o[0],3),round(o[1],3)] if isinstance(o,(list,tuple)) else o)
for ft in gj['features']: ft['geometry']['coordinates'] = rnd(ft['geometry']['coordinates'])
(ROOT/'data/web/basins_expanded.json').write_text(json.dumps(gj, ensure_ascii=False, separators=(',',':')))
print('expanded basins:', len(exp_basins), sum(1 for b in exp_basins if b[3].startswith('longest')), 'named by wadi')
all_basins = [(poly, ar) for poly, ar, en in named] + [(g, ar.replace('حوض ', '', 1)) for g, ar, *_ in exp_basins]
btree = STRtree([b[0] for b in all_basins])
def basin_of(g):
    pt = g.interpolate(0.5, normalized=True)
    for j in btree.query(pt):
        if all_basins[j][0].contains(pt): return all_basins[j][1]
    return all_basins[btree.nearest(pt)][1]   # reach in a gap between basin sets: nearest basin
# Expanded-scope estimate for reaches outside the legacy FSI grid: 8 factor ratings per reach from GEE
# (RASD_wadi_factors_expanded.js) + soil (FAO DSMW) and lithology (SGS) at the reach midpoint, same AHP weights;
# then linearly calibrated to the legacy reach FSI on the reaches that have both (see printed r).
import pandas as pd, re
FX = ROOT/'research-toolkit/data/hydrosheds/RASD_wadi_factors_expanded.csv'
GX = pd.read_csv(FX).set_index('REACH_ID') if FX.exists() else None
WT = {f['key']: f['recorded_weight_pct'] for f in m['factors']}
soil = [(sg.shape(f['geometry']).buffer(0), {1:1,2:2,3:4,4:5}[f['properties']['hsg']]) for f in json.load(open(ROOT/'data/web/soil_dsmw.json'))['features']]
LR = [(1, r'alluv|wadi|gravel|\bsand\b|sands\b|aeolian|eolian|dune|unconsolidated|surficial|quaternary deposit|fan deposit|terrace|colluv'),
      (2, r'sandstone|conglomerat|limestone|dolomite|calcrete|arkos|grit|marl|coral|reef'),
      (4, r'shale|siltstone|claystone|mudstone|\bclay|sabkh|evaporit|gypsum|schist|phyllite|slate|gneiss|amphibolite|marble|metasediment|serpentin'),
      (3, r'basalt|harrat|lava|tuff|volcan|andesite|rhyolite|dacite|ignimbrite|pyroclast'),
      (5, r'granit|granodior|diorit|gabbro|tonalit|syenit|monzo|trondhjem|plutonic|intrusive|batholith|pluton|quartz diorite|norite')]
def lclass(pr):
    t = ' | '.join(str(pr.get(k,'')) for k in ('Litho_FMLY','Gross_Lith','Main_Litho')).lower()
    return next((c for c, pat in LR if re.search(pat, t)), 4)
geo = []
for gp in sorted((ROOT/'data/web').glob('geology_source_20261222_*_packed.json')):
    d = json.loads(gzip.decompress(base64.b64decode(json.loads(gp.read_text())['data'])))
    geo += [(sg.shape(f['geometry']).buffer(0), lclass(f['properties'])) for f in d['features']]
stree, gtree = STRtree([a for a,_ in soil]), STRtree([a for a,_ in geo])
def at(tree, lst, pt):
    for j in tree.query(pt):
        if lst[j][0].contains(pt): return lst[j][1]
    return None
def est_raw(f, g):
    if GX is None or p_id(f) not in GX.index: return None
    r = GX.loc[p_id(f)]; pt = g.interpolate(0.5, normalized=True)
    v = {k: float(r['r_'+k]) for k in ('elev','slope','dist_stream','drain_dens','rain','twi','lulc','curv')}
    v['soil'] = at(stree, soil, pt); v['litho'] = at(gtree, geo, pt)
    v = {k: x for k, x in v.items() if x is not None}
    return sum(WT[k]*x for k, x in v.items()) / sum(WT[k] for k in v)
p_id = lambda f: f['properties']['REACH_ID']
pairs = []
for f in feats:
    g = sg.shape(f['geometry'])
    if g.is_empty: continue
    f['_e'] = est_raw(f, g); f['_l'] = fsi_of(g)[0]
    if f['_e'] is not None and f['_l'] is not None: pairs.append((f['_e'], f['_l']))
if pairs:
    E_, L_ = np.array(pairs).T; CAL = np.polyfit(E_, L_, 1); rr = np.corrcoef(E_, L_)[0,1]
    pred = np.polyval(CAL, E_); ca = (np.digitize(pred, br[1:-1]) == np.digitize(L_, br[1:-1])).mean()
    w1 = (abs(np.digitize(pred, br[1:-1]) - np.digitize(L_, br[1:-1])) <= 1).mean()
    print(f'calibration on {len(pairs)} reaches: r={rr:.2f}, fit={CAL.round(3)}, same class {ca:.0%}, within one class {w1:.0%}')
    json.dump({'n':len(pairs),'r':round(rr,3),'slope':round(CAL[0],4),'intercept':round(CAL[1],4),'same_class':round(ca,3),'within_one':round(w1,3)},
              open(ROOT/'research-toolkit/results_now/fsi_stats_pilot151k/wadi_expanded_calibration.json','w'))
out = []
for i, f in enumerate(feats):
    p = f['properties']; g = sg.shape(f['geometry'])
    if g.is_empty: continue
    gs = g.simplify(0.0015, preserve_topology=False)
    lines = [gs] if gs.geom_type=='LineString' else list(getattr(gs,'geoms',[]))
    coords = [[[round(x,3),round(y,3)] for x,y in ln.coords] for ln in lines if ln.length>0]
    if not coords: continue
    s, c = fsi_of(g); fe = None
    if s is None and f.get('_e') is not None and pairs:
        s = round(float(np.polyval(CAL, f['_e'])), 2); c = int(np.digitize(s, br[1:-1]) + 1); fe = 1
    nm = sysname.get(p['BB_ID'])
    out.append({'type':'Feature','geometry':{'type':'MultiLineString','coordinates':coords},
      'properties':{k:v for k,v in {'s':p['BB_ID'],'o':p['RIV_ORD'],'L':round(p['LENGTH_KM'],1),'A':round(p['UPLAND_SKM']),
        'Q':round(p['DIS_AV_CMS'],3),'f':s,'c':c,'fe':fe,'ar':nm[0] if nm else None,'en':nm[1] if nm else None,
        'ns':nm[2] if nm else None,'bas':(None if nm else basin_of(g)),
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
