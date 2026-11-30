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
