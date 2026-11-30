# RASD research toolkit (roadmap to a Q1 paper)

Scripts that implement work packages WP1–WP9 of the supervisor review (26 Nov 2026).
Google Earth Engine (GEE) scripts download/derive the heavy data; Python scripts do the analysis.
Every Python script was tested end-to-end on synthetic data; the gauge analyses (00a, 00b) were run on the real MEWA data (see `results_now/`).

## Install (once)
```
pip install -r requirements.txt
```
GEE: sign in at https://code.earthengine.google.com, create a repository called `RASD`, paste each file of `gee/` as a script,
and replace `YOUR_USERNAME` in every file.

## Run order
| Step | File | Work package | Needs |
|---|---|---|---|
| 0 | `gee/00_study_area.js` | boundary | final boundary shapefile uploaded as an asset |
| 1 | `gee/01_sentinel1_flood_mapping.js` | WP1 | event dates (edit list) |
| 2 | `gee/02_optical_flood_check.js` | WP1 | – (2009/2011 events: Landsat) |
| 3 | `gee/03_conditioning_factors.js` | WP2 | – (exports 30 m GeoTIFFs to Google Drive) |
| 4 | `gee/04_satellite_rainfall_at_gauges.js` | WP5 | `data/gauges.csv` uploaded as an asset |
| 5 | `gee/05_cmip6_at_gauges.js` | WP7 | same asset |
| – | download the Drive folder `RASD_GEE` into `data/` | | |
| 6 | `python/00a_gauge_extremes_baseline.py` | §5 Gumbel corrections | – (already run) |
| 7 | `python/01_factors_hydrology.py` | WP2 | `data/factor_elev.tif` (+ other exports, lithology shapefile) |
| 8 | `python/02_rain_regression_kriging.py` | WP2/WP5 | `data/gauges.csv` |
| 9 | `python/00b_interpolation_cv.py` | §4.2-8 | – |
| 10 | `python/03_reclassify.py` | WP2 | edit `RULES` if needed (documents every threshold) |
| 11 | `python/04_inventory.py` | WP1 | `data/S1_flood_points_*.csv`, `data/flood_records_manual.csv` |
| 12 | `python/05_multicollinearity.py` | WP2 | – |
| 13 | `python/06_ahp_robustness.py` | WP3 | `data/ahp_pairwise_<expert>.csv` (template in `templates/`) |
| 14 | `python/07_geoai_models.py` | WP4 | – (raise `N_ITER` to 50–100 for the final run) |
| 15 | `python/08_rainfall_products.py` | WP5 | `data/rain_CHIRPS.csv`, `rain_ERA5Land.csv`, `rain_IMERG.csv` |
| 16 | `python/09_alert_hindcast.py` | WP6 | internet; `templates/cities.csv` (FSI class per city), `templates/flood_days.csv` |
| 17 | `python/10_cmip6_design_storms.py` | WP7 | `data/cmip6_*.csv` |
| 18 | `python/11_uncertainty.py` | WP8 | outputs of 02, 06, 07 |

All outputs go to `outputs/` (tables named after the paper: Table2 AHP matrix, Table3 VIF, Table4 model performance, Table5 alert scores; figures Fig5–Fig10).

## Important notes
- **Sentinel-1 starts in Oct 2014.** The 2009 and 2011 Jeddah floods must come from Landsat and documented records (accuracy noted per point).
- **Previous-runs forecasts exist only from January 2024**, so the lead-time hindcast (WP6) covers 2024–2025 events. Earlier events can be analysed with the Historical Forecast API (short lead only) or ERA5 as a "perfect forecast" reference – state this in the paper.
- **Rainfall–elevation collinearity:** a regression-kriging rainfall map is partly a linear function of elevation. Step 12 removes the worst factor stepwise while any VIF > 10. If `rain` and `elev` collide, prefer the CHIRPS max-1-day rainfall layer (`factor_rx1day_chirps.tif`) as the rainfall factor.
- `09_alert_hindcast.py` tunes alert thresholds on one year and tests on the other; with very few flood days the scores are unstable – add every documented flood day (civil defence, NCM, news) for all cities.
- `06_ahp_robustness.py` falls back to the platform weights if no pairwise matrix is supplied, and says so in the output; the paper needs the real matrix.
- Template files with "VERIFY" must be checked against official sources before use.
- Copy the MEWA workbook `Rainfall_Stations_Makkah_Region.xlsx` into `data/` yourself – it is **not** included because MEWA data may not be redistributed (do not commit it to the public repository).


## Data-integrity safeguards (RASD maintenance update)
- `04_inventory.py` excludes manual/news flood records unless `verified` is explicitly `yes/true/1/verified`; unverified city-level reports are not model labels.
- `06_ahp_robustness.py` requires all ten configured factor rasters and exact grid alignment before producing an FSI. It will stop rather than silently renormalise a partial factor set.
- `09_alert_hindcast.py` will not run against city susceptibility values marked provisional unless `--allow-provisional-susceptibility` is explicitly supplied for an exploratory run. Such runs must not be reported as validation of the final FSI. The old fallback that tuned thresholds on the full dataset when a training year had no flood events has been removed; affected folds are skipped and reported as not estimable.
- Synthetic hindcast mode now uses deterministic SHA-256-derived random seeds. Synthetic results are software checks only, never evidence of forecast skill.
- `app.py` is a working Streamlit wrapper for the canonical `index.html`; the static GitHub Pages deployment remains unchanged.
