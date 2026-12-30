"""Suggest only unambiguous legacy-rule classes for previously unmatched units.
No default class, no change to legacy lookup or accepted scientific outputs.
"""
import argparse,csv,collections,importlib.util,json,re
from pathlib import Path
from osgeo import gdal,ogr
import numpy as np
gdal.UseExceptions()
spec=importlib.util.spec_from_file_location('grid',Path(__file__).with_name('32_expanded_grid.py'));grid=importlib.util.module_from_spec(spec);spec.loader.exec_module(grid)
RULES=[
(1,r'alluv|wadi|gravel|\bsand\b|sands\b|aeolian|eolian|dune|unconsolidated|surficial|quaternary deposit|fan deposit|terrace|colluv'),
(2,r'sandstone|conglomerat|limestone|dolomite|calcrete|arkos|grit|marl|coral|reef'),
(4,r'shale|siltstone|claystone|mudstone|\bclay|sabkh|evaporit|gypsum|schist|phyllite|slate|gneiss|amphibolite|marble|metasediment|serpentin'),
(3,r'basalt|harrat|lava|tuff|volcan|andesite|rhyolite|dacite|ignimbrite|pyroclast'),
(5,r'granit|granodior|diorit|gabbro|tonalit|syenit|monzo|trondhjem|plutonic|intrusive|batholith|pluton|quartz diorite|norite')]
def run(geology,lookup,mask_path,out):
 out=Path(out);out.mkdir(parents=True,exist_ok=False);keys=['Symbol','Label','Litho_FMLY','Gross_Lith'];norm=lambda x:'' if x is None else str(x).strip()
 m=collections.defaultdict(set);suggest=collections.defaultdict(set);types=collections.Counter()
 for r in csv.DictReader(open(lookup)):m[tuple(norm(r[k]) for k in keys)].add(int(r['litho_class']))
 def classify(f):
  k=tuple(norm(f.GetField(x)) for x in keys);existing=m[k]
  if len(existing)==1:types['legacy_match']+=1;return next(iter(existing))
  if existing:types['conflicting_legacy']+=1;return None
  text=' | '.join([*k,norm(f.GetField('Main_Litho'))]).lower()
  matches={c for c,pat in RULES if re.search(pat,text)}
  suggest[k].add(tuple(sorted(matches)))
  if len(matches)==1:types['single_rule_candidate']+=1;return next(iter(matches))
  types['multiple_or_no_rule']+=1;return None
 v,l,record=grid.project(geology,classify)
 mask=gdal.Open(str(mask_path));w,h=mask.RasterXSize,mask.RasterYSize
 z=gdal.GetDriverByName('GTiff').Create(str(out/'lithology_candidate.tif'),w,h,1,gdal.GDT_Byte,options=['TILED=YES','COMPRESS=DEFLATE','NUM_THREADS=2']);z.SetGeoTransform(mask.GetGeoTransform());z.SetProjection(mask.GetProjection());z.GetRasterBand(1).SetNoDataValue(0)
 gdal.RasterizeLayer(z,[1],l,options=['ATTRIBUTE=code']);count=total=0
 for y in range(0,h,256):
  a=z.ReadAsArray(0,y,w,min(256,h-y));inside=mask.ReadAsArray(0,y,w,a.shape[0])==1;total+=int(inside.sum());count+=int((inside&(a>0)).sum());a[~inside]=0;z.WriteArray(a,0,y)
 z.FlushCache()
 with (out/'rule_review.csv').open('w',newline='',encoding='utf-8-sig') as f:
  wr=csv.writer(f);wr.writerow(keys+['possible_rule_match_sets','approved_class'])
  for k,s in sorted(suggest.items()):wr.writerow([*k,'; '.join(str(x) for x in sorted(s)),''])
 report={'status':'experimental rule suggestions only; unmatched or conflicting remain NoData; no final approval','valid_cells':count,'study_cells':total,'coverage_pct':100*count/total,'feature_counts':dict(types),'geometry':record,'unique_review_units':len(suggest)}
 (out/'audit.json').write_text(json.dumps(report,indent=2)+'\n');print(report,flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser()
 for k in ['geology','lookup','mask','out']:a.add_argument('--'+k,required=True)
 p=a.parse_args();run(p.geology,p.lookup,p.mask,p.out)
