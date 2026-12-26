"""Check a script or a template, and say what to repair.

A fixed program does this. No AI. From the showwork folder:
    python3 lint.py path/to/script.py
"""
import ast
import re
import shutil
import subprocess
import tempfile
import unicodedata
import traceback
from pathlib import Path

import showwork
import showwork_workbook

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


# ---------------------------------------------------------------- sources/

def plain(text, drop_hyphens=False):
    """The text without spaces. site/source.js uses the same rules."""
    text = unicodedata.normalize("NFKC", text)
    text = re.sub("[‐-―−]", "-", text)
    text = re.sub("[‘’]", "'", text)
    text = re.sub("[“”]", '"', text)
    text = re.sub(r"[\s­]", "", text)
    return text.replace("-", "") if drop_hyphens else text


def quote_in(quote, text):
    return any(plain(quote, drop) in plain(text, drop) for drop in (False, True))


def file_texts(path):
    """The text of a source file, once for each reader that this computer has."""
    if path.suffix.lower() == ".xlsx":
        return [showwork_workbook.text(path.read_bytes())]
    if path.suffix.lower() != ".pdf":
        return [path.read_text(encoding="utf-8", errors="replace")]
    found = []
    try:
        from pypdf import PdfReader
        found.append("\n".join(page.extract_text() or "" for page in PdfReader(path).pages))
    except ImportError:
        pass
    if shutil.which("pdftotext"):
        done = subprocess.run(["pdftotext", str(path), "-"], capture_output=True)
        found.append(done.stdout.decode("utf-8", "replace"))
    return found


def cited(code):
    """(sources with a file, quotes) of one script.

    sources: {name: (line, file)}. quotes: [(line, source name, quote)].
    """
    tree = ast.parse(code)
    constants, sources, quotes = {}, {}, []

    def value(node):
        if isinstance(node, ast.Name):
            return constants.get(node.id)
        try:
            return ast.literal_eval(node)
        except ValueError:
            return None

    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            name, call = node.targets[0].id, node.value
            if isinstance(call, ast.Call) and getattr(call.func, "id", "") == "Source":
                file = next((value(k.value) for k in call.keywords if k.arg == "file"), "")
                if file:
                    sources[name] = (node.lineno, file)
            else:
                constants[name] = value(call)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        kind = getattr(node.func, "attr", getattr(node.func, "id", ""))
        keys = {k.arg: k.value for k in node.keywords}
        source, quote = keys.get("source"), keys.get("quote")
        if kind == "Equation":
            source = node.args[2] if len(node.args) > 2 else source
            quote = node.args[4] if len(node.args) > 4 else quote
        name = getattr(source, "id", None)
        if quote is not None and value(quote):
            quotes.append((node.lineno, name, value(quote)))
        if kind == "Table" and len(node.args) > 2:  # each row is a quote too
            rows = value(node.args[2]) or []
            quotes += [(node.lineno, name, showwork.Table.row_quote(row)) for row in rows]
    return sources, quotes


def check_sources(root):
    """Each file= must exist, and each quote must be in its file."""
    root, errors, texts = Path(root), [], {}
    for path in sorted((root / "scripts").rglob("*.py")):
        where = path.relative_to(root).as_posix()
        sources, quotes = cited(path.read_text(encoding="utf-8"))
        ready = set()
        for name, (line, file) in sources.items():
            target = root / file
            if not file.startswith("sources/") or ".." in file or not target.is_file():
                errors.append(f"{where}:{line} {name}: there is no file {file} under sources/.")
                continue
            if file not in texts:
                texts[file] = file_texts(target)
            if not texts[file]:
                errors.append(f"{where}:{line} cannot read {file}. Run: pip install pypdf")
                continue
            ready.add(name)
        for line, name, quote in quotes:
            if name in ready and not any(quote_in(quote, t) for t in texts[sources[name][1]]):
                errors.append(f"{where}:{line} the quote is not in {sources[name][1]}: {quote!r}")
    return errors
