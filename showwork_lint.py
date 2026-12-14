"""Check a script or a template, and say what to repair.

A fixed program does this. No AI. From the showwork folder:
    python3 lint.py path/to/script.py
"""
import ast
import tempfile
import traceback
from pathlib import Path

import showwork

LEVELS = ("ERROR", "WARNING", "NOTE")
# Numbers that an equation can hold without a source: halves, squares, percent.
PLAIN = (0, 0.25, 0.5, 1, 2, 3, 4, 6, 8, 10, 100, 1000)


def check(root, script_id):
    """The problems of one script: [{"level", "line", "message"}]."""
    found = []

    def add(level, message, line=0):
        found.append({"level": level, "line": line, "message": message})

    path = Path(root) / "scripts" / f"{script_id}.py"
    template = path.with_name(path.stem + ".audit.json")
    try:
        sheet = showwork.Run(root).load(script_id)
    except (Exception, SystemExit) as error:
        line = getattr(error, "lineno", 0) or 0
        for frame in traceback.extract_tb(error.__traceback__):
            if Path(frame.filename).name == path.name:
                line = frame.lineno
        add("ERROR", f"It does not run. {type(error).__name__}: {error}", line)
        return found

    if not sheet.inputs:
        add("ERROR", "There are no starting values. Use sheet.input().")
    if not sheet.steps:
        add("ERROR", "There are no steps. Use sheet.step() with an Equation.")
    if not sheet.answers:
        add("WARNING", "No answer is marked. Use sheet.results(...).")
    if not any(c.diff is not None and not c.requirement
               for v in sheet.values for c in v.checks):
        add("WARNING", "Nothing is checked. Compare a result with a second "
                       "opinion, with sheet.check().")

    for v in sheet.values:
        name = f"'{v.symbol}' ({v.label})"
        for c in v.checks:
            if c.label == "Units do not match":
                add("ERROR", f"{name}: {c.if_not}", v.line)
        if v.matches is False:
            add("ERROR", next(c.if_not for c in v.checks
                              if c.label.startswith("The template")), v.line)
        if not str(v.why).strip():
            add("WARNING", f"{name} has no reason. Say why in why=.", v.line)
    for v in sheet.inputs:
        if not v.used_by and v not in sheet.answers:
            add("WARNING", f"No step uses '{v.symbol}' ({v.label}).", v.line)
        if v.source and not v.quote:
            add("NOTE", f"'{v.symbol}' names a source but quotes no words "
                        "from it.", v.line)
        if not v.source and not v.link and not v.bounds:
            add("NOTE", f"'{v.symbol}' has no source, so the page says 'our "
                        "choice'. If it is not certain, give bounds.", v.line)

    for v in sheet.steps:
        if not v.equation:
            continue
        typed = sorted({n.value for n in ast.walk(v.equation.tree)
                        if isinstance(n, ast.Constant) and n.value not in PLAIN})
        if typed:
            add("NOTE", f"The equation for '{v.symbol}' has the number "
                        f"{', '.join(map(str, typed))} typed in it. If it comes "
                        "from somewhere else, make it a starting value with "
                        "its own source.", v.line)

    if sheet.legacy:
        if sheet.legacy["error"]:
            add("WARNING", "The old script did not run, so nothing is compared. "
                           f"{sheet.legacy['error']}")
        for title in sheet.legacy["skipped"]:
            add("WARNING", f"A figure did not show: {title}.")
        for v in sheet.values:
            if v.matches is None and not v.code and not sheet.legacy["error"]:
                add("WARNING", f"'{v.symbol}' is not compared with the code. "
                               "Give \"code\": the name of its variable.", v.line)
    elif path.is_file() and not template.is_file():
        for line in computed_inputs(path.read_text(encoding="utf-8")):
            add("WARNING", "A starting number is computed in plain Python. The "
                           "page cannot show how. Use a step.", line)

    return sorted(found, key=lambda p: (LEVELS.index(p["level"]), p["line"]))


def computed_inputs(code):
    """The lines where sheet.input() gets math in place of a typed number."""
    lines = []
    for node in ast.walk(ast.parse(code)):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "input" and len(node.args) > 1):
            number = node.args[1]
            if isinstance(number, ast.UnaryOp):
                number = number.operand
            if not isinstance(number, ast.Constant):
                lines.append(node.lineno)
    return lines


def check_text(code, template=""):
    """Check pasted text. template: the .audit.json of an old script."""
    with tempfile.TemporaryDirectory() as root:
        folder = Path(root) / "scripts" / "check"
        folder.mkdir(parents=True)
        (folder / "script.py").write_text(code, encoding="utf-8")
        if template.strip():
            (folder / "script.audit.json").write_text(template, encoding="utf-8")
        return check(root, "check/script")


def in_words(found):
    """The list as text, to read or to send to an AI."""
    if not found:
        return "No problems."
    lines = [f"{p['level']:<8} " + (f"line {p['line']}: " if p["line"] else "")
             + p["message"] for p in found]
    counts = [(sum(p["level"] == level for p in found), level.lower())
              for level in LEVELS]
    lines.append(", ".join(f"{n} {word}{'' if n == 1 else 's'}"
                           for n, word in counts if n) + ".")
    return "\n".join(lines)
