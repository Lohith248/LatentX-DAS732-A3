"""Build slides: the final video deck (pptx), its speaker notes and SCRIPT.md, from one script table.

Run from the A3 folder, in order:
  .venv/Scripts/python.exe slides/charts.py     (slide charts from workflows/*/outputs)
  python slides/excalidraw.py                    (.excalidraw scenes, SVG and PNG)
  python slides/build_deck.py                      (this file; system Python with python-pptx)
  powershell -File slides/finish.ps1             (embed fonts, render PNGs, export PDF)
Positions are slide pixels at 1920x1080. Times come from word counts at 150 words a minute;
demo segments have fixed lengths (DEMO_S).
"""
import json
import math
import re
from pathlib import Path

from PIL import Image, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.util import Emu, Pt

HERE = Path(__file__).resolve().parent
CH, DG, SHOTS = HERE / "charts", HERE / "diagrams", HERE / "app_shots"
INK, SEC, MAG = RGBColor(0x11, 0x11, 0x11), RGBColor(0x6B, 0x72, 0x80), RGBColor(0xC2, 0x18, 0x5B)
ORANGE, BLUE = RGBColor(0xA8, 0x40, 0x1A), RGBColor(0x1D, 0x4F, 0x91)
F, F_SB = "Segoe UI", "Segoe UI Semibold"  # on every Windows laptop; embedded by finish.ps1
PX = 6350  # EMU per slide pixel at 1920x1080
L, R, W = 80, 1840, 1760
HEAD_Y, HEAD_PT = 104, 40
SIZES = json.loads((DG / "sizes.json").read_text())
WPM = 150
SPEED = {"Lohith P": 170, "Sri Charan": 155, "R Anish Reddy": 155}  # words a minute
TEAM = [("Lohith P", "BT2024248", "W1 When"), ("Sri Charan", "BT2024143", "W2 Where"),
        ("R Anish Reddy", "BT2024228", "W3 What")]
LO, SC, AN = "Lohith P", "Sri Charan", "R Anish Reddy"

# ---------- the script: one entry per slide ----------
# (key, presenter, seconds for a demo or None for word-count timing, text)
# Markup: {digits|words} = the number as printed (checked) and as said; **word** = stress; " / " = pause;
# [...] are actions in the app (demo clips only), not spoken.
SCRIPT = [
    ("title", LO, None,
     "Hi, I'm Lohith from Team LatentX, with Sri Charan and Anish. This line is daily LAPD crime reports after "
     "removing the trend and the weekly pattern, and each red dot is the first of a month. They stick out every "
     "time. Our forecast is off by {245|two hundred and forty-five} reports on the first, on average, but only "
     "{6|six} on the fourth. The model wasn't learning crime. It was learning how the form gets filled in."),
    ("diamond", LO, None,
     "Our data is about {877,327|eight hundred and seventy-seven thousand} reports from {2020|twenty twenty} to "
     "{2023|twenty twenty-three}. Remember, a report is not a crime, just a record someone wrote down. Each of us "
     "goes round the diamond from class: look at the data, fit a model, and see what it got wrong. That's K1. If "
     "the model is reading paperwork, the feedback loop changes the data and we go round again for K2."),
    ("app", LO, 12,
     "[Home page] We also built an app for this. The home page shows our shared workflow, [mouse down the sidebar] and each page in the sidebar lets you move one of our feedback loops yourself."),
    # ---- W1 ----
    ("w1_k1", LO, None,
     "My part is when: can we forecast daily reports? On the left is the model's error for each day of the month. "
     "The first stands out, with {51|fifty-one} percent of all the squared error. On the right, I split reports by "
     "how late they were filed. Filed the same day, the first is {1.1|one point one} times a normal day. Filed "
     "over a year late, outside January, it's {8.97|eight point nine seven} times. Real crime wouldn't depend on "
     "how late it's reported. But if you can't remember the date, the first is the easy one to write. That's what "
     "a default date looks like, and it's K1."),
    ("w1_loop", LO, None,
     "So the feedback loop takes the extra count on the first from reports filed more than {7|seven} days late, "
     "{9,878|nine thousand eight hundred and seventy-eight} records, about {1|one} percent, and spreads it back "
     "over the month. Prompt reports stay, because prompt identity-theft reports really do rise on days one to "
     "three. Refitted, the model's error on the first drops from {51|fifty-one} percent to {20|twenty}."),
    ("w1_k2", LO, None,
     "Then the cleaned model forecasts {2024|twenty twenty-four}. The top line is what it expects, the lower line "
     "is what the file has, and they match in January and February. From {7|seven} March the file falls short, one "
     "bureau at a time, and the pink gap is an estimated {104,500|one hundred and four thousand five hundred} "
     "records. From June, only about {2|two} percent of the expected simple assault reports are there. Most likely "
     "they moved to LAPD's new records system. So this is about the file, not less crime. That's K2."),
    ("w1_demo", LO, 22,
     "Here's the When page. This control is the feedback loop: the cut-off for a late report. At seven days, the "
     "day-1 index drops from {1.47|one point four seven} to {1.17|one point one seven}. [click 1 day] At one day, "
     "[click 30 days] or thirty, it barely moves. [click 7 days] And flattening every first gives this orange "
     "point, below normal, which would also erase the real identity-theft stream."),
    # ---- W2 ----
    ("w2_k1", SC, None,
     "Thanks, Lohith. I'm Sri Charan, and my part is where. At {50|fifty} metres, DBSCAN finds {1,400|fourteen hundred} clusters, mostly tiny. At {200|two hundred} metres, one cluster holds {51.1|fifty-one point one} percent of all located reports. Addresses are rounded to the hundred-block, so reports stack on single points. The radius decides what a hotspot is, and every setting ranks by volume again."),
    ("w2_loop", SC, None,
     "So the loop changes the unit to the {938|nine hundred and thirty-eight} reporting districts, each described by its crime mix, with volume mostly taken out. PCA and k-means only see that mix, never a coordinate."),
    ("w2_k2", SC, None,
     "The silhouette is only {0.24|zero point two four}, so there are no sharp kinds of places. Instead there's a gradient from violence to property, smooth on the map with a Moran's I of {0.73|zero point seven three}, though the model never saw a location."),
    ("w2_demo", SC, 18,
     "[k to 4] With four types the silhouette drops to {0.16|zero point one six}, but the map stays in patches. [k back to 3] At three, {67.7|sixty-seven point seven} percent of the six nearest neighbours share a type, where chance gives {37.4|thirty-seven point four}."),
    # ---- W3 ----
    ("w3_k1", AN, None,
     "Thanks, Sri Charan. I'm Anish, and my part is what. My classifier predicts the crime family from MO codes and context with a macro F1 of {0.85|zero point eight five}, which looked too good. Three blank-field flags alone reach {0.30|zero point three} accuracy, twice the majority class. And {46|forty-six} codes sit almost only in one family; most of them name the crime. It was reading the paperwork."),
    ("w3_loop", AN, None,
     "So the loop removes those {46|forty-six} codes, two so common they say nothing, and vehicle theft, whose MO field is blank by habit. We retrain on the {167|one hundred and sixty-seven} left, on the same records."),
    ("w3_k2", AN, None,
     "All codes give a macro F1 of {0.86|zero point eight six}; cleaned, {0.67|zero point six seven}. Most property crimes and simple assault are still recognised by their acts, but sex-offence recall drops from {83|eighty-three} to {45|forty-five} percent, and assault grading and fraud blur: the naming codes were doing that work."),
    ("w3_demo", AN, 18,
     "Purity decides which codes count as naming the crime. [purity 0.8] At {0.8|zero point eight}, more go, and macro F1 is {0.62|zero point six two}. [purity 0.95] At {0.95|zero point nine five}, fewer go: {0.73|zero point seven three}. Either way, well below the score with all codes. [purity 0.9]"),
    ("close", AN, None,
     "Across all three, the first model learned how records are made: heaped dates, rounded addresses, blank fields. Each loop changed the data to get past that. Counts are reports, and none of this predicts crime. Thank you."),
    ("end", AN, 1, "[end card, silent]"),
]


def say(text):
    """The line as read aloud: numbers in words, stress and pauses kept."""
    return re.sub(r"\{([^|}]*)\|([^}]*)\}", r"\2", text)


def notes_text(text):
    """Speaker notes: only the words to say."""
    return say(text)


def digits(text):
    """The line with numbers as printed in the report (for check_numbers.py)."""
    return re.sub(r"\{([^|}]*)\|([^}]*)\}", r"\1", text)


def spoken(text):
    t = re.sub(r"\[[^\]]*\]", "", say(text)).replace("**", "").replace(" / ", " ")
    return re.sub(r"\s+", " ", t).strip()


def words(text):
    return len(spoken(text).split())


def timeline():
    t, out = 0, []
    for key, who, fixed, text in SCRIPT:
        dur = fixed if fixed else max(2, math.ceil(words(text) * 60 / SPEED[who]))
        out.append((key, who, t, t + dur, text))
        t += dur
    return out


def mmss(s):
    return f"{s // 60}:{s % 60:02d}"


# ---------- drawing helpers ----------
def px(v):
    return Emu(int(round(v * PX)))


def text_px(s, pt, semibold=False):
    f = ImageFont.truetype("C:/Windows/Fonts/" + ("seguisb.ttf" if semibold else "segoeui.ttf"), pt * 20)
    return f.getlength(s) / 20 * 2  # 1 pt = 2 px at 1080p


def run(t, size=24, color=INK, bold=False):
    return (t, size, color, F_SB if bold else F)


def tbox(slide, x, y, w, h, paras, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=0):
    tb = slide.shapes.add_textbox(px(x), px(y), px(w), px(h))
    tf = tb.text_frame
    tf.word_wrap, tf.auto_size = True, MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = 1.05
        if i and spacing:
            p.space_before = Pt(spacing)
        for t, size, color, font in para:
            r = p.add_run()
            r.text = t
            r.font.size, r.font.color.rgb, r.font.name = Pt(size), color, font
    return tb


def pic(slide, path, x, y, w=None, h=None):
    iw, ih = Image.open(path).size
    if w is None:
        w = h * iw / ih
    if h is None:
        h = w * ih / iw
    return slide.shapes.add_picture(str(path), px(x), px(y), px(w), px(h))


def chart(slide, name, x, y, scale=1.0):
    """Charts are written at 2x of their slide size."""
    iw, ih = Image.open(CH / f"{name}.png").size
    return pic(slide, CH / f"{name}.png", x, y, iw / 2 * scale, ih / 2 * scale)


def headline(slide, text, pt=HEAD_PT, y=HEAD_Y, width=W, lines=1):
    assert text_px(text, pt, True) <= width * lines, (text, text_px(text, pt, True))
    tbox(slide, L, y, width, pt * 2.6 * lines, [[run(text, pt, INK, True)]])


def strip(slide, state):
    w, h = SIZES[f"strip-{state}"]
    pic(slide, DG / f"strip-{state}.png", R - w, 26, w, h)


def presenter(slide, who, part):
    """Top left, on each member's first workflow slide: who is speaking now."""
    tbox(slide, L, 40, 1100, 40, [[run(who, 22, MAG, True), run(f"   {part}", 22, SEC)]])


def footer(slide, n, label):
    # bottom left: the webcam bubble covers the bottom-right corner (x >= 1440, y >= 760)
    tbox(slide, L, 1012, 900, 44, [[run(f"{n}", 18, SEC, True), run(f"    {label}", 18, SEC)]])


def box(slide, x, y, w, h):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, px(x), px(y), px(w), px(h))
    s.fill.background()
    s.line.color.rgb, s.line.width = MAG, Pt(3)
    s.adjustments[0] = 0.15
    return s


def team_row(slide, y):
    colw = 460  # three columns end at x 1440, left of the webcam corner
    for i, (n, roll, wf) in enumerate(TEAM):
        tbox(slide, L + i * colw, y, colw - 20, 120, [[run(n, 26, INK, True)], [run(f"{roll} - {wf}", 18, SEC)]],
             spacing=4)


def diagram_slide(s, key, question):
    """The unrolled workflow, shown whole."""
    headline(s, question)
    for lay in ("row1", "loop", "row2"):  # each layer cropped to its ink, so only row 2 reaches below y 760
        im = Image.open(DG / f"{key}-{lay}.png")
        k = 770 / im.height
        x0, y0, x1, y1 = im.getchannel("A").getbbox()
        out = DG / f"{key}-{lay}-crop.png"
        im.crop((x0, y0, x1, y1)).save(out)
        pic(s, out, L - 10 + x0 * k, 214 + y0 * k, (x1 - x0) * k, (y1 - y0) * k)


def band(s, key, y=196):
    bw, bh = SIZES[f"band-{key}"]
    return pic(s, DG / f"band-{key}.png", L - 12, y, bw, bh)


def demo_slide(s, title, shot, boxes, watch):
    headline(s, title)
    iw, ih = Image.open(SHOTS / shot).size
    w = 1340  # ends at x 1420, left of the webcam corner
    h = w * ih / iw
    pic(s, SHOTS / shot, L, 214, w, h)
    s.shapes[-1].line.color.rgb = RGBColor(0xD1, 0xD5, 0xDB)
    for fx0, fy0, fx1, fy1 in boxes:
        box(s, L + fx0 * w - 8, 214 + fy0 * h - 8, (fx1 - fx0) * w + 16, (fy1 - fy0) * h + 16)
    tbox(s, L + w + 40, 236, R - (L + w + 40), 500,
         [[run("Live in the app", 22, MAG, True)]] + [[run(t, 20, INK)] for t in watch], spacing=12)


# ---------- the deck ----------
def cue_card(s, page, control, steps, watch, value, source):
    """Fallback for the live demo: page, the one control, the one number to watch, in large type.
    Everything ends left of x 1440 or above y 760 (webcam corner)."""
    tbox(s, L, 110, W, 80, [[run("Live demo", 30, MAG, True), run(f"   {page} page", 30, SEC)]])
    tbox(s, L, 190, W, 80, [[run(control, 48, INK, True)]])
    tbox(s, L, 300, W, 110, [[run(steps, 36, INK)]])
    tbox(s, L, 418, W, 50, [[run("Watch", 26, SEC, True)]])
    tbox(s, L, 462, W, 100, [[run(watch, 34, INK)]])
    tbox(s, L, 570, W, 90, [[run(value, 60, MAG, True)]])
    tbox(s, L, 706, W, 50, [[run(source, 20, SEC)]])


def build():
    tl = {k: (who, t0, t1, text) for k, who, t0, t1, text in timeline()}
    prs = Presentation()
    prs.slide_width, prs.slide_height = px(1920), px(1080)
    blank = prs.slide_layouts[6]
    order = []

    def new(key, label):
        s = prs.slides.add_slide(blank)
        order.append(key)
        who, t0, t1, text = tl[key]
        talk = not (key in ("app", "end") or key.endswith("_demo"))
        s.notes_slide.notes_text_frame.text = notes_text(text) if talk else ""
        footer(s, len(order), label)
        return s

    W1L, W2L, W3L = "W1 When - Lohith P", "W2 Where - Sri Charan", "W3 What - R Anish Reddy"

    # 1 the hook
    s = new("title", "Intro - Lohith P")
    tbox(s, L, 40, W, 40, [[run("Team LatentX - DAS732 A3 - IIIT Bangalore", 20, SEC)]])
    tbox(s, L, 96, W, 200, [[run("On the 1st of the month, our forecast of daily reports misses by 245.", 44, INK, True)],
                            [run("On the 4th, by 6.", 44, SEC, True)]], spacing=4)
    chart(s, "title_strip", L, 412, 0.8)
    tbox(s, L, 684, W, 60, [[run("When a model reads police reports, what does it learn?", 34, INK, True)]])
    tbox(s, L, 752, 1340, 60, [[run("First, how the form was filled in.", 34, MAG, True)]])
    team_row(s, 868)

    # 2 the diamond and the unrolled form, built step by step
    s = new("diamond", "Intro - Lohith P")
    headline(s, "Each workflow goes round the diamond twice")
    tbox(s, L, 202, W, 50, [[run("877,327 LAPD reports, 2020-2023.  ", 26, INK, True),
                             run("A report is not a crime.", 26, MAG, True)]])
    dw, dh = SIZES["diamond"]
    sc = 716 / dh
    pic(s, DG / "diamond.png", L - 10, 272, dw * sc, 716)
    uw, uh = SIZES["unrolled"]
    us = (R - 880) / uw
    [pic(s, DG / f"unrolled-{lay}.png", 880, 296, R - 880, uh * us) for lay in ("u1", "u2", "u3")]

    # app intro: Lohith shows the app once (a short screen clip is placed over this slide)
    s = new("app", "Intro - Lohith P")
    headline(s, "We also built an app")
    tbox(s, L, 196, W, 50, [[run("One page per workflow. Every feedback loop is a live control.", 28, SEC)]])
    for i, (shot, name, who) in enumerate([("Home", "Home", "the shared workflow"), ("When", "When", "Lohith P"),
                                           ("Where", "Where", "Sri Charan"), ("What", "What", "R Anish Reddy")]):
        x = L + i * 440
        im = pic(s, SHOTS / f"{shot}.png", x, 300, 410)
        im.line.color.rgb, im.line.width = RGBColor(0xD1, 0xD5, 0xDB), Pt(1)
        tbox(s, x, 570, 410, 90, [[run(name, 28, MAG if i else INK, True)], [run(who, 20, SEC)]], spacing=2)
    tbox(s, L, 752, 1340, 50, [[run("Runs offline from the committed results: streamlit run app/Home.py", 22, SEC)]])

    # ---- W1 ----
    s = new("w1_k1", W1L)
    presenter(s, "Lohith P", "W1 When")
    strip(s, "v2")
    headline(s, "Late reports pile onto the 1st")
    chart(s, "w1_error_m1", L, 222)
    chart(s, "w1_delay", L + 660, 222)
    tbox(s, L, 790, 1340, 130, [[run("K1  ", 26, INK, True),
                                     run("in late reports the 1st grows with delay, as a default date would; prompt identity-theft reports on days 1-3 are a separate stream", 24, INK)]])

    s = new("w1_loop", W1L)
    diagram_slide(s, "w1", "The feedback loop moves only the late reports")

    s = new("w1_k2", W1L)
    strip(s, "k2")
    headline(s, "2024: an estimated 104,500 records short")
    chart(s, "w1_2024", L, 214)
    tbox(s, L, 744, 1340, 230, [[run("K2  ", 22, INK, True),
                                 run("the file falls short of the calibrated forecast by an estimated 104,500 records; bureau by bureau, 7 March to mid May; selective: violent and burglary reports almost absent, theft reports mostly present", 20, INK)],
                                [run("95% band 79,750-130,678. Not a better forecast on ordinary days: the gain is knowledge about the data.", 18, SEC)]], spacing=6)

    s = new("w1_demo", W1L)
    cue_card(s, "When", "Prompt (reliable) if filed within", "Click 1 day, then 30 days, then back to 7 days",
             "the day-1 index, and the orange naive flatten at day 1", "day-1 index  1.47  →  1.17",
             "At the saved 7-day cut-off.")

    # ---- W2 ----
    s = new("w2_k1", W2L)
    presenter(s, "Sri Charan", "W2 Where")
    strip(s, "v2")
    headline(s, "At 200 m, one cluster holds half the records")
    labels = [("50 m", "1,400 clusters, 72% of them 1-3 coordinates", INK),
              ("100 m", "1,746 clusters, largest holds 2.8%", INK),
              ("200 m", "540 clusters, largest holds 51.1%", MAG)]
    for i, (rad, (head, rest, col)) in enumerate(zip((50, 100, 200), labels)):
        x = L + i * 600
        tbox(s, x, 200, 560, 90, [[run(head, 24, col, True)], [run(rest, 22, col)]])
        chart(s, f"w2_dbscan_{rad}", x + 70, 290, 0.72)
    tbox(s, L, 790, 1340, 110, [[run("K1  ", 24, INK, True),
                                 run("the radius decides what a hotspot is; every setting ranks places by volume again. One coordinate holds 1,443 reports.", 24, INK)]])

    s = new("w2_loop", W2L)
    diagram_slide(s, "w2", "The feedback loop compares mix, not volume")

    s = new("w2_k2", W2L)
    strip(s, "k2")
    headline(s, "No distinct kinds: a gradient, smooth in space", pt=38)
    band(s, "w2")
    chart(s, "w2_before", L + 120, 314, 0.8)
    chart(s, "w2_after", 900, 314, 0.8)
    tbox(s, 1440, 360, 400, 200, [[run("orange: more burglary, theft from vehicle", 20, ORANGE)],
                                        [run("blue: more assault, robbery, homicide", 20, BLUE)]])
    tbox(s, L, 790, 1340, 130, [[run("K2  ", 24, INK, True),
                                      run("types only summarise (silhouette 0.24); the mix runs from violence to property, smooth in space with no coordinate given, almost unrelated to volume", 22, INK)]])

    s = new("w2_demo", W2L)
    cue_card(s, "Where", "Number of types, k", "Move k from 3 to 4, then back to 3",
             "the silhouette, and how many neighbours share a type", "k = 4: 0.16     k = 3: 67.7%",
             "Silhouette at k = 4. At k = 3, same type among the six nearest districts; by chance 37.4%.")

    # ---- W3 ----
    s = new("w3_k1", W3L)
    presenter(s, "R Anish Reddy", "W3 What")
    strip(s, "v2")
    headline(s, "Macro F1 0.85 comes from reading the form")
    chart(s, "w3_ladder", L, 222)
    tbox(s, 1290, 230, 550, 520, [[run("Three blank flags, no content at all, already reach accuracy ", 24, INK),
                                   run("0.30", 24, MAG, True), run(".", 24, INK)],
                                  [run("46 codes sit almost only in one family; most name the crime.", 24, INK)],
                                  [run("K1  ", 24, INK, True), run("the classifier reads the form", 24, INK)]],
         spacing=18)

    s = new("w3_loop", W3L)
    diagram_slide(s, "w3", "The loop removes codes that name the crime")

    s = new("w3_k2", W3L)
    strip(s, "k2")
    headline(s, "Without the codes that name the crime, F1 drops to 0.67", pt=34)
    band(s, "w3")
    sc = 0.78
    ax = 1420 - 760 * sc
    tbox(s, L, 296, 860, 40, [[run("all 215 codes, same records: macro F1 0.86", 22, SEC)]])
    tbox(s, ax + 240 * sc - 60, 296, 700, 40, [[run("167 cleaned codes: macro F1 ", 22, SEC),
                                                      run("0.67", 22, MAG, True)]])
    chart(s, "w3_conf_before", L, 340, sc)
    chart(s, "w3_conf_after", ax, 340, sc)
    tbox(s, 1460, 520, 280, 130, [[run("sex offences", 24, MAG, True)], [run("83 → 45", 24, MAG, True)]])
    tbox(s, L, 888, 1340, 90, [[run("K2  ", 20, INK, True),
                                       run("most property crimes and simple assault keep their acts; assault grading, sex offences and fraud are separated much less well", 20, INK)]])

    s = new("w3_demo", W3L)
    cue_card(s, "What", "Purity threshold", "Move purity to 0.8, then 0.95, then back to 0.9",
             "codes kept, and macro F1 of the cleaned codes", "macro F1  0.62  to  0.73",
             "Between purity 0.8 and 0.95. All codes give 0.86.")

    # ---- close: one table, read in the speaker's order ----
    s = new("close", "Close - R Anish Reddy")
    headline(s, "Each first model learned the paperwork")
    rows = [("", "The first model learned", "The feedback loop changed", "What was left"),
            ("W1 When", "late reports heaped on the 1st", "late reports spread back", "2024: an estimated 104,500 short, selective"),
            ("W2 Where", "rounded addresses and volume", "districts as crime mix", "a gradient, smooth in space"),
            ("W3 What", "blank fields; codes that name the crime", "48 codes and vehicle theft out",
             "property acts kept; assault grading, sex offences, fraud blur")]
    xs, ws = [L, L + 200, L + 720, L + 1240], [190, 500, 500, 520]
    for r, row in enumerate(rows):
        y = 214 if r == 0 else 268 + (r - 1) * 160
        for c, cell in enumerate(row):
            head = r == 0 or c == 0
            tbox(s, xs[c], y, ws[c], 145, [[run(cell, 18 if r == 0 else 24, SEC if r == 0 else (INK if c else MAG),
                                                head)]])
        if r:
            ln = s.shapes.add_connector(1, px(L), px(y - 12), px(R), px(y - 12))
            ln.line.color.rgb, ln.line.width = RGBColor(0xD1, 0xD5, 0xDB), Pt(1)
    tbox(s, L, 800, 1340, 110, [[run("Counts are reports, not crime.", 28, MAG, True)],
                                [run("None of this predicts crime.", 28, MAG, True)]], spacing=4)

    s = new("end", "Close - R Anish Reddy")
    tbox(s, L, 130, W, 160, [[run("Thank you", 66, INK, True)]])
    tbox(s, L, 300, W, 60, [[run("Code, report and app: the LatentX A3 repository", 28, SEC)]])
    chart(s, "title_strip", 0, 400)
    team_row(s, 830)

    assert order == [k for k, *_ in SCRIPT], order
    prs.part._element.set("embedTrueTypeFonts", "1")
    prs.part._element.set("saveSubsetFonts", "0")
    out = HERE / "LatentX_A3_video_final_raw.pptx"
    prs.save(out)
    print("saved", out)


# ---------- SCRIPT.md ----------
SLIDE_NO = {k: i + 1 for i, (k, *_) in enumerate(SCRIPT)}


PRONOUNCE = [("DBSCAN", "dee-bee-scan"), ("PCA", "pee-see-ay"), ("Moran's I", "moh-RAHNZ eye"),
             ("macro F1", "MAK-roh eff-one"), ("STL", "ess-tee-ell"), ("clr (centred log-ratio)", "see-ell-ar, or say 'log-ratio'"),
             ("k-means", "kay-means"), ("LAPD", "ell-ay-pee-dee"), ("LatentX", "LAY-tent-ex"), ("MO", "em-oh")]


def timed(wpm):
    t, out = 0, []
    for key, who, fixed, text in SCRIPT:
        dur = fixed if fixed else max(2, math.ceil(words(text) * 60 / (SPEED[who] - wpm)))
        out.append((key, who, t, t + dur, text))
        t += dur
    return out


def write_script():
    tl, slow = timeline(), timed(15)
    total, total140 = tl[-1][3], slow[-1][3]
    lines = ["# Video script", "",
             f"Word for word, as said aloud. Planned at Lohith 170 and the others 155 words a minute: **{mmss(total)}**. "
             f"15 words a minute slower: **{mmss(total140)}** (limit 5:00). App clips have fixed lengths; `[...]` in a clip's lines are the clicks in the app. Each slide's lines are its speaker notes. Generated by `build_deck.py` from its SCRIPT table: edit there, not here. The same lines with numbers as the report prints them are in `SCRIPT_numbers.md` (used by check_numbers.py).", "",
             "| Presenter | From | To | Seconds | Words | 15 wpm slower | Slack to 5:00 slower |", "|---|---|---|---|---|---|---|"]
    for who in (LO, SC, AN):
        rows = [r for r in tl if r[1] == who]
        rs = [r for r in slow if r[1] == who]
        lines.append(f"| {who} | {mmss(rows[0][2])} | {mmss(rows[-1][3])} | {rows[-1][3] - rows[0][2]} | "
                     f"{sum(words(r[4]) for r in rows)} | {rs[-1][3] - rs[0][2]} s | {300 - total140} s for the whole video |")
    lines += ["", "## Say it like this", "", "| Term | Say |", "|---|---|"]
    lines += [f"| {t} | {sound} |" for t, sound in PRONOUNCE]
    lines.append("")
    plain = ["# Script with numbers as printed (for check_numbers.py)", ""]
    for key, who, t0, t1, text in tl:
        kind = "live demo (app on screen, see DEMO.md)" if key.endswith("_demo") else "slide"
        lines += [f"## {SLIDE_NO[key]}. {key} - {who}, {mmss(t0)}-{mmss(t1)} ({t1 - t0} s, {words(text)} words, {kind})",
                  "", say(text), ""]
        plain += [f"## {SLIDE_NO[key]}. {key}", "", digits(text), ""]
    (HERE / "SCRIPT.md").write_text("\n".join(lines), encoding="utf-8")
    (HERE / "SCRIPT_numbers.md").write_text("\n".join(plain), encoding="utf-8")
    print("SCRIPT.md total", mmss(total), "at 140 wpm", mmss(total140))
    for key, who, t0, t1, text in tl:
        print(f"{SLIDE_NO[key]:>2} {key:<11} {who:<14} {mmss(t0)}-{mmss(t1)} {t1 - t0:>3}s {words(text):>3}w")


if __name__ == "__main__":
    build()
    write_script()
