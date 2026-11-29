"""Draw the webcam zone (x >= 1440, y >= 760 at 1920x1080) as a translucent box on rendered slides and app shots.

Run from the A3 folder: python slides/zone_overlay.py
Writes rendered/webcam_check/slide-NN.png, app_*.png and a montage per group.
"""
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
OUT = HERE / "rendered" / "webcam_check"
ZX, ZY = 1440, 760


def overlay(src, dst):
    im = Image.open(src).convert("RGB").resize((1920, 1080), Image.LANCZOS)
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rectangle([ZX, ZY, 1919, 1079], fill=(194, 24, 91, 70), outline=(194, 24, 91, 255), width=4)
    Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB").save(dst)
    return dst


def montage(files, dst, cols=4, w=640, h=360):
    rows = (len(files) + cols - 1) // cols
    m = Image.new("RGB", (cols * w + (cols + 1) * 8, rows * h + (rows + 1) * 8), "#9CA3AF")
    for i, f in enumerate(files):
        m.paste(Image.open(f).resize((w, h), Image.LANCZOS), (8 + (i % cols) * (w + 8), 8 + (i // cols) * (h + 8)))
    m.save(dst)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    slides = [overlay(p, OUT / p.name) for p in sorted((HERE / "rendered").glob("slide-*.png"))]
    apps = [overlay(p, OUT / f"app_{p.name}") for p in sorted((OUT / "raw").glob("*.png"))]
    montage(slides, OUT / "montage_slides.png")
    montage(apps, OUT / "montage_app.png", cols=3)
    print(len(slides), "slides,", len(apps), "app shots")
