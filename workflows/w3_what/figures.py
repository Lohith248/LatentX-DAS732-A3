"""W3 figures: one function per question, used by both the app and the PNG export.

Every function takes plain tables (from workflows/w3_what/data.py) and returns a plotly figure
with no title; the report caption or the app heading names it.
"""
import textwrap

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from scipy.cluster.hierarchy import leaves_list, linkage

from shared import style
from shared.style import (ADJUSTED, DIVERGING_SCALE, HIGHLIGHT, INK_SECONDARY, MODEL, MUTED, NAIVE, RAW,
                          SEQUENTIAL, SHORT_FAMILY)
from shared.workflow_diagram import save as save_diagram, workflow_figure

W3_ITERATIONS = [
    [("data", "877,327 records of 2020-2023; MO codes as binary baskets; train 2020-2022, test 2023"),
     ("view", "A1 view: victim sex not recorded for 95.6% of vehicle thefts"),
     ("model", "Gradient-boosted trees for the crime family on context and 215 MO codes"),
     ("view", "Ladder of input sets; each code's purity against its frequency"),
     ("knowledge", "Macro F1 0.85 comes from the form: blank fields, the weapon field, codes that name the crime")],
    [("data", "167 cleaned codes on coded records of nine families: 48 codes and vehicle theft out"),
     ("model", "Classifier on the cleaned codes as an instrument; FP-growth rules"),
     ("view", "Confusion before and after on the same records; lift of the cleaned codes"),
     ("knowledge", "Property families and simple assault keep their own recorded acts; the remaining codes "
                   "separate assault grading, sex offences and identity theft much less well")],
]
SET_LABELS = {"majority": "Majority class", "flags": "Three blank flags only",
              "context_no_victim_weapon": "Context without victim and weapon",
              "context": "Context (time, place, victim, weapon, delay)", "mo": "MO codes only",
              "context_mo": "Context and MO codes"}


def _short(text: str, width: int) -> str:
    """Cut a code label at a word boundary, never mid-word."""
    return textwrap.shorten(text, width, placeholder="...")


def short(family: str) -> str:
    return SHORT_FAMILY.get(family, family)


# ---------- iteration 1 ----------

def fig_ladder(ladder: list[dict]) -> go.Figure:
    """How much each set of inputs scores: the paperwork carries most of it."""
    df = pd.DataFrame(ladder).iloc[::-1]
    labels = [SET_LABELS.get(s, s) for s in df["set"]]
    fig = go.Figure()
    fig.add_trace(go.Bar(y=labels, x=df["accuracy"], orientation="h", name="Accuracy", marker_color=RAW,
                         text=df["accuracy"].map("{:.2f}".format), textposition="outside"))
    fig.add_trace(go.Bar(y=labels, x=df["macro_f1"], orientation="h", name="Macro F1", marker_color=ADJUSTED,
                         text=df["macro_f1"].map("{:.2f}".format), textposition="outside"))
    fig.update_xaxes(title_text="Score on 2023 (trained on 2020-2022)", range=[0, 1.05])
    fig.update_yaxes(showgrid=False)
    fig.update_layout(barmode="group", height=470, hovermode="closest", legend={"traceorder": "reversed"})
    return fig


def _confusion_trace(confusion, families, showscale=True, colorbar_x=None):
    z = np.asarray(confusion)
    names = [short(f) for f in families]
    return go.Heatmap(z=z, x=names, y=names, colorscale=SEQUENTIAL, zmin=0, zmax=1, showscale=showscale,
                      text=(z * 100).round().astype(int), texttemplate="%{text}", textfont={"size": 16},
                      colorbar={"title": {"text": "Share of true family", "font": {"size": 14}, "side": "right"},
                                "tickformat": ".0%", "thickness": 12, **({"x": colorbar_x} if colorbar_x else {})},
                      hovertemplate="true %{y}<br>predicted %{x}: %{z:.1%}<extra></extra>")


def fig_confusion(confusion, families: list[str]) -> go.Figure:
    """V1. Rows: true family; columns: predicted; each row sums to 100%."""
    fig = go.Figure(_confusion_trace(confusion, families))
    fig.update_xaxes(title_text="Predicted family", tickangle=-40, tickfont={"size": 13})
    fig.update_yaxes(title_text="True family", autorange="reversed", showgrid=False, tickfont={"size": 13})
    fig.update_layout(height=620, hovermode="closest")
    return fig


def fig_confusion_pair(left: dict, right: dict, families: list[str], titles: list[str]) -> go.Figure:
    """V2. The same records, before and after cleaning."""
    fig = make_subplots(rows=1, cols=2, subplot_titles=titles, horizontal_spacing=0.16)
    fig.add_trace(_confusion_trace(left["confusion"], families, showscale=False), row=1, col=1)
    fig.add_trace(_confusion_trace(right["confusion"], families), row=1, col=2)
    for col in (1, 2):
        fig.update_xaxes(title_text="Predicted family", title_font={"size": 15}, tickangle=-40, tickfont={"size": 15},
                         row=1, col=col)
        fig.update_yaxes(autorange="reversed", showgrid=False, tickfont={"size": 15}, row=1, col=col)
    fig.update_yaxes(title_text="True family", title_font={"size": 15}, row=1, col=1)
    for ann in fig.layout.annotations:
        ann.font = {"size": 16, "color": INK_SECONDARY}
    fig.update_layout(height=680, hovermode="closest", margin={"t": 80})
    return fig


def fig_blanks(rates: pd.DataFrame, cramers: dict) -> go.Figure:
    """Diagnostic. Share of each family's records with each field blank (or, for the weapon, filled)."""
    cols = {"mo_blank": "MO codes blank", "age_blank": "Victim age blank", "sex_blank": "Victim sex blank",
            "weapon_present": "Weapon field filled"}
    z = rates[list(cols)].to_numpy()
    x = [f"{name}<br>V = {cramers[c]:.2f}" for c, name in cols.items()]
    fig = go.Figure(go.Heatmap(z=z, x=x, y=[short(f) for f in rates.index], colorscale=SEQUENTIAL, zmin=0, zmax=1,
                               text=(z * 100).round().astype(int), texttemplate="%{text}%",
                               colorbar={"title": {"text": "Share of records", "font": {"size": 14}, "side": "right"},
                                         "tickformat": ".0%", "thickness": 12},
                               hovertemplate="%{y}, %{x}: %{z:.1%}<extra></extra>"))
    fig.update_xaxes(side="top", tickfont={"size": 14})
    fig.update_yaxes(autorange="reversed", showgrid=False, tickfont={"size": 14})
    fig.update_layout(height=520, hovermode="closest", margin={"t": 80})
    return fig


def fig_purity(stats: pd.DataFrame, removed: dict, purity: float, frequency: float, names: pd.Series,
               n_labels: int = 4) -> go.Figure:
    """Diagnostic. Each studied code: how common it is against how much it belongs to one family."""
    s = stats.assign(kind=np.where(stats["code"].isin(removed["definitional"]), "definitional",
                                   np.where(stats["code"].isin(removed["generic"]), "generic", "kept")))
    styles = {"kept": (MUTED, "Kept"), "definitional": (HIGHLIGHT, f"Removed: purity {purity:.2f} or more"),
              "generic": (NAIVE, f"Removed: on more than {frequency:.0%} of records")}
    fig = go.Figure()
    for kind, (colour, label) in styles.items():
        d = s[s["kind"] == kind]
        fig.add_trace(go.Scatter(
            x=d["frequency"], y=d["purity"], mode="markers", name=f"{label} ({len(d)})",
            marker={"color": colour, "size": 7, "opacity": 0.75},
            customdata=np.column_stack([d["code"], d["code"].map(names).fillna("(not in lookup)"), d["top_family"]]),
            hovertemplate="%{customdata[0]} %{customdata[1]}<br>%{x:.2%} of coded records, "
                          "%{y:.0%} in %{customdata[2]}<extra></extra>"))
    fig.add_hline(y=purity, line={"color": HIGHLIGHT, "width": 1, "dash": "dot"})
    fig.add_vline(x=frequency, line={"color": NAIVE, "width": 1, "dash": "dot"})
    top = s[s["kind"] == "definitional"].nlargest(n_labels, "records").sort_values("frequency")
    for i, row in enumerate(top.itertuples()):
        fig.add_annotation(x=np.log10(row.frequency), y=row.purity, text=_short(f"{row.code} {names.get(row.code, '')}", 40),
                           showarrow=True, arrowhead=0, arrowcolor=INK_SECONDARY, ax=-90, ay=-22 - 26 * i,
                           font={"size": 12, "color": INK_SECONDARY}, bgcolor="rgba(255,255,255,0.85)")
    for row in s[s["kind"] == "generic"].itertuples():
        fig.add_annotation(x=np.log10(row.frequency), y=row.purity, text=f"{row.code} {names.get(row.code, '')}",
                           showarrow=True, arrowhead=0, arrowcolor=INK_SECONDARY, ax=-40, ay=-24,
                           font={"size": 12, "color": INK_SECONDARY}, bgcolor="rgba(255,255,255,0.85)")
    ticks = [0.0005, 0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5]
    fig.update_xaxes(type="log", title_text="Share of coded records with the code (log)", tickvals=ticks,
                     ticktext=["0.05%", "0.1%", "0.2%", "0.5%", "1%", "2%", "5%", "10%", "20%", "50%"])
    fig.update_yaxes(title_text="Purity: share in its most common family", range=[0, 1.4],
                     tickvals=[0, 0.2, 0.4, 0.6, 0.8, 1.0], tickformat=".0%")
    fig.update_layout(height=600, hovermode="closest", legend={"y": 1.06})
    return fig


def fig_importance(importance: pd.DataFrame) -> go.Figure:
    """V1. Drop in macro F1 when one group of inputs is shuffled."""
    d = importance.iloc[::-1]
    fig = go.Figure(go.Bar(x=d["macro_f1_drop"], y=d["group"], orientation="h", marker_color=ADJUSTED,
                           error_x={"type": "data", "array": d["sd"], "color": INK_SECONDARY},
                           text=d["macro_f1_drop"].map("{:.3f}".format), textposition="outside"))
    fig.update_xaxes(title_text="Drop in macro F1 when the group is shuffled",
                     range=[0, 1.15 * (d["macro_f1_drop"] + d["sd"]).max()])
    fig.update_yaxes(showgrid=False)
    fig.update_layout(height=430, hovermode="closest")
    return fig


# ---------- iteration 2 ----------

def lift_order(log_lift: pd.DataFrame) -> list:
    """Row order from average-linkage clustering of the log lift profiles."""
    if len(log_lift) < 3:
        return list(log_lift.index)
    return list(log_lift.index[leaves_list(linkage(log_lift.to_numpy(), method="average"))])


def fig_lift(lift: pd.DataFrame, names: pd.Series, records: pd.Series, top: int = 40) -> go.Figure:
    """V2. log2 lift of the most common kept codes for each family, codes ordered by clustering."""
    keep = records.loc[lift.index].nlargest(top).index
    log_lift = np.log2(lift.loc[keep].clip(lower=1 / 16))
    log_lift = log_lift.loc[lift_order(log_lift)]
    labels = [_short(f"{c} {names.get(c, '(not in lookup)')}", 46) for c in log_lift.index]
    fig = go.Figure(go.Heatmap(z=log_lift.to_numpy(), x=[short(f) for f in log_lift.columns], y=labels,
                               colorscale=DIVERGING_SCALE, zmid=0, zmin=-3, zmax=3,
                               colorbar={"title": {"text": "Lift (log scale)", "font": {"size": 14}, "side": "right"}, "thickness": 12,
                                         "tickvals": [-3, -2, -1, 0, 1, 2, 3],
                                         "ticktext": ["1/8", "1/4", "1/2", "1", "2", "4", "8"]},
                               hovertemplate="%{y}<br>%{x}: lift %{customdata:.2f}<extra></extra>",
                               customdata=lift.loc[log_lift.index].to_numpy()))
    fig.update_xaxes(side="top", tickangle=-35, tickfont={"size": 13})
    fig.update_yaxes(autorange="reversed", showgrid=False, tickfont={"size": 15})
    fig.update_layout(height=max(500, 27 * len(labels) + 160), hovermode="closest", margin={"t": 140})
    return fig


def fig_rules(before: pd.DataFrame, after: pd.DataFrame, summaries: dict) -> go.Figure:
    """V2. Rules by support and confidence, before and after cleaning; rules that end in a family are coloured."""
    titles = [f"Before cleaning: {summaries['before']['rules']:,} rules, "
              f"{summaries['before']['family_rules_conf_90']:,} name a family at 90%+",
              f"After cleaning: {summaries['after']['rules']:,} rules, "
              f"{summaries['after']['family_rules_conf_90']:,} name a family at 90%+"]
    fig = make_subplots(rows=1, cols=2, subplot_titles=titles, shared_yaxes=True, horizontal_spacing=0.05)
    for col, rules in enumerate([before, after], start=1):
        to_family = rules["consequents"].str.startswith("family=")
        for mask, colour, name in [(~to_family, MUTED, "Other rules"), (to_family, HIGHLIGHT, "Codes imply one family")]:
            d = rules[mask]
            fig.add_trace(go.Scatter(
                x=d["support"], y=d["confidence"], mode="markers", name=name, legendgroup=name, showlegend=col == 1,
                marker={"color": colour, "size": np.clip(3 + 2 * np.log2(d["lift"]), 3, 14), "opacity": 0.55},
                customdata=np.column_stack([d["antecedents"], d["consequents"], d["lift"]]),
                hovertemplate="%{customdata[0]} -> %{customdata[1]}<br>support %{x:.3f}, confidence %{y:.2f}, "
                              "lift %{customdata[2]:.1f}<extra></extra>"), row=1, col=col)
        fig.update_xaxes(type="log", title_text="Support (log)", row=1, col=col)
    fig.update_yaxes(title_text="Confidence", range=[0, 1.02], row=1, col=1)
    for ann in fig.layout.annotations:
        ann.font = {"size": 15, "color": INK_SECONDARY}
    fig.update_layout(height=520, hovermode="closest", margin={"t": 100}, legend={"y": 1.14})
    return fig


def fig_idtheft(signature: pd.DataFrame, names: pd.Series, window: str, top: int = 10) -> go.Figure:
    """Link to W1: MO codes on prompt identity-theft reports dated on days 1-3 against days 4-28."""
    d = signature.head(top).iloc[::-1]
    labels = [_short(f"{c} {names.get(c, '(not in lookup)')}", 38) for c in d["code"]]
    fig = go.Figure()
    fig.add_trace(go.Bar(y=labels, x=d["share_days_4_28"], orientation="h", name="Dated days 4-28", marker_color=RAW))
    fig.add_trace(go.Bar(y=labels, x=d["share_days_1_3"], orientation="h", name="Dated days 1-3", marker_color=MODEL))
    fig.update_xaxes(title_text=f"Share of prompt identity-theft records<br>with the code, {window}", tickformat=".0%")
    fig.update_yaxes(showgrid=False, tickfont={"size": 17})
    fig.update_xaxes(tickfont={"size": 16}, title_font={"size": 17})
    fig.update_layout(barmode="group", height=640, font={"size": 16}, hovermode="closest", legend={"traceorder": "reversed"})
    return fig


def fig_workflow() -> str:
    """The unrolled workflow as standalone TikZ (see shared/workflow_diagram.py)."""
    return workflow_figure(W3_ITERATIONS)


def export_all(out_dir, data) -> list:
    """Write every W3 PNG from the saved outputs; returns the paths written."""
    r = data.results()
    fams, names = r["families"], data.mo_lookup()
    stats = data.code_stats()
    c = r["cleaning"]
    removed = {"definitional": set(c["definitional"]), "generic": set(c["generic"])}
    counts = data.code_family_counts()
    kept_lift = (counts.loc[c["kept"]].div(counts.loc[c["kept"]].sum(axis=1), axis=0)
                 / (np.asarray(r["m2"]["family_shares"])))
    m2 = r["m2"]
    figures = {
        "w3_01_ladder": (fig_ladder(r["ladder"]), False),
        "w3_02_confusion_m1": (fig_confusion(r["m1"]["trees"]["confusion"], fams), False),
        "w3_03_blanks": (fig_blanks(data.blank_rates(), r["blanks"]["cramers_v"]), False),
        "w3_04_purity": (fig_purity(stats, removed, c["purity"], c["frequency"], names), True),
        "w3_05_importance": (fig_importance(data.importance()), False),
        "w3_06_confusion_before_after": (fig_confusion_pair(
            m2["mo_all"], m2["cleaned_mo"], m2["families"],
            [f"All 215 MO codes: macro F1 {m2['mo_all']['macro_f1']:.2f}",
             f"Cleaned MO codes only: macro F1 {m2['cleaned_mo']['macro_f1']:.2f}"]), True),
        "w3_07_lift": (fig_lift(kept_lift, names, counts.sum(axis=1)), True),
        "w3_08_rules": (fig_rules(data.rules_before(), data.rules(), r["rules"]), True),
        "w3_09_idtheft_signature": (fig_idtheft(data.idtheft_signature(), names, r["idtheft"]["window_label"]), False),
    }
    written = []
    for name, (fig, wide) in figures.items():
        path = out_dir / f"{name}.png"
        style.save_png(fig, path, wide=wide)
        written.append(path)
    written.append(save_diagram(fig_workflow(), out_dir / "w3_10_workflow.png"))  # vector PDF beside it
    return written
