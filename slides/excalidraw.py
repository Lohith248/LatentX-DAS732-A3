"""Excalidraw scenes for the video deck: writes real .excalidraw files and renders them to SVG and PNG.

The scenes are plain Excalidraw JSON (type "excalidraw", version 2): Excalifont (fontFamily 5), roughness 1,
strokeWidth 2, ink #1e1e1e, arrows bound to their shapes. They open and edit at excalidraw.com.
Rendering is done here (rough double strokes and the real Excalifont file) because running the
Excalidraw library in a headless browser was not available on this machine.

Run: python slides/excalidraw.py   (Pillow only)
Scene units are slide pixels at 1920x1080. PNGs are written at 3x, plus one PNG per animation layer.
"""
import base64
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "diagrams"
FONT_FILE = OUT / "fonts" / "Excalifont-Regular.woff2"
INK, MAG, WHITE = "#1e1e1e", "#c2185b", "#ffffff"
LH = 1.25  # Excalifont line height in Excalidraw


def font(size):
    return ImageFont.truetype(str(FONT_FILE), int(round(size)))


def text_w(s, size):
    return max(font(size).getlength(line) for line in s.split("\n"))


def wrap(s, size, width):
    lines, cur = [], ""
    for w in s.split():
        t = (cur + " " + w).strip()
        if text_w(t, size) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return "\n".join(lines)


class Scene:
    def __init__(self, name, seed=7):
        self.name, self.els, self.layer = name, [], {}
        self.rng = random.Random(seed)
        self.n = 0

    def _id(self, prefix):
        self.n += 1
        return f"{self.name}-{prefix}{self.n}"

    def _base(self, kind, x, y, w, h, layer, **kw):
        el = {"id": kw.pop("id", None) or self._id(kind[:2]), "type": kind, "x": x, "y": y, "width": w, "height": h,
              "angle": 0, "strokeColor": INK, "backgroundColor": "transparent", "fillStyle": "solid",
              "strokeWidth": 2, "strokeStyle": "solid", "roughness": 1, "opacity": 100, "groupIds": [],
              "frameId": None, "roundness": None, "seed": self.rng.randint(1, 2**31 - 1), "version": 1,
              "versionNonce": self.rng.randint(1, 2**31 - 1), "isDeleted": False, "boundElements": [],
              "updated": 1, "link": None, "locked": False}
        el.update(kw)
        self.els.append(el)
        self.layer[el["id"]] = layer
        return el

    def text(self, cx, y, s, size, color=INK, layer="all", align="center", group=None, cy=None):
        w, n = text_w(s, size), s.count("\n") + 1
        h = n * size * LH
        x = cx - w / 2 if align == "center" else cx
        if cy is not None:
            y = cy - h / 2
        return self._base("text", x, y, w, h, layer, strokeColor=color, text=s, originalText=s, fontSize=size,
                          fontFamily=5, textAlign=align, verticalAlign="top", containerId=None, lineHeight=LH,
                          autoResize=True, groupIds=[group] if group else [])

    def node(self, cx, cy, w, h, title, body=None, layer="all", shape="rectangle", fill=None, t_size=44,
             b_size=36, color=None):
        group = self._id("g")
        kw = {"roundness": {"type": 3}} if shape == "rectangle" else {}
        if fill:
            kw.update(backgroundColor=fill, fillStyle="solid", strokeColor=fill)
        box = self._base(shape, cx - w / 2, cy - h / 2, w, h, layer, groupIds=[group], **kw)
        tc = color or (WHITE if fill else INK)
        body_s = wrap(body, b_size, w - 40) if body else None
        th = t_size * LH
        bh = (body_s.count("\n") + 1) * b_size * LH if body_s else 0
        top = cy - (th + bh + (6 if body_s else 0)) / 2
        self.text(cx, top, title, t_size, tc, layer, group=group)
        if body_s:
            self.text(cx, top + th + 6, body_s, b_size, tc, layer, group=group)
        return box

    @staticmethod
    def needed_h(w, title, body, t_size=44, b_size=36):
        n = wrap(body, b_size, w - 40).count("\n") + 1 if body else 0
        return t_size * LH + (n * b_size * LH + 6 if body else 0) + 44

    def arrow(self, pts, a=None, b=None, color=INK, layer="all", start_head=False, curved=False, width=2):
        x0, y0 = pts[0]
        rel = [[px - x0, py - y0] for px, py in pts]
        xs, ys = [p[0] for p in rel], [p[1] for p in rel]
        el = self._base("arrow", x0, y0, max(xs) - min(xs), max(ys) - min(ys), layer, strokeColor=color,
                        strokeWidth=width, points=rel, lastCommittedPoint=None,
                        startBinding={"elementId": a["id"], "focus": 0, "gap": 8} if a else None,
                        endBinding={"elementId": b["id"], "focus": 0, "gap": 8} if b else None,
                        startArrowhead="arrow" if start_head else None, endArrowhead="arrow",
                        roundness={"type": 2} if curved else None, elbowed=False)
        for shp in (a, b):
            if shp is not None and {"id": el["id"], "type": "arrow"} not in shp["boundElements"]:
                shp["boundElements"].append({"id": el["id"], "type": "arrow"})
        return el

    # ---------- output ----------
    def save(self, path=None):
        path = path or OUT / f"{self.name}.excalidraw"
        doc = {"type": "excalidraw", "version": 2, "source": "https://excalidraw.com", "elements": self.els,
               "appState": {"viewBackgroundColor": "#ffffff", "gridSize": None}, "files": {}}
        path.write_text(json.dumps(doc, indent=1), encoding="utf-8")
        return path


# ---------- rough geometry ----------
def _noise(rng, n, amp):
    a1, a2, f1, f2 = rng.uniform(0, 6.3), rng.uniform(0, 6.3), rng.uniform(0.6, 1.6), rng.uniform(1.6, 3.2)
    return [amp * (0.7 * math.sin(6.283 * f1 * i / max(n, 1) + a1) + 0.3 * math.sin(6.283 * f2 * i / max(n, 1) + a2))
            for i in range(n)]


def _resample(pts, step=4.0):
    out = [pts[0]]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        k = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        out += [(x0 + (x1 - x0) * i / k, y0 + (y1 - y0) * i / k) for i in range(1, k + 1)]
    return out


def _rough(pts, rng, closed, amp=1.1, passes=2):
    """Two slightly different strokes along the path, as rough.js does at roughness 1."""
    strokes = []
    base = _resample(pts + ([pts[0]] if closed else []))
    n = len(base)
    for p in range(passes):
        nx, ny = _noise(rng, n, amp * (1 + 0.5 * p)), _noise(rng, n, amp * (1 + 0.5 * p))
        s = [(x + nx[i], y + ny[i]) for i, (x, y) in enumerate(base)]
        if closed:  # overshoot a little past the start, like a pen
            s += s[1:max(3, n // 40)]
        strokes.append(s)
    return strokes


def _roundrect(x, y, w, h):
    r = 32 if min(w, h) > 128 else 0.25 * min(w, h)
    pts = []
    for cx, cy, a0 in [(x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)]:
        pts += [(cx + r * math.cos(math.radians(a0 + d)), cy + r * math.sin(math.radians(a0 + d))) for d in range(0, 91, 10)]
    return pts


def _ellipse(x, y, w, h):
    return [(x + w / 2 + w / 2 * math.cos(math.radians(t)), y + h / 2 + h / 2 * math.sin(math.radians(t)))
            for t in range(-120, 240, 6)]


def _catmull(pts, k=12):
    if len(pts) < 3:
        return pts
    p = [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for j in range(k):
            t = j / k
            out.append(tuple(0.5 * ((2 * p1[c]) + (-p0[c] + p2[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t * t
                                    + (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * t ** 3) for c in (0, 1)))
    out.append(pts[-1])
    return out


def _head(tip, prev, size=22):
    ang = math.atan2(tip[1] - prev[1], tip[0] - prev[0])
    return [[(tip[0] - size * math.cos(ang + s * 0.45), tip[1] - size * math.sin(ang + s * 0.45)), tip] for s in (-1, 1)]


def geometry(el, rng):
    """Strokes (list of polylines), fills (polygons) for one element."""
    t = el["type"]
    if t in ("rectangle", "ellipse"):
        path = (_roundrect if t == "rectangle" else _ellipse)(el["x"], el["y"], el["width"], el["height"])
        fills = [path] if el["backgroundColor"] != "transparent" else []
        return _rough(path, rng, True), fills
    if t == "arrow":
        pts = [(el["x"] + px, el["y"] + py) for px, py in el["points"]]
        line = _catmull(pts) if el.get("roundness") else pts
        strokes = _rough(line, rng, False, amp=0.9)
        tail = _resample(line, 2.0)
        hs = min(22, 0.45 * math.hypot(line[-1][0] - line[-2][0], line[-1][1] - line[-2][1]))
        for head in _head(tail[-1], tail[-8] if len(tail) > 8 else tail[0], hs):
            strokes += _rough(head, rng, False, amp=0.5, passes=1)
        if el.get("startArrowhead"):
            for head in _head(tail[0], tail[7] if len(tail) > 7 else tail[-1], hs):
                strokes += _rough(head, rng, False, amp=0.5, passes=1)
        return strokes, []
    return [], []


def bounds(els, pad=12):
    xs, ys = [], []
    for e in els:
        if e["type"] == "arrow":
            for px, py in e["points"]:
                xs.append(e["x"] + px)
                ys.append(e["y"] + py)
        else:
            xs += [e["x"], e["x"] + e["width"]]
            ys += [e["y"], e["y"] + e["height"]]
    return min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad


def render(scene, scale=3, ss=2, box=None):
    """Writes <name>.svg, <name>.png and <name>-<layer>.png for every layer (same canvas, transparent)."""
    x0, y0, x1, y1 = box or bounds(scene.els)
    W, H = x1 - x0, y1 - y0
    rng = random.Random(3)
    geo = {e["id"]: geometry(e, rng) for e in scene.els}
    layers = sorted(set(scene.layer.values()))
    S = scale * ss

    def draw(filter_layer):
        im = Image.new("RGBA", (int(W * S), int(H * S)), (255, 255, 255, 0))
        d = ImageDraw.Draw(im)
        for e in scene.els:
            if filter_layer and scene.layer[e["id"]] != filter_layer:
                continue
            strokes, fills = geo[e["id"]]
            for poly in fills:
                d.polygon([((x - x0) * S, (y - y0) * S) for x, y in poly], fill=e["backgroundColor"])
            for s in strokes:
                d.line([((x - x0) * S, (y - y0) * S) for x, y in s], fill=e["strokeColor"],
                       width=max(1, int(e["strokeWidth"] * 0.8 * S)), joint="curve")
            if e["type"] == "text":
                f = font(e["fontSize"] * S)
                for i, line in enumerate(e["text"].split("\n")):
                    cy = (e["y"] - y0 + (i + 0.5) * e["fontSize"] * LH) * S
                    if e["textAlign"] == "center":
                        d.text(((e["x"] + e["width"] / 2 - x0) * S, cy), line, font=f, fill=e["strokeColor"], anchor="mm")
                    else:
                        d.text(((e["x"] - x0) * S, cy), line, font=f, fill=e["strokeColor"], anchor="lm")
        return im.resize((int(W * scale), int(H * scale)), Image.LANCZOS)

    draw(None).save(OUT / f"{scene.name}.png")
    if len(layers) > 1:
        for lay in layers:
            draw(lay).save(OUT / f"{scene.name}-{lay}.png")

    # SVG with the same strokes and the font embedded
    b64 = base64.b64encode(FONT_FILE.read_bytes()).decode()
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.1f} {H:.1f}" width="{W:.0f}" height="{H:.0f}">',
             f'<style>@font-face{{font-family:Excalifont;src:url(data:font/woff2;base64,{b64}) format("woff2");}}</style>']
    for e in scene.els:
        strokes, fills = geo[e["id"]]
        for poly in fills:
            pts = " ".join(f"{x - x0:.1f},{y - y0:.1f}" for x, y in poly)
            parts.append(f'<polygon points="{pts}" fill="{e["backgroundColor"]}"/>')
        for s in strokes:
            pts = " ".join(f"{x - x0:.1f},{y - y0:.1f}" for x, y in s)
            parts.append(f'<polyline points="{pts}" fill="none" stroke="{e["strokeColor"]}" '
                         f'stroke-width="{e["strokeWidth"] * 0.8:.1f}" stroke-linecap="round" stroke-linejoin="round"/>')
        if e["type"] == "text":
            anchor = "middle" if e["textAlign"] == "center" else "start"
            tx = e["x"] + e["width"] / 2 if anchor == "middle" else e["x"]
            for i, line in enumerate(e["text"].split("\n")):
                ty = e["y"] + (i + 0.5) * e["fontSize"] * LH
                safe = line.replace("&", "&amp;").replace("<", "&lt;")
                parts.append(f'<text x="{tx - x0:.1f}" y="{ty - y0:.1f}" font-family="Excalifont" font-size="{e["fontSize"]}" '
                             f'fill="{e["strokeColor"]}" text-anchor="{anchor}" dominant-baseline="middle">{safe}</text>')
    parts.append("</svg>")
    (OUT / f"{scene.name}.svg").write_text("\n".join(parts), encoding="utf-8")
    return W, H


# ---------- the diagrams ----------
GAP = 60
SCENE_W = 1760

WORKFLOWS = {  # step texts shortened from W*_ITERATIONS in workflows/*/figures.py and the report
    "w1": {
        "it1": [("Data", "daily reports, 2020-2023"), ("Vis", "STL: the 1sts are the biggest leftovers"),
                ("Model M1", "harmonic regression, ARIMA errors"), ("Vis", "error by day: the 1st holds 51%"),
                ("K1", "late: grows with delay, like a default date")],
        "loop": "de-heap only reports filed over 7 days late",
        "it2": [("Data'", "9,878 records spread back"), ("Model M2", "same model, refitted"),
                ("Vis", "1st: 51% to 20% of error; 2024 vs forecast"), ("K2", "2024: an estimated 104,500 short; selective")],
    },
    "w2": {
        "it1": [("Data", "76,404 coordinates with counts"), ("Vis", "density map, 250 m cells"),
                ("Model M1", "DBSCAN at 18 settings"), ("Vis", "hotspots at three radii"),
                ("K1", "the radius decides; volume ranks again")],
        "loop": "district as the unit, log-ratio takes out volume",
        "it2": [("Data'", "938 districts as crime mix"), ("Model M2", "PCA and k-means, k=3"),
                ("Vis", "maps of PC1, PC2 and types"), ("K2", "no distinct kinds: a gradient, smooth in space")],
    },
    "w3": {
        "it1": [("Data", "877,327 records with MO codes"), ("Vis", "A1: victim sex blank, vehicle theft"),
                ("Model M1", "gradient-boosted trees, 215 codes"), ("Vis", "ladder of inputs; code purity"),
                ("K1", "macro F1 0.85 comes from the form")],
        "loop": "remove 48 codes and vehicle theft",
        "it2": [("Data'", "167 cleaned codes"), ("Model M2", "classifier on cleaned codes"),
                ("Vis", "confusion before and after"), ("K2", "assault grading, sex offences, fraud blur")],
    },
}


def two_rows(sc, it1, it2, loop_text, top=0, width=SCENE_W, gap=GAP, t_size=44, b_size=38, label_size=38,
             layers=("row1", "loop", "row2"), name_only=False, node_h=None):
    n1, n2 = len(it1), len(it2)
    w1 = (width - (n1 - 1) * gap) / n1
    w2 = w1  # same columns as iteration 1
    if node_h:
        h1 = h2 = node_h
    else:
        h1 = max(Scene.needed_h(w1, t, b, t_size, b_size) for t, b in it1)
        h2 = max(Scene.needed_h(w2, t, b, t_size, b_size) for t, b in it2)
        h1 = h2 = max(h1, h2)
    lab = label_size * LH
    y1 = top + lab + 8
    sc.text(0, top, "Iteration 1", label_size, INK, layers[0], align="left")
    row1 = [sc.node(i * (w1 + gap) + w1 / 2, y1 + h1 / 2, w1, h1, t, None if name_only else b, layers[0],
                    t_size=t_size, b_size=b_size) for i, (t, b) in enumerate(it1)]
    y_loop = y1 + h1 + 28 + lab + 8
    y2 = y_loop + 26 + lab + 4
    row2 = [sc.node(i * (w2 + gap) + w2 / 2, y2 + h2 / 2, w2, h2, t, None if name_only else b, layers[2],
                    t_size=t_size, b_size=b_size) for i, (t, b) in enumerate(it2)]
    for row, lay in ((row1, layers[0]), (row2, layers[2])):
        for a, b in zip(row, row[1:]):
            yc = a["y"] + a["height"] / 2
            sc.arrow([(a["x"] + a["width"] + 8, yc), (b["x"] - 8, yc)], a, b, layer=lay)
    k, d = row1[-1], row2[0]
    kx, dx = k["x"] + k["width"] / 2, d["x"] + d["width"] / 2
    sc.arrow([(kx, k["y"] + k["height"] + 8), (kx, y_loop), (dx, y_loop), (dx, d["y"] - 8)], k, d, MAG,
             layers[1], width=4)
    label = f"Feedback loop: {loop_text}" if loop_text else "Feedback loop"
    sc.text((kx + dx) / 2, y_loop - lab - 6, label, label_size, MAG, layers[1])
    sc.text(dx + 22, y_loop + 10, "Iteration 2", label_size, INK, layers[2], align="left")
    return y2 + h2


def workflow_scene(key):
    w = WORKFLOWS[key]
    sc = Scene(key)
    two_rows(sc, w["it1"], w["it2"], w["loop"])
    sc.save()
    return render(sc)


def team_scene():
    sc = Scene("diamond")
    ew, eh, fs = 360, 124, 52
    pos = {"Visualization": (460, 130), "Data": (165, 400), "Knowledge": (755, 400), "Model": (460, 670)}
    nodes = {n: sc.node(x, y, ew, eh, n, shape="ellipse", t_size=fs) for n, (x, y) in pos.items()}

    def on(n, ang, off=0.0):
        e = nodes[n]
        cx, cy = e["x"] + e["width"] / 2, e["y"] + e["height"] / 2
        t = math.radians(ang)
        return cx + (e["width"] / 2 + off) * math.cos(t), cy + (e["height"] / 2 + off) * math.sin(t)

    def toward(n, m, off=10.0):
        """Point on n's ellipse on the ray to m's centre, pushed out by off."""
        a, b = pos[n], pos[m]
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = 1 / math.sqrt((dx / (ew / 2)) ** 2 + (dy / (eh / 2)) ** 2)
        L = math.hypot(dx, dy)
        return a[0] + dx * t + off * dx / L, a[1] + dy * t + off * dy / L

    # two-way edges as on the board: a pair of opposite arrows; no Visualization-Model edge
    for a, b in [("Data", "Visualization"), ("Visualization", "Knowledge"), ("Data", "Model"), ("Model", "Knowledge"),
                 ("Visualization", "Model")]:  # Vis-Model edge added from Keim et al., as in the report (team_workflow.tex line 5)
        (ax, ay), (bx, by) = toward(a, b), toward(b, a)
        nx, ny = -(by - ay), bx - ax
        L = math.hypot(nx, ny)
        nx, ny = 9 * nx / L, 9 * ny / L
        sc.arrow([(ax + nx, ay + ny), (bx + nx, by + ny)], nodes[a], nodes[b])
        sc.arrow([(bx - nx, by - ny), (ax - nx, ay - ny)], nodes[b], nodes[a])
    # minimal self-loops, one small loop per node as drawn on the board
    for n, ang in [("Data", 215), ("Visualization", 270), ("Knowledge", 325), ("Model", 90)]:
        p0, p1 = on(n, ang - 16, 4), on(n, ang + 16, 4)
        t = math.radians(ang)
        mid = (on(n, ang, 52))
        c1 = (p0[0] + 40 * math.cos(t - 0.5), p0[1] + 40 * math.sin(t - 0.5))
        c2 = (p1[0] + 40 * math.cos(t + 0.5), p1[1] + 40 * math.sin(t + 0.5))
        sc.arrow([p0, c1, mid, c2, p1], nodes[n], nodes[n], curved=True)
    k, d = nodes["Knowledge"], nodes["Data"]
    kx, dx = k["x"] + k["width"] / 2, d["x"] + d["width"] / 2
    low = pos["Model"][1] + eh / 2 + 96
    sc.arrow([(kx, k["y"] + k["height"] + 8), (kx, low), (dx, low), (dx, d["y"] + d["height"] + 8)], k, d, MAG, width=4)
    sc.text((kx + dx) / 2, low + 12, "Feedback loop", 36, MAG)
    sc.text(460, -20, "the diamond (Keim et al.)", 40, INK)
    sc.save()
    size_d = render(sc)
    # the generic unrolled form: its own scene, built in three steps on the slide
    un = Scene("unrolled")
    two_rows(un, [("Data", None), ("Vis", None), ("Model", None), ("Vis", None), ("K1", None)],
             [("Data'", None), ("Model", None), ("Vis", None), ("K2", None)], None, top=0,
             width=900, gap=44, t_size=46, label_size=40, layers=("u1", "u2", "u3"), name_only=True, node_h=96)
    un.save()
    return size_d, render(un)
    left = 960
    sub = Scene("tmp")
    sub.rng = sc.rng
    sub.n = sc.n
    bottom = two_rows(sub, [("Data", None), ("Vis", None), ("Model", None), ("Vis", None), ("K1", None)],
                      [("Data'", None), ("Model", None), ("Vis", None), ("K2", None)], None, top=170,
                      width=SCENE_W - left, gap=40, t_size=42, label_size=36, layers=("all", "all", "all"),
                      name_only=True, node_h=96)
    for e in sub.els:
        e["id"] = e["id"].replace("tmp-", "team-u")
        e["x"] += left
        for key in ("startBinding", "endBinding"):
            if e.get(key):
                e[key]["elementId"] = e[key]["elementId"].replace("tmp-", "team-u")
        e["boundElements"] = [{"id": b["id"].replace("tmp-", "team-u"), "type": b["type"]} for b in e["boundElements"]]
        if e.get("groupIds"):
            e["groupIds"] = [g.replace("tmp-", "team-u") for g in e["groupIds"]]
        sc.els.append(e)
        sc.layer[e["id"]] = "all"
    sc.text(left + (SCENE_W - left) / 2, -20, "unrolled", 36, INK)
    sc.save()
    return render(sc)


def strip_scene(state):
    """One-line mini-map: D V M V K1 -> D' M V K2; current step filled magenta."""
    tokens = ["D", "V", "M", "V", "K1", "D'", "M", "V", "K2"]
    sc = Scene(f"strip-{state}", seed=5)
    r, gap, x = 60, 30, 0
    nodes = []
    for i, tok in enumerate(tokens):
        if i == 5:
            x += 40  # room for the feedback-loop arrow
        cur = i == STRIP_STATES[state]
        nodes.append(sc.node(x + r / 2, r / 2, r, r, tok, shape="ellipse", fill=MAG if cur else None, t_size=36))
        x += r + gap
    for i, (a, b) in enumerate(zip(nodes, nodes[1:])):
        yc = r / 2
        sc.arrow([(a["x"] + r + 3, yc), (b["x"] - 3, yc)], a, b, MAG if i == 4 else INK, width=3 if i == 4 else 2)
    sc.save()
    return render(sc, scale=3, box=bounds(sc.els, pad=6))


STRIP_STATES = {"v1": 1, "v2": 3, "v3": 7, "k2": 8}


def loop_band(key, text):
    """Band over the before/after panels: Iteration 1 -> Feedback loop -> Iteration 2."""
    sc = Scene(f"band-{key}", seed=9)
    sc.text(0, 0, "Iteration 1", 36, INK, align="left")
    x_right = SCENE_W / 2 + 40
    sc.text(x_right, 0, "Iteration 2", 36, INK, align="left")
    a0 = text_w("Iteration 1", 36) + 30
    sc.arrow([(a0, 22), (x_right - 30, 22)], color=MAG, width=4)
    sc.text((a0 + x_right - 30) / 2, -44, f"Feedback loop: {text}", 34, MAG)
    sc.save()
    return render(sc)


BANDS = {"w1": "de-heap only reports filed over 7 days late", "w2": "district as the unit, log-ratio takes out volume",
         "w3": "remove 48 codes and vehicle theft"}

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    sizes = {}
    sizes["diamond"], sizes["unrolled"] = team_scene()
    for k in WORKFLOWS:
        sizes[k] = workflow_scene(k)
        sizes[f"band-{k}"] = loop_band(k, BANDS[k])
    for s in STRIP_STATES:
        sizes[f"strip-{s}"] = strip_scene(s)
    (OUT / "sizes.json").write_text(json.dumps(sizes, indent=1))
    print(json.dumps(sizes))
