# W2 Where - method, decisions, inferences, viva

Owner: Sri Charan (BT2024143). Built to the same standard as [W1](../w1_when/README.md).

## 1. Status and how to run

- Pipeline: `.venv/Scripts/python.exe run_all.py` (prepare, W1, then `python -m workflows.w2_where.build`, about one minute for W2). Writes `outputs/` and the 9 PNGs in `figures/`.
- Tests: `.venv/Scripts/python.exe -m unittest discover -s tests -v` (9 W2 unit tests on synthetic data in `tests/test_w2.py`, plus the app smoke test, which moves every W2 control once) and `.venv/Scripts/python.exe tests/verify.py` (11 W2 checks recomputed with plain pandas and scipy). All pass on 17 Nov 2026.
- App page: `.venv/Scripts/streamlit.exe run app/Home.py`, then "Where". DBSCAN labels are precomputed for every grid setting; the district threshold and k are re-run live on the small district table.
- Code, figures and this file were drafted by AI (Opus 5.5) at Lohith's request, from the pilot handoff that stood in this file on 16 Nov. **The owner has to verify every decision and number before this section counts as done**. Section 9 is the checklist for that.

Every number below is read from `outputs/results.json` (written as `r[...]`) or an output CSV. Numbers are rounded here.

## 2. The question, and the link to A1

**Are there kinds of places, beyond busy and quiet?**

A1 (Fig 9 to 18) mapped volume by division. W2 asks a clustering model what it finds in the coordinates, shows that it finds addresses and volume again, then changes the unit of analysis so that the mix of crime can be compared between districts with volume taken out.

## 3. The workflow as built

The steps and their names follow the report's W2 section and the unrolled diagram (Fig. 10, `w2_09_workflow.png`). Figure numbers are the report's; every figure is also on the Where page of the app.

| Iteration | Step (as in the report) | What it is | Figure (report number, `figures/` file) |
|---|---|---|---|
| 1 | Data | 875,087 located records of 2020-2023 as 76,404 distinct coordinates with their record counts, projected to metres | - |
| 1 | Visualization: density map | Records per 250 m cell on a log scale, with the district outlines. Reports pile up on a few points | Fig. 11, `w2_01_density.png` |
| 1 | Model: DBSCAN hotspots | DBSCAN on the distinct coordinates, weighted by records, at 18 settings: radius 25-300 m by 50, 100, 200 records per core point | App: the full grid (`outputs/dbscan_grid.csv`) |
| 1 | Visualization of the model: hotspots and address stacks | Hotspots at 50, 100 and 200 m; records per coordinate ranked, with the largest stacks named | Figs. 12-13, `w2_02_dbscan_radii.png`, `w2_03_stacks.png` |
| 1 | Knowledge K1 | The radius decides what a hotspot is, and every setting ranks divisions by volume again (Spearman 0.65 to 1.00) | - |
| Loop | Feedback loop: change the unit, compare mix instead of volume | Reporting district instead of coordinate; family shares with 0.5 added; centred log-ratio, which takes volume out | - |
| 2 | Changed data | 938 districts with 300 or more records, by 10 crime families, in clr coordinates | `outputs/district_table.csv` |
| 2 | Model: PCA and k-means | PCA; k-means for k = 2 to 8 with silhouette, bootstrap stability and Ward as a cross-check; Moran's I and join counts | App only: `w2_08_k_selection.png`, `w2_05_biplot.png` |
| 2 | Visualization: the crime mix of districts | Maps of PC1 and PC2; type map with each type's profile; clustering on counts against clustering on mix (a check) | Figs. 14-16, `w2_06_pc_maps.png`, `w2_07_types.png`, `w2_04_counts_vs_mix.png` |
| 2 | Knowledge K2 | Crime mix varies along a violence-property gradient that is spatially coherent, almost unrelated to volume and crosses division borders | - |

## 4. Method, step by step

1. **Located records** (`build.py:main`). Records of 2020-2023 (`in_core`); the 2,240 records at (0, 0) were set to missing by `shared/prepare.py` and are left out of the maps. 875,087 records remain (`r["data"]`).
2. **Distinct coordinates** (`hotspots.py:coordinate_stacks`). One row per (lat, lon) with its records, its number of distinct address strings, its most frequent address, division and crime family.
3. **Projection** (`spatial.py:project`). Equirectangular around 34.05 N, 118.25 W. Over 50 km the scale error is well under 1%, far below the hundred-block rounding of the addresses.
4. **DBSCAN** (`hotspots.py:dbscan_labels`, scikit-learn). `eps` = radius in metres, `min_samples` = records, `sample_weight` = records at the coordinate. Weighting a coordinate by its count gives the same core points as repeating it once per record (unit test `test_weights_equal_repeated_records`), on 11 times fewer rows.
5. **Grid** (`hotspots.py:sensitivity_grid`). Six radii by three minimum counts. For each: clusters, share of clusters with 1-3 coordinates, the largest cluster's share of all records, share of records in any cluster, and the Spearman correlation between hotspot records per division and all records per division (`division_spearman`).
6. **Concentration** (`hotspots.py:ranked_curve`). Records per coordinate, ranked; coordinates with 100 or more records.
7. **District table** (`build.py:district_table`). Records per reporting district and crime family (10 families, the A1 grouping), with division, bureau and a centre: the polygon centroid (`spatial.py:ring_centroid`, shoelace formula on the projected outer ring) where a polygon exists, otherwise the median coordinate of the district's records.
8. **Threshold** (`mix.py:keep_districts`). Keep districts with 300 or more records.
9. **Log-ratio** (`mix.py:clr`). Add 0.5 to every cell, take logs, subtract each row's mean log. Rows sum to zero (unit test). Multiplying a district's counts by any factor leaves its row unchanged, so volume is gone (unit test `test_volume_is_removed`, without the pseudocount).
10. **PCA** (`mix.py:pca`). On the clr table. Signs fixed so the largest loading of each component is positive.
11. **k-means and k** (`mix.py:k_selection`, `choose_k`). k = 2 to 8, 20 starts each. Silhouette on the clr coordinates. Stability: refit on 50 bootstrap resamples of the districts and compare each refit's labels of all districts with the full fit (mean adjusted Rand index). Ward clustering at the same k, compared by ARI. **k is the largest k with mean stability of at least 0.8.**
12. **Types** (`mix.py:order_types`, `type_profiles`). Types are numbered by their mean PC1 score. A type's profile is the log2 ratio of its pooled family shares to the city's shares.
13. **Volume and borders** (`mix.py:volume_quartile`, `nmi`). The same k-means on log counts (no closure) is the comparison. NMI of each clustering with the district's volume quartile, and with its division.
14. **Space** (`spatial.py`). Neighbours are the six nearest district centres. Join count: share of district-neighbour pairs with the same type, against 499 shuffles of the types over the same graph. Moran's I of PC1 and PC2 with row-standardised six-nearest-neighbour weights, against 499 shuffles. Coordinates are never an input to the clustering.
15. **Sensitivity** (`build.py:sensitivity_section`). The K2 statistics at k = 2 to 6 and at 100, 300 and 1,000 records per district.

## 5. Decisions

| Decision | Value | Reason | Evidence | How it was tested |
|---|---|---|---|---|
| Unit for M1 | Distinct coordinates, weighted | Same result as every record, 11x smaller | 875k records on 76k points | Unit test against repeated points |
| DBSCAN grid | 25-300 m by 50/100/200 | Covers "one address" to "one district" | `dbscan_grid.csv` | All 18 settings in the app |
| Figure settings | 50, 100, 200 m at 100 records | The pilot's three; show the two failure modes and the middle | 72% small clusters at 50 m; 51% of records in one cluster at 200 m | Same table in verify.py against the pilot |
| Small cluster | 1-3 coordinates | Three hundred-block points is one stretch of street, not an area | - | - |
| Projection | Equirectangular at 34.05 N | Error far below address rounding; no GIS dependency | 1 degree of latitude = 111.2 km (unit test) | - |
| Unit for M2 | Reporting district | The smallest unit LAPD records itself; finer than division, coarse enough for stable shares | 1,207 codes; 1,135 polygons | - |
| Minimum records per district | 300 | Keeps 96.3% of records; every kept district has at least one record in every family (min cell 1), so the clr needs no imputation beyond the pseudocount | `r["iteration2"]["min_cell_kept"]` | K2 statistics at 100 and 1,000 (section 6) |
| Pseudocount | 0.5 | The usual Jeffreys-style choice; small next to 300 records | - | Similar results at 1,000 records per district, where 0.5 is negligible |
| Families | The 10 A1 families | Same grouping as A1 and W1 | - | - |
| Premise mix | Not in the profile | Premise and crime family overlap (shop theft is at shops); kept to describe types afterwards | Type 2: 24.7% business premises against 16.3% citywide | - |
| Time of day | Not a feature | Default times (12:00, 00:01) concentrate in identity theft and would bring the mix back in | - | - |
| Clustering space | Euclidean on clr (all components) | Equals the Aitchison distance between compositions | - | - |
| k | 3 | Largest k with bootstrap stability of at least 0.8 | stability 0.955, 0.827, 0.792 for k = 2, 3, 4; silhouette 0.25, 0.24, 0.16 | Sensitivity k = 2 to 6; any k in the app |
| Neighbours | 6 nearest district centres | Districts are irregular; a fixed count gives every district the same weight | - | Planted-pattern and shuffled unit tests |
| Permutations | 499 | Smallest p is 0.002 | - | - |
| Districts with no polygon | Centre = median record coordinate; drawn as a point | 72 codes, 1,994 records; one kept district (0663) | `r["data"]`, `r["iteration2"]["kept_without_polygon"]` | verify.py |
| Type names | Describe the mix only | Never the people or the neighbourhood | - | - |
| Colours | Categorical for types (no blue or orange); blue-orange diverging for PCs; no web tiles | Blue and orange mean less and more; the demo must run offline | - | - |

## 6. Results, with where to find them

**Iteration 1** (`r["iteration1"]`).

- 875,087 located records sit on **76,404 distinct coordinates**. 1,054 coordinates hold 100 or more records, together 23.0% of all records; 5,468 coordinates (7%) hold half; 18,085 hold one record (`concentration`).
- The largest stacks (`top_stacks`): 1,443 records on one coordinate under two recorded address strings, then 1,224, 1,111, 1,041, 974, 964 and 946; the twelfth holds 732. Fig. 13 and the app show them by rank and division only: nothing is reported below reporting-district level. (`results.json` keeps the hundred-block address for checking; it is not shown.)
- DBSCAN at 100 records per core point (`dbscan_figure`):

| Radius | Clusters | Clusters of 1-3 coordinates | Largest cluster, share of all records | Spearman with division totals |
|---|---|---|---|---|
| 50 m | 1,400 | 72% | 0.2% | 0.79 |
| 100 m | 1,746 | 26% | 2.8% | 0.88 |
| 200 m | 540 | 4% | 51.1% | 0.95 |

Across all 18 settings the Spearman correlation lies between 0.65 and 1.00 (`dbscan_grid`).

**Iteration 2** (`r["iteration2"]`).

- 938 of 1,207 districts kept, holding 96.3% of records.
- PCA (`pca_explained`, `pca_loadings`): PC1 40.5%, PC2 17.9%, PC3 12.3%. PC1 loads burglary (+0.58), theft from vehicle (+0.36), other theft (+0.27) against aggravated assault, robbery and homicide (-0.49), simple assault (-0.33), sex offences (-0.27): a violence-property axis. PC2 loads other theft (+0.75) against identity theft and fraud (-0.44) and vehicle theft (-0.41). PC1 has a Spearman correlation of only -0.20 with district volume.
- k selection (`k_selection`):

| k | Silhouette | Stability (ARI) | Ward agreement (ARI) |
|---|---|---|---|
| 2 | 0.25 | 0.96 | 0.37 |
| **3** | **0.24** | **0.83** | **0.48** |
| 4 | 0.16 | 0.79 | 0.55 |
| 5 | 0.15 | 0.65 | 0.53 |
| 6-8 | 0.14-0.15 | 0.60-0.70 | 0.35-0.42 |

- Types at k = 3 (`type_sizes`, `type_records`, `type_profiles_log2`, `type_premise_share`):

| Type | Districts | Records | Mix against the city (log2) | Premises |
|---|---|---|---|---|
| 1 Violence and vehicle theft | 407 | 356,671 | assault/robbery +0.4, simple assault +0.3, vehicle theft +0.3; other theft -0.8, burglary -0.6 | business 10.6%, residence 37.8% (city 16.3%, 33.8%) |
| 2 Other theft | 157 | 207,016 | other theft +0.7; identity theft -0.7, vehicle theft -0.5, burglary -0.5 | business 24.7%, residence 22.8% |
| 3 Burglary and theft from vehicles | 374 | 281,190 | burglary +0.7, theft from vehicle +0.4, identity theft +0.2; assault/robbery -0.7, simple assault -0.5 | business 17.3%, residence 36.8%, vehicle/transit 2.5% (city 4.7%) |

- Volume (`nmi`): clustering on log counts has NMI **0.62** with the volume quartile; clustering on the mix has **0.04**. NMI with division: 0.16 for the mix types, 0.05 for the count groups.
- Space (`join_count`, `moran`): **67.7%** of a district's six nearest districts share its type, against 37.4% under shuffling (highest of 499 shuffles 39.9%, p = 0.002). Moran's I is 0.73 for PC1 and 0.34 for PC2 (highest shuffle 0.06, p = 0.002 for both).
- Borders: 18 of 21 divisions contain all three types (`divisions_with_all_types`). By bureau, type 1 is 82% of South Bureau's districts, type 3 is 63% of West and 53% of Valley; Central is mixed.
- Sensitivity (`r["sensitivity"]`): at k = 2 to 6, NMI with volume stays at 0.01 to 0.05 for the mix and 0.48 to 0.62 for counts, and the same-type share is always above every one of the 499 shuffles (0.79 against at most 0.53 at k = 2; 0.44 against at most 0.22 at k = 6). At 100, 300 and 1,000 records per district the same-type share is 0.67, 0.68 and 0.61 against about 0.37 by chance.

## 7. Inferences

**K1. In this data a DBSCAN hotspot is a pile of records on one geocoded point, and the radius, not the data, decides what counts as a hotspot.** Every address is rounded to its hundred-block, so a busy block or a large site becomes one coordinate carrying hundreds of records. At 50 m, 72% of clusters cover one to three coordinates, so DBSCAN is only listing busy addresses. At 200 m one cluster takes 51% of all records, so it is drawing half the city. Settings in between avoid both extremes (at 100 m and 100 records, 26% of clusters are one to three coordinates and the largest holds 2.8% of records), but at every setting the hotspots per division, with each coordinate counted in its most common division, rank the same way as division totals (Spearman 0.65 to 1.00; 0.79 at 50 m, 0.88 at 100 m). The model learned volume again, which A1 had already mapped. Distance here measures how addresses were rounded, not how places relate to each other.

**K2. Once volume is taken out, districts differ in crime mix along a few axes, and those differences are spatially coherent, almost unrelated to volume, and cut across division borders.** PC1 (40%) runs from districts where assault and robbery make up a large share of reports to districts where burglary and theft from vehicles do. The PC1 and PC2 maps are smooth (Moran's I 0.73 and 0.34) even though no model was given a coordinate, so neighbouring districts really do have similar mixes. Clustering the mix gives types that are almost unrelated to volume (NMI 0.04, against 0.62 when the same clustering is run on counts) and only weakly related to divisions (0.16): 18 of 21 divisions contain all three types. The silhouette is at most 0.25 for any k, so the fair description is **a gradient, cut into three groups for the map**, not three sharp kinds of place. A1's division maps hide this, because inside one division the districts sit at different points of the gradient.

## 8. Limits and what is not claimed

- **No rates, no risk.** There is no population or footfall denominator. A type says what share of a district's reports falls in each family, not how safe it is.
- **Reports, not crime.** Reporting differs by offence and by community; a mix partly reflects who reports what.
- **Modifiable areal unit problem.** Other district borders would give somewhat different types. The 100 and 1,000 thresholds and the gradient view reduce the dependence on any one partition; they do not remove it.
- **Weak clusters.** Silhouette 0.24 at k = 3. The PCA maps are the main result; the types are a summary of them.
- **Neighbours by centre distance.** Six nearest centres, not shared borders. Large edge districts have far neighbours.
- **Polygons.** Today's LAPD reporting-district file, downloaded 17 Nov 2026; 72 codes in the 2020-2023 records (1,994 records) have no polygon and are drawn as points at the median position of their records.
- **Place names** for the largest stacks were added by hand from their public street addresses.
- Fit on 2020-2023 only; 2024 is incomplete (W1).

## 9. Viva question bank

1. **Why do 50 m and 200 m give such different answers, and which is right?** Neither. Records sit on hundred-block points. At 50 m only stacked addresses reach 100 records, so clusters are single addresses (72% have 1-3 coordinates). At 200 m dense areas chain together and one cluster holds 51% of records. The radius decides the answer; the data does not.
2. **What does one coordinate stand for?** A hundred-block address, so a whole block or large site. 875k located records sit on 76k points.
3. **Are the stacks errors?** No. They are how addresses are recorded: the largest holds 1,443 records under two address strings. The point is that a distance method cannot tell such a stack from a neighbourhood. We do not name the sites: nothing is reported below reporting-district level.
4. **Why weight coordinates instead of using every record?** Same core points (tested), 11 times fewer rows.
5. **Why not cluster shares directly?** Shares sum to one, so they are not free to vary; a rise in one forces falls elsewhere and Euclidean distance on shares is distorted. The clr maps them into ordinary space, where distance is the Aitchison distance.
6. **Why add 0.5?** The log of zero is undefined. At 300 records per district every kept cell already has at least one record; 0.5 is small next to that.
7. **Your silhouette is 0.24. Are the types real?** They are stable (bootstrap ARI 0.83) but not well separated. The data is a gradient; the types cut it for the map. The report leads with the PC maps.
8. **Why k = 3?** The largest k whose types come back under resampling (ARI at least 0.8). k = 4 drops to 0.79 and the silhouette falls from 0.24 to 0.16.
9. **Coordinates were not an input. Why are the types contiguous?** Because neighbouring districts really have similar mixes: 68% of neighbours share a type against 37% by chance; Moran's I 0.73 for PC1. This is a finding, not something built in.
10. **How do you know volume is gone?** By construction (scaling a row does not change its clr; unit test) and in the result: NMI with volume quartile 0.04, against 0.62 when the same method clusters counts. PC1 has a rank correlation of -0.20 with volume.
11. **Does this just redraw the divisions?** No: NMI with division 0.16, and 18 of 21 divisions contain all three types.
12. **What if the district borders were different?** The modifiable areal unit problem: types would shift. The gradient and its spatial coherence hold at 100, 300 and 1,000 records per district, but no other partition was tried.
13. **Why is this not a map of dangerous areas?** No denominator, and counts are reports. A type is a share profile: type 1 has a larger share of assault reports, not more assault per person.
14. **Why are the type names about crime and not places?** Names must describe the mix, never the people or the neighbourhood.
15. **Why six neighbours?** A common choice for irregular areas: every district gets the same number of neighbours, whatever its size. The unit tests show the statistic detects a planted pattern and ignores a shuffled one.
16. **Why not premise in the profile?** It overlaps the crime family (shop theft happens in shops). It is used afterwards to describe types: type 2 has 24.7% business premises against 16.3% citywide.
17. **What about time of day?** Left out on purpose: default times concentrate in identity theft and would smuggle the mix back in.
18. **Why no basemap?** The demo must run offline, and street detail below district level is not claimed.

## 10. Sources

- Polygons: LAPD Reporting Districts, City of Los Angeles GeoHub feature service `PD_ReportingDistrictsS` (ArcGIS REST query, GeoJSON, all 1,135 features), downloaded 17 Nov 2026 to `data/reference/reporting_districts.geojson`.
- DBSCAN: Ester, Kriegel, Sander and Xu (1996). Compositional data and the clr: Aitchison (1986). Silhouette: Rousseeuw (1987). Cluster stability by resampling: Hennig (2007). Moran's I: Moran (1950). Join counts: Cliff and Ord (1981). Modifiable areal unit problem: Openshaw (1984). Full entries in `report/refs.bib`; written from memory, so check them at report assembly.
