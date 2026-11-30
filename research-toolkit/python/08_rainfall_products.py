"""WP5 – Validate CHIRPS / ERA5-Land / IMERG against the 26 gauges, pick the best product per station,
extend each gauge series to 2025 with quantile-mapped satellite data, and recompute trends + return periods.
Inputs: data/Rainfall_Stations_Makkah_Region.xlsx (MEWA daily), data/rain_CHIRPS.csv, data/rain_ERA5Land.csv, data/rain_IMERG.csv (GEE 04)
Outputs: tables/Table_product_validation.csv, data/gauges_daily_extended.csv, tables/Table_return_periods_extended.csv, tables/Table_trends_extended.csv
"""
import numpy as np, pandas as pd
import config as C, hydrostats as H
XL = C.DATA / 'Rainfall_Stations_Makkah_Region.xlsx'
d = pd.read_excel(XL, 'Daily_Rainfall'); d['date'] = pd.to_datetime(d['Date'])
G = d.drop(columns=['Date']).melt('date', var_name='col', value_name='gauge'); G['code'] = G.col.str.split(' ').str[0]; G = G.dropna(subset=['gauge'])[['date', 'code', 'gauge']]
q = pd.read_excel(XL, 'Data_Quality'); okyrs = q[q['Used in statistics'] == 'Yes'][['Station code', 'Year']].rename(columns={'Station code': 'code', 'Year': 'year'})
P = {}
for name in ['CHIRPS', 'ERA5Land', 'IMERG']:
    f = C.DATA / f'rain_{name}.csv'
    if f.exists(): t = pd.read_csv(f, parse_dates=['date']); P[name] = t.rename(columns={'value': name})
if not P: raise SystemExit('Put the GEE exports rain_CHIRPS.csv / rain_ERA5Land.csv / rain_IMERG.csv in data/.')

def kge(s, o):
    r = np.corrcoef(s, o)[0, 1]; return 1 - np.sqrt((r - 1) ** 2 + (s.std() / o.std() - 1) ** 2 + (s.mean() / o.mean() - 1) ** 2)
def cat(s, o, thr):
    h = ((s >= thr) & (o >= thr)).sum(); m = ((s < thr) & (o >= thr)).sum(); fa = ((s >= thr) & (o < thr)).sum()
    return h / max(h + m, 1), fa / max(h + fa, 1), h / max(h + m + fa, 1)
rows = []
for name, t in P.items():
    M = G.merge(t, on=['date', 'code']).dropna()
    for code, g in M.groupby('code'):
        s, o = g[name].values, g.gauge.values
        if len(g) < 365 or o.std() == 0: continue
        pod1, far1, csi1 = cat(s, o, 1); pod10, far10, csi10 = cat(s, o, 10)
        am = g.assign(y=g.date.dt.year).groupby('y')[[name, 'gauge']].max()
        rows.append(dict(product=name, code=code, n_days=len(g), bias_pct=round((s.sum() / o.sum() - 1) * 100, 1), RMSE=round(float(np.sqrt(np.mean((s - o) ** 2))), 2),
                         r=round(float(np.corrcoef(s, o)[0, 1]), 3), KGE=round(float(kge(s, o)), 3), POD1=round(pod1, 3), FAR1=round(far1, 3), CSI1=round(csi1, 3),
                         POD10=round(pod10, 3), FAR10=round(far10, 3), CSI10=round(csi10, 3), AM_r=round(float(am.corr().iloc[0, 1]), 3), AM_bias_pct=round((am[name].mean() / am.gauge.mean() - 1) * 100, 1)))
V = pd.DataFrame(rows); (C.OUT / 'tables').mkdir(exist_ok=True); V.to_csv(C.OUT / 'tables' / 'Table_product_validation.csv', index=False)
print(V.groupby('product')[['bias_pct', 'RMSE', 'r', 'KGE', 'CSI1', 'CSI10', 'AM_r', 'AM_bias_pct']].median().round(3).to_string())
V['score'] = V.groupby('code').KGE.rank(ascending=False) + V.groupby('code').CSI10.rank(ascending=False) + V.groupby('code').AM_r.rank(ascending=False)
bestp = V.loc[V.groupby('code').score.idxmin()].set_index('code')['product']; print('Best product per station:', bestp.value_counts().to_dict())

# ---- extension with empirical quantile mapping (wet days, per station) trained on the overlap period
ext = []
for code, prod in bestp.items():
    g = G[G.code == code].set_index('date').gauge; t = P[prod][P[prod].code == code].set_index('date')[prod]
    ov = pd.concat([g, t], axis=1, join='inner').dropna(); ov.columns = ['o', 's']
    qs = np.linspace(0, 1, 201); qo = np.quantile(ov.o, qs); qsim = np.quantile(ov.s, qs)
    after = t[t.index > g.index.max()]
    corr = np.interp(after.values, qsim, qo)
    corr = np.where(after.values > qsim[-1], after.values * qo[-1] / max(qsim[-1], 1e-6), corr)   # beyond the calibration range: scale by ratio
    ext.append(pd.DataFrame(dict(date=g.index, code=code, rain=g.values, source='gauge')))
    ext.append(pd.DataFrame(dict(date=after.index, code=code, rain=np.round(corr, 1), source=f'{prod} (QM)')))
E = pd.concat(ext); E.to_csv(C.DATA / 'gauges_daily_extended.csv', index=False)
E['year'] = E.date.dt.year
E = E.merge(okyrs.assign(okflag=1), on=['code', 'year'], how='left')
E = E[(E.source != 'gauge') | (E.okflag == 1)]            # gauge years must be complete; satellite years always complete
RP, TR = [], []
for code, g in E.groupby('code'):
    am = g.groupby('year').rain.max(); tot = g.groupby('year').rain.sum(); last = int(g.year.max())
    res, best = H.analyse(am.values); gev = res.get('GEV-LMom', res['Gumbel-LMom'])
    RP.append(dict(code=code, n_years=len(am), period=f'{int(am.index.min())}–{last}', best_fit=best, **{f'T{t}': v for t, v in zip(H.T, gev['RL'])},
                   T100_CI90=gev.get('CI90', [[None, None]])[-1], AD_GEV=gev['AD'], valid=len(am) >= 15))
    for nm, s in [('annual_total', tot), ('annual_max', am)]:
        r = H.trend(s.values)
        if r: TR.append(dict(code=code, series=nm, **r))
pd.DataFrame(RP).to_csv(C.OUT / 'tables' / 'Table_return_periods_extended.csv', index=False)
pd.DataFrame(TR).to_csv(C.OUT / 'tables' / 'Table_trends_extended.csv', index=False)
print('✓ extended to', int(E.year.max()), '– tables written')
