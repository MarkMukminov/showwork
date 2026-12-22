"""Preliminary fuel trade: ethanol, methanol, or isopropanol, burned with N2O.

Gas-side numbers only. Both fuels and the N2O are gases in the CEA runs, and we
assume that the liquid case scales the same way. The droplet size, the cell
size, and the surface tension are not here yet: the trade page holds
placeholders for them.
Run, from the showwork folder:  python3 run.py rde/rde_fuel_trade
"""
from showwork import Equation, Sheet, Source

sheet = Sheet(
    "Fuel trade: ethanol or methanol with N2O",
    "O/F, molar mass, and ideal performance of each fuel with N2O at one phi.")
sheet.require_sources()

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
NIST_IPA = Source(
    "NIST WebBook", "NIST Chemistry WebBook, Isopropyl Alcohol.",
    url="https://webbook.nist.gov/cgi/cbook.cgi?ID=C67630")
CODATA = Source(
    "NIST CODATA", "2022 CODATA value, standard acceleration of gravity.",
    url="https://physics.nist.gov/cgi-bin/cuu/Value?gn")
CEA_ETOH = Source(
    "NASA CEARUN, rocket run, ethanol",
    "NASA Glenn CEA2, rocket run of 20 Dec 2026. Ethanol and N2O at 290 K, "
    "both as gases (CEARUN ignored the liquid enthalpies that we typed), "
    "equilibrium. Values are from the block of 12 bar and phi = 1.3, the first "
    "'Pin = 174.0 PSIA' in the file.",
    file="sources/cea_rocket_ethanol_gas_2026-12-20.out")
CEA_MEOH = Source(
    "NASA CEARUN, rocket run, methanol",
    "NASA Glenn CEA2, rocket run of 20 Dec 2026. Methanol and N2O at 290 K, "
    "both as gases (CEARUN ignored the liquid enthalpies that we typed), "
    "equilibrium. Values are from the block of 12 bar and phi = 1.3, the first "
    "'Pin = 174.0 PSIA' in the file.",
    file="sources/cea_rocket_methanol_gas_2026-12-20.out")

CEA_IPA = Source(
    "NASA CEARUN, rocket run, isopropanol",
    "NASA Glenn CEA2, rocket run of 20 Dec 2026. 2-propanol and N2O at 290 K, "
    "both as gases, equilibrium. Values are from the first 'Pin = 174.0 PSIA' "
    "block: 12 bar, phi = 1.3.",
    file="sources/cea_rocket_ipa_gas_2026-12-20.out")
DET_IPA = Source(
    "NASA CEARUN, detonation run, isopropanol",
    "NASA Glenn CEA2, Chapman-Jouguet detonation run of 20 Dec 2026. "
    "2-propanol and N2O as gases, unburned gas at 290 K and 12 bar, phi = 1.3.",
    file="sources/cea_detonation_ipa_gas_2026-12-20.out")
LIQ_ETOH = Source(
    "NASA CEARUN, rocket run, liquid ethanol",
    "NASA Glenn CEA2, rocket run of 20 Dec 2026. Liquid ethanol C2H5OH(L) at "
    "290 K (energy -278,412 kJ/kmol) and N2O as a gas at 290 K, equilibrium. "
    "Values are from the first 'Pin = 174.0 PSIA' block with equilibrium: 12 bar, "
    "phi = 1.3. The N2O is still a gas, so its heat of vaporization is not taken off.",
    file="sources/cea_rocket_ethanol_liquid_2026-12-20.out")
LIQ_MEOH = Source(
    "NASA CEARUN, rocket run, liquid methanol",
    "NASA Glenn CEA2, rocket run of 20 Dec 2026. Liquid methanol CH3OH(L) at "
    "290 K (energy -239,565 kJ/kmol) and N2O as a gas at 290 K, equilibrium. "
    "Values are from the first 'Pin = 174.0 PSIA' block: 12 bar, phi = 1.3. The "
    "N2O is still a gas, so its heat of vaporization is not taken off.",
    file="sources/cea_rocket_methanol_liquid_2026-12-20.out")
RUN = Source(
    "Our Cantera rocket run",
    "Cantera 3.2 equilibrium rocket with NASA gas thermo, run of 20 Dec 2026 "
    "(scripts/rde/_rocket_run.py), at 12 bar, phi = 1.3, reactants at 290 K. The "
    "liquid fuel enthalpy is the CEA liquid-run value. For liquid N2O the "
    "heat of vaporization of 7.50 kJ/mol is taken off the gas enthalpy, "
    "because CEARUN does not accept a liquid N2O. Not CEA itself: the same code "
    "with a gas N2O reproduces the CEA liquid-fuel runs to within 0.03%.",
    file="sources/cantera_rocket_liquid_2026-12-20.out")
DET_ETOH = Source(
    "NASA CEARUN, detonation run, ethanol",
    "NASA Glenn CEA2, Chapman-Jouguet detonation run of 20 Dec 2026. Ethanol "
    "and N2O as gases, unburned gas at 290 K and 12 bar, phi = 1.3.",
    file="sources/cea_detonation_ethanol_gas_2026-12-20.out")
DET_MEOH = Source(
    "NASA CEARUN, detonation run, methanol",
    "NASA Glenn CEA2, Chapman-Jouguet detonation run of 20 Dec 2026. Methanol "
    "and N2O as gases, unburned gas at 290 K and 12 bar, phi = 1.3.",
    file="sources/cea_detonation_methanol_gas_2026-12-20.out")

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
             "An ideal flame, not a real detonation",
             "In the gas rows, fuel and N2O are gases. In the liquid rows only "
             "the fuel is a liquid (N2O is still a gas)"])

# ================================================================ inputs

phi = sheet.input("phi", 1.3, "-", "Equivalence ratio",
                  why="The same phi as the isopropanol design. Both fuels run "
                      "at one phi so that the trade compares fuels only.")
P1 = sheet.input("P1", 12, "bar", "Chamber pressure of the runs",
                 why="The pressure of the CEA runs. The design chamber is "
                     "about 7.45 bar, so absolute Isp is a little high. The "
                     "difference between fuels is the point.")
p_a = sheet.input("p_a", 1.01325, "bar", "Air pressure at the test stand",
                  why="One standard atmosphere.")
g0 = sheet.input("g0", 9.80665, "m/s^2", "Standard gravity",
                 why="Exact constant.", source=CODATA, quote="9.806 65 m s-2")
M_ox = sheet.input("M_ox", 44.0128, "g/mol", "Molar mass of N2O",
                   why="Molecular property.", source=NIST_N2O,
                   quote="Molecular weight: 44.0128")
M_eth = sheet.input("M_eth", 46.0684, "g/mol", "Molar mass of ethanol",
                    why="Molecular property.", source=NIST_ETOH,
                    quote="Molecular weight: 46.0684")
M_met = sheet.input("M_met", 32.0419, "g/mol", "Molar mass of methanol",
                    why="Molecular property.", source=NIST_MEOH,
                    quote="Molecular weight: 32.0419")
M_ipa = sheet.input("M_ipa", 60.0950, "g/mol", "Molar mass of isopropanol",
                    why="Molecular property.", source=NIST_IPA,
                    quote="Molecular weight: 60.0950")
n_ipa = sheet.input("n_ipa", 9, "-", "Moles of N2O for 1 mole of isopropanol at phi = 1",
                    why="Atom balance: C3H8O + 9 N2O gives 9 N2 + 3 CO2 + 4 H2O.",
                    trivial=True)
n_eth = sheet.input("n_eth", 6, "-", "Moles of N2O for 1 mole of ethanol at phi = 1",
                    why="Atom balance: C2H6O + 6 N2O gives 6 N2 + 2 CO2 + 3 H2O.",
                    trivial=True)
n_met = sheet.input("n_met", 3, "-", "Moles of N2O for 1 mole of methanol at phi = 1",
                    why="Atom balance: CH4O + 3 N2O gives 3 N2 + CO2 + 2 H2O.",
                    trivial=True)

cs_eth = sheet.input("cstar_eth", 1592.4, "m/s", "Ethanol c*",
                     why="CEA, 12 bar, phi = 1.3, gas basis. The same line "
                         "also appears at other pressures, because c* hardly "
                         "changes with pressure.",
                     source=CEA_ETOH, quote="CSTAR, M/SEC               1592.4")
iv_eth = sheet.input("Ivac_eth", 1965.4, "m/s", "Ethanol Ivac",
                     why="CEA, 12 bar, phi = 1.3, gas basis.",
                     source=CEA_ETOH, quote="Ivac, M/SEC                1965.4")
cs_met = sheet.input("cstar_met", 1588.7, "m/s", "Methanol c*",
                     why="CEA, 12 bar, phi = 1.3, gas basis.",
                     source=CEA_MEOH, quote="CSTAR, M/SEC               1588.7")
iv_met = sheet.input("Ivac_met", 1961.0, "m/s", "Methanol Ivac",
                     why="CEA, 12 bar, phi = 1.3, gas basis.",
                     source=CEA_MEOH, quote="Ivac, M/SEC                1961.0")

csl_eth = sheet.input("cstar_eth_liq", 1577.0, "m/s", "Ethanol c*, liquid fuel",
                      why="CEA, 12 bar, phi = 1.3, fuel as a liquid, N2O as a gas.",
                      source=LIQ_ETOH, quote="CSTAR, M/SEC               1577.0")
ivl_eth = sheet.input("Ivac_eth_liq", 1947.0, "m/s", "Ethanol Ivac, liquid fuel",
                      why="CEA, 12 bar, phi = 1.3, fuel as a liquid, N2O as a gas.",
                      source=LIQ_ETOH, quote="Ivac, M/SEC                1947.0")
csl_met = sheet.input("cstar_met_liq", 1561.4, "m/s", "Methanol c*, liquid fuel",
                      why="CEA, 12 bar, phi = 1.3, fuel as a liquid, N2O as a gas.",
                      source=LIQ_MEOH, quote="CSTAR, M/SEC               1561.4")
ivl_met = sheet.input("Ivac_met_liq", 1928.8, "m/s", "Methanol Ivac, liquid fuel",
                      why="CEA, 12 bar, phi = 1.3, fuel as a liquid, N2O as a gas.",
                      source=LIQ_MEOH, quote="Ivac, M/SEC                1928.8")

# Our Cantera run with the N2O heat of vaporization, and its check against CEA.
ck_eth = sheet.input("cstar_eth_chk", 1576.6, "m/s", "Ethanol c*, our run, N2O as gas",
                     why="Our Cantera run in the CEA liquid-ethanol case, to check it.",
                     source=RUN, quote="ETHANOL CHECK CSTAR, M/SEC 1576.6")
ck_met = sheet.input("cstar_met_chk", 1561.1, "m/s", "Methanol c*, our run, N2O as gas",
                     why="Our Cantera run in the CEA liquid-methanol case, to check it.",
                     source=RUN, quote="METHANOL CHECK CSTAR, M/SEC 1561.1")
csc_eth = sheet.input("cstar_eth_cor", 1563.5, "m/s", "Ethanol c*, liquid fuel and N2O",
                      why="Our Cantera run, N2O heat of vaporization taken off.",
                      source=RUN, quote="ETHANOL CORRECTED CSTAR, M/SEC 1563.5")
ivc_eth = sheet.input("Ivac_eth_cor", 1931.0, "m/s", "Ethanol Ivac, liquid fuel and N2O",
                      why="Our Cantera run, N2O heat of vaporization taken off.",
                      source=RUN, quote="ETHANOL CORRECTED Ivac, M/SEC 1931.0")
csc_met = sheet.input("cstar_met_cor", 1547.8, "m/s", "Methanol c*, liquid fuel and N2O",
                      why="Our Cantera run, N2O heat of vaporization taken off.",
                      source=RUN, quote="METHANOL CORRECTED CSTAR, M/SEC 1547.8")
ivc_met = sheet.input("Ivac_met_cor", 1912.8, "m/s", "Methanol Ivac, liquid fuel and N2O",
                      why="Our Cantera run, N2O heat of vaporization taken off.",
                      source=RUN, quote="METHANOL CORRECTED Ivac, M/SEC 1912.8")
sheet.check(ck_eth, "Our run matches CEA, liquid ethanol", 1577.0, within=0.002,
            unit="m/s", source=LIQ_ETOH, quote="CSTAR, M/SEC               1577.0",
            if_not="Our Cantera run no longer matches CEA, so the liquid N2O "
                   "rows cannot be trusted.")
sheet.check(ck_met, "Our run matches CEA, liquid methanol", 1561.4, within=0.002,
            unit="m/s", source=LIQ_MEOH, quote="CSTAR, M/SEC               1561.4",
            if_not="Our Cantera run no longer matches CEA, so the liquid N2O "
                   "rows cannot be trusted.")

cs_ipa = sheet.input("cstar_ipa", 1593.0, "m/s", "Isopropanol c*",
                     why="CEA, 12 bar, phi = 1.3, gas basis.",
                     source=CEA_IPA, quote="CSTAR, M/SEC               1593.0")
iv_ipa = sheet.input("Ivac_ipa", 1966.1, "m/s", "Isopropanol Ivac",
                     why="CEA, 12 bar, phi = 1.3, gas basis.",
                     source=CEA_IPA, quote="Ivac, M/SEC                1966.1")
csc_ipa = sheet.input("cstar_ipa_cor", 1568.3, "m/s", "Isopropanol c*, liquid fuel and N2O",
                      why="Our Cantera run. CEA has no liquid isopropanol, so this "
                          "one is NOT checked against CEA. The fuel heat of "
                          "vaporization (46.0 kJ/mol) is from the NIST fit.",
                      source=RUN, quote="ISOPROPANOL CORRECTED CSTAR, M/SEC 1568.3")
ivc_ipa = sheet.input("Ivac_ipa_cor", 1936.7, "m/s", "Isopropanol Ivac, liquid fuel and N2O",
                      why="Our Cantera run. CEA has no liquid isopropanol, so this "
                          "one is NOT checked against CEA.",
                      source=RUN, quote="ISOPROPANOL CORRECTED Ivac, M/SEC 1936.7")
D_ipa = sheet.input("D_CJ_ipa", 2299.4, "m/s", "Isopropanol ideal detonation speed",
                    why="CEA, unburned gas at 290 K and 12 bar, phi = 1.3. The "
                        "fourth value of the row, 12.0 bar.",
                    source=DET_IPA,
                    quote="DET VEL,M/SEC     2295.2   2296.7   2298.0   2299.4")

D_eth = sheet.input("D_CJ_eth", 2292.6, "m/s", "Ethanol ideal detonation speed",
                    why="CEA, unburned gas at 290 K and 12 bar, phi = 1.3. The "
                        "fourth value of the row, 12.0 bar.",
                    source=DET_ETOH,
                    quote="DET VEL,M/SEC     2288.5   2289.9   2291.3   2292.6")
D_met = sheet.input("D_CJ_met", 2273.2, "m/s", "Methanol ideal detonation speed",
                    why="CEA, unburned gas at 290 K and 12 bar, phi = 1.3. The "
                        "fourth value of the row, 12.0 bar.",
                    source=DET_MEOH,
                    quote="DET VEL,M/SEC     2269.4   2270.7   2272.0   2273.2")

# ================================================================ steps

sheet.section("Mixture", "How much of each is fuel, and how much is N2O?")
OF_eth = sheet.step(OF_MASS, "OF_eth", "-", "Ethanol O/F mass ratio",
                    why="N2O mass for each kg of ethanol.", key=True,
                    n_ox=n_eth, M_ox=M_ox, phi=phi, M_fuel=M_eth)
sheet.check(OF_eth, "Same ratio as the CEA run, ethanol", 4.40944, within=0.001,
            unit="-", source=CEA_ETOH, quote="O/F=    4.40944",
            if_not="The hand ratio and CEA use different mixtures.")
OF_met = sheet.step(OF_MASS, "OF_met", "-", "Methanol O/F mass ratio",
                    why="N2O mass for each kg of methanol.", key=True,
                    n_ox=n_met, M_ox=M_ox, phi=phi, M_fuel=M_met)
sheet.check(OF_met, "Same ratio as the CEA run, methanol", 3.16985, within=0.001,
            unit="-", source=CEA_MEOH, quote="O/F=    3.16985",
            if_not="The hand ratio and CEA use different mixtures.")
OF_ipa = sheet.step(OF_MASS, "OF_ipa", "-", "Isopropanol O/F mass ratio",
                    why="N2O mass for each kg of isopropanol.", key=True,
                    n_ox=n_ipa, M_ox=M_ox, phi=phi, M_fuel=M_ipa)
sheet.check(OF_ipa, "Same ratio as the CEA run, isopropanol", 5.07037, within=0.001,
            unit="-", source=CEA_IPA, quote="O/F=    5.07037",
            if_not="The hand ratio and CEA use different mixtures.")
x_ipa = sheet.step(FUEL_SHARE, "x_ipa", "-", "Isopropanol share of the mass",
                   why="A smaller share means a smaller fuel tank.", OF=OF_ipa)
x_eth = sheet.step(FUEL_SHARE, "x_eth", "-", "Ethanol share of the mass",
                   why="A smaller share means a smaller fuel tank.", OF=OF_eth)
x_met = sheet.step(FUEL_SHARE, "x_met", "-", "Methanol share of the mass",
                   why="A smaller share means a smaller fuel tank.", OF=OF_met)

sheet.section("Ideal performance", "How much thrust does each kg/s give?")
Isp_eth = sheet.step(ISP_EXIT, "Isp_eth", "s", "Ethanol Isp",
                     why="Ideal Isp at sea level with a sonic exit.", key=True,
                     Ivac=iv_eth, p_a=p_a, cstar=cs_eth, P1=P1, g0=g0)
Isp_met = sheet.step(ISP_EXIT, "Isp_met", "s", "Methanol Isp",
                     why="Ideal Isp at sea level with a sonic exit.", key=True,
                     Ivac=iv_met, p_a=p_a, cstar=cs_met, P1=P1, g0=g0)

Isp_eth_l = sheet.step(ISP_EXIT, "Isp_eth_liq", "s", "Ethanol Isp, liquid fuel",
                       why="Ideal Isp with the fuel as a liquid.", key=True,
                       Ivac=ivl_eth, p_a=p_a, cstar=csl_eth, P1=P1, g0=g0)
Isp_met_l = sheet.step(ISP_EXIT, "Isp_met_liq", "s", "Methanol Isp, liquid fuel",
                       why="Ideal Isp with the fuel as a liquid.", key=True,
                       Ivac=ivl_met, p_a=p_a, cstar=csl_met, P1=P1, g0=g0)

Isp_eth_c = sheet.step(ISP_EXIT, "Isp_eth_cor", "s", "Ethanol Isp, liquid fuel and N2O",
                       why="Our run, checked against CEA where CEA can run.",
                       key=True, Ivac=ivc_eth, p_a=p_a, cstar=csc_eth, P1=P1, g0=g0)
Isp_met_c = sheet.step(ISP_EXIT, "Isp_met_cor", "s", "Methanol Isp, liquid fuel and N2O",
                       why="Our run, checked against CEA where CEA can run.",
                       key=True, Ivac=ivc_met, p_a=p_a, cstar=csc_met, P1=P1, g0=g0)

Isp_ipa = sheet.step(ISP_EXIT, "Isp_ipa", "s", "Isopropanol Isp",
                     why="Ideal Isp at sea level with a sonic exit.", key=True,
                     Ivac=iv_ipa, p_a=p_a, cstar=cs_ipa, P1=P1, g0=g0)
Isp_ipa_c = sheet.step(ISP_EXIT, "Isp_ipa_cor", "s", "Isopropanol Isp, liquid fuel and N2O",
                       why="Our run, not checked against CEA (no liquid isopropanol).",
                       key=True, Ivac=ivc_ipa, p_a=p_a, cstar=csc_ipa, P1=P1, g0=g0)


# ================================================================ not verified

# Guesses and unread sources. Delete a line when the value is measured or sourced.
NOT_VERIFIED = {
    'cstar_ipa_cor': 'CEA has no liquid isopropanol, so no CEA run checks this case.',
    'Ivac_ipa_cor': 'CEA has no liquid isopropanol, so no CEA run checks this case.',
}
for symbol, todo in NOT_VERIFIED.items():
    sheet.unverified(sheet.value(symbol), todo)

sheet.results(OF_eth, OF_met, Isp_eth, Isp_met, Isp_eth_l, Isp_met_l, Isp_eth_c, Isp_met_c, D_eth, D_met,
              OF_ipa, Isp_ipa, Isp_ipa_c, D_ipa)
sheet.show()
