"""Gap-only candidate classification from source main lithology with concordant existing lookup.
No default, no edits to older valid cells. Uses previously rasterized source feature IDs."""
import ast,csv,re,json,collections
from pathlib import Path
import numpy as np
from osgeo import gdal
gdal.UseExceptions()
root=Path('final-gis/geology-review')
code=ast.parse(Path('gis-dev/research-toolkit/python/00d_lithology_sgs.py').read_text())
rules=next(ast.literal_eval(n.value) for n in code.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='RULES' for t in n.targets))
keys=['Symbol','Label','Litho_FMLY','Gross_Lith']
mapping=collections.defaultdict(set)
for r in csv.DictReader(open('gis-dev/research-toolkit/results_now/lithology_classes.csv')):
 if r['rule']!='unmatched':mapping[tuple(r[k].strip() for k in keys)].add(int(r['litho_class']))
rows=list(csv.DictReader(open(root/'gap_units.csv')))
count=collections.Counter(); lookup=np.zeros(20000,np.uint8); decisions=[]
for r in rows:
 allowed=mapping[tuple(r[k].strip() for k in keys)]
 main={c for c,pat in rules if re.search(pat,r['Main_Litho'].lower())}
 label={c for c,pat in rules if re.search(pat,r['Label'].lower())}
 # Source's primary lithology must point to exactly one existing rule, with support
 # in the prior table, and label (if explicit) must not contradict it.
 cls=next(iter(main)) if len(main)==1 and main<=allowed and (not label or label==main) else 0
 if cls:
  lookup[int(r['source_fid'])+1]=cls;count[str(cls)]+=int(r['gap_cells'])
 else:count['unresolved']+=int(r['gap_cells'])
 decisions.append({**r,'candidate_class':cls or '', 'prior_explicit_classes':';'.join(map(str,sorted(allowed))),'main_rule_classes':';'.join(map(str,sorted(main))), 'label_rule_classes':';'.join(map(str,sorted(label)))})
with open(root/'gap_classification_decisions.csv','w') as f:
 w=csv.DictWriter(f,fieldnames=decisions[0]);w.writeheader();w.writerows(decisions)
d=gdal.Open('hydro-dev-run/factors/litho.tif');old=d.ReadAsArray()
inside=np.isfinite(gdal.Open('hydro-dev-run/factors/elev.tif').ReadAsArray())
ids=gdal.Open(str(root/'source_feature_id.tif')).ReadAsArray();assert np.max(ids)<len(lookup)
candidate=lookup[ids]; new=inside&~np.isfinite(old)&(candidate>0)
result=old.copy();result[new]=candidate[new]
assert np.array_equal(result[np.isfinite(old)],old[np.isfinite(old)])
assert int(new.sum())==sum(count[str(i)] for i in range(1,6))
p=root/'lithology_candidate.tif';o=gdal.GetDriverByName('GTiff').Create(str(p),d.RasterXSize,d.RasterYSize,1,gdal.GDT_Float32,options=['COMPRESS=LZW','TILED=YES']);o.SetGeoTransform(d.GetGeoTransform());o.SetProjection(d.GetProjection());o.GetRasterBand(1).SetNoDataValue(float('nan'));o.GetRasterBand(1).WriteArray(result);o=None
n=int(inside.sum());v=int(np.isfinite(result).sum())
r={'status':'provisional gap-only lithology susceptibility proxy; not measured permeability','inside_cells':n,'legacy_cells':int(np.isfinite(old).sum()),'new_supported_cells':int(new.sum()),'coverage_pct':100*v/n,'unclassified_cells':n-v,'gap_classes':dict(count),'geometry_missing_cells':int((inside&(ids==0)).sum()),'method':'unambiguous Main_Litho rule agrees with an explicit legacy table class and no contradiction with explicit Label rule. No default or changes to existing values.','limits':['legacy classifications may include historical defaults','no measured hydraulic conductivity','mixed units and unlabeled geometry remain NoData','existing boundary only']}
(root/'gap_resolution_summary.json').write_text(json.dumps(r,indent=2)+'\n');print(r)
