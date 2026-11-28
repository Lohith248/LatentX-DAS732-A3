# Live demo plan

Three segments, one per member, right after that member's K2 slide. The words are the same as in [SCRIPT.md](SCRIPT.md); `[...]` are the clicks. Values were read from the running app on 28 Nov 2026 (saved run: 7-day cut-off, 300 records per district, k = 3, purity 0.9). The Where page now prints the same-type share with one decimal (67.7%, chance 37.4%), as the report does.

## Before anyone records (once per laptop, about 5 minutes)

1. From the A3 folder: `.venv/Scripts/streamlit.exe run app/Home.py`. Wait for "You can now view your Streamlit app".
2. Chrome, `http://localhost:8501`, zoom **80%** (Ctrl and minus twice), **F11** for full screen.
3. Warm every page: open When, Where and What once each (cold start of a page took about 8-10 s on 28 Nov). Then press F5 on your own page to reset its controls to the saved defaults.
4. Close other tabs, mute notifications (Focus assist on), hide the taskbar.
5. Scroll so your section heading (below) is at the top of the screen.
6. Camera bubble bottom right, about 360x270 px. Nothing you point at is in that corner at 80% zoom; do not point into it.

Each control redraws in 2-5 s (the cut-off radio is the slowest). Keep talking over the redraw.

## W1 When - Lohith P (1:32-1:52, 20 s)

Start: When page, heading **Feedback loop: de-heap the recalled dates** at the top; radio "Prompt (reliable) if filed within" on **7 days**.

| s | Do | Say | Must appear | Source |
|---|---|---|---|---|
| 0-7 | nothing; point at the Day-1 index | "Here it is live. At seven days, the day-1 index falls from one point four seven to one point one seven." | Records moved 9,878; Day-1 index 1.17, from 1.47 | w1_when.tex line 73 |
| 7-10 | click **1 day** | "One day," | Records moved 10,640; Day-1 index 1.16 | app (checked live) |
| 10-14 | click **30 days** | "thirty: it barely moves." | Records moved 8,472; Day-1 index 1.21 | app (checked live, 28 Nov) |
| 14-20 | click **7 days**, then point at the orange point at day 1 | "And this orange point, a naive flatten, would push the first below normal." | back to 9,878 and 1.17; orange point below the blue line at day 1 | Fig. 7 (naive flatten) |

## W2 Where - Sri Charan (2:45-3:05, 20 s)

Start: Where page, heading **Feedback loop: change the unit, compare mix instead of volume** at the top. The slider "Number of types, k", the five numbers and the District types map are on screen.

| s | Do | Say | Must appear | Source |
|---|---|---|---|---|
| 0-1 | click the handle of **Number of types, k** | "Live." | k = 3 | - |
| 1-9 | press **Right arrow** once | "With four types the silhouette drops to zero point one six, but the map stays in patches." | k = 4; Silhouette 0.16; map recolours | w2_where.tex k table (k = 4: 0.16) |
| 9-20 | press **Left arrow** once | "At three, sixty-seven point seven percent of the six nearest neighbours share a type; chance gives thirty-seven point four." | k = 3; Silhouette 0.24; Same type among 6 nearest 67.7%, chance 37.4% | w2_where.tex line 117 |

## W3 What - R Anish Reddy (4:04-4:24, 20 s)

Start: What page, heading **Feedback loop: remove the paperwork signal** at the top. The purity slider, the purity chart and the four numbers under it are visible.

| s | Do | Say | Must appear | Source |
|---|---|---|---|---|
| 0-4 | click the handle of **Purity threshold** | "Purity decides which codes count as naming the crime." | 0.9; Codes kept 167; macro F1 0.665 | w3_what.tex line 149 |
| 4-10 | press **Left arrow** twice | "At zero point eight, more go, and macro F1 is zero point six two." | 0.8; Codes kept 153; macro F1 0.619 | w3_what.tex line 179 |
| 10-16 | press **Right arrow** three times | "At zero point nine five, fewer go: zero point seven three." | 0.95; Codes kept 184; macro F1 0.728 | w3_what.tex line 179 |
| 16-20 | press **Left arrow** once | "Both far below zero point eight six." | back to 0.9, 167 | w3_what.tex line 152 (all codes 0.86) |

## If the app is slow or fails while recording

Each demo slide (7, 12, 17) is a full-screen cue card with the page, the control, the clicks and the number to watch. Record over the card with the same words, then record the app part again later and lay it over the card in the edit. No clip could be recorded on the build machine (no screen recorder or ffmpeg there), so the cards are the fallback in the deck.

## Viva: "show it to us" (about 60 s each, one more control)

| Member | Extra control | Do | Expect (source) |
|---|---|---|---|
| Lohith | "Heap goes" radio on the When page | proportional to uniform, then back | Day-1 index 1.17 either way: "uniform spreading gives 1.17 as well" (w1_when.tex line 73) |
| Sri Charan | "Minimum records per district" | 300 to 1,000, then back | 1,000: 281 districts, same type 61%, chance 36%; back to 938 districts (app, 28 Nov) |
| Sri Charan (alt.) | "DBSCAN radius (m)" in iteration 1 | 50, 100, 200 | 1,400 / 1,746 / 540 clusters; largest 0.2% / 2.8% / 51.1% (w2_where.tex lines 64, 69) |
| Anish | "Frequency threshold" on the What page | 0.2 to 0.1, then back | 6 generic codes removed instead of 2, 163 codes kept, macro F1 0.525; at 0.3 nothing changes (outputs/threshold_grid.csv) |
