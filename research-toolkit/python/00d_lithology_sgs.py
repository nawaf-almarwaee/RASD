"""WP2 – Lithology factor from the Saudi Geological Survey 1:250 000 map (KSA_0250K), clipped to the study area
by the supervisor (Geological_Map.shp, 15 Dec 2026).

Input   data/geology/Geological_Map.shp  (+ .shx .dbf .prj) – fields used: Litho_FMLY, Gross_Lith, Main_Litho, Label, Symbol
Output  data/lithology_SGS.shp with field 'litho_class' (read by 01_factors_hydrology.py) and
        outputs/tables/lithology_classes.csv (every unique unit with its class, for checking by the supervisor)

Classes (flood susceptibility increases with class; permeability decreases):
  1 Unconsolidated Quaternary deposits – alluvium, wadi fill, gravel, sand, aeolian sand / dunes
  2 Porous / weakly cemented sedimentary rocks – sandstone, conglomerate, limestone, calcrete
  3 Volcanic rocks – basalt / harrat, tuff, volcaniclastic and mixed volcano-sedimentary units
  4 Fine-grained or low-permeability units – shale, siltstone, claystone, sabkha / evaporite, schist, phyllite, gneiss
  5 Massive crystalline basement – granite, granodiorite, diorite, gabbro, tonalite, syenite (Arabian Shield plutons)
The first matching rule wins (checked in the order 1 → 2 → 4 → 3 → 5); anything unmatched is class 4 and is
listed as 'unmatched' so the supervisor can assign it by hand in the CSV (column litho_class) and re-run.
"""
import re
import pandas as pd, geopandas as gpd
import config as C

SRC = C.DATA / 'geology' / 'Geological_Map.shp'
OVR = C.ROOT / 'templates' / 'lithology_overrides.csv'     # optional: Label,litho_class written by the supervisor
RULES = [
    (1, r'alluv|wadi|gravel|\bsand\b|sands\b|aeolian|eolian|dune|unconsolidated|surficial|quaternary deposit|fan deposit|terrace|colluv'),
    (2, r'sandstone|conglomerat|limestone|dolomite|calcrete|arkos|grit|marl|coral|reef'),
    (4, r'shale|siltstone|claystone|mudstone|\bclay|sabkh|evaporit|gypsum|schist|phyllite|slate|gneiss|amphibolite|marble|metasediment|serpentin'),
    (3, r'basalt|harrat|lava|tuff|volcan|andesite|rhyolite|dacite|ignimbrite|pyroclast'),
    (5, r'granit|granodior|diorit|gabbro|tonalit|syenit|monzo|trondhjem|plutonic|intrusive|batholith|pluton|quartz diorite|norite'),
]

def classify(text):
    t = (text or '').lower()
    for cls, pat in RULES:
        if re.search(pat, t): return cls, pat.split('|')[0]
    return 4, 'unmatched'

def main():
    ZIP = SRC.with_suffix('.zip')
    if not SRC.exists() and ZIP.exists():   # the repo ships the supervisor's original archive; unpack it on first run
        import zipfile
        with zipfile.ZipFile(ZIP) as z:
            for m in z.namelist():
                if m.endswith('/'): continue
                name = m.split('/')[-1]
                if name.startswith('Geological_Map.'): (SRC.parent / name).write_bytes(z.read(m))
    if not SRC.exists(): raise SystemExit(f'Missing {SRC} – copy Geological_Map.shp/.shx/.dbf/.prj into data/geology/.')
    g = gpd.read_file(SRC)
    if C.BOUNDARY.exists():   # the supplied map is clipped to a rectangle; keep only the study area
        bnd = gpd.read_file(C.BOUNDARY).to_crs(g.crs); bnd['geometry'] = bnd.geometry.make_valid().buffer(0)
        g['geometry'] = g.geometry.make_valid(); g = gpd.clip(g, bnd); g = g[~g.geometry.is_empty]
    cols = [c for c in ('Litho_FMLY', 'Gross_Lith', 'Main_Litho', 'Label', 'Symbol') if c in g.columns]
    g['_txt'] = g[cols].astype(str).agg(' | '.join, axis=1)
    g[['litho_class', 'rule']] = g._txt.apply(lambda s: pd.Series(classify(s)))
    if OVR.exists():
        o = pd.read_csv(OVR).set_index('Label').litho_class
        m = g.Label.isin(o.index); g.loc[m, 'litho_class'] = g.loc[m, 'Label'].map(o); g.loc[m, 'rule'] = 'supervisor override'
    g['litho_class'] = g.litho_class.astype(int)
    keep = [c for c in ('Symbol', 'Label', 'Litho_FMLY', 'Gross_Lith') if c in g.columns]
    g[keep + ['litho_class', 'rule', 'geometry']].rename(columns={'litho_class': C.LITHO_FIELD}).to_file(C.LITHOLOGY)
    a = g.to_crs(C.CRS); a['km2'] = a.area / 1e6
    (C.OUT / 'tables').mkdir(exist_ok=True)
    t = a.groupby(keep + ['litho_class', 'rule'], dropna=False).km2.sum().round(1).reset_index().sort_values('km2', ascending=False)
    t.to_csv(C.OUT / 'tables' / 'lithology_classes.csv', index=False)
    print(a.groupby('litho_class').km2.sum().round(0).to_string())
    print(f"{(t.rule=='unmatched').sum()} unmatched units → check outputs/tables/lithology_classes.csv"); print('Saved →', C.LITHOLOGY)

if __name__ == '__main__': main()
