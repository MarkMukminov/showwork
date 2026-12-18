"""Write the CAD parameters of rde_assembly as a CSV file and a Fusion script.

Run, from the showwork folder:  python3 scripts/rde/_fusion_export.py [folder]
The default folder is ../rde-study/fusion, next to the showwork folder.
The name starts with "_", so the website does not show this file as a page.

Fusion does not replace existing parameters when it imports a CSV file.
It makes copies with new names. So the script that this file writes sets each
parameter by name. It makes the parameter if the name is new.
The Fusion script was NOT tested in Fusion.
"""
import csv
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))

import showwork  # noqa: E402

SCALE = {"mm": 1e3, "deg": 180 / math.pi, "": 1.0}

FUSION_SCRIPT = '''"""Set the user parameters of the open Fusion design from a CSV file.

NOT TESTED in Fusion. Run it in a copy of your design first.
Columns of the CSV file: Name, Value, Unit, Comment.
A parameter with the same name (upper and lower case count) gets the new value.
A new name makes a new parameter. Nothing is deleted.
"""
import csv
import traceback

import adsk.core
import adsk.fusion


def run(context):
    app = adsk.core.Application.get()
    ui = app.userInterface
    try:
        dialog = ui.createFileDialog()
        dialog.title = "Choose rde_parameters.csv"
        dialog.filter = "CSV (*.csv)"
        if dialog.showOpen() != adsk.core.DialogResults.DialogOK:
            return
        design = adsk.fusion.Design.cast(app.activeProduct)
        params = design.userParameters
        changed, added = [], []
        with open(dialog.filename, newline="") as handle:
            for row in csv.DictReader(handle):
                name, unit = row["Name"], row["Unit"]
                text = row["Value"] + (" " + unit if unit else "")
                found = params.itemByName(name)
                if found:
                    found.expression = text
                    changed.append(name)
                else:
                    params.add(name, adsk.core.ValueInput.createByString(text),
                               unit, row["Comment"])
                    added.append(name)
        ui.messageBox("Changed %d, added %d.\\nAdded: %s"
                      % (len(changed), len(added), ", ".join(added) or "none"))
    except Exception:
        ui.messageBox("Failed:\\n" + traceback.format_exc())
'''


def main():
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "rde-study" / "fusion"
    folder.mkdir(parents=True, exist_ok=True)
    sheet = showwork.Run(ROOT).load("rde/rde_assembly")
    rows = [[name, f"{value.si * SCALE[unit]:.6g}", unit, meaning]
            for name, value, unit, meaning in sheet.fusion]
    with open(folder / "rde_parameters.csv", "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["Name", "Value", "Unit", "Comment"])
        writer.writerows(rows)
    (folder / "set_user_parameters.py").write_text(FUSION_SCRIPT)
    print(f"Wrote {len(rows)} parameters to {folder}")


if __name__ == "__main__":
    main()
