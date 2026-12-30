"""Pick standard drills for the RDE injector: one IPA hole for each N2O hole.

The search tries each pair of drills. It takes numbers from rde_sizing.py.
Run, from the showwork folder:  python3 run.py rde/rde_holes
"""
import math

from showwork import Equation, Rule, Sheet, Source, Table

sheet = Sheet(
    "Injector drill sizes",
    "Which standard drills give the flow, the mixture, and a face that fits?")
sheet.require_sources()
sheet.also = {"mm": ("in", 25.4)}

# ================================================================ drills

# Number drills 1 to 80, in inches, in order.
NUMBER = (
    "0.228 0.221 0.213 0.209 0.2055 0.204 0.201 0.199 0.196 0.1935 0.191 0.189 "
    "0.185 0.182 0.18 0.177 0.173 0.1695 0.166 0.161 0.159 0.157 0.154 0.152 "
    "0.1495 0.147 0.144 0.1405 0.136 0.1285 0.12 0.116 0.113 0.111 0.11 0.1065 "
    "0.104 0.1015 0.0995 0.098 0.096 0.0935 0.089 0.086 0.082 0.081 0.0785 "
    "0.076 0.073 0.07 0.067 0.0635 0.0595 0.055 0.052 0.0465 0.043 0.042 0.041 "
    "0.04 0.039 0.038 0.037 0.036 0.035 0.033 0.032 0.031 0.0292 0.028 0.026 "
    "0.025 0.024 0.0225 0.021 0.02 0.018 0.016 0.0145 0.0135")
DRILLS = {f"#{n}": float(x) for n, x in enumerate(NUMBER.split(), start=1)}
for n in range(1, 17):  # fractional drills, 1/64 to 1/4 inch
    g = math.gcd(n, 64)
    DRILLS[f"{n // g}/{64 // g} in"] = n / 64


SIZES = sorted(DRILLS.values())  # inches


def drill_name(thou):
    near = min(DRILLS, key=lambda k: abs(DRILLS[k] * 1000 - thou))
    return f"drill {near}"


def one_pair(d_ox, d_fuel, v):
    """phi, number of pairs, and space between holes (m). Diameters in m."""
    q_ox = v["Cd"] * v["rho_ox"] * math.sqrt(2 * v["dP"] / v["rho_ox"]) * d_ox**2
    q_fuel = (v["Cd"] * v["rho_fuel"] * math.sqrt(2 * v["dP"] / v["rho_fuel"])
              * d_fuel**2)
    q_ox, q_fuel = q_ox * math.pi / 4, q_fuel * math.pi / 4
    phi = v["n_ox"] * v["M_ox"] / (v["M_fuel"] * q_ox / q_fuel)
    count = math.ceil(v["mdot"] / (q_ox + q_fuel))
    space = (math.pi * v["D_mean"] / count
             - d_ox / math.cos(v["theta_ox"])
             - d_fuel / math.cos(v["theta_fuel"])) / 2
    return phi, count, space


def passing(v):
    """For each N2O drill that works: (N2O in, IPA in, pairs, phi, space).

    Smallest N2O drill first. The IPA drill gives the lowest phi from 1.3 up,
    and is not below the smallest IPA drill.
    """
    found = []
    for big in SIZES:
        best = None
        for small in SIZES:
            phi, count, space = one_pair(big * 25.4e-3, small * 25.4e-3, v)
            if (1.3 <= phi <= 1.5 and space >= v["wall"]
                    and small * 25.4e-3 >= v["d_fuel_min"]
                    and (best is None or phi < best[3])):
                best = (big, small, count, phi, space)
        if best:
            found.append(best)
    return found


def first(v):
    found = passing(v)
    if not found:
        raise ValueError("No drill pair fits. Change an angle or the wall.")
    return found[0]


def choose_ox(**v):
    return first(v)[0] * 1000  # thou


def choose_fuel(**v):
    return first(v)[1] * 1000  # thou


def choose_count(mdot, m_ox, m_fuel):
    return math.ceil(mdot / (m_ox + m_fuel))


NEEDS = ("mdot", "dP", "rho_ox", "rho_fuel", "Cd", "D_mean", "wall", "d_fuel_min",
         "theta_ox", "theta_fuel", "n_ox", "M_ox", "M_fuel")

# ================================================================ N2O table

# NIST saturation data. Columns: T (K), P (bar), liquid density, vapor density
# (kg/m^3), liquid enthalpy, vapor enthalpy (kJ/mol).
SAT_TEXT = """
211.58 4.015 1147.9 10.795 2.0608 17.103
216.67 4.989 1131.3 13.261 2.4585 17.202
221.12 5.978 1116.5 15.757 2.8094 17.282
225.15 6.995 1102.8 18.317 3.1297 17.349
228.75 8.008 1090.3 20.873 3.4187 17.404
231.93 8.990 1079.1 23.355 3.6758 17.448
234.95 10.000 1068.3 25.918 3.9215 17.486
237.72 11.000 1058.1 28.468 4.1490 17.518
240.31 12.000 1048.5 31.031 4.3635 17.544
242.74 13.000 1039.3 33.611 4.5668 17.567
245.05 14.000 1030.4 36.208 4.7605 17.585
247.23 15.000 1021.9 38.825 4.9457 17.600
249.31 16.000 1013.7 41.462 5.1235 17.611
251.30 17.000 1005.6 44.122 5.2947 17.620
253.20 18.000 997.85 46.805 5.4599 17.626
255.03 19.000 990.25 49.514 5.6198 17.630
256.79 20.000 982.81 52.249 5.7750 17.631
258.49 21.000 975.54 55.011 5.9257 17.631
260.13 22.000 968.40 57.803 6.0725 17.629
261.71 23.000 961.38 60.625 6.2156 17.624
263.25 24.000 954.48 63.479 6.3554 17.618
264.74 25.000 947.68 66.366 6.4922 17.610
266.19 26.000 940.97 69.288 6.6261 17.601
267.60 27.000 934.34 72.246 6.7574 17.590
268.97 28.000 927.78 75.243 6.8863 17.578
270.30 29.000 921.29 78.278 7.0130 17.564
271.60 30.000 914.85 81.356 7.1376 17.549
272.87 31.000 908.47 84.476 7.2603 17.532
274.11 32.000 902.13 87.641 7.3812 17.514
275.33 33.000 895.82 90.854 7.5005 17.494
276.51 34.000 889.55 94.116 7.6183 17.473
277.67 35.000 883.30 97.429 7.7347 17.451
278.81 36.000 877.08 100.80 7.8498 17.427
279.92 37.000 870.86 104.22 7.9637 17.402
281.02 38.000 864.65 107.71 8.0766 17.376
282.09 39.000 858.45 111.25 8.1884 17.348
283.14 40.000 852.24 114.86 8.2994 17.319
284.17 41.000 846.02 118.55 8.4096 17.288
285.18 42.000 839.79 122.30 8.5190 17.256
286.18 43.000 833.54 126.13 8.6278 17.223
287.15 44.000 827.26 130.05 8.7361 17.187
288.11 45.000 820.94 134.05 8.8440 17.150
289.06 46.000 814.59 138.14 8.9515 17.112
289.99 47.000 808.19 142.33 9.0587 17.072
290.90 48.000 801.73 146.62 9.1658 17.030
291.80 49.000 795.20 151.03 9.2728 16.986
292.69 50.000 788.60 155.56 9.3799 16.940
"""
SAT_ROWS = [line.split() for line in SAT_TEXT.split("\n") if line]
SAT_COLUMNS = ["Temperature (K)", "Pressure (bar)", "Liquid density (kg/m³)",
               "Vapor density (kg/m³)", "Liquid enthalpy (kJ/mol)",
               "Vapor enthalpy (kJ/mol)"]
SAT = [[float(x) for x in row] for row in SAT_ROWS]


def interp(x, at, column):
    """A straight line between the two nearest rows of the table."""
    for low, high in zip(SAT, SAT[1:]):
        if low[at] <= x <= high[at]:
            part = (x - low[at]) / (high[at] - low[at])
            return low[column] + part * (high[column] - low[column])
    raise ValueError(f"{x:g} is outside the N2O table (4 to 50 bar).")


# ================================================================ sources

NIST = Source(
    "NIST WebBook",
    "NIST Chemistry WebBook, fluid properties of nitrous oxide, saturation "
    "curve, 4 to 50 bar. The rows at 4 to 9 bar were added on 2026-12-18 for the lower chamber pressure.",
    url="https://webbook.nist.gov/chemistry/fluid/")
TEAM = Source(
    "Team relation",
    "Flow and geometry relations that the team wrote down. No specific book cited.")

WIKI = Source(
    "Wikipedia drill table", "Wikipedia, Drill bit sizes.",
    url="https://en.wikipedia.org/wiki/Drill_bit_sizes")

# The page shows these lists, with the row that the script uses.
DRILL_TABLE = Table(
    "Number drills and fractional drills", ["Drill", "Size (thou)"],
    [[name, inches * 1000]
     for name, inches in sorted(DRILLS.items(), key=lambda d: d[1])],
    key="Size (thou)", source=WIKI)


def n2o_table(column):
    return Table("N2O on its boiling line", SAT_COLUMNS, SAT_ROWS,
                 key=SAT_COLUMNS[column], source=NIST)


def pick_at_pressure(left, name, pressure, column, unit, label):
    """A step that reads one column of the table at one pressure."""
    def choose(**v):
        return interp(v[pressure] / 1e5, 1, column)

    return Rule(left, [pressure], choose, unit, label, NIST,
                assumes=["A straight line between two table rows"],
                table=n2o_table(column))


def choose_h_tank(T_tank):
    return interp(T_tank, 0, 4)


H_TANK = Rule("h_tank", ["T_tank"], choose_h_tank, "kJ/mol",
              "Enthalpy of the liquid in the tank", NIST,
              table=n2o_table(4))
QUALITY = Equation(
    "x = (h_tank - h_l) / (h_v - h_l)", "Gas share of the mass", TEAM,
    assumes=["The valve adds no heat, so the enthalpy stays the same",
             "Gas and liquid have the same temperature"])
QUALITY_C = Equation(
    "x_c = (h_tank - h_lc) / (h_vc - h_lc)", "Gas share in the chamber", TEAM,
    assumes=["No heat from the walls or the hot gas"])
MIX_FEED = Equation(
    "rho_ox = 1 / (x / rho_v + (1 - x) / rho_l)",
    "N2O density before the injector", TEAM,
    assumes=["Gas and liquid move together as one fluid"])
MIX_CHAMBER = Equation(
    "rho_oxc = 1 / (x_c / rho_vc + (1 - x_c) / rho_lc)",
    "N2O density at chamber pressure", TEAM,
    assumes=["Gas and liquid move together as one fluid"])

# ================================================================ equations

SPEED_OX = Equation(
    "v_ox = sqrt(2 * dP / rho_ox)", "N2O jet speed", TEAM,
    assumes=["No density change through the hole",
             "A flashing jet of gas and liquid passes less than this"])
DROP_FUEL = Equation(
    "dP_fuel = dP * (d_fuel_eq / d_fuel)**4", "Pressure drop across the IPA holes", TEAM,
    assumes=["Each IPA hole passes the same flow as the drill that works at the N2O "
             "drop, so the mixture and the number of pairs do not change",
             "The same Cd for both hole sizes. The smaller hole is longer in "
             "diameters, so its Cd may be lower and the real drop higher"])
FEED_FUEL = Equation(
    "P_feed_ip = P1 + dP_fuel", "IPA pressure before the holes", TEAM)
SPEED_FUEL = Equation(
    "v_fuel = sqrt(2 * dP_fuel / rho_fuel)", "IPA jet speed", TEAM)
PARTICLE = Equation(
    "d_part = d_fuel / k_filter", "Coarsest filter for the IPA hole", TEAM)
FILTER_OK = Rule("ok_filter", ["filter_ip", "d_part"],
                 lambda filter_ip, d_part: 1.0 if filter_ip <= d_part else 0.0, "-",
                 "1 if the filter is fine enough for the IPA hole", TEAM)
FLOW_OX = Equation(
    "m_ox = Cd * rho_ox * v_ox * pi * d_ox**2 / 4", "Flow of one N2O hole", TEAM)
FLOW_FUEL = Equation(
    "m_fuel = Cd * rho_fuel * v_fuel * pi * d_fuel**2 / 4",
    "Flow of one IPA hole", TEAM)
RATIO = Equation("OF = m_ox / m_fuel", "O/F mass ratio of one pair", TEAM)
RATIO_AGAIN = Equation(
    "OF = sqrt(rho_ox / rho_fuel) * (d_ox / d_fuel_eq)**2",
    "O/F from the diameters only", TEAM,
    assumes=["The same pressure drop and Cd for both holes"])
PHI = Equation(
    "phi = n_ox * M_ox / (M_fuel * OF)", "Equivalence ratio", TEAM)
TOTAL = Equation(
    "mdot_real = N * (m_ox + m_fuel)", "Flow of all the pairs", TEAM)
PITCH = Equation(
    "pitch = pi * D_mean / N", "Room for each pair on one circle", TEAM)
SPACE = Equation(
    "space = (pitch - d_ox / cos(theta_ox) - d_fuel / cos(theta_fuel)) / 2",
    "Space between holes", TEAM,
    assumes=["One row of pairs, with equal space between all holes",
             "Each hole tilts along the circle, so it opens as an ellipse",
             "The tilt does not change the flow through a hole"])
PICK_OX = Rule(
    "d_ox", NEEDS, choose_ox, "thou", "Smallest N2O drill that works", TEAM,
    assumes=["phi from 1.3 to 1.5", "Space between holes not below the wall",
             "IPA drill not below the smallest IPA drill"],
    tag=drill_name, table=DRILL_TABLE)
PICK_FUEL = Rule(
    "d_fuel_eq", NEEDS, choose_fuel, "thou",
    "IPA drill that keeps phi nearest 1.3 from above, at the N2O pressure drop", TEAM,
    tag=drill_name,
    table=DRILL_TABLE)
COUNT = Rule(
    "N", ("mdot", "m_ox", "m_fuel"), choose_count, "-",
    "Number of pairs, rounded up", TEAM)
EXTRA = Equation("extra = mdot_real - mdot", "Flow above the target", TEAM)

PEGASUS = Source(
    "ARIS PEGASUS report",
    "ARIS PEGASUS Final Report, Combustion Chamber Documentation. It cites "
    "Bykovskii, Zhdan, Vedernikov, Continuous spin detonations, J. Propulsion "
    "and Power 22(6), 2006. The team read that paper on 2026-12-19. See the source below.",
    file="sources/pegasus_report.pdf")
BYKOVSKII = Source(
    "Bykovskii 2006",
    "F. A. Bykovskii, S. A. Zhdan, E. F. Vedernikov, Continuous spin "
    "detonations, Journal of Propulsion and Power 22(6):1204-1216, 2006. "
    "The team read the whole paper on 2026-12-19. Its fill rule, "
    "h = (12 ± 5)a, is a fit to tests with gas mixtures. The cell width a is "
    "the value at the mean chamber pressure. The paper says that fine drops "
    "and fast mixing lower the critical height, but it gives no number.",
    file="sources/bykovskii_2006.pdf")
CAO_CURVED = Source(
    "Cao 2025, curved channel",
    "L. Cao, K. Wang, W. Fan, Propagation characteristics of stable "
    "detonation waves in curved channels with the lateral expansion effect, "
    "Physics of Fluids 37, 016137 (2025), doi 10.1063/5.0246300. "
    "Ethylene, oxygen and nitrogen in a semi-confined curved channel.",
    file="sources/cao_2025_curved_channel.pdf")
CAO_RADIAL = Source(
    "Cao 2025, radial expansion",
    "L. Cao, K. Wang, Z. Jiao, Z. Zhang, W. Fan, Propagation of detonation "
    "waves influenced by radial expansion on inner side in curved channels, "
    "Chinese Journal of Aeronautics 39(5):103936, doi "
    "10.1016/j.cja.2025.103936. Ethylene, oxygen and nitrogen in a disk "
    "chamber with injection from the outer side and no inner wall.",
    file="sources/cao_2025_radial_expansion.pdf")
QUINLAN = Source(
    "Quinlan 2026",
    "H. Quinlan, P. E. DeHart, A. Sarimento, T. Rezzag, K. Ahmed, Experimental "
    "Validation of a Simple Model for Air-Breathing Rotating Detonation "
    "Engines, AIAA SciTech 2026 Forum, AIAA 2026-2418. Gaseous hydrogen and "
    "air, doi 10.2514/6.2026-2418.",
    file="sources/quinlan_2026.pdf")
BANDYOPADHYAY = Source(
    "Bandyopadhyay 2010, surface tension of alcohols",
    "G. K. Bandyopadhyay, S. Dutta, S. C. Lahiri, Zeitschrift fur Physikalische "
    "Chemie 224, 729-742 (2010), doi 10.1524/zpch.2010.5417. Pure 2-propanol, "
    "298 K. We have only seen the value in a search summary. The paper has not "
    "been read.",
    url="https://doi.org/10.1524/zpch.2010.5417")
WANG = Source(
    "Wang 2023, kerosene layers",
    "F. Wang, C. Weng, H. Zhang, Semi-confined layered kerosene/air "
    "two-phase detonations bounded by nitrogen gas, Combustion and Flame 258, "
    "113104 (2023), doi 10.1016/j.combustflame.2023.113104. A numerical "
    "study, not a test. It uses kerosene drops in air.",
    file="sources/wang_2023_kerosene_layered.pdf")

BYK_QUOTE = ("The last formula correlates well with the experimental data "
             "obtained for gas mixtures when the detonation-cell size (based "
             "on the mean pressure in the chamber) of the concerned mixture "
             "is taken as a.")
WANG_QUOTE = ("layered detonations can propagate at a droplet size of 5, 10, "
              "and 20 μm, while it fails when the droplet size is increased "
              "to 40 μm")


def yes_no(n):
    return "met" if n else "NOT met"


def choose_thrust(F_real, F):
    return 1.0 if F_real >= F else 0.0


def choose_drop(d_max, d_drop):
    return 1.0 if d_max <= d_drop else 0.0


def choose_flux(G, G_min):
    return 1.0 if G >= G_min else 0.0


def choose_fill(h_fill, h_min):
    return 1.0 if h_fill >= h_min else 0.0


def choose_gap_hole(w, w_hole):
    return 1.0 if w >= w_hole * (1 - 1e-12) else 0.0  # equal sizes in thou pass


THRUST = Equation("F_real = mdot_real * Isp * g0",
                  "Thrust with the real total flow", TEAM)
PRESSURE = Equation("P_real = mdot_real * cstar / A_t",
                    "Chamber pressure with the real total flow", TEAM)
DENSITY = Equation(
    "rho_mix = (m_ox + m_fuel) / (m_ox / rho_oxc + m_fuel / rho_fuel)",
    "Density of the fresh mixture", TEAM,
    assumes=["The IPA stays as liquid drops"])
PERIOD = Equation("t_wave = pi * D_mean / D", "Time between wave passes", TEAM,
                  assumes=["One wave"])
FILL = Equation(
    "h_fill = mdot_real * t_wave / (rho_mix * pi * D_mean * w)",
    "Height of fresh mixture when the wave returns", TEAM,
    assumes=["The mixture fills the whole gap at an even speed"])
FILL_MIN = Equation("h_min = n_fill * cell", "Smallest fill height",
                    BYKOVSKII, where="page 1208, Eq. 3", quote=BYK_QUOTE)
HOLE_GAP = Equation(
    "w_hole = d_ox + 2 * wall", "Smallest gap that holds the N2O hole", TEAM,
    assumes=["One row of holes in the middle of the gap",
             "A wall on each side of the N2O hole",
             "The IPA hole is not wider than the N2O hole"])
REL_SPEED = Equation(
    "v_rel = sqrt(v_ox**2 + v_fuel**2 - 2 * v_ox * v_fuel * cos(theta_fuel - theta_ox))",
    "Speed of the N2O gas past an IPA drop", TEAM,
    assumes=["Both jets lie in one plane (law of cosines on the two velocities)",
             "The drop still moves at the speed of the IPA jet. A drop speeds up "
             "toward the gas, so this is the largest relative speed",
             "The gas moves at the speed of the N2O jet"])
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
FLUX = Equation("G = mdot_real / (pi * D_mean * w)",
                "Total flow over the open area of the ring", TEAM)
FLUX_OK = Rule("ok_flux", ["G", "G_min"], choose_flux, "-",
               "1 if the mass flux reaches the minimum", QUINLAN)
P_PART = Equation("P_part = P_real / P1", "Real over target pressure", TEAM)
FILL_PART = Equation("part = h_fill / h_min", "Part of the fill rule met", TEAM)
THRUST_OK = Rule("ok_thrust", ["F_real", "F"], choose_thrust, "-",
                 "1 if the thrust reaches the target", TEAM, tag=yes_no)
GAP_HOLE_OK = Rule("ok_gap_hole", ["w", "w_hole"], choose_gap_hole, "-",
                   "1 if the gap holds the N2O hole and its walls", TEAM,
                   tag=yes_no)
DROP_OK = Rule("ok_drop", ["d_max", "d_drop"], choose_drop, "-",
               "1 if the gas flow breaks the drops below the limit", TEAM)
FILL_OK = Rule("ok_fill", ["h_fill", "h_min"], choose_fill, "-",
               "1 if the fill height holds the cells", BYKOVSKII, tag=yes_no)

# ================================================================ inputs

mdot = sheet.use("rde_sizing", "mdot", why="The flow that the holes must pass.")
dP = sheet.use("rde_sizing", "dP_inj", why="The drop across the N2O holes. The IPA holes "
                                            "get their own drop below.")
D_mean = sheet.use("rde_sizing", "D_mean", why="One row of pairs on this circle.")
n_ox = sheet.use("rde_sizing", "n_ox", why="For the equivalence ratio.")
M_ox = sheet.use("rde_sizing", "M_ox", why="For the equivalence ratio.")
M_fuel = sheet.use("rde_sizing", "M_fuel", why="For the equivalence ratio.")

P_feed = sheet.use("rde_sizing", "P_feed", why="N2O pressure before the holes.")
P1 = sheet.use("rde_sizing", "P1", why="The chamber pressure target.")
T_tank = sheet.input(
    "T_tank", 292.69, "K", "N2O tank temperature",
    why="The last row of the table, about room temperature. Measure it.",
    bounds=(273, 292.69))
rho_fuel = sheet.input(
    "rho_fuel", 785, "kg/m^3", "Liquid IPA density",
    why="Handbook value. No source read yet.")
Cd = sheet.input(
    "Cd", 0.5, "-", "Discharge coefficient",
    why="Educated guess from our past systems. Team decision 2026-12-16: the "
        "N2O is two-phase at the holes, so no table gives Cd. The team will "
        "measure it with a flow test. The N2O inlets are chamfered, which "
        "raises Cd. One paper (Waxman et al., AIAA 2013-3636, not filed in "
        "sources/) reports about 20% more flow with chamfered or rounded "
        "inlets. The IPA inlets have no chamfer, which gives a lower Cd.")
wall = sheet.input(
    "wall", 10, "thou", "Smallest wall between holes",
    why="Our choice. The gap is the N2O drill plus two walls of this size.")
d_fuel_min = sheet.input(
    "d_fuel_min", 16, "thou", "Smallest IPA drill in the pair search",
    why="It only steers the search for the N2O drill and the number of pairs. 16 "
        "thou gives 105 pairs, which the team kept on 2026-12-28. The real IPA hole "
        "is a separate input. History, team decision 2026-12-16: drill the small hole through a web of 1.5 "
        "to 2 mm only, after a counterbore from the manifold side. The hole is "
        "then about 5 diameters long, so a 16 thou carbide drill can make it. "
        "Test on a coupon first. A smaller hole is too hard to drill.")
d_fuel = sheet.input(
    "d_fuel", 12, "thou", "IPA hole",
    why="Team decision 2026-12-28: 12 thou, cut by EDM, with a filter at the engine. "
        "The same IPA flow through a smaller hole gives a faster jet. In our jet "
        "simulation, a layer of 5 to 7 cells then has enough fuel to burn, against 3 "
        "to 4 cells with 16 thou holes. The simulation is not checked against a test. "
        "Cut a coupon first and flow filtered IPA through it.")
filter_ip = sheet.input(
    "filter_ip", 100, "um", "IPA filter rating, absolute",
    why="Team decision 2026-12-28: a filter right at the engine. Particles that come "
        "loose after the filter still reach the holes, so keep that path short, clean "
        "it, and flush it before the plate goes on. Candidate: McMaster 9811K67, 1/4 NPT, "
        "brass, 100 um, 2,000 psi. Not checked yet: its flow rating and its price.")
k_filter = sheet.input(
    "k_filter", 3, "-", "IPA hole over the filter rating, at least",
    why="Our rule of thumb. A particle of a third of the hole can still pass, and "
        "two or three together can block it. No source read yet.")
theta_ox = sheet.input(
    "theta_ox", 0, "deg", "N2O hole tilt from straight",
    why="Team decision 2026-12-16: a doublet with the N2O straight. N2O carries "
        "about 14 times more momentum than the IPA, so the sideways push of a "
        "tilted IPA jet turns the spray only about 3 degrees. Straight holes "
        "in a flat plate need no fixture.")
theta_fuel = sheet.input(
    "theta_fuel", 45, "deg", "IPA hole tilt from straight",
    why="Team decision 2026-12-16: the IPA hole is tilted so that it meets the "
        "N2O jet. Cut a flat at the entry, square to the hole axis, with an "
        "end mill before the drill. Use 0 for a straight hole.")

# ================================================================ steps

sheet.section("N2O state", "How much of the N2O is gas, and how dense is it?")
h_tank = sheet.step(H_TANK, "h_tank", "kJ/mol", "Tank liquid enthalpy",
                    why="The energy that the flow carries from the tank.",
                    T_tank=T_tank)


def state(P, end, quality, mix, symbol, label, where):
    """Gas share and density of the N2O at one pressure."""
    got = {}
    for name, column, unit, what in (
            ("rho_l", 2, "kg/m^3", "Liquid density"),
            ("rho_v", 3, "kg/m^3", "Vapor density"),
            ("h_l", 4, "kJ/mol", "Liquid enthalpy"),
            ("h_v", 5, "kJ/mol", "Vapor enthalpy")):
        full = name + end
        got[full] = sheet.step(
            pick_at_pressure(full, P.symbol, P.symbol, column, unit,
                             f"{what} {where}"),
            full, unit, f"{what} {where}", why="Read from the table.",
            **{P.symbol: P})
    x = sheet.step(quality, "x" + end.replace("c", "_c"), "-",
                   f"Gas share {where}", why="The part that boils off.",
                   h_tank=h_tank,
                   **{"h_l" + end: got["h_l" + end],
                      "h_v" + end: got["h_v" + end]})
    return sheet.step(mix, symbol, "kg/m^3", label, key=True,
                      why="Gas and liquid together.",
                      **{x.symbol: x, "rho_l" + end: got["rho_l" + end],
                         "rho_v" + end: got["rho_v" + end]})


rho_ox = state(P_feed, "", QUALITY, MIX_FEED, "rho_ox",
               "N2O density before the injector", "before the injector")
rho_oxc = state(P1, "c", QUALITY_C, MIX_CHAMBER, "rho_oxc",
                "N2O density at chamber pressure", "in the chamber")
T_feed = sheet.step(
    pick_at_pressure("T_feed", P_feed.symbol, P_feed.symbol, 0, "K",
                     "N2O temperature before the injector"),
    "T_feed", "K", "N2O temperature before the injector",
    why="The boiling temperature at the feed pressure. The plenum and its O-rings "
        "get this cold while the N2O flows.", **{P_feed.symbol: P_feed})

sheet.section("Drills", "Which drill does each hole need?")
given = dict(mdot=mdot, dP=dP, rho_ox=rho_ox, rho_fuel=rho_fuel, Cd=Cd,
             D_mean=D_mean, wall=wall, d_fuel_min=d_fuel_min, theta_ox=theta_ox,
             theta_fuel=theta_fuel, n_ox=n_ox, M_ox=M_ox, M_fuel=M_fuel)
d_ox = sheet.step(PICK_OX, "d_ox", "thou", "N2O drill",
                  why="Small holes give more pairs around the circle.",
                  key=True, **given)
d_fuel_eq = sheet.step(PICK_FUEL, "d_fuel_eq", "thou", "IPA drill at the N2O pressure drop",
                       why="We run rich of 1.3, not lean. It sets the IPA flow of one "
                           "pair. The real IPA hole is smaller and needs more pressure.",
                       **given)

sheet.section("IPA pressure", "How much pressure pushes the same IPA through the smaller hole?")
dP_fuel = sheet.step(DROP_FUEL, "dP_fuel", "bar", "Pressure drop across the IPA holes",
                     why="The flow stays, so the drop rises with the fourth power of the "
                         "diameter ratio.", key=True,
                     dP=dP, d_fuel_eq=d_fuel_eq, d_fuel=d_fuel)
P_feed_ip = sheet.step(FEED_FUEL, "P_feed_ip", "bar", "IPA pressure before the holes",
                       why="The IPA plenum must hold this pressure. Line losses come on top.",
                       key=True, P1=P1, dP_fuel=dP_fuel)
d_part = sheet.step(PARTICLE, "d_part", "um", "Coarsest filter for the IPA hole",
                    why="A clogged IPA hole leaves an N2O stream with no fuel.",
                    d_fuel=d_fuel, k_filter=k_filter)
ok_filter = sheet.step(FILTER_OK, "ok_filter", "-", "Filter protects the IPA holes",
                       why="A hard rule.", filter_ip=filter_ip, d_part=d_part)
sheet.check(ok_filter, "Filter protects the IPA holes", 1, within=0, unit="-",
            if_not="The filter lets particles through that can block an IPA hole.")

sheet.section("One pair", "What flows through one N2O hole and one IPA hole?")
v_ox = sheet.step(SPEED_OX, "v_ox", "m/s", "N2O jet speed",
                  why="Sets the flow of one hole.", dP=dP, rho_ox=rho_ox)
v_fuel = sheet.step(SPEED_FUEL, "v_fuel", "m/s", "IPA jet speed",
                    why="Sets the flow of one hole.", dP_fuel=dP_fuel, rho_fuel=rho_fuel)
m_ox = sheet.step(FLOW_OX, "m_ox", "kg/s", "N2O flow of one hole",
                  why="One of the two flows of a pair.",
                  Cd=Cd, rho_ox=rho_ox, v_ox=v_ox, d_ox=d_ox)
m_fuel = sheet.step(FLOW_FUEL, "m_fuel", "kg/s", "IPA flow of one hole",
                    why="The other flow of a pair.",
                    Cd=Cd, rho_fuel=rho_fuel, v_fuel=v_fuel, d_fuel=d_fuel)

sheet.section("Mixture", "Is phi inside 1.3 to 1.5?")
OF = sheet.step(RATIO, "OF", "-", "O/F mass ratio",
                why="The two hole flows set it.", m_ox=m_ox, m_fuel=m_fuel)
sheet.check(OF, "Same ratio from the diameters only", RATIO_AGAIN, within=0.001,
            rho_ox=rho_ox, rho_fuel=rho_fuel, d_ox=d_ox, d_fuel_eq=d_fuel_eq)
phi = sheet.step(PHI, "phi", "-", "Equivalence ratio",
                 why="The team accepts 1.3 to 1.5.", key=True,
                 n_ox=n_ox, M_ox=M_ox, M_fuel=M_fuel, OF=OF)
sheet.check(phi, "Inside 1.3 to 1.5", 1.4, within=0.1 / 1.4, unit="-",
            if_not="The drill pair gives a mixture outside the range.")

sheet.section("Face", "How many pairs, and how much space between holes?")
N = sheet.step(COUNT, "N", "-", "Number of pairs",
               why="Rounded up, so the flow is not below the target.", key=True,
               mdot=mdot, m_ox=m_ox, m_fuel=m_fuel)
mdot_real = sheet.step(TOTAL, "mdot_real", "kg/s", "Real total flow",
                       why="More than the target because N is a whole number.",
                       N=N, m_ox=m_ox, m_fuel=m_fuel)
extra = sheet.step(EXTRA, "extra", "kg/s", "Flow above the target",
                   why="The cost of a whole number of pairs.",
                   mdot_real=mdot_real, mdot=mdot)
pitch = sheet.step(PITCH, "pitch", "mm", "Pitch of the pairs",
                   why="The room that each pair has.", D_mean=D_mean, N=N)
space = sheet.step(SPACE, "space", "thou", "Space between holes",
                   why="It must not be below the smallest wall.", key=True,
                   pitch=pitch, d_ox=d_ox, d_fuel=d_fuel,
                   theta_ox=theta_ox, theta_fuel=theta_fuel)

# ================================================================ all pairs

rows = passing({k: v.si for k, v in given.items()})
sheet.table(
    "Other drill pairs that work, smallest N2O drill first",
    {"N2O": [f"{drill_name(r[0] * 1000)}, {r[0] * 1000:g} thou" for r in rows],
     "IPA": [f"{drill_name(r[1] * 1000)}, {r[1] * 1000:g} thou" for r in rows],
     "Pairs": [r[2] for r in rows], "phi": [round(r[3], 3) for r in rows],
     "Space between holes (thou)": [round(r[4] / 25.4e-6, 1) for r in rows]},
    note="Drill sizes are from the Wikipedia page Drill bit sizes. "
         "The table uses the official values, and a sweep does not move it.")

sheet.section("Requirements", "Does the design keep each hard rule?")
F = sheet.use("rde_sizing", "F", why="The thrust target.")
Isp = sheet.use("rde_sizing", "Isp", why="From the exit.")
g0 = sheet.use("rde_sizing", "g0", why="Standard gravity.")
cstar = sheet.use("rde_sizing", "cstar", why="From CEA.")
A_t = sheet.use("rde_sizing", "A_t", why="The machined throat.")
D = sheet.use("rde_sizing", "D", why="The wave speed.")
w = sheet.use("rde_sizing", "w", why="The annulus gap.")
cell = sheet.use("rde_sizing", "cell_liq",
                 why="Gas estimate times the liquid factor. Still not measured.")
n_fill = sheet.input(
    "n_fill", 7, "-", "Cells that the fill height must hold",
    why="Team decision 2026-12-19: 7 cells is the floor, not a margin. It is "
        "the low end of Bykovskii (12 ± 5 cells). It also matches the 7.03 to "
        "8.12 cells that Cao found in a curved channel with a free top "
        "surface. It replaces the 5 cells of 2026-12-16. The rule is a fit to "
        "gas mixtures, with the cell at the mean chamber pressure. Our cell "
        "is the gas value, and liquid fuel gives larger cells. Cao found 8.77 "
        "cells for a disk chamber with no inner wall. Our ring has an inner "
        "wall, so that value is a warning below.",
    source=BYKOVSKII, quote=BYK_QUOTE, bounds=(7, 17))
d_drop = sheet.input(
    "d_drop", 35, "um", "Largest IPA drop diameter",
    why="Team decision 2026-12-19. Wang tested kerosene drops of 5, 10, 20 "
        "and 40 µm in air. Detonation held at 5, 10 and 20 µm and failed at "
        "40 µm. Nobody tested 35 µm. At a gas equivalence ratio below 0.8, "
        "Wang found that only 5 µm drops worked. Almost all of our IPA stays "
        "liquid, so our gas ratio is far below 0.8. The injector must make "
        "drops below this size. The script does not calculate the drop size.",
    source=WANG, quote=WANG_QUOTE, bounds=(5, 40))

F_real = sheet.step(THRUST, "F_real", "N", "Real thrust",
                    why="With a whole number of pairs.", key=True,
                    mdot_real=mdot_real, Isp=Isp, g0=g0)
ok_thrust = sheet.step(THRUST_OK, "ok_thrust", "-", "Thrust reaches the target",
                       why="A hard rule.", F_real=F_real, F=F)
sheet.check(ok_thrust, "Thrust reaches the target", 1, within=0, unit="-",
            if_not="The thrust is below the target.")

P_real = sheet.step(PRESSURE, "P_real", "bar", "Real chamber pressure",
                    why="The real flow through the machined throat.",
                    mdot_real=mdot_real, cstar=cstar, A_t=A_t)
P_part = sheet.step(P_PART, "P_part", "-", "Real over target pressure",
                    why="1 is exactly the target.", P_real=P_real, P1=P1)
sheet.check(P_part, "Chamber pressure within 5% of the target", 1,
            within=0.05, unit="-",
            if_not="The flow and the throat do not give the chamber pressure.")

G_min = sheet.input(
    "G_min", 200, "kg/(m^2*s)", "Smallest mass flux for detonation",
    why="Page 4 takes 200 as the minimum stable value for a ring chamber, from "
        "earlier tests that it does not name. It is a design assumption for "
        "hydrogen and air, not a measured limit for IPA and N2O. It is needed, "
        "but it is not enough: their ring engine was run at 200 to 400 and only "
        "deflagrated, and they blame a gap that was too small. Their hollow "
        "engine held one wave at 370 to 412.",
    source=QUINLAN,
    quote="This minimum mass flux was taken as 200 kg/s-m2, derived from "
          "previous experimentation.")
G = sheet.step(FLUX, "G", "kg/(m^2*s)", "Mass flux in the ring",
               why="Flow per open area. It is the same as density times speed.",
               key=True, mdot_real=mdot_real, D_mean=D_mean, w=w)
ok_flux = sheet.step(FLUX_OK, "ok_flux", "-", "Mass flux reaches the minimum",
                     why="A minimum only. A pass does not show that a wave holds.",
                     G=G, G_min=G_min)
sheet.check(ok_flux, "Mass flux reaches the minimum", 1, within=0, unit="-",
            if_not="The flow is too small for this ring area. Raise the flow, "
                   "or use a smaller ring or gap.")

rho_mix = sheet.step(DENSITY, "rho_mix", "kg/m^3", "Fresh mixture density",
                     why="Sets how fast the fill level rises.",
                     m_ox=m_ox, m_fuel=m_fuel, rho_oxc=rho_oxc,
                     rho_fuel=rho_fuel)
t_wave = sheet.step(PERIOD, "t_wave", "s", "Time between wave passes",
                    why="The time to fill.", D_mean=D_mean, D=D)
h_fill = sheet.step(FILL, "h_fill", "mm", "Fill height",
                    why="Fresh mixture that the wave finds.", key=True,
                    mdot_real=mdot_real, t_wave=t_wave, rho_mix=rho_mix,
                    D_mean=D_mean, w=w)
h_min = sheet.step(FILL_MIN, "h_min", "mm", "Smallest fill height",
                   why="From the cell rule.", n_fill=n_fill, cell=cell)
part = sheet.step(FILL_PART, "part", "-", "Part of the fill rule met",
                  why="1 or more passes.", h_fill=h_fill, h_min=h_min)
ok_fill = sheet.step(FILL_OK, "ok_fill", "-", "Fill height holds the cells",
                     why="A hard rule.", h_fill=h_fill, h_min=h_min)
sheet.check(ok_fill, "Fill height holds the cells", 1, within=0, unit="-",
            if_not="The wave finds too little fresh mixture.")
sheet.check(
    n_fill, "Fill rule vs. a curved channel (Cao 2025)", 7.03, within=0.05,
    unit="-", source=CAO_CURVED, level="warn",
    quote="the minimum detonable mixture height is equivalent to "
          "7.03–8.12 times of the average cell width",
    if_not="The fill rule is below the lowest height that Cao found for "
           "stable propagation in a curved channel.")
sheet.check(
    n_fill, "Fill rule vs. radial expansion on the inner side (Cao 2025)",
    8.77, within=0.05, unit="-", source=CAO_RADIAL, level="warn",
    quote="the minimum mixture height is equivalent to 8.77 times the "
          "average cell width",
    if_not="Cao found 8.77 cells for a chamber with no inner wall. Our ring "
           "has an inner wall, so this is a warning and not the rule. If the "
           "flow expands toward the center, use 9 cells.")
sheet.check(
    d_drop, "Drop limit vs. the largest drop that held (Wang 2023)", 20,
    within=0.1, unit="um", source=WANG, quote=WANG_QUOTE, level="warn",
    if_not="Nobody tested a drop between 20 and 40 µm. Wang used kerosene in "
           "air at a gas equivalence ratio of 0.8. Ours is much lower.")
sheet.check(
    d_drop, "Drop limit vs. the PEGASUS injector requirement", 15,
    within=0.1, unit="um", source=PEGASUS, level="warn",
    quote="the Sauter Mean Diameter of the droplets is smaller than 15",
    if_not="PEGASUS asks for a Sauter mean diameter below 15 µm.")

sigma = sheet.input(
    "sigma", 0.02031, "N/m", "Surface tension of isopropanol",
    why="Pure 2-propanol at 298 K, 20.31 mN/m. The paper is not read yet, and "
        "the 290 K value is a little higher. Ethanol and methanol are about 22 "
        "mN/m.",
    source=BANDYOPADHYAY)
We_lo = sheet.input(
    "We_lo", 9, "-", "Critical Weber number, optimistic",
    why="SUSPECTED, NOT CONFIRMED. A search summary of papers that we have not "
        "read reports about 9.4 for dodecane in pressurized air, which has a "
        "lower liquid to gas density ratio, and about 12 to 14 for water in "
        "air. Nobody has measured isopropanol in N2O. The optimistic value gives the "
        "smallest d_max.", bounds=(9, 12))
We_hi = sheet.input(
    "We_hi", 12, "-", "Critical Weber number, conservative",
    why="SUSPECTED, NOT CONFIRMED. See the optimistic value. This one gives the "
        "largest d_max, so it is the worst case for the drop limit.",
    bounds=(9, 14))

sheet.section("Drop breakup", "Does the N2O flow break the IPA into drops that are small enough?")
v_rel = sheet.step(REL_SPEED, "v_rel", "m/s", "N2O speed past the IPA jet",
                   why="The two jets meet at an angle, so the speeds subtract as "
                       "vectors.", key=True,
                   v_ox=v_ox, v_fuel=v_fuel, theta_fuel=theta_fuel, theta_ox=theta_ox)
rho_vc = sheet.value("rho_vc")
d_max_best = sheet.step(D_MAX, "d_max_best", "um", "Largest intact drop, optimistic",
                        why="Low critical We, and the dense N2O mixture of the "
                            "chamber as the gas.",
                        We_c=We_lo, sigma=sigma, rho_g=rho_oxc, v_rel=v_rel)
d_max = sheet.step(D_MAX, "d_max", "um", "Largest intact drop, conservative",
                   why="High critical We, and only the N2O vapor as the gas. "
                       "Both choices make the drop larger.", key=True,
                   We_c=We_hi, sigma=sigma, rho_g=rho_vc, v_rel=v_rel)
mu_fuel = sheet.input(
    "mu_fuel", 0.00262, "Pa*s", "Viscosity of isopropanol at 290 K",
    why="From a fit that we have only seen in a search summary: 4.0652 mPa.s "
        "times exp(-0.026 x 16.85) at 16.85 °C. It is not a measured value and "
        "the fit overstates ethanol, so treat it as rough.")
Oh_d = sheet.step(OHNESORGE, "Oh_d", "-", "Ohnesorge number at the first-pass drop",
                  why="Above about 0.1, viscosity starts to raise the critical "
                      "Weber number.", mu=mu_fuel, rho_l=rho_fuel, sigma=sigma, d=d_max)
We_corr = sheet.step(WE_OH, "We_corr", "-", "Critical Weber number with the Oh correction",
                     why="SUSPECTED. It raises the conservative value by a few percent for IPA.",
                     We_c=We_hi, Oh=Oh_d)
d_max_corr = sheet.step(D_MAX, "d_max_corr", "um", "Largest intact drop, with the Oh correction",
                        why="The worst case, with the higher critical Weber number.",
                        key=True, We_c=We_corr, sigma=sigma, rho_g=rho_vc, v_rel=v_rel)
ok_drop = sheet.step(DROP_OK, "ok_drop", "-", "Flow breaks the drops below the limit",
                     why="A hard rule, on the worst case with the Oh correction.",
                     d_max=d_max_corr, d_drop=d_drop)
sheet.check(ok_drop, "Flow breaks the drops below the limit", 1, within=0, unit="-",
            if_not="The N2O flow is too slow or too thin to break the IPA below "
                   "the drop limit. The injector needs a finer first break or "
                   "a faster relative speed.")

w_hole = sheet.step(HOLE_GAP, "w_hole", "mm", "Smallest gap that holds the hole",
                    why="The N2O hole and a wall on each side.", d_ox=d_ox, wall=wall)
ok_gap_hole = sheet.step(GAP_HOLE_OK, "ok_gap_hole", "-", "Gap holds the hole and walls",
                         why="A hard rule.", w=w, w_hole=w_hole)
sheet.check(ok_gap_hole, "Gap holds the hole and walls", 1, within=0, unit="-",
            if_not="The N2O hole and its walls do not fit across the gap.")


# ================================================================ not verified

# Guesses and unread sources. Delete a line when the value is measured or sourced.
NOT_VERIFIED = {
    'T_tank': 'Assumed room temperature. Measure the tank temperature at each test.',
    'rho_fuel': 'Handbook value with no source read.',
    'Cd': 'Guess from past systems. Flow test the drilled holes.',
    'd_fuel': 'Cut an EDM coupon with 12 thou holes and flow filtered IPA through it.',
    'k_filter': 'Rule of thumb with no source read.',
    'd_drop': 'From kerosene tests in air. Nothing tested our fuel or 35 um.',
    'sigma': 'From a search summary of a paper that nobody read.',
    'We_lo': 'Suspected range. Nobody measured isopropanol in N2O.',
    'We_hi': 'Suspected range. Nobody measured isopropanol in N2O.',
    'mu_fuel': 'From a fit seen only in a search summary.',
}
for symbol, todo in NOT_VERIFIED.items():
    sheet.unverified(sheet.value(symbol), todo)

sheet.results(d_ox, d_fuel, P_feed_ip, N, phi, space, F_real, P_real, h_fill, d_drop)
sheet.show()
