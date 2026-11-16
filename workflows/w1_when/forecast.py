"""M1 / M2 for W1: daily forecasts, rolling-origin evaluation on 2023, and the 2024 counterfactual.

One model specification is chosen once (by AIC on the raw total, 2020-2022) and then applied
unchanged to every series, so differences between variants come from the data, not the model.
Model: dynamic harmonic regression on log(count) - day-of-week dummies, Fourier terms for the
year, a federal-holiday dummy - with ARIMA errors (SARIMAX). Only differenced error models are
compared, because AIC is not comparable across differencing orders; the KPSS test on the log
series is the reason to difference at all.
"""
import warnings
from collections import Counter

import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar
from scipy import stats
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.tsa.seasonal import STL
from statsmodels.tsa.statespace.sarimax import SARIMAX
from statsmodels.tsa.stattools import kpss

from shared.paths import SEED, TRANSITION_DATE
from workflows.w1_when.heaping import REF_DAYS

K_GRID = [1, 2, 3]
ORDER_GRID = {"(0,1,1)": ((0, 1, 1), "n"), "(1,1,1)": ((1, 1, 1), "n")}
YEAR_DAYS = 365.25
TIME_ZERO = pd.Timestamp("2020-01-01")  # Fourier phase is fixed to this date for every series

ORIGIN_START = "2023-01-01"
N_ORIGINS = 13
HORIZON = 28
TRAIN_START = "2020-01-01"

FIT_WARNINGS: Counter = Counter()  # warning messages raised while fitting, reported by build.py


# ---------- design matrix and model ----------

def exog(dates: pd.DatetimeIndex, k: int, day1_dummies: bool = False) -> pd.DataFrame:
    """Regressors: 6 day-of-week dummies (Monday = baseline), K Fourier pairs, holiday dummy."""
    x = pd.DataFrame(index=dates)
    for dow, name in enumerate(["tue", "wed", "thu", "fri", "sat", "sun"], start=1):
        x[f"dow_{name}"] = (dates.dayofweek == dow).astype(float)
    t = (dates - TIME_ZERO).days.to_numpy()
    for j in range(1, k + 1):
        x[f"sin{j}"] = np.sin(2 * np.pi * j * t / YEAR_DAYS)
        x[f"cos{j}"] = np.cos(2 * np.pi * j * t / YEAR_DAYS)
    holidays = USFederalHolidayCalendar().holidays(dates.min(), dates.max())
    x["holiday"] = dates.isin(holidays).astype(float)
    if day1_dummies:
        x["day1"] = (dates.day == 1).astype(float)
        x["jan1"] = ((dates.day == 1) & (dates.month == 1)).astype(float)
    return x


def fit_dhr(y: pd.Series, spec: dict, day1_dummies: bool = False):
    """Fit the DHR model to log(y); warnings are counted rather than silently dropped."""
    order, trend = ORDER_GRID[spec["order"]]
    model = SARIMAX(np.log(y.to_numpy()), exog=exog(y.index, spec["k"], day1_dummies).to_numpy(),
                    order=order, trend=trend)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        result = model.fit(disp=False, maxiter=200)
    for w in caught:
        FIT_WARNINGS[f"{w.category.__name__}: {str(w.message)[:80]}"] += 1
    return result


def forecast_dhr(result, dates: pd.DatetimeIndex, spec: dict, day1_dummies: bool = False) -> pd.DataFrame:
    """Forecast on the count scale.

    `forecast` is exp of the log-scale mean, i.e. the median count (used for point accuracy).
    `mean` is the lognormal mean exp(mu + se^2 / 2), used wherever expected values are added up.
    Bounds are exp of the 80% / 95% log-scale bounds.
    """
    fc = result.get_forecast(len(dates), exog=exog(dates, spec["k"], day1_dummies).to_numpy())
    mu, se = fc.predicted_mean, np.sqrt(fc.var_pred_mean)
    ci80, ci95 = fc.conf_int(alpha=0.20), fc.conf_int(alpha=0.05)
    return pd.DataFrame({"forecast": np.exp(mu), "mean": np.exp(mu + se ** 2 / 2),
                         "lo80": np.exp(ci80[:, 0]), "hi80": np.exp(ci80[:, 1]),
                         "lo95": np.exp(ci95[:, 0]), "hi95": np.exp(ci95[:, 1])}, index=dates)


def in_sample_residuals(result) -> np.ndarray:
    """One-step residuals, skipping the first observations used to initialise a differenced model."""
    return result.resid[result.loglikelihood_burn:]


def choose_spec(y: pd.Series) -> tuple[dict, pd.DataFrame]:
    """Pick K and the error order by AIC on one series; the choice is then frozen."""
    rows = []
    for k in K_GRID:
        for order in ORDER_GRID:
            result = fit_dhr(y, {"k": k, "order": order})
            rows.append({"k": k, "order": order, "aic": float(result.aic)})
    grid = pd.DataFrame(rows).sort_values("aic", ignore_index=True)
    return {"k": int(grid.loc[0, "k"]), "order": grid.loc[0, "order"]}, grid


def kpss_level(y: pd.Series) -> dict:
    """KPSS test of level stationarity on log(y); a small p-value argues for differencing.

    statsmodels reports p only inside [0.01, 0.10], so a p of 0.01 means "0.01 or less".
    """
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # the "p-value outside the table" InterpolationWarning
        statistic, p_value, lags, _ = kpss(np.log(y.to_numpy()), regression="c", nlags="auto")
    return {"statistic": float(statistic), "p_value": float(p_value), "lags": int(lags),
            "null": "log series is level stationary"}


# ---------- seasonal naive baseline ----------

def seasonal_naive(train: pd.Series, horizon: int) -> np.ndarray:
    """Each future day takes the value of the most recent observed day with the same weekday."""
    last_week = train.to_numpy()[-7:]
    return np.array([last_week[(h - 1) % 7] for h in range(1, horizon + 1)])


def seasonal_naive_forecast(train: pd.Series, dates: pd.DatetimeIndex) -> pd.DataFrame:
    """Seasonal naive with normal intervals: sd grows with the number of weeks ahead (Hyndman, fpp3)."""
    point = seasonal_naive(train, len(dates))
    sigma = float(np.std(train.diff(7).dropna().to_numpy(), ddof=1))
    weeks_ahead = np.floor(np.arange(len(dates)) / 7) + 1
    sd = sigma * np.sqrt(weeks_ahead)
    z80, z95 = stats.norm.ppf(0.90), stats.norm.ppf(0.975)
    return pd.DataFrame({"forecast": point, "mean": point, "lo80": point - z80 * sd, "hi80": point + z80 * sd,
                         "lo95": point - z95 * sd, "hi95": point + z95 * sd}, index=dates)


# ---------- rolling-origin evaluation ----------

def origins() -> list[pd.Timestamp]:
    """First forecast day of each fold: every 28 days from 1 Jan 2023 (13 folds, 364 days)."""
    return list(pd.date_range(ORIGIN_START, periods=N_ORIGINS, freq=f"{HORIZON}D"))


def rolling_forecasts(variant: str, target: pd.Series, model: str, spec: dict,
                      day1_dummies: bool = False) -> pd.DataFrame:
    """Refit at each origin on an expanding window from 2020-01-01, forecast the next 28 days."""
    folds = []
    for origin in origins():
        train = target[TRAIN_START:origin - pd.Timedelta(days=1)]
        dates = pd.date_range(origin, periods=HORIZON, freq="D")
        if model == "snaive":
            fc = seasonal_naive_forecast(train, dates)
        else:
            fc = forecast_dhr(fit_dhr(train, spec, day1_dummies), dates, spec, day1_dummies)
        folds.append(fc.assign(variant=variant, origin=origin, horizon=np.arange(1, HORIZON + 1),
                               actual=target.reindex(dates).to_numpy()))
    out = pd.concat(folds).rename_axis("date").reset_index()
    return out[["variant", "origin", "date", "horizon", "actual", "forecast", "lo80", "hi80", "lo95", "hi95"]]


def metrics(records: pd.DataFrame, raw: pd.Series) -> dict:
    """Accuracy, error concentration on the 1st, interval coverage for one variant's forecasts."""
    error = records["forecast"] - records["actual"]  # positive = over-forecast
    dom = records["date"].dt.day
    ref = dom.isin(REF_DAYS)
    raw_actual = raw.reindex(records["date"]).to_numpy()
    return {
        "mae": float(error.abs().mean()),
        "rmse": float(np.sqrt((error ** 2).mean())),
        "mape": float((error.abs() / records["actual"]).mean() * 100),
        "mae_ref_days_vs_raw": float(np.abs(records["forecast"].to_numpy() - raw_actual)[ref].mean()),
        "sq_error_share_day1": float((error[dom == 1] ** 2).sum() / (error ** 2).sum()),
        "coverage80": float(records["actual"].between(records["lo80"], records["hi80"]).mean()),
        "coverage95": float(records["actual"].between(records["lo95"], records["hi95"]).mean()),
        "width80": float((records["hi80"] - records["lo80"]).mean()),
        "width95": float((records["hi95"] - records["lo95"]).mean()),
    }


def signed_error_by_day(records: pd.DataFrame) -> pd.Series:
    """Mean of actual - forecast per day of month (positive = more reports than forecast)."""
    error = records["actual"] - records["forecast"]
    return error.groupby(records["date"].dt.day).mean()


def ljung_box_p(residuals: np.ndarray, lag: int = 14) -> float:
    """Ljung-Box p-value: small means the residuals still carry autocorrelation."""
    return float(acorr_ljungbox(residuals, lags=[lag], return_df=True)["lb_pvalue"].iloc[0])


def decompose(series: pd.Series) -> pd.DataFrame:
    """Robust STL on the count scale with a weekly period only.

    period=7, robust=True, trend=91 (a 13-week window, so the yearly movement stays in the trend)
    and seasonal=13. A 365-day seasonal part fitted to four years would memorise single dates,
    the 1sts above all, so there is none.
    """
    result = STL(series, period=7, robust=True, trend=91, seasonal=13).fit()
    return pd.DataFrame({"observed": result.observed, "trend": result.trend,
                         "seasonal_7": result.seasonal, "resid": result.resid})


# ---------- 2024 counterfactual ----------

YEAR_2024 = pd.date_range("2024-01-01", "2024-12-31", freq="D")
# Reliable records (filed within 7 days) dated up to 28 Feb were all filed by 6 Mar, the day
# before the transition, so this window is complete in the legacy file.
RELIABLE_WINDOW = pd.date_range("2024-01-01", "2024-02-28", freq="D")


def phi_reliable(reliable_total: pd.Series, spec: dict) -> dict:
    """Primary calibration: observed / expected reliable records, 1 Jan - 28 Feb 2024.

    The same spec is fitted to the reliable-only total series 2020-2023. Both sides are reliable
    records on the occurrence clock, so there is no maturity curve and no mixing of scales.
    """
    result = fit_dhr(reliable_total["2020-01-01":"2023-12-31"], spec)
    expected = float(forecast_dhr(result, RELIABLE_WINDOW, spec)["mean"].sum())
    observed = float(reliable_total.reindex(RELIABLE_WINDOW).sum())
    return {"window": [RELIABLE_WINDOW[0], RELIABLE_WINDOW[-1]], "observed": observed,
            "expected": expected, "phi": observed / expected}


def maturity(incidents: pd.DataFrame, first: pd.Timestamp, last: pd.Timestamp,
             cutoff: pd.Timestamp) -> pd.Series:
    """Per occurrence date in [first, last]: share of that day's records reported by the cut-off."""
    occ = incidents.loc[incidents["date_occ"].between(first, last)]
    return (occ["date_rptd"] <= cutoff).groupby(occ["date_occ"]).mean()


def maturity_for(dates: pd.DatetimeIndex, by_date: pd.Series) -> np.ndarray:
    """Map 2024 dates onto 2023 maturity by month-day; 29 Feb takes the mean of 28 Feb and 1 Mar."""
    by_md = {(d.month, d.day): v for d, v in by_date.items()}
    by_md[(2, 29)] = (by_md[(2, 28)] + by_md[(3, 1)]) / 2
    return np.array([by_md[(d.month, d.day)] for d in dates])


def phi_maturity(expected_daily: pd.Series, incidents: pd.DataFrame) -> dict:
    """Robustness check: records of 1 Jan - 5 Mar 2024 reported by 6 Mar (before the transition),
    against the expected daily count times the share of 2023 records reported by 6 Mar 2023.
    """
    cutoff = pd.Timestamp(TRANSITION_DATE) - pd.Timedelta(days=1)
    early = pd.date_range("2024-01-01", cutoff - pd.Timedelta(days=1), freq="D")
    occ = incidents["date_occ"].between(early[0], early[-1])
    observed = float((occ & (incidents["date_rptd"] <= cutoff)).sum())
    shift = pd.DateOffset(years=1)
    share = maturity(incidents, early[0] - shift, early[-1] - shift, cutoff - shift)
    expected = float((expected_daily.reindex(early).to_numpy() * maturity_for(early, share)).sum())
    return {"window": [early[0], early[-1]], "reported_by": cutoff, "observed": observed,
            "expected": expected, "phi": observed / expected}


def simulate_paths(result, dates: pd.DatetimeIndex, spec: dict, n_sims: int, seed: int = SEED) -> pd.DataFrame:
    """Simulated future daily counts (dates x paths), conditional on the fitted parameters."""
    sims = result.simulate(len(dates), anchor="end", repetitions=n_sims,
                           exog=exog(dates, spec["k"]).to_numpy(), rng=np.random.default_rng(seed))
    return pd.DataFrame(np.exp(np.asarray(sims).reshape(len(dates), n_sims)), index=dates)


def occurrence_counterfactual(adjusted: pd.Series, reliable_total: pd.Series, incidents: pd.DataFrame,
                              spec: dict, n_sims: int = 2000) -> dict:
    """Expected 2024 records on the occurrence clock, against what the legacy file holds.

    Scenario A: the model forecast. Scenario B: the forecast calibrated on the weeks before the
    transition (A times phi_reliable). Expected values are lognormal means, so they add up.
    The 95% bands on monthly and annual totals come from simulated paths of the fitted model;
    they hold the parameters fixed, so they understate the full uncertainty.
    """
    result = fit_dhr(adjusted["2020-01-01":"2023-12-31"], spec)
    fc = forecast_dhr(result, YEAR_2024, spec)
    calib = {"phi_reliable": phi_reliable(reliable_total, spec),
             "phi_maturity": phi_maturity(fc["mean"], incidents)}
    phi = calib["phi_reliable"]["phi"]
    daily = pd.DataFrame({"expected_a": fc["mean"], "expected_b": fc["mean"] * phi,
                          "lo95_a": fc["lo95"], "hi95_a": fc["hi95"],
                          "actual": adjusted.reindex(YEAR_2024).to_numpy()}, index=YEAR_2024)
    paths = simulate_paths(result, YEAR_2024, spec, n_sims)
    monthly_paths = paths.resample("MS").sum()
    monthly = daily[["expected_a", "expected_b", "actual"]].resample("MS").sum()
    monthly["days"] = daily["actual"].resample("MS").size()
    monthly["lo95_a"], monthly["hi95_a"] = monthly_paths.quantile(0.025, axis=1), monthly_paths.quantile(0.975, axis=1)
    monthly["lo95_b"], monthly["hi95_b"] = monthly["lo95_a"] * phi, monthly["hi95_a"] * phi
    monthly["coverage_a"] = monthly["actual"] / monthly["expected_a"]
    monthly["coverage_b"] = monthly["actual"] / monthly["expected_b"]
    band_a = np.percentile(paths.sum(axis=0), [2.5, 97.5])
    actual_total = float(daily["actual"].sum())
    totals = {}
    for name, scale in (("a", 1.0), ("b", phi)):
        expected = float(daily["expected_a"].sum()) * scale
        lo, hi = band_a * scale
        totals[name] = {"expected": expected, "expected_lo95": float(lo), "expected_hi95": float(hi),
                        "missing": expected - actual_total,
                        "missing_lo95": float(lo) - actual_total, "missing_hi95": float(hi) - actual_total}
    return {"calibration": calib, "actual_total": actual_total, "totals": totals,
            "simulated_annual_mean_a": float(paths.sum(axis=0).mean()), "daily": daily, "monthly": monthly}


# After the last bureau's switch (May 2024) and before the December drop caused by the extract
# ending: the window where the legacy file's remaining coverage is stable.
STABLE_START = "2024-06-01"
STABLE_END = "2024-11-30"


def report_clock(series: pd.Series, spec: dict, n_sims: int = 2000) -> dict:
    """Report-clock counterfactual for any daily series (total, a bureau or a crime family).

    Fit 2021-2023 (2020 lacks reports of 2019 crimes), forecast 2024 with lognormal means, and
    take the daily ratio actual / expected. Coverage in the stable window is sum actual / sum
    expected; its 95% band comes from simulated window sums with the parameters held fixed
    (actual is fixed, so the band is actual / the 97.5% and 2.5% simulated sums).
    """
    result = fit_dhr(series["2021-01-01":"2023-12-31"], spec)
    fc = forecast_dhr(result, YEAR_2024, spec)
    daily = pd.DataFrame({"expected": fc["mean"], "lo95": fc["lo95"], "hi95": fc["hi95"],
                          "actual": series.reindex(YEAR_2024).to_numpy()}, index=YEAR_2024)
    daily["ratio"] = daily["actual"] / daily["expected"]
    window = daily[STABLE_START:STABLE_END]
    sums = simulate_paths(result, YEAR_2024, spec, n_sims)[STABLE_START:STABLE_END].sum(axis=0)
    lo, hi = np.percentile(sums, [2.5, 97.5])
    actual, expected = float(window["actual"].sum()), float(window["expected"].sum())
    coverage = {"actual": actual, "expected": expected, "coverage": actual / expected,
                "lo95": actual / hi, "hi95": actual / lo}
    return {"daily": daily, "expected_total": float(daily["expected"].sum()),
            "actual_total": float(daily["actual"].sum()), "stable_coverage": coverage}
