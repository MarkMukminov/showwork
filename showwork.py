"""showwork: run a calculation and get a page that shows each step.

The one rule: you write each equation one time, as text.
The program computes that text, and it also draws that text.
So the page cannot show one equation while the code runs a different one.

This file does the math. showwork_page.py only draws it.
To run a script: python3 run.py
"""
import ast
import contextlib
import hashlib
import io
import itertools
import json
import math
import os
import posixpath
import re
import runpy
import sys
import webbrowser
from fractions import Fraction
from pathlib import Path

from showwork_figures import Figures, open_figures, take_figures

__all__ = ["Sheet", "Source", "Equation", "Rule", "Table", "Run"]

# ---------------------------------------------------------------- units

BASE_UNITS = ("kg", "m", "s", "K", "mol")
NO_DIMS = (0, 0, 0, 0, 0)


def _unit(scale, kg=0, m=0, s=0, K=0, mol=0):
    return scale, (kg, m, s, K, mol)


UNITS = {
    "kg": _unit(1, kg=1), "g": _unit(1e-3, kg=1),
    "thou": _unit(25.4e-6, m=1), "inch": _unit(25.4e-3, m=1),
    "deg": _unit(math.pi / 180),
    "m": _unit(1, m=1), "cm": _unit(1e-2, m=1), "mm": _unit(1e-3, m=1),
    "um": _unit(1e-6, m=1),
    "km": _unit(1e3, m=1),
    "s": _unit(1, s=1), "ms": _unit(1e-3, s=1), "h": _unit(3600, s=1),
    "Hz": _unit(1, s=-1), "kHz": _unit(1e3, s=-1),
    "K": _unit(1, K=1), "mol": _unit(1, mol=1),
    "N": _unit(1, kg=1, m=1, s=-2), "kN": _unit(1e3, kg=1, m=1, s=-2),
    "J": _unit(1, kg=1, m=2, s=-2), "kJ": _unit(1e3, kg=1, m=2, s=-2),
    "MJ": _unit(1e6, kg=1, m=2, s=-2), "Wh": _unit(3600, kg=1, m=2, s=-2),
    "W": _unit(1, kg=1, m=2, s=-3), "kW": _unit(1e3, kg=1, m=2, s=-3),
    "Pa": _unit(1, kg=1, m=-1, s=-2), "kPa": _unit(1e3, kg=1, m=-1, s=-2),
    "MPa": _unit(1e6, kg=1, m=-1, s=-2), "bar": _unit(1e5, kg=1, m=-1, s=-2),
}

# Numbers that everyone knows. A starting value with one of them is standard.
CONSTANTS = ((9.80665, "m/s^2"), (8.314462618, "J/(mol*K)"))


def _combine(a, b, sign):
    return tuple(x + sign * y for x, y in zip(a, b))


def parse_unit(text):
    """'J/(mol*K)' gives (factor to SI, dimensions). '-' means no unit."""
    if text == "-":
        return 1.0, NO_DIMS

    def walk(node):
        if isinstance(node, ast.Name) and node.id in UNITS:
            return UNITS[node.id]
        if isinstance(node, ast.Constant) and node.value == 1:
            return 1.0, NO_DIMS
        if isinstance(node, ast.BinOp):
            scale, dims = walk(node.left)
            if isinstance(node.op, ast.Pow):
                power = ast.literal_eval(node.right)
                return scale ** power, tuple(d * power for d in dims)
            scale2, dims2 = walk(node.right)
            if isinstance(node.op, ast.Mult):
                return scale * scale2, _combine(dims, dims2, 1)
            if isinstance(node.op, ast.Div):
                return scale / scale2, _combine(dims, dims2, -1)
        raise ValueError(f"Unknown unit: {text!r}")

    return walk(ast.parse(text.replace("^", "**"), mode="eval").body)


def dims_text(dims):
    parts = [name if power == 1 else f"{name}^{power}"
             for name, power in zip(BASE_UNITS, dims) if power]
    return " ".join(parts) or "no unit"


# ---------------------------------------------------------------- compute


class Choice(ast.AST):
    """The "equation tree" of a Rule: a function picks the number."""

    _fields = ()

FUNCTIONS = ("sqrt", "exp", "log", "cos")
OPERATORS = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow)


def _names(node, found):
    """List the variables. Stop on any syntax that the page cannot draw."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return
    if isinstance(node, ast.Name):
        if node.id != "pi" and node.id not in found:
            found.append(node.id)
        return
    if isinstance(node, ast.BinOp) and isinstance(node.op, OPERATORS):
        _names(node.left, found)
        _names(node.right, found)
        return
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        _names(node.operand, found)
        return
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id in FUNCTIONS and len(node.args) == 1
            and not node.keywords):
        _names(node.args[0], found)
        return
    raise ValueError(f"An equation cannot contain: {ast.unparse(node)}")


def evaluate(node, env):
    """Compute (value in SI, dimensions). env maps a name to the same pair."""
    if isinstance(node, Choice):
        number = node.choose(**{n: env[n][0] for n in node.names})
        scale, dims = parse_unit(node.unit)
        return number * scale, dims
    if isinstance(node, ast.Constant):
        return node.value, NO_DIMS
    if isinstance(node, ast.Name):
        return (math.pi, NO_DIMS) if node.id == "pi" else env[node.id]
    if isinstance(node, ast.UnaryOp):
        value, dims = evaluate(node.operand, env)
        return -value, dims
    if isinstance(node, ast.Call):
        value, dims = evaluate(node.args[0], env)
        if node.func.id == "sqrt":
            return math.sqrt(value), tuple(Fraction(d) / 2 for d in dims)
        if dims != NO_DIMS:
            raise ValueError(f"{node.func.id}() needs a number with no unit")
        return getattr(math, node.func.id)(value), NO_DIMS
    a, da = evaluate(node.left, env)
    b, db = evaluate(node.right, env)
    if isinstance(node.op, (ast.Add, ast.Sub)):
        if da != db:
            raise ValueError(
                f"Cannot add or subtract {dims_text(da)} and {dims_text(db)}")
        return (a + b if isinstance(node.op, ast.Add) else a - b), da
    if isinstance(node.op, ast.Mult):
        return a * b, _combine(da, db, 1)
    if isinstance(node.op, ast.Div):
        return a / b, _combine(da, db, -1)
    if db != NO_DIMS:
        raise ValueError("A power must have no unit")
    return a ** b, tuple(d * Fraction(b).limit_denominator(100) for d in da)


# ---------------------------------------------------------------- LaTeX

GREEK = {
    "alpha": r"\alpha", "beta": r"\beta", "gamma": r"\gamma",
    "delta": r"\delta", "Delta": r"\Delta", "eta": r"\eta",
    "theta": r"\theta", "lam": r"\lambda", "mu": r"\mu", "pi": r"\pi",
    "rho": r"\rho", "sigma": r"\sigma", "tau": r"\tau", "phi": r"\phi",
    "mdot": r"\dot{m}", "dH": r"\Delta H",
}


def fmt(x):
    """Four significant figures."""
    if x == 0:
        return "0"
    power = math.floor(math.log10(abs(x)))
    if -4 < power < 6:
        text = f"{x:.{max(3 - power, 0)}f}"
        return text.rstrip("0").rstrip(".") if "." in text else text
    mantissa = f"{x / 10 ** power:.3f}".rstrip("0").rstrip(".")
    return f"{mantissa}e{power}"


def sci_tex(text):
    """'3.4e6' gives 3.4 times ten to the 6."""
    if "e" in text:
        mantissa, power = text.split("e")
        return rf"{mantissa}\times 10^{{{int(power)}}}"
    return text


def num_tex(x):
    return sci_tex(fmt(x))


def unit_tex(unit):
    if unit == "-":
        return ""
    return r"\mathrm{" + unit.replace("*", r"{\cdot}") + "}"


def name_tex(name):
    """'R_s' gives R with subscript s. 'lam' gives the Greek letter."""
    base, *subs = name.split("_")
    out = GREEK.get(base) or (base if len(base) == 1 else rf"\mathrm{{{base}}}")
    if subs:
        parts = [GREEK.get(s) or r"\mathrm{%s}" % re.sub(
            r"(?<=[A-Za-z])(\d+)", r"_{\1}", s) for s in subs]
        out += "_{" + ",".join(parts) + "}"
    return out


def tree_tex(node, term):
    """Draw an equation tree. term(name) gives (latex, strength).

    Strength sets the brackets:
    1 sum, 1.7 number with a unit, 2 product, 3 fraction or power, 4 one item.
    """
    def group(child, minimum):
        text, strength = tree_tex(child, term)
        return rf"\left({text}\right)" if strength < minimum else text

    if isinstance(node, Choice):
        inside = ",\\,".join(term(n)[0] for n in node.names)
        return rf"\mathrm{{choose}}\left({inside}\right)", 3
    if isinstance(node, ast.Constant):
        return num_tex(node.value), 4
    if isinstance(node, ast.Name):
        return (r"\pi", 4) if node.id == "pi" else term(node.id)
    if isinstance(node, ast.UnaryOp):
        return "-" + group(node.operand, 2), 2
    if isinstance(node, ast.Call):
        inner = tree_tex(node.args[0], term)[0]
        if node.func.id == "sqrt":
            return rf"\sqrt{{{inner}}}", 4
        name = {"exp": r"\exp", "cos": r"\cos"}.get(node.func.id, r"\ln")
        return rf"{name}\left({inner}\right)", 3
    if isinstance(node.op, ast.Add):
        return f"{group(node.left, 1)} + {group(node.right, 1)}", 1
    if isinstance(node.op, ast.Sub):
        return f"{group(node.left, 1)} - {group(node.right, 1.5)}", 1
    if isinstance(node.op, ast.Mult):
        left, right = group(node.left, 2), group(node.right, 2)
        joint = r" \cdot " if right[0].isdigit() else r"\,"
        return left + joint + right, 2
    if isinstance(node.op, ast.Div):
        a = tree_tex(node.left, term)[0]
        b = tree_tex(node.right, term)[0]
        return rf"\frac{{{a}}}{{{b}}}", 3
    return rf"{group(node.left, 4)}^{{{tree_tex(node.right, term)[0]}}}", 3


# ---------------------------------------------------------------- objects

def avatar_is_ai(name):
    import showwork_avatar
    return showwork_avatar.is_ai(name)


class Source:
    """A paper, a report, or a document."""

    def __init__(self, short, citation, url="", original="", file=""):
        self.short = short
        self.citation = citation
        self.url = url
        self.original = original  # the paper that this source quotes
        self.file = file    # a copy under sources/, such as "sources/a.pdf"


class Equation:
    """One equation and the evidence for it.

    quote: the exact words in the source. Leave empty if nobody read them.
    """

    def __init__(self, text, name, source, where="", quote="", assumes=(),
                 note=""):
        if text.count("=") != 1:
            raise ValueError(f"Write an equation as 'x = ...': {text!r}")
        left, right = (part.strip() for part in text.split("="))
        self.text = text
        self.left = left
        self.tree = ast.parse(right, mode="eval").body
        self.names = []
        _names(self.tree, self.names)
        self.name = name
        self.source = source
        self.where = where
        self.quote = quote
        self.assumes = list(assumes)
        self.note = note

    @property
    def fingerprint(self):
        """This code changes when the equation or its evidence changes."""
        parts = ["".join(self.text.split()), self.source.citation,
                 self.where, self.quote]
        return hashlib.sha256("|".join(parts).encode()).hexdigest()[:8]

    def latex(self):
        body = tree_tex(self.tree, lambda n: (name_tex(n), 4))[0]
        return f"{name_tex(self.left)} = {body}"


class Table:
    """A published list that a number comes from.

    The page shows the list and marks the row, so that no number just appears.
    columns: the names of the columns. rows: one list for each row.
    key:     the column with the number that the script uses. It has the unit
             of that number.
    """

    def __init__(self, title, columns, rows, key, source=None):
        self.title, self.columns, self.source = title, list(columns), source
        self.rows = [list(row) for row in rows]
        self.key = self.columns.index(key)

    @staticmethod
    def row_quote(row):
        """The start of a row, as the source prints it: the words to find."""
        return " ".join(f"{x:g}" if isinstance(x, float) else str(x) for x in row[:2])

    def row_of(self, number):
        """The index of the row with this number, or None."""
        for i, row in enumerate(self.rows):
            if math.isclose(float(row[self.key]), number, rel_tol=1e-6):
                return i
        return None


# (true above, true below, true when equal) -> (sign, words, sign when not met)
COMPARE = {(1, 0, 1): (r"\ge", "at least", "<"), (1, 0, 0): (">", "more than", "≤"),
           (0, 1, 1): (r"\le", "at most", ">"), (0, 1, 0): ("<", "less than", "≥")}


def comparison(choose, names):
    """The key in COMPARE, if a rule only says yes (1) or no (0) to a <, >, <=, >=.

    It tries the function with numbers, and reads which way it answers.
    """
    if len(names) != 2:
        return None
    found = set()
    try:
        for b in (1e-6, 0.37, 1.0, 14.4, 1e6):
            answers = []
            for above, below in ((1 + 1e-9, 1 - 1e-9), (3.0, 0.2)):
                for a in (b * above, b * below, b):
                    got = choose(**{names[0]: a, names[1]: b})
                    if got not in (0, 1):
                        return None
                    answers.append(int(got))
            if answers[:3] != answers[3:]:
                return None  # a band or a tolerance, not a plain comparison
            found.add(tuple(answers[:3]))
    except Exception:
        return None
    key = found.pop() if len(found) == 1 else None
    return key if key in COMPARE else None


def together(*values):
    """The numbers of values in one unit, the unit of the first. Gives a list of text.

    A check that shows 0.6155 mm and 10 thou mixes units. This shows 0.6155 mm and
    0.254 mm. A value with another dimension keeps its own unit.
    """
    first = values[0]
    scale, dims = parse_unit(first.unit)
    out = []
    for v in values:
        if v is first or v.unit == first.unit or v.dims != first.dims:
            out.append(v.plain)
        else:
            out.append(f"{fmt(v.si / scale)} {first.unit_text}".strip())
    return out


class Rule(Equation):
    """A step that a function picks, such as a part size from a list.

    choose: takes each name as a number in SI units, and gives a number in
            `unit`. Raise ValueError if nothing fits.
    tag:    optional. Takes the number and gives a short name to show beside it.
    table:  optional. The Table that the function picks from.
    Sweeps and test values run the function again.
    """

    def __init__(self, left, names, choose, unit, name, source, assumes=(),
                 note="", tag=None, table=None, said=None):
        self.left, self.names, self.tag = left, list(names), tag
        self.table, self.said = table, said
        self._compares = False
        self.text = f"{left} = choose({', '.join(self.names)})"
        self.tree = Choice()
        self.tree.names, self.tree.choose, self.tree.unit = self.names, choose, unit
        self.name, self.source, self.where, self.quote = name, source, "", ""
        self.assumes, self.note = list(assumes), note

    @property
    def compares(self):
        if self._compares is False:
            self._compares = comparison(self.tree.choose, self.names)
        return self._compares

    def latex(self):
        key = None if self.table else self.compares
        if key:
            a, b = map(name_tex, self.names)
            return rf"{a} {COMPARE[key][0]} {b}\;?"
        # "table" in place of the names, which can be too wide for a page.
        inside = (r"\text{table}" if self.table
                  else ",\\,".join(name_tex(n) for n in self.names))
        return rf"{name_tex(self.left)} = \mathrm{{choose}}\left({inside}\right)"


class Check:
    def __init__(self, label, ok, level, got="", expected="", diff=None,
                 within=None, source=None, quote="", if_not="", equation=None):
        self.label, self.ok, self.level = label, ok, level
        self.got, self.expected = got, expected
        self.diff, self.within = diff, within
        self.source, self.quote = source, quote
        self.if_not, self.equation = if_not, equation
        self.line = 0               # line of the script
        self.limit = None           # for a yes-or-no rule, see Value.limit
        self.verdict = None         # the same rule as text: "19 mm/s < 102 mm/s"
        self.flag = None            # the record, if a person raised this
        self.accepted = None        # the record, if a person passed this
        self.unverified = False     # True: it says that nobody checked the value
        self.expired_accept = None  # the record, if the numbers changed since
        self.requirement = None     # the record, if a person set a limit here
        self.risk = None            # (low, high) if the uncertain range misses it
        self.reference = None       # set for a check of the script (SI units)
        self.edited = None          # the record, if a person changed that check
        self.script_limit = ""      # what the script says, before the change
        self.title = ""             # a name to show, if not the label
        self.home, self.symbol = None, ""  # where the words can be edited


class Value:
    """A number that knows where it came from."""

    def __init__(self, sheet, key, symbol, si, unit, label, why):
        self.sheet = sheet
        self.key, self.symbol, self.si, self.unit = key, symbol, si, unit
        self.label, self.why = label, why
        self.said_label, self.said_why = label, why  # as the script says
        self.borrowed = None    # the value of another script that names it
        self.stale = False      # the number is for other starting values
        self.source = None      # inputs only
        self.quote = ""         # inputs only
        self.given = None       # inputs only: the number in use
        self.scripted = None    # inputs only: the number in the script
        self.official = None    # inputs only: the team's number, in test mode
        self.replaced = None    # inputs only: the version that changed it
        self.trial = False      # inputs only: changed in test mode
        self.link = None        # inputs only: the Value in another script
        self.bounds = None      # inputs only: (low, high) as typed
        self.equation = None    # steps only
        self.input_table = None  # inputs only: the Table that holds the number
        self.uses = {}          # name in the equation -> Value
        self.used_by = []
        self.checks = []
        self.number = ""        # "2.3" for a step
        self.line = 0           # line of the script
        self.note = ""
        self.reworded = None    # the record that changed the reason on the page
        self.key_result = False
        self.from_accepted = False  # linked inputs: rests on an accepted check
        self.code = None        # lines that compute it, with no equation
        self.saved = False      # True if another computer computed it
        self.matches = None     # old scripts: True if the code has this number
        self.web_link = None    # inputs only: the record that made the link
        self.broken_link = None  # inputs only: a link that does not work
        self.trivial = None     # inputs only: the script says standard or not
        self.marked = None      # inputs only: the team says standard or not
        self.tag = ""           # "fudge": the team does not look for it
        self.tagged = None       # the record that set the tag
        self.ranged = False     # inputs only: the script gave bounds

    @property
    def dims(self):
        return parse_unit(self.unit)[1]

    @property
    def table(self):
        """The Table that this number comes from, or None."""
        if self.link:
            return None
        return getattr(self.equation, "table", None) or self.input_table

    @property
    def group(self):
        """Where a starting value sits in the list of a page.

        'judgment': the team chose it or tunes it. It shows first.
        'linked': another script computes it.
        'standard': a constant, a property, or a measured fact.
        """
        if self.link:
            return "linked"
        if self.replaced or any(not c.ok and not c.accepted for c in self.checks):
            return "judgment"
        for said in (self.marked, self.trivial):  # the team wins over the script
            if said is not None:
                return "standard" if said else "judgment"
        if self.ranged:
            return "judgment"
        return "standard" if self.source or self.is_constant else "judgment"

    @property
    def is_constant(self):
        if self.scripted is None:
            return False
        si = self.scripted * parse_unit(self.unit)[0]
        return any(self.dims == parse_unit(unit)[1] and
                   math.isclose(si, number * parse_unit(unit)[0], rel_tol=1e-3)
                   for number, unit in CONSTANTS)

    @property
    def shown(self):
        """The number in the unit that the script asked for."""
        return self.si / parse_unit(self.unit)[0]

    @property
    def unit_text(self):
        if self.unit == "-":
            return ""
        return self.unit.replace("*", "·").replace("^2", "²").replace("^3", "³")

    @property
    def number_text(self):
        """An input shows as typed. A computed value shows four figures."""
        return str(self.given) if self.given is not None else fmt(self.shown)

    @property
    def text(self):
        if self.verdict:
            return self.verdict
        return f"{self.number_text} {self.unit_text}".strip() + self.also_text

    @property
    def plain(self):
        """The number and the unit, with no second unit."""
        return f"{self.number_text} {self.unit_text}".strip()

    @property
    def verdict(self):
        """A yes-or-no rule as text with its numbers, such as '19 mm/s < 102 mm/s'.

        A rule that compares two values with <, >, <= or >= gives them with the
        sign. Any other rule gives its own words: Rule(..., said=function). The
        function takes {name: Value} and met (True or False), and gives text.
        It is None for a value that is not a yes-or-no rule.
        """
        rule = self.equation
        if not isinstance(rule, Rule) or rule.table:
            return None
        if rule.said:
            return rule.said({n: self.uses[n] for n in rule.names}, bool(self.si))
        if self.limit:
            a, b, met, key = self.limit
            sign = {r"\ge": "≥", r"\le": "≤"}.get(COMPARE[key][0], COMPARE[key][0])
            one, two = together(a, b)
            return f"{one} {sign if met else COMPARE[key][2]} {two}"
        return None

    @property
    def also_text(self):
        """The same number in a second unit, if the script asks for one.

        In the script: sheet.also = {"mm": ("in", 25.4)}
        """
        tag = getattr(self.equation, "tag", None)
        if tag:
            return f" ({tag(self.shown)})"
        if self.unit not in self.sheet.also:
            return ""
        unit, size = self.sheet.also[self.unit]
        return f" ({fmt(self.shown / size)} {unit})"

    @property
    def ref(self):
        """A name for this value that is unique across scripts."""
        return f"{self.sheet.id}:{self.symbol}"

    @property
    def fingerprint(self):
        """This code changes when the number or its evidence changes.

        A sign-off holds this code. So the sign-off expires on a change.
        """
        parts = [self.symbol, f"{self.shown:.6g}", self.unit]
        if self.equation:
            parts.append(self.equation.fingerprint)
        elif self.link:
            parts.append(self.link.sheet.id)
        elif self.code:
            parts.append("code")
        else:
            parts += [self.source.citation if self.source else "", self.quote]
        return hashlib.sha256("|".join(parts).encode()).hexdigest()[:8]

    def history(self, across=False):
        """Each value that this value depends on.

        across=True also follows the links into other scripts.
        """
        seen, stack = {}, [self]
        while stack:
            v = stack.pop()
            before = list(v.uses.values())
            if across and v.link:
                before.append(v.link)
            for u in before:
                if u not in seen:
                    seen[u] = None
                    stack.append(u)
        return list(seen)

    @property
    def limit(self):
        """(value, limit, met, key in COMPARE) if this value is a yes-or-no rule."""
        rule = self.equation
        if not isinstance(rule, Rule) or rule.table or not rule.compares:
            return None
        a, b = (self.uses[n] for n in rule.names)
        return (a, b, bool(self.si), rule.compares) if a.dims == b.dims else None

    @property
    def status(self):
        """'fail', 'warn', 'accepted', 'pass', or '' (no check).

        'accepted' means that a person passed a check that did not pass.
        """
        bad = [c for c in self.checks if not c.ok and not c.accepted]
        if any(c.level == "fail" for c in bad):
            return "fail"
        if bad:
            return "warn"
        if any(c.accepted for c in self.checks):
            return "accepted"
        return "pass" if self.checks else ""

    @property
    def leans_on_accept(self):
        """True if a person passed a check on this value or an earlier one."""
        return any(v.from_accepted or (v.status == "accepted" and any(
                       c.accepted and not c.requirement for c in v.checks))
                   for v in self.history() + [self])

    @property
    def broken(self):
        """True if the number itself is in doubt.

        A requirement that the number misses does not make the math wrong.
        """
        return any(c.level == "fail" and not c.ok and not c.accepted
                   and not c.requirement for c in self.checks)

    @property
    def missed(self):
        """The requirements that this value does not meet now."""
        return [c for c in self.checks
                if c.requirement and not c.ok and not c.accepted]

    def check_mark(self, check):
        """This code changes when the numbers of a check change.

        An accepted check holds this code. So the accept expires on a change.
        """
        parts = [self.fingerprint, check.label, check.expected,
                 str(check.within), check.level]
        return hashlib.sha256("|".join(parts).encode()).hexdigest()[:8]

    @property
    def failed_upstream(self):
        """Earlier values that failed a check and feed this value."""
        return [v for v in self.history() if v.broken]

    @property
    def in_test(self):
        """True if a test value changes this value."""
        return any(v.trial for v in self.history(across=True) + [self])

    def _no_math(self, *_):
        raise TypeError(
            "Do this math in an Equation. Then the page can show it.")

    __add__ = __radd__ = __sub__ = __rsub__ = _no_math
    __mul__ = __rmul__ = __truediv__ = __rtruediv__ = _no_math
    __pow__ = __neg__ = _no_math


class Section:
    def __init__(self, title, question):
        self.title, self.question, self.steps = title, question, []


# ---------------------------------------------------- requirements of a team

RULES = ("min", "max", "between", "equal")


def unit_choices(v):
    """The units that a person can write a limit for this value in."""
    if v.dims == NO_DIMS:
        return [v.unit]
    return [v.unit] + [u for u, (_, dims) in UNITS.items()
                       if dims == v.dims and u != v.unit]


def limit_text(rule, low, high, tol, unit):
    """'at least 30 mm': the limit in words."""
    end = "" if unit == "-" else f" {unit}"
    if rule == "between":
        return f"{low:.10g} to {high:.10g}{end}"
    if rule == "equal":
        return (f"{low:.10g}{end} ±{tol:.10g}%" if tol
                else f"exactly {low:.10g}{end}")
    return f"{'at least' if rule == 'min' else 'at most'} {low:.10g}{end}"


def requirement(v, record):
    """The check that one requirement of the team makes on a value now.

    record: {"rule", "low", "high", "tol", "unit", "text"}. It can be wrong,
    because a person can edit the file. Then this raises.
    """
    rule, unit = record["rule"], record["unit"]
    if rule not in RULES:
        raise ValueError("This page does not know the rule.")
    scale, dims = parse_unit(unit)
    if dims != v.dims:
        raise ValueError("The unit of this value changed.")
    low = float(record["low"])
    high = float(record["high"]) if rule == "between" else low
    tol = float(record.get("tol") or 0) if rule == "equal" else 0.0
    off = abs(low) * tol / 100
    bottom, top = {"min": (low, math.inf), "max": (-math.inf, low),
                   "between": (low, high), "equal": (low - off, low + off)}[rule]
    now = v.si / scale
    slack = 1e-9 * max(abs(low), abs(high))  # rounding of the computer
    ok = bottom - slack <= now <= top + slack
    edge = bottom if now < bottom else top
    diff = 0.0 if ok else (now - edge) / (abs(edge) or 1)
    text = limit_text(rule, low, high, tol, unit)
    shown = unit == v.unit or (unit == "inch" and " in)" in v.text)
    got = v.text if shown else f"{v.text} ({fmt(now)} {unit})"
    check = Check(f"{v.label}: {text}", ok, "fail", got=got, expected=text,
                  diff=diff, if_not=str(record.get("text", "")))
    check.requirement = record
    check.bottom, check.top = bottom - slack, top + slack
    return check


# ---------------------------------------------------------------- a run

_loading = None  # [run, script id, sheet] while a script runs

# "close" ends a flag, an accept, a callout, a quest, a claim, or a result.
# "upload" holds a new version of a script. "link" feeds one script from another.
# "status" archives or deletes a page. "mark" sorts a starting value.
# "reason" replaces the text that says why a value is what it is.
# "require" sets a limit that a value of the script must keep.
# "tune" changes or deletes a check of the script, or brings back its numbers.
# "freeze" holds a number that a person fixed. A "close" record unfreezes it.
RECORD_TYPES = ("signoff", "comment", "version", "flag", "accept", "close",
                "quest", "claim", "found", "person", "report", "fix",
                "upload", "link", "status", "mark", "reason", "require", "tune", "words",
                "qedit", "qnote", "trade", "fedit", "srcfile", "tag", "freeze")

def number_scripts(saved, ids):
    """{script id: number}. A script keeps its number. A new one gets the next."""
    numbers = {i: n for i, n in saved.items() if i in ids}
    top = max(saved.values(), default=0)
    for i in sorted(ids):
        if i not in numbers:
            top += 1
            numbers[i] = top
    return numbers


def script_numbers(root, save=False):
    """The numbers of the scripts of a folder, from scripts/numbers.json.

    The tutorial scripts have none. save=True writes the new numbers to the file.
    """
    root = Path(root)
    path = root / "scripts" / "numbers.json"
    try:
        saved = json.loads(path.read_text())
    except (OSError, ValueError):
        saved = {}
    ids = {i for i in Run(root).scripts() if not i.startswith("tutorial/")}
    numbers = number_scripts(saved, ids)
    if save and numbers != saved:
        path.write_text(json.dumps(dict(sorted(numbers.items(), key=lambda p: p[1])),
                                   indent=1) + "\n")
    return numbers


SCRIPT_ID = re.compile(r"[\w-]+(/[\w-]+)*")


def is_record(r):
    return (isinstance(r, dict)
            and r.get("type") in RECORD_TYPES
            and isinstance(r.get("script"), str)
            and isinstance(r.get("id"), str)
            and (r["type"] != "upload" or (isinstance(r.get("code"), str)
                 and bool(SCRIPT_ID.fullmatch(r["script"])))))


def records_in(data):
    """The records in one file. A "bundle" file holds many."""
    if isinstance(data, dict) and data.get("type") == "bundle":
        inside = data.get("records")
        return [r for r in inside if is_record(r)] if isinstance(inside, list) else []
    return [data] if is_record(data) else []


def read_records(folder):
    """Everything that people saved: sign-offs, comments, flags, and so on."""
    found = {}
    for path in Path(folder).rglob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for r in records_in(data):
            found[r["id"]] = r
    return sorted(found.values(), key=lambda r: r["id"])  # an id starts with the time


def order(record):
    """Sort records by time. Two can fall in the same second."""
    return record["id"][:15], str(record.get("at", "")), record["id"]


def run_code(path, code):
    """Run the text of a script as if it were the file at path."""
    names = {"__name__": "__main__", "__file__": str(path), "__builtins__": __builtins__}
    exec(compile(code, str(path), "exec"), names)
    return names


def run_file(path, code=None, values=None):
    """Run a script. code: the text of an uploaded version, in place of the file.
    values: the numbers of a CSV file, for modules the browser cannot run.

    Gives (its variables, what it printed, its matplotlib figures).
    """
    os.environ["MPLBACKEND"] = "Agg"  # draw figures in memory. Open no window.
    before = open_figures()
    printed = io.StringIO()
    argv, search = sys.argv, list(sys.path)
    sys.argv = [str(path)]  # the script sees itself as the program that runs
    sys.path.insert(0, str(Path(path).parent))
    try:
        with contextlib.redirect_stdout(printed):
            if values is not None:
                import showwork_values
                if code is None:
                    code = Path(path).read_text(encoding="utf-8").replace("\r\n", "\n")
                variables = showwork_values.run(path, code)
            elif code is None:
                variables = runpy.run_path(str(path), run_name="__main__")
            else:
                variables = run_code(path, code)
    finally:
        sys.argv, sys.path[:] = argv, search
    return variables, printed.getvalue()[-6000:], take_figures(before)


class Run:
    """One run of the scripts in a folder, with the team's records.

    trial: test values, as {script id: {symbol: number}}. They are never saved.
    A script id is its path below scripts/, without ".py".
    """

    def __init__(self, root, trial=None):
        self.root = Path(root)
        self.trial = trial or {}
        self.records = read_records(self.root / "records")
        self.sheets = {}
        self.stack = []

    def scripts(self):
        folder = self.root / "scripts"
        found = {p.relative_to(folder).with_suffix("").as_posix()
                 for p in folder.rglob("*.py") if not p.name.startswith("_")}
        found |= {p.relative_to(folder).as_posix()[:-len(".audit.json")]
                  for p in folder.rglob("*.audit.json")}
        found |= {r["script"] for r in self.records
                  if r["type"] == "upload" and self.upload_of(r["script"])}
        return sorted(found)

    def history(self, kind, script_id):
        """The records of one kind for one script, oldest first."""
        return sorted((r for r in self.records
                       if r["type"] == kind and r["script"] == script_id), key=order)

    def files_of(self, script_id):
        """[code, second file] of the files in scripts/. None for a missing file.

        The second file is NAME.audit.json (a template of an old script), or
        NAME.csv (numbers, see showwork_values).
        """
        found = []
        for endings in ((".py",), (".audit.json", ".csv")):
            paths = [self.root / "scripts" / f"{script_id}{e}" for e in endings]
            found.append(next((p.read_text(encoding="utf-8").replace("\r\n", "\n")
                               for p in paths if p.is_file()), None))
        return found

    def mark_of(self, script_id):
        """A short code of the files. "" if there are none."""
        code, template = self.files_of(script_id)
        if code is None and template is None:
            return ""
        both = f"{code or ''}\0{template or ''}"
        return hashlib.sha256(both.encode()).hexdigest()[:12]

    def upload_of(self, script_id):
        """The uploaded version in use, or None.

        An upload holds the mark of the file that it replaced. So a later edit
        of the file itself wins over the upload.
        """
        uploads = self.history("upload", script_id)
        if not uploads:
            return None
        mark = self.mark_of(script_id)
        found = [r for r in uploads if r.get("over", "") == mark]
        return found[-1] if found else None

    def code_of(self, script_id):
        """(code, template) of the version in use."""
        upload = self.upload_of(script_id)
        if upload:
            return upload["code"], upload.get("template") or None
        return tuple(self.files_of(script_id))

    def status_of(self, script_id):
        """The record that archived or deleted a page. None for a live page."""
        found = self.history("status", script_id)
        if found and found[-1].get("state") in ("archived", "deleted"):
            return found[-1]
        return None

    def links_of(self, script_id):
        """{symbol: record} for the links that the website made."""
        latest = {r.get("item"): r for r in self.history("link", script_id)}
        return {item: r for item, r in latest.items() if r.get("source")}

    def load(self, script_id):
        """Run one script and give back its Sheet."""
        global _loading
        if script_id in self.sheets:
            return self.sheets[script_id]
        if script_id in self.stack:
            loop = " → ".join(self.stack + [script_id])
            raise ValueError(f"These scripts use each other in a loop: {loop}")
        path = self.root / "scripts" / f"{script_id}.py"
        # An old script has a template beside it: NAME.py and NAME.audit.json.
        template = self.root / "scripts" / f"{script_id}.audit.json"
        upload = self.upload_of(script_id)
        if not upload and not path.is_file() and not template.is_file():
            raise ValueError(f"There is no file scripts/{script_id}.py")
        self.stack.append(script_id)
        before, _loading = _loading, [self, script_id, None]
        try:
            import showwork_values
            text = upload.get("template") if upload else None
            second = text if upload else self.files_of(script_id)[1]
            values = (showwork_values.read(second)
                      if showwork_values.is_csv(second) else None)
            if values is None and (text or (not upload and template.is_file())):
                import showwork_legacy
                showwork_legacy.build(template, text,
                                      upload["code"] if upload else None)
                sheet = _loading[2]
            else:
                code = upload["code"] if upload else self.files_of(script_id)[0]
                given = upload["code"] if upload else None
                _loading.append(values)
                try:
                    _, printed, drawn = run_file(path, given, values)
                except ModuleNotFoundError as error:
                    # run once with a stand-in, to list what the CSV file needs
                    _loading[2:] = [None, {}]
                    try:
                        run_file(path, given, {})
                    except Exception:
                        pass  # the names up to here still help
                    rows = "; ".join(_loading[2].csv_needed) if _loading[2] else ""
                    raise showwork_values.NeedsCsvError(
                        f"No module named '{error.name}'. The page needs a CSV file "
                        f"with these rows: {rows}") from None
                sheet = _loading[2]
                if sheet is not None:
                    if sheet.csv_needed:
                        raise showwork_values.NeedsCsvError(
                            f"No module named '{', '.join(showwork_values.needed(code))}'. "
                            "The page needs a CSV file with these rows: "
                            + "; ".join(sheet.csv_needed))
                    sheet.printed = printed
                    sheet.figures += drawn
                    sheet.code_text = code or ""
        finally:
            _loading = before
            self.stack.pop()
        if sheet is None:
            raise ValueError(f"scripts/{script_id}.py makes no Sheet")
        sheet.apply_team_marks()
        sheet.mark_unverified()
        self.sheets[script_id] = sheet
        return sheet


class Sheet(Figures):
    also = {}  # unit -> (second unit, size of the second unit in the first)

    def __init__(self, title, subtitle=""):
        self.title, self.subtitle = title, subtitle
        self.said_title, self.said_subtitle = title, subtitle
        self.edits = {}  # words that the team changed, see showwork_words
        self.inputs, self.sections, self.answers = [], [], []
        self.figures, self.printed = [], ""
        self.orphans = []  # requirements that the page cannot check now
        self.legacy = None  # old scripts: {"file", "code", "error"}
        self.code_text = ""  # the script, to show the lines of a value
        self.saved = False  # True if numbers from a CSV file are in use
        self.csv = None     # {name: (value, unit, source)} of the CSV file
        self.csv_needed = []  # names that the CSV file does not have
        self.run, self.id, self.records = None, "", []
        if _loading:
            self.run, self.id = _loading[0], _loading[1]
            _loading[2] = self
            if len(_loading) > 3:
                self.csv = _loading[3]
            self.records = [r for r in self.run.records
                            if r["script"] == self.id]
        # Each version record replaced some official values.
        self.versions = [r for r in self.records if r["type"] == "version"]

    @property
    def steps(self):
        return [v for s in self.sections for v in s.steps]

    @property
    def values(self):
        return self.inputs + self.steps

    @property
    def version_id(self):
        return self.versions[-1]["id"] if self.versions else ""

    @property
    def version_number(self):
        return len(self.versions) + 1

    def every_check(self):
        """(value, check) for each check. value is None if the value is gone."""
        return ([(v, c) for v in self.values for c in v.checks]
                + [(None, c) for c in self.orphans])

    def value(self, symbol):
        for v in self.values:
            if v.symbol == symbol:
                return v
        have = ", ".join(v.symbol for v in self.values)
        raise ValueError(
            f"'{self.title}' has no value '{symbol}'. It has: {have}")

    def signoffs(self, v):
        """(record, still true) for each sign-off in the current version.

        A sign-off that a person took back is not here.
        """
        taken_back = self.closed()
        return [(r, r.get("fingerprint") == v.fingerprint)
                for r in self.records
                if r["type"] == "signoff" and r.get("item") == v.symbol
                and r.get("version", "") == self.version_id
                and r["id"] not in taken_back]

    def comments(self, item):
        """item: a symbol, 'section:TITLE', or '' for the whole script."""
        return [r for r in self.records
                if r["type"] == "comment" and r.get("item", "") == item]

    def closed(self):
        """{id of a record: the record that closed it}."""
        return {r.get("target"): r for r in self.records if r["type"] == "close"}

    def say(self, slot, said):
        """The words to show in place of words of the script."""
        record = self.edits.get((slot, said))
        return record["text"].strip() if record else said

    def _moved(self, v, made_with):
        """True if a starting value differs from the one behind a fixed number.

        made_with: {symbol: SI number} that the CSV file names. For each other
        value, the number of the script counts.
        """
        if v.symbol in made_with:
            return not math.isclose(v.si, made_with[v.symbol], rel_tol=1e-9)
        scripted = getattr(v, "scripted", None)
        if scripted is None:  # it comes from another script
            return any(x.trial or x.replaced or x.stale for x in [v.link] + v.link.history(across=True)
                       ) if v.link else False
        return not math.isclose(v.si, scripted * parse_unit(v.unit)[0], rel_tol=1e-9)

    def _mark_stale(self):
        """Fail each number that the browser cannot compute for the values in use.

        This is a number from a CSV file, or from old code. It stays the same
        when a starting value changes, so it is wrong then. The failed check
        also turns red each value that uses it.
        """
        made_with = {}
        if self.csv:
            import showwork_values
            made_with = showwork_values.computed_at(self.csv, self.inputs)
        for v in self.steps:
            if not v.code or not (v.saved or self.legacy):
                continue
            if v.uses:  # the script says what goes in
                pool = v.history(across=True)
                inputs = [x for x in self.inputs if x in pool]
            else:  # read it from the script, or take every starting value
                import showwork_map
                names = None if self.legacy else showwork_map.feeds(
                    self.code_text, getattr(v, "at", 0))
                inputs = [x for x in self.inputs if names is None or x.symbol in names]
            changed = [x for x in inputs if self._moved(x, made_with)]
            if not changed:
                continue
            v.stale = True
            def before(x):
                if x.symbol in made_with:
                    number = made_with[x.symbol] / parse_unit(x.unit)[0]
                elif getattr(x, "scripted", None) is not None:
                    number = x.scripted
                else:
                    return x.label
                return f"{x.label} = {fmt(number)} {x.unit_text}".strip()

            were = ", ".join(map(before, changed))
            v.checks.append(Check(
                f"{v.label} is out of date", False, "fail",
                if_not=f"The browser cannot compute this number. It is still for {were}. "
                       "Run the script with the new value, and upload the new CSV file. "
                       "That file needs a row for each value that you changed, "
                       "such as T1,295,K."))
        if not any(v.stale for v in self.steps):
            return
        for figure in self.figures:
            if figure.get("from_csv"):
                figure["title"] += " (out of date)"
                figure["stale"] = True

    def apply_team_marks(self):
        """Put the team's flags and accepted checks on the values."""
        self._mark_stale()
        closed = self.closed()
        live = [r for r in self.records if r["id"] not in closed]
        values = {v.symbol: v for v in self.values}
        for r in sorted((r for r in self.records if r["type"] == "mark"), key=order):
            v = values.get(r.get("item"))
            if v:
                v.marked = bool(r.get("trivial"))
        # The newest tag of a value wins. A tag of a quest is not for the value.
        for r in sorted((r for r in live if r["type"] == "tag" and not r.get("quest")), key=order):
            v = values.get(r.get("item"))
            if v:
                v.tag = r.get("tag") if r.get("tag") == "fudge" else ""
                v.tagged = r if v.tag else None
        # The newest reason wins. An empty one gives the script's text again.
        newest = {r.get("item"): r for r in sorted(
            (r for r in self.records if r["type"] == "reason"), key=order)}
        for symbol, r in newest.items():
            if symbol in values and str(r.get("text", "")).strip():
                values[symbol].why = str(r["text"]).strip()
                values[symbol].reworded = r
        self._tune_checks()
        # A flag acts like a check that a person wrote. It stays until closed.
        for r in live:
            v = values.get(r.get("item"))
            if r["type"] != "flag" or v is None:
                continue
            flag = Check(f"{v.label} flagged by {r.get('name', '')}", False,
                         "fail" if r.get("level") == "fail" else "warn",
                         if_not=str(r.get("text", "")))
            flag.flag = r
            v.checks.append(flag)
        # A requirement is a limit that a person wrote on the website.
        replaced = {r.get("replaces") for r in self.records
                    if r["type"] == "require"}
        for r in sorted((r for r in live if r["type"] == "require"), key=order):
            if r["id"] not in replaced:
                self._require(values.get(r.get("item")), r)
        # An accept counts only for the same numbers, in the same version.
        for r in live:
            v = values.get(r.get("item"))
            if (r["type"] != "accept" or v is None
                    or r.get("version", "") != self.version_id):
                continue
            for c in v.checks:
                if c.ok or c.diff is None or c.label != r.get("check"):
                    continue
                if r.get("fingerprint") == v.check_mark(c):
                    c.accepted = r
                else:
                    c.expired_accept = r
        # Last, because the records above use the words of the script.
        import showwork_words
        showwork_words.apply(self)

    def _tune_checks(self):
        """A person can change or delete a check of the script on the website.

        The newest record for a check wins.
        """
        newest = {}
        for r in sorted((r for r in self.records if r["type"] == "tune"), key=order):
            newest[r.get("item"), r.get("check")] = r
        for v in self.values:
            for i, c in reversed(list(enumerate(v.checks))):
                r = newest.get((v.symbol, c.label))
                if not r or c.reference is None:
                    continue
                said = f"{c.expected} ±{c.within * 100:.3g}%"
                if not r.get("on", True):
                    del v.checks[i]
                    continue
                if r.get("rule") and not c.equation:  # a new limit of the team
                    new = self._limit(v, r)
                    new.title, new.label = new.label, c.label
                    new.reference, new.line = c.reference, c.line
                    new.source, new.quote = c.source, c.quote
                    v.checks[i] = c = new
                elif isinstance(r.get("tol"), (int, float)) and r["tol"] >= 0:
                    c.within = r["tol"] / 100
                    c.ok = abs(c.diff) <= c.within + 1e-12
                else:
                    continue  # restored: the script's own check
                c.edited, c.script_limit = r, said

    def _require(self, v, record):
        """Put one requirement of the team on a value."""
        (v.checks if v else self.orphans).append(self._limit(v, record))

    def _limit(self, v, record):
        """The check for one limit that a person wrote. It never raises."""
        try:
            if v is None:
                raise ValueError("The script has no value "
                                 f"'{record.get('item')}' now.")
            check = requirement(v, record)
        except Exception as error:  # never drop a requirement without a word
            check = Check(f"{record.get('label') or record.get('item')}: "
                          f"{record.get('limit', 'a requirement')}", False, "fail",
                          if_not=f"The page cannot check this. {error}")
            check.requirement = record
            return check
        try:  # does the uncertain range of the starting values cross the limit?
            around = self.spread(v) if check.ok else None
        except (ArithmeticError, ValueError):
            around = None
        if around:
            times = parse_unit(v.unit)[0] / parse_unit(record["unit"])[0]
            low, high = sorted(x * times for x in around)
            if low < check.bottom or high > check.top:
                check.risk = (low, high)
        return check

    def _new_value(self, key, symbol, unit, label, why):
        if any(v.symbol == symbol for v in self.values):
            raise ValueError(f"Two values use the symbol '{symbol}'. "
                             "Give each value its own symbol.")
        return Value(self, key, symbol, 0.0, unit, label, why)

    def input(self, symbol, number, unit, label, why, source=None, quote="",
              bounds=None, trivial=None, table=None):
        """A starting value. Give no source if your team chose it.

        bounds: (low, high) if you do not know the number well.
                The page then shows a range for each answer.
        trivial: True for a standard value, False for one that the team tunes.
                 Leave it out, and a value with a source and no bounds is
                 standard. The page lists the other values first.
        table:   the Table that the number is in, if you read it from one.
        """
        if table and table.row_of(number) is None:
            raise ValueError(f'{symbol}: {number} is not in the table "{table.title}".')
        scale, _ = parse_unit(unit)
        v = self._new_value(f"in{len(self.inputs)}", symbol, unit, label, why)
        v.source, v.quote, v.scripted = source, quote, number
        v.trivial, v.ranged, v.input_table = trivial, bool(bounds), table

        # A newer version of the official values wins over the script. It stops
        # when a person changes this number in the script itself.
        if self.versions:
            saved = self.versions[-1].get("values", {}).get(symbol)
            if saved and saved.get("was") == v.scripted:
                number, v.replaced = float(saved["value"]), self.versions[-1]
                number = int(number) if number.is_integer() else number

        trial = self.run.trial.get(self.id, {}).get(symbol) if self.run else None
        if trial is not None and trial != number:
            v.official, v.trial, number = number, True, trial

        # A range does not apply to a new number outside it.
        if (bounds and number != v.scripted
                and not bounds[0] <= number <= bounds[1]):
            bounds = None
        v.si, v.given, v.bounds = number * scale, number, bounds
        v.line = sys._getframe(1).f_lineno
        link = self.run.links_of(self.id).get(symbol) if self.run else None
        if link:
            self._follow(v, link)
        self.inputs.append(v)
        return v

    def _follow(self, v, link):
        """Feed a starting value from another script, as the website asked."""
        try:
            other = self.run.load(link["source"])
            theirs = other.value(link.get("source_item"))
            if theirs.dims != v.dims:
                raise ValueError(f"The units differ: {theirs.unit_text or 'no unit'} "
                                 f"and {v.unit_text or 'no unit'}.")
        except Exception as error:  # the page still shows, with the script's number
            v.broken_link = link
            v.checks.append(Check(
                f"The link for {v.label.lower()} does not work", False, "fail",
                if_not=f"This page uses the number of the script. {error}"))
            return
        v.web_link = link
        v.si, v.given, v.bounds = theirs.si, None, None
        v.official, v.trial, v.replaced = None, False, None
        self._take(v, theirs, other)

    def _take(self, v, theirs, other):
        """Attach a value of another script, with its failures and warnings."""
        v.link = theirs
        chain = theirs.history() + [theirs]
        if theirs.broken or theirs.failed_upstream:
            v.checks.append(Check(
                f"{v.label} comes from a failed check", False, "fail",
                if_not=f"“{other.title}” failed a check that changes this "
                       "number."))
        elif any(x.status == "warn" for x in chain):
            v.checks.append(Check(
                f"{v.label} rests on a warning", False, "warn",
                if_not=f"“{other.title}” has a warning about this number."))
        gone = self.run.status_of(other.id)
        if gone:
            v.checks.append(Check(
                f"{v.label} comes from an {gone['state']} page", False, "warn",
                if_not=f"“{other.title}” is {gone['state']}. Its numbers can be old."
                       + (f" {gone.get('reason')}" if gone.get("reason") else "")))
        v.from_accepted = theirs.leans_on_accept

    def use(self, script, symbol, why, label=None):
        """A starting value that another script computes.

        script: the file name without ".py", from the folder of this script.
        """
        if not self.run:
            raise ValueError("use() needs the runner. Run: python3 run.py")
        folder = posixpath.dirname(self.id)
        other = self.run.load(
            posixpath.normpath(posixpath.join(folder, script)))
        try:
            theirs = other.value(symbol)
        except ValueError as error:
            raise ValueError(f"{error} This script needs “{symbol}” from “{other.title}”. "
                             "Upload the new version of that script first.") from None
        v = self._new_value(f"in{len(self.inputs)}", symbol, theirs.unit,
                            label or theirs.said_label, why)
        v.borrowed = None if label else theirs
        v.si = theirs.si
        v.line = sys._getframe(1).f_lineno
        self._take(v, theirs, other)
        self.inputs.append(v)
        return v

    def section(self, title, question=""):
        self.sections.append(Section(title, question))

    @staticmethod
    def _compute(equation, values):
        missing = [n for n in equation.names if n not in values]
        extra = [n for n in values if n not in equation.names]
        if missing or extra:
            raise ValueError(
                f"'{equation.text}': missing {missing}, not used {extra}")
        for name, v in values.items():
            if not isinstance(v, Value):
                raise TypeError(
                    f"'{name}' must come from sheet.input() or sheet.step(). "
                    "A bare number has no source.")
        env = {n: (v.si, v.dims) for n, v in values.items()}
        try:
            return evaluate(equation.tree, env)
        except ValueError as error:
            raise ValueError(f"'{equation.text}': {error}") from None

    def step(self, equation, symbol, unit, label, why, note="", key=False,
             **values):
        """Apply an equation. Each keyword in **values feeds one variable."""
        if not self.sections:
            self.section("Steps")
        si, dims = self._compute(equation, values)
        section = self.sections[-1]
        v = self._new_value(f"s{len(self.steps)}", symbol, unit, label, why)
        v.si, v.equation, v.note, v.key_result = si, equation, note, key
        v.uses = {n: values[n] for n in equation.names}
        v.number = f"{len(self.sections)}.{len(section.steps) + 1}"
        v.line = sys._getframe(1).f_lineno
        for used in dict.fromkeys(values.values()):
            used.used_by.append(v)
        if dims != v.dims:
            v.checks.append(Check(
                "Units do not match", False, "fail",
                if_not=f"The equation gives {dims_text(dims)}. "
                       f"The script asked for {unit}."))
        section.steps.append(v)
        return v

    def from_code(self, symbol, number, unit, label, why, lines=(0, 0)):
        """A number that old code computes, for example in a loop.

        No equation shows it, so a sweep cannot change it.
        """
        scale, dims = parse_unit(unit)
        from_file = False
        if self.csv is not None:
            import showwork_values
            if symbol in self.csv:
                text, given, _ = self.csv[symbol]
                size, theirs = parse_unit(given or unit)
                if theirs != dims:
                    raise ValueError(f"The CSV file gives {symbol} in {given}. It needs {unit}.")
                number = showwork_values.number(symbol, text) * size / scale
                from_file = self.saved = True
            elif isinstance(number, showwork_values.Missing):
                self.csv_needed.append(f"{symbol} [{unit}]")
                # the run goes on, to list every name. Each stand-in differs,
                # so that a difference of two does not divide by zero.
                number = 1 + 0.013 * len(self.csv_needed)
        if not self.sections:
            self.section("Steps")
        section = self.sections[-1]
        v = self._new_value(f"s{len(self.steps)}", symbol, unit, label, why)
        v.si, v.code, v.line = number * scale, tuple(lines), lines[0]
        v.saved = from_file
        frame = sys._getframe(1)  # the line of the script that asked
        while frame and frame.f_code.co_name != "<module>":
            frame = frame.f_back
        v.at = frame.f_lineno if frame else 0
        v.number = f"{len(self.sections)}.{len(section.steps) + 1}"
        section.steps.append(v)
        return v

    def check(self, value, label, expect, within, unit=None, source=None,
              quote="", if_not="", level="fail", **values):
        """Compare a value with a second opinion.

        expect: a number (also give unit, source, quote)
                or an Equation (also give its values).
        within: 0.10 means that 10% difference is acceptable.
        level:  'fail' or 'warn'.
        """
        equation = None
        if isinstance(expect, Equation):
            equation, source, quote = expect, expect.source, expect.quote
            reference, dims = self._compute(expect, values)
        else:
            scale, dims = parse_unit(unit)
            reference = expect * scale
        if dims != value.dims:
            raise ValueError(f"Check '{label}': the units do not match")
        diff = (value.si - reference) / abs(reference)
        scale = parse_unit(value.unit)[0]
        result = Check(
            label, abs(diff) <= within, level, got=value.text,
            expected=f"{fmt(reference / scale)} {value.unit_text}".strip(),
            diff=diff, within=within, source=source, quote=quote,
            if_not=if_not, equation=equation)
        result.line = sys._getframe(1).f_lineno
        result.reference = reference
        if reference == 1:
            result.limit = value.limit
            result.verdict = value.verdict
        value.checks.append(result)

    def unverified(self, value, todo):
        """Mark a value that nobody has checked yet: a guess or an unread source.

        It shows as a warning, and every value that uses it rests on a warning.
        A person can pass it on the website after they check it. The pass ends
        when the number changes. todo: what to measure or read.
        """
        result = Check(f"Not verified: {value.label}", False, "warn", got=value.text,
                       expected="a measured or sourced value", if_not=todo)
        result.unverified = True
        result.line = sys._getframe(1).f_lineno if sys._getframe(1).f_code.co_filename != __file__ else value.line
        value.checks.append(result)

    strict = False  # True after require_sources()

    def require_sources(self):
        """Each starting value of this page is not verified until it has a source
        with a file or a link, or a person signs it off."""
        self.strict = True

    def mark_unverified(self):
        """Every starting value is not verified until it has a source or a sign-off.

        A source counts if it has a file or a link. A sign-off by a person, for the
        number as it is now, also clears the warning of unverified().
        """
        for v in self.inputs:
            if v.link:
                continue  # the other page says whether its number is verified
            source = v.source
            sourced = bool(source and (source.file or source.url))
            if self.strict and not sourced and not any(c.unverified for c in v.checks):
                self.unverified(v, "")
            signed = next((r for r, ok in self.signoffs(v)
                           if ok and not avatar_is_ai(r.get("name", ""))), None)
            if signed:  # verified: no warning, and nothing "accepted" to show
                v.checks = [c for c in v.checks if not c.unverified]

    def results(self, *values):
        """The answers. The page shows them first, in this order."""
        self.answers = list(values)

    @staticmethod
    def recompute(changes):
        """Give a function: value -> its number (SI) with some values changed.

        changes: {Value: new number in SI units}
        """
        known = dict(changes)

        def now(v):
            if v not in known:
                if v.link:
                    known[v] = now(v.link)
                elif v.equation:
                    env = {n: (now(u), u.dims) for n, u in v.uses.items()}
                    known[v] = evaluate(v.equation.tree, env)[0]
                else:
                    known[v] = v.si
            return known[v]
        return now

    @staticmethod
    def starting_values(value):
        """The typed numbers behind a value, in this script and earlier ones."""
        found = [v for v in value.history(across=True) + [value]
                 if not v.equation and not v.link and not v.code]
        return sorted(found, key=lambda v: (v.sheet.id, int(v.key[2:])))

    def sorted_inputs(self):
        """{group: starting values}. In a group, problems and ranges come first."""
        found = {"judgment": [], "linked": [], "standard": []}
        for v in self.inputs:
            found[v.group].append(v)
        found["judgment"].sort(key=lambda v: (v.status not in ("fail", "warn"),
                                              not v.ranged, int(v.key[2:])))
        return found

    def all_inputs(self):
        """Each number that a person can change to move this sheet."""
        found = dict.fromkeys(v for v in self.inputs if not v.link)
        for v in self.inputs:
            if v.link:
                found.update(dict.fromkeys(self.starting_values(v)))
        return list(found)

    @staticmethod
    def movable(value):
        """True if the equations alone give this value.

        A number from old code stays the same when an input changes.
        """
        return not any(v.code for v in value.history(across=True) + [value])

    def uncertain(self, value):
        """The starting values with bounds that feed this value."""
        if not self.movable(value):
            return []
        return [v for v in self.starting_values(value) if v.bounds]

    def spread(self, value):
        """(low, high) of a value, in its unit. None if no input has bounds.

        It tries each uncertain input at its low end and at its high end.
        """
        unknown = self.uncertain(value)
        if not unknown:
            return None
        ends = [[b * parse_unit(v.unit)[0] for b in v.bounds] for v in unknown]
        found = [self.recompute(dict(zip(unknown, combo)))(value)
                 for combo in itertools.product(*ends)]
        scale = parse_unit(value.unit)[0]
        return min(found) / scale, max(found) / scale

    def equations(self):
        """Each equation one time, with each step that uses it."""
        found = {}
        for v in self.steps:
            if v.equation:
                found.setdefault(id(v.equation), (v.equation, []))[1].append(v)
        return list(found.values())

    def summary(self):
        lines = [self.title, ""]
        width = max((len(v.label) for v in self.answers), default=0)
        for v in self.answers:
            flag = ("   <- DO NOT USE: failed check"
                    if v.broken or v.failed_upstream else
                    "   <- does not meet a requirement" if v.missed else "")
            around = self.spread(v)
            likely = (f"   (range {around[0]:.3g} to {around[1]:.3g})"
                      if around else "")
            lines.append(f"  {v.label:<{width}}  {v.text}{likely}{flag}")
        lines.append("")
        for v, c in self.every_check():
            if c.ok:
                continue
            where = f"step {v.number}" if v and v.number else "input"
            detail = (f": it is {c.got}" if c.requirement and c.got else
                      f": {c.got}, expected {c.expected} ({c.diff:+.0%})"
                      if c.diff is not None else f": {c.if_not}")
            kind = c.level.upper()
            if c.accepted:
                kind = "ACCEPTED"
                detail += (f"   by {c.accepted.get('name', '')}: "
                           f"{c.accepted.get('reason', '')}")
            lines.append(f"  {kind}  {where}  {c.label}{detail}")
        if self.saved:
            lines.append(f"  CSV  numbers from {self.saved_from()}")
        return "\n".join(lines)

    def saved_from(self):
        """Where the numbers of the CSV file come from, in its own words."""
        return "; ".join(self.csv_sources()) or "a CSV file with no source"

    def csv_sources(self):
        """Each source in the CSV file, one time."""
        return list(dict.fromkeys(s for _, _, s in (self.csv or {}).values() if s))

    def show(self, path=None):
        """Write the page, print a summary, and open the page.

        Under run.py or the website, this does nothing. They draw the page.
        To not open the page, add --no-open to the command.
        """
        if self.run:
            return None
        import showwork_page

        script = Path(sys.argv[0]).resolve()
        path = Path(path).resolve() if path else script.with_suffix(".html")
        self.figures += take_figures(set())  # matplotlib figures, if any
        path.write_text(showwork_page.render(self, script.name),
                        encoding="utf-8")
        print(self.summary())
        print(f"\nPage: {path}")
        if "--no-open" not in sys.argv and not os.environ.get("SHOWWORK_NO_OPEN"):
            webbrowser.open(path.as_uri())
        return path
