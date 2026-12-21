# RASD 2.0 — Phase 2 GIS and data review (2026-12-21)

## Implemented in this increment
- Bilingual Geospatial data page: layer/source catalogue, basin comparison and historical gauge record quality.
- All 70 embedded DEM-derived approximate polygons selectable by existing identifiers. Comparison reuses existing area, rank and IDW basin statistics (rainfall volume is not runoff). Missing per-basin metrics are explicitly not documented.
- View a chosen basin in the existing map; export only that existing polygon as GeoJSON with project attribution and CC BY 4.0, as permitted by LICENSE-DATA.md. No export of third-party geology/soil or raw MEWA gauge records added.
- Search all 26 stations by name/code, filter gaps and records shorter than the existing 15-complete-year threshold, show existing completeness/flag rule and open existing station page.
- Catalogue of 14 layer entries: ten have existing display functions and four await independent data/approval. Metadata inherits existing source records; unrecorded dataset dates and unknown coverage remain unknown. RainViewer coverage is not asserted as NCM radar coverage.

## Dataset snapshot
Baseline main index blob: `9cd555147488b63825d2984243675bef3169661c`.
- Embedded FD_BASINS: 70 features, 70 unique grid codes and 70 positive stored areas. Geometry is approximate; these are basic consistency checks, not hydrological boundary validation.
- Embedded FD_RAIN: 26 unique station codes; observed complete-year spans within 1964–2013. 23 station records have missing years within their individual spans, three lack recorded elevations, zero have fewer than 15 complete years. Completeness and flags reuse stQual; flags do not establish erroneous observations.
- `data/web/geology_classes.json`: 26 features, blob `ded2ed340ab13e0bd7a12e4121d27f73ec3c71ff`.
- `data/web/soil_dsmw.json`: 12 features, blob `d566094f24e0272eb7326514aa1864c86ed66581`.
- No original scientific inputs, embedded datasets, model equations, weights or warning thresholds changed. No new scientific conclusions.

## QA
- `node tests/ui-regression.cjs /path/to/baseline/index.html` passed inline syntax, bilingual team, navigation state, basemap config, and exact embedded dataset/TEAM data comparison.
- `tests/browser-gis.py` passed on Chromium 151 at 1440×900 and 390×844 using actual local project GeoJSONs and pinned Leaflet/D3/QR dependencies. The test uses a controlled local HTTP origin; external live requests are blocked deliberately. Download payload matched the original selected embedded feature, language/selection state persisted, search/no-result/filter/station link worked, geological and soil files rendered, basin map zoom worked, no uncaught JS errors. Browser screenshots inspected and mobile comparison table made to fit without horizontal scrolling; wide station table scrolls.
- For browser test, install Python Playwright and set RASD_CHROMIUM to Chromium binary, RASD_CDN_DIR to a folder with D3 7.9 (d3.js), Leaflet 1.9.4 (leaflet.js, leaflet.css) and QR generator 1.4.4 (qr.js). Run from repository using `python tests/browser-gis.py`. Screenshot outputs are temporary under /tmp.

## Remaining acceptance work / scientific decisions
- Confirm final study boundary and basin IDs/names, CRS, DEM processing and source dates with supervisor; validate geometries and perimeter, elevation range, slope, drainage network and flow direction from accepted inputs.
- Complete verified provenance/licensing (provider URLs, access dates, publication permission) and independent data quality review; confirm actual temporal coverage and service freshness with providers.
- Independent layer order, per-layer opacity, station clustering and GeoTIFF export are not implemented by this increment. Existing map controls are reused.
- FSI and 30 m DEM / land cover / drainage factors stay marked unavailable as standalone layers pending verified inputs. No FSI or operational alert approval is implied.
- Keep this branch separate from main until owner approves this new increment.

## Concurrent main update
Main changed during this work to index blob `586762717c06e284abf90340db34d44528f5fc11`, containing only one additional `.gtabs button` CSS rule versus the baseline. The branch preserves this verified rule; syntax/data regression and both browser GIS runs passed again. No main write was made.
