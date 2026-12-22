# Source reference layers — 22 December 2026

- **Soil:** FAO DSMW, supplied as Soil_Map_Makkah (1).zip, WGS 84. 53 features, 12 FAO units, 8 dominant soil types. Display geometry retained to six decimal places. Feature areas recomputed geodesically from source polygons, not from the inherited DSMW_SQKM field.
- **Geology:** Saudi Geological Survey (SGS), 1:250,000, supplied as Geological_Map (1).zip, WGS 84. All 15,184 source polygon records represented in 985 attribute groups. Reference visualization uses topology-preserving per-feature simplification (0.001 degree) and coordinate rounding; group IDs identify original source records. Files are packed gzip/base64 JSON to reduce transfer size.
- Original ZIP archives retained outside the public website; display derivatives include only relevant map attributes. Provider terms apply; no new licence is conferred on third-party data. See LICENSE-DATA.md at repository root.
- The reference layers are separate from existing hydrologic groups and permeability classes. No FSI, AHP, thresholds, or study-area boundary is changed. Use the source files, not generalized browser geometry, for scientific GIS calculations.

الطبقتان مرجعيتان للعرض فقط، وليستا تصنيف نفاذية أو مجموعات هيدرولوجية معتمدة. حدود ملفات المصدر لا تغير حدود الدراسة المعتمدة في المنصة. تخضع البيانات لشروط مزوديها.

- **Soil code reference:** supplied workbook `Soil_complete_table_legend_123_codes (1).xlsx`, available unchanged as `Soil_complete_table_legend_123_codes.xlsx`. All 123 lookup codes, 106 FAO units and notes are preserved. Exact DOMSOI → Code join matches all 53 reference map features and all eight dominant codes, with names identical. Counts are number of source polygon records, not area. No changes to analytical soil classification.
