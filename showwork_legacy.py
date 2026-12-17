"""Old scripts, with no change to them.

An AI reads the old script and writes a template beside it:
    scripts/FOLDER/NAME.py            the old script, as it was
    scripts/FOLDER/NAME.audit.json    the template

showwork builds the page from the template. It also runs the old script and
compares each number. So a template that is wrong shows as wrong.

The template is data only. Nothing in it runs as code. An equation can use
only + - * / **, sqrt, exp, log, and pi.
"""
import ast
import json
import math
from pathlib import Path

from showwork import Check, Equation, Sheet, Source, fmt, parse_unit, run_file

ENDING = ".audit.json"
CLOSE_ENOUGH = 0.005  # 0.5%: a template can round a constant a little
# These words are arguments of sheet.step(), so a symbol cannot use them.
TAKEN = ("equation", "symbol", "unit", "label", "why", "note", "key")

FROM_CODE = Source(
    "The old code",
    "An AI read this equation from the old script. It names no outside source.")


def load(path, text=None):
    """Read a template. The error says what to repair."""
    name = Path(path).name
    if text is None:
        text = Path(path).read_text(encoding="utf-8")
    if not text.lstrip("\ufeff \n\t").startswith(("{", "[")):
        raise ValueError("The second file is not a showwork file. A template is JSON. A "
                         "CSV file of numbers starts with the line name,value,unit,source.")
    try:
        data = json.loads(text)
    except ValueError as error:
        raise ValueError(f"{name} is not valid JSON: {error}") from None
    if not isinstance(data, dict) or data.get("showwork_template") != 1:
        raise ValueError(f'{name} must be an object with "showwork_template": 1.')
    return data


def need(item, where, *fields):
    if not isinstance(item, dict):
        raise ValueError(f"{where} must be an object {{...}}.")
    missing = [f for f in fields if item.get(f) in (None, "")]
    if missing:
        raise ValueError(f"{where} needs: {', '.join(missing)}.")


def assigned_lines(code):
    """{name: the first line that gives this name a value}."""
    found = {}
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return found
    for node in ast.walk(tree):
        targets = (node.targets if isinstance(node, ast.Assign)
                   else [node.target] if isinstance(node, (ast.AnnAssign, ast.AugAssign))
                   else [])
        for target in targets:
            for part in ast.walk(target):
                if isinstance(part, ast.Name):
                    found[part.id] = min(node.lineno, found.get(part.id, node.lineno))
    return found


def code_number(variables, name):
    """The number that the old script has in a variable. None if it has none."""
    x = variables.get(name) if name else None
    if x is None or isinstance(x, (bool, str)):
        return None
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def run_old(path, code=None):
    """Run the old script. Gives (variables, printed, figures, error)."""
    if code is None and not path.is_file():
        return {}, "", [], f"The file {path.name} is not here."
    try:
        return (*run_file(path, code), "")
    except (Exception, SystemExit) as problem:
        return {}, "", [], f"{type(problem).__name__}: {problem}"


def build(path, template=None, uploaded=None):
    """Make the sheet of an old script. Run() calls this.

    template, uploaded: the texts of an uploaded version, in place of the files.
    """
    path = Path(path)
    data = load(path, template)
    need(data, path.name, "title")
    old = path.with_name(path.name[:-len(ENDING)] + ".py")
    code = uploaded if uploaded is not None else (
        old.read_text(encoding="utf-8") if old.is_file() else "")
    lines = assigned_lines(code)
    variables, printed, drawn, error = run_old(old, uploaded)

    sheet = Sheet(str(data["title"]), str(data.get("subtitle", "")))
    sheet.legacy = {"file": old.name, "code": code, "error": error,
                    "skipped": []}
    sheet.printed = printed

    sources = {}
    for key, s in (data.get("sources") or {}).items():
        need(s, f"sources.{key}", "short")
        url = str(s.get("url", ""))
        sources[key] = Source(
            str(s["short"]), str(s.get("citation") or s["short"]),
            url if url.startswith(("http://", "https://")) else "",
            file=str(s.get("file", "")))

    def source_of(item, where):
        key = item.get("source")
        if not key:
            return None
        if key not in sources:
            raise ValueError(f"{where}: there is no source '{key}' in \"sources\".")
        return sources[key]

    values, code_names = {}, {}

    def keep(v, item):
        values[v.symbol] = v
        code_names[v] = item.get("code")
        v.line = lines.get(item.get("code"), 0)

    def symbols(names, where):
        missing = [n for n in names if n not in values]
        if missing:
            raise ValueError(f"{where} uses {', '.join(map(repr, missing))}, "
                             "but no earlier value has that symbol.")
        return {n: values[n] for n in names}

    for i, item in enumerate(data.get("inputs") or []):
        where = f"inputs[{i}]"
        need(item, where, "symbol", "unit", "label")
        number = item.get("number")
        if isinstance(number, bool) or not isinstance(number, (int, float)):
            raise ValueError(f"{where} needs a \"number\".")
        bounds = item.get("bounds")
        keep(sheet.input(
            item["symbol"], number, item["unit"], item["label"],
            why=item.get("why", ""), source=source_of(item, where),
            quote=item.get("quote", ""),
            bounds=tuple(bounds) if bounds else None,
            trivial=item["trivial"] if isinstance(item.get("trivial"), bool)
            else None), item)

    for j, part in enumerate(data.get("sections") or []):
        need(part, f"sections[{j}]", "title")
        sheet.section(part["title"], part.get("question", ""))
        for k, item in enumerate(part.get("steps") or []):
            where = f"sections[{j}].steps[{k}]"
            need(item, where, "symbol", "unit", "label")
            if item.get("equation"):
                equation = Equation(
                    item["equation"], item["label"],
                    source_of(item, where) or FROM_CODE,
                    where=item.get("where", ""), quote=item.get("quote", ""),
                    assumes=item.get("assumes") or ())
                clash = [n for n in equation.names if n in TAKEN]
                if clash:
                    raise ValueError(f"{where}: use another symbol than '{clash[0]}'.")
                v = sheet.step(equation, item["symbol"], item["unit"],
                               item["label"], why=item.get("why", ""),
                               key=bool(item.get("key")),
                               **symbols(equation.names, where))
                keep(v, item)
            else:
                number = code_number(variables, item.get("code"))
                if number is None:
                    number = item.get("number")
                if not isinstance(number, (int, float)):
                    raise ValueError(
                        f"{where} has no equation. Give \"code\" (a variable of "
                        "the script) or a \"number\".")
                uses = symbols(item.get("from") or [], where)
                at = lines.get(item.get("code"), 0)
                span = item.get("lines") or [at, at]
                v = sheet.from_code(
                    item["symbol"], number, item["unit"], item["label"],
                    item.get("why", ""), lines=(int(span[0]), int(span[-1])))
                v.source = source_of(item, where)
                v.uses = uses
                for used in uses.values():
                    used.used_by.append(v)
                values[v.symbol] = v

    # Compare with the old code, at the numbers that the template gives.
    pure = sheet.recompute({v: v.scripted * parse_unit(v.unit)[0]
                            for v in sheet.inputs})
    for v, name in code_names.items():
        theirs = code_number(variables, name)
        if theirs is None:
            continue
        ours = pure(v) / parse_unit(v.unit)[0]
        v.matches = math.isclose(theirs, ours, rel_tol=CLOSE_ENOUGH, abs_tol=1e-12)
        if not v.matches:
            v.checks.append(Check(
                "The template and the old code differ", False, "fail",
                if_not=f"The code has {name} = {fmt(theirs)}. The template "
                       f"gives {fmt(ours)} {v.unit_text}. One of them is wrong."))

    for i, item in enumerate(data.get("checks") or []):
        where = f"checks[{i}]"
        need(item, where, "value", "label", "expect", "unit", "within")
        sheet.check(
            symbols([item["value"]], where)[item["value"]], item["label"],
            item["expect"], within=item["within"], unit=item["unit"],
            source=source_of(item, where), quote=item.get("quote", ""),
            if_not=item.get("if_not", ""),
            level="warn" if item.get("level") == "warn" else "fail")
        last = values[item["value"]].checks[-1]
        last.line = 0

    names = data.get("results") or []
    found = symbols(names, "results")
    sheet.results(*(found[n] for n in names))

    for i, item in enumerate(data.get("figures") or []):
        add_figure(sheet, item, f"figures[{i}]", values, variables, lines)
    sheet.figures += drawn
    return sheet


def add_figure(sheet, item, where, values, variables, lines):
    """A figure of the template.

    It uses symbols (the equations draw it) or names of variables in the old
    script (the code made the numbers).
    """
    need(item, where, "kind", "title")
    kind, title = item["kind"], item["title"]
    labels = {k: item[k] for k in ("x_label", "y_label", "z_label", "note")
              if k in item}

    def array(name):
        if name not in variables:
            raise KeyError(name)
        x = variables[name]
        return x.tolist() if hasattr(x, "tolist") else x

    x = item.get("x")
    traced = isinstance(x, str) and x in values and "over" in item or "at" in item
    try:
        if kind == "plot" and traced:
            ys = item["y"] if isinstance(item["y"], list) else [item["y"]]
            sheet.plot(title, x=values[x], y=[values[n] for n in ys],
                       over=item["over"], **labels)
        elif kind == "plot":
            sheet.plot(title, x=array(x),
                       y={label: array(n) for label, n in item["y"].items()},
                       **labels)
        elif kind == "surface" and traced:
            sheet.surface(title, x=values[x], y=values[item["y"]],
                          z=values[item["z"]], over=item["over"], **labels)
        elif kind in ("surface", "path3d"):
            getattr(sheet, kind)(title, x=array(x), y=array(item["y"]),
                                 z=array(item["z"]), **labels)
        elif kind == "table" and traced:
            sheet.table(title, x=values[x], y=[values[n] for n in item["y"]],
                        at=item["at"], note=item.get("note", ""))
        elif kind == "table":
            sheet.table(title, {label: array(n)
                                for label, n in item["columns"].items()},
                        note=item.get("note", ""))
        else:
            raise ValueError(f"{where}: kind must be plot, surface, path3d, "
                             "or table.")
    except KeyError as missing:
        # The code did not run, or it has no such variable.
        sheet.legacy["skipped"].append(f"{title} (no {missing})")
        return
    except TypeError:
        raise ValueError(f"{where} has a field with the wrong shape.") from None
    made = sheet.figures[-1]
    made["line"] = 0 if traced else lines.get(x, 0)
