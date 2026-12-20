"""Preliminary fuel trade: ethanol or methanol, burned with N2O.

Gas-side numbers only. The droplet size of each fuel is not here yet: the trade
page holds a placeholder for it.
Run, from the showwork folder:  python3 run.py rde/rde_fuel_trade
"""
from showwork import Equation, Sheet, Source

sheet = Sheet(
    "Fuel trade: ethanol or methanol with N2O",
    "O/F, molar mass, and ideal performance of each fuel with N2O at one phi.")

# ================================================================ sources

ISP_DEF = Source(
    "Definition of specific impulse",
    "Thrust = mass flow x Isp x standard gravity. No specific book cited.")
TEAM = Source(
    "Team relation",
    "Stoichiometry that the team wrote down. No specific book cited.")
NIST_N2O = Source(
    "NIST WebBook", "NIST Chemistry WebBook, Nitrous oxide.",
    url="https://webbook.nist.gov/cgi/cbook.cgi?ID=C10024972")
NIST_ETOH = Source(
    "NIST WebBook", "NIST Chemistry WebBook, Ethanol.",
    url="https://webbook.nist.gov/cgi/cbook.cgi?ID=C64175")
NIST_MEOH = Source(
    "NIST WebBook", "NIST Chemistry WebBook, Methanol.",
    url="https://webbook.nist.gov/cgi/cbook.cgi?ID=C67561")
CODATA = Source(
    "NIST CODATA", "2022 CODATA value, standard acceleration of gravity.",
    url="https://physics.nist.gov/cgi-bin/cuu/Value?gn")
CEA_ROCKET = Source(
    "NASA CEARUN, rocket run",
    "NASA Glenn CEA2, rocket run of 14 Dec 2026. 2-propanol at 293 K and N2O, "
    "phi = 1.3, chamber 12 bar, equilibrium.",
    file="sources/cea_rocket_2026-12-14.out")
RUN = Source(
    "Our Cantera rocket run",
    "Cantera 3.2 equilibrium rocket with NASA gas thermo, run of 20 Dec 2026 "
    "(scripts/rde/_rocket_run.py). Sonic exit, infinite-area chamber, 12 bar, "
    "phi = 1.3, fuel as a gas species at 293 K. Not CEA itself.",
    file="sources/cantera_rocket_2026-12-20.out")

# ================================================================ equations

OF_MASS = Equation(
    "OF = n_ox * M_ox / (phi * M_fuel)", "Oxidizer to fuel mass ratio", TEAM,
    assumes=["Fuel + n_ox N2O -> N2, CO2, H2O at phi = 1",
             "phi multiplies the moles of fuel for the same moles of N2O"])
FUEL_SHARE = Equation(
    "x_fuel = 1 / (1 + OF)", "Fuel share of the propellant mass", TEAM)
ISP_EXIT = Equation(
    "Isp = (Ivac - p_a * cstar / P1) / g0",
    "Specific impulse with a sonic exit at sea level", ISP_DEF,
    assumes=["The exit is a sonic throat with no nozzle after it",
             "Throat area = mdot * cstar / P1, so mdot drops out",
             "An ideal flame, not a real detonation"])

# ================================================================ inputs

phi = sheet.input("phi", 1.3, "-", "Equivalence ratio",
                  why="The same phi as the isopropanol design. Both fuels run "
                      "at one phi so that the trade compares fuels only.")
P1 = sheet.input("P1", 12, "bar", "Chamber pressure of the runs",
                 why="The pressure of the CEA and Cantera runs. The design "
                     "chamber is about 7.45 bar, so absolute Isp is a "
                     "little high. The difference between fuels is the point.")
p_a = sheet.input("p_a", 1.01325, "bar", "Air pressure at the test stand",
                  why="One standard atmosphere.")
g0 = sheet.input("g0", 9.80665, "m/s^2", "Standard gravity",
                 why="Exact constant.", source=CODATA, quote="9.806 65 m s-2")
M_ox = sheet.input("M_ox", 44.0128, "g/mol", "Molar mass of N2O",
                   why="Molecular property.", source=NIST_N2O)
M_eth = sheet.input("M_eth", 46.0684, "g/mol", "Molar mass of ethanol",
                    why="Molecular property.", source=NIST_ETOH,
                    quote="Molecular weight: 46.0684")
M_met = sheet.input("M_met", 32.0419, "g/mol", "Molar mass of methanol",
                    why="Molecular property.", source=NIST_MEOH,
                    quote="Molecular weight: 32.0419")
n_eth = sheet.input("n_eth", 6, "-", "Moles of N2O for 1 mole of ethanol at phi = 1",
                    why="Atom balance: C2H6O + 6 N2O gives 6 N2 + 2 CO2 + 3 H2O.",
                    trivial=True)
n_met = sheet.input("n_met", 3, "-", "Moles of N2O for 1 mole of methanol at phi = 1",
                    why="Atom balance: CH4O + 3 N2O gives 3 N2 + CO2 + 2 H2O.",
                    trivial=True)

# The Cantera values. "team basis" repeats the N2O enthalpy of the 14 Dec CEA
# run (0). "real basis" uses the enthalpy of N2O gas at 293 K.
BASIS_TEAM = ("Same basis as the 14 Dec CEA run, where CEA gave N2O an "
              "enthalpy of 0.")
BASIS_REAL = ("N2O with the enthalpy of its gas species at 293 K "
              "(+81.4 kJ/mol). The fuel is also a gas species, so the "
              "heats of vaporization are not taken off. An upper bound.")


def run_value(symbol, value, unit, label, line, why):
    return sheet.input(symbol, value, unit, label, why=why, source=RUN, quote=line)


cs_eth_t = run_value("cstar_eth_team", 1415.0, "m/s", "Ethanol c*, team basis",
                     "ETHANOL CEA14 CSTAR, M/SEC 1415.0", BASIS_TEAM)
iv_eth_t = run_value("Ivac_eth_team", 1758.6, "m/s", "Ethanol Ivac, team basis",
                     "ETHANOL CEA14 Ivac, M/SEC 1758.6", BASIS_TEAM)
cs_met_t = run_value("cstar_met_team", 1419.9, "m/s", "Methanol c*, team basis",
                     "METHANOL CEA14 CSTAR, M/SEC 1419.9", BASIS_TEAM)
iv_met_t = run_value("Ivac_met_team", 1764.3, "m/s", "Methanol Ivac, team basis",
                     "METHANOL CEA14 Ivac, M/SEC 1764.3", BASIS_TEAM)
cs_eth_r = run_value("cstar_eth_real", 1592.4, "m/s", "Ethanol c*, real N2O enthalpy",
                     "ETHANOL REAL CSTAR, M/SEC 1592.4", BASIS_REAL)
iv_eth_r = run_value("Ivac_eth_real", 1965.4, "m/s", "Ethanol Ivac, real N2O enthalpy",
                     "ETHANOL REAL Ivac, M/SEC 1965.4", BASIS_REAL)
cs_met_r = run_value("cstar_met_real", 1588.7, "m/s", "Methanol c*, real N2O enthalpy",
                     "METHANOL REAL CSTAR, M/SEC 1588.7", BASIS_REAL)
iv_met_r = run_value("Ivac_met_real", 1961.0, "m/s", "Methanol Ivac, real N2O enthalpy",
                     "METHANOL REAL Ivac, M/SEC 1961.0", BASIS_REAL)
cs_ipa_t = run_value("cstar_ipa_team", 1411.7, "m/s", "Isopropanol c*, our Cantera run",
                     "ISOPROPANOL CEA14 CSTAR, M/SEC 1411.7",
                     BASIS_TEAM + " Kept to check our run against CEA.")

# ================================================================ steps

sheet.section("Check of our run", "Does our Cantera run match the CEA run for isopropanol?")
sheet.check(cs_ipa_t, "Our c* matches CEA for isopropanol", 1411.5, within=0.002,
            unit="m/s", source=CEA_ROCKET,
            quote="CSTAR, M/SEC               1411.5",
            if_not="Our Cantera run and CEA disagree, so the fuel numbers "
                   "below are not comparable with the CEA numbers.")

sheet.section("Mixture", "How much of each is fuel, and how much is N2O?")
OF_eth = sheet.step(OF_MASS, "OF_eth", "-", "Ethanol O/F mass ratio",
                    why="N2O mass for each kg of ethanol.", key=True,
                    n_ox=n_eth, M_ox=M_ox, phi=phi, M_fuel=M_eth)
OF_met = sheet.step(OF_MASS, "OF_met", "-", "Methanol O/F mass ratio",
                    why="N2O mass for each kg of methanol.", key=True,
                    n_ox=n_met, M_ox=M_ox, phi=phi, M_fuel=M_met)
x_eth = sheet.step(FUEL_SHARE, "x_eth", "-", "Ethanol share of the mass",
                   why="A smaller share means a smaller fuel tank.",
                   OF=OF_eth)
x_met = sheet.step(FUEL_SHARE, "x_met", "-", "Methanol share of the mass",
                   why="A smaller share means a smaller fuel tank.",
                   OF=OF_met)

sheet.section("Ideal performance", "How much thrust does each kg/s give?")
Isp_eth_t = sheet.step(ISP_EXIT, "Isp_eth_team", "s", "Ethanol Isp, team basis",
                       why="Ideal Isp at sea level with a sonic exit.", key=True,
                       Ivac=iv_eth_t, p_a=p_a, cstar=cs_eth_t, P1=P1, g0=g0)
Isp_met_t = sheet.step(ISP_EXIT, "Isp_met_team", "s", "Methanol Isp, team basis",
                       why="Ideal Isp at sea level with a sonic exit.", key=True,
                       Ivac=iv_met_t, p_a=p_a, cstar=cs_met_t, P1=P1, g0=g0)
Isp_eth_r = sheet.step(ISP_EXIT, "Isp_eth_real", "s", "Ethanol Isp, real N2O enthalpy",
                       why="Same, with the N2O enthalpy at its real value.",
                       key=True, Ivac=iv_eth_r, p_a=p_a, cstar=cs_eth_r, P1=P1, g0=g0)
Isp_met_r = sheet.step(ISP_EXIT, "Isp_met_real", "s", "Methanol Isp, real N2O enthalpy",
                       why="Same, with the N2O enthalpy at its real value.",
                       key=True, Ivac=iv_met_r, p_a=p_a, cstar=cs_met_r, P1=P1, g0=g0)

sheet.results(OF_eth, OF_met, Isp_eth_t, Isp_met_t, Isp_eth_r, Isp_met_r)
sheet.show()
