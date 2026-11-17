"""One plotly look for the whole team, and colours whose meaning is fixed across every figure.

Figures carry no title (the LaTeX caption does); axes and legends are labelled with units.
Sizes are chosen for an IEEE two-column page: a 700 px wide figure prints at one column
(about 3.5 in), a 1400 px one across both, so fonts of 17-20 px print at roughly 6-7 pt.
Colours come from a validated colour-blind-safe palette (blue, orange, aqua pass all-pairs);
RAW is a deliberate neutral grey so the untouched data never competes with the finding.
"""
from pathlib import Path

import plotly.graph_objects as go
import plotly.io as pio

RAW = "#7d7c77"          # untouched data: neutral grey
ADJUSTED = "#2a78d6"     # de-heaped / transformed data: blue
NAIVE = "#eb6834"        # the naive strawman: orange
MODEL = "#1a9e70"        # model output and forecasts: aqua
FORECAST = MODEL
HIGHLIGHT = "#c2185b"    # the heap day, the 7 March line, the finding: deep magenta
INK = "#0b0b0b"
INK_SECONDARY = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
BAND = "rgba(26, 158, 112, 0.15)"  # light MODEL tint for forecast intervals

# Stable crime-family colours: eight validated hues, a brown for the ninth, grey for "Other".
FAMILY_COLOURS = {
    "Aggravated assault, robbery & homicide": "#2a78d6",
    "Burglary": "#eb6834",
    "Identity theft & fraud": "#1baf7a",
    "Other theft": "#eda100",
    "Sex offences": "#e87ba4",
    "Simple assault": "#008300",
    "Theft from vehicle": "#6250d6",
    "Vandalism": "#e34948",
    "Vehicle theft": "#9a6b3f",
    "Other": "#898781",
}

# Short names for axis labels; full names stay in legends and text.
SHORT_FAMILY = {"Aggravated assault, robbery & homicide": "Assault, robbery, homicide",
                "Identity theft & fraud": "Identity theft, fraud"}

# Diverging (blue = less, orange = more, light grey in the middle) and sequential (light to dark blue).
DIVERGING = ["#1d4f91", "#4a86d4", "#a9c8ee", "#f2f1ec", "#f6b98f", "#eb6834", "#a8401a"]
DIVERGING_SCALE = [[i / (len(DIVERGING) - 1), c] for i, c in enumerate(DIVERGING)]
SEQUENTIAL = [[0, "#e6eef9"], [0.5, "#4a86d4"], [1, "#0d2a52"]]

SINGLE = {"width": 700, "height": 430}
WIDE = {"width": 1400, "height": 520}
EXPORT_SCALE = 2

pio.templates["latentx"] = go.layout.Template(layout=go.Layout(
    font={"family": "Arial, Helvetica, sans-serif", "size": 18, "color": INK},
    paper_bgcolor="white", plot_bgcolor="white",
    colorway=[ADJUSTED, NAIVE, MODEL, HIGHLIGHT, RAW],
    margin={"l": 80, "r": 20, "t": 20, "b": 70},
    xaxis={"showgrid": False, "linecolor": "#c3c2b7", "ticks": "outside", "tickcolor": "#c3c2b7",
           "tickfont": {"size": 16, "color": INK_SECONDARY}, "zeroline": False, "automargin": True},
    yaxis={"showgrid": True, "gridcolor": GRID, "linecolor": "#c3c2b7", "zeroline": False,
           "tickfont": {"size": 16, "color": INK_SECONDARY}, "automargin": True},
    legend={"font": {"size": 16}, "bgcolor": "rgba(255,255,255,0.8)", "orientation": "h",
            "yanchor": "bottom", "y": 1.02, "xanchor": "left", "x": 0},
    hovermode="x unified",
))
pio.templates.default = "latentx"


def save_png(fig: go.Figure, path: Path, wide: bool = False) -> None:
    """Export at the team size (single or two-column) and 2x scale via kaleido."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    size = WIDE if wide else SINGLE
    fig.write_image(path, width=size["width"], height=fig.layout.height or size["height"], scale=EXPORT_SCALE)
