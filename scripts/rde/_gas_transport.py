"""Print the burned gas properties that the thermal page needs.

Writes sources/cantera_gas_transport_2026-12-22.out. Needs: pip install cantera
Run from the showwork folder:  python3 scripts/rde/_gas_transport.py
Viscosity and conductivity need GRI-Mech 3.0 transport data (gri30.yaml). GRI has no
2-propanol, so the same atoms go in as C3H8 and O. Equilibrium depends on the atoms only.
"""
from pathlib import Path

import cantera as ct

T, P = 3028.3, 7.45e5   # K and Pa, the chamber of the liquid-basis rocket run
g = ct.Solution("gri30.yaml")
g.transport_model = "mixture-averaged"


def equilibrium(temperature, pressure):
    g.TPX = temperature, pressure, {"N2O": 9, "C3H8": 1.3, "O": 1.3}
    g.equilibrate("TP")


equilibrium(T, P)
mu, cp, k, M, h0 = g.viscosity, g.cp_mass, g.thermal_conductivity, g.mean_molecular_weight, g.enthalpy_mass
equilibrium(T + 2, P)
cp_eq = (g.enthalpy_mass - h0) / 2
# Check of the equilibrium value against CEA: gas basis, 7.5 bar, 3089.08 K, Cp 4.6359.
equilibrium(3089.08, 7.5e5)
h1 = g.enthalpy_mass
equilibrium(3091.08, 7.5e5)
cp_chk = (g.enthalpy_mass - h1) / 2
out = f"""Cantera 3.2, gri30.yaml, burned gas of 2-propanol and N2O at phi = 1.3
State: {T} K, {P / 1e5:.2f} bar, equilibrium composition
MW, MOL WT            {M:.3f}
VISCOSITY, PA S       {mu:.3e}
CONDUCTIVITY, W/(M K) {k:.4f}
CP FROZEN, J/(KG K)   {cp:.0f}
CP EQUIL, J/(KG K)    {cp_eq:.0f}
PRANDTL, FROZEN       {cp * mu / k:.3f}
CHECK: CP EQUIL at 3089.08 K, 7.50 bar is {cp_chk:.0f}. CEA prints 4635.9 there
(sources/cea_rocket_ipa_gas_2026-12-20.out). The other values are not checked against CEA.
"""
Path("sources/cantera_gas_transport_2026-12-22.out").write_text(out, encoding="utf-8")
print(out)
