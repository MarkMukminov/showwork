"""Injector assembly: radial layout, O-ring seals, bolts, ports, and tolerances.

It takes numbers from rde_sizing.py and rde_holes.py. It gives the CAD
dimensions, the CAD checks, and a list of parameters for Fusion.
Run, from the showwork folder:  python3 run.py rde/rde_assembly
"""
import math
import random
from functools import lru_cache

from showwork import Equation, Rule, Sheet, Source, Table, together

sheet = Sheet(
    "Injector assembly",
    "Two plates, four O-rings (three at the plate joint, one under the tube), bolts, ports, and the effect of tolerances.")
sheet.require_sources()
sheet.also = {"mm": ("in", 25.4)}

IN = 0.0254  # metres in one inch

# ================================================================ sources

TEAM = Source(
    "Team relation",
    "Geometry and load relations that the team wrote down. No specific book cited.")
PARKER = Source(
    "Parker O-Ring Handbook",
    "Parker O-Ring Handbook ORD 5700. Design Chart 4-3, face seal glands, page "
    "4-18. Section 3.5, stretch. Section 3.7, gland fill. Design Table 4-2, ring "
    "sizes. The team copy is ORD-5700.pdf. The link is a university-hosted copy.",
    url="https://mfc.arizona.edu/sites/default/files/2022-02/parker_o-ring_handbook.pdf")
AS568 = Source(
    "AS568 size table",
    "SAE AS568 O-ring sizes: dash number, cross section, inside diameter. "
    "A distributor copy of the table.",
    url="https://www.gtweed.com/wp-content/uploads/AS568-standard-o-ring-sizing.pdf")
MISUMI = Source(
    "Misumi NPT chart",
    "Misumi, NPT drill and tap chart. Other charts differ by one drill size "
    "because they assume a taper reamer or not.",
    url="https://us.misumi-ec.com/blog/npt-drill-and-tap-chart/")
THREAD = Source(
    "Thread stress area",
    "Tensile stress area of a unified thread, 0.7854 (d - 0.9743 p)^2. "
    "No specific book cited.")
BEAM = Source(
    "Beam formula",
    "A strip with both edges fixed, with an even load, has a peak stress of "
    "P b^2 / (2 t^2). No specific book cited.")
TALK = Source(
    "Team discussion of 18 Dec 2026",
    "Team talk about drilled hole tolerances. The numbers are the team's own "
    "reading of a drill table. The table is not filed.")

# ================================================================ tables

# AS568 sizes that fit this engine: (dash number, cross section in, inside diameter in).
ORINGS = [
    # cross section 0.070 in
    (42, 0.070, 3.239), (43, 0.070, 3.489), (44, 0.070, 3.739), (45, 0.070, 3.989), (46, 0.070, 4.239), (47, 0.070, 4.489), (48, 0.070, 4.739), (49, 0.070, 4.989), (50, 0.070, 5.239),
    # cross section 0.103 in
    (152, 0.103, 3.237), (153, 0.103, 3.487), (154, 0.103, 3.737), (155, 0.103, 3.987), (156, 0.103, 4.237), (157, 0.103, 4.487), (158, 0.103, 4.737), (159, 0.103, 4.987), (160, 0.103, 5.237), (161, 0.103, 5.487), (162, 0.103, 5.737), (163, 0.103, 5.987), (164, 0.103, 6.237), (165, 0.103, 6.487), (166, 0.103, 6.737), (167, 0.103, 6.987),
    # cross section 0.139 in
    (235, 0.139, 3.109), (236, 0.139, 3.234), (237, 0.139, 3.359), (238, 0.139, 3.484), (239, 0.139, 3.609), (240, 0.139, 3.734), (241, 0.139, 3.859), (242, 0.139, 3.984), (243, 0.139, 4.109), (244, 0.139, 4.234), (245, 0.139, 4.359), (246, 0.139, 4.484), (247, 0.139, 4.609), (248, 0.139, 4.734), (249, 0.139, 4.859), (250, 0.139, 4.984), (251, 0.139, 5.109), (252, 0.139, 5.234), (253, 0.139, 5.359), (254, 0.139, 5.484), (255, 0.139, 5.609), (256, 0.139, 5.734), (257, 0.139, 5.859), (258, 0.139, 5.984), (259, 0.139, 6.234), (260, 0.139, 6.484), (261, 0.139, 6.734), (262, 0.139, 6.984)
]

# Parker Design Chart 4-3, liquids: (cross section, depth low, depth high,
# groove width low, groove width high). All in inches.
GROOVES = [
    (0.070, 0.050, 0.054, 0.101, 0.107),
    (0.103, 0.074, 0.080, 0.136, 0.142),
    (0.139, 0.101, 0.107, 0.177, 0.187),
]

# Misumi NPT chart: nominal size (in), threads per inch, tap drill (in).
NPT = [(0.25, 18, 0.4375), (0.375, 18, 0.578125), (0.5, 14, 0.71875),
       (0.75, 14, 0.921875)]

ORING_TABLE = Table(
    "AS568 sizes near this engine", ["Dash number", "Cross section (in)",
                                      "Inside diameter (in)"],
    [[d, cs, i] for d, cs, i in ORINGS], key="Dash number", source=AS568)


def groove_row(cs):
    """Groove limits (in) for a cross section in metres."""
    for row in GROOVES:
        if abs(row[0] - cs / IN) < 0.0015:
            return row
    raise ValueError("Use an O-ring cross section of 0.070, 0.103, or 0.139 in.")


# Parker Design Chart 4-3: plus or minus on the ring cross section, in inches.
CS_TOL = {0.070: 0.003, 0.103: 0.003, 0.139: 0.004}


def gland(cs):
    """(depth, its tolerance, width, its tolerance) in inches: the middle of each
    chart range, plus or minus half of the range. cs in metres."""
    _, low, high, g_low, g_high = groove_row(cs)
    return ((low + high) / 2, (high - low) / 2, (g_low + g_high) / 2, (g_high - g_low) / 2)


def worst_fill(cs):
    """Gland fill with the thickest ring, the shallowest and the narrowest groove."""
    ring, low, _, g_low, _ = groove_row(cs)
    return math.pi / 4 * (ring + CS_TOL[ring]) ** 2 / (low * g_low)


def squeeze_range(cs):
    """Smallest and largest squeeze that the tolerances allow."""
    ring, low, high, _, _ = groove_row(cs)
    return ((ring - CS_TOL[ring] - high) / (ring - CS_TOL[ring]),
            (ring + CS_TOL[ring] - low) / (ring + CS_TOL[ring]))


def squeeze_said(symbol, low, high):
    def said(u, met):
        return (f"{u[symbol].si * 100:.1f}% {'is inside' if met else 'is outside'} "
                f"{low} to {high}%")
    return said


def npt_row(size):
    for row in NPT:
        if abs(row[0] - size / IN) < 0.001:
            return row
    raise ValueError("Use an NPT size of 1/4, 3/8, 1/2, or 3/4 in.")


# ================================================================ O-ring pick


STRETCH = 0.05  # largest stretch of a ring, Parker section 3.5


@lru_cache(maxsize=None)
def seal(kind, low, high, cs, land):
    """Pick a standard O-ring and place its groove. Lengths in metres.

    kind "in":  the inner seal. Pressure is outside it, so the groove is
                sized by the ring inside diameter. high = plenum wall radius.
    kind "out": the outer seal. Pressure is inside it, so the groove is sized
                by the ring outside diameter. low = plenum wall radius.
    kind "mid": the seal on the rib. Fluid is on both sides. The IPA side has the
                higher pressure and pushes the ring inward, so the ring sits on
                the groove inner wall. The wall is one land from the N2O side, or
                at the ring inside diameter if that is larger. The ring may
                stretch by up to STRETCH. low and high are the edges of the rib.
    Gives (dash, ring ID, groove inner wall r, groove outer wall r, fits).
    """
    width = groove_row(cs)[4] * IN  # widest groove of the chart, for the fit test
    drawn = gland(cs)[2] * IN       # the drawing takes the middle of the width range
    found = []
    for dash, size, inside in ORINGS:
        if abs(size - cs / IN) > 0.0015:
            continue
        ring_id = inside * IN
        by_od = (ring_id + 2 * size * IN) / 2          # groove outer wall radius
        sizing = []
        if kind == "in":                               # sized by the ring inside diameter
            sizing.append((ring_id / 2, ring_id / 2 + width, False))
        if kind == "mid":                              # the same, with some stretch
            step = 0.005 * IN                          # a shop diameter, rounded up
            wall_d = max(ring_id, math.ceil(2 * (low + land) / step - 1e-6) * step)
            sizing.append((wall_d / 2, wall_d / 2 + width, False))
        if kind == "out":                              # sized by the ring outside diameter
            sizing.append((by_od - width, by_od, True))
        for inner, outer, by_outer in sizing:
            found.append((dash, ring_id, inner, outer, by_outer))
    if kind == "in":
        good = [r for r in found if r[3] <= high - land]
        pick = max(good, key=lambda r: r[3]) if good else min(found, key=lambda r: r[3])
    elif kind == "out":
        good = [r for r in found if r[2] >= low + land]
        pick = min(good, key=lambda r: r[2]) if good else max(found, key=lambda r: r[2])
    else:
        good = [r for r in found if r[2] >= low + land - 1e-9 and r[3] <= high - land
                and 2 * r[2] / r[1] - 1 <= STRETCH]
        pick = max(good or found, key=lambda r: r[1])  # the least stretch
    dash, ring_id, inner, outer, by_outer = pick
    if by_outer:
        inner = outer - drawn
    else:
        outer = inner + drawn
    return dash, ring_id, inner, outer, 1.0 if good else 0.0


def seal_rule(kind, field, low, high, unit, label, tag=None):
    """A Rule that gives one field of the seal pick."""
    names = [n for n in (low, high) if n] + [("cs_mid" if kind == "mid" else "cs_end"),
                                              "land"]

    def choose(**v):
        lo = v.get(low, 0.0) if low else 0.0
        hi = v.get(high, 0.0) if high else 0.0
        cs = v["cs_mid" if kind == "mid" else "cs_end"]
        got = seal(kind, round(lo, 9), round(hi, 9), round(cs, 9),
                   round(v["land"], 9))
        dash, ring_id, inner, outer, fits = got
        value = {"dash": dash, "id": ring_id * 1e3, "gi": inner * 2e3,
                 "go": outer * 2e3, "fits": fits}[field]
        return value

    return Rule(f"{field}_{kind}", names, choose, unit, label, AS568,
                assumes=["FKM rings, the team choice of 2026-12-18, low temperature grade from 2026-12-26",
                         "The IPA side of the middle seal has the higher pressure, so its "
                         "ring sits on the groove inner wall and may stretch by up to 5%",
                         "Standard sizes only, from the table",
                         "The drawn width is the middle of the Parker range, and the fit "
                         "test takes the widest",
                         "The groove sits one land away from the plenum wall"],
                tag=tag, table=ORING_TABLE if field == "dash" else None)


def dash_name(n):
    return f"AS568-{int(round(n)):03d}" if n else "none"


def ring_said(dash, plain):
    """Words for a rule about a standard O-ring: the ring number, not 1 or 0."""
    def said(u, met):
        ring = dash_name(u[dash].shown)
        if ring == "none":
            return f"no standard O-ring fits, {plain}"
        return f"{ring} {'fits' if met else 'does not fit'}, {plain}"
    return said


def room_said(u, met):
    room = u["entry_room"]
    return f"{room.plain} {'≥' if met else '<'} 0 {room.unit_text}"


def thread_said(u, met):
    floor, thread, land = together(u["t_floor"], u["thread_L"], u["land"])
    return f"{floor} {'≥' if met else '<'} {thread} + {land}"


def gap_said(u, met):
    cad, gap = together(u["w_cad"], u["w"])
    return f"{cad} {'=' if met else '≠'} {gap}"


# ================================================================ tolerances


@lru_cache(maxsize=16)
def lhs_stats(key):
    """Latin hypercube run. Gives the 5th and 95th percent of four numbers.

    The common size error of all holes, and the three diameter errors, are
    stratified. The error of each hole is a plain random draw.
    """
    (d_ox, d_f, count, m_ox, m_f, phi, w, d_mean, t, h, cell, press,
     b_lo, b_hi, spread, tol_b, tol_c, n, seed) = key
    count, n = int(round(count)), int(round(n))
    rng = random.Random(int(seed))

    def strata():
        u = [(i + rng.random()) / n for i in range(n)]
        rng.shuffle(u)
        return u

    u_b, u_o, u_c, u_t = strata(), strata(), strata(), strata()
    flow, mix, cells, pres = [], [], [], []
    for i in range(n):
        bias = b_lo + (b_hi - b_lo) * u_b[i]
        e_o, e_c, e_t = (tol_b * (2 * u_o[i] - 1), tol_c * (2 * u_c[i] - 1),
                         tol_c * (2 * u_t[i] - 1))
        s_ox = sum((d_ox + bias + spread * (2 * rng.random() - 1)) ** 2
                   for _ in range(count))
        s_f = sum((d_f + bias + spread * (2 * rng.random() - 1)) ** 2
                  for _ in range(count))
        r_ox, r_f = s_ox / (count * d_ox ** 2), s_f / (count * d_f ** 2)
        f = (m_ox * r_ox + m_f * r_f) / (m_ox + m_f)
        w2 = w + (e_o - e_c) / 2
        dm2 = d_mean + (e_o + e_c) / 2
        t2 = t + (e_o - e_t) / 2
        flow.append(f)
        mix.append(phi * r_f / r_ox)
        cells.append(h * f * w / w2 / cell)
        pres.append(press * f * (d_mean * t) / (dm2 * t2))

    def ends(values):
        values = sorted(values)
        return values[int(0.05 * (n - 1))], values[int(round(0.95 * (n - 1)))]

    return {"flow": ends(flow), "phi": ends(mix), "cells": ends(cells),
            "press": ends(pres)}


LHS_NEEDS = ("d_ox", "d_fuel", "N", "m_ox", "m_fuel", "phi", "w", "D_mean",
             "t_exit", "h_fill", "cell", "P_real", "bias_lo", "bias_hi",
             "s_hole", "tol_bore", "tol_cb", "n_lhs", "seed")


def lhs_rule(name, field, end, unit, label):
    def choose(**v):
        key = tuple(round(v[k], 12) for k in LHS_NEEDS)
        value = lhs_stats(key)[field][end]
        return value / 1e5 if unit == "bar" else value

    return Rule(name, LHS_NEEDS, choose, unit, label, TALK,
                assumes=["Hole area follows the square of the diameter",
                         "The same size error, in thou, moves both hole types",
                         "Nothing else changes, such as the mixture density"])


# ================================================================ equations

R_MID = Equation("r_mid = D_mean / 2", "Radius of the middle of the gap", TEAM)
X_OX_IN = Equation(
    "x_ox_in = -(w / 2 - wall)", "Inboard edge of the N2O hole", TEAM,
    assumes=["x is from the middle of the gap, and is positive outboard",
             "The N2O hole sits against the inboard wall, one wall from it"])
X_OX_OUT = Equation("x_ox_out = x_ox_in + d_ox", "Outboard edge of the N2O hole", TEAM)
A_IP = Equation(
    "a_ip = d_fuel / (2 * cos(theta_fuel))", "Half width of the IPA hole at the face",
    TEAM, assumes=["The tilt is in the radial plane, so the hole opens as an ellipse"])
X_IP_EX = Equation(
    "x_ip_ex = w / 2 - wall - a_ip", "Middle of the IPA hole at the face", TEAM,
    assumes=["The IPA hole sits against the outboard wall, one wall from it"])
X_IP_IN = Equation(
    "x_ip_in = x_ip_ex + t_web * sqrt(1 - cos(theta_fuel)**2) / cos(theta_fuel)",
    "Middle of the IPA hole at its entry", TEAM,
    assumes=["The hole tilts toward the N2O hole, so the entry is outboard"])
S_FACE = Equation(
    "s_face = (x_ip_ex - a_ip) - x_ox_out", "Wall between the two holes at the face",
    TEAM)
X_RIB_IN = Equation(
    "x_rib_in = x_ox_out + chamfer_ox + margin_ox", "Inboard edge of the rib", TEAM,
    assumes=["The N2O hole may sit right on the wall of its plenum, "
             "so the plenum reaches only past the hole and its chamfer"])
X_RIB_OUT = Equation(
    "x_rib_out = x_ip_in - a_ip - cone", "Outboard edge of the rib", TEAM,
    assumes=["The IPA hole may sit right on the wall of its plenum, "
             "so the landing is as wide as the input cone"])
RIB_AVAIL = Equation("rib_avail = x_rib_out - x_rib_in", "Width of the rib", TEAM)
RIB_NEED = Equation(
    "rib_need = G_g + 2 * land", "Rib width that a seal groove needs", TEAM,
    assumes=["A land of the same width on each side of the groove"])
RIB_SHORT = Equation("rib_short = rib_need - rib_avail", "Rib width that is missing",
                     TEAM)
DRILL_PATH = Equation("L_drill = t_web / cos(theta_fuel)", "Length of the IPA hole",
                      TEAM, assumes=["The hole goes straight through the web"])
DRILL_RATIO = Equation("AR = L_drill / d_fuel", "IPA hole length in diameters", TEAM)
X_PI = Equation("x_pi = x_rib_in - b_ox", "Inboard wall of the N2O plenum", TEAM)
X_PO = Equation("x_po = x_rib_out + b_ip", "Outboard wall of the IPA plenum", TEAM)
ENTRY_ROOM = Equation(
    "entry_room = (x_po - wall) - (x_ip_in + a_ip + cone)",
    "Room in the IPA plenum past the entry", TEAM)
R_PI = Equation("r_pi = r_mid + x_pi", "Radius of the N2O plenum inner wall", TEAM)
R_PO = Equation("r_po = r_mid + x_po", "Radius of the IPA plenum outer wall", TEAM)
R_RIB_IN = Equation("r_rib_in = r_mid + x_rib_in", "Radius of the rib inner edge", TEAM)
R_RIB_OUT = Equation("r_rib_out = r_mid + x_rib_out", "Radius of the rib outer edge",
                     TEAM)
SQUEEZE = Equation("sq = (cs_mid - L_g) / cs_mid", "Squeeze of the middle seal", PARKER)
SQUEEZE_END = Equation("sq_e = (cs_end - L_e) / cs_end",
                       "Squeeze of the inner and outer seals", PARKER)
T_OP = Equation("t_op = t_web + t_pilot", "Thickness of the hole plate", TEAM,
                assumes=["The pilot fits are cut into the chamber face, "
                         "and the web is what remains under the gap"])
T_MP = Equation("t_mp = depth_plen + t_floor", "Thickness of the manifold plate", TEAM)

W_CAD = Equation("w_cad = (D_o - D_i) / 2", "Gap from the two CAD diameters", TEAM,
                 assumes=["The tube and the center body share one axis"])
L_STACK = Equation(
    "L_stack = L_c + t_op + t_mp", "Length from the back of the manifold plate to the throat",
    TEAM, assumes=["The chamber starts at the chamber face of the hole plate",
                   "The two plates touch, with no spacer"])
P_PROOF = Equation("P_proof = k_proof * P_design", "Proof pressure of the plena", TEAM)
SIGMA_WEB = Equation(
    "sigma_web = P_proof * b_ox**2 / (2 * t_web**2) / (1 - d_ox / pitch)",
    "Peak stress in the web at proof pressure", BEAM,
    assumes=["The N2O plenum is the widest span",
             "Both edges of the web are fixed",
             "The hole row cuts the web, so the stress rises by 1 / (1 - d / pitch)"])
WEB_OK_LIMIT = Equation("sigma_max = S_y", "Stress limit of the web", TEAM)
F_SEP = Equation(
    "F_sep = P_proof * pi * (r_so**2 - r_si**2)", "Force that pushes the plates apart",
    TEAM, assumes=["Proof pressure acts on the whole area between the outer and "
                   "inner seal lines",
                   "The IPA plenum has the same pressure as the N2O plenum"])
A_S = Equation("A_s = pi / 4 * (d_bolt - 0.9743 * p_bolt)**2", "Stress area of a bolt",
               THREAD)
F_BOLT = Equation("F_bolt = k_bolt * S_bolt * A_s", "Load that one bolt may carry", TEAM,
                  assumes=["No credit for the preload of the O-rings, "
                           "and none for friction"])
R_BC = Equation(
    "r_bc = r_go_out + land + d_clear / 2", "Radius of the bolt circle", TEAM,
    assumes=["Each bolt hole is one land outside the outer groove"])
PITCH_BOLT = Equation("pitch_b = 2 * pi * r_bc / n_bolts", "Space between bolts", TEAM)
D_PLATE = Equation("D_plate = 2 * (r_bc + d_clear / 2 + edge)", "Plate outer diameter",
                   TEAM)
D_BC = Equation("D_bc = 2 * r_bc", "Bolt circle diameter", TEAM)
PITCH_MIN = Equation("pitch_min = d_head + 2 * wall", "Smallest space between bolts",
                     TEAM, assumes=["Heads of neighbors clear each other by two walls"])
V_JET = Equation("v_jet = sqrt(2 * dP / rho_ox)", "N2O jet speed in a hole", TEAM)
D_PASS_OX = Equation(
    "d_pass_ox = b_ox - 2 * wall", "Passage width, N2O", TEAM,
    assumes=["The passage is drilled down into the plenum, so it must fit across it",
             "A thread drill that is smaller than this sets the width instead"])
D_PASS_IP = Equation("d_pass_ip = b_ip - 2 * wall", "Passage width, IPA", TEAM)

# sensitivity
DPHI = Equation(
    "dphi = ((d_fuel + dd) / d_fuel)**2 / ((d_ox + dd) / d_ox)**2 - 1",
    "Change of phi when all holes grow by dd", TEAM,
    assumes=["Hole flow follows the square of the diameter"])
DFLOW = Equation(
    "dflow = (m_ox * ((d_ox + dd) / d_ox)**2 + m_fuel * ((d_fuel + dd) / d_fuel)**2) "
    "/ (m_ox + m_fuel) - 1", "Change of total flow when all holes grow by dd", TEAM)
SD_PAIR = Equation(
    "sd_pair = sqrt((2 * s_hole / sqrt(3) / d_ox)**2 + (2 * s_hole / sqrt(3) / d_fuel)**2)",
    "Spread of the O/F of one pair, one sigma", TEAM,
    assumes=["The error of each hole is even between plus and minus s_hole",
             "The holes are independent"])
D_GAP = Equation("d_gap = (tol_bore + tol_cb) / 2 / w", "Worst change of the gap", TEAM)
D_THROAT = Equation("d_throat = (tol_bore + tol_cb) / 2 / t_exit",
                    "Worst change of the throat gap", TEAM)
D_ECC = Equation("d_ecc = ecc / w", "Local gap change from an offset center body", TEAM)


def choose_ok(**v):
    a, b = v.values()
    return 1.0 if a >= b else 0.0


def choose_le(**v):
    a, b = v.values()
    return 1.0 if a <= b else 0.0


def choose_nonneg(**v):
    return 1.0 if next(iter(v.values())) >= 0 else 0.0


def choose_web_need(rib_short, theta_fuel, t_web):
    if rib_short <= 0:
        return t_web * 1e3
    return (t_web + rib_short * math.cos(theta_fuel) / math.sqrt(
        1 - math.cos(theta_fuel) ** 2)) * 1e3


def choose_nbolts(F_sep, F_bolt):
    n = math.ceil(F_sep / F_bolt)
    return n + n % 2  # an even number


def choose_tap(**v):
    return npt_row(next(iter(v.values())))[2] * IN * 1e3  # mm


def choose_g_hi(cs_mid):
    return groove_row(cs_mid)[4] * IN * 1e3  # mm


def choose_l_mid(cs_mid):
    row = groove_row(cs_mid)
    return (row[1] + row[2]) / 2 * IN * 1e3


def choose_g_end(cs_end):
    return groove_row(cs_end)[4] * IN * 1e3


def choose_dpass(**v):
    return min(v.values()) * 1e3  # mm


OK_RIB = Rule("ok_rib", ["fits_mid", "dash_mid"],
              lambda fits_mid, dash_mid: 1.0 if fits_mid >= 0.5 else 0.0,
              "-", "1 if a standard O-ring fits on the rib", AS568,
              said=ring_said("dash_mid", "middle seal"))
OK_IN = Rule("ok_in", ["fits_in", "dash_in"],
             lambda fits_in, dash_in: 1.0 if fits_in >= 0.5 else 0.0, "-",
             "1 if a standard O-ring fits for the inner seal", AS568,
             said=ring_said("dash_in", "inner seal"))
OK_OUT = Rule("ok_out", ["fits_out", "dash_out"],
              lambda fits_out, dash_out: 1.0 if fits_out >= 0.5 else 0.0,
              "-", "1 if a standard O-ring fits for the outer seal", AS568,
              said=ring_said("dash_out", "outer seal"))
OK_DRILL = Rule("ok_drill", ["AR", "AR_max"], choose_le, "-",
                "1 if the IPA hole is not longer than the EDM limit", TEAM)
OK_GAP = Rule("ok_gap", ["w_cad", "w"],
              lambda w_cad, w: 1.0 if abs(w_cad - w) < 2.54e-6 else 0.0, "-",
              "1 if the CAD diameters give the gap within 0.1 thou", TEAM,
              said=gap_said)
OK_FACE = Rule("ok_face", ["s_face", "wall"], choose_ok, "-",
               "1 if the wall between the two holes is at least the wall", TEAM)
OK_ENTRY = Rule("ok_entry", ["entry_room"], choose_nonneg, "-",
                "1 if the IPA entry fits inside the IPA plenum", TEAM,
                said=room_said)
OK_WEB = Rule("ok_web", ["sigma_web", "sigma_max"], choose_le, "-",
              "1 if the web stress is below the limit at proof pressure", BEAM)
OK_PITCH = Rule("ok_pitch", ["pitch_b", "pitch_min"], choose_ok, "-",
                "1 if the bolts clear each other", TEAM)
OK_THREAD = Rule("ok_thread", ["t_floor", "thread_L", "land"],
                 lambda t_floor, thread_L, land: 1.0 if t_floor >= thread_L + land else 0.0,
                 "-", "1 if the port thread fits in the plate behind the plena", TEAM,
                 said=thread_said)
OK_COLD = Rule("ok_cold", ["T_feed", "T_seal_min"], choose_ok, "-",
               "1 if the N2O is warmer than the low limit of the O-ring", PARKER)
OK_PORT_OX = Rule("ok_port_ox", ["v_port_ox", "v_jet"], choose_le, "-",
                  "1 if the N2O port speed is below the hole jet speed", TEAM)
OK_PORT_IP = Rule("ok_port_ip", ["v_port_ip", "v_fuel"], choose_le, "-",
                  "1 if the IPA port speed is below the hole jet speed", TEAM)
WEB_NEED = Rule("t_web_need", ["rib_short", "theta_fuel", "t_web"], choose_web_need,
                "mm", "Web thickness that gives the rib enough width", TEAM,
                assumes=["Only the web changes. The tilt and the holes stay"])
N_BOLTS = Rule("n_bolts", ["F_sep", "F_bolt"], choose_nbolts, "-",
               "Number of bolts, rounded up to an even number", TEAM)
TAP_OX = Rule("tap_ox", ["npt_ox"], choose_tap, "mm", "Thread drill of the N2O port",
              MISUMI)
TAP_IP = Rule("tap_ip", ["npt_ip"], choose_tap, "mm", "Thread drill of the IPA port",
              MISUMI)
G_HI_MID = Rule("G_hi", ["cs_mid"], choose_g_hi, "mm",
                "Widest groove width, middle seal", PARKER)
G_HI_END = Rule("G_end", ["cs_end"], choose_g_end, "mm",
                "Widest groove width, end seals", PARKER)
L_MID = Rule("L_g", ["cs_mid"], choose_l_mid, "mm",
             "Middle groove depth, middle seal", PARKER)
DPASS_OX = Rule("d_pass_ox2", ["tap_ox", "d_pass_ox"], choose_dpass, "mm",
                "N2O passage diameter", TEAM)
DPASS_IP = Rule("d_pass_ip2", ["tap_ip", "d_pass_ip"], choose_dpass, "mm",
                "IPA passage diameter", TEAM)

# ================================================================ inputs from other scripts

w = sheet.use("rde_sizing", "w", why="The annulus gap.")
D_i = sheet.use("rde_sizing", "D_i", why="The center body diameter.")
D_o = sheet.use("rde_sizing", "D_o", why="The bore of the outer tube.")
D_mean = sheet.use("rde_sizing", "D_mean", why="The circle of the holes.")
L_c = sheet.use("rde_sizing", "L_c", why="The chamber length.")
t_exit = sheet.use("rde_sizing", "t_exit", why="The throat gap.")
mdot_ox = sheet.use("rde_sizing", "mdot_ox", why="For the port speed.")
mdot_fuel = sheet.use("rde_sizing", "mdot_fuel", why="For the port speed.")

d_ox = sheet.use("rde_holes", "d_ox", why="The N2O drill.")
d_fuel = sheet.use("rde_holes", "d_fuel", why="The IPA drill.")
N = sheet.use("rde_holes", "N", why="The number of pairs.")
theta_fuel = sheet.use("rde_holes", "theta_fuel",
                       why="The IPA tilt. The holes script treats it as a tilt along "
                           "the circle, so its spacing rule is conservative for a "
                           "tilt in the radial plane.")
wall = sheet.use("rde_holes", "wall", why="The smallest wall.")
T_feed = sheet.use("rde_holes", "T_feed", why="The N2O temperature in the plenum.")
dP = sheet.use("rde_holes", "dP_inj", why="The pressure drop of the holes.")
rho_ox = sheet.use("rde_holes", "rho_ox", why="The N2O density before the holes.")
rho_fuel = sheet.use("rde_holes", "rho_fuel", why="The IPA density.")
m_ox = sheet.use("rde_holes", "m_ox", why="The flow of one N2O hole.")
m_fuel = sheet.use("rde_holes", "m_fuel", why="The flow of one IPA hole.")
phi = sheet.use("rde_holes", "phi", why="The equivalence ratio of the holes.")
h_fill = sheet.use("rde_holes", "h_fill", why="The fill height.")
cell = sheet.use("rde_holes", "cell_liq", why="The cell size.")
P_real = sheet.use("rde_holes", "P_real", why="The chamber pressure of the real flow.")

# ================================================================ new inputs

t_web = sheet.input(
    "t_web", 6.5, "mm", "Web under the holes",
    why="Our proposal of 2026-12-18, not yet confirmed. The team keeps the face seal "
        "on the rib and will EDM the IPA holes. The rib needs 4.7 mm, but standard "
        "O-ring sizes jump 3.2 mm in radius, so the smallest web that holds a "
        "standard ring is 6.5 mm (AS568-050 at that time). The tilted IPA hole gets longer with "
        "the web. The hole plate is a separate plate from the manifold plate.")
t_pilot = sheet.input(
    "t_pilot", 3.0, "mm", "Depth of the pilot fits",
    why="Our guess. The pilot fits for the tube and the center body are cut into the "
        "chamber face of the hole plate.", trivial=False)
margin_ox = sheet.input(
    "margin_ox", 0.0, "mm", "Gap between the N2O chamfer and the rib wall",
    why="Team decision 2026-12-18: a hole may sit right on the wall of its plenum, "
        "which gives the rib more room. The value is zero. Our concern: a drill "
        "that breaks out at the corner of a wall. Check it on a coupon.",
    trivial=False)
chamfer_ox = sheet.input(
    "chamfer_ox", 0.2, "mm", "Chamfer width at the N2O inlet",
    why="Our guess. A 90 degree spot drill gives a chamfer as wide as its depth. "
        "Set it from the real depth of the cut.", trivial=False)
cone = sheet.input(
    "cone", 10, "thou", "Landing past the IPA entry",
    why="Team decision 2026-12-23: 10 thou of clearance between the IPA hole and the "
        "wall of its plenum. It was zero, which put the hole edge on the wall.",
    trivial=False)
b_ox = sheet.input(
    "b_ox", 13, "mm", "Width of the N2O plenum",
    why="Team decision 2026-12-23: 13 mm, so two ports are enough. At 8 mm the port "
        "passage was 7.5 mm and four ports were needed.", trivial=False)
b_ip = sheet.input(
    "b_ip", 6, "mm", "Width of the IPA plenum",
    why="Our guess. It must hold the entry of the IPA holes.", trivial=False)
depth_plen = sheet.input(
    "depth_plen", 10, "mm", "Depth of the plena",
    why="Our guess. It sets the cross section of each plenum.", trivial=False)
t_floor = sheet.input(
    "t_floor", 16, "mm", "Plate thickness behind the plena",
    why="Our guess. The NPT threads of the ports are cut into this thickness, so "
        "it must hold the thread and one land.", trivial=False)

cs_mid = sheet.input(
    "cs_mid", 0.070, "inch", "O-ring cross section, middle seal",
    why="The smallest standard cross section, because the rib is narrow. "
        "Choose 0.070, 0.103, or 0.139 in.", trivial=False)
cs_end = sheet.input(
    "cs_end", 0.103, "inch", "O-ring cross section, inner and outer seals",
    why="No 0.070 in ring is large enough for the outer seal, because the AS568 "
        "0.070 in series ends at 5.239 in. Choose 0.103 or 0.139 in.", trivial=False)
land = sheet.input(
    "land", 1.0, "mm", "Land beside each groove",
    why="Our guess. The metal between a groove and a plenum, or between a groove "
        "and the rib edge. Check it with the shop.", trivial=False)

P_design = sheet.input(
    "P_design", 50, "bar", "Plenum design pressure",
    why="Team decision 2026-12-18: 50 bar is fine for the manifolds. The tanks are "
        "rated for 1000 psi (69 bar), so the manifold needs a regulator or a relief "
        "valve if the tank can feed it at full pressure.", trivial=False)
k_proof = sheet.input(
    "k_proof", 1.5, "-", "Proof factor",
    why="Our default. Proof pressure is this factor times the design pressure.",
    trivial=False)
S_y = sheet.input(
    "S_y", 205, "MPa", "Yield strength of the plate",
    why="A typical value for annealed 304 stainless. Check the "
        "certificate of the plate.", trivial=False, bounds=(170, 250))
d_bolt = sheet.input(
    "d_bolt", 6.35, "mm", "Bolt diameter", why="Team choice: quarter inch bolts.",
    trivial=True)
p_bolt = sheet.input(
    "p_bolt", 1.27, "mm", "Bolt thread pitch",
    why="1/4-20 UNC: 20 threads per inch.", trivial=True)
d_head = sheet.input(
    "d_head", 9.525, "mm", "Bolt head diameter",
    why="NEEDS REVIEW. A 1/4 in socket head cap screw has a 3/8 in head. "
        "Check your bolt.", trivial=False)
d_clear = sheet.input(
    "d_clear", 6.756, "mm", "Bolt clearance hole",
    why="NEEDS REVIEW. 0.266 in, the usual free fit for a 1/4 in bolt (a close fit is 0.257 in).", trivial=False)
S_bolt = sheet.input(
    "S_bolt", 1170, "MPa", "Tensile strength of the bolt",
    why="NEEDS REVIEW. Placeholder: 170 ksi, a typical alloy steel socket head "
        "screw. A stainless 18-8 screw is about 2.5 times weaker, so "
        "the bolt count would be about 2.5 times higher. The team will go through "
        "the bolt calculation and replace it with the value of the real bolt.",
    trivial=False, bounds=(450, 1200))
k_bolt = sheet.input(
    "k_bolt", 0.5, "-", "Load limit as a part of the tensile strength",
    why="NEEDS REVIEW. Our guess. Half of the tensile strength is a "
        "conservative limit. The team will go through the bolt calculation.",
    trivial=False, bounds=(0.3, 0.7))
edge = sheet.input(
    "edge", 6, "mm", "Plate edge past the bolt hole",
    why="Our guess.", trivial=False)

npt_ox = sheet.input(
    "npt_ox", 0.375, "inch", "NPT size of each N2O port",
    why="Team decision 2026-12-23: 3/8 NPT. The passage into the plenum is limited by "
        "the plenum width, and a 3/8 tap drill is already wider. Choose 1/4, 3/8, 1/2, "
        "or 3/4 in.", trivial=False)
n_ports_ox = sheet.input(
    "n_ports_ox", 2, "-", "Number of N2O ports",
    why="Team decision 2026-12-23: two ports, opposite each other, fed by one tee.",
    trivial=False)
npt_ip = sheet.input(
    "npt_ip", 0.25, "inch", "NPT size of each IPA port",
    why="Team decision 2026-12-23: 1/4 NPT, so less fuel stays in the pipes. Choose "
        "1/4, 3/8, 1/2, or 3/4 in.", trivial=False)
thread_L = sheet.input(
    "thread_L", 13.56, "mm", "Thread length of the NPT port",
    why="ASME B1.20.1 table: 0.534 in for 1/2 NPT. "
        "Check the standard, and change it if you change the size.",
    trivial=False, bounds=(10, 15))
T_seal_min = sheet.input(
    "T_seal_min", 226.9, "K", "Lowest temperature of the O-ring compound",
    why="Team decision 2026-12-26: a low temperature FKM compound. Parker, "
        "section 2.2.7: a static FKM seal is limited to about -26 C, and certain "
        "FKM compounds go to -46 C (226.9 K). Check the data sheet of the "
        "compound that you buy.", trivial=False, bounds=(226.9, 247.15))
n_ports_ip = sheet.input(
    "n_ports_ip", 1, "-", "Number of IPA ports", why="Our guess.", trivial=False)

bias_lo = sheet.input(
    "bias_lo", -1.0, "thou", "Smallest common size error of the holes",
    why="Team reading of a drill table: a drilled hole comes out about 1 thou small "
        "at the low end. The same error is applied to every hole. A flow test "
        "finds this error and the team folds it into the discharge coefficient.",
    source=TALK, trivial=False)
bias_hi = sheet.input(
    "bias_hi", 3.5, "thou", "Largest common size error of the holes",
    why="Team reading of a drill table: a drilled hole comes out 3 to 4 thou large "
        "at the high end. The same error is applied to every hole.",
    source=TALK, trivial=False)
s_hole = sheet.input(
    "s_hole", 0.5, "thou", "Size error that differs from hole to hole",
    why="The drill makers list a tolerance band of 0.5 thou. Each hole gets its own "
        "draw between plus and minus this value.", source=TALK, trivial=False)
tol_bore = sheet.input(
    "tol_bore", 1.0, "thou", "Tolerance of the tube bore",
    why="Our guess: a lathe can hold 1 thou on the bore.", trivial=False)
tol_cb = sheet.input(
    "tol_cb", 1.0, "thou", "Tolerance of the center body diameters",
    why="Our guess: the same for the outer diameter and the throat tip.",
    trivial=False)
ecc = sheet.input(
    "ecc", 4, "thou", "Offset of the center body",
    why="Our guess: 0.1 mm, set by the fit of the pilots.", trivial=False)
dd = sheet.input(
    "dd", 1, "thou", "Step for the hole sensitivity",
    why="One thou on every hole.", trivial=True)
n_lhs = sheet.input(
    "n_lhs", 400, "-", "Samples of the Latin hypercube run",
    why="A small run is enough to see the size of each effect.", trivial=True)
seed = sheet.input("seed", 1, "-", "Seed of the random numbers",
                   why="The same seed gives the same run.", trivial=True)
AR_max = sheet.input(
    "AR_max", 20, "-", "Longest IPA hole in hole diameters",
    why="Our guess. The team will use EDM for the IPA holes "
        "(2026-12-18). A drill is easy to about 5 diameters. Get the limit from the "
        "EDM shop quote. A tilted hole is longer than the web.",
    trivial=False)

# ================================================================ steps

sheet.section("Radial layout at the chamber face",
              "Where does each hole sit across the gap?")
r_mid = sheet.step(R_MID, "r_mid", "mm", "Radius of the gap middle",
                   why="The datum for every radius.", D_mean=D_mean)
x_ox_in = sheet.step(X_OX_IN, "x_ox_in", "mm", "N2O hole inboard edge",
                     why="x is zero at the middle of the gap.", w=w, wall=wall)
x_ox_out = sheet.step(X_OX_OUT, "x_ox_out", "mm", "N2O hole outboard edge",
                      why="The edge that faces the IPA hole.", x_ox_in=x_ox_in,
                      d_ox=d_ox)
a_ip = sheet.step(A_IP, "a_ip", "mm", "IPA hole half width at the face",
                  why="A tilted round hole opens as an ellipse.", d_fuel=d_fuel,
                  theta_fuel=theta_fuel)
x_ip_ex = sheet.step(X_IP_EX, "x_ip_ex", "mm", "IPA hole middle at the face",
                     why="It sits against the outboard wall.", w=w, wall=wall,
                     a_ip=a_ip)
s_face = sheet.step(S_FACE, "s_face", "mm", "Wall between the holes at the face",
                    why="It must not be below the wall.", key=True, x_ip_ex=x_ip_ex,
                    a_ip=a_ip, x_ox_out=x_ox_out)
ok_face = sheet.step(OK_FACE, "ok_face", "-", "Holes clear each other at the face",
                     why="A hard rule.", s_face=s_face, wall=wall)
sheet.check(ok_face, "Holes clear each other at the face", 1, within=0, unit="-",
            if_not="The N2O hole and the IPA hole are closer than the wall.")

sheet.section("Entry side and the rib",
              "How far outboard does the IPA entry go, and what rib is left?")
x_ip_in = sheet.step(X_IP_IN, "x_ip_in", "mm", "IPA hole middle at the entry",
                     why="The web and the tilt push the entry outboard.", key=True,
                     x_ip_ex=x_ip_ex, t_web=t_web, theta_fuel=theta_fuel)
x_rib_in = sheet.step(X_RIB_IN, "x_rib_in", "mm", "Rib inboard edge",
                      why="The N2O plenum ends here.", x_ox_out=x_ox_out,
                      chamfer_ox=chamfer_ox, margin_ox=margin_ox)
x_rib_out = sheet.step(X_RIB_OUT, "x_rib_out", "mm", "Rib outboard edge",
                       why="The IPA plenum starts here.", x_ip_in=x_ip_in, a_ip=a_ip,
                       cone=cone)
rib_avail = sheet.step(RIB_AVAIL, "rib_avail", "mm", "Rib width available",
                       why="The room for the middle seal.", key=True,
                       x_rib_out=x_rib_out, x_rib_in=x_rib_in)
G_g = sheet.step(G_HI_MID, "G_g", "mm", "Groove width of the middle seal",
                 why="From the Parker chart for liquids.", cs_mid=cs_mid)
rib_need = sheet.step(RIB_NEED, "rib_need", "mm", "Rib width needed",
                      why="A groove and a land on each side.", key=True, G_g=G_g,
                      land=land)
rib_short = sheet.step(RIB_SHORT, "rib_short", "mm", "Rib width missing",
                       why="Positive means that the rib is too narrow.",
                       rib_need=rib_need, rib_avail=rib_avail)
t_web_need = sheet.step(WEB_NEED, "t_web_need", "mm", "Web that gives the rib its width",
                        why="Only the web changes. A drill cannot make this hole, "
                            "but a hole EDM machine can.",
                        rib_short=rib_short, theta_fuel=theta_fuel, t_web=t_web)
L_drill = sheet.step(DRILL_PATH, "L_drill", "mm", "Length of the IPA hole",
                     why="The hole is longer than the web, because it is tilted.",
                     t_web=t_web, theta_fuel=theta_fuel)
AR = sheet.step(DRILL_RATIO, "AR", "-", "IPA hole length in diameters",
                why="A micro drill breaks more often as this rises.", key=True,
                L_drill=L_drill, d_fuel=d_fuel)
ok_drill = sheet.step(OK_DRILL, "ok_drill", "-", "EDM can make the IPA hole",
                      why="A hard rule from the EDM limit.", AR=AR, AR_max=AR_max)
sheet.check(ok_drill, "EDM can make the IPA hole", 1, within=0, unit="-",
            if_not="The tilted IPA hole is longer than the EDM limit. Make the web "
                   "thinner, or ask the shop for the real limit.")

w_cad = sheet.step(W_CAD, "w_cad", "mm", "Gap from the bore and the center body",
                   why="The two diameters in the CAD must give the gap.", D_o=D_o, D_i=D_i)
ok_gap = sheet.step(OK_GAP, "ok_gap", "-", "CAD diameters give the gap",
                    why="A hard rule.", w_cad=w_cad, w=w)
sheet.check(ok_gap, "CAD diameters give the gap", 1, within=0, unit="-",
            if_not="The bore and the center body do not give the annulus gap.")

sheet.section("Plena", "Where are the plenum walls?")
x_pi = sheet.step(X_PI, "x_pi", "mm", "N2O plenum inboard wall", why="Inboard of the rib.",
                  x_rib_in=x_rib_in, b_ox=b_ox)
x_po = sheet.step(X_PO, "x_po", "mm", "IPA plenum outboard wall", why="Outboard of the rib.",
                  x_rib_out=x_rib_out, b_ip=b_ip)
entry_room = sheet.step(ENTRY_ROOM, "entry_room", "mm", "Room past the IPA entry",
                        why="The entry must sit inside the IPA plenum.", x_po=x_po,
                        wall=wall, x_ip_in=x_ip_in, a_ip=a_ip, cone=cone)
ok_entry = sheet.step(OK_ENTRY, "ok_entry", "-", "IPA entry fits in the plenum",
                      why="A hard rule.", entry_room=entry_room)
sheet.check(ok_entry, "IPA entry fits in the plenum", 1, within=0, unit="-",
            if_not="Make the IPA plenum wider.")
r_pi = sheet.step(R_PI, "r_pi", "mm", "N2O plenum inner wall radius",
                  why="Measured from the plate axis.", r_mid=r_mid, x_pi=x_pi)
r_po = sheet.step(R_PO, "r_po", "mm", "IPA plenum outer wall radius",
                  why="Measured from the plate axis.", r_mid=r_mid, x_po=x_po)
r_rib_in = sheet.step(R_RIB_IN, "r_rib_in", "mm", "Rib inner radius",
                      why="Measured from the plate axis.", r_mid=r_mid,
                      x_rib_in=x_rib_in)
r_rib_out = sheet.step(R_RIB_OUT, "r_rib_out", "mm", "Rib outer radius",
                       why="Measured from the plate axis.", r_mid=r_mid,
                       x_rib_out=x_rib_out)
t_op = sheet.step(T_OP, "t_op", "mm", "Hole plate thickness", why="Web plus pilot depth.",
                  t_web=t_web, t_pilot=t_pilot)
t_mp = sheet.step(T_MP, "t_mp", "mm", "Manifold plate thickness",
                  why="Plenum depth plus the floor.", depth_plen=depth_plen,
                  t_floor=t_floor)

L_stack = sheet.step(L_STACK, "L_stack", "mm", "Stack length",
                     why="For the stock and the bolt length.", key=True, L_c=L_c,
                     t_op=t_op, t_mp=t_mp)

sheet.section("Baffle ring", "A drilled ring over the N2O ports spreads the port jet.")
ring_ledge = sheet.input("ring_ledge", 1.0, "mm", "Ledge that carries the baffle ring",
                         why="Each side of the plenum. The hole plate clamps the ring on it.",
                         trivial=False)
ring_t = sheet.input("ring_t", 1.5, "mm", "Baffle ring thickness", why="Our guess.", trivial=False)
ring_n = sheet.input("ring_n", 40, "-", "Holes in the baffle ring",
                     why="Our estimate: about 0.5 bar of drop, to spread the port jet. No "
                         "holes over the ports. Check with a water flow test.", trivial=False)
ring_d = sheet.input("ring_d", 3.0, "mm", "Baffle ring hole diameter", why="Our estimate.",
                     trivial=False)
r_ci = sheet.step(Equation("r_ci = r_pi - ring_ledge", "Ring seat, inner radius", TEAM), "r_ci", "mm",
                  "Baffle ring seat, inner radius", why="The seat is wider than the plenum.",
                  r_pi=r_pi, ring_ledge=ring_ledge)
r_co = sheet.step(Equation("r_co = r_rib_in + ring_ledge", "Ring seat, outer radius", TEAM), "r_co", "mm",
                  "Baffle ring seat, outer radius", why="It takes this much from the rib.",
                  r_rib_in=r_rib_in, ring_ledge=ring_ledge)

sheet.section("O-ring seals", "Which standard rings, and where do the grooves go?")
SEALS = {}
for kind, low, high, label in (("in", None, "r_ci", "inner seal"),
                               ("mid", "r_co", "r_rib_out", "middle seal"),
                               ("out", "r_po", None, "outer seal")):
    given = {"cs_mid" if kind == "mid" else "cs_end": cs_mid if kind == "mid" else cs_end,
             "land": land}
    if low:
        given[low] = {"r_co": r_co, "r_po": r_po}[low]
    if high:
        given[high] = {"r_ci": r_ci, "r_rib_out": r_rib_out}[high]
    SEALS[kind] = {}
    for field, unit, what in (("dash", "-", "O-ring"), ("id", "mm", "Ring inside diameter"),
                              ("gi", "mm", "Groove inner wall diameter"),
                              ("go", "mm", "Groove outer wall diameter"),
                              ("fits", "-", "Fit flag")):
        rule = seal_rule(kind, field, low, high, unit,
                         f"{what}, {label}", tag=dash_name if field == "dash" else None)
        symbol = f"{field}_{kind}"
        SEALS[kind][field] = sheet.step(rule, symbol, unit, f"{what}, {label}",
                                        why="Read from the AS568 table.",
                                        key=(field == "dash"), **given)

ok_in = sheet.step(OK_IN, "ok_in", "-", "A ring fits, inner seal",
                   why="A hard rule.", fits_in=SEALS["in"]["fits"],
                   dash_in=SEALS["in"]["dash"])
ok_rib = sheet.step(OK_RIB, "ok_rib", "-", "A ring fits on the rib",
                    why="A hard rule. The rib must hold a groove and a land on each "
                        "side.", fits_mid=SEALS["mid"]["fits"],
                    dash_mid=SEALS["mid"]["dash"])
ok_out = sheet.step(OK_OUT, "ok_out", "-", "A ring fits, outer seal",
                    why="A hard rule.", fits_out=SEALS["out"]["fits"],
                    dash_out=SEALS["out"]["dash"])
sheet.check(ok_in, "A standard O-ring fits, inner seal", 1, within=0, unit="-",
            if_not="No ring of this cross section fits inboard of the N2O plenum.")
sheet.check(ok_rib, "A standard O-ring fits on the rib", 1, within=0, unit="-",
            if_not="The rib is too narrow for a groove and its lands. Make the web "
                   "thicker, widen the gap, or use a smaller land.")
sheet.check(ok_out, "A standard O-ring fits, outer seal", 1, within=0, unit="-",
            if_not="No ring of this cross section fits outboard of the IPA plenum.")
L_g = sheet.step(L_MID, "L_g", "mm", "Groove depth, middle seal",
                 why="The middle of the Parker range.", cs_mid=cs_mid)
sq = sheet.step(SQUEEZE, "sq", "-", "Squeeze of the middle seal",
                why="Parker gives 19 to 32% for the smallest ring.",
                cs_mid=cs_mid, L_g=L_g)
L_e = sheet.step(Rule("L_e", ["cs_end"], lambda cs_end: choose_l_mid(cs_end), "mm",
                      "Groove depth, inner and outer seals", PARKER),
                 "L_e", "mm", "Groove depth, inner and outer seals",
                 why="The middle of the Parker range for the thicker ring.", key=True,
                 cs_end=cs_end)
sq_e = sheet.step(SQUEEZE_END, "sq_e", "-", "Squeeze of the inner and outer seals",
                  why="Parker gives 20 to 30% for this ring.", cs_end=cs_end, L_e=L_e)
fill_max = sheet.input("fill_max", 0.90, "-", "Largest gland fill",
                       why="Parker section 3.7: the gland needs at least a 10% void.",
                       source=PARKER, trivial=True)
for name, value, low, high, words in (
        ("sq", sq, 19, 32, "middle seal"),
        ("sq_e", sq_e, 20, 30, "inner, outer and tube seals")):
    ok = sheet.step(
        Rule(f"ok_{name}", [name],
             lambda low=low, high=high, **v: 1.0 if low <= next(iter(v.values())) * 100 <= high else 0.0,
             "-", f"1 if the squeeze is in the Parker range, {words}", PARKER,
             said=squeeze_said(name, low, high)),
        f"ok_{name}", "-", f"Squeeze is in range, {words}", why="A hard rule.",
        **{name: value})
    sheet.check(ok, f"Squeeze is in the Parker range, {words}", 1, within=0, unit="-",
                if_not="The groove depth does not suit the ring cross section.")
for name, ring, value, words in (
        ("fill_mid", "cs_mid", cs_mid, "middle seal"),
        ("fill_end", "cs_end", cs_end, "inner, outer and tube seals")):
    fill = sheet.step(
        Rule(name, [ring], lambda **v: worst_fill(next(iter(v.values()))), "-",
             f"Largest gland fill, {words}", PARKER),
        name, "-", f"Largest gland fill, {words}",
        why="The thickest ring in the smallest groove that the tolerances allow.",
        **{ring: value})
    ok = sheet.step(
        Rule(f"ok_{name}", [name, "fill_max"], choose_le, "-",
             f"1 if the gland keeps its void, {words}", PARKER),
        f"ok_{name}", "-", f"The gland keeps its void, {words}", why="A hard rule.",
        **{name: fill, "fill_max": fill_max})
    sheet.check(ok, f"The gland keeps a 10% void, {words}", 1, within=0, unit="-",
                if_not="The ring has too little room. The plates cannot close on it.")
tol_gd = sheet.input(
    "tol_gd", 5, "thou", "Tolerance of the groove diameter that sets the fit",
    why="Parker chart 4-3 allows 1% of the ring diameter, 32 thou on the smallest ring. "
        "We take 5 thou, so the lands keep their width.", source=PARKER, trivial=False)

sheet.section("Web and bolts", "Does the web hold, and how many bolts close the plates?")
P_proof = sheet.step(P_PROOF, "P_proof", "bar", "Proof pressure", why="The test pressure.",
                     k_proof=k_proof, P_design=P_design)
pitch = sheet.use("rde_holes", "pitch", why="The room of each pair on the circle.")
sigma_web = sheet.step(SIGMA_WEB, "sigma_web", "MPa", "Peak web stress at proof",
                       why="The widest plenum sets it.", key=True, P_proof=P_proof,
                       b_ox=b_ox, t_web=t_web, d_ox=d_ox, pitch=pitch)
sigma_max = sheet.step(WEB_OK_LIMIT, "sigma_max", "MPa", "Web stress limit",
                       why="The yield strength. The proof factor is the margin.", S_y=S_y)
ok_web = sheet.step(OK_WEB, "ok_web", "-", "Web holds at proof pressure",
                    why="A hard rule.", sigma_web=sigma_web, sigma_max=sigma_max)
sheet.check(ok_web, "Web holds at proof pressure", 1, within=0, unit="-",
            if_not="Make the web thicker or the N2O plenum narrower.")
r_si = sheet.step(
    Equation("r_si = (gi_in + go_in) / 4", "Radius of the inner seal line", TEAM,
             assumes=["The seal line is the middle of the groove"]),
    "r_si", "mm", "Radius of the inner seal line", why="The middle of the groove.",
    gi_in=SEALS["in"]["gi"], go_in=SEALS["in"]["go"])
r_so = sheet.step(
    Equation("r_so = (gi_out + go_out) / 4", "Radius of the outer seal line", TEAM,
             assumes=["The seal line is the middle of the groove"]),
    "r_so", "mm", "Radius of the outer seal line", why="The middle of the groove.",
    gi_out=SEALS["out"]["gi"], go_out=SEALS["out"]["go"])
F_sep = sheet.step(F_SEP, "F_sep", "kN", "Force that opens the joint",
                   why="The bolts must hold it.", key=True, P_proof=P_proof,
                   r_so=r_so, r_si=r_si)
A_s = sheet.step(A_S, "A_s", "mm^2", "Stress area of one bolt", why="From the thread.",
                 d_bolt=d_bolt, p_bolt=p_bolt)
F_bolt = sheet.step(F_BOLT, "F_bolt", "kN", "Load of one bolt", why="A conservative limit.",
                    k_bolt=k_bolt, S_bolt=S_bolt, A_s=A_s)
n_bolts = sheet.step(N_BOLTS, "n_bolts", "-", "Number of bolts",
                     why="Rounded up to an even number.", key=True, F_sep=F_sep,
                     F_bolt=F_bolt)
r_go_out = sheet.step(
    Equation("r_go_out = go_out / 2", "Outer wall radius of the outer groove", TEAM),
    "r_go_out", "mm", "Outer groove wall radius", why="The outer wall of the outer groove.",
    go_out=SEALS["out"]["go"])
r_bc = sheet.step(R_BC, "r_bc", "mm", "Bolt circle radius", why="Outside the outer groove.",
                  r_go_out=r_go_out, land=land, d_clear=d_clear)
D_bc = sheet.step(D_BC, "D_bc", "mm", "Bolt circle diameter", why="For the CAD.", key=True,
                  r_bc=r_bc)
pitch_b = sheet.step(PITCH_BOLT, "pitch_b", "mm", "Space between bolts",
                     why="Along the bolt circle.", r_bc=r_bc, n_bolts=n_bolts)
pitch_min = sheet.step(PITCH_MIN, "pitch_min", "mm", "Smallest space between bolts",
                       why="The heads must clear.", d_head=d_head, wall=wall)
ok_pitch = sheet.step(OK_PITCH, "ok_pitch", "-", "Bolts clear each other",
                      why="A hard rule.", pitch_b=pitch_b, pitch_min=pitch_min)
sheet.check(ok_pitch, "Bolts clear each other", 1, within=0, unit="-",
            if_not="Too many bolts for the bolt circle. Use a stronger bolt or a "
                   "larger circle.")
D_plate = sheet.step(D_PLATE, "D_plate", "mm", "Plate outer diameter",
                     why="Both plates. For the CAD.", key=True, r_bc=r_bc,
                     d_clear=d_clear, edge=edge)

sheet.section("Feed ports", "How fast does the flow go in each port?")
npt_tap_ox = sheet.step(TAP_OX, "tap_ox", "mm", "Thread drill, N2O port",
                        why="The thread drill of the NPT size.", npt_ox=npt_ox)
npt_tap_ip = sheet.step(TAP_IP, "tap_ip", "mm", "Thread drill, IPA port",
                        why="The thread drill of the NPT size.", npt_ip=npt_ip)
d_pass_ox0 = sheet.step(D_PASS_OX, "d_pass_ox", "mm", "Widest passage, N2O",
                        why="It must fit across the plenum.", b_ox=b_ox, wall=wall)
d_pass_ip0 = sheet.step(D_PASS_IP, "d_pass_ip", "mm", "Widest passage, IPA",
                        why="It must fit across the plenum.", b_ip=b_ip, wall=wall)
d_pass_ox2 = sheet.step(DPASS_OX, "d_pass_ox2", "mm", "Passage diameter, N2O",
                        why="The smaller of the thread drill and the widest passage.",
                        tap_ox=npt_tap_ox, d_pass_ox=d_pass_ox0)
d_pass_ip2 = sheet.step(DPASS_IP, "d_pass_ip2", "mm", "Passage diameter, IPA",
                        why="The smaller of the thread drill and the widest passage.",
                        tap_ip=npt_tap_ip, d_pass_ip=d_pass_ip0)
v_jet = sheet.step(V_JET, "v_jet", "m/s", "N2O jet speed in a hole",
                   why="The port flow should be slower.", dP=dP, rho_ox=rho_ox)
v_fuel = sheet.use("rde_holes", "v_fuel", why="The port flow should be slower. It uses the "
                                              "IPA pressure drop, not the N2O one.")
v_port_ox = sheet.step(
    Equation("v_port_ox = mdot_ox / (n_ports_ox * rho_ox * pi / 4 * d_pass_ox2**2)",
             "N2O speed in a port passage", TEAM,
             assumes=["The flow splits evenly between the ports"]),
    "v_port_ox", "m/s", "N2O speed in a port passage", why="Through the passage.",
    key=True, mdot_ox=mdot_ox, n_ports_ox=n_ports_ox, rho_ox=rho_ox, d_pass_ox2=d_pass_ox2)
v_port_ip = sheet.step(
    Equation("v_port_ip = mdot_fuel / (n_ports_ip * rho_fuel * pi / 4 * d_pass_ip2**2)",
             "IPA speed in a port passage", TEAM,
             assumes=["The flow splits evenly between the ports"]),
    "v_port_ip", "m/s", "IPA speed in a port passage", why="Through the passage.",
    mdot_fuel=mdot_fuel, n_ports_ip=n_ports_ip, rho_fuel=rho_fuel, d_pass_ip2=d_pass_ip2)
ok_port_ox = sheet.step(OK_PORT_OX, "ok_port_ox", "-", "N2O port slower than the jet",
                        why="A feed that is faster than the holes feeds them unevenly.",
                        v_port_ox=v_port_ox, v_jet=v_jet)
ok_port_ip = sheet.step(OK_PORT_IP, "ok_port_ip", "-", "IPA port slower than the jet",
                        why="A feed that is faster than the holes feeds them unevenly.",
                        v_port_ip=v_port_ip, v_fuel=v_fuel)
ok_thread = sheet.step(OK_THREAD, "ok_thread", "-", "Port thread fits in the plate",
                       why="The thread must not reach the plenum.", t_floor=t_floor,
                       thread_L=thread_L, land=land)
sheet.check(ok_thread, "Port thread fits in the plate", 1, within=0, unit="-",
            if_not="Make the plate behind the plena thicker, or use a smaller port.")
ok_cold = sheet.step(OK_COLD, "ok_cold", "-", "N2O warmer than the O-ring limit",
                     why="The N2O boils at the feed pressure, so the plenum is cold.",
                     T_feed=T_feed, T_seal_min=T_seal_min)
sheet.check(ok_cold, "N2O warmer than the O-ring low limit", 1, within=0, unit="-",
            level="warn",
            if_not="The compound is not cold enough. Use an FKM compound that is "
                   "rated for a lower temperature, or another material.")
sheet.check(ok_port_ox, "N2O port slower than the jet", 1, within=0, unit="-",
            if_not="Use more ports, a bigger thread, or a wider N2O plenum.")
sheet.check(ok_port_ip, "IPA port slower than the jet", 1, within=0, unit="-",
            if_not="Use more ports, a bigger thread, or a wider IPA plenum.")

sheet.section("Tolerances, one at a time",
              "What does each size error do? These numbers are for comparison.")
dphi = sheet.step(DPHI, "dphi", "-", "Change of phi from all holes 1 thou larger",
                  why="The IPA holes are smaller, so the same thou changes them more.",
                  key=True, d_fuel=d_fuel, dd=dd, d_ox=d_ox)
dflow = sheet.step(DFLOW, "dflow", "-", "Change of flow from all holes 1 thou larger",
                   why="A flow test folds this into the discharge coefficient.",
                   m_ox=m_ox, d_ox=d_ox, dd=dd, m_fuel=m_fuel, d_fuel=d_fuel)
sd_pair = sheet.step(SD_PAIR, "sd_pair", "-", "Spread of O/F between pairs",
                     why="A flow test cannot remove this spread.", key=True,
                     s_hole=s_hole, d_ox=d_ox, d_fuel=d_fuel)
d_gap = sheet.step(D_GAP, "d_gap", "-", "Worst change of the gap",
                   why="From the bore and the center body.", tol_bore=tol_bore,
                   tol_cb=tol_cb, w=w)
d_throat = sheet.step(D_THROAT, "d_throat", "-", "Worst change of the throat gap",
                      why="The throat is thinner than the gap.", tol_bore=tol_bore,
                      tol_cb=tol_cb, t_exit=t_exit)
d_ecc = sheet.step(D_ECC, "d_ecc", "-", "Local gap change from an offset",
                   why="One side of the ring gets more flow than the other.",
                   ecc=ecc, w=w)

sheet.section("Tolerances together", "What range of flow, mixture, and fill follows?")
SPREAD = [
    ("flow_lo", "flow", 0, "-", "Total flow, 5th percent"),
    ("flow_hi", "flow", 1, "-", "Total flow, 95th percent"),
    ("phi_lo", "phi", 0, "-", "Equivalence ratio, 5th percent"),
    ("phi_hi", "phi", 1, "-", "Equivalence ratio, 95th percent"),
    ("cells_lo", "cells", 0, "-", "Cells in the fill, 5th percent"),
    ("cells_hi", "cells", 1, "-", "Cells in the fill, 95th percent"),
    ("press_lo", "press", 0, "bar", "Chamber pressure, 5th percent"),
    ("press_hi", "press", 1, "bar", "Chamber pressure, 95th percent"),
]
for name, field, end, unit, label in SPREAD:
    rule = lhs_rule(name, field, end, unit, label)
    sheet.step(rule, name, unit, label, why="From the Latin hypercube run.",
               **{k: v for k, v in zip(LHS_NEEDS, [
                   d_ox, d_fuel, N, m_ox, m_fuel, phi, w, D_mean, t_exit, h_fill,
                   cell, P_real, bias_lo, bias_hi, s_hole, tol_bore, tol_cb, n_lhs,
                   seed])})

# ================================================================ tube joint

sheet.section("Tube to plate joint",
              "The tube sits on the face. A tongue on the tube drops into a groove in the "
              "plate, and a face O-ring sits outboard of it.")
t_tube = sheet.input("t_tube", 0.475, "inch", "Outer tube wall",
                     why="Team decision 2026-12-23: 6 in OD tube stock, left as bought, with "
                         "the bore opened to the engine bore.", trivial=False)
notch_w = sheet.input("notch_w", 1.3, "mm", "Tongue width on the tube",
                      why="Our guess.", trivial=False)
notch_h = sheet.input("notch_h", 1.0, "mm", "Tongue height on the tube",
                      why="Shorter than the groove, so the tube face seats and the O-ring "
                          "gets its full squeeze.", trivial=False)
notch_d = sheet.input("notch_d", 1.5, "mm", "Groove depth in the plate",
                      why="Deeper than the tongue. Shallow, so the IPA holes pass outboard "
                          "of nothing.", trivial=False)
notch_c = sheet.input("notch_c", 0.1, "mm", "Side clearance of the tongue",
                      why="Each side. The groove also centers the tube.", trivial=False)


def nrule(symbol, names, choose, label):
    return Rule(symbol, names, choose, "mm", label, TEAM)


r_fn1 = sheet.step(
    nrule("r_fn1", ["r_mid", "x_ip_ex", "a_ip", "notch_d", "theta_fuel", "wall"],
          lambda r_mid, x_ip_ex, a_ip, notch_d, theta_fuel, wall:
          (r_mid + x_ip_ex + a_ip + notch_d * math.tan(theta_fuel) + wall) * 1e3,
          "Tongue groove inner radius: clear of the IPA holes"),
    "r_fn1", "mm", "Tongue groove inner radius",
    why="The IPA holes run outward under the face. At the groove depth they end here, "
        "and one wall more.", r_mid=r_mid, x_ip_ex=x_ip_ex, a_ip=a_ip, notch_d=notch_d,
    theta_fuel=theta_fuel, wall=wall)
r_fn2 = sheet.step(Equation("r_fn2 = r_fn1 + notch_w + 2 * notch_c", "Tongue groove outer radius", TEAM),
                   "r_fn2", "mm", "Tongue groove outer radius", why="The tongue and its clearance.",
                   r_fn1=r_fn1, notch_w=notch_w, notch_c=notch_c)
T_SEAL = {}
for field, unit, what in (("dash", "-", "O-ring"), ("gi", "mm", "Groove inner wall diameter"),
                          ("go", "mm", "Groove outer wall diameter"), ("fits", "-", "Fit flag")):
    rule = seal_rule("out", field, "r_fn2", None, unit, f"{what}, tube seal",
                     tag=dash_name if field == "dash" else None)
    T_SEAL[field] = sheet.step(rule, f"{field}_tube", unit, f"{what}, tube seal",
                               why="The smallest ring whose groove clears the tongue groove.",
                               key=(field == "dash"), cs_end=cs_end, r_fn2=r_fn2, land=land)
L_t = sheet.step(Rule("L_t", ["cs_end"], lambda cs_end: choose_l_mid(cs_end), "mm",
                      "Groove depth, tube seal", PARKER),
                 "L_t", "mm", "Groove depth, tube seal", why="Parker chart.", cs_end=cs_end)
r_tube = sheet.step(Equation("r_tube = D_o / 2 + t_tube", "Tube outside radius", TEAM),
                    "r_tube", "mm", "Tube outside radius", why="The end face must cover the ring.",
                    D_o=D_o, t_tube=t_tube)
r_need = sheet.step(Equation("r_need = go_tube / 2 + land", "Radius the tube must reach", TEAM),
                    "r_need", "mm", "Radius the tube must reach", why="One land past the ring.",
                    go_tube=T_SEAL["go"], land=land)
ok_tube_face = sheet.step(
    Rule("ok_tube_face", ["r_tube", "r_need"], lambda r_tube, r_need: 1.0 if r_tube >= r_need else 0.0,
         "-", "The tube end covers the O-ring", TEAM),
    "ok_tube_face", "-", "The tube end covers the O-ring", why="A hard rule.",
    r_tube=r_tube, r_need=r_need)
sheet.check(ok_tube_face, "The tube end covers its O-ring", 1, within=0, unit="-",
            if_not="Make the tube wall thicker, or use a narrower ring.")
ok_tongue = sheet.step(
    Rule("ok_tongue", ["notch_h", "notch_d"], lambda notch_h, notch_d: 1.0 if notch_h < notch_d else 0.0,
         "-", "The tongue is shorter than the groove", TEAM),
    "ok_tongue", "-", "The tongue is shorter than the groove", why="So the faces meet.",
    notch_h=notch_h, notch_d=notch_d)
sheet.check(ok_tongue, "The tongue does not bottom out", 1, within=0, unit="-",
            if_not="Make the groove deeper than the tongue is high.")


def diam(symbol, label, radius):
    return sheet.step(Equation(f"{symbol} = 2 * r", label, TEAM), symbol, "mm", label,
                      why="As a diameter.", r=radius)


D_fn1 = diam("D_fn1", "Tongue groove inside diameter", r_fn1)
D_fn2 = diam("D_fn2", "Tongue groove outside diameter", r_fn2)
D_mn1 = sheet.step(Equation("D_mn1 = D_fn1 + 2 * notch_c", "Tongue inside diameter", TEAM),
                   "D_mn1", "mm", "Tongue inside diameter", why="On the tube.",
                   D_fn1=D_fn1, notch_c=notch_c)
D_mn2 = sheet.step(Equation("D_mn2 = D_fn2 - 2 * notch_c", "Tongue outside diameter", TEAM),
                   "D_mn2", "mm", "Tongue outside diameter", why="On the tube.",
                   D_fn2=D_fn2, notch_c=notch_c)

# ================================================================ hold-down

sheet.section("Tube hold-down: split collar",
              "Two half collars sit in a groove in the tube. A clamp ring caps them and "
              "the plate bolts, as threaded rod, pull it down. A nut on the face still "
              "clamps the two plates to each other.")


def hin(symbol, number, unit, label, why="Our estimate."):
    return sheet.input(symbol, number, unit, label, why=why, trivial=False)


col_g = hin("col_g", 1.6, "mm", "Collar groove depth in the tube")
col_h = hin("col_h", 6, "mm", "Collar and groove height")
col_z = hin("col_z", 7, "mm", "Height of the collar above the face", "The face nut passes under the ring.")
col_p = hin("col_p", 3, "mm", "Collar outside the tube")
cring_t = hin("cring_t", 0.5, "inch", "Clamp ring thickness", "Half inch plate.")
cring_c = hin("cring_c", 0.2, "mm", "Clamp ring clearance, each side")
nut_h = hin("nut_h", 5.6, "mm", "Nut height", "A 1/4-20 hex nut.")
nut_w = hin("nut_w", 12.83, "mm", "Nut width across corners", "A 1/4-20 hex nut.")


def hstep(symbol, expr, unit, label, **values):
    return sheet.step(Equation(f"{symbol} = {expr}", label, TEAM), symbol, unit, label,
                      why="From the parts above.", **values)


def hcheck(symbol, names, test, shown, label, if_not, **values):
    rule = Rule(symbol, names, lambda **v: 1.0 if test(v) else 0.0, "-", label, TEAM,
                said=lambda u, met: shown(u, "" if met else "NOT "))
    ok = sheet.step(rule, symbol, "-", label, why="A hard rule.", **values)
    sheet.check(ok, label, 1, within=0, unit="-", if_not=if_not)


D_tube2 = hstep("D_tube2", "D_o + 2 * t_tube", "mm", "Tube outside diameter", D_o=D_o, t_tube=t_tube)
D_grv = hstep("D_grv", "D_tube2 - 2 * col_g", "mm", "Collar groove diameter", D_tube2=D_tube2, col_g=col_g)
D_col = hstep("D_col", "D_tube2 + 2 * col_p", "mm", "Collar outside diameter", D_tube2=D_tube2, col_p=col_p)
D_cri = hstep("D_cri", "D_tube2 + 2 * cring_c", "mm", "Clamp ring inside diameter", D_tube2=D_tube2, cring_c=cring_c)
D_crc = hstep("D_crc", "D_col + 2 * cring_c", "mm", "Clamp ring counterbore diameter", D_col=D_col, cring_c=cring_c)
L_rod = hstep("L_rod", "t_mp + t_op + col_z + cring_t + 3 * nut_h", "mm", "Rod length, shortest",
              t_mp=t_mp, t_op=t_op, col_z=col_z, cring_t=cring_t, nut_h=nut_h)
F_lift = hstep("F_lift", "P_proof * pi * (((gi_t + go_t) / 4)**2 - (D_o / 2)**2)", "kN",
               "Force that lifts the tube, at proof pressure", P_proof=P_proof,
               gi_t=T_SEAL["gi"], go_t=T_SEAL["go"], D_o=D_o)
F_rods = hstep("F_rods", "n_bolts * F_bolt", "kN", "Load that all the rods may carry",
               n_bolts=n_bolts, F_bolt=F_bolt)
s_col = hstep("s_col", "F_lift / (pi / 4 * (D_tube2**2 - D_grv**2))", "MPa",
              "Bearing stress of the collar in its groove", F_lift=F_lift, D_tube2=D_tube2, D_grv=D_grv)
hcheck("ok_lift", ["F_lift", "F_rods"], lambda v: v["F_lift"] <= v["F_rods"],
       lambda u, no: f"{u['F_lift'].plain} {'>' if no else '≤'} {u['F_rods'].plain}",
       "The rods hold the tube", "Use more or larger rods.", F_lift=F_lift, F_rods=F_rods)
hcheck("ok_ringwall", ["r_bc", "d_clear", "D_crc", "land"],
       lambda v: v["r_bc"] - v["d_clear"] / 2 - v["D_crc"] / 2 >= v["land"],
       lambda u, no: (f"{u['r_bc'].plain} - {u['d_clear'].plain} / 2 - {u['D_crc'].plain} / 2 "
                      f"{'<' if no else '≥'} {u['land'].plain}"),
       "Metal between the counterbore and the rod holes", "Make the collar narrower.",
       r_bc=r_bc, d_clear=d_clear, D_crc=D_crc, land=land)
hcheck("ok_nut", ["r_bc", "nut_w", "D_tube2"], lambda v: v["r_bc"] - v["nut_w"] / 2 >= v["D_tube2"] / 2,
       lambda u, no: f"{u['r_bc'].plain} - {u['nut_w'].plain} / 2 {'<' if no else '≥'} {u['D_tube2'].plain} / 2",
       "The face nuts clear the tube", "Move the bolt circle out, or use a smaller tube.",
       r_bc=r_bc, nut_w=nut_w, D_tube2=D_tube2)
hcheck("ok_under", ["nut_h", "col_z"], lambda v: v["nut_h"] < v["col_z"],
       lambda u, no: f"{u['nut_h'].plain} {'≥' if no else '<'} {u['col_z'].plain}",
       "The face nut fits under the clamp ring", "Raise the collar.", nut_h=nut_h, col_z=col_z)

sheet.section("Center body from tube stock",
              "A small lip inside the bottom of the tube. A disc drops onto it, and four "
              "bolts from the back, inboard of the inner seal, pull the disc down.")
D_cbi = hin("D_cbi", 4.0, "inch", "Inside diameter of the center body stock", "5 in tube with 1/2 in wall.")
D_cbb = hin("D_cbb", 4.16, "inch", "Bore above the lip")
h_lip = hin("h_lip", 5, "mm", "Height of the lip")
disc_t = hin("disc_t", 0.5, "inch", "Disc thickness", "Half inch plate.")
D_cbc = hin("D_cbc", 2.5, "inch", "Center bolt circle")
n_cb = hin("n_cb", 4, "-", "Center bolts")
d_vent = hin("d_vent", 8, "mm", "Vent hole in the disc", "So no pressure builds under the disc.")
d_cb = hin("d_cb", 11.2, "mm", "Center bolt counterbore", "For a 1/4 in socket head.")
h_cb = hin("h_cb", 6.5, "mm", "Center bolt counterbore depth", "For a 1/4 in socket head.")
L_cbolt = hin("L_cbolt", 1.75, "inch", "Center bolt length")
d_tap = hin("d_tap", 0.201, "inch", "Tap drill in the disc", "1/4-20.")
D_disc = hstep("D_disc", "D_cbb - 2 * cring_c", "mm", "Disc diameter", D_cbb=D_cbb, cring_c=cring_c)
w_cb = hstep("w_cb", "(D_i - D_cbb) / 2", "mm", "Center body wall above the lip", D_i=D_i, D_cbb=D_cbb)
z_disc = hstep("z_disc", "h_lip - t_pilot", "mm", "Disc underside, above the face", h_lip=h_lip, t_pilot=t_pilot)
l_eng = hstep("l_eng", "L_cbolt - (t_mp + t_op - h_cb + z_disc)", "mm", "Center bolt thread in the disc",
              L_cbolt=L_cbolt, t_mp=t_mp, t_op=t_op, h_cb=h_cb, z_disc=z_disc)
F_cb = hstep("F_cb", "P_proof * pi / 4 * (D_i**2 - D_cbi**2)", "kN",
             "Force under the center body wall, at proof pressure", P_proof=P_proof, D_i=D_i, D_cbi=D_cbi)
F_cbs = hstep("F_cbs", "n_cb * F_bolt", "kN", "Load that the center bolts may carry", n_cb=n_cb, F_bolt=F_bolt)
hcheck("ok_cbload", ["F_cb", "F_cbs"], lambda v: v["F_cb"] <= v["F_cbs"],
       lambda u, no: f"{u['F_cb'].plain} {'>' if no else '≤'} {u['F_cbs'].plain}",
       "The center bolts hold the center body", "Use more or larger bolts.", F_cb=F_cb, F_cbs=F_cbs)
hcheck("ok_eng", ["l_eng", "d_bolt"], lambda v: v["l_eng"] >= 1.5 * v["d_bolt"],
       lambda u, no: f"{u['l_eng'].plain} {'<' if no else '≥'} 1.5 × {u['d_bolt'].plain}",
       "Enough thread in the disc", "Use a longer bolt.", l_eng=l_eng, d_bolt=d_bolt)
hcheck("ok_inboard", ["D_cbc", "d_cb", "land", "gi_in"],
       lambda v: (v["D_cbc"] + v["d_cb"]) / 2 + v["land"] <= v["gi_in"] / 2,
       lambda u, no: (f"({u['D_cbc'].plain} + {u['d_cb'].plain}) / 2 + {u['land'].plain} "
                      f"{'>' if no else '≤'} {u['gi_in'].plain} / 2"),
       "The center bolts are inboard of the inner seal", "Use a smaller bolt circle.",
       D_cbc=D_cbc, d_cb=d_cb, land=land, gi_in=SEALS["in"]["gi"])

# ================================================================ CAD list

taper = sheet.input("taper", 20, "deg", "Center body taper to the throat",
                    why="Team preliminary choice of 22 Dec 2026: easy to make and shallow.",
                    trivial=False)
A_t = sheet.use("rde_sizing", "A_t", why="Throat area.")

sheet.section("Diameters for CAD", "The numbers to type into Fusion, as diameters.")
D_tube = sheet.step(Equation("D_tube = D_o + 2 * t_tube", "Outer tube outside diameter", TEAM),
                    "D_tube", "mm", "Tube outside diameter", why="For the stock.",
                    D_o=D_o, t_tube=t_tube)
D_t = sheet.step(Equation("D_t = sqrt(D_o**2 - 4 * A_t / pi)", "Center body at the throat", TEAM),
                 "D_t", "mm", "Center body diameter at the throat",
                 why="The bore stays straight and the center body tapers out.", D_o=D_o, A_t=A_t)
D_oxc = sheet.step(Equation("D_oxc = 2 * r_mid + x_ox_in + x_ox_out", "N2O hole circle", TEAM),
                   "D_oxc", "mm", "N2O hole circle diameter", why="Centers of the N2O holes.",
                   r_mid=r_mid, x_ox_in=x_ox_in, x_ox_out=x_ox_out)
D_ipc = sheet.step(Equation("D_ipc = 2 * r_mid + 2 * x_ip_ex", "IPA hole circle", TEAM),
                   "D_ipc", "mm", "IPA hole circle diameter at the face",
                   why="Centers of the IPA holes where they leave the face.", r_mid=r_mid,
                   x_ip_ex=x_ip_ex)


def diameter(symbol, radius, label):
    return sheet.step(Equation(f"{symbol} = 2 * r", label, TEAM), symbol, "mm", label,
                      why="As a diameter.", r=radius)


D_pa = diameter("D_pa", r_pi, "N2O plenum inside diameter")
D_ci = diameter("D_ci", r_ci, "Baffle ring seat inside diameter")
D_co = diameter("D_co", r_co, "Baffle ring seat outside diameter")
D_pb = diameter("D_pb", r_rib_in, "N2O plenum outside diameter")
D_pc = diameter("D_pc", r_rib_out, "IPA plenum inside diameter")
D_pd = diameter("D_pd", r_po, "IPA plenum outside diameter")

t_pocket = sheet.step(Equation("t_pocket = t_op - t_web", "Pocket under the holes", TEAM),
                      "t_pocket", "mm", "Plenum pocket in the hole plate",
                      why="The hole plate is thicker than the web, so the back is relieved "
                          "over each plenum.", t_op=t_op, t_web=t_web)

port_ox_clock = sheet.input("port_ox_clock", 0, "deg", "Angle of the first N2O port",
                            why="Our pick. The second port is opposite. It sets the zero of "
                                "all angles.", trivial=False)
port_ip_clock = sheet.input("port_ip_clock", 45, "deg", "Angle of the IPA port",
                            why="Our pick: between two bolts.", trivial=False)
bolt_clock = sheet.input("bolt_clock", 22.5, "deg", "Angle of the first bolt",
                         why="Our pick: no bolt on a port.", trivial=False)
D_port_ox = sheet.step(Equation("D_port_ox = (D_pa + D_pb) / 2", "N2O port circle", TEAM),
                       "D_port_ox", "mm", "N2O port circle diameter",
                       why="The middle of the N2O plenum.", D_pa=D_pa, D_pb=D_pb)
D_port_ip = sheet.step(Equation("D_port_ip = (D_pc + D_pd) / 2", "IPA port circle", TEAM),
                       "D_port_ip", "mm", "IPA port circle diameter",
                       why="The middle of the IPA plenum.", D_pc=D_pc, D_pd=D_pd)

depth_ip = sheet.input("depth_ip", 0, "mm", "Depth of the IPA groove in the manifold plate",
                       why="Team decision 2026-12-23: none. The IPA plenum is only the pocket "
                           "in the hole plate, so less fuel stays in it.", trivial=False)
V_ip = sheet.step(Equation("V_ip = pi / 4 * (D_pd**2 - D_pc**2) * (t_pocket + depth_ip)",
                           "IPA held in the plenum", TEAM),
                  "V_ip", "cm^3", "Volume of the IPA plenum", why="Fuel that is left after a firing.",
                  key=True, D_pd=D_pd, D_pc=D_pc, t_pocket=t_pocket, depth_ip=depth_ip)

w_taper = sheet.step(Equation("w_taper = (D_t - D_i) / 2", "Radial width of the taper", TEAM),
                     "w_taper", "mm", "Radial width of the center body taper",
                     why="How far the taper stands out from the center body.", D_t=D_t, D_i=D_i)

# The grooves, with their tolerances, as a drawing needs them.


def by_outer(gi, go, cs):
    """True if the groove is sized by the ring outside diameter (pressure from inside)."""
    ring_id = [r[2] for r in ORINGS if abs(r[1] - cs.si / IN) < 0.0015]
    return min(abs(go.si / IN - (i + 2 * cs.si / IN)) for i in ring_id) < 1e-4


GROOVE_LIST = (
    # seal, dash, groove inside, groove outside, depth, ring cross section
    ("Inner", SEALS["in"]["dash"], SEALS["in"]["gi"], SEALS["in"]["go"], L_e, cs_end),
    ("Middle", SEALS["mid"]["dash"], SEALS["mid"]["gi"], SEALS["mid"]["go"], L_g, cs_mid),
    ("Outer", SEALS["out"]["dash"], SEALS["out"]["gi"], SEALS["out"]["go"], L_e, cs_end),
    ("Tube", T_SEAL["dash"], T_SEAL["gi"], T_SEAL["go"], L_t, cs_end),
)
cells = {name: [] for name in (
    "Seal", "Ring", "Set the fit by", "Width", "Depth", "Squeeze / fill")}
for seal_name, dash, gi, go, depth, cs in GROOVE_LIST:
    ring = groove_row(cs.si)[0]
    _, depth_tol, _, width_tol = gland(cs.si)
    fit = tol_gd.si / IN
    low, high = squeeze_range(cs.si)
    fill = math.pi / 4 * ring ** 2 / (depth.si / IN * (go.si - gi.si) / 2 / IN)
    for name, cell in (
            ("Seal", seal_name),
            ("Ring", f"-{int(round(dash.shown)):03d}, {ring:.3f}"),
            ("Set the fit by",
             f"OD {go.si / IN:.3f} +0 -{fit:.3f}" if by_outer(gi, go, cs)
             else f"ID {gi.si / IN:.3f} +{fit:.3f} -0"),
            ("Width", f"{(go.si - gi.si) / 2 / IN:.3f} ±{width_tol:.3f}"),
            ("Depth", f"{depth.si / IN:.3f} ±{depth_tol:.3f}"),
            ("Squeeze / fill", f"{low * 100:.0f}-{high * 100:.0f}% / "
                               f"{fill * 100:.0f}-{worst_fill(cs.si) * 100:.0f}%")):
        cells[name].append(cell)
sheet.table(
    "O-ring grooves for the drawing", cells,
    note="All sizes are in inches, as in the Parker chart. Ring: AS568 dash number and "
         "cross section. Dimension each groove by the diameter here and by the width. The "
         "other diameter follows. An OD sets a seal with pressure from inside, and an ID "
         "sets a seal with pressure from outside. The middle groove assumes that the IPA "
         "side has the higher pressure, as it has since 2026-12-28. Corner radius at the groove floor 0.005 to 0.015. "
         "Side walls 0 to 5 degrees. Break the top corners with about 0.005 radius. Finish "
         "16 RMS on the groove floor and the mating face, and 63 RMS on the side walls. "
         "The chart allows 32 RMS for a liquid, so the IPA seal can take 32. The widths "
         "are the chart column for liquids. The gas column is narrower and leaves less "
         "room for the ring to swell. Fill runs from the drawn groove to the worst case.")


def cad_tol(name, gi, go, cs):
    """The words for the tolerance of one groove diameter in the CAD list."""
    _, _, width, width_tol = gland(cs.si)
    fit = tol_gd.si * 1e3
    if by_outer(gi, go, cs):
        sets, text = "OD", f"Tolerance +0 / -{fit:.2f} mm (-{fit / 25.4:.3f} in)"
    else:
        sets, text = "ID", f"Tolerance +{fit:.2f} / -0 mm (+{fit / 25.4:.3f} in)"
    if name != sets:
        text = (f"Reference: width {width * 25.4:.2f} ±{width_tol * 25.4:.2f} mm "
                f"({width:.3f} ±{width_tol:.3f} in)")
    return text


def depth_tol(cs):
    tol = gland(cs.si)[1]
    return f"Tolerance ±{tol * 25.4:.2f} mm (±{tol:.3f} in)"


SEAL_CAD = {
    key: (f"{words}, inside. {cad_tol('ID', s['gi'], s['go'], cs)}",
          f"{words}, outside. {cad_tol('OD', s['gi'], s['go'], cs)}")
    for key, words, s, cs in (
        ("in", "Inner O-ring groove", SEALS["in"], cs_end),
        ("mid", "Middle O-ring groove", SEALS["mid"], cs_mid),
        ("out", "Outer O-ring groove", SEALS["out"], cs_end),
        ("tube", "Tube O-ring groove", T_SEAL, cs_end))}

# Final dimensions only: what gets typed into CAD. Nothing derived from them.
FUSION = [
    ("bore_D", D_o, "mm", "Tube bore"),
    ("tube_OD", D_tube, "mm", "Tube outside diameter"),
    ("chamber_L", L_c, "mm", "Chamber length"),
    ("cb_D", D_i, "mm", "Center body diameter"),
    ("taper_w", w_taper, "mm", "Radial width of the center body taper"),
    ("taper_deg", taper, "deg", "Center body taper angle"),
    ("hole_count", N, "", "Pairs of holes"),
    ("hole_ox_d", d_ox, "mm", "N2O hole diameter"),
    ("ox_circle_D", D_oxc, "mm", "N2O hole circle"),
    ("hole_ip_d", d_fuel, "mm", "IPA hole diameter"),
    ("ip_circle_D", D_ipc, "mm", "IPA hole circle at the face"),
    ("ip_tilt", theta_fuel, "deg", "IPA tilt toward the N2O"),
    ("web_t", t_web, "mm", "Metal under the holes"),
    ("holeplate_t", t_op, "mm", "Hole plate thickness"),
    ("pilot_t", t_pilot, "mm", "Depth of the center body seat"),
    ("tongue_groove_ID", D_fn1, "mm", "Tongue groove in the plate, inside"),
    ("tongue_groove_OD", D_fn2, "mm", "Tongue groove in the plate, outside"),
    ("tongue_groove_depth", notch_d, "mm", "Tongue groove depth"),
    ("tongue_ID", D_mn1, "mm", "Tongue on the tube end, inside"),
    ("tongue_OD", D_mn2, "mm", "Tongue on the tube end, outside"),
    ("tongue_h", notch_h, "mm", "Tongue height"),
    ("seal_tube_ID", T_SEAL["gi"], "mm", SEAL_CAD["tube"][0]),
    ("seal_tube_OD", T_SEAL["go"], "mm", SEAL_CAD["tube"][1]),
    ("seal_tube_depth", L_t, "mm", f"Tube O-ring groove depth. {depth_tol(cs_end)}"),
    ("manifold_t", t_mp, "mm", "Manifold plate thickness"),
    ("plate_OD", D_plate, "mm", "Plate outside diameter"),
    ("plen_ox_ID", D_pa, "mm", "N2O plenum inside diameter"),
    ("plen_ox_OD", D_pb, "mm", "N2O plenum outside diameter"),
    ("plen_ip_ID", D_pc, "mm", "IPA plenum inside diameter"),
    ("plen_ip_OD", D_pd, "mm", "IPA plenum outside diameter"),
    ("ring_seat_ID", D_ci, "mm", "Baffle ring seat in the manifold plate, inside"),
    ("ring_seat_OD", D_co, "mm", "Baffle ring seat in the manifold plate, outside"),
    ("ring_t", ring_t, "mm", "Baffle ring thickness and seat depth"),
    ("ring_hole_n", ring_n, "", "Holes in the baffle ring"),
    ("ring_hole_d", ring_d, "mm", "Baffle ring hole diameter"),
    ("collar_groove_D", D_grv, "mm", "Collar groove diameter in the tube"),
    ("collar_OD", D_col, "mm", "Split collar outside diameter"),
    ("collar_h", col_h, "mm", "Collar and groove height"),
    ("collar_z", col_z, "mm", "Collar underside above the face"),
    ("clamp_ring_ID", D_cri, "mm", "Clamp ring inside diameter"),
    ("clamp_ring_t", cring_t, "mm", "Clamp ring thickness"),
    ("clamp_cbore_D", D_crc, "mm", "Counterbore under the clamp ring, depth is collar_h"),
    ("rod_L", L_rod, "mm", "Threaded rod length, shortest"),
    ("cb_stock_ID", D_cbi, "mm", "Center body stock inside diameter, the lip"),
    ("cb_bore_D", D_cbb, "mm", "Center body bore above the lip"),
    ("cb_lip_h", h_lip, "mm", "Lip height from the bottom end"),
    ("disc_D", D_disc, "mm", "Center body disc diameter"),
    ("disc_t", disc_t, "mm", "Center body disc thickness"),
    ("disc_vent_D", d_vent, "mm", "Vent hole in the disc"),
    ("disc_tap_D", d_tap, "mm", "1/4-20 tap drill in the disc"),
    ("center_bolt_circle_D", D_cbc, "mm", "Center bolt circle"),
    ("center_bolt_n", n_cb, "", "Center bolts"),
    ("center_cbore_D", d_cb, "mm", "Center bolt counterbore in the manifold back"),
    ("center_cbore_depth", h_cb, "mm", "Center bolt counterbore depth"),
    ("center_bolt_L", L_cbolt, "mm", "Center bolt length"),
    ("nut_h", nut_h, "mm", "Nut height"),
    ("nut_w", nut_w, "mm", "Nut width across corners"),
    ("plen_depth", depth_plen, "mm", "N2O plenum depth in the MANIFOLD plate"),
    ("plen_ip_depth", depth_ip, "mm", "IPA groove depth in the MANIFOLD plate, 0 is none"),
    ("holeplate_pocket", t_pocket, "mm", "Plenum pocket in the back of the HOLE plate"),
    ("seal_in_ID", SEALS["in"]["gi"], "mm", SEAL_CAD["in"][0]),
    ("seal_in_OD", SEALS["in"]["go"], "mm", SEAL_CAD["in"][1]),
    ("seal_mid_ID", SEALS["mid"]["gi"], "mm", SEAL_CAD["mid"][0]),
    ("seal_mid_OD", SEALS["mid"]["go"], "mm", SEAL_CAD["mid"][1]),
    ("seal_out_ID", SEALS["out"]["gi"], "mm", SEAL_CAD["out"][0]),
    ("seal_out_OD", SEALS["out"]["go"], "mm", SEAL_CAD["out"][1]),
    ("groove_depth", L_g, "mm",
     f"O-ring groove depth, MIDDLE seal only. {depth_tol(cs_mid)}"),
    ("groove_depth_end", L_e, "mm",
     f"O-ring groove depth, inner and outer seals. {depth_tol(cs_end)}"),
    ("bolt_n", n_bolts, "", "Number of bolts"),
    ("bolt_clear_d", d_clear, "mm", "Bolt clearance hole. Also for the center bolts, through both plates"),
    ("bolt_circle_D", D_bc, "mm", "Bolt circle"),
    ("port_ox_tap_d", npt_tap_ox, "mm", "N2O port thread drill"),
    ("port_ip_tap_d", npt_tap_ip, "mm", "IPA port thread drill"),
    ("port_thread_depth", thread_L, "mm", "Tap drill and thread depth from the back"),
    ("port_ox_pass_d", d_pass_ox2, "mm", "N2O passage from the thread into the plenum"),
    ("port_ip_pass_d", d_pass_ip2, "mm", "IPA passage from the thread into the plenum"),
    ("port_ox_n", n_ports_ox, "", "N2O ports"),
    ("port_ox_circle_D", D_port_ox, "mm", "N2O port circle, from the engine axis"),
    ("port_ox_angle", port_ox_clock, "deg", "Angle of the first N2O port"),
    ("port_ip_circle_D", D_port_ip, "mm", "IPA port circle, from the engine axis"),
    ("port_ip_angle", port_ip_clock, "deg", "Angle of the IPA port"),
    ("bolt_angle", bolt_clock, "deg", "Angle of the first bolt"),
    ("port_ip_n", n_ports_ip, "", "IPA ports"),
]
sheet.fusion = FUSION  # the export script reads this list

SCALE = {"mm": 1e3, "thou": 1 / 25.4e-6, "deg": 180 / math.pi, "": 1.0}
sheet.table(
    "Fusion user parameters",
    {"Name": [f[0] for f in FUSION],
     "Value": [round(f[1].si * SCALE[f[2]], 4) for f in FUSION],
     "Unit": [f[2] or "-" for f in FUSION],
     "Meaning": [f[3] for f in FUSION]},
    note="Run scripts/rde/_fusion_export.py to write these as a CSV file for "
         "Fusion. Fusion does not replace existing parameters when it imports a "
         "CSV file, so use the Fusion script that the export writes.")

sheet.table(
    "AS568 sizes near this engine",
    {"Dash number": [r[0] for r in ORINGS], "Cross section (in)": [r[1] for r in ORINGS],
     "Inside diameter (in)": [r[2] for r in ORINGS]},
    note="From the AS568 size table. Only the sizes that can fit this engine.")
sheet.table(
    "Parker face seal groove, liquids",
    {"Cross section (in)": [r[0] for r in GROOVES], "Depth low (in)": [r[1] for r in GROOVES],
     "Depth high (in)": [r[2] for r in GROOVES], "Width low (in)": [r[3] for r in GROOVES],
     "Width high (in)": [r[4] for r in GROOVES]},
    note="Parker O-Ring Handbook, Design Chart 4-3, page 4-18.")
sheet.table(
    "NPT thread drills",
    {"Nominal size (in)": [r[0] for r in NPT], "Threads per inch": [r[1] for r in NPT],
     "Tap drill (in)": [r[2] for r in NPT]},
    note="Misumi NPT drill and tap chart. Other charts differ by one drill size.")


# ================================================================ not verified

# Guesses and unread sources. Delete a line when the value is measured or sourced.
NOT_VERIFIED = {
    't_web': 'Proposal, not confirmed by the team.',
    't_pilot': 'Guess. Size it with the radial tube bolts.',
    'chamfer_ox': 'Guess. Set it from the real cut.',
    'b_ox': 'Guess. Check the plenum flow and the web stress.',
    'b_ip': 'Guess. Check that the IPA entries fit.',
    'depth_plen': 'Guess. Check the plenum pressure drop.',
    't_floor': 'Guess. Check that the port thread fits.',
    'land': 'Guess. Ask the shop.',
    'k_proof': 'Default. The team must agree a proof factor.',
    'S_y': 'Use the certificate of the plate.',
    'd_head': 'Check the bolt you buy.',
    'd_clear': 'Check the bolt you buy.',
    'S_bolt': 'Placeholder. Use the strength of the real bolt.',
    'k_bolt': 'Guess. Do the bolt hand calculation.',
    'edge': 'Guess. Check the bolt hole edge distance.',
    'n_ports_ox': 'Guess. Check the feed pressure drop.',
    'n_ports_ip': 'Guess. Check the feed pressure drop.',
    'thread_L': '',
    'T_seal_min': 'Depends on the O-ring compound you buy.',
    'bias_lo': 'Team reading of a drill table. Measure test holes.',
    'bias_hi': 'Team reading of a drill table. Measure test holes.',
    's_hole': 'From drill maker tolerance. Measure test holes.',
    'tol_bore': 'Guess of what the lathe holds. Measure the part.',
    'tol_cb': 'Guess of what the lathe holds. Measure the part.',
    'ecc': 'Guess from the pilot fit. Measure after assembly.',
    'AR_max': 'Guess. Get the limit from the EDM shop.',
}
for symbol, todo in NOT_VERIFIED.items():
    sheet.unverified(sheet.value(symbol), todo)

sheet.results(rib_avail, rib_need, SEALS["mid"]["dash"], n_bolts, D_plate, D_bc,
              sigma_web, dphi, sd_pair)
sheet.show()
