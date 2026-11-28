"""Slide versions of the report charts: same data and numbers, styled for a 1080p video and legible at 640x360.

Run from the A3 folder: .venv/Scripts/python.exe slides/charts.py
Reads only workflows/*/outputs through each workflow's data module; writes slides/charts/*.png.
Sizes are slide pixels at 1920x1080; files are written at 2x.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from shared.style import DIVERGING, SEQUENTIAL, SHORT_FAMILY  # noqa: E402
from workflows.w1_when import data as d1  # noqa: E402
from workflows.w2_where import data as d2  # noqa: E402
from workflows.w2_where import hotspots  # noqa: E402
from workflows.w2_where.figures import KM, _classes, _rings  # noqa: E402
from workflows.w3_what import data as d3  # noqa: E402

OUT = Path(__file__).resolve().parent / "charts"
FONT = "Segoe UI, sans-serif"  # Inter could not be embedded in the PPTX, so slides and charts share Segoe UI
INK, DARK, MID, LIGHT, FAINT, GRID = "#111111", "#374151", "#6B7280", "#9CA3AF", "#D1D5DB", "#E5E7EB"
MAG = "#C2185B"
TICK, LABEL, NOTE = 28, 30, 40


def base(w, h, margin=None):
    fig = go.Figure()
    fig.update_layout(width=w, height=h, template="none", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font={"family": FONT, "size": TICK, "color": MID}, showlegend=False,
                      margin=margin or {"l": 90, "r": 30, "t": 20, "b": 70})
    fig.update_xaxes(showgrid=False, zeroline=False, showline=False, ticks="", tickfont={"size": TICK, "color": MID})
    fig.update_yaxes(showgrid=True, gridcolor=GRID, gridwidth=1, zeroline=False, showline=False, ticks="",
                     tickfont={"size": TICK, "color": MID})
    return fig


def note(fig, x, y, text, ax=0, ay=-60, xanchor="center", size=NOTE, color=MAG, arrow=True, **kw):
    fig.add_annotation(x=x, y=y, text=text, showarrow=arrow, ax=ax, ay=ay, arrowhead=2, arrowsize=1.2,
                       arrowwidth=2.5, arrowcolor=color, font={"size": size, "color": color, "family": FONT},
                       xanchor=xanchor, **kw)


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.write_image(OUT / f"{name}.png", scale=2)
    print("wrote", name)


# ---------------- W1 ----------------
def w1():
    series = d1.daily_series()
    core = series.loc["2020-01-01":"2023-12-31", "raw_total"]
    first = core[core.index.day == 1]

    # title strip: the real daily series, 1sts in magenta, no axes
    f = base(1920, 330, {"l": 0, "r": 0, "t": 10, "b": 10})
    f.add_trace(go.Scatter(x=core.index, y=core, mode="lines", line={"color": "#D8DBE0", "width": 1.6}))
    f.add_trace(go.Scatter(x=first.index, y=first, mode="markers", marker={"color": MAG, "size": 7}))
    f.update_xaxes(visible=False)
    f.update_yaxes(visible=False)
    save(f, "title_strip")

    # first view: STL remainder, the 1sts marked (panel 3 of Fig. 3)
    dec = d1.decomposition("raw")
    one = dec[dec.index.day == 1]
    f = base(1320, 740, {"l": 110, "r": 30, "t": 30, "b": 60})
    f.add_trace(go.Scatter(x=dec.index, y=dec["resid"], mode="lines", line={"color": LIGHT, "width": 1.3}))
    f.add_trace(go.Scatter(x=one.index, y=one["resid"], mode="markers", marker={"color": MAG, "size": 11}))
    f.update_yaxes(title={"text": "Remainder after trend and week (reports per day)", "font": {"size": LABEL}},
                   nticks=5)
    f.update_xaxes(dtick="M12", tickformat="%Y")
    top = one["resid"].idxmax()
    note(f, top, one["resid"].max(), "the 1st of each month", ax=-40, ay=-10, xanchor="right")
    save(f, "w1_remainder")

    # view of the model: error by day (Fig. 4) and the delay gradient (Fig. 5)
    r = d1.results()
    by_day = d1.signed_error_by_day()
    shares = {m["variant"]: m["sq_error_share_day1"] for m in r["forecast"]["metrics"]}
    lo = float(min(by_day["b_dhr_raw"].min(), by_day["d_dhr_adjusted"].min())) - 20
    hi = float(max(by_day["b_dhr_raw"].max(), by_day["d_dhr_adjusted"].max())) + 60

    def error_panel(col, label, name, w, h=640, show_y=True):
        e = by_day[col]
        f = base(w, h, {"l": 120, "r": 20, "t": 30, "b": 80})
        f.add_trace(go.Bar(x=e.index, y=e, marker_color=[MAG if d == 1 else FAINT for d in e.index]))
        f.add_hline(y=0, line={"color": LIGHT, "width": 1})
        f.update_yaxes(range=[lo, hi], nticks=5, showticklabels=show_y,
                       title={"text": "Actual minus forecast (per day)" if show_y else "", "font": {"size": LABEL}})
        f.update_xaxes(title={"text": "Day of month", "font": {"size": LABEL}}, tickvals=[1, 10, 20, 31])
        if name == "w1_error_m1":  # slide 4: about 1.3x axis text so it reads at 640x360
            f.update_yaxes(tickfont={"size": round(TICK * 1.3)}, title_font={"size": round(LABEL * 1.2)},
                           title_text="Actual minus forecast<br>(per day)", title_standoff=14)
            f.update_xaxes(tickfont={"size": round(TICK * 1.3)}, title_font={"size": round(LABEL * 1.2)})
            f.update_layout(margin={"l": 165, "r": 30, "t": 30, "b": 100})
            note(f, 1, float(e.loc[1]), label, ax=12, ay=-5, xanchor="left")
        else:
            note(f, 1, float(e.loc[1]), label, ax=60, ay=-5, xanchor="left")
        save(f, name)

    error_panel("b_dhr_raw", f"1st: {shares['b_dhr_raw']:.0%} of squared error", "w1_error_m1", 650, 520)
    error_panel("b_dhr_raw", f"1st: {shares['b_dhr_raw']:.0%} of squared error", "w1_error_before", 820, 440)
    error_panel("d_dhr_adjusted", f"1st: {shares['d_dhr_adjusted']:.0%} of squared error", "w1_error_after", 820, 440)

    t = pd.DataFrame(r["heaping"]["delay_bucket_ratios"])
    t = t[t["delay_bucket"] != "all"]
    from workflows.w1_when.figures import BUCKET_LABELS
    x = [{"0": "0", "1": "1", "2-7": "2-7", "8-30": "8-30", "31-365": "31-365", ">365": ">365"}[b]
         for b in t["delay_bucket"]]  # BUCKET_LABELS as day counts, so they fit flat
    f = base(1100, 520, {"l": 110, "r": 270, "t": 30, "b": 80})
    v = float(t["day1_not_jan"].iloc[-1])
    lines = [("day3", "3rd", FAINT, "dash"), ("day2", "2nd", LIGHT, "solid"), ("jan1", "1 January", LIGHT, "dot"),
             ("day1_not_jan", f"1st (Feb-Dec):<br>{v:.2f} when over<br>a year late", MAG, "solid")]
    for col, name, colour, dash in lines:
        f.add_trace(go.Scatter(x=x, y=t[col], mode="lines+markers", line={"color": colour, "width": 4 if colour == MAG else 2.5,
                                                                          "dash": dash},
                               marker={"size": 11 if colour == MAG else 8, "color": colour}))
        shift = {"day2": 12, "day3": -14}.get(col, 0)
        f.add_annotation(x=x[-1], y=np.log10(float(t[col].iloc[-1])), text=name, showarrow=False, xanchor="left",
                         xshift=14, yshift=shift, align="left",
                         font={"size": NOTE if colour == MAG else TICK, "color": MAG if colour == MAG else MID})
    f.update_yaxes(type="log", tickvals=[1, 2, 5, 10, 20, 50], ticktext=["1", "2", "5", "10", "20", "50"],
                   title={"text": "Ratio to a normal day (log)", "font": {"size": LABEL}})
    f.update_xaxes(title={"text": "Reporting delay (days)", "font": {"size": LABEL}}, tickangle=0, type="category")
    # slide 4: 1.3x axis text so it reads at 640x360
    f.update_yaxes(tickfont={"size": round(TICK * 1.3)}, title_font={"size": round(LABEL * 1.2)})
    f.update_xaxes(tickfont={"size": round(TICK * 1.15)}, title_font={"size": round(LABEL * 1.2)}, range=[-0.4, 5.4])
    f.update_layout(margin={"l": 125, "r": 265, "t": 30, "b": 100})
    v0 = float(t["day1_not_jan"].iloc[0])
    note(f, x[0], np.log10(v0), f"{v0:.1f} same day", ax=0, ay=-80, xanchor="left")
    save(f, "w1_delay")

    # iteration 2, K2: 2024 records against the calibrated forecast (Fig. 8 top, by month)
    cf = r["counterfactual_2024"]["occurrence_clock"]
    mon = pd.DataFrame(cf["monthly"])
    mon["month"] = pd.to_datetime(mon["month"]) + pd.Timedelta(days=14)  # a month's total drawn at mid-month
    miss = cf["scenarios"]["b"]["missing"]
    f = base(1760, 520, {"l": 150, "r": 40, "t": 30, "b": 70})
    f.add_trace(go.Scatter(x=mon["month"], y=mon["expected_b"], mode="lines", line={"color": LIGHT, "width": 4}))
    f.add_trace(go.Scatter(x=mon["month"], y=mon["actual"], mode="lines+markers", fill="tonexty",
                           fillcolor="rgba(194,24,91,0.16)", line={"color": DARK, "width": 4}, marker={"size": 10}))
    f.update_yaxes(range=[0, 23000], tickvals=[10000, 20000], ticktext=["10,000", "20,000"],
                   title={"text": "Records per month", "font": {"size": LABEL}})
    f.update_xaxes(tickvals=mon["month"], ticktext=mon["month"].dt.strftime("%b"), range=["2024-01-01", "2024-12-31"])
    f.add_annotation(x=mon["month"].iloc[9], y=float(mon["expected_b"].iloc[9]), text="expected (calibrated forecast)",
                     showarrow=False, yshift=30, font={"size": TICK, "color": MID})
    f.add_annotation(x=mon["month"].iloc[9], y=float(mon["actual"].iloc[9]), text="in the file",
                     showarrow=False, yshift=-34, font={"size": TICK, "color": DARK})
    mid = mon.iloc[6]
    note(f, mid["month"], (float(mid["expected_b"]) + float(mid["actual"])) / 2,
         f"estimated shortfall: {round(miss, -2):,.0f}", ax=0, ay=0, arrow=False, bgcolor="rgba(255,255,255,0.0)")
    f.add_vline(x=pd.Timestamp("2024-03-07").value / 1e6, line={"color": MAG, "width": 2, "dash": "dot"})
    note(f, pd.Timestamp("2024-03-07"), 21500, "7 March", ax=60, ay=0, xanchor="left", size=TICK, arrow=False)
    save(f, "w1_2024")

    # close-slide thumbnail: two years of the remainder
    s = dec.loc["2022-01-01":"2023-12-31"]
    o = s[s.index.day == 1]
    f = base(520, 260, {"l": 10, "r": 10, "t": 10, "b": 10})
    f.add_trace(go.Scatter(x=s.index, y=s["resid"], mode="lines", line={"color": FAINT, "width": 1.2}))
    f.add_trace(go.Scatter(x=o.index, y=o["resid"], mode="markers", marker={"color": MAG, "size": 8}))
    f.update_xaxes(visible=False)
    f.update_yaxes(visible=False)
    save(f, "thumb_w1")
    return {"day1_m1": shares["b_dhr_raw"], "day1_m2": shares["d_dhr_adjusted"]}


# ---------------- W2 ----------------
def _map(w, h):
    f = base(w, h, {"l": 0, "r": 0, "t": 0, "b": 0})
    f.update_xaxes(visible=False, range=[-40, 10])
    f.update_yaxes(visible=False, scaleanchor="x", scaleratio=1, range=[-40, 33])
    return f


def _outline(f, polygons, colour="#D6D9DE", width=0.6):
    xs, ys = _rings(polygons)
    f.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line={"color": colour, "width": width}, hoverinfo="skip"))


def _cluster_map(stacks, lab, polygons, w, h, colour_other=LIGHT, size=3.2):
    f = _map(w, h)
    _outline(f, polygons)
    clustered = lab >= 0
    largest = pd.Series(stacks["records"].to_numpy()[clustered]).groupby(lab[clustered]).sum().idxmax()
    for mask, colour in [(clustered & (lab != largest), colour_other), (lab == largest, MAG)]:
        f.add_trace(go.Scatter(x=stacks["x"][mask] / KM, y=stacks["y"][mask] / KM, mode="markers",
                               marker={"color": colour, "size": size, "opacity": 0.85}, hoverinfo="skip"))
    return f


def w2():
    stacks, polygons = d2.coordinate_stacks(), d2.polygons()

    # density (Fig. 11): same 250 m histogram and log colour scale
    cell = 250
    ex = np.arange(-39_000, 9_000 + cell, cell)
    ey = np.arange(-39_000, 32_500 + cell, cell)
    hist, _, _ = np.histogram2d(stacks["x"], stacks["y"], bins=[ex, ey], weights=stacks["records"])
    z = np.where(hist.T > 0, np.log10(np.maximum(hist.T, 1)), np.nan)
    f = _map(960, 800)
    f.update_layout(margin={"l": 0, "r": 190, "t": 0, "b": 0})
    f.add_trace(go.Heatmap(x=(ex[:-1] + cell / 2) / KM, y=(ey[:-1] + cell / 2) / KM, z=z, colorscale=SEQUENTIAL,
                           zmin=0, zmax=np.nanmax(z),
                           colorbar={"title": {"text": "Records per<br>250 m cell", "side": "top",
                                               "font": {"size": TICK, "color": MID}},
                                     "tickvals": [0, 1, 2, 3], "ticktext": ["1", "10", "100", "1,000"],
                                     "tickfont": {"size": TICK, "color": MID}, "thickness": 18, "len": 0.55,
                                     "outlinewidth": 0, "x": 1.0}))
    _outline(f, polygons, "#C9CDD3", 0.5)
    iy, ix = np.unravel_index(np.nanargmax(hist.T), hist.T.shape)
    note(f, (ex[ix] + cell / 2) / KM, (ey[iy] + cell / 2) / KM, "densest 250 m cell",
         ax=-90, ay=-260, xanchor="right", bgcolor="rgba(255,255,255,0.85)")
    save(f, "w2_density")

    # DBSCAN at three radii (Fig. 12), one file per radius so the slide can label each
    for rad in hotspots.FIGURE_RADII:
        lab = np.asarray(d2.dbscan_labels(rad, hotspots.FIGURE_MIN_RECORDS))
        # slide 9: darker, larger clustered points so the sparse 50 m and 100 m maps read at 640x360
        save(_cluster_map(stacks, lab, polygons, 560, 640, colour_other=MID, size=5), f"w2_dbscan_{rad}")
    lab200 = np.asarray(d2.dbscan_labels(200, hotspots.FIGURE_MIN_RECORDS))
    f = _cluster_map(stacks, lab200, polygons, 640, 560)
    clustered = lab200 >= 0
    big = pd.Series(stacks["records"].to_numpy()[clustered]).groupby(lab200[clustered]).sum().idxmax()
    share = d2.results()["iteration1"]["dbscan_figure"]["200"]["largest_share"]
    note(f, float(stacks["x"][lab200 == big].median() / KM), float(stacks["y"][lab200 == big].median() / KM),
         f"one cluster at 200 m:<br>{share:.1%} of all records", ax=-40, ay=190, xanchor="right")
    save(f, "w2_before")

    # after: PC1 scores (Fig. 14 left panel), same classes and colours, same map frame
    scores = d2.district_scores()
    districts = scores.merge(d2.district_table()[["rd", "cx", "cy", "has_polygon"]], on="rd")
    poly = polygons.set_index("rd")
    f = _map(640, 560)
    few = polygons[~polygons["rd"].isin(districts["rd"])]
    xs, ys = _rings(few)
    f.add_trace(go.Scatter(x=xs, y=ys, mode="lines", fill="toself", fillcolor="white",
                           line={"color": "#C9CDD3", "width": 0.6}))
    cls, _ = _classes(districts["PC1"])
    d = districts.assign(cls=cls.to_numpy())
    for c, colour in enumerate(DIVERGING):
        sub = d[(d["cls"] == c) & d["has_polygon"]]
        if len(sub):
            xs, ys = _rings(poly.loc[sub["rd"]].reset_index())
            f.add_trace(go.Scatter(x=xs, y=ys, mode="lines", fill="toself", fillcolor=colour,
                                   line={"color": "white", "width": 0.3}))
    pts = d[~d["has_polygon"]]
    if len(pts):
        f.add_trace(go.Scatter(x=pts["cx"] / KM, y=pts["cy"] / KM, mode="markers",
                               marker={"size": 8, "color": [DIVERGING[int(c)] for c in pts["cls"]],
                                       "line": {"color": "white", "width": 0.5}}))
    moran = d2.results()["iteration2"]["moran"]["PC1"]["I"]
    f.add_annotation(x=0.02, y=0.02, xref="paper", yref="paper", xanchor="left", yanchor="bottom", showarrow=False,
                     align="left", font={"size": NOTE, "family": FONT, "color": MAG},
                     text=f"neighbours alike:<br>Moran's I {moran:.2f}")
    save(f, "w2_after")

    # close-slide thumbnail: the most stacked coordinates (Fig. 13 data); no site is named, only the count
    top = pd.DataFrame(d2.results()["iteration1"]["top_stacks"]).head(8).iloc[::-1].reset_index(drop=True)
    top["place"] = [f"stack {8 - i}" for i in range(len(top))]
    f = base(520, 260, {"l": 10, "r": 10, "t": 10, "b": 10})
    f.update_xaxes(range=[0, top["records"].max() * 1.45])
    f.add_trace(go.Bar(y=top["place"], x=top["records"], orientation="h",
                       marker_color=[MAG if p == "stack 1" else FAINT for p in top["place"]],
                       textposition="inside", insidetextanchor="start", textfont={"size": TICK, "color": "white"}))
    f.update_xaxes(visible=False)
    f.update_yaxes(visible=False, showgrid=False)
    save(f, "thumb_w2")


# ---------------- W3 ----------------
def w3():
    r = d3.results()
    # first view: victim sex blank by family (same numbers as A1 Fig. 26)
    b = d3.blank_rates().reset_index().sort_values("sex_blank")
    names = [SHORT_FAMILY.get(n, n) for n in b["crime_family"]]
    f = base(1760, 500, {"l": 360, "r": 120, "t": 10, "b": 30})
    colours = [MAG if n == "Vehicle theft" else FAINT for n in b["crime_family"]]
    f.add_trace(go.Bar(y=names, x=b["sex_blank"], orientation="h", marker_color=colours,
                       text=[f"{v:.1%}" if n == "Vehicle theft" else "" for n, v in zip(b["crime_family"], b["sex_blank"])],
                       textposition="outside",
                       textfont={"size": NOTE, "color": [MAG if c == MAG else MID for c in colours]}))
    f.update_xaxes(visible=False, range=[0, 1.08])
    f.update_yaxes(showgrid=False, tickfont={"size": LABEL, "color": DARK})
    save(f, "w3_victim_sex")

    # ladder (Fig. 18)
    from workflows.w3_what.figures import SET_LABELS
    lad = pd.DataFrame(r["ladder"]).iloc[::-1]
    labels = [SET_LABELS.get(s, s) for s in lad["set"]]
    f = base(1180, 740, {"l": 560, "r": 90, "t": 60, "b": 20})
    f.add_trace(go.Bar(y=labels, x=lad["macro_f1"], orientation="h", marker_color=FAINT, name="Macro F1",
                       text=lad["macro_f1"].map("{:.2f}".format), textposition="outside",
                       textfont={"size": 28, "color": MID}))
    acc_col = [MAG if s == "flags" else DARK for s in lad["set"]]
    f.add_trace(go.Bar(y=labels, x=lad["accuracy"], orientation="h", marker_color=acc_col, name="Accuracy",
                       text=lad["accuracy"].map("{:.2f}".format), textposition="outside",
                       textfont={"size": 28, "color": [MAG if c == MAG else DARK for c in acc_col]}))
    f.update_layout(barmode="group", bargap=0.28, bargroupgap=0.05)
    f.update_xaxes(visible=False, range=[0, 1.06])
    f.update_yaxes(showgrid=False, tickfont={"size": TICK, "color": DARK})
    f.add_annotation(x=0.0, y=1.0, xref="paper", yref="paper", yanchor="bottom", xanchor="left", showarrow=False,
                     text=f"<span style='color:{DARK}'>■ accuracy</span>   <span style='color:{LIGHT}'>■ macro F1</span>"
                          "   scored on 2023", font={"size": TICK, "color": MID})
    save(f, "w3_ladder")

    # confusion before and after (Fig. 21), same records, same axes, grey scale
    m2 = r["m2"]
    fams = [SHORT_FAMILY.get(x, x) for x in m2["families"]]
    grey = [[0, "#FFFFFF"], [1, "#4B5563"]]
    for key, name, show_y in [("mo_all", "w3_conf_before", True), ("cleaned_mo", "w3_conf_after", False)]:
        zz = np.asarray(m2[key]["confusion"])
        w = 860 if show_y else 760
        f = base(w, 720, {"l": 340 if show_y else 240, "r": 10, "t": 10, "b": 270})
        txt = [[f"{v * 100:.0f}" if a == b else "" for b, v in enumerate(row)] for a, row in enumerate(zz)]
        f.add_trace(go.Heatmap(z=zz, x=fams, y=fams, colorscale=grey, zmin=0, zmax=1, showscale=False,
                               text=txt, texttemplate="%{text}", textfont={"size": 26}, xgap=2, ygap=2))
        f.update_yaxes(autorange="reversed", showgrid=False, showticklabels=show_y,
                       tickfont={"size": 26, "color": DARK})
        f.update_xaxes(tickangle=-45, tickfont={"size": 26, "color": DARK})
        i = m2["families"].index("Sex offences")
        f.add_shape(type="rect", x0=i - 0.5, x1=i + 0.5, y0=i - 0.5, y1=i + 0.5, line={"color": MAG, "width": 5})
        save(f, name)

    # close-slide thumbnail: three rungs of the ladder by accuracy, the blank flags in magenta
    sub = pd.DataFrame(r["ladder"]).set_index("set").loc[["majority", "flags", "context_mo"]].iloc[::-1]
    f = base(520, 260, {"l": 10, "r": 90, "t": 10, "b": 10})
    f.add_trace(go.Bar(y=list(sub.index), x=sub["accuracy"], orientation="h",
                       marker_color=[MAG if s == "flags" else FAINT for s in sub.index],
                       text=[f"{v:.2f}" if s == "flags" else "" for s, v in zip(sub.index, sub["accuracy"])],
                       textposition="outside", textfont={"size": TICK, "color": MAG}))
    f.update_xaxes(visible=False, range=[0, 1])
    f.update_yaxes(visible=False, showgrid=False)
    save(f, "thumb_w3")


if __name__ == "__main__":
    which = sys.argv[1:] or ["w1", "w2", "w3"]
    for name in which:
        globals()[name]()
