"""Extreme-value, trend and interpolation re-analysis of the 26 MEWA gauges (RASD, WP5/§5 corrections)."""
import json, numpy as np, pandas as pd, openpyxl, warnings
from scipy import stats
import lmoments3 as lm
from lmoments3 import distr
import pymannkendall as mk
warnings.filterwarnings('ignore')
import config as C
X=C.DATA/'Rainfall_Stations_Makkah_Region.xlsx'
st=pd.read_excel(X,'Stations'); st=st[st['Station code'].notna()]
st=st.rename(columns={'Station code':'code','Station name':'name','Latitude (DD, N)':'lat','Longitude (DD, E)':'lon','Elevation (m a.s.l.)':'z'})
d=pd.read_excel(X,'Daily_Rainfall'); d['Date']=pd.to_datetime(d['Date']); d['Y']=d['Date'].dt.year
q=pd.read_excel(X,'Data_Quality'); ok=q[q['Used in statistics']=='Yes']
T=np.array([2,5,10,25,50,100]); rng=np.random.default_rng(42); NB=1000
def ad_stat(x,cdf):
    x=np.sort(x); n=len(x); F=np.clip(cdf(x),1e-10,1-1e-10); i=np.arange(1,n+1)
    return float(-n-np.sum((2*i-1)*(np.log(F)+np.log(1-F[::-1])))/n)
def fits(x):
    out={}; n=len(x); m,s=x.mean(),x.std(ddof=1)
    # Gumbel method of moments
    a=s*np.sqrt(6)/np.pi; u=m-0.5772*a; out['Gumbel-MoM']=dict(ppf=lambda p,u=u,a=a: stats.gumbel_r.ppf(p,u,a), cdf=lambda v,u=u,a=a: stats.gumbel_r.cdf(v,u,a), k=2)
    p=distr.gum.lmom_fit(x); out['Gumbel-LMom']=dict(ppf=lambda pp,p=p: distr.gum.ppf(pp,**p), cdf=lambda v,p=p: distr.gum.cdf(v,**p), k=2, lm=('gum',p))
    u2,a2=stats.gumbel_r.fit(x); out['Gumbel-MLE']=dict(ppf=lambda pp,u=u2,a=a2: stats.gumbel_r.ppf(pp,u,a), cdf=lambda v,u=u2,a=a2: stats.gumbel_r.cdf(v,u,a), k=2, ll=np.sum(stats.gumbel_r.logpdf(x,u2,a2)))
    try:
        pg=distr.gev.lmom_fit(x); out['GEV-LMom']=dict(ppf=lambda pp,p=pg: distr.gev.ppf(pp,**p), cdf=lambda v,p=pg: distr.gev.cdf(v,**p), k=3, lm=('gev',pg), shape=float(pg['c']))
    except Exception: pass
    c,l,sc=stats.genextreme.fit(x, stats.genextreme.fit(x)[0] if False else 0.0, loc=m, scale=s)
    out['GEV-MLE']=dict(ppf=lambda pp,c=c,l=l,s=sc: stats.genextreme.ppf(pp,c,l,s), cdf=lambda v,c=c,l=l,s=sc: stats.genextreme.cdf(v,c,l,s), k=3, ll=np.sum(stats.genextreme.logpdf(x,c,l,sc)))
    # LP3 (method of moments on log10, conditional on non-zero years)
    pos=x[x>0]; p0=1-len(pos)/n; y=np.log10(pos); my,sy,gy=y.mean(),y.std(ddof=1),stats.skew(y,bias=False)
    def lp3ppf(pp,my=my,sy=sy,gy=gy,p0=p0):
        pp=np.atleast_1d(pp); pa=np.clip((pp-p0)/(1-p0),1e-9,1-1e-9); r=10**(my+sy*stats.pearson3.ppf(pa,gy)); r[pp<=p0]=0; return r
    def lp3cdf(v,my=my,sy=sy,gy=gy,p0=p0):
        v=np.atleast_1d(v).astype(float); r=np.full(v.shape,p0); m_=v>0; r[m_]=p0+(1-p0)*stats.pearson3.cdf((np.log10(v[m_])-my)/sy,gy); return r
    out['LP3']=dict(ppf=lp3ppf, cdf=lp3cdf, k=3)
    return out
rows=[]; detail={}
for _,r in st.iterrows():
    code=r['code']; col=[c for c in d.columns if str(c).startswith(code+' ')][0]
    yrs=set(ok[ok['Station code']==code]['Year'])
    am=d[d['Y'].isin(yrs)].groupby('Y')[col].max().dropna()
    x=am.values.astype(float); n=len(x)
    if n<10: continue
    F=fits(x); res={}
    for k,f in F.items():
        rl=np.atleast_1d(f['ppf'](1-1/T)).astype(float)
        ks=stats.kstest(x,lambda v,f=f: np.atleast_1d(f['cdf'](v))).statistic
        ad=ad_stat(x,lambda v,f=f: np.atleast_1d(f['cdf'](v)))
        aic=float(2*f['k']-2*f['ll']) if 'll' in f else None
        res[k]=dict(RL=[round(float(v),1) for v in rl], KS=round(float(ks),3), KSp=round(float(stats.kstwo.sf(ks,n)),3), AD=round(ad,3), AIC=None if aic is None else round(aic,1))
    # bootstrap 90% CI for Gumbel-LMom and GEV-LMom
    for k,dn in [('Gumbel-LMom','gum'),('GEV-LMom','gev')]:
        if k not in res: continue
        B=[]
        for _ in range(NB):
            xb=rng.choice(x,n,replace=True)
            try: pb=getattr(distr,dn).lmom_fit(xb); B.append(getattr(distr,dn).ppf(1-1/T,**pb))
            except Exception: pass
        B=np.array(B); res[k]['CI90']=[[round(float(a),1),round(float(b),1)] for a,b in zip(np.nanpercentile(B,5,axis=0),np.nanpercentile(B,95,axis=0))]
    best=min([k for k in res if k!='Gumbel-MoM'], key=lambda k: res[k]['AD'])
    # trends
    tot=ok[ok['Station code']==code].set_index('Year')['Annual total (mm)'].sort_index()
    def mmk(s):
        try:
            t=mk.trend_free_pre_whitening_modification_test(s.values); o=mk.original_test(s.values); return dict(Z=round(float(t.z),2),p=round(float(t.p),3),sen=round(float(o.slope),2),trend=t.trend,Z_orig=round(float(o.z),2),p_orig=round(float(o.p),3))
        except Exception: return None
    detail[code]=dict(code=code,name=r['name'],n=n,years=[int(a) for a in am.index],am=[round(float(v),1) for v in x],fits=res,best=best,
        mmk_total=mmk(tot), mmk_am=mmk(am), lat=float(r['lat']), lon=float(r['lon']), z=float(r['z']))
    g=res['Gumbel-LMom']; b=res[best]
    rows.append(dict(code=code,name=r['name'],n=n,best=best,
        T100_GumMoM=res['Gumbel-MoM']['RL'][-1],T100_GumLM=g['RL'][-1],T100_GEV=res.get('GEV-LMom',{}).get('RL',[None]*6)[-1],T100_LP3=res['LP3']['RL'][-1],
        T100_best=b['RL'][-1], CI90_GEV=res.get('GEV-LMom',{}).get('CI90',[[None,None]]*6)[-1],
        AD_GumLM=g['AD'],AD_GEV=res.get('GEV-LMom',{}).get('AD'),AD_LP3=res['LP3']['AD'],KSp_GumLM=g['KSp'],
        MMK_total_Z=(detail[code]['mmk_total'] or {}).get('Z'),MMK_total_p=(detail[code]['mmk_total'] or {}).get('p'),MMK_am_Z=(detail[code]['mmk_am'] or {}).get('Z'),MMK_am_p=(detail[code]['mmk_am'] or {}).get('p')))
df=pd.DataFrame(rows).sort_values('T100_best',ascending=False)
df.to_csv(str(C.OUT/'eva_summary.csv'),index=False)
json.dump(detail,open(str(C.OUT/'eva_detail.json'),'w'))
print(df[['code','n','best','T100_GumMoM','T100_GumLM','T100_GEV','T100_LP3','CI90_GEV','AD_GumLM','AD_GEV','AD_LP3','MMK_total_Z','MMK_total_p','MMK_am_p']].to_string())
print('best counts',df.best.value_counts().to_dict())
print('KS rejections (Gumbel-LMom p<0.05):',int((df.KSp_GumLM<0.05).sum()))
print('sig total trends p<0.05:',int((df.MMK_total_p<0.05).sum()),' sig AM trends:',int((df.MMK_am_p<0.05).sum()))
