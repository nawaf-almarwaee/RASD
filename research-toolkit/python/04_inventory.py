"""WP1 – Build the flood / non-flood sample.
Inputs: data/S1_flood_points_*.csv (from GEE 01), data/flood_records_manual.csv (template in templates/),
        outputs/factors/*.tif, data/watersheds.shp (optional, for basin folds).
Rules: duplicates closer than 60 m merged; non-flood points drawn at random inside the study area but
       ≥ NONFLOOD_BUFFER_M from any flood point AND ≥ MIN_DIST_STREAM_M from a wadi channel; 1:1 ratio.
Spatial CV folds: by basin (if watersheds.shp exists) else 5-km blocks grouped into K folds.
Output: outputs/inventory_samples.csv (+ Table_inventory_by_event.csv)
"""
import glob, numpy as np, pandas as pd, rasterio
from rasterio.warp import transform as wtransform
from scipy.spatial import cKDTree
import config as C
NONFLOOD_BUFFER_M = 1000; MIN_DIST_STREAM_M = 500; K = 5; rng = np.random.default_rng(C.RANDOM_STATE)
FD = C.OUT / 'factors'; TD = C.OUT / 'tables'; TD.mkdir(exist_ok=True)

def load_points():
    parts = []
    for f in glob.glob(str(C.DATA / 'S1_flood_points_*.csv')):
        d = pd.read_csv(f); parts.append(d[['event_id', 'date', 'lat', 'lon', 'source', 'method', 'accuracy_m']])
    man = C.DATA / 'flood_records_manual.csv'
    if man.exists():
        d = pd.read_csv(man)
        required = {'event_id', 'date', 'lat', 'lon', 'source', 'method', 'accuracy_m', 'verified'}
        missing = required - set(d.columns)
        if missing:
            raise SystemExit(f'Manual flood inventory missing required fields: {sorted(missing)}')
        # Manual/news records are not training labels unless independently verified.
        verified = d['verified'].astype(str).str.strip().str.lower().isin({'yes', 'true', '1', 'verified'})
        d = d.loc[verified].copy()
        if not d.empty:
            parts.append(d[['event_id', 'date', 'lat', 'lon', 'source', 'method', 'accuracy_m']])
    if not parts: raise SystemExit('No verified flood points found. Unverified manual/news records are deliberately excluded from model training.')
    P = pd.concat(parts, ignore_index=True).dropna(subset=['lat', 'lon', 'accuracy_m'])
    P = P[np.isfinite(P['lat']) & np.isfinite(P['lon']) & np.isfinite(P['accuracy_m'])]
    P = P[(P['lat'].between(-90, 90)) & (P['lon'].between(-180, 180)) & (P['accuracy_m'] > 0)]
    if P.empty: raise SystemExit('No valid flood points remain after coordinate/accuracy checks.')
    return P

def main():
    P = load_points()
    with rasterio.open(FD / 'elev.tif') as s: prof = s.profile; tr = s.transform; crs = s.crs; valid = np.isfinite(s.read(1))
    x, y = wtransform('EPSG:4326', crs, P.lon.tolist(), P.lat.tolist()); P['x'] = x; P['y'] = y
    # merge duplicates (< 60 m)
    t = cKDTree(P[['x', 'y']].values); keep = np.ones(len(P), bool)
    for i, j in sorted(t.query_pairs(60)):
        if keep[i] and keep[j]: keep[j] = False
    P = P[keep].reset_index(drop=True); P['label'] = 1
    print('Flood points:', len(P)); print(P.groupby('event_id').size())
    # candidate non-flood cells
    with rasterio.open(FD / 'dist_stream.tif') as s: ds = s.read(1)
    rows, cols = np.where(valid & (ds >= MIN_DIST_STREAM_M))
    if len(rows) == 0: raise SystemExit('No valid non-flood candidate cells satisfy the stream-distance rule.')
    pick = rng.choice(len(rows), min(len(rows), len(P) * 20), replace=False)
    cx, cy = rasterio.transform.xy(tr, rows[pick], cols[pick]); cand = np.c_[cx, cy]
    d, _ = t.query(cand); cand = cand[d >= NONFLOOD_BUFFER_M]
    if len(cand) == 0: raise SystemExit('No non-flood candidates remain after applying the flood buffer.')
    cand = cand[rng.choice(len(cand), min(len(cand), len(P)), replace=False)]
    lon, lat = wtransform(crs, 'EPSG:4326', cand[:, 0].tolist(), cand[:, 1].tolist())
    N = pd.DataFrame(dict(event_id='non-flood', date='', lat=lat, lon=lon, source='random (buffered)', method='sampling', accuracy_m=30, x=cand[:, 0], y=cand[:, 1], label=0))
    S = pd.concat([P, N], ignore_index=True)
    # factor values
    for f in sorted(FD.glob('*.tif')):
        with rasterio.open(f) as s: S[f.stem] = [v[0] for v in s.sample(zip(S.x, S.y))]
    # spatial folds
    if C.BASINS.exists():
        import geopandas as gpd
        b = gpd.read_file(C.BASINS).to_crs(crs).reset_index(); pts = gpd.GeoDataFrame(S, geometry=gpd.points_from_xy(S.x, S.y), crs=crs)
        j = gpd.sjoin(pts, b[['index', 'geometry']], how='left', predicate='within'); S['block'] = j['index'].fillna(-1).astype(int).values
    else:
        S['block'] = (np.floor(S.x / 5000).astype(int) * 100000 + np.floor(S.y / 5000).astype(int))
    ub = S.block.unique(); rng.shuffle(ub); fold_of = {b: i % K for i, b in enumerate(ub)}; S['fold'] = S.block.map(fold_of)
    missing_factors = sorted(set(C.AHP_FACTORS) - set(S.columns))
    if missing_factors:
        raise SystemExit(f'Missing required factor rasters/samples: {missing_factors}')
    S = S.dropna(subset=C.AHP_FACTORS)
    if S.empty or S.label.nunique() < 2:
        raise SystemExit('Inventory has no complete samples for both flood and non-flood classes.')
    S.to_csv(C.OUT / 'inventory_samples.csv', index=False)
    S[S.label == 1].groupby(['event_id', 'method']).agg(points=('label', 'size'), date=('date', 'first'), mean_accuracy_m=('accuracy_m', 'mean')).to_csv(TD / 'Table_inventory_by_event.csv')
    print(f'✓ {int(S.label.sum())} flood + {int((S.label == 0).sum())} non-flood samples, {S.block.nunique()} spatial blocks in {K} folds')

if __name__ == '__main__': main()
