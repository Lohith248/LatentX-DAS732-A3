"""LatentX A3 app, home page. Run: .venv/Scripts/streamlit.exe run app/Home.py

Reads only small committed outputs, so it works offline and without data/processed/.
"""
import re
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from shared.paths import CORE_END, CORE_START, ROOT  # noqa: E402
from workflows.w1_when import data  # noqa: E402

st.set_page_config(page_title="LatentX A3", layout="wide")


@st.cache_data
def team_question() -> str:
    """The question exactly as README.md states it."""
    match = re.search(r"\*\*Question\.\*\*\s*(.+)", (ROOT / "README.md").read_text(encoding="utf-8"))
    return match.group(1).strip() if match else ""


@st.cache_data
def prepare_stats() -> dict:
    return data.prepare_stats()


st.title("LatentX: what the model learns from the recording process")
st.markdown(f"**Team question.** {team_question()}")

st.subheader("The shared workflow")
st.image(str(ROOT / "shared" / "figures" / "team_workflow.png"), width="stretch")  # PNG keeps the text in its boxes
st.caption("Left: the diamond of Keim et al. as drawn in class, with two-way edges, self-loops and the "
           "feedback loop. Right: the same loop unrolled. Each workflow page shows its own unrolled version: "
           "data, the views that showed something, a model, a view of its results, knowledge, then the "
           "feedback loop to the changed data and a second iteration that ends at knowledge.")

st.subheader("Three workflows")
st.dataframe(pd.DataFrame([
    {"Workflow": "W1 When", "Owner": "Lohith P", "First model": "Daily forecast of reports",
     "Inference": "Errors sit on the 1st: default dates in late reports",
     "Transformation": "De-heap recalled dates, keep prompt reports",
     "Second look": "Same model on adjusted data; 2024 counterfactual on two clocks"},
    {"Workflow": "W2 Where", "Owner": "Sri Charan", "First model": "DBSCAN hotspots",
     "Inference": "Hotspots are stacked addresses; the radius decides, and they re-rank volume",
     "Transformation": "District crime mix: shares, centred log-ratio, volume taken out",
     "Second look": "PCA gradient and types: spatially coherent, not volume, not borders"},
    {"Workflow": "W3 What", "Owner": "R Anish Reddy", "First model": "Crime-family classifier",
     "Inference": "The classifier reads the form: blanks, the weapon field, codes that name the crime",
     "Transformation": "Drop codes that restate the family or say nothing; vehicle theft out",
     "Second look": "Cleaned classifier as an instrument, lift heatmap, association rules"},
]), hide_index=True, width="stretch")

st.subheader("Data")
stats = prepare_stats()
years = stats["rows_by_occurrence_year"]
cols = st.columns(3)
cols[0].metric("Records in the frozen LAPD file", f"{stats['rows']:,}")
cols[1].metric(f"Comparable window ({CORE_START[:4]}-{CORE_END[:4]})", f"{stats['rows_in_core']:,}")
cols[2].metric("Records with no usable coordinates", f"{stats['null_counts']['lat']:,}")
st.dataframe(pd.DataFrame({"Occurrence year": list(years), "Records": list(years.values())}),
             hide_index=True)
st.caption(f"The last year, {max(years)}, is incomplete: LAPD moved to a new records system in March, "
           "and the legacy file stops filling up. Counts are reports, not crime.")

st.info("Use the sidebar to open a workflow page. Each page runs top to bottom in workflow order.")
