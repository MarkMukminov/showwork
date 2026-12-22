"""First-pass sizing of a 1 kN N2O / isopropanol RDE, up to the annulus.

The injector holes are in rde_holes.py.
Run, from the showwork folder:  python3 run.py rde/rde_sizing
"""
from showwork import Equation, Rule, Sheet, Source, together

sheet = Sheet(
    "First-pass sizing",
    "Mass flow, mixture, pressures, detonation speed, and annulus. N2O and isopropanol.")
sheet.require_sources()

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

CANTERA_ROCKET = Source(
    "Cantera rocket run, liquid basis",
    "Our Cantera 3.2 equilibrium rocket (scripts/rde/_rocket_table.py), 21 Dec 2026. "
    "2-propanol and N2O as liquids at 290 K (gas enthalpy minus the heat of "
    "vaporization: 46.006 and 7.50 kJ/mol), phi = 1.3, sonic throat. The result block is "
    "at the design chamber pressure of 7.45 bar, and the file also sweeps 6 to 14 bar. "
    "CEA has no liquid 2-propanol or liquid N2O. The code is checked against the CEA "
    "2-propanol gas run at all 17 pressures of the sweep, and against four more CEA runs "
    "at 12 bar (ethanol and methanol, gas and liquid fuel): the largest difference is "
    "0.025 %, and the file prints that table. The liquid 2-propanol case itself has no "
    "CEA run.",
    file="sources/cantera_rocket_ipa_liquid_2026-12-21.out")
PEGASUS = Source(
    "ARIS PEGASUS report",
    "ARIS PEGASUS Final Report, Combustion Chamber Documentation. It cites "
    "Bykovskii, Zhdan, Vedernikov, Continuous spin detonations, J. Propulsion "
    "and Power 22(6), 2006. The team read that paper on 2026-12-19.",
    file="sources/pegasus_report.pdf")
EBNOTHER = Source(
    "Ebnöther CFD thesis",
    "T. Ebnöther. CFD Analysis of an RDE Combustion Process. MSE project "
    "thesis 2, HS25/26, section 3, page 9 of 55. It takes the rules for gases "
    "from Bykovskii et al., which it cites as [10]. The team read that paper on "
    "2026-12-19. Its gap rule, Eq. 9, is the minimum gap = 0.2 h.",
    file="sources/ebnoether_thesis.pdf")

# ================================================================ rules


def tube_said(u, met):
    one, two = together(u["P1"], u["P1_need"])
    return f"{one} {'≈' if met else '≠'} {two}, {'within' if met else 'not within'} 3%"


def choose_feed(P_feed, P1):
    return 1.0 if P_feed > P1 else 0.0


def choose_choked(A_t, A_ring):
    return 1.0 if A_t < A_ring else 0.0


def choose_tube(P1, P1_need):
    return 1.0 if abs(P1 - P1_need) <= 0.03 * P1_need else 0.0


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
THROAT_TARGET = Equation(
    "A_t_target = A_ring / margin_t", "Largest throat that chokes with margin",
    TEAM)
P1_TUBE = Equation(
    "P1_need = (F * cstar / A_t_target + p_a * cstar) / Ivac",
    "Chamber pressure that fits the thrust to a fixed throat", TEAM,
    assumes=["Thrust = mdot * Ivac - p_a * A_t, with A_t = mdot * cstar / P1",
             "The CEA values cstar and Ivac stay the same when P1 changes"])
TUBE_OK = Rule("ok_tube", ["P1", "P1_need"], choose_tube, "-",
               "1 if the P1 input is within 3% of the tube value", TEAM,
               said=tube_said)
FEED_OK = Rule("ok_feed", ["P_feed", "P1"], choose_feed, "-",
               "1 if the feed pressure is above the chamber", TEAM)
CHOKED_OK = Rule("ok_choked", ["A_t", "A_ring"], choose_choked, "-",
                 "1 if the throat is smaller than the annulus", TEAM)
GAP_OK = Rule("ok_gap", ["w", "w_min"], choose_gap, "-",
              "1 if the gap holds the cells", EBNOTHER)
LENGTH_OK = Rule("ok_length", ["L_c", "L_min"], choose_length, "-",
                 "1 if the chamber is long enough", EBNOTHER)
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

P1 = sheet.input("P1", 7.45, "bar", "Average chamber pressure",
                 why="Team decision 2026-12-18: thrust and the 5.05 in tube are "
                     "fixed, and the throat follows the annulus, so the chamber "
                     "pressure falls when the gap widens. It is a result, not a "
                     "choice. The row 'Chamber pressure that the tube gives' "
                     "below computes it (about 7.45 bar for a 3.4 mm gap). Type "
                     "that value here. Lower pressure gives a larger cell and "
                     "fewer cells in the fill height. This value is below the "
                     "15 to 30 bar of the cell size fit. TOAD reached 179 psi "
                     "(12.3 bar) last year.")
stiff = sheet.input("stiff", 0.20, "-", "Injector stiffness",
                    why="Team decision 2026-12-16: the injector drop is 20% of "
                        "the chamber pressure at the start of the burn. In a "
                        "blowdown the feed pressure falls faster than the "
                        "chamber pressure, so the drop shrinks during the burn. "
                        "Near the end the feed can fall below the chamber and "
                        "the detonation can die into a deflagration. The team "
                        "accepts this for a short burn if detonation is "
                        "confirmed first, with a fast pressure sensor or a "
                        "photodiode. Hot gas can also flow back into the holes.")

cstar = sheet.input("cstar", 1563.0, "m/s", "Characteristic velocity",
                    why="Team decision 2026-12-21: liquid basis, because the propellants "
                        "are injected as liquids. Cantera at phi = 1.3 and the design pressure "
                        "of 7.45 bar, 2-propanol and N2O as liquids, checked against CEA "
                        "(largest difference 0.025 % on 21 comparisons). It was 1568.3 at "
                        "12 bar, so the pressure matters by 0.3 %. The CEA gas basis at "
                        "7.5 bar is 1586.7 m/s, 1.5 % higher.",
                    source=CANTERA_ROCKET, quote="CSTAR, M/SEC               1563.0")
Ivac = sheet.input("Ivac", 1929.1, "m/s", "Vacuum impulse per mass, sonic exit",
                   why="Same Cantera run at an area ratio of 1, liquid basis, 7.45 bar. "
                       "It was 1936.7 at 12 bar. The CEA gas basis at 7.5 bar is "
                       "1957.6 m/s.",
                   source=CANTERA_ROCKET, quote="Ivac, M/SEC                1929.1")
p_a = sheet.input("p_a", 1.01325, "bar", "Air pressure at the test stand",
                  why="One standard atmosphere. The site can differ.")

D_CJ = sheet.input(
    "D_CJ", 2305.3, "m/s", "Ideal detonation speed",
    why="CEA at phi = 1.3, unburned gas at 230 K and 12 bar. The 230 K is our "
        "estimate of a feed below ambient temperature.",
    source=CEA,
    quote="DET VEL,M/SEC     2299.8   2302.7   2305.3")
k_D = sheet.input("k_D", 0.8, "-", "Wave speed factor",
                  why="Guess: a real engine has losses, so 0.8 of ideal. The "
                      "range is 0.80 to 0.95 in the bounds.",
                  bounds=(0.80, 0.95))

cell = sheet.input("cell", 0.3515, "mm", "Detonation cell size",
                   why="From rde_cell_size at 7.45 bar (run of 2026-12-18). The "
                       "model flags a warning: it is 75% below the Ng 2007 "
                       "value of 1.381 mm, so treat it as a lower bound. "
                       "Rerun it when P1 changes.")
f_liq = sheet.input(
    "f_liq", 2, "-", "Liquid fuel factor on the cell size",
    why="Team decision 2026-12-22. The cell size above is for premixed GAS. One test "
        "with liquid ethanol drops in O2 (Kadosh and Michaels 2022, Shock Waves "
        "32:231, not filed in sources/) measured cells about 2 times the gas estimate. "
        "1 is optimistic (no factor) and 3 is conservative.",
    trivial=False, bounds=(1, 3))
n_min = sheet.input("n_min", 2.4, "-", "Cells that the gap must hold",
                    why="The middle of the published rule (2.4 ± 1). PEGASUS "
                        "CC-001 says 2.5 to 3 (PDF page 323).",
                    source=EBNOTHER,
                    quote="Combustion chamber gap width: ∆min ≈ (2.4 ± 1) λ")
n_len = sheet.input("n_len", 24, "-", "Cells that the chamber length must hold",
                    why="The middle of the published rule (24 ± 10).",
                    source=EBNOTHER,
                    quote="Combustion chamber length: Lmin ≈ 2h ≈ (24 ± 10) λ")
w = sheet.input("w", 3.4, "mm", "Annulus gap",
                why="Team decision 2026-12-18: a gap of 3.4 mm, so that both the "
                    "N2O hole and the IPA hole fit across it and each gets its "
                    "own ring plenum in a two-plate injector. The throat "
                    "follows the annulus, so the chamber pressure falls. The "
                    "gap needs at least (2.4 ± 1) cells by the Bykovskii rule. "
                    "Other teams use 7.5 mm and more, and the team reads that "
                    "rule as a minimum with no maximum. A wider gap lowers the "
                    "cells in the fill height.")
margin_t = sheet.input("margin_t", 1.10, "-", "Annulus area over throat area",
                       why="Team decision: the throat must be smaller than the "
                           "annulus, so the exit chokes. A margin of 1.10 keeps "
                           "the throat 10% smaller. A larger margin gives a "
                           "larger engine for the same gap.")
D_i = sheet.input("D_i", 121.47, "mm", "Center body outer diameter",
                  why="Team decision 2026-12-16: the outer tube is a stock tube "
                      "bored to a 5.05 in inside diameter (128.27 mm). This is "
                      "that diameter minus two gaps of 3.4 mm. Boring only makes "
                      "the hole larger, so a 5.00 in stock tube leaves room for "
                      "its 25 thou tolerance. The gap and the throat datum off "
                      "this bore. Keep the two parts concentric with pilot fits "
                      "in the injector plate.")
L_c = sheet.input("L_c", 90, "mm", "Chamber length",
                  why="Team decision 2026-12-21: 90 mm (3.54 in), up from 2.95 in. "
                      "At 74.93 mm the m = 2 mode sat 3% from the wave push, inside "
                      "the 10% margin. A scan of the chamber length (a_s 1065.5 m/s, "
                      "wave factor 0.8) clears both m = 1 and m = 2 from 85 to 120 mm, "
                      "so 90 mm has margin on both sides. m = 1 resonates near 140 "
                      "to 145 mm, so do not go much longer. The window moves if the "
                      "sound speed or the wave factor changes. Reported bands are "
                      "25 to 75 mm for the length, so 90 mm is above them, and long "
                      "chambers may let old products disturb the next fill. A tube "
                      "cannot get longer but it can be cut shorter. Buy more than "
                      "90 mm plus the pilot seat in the plate.")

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
cell_liq = sheet.step(
    Equation("cell_liq = f_liq * cell", "Cell size with liquid fuel", TEAM),
    "cell_liq", "mm", "Cell size with liquid fuel",
    why="The gas cell times the liquid factor. All the cell rules use this.",
    key=True, f_liq=f_liq, cell=cell)
n_cells = sheet.step(CELLS, "n_cells", "-", "Cells across the gap",
                     why="The rule needs 2.4 or more.", key=True,
                     w=w, cell=cell_liq)
w_min = sheet.step(SMALLEST, "w_min", "mm", "Smallest gap",
                   why="From the cell rule.", n_min=n_min, cell=cell_liq)
w_spare = sheet.step(SPARE, "w_spare", "mm", "Spare gap",
                     why="Negative means that the gap fails the rule.",
                     w=w, w_min=w_min)
L_min = sheet.step(SHORTEST, "L_min", "mm", "Shortest chamber length",
                   why="From the cell rule.", n_len=n_len, cell=cell_liq)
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

sheet.section("Tube choice", "What chamber pressure does the 5.05 in tube give?")
A_t_target = sheet.step(THROAT_TARGET, "A_t_target", "m^2",
                        "Throat area that the tube allows",
                        why="The annulus area divided by the margin.",
                        A_ring=A_ring, margin_t=margin_t)
P1_need = sheet.step(P1_TUBE, "P1_need", "bar",
                     "Chamber pressure that the tube gives",
                     why="Thrust and the throat area fix the pressure. It uses "
                         "the CEA c* and Ivac from one pressure, so it is "
                         "approximate.", key=True,
                     F=F, cstar=cstar, A_t_target=A_t_target, p_a=p_a, Ivac=Ivac)
ok_tube = sheet.step(TUBE_OK, "ok_tube", "-", "P1 input matches the tube",
                     why="A hard rule: the P1 input is within 3% of the tube value.",
                     P1=P1, P1_need=P1_need)
sheet.check(ok_tube, "P1 input matches the tube", 1, within=0, unit="-",
            if_not="Type the P1_need value into the P1 input, or change the "
                   "tube or the margin.")
sheet.check(D_o, "Outer bore is 5.05 in", 128.27, within=0.01, unit="mm",
            if_not="The center body diameter and the gap no longer match the "
                   "5.05 in tube.")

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


# ================================================================ not verified

# Guesses and unread sources. Delete a line when the value is measured or sourced.
NOT_VERIFIED = {
    'stiff': 'Guess. Measure the pressure drop of the injector in a cold flow test.',
    'D_CJ': 'Run at an assumed 230 K feed. Rerun CEA at the real unburned gas temperature.',
    'k_D': 'Guess. Measure the wave speed in a hot fire.',
    'f_liq': 'One ethanol and O2 test, paper not in sources/. Measure the cell or find a test for our fuels.',
    'n_min': 'Published rule for other mixtures. Check the gap in a hot fire.',
    'n_len': 'Middle of a wide published band (24 +/- 10) for other mixtures.',
    'cell': 'Gas model at 295 K, 75 % below Ng 2007. Rerun at the injected temperature, then measure.',
}
for symbol, todo in NOT_VERIFIED.items():
    sheet.unverified(sheet.value(symbol), todo)

sheet.results(Isp, mdot, mdot_fuel, mdot_ox, P_feed, D, n_cells, D_o, t_exit, V_ch)
sheet.show()
