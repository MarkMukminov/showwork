"""Estimate the detonation cell size of gaseous IPA/N2O. A showwork script.

Cantera solves the CJ speed, the shock, and the ZND profile. showwork cannot
trace a solver, so the page marks those numbers "computed by the code". The math
after the solver is in equations.

Limits: ideal gas, premixed, no liquid, no injector mixing, no curvature.
A real engine with liquid propellant will have larger cells than this.
One test shows by how much. Kadosh and Michaels 2022 (Shock Waves 32:231-234,
doi 10.1007/s00193-021-01064-0) sprayed liquid ethanol (30 um drops) into
gaseous O2 at 298 K and 101 kPa. The measured cells were about 2 times the Ng
gas estimate for the same mix. That is one fuel with one oxidizer, not IPA with
N2O. The paper is not in sources/, so no Source() cites it yet.

This script needs Cantera and the CRECK mechanism file on this computer.
The browser website cannot run it.

Run:  python3 run.py rde/rde_cell_size            (from the showwork folder)
      python rde_cell_size.py --P 18 --phi 1.0    (pressure in bar)
"""
import argparse
import inspect
import sys
from pathlib import Path

import cantera as ct
import numpy as np
from scipy.integrate import BDF
from scipy.optimize import brentq, minimize_scalar

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from showwork import Equation, Sheet, Source, Table  # noqa: E402

HERE = Path(__file__).resolve()
MECH = HERE.parents[4] / "EngineDevV11 (Cantera:T0fixed)" / "CRECK_2003_TPRF_HT_ALC_NOX.yaml"

# These two species have broken high-temperature thermo fits in the CRECK file
# (CH2NO reaches cp/R = 1797 near 3500 K). With CH2NO, equilibrium stops at
# about 3227 K and the CH4/N2O CJ speed is 8% low (2013 against 2179 m/s).
BROKEN = {"CH2NO", "CH3OCHO"}

def load_gas(path):
    """Load the mechanism without the species in BROKEN and their reactions."""
    full = ct.Solution(path)
    species = [s for s in full.species() if s.name not in BROKEN]
    names = {s.name for s in species}
    reactions = [r for r in full.reactions()
                 if set(r.reactants) <= names and set(r.products) <= names]
    return ct.Solution(thermo="ideal-gas", kinetics="gas",
                       species=species, reactions=reactions)


def cj_speed(gas, T1, P1, X):
    """Return (CJ speed m/s, CJ density kg/m3)."""
    gas.TPX = T1, P1, X
    h1, v1, Y1 = gas.enthalpy_mass, 1.0 / gas.density, gas.Y

    def speed(ratio):
        v2 = v1 / ratio

        def hugoniot(T):
            gas.TDY = T, 1.0 / v2, Y1
            gas.equilibrate("TV")
            return gas.enthalpy_mass - h1 - 0.5 * (gas.P - P1) * (v1 + v2)

        T2 = brentq(hugoniot, 1200.0, 6000.0, xtol=0.05)
        hugoniot(T2)
        return v1 * np.sqrt((gas.P - P1) / (v1 - v2))

    best = minimize_scalar(speed, bounds=(1.5, 2.3), method="bounded",
                           options={"xatol": 1e-4})
    return best.fun, best.x / v1


def shock_state(gas, U, T1, P1, X):
    """Frozen jump through a shock of speed U. Sets gas to the post-shock state."""
    gas.TPX = T1, P1, X
    h1, rho1, Y1 = gas.enthalpy_mass, gas.density, gas.Y

    def energy(ratio):
        P2 = P1 + rho1 * U**2 * (1.0 - 1.0 / ratio)
        gas.TDY = P2 / (rho1 * ratio * ct.gas_constant / gas.mean_molecular_weight), rho1 * ratio, Y1
        return gas.enthalpy_mass + 0.5 * (U / ratio) ** 2 - h1 - 0.5 * U**2

    grid = np.linspace(2.0, 25.0, 100)
    for lo, hi in zip(grid[:-1], grid[1:]):
        gas.TPX = T1, P1, X
        if energy(lo) * energy(hi) < 0:
            energy(brentq(energy, lo, hi, xtol=1e-10))
            return rho1
    raise RuntimeError("no shock solution")


def znd(gas, U, rho1):
    """Integrate the ZND profile. Return (induction length m, peak thermicity 1/s)."""
    W = gas.molecular_weights

    def rhs(_t, y):
        rho, T, Y = y[1], y[2], y[3:]
        gas.set_unnormalized_mass_fractions(Y)
        gas.TD = T, rho
        u = U * rho1 / rho
        dY = gas.net_production_rates * W / rho
        h_k = gas.partial_molar_enthalpies / W
        cp = gas.cp_mass
        sigma = np.dot(gas.mean_molecular_weight / W - h_k / (cp * T), dY)
        eta = 1.0 - (u / gas.sound_speed) ** 2
        dP = -rho * u**2 * sigma / eta
        drho = -rho * sigma / eta
        dT = (dP / rho - np.dot(h_k, dY)) / cp
        rhs.sigma = sigma
        return np.concatenate(([u, drho, dT], dY))

    y0 = np.concatenate(([0.0, gas.density, gas.T], gas.Y))
    solver = BDF(rhs, 0.0, y0, 1.0, rtol=1e-6, atol=1e-10, first_step=1e-12)
    peak, x_peak = 0.0, 0.0
    for _ in range(20000):
        solver.step()
        if solver.status == "failed":
            # Near the CJ plane the flow goes sonic and the equations are singular.
            # This is normal if the peak is already behind us.
            if peak > 1e3 and rhs.sigma < 0.5 * peak:
                return x_peak, peak
            raise RuntimeError("ZND integration failed before the peak")
        rhs(solver.t, solver.y)
        if rhs.sigma > peak:
            peak, x_peak = rhs.sigma, solver.y[0]
        elif peak > 1e3 and rhs.sigma < 0.05 * peak:
            return x_peak, peak
    raise RuntimeError("ZND did not reach the peak")


def activation_energy(gas, TvN, rho_vN, Y):
    """Ignition delays of two constant-volume explosions at 0.99 and 1.01 TvN."""
    def delay(T):
        gas.TDY = T, rho_vN, Y
        reactor = ct.IdealGasReactor(gas)
        net = ct.ReactorNet([reactor])
        best, t_best, t_old, T_old = 0.0, 0.0, 0.0, T
        while net.time < 0.1:
            t = net.step()
            rate = (reactor.T - T_old) / (t - t_old)
            if rate > best:
                best, t_best = rate, t
            if reactor.T > T + 800 and rate < 0.05 * best:
                return t_best
            t_old, T_old = t, reactor.T
        raise RuntimeError("no ignition")

    T_lo, T_hi = 0.99 * TvN, 1.01 * TvN
    return delay(T_lo), delay(T_hi)


def analyze(gas, T1, P1, X):
    """Run all solvers for one gas. P1 in Pa."""
    U, rho_cj = cj_speed(gas, T1, P1, X)
    rho1 = shock_state(gas, U, T1, P1, X)
    TvN, rho_vN, Y = gas.T, gas.density, gas.Y
    di, peak = znd(gas, U, rho1)
    t_lo, t_hi = activation_energy(gas, TvN, rho_vN, Y)
    return dict(U=U, TvN=TvN, di=di * 1e3, peak=peak, ratio=rho_cj / rho1,
                t_lo=t_lo, t_hi=t_hi)


def ipa_mix(phi):
    # C3H8O + 9 N2O -> 3 CO2 + 4 H2O + 9 N2
    return f"IC3H7OH:{phi}, N2O:9"


# ----------------------------------------------------------------- the sheet

ap = argparse.ArgumentParser()
ap.add_argument("--mech", default=str(MECH))
ap.add_argument("--P", type=float, help="initial pressure, bar")
ap.add_argument("--T", type=float, default=295.0, help="initial temperature, K")
ap.add_argument("--phi", type=float, default=1.3)
args = ap.parse_known_args()[0]
gas = load_gas(args.mech)

sheet = Sheet("IPA/N2O detonation cell size",
              "Cantera ZND profile, then a cell size from measured N2O cells. "
              "Premixed gas only.")
sheet.require_sources()

KAN = Source("Kaneshige, Akbar, Shepherd 1997",
             "M. Kaneshige, R. Akbar, J.E. Shepherd. Hydrocarbon - Air - Nitrous "
             "Oxide Detonations. Western States Section, Combustion Institute, 1997.",
             url="https://shepherd.caltech.edu/EDL/publications/reprints/cs97.pdf",
    file="sources/kaneshige_1997.pdf")
CRECK = Source("CRECK mechanism", "CRECK_2003_TPRF_HT_ALC_NOX, team copy, without "
               "CH2NO and CH3OCHO (broken high-temperature fits).")
CEA = Source("Team CEA run", "Team CEA run at phi 1.3, 230 K, 12 bar.",
    file="sources/cea_detonation_2026-12-12.out")
OURS = Source("Our script", "Math of this script. No outside source.")
NG07 = Source("Ng, Ju, Lee 2007", "Ng, Ju, Lee, 2007. Not read. Coefficients not checked.",
    file="sources/ng_ju_lee_2007.pdf")
FOIL = "minimum and maximum values are"

COLUMNS = ["Test", "Mixture", "Press. kPa", "DCJ m/s", "min cell mm", "max cell mm"]
ROWS = [[26, "H2+N2O+2N2", 100.0, 1962, 7, 10],
        [27, "H2+N2O+3N2", 100.0, 1839, 15, 30],
        [76, "CH4+4N2O", 57.2, 2179, 3.5, 8],
        [77, "CH4+4N2O+N2", 62.2, 2114, 7.5, 14.5],
        [78, "CH4+4N2O+2N2", 72.2, 2063, 10, 19],
        [79, "CH4+4N2O+3N2", 77.2, 2016, 13.5, 20]]
MIXES = {26: "H2:1, N2O:1, N2:2", 27: "H2:1, N2O:1, N2:3",
         76: "CH4:1, N2O:4", 77: "CH4:1, N2O:4, N2:1",
         78: "CH4:1, N2O:4, N2:2", 79: "CH4:1, N2O:4, N2:3"}


def table(key):
    return Table("Measured N2O cells, Table 1", COLUMNS, ROWS, key=key, source=KAN)


def span(function):
    lines, first = inspect.getsourcelines(function)
    return first, first + len(lines) - 1


def solved(symbol, number, unit, label, why, function, **uses):
    """A number that a solver computes. No equation can show it."""
    v = sheet.from_code(symbol, number, unit, label, why, lines=span(function))
    v.source, v.uses = CRECK, uses
    for used in uses.values():
        used.used_by.append(v)
    return v


P1 = sheet.input("P1", args.P or 7.45, "bar", "Initial pressure",
                 why="First-pass average chamber pressure.", trivial=False)
T1 = sheet.input("T1", args.T, "K", "Initial temperature",
                 why="Team choice. IPA is liquid here, so the gas model is ideal.",
                 trivial=False)
phi = sheet.input("phi", args.phi, "-", "Equivalence ratio",
                  why="Team choice.", trivial=False)
T_cal = sheet.input("T_cal", 295, "K", "Temperature of the cell tests",
                    why="The tube tests were at room temperature.", trivial=True)

# ---- calibration
sheet.section("Calibration", "What is A = cell width / induction length?")
MEAN = Equation("A = sqrt(lo * hi) / di", "Fit constant of one test", OURS)
A = {}
for row in ROWS:
    n, name, p_kpa, dcj, lo, hi = row
    p = sheet.input(f"p_{n}", p_kpa, "kPa", f"Pressure, test {n}", why=name,
                    source=KAN, quote=FOIL, table=table("Press. kPa"), trivial=True)
    lo_v = sheet.input(f"lo_{n}", lo, "mm", f"Smallest cell, test {n}", why=name,
                       source=KAN, quote=FOIL, table=table("min cell mm"), trivial=True)
    hi_v = sheet.input(f"hi_{n}", hi, "mm", f"Largest cell, test {n}", why=name,
                       source=KAN, quote=FOIL, table=table("max cell mm"), trivial=True)
    r = analyze(gas, T_cal.si, p.si, MIXES[n])
    di_v = solved(f"di_{n}", r["di"], "mm", f"Induction length, test {n}",
                  "znd(): distance to the peak heat release.", znd, p=p, T=T_cal)
    A[n] = sheet.step(MEAN, f"A_{n}", "-", f"Fit constant, test {n}",
                      why="Geometric mean of the cells over the induction length.",
                      lo=lo_v, hi=hi_v, di=di_v)
    if n >= 76:
        D_v = solved(f"D_{n}", r["U"], "m/s", f"CJ speed, test {n}",
                     "cj_speed(): a second case to test the solver.", cj_speed,
                     p=p, T=T_cal)
        sheet.check(D_v, "Speed in the Caltech table", expect=dcj, unit="m/s",
                    within=0.01, source=KAN,
                    if_not="The CJ solver or the chemistry file is wrong.")

A_mid = sheet.step(Equation("A_mid = (a * b * c * d) ** 0.25",
                            "Geometric mean of the CH4 fits", OURS),
                   "A_mid", "-", "Fit constant in use",
                   why="CH4/N2O is the closest fuel with data.",
                   a=A[76], b=A[77], c=A[78], d=A[79], key=True)
A_min = solved("A_min", min(v.si for v in A.values()), "-", "Smallest fit constant",
               "The minimum of all six tests.", solved, **{f"a{n}": v for n, v in A.items()})
A_max = solved("A_max", max(v.si for v in A.values()), "-", "Largest fit constant",
               "The maximum of all six tests.", solved, **{f"a{n}": v for n, v in A.items()})

# ---- IPA/N2O
sheet.section("IPA/N2O", "What does the solver give at our condition?")
r = analyze(gas, T1.si, P1.si, ipa_mix(phi.si))
start = dict(P=P1, T=T1, ph=phi)
D = solved("D", r["U"], "m/s", "CJ wave speed",
           "cj_speed(): the lowest speed on the equilibrium Hugoniot.", cj_speed, **start)
TvN = solved("TvN", r["TvN"], "K", "Temperature after the shock",
             "shock_state(): frozen shock at the CJ speed.", shock_state, **start)
r_cj = solved("r_CJ", r["ratio"], "-", "Density ratio at the CJ plane",
              "cj_speed().", cj_speed, **start)
di = solved("di", r["di"], "mm", "Induction length",
            "znd(): distance from the shock to the peak heat release.", znd, **start)
sig = solved("sigma", r["peak"], "1/s", "Peak thermicity",
             "znd(): the peak heat release rate.", znd, **start)
t_lo = solved("t_lo", r["t_lo"], "s", "Delay at 0.99 TvN",
              "activation_energy(): constant-volume explosion.", activation_energy, **start)
t_hi = solved("t_hi", r["t_hi"], "s", "Delay at 1.01 TvN",
              "activation_energy(): constant-volume explosion.", activation_energy, **start)
if args.P in (None, 12) and args.T == 230 and args.phi == 1.3:
    sheet.check(D, "Speed from our CEA run", expect=2305.3, unit="m/s",
                within=0.01, source=CEA,
                if_not="Cantera and CEA do not agree.")

sheet.section("Cell size", "How wide are the cells?")
lam = sheet.step(Equation("lam = A * di", "Cell width from the fit", OURS), "lam", "mm",
                 "Cell width", why="Nominal value, for premixed GAS. NO liquid factor is applied. Liquid "
                 "fuel gives larger cells: one ethanol and O2 test measured about 2 "
                 "times more.",
                 A=A_mid, di=di, key=True)
lam_lo = sheet.step(Equation("lam_lo = A * di", "Low end", OURS), "lam_lo", "mm",
                    "Cell width, optimistic (gas)", why="Smallest fit constant. No liquid factor.", A=A_min, di=di)
lam_hi = sheet.step(Equation("lam_hi = A * di", "High end", OURS), "lam_hi", "mm",
                    "Cell width, conservative (gas)", why="Largest fit constant: a larger cell "
                    "is harder on the fill height and gap rules. No liquid factor.", A=A_max, di=di)

sheet.section("Second opinion", "What does the Ng 2007 correlation give?")
eps = sheet.step(Equation("eps = log(t_hi / t_lo) / (1 / 1.01 - 1 / 0.99)",
                          "Reduced activation energy", OURS),
                 "eps", "-", "Reduced activation energy",
                 why="From the two ignition delays.", t_hi=t_hi, t_lo=t_lo)
dr = sheet.step(Equation("d_R = D / (r_CJ * sigma)", "Reaction length", OURS), "d_R", "mm",
                "Reaction length", why="CJ flow speed over peak thermicity.",
                D=D, r_CJ=r_cj, sigma=sig)
chi = sheet.step(Equation("chi = eps * di / d_R", "Stability parameter", OURS), "chi", "-",
                 "Stability parameter", why="The input of the Ng correlation.",
                 eps=eps, di=di, d_R=dr)
NOTE = "Ng 2007 coefficient."
NG = [("a0", 30.465860763763), ("a1", 89.55438805808153), ("a2", -130.792822369483),
      ("a3", 42.02450507117405), ("b1", -0.02929128383850),
      ("b2", 1.026325073064710e-5), ("b3", -1.031921244571857e-9)]
coeff = {name: sheet.input(name, value, "-", f"Ng coefficient {name}", why=NOTE,
                           trivial=True) for name, value in NG}
NG_EQ = Equation("lam_Ng = di * (a0 + a1 / chi + a2 / chi**2 + a3 / chi**3"
                 " + b1 * chi + b2 * chi**2 + b3 * chi**3)", "Ng cell width", NG07)
lam_ng = sheet.step(NG_EQ, "lam_Ng", "mm", "Cell width, Ng 2007",
                    why="Second method. It gives 3 to 4 times the CH4/N2O cells. "
                        "This is a gas estimate. With liquid fuel, one test (ethanol "
                        "and O2) measured about 2 times more.",
                    di=di, chi=chi, **coeff)
sheet.check(lam, "Fit against Ng 2007", NG_EQ, within=0.5, level="warn",
            di=di, chi=chi, **coeff,
            if_not="The two methods disagree. A test must decide.")


# ================================================================ not verified

# Guesses and unread sources. Delete a line when the value is measured or sourced.
NOT_VERIFIED = {
    'T1': '295 K, but the injected N2O is about 227 to 232 K. Rerun at that temperature.',
}
NOT_VERIFIED.update({name: '' for name, _ in NG})
for symbol, todo in NOT_VERIFIED.items():
    sheet.unverified(sheet.value(symbol), todo)

sheet.results(D, di, lam, lam_lo, lam_hi, lam_ng)

if args.P is None:
    cases = [(6, 1.3), (12, 1.3), (24, 1.3), (12, 1.0)]
    runs = [analyze(gas, T1.si, p * 1e5, ipa_mix(f)) for p, f in cases]
    sheet.table("Other conditions (computed by the code)",
                {"P1 (bar)": [p for p, _ in cases], "phi": [f for _, f in cases],
                 "D (m/s)": [round(x["U"]) for x in runs],
                 "Induction length (mm)": [round(x["di"], 4) for x in runs],
                 "Cell (mm)": [round(A_mid.si * x["di"], 2) for x in runs]})

sheet.show()
