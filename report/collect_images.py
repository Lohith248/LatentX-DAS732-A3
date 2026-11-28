"""Copy every report figure to images/FigN.png in report order, and print the mapping.

Reads the section files in main.tex \\input order, takes \\includegraphics paths in order of
appearance (commented lines skipped), and copies each to ../images/FigN.png. A vector PDF (the
workflow diagrams) is copied as the PNG that shared/workflow_diagram.save renders beside it. This is the one
place where report order sets figure numbers. Run from anywhere: python report/collect_images.py
Self-check: python report/collect_images.py --self-check
"""
import re
import shutil
import sys
from pathlib import Path

REPORT = Path(__file__).resolve().parent
IMAGES = REPORT.parent / "images"
INPUT = re.compile(r"\\input\{([^}]+)\}")
GRAPHIC = re.compile(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}")


def uncommented(tex: str) -> str:
    return "\n".join(re.split(r"(?<!\\)%", line)[0] for line in tex.splitlines())


def figure_paths(main: str, read) -> list[str]:
    """Graphics paths in order: main.tex's own text and each \\input file, as they appear."""
    found = []
    for name in INPUT.findall(uncommented(main)):
        found += GRAPHIC.findall(uncommented(read(name if name.endswith(".tex") else name + ".tex")))
    return found


def self_check() -> None:
    files = {"a.tex": "\\includegraphics[width=1in]{x/one.png}\n% \\includegraphics{no.png}",
             "b.tex": "text \\includegraphics{two.png} and \\includegraphics{three.png}"}
    main = "\\input{a}\n% \\input{c}\n\\input{b}"
    assert figure_paths(main, files.__getitem__) == ["x/one.png", "two.png", "three.png"]
    print("self-check passed")


def main() -> None:
    paths = figure_paths((REPORT / "main.tex").read_text(encoding="utf-8"),
                         lambda name: (REPORT / name).read_text(encoding="utf-8"))
    IMAGES.mkdir(exist_ok=True)
    for n, path in enumerate(paths, start=1):
        shutil.copyfile((REPORT / path).with_suffix(".png"), IMAGES / f"Fig{n}.png")
        print(f"Fig{n}.png <- {path}")


if __name__ == "__main__":
    self_check() if "--self-check" in sys.argv else main()
