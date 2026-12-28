# Made by cad/make_fusion_script.py from the assembly page. Do not edit by hand.
# Adds the dimensions that the Fusion parameter table does not have yet.
# It changes a parameter that is already there only after you say yes. It deletes nothing.
import math
import re
import traceback

import adsk.core
import adsk.fusion

# (name, value, unit, note)
VALUES = [
    ('bore_d', 5.05, 'in', 'Tube bore'),
    ('wall_OD', 6.0, 'in', 'Tube outside diameter'),
    ('chamber_length', 3.5433, 'in', 'Chamber length'),
    ('centerbody_D', 4.7823, 'in', 'Center body diameter'),
    ('taper_w', 0.0115, 'in', 'Radial width of the center body taper'),
    ('taper_angle', 20.0, 'deg', 'Center body taper angle'),
    ('Npairs', 105.0, '', 'Pairs of holes'),
    ('hole_ox_D', 0.067, 'in', 'N2O hole diameter'),
    ('ox_circle_D', 4.8693, 'in', 'N2O hole circle'),
    ('hole_fuel_d', 0.012, 'in', 'IPA hole diameter'),
    ('fuel_circle_d', 5.013, 'in', 'IPA hole circle at the face'),
    ('fuel_hole_tilt', 45.0, 'deg', 'IPA tilt toward the N2O'),
    ('web_t', 0.2559, 'in', 'Metal under the holes'),
    ('holeplate_t', 0.374, 'in', 'Hole plate thickness'),
    ('center_seat_depth', 0.1181, 'in', 'Depth of the center body seat'),
    ('tongue_groove_ID', 5.1681, 'in', 'Tongue groove in the plate, inside'),
    ('tongue_groove_OD', 5.2862, 'in', 'Tongue groove in the plate, outside'),
    ('tongue_groove_depth', 0.0591, 'in', 'Tongue groove depth'),
    ('tongue_ID', 5.176, 'in', 'Tongue on the tube end, inside'),
    ('tongue_OD', 5.2783, 'in', 'Tongue on the tube end, outside'),
    ('tongue_h', 0.0394, 'in', 'Tongue height'),
    ('seal_tube_ID', 5.415, 'in', 'Tube O-ring groove, inside. Reference: width 3.53 ±0.08 mm (0.139 ±0.003 in)'),
    ('seal_tube_OD', 5.693, 'in', 'Tube O-ring groove, outside. Tolerance +0 / -0.13 mm (-0.005 in)'),
    ('seal_tube_depth', 0.077, 'in', 'Tube O-ring groove depth. Tolerance ±0.08 mm (±0.003 in)'),
    ('manifold_t', 1.0236, 'in', 'Manifold plate thickness'),
    ('plate_OD', 7.5261, 'in', 'Plate outside diameter'),
    ('plen_ox_ID', 3.9284, 'in', 'N2O plenum inside diameter'),
    ('plen_ox_OD', 4.952, 'in', 'N2O plenum outside diameter'),
    ('plen_fuel_ID', 5.4879, 'in', 'IPA plenum inside diameter'),
    ('plen_fuel_OD', 5.9603, 'in', 'IPA plenum outside diameter'),
    ('ring_seat_ID', 3.8497, 'in', 'Baffle ring seat in the manifold plate, inside'),
    ('ring_seat_OD', 5.0308, 'in', 'Baffle ring seat in the manifold plate, outside'),
    ('ring_t', 0.0591, 'in', 'Baffle ring thickness and seat depth'),
    ('ring_hole_N', 40.0, '', 'Holes in the baffle ring'),
    ('ring_hole_D', 0.1181, 'in', 'Baffle ring hole diameter'),
    ('collar_groove_D', 5.874, 'in', 'Collar groove diameter in the tube'),
    ('collar_OD', 6.2362, 'in', 'Split collar outside diameter'),
    ('collar_h', 0.2362, 'in', 'Collar and groove height'),
    ('collar_z', 0.2756, 'in', 'Collar underside above the face'),
    ('clamp_ring_ID', 6.0157, 'in', 'Clamp ring inside diameter'),
    ('clamp_ring_t', 0.5, 'in', 'Clamp ring thickness'),
    ('clamp_cbore_D', 6.252, 'in', 'Counterbore under the clamp ring, depth is collar_h'),
    ('rod_L', 2.8346, 'in', 'Threaded rod length, shortest'),
    ('cb_stock_ID', 4.0, 'in', 'Center body stock inside diameter, the lip'),
    ('cb_bore_D', 4.16, 'in', 'Center body bore above the lip'),
    ('cb_lip_h', 0.1969, 'in', 'Lip height from the bottom end'),
    ('disc_D', 4.1443, 'in', 'Center body disc diameter'),
    ('disc_t', 0.5, 'in', 'Center body disc thickness'),
    ('disc_vent_D', 0.315, 'in', 'Vent hole in the disc'),
    ('disc_tap_D', 0.201, 'in', '1/4-20 tap drill in the disc'),
    ('center_bolt_circle_D', 2.5, 'in', 'Center bolt circle'),
    ('center_bolt_n', 4.0, '', 'Center bolts'),
    ('center_cbore_D', 0.4409, 'in', 'Center bolt counterbore in the manifold back'),
    ('center_cbore_depth', 0.2559, 'in', 'Center bolt counterbore depth'),
    ('center_bolt_L', 1.75, 'in', 'Center bolt length'),
    ('nut_h', 0.2205, 'in', 'Nut height'),
    ('nut_w', 0.5051, 'in', 'Nut width across corners'),
    ('man_plen_depth', 0.3937, 'in', 'N2O plenum depth in the MANIFOLD plate'),
    ('man_fuel_plen_depth', 0.0, 'in', 'IPA groove depth in the MANIFOLD plate, 0 is none'),
    ('plenumdepth', 0.1181, 'in', 'Plenum pocket in the back of the HOLE plate'),
    ('seal_in_ID', 3.237, 'in', 'Inner O-ring groove, inside. Tolerance +0.13 / -0 mm (+0.005 in)'),
    ('seal_in_OD', 3.515, 'in', 'Inner O-ring groove, outside. Reference: width 3.53 ±0.08 mm (0.139 ±0.003 in)'),
    ('seal_mid_ID', 5.11, 'in', 'Middle O-ring groove, inside. Tolerance +0.13 / -0 mm (+0.005 in)'),
    ('seal_mid_OD', 5.318, 'in', 'Middle O-ring groove, outside. Reference: width 2.64 ±0.08 mm (0.104 ±0.003 in)'),
    ('seal_out_ID', 6.165, 'in', 'Outer O-ring groove, inside. Reference: width 3.53 ±0.08 mm (0.139 ±0.003 in)'),
    ('seal_out_OD', 6.443, 'in', 'Outer O-ring groove, outside. Tolerance +0 / -0.13 mm (-0.005 in)'),
    ('seal_groove_depth', 0.052, 'in', 'O-ring groove depth, MIDDLE seal only. Tolerance ±0.05 mm (±0.002 in)'),
    ('seal_end_depth', 0.077, 'in', 'O-ring groove depth, inner and outer seals. Tolerance ±0.08 mm (±0.003 in)'),
    ('bolt_N', 10.0, '', 'Number of bolts'),
    ('bolt_clear_d', 0.266, 'in', 'Bolt clearance hole. Also for the center bolts, through both plates'),
    ('bolt_circle_D', 6.7877, 'in', 'Bolt circle'),
    ('ox_port_tap_D', 0.5781, 'in', 'N2O port thread drill'),
    ('fuel_port_tap_D', 0.4375, 'in', 'IPA port thread drill'),
    ('port_thread_depth', 0.5339, 'in', 'Tap drill and thread depth from the back'),
    ('ox_port_pass_D', 0.4918, 'in', 'N2O passage from the thread into the plenum'),
    ('fuel_port_pass_D', 0.2162, 'in', 'IPA passage from the thread into the plenum'),
    ('ox_port_N', 2.0, '', 'N2O ports'),
    ('ox_port_circle_D', 4.4402, 'in', 'N2O port circle, from the engine axis'),
    ('ox_port_angle', 0.0, 'deg', 'Angle of the first N2O port'),
    ('fuel_port_D', 5.7241, 'in', 'IPA port circle, from the engine axis'),
    ('fuel_port_angle', 45.0, 'deg', 'Angle of the IPA port'),
    ('bolt_angle', 22.5, 'deg', 'Angle of the first bolt'),
    ('fuel_port_N', 1.0, '', 'IPA ports'),
]


# an expression that is one number with an optional unit, so no formula is lost
PLAIN = re.compile(r'^\s*-?\s*[0-9]*\.?[0-9]+\s*(in|mm|cm|m|mil|deg|rad|")?\s*$')


def read(par, unit):
    # Fusion holds lengths in cm and angles in radians
    if unit == "in":
        return par.value / 2.54
    return math.degrees(par.value) if unit == "deg" else par.value


def wrong(par, value, unit):
    return abs(abs(read(par, unit)) - value) > 0.0005


def describe(par, value, unit):
    was = par.expression if not PLAIN.match(par.expression) else "%.4f" % read(par, unit)
    return "%s: %s  ->  %.4f %s" % (par.name, was, value, unit)


def ask(ui, text, buttons):
    return ui.messageBox(text, "RDE parameters", buttons,
                         adsk.core.MessageBoxIconTypes.QuestionIconType)


def replace(par, value, unit, changed, failed):
    try:
        sign = "-" if read(par, unit) < 0 else ""
        par.expression = ("%s%g %s" % (sign, value, unit)).strip()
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
                text = ("%g %s" % (value, unit)).strip()
                made = design.userParameters.add(name, adsk.core.ValueInput.createByString(text), unit, note)
                (added if made else failed).append(name)
            except Exception:
                failed.append(name)
        if plain:
            rows = [describe(*item) for item in plain]
            while len(rows) > 20:
                ui.messageBox("Out of date (more on the next box):\n\n" + "\n".join(rows[:20]), "RDE parameters")
                rows = rows[20:]
            answer = ask(ui, "Out of date:\n\n" + "\n".join(rows) + "\n\nReplace all %d?\n"
                             "Yes = all, No = ask me one at a time, Cancel = change none" % len(plain), three)
            for par, value, unit in plain:
                if answer != yes and answer != cancel:
                    one = ask(ui, describe(par, value, unit) + "\n\nReplace it? (Cancel = stop asking)", three)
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
                one = ask(ui, describe(par, value, unit) + "\n\nThis one is a FORMULA. Yes replaces it with a "
                          "fixed number and the link is lost.\n(Cancel = keep all remaining formulas)", three)
                if one == yes:
                    replace(par, value, unit, changed, failed)
                    continue
                stop = one == cancel
            kept.append(par.name)
        lines = ["Added %d, replaced %d, already correct %d." % (len(added), len(changed), len(same))]
        if kept:
            lines += ["", "Kept yours (out of date): " + ", ".join(kept)]
        if failed:
            lines += ["", "Could not add or set: " + ", ".join(failed)]
        ui.messageBox("\n".join(lines), "RDE parameters")
    except Exception:
        if ui:
            ui.messageBox(traceback.format_exc())
