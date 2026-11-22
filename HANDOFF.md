# A3 handoff

Updated 22 Nov 2026.

## State

- Plan: [A3_PLAN.md](A3_PLAN.md). Split not yet confirmed by Sri Charan and Anish.
- **All three workflows are built end to end**, each with pipeline, figures, app page, unit tests, checks in `tests/verify.py`, report section and a README (method, decisions, results with their keys, inferences, limits, viva questions):
  - W1 When on `w1-when`: [README](workflows/w1_when/README.md).
  - W2 Where on `w2-where` (from `w1-when`): [README](workflows/w2_where/README.md).
  - W3 What on `w3-what` (from `w2-where`): [README](workflows/w3_what/README.md). MO lookup in `data/reference/mo_codes.csv` (from the LAPD PDF by `build_mo_codes.py`).
- **The report is a complete draft** on `w3-what`: abstract, introduction, data, team workflow, W1-W3, synthesis and conclusions, limits, contributions, AI disclosure, references, and the A1 report as Appendix A (`report/appendix/`).
- **Independent review done (18 Nov)** by two Opus 5.5 high agents on the ABBP248 account: code, data and numbers (24/24 headline numbers recomputed, about 40 spot checks) and report, inferences and rubric. Verdict: sound; all findings fixed (K2 wording, coded-recall table, identity-theft rate per calendar day, W1/W3 7-day vs 1-day cutoff stated, purity leak stated as a limit, extra checks in `tests/verify.py`, methods table).
- **Second review (22 Nov)** by an Opus 5.5 agent: rubric audit, numbers recomputed with separate pandas code, LaTeX build and layout, writing, code, app, repo. Fixes: the W3 purity limit (see Open decisions), MO blank rate stated on 2020-2023, a Preprocessing paragraph in Data, single hyphens in the bibliography (`report/IEEEtranLX.bst`), all web and method references checked, dead code removed, top-level README rewritten, `images/` and `report/main.pdf` no longer gitignored. `results.json` unchanged after a full rebuild.
- Everything is AI-drafted (Opus 5.5; Fable 5.2 advised on the plan). Nothing is owner-verified yet. A section counts as done only after its owner has checked every decision and number ([CLAUDE.md](CLAUDE.md), Ownership).

## Next steps

1. Each owner: pull the branch, run `run_all.py` and the checks, read their README against the figures and the app page, change what they disagree with, rewrite K1 and K2 in their own words. The viva question bank is section 9 of each README.
2. Each member: fill in their own AI disclosure form in `report/sections/ai_disclosure.tex` (bracketed lines: what you checked, and the date). The forms say truthfully that the AI wrote the code, figures and drafts.
3. Pull requests in order: `w1-when`, then `w2-where`, then `w3-what` (each then shows only its own workflow).
4. Slides and video (plan section 8), then the submission text file.

## Open decisions

- Video length: ask the course staff.
- W1, for the owner: the 7-day rule was not run through the forecast at other cut-offs (sensitivity run or stated limit). The LA County benefit schedule is the current policy page; check it applied in 2021-2023.
- W2, for the owner: k = 3 by the stability rule (k = 4 is 0.79). The place names of the largest stacks were added by hand (`hotspots.py:PLACE_NAMES`).
- W3, for the owner: purity 0.9 and frequency 0.2. 0913 "Victim knew suspect" (18.7%) sits just under the frequency line; at 0.1 it and three behaviour codes go and macro F1 drops by 0.12-0.14. 19.2% of cleaned records keep no code and are all read as identity theft; the report says so. Purity uses 2020-2023 (test year included). On 2020-2022 the same 46 of the 215 codes reach 0.9 (review of 22 Nov corrected the earlier "41, not 46": the five codes fall under the 500-record cut on three years, not under the purity line). Stated as a limit; the owner decides whether to recompute on the training years (about 17 min rebuild; with the cut on three years, 195 codes are studied).

## How to verify

See the Verify section of [CLAUDE.md](CLAUDE.md). A full `run_all.py` takes about 20 minutes (W3 is 14 of them). Report: `latexmk -pdf main.tex` in `report/`, then `python report/collect_images.py` writes `images/FigN.png`.
