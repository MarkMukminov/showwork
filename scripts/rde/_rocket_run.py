"""Equilibrium rocket, sonic throat, infinite-area chamber (CEA rocket at Ae/At = 1)."""
import cantera as ct, numpy as np
from scipy.optimize import minimize_scalar
SP = {s.name: s for s in ct.Species.list_from_file('nasa_gas.yaml')}
BASE = ['N2O','N2','CO2','H2O','CO','H2','O2','OH','H','O','NO','NO2','CH4','NH3','HCN',
        'CH2O','HCOOH','C2H4','C2H6','C2H2','HNO','N','CH3','HO2','H2O2','CH3OH','C2H5OH']
def solution(fuel):
    names = list(dict.fromkeys(BASE + [fuel]))
    return ct.Solution(thermo='ideal-gas', species=[SP[n] for n in names if n in SP], kinetics='none')
def rocket(fuel, n_ox, phi, P=12e5, Tf=290., ox_h=None, Tox=290., dvap_f=0.0, dvap_o=0.0, frozen=False):
    """n_ox = moles N2O per mole fuel at phi = 1. ox_h: J/mol for N2O, None = gas at Tox."""
    g = solution(fuel)
    X = {'N2O': n_ox, fuel: phi}   # same moles N2O, phi times the fuel (matches OF_MASS)
    # reactant enthalpy per kg, both streams gas-species enthalpy as CEA lists
    g.TPX = Tf, P, {fuel: 1}; hf, mf = g.enthalpy_mole, g.mean_molecular_weight
    g.TPX = Tox, P, {'N2O': 1}; ho, mo = g.enthalpy_mole, g.mean_molecular_weight
    if ox_h is not None: ho = ox_h
    hf -= dvap_f; ho -= dvap_o
    nf, no = phi, n_ox
    mass = nf*mf + no*mo
    h_mass = (nf*hf + no*ho)/mass
    OF = no*mo/(nf*mf)
    lo, hi = 400., 4500.
    for _ in range(80):
        T = 0.5*(lo+hi); g.TPX = T, P, X; g.equilibrate('TP')
        lo, hi = (T, hi) if g.enthalpy_mass < h_mass else (lo, T)
    Tc = g.T; s0 = g.entropy_mass; h0 = g.enthalpy_mass
    Mc = g.mean_molecular_weight   # burned gas (M below is the reactant mix)
    # Equilibrium speed of sound in the chamber: one small isentropic step, re-equilibrated.
    rho_c, gam = g.density, None
    g.SP = s0, P * 1.0001
    if not frozen: g.equilibrate('SP')
    a_eq = np.sqrt((P * 0.0001) / (g.density - rho_c)); g.SP = s0, P
    if not frozen: g.equilibrate('SP')
    def G(p):
        g.SP = s0, p
        if not frozen: g.equilibrate('SP')
        u = np.sqrt(max(2*(h0 - g.enthalpy_mass), 0)); return g.density*u, u, g.T, g.P
    r = minimize_scalar(lambda lp: -G(np.exp(lp))[0], bounds=(np.log(P*0.2), np.log(P*0.9)), method='bounded', options={'xatol':1e-9})
    Gt, ut, Tt, pt = G(np.exp(r.x))
    cstar = P/Gt; Ivac = ut + pt/Gt
    return dict(OF=OF, Tc=Tc, cstar=cstar, Ivac=Ivac, M=mass/(nf+no), Tt=Tt, pt=pt,
                a=a_eq, Mc=Mc, hf=hf, ho=ho, mf=mf, mo=mo, nf=nf, no=no)


if __name__ == "__main__":
    # Writes sources/cantera_rocket_liquid_2026-12-20.out. Needs: pip install cantera scipy
    # Run from the showwork folder: python3 scripts/rde/_rocket_run.py
    # Fuel heat of vaporization at 290 K = CEA gas energy minus CEA liquid energy, from
    # the CEA liquid runs of 20 Dec 2026 (ethanol 42.935, methanol 38.268 kJ/mol).
    # N2O: NIST saturation table, (384.48 - 214.05) kJ/kg at 293.03 K x 44.0128 g/mol.
    # Isopropanol: CEA has no liquid entry, so its heat of vaporization at 290 K is the
    # NIST fit of Majer and Svoboda 1985 (A 53.38, alpha -0.708, beta 0.6538, Tc 508.3 K):
    # 46.006 kJ/mol. There is no CEA liquid run to check it against.
    CASES = (("ETHANOL", "C2H5OH", 6, 42.935e6, 1577.0, 1947.0),
             ("METHANOL", "CH3OH", 3, 38.268e6, 1561.4, 1928.8),
             ("ISOPROPANOL", "C3H8O,2propanol", 9, 46.006e6, None, None))
    DVAP_N2O = 7.50e6
    out = ["Cantera 3.2 equilibrium rocket, NASA gas thermo (nasa_gas.yaml), phi = 1.3,",
           "chamber 12 bar, reactants at 290 K, sonic throat, infinite-area chamber.", ""]
    for name, sp, n, dv, cs_cea, iv_cea in CASES:
        a = rocket(sp, n, 1.3, dvap_f=dv)
        b = rocket(sp, n, 1.3, dvap_f=dv, dvap_o=DVAP_N2O)
        note = (f"check against CEA: c* {cs_cea}, Ivac {iv_cea}" if cs_cea
                else "no CEA liquid run exists, so this is not checked")
        out += [f"{name} LIQUID FUEL, N2O GAS ({note})",
                f"{name} CHECK CSTAR, M/SEC {a['cstar']:.1f}",
                f"{name} CHECK Ivac, M/SEC {a['Ivac']:.1f}",
                f"{name} LIQUID FUEL, LIQUID N2O (N2O gas enthalpy minus 7.50 kJ/mol)",
                f"{name} CORRECTED CSTAR, M/SEC {b['cstar']:.1f}",
                f"{name} CORRECTED Ivac, M/SEC {b['Ivac']:.1f}",
                f"{name} CORRECTED T chamber, K {b['Tc']:.0f}", ""]
    open("sources/cantera_rocket_liquid_2026-12-20.out", "w", encoding="utf-8").write("\n".join(out))
