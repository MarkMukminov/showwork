"""Check each sheet.use() in the RDE scripts before you import a script.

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
    run = showwork.Run(root)
    live = set(run.scripts())
    errors, warnings = [], []
    for path in sorted((Path(root) / "scripts" / folder).glob("*.py")):
        if path.name.startswith("_"):
            continue
        for line, script, symbol in sorted(uses(path)):
            # An imported script becomes a page in "mine", so it reads that
            # page first. The file in this folder is the second choice.
            page, local = f"mine/{script}", f"{folder}/{script}"
            target = page if run.upload_of(page) else local
            have, why = symbols(run, target) if target in live else (None, "no page")
            if have is not None and symbol in have:
                continue
            where = f"{path.name}:{line} takes “{symbol}” from “{script}”."
            if have is None:
                errors.append(f"{where} {target} does not run: {why}")
                continue
            newer = symbols(run, local)[0] if target != local else None
            if newer and symbol in newer:
                errors.append(f"{where} The page {target} does not give it. "
                              f"Import {script}.py as a new version of that page first.")
            else:
                errors.append(f"{where} {target} does not give it. "
                              "Add it to that script.")
        # The other direction: an old file that would remove values of its page.
        page = f"mine/{path.stem}"
        if run.upload_of(page):
            old, _ = symbols(run, page)
            new, _ = symbols(run, f"{folder}/{path.stem}")
            if old and new and old - new:
                warnings.append(f"{path.name} is older than {page} in part. An import "
                                f"of it removes: {', '.join(sorted(old - new))}.")
    return errors, warnings


if __name__ == "__main__":
    errors, warnings = lint()
    for text in errors:
        print("ERROR  ", text)
    for text in warnings:
        print("WARNING", text)
    print(f"{len(errors)} errors, {len(warnings)} warnings")
    sys.exit(1 if errors else 0)
