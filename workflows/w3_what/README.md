# W3 What - method, decisions, inferences, viva

Owner: R Anish Reddy (BT2024228). Built to the same standard as [W1](../w1_when/README.md) and [W2](../w2_where/README.md).

## 1. Status and how to run

- Pipeline: `.venv/Scripts/python.exe run_all.py` (prepare, W1, W2, then `python -m workflows.w3_what.build`, about 14 minutes for W3; most of it is the 18 tree models). Writes `outputs/` and the 10 PNGs in `figures/`. W3 reads W1's `results.json` for the identity-theft window, so W1 must be built first.
- Tests: `.venv/Scripts/python.exe -m unittest discover -s tests -v` (8 W3 unit tests on made-up data in `tests/test_w3.py`, plus the app smoke test, which moves every W3 control once) and `.venv/Scripts/python.exe tests/verify.py` (W3 checks recomputed with plain pandas from the parquet and the MO lookup).
- App page: `.venv/Scripts/streamlit.exe run app/Home.py`, then "What". No model is fitted live: the thresholds pick a precomputed classifier from the grid; code lists, the lift heatmap and the rule table are recomputed from small committed tables.
- Code, figures and this file were drafted by AI (Opus 5.5) at Lohith's request, from the pilot handoff that stood in this file on 16 Nov. Checked by R Anish Reddy on 26 Nov 2026: every decision and number in sections 3 to 8, and the use of A1's Fig. 26 (victim sex not recorded for 95.6% of vehicle thefts) as the first visualization, which was made before any A3 model.

Every number below is read from `outputs/results.json` (written as `r[...]`) or an output CSV. Numbers are rounded here.

## 2. The question, and the link to A1

**Does the modus operandi (MO) field say anything that the crime code does not already say?**

A1 (Fig 19 to 28) described what was reported and who was recorded. Each record carries up to ten four-digit MO codes chosen by the officer from a fixed LAPD list (`data/reference/mo_codes.csv`, 824 codes). W3 trains a classifier for the crime family, finds that it scores well by reading how the form was filled in, removes that signal, and then asks what the remaining codes still separate.

## 3. The workflow as built

The steps and their names follow the report's W3 section and the unrolled diagram (Fig. 17, `w3_10_workflow.png`). Figure numbers are the report's; every A3 figure is also on the What page of the app.

| Iteration | Step (as in the report) | What it is | Figure (report number, `figures/` file) |
|---|---|---|---|
| 1 | Data | 877,327 records of 2020-2023; MO codes split into binary baskets; blank flags; train 2020-2022, test 2023 | - |
| 1 | Visualization: unrecorded victim fields (A1) | A1's view, made before any A3 model: victim sex is not recorded for 95.6% of vehicle thefts, so whether a field is filled depends on the family | A1 report Fig. 26 (in the report's A1 appendix; same rate in `r["blanks"]`) |
| 1 | Model: a classifier for the crime family | Gradient-boosted trees (M1) on context and the 215 codes on 500+ records; logistic baseline. Macro F1 0.85 | App only: `w3_02_confusion_m1.png` |
| 1 | Visualization of the model: what the classifier reads | Ladder of input sets; blank and weapon rates by family with Cramér's V; each code's purity against its frequency, with its LAPD description | Figs. 18-20, `w3_01_ladder.png`, `w3_03_blanks.png`, `w3_04_purity.png`; app only: `w3_05_importance.png` |
| 1 | Knowledge K1 | The score comes from the form: blank fields, the weapon field and 46 high-purity codes, most of whose descriptions name the crime | - |
| Loop | Feedback loop: remove the paperwork signal | Remove codes with purity 0.9 or more (definitional, 46) and codes on more than 20% of coded records (generic, 2); take vehicle theft out; coded records only, no context fields | Fig. 20 shows both thresholds |
| 2 | Changed data | 167 cleaned codes on the coded records of nine families | `outputs/code_family_counts.csv` |
| 2 | Model: the classifier as an instrument, and association rules | The classifier on the cleaned codes (M2), read through its errors; FP-growth rules before and after cleaning | - |
| 2 | Visualization: confusion before and after, and lift | Confusion before and after on the same records; lift of the 40 most common cleaned codes; rule scatter | Figs. 21-23, `w3_06_confusion_before_after.png`, `w3_07_lift.png`, `w3_08_rules.png` |
| 2 | Knowledge K2 | Property families and simple assault keep their own recorded acts; the remaining codes separate assault grading, sex offences and identity theft much less well | - |
| - | A link to W1 | MO codes on prompt identity-theft reports dated days 1-3 against days 4-28, in W1's peak segment | Fig. 24, `w3_09_idtheft_signature.png` |

## 4. Method, step by step

1. **Records** (`features.py:load`). 2020-2023 occurrence dates (`in_core`). Flags: `mo_blank` (no MO code), `age_blank` (victim age 0 or less, LAPD's "not recorded"), `sex_blank` (victim sex not M or F), `weapon_present` (weapon code filled).
2. **Baskets** (`features.py:baskets`). scikit-learn `CountVectorizer(binary=True)` with the token pattern `\b\d{4}\b`: one column per code, 1 if the record has it. 731 distinct codes; 86.1% of records have at least one.
3. **Code statistics** (`features.py:code_stats`). Over coded records: records with the code, frequency (share of coded records), purity (share of the code's records in its most common family) and that family. Codes on 500 or more records are studied: 215.
4. **Time split** (`features.py:split`, `sample`). Train on a fixed sample of 150,000 records of 2020-2022, test on 50,000 of 2023 (seeded). A random split would hide drift in coding practice.
5. **Context** (`features.py:context_frame`). Hour, weekday, month, area (categorical), premise family (categorical), victim age, victim sex (categorical), weapon present, log of 1 plus the reporting delay. Never inputs: victim descent, `part`, `status`, the crime code and its description.
6. **M1** (`classify.py:fit_trees`). `HistGradientBoostingClassifier`, 200 iterations, learning rate 0.1, native categorical splits, no early stopping, seeded. Baseline: one-hot plus scaling plus multinomial logistic regression (`fit_logistic`).
7. **Ladder** (`build.py:ladder_section`). The same tree model on growing input sets: majority class, the three blank flags, context without victim and weapon fields, context, MO codes only, context and MO codes.
8. **Importance** (`classify.py:group_importance`). On 20,000 test records, shuffle all columns of one group together (all 215 code columns at once) five times; the drop in macro F1 is the group's importance.
9. **Association with blanks** (`features.py:cramers_v`). Cramér's V between each flag and the ten families.
10. **Cleaning** (`features.py:removed_codes`). Definitional: purity 0.9 or more. Generic: frequency above 0.2. Kept: the rest of the 215.
11. **M2 records** (`build.py:m2_section`). Coded records without vehicle theft, nine families. Three models on the same train and test samples: context and all 215 codes; all codes only; cleaned codes only.
12. **Threshold grid** (`build.py:grid_section`). The cleaned-codes model at purity 0.8, 0.85, 0.9, 0.95 by frequency 0.1, 0.2, 0.3, on smaller samples (50,000 and 20,000). Used by the app's sliders.
13. **Rules** (`rules.py:mine`). 200,000 M2 baskets; items are the codes plus one `family=` item. mlxtend FP-growth, minimum support 0.005, itemsets up to 3 items, rules kept with lift 1.5 or more. Before (215 codes) and after (167 codes).
14. **Lift** (`figures.py:fig_lift`). For each kept code and family: the family's share among the code's records divided by the family's share of all M2 records. The 40 most common kept codes, rows ordered by average-linkage clustering of their log2 lift profiles.
15. **Cross-family codes** (`build.py:cross_family`). Among kept codes with at least 1% of all kept-code uses, the normalised entropy of the code's spread over families.
16. **Link to W1** (`build.py:idtheft_section`). W1's changepoint segment with the highest share of identity-theft reports dated days 1-3 (Feb 2022 to Mar 2023), found by W1 on reports filed within 7 days. W3 takes the most prompt ones, filed within a day of occurrence, dated days 1-3 against days 4-28; share of coded records with each code in each group. Rates per day divide by the calendar days in the window (3 or 25 per month, 14 months).

## 5. Decisions

| Decision | Value | Reason | Evidence | How it was tested |
|---|---|---|---|---|
| Label | The 10 A1 crime families | Same grouping as A1, W1, W2 | - | - |
| Model | Gradient-boosted trees, logistic baseline | Trees take categoricals and interactions; the baseline shows whether they are needed | Logistic macro F1 0.86 against 0.85 for trees | Both in `r["m1"]` |
| Split | Train 2020-2022, test 2023 | Coding practice drifts; W1 found a 2022-2023 identity-theft stream | - | - |
| Sample sizes | 150,000 / 50,000 | Each MO model takes 60-90 s on a laptop; scores were stable in the pilot | Pilot within 0.02 of these | Seeds fixed |
| Metric | Macro F1 and recall per family | Sex offences are 2% of records; accuracy hides small families | - | - |
| Weapon field in M1 | Kept | Finding that it is a label is part of K1 | Second most important group | Ladder |
| Codes studied | On 500 or more coded records | Purity of a rare code is noise | 215 of 731 codes | - |
| Purity threshold | 0.9 | A code with 90% of its records in one family tracks that family; the LAPD descriptions show that most such codes name it, and that a few are specific acts | Top 20 descriptions (section 6) | Grid 0.8-0.95 in the app |
| Frequency threshold | 0.2 | Two codes are on a third or more of coded records and say nothing about the family | 1822 on 39.7%, 0344 on 34.2%; next largest 0913 on 18.7% | Grid 0.1-0.3 |
| Vehicle theft in M2 | Removed | Its MO field is structurally blank (95.4%); imputing it would invent behaviour | `r["blanks"]` | - |
| Weighting | Binary codes, no TF-IDF | The plan suggested TF-IDF. Binary presence is what the code list records, and the rules need sets; TF-IDF was not run | - | - |
| Rule thresholds | Support 0.005, lift 1.5, up to 3 items | 0.005 of 200,000 baskets is 1,000 records; lift 1.5 drops near-independent pairs | 2,014 rules before | Support and lift sliders in the app |
| Lift heatmap | 40 most common kept codes, log2 lift clipped at 1/16, average linkage | Readable; clipping keeps absent pairs from dominating the colour | - | - |
| Sensitive codes | Kept, described as recorded | Codes such as domestic violence, homeless suspect or gangs are what the officer wrote | - | - |
| MO lookup | `MO_CODES_Numerical_20191119.pdf`, converted once | The only list on the dataset page | 824 codes; 0850-0859 missing, 0.06% of code uses | verify.py spot rows |

## 6. Results, with where to find them

**Iteration 1** (`r["ladder"]`, `r["m1"]`, `importance.csv`).

| Inputs (same trees, 2023 test) | Accuracy | Macro F1 |
|---|---|---|
| Majority class | 0.14 | 0.02 |
| Three blank flags only | 0.30 | 0.16 |
| Context without victim and weapon | 0.38 | 0.33 |
| Context | 0.55 | 0.51 |
| MO codes only | 0.84 | 0.83 |
| Context and MO codes (M1) | 0.85 | 0.85 |

- The logistic baseline on the M1 inputs scores 0.86 accuracy and 0.86 macro F1: a linear model does as well as the trees.
- Importance (drop in macro F1): MO codes 0.60, weapon field 0.16, victim sex 0.15, premise 0.05, victim age 0.02, area 0.02, delay 0.01, time 0.004.
- Largest confusions of M1: theft from vehicle read as vehicle theft (17%), aggravated assault read as simple assault (14%), burglary read as other theft (11%).

**Blanks** (`r["blanks"]`, `blank_rates.csv`). 95.4% of vehicle thefts have no MO code, 95.8% no victim age, 95.6% no victim sex; 77.7% of records with no MO code are vehicle thefts. The weapon field is filled for 99.9% of aggravated assault, robbery and homicide records, 99.9% of simple assaults and 0.3% of vehicle thefts. Cramér's V with the family: MO blank 0.85, age blank 0.62, sex blank 0.65, weapon filled 0.89.

**Cleaning** (`r["cleaning"]`). 46 definitional codes, 2 generic, 167 kept. The 20 largest definitional codes, with the LAPD description and purity:

| Code | Description | Records | Purity | Family |
|---|---|---|---|---|
| 0334 | Brandishes weapon | 37,683 | 0.95 | Assault, robbery, homicide |
| 0385 | Suspect removed parts from vehicle | 22,147 | 0.98 | Theft from vehicle |
| 0100 | Suspect Impersonate | 21,276 | 0.98 | Identity theft |
| 2038 | Restraining order in place between suspect and victim | 20,216 | 0.93 | Other |
| 0930 | Unauthorized use of victim's credit/debit card or number | 17,084 | 0.95 | Identity theft |
| 0394 | Susp takes UPS, Fedex, USPS packages | 14,008 | 0.96 | Other theft |
| 0302 | Aimed gun | 13,887 | 0.98 | Assault, robbery, homicide |
| 1100 | Shots Fired | 12,330 | 0.94 | Assault, robbery, homicide |
| 0922 | ATM Theft with PIN number | 11,389 | 1.00 | Identity theft |
| 0929 | Unauthorized use of victim's bank account information | 7,907 | 0.99 | Identity theft |
| 0411 | Cut/stabbed | 7,509 | 0.95 | Assault, robbery, homicide |
| 1906 | Harrassing E-Mail/Text Message/Other Electronic Communications | 6,435 | 0.94 | Other |
| 0928 | Forged or Fraudulent credit applications | 6,153 | 1.00 | Identity theft |
| 0701 | THEFT: Trick or Device | 6,046 | 0.94 | Identity theft |
| 0355 | Demanded property other than money | 6,045 | 0.95 | Assault, robbery, homicide |
| 0522 | Touched | 5,646 | 0.91 | Sex offences |
| 0430 | Vict shot | 5,339 | 1.00 | Assault, robbery, homicide |
| 0945 | Estes Robbery | 5,067 | 0.97 | Assault, robbery, homicide |
| 0500 | Sex related acts | 4,874 | 0.92 | Sex offences |
| 0450 | Suspect shot at victim (no hits) | 4,779 | 0.98 | Assault, robbery, homicide |

Generic: 1822 "Stranger" (39.7% of coded records, purity 0.23) and 0344 "Removes vict property" (34.2%, 0.35).

**Iteration 2** (`r["m2"]`, same 150,000 / 50,000 coded records of nine families).

| Model | Accuracy | Macro F1 |
|---|---|---|
| Context and all 215 codes | 0.89 | 0.89 |
| All 215 codes only | 0.86 | 0.86 |
| Cleaned 167 codes only (M2) | 0.68 | 0.67 |

Recall per family: all codes / cleaned codes / cleaned codes on records that keep a code (`recall_coded`): vandalism 0.94 / 0.91 / 0.92, simple assault 0.91 / 0.88 / 0.88, other theft 0.94 / 0.48 / 0.79, other 0.88 / 0.67 / 0.76, theft from vehicle 0.75 / 0.57 / 0.76, burglary 0.69 / 0.66 / 0.72, identity theft 0.90 / 0.88 / 0.63, assault, robbery, homicide 0.80 / 0.60 / 0.62, sex offences 0.83 / 0.45 / 0.50.

Records with no code left (`r["m2"]["empty_after_cleaning"]`): 19.2% of the test records keep none of the 167 codes. They all look the same to the cleaned model, and it puts every one of them in identity theft. By family: identity theft 69%, other theft 40%, theft from vehicle 25%, other 12%, sex offences 11%, burglary 9%, aggravated assault 4%, vandalism and simple assault under 1%. So identity theft's recall of 0.88 after cleaning is the empty bucket, not behaviour, and most of the other theft (43%) and theft from vehicle (27%) read as identity theft are records with nothing left.

Threshold grid (`threshold_grid.csv`, smaller samples): macro F1 of the cleaned model is 0.62, 0.63, 0.66 and 0.73 at purity 0.8, 0.85, 0.9 and 0.95 (frequency 0.2). At frequency 0.1 four more codes go (0913 victim knew suspect, 0329 vandalized, 0416 hit with weapon, 1300 vehicle involved), and macro F1 falls by 0.12 to 0.14 at every purity: those are behaviour codes, so removing them removes real signal. Frequency 0.2 and 0.3 remove the same two codes.

**Rules** (`r["rules"]`, `rules_before.csv`, `rules_after.csv`). Before cleaning: 2,014 rules, 278 ending in a family, 61 of those with confidence 0.9 or more. After: 1,076 rules, 154 ending in a family, 3 with confidence 0.9 or more (1300 Vehicle involved + 1606 Open/unlocked and 1307 Breaks window + 1609 Smashed, to theft from vehicle; 0356 Suspect spits on victim, to simple assault). Rules ending in identity theft fall from 14 to 1, in sex offences from 3 to 1.

Strongest remaining rule per family (confidence, lift): burglary 1607 Pried (0.78, 10.2); theft from vehicle 1300 + 1606 (0.94, 6.9); vandalism 0329 Vandalized + 2004 (0.75, 7.3); other theft 2032 Victim left property unattended (0.87, 5.7); simple assault 0356 (0.90, 5.5); assault, robbery, homicide 1407 Bullets/Casings (0.85, 5.4); other 0421 Threaten to kill (0.54, 5.6); identity theft 0377 Takes vict's identification (0.52, 5.6); sex offences 0913 Victim knew suspect (0.05, 2.3).

**Cross-family codes** (`r["cross_family"]`). Most evenly spread kept codes with at least 1% of all kept-code uses: 1202 victim aged 60 and over or disabled (lift above 1 in three families: burglary 1.59, identity theft 1.27, simple assault 1.14; lift uses each family's share of the M2 records, as in Fig. 22), 1501 other MO, 1402 evidence booked, 2004 suspect homeless or transient, 1309 suspect uses vehicle, 0913 victim knew suspect.

**Link to W1** (`r["idtheft"]`, `idtheft_signature.csv`). Feb 2022 to Mar 2023, identity-theft reports filed within a day: 5,918 dated days 1-3 (141 a day) and 4,962 dated days 4-28 (14 a day). Code 0922 ATM theft with PIN is on 43% of the days 1-3 records against 15%; 0100 Suspect impersonate on 51% against 29%. Codes of other fraud are rarer on days 1-3: 0701 trick or device 1% against 11%, 0800 bunco 1% against 6%, 0928 fraudulent credit applications 0.5% against 4%.

## 7. Inferences

**K1. The classifier gets 0.85 by reading how the form was filled in, not what happened.** Three yes/no flags about blank fields, which carry no content at all, more than double the majority-class accuracy (0.30 against 0.14), because vehicle thefts are filed with no MO code and no victim (Cramér's V 0.85). Adding the victim and weapon fields to time and place raises macro F1 from 0.33 to 0.51, and the weapon field is the second most important input after the codes: it is filled for every assault, since hands and fists have a weapon code, and almost never for a theft. Of the 215 common codes, 46 put 90% or more of their records in one family, and most of their LAPD descriptions name the crime: "ATM theft with PIN number" is identity theft, "Vict shot" is aggravated assault. A linear model does as well as the trees (0.86), which is what one would expect if the score comes from looking codes up against labels. The model is right, but what it has learnt is the paperwork.

**K2. Once the codes that name the crime are removed, the MO field still records distinct behaviour for most property families, but not for the assault grading, sex offences or fraud.** On the same records, macro F1 drops from 0.86 (all codes) to 0.67 (cleaned codes). Recall has to be read on records that still have a code, because the 19.2% with none are all sent to identity theft. There, vandalism (0.92) and simple assault (0.88) are recognised almost as well as with all codes, and other theft (0.79), other (0.76), theft from vehicle (0.76) and burglary (0.72) well: their codes describe what was done (0329 vandalized, 0444 pushed, 2032 property left unattended, 1607 pried, 1307 breaks window), and in the lift heatmap they form separate blocks. Aggravated assault (0.62) and sex offences (0.50) are not. Identity theft (0.63 on coded records) is a special case: 69% of its records have no code left, because its codes were almost all definitional, so for identity theft the MO field restates the crime code. Aggravated and simple assault share the same behaviour codes (pushed, swung fist, hit with weapon); 19% of aggravated assaults are read as simple assault, because the difference is the severity grading, which is in the crime code and not in the MO field. A few recorded circumstances, such as a victim aged 60 or over or a suspect the victim knew, run across several families. The rules agree: confident rules that name a family fall from 61 to 3.

**Link to W1.** The start-of-month identity-theft stream that W1 found in the dates has its own MO signature: ATM theft with a PIN and impersonation, and much less of the other fraud codes. Found in a different column, it supports W1's reading that this is a distinct stream of reports, dominated by ATM-with-PIN and impersonation codes, and not a general rise in fraud. Whether the reports are filed in batches is not tested here.

## 8. Limits and what is not claimed

- **Codes are what the officer chose from a list.** Missing codes are not absent behaviour, and two officers may code the same event differently. The analysis is of the recording, not of the crimes.
- **Purity is circular on its own.** The pipeline removes codes by purity only. The LAPD descriptions are the check: most removed codes name the crime, and a few are specific acts, so the screen also removes some behaviour. The threshold decides the borderline cases; the grid in the app shows how much it matters.
- **Rules are co-occurrence**, never a cause, and say nothing about groups of people. Sensitive codes (domestic violence, homelessness, gangs) are reported only as what was recorded.
- **Samples.** Models use fixed samples, not every record; the grid uses smaller ones, so its macro F1 at 0.9 / 0.2 (0.66) differs slightly from M2 (0.67).
- **Code statistics use all four years.** Purity, frequency and the 500-record cut are computed on 2020-2023, so the 2023 test labels help decide which codes are removed. Recomputed on 2020-2022 alone, the same 46 of the 215 codes have purity 0.9 or more, so the test labels do not change which codes are removed at this threshold. What changes is the 500-record cut: three years hold fewer records, so 195 codes are studied, and 0347, 0512, 0516, 1281 and 1915 (411 to 452 records in 2020-2022) drop out of the study set rather than below the purity line. `tests/verify.py` checks both counts. We keep the 2020-2023 statistics: the test year does not change which codes are removed at the default threshold, and the training-year version would only take five borderline codes out of the study set.
- **Lookup revision.** The 2019 list lacks 0850-0859 (0.06% of code uses); they appear as numbers.
- **No victim descent anywhere.** Victim sex and age are used only as recorded fields whose blankness is part of K1.
- Fit on 2020-2023 only; 2024 is incomplete (W1).

## 9. Viva question bank

1. **Your first model scores 0.85. Why is that not good news?** Three blank flags alone reach 0.30, the weapon field is filled by family, and 46 codes sit almost only in one family, most of them naming it. The model reads the form; it is not evidence that MO describes behaviour.
2. **How do you know a code is definitional and not simply a good predictor?** Its LAPD description names the crime ("ATM theft with PIN", "Vict shot"). The pipeline removes by purity alone; the lookup shows that most removed codes name the crime. Some are specific acts rather than names ("Susp takes packages", "Shots fired"); removing them also removes some real behaviour, which is why the threshold is a slider and the grid is reported.
3. **Why remove features that work?** Because the question is what the MO field adds beyond the crime code. A code that restates the crime code cannot answer that.
4. **What does the model confuse after cleaning, and what does that tell you?** Aggravated with simple assault (19%) and sex offences with other and simple assault: those families differ on paper (the crime code), not in the recorded behaviour. Other theft and theft from vehicle read as identity theft are mostly records with no code left (19.2% of records); on records that keep a code they score 0.79 and 0.76.
5. **Why split by time?** Coding practice drifts and W1 found a 2022-2023 identity-theft stream; a random split would let the model learn the test period.
6. **What is lift, and why is confidence alone misleading?** Lift is confidence divided by the base rate of the consequent. A rule to a large family has high confidence even when the code says nothing.
7. **Why not fill in the missing MO codes for vehicle theft?** 95% are blank by practice. Imputing would invent behaviour; vehicle theft leaves the MO analysis instead.
8. **Why is victim descent not in the model?** A project rule and good practice: descent is never a predictor. Sex and age appear only because their blankness is a recording artefact.
9. **The logistic baseline beats the trees. Does that matter?** No, it supports K1: a linear lookup of codes is enough, so the signal is which codes are present, not how they combine.
10. **Why 0.9 and 0.2?** 0.9 catches codes that sit almost only in one family, most of which name it; 0.2 catches the two codes on a third of records. The grid shows the direction holds from 0.8 to 0.95.
11. **Why no TF-IDF?** Binary presence is what the code list records and FP-growth needs sets. TF-IDF was not run, so we do not claim it would give the same scores.
12. **What does the identity-theft signature add to W1?** A different column of the same reports agrees with the date pattern: the days 1-3 reports carry ATM-with-PIN and impersonation codes far more often, so they are a distinct stream. Note that W3 uses reports filed within a day, inside W1's window found on reports filed within 7 days.
13. **Is "Suspect is homeless/transient" a finding about homeless people?** No. It is a box the officer ticked; the lift says only which reports it is recorded on.
14. **Why is the cleaned model a measuring instrument?** Its errors show which families have the same recorded behaviour. Lower accuracy is the intended result.
15. **Identity theft keeps a recall of 0.88 after cleaning. Is its behaviour distinct?** No. 69% of its records have no code left, and every empty record is predicted as identity theft. The recall is the empty bucket.
16. **Did the 2023 test labels influence the cleaning?** In principle, yes: purity is computed on 2020-2023. In practice no: on 2020-2022 alone the same 46 of the 215 codes reach purity 0.9. Only the 500-record cut differs, because three years have fewer records (195 codes studied, 41 of the 46 among them).

## 10. Sources

- MO codes: LAPD, `MO_CODES_Numerical_20191119.pdf`, attachment on the dataset page (`data.lacity.org`, dataset 2nrs-mtv8), converted by `data/reference/build_mo_codes.py`.
- Gradient boosting: Friedman (2001). Association rules: Agrawal and Srikant (1994); FP-growth: Han, Pei and Yin (2000). Cramér's V: Cramér (1946). Full entries in `report/refs.bib`.
