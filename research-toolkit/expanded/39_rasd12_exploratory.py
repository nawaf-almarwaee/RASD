"""RASD12 EXPLORATORY run on the GEE candidate export (31 Dec 2026). NOT the approved production model.
- 12 factor ratings at sample points (10 from GEE + soil FAO DSMW + lithology SGS at the point).
- VIF on random-background ratings (unlabelled locations describe the landscape, not absence).
- Weights: AHP-draft (legacy recorded AHP weights scaled to 80% + HAND 10% + distance to major wadis 10%;
  not a reviewed 12x12 pairwise matrix), CRITIC, ENTROPY, HYBRID (0.5 AHP-draft + 0.5 CRITIC).
  FAHP needs the supervisor's fuzzy pairwise matrix -> not run.
- Aggregations: the 7 of mcda12.py (WLC, WASPAS, TOPSIS, VIKOR, EDAS, GRA, PROMETHEE).
- Evaluation: ROC-AUC of Sentinel-1 flood CANDIDATES vs S1 non-detection CANDIDATES of the same events,
  events with >= 20 flood candidates only, plus leave-one-event-out spread. Labels are unreviewed.
Usage: python3 39_rasd12_exploratory.py
"""
import json, re, gzip, base64, sys
from pathlib import Path
import numpy as np, pandas as pd
from shapely.geometry import shape, Point
from shapely.strtree import STRtree
from sklearn.metrics import roc_auc_score
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import mcda12 as m
OUT = ROOT/'research-toolkit/results_now/rasd12_exploratory'
d = pd.read_csv(ROOT/'research-toolkit/data/rasd12/RASD12_candidates_UNREVIEWED.csv')
qc = {}
# export issues found on 31 Dec: dist_major beyond the 1024-px (92.16 km) transform window is unbounded; drain_dens is all zero
qc['dist_major_capped_rows'] = int((d.dist_major > 92160).sum()); d['dist_major'] = d.dist_major.clip(upper=92160)
qc['drain_dens_all_zero'] = bool((d.drain_dens == 0).all())
soil = [(shape(f['geometry']).buffer(0), {1:1,2:2,3:4,4:5}[f['properties']['hsg']]) for f in json.load(open(ROOT/'data/web/soil_dsmw.json'))['features']]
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
    g = json.loads(gzip.decompress(base64.b64decode(json.loads(gp.read_text())['data'])))
    geo += [(shape(f['geometry']).buffer(0), lclass(f['properties'])) for f in g['features']]
def lookup(lst, pts):
    tr = STRtree([a for a,_ in lst]); out = []
    for p in pts:
        v = None
        for j in tr.query(p):
            if lst[j][0].contains(p): v = lst[j][1]; break
        if v is None:   # point in a gap of the source layer: nearest polygon within 10 km, flagged in qc
            j = tr.nearest(p); v = lst[j][1] if lst[j][0].distance(p) < 0.09 else None; NEAR[0] += v is not None
        out.append(v)
    return out
pts = [Point(xy) for xy in zip(d.lon, d.lat)]
NEAR=[0]; d['soil'] = lookup(soil, pts); qc['soil_nearest_fill'] = NEAR[0]
NEAR=[0]; d['litho'] = lookup(geo, pts); qc['litho_nearest_fill'] = NEAR[0]
qc['soil_missing'] = int(d.soil.isna().sum()); qc['litho_missing'] = int(d.litho.isna().sum())
d = d.dropna(subset=['soil','litho']).reset_index(drop=True)
WC = {10:1,20:2,30:2,40:3,50:5,60:4,70:1,80:5,90:5,95:3,100:2}
RULES = {'elev':([286.40,716.11,1133.59,1589.94],-1),'hand':([5,10,20,40],-1),'slope':([2,5,10,20],-1),'curv':([-0.5,-0.05,0.05,0.5],-1),
         'twi':([7.942,10.332,12.725,16.101],1),'dist_stream':([100,250,500,1000],-1),'dist_major':([1000,2500,5000,10000],-1),
         'drain_dens':([0.643,1.720,5.004,11.558],1),'rain':([74.08,98.73,121.11,152.71],1)}
R = pd.DataFrame(index=d.index)
for k,(b,s) in RULES.items():
    a = 1 + np.searchsorted(b, d[k].values, side='right'); R[k] = a if s == 1 else 6 - a
R['lulc'] = d.lulc.map(WC).fillna(2).astype(int); R['soil'] = d.soil.astype(int); R['litho'] = d.litho.astype(int)
X = R[list(m.FACTORS)].values.astype(float)
bg = (d.candidate_label == -1).values
ev = d.event.values; lab = d.candidate_label.values
cnt = d[d.candidate_label == 1].event.value_counts()
keep_ev = sorted(cnt[cnt >= 20].index); qc['events_used'] = {e: int(cnt[e]) for e in keep_ev}
qc['events_dropped_lt20_flood_candidates'] = sorted(set(d.event[d.candidate_label >= 0]) - set(keep_ev))
evalm = np.isin(ev, keep_ev) & (lab >= 0)
# VIF on landscape (random background); drain_dens constant -> None
vif = dict(zip(m.FACTORS, m.vif(X[bg])))
leg = {f['key']: f['recorded_weight_pct'] for f in json.load(open(ROOT/'data/geolab/manifest.json'))['factors']}
ahp_d = np.array([leg.get(k, 0) * .8 / 100 if k not in ('hand','dist_major') else .10 for k in m.FACTORS])
if qc['drain_dens_all_zero']: ahp_d[m.FACTORS.index('drain_dens')] = 0
W = {'AHP-draft': m.positive_weights(ahp_d), 'CRITIC': m.critic(X[bg]), 'ENTROPY': m.entropy(X[bg])}
W['HYBRID'] = m.hybrid(W['AHP-draft'], W['CRITIC'], .5)
P = dict(waspas_lambda=.5, vikor_v=.5, gra_zeta=.5, promethee_q=0, promethee_p=2)
AGG = ['WLC','WASPAS','TOPSIS','VIKOR','EDAS','GRA','PROMETHEE']
rows = []; full = np.flatnonzero(bg | evalm); Xf = X[full]
for wn, w in W.items():
    for a in AGG:
        s = np.full(len(X), np.nan); s[full] = m.aggregate(Xf, w, a, **{k: v for k, v in P.items()})
        y = lab[evalm]; auc = roc_auc_score(y, s[evalm])
        per = [roc_auc_score(lab[evalm & (ev == e)], s[evalm & (ev == e)]) for e in keep_ev]
        rows.append({'weights': wn, 'aggregation': a, 'auc': round(auc, 3), 'auc_event_min': round(min(per), 3), 'auc_event_max': round(max(per), 3)})
res = pd.DataFrame(rows).sort_values('auc', ascending=False)
single = {k: round(max(roc_auc_score(lab[evalm], X[evalm, i]), 1 - roc_auc_score(lab[evalm], X[evalm, i])) if np.ptp(X[evalm, i]) else .5, 3) for i, k in enumerate(m.FACTORS)}
dirn = {k: ('as rated' if roc_auc_score(lab[evalm], X[evalm, i]) >= .5 else 'REVERSED') if np.ptp(X[evalm, i]) else '—' for i, k in enumerate(m.FACTORS)}
out = {'status': 'EXPLORATORY — unreviewed candidate labels, not an approved model', 'qc': qc,
       'n_points_used': int(len(d)), 'n_eval_flood': int((lab[evalm] == 1).sum()), 'n_eval_nondetect': int((lab[evalm] == 0).sum()),
       'vif': {k: (None if v is None else round(v, 2)) for k, v in vif.items()},
       'weights': {wn: dict(zip(m.FACTORS, np.round(w, 4).tolist())) for wn, w in W.items()},
       'single_factor_auc': single, 'single_factor_direction': dirn, 'parameters': P, 'models': res.to_dict('records')}
json.dump(out, open(OUT/'rasd12_exploratory.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps({k: out[k] for k in ('qc','n_eval_flood','n_eval_nondetect','vif','single_factor_auc','single_factor_direction')}, ensure_ascii=False, indent=0))
print(res.to_string(index=False))
for wn, w in W.items(): print(wn, dict(zip(m.FACTORS, np.round(w, 3))))
