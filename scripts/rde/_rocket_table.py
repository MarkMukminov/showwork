"""Print the Cantera rocket table for isopropanol on the liquid basis.

Writes sources/cantera_rocket_ipa_liquid_2026-12-21.out. Needs: pip install cantera scipy
Run from the showwork folder:  python3 scripts/rde/_rocket_table.py

The table has the same layout as the CEA rocket files in sources/: the reactants, then
the result lines. It ends with a check of this code against the CEA runs that exist.
CEA has no liquid isopropanol and no liquid N2O, so the liquid case itself has no CEA
run. The method is checked on the cases that CEA can run (below).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _rocket_run import rocket  # noqa: E402

IPA, ETH, MET = "C3H8O,2propanol", "C2H5OH", "CH3OH"
# Heat of vaporization at 290 K, J/kmol. Same sources as _rocket_run.py.
DV_IPA, DV_ETH, DV_MET, DV_N2O = 46.006e6, 42.935e6, 38.268e6, 7.50e6

# CEA runs of 20 Dec 2026 (sources/), phi = 1.3, 12 bar, equilibrium. The CEA numbers are read
# from the first "Pin =   174.0 PSIA" block of each file, never typed.
CEA = (("2-propanol, gas fuel, N2O gas", IPA, 9, 0, "cea_rocket_ipa_gas_2026-12-20.out"),
       ("ethanol, gas fuel, N2O gas", ETH, 6, 0, "cea_rocket_ethanol_gas_2026-12-20.out"),
       ("methanol, gas fuel, N2O gas", MET, 3, 0, "cea_rocket_methanol_gas_2026-12-20.out"),
       ("ethanol, liquid fuel, N2O gas", ETH, 6, DV_ETH, "cea_rocket_ethanol_liquid_2026-12-20.out"),
       ("methanol, liquid fuel, N2O gas", MET, 3, DV_MET, "cea_rocket_methanol_liquid_2026-12-20.out"))


def cea_numbers(name):
    """c* and Ivac from the first 12 bar block of a CEA file."""
    lines = (Path("sources") / name).read_text(encoding="utf-8").splitlines()
    start = next(k for k, line in enumerate(lines) if "Pin =   174.0" in line)
    got = {}
    for line in lines[start:start + 70]:
        for key in ("CSTAR, M/SEC", "Ivac, M/SEC"):
            if line.strip().startswith(key) and key not in got:
                got[key] = float(line.split()[-1])
    return got["CSTAR, M/SEC"], got["Ivac, M/SEC"]


def pct(a, b):
    return 100.0 * (a - b) / b


out = ["Cantera 3.2 equilibrium rocket, NASA gas thermo (nasa_gas.yaml)",
       "Isopropanol and N2O as LIQUIDS: each enthalpy is the gas enthalpy at 290 K minus",
       "the heat of vaporization (IPA 46.006 kJ/mol, NIST fit; N2O 7.50 kJ/mol, NIST table).",
       "Same method as the CEA rocket problem: constant-pressure chamber, sonic throat.", ""]
r = rocket(IPA, 9, 1.3, dvap_f=DV_IPA, dvap_o=DV_N2O)
rg = rocket(IPA, 9, 1.3)
out += ["Pin = 12.0 BAR, phi = 1.3, equilibrium", "",
        " REACTANT          WT FRACTION   ENERGY       TEMP",
        "                   (SEE NOTE)    KJ/KMOL      K",
        f" FUEL  C3H8O,2propanol(L)  {r['mf']*r['nf']/(r['mf']*r['nf']+r['mo']*r['no']):.4f}"
        f"     {r['hf']/1e3 - DV_IPA/1e3:>10.0f}      290.000",
        f" OXID  N2O(L)              {r['mo']*r['no']/(r['mf']*r['nf']+r['mo']*r['no']):.4f}"
        f"     {r['ho']/1e3 - DV_N2O/1e3:>10.0f}      290.000", "",
        f"O/F= {r['OF']:.5f}  PERCENT FUEL= {100/(1+r['OF']):.4f}  EQUIVALENCE RATIO= 1.3000", "",
        f"T, K                {r['Tc']:>12.1f}",
        f"MW, MOL WT          {r['M']:>12.3f}",
        f"SON VEL,M/SEC       {r['a']:>12.1f}      (chamber, equilibrium)",
        f"CSTAR, M/SEC               {r['cstar']:.1f}",
        f"Ivac, M/SEC                {r['Ivac']:.1f}",
        f"T THROAT, K         {r['Tt']:>12.1f}",
        f"P THROAT, BAR       {r['pt']/1e5:>12.3f}", "",
        "Same run on the gas basis (for the size of the correction):",
        f"CSTAR, M/SEC (gas)         {rg['cstar']:.1f}",
        f"Ivac, M/SEC (gas)          {rg['Ivac']:.1f}",
        f"Change from the gas basis: c* {pct(r['cstar'], rg['cstar']):+.2f} %, "
        f"Ivac {pct(r['Ivac'], rg['Ivac']):+.2f} %", "",
        "Chamber pressure sensitivity, liquid basis (c*, Ivac, chamber sound speed):"]
for P in (7.5, 12.0, 12.9):
    q = rocket(IPA, 9, 1.3, P=P * 1e5, dvap_f=DV_IPA, dvap_o=DV_N2O)
    out.append(f"  Pin = {P:>5.1f} BAR   c* {q['cstar']:.1f}   Ivac {q['Ivac']:.1f}   a {q['a']:.1f}")
out += ["", "CHECK OF THIS CODE AGAINST CEA (rocket problem, phi = 1.3, 12 bar, equilibrium)",
        " CASE                              CEA c*   CANTERA c*  DIFF %   CEA Ivac  CANTERA Ivac  DIFF %"]
worst = 0.0
for name, sp, n, dv, f in CEA:
    cs, iv = cea_numbers(f)
    q = rocket(sp, n, 1.3, dvap_f=dv)
    d1, d2 = pct(q["cstar"], cs), pct(q["Ivac"], iv)
    worst = max(worst, abs(d1), abs(d2))
    out.append(f" {name:<32}{cs:>8.1f}{q['cstar']:>12.1f}{d1:>+9.3f}{iv:>11.1f}{q['Ivac']:>14.1f}{d2:>+9.3f}")
out += [f"LARGEST DIFFERENCE FROM CEA: {worst:.3f} %",
        "The liquid isopropanol and liquid N2O case has no CEA run (CEA has no liquid entry for",
        "either). It uses the same code, with only the two heats of vaporization changed.", ""]
Path("sources/cantera_rocket_ipa_liquid_2026-12-21.out").write_text("\n".join(out), encoding="utf-8")
print("\n".join(out))
