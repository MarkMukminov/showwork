"""Uncooled chamber wall of the RDE: heat flux, surface temperature, thermal fatigue.

A first estimate for the AXIAL zone (burned gas flowing to the exit), one firing from a
cold wall. It does NOT cover the detonation zone at the injector face, where Lim et al.
2021 measured higher heat flux, and it does not cover the wave pressure load.

Run:  python3 run.py rde/rde_thermal            (from the showwork folder)
"""
import math

from showwork import Equation, Rule, Sheet, Source

sheet = Sheet("RDE wall heat and fatigue (first estimate, axial zone)",
              "How hot does the chamber wall get, and does it survive the firings?")

TEAM = Source("Team relation",
              "Heat transfer and geometry relations that the team wrote down and worked "
              "through by hand (22 Dec 2026). No specific book cited.")
PIPE = Source("Dittus-Boelter correlation",
              "Nu = 0.023 Re^0.8 Pr^n for turbulent pipe flow, written here as a Stanton "
              "number with n = 0.3 (gas cooled). From textbook memory, no file. It was "
              "fitted to steady flow with small temperature differences.")
SEMI = Source("Semi-infinite wall with convection",
              "Textbook solution of 1-D conduction into a thick wall with a constant heat "
              "transfer coefficient. From textbook memory, no file.")
MANSON = Source("Manson universal slopes",
                "Manson 1965: strain range = 3.5 (UTS/E) N^-0.12 + D^0.6 N^-0.6, with "
                "D = ln(1/(1 - RA)). From textbook memory, no file. A rough estimate: it "
                "leaves out creep, oxidation and hold time.")
ROCKET = Source("Cantera rocket run, liquid basis",
                "Our Cantera run (scripts/rde/_rocket_table.py), checked against CEA.",
                file="sources/cantera_rocket_ipa_liquid_2026-12-21.out")
GAS = Source("Cantera burned gas properties",
             "Our Cantera run (scripts/rde/_gas_transport.py), GRI-Mech 3.0 transport. "
             "Only the equilibrium cp is checked against CEA.",
             file="sources/cantera_gas_transport_2026-12-22.out")

# ================================================================ inputs

mdot = sheet.use("rde_sizing", "mdot", why="Total mass flow.")
D_mean = sheet.use("rde_sizing", "D_mean", why="Middle of the annulus.")
w = sheet.use("rde_sizing", "w", why="The annulus gap.")
D_o = sheet.use("rde_sizing", "D_o", why="Bore of the outer tube.")
L_c = sheet.use("rde_sizing", "L_c", why="Chamber length.")

T_g = sheet.input("T_g", 3028.3, "K", "Burned gas temperature",
                  why="Chamber temperature at 7.45 bar.", source=ROCKET,
                  quote="T, K                      3028.3")
mu = sheet.input("mu", 8.772e-5, "Pa*s", "Gas viscosity", why="Burned gas.",
                 source=GAS, quote="VISCOSITY, PA S       8.772e-05")
cp_f = sheet.input("cp_f", 1700, "J/(kg*K)", "Gas cp, frozen (expected case)",
                   why="Team decision 2026-12-22: the expected case. Lim et al. 2021 "
                       "(J. Spacecraft Rockets 58(5), doi 10.2514/1.A34840, not filed in "
                       "sources/) measured heat loads near the frozen estimate and well "
                       "below the equilibrium one.",
                   source=GAS, quote="CP FROZEN, J/(KG K)   1700")
cp_e = sheet.input("cp_e", 4281, "J/(kg*K)", "Gas cp, equilibrium (conservative)",
                   why="Dissociated gas that recombines at the wall gives more heat.",
                   source=GAS, quote="CP EQUIL, J/(KG K)    4281")
Pr = sheet.input("Pr", 0.625, "-", "Prandtl number, frozen", why="Burned gas.",
                 source=GAS, quote="PRANDTL, FROZEN       0.625")
T0 = sheet.input("T0", 300, "K", "Wall temperature at the start",
                 why="Every firing starts from a cold wall.")
t_fire = sheet.input(
    "t_fire", 1, "s", "Firing time",
    why="Team decision 2026-12-22: 1 s for now, bare 304, no water cooling. Change it "
        "to see pass or no pass for another time. The later part of a longer firing is "
        "expected to fall to deflagration as the feed pressure drops; blowdown is not "
        "modeled. The flux here is for full mass flow, so falling flow lowers it.",
    trivial=False)
N_fire = sheet.input("N_fire", 50, "-", "Firings the wall must survive",
                     why="Team decision 2026-12-22.", trivial=False)
t_quarter = sheet.input("t_quarter", 6.35, "mm", "Quarter inch wall",
                        why="The first idea for the tube, for comparison.")

# ================================================================ gas side

sheet.section("Gas side", "How much heat does the flowing gas give the wall?")
G = sheet.step(Equation("G = mdot / (pi * D_mean * w)", "Mass flux in the annulus", TEAM),
               "G", "kg/(m^2*s)", "Mass flux", why="Density times speed.",
               mdot=mdot, D_mean=D_mean, w=w)
D_h = sheet.step(Equation("D_h = 2 * w", "Hydraulic diameter of a thin annulus", TEAM),
                 "D_h", "mm", "Hydraulic diameter", why="Both walls wet the gas.", w=w)
Re = sheet.step(Equation("Re = G * D_h / mu", "Reynolds number", TEAM), "Re", "-",
                "Reynolds number", why="Above 4000 the flow is turbulent.",
                G=G, D_h=D_h, mu=mu)
St = sheet.step(Equation("St = 0.023 * Re**(-0.2) * Pr**(-0.7)", "Stanton number", PIPE),
                "St", "-", "Stanton number",
                why="Part of the heat of the stream that reaches the wall.", Re=Re, Pr=Pr)
h_f = sheet.step(Equation("h_f = St * G * cp_f", "Heat transfer coefficient", TEAM),
                 "h_f", "W/(m^2*K)", "h, expected case", why="Frozen cp.", key=True,
                 St=St, G=G, cp_f=cp_f)
h_e = sheet.step(Equation("h_e = St * G * cp_e", "Heat transfer coefficient, conservative", TEAM),
                 "h_e", "W/(m^2*K)", "h, conservative", why="Equilibrium cp.",
                 St=St, G=G, cp_e=cp_e)
q_f = sheet.step(Equation("q_f = h_f * (T_g - T0)", "Heat flux into a cold wall", TEAM),
                 "q_f", "kW/m^2", "Heat flux at the start, expected",
                 why="Falls as the wall heats. Lim et al. measured about 4 to 10 MW/m^2 "
                     "in an oxygen and RP-2 engine.", key=True, h_f=h_f, T_g=T_g, T0=T0)
q_e = sheet.step(Equation("q_e = h_e * (T_g - T0)", "Heat flux into a cold wall, conservative", TEAM),
                 "q_e", "kW/m^2", "Heat flux at the start, conservative",
                 why="Conservative.", h_e=h_e, T_g=T_g, T0=T0)

# ================================================================ materials

# Representative hot values. NOT SOURCED: from memory of handbook tables, except where
# said. Check each one before you rely on a verdict that is close.
# key: (label, k W/(m K), rho kg/m^3, cp J/(kg K), expansion 1e-6/K, melting K,
#       service limit K, E MPa, yield MPa hot, UTS MPa hot, reduction of area)
MATERIALS = (
    ("ss304", "304 stainless", 22, 7900, 580, 18.7, 1673, 1143, 150000, 110, 370, 0.6),
    ("ss316", "316 stainless", 21, 7990, 560, 18.5, 1648, 1143, 150000, 130, 420, 0.6),
    ("cu", "Copper C101", 370, 8930, 420, 18, 1356, 700, 100000, 40, 150, 0.8),
    ("al", "Aluminum 6061-T6", 170, 2700, 1000, 25, 855, 478, 60000, 60, 100, 0.5),
)
DESIGN = "ss304"       # the wall of the current design: its checks can fail the page


def surface(T_g, T0, h, k, rho, cp, t):
    """Surface temperature of a thick wall with a convective heat load."""
    b = h * math.sqrt(k / (rho * cp) * t) / k
    return T0 + (T_g - T0) * (1.0 - math.exp(b * b) * math.erfc(b))


def choose_surface_f(T_g, T0, h_f, k, rho, cp, t_fire):
    return surface(T_g, T0, h_f, k, rho, cp, t_fire)


def choose_surface_e(T_g, T0, h_e, k, rho, cp, t_fire):
    return surface(T_g, T0, h_e, k, rho, cp, t_fire)


def time_to(T_g, T0, h_f, k, rho, cp, T_melt):
    """Seconds until the surface reaches T_melt. 1000 if it does not by then."""
    if surface(T_g, T0, h_f, k, rho, cp, 1000.0) < T_melt:
        return 1000.0
    low, high = 0.0, 1000.0
    for _ in range(60):
        mid = 0.5 * (low + high)
        if surface(T_g, T0, h_f, k, rho, cp, mid) < T_melt:
            low = mid
        else:
            high = mid
    return high


def choose_melt_time(T_g, T0, h_f, k, rho, cp, T_melt):
    return time_to(T_g, T0, h_f, k, rho, cp, T_melt)


def choose_serv_time(T_g, T0, h_f, k, rho, cp, T_serv):
    return time_to(T_g, T0, h_f, k, rho, cp, T_serv)


def choose_life(eps, E, UTS, RA, Ts, T_melt):
    """Firings to a fatigue crack. 0 if the surface melts first. At most 1e7."""
    if Ts >= T_melt:
        return 0.0
    duct = math.log(1.0 / (1.0 - RA)) ** 0.6

    def strain(n):
        return 3.5 * UTS / E * n ** -0.12 + duct * n ** -0.6

    if eps <= strain(1e7):
        return 1e7
    low, high = 1.0, 1e7
    for _ in range(80):
        mid = math.sqrt(low * high)
        if strain(mid) > eps:
            low = mid
        else:
            high = mid
    return low


def choose_le(a, b):
    return 1.0 if a <= b else 0.0


def choose_ge(a, b):
    return 1.0 if a >= b else 0.0


def le_rule(left, a, b, name):
    return Rule(left, [a, b], lambda **v: choose_le(v[a], v[b]), "-", name, TEAM)


def ge_rule(left, a, b, name):
    return Rule(left, [a, b], lambda **v: choose_ge(v[a], v[b]), "-", name, TEAM)


MEMORY = "NOT SOURCED: our value from memory of handbook tables, at a representative hot temperature."
answers = [q_f]
for key, label, k_, rho_, cp_, a_, melt_, serv_, E_, Sy_, UTS_, RA_ in MATERIALS:
    sheet.section(f"Wall of {label}", "Does a thick, uncooled wall of this metal survive?")
    level = "fail" if key == DESIGN else "warn"

    def value(symbol, number, unit, what, bounds=None):
        return sheet.input(f"{symbol}_{key}", number, unit, f"{what}, {label}",
                           why=MEMORY, trivial=False, bounds=bounds)

    k = value("k", k_, "W/(m*K)", "Conductivity")
    rho = value("rho", rho_, "kg/m^3", "Density")
    cp = value("cp", cp_, "J/(kg*K)", "Specific heat")
    alpha_th = value("a", a_, "um/(m*K)", "Thermal expansion")
    T_melt = value("Tm", melt_, "K", "Melting starts")
    T_serv = value("Ts", serv_, "K", "Service limit (oxidation or strength)")
    E = value("E", E_, "MPa", "Young's modulus")
    Sy = value("Sy", Sy_, "MPa", "Yield strength, hot")
    UTS = value("UTS", UTS_, "MPa", "Tensile strength, hot")
    RA = value("RA", RA_, "-", "Reduction of area")
    for prop in (k, rho, cp, alpha_th, T_melt, T_serv, E, Sy, UTS, RA):
        sheet.unverified(prop, "From memory of handbook tables. Source it at the real temperature.")

    depth = sheet.step(
        Equation("d = sqrt(k / (rho * cp) * t_fire)", "Heat penetration depth", TEAM),
        f"d_{key}", "mm", f"Heat depth in one firing, {label}",
        why="A wall counts as thick from about twice this.", k=k, rho=rho, cp=cp,
        t_fire=t_fire)
    thick = sheet.step(Equation("t_th = 2 * d", "Wall that counts as thick", TEAM),
                       f"t_{key}", "mm", f"Thick wall, {label}",
                       why="The surface result below needs at least this.", d=depth)
    mass = sheet.step(
        Equation("m = rho * pi * ((D_o / 2 + t_th)**2 - (D_o / 2)**2) * L_c",
                 "Mass of the outer tube", TEAM),
        f"m_{key}", "kg", f"Outer tube mass, {label}", why="The price of a thick wall.",
        rho=rho, D_o=D_o, t_th=thick, L_c=L_c)
    T_s = sheet.step(
        Rule("T_s", ["T_g", "T0", "h_f", "k", "rho", "cp", "t_fire"], choose_surface_f,
             "K", "Surface temperature at the end of a firing", SEMI,
             assumes=["Thick wall, constant properties, constant h"]),
        f"T_{key}", "K", f"Surface at the end, {label}", why="Expected case.", key=True,
        T_g=T_g, T0=T0, h_f=h_f, k=k, rho=rho, cp=cp, t_fire=t_fire)
    T_hi = sheet.step(
        Rule("T_hi", ["T_g", "T0", "h_e", "k", "rho", "cp", "t_fire"], choose_surface_e,
             "K", "Surface temperature, conservative", SEMI),
        f"Thi_{key}", "K", f"Surface at the end, conservative, {label}",
        why="With the conservative heat flux.", T_g=T_g, T0=T0, h_e=h_e, k=k, rho=rho,
        cp=cp, t_fire=t_fire)
    margin = sheet.step(
        Equation("M = T_melt - T_s", "Margin to melting", TEAM), f"M_{key}", "K",
        f"Margin to melting, {label}", why="Positive: the surface stays solid.",
        T_melt=T_melt, T_s=T_s)
    margin_c = sheet.step(
        Equation("M_c = T_melt - T_hi", "Margin to melting, conservative", TEAM),
        f"Mc_{key}", "K", f"Margin to melting, conservative, {label}",
        why="Negative: the surface melts.", T_melt=T_melt, T_hi=T_hi)
    t_melt = sheet.step(
        Rule("t_melt", ["T_g", "T0", "h_f", "k", "rho", "cp", "T_melt"], choose_melt_time,
             "s", "Time until the surface melts", SEMI, note="1000 s means: not before."),
        f"tm_{key}", "s", f"Time to melting, {label}", why="Expected case.",
        T_g=T_g, T0=T0, h_f=h_f, k=k, rho=rho, cp=cp, T_melt=T_melt)
    t_max = sheet.step(
        Rule("t_max", ["T_g", "T0", "h_f", "k", "rho", "cp", "T_serv"], choose_serv_time,
             "s", "Longest firing under the service limit", SEMI,
             note="1000 s means: not before."),
        f"tmax_{key}", "s", f"Longest firing, {label}", why="Expected case.", key=True,
        T_g=T_g, T0=T0, h_f=h_f, k=k, rho=rho, cp=cp, T_serv=T_serv)
    eps = sheet.step(
        Equation("eps = alpha_th * (T_s - T0)", "Thermal strain, fully blocked", TEAM,
                 assumes=["The cold wall behind stops all expansion of the hot skin"]),
        f"eps_{key}", "-", f"Thermal strain per firing, {label}",
        why="The hot skin cannot grow.", alpha_th=alpha_th, T_s=T_s, T0=T0)
    over = sheet.step(Equation("R = eps / (Sy / E)", "Strain over yield strain", TEAM),
                      f"R_{key}", "-", f"Times the yield strain, {label}",
                      why="Above 2, the skin yields hot and again cold.",
                      eps=eps, Sy=Sy, E=E)
    life = sheet.step(
        Rule("N_f", ["eps", "E", "UTS", "RA", "T_s", "T_melt"],
             lambda eps, E, UTS, RA, T_s, T_melt: choose_life(eps, E, UTS, RA, T_s, T_melt),
             "-", "Firings to a thermal fatigue crack", MANSON,
             note="0 means that the surface melts in the first firing."),
        f"N_{key}", "-", f"Firings to a crack, {label}", why="Thermal fatigue.", key=True,
        eps=eps, E=E, UTS=UTS, RA=RA, T_s=T_s, T_melt=T_melt)
    sheet.unverified(life, "Very rough formula with no creep or oxidation. Test coupons.")

    ok = sheet.step(le_rule(f"ok_melt_{key}", "T_s", "T_melt", "No melting, expected"),
                    f"ok_melt_{key}", "-", f"No melting, {label}", why="A hard rule.",
                    T_s=T_s, T_melt=T_melt)
    sheet.check(ok, f"{label}: surface stays below melting", 1, within=0, unit="-",
                level=level, if_not="The surface melts. Cool the wall or fire shorter.")
    ok = sheet.step(le_rule(f"ok_up_{key}", "T_hi", "T_melt", "No melting, conservative"),
                    f"ok_up_{key}", "-", f"No melting, conservative case, {label}",
                    why="How much margin there is.", T_hi=T_hi, T_melt=T_melt)
    sheet.check(ok, f"{label}: no melting in the conservative case", 1, within=0, unit="-",
                level="warn", if_not="It melts if the heat flux is at the conservative value.")
    ok = sheet.step(le_rule(f"ok_serv_{key}", "T_s", "T_serv", "Below the service limit"),
                    f"ok_serv_{key}", "-", f"Below the service limit, {label}",
                    why="Oxidation or loss of strength.", T_s=T_s, T_serv=T_serv)
    sheet.check(ok, f"{label}: surface below the service limit", 1, within=0, unit="-",
                level=level, if_not="The metal oxidizes or loses strength fast. Fire "
                                    "for less than the longest firing above.")
    ok = sheet.step(ge_rule(f"ok_life_{key}", "N_f", "N_fire", "Life holds the firings"),
                    f"ok_life_{key}", "-", f"Fatigue life, {label}", why="The target.",
                    N_f=life, N_fire=N_fire)
    sheet.check(ok, f"{label}: fatigue life holds the firings", 1, within=0, unit="-",
                level=level, if_not="The inner surface cracks before the last firing.")
    answers += [T_s, t_max, life]

# ================================================================ quarter inch

sheet.section("The quarter inch wall", "Does 6.35 mm count as thick?")
q_thick = sheet.step(
    ge_rule("ok_thick", "t_quarter", "t_th", "Quarter inch against the thick wall"),
    "ok_thick", "-", "Quarter inch wall counts as thick, 304",
    why="If not, the surface gets hotter than shown.", t_quarter=t_quarter,
    t_th=sheet.value("t_ss304"))
sheet.check(q_thick, "Quarter inch of 304 counts as thick", 1, within=0, unit="-",
            level="warn", if_not="The heat reaches the outside: use a thicker wall.")


# ================================================================ not verified

# Guesses and unread sources. Delete a line when the value is measured or sourced.
NOT_VERIFIED = {
    'cp_f': 'Frozen flow is our choice from one paper (Lim et al. 2021). Measure the heat flux.',
    'mu': 'GRI-Mech transport data, not checked against CEA.',
    'Pr': 'GRI-Mech transport data, not checked against CEA.',
    'St': 'Smooth steady pipe correlation. No roughness, no detonation wave. Measure the heat flux.',
}
for symbol, todo in NOT_VERIFIED.items():
    sheet.unverified(sheet.value(symbol), todo)

sheet.results(*answers)
sheet.show()
