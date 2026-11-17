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
| V1 | Daily series with robust STL panels (trend, weekly, remainder), the 1sts marked. No yearly panel: fitted to four years it would memorise single dates |
| M1 | Seasonal-naive baseline, then a dynamic harmonic regression on log counts with ARIMA errors (day-of-week dummies, yearly Fourier terms, holiday dummy). Rolling-origin test on 2023, 13 folds of 28 days |
| Diagnostic view | Remainder and forecast error grouped by day of month. Same series by report date |
| K1 | The largest errors fall on the 1st of every month and on 1 Jan. Split by how late the report was filed, the spike is two different things. In records filed more than a week late the 1st stands far above the 2nd and 3rd: a default date. In records filed within a week, the 1st, 2nd and 3rd are raised together, almost all of it identity theft, visible from 2021 and strongest in 2022 and 2023: a real stream of reports |
| **Feedback loop T2** | **De-heap the recalled dates, keep the corroborated ones.** Records filed within 7 days keep their date. For records filed later, per crime family and month, the 1st is compared with the 2nd and 3rd (where defaults do not fall). The excess is the default-date heap. It is spread back over the month, and the extra heap on 1 Jan over the year. The 15th gets the same treatment. Raw series is kept beside the adjusted one |
| V2 | Before and after: day-of-month profile, forecast error by day, model comparison. Identity theft on days 1 to 3 by month. Actual 2024 against the counterfactual with its band, on both clocks (occurrence date and report date). Division by month heatmap of the 2024 gap. Coverage by crime family |
| M2 | Same model specification refitted on the adjusted series. Counterfactual forecast for 2024, calibrated like for like on the weeks before 7 Mar, in total and per bureau and crime family on the report clock |
| K2 | Where the error sat and what the transformation did and did not change. What a naive flattening would have deleted. How many reports the legacy file is missing in 2024, as a range. The gap is phased bureau by bureau and selective by crime type |

Statistics: a Whipple-style heaping index with a bootstrap interval, chi-square test of day-of-month uniformity with its effect size (at this sample size everything is significant, so the effect size is what is reported), Ljung-Box on residuals, interval coverage, and a least-squares changepoint segmentation with the number of breaks chosen by BIC.

Measured by the pipeline (`workflows/w1_when/outputs/results.json`; every number with its key is in the [W1 README](workflows/w1_when/README.md)). Day 1 averages 859 reports against 592 for days 2 to 28. Against the reference days (4 to 28 without the 15th) the 1st is 1.10 for same-day reports, 1.30 at 2 to 7 days, 1.85 at 8 to 30 days, 5.26 at 31 to 365 days, 8.97 beyond a year, and 55.7 on 1 Jan beyond a year. At 2 to 7 days the 1st, 2nd and 3rd are 1.30, 1.30 and 1.27, so there is no default signature and the cut goes at 7 days. Prompt identity theft is 4.72, 5.21 and 4.09 on days 1 to 3; every other family's prompt 1st is between 0.98 and 1.14.

What the transformation did. It moves 9,878 records, 1.13% of 2020 to 2023. A naive flattening of the 1st would also have removed 3,409 of the 4,326 prompt identity-theft reports dated on a 1st. De-heaping does not make the forecast more accurate on ordinary days (MAE 28.99 against 28.41 on reference days, against the raw series). It moves the error off the 1st (51% of squared error down to 20%) and leaves white residuals. What remains is a three-day bump on days 1 to 3, the real stream. The gain is knowledge about the data, not a better forecast, and the report says so.

Outside context for the identity-theft stream, cited and not claimed as proven: California public-benefit (EBT) card theft rose sharply from mid 2021 to 2022, a police report was required for cash-aid reimbursement until late January 2023 (CalMatters, 30 Jan 2023), and Los Angeles County loads cash benefits over the first three days of the month (DPSS ePolicy 44-302.1).

2024. Reliable records of 1 Jan to 28 Feb 2024 run at 1.006 of the model's expectation, and records filed by 6 Mar at 1.016, so early 2024 matches the model. Against the calibrated forecast the legacy file is missing about 104,500 records with 2024 occurrence dates (band 79,750 to 130,678, parameters held fixed). The gap is phased: first breaks on the report clock are 8 Mar for Central bureau, 2 Apr for West, 7 May for South and 14 May for Valley, and every division switches in its bureau's break week or the next. It is selective: from June to November 2024 the file holds 0.02 of expected simple assault reports and 0.83 of expected vehicle theft reports. The dataset page documents only the 7 Mar adoption date; the bureau order is our inference.

Two traps the pipeline must respect. The report-date series is short at the start of 2020, because reports of 2019 crimes are not in the file, so report-date models train from 2021. And 2024 is a leap year, so comparisons use daily rates.

### W2 Where - Sri Charan

**Question.** Are there kinds of places, beyond busy and quiet?

| Step | Content |
|---|---|
| T1 | Valid coordinates only (drop the 0,0 rows), projected to metres |
| V1 | Density map of incidents |
| M1 | DBSCAN hotspots, run on unique coordinates with their counts as weights, at several radii |
| Diagnostic view | Rows per unique coordinate, as a ranked curve. The clusters at 50, 100 and 200 m side by side. The largest stacks by name |
| K1 | A hotspot is whatever the radius says: single addresses at 50 m, half the city at 200 m. Either way it ranks places by volume, as A1 already did. One coordinate stands for a whole hundred-block, mall or station, so distance measures address granularity |
| **Feedback loop T2** | **Change the unit and remove volume.** Aggregate to reporting districts. Count by crime family, keep districts above a minimum count, turn counts into shares, apply the centred log-ratio transform so shares can be clustered properly |
| V2 | Maps of the first two principal components. Map of district types. PCA biplot. Heatmap of the type profiles. Silhouette and stability chart for the choice of k |
| M2 | PCA, then k-means with Ward as a cross-check. k chosen by silhouette and bootstrap stability, not by eye |
| K2 | Crime mix varies along a few axes and is spatially coherent. The types do not follow volume and do not follow the 21 division borders used in A1 |

Statistics: a join-count permutation test on the types and Moran's I on the principal components. Coordinates are not given to the clustering, so if neighbours still share a type, that is a finding about space and not something we built in. NMI of type against volume and against division.

Built 17 Nov (AI-drafted, owner to verify). Iteration 1 reproduces the pilot: 875,087 located records on 76,404 coordinates; at 50 m 72% of DBSCAN clusters are 1-3 coordinates, at 200 m one cluster holds 51.1% of records; hotspots per division track division totals (Spearman 0.79 at 50 m, 0.65 to 1.00 over the grid). Iteration 2: 938 districts (96.3% of records); PC1 (40.5%) is a violence-property axis. k = 3, the largest k with bootstrap stability of at least 0.8 (silhouette 0.24), so the result is a gradient cut into three groups. NMI with volume 0.04 for the mix against 0.62 for counts; NMI with division 0.16; 67.7% of the six nearest districts share a type against 37.4% by chance; Moran's I 0.73 (PC1) and 0.34 (PC2). The pilot's k = 4 figures (57.0% against 27.5%) reproduce at k = 4 (56.6% against 27.5%).

Full handoff: [workflows/w2_where/README.md](workflows/w2_where/README.md).

### W3 What - R Anish Reddy

**Question.** Does the modus operandi text carry information beyond the crime code?

| Step | Content |
|---|---|
| T1 | One row per incident with context fields and the MO codes split into a basket. Crime family from A1's `crime_family_map.csv` |
| V1 | Confusion matrix heatmap. Permutation importance chart |
| M1 | Classifier for crime family (multinomial logistic baseline, then gradient boosted trees), stratified split by time |
| Diagnostic view | For each MO code, the share of its records in a single family (purity), against how common it is. Missing-field rates by family |
| K1 | The score is high for the wrong reason. The model reads the paperwork: blank fields mean vehicle theft, the weapon field is filled for every assault, some codes restate the crime type, and a few generic codes are on a third of all records |
| **Feedback loop T2** | **Remove the paperwork signal.** Drop codes whose purity is above a threshold (they name the family) and codes above a frequency threshold (they say nothing). Keep the baskets binary (TF-IDF was planned and dropped: at most ten codes per record, and trees split on presence). Treat blank MO as structural and take vehicle theft out of the MO analysis instead of imputing it |
| V2 | Lift heatmap of cleaned codes against crime families. Rule scatter (support, confidence, lift). Confusion matrices before and after |
| M2 | Association rules (FP-growth) on the cleaned baskets. The classifier again on the cleaned codes, as a measuring instrument |
| K2 | Which crime families are different behaviour, and which differ mainly on paper. MO patterns that span several families |

Statistics: Cramer's V between missingness and family, lift with a minimum-support rule, a comparison of rule sets before and after cleaning.

Pilot evidence (train 2020 to 2022, test 2023). Accuracy is 0.138 for the majority class, 0.302 from three blank-field flags alone, 0.599 from context, 0.871 from context and MO codes. 95.4% of vehicle thefts have no MO codes. The weapon field is filled for 99.9% of simple assaults and 0.3% of vehicle thefts. 46 of the 215 common codes have 90% or more of their records in one family. After cleaning, 167 codes remain and accuracy on coded records falls from 0.851 to 0.677; what the model then confuses (other theft with identity theft, aggravated with simple assault) is the finding.

Built 17 Nov (AI-drafted, owner to verify). M1 (context and MO codes) scores accuracy 0.85 and macro F1 0.85 on 2023; the logistic baseline 0.86. Three blank flags reach 0.30 against 0.14. Cramer's V: MO blank 0.85, weapon filled 0.89. 46 definitional codes, 2 generic, 167 kept. On the same coded records, macro F1 is 0.86 with all codes and 0.67 with cleaned codes; 19.2% of records keep no code and are all read as identity theft (69% of identity-theft records), so identity theft's recall after cleaning is an artefact. Vandalism, simple assault and burglary keep their recall; other theft, sex offences and aggravated assault lose most. Confident rules to a family fall from 61 to 3. The W1 identity-theft stream has its own MO signature (0922 ATM theft with PIN on 43% of days 1-3 reports against 15%).

Not used as a predictor anywhere: victim descent. Case status is not predicted.

Full handoff: [workflows/w3_what/README.md](workflows/w3_what/README.md).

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

The split is not equal on purpose. Lohith's part goes first and carries everything the other two plug into: the prepared data, the plot style, the workflow-diagram function, the app shell, the verify script and the report skeleton. W1 is finished first as the reference implementation, so W2 and W3 start from a working example and a handoff file with their pilot numbers, not from a blank folder. Sri Charan and Anish then spend their time on analysis and understanding, not on setup.

### What each member does personally, for their own workflow

The AI may implement and draft. A section is done only when its owner has done all of the following.

1. Runs the pipeline and the app page on their own laptop.
2. Reads every decision in their workflow `README.md` against the diagnostic views, changes the ones they disagree with, and can give the reason for each without notes. Examples: the 7-day rule, k, the purity threshold.
3. Rewrites the K1 and K2 inferences in their own words and checks them against the figures.
4. Checks every number in their report section against `outputs/results.json`.
5. Supplies the wording for their unrolled workflow diagram.
6. Records their video segment and runs their page in the live demo.
7. Answers their viva question bank aloud, and explains one other member's feedback loop in two minutes.
8. Commits from their own GitHub account on their own branch.

### AI

- **Advisor, Fable 5.2 at high effort**: this plan, the method for each workflow, pilots on the real data, code and result review, and a final audit against the rubric. It challenges inferences.
- **Implementer and writer, Opus 5.5 at medium effort**: pipeline and app code, figure code, report and slide drafts.
- The AI does not sit the viva. Anything it wrote that the owner cannot explain is a liability, so point 2 above is not optional.
- Each member fills in the course AI disclosure form truthfully at the end. What the AI wrote is declared as written by AI.

## 6. Application, repo and git

**Application.** One Streamlit app, one page per workflow plus an overview page with the workflow diagram. Each page shows iteration 1, the diagnostic, the transformation as a control the presenter changes live, and iteration 2. Heavy steps are precomputed to parquet so the demo runs offline and fast. Maps use the local polygon file, no web tiles. `python run_all.py` rebuilds every table and figure from the frozen CSV, which covers the brief's optional "one script for the whole workflow".

**Layout.**

```
shared/            paths.py, prepare.py (CSV to incident parquet), style.py, workflow_diagram.py
data/reference/    small lookup tables (crime family, bureau, premise family, polygons, MO codes)
workflows/<w>/     README.md (method, decisions, inferences, viva questions)
                   build.py and the modules it runs, figures.py
                   outputs/ (small result tables and results.json), figures/ (PNG exports)
app/               Home.py, pages/1_When.py, 2_Where.py, 3_What.py
report/            main.tex, sections/, refs.bib, collect_images.py
images/            FigN.png in report order, written by report/collect_images.py at assembly
tests/             unit tests, app smoke test, verify.py (checks against the real data)
run_all.py
```

Each workflow has one `README.md` instead of separate decision and inference files. Figures keep descriptive names inside their workflow; the report order alone decides the `FigN` numbers, in one place, at assembly.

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
| Mon 16 Nov | Plan, repo. Shared platform and all of W1 built as the reference. Pilots and handoffs for W2 and W3 | W1 passes its tests and verify |
| Tue 17 | Team reads plan and W1. Everyone sets up the environment. Lohith reviews W1 line by line | G0: everyone runs `run_all.py` and gets 1,004,894 and 877,327 rows |
| Wed 18, Thu 19 | W2 and W3 iteration 1: V1, M1, diagnostic view. Supplementary data fetched | G1 Thu night: K1 for W2 and W3 reviewed by the advisor |
| Fri 20, Sat 21 | W2 and W3 transformation and iteration 2 | G2 Sat night: before and after evidence holds, decisions recorded |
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
