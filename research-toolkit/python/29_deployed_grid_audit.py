"""Read-only audit of the deployed 250 m ratings, corrected geometry, and events.
Run from the repository with GDAL and NumPy: python3 research-toolkit/python/29_deployed_grid_audit.py
No original data are modified. Output is JSON on stdout.
"""
import base64
import csv
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path

import numpy as np
from osgeo import gdal, ogr, osr

ROOT = Path(__file__).resolve().parents[2]
p = ROOT / "data/geolab"
m = json.loads((p / "manifest.json").read_text())
w, h = m["width"], m["height"]
gt = m["geotransform"]
srs = osr.SpatialReference()
srs.ImportFromEPSG(m["epsg"])
srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
source = ogr.Open(str(ROOT / "research-toolkit/data/study_area_corrected/Study_Area_Corrected.shp"))
layer = source.GetLayer()
src_srs = layer.GetSpatialRef()
src_srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
transform = osr.CoordinateTransformation(src_srs, srs)
mem = ogr.GetDriverByName("Memory").CreateDataSource("")
poly = mem.CreateLayer("study", srs=srs)
area = 0.0
features = 0
for feature in layer:
    geom = feature.GetGeometryRef().Clone()
    assert geom.Transform(transform) == 0
    assert geom.IsValid(), "Invalid corrected geometry"
    area += geom.GetArea()
    f = ogr.Feature(poly.GetLayerDefn())
    f.SetGeometry(geom)
    assert poly.CreateFeature(f) == 0
    features += 1
raster = gdal.GetDriverByName("MEM").Create("", w, h, 1, gdal.GDT_Byte)
raster.SetGeoTransform(gt)
raster.SetProjection(srs.ExportToWkt())
assert gdal.RasterizeLayer(raster, [1], poly, burn_values=[1]) == 0
inside = raster.ReadAsArray().astype(bool)
n = int(inside.sum())
compressed = b"".join(base64.b64decode((p / x).read_text()) for x in m["rating_parts"])
raw = gzip.decompress(compressed)
digest = hashlib.sha256(compressed).hexdigest()
assert digest == m["ratings_sha256"], "Rating integrity failure"
packed = np.frombuffer(raw, dtype=np.uint8).reshape(5, h, w)
ratings = np.stack([x for plane in packed for x in (plane & 15, plane >> 4)])
assert ratings.max() <= 5
valid = (ratings > 0).all(axis=0)
common = inside & valid
total = int(common.sum())
factor = {}
for key, r in zip(m["factor_order"], ratings):
    counts = np.bincount(r[inside], minlength=6)
    factor[key] = {"valid_cells": n - int(counts[0]), "missing_cells": int(counts[0]),
                   "coverage_pct": round(100 * (n-counts[0])/n, 4),
                   "class_counts_1_to_5": counts[1:].tolist()}
# Correlation of classified ordinal scores, not physical quantities.
corr = np.corrcoef(ratings[:, common].astype(np.float64))
pairs = sorted(({"a": a, "b": b, "r": round(float(corr[i,j]), 4)}
                for i, a in enumerate(m["factor_order"])
                for j, b in enumerate(m["factor_order"]) if j > i),
               key=lambda x: -abs(x["r"]))
weights = np.array([f["recorded_weight_pct"] for f in m["factors"]])
event = json.loads((ROOT / "data/web/flood_points_jed_2022.json").read_text())
lonlat = osr.SpatialReference(); lonlat.ImportFromEPSG(4326)
lonlat.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
ev_transform = osr.CoordinateTransformation(lonlat, srs)
cells = Counter(); blocks = Counter(); points_inside = vector_inside = complete = 0
poly_geoms = [f.GetGeometryRef().Clone() for f in poly]
for lat, lon in event["pts"]:
    x, y, *_ = ev_transform.TransformPoint(lon, lat)
    point = ogr.Geometry(ogr.wkbPoint); point.AddPoint_2D(x, y)
    vector_inside += int(any(g.Intersects(point) for g in poly_geoms))
    c, r = int(np.floor((x-gt[0])/gt[1])), int(np.floor((y-gt[3])/gt[5]))
    if 0 <= r < h and 0 <= c < w and inside[r,c]:
        points_inside += 1
        if valid[r,c]:
            complete += 1
            cells[(r,c)] += 1
            blocks[(int(np.floor(x/2000)), int(np.floor(y/2000)))] += 1
with (ROOT / "data/historical-floods/basin-naming-inventory.csv").open(encoding="utf-8-sig") as fh:
    reader = csv.DictReader(fh)
    rows = list(reader)
    basin_columns = reader.fieldnames
# Only independent HydroSHEDS-labelled reaches; RASD-derived names are excluded.
basin_geo = json.loads((ROOT / "data/historical-floods/basin-naming-inventory.geojson").read_text())
wadis = json.loads((ROOT / "data/web/wadis.json").read_text())
candidate_geoms = []
for wf in wadis["features"]:
    prop = wf["properties"]
    if prop.get("ns") != "HydroSHEDS" or not prop.get("en"):
        continue
    geom = ogr.CreateGeometryFromJson(json.dumps(wf["geometry"]))
    assert geom.Transform(ev_transform) == 0
    candidate_geoms.append((prop, geom))
candidates = []
pending = {str(x["gridcode"]) for x in rows if x["naming_status"] != "adopted"}
for bf in basin_geo["features"]:
    bid = str(bf["properties"]["gridcode"])
    if bid not in pending:
        continue
    bg = ogr.CreateGeometryFromJson(json.dumps(bf["geometry"]))
    assert bg.Transform(ev_transform) == 0
    if not bg.IsValid():
        bg = bg.MakeValid()
    lengths = Counter()
    for prop, reach in candidate_geoms:
        if bg.Intersects(reach):
            km = reach.Intersection(bg).Length() / 1000
            if km > 0:
                lengths[(prop.get("ar", ""), prop["en"])] += km
    for (ar, en), km in lengths.most_common():
        if km >= 1:
            candidates.append({"gridcode": bid, "ar": ar, "en": en,
                               "intersecting_named_reach_km": round(km, 3)})
report = {
    "scope": "read-only deployed 250 m ordinal-grid QA, not final scientific approval",
    "source_ratings_sha256": digest,
    "boundary": {"features": features, "projected_feature_area_km2": round(area/1e6, 3),
                 "rasterized_center_cells": n, "rasterized_area_km2": n*0.0625,
                 "epsg": m["epsg"], "grid_resolution_m": m["resolution_m"],
                 "note": "Feature areas summed; raster area is independent cell-centre approximation. Does not assert 202600 km²."},
    "coverage": {"complete_cells": total, "missing_any": n-total,
                 "complete_pct": round(100*total/n, 4),
                 "complete_outside_boundary": int((valid & ~inside).sum()),
                 "factors": factor},
    "ordinal_score_correlations": {"method": "Pearson on 1–5 ordinal reclassified ratings within common valid mask; diagnostic only, not raw-data correlation or independence proof",
                                   "pairs": pairs},
    "weights": {"source_total_pct": round(float(weights.sum()), 5),
                "normalized_pct": dict(zip(m["factor_order"], np.round(weights/weights.sum()*100, 6).tolist())),
                "note": "Normalization only; pairwise consistency cannot be inferred without independently supplied comparison matrix."},
    "flood_event": {"event": event["event"], "source": event["source"], "total_points": len(event["pts"]),
                    "unique_coordinates": len(set(map(tuple,event["pts"]))),
                    "inside_corrected_vector": vector_inside, "inside_rasterized_center_mask": points_inside, "complete_points": complete,
                    "unique_complete_250m_cells": len(cells), "complete_2km_blocks": len(blocks),
                    "largest_block_points": max(blocks.values(), default=0),
                    "independent_events": 1, "verified_negative_points_in_this_file": 0,
                    "note": "Cell-centre mask can omit coastal points inside the exact polygon. Satellite-derived candidates; clustering and one event preclude independent regional RF/AUC validation."},
    "basin_inventory": {"rows": len(rows), "columns": basin_columns, "status_counts": dict(Counter(x["naming_status"] for x in rows))},
    "basin_name_candidates": {"source": "Existing HydroSHEDS-only named reaches intersected with approximate basin polygons", "minimum_overlap_km": 1, "candidates": candidates, "adopted_new_names": 0, "note": "A named reach crossing a polygon does not establish its official basin name. Candidate evidence only; no names rewritten."},
    "preservation": "No source raster, geometry, existing FSI or published model result rewritten."
}
# Fail on reconciliation errors; these checks also run on future data refreshes.
assert total + report["coverage"]["missing_any"] == n
assert all(v["valid_cells"] + v["missing_cells"] == n
           and sum(v["class_counts_1_to_5"]) == v["valid_cells"] for v in factor.values())
assert total <= min(v["valid_cells"] for v in factor.values())
assert len(pairs) == 45 and np.isfinite(corr).all()
assert abs(sum(report["weights"]["normalized_pct"].values()) - 100) < 1e-4
assert len(cells) <= complete <= points_inside <= len(event["pts"])
assert sum(report["basin_inventory"]["status_counts"].values()) == len(rows)
print(json.dumps(report, ensure_ascii=False, indent=2))
