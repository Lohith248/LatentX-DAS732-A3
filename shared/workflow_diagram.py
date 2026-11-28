"""Visual analytics workflow diagrams (Keim et al. 2008), drawn in TikZ as on the board on 26 Nov 2026.

diamond: the four modules Data, Visualization, Model and Knowledge, with two-way edges, self-loops
and a "Feedback loop" edge from Knowledge back to Data.
unrolled: one row per iteration, each a chain such as Data -> Visualization -> Model ->
Visualization -> Knowledge. A thick edge labelled "Feedback loop" runs from each row's Knowledge
to the next row's (changed) Data, and the last row ends at Knowledge. Each member only supplies
the words: a list of iterations, each a list of (kind, text) steps.

workflow_figure() and team_figure() return standalone LaTeX. save() compiles it with pdflatex into a
vector PDF (the report includes it, so the text is in the report's own font) and a 300 dpi PNG
beside it (images/ folder and the app).
"""
import math
import shutil
import subprocess
import tempfile
from pathlib import Path

from shared.style import ADJUSTED, HIGHLIGHT, INK, INK_SECONDARY, MODEL, MUTED, NAIVE

KIND_STYLE = {"data": ("Data", "cdata"), "view": ("Visualization", "cview"),
              "model": ("Model", "cmodel"), "knowledge": ("Knowledge", "cknow")}
GAP = 1.25  # cm between two rows; the feedback loop runs in its middle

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

COLOURS = [("cdata", INK_SECONDARY), ("cview", ADJUSTED), ("cmodel", MODEL), ("cknow", NAIVE),
           ("accent", HIGHLIGHT), ("ink", INK), ("muted", MUTED)]
PREAMBLE = r"""\documentclass[border=3pt]{standalone}
\usepackage{mathptmx}
\usepackage{tikz}
\usetikzlibrary{arrows.meta,calc,shapes.geometric}
""" + "".join(rf"\definecolor{{{n}}}{{HTML}}{{{c[1:]}}}" + "\n" for n, c in COLOURS) + r"""\tikzset{
  step/.style={draw=#1, fill=#1!10, line width=0.8pt, rounded corners=2.5pt, align=flush center,
               inner sep=3pt, font=\footnotesize, text=ink},
  module/.style={ellipse, draw=#1, fill=#1!10, line width=0.8pt, inner xsep=1pt, inner ysep=2.5pt,
                 font=\small\bfseries, text=ink},
  flow/.style={-{Stealth[length=2mm]}, line width=0.7pt, draw=muted},
  feedback/.style={-{Stealth[length=3.2mm, width=2.6mm]}, line width=2pt, draw=accent},
  looplabel/.style={fill=white, inner xsep=3pt, text=accent, font=\small\bfseries},
  rowlabel/.style={font=\footnotesize\bfseries, text=cdata, inner sep=1pt},
}
\newsavebox{\stepbox}
% \measure{length}{width}{text}: grow the length to the height of the text set in a box of that width.
% Done before the picture: inside tikzpicture the font is \nullfont and every text measures as one line.
\newcommand{\measure}[3]{\sbox{\stepbox}{\parbox{#2}{\centering\footnotesize #3}}%
  \ifdim\dimexpr\ht\stepbox+\dp\stepbox\relax>#1\setlength{#1}{\dimexpr\ht\stepbox+\dp\stepbox\relax}\fi}
\begin{document}
\hyphenpenalty=10000\exhyphenpenalty=10000
"""
BEGIN = "\\begin{tikzpicture}\n"
END = "\\end{tikzpicture}\n\\end{document}\n"


def _tex(text: str) -> str:
    return text.replace("%", r"\%").replace("&", r"\&")


def _title(kind: str, i: int, first: bool) -> str:
    title = KIND_STYLE[kind][0]
    if kind in ("knowledge", "model"):
        return f"{title} {'K' if kind == 'knowledge' else 'M'}{i + 1}"
    return "Changed data" if kind == "data" and i > 0 and first else title


def unrolled(iterations: list, width_cm: float = 2.9, pitch_cm: float = 3.55, x0: float = 0.0,
             top: float = 0.0) -> tuple[str, str]:
    """(measurements for before the picture, TikZ body): one row per iteration, and the Feedback loop
    from each Knowledge to the next Data. Every box in a row gets the height of the row's tallest text."""
    pre, out = [], []
    for i, steps in enumerate(iterations):
        h = "\\rowh" + "ABCDEFGH"[i]
        texts = [rf"{{\small\bfseries {_title(kind, i, j == 0)}}}\\ {_tex(text)}" for j, (kind, text) in enumerate(steps)]
        pre.append(rf"\newlength{{{h}}}" + "".join(rf"\measure{{{h}}}{{{width_cm}cm}}{{{t}}}" for t in texts))
        out.append(rf"\coordinate (row{i}) at (0,{top});" if i == 0 else
                   rf"\coordinate (row{i}) at ($(r{i - 1}n0.south)+(0,-{GAP})$);")
        for j, ((kind, _), text) in enumerate(zip(steps, texts)):
            out.append(rf"\node[step={KIND_STYLE[kind][1]}, text width={width_cm}cm, minimum height={h}+6pt, "
                       rf"anchor=north] (r{i}n{j}) at ({x0 + j * pitch_cm:.2f},0 |- row{i}) {{{text}}};")
            if j:
                out.append(rf"\draw[flow] (r{i}n{j - 1}.east) -- (r{i}n{j}.west);")
        out.append(rf"\node[rowlabel, anchor=south west] at ($(r{i}n0.north west)+(0,0.08)$) {{Iteration {i + 1}}};"
                   if i == 0 else
                   rf"\node[rowlabel, anchor=south west] at ($(r{i}n0.north)+(0.22,0.08)$) {{Iteration {i + 1}}};")
        if i:
            k = f"r{i - 1}n{len(iterations[i - 1]) - 1}"
            out.append(rf"\draw[feedback] ({k}.south) -- ++(0,-{GAP / 2:.3f}) -| (r{i}n0.north) "
                       rf"node[looplabel, pos=0.25] {{Feedback loop}};")
    return "\n".join(pre) + "\n", "\n".join(out) + "\n"


def workflow_figure(iterations: list) -> str:
    """The unrolled workflow of one member, as standalone LaTeX."""
    pre, body = unrolled(iterations)
    return PREAMBLE + pre + BEGIN + body + END


# The diamond: ellipse centres (cm) as on the board; Visualization-Model is Keim et al.'s extra edge.
DIAMOND = {"Data": (0.0, 0.0, "cdata"), "Visualization": (2.55, 1.55, "cview"),
           "Model": (2.55, -1.55, "cmodel"), "Knowledge": (5.1, 0.0, "cknow")}
DIAMOND_EDGES = [("Data", "Visualization"), ("Data", "Model"), ("Visualization", "Knowledge"),
                 ("Model", "Knowledge"), ("Visualization", "Model")]
SELF_LOOP = {"Data": 135, "Visualization": 90, "Model": 270, "Knowledge": 45}  # degrees


def diamond() -> str:
    out = []
    for name, (x, y, colour) in DIAMOND.items():
        out.append(rf"\node[module={colour}] ({name[:3]}) at ({x},{y}) {{{name}}};")
    for a, b in DIAMOND_EDGES:  # two parallel arrows, one each way
        (ax, ay, _), (bx, by, _) = DIAMOND[a], DIAMOND[b]
        n = math.hypot(bx - ax, by - ay)
        ox, oy = -(by - ay) / n * 0.09, (bx - ax) / n * 0.09
        out.append(rf"\draw[flow, transform canvas={{shift={{({ox:.3f},{oy:.3f})}}}}] ({a[:3]}) -- ({b[:3]});")
        out.append(rf"\draw[flow, transform canvas={{shift={{({-ox:.3f},{-oy:.3f})}}}}] ({b[:3]}) -- ({a[:3]});")
    for name, d in SELF_LOOP.items():
        out.append(rf"\draw[flow] ({name[:3]}.{d + 22}) .. controls +({d + 35}:0.75) and +({d - 35}:0.75) "
                   rf".. ({name[:3]}.{d - 22});")
    out.append(r"\draw[feedback] (Kno.south) -- ++(0,-2.55) -| (Dat.south) "
               r"node[looplabel, pos=0.25] {Feedback loop};")
    return "\n".join(out) + "\n"


def team_figure() -> str:
    """Left: the diamond as drawn on the board. Right: the same loop unrolled, as every workflow fills it in."""
    pre, flow = unrolled(TEAM_ITERATIONS, width_cm=2.15, pitch_cm=2.6, x0=7.6, top=1.75)
    body = (diamond()
            + r"\node[font=\small\bfseries, text=cdata] at (2.55,2.75) {The diamond};" + "\n" + flow
            + r"\node[font=\small\bfseries, text=cdata] at (12.8,2.75) {Unrolled};" + "\n")
    return PREAMBLE + pre + BEGIN + body + END


def save(tex: str, png: Path) -> Path:
    """Compile to png.with_suffix('.pdf') and a 300 dpi PNG at png. Needs pdflatex and pdftoppm."""
    png = Path(png)
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "diagram.tex"
        src.write_text(tex, encoding="utf-8")
        run = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", src.name],
                             cwd=tmp, capture_output=True, text=True)
        if run.returncode:
            raise RuntimeError(f"pdflatex failed for {png.name}:\n{run.stdout[-2000:]}")
        shutil.copyfile(Path(tmp) / "diagram.pdf", png.with_suffix(".pdf"))
    subprocess.run(["pdftoppm", "-r", "300", "-png", "-singlefile", str(png.with_suffix(".pdf")),
                    str(png.with_suffix(""))], check=True)
    return png
