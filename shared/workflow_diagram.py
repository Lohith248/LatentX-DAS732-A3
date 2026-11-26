"""Visual analytics workflow diagrams (Keim et al. 2008), drawn as on the board on 26 Nov 2026.

diamond: the four modules Data, Visualization, Model and Knowledge, with two-way edges, self-loops
and a "Feedback loop" edge from Knowledge back to Data.
unrolled: one row per iteration, each a chain such as Data -> Visualization -> Model ->
Visualization -> Knowledge. A thick edge labelled "Feedback loop" runs from each row's Knowledge
to the next row's (changed) Data, and the last row ends at Knowledge. Each member only supplies
the words: a list of iterations, each a list of (kind, text) steps.
"""
import math
import textwrap

import plotly.graph_objects as go
from plotly.subplots import make_subplots

from shared.style import ADJUSTED, HIGHLIGHT, INK, INK_SECONDARY, MODEL, MUTED, NAIVE

KIND_STYLE = {  # fill, border, title
    "data": ("#dfe3e8", INK_SECONDARY, "Data"),
    "view": ("#cde2fb", ADJUSTED, "Visualization"),
    "model": ("#c9eedf", MODEL, "Model"),
    "knowledge": ("#fde0cf", NAIVE, "Knowledge"),
}
STEP, BOX_W, ROW = 3.0, 2.5, 2.7  # column pitch, box width, row pitch (data units)
WRAP = 22                          # characters per line inside an unrolled box
FONT = 17
LINE_PX = 21                       # height of one text line in pixels

TEAM_ITERATIONS = [
    [("data", "Frozen LAPD file, 2020-2023, typed once"),
     ("view", "The one or two views that showed something"),
     ("model", "Fitted to the data as it is"),
     ("view", "View of the model's results and errors"),
     ("knowledge", "The model learned how the form is filled in")],
    [("data", "Data changed because of K1"),
     ("model", "Refitted on the changed data (optional)"),
     ("view", "Views of the changed data and the model"),
     ("knowledge", "What the records show once the artefact is removed")],
]


def wrap(text: str, width: int = WRAP) -> str:
    """Break a label into short lines so it stays inside its box."""
    return "<br>".join(textwrap.wrap(text, width, break_long_words=False)) or text


def _refs(col: int) -> dict:
    x, y = ("x", "y") if col == 1 else (f"x{col}", f"y{col}")
    return {"xref": x, "yref": y, "axref": x, "ayref": y}


def _arrow(fig, x0, y0, x1, y1, col, color=MUTED, width=1.8, head=2):
    fig.add_annotation(x=x1, y=y1, ax=x0, ay=y0, showarrow=True, arrowhead=head, arrowsize=1.1,
                       arrowwidth=width, arrowcolor=color, text="", **_refs(col))


def _line(fig, points, col, color, width):
    path = "M " + " L ".join(f"{x},{y}" for x, y in points)
    r = _refs(col)
    fig.add_shape(type="path", path=path, xref=r["xref"], yref=r["yref"], line={"color": color, "width": width})


def _draw_unrolled(fig, iterations, col, px_per_unit, width=WRAP):
    """One row per iteration, in the axes of subplot column col."""
    r = _refs(col)
    line_h = LINE_PX / px_per_unit
    boxes = []  # per row: list of (x, y, half height)
    for i, steps in enumerate(iterations):
        y = -i * ROW
        row = []
        for j, (kind, text) in enumerate(steps):
            x = j * STEP
            fill, border, title = KIND_STYLE[kind]
            if kind in ("knowledge", "model"):
                title = f"{title} {'K' if kind == 'knowledge' else 'M'}{i + 1}"
            elif kind == "data" and i > 0:
                title = "Changed data"
            label = f"<b>{title}</b><br>{wrap(text, width)}"
            half = ((label.count("<br>") + 1) * line_h + 0.22) / 2
            fig.add_shape(type="rect", x0=x - BOX_W / 2, x1=x + BOX_W / 2, y0=y - half, y1=y + half,
                          xref=r["xref"], yref=r["yref"], fillcolor=fill, line={"color": border, "width": 2})
            fig.add_annotation(x=x, y=y, text=label, showarrow=False, xref=r["xref"], yref=r["yref"],
                               font={"size": FONT, "color": INK})
            row.append((x, y, half))
        for (xa, ya, _), (xb, yb, _) in zip(row, row[1:]):
            _arrow(fig, xa + BOX_W / 2, ya, xb - BOX_W / 2, yb, col)
        fig.add_annotation(x=0.15, y=y + 0.95, text=f"<b>Iteration {i + 1}</b>",
                           showarrow=False, xanchor="left", xref=r["xref"], yref=r["yref"],
                           font={"size": FONT + 1, "color": INK_SECONDARY})
        boxes.append(row)
    for upper, lower in zip(boxes, boxes[1:]):  # Knowledge -> changed Data, as an elbow
        (kx, ky, kh), (dx, dy, dh) = upper[-1], lower[0]
        mid = ky - ROW / 2 + 0.05
        _line(fig, [(kx, ky - kh), (kx, mid), (dx, mid), (dx, mid - 0.05)], col, HIGHLIGHT, 5)
        _arrow(fig, dx, mid - 0.05, dx, dy + dh, col, HIGHLIGHT, 5, head=2)
        fig.add_annotation(x=(kx + dx) / 2, y=mid, text="<b>Feedback loop</b>", showarrow=False,
                           xref=r["xref"], yref=r["yref"], bgcolor="white",
                           font={"size": FONT + 3, "color": HIGHLIGHT})


def workflow_figure(iterations: list) -> go.Figure:
    """The unrolled workflow of one member: a list of iterations of (kind, text) steps."""
    height, margin = 560, 10
    fig = make_subplots(rows=1, cols=1)
    (x0, x1), (y0, y1) = _extent(iterations)
    px_per_unit = (height - 2 * margin) / (y1 - y0)
    _draw_unrolled(fig, iterations, 1, px_per_unit)
    _finish(fig, height, margin, [((x0, x1), (y0, y1))])
    return fig


def _extent(iterations):
    n_cols = max(len(s) for s in iterations)
    return (-BOX_W / 2 - 0.1, (n_cols - 1) * STEP + BOX_W / 2 + 0.1), (-(len(iterations) - 1) * ROW - 1.0, 1.3)


def _finish(fig, height, margin, ranges):
    for k, ((x0, x1), (y0, y1)) in enumerate(ranges, start=1):
        fig.update_xaxes(visible=False, range=[x0, x1], row=1, col=k)
        fig.update_yaxes(visible=False, range=[y0, y1], showgrid=False, row=1, col=k)
    fig.update_layout(height=height, margin={"l": margin, "r": margin, "t": margin, "b": margin},
                      hovermode=False, showlegend=False)


# The diamond: ellipse centres and semi-axes, laid out as on the board.
DIAMOND = {"Data": (0.0, 0.0), "Visualization": (2.5, 1.45), "Model": (2.5, -1.45), "Knowledge": (5.0, 0.0)}
ELL_A, ELL_B = 0.98, 0.38
DIAMOND_EDGES = [("Data", "Visualization"), ("Data", "Model"), ("Visualization", "Knowledge"),
                 ("Model", "Knowledge"), ("Visualization", "Model")]
SELF_LOOP_ANGLE = {"Data": 135, "Visualization": 90, "Model": 270, "Knowledge": 45}  # degrees


def _on_ellipse(node, dx, dy):
    """Point on the node's ellipse in direction (dx, dy)."""
    cx, cy = DIAMOND[node]
    t = 1 / math.sqrt((dx / ELL_A) ** 2 + (dy / ELL_B) ** 2)
    return cx + t * dx, cy + t * dy


def _draw_diamond(fig, col):
    r = _refs(col)
    fills = {"Data": "data", "Visualization": "view", "Model": "model", "Knowledge": "knowledge"}
    for a, b in DIAMOND_EDGES:  # two parallel arrows, one each way
        (ax_, ay_), (bx, by) = DIAMOND[a], DIAMOND[b]
        dx, dy = bx - ax_, by - ay_
        n = math.hypot(dx, dy)
        ox, oy = -dy / n * 0.09, dx / n * 0.09
        sx, sy = _on_ellipse(a, dx, dy)
        ex, ey = _on_ellipse(b, -dx, -dy)
        _arrow(fig, sx + ox, sy + oy, ex + ox, ey + oy, col)
        _arrow(fig, ex - ox, ey - oy, sx - ox, sy - oy, col)
    for node, deg in SELF_LOOP_ANGLE.items():  # small loop outside each module
        th, d = math.radians(deg), math.radians(28)
        cx, cy = DIAMOND[node]
        p1 = _on_ellipse(node, math.cos(th - d), math.sin(th - d))
        p2 = _on_ellipse(node, math.cos(th + d), math.sin(th + d))
        c1 = (cx + 1.9 * (p1[0] - cx), cy + 2.6 * (p1[1] - cy))
        c2 = (cx + 1.9 * (p2[0] - cx), cy + 2.6 * (p2[1] - cy))
        fig.add_shape(type="path", path=f"M {p1[0]},{p1[1]} C {c1[0]},{c1[1]} {c2[0]},{c2[1]} {p2[0]},{p2[1]}",
                      xref=r["xref"], yref=r["yref"], line={"color": MUTED, "width": 1.6})
        _arrow(fig, p2[0] + 0.12 * (c2[0] - p2[0]), p2[1] + 0.12 * (c2[1] - p2[1]), p2[0], p2[1], col)
    for node, (x, y) in DIAMOND.items():
        fill, border, _ = KIND_STYLE[fills[node]]
        fig.add_shape(type="circle", x0=x - ELL_A, x1=x + ELL_A, y0=y - ELL_B, y1=y + ELL_B,
                      xref=r["xref"], yref=r["yref"], fillcolor=fill, line={"color": border, "width": 2})
        fig.add_annotation(x=x, y=y, text=f"<b>{node}</b>", showarrow=False, xref=r["xref"], yref=r["yref"],
                           font={"size": FONT + 1, "color": INK})
    (kx, ky), (dx, dy) = DIAMOND["Knowledge"], DIAMOND["Data"]
    low = -2.45
    _line(fig, [(kx, ky - ELL_B), (kx, low), (dx, low), (dx, low + 0.05)], col, HIGHLIGHT, 5)
    _arrow(fig, dx, low + 0.05, dx, dy - ELL_B, col, HIGHLIGHT, 5)
    fig.add_annotation(x=(kx + dx) / 2, y=low, text="<b>Feedback loop</b>", showarrow=False, yshift=-16,
                       xref=r["xref"], yref=r["yref"], font={"size": FONT + 3, "color": HIGHLIGHT})
    return (-1.3, 6.3), (-2.95, 2.35)


def team_figure() -> go.Figure:
    """Left: the diamond as drawn on the board. Right: the same loop unrolled, as every workflow fills it in."""
    height, margin = 600, 10
    fig = make_subplots(rows=1, cols=2, column_widths=[0.33, 0.67], horizontal_spacing=0.03,
                        subplot_titles=["<b>The diamond</b>", "<b>Unrolled</b>"])
    dx, dy = _draw_diamond(fig, 1)
    (x0, x1), (y0, y1) = _extent(TEAM_ITERATIONS)
    px_per_unit = (height - 2 * margin - 40) / (y1 - y0)
    _draw_unrolled(fig, TEAM_ITERATIONS, 2, px_per_unit, width=16)
    _finish(fig, height, margin, [(dx, dy), ((x0, x1), (y0, y1))])
    fig.update_layout(margin={"t": 45})
    for a in fig.layout.annotations[:2]:
        a.font = {"size": FONT + 4, "color": INK_SECONDARY}
    return fig
