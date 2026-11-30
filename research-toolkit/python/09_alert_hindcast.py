"""WP6 – Hindcast verification of the dynamic Flood Risk Index (core novelty).
For every city and day in the verification period, the forecasts issued 1, 2 and 3 days before are taken from the
Open-Meteo Previous Runs API (archive from January 2024) for ECMWF IFS, GFS and ICON (+ multi-model consensus).
Alerts:  (a) rainfall-only  → alert if 24-h forecast rain ≥ θ
         (b) FRI            → alert if  S_norm × rain ≥ θ   where S_norm = susceptibility class / 5   (and the platform matrix)
Scores (contingency tables, city-days): POD, FAR, CSI, HSS, TSS – per model × lead time × rule.  θ is optimised for CSI
on one year and tested on the other (2-fold by year) to avoid in-sample optimism.
Inputs: templates/cities.csv  (city, lat, lon, susc)   – susc = 1–5 from the final FSI (zonal max within 2 km)
        templates/flood_days.csv (date, city, source)   – observed flood/flash-flood impact days (≥ 2024)
Outputs: tables/Table5_alert_verification.csv, figures/Fig9_alert_verification.png, figures/Fig10_case_7Dec2025.png
Run:  python 09_alert_hindcast.py            (downloads & caches to data/hindcast_cache/)
      python 09_alert_hindcast.py --synthetic (offline test with random data)
"""
import sys, json, time, hashlib, urllib.request, urllib.parse, numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import config as C
START, END = '2024-01-01', '2025-12-31'
MODELS = {'ECMWF': 'ecmwf_ifs025', 'GFS': 'gfs_seamless', 'ICON': 'icon_seamless'}
LEADS = [1, 2, 3]
URLS = ['https://previous-runs-api.open-meteo.com/v1/forecast', 'https://historical-forecast-api.open-meteo.com/v1/forecast']
CACHE = C.DATA / 'hindcast_cache'; CACHE.mkdir(parents=True, exist_ok=True)
SYN = '--synthetic' in sys.argv
cities = pd.read_csv(C.ROOT / 'templates' / 'cities.csv'); floods = pd.read_csv(C.ROOT / 'templates' / 'flood_days.csv', parse_dates=['date'])
ALLOW_PROVISIONAL = '--allow-provisional-susceptibility' in sys.argv
if not {'city', 'lat', 'lon', 'susc', 'susc_source'}.issubset(cities.columns):
    raise SystemExit('cities.csv must include city, lat, lon, susc and susc_source.')
provisional = cities.susc_source.astype(str).str.contains('provisional', case=False, na=False)
if provisional.any() and not ALLOW_PROVISIONAL:
    raise SystemExit('Hindcast stopped: city susceptibility values are marked provisional. Replace them with zonal FSI values before verification, or explicitly run --allow-provisional-susceptibility for a clearly labelled exploratory test.')
if not cities.susc.between(1, 5).all(): raise SystemExit('All susceptibility values must be in the 1–5 range.')

def fetch(city, lat, lon, model):
    f = CACHE / f'{city}_{model}.json'
    if f.exists(): return json.load(open(f))
    var = ','.join(['precipitation'] + [f'precipitation_previous_day{l}' for l in LEADS])
    q = dict(latitude=lat, longitude=lon, hourly=var, models=MODELS[model], start_date=START, end_date=END, timezone='Asia/Riyadh')
    for u in URLS:
        try:
            with urllib.request.urlopen(u + '?' + urllib.parse.urlencode(q), timeout=120) as r: js = json.load(r)
            json.dump(js, open(f, 'w')); time.sleep(1.5); return js
        except Exception as e: print('  ', u.split('/')[2], 'failed:', e)
    raise SystemExit('Download failed – check internet / API limits and re-run (cached files are kept).')

def daily_table():
    rows = []
    for _, c in cities.iterrows():
        for m in MODELS:
            if SYN:
                seed = int.from_bytes(hashlib.sha256(f'{c.city}|{m}|RASD-synthetic-v1'.encode()).digest()[:4], 'big')
                rng = np.random.default_rng(seed); days = pd.date_range(START, END)
                base = rng.gamma(.08, 12, len(days)); fl = floods[floods.city == c.city].date
                base[days.isin(fl)] += rng.gamma(3, 12, days.isin(fl).sum())
                for L in [0] + LEADS:
                    rows.append(pd.DataFrame(dict(date=days, city=c.city, model=m, lead=L, rain=np.maximum(base * rng.lognormal(0, .25 + .15 * L, len(days)), 0))))
                continue
            js = fetch(c.city, c.lat, c.lon, m); h = pd.DataFrame(js['hourly']); h['date'] = pd.to_datetime(h.time).dt.normalize()
            for L in [0] + LEADS:
                col = 'precipitation' if L == 0 else f'precipitation_previous_day{L}'
                if col in h: rows.append(h.groupby('date')[col].sum(min_count=18).rename('rain').reset_index().assign(city=c.city, model=m, lead=L))
    D = pd.concat(rows); cons = D.groupby(['date', 'city', 'lead']).rain.mean().reset_index().assign(model='Consensus')
    D = pd.concat([D, cons]); D['obs'] = D.set_index(['date', 'city']).index.isin(floods.set_index(['date', 'city']).index).astype(int)
    return D.merge(cities[['city', 'susc']], on='city')

def scores(a, o):
    h = int(((a == 1) & (o == 1)).sum()); m = int(((a == 0) & (o == 1)).sum()); f = int(((a == 1) & (o == 0)).sum()); n = int(((a == 0) & (o == 0)).sum())
    N = h + m + f + n; pod = h / max(h + m, 1); far = f / max(h + f, 1); csi = h / max(h + m + f, 1); pofd = f / max(f + n, 1)
    exp = ((h + m) * (h + f) + (n + m) * (n + f)) / max(N, 1); hss = (h + n - exp) / max(N - exp, 1e-9)
    return dict(hits=h, misses=m, false_alarms=f, POD=round(pod, 3), FAR=round(far, 3), CSI=round(csi, 3), HSS=round(hss, 3), TSS=round(pod - pofd, 3))

def platform_level(s, mm):         # exactly the matrix used on the RASD website (riskLvl)
    r = 3 if mm >= 30 else 2 if mm >= 15 else 1 if mm >= 5 else 0
    if r == 0: return 0
    if r == 1: return 1 if s >= 4 else 0
    if r == 2: return (2 if s >= 4 else 1) if s >= 3 else 1
    return 2 if s >= 3 else 1

def main():
    D = daily_table(); D = D[D.lead > 0]; D['year'] = D.date.dt.year; D.to_csv(C.OUT / 'hindcast_city_days.csv', index=False)
    print('city-days:', len(D) // (len(LEADS) * (len(MODELS) + 1)), ' observed flood city-days:', int(D[(D.model == 'Consensus') & (D.lead == 1)].obs.sum()))
    thetas = np.r_[np.arange(1, 20, 1), np.arange(20, 61, 5)]; rows = []
    for (m, L), g in D.groupby(['model', 'lead']):
        for rule in ['rain-only', 'FRI']:
            v = g.rain.values * (g.susc.values / 5 if rule == 'FRI' else 1)
            # 2-fold by year: choose θ on one year, test on the other
            res = []
            for ytr in g.year.unique():
                tr, te = g.year.values == ytr, g.year.values != ytr
                if te.sum() == 0 or g.obs.values[tr].sum() == 0:
                    print(f'SKIP {m} lead={L} rule={rule} train_year={ytr}: no positive training events; no threshold fitted.')
                    continue
                th = max(thetas, key=lambda t: scores((v[tr] >= t).astype(int), g.obs.values[tr])['CSI'])
                res.append(((v[te] >= th).astype(int), g.obs.values[te], th))
            if not res:
                rows.append(dict(model=m, lead_days=L, rule=rule, theta='not estimable', hits=0, misses=0, false_alarms=0, POD=np.nan, FAR=np.nan, CSI=np.nan, HSS=np.nan, TSS=np.nan))
                continue
            a = np.concatenate([r[0] for r in res]); o = np.concatenate([r[1] for r in res])
            rows.append(dict(model=m, lead_days=L, rule=rule, theta=[float(r[2]) for r in res], **scores(a, o)))
        lv = np.array([platform_level(s, r) for s, r in zip(g.susc, g.rain)])
        rows.append(dict(model=m, lead_days=L, rule='platform matrix ≥ Watch', theta='fixed', **scores((lv >= 1).astype(int), g.obs.values)))
        rows.append(dict(model=m, lead_days=L, rule='platform matrix = Danger', theta='fixed', **scores((lv >= 2).astype(int), g.obs.values)))
    T = pd.DataFrame(rows); (C.OUT / 'tables').mkdir(exist_ok=True); T.to_csv(C.OUT / 'tables' / 'Table5_alert_verification.csv', index=False)
    print(T[T.rule.isin(['rain-only', 'FRI'])].pivot_table(index=['model', 'lead_days'], columns='rule', values='CSI').round(3).to_string())
    fig, ax = plt.subplots(1, 3, figsize=(14, 4.2))
    for a, sc in zip(ax, ['POD', 'FAR', 'CSI']):
        for (m, rule), g in T[T.rule.isin(['rain-only', 'FRI'])].groupby(['model', 'rule']):
            a.plot(g.lead_days, g[sc], marker='o', ls='-' if rule == 'FRI' else '--', label=f'{m} – {rule}')
        a.set_xticks(LEADS); a.set_xlabel('Lead time (days)'); a.set_title(sc); a.grid(alpha=.3)
    ax[0].legend(fontsize=7, ncol=2); fig.tight_layout(); fig.savefig(C.FIG / 'Fig9_alert_verification.png', dpi=200)
    # case study: 7 Dec 2025, Jeddah
    g = D[(D.city == cities.city.iloc[0]) & (D.date.between('2025-11-30', '2025-12-12'))]
    if len(g):
        fig, ax = plt.subplots(1, len(LEADS), figsize=(14, 3.8), sharey=True)
        for a, L in zip(ax, LEADS):
            for m, gg in g[g.lead == L].groupby('model'): a.plot(gg.date, gg.rain, marker='o', label=m)
            a.axvline(pd.Timestamp('2025-12-07'), color='k', ls=':'); a.set_title(f'{cities.city.iloc[0]} – forecasts issued {L} day(s) before'); a.tick_params(axis='x', rotation=45)
        ax[0].set_ylabel('24-h rain (mm)'); ax[0].legend(fontsize=8); fig.tight_layout(); fig.savefig(C.FIG / 'Fig10_case_7Dec2025_forecasts.png', dpi=200)
    print('✓ Table5 + Fig9/Fig10 written')

if __name__ == '__main__': main()
