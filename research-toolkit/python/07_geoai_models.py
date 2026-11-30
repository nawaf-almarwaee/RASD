"""WP4 – True GeoAI flood-susceptibility models: Random Forest, XGBoost, LightGBM (+ soft-voting ensemble),
tuned INSIDE spatial (block/basin) cross-validation, explained with SHAP and compared with AHP (DeLong test).
Inputs: outputs/inventory_samples.csv (04), outputs/factors/*.tif, outputs/ahp_point_scores.csv (06)
Outputs: Table4_model_performance.csv, Table_DeLong.csv, Table_SHAP_vs_AHP.csv, Fig5_ROC.png, Fig6_SHAP_*.png,
         Fig_success_prediction_rate.png, maps/FSI_<model>.tif (+ classes) and maps/ML_ensemble_sd.tif
"""
import numpy as np, pandas as pd, rasterio, jenkspy, warnings, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy import stats
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import RandomizedSearchCV, GroupKFold
from sklearn.metrics import roc_auc_score, roc_curve, accuracy_score, f1_score, cohen_kappa_score, precision_score, recall_score
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier
import shap
import config as C
warnings.filterwarnings('ignore'); TD = C.OUT / 'tables'; MD = C.OUT / 'maps'; TD.mkdir(exist_ok=True); MD.mkdir(exist_ok=True)
RS = C.RANDOM_STATE; N_ITER = 25          # random-search iterations per outer fold (raise to 50–100 for the final run)

S = pd.read_csv(C.OUT / 'inventory_samples.csv')
F = [f for f in C.AHP_FACTORS + C.EXTRA_FACTORS if f in S.columns]
rf_ = C.OUT / 'retained_factors.txt'
if rf_.exists():
    keep = open(rf_).read().split(); drop = [f for f in F if f not in keep]; F = [f for f in F if f in keep]
    if drop: print('Excluded after stepwise VIF (05):', drop)
X = S[F].astype(float).values; y = S.label.values.astype(int); folds = S.fold.values
MODELS = {
 'RF': (RandomForestClassifier(random_state=RS, n_jobs=-1), {'n_estimators': [200, 400, 600], 'max_depth': [None, 8, 12, 20], 'min_samples_leaf': [1, 2, 5, 10], 'max_features': ['sqrt', 0.5]}),
 'XGBoost': (XGBClassifier(random_state=RS, n_jobs=-1, eval_metric='logloss', verbosity=0), {'n_estimators': [200, 400, 800], 'max_depth': [3, 4, 6], 'learning_rate': [0.02, 0.05, 0.1], 'subsample': [0.7, 0.9, 1.0], 'colsample_bytree': [0.6, 0.8, 1.0], 'min_child_weight': [1, 3, 5]}),
 'LightGBM': (LGBMClassifier(random_state=RS, n_jobs=-1, verbose=-1), {'n_estimators': [200, 400, 800], 'num_leaves': [7, 15, 31], 'learning_rate': [0.02, 0.05, 0.1], 'subsample': [0.7, 0.9, 1.0], 'subsample_freq': [1], 'colsample_bytree': [0.6, 0.8, 1.0], 'min_child_samples': [5, 10, 20]}),
}
oof = {m: np.zeros(len(y)) for m in MODELS}; best = {}
for m, (est, grid) in MODELS.items():
    for k in np.unique(folds):
        tr, te = folds != k, folds == k
        inner = GroupKFold(n_splits=min(4, len(np.unique(folds[tr]))))
        rs = RandomizedSearchCV(est, grid, n_iter=N_ITER, scoring='roc_auc', cv=list(inner.split(X[tr], y[tr], folds[tr])), random_state=RS, n_jobs=-1)
        rs.fit(X[tr], y[tr]); oof[m][te] = rs.predict_proba(X[te])[:, 1]
    rs = RandomizedSearchCV(est, grid, n_iter=N_ITER, scoring='roc_auc', cv=list(GroupKFold(n_splits=len(np.unique(folds))).split(X, y, folds)), random_state=RS, n_jobs=-1).fit(X, y)
    best[m] = rs.best_estimator_; print(f'{m}: spatial-CV AUC = {roc_auc_score(y, oof[m]):.3f}  best params {rs.best_params_}')
oof['Ensemble'] = np.mean([oof[m] for m in MODELS], axis=0)
ahp_path = C.OUT / 'ahp_point_scores.csv'
if ahp_path.exists():
    A = pd.read_csv(ahp_path)
    if len(A) == len(y): oof['AHP'] = (A.ahp.values - A.ahp.min()) / (A.ahp.max() - A.ahp.min())

def metrics(p, y):
    yh = (p >= .5).astype(int)
    return dict(AUC=roc_auc_score(y, p), Accuracy=accuracy_score(y, yh), F1=f1_score(y, yh), Kappa=cohen_kappa_score(y, yh), Precision=precision_score(y, yh, zero_division=0), Recall=recall_score(y, yh))
perf = pd.DataFrame({m: metrics(p, y) for m, p in oof.items()}).T.round(3)
for m, p in oof.items():      # per-fold AUC spread
    a = [roc_auc_score(y[folds == k], p[folds == k]) for k in np.unique(folds) if len(np.unique(y[folds == k])) == 2]; perf.loc[m, 'AUC_fold_sd'] = round(float(np.std(a)), 3)
perf.to_csv(TD / 'Table4_model_performance.csv'); print(perf.to_string())

# ---- DeLong test (paired AUCs)
def delong(y, p1, p2):
    def comps(p):
        pos, neg = p[y == 1], p[y == 0]; V = (pos[:, None] > neg[None, :]).astype(float) + .5 * (pos[:, None] == neg[None, :]); return V
    V1, V2 = comps(p1), comps(p2); m, n = V1.shape
    a1, a2 = V1.mean(), V2.mean(); v10 = np.c_[V1.mean(1), V2.mean(1)]; v01 = np.c_[V1.mean(0), V2.mean(0)]
    Sx = np.cov(v10.T) / m + np.cov(v01.T) / n; z = (a1 - a2) / np.sqrt(max(Sx[0, 0] + Sx[1, 1] - 2 * Sx[0, 1], 1e-12)); return a1 - a2, z, 2 * stats.norm.sf(abs(z))
names = list(oof); rows = []
for i in range(len(names)):
    for j in range(i + 1, len(names)):
        d, z, pv = delong(y, oof[names[i]], oof[names[j]]); rows.append(dict(model_1=names[i], model_2=names[j], dAUC=round(d, 4), z=round(z, 3), p=round(pv, 4)))
pd.DataFrame(rows).to_csv(TD / 'Table_DeLong.csv', index=False)

# ---- ROC + success/prediction-rate curves
fig, ax = plt.subplots(1, 2, figsize=(11, 4.8))
for m, p in oof.items():
    fpr, tpr, _ = roc_curve(y, p); ax[0].plot(fpr, tpr, label=f'{m} (AUC {roc_auc_score(y, p):.3f})')
ax[0].plot([0, 1], [0, 1], 'k:'); ax[0].set_xlabel('False positive rate'); ax[0].set_ylabel('True positive rate'); ax[0].set_title('ROC – spatial cross-validation (out-of-fold)'); ax[0].legend(fontsize=8)
for m, p in oof.items():
    o = np.argsort(-p); ax[1].plot(np.arange(1, len(p) + 1) / len(p) * 100, np.cumsum(y[o]) / y.sum() * 100, label=m)
ax[1].plot([0, 100], [0, 100], 'k:'); ax[1].set_xlabel('% of samples ranked by susceptibility'); ax[1].set_ylabel('% of flood points captured'); ax[1].set_title('Prediction-rate curve (out-of-fold)'); ax[1].legend(fontsize=8)
fig.tight_layout(); fig.savefig(C.FIG / 'Fig5_ROC_prediction_rate.png', dpi=200)

# ---- SHAP (best tree model on all data)
bm = max(MODELS, key=lambda m: roc_auc_score(y, oof[m])); ex = shap.TreeExplainer(best[bm]); sv = ex.shap_values(X)
sv = sv[1] if isinstance(sv, list) else (sv[..., 1] if np.ndim(sv) == 3 else sv)
plt.figure(); shap.summary_plot(sv, X, feature_names=F, show=False); plt.title(f'SHAP summary – {bm}'); plt.tight_layout(); plt.savefig(C.FIG / 'Fig6a_SHAP_summary.png', dpi=200); plt.close('all')
imp = pd.Series(np.abs(sv).mean(0), index=F); top = imp.sort_values(ascending=False).index[:4]
fig, ax = plt.subplots(1, 4, figsize=(16, 3.8))
for a, f in zip(ax, top):
    i = F.index(f); a.scatter(X[:, i], sv[:, i], s=6, c=y, cmap='coolwarm', alpha=.6); a.axhline(0, color='k', lw=.6); a.set_xlabel(f); a.set_ylabel('SHAP value')
fig.suptitle(f'SHAP dependence – {bm} (red = flood points)'); fig.tight_layout(); fig.savefig(C.FIG / 'Fig6b_SHAP_dependence.png', dpi=200)
cmp = pd.DataFrame(dict(SHAP_share_pct=(imp / imp.sum() * 100).round(2)))
wp = C.OUT / 'tables' / 'AHP_weights.csv'
if wp.exists():
    W = pd.read_csv(wp).set_index('factor').weight * 100; cmp['AHP_weight_pct'] = W.reindex(cmp.index).round(2)
    both = cmp.dropna(); rho, pr = stats.spearmanr(both.SHAP_share_pct, both.AHP_weight_pct); cmp = cmp.astype(object); cmp.loc['Spearman rho (p)', 'SHAP_share_pct'] = f'{rho:.2f} (p={pr:.3f})'
cmp.sort_values('SHAP_share_pct', ascending=False, key=lambda s: pd.to_numeric(s, errors='coerce')).to_csv(TD / 'Table_SHAP_vs_AHP.csv'); print(cmp.to_string())

# ---- predict maps (by row blocks), classes (natural breaks) and ensemble spread
FD = C.OUT / 'factors'; srcs = [rasterio.open(FD / f'{f}.tif') for f in F]; prof = srcs[0].profile; H, W = srcs[0].shape
maps = {m: np.full((H, W), np.nan, 'float32') for m in MODELS}
for r0 in range(0, H, 512):
    win = rasterio.windows.Window(0, r0, W, min(512, H - r0)); B = np.stack([s.read(1, window=win) for s in srcs], -1)
    ok = np.all(np.isfinite(B), -1); Z = B[ok]
    for m in MODELS:
        if Z.size: blk = maps[m][r0:r0 + win.height]; blk[ok] = best[m].predict_proba(Z)[:, 1]
p = prof.copy(); p.update(dtype='float32', nodata=np.nan, compress='lzw'); rng = np.random.default_rng(RS); areas = []
for m, a in maps.items():
    with rasterio.open(MD / f'FSI_{m}.tif', 'w', **p) as d: d.write(a, 1)
    v = a[np.isfinite(a)]; br = jenkspy.jenks_breaks(rng.choice(v, min(20000, v.size), replace=False), n_classes=5)[1:-1]
    c = np.where(np.isfinite(a), np.digitize(a, br) + 1, 0).astype('uint8'); q = p.copy(); q.update(dtype='uint8', nodata=0)
    with rasterio.open(MD / f'FSI_{m}_classes.tif', 'w', **q) as d: d.write(c, 1)
    cnt = np.bincount(c[c > 0], minlength=6)[1:] / (c > 0).sum() * 100; areas.append([m] + list(np.round(cnt, 2)))
sd = np.std(np.stack(list(maps.values())), 0)
with rasterio.open(MD / 'ML_ensemble_sd.tif', 'w', **p) as d: d.write(sd.astype('float32'), 1)
pd.DataFrame(areas, columns=['model', 'Very low %', 'Low %', 'Moderate %', 'High %', 'Very high %']).to_csv(TD / 'Table_class_areas_ML.csv', index=False)
print('✓ maps written to', MD)
