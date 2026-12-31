"""Derive candidate major-wadi distance grids; never modifies the source or official FSI."""
import argparse, json, math, subprocess, os
from pathlib import Path
import numpy as np
from osgeo import gdal, ogr
from scipy.spatial import cKDTree
from scipy.ndimage import distance_transform_edt
gdal.UseExceptions()
ogr.UseExceptions()
def run(stream, boundary, out, res=30, orders=(5,6,7), exact_edt=None):
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    v=ogr.Open(str(boundary)); layer=v.GetLayer(); s=layer.GetSpatialRef()
    assert s.GetAuthorityCode(None)=='32637'
    xmin,xmax,ymin,ymax=layer.GetExtent()
    bounds=[math.floor(xmin/res)*res,math.floor(ymin/res)*res,math.ceil(xmax/res)*res,math.ceil(ymax/res)*res]
    w=round((bounds[2]-bounds[0])/res); h=round((bounds[3]-bounds[1])/res)
    opts=['TILED=YES','COMPRESS=DEFLATE','BIGTIFF=IF_SAFER']
    def grid(name,typ):
        d=gdal.GetDriverByName('GTiff').Create(str(out/name),w,h,1,typ,options=opts)
        d.SetGeoTransform([bounds[0],res,0,bounds[3],0,-res]);d.SetProjection(s.ExportToWkt())
        return d
    mask_path=out/'study_mask.tif'
    if mask_path.exists():
        mask=gdal.Open(str(mask_path))
    else:
        mask=grid('study_mask.tif',gdal.GDT_Byte)
        gdal.RasterizeLayer(mask,[1],layer,burn_values=[1]);mask.FlushCache()
    print('grid',w,h,bounds,flush=True)
    ranks=gdal.Open(str(out/'stream_order_aligned.tif')) if (out/'stream_order_aligned.tif').exists() else gdal.Warp(str(out/'stream_order_aligned.tif'),str(stream),format='GTiff',dstSRS='EPSG:32637',outputBounds=bounds,xRes=res,yRes=res,resampleAlg='max',srcNodata=-2147483647,dstNodata=255,outputType=gdal.GDT_Byte,creationOptions=opts,multithread=True,warpMemoryLimit=256)
    rb=ranks.GetRasterBand(1); mb=mask.GetRasterBand(1)
    counts=np.zeros(256,dtype=np.int64); covered=0; targets={}
    for y in range(0,h,256):
        a=rb.ReadAsArray(0,y,w,min(256,h-y));m=mb.ReadAsArray(0,y,w,a.shape[0])==1
        counts+=np.bincount(a[m],minlength=256)
    assert not counts[9:255].any()
    total=int(counts.sum());covered=total-int(counts[255])
    print('covered',covered,total,flush=True)
    report={'status':'candidate sensitivity analysis; not final FSI or supervisor-approved thresholds','crs':'EPSG:32637','resolution_m':res,'bounds':bounds,'shape':[h,w],'study_cells':total,'study_cell_area_km2':total*res*res/1e6,'explicit_non_sentinel_cells':covered,'explicit_non_sentinel_pct':covered/total*100,'rank_counts_inside':{str(k):int(counts[k]) for k in list(range(9))+[255]},'source_nodata':-2147483647,'resampling':'maximum valid source stream rank overlapping target cell; byte 255 missing','method':'Exact Euclidean distance transform to source-rank target cells; distance between target-cell centres; masked to study cells, distance to mapped streams regardless of input sentinel; sentinel concentrated between mapped streams, semantic meaning not verified; targets within bounding rectangle only, mapped-network completeness not established','scenarios':{}}
    if exact_edt:
        rank_path=out/"rank_input.bin"
        with rank_path.open("wb") as f:
            for y in range(0,h,256):rb.ReadAsArray(0,y,w,min(256,h-y)).tofile(f)
        report["backend"]="exact separable squared Euclidean transform (C++), checked against SciPy synthetic fixtures and independent KDTree samples"
    else:report["backend"]="exact adaptive-halo scipy EDT"
    rng=np.random.default_rng(20261230)
    for order in orders:
        print('start distance',order,flush=True)
        if exact_edt:
            binary=out/f'distance_ge{order}.bin'
            subprocess.run([str(Path(exact_edt).resolve()),str(w),str(h),str(order),str(res),str(rank_path),str(binary)],check=True)
            raw_array=np.memmap(binary,mode='r',dtype=np.float32,shape=(h,w))
        else:
            raw=gdal.GetDriverByName('GTiff').Create(str(out/f'raw_distance_ge{order}.tif'),w,h,1,gdal.GDT_Float32,options=['BIGTIFF=IF_SAFER','COMPRESS=NONE'])
            raw.SetGeoTransform([bounds[0],res,0,bounds[3],0,-res]);raw.SetProjection(s.ExportToWkt())
            db=raw.GetRasterBand(1);db.SetNoDataValue(-9999)
            # Exact Euclidean EDT with adaptive halo. A tile is accepted only if its
            # nearest mapped stream cannot be outside its loaded window.
            tile=2048
            for y in range(0,h,tile):
                for x in range(0,w,tile):
                    th=min(tile,h-y);tw=min(tile,w-x);halo=128
                    mask_core=mb.ReadAsArray(x,y,tw,th)==1
                    if not mask_core.any():
                        db.WriteArray(np.full((th,tw),-9999,dtype=np.float32),x,y);continue
                    while True:
                        xl=max(0,x-halo);xr=min(w,x+tw+halo)
                        yl=max(0,y-halo);yr=min(h,y+th+halo)
                        a=rb.ReadAsArray(xl,yl,xr-xl,yr-yl)
                        targets=(a>=order)&(a<=8)
                        if targets.any():
                            d=distance_transform_edt(~targets)
                            core=d[y-yl:y-yl+th,x-xl:x-xl+tw]
                            # Every omitted cell is at least halo+1 cells away.
                            if (xl==0 and xr==w and yl==0 and yr==h) or core[mask_core].max()<=halo:
                                db.WriteArray((core*res).astype(np.float32),x,y);break
                        halo*=2
                        if halo>max(w,h)*2:raise ValueError('No target or unresolved tile')
                print('EDT rows',order,min(y+tile,h),h,flush=True)
            raw.FlushCache()
        result=grid(f'distance_ge{order}.tif',gdal.GDT_Float32);b=result.GetRasterBand(1);b.SetNoDataValue(-9999)
        target_xy=[];hist=np.zeros(51,dtype=np.int64); n=0; summ=0.; mx=0.; zeros=0; target_inside=0; samples=[]
        for y in range(0,h,128):
            a=rb.ReadAsArray(0,y,w,min(128,h-y));m=mb.ReadAsArray(0,y,w,a.shape[0])==1
            d=np.array(raw_array[y:y+a.shape[0]]) if exact_edt else db.ReadAsArray(0,y,w,a.shape[0]); valid=m
            t=(a>=order)&(a<=8); ty,tx=np.where(t)
            if len(tx):target_xy.append(np.column_stack((tx,ty+y)).astype(np.int32))
            target_inside+=int((t&valid).sum())
            assert np.all(d[valid]>=0) and np.all(d[t&valid]==0)
            z=d[valid]; n+=z.size; summ+=float(z.sum(dtype=np.float64));mx=max(mx,float(z.max(initial=0)));zeros+=int((z==0).sum())
            hist+=np.bincount(np.minimum((z//1000).astype(np.int32),50),minlength=51)
            yv,xv=np.where(valid)
            if len(xv):
                idx=rng.choice(len(xv),size=min(8,len(xv)),replace=False)
                samples.extend(zip(xv[idx],yv[idx]+y,d[yv[idx],xv[idx]]))
            d[~valid]=-9999;b.WriteArray(d,0,y)
        if exact_edt:
            del raw_array;binary.unlink()
        else:
            raw=None;db=None;(out/f'raw_distance_ge{order}.tif').unlink()
        result.FlushCache(); result=None;b=None
        assert zeros==target_inside and n==total
        points=np.concatenate(target_xy);tree=cKDTree(points); ss=np.array(samples); exact=tree.query(ss[:,:2])[0]*res
        err=np.abs(exact-ss[:,2])
        report['scenarios'][str(order)]={'valid_cells':n,'target_cells_in_study':target_inside,'target_cells_rectangle':len(points),'mean_m':summ/n,'max_m':mx,'histogram_1km_bins_last_ge50km':hist.tolist(),'exact_kdtree_sample_n':len(ss),'sample_max_abs_error_m':float(err.max()),'sample_mean_abs_error_m':float(err.mean())}
        assert err.max()<=0.02, f'proximity validation failed {err.max()}'
        print(report['scenarios'][str(order)],flush=True)
        del tree,points,target_xy
        (out/'audit.json').write_text(json.dumps(report,indent=2)+'\n')
    if exact_edt:rank_path.unlink()
    # Independent cross-scenario invariant: increasing the rank threshold cannot reduce distance.
    if len(orders)!=3:
        print("PASS",flush=True); return
    ds=[gdal.Open(str(out/f'distance_ge{x}.tif')) for x in (5,6,7)]
    violations=0
    for y in range(0,h,128):
        a,b,c=[x.ReadAsArray(0,y,w,min(128,h-y)) for x in ds];valid=a>=0
        violations+=int(((a>b+0.01)|(b>c+0.01))[valid].sum())
    report['monotonicity_violations']=violations
    (out/'audit.json').write_text(json.dumps(report,indent=2)+'\n')
    assert violations==0
    print('PASS',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--stream',required=True);p.add_argument('--boundary',required=True);p.add_argument('--out',required=True);p.add_argument('--res',type=int,default=30);p.add_argument('--orders',nargs='+',type=int,default=[5,6,7]);p.add_argument('--exact-edt');a=p.parse_args();run(a.stream,a.boundary,a.out,a.res,a.orders,a.exact_edt)
