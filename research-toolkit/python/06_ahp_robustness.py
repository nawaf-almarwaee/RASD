"""WP3 – AHP: weights from the pairwise matrix (one CSV per expert → geometric-mean aggregation), consistency,
FSI map, AUC, Monte-Carlo weight uncertainty (per-pixel class stability) and map-removal sensitivity.
Inputs: data/ahp_pairwise_*.csv (template: templates/ahp_pairwise_template.csv), outputs/ratings/*.tif, outputs/inventory_samples.csv
If no matrix is found the current platform weights are used (and the report says so).
"""
import glob, re, numpy as np, pandas as pd, rasterio, jenkspy, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from sklearn.metrics import roc_auc_score
import config as C
RD = C.OUT / 'ratings'; TD = C.OUT / 'tables'; TD.mkdir(exist_ok=True); MD = C.OUT / 'maps'; MD.mkdir(exist_ok=True)
RI = {1: 0, 2: 0, 3: .58, 4: .90, 5: 1.12, 6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49, 11: 1.51, 12: 1.48}
PLATFORM_W = dict(elev=13.67, dist_stream=13.67, slope=12.36, drain_dens=11.86, rain=11.86, twi=10.77, lulc=9.45, soil=7.14, litho=5.09, curv=4.12)
N_MC, PERT, DS = 1000, 0.20, 5        # Monte-Carlo runs, ±20 %, downsampling for the stability map (30 m × 5 = 150 m)
rng = np.random.default_rng(C.RANDOM_STATE)

def ahp(M):
    vals, vecs = np.linalg.eig(M); k = np.argmax(vals.real); w = np.abs(vecs[:, k].real); w /= w.sum()
    lam = vals[k].real; n = len(M); ci = (lam - n) / (n - 1); return w, lam, ci, ci / RI[n]

files = sorted(glob.glob(str(C.DATA / 'ahp_pairwise_*.csv')))
if files:
    def read_matrix(f):
        M = pd.read_csv(f, index_col=0, dtype=str); F_ = list(M.index)
        if list(M.columns) != F_: raise SystemExit(f'{f}: row and column factor names/order must match exactly')
        if len(F_) != 10 or set(F_) != set(C.AHP_FACTORS):
            raise SystemExit(f'{f}: expected exactly the ten configured AHP factors: {C.AHP_FACTORS}')
        A = np.full((len(F_), len(F_)), np.nan)
        def parse_value(value):
            value = str(value).strip()
            if not value: return np.nan
            if re.fullmatch(r'\d+(?:\.\d+)?\s*/\s*\d+(?:\.\d+)?', value):
                a, b = map(float, re.split(r'\s*/\s*', value)); return a / b
            try: return float(value)
            except ValueError: raise SystemExit(f'{f}: invalid pairwise value {value!r}')
        for i in range(len(F_)):
            for j in range(len(F_)):
                A[i, j] = parse_value(M.iloc[i, j])
        for i in range(len(F_)):
            if np.isnan(A[i, i]): A[i, i] = 1.0
            if not np.isclose(A[i, i], 1.0): raise SystemExit(f'{f}: diagonal values must equal 1')
        for i in range(len(F_)):
            for j in range(i + 1, len(F_)):
                if np.isnan(A[i, j]) and np.isnan(A[j, i]):
                    raise SystemExit(f'{f}: both reciprocal comparisons are missing for {F_[i]} / {F_[j]}')
                if np.isnan(A[i, j]): A[i, j] = 1.0 / A[j, i]
                elif np.isnan(A[j, i]): A[j, i] = 1.0 / A[i, j]
        if not np.isfinite(A).all() or (A <= 0).any(): raise SystemExit(f'{f}: all comparisons must be finite and positive')
        return pd.DataFrame(A, index=F_, columns=F_)
    Ms = [read_matrix(f) for f in files]; F = list(Ms[0].index)
    for M in Ms:
        A = M.values.astype(float)
        if not np.allclose(A * A.T, 1, atol=1e-8): raise SystemExit('AHP matrix must be reciprocal (a_ji = 1/a_ij)')
    G = np.exp(np.mean([np.log(M.loc[F, F].values.astype(float)) for M in Ms], axis=0))   # geometric mean of experts
    w, lam, ci, cr = ahp(G)
    norm = G / G.sum(axis=0)
    out = pd.DataFrame(G, index=F, columns=F).round(3); out['weight_%'] = (w * 100).round(2)
    out.to_csv(TD / 'Table2_AHP_pairwise_matrix.csv'); pd.DataFrame(norm, index=F, columns=F).round(4).to_csv(TD / 'Table2b_AHP_normalised_matrix.csv')
    note = f'{len(files)} expert matrix(es), geometric-mean aggregation'
    for f, M in zip(files, Ms): print(f, 'CR =', round(ahp(M.loc[F, F].values.astype(float))[3], 4))
else:
    F = list(PLATFORM_W); w = np.array([PLATFORM_W[f] for f in F]); w = w / w.sum(); lam, ci, cr = 10.148, 0.016, 0.011
    note = 'NO pairwise matrix supplied – platform weights used (λmax, CI, CR as reported on the platform)'
print(note); print(pd.Series(np.round(w * 100, 2), index=F).to_string()); print(f'λmax={lam:.3f}  CI={ci:.4f}  CR={cr:.4f}  ' + ('OK (<0.10)' if cr < .1 else 'INCONSISTENT – revise judgements'))
pd.DataFrame(dict(factor=F, weight=np.round(w, 4))).assign(lambda_max=round(lam, 3), CI=round(ci, 4), CR=round(cr, 4), source=note).to_csv(TD / 'AHP_weights.csv', index=False)

# ---- FSI: never publish a partial-factor surface as the final map
missing = [f for f in C.AHP_FACTORS if not (RD / f'{f}.tif').is_file()]
if missing:
    raise SystemExit(f'FSI generation stopped: all ten factor rasters are mandatory. Missing: {missing}')
F = list(C.AHP_FACTORS)
weight_table = pd.read_csv(TD / 'AHP_weights.csv').set_index('factor')
if set(weight_table.index) != set(F): raise SystemExit('AHP weights do not contain exactly the ten configured factors.')
w = weight_table.loc[F, 'weight'].to_numpy(dtype=float)
if not np.isfinite(w).all() or (w <= 0).any(): raise SystemExit('AHP weights must all be finite and positive.')
wv = w / w.sum()
stack = []; ref_profile = None
for f in F:
    with rasterio.open(RD / f'{f}.tif') as src:
        if ref_profile is None: ref_profile = src.profile.copy(); ref_shape = src.shape; ref_transform = src.transform; ref_crs = src.crs
        elif src.shape != ref_shape or src.transform != ref_transform or src.crs != ref_crs:
            raise SystemExit(f'Factor raster {f}.tif is not aligned with the first factor (shape/transform/CRS mismatch).')
        band = src.read(1, masked=True).astype('float32')
        stack.append(band.filled(np.nan))
prof = ref_profile
stack = np.stack(stack); valid = np.all(np.isfinite(stack), axis=0)
fsi = np.where(valid, np.tensordot(wv, np.nan_to_num(stack), 1), np.nan)
v = fsi[valid]; br = jenkspy.jenks_breaks(rng.choice(v, min(20000, v.size), replace=False), n_classes=5)[1:-1]
cls = np.where(valid, np.digitize(fsi, br) + 1, 0).astype('uint8')
pd.DataFrame(dict(breaks=br)).to_csv(TD / 'AHP_class_breaks.csv', index=False)
p = prof.copy(); p.update(dtype='float32', nodata=np.nan, compress='lzw')
with rasterio.open(MD / 'FSI_AHP.tif', 'w', **p) as d: d.write(fsi.astype('float32'), 1)
p.update(dtype='uint8', nodata=0)
with rasterio.open(MD / 'FSI_AHP_classes.tif', 'w', **p) as d: d.write(cls, 1)
area = pd.Series(cls[valid]).value_counts(normalize=True).sort_index() * 100
names = ['Very low', 'Low', 'Moderate', 'High', 'Very high']
pd.DataFrame(dict(cls=names, area_pct=[round(area.get(i, 0), 2) for i in range(1, 6)], area_km2=[round(area.get(i, 0) / 100 * valid.sum() * C.RES ** 2 / 1e6, 1) for i in range(1, 6)])).to_csv(TD / 'AHP_class_areas.csv', index=False)
inventory_path = C.OUT / 'inventory_samples.csv'
if not inventory_path.is_file(): raise SystemExit('Missing outputs/inventory_samples.csv; run 04_inventory.py first.')
S = pd.read_csv(inventory_path)
if not {'x', 'y', 'label', 'fold'}.issubset(S.columns) or S.label.nunique() < 2:
    raise SystemExit('Inventory must contain x, y, binary label (both classes), and spatial fold.')
# ratings at sample points
R = []
for f in F:
    with rasterio.open(RD / f'{f}.tif') as s:
        sampled = s.sample(zip(S.x, S.y), masked=True)
        R.append([float(q[0]) if not np.ma.is_masked(q[0]) else np.nan for q in sampled])
R = np.array(R).T; ok = np.all(np.isfinite(R), axis=1); y = S.label.values[ok]; R = R[ok]
if len(np.unique(y)) != 2: raise SystemExit('AHP validation requires both flood and non-flood observations.')
auc0 = roc_auc_score(y, R @ wv); print(f'AHP AUC (apparent, all samples; not an independent CV estimate) = {auc0:.3f}')
pd.DataFrame(dict(y=y, ahp=R @ wv, fold=S.fold.values[ok])).to_csv(C.OUT / 'ahp_point_scores.csv', index=False)

# ---- Monte-Carlo weights (±PERT) → AUC distribution + class stability map (downsampled)
h, wd = (stack.shape[1] // DS) * DS, (stack.shape[2] // DS) * DS
small = stack[:, :h, :wd].reshape(len(F), h // DS, DS, wd // DS, DS).mean(axis=(2, 4)); sv = np.all(np.isfinite(small), axis=0)
base = np.digitize(np.tensordot(wv, np.nan_to_num(small), 1), br) + 1
same = np.zeros(base.shape); aucs = []; fsis = []
for _ in range(N_MC):
    wr = wv * rng.uniform(1 - PERT, 1 + PERT, len(wv)); wr /= wr.sum()
    fs = np.tensordot(wr, np.nan_to_num(small), 1); same += (np.digitize(fs, br) + 1) == base; fsis.append(fs); aucs.append(roc_auc_score(y, R @ wr))
stab = np.where(sv, same / N_MC * 100, np.nan); cv = np.where(sv, np.std(fsis, 0) / np.mean(fsis, 0) * 100, np.nan)
p2 = prof.copy(); p2.update(dtype='float32', nodata=np.nan, width=stab.shape[1], height=stab.shape[0], transform=prof['transform'] * prof['transform'].scale(DS, DS), compress='lzw')
with rasterio.open(MD / 'AHP_MC_class_stability_pct.tif', 'w', **p2) as d: d.write(stab.astype('float32'), 1)
with rasterio.open(MD / 'AHP_MC_cv_pct.tif', 'w', **p2) as d: d.write(cv.astype('float32'), 1)
mc = dict(runs=N_MC, perturbation=PERT, AUC_mean=round(float(np.mean(aucs)), 4), AUC_p5=round(float(np.percentile(aucs, 5)), 4), AUC_p95=round(float(np.percentile(aucs, 95)), 4),
          stable_pixels_pct=round(float(np.nanmean(stab >= 90) * 100), 1))
print('Monte-Carlo:', mc)
fig, ax = plt.subplots(1, 2, figsize=(11, 4.5))
im = ax[0].imshow(stab, cmap='RdYlGn', vmin=50, vmax=100); fig.colorbar(im, ax=ax[0], label='% runs in baseline class'); ax[0].set_title(f'AHP class stability ({N_MC} runs, ±{int(PERT*100)} %)'); ax[0].axis('off')
ax[1].hist(aucs, 30, color='#2b7bb9'); ax[1].axvline(auc0, color='k', ls='--', label=f'baseline {auc0:.3f}'); ax[1].set_xlabel('AUC'); ax[1].legend(); ax[1].set_title('AUC under weight uncertainty')
fig.tight_layout(); fig.savefig(C.FIG / 'Fig7_AHP_MonteCarlo.png', dpi=200)

# ---- map-removal sensitivity
rows = []
for i, f in enumerate(F):
    m = np.ones(len(F), bool); m[i] = False; wr = wv[m] / wv[m].sum()
    fs = np.tensordot(wr, np.nan_to_num(small[m]), 1); d = np.abs(fs - np.tensordot(wv, np.nan_to_num(small), 1))[sv]
    rows.append(dict(removed=f, weight_pct=round(wv[i] * 100, 2), mean_abs_dFSI=round(float(d.mean()), 4), pct_pixels_class_change=round(float(np.mean((np.digitize(fs, br) + 1)[sv] != base[sv]) * 100), 1),
                     AUC=round(roc_auc_score(y, R[:, m] @ wr), 4), dAUC=round(roc_auc_score(y, R[:, m] @ wr) - auc0, 4)))
T = pd.DataFrame(rows).sort_values('mean_abs_dFSI', ascending=False); T.to_csv(TD / 'Table_AHP_map_removal.csv', index=False); print(T.to_string(index=False))
pd.Series(mc).to_csv(TD / 'AHP_MonteCarlo_summary.csv')
