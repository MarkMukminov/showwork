"""Draw a simple map of how code got a number that no equation shows.

A solver such as cantera gives a number with no equation. This module reads the
script, and shows the chain of functions that led to the number: what each
function gave to the solver, and the formulas in its lines. It runs nothing, and
it adds no formula of its own.
"""
import ast
import re

from showwork import name_tex

# The names of a solver object, as the letters that a person writes.
LETTERS = {
    "T": "T", "P": "P", "Y": "Y", "X": "X", "density": "rho", "gas_constant": "R",
    "enthalpy_mass": "h", "sound_speed": "a", "cp_mass": "c_p",
    "molecular_weights": "W_k", "mean_molecular_weight": "W_mean",
    "partial_molar_enthalpies": "H_k",
}
RATES = r"\dot{\omega}_k"  # net production rates
STATE = {"T": "temperature", "P": "pressure", "X": "mixture", "D": "density",
         "Y": "mass fractions", "V": "volume per mass", "H": "enthalpy",
         "S": "entropy", "U": "energy"}
CALLS = {
    "equilibrate": "solves chemical equilibrium",
    "set_unnormalized_mass_fractions": "gets the mass fractions",
    "Solution": "reads the mechanism file",
    "species": "lists the species", "reactions": "lists the reactions",
    "IdealGasReactor": "makes a closed reactor with this gas",
    "ReactorNet": "makes the time solver for the reactor",
    "step": "moves forward by one time step",
}
HELD = {"TV": "temperature and volume", "TP": "temperature and pressure",
        "UV": "energy and volume", "HP": "enthalpy and pressure",
        "SV": "entropy and volume", "SP": "entropy and pressure"}
MATHS = {"sqrt", "log", "exp", "sin", "cos", "tan", "abs", "dot", "min", "max"}


class Skip(Exception):
    """A piece of code that is not a formula."""


def dotted(node):
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
    return parts[::-1]


# ---------------------------------------------------------------- formulas

def letters(name):
    """A name of the code as symbols: rho1 is rho with a small 1."""
    if name in ("drho", "dT", "dP", "dY"):
        return "d" + name_tex(name[1:])
    plain = re.fullmatch(r"([A-Za-z]+?)(\d+)", name)
    if plain:
        name = f"{plain[1]}_{plain[2]}"
    return name_tex({"cp": "c_p", "TvN": "T_vN"}.get(name, name))


def latex(node, strength=0):
    """One expression as LaTeX. Strength sets the brackets."""
    text, own = _latex(node)
    return rf"\left({text}\right)" if own < strength else text


def _latex(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return f"{node.value:g}", 4
    if isinstance(node, ast.Name):
        return letters(node.id), 4
    if isinstance(node, ast.Attribute):
        if node.attr == "x" and isinstance(node.value, ast.Name):
            return letters(node.value.id), 4  # the answer of a solver
        if node.attr == "net_production_rates":
            return RATES, 4
        return letters(LETTERS.get(node.attr, node.attr)), 4
    if isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant):
        return f"{latex(node.value, 4)}_{{[{node.slice.value}]}}", 4
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return f"-{latex(node.operand, 2)}", 2
    if isinstance(node, ast.BinOp):
        a, b = node.left, node.right
        if isinstance(node.op, ast.Add):
            return f"{latex(a, 1)} + {latex(b, 1)}", 1
        if isinstance(node.op, ast.Sub):
            return f"{latex(a, 1)} - {latex(b, 2)}", 1
        if isinstance(node.op, ast.Mult):
            joint = r" \times " if isinstance(b, ast.Constant) else r"\,"
            return f"{latex(a, 2)}{joint}{latex(b, 2)}", 2
        if isinstance(node.op, ast.Div):
            return rf"\dfrac{{{latex(a)}}}{{{latex(b)}}}", 3
        if isinstance(node.op, ast.Pow):
            return f"{latex(a, 4)}^{{{latex(b)}}}", 3
    if isinstance(node, ast.Call) and not node.keywords:
        name = (dotted(node.func) or [""])[-1]
        args = node.args
        if name == "sqrt" and len(args) == 1:
            return rf"\sqrt{{{latex(args[0])}}}", 4
        if name == "dot" and len(args) == 2:
            return rf"\textstyle\sum {latex(args[0], 2)}\,{latex(args[1], 2)}", 2
        if name in MATHS and args:
            inside = ",".join(latex(a) for a in args)
            return rf"\{'ln' if name == 'log' else name}\left({inside}\right)", 4
    raise Skip


def worth(node):
    """Is this math on names, and more than a change of unit?"""
    if isinstance(node, ast.BinOp):
        sides = (node.left, node.right)
        scale = any(isinstance(s, ast.Constant) and isinstance(s.value, (int, float))
                    and s.value and f"{float(s.value):e}".startswith("1.000000e")
                    for s in sides)
        if scale and isinstance(node.op, (ast.Mult, ast.Div)):
            return any(worth(s) for s in sides)
        return any(isinstance(n, (ast.Name, ast.Attribute)) for n in ast.walk(node))
    if isinstance(node, ast.Call):
        return (dotted(node.func) or [""])[-1] in ("sqrt", "dot", "log", "exp")
    return False


def formula(left, value):
    try:
        right = latex(value)
        return f"{latex(left)} = {right}" if left is not None else right
    except Skip:
        return None


# ---------------------------------------------------------------- what a function does

def own_nodes(function):
    """The statements of a function in order, without its inner functions."""
    def walk(body):
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                continue
            yield node
            for name in ("body", "orelse", "finalbody"):
                yield from walk(getattr(node, name, []) or [])
    return walk(function.body)


def calls_in(node):
    """The calls of one statement, without those in the statements inside it."""
    if isinstance(node, (ast.If, ast.While)):
        roots = [node.test]
    elif isinstance(node, ast.For):
        roots = [node.iter]
    elif isinstance(node, (ast.Try, ast.With, ast.Raise)):
        roots = []
    else:
        roots = [node]
    return [n for r in roots for n in ast.walk(r) if isinstance(n, ast.Call)]


def steps_of(function, functions, seen=()):
    """[(kind, text, inner steps)] for the lines of a function, in order.

    kind: "math" (LaTeX), "tool" (words about a solver), or "loop" (a solver
    that calls an inner function many times).
    """
    inner = {n.name: n for n in ast.walk(function)
             if isinstance(n, ast.FunctionDef) and n is not function}
    out, done = [], set()

    def add(kind, text, more=()):
        if text and (kind, text) not in done:
            done.add((kind, text))
            out.append((kind, text, list(more)))

    solved = set()

    def solve(name, words):
        solved.add(name)
        target = inner.get(name) or functions.get(name)
        if target and name not in seen:
            add("loop", words, steps_of(target, functions, (*seen, name)))

    for node in own_nodes(function):
        for call in calls_in(node):
            path = dotted(call.func)
            name = path[-1] if path else ""
            first = call.args[0].id if call.args and isinstance(call.args[0], ast.Name) else ""
            if name in ("brentq", "bisect", "newton", "fsolve", "root_scalar"):
                solve(first, f"Find the input of {first}() that makes its result zero")
            elif name in ("minimize_scalar", "minimize"):
                solve(first, f"Find the input of {first}() that makes its result smallest")
            elif name in ("BDF", "RK45", "Radau", "LSODA", "solve_ivp", "odeint"):
                solve(first, f"Step the equations of {first}() forward, a little at a time")
            elif name in CALLS:
                held = call.args[0].value if (name == "equilibrate" and call.args
                                              and isinstance(call.args[0], ast.Constant)) else ""
                add("tool", CALLS[name] + (f" at fixed {HELD.get(held, held)}" if held else ""))
            elif len(path) == 1 and name in inner and name not in seen and name not in solved:
                add("loop", f"Run {name}()", steps_of(inner[name], functions, (*seen, name)))
            elif len(path) == 1 and name in functions and name not in seen:
                add("loop", f"Run {name}()", steps_of(functions[name], functions, (*seen, name)))

        if isinstance(node, ast.Assign):
            target = node.targets[0]
            if isinstance(target, ast.Attribute) and set(target.attr) <= set(STATE):
                add("tool", "gets the state: " + ", ".join(STATE[c] for c in target.attr))
            elif isinstance(target, ast.Tuple) and isinstance(node.value, ast.Tuple):
                for left, value in zip(target.elts, node.value.elts):
                    if worth(value):
                        add("math", formula(left, value))
            elif worth(node.value):
                add("math", formula(target, node.value))
        elif isinstance(node, ast.Return) and node.value is not None:
            values = node.value.elts if isinstance(node.value, ast.Tuple) else [node.value]
            for value in values:
                if worth(value):
                    text = formula(None, value)
                    add("math", text and rf"\text{{gives }} {text}")
    return out


# ---------------------------------------------------------------- the chain of functions

def assigned(node):
    return [n.id for t in getattr(node, "targets", []) for n in ast.walk(t)
            if isinstance(n, ast.Name)]


def read_names(node):
    return [n.id for n in ast.walk(node) if isinstance(n, ast.Name)]


def chain(target, functions, module):
    """The functions that feed the target, first one first, then the target."""
    order, used_by = [], ""
    for caller in functions.values():
        body = [n for n in own_nodes(caller)
                if isinstance(n, (ast.Assign, ast.Return)) and n.value is not None]
        def local(node):
            call = node.value
            if isinstance(call, ast.Call) and isinstance(call.func, ast.Name):
                return call.func.id if call.func.id in functions else None

        here = [i for i, n in enumerate(body) if local(n) == target]
        if not here:
            continue

        def need(index):
            node = body[index]
            for name in read_names(node.value):
                for j in range(index - 1, -1, -1):
                    if name in assigned(body[j]):
                        if local(body[j]):
                            need(j)
                        else:  # read from a solver object: find who set it last
                            objects = {a.value.id for a in ast.walk(body[j].value)
                                       if isinstance(a, ast.Attribute)
                                       and isinstance(a.value, ast.Name)}
                            for k in range(j - 1, -1, -1):
                                if local(body[k]) and objects & set(read_names(body[k].value)):
                                    need(k)
                                    break
                        break
            if local(node) and local(node) not in order:
                order.append(local(node))

        need(here[0])
        used_by = caller.name
        break
    order = order or [target]
    # an object made once at the top of the script, such as a gas
    first = []
    used = {a.arg for name in order for a in functions[name].args.args}
    for node in module.body:
        if (isinstance(node, ast.Assign) and isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Name)
                and node.value.func.id in functions
                and not calls_sheet(functions[node.value.func.id], functions)
                and used & set(assigned(node))):
            first.append(node.value.func.id)
    return [n for n in first if n not in order] + order, used_by


def writes_on_sheet(function):
    return any(isinstance(n, ast.Attribute) and n.attr in ("from_code", "used_by")
               for n in ast.walk(function))


def calls_sheet(function, functions):
    """Does it write on the sheet, or call a function that does?"""
    return writes_on_sheet(function) or any(
        isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
        and n.func.id in functions and writes_on_sheet(functions[n.func.id])
        for n in ast.walk(function))


def text_inputs(code, functions, module, caller, at):
    """What the script typed for the solver, such as a mixture: [(code, meaning)].

    It reads the last line before `at` that calls the function `caller`.
    """
    top = [n for stmt in module.body if not isinstance(stmt, ast.FunctionDef)
           for n in ast.walk(stmt)]
    calls = [n for n in top if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
             and n.func.id == caller and n.lineno <= at]
    if not calls:
        return []
    constants = {name: node for node in module.body if isinstance(node, ast.Assign)
                 and isinstance(node.value, (ast.Dict, ast.List, ast.Constant))
                 for name in assigned(node)}
    found = []
    for arg in max(calls, key=lambda n: n.lineno).args:
        meaning = ""
        if isinstance(arg, ast.Call) and isinstance(arg.func, ast.Name):
            returns = [n.value for n in getattr(functions.get(arg.func.id), "body", [])
                       if isinstance(n, ast.Return) and n.value is not None]
            meaning = ast.get_source_segment(code, returns[0]) if returns else ""
        elif isinstance(arg, ast.Subscript) and isinstance(arg.value, ast.Name):
            node = constants.get(arg.value.id)
            meaning = ast.get_source_segment(code, node) if node else ""
        if meaning:
            found.append((ast.get_source_segment(code, arg), meaning))
    return found


def feeds(code, at):
    """The symbols of the starting values that feed the line `at`.

    None if the script does not show it. Then the caller takes all of them.
    """
    try:
        module = ast.parse(code or "")
    except SyntaxError:
        return None
    known = {}  # variable -> symbols of starting values that it holds

    def read(node):
        found = set()
        for n in ast.walk(node):
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
                found |= known.get(n.id, set())
        return found

    def walk(body):
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                continue
            inner = [n for name in ("body", "orelse", "finalbody")
                     for n in getattr(node, name, []) or []]
            if inner:
                if isinstance(node, ast.For):
                    for n in ast.walk(node.target):
                        if isinstance(n, ast.Name):
                            known[n.id] = read(node.iter)
                got = walk(inner)
                if got is not None:
                    return got
                continue
            if node.lineno <= at <= node.end_lineno:
                return read(node)
            if isinstance(node, ast.Assign):
                held, value = read(node.value), node.value
                if (isinstance(value, ast.Call) and dotted(value.func)[-1:] == ["input"]
                        and value.args and isinstance(value.args[0], ast.Constant)):
                    held = {value.args[0].value}
                for target in node.targets:
                    for n in ast.walk(target):
                        if isinstance(n, ast.Name):
                            known[n.id] = held
        return None

    return walk(module.body) or None


def build(code, lines, at):
    """What the map shows: {"steps": [...], "texts": [...], "line": str}.

    code:  the script. lines: the lines that from_code() names.
    at:    the line of the script that asked for the number.
    """
    try:
        module = ast.parse(code or "")
    except SyntaxError:
        return None
    functions = {n.name: n for n in module.body if isinstance(n, ast.FunctionDef)}
    start = lines[0] if lines else 0
    target = next((f for f in functions.values()
                   if f.lineno <= start <= f.end_lineno and not writes_on_sheet(f)), None)
    steps, caller = [], ""
    if target:
        names, caller = chain(target.name, functions, module)
        for name in names:
            function = functions[name]
            doc = (ast.get_docstring(function) or "").split("\n\n")[0]
            steps.append((name, " ".join(doc.split()), steps_of(function, functions, (name,))))
    # the line of the script itself, if it does math that is not in a function
    line = next((ast.get_source_segment(code, n) for n in module.body
                 if at and n.lineno <= at <= n.end_lineno), "")
    if not steps and not line:
        return None
    return {"steps": steps, "line": "" if steps else line,
            "texts": text_inputs(code, functions, module, caller, at) if steps else []}
