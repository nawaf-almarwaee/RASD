"""RASD — FSI class statistics per basin + AHP weight sensitivity (OAT ±10/±20 %, leave-one-factor-out).

Reads the GeoLab 250 m rating grid (data/geolab) and the 70 basins (data/historical-floods/basin-naming-inventory.geojson).
Re-run unchanged after the corrected study boundary is processed into data/geolab.

Usage:  python research-toolkit/python/15_fsi_stats_sensitivity.py --out results_now/fsi_stats
"""
import argparse, base64, gzip, json, pathlib
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]


def load_grid():
    m = json.loads((ROOT / 'data/geolab/manifest.json').read_text())
    raw = b''.join(base64.b64decode((ROOT / 'data/geolab' / p).read_text()) for p in m['rating_parts'])
    B = np.frombuffer(gzip.decompress(raw), np.uint8)
    n = m['width'] * m['height']
    planes = B.reshape(5, n)
    rat = np.zeros((10, n), np.uint8)
    for i in range(10):
        rat[i] = (planes[i // 2] >> 4) if i % 2 else (planes[i // 2] & 15)
    return m, rat


def fsi(rat, w, valid):
    w = np.asarray(w, float) / np.sum(w)
    s = np.tensordot(w, rat[:, valid].astype(np.float32), axes=1)
    return s, np.clip(np.rint(s), 1, 5).astype(np.uint8)


def basin_index(m):
    from rasterio import features, transform  # optional dependency
    import shapely.geometry as sg
    from pyproj import Transformer
    from shapely.ops import transform as stx
    gj = json.loads((ROOT / 'data/historical-floods/basin-naming-inventory.geojson').read_text())
    gt = m['geotransform']
    tr = transform.Affine(gt[1], gt[2], gt[0], gt[4], gt[5], gt[3])
    to_utm = Transformer.from_crs(4326, 32637, always_xy=True).transform
    shapes = [(stx(to_utm, sg.shape(f['geometry'])), int(f['properties']['gridcode'])) for f in gj['features']]
    lab = features.rasterize(shapes, out_shape=(m['height'], m['width']), transform=tr, fill=0, dtype='int32')
    names = {int(f['properties']['gridcode']): (f['properties'].get('ar') or '', f['properties'].get('en') or '') for f in gj['features']}
    return lab.ravel(), names


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='results_now/fsi_stats')
    a = ap.parse_args()
    out = ROOT / a.out
    out.mkdir(parents=True, exist_ok=True)
    m, rat = load_grid()
    names = m['factor_order']
    w0 = np.array([f['recorded_weight_pct'] for f in m['factors']], float)
    valid = ((rat >= 1) & (rat <= 5)).all(0)
    cell_km2 = (m.get('resolution_m', 250) / 1000) ** 2
    s0, c0 = fsi(rat, w0, valid)
    res = {'grid_cells_valid': int(valid.sum()), 'cell_km2': cell_km2, 'area_valid_km2': round(valid.sum() * cell_km2, 1),
           'weights_pct': dict(zip(names, w0.tolist())), 'class_rule': 'round(WLC score) 1..5'}
    cls_area = {int(k): round(float((c0 == k).sum() * cell_km2), 1) for k in range(1, 6)}
    res['class_area_km2'] = cls_area
    res['class_area_pct'] = {k: round(100 * v / res['area_valid_km2'], 2) for k, v in cls_area.items()}
    # natural breaks on the continuous FSI (common practice in AHP flood studies)
    try:
        import jenkspy
        rng = np.random.default_rng(0)
        smp = rng.choice(s0, size=min(20000, s0.size), replace=False)
        br = jenkspy.jenks_breaks(smp.tolist(), n_classes=5)
        cj = np.digitize(s0, br[1:-1]) + 1
        res['jenks_breaks'] = [round(x, 4) for x in br]
        res['jenks_class_area_km2'] = {int(k): round(float((cj == k).sum() * cell_km2), 1) for k in range(1, 6)}
        res['jenks_class_area_pct'] = {int(k): round(100 * float((cj == k).mean()), 2) for k in range(1, 6)}
    except Exception as e:
        cj = None; res['jenks_error'] = str(e)

    # sensitivity: one-at-a-time weight change, renormalised
    sens = []
    for i, nm in enumerate(names):
        for d in (-0.2, -0.1, 0.1, 0.2):
            w = w0.copy(); w[i] *= (1 + d)
            s, c = fsi(rat, w, valid)
            sens.append({'factor': nm, 'change_pct': int(d * 100), 'cells_changing_class_pct': round(100 * float((c != c0).mean()), 3),
                         'mean_abs_score_change': round(float(np.abs(s - s0).mean()), 4),
                         'high_veryhigh_area_change_pct_points': round(100 * (float((c >= 4).mean()) - float((c0 >= 4).mean())), 3)})
        w = w0.copy(); w[i] = 0
        s, c = fsi(rat, w, valid)
        sens.append({'factor': nm, 'change_pct': 'removed', 'cells_changing_class_pct': round(100 * float((c != c0).mean()), 3),
                     'mean_abs_score_change': round(float(np.abs(s - s0).mean()), 4),
                     'high_veryhigh_area_change_pct_points': round(100 * (float((c >= 4).mean()) - float((c0 >= 4).mean())), 3)})
    res['sensitivity'] = sens

    try:
        lab, bn = basin_index(m)
        lv = lab[valid]
        rows = []
        for g in np.unique(lv):
            if g == 0: continue
            k = lv == g
            tot = k.sum() * cell_km2
            rows.append({'gridcode': int(g), 'name_ar': bn[g][0], 'name_en': bn[g][1], 'area_km2': round(float(tot), 1),
                         **{f'class{c}_pct': round(100 * float((c0[k] == c).mean()), 2) for c in range(1, 6)},
                         'high_veryhigh_km2': round(float(((c0[k] >= 4).sum()) * cell_km2), 1),
                         'mean_fsi': round(float(s0[k].mean()), 3),
                         **({f'jenks{c}_pct': round(100 * float((cj[k] == c).mean()), 2) for c in range(1, 6)} if cj is not None else {}),
                         'jenks_high_veryhigh_km2': round(float(((cj[k] >= 4).sum()) * cell_km2), 1) if cj is not None else None})
        rows.sort(key=lambda r: -r['high_veryhigh_km2'])
        res['basins'] = rows
    except Exception as e:  # rasterio/pyproj missing
        res['basins_error'] = str(e)
    (out / 'fsi_stats_sensitivity.json').write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps({k: res[k] for k in ('area_valid_km2', 'class_area_pct')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
