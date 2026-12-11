"""Tutorial: how often must you charge the e-bike?

The second script of the tutorial chain. It takes one number from ebike.py.
Run, from the showwork folder:  python3 run.py tutorial/commute
"""
from showwork import Equation, Sheet, Source

sheet = Sheet(
    "How often must you charge?",
    "A chain: the number of trips comes from the e-bike script.")

BASICS = Source("Simple division", "No source is necessary for this one.")
DAYS = Equation("N = n / k", "Days between two charges", BASICS)

n = sheet.use("ebike", "n",
              why="The e-bike script says how many trips one charge gives.")
k = sheet.input("k", 1, "-", "Round trips each day",
                why="Our choice: to class and back one time.")

sheet.section("Charging", "When do we plug it in?")
N = sheet.step(DAYS, "N", "-", "Days between charges",
               why="Then the battery is empty.", key=True, n=n, k=k)

sheet.results(N)
sheet.show()
