"""How much propellant does one short test burn use?

An example of a chain. This script takes three numbers from rde_chamber.py.
Run, from the showwork folder:  python3 run.py rde/test_burn
"""
from showwork import Equation, Sheet, Source

sheet = Sheet(
    "Propellant for one test burn",
    "An example of a chain: three numbers come from the chamber script.")

BASICS = Source(
    "Textbook relation",
    "Mass flow and mass fraction relations. No specific book cited.")

TOTAL = Equation(
    "m_burn = mdot * t", "Mass used = mass flow × time", BASICS,
    assumes=["The mass flow stays constant for the full burn"])
SHARE = Equation(
    "m_gas = m_burn * m_part / m_all", "Mass of one gas in the mixture", BASICS)

# ================================================================ inputs

mdot = sheet.use("rde_chamber", "mdot",
                 why="The chamber sets how fast the propellant flows.")
m_H2 = sheet.use("rde_chamber", "m_H2",
                 why="Needed for the share of hydrogen in the mixture.")
m_mix = sheet.use("rde_chamber", "m_mix",
                  why="Needed for the share of hydrogen in the mixture.")
t_burn = sheet.input("t_burn", 1, "s", "Burn time",
                     why="Our choice for a first short test.")

# ================================================================ steps

sheet.section("Propellant", "What must the tanks hold?")
m_burn = sheet.step(TOTAL, "m_burn", "kg", "Total propellant",
                    why="The tanks must hold at least this much.",
                    key=True, mdot=mdot, t=t_burn)
m_fuel = sheet.step(SHARE, "m_fuel", "kg", "Hydrogen used",
                    why="Hydrogen has its own tank.",
                    m_burn=m_burn, m_part=m_H2, m_all=m_mix)

sheet.results(m_burn, m_fuel)
sheet.show()
