# W1 When - method, decisions, inferences, viva

Owner: Lohith P (BT2024248). This is the worked example for W2 and W3.

## 1. Status and how to run

- Pipeline: `.venv/Scripts/python.exe run_all.py` (prepare, then `python -m workflows.w1_when.build`, about 3.5 minutes for W1). Writes `outputs/` and the 12 PNGs in `figures/`.
- Tests: `.venv/Scripts/python.exe -m unittest discover -s tests -v` (8 W1 unit tests on synthetic data plus the app smoke test) and `.venv/Scripts/python.exe tests/verify.py` (40 checks recomputed with plain pandas from the parquet). Both pass on 16 Nov 2026.
- App page: `.venv/Scripts/streamlit.exe run app/Home.py`, then "When". It reads the saved outputs and never refits a model. The live controls rerun only the de-heaping.
- Code, figures and this file were drafted by AI (Opus 5.5 implementing, Fable 5.2 advising). The owner has to verify every decision and number before this section counts as done.

Every number below is read from `outputs/results.json` (written as `r[...]`) or an output CSV. Numbers are rounded here; the files hold more digits.

## 2. The question, and the link to A1

Can daily reports be forecast, and what does the forecast say about the 2024 gap?

A1 looked at the series. Its Act I showed the dark first-of-month stripe in the calendar (A1 Fig 5 and 6), the long filing delay of identity theft (A1 Fig 7) and the coverage break after 7 Mar 2024 (A1 Fig 2). A1 described these by eye. A3 fits a model, lets the model show where it fails, and uses that failure to separate a recording habit from a real stream of reports. The model then measures the 2024 gap instead of only showing it.

## 3. The workflow as built

The steps and their names follow the report's W1 section and the unrolled diagram (Fig. 2, `w1_12_workflow.png`). Figure numbers are the report's; every figure is also on the When page of the app.

| Iteration | Step (as in the report) | What it is | Figure (report number, `figures/` file) |
|---|---|---|---|
| 1 | Data | Daily counts on the occurrence clock by crime family and delay bucket; daily counts on the report clock by family and bureau | - |
| 1 | Visualization: STL decomposition | Robust STL of the raw daily total with a weekly period only (trend, weekly, remainder; 1sts marked). The 1sts are the largest remainders | Fig. 3, `w1_01_decomposition.png` |
| 1 | Model M1: harmonic regression | Dynamic harmonic regression on log counts with ARIMA errors, rolling origin over 2023; seasonal-naive baseline | App only: `w1_02_forecast_2023.png` |
| 1 | Visualization of the model: error by day of month | Mean forecast error by day of month (the 1st holds 51% of squared error), then day ratios by reporting delay and by family, prompt against late | Figs. 4-6, `w1_03_error_by_day.png`, `w1_04_delay_gradient.png`, `w1_05_family_split.png` |
| 1 | Knowledge K1 | The excess on the 1st grows with filing delay, as default dates would; prompt identity-theft reports on days 1-3 are a separate pattern. The 1st mixes the two | - |
| Loop | Feedback loop: de-heap only the recalled dates | Reports filed more than 7 days late lose their heap on the 1st, the 15th and 1 January, spread back per family and month; prompt reports are untouched | - |
| 2 | Changed data | Adjusted daily series: 9,878 records (1.13% of 2020-2023) spread back; raw kept beside it | App only: `w1_06_profile_before_after.png`; `outputs/daily_series.csv` |
| 2 | Model M2: the same model on the changed series | The frozen specification refitted; 2024 expected on the occurrence and report clocks; changepoints | - |
| 2 | Visualization: error by day, before and after | M1 on raw, M2 on the adjusted series and the naive flatten, each against its own target | Fig. 7, `w1_08_error_before_after.png` |
| 2 | Visualization: 2024 against expected | 2024 actual over expected on both clocks with changepoint levels; each division against the same month of 2023 | Figs. 8-9, `w1_09_counterfactual.png`, `w1_10_rollout.png` |
| 2 | Knowledge K2 | Error on the 1st falls to the level of days 2-3 (share 0.51 to 0.20). An estimated 104,500 records of 2024 are missing from the file, phased by bureau, selective by family | - |

Also in the app, not in the report: the identity-theft share on days 1-3 over time (`w1_07_idtheft_stream.png`, the segment W3 links to) and 2024 coverage by family (`w1_11_coverage_by_family.png`, behind "selective by family").

The STL view has no yearly panel. A 365-day seasonal component fitted to four years would memorise single dates, the 1sts above all, and hide the very spike the view of the model needs. The yearly movement stays in the 13-week trend. M1 is not a SARIMA with a seasonal period 365; the year enters as Fourier terms, which is the standard way to handle a long period in daily data (Hyndman and Athanasopoulos, ch. 10 and 12).

## 4. Method, step by step

1. **Daily counts.** `tables.py:daily_counts` counts records per occurrence date x crime family x delay bucket (0, 1, 2-7, 8-30, 31-365, >365 days; right-closed bins in `tables.py:delay_bucket`) for 2020 to 2024 on a complete zero-filled grid. `tables.py:report_daily` does the same on the report date x family x bureau. Delay is `date_rptd - date_occ` in days (`shared/prepare.py:build_incidents`).
2. **Day ratios.** `heaping.py:delay_bucket_table` and `heaping.py:family_table` divide the mean count on a day of month by the mean over the reference days 4 to 28 without the 15th (`REF_DAYS`). 1 January is kept apart from other 1sts.
3. **Heaping index.** `heaping.py:heaping_index`: mean count on day d over the reference mean, a Whipple-style index (1 means no heap). 95% interval from 2,000 bootstrap resamples of whole calendar months, seed 732.
4. **Uniformity.** `heaping.py:uniformity_test`: chi-square of counts by day of month against exposure (how often each day number occurs), 30 degrees of freedom, effect size sqrt(chi2 / (n x 30)).
5. **De-heaping (the feedback loop).** `heaping.py:deheap` splits each family into reliable (filed within 7 days, passed through untouched) and recalled (filed later). `heaping.py:deheap_family`, per family, on the recalled counts:
   - expected 1st = reference mean of that month x s, where s = sum over the year of the mean of days 2 and 3 / sum of the reference mean (`ratio_by_year`). Same for the 15th with days 14 and 16.
   - heap = observed minus expected, floored at 0.
   - On 1 January the part above a typical 1st of that year (ratio of Feb to Dec 1sts to their reference) is the year heap, capped at the 1 Jan heap.
   - Month heap goes back over that month's days in proportion to their de-heaped counts; year heap over the year in proportion to the adjusted counts. Variants: `uniform` (equal shares) and `drop` (heap removed).
6. **Naive strawman.** `heaping.py:naive_flatten` sets every 1st of the total to its month's reference mean and spreads the difference over the month. It ignores delay and family.
7. **STL.** `forecast.py:decompose`: `STL(period=7, robust=True, trend=91, seasonal=13)` on counts, 2020 to 2023.
8. **Model.** `forecast.py:fit_dhr` fits `SARIMAX` to log(count) with regressors from `forecast.py:exog`: 6 day-of-week dummies (Monday baseline), K Fourier pairs with period 365.25 days and phase fixed at 1 Jan 2020, a US federal holiday dummy; variant c adds a day-1 and a 1-January dummy. No trend term.
9. **Specification.** `forecast.py:choose_spec` tries K in {1, 2, 3} and errors (0,1,1) or (1,1,1) on the raw total 2020 to 2022 and keeps the lowest AIC. `forecast.py:kpss_level` tests log(raw) for level stationarity.
10. **Rolling origin.** `forecast.py:rolling_forecasts`: 13 origins every 28 days from 1 Jan 2023; at each, refit on an expanding window from 1 Jan 2020 and forecast 28 days. Point forecast = exp of the log mean (the median). Baseline `forecast.py:seasonal_naive_forecast`: same weekday last week, normal intervals with sd from the 7-day differences x sqrt(weeks ahead).
11. **Metrics.** `forecast.py:metrics`: MAE, RMSE, MAPE against each variant's own target; `mae_ref_days_vs_raw` against the raw series on reference days only; share of squared error on day 1; 80% and 95% coverage and width. `forecast.py:ljung_box_p` at lag 14 on in-sample one-step residuals of a fit to 2020 to 2023. `forecast.py:signed_error_by_day`: mean of actual minus forecast per day of month.
12. **Occurrence-clock counterfactual.** `forecast.py:occurrence_counterfactual` fits the spec to the adjusted series 2020 to 2023 and forecasts 2024. Expected values are lognormal means exp(mu + se^2/2). Scenario a is the forecast, scenario b is a x phi_reliable. Bands: 2,000 simulated paths (`simulate_paths`, seed 732), parameters fixed.
13. **Calibration.** `forecast.py:phi_reliable`: the spec fitted to the reliable-only total; observed / expected reliable records, 1 Jan to 28 Feb 2024 (all filed by 6 Mar). `forecast.py:phi_maturity`, a check: records of 1 Jan to 5 Mar 2024 filed by 6 Mar, against expected x the share of 2023 records filed by 6 Mar 2023.
14. **Report clock.** `forecast.py:report_clock`: the spec fitted on 2021 to 2023 report dates, 2024 expected, daily ratio actual / expected, coverage in the stable window 1 Jun to 30 Nov 2024 with a band from simulated window sums. Run for the total, each bureau and each family (`build.py:gap_section`).
15. **Changepoints.** `changepoint.py:segment_mean`: exact dynamic programming over all splits into piecewise-constant means, least squares, at most 5 breaks, segments of at least 14 points (3 for the monthly identity-theft share). Number of breaks by BIC = n log(SSE/n) + (2k+1) log n. Run on the daily log ratio on each clock up to 30 Dec 2024 (the last date with records), on each bureau, and on the monthly identity-theft share.
16. **Rollout by division.** `tables.py:division_week_rollout` (model-free): week index (day of year - 1) // 7 on the report date; ratio = 2024 / 2023 reports in that week; first sustained week = first week below 0.75 with the next two also below. `build.py:division_rollout` gives its offset from the week holding the bureau's first break. `tables.py:division_month_ratio` is the monthly heatmap.

## 5. Decisions

| Decision | Value | Reason | Evidence | How it was tested |
|---|---|---|---|---|
| Reliable if filed within | 7 days | A prompt report corroborates its date; defaults need a forgotten day | 2-7 day bucket: days 1, 2, 3 at 1.30, 1.30, 1.27 (equal, no default signature); 8-30 days: 1.85, 1.40, 1.26 (`r["heaping"]["delay_bucket_ratios"]`) | Only 1, 7 and 30 are allowed (bucket edges, `tables.py:buckets_up_to`); the app reruns the transform at each. No full sensitivity run of the forecast at 1 or 30 days was made |
| Reference days | 4 to 28, not 15 | Never contains a heap day or the days 2-3 a start-of-month stream raises; 29-31 do not exist in every month | Days 2 and 3 are raised in prompt identity theft (`family_ratios.csv`) | verify.py recomputes the ratios on both the pilot's days 2-28 and on these days |
| Control days | 2 and 3 for the 1st; 14 and 16 for the 15th | Adjacent days share the month's real level but defaults do not fall there | Late reports: day 2 at 1.25 against day 1 at 8.97 (>365 days) | Unit test `test_start_of_month_stream_on_days_1_to_3_kept` plants a real 3-day stream and checks it survives |
| Factor s per family and year | ratio of control days to reference | A real start-of-month level differs by family and changes over time | s for identity theft is 1.20 (2020), 1.47, 3.37 (2022), 1.55 (2023) (`r["heaping"]["start_of_month_factor_s_day1"]`) | Range over families and years 0.75 to 3.37, median 1.06 |
| Redistribution | Proportional | Keeps the weekly and seasonal shape of the month | Day-1 index proportional 1.171, uniform 1.168 | Uniform and drop variants built every run; drop is forecast variant e |
| Year heap on 1 Jan | Separate, spread over the year | A forgotten year defaults to 1 Jan, not to the 1st of a month | 1 Jan, >365 days: 55.7 x reference | `year_heap_capped_cases` = 0; unit test on yearly totals |
| s not clipped at 1 | Allowed below 1 | Clipping would assume the 1st is never below an average day | min s 0.75 | The heap itself is floored at 0, so no day gains records |
| Log scale | Model log(count) | Weekly and yearly effects are multiplicative; intervals stay positive | - | Back-transform: median for accuracy, lognormal mean when summing |
| Differencing | d = 1 | KPSS rejects level stationarity | statistic 4.07, p 0.01 or less (`r["forecast"]["kpss_log_raw_2020_2022"]`) | AIC only compares models with the same d |
| K and error order | K = 1, (1,1,1), frozen | Chosen once so variant differences come from the data | AIC -1863.2 against -1861.9 for K = 3 (`spec_grid`) | Same spec for all six variants, the counterfactuals and the report clock |
| Selection window | Raw total 2020-2022 | Keeps 2023, the test year, out of the choice | - | - |
| Rolling origin | 13 folds x 28 days in 2023, expanding window | Respects time order; 28 days covers every day of month once per fold | 364 test days | Same folds for every variant |
| Fair metric | MAE on reference days against raw | Each variant has its own target; one with the 1st smoothed is easier to hit | Overall MAE ranks f and c first; ref-day MAE puts all DHR variants within 1.2 | `r["forecast"]["fair_comparison"]` |
| Summing expected values | Lognormal mean | exp of the log mean is a median; medians do not add | simulated annual mean 230,664 against analytic 230,688 (scenario a) | Two routes agree to 0.01% |
| Report clock trained from | 2021 | Reports of 2019 crimes are not in the file, so early 2020 is short | - | - |
| Calibration windows | 1 Jan-28 Feb (reliable); 1 Jan-5 Mar filed by 6 Mar (maturity) | Both complete before 7 Mar | phi 1.006 and 1.016 | Scenario b uses phi_reliable; phi_maturity is the check |
| Changepoints | Exact least squares, BIC, max 5, min 14 days | No search heuristic; BIC penalises extra breaks | BIC tables in `r["changepoints"]` | Unit test `test_recovers_planted_break` |
| Stable window | 1 Jun-30 Nov 2024 | After the last bureau's switch (May), before the December drop as the extract ends | Report-clock level 0.418 from 14 May to 16 Dec | - |
| STL | period 7, robust, trend 91, seasonal 13 | Robust so the 1sts do not bend the trend; 13 weeks keeps the yearly swing in the trend | - | - |

## 6. Results, with where to find them

**Pilot and data.** Day 1 averages 859.1 reports against 592.2 on days 2 to 28 (`r["pilot_check"]`). 877,327 core records. Annual totals raw = adjusted for every year (`r["annual_totals"]`).

**Delay gradient** (`r["heaping"]["delay_bucket_ratios"]`, ratio to reference days):

| Delay | 1st (not Jan) | 1 Jan | 2nd | 3rd | 15th |
|---|---|---|---|---|---|
| same day | 1.10 | 1.11 | 1.11 | 1.09 | 1.00 |
| 1 day | 1.14 | 0.92 | 1.10 | 1.08 | 1.01 |
| 2-7 days | 1.30 | 1.54 | 1.30 | 1.27 | 1.04 |
| 8-30 days | 1.85 | 1.79 | 1.40 | 1.26 | 1.13 |
| 31-365 days | 5.26 | 8.16 | 1.36 | 1.29 | 1.65 |
| over a year | 8.97 | 55.71 | 1.25 | 1.11 | 1.75 |

**By family** (`family_ratios.csv`): prompt identity theft 4.72, 5.21, 4.09 on days 1, 2, 3; every other family's prompt 1st is between 0.98 and 1.14. Late reports: 1st from 2.07 (other theft) to 13.34 (sex offences). **Prompt identity theft by year** (filed within a day, `r["heaping"]["idtheft_delay_le1_by_year"]`): days 1-3 at 0.90/0.90/1.07 in 2020, 1.83/1.65/1.62 in 2021, 9.48/10.69/7.77 in 2022, 5.43/7.11/5.38 in 2023.

**Heaping index, day 1** (`r["heaping"]["heaping_index"]`): raw 1.470 [1.415, 1.531], adjusted 1.171 [1.122, 1.220], uniform 1.168, naive 0.985. Day 15: raw 1.053 [1.036, 1.072], adjusted 1.001. **Uniformity effect size**: raw 0.0162, adjusted 0.0089, naive 0.0074 (p = 0 everywhere at n = 877,327).

**Moved** (`r["heaping"]["heap_moved_core"]`): 7,505 month heap on the 1st, 925 year heap on 1 Jan, 1,448 on the 15th; 9,878 records, 1.13% of core. By family (`heap_ledger.csv`, summed over 2020-2023): identity theft 3,106, sex offences 1,907, other theft 1,005, the rest under 1,000 each. In 2023 the transform moves 0.81% of records (`records_moved_share_2023`). **Naive** (`naive_vs_ours`): moves 13,183 net from the 1sts; of the 4,326 prompt identity-theft records dated on a 1st it would remove 3,409; ours removes 0.

**Forecast** (`metrics.csv`, `r["forecast"]["metrics"]`):

| Variant | MAE | Ref-day MAE vs raw | Day-1 share of sq. error | Cov. 80 / 95 | Width 95 | Ljung-Box p |
|---|---|---|---|---|---|---|
| a seasonal naive, raw | 56.4 | 43.05 | 0.38 | 0.96 / 0.98 | 666 | 0.000 |
| b DHR raw (M1) | 39.1 | 28.41 | 0.51 | 0.94 / 0.96 | 286 | 0.0004 |
| c DHR raw + day-1 dummies | 33.2 | 27.92 | 0.10 | 0.92 / 0.98 | 225 | 0.63 |
| d DHR adjusted (M2) | 34.6 | 28.99 | 0.20 | 0.92 / 0.98 | 237 | 0.52 |
| e DHR adjusted, heap dropped | 34.4 | 28.07 | 0.20 | 0.92 / 0.98 | 234 | 0.46 |
| f DHR naive flatten | 32.3 | 29.10 | 0.01 | 0.92 / 0.99 | 219 | 0.015 |

**Mean miss by day** (`signed_error_by_day.csv`, actual minus forecast, own target): M1 245, 96, 73 on days 1, 2, 3; M2 108, 102, 77; dummies 8, 103, 79; naive -12, 104, 81.

**2024, occurrence clock** (`r["counterfactual_2024"]["occurrence_clock"]`): phi_reliable 1.006 (31,694 observed, 31,502 expected), phi_maturity 1.016. Legacy file holds 127,567. Scenario a expects 230,688 [206,062, 256,682], missing 103,121 [78,495, 129,115]. Scenario b expects 232,093 [207,317, 258,245], missing 104,526 [79,750, 130,678]. Monthly coverage_b (`counterfactual_monthly.csv`): Jan 0.98, Feb 0.97, Mar 0.84, Apr 0.69, May 0.48, Jun to Nov 0.38 to 0.43, Dec 0.24.

**2024, report clock** (`r["counterfactual_2024"]["report_clock"]`): 232,297 expected against 134,104 reports filed in 2024. Stable-window coverage 0.42 [0.36, 0.50].

**Breaks** (`r["changepoints"]`): occurrence clock 8 Mar, 30 Mar, 12 May, 13 Oct, 16 Dec, levels 0.97, 0.80, 0.67, 0.42, 0.37, 0.13. Report clock 7 Mar, 2 Apr, 14 May, 17 Dec, levels 1.02, 0.85, 0.69, 0.42, 0.19. Note: BIC picks the maximum of 5 breaks on the occurrence clock.

**By bureau** (`r["rollout_by_bureau"]`, first break, level before to after): Central 8 Mar, 1.00 to 0.45; West 2 Apr, 1.00 to 0.49; South 7 May, 0.97 to 0.36; Valley 14 May, 0.97 to 0.40.

**By division** (`r["rollout_by_division"]`, first sustained week start, weeks after the bureau's break week): Central: Hollenbeck, Northeast, Rampart 4 Mar (0); Central, Newton 11 Mar (+1). West: all five 1 Apr (0). South: all four 6 May (0). Valley: Foothill, Mission, N Hollywood, Topanga, Van Nuys, West Valley 13 May (0); Devonshire 20 May (+1).

**By family** (`r["coverage_by_family"]`, Jun-Nov 2024, report clock, with 95% band): simple assault 0.02 [0.02, 0.03], burglary 0.04 [0.03, 0.05], assault/robbery/homicide 0.04 [0.04, 0.05], sex offences 0.10 [0.06, 0.18], other 0.41, vandalism 0.42, identity theft 0.49 [0.30, 0.86], other theft 0.70, theft from vehicle 0.75, vehicle theft 0.83 [0.63, 1.11]. Model-free Jun-Nov 2024 / 2023 report ratios (verify.py): 0.02, 0.04, 0.05, 0.10, 0.45, 0.43, 0.46, 0.74, 0.70, 0.83 in the same order.

**Identity-theft share on days 1-3** (`r["changepoints"]["idtheft_days_1_3_share"]`, prompt records, monthly): 0.11 to Oct 2021, 0.31 Nov 2021 to Jan 2022, 0.49 Feb 2022 to Mar 2023, 0.27 Apr to Dec 2023. Uniform dates would give about 0.10.

## 7. Inferences

**K1. The 1st is two things.** M1's largest errors are on the 1st: it holds 51% of the squared error and the mean day-1 miss is 245 reports against 6 on day 4. Split by delay, the excess is two different mechanisms.
- In late reports the 1st stands alone and grows with delay: 1.85 at 8-30 days, 5.26 at 31-365 days, 8.97 beyond a year, and 55.7 on 1 Jan beyond a year. Days 2 and 3 stay at 1.1 to 1.4. This is a default date written when the day is not remembered.
- In prompt reports days 1, 2 and 3 rise together. It is almost entirely identity theft and fraud (4.72, 5.21, 4.09; other families near 1), strongest in 2022 and 2023 and already visible in 2021. A prompt report corroborates its date, so this is a real stream of reports.
- The 2-7 day bucket has days 1, 2, 3 raised equally (1.30, 1.30, 1.27). That is why the cut is at 7 days: below it there is no default signature.
- A single "flatten the 1st" fix treats both as one thing.

**K2. What the transformation did, and did not do.**
- Moved: 9,878 records (1.13% of core), a third of them identity theft and a fifth sex offences. Annual totals are unchanged by construction.
- A naive flatten moves a net 13,183 from 1sts. Separately, prompt identity-theft reports on 1sts exceed their reference-day baseline by about 3,409, an excess the flatten would remove; ours leaves all 4,326 of them on their dates.
- **De-heaping does not improve accuracy on ordinary days.** On reference days against raw, every DHR variant is within about one report a day (27.9 to 29.1), and M2 (28.99) is marginally worse than M1 (28.41). Overall MAE falls from 39.1 to 34.6, but two variants score better still: the naive flatten (32.3), whose own target has the 1st smoothed and is easier to hit, and the dummy variant (33.2), which fits the 1st directly. Overall MAE therefore rewards whatever hides the 1st. That is why the fair comparison exists.
- What changes is where the error sits and what the residuals look like. Day-1 share of squared error 0.51 to 0.20. Mean day-1 miss 245 to 108, the level of days 2 and 3 (102, 77). Ljung-Box p 0.0004 to 0.52. 95% width 286 to 237. The remaining start-of-month error is a three-day bump of similar size on days 1 to 3: the real stream. The dummy variant removes day 1 but leaves days 2 and 3 (103, 79); the naive flatten pushes day 1 slightly negative (-12).
- Intervals over-cover in 2023 (M1 0.94 and 0.96 against 0.80 and 0.95), so they are conservative.
- The value is knowledge about the data: how many records carry a default date, in which families, and that part of the spike is real. And a series that is right for every other view. It is not a better forecast.
- Identity-theft stream: the share on days 1-3 rises in Nov 2021 and Feb 2022, peaks at 0.49, and falls in Apr 2023. Outside context (section 10) is consistent with it and not proven by this data.
- **2024.** Early 2024 matches the model (phi 1.006 and 1.016), which makes the counterfactual believable. The legacy file is missing about 104,500 records on the occurrence clock (scenario b, band 79,750 to 130,678). "Missing" means not in this legacy file, most plausibly recorded in the new system; it is not a fall in crime. The occurrence clock also undercounts late 2024 because late reports are not in yet (level 0.37 from 13 Oct). The report clock has no such problem and gives a similar level (0.42). December falls because the extract ends.
- **Phased.** First breaks Central 8 Mar, West 2 Apr, South 7 May, Valley 14 May. By division, Central and Valley each take two weeks (Central and Newton, Devonshire a week after the rest); West and South switch in one week. The dataset page documents the 7 Mar 2024 adoption of the new system; the bureau-by-bureau order is our inference from the data.
- **Selective.** In Jun-Nov 2024 the file holds 2 to 10% of expected violent and burglary reports and 70 to 83% of other theft, theft from vehicle and vehicle theft. 2024 after March is not a sample of 2023-style reporting, so no 2024 comparison of crime mix is valid.

## 8. Limits and what is not claimed

- Counts are reports, not crime or risk. The forecast is a counterfactual for measuring missing coverage, not a policing tool.
- The 7-day rule is a judgement on bucket edges. Only the transform (not the forecast) was rerun at 1 and 30 days, in the app.
- The factor s is retrospective: a 2023 origin sees a factor estimated with later 2023 months. It touches 0.81% of 2023 inputs and never the raw targets of the fair comparison.
- Bands hold model parameters fixed, so they understate the uncertainty of the missing count. The calibration factor is a point estimate.
- BIC chose the maximum of 5 breaks on the occurrence clock and for the identity-theft share; with a higher cap it might choose more. The first break, the one the inference uses, is stable.
- The identity-theft share series runs through 2024, where the file is incomplete; its 2024 segments are not interpreted.
- The rollout uses a 0.75 threshold and 3 sustained weeks; other choices could move a division by a week.
- Nothing below reporting-district level; nothing about victims.

## 9. Viva question bank

1. **Point to the feedback loop.** The magenta edge labelled Feedback loop, from K1 to the changed data, in Fig. 2 (`w1_12_workflow.png`). It was triggered by the error-by-day view (Fig. 4), and the delay gradient and family split (Figs. 5 and 6) showed why. The inference was that the 1st mixes a default date with a real stream.
2. **Why is it a significant transformation, not a parameter change?** It changes the data: 9,878 records move to other days, per family and month, using information (delay) the model never saw. Every later view uses the new series.
3. **What would be wrong if you stopped after iteration 1?** You would read the 1st as a crime peak, or delete it as noise and lose the identity-theft stream. The family day profiles and the residual checks would be wrong.
4. **Why this model, and what is the baseline?** Seasonal naive is the baseline (MAE 56.4). The DHR handles the weekly cycle with dummies and the long yearly period with one Fourier pair, which SARIMA cannot do well at period 365. It cuts MAE to 39.1.
5. **Why not just add a day-1 dummy?** For the forecast alone it is as good (ref-day MAE 27.9, the best). But it cannot fix the family series or any other view, it treats two mechanisms as one, and it leaves days 2 and 3 under-forecast (103, 79).
6. **Did de-heaping improve the forecast?** Not on ordinary days: M2 is 28.99 against 28.41 on reference days. It moved the error off the 1st (0.51 to 0.20 share), removed the residual autocorrelation M1 had (Ljung-Box p 0.0004 to 0.52) and narrowed the intervals.
7. **How do you know the prompt identity-theft stream is real?** A prompt filing corroborates the date. It is three days, not one; one family; specific years. Late defaults pile on day 1 alone. Outside the data, Los Angeles County loads cash benefits over the first three days of the month, which fits. It is still an inference; the data cannot say what the reports are about.
8. **Why 7 days? What if it were 3 or 14?** 2-7 days shows days 1-3 equal, 8-30 days shows day 1 alone. 3 and 14 are not bucket edges here, so they were not tested. 1 and 30 can be set in the app; no forecast sensitivity run was made.
9. **Is the control-day method biased when days 2 and 3 are raised?** That is what s handles: the expected 1st is the reference times s, the control-day ratio of that family and year. For identity theft in 2022 s = 3.37, so a 1st up to 3.37 x reference is kept as real.
10. **Why are the intervals too wide?** Coverage is above nominal (M1 0.94 and 0.96 for 80% and 95%), so they are conservative. We did not test the cause. One candidate is that the error variance is estimated on a window that includes the 2020 disruption; that is a hypothesis, not a finding.
11. **Why difference?** KPSS rejects level stationarity of log counts (4.07, p 0.01 or less). The level drifts with the 2020 dip and the 2022 rise.
12. **Why log?** Weekly and yearly effects scale with the level; logs make them additive and keep intervals positive. Back on the count scale we use the median for accuracy and the lognormal mean for sums.
13. **Why choose by AIC on raw, then freeze?** One spec for all variants means differences come from the data. Raw 2020-2022 keeps both the test year and the transformed series out of the choice.
14. **Why train the report clock from 2021?** Reports filed in early 2020 about 2019 crimes are not in this file, so the 2020 report series starts short.
15. **How can a forecast measure missing data?** It says what a normal year would hold. The calibration shows early 2024 matched it (phi near 1), so the shortfall after March is the file losing coverage, not the model drifting.
16. **What does the band on the missing count include?** Day-to-day noise of the fitted model over 2,000 paths. Not parameter uncertainty, not the uncertainty of phi. It is too narrow.
17. **Why BIC for the number of breaks?** It trades fit against the number of segments; least squares alone always prefers more breaks. Here it hit the cap of 5 twice, which I report.
18. **Why weekly for the divisions, not monthly?** The Valley switch falls in the week of 13 May, so May mixes days before and after. Monthly, two divisions looked a month late; weekly, every division is in its bureau's break week or the next.
19. **Is the 2024 gap a fall in crime?** No. It is records not in the legacy file. Theft families are mostly present and violent ones almost absent, which a real fall would not do.
20. **What can this data not tell you?** Why reports are filed, whether the identity-theft stream is EBT theft, anything about incidence or risk, anything below reporting district, or what the new system holds.

## 10. Outside context and sources

- LAPD dataset page, data.lacity.org `2nrs-mtv8`, "Crime Data from 2020 to 2024" (fetched 16 Nov 2026). It says that on 7 March 2024 LAPD adopted a new Records Management System to comply with the FBI's NIBRS mandate, that the legacy system is no longer active and the dataset is no longer updated, and that NIBRS datasets were introduced in October 2024. It does not describe a phased rollout.
- Kuang, J., "Thieves drain millions off CalFresh and CalWORKs recipients' cards, families wait and taxpayers pay", CalMatters, 30 Jan 2023 (fetched 16 Nov 2026). It says: theft often occurs minutes after benefits are transferred to the cards; CalWORKs theft rose from under $100,000 a month in mid-2021 to over $4 million a month by fall 2022; California began reimbursing stolen CalFresh benefits in November 2021; cash-aid recipients had to file a police report before a theft claim, and a late-January 2023 policy removed that requirement. It does not say on which days benefits load. Our breaks (Nov 2021, Feb 2022 up; Apr 2023 down) are consistent with this context and are not proven by it.
- County of Los Angeles Department of Public Social Services, ePolicy 44-302.1 "Electronic Benefit Transfer" (fetched 16 Nov 2026, https://my.dpss.lacounty.gov/public/en/home/epolicy/program/calworks/payments/electronic-benefit-transfer.html). It says: "Cash benefits are staggered over the first three days of the month. The stagger date is based on the last digit of the participant's case number." This matches the shape of the stream (days 1, 2 and 3 raised together, not the 1st alone). It is the current policy page; whether the same schedule applied in 2021 to 2023 is to be checked by the owner. The data holds no field that says a report concerns benefit theft, so the link stays context, not a finding.
- Keim et al. 2008, visual analytics process (the diamond). Cleveland et al. 1990, STL. Hyndman and Athanasopoulos, Forecasting: Principles and Practice, 3rd ed. (dynamic harmonic regression, rolling origin, seasonal naive intervals). Bai and Perron 1998 (least-squares multiple breaks; the code uses exact dynamic programming with a BIC choice, without their sup-F tests). Whipple's index (Shryock and Siegel) for age heaping, adapted here to day of month. Kwiatkowski et al. 1992 (KPSS). Ljung and Box 1978.
