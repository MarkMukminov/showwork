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
    "throat_D": "throat_D", "taper_deg": "taper_angle", "ip_tilt": "fuel_hole_tilt",
    "web_t": "web_t", "holeplate_t": "holeplate_t", "pilot_t": "center_seat_depth",
    "tongue_groove_ID": "tongue_groove_ID", "tongue_groove_OD": "tongue_groove_OD",
    "tongue_groove_depth": "tongue_groove_depth", "tongue_ID": "tongue_ID",
    "tongue_OD": "tongue_OD", "tongue_h": "tongue_h", "seal_tube_ID": "seal_tube_ID",
    "seal_tube_OD": "seal_tube_OD", "seal_tube_depth": "seal_tube_depth", "plate_OD": "plate_OD",
    "ring_seat_ID": "ring_seat_ID", "ring_seat_OD": "ring_seat_OD", "ring_t": "ring_t",
    "ring_hole_n": "ring_hole_N", "ring_hole_d": "ring_hole_D", "groove_depth": "seal_groove_depth",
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
# It never changes or deletes a parameter that is already there.
import math
import traceback

import adsk.core
import adsk.fusion

# (name, value, unit, note)
VALUES = [
%s]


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
        added, same, differ, failed = [], [], [], []
        for name, value, unit, note in VALUES:
            old = have.get(name.lower())
            if old:
                # Fusion holds lengths in cm and angles in radians
                now = old.value / 2.54 if unit == "in" else (
                    math.degrees(old.value) if unit == "deg" else old.value)
                if abs(abs(now) - value) > 0.0005:
                    differ.append("%%s: yours %%.4f, current %%.4f %%s" %% (old.name, abs(now), value, unit))
                else:
                    same.append(old.name)
                continue
            text = ("%%g %%s" %% (value, unit)).strip()
            made = design.userParameters.add(name, adsk.core.ValueInput.createByString(text), unit, note)
            (added if made else failed).append(name)
        lines = ["Added %%d, already correct %%d." %% (len(added), len(same))]
        if differ:
            lines += ["", "Kept yours, but the value is out of date:"] + differ
        if failed:
            lines += ["", "Could not add: " + ", ".join(failed)]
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
        "description": {"": "Add the missing RDE dimensions to the parameter table"},
        "supportedOS": "windows|mac", "editEnabled": True}, indent=2) + "\n")
    print(len(rows), "values written")


if __name__ == "__main__":
    main()
