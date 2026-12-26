"""Build a reference model of the RDE injector and chamber from the current page values.

Run from the showwork folder:  python3 cad/rde_mockup.py
Needs: pip install build123d matplotlib
Writes cad/rde_mockup.step (open it in Fusion) and cad/rde_section.png.
Units are mm. Z is the engine axis. z = 0 is the injector face. The chamber goes to +z.

It is a MOCKUP, not a drawing. Where the pages do not fix something, this file picks it
and says so under ASSUMED.
"""
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from build123d import (Box, Compound, Cylinder, Location, Solid, Axis, Plane, Polyline, make_face,
                       revolve, export_step)

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import showwork_site  # noqa: E402

page = showwork_site.load("rde/rde_assembly")
dim = {name: value.si * {"mm": 1e3, "deg": 180 / math.pi, "": 1.0}[unit]
       for name, value, unit, _ in page.fusion}

# ASSUMED: not on any page.
TAPER = 20.0          # deg, center body taper to the throat (team, preliminary)

n = int(dim["hole_count"])
L = dim["chamber_L"]
bore, cb, throat = dim["bore_D"] / 2, dim["cb_D"] / 2, dim["cb_D"] / 2 + dim["taper_w"]
TUBE_WALL = dim["tube_OD"] / 2 - bore
pilot, web, t_hp, t_man = dim["pilot_t"], dim["web_t"], dim["holeplate_t"], dim["manifold_t"]
plate = dim["plate_OD"] / 2
r_ox, r_ip = dim["ox_circle_D"] / 2, dim["ip_circle_D"] / 2
d_ox, d_ip, tilt = dim["hole_ox_d"], dim["hole_ip_d"], math.radians(dim["ip_tilt"])
ox_in, ox_out = dim["plen_ox_ID"] / 2, dim["plen_ox_OD"] / 2
ip_in, ip_out = dim["plen_ip_ID"] / 2, dim["plen_ip_OD"] / 2
relief = t_hp - web   # the plenum pocket in the back of the hole plate
depth = dim["plen_depth"]
# The middle ring is thinner than the inner and outer rings, so its groove is shallower.
g_depth = {"in": dim["groove_depth_end"], "mid": dim["groove_depth"],
           "out": dim["groove_depth_end"]}
taper_len = (throat - cb) / math.tan(math.radians(TAPER))


def ring(r_in, r_out, z0, z1):
    s = Cylinder(r_out, z1 - z0).moved(Location((0, 0, (z0 + z1) / 2)))
    if r_in > 0:
        s -= Cylinder(r_in, z1 - z0).moved(Location((0, 0, (z0 + z1) / 2)))
    return s


# ---- hole plate: z from -t_hp to 0
hole_plate = ring(0, plate, -t_hp, 0)
hole_plate -= ring(0, cb, -pilot, 0)                      # seat of the center body
fn1, fn2 = dim["tongue_groove_ID"] / 2, dim["tongue_groove_OD"] / 2
mn1, mn2 = dim["tongue_ID"] / 2, dim["tongue_OD"] / 2
tg1, tg2 = dim["seal_tube_ID"] / 2, dim["seal_tube_OD"] / 2
hole_plate -= ring(fn1, fn2, -dim["tongue_groove_depth"], 0)    # tongue groove
hole_plate -= ring(tg1, tg2, -dim["seal_tube_depth"], 0)        # tube O-ring groove
hole_plate -= ring(ox_in, ox_out, -t_hp, -t_hp + relief)  # N2O plenum pocket
hole_plate -= ring(ip_in, ip_out, -t_hp, -t_hp + relief)  # IPA plenum pocket
tools = []
for k in range(n):
    a = 2 * math.pi * k / n
    c, s = math.cos(a), math.sin(a)
    tools.append(Solid.make_cylinder(d_ox / 2, web, Plane(origin=(r_ox * c, r_ox * s, -web),
                                                          z_dir=(0, 0, 1))))
    # IPA: enters from the back, further out, and points in at the tilt angle
    d = (-math.sin(tilt) * c, -math.sin(tilt) * s, math.cos(tilt))
    top = (r_ip * c, r_ip * s, 0.0)
    back, over = web / math.cos(tilt), 1.0
    start = tuple(p - (back + over) * q for p, q in zip(top, d))
    tools.append(Solid.make_cylinder(d_ip / 2, back + 2 * over, Plane(origin=start, z_dir=d)))
hole_plate = hole_plate - tools

# ---- manifold plate: below the hole plate
z1, z0 = -t_hp, -t_hp - t_man
manifold = ring(0, plate, z0, z1)
manifold -= ring(ox_in, ox_out, z1 - depth, z1)
if dim["plen_ip_depth"] > 0:
    manifold -= ring(ip_in, ip_out, z1 - dim["plen_ip_depth"], z1)
for key in ("in", "mid", "out"):
    manifold -= ring(dim[f"seal_{key}_ID"] / 2, dim[f"seal_{key}_OD"] / 2, z1 - g_depth[key], z1)


# the baffle ring seat, and the ring that sits in it
ci, co, ring_t = dim["ring_seat_ID"] / 2, dim["ring_seat_OD"] / 2, dim["ring_t"]
manifold -= ring(ci, co, z1 - ring_t, z1)


def drill(r, clock, dia, za, zb):
    a = math.radians(clock)
    return Cylinder(dia / 2, zb - za).moved(Location((r * math.cos(a), r * math.sin(a), (za + zb) / 2)))


thread = dim["port_thread_depth"]
floor_ox = z1 - depth
floor_ip = z1 - dim["plen_ip_depth"]     # with no IPA groove, the passage runs up to the plate joint
ports = [(dim["port_ox_circle_D"], dim["port_ox_angle"] + k * 360 / dim["port_ox_n"],
          dim["port_ox_tap_d"], dim["port_ox_pass_d"], floor_ox) for k in range(int(dim["port_ox_n"]))]
ports.append((dim["port_ip_circle_D"], dim["port_ip_angle"], dim["port_ip_tap_d"], dim["port_ip_pass_d"], floor_ip))
for circle, clock, port, bore_d, floor in ports:
    manifold -= drill(circle / 2, clock, port, z0, z0 + thread)       # tap drill, threaded
    manifold -= drill(circle / 2, clock, bore_d, z0 + thread, floor)  # passage into the plenum
for k in range(int(dim["bolt_n"])):
    clock = dim["bolt_angle"] + k * 360 / dim["bolt_n"]
    manifold -= drill(dim["bolt_circle_D"] / 2, clock, dim["bolt_clear_d"], z0, z1)
    hole_plate -= drill(dim["bolt_circle_D"] / 2, clock, dim["bolt_clear_d"], -t_hp, 0)

baffle = ring(ci + 0.05, co - 0.05, z1 - ring_t, z1)
n_ports, n_holes = int(dim["port_ox_n"]), int(dim["ring_hole_n"])
per_arc = n_holes // n_ports
blank = math.degrees(math.asin(min(1.0, (dim["port_ox_tap_d"] / 2 + dim["ring_hole_d"]) / ((ox_in + ox_out) / 2))))
for p_ in range(n_ports):
    start, arc = p_ * 360 / n_ports + blank, 360 / n_ports - 2 * blank
    for h_ in range(per_arc):
        baffle -= drill((ox_in + ox_out) / 2, start + arc * h_ / (per_arc - 1), dim["ring_hole_d"],
                        z1 - ring_t, z1)

# ---- tube and center body
tube = ring(bore, bore + TUBE_WALL, 0, L) + ring(mn1, mn2, -dim["tongue_h"], 0)
col_z, col_h = dim["collar_z"], dim["collar_h"]
r_od = bore + TUBE_WALL
tube -= ring(dim["collar_groove_D"] / 2, r_od + 1, col_z, col_z + col_h)
# nothing of the tube or its grooves may cut an IPA hole
for name, cut in (("tube", tube), ("tongue groove", ring(fn1, fn2, -dim["tongue_groove_depth"], 0)),
                  ("O-ring groove", ring(tg1, tg2, -dim["seal_tube_depth"], 0))):
    worst = tools[1] & cut   # tools[1] is one IPA hole; the rings are the same all round
    print(f"IPA hole against the {name}: {0 if worst is None else worst.volume:.6f} mm3 overlap")
profile = [(0, 0, -pilot), (cb, 0, -pilot), (cb, 0, L - taper_len), (throat, 0, L), (0, 0, L),
           (0, 0, -pilot)]
center_body = revolve(make_face(Polyline(*profile)), axis=Axis.Z)
lip_r, up_r, z_lip = dim["cb_stock_ID"] / 2, dim["cb_bore_D"] / 2, -pilot + dim["cb_lip_h"]
center_body -= ring(0, lip_r, -pilot - 1, L + 1)
center_body -= ring(0, up_r, z_lip, L + 1)

# ---- center body disc and its bolts, from the back
disc = ring(dim["disc_vent_D"] / 2, dim["disc_D"] / 2, z_lip, z_lip + dim["disc_t"])
head_z = z0 + dim["center_cbore_depth"]
center_bolts = []
for k in range(int(dim["center_bolt_n"])):
    r_c, clock = dim["center_bolt_circle_D"] / 2, dim["bolt_angle"] + k * 360 / dim["center_bolt_n"]
    disc -= drill(r_c, clock, 6.35, z_lip - 1, z_lip + dim["disc_t"] + 1)
    manifold -= drill(r_c, clock, dim["bolt_clear_d"], z0, z1)
    manifold -= drill(r_c, clock, dim["center_cbore_D"], z0, head_z)
    hole_plate -= drill(r_c, clock, dim["bolt_clear_d"], -t_hp, 0)
    center_bolts.append(drill(r_c, clock, 6.35, head_z, head_z + dim["center_bolt_L"])
                        + drill(r_c, clock, 9.5, head_z - 6.35, head_z))

# ---- split collar, clamp ring, rods and nuts
collar = ring(dim["collar_groove_D"] / 2, dim["collar_OD"] / 2, col_z, col_z + col_h)
cut = Box(4 * plate, 0.6, col_h + 2).moved(Location((0, 0, col_z + col_h / 2)))
halves = sorted((collar - cut).solids(), key=lambda q: q.center().Y)
ring_top = col_z + dim["clamp_ring_t"]
clamp = ring(dim["clamp_ring_ID"] / 2, plate, col_z, ring_top) - ring(0, dim["clamp_cbore_D"] / 2, col_z, col_z + col_h)
rods = []
nh, nw = dim["nut_h"], dim["nut_w"]
for k in range(int(dim["bolt_n"])):
    r_b, clock = dim["bolt_circle_D"] / 2, dim["bolt_angle"] + k * 360 / dim["bolt_n"]
    clamp -= drill(r_b, clock, dim["bolt_clear_d"], col_z - 1, ring_top + 1)
    rod = drill(r_b, clock, 6.35, z0 - nh - 2, ring_top + nh + 2)
    for za in (z0 - nh, 0, ring_top):
        rod += drill(r_b, clock, nw, za, za + nh)
    rods.append(rod)

parts = []
for name, shape in (("hole_plate", hole_plate), ("manifold_plate", manifold), ("outer_tube", tube),
                    ("center_body", center_body), ("baffle_ring", baffle), ("center_disc", disc),
                    ("collar_half_1", halves[0]), ("collar_half_2", halves[1]), ("clamp_ring", clamp),
                    *[(f"center_bolt_{i + 1}", q) for i, q in enumerate(center_bolts)],
                    *[(f"rod_{i + 1}", q) for i, q in enumerate(rods)]):
    solid = shape if not isinstance(shape, list) else Compound(children=shape)
    solid.label = name
    print(f"{name:15s} solids={len(solid.solids())} volume={solid.volume / 1000:8.1f} cm3 valid={solid.is_valid}")
    parts.append(solid)
# no two parts may share volume
for i, a_ in enumerate(parts):
    for b_ in parts[i + 1:]:
        hit = a_ & b_
        volume = 0 if hit is None else sum(q.volume for q in hit.solids())
        if volume > 0.5:
            print(f"CLASH {a_.label} / {b_.label}: {volume:.1f} mm3")
export_step(Compound(label="rde_injector_chamber", children=parts), str(ROOT / "cad" / "rde_mockup.step"))

# ---- half section drawing (r to the right, z up)
fig, (ax, zoom) = plt.subplots(1, 2, figsize=(14, 9), gridspec_kw={"width_ratios": [1.15, 1]})
COL = {"hole": "#b9c7da", "man": "#d9d9d9", "tube": "#c9dcc4", "cb": "#e8d8b8"}


def box(a, r0, r1, za, zb, color, edge="black"):
    a.add_patch(plt.Rectangle((r0, za), r1 - r0, zb - za, fc=color, ec=edge, lw=0.6))


for a in (ax, zoom):
    box(a, 0, plate, -t_hp, 0, COL["hole"])
    box(a, 0, plate, z0, z1, COL["man"])
    box(a, 0, cb, -pilot, 0, "white", "none")
    box(a, fn1, fn2, -dim["tongue_groove_depth"], 0, "white")
    box(a, tg1, tg2, -dim["seal_tube_depth"], 0, "#444444")
    box(a, bore, bore + TUBE_WALL, 0, L, COL["tube"])
    box(a, mn1, mn2, -dim["tongue_h"], 0, COL["tube"])
    a.add_patch(plt.Polygon([(lip_r, -pilot), (cb, -pilot), (cb, L - taper_len), (throat, L),
                             (up_r, L), (up_r, z_lip), (lip_r, z_lip)], fc=COL["cb"], ec="black", lw=0.6))
    box(a, dim["disc_vent_D"] / 2, dim["disc_D"] / 2, z_lip, z_lip + dim["disc_t"], "#c8a870")
    box(a, dim["collar_groove_D"] / 2, dim["collar_OD"] / 2, col_z, col_z + col_h, "#d9534f")
    box(a, dim["collar_OD"] / 2 + 0.2, plate, col_z, ring_top, "#b39ddb")
    for lo, hi in ((ox_in, ox_out), (ip_in, ip_out)):
        box(a, lo, hi, -t_hp, -t_hp + relief, "white")
        d_ = depth if lo == ox_in else dim["plen_ip_depth"]
        if d_ > 0:
            box(a, lo, hi, z1 - d_, z1, "white")
    box(a, ci, co, z1 - ring_t, z1, "#c9a227")
    for key in ("in", "mid", "out"):
        for r0_, r1_ in ((dim[f"seal_{key}_ID"] / 2, dim[f"seal_{key}_OD"] / 2),):
            box(a, r0_, r1_, z1 - g_depth[key], z1, "#444444")
    a.add_patch(plt.Rectangle((r_ox - d_ox / 2, -web), d_ox, web, fc="#2b63b8", ec="none"))
    a.plot([r_ip, r_ip + web * math.tan(tilt)], [0, -web], color="#d2382a", lw=1.6)
    r_bolt = dim["bolt_circle_D"] / 2
    box(a, r_bolt - dim["bolt_clear_d"] / 2, r_bolt + dim["bolt_clear_d"] / 2, z0, 0, "white")
    a.set_aspect("equal")
    a.set_xlabel("radius, mm")
ax.set_xlim(0, plate + 4)
ax.set_ylim(z0 - 4, L + 4)
ax.set_ylabel("z, mm (0 = injector face)")
ax.set_title("Half section (bolt and holes drawn in one plane)")
zoom.set_xlim(46, 78)
zoom.set_ylim(-22, 6)
zoom.set_title("Injector face detail: N2O blue, IPA red")
note = dict(fontsize=8.5, arrowprops=dict(arrowstyle="->", lw=0.6))
zoom.annotate(f"gap {bore - cb:.2f}", ((bore + cb) / 2, 2.5), (53, 4.2), **note)
zoom.annotate(f"N2O {d_ox:.3f} dia on {2 * r_ox:.2f} circle", (r_ox, -2.5), (52.5, 1.5), **note)
zoom.annotate(f"IPA {d_ip:.3f} dia at {dim['ip_tilt']:.0f} deg\nexit on {2 * r_ip:.2f} circle",
              (r_ip + 2.5, -2.5), (68.5, 2.2), **note)
zoom.annotate(f"web {web:.2f}", (r_ox - 0.85, -web), (52.5, -5), **note)
zoom.annotate(f"N2O plenum {2 * ox_in:.2f} / {2 * ox_out:.2f}", (58, -14), (52.5, -21), **note)
zoom.annotate(f"IPA plenum {2 * ip_in:.2f} / {2 * ip_out:.2f}", (73, -14), (66, -21), **note)
ax.annotate(f"tube ID {2 * bore:.2f}, wall {TUBE_WALL:.2f}\n", (bore + 3, 60), (12, 70), **note)
ax.annotate(f"center body {2 * cb}\ntaper {TAPER:.0f} deg to {2 * throat:.2f}", (throat, L - 0.5), (8, 82), **note)
ax.annotate(f"chamber {L:.0f}", (cb + 1.7, 45), (20, 45), **note)
ax.annotate(f"plate OD {2 * plate:.2f}", (plate, z0 + 6), (100 - 72, -46 + 14), **note)
fig.tight_layout()
fig.savefig(ROOT / "cad" / "rde_section.png", dpi=170)
