"""Read an Excel file (.xlsx) as text: one line for each cell, with its formula.

A Google Sheet downloads as this kind of file. The source viewer shows these
lines, the linter looks for quotes in them, and the prompt for an AI holds them.
It needs only the standard library, so it also runs in the browser.
"""
import io
import re
import zipfile
from xml.etree import ElementTree

MAIN = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
LINK = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
BIGGEST = 60_000_000  # bytes of one unpacked part


def _xml(book, name):
    if book.getinfo(name).file_size > BIGGEST:
        raise ValueError("This spreadsheet is too big to read.")
    return ElementTree.fromstring(book.read(name))


def _words(node):
    """The text of a string, without its phonetic hints."""
    parts = [t.text or "" for t in node.findall(f"{MAIN}t")]
    parts += [t.text or "" for run in node.findall(f"{MAIN}r") for t in run.findall(f"{MAIN}t")]
    return " ".join("".join(parts).split())


def _cell(cell, strings, shared):
    """(formula or "", shown value) of one cell."""
    kind = cell.get("t", "n")
    value = cell.findtext(f"{MAIN}v") or ""
    if kind == "s" and value:
        value = strings[int(value)]
    elif kind == "inlineStr":
        inside = cell.find(f"{MAIN}is")
        value = _words(inside) if inside is not None else ""
    elif kind == "b":
        value = "TRUE" if value == "1" else "FALSE"
    formula = cell.find(f"{MAIN}f")
    if formula is None:
        return "", " ".join(value.split())
    text = " ".join((formula.text or "").split())
    if formula.get("t") == "shared":  # Excel writes a copied formula one time
        if text:
            shared[formula.get("si")] = (cell.get("r", ""), text)
        else:
            first, text = shared.get(formula.get("si"), ("?", "?"))
            return f"(the formula of {first}, copied here: ={text})", " ".join(value.split())
    return (f"={text}" if text else ""), " ".join(value.split())


def cells(data):
    """[(sheet name, cell, formula, value)] of the bytes of an .xlsx file."""
    try:
        book = zipfile.ZipFile(io.BytesIO(data))
        top = _xml(book, "xl/workbook.xml")
        parts = {r.get("Id"): r.get("Target", "")
                 for r in _xml(book, "xl/_rels/workbook.xml.rels")}
        strings = []
        if "xl/sharedStrings.xml" in book.namelist():
            strings = [_words(s) for s in _xml(book, "xl/sharedStrings.xml").findall(f"{MAIN}si")]
        found = []
        for sheet in top.iter(f"{MAIN}sheet"):
            target = parts.get(sheet.get(LINK), "")
            path = target.lstrip("/") if target.startswith("/") else f"xl/{target}"
            if path not in book.namelist() or "worksheets/" not in path:
                continue  # a sheet that is only a chart
            shared = {}
            for cell in _xml(book, path).iter(f"{MAIN}c"):
                formula, value = _cell(cell, strings, shared)
                if formula or value:
                    found.append((sheet.get("name", ""), cell.get("r", ""), formula, value))
        return found
    except (zipfile.BadZipFile, KeyError, IndexError, ElementTree.ParseError) as err:
        raise ValueError("This is not an Excel file (.xlsx) that showwork can read.") from err


def text(data):
    """The whole file as text. Each line stands alone, so a quote can be one line."""
    lines, last = [], None
    for sheet, cell, formula, value in cells(data):
        if sheet != last:
            lines += ([""] if lines else []) + [f"=== {sheet} ==="]
            last = sheet
        name = sheet if re.fullmatch(r"\w+", sheet) else f"'{sheet}'"
        lines.append(f"{name}!{cell}: " + (" → ".join(x for x in (formula, value) if x)))
    return "\n".join(lines) + "\n"
