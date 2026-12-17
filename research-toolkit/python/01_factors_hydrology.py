"""WP2 – Derive the DEM-based conditioning factors at 30 m on a hydrologically conditioned DEM (pysheds)
and align every other layer to the same grid.  Output: outputs/factors/<name>.tif  (float32, same grid).

Run:  python 01_factors_hydrology.py
Inputs (data/): factor_elev.tif + GEE exports (factor_lulc.tif, factor_clay.tif, factor_sand.tif, factor_ndvi.tif,
                factor_built.tif, factor_rain_chirps.tif or rain_gauge_rk.tif), lithology_SGS.shp (from 00d), soil_DSMW.shp (from 00c) (optional).
"""
import numpy as np, rasterio, warnings
if not hasattr(np, 'in1d'): np.in1d = np.isin          # pysheds compatibility with NumPy ≥ 2.4
from rasterio.warp import reproject, Resampling
from rasterio.features import rasterize
from scipy import ndimage
from pysheds.grid import Grid
import config as C
warnings.filterwarnings('ignore')
FD = C.OUT / 'factors'; FD.mkdir(exist_ok=True)

def save(name, arr, prof):
    p = prof.copy(); p.update(dtype='float32', count=1, nodata=np.nan, compress='lzw')
    with rasterio.open(FD / f'{name}.tif', 'w', **p) as dst: dst.write(arr.astype('float32'), 1)
    print(f'  ✓ {name}')

def main():
    with rasterio.open(C.DEM) as src:
        prof = src.profile; dem = src.read(1).astype('float64'); nod = src.nodata; tr = src.transform
    valid = np.isfinite(dem) if nod is None else (dem != nod) & np.isfinite(dem)
    cs = abs(tr.a)
    print('1) Hydrological conditioning (fill pits → fill depressions → resolve flats)')
    grid = Grid.from_raster(str(C.DEM)); r = grid.read_raster(str(C.DEM))
    r = grid.fill_pits(r); r = grid.fill_depressions(r); r = grid.resolve_flats(r)
    fdir = grid.flowdir(r); acc = np.asarray(grid.accumulation(fdir)).astype('float64')   # cells
    sca = (acc + 1) * cs                     # specific catchment area (m) ≈ upslope area / contour width
    area_km2 = (acc + 1) * cs * cs / 1e6
    print('2) Slope, curvature, TPI')
    z = np.where(valid, dem, np.nan); zf = np.where(valid, dem, np.nanmean(dem))
    gy, gx = np.gradient(zf, cs); slope_rad = np.arctan(np.hypot(gx, gy))
    slope = np.degrees(slope_rad)
    # Zevenbergen–Thorne general curvature (1/100 m), positive = convex
    zxx = np.gradient(gx, cs, axis=1); zyy = np.gradient(gy, cs, axis=0)
    curv = -(zxx + zyy) * 100
    tpi = zf - ndimage.uniform_filter(zf, size=int(round(300 / cs)) | 1)        # 300 m window
    print('3) TWI, SPI, streams, distance to wadis, drainage density')
    tanb = np.maximum(np.tan(slope_rad), 0.001)
    twi = np.log(sca / tanb); spi = np.log(sca * tanb + 1)
    streams = area_km2 >= C.STREAM_THRESHOLD_KM2
    dist = ndimage.distance_transform_edt(~streams) * cs
    win = int(round(1000 / cs)) | 1                                             # 1 km² moving window
    dd = ndimage.uniform_filter(streams.astype('float64'), size=win) * (win * win) * cs / 1000.0 / ((win * cs / 1000.0) ** 2)  # km/km²
    for n, a in [('elev', z), ('slope', slope), ('curv', curv), ('tpi', tpi), ('twi', twi), ('spi', spi),
                 ('dist_stream', dist), ('drain_dens', dd), ('flowacc_km2', area_km2)]:
        save(n, np.where(valid, a, np.nan), prof)
    save('streams', np.where(valid, streams, np.nan), prof)

    print('4) Align external layers to the DEM grid')
    def align(path, name, method=Resampling.bilinear):
        if not path.exists(): print(f'  – {path.name} missing (skipped)'); return None
        with rasterio.open(path) as s:
            out = np.full(dem.shape, np.nan, 'float32')
            reproject(s.read(1).astype('float32'), out, src_transform=s.transform, src_crs=s.crs, src_nodata=s.nodata,
                      dst_transform=tr, dst_crs=prof['crs'], dst_nodata=np.nan, resampling=method)
        save(name, np.where(valid, out, np.nan), prof); return out
    align(C.DATA / 'factor_lulc.tif', 'lulc', Resampling.mode)
    align(C.DATA / 'factor_ndvi.tif', 'ndvi'); align(C.DATA / 'factor_built.tif', 'built')
    rain = align(C.DATA / 'rain_gauge_rk.tif', 'rain')
    if rain is None: align(C.DATA / 'factor_rain_chirps.tif', 'rain')
    clay = align(C.DATA / 'factor_clay.tif', 'clay'); sand = align(C.DATA / 'factor_sand.tif', 'sand')
    if clay is not None and sand is not None:
        # USDA hydrologic soil group proxy from texture (g/kg → %): A=1 (sandy) … D=4 (clayey)
        c, s_ = clay / 10, sand / 10
        hsg = np.select([s_ >= 85, (s_ >= 50) & (c < 20), c < 40], [1, 2, 3], 4).astype('float32')
        save('soil', np.where(valid & np.isfinite(c), hsg, np.nan), prof)
    if C.SOIL_DSMW.exists():   # supervisor-supplied FAO DSMW soils take priority over the SoilGrids texture proxy
        import geopandas as gpd
        sg = gpd.read_file(C.SOIL_DSMW).to_crs(prof['crs'])
        hs = rasterize(((geom, v) for geom, v in zip(sg.geometry, sg['hsg'])), out_shape=dem.shape, transform=tr, fill=0)
        save('soil', np.where(valid & (hs > 0), hs, np.nan).astype('float32'), prof)
    if C.LITHOLOGY.exists():
        import geopandas as gpd
        g = gpd.read_file(C.LITHOLOGY).to_crs(prof['crs'])
        lit = rasterize(((geom, v) for geom, v in zip(g.geometry, g[C.LITHO_FIELD])), out_shape=dem.shape, transform=tr, fill=0)
        save('litho', np.where(valid & (lit > 0), lit, np.nan), prof)
    else: print('  – lithology_SGS.shp missing (skipped)')
    print('Done →', FD)

if __name__ == '__main__': main()
