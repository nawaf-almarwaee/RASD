"""WP2 – Multicollinearity & information value of the factors: VIF, tolerance, Pearson matrix, information gain ratio.
Rule of thumb: drop/merge a factor if VIF > 10 (strict: > 5) or TOL < 0.1.   Output: Table_VIF.csv, Fig_correlation.png"""
import numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from statsmodels.stats.outliers_influence import variance_inflation_factor
import config as C
S = pd.read_csv(C.OUT / 'inventory_samples.csv')
F = [f for f in C.AHP_FACTORS + C.EXTRA_FACTORS if f in S.columns]
X = S[F].astype(float); X = (X - X.mean()) / X.std()
Xc = np.c_[np.ones(len(X)), X.values]
vif = [variance_inflation_factor(Xc, i + 1) for i in range(len(F))]
def igr(x, y, bins=10):
    """Information gain ratio of a (binned) factor for the flood label."""
    def H(p): p = p[p > 0]; return -np.sum(p * np.log2(p))
    xb = pd.qcut(x.rank(method='first'), bins, labels=False) if x.nunique() > bins else x
    Hy = H(np.bincount(y) / len(y)); Hxy = sum((xb == v).mean() * H(np.bincount(y[xb == v], minlength=2) / max((xb == v).sum(), 1)) for v in np.unique(xb))
    return (Hy - Hxy) / max(H(np.bincount(pd.factorize(xb)[0]) / len(xb)), 1e-9)
y = S.label.values.astype(int)
T = pd.DataFrame(dict(factor=F, VIF=np.round(vif, 2), TOL=np.round(1 / np.array(vif), 3), IGR=[round(igr(S[f], y), 4) for f in F]))
T['verdict'] = np.where(T.VIF > 10, 'collinear', np.where(T.VIF > 5, 'check', 'ok'))
# stepwise: drop the single worst factor while any VIF > 10 (keeps one of each collinear pair)
keep = list(F)
while True:
    Z = S[keep].astype(float); Z = (Z - Z.mean()) / Z.std(); Zc = np.c_[np.ones(len(Z)), Z.values]
    v = np.array([variance_inflation_factor(Zc, i + 1) for i in range(len(keep))])
    if v.max() <= 10: break
    print(f'  stepwise VIF: removing {keep[int(v.argmax())]} (VIF {v.max():.1f})'); keep.pop(int(v.argmax()))
T['retained_after_stepwise'] = T.factor.isin(keep)
open(C.OUT / 'retained_factors.txt', 'w').write('\n'.join(keep)); print('Retained for ML:', keep)
(C.OUT / 'tables').mkdir(exist_ok=True); T.sort_values('VIF', ascending=False).to_csv(C.OUT / 'tables' / 'Table3_VIF.csv', index=False); print(T.to_string(index=False))
R = S[F].corr(); fig, ax = plt.subplots(figsize=(7.5, 6.5)); im = ax.imshow(R, cmap='RdBu_r', vmin=-1, vmax=1)
ax.set_xticks(range(len(F))); ax.set_xticklabels(F, rotation=60, ha='right'); ax.set_yticks(range(len(F))); ax.set_yticklabels(F)
for i in range(len(F)):
    for j in range(len(F)): ax.text(j, i, f'{R.values[i, j]:.2f}', ha='center', va='center', fontsize=7, color='w' if abs(R.values[i, j]) > .6 else 'k')
fig.colorbar(im, shrink=.8, label='Pearson r'); ax.set_title('Factor correlation matrix'); fig.tight_layout(); fig.savefig(C.FIG / 'Fig_correlation_matrix.png', dpi=200)
