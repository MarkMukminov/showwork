"""Size the combustion chamber of a rotating detonation engine (RDE).

Run, from the showwork folder:  python3 run.py rde/rde_chamber

Read this file from top to bottom: sources, equations, inputs, steps, checks.
"""
from showwork import Equation, Sheet, Source

sheet = Sheet(
    "Combustion chamber sizing",
    "The smallest chamber that can hold one detonation wave. "
    "Hydrogen and air at room conditions.")

# ================================================================ sources

TEAM = Source(
    "Team design note",
    "Team design document. It cites these equations as [42] and [43]. "
    "Add the two full citations here.")
DOEKHIE = Source(
    "Doekhie et al. (DLR)",
    "S. Doekhie, E. Dumont, A. Cervone, R. Noomen. A computer-based tool for "
    "preliminary design and performance assessment of Continuous Detonation "
    "Wave Engines. 5th EUCASS conference.",
    url="https://elib.dlr.de/82805/1/Doekhie_et_al._-_A_computer-based_tool_for_preliminary_design_and_performance_assessment_of_Continuous_Detonation_Wave_Engines.pdf",
    original="Bykovskii, Zhdan, Vedernikov. Continuous Spin Detonations. "
             "J. Propulsion and Power 22(6), 2006.")
LU = Source(
    "Lu et al. 2011",
    "F. K. Lu, E. M. Braun, L. Massa, D. R. Wilson. Rotating Detonation Wave "
    "Propulsion: Experimental Challenges, Modeling, and Engine Concepts. "
    "AIAA 2011-6043.",
    url="https://arc.uta.edu/publications/cp_files/AIAA%202011-6043%20Rotating%20detonation%20wave%20propulsion%20experimental%20challenges,%20modeling,%20and%20engine%20concepts%20(invited).pdf")
SANDIA = Source(
    "Sandia report NUREG/CR-5525",
    "D. W. Stamps, W. B. Benedick, S. R. Tieszen. Hydrogen-Air-Diluent "
    "Detonation Study for Nuclear Reactor Safety Analyses. NUREG/CR-5525.",
    url="https://www.nrc.gov/docs/ML0717/ML071700388.pdf")
ZUNIGA = Source(
    "Zuniga 2018 (NASA CEA run)",
    "S. Zuniga. Investigation of Detonation Theory and the Continuously "
    "Rotating Detonation Engine. MS project, San José State University, 2018.",
    url="https://www.sjsu.edu/ae/docs/project-thesis/Samuel.Zuniga-S18.pdf")
NIST = Source(
    "NIST Chemistry WebBook",
    "NIST Chemistry WebBook, Standard Reference Database 69.",
    url="https://webbook.nist.gov/chemistry/")
BASICS = Source(
    "Textbook relation",
    "General chemistry and ideal gas relations. No specific book cited.")

# ================================================================ equations

SPECIES_MASS = Equation(
    "m = n * W", "Mass of one gas = moles × molar mass", BASICS)
TOTAL_MASS = Equation(
    "m_mix = m_1 + m_2 + m_3", "Total mass of the mixture", BASICS)
MIX_MOLAR_MASS = Equation(
    "W_mix = m_mix / (n_1 + n_2 + n_3)", "Molar mass of the mixture", BASICS)
HEAT_PER_MASS = Equation(
    "Q = n_fuel * dH / m_mix", "Heat released per kilogram of mixture", BASICS,
    assumes=["All the hydrogen burns to water vapor",
             "No water splits apart at high temperature"])
GAS_CONSTANT = Equation(
    "R_s = R / W", "Gas constant of this mixture", TEAM,
    note="The team note labels R_s in kg/mol. That label is wrong. "
         "kg/mol is the unit of molar mass. The unit of R_s is J/(kg·K).")
SOUND_SPEED = Equation(
    "a = sqrt(gamma * R_s * T)", "Speed of sound in an ideal gas", TEAM,
    where="ref. [43]",
    quote="The sound speed of reactants and the Mach Number of D_CJ can be "
          "found with the following equation",
    assumes=["Ideal gas"])
CJ_SPEED = Equation(
    "D_CJ = sqrt(2 * (gamma**2 - 1) * Q)",
    "Chapman-Jouguet wave speed, strong-shock approximation", TEAM,
    where="ref. [42]",
    quote="For a strong-shock the following approximation can be used to "
          "calculate the detonation velocity at CJ",
    assumes=["The wave is much faster than sound in the fresh gas",
             "One constant γ for the fresh gas and the burned gas",
             "Heat capacity does not change with temperature"])
MACH = Equation(
    "Ma = D / a", "Mach number of the wave", TEAM, where="ref. [43]",
    note="The team note uses M for the Mach number and also for molar mass. "
         "This page uses Ma and W.")
FILL_HEIGHT = Equation(
    "h = 12 * lam", "Smallest height of fresh gas that keeps the wave alive",
    DOEKHIE, where="page 4",
    quote="the critical fresh mixture layer height for detonation is "
          "h* = (12 ± 5)a",
    assumes=["Measured fit, with a spread of 7 to 17 cell sizes"],
    note="The paper writes a for the cell size. This page writes λ.")
GAP = Equation(
    "Delta = 0.2 * h", "Smallest gap between the two walls", DOEKHIE,
    where="page 4",
    quote="The minimum distance between the annular walls is given by Δ ≥ 0.2h")
LENGTH = Equation(
    "L = 2 * h", "Smallest chamber length", DOEKHIE, where="page 4",
    quote="The minimum and optimum length of the chamber are obtained from "
          "the empirical relations Lmin = 2h and Lopt ≥ 2Lmin.")
DIAMETER = Equation(
    "d_c = n * K * h / pi", "Smallest diameter that fits n waves", DOEKHIE,
    where="page 4, solved for the diameter",
    quote="geometric parameter K = l/h =(πdc)/(nh). It is roughly constant for "
          "all annular cylindrical chambers, and has a value of 7 ± 2 in case "
          "of a gaseous oxidizer")
WAVE_SPACING = Equation(
    "l = pi * d_c / n", "Distance between waves around the ring", DOEKHIE,
    where="page 4",
    quote="The length of the period of the flow field in x-direction is "
          "l = (πdc)/n")
FREQUENCY = Equation(
    "f = D / l", "How often a wave passes one point", DOEKHIE, where="page 4",
    quote="the detonation frequency f = D/l")
IDEAL_GAS = Equation(
    "rho = p / (R_s * T)", "Ideal gas density", BASICS, assumes=["Ideal gas"])
MASS_FLOW = Equation(
    "mdot = rho * pi * d * Delta * h * f", "Propellant mass flow", LU,
    where="page 11, equation 2",
    quote="an order of magnitude estimate of the mass flux is "
          "ṁ = ρAV ∼ ρπDmΔhf",
    assumes=["Order of magnitude only"])

# Second opinions. The checks at the bottom use these.
LU_FILL_HEIGHT = Equation(
    "h = 8.4 * lam", "Fill height from a second paper", LU, where="page 11",
    quote="Although the experimental uncertainty is about 40%, size estimates "
          "for h, Δ, and Dm are 8.4λ, 1.7λ, and 28λ, respectively.")
LU_DIAMETER = Equation(
    "d = 28 * lam", "Diameter from a second paper", LU, where="page 11",
    quote=LU_FILL_HEIGHT.quote)

# ================================================================ inputs

n_H2 = sheet.input("n_H2", 1, "mol", "Moles of hydrogen",
                   why="We count the mixture per 1 mol of hydrogen.")
n_O2 = sheet.input("n_O2", 0.5, "mol", "Moles of oxygen",
                   why="Exact burn ratio: 2 H2 + O2 gives 2 H2O.")
n_N2 = sheet.input("n_N2", 1.88, "mol", "Moles of nitrogen",
                   why="Air has 3.76 N2 for each O2.")
W_H2 = sheet.input("W_H2", 2.016, "g/mol", "Molar mass of hydrogen",
                   why="Property of the gas.", source=NIST)
W_O2 = sheet.input("W_O2", 31.998, "g/mol", "Molar mass of oxygen",
                   why="Property of the gas.", source=NIST)
W_N2 = sheet.input("W_N2", 28.014, "g/mol", "Molar mass of nitrogen",
                   why="Property of the gas.", source=NIST)
dH = sheet.input("dH", 241.83, "kJ/mol", "Heat from burning 1 mol of hydrogen",
                 why="Heat of formation of water vapor.", source=NIST)
R = sheet.input("R", 8.314462618, "J/(mol*K)", "Universal gas constant",
                why="Physical constant.", source=NIST)
gamma = sheet.input("gamma", 1.4, "-", "Heat capacity ratio",
                    why="The team note says to use the value of the "
                        "reactants.",
                    source=TEAM,
                    quote="γ: from reactants (f.e. two atom gas 1.4)",
                    trivial=False)
T_0 = sheet.input("T_0", 298.15, "K", "Fresh gas temperature",
                  why="Our assumption: room temperature.")
p_0 = sheet.input("p_0", 101.325, "kPa", "Fresh gas pressure",
                  why="Our assumption: 1 atmosphere.")
lam = sheet.input("lam", 10, "mm", "Detonation cell size",
                  why="Mean of two tests with dry air: 9 mm and 11 mm. The "
                      "report table gives error bounds from 3.3 mm to 17.9 mm. "
                      "Each chamber dimension grows in proportion to this "
                      "number.",
                  source=SANDIA, bounds=(3.3, 17.9),
                  quote="The cell width of 13 mm is measurably larger than the "
                        "cell widths of 11 mm and 9 mm for the same mixture "
                        "with dry air")
n_waves = sheet.input("n", 1, "-", "Number of waves",
                      why="Our assumption. One wave gives the smallest engine.")
K = sheet.input("K", 7, "-", "Wave spacing ratio",
                why="Middle of the range 7 ± 2 for a gas oxidizer.",
                source=DOEKHIE, quote=DIAMETER.quote, bounds=(5, 9))

# ================================================================ steps

sheet.section("Gas mixture", "What gas is in the chamber?")
m_H2 = sheet.step(SPECIES_MASS, "m_H2", "g", "Mass of hydrogen",
                  why="The mixture needs the mass of each gas.",
                  n=n_H2, W=W_H2)
m_O2 = sheet.step(SPECIES_MASS, "m_O2", "g", "Mass of oxygen",
                  why="Same method for the oxygen.", n=n_O2, W=W_O2)
m_N2 = sheet.step(SPECIES_MASS, "m_N2", "g", "Mass of nitrogen",
                  why="Nitrogen does not burn, but it takes up heat.",
                  n=n_N2, W=W_N2)
m_mix = sheet.step(TOTAL_MASS, "m_mix", "g", "Total mass",
                   why="The heat spreads through all of this mass.",
                   m_1=m_H2, m_2=m_O2, m_3=m_N2)
W_mix = sheet.step(MIX_MOLAR_MASS, "W_mix", "g/mol", "Mixture molar mass",
                   why="The gas constant needs it.",
                   m_mix=m_mix, n_1=n_H2, n_2=n_O2, n_3=n_N2)
Q = sheet.step(HEAT_PER_MASS, "Q", "MJ/kg", "Heat released",
               why="This energy drives the detonation wave.", key=True,
               n_fuel=n_H2, dH=dH, m_mix=m_mix)

sheet.section("Detonation wave", "How fast does the wave move?")
R_s = sheet.step(GAS_CONSTANT, "R_s", "J/(kg*K)", "Gas constant of the mixture",
                 why="Speed of sound and density both need it.",
                 R=R, W=W_mix)
a_0 = sheet.step(SOUND_SPEED, "a_0", "m/s", "Speed of sound in the fresh gas",
                 why="We compare the wave speed with this.",
                 gamma=gamma, R_s=R_s, T=T_0)
D_CJ = sheet.step(CJ_SPEED, "D_CJ", "m/s", "Wave speed",
                  why="It sets how often the wave passes, and so the flow.",
                  key=True, gamma=gamma, Q=Q)
Ma = sheet.step(MACH, "Ma", "-", "Mach number of the wave",
                why="A detonation must be much faster than sound.",
                D=D_CJ, a=a_0)

sheet.section("Chamber size", "How small can the chamber be?")
h = sheet.step(FILL_HEIGHT, "h", "mm", "Minimum fill height",
               why="All other dimensions come from this height.", lam=lam)
gap = sheet.step(GAP, "Delta", "mm", "Minimum gap",
                 why="A narrower channel stops the wave.", h=h)
L = sheet.step(LENGTH, "L", "mm", "Minimum length",
               why="A shorter chamber cannot hold a stable wave.", h=h)
d_c = sheet.step(DIAMETER, "d_c", "mm", "Minimum diameter",
                 why="The ring must be long enough for the fresh gas to "
                     "refill before the wave returns.",
                 key=True, n=n_waves, K=K, h=h)

sheet.section("Propellant flow", "How much propellant does it need?")
spacing = sheet.step(WAVE_SPACING, "l", "mm", "Distance between waves",
                     why="One wave travels the full ring each cycle.",
                     d_c=d_c, n=n_waves)
f = sheet.step(FREQUENCY, "f", "kHz", "Wave frequency",
               why="Each pass burns one layer of fresh gas.",
               D=D_CJ, l=spacing)
rho = sheet.step(IDEAL_GAS, "rho_0", "kg/m^3", "Fresh gas density",
                 why="Converts gas volume to mass.",
                 p=p_0, R_s=R_s, T=T_0)
mdot = sheet.step(MASS_FLOW, "mdot", "kg/s", "Mass flow",
                  why="The feed system must supply this to refill the layer "
                      "before each pass.",
                  key=True, rho=rho, d=d_c, Delta=gap, h=h, f=f)

# ================================================================ checks

sheet.check(
    D_CJ, "Wave speed vs. NASA CEA", expect=1968, unit="m/s",
    within=0.10, source=ZUNIGA,
    quote="the stoichiometric hydrogen-air mixture was analyzed using NASA’s "
          "Chemical Equilibrium with Applications (CEA) program. "
          "[Table 3.4 gives V_CJ = 1968 m/s.]",
    if_not="Likely cause: γ = 1.4 describes the cold fresh gas. The hot "
           "burned gas has a lower γ. Do not use the wave speed, the "
           "frequency, or the mass flow for design yet.")
sheet.check(
    h, "Fill height vs. a second paper", expect=LU_FILL_HEIGHT,
    within=0.15, level="warn", lam=lam,
    if_not="The two papers disagree. The second paper gives a fill height and "
           "a gap that are 0.7 times as large. The first paper also uses a "
           "length equal to 0.7 × cell size, so the two papers can mean "
           "different lengths by λ. Bykovskii 2006 gives h = (12 ± 5) a, with "
           "a the cell width. His λ is the reaction length, and λ = 0.7 a. "
           "The second paper gives 8.4, which is 0.7 × 12. It may use the "
           "0.7 twice. Its 28 for the diameter is correct in cell widths. "
           "This is not proven.")
sheet.check(
    d_c, "Diameter vs. a second paper", expect=LU_DIAMETER,
    within=0.15, level="warn", lam=lam,
    if_not="The two papers disagree on the diameter.")

# ================================================================ show

sheet.results(d_c, gap, L, h, mdot, f)
sheet.show()
