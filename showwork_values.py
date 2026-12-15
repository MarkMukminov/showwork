"""Numbers for a script that needs a module the browser cannot run.

A script can use a module such as cantera. The person runs the script on a
computer that has the module, and imports a CSV file with the numbers:

    name,value,unit,source
    D,2304.5,m/s,Cantera 3.2.0 on 2026-12-14

name is the symbol in sheet.from_code(), or "table title | column" for a table
(its values have ";" between them). The page then runs the same script, with a
stand-in for the module, and takes each of these numbers from the file.
"""
import ast
import contextlib
import csv
import functools
import importlib.util
import io
import linecache
import re
import sys
import sysconfig
import types
from pathlib import Path

import showwork

HEAD = ["name", "value", "unit", "source"]
# The browser has these. Each other module outside Python needs the CSV file.
BROWSER = {"numpy", "scipy", "matplotlib", "pandas", "sympy", "mpmath",
           "sklearn", "PIL", "networkx", "yaml"}


class NeedsCsvError(ValueError):
    """The page needs numbers that only a CSV file can give here."""


def is_csv(text):
    first = (text or "").lstrip("\ufeff \n").split("\n", 1)[0]
    return first.replace(" ", "").replace('"', "").lower().startswith("name,value")


def read(text):
    """{name: (value as text, unit, source)}."""
    found = {}
    rows = csv.DictReader(io.StringIO(text.lstrip("\ufeff \n")), skipinitialspace=True)
    for row in rows:
        row = {k.strip().lower(): (v or "").strip() for k, v in row.items() if k}
        if row.get("name"):
            found[row["name"]] = (row.get("value", ""), row.get("unit", ""),
                                  row.get("source", ""))
    return found


AT = re.compile(r"\bat\s+(\w+)\s*=\s*(-?\d+(?:\.\d+)?(?:[eE]-?\d+)?)\s*([A-Za-z]\w*(?:/\w+)*)?")


def computed_at(csv_rows, inputs):
    """{symbol: SI number} of the starting values that the file was made with.

    A row with the symbol of a starting value says it. So does "at T1 = 295 K"
    in the source column. A value that the file does not name had the number of
    the script.
    """
    by_symbol = {v.symbol: v for v in inputs}
    said = [match.groups() for _, _, source in csv_rows.values()
            for match in AT.finditer(source)]
    said += [(name, value, unit) for name, (value, unit, _) in csv_rows.items()
             if name in by_symbol]
    found = {}
    for symbol, text, unit in said:  # a row comes last, so it wins
        v = by_symbol.get(symbol)
        if not v:
            continue
        size, dims = showwork.parse_unit(v.unit)
        try:
            other = showwork.parse_unit(unit) if unit else (size, dims)
            if other[1] == dims:
                found[symbol] = float(text) * other[0]
        except ValueError:
            pass  # not a unit: the words after the number
    return found


def number(name, text):
    try:
        return float(text)
    except ValueError:
        raise NeedsCsvError(f"The CSV file has no number for {name}: '{text}'.") from None


def imports(tree):
    """(module, the name that the script uses) for each import."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name, alias.asname or alias.name.split(".")[0]
        elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
            for alias in node.names:
                yield node.module, alias.asname or alias.name


def in_python(name):
    """True for a module that comes with Python."""
    names = getattr(sys, "stdlib_module_names", None)  # Python 3.10 and later
    if names is not None:
        return name in names
    if name in sys.builtin_module_names:
        return True
    spec = importlib.util.find_spec(name)
    origin = str(spec.origin) if spec else ""
    return (origin.startswith(sysconfig.get_paths()["stdlib"])
            and "site-packages" not in origin)


def needed(code, folder=None):
    """The modules that the script imports and the browser cannot run.

    folder: a folder of the website. The browser has the files in it.
    """
    found = set()
    for module, _ in imports(ast.parse(code)):
        top = module.split(".")[0]
        if (top in BROWSER or top.startswith("showwork") or in_python(top)
                or (folder and (folder / f"{top}.py").is_file())):
            continue
        found.add(module)
    return sorted(found)


def statements(body):
    """(statement, its block) for the script and each block in it."""
    for node in body:
        yield node, body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        for field in ("body", "orelse", "finalbody"):
            yield from statements(getattr(node, field, []))
        for handler in getattr(node, "handlers", []):
            yield from statements(handler.body)


def target_names(node):
    if isinstance(node, ast.Name):
        return {node.id}
    if isinstance(node, (ast.Tuple, ast.List)):
        return set().union(*[target_names(e) for e in node.elts])
    if isinstance(node, (ast.Subscript, ast.Attribute, ast.Starred)):
        return target_names(node.value)
    return set()


def dependents(tree, missing):
    """The functions that use a missing module, also through another name."""
    uses_it = {alias for module, alias in imports(tree) if module in missing}
    found = [node for node, _ in statements(tree.body)]

    def uses(node):
        return any(isinstance(n, ast.Name) and n.id in uses_it for n in ast.walk(node))

    while True:
        before = len(uses_it)
        for node in found:
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                if uses(node):
                    uses_it.add(node.name)
            elif (isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign))
                    and node.value is not None and uses(node.value)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                for target in targets:
                    uses_it |= target_names(target)
        if len(uses_it) == before:
            return {n.name for n in found
                    if isinstance(n, ast.FunctionDef) and n.name in uses_it}


def rewrite(code, path, missing):
    """The compiled script. A function that needs the module does not run: it
    gives a stand-in. One that writes on the sheet still runs."""
    tree = ast.parse(code, str(path))
    skip = dependents(tree, missing)
    sheets = {n.id for node, _ in statements(tree.body)
              if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call)
              and getattr(node.value.func, "id", "") == "Sheet"
              for t in node.targets for n in ast.walk(t) if isinstance(n, ast.Name)}
    for node, block in list(statements(tree.body)):
        if (isinstance(node, ast.FunctionDef) and node.name in skip
                and not any(isinstance(n, ast.Name) and n.id in sheets
                            for n in ast.walk(node))):
            line = ast.parse(f"{node.name} = __skip__({node.name!r}, {node.name})").body[0]
            for piece in ast.walk(line):
                ast.copy_location(piece, node)
            block.insert(block.index(node) + 1, line)
    ast.fix_missing_locations(tree)
    return compile(tree, str(path), "exec")


class Missing:
    """Stands in for a thing from a module that is not here. Math gives the same."""

    def __init__(self, name="value"):
        self._name = name

    def __getattr__(self, attr):
        if attr.startswith("__"):
            raise AttributeError(attr)
        return Missing(attr)

    def _same(self, *args, **kwargs):
        return Missing(self._name)

    __call__ = __getitem__ = __round__ = __neg__ = __pos__ = __abs__ = _same
    __add__ = __radd__ = __sub__ = __rsub__ = __mul__ = __rmul__ = _same
    __truediv__ = __rtruediv__ = __pow__ = __rpow__ = _same

    def __lt__(self, other):
        return False

    __gt__ = __le__ = __ge__ = __lt__


def stand_in(name):
    module = types.ModuleType(name)

    def attribute(attr):
        if attr.startswith("__"):
            raise AttributeError(attr)
        return Missing(f"{name}.{attr}")

    module.__getattr__ = attribute
    return module


@contextlib.contextmanager
def stand_ins(missing):
    """Put a stand-in in place of each missing module, for one run."""
    names = sorted({".".join(m.split(".")[:i + 1])
                    for m in missing for i in range(m.count(".") + 1)})
    before = {name: sys.modules.get(name) for name in names}
    for name in names:
        sys.modules[name] = stand_in(name)
        parent, _, child = name.rpartition(".")
        if parent:
            setattr(sys.modules[parent], child, sys.modules[name])
    try:
        yield
    finally:
        for name, module in before.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module


def stub(name, function):
    @functools.wraps(function)
    def wrapper(*args, **kwargs):
        return Missing(name)
    return wrapper


def run(path, code):
    """Run a script with a stand-in for each module the browser cannot run."""
    missing = needed(code)
    # many folders above __file__, for a script that asks for them
    shown = f"/_csv/1/2/3/4/5/6/scripts/{Path(path).name}"
    names = {"__name__": "__main__", "__file__": shown, "__builtins__": __builtins__,
             "__skip__": stub}
    linecache.cache[str(path)] = (len(code), None, code.splitlines(True), str(path))
    with stand_ins(missing):
        exec(rewrite(code, path, missing), names)
    return names


def write(sheet, source):
    """The CSV text for the numbers that the code of a sheet computed."""
    out = io.StringIO()
    rows = csv.writer(out, lineterminator="\n")
    rows.writerow(HEAD)
    for v in sheet.inputs:  # what the numbers were computed with
        scale = showwork.parse_unit(v.unit)[0]
        rows.writerow([v.symbol, repr(float(v.si / scale)), v.unit, source])
    for v in sheet.steps:
        if v.code:
            scale = showwork.parse_unit(v.unit)[0]
            rows.writerow([v.symbol, repr(float(v.si / scale)), v.unit, source])
    for figure in sheet.figures:
        if figure["kind"] == "table" and not figure.get("traced"):
            for i, column in enumerate(figure["columns"]):
                rows.writerow([f"{figure['title']} | {column}",
                               ";".join(str(r[i]) for r in figure["rows"]), "", source])
    return out.getvalue()
