"""WP2 – Soil factor from the FAO Digital Soil Map of the World (DSMW, 1:5 000 000), supplied by the supervisor.

Inputs
  * DSMW polygons, either
      - data/soil/DSMW.shp (exported from ArcGIS Pro, clipped to the study area), or
      - downloaded automatically from the Esri feature service given by the supervisor (needs internet):
        https://services6.arcgis.com/T8YQJgvRBuOztSrZ/ArcGIS/rest/services/World_Soils_Map/FeatureServer/0
  * templates/soil_dsmw_texture_TEXUNIT.csv  – % coarse / medium / heavy texture per mapping unit (BasicFilesSC.xls)
  * templates/soil_dsmw_legend_DOMSOI.csv    – DOMSOI code → soil name (Soil_complete_table_legend_123_codes.xlsx)

Method
  Texture index  T = (1·coarse + 2.5·medium + 4·heavy) / 100  (per mapping unit, FAOSOIL = TEXUNIT 'MU')
  Hydrologic soil group (USDA): A=1 if T < 1.75, B=2 if T < 2.5, C=3 if T < 3.25, else D=4.
  Non-soil units: DS (dunes / shifting sand) → A; RK (rock outcrop) and ST (salt flats) → D; WR (water) → no data.
  Units without a texture record fall back on the dominant soil (DOMSOI): Q*/Arenosols → A, I/Lithosols → D,
  Z*/Solonchaks → D, Y*/Yermosols & X*/Xerosols → B, J*/Fluvisols → B, R*/Regosols → B, others → C (flagged).

Output
  data/soil_DSMW.shp  with fields FAOSOIL, DOMSOI, soil_name, T_index, hsg (1–4), hsg_src
  → 01_factors_hydrology.py rasterises 'hsg' as the soil factor (it takes priority over the SoilGrids proxy).
"""
import json, sys, urllib.parse, urllib.request
import pandas as pd, geopandas as gpd
import config as C

URL = 'https://services6.arcgis.com/T8YQJgvRBuOztSrZ/ArcGIS/rest/services/World_Soils_Map/FeatureServer/0/query'
LOCAL = C.DATA / 'soil' / 'DSMW.shp'
OUT = C.DATA / 'soil_DSMW.shp'

def download(bounds):
    xmin, ymin, xmax, ymax = bounds; frames, offset = [], 0
    while True:
        q = dict(where='1=1', outFields='SNUM,FAOSOIL,DOMSOI,PHASE1,PHASE2,MISCLU1,MISCLU2', f='geojson',
                 geometry=f'{xmin},{ymin},{xmax},{ymax}', geometryType='esriGeometryEnvelope', inSR=4326,
                 spatialRel='esriSpatialRelIntersects', outSR=4326, resultOffset=offset, resultRecordCount=2000)
        with urllib.request.urlopen(URL + '?' + urllib.parse.urlencode(q), timeout=120) as r:
            js = json.load(r)
        feats = js.get('features', [])
        if feats: frames.append(gpd.GeoDataFrame.from_features(feats, crs=4326))
        if not js.get('properties', {}).get('exceededTransferLimit') and len(feats) < 2000: break
        offset += len(feats)
    if not frames: sys.exit('No DSMW polygons returned for the study-area extent.')
    return pd.concat(frames, ignore_index=True)

def fallback(dom):
    d = str(dom or '').strip()
    if d in ('DS',): return 1
    if d in ('RK', 'ST'): return 4
    if d == 'WR' or not d: return None
    k = d[0]
    return {'Q': 1, 'I': 4, 'Z': 4, 'Y': 2, 'X': 2, 'J': 2, 'R': 2}.get(k, 3)

def main():
    bnd = gpd.read_file(C.BOUNDARY).to_crs(4326); bnd['geometry'] = bnd.geometry.make_valid().buffer(0)
    g = gpd.read_file(LOCAL).to_crs(4326) if LOCAL.exists() else download(bnd.total_bounds)
    g = gpd.clip(g, bnd)
    tex = pd.read_csv(C.ROOT / 'templates' / 'soil_dsmw_texture_TEXUNIT.csv').drop_duplicates('MU')
    leg = pd.read_csv(C.ROOT / 'templates' / 'soil_dsmw_legend_DOMSOI.csv').rename(columns={'Code': 'DOMSOI', 'Soil_Type': 'soil_name'})
    g = g.merge(tex[['MU', 'pct_coarse', 'pct_medium', 'pct_heavy']], left_on='FAOSOIL', right_on='MU', how='left')
    g = g.merge(leg[['DOMSOI', 'soil_name']], on='DOMSOI', how='left')
    g['T_index'] = (g.pct_coarse * 1 + g.pct_medium * 2.5 + g.pct_heavy * 4) / 100
    def hsg(r):
        if str(r.DOMSOI).strip() in ('DS', 'RK', 'ST', 'WR'): return fallback(r.DOMSOI), 'non-soil unit'
        if pd.notna(r.T_index) and (r.pct_coarse + r.pct_medium + r.pct_heavy) > 0:
            t = r.T_index; return (1 if t < 1.75 else 2 if t < 2.5 else 3 if t < 3.25 else 4), 'TEXUNIT texture'
        return fallback(r.DOMSOI), 'DOMSOI fallback'
    g[['hsg', 'hsg_src']] = g.apply(lambda r: pd.Series(hsg(r)), axis=1)
    g = g[g.hsg.notna()].copy(); g['hsg'] = g.hsg.astype(int)
    g[['FAOSOIL', 'DOMSOI', 'soil_name', 'T_index', 'hsg', 'hsg_src', 'geometry']].to_file(OUT)
    a = g.to_crs(C.CRS); a['km2'] = a.area / 1e6
    summ = a.groupby(['hsg', 'hsg_src']).km2.sum().round(0)
    (C.OUT / 'tables').mkdir(exist_ok=True); summ.to_csv(C.OUT / 'tables' / 'soil_hsg_area.csv')
    print(summ.to_string()); print('Saved →', OUT)

if __name__ == '__main__': main()
