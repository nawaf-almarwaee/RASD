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

Browser QA completed on Chromium 151, at 1440×900 and 390×844. The static comparison and desktop/mobile smoke checks pass with no uncaught JavaScript errors. Tested AR/EN navigation, team cards, satellite/terrain/hybrid selection, stations, basin/geology/soil toggles, search, rainfall comparison (26 stations), atlas month selection, scenario lab, methodology, source page, QR and share hash. The unavailable FSI remains disabled. Open-Meteo returned HTTP 200 and the weather timestamp populated; the RainViewer metadata returned 12 radar frames and stop/cleanup worked. Real tile assets were fetched (166/168 initial distinct URLs and all 40 hybrid reference tiles); all three modes rendered visually (20 satellite, 20 terrain, 60 hybrid loaded tiles). External availability varies; continuous radar imagery and all providers/individual tiles were not independently validated. The print report was generated and visually reviewed in both languages as one readable A4 page, with offline missing values correctly preserved as dashes. The report DOM was also tested with live weather data.

QA fixes: bilingual name alignment, compact mobile cards and initials; mobile atlas/lab map and chart collapse; dark-background gauge text readability; light print background and compact report layout. No scientific inputs, calculations, source data or warning thresholds were changed. These are software checks, not scientific validation.

## Remaining approved roadmap
- Phase 1: core browser QA and layout refinements complete; broader browser/device and accessibility audit remains possible.
- Phase 2: dataset inventory, provenance, final study boundary, GIS factors, basin explorer and station quality/metadata.
- Phase 3: FSI and independent validation, historical hindcast, calibration and uncertainty; do not present research indicators as official alerts.
- Phase 4: research workspace, reports/export and reproducibility, documented releases and review.
- Confirm scientific inputs, licensing, thresholds, role descriptions and methodology with the team before changing results.

Owner authorized merging after QA on 2026-12-21. This is a first development increment, not an operationally validated release.
