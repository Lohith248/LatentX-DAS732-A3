# A3 video script (5 minutes at most)

Length: the A3 brief asks for a video "similar to the deliverables of A1". The A1 brief says "at most 5 minutes", each member explains their own task, views and inferences, and the first minute may go to the data-processing contributor. A2 had no video. So: **at most 5:00**, aim for 4:55.

Deck: `slides/LatentX_DAS732_A3_Video_Deck.pptx` (build: `python slides/build_deck.py`; the lines below become each slide's notes). Every workflow takes three slides in the order of its unrolled diagram: the diagram, iteration 1 ending at K1, then the feedback loop and iteration 2 ending at K2. The chips at the top right of each slide show which steps it covers.

| Time | Slides | Who | What |
|---|---|---|---|
| 0:00-0:45 | 1-2 | Lohith | Question, data, the team workflow |
| 0:45-2:00 | 3-5 | Lohith | W1 When, with a 10 s app clip on slide 5 |
| 2:00-3:15 | 6-8 | Sri Charan | W2 Where, with a 10 s app clip on slide 8 |
| 3:15-4:30 | 9-11 | Anish | W3 What, with a 10 s app clip on slide 11 |
| 4:30-4:55 | 12 | Anish | Close |

About 150 words a minute. Read the lines below as written, or say them in your own words with the same numbers.

## Lohith

### Slide 1: 0:00-0:17
We are team LatentX. In A1 we looked at LAPD crime reports from 2020 to 2024. In A3 we ask: when a model is fitted to these reports, how much of what it learns is the recording process, and what is left once that is removed?

### Slide 2: 0:17-0:45
All three of us use the same frozen file: 877,327 reports from 2020 to 2023, because 2024 is incomplete after 7 March. A count here is a report, not a crime. Each workflow is the diamond of Keim et al., unrolled: data, the views that showed something, a model, a view of its results, and knowledge. A feedback loop takes that knowledge back to the data, and a second iteration ends at new knowledge.

### Slide 3: 0:45-1:03
W1 asks whether daily reports can be forecast. The data are daily counts by reporting delay and crime family. An STL decomposition showed the 1sts of the month as the largest leftovers, so we fitted a harmonic regression with ARIMA errors and tested it over 2023.

### Slide 4: 1:03-1:31
This is its error by day of month. The 1st alone holds 51 percent of the squared error. Split by delay, the 1st grows from 1.1 for same-day reports to about 9 for reports filed more than a year late: a default date. But on the right, prompt identity-theft reports rise on days 1, 2 and 3 together. That is K1: two mechanisms, a default date and a real stream.

### Slide 5: 1:31-2:00
So the feedback loop moves only reports filed more than 7 days late: 9,878 records, about 1 percent. [App clip, When page: switch "Prompt (reliable) if filed within" between 1, 7 and 30 days.] On the changed series, the same model's share of error on the 1st falls from 51 to 20 percent, and the prompt stream stays. Then it forecasts 2024: about 104,500 records are missing from this file, switching off bureau by bureau from March to May. That is K2.

## Sri Charan

### Slide 6: 2:00-2:15
W2 asks whether there are kinds of places beyond busy and quiet. The data are 76,404 distinct coordinates with their record counts. The density map shows where reports concentrate, so the first model is DBSCAN, at 18 settings of radius and minimum count.

### Slide 7: 2:15-2:43
At 50 metres it finds 1,400 clusters, most of them one to three coordinates. At 200 metres one cluster holds 51 percent of all records. The ranked stacks explain why: addresses are rounded to the hundred block, so Union Station alone has 1,443 records. K1: a hotspot is whatever the radius makes it, and at every setting it ranks divisions by volume again.

### Slide 8: 2:43-3:15
The feedback loop changes the unit. Each of 938 reporting districts becomes its share of each crime family, with a log-ratio, so volume is removed. [App clip, Where page: move "Minimum records per district" and "Number of types, k".] PCA finds a violence-property axis. Its map is smooth, Moran's I 0.73, although no model saw a coordinate, and the three types follow neither volume nor division borders. That is K2.

## Anish

### Slide 9: 3:15-3:30
W3 asks whether the MO codes say more than the crime code. The data are 877,327 records with their codes as baskets, trained on 2020 to 2022 and tested on 2023. Our first view is from A1: victim sex is missing for 95.6 percent of vehicle thefts.

### Slide 10: 3:30-3:58
A gradient-boosted classifier reaches 0.85. The ladder shows why: three blank flags alone reach 0.30, with no content at all. The purity view shows 46 codes that sit almost only in one family, and the LAPD list says they name the crime, like "ATM theft with PIN". K1: the classifier reads the form, not what happened.

### Slide 11: 3:58-4:30
The feedback loop removes those 46 codes, 2 generic ones and vehicle theft, leaving 167 codes. [App clip, What page: move the purity threshold.] The score falls to 0.67, and that is the point: now the errors measure what the codes can tell apart. Vandalism and simple assault still have their own acts. Aggravated assault, identity theft and sex offences differ mainly by the crime code. That is K2.

### Slide 12: 4:30-4:55
Across all three, the first model learned how the records are made: a forgotten date, a rounded address, a blank field. The view of the model's results showed it, the feedback loop changed the data, and the second iteration found what A1 could not. Every count is a report, and none of this predicts crime.

## What each member records

- **Lohith**: voice for slides 1-5 (2:00), and a 10 s screen clip of the When page changing the reliable cut-off.
- **Sri Charan**: voice for slides 6-8 (1:15), and a 10 s screen clip of the Where page moving the district threshold and k.
- **Anish**: voice for slides 9-12 (1:40), a 10 s screen clip of the What page moving the purity threshold, then the final edit.
- Record each part separately on the deck, in slide-show mode, with the app clip dropped in where the bracket says. Keep each part within its time; the whole must stay under 5:00.
