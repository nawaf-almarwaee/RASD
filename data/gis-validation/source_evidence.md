# RASD reference evidence — 2026-12-23

## Existing basin labels: official mentions, not spatial matching
The existing basin inventory has 70 approximate polygon IDs; seven have tentative names. The sources below establish that each name occurs in government publications. They do **not** establish that the corresponding gridcode matches the government basin geometry. Keep approved name fields empty until spatial matching of official outlets or polygons, and do not name the 63 remaining polygons by proximity alone.

| gridcode | Existing name | Government mention |
|---|---|---|
|30|وادي خليص|[MEWA, 2023-11-27, p.7](https://www.mewa.gov.sa/ar/MediaCenter/PressReleases/PressFiles/2023-11-27.pdf#page=7)|
|48|وادي فاطمة|[Saudi Press Agency](https://www.spa.gov.sa/ar/19d2c5e974r)|
|17|وادي رابغ|[MEWA 2024-08-29](https://www.mewa.gov.sa/ar/MediaCenter/PressReleases/PressFiles/2024-08-29.pdf#page=38)|
|58|وادي نعمان|[Royal Commission via SPA](https://www.spa.gov.sa/N2027537)|
|81|وادي الليث|[MEWA dam project](https://www.mewa.gov.sa/ar/MediaCenter/News/Pages/News6582020.aspx)|
|41|وادي مريخ|[Jeddah Municipality via SPA](https://www.spa.gov.sa/1921426)|
|46|وادي قوس|[Ministry of Justice court document](https://www.moj.gov.sa/RCdocumentsFile/8-shaban/140-1353-1-2-19-495-14390817.pdf#page=3)|

For example, the MEWA Al-Lith dam catchment is about 1,890 km² *at the dam*, whereas provisional polygon 81 is 2,851 km²; the two areas do not establish identity.

## Flood event evidence
Original project inventory: 36 documentary events, no verified pixel coordinates or independent negative observations. Preserve as documentary evidence. Do not substitute town or gauge centroids for flooded pixels. Global Flood Records (DFO, 2026, [DOI](https://doi.org/10.5281/zenodo.19288171)) publishes CSV and GPKG, but attempted CSV download returned HTTP 403. No source rows ingested. [Global Flood Database MODIS](https://developers.google.com/earth-engine/datasets/catalog/GLOBAL_FLOOD_DB_MODIS_EVENTS_V1) maps events for 2000–2018 at 250 m, but the presence of specific local event records or inundation pixels was not verified. [UNOSAT flood portal](https://unitar.org/about/news-stories/news/maximizing-our-impact-through-data-sharing-unosat-flood-portal) is another candidate; local event geometry has not been obtained. No ROC/AUC calculated.

## Boundary
No corrected shapefile was found in the available files. Existing repository boundary union: 151,076.96 km². Historical report Study_Area_Floods_7 describes a corrected boundary of approximately 202,600 km², without supplying its actual geometry. A numerical area cannot reconstruct its shape. The pilot uses only the existing repository geometry.
