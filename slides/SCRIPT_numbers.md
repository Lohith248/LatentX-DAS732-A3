# Script with numbers as printed (for check_numbers.py)

## 1. title

Hi, I'm Lohith, from team LatentX. / On the **first** of the month, our forecast of daily reports misses by 245. / On the fourth, by 6. / So what was it really learning? / How the **form** gets filled in.

## 2. diamond

Our data: LAPD crime reports, 2020 to 2023, / and a report is **not** a crime. / [click] Each of us takes one question round the diamond, / [click] a **feedback loop** changes the data, / [click] and we go round **again**.

## 3. w1_k1

My part is **when**: can daily reports be forecast? / 51 percent of our model's squared error lands on the **first**. / [click] Real crime, or paperwork? / Filed the same day, the first is 1.1 times a normal day. / Filed a year late, 8.97 times. / That's the pattern a **default date** leaves, when nobody remembers the day. [click]

## 4. w1_loop

[click] So the loop spreads back **only** reports filed more than 7 days late, / about 1 percent. / Prompt identity theft on days one to three is real, so we keep it. / [click] Refitted, the first's share of the error falls from 51 to **20** percent.

## 5. w1_k2

Now the clean model forecasts 2024. / From 7 March the file falls short, one bureau at a time, / by an **estimated** 104,500 records, / and from June simple assault almost vanishes. / Most likely the new records system, / not less **crime**.

## 6. w1_demo

Here it is live. / At seven days, the day-1 index falls from 1.47 to 1.17. / [click 1 day] One day, / [click 30 days] thirty: / it barely moves. / [click 7 days] And this orange point, a naive flatten, would push the first **below** normal.

## 7. w2_k1

Hi, I'm Sri Charan; / W2 is **where**. / At 50 metres, DBSCAN finds 1,400 clusters, mostly tiny. / At 200, **one** cluster holds 51.1 percent of records. / Addresses are rounded to the block, so reports stack on single points. / The radius decides what a hotspot is, / and every setting ranks by **volume** again.

## 8. w2_loop

So the loop changes the **unit**. / [click] 938 districts, each described by its crime **mix**, with volume taken out. / [click] PCA and k-means see only that mix, / never a coordinate.

## 9. w2_k2

So, are there distinct kinds of places? / **No**: silhouette 0.24. / [click] Instead we get a **gradient**, from violence to property, / [click] and it's smooth on the map, Moran's I 0.73, / even though no model knew where a district is.

## 10. w2_demo

Live. [k to 4] With four types the silhouette drops to 0.16, / but the map stays in **patches**. / [k back to 3] At three, 67.7 percent of the six nearest neighbours share a type; / chance gives 37.4.

## 11. w3_k1

Hi, I'm Anish; / W3 is **what**. / Our classifier predicts the crime family from MO codes and context: / macro F1 0.85. / Too good. / Three blank-field flags **alone** reach accuracy 0.30, twice the majority class. / And 46 codes sit almost only in one family; / most just **name** it, like ATM theft with PIN. / It reads the **paperwork**.

## 12. w3_loop

So the loop takes out those 46, / two that say nothing, / and vehicle theft, whose MO field is blank by habit. / [click] 167 codes are left; / [click] we retrain, and test on the **same** records.

## 13. w3_k2

With all codes, macro F1 is 0.86. / [click] Cleaned, 0.67. / Most property crimes and simple assault keep their acts. / But sex-offence recall falls from 83 to 45 percent, / and assault grading and fraud **blur**: / the naming codes were doing that work.

## 14. w3_demo

Purity decides which codes count as naming the crime. / [purity 0.8] At 0.8, more go, and macro F1 is 0.62. / [purity 0.95] At 0.95, fewer go: 0.73. / Both far below 0.86. [purity 0.9]

## 15. close

In all three, the first model learned how records are made: / heaped dates, rounded addresses, blank fields. / Each loop changed the data to get past that. / Counts are reports, / and none of this predicts **crime**. / Thank you.

## 16. end

[end card, silent]
