"""Rebuild everything from the frozen CSV: shared preparation, then each workflow that exists.

Run: python run_all.py
"""
import importlib
import importlib.util

from shared import prepare

WORKFLOWS = ["workflows.w1_when.build", "workflows.w2_where.build", "workflows.w3_what.build"]


def main() -> None:
    prepare.main()
    for name in WORKFLOWS:
        if importlib.util.find_spec(name) is None:
            print(f"skip {name}: not written yet")
            continue
        importlib.import_module(name).main()


if __name__ == "__main__":
    main()
