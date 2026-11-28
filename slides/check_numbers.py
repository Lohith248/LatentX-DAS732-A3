"""Check every number on the final slides, in their speaker notes and in SCRIPT_numbers.md / DEMO.md / VIVA.md against the sources.

Run from the A3 folder: python slides/check_numbers.py
A number passes if it appears in the report sections, a workflow README or a results.json (any rounding of a
stored value to 0-3 decimals, or as a percentage), or in APP_VALUES below (values the app shows live).
Exit code 1 if any number is not found.
"""
import json
import re
import sys
from pathlib import Path

from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent

# shown by the app during the demo, not stated in the report (checked live on 28 Nov, see DEMO.md)
APP_VALUES = {"1,000": "Where page slider value", "300": "Where page slider value",
              "4": "k value", "3": "k value / days", "0.8": "purity slider", "0.95": "purity slider",
              "0.9": "purity slider default", "30": "cut-off radio", "1": "cut-off radio / day 1",
              "10,640": "When, 1 day: records moved", "1.16": "When, 1 day: day-1 index",
              "8,472": "When, 30 days: records moved", "1.21": "When, 30 days: day-1 index",
              "281": "Where, 1,000 records: districts", "36": "Where, 1,000 records: chance",
              "153": "What, purity 0.8: codes kept", "60": "What, purity 0.8: definitional",
              "0.619": "What, purity 0.8: grid macro F1", "0.665": "What, purity 0.9: grid macro F1",
              "0.728": "What, purity 0.95: grid macro F1", "184": "What, purity 0.95: codes kept",
              "1920": "screen size", "1080": "screen size", "360": "webcam bubble", "270": "webcam bubble", "70": "chart width %", "8501": "app port", "80": "zoom"}
TRIVIAL = {"1", "2", "3", "5", "7", "10", "20", "50", "100", "200", "300", "1st", "2nd", "3rd"}


def corpus():
    text = []
    for p in sorted((ROOT / "report" / "sections").glob("*.tex")):
        text.append(p.read_text(encoding="utf-8"))
    for w in ("w1_when", "w2_where", "w3_what"):
        text.append((ROOT / "workflows" / w / "README.md").read_text(encoding="utf-8"))
    nums = set(re.findall(r"\d[\d,]*(?:\.\d+)?", "\n".join(text)))
    for n in list(nums):  # 1.10 also counts as 1.1
        if "." in n:
            nums.add(n.rstrip("0").rstrip("."))
    for w in ("w1_when", "w2_where", "w3_what"):
        def walk(o):
            if isinstance(o, dict):
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
            elif isinstance(o, (int, float)) and not isinstance(o, bool):
                for d in range(4):
                    for v in (o, o * 100):
                        s = f"{v:,.{d}f}"
                        nums.add(s)
                        nums.add(s.replace(",", ""))
            elif isinstance(o, str):
                nums.update(re.findall(r"\d[\d,]*(?:\.\d+)?", o))
        walk(json.loads((ROOT / "workflows" / w / "outputs" / "results.json").read_text(encoding="utf-8")))
    return nums


def sources():
    prs = Presentation(HERE / "LatentX_A3_video_final.pptx")
    for i, s in enumerate(prs.slides, 1):
        for sh in s.shapes:
            if sh.has_text_frame:
                yield f"slide {i}", sh.text_frame.text
        yield f"notes {i}", s.notes_slide.notes_text_frame.text.split("\n\n", 1)[-1]
    for name in ("SCRIPT_numbers.md", "DEMO.md", "VIVA.md"):
        p = HERE / name
        if p.exists():
            for ln in p.read_text(encoding="utf-8").splitlines():
                if not ln.startswith(("#", "|")):  # headings and tables hold times and word counts
                    yield name, ln


def main():
    known = corpus()
    missing, checked = [], 0
    for where, text in sources():
        text = re.sub(r"\b\d{1,2}:\d{2}\b", "", text)  # times
        text = re.sub(r"\blines? \d+(?:(?:, |-| and )\d+)*", "", text)  # report line references
        text = re.sub(r"\b(W[123]|K[12]|M[12]|PC[12]|BT\d+|Fig\. ?\d+)\b", "", text)
        for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text):
            n = n.rstrip(",.")
            checked += 1
            if n in known or n in APP_VALUES or n in TRIVIAL:
                continue
            missing.append((where, n, text.strip()[:90]))
    print(f"checked {checked} numbers")
    for m in sorted(set(missing)):
        print("NOT FOUND", *m, sep=" | ")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
