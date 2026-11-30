"""Shared hydrological statistics: Gumbel / GEV / LP3 fitting (L-moments, MLE, moments), goodness of fit,
bootstrap confidence intervals and trend tests (trend-free pre-whitening Mann–Kendall + Sen slope)."""
import numpy as np, warnings
from scipy import stats
from lmoments3 import distr
import pymannkendall as mk
warnings.filterwarnings('ignore')
T = np.array([2, 5, 10, 25, 50, 100])

def ad_stat(x, cdf):
    x = np.sort(x); n = len(x); F = np.clip(cdf(x), 1e-10, 1 - 1e-10); i = np.arange(1, n + 1)
    return float(-n - np.sum((2 * i - 1) * (np.log(F) + np.log(1 - F[::-1]))) / n)

def fit_all(x):
    x = np.asarray(x, float); out = {}; m, s = x.mean(), x.std(ddof=1)
    a = s * np.sqrt(6) / np.pi; u = m - 0.5772 * a
    out['Gumbel-MoM'] = (lambda p: stats.gumbel_r.ppf(p, u, a), lambda v: stats.gumbel_r.cdf(v, u, a), 2, None)
    pg = distr.gum.lmom_fit(x); out['Gumbel-LMom'] = (lambda p: distr.gum.ppf(p, **pg), lambda v: distr.gum.cdf(v, **pg), 2, None)
    u2, a2 = stats.gumbel_r.fit(x); out['Gumbel-MLE'] = (lambda p: stats.gumbel_r.ppf(p, u2, a2), lambda v: stats.gumbel_r.cdf(v, u2, a2), 2, np.sum(stats.gumbel_r.logpdf(x, u2, a2)))
    try:
        pv = distr.gev.lmom_fit(x); out['GEV-LMom'] = (lambda p: distr.gev.ppf(p, **pv), lambda v: distr.gev.cdf(v, **pv), 3, None)
    except Exception: pass
    c, l, sc = stats.genextreme.fit(x, 0.0, loc=m, scale=s)
    out['GEV-MLE'] = (lambda p: stats.genextreme.ppf(p, c, l, sc), lambda v: stats.genextreme.cdf(v, c, l, sc), 3, np.sum(stats.genextreme.logpdf(x, c, l, sc)))
    pos = x[x > 0]; p0 = 1 - len(pos) / len(x); yv = np.log10(pos); my, sy, gy = yv.mean(), yv.std(ddof=1), stats.skew(yv, bias=False)
    def lp3p(p):
        p = np.atleast_1d(p); pa = np.clip((p - p0) / (1 - p0), 1e-9, 1 - 1e-9); r = 10 ** (my + sy * stats.pearson3.ppf(pa, gy)); r[p <= p0] = 0; return r
    def lp3c(v):
        v = np.atleast_1d(v).astype(float); r = np.full(v.shape, p0); k = v > 0; r[k] = p0 + (1 - p0) * stats.pearson3.cdf((np.log10(v[k]) - my) / sy, gy); return r
    out['LP3'] = (lp3p, lp3c, 3, None)
    return out

def analyse(x, nboot=1000, seed=42):
    """Return levels for T, KS/AD/AIC per distribution, 90 % bootstrap CI for Gumbel-LMom and GEV-LMom, best fit by AD."""
    x = np.asarray(x, float); n = len(x); res = {}; rng = np.random.default_rng(seed)
    for k, (ppf, cdf, npar, ll) in fit_all(x).items():
        ks = stats.kstest(x, lambda v: np.atleast_1d(cdf(v))).statistic
        res[k] = dict(RL=[round(float(v), 1) for v in np.atleast_1d(ppf(1 - 1 / T))], KS=round(float(ks), 3), KSp=round(float(stats.kstwo.sf(ks, n)), 3),
                      AD=round(ad_stat(x, lambda v: np.atleast_1d(cdf(v))), 3), AIC=None if ll is None else round(float(2 * npar - 2 * ll), 1))
    for k, dn in [('Gumbel-LMom', 'gum'), ('GEV-LMom', 'gev')]:
        if k not in res: continue
        B = []
        for _ in range(nboot):
            try: B.append(getattr(distr, dn).ppf(1 - 1 / T, **getattr(distr, dn).lmom_fit(rng.choice(x, n))))
            except Exception: pass
        B = np.array(B); res[k]['CI90'] = [[round(float(a), 1), round(float(b), 1)] for a, b in zip(np.nanpercentile(B, 5, 0), np.nanpercentile(B, 95, 0))]
    best = min([k for k in res if k != 'Gumbel-MoM'], key=lambda k: res[k]['AD'])
    return res, best

def trend(series):
    s = np.asarray(series, float); s = s[np.isfinite(s)]
    if len(s) < 10: return None
    t = mk.trend_free_pre_whitening_modification_test(s); o = mk.original_test(s)
    return dict(Z=round(float(t.z), 2), p=round(float(t.p), 4), sen_per_yr=round(float(o.slope), 3), trend=t.trend)
