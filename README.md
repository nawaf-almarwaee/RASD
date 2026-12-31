# RASD | رَصْد — Flood-susceptibility & early-warning platform for the Makkah and Al-Bahah basins

**Live site:** https://nawaf-almarwaee.github.io/RASD/
**Version:** 3.0 · Department of Earth Sciences and Geophysics, The School of Mines, King Abdulaziz University (Jeddah)

> ⚠️ Alerts and indices on this platform are for **research and awareness only** and do not replace official warnings from the National Center for Meteorology (NCM) or Civil Defense.

## Purpose
RASD combines a GIS/AHP flood-susceptibility framework with live multi-model rainfall forecasts, weather radar, a historical rainfall atlas, return-period analysis and an exploratory scenario lab, in a bilingual (Arabic/English) web interface.

## Structure
| File | Description |
|---|---|
| `index.html` | The whole platform (single self-contained page; data embedded as JSON) |
| `results.html`, `results-data.js` | Results of the study; reads `data/reference/` and `data/downloads/` |
| `app.py`, `requirements.txt` | Optional Streamlit wrapper that serves `index.html` |
| `README.md` | This file |
| `LICENSE` | MIT licence (code) |
| `LICENSE-DATA.md` | CC BY 4.0 for derived data, with third-party exceptions |
| `CITATION.cff` | Citation metadata (GitHub "Cite this repository" button, Zenodo) |
| `research-toolkit/` | GEE + Python scripts for the Q1 roadmap work packages (WP1–WP9); see its README |

## Pages
- **Flood maps** (`results.html`) — retained AHP–GRA susceptibility map, 100-year hazard, risk, agreement of the models, the eleven models, the scores of the twelve factors, base data, land cover 1990–2025 (Landsat and Esri), weights, validation, and the tables, figures and database of the manuscript.
- **Overview** — live forecasts (Open-Meteo: best match, ECMWF, GFS, ICON, consensus), RainViewer radar + 48-h forecast player, city "risk now" index, event log, safety advice.
- **Rainfall** — 26 MEWA gauges (1964–2013): monthly means, annual totals; return periods by GEV (L-moments) with 90 % bootstrap CIs, compared with Gumbel (moments, L-moments, MLE), GEV-MLE and LP3 using KS/AD tests; modified Mann–Kendall (TFPW) trends; CSV downloads.
- **Historical floods** — source-report archive, 36 records, 30 photographs in original PDF, 48 references; named locations only, separate from model inputs.
- **Rainfall atlas** — IDW (power 2, 0.04°) and climatologically aided interpolation of observed years only; Mann–Kendall trend test.
- **Scenario lab** — storm simulator, Clausius–Clapeyron sensitivity test (not a climate projection), experimental ML rainfall interpolation (Random Forest vs IDW).
- **Methodology** — AHP weights (CR = 0.009, twelve factors), sensitivity sliders, references, Q1 roadmap status, interpolation comparison (IDW vs kriging), architecture, data-sources table, citation, disclaimer, team.

## How to run
Open `index.html` in any modern browser, or serve the folder with any static server (e.g. GitHub Pages). An internet connection is needed for the base maps, forecasts and radar.

Optional Streamlit wrapper: `pip install -r requirements.txt` then `streamlit run app.py`. The wrapper embeds the canonical `index.html`; GitHub Pages should continue to serve `index.html` directly.

## Data sources
| Dataset | Provider | Resolution | Period | Licence |
|---|---|---|---|---|
| Rain gauges (26) | Ministry of Environment, Water and Agriculture (MEWA) | daily, points | 1964–2013 | Provided to the project; redistribution requires MEWA permission |
| Land cover | ESA WorldCover | 10 m | 2021 | CC BY 4.0 |
| Soil | ISRIC SoilGrids | 250 m | — | CC BY 4.0 |
| Geology | Saudi Geological Survey | 1:250 000 | — | SGS terms (pending) |
| DEM (current / planned) | ETOPO5 (NOAA) / Copernicus GLO-30 or FABDEM | ~9 km / 30 m | — | Public domain / per provider |
| Forecasts & historical forecasts | Open-Meteo (ECMWF, GFS, ICON) | 0.5° sampled grid | live, 7 days | CC BY 4.0 |
| Rain radar | RainViewer (local radar coverage not independently verified) | tiles to zoom 7 | last 2 h | Free for personal/educational use, attribution required |
| Base maps | Esri, OpenTopoMap | — | — | Esri terms; CC BY-SA |

## How to cite
Almarwaee, N. Y., Alabbsi, T. S., Al-Zubaidi, M. T., & Smida, H. S. (2026). *RASD: a flood-susceptibility and early-warning platform for the Makkah and Al-Bahah basins, Saudi Arabia* (Version 2.0) [Web platform]. King Abdulaziz University. https://nawaf-almarwaee.github.io/RASD/

## Contact
Please open an issue: https://github.com/nawaf-almarwaee/RASD/issues

## Archiving with a DOI (Zenodo)
1. Sign in to https://zenodo.org with GitHub → Settings ▸ GitHub → switch ON `nawaf-almarwaee/RASD`.
2. On GitHub: Releases ▸ Draft a new release ▸ tag `v1.2` ▸ Publish.
3. Zenodo creates the DOI automatically; add the DOI badge to this README and to the paper's Data Availability statement.


## Team

- **Supervisor:** Dr. Habib Saleh Smida
- Nawaf Yahya Almarwaee
- Tariq Salah Alabbsi
- Mohammed Thafer Al-Zubaidi

Department of Geology and Geophysics, Faculty of Mining, King Abdulaziz University, Jeddah, Saudi Arabia.

## GIS and research workspace
- **Geospatial data**: compare the 70 existing approximate basins, export a licensed basin GeoJSON, browse layer provenance and the quality of 26 gauge records.
- **Research archive** (pilot version 2.0, ten factors; superseded by the Flood maps page): FSI readiness, manual ten-factor WLC sandbox, annual rainfall chronological experiment with regional baseline, experimental AHP sensitivity, and import-based historical alert reconciliation. The actual validated FSI and operational alert verification remain pending approved scientific inputs.
- **Research workspace**: local named revisions, reproducible configuration import/rerun, aggregate JSON/CSV/XLSX, and printable bilingual PDF with optional reference basin outline. No cloud synchronization or raw gauge export in this workspace.
- Reproduction and acceptance checks: [Phase 1](RASD_PHASE1_REVIEW.md), [Phase 2](RASD_PHASE2_REVIEW.md), [Phases 3–4](RASD_PHASE34_REVIEW.md). Run `node tests/ui-regression.cjs` and `node tests/research-regression.cjs`; browser QA instructions are in the review notes.
