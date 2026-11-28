# Script with numbers as printed (for check_numbers.py)

## 1. title

On the **first** of the month, our forecast of daily reports misses by 245; / on the fourth, by 6. / What did it learn? / How the **form** was filled in. / We're team LatentX.

## 2. diamond

Our data: LAPD reports, 2020 to 2023. / A report is **not** a crime. / [click] Each workflow goes round the class diamond, / [click] a **feedback loop** changes the data, / [click] and we go **again**.

## 3. w1_first

I'm Lohith. / W1: can daily reports be **forecast**? / Without trend and weekly cycle, / the biggest spikes fall on the **first**.

## 4. w1_k1

Our model puts 51 percent of its squared error on the **first**. / [click] Filed the same day, the first is 1.1 times a normal day; / a year late, 8.97 times: / what a **default date** would do. / Prompt identity theft on days one to three is a **separate** stream. [click]

## 5. w1_loop

[click] The loop spreads back **only** reports filed over 7 days late, / about 1 percent. / [click] Refitted, the first's share of the error falls from 51 to **20** percent.

## 6. w1_k2

This model then forecasts 2024. / From 7 March the file falls short, bureau by bureau, / by an **estimated** 104,500 records, / with almost no assault or burglary from June: / knowledge about the **file**, not crime.

## 7. w1_demo

Live in our app: / at seven days, the day-1 index falls from 1.47 to 1.17. / [click 1 day] One day, / [click 30 days] thirty: / it barely moves. / [click 7 days] The orange naive flatten would push the first **below** normal.

## 8. w2_first

I'm Sri Charan. / W2: beyond busy and quiet, are there **kinds** of places? / Reports pile up **unevenly**, / so we ran DBSCAN at 18 settings.

## 9. w2_k1

At 50 metres DBSCAN finds 1,400 clusters, mostly **tiny**. / At 200, **one** cluster holds 51.1 percent of records. / Rounded addresses stack reports on single points. / K1: the **radius** decides what a hotspot is, / and every setting ranks places by **volume** again.

## 10. w2_loop

So the loop changes the **unit**: / [click] 938 districts, each as its crime **mix**, volume taken out. / [click] PCA and k-means see only the mix, / no coordinates.

## 11. w2_k2

So, kinds of places? / **No**: silhouette 0.24. / [click] Instead, a **gradient** from violence to property, / [click] smooth on the map: Moran's I 0.73, / though no model saw a coordinate.

## 12. w2_demo

Live. [k to 4] With four types the silhouette drops to 0.16, / but the map stays in **patches**. / [k back to 3] At three, 67.7 percent of the six nearest neighbours share a type; / chance gives 37.4.

## 13. w3_first

I'm Anish. / W3: do the MO codes, how a crime was done, / say more than the crime code? / A1 already showed victim sex **blank** for 95.6 percent of vehicle thefts.

## 14. w3_k1

Our classifier: macro F1 0.85. / Suspiciously high. / Three blank flags **alone** reach accuracy 0.30, twice the majority class. / And 46 codes sit almost only in one family; / most just **name** it, like ATM theft with PIN. / K1: it reads the **paperwork**.

## 15. w3_loop

So the loop removes those 46 codes, two generic ones and vehicle theft. / [click] 167 codes are left; / [click] we retrain, and test on the **same** records.

## 16. w3_k2

All codes: macro F1 0.86. / [click] Cleaned: 0.67. / Most property crimes keep their acts; / sex offences fall from 83 to 45 percent. / K2: without the naming codes, assault grading, sex offences and fraud **blur**.

## 17. w3_demo

Purity decides which codes count as naming the crime. / [purity 0.8] At 0.8, more go, and macro F1 is 0.62. / [purity 0.95] At 0.95, fewer go: 0.73. / Both far below 0.86. [purity 0.9]

## 18. close

In all three, the first model learned how records are made: / heaped dates, rounded addresses, blank fields. / Each loop changed the data to get past it, / leaving knowledge about the data. / Counts are reports; / none of this predicts **crime**.

## 19. end

[end card, silent]
