# A3 handoff

Updated 16 Nov 2026.

## State

- Plan written: [A3_PLAN.md](A3_PLAN.md). Not yet confirmed by Sri Charan and Anish.
- Repo initialised with a private GitHub remote. No code yet.
- A read-only pilot on the frozen CSV supports all three feedback loops. Its numbers are in section 4 of the plan and must be reproduced by the pipeline before use.
- Reporting-district polygons are available from the ArcGIS service `PD_ReportingDistrictsS` (1,135 polygons against 1,207 district codes in the data).

## Next steps

1. Team confirms the split and sends GitHub usernames. Add them as collaborators.
2. Create `.venv` (Python 3.12, uv): pandas, numpy, pyarrow, scipy, scikit-learn, statsmodels, mlxtend, plotly, streamlit, matplotlib.
3. `shared/prepare.py` and `tests/verify.py` (gate G0, Tue 17 Nov).
4. Fetch the district polygons and the MO code lookup.
5. Iteration 1 for W1, W2, W3 on their branches (gate G1, Thu 19 Nov).

## Open decisions

- Video length and whether an AI disclosure form is required: ask the course staff.
- Static figure export: Plotly with kaleido, or matplotlib. Test kaleido on day 1 and pick.
- How to draw the district codes that have no polygon.

## How to verify

Nothing to run yet. See the Verify section of [CLAUDE.md](CLAUDE.md).
