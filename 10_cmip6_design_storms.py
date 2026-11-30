"""WP7 – Climate-change design storms from NEX-GDDP-CMIP6 (replaces the single Clausius–Clapeyron slider).
Method: for each gauge, model and scenario, GEV (L-moments) is fitted to annual maximum daily rainfall of the model's
historical (1985–2014) and future (2041–2070, 2071–2100) runs; the ratio of return levels (delta change) is applied to
the observed GEV return levels (extended series if available).  Ensemble median and 10–90 % range across models.
Exposure: the rainfall factor is scaled by the regional median change in mean annual rainfall and the AHP FSI is recomputed
with the baseline class breaks → % of area in High/Very high.
Inputs: data/cmip6_<MODEL>_<scenario>_<start>.csv (GEE 05), tables/Table_return_periods_extended.csv (08) or outputs/eva_summary (fallback)
Outputs: tables/Table_CMIP6_design_storms.csv, tables/Table_CMIP6_exposure.csv, figures/Fig_CMIP6_change.png
"""
import glob, re, numpy as np, pandas as pd, rasterio, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from lmoments3 import distr
import config as C
TT = [10, 50, 100]
files = glob.glob(str(C.DATA / 'cmip6_*.csv'))
if not files: raise SystemExit('Put the GEE 05 exports (cmip6_*.csv) in data/.')
def rl(am):
    p = distr.gev.lmom_fit(am); return np.array([distr.gev.ppf(1 - 1 / t, **p) for t in TT])
recs = []
for f in files:
    m = re.match(r'cmip6_(.+)_(historical|ssp\d+)_(\d{4})\.csv', f.split('/')[-1]); model, scen, y0 = m.group(1), m.group(2), int(m.group(3))
    d = pd.read_csv(f, parse_dates=['date']); d['year'] = d.date.dt.year
    for code, g in d.groupby('code'):
        am = g.groupby('year').pr.max().values; tot = g.groupby('year').pr.sum().mean()
        recs.append(dict(model=model, scen=scen, period=f'{y0}–{y0 + 29}' if scen != 'historical' else 'hist', code=code, RL=rl(am), mean_annual=tot))
R = pd.DataFrame(recs); H = R[R.scen == 'historical'].set_index(['model', 'code'])
obs_p = C.OUT / 'tables' / 'Table_return_periods_extended.csv'
OBS = pd.read_csv(obs_p).set_index('code') if obs_p.exists() else None
rows = []
for (sc, per), g in R[R.scen != 'historical'].groupby(['scen', 'period']):
    for code, gg in g.groupby('code'):
        ratios = np.array([r.RL / H.loc[(r.model, code)].RL for r in gg.itertuples() if (r.model, code) in H.index])
        dmean = np.array([r.mean_annual / H.loc[(r.model, code)].mean_annual for r in gg.itertuples() if (r.model, code) in H.index])
        if not len(ratios): continue
        med, lo, hi = np.median(ratios, 0), np.percentile(ratios, 10, 0), np.percentile(ratios, 90, 0)
        row = dict(scenario=sc, period=per, code=code, n_models=len(ratios), mean_annual_change_pct=round((np.median(dmean) - 1) * 100, 1))
        for i, t in enumerate(TT):
            row[f'T{t}_change_pct'] = round((med[i] - 1) * 100, 1); row[f'T{t}_change_p10_p90'] = f'{(lo[i]-1)*100:.0f} to {(hi[i]-1)*100:.0f}'
            if OBS is not None and code in OBS.index: row[f'T{t}_future_mm'] = round(float(OBS.loc[code, f'T{t}']) * med[i], 1)
        rows.append(row)
T = pd.DataFrame(rows); T.to_csv(C.OUT / 'tables' / 'Table_CMIP6_design_storms.csv', index=False)
print(T.groupby(['scenario', 'period'])[['mean_annual_change_pct', 'T10_change_pct', 'T100_change_pct']].median().to_string())
fig, ax = plt.subplots(figsize=(8, 4)); T.boxplot(column='T100_change_pct', by=['scenario', 'period'], ax=ax, rot=20)
ax.axhline(0, color='k', lw=.7); ax.set_ylabel('Change in 100-yr daily rainfall (%)'); ax.set_title('NEX-GDDP-CMIP6 ensemble median per gauge'); plt.suptitle(''); fig.tight_layout(); fig.savefig(C.FIG / 'Fig_CMIP6_change.png', dpi=200)
# ---- exposure under each scenario (needs 03 + 06 outputs)
try:
    W = pd.read_csv(C.OUT / 'tables' / 'AHP_weights.csv').set_index('factor').weight; br = pd.read_csv(C.OUT / 'tables' / 'AHP_class_breaks.csv').breaks.values
    rc = pd.read_csv(C.OUT / 'tables' / 'Table_reclassification.csv').set_index('factor')
    rb = [float(v) for v in rc.loc['rain', 'breaks'].split(',')]
    stack = {}
    for f in W.index:
        with rasterio.open(C.OUT / 'ratings' / f'{f}.tif') as s: stack[f] = s.read(1)
    with rasterio.open(C.OUT / 'factors' / 'rain.tif') as s: rain = s.read(1)
    def exposure(scale):
        rr = np.digitize(rain * scale, rb) + 1.0; st = dict(stack); st['rain'] = np.where(np.isfinite(rain), rr, np.nan)
        fsi = sum(W[f] / W.sum() * st[f] for f in W.index); v = np.isfinite(fsi); c = np.digitize(fsi[v], br) + 1
        return round(float(np.mean(c >= 4) * 100), 2)
    ex = [dict(scenario='baseline', period='obs', high_veryhigh_area_pct=exposure(1.0))]
    for (sc, per), g in T.groupby(['scenario', 'period']):
        ex.append(dict(scenario=sc, period=per, high_veryhigh_area_pct=exposure(1 + g.mean_annual_change_pct.median() / 100)))
    pd.DataFrame(ex).to_csv(C.OUT / 'tables' / 'Table_CMIP6_exposure.csv', index=False); print(pd.DataFrame(ex).to_string(index=False))
except Exception as e: print('Exposure step skipped (run 03 and 06 first):', e)
