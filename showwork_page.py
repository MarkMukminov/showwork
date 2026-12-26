"""Draw a Sheet as HTML. This file does no math.

The page has three levels. A reader opens only what they need.
  1. Verdict and answers.
  2. The trace of one answer, and the list of sections.
  3. One step: the math, each number's origin, and the source.

web=True adds the controls that only the website has: sign off, comment,
test values, and sweeps.
"""
import html
import json
import urllib.parse
from datetime import datetime
from pathlib import Path

from showwork import COMPARE, fmt, name_tex, sci_tex, tree_tex, unit_tex
import showwork_avatar as avatar
import showwork_quests as quest_list
from showwork_marks import CALLOUTS, FLAGS, KINDS, icon

SITE = Path(__file__).resolve().parent / "site"
KATEX = "https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min"


def esc(text):
    return html.escape(str(text), quote=True)


def tex(latex, block=False):
    flag = " data-block" if block else ""
    return f'<span class="tex"{flag} data-tex="{esc(latex)}"></span>'


def sym(v):
    return tex(name_tex(v.symbol))


DOTS = {
    "fail": "Red dot: a check failed.",
    "warn": "Orange dot: there is a warning.",
    "pass": "Green dot: the checks passed.",
    "accepted": "Blue dot: a person accepted a check that did not pass.",
}


def dot(status):
    if not status:
        return ""
    return f'<i class="dot {status}" data-tip="{DOTS[status]}"></i>'


def many(count, word):
    return f"{count} {word}{'' if count == 1 else 's'}"


def unique(values):
    return list(dict.fromkeys(values))


def link(v, words):
    return f'<a data-go="{v.key}">{esc(words)}</a>'


def can_edit(sheet, web):
    """The tutorial story needs the words of its script."""
    return web and bool(sheet.id) and not sheet.id.startswith("tutorial/")


def say(sheet, slot, said, web=False, now=None, record=None):
    """Words of the script as HTML. On the website, a click edits them.

    said: the words in the script. slot: their place, see showwork_words.
    now: the words to show, if the slot alone does not give them.
    """
    if sheet is None:
        return esc(said if now is None else now)
    record = record or sheet.edits.get((slot, said))
    now = sheet.say(slot, said) if now is None else now
    edit = can_edit(sheet, web) and bool(said)
    if not record and not edit:
        return esc(now)
    attrs = ""
    if edit:
        attrs = (f' data-w="{esc(slot)}" data-old="{esc(said)}" '
                 f'data-script="{esc(sheet.id)}" tabindex="0"')
    if record and not slot.startswith("why:"):  # a reason shows no history
        who = record.get("name") or "someone"
        tip = f"Edited by {who}, {record.get('date', '')}."
        attrs += f' data-tip="{esc(tip)}"'
    return f'<span class="w{" edited" if record else ""}"{attrs}>{esc(now)}</span>'


def name_of(v, web):
    """The name of a value."""
    slot = f"label:{v.symbol}"
    if v.borrowed and (slot, v.said_label) not in v.sheet.edits:
        return name_of(v.borrowed, web)  # the edit goes to the page that names it
    return say(v.sheet, slot, v.said_label, web, v.label)


def why_of(v, web):
    """The reason for a value. It has its own record type."""
    return say(v.sheet, f"why:{v.symbol}", v.said_why, web, v.why, v.reworded)


def is_bad(v):
    return v.status == "fail" or bool(v.failed_upstream)


def in_doubt(v):
    """True if the number itself can be wrong. A requirement does not do this."""
    return v.broken or bool(v.failed_upstream)


def short(x):
    """Three figures, for ranges."""
    return fmt(float(f"{x:.3g}"))


def origin(v):
    """Where a value comes from, in a few words."""
    if v.equation or v.code:
        return f"step {v.number}"
    if v.link:
        return "another script"
    if v.table:
        return "from a table"
    return v.source.short if v.source else v.why or "our choice"


def script_link(other_sheet, key, web, words=None):
    """A link to a value of another script, which opens at that value."""
    words = esc(words or other_sheet.title)
    if not web:
        return words
    return f'<a href="#/s/{esc(other_sheet.id)}?go={esc(key)}">{words}</a>'


def csv_row(v):
    """The CSV row of a value: the text that the viewer highlights."""
    text, _, _ = v.sheet.csv[v.symbol]
    unit = v.sheet.csv[v.symbol][1]
    return f"{v.symbol},{text},{unit}"


def csv_link(v, web, words=None):
    """A link to the CSV file of a value, at its row. "" if it has none."""
    if not (v.saved and v.sheet.saved and v.symbol in (v.sheet.csv or {})):
        return ""
    name = f"scripts/{v.sheet.id}.csv"
    words = esc(words or f"{v.sheet.id.split('/')[-1]}.csv")
    if not web:
        return words
    return (f'<a href="#/source/{esc(urllib.parse.quote(name, safe="/"))}'
            f'?q={urllib.parse.quote(csv_row(v), safe="")}">{words}</a>')


def table_link(v, web):
    """A link to the table of a value, at its row. The words alone if it has no file."""
    table = v.table
    row = table.row_of(v.shown if v.equation else v.given)
    quote = type(table).row_quote(table.rows[row]) if row is not None else ""
    found = source_open(table.source, quote, web, esc(table.title)) if table.source else ""
    return found or (f'<a data-go="{v.key}">{esc(table.title)}</a>' if web else esc(table.title))


def origin_words(v, sheet, web):
    """origin() as HTML, with the words of the script editable."""
    if v.link:
        return "from " + script_link(v.link.sheet, v.link.key, web)
    if v.table:
        return "from table " + table_link(v, web)
    if v.saved and v.sheet.saved and csv_link(v, web):
        return "from " + csv_link(v, web)
    if v.equation or v.code:
        return esc(origin(v))
    if v.source:
        words = say(sheet, "source", v.source.short, web)
        return source_open(v.source, v.quote, web, words) or words
    return why_of(v, web) if v.why else "our choice"


# ---------------------------------------------------------------- the team

def signed_list(sheet, v, web=False):
    lines = []
    for r, still_true in sheet.signoffs(v):
        who = avatar.who(r.get("name", ""))
        note = f" · {esc(r['note'])}" if r.get("note") else ""
        # Anyone can take a sign-off back. The saved record stays in records/.
        undo = (f' <button class="small" data-resolve="{esc(r["id"])}" data-what="signoff">'
                'Take it back…</button>') if web else ""
        if still_true:
            lines.append(
                f'<p class="sig ok">✓ {who} signed off on '
                f'{esc(r.get("value", ""))} · {esc(r.get("date", ""))}{note}{undo}</p>')
        else:
            lines.append(
                f'<p class="sig stale">Expired: {who} signed '
                f'{esc(r.get("value", ""))}. The value or its source changed '
                f'after that.{undo}</p>')
    return "".join(lines)


def prediction(v, r):
    """How the number compares with what a person predicted."""
    low, high = r.get("low"), r.get("high")
    if v is None or not isinstance(low, (int, float)):
        return ""
    unit = f" {v.unit_text}" if v.unit_text else ""
    if isinstance(high, (int, float)):
        words = f"{fmt(low)} to {fmt(high)}{unit}"
        hit = low <= v.shown <= high
        miss = f"this run is {'below' if v.shown < low else 'above'} that"
    else:
        words = f"about {fmt(low)}{unit}"
        off = (v.shown - low) / abs(low) if low else float(v.shown != 0)
        hit = abs(off) <= 0.10
        miss = f"this run is {abs(off):.0%} {'higher' if off > 0 else 'lower'}"
    verdict_words = "Called it." if hit else f"Plot twist: {miss}."
    return (f'<p class="expect {"hit" if hit else "miss"}">Predicted '
            f"<b>{esc(words)}</b>. {esc(verdict_words)}</p>")


def kind_of(r):
    return r.get("kind") if r.get("kind") in KINDS else "note"


def comment_list(sheet, item, v=None, web=False):
    closed = sheet.closed()
    out = []
    for r in sheet.comments(item):
        kind, done = kind_of(r), closed.get(r["id"])
        head = (f'{icon(kind)}{avatar.who(r.get("name") or "No name")} '
                f'<span>{KINDS[kind][0]} · {esc(r.get("date", ""))}</span>')
        if done:
            head += f'<span>✓ done by {esc(done.get("name", ""))}</span>'
        guess = prediction(v, r) if kind == "expect" else ""
        text = f'<p>{esc(r["text"])}</p>' if r.get("text") else ""
        button = ""
        if web and kind in CALLOUTS and not done:
            button = (f'<div class="acts"><button data-resolve="{esc(r["id"])}" '
                      'data-what="callout">✓ Done</button></div>')
        out.append(f'<div class="comment k-{kind}{" closed" if done else ""}">'
                   f"{head}{guess}{text}{button}</div>")
    return "".join(out)


def team(sheet, item, label, web, v=None):
    """Sign-offs and comments for one thing. item "" is the whole script."""
    parts = (signed_list(sheet, v, web) if v else "") + comment_list(sheet, item, v, web)
    if v:
        parts = quest_list.value_notes(sheet, v, web) + parts
    if web:
        buttons = ""
        if v and v.in_test:
            buttons += '<span class="cite">No sign-off or flag in test mode.</span>'
        elif v:
            buttons += "<button data-sign>Sign off…</button>"
            flag_tip = "Flag: say that this value is wrong or risky."
            buttons += f"<button data-flag>{icon('fail', flag_tip)}Flag…</button>"
        if v:
            need_tip = "Require: set a limit that this number must keep."
            buttons += (f'<button data-require data-tip="{need_tip}">'
                        "Require…</button>")
        note_tip = "Comment: leave a note or a callout."
        buttons += f"<button data-comment>{icon('note', note_tip)}Comment…</button>"
        if v:
            quest_tip = "Add a quest: ask the team to get this value."
            buttons += f"<button data-need>{icon('quest', quest_tip)}Add quest…</button>"
        parts += f'<div class="acts">{buttons}</div>'
    if not parts:
        return ""
    data = f' data-item="{esc(item)}" data-label="{esc(label)}"'
    if v:
        data += f' data-value="{esc(v.text)}"'
    return f'<div class="team"{data}>{parts}</div>'


def badges(sheet, item, v=None):
    """The small marks on a closed row."""
    out = ""
    if v:
        if v.tag:
            out += f'<em class="tag {v.tag}">{"fudge factor" if v.tag == "fudge" else v.tag}</em>'
        for c in v.checks:
            if c.flag:
                out += f'<em class="tag {c.level}">{icon(c.level)}flagged</em>'
            elif c.requirement:
                kind = "pass" if c.ok else "accepted" if c.accepted else "fail"
                mark = "✗" if kind == "fail" else "✓"
                out += f'<em class="tag {kind}">{mark} {esc(c.expected or "requirement")}</em>'
        if v.status == "accepted":
            out += f'<em class="tag accepted">{icon("accept")}accepted</em>'
        signs = sheet.signoffs(v)
        good = [r for r, still_true in signs if still_true]
        if good and not v.in_test:
            who = (good[0].get("name", "") if len(good) == 1
                   else f"{len(good)} people")
            out += f'<em class="tag signed">✓ {esc(who)}</em>'
        elif signs and not good:
            out += ('<em class="tag expired" data-tip="Someone signed this, '
                    'but the value changed after that.">sign-off expired</em>')
        out += quest_list.badges(sheet, v.symbol)
    closed = sheet.closed()
    kinds = [kind_of(r) for r in sheet.comments(item) if r["id"] not in closed]
    for kind in KINDS:
        count = kinds.count(kind)
        if count:
            out += f'<em class="tag">{icon(kind)}{count}</em>'
    return out


def open_callouts(sheet):
    """What a teammate asked to have looked at. Each one is a link."""
    places = {v.symbol: (v.key, v.label) for v in sheet.values}
    for i, section in enumerate(sheet.sections, 1):
        places[f"section:{section.title}"] = (
            f"sec{i}", sheet.say("section", section.title))
    places[""] = ("talk", "This script")
    closed = sheet.closed()
    chips = []
    for r in sheet.records:
        kind = r.get("kind")
        if (r["type"] != "comment" or kind not in CALLOUTS or r["id"] in closed
                or r.get("item", "") not in places):
            continue
        key, label = places[r.get("item", "")]
        chips.append(
            f'<button class="chip" data-go="{key}">{icon(kind)}'
            f"<b>{KINDS[kind][0]}</b> {esc(label)} · {esc(r.get('name', ''))}"
            "</button>")
    return f'<div class="callouts">{"".join(chips)}</div>' if chips else ""


# ---------------------------------------------------------------- evidence

def source_open(source, quote="", web=False, words="open"):
    """A link to the copy of a source in sources/, at the quote. "" if none."""
    if not source.file.startswith("sources/"):
        return ""
    name = source.file[len("sources/"):]
    if not web:  # a page in out/, without the viewer
        return f'<a href="../{esc(source.file)}">{words}</a>'
    query = f"?q={urllib.parse.quote(quote, safe='')}" if quote else ""
    return f'<a href="#/source/{esc(urllib.parse.quote(name))}{query}">{words}</a>'


def source_line(source, where="", sheet=None, web=False, quote=""):
    title = say(sheet, "source", source.short, web) + (
        f", {say(sheet, 'eq', where, web)}" if where else "")
    copy = source_open(source, quote, web)
    links = [copy] if copy else []
    if source.url.startswith(("https://", "http://")):
        links.append(f'<a href="{esc(source.url)}" target="_blank" rel="noopener">'
                     f'{"original site" if copy else "open"}</a>')
    return f"<b>{title}</b>" + "".join(f" · {link}" for link in links)


def quotation(quote, sheet=None, web=False):
    if quote:
        return f"<blockquote>“{say(sheet, 'quote', quote, web)}”</blockquote>"
    return ('<p class="missing">No quote on file. Nobody compared this with '
            'a source.</p>')


def citation(source, sheet=None, web=False):
    original = (f'<p class="cite">That text takes it from: '
                f'{say(sheet, "source", source.original, web)}</p>'
                ) if source.original else ""
    return (f'<p class="cite">{say(sheet, "source", source.citation, web)}</p>'
            f'{original}')


def check_name(c, web=False):
    """The name of a check, as HTML."""
    if c.home and not c.requirement:  # a check of the script
        return say(c.home, f"check:{c.symbol}", c.label, web, c.title or c.label)
    return esc(c.title or c.label)


def percent(part):
    return f"{part * 100:.0f}%" if part >= 0.1 else f"{part * 100:.2g}%"


def limit_words(limit):
    """For a yes-or-no rule: (the value, what it must be, how far from that)."""
    a, b, met, key = limit
    part = (a.si - b.si) / abs(b.si) if b.si else 0
    gap = ("at the limit" if abs(part) < 0.0005 else
           f"{percent(abs(part))} {'above' if part > 0 else 'below'} the limit")
    return a.text, f"{COMPARE[key][1]} {b.text}", gap


def headline(c, web=False):
    """One line of HTML that says what a check found."""
    name = check_name(c, web)
    if c.verdict:  # the numbers, not 1 or 0
        gap = f", {esc(limit_words(c.limit)[2])}" if c.limit else ""
        return f"{name}: {esc(c.verdict)}{gap}"
    if c.requirement and c.diff is not None:
        return f"{name}. " + ("Met." if c.ok else f"Not met: it is {esc(c.got)}.")
    if c.diff is None:
        return name
    if c.ok:
        return f"{name}: agrees ({abs(c.diff):.0%} apart)"
    way = "higher" if c.diff > 0 else "lower"
    return f"{name}: this run is {abs(c.diff):.0%} {way}"


def passing(v, web):
    return "".join(check_card(c, v if c.requirement else None, web)
                   for c in v.checks if c.ok)


def check_card(c, v=None, web=False):
    """One check. v and web add the buttons that accept or clear it."""
    about, buttons = "", ""
    if v is not None:
        about = (f' data-item="{esc(v.symbol)}" data-label="{esc(v.label)}"'
                 f' data-value="{esc(v.text)}"')
    can_click = web and v is not None and not v.in_test

    if c.flag:
        quote, meaning = FLAGS[c.level]
        if can_click:
            buttons = (f'<div class="acts"><button data-resolve="{esc(c.flag["id"])}" '
                       'data-what="flag">Clear this flag…</button></div>')
        name = c.flag.get("name", "")
        return (f'<div class="check {c.level}"{about}><b>{icon(c.level)}'
                f'{avatar.face(name)}{esc(name)}: “{quote}”</b>'
                f"<p>{esc(c.if_not)}</p>"
                f'<p class="cite">{meaning} Flagged {esc(c.flag.get("date", ""))}.'
                f"</p>{buttons}</div>")

    kind = "pass" if c.ok else "accepted" if c.accepted else c.level
    parts = [f"<b>{headline(c, web)}</b>"]
    if c.requirement:
        if c.risk:
            low, high = c.risk
            parts.append(f'<p class="note">The starting values are not sure. This number '
                         f'can be {short(low)} to {short(high)} '
                         f'{esc(c.requirement["unit"] if c.requirement["unit"] != "-" else "")}, '
                         "and a part of that range misses the limit.</p>")
    elif c.limit:
        a, b = c.limit[:2]
        got, needs, gap = limit_words(c.limit)
        parts.append(f"<p>{esc(a.label)}: <b>{esc(got)}</b> · Needs: {esc(needs)} "
                     f"({esc(b.label.lower())}) · {esc(gap)}</p>")
    elif c.verdict:
        parts.append(f"<p><b>{esc(c.verdict)}</b></p>")
    elif c.diff is not None:
        parts.append(f"<p>This run: {esc(c.got)} · Reference: "
                     f"{esc(c.expected)} · Limit: ±{c.within * 100:.3g}%</p>")
    if c.accepted:
        a = c.accepted
        parts.append(
            f'<p class="accept">{icon("accept")}{avatar.who(a.get("name", ""))} '
            f'accepted this on {esc(a.get("date", ""))}: '
            f'{esc(a.get("reason", ""))}</p>')
        if can_click:
            buttons = (f'<div class="acts"><button data-resolve="{esc(a["id"])}" '
                       'data-what="accept">Undo the accept…</button></div>')
    elif not c.ok:
        if c.expired_accept:
            parts.append(
                f'<p><i>{esc(c.expired_accept.get("name", ""))} accepted this '
                "before. A number changed, so the check counts again.</i></p>")
        if can_click and c.diff is not None:
            tip = "Accept anyway: pass this check on your own judgment."
            buttons = (f'<div class="acts"><button data-accept="{esc(c.label)}">'
                       f'{icon("accept", tip)}Accept anyway…</button></div>')
    if c.if_not and (c.requirement or not c.ok):
        own = None if c.requirement else c.home  # a requirement has its own Edit
        parts.append(f"<p>{say(own, 'ifnot', c.if_not, web)}</p>")
    if c.edited:
        parts.append(f'<p class="cite">Edited on the page by {esc(c.edited.get("name", ""))}, '
                     f'{esc(c.edited.get("date", ""))}. The script says “{esc(c.label)}”: '
                     f'{esc(c.script_limit)}.</p>')
    if c.requirement and c.reference is None:
        r = c.requirement
        parts.append(f'<p class="cite">Requirement by {esc(r.get("name", ""))}, '
                     f'{esc(r.get("date", ""))}.</p>')
        if web:
            own = require_buttons(c, can_edit=v is not None)
            buttons = (buttons[:-len("</div>")] + own + "</div>" if buttons
                       else f'<div class="acts">{own}</div>')
    if c.source:
        math = f"<p>{tex(c.equation.latex())}</p>" if c.equation else ""
        words = ("Where the numbers of the script come from" if c.edited
                 else "Where the reference comes from")
        parts.append(
            f'<details class="inner"><summary>{words}'
            f"</summary>{math}<p>{source_line(c.source, '', c.home, web, c.quote)}</p>"
            f"{quotation(c.quote, c.home, web)}"
            f"{citation(c.source, c.home, web)}</details>")
    return f'<div class="check {kind}"{about}>{"".join(parts)}{buttons}</div>'


# ---------------------------------------------------------------- one value

def symbolic(v):
    """The equation, written with the symbols of this step."""
    body = tree_tex(v.equation.tree,
                    lambda n: (name_tex(v.uses[n].symbol), 4))[0]
    return f"{name_tex(v.symbol)} = {body}"


def worked_math(v):
    """Symbols, then numbers, then the answer."""
    def numbers(name):
        used = v.uses[name]
        if used.unit == "-":
            return sci_tex(used.number_text), 4
        return rf"{sci_tex(used.number_text)}\,{unit_tex(used.unit)}", 1.7

    left, right = symbolic(v).split(" = ", 1)
    answer = rf"\mathbf{{{sci_tex(v.number_text)}}}\;{unit_tex(v.unit)}"
    lines = (left, right, tree_tex(v.equation.tree, numbers)[0], answer)
    return tex(r"\begin{aligned}%s &= %s \\[8pt] &= %s \\[8pt] &= %s"
               r"\end{aligned}" % lines, block=True)


def lookup(v, web=False):
    """The table that a number comes from, with its row marked."""
    table, picked = v.table, bool(v.equation)
    row = table.row_of(v.shown if picked else v.given)
    note = ""
    if row is None and not picked:  # a test value, or a new official value
        row = table.row_of(v.scripted)
        note = ('<p class="note">The page uses another number now. The marked '
                "row is the number in the script.</p>")

    def words(x):
        if isinstance(x, float):
            return esc(f"{x:g}")
        if isinstance(x, str):
            return say(v.sheet, "table", x, web)
        return esc(x)

    def cells(values, tag="td"):
        return "".join(f"<{tag}>{words(x)}</{tag}>" for x in values)

    # A table from a file in sources/ links each row to its place in the file.
    linked = bool(table.source and table.source.file)

    def line(i):
        extra = ""
        if linked:
            quote = table.row_quote(table.rows[i])
            extra = f'<td>{source_open(table.source, quote, web, "source")}</td>'
        mark = ' class="picked"' if i == row else ""
        return f"<tr{mark}>{cells(table.rows[i])}{extra}</tr>"

    def grid(indexes):
        head = cells(table.columns, "th") + ("<th></th>" if linked else "")
        body = "".join(line(i) for i in indexes)
        return f'<table class="lookup"><tr>{head}</tr>{body}</table>'

    total = len(table.rows)
    near = (range(max(0, row - 3), min(total, row + 4)) if row is not None
            else range(min(total, 7)))
    full = (f'<details class="inner"><summary>Show all {total} rows</summary>'
            f"{grid(range(total))}</details>" if total > len(near) else "")
    why = ""
    if picked:
        rules = "".join(f"<li>{say(v.sheet, 'eq', a, web)}</li>"
                        for a in v.equation.assumes)
        why = (f"<p><b>Why this row:</b> {say(v.sheet, 'eq', v.equation.name, web)}.</p>"
               + (f"<ul>{rules}</ul>" if rules else ""))
    source = (f'<p class="cite">The table is from: '
              f'{source_line(table.source, "", v.sheet, web)}</p>'
              f"{citation(table.source, v.sheet, web)}" if table.source else "")
    heading = ("Picked from a table, not computed" if picked
               else "Taken from a table")
    return (f'<div class="from-table"><p><b>{heading}:</b> '
            f'{say(v.sheet, "table", table.title, web)}</p>'
            f"{grid(near)}{note}{why}{full}{source}</div>")


def code_tag(v):
    """For an old script: does the template agree with the code?"""
    if v.matches is None:
        return ""
    if v.matches:
        return ('<em class="tag signed" data-tip="The old code has the same '
                'number.">✓ matches the code</em>')
    return ('<em class="tag fail" data-tip="The old code has a different '
            'number.">differs from the code</em>')


def saved_note(sheet, web=False):
    """Say that some numbers come from a CSV file, and from what."""
    if not sheet.saved:
        return ""
    said = "; ".join(say(sheet, "csv", s, web) for s in sheet.csv_sources())
    return ('<div class="check saved"><b>Some numbers come from a CSV file.</b> '
            "The browser did not compute them. Source: "
            f"{said or 'a CSV file with no source'}. "
            "A test value does not change these numbers.</div>")


def map_steps(steps, solver):
    rows = []
    for kind, text, inner in steps:
        if kind == "math":
            rows.append(f"<li>{tex(text)}</li>")
        elif kind == "tool":
            rows.append(f'<li class="tool"><b>{esc(solver)}</b> {esc(text)}</li>')
        else:
            rows.append(f'<li class="loop">{esc(text)}<ul>{map_steps(inner, solver)}</ul></li>')
    return "".join(rows)


def solver_map(v, sheet, code, web):
    """A diagram of what went in, what the code did, and what came out."""
    import showwork_map
    import showwork_values
    drawn = showwork_map.build(code, v.code, getattr(v, "at", 0))
    if not drawn:
        return ""
    solver = ", ".join(showwork_values.needed(code)) or "solver"
    went = [f"<li>{esc(used.label)} <b>{link(used, esc(used.text))}</b></li>"
            for used in (getattr(v, "uses", None) or {}).values()]
    went += [f"<li><code>{esc(asked)}</code> is <code>{esc(meaning)}</code></li>"
             for asked, meaning in drawn["texts"]]
    boxes = ([f'<div class="mbox in"><h5>Went in</h5><ul>{"".join(went)}</ul></div>']
             if went else [])
    for i, (name, doc, steps) in enumerate(drawn["steps"], 1):
        boxes.append(f'<div class="mbox"><h5><span>{i}</span> <code>{esc(name)}()</code></h5>'
                     f'<p>{say(sheet, "note", doc, web)}</p><ul>{map_steps(steps, solver)}</ul></div>')
    if drawn["line"]:
        boxes.append('<div class="mbox"><h5>The script did</h5>'
                     f'<p><code>{esc(drawn["line"])}</code></p></div>')
    old = ('<p class="old">This number is out of date.</p>' if v.stale else "")
    boxes.append(f'<div class="mbox out{" bad" if is_bad(v) else ""}"><h5>Came out</h5>'
                 f"<p>{esc(v.label)} <b>{esc(v.text)}</b></p>{old}</div>")
    return ('<div class="smap"><p class="smap-head">How the code got it. This map comes '
            "from the lines of the script.</p>" + '<div class="marrow">↓</div>'.join(boxes)
            + "</div>")


def code_row(v, sheet, script, web):
    """A number that only the old code computes. No equation shows it."""
    problems = "".join(check_card(c, v, web) for c in v.checks if not c.ok)
    passes = passing(v, web)
    first, last = v.code
    code = (sheet.legacy or {}).get("code") or sheet.code_text
    lines = code.split("\n")
    shown = "\n".join(f"{i:>4}  {lines[i - 1]}"
                      for i in range(max(first, 1), min(last, len(lines)) + 1))
    source = (f"<p>{source_line(v.source, '', sheet, web)}</p>"
              f"{citation(v.source, sheet, web)}") if v.source else ""
    used = ", ".join(link(u, f"step {u.number}") for u in unique(v.used_by))
    drawn = solver_map(v, sheet, code, web)
    raw = f'<pre class="code">{esc(shown)}</pre>'
    if drawn:
        raw = f'<details class="inner"><summary>Show the code</summary>{raw}</details>'
    how, note = "computed by the code, no equation", "showwork shows this number but cannot check the math."
    csv_from = ""
    if v.saved and sheet.saved:
        how = "from the CSV file, no equation"
        csv_from = sheet.csv[v.symbol][2]
    return f"""
<details class="step{' bad' if is_bad(v) else ''}" id="{v.key}">
  <summary>
    <span class="chev">›</span><span class="num">{v.number}</span>
    <span>{name_of(v, web)} {badges(sheet, v.symbol, v)}</span>
    <span class="mid from-where">{esc(how)}</span>
    <span class="val">{esc(v.text)} {dot("fail" if is_bad(v) else v.status)}</span>
  </summary>
  <div class="body">
    {problems}
    {why_line(sheet, v, web)}
    <p class="note">{esc(note)}
      {f"Source: {say(sheet, 'csv', csv_from, web)}. File: {csv_link(v, web)}." if csv_from else ""}
      A sweep cannot change it.</p>
    {drawn}
    {raw}
    {source}{passes}
    {f"<p><b>Goes into:</b> {used}</p>" if used else ""}
    {team(sheet, v.symbol, v.label, web, v)}
  </div>
</details>"""


def eq_origin(eq, v, sheet, web):
    """Where the equation of a step comes from, as a link on the row itself."""
    source = eq.source
    if not source:
        return ""
    words = esc(source.short + (f", {eq.where}" if eq.where else ""))
    found = source_open(source, eq.quote, web, words)
    if not found and source.url.startswith(("https://", "http://")) and web:
        found = f'<a href="{esc(source.url)}" target="_blank" rel="noopener">{words}</a>'
    return f'<small class="how">{found or words}</small>'


def step_row(v, sheet, script, web):
    if v.code:
        return code_row(v, sheet, script, web)
    eq = v.equation
    twins = [s for s in sheet.steps if s.equation is eq and s is not v]
    reuse = (f'<em class="tag">used {len(twins) + 1}×</em>' if twins else "")
    status = "fail" if is_bad(v) else v.status

    problems = "".join(check_card(c, v, web) for c in v.checks if not c.ok)
    passes = passing(v, web)
    inherited = "".join(
        f'<div class="check fail"><b>This value uses the {esc(u.label.lower())}, '
        'which failed a check.</b> '
        f'{link(u, "See step " + u.number if u.number else "See it")}</div>'
        for u in v.failed_upstream)
    numbers = "".join(
        f'<tr data-go="{u.key}"><td>{sym(u)}</td><td class="n">{esc(u.text)}</td>'
        f'<td>{name_of(u, web)}</td>'
        f'<td class="from">{origin_words(u, u.sheet, web)} →</td></tr>'
        for u in unique(v.uses.values()))
    listed = ". ".join(say(sheet, "eq", a, web) for a in eq.assumes)
    assumes = (f'<p><b>Assumes:</b> {listed}.</p>'
               if eq.assumes and not v.table else "")
    notes = "".join(f'<p class="note">{say(sheet, "note", n, web)}</p>'
                    for n in (eq.note, v.note) if n)
    again = ("<p><b>Same equation:</b> " + ", ".join(
        link(t, f"step {t.number} ({t.label.lower()})") for t in twins)
        + "</p>") if twins else ""
    feeds = ("<p><b>Goes into:</b> " + ", ".join(
        link(u, f"step {u.number} ({u.label.lower()})")
        for u in unique(v.used_by)) + "</p>") if v.used_by else ""

    shown = esc(v.text)  # a yes-or-no rule shows its numbers, not 1 or 0
    if v.verdict and not v.limit:
        middle = f'<span class="mid">{tex(v.equation.latex())}</span>'
        math_part = (f'<p class="math"><b>{esc(v.verdict)}</b>. '
                     f"<b>{'Met' if v.si else 'Not met'}.</b></p>")
        heading = "Source of the rule"
    elif v.limit:
        a, b, met, key = v.limit
        got, needs, gap = limit_words(v.limit)
        middle = f'<span class="mid">{tex(v.equation.latex())}</span>'
        math_part = (f'<p class="math"><b>{esc(a.label)}: {esc(got)}</b>. It must be '
                     f"{esc(needs)} ({esc(b.label.lower())}). It is {esc(gap)}. "
                     f"<b>{'Met' if met else 'Not met'}.</b></p>")
        heading = "Source of the rule"
    elif v.table:  # no equation: show the list and the row
        middle = '<span class="mid from-where">picked from a table</span>'
        math_part, heading = lookup(v, web), "Source of the pick rule"
    else:
        middle = f'<span class="mid">{tex(chr(92) + "displaystyle " + symbolic(v))}</span>'
        math_part = f'<div class="math">{worked_math(v)}</div>'
        heading = "Source of the equation"

    how = eq_origin(eq, v, sheet, web)
    if how and middle.endswith("</span>"):  # the source, under the equation
        middle = middle[:-len("</span>")] + how + "</span>"
    return f"""
<details class="step{' bad' if status == 'fail' else ''}" id="{v.key}">
  <summary>
    <span class="chev">›</span><span class="num">{v.number}</span>
    <span>{name_of(v, web)} {reuse}{code_tag(v)}{badges(sheet, v.symbol, v)}</span>
    {middle}
    <span class="val">{shown} {dot(status)}</span>
  </summary>
  <div class="body">
    {problems}{inherited}
    {why_line(sheet, v, web)}
    {math_part}
    <h4>Numbers used</h4>
    <table class="uses">{numbers}</table>
    <h4>{heading}</h4>
    <p>{source_line(eq.source, eq.where, sheet, web, eq.quote)}</p>
    {quotation(eq.quote, sheet, web)}
    {assumes}{notes}{again}{feeds}{passes}
    <details class="inner"><summary>Full citation and code line</summary>
      <p>{say(sheet, "eq", eq.name, web)}: {tex(eq.latex())}</p>
      {citation(eq.source, sheet, web)}
      <p class="cite">{esc(script)}, line {v.line}</p>
    </details>
    {team(sheet, v.symbol, v.label, web, v)}
  </div>
</details>"""


def input_row(v, sheet, script, web):
    unit = v.unit_text
    notes = ""
    if v.trial:
        notes += (f'<p class="note">Test value. The official value is '
                  f'{esc(v.official)} {esc(unit)}.</p>')
    if v.replaced:
        who = v.replaced.get("name") or "A teammate"
        notes += (
            f'<p class="note">{esc(who)} changed this official value on '
            f'{esc(v.replaced.get("date", ""))}. The script says '
            f'{esc(v.scripted)} {esc(unit)}. The source below supports the '
            'script value only.</p>')

    if v.link:
        other = v.link.sheet
        step = f"step {v.link.number}" if v.link.equation else "a starting value"
        title = script_link(other, v.link.key, web)
        evidence = (f"<p><b>From another script:</b> {title}, {step} "
                    f"({esc(v.link.label.lower())}).</p>")
        if v.web_link:
            evidence += (f'<p class="cite">The script itself says {esc(v.scripted)} '
                         f"{esc(unit)}.</p>")
    elif v.source:
        evidence = (f"<p>{source_line(v.source, '', sheet, web, v.quote)}</p>"
                    f"{quotation(v.quote, sheet, web)}"
                    f"{citation(v.source, sheet, web)}")
    else:
        evidence = "<p><b>No outside source.</b> The reason is above.</p>"
    if v.table:
        evidence = lookup(v, web) + evidence
    if csv_link(v, web):
        evidence += f"<p><b>CSV file:</b> {csv_link(v, web)}</p>"

    bounds = (f"<p><b>Could be</b> {v.bounds[0]} to {v.bounds[1]} "
              f"{esc(unit)}.</p>" if v.bounds else "")
    problems = "".join(check_card(c, v, web) for c in v.checks if not c.ok)
    problems += "".join(check_card(c, v, web) for c in v.checks
                        if c.ok and c.requirement)
    used = ", ".join(link(u, f"step {u.number}") for u in unique(v.used_by))
    tag = "" if v.source or v.link else " ours"
    manage = value_actions(v) if web and not sheet.id.startswith("tutorial/") else ""
    if v.tagged:
        said = f' {esc(v.tagged.get("text", ""))}' if v.tagged.get("text") else ""
        notes += (f'<p class="note">Marked as a fudge factor '
                  f'by {esc(v.tagged.get("name", ""))} on {esc(v.tagged.get("date", ""))}.{said}</p>')
    changed = ('<em class="tag test">test</em>' if v.trial else
               '<em class="tag">changed</em>' if v.replaced else "")
    status = v.status
    return f"""
<details class="step{' bad' if status == 'fail' else ''}" id="{v.key}">
  <summary>
    <span class="chev">›</span><span class="num">{sym(v)}</span>
    <span>{name_of(v, web)} {changed}{code_tag(v)}{badges(sheet, v.symbol, v)}</span>
    <span class="mid from-where{tag}">{origin_words(v, sheet, web)}</span>
    <span class="val">{esc(v.text)} {dot(status)}</span>
  </summary>
  <div class="body">
    {problems}{notes}
    {why_line(sheet, v, web)}
    {bounds}{evidence}
    <p><b>Goes into:</b> {used or "no step"}</p>
    <p class="cite">{esc(script)}, line {v.line}</p>
    {manage}
    {team(sheet, v.symbol, v.label, web, v)}
  </div>
</details>"""


def why_line(sheet, v, web):
    """The reason for a value. A click on it edits it on the website."""
    by = ""
    if v.reworded:
        name = v.reworded.get("name") or "someone"
        by = f'<p class="cite">Edited on the page by {esc(name)}, {esc(v.reworded.get("date", ""))}.</p>'
    return f'<div class="reason"><p class="why">{why_of(v, web)}</p>{by}</div>'


def value_actions(v):
    """The buttons that link a starting value, or move it in the list."""
    key = esc(v.symbol)
    buttons = ""
    if v.web_link or v.broken_link:
        buttons += (f'<button class="small" data-link="{key}">Change the link…</button>'
                    f'<button class="small" data-unlink="{key}">Remove the link</button>')
    elif v.link:
        return '<p class="cite">The code makes this link.</p>'
    else:
        buttons += (f'<button class="small" data-link="{key}">Take this from another '
                    "script…</button>")
    if not v.link:
        standard = v.group == "standard"
        words = "Move to judgment calls" if standard else "Move to standard values"
        buttons += (f'<button class="small" data-sort="{key}" '
                    f'data-trivial="{"" if standard else "1"}">{words}</button>')
        buttons += (f'<button class="small" data-tag="{v.symbol}" data-now="{v.tag}">'
                    "Unimportant or fudge factor…</button>")
    return f'<div class="acts manage">{buttons}</div>'


def input_list(sheet, script, web):
    """The starting values: the ones that the team tunes, then the standard ones."""
    groups = sheet.sorted_inputs()

    def rows(values):
        return "".join(input_row(v, sheet, script, web) for v in values)

    def heading(words, hint, values):
        return (f'<h4 class="sortline">{words} <span>{hint}</span></h4>{rows(values)}'
                if values else "")

    standard = groups["standard"]
    out = (heading("Judgment calls", "we choose or tune these", groups["judgment"])
           + heading("From other scripts", "another page computes these", groups["linked"]))
    if standard:
        out += ('<details class="standard" id="standard-inputs"><summary>'
                f'<span class="chev">›</span> Standard values · {len(standard)} '
                '<span class="q">constants, properties, and measured facts</span>'
                f"</summary>{rows(standard)}</details>")
    return out


def station(key, title, inside, hint=""):
    """One numbered part of a page. The left map lists each one by its title.

    hint: words or a button at the right end of the title line.
    """
    return (f'<section class="stn" id="{key}" data-title="{esc(title)}">'
            f'<h2 class="station">{esc(title)}{hint}</h2>{inside}</section>')


def group(key, number, title, question, side, rows, marks=""):
    return f"""
<details class="group" id="{key}">
  <summary>
    <span class="chev">›</span><span class="num">{number}</span>
    <span><span class="title">{title} {marks}</span>
          <span class="q">{question}</span></span>
    <span class="side">{side}</span>
  </summary>
  <div class="rows">{rows}</div>
</details>"""


# ---------------------------------------------------------------- top of page

def header(sheet, script, web=False):
    if sheet.versions:
        last = sheet.versions[-1]
        who = f" by {last['name']}" if last.get("name") else ""
        version = (f"Official values, version {sheet.version_number}, "
                   f"changed {last.get('date', '')}{who}")
    else:
        version = "Official values, version 1"
    get = (' <button class="small" data-download="">Download script</button>'
           if web else "")
    title = say(sheet, "title", sheet.said_title, web)
    subtitle = say(sheet, "subtitle", sheet.said_subtitle, web)
    return (f'<header><h1>{title}</h1>'
            f'<p class="sub">{subtitle}</p>'
            f'<p class="cite">{esc(script)} · {esc(version)}{get}</p></header>')


def test_bar(sheet):
    """The yellow bar that shows while a person tries other values."""
    changed = [v for v in sheet.all_inputs() if v.trial]
    if not changed:
        return ""
    items = "".join(
        f"<li>{esc(v.label)}: {esc(v.official)} → <b>{esc(v.given)}</b> "
        f"{esc(v.unit_text)}"
        + ("" if v.sheet is sheet else f" (in {esc(v.sheet.title)})") + "</li>"
        for v in changed)
    if any(v.code for v in sheet.values):
        items += ("<li><b>A red number is wrong for these values.</b> The browser "
                  "cannot compute it.</li>" if any(v.stale for v in sheet.values) else
                  "<li>Numbers that only the old code computes do not move.</li>")
    buttons = "<button data-reset>Back to official values</button>"
    if any(v.sheet is sheet for v in changed):
        buttons += "<button data-replace>Make these official…</button>"
    return (f'<div class="testbar"><b>Test mode.</b> The official values did '
            f'not change.<ul>{items}</ul><div class="acts">{buttons}</div></div>')


def check_state(c):
    return "pass" if c.ok else "accepted" if c.accepted else c.level


MARKS = {"fail": ("✗", "Failed"), "warn": ("!", "Warning"),
         "accepted": ("✓", "Accepted by a person"), "pass": ("✓", "Passed")}


def require_buttons(c, script_id="", can_edit=True, style=""):
    """Edit and Delete for one requirement of the team."""
    ident = esc(c.requirement.get("id", ""))
    extra = f' class="{style}"' if style else ""
    if script_id:
        extra += f' data-script="{esc(script_id)}"'
    edit = f'<button data-require-edit="{ident}"{extra}>Edit</button>' if can_edit else ""
    return f'{edit}<button data-resolve="{ident}" data-what="require"{extra}>Delete</button>'


def check_buttons(v, c, script_id):
    """Edit and Delete for one check of the script."""
    about = (f'class="small" data-item="{esc(v.symbol)}" data-check="{esc(c.label)}" '
             f'data-script="{esc(script_id)}" data-name="{esc(c.title or c.label)}"')
    return (f"<button data-check-edit {about}>Edit</button>"
            f"<button data-check-drop {about}>Delete</button>")


def same_kind(entries):
    """Checks with a title "<subject>: <what>" that other subjects have too.

    entries: (title, anything). Returns [(subjects, whats, {(subject, what): anything})],
    one table for each set of subjects that share a check. It needs two subjects
    and three checks, so a single pair stays in the list.
    """
    parts = []
    for title, item in entries:
        subject, mark, what = str(title).partition(": ")
        if mark and subject and what:
            parts.append((subject, what, item))
    shared = {}
    for subject, what, _ in parts:
        shared.setdefault(what, set()).add(subject)
    groups = []  # sets of subjects, joined when two sets have a subject in common
    for subjects in (s for s in shared.values() if len(s) > 1):
        joined = set(subjects)
        for g in [g for g in groups if g & joined]:
            joined |= g
            groups.remove(g)
        groups.append(joined)
    tables = []
    for g in groups:
        mine = [p for p in parts if p[0] in g]
        subjects = list(dict.fromkeys(p[0] for p in mine))
        whats = list(dict.fromkeys(p[1] for p in mine))
        cells = {(s, w): item for s, w, item in mine}
        if len(cells) >= 3 and len(cells) == len(mine):
            tables.append((subjects, whats, cells))
    return tables


def check_table(subjects, whats, cells):
    """One table: a row for each check, a column for each subject."""
    head = "".join(f"<th>{esc(s)}</th>" for s in subjects)
    body = ""
    for w in whats:
        row = f"<th>{esc(w[:1].upper() + w[1:])}</th>"
        for s in subjects:
            row += cells.get((s, w), '<td class="none">—</td>')
        body += f"<tr>{row}</tr>"
    cols = '<col class="first">' + f'<col style="width:{72 / len(subjects):.3g}%">' * len(subjects)
    return (f'<div class="ctable-wrap"><table class="ctable"><colgroup>{cols}</colgroup>'
            f'<thead><tr><th></th>{head}</tr></thead>'
            f"<tbody>{body}</tbody></table></div>")


def check_list(sheet, web=False, page_id=""):
    """Every check of a script in one list: the problems first.

    page_id: give it on a page that is not the script, so a row opens the script.
    """
    rank = list(MARKS)
    listed = []  # (title, the row, the cell of a table)
    practice = sheet.id.startswith("tutorial/")  # the story needs its checks
    found = list(enumerate(sheet.every_check()))  # the number is the place in the script
    for place, (v, c) in sorted(found, key=lambda f: rank.index(check_state(f[1][1]))):
        kind = check_state(c)
        edit = web and not page_id  # on the Checks page a name is a link
        what, now, rule = headline(c, edit), "", ""
        if c.requirement:
            what = name_of(v, edit) if v else esc(c.label)
            now, rule = c.got, c.expected
            if not c.got:
                rule = c.if_not
        elif c.diff is not None:
            what, now = check_name(c, edit), c.got
            rule = f"{c.expected} ±{c.within * 100:.3g}%"
            if c.verdict:
                now, rule = c.verdict, ""
        if c.accepted:
            rule += f" · accepted by {c.accepted.get('name', '')}"
        risk = ('<em class="tag warn" data-tip="The uncertain starting values can '
                'make this miss.">can miss</em>' if c.risk else "")
        if v is None:
            go = ""
        elif page_id:
            go = f' data-open="{esc(page_id)}" data-key="{v.key}"'
        else:
            go = f' data-go="{v.key}"'
        name = f'<a href="#/s/{esc(page_id)}">{what}</a>' if page_id else what
        if c.edited:
            name += f' <em class="tag" data-tip="The script says {esc(c.label)}: {esc(c.script_limit)}">edited</em>'
        mark, words = MARKS[kind]
        acts = ""
        if web and c.reference is not None:
            acts = "" if practice else check_buttons(v, c, sheet.id)
        elif web and c.requirement:
            acts = require_buttons(c, sheet.id, v is not None, "small")
        if acts:
            acts = f'<span class="rowacts">{acts}</span>'
        row = (f'<li class="{kind}"{go}><i class="mark {kind}" data-tip="{words}">{mark}</i>'
               f'<span class="what">{name} {risk}</span>'
               f'<span class="now">{esc(now)}</span>'
               f'<span class="rule">{esc(rule)}</span>{acts}</li>')
        cell = (f'<td class="{kind}"{go}><span class="line"><i class="mark {kind}" data-tip="{words}">{mark}</i> '
                f'<span class="now">{esc(now)}</span></span> {risk}'
                + (f'<span class="rule">{esc(rule)}</span>' if rule else "")
                + (f'<em class="tag">edited</em>' if c.edited else "") + f"{acts}</td>")
        title = "" if c.requirement else (c.title or c.label)
        listed.append((title, (row, cell), place))
    # a table keeps the order of the script, so its columns do not move when a check fails
    tables = same_kind([(title, pair) for title, pair, _ in sorted(listed, key=lambda e: e[2])])
    grid, taken = "", set()
    for subjects, whats, cells in tables:
        grid += check_table(subjects, whats, {k: pair[1] for k, pair in cells.items()})
        taken |= {id(pair) for pair in cells.values()}
    rows = "".join(pair[0] for _, pair, _ in listed if id(pair) not in taken)
    editable = " editable" if web and (page_id or "rowacts" in rows) else ""
    return grid + (f'<ul class="checklist{editable}">{rows}</ul>' if rows else "")


def verdict(sheet, web=False):
    found = sheet.every_check()
    bad = [(v, c) for v, c in found if not c.ok and not c.accepted]
    accepted = [(v, c) for v, c in found if c.accepted]
    missed = sum(bool(c.requirement) for _, c in bad)
    fails = sum(c.level == "fail" and not c.requirement for _, c in bad)
    warns = len(bad) - fails - missed
    advice = ""
    unmet = f"{many(missed, 'requirement')} not met." if missed else ""
    if fails:
        kind, words = "fail", f"{many(fails, 'check')} failed. {unmet}".strip()
        stop = [v.label.lower() for v in sheet.answers if in_doubt(v)]
        go_on = [v.label.lower() for v in sheet.answers if not in_doubt(v)]
        if stop:
            advice += f"<p><b>Do not use:</b> {esc(', '.join(stop))}.</p>"
        if go_on:
            advice += ("<p><b>Not touched by the failure:</b> "
                       f"{esc(', '.join(go_on))}.</p>")
    elif missed:
        kind, words = "fail", unmet
    elif warns:
        kind, words = "warn", f"No check failed. Read the {many(warns, 'warning')}."
    elif accepted:
        kind, words = "accepted", (f"No open problems. A person accepted "
                                   f"{many(len(accepted), 'check')}.")
    elif found:
        kind, words = "pass", f"All {many(len(found), 'check')} passed."
    else:
        kind, words = "warn", "This script has no checks."
    add = ('<button class="small" data-require>+ Add requirement</button>'
           if web else "")
    hidden = sum(c.level == "warn" and not c.requirement for _, c in bad)
    if web and hidden and not sheet.id.startswith("tutorial/"):
        # The script page hides warnings until a person asks for them.
        add = (f'<button class="small" data-warnings><span class="off">Show '
               f'{many(hidden, "warning")}</span><span class="on">Hide warnings</span>'
               '</button> ') + add
    signed = sum(any(ok for _, ok in sheet.signoffs(v)) and not v.in_test
                 for v in sheet.values)
    broken = sum(c.label == "Units do not match" for _, c in found)
    trust = (f"Each equation here is the exact text that the code computed. "
             f"Units agree in {len(sheet.steps) - broken} of "
             f"{len(sheet.steps)} steps. Signed off: {signed} of "
             f"{len(sheet.values)} values (optional).")
    if kind == "warn" and words.startswith("No check failed. "):
        words = f'No check failed.<span class="warntext"> {words[17:]}</span>'
    return (f'<section class="verdict {kind}"><b>{words}</b>{check_list(sheet, web)}'
            f'{advice}{add}</section>{open_callouts(sheet)}<p class="trust">{trust}</p>')


def legacy_note(sheet):
    """What the page says about an old script and its template."""
    old = sheet.legacy
    if not old:
        return ""
    if old["error"]:
        return ('<div class="check warn legacy"><b>The old code did not run '
                "here, so nothing is compared.</b> All numbers come from the "
                f"template only. <code>{esc(old['error'])}</code></div>")
    same = sum(v.matches is True for v in sheet.values)
    differ = sum(v.matches is False for v in sheet.values)
    only = sum(bool(v.code) for v in sheet.values)
    rest = len(sheet.values) - same - differ - only
    skipped = ("<p>Figures that did not show: "
               f"{esc(', '.join(old['skipped']))}.</p>" if old["skipped"] else "")
    return (f'<div class="check {"fail" if differ else "pass"} legacy">'
            "<b>Old script with a template.</b> showwork ran the code and "
            f"compared. Same as the code: <b>{same}</b>. Different: "
            f"<b>{differ}</b>. Only in the code: <b>{only}</b>. Not compared: "
            f"<b>{rest}</b>.{skipped}</div>")


def result_card(v, sheet, first, official):
    around = sheet.spread(v)
    spread = (f'<span class="range">range {short(around[0])} to '
              f'{short(around[1])}</span>' if around else "")
    classes = "result" + (" bad" if in_doubt(v) else " miss" if v.missed else "") + (
        " selected" if first else "")
    warned = not is_bad(v) and any(
        x.status == "warn" for x in v.history() + [v])
    flag = (f'<span class="flag">{dot("warn")}rests on a warning</span>'
            if warned else "")
    if not is_bad(v) and v.leans_on_accept:
        flag += (f'<span class="flag accepted">{icon("accept")}rests on an '
                 "accepted check</span>")
    was = ""
    if official and v.in_test:
        before = official.value(v.symbol)
        if before.text != v.text:
            was = f'<span class="was">official: {esc(before.text)}</span>'
    listed = '<span class="range">from a table</span>' if v.table else ""
    if v.saved and v.sheet.saved:
        listed += '<span class="range">from the CSV</span>'
    listed += "".join(f'<span class="range unmet">must be {esc(c.expected)}</span>'
                      for c in v.missed if c.expected)
    return (f'<button class="{classes}" data-trace="{v.key}">'
            f'<span class="name">{name_of(v, v.sheet is sheet)}</span>'
            f'<span class="value">{fmt(v.shown)}<small>{esc(v.unit_text + v.also_text)}'
            f'</small></span>{listed}{was}{spread}{flag}</button>')


def range_note(sheet):
    unknown = unique(u for v in sheet.answers for u in sheet.uncertain(v))
    if not unknown:
        return ""
    items = []
    for u in unknown:
        words = f"{u.label.lower()} ({u.bounds[0]} to {u.bounds[1]}"
        words += f" {u.unit_text})" if u.unit_text else ")"
        items.append(link(u, words) if u.sheet is sheet
                     else esc(f"{words} in {u.sheet.title}"))
    return f'<p class="trust">The ranges come from: {", ".join(items)}.</p>'


# ---------------------------------------------------------------- trace

def trace(answer, web=False):
    """Only the values that lead to one answer. Left to right.

    A short chain shows each value as a box. A long chain shows only the
    computed values, and lists the starting values inside each box.
    """
    chain = answer.history() + [answer]
    compact = len(chain) > 9
    nodes = sorted(
        (v for v in chain if v.equation or v.code or not compact),
        key=lambda v: (bool(v.equation or v.code), int(v.key.lstrip("ins"))))
    shown = set(nodes)

    def feeding(v):
        return [u for u in unique(v.uses.values()) if u in shown]

    depth = {}
    for v in nodes:
        depth[v] = 1 + max((depth[u] for u in feeding(v)), default=-1)
    last = depth[answer]
    for v in reversed(nodes):  # put each box next to the first box that needs it
        users = [depth[u] for u in v.used_by if u in shown]
        depth[v] = min(users) - 1 if users else last
    columns = [[v for v in nodes if depth[v] == d] for d in range(last + 1)]

    roomy = len(columns) <= 4

    def number(v):
        return f"{v.number_text} {v.unit_text}".strip()

    def starts_of(v):
        if not compact:
            return []
        return [u for u in unique(v.uses.values()) if not (u.equation or u.code)]

    def cited(v):
        """A starting value names its script, file or source, with a link."""
        if v.equation or v.code or compact:
            return ""
        if v.link:
            return "from " + script_link(v.link.sheet, v.link.key, web)
        if v.saved and v.sheet.saved and csv_link(v, web):
            return "from " + csv_link(v, web)
        if v.source:
            words = esc(v.source.short)
            return source_open(v.source, v.quote, web, words) or words
        return ""

    def lines_of(v):
        """About how many lines of text the box holds."""
        extra = v.also_text.strip()
        starts = starts_of(v)
        count = (bool(extra) + bool(v.table) + bool(cited(v)) + 1 * bool(cited(v) and not roomy)
                 + (1 + (2 < len(starts) <= 4) if starts else 0))
        if roomy:
            return count + 1 + -(-len(v.label) * 6 // (wide - 16))
        return count + 2

    # The longest number sets the width. A symbol goes beside it in a wide box.
    longest = max(len(number(v)) + (len(v.symbol) + 3 if roomy else 0) for v in nodes)
    wide, gap_x = ((min(max(160, 7 * longest + 24), 240), 48) if roomy
                   else (min(max(120, 7 * longest + 14), 150), 24))

    def height_of(v):
        return max(56 if roomy else 58, 16 * lines_of(v) + 14)

    # Each row has the height of the largest box. A small box sits in its middle.
    tall, gap_y = max(height_of(v) for v in nodes), 12
    height = max(len(c) for c in columns) * (tall + gap_y) - gap_y
    spot = {}

    def place(column, index):
        top = (height - len(column) * (tall + gap_y) + gap_y) / 2
        for row, v in enumerate(column):
            spot[v] = (index * (wide + gap_x), top + row * (tall + gap_y))

    for i, column in enumerate(columns):
        place(column, i)
    for _ in range(4):  # move each box near its neighbors
        for i, column in enumerate(columns):
            def middle(v):
                near = feeding(v) + [u for u in v.used_by if u in shown]
                return sum(spot[n][1] for n in near) / max(len(near), 1)
            column.sort(key=middle)
            place(column, i)

    lines, boxes = [], []
    for v in nodes:
        for u in feeding(v):
            x1, y1 = spot[u][0] + wide, spot[u][1] + tall / 2
            x2, y2 = spot[v][0], spot[v][1] + tall / 2
            bend = (x2 - x1) / 2
            lines.append(
                f'<path data-a="{u.key}" data-b="{v.key}" d="M{x1:.0f},{y1:.0f} '
                f'C{x1 + bend:.0f},{y1:.0f} {x2 - bend:.0f},{y2:.0f} '
                f'{x2:.0f},{y2:.0f}"/>')
    for v in nodes:
        x, y = spot[v]
        kind = "calc" if v.equation or v.code else "input"
        if v.status == "fail":
            kind += " fail"
        elif v.failed_upstream:
            kind += " tainted"
        if v is answer:
            kind += " answer"
        if roomy:
            words = (f"<small>{esc(v.label)}</small>"
                     f"<span>{sym(v)} = {esc(number(v))}</span>")
        else:  # two lines, so that a long unit fits
            words = f"<span>{sym(v)}</span><b>{esc(number(v))}</b>"
        if v.also_text:  # its own line, so that it does not stick out
            words += f'<small class="extra">{esc(v.also_text.strip())}</small>'
        if v.table:
            words += '<small class="tbl">from a table</small>'
        if v.saved and v.sheet.saved:
            words += '<small class="tbl">from the CSV</small>'
        if cited(v):
            words += f'<small class="tbl how">{cited(v)}</small>'
        starts = starts_of(v)
        if starts:
            names = (", ".join(tex(name_tex(u.symbol)) for u in starts)
                     if len(starts) <= 4 else f"{len(starts)} starting values")
            words += f'<small class="starts">+ {names}</small>'
        history = " ".join([v.key] + [u.key for u in v.history()])
        boxes.append(
            f'<div class="node {kind}" data-id="{v.key}" data-chain="{history}" '
            f'data-go="{v.key}" data-tip="{esc(v.label)} ({esc(origin(v))})" '
            f'style="left:{x:.0f}px;top:{y + (tall - height_of(v)) / 2:.0f}px;'
            f'width:{wide}px;height:{height_of(v)}px">{words}</div>')
    width = len(columns) * (wide + gap_x) - gap_x
    legend = ('"+" lists the starting values of a box.' if compact else
              '<i class="key input"></i> starting value &nbsp; '
              '<i class="key calc"></i> computed')
    return (f'<div class="scroll"><div class="map" style="width:{width}px;'
            f'height:{height:.0f}px"><svg width="{width}" height="{height:.0f}">'
            f'{"".join(lines)}</svg>{"".join(boxes)}</div></div>'
            f'<p class="legend">{legend}<span>Click a box to open its math.'
            '</span></p>')


def traces(sheet, web=False):
    panels = []
    for i, v in enumerate(sheet.answers):
        hidden = "" if i == 0 else " hidden"
        panels.append(
            f'<div class="trace" data-for="{v.key}"{hidden}>'
            f'<p class="trace-title">How the code got the '
            f'<b>{esc(v.label.lower())}</b></p>{trace(v, web)}</div>')
    return '<div class="traces">' + "".join(panels) + "</div>"


def equation_list(sheet, web=False):
    rows = []
    for eq, steps in sorted(sheet.equations(), key=lambda p: -len(p[1])):
        uses = "".join(
            f"<li>{link(s, f'Step {s.number}')} computes {sym(s)}. "
            f"{why_of(s, web)}</li>" for s in steps)
        rows.append(
            f'<div class="eq"><div>{tex(eq.latex())}</div>'
            f'<p><b>{say(sheet, "eq", eq.name, web)}</b> · used {len(steps)}× · '
            f'{say(sheet, "source", eq.source.short, web)}</p><ul>{uses}</ul></div>')
    return "".join(rows)


# ---------------------------------------------------------------- test tools

def tool(key, title, hint, inside):
    return (f'<details class="tool" id="{key}"><summary>'
            f'<span class="chev">›</span><b>{title}</b><span class="q">{hint}'
            f'</span></summary><div class="inside">{inside}</div></details>')


def trial_boxes(sheet):
    """One number box for each starting value, in this script and earlier ones."""
    inputs = sheet.all_inputs()
    chained = any(v.sheet is not sheet for v in inputs)

    def boxes(values):
        parts, last = [], None
        for v in sorted(values, key=lambda v: v.sheet is not sheet):
            if chained and v.sheet is not last:
                parts.append(f"<h4>{esc(v.sheet.title)}</h4>")
                last = v.sheet
            official = v.official if v.trial else v.given
            parts.append(
                f'<label class="{"changed" if v.trial else ""}">'
                f'<span>{sym(v)} {esc(v.label)}</span>'
                f'<input type="number" step="any" data-ref="{esc(v.ref)}" '
                f'value="{esc(v.given)}" data-official="{esc(official)}">'
                f'<i>{esc(v.unit_text)}</i></label>')
        return "".join(parts)

    tuned = [v for v in inputs if v.group == "judgment"]
    standard = [v for v in inputs if v.group != "judgment"]
    out = boxes(tuned)
    if standard:
        out += ('<details class="standard" id="standard-trials"'
                + (" open" if any(v.trial for v in standard) else "")
                + f'><summary><span class="chev">›</span> Standard values · '
                f"{len(standard)}</summary>{boxes(standard)}</details>")
    return out


def sweep_controls(sheet):
    # A sweep needs the math. A number from old code cannot move.
    moving = [v for v in sheet.steps if v.equation and sheet.movable(v)]
    if not moving or not sheet.all_inputs():
        return ("<p>A sweep needs an equation. This script has none that it can "
                "move.</p>")
    answers = [v for v in sheet.answers if v in moving] or moving[-1:]
    others = [v for v in moving if v not in answers]

    def options(values):
        return "".join(f'<option value="{esc(v.symbol)}">{esc(v.label)}</option>'
                       for v in values)

    choices = []
    for v in sorted(sheet.all_inputs(), key=lambda v: v.group != "judgment"):
        if v.bounds:
            low, high = v.bounds
        elif v.given:
            low, high = sorted((float(f"{v.given * 0.7:.3g}"),
                                float(f"{v.given * 1.3:.3g}")))
        else:
            low, high = -1, 1
        where = "" if v.sheet is sheet else f" ({v.sheet.title})"
        choices.append({"ref": v.ref, "label": v.label + where,
                        "unit": v.unit_text, "low": low, "high": high,
                        "uncertain": bool(v.bounds)})
    data = json.dumps(choices).replace("<", "\\u003c")
    return (
        '<div class="sweep"><p>Show how <select name="output">'
        f'<optgroup label="Answers">{options(answers)}</optgroup>'
        f'<optgroup label="Other steps">{options(others)}</optgroup>'
        "</select> changes with:</p>"
        '<div class="sweep-rows"></div>'
        '<div class="acts"><button data-add-range>+ another input</button>'
        '<label class="check-line" hidden>Show two inputs as '
        '<select name="shape"><option value="">two charts</option>'
        '<option value="together">one chart with several lines</option>'
        '<option value="surface">a 3D surface</option></select></label>'
        '<label class="check-line">Points <input type="number" name="points" '
        'min="2" max="2001" step="1" placeholder="41" title="More points make '
        'a finer line and a slower sweep. A 3D surface uses this for each side, '
        'up to 101."></label>'
        '<button data-run class="primary">Run sweep</button></div>'
        '<p class="err"></p><div class="charts"></div>'
        f'<script type="application/json" class="sweep-inputs">{data}</script>'
        "</div>")


# ---------------------------------------------------------------- figures, data

def figure_cards(sheet, script, web=False):
    if not sheet.figures:
        return ""
    import showwork_words
    cards = []
    for f in sheet.figures:
        if f["traced"]:
            tag = ('<em class="tag signed" data-tip="The equations on this page '
                   'draw this figure. It cannot disagree with them.">from the '
                   "equations</em>")
        else:
            tag = ('<em class="tag" data-tip="The code of the script made these '
                   'numbers. showwork did not check them.">from the code</em>')
        where = ("Drawn with matplotlib" if f["kind"] == "image"
                 else f"{esc(script)}, line {f['line']}" if f["line"]
                 else "Set up in the template")
        note = (f'<p class="note">{say(sheet, "figure", f["note"], web)}</p>'
                if f["note"] else "")
        title = say(sheet, "figure", f["title"], web)
        drawn, words = showwork_words.figure(sheet, f)
        drawn["title"] = sheet.say("figure", f["title"])
        if can_edit(sheet, web):
            drawn.update(words=words, script=sheet.id)
        data = json.dumps(drawn).replace("<", "\\u003c")
        cards.append(
            f'<div class="figure"><h3>{title} {tag}</h3>{note}'
            f'<div class="draw"></div><p class="cite">{where}</p>'
            f'<script type="application/json" class="figure-data">{data}</script>'
            "</div>")
    return station("figures", "Figures", "".join(cards))


def how_we_know_words(v, web):
    """how_we_know() as HTML."""
    if v.equation or v.code or v.link:
        return esc(how_we_know(v))
    return origin_words(v, v.sheet, web) if v.source or v.why else "our choice"


def how_we_know(v):
    if v.equation:
        return f"step {v.number}"
    if v.code:
        return f"step {v.number}, from the code"
    if v.link:
        return f"from {v.link.sheet.title}"
    return v.source.short if v.source else v.why or "our choice"


def all_numbers(sheet, web=False):
    """Each value of the run in one table, ready to save as a CSV file."""
    checks = {"fail": "failed", "warn": "warning", "pass": "passed",
              "accepted": "accepted by hand"}
    head = ["Symbol", "Name", "Value", "Unit", "How we know it", "Check"]

    def cell(text, exact=None, number=False, inside=None):
        kind = ' class="n"' if number else ""
        return (f'<td{kind} data-v="{esc(text if exact is None else exact)}">'
                f'{esc(text) if inside is None else inside}</td>')

    rows = "".join(
        "<tr>" + cell(v.symbol) + cell(v.label, inside=name_of(v, web))
        + cell(v.number_text, f"{v.shown:.12g}", True) + cell(v.unit_text)
        + cell(how_we_know(v), inside=how_we_know_words(v, web))
        + cell(checks.get(v.status, "")) + "</tr>"
        for v in [v for group in sheet.sorted_inputs().values() for v in group]
        + sheet.steps)
    table = ('<div class="data"><div class="data-scroll"><table><thead><tr>'
             + "".join(f"<th>{h}</th>" for h in head)
             + f"</tr></thead><tbody>{rows}</tbody></table></div>"
             f'<button class="small" data-csv="{esc(sheet.title)}">Download CSV'
             "</button></div>")
    printed = ""
    if sheet.printed.strip():
        printed = tool("printed", "What the script printed", "The text output "
                       "of the code.",
                       f'<pre class="code">{esc(sheet.printed.strip())}</pre>')
    return station("data", "Data", tool(
        "numbers", "All numbers in one table",
        f"{many(len(sheet.values), 'value')} from this run.", table) + printed)


# ---------------------------------------------------------------- old versions

def past_versions(sheet):
    if not sheet.versions:
        return ""
    blocks = []
    for i, r in reversed(list(enumerate(sheet.versions))):
        old = r.get("archive", {})
        signed = old.get("signoffs", [])
        who = r.get("name") or "a teammate"
        reason = f" Reason: {r['reason']}" if r.get("reason") else ""
        signed_items = "".join(
            f"<li>{avatar.who(name)} signed off on {esc(label)} = {esc(value)} "
            f"· {esc(date)}</li>" for name, label, value, date in signed)
        changes = "".join(
            f"<tr><td>{esc(label)}</td><td>{esc(was)}</td><td>→ {esc(now)}</td></tr>"
            for label, was, now in r.get("changes", []))
        answers = "".join(
            f'<tr><td>{esc(label)}</td><td class="n">{esc(value)}'
            f'{"" if usable else " (failed a check)"}</td></tr>'
            for label, value, usable in old.get("answers", []))
        inputs = "".join(
            f'<tr><td>{esc(label)}</td><td class="n">{esc(value)}</td></tr>'
            for label, value in old.get("inputs", []))
        passed = "".join(
            f"<li>{avatar.who(name)} accepted “{esc(check)}” on {esc(label)}: "
            f"{esc(why)} · {esc(date)}</li>"
            for name, label, check, why, date in old.get("accepted", []))
        inside = (
            "<h4>What was signed off</h4>"
            + (f"<ul>{signed_items}</ul>" if signed_items
               else "<p>Nothing was signed off.</p>")
            + (f"<h4>Checks accepted by hand</h4><ul>{passed}</ul>" if passed else "")
            + f"<h4>What changed after it</h4><table>{changes}</table>"
            + f"<h4>Answers in this version</h4><table>{answers}</table>"
            + '<details class="inner"><summary>All starting values in this '
              f"version</summary><table>{inputs}</table></details>")
        blocks.append(group(
            f"v{i + 1}", f"v{i + 1}", f"Version {i + 1}, archived",
            esc(f"Replaced {r.get('date', '')} by {who}.{reason}"),
            many(len(signed), "sign-off"), inside))
    return station("versions", "Past versions",
                   f'<div class="groups">{"".join(blocks)}</div>')


# ---------------------------------------------------------------- the page

def body(sheet, script, web=False, official=None):
    """The page of one script, without the <html> around it."""
    inputs = sheet.inputs
    tuned = sum(v.group == "judgment" for v in inputs)
    linked = sum(bool(v.link) for v in inputs)
    side = f"{many(len(inputs), 'value')}, {many(tuned, 'judgment call')}"
    if linked:
        side += f", {linked} from another script"
    groups = [group(
        "inputs", "0", "Starting values",
        "What did we choose, take from another script, or look up?", side,
        input_list(sheet, script, web))]
    for i, section in enumerate(sheet.sections, 1):
        keys = [v for v in section.steps if v.key_result] or section.steps[-1:]
        worst = ("fail" if any(is_bad(v) for v in section.steps)
                 else "warn" if any(v.status == "warn" for v in section.steps)
                 else "")
        side = " &nbsp; ".join(
            f"{name_of(v, web)} <b>{esc(v.text)}</b>" for v in keys)
        item = f"section:{section.title}"
        rows = "".join(step_row(v, sheet, script, web) for v in section.steps)
        groups.append(group(
            f"sec{i}", i, say(sheet, "section", section.title, web),
            say(sheet, "question", section.question, web),
            f"{side} {dot(worst)}",
            rows + team(sheet, item, sheet.say("section", section.title), web),
            badges(sheet, item)))
    groups.append(group(
        "equations", "Σ", "All equations",
        "Which equations did the code use, and how often?",
        many(len(sheet.equations()), "equation"), equation_list(sheet, web)))

    answers = ""
    if sheet.answers:
        cards = "".join(result_card(v, sheet, i == 0, official)
                        for i, v in enumerate(sheet.answers))
        answers = station(
            "answers", "Answers",
            f'<div class="results">{cards}</div>{range_note(sheet)}{traces(sheet, web)}',
            " <span>click one to trace it</span>")

    tools = ""
    if web:
        tools = station(
            "experiment", "Experiment",
            tool("trial", "Try other values", "Change a number and see each "
                 "answer move.", f'<div class="boxes">{trial_boxes(sheet)}</div>')
            + tool("sweep", "Sweep", "Draw an answer across a range of one or "
                   "more inputs.", sweep_controls(sheet)),
            " <span>nothing here changes the official values</span>")

    talk = team(sheet, "", sheet.title, web)
    if talk:
        talk = station("talk", "Comments on this script", talk)

    return (header(sheet, script, web) + legacy_note(sheet) + saved_note(sheet, web)
            + (test_bar(sheet) if web else "")
            + '<section class="stn" id="summary" data-title="Checks and callouts">'
            + verdict(sheet, web) + "</section>"
            + answers + figure_cards(sheet, script, web) + tools
            + all_numbers(sheet, web)
            + station("steps", "Every step, in order",
                      f'<div class="groups" id="walk">{"".join(groups)}</div>',
                      ' <button id="all">Open all</button>')
            + talk + past_versions(sheet))


def render(sheet, script):
    """One page in one file, for a run on your own computer."""
    avatar.use(sheet.run.records if sheet.run else [])
    css = (SITE / "style.css").read_text(encoding="utf-8")
    js = "\n".join((SITE / name).read_text(encoding="utf-8")
                   for name in ("report.js", "chart.js", "plot3d.js",
                                "figures.js"))
    # Each file starts with 'use strict'. Together, one is enough.
    when = datetime.now().strftime("%d %b %Y, %H:%M")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(sheet.title)}</title>
<link rel="stylesheet" href="{KATEX}.css">
<script defer src="{KATEX}.js"></script>
<style>{css}</style>
</head>
<body>
<main>
{body(sheet, script)}
<p class="cite">Made {when}</p>
</main>
<script>{js}</script>
<script>addEventListener('load', () => drawReport(document));</script>
</body>
</html>
"""
