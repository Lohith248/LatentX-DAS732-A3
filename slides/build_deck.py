"""Build the A3 video deck from images/FigN.png. Needs python-pptx (not part of the app).

Run from the repo root: python slides/build_deck.py
Every number on a slide is copied from the report, which reads it from results.json.
The speaker notes of each slide are the lines of slides/SCRIPT.md for that slide.
"""
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / "images"
OUT = ROOT / "slides" / "LatentX_DAS732_A3_Video_Deck.pptx"
A1_FIG26 = ROOT.parent / "A1" / "report" / "overleaf_images" / "Fig26.png"  # read only

NAVY, INK, GREY = RGBColor(0x29, 0x4F, 0x6D), RGBColor(0x0B, 0x0B, 0x0B), RGBColor(0x52, 0x51, 0x4E)
MAGENTA = RGBColor(0xC2, 0x18, 0x5B)
STEPS = [("Data", "dfe3e8", "52514e"), ("Visualization", "cde2fb", "2a78d6"), ("Model", "c9eedf", "1a9e70"),
         ("Visualization", "cde2fb", "2a78d6"), ("Knowledge", "fde0cf", "eb6834"), ("Feedback loop", "ffffff", "c2185b"),
         ("Iteration 2", "ffffff", "52514e"), ("Knowledge", "fde0cf", "eb6834")]
W, H = Inches(13.333), Inches(7.5)


def text(slide, x, y, w, h, s, size=18, bold=False, color=INK, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(x, y, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    for i, line in enumerate(s.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run()
        r.text = line
        r.font.size, r.font.bold, r.font.color.rgb = Pt(size), bold, color
    return box


def rgb(h):
    return RGBColor.from_string(h)


def strip(slide, active):
    """The unrolled steps as chips, top right; the ones this slide covers are filled."""
    x, y, h = Inches(4.6), Inches(0.18), Inches(0.34)
    for i, (name, fill, border) in enumerate(STEPS):
        w = Inches(0.3 + 0.07 * len(name))
        chip = slide.shapes.add_shape(1, x, y, w, h)
        chip.fill.solid()
        chip.fill.fore_color.rgb = rgb(fill) if i in active else RGBColor(0xFF, 0xFF, 0xFF)
        chip.line.color.rgb = rgb(border)
        chip.line.width = Pt(2.25 if i in active else 0.75)
        tf = chip.text_frame
        tf.margin_left = tf.margin_right = Inches(0.03)
        r = tf.paragraphs[0].add_run()
        r.text = name
        r.font.size, r.font.bold = Pt(9), i in active
        r.font.color.rgb = rgb(border) if name == "Feedback loop" else INK
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER
        x += w + Inches(0.05)


def picture(slide, n, x, y, max_w, max_h):
    """Report figure n (int) or an image path, fitted into the box, with its source under it."""
    path, label = (IMG / f"Fig{n}.png", f"Report Fig. {n}") if isinstance(n, int) else (n, "A1 report, Fig. 26")
    iw, ih = Image.open(path).size
    scale = min(max_w / iw, max_h / ih)
    w, h = int(iw * scale), int(ih * scale)
    slide.shapes.add_picture(str(path), Emu(x + (max_w - w) // 2), Emu(y + (max_h - h) // 2), Emu(w), Emu(h))
    text(slide, Emu(x), Emu(y + (max_h + h) // 2), Emu(max_w), Inches(0.3), label, 10, color=GREY,
         align=PP_ALIGN.RIGHT)


def two(slide, a, b, split=0.5, top=Inches(1.85), height=Inches(4.4), stack=True):
    """Two report figures: stacked if both are wide (and stack is on), else side by side with the given split."""
    wide = stack and all(Image.open(IMG / f"Fig{n}.png").size[0] > 2 * Image.open(IMG / f"Fig{n}.png").size[1] for n in (a, b))
    usable = W - Inches(1.2)
    if wide:
        picture(slide, a, Inches(0.5), top, W - Inches(1.0), height // 2 - Inches(0.1))
        picture(slide, b, Inches(0.5), top + height // 2, W - Inches(1.0), height // 2 - Inches(0.1))
    else:
        wa = int(usable * split)
        picture(slide, a, Inches(0.5), top, wa, height)
        picture(slide, b, Inches(0.7) + wa, top, usable - wa, height)


def knowledge(slide, label, s, y=Inches(6.35)):
    box = slide.shapes.add_shape(1, Inches(0.5), y, W - Inches(1.0), Inches(0.9))
    box.fill.solid()
    box.fill.fore_color.rgb = rgb("fde0cf")
    box.line.color.rgb = rgb("eb6834")
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    for t, b in ((label + "  ", True), (s, False)):
        r = p.add_run()
        r.text = t
        r.font.size, r.font.bold, r.font.color.rgb = Pt(17), b, INK


def slide(prs, title, sub="", owner="", active=(), notes=""):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    text(s, Inches(0.5), Inches(0.6), W - Inches(1.0), Inches(0.8), title, 30, True, NAVY)
    if sub:
        text(s, Inches(0.5), Inches(1.3), W - Inches(1.0), Inches(0.5), sub, 16, color=GREY)
    if owner:
        text(s, Inches(0.5), Inches(0.15), Inches(4.4), Inches(0.4), owner, 12, True, GREY)
    if active:
        strip(s, active)
    s.notes_slide.notes_text_frame.text = notes
    return s


def notes_by_slide() -> dict:
    """Script lines under '### Slide N' headings in SCRIPT.md."""
    out, key = {}, None
    for line in (ROOT / "slides" / "SCRIPT.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("### Slide "):
            key = int(line.split()[2].rstrip(":"))
            out[key] = []
        elif line.startswith("## "):
            key = None
        elif key and line.strip():
            out[key].append(line.strip())
    return {k: "\n".join(v) for k, v in out.items()}


def build():
    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H
    N = notes_by_slide()
    top = Inches(1.85)

    s = slide(prs, "What the model learns", notes=N.get(1, ""))
    text(s, Inches(0.5), Inches(2.0), W - Inches(1), Inches(1.6),
         "When a model is fitted to LAPD crime reports, how much of what it learns is the recording process, "
         "and what is left once that is removed?", 26, color=INK)
    text(s, Inches(0.5), Inches(4.2), W - Inches(1), Inches(1.6),
         "Team LatentX: Lohith P (W1 When), Sri Charan (W2 Where), R Anish Reddy (W3 What)\n"
         "DAS732 Data Visualization, A3. Frozen LAPD file, 877,327 reports of 2020-2023.\n"
         "Counts are reports, not crime or risk. 2024 is incomplete after 7 March.", 18, color=GREY)

    s = slide(prs, "One loop, unrolled, for all three workflows",
              "The diamond of Keim et al. as drawn in class, and the same loop unrolled: iteration 1 ends at K1, "
              "the feedback loop changes the data, iteration 2 ends at K2.", "Lohith P", notes=N.get(2, ""))
    picture(s, 1, Inches(0.5), top, W - Inches(1.0), Inches(5.3))

    # W1
    s = slide(prs, "W1 When: can daily reports be forecast?", "The unrolled workflow (left) and the first view that showed something (right).",
              "Lohith P, W1", range(8), N.get(3, ""))
    two(s, 2, 3, 0.7, height=Inches(5.3), stack=False)
    s = slide(prs, "The forecast fails on the 1st, for two different reasons",
              "Model: harmonic regression with ARIMA errors. View of its errors by day of month, then split by delay "
              "and family.", "Lohith P, W1", (0, 1, 2, 3, 4), N.get(4, ""))
    two(s, 4, 6, 0.42)
    knowledge(s, "K1", "Late reports default to the 1st (it grows with delay); prompt identity-theft reports on days "
                       "1-3 are a real stream. One 'flatten the 1st' fix would delete both.")
    s = slide(prs, "Feedback loop: de-heap only the late reports, then refit",
              "Only reports filed more than 7 days late are de-heaped: a count of 9,878 records (1.13%) is spread back over the month.",
              "Lohith P, W1", (5, 6, 7), N.get(5, ""))
    two(s, 7, 8, 0.38)
    knowledge(s, "K2", "The 1st's share of squared error falls from 0.51 to 0.20. The same model then estimates about "
                       "104,500 records of 2024 missing from the legacy file, bureau by bureau from 7 March to mid May.")

    # W2
    s = slide(prs, "W2 Where: are there kinds of places?", "The unrolled workflow (left) and the first view that showed something (right).",
              "Sri Charan, W2", range(8), N.get(6, ""))
    two(s, 10, 11, 0.72, height=Inches(5.3), stack=False)
    s = slide(prs, "A hotspot is whatever the radius makes it",
              "Model: DBSCAN on 76,404 weighted coordinates, 18 settings. Views of its hotspots and of records per "
              "coordinate.", "Sri Charan, W2", (0, 1, 2, 3, 4), N.get(7, ""))
    two(s, 12, 13, 0.5)
    knowledge(s, "K1", "1,400 clusters at 50 m, one cluster with 51.1% of records at 200 m: the radius decides what a "
                       "hotspot is. At every setting the hotspots rank divisions by volume again (Spearman 0.65 to 1.00).")
    s = slide(prs, "Feedback loop: compare districts by crime mix, not volume",
              "938 reporting districts, crime-family shares, centred log-ratio. Then PCA and k-means (k = 3 by "
              "stability).", "Sri Charan, W2", (5, 6, 7), N.get(8, ""))
    two(s, 14, 15, 0.5)
    knowledge(s, "K2", "A violence-property gradient (PC1, 40.5%) that is spatially coherent (Moran's I 0.73) "
                       "although PCA and k-means saw no coordinate, almost unrelated to volume (NMI 0.04), across division borders.")

    # W3
    s = slide(prs, "W3 What: does the MO field say more than the crime code?",
              "The unrolled workflow (left) and the first view that showed something (right).", "R Anish Reddy, W3", range(8), N.get(9, ""))
    two(s, 17, A1_FIG26, 0.7, height=Inches(5.3), stack=False)
    s = slide(prs, "The classifier scores 0.85 by reading the form",
              "First view from A1: victim sex not recorded for 95.6% of vehicle thefts. Model: gradient-boosted "
              "trees. Views of what it reads.", "R Anish Reddy, W3", (0, 1, 2, 3, 4), N.get(10, ""))
    two(s, 18, 20, 0.45)
    knowledge(s, "K1", "Three blank flags alone reach accuracy 0.30; the weapon field splits assaults from thefts; "
                       "46 codes have purity 0.9 or more and their LAPD descriptions name the crime.")
    s = slide(prs, "Feedback loop: remove the paperwork, measure what is left",
              "46 definitional and 2 generic codes removed, vehicle theft out: 167 codes on coded records.",
              "R Anish Reddy, W3", (5, 6, 7), N.get(11, ""))
    two(s, 21, 22, 0.6)
    knowledge(s, "K2", "Macro F1 falls to 0.67. Vandalism (0.92) and simple assault (0.88) keep their own recorded acts; "
                       "the remaining codes separate aggravated assault (0.62), identity theft (0.63, records with a code "
                       "left) and sex offences (0.50) much less well.")

    s = slide(prs, "The first model always learned the form", "", "R Anish Reddy, close", notes=N.get(12, ""))
    text(s, Inches(0.5), Inches(1.6), W - Inches(1), Inches(4.6),
         "W1: a date written when the day is forgotten. W2: an address rounded to the hundred block. "
         "W3: a blank field or a code that restates the label.\n\n"
         "In each workflow the view of the model's results showed this, the feedback loop changed the data, "
         "and iteration 2 found what A1 could not: a phased, selective 2024 gap; a crime-mix gradient that "
         "crosses division borders; which families the MO field can tell apart.\n\n"
         "Every count is a report. None of these models predicts crime or is meant for patrols.\n\n"
         "Live demo: streamlit run app/Home.py. Report, images folder and code: team repository.", 20)
    prs.save(OUT)
    print(f"Wrote {OUT.relative_to(ROOT)} with {len(prs.slides)} slides")


if __name__ == "__main__":
    build()
