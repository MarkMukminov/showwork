"""First-pass sizing of a 1 kN N2O / isopropanol RDE, up to the annulus.

The injector holes are not here yet.
Run, from the showwork folder:  python3 run.py rde/rde_sizing
"""
from showwork import Equation, Sheet, Source

sheet = Sheet(
    "RDE first-pass sizing",
    "Mass flow, mixture, pressures, detonation speed, and annulus. N2O and isopropanol.")

sheet.also = {"mm": ("in", 25.4)}  # show each length in mm and in inches

# ================================================================ sources

DECK = Source(
    "Team kick-off deck",
    "CPL - RDRE - Kick-off, slide 17: 1 kN thrust target.")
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

# ================================================================ equations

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
SMALLEST = Equation("w_min = n_min * cell", "Smallest stable gap", TEAM,
                    assumes=["The team rule: at least n_min cells across"])
SPARE = Equation("w_spare = w - w_min", "Gap above the smallest gap", TEAM)
OUTER = Equation("D_o = D_i + 2 * w", "Outer diameter of the annulus", TEAM)
MEAN = Equation("D_mean = (D_i + D_o) / 2", "Middle of the gap", TEAM)

# ================================================================ inputs
# For a starting value with no source, the page shows "why" as its origin.

F = sheet.input("F", 1, "kN", "Thrust target",
                why="The team target.", source=DECK)
Isp = sheet.input("Isp", 200, "s", "Specific impulse",
                  why="Arbitrary target for an uncooled, unoptimized test rig.")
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
n_min = sheet.input("n_min", 2.5, "-", "Cells that the gap must hold",
                    why="Our target for a stable wave.")
w = sheet.input("w", 19.05, "mm", "Annulus gap",
                why="Holds more than 2.5 cells, and two stock sizes make it.")
D_i = sheet.input("D_i", 50.8, "mm", "Center body outer diameter",
                  why="Made larger so that the injector holes fit.")

# ================================================================ steps

sheet.section("Mass flow", "How much propellant each second?")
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
                     why="The team rule needs 2.5 or more.", key=True,
                     w=w, cell=cell)
w_min = sheet.step(SMALLEST, "w_min", "mm", "Smallest gap",
                   why="From the cell rule.", n_min=n_min, cell=cell)
w_spare = sheet.step(SPARE, "w_spare", "mm", "Spare gap",
                     why="Negative means that the gap fails the rule.",
                     w=w, w_min=w_min)
D_o = sheet.step(OUTER, "D_o", "mm", "Outer part inner diameter",
                 why="The size of the outer stock.",
                 key=True, D_i=D_i, w=w)
D_mean = sheet.step(MEAN, "D_mean", "mm", "Middle diameter",
                    why="The wave path and the injector circle.",
                    D_i=D_i, D_o=D_o)

sheet.results(mdot, mdot_fuel, mdot_ox, P_feed, D, n_cells, D_o)
sheet.show()
