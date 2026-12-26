"""Write cad/rde_params_fusion/, a Fusion script folder with the current CAD values.

    python3 cad/make_fusion_script.py

The values come from the assembly page. The names follow the names that are
already in the Fusion model.
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import showwork_site  # noqa: E402

# name on the page -> name in Fusion
NAMES = {
    # names that the Fusion model already has
    "ox_circle_D": "ox_circle_D", "hole_ox_d": "hole_ox_D", "ip_circle_D": "fuel_circle_d",
    "hole_ip_d": "hole_fuel_d", "bolt_circle_D": "bolt_circle_D", "bolt_clear_d": "bolt_clear_d",
    "hole_count": "Npairs", "seal_in_ID": "seal_in_ID", "seal_in_OD": "seal_in_OD",
    "seal_mid_ID": "seal_mid_ID", "seal_mid_OD": "seal_mid_OD", "seal_out_ID": "seal_out_ID",
    "seal_out_OD": "seal_out_OD", "plen_ox_ID": "plen_ox_ID", "plen_ox_OD": "plen_ox_OD",
    "plen_ip_ID": "plen_fuel_ID", "plen_ip_OD": "plen_fuel_OD", "holeplate_pocket": "plenumdepth",
    "cb_D": "centerbody_D", "bore_D": "bore_d", "tube_OD": "wall_OD", "chamber_L": "chamber_length",
    "manifold_t": "manifold_t", "plen_depth": "man_plen_depth", "plen_ip_depth": "man_fuel_plen_depth", "port_ip_circle_D": "fuel_port_D",
    "port_ox_circle_D": "ox_port_circle_D",
    # new names, in the same style
    "taper_w": "taper_w", "taper_deg": "taper_angle", "ip_tilt": "fuel_hole_tilt",
    "web_t": "web_t", "holeplate_t": "holeplate_t", "pilot_t": "center_seat_depth",
    "tongue_groove_ID": "tongue_groove_ID", "tongue_groove_OD": "tongue_groove_OD",
    "tongue_groove_depth": "tongue_groove_depth", "tongue_ID": "tongue_ID",
    "tongue_OD": "tongue_OD", "tongue_h": "tongue_h", "seal_tube_ID": "seal_tube_ID",
    "seal_tube_OD": "seal_tube_OD", "seal_tube_depth": "seal_tube_depth", "plate_OD": "plate_OD",
    "ring_seat_ID": "ring_seat_ID", "ring_seat_OD": "ring_seat_OD", "ring_t": "ring_t",
    "ring_hole_n": "ring_hole_N", "ring_hole_d": "ring_hole_D", "groove_depth": "seal_groove_depth",
    "groove_depth_end": "seal_end_depth",
    "bolt_n": "bolt_N", "port_ox_tap_d": "ox_port_tap_D", "port_ip_tap_d": "fuel_port_tap_D", "port_ox_n": "ox_port_N",
    "port_ox_angle": "ox_port_angle", "port_ip_angle": "fuel_port_angle",
    **{k: k for k in (
        "collar_groove_D", "collar_OD", "collar_h", "collar_z", "clamp_ring_ID", "clamp_ring_t",
        "clamp_cbore_D", "rod_L", "cb_stock_ID", "cb_bore_D", "cb_lip_h", "disc_D", "disc_t",
        "disc_vent_D", "disc_tap_D", "center_bolt_circle_D", "center_bolt_n", "center_cbore_D",
        "center_cbore_depth", "center_bolt_L", "nut_h", "nut_w")},
    "port_thread_depth": "port_thread_depth", "port_ox_pass_d": "ox_port_pass_D",
    "port_ip_pass_d": "fuel_port_pass_D", "port_ip_n": "fuel_port_N", "bolt_angle": "bolt_angle",
}

TEMPLATE = '''# Made by cad/make_fusion_script.py from the assembly page. Do not edit by hand.
# Adds the dimensions that the Fusion parameter table does not have yet.
# It changes a parameter that is already there only after you say yes. It deletes nothing.
import math
import re
import traceback

import adsk.core
import adsk.fusion

# (name, value, unit, note)
VALUES = [
%s]


# an expression that is one number with an optional unit, so no formula is lost
PLAIN = re.compile(r'^\\s*-?\\s*[0-9]*\\.?[0-9]+\\s*(in|mm|cm|m|mil|deg|rad|")?\\s*$')


def read(par, unit):
    # Fusion holds lengths in cm and angles in radians
    if unit == "in":
        return par.value / 2.54
    return math.degrees(par.value) if unit == "deg" else par.value


def wrong(par, value, unit):
    return abs(abs(read(par, unit)) - value) > 0.0005


def describe(par, value, unit):
    was = par.expression if not PLAIN.match(par.expression) else "%%.4f" %% read(par, unit)
    return "%%s: %%s  ->  %%.4f %%s" %% (par.name, was, value, unit)


def ask(ui, text, buttons):
    return ui.messageBox(text, "RDE parameters", buttons,
                         adsk.core.MessageBoxIconTypes.QuestionIconType)


def replace(par, value, unit, changed, failed):
    try:
        sign = "-" if read(par, unit) < 0 else ""
        par.expression = ("%%s%%g %%s" %% (sign, value, unit)).strip()
        (failed if wrong(par, value, unit) else changed).append(par.name)
    except Exception:
        failed.append(par.name)


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        design = adsk.fusion.Design.cast(app.activeProduct)
        if not design:
            ui.messageBox("Open the design first.")
            return
        have = {p.name.lower(): p for p in design.allParameters}
        yes = adsk.core.DialogResults.DialogYes
        cancel = adsk.core.DialogResults.DialogCancel
        three = adsk.core.MessageBoxButtonTypes.YesNoCancelButtonType
        added, same, plain, formula, changed, kept, failed = [], [], [], [], [], [], []
        for name, value, unit, note in VALUES:
            old = have.get(name.lower())
            try:
                if old:
                    if not wrong(old, value, unit):
                        same.append(old.name)
                    elif PLAIN.match(old.expression):
                        plain.append((old, value, unit))
                    else:
                        formula.append((old, value, unit))
                    continue
                text = ("%%g %%s" %% (value, unit)).strip()
                made = design.userParameters.add(name, adsk.core.ValueInput.createByString(text), unit, note)
                (added if made else failed).append(name)
            except Exception:
                failed.append(name)
        if plain:
            rows = [describe(*item) for item in plain]
            while len(rows) > 20:
                ui.messageBox("Out of date (more on the next box):\\n\\n" + "\\n".join(rows[:20]), "RDE parameters")
                rows = rows[20:]
            answer = ask(ui, "Out of date:\\n\\n" + "\\n".join(rows) + "\\n\\nReplace all %%d?\\n"
                             "Yes = all, No = ask me one at a time, Cancel = change none" %% len(plain), three)
            for par, value, unit in plain:
                if answer != yes and answer != cancel:
                    one = ask(ui, describe(par, value, unit) + "\\n\\nReplace it? (Cancel = stop asking)", three)
                    if one == cancel:
                        answer = cancel
                    elif one != yes:
                        kept.append(par.name)
                        continue
                    else:
                        replace(par, value, unit, changed, failed)
                        continue
                if answer == cancel:
                    kept.append(par.name)
                else:
                    replace(par, value, unit, changed, failed)
        # formulas last, one at a time: the new numbers above may already have fixed them
        stop = False
        for par, value, unit in formula:
            if not wrong(par, value, unit):
                same.append(par.name)
                continue
            if not stop:
                one = ask(ui, describe(par, value, unit) + "\\n\\nThis one is a FORMULA. Yes replaces it with a "
                          "fixed number and the link is lost.\\n(Cancel = keep all remaining formulas)", three)
                if one == yes:
                    replace(par, value, unit, changed, failed)
                    continue
                stop = one == cancel
            kept.append(par.name)
        lines = ["Added %%d, replaced %%d, already correct %%d." %% (len(added), len(changed), len(same))]
        if kept:
            lines += ["", "Kept yours (out of date): " + ", ".join(kept)]
        if failed:
            lines += ["", "Could not add or set: " + ", ".join(failed)]
        ui.messageBox("\\n".join(lines), "RDE parameters")
    except Exception:
        if ui:
            ui.messageBox(traceback.format_exc())
'''


def main():
    sheet = showwork_site.load("rde/rde_assembly")
    rows = []
    for name, value, unit, note in sheet.fusion:
        if name not in NAMES:
            raise SystemExit(f"Give {name} a Fusion name in NAMES.")
        if unit in ("mm", "inch", "in", "thou"):
            number, out = round(value.si / 0.0254, 4), "in"
        else:
            number, out = float(value.number_text.replace(",", "")), ("deg" if unit == "deg" else "")
        rows.append(f"    ({NAMES[name]!r}, {number!r}, {out!r}, {note!r}),\n")
    # Fusion wants a folder that holds a script and a manifest with the same name
    folder = HERE / "rde_params_fusion"
    folder.mkdir(exist_ok=True)
    (folder / "rde_params_fusion.py").write_text(TEMPLATE % "".join(rows))
    (folder / "rde_params_fusion.manifest").write_text(json.dumps({
        "autodeskProduct": "Fusion360", "type": "script", "author": "",
        "description": {"": "Add missing RDE dimensions and replace old ones after asking"},
        "supportedOS": "windows|mac", "editEnabled": True}, indent=2) + "\n")
    print(len(rows), "values written")


if __name__ == "__main__":
    main()
