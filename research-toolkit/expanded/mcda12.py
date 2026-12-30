"""Research-only 12-factor MCDA kernels. No default expert decisions or model list.
Input columns must be aligned, direction-harmonised ratings 1..5 (higher = more
susceptible). This module is deliberately separate from the deployed 10-factor FSI.
The caller must supply a reviewed model recipe and an independent validation set.
"""
import numpy as np
FACTORS=("elev","hand","slope","curv","twi","dist_stream","dist_major","drain_dens","rain","lulc","soil","litho")
RI12=1.48  # existing toolkit convention, must be checked against study's RI table
def positive_weights(w):
    w=np.asarray(w,dtype=float)
    if w.shape!=(12,) or not np.isfinite(w).all() or np.any(w<0) or w.sum()<=0:raise ValueError("invalid 12-factor weights")
    return w/w.sum()
def ratings(x):
    x=np.asarray(x,dtype=float)
    if x.ndim!=2 or x.shape[1]!=12 or x.shape[0]<2 or not np.isfinite(x).all() or not np.isin(x,[1,2,3,4,5]).all():raise ValueError("require complete integer ratings 1..5, 12 columns, at least 2 rows")
    return x
def ahp(a):
    a=np.asarray(a,dtype=float)
    if a.shape!=(12,12) or not np.isfinite(a).all() or np.any(a<=0) or not np.allclose(a*a.T,1,atol=1e-8) or not np.allclose(np.diag(a),1):raise ValueError("invalid reciprocal matrix")
    vals,vecs=np.linalg.eig(a);j=np.argmax(vals.real);lam=vals[j].real
    w=positive_weights(np.abs(vecs[:,j].real));cr=max(0,(lam-12)/11/RI12)
    if cr>=.1:raise ValueError(f"AHP inconsistency CR={cr:.6f}")
    return w,cr
def fuzzy_ahp(t):
    t=np.asarray(t,dtype=float)
    if t.shape!=(12,12,3) or not np.isfinite(t).all() or np.any(t<=0) or np.any(np.diff(t,axis=2)<0) or not np.allclose(t*t.transpose(1,0,2)[:,:,::-1],1) or not np.allclose(t[np.arange(12),np.arange(12)],1):raise ValueError("invalid reciprocal triangular matrix")
    _,cr=ahp(t[:,:,1])
    gm=np.exp(np.log(t).mean(axis=1));den=gm.sum(axis=0)[::-1];tri=gm/den
    return positive_weights(tri.mean(axis=1)),cr
def entropy(x):
    x=ratings(x);p=x/x.sum(axis=0)
    e=-(p*np.log(p)).sum(axis=0)/np.log(len(x));d=np.maximum(0,1-e);d[np.ptp(x,axis=0)==0]=0
    return positive_weights(d)
def critic(x):
    x=ratings(x);span=np.ptp(x,axis=0);active=span>0
    if active.sum()<2:raise ValueError("CRITIC requires at least two variable factors")
    y=(x[:,active]-x[:,active].min(axis=0))/span[active]
    c=np.zeros(12);c[active]=y.std(axis=0)*(1-np.corrcoef(y,rowvar=False)).sum(axis=1)
    return positive_weights(np.maximum(c,0))
def hybrid(a,c,alpha):
    if not 0<=alpha<=1:raise ValueError("alpha outside 0..1")
    return positive_weights(alpha*positive_weights(a)+(1-alpha)*positive_weights(c))
def vif(x):
    x=ratings(x);active=np.ptp(x,axis=0)>0;result=[None]*12
    for i in np.flatnonzero(active):
        y=x[:,i];z=x[:,active & (np.arange(12)!=i)]
        design=np.column_stack((np.ones(len(x)),z));pred=design@np.linalg.lstsq(design,y,rcond=None)[0]
        frac=np.sum((y-pred)**2)/np.sum((y-y.mean())**2)
        result[i]=float('inf') if frac<1e-12 else float(1/frac)
    return result # None=constant, inf=exact linear dependence; neither passes
def unit(x):
    x=np.asarray(x);lo=x.min();hi=x.max()
    return (x-lo)/(hi-lo) if hi>lo else np.full_like(x,.5,dtype=float)
def aggregate(x,w,method,*,waspas_lambda=None,vikor_v=None,gra_zeta=None,promethee_q=None,promethee_p=None):
    x=ratings(x);w=positive_weights(w);u=(x-1)/4
    if method=="WLC":return u@w
    if method=="WASPAS":
        if waspas_lambda is None or not 0<=waspas_lambda<=1:raise ValueError("explicit WASPAS lambda required")
        z=x/5;return waspas_lambda*(z@w)+(1-waspas_lambda)*np.exp(np.log(z)@w)
    if method=="TOPSIS":
        z=x/np.linalg.norm(x,axis=0)*w
        best=np.linalg.norm(z-z.max(axis=0),axis=1);worst=np.linalg.norm(z-z.min(axis=0),axis=1)
        return np.divide(worst,best+worst,out=np.full(len(x),.5),where=best+worst>0)
    if method=="VIKOR":
        if vikor_v is None or not 0<=vikor_v<=1:raise ValueError("explicit VIKOR v required")
        span=np.ptp(x,axis=0);d=np.divide(x.max(axis=0)-x,span,out=np.zeros_like(x),where=span>0)*w
        s=d.sum(axis=1);r=d.max(axis=1);return 1-(vikor_v*unit(s)+(1-vikor_v)*unit(r))
    if method=="EDAS":
        av=x.mean(axis=0);d=(x-av)/av;p=(np.maximum(d,0)@w);n=(np.maximum(-d,0)@w)
        return .5*((p/p.max() if p.max()>0 else np.full_like(p,.5))+(1-n/n.max() if n.max()>0 else np.full_like(n,.5)))
    if method=="GRA":
        if gra_zeta is None or not 0<gra_zeta<=1:raise ValueError("explicit GRA zeta required")
        d=1-u;return ((d.min()+gra_zeta*d.max())/(d+gra_zeta*d.max()) if d.max()>0 else np.ones_like(d))@w
    if method=="PROMETHEE":
        # PROMETHEE II separable net flow using marginal histograms rather than N² comparisons.
        if promethee_q is None or promethee_p is None or not 0<=promethee_q<promethee_p:raise ValueError("explicit linear preference thresholds required")
        levels=np.arange(1,6);diff=levels[:,None]-levels[None,:]
        pref=np.clip((diff-promethee_q)/(promethee_p-promethee_q),0,1);net=pref-pref.T
        f=np.zeros(len(x));idx=x.astype(int)-1
        for i in range(12):
            freq=np.bincount(idx[:,i],minlength=5);f+=w[i]*(net@freq)[idx[:,i]]/(len(x)-1)
        return (f+1)/2
    raise ValueError("unknown aggregation")
def agreement(classes):
    c=np.asarray(classes)
    if c.ndim!=2 or c.shape[1]!=11 or not np.isin(c,[1,2,3,4,5]).all():raise ValueError("require eleven complete class maps")
    votes=np.stack([(c==i).sum(axis=1) for i in range(1,6)],axis=1)
    # Explicit uncertainty: tied modes have class 0; percent agreement retained.
    maximum=votes.max(axis=1);mode=np.where((votes==maximum[:,None]).sum(axis=1)==1,votes.argmax(axis=1)+1,0)
    return mode,maximum/11
