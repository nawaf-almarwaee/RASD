"""Provisional audit: retain legacy raster classes, fill only gaps with existing named rules.
Unknown / ambiguous geology remains NoData. Do not replace source or publish FSI.
"""
import argparse,csv,json,importlib.util,ast,re
from pathlib import Path
import numpy as np
from osgeo import gdal
spec=importlib.util.spec_from_file_location("pilot",Path(__file__).with_name("14_hydrology_pilot.py"));pilot=importlib.util.module_from_spec(spec);spec.loader.exec_module(pilot)
def main():
    p=argparse.ArgumentParser();p.add_argument("--grid",required=True);p.add_argument("--boundary",required=True);p.add_argument("--geology",required=True);p.add_argument("--classes",required=True);p.add_argument("--legacy",required=True);p.add_argument("--out",required=True,type=Path);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    # Extract existing literal rules without importing geopandas/config (which could create outputs).
    module=ast.parse(Path(__file__).with_name("00d_lithology_sgs.py").read_text())
    rules=next(ast.literal_eval(n.value) for n in module.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="RULES" for t in n.targets))
    fields=["Symbol","Label","Litho_FMLY","Gross_Lith"]; mapping={}
    norm=lambda v:"" if v is None else str(v).strip()
    with open(a.classes) as f:
        for r in csv.DictReader(f):mapping.setdefault(tuple(norm(r[x]) for x in fields),set()).add(int(r["litho_class"]))
    counters={"legacy_lookup":0,"existing_explicit_rule":0,"unknown_or_conflicting":0}
    def lookup(f):
        key=tuple(norm(f.GetField(x)) for x in fields);old=mapping.get(key,set())
        if len(old)==1:counters["legacy_lookup"]+=1;return next(iter(old))
        text=" | ".join(norm(f.GetField(x)) for x in ["Litho_FMLY","Gross_Lith","Main_Litho","Label","Symbol"]).lower()
        if len(old)>1:counters["unknown_or_conflicting"]+=1;return 255
        for cls,pat in rules:
            if re.search(pat,text):counters["existing_explicit_rule"]+=1;return cls
        counters["unknown_or_conflicting"]+=1;return 255
    d=gdal.Open(a.grid);old=gdal.Open(a.legacy);assert pilot.same_grid(d)==pilot.same_grid(old)
    mask,_=pilot.burn(a.boundary,d);inside=(mask>0)&np.isfinite(d.ReadAsArray());total=int(inside.sum())
    candidate,meta=pilot.burn(a.geology,d,lookup=lookup);legacy=old.ReadAsArray()
    oldvalid=inside&np.isfinite(legacy);newvalid=inside&~oldvalid&(candidate>=1)&(candidate<=5)
    result=np.where(oldvalid,legacy,np.where(newvalid,candidate,np.nan)).astype(np.float32)
    assert np.array_equal(legacy[oldvalid],result[oldvalid]);n=int(np.isfinite(result).sum());assert n>=int(oldvalid.sum())
    f=gdal.GetDriverByName("GTiff").Create(str(a.out/"lithology_gap_review.tif"),d.RasterXSize,d.RasterYSize,1,gdal.GDT_Float32,options=["TILED=YES","COMPRESS=LZW"]);f.SetGeoTransform(d.GetGeoTransform());f.SetProjection(d.GetProjection());b=f.GetRasterBand(1);b.SetNoDataValue(float("nan"));b.WriteArray(result);f.FlushCache();b=None;f=None
    r={"status":"provisional; original legacy classes untouched; missing cells filled only with explicit existing rules, no default class","inside_cells":total,"original_classified":int(oldvalid.sum()),"additional_classified":int(newvalid.sum()),"classified_cells":n,"coverage_pct":100*n/total,"unclassified_cells":total-n,"source_geometry_coverage_pct":100*int((inside&(candidate!=0)).sum())/total,"feature_rule_counts":counters,"source_geometry":meta,"fsi_computed":False}
    (a.out/"lithology_gap_review.json").write_text(json.dumps(r,indent=2)+"\n");print(r)
if __name__=="__main__":main()
