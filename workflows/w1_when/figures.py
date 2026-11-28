"""W1 figures: one function per question, used by both the app and the PNG export.

Every function takes plain tables (from workflows/w1_when/data.py) and returns a plotly figure
with no title; the report caption or the app heading names it.
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from shared import style
from shared.paths import TRANSITION_DATE
from shared.style import ADJUSTED, BAND, HIGHLIGHT, INK_SECONDARY, MODEL, MUTED, NAIVE, RAW
from shared.workflow_diagram import save as save_diagram, workflow_figure
from workflows.w1_when import heaping
from workflows.w1_when.forecast import HORIZON

W1_ITERATIONS = [
    [("data", "Daily report counts 2020-2023 by occurrence date, reporting delay and crime family"),
     ("view", "STL decomposition: the 1sts of the month are the largest remainders"),
     ("model", "Harmonic regression with ARIMA errors, rolling test over 2023"),
     ("view", "Error by day of month (the 1st holds 51% of squared error), split by delay and family"),
     ("knowledge", "The 1st's excess grows with filing delay, as default dates would; prompt identity theft on days 1-3 is a separate pattern")],
    [("data", "Daily counts de-heaped for late reports only: a count of 9,878 records (1.13%) spread back"),
     ("model", "Same model refitted; 2024 forecast against actual; changepoints"),
     ("view", "Error by day before and after; 2024 actual against the forecast; divisions against 2023"),
     ("knowledge", "Error on the 1st falls to the level of days 2-3. An estimated 104,500 records of 2024 "
                   "are missing from the file, phased by bureau, selective by family")],
]

SHORT_FAMILY = {"Aggravated assault, robbery & homicide": "Assault, robbery, homicide"}
BUCKET_LABELS = {"0": "same day", "1": "1 day", "2-7": "2-7 days", "8-30": "8-30 days",
                 "31-365": "31-365 days", ">365": "over a year"}
TRANSITION = pd.Timestamp(TRANSITION_DATE)


def _reference_line(fig: go.Figure, y: float = 1.0, **where) -> None:
    fig.add_hline(y=y, line={"color": MUTED, "width": 1, "dash": "dot"}, **where)


def _transition_line(fig: go.Figure, label: bool = True, **where) -> None:
    """Vertical line at the records-system change, drawn as a shape (safe on date axes)."""
    fig.add_vline(x=TRANSITION, line={"color": HIGHLIGHT, "width": 1.5, "dash": "dash"}, **where)
    if label:
        fig.add_annotation(x=TRANSITION, y=1, yref="y domain", text="7 Mar: new records system",
                           showarrow=False, xanchor="left", yanchor="top", xshift=4,
                           font={"size": 15, "color": HIGHLIGHT}, **where)


def _end_label(fig: go.Figure, x, y: float, text: str, colour: str, row: int) -> None:
    """Name a line at its right end, so the reader does not need a legend."""
    fig.add_annotation(x=x, y=y, text=text, showarrow=False, xanchor="left", xshift=6,
                       font={"size": 14, "color": colour}, row=row, col=1)


def _steps(segments: list[dict]) -> tuple[list, list]:
    xs, ys = [], []
    for seg in segments:
        xs += [pd.Timestamp(seg["start"]), pd.Timestamp(seg["end"]) + pd.Timedelta(days=1), None]
        ys += [seg["level"], seg["level"], None]
    return xs, ys


def fig_decomposition(decomp: pd.DataFrame) -> go.Figure:
    """Raw daily total 2020-2023 split by robust weekly STL into trend, weekly part and remainder."""
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.05, row_heights=[0.42, 0.22, 0.36])
    x = decomp.index
    fig.add_trace(go.Scatter(x=x, y=decomp["observed"], name="Daily reports", line={"color": RAW, "width": 0.8}),
                  row=1, col=1)
    fig.add_trace(go.Scatter(x=x, y=decomp["trend"], name="Trend (13-week window)",
                             line={"color": INK_SECONDARY, "width": 2}), row=1, col=1)
    fig.add_trace(go.Scatter(x=x, y=decomp["seasonal_7"], name="Weekly", showlegend=False,
                             line={"color": RAW, "width": 0.8}), row=2, col=1)
    fig.add_trace(go.Scatter(x=x, y=decomp["resid"], name="Remainder", showlegend=False,
                             line={"color": RAW, "width": 0.8}), row=3, col=1)
    first = decomp[decomp.index.day == 1]
    fig.add_trace(go.Scatter(x=first.index, y=first["resid"], mode="markers", name="1st of the month",
                             marker={"color": HIGHLIGHT, "size": 7}), row=3, col=1)
    titles = ["Reports per day", "Weekly<br>(per day)", "Remainder<br>(per day)"]
    for row, text in enumerate(titles, start=1):
        fig.update_yaxes(title_text=text, row=row, col=1, title_font={"size": 15})
    fig.update_xaxes(title_text="Occurrence date", row=3, col=1)
    fig.update_layout(height=700, legend={"y": 1.01})
    return fig


def fig_family_series(series: pd.Series, family: str) -> go.Figure:
    """One family's raw daily reports with a rolling mean and the 1sts marked (app view)."""
    s = series["2020-01-01":"2023-12-31"]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=s.index, y=s, name="Daily reports", line={"color": RAW, "width": 0.8}))
    fig.add_trace(go.Scatter(x=s.index, y=s.rolling(HORIZON, center=True).mean(), name=f"{HORIZON}-day mean",
                             line={"color": INK_SECONDARY, "width": 2}))
    first = s[s.index.day == 1]
    fig.add_trace(go.Scatter(x=first.index, y=first, mode="markers", name="1st of the month",
                             marker={"color": HIGHLIGHT, "size": 7}))
    fig.update_yaxes(title_text=f"{family}: reports per day", rangemode="tozero")
    fig.update_xaxes(title_text="Occurrence date")
    return fig


def fig_forecast_2023(records: pd.DataFrame) -> go.Figure:
    """M1 rolling 28-day forecasts over 2023 against actual, with the 95% band."""
    r = records.sort_values("date")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=pd.concat([r["date"], r["date"][::-1]]),
                             y=pd.concat([r["hi95"], r["lo95"][::-1]]), fill="toself", fillcolor=BAND,
                             line={"width": 0}, name="95% interval", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=r["date"], y=r["actual"], name="Actual (raw)", line={"color": RAW, "width": 1.2}))
    fig.add_trace(go.Scatter(x=r["date"], y=r["forecast"], name="M1 forecast (28 days ahead, refit every 28 days)",
                             line={"color": MODEL, "width": 2}))
    first = r[r["date"].dt.day == 1]
    fig.add_trace(go.Scatter(x=first["date"], y=first["actual"], mode="markers", name="1st of the month",
                             marker={"color": HIGHLIGHT, "size": 9}))
    fig.update_yaxes(title_text="Reports per day")
    fig.update_xaxes(title_text="Occurrence date, 2023")
    return fig


def fig_error_by_day(by_day: pd.Series, day1_share: float) -> go.Figure:
    """M1 mean error (actual minus forecast) by day of month."""
    colours = [HIGHLIGHT if d == 1 else RAW for d in by_day.index]
    fig = go.Figure(go.Bar(x=by_day.index, y=by_day.to_numpy(), marker={"color": colours},
                           name="Mean error", showlegend=False))
    fig.add_hline(y=0, line={"color": INK_SECONDARY, "width": 1})
    fig.add_annotation(x=1, y=float(by_day.loc[1]), text=f"1st: {day1_share:.0%} of all squared error",
                       showarrow=True, arrowhead=0, ax=60, ay=10, xanchor="left",
                       font={"size": 15, "color": HIGHLIGHT})
    fig.update_xaxes(title_text="Day of month", dtick=5, tick0=1)
    fig.update_yaxes(title_text="Actual minus forecast<br>(reports per day)")
    return fig


def fig_delay_gradient(table: pd.DataFrame) -> go.Figure:
    """Ratios of days 1, 2, 3 (and 1 January) to the reference mean, by reporting delay."""
    t = table[table["delay_bucket"] != "all"].copy()
    x = [BUCKET_LABELS[b] for b in t["delay_bucket"]]
    series = [("day1_not_jan", "1st (Feb-Dec)", HIGHLIGHT, "solid", "circle"),
              ("jan1", "1 January", HIGHLIGHT, "dot", "diamond"),
              ("day2", "2nd", INK_SECONDARY, "solid", "square"),
              ("day3", "3rd", MUTED, "dash", "triangle-up")]
    fig = go.Figure()
    for col, name, colour, dash, symbol in series:
        fig.add_trace(go.Scatter(x=x, y=t[col], name=name, mode="lines+markers",
                                 line={"color": colour, "dash": dash, "width": 2},
                                 marker={"symbol": symbol, "size": 9, "color": colour}))
    _reference_line(fig)
    fig.update_yaxes(type="log", title_text="Ratio to reference-day mean<br>(log scale)",
                     tickvals=[0.8, 1, 1.5, 2, 5, 10, 20, 50], ticktext=["0.8", "1", "1.5", "2", "5", "10", "20", "50"])
    fig.update_xaxes(title_text="Reporting delay")
    return fig


def fig_family_split(ratios: pd.DataFrame) -> go.Figure:
    """Heatmap of day ratios per crime family, prompt (reliable) and late (recalled) reports apart."""
    days = ["day1", "day2", "day3", "day15"]
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.03,
                        subplot_titles=["Filed within 7 days", "Filed later"])
    families = sorted(ratios["crime_family"].unique(), reverse=True)
    ticks = [0.5, 1, 2, 5, 10]
    for col, records in enumerate(["reliable", "recalled"], start=1):
        t = ratios[ratios["records"] == records].set_index("crime_family").loc[families, days]
        fig.add_trace(go.Heatmap(
            z=np.log10(t.to_numpy()), x=["1st", "2nd", "3rd", "15th"],
            y=[SHORT_FAMILY.get(f, f) for f in families],
            text=t.to_numpy(), texttemplate="%{text:.2f}", textfont={"size": 13},
            colorscale=[[0, "#2a78d6"], [0.5, "#f0efec"], [1, "#e34948"]], zmid=0, zmin=-1, zmax=1,
            showscale=col == 2, xgap=2, ygap=2, hovertemplate="%{y}, %{x}: %{text:.2f}<extra></extra>",
            colorbar={"title": {"text": "Ratio, log scale", "side": "right", "font": {"size": 14}},
                      "tickvals": np.log10(ticks), "ticktext": [str(v) for v in ticks], "len": 0.9,
                      "thickness": 14}), row=1, col=col)
    fig.update_annotations(font={"size": 15})
    fig.update_layout(height=520, margin={"l": 10, "t": 40, "b": 80}, hovermode="closest")
    fig.update_yaxes(ticks="")
    fig.add_annotation(x=0.47, y=-0.13, xref="paper", yref="paper", text="Day of month", showarrow=False,
                       font={"size": 18})
    return fig


def fig_profile(raw: pd.Series, adjusted: pd.Series, naive: pd.Series | None = None) -> go.Figure:
    """Day-of-month profile (mean count / reference mean) before and after the transformation."""
    fig = go.Figure()
    lines = [(raw, "Raw", RAW, "circle"), (adjusted, "De-heaped", ADJUSTED, "square")]
    if naive is not None:
        lines.append((naive, "Naive flatten", NAIVE, "diamond"))
    for s, name, colour, symbol in lines:
        p = heaping.day_of_month_profile(s)
        fig.add_trace(go.Scatter(x=p.index, y=p.to_numpy(), name=name, mode="lines+markers",
                                 line={"color": colour, "width": 2}, marker={"symbol": symbol, "size": 7}))
    _reference_line(fig)
    fig.update_xaxes(title_text="Day of month", dtick=5, tick0=1)
    fig.update_yaxes(title_text="Mean count / reference-day mean")
    return fig


def fig_idtheft_stream(share: pd.DataFrame, segments: list[dict]) -> go.Figure:
    """Monthly share of prompt identity-theft and fraud reports dated on days 1-3, 2020-2024."""
    fig = go.Figure()
    fig.add_vrect(x0=TRANSITION, x1=share["month"].max() + pd.offsets.MonthEnd(1), fillcolor="#e1e0d9",
                  opacity=0.5, line_width=0, layer="below")
    fig.add_annotation(x=TRANSITION, y=1, yref="y domain", xanchor="left", yanchor="top", xshift=4,
                       text="Incomplete<br>after 7 Mar 2024", showarrow=False, font={"size": 14, "color": INK_SECONDARY})
    fig.add_trace(go.Scatter(x=share["month"], y=share["expected_share"], name="Expected if dates were uniform",
                             line={"color": MUTED, "dash": "dot", "width": 1.5}))
    fig.add_trace(go.Scatter(x=share["month"], y=share["share"], name="Monthly share",
                             mode="lines+markers", line={"color": RAW, "width": 1.5}, marker={"size": 6}))
    xs, ys = [], []
    for seg in segments:
        end = pd.Timestamp(seg["end"]) + pd.offsets.MonthEnd(1)
        xs += [pd.Timestamp(seg["start"]), end, None]
        ys += [seg["mean"], seg["mean"], None]
    fig.add_trace(go.Scatter(x=xs, y=ys, name="Segment mean (changepoints by BIC, fitted on 2020-2023)", mode="lines",
                             line={"color": HIGHLIGHT, "width": 3}))
    fig.update_yaxes(title_text="Share on days 1-3", tickformat=".0%", rangemode="tozero")
    fig.update_xaxes(title_text="Occurrence month")
    return fig


def fig_error_before_after(by_day: pd.DataFrame) -> go.Figure:
    """Mean error by day of month for M1 (raw), M2 (de-heaped) and the naive variant."""
    lines = [("b_dhr_raw", "M1 on raw", RAW, "circle"), ("d_dhr_adjusted", "M2 on de-heaped", ADJUSTED, "square"),
             ("f_dhr_naive", "Naive flatten", NAIVE, "diamond")]
    fig = go.Figure()
    for col, name, colour, symbol in lines:
        fig.add_trace(go.Scatter(x=by_day.index, y=by_day[col], name=name, mode="lines+markers",
                                 line={"color": colour, "width": 2}, marker={"symbol": symbol, "size": 7}))
    fig.add_hline(y=0, line={"color": INK_SECONDARY, "width": 1})
    fig.update_xaxes(title_text="Day of month", dtick=5, tick0=1)
    fig.update_yaxes(title_text="Actual minus forecast<br>(reports per day, own target)")
    return fig


def fig_counterfactual(occ: pd.DataFrame, rep: pd.DataFrame, occ_segments: list[dict],
                       rep_segments: list[dict], phi: float) -> go.Figure:
    """2024 on two clocks: actual against expected (top), coverage ratio with changepoints (bottom).

    Lines are named at their right ends instead of in a shared legend.
    """
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.06, row_heights=[0.55, 0.45])
    last = occ.index[occ["actual"] > 0].max()  # the extract ends here
    o = occ[:last]
    fig.add_trace(go.Scatter(x=pd.concat([o.index.to_series(), o.index.to_series()[::-1]]),
                             y=np.concatenate([o["hi95_a"] * phi, (o["lo95_a"] * phi)[::-1]]),
                             fill="toself", fillcolor=BAND, line={"width": 0}, name="95% interval",
                             hoverinfo="skip"), row=1, col=1)
    fig.add_trace(go.Scatter(x=o.index, y=o["actual"], name="Actual, daily", line={"color": ADJUSTED, "width": 0.6},
                             opacity=0.35), row=1, col=1)
    actual7 = o["actual"].rolling(7, center=True).mean()
    fig.add_trace(go.Scatter(x=o.index, y=actual7, name="Actual, 7-day mean",
                             line={"color": ADJUSTED, "width": 2.2}), row=1, col=1)
    fig.add_trace(go.Scatter(x=o.index, y=o["expected_b"], name="Expected", line={"color": MODEL, "width": 2}),
                  row=1, col=1)
    _end_label(fig, last, float(o["expected_b"].iloc[-7:].mean()), "Expected<br>(95% band)", MODEL, 1)
    _end_label(fig, last, float(actual7.dropna().iloc[-1]), "Actual<br>(7-day mean)", ADJUSTED, 1)

    occ_ratio = (o["actual"] / o["expected_b"]).rolling(7, center=True).mean()
    rep_ratio = rep[:last]["ratio"].rolling(7, center=True).mean()
    fig.add_trace(go.Scatter(x=o.index, y=occ_ratio, name="Occurrence date",
                             line={"color": ADJUSTED, "width": 1.5}), row=2, col=1)
    fig.add_trace(go.Scatter(x=rep_ratio.index, y=rep_ratio, name="Report date",
                             line={"color": INK_SECONDARY, "width": 1.5, "dash": "dash"}), row=2, col=1)
    for segments, name, colour, dash in ((occ_segments, "Occurrence-date levels", ADJUSTED, "solid"),
                                         (rep_segments, "Report-date levels", INK_SECONDARY, "dash")):
        xs, ys = _steps(segments)
        fig.add_trace(go.Scatter(x=xs, y=ys, name=name, mode="lines",
                                 line={"color": colour, "width": 3.5, "dash": dash}, opacity=0.6), row=2, col=1)
    _end_label(fig, last, occ_segments[-1]["level"], "By occurrence<br>date", ADJUSTED, 2)
    _end_label(fig, last, rep_segments[-2]["level"], "By report<br>date", INK_SECONDARY, 2)
    fig.add_annotation(x=0.99, y=0.97, xref="paper", yref="y2 domain", xanchor="right", yanchor="top",
                       text="Thin lines: 7-day means. Thick steps: changepoint levels", showarrow=False,
                       font={"size": 14, "color": INK_SECONDARY})
    _reference_line(fig, row=2, col=1)
    for row in (1, 2):
        _transition_line(fig, label=row == 1, row=row, col=1)
    fig.update_yaxes(title_text="Records per day<br>(occurrence date)", rangemode="tozero", row=1, col=1)
    fig.update_yaxes(title_text="Actual / expected", rangemode="tozero", row=2, col=1)
    fig.update_xaxes(range=[occ.index.min() - pd.Timedelta(days=7), occ.index.max() + pd.Timedelta(days=45)])
    fig.update_xaxes(title_text=str(occ.index.min().year), row=2, col=1)
    fig.update_layout(height=760, showlegend=False, margin={"r": 20, "t": 20})
    return fig


def fig_rollout(ratio: pd.DataFrame, rollout: dict) -> go.Figure:
    """Division x month of 2024: report count over the same month of 2023, grouped by bureau.

    Bureaus are ordered by the model's first break date. An empty row above each bureau holds a
    triangle at its break date, so no marker covers a cell label.
    """
    order = sorted(rollout, key=lambda b: rollout[b]["first_break"])
    grid = ratio.pivot(index="division", columns="month", values="ratio")
    empty = [np.nan] * grid.shape[1]
    labels, z, gap_row, span = [], [], {}, {}
    for bureau in reversed(order):  # rows are numbered bottom-up, so the last bureau goes first
        divisions = sorted(ratio.loc[ratio["bureau"] == bureau, "division"].unique(), reverse=True)
        span[bureau] = (len(labels), len(labels) + len(divisions) - 1)
        labels += divisions
        z += [list(grid.loc[d]) for d in divisions]
        gap_row[bureau] = len(labels)
        labels.append("")
        z.append(empty)
    z = np.array(z, dtype=float)
    text = np.where(np.isnan(z), "", np.char.mod("%.1f", np.nan_to_num(z)))
    fig = go.Figure(go.Heatmap(
        # Numeric rows (labelled below) so the break markers can sit in the empty rows.
        z=z, x=list(grid.columns), y=list(range(len(labels))), zmin=0, zmax=1.2, hoverongaps=False,
        customdata=np.repeat(np.array(labels)[:, None], grid.shape[1], axis=1),
        colorscale=[[0, "#f7f7f5"], [0.25, "#cde2fb"], [0.6, "#6da7ec"], [0.83, "#2a78d6"], [1, "#104281"]],
        text=text, texttemplate="%{text}", textfont={"size": 12}, xgap=1.5, ygap=1.5,
        hovertemplate="%{customdata}, month %{x}: %{z:.2f}<extra></extra>",
        colorbar={"title": {"text": "2024 / 2023 reports", "side": "right", "font": {"size": 14}},
                  "tickvals": [0, 0.25, 0.5, 0.75, 1, 1.2], "len": 0.9, "thickness": 14, "x": 1.0}))
    for bureau in order:
        lo, hi = span[bureau]
        brk = pd.Timestamp(rollout[bureau]["first_break"])
        x, y = brk.month - 0.5 + (brk.day - 1) / brk.days_in_month, gap_row[bureau]
        fig.add_annotation(x=12.6, y=(lo + hi) / 2, text=f"<b>{bureau}</b><br>model break<br>{brk:%d %b}",
                           showarrow=False, xanchor="left", font={"size": 14, "color": INK_SECONDARY})
        # A triangle pointing down at the break date, inside the empty row above the bureau.
        fig.add_shape(type="path", path=f"M {x - 0.15},{y + 0.35} L {x + 0.15},{y + 0.35} L {x},{y - 0.4} Z",
                      fillcolor=HIGHLIGHT, line={"color": "white", "width": 1})
    months = pd.date_range("2024-01-01", periods=12, freq="MS")
    fig.update_xaxes(tickvals=list(range(1, 13)), ticktext=[m.strftime("%b") for m in months],
                     title_text="Report month, 2024", range=[0.5, 13.9], showgrid=False)
    fig.update_yaxes(showgrid=False, ticks="", range=[-0.6, len(labels) - 0.4], ticklabelstandoff=8,
                     tickvals=list(range(len(labels))), ticktext=labels)
    fig.update_layout(height=820, hovermode="closest", margin={"l": 10, "r": 10, "t": 20})
    return fig


def fig_coverage_by_family(coverage: dict, total: dict) -> go.Figure:
    """Share of expected reports still in the legacy file, Jun-Nov 2024, per crime family."""
    rows = sorted(coverage.items(), key=lambda kv: kv[1]["coverage"]) + [("All families", total)]
    names = [SHORT_FAMILY.get(k, k) for k, _ in rows]
    values = [v["coverage"] for _, v in rows]
    fig = go.Figure(go.Scatter(
        x=values, y=names, mode="markers",
        marker={"size": 11, "color": [HIGHLIGHT if k == "All families" else ADJUSTED for k, _ in rows]},
        error_x={"type": "data", "symmetric": False, "array": [v["hi95"] - v["coverage"] for _, v in rows],
                 "arrayminus": [v["coverage"] - v["lo95"] for _, v in rows], "color": MUTED, "thickness": 1.5},
        hovertemplate="%{y}: %{x:.2f}<extra></extra>", showlegend=False))
    # Value labels sit just past the interval, so they never overlap it.
    fig.add_trace(go.Scatter(x=[v["hi95"] + 0.015 for _, v in rows], y=names, mode="text",
                             text=[f"{v:.2f}" for v in values], textposition="middle right",
                             textfont={"size": 14}, hoverinfo="skip", showlegend=False))
    fig.add_vline(x=1, line={"color": MUTED, "width": 1, "dash": "dot"})
    fig.update_xaxes(range=[0, 1.2], title_text="Reports in the file / expected,<br>Jun-Nov 2024 (report date)",
                     showgrid=True, gridcolor="#e1e0d9", tickformat=".1f", dtick=0.2)
    fig.update_yaxes(showgrid=False)
    fig.update_layout(height=520, hovermode="closest")
    return fig


def fig_workflow() -> str:
    """The unrolled workflow as standalone TikZ (see shared/workflow_diagram.py)."""
    return workflow_figure(W1_ITERATIONS)


def export_all(out_dir, data) -> list:
    """Write every W1 PNG from the saved outputs; returns the paths written."""
    r = data.results()
    series = data.daily_series()
    core = slice("2020-01-01", "2023-12-31")
    rolling = data.rolling_forecasts()
    by_day = data.signed_error_by_day()
    metrics = {m["variant"]: m for m in r["forecast"]["metrics"]}
    cp = r["changepoints"]
    phi = r["counterfactual_2024"]["occurrence_clock"]["calibration"]["phi_reliable"]["phi"]
    figures = {
        "w1_01_decomposition": (fig_decomposition(data.decomposition("raw")), True),
        "w1_02_forecast_2023": (fig_forecast_2023(rolling[rolling["variant"] == "b_dhr_raw"]), True),
        "w1_03_error_by_day": (fig_error_by_day(by_day["b_dhr_raw"], metrics["b_dhr_raw"]["sq_error_share_day1"]), False),
        "w1_04_delay_gradient": (fig_delay_gradient(pd.DataFrame(r["heaping"]["delay_bucket_ratios"])), False),
        "w1_05_family_split": (fig_family_split(data.family_ratios()), False),
        "w1_06_profile_before_after": (fig_profile(series["raw_total"][core], series["adjusted_total"][core],
                                                   series["naive_total"][core]), False),
        "w1_07_idtheft_stream": (fig_idtheft_stream(data.idtheft_share(), cp["idtheft_days_1_3_share"]["segments"]), True),
        "w1_08_error_before_after": (fig_error_before_after(by_day), False),
        "w1_09_counterfactual": (fig_counterfactual(data.counterfactual_occurrence(), data.counterfactual_report(),
                                                    cp["occurrence_clock"]["segments"], cp["report_clock"]["segments"],
                                                    phi), True),
        "w1_10_rollout": (fig_rollout(data.division_month_ratio(), r["rollout_by_bureau"]), True),
        "w1_11_coverage_by_family": (fig_coverage_by_family(
            r["coverage_by_family"], r["counterfactual_2024"]["report_clock"]["stable_coverage_total"]), False),
    }
    written = []
    for name, (fig, wide) in figures.items():
        path = out_dir / f"{name}.png"
        style.save_png(fig, path, wide=wide)
        written.append(path)
    written.append(save_diagram(fig_workflow(), out_dir / "w1_12_workflow.png"))  # vector PDF beside it
    return written
