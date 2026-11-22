"""The unrolled visual-analytics diamond (Keim et al. 2008), drawn the same way for every workflow.

Layout is fixed, left to right: iteration 1 (D0 -> T1 -> D1 -> V1 / M1 -> K1), the feedback
loop, iteration 2 (T2 -> D2 -> V2 / M2 -> K2). Each member only supplies the words.
"""
import textwrap

import plotly.graph_objects as go

from shared.style import ADJUSTED, HIGHLIGHT, INK, INK_SECONDARY, MODEL, MUTED, NAIVE

# Node id -> (x, y, kind). Models sit above their views; transformations sit on the data line.
NODES = {
    "D0": (0.0, 0.0, "data"), "T1": (1.4, 0.0, "transform"), "D1": (2.8, 0.0, "data"),
    "M1": (4.6, 0.95, "model"), "V1": (4.6, -0.95, "view"), "K1": (6.4, 0.0, "knowledge"),
    "T2": (8.7, 0.0, "transform"), "D2": (10.1, 0.0, "data"),
    "M2": (11.9, 0.95, "model"), "V2": (11.9, -0.95, "view"), "K2": (13.7, 0.0, "knowledge"),
}
# (from, to, edge label)
EDGES = [
    ("D0", "T1", ""), ("T1", "D1", ""), ("D1", "V1", "mapping"), ("D1", "M1", "data mining"),
    ("M1", "V1", "model visualization"), ("V1", "K1", ""), ("M1", "K1", ""),
    ("T2", "D2", ""), ("D2", "V2", "mapping"), ("D2", "M2", "data mining"),
    ("M2", "V2", "model visualization"), ("V2", "K2", ""), ("M2", "K2", ""),
]
KIND_STYLE = {  # fill, text colour, legend name
    "data": ("#dfe3e8", INK, "Data"),
    "transform": ("#ffffff", INK, "Transformation"),
    "view": ("#cde2fb", INK, "View"),
    "model": ("#c9eedf", INK, "Model"),
    "knowledge": ("#fde0cf", INK, "Knowledge"),
}
KIND_BORDER = {"data": INK_SECONDARY, "transform": INK_SECONDARY, "view": ADJUSTED,
               "model": MODEL, "knowledge": NAIVE}
BOX_W, BOX_H = 1.2, 0.72
WRAP = 13  # characters per line inside a box
LINE_H = 0.125  # height of one 14 px text line in y units at the default figure size

TEAM_LABELS = {
    "D0": "D0 Frozen LAPD CSV", "T1": "T1 Clean, type, family map", "D1": "D1 Incident table",
    "V1": "V1 First views", "M1": "M1 First model",
    "K1": "K1 The model learned an artefact", "T2": "T2 Significant transformation",
    "D2": "D2 Transformed data", "V2": "V2 Second views", "M2": "M2 Second model", "K2": "K2 Knowledge",
}


def wrap(text: str) -> str:
    """Break a label into short lines so it stays inside its box."""
    return "<br>".join(textwrap.wrap(text, WRAP, break_long_words=False)) or text


def edge_points(a: str, b: str) -> tuple[float, float, float, float]:
    """Start and end points on the box borders, so arrows touch boxes instead of their centres."""
    (x0, y0, _), (x1, y1, _) = NODES[a], NODES[b]
    if abs(x1 - x0) < 1e-9:  # vertical: model above view
        sign = 1 if y1 > y0 else -1
        return x0, y0 + sign * BOX_H / 2, x1, y1 - sign * BOX_H / 2
    sx = 1 if x1 > x0 else -1
    return x0 + sx * BOX_W / 2, y0, x1 - sx * BOX_W / 2, y1


def workflow_figure(labels: dict) -> go.Figure:
    """Draw the unrolled diamond with the given node texts (missing ids fall back to the id)."""
    fig = go.Figure()
    bands = [(-0.75, 7.15, "Iteration 1"), (7.95, 14.45, "Iteration 2")]
    for x0, x1, name in bands:
        fig.add_shape(type="rect", x0=x0, x1=x1, y0=-1.6, y1=1.6, line={"width": 0},
                      fillcolor="#f4f4f1", layer="below")
        fig.add_annotation(x=x0 + 0.1, y=1.58, text=f"<b>{name}</b>", showarrow=False,
                           xanchor="left", yanchor="top", font={"size": 17, "color": INK_SECONDARY})

    for a, b, text in EDGES:
        x0, y0, x1, y1 = edge_points(a, b)
        fig.add_annotation(x=x1, y=y1, ax=x0, ay=y0, xref="x", yref="y", axref="x", ayref="y",
                           showarrow=True, arrowhead=2, arrowsize=1.2, arrowwidth=1.6, arrowcolor=MUTED, text="")
        if text:
            vertical = abs(x1 - x0) < 1e-9
            fig.add_annotation(x=(x0 + x1) / 2 + (0.08 if vertical else 0), y=(y0 + y1) / 2,
                               text=text.replace(" ", "<br>") if vertical else text,
                               showarrow=False, xanchor="left" if vertical else "center",
                               font={"size": 13, "color": INK_SECONDARY},
                               textangle=0, bgcolor="rgba(244,244,241,0.9)")

    # The feedback loop: thick, coloured and labelled, from K1 forward into T2.
    x0, y0, x1, y1 = edge_points("K1", "T2")
    fig.add_annotation(x=x1, y=y1, ax=x0, ay=y0, xref="x", yref="y", axref="x", ayref="y",
                       showarrow=True, arrowhead=2, arrowsize=1, arrowwidth=5, arrowcolor=HIGHLIGHT, text="")
    fig.add_annotation(x=(x0 + x1) / 2, y=0.22, text="<b>Feedback<br>loop</b>", showarrow=False,
                       font={"size": 15, "color": HIGHLIGHT})

    for node, (x, y, kind) in NODES.items():
        fill, colour, _ = KIND_STYLE[kind]
        dash = "dot" if kind == "transform" else "solid"
        text = wrap(labels.get(node, node))
        # A long label grows its box vertically (about LINE_H per line) instead of overflowing.
        half = max(BOX_H, (text.count("<br>") + 1) * LINE_H + 0.12) / 2
        fig.add_shape(type="rect", x0=x - BOX_W / 2, x1=x + BOX_W / 2, y0=y - half, y1=y + half,
                      fillcolor=fill, line={"color": KIND_BORDER[kind], "width": 1.6, "dash": dash})
        fig.add_annotation(x=x, y=y, text=text, showarrow=False, font={"size": 14, "color": colour})

    for kind, (fill, _, name) in KIND_STYLE.items():  # legend entries for the five box kinds
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name=name,
                                 marker={"symbol": "square", "size": 16, "color": fill,
                                         "line": {"color": KIND_BORDER[kind], "width": 1.5}}))
    fig.update_xaxes(visible=False, range=[-0.8, 14.5])
    fig.update_yaxes(visible=False, range=[-1.65, 1.65], showgrid=False)
    fig.update_layout(height=520, margin={"l": 10, "r": 10, "t": 50, "b": 10}, hovermode=False,
                      legend={"y": 1.0, "yanchor": "bottom"})
    return fig
