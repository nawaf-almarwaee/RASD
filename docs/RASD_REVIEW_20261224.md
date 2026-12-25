# RASD review — 2026-12-24

## Implementation
- Corrected validation gate to show ten experimental factors rather than obsolete preparation status. No scientific approval or AUC implied.
- GeoLab map and numeric weight dropdowns side-by-side on wide screens; map/weights/AHP/GeoAI/WLC tabs on compact screens; preserve the existing algorithms and data.
- Research, data catalogue/references and geospatial explorer use viewport-bounded work areas, tabs and internal scrolling for large tables. No information intentionally removed.
- Empty RF input template (no invented coordinates); GeoAI remains blocked until documented positive and observed non-inundation samples are supplied.
- FABDEM provider credit, paper, amendment and licence in LICENSE-DATA.md. Exact data release remains unverified; all other sources retain their terms.
- KAU official Arabic affiliation: جامعة الملك عبدالعزيز، كلية التعدين، قسم علوم الأرض والجيوفيزياء. English: King Abdulaziz University, School of Mines, Department of Earth Sciences and Geophysics. Official announcement: https://www.kau.edu.sa/en/news-details/king-abdulaziz-university-approves-academic-structure-for-the-school-of-mines and https://www.kau.edu.sa/faculty/ar/earth-sciences/news-details/king-abdulaziz-university-approves-academic-structure-for-the-school-of-mines. Team names and links preserved.

## Open research dependencies
1. Original corrected study-boundary vector (current geometry 151,077 km²; report target approximately 202,600 km²). Do not infer geometry from area.
2. Verified flood/no-flood observations with source, event, basin IDs, and precise coordinates; 36 historical documentary records are not independent validation points. Grouped holdout required.
3. 70 provisional watersheds; 7 candidate names not confirmed against polygons. No invented assignments.
4. Approve final classification, weights and thresholds, final 30 m pipeline, geological permeability proxy, independent validation and rights before scientific publication. Experimental 90 m coverage 92.58%; 250 m GeoLab coverage 92.58%, 2,239,966 common valid cells.

## QA
Ran six Node test suites: header/navigation, UI regression (including immutable embedded data and team records), research regression, weight regression, packed raster hash and complete-cell computation, and new research screen rendering tests. Synthetic-only forest/ROC test is not field validation. GeoTIFF and NoData checks passed. Browser executable missing in local environment; no claim that all 33 physical viewport sizes have been verified. Run a real viewport suite and confirm usability of internal pane scrolling before declaring responsive QA complete.


**2026-12-26 scope update:** Project owner adopted the existing analysis geometry (151,077 km²); this supersedes the earlier descriptive-area target and removes the need for a larger replacement polygon solely to match that target. Original historical source and earlier review findings remain preserved; independent scientific validation is still required. See [study-area scope decision](STUDY_AREA_SCOPE_20261226.md).
