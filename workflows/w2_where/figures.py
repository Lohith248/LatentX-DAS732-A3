"""W2 figures: one function per question, used by both the app and the PNG export.

Maps are drawn from the district polygons in projected kilometres, with no web tiles, so the
app and the export work offline. Every function takes plain tables (from
workflows/w2_where/data.py) and returns a plotly figure with no title.
"""
import string

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from shared import style
from shared.style import (ADJUSTED, DIVERGING, DIVERGING_SCALE, FAMILY_COLOURS, GRID, HIGHLIGHT, INK_SECONDARY,
                          MUTED, RAW, SEQUENTIAL, SHORT_FAMILY)
from shared.workflow_diagram import workflow_figure
from workflows.w2_where import hotspots

W2_ITERATIONS = [
    [("data", "875,087 located records of 2020-2023 as 76,404 distinct coordinates with counts"),
     ("view", "Density map: records per 250 m cell with the district outlines"),
     ("model", "DBSCAN on weighted coordinates at 18 settings of radius and minimum count"),
     ("view", "Hotspots at three radii; records per coordinate ranked: 1,054 address stacks"),
     ("knowledge", "The radius decides what a hotspot is, and every setting ranks places by volume again")],
    [("data", "938 reporting districts as crime-family shares, centred log-ratio: volume taken out"),
     ("model", "PCA; k-means with k = 3 by bootstrap stability; Moran's I, join counts"),
     ("view", "Maps of PC1 and PC2; map of the three types with their profiles"),
     ("knowledge", "Crime mix varies along a violence-property gradient that is spatially coherent, "
                   "almost unrelated to volume and crosses division borders")],
]
# Types avoid blue and orange, which the diverging scales use for "less" and "more".
TYPE_COLOURS = ["#1a9e70", "#eda100", "#6250d6", "#e87ba4", "#9a6b3f", "#008300", "#2a78d6", "#eb6834"]
KM = 1000.0
MAP_HEIGHT = 640


# ---------- map helpers ----------

def _rings(polygons: pd.DataFrame) -> tuple[list, list]:
    """All outer rings in km, joined with None gaps so one trace draws (or fills) every polygon."""
    xs, ys = [], []
    for x, y in zip(polygons["x"], polygons["y"]):
        xs += [*(np.asarray(x) / KM), None]
        ys += [*(np.asarray(y) / KM), None]
    return xs, ys


def _outline(polygons: pd.DataFrame, colour: str = "#c9c8c1", width: float = 0.5) -> go.Scatter:
    xs, ys = _rings(polygons)
    return go.Scatter(x=xs, y=ys, mode="lines", line={"color": colour, "width": width},
                      hoverinfo="skip", showlegend=False)


def _filled(polygons: pd.DataFrame, colour: str, name: str, legendgroup: str | None = None,
            showlegend: bool = True, edge: str = "white") -> go.Scatter:
    xs, ys = _rings(polygons)
    return go.Scatter(x=xs, y=ys, mode="lines", fill="toself", fillcolor=colour, name=name,
                      line={"color": edge, "width": 0.3 if edge == "white" else 0.6}, hoverinfo="skip",
                      legendgroup=legendgroup or name, showlegend=showlegend)


def _scale_bar(fig: go.Figure, row: int | None = None, col: int | None = None) -> None:
    where = {"row": row, "col": col} if row else {}
    fig.add_trace(go.Scatter(x=[-36, -26], y=[-36, -36], mode="lines+text", text=["", "10 km"],
                             textposition="top left", line={"color": INK_SECONDARY, "width": 2},
                             textfont={"size": 13, "color": INK_SECONDARY}, hoverinfo="skip",
                             showlegend=False), **where)


def _too_few(polygons: pd.DataFrame, kept: pd.Series, showlegend: bool = True) -> go.Scatter:
    """Districts left out for too few records: white with a grey edge, so they never look like a value."""
    return _filled(polygons[~polygons["rd"].isin(kept)], "white", "Too few records", "none",
                   showlegend=showlegend, edge="#b9b8b0")


def _map_grid(cols: int, titles: list[str] | None = None, widths: list[float] | None = None,
              specs=None) -> go.Figure:
    fig = make_subplots(rows=1, cols=cols, subplot_titles=titles, horizontal_spacing=0.02,
                        column_widths=widths, specs=specs)
    for ann in fig.layout.annotations:
        ann.font = {"size": 16, "color": INK_SECONDARY}
    return fig


def _equal_axes(fig: go.Figure, cols: list[int]) -> None:
    for col in cols:
        suffix = "" if col == 1 else str(col)
        fig.update_xaxes(visible=False, row=1, col=col)
        fig.update_yaxes(visible=False, scaleanchor=f"x{suffix}", scaleratio=1, row=1, col=col)
    fig.update_layout(hovermode="closest")


# ---------- iteration 1 ----------

def fig_density(stacks: pd.DataFrame, polygons: pd.DataFrame, cell_m: int = 250) -> go.Figure:
    """V1. Records per 250 m cell on a log colour scale."""
    edges_x = np.arange(-39_000, 9_000 + cell_m, cell_m)
    edges_y = np.arange(-39_000, 32_500 + cell_m, cell_m)
    h, _, _ = np.histogram2d(stacks["x"], stacks["y"], bins=[edges_x, edges_y], weights=stacks["records"])
    z = np.where(h.T > 0, np.log10(np.maximum(h.T, 1)), np.nan)
    fig = _map_grid(1)
    fig.add_trace(go.Heatmap(
        x=(edges_x[:-1] + cell_m / 2) / KM, y=(edges_y[:-1] + cell_m / 2) / KM, z=z, colorscale=SEQUENTIAL,
        zmin=0, zmax=np.nanmax(z), hovertemplate="%{customdata:,.0f} records<extra></extra>",
        customdata=h.T, colorbar={"title": {"text": "Records per<br>250 m cell", "side": "top", "font": {"size": 15}},
                                  "tickvals": [0, 1, 2, 3], "ticktext": ["1", "10", "100", "1,000"],
                                  "thickness": 14, "len": 0.6}), row=1, col=1)
    fig.add_trace(_outline(polygons), row=1, col=1)
    _scale_bar(fig, 1, 1)
    _equal_axes(fig, [1])
    fig.update_layout(height=MAP_HEIGHT, margin={"l": 10, "r": 10, "t": 10, "b": 10})
    return fig


def fig_dbscan_three(stacks: pd.DataFrame, labels: dict, summaries: dict, polygons: pd.DataFrame) -> go.Figure:
    """M1 at three radii: clustered coordinates (blue), the largest cluster (magenta), unclustered not drawn."""
    radii = list(labels)
    titles = [f"<b>{r} m</b>: {summaries[r]['clusters']:,.0f} clusters, {summaries[r]['share_small']:.0%} of them "
              f"1-3 coordinates<br>largest holds {summaries[r]['largest_share']:.1%} of all records" for r in radii]
    fig = _map_grid(len(radii), titles)
    for col, r in enumerate(radii, start=1):
        lab = np.asarray(labels[r])
        fig.add_trace(_outline(polygons), row=1, col=col)
        clustered = lab >= 0
        if clustered.any():
            largest = pd.Series(stacks["records"].to_numpy()[clustered]).groupby(lab[clustered]).sum().idxmax()
            for mask, colour, name in [(clustered & (lab != largest), ADJUSTED, "In a cluster"),
                                       (lab == largest, HIGHLIGHT, "In the largest cluster")]:
                fig.add_trace(go.Scatter(
                    x=stacks["x"][mask] / KM, y=stacks["y"][mask] / KM, mode="markers", name=name,
                    marker={"color": colour, "size": 2.5, "opacity": 0.8}, legendgroup=name,
                    showlegend=col == 1, hoverinfo="skip"), row=1, col=col)
    _scale_bar(fig, 1, 1)
    _equal_axes(fig, list(range(1, len(radii) + 1)))
    fig.update_layout(height=620, margin={"l": 10, "r": 10, "t": 90, "b": 10},
                      legend={"y": -0.02, "yanchor": "top", "itemsizing": "constant"})
    return fig


def fig_stacks(stacks: pd.DataFrame, top: list[dict]) -> go.Figure:
    """Diagnostic. Left: records per coordinate, ranked. Right: the largest stacks by address."""
    fig = make_subplots(rows=1, cols=2, column_widths=[0.42, 0.58], horizontal_spacing=0.30)
    r = stacks["records"].to_numpy()
    rank = np.arange(1, len(r) + 1)
    fig.add_trace(go.Scatter(x=rank, y=r, mode="lines", line={"color": RAW, "width": 2}, showlegend=False,
                             hovertemplate="rank %{x:,}: %{y:,} records<extra></extra>"), row=1, col=1)
    fig.add_hline(y=100, line={"color": MUTED, "width": 1, "dash": "dot"}, row=1, col=1)
    n100 = int((r >= 100).sum())
    fig.add_annotation(x=np.log10(n100), y=np.log10(100), text=f"{n100:,} coordinates hold 100+ records",
                       showarrow=True, ax=60, ay=-50, font={"size": 14, "color": INK_SECONDARY}, row=1, col=1)
    fig.update_xaxes(type="log", dtick=1, title_text="Coordinate rank (log)", row=1, col=1)
    fig.update_yaxes(type="log", dtick=1, title_text="Records at the coordinate (log)", row=1, col=1)

    top = pd.DataFrame(top).iloc[::-1]
    names = [f"{row.place} ({string.capwords(row.top_location)})" if isinstance(row.place, str)
             else string.capwords(row.top_location) for row in top.itertuples()]
    seen = set()
    for row, name in zip(top.itertuples(), names):
        family = row.top_family
        fig.add_trace(go.Bar(
            x=[row.records], y=[name], orientation="h", name=SHORT_FAMILY.get(family, family),
            marker={"color": FAMILY_COLOURS.get(family, MUTED)}, legendgroup=family,
            showlegend=family not in seen,
            hovertemplate=f"{name}<br>%{{x:,}} records, {row.addresses} addresses<br>"
                          f"{family}: {row.top_family_share:.0%}<extra></extra>"), row=1, col=2)
        seen.add(family)
    fig.update_xaxes(title_text="Records, 2020-2023", row=1, col=2)
    fig.update_yaxes(tickfont={"size": 13}, showgrid=False, row=1, col=2)
    fig.update_layout(height=520, barmode="stack", hovermode="closest",
                      legend={"title": {"text": "Largest family at the stack: "}, "x": 0.42})
    return fig


# ---------- iteration 2 ----------

def fig_counts_vs_mix(scores: pd.DataFrame, nmi: dict) -> go.Figure:
    """Clusters on log counts follow volume; clusters on the log-ratio mix do not."""
    panels = [("counts_cluster", f"Clustered on log counts<br>NMI with volume quartile {nmi['nmi_counts_volume']:.2f}"),
              ("type", f"Clustered on the log-ratio mix<br>NMI with volume quartile {nmi['nmi_mix_volume']:.2f}")]
    fig = make_subplots(rows=1, cols=2, subplot_titles=[t for _, t in panels], horizontal_spacing=0.14)
    for col, (column, _) in enumerate(panels, start=1):
        labels = scores[column]
        if column == "counts_cluster":  # order count clusters by mean volume so the diagonal is visible
            order = scores.groupby(column)["volume_quartile"].mean().sort_values().index
            labels = labels.map({old: new + 1 for new, old in enumerate(order)})
        table = pd.crosstab(labels, scores["volume_quartile"], normalize="index")
        fig.add_trace(go.Heatmap(z=table.to_numpy(), x=[f"Q{q}" for q in table.columns],
                                 y=[f"{'Group' if col == 1 else 'Type'} {i}" for i in table.index],
                                 colorscale=SEQUENTIAL, zmin=0, zmax=1, showscale=col == 2,
                                 text=(table.to_numpy() * 100).round().astype(int), texttemplate="%{text}%",
                                 colorbar={"title": {"text": "Share of<br>the row"}, "tickformat": ".0%",
                                           "thickness": 14},
                                 hovertemplate="%{y}, volume %{x}: %{z:.0%}<extra></extra>"), row=1, col=col)
        fig.update_xaxes(title_text="Volume quartile of the district (Q4 busiest)", row=1, col=col)
        fig.update_yaxes(autorange="reversed", showgrid=False, row=1, col=col)
    for ann in fig.layout.annotations:
        ann.font = {"size": 16, "color": INK_SECONDARY}
    fig.update_layout(height=430, hovermode="closest", margin={"t": 70})
    return fig


def fig_biplot(scores: pd.DataFrame, loadings: pd.DataFrame, explained: dict) -> go.Figure:
    """Districts on the first two principal components, coloured by type, with the family loadings."""
    fig = go.Figure()
    for t in sorted(scores["type"].unique()):
        s = scores[scores["type"] == t]
        fig.add_trace(go.Scatter(x=s["PC1"], y=s["PC2"], mode="markers", name=f"Type {t}",
                                 marker={"color": TYPE_COLOURS[(t - 1) % len(TYPE_COLOURS)], "size": 5, "opacity": 0.45},
                                 customdata=s["rd"], hovertemplate="District %{customdata}<extra></extra>"))
    # Arrows are stretched so the longest reaches the edge of the cloud; only their directions and
    # relative lengths matter. Families that barely load (under a quarter of the longest) stay unlabelled.
    length = np.hypot(loadings["PC1"], loadings["PC2"])
    angle = np.degrees(np.arctan2(loadings["PC2"], loadings["PC1"]))
    scale = 0.95 * np.abs(scores[["PC1", "PC2"]]).quantile(0.99).max() / length.max()
    labelled = length.index[length >= 0.25 * length.max()]
    for family, row in loadings.iterrows():
        x, y = row["PC1"] * scale, row["PC2"] * scale
        fig.add_annotation(x=x, y=y, ax=0, ay=0, xref="x", yref="y", axref="x", ayref="y", showarrow=True,
                           arrowhead=2, arrowwidth=1.8, arrowcolor=INK_SECONDARY, text="")
        if family not in labelled:
            continue
        # Two arrows within 15 degrees: the longer one's label goes above its tip, the shorter one's
        # below and nudged down, so neither label covers the other arrow.
        near = [g for g in labelled if g != family and abs((angle[family] - angle[g] + 180) % 360 - 180) < 15]
        shorter = bool(near) and length[family] < max(length[near])
        above = not shorter if near else y >= 0
        fig.add_annotation(x=x, y=y, text=f"<b>{SHORT_FAMILY.get(family, family)}</b>", showarrow=False,
                           xanchor="left" if x >= 0 else "right", yanchor="bottom" if above else "top",
                           yshift=-14 if shorter else 0,
                           font={"size": 14, "color": INK_SECONDARY})
    fig.update_xaxes(title_text=f"PC1 ({explained['PC1']:.0%} of variance)", zeroline=True, zerolinecolor=GRID)
    fig.update_yaxes(title_text=f"PC2 ({explained['PC2']:.0%})", zeroline=True, zerolinecolor=GRID,
                     scaleanchor="x", scaleratio=1)
    fig.update_layout(height=560, hovermode="closest")
    return fig


def _classes(values: pd.Series) -> tuple[pd.Series, list[str]]:
    """Seven symmetric classes around zero, in standard deviations of the scores."""
    sd = values.std()
    breaks = np.array([-np.inf, -2, -1, -1 / 3, 1 / 3, 1, 2, np.inf]) * sd
    names = ["below -2 SD", "-2 to -1 SD", "-1 to -1/3 SD", "near 0", "1/3 to 1 SD", "1 to 2 SD", "above 2 SD"]
    return pd.cut(values, breaks, labels=False), names


def _point_districts(fig, districts, colour_of, row=1, col=1):
    """Districts with no polygon, drawn at their centre."""
    pts = districts[~districts["has_polygon"]]
    if not pts.empty:
        fig.add_trace(go.Scatter(x=pts["cx"] / KM, y=pts["cy"] / KM, mode="markers", showlegend=False,
                                 marker={"color": [colour_of(r) for r in pts.itertuples()], "size": 7,
                                         "line": {"color": "white", "width": 0.5}},
                                 hoverinfo="skip"), row=row, col=col)


def fig_pc_maps(districts: pd.DataFrame, polygons: pd.DataFrame, explained: dict,
                ends: dict | None = None) -> go.Figure:
    """V2. PC1 and PC2 scores mapped on a diverging scale; grey districts have too few records."""
    ends = ends or {}
    titles = [f"<b>{pc}</b> ({explained[pc]:.0%} of variance)<br>{ends.get(pc, '')}" for pc in ["PC1", "PC2"]]
    fig = _map_grid(2, titles)
    poly = polygons.set_index("rd")
    for col, pc in enumerate(["PC1", "PC2"], start=1):
        fig.add_trace(_too_few(polygons, districts["rd"], showlegend=col == 1), row=1, col=col)
        cls, names = _classes(districts[pc])
        d = districts.assign(cls=cls.to_numpy())
        for c, name in enumerate(names):
            sub = d[(d["cls"] == c) & d["has_polygon"]]
            if len(sub):
                fig.add_trace(_filled(poly.loc[sub["rd"]].reset_index(), DIVERGING[c], name, f"c{c}",
                                      showlegend=col == 1), row=1, col=col)
        _point_districts(fig, d, lambda r: DIVERGING[int(r.cls)], col=col)
    _scale_bar(fig, 1, 1)
    _equal_axes(fig, [1, 2])
    fig.update_layout(height=760, margin={"l": 10, "r": 10, "t": 110, "b": 10},
                      legend={"title": {"text": "Score: "}, "y": -0.01, "yanchor": "top", "traceorder": "normal"})
    return fig


def describe_type(profile: pd.Series, n: int = 2) -> str:
    """Name a type by its mix only: the families most over- and under-represented against the city."""
    p = profile.sort_values()
    name = lambda f: SHORT_FAMILY.get(f, f).lower().replace(", ", "/")
    more = " and ".join(name(f) for i, f in enumerate(p.index[::-1][:n]) if p[f] > 0 and (i == 0 or p[f] >= 0.25))
    less = " and ".join(name(f) for i, f in enumerate(p.index[:n]) if p[f] < 0 and (i == 0 or p[f] <= -0.25))
    return f"more {more}; less {less}"


def fig_types(districts: pd.DataFrame, polygons: pd.DataFrame, profiles: pd.DataFrame) -> go.Figure:
    """V2. Map of district types (left) and each type's mix against the city mix (right)."""
    fig = _map_grid(2, ["<b>District types</b>", "<b>Mix against the city</b> (log2 of share ratio)"],
                    widths=[0.5, 0.5])
    fig.layout.annotations[1].update(y=1.06)
    poly = polygons.set_index("rd")
    fig.add_trace(_too_few(polygons, districts["rd"]), row=1, col=1)
    for t in sorted(districts["type"].unique()):
        sub = districts[(districts["type"] == t) & districts["has_polygon"]]
        colour = TYPE_COLOURS[(t - 1) % len(TYPE_COLOURS)]
        fig.add_trace(_filled(poly.loc[sub["rd"]].reset_index(), colour, f"Type {t}: {describe_type(profiles.loc[t])}"),
                      row=1, col=1)
    _point_districts(fig, districts, lambda r: TYPE_COLOURS[(int(r.type) - 1) % len(TYPE_COLOURS)])
    _scale_bar(fig, 1, 1)
    _equal_axes(fig, [1])

    z = profiles.T.to_numpy()  # families as rows, so their names read horizontally
    lim = float(np.abs(z).max())
    fig.add_trace(go.Heatmap(z=z, y=[SHORT_FAMILY.get(c, c) for c in profiles.columns],
                             x=[f"Type {t}" for t in profiles.index],
                             colorscale=DIVERGING_SCALE, zmid=0, zmin=-lim, zmax=lim, text=z.round(1),
                             texttemplate="%{text}", textfont={"size": 13},
                             colorbar={"title": {"text": "log2", "font": {"size": 14}}, "thickness": 12,
                                       "len": 0.5, "x": 1.0},
                             hovertemplate="%{y}, %{x}: %{z:.2f}<extra></extra>"), row=1, col=2)
    fig.update_xaxes(side="top", tickfont={"size": 15}, row=1, col=2)
    fig.update_yaxes(autorange="reversed", showgrid=False, tickfont={"size": 14}, row=1, col=2)
    fig.update_layout(height=700, margin={"l": 10, "r": 10, "t": 50, "b": 10},
                      legend={"y": -0.02, "yanchor": "top", "x": 0, "orientation": "v"})
    return fig


def fig_k_selection(selection: pd.DataFrame, k: int, threshold: float) -> go.Figure:
    """M2. Silhouette and bootstrap stability for each k; the chosen k is the largest stable one."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=selection["k"], y=selection["stability_ari"], mode="lines+markers",
                             name="Bootstrap stability (mean ARI)", line={"color": ADJUSTED, "width": 2.5}))
    fig.add_trace(go.Scatter(x=selection["k"], y=selection["silhouette"], mode="lines+markers",
                             name="Silhouette", line={"color": RAW, "width": 2.5}))
    fig.add_hline(y=threshold, line={"color": MUTED, "width": 1, "dash": "dot"},
                  annotation_text=f"stability {threshold}", annotation_position="bottom left")
    fig.add_vline(x=k, line={"color": HIGHLIGHT, "width": 2}, annotation_text=f"k = {k}",
                  annotation_position="top right", annotation_font_color=HIGHLIGHT)
    fig.update_xaxes(title_text="Number of types, k", dtick=1)
    fig.update_yaxes(title_text="Score", range=[0, 1.02])
    return fig


def pc_ends(loadings: pd.DataFrame, pc: str, n: int = 2) -> str:
    """What the two colours of a component map mean, read from its largest loadings."""
    s = loadings[pc].sort_values()
    name = lambda fams: " and ".join(SHORT_FAMILY.get(f, f).lower().replace(", ", "/") for f in fams)
    return f"blue: more {name(s.index[:n])}<br>orange: more {name(s.index[::-1][:n])}"


def fig_workflow() -> go.Figure:
    return workflow_figure(W2_ITERATIONS)


def export_all(out_dir, data) -> list:
    """Write every W2 PNG from the saved outputs; returns the paths written."""
    r = data.results()
    i1, i2 = r["iteration1"], r["iteration2"]
    stacks, polygons = data.coordinate_stacks(), data.polygons()
    radii = hotspots.FIGURE_RADII
    labels = {rad: data.dbscan_labels(rad, hotspots.FIGURE_MIN_RECORDS) for rad in radii}
    summaries = {rad: i1["dbscan_figure"][str(rad)] for rad in radii}
    scores = data.district_scores()
    districts = scores.merge(data.district_table()[["rd", "cx", "cy", "has_polygon"]], on="rd")
    profiles = pd.DataFrame(i2["type_profiles_log2"]).T
    profiles.index = profiles.index.astype(int)
    figures = {
        "w2_01_density": (fig_density(stacks, polygons), False),
        "w2_02_dbscan_radii": (fig_dbscan_three(stacks, labels, summaries, polygons), True),
        "w2_03_stacks": (fig_stacks(stacks, i1["top_stacks"]), True),
        "w2_04_counts_vs_mix": (fig_counts_vs_mix(scores, i2["nmi"]), True),
        "w2_05_biplot": (fig_biplot(scores, data.loadings(), i2["pca_explained"]), False),
        "w2_06_pc_maps": (fig_pc_maps(districts, polygons, i2["pca_explained"],
                                           {pc: pc_ends(data.loadings(), pc) for pc in ["PC1", "PC2"]}), True),
        "w2_07_types": (fig_types(districts, polygons, profiles), True),
        "w2_08_k_selection": (fig_k_selection(data.k_selection(), i2["k"], i2["stability_threshold"]), False),
        "w2_09_workflow": (fig_workflow(), True),
    }
    written = []
    for name, (fig, wide) in figures.items():
        path = out_dir / f"{name}.png"
        style.save_png(fig, path, wide=wide)
        written.append(path)
    return written

