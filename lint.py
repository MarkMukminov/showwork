"""Check a script before you add it to showwork.

    python3 lint.py path/to/script.py
    python3 lint.py path/to/script.audit.json    (a template for an old script)

It ends with exit code 1 if there is an error.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
os.environ["MPLBACKEND"] = "Agg"  # open no window

import showwork_lint  # noqa: E402


def main(name):
    path = Path(name).resolve()
    template = path.name.endswith(".audit.json")
    if template:
        path = path.with_name(path.name[:-len(".audit.json")] + ".py")
    beside = path.with_name(path.stem + ".audit.json")
    if not (beside.is_file() if template else path.is_file()):
        sys.exit(f"There is no file {name}")
    scripts = ROOT / "scripts"
    if scripts in path.parents:  # in the library, so it can use other scripts
        found = showwork_lint.check(
            ROOT, path.relative_to(scripts).with_suffix("").as_posix())
    else:
        found = showwork_lint.check_text(
            path.read_text(encoding="utf-8") if path.is_file() else "",
            beside.read_text(encoding="utf-8") if beside.is_file() else "")
    print(showwork_lint.in_words(found))
    sys.exit(1 if any(p["level"] == "ERROR" for p in found) else 0)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
