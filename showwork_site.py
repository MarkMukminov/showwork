"""What the website asks Python to do. This file has no browser code.

Everything here is fixed code. No AI runs on the website.
"""
import json
import math
import posixpath
import secrets
from datetime import datetime, timezone
from pathlib import Path

import showwork
import showwork_avatar as avatar
import showwork_marks as callout
import showwork_page as page
import showwork_lint
import showwork_notes
import showwork_quests as quest_list
import showwork_reports as bugs
from showwork import fmt, parse_unit
from showwork_characters import CHARACTERS

ROOT = Path(__file__).resolve().parent

# Scripts in this folder belong to the Tutorial page. The other pages leave
# them out, and the browser never sends their saves to GitHub.
PRACTICE = "tutorial/"
MAIN_PRACTICE = PRACTICE + "ebike"


def new_run(trial=None):
    """Read the folder, and learn who has which character."""
    run = showwork.Run(ROOT, trial)
    avatar.use(run.records)
    return run


def load(script_id, trial=None):
    return new_run(trial).load(script_id)


def load_all(practice=False):
    """(id, sheet, error) for each script. A broken script stops only itself.

    practice: True gives the tutorial scripts, False gives the real ones.
    """
    run = new_run()
    found = []
    for script_id in run.scripts():
        if script_id.startswith(PRACTICE) != practice:
            continue
        try:
            found.append((script_id, run.load(script_id), ""))
        except Exception as error:  # show it on the page, for any bug
            found.append((script_id, None, f"{type(error).__name__}: {error}"))
    return found


def state(sheet):
    """('fail' | 'warn' | 'accepted' | 'pass', a few words)."""
    checks = [c for v in sheet.values for c in v.checks]
    bad = [c for c in checks if not c.ok and not c.accepted]
    fails = sum(c.level == "fail" for c in bad)
    if fails:
        return "fail", f"{page.many(fails, 'check')} failed"
    if bad:
        return "warn", page.many(len(bad), "warning")
    accepted = sum(bool(c.accepted) for c in checks)
    if accepted:
        return "accepted", f"{page.many(accepted, 'check')} accepted by hand"
    if checks:
        return "pass", "All checks passed"
    return "warn", "No checks"


def callout_counts(sheet):
    """Icons for the open flags and callouts of a script."""
    closed = sheet.closed()
    found = [c.level for v in sheet.values for c in v.checks if c.flag]
    found += [r.get("kind") for r in sheet.records
              if r["type"] == "comment" and r.get("kind") in callout.CALLOUTS
              and r["id"] not in closed]
    return "".join(
        f'<span class="tag">{callout.icon(k)}{found.count(k)}</span>'
        for k in ("fail", "warn", *callout.CALLOUTS) if k in found)


def used_scripts(sheet):
    return page.unique(v.link.sheet for v in sheet.inputs if v.link)


# ---------------------------------------------------------------- pages

def card(script_id, sheet, error):
    esc = page.esc
    if not sheet:
        return (f'<a class="card broken" href="#/s/{esc(script_id)}">'
                f"<b>{esc(posixpath.basename(script_id))}.py</b>"
                f'<span class="state">This script did not run.</span>'
                f"<pre>{esc(error)}</pre></a>")
    kind, words = state(sheet)
    signed = sum(any(ok for _, ok in sheet.signoffs(v)) for v in sheet.values)
    comments = sum(r["type"] == "comment" for r in sheet.records)
    facts = [f"version {sheet.version_number}",
             f"{signed} of {len(sheet.values)} signed off"]
    if comments:
        facts.append(page.many(comments, "comment"))
    uses = ", ".join(other.title for other in used_scripts(sheet))
    uses = f'<span class="cite">Takes numbers from: {esc(uses)}</span>' if uses else ""
    return (f'<a class="card" href="#/s/{esc(script_id)}">'
            f"<b>{esc(sheet.title)}</b>"
            f'<span class="q">{esc(sheet.subtitle)}</span>'
            f'<span class="state">{page.dot(kind)}{esc(words)} '
            f'{callout_counts(sheet)}</span>'
            f'<span class="cite">{esc(" · ".join(facts))}</span>{uses}</a>')


def home():
    folders = {}
    for script_id, sheet, error in load_all():
        folders.setdefault(posixpath.dirname(script_id), []).append(
            card(script_id, sheet, error))
    blocks = "".join(
        f"<h2>{page.esc(name or 'No folder')} <span>"
        f"{page.many(len(cards), 'script')}</span></h2>"
        f'<div class="cards">{"".join(cards)}</div>'
        for name, cards in sorted(folders.items()))
    return ("<header><h1>Team calculations</h1>"
            '<p class="sub">Open a script to check its math and its sources.</p>'
            '<p><a class="button" href="#/tutorial">New here? Take the tutorial →</a></p>'
            f"</header>{blocks or '<p>No scripts yet.</p>'}")


def chain_map(practice=False):
    """Each script as a box. An arrow shows numbers that move between two."""
    found = load_all(practice)
    sheets = {script_id: s for script_id, s, _ in found if s}
    passed = {}  # (from id, to id) -> symbols
    for script_id, sheet in sheets.items():
        for v in sheet.inputs:
            if v.link:
                passed.setdefault((v.link.sheet.id, script_id), []).append(v)

    column = {}

    def depth(script_id):
        if script_id not in column:
            column[script_id] = 1 + max(
                (depth(a) for a, b in passed if b == script_id), default=-1)
        return column[script_id]

    for script_id in sheets:
        depth(script_id)
    columns = {}
    for script_id in sheets:
        columns.setdefault(column[script_id], []).append(script_id)

    wide, tall, gap_x, gap_y = 220, 84, 170, 24
    spot = {sid: (c * (wide + gap_x), row * (tall + gap_y))
            for c, ids in columns.items() for row, sid in enumerate(ids)}
    width = max((x for x, _ in spot.values()), default=0) + wide
    height = max((y for _, y in spot.values()), default=0) + tall

    lines, heads, labels = [], [], []
    for (a, b), values in passed.items():
        x1, y1 = spot[a][0] + wide, spot[a][1] + tall / 2
        x2, y2 = spot[b][0], spot[b][1] + tall / 2
        heads.append(f'<polygon points="{x2},{y2} {x2 - 11},{y2 - 6} {x2 - 11},{y2 + 6}"/>')
        bend = (x2 - x1) / 2
        lines.append(f'<path d="M{x1},{y1} C{x1 + bend},{y1} {x2 - bend},{y2} '
                     f'{x2},{y2}"/>')
        names = "<br>".join(page.esc(v.label) for v in values)
        labels.append(f'<div class="passed" style="left:{(x1 + x2) / 2}px;'
                      f'top:{(y1 + y2) / 2}px">{names}</div>')
    boxes = []
    for sid, sheet in sheets.items():
        kind, words = state(sheet)
        boxes.append(
            f'<a class="mapbox {kind}" href="#/s/{page.esc(sid)}" '
            f'style="left:{spot[sid][0]}px;top:{spot[sid][1]}px;'
            f'width:{wide}px;height:{tall}px"><b>{page.esc(sheet.title)}</b>'
            f"<span>{page.dot(kind)}{page.esc(words)}</span></a>")
    broken = "".join(f"<li>{page.esc(sid)}: {page.esc(error)}</li>"
                     for sid, sheet, error in found if not sheet)
    broken = f"<h2>Did not run</h2><ul>{broken}</ul>" if broken else ""
    drawing = (f'<div class="scroll chain"><div class="map" style="width:{width}px;'
               f'height:{height}px"><svg width="{width}" height="{height}">'
               f'{"".join(lines + heads)}</svg>{"".join(labels)}{"".join(boxes)}</div></div>')
    if practice:
        return drawing + broken
    return ("<header><h1>Map</h1>"
            '<p class="sub">An arrow means that one script takes numbers from '
            f"another. A red box has a failed check.</p></header>{drawing}{broken}")


PRACTICE_BAR = (
    '<div class="practice"><b>Practice mode.</b> Click anything. Your team '
    "never sees what you do here.<button data-restart>Start over"
    "</button></div>")


def script(script_id, trial="{}"):
    """The page of one script. trial: test values as JSON."""
    trial = json.loads(trial)
    sheet = load(script_id, trial)
    official = load(script_id) if trial else None
    bar = PRACTICE_BAR if script_id.startswith(PRACTICE) else ""
    return bar + page.body(sheet, f"scripts/{script_id}.py", web=True,
                           official=official)


# Saves with "story": "friend" belong to the tutorial story. They arrive in
# its second chapter, when a friend has checked the e-bike numbers.
STORY = "friend"


SAM_STARTS = "# ---- Added by Sam, two days later"
SAM_ENDS = "# ---- End of Sam's change ----"


def first_version(code):
    """The e-bike script as the reader first imports it: before Sam's change."""
    lines = code.splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if line.startswith(SAM_STARTS)]
    ends = [i for i, line in enumerate(lines) if line.startswith(SAM_ENDS)]
    if not starts or not ends or ends[0] < starts[0]:
        return code
    return "".join(lines[:starts[0]] + lines[ends[0] + 1:])


def sams_change(code):
    """The lines that Sam added, to show in the tutorial."""
    first = first_version(code)
    return "".join(line for line in code.splitlines(keepends=True)
                   if line not in first.splitlines(keepends=True)).strip("\n")


def practice_load(script_id, trial=None, friend=True):
    run = new_run(trial)
    if not friend:
        run.records = [r for r in run.records if r.get("story") != STORY]
    return run.load(script_id)


def tutorial(trial="{}", friend=True):
    """One page with every feature, on a calculation that does not matter.

    friend: False leaves out the friend's saves, for the first chapter.
    """
    trial = json.loads(trial)
    sheet = practice_load(MAIN_PRACTICE, trial, friend)
    official = practice_load(MAIN_PRACTICE, None, friend) if trial else None
    main = PRACTICE_BAR + page.body(sheet, f"scripts/{MAIN_PRACTICE}.py",
                                    web=True, official=official)
    sheets = [sheet for _, sheet, _ in load_all(practice=True) if sheet]
    records = [r for r in new_run().records if r["script"].startswith(PRACTICE)]
    quests = quest_list.page([(s, s.records) for s in sheets], records,
                             practice=True)
    legend = "".join(
        f"<li>{callout.icon(key)}<span>{page.esc(words)}</span></li>"
        for key, words in callout.TIPS.items())
    legend += "".join(
        f"<li>{page.dot(key)}<span>{words}</span></li>"
        for key, words in page.DOTS.items())
    reports = ('<div class="acts"><button data-report="bug">Report a bug</button>'
               '<button data-report="idea">Ask for a feature</button></div>'
               + bugs.lists(new_run().records, practice=True))
    return (
        main
        + page.station("practice-quests", "Practice quests", quests,
                       " <span>values that we still need</span>")
        + page.station("practice-reports", "Practice reports", reports,
                       " <span>your team never sees these</span>")
        + page.station("practice-map", "Chain", chain_map(practice=True),
                       " <span>one script feeds the next</span>")
        + page.station("icons", "What each icon means",
                       f'<ul class="legend-list">{legend}</ul>'))


def quests():
    """The page of values that the team still needs."""
    found = load_all()
    records = [r for r in new_run().records
               if not r["script"].startswith(PRACTICE)]
    groups = [(sheet, sheet.records) for _, sheet, _ in found if sheet]
    groups.append((None, [r for r in records if r["script"] == ""]))
    return quest_list.page(groups, records)


def reports(waiting="[]"):
    """The page of bugs and ideas. waiting: JSON list of ids not yet shared."""
    return bugs.page(new_run().records, json.loads(waiting))


def library():
    """JSON list of [id, title, kind] of each script, for the Import page."""
    out = []
    for script_id, sheet, _ in load_all() + load_all(practice=True):
        kind = ("old script with a template" if sheet and sheet.legacy
                else "practice" if script_id.startswith(PRACTICE) else "")
        out.append([script_id, sheet.title if sheet else script_id, kind])
    return json.dumps(out)


def scan(script_id):
    """What showwork reads in a script, line by line. For the Import page."""
    sheet = load(script_id)
    path = ROOT / "scripts" / f"{script_id}.py"
    code = path.read_text(encoding="utf-8") if path.is_file() else ""
    found = []

    def add(line, what, words):
        found.append({"line": line, "what": what, "words": words})

    for v in sheet.inputs:
        if v.link:
            where = f"from {v.link.sheet.title}"
        else:
            where = v.source.short if v.source else "our choice"
        add(v.line, "input", f"{v.label} = {v.text} ({where})")
    for v in sheet.steps:
        if v.code:
            add(v.line, "code", f"{v.label} = {v.text}")
        else:
            add(v.line, "step", f"{v.label} = {v.text} from {v.equation.text}")
    checks = [(v, c) for v in sheet.values for c in v.checks if c.diff is not None]
    for v, c in checks:
        result = ("passes" if c.ok else
                  "fails" if c.level == "fail" else "warning")
        add(c.line or v.line, "check", f"{c.label}: {result}")
    for f in sheet.figures:
        add(f["line"], "figure", f["title"])
    for v in sheet.answers:
        add(0, "answer", f"{v.label} = {v.text}")
    found.sort(key=lambda f: f["line"] or len(code) + 1)  # no line: at the end

    sources = {v.source.citation for v in sheet.values if v.source}
    sources |= {v.equation.source.citation for v in sheet.steps if v.equation}
    sources |= {c.source.citation for _, c in checks if c.source}
    parts = [(len(sheet.inputs), "starting value"), (len(sheet.steps), "step"),
             (len(sources), "source"), (len(checks), "check"),
             (len(sheet.figures), "figure"), (len(sheet.answers), "answer")]
    return json.dumps({
        "file": f"{script_id}.py", "code": code, "found": found,
        "summary": ", ".join(page.many(n, word) for n, word in parts) + "."})


def comments_text(script_id=""):
    """The open comments of one script, or of every script, as plain text."""
    if script_id:
        return showwork_notes.comments_text(load(script_id), script_id)
    return "\n\n".join(showwork_notes.comments_text(sheet, i)
                       for i, sheet, _ in load_all() if sheet)


def script_files(script_id):
    """The code of one script (and its template), as plain text."""
    return showwork_notes.files_text(ROOT, script_id)


def lint(code, template=""):
    """Check pasted code. JSON: {"found": [...], "text": the same as text}."""
    found = showwork_lint.check_text(code, template)
    return json.dumps({"found": found, "text": showwork_lint.in_words(found)})


def script_list():
    """JSON list of [id, title], for the form that adds a quest."""
    return json.dumps([[i, sheet.title] for i, sheet, _ in load_all() if sheet])


def folders():
    """JSON list of the folders that hold scripts."""
    ids = [i for i in showwork.Run(ROOT).scripts() if not i.startswith(PRACTICE)]
    return json.dumps(sorted({posixpath.dirname(i) for i in ids} - {""}))


# ---------------------------------------------------------------- sign in

def set_me(profile):
    """profile: JSON {"name": ..., "character": ...}, or {} to sign out."""
    avatar.ME.clear()
    avatar.ME.update(json.loads(profile))


def face_of(name):
    """The small picture of one person."""
    new_run()
    return avatar.face(name)


def character_of(name):
    """The character that a person saved for the team."""
    new_run()
    return avatar.saved(name)


def me_page():
    """Sign in, and claim a character."""
    esc = page.esc
    new_run()
    name = avatar.ME.get("name", "")
    mine = avatar.of(name)
    wanted = str(avatar.ME.get("character", ""))
    if name:
        playing = f" You play as <b>{esc(avatar.title(mine))}</b>." if mine else ""
        top = (f'<div class="signed-in">{avatar.face(name)}<span>You are signed '
               f"in as <b>{esc(name)}</b>.{playing}</span>"
               "<button data-signout>Sign out</button></div>")
        if wanted in CHARACTERS and not mine == wanted:
            top += (f'<p class="notice">{esc(avatar.owner(wanted))} claimed '
                    f"{esc(avatar.title(wanted))} first. Pick another character.</p>")
        elif mine and avatar.saved(name) != mine:
            top += ('<p class="notice">Your team cannot see your claim yet.'
                    '<button data-share-me>Save it for my team…</button></p>')
    else:
        buttons = "".join(
            f'<button data-signin="{esc(p["name"])}">{avatar.draw(p["character"])}'
            f'<span>{esc(p["name"])}</span></button>' for p in avatar.people())
        top = (f'<h2>Been here before? <span>click your name</span></h2>'
               f'<div class="people">{buttons}</div>' if buttons else "")
    free = len(CHARACTERS) - len(avatar.people())
    return (
        f"<header><h1>{'Your character' if mine else 'Pick your character'}</h1>"
        '<p class="sub">Claim a Mario character. It shows next to everything '
        "that you save.</p>"
        '<p class="cite">There is no password. This only picks your name on '
        "this computer. GitHub records which account saves each file.</p></header>"
        f"{top}<h2>Characters <span>{free} of {len(CHARACTERS)} are free</span></h2>"
        '<div class="claim-bar">'
        f'<input class="field" id="myname" value="{esc(name)}" placeholder="Your name" '
        'aria-label="Your name" autocomplete="off">'
        '<button class="primary" data-take>Claim</button>'
        '<span class="err" id="me-err" role="status">Click a character.</span></div>'
        f"{avatar.roster()}"
        '<p class="cite">Fan drawings. The characters belong to Nintendo.</p>')


# ---------------------------------------------------------------- sweeps

def sweep(script_id, trial, request, points=41):
    """One answer across a range of one or more inputs. Returns JSON.

    request: {"output": symbol, "shape": "" | "together" | "surface",
              "ranges": [{"ref": ..., "low": ..., "high": ...}]}
    "" draws one chart for each input. The two others use the first two inputs.
    """
    sheet = load(script_id, json.loads(trial))
    ask = json.loads(request)
    out = sheet.value(ask["output"])
    scale = parse_unit(out.unit)[0]
    inputs = {v.ref: v for v in sheet.all_inputs()}
    ranges = [(inputs[r["ref"]], float(r["low"]), float(r["high"]))
              for r in ask["ranges"]]
    if not ranges:
        raise ValueError("Pick at least one input.")
    for v, low, high in ranges:
        if not low < high:
            raise ValueError(f"{v.label}: the low end must be below the high end.")

    def spaced(low, high, count):
        return [low + (high - low) * i / (count - 1) for i in range(count)]

    def curve(v, xs, fixed):
        ys = []
        for x in xs:
            changes = dict(fixed)
            changes[v] = x * parse_unit(v.unit)[0]
            try:
                y = sheet.recompute(changes)(out) / scale
                ys.append(y if math.isfinite(y) else None)
            except (ValueError, ZeroDivisionError, OverflowError, TypeError):
                ys.append(None)  # no real answer at this point
        return ys

    def chart(v, xs, series):
        return {"x_label": v.label, "x_unit": v.unit_text, "x": xs,
                "x_now": v.shown, "y_label": out.label, "y_unit": out.unit_text,
                "y_now": out.shown, "series": series}

    charts = []
    shape = ask.get("shape", "")
    if shape and len(ranges) >= 2:
        (a, low, high), (b, low2, high2) = ranges[:2]
        if a is b:
            raise ValueError("Pick two different inputs.")
    if shape == "surface" and len(ranges) >= 2:
        xs, ys = spaced(low, high, 25), spaced(low2, high2, 25)
        charts.append({
            "kind": "surface", "x": xs, "y": ys,
            "z": [curve(a, xs, {b: y * parse_unit(b.unit)[0]}) for y in ys],
            "title": f"{out.label} from {a.label.lower()} and {b.label.lower()}",
            "x_label": a.label, "x_unit": a.unit_text,
            "y_label": b.label, "y_unit": b.unit_text,
            "z_label": out.label, "z_unit": out.unit_text})
    elif shape == "together" and len(ranges) >= 2:
        xs = spaced(low, high, points)
        series = []
        for k in spaced(low2, high2, 4):
            name = f"{fmt(float(f'{k:.3g}'))} {b.unit_text}".strip()
            series.append({"name": name,
                           "y": curve(a, xs, {b: k * parse_unit(b.unit)[0]})})
        charts.append(dict(chart(a, xs, series), split=b.label))
    else:
        for v, low, high in ranges:
            xs = spaced(low, high, points)
            charts.append(chart(v, xs, [{"name": out.label,
                                         "y": curve(v, xs, {})}]))
    return json.dumps({"charts": charts, "bad": page.is_bad(out)})


# ---------------------------------------------------------------- records

def new_version(sheet, trial, reason):
    """The part of a record that replaces official values.

    It keeps a copy of the old version, with the list of what was signed off.
    """
    wanted = trial.get(sheet.id, {})
    values = dict(sheet.versions[-1].get("values", {})) if sheet.versions else {}
    changes = []
    for v in sheet.inputs:
        if v.link or v.symbol not in wanted or wanted[v.symbol] == v.given:
            continue
        number = wanted[v.symbol]
        shown = int(number) if float(number).is_integer() else number
        changes.append([v.label, v.text, f"{shown} {v.unit_text}".strip()])
        if number == v.scripted:
            values.pop(v.symbol, None)
        else:
            values[v.symbol] = {"value": number, "was": v.scripted}
    if not changes:
        raise ValueError("You did not change a value of this script.")
    signed = [[r.get("name", ""), v.label, r.get("value", ""), r.get("date", "")]
              for v in sheet.values for r, ok in sheet.signoffs(v) if ok]
    accepted = [[c.accepted.get("name", ""), v.label, c.label,
                 c.accepted.get("reason", ""), c.accepted.get("date", "")]
                for v in sheet.values for c in v.checks if c.accepted]
    archive = {
        "version": sheet.version_number,
        "signoffs": signed,
        "accepted": accepted,
        "inputs": [[v.label, v.text] for v in sheet.inputs],
        "answers": [[v.label, v.text, not page.is_bad(v)] for v in sheet.answers],
    }
    return {"reason": reason, "values": values, "changes": changes,
            "archive": archive}


def marks():
    """The callout types and flag levels, for the forms in the browser."""
    return json.dumps({
        "kinds": [{"key": key, "name": name, "hint": hint,
                   "icon": callout.icon(key)}
                  for key, (name, hint, _) in callout.KINDS.items()],
        "flags": [{"key": key, "quote": quote, "meaning": meaning,
                   "icon": callout.icon(key)}
                  for key, (quote, meaning) in callout.FLAGS.items()],
        "how": [{"key": key, "name": name, "icon": callout.icon(key)}
                for key, (name, _) in callout.HOW.items()],
    })


def as_number(text):
    """A number from a form box. None if the box is empty."""
    text = str(text or "").strip()
    if not text:
        return None
    try:
        number = float(text)
    except ValueError:
        raise ValueError(f"'{text}' is not a number.") from None
    if not math.isfinite(number):
        raise ValueError(f"'{text}' is not a number.")
    return number


def new_record(kind, script_id, fields, trial="{}"):
    """The file that saves something a person did.

    kind: signoff, comment, flag, accept, close, version, quest, claim,
    found, person, report, or fix. script_id "" is for a person, a report,
    or a quest with no script.
    Returns JSON: {"path": ..., "content": ..., "record": ...}.
    The browser sends the content to GitHub, and a person commits it.
    """
    fields = json.loads(fields)

    def need(key, message):
        text = str(fields.get(key) or "").strip()
        if not text:
            raise ValueError(message)
        return text

    name = str(fields.get("name") or "").strip()
    now = datetime.now(timezone.utc)
    record_id = now.strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(2)
    record = {"type": kind, "id": record_id, "script": script_id,
              "date": datetime.now().strftime("%Y-%m-%d"), "name": name}
    if script_id:
        sheet = load(script_id)  # official values only, never test values
        records = sheet.records
    elif kind in ("quest", "claim", "found", "close", "person", "report", "fix"):
        sheet = None
        records = [r for r in showwork.Run(ROOT).records if r["script"] == ""]
    else:
        raise ValueError("Pick a script first.")

    if kind == "signoff":
        need("name", "Type your name to sign off.")
        v = sheet.value(fields["item"])
        record.update(item=v.symbol, label=v.label, value=v.text,
                      fingerprint=v.fingerprint, version=sheet.version_id,
                      note=str(fields.get("note") or "").strip())
    elif kind == "comment":
        style = fields.get("kind") or "note"
        if style not in callout.KINDS:
            raise ValueError(f"Unknown kind of comment: {style}")
        text = str(fields.get("text") or "").strip()
        if callout.KINDS[style][2] and not text:
            raise ValueError("Write the comment first.")
        need("name", "Type your name.")
        record.update(item=fields.get("item", ""), kind=style, text=text)
        if style == "expect":
            sheet.value(record["item"])  # only a value can have a prediction
            low, high = as_number(fields.get("low")), as_number(fields.get("high"))
            if low is None:
                raise ValueError("Type the number that you expect.")
            if high is not None and high < low:
                raise ValueError("The second number must be the larger one.")
            record.update(low=low, high=high)
    elif kind == "flag":
        v = sheet.value(fields["item"])
        if fields.get("level") not in callout.FLAGS:
            raise ValueError("Pick a flag.")
        need("name", "Type your name.")
        record.update(item=v.symbol, level=fields["level"], value=v.text,
                      text=need("text", "Say what is wrong."))
    elif kind == "accept":
        v = sheet.value(fields["item"])
        check = next((c for c in v.checks
                      if c.label == fields.get("check") and c.diff is not None
                      and not c.ok and not c.accepted), None)
        if not check:
            raise ValueError("There is no failed check to accept here.")
        need("name", "Type your name.")
        record.update(item=v.symbol, check=check.label, value=v.text,
                      reason=need("reason", "Say why it is OK."),
                      fingerprint=v.check_mark(check), version=sheet.version_id)
    elif kind == "close":
        closable = ("flag", "accept", "comment", "quest", "claim", "found")
        target = next((r for r in records if r["id"] == fields.get("target")
                       and r["type"] in closable), None)
        if not target:
            raise ValueError("That item is not there now. Reload the page.")
        need("name", "Type your name.")
        record.update(target=target["id"],
                      text=str(fields.get("text") or "").strip())
    elif kind == "quest":
        title = need("title", "Say which value you need.")
        if fields.get("how") not in callout.HOW:
            raise ValueError("Pick how to get it.")
        item = fields.get("item") or ""
        if item:
            if not sheet:
                raise ValueError("Pick a script first.")
            sheet.value(item)
        need("name", "Type your name.")
        record.update(item=item, title=title, how=fields["how"],
                      text=str(fields.get("text") or "").strip())
    elif kind in ("claim", "found"):
        q = next((q for q in quest_list.quests(records, sheet)
                  if q["key"] == fields.get("quest")), None)
        if not q or q["results"]:
            raise ValueError("That quest is not open now. Reload the page.")
        if kind == "claim":
            need("name", "Type your name.")
            if any(c.get("name", "").lower() == name.lower() for c in q["claims"]):
                raise ValueError("You already claimed this one.")
            record.update(quest=q["key"], title=q["title"])
        else:
            if not q["claims"]:
                raise ValueError("Claim it first.")
            got = need("got", "Type what you got.")
            number = None
            if q["number"]:
                number = as_number(got)
                got = f"{got} {q['unit']}".strip()
            if fields.get("how") not in callout.HOW:
                raise ValueError("Pick how you got it.")
            proof = need("text", "Say how you got it.")
            need("name", "Type your name to sign off.")
            record.update(quest=q["key"], item=q["item"], label=q["title"],
                          got=got, number=number, how=fields["how"], text=proof)
    elif kind == "person":
        need("name", "Type your name.")
        character = str(fields.get("character"))
        if character not in CHARACTERS:
            raise ValueError("Pick a character.")
        avatar.use(records)
        holder = avatar.owner(character)
        if holder and holder.lower() != name.lower():
            raise ValueError(f"{holder} already claimed {avatar.title(character)}. "
                             "Pick another one.")
        # The order of claims matters, and two can fall in the same second.
        record.update(character=character, at=now.strftime("%f"))
    elif kind == "report":
        what = fields.get("what")
        if what not in bugs.WHAT:
            raise ValueError("Pick a bug or an idea.")
        title = need("title", "Say what it is, in a few words.")
        anonymous = bool(fields.get("anonymous"))
        if not anonymous and not name:
            raise ValueError('Type your name, or tick "Post as anonymous".')
        record.update(what=what, title=title[:140],
                      name="" if anonymous else name,
                      text=str(fields.get("text") or "").strip(),
                      page=str(fields.get("page") or "")[:200])
    elif kind == "fix":
        target = next((r for r in records if r["type"] == "report"
                       and r["id"] == fields.get("report")), None)
        if not target:
            raise ValueError("That report is not there now. Reload the page.")
        need("name", "Type your name.")
        record.update(report=target["id"], title=target.get("title", ""),
                      state="open" if fields.get("state") == "open" else "fixed",
                      text=str(fields.get("text") or "").strip(),
                      at=now.strftime("%f"))
    elif kind == "version":
        record.update(new_version(sheet, json.loads(trial),
                                  str(fields.get("reason") or "").strip()))
    else:
        raise ValueError(f"Unknown kind of record: {kind}")

    folder = "people" if kind == "person" else script_id or "general"
    if kind in ("report", "fix"):
        folder = "reports"
        if fields.get("practice"):  # from the Tutorial page: it stays there
            folder, record["practice"] = "tutorial/reports", True
    return json.dumps({
        "path": f"records/{folder}/{record_id}-{kind}.json",
        "content": json.dumps(record, indent=1, ensure_ascii=False) + "\n",
        "record": record})
