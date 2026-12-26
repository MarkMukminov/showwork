"""Can a flame get into the N2O plenum, and what happens if it does?

Run, from the showwork folder:  python3 run.py rde/rde_flashback

This page holds the checks that the team worked by hand on 26 Dec 2026:
the flame speed against the flow speed, the burn rate against the flow, the
pressure of a sealed plenum, and the pressure of a plenum whose choked holes
pass only burnt gas.

It does not model the wave that pushes hot gas back into the holes, a turbulent
flame, or the feed line. A pass here is not proof that no flashback can occur.
"""
import math

from showwork import Equation, Rule, Sheet, Source

sheet = Sheet(
    "N2O flashback check",
    "Whether a flame can hold in or enter the N2O plenum, and the pressure if "
    "the N2O there decomposes.")
sheet.require_sources()

# ================================================================ sources

TEAM = Source(
    "Team derivation",
    "Worked by hand by the team on 26 Dec 2026: ideal gas, the orifice "
    "equation for choked flow, and mass balances.")
FLAME = Source(
    "N2O decomposition flame speed",
    "About 1 cm/s measured and 12 cm/s modeled (Karabeyoglu et al., AIAA "
    "2008-4933), both seen only in search summaries. Laminar flames. The "
    "papers have not been read.")
BURNED = Source(
    "Burnt N2O",
    "N2O -> N2 + 1/2 O2 in a closed volume. The temperature and the ratio of "
    "heat capacities are round textbook values. No source file yet.")
DET_IPA = Source(
    "NASA CEARUN, detonation run, isopropanol",
    "NASA Glenn CEA2, Chapman-Jouguet detonation run of 20 Dec 2026, unburned "
    "gas at 290 K. The pressure ratio at 7.5 bar.",
    file="sources/cea_detonation_ipa_gas_2026-12-20.out")

# ================================================================ rules


def choose_le(**v):
    a, b = v.values()
    return 1.0 if a <= b else 0.0


FLAME_HOLE = Rule("ok_hole", ["S_hi", "v_hole"], choose_le, "-",
                  "1 if the flame is slower than the flow in the holes", TEAM)
FLAME_PLEN = Rule("ok_plen", ["S_hi", "v_plen"], choose_le, "-",
                  "1 if the flame is slower than the flow in the plenum", TEAM)
BURN_FLOW = Rule("ok_burn", ["mdot_burn", "mdot_ox"], choose_le, "-",
                 "1 if the flame burns less than the flow brings", TEAM)
PROOF_HOT = Rule("ok_hot", ["P_hot", "P_proof"], choose_le, "-",
                 "1 if the venting plenum stays below proof", TEAM)
PROOF_SEALED = Rule("ok_sealed", ["P_sealed", "P_proof"], choose_le, "-",
                    "1 if a sealed plenum stays below proof", TEAM)
FEED_HOT = Rule("ok_feed", ["P_hot", "P_tank"], choose_le, "-",
                "1 if the tank pressure still exceeds the hot plenum", TEAM)
WAVE = Rule("ok_wave", ["P_wave", "P_feed"], choose_le, "-",
            "1 if the wave pressure is below the plenum pressure", TEAM)

# ================================================================ equations

A_HOLES = Equation("A_hole = N * pi / 4 * d_ox**2", "Flow area of the N2O holes", TEAM)
A_RING = Equation("A_ring = pi / 4 * (D_out**2 - D_in**2)",
                  "Cross section of the N2O plenum ring", TEAM)
MDOT_OX = Equation("mdot_ox = N * m_ox", "N2O flow", TEAM)
V_HOLE = Equation("v_hole = mdot_ox / (rho_ox * A_hole)", "Speed in the holes", TEAM,
                  assumes=["No vena contracta, so the real speed is higher"])
V_PLEN = Equation("v_plen = mdot_ox / (rho_ox * A_ring)",
                  "Speed through the plenum", TEAM,
                  assumes=["The flow crosses the whole ring evenly. Real flow has "
                           "slow corners, where a flame can hold"])
BURN = Equation("mdot_burn = rho_ox * S_hi * A_ring", "Mass that the flame burns", TEAM,
                assumes=["A flat laminar flame across the whole ring. Turbulence "
                         "or a wrinkled flame burns faster"])
SEALED = Equation("P_sealed = rho_ox * R * T_b / M_b", "Sealed plenum after burning",
                  TEAM, assumes=["No gas leaves", "All of the N2O burns", "Ideal gas"])
HOT = Equation(
    "P_hot = mdot_ox / (Cd * A_hole * sqrt(g_b * M_b / (R * T_b)) "
    "* (2 / (g_b + 1))**((g_b + 1) / (2 * (g_b - 1))))",
    "Plenum pressure with choked holes that pass burnt gas", TEAM,
    assumes=["All gas that leaves is burnt, the least dense stream possible",
             "The feed keeps bringing the normal N2O flow",
             "Steady state", "No gas leaves up the feed line"])
R_CRIT = Equation("r_crit = (2 / (g_b + 1))**(g_b / (g_b - 1))",
                  "Pressure ratio below which a gas hole chokes", TEAM)
R_HOLE = Equation("r_hole = P1 / P_hot", "Chamber over plenum pressure", TEAM)
CHOKED = Rule("ok_choked", ["r_hole", "r_crit"], choose_le, "-",
              "1 if the holes are choked, so the equation holds", TEAM)
P_WAVE = Equation("P_wave = r_det * P1", "Pressure behind the wave", TEAM,
                  assumes=["The ideal CJ pressure ratio. The wave of a real engine "
                           "is weaker"])

# ================================================================ inputs

N = sheet.use("rde_holes", "N", why="The number of N2O holes.")
d_ox = sheet.use("rde_holes", "d_ox", why="The N2O drill.")
m_ox = sheet.use("rde_holes", "m_ox", why="N2O flow of one hole.")
Cd = sheet.use("rde_holes", "Cd", why="The holes.")
rho_ox = sheet.use("rde_holes", "rho_ox", why="The two-phase N2O in the plenum.")
P_feed = sheet.use("rde_holes", "P_feed", why="The normal plenum pressure.")
P1 = sheet.use("rde_holes", "P1", why="The chamber pressure.")
T_tank = sheet.use("rde_holes", "T_tank", why="Sets the tank pressure.")
D_in = sheet.use("rde_assembly", "D_pa", why="Inside of the N2O plenum ring.")
D_out = sheet.use("rde_assembly", "D_pb", why="Outside of the N2O plenum ring.")
P_proof = sheet.use("rde_assembly", "P_proof", why="The test pressure of the plate.")

S_hi = sheet.input("S_hi", 0.12, "m/s", "Flame speed, conservative",
                   why="The modeled value. The measured one is about 0.01 m/s.",
                   source=FLAME, bounds=(0.01, 0.12))
T_b = sheet.input("T_b", 2200, "K", "Burnt gas temperature",
                  why="Round value for N2O decomposition in a closed volume.",
                  source=BURNED)
g_b = sheet.input("g_b", 1.3, "-", "Ratio of heat capacities of the burnt gas",
                  why="Typical for hot N2 and O2.", source=BURNED)
M_b = sheet.input("M_b", 29.33, "g/mol", "Molar mass of the burnt gas",
                  why="2 mol N2 and 1 mol O2, mole weighted: (2 x 28 + 32) / 3.",
                  source=TEAM)
R = sheet.input("R", 8.314462618, "J/(mol*K)", "Gas constant", why="Exact constant.",
                source=Source("NIST CODATA", "2022 CODATA molar gas constant.",
                              url="https://physics.nist.gov/cgi-bin/cuu/Value?r"))
P_tank = sheet.input("P_tank", 50, "bar", "N2O tank pressure",
                     why="Vapor pressure at the tank temperature of 292.7 K, the "
                         "last row of the NIST table. It falls during blowdown.",
                     source=Source("NIST WebBook", "N2O saturation curve.",
                                   url="https://webbook.nist.gov/chemistry/fluid/"))
r_det = sheet.input("r_det", 67.8, "-", "Wave pressure over chamber pressure",
                    why="CEA, unburned gas at 290 K and 7.5 bar.", source=DET_IPA,
                    quote="P/P1              67.127   67.284   67.427   67.558   "
                          "67.678   67.789")

# ================================================================ steps

sheet.section("Can a flame hold against the flow?",
              "Is the flame slower than the N2O coming at it?")
A_hole = sheet.step(A_HOLES, "A_hole", "mm^2", "N2O hole area", why="All holes.",
                    N=N, d_ox=d_ox)
A_ring = sheet.step(A_RING, "A_ring", "mm^2", "Plenum ring area",
                    why="The largest flat flame.", D_out=D_out, D_in=D_in)
mdot_ox = sheet.step(MDOT_OX, "mdot_ox", "kg/s", "N2O flow", why="All holes.",
                     N=N, m_ox=m_ox)
v_hole = sheet.step(V_HOLE, "v_hole", "m/s", "Speed in the holes",
                    why="The flame must pass the holes to enter.", key=True,
                    mdot_ox=mdot_ox, rho_ox=rho_ox, A_hole=A_hole)
v_plen = sheet.step(V_PLEN, "v_plen", "m/s", "Speed in the plenum",
                    why="The flame must move against this to spread upstream.",
                    key=True, mdot_ox=mdot_ox, rho_ox=rho_ox, A_ring=A_ring)
mdot_burn = sheet.step(BURN, "mdot_burn", "g/s", "Burn rate",
                       why="Mass per second that a flame in the plenum uses.",
                       rho_ox=rho_ox, S_hi=S_hi, A_ring=A_ring)
ok_hole = sheet.step(FLAME_HOLE, "ok_hole", "-", "Flame cannot climb the holes",
                     why="Steady flow only.", S_hi=S_hi, v_hole=v_hole)
ok_plen = sheet.step(FLAME_PLEN, "ok_plen", "-", "Flame cannot spread up the plenum",
                     why="Steady flow only.", S_hi=S_hi, v_plen=v_plen)
ok_burn = sheet.step(BURN_FLOW, "ok_burn", "-", "Flow brings more than the flame burns",
                     why="Mass rates.", mdot_burn=mdot_burn, mdot_ox=mdot_ox)

sheet.section("If the N2O in the plenum burns", "What pressure does the plate see?")
P_sealed = sheet.step(SEALED, "P_sealed", "bar", "Sealed plenum pressure",
                      why="The bound if nothing could leave.", key=True,
                      rho_ox=rho_ox, R=R, T_b=T_b, M_b=M_b)
P_hot = sheet.step(HOT, "P_hot", "bar", "Venting plenum pressure",
                   why="Burnt gas leaving through the holes.", key=True,
                   mdot_ox=mdot_ox, Cd=Cd, A_hole=A_hole, g_b=g_b, M_b=M_b,
                   R=R, T_b=T_b)
r_crit = sheet.step(R_CRIT, "r_crit", "-", "Critical pressure ratio",
                    why="For the choked equation.", g_b=g_b)
r_hole = sheet.step(R_HOLE, "r_hole", "-", "Pressure ratio of the holes",
                    why="Below the critical ratio means choked.", P1=P1, P_hot=P_hot)
ok_choked = sheet.step(CHOKED, "ok_choked", "-", "Holes are choked",
                       why="The equation needs it.", r_hole=r_hole, r_crit=r_crit)
ok_sealed = sheet.step(PROOF_SEALED, "ok_sealed", "-", "Sealed plenum holds",
                       why="Against the proof pressure.", P_sealed=P_sealed,
                       P_proof=P_proof)
ok_hot = sheet.step(PROOF_HOT, "ok_hot", "-", "Venting plenum holds",
                    why="Against the proof pressure.", P_hot=P_hot, P_proof=P_proof)
ok_feed = sheet.step(FEED_HOT, "ok_feed", "-", "Feed still pushes forward",
                     why="Against the tank pressure.", P_hot=P_hot, P_tank=P_tank)

sheet.section("The way in", "Can the wave push hot gas back into the plenum?")
P_wave = sheet.step(P_WAVE, "P_wave", "bar", "Wave pressure", why="At the holes.",
                    r_det=r_det, P1=P1)
ok_wave = sheet.step(WAVE, "ok_wave", "-", "Wave cannot reverse the holes",
                     why="A short reverse flow is normal in these engines. How far "
                         "the hot gas reaches is not modelled here.",
                     P_wave=P_wave, P_feed=P_feed)

# ================================================================ checks

sheet.check(ok_hole, "Flame is slower than the flow in the holes", 1, within=0,
            unit="-", if_not="A flame can climb through the holes.")
sheet.check(ok_plen, "Flame is slower than the flow in the plenum", 1, within=0,
            unit="-", if_not="A flame can spread upstream through the plenum.")
sheet.check(ok_burn, "Flame burns less than the flow brings", 1, within=0,
            unit="-", if_not="A flame can use up the N2O faster than it arrives.")
sheet.check(ok_choked, "Holes are choked in the hot case", 1, within=0, unit="-",
            if_not="The choked equation does not hold, so the hot pressure is wrong.")
sheet.check(ok_hot, "Venting plenum stays below proof", 1, within=0, unit="-",
            if_not="Decomposition can break the plate even with the holes open.")
sheet.check(ok_sealed, "Sealed plenum stays below proof", 1, within=0, unit="-",
            level="warn",
            if_not="A plenum that cannot vent exceeds proof. Keep the holes and "
                   "the feed line able to pass gas.")
sheet.check(ok_feed, "Tank pressure exceeds the hot plenum", 1, within=0, unit="-",
            level="warn",
            if_not="Hot gas can be pushed up the feed line.")
sheet.check(ok_wave, "Wave pressure is below the plenum pressure", 1, within=0,
            unit="-", level="warn",
            if_not="Each wave pushes hot gas back into the holes. The feed line "
                   "needs a flashback arrestor and a check valve.")

# ================================================================ not verified

NOT_VERIFIED = {
    'S_hi': 'Read the flame speed papers. Turbulence can raise it a lot.',
    'T_b': 'Run a constant volume equilibrium case for N2O.',
    'g_b': 'Get it from the same run.',
    'M_b': 'Check it with the same run, which also gives the minor species.',
}
for symbol, todo in NOT_VERIFIED.items():
    sheet.unverified(sheet.value(symbol), todo)

sheet.results(v_hole, v_plen, mdot_burn, P_hot, P_sealed, P_wave)
sheet.show()
