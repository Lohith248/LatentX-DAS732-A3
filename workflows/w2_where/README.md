# W2 Where - plan and handoff

Owner: Sri Charan (BT2024143). Read [the team plan](../../A3_PLAN.md) first, then [W1](../w1_when/README.md) as the worked example. W1 is finished and shows the standard: same folder layout, same style, same kind of evidence.

## The question

Are there kinds of places, beyond busy and quiet?

A1 (Fig 9 to 18) mapped volume by division. W2 asks what a clustering model finds in the coordinates, discovers that it finds addresses and volume again, and then changes the unit of analysis so that the mix of crime can be compared between districts.

## What is already there for you

- `data/processed/incidents.parquet` after `python -m shared.prepare`. Columns you need: `lat`, `lon` (missing where the source had 0,0), `rd`, `area_name`, `bureau`, `crime_family`, `premise_family`, `location`, `in_core`.
- `shared/style.py`: the team plot template, colours, `save_png`. `shared/workflow_diagram.py`: you only supply the labels for your diagram.
- The app shell `app/Home.py`. Your page is `app/pages/2_Where.py`.
- scikit-learn is in the locked environment. Do not add geopandas; plain GeoJSON with Plotly is enough.

## Measured on 16 Nov (pilot, 2020 to 2023; the pipeline must reproduce these)

- 875,087 located records sit on 76,404 distinct coordinates. 1,054 single coordinates hold 100 or more records.
- DBSCAN on those coordinates, weighted by record count, depends entirely on the radius:

| Radius | Min records | Clusters | Clusters with 3 or fewer coordinates | Largest cluster, share of all records |
|---|---|---|---|---|
| 50 m | 100 | 1,400 | 72% | under 1% |
| 100 m | 100 | 1,746 | 26% | 3% |
| 200 m | 100 | 540 | 5% | 51% |

- The largest stacks are named places: Union Station (1,443 records, 2 addresses), then malls at 700 S Figueroa, 9300 Tampa, 10200 Santa Monica, Hollywood and Highland, The Grove, 700 W 7th. Shoplifting leads at the malls, simple assault at the station.
- Hotspot records per division against division totals: Spearman 0.79. The hotspots re-draw A1 Fig 9.
- 938 of 1,207 reporting districts have 300 or more records and hold 96.3% of them. No empty cells in the district by family table at that threshold.
- k-means on the log-ratio mix: silhouette 0.25 (k=2), 0.24 (k=3), 0.16 (k=4), 0.15 (k=5). **The structure is a gradient, not sharp types.**
- Clustering the same districts on log counts gives groups that follow volume (NMI with volume quartile 0.52). On the log-ratio mix it is 0.03. This pair of numbers is the proof that the transformation did its job.
- At k=4, 57.0% of a district's six nearest districts share its type, against 27.5% by chance (highest of 499 shuffles: 29.7%). Coordinates were never given to the clustering.
- NMI between type and division: 0.17. All 21 divisions contain three or more types.

## The workflow

| Step | What to build |
|---|---|
| T1 | Located records, projected to metres (equirectangular around 34.05 N is accurate enough at city scale) |
| V1 | Density map of incidents |
| M1 | DBSCAN on distinct coordinates with `sample_weight` = record count, over the grid in the table above |
| Diagnostic | Ranked curve of records per coordinate. The sensitivity table. The clusters at 50, 100 and 200 m as three small maps. The top stacks with their names |
| K1 | A hotspot here is whatever the radius says: single addresses at 50 m, half the city at 200 m. In both cases it ranks places by volume. Coordinates are hundred-block positions, so distance measures address granularity |
| **Feedback loop T2** | Change the unit to the reporting district. Count by crime family, keep districts above a minimum count, turn counts into shares (add 0.5 to each cell first), apply the centred log-ratio transform |
| M2 | PCA on the transformed mix. k-means for k = 2 to 8 with silhouette and bootstrap stability (adjusted Rand index between resamples). Ward clustering as a cross-check |
| V2 | Map of the first two principal components (continuous). Map of district types. PCA biplot with the family loadings. Heatmap of each type's mix against the city mix. The k-selection chart |
| K2 | Crime mix varies along a small number of axes and is spatially coherent. Types do not follow volume and do not follow division borders |

Statistics: join-count permutation test for the types (the 57.0% against 27.5% figure), Moran's I with a permutation p-value for PC1 and PC2, NMI of type against volume and against division. Use the six nearest district centroids as neighbours and say so.

## Supplementary data

Reporting-district polygons: `https://services.arcgis.com/xsiPoFK0f7RrxF0D/arcgis/rest/services/PD_ReportingDistrictsS/FeatureServer/0/query?where=1=1&outFields=*&f=geojson`. One request returns all 1,135 polygons. `REPDIST` is the district number as an integer (301 is `rd` "0301"). Save it to `data/reference/reporting_districts.geojson` and record the download date. The data has 1,207 district codes, so some will not match. Count them, say how many records they hold, and draw them as points at their median coordinate.

## Decisions that are yours (write each with its reason at the end of this file)

1. DBSCAN grid: keep the pilot grid or change it, and which three settings go in the figure.
2. Minimum records per district (pilot used 300).
3. k for the map. The silhouette says 2 or 3. More types read better on a map but are less stable. Whatever you choose, the report states the silhouette.
4. Whether premise mix joins the profile. Default is no: keep it for describing the types afterwards.
5. Names for the types. Describe the mix ("more shop theft, less vehicle crime"), never the people or the neighbourhood.

## Traps

- **Do not oversell the types.** With a silhouette near 0.2 the honest statement is "a gradient, cut into k groups for the map". Lead with the PCA maps.
- **The stacks are real places.** Do not call them geocoding errors. The point is that one coordinate stands for a whole mall, so a distance-based method cannot tell a mall from a neighbourhood.
- **Time of day is not a feature.** Default times (12:00 and 00:01) concentrate in identity theft, so a time-of-day share would smuggle the crime mix back in.
- **Shares need the log-ratio transform.** Shares sum to one, so they are not free to vary independently. Be ready to explain that in one sentence.
- **Modifiable areal unit problem.** Different district borders would give somewhat different types. Say it in the limits.
- **No rates, no risk.** There is no population denominator. A type describes what is reported there, not how safe it is.
- **Categorical colours for types, a diverging scale for principal components.** No web map tiles: the demo must run offline.
- Fit on 2020 to 2023 only.

## Figures (about seven, same export route as W1)

1. Density map. 2. DBSCAN at three radii. 3. Records per coordinate, ranked, with the named stacks. 4. Counts clustering against mix clustering (the 0.52 and 0.03 pair). 5. PCA biplot. 6. Map of PC1 and PC2. 7. Map of types with the profile heatmap. Plus your unrolled workflow diagram.

## App page

Same order as the W1 page. Live controls: DBSCAN radius and minimum records (precompute the grid), minimum district count, k. The examiner should be able to ask "what if k is 5" and see the map, the silhouette and the neighbour statistic change.

## Done means

- `python -m workflows.w2_where.build` rebuilds every output and figure from the parquet.
- Unit tests for the log-ratio transform (rows sum to zero) and the join-count statistic (a planted spatial pattern is detected, a shuffled one is not).
- Every number in your report section comes from `outputs/results.json`.
- You can explain every figure and every choice without notes.

## Viva questions to prepare

1. Why does DBSCAN give such different answers at 50 m and 200 m, and which one is right?
2. What does one coordinate stand for in this data?
3. Why can you not cluster shares directly?
4. Your silhouette is 0.2. Are these clusters real?
5. Coordinates were not an input. Why are the types contiguous?
6. What changes if the district borders were drawn differently?
7. Why is this not a map of dangerous areas?
8. How do you know volume is gone from the result?
