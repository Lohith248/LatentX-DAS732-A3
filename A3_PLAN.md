# DAS732 A3 - LatentX visual analytics plan

Written 16 Nov 2026. Hard deadline Sun 29 Nov 2026, 11:59 pm IST. Team soft deadline Thu 26 Nov. Viva and live demo in the week of 30 Nov.

Team: Lohith P (BT2024248), Sri Charan (BT2024143), R Anish Reddy (BT2024228).

## 1. What the brief asks, and where this plan answers it

A3 is 20 marks: 10 for the viva and live demo, 10 for deliverables. Marks are awarded per student. Absence from the viva is 0.

| Brief or rubric line | Where it is met |
|---|---|
| Statistical analysis | W1 heaping index, chi-square, STL, changepoint. W2 Moran's I. W3 Cramer's V, lift |
| Classical data mining (unsupervised) | W2 DBSCAN then k-means / Ward. W3 association rules |
| Supervised machine learning | W1 forecasting. W3 classification |
| Workflow with visualization and analysis | Every workflow has V and M in iteration 1 and V in iteration 2 |
| Clear feedback loop for significant transformation | One per member, section 4. Each one changes the data, not just a parameter |
| Second iteration has visualization | All three. W1 and W2 also refit a model. |
| Unrolled workflow diagram with a "Feedback loop" edge, minimal self-loops | Section 3 team diagram, plus one per workflow in the report |
| Rationale behind visualizations | One sentence per figure in the report: why this chart for this question |
| Supplementary data | LAPD reporting-district polygons (W2), LAPD MO code lookup (W3). Section 2 |
| Data handling beyond A1 | De-heaping, change of spatial unit with log-ratio transform, leakage filter with TF-IDF |
| Correctness for time and space | Section 7 guards |
| Report, images folder, video | Section 8 |
| A1 report as appendix | Appendix A of the report, not assessed |

## 2. Dataset decision

We keep the A1 and A2 dataset: the official LAPD "Crime Data from 2020 to Present" table (`2nrs-mtv8`, CC0), frozen as `../A1/Crime_Data_from_2020_to_2024.csv`. The brief says the report "should ideally refer to the visual exploration of the core dataset in A1", so a new dataset would lose marks, not gain them.

- 1,004,894 rows, 28 columns, SHA-256 `6f0d7e066dd98b4f755041185e2e2573cc8779841126a1110dea7fb00a53373f`. Never edit, refresh or replace it.
- Comparable window: occurrence dates 2020 to 2023, 877,327 rows. 2024 is incomplete after LAPD moved to NIBRS on 7 Mar 2024.
- The A2 gridMET climate data is not used. It covers three months of 2020 and adds nothing to this story.
- The file is 255 MB, over the GitHub limit. It stays out of the repo. Each member already has it from A1; the pipeline checks the hash before running.

Supplementary data, both small and both from the City of Los Angeles:

1. LAPD Reporting Districts polygons, ArcGIS feature service `PD_ReportingDistrictsS` (1,135 polygons found on 16 Nov; the data has 1,207 district codes). Used for the W2 map and for spatial neighbours. If the join leaves gaps, unmatched districts are drawn as points at their median incident coordinate and the report says so.
2. LAPD MO code lookup (the PDF attached to the dataset page), to give W3's codes readable names. Availability to be confirmed on day 1. Without it W3 still runs, with codes shown as numbers.

## 3. The story

A1 asked when, where and what was reported, "and which visible changes are recording artefacts rather than patterns". A1 answered by looking. A3 goes one step further:

> **When a model is fitted to LAPD reports, how much of what it learns is the recording process and not the crime? And what is left once that is transformed away?**

All three workflows have the same shape. A first view and a first model look convincing. A diagnostic view shows the model has learned how the form is filled in. That inference sends us back to transform the data. The second look shows something A1 could not.

Team-level unrolled diamond (Keim et al. 2008). Each workflow in section 4 fills in these boxes.

```mermaid
flowchart LR
  D0[(D0 frozen LAPD CSV)] -->|T1 clean, type, family map| D1[(D1 incident table)]
  D1 -->|mapping| V1[V1 first views]
  D1 -->|data mining| M1[M1 first model]
  M1 -->|model visualization| V1
  V1 --> K1{{K1 inference: the model learned an artefact}}
  M1 --> K1
  K1 ==>|Feedback loop| T2[T2 significant transformation]
  T2 --> D2[(D2 transformed data)]
  D2 -->|mapping| V2[V2 second views]
  D2 -->|data mining| M2[M2 second model]
  M2 -->|model visualization| V2
  V2 --> K2{{K2 knowledge}}
  M2 --> K2
```

## 4. The three workflows

Numbers marked "pilot" were measured on 16 Nov with a read-only script on the 2020 to 2023 rows. The pipeline must reproduce them before they go in the report.

### W1 When - Lohith P

**Question.** Can daily reports be forecast, and what does the forecast say about the 2024 gap?

| Step | Content |
|---|---|
| T1 | Daily counts by occurrence date, 2020 to 2023, in total and by crime family |
| V1 | Daily series with STL panels (trend, weekly, yearly, remainder). Calendar heatmap |
| M1 | Seasonal-naive baseline, then a seasonal model (statsmodels SARIMAX or ETS with weekly and yearly terms). Rolling-origin test on 2023 |
| Diagnostic view | Remainder and forecast error grouped by day of month. Same series by report date |
| K1 | The largest errors fall on the 1st of every month and on 1 Jan. They are default dates, not events |
| **Feedback loop T2** | **De-heap the dates.** Per family and month, measure the excess on day 1 over the expected level from days 2 to 28, then redistribute it across the month. Same for 1 Jan across the year. Flag each record as exact or approximate date. Raw series is kept beside the adjusted one |
| V2 | Before and after: STL remainder, day-of-month profile, forecast error. Then actual 2024 against the forecast with its interval |
| M2 | Same model refitted on the adjusted series. Counterfactual forecast for 2024 |
| K2 | How much error was the artefact. How many reports the legacy file is missing in 2024, with a range. When the break happened according to a changepoint test, against the known 7 Mar date |

Statistics: a Whipple-style heaping index per family, chi-square test of day-of-month uniformity before and after, Ljung-Box on residuals, CUSUM or PELT changepoint on the actual to expected ratio.

Pilot evidence. Day 1 averages 859 reports against 589 for days 2 to 28 (1.46 times). By report date the ratio is 1.04, so the spike is in the dating, not the workload. 22.6% of day-1 records were reported more than 30 days late against 5.3% on other days. 14.3% of identity thefts are dated the 1st (3.3% expected). Occurrences peak on Friday, reports peak on Monday. In 2024, January is 18,926 and December is 4,697.

Check that makes the 2024 number believable: A1 Fig 2 found Jan and Feb 2024 at 103% and 101% of the usual level. The forecast must land close to actual in those two months before the gap estimate is trusted.

### W2 Where - Sri Charan

**Question.** Are there kinds of places, beyond busy and quiet?

| Step | Content |
|---|---|
| T1 | Valid coordinates only (drop the 0,0 rows), projected to metres |
| V1 | Density map of incidents |
| M1 | DBSCAN hotspots, run on unique coordinates with their counts as weights |
| Diagnostic view | Rows per unique coordinate, as a ranked curve. How many unique coordinates each "hotspot" contains |
| K1 | Hotspots are stacks of records on single hundred-block points, and they repeat A1's volume map. Point density measures the geocoder and volume |
| **Feedback loop T2** | **Change the unit and remove volume.** Aggregate to the 1,207 reporting districts. Build each district's profile: share by crime family, share by time of day, weekend share, premise mix. Drop districts below a minimum count. Apply the centred log-ratio transform so shares can be clustered properly |
| V2 | Map of district types. PCA scatter. Heatmap of the type profiles. Silhouette and stability chart for the choice of k |
| M2 | k-means and Ward clustering on the profiles. k chosen by silhouette and bootstrap stability, not by eye |
| K2 | A small number of crime-mix regimes that cut across the 21 division borders used in A1 |

Statistics: Moran's I with a permutation test on the cluster types. Coordinates are not given to the clustering, so if neighbours still share a type, that is a finding about space and not something we built in. Cross-tabulation of type against division.

Pilot evidence. 875,087 valid rows sit on only 76,404 unique coordinates (11.5 rows each). 5,467 points hold half of all rows. The largest single point has 1,443 records. District volume is very uneven: median 616, 5th percentile 2, so a minimum-count filter is needed.

### W3 What - R Anish Reddy

**Question.** Does the modus operandi text carry information beyond the crime code?

| Step | Content |
|---|---|
| T1 | One row per incident with context fields and the MO codes split into a basket. Crime family from A1's `crime_family_map.csv` |
| V1 | Confusion matrix heatmap. Permutation importance chart |
| M1 | Classifier for crime family (multinomial logistic baseline, then gradient boosted trees), stratified split by time |
| Diagnostic view | For each MO code, the share of its records in a single family (purity), against how common it is. Missing-field rates by family |
| K1 | The score is high for the wrong reason. The model reads the paperwork: a blank MO field means vehicle theft, some codes restate the crime type, and a few generic codes are on a third of all records |
| **Feedback loop T2** | **Remove the paperwork signal.** Drop codes whose purity is above a threshold (they define the family) and codes above a frequency threshold (they say nothing). Weight the rest by TF-IDF. Recode structural blanks as their own category and take vehicle theft out of the MO analysis instead of imputing it |
| V2 | Network of MO codes that occur together, coloured by community. Heatmap of MO signatures against crime families. Rule scatter (support, confidence, lift) |
| M2 | Association rules (FP-growth) on the cleaned baskets. Optional: the classifier again on honest features |
| K2 | Which crime families are different behaviour, and which differ mainly on paper. MO signatures that span several families |

Statistics: Cramer's V between missingness and family, lift with a minimum-support rule, a comparison of rule sets before and after cleaning.

Pilot evidence. 86.1% of records have MO codes, but 99.5% of the 93,674 vehicle thefts have none. 731 distinct codes, 175 of them on 1,000 or more records. Code 1822 is on 39.7% of coded records and 0344 on 34.2%. Status is "investigation continued" for 78.7%.

Not used as a predictor anywhere: victim descent. Case status is not predicted.

## 5. Who does what

### Members

| | Lohith P | Sri Charan | R Anish Reddy |
|---|---|---|---|
| Workflow | W1 When | W2 Where | W3 What |
| Methods to defend in the viva | STL, forecasting, heaping, changepoint | DBSCAN, k-means, log-ratio, Moran's I | Classification, leakage, TF-IDF, association rules |
| Shared duty | Preprocessing, repo, verify script | Supplementary data, figure style, images folder | Report assembly, references, A1 appendix |
| Demo | Opens the story, W1 page | W2 page | W3 page, closes the story |
| Video | W1 segment | W2 segment | W3 segment |

Same split as A1 (When, Where, What), so each member builds on their own A1 figures.

### What each member does personally, for their own workflow

1. Runs the pipeline and the app page on their own laptop.
2. Makes the analytic choices by looking at the diagnostic views, and writes each one with its reason in `workflows/<w>/DECISIONS.md`. Examples: the de-heaping rule, k, the purity threshold.
3. Writes the K1 and K2 inferences in their own words, from the figures, before any report text is drafted.
4. Checks every number in their section against the pipeline output.
5. Draws their unrolled workflow diagram.
6. Records their video segment and runs their page in the live demo.
7. Answers their viva question bank aloud, and explains one other member's feedback loop in two minutes.
8. Commits from their own GitHub account on their own branch.

### AI

- **Advisor, Fable 5.2 at high effort**: this plan, a review at each gate in section 9, and a final audit against the rubric. It challenges inferences. It does not write the deliverables.
- **Implementer and writer, Opus 5.5 at medium effort**: pipeline and app code, figure code, report drafting from the members' decision logs and inference notes, slide drafts.
- AI does not choose parameters without the member's recorded reason, does not write the inferences first, and does not sit the viva.
- Each member fills in the course AI disclosure form truthfully. What the AI wrote is declared as written by AI.

## 6. Application, repo and git

**Application.** One Streamlit app, one page per workflow plus an overview page with the workflow diagram. Each page shows iteration 1, the diagnostic, the transformation as a control the presenter changes live, and iteration 2. Heavy steps are precomputed to parquet so the demo runs offline and fast. Maps use the local polygon file, no web tiles. `python run_all.py` rebuilds every table and figure from the frozen CSV, which covers the brief's optional "one script for the whole workflow".

**Layout** (created as the work starts, not before):

```
shared/            prepare.py (CSV to incident parquet), paths, figure style
workflows/w1_when/ w2_where/ w3_what/   build.py, DECISIONS.md, INFERENCES.md
app/               Home.py, pages/1_When.py, 2_Where.py, 3_What.py
report/            LaTeX, sections/w1.tex w2.tex w3.tex, refs.bib
images/            FigN.png, numbered as in the report
tests/             verify.py
run_all.py
```

**Git.** This folder is its own repository with a private GitHub remote. It is nested inside the course folder, whose repository is the public A1 one, so nothing from A3 goes there.

- `main` always runs. Work happens on `w1-when`, `w2-where`, `w3-what`, merged by pull request after the other two have looked at it.
- Each member edits only their workflow folder, their app page and their report section. Shared files change in small pull requests of their own. This keeps merges clean.
- Not committed: the 255 MB CSV, processed parquet, the virtual environment, the video.
- Tag `soft-deadline` on 26 Nov and `submitted` on the final commit.

## 7. Guards on correctness

- Counts are reports, not crime and not risk. No rates without a denominator.
- Model fitting and all comparisons use 2020 to 2023. 2024 appears only as the thing being estimated in W1.
- The forecast is a counterfactual for measuring missing coverage. It is not a policing tool and the report says so.
- De-heaped series are modelled adjustments. Raw and adjusted are always shown together, and the redistribution rule is tested with a second variant.
- Addresses are hundred-block. Nothing is claimed below reporting-district level.
- Reports arrive late (2.2% of 2023 occurrences were filed after 2023), so the last weeks of any window are undercounted.
- Every model has a baseline, a held-out test that respects time order, and a stated seed.
- An inference goes in the report only if the pipeline output and the figure both show it.

## 8. Deliverables

1. **Report**, IEEE LaTeX as in A1. Question and link to A1, data and supplementary data, team workflow diagram, W1 to W3 each written as T1, V1, M1, K1, feedback loop, V2, M2, K2, then synthesis, limits, author contributions, AI disclosure, references. Appendix A is the A1 report.
2. **Images folder**, `FigN.png` matching the report, about six figures per workflow plus four workflow diagrams.
3. **Video**, slides-led, five minutes assumed as in A1: 30 s set-up, about 80 s per member showing their feedback loop in the app, 30 s close.
4. **Code and app** in this repo, with a README that reproduces everything.
5. **Submission text file** with the links, as in A1 and A2.

## 9. Schedule and gates

| Date | Work | Gate |
|---|---|---|
| Mon 16 Nov | Plan, repo | Plan pushed |
| Tue 17 | Team reads plan, confirms split. Environment, `prepare.py`, `verify.py`. Supplementary data fetched | G0: everyone runs `prepare.py` and gets 1,004,894 and 877,327 rows |
| Wed 18, Thu 19 | Iteration 1 in each workflow: V1, M1, diagnostic view | G1 Thu night: each member's K1 note written and reviewed by the advisor |
| Fri 20, Sat 21 | Transformation and iteration 2 | G2 Sat night: before and after evidence holds, decisions logged |
| Sun 22 | App pages joined, workflow diagrams, figure candidates | G3: full demo run-through, offline |
| Mon 23, Tue 24 | Figures frozen Monday. Report drafted and edited | G4: report complete, every number traced |
| Wed 25 | Slides, video recorded. Advisor rubric audit | G5: audit issues listed |
| **Thu 26** | **Soft deadline: submit everything** | Tag `soft-deadline` |
| Fri 27, Sat 28 | Fixes only. Mock viva, two rounds | Each member passes their question bank |
| Sun 29 | Final check and resubmit by noon. Nothing changes after | Tag `submitted` |
| Week of 30 Nov | Demo rehearsal the day before the slot | |

If a workflow is behind at G2, it drops its optional M2 and keeps V2. The brief allows that. Nothing else is cut.

## 10. Assumptions and open points

Assumptions made so the work can start:

1. Member-owned workflows are wanted, as in A1. The A3 brief does not say so, but marks are per student.
2. The video is about five minutes. The brief says "similar to A1".
3. An AI disclosure form is required, as in A2.
4. Report format is IEEE, as in A1.
5. The team keeps the A1 split.

To confirm with the course staff this week: points 2 and 3, and whether the live demo runs on our laptop.

Needed from the team: GitHub usernames of Sri Charan and Anish for repo access, and a yes on the split.

## 11. Viva preparation

Each workflow keeps a question bank in its folder. Starting questions every member must be able to answer:

- Point to the feedback loop in your diagram. What inference triggered it, and which view showed it?
- Why is your transformation "significant" and not a parameter change?
- What would be wrong in the conclusions if you had stopped after iteration 1?
- Why this model and not a simpler one? What is your baseline?
- W1: why not add a day-1 dummy variable instead of changing the data? (It fixes the forecast but leaves every other view of the series wrong, and the heaping differs by crime family.)
- W2: why does clustering shares need a log-ratio transform? How did you choose k?
- W3: how do you know it is leakage and not real signal? What did accuracy do after cleaning, and why is lower better here?
- What can this data not tell you?

## 12. References to cite

Keim et al., "Visual Analytics: Definition, Process, and Challenges" (2008). Cleveland et al., STL (1990). Ester et al., DBSCAN (1996). Aitchison, compositional data (1986). Agrawal and Srikant, association rules (1994); Han et al., FP-growth (2000). Friedman, gradient boosting (2001). Moran (1950). LAPD open data page and the supplementary sources in section 2. Our A1 report.
