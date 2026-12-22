"""Check the chamber gas of the RDE for resonance with the detonation wave.

Run, from the showwork folder:  python3 run.py rde/rde_acoustics

Read this file from top to bottom: sources, equations, inputs, steps, checks.
"""
from math import pi as PI, sqrt as root

from showwork import Equation, Rule, Sheet, Source

sheet = Sheet(
    "Chamber acoustics",
    "The natural frequencies of the gas in the annulus, the frequencies of "
    "the detonation wave, and the difference between them.")
sheet.require_sources()

# ================================================================ sources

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
TEAM = Source(
    "Team derivation",
    "Separation of the wave equation in an annulus, with rigid walls, a rigid "
    "injector face and a choked throat. Worked by hand by the team.")

# ================================================================ rules


def nearest(m, a_s, D_mean, w, L_c, f_w):
    """The mode with m waves around the ring that is nearest to f_w.

    n counts half waves across the gap, q along the chamber.
    Returns (frequency in Hz, n, q).
    """
    modes = []
    for n in range(6):
        for q in range(30):
            k = root((m / (D_mean / 2)) ** 2 + (n * PI / w) ** 2
                     + (q * PI / L_c) ** 2)
            modes.append((a_s * k / (2 * PI), n, q))
    return min(modes, key=lambda mode: abs(mode[0] - f_w))


def pick(left, m, part, unit, label, force):
    """A step that reads the frequency, n or q of the nearest mode."""
    def choose(**v):
        return nearest(m, v["a_s"], v["D_mean"], v["w"], v["L_c"],
                       v[force])[part]

    return Rule(left, ["a_s", "D_mean", "w", "L_c", force], choose, unit,
                label, TEAM,
                assumes=["The thin ring formula. For this ring it is within 4% "
                         "of the exact Bessel roots for m up to 4"])


def clear_rule(i):
    def choose(**v):
        return 1.0 if v[f"sep_{i}"] > v["margin"] else 0.0

    return Rule(f"ok_{i}", [f"sep_{i}", "margin"], choose, "-",
                "1 if the two frequencies are far enough apart", TEAM)


# ================================================================ equations

AROUND_1 = Equation(
    "f_100 = a_s / (pi * D_mean)", "One wave around the ring", TEAM,
    assumes=["Thin ring: the radius is the middle radius"])
AROUND_2 = Equation(
    "f_200 = 2 * a_s / (pi * D_mean)", "Two waves around the ring", TEAM,
    assumes=["Thin ring: the radius is the middle radius"])
ACROSS = Equation(
    "f_010 = a_s / (2 * w)", "Half a wave across the gap", TEAM,
    assumes=["The large argument form of the Bessel functions"])
ALONG_1 = Equation(
    "f_001 = a_s / (2 * L_c)", "Half a wave along the chamber", TEAM,
    assumes=["The choked throat acts as a wall"])
ALONG_2 = Equation(
    "f_002 = a_s / L_c", "One wave along the chamber", TEAM,
    assumes=["The choked throat acts as a wall"])
PUSH = [Equation(
    f"f_w{m} = {m} * D / (pi * D_mean)",
    f"Push with {m} high points around the ring", TEAM,
    assumes=["The wave pattern turns at the wave speed, and keeps its shape"])
    for m in (1, 2, 3, 4)]
DIFFERENCE = [Equation(
    f"df_{m} = f_n{m} - f_w{m}",
    f"Natural frequency minus wave frequency, m = {m}", TEAM,
    assumes=["A positive value: the chamber mode is above the wave frequency"])
    for m in (1, 2, 3, 4)]
SEPARATION = [Equation(
    f"sep_{m} = sqrt((f_n{m} - f_w{m}) ** 2) / f_w{m}",
    "Distance between push and mode, as a part of the push", TEAM)
    for m in (1, 2, 3, 4)]

# ================================================================ inputs

a_s = sheet.input(
    "a_s", 1065.5, "m/s", "Speed of sound of the burned gas",
    why="Cantera value in the chamber at 7.45 bar, liquid basis, same run as c* and "
        "Ivac in rde_sizing (equilibrium sound speed; at 12 bar on the gas basis the "
        "same code gives 1086.4 against the CEA 1086.7). It was 1072.5 at 12 bar. The "
        "real gas is not the same everywhere.",
    source=CANTERA_ROCKET, quote="SON VEL,M/SEC             1065.5", bounds=(900, 1100))
margin = sheet.input(
    "margin", 0.10, "-", "How close counts as resonance",
    why="Team decision 2026-12-16: 10% on the m = 1 and m = 2 modes. Keep it "
        "above the 4% error of the thin ring formula. The m = 3 and m = 4 "
        "modes sit too close for any chamber length, so they are for "
        "information only.",
    bounds=(0.05, 0.2))
D_mean = sheet.use("rde_sizing", "D_mean", why="The middle of the ring.")
w = sheet.use("rde_sizing", "w", why="The annulus gap.")
L_c = sheet.use("rde_sizing", "L_c", why="The chamber length.")
D = sheet.use("rde_sizing", "D", why="The wave speed.")

# ================================================================ steps

sheet.section("The simple modes", "At what frequencies does the gas ring?")
simple = []
for equation, symbol, label, values in (
        (AROUND_1, "f_100", "Around, 1 wave", dict(a_s=a_s, D_mean=D_mean)),
        (AROUND_2, "f_200", "Around, 2 waves", dict(a_s=a_s, D_mean=D_mean)),
        (ACROSS, "f_010", "Across the gap", dict(a_s=a_s, w=w)),
        (ALONG_1, "f_001", "Along, half wave", dict(a_s=a_s, L_c=L_c)),
        (ALONG_2, "f_002", "Along, full wave", dict(a_s=a_s, L_c=L_c))):
    simple.append(sheet.step(equation, symbol, "Hz", label,
                             why="One direction at a time.", **values))

sheet.section("The wave and the nearest mode",
              "Which natural frequency is nearest to each wave frequency?")
separations = []
compared = []  # natural, wave and difference, for each m
for m in (1, 2, 3, 4):
    f_w = sheet.step(PUSH[m - 1], f"f_w{m}", "Hz", f"Wave frequency, m = {m}",
                     why="A mode gets this push only if it has the same m.",
                     key=True, D=D, D_mean=D_mean)
    given = dict(a_s=a_s, D_mean=D_mean, w=w, L_c=L_c)
    given[f_w.symbol] = f_w
    near = sheet.step(
        pick(f"f_n{m}", m, 0, "Hz", "Nearest mode", f_w.symbol),
        f"f_n{m}", "Hz", f"Natural frequency, m = {m}",
        why="The nearest one from all n and q.", key=True, **given)
    sheet.step(pick(f"n_{m}", m, 1, "-", "Its n", f_w.symbol),
               f"n_{m}", "-", f"Half waves across, m = {m}",
               why="The shape of that mode.", **given)
    sheet.step(pick(f"q_{m}", m, 2, "-", "Its q", f_w.symbol),
               f"q_{m}", "-", f"Half waves along, m = {m}",
               why="The shape of that mode.", **given)
    difference = sheet.step(
        DIFFERENCE[m - 1], f"df_{m}", "Hz", f"Difference, m = {m}",
        why="How far the wave is from resonance.", key=True,
        **{near.symbol: near, f_w.symbol: f_w})
    compared += [near, f_w, difference]
    sep = sheet.step(
        SEPARATION[m - 1], f"sep_{m}", "-", f"Distance, m = {m}",
        why="The difference as a part of the wave frequency. Larger is safer.",
        **{near.symbol: near, f_w.symbol: f_w})
    separations.append(sep)

sheet.section("Requirements", "Is each mode far enough from the push?")
for i, sep in enumerate(separations, start=1):
    ok = sheet.step(clear_rule(i), f"ok_{i}", "-", f"Clear of resonance, m = {i}",
                    why="A hard rule for m = 1 and 2. For m = 3 and 4 the row "
                        "is for information only.",
                    **{sep.symbol: sep, "margin": margin})
    if i <= 2:
        sheet.check(ok, f"Clear of resonance, m = {i}", 1, within=0, unit="-",
                    if_not="A chamber mode is inside the margin of the wave push.")

# Four answers: how far each push is from its nearest mode. Click one to see
# the natural and wave frequencies behind it. The simple modes stay in the steps.

# ================================================================ not verified

# Guesses and unread sources. Delete a line when the value is measured or sourced.
NOT_VERIFIED = {
    'margin': 'Arbitrary 10 %. Check for resonance in a hot fire.',
}
for symbol, todo in NOT_VERIFIED.items():
    sheet.unverified(sheet.value(symbol), todo)

sheet.results(*(v for v in compared if v.symbol.startswith("df_")))
sheet.show()
