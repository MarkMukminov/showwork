"""Words of a script that a person changes on the website.

A "words" record holds the words of the script ("old") and the new words
("text"). The script file never changes. The record counts only while the
script still has the old words in the same place. Empty text puts them back.

The place ("item" in the record) is one of:
  title, subtitle       the script
  label:SYMBOL          the name of one value
  check:SYMBOL          the name of one check on a value
  and one of SHARED     every place of that kind with the same words

The reason for a value has its own record type, "reason".

Only words change. No number, unit, equation, or line of code does.
The words that the page uses as keys also stay: a section title holds its
comments, and a check name holds its accept record. So this file changes only
what the reader sees.
"""

# source: name, citation, and link words of a source. eq: an equation.
# ifnot: what a failed check says. table: a lookup table. csv: the CSV file.
SHARED = ("section", "question", "source", "quote", "eq", "note", "ifnot",
          "table", "figure", "csv")
MOST = 2000  # characters in one edit


def order(record):
    return record["id"][:15], str(record.get("at", "")), record["id"]


def newest(records):
    """{(place, words of the script): the record that counts}."""
    found = {}
    for r in sorted((r for r in records if r["type"] == "words"), key=order):
        if all(isinstance(r.get(k), str) for k in ("item", "old", "text")):
            found[r["item"], r["old"]] = r
    return {key: r for key, r in found.items() if r["text"].strip()}


def apply(sheet):
    """Put the edits of the team on a sheet. Call after all other records."""
    sheet.edits = newest(sheet.records)
    sheet.title = sheet.say("title", sheet.said_title)
    sheet.subtitle = sheet.say("subtitle", sheet.said_subtitle)
    for v in sheet.values:
        slot = f"label:{v.symbol}"
        if (slot, v.said_label) in sheet.edits:
            v.label = sheet.say(slot, v.said_label)
        elif v.borrowed:  # the page that computes it can rename it
            v.label = v.borrowed.label
        for c in v.checks:
            if c.reference is not None and not c.requirement:  # from the script
                c.home, c.symbol = sheet, v.symbol
                if (f"check:{v.symbol}", c.label) in sheet.edits:
                    c.title = sheet.say(f"check:{v.symbol}", c.label)
                continue
            if c.reference is not None:
                c.home, c.symbol = sheet, v.symbol
            name = c.title or c.label  # it can start with the name of the value
            if v.label != v.said_label and name.startswith(v.said_label):
                c.title = v.label + name[len(v.said_label):]


def part(sheet, fields):
    """The part of a "words" record. fields: slot, old, text."""
    slot, old = str(fields.get("slot") or ""), str(fields.get("old") or "")
    kind, _, symbol = slot.partition(":")
    if kind in ("label", "check"):
        sheet.value(symbol)  # raises if the value is gone
    elif slot not in SHARED + ("title", "subtitle"):
        raise ValueError("The page cannot edit these words.")
    if not old:
        raise ValueError("The page cannot edit these words.")
    text = " ".join(str(fields.get("text") or "").split())
    if len(text) > MOST:
        raise ValueError(f"That is too long. The limit is {MOST} characters.")
    if text == " ".join(old.split()):
        text = ""  # the words of the script again
    if not text and (slot, old) not in sheet.edits:
        raise ValueError("Nothing changed.")
    out = {"item": slot, "old": old, "text": text, "label": old[:80]}
    if not text:
        out["state"] = "restored"
    return out


def lines(sheet):
    """One line for each edit, for the text that a person gives to an AI."""
    return [f'- "{old}" is now "{r["text"]}".'
            for (_, old), r in sheet.edits.items()]


def figure(sheet, data):
    """(a figure with the new words, [[words shown, place, words of the script]]).

    The browser draws a figure, so it needs the list to make its words editable.
    A name of a value in a figure follows the name of the value.
    """
    found = {}

    def new(said):
        for v in sheet.values:  # "Speed", or "Speed (km/h)" in a table
            old = v.said_label
            if said == old or said.startswith(old + " ("):
                found[v.label] = [f"label:{v.symbol}", old]
                return v.label + said[len(old):]
        now = sheet.say("figure", said)
        found[now] = ["figure", said]
        return now

    out = dict(data)
    for key in ("x_label", "y_label", "z_label"):
        if out.get(key):
            out[key] = new(out[key])
    if "series" in out:
        out["series"] = [dict(s, name=new(s["name"])) for s in out["series"]]
    if "columns" in out:
        out["columns"] = [new(c) for c in out["columns"]]
        out["rows"] = [[new(x) if isinstance(x, str) and x else x for x in row]
                       for row in out["rows"]]
    return out, [[now, *where] for now, where in found.items()]
