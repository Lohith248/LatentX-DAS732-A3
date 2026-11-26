# A3 video script (5 minutes at most)

Length: the A3 brief asks for a video "similar to the deliverables of A1". The A1 brief says "at most 5 minutes", each member explains their own task, views and inferences, and the first minute may go to the data-processing contributor. A2 had no video. So: **at most 5:00**. This script is about 630 spoken words: about 4:10 at 150 words a minute, and 4:51 with a short pause at each slide change and clip. Time the exported video before submitting.

Deck: `slides/LatentX_DAS732_A3_Video_Deck.pptx` (build: `python slides/build_deck.py`; the lines below become each slide's notes). Every workflow takes three slides in the order of its unrolled diagram: the diagram with its first view, iteration 1 ending at K1, then the feedback loop and iteration 2 ending at K2. The chips at the top right of each slide show which steps it covers.

| Time | Slides | Who | What |
|---|---|---|---|
| 0:00-0:49 | 1-2 | Lohith | Question, data, the team workflow |
| 0:49-2:08 | 3-5 | Lohith | W1 When, app clip on slide 5 |
| 2:08-3:22 | 6-8 | Sri Charan | W2 Where, app clip on slide 8 |
| 3:22-4:30 | 9-11 | Anish | W3 What, app clip on slide 11 |
| 4:30-4:51 | 12 | Anish | Close |

**App clips.** Each clip is about 10 s of the app, shown while you keep talking (it does not add time). Move the control, then set it back to the default before you quote a number: the numbers in the script come from the saved default run, not from the moved control. Defaults: W1 reliable cut-off 7 days; W2 300 records per district and k = 3; W3 purity 0.9 and frequency 0.2.

## Lohith

### Slide 1: 0:00-0:19
We are team LatentX. In A1 we looked at LAPD crime reports. In A3 we ask: when a model is fitted to these reports, how much of what it learns is the recording process, and what is left once that is removed?

### Slide 2: 0:19-0:49
We use the same frozen file: 877,327 reports from 2020 to 2023, because 2024 is incomplete after 7 March. A count is a report, not a crime. Each workflow is the diamond of Keim et al., unrolled: data, the views that showed something, a model, a view of its results, and knowledge. A feedback loop takes that knowledge back to the data, and a second iteration ends at new knowledge.

### Slide 3: 0:49-1:10
W1 asks whether daily reports can be forecast. The data are daily counts by reporting delay and crime family. The STL decomposition on the right shows the 1sts of the month as the largest leftovers. So we fitted a harmonic regression with ARIMA errors, tested over 2023.

### Slide 4: 1:10-1:36
Its errors sit on the 1st, which holds 51 percent of the squared error. Split by delay, the 1st grows from 1.1 for same-day reports to about 9 for reports filed over a year late: a default date. But prompt identity-theft reports rise on days 1, 2 and 3 together. That is K1: a default date and a real stream, mixed.

### Slide 5: 1:36-2:08
So the feedback loop de-heaps only reports filed more than 7 days late; a count of 9,878 records is spread back over the month. [App clip, When page: switch "Prompt (reliable) if filed within" to 1 and 30 days, then back to 7.] On that series the 1st's share of error falls from 51 to 20 percent. The same model then estimates about 104,500 records of 2024 missing from this file, bureau by bureau from March to May. That is K2.

## Sri Charan

### Slide 6: 2:08-2:27
W2 asks whether there are kinds of places beyond busy and quiet. The data are 76,404 distinct coordinates with their record counts. The density map on the right shows where reports pile up, so the first model is DBSCAN, at 18 settings.

### Slide 7: 2:27-2:53
At 50 metres it finds 1,400 clusters, most of them one to three coordinates. At 200 metres one cluster holds half of all records. The stacks explain why: addresses are rounded to the hundred block, so 1,443 reports share the Union Station point. K1: the radius decides what a hotspot is, and every setting ranks divisions by volume again.

### Slide 8: 2:53-3:22
So the feedback loop changes the unit. Each of 938 reporting districts becomes its mix of crime families, on a log-ratio scale, which takes out volume. [App clip, Where page: move "Number of types, k", then back to 3.] PCA finds a violence-property axis. Its map is smooth, Moran's I 0.73, although PCA never saw a coordinate, and the types are almost unrelated to volume. That is K2.

## Anish

### Slide 9: 3:22-3:38
W3 asks whether the MO codes say more than the crime code. Our first view is from A1: victim sex is missing for 95.6 percent of vehicle thefts. The form itself differs by family.

### Slide 10: 3:38-4:00
A gradient-boosted classifier, trained on 2020 to 2022, reaches 0.85 on 2023. The ladder shows why: three blank flags alone reach 0.30. And 46 codes sit almost only in one family; the LAPD list says they name the crime, like "ATM theft with PIN". K1: the classifier reads the form.

### Slide 11: 4:00-4:30
The feedback loop removes those codes, two generic ones and vehicle theft, leaving 167 codes. [App clip, What page: move the purity threshold, then back to 0.9.] Macro F1 falls to 0.67, and that is the point: the errors now show what the codes can tell apart. Vandalism and simple assault keep their own acts; aggravated assault, identity theft and sex offences are separated much less well. That is K2.

### Slide 12: 4:30-4:51
In all three, the first model learned how the records are made: a forgotten date, a rounded address, a blank field. The feedback loop changed the data, and the second iteration found what A1 could not. Every count is a report, and none of this predicts crime.

## What each member records

- **Lohith**: voice for slides 1-5 (2:08), and the When page clip.
- **Sri Charan**: voice for slides 6-8 (1:14), and the Where page clip.
- **Anish**: voice for slides 9-12 (1:29), the What page clip, then the final edit.
- Record each part separately on the deck in slide-show mode and drop the clip in where the bracket says, with your voice continuing over it. Keep each part within its time; the whole must stay under 5:00.
