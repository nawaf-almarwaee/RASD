# RASD 2.0 — maintenance and scientific-integrity update

This is a safety-focused development snapshot based on the supplied RASD archive. The existing static website (`index.html`) and its visual identity are preserved.

## Changes in this snapshot
- Replaced the invalid HTML-in-`app.py` file with a valid Streamlit wrapper that serves the canonical `index.html`.
- Manual/news flood records are excluded from inventory training unless `verified` is explicitly true. Coordinates and accuracy fields are validated; inventory generation stops when no verified flood points or no valid negative samples exist.
- AHP FSI generation now requires all ten configured factor rasters, exact grid alignment (shape, transform and CRS), a complete AHP weight set, and a valid two-class inventory. It no longer silently builds a partial-factor FSI.
- Pairwise AHP entries are parsed without `eval`; reciprocal values and diagonal entries are checked.
- Hindcast refuses provisional city susceptibility by default; an explicit exploratory override is available. The threshold-tuning fallback that used all data when a training fold had no positive events was removed.
- Synthetic hindcast random seeds are deterministic. Synthetic runs are software tests only, not forecast-skill evidence.
- Raster nodata masks are honoured during AHP factor stacking and point sampling.

## QA performed
- Python compilation / AST parsing passed for the project Python files.
- All inline JavaScript blocks in `index.html` passed `node --check`.
- Synthetic hindcast completed with the explicit provisional-data override; folds without positive training events were skipped instead of being tuned on the full dataset.
- The inventory generator correctly stopped because the supplied manual event records are unverified.
- Full FSI execution was not possible: `jenkspy` is not installed in this runtime and the ten factor rasters / final verified inventory are not present in the supplied archive.

## Important limitations
This snapshot does not claim that the final FSI map, GeoAI model skill, flood-alert skill, or hydrological layers are scientifically validated. The source archive does not contain the complete DEM/factor rasters, study boundary, basin geometries, verified event inventory, or original MEWA workbook. Those inputs are required before full end-to-end scientific reproduction.

## Geospatial UI redesign (approved)
- Applied a dark navy / teal geospatial visual system with translucent map-focused panels and improved contrast.
- Replaced the overview basemap selector with three selectable map modes: Satellite Dark, Dark Terrain, and Hybrid Geospatial.
- Kept the existing analytical overlays, map interactions, dashboard metrics, and scientific calculations intact.
- Reused the same three basemap choices in secondary map views through the Leaflet layer selector.

## Review fixes applied on top of the geospatial redesign
- Ported the redesign into the build source (`template.html` → `index.html`) so future rebuilds keep it.
- Secondary maps (rainfall atlas, scenario lab) now get their own basemap layers and open on satellite imagery; previously they shared the main map's layer objects and opened with no basemap.
- Completed the dark theme for components that still had light hard-coded backgrounds (station statistic tiles, buttons, lab tabs, consistency box, tooltips, modal, ranking cards, status tags, sensitivity bars, pairwise-matrix diagonal). Print output stays light.
- A contrast audit of all five tabs reports no text below a 3:1 contrast ratio.
- Basemap buttons are bilingual (قمر صناعي / تضاريس / هجين ↔ Satellite / Terrain / Hybrid); data-sources table updated to the Esri layers actually used.
- Version bumped to 2.0 in the platform, README and CITATION.cff.

## 2.0.1 — supervisor data (17 Dec 2026)
- Platform: new methodology card comparing NOAA GSOD gauge rain (2014 – Aug 2025) with every dated flood since 2014 (4 of 8 confirmed, 4 missed by the 5 gauges); data-sources table now lists FAO DSMW soils (adopted), SoilGrids (alternative), the clipped SGS 1:250k geology, GSOD and CHIRPS; roadmap WP2/WP5/WP6 and the progress tracker updated.
- Toolkit: `data/gsod/` (daily, monthly, stations, GSOD-vs-CHIRPS statistics); `templates/` soil legend and texture tables, `flood_events_dated.csv`, updated `flood_days.csv`; new scripts `00c_soil_dsmw.py` (hydrologic soil group A–D from DSMW texture), `00d_lithology_sgs.py` (five permeability classes from the SGS map, with a supervisor override table) and `12_gsod_event_check.py`; `01_factors_hydrology.py` uses the DSMW soil layer when present.
- Still needed: the Geological_Map .shp/.shx/.dbf/.prj files and a DSMW export (or internet access for `00c`).
