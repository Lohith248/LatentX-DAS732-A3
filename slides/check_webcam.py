"""Webcam corner check: nothing on a slide may reach the bottom-right zone x >= 1440, y >= 760 (of 1920x1080).

Run from this folder: python check_webcam.py [deck.pptx]. Lists every shape whose box meets the zone and exits 1.
Full-slide backgrounds are ignored. Boxes are measured, not ink, so a long text box fails even if its text is short.
"""
import sys
from pathlib import Path

from pptx import Presentation

PX, ZX, ZY = 6350, 1440, 760


def hits(path):
    prs = Presentation(path)
    sw, sh = prs.slide_width / PX, prs.slide_height / PX
    for i, s in enumerate(prs.slides, 1):
        for shp in s.shapes:
            x, y, w, h = (v / PX for v in (shp.left, shp.top, shp.width, shp.height))
            if w >= sw - 1 and h >= sh - 1:
                continue  # background
            if x + w > ZX and y + h > ZY:
                kind = "text" if shp.has_text_frame and shp.text_frame.text.strip() else shp.shape_type
                yield i, shp.name, kind, round(x), round(y), round(x + w), round(y + h)


if __name__ == "__main__":
    deck = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / "LatentX_A3_video_final.pptx")
    bad = list(hits(deck))
    for b in bad:
        print("IN WEBCAM ZONE: slide {} {} ({}) box {},{}-{},{}".format(*b))
    print(f"{deck.name}: {len(bad)} shapes in the webcam zone")
    sys.exit(1 if bad else 0)
