# LatentX, DAS732 Assignment 3

**When a model is fitted to police reports, what does it learn first?** How the form was filled in.

A visual analytics workflow on the LAPD crime-report file, 2020 to 2023. Three models, one per member, each go round the visual analytics diamond twice: the first pass shows what the model really learned, a **feedback loop** changes the data, and the second pass shows what is left. Team LatentX, IIIT Bangalore, Term 1 2026-27.

![Team workflow: the diamond from class and the same loop unrolled](slides/diagrams/team.png)

| Member | Roll | Workflow |
|---|---|---|
| Lohith P | BT2024248 | [W1 When](workflows/w1_when/README.md): forecasting daily reports, and date heaping |
| Sri Charan | BT2024143 | [W2 Where](workflows/w2_where/README.md): from hotspots to kinds of places |
| R Anish Reddy | BT2024228 | [W3 What](workflows/w3_what/README.md): what the MO codes add to the crime code |

## What we found

| | First model | What it learned (K1) | Feedback loop | What was left (K2) |
|---|---|---|---|---|
| **W1 When** | Harmonic regression of daily counts | The 1st of the month carries 51% of the squared error; late reports heap on the 1st and grow with delay, as default dates would. Prompt identity-theft reports on days 1-3 are a real, separate stream | Spread back only reports filed over 7 days late (9,878 records) | The 1st's share of error falls to 20%. Forecasting 2024: an estimated 104,500 records are missing from the file from 7 March, bureau by bureau and selective by crime family |
| **W2 Where** | DBSCAN on report coordinates | Hundred-block addresses stack reports on single points; the radius decides what a hotspot is, and every setting ranks places by volume again | Change the unit: 938 reporting districts, each as its crime mix, with volume taken out by a log-ratio | No distinct kinds (silhouette 0.24), but a violence-to-property gradient that is smooth in space (Moran's I 0.73), almost unrelated to volume, and crosses division borders |
| **W3 What** | Gradient-boosted classifier of crime family | Macro F1 0.85 comes from the paperwork: three blank-field flags alone reach accuracy 0.30, and 46 MO codes name the crime | Remove the 46 naming codes, 2 generic codes and vehicle theft (167 codes left) | On the same records macro F1 falls from 0.86 to 0.67: most property crimes keep their own acts; assault grading, sex offences and fraud blur |

Counts are reports, not crime. Nothing here predicts crime, and nothing is claimed below reporting-district level.

<details>
<summary><b>The three workflows, unrolled</b></summary>

**W1 When**

![W1 workflow](slides/diagrams/w1.png)

**W2 Where**

![W2 workflow](slides/diagrams/w2.png)

**W3 What**

![W3 workflow](slides/diagrams/w3.png)

</details>

## Deliverables

| | Where |
|---|---|
| Report (40 pages, A1 report as Appendix A) | [`report/main.pdf`](report/main.pdf), built from `report/main.tex` |
| Report figures | [`images/`](images/): `Fig1.png` to `Fig24.png`, in report order |
| Application | Streamlit app in [`app/`](app/): one page per workflow, each feedback loop a live control |
| Video | Submitted with the assignment. The slides are in [`slides/LatentX_A3_video_final.pdf`](slides/LatentX_A3_video_final.pdf), with the code that builds the deck |

## Repository

```
run_all.py            preprocessing, then W1, W2, W3 (about 20 min)
shared/               shared preprocessing, paths, plot style, workflow-diagram function
workflows/
  w1_when/            pipeline code, outputs/ (results.json), figures/, README with method, decisions, results, limits
  w2_where/           same layout
  w3_what/            same layout
app/                  Home.py and pages/ (When, Where, What); reads only committed outputs
report/               main.tex, sections/, refs.bib, the A1 appendix, collect_images.py
images/               report figures FigN.png, written by report/collect_images.py
slides/               the video slides (PDF) and the code that builds the deck
data/reference/       small lookups: crime and premise families, area to bureau, district polygons, MO codes
tests/                unit tests, an app smoke test, and verify.py (headline numbers recomputed from the data)
```

Each member edits only their own workflow folder, app page and report section.

## Data

The source is the A1 freeze, `Crime_Data_from_2020_to_2024.csv` (1,004,894 rows, CC0, from the [City of Los Angeles open data portal](https://data.lacity.org/Public-Safety/Crime-Data-from-2020-to-Present/2nrs-mtv8)), SHA-256 `6f0d7e06...a53373f`. It is 255 MB and not in this repository: keep it at `../A1/` beside this folder. The pipeline checks the hash and never writes to it.

Models are fitted and compared on occurrence dates 2020 to 2023 (877,327 records). The file is incomplete after LAPD's records-system change on 7 March 2024; W1 uses 2024 only to measure that gap. Addresses are hundred-block, so nothing is claimed below reporting-district level. Victim descent is never a predictor.

## Preprocessing

Nothing is plotted from the raw CSV. [`shared/prepare.py`](shared/prepare.py) is the one shared preprocessing step, and every workflow reads its output, `data/processed/incidents.parquet` (1,004,894 rows, one per report, 26 columns):

1. Check the CSV against its SHA-256 hash; stop if it differs. Keep every row.
2. Parse the occurrence and report dates and the time of occurrence; compute the reporting delay in days (no report is dated before its occurrence).
3. Turn blank or whitespace-only text into missing values, so missing counts mean something; zero-pad area, district and time codes.
4. Map each crime description to one of ten crime families and each premise to a premise family, with the A1 maps in `data/reference/`; stop if a description has no family.
5. Set coordinates at 0,0 (2,240 records) to missing; add the bureau from the area code; flag the 2020-2023 rows (`in_core`).
6. Drop victim descent, the cross street and the secondary crime codes.

Row and missing-value counts are written to [`shared/outputs/prepare_stats.json`](shared/outputs/prepare_stats.json). Each workflow then builds its own tables from the parquet (its `data.py`): daily counts by delay and family for W1, district crime mixes for W2, MO-code baskets for W3.

## Reproduce the results

Python 3.12 and [uv](https://docs.astral.sh/uv/). Put the frozen CSV at `../A1/Crime_Data_from_2020_to_2024.csv`, then from this folder:

```
uv venv .venv
uv pip sync requirements.lock --python .venv/Scripts/python.exe
.venv/Scripts/python.exe run_all.py                  # preprocessing, then W1, W2, W3: every table, result and figure (about 20 min)
.venv/Scripts/streamlit.exe run app/Home.py          # the app, at http://localhost:8501
```

The app reads only the committed results, so it runs without the CSV: skip `run_all.py`.

Report (MiKTeX or TeX Live):

```
cd report
latexmk -pdf -interaction=nonstopmode main.tex
cd ..
.venv/Scripts/python.exe report/collect_images.py    # writes images/FigN.png
```

Video deck (Windows, PowerPoint installed; python-pptx in the system Python):

```
.venv/Scripts/python.exe slides/charts.py            # slide charts from workflows/*/outputs
python slides/excalidraw.py                          # diagrams (.excalidraw, SVG, PNG)
python slides/build_deck.py                          # deck and speaker notes
powershell -File slides/finish.ps1                   # final pptx (local), PDF and slide PNGs
```

## Verify

```
.venv/Scripts/python.exe -m unittest discover -s tests -v    # unit tests and app smoke test
.venv/Scripts/python.exe tests/verify.py                     # headline numbers recomputed from the data
.venv/Scripts/python.exe report/collect_images.py --self-check
python slides/check_numbers.py                               # every number in the deck and script traced to the report
python slides/check_webcam.py                                # nothing under the webcam corner of any slide
```

## AI use

We used Claude and ChatGPT for much of the code, the figures, the app and the first drafts of the report and slides, working from our own plan and data rules, and for debugging and LaTeX fixes. ChatGPT also reviewed the code, results and report. We checked every number against the results files. Each member's AI disclosure statement is submitted with the assignment, and the report's AI Disclosure section summarises them.
