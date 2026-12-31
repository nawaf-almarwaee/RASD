# Historical floods (original project-supplied report)
The original PDF is unchanged. The original DOCX is stored in three ordered binary parts because the transfer API has a size limit; the web download reconstructs the exact original byte sequence and verifies SHA-256 before saving. Manual reconstruction: concatenate part1, part2, part3 in that order. The JSON is a verbatim field extraction of the original table, captions and references, not a geocoded database. Source locations are named localities; the chronology is not continuous. No records are added to model calibration or the existing approximate event marker layer.
PDF SHA-256: 6b82ddd9f3e4a6c5007bb84364bb1770f80f69c5ceb86eda375e64885e759eae
DOCX SHA-256: 89ca0deac8258a2d9a7978caae58189a5a9d7387539c3caa63af9aeb604c93e4
The report retains its original citations and photographs; confirm third-party rights before republication outside this project.
Basin inventory CSV/GeoJSON are derived directly from the existing 70 embedded basin features (7 provisional names, 63 unnamed); blank approved-name fields are intentional.


**2026-12-26 scope update:** Project owner adopted the existing analysis geometry (151,077 km²); this supersedes the earlier descriptive-area target and removes the need for a larger replacement polygon solely to match that target. Original historical source and earlier review findings remain preserved; independent scientific validation is still required. See [study-area scope decision](../../docs/STUDY_AREA_SCOPE_20261226.md).


**Current inventory and geometry — 2026-12-28:** The current inventory has 3 adopted, 7 provisional and 60 unnamed basins (70 total). The previous counts and scope decision above are historical. The supervisor-provided `Study_Area_Corrected.shp` contains 81 features with projected area 151,287.941 km² in EPSG:32637; it is not a 202,600 km² polygon. The deployed 250 m ratings cover 92.4428% of its cell-centre mask with all ten factors present. See the [reproducible current grid audit](../gis-validation/deployed_grid_audit.json). Two HydroSHEDS reach-name overlaps are candidate evidence only, not adopted names. Original historical records remain unchanged.


**Basin names, 2026-12-31:** the CSV now holds a name for the 70 basins with its status: 3 adopted, 7 provisional, 6 documented (published source and matching position), 9 probable (matched by position and order, to be confirmed) and 45 descriptive (no published name found: distance from the nearest town). The approved-name columns stay for the decision of the supervisor.
