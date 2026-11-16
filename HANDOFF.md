# A3 handoff

Updated 16 Nov 2026.

## State

- Plan: [A3_PLAN.md](A3_PLAN.md). Split not yet confirmed by Sri Charan and Anish.
- Shared platform is built: `shared/` (prepare, paths, style, workflow diagram), `data/reference/`, `run_all.py`, `tests/`, the app shell `app/Home.py`, and the report skeleton in `report/`.
- **W1 When is built end to end** on branch `w1-when`: pipeline, 12 figures, app page, and the write-up in [workflows/w1_when/README.md](workflows/w1_when/README.md) (method, decisions, results with their keys, inferences, limits, 20 viva questions). The report section `report/sections/w1_when.tex` is a full draft; the report compiles to 8 pages with the other sections as stubs.
- W1 is AI-drafted and not yet owner-verified. It counts as done only after Lohith has checked every decision and number (plan section 5).
- W2 and W3 have pilots and start-here files: [W2](workflows/w2_where/README.md), [W3](workflows/w3_what/README.md). No code yet.

## Next steps

1. Lohith: read the W1 README against the figures and the app page, change what he disagrees with, rewrite K1 and K2 in his own words, open a pull request `w1-when` to `main`.
2. Team confirms the split and sends GitHub usernames. Add them as collaborators.
3. Everyone sets up `.venv` from `requirements.lock` and runs `run_all.py` (gate G0, Tue 17 Nov: 1,004,894 and 877,327 rows).
4. Sri Charan and Anish start iteration 1 on `w2-where` and `w3-what` from their README (gate G1, Thu 19 Nov).

## Open decisions

- Video length and whether an AI disclosure form is required: ask the course staff.
- W1, for the owner: the 7-day rule was not run through the forecast at other cut-offs. Decide whether to add that sensitivity run or keep it as a stated limit.
- W1, for the owner: the LA County benefit schedule (cash loaded on days 1 to 3) is the current policy page. Check that it also applied in 2021 to 2023 before it goes in the final report.
- Bibliography entries for the method papers were written from memory. Spot-check them at report assembly.
- How to draw the district codes that have no polygon (W2).

## How to verify

See the Verify section of [CLAUDE.md](CLAUDE.md). Last run 16 Nov after a full `run_all.py`: 9 of 9 unit tests, 40 of 40 checks in `tests/verify.py`. Report: `latexmk -pdf main.tex` in `report/`, then `python report/collect_images.py` writes `images/FigN.png`.
