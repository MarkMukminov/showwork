"""Tutorial: will the e-bike make it to class and back?

A practice script for the Tutorial page. It has nothing to do with the team's
real work. The physics is real. The bike shop and the friend are made up.
Run, from the showwork folder:  python3 run.py tutorial/ebike
"""
import math

from showwork import Equation, Sheet, Source

sheet = Sheet(
    "Will the e-bike make it?",
    "A practice calculation: how far does an electric bike go on one charge?")

PHYSICS = Source(
    "Basic physics",
    "Rolling resistance, air drag, power, and energy. Standard textbook "
    "relations.")
SHOP = Source(
    "Bike shop flyer (made up)",
    "An invented flyer for this tutorial. It is not a real document.")
FRIEND = Source(
    "A friend's ride (made up)",
    "An invented ride report for this tutorial.")

ROLL = Equation(
    "F_roll = C_r * m * g", "Rolling resistance of the tires", PHYSICS,
    assumes=["The road is flat"])
DRAG = Equation(
    "F_air = 0.5 * rho * CdA * v**2", "Air drag", PHYSICS,
    assumes=["There is no wind"])
POWER = Equation(
    "P = (F_roll + F_air) * v / eta", "Power from the battery", PHYSICS,
    assumes=["The rider does not pedal", "The speed stays constant"])
TIME = Equation("t = E / P", "Ride time on one charge", PHYSICS)
RANGE = Equation("d = v * t", "Distance = speed × time", PHYSICS)
TRIPS = Equation("n = d / (2 * L)", "Round trips on one charge", PHYSICS)

# ================================================================ inputs

E = sheet.input("E", 500, "Wh", "Battery energy",
                why="The size of the battery on the bike.",
                source=SHOP, quote="Big 500 Wh battery!")
m = sheet.input("m", 95, "kg", "Mass of rider and bike",
                why="Our guess: rider, bike, and a heavy backpack.")
g = sheet.input("g", 9.81, "m/s^2", "Gravity",
                why="Standard gravity on Earth.", source=PHYSICS)
v = sheet.input("v", 20, "km/h", "Speed",
                why="Our choice: a relaxed ride to class.")
C_r = sheet.input("C_r", 0.008, "-", "Rolling resistance factor",
                  why="Our guess for city tires. A coast-down test can "
                      "measure it.",
                  bounds=(0.004, 0.012))
CdA = sheet.input("CdA", 0.6, "m^2", "Drag area",
                  why="Our guess for a person who sits upright.",
                  bounds=(0.4, 0.7))
rho = sheet.input("rho", 1.2, "kg/m^3", "Air density",
                  why="Air on a mild day at sea level.", source=PHYSICS)
eta = sheet.input("eta", 0.75, "-", "Motor efficiency",
                  why="Our guess: one quarter of the energy turns into heat.")
L = sheet.input("L", 8, "km", "Distance to class",
                why="One way.")

# ================================================================ steps

sheet.section("Forces", "What holds the bike back?")
F_roll = sheet.step(ROLL, "F_roll", "N", "Tire force",
                    why="Soft tires cost energy at any speed.",
                    C_r=C_r, m=m, g=g)
F_air = sheet.step(DRAG, "F_air", "N", "Air force",
                   why="The air pushes back much harder at high speed.",
                   key=True, rho=rho, CdA=CdA, v=v)

sheet.section("Battery", "How fast does the battery drain?")
P = sheet.step(POWER, "P", "W", "Power from the battery",
               why="Force times speed, plus the motor losses.", key=True,
               F_roll=F_roll, F_air=F_air, v=v, eta=eta)
t = sheet.step(TIME, "t", "h", "Ride time",
               why="The battery lasts this long.", E=E, P=P)

sheet.section("Trip", "Do we get there and back?")
d = sheet.step(RANGE, "d", "km", "Range on one charge",
               why="The main question.", key=True, v=v, t=t)
n = sheet.step(TRIPS, "n", "-", "Round trips on one charge",
               why="A trip is there and back.", key=True, d=d, L=L)

sheet.check(d, "Range vs. the bike shop flyer", 80, within=0.20, unit="km",
            source=SHOP, quote="Go up to 80 km on one charge!", level="warn",
            if_not="The flyer says “up to”, so a lower number is normal.")
sheet.check(d, "Range vs. a friend's real ride", 50, within=0.20, unit="km",
            source=FRIEND, quote="It died after 50 km.",
            if_not="Likely cause: hills and red lights. This script assumes "
                   "a flat road with no stops.")

sheet.results(d, n, P)

# ================================================================ figures

# Traced figures: the equations above draw them.
sheet.plot("Range at each speed", x=v, y=d, over=(10, 35))
sheet.plot("What holds the bike back", x=v, y=[F_roll, F_air], over=(10, 35),
           y_label="Force")
sheet.surface("Range from speed and mass", x=v, y=m, z=d,
              over=((10, 35), (60, 130)))
sheet.table("Common speeds", x=v, y=[P, t, d], at=[12, 16, 20, 24, 28, 32])

# A figure from the code: a made-up route, as plain lists of numbers.
along = [i / 60 for i in range(61)]
east = [6.5 * s for s in along]
north = [2.2 * math.sin(3.1 * s) for s in along]
height = [18 + 34 * math.sin(math.pi * s) ** 2 + 9 * s for s in along]
sheet.path3d("The route to class (made up)", x=east, y=north, z=height,
             x_label="East (km)", y_label="North (km)", z_label="Height (m)",
             note="The range above assumes a flat road. This route is not flat.")
sheet.show()
