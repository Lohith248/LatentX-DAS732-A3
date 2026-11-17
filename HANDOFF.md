# A3 handoff

Updated 17 Nov 2026.

## State

- Plan: [A3_PLAN.md](A3_PLAN.md). Split not yet confirmed by Sri Charan and Anish.
- Shared platform is built: `shared/` (prepare, paths, style, workflow diagram), `data/reference/`, `run_all.py`, `tests/`, the app shell `app/Home.py`, and the report skeleton in `report/`.
- **W1 When is built end to end** on branch `w1-when`: pipeline, 12 figures, app page, and the write-up in [workflows/w1_when/README.md](workflows/w1_when/README.md) (method, decisions, results with their keys, inferences, limits, 20 viva questions). The report section `report/sections/w1_when.tex` is a full draft; the report compiles to 8 pages with the other sections as stubs.
- W1 is AI-drafted and not yet owner-verified. It counts as done only after Lohith has checked every decision and number (plan section 5).
- **W2 Where is built end to end** on branch `w2-where` (from `w1-when`), at Lohith's request: pipeline, 9 figures, app page, unit tests, 11 verify checks, report section, and [workflows/w2_where/README.md](workflows/w2_where/README.md). AI-drafted; Sri Charan must verify every decision and number (README section 9 is the viva list). Polygons are in `data/reference/reporting_districts.geojson`.
- W3 has a pilot and a start-here file: [W3](workflows/w3_what/README.md). No code yet.

## Next steps

1. Lohith: read the W1 README against the figures and the app page, change what he disagrees with, rewrite K1 and K2 in his own words, open a pull request `w1-when` to `main`.
2. Team confirms the split and sends GitHub usernames. Add them as collaborators.
3. Everyone sets up `.venv` from `requirements.lock` and runs `run_all.py` (gate G0, Tue 17 Nov: 1,004,894 and 877,327 rows).
4. Sri Charan: pull `w2-where`, run the checks, read the W2 README against the figures and app page, rewrite K1 and K2 in his own words. Anish starts W3 iteration 1 on `w3-what` (gate G1, Thu 19 Nov).
5. Merge order: `w1-when`, then `w2-where` (its pull request then shows only W2).

## Open decisions

- Video length and whether an AI disclosure form is required: ask the course staff.
- W1, for the owner: the 7-day rule was not run through the forecast at other cut-offs. Decide whether to add that sensitivity run or keep it as a stated limit.
- W1, for the owner: the LA County benefit schedule (cash loaded on days 1 to 3) is the current policy page. Check that it also applied in 2021 to 2023 before it goes in the final report.
- Bibliography entries for the method papers were written from memory. Spot-check them at report assembly.
- W2, for the owner: k = 3 by the stability rule (k = 4 is 0.79, just under 0.8). The place names of the largest stacks were added by hand (`hotspots.py:PLACE_NAMES`); check them.

## How to verify

See the Verify section of [CLAUDE.md](CLAUDE.md). Last run 17 Nov after a full `run_all.py` (about 5 minutes): 19 of 19 unit tests, 51 of 51 checks in `tests/verify.py`; report compiles to 11 pages. Report: `latexmk -pdf main.tex` in `report/`, then `python report/collect_images.py` writes `images/FigN.png`.
