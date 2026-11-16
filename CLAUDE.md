# LatentX DAS732 A3

Visual analytics workflow on the frozen LAPD data. Read [the plan](A3_PLAN.md) and [the brief](<DAS732_T1-26-27_A3 (1).pdf>) first. Current state is in [HANDOFF.md](HANDOFF.md).

## Models (A3 only)

Set by Lohith on 16 Nov 2026. This replaces the global "never use Fable" rule inside this folder.

- Advisor: Fable 5.2 at high effort. Plan, gate reviews, final rubric audit.
- Implementation and report writing: Opus 5.5 at medium effort.
- Search and running checks: Haiku subagents, as in the global rules.

## Ownership

- Lohith P, BT2024248: W1 When, shared preprocessing, repo.
- Sri Charan, BT2024143: W2 Where, supplementary data, images folder.
- R Anish Reddy, BT2024228: W3 What, report assembly.

The AI implements and drafts. The member chooses parameters, writes the inferences first, and checks the numbers. Do not write a K1 or K2 inference, or pick a threshold, that the member has not recorded in their `DECISIONS.md` or `INFERENCES.md`. Keep AI disclosures truthful.

## Data rules

- Source is `../A1/Crime_Data_from_2020_to_2024.csv`, SHA-256 `6f0d7e066dd98b4f755041185e2e2573cc8779841126a1110dea7fb00a53373f`. Read only. Do not refresh it, replace it, or add NIBRS.
- Fit and compare on occurrence dates 2020 to 2023 (877,327 rows). 2024 is incomplete after 7 Mar 2024.
- Counts are reports, not crime or risk. No predictive-policing framing. Victim descent is never a predictor.
- Nothing is claimed below reporting-district level. Addresses are hundred-block.
- Leave `../A1` and `../A2` untouched.

## Report style

Single hyphens, never en or em dashes. Clickable figure and table references through the A1 macros. Tick macros for the AI disclosure boxes. Figures are `images/FigN.png` in report order.

## Verify

No check exists yet. The first implementation task is `tests/verify.py`: assert the source hash, 1,004,894 total rows, 877,327 rows in 2020 to 2023, and then each workflow's headline numbers as they are fixed. Until it exists, say that nothing was verified.
