"""Print the Cantera rocket table for isopropanol on the liquid basis.

Writes sources/cantera_rocket_ipa_liquid_2026-12-21.out. Needs: pip install cantera scipy
Run from the showwork folder:  python3 scripts/rde/_rocket_table.py

The table has the same layout as the CEA rocket files in sources/: the reactants, then
the result lines at the design chamber pressure (7.45 bar). A sweep from 6 to 14 bar in
steps of 0.5 bar follows. The last part checks this code against the CEA runs that exist:
the CEA gas run for 2-propanol at every pressure of the sweep, and four more CEA runs at
12 bar. CEA has no liquid 2-propanol and no liquid N2O, so the liquid case itself has no
CEA run. The method is checked on the cases that CEA can run.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _rocket_run import rocket  # noqa: E402

IPA, ETH, MET = "C3H8O,2propanol", "C2H5OH", "CH3OH"
# Heat of vaporization at 290 K, J/kmol. Same sources as _rocket_run.py.
DV_IPA, DV_ETH, DV_MET, DV_N2O = 46.006e6, 42.935e6, 38.268e6, 7.50e6
P_DESIGN = 7.45                         # bar, P1 of rde_sizing
SWEEP = [6.0 + 0.5 * k for k in range(17)]   # 6.0 ... 14.0 bar
PSIA = 14.5038 / 1.0                     # CEA prints Pin in PSIA


def cea_blocks(name):
    """{bar: (T chamber, SON VEL, c*, Ivac)} for phi = 1.3, read from a CEA rocket file."""
    lines = (Path("sources") / name).read_text(encoding="utf-8").splitlines()
    found = {}
    for k, line in enumerate(lines):
        if "Pin =" not in line:
            continue
        bar = round(float(line.split("=")[1].split()[0]) / PSIA * 2) / 2
        block = lines[k:k + 75]
        if not any("PHI,EQ.RATIO= 1.300000" in b for b in block):
            continue
        got = {}
        for b in block:
            s = b.strip()
            if s.startswith("T, K") and "T" not in got:
                got["T"] = float(s.split()[2])
            elif s.startswith("SON VEL") and "a" not in got:
                got["a"] = float(s.split()[2])
            elif s.startswith("CSTAR") and "c" not in got:
                got["c"] = float(s.split()[-1])
            elif s.startswith("Ivac") and "i" not in got:
                got["i"] = float(s.split()[-1])
        if len(got) == 4 and bar not in found:
            found[bar] = (got["T"], got["a"], got["c"], got["i"])
    return found


def pct(a, b):
    return 100.0 * (a - b) / b


liq = lambda P: rocket(IPA, 9, 1.3, P=P * 1e5, dvap_f=DV_IPA, dvap_o=DV_N2O)
gas = lambda P: rocket(IPA, 9, 1.3, P=P * 1e5)

out = ["Cantera 3.2 equilibrium rocket, NASA gas thermo (nasa_gas.yaml)",
       "Isopropanol and N2O as LIQUIDS: each enthalpy is the gas enthalpy at 290 K minus",
       "the heat of vaporization (IPA 46.006 kJ/mol, NIST fit; N2O 7.50 kJ/mol, NIST table).",
       "Same method as the CEA rocket problem: constant-pressure chamber, sonic throat.", ""]
r = liq(P_DESIGN)
mass = r["mf"] * r["nf"] + r["mo"] * r["no"]
out += [f"Pin = {P_DESIGN:.2f} BAR (design chamber pressure), phi = 1.3, equilibrium", "",
        " REACTANT          WT FRACTION   ENERGY       TEMP",
        "                   (SEE NOTE)    KJ/KMOL      K",
        f" FUEL  C3H8O,2propanol(L)  {r['mf'] * r['nf'] / mass:.4f}"
        f"     {r['hf'] / 1e3 - DV_IPA / 1e3:>10.0f}      290.000",
        f" OXID  N2O(L)              {r['mo'] * r['no'] / mass:.4f}"
        f"     {r['ho'] / 1e3 - DV_N2O / 1e3:>10.0f}      290.000", "",
        f"O/F= {r['OF']:.5f}  PERCENT FUEL= {100 / (1 + r['OF']):.4f}  EQUIVALENCE RATIO= 1.3000", "",
        f"T, K                {r['Tc']:>12.1f}",
        f"MW, MOL WT          {r['Mc']:>12.3f}      (burned gas in the chamber)",
        f"SON VEL,M/SEC       {r['a']:>12.1f}      (chamber, equilibrium)",
        f"CSTAR, M/SEC               {r['cstar']:.1f}",
        f"Ivac, M/SEC                {r['Ivac']:.1f}",
        f"T THROAT, K         {r['Tt']:>12.1f}",
        f"P THROAT, BAR       {r['pt'] / 1e5:>12.3f}", ""]

cea = cea_blocks("cea_rocket_ipa_gas_2026-12-20.out")
out += ["SWEEP OF CHAMBER PRESSURE, phi = 1.3 (liquid basis, then gas basis against CEA)",
        "   Pin     T chamber  SON VEL     CSTAR     Ivac  |  gas basis:  CSTAR    CEA CSTAR  DIFF %"
        "      Ivac    CEA Ivac  DIFF %"]
worst = 0.0
for P in SWEEP:
    q, g = liq(P), gas(P)
    c = cea[P]
    d1, d2 = pct(g["cstar"], c[2]), pct(g["Ivac"], c[3])
    worst = max(worst, abs(d1), abs(d2))
    out.append(f" {P:>5.1f} BAR {q['Tc']:>8.1f} {q['a']:>9.1f} {q['cstar']:>9.1f} {q['Ivac']:>8.1f}  |"
               f"{g['cstar']:>20.1f}{c[2]:>11.1f}{d1:>+8.3f}{g['Ivac']:>10.1f}{c[3]:>11.1f}{d2:>+8.3f}")
out += [f"LARGEST DIFFERENCE FROM CEA IN THE SWEEP (2-propanol, gas basis): {worst:.3f} %", ""]

OTHERS = (("ethanol, gas fuel, N2O gas", ETH, 6, 0, "cea_rocket_ethanol_gas_2026-12-20.out"),
          ("methanol, gas fuel, N2O gas", MET, 3, 0, "cea_rocket_methanol_gas_2026-12-20.out"),
          ("ethanol, liquid fuel, N2O gas", ETH, 6, DV_ETH, "cea_rocket_ethanol_liquid_2026-12-20.out"),
          ("methanol, liquid fuel, N2O gas", MET, 3, DV_MET, "cea_rocket_methanol_liquid_2026-12-20.out"))
out += ["CHECK AGAINST FOUR MORE CEA RUNS AT 12 BAR (phi = 1.3, equilibrium)",
        " CASE                              CEA c*   CANTERA c*  DIFF %   CEA Ivac  CANTERA Ivac  DIFF %"]
for name, sp, n, dv, f in OTHERS:
    c = cea_blocks(f)[12.0]
    q = rocket(sp, n, 1.3, dvap_f=dv)
    d1, d2 = pct(q["cstar"], c[2]), pct(q["Ivac"], c[3])
    worst = max(worst, abs(d1), abs(d2))
    out.append(f" {name:<32}{c[2]:>8.1f}{q['cstar']:>12.1f}{d1:>+9.3f}{c[3]:>11.1f}{q['Ivac']:>14.1f}{d2:>+9.3f}")
out += [f"LARGEST DIFFERENCE FROM CEA, ALL CHECKS: {worst:.3f} %",
        "The liquid isopropanol and liquid N2O case has no CEA run (CEA has no liquid entry for",
        "either). It uses the same code, with only the two heats of vaporization changed.", ""]
Path("sources/cantera_rocket_ipa_liquid_2026-12-21.out").write_text("\n".join(out), encoding="utf-8")
print("\n".join(out))
