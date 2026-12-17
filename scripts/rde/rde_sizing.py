"""First-pass sizing of a 1 kN N2O / isopropanol RDE, up to the annulus.

The injector holes are in rde_holes.py.
Run, from the showwork folder:  python3 run.py rde/rde_sizing
"""
from showwork import Equation, Rule, Sheet, Source

sheet = Sheet(
    "RDE first-pass sizing",
    "Mass flow, mixture, pressures, detonation speed, and annulus. N2O and isopropanol.")

sheet.also = {"mm": ("in", 25.4)}  # show each length in mm and in inches

# ================================================================ sources

DECK = Source(
    "Team kick-off deck",
    "CPL - RDRE - Kick-off, slide 17: 1 kN thrust target.",
    file="sources/kickoff_deck.pdf")
ISP_DEF = Source(
    "Definition of specific impulse",
    "Thrust = mass flow x Isp x standard gravity. No specific book cited.")
CEA = Source(
    "NASA CEARUN",
    "NASA Glenn CEA2 (McBride and Gordon), Chapman-Jouguet detonation run of "
    "12 Dec 2026. Reactants: 2-propanol at 230 K and N2O. Ideal reacting gas.")
NIST_N2O = Source(
    "NIST WebBook", "NIST Chemistry WebBook, Nitrous oxide.",
    url="https://webbook.nist.gov/cgi/cbook.cgi?ID=C10024972")
NIST_IPA = Source(
    "NIST WebBook", "NIST Chemistry WebBook, Isopropyl Alcohol.",
    url="https://webbook.nist.gov/cgi/cbook.cgi?ID=C67630")
CODATA = Source(
    "NIST CODATA", "2022 CODATA value, standard acceleration of gravity.",
    url="https://physics.nist.gov/cgi-bin/cuu/Value?gn")
TEAM = Source(
    "Team relation",
    "Stoichiometry and geometry that the team wrote down. No specific book cited.")

CEA_ROCKET = Source(
    "NASA CEARUN, rocket run",
    "NASA Glenn CEA2, rocket run of 14 Dec 2026. 2-propanol at 293 K and N2O, "
    "phi = 1.3, chamber 12 bar, equilibrium.",
    file="sources/cea_rocket_2026-12-14.out")
PEGASUS = Source(
    "ARIS PEGASUS report",
    "ARIS PEGASUS Final Report, Combustion Chamber Documentation. It cites "
    "Bykovskii, Zhdan, Vedernikov, Continuous spin detonations, J. Propulsion "
    "and Power 22(6), 2006. We did not read that paper.",
    file="sources/pegasus_report.pdf")
EBNOTHER = Source(
    "Ebnöther CFD thesis",
    "T. Ebnöther. CFD Analysis of an RDE Combustion Process. MSE project "
    "thesis 2, HS25/26, section 3, page 9 of 55. It takes the rules for gases "
    "from Bykovskii et al., which it cites as [10]. We did not read that paper.",
    file="sources/ebnoether_thesis.pdf")

# ================================================================ rules


def yes_no(n):
    return "met" if n else "NOT met"


def choose_feed(P_feed, P1):
    return 1.0 if P_feed > P1 else 0.0


def choose_choked(A_t, A_ring):
    return 1.0 if A_t < A_ring else 0.0


def choose_gap(w, w_min):
    return 1.0 if w >= w_min else 0.0


def choose_length(L_c, L_min):
    return 1.0 if L_c >= L_min else 0.0


# ================================================================ equations

ISP_EXIT = Equation(
    "Isp = (Ivac - p_a * cstar / P1) / g0",
    "Specific impulse with a sonic exit at sea level", ISP_DEF,
    assumes=["The exit is a sonic throat with no nozzle after it",
             "Thrust = mdot * Ivac - p_a * exit area",
             "Throat area = mdot * cstar / P1, so mdot drops out",
             "CEA values for an ideal flame, not for a real detonation"])
THROAT = Equation(
    "A_t = mdot * cstar / P1", "Throat area that holds the chamber pressure",
    TEAM)
THROAT_GAP = Equation(
    "t_exit = A_t / (pi * D_mean)", "Throat gap on the middle diameter", TEAM)
RING = Equation("A_ring = pi * D_mean * w", "Open area of the annulus", TEAM)
FEED_OK = Rule("ok_feed", ["P_feed", "P1"], choose_feed, "-",
               "1 if the feed pressure is above the chamber", TEAM, tag=yes_no)
CHOKED_OK = Rule("ok_choked", ["A_t", "A_ring"], choose_choked, "-",
                 "1 if the throat is smaller than the annulus", TEAM,
                 tag=yes_no)
GAP_OK = Rule("ok_gap", ["w", "w_min"], choose_gap, "-",
              "1 if the gap holds the cells", EBNOTHER, tag=yes_no)
LENGTH_OK = Rule("ok_length", ["L_c", "L_min"], choose_length, "-",
                 "1 if the chamber is long enough", EBNOTHER, tag=yes_no)
FLOW = Equation(
    "mdot = F / (Isp * g0)", "Mass flow from thrust and Isp", ISP_DEF)
OF_MASS = Equation(
    "OF = n_ox * M_ox / (phi * M_fuel)", "Oxidizer to fuel mass ratio", TEAM,
    assumes=["C3H8O + 9 N2O -> 9 N2 + 3 CO2 + 4 H2O at phi = 1",
             "phi multiplies the moles of fuel for the same moles of N2O"])
FUEL_FLOW = Equation(
    "mdot_fuel = mdot / (1 + OF)", "Fuel share of the flow", TEAM)
OX_FLOW = Equation(
    "mdot_ox = mdot - mdot_fuel", "Oxidizer share of the flow", TEAM)
FEED = Equation(
    "P_feed = (1 + stiff) * P1", "Feed pressure right before the injector",
    TEAM)
INJECTOR_DROP = Equation(
    "dP_inj = P_feed - P1", "Pressure drop across the injector", TEAM)
KNOCKDOWN = Equation(
    "D = k_D * D_CJ", "Expected wave speed", TEAM,
    assumes=["A real wave is slower than the ideal Chapman-Jouguet wave"])
CELLS = Equation("n_cells = w / cell", "Detonation cells across the gap", TEAM)
SMALLEST = Equation("w_min = n_min * cell", "Smallest stable gap", EBNOTHER,
                    assumes=["The rule for gases: at least n_min cells across"])
SHORTEST = Equation("L_min = n_len * cell", "Shortest chamber length", EBNOTHER,
                    assumes=["The rule for gases: at least n_len cells long"])
VOLUME = Equation("V_ch = pi * D_mean * w * L_c", "Volume of the annulus", TEAM,
                  assumes=["A straight annulus, with no nozzle and no injector"])
SPARE = Equation("w_spare = w - w_min", "Gap above the smallest gap", TEAM)
OUTER = Equation("D_o = D_i + 2 * w", "Outer diameter of the annulus", TEAM)
MEAN = Equation("D_mean = (D_i + D_o) / 2", "Middle of the gap", TEAM)

# ================================================================ inputs
# For a starting value with no source, the page shows "why" as its origin.

F = sheet.input("F", 1, "kN", "Thrust target",
                why="The team target.", source=DECK)
g0 = sheet.input("g0", 9.80665, "m/s^2", "Standard gravity",
                 why="Exact constant.", source=CODATA, quote="9.806 65 m s-2")

phi = sheet.input("phi", 1.3, "-", "Equivalence ratio",
                  why="Fuel rich, so that the chamber runs cooler.")
n_ox = sheet.input("n_ox", 9, "-", "Moles of N2O for 1 mole of fuel at phi = 1",
                   why="Atom balance: C3H8O + 9 N2O gives 9 N2 + 3 CO2 + 4 H2O.",
                   trivial=True)
M_ox = sheet.input("M_ox", 44.0128, "g/mol", "Molar mass of N2O",
                   why="Molecular property.", source=NIST_N2O,
                   quote="Molecular weight: 44.0128")
M_fuel = sheet.input("M_fuel", 60.0950, "g/mol", "Molar mass of isopropanol",
                     why="Molecular property.", source=NIST_IPA,
                     quote="Molecular weight: 60.0950")

P1 = sheet.input("P1", 12, "bar", "Average chamber pressure",
                 why="TOAD reached 179 psi (12.3 bar) last year. CEA uses this "
                     "as the unburned gas pressure.")
stiff = sheet.input("stiff", 0.15, "-", "Injector stiffness",
                    why="Feed is 15% above the chamber, to prevent backflow.")

cstar = sheet.input("cstar", 1411.5, "m/s", "Characteristic velocity",
                    why="CEA value at phi = 1.3 and 12 bar.",
                    source=CEA_ROCKET, quote="CSTAR, M/SEC               1411.5")
Ivac = sheet.input("Ivac", 1754.4, "m/s", "Vacuum impulse per mass, sonic exit",
                   why="CEA value at an area ratio of 1.",
                   source=CEA_ROCKET, quote="Ivac, M/SEC                1754.4")
p_a = sheet.input("p_a", 1.01325, "bar", "Air pressure at the test stand",
                  why="One standard atmosphere. The site can differ.")

D_CJ = sheet.input(
    "D_CJ", 2305.3, "m/s", "Ideal detonation speed",
    why="CEA at phi = 1.3, unburned gas at 230 K and 12 bar. The 230 K is our "
        "estimate of a feed below ambient temperature.",
    source=CEA,
    quote="DET VEL,M/SEC     2299.8   2302.7   2305.3")
k_D = sheet.input("k_D", 0.875, "-", "Wave speed factor",
                  why="Guess: a real engine has losses, so 0.875 of ideal.",
                  bounds=(0.80, 0.95))

cell = sheet.input("cell", 7, "mm", "Detonation cell size",
                   why="Educated guess from CH4 and NH3. Not yet sourced for "
                       "N2O and isopropanol.")
n_min = sheet.input("n_min", 2.4, "-", "Cells that the gap must hold",
                    why="The middle of the published rule (2.4 ± 1). PEGASUS "
                        "CC-001 says 2.5 to 3 (PDF page 323).",
                    source=EBNOTHER,
                    quote="Combustion chamber gap width: ∆min ≈ (2.4 ± 1) λ")
n_len = sheet.input("n_len", 24, "-", "Cells that the chamber length must hold",
                    why="The middle of the published rule (24 ± 10).",
                    source=EBNOTHER,
                    quote="Combustion chamber length: Lmin ≈ 2h ≈ (24 ± 10) λ")
w = sheet.input("w", 19.05, "mm", "Annulus gap",
                why="Holds more than 2.4 cells, and two stock sizes make it.")
D_i = sheet.input("D_i", 50.8, "mm", "Center body outer diameter",
                  why="Made larger so that the injector holes fit.")
L_c = sheet.input("L_c", 80, "mm", "Chamber length",
                  why="A starting value, not a team decision. It is the "
                      "PEGASUS Gen1 length (PDF page 324). Set your own.",
                  source=PEGASUS, quote="Lc = 80mm")

# ================================================================ steps

sheet.section("Mass flow", "How much propellant each second?")
Isp = sheet.step(ISP_EXIT, "Isp", "s", "Specific impulse",
                 why="The thrust that each kg/s gives with this exit.", key=True,
                 Ivac=Ivac, p_a=p_a, cstar=cstar, P1=P1, g0=g0)
mdot = sheet.step(FLOW, "mdot", "kg/s", "Total mass flow",
                  why="It sets the size of the injector.", key=True,
                  F=F, Isp=Isp, g0=g0)

sheet.section("Mixture", "How much is fuel, and how much is oxidizer?")
OF = sheet.step(OF_MASS, "OF", "-", "O/F mass ratio",
                why="It splits the flow.",
                n_ox=n_ox, M_ox=M_ox, phi=phi, M_fuel=M_fuel)
sheet.check(OF, "Same ratio as the CEA run", 5.07037, within=0.01, unit="-",
            source=CEA, quote="O/F=    5.07037",
            if_not="The hand ratio and CEA use different mixtures.")
mdot_fuel = sheet.step(FUEL_FLOW, "mdot_fuel", "kg/s", "Isopropanol flow",
                       why="Size of the fuel injector.", key=True,
                       mdot=mdot, OF=OF)
mdot_ox = sheet.step(OX_FLOW, "mdot_ox", "kg/s", "N2O flow",
                     why="Size of the oxidizer injector.", key=True,
                     mdot=mdot, mdot_fuel=mdot_fuel)

sheet.section("Pressure", "What pressure does the injector need?")
P_feed = sheet.step(FEED, "P_feed", "bar", "Feed pressure before the injector",
                    why="The pressure right before the injector, not at the tank.",
                    key=True, stiff=stiff, P1=P1)
dP_inj = sheet.step(INJECTOR_DROP, "dP_inj", "bar", "Injector pressure drop",
                    why="Line and valve losses come on top. The whole system "
                        "will probably lose more than this.",
                    P_feed=P_feed, P1=P1)

sheet.section("Detonation", "How fast is the wave?")
D = sheet.step(KNOCKDOWN, "D", "m/s", "Expected wave speed",
               why="It sets the time between waves.", key=True,
               k_D=k_D, D_CJ=D_CJ)

sheet.section("Annulus", "Is the gap wide enough for the wave?")
n_cells = sheet.step(CELLS, "n_cells", "-", "Cells across the gap",
                     why="The rule needs 2.4 or more.", key=True,
                     w=w, cell=cell)
w_min = sheet.step(SMALLEST, "w_min", "mm", "Smallest gap",
                   why="From the cell rule.", n_min=n_min, cell=cell)
w_spare = sheet.step(SPARE, "w_spare", "mm", "Spare gap",
                     why="Negative means that the gap fails the rule.",
                     w=w, w_min=w_min)
L_min = sheet.step(SHORTEST, "L_min", "mm", "Shortest chamber length",
                   why="From the cell rule.", n_len=n_len, cell=cell)
D_o = sheet.step(OUTER, "D_o", "mm", "Outer part inner diameter",
                 why="The size of the outer stock.",
                 key=True, D_i=D_i, w=w)
D_mean = sheet.step(MEAN, "D_mean", "mm", "Middle diameter",
                    why="The wave path and the injector circle.",
                    D_i=D_i, D_o=D_o)
V_ch = sheet.step(VOLUME, "V_ch", "m^3", "Annulus volume",
                  why="The gas volume that the chamber holds.", key=True,
                  D_mean=D_mean, w=w, L_c=L_c)

sheet.section("Exit", "What throat holds the chamber pressure?")
A_t = sheet.step(THROAT, "A_t", "m^2", "Throat area",
                 why="The open annulus alone cannot hold the pressure.",
                 mdot=mdot, cstar=cstar, P1=P1)
t_exit = sheet.step(THROAT_GAP, "t_exit", "mm", "Throat gap",
                    why="The gap to machine at the exit.", key=True,
                    A_t=A_t, D_mean=D_mean)
A_ring = sheet.step(RING, "A_ring", "m^2", "Annulus area",
                    why="The throat must be smaller than this.",
                    D_mean=D_mean, w=w)

sheet.section("Requirements", "Does the design keep each hard rule?")
RULES = [
    (FEED_OK, "ok_feed", "Feed above chamber pressure",
     "The chamber can push back into the injector.",
     dict(P_feed=P_feed, P1=P1)),
    (CHOKED_OK, "ok_choked", "Exit can choke",
     "The throat is not smaller than the annulus, so it cannot hold pressure.",
     dict(A_t=A_t, A_ring=A_ring)),
    (GAP_OK, "ok_gap", "Gap holds the cells",
     "The gap is below the published cell rule.", dict(w=w, w_min=w_min)),
    (LENGTH_OK, "ok_length", "Chamber is long enough",
     "The chamber is shorter than the published cell rule.",
     dict(L_c=L_c, L_min=L_min)),
]
for equation, symbol, label, bad, values in RULES:
    ok = sheet.step(equation, symbol, "-", label, why="A hard rule.", **values)
    sheet.check(ok, label, 1, within=0, unit="-", if_not=bad)

sheet.results(Isp, mdot, mdot_fuel, mdot_ox, P_feed, D, n_cells, D_o, t_exit, V_ch)
sheet.show()
