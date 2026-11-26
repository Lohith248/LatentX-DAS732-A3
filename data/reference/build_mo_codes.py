"""One-off: LAPD MO code lookup PDF -> data/reference/mo_codes.csv (code, description, section).

The PDF is attached to the dataset page (see README.md here). It needs pypdf, which is not in the
project environment because nothing else uses it. Run once, from the repo root:
    uv pip install --target <tmp> pypdf
    PYTHONPATH=<tmp> .venv/Scripts/python.exe data/reference/build_mo_codes.py data/raw/MO_CODES_Numerical_20191119.pdf
"""
import csv
import re
import sys
from pathlib import Path

from pypdf import PdfReader

OUT = Path(__file__).with_name("mo_codes.csv")
CODE = re.compile(r"^(\d{4})\s*(.*)$")
PAGE_FURNITURE = re.compile(r"^(REV: \d\d/\d\d|NUMERICAL|\d+ of \d+)$")
SECTIONS = {"MO CODES": "General", "SUSPICIOUS ACTIVITY MO CODES (SAR USE ONLY)": "Suspicious activity",
            "TRAFFIC COLLISION MO CODES (CAD USE ONLY)": "Traffic collision"}


def parse(text: str) -> list[dict]:
    """Codes start a line with four digits; any other line continues the previous description.
    Page footers (SECTIONS) name the section of the codes above them."""
    rows, section_start = [], 0
    for raw in text.splitlines():
        line = " ".join(raw.split())
        if not line or PAGE_FURNITURE.match(line):
            continue
        if line in SECTIONS:
            # A page footer names the section of the codes since the previous footer.
            for row in rows[section_start:]:
                row["section"] = SECTIONS[line]
            section_start = len(rows)
            continue
        m = CODE.match(line)
        if m:
            rows.append({"code": m.group(1), "description": m.group(2), "section": ""})
        elif rows:
            rows[-1]["description"] = f"{rows[-1]['description']} {line}".strip()
    assert all(row["section"] for row in rows), "codes after the last footer"
    return rows


def main(pdf: str) -> None:
    text = "\n".join(page.extract_text() for page in PdfReader(pdf).pages)
    rows = parse(text)
    codes = [r["code"] for r in rows]
    assert len(codes) == len(set(codes)), "duplicate codes"
    with OUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["code", "description", "section"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} codes -> {OUT}")


if __name__ == "__main__":
    main(sys.argv[1])
