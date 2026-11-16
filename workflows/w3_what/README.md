# W3 What - plan and handoff

Owner: R Anish Reddy (BT2024228). Read [the team plan](../../A3_PLAN.md) first, then [W1](../w1_when/README.md) as the worked example. W1 is finished and shows the standard: same folder layout, same style, same kind of evidence.

## The question

Does the modus operandi (MO) field say anything that the crime code does not already say?

A1 (Fig 19 to 28) described what was reported and who was recorded. W3 trains a classifier for the crime family, finds that it scores well by reading how the form was filled in, removes that signal, and then mines what is left.

## What is already there for you

- `data/processed/incidents.parquet` after `python -m shared.prepare`. Columns you need: `crime_family`, `crm_cd`, `crm_desc`, `mocodes` (space-separated codes, missing when blank), `hour`, `date_occ`, `delay_days`, `area`, `premis_cd`, `premise_family`, `vict_age`, `vict_sex`, `weapon_cd`, `in_core`.
- `shared/style.py`, `shared/workflow_diagram.py`, the app shell. Your page is `app/pages/3_What.py`.
- scikit-learn and mlxtend (FP-growth) are in the locked environment.

## Measured on 16 Nov (pilot, 2020 to 2023; train on a 150,000 sample of 2020 to 2022, test on a 50,000 sample of 2023)

| Features given to a gradient-boosted classifier | Accuracy | Macro F1 |
|---|---|---|
| Majority class | 0.138 | |
| Only three flags: MO blank, age blank, sex blank | 0.302 | 0.162 |
| Context without victim and weapon fields | 0.431 | 0.377 |
| Context (time, area, premise, victim age and sex, weapon present, delay) | 0.599 | 0.547 |
| MO codes only | 0.838 | 0.836 |
| Context and MO codes | 0.871 | 0.873 |
| MO codes after cleaning, coded records only | 0.677 | 0.605 |

Why the score is high:

- **Blank fields identify the family.** 95.4% of vehicle thefts have no MO codes, 95.8% no victim age, 95.6% no victim sex. Among records with no MO codes, 77.7% are vehicle theft.
- **The weapon field is a label.** It is filled for 99.9% of simple assaults and 100% of aggravated ones (hands and fists count as a weapon code), and for 0.3% of vehicle thefts.
- **Some MO codes restate the crime.** Of the 215 codes on 500 or more records, 46 have 90% or more of their records in a single family. Codes 0922 and 0928 are 100% identity theft and fraud, 0100 is 98%, 0385 is 98% theft from vehicle.
- **A few codes are on everything.** Code 1822 is on 39.7% of coded records and 0344 on 34.2%.

After removing codes with purity of 0.9 or more and codes on more than 20% of records, 167 codes remain. The largest confusions are then other theft read as identity theft and fraud (42% of other theft), aggravated read as simple assault (19%), and sex offences read as "other" or simple assault. The codes spread most evenly across families are 1202, 1822, 1251, 0202, 1501, 1402 and 2004.

## The workflow

| Step | What to build |
|---|---|
| T1 | One row per incident, MO codes split into a basket, time-ordered split (train 2020 to 2022, test 2023) |
| M1 | Multinomial logistic baseline, then gradient-boosted trees, on context and MO codes |
| V1 | Confusion matrix heatmap. Permutation importance |
| Diagnostic | The ladder of feature sets in the table above. Blank-field rates by family. Each code's purity against its frequency, as a scatter |
| K1 | The classifier reads the form. Blanks, the weapon field and definitional codes carry the score |
| **Feedback loop T2** | Drop codes above a purity threshold and above a frequency threshold. Weight the rest by TF-IDF. Treat blank MO as structural: take vehicle theft out of the MO analysis, do not impute it |
| M2 | FP-growth association rules on the cleaned baskets. The classifier again on the cleaned codes |
| V2 | Lift heatmap of codes against families, ordered by clustering. Rule scatter (support, confidence, lift). Confusion matrix after cleaning, beside the first one |
| K2 | Which families are separated by behaviour and which only by the paperwork. Which MO patterns run across several families |

Statistics: Cramer's V between each blank flag and the family, lift with a minimum support, and the rule sets before and after cleaning compared.

## Supplementary data

The MO code lookup is attached to the dataset page: `https://data.lacity.org/api/views/2nrs-mtv8/files/4591b6bf-5846-4de0-9fb0-8780a77a036c?download=true&filename=MO_CODES_Numerical_20191119.pdf`. Turn it into `data/reference/mo_codes.csv` (code, description) and check a sample of rows by eye against the PDF.

**This lookup is what makes your argument sound.** Without it, "we removed the codes that predict the family and accuracy fell" is circular. With it you can show that the high-purity codes are names for the crime itself, and that is the reason to remove them. Print the descriptions of the top 20 high-purity codes in the report.

## Decisions that are yours (write each with its reason at the end of this file)

1. Purity threshold (pilot 0.9) and frequency threshold (pilot 20%). Show how the result moves between 0.8 and 0.95.
2. Minimum support and lift for the rules.
3. Whether the weapon field stays in the first model. Default is yes: finding out that it is a label is part of the K1 evidence.
4. Which cross-family patterns to present. Pick three or four and check each against the lookup.

## Traps

- **Lower accuracy is the goal of the second iteration, not a failure.** Say this before the examiner asks. The second model is a measuring instrument: what it still confuses is what behaves alike.
- **Excluded from every model, with the reason in the report:** victim descent (never a predictor), `part` and `status` (decided by the crime code or after the event), `crm_cd` and `crm_desc` (they are the label).
- **Time-ordered split, not a random one.** Coding practice drifts and W1 found a 2022 to 2023 identity-theft stream. A random split would hide both.
- **Compare like with like.** The cleaned model runs on coded records only. Quote the uncleaned model on the same records too (0.851 in the pilot), not the 0.871 for all records.
- **Sensitive codes.** Some MO codes record domestic violence, homelessness or gang involvement. Report them as what the officer recorded on the form. No claims about groups of people and no causes.
- **Rules are co-occurrence.** A rule with high lift is not a cause.
- **Class sizes differ.** Sex offences are 2% of records. Report macro F1 and per-family recall, not accuracy alone.
- Fit on 2020 to 2023 only.

## A link to W1 worth one figure

W1 found identity thefts reported within a day and dated on the 1st to 3rd of the month, from late 2021 to early 2023. Compare the MO codes on those records with identity thefts on other days. If a distinct signature appears, it is independent support for W1's reading, found in a different column.

## Figures (about seven, same export route as W1)

1. Confusion matrix, first model. 2. The feature-set ladder. 3. Blank-field rates by family. 4. Purity against frequency, with the removed codes marked and named. 5. Lift heatmap of cleaned codes against families. 6. Rule scatter. 7. Confusion matrices before and after. Plus your unrolled workflow diagram.

## App page

Same order as the W1 page. Live controls: purity and frequency thresholds (the code list and the lift heatmap update; precompute the classifier for a few threshold pairs), minimum support and lift for the rule table, a family filter.

## Done means

- `python -m workflows.w3_what.build` rebuilds every output and figure from the parquet.
- Unit tests for the purity calculation and the basket cleaning on a small made-up table.
- Every number in your report section comes from `outputs/results.json`.
- You can explain every figure and every choice without notes.

## Viva questions to prepare

1. Your first model scores 0.87. Why is that not good news?
2. How do you know a code is definitional and not simply a good predictor?
3. Why remove features that work?
4. What does the model confuse after cleaning, and what does that tell you about the crime categories?
5. Why split by time?
6. What is lift, and why is confidence alone misleading?
7. Why not fill in the missing MO codes for vehicle theft?
8. Why is victim descent not in the model?
