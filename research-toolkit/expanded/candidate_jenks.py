"""Suggest 5 natural-break classes from a full raster scan.
Weighted histogram DP, approximate (bin limits constrain cuts), not an
exact per-pixel Jenks or an approved rating. Never changes input rasters.
Scores are classified by searchsorted(breaks, scores, side='right').
"""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
from osgeo import gdal
gdal.UseExceptions()
def suggest(path,bins=1024):
    if not 5<=bins<=4096:raise ValueError('bins must be 5..4096')
    ds=gdal.Open(str(path));w,h=ds.RasterXSize,ds.RasterYSize;b=ds.GetRasterBand(1);nd=b.GetNoDataValue()
    def chunks():
        for y in range(0,h,128):
            n=min(128,h-y);a=b.ReadAsArray(0,y,w,n);valid=np.isfinite(a)&(b.GetMaskBand().ReadAsArray(0,y,w,n)>0)
            if nd is not None and np.isfinite(nd):valid&=a!=nd
            yield a[valid].astype(np.float64)
    lo,hi=np.inf,-np.inf
    for a in chunks():
        if len(a):lo=min(lo,float(a.min()));hi=max(hi,float(a.max()))
    if not hi>lo:raise ValueError('empty or constant raster')
    edges=np.linspace(lo,hi,bins+1);n=np.zeros(bins,np.int64);s=np.zeros(bins);q=np.zeros(bins)
    # Center values for numerical stability.
    for a in chunks():
        z=np.clip(np.searchsorted(edges,a,side='right')-1,0,bins-1);v=a-lo
        n+=np.bincount(z,minlength=bins);s+=np.bincount(z,weights=v,minlength=bins);q+=np.bincount(z,weights=v*v,minlength=bins)
    used=np.flatnonzero(n);n,s,q=n[used],s[used],q[used];u=len(n)
    if u<5:raise ValueError('fewer than five occupied histogram bins; increase bin count or review raster')
    cs=[np.r_[0,np.cumsum(v)] for v in (n,s,q)];dp=np.full((6,u+1),np.inf);back=np.full((6,u+1),-1,int);dp[0,0]=0
    for k in range(1,6):
        for j in range(k,u+1):
            t=np.arange(k-1,j);nn=cs[0][j]-cs[0][t];ss=cs[1][j]-cs[1][t];qq=cs[2][j]-cs[2][t]
            cost=dp[k-1,t]+np.maximum(0,qq-ss*ss/nn);ix=int(np.argmin(cost));dp[k,j]=cost[ix];back[k,j]=t[ix]
    cuts=[];j=u
    for k in range(5,1,-1):
        j=int(back[k,j]);cuts.append(j)
    cuts=sorted(cuts);breaks=[float(edges[used[j]]) for j in cuts];class_counts=np.diff(cs[0][[0]+cuts+[u]]).tolist()
    if any(c<=0 for c in class_counts) or sum(class_counts)!=int(cs[0][-1]):raise ValueError('invalid natural break partition')
    total_sse=max(0,float(cs[2][-1]-cs[1][-1]**2/cs[0][-1]));within=float(dp[5,u])
    return dict(status='CANDIDATE_NOT_APPROVED',method='full-raster weighted histogram natural-break optimization; approximate bin-constrained Jenks',bins=bins,occupied_bins=u,valid_cells=int(cs[0][-1]),min=lo,max=hi,class_breaks=breaks,class_counts=class_counts,within_class_sse=within,goodness_of_variance_fit=1-within/total_sse if total_sse else None)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--score',required=True);p.add_argument('--bins',type=int,default=1024);p.add_argument('--out',required=True);a=p.parse_args()
    r=suggest(a.score,a.bins)
    with open(a.score,'rb') as f:r['score_sha256']=hashlib.file_digest(f,'sha256').hexdigest()
    with open(a.out,'x') as f:json.dump(r,f,indent=2,allow_nan=False)
