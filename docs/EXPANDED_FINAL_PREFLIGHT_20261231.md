# Final scientific preflight, 31 December 2026
No model values, weights, study boundary or web data have been changed by this update.
## Actual source audit
- Original basin 30 m mask: 225,103,741 pixels (202,593.3669 km² raster area).
- Lithology legacy exact-match gaps: 37,175,110 pixels; 36,984,605 pixels can be attributed to 131 unmatched/ambiguous keys in the original geology polygons. Residual 190,505 pixels do not intersect an unmatched key; inspect coverage/geometry; do not fill automatically.
- Private review queue sorted by pixel area; rating and approval reference intentionally blank. Original source descriptions are kept in the private checkpoint; only aggregate audit is public.
- Existing WorldCover source 87.374424%, CHIRPS 99.99629%, soil 99.882094%, lithology 83.485343%. Combined four-source coverage 72.100385%, not 12-factor coverage. No replacement of missing values.
## Added tools
- `geology_gap_inventory.py`: regenerates exact-key review queue, missing key-ID raster and audit from original geometry and the study mask.
- `extract_validation_points.py`: accepts reviewed labelled evidence, explicit point CRS, and exact matching final-method grid/recipe/model audit. Samples 12 rated factors and all 11 model scores, records hashes of the source files, rejects duplicate actual raster cells, NoData and outside-study points. Does not invent labels, coordinate precision, or partition. Rejected rows block validator-ready export.
- `evidence_points_template.csv`: inputs are reviewed evidence and x/y in an explicitly provided CRS (for EPSG:4326 x=longitude, y=latitude). Fill existing events only. Existing historical report explicitly states that city-centre approximate locations are not individual damage coordinates.
- `production_mcda.py --score-only`: runs unclassified candidate scores using reviewed factors and approved weights/rules without requiring the final class thresholds upfront. Does not write classes, agreement or class sensitivity results.
- `candidate_jenks.py`: computes candidate natural-break thresholds by a weighted histogram optimization across all valid pixels. Approximate bin-constrained Jenks, not an exact Jenks or automatic approval. Reports class counts, valid cells and fit; review the bin count and candidate thresholds before recording them in the approved recipe.
- Existing GEE exploratory sampling script now exports candidate_label and sample_kind rather than verified label; random background is -1 (unlabelled). The S1 non-detections are not validated absences. Simplified scope, GLO30, MERIT 90 m, and alternate rain years are not supervisor final inputs. Script syntax checked only; GEE server execution and image acquisition review not performed.
## Workflow after reviewed inputs arrive
1. Run approved recipe with `--score-only` (class_breaks can be null).
2. For each score raster: `python candidate_jenks.py --score score_ID.tif --bins 1024 --out score_ID_breaks.json`. Compare bin resolutions and obtain review; populate all thresholds before full production.
3. Run production without `--score-only` to obtain classifications, agreement, sensitivity and audit.
4. Run `python extract_validation_points.py --mask study_mask.tif --manifest reviewed_factors.json --recipe approved_recipe.json --maps candidate_maps --points reviewed_evidence.csv --point-epsg 4326 --out extraction`. If rejected records exist, inspect rejected.csv, correct from evidence and run in a new output directory.
5. Run spatial_validation.py on extraction/reviewed_points.csv using explicit approved spatial protocol.
No final AUC or susceptibility values have been produced by these synthetic tests. Keep source data and candidate outputs private until rights/validation are reviewed.
