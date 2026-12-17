"""WP5/WP6 – Station rainfall after 2018 (NOAA GSOD, 2014–Aug 2025) supplied by the supervisor.

Inputs  data/gsod/gsod_daily_2014_2025.csv   (station, date, rain_mm, gsod_flag, flag_meaning, chirps_mm)
        templates/flood_events_dated.csv (dated floods from the documented inventory, 2014 onwards)
Outputs outputs/tables/Table_gsod_event_check.csv  – max reported station rain within ±1 day of every dated flood
        outputs/tables/Table_gsod_summary.csv       – reporting completeness per station
        outputs/figures/Fig_gsod_vs_chirps.png       – monthly station vs CHIRPS scatter

Caveat (state it in the paper): GSOD flag 'I' means no precipitation report (0 presumed). Those days are treated as
MISSING, not dry. Flag 'E'/'F' = 12-h totals, which can under-record the daily amount.
"""
import pandas as pd, matplotlib.pyplot as plt
import config as C

def main():
    d = pd.read_csv(C.DATA / 'gsod' / 'gsod_daily_2014_2025.csv', parse_dates=['date'])
    rep = d[d.gsod_flag != 'I']
    s = d.groupby('station').agg(first=('date', 'min'), last=('date', 'max'), days=('date', 'size'))
    s['reported_days'] = rep.groupby('station').size(); s['wet_days'] = rep[rep.rain_mm > 0].groupby('station').size()
    s['max_mm'] = rep.groupby('station').rain_mm.max(); s['pct_reported'] = (100 * s.reported_days / s.days).round(1)
    (C.OUT / 'tables').mkdir(exist_ok=True); s.to_csv(C.OUT / 'tables' / 'Table_gsod_summary.csv')
    ev = pd.read_csv(C.ROOT / 'templates' / 'flood_events_dated.csv', parse_dates=['date'])[['date', 'city', 'source']]
    rows = []
    for _, e in ev.drop_duplicates('date').iterrows():
        w = rep[(rep.date >= e.date - pd.Timedelta(days=1)) & (rep.date <= e.date + pd.Timedelta(days=1))]
        top = w.loc[w.rain_mm.idxmax()] if len(w) and w.rain_mm.notna().any() else None
        rows.append(dict(date=e.date.date(), city=e.city, max_station_mm=None if top is None else top.rain_mm,
                         station=None if top is None else top.station,
                         chirps_max_mm=d[(d.date >= e.date - pd.Timedelta(days=1)) & (d.date <= e.date + pd.Timedelta(days=1))].chirps_mm.max(),
                         confirmed=bool(top is not None and top.rain_mm >= 20),
                         note='after GSOD record ends' if e.date > d.date.max() else ''))
    t = pd.DataFrame(rows); t.to_csv(C.OUT / 'tables' / 'Table_gsod_event_check.csv', index=False); print(t.to_string(index=False))
    m = pd.read_csv(C.DATA / 'gsod' / 'gsod_monthly_2014_2025.csv')
    m = m[m.iloc[:, 10].astype(str).str.lower().isin(['oui', 'yes', 'true'])]
    fig, ax = plt.subplots(figsize=(5, 5)); ax.scatter(m.iloc[:, 4], m.iloc[:, 11], s=10, alpha=.6)
    lim = max(m.iloc[:, 4].max(), m.iloc[:, 11].max()); ax.plot([0, lim], [0, lim], 'k--', lw=.8)
    ax.set_xlabel('GSOD station (mm/month)'); ax.set_ylabel('CHIRPS (mm/month)'); ax.set_title('Monthly rainfall 2014–2025')
    fig.tight_layout(); fig.savefig(C.FIG / 'Fig_gsod_vs_chirps.png', dpi=200); print('Saved tables and figure.')

if __name__ == '__main__': main()
