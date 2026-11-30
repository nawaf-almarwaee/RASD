"""Leave-one-station-out comparison of IDW, ordinary kriging and regression kriging (elevation drift) for mean annual rainfall."""
import json, numpy as np, pandas as pd, warnings
from pykrige.ok import OrdinaryKriging
warnings.filterwarnings('ignore')
import config as C
X=C.DATA/'Rainfall_Stations_Makkah_Region.xlsx'
st=pd.read_excel(X,'Stations'); st=st[st['Station code'].notna()]
q=pd.read_excel(X,'Data_Quality'); ok=q[q['Used in statistics']=='Yes']
mean=ok.groupby('Station code')['Annual total (mm)'].mean()
st=st.set_index('Station code').loc[mean.index]
lat=st['Latitude (DD, N)'].values; lon=st['Longitude (DD, E)'].values; z=pd.to_numeric(st['Elevation (m a.s.l.)'],errors='coerce').values.astype(float); y=mean.values
# 3 gauges (TA104, TA106, TA109) have no surveyed elevation: fill from the ETOPO5 grid (flagged in output)
miss=np.isnan(z)
if miss.any():   # gauges without surveyed elevation: use data/gauges.csv (filled from a DEM; replace with the 30 m DEM value)
    gz=pd.read_csv(C.GAUGES).set_index('code').z; z[miss]=gz.reindex(st.index[miss]).values
filled=list(st.index[miss])
kx=(lon-lon.mean())*111.32*np.cos(np.radians(lat.mean())); ky=(lat-lat.mean())*110.57
def idw(tr,te,p=2):
    d=np.hypot(kx[tr]-kx[te],ky[tr]-ky[te]); w=1/np.maximum(d,1e-6)**p; return np.sum(w*y[tr])/np.sum(w)
def okr(tr,te,vals,model):
    o=OrdinaryKriging(kx[tr],ky[tr],vals,variogram_model=model,nlags=6); v,ss=o.execute('points',np.array([kx[te]]),np.array([ky[te]])); return float(v[0]),float(ss[0])
res={k:[] for k in ['IDW (p=2)','OK spherical','OK exponential','RK (elevation + OK residuals)']}
for i in range(len(y)):
    tr=np.array([j for j in range(len(y)) if j!=i])
    res['IDW (p=2)'].append(idw(tr,i))
    res['OK spherical'].append(okr(tr,i,y[tr],'spherical')[0])
    res['OK exponential'].append(okr(tr,i,y[tr],'exponential')[0])
    b=np.polyfit(z[tr],y[tr],1); r=y[tr]-np.polyval(b,z[tr]); res['RK (elevation + OK residuals)'].append(np.polyval(b,z[i])+okr(tr,i,r,'exponential')[0])
out={}
for k,v in res.items():
    v=np.array(v); e=v-y; out[k]=dict(MAE=round(float(np.mean(abs(e))),1),RMSE=round(float(np.sqrt(np.mean(e**2))),1),bias=round(float(e.mean()),1),R2=round(float(1-np.sum(e**2)/np.sum((y-y.mean())**2)),3))
r_ez=np.corrcoef(z,y)[0,1]
print(json.dumps(out,indent=1)); print('n=',len(y),' r(elev, rain)=',round(r_ez,3))
json.dump(dict(filled_elev=filled,n=int(len(y)),r_elev=round(float(r_ez),3),scores=out),open(str(C.OUT/'interp_cv.json'),'w'))
