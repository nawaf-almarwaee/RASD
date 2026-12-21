# RASD 2.0 — Phase 1 review (2026-12-21)

## Scope
This development branch starts from the current main index.html blob `1deabdef8b3887a344938dc4c914e99e76e4a462`. The existing platform already includes map search, share links, comparison, station reports, a tour, three basemaps, layer opacity and station quality information. This pass improves those interfaces rather than rebuilding them.

- Screen-only navy/teal surfaces and contrast; visible keyboard focus and reduced-motion styling.
- Featured scientific supervisor and three responsive team cards; both names, existing citation, existing affiliation and verified-in-source links. No invented roles, portraits or contact details.
- Accessible current page and pressed states, Escape to close desktop navigation, localized labels for basemap and controls.
- Satellite and terrain visual treatment limited to the basemap layers, leaving scientific overlays/radar colors alone. Hybrid retains labels and roads; duplicate custom labels suppressed at lower zoom on labelled basemaps.
- Secondary maps retain their selected base when language labels are refreshed.

## Verification
Run `node tests/ui-regression.cjs`. Optional argument: the original main index.html for dataset and team-data equality.
Passed inline JS syntax, bilingual card rendering with mocked DOM, pressed/current states, three basemap configurations and secondary basemap language changes with mocked Leaflet, and exact equality of the embedded scientific dataset script and TEAM data against original main.
No changes to research-toolkit, source data or scientific computations. This is not external scientific validation.

Full browser/visual and live data integration checks are pending: the local Chromium executable was missing and the download was blocked. Before merging, test on desktop and mobile in AR/EN, all basemaps, map search, layers, radar, station/atlas/lab, share, PDF, and actual external data/API availability. Verify that map legends and scientific layer colors remain legible.

## Remaining approved roadmap
- Phase 1: browser QA, layout refinements and accessibility, print and mobile acceptance.
- Phase 2: dataset inventory, provenance, final study boundary, GIS factors, basin explorer and station quality/metadata.
- Phase 3: FSI and independent validation, historical hindcast, calibration and uncertainty; do not present research indicators as official alerts.
- Phase 4: research workspace, reports/export and reproducibility, documented releases and review.
- Confirm scientific inputs, licensing, thresholds, role descriptions and methodology with the team before changing results.

Keep main untouched until owner approval. This is a first development increment, not an operationally validated release.
