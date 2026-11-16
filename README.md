# LatentX, DAS732 Assignment 3

Visual analytics workflow on official LAPD crime reports, 2020 to 2024. Team LatentX, IIIT Bangalore, Term 1 2026-27.

**Question.** When a model is fitted to LAPD reports, how much of what it learns is the recording process and not the crime, and what is left once that is transformed away?

| Member | Roll | Workflow |
|---|---|---|
| Lohith P | BT2024248 | W1 When: forecasting and date heaping |
| Sri Charan | BT2024143 | W2 Where: from hotspots to district types |
| R Anish Reddy | BT2024228 | W3 What: classification leakage and MO signatures |

Start with [A3_PLAN.md](A3_PLAN.md). The brief is `DAS732_T1-26-27_A3 (1).pdf`.

## Data

The source is the A1 freeze, `Crime_Data_from_2020_to_2024.csv` (1,004,894 rows, CC0, from https://data.lacity.org/Public-Safety/Crime-Data-from-2020-to-Present/2nrs-mtv8). It is 255 MB and is not in this repository. Keep your A1 copy at `../A1/` beside this folder.

## Working together

Branch per workflow (`w1-when`, `w2-where`, `w3-what`), merged into `main` by pull request. Edit only your own workflow folder, app page and report section; shared files go in their own small pull request.
