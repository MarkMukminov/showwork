"""How well does the N2O flow atomize each fuel? Ethanol, methanol and isopropanol.

Run, from the showwork folder:  python3 run.py rde/rde_atomization

Read this file from top to bottom: sources, equations, inputs, steps, checks.
The drop math is the same as in rde_holes.py, for three fuels in one place.
The fuel trade page reads its drop rows from this script.
"""
import math

from showwork import Equation, Rule, Sheet, Source

sheet = Sheet(
    "Fuel atomization",
    "The largest drop that the N2O flow leaves intact, for ethanol, methanol "
    "and isopropanol, and how much their viscosity changes the answer.")

# ================================================================ sources

BANDYOPADHYAY = Source(
    "Bandyopadhyay 2010, surface tension of alcohols",
    "G. K. Bandyopadhyay, S. Dutta, S. C. Lahiri, Zeitschrift fur Physikalische "
    "Chemie 224, 729-742 (2010), doi 10.1524/zpch.2010.5417. Pure alcohols, "
    "298 K. We have only seen the values in a search summary. The paper has "
    "not been read.",
    url="https://doi.org/10.1524/zpch.2010.5417")
CHYBOWSKI = Source(
    "Chybowski 2025, viscosity of alcohols",
    "Chybowski et al., Energies 18(5):1038 (2025), doi 10.3390/en18051038. A "
    "fit mu = b1 * exp(-b2 * t) at 16.85 C (290 K). We have only seen b1 and "
    "b2 in a search summary. The paper has not been read, and the form of the "
    "fit is assumed.",
    url="https://doi.org/10.3390/en18051038")
TEAM = Source(
    "Team derivation",
    "Worked by the team. The critical Weber number and its Oh correction are "
    "not confirmed.")

# ================================================================ rules


def choose_drop(d_max, d_drop):
    return 1.0 if d_max <= d_drop else 0.0


# ================================================================ equations

D_MAX = Equation(
    "d_max = We_c * sigma / (rho_g * v_rel**2)",
    "Largest drop that the gas flow leaves intact", TEAM,
    assumes=["A drop breaks up when We = rho_g * v_rel**2 * d / sigma exceeds a "
             "critical value We_c",
             "We_c does not change with drop size here: its dependence on Oh "
             "and on the liquid to gas density ratio is not modelled",
             "Breakup has time to finish before the wave"])
OHNESORGE = Equation(
    "Oh = mu / sqrt(rho_l * sigma * d)", "Ohnesorge number of a drop", TEAM,
    assumes=["The liquid properties are those of the fuel at 290 K"])
WE_OH = Equation(
    "We_corr = We_c * (1 + 2 * Oh**2 / 3)",
    "Critical Weber number that grows with Oh", TEAM,
    assumes=["SUSPECTED, NOT CONFIRMED: this form comes from a search summary "
             "of Kulkarni and Sojka 2014. We have not read the paper",
             "Oh is taken at the first-pass d_max, without the correction",
             "It leaves out the effect of the density ratio"])
DROP_OK = Rule("ok_drop", ["d_max", "d_drop"], choose_drop, "-",
               "1 if the gas flow breaks the drops below the limit", TEAM)

# ================================================================ values from other scripts

rho_g = sheet.use("rde_holes", "rho_vc",
                  why="The gas that the drops fly in: the N2O vapor of the "
                      "chamber. It is the same for all three fuels.")
v_rel = sheet.use("rde_holes", "v_rel",
                  why="The N2O speed past the fuel jet, from the isopropanol "
                      "injector. We use it for all three fuels, because the "
                      "hole sizes for ethanol and methanol are not designed.")
We_c = sheet.use("rde_holes", "We_hi",
                 why="The high end of the critical Weber number, so each drop "
                     "is the worst case.")
d_drop = sheet.use("rde_holes", "d_drop",
                   why="The drop limit that all three fuels must meet.")

# ================================================================ fuel properties

sheet.section("Isopropanol", "The values come from the drill sheet, so there is one source for them.")
sigma_ipa = sheet.use("rde_holes", "sigma", why="Surface tension of the fuel.")
mu_ipa = sheet.use("rde_holes", "mu_fuel", why="Viscosity of the fuel at 290 K.")
rho_ipa = sheet.use("rde_holes", "rho_fuel", why="Density of the liquid fuel.")

sheet.section("Ethanol and methanol", "The values that we typed. Each one needs a better source.")
sigma_eth = sheet.input(
    "sigma_eth", 0.02186, "N/m", "Surface tension of ethanol",
    why="Pure ethanol at 298 K, 21.86 mN/m. The paper is not read yet.",
    source=BANDYOPADHYAY)
mu_eth = sheet.input(
    "mu_eth", 0.00156, "Pa*s", "Viscosity of ethanol at 290 K",
    why="From a fit seen only in a search summary. It looks high: about 1.2 "
        "mPa.s is expected at 290 K. The upper end is the fit.",
    source=CHYBOWSKI, bounds=(0.0012, 0.00156))
rho_eth = sheet.input(
    "rho_eth", 789, "kg/m^3", "Liquid ethanol density",
    why="Given by Mark on 20 Dec 2026. No document is cited yet.")
sigma_met = sheet.input(
    "sigma_met", 0.02232, "N/m", "Surface tension of methanol",
    why="Pure methanol at 298 K, 22.32 mN/m. The paper is not read yet.",
    source=BANDYOPADHYAY)
mu_met = sheet.input(
    "mu_met", 0.00062, "Pa*s", "Viscosity of methanol at 290 K",
    why="From a fit seen only in a search summary. The paper is not read.",
    source=CHYBOWSKI)
rho_met = sheet.input(
    "rho_met", 792, "kg/m^3", "Liquid methanol density",
    why="Typed from memory and not checked. It needs a source.")

# ================================================================ steps

FUELS = (
    ("eth", "ethanol", sigma_eth, mu_eth, rho_eth),
    ("met", "methanol", sigma_met, mu_met, rho_met),
    ("ipa", "isopropanol", sigma_ipa, mu_ipa, rho_ipa),
)

answers = []
for tag, name, sigma, mu, rho_l in FUELS:
    sheet.section(name.capitalize(),
                  f"Does the N2O flow break {name} into drops below the limit?")
    d_first = sheet.step(
        D_MAX, f"d_max_{tag}", "um", f"Largest intact drop, {name}, first pass",
        why="High critical We and the N2O vapor as the gas, so this is the "
            "worst case.", We_c=We_c, sigma=sigma, rho_g=rho_g, v_rel=v_rel)
    Oh_first = sheet.step(
        OHNESORGE, f"Oh_d_{tag}", "-", f"Ohnesorge number of {name} at the first-pass drop",
        why="Above about 0.1, viscosity starts to raise the critical Weber "
            "number.", mu=mu, rho_l=rho_l, sigma=sigma, d=d_first)
    We_corr = sheet.step(
        WE_OH, f"We_corr_{tag}", "-", f"Critical Weber number of {name} with the Oh correction",
        why="SUSPECTED. It raises the high end by a few percent.",
        We_c=We_c, Oh=Oh_first)
    d_corr = sheet.step(
        D_MAX, f"d_max_corr_{tag}", "um", f"Largest intact drop, {name}, with the Oh correction",
        why="The worst case, with the higher critical Weber number.", key=True,
        We_c=We_corr, sigma=sigma, rho_g=rho_g, v_rel=v_rel)
    Oh_limit = sheet.step(
        OHNESORGE, f"Oh_lim_{tag}", "-", f"Ohnesorge number of {name} at the drop limit",
        why="How much viscosity matters for a drop at the limit.",
        mu=mu, rho_l=rho_l, sigma=sigma, d=d_drop)
    ok = sheet.step(
        DROP_OK, f"ok_drop_{tag}", "-", f"Flow breaks {name} below the limit",
        why="A hard rule, on the worst case with the Oh correction.",
        d_max=d_corr, d_drop=d_drop)
    sheet.check(ok, f"Flow breaks {name} below the limit", 1, within=0, unit="-",
                if_not=f"The N2O flow is too slow or too thin to break {name} "
                       "below the drop limit.")
    answers += [d_corr, Oh_limit]


# ================================================================ not verified

# Guesses and unread sources. Delete a line when the value is measured or sourced.
NOT_VERIFIED = {
    'sigma_eth': 'Paper not read.',
    'sigma_met': 'Paper not read.',
    'mu_eth': 'From a fit seen in a search summary.',
    'mu_met': 'From a fit seen in a search summary.',
    'rho_eth': 'No document cited.',
    'rho_met': 'Typed from memory.',
}
for symbol, todo in NOT_VERIFIED.items():
    sheet.unverified(sheet.value(symbol), todo)

sheet.results(*answers)
sheet.show()
