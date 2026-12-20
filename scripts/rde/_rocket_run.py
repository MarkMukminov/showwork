"""Equilibrium rocket, sonic throat, infinite-area chamber (CEA rocket at Ae/At = 1)."""
import cantera as ct, numpy as np
from scipy.optimize import minimize_scalar
SP = {s.name: s for s in ct.Species.list_from_file('nasa_gas.yaml')}
BASE = ['N2O','N2','CO2','H2O','CO','H2','O2','OH','H','O','NO','NO2','CH4','NH3','HCN',
        'CH2O','HCOOH','C2H4','C2H6','C2H2','HNO','N','CH3','HO2','H2O2','CH3OH','C2H5OH']
def solution(fuel):
    names = list(dict.fromkeys(BASE + [fuel]))
    return ct.Solution(thermo='ideal-gas', species=[SP[n] for n in names if n in SP], kinetics='none')
def rocket(fuel, n_ox, phi, P=12e5, Tf=293., ox_h=None, Tox=293., dvap_f=0.0, dvap_o=0.0):
    """n_ox = moles N2O per mole fuel at phi = 1. ox_h: J/mol for N2O, None = gas at Tox."""
    g = solution(fuel)
    X = {'N2O': n_ox, fuel: phi}   # same moles N2O, phi times the fuel (matches OF_MASS)
    # reactant enthalpy per kg, both streams gas-species enthalpy as CEA lists
    g.TPX = Tf, P, {fuel: 1}; hf, mf = g.enthalpy_mole, g.mean_molecular_weight
    g.TPX = Tox, P, {'N2O': 1}; ho, mo = g.enthalpy_mole, g.mean_molecular_weight
    if ox_h is not None: ho = ox_h
    hf -= dvap_f; ho -= dvap_o   # liquid = gas species minus heat of vaporization (J/kmol)
    nf, no = phi, n_ox
    mass = nf*mf + no*mo
    h_mass = (nf*hf + no*ho)/mass
    OF = no*mo/(nf*mf)
    lo, hi = 400., 4500.
    for _ in range(80):
        T = 0.5*(lo+hi); g.TPX = T, P, X; g.equilibrate('TP')
        lo, hi = (T, hi) if g.enthalpy_mass < h_mass else (lo, T)
    Tc = g.T; s0 = g.entropy_mass; h0 = g.enthalpy_mass
    def G(p):
        g.SP = s0, p; g.equilibrate('SP')
        u = np.sqrt(max(2*(h0 - g.enthalpy_mass), 0)); return g.density*u, u, g.T, g.P
    r = minimize_scalar(lambda lp: -G(np.exp(lp))[0], bounds=(np.log(P*0.2), np.log(P*0.9)), method='bounded', options={'xatol':1e-9})
    Gt, ut, Tt, pt = G(np.exp(r.x))
    cstar = P/Gt; Ivac = ut + pt/Gt
    return dict(OF=OF, Tc=Tc, cstar=cstar, Ivac=Ivac, M=mass/(nf+no), Tt=Tt, pt=pt)


if __name__ == "__main__":
    # Writes sources/cantera_rocket_2026-12-20.out. Needs: pip install cantera scipy
    # Run from the showwork folder: python3 scripts/rde/_rocket_run.py
    import sys
    # Heat of vaporization at 293 K, J/kmol. Fuels: NIST WebBook fit of Majer and
    # Svoboda 1985, dH = A exp(-alpha Tr) (1 - Tr)^beta. N2O: NIST WebBook saturation
    # table, 384.48 - 214.05 kJ/kg at 293.03 K, times 44.0128 g/mol.
    FUELS = (("ISOPROPANOL", "C3H8O,2propanol", 9, 45.78e6), ("ETHANOL", "C2H5OH", 6, 42.71e6),
             ("METHANOL", "CH3OH", 3, 37.75e6))
    DVAP_N2O = 7.50e6
    BASES = (("CEA14", "N2O enthalpy 0 and fuel as a gas, as in the CEARUN run of 14 Dec 2026", 0.0, False),
             ("LIQ", "fuel and N2O as liquids at 293 K: gas species minus heat of vaporization", None, True))
    out = ["Cantera 3.2 equilibrium rocket, NASA gas thermo (nasa_gas.yaml), ",
           "phi = 1.3, chamber 12 bar, reactants at 293 K, sonic throat, ",
           "infinite-area chamber. Throat found as the pressure of maximum mass flux.", ""]
    for f, sp, n, dv in FUELS:
        for tag, text, oh, liq in BASES:
            r = rocket(sp, n, 1.3, ox_h=oh, dvap_f=dv if liq else 0.0, dvap_o=DVAP_N2O if liq else 0.0)
            out += [f"{f} {tag} ({text})",
                    f"{f} {tag} O/F {r['OF']:.4f}",
                    f"{f} {tag} CSTAR, M/SEC {r['cstar']:.1f}",
                    f"{f} {tag} Ivac, M/SEC {r['Ivac']:.1f}",
                    f"{f} {tag} T chamber, K {r['Tc']:.0f}", ""]
    path = "sources/cantera_rocket_2026-12-20.out"
    open(path, "w", encoding="utf-8").write("\n".join(out))
    sys.stdout.write("wrote " + path + "\n")
