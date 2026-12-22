"""Trades: two to four options that the team compared, side by side.

A trade has a title, two to four options, and rows. Each row has a label and
one cell for each option. A cell is one of two things:
1. A value that a script calculates. The page reads it live, so it never
   goes stale, and it shows where the value comes from.
2. A value that a person typed, with an optional source (a name and a link).

A trade is saved as a "trade" record. An edit is a new record with the key of
the first one. The latest record of a key wins. This file has no math.
"""
import json
from html import escape

import showwork_avatar as avatar
import showwork_page as page


def esc(text):
    return escape(str(text), quote=True)


def order(r):
    return (str(r.get("id", ""))[:15], str(r.get("at", "")))


def trades(records):
    """The trades that nobody removed, newest first. Each is the latest record.

    records: the records with no script.
    """
    closed = {r.get("target") for r in records if r["type"] == "close"}
    latest, first = {}, {}
    for r in sorted((r for r in records if r["type"] == "trade"), key=order):
        key = r.get("trade") or r["id"]
        latest[key] = r
        first.setdefault(key, r)
    return [{**latest[key], "key": key, "made": first[key]}
            for key in sorted(latest, reverse=True) if key not in closed]


def split_ref(ref):
    script, _, symbol = str(ref).partition(":")
    return script, symbol


def cell_from(raw, load):
    """One checked cell. load(script id) gives the sheet of a script."""
    if not isinstance(raw, dict):
        raise ValueError("A cell is missing.")
    ref = str(raw.get("ref") or "").strip()
    if ref:
        script, symbol = split_ref(ref)
        try:
            load(script).value(symbol)
        except Exception:
            raise ValueError(f"The script value {ref} is not there.") from None
        return {"ref": ref}
    url = str(raw.get("url") or "").strip()
    if url and not url.startswith(("https://", "http://")):
        raise ValueError("A link must start with https:// or http://")
    return {"text": str(raw.get("text") or "").strip()[:160],
            "source": str(raw.get("source") or "").strip()[:200], "url": url[:400]}


def part(fields, load):
    """The checked fields of a trade record, from what the form sent."""
    title = str(fields.get("title") or "").strip()
    if not title:
        raise ValueError("Give the trade a title.")
    options = [str(o or "").strip()[:60] for o in fields.get("options") or []]
    if len(options) not in (2, 3, 4) or not all(options):
        raise ValueError("Name both options, and the third and fourth if you add them.")
    if len({o.lower() for o in options}) != len(options):
        raise ValueError("The options need different names.")
    rows = []
    for raw in fields.get("rows") or []:
        cells = [cell_from(c, load) for c in raw.get("cells") or []]
        if len(cells) != len(options):
            raise ValueError("Each row needs a cell for each option.")
        label = str(raw.get("label") or "").strip()[:80]
        if not label and not all("ref" in c for c in cells):
            raise ValueError("Name each row that has a typed value.")
        row = {"label": label, "cells": cells}
        if raw.get("decided"):
            row["decided"] = True
        rows.append(row)
    if not rows:
        raise ValueError("Add at least one row.")
    if len(rows) > 40:
        raise ValueError("A trade can have 40 rows at most.")
    winner = fields.get("winner")
    winner = None if winner in (None, "", "none") else winner
    if winner is not None:
        if str(winner) not in [str(i) for i in range(len(options))]:
            raise ValueError("The winner must be one of the options.")
        winner = int(winner)
    decided = [r for r in rows if r.get("decided")]
    if len(decided) > 1:
        raise ValueError("Mark one value as the one that decided it.")
    if decided and winner is None:
        raise ValueError("Pick a winner before you mark the value that decided it.")
    result = {"title": title[:100], "options": options, "rows": rows}
    if winner is not None:
        result["winner"] = winner
        why = str(fields.get("why") or "").strip()[:200]
        if why:
            result["why"] = why
    return result


def cite(v):
    """Where a value of a script comes from, as HTML with links."""
    sheet = v.sheet
    if v.link:
        return "from " + page.script_link(v.link.sheet, v.link.key, True)
    if v.table:
        return "from table " + page.table_link(v, True)
    if v.saved and sheet.saved and page.csv_link(v, True):
        return "from " + page.csv_link(v, True)
    if v.equation or v.code:
        words = "calculated in " + page.script_link(sheet, v.key, True)
        if v.equation and v.equation.source:
            words += ", equation from " + page.eq_origin(
                v.equation, v, sheet, True).replace(' class="how"', "")
        return words
    if v.source:
        return page.source_line(v.source, "", None, True, v.quote)
    return page.esc(v.why) if v.why else "our choice"


def show(cell, sheets):
    """One cell as HTML: the value, and its source in a small line."""
    if "ref" not in cell:
        text = esc(cell["text"]) if cell.get("text") else "—"
        where = esc(cell.get("source", ""))
        if cell.get("url"):
            link = (f'<a href="{esc(cell["url"])}" target="_blank" rel="noopener">'
                    f'{where or "open the source"}</a>')
            where = link
        where = where or "no source yet"
        return (f'<b>{text}</b><small class="cite src">typed · {where}</small>')
    script, symbol = split_ref(cell["ref"])
    sheet = sheets.get(script)
    try:
        v = sheet.value(symbol)
    except Exception:
        return ('<b>?</b><small class="cite src">The script or the value is gone: '
                f'{esc(cell["ref"])}</small>')
    return (f'<b>{esc(v.text)}</b><small class="cite src">'
            f'<a href="#/s/{esc(script)}?go={esc(v.key)}">{esc(sheet.title)}</a>'
            f' · {cite(v)}</small>')


def label_of(row, sheets):
    if row["label"]:
        return esc(row["label"])
    for cell in row["cells"]:
        script, symbol = split_ref(cell.get("ref", ":"))
        try:
            return esc(sheets[script].value(symbol).label)
        except Exception:
            continue
    return ""


def card(t, sheets, web):
    won = t.get("winner")
    body = ""
    for row in t["rows"]:
        mark = row.get("decided") and won is not None
        cells = "".join(
            f'<td class="{"won" if won == i else ""}">{show(c, sheets)}</td>'
            for i, c in enumerate(row["cells"]))
        tag = ' <span class="decider">decided it</span>' if mark else ""
        body += (f'<tr class="{"decided" if mark else ""}">'
                 f'<th>{label_of(row, sheets)}{tag}</th>{cells}</tr>')
    data = esc(json.dumps({"key": t["key"], "title": t["title"],
                           "options": t["options"], "rows": t["rows"],
                           "winner": won, "why": t.get("why", "")}))
    verdict = ""
    if won is not None:
        deciding = next((r for r in t["rows"] if r.get("decided")), None)
        by = (f' Decided by <b>{label_of(deciding, sheets)}</b>.' if deciding else "")
        reason = f' {esc(t["why"])}' if t.get("why") else ""
        verdict = (f'<p class="winner">Winner: <b>{esc(t["options"][won])}</b>.'
                   f'{by}{reason}</p>')
    # A person owns every trade. A program cannot be held accountable.
    who = t["made"].get("name", "")
    edited = t.get("name", "")
    if avatar.is_ai(edited):
        edited = ""
    owner = edited if avatar.is_ai(who) else who
    made = (f"made by {avatar.who(owner)}" if owner else
            'made by <b class="nobody" title="An AI wrote this. A person '
            'must edit it and sign it.">no person yet</b>')
    facts = [made, t.get("date", "")]
    if edited and edited != owner:
        facts[1] = f"edited by {avatar.who(edited)} on {esc(t.get('date', ''))}"
    buttons = ""
    if web:
        buttons = ('<div class="acts"><button data-edit-trade>Edit…</button>'
                   f'<button data-resolve="{esc(t["key"])}" data-what="trade" '
                   'data-script="">Remove…</button></div>')
    return (f'<section class="trade" data-trade="{data}"><h3>{esc(t["title"])}</h3>'
            f'<span class="cite">{" · ".join(f for f in facts if f)}</span>'
            f"{verdict}"
            '<table class="tradetab"><thead><tr><th></th>'
            + "".join(f'<th class="{"won" if won == i else ""}">{esc(o)}{" ✓" if won == i else ""}</th>'
                      for i, o in enumerate(t["options"]))
            + f"</tr></thead><tbody>{body}</tbody></table>"
            f"{buttons}</section>")


def view(records, sheets, web=True):
    """The Trades page.

    records: the records with no script. sheets: {script id: sheet}.
    """
    found = trades(records)
    # A trade with no winner is not finished. It shows first.
    cards = ""
    for title, group in (("Not finished", [t for t in found if t.get("winner") is None]),
                         ("Finished", [t for t in found if t.get("winner") is not None])):
        if group:
            cards += (f'<div class="tradegroup"><h2>{title} ({len(group)})</h2>'
                      + "".join(card(t, sheets, web) for t in group) + "</div>")
    if cards and web:
        cards = ('<div class="tradefind"><input type="search" data-tsearch '
                 'placeholder="Search the trades…" aria-label="Search the trades">'
                 '<span class="cite" data-tcount></span></div>' + cards)
    new = ('<div class="acts"><button class="primary" data-new-trade>New trade…</button>'
           '<label class="check-line"><input type="checkbox" data-trade-sources checked> '
           "Show sources</label></div>" if web else "")
    return ('<div class="trades"><header><h1>Trades</h1><p class="sub">Options that we '
            "compared. Take a value from a script, or type your own with its source."
            f"</p></header>{new}"
            + (cards or '<p class="cite">No trades yet. Add the first one.</p>')
            + "</div>")


def choices(found):
    """JSON for the picker: [[script id, title, [[symbol, label, text], ...]], ...].

    found: (script id, sheet) pairs.
    """
    out = []
    for script, sheet in sorted(found, key=lambda f: f[0]):
        # A value that a page takes from another page stays in the list. A trade
        # can point at it, and the editor must show it again.
        rows = [[v.symbol, v.label + (f" (from {v.link.sheet.title})" if v.link else ""),
                 v.text] for v in sheet.values]
        if rows:
            out.append([script, sheet.title, rows])
    return json.dumps(out)
