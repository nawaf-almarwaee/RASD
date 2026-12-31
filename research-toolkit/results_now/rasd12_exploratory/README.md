# RASD12 — exploratory run (31 Dec 2026) — NOT an approved model

Input: `research-toolkit/data/rasd12/RASD12_candidates_UNREVIEWED.csv` (GEE, 20,749 points) · script: `research-toolkit/expanded/39_rasd12_exploratory.py`

## Data QC
- `drain_dens` = 0 at every point (GEE export bug) → weight 0 here; fixed in `RASD12_factors_samples_expanded.js` (focalMean form) for the next run.
- `dist_major` unbounded beyond the 92 km transform window (291 rows) → capped; no effect on ratings (top break 10 km).
- Soil (FAO DSMW) missing for 4,257 points north of ~23.7°N and in layer gaps (1,090 filled from the nearest polygon < 10 km) → those points dropped.
- Events with < 20 flood candidates dropped: East/SouthEast 2023-03-12, 2023-04-22, North 2022-11-24/29.

## VIF (random-background landscape ratings) — all < 5
HAND 3.46 · slope 3.00 · TWI 1.90 · soil 1.39 · rain 1.37 · dist_stream 1.32 · litho 1.31 · LULC 1.28 · elev 1.25 · dist_major 1.08 · curv 1.01 · drain_dens — (constant)

## Results (ROC-AUC, 1,557 S1 flood candidates vs 1,779 S1 non-detections, 7 events)
Best per weighting: AHP-draft–WASPAS 0.705 · HYBRID–WASPAS 0.667 · CRITIC–WASPAS 0.610 · ENTROPY–EDAS 0.583. AHP-draft–GRA 0.686.
AHP-draft is best with every aggregation (0.668–0.705); TOPSIS/VIKOR are weakest; CRITIC–VIKOR 0.416.

Per event (AHP-draft–WASPAS): Lith Nov 2018a 0.882 · Lith Nov 2018b 0.864 · Coast Aug 2024 0.867 · North 2024-03-29 0.759 · Jeddah 2022 0.661 · **East 2024-03-30 0.490 · SouthEast 2024-03-31 0.462**.
The two automatic desert events give chance-level AUC: their S1 "flood" candidates are probably wet-sand/soil-moisture darkening after rain, not flooding → must be reviewed or removed before any training/validation.

Single-factor direction check: curvature, rain, soil and lithology rank flood candidates opposite to their rating direction in this sample → rating rules need review (rain: coastal floods fall in low annual rain).

## Still needed for the approved run (production_mcda.py)
12×12 AHP pairwise matrix (and fuzzy matrix for FAHP) from the supervisor · approved rating rules for HAND, dist_major and the four reversed factors · reviewed flood evidence · the 11 model recipes and hybrid α.
