"""Quests: values that the team still needs to get.

A quest comes from two places:
1. A script input that has bounds=. The team does not know the number well.
2. A teammate who clicks "Add a quest".

A person claims a quest, gets the value, and signs off. That earns a trophy.
This file has no math.
"""
from html import escape
from urllib.parse import quote as quote_url

import showwork_avatar as avatar
from showwork_marks import HOW, icon


def esc(text):
    return escape(str(text), quote=True)


def live(records):
    """The records that nobody closed."""
    closed = {r.get("target") for r in records if r["type"] == "close"}
    return [r for r in records if r["id"] not in closed]


PRIORITY = {"high": (1, "High"), "medium": (2, "Medium"), "low": (3, "Low")}


def edited(r, records):
    """A result with its latest edit on top. `was` lists the values before it."""
    steps = sorted((e for e in live(records)
                    if e["type"] == "fedit" and e.get("result") == r["id"]),
                   key=lambda e: (e["id"][:15], str(e.get("at", ""))))
    # The comments on its quest stay with a result.
    notes = [c for c in live(records) if c["type"] == "qnote" and c.get("quest") == r.get("quest")
             and c.get("script", "") == r.get("script", "")]
    if not steps:
        return {**r, "comments": notes}
    last = steps[-1]
    keys = ("got", "number", "how", "text", "file", "ref", "quote", "page", "url", "src")
    out = {**r, **{k: last[k] for k in keys if k in last}}
    out["was"] = [{"got": s.get("got", ""), "name": s.get("name", ""), "date": s.get("date", "")}
                  for s in [r] + steps[:-1]]
    out["edited_by"], out["edited_on"] = last.get("name", ""), last.get("date", "")
    out["comments"] = notes
    return out


def how_of(r):
    return r.get("how") if r.get("how") in HOW else "other"


def quests(records, sheet=None):
    """The quests of one script, or the quests with no script (sheet None).

    records: the records of that script only.
    """
    now = live(records)
    values = {v.symbol: v for v in sheet.values} if sheet else {}
    found = []
    for v in sheet.inputs if sheet else []:
        if not v.bounds or v.link:
            continue
        about = (f"We use {v.text} now. It could be {v.bounds[0]} to "
                 f"{v.bounds[1]} {v.unit_text}".strip() + ".")
        moves = [a.label.lower() for a in sheet.answers
                 if v in sheet.starting_values(a)]
        if moves:
            about += f" It changes: {', '.join(moves)}."
        found.append({"key": f"range:{v.symbol}", "item": v.symbol,
                      "title": v.label, "how": "", "why": about,
                      "by": "", "record": ""})
    for r in now:
        if r["type"] == "quest":
            found.append({"key": r["id"], "item": r.get("item", ""),
                          "title": r.get("title", ""), "how": how_of(r),
                          "why": r.get("text", ""), "by": r.get("name", ""),
                          "record": r["id"]})
    # An edit changes a quest. The latest edit of each quest wins.
    edits = {}
    for r in sorted((r for r in now if r["type"] == "qedit"),
                    key=lambda r: (r["id"][:15], str(r.get("at", "")))):
        edits[r.get("quest")] = r
    for q in found:
        e = edits.get(q["key"], {})
        q["title"] = e.get("title") or q["title"]
        q["how"] = how_of(e) if e.get("how") in HOW else q["how"]
        q["why"] = e["text"] if "text" in e else q["why"]
        q["priority"] = e.get("priority") if e.get("priority") in PRIORITY else ""
        q["edited"] = e.get("name", "")
        q["comments"] = [r for r in now
                         if r["type"] == "qnote" and r.get("quest") == q["key"]]
    for q in found:
        v = values.get(q["item"])
        q["script"] = sheet.id if sheet else ""
        q["number"] = v is not None  # the answer is a number in a known unit
        q["unit"] = v.unit_text if v else ""
        q["claims"] = [r for r in now
                       if r["type"] == "claim" and r.get("quest") == q["key"]]
        q["results"] = [r for r in now
                        if r["type"] == "found" and r.get("quest") == q["key"]]
    # A dropped quest is not open. So is a quest for a value that the team marked.
    drops = {}
    for r in sorted((r for r in now if r["type"] == "tag" and r.get("quest")),
                    key=lambda r: (r["id"][:15], str(r.get("at", "")))):
        drops[r["quest"]] = r
    for q in found:
        v = values.get(q["item"])
        v = v.link if v is not None and v.link else v
        drop = drops.get(q["key"])
        q["tag"] = v.tag if v is not None else ""
        q["dropped"] = (v.tagged if q["tag"] else
                        drop if drop and drop.get("tag") == "dropped" else None)
    return found


def is_open(q):
    """A quest that still waits for a value."""
    return not q["results"] and not q["dropped"]


def rank(trophies):
    if trophies >= 5:
        return "Jedi Master"
    return "Jedi Knight" if trophies >= 3 else "Padawan"


def result(r, sheet, web, sheets=None):
    """One value that a person got: who, how, and the proof."""
    how, script = how_of(r), r.get("script", "")
    buttons = ""
    if web:
        can_try = (sheet and not r.get("ref") and isinstance(r.get("number"), (int, float))
                   and any(v.symbol == r.get("item") and not v.link
                           for v in sheet.inputs))
        if can_try:
            buttons += (f'<button data-try="{r["number"]}" data-script="{esc(script)}" '
                        f'data-item="{esc(r["item"])}">Try it in the script</button>')
        unit = ""
        if isinstance(r.get("number"), (int, float)) and sheet:
            unit = next((v.unit_text for v in sheet.values if v.symbol == r.get("item")), "")
        got = "" if r.get("ref") else (
            r["number"] if isinstance(r.get("number"), (int, float)) else r.get("got", ""))
        buttons += (f'<button data-edit-found data-result="{esc(r["id"])}" '
                    f'data-script="{esc(script)}" data-got="{esc(got)}" data-unit="{esc(unit)}" '
                    f'data-how="{esc(r.get("how", ""))}" data-text="{esc(r.get("text", ""))}" '
                    f'data-label="{esc(r.get("label", ""))}" data-ref="{esc(r.get("ref", ""))}" '
                    f'data-file="{esc(r.get("file", ""))}" data-quote="{esc(r.get("quote", ""))}" '
                    f'data-page="{esc(r.get("page") or "")}" data-url="{esc(r.get("url", ""))}" '
                    f'data-src="{esc(r.get("src", ""))}">Edit…</button>')
        buttons += (f'<button data-comment-done data-quest="{esc(r.get("quest", ""))}" '
                    f'data-script="{esc(script)}" data-title="{esc(r.get("label", ""))}">Comment…</button>')
        buttons += (f'<button data-resolve="{esc(r["id"])}" data-what="found" '
                    f'data-script="{esc(script)}">Reopen…</button>')
        buttons = f'<div class="acts">{buttons}</div>'
    was = ""
    if r.get("was"):
        before = "; ".join(f'{esc(w["got"] or "a value of a script")} ({esc(w["name"])}, {esc(w["date"])})'
                           for w in r["was"])
        was = (f'<p class="cite edited">Edited by {esc(r.get("edited_by", ""))} on '
               f'{esc(r.get("edited_on", ""))} to <b>{esc(shown(r, sheets))}</b>. '
               f'Before: {before}.</p>')
    return (f'<div class="found">{icon(how)}{avatar.who(r.get("name", ""))} got '
            f'<b>{esc(shown(r, sheets))}</b> for {esc(r.get("label", ""))} '
            f'<span class="cite">{HOW[how][1]} trophy · {HOW[how][0].lower()} · '
            f'{esc(r.get("date", ""))}</span>'
            f'<p>{esc(r.get("text", ""))}</p>{claim_source(r, web, sheets or {sheet.id: sheet} if sheet else sheets)}{was}'
            + "".join(comment(c, web) for c in r.get("comments", []))
            + f'{buttons}</div>')


def value_notes(sheet, v, web):
    """What the quest list says about one value, for its row on a script page."""
    out = "".join(result(edited(r, sheet.records), sheet, web) for r in live(sheet.records)
                  if r["type"] == "found" and r.get("item") == v.symbol)
    wanted = [q for q in quests(sheet.records, sheet)
              if q["item"] == v.symbol and is_open(q)]
    where = ('data-go="practice-quests"' if sheet.id.startswith("tutorial/")
             else 'href="#/quests"')
    for q in wanted if web else []:
        who = ", ".join(c.get("name", "") for c in q["claims"])
        who = f"Claimed by {who}." if who else "Nobody claimed it yet."
        out += (f'<p class="wanted">{icon("claimed" if q["claims"] else "quest")}'
                f'<b>Wanted.</b> {esc(who)} <a {where}>Open the quests</a></p>')
    return out


def badges(sheet, symbol):
    """The small marks on a closed row."""
    mine = [q for q in quests(sheet.records, sheet) if q["item"] == symbol]
    out = ""
    if any(is_open(q) for q in mine):
        out += f'<em class="tag">{icon("quest")}wanted</em>'
    for r in live(sheet.records):
        if r["type"] == "found" and r.get("item") == symbol:
            out += f'<em class="tag">{icon(how_of(r))}{esc(r.get("name", ""))}</em>'
    return out


def comment(c, web):
    drop = (f' <button class="small" data-resolve="{esc(c["id"])}" data-what="qnote" '
            f'data-script="{esc(c.get("script", ""))}">Remove</button>' if web else "")
    return (f'<p class="qnote">{avatar.who(c.get("name", ""))} '
            f'<span class="cite">{esc(c.get("date", ""))}</span> '
            f'{esc(c.get("text", ""))}{drop}</p>')


sheet_of = None  # set by showwork_site: gives the sheet of a script id, or None


def ref_value(r, sheets):
    """The value of the script that a result points at, as it is now. None if it is gone."""
    script, _, symbol = r.get("ref", "").partition(":")
    sheet = (sheets or {}).get(script) or (sheet_of(script) if sheet_of else None)
    try:
        return sheet.value(symbol) if sheet else None
    except (KeyError, ValueError):
        return None


def shown(r, sheets):
    """The value of a result for the page. A script value is the one that the script has now."""
    if not r.get("ref"):
        return r.get("got", "")
    v = ref_value(r, sheets)
    return v.text if v else "(the script value is not there now)"


def claim_ref(c, sheets):
    """The link to a value of a script: (script title, value label, href), or None."""
    script, _, symbol = c.get("ref", "").partition(":")
    sheet = (sheets or {}).get(script)
    try:
        v = sheet.value(symbol) if sheet else None
    except (KeyError, ValueError):
        v = None
    return (sheet.title if sheet else script), (v.label if v else symbol), \
        f"#/s/{script}" + (f"?go={v.key}" if v else "")


def claim_source(c, web, sheets=None):
    """Where the person says the value is: a value of a script, the exact result in a file, or a web page."""
    file, url, ref = c.get("file", ""), c.get("url", ""), claim_ref(c, sheets) if c.get("ref") else None
    if not (file or url or ref):
        return ""
    name = esc(c.get("src") or file or url)
    if ref:
        title, label, href = ref
        link = (f'<a href="{esc(href)}">{esc(title)}: {esc(label)}</a>' if web
                else f"{esc(title)}: {esc(label)}")
        if file or url:
            link += " · "
    else:
        link = ""
    if file and web:
        query = []
        if c.get("quote"):
            query.append("q=" + quote_url(c["quote"], safe=""))
        if c.get("page"):
            query.append(f"page={int(c['page'])}")
        href = "#/source/" + quote_url(file) + ("?" + "&".join(query) if query else "")
        link += f'<a href="{esc(href)}">{name}</a>'
        if c.get("quote"):
            link += f' <span class="cite">“{esc(c["quote"])}”</span>'
    elif url and web and url.startswith(("http://", "https://")):
        link += f'<a href="{esc(url)}" target="_blank" rel="noopener">{name}</a>'
    elif file or url:
        link += name
    return f'<p class="claimsrc">Source: {link}</p>'


def card(q, sheet, web, sheets=None):
    """One quest that is still open."""
    where = (f'<a href="#/s/{esc(sheet.id)}">{esc(sheet.title)}</a>'
             if sheet else "No script yet")
    who = ""
    for c in q["claims"]:
        drop = (f' <button class="small" data-resolve="{esc(c["id"])}" data-what="claim" '
                f'data-script="{esc(q["script"])}">Drop</button>' if web else "")
        who += (f'<p class="claim">{avatar.who(c.get("name", ""))} claimed this '
                f'on {esc(c.get("date", ""))}.{drop}</p>')
    buttons = ""
    if web:
        if q["claims"]:
            buttons = ('<button class="primary" data-found>I got it…</button>'
                       "<button data-claim>Claim it too…</button>")
        else:
            buttons = '<button class="primary" data-claim>Claim it…</button>'
        buttons += ('<button data-edit-quest>Edit…</button>'
                    '<button data-comment-quest>Comment…</button>')
        buttons += '<button data-drop-quest>Drop…</button>'
    facts = [where]
    if q["how"]:
        facts.append(f"get it by {HOW[q['how']][0].lower()}")
    if q["by"]:
        facts.append(f"asked by {esc(q['by'])}")
    if q["priority"]:
        facts.insert(0, f'<b class="prio {q["priority"]}">'
                        f'{PRIORITY[q["priority"]][1]} priority</b>')
    if q["edited"]:
        facts.append(f"edited by {esc(q['edited'])}")
    why = f'<p>{esc(q["why"])}</p>' if q["why"] else ""
    notes = "".join(comment(c, web) for c in q["comments"])
    return (f'<div class="quest" data-quest="{esc(q["key"])}" '
            f'data-script="{esc(q["script"])}" data-title="{esc(q["title"])}" '
            f'data-unit="{esc(q["unit"])}" data-number="{1 if q["number"] else 0}" '
            f'data-how="{esc(q["how"])}" data-why="{esc(q["why"])}" '
            f'data-item="{esc(q["item"] if q["number"] else "")}" '
            f'data-priority="{esc(q["priority"])}">'
            f'<b>{icon("claimed" if q["claims"] else "quest")}{esc(q["title"])}</b>'
            f'<span class="cite">{" · ".join(facts)}</span>'
            f'{why}{who}{notes}<div class="acts">{buttons}</div></div>')


MARKS = {"unimportant": "Unimportant", "fudge": "Fudge factor"}


def dropped_row(q, sheet, web):
    """One quest that the team dropped, with a button that brings it back."""
    r = q["dropped"]
    how = f"marked as {MARKS[q['tag']].lower()}" if q["tag"] else "dropped"
    said = f' {esc(r.get("text", ""))}' if r.get("text") else ""
    back = (f' <button class="small" data-undrop="{esc(q["key"])}" data-script="{esc(q["script"])}" '
            f'data-item="{esc(q["item"] if q["tag"] else "")}">Bring back</button>' if web else "")
    where = f'{esc(sheet.title)} · ' if sheet else ""
    return (f'<p class="dropped"><b>{esc(q["title"])}</b> <span class="cite">{where}{how} by '
            f'{esc(r.get("name", ""))} on {esc(r.get("date", ""))}.{said}</span>{back}</p>'
            + "".join(comment(c, web) for c in q["comments"]))


def page(groups, records, web=True, practice=False):
    """The quest page.

    groups: (sheet or None, its records) for each script that runs.
    records: every record, so a trophy stays when its script breaks.
    practice: True for the part of the Tutorial page.
    """
    sheets = {sheet.id: sheet for sheet, _ in groups if sheet}
    wanted = [(q, sheet) for sheet, mine in groups
              for q in quests(mine, sheet) if is_open(q)]
    # The urgent ones come first, then the free ones.
    wanted.sort(key=lambda pair: (PRIORITY.get(pair[0]["priority"], (9,))[0],
                                  bool(pair[0]["claims"])))
    done = [edited(r, records) for r in live(records) if r["type"] == "found"][::-1]
    gone = [(q, sheet) for sheet, mine in groups
            for q in quests(mine, sheet) if q["dropped"] and not q["results"]]

    people = {}
    for r in done:
        name = str(r.get("name", "")).strip()
        people.setdefault(name.lower(), (name, []))[1].append(r)
    case = ""
    for name, won in sorted(people.values(), key=lambda p: -len(p[1])):
        cups = "".join(
            icon(how_of(r), f"{HOW[how_of(r)][1]} trophy: {r.get('label', '')}")
            for r in won)
        case += (f'<div class="person">{avatar.who(name)}<em>{rank(len(won))}</em>'
                 f'<span class="cups">{cups}</span></div>')
    if not case:
        case = '<p class="cite">The case is empty. The first trophy is free to take.</p>'

    add = ('<div class="acts"><button data-new-quest>Add a quest…</button></div>'
           if web and not practice else "")
    cards = "".join(card(q, sheet, web, sheets) for q, sheet in wanted)
    finished = "".join(result(r, sheets.get(r.get("script")), web, sheets) for r in done)
    title = ("" if practice else
             '<header><h1>Quests</h1><p class="sub">Values that we still need. '
             "Claim one, get it, and sign off to earn a trophy.</p></header>")
    return (
        f"{title}<h2>Trophy case</h2>{case}"
        f"<h2>Wanted <span>{len(wanted)} open</span></h2>{add}"
        f'<div class="quests">{cards or "<p>No open quests. Nice work.</p>"}</div>'
        + (f"<h2>Done</h2>{finished}" if finished else "")
        + (f'<details class="droplist"><summary>Dropped ({len(gone)})</summary>'
           + "".join(dropped_row(q, sheet, web) for q, sheet in gone) + "</details>"
           if gone else ""))
