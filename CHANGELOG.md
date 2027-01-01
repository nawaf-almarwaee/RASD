# RASD changelog

## 2027-01-01 — 3.5, dams
- Main map and Flood maps page: the twelve dams of the project inventory, with year, capacity and a first estimate of the share of the 100-year flood that each could store (Table G3 of the manuscript). They are not part of the susceptibility calculation.
- Tables and Excel file updated; new file Dams.csv.

## 2026-12-31 — 3.3, one header everywhere
- The header (title, university, supervisor, students, last weather update, tools) stays visible on every page while scrolling, and the Flood maps page now has the same one.

## 2026-12-31 — 3.4, names of the watersheds
- 60 basins shown by a number now have a name or a description: 6 documented, 9 probable, 45 small coastal basins described from the nearest town. The comparison table gives the source of each name.

## 2026-12-31 — 3.2, whole-area geology, soils and elevation
- Lithology and Soils buttons: now cover the whole study area (202,393 km²); before, they stopped at the limit of an older area. Outside it, the five lithology classes follow the units already classified (99.7% agreement inside).
- Geology button (formerly Source geology): eight groups with their ages, colours of Figure 3; a click gives the unit and its period. 1,190 km² (0.6%) of Mesozoic and Cenozoic sedimentary rocks are shown as sedimentary, whereas the drawn Figure 3 has them in the metavolcanic group.
- Elevation button: shows the FABDEM relief with its scale; the elevation of a point can be read again inside the study area.
- Study area button: centred between the rain banner and the timeline. New Zoom to layer button.
- Flood maps page, Maps tab: everything fits on one screen without page scroll; the study area stays centred, with a button to centre it again.
- Flood maps page: the legend stands inside the map, in the corner that hides least of the study area, with the symbols of the overlays switched on.

## 2026-12-31 — 3.1, classified drainage network, map legend and relief
- Main map: the HydroSHEDS network is replaced by the drainage network of the study (Figure 7 of the manuscript): Strahler orders 3 to 8, 3,405 streams, 47,048 km, with the limits of the 13 main basins. A click gives the order, the length, the basin and the mean AHP-GRA class.
- Main map: one legend inside the map for every displayed layer, bottom left or bottom right depending on the free space; it can be folded or moved by hand.
- Terrain view: shaded relief of the FABDEM (hosted here) over the Esri topographic map, instead of the OpenTopoMap server.
- Gauges and events can be clicked again when the wadis are displayed (one shared canvas).

## 2026-12-31 — 3.0, database and results of the manuscript
- Flood maps page: 41 map layers instead of 6 (eleven models, scores of the twelve factors, base data, 100-year rainfall and runoff, land cover 1990, 2000, 2010, 2022 from Landsat and 2017, 2021, 2025 from Esri) and 8 overlays (basins, wadis, gauges, photographed localities, satellite floods, provinces, roads).
- New tabs: 41 tables (search, CSV), 29 figures, database with GeoTIFF, GeoPackage and Excel downloads.
- Area reconciled: 202,393 km² is the ellipsoidal area; the classes add up to 202,596 km² because cells are counted on the UTM 37N plane (projection scale, +0.1%).
- Main page: CR = 0.009 in the printed report; town levels described as taken from the AHP–GRA map; the ten-factor workspace is labelled as an archive.
- The original Saudi Geological Survey polygons and the 30 m GeoTIFF files are not redistributed here.

## Unreleased — phases 3–4 research tooling
- Research and validation centre, factor readiness, WLC sandbox, chronological annual rainfall experiment, weight sensitivity and historical reconciliation import.
- Local revision workspace, reproducible JSON, CSV/XLSX and bilingual printable PDF with basin outline.
- Research-only model status wording, cached weather marking, independent geology/soil opacity and order, regression coverage and reproducibility notes.
- Actual approved FSI, independent flood-event verification, full geospatial factor processing and server-backed workspace are not claimed.

## 2026-12-21 — 2.0 phase 2
- GIS data catalogue, existing 70-basin comparison, licensed GeoJSON and 26-station quality explorer. See RASD_PHASE2_REVIEW.md.

## 2026-12-21 — 2.0 phase 1
- Geospatial UI, bilingual team layout, map refinements, mobile atlas/lab and print fixes. See RASD_PHASE1_REVIEW.md.
