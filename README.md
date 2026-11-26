# LatentX, DAS732 Assignment 3

A visual analytics workflow on official LAPD crime reports, 2020 to 2024. Team LatentX, IIIT Bangalore, Term 1 2026-27.

**Question.** When a model is fitted to LAPD reports, how much of what it learns is the recording process and not the crime, and what is left once that is transformed away?

Each workflow runs the diamond of Keim et al., unrolled: Data, Visualization (the views that showed something), Model, Visualization of the model, Knowledge K1; then a **Feedback loop** that changes the data, and a second iteration (Changed data, Model, Visualization) that ends at Knowledge K2.

| Member | Roll | Workflow |
|---|---|---|
| Lohith P | BT2024248 | W1 When: forecasting and date heaping |
| Sri Charan | BT2024143 | W2 Where: from hotspots to district types |
| R Anish Reddy | BT2024228 | W3 What: classification leakage and MO signatures |

## Deliverables

- Report: `report/main.pdf` (built from `report/main.tex`; the A1 report is Appendix A).
- Images folder: `images/Fig1.png` to `images/Fig24.png`, numbered in report order.
- Application: one Streamlit page per workflow, in which each feedback loop is a live control.
- Video (at most 5 minutes): deck and script with timings per member in `slides/`.

## Folder map

| Path | What it holds |
|---|---|
| `shared/` | Shared preprocessing (`prepare.py`), paths and constants, plot style, workflow-diagram function |
| `workflows/w1_when/`, `w2_where/`, `w3_what/` | One workflow each: pipeline code, `outputs/` (with `results.json`), `figures/`, and a `README.md` with method, decisions, results and limits |
| `app/` | Streamlit app: `Home.py` and `pages/` (When, Where, What). Reads only committed outputs; never refits a model |
| `report/` | LaTeX report: `main.tex`, `sections/`, `refs.bib`, the A1 appendix and `collect_images.py` |
| `images/` | The report figures as `FigN.png`, written by `report/collect_images.py` |
| `data/reference/` | Small lookups: crime and premise family maps (from A1), area to bureau, reporting-district polygons, MO code list. See its README for provenance |
| `data/processed/` | `incidents.parquet`, rebuilt by `run_all.py` (gitignored) |
| `slides/` | Video deck (`build_deck.py` writes the .pptx) and `SCRIPT.md`, the spoken script with timings per member |
| `tests/` | Unit tests, an app smoke test, and `verify.py`, which recomputes headline numbers from the data |

## Data

The source is the A1 freeze, `Crime_Data_from_2020_to_2024.csv` (1,004,894 rows, CC0, from the [City of Los Angeles open data portal](https://data.lacity.org/Public-Safety/Crime-Data-from-2020-to-Present/2nrs-mtv8)), SHA-256 `6f0d7e06...a53373f`. It is 255 MB and is not in this repository: keep it at `../A1/` beside this folder. The pipeline checks the hash and never writes to it.

Models are fitted and compared on occurrence dates 2020 to 2023 (877,327 records); the file is incomplete after LAPD's records-system change on 7 March 2024. Counts are reports, not crime or risk, and nothing is claimed below reporting-district level. Victim descent is never a predictor.

## Run

Python 3.12. From this folder:

```
uv venv .venv
uv pip sync requirements.lock --python .venv/Scripts/python.exe
.venv/Scripts/python.exe run_all.py                  # about 20 min: preprocessing, then W1, W2, W3
.venv/Scripts/streamlit.exe run app/Home.py          # the app
```

Report (MiKTeX or TeX Live):

```
cd report
latexmk -pdf -interaction=nonstopmode main.tex
cd ..
.venv/Scripts/python.exe report/collect_images.py    # writes images/FigN.png
```

## Verify

After `run_all.py`:

```
.venv/Scripts/python.exe -m unittest discover -s tests -v    # unit tests and app smoke test
.venv/Scripts/python.exe tests/verify.py                     # headline numbers recomputed from the data
.venv/Scripts/python.exe report/collect_images.py --self-check
```

## Working together

All workflow branches are merged; work from `main` (`git pull` before editing, never force-push). Each member edits only their own workflow folder, app page and report section; shared files go in their own small commit.
