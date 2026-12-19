"""Check each sheet.use() in the RDE scripts before you import a script.

It also checks each file= of a Source, and that each quote is in its file.

The website gives an error if a script takes a value that the other page does
not have. This check finds that before the import.

Run, from the showwork folder:  python3 scripts/rde/_lint.py
Exit code 1 means that at least one import will fail.
The name starts with "_", so the website does not show this file as a page.
"""
import ast
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))

import showwork  # noqa: E402
import showwork_lint  # noqa: E402


def uses(path):
    """(line, script, symbol) for each sheet.use() call that names both."""
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "use" and len(node.args) >= 2
                and all(isinstance(a, ast.Constant) for a in node.args[:2])):
            yield node.lineno, node.args[0].value, node.args[1].value


def symbols(run, script_id):
    """The values that a page gives, or the reason that it cannot run."""
    try:
        return {v.symbol for v in run.load(script_id).values}, ""
    except Exception as error:  # a broken page gives no values
        run.stack.clear()
        return None, str(error)


def lint(root=ROOT, folder="rde"):
    """(errors, warnings), one line of text each."""
    run = showwork.Run(root)    # the pages that are live: upload or file
    files = showwork.Run(root)  # the files only
    files.records = [r for r in files.records if r["type"] != "upload"]
    live = set(run.scripts())
    errors, warnings = [], []
    for path in sorted((Path(root) / "scripts" / folder).glob("*.py")):
        if path.name.startswith("_"):
            continue
        for line, script, symbol in sorted(uses(path)):
            target = f"{folder}/{script}"
            have, why = symbols(run, target) if target in live else (None, "no page")
            if have is not None and symbol in have:
                continue
            where = f"{path.name}:{line} takes “{symbol}” from “{script}”."
            if have is None:
                errors.append(f"{where} {target} does not run: {why}")
                continue
            newer = symbols(files, target)[0] if run.upload_of(target) else None
            if newer and symbol in newer:
                errors.append(f"{where} The page {target} does not give it. "
                              f"Import {script}.py as a new version of that page first.")
            else:
                errors.append(f"{where} {target} does not give it. "
                              "Add it to that script.")
        # A version from the website replaces the file. Say so if they differ.
        page = f"{folder}/{path.stem}"
        if run.upload_of(page):
            warnings.append(f"A version from the website replaces {path.name}. "
                            "A change to the file does not show on the page.")
    return errors, warnings


if __name__ == "__main__":
    errors, warnings = lint()
    errors += showwork_lint.check_sources(ROOT)
    showwork.script_numbers(ROOT, save=True)  # a new script gets its number
    for text in errors:
        print("ERROR  ", text)
    for text in warnings:
        print("WARNING", text)
    print(f"{len(errors)} errors, {len(warnings)} warnings")
    sys.exit(1 if errors else 0)
