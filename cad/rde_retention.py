"""Concept models of two ways to hold the tube, with a center body made from tube stock.

    python3 cad/rde_mockup.py      (first)
    python3 cad/rde_retention.py

Writes cad/rde_split_collar.step and cad/rde_tie_rods.step. These are concepts to
choose from. Their sizes are not on a page yet.
"""
import math
import pathlib

from build123d import Align, Compound, Cylinder, Pos, export_step, import_step

HERE = pathlib.Path(__file__).resolve().parent
IN = 25.4

parts = {p.label: p for p in import_step(str(HERE / "rde_mockup.step")).children}
hole_plate, manifold = parts["hole_plate"], parts["manifold_plate"]
Z_BACK = manifold.bounding_box().min.Z
L = parts["outer_tube"].bounding_box().max.Z
BORE = 5.05 * IN / 2
CB = 4.7823 * IN / 2          # not the bounding box, which includes the taper
BOLT_R = 6.7877 * IN / 2
BOLT_CLEAR = 0.266 * IN
ROD = 0.25 * IN
ANGLES = [22.5 + 36 * k for k in range(10)]
CENTER_ANGLES = [22.5 + 90 * k for k in range(4)]
CENTER_R = 2.5 * IN / 2


def cyl(r, za, zb):
    return Pos(0, 0, za) * Cylinder(r, zb - za, align=(Align.CENTER, Align.CENTER, Align.MIN))


def ring(ri, ro, za, zb):
    return cyl(ro, za, zb) - cyl(ri, za, zb)


def at(r, deg, shape):
    a = math.radians(deg)
    return Pos(r * math.cos(a), r * math.sin(a), 0) * shape


# ---------------------------------------------- center body: tube stock, lip, disc
LIP_TOP, LIP_R, DISC_T = 2.0, 4.0 * IN / 2, 0.5 * IN
BORE_UP = 4.16 * IN / 2
taper_top = parts["center_body"] & ring(0, 200, L - 2, L + 1)     # the taper at the exit
center = ring(BORE_UP, CB, -3, L - 2) + ring(LIP_R, BORE_UP, -3, LIP_TOP) + (taper_top - cyl(BORE_UP, L - 3, L + 2))
disc = cyl(BORE_UP - 0.1, LIP_TOP, LIP_TOP + DISC_T) - cyl(4, -10, 40)    # with a vent hole
head_z = Z_BACK + 6.5                      # the head sits in a counterbore
screws = []
for deg in CENTER_ANGLES:
    disc -= at(CENTER_R, deg, cyl(ROD / 2, -10, 40))
    manifold -= at(CENTER_R, deg, cyl(BOLT_CLEAR / 2, Z_BACK, 0))
    manifold -= at(CENTER_R, deg, cyl(5.6, Z_BACK, head_z))
    hole_plate -= at(CENTER_R, deg, cyl(BOLT_CLEAR / 2, -20, 0))
    screws.append(at(CENTER_R, deg, cyl(ROD / 2, head_z, head_z + 1.75 * IN) + cyl(4.75, head_z - 6.35, head_z)))


def tube(extra=None):
    mn1, mn2 = 5.176 * IN / 2, 5.2783 * IN / 2
    body = ring(BORE, 6.0 * IN / 2, 0, L) + ring(mn1, mn2, -1.0, 0)    # 6 in stock, outside left as bought
    return body - extra if extra is not None else body


def rods(top):
    out = []
    for deg in ANGLES:
        rod = cyl(ROD / 2, Z_BACK - 8, top + 8)
        nuts = cyl(5.5, Z_BACK - 5.6, Z_BACK) + cyl(5.5, 0, 5.6) + cyl(5.5, top, top + 5.6)
        out.append(at(BOLT_R, deg, rod + (nuts - cyl(ROD / 2, Z_BACK - 9, top + 9))))
    return out


def holes_in(shape, za, zb):
    for deg in ANGLES:
        shape -= at(BOLT_R, deg, cyl(BOLT_CLEAR / 2, za, zb))
    return shape


def save(name, extra_parts):
    named = [("hole_plate", hole_plate), ("manifold_plate", manifold), ("center_body", center),
             ("center_disc", disc), ("baffle_ring", parts["baffle_ring"])]
    named += [(f"center_bolt_{i + 1}", s) for i, s in enumerate(screws)] + extra_parts
    for label, shape in named:
        shape.label = label
    export_step(Compound(label=name, children=[s for _, s in named]), str(HERE / f"{name}.step"))
    # no two parts may share volume
    for i, (a, sa) in enumerate(named):
        for b, sb in named[i + 1:]:
            hit = sa & sb
            volume = 0 if hit is None else sum(s.volume for s in hit.solids())
            if volume > 0.5:
                print(f"  CLASH {a} / {b}: {volume:.1f} mm3")
    print(name, "written,", len(named), "parts")


# ---------------------------------------------- option 1: split collar and clamp ring
GROOVE, COL_Z0, COL_H, COL_OUT, RING_T = 1.6, 7.0, 6.0, 3.0, 0.5 * IN
r_od = 6.0 * IN / 2
collar = ring(r_od - GROOVE, r_od + COL_OUT, COL_Z0, COL_Z0 + COL_H)
half = Pos(0, 0, COL_Z0) * __import__("build123d").Box(400, 0.6, COL_H + 2, align=(Align.CENTER, Align.CENTER, Align.MIN))
halves = sorted((collar - half).solids(), key=lambda s: s.center().Y)
clamp = ring(r_od + 0.2, 7.5261 * IN / 2, COL_Z0, COL_Z0 + RING_T) - cyl(r_od + COL_OUT + 0.1, COL_Z0, COL_Z0 + COL_H)
clamp = holes_in(clamp, 0, 60)
save("rde_split_collar",
     [("outer_tube", tube(ring(r_od - GROOVE, r_od + 1, COL_Z0, COL_Z0 + COL_H))),
      ("collar_half_1", halves[0]), ("collar_half_2", halves[1]), ("clamp_ring", clamp)]
     + [(f"rod_{i + 1}", r) for i, r in enumerate(rods(COL_Z0 + RING_T))])

# ---------------------------------------------- option 2: tie rods and a top ring
top_ring = ring(BORE + 2, 7.5261 * IN / 2, L - 3, L + RING_T) - cyl(r_od + 0.1, L - 3, L)
top_ring = holes_in(top_ring, L - 5, L + 30)
save("rde_tie_rods", [("outer_tube", tube()), ("top_ring", top_ring)]
     + [(f"rod_{i + 1}", r) for i, r in enumerate(rods(L + RING_T))])
