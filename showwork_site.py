"""What the website asks Python to do. This file has no browser code.

Everything here is fixed code. No AI runs on the website.
"""
import base64
import json
import textwrap
import math
import posixpath
import re
import secrets
from datetime import datetime, timezone
from pathlib import Path

import showwork
import showwork_avatar as avatar
import showwork_design as design_page
import showwork_marks as callout
import showwork_page as page
import showwork_lint
import showwork_notes
import showwork_quests as quest_list
import showwork_trades as trade_list
import showwork_workbook
import showwork_reports as bugs
import showwork_words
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


def _script_for_quests(script_id):
    try:
        return load(script_id)
    except Exception:  # a broken script shows no value
        return None


quest_list.sheet_of = _script_for_quests


def load_all(practice=False, deleted=False, trial=None):
    """(id, sheet, error) for each script. A broken script stops only itself.

    practice: True gives the tutorial scripts, False gives the real ones.
    deleted: True also gives the pages that a person deleted.
    """
    run = new_run(trial)
    found = []
    for script_id in run.scripts():
        if script_id.startswith(PRACTICE) != practice:
            continue
        if not deleted and (run.status_of(script_id) or {}).get("state") == "deleted":
            continue
        try:
            found.append((script_id, run.load(script_id), ""))
        except Exception as error:  # show it on the page, for any bug
            found.append((script_id, None, f"{type(error).__name__}: {error}"))
    return found


def state(sheet):
    """('fail' | 'warn' | 'accepted' | 'pass', a few words)."""
    checks = [c for _, c in sheet.every_check()]
    bad = [c for c in checks if not c.ok and not c.accepted]
    fails = sum(c.level == "fail" and not c.requirement for c in bad)
    missed = sum(bool(c.requirement) for c in bad)
    if fails:
        return "fail", f"{page.many(fails, 'check')} failed"
    if missed:
        return "fail", f"{page.many(missed, 'requirement')} not met"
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

def badge(script_id):
    """The small number at the top right of a script."""
    n = showwork.script_numbers(ROOT).get(script_id)
    return (f'<span class="snum" data-tip="Number of this script">{n}</span>'
            if n is not None else "")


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
    return (f'<a class="card" href="#/s/{esc(script_id)}">{badge(script_id)}'
            f"<b>{esc(sheet.title)}</b>"
            f'<span class="q">{esc(sheet.subtitle)}</span>'
            f'<span class="state">{page.dot(kind)}{esc(words)} '
            f'{callout_counts(sheet)}</span>'
            f'<span class="cite">{esc(" · ".join(facts))}</span>{uses}</a>')


def gone_row(script_id, sheet, record):
    """One line for an archived or a deleted page."""
    esc = page.esc
    who = record.get("name") or "a teammate"
    reason = f" · {esc(record['reason'])}" if record.get("reason") else ""
    name = esc(sheet.title if sheet else script_id)
    return (f'<li><div><a href="#/s/{esc(script_id)}">{name}</a>'
            f'<span class="cite">{esc(record.get("state", ""))} by {esc(who)} · '
            f'{esc(record.get("date", ""))}{reason}</span></div>'
            f'<button class="small" data-restore="{esc(script_id)}">Restore</button></li>')


def home():
    folders, archived, deleted = {}, [], []
    run = new_run()
    for script_id, sheet, error in load_all(deleted=True):
        record = run.status_of(script_id)
        if record:
            where = archived if record["state"] == "archived" else deleted
            where.append(gone_row(script_id, sheet, record))
            continue
        folders.setdefault(posixpath.dirname(script_id), []).append(
            card(script_id, sheet, error))
    gone = "".join(
        f'<details class="inner gonelist" id="{key}"><summary>{words} · {len(rows)}'
        f'</summary><ul class="library">{"".join(rows)}</ul></details>'
        for key, words, rows in (("archived", "Archived pages", archived),
                                 ("deleted", "Deleted pages", deleted)) if rows)
    blocks = "".join(
        f"<h2>{page.esc(name or 'No folder')} <span>"
        f"{page.many(len(cards), 'script')}</span></h2>"
        f'<div class="cards">{"".join(cards)}</div>'
        for name, cards in sorted(folders.items()))
    bring = ('<label class="drop home" id="home-drop"><b>+ Import code</b>'
             "<span>Drop a script (.py), a spreadsheet (.xlsx) or a source (.pdf) here, or click to pick it</span>"
             '<input type="file" accept=".py,.json,.csv,.xlsx,.pdf" multiple hidden></label>')
    return ("<header><h1>Team calculations</h1>"
            '<p class="sub">Open a script to check its math and its sources.</p>'
            '<p><a class="button" href="#/tutorial">New here? Take the tutorial →</a></p>'
            f"</header>{bring}{blocks or '<p>No scripts yet.</p>'}{gone}")


def chain_map(practice=False):
    """Each script as a box. An arrow shows numbers that move between two."""
    found = load_all(practice)
    run = new_run()
    sheets = {script_id: s for script_id, s, _ in found if s}
    passed = {}  # (from id, to id) -> symbols
    for script_id, sheet in sheets.items():
        for v in sheet.inputs:
            if v.link:
                passed.setdefault((v.link.sheet.id, script_id), []).append(v)

    # An archived page leaves the map, unless a page on the map takes its numbers.
    shown = {sid for sid in sheets if not run.status_of(sid)}
    while True:
        more = {a for a, b in passed if b in shown and a in sheets} - shown
        if not more:
            break
        shown |= more
    sheets = {sid: s for sid, s in sheets.items() if sid in shown}
    passed = {(a, b): values for (a, b), values in passed.items()
              if a in shown and b in shown}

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

    titles = [s.title for s in sheets.values()]

    def name_of(script_id):
        """The title, and the folder too if two pages have the same title."""
        title = sheets[script_id].title
        return f"{title} ({script_id})" if titles.count(title) > 1 else title

    lines, heads, labels, moves, used = [], [], [], [], []
    for (a, b), values in passed.items():
        x1, y1 = spot[a][0] + wide, spot[a][1] + tall / 2
        x2, y2 = spot[b][0], spot[b][1] + tall / 2
        heads.append(f'<polygon points="{x2},{y2} {x2 - 11},{y2 - 6} {x2 - 11},{y2 + 6}"/>')
        bend = (x2 - x1) / 2
        lines.append(f'<path d="M{x1},{y1} C{x1 + bend},{y1} {x2 - bend},{y2} '
                     f'{x2},{y2}"/>')
        # One value shows its name. More show a count, and a list under the map.
        names = ", ".join(v.label for v in values)
        listed = "\n".join(v.label for v in values)
        words = values[0].label if len(values) == 1 else f"{len(values)} values"
        if len(values) > 1:
            moves.append(f"<li><b>{page.esc(name_of(a))} → {page.esc(name_of(b))}:</b> "
                         f"{page.esc(names)}</li>")
        # The words go in the gap just before the box that takes the values.
        x, y = x2 - gap_x / 2, (y1 + y2) / 2 if x2 - x1 <= gap_x else y2
        while any(x == other_x and abs(y - other_y) < 30 for other_x, other_y in used):
            y += 30
        used.append((x, y))
        labels.append(f'<div class="passed" data-tip="{page.esc(listed)}" '
                      f'style="left:{x}px;top:{y}px">{page.esc(words)}</div>')
    boxes = []
    for sid, sheet in sheets.items():
        kind, words = state(sheet)
        if run.status_of(sid):
            kind, words = f"{kind} archived", "Archived"
        boxes.append(
            f'<a class="mapbox {kind}" href="#/s/{page.esc(sid)}" '
            f'style="left:{spot[sid][0]}px;top:{spot[sid][1]}px;'
            f'width:{wide}px;height:{tall}px"><b>{page.esc(sheet.title)}</b>'
            + (f"<small>{page.esc(sid)}</small>" if titles.count(sheet.title) > 1 else "")
            + f"<span>{page.dot(kind.split()[0])}{page.esc(words)}</span></a>")
    broken = "".join(f"<li>{page.esc(sid)}: {page.esc(error)}</li>"
                     for sid, sheet, error in found if not sheet)
    broken = f"<h2>Did not run</h2><ul>{broken}</ul>" if broken else ""
    drawing = (f'<div class="scroll chain"><div class="map" style="width:{width}px;'
               f'height:{height}px"><svg width="{width}" height="{height}">'
               f'{"".join(lines + heads)}</svg>{"".join(labels)}{"".join(boxes)}</div></div>')
    if moves:
        drawing += ('<h4 class="sortline">What moves along the arrows</h4>'
                    f'<ul class="moves">{"".join(moves)}</ul>')
    if practice:
        return drawing + broken
    return ("<header><h1>Map</h1>"
            '<p class="sub">An arrow means that one script takes numbers from '
            "another. A red box has a failed check.</p>"
            '<p><button class="button" data-link-map>Link two scripts…</button></p>'
            f"</header>{drawing}{broken}")


# ---------------------------------------------------------------- CAD table

LENGTH = (0, 1, 0, 0, 0)


# Scripts about the gas, not about a part. Their lengths start unmarked.
NOT_GEOMETRY = ("rde_cell_size",)


def is_dimension(v):
    """The default: a length, or an angle in degrees, is a dimension for CAD."""
    if v.sheet.id.split("/")[-1] in NOT_GEOMETRY:
        return False
    return v.dims == LENGTH or v.unit == "deg"


def cad_table(practice=False):
    """Every value of every script, with a box to mark it as a dimension.

    A length starts marked. The reader marks or unmarks each value, and the
    page keeps the choice on this computer. The page script (site/cad.js) reads
    the data attributes.
    """
    found = load_all(practice)
    run = new_run()
    frozen = design_page.freezes(run.records)

    def lock(v):
        v = design_page.owner(v)
        record = frozen.get((v.sheet.id, v.symbol))
        return design_page.lock(v, record) if record else ""

    body = []
    # A page with a CAD list (sheet.fusion) names the final dimensions of its folder. Then
    # only those start marked, and the rest of that folder starts unmarked.
    listed = [(sid, s) for sid, s, _ in found if s and getattr(s, "fusion", None) and not run.status_of(sid)]
    folders = {sid.rsplit("/", 1)[0] for sid, _ in listed}
    for sid, sheet in listed:
        rows = ""
        for name, v, unit, meaning in sheet.fusion:
            if v.dims == LENGTH:
                mm = f"{v.si * 1e3:.3f}".rstrip("0").rstrip(".")
                inch = f"{v.si / 0.0254:.4f}".rstrip("0").rstrip(".")
                number = f'<td class="n" data-mm="{mm}" data-in="{inch}">{mm}</td><td class="n">{inch}</td>'
            else:
                number = f'<td class="n" colspan="2" data-plain="{page.esc(v.text)}">{page.esc(v.text)}</td>'
            rows += (f'<tr data-cad="{page.esc(sid)}:fusion:{page.esc(name)}" data-default="1">'
                     f'<td><input type="checkbox" aria-label="Dimension"></td>'
                     f"<td>{page.esc(meaning)}{lock(v)}</td><td>{page.esc(name)}</td>{number}</tr>")
        body.append(f'<tbody><tr class="cad-script"><th colspan="5"><a href="#/s/{page.esc(sid)}">'
                    f"Final dimensions: {page.esc(sheet.title)}</a></th></tr>{rows}</tbody>")
    for sid, sheet, _ in sorted(found, key=lambda f: f[0]):
        if not sheet or run.status_of(sid):
            continue
        rows = []
        for v in sheet.values:
            if v.link:
                continue  # the page that computes it lists it
            mark = is_dimension(v) and sid.rsplit("/", 1)[0] not in folders
            if v.dims == LENGTH:
                mm = f"{v.si * 1e3:.4f}".rstrip("0").rstrip(".")
                inch = f"{v.si / 0.0254:.5f}".rstrip("0").rstrip(".")
                number = f'<td class="n" data-mm="{mm}" data-in="{inch}">{mm}</td><td class="n">{inch}</td>'
            else:
                number = (f'<td class="n" colspan="2" data-plain="{page.esc(v.text)}">'
                          f"{page.esc(v.text)}</td>")
            rows.append((not mark, v.line, (
                f'<tr data-cad="{page.esc(sid)}:{page.esc(v.symbol)}" data-default="{int(mark)}">'
                f'<td><input type="checkbox" aria-label="Dimension"></td>'
                f'<td><a href="#/s/{page.esc(sid)}?go={v.key}">{page.esc(v.label)}</a>{lock(v)}</td>'
                f"<td>{page.sym(v)}</td>{number}</tr>")))
        rows.sort(key=lambda r: r[:2])
        body.append(f'<tbody><tr class="cad-script"><th colspan="5"><a href="#/s/{page.esc(sid)}">'
                    f"{page.esc(sheet.title)}</a></th></tr>{''.join(r[2] for r in rows)}</tbody>")
    return (
        '<div class="cad"><div class="crumbs"><a href="#/diagram">← Diagram</a></div>'
        '<h1>CAD table</h1><p class="sub">The final dimensions start marked. '
        "Mark or unmark a value with its box. Your choice stays on this computer.</p>"
        '<div class="dtools"><label class="check-line"><input type="checkbox" data-cad-only checked> '
        'Show only dimensions</label><button class="small" data-cad-copy>Copy for CAD</button>'
        '<button class="small" data-cad-csv>Download CSV</button>'
        '<span class="dcount" data-cad-count></span></div>'
        '<table class="lookup cad-table"><thead><tr><th>Dimension</th><th>Name</th><th>Symbol</th>'
        f"<th>mm</th><th>in</th></tr></thead>{''.join(body)}</table></div>")


# ---------------------------------------------------------------- design

def design():
    """The Design page, from the official values only."""
    found = load_all()
    run = new_run()
    live = [(sid, s, error) for sid, s, error in found if not run.status_of(sid)]
    model = design_page.Model({sid: s for sid, s, _ in live if s}, run.records,
                              design_page.read_config(ROOT),
                              {sid: error for sid, s, error in live if not s},
                              design_page.read_links(ROOT), design_page.read_derived(ROOT),
                              design_page.read_requirements(ROOT))
    return design_page.render(model)


def design_moved():
    """How many frozen values moved, for the number on the Design link."""
    return len(design_page.moved(new_run()))


def freeze_batch(items, fields):
    """One file with a freeze record for each value. All of them, or none.

    items: JSON [{"script", "item", "seen"}]. fields: JSON {"name", "note"}.
    Returns JSON like new_record.
    """
    shared = json.loads(fields)
    name = str(shared.get("name") or "").strip()
    person(name)
    if not name:
        raise ValueError("Type your name to freeze a value.")
    run = new_run()
    records, taken = [], set()
    for item in json.loads(items):
        now = datetime.now(timezone.utc)
        record_id = now.strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(2)
        while record_id in taken:
            record_id = record_id[:-4] + secrets.token_hex(2)
        taken.add(record_id)
        v = run.load(item["script"]).value(item["item"])
        records.append({"type": "freeze", "id": record_id, "script": item["script"],
                        "date": datetime.now().strftime("%Y-%m-%d"), "name": name,
                        **design_page.freeze_part(v, {**shared, "seen": item.get("seen")}),
                        "at": now.strftime("%f")})
    if not records:
        raise ValueError("Tick the values to freeze.")
    if len(records) == 1:
        return saved(records[0]["script"], records[0])
    content = json.dumps({"type": "bundle", "records": records}, indent=1, ensure_ascii=False)
    return json.dumps({"path": f"records/inbox/{records[0]['id']}-bundle.json",
                       "content": content + "\n", "record": records[0]})


# ---------------------------------------------------------------- diagram

MAX_STACK = 10  # boxes in one column of the diagram, at most
MAX_UPLOAD_MB = 10  # the biggest file that a person can add to the Sources tab
UPLOAD_TYPES = ("pdf", "xlsx", "csv", "txt", "out", "png", "jpg", "jpeg")
GOOGLE_SHEET = re.compile(r"https://docs\.google\.com/spreadsheets/[\w\-./?=&#%:]+")


def diagram(show_all=False, practice=False, hide_passed=False, trial="{}"):
    """What feeds what, value by value: one band for each script.

    The short view shows the starting values, the answers and the checks. An
    arrow goes past the steps between them. show_all shows each step.
    hide_passed takes away the checks that are met. A warned or failed check
    always shows.
    """
    found = load_all(practice, trial=json.loads(trial))
    run = new_run()
    sheets = {sid: s for sid, s, _ in found if s and not run.status_of(sid)}
    wanted = [v for s in sheets.values() for v in s.inputs if v.link]
    needed = {v.link for v in wanted}  # other pages take these, so they show

    order = {}

    def depth_of(sid):
        if sid not in order:
            order[sid] = 0  # a loop cannot happen, the runner stops it
            order[sid] = 1 + max((depth_of(v.link.sheet.id) for v in sheets[sid].inputs
                                  if v.link and v.link.sheet.id in sheets), default=-1)
        return order[sid]

    wide, base_tall, gap_x, gap_y = 178, 66, 46, 10
    tall = base_tall
    name = {}  # value -> id in the page, the same across bands

    def ident(v):
        return name.setdefault(v, f"d{len(name)}")

    def box_height(label, words):
        """Tall enough for the whole title and the whole text, with no cut."""
        small = len(textwrap.wrap(label, 24) or [""])
        big = len(textwrap.wrap(words, 19, break_long_words=True) or [""])
        return round(16 + 14.5 * small + 17 * big)

    def number(v):
        if v.verdict:
            return v.verdict
        return f"{v.number_text} {v.unit_text}".strip()

    bands = []
    for sid in sorted(sheets, key=lambda s: (depth_of(s), s)):
        sheet = sheets[sid]
        steps = [v for v in sheet.values if v.equation or v.code]
        answers = set(sheet.answers)
        shown = {v for v in steps if show_all or v in answers or v.checks or v in needed}
        shown |= {v for v in sheet.inputs
                  if v.link or v in needed or v.group == "judgment" or v.source}

        def feeding(v, seen):
            """The nearest shown values that lead to v."""
            out = []
            for u in page.unique(v.uses.values()):
                if u in shown:
                    out.append(u)
                elif u not in seen:
                    seen.add(u)
                    out += feeding(u, seen)
            return out

        feeds = {v: page.unique(feeding(v, set())) for v in shown}
        users = {v: [w for w in shown if v in feeds[w]] for v in shown}
        # An input that nothing shown uses says nothing here.
        nodes = [v for v in sheet.values
                 if v in shown and (users[v] or feeds[v] or v in needed)]

        # Boxes that differ only by a number in the label become one box. So do
        # many plain inputs that feed the same boxes.
        def checked(v):
            """The checks of a value, without the "not verified" warnings."""
            return [c for c in v.checks if not c.unverified]

        def passed(v):
            """True: v has checks, and each one is met."""
            return not v.link and bool(checked(v)) and all(c.ok for c in checked(v))

        def real(v):
            """The checks that the diagram shows for a value."""
            return [] if hide_passed and passed(v) else checked(v)

        def unsure(v):
            return [c for c in v.checks if c.unverified and not c.ok and not c.accepted]

        def title_of(v):
            return real(v)[0].label if real(v) else v.label

        # A met check that nothing uses goes away. A value that other boxes
        # use stays, as a plain value box.
        while hide_passed:
            gone = {v for v in nodes if v not in needed and not users[v] and (
                not feeds[v] or (passed(v) and not unsure(v) and v not in answers))}
            if not gone:
                break
            nodes = [v for v in nodes if v not in gone]
            for v in nodes:
                users[v] = [w for w in users[v] if w not in gone]
                feeds[v] = [u for u in feeds[v] if u not in gone]
        if not nodes:
            continue

        merged, groups = {}, {}
        if not show_all:
            for by_label in (True, False):
                alike = {}
                for v in nodes:
                    if v.link or v in needed or v in merged or v in groups:
                        continue
                    if by_label:
                        same = (bool(v.equation or v.code),
                                re.sub(r"[#\d.]+", "", title_of(v)), v.tag)
                    elif v.equation or v.code:
                        continue
                    else:
                        same = (tuple(ident(w) for w in users[v]), v.tag)
                    alike.setdefault(same, []).append(v)
                for group in alike.values():
                    if len(group) >= (3 if by_label else 4):
                        groups[group[0]] = group
                        merged.update((v, group[0]) for v in group[1:])
        nodes = [v for v in nodes if v not in merged]
        for first, group in groups.items():
            feeds[first] = [u for v in group for u in feeds[v]]
            users[first] = [w for v in group for w in users[v]]
        for v in nodes:
            feeds[v] = [u for u in page.unique(merged.get(u, u) for u in feeds[v])
                        if u is not v]
            users[v] = [w for w in page.unique(merged.get(w, w) for w in users[v])
                        if w is not v]

        depth = {}

        def level(v):
            if v not in depth:
                depth[v] = 1 + max((level(u) for u in feeds[v]), default=-1)
            return depth[v]

        for v in nodes:
            level(v)
        for v in nodes:  # put a starting value next to the first box that needs it
            if not feeds[v] and users[v]:
                depth[v] = max(0, min(depth[u] for u in users[v]) - 1)
        columns = [[v for v in nodes if depth[v] == d]
                   for d in range(max(depth.values(), default=-1) + 1)]
        def backed(u):
            """A note of a team talk, with no file and no link, is not a source."""
            s = u.source
            return bool(s) and bool(s.file or s.url or not s.short.startswith("Team "))

        def starting_kind(values):
            """A value with no source is a team choice. One that the team tunes, but that
            has a source, is a backed choice. All others come from a source."""
            if not all(backed(u) for u in values):
                return "choice"
            return "choice backed" if any(u.group == "judgment" for u in values) else "sourced"

        def signers(u):
            """The people who signed off u, or accepted a check of it."""
            own_sheet, own = (u.link.sheet, u.link) if u.link else (sheet, u)
            names = [r.get("name", "") for r, ok in own_sheet.signoffs(own) if ok]
            names += [c.accepted.get("name", "") for c in u.checks if c.accepted]
            return [n for n in names if n and not avatar.is_ai(n)]

        def marks_of(v, kind):
            """(a check mark or not, the people) for the corner of a box."""
            values = groups.get(v, [v])
            people = list(dict.fromkeys(n for u in values for n in signers(u)))
            ticked = kind.startswith("choice") and all(
                signers(u) or (backed(u) and not unsure(u)) for u in values)
            return ticked, people

        def describe(v):
            # site/report.js draws the tip: one fact on each line, and a tab
            # between a name and its value.
            def row(u):
                checks = real(u)
                mark = "" if not checks else "✓ " if all(c.ok for c in checks) else "✗ "
                return f"{title_of(u)}\t{mark}{number(u)}"

            label, words = v.label, number(v)
            tip = f"{row(v)}\nWhere from: {page.origin(v)}"
            if v in groups:
                group = groups[v]
                tip = "\n".join(row(u) for u in group)
                if real(v):
                    bad = sum(any(not c.ok and c.level == "fail" for c in real(u))
                              for u in group)
                    warned = sum(any(not c.ok for c in real(u)) for u in group) - bad
                    kind = "rule fail" if bad else "rule warn" if warned else "rule"
                    label = f"{len(group)} checks: {re.sub(r'[#0-9.]+', '', title_of(v)).strip(' ,')}"
                    met = len(group) - bad - warned
                    words = (f"✗ {bad} failed" if bad else
                             f"{met} of {len(group)} met" if warned else "✓ all met")
                else:
                    label = f"{len(group)} values like “{v.label}”"
                    words = f"{number(v)} …"
                    kind = ("calc" if v.equation or v.code else starting_kind(group))
            elif v.link:
                kind = "borrowed"
                tip = f"{row(v)}\nWhere from: {v.link.sheet.title}"
            elif real(v):
                failed = any(not c.ok and c.level == "fail" for c in real(v))
                warned = not failed and any(not c.ok for c in real(v))
                kind = "rule fail" if failed else "rule warn" if warned else "rule"
                label = real(v)[0].label
                words = ("✗ " if failed else "" if warned else "✓ ") + words
            elif v.equation or v.code:
                kind = "calc answer" if v in answers else "calc"
            else:
                kind = starting_kind([v])
            return label, words, kind, tip

        open_quests = {}
        for q in quest_list.quests(sheet.records, sheet):
            if q["item"] and quest_list.is_open(q):
                open_quests.setdefault(q["item"], []).append(q)

        def quests_of(v):
            """The open quests about v, or about any value that v stands for."""
            return [q for u in groups.get(v, [v]) for q in open_quests.get(u.symbol, [])]

        def with_tag(v, described):
            """A value that the team does not look for has its own look."""
            label, words, kind, tip = described
            own = v.link or v
            if not own.tag or real(v):
                return described
            name = "Fudge factor"
            said = f". {own.tagged.get('text')}" if own.tagged.get("text") else ""
            return (label, words, "fudge",
                    f"{tip}\n{name}: marked by {own.tagged.get('name', '')}{said}")

        def with_quest(v, described):
            label, words, kind, tip = described
            found = quests_of(v)
            if not found:
                return described
            lines = []
            for q in found:
                said = f"Quest: {q['title']}"
                if q["why"]:
                    said += f". {q['why']}"
                if q["priority"]:
                    said += f" ({quest_list.PRIORITY[q['priority']][1]} priority)"
                lines.append(said)
            return label, words, f"{kind} has-quest", tip + "\n" + "\n".join(lines)

        def with_warning(v, described):
            """Orange, on request: nobody checked a value that this box stands for."""
            label, words, kind, tip = described
            found = [c for u in groups.get(v, [v]) for c in unsure(u.link or u)]
            if not found:
                return described
            said = "\n".join(dict.fromkeys(f"Not verified: {c.if_not}" if c.if_not else "Not verified" for c in found))
            return label, words, f"{kind} unverified", f"{tip}\n{said}"

        info = {v: with_quest(v, with_warning(v, with_tag(v, describe(v)))) for v in nodes}
        corner = {v: marks_of(v, info[v][2]) for v in nodes}
        tall = max([base_tall] + [box_height(info[v][0], info[v][1]) + 12 * any(corner[v]) for v in nodes])
        spot = {}

        def place(column, index):
            for row, v in enumerate(column):
                spot[v] = (index * (wide + gap_x), row * (tall + gap_y))

        for i, column in enumerate(columns):
            place(column, i)
        for way in (1, -1, 1):  # order each column by its neighbors
            for i, column in list(enumerate(columns))[::way]:
                def middle(v):
                    near = feeds[v] if way == 1 else users[v]
                    return (sum(spot[n][1] for n in near) / len(near) if near
                            else spot[v][1])
                column.sort(key=middle)
                place(column, i)
        if not nodes:
            continue
        # A tall column becomes several equal ones, side by side. The band
        # stays closer to a square, so it fits on the screen.
        flow = []
        for column in columns:
            parts = -(-len(column) // MAX_STACK)
            size = -(-len(column) // parts) if parts else 0
            flow += [column[k:k + size] for k in range(0, len(column), size)] if size else [column]
        for i, column in enumerate(flow):
            place(column, i)

        lines, boxes = [], []
        for v in nodes:
            for u in feeds[v]:
                x1, y1 = spot[u][0] + wide, spot[u][1] + tall / 2
                x2, y2 = spot[v][0], spot[v][1] + tall / 2
                bend = gap_x / 2
                lines.append(
                    f'<path data-a="{ident(u)}" data-b="{ident(v)}" d="M{x1},{y1} '
                    f'C{x1 + bend},{y1} {x1 + bend},{y2} {x1 + gap_x},{y2} L{x2},{y2}" '
                    'marker-end="url(#tip)"/>')
        for v in nodes:
            x, y = spot[v]
            label, words, kind, tip = info[v]
            more = f' data-from="{ident(v.link)}"' if v.link else ""
            ticked, people = corner[v]
            badge = ""
            if ticked or people:
                kind += " marked"
                faces = "".join(avatar.face(n) for n in people[:4])
                tick = '<i class="dtick">✓</i>' if ticked else ""
                badge = f'<span class="dmarks"><span class="dfaces">{faces}</span>{tick}</span>'
                if people:
                    tip += "\nSigned off by: " + ", ".join(people)
            members = []
            for u in groups.get(v, [v]):
                own = u.link or u
                members.append({
                    "script": own.sheet.id, "item": own.symbol, "label": own.label,
                    "value": number(own), "key": own.key, "unit": own.unit_text,
                    "input": not (own.equation or own.code), "tag": own.tag,
                    "number": own.given, "official": own.official if own.trial else own.given})
                if own.trial:
                    kind += " trial"
            more += f' data-edit="{page.esc(json.dumps(members))}"'
            boxes.append(
                f'<div class="dbox {kind}" data-id="{ident(v)}"{more} tabindex="0" '
                f'data-tip="{page.esc(tip)}" style="left:{x}px;top:{y}px;'
                f'width:{wide}px;height:{tall}px"><small>{page.esc(label)}</small>'
                f'<b>{page.esc(words)}</b>{badge}</div>')
        width = max(x for x, _ in spot.values()) + wide
        height = max(y for _, y in spot.values()) + tall
        bands.append(
            f'<section class="band"><h2><a href="#/s/{page.esc(sid)}">'
            f'{page.esc(sheet.title)}</a></h2><div class="scroll"><div class="map" '
            f'style="width:{width}px;height:{height}px"><svg width="{width}" '
            f'height="{height}">{"".join(lines)}</svg>{"".join(boxes)}</div></div></section>')

    checked = " checked" if show_all else ""
    keys = "".join(
        '<button type="button" class="dkey" aria-pressed="false" '
        f'data-dkey="{pick}">'
        f'<i class="dbox {look}"></i>{words}</button>' for look, words, pick in (
        ("choice", "Team choice, no source", ".dbox.choice:not(.backed)"),
        ("choice backed", "Team choice with a source", ".dbox.choice.backed"),
        ("sourced", "From a source", ".dbox.sourced,.dbox.choice.backed"),
        ("borrowed", "From a page above", ".dbox.borrowed"),
        ("calc", "Computed", ".dbox.calc:not(.answer)"),
        ("calc answer", "Answer", ".dbox.answer"),
        ("rule", "Check", ".dbox.rule:not(.warn):not(.fail)"),
        ("rule warn", "Warned check", ".dbox.rule.warn"),
        ("rule fail", "Failed check", ".dbox.rule.fail"),
        ("has-quest", "Bold border: a quest to find it", ".dbox.has-quest"),
        ("fudge", "Fudge factor", ".dbox.fudge"),
        ("ticked", "✓ Team choice that is sourced or signed off", ".dbox:has(.dtick)")))
    head = ('<header><h1>Diagram</h1><p class="sub">What feeds what. Read each band '
            'from left to right. Click a box to light everything before and after it. '
            'Click a color in the key to show only that kind. Shift-click adds a kind. '
            'Scroll to zoom, drag to move.</p>'
            '<div class="dtools"><input type="search" data-dsearch placeholder="Search the boxes…" '
            'aria-label="Search the boxes"><span class="dcount" data-dcount></span>'
            '<button class="small" data-dzoom="in" aria-label="Zoom in">+</button>'
            '<button class="small" data-dzoom="out" aria-label="Zoom out">−</button>'
            '<button class="small" data-dzoom="fit">Fit</button>'
            '<button class="small" data-dedit aria-pressed="false" title="Then click a box to change its value or to sign it off">Edit</button>'
            '<button class="small" data-dpng title="Save the whole diagram as one sharp PNG file, with the scripts side by side">Save PNG</button>'
            '<button class="small" data-dzip title="Save one sharp PNG for each script, in a ZIP file. The text is easiest to read here">Save PNG per script</button>'
            '<a class="button small" href="#/cad">CAD table</a>'
            f'<label class="check-line"><input type="checkbox" data-every-step{checked}> '
            f'Show every step</label>'
            '<label class="check-line"><input type="checkbox" data-hide-passed'
            f'{" checked" if hide_passed else ""}> Hide passed checks</label>'
            '<label class="check-line"><input type="checkbox" data-show-unverified> '
            '<i class="dbox unverified"></i>Highlight unverified values</label>'
            f'</div><p class="dkeys">{keys}</p></header>')
    marker = ('<svg width="0" height="0" style="position:absolute"><marker id="tip" '
              'viewBox="0 0 8 8" refX="8" refY="4" markerWidth="7" markerHeight="7" '
              'orient="auto"><path d="M0,0 L8,4 L0,8 z"/></marker></svg>')
    return (f'<div class="diagram">{head}{marker}<div class="dview" tabindex="0">'
            f'<div class="dworld">{"".join(bands)}</div></div></div>')


PRACTICE_BAR = (
    '<div class="practice"><b>Practice mode.</b> Click anything. Your team '
    "never sees what you do here.<button data-restart>Start over"
    "</button></div>")


def script(script_id, trial="{}"):
    """The page of one script. trial: test values as JSON."""
    trial = json.loads(trial)
    sheet = load(script_id, trial)
    official = load(script_id) if trial else None
    practice = script_id.startswith(PRACTICE)
    bar = PRACTICE_BAR if practice else gone_banner(script_id)
    body = page.body(sheet, f"scripts/{script_id}.py", web=True, official=official)
    body = body.replace("<header>", "<header>" + badge(script_id), 1)  # top right
    return (bar + body
            + ("" if practice else version_list(script_id)))


def gone_banner(script_id):
    """The words at the top of an archived or a deleted page."""
    run = new_run()
    record = run.status_of(script_id)
    if not record:
        return ""
    esc = page.esc
    instead = record.get("instead")
    use = (f' Use <a href="#/s/{esc(instead)}">{esc(title_of(instead))}</a> instead.'
           if instead else "")
    reason = f" {esc(record['reason'])}" if record.get("reason") else ""
    who = record.get("name") or "A teammate"
    return (f'<div class="gone"><p><b>This page is {esc(record["state"])}.</b>{reason}{use}'
            f'<span class="cite"> {esc(who)} · {esc(record.get("date", ""))}</span></p>'
            f'<button class="small" data-restore="{esc(script_id)}">Restore</button></div>')


def title_of(script_id):
    try:
        return load(script_id).title
    except Exception:  # a broken script keeps its file name
        return script_id


# ---------------------------------------------------------------- files, versions

def versions(script_id):
    """Each version of the code of a script, oldest first."""
    run = new_run()
    code, template = run.files_of(script_id)
    found = []
    if code is not None or template is not None:
        found.append({"key": "file", "date": "", "name": "", "note": "",
                      "code": code, "template": template})
    found += [{"key": r["id"], "date": r.get("date", ""), "name": r.get("name", ""),
               "note": r.get("note", ""), "code": r["code"],
               "template": r.get("template") or None}
              for r in run.history("upload", script_id)]
    live = run.upload_of(script_id)
    current = live["id"] if live else "file"
    for v in found:
        v["current"] = v["key"] == current
    return found


def version_list(script_id):
    """The station that lists the versions, newest first. Empty for only one."""
    found = versions(script_id)
    if len(found) < 2:
        return ""
    esc = page.esc
    rows = []
    for number, v in reversed(list(enumerate(found, 1))):
        first = "Original file" if v["key"] == "file" else (
            f"Uploaded {v['date']}" + (f" by {v['name']}" if v["name"] else ""))
        now = ' <em class="tag signed">in use</em>' if v["current"] else ""
        again = ("" if v["current"] else
                 f'<button class="small" data-use-version="{esc(v["key"])}">Use this one again</button>')
        note = f" · {esc(v['note'])}" if v["note"] else ""
        rows.append(
            f'<li><div><b>File {number}</b>{now}<span class="cite">{esc(first)}{note}</span></div>'
            f'<span class="acts"><button class="small" data-download="{esc(v["key"])}">Download</button>'
            f"{again}</span></li>")
    return page.station("files", "File versions",
                        f'<ul class="library">{"".join(rows)}</ul>',
                        " <span>old files stay here</span>")


def download(script_id, version=""):
    """JSON list of [file name, text]. version "" is the version in use."""
    found = versions(script_id)
    pick = next((v for v in found if (v["key"] == version if version else v["current"])), None)
    if not pick:
        raise ValueError("That version is not there now. Reload the page.")
    stem = posixpath.basename(script_id)
    import showwork_values
    second = ".csv" if showwork_values.is_csv(pick["template"]) else ".audit.json"
    return json.dumps([[stem + ending, pick[key]]
                       for ending, key in ((".py", "code"), (second, "template"))
                       if pick[key] is not None])


def status(script_id):
    """"", "archived", or "deleted"."""
    record = new_run().status_of(script_id)
    return record["state"] if record else ""


def all_ids():
    """JSON list of the id of each script, also the deleted ones."""
    return json.dumps(showwork.Run(ROOT).scripts())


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


def trades():
    """The page where the team compares two options."""
    records = [r for r in new_run().records if r["script"] == ""]
    sheets = {i: s for i, s, _ in load_all() if s}
    return trade_list.view(records, sheets)


def source_of(fields):
    """Where a person says the value is: a script value, a file, a page, some text, a link."""
    file = str(fields.get("file") or "").strip()
    if file and not re.fullmatch(r"\w[\w.-]*", file):
        raise ValueError("Pick a file from the list.")
    url = str(fields.get("url") or "").strip()
    if url and not re.fullmatch(r"https?://\S+", url):
        raise ValueError("A link must start with http:// or https://")
    page_no = str(fields.get("page") or "").strip()
    if page_no and not page_no.isdigit():
        raise ValueError("The page number must be a whole number.")
    ref = str(fields.get("ref") or "").strip()
    if ref and not re.fullmatch(r"[\w/.-]+:\S+", ref):
        raise ValueError("Pick a value from the list.")
    quote = str(fields.get("quote") or "").strip()[:300]
    if (quote or page_no) and not file:
        raise ValueError("Pick the file that the text or the page is in.")
    return {"file": file, "ref": ref, "quote": quote, "page": int(page_no) if page_no else 0,
            "url": url, "src": str(fields.get("src") or "").strip()[:120]}


def upload_rules():
    """JSON: the biggest file in MB, and the kinds of file, for a new source."""
    return json.dumps({"mb": MAX_UPLOAD_MB, "types": list(UPLOAD_TYPES)})


def uploaded_sources():
    """JSON: the files that people added to the Sources tab, [{file, title, name, date, size, link}].

    link: the Google Sheet that the file is a copy of, or "".
    """
    mine = [r for r in quest_list.live(showwork.Run(ROOT).records)
            if r["type"] == "srcfile" and r["script"] == ""]
    return json.dumps([
        {**{k: r.get(k, "") for k in ("file", "title", "name", "date", "size")},
         "link": r.get("link", "") if GOOGLE_SHEET.fullmatch(str(r.get("link", ""))) else ""}
        for r in mine])


def workbook_text(encoded):
    """An .xlsx file in base64, as text with one line for each cell."""
    return showwork_workbook.text(base64.b64decode(encoded))


def trade_choices():
    """JSON of every value that a trade can take from a script."""
    return trade_list.choices([(i, s) for i, s, _ in load_all() if s])


def reports(waiting="[]"):
    """The page of bugs and ideas. waiting: JSON list of ids not yet shared."""
    return bugs.page(new_run().records, json.loads(waiting))


def library():
    """JSON list of [id, title, kind] of each script, for the Import page."""
    out = []
    run = new_run()
    for script_id, sheet, _ in load_all() + load_all(practice=True):
        if run.status_of(script_id):
            continue
        kind = ("old script with a template" if sheet and sheet.legacy
                else "practice" if script_id.startswith(PRACTICE) else "")
        out.append([script_id, sheet.title if sheet else script_id, kind])
    return json.dumps(out)


def scan(script_id):
    """What showwork reads in a script, line by line. For the Import page."""
    sheet = load(script_id)
    code = new_run().code_of(script_id)[0] or ""
    found = []

    def add(line, what, words):
        found.append({"line": line, "what": what, "words": words})

    for v in sheet.inputs:
        if v.link:
            where = f"from {v.link.sheet.title}"
        else:
            where = v.source.short if v.source else v.why or "our choice"
        add(v.line, "input", f"{v.label} = {v.text} ({where})")
    for v in sheet.steps:
        if v.code:
            add(v.line, "code", f"{v.label} = {v.text}")
        else:
            add(v.line, "step", f"{v.label} = {v.text} from {v.equation.text}")
    checks = [(v, c) for v in sheet.values for c in v.checks
              if c.diff is not None and (c.reference is not None or not c.requirement)]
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
    return showwork_notes.files_text(new_run(), script_id)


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

def sweep(script_id, trial, request):
    """One answer across a range of one or more inputs. Returns JSON.

    request: {"output": symbol, "shape": "" | "together" | "surface",
              "ranges": [{"ref": ..., "low": ..., "high": ...}],
              "points": how fine each line is, or None for the usual number}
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
    shape = ask.get("shape", "") if len(ranges) >= 2 else ""
    points = ask.get("points")
    most = 101 if shape == "surface" else 2001  # a surface has points x points
    if points is None:
        points = 25 if shape == "surface" else 41
    elif points != int(points) or not 2 <= points <= most:
        raise ValueError(f"Points must be a whole number from 2 to {most}.")
    points = int(points)
    for v, low, high in ranges:
        if not low < high:
            raise ValueError(f"{v.label}: the low end must be below the high end.")

    # a number that the browser cannot compute does not move on a chart
    fixed = [x for x in [out] + out.history() if x.code and (x.saved or sheet.legacy)]
    for x in fixed:
        pool = x.history(across=True) if x.uses else None
        for v, _, _ in ranges:
            if pool is None or v in pool:
                raise ValueError(f"The browser cannot draw this. {x.label} depends on "
                                 f"{v.label.lower()}, and the browser cannot compute it.")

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
    if shape:
        (a, low, high), (b, low2, high2) = ranges[:2]
        if a is b:
            raise ValueError("Pick two different inputs.")
    if shape == "surface":
        xs, ys = spaced(low, high, points), spaced(low2, high2, points)
        charts.append({
            "kind": "surface", "x": xs, "y": ys,
            "z": [curve(a, xs, {b: y * parse_unit(b.unit)[0]}) for y in ys],
            "title": f"{out.label} from {a.label.lower()} and {b.label.lower()}",
            "x_label": a.label, "x_unit": a.unit_text,
            "y_label": b.label, "y_unit": b.unit_text,
            "z_label": out.label, "z_unit": out.unit_text})
    elif shape == "together":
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


# ---------------------------------------------------------------- links

def feeds(sheet):
    """The id of each script that a sheet takes numbers from, also far ones."""
    found = set()
    for v in sheet.inputs:
        if v.link:
            found.add(v.link.sheet.id)
            found |= feeds(v.link.sheet)
    return found


def dependents(script_id):
    """(title, value) for each value of another page that comes from this one."""
    return [(sheet.title, v)
            for other, sheet, _ in load_all() if sheet and other != script_id
            for v in sheet.inputs if v.link and v.link.sheet.id == script_id]


def value_row(v):
    return {"symbol": v.symbol, "label": v.label, "text": v.text,
            "dims": showwork.dims_text(v.dims)}


def require_choices(script_id):
    """JSON: the values of a page, their units, and its requirements now."""
    sheet = load(script_id)
    values = [{"symbol": v.symbol, "label": v.label, "text": v.text,
               "unit": v.unit, "units": showwork.unit_choices(v)}
              for v in sheet.values]
    rules = {c.requirement["id"]: c.requirement
             for _, c in sheet.every_check() if c.requirement}
    return json.dumps({"values": values, "rules": rules, "checks": script_checks(sheet)})


def limit_part(v, fields):
    """The rule, the numbers, and the unit of a limit that a person typed."""
    rule = fields.get("rule")
    if rule not in showwork.RULES:
        raise ValueError("Pick a rule.")
    unit = fields.get("unit") or v.unit
    if unit not in showwork.unit_choices(v):
        raise ValueError("Pick a unit for this value.")
    low = as_number(fields.get("low"))
    if low is None:
        raise ValueError("Type the number.")
    part = {"rule": rule, "low": low, "unit": unit}
    high = tol = 0
    if rule == "between":
        high = as_number(fields.get("high"))
        if high is None or high < low:
            raise ValueError("Type a second number that is not smaller.")
        part["high"] = high
    if rule == "equal":
        tol = as_number(fields.get("tol")) or 0
        if tol < 0:
            raise ValueError("The allowed difference cannot be negative.")
        part["tol"] = tol
    part["limit"] = showwork.limit_text(rule, low, high, tol, unit)
    return part


def require_part(sheet, records, fields):
    """The part of a "require" record that says the value and the limit."""
    v = sheet.value(fields.get("item"))
    part = {"item": v.symbol, "label": v.label, **limit_part(v, fields),
            "text": str(fields.get("text") or "").strip()}
    old = fields.get("replaces")
    if old:
        if not any(r["id"] == old and r["type"] == "require" for r in records):
            raise ValueError("That requirement is not there now. Reload the page.")
        part["replaces"] = old
    return part


def script_check(sheet, symbol, label):
    """(value, check) for one check of the script."""
    v = sheet.value(symbol)
    for c in v.checks:
        if c.label == label and c.reference is not None:
            return v, c
    raise ValueError("That check is not there now. Reload the page.")


def tune_part(sheet, fields):
    """The part of a "tune" record: what happens to a check of the script."""
    v, c = script_check(sheet, fields.get("item"), fields.get("check"))
    what = fields.get("what")
    states = {"remove": "removed", "restore": "restored", "edit": "edited"}
    if what not in states:
        raise ValueError("Pick what to do with the check.")
    part = {"item": v.symbol, "check": c.label, "label": c.label,
            "on": what != "remove", "state": states[what],
            "text": str(fields.get("text") or "").strip()}
    if what == "edit" and fields.get("rule"):
        if c.equation:
            raise ValueError("The script computes this reference. "
                             "You can change only the allowed difference.")
        part.update(limit_part(v, fields))
    elif what == "edit":
        tol = as_number(fields.get("tol"))
        if tol is None or tol < 0:
            raise ValueError("Type the allowed difference. It cannot be negative.")
        part.update(tol=tol, limit=f"±{tol:.6g}%")
    return part


def script_checks(sheet):
    """What the edit box shows for each check of the script."""
    found = []
    for v in sheet.values:
        for c in v.checks:
            if c.reference is None:
                continue
            entry = {"item": v.symbol, "check": c.label, "label": v.label,
                     "text": v.text, "equation": bool(c.equation),
                     "edited": bool(c.edited)}
            if c.requirement:  # already a limit of the team
                entry.update({k: c.requirement.get(k)
                              for k in ("rule", "low", "high", "tol", "unit")})
            else:
                scale = showwork.parse_unit(v.unit)[0]
                entry.update(rule="equal", unit=v.unit, expected=c.expected,
                             low=float(f"{c.reference / scale:.10g}"),
                             tol=float(f"{c.within * 100:.6g}"))
            found.append(entry)
    return found


def checks_page():
    """Every check of every script, on one page."""
    run = new_run()
    order = ["fail", "warn", "accepted", "pass"]
    blocks, passed, total, stopped = [], 0, 0, 0
    for script_id, sheet, error in load_all():
        if run.status_of(script_id):
            continue
        head = (f'<a href="#/s/{page.esc(script_id)}">'
                f"{page.esc(sheet.title if sheet else script_id)}</a> "
                f"<small>{page.esc(script_id)}</small>")
        if not sheet:
            stopped += 1
            blocks.append((0, f'<section class="checkpage fail"><h2>{head}</h2>'
                              "<p>This script did not run.</p></section>"))
            continue
        kind, words = state(sheet)
        found = sheet.every_check()
        total += len(found)
        passed += sum(c.ok or bool(c.accepted) for _, c in found)
        inside = (page.check_list(sheet, True, script_id)
                  or '<p class="cite">No checks. Open the script to add a requirement.</p>')
        blocks.append((order.index(kind),
                       f'<section class="checkpage {kind}"><h2>{head}'
                       f'<em class="tag {kind}">{words}</em></h2>{inside}</section>'))
    sum_up = f"{passed} of {page.many(total, 'check')} pass."
    if stopped:
        sum_up += f" {page.many(stopped, 'script')} did not run."
    rows = "".join(block for _, block in sorted(blocks, key=lambda b: b[0]))
    return (f'<header><h1>Checks</h1><p class="sub">{sum_up}</p>'
            '<p class="cite">To add a requirement, open a script and click '
            "“+ Add requirement”.</p></header>" + (rows or "<p>No scripts yet.</p>"))


def link_targets():
    """JSON list of [id, title] of each page that can take a number."""
    run = new_run()
    return json.dumps([[i, sheet.title] for i, sheet, _ in load_all()
                       if sheet and not run.status_of(i)
                       and any(v.scripted is not None for v in sheet.inputs)])


def link_choices(script_id):
    """JSON: the values of a page that can be linked, and where from.

    A page that already takes a number from this one is not a source.
    """
    sheet = load(script_id)
    run = new_run()
    inputs = [dict(value_row(v), linked=v.link.sheet.id if v.web_link else "")
              for v in sheet.inputs if v.scripted is not None]
    sources = []
    for other, source, _ in load_all():
        if (not source or other == script_id or run.status_of(other)
                or script_id in feeds(source)):
            continue
        rows = [dict(value_row(v), answer=v in source.answers) for v in source.values]
        rows.sort(key=lambda r: not r["answer"])
        sources.append({"id": other, "title": source.title, "values": rows})
    return json.dumps({"title": sheet.title, "inputs": inputs, "sources": sources})


def link_part(script_id, fields):
    """The part of a record that makes or removes a link."""
    sheet = load(script_id)
    v = sheet.value(fields.get("item"))
    if v.scripted is None:
        raise ValueError("Only a starting value of this page can take a number. "
                         "A link that the code makes stays in the code.")
    source = str(fields.get("source") or "")
    if not source:
        if not v.web_link and not v.broken_link:
            raise ValueError("That value has no link now. Reload the page.")
        return {"item": v.symbol, "label": v.label, "source": "", "source_item": ""}
    if source == script_id:
        raise ValueError("A page cannot take a number from itself.")
    other = load(source)
    theirs = other.value(fields.get("source_item"))
    if theirs.dims != v.dims:
        raise ValueError(
            f"The units do not match. {v.label} is in {v.unit_text or 'no unit'}, "
            f"and {theirs.label} is in {theirs.unit_text or 'no unit'}.")
    if script_id in feeds(other):
        raise ValueError(f"“{other.title}” already takes a number from this page. "
                         "A loop cannot work.")
    return {"item": v.symbol, "label": v.label, "source": source,
            "source_item": theirs.symbol}


# ---------------------------------------------------------------- a new file

def upload_part(script_id, fields):
    """(the part of a record that holds a new version, the sheet that it makes).

    The new file must run, and must keep each value that a link uses.
    """
    code = str(fields.get("code") or "").replace("\r\n", "\n")
    template = str(fields.get("template") or "").replace("\r\n", "\n").strip()
    if not code.strip():
        raise ValueError("The new file is empty.")
    if len(code) + len(template) > 400000:
        raise ValueError("That file is too large. The limit is 400 kB.")
    if not showwork.SCRIPT_ID.fullmatch(script_id) or script_id.startswith(PRACTICE):
        raise ValueError("Use another name. Only letters, numbers, - and _ work.")
    run = new_run()
    if script_id in run.scripts():
        old_code, old_template = run.code_of(script_id)
        if ((old_code or "").rstrip() == code.rstrip()
                and (old_template or "").strip() == template):
            raise ValueError("This is the same file as the one in use."
                             + (" If the numbers changed, pick the new CSV file also."
                                if old_template else ""))
    part = {"code": code, "template": template, "over": run.mark_of(script_id),
            "note": str(fields.get("note") or "").strip()}
    trial = new_run()
    trial.records.append(dict(part, type="upload", script=script_id,
                              id="99999999-999999-ffff"))
    sheet = trial.load(script_id)  # raises what Python says about the file
    keep = {v.symbol: v for v in sheet.values}
    lost = [f"“{title}” takes {v.link.label} ({v.link.symbol}) from this page."
            for title, v in dependents(script_id)
            if v.link.symbol not in keep or keep[v.link.symbol].dims != v.link.dims]
    have = {v.symbol for v in sheet.inputs}
    lost += [f"This page takes {link.get('label', symbol)} ({symbol}) from another script."
             for symbol, link in run.links_of(script_id).items() if symbol not in have]
    if lost:
        raise ValueError("The new file breaks a link. " + " ".join(dict.fromkeys(lost))
                         + " Keep that symbol and its unit, or remove the link first.")
    return part, sheet


def upload_preview(script_id, code, template=""):
    """JSON: what changes if this file replaces the one in use."""
    _, after = upload_part(script_id, {"code": code, "template": template})
    try:
        before = load(script_id)
    except Exception:  # a broken or a new script has nothing to compare
        before = None
    old = {v.symbol: v for v in before.values} if before else {}
    new = {v.symbol: v for v in after.values}
    answers = [[v.label, old[v.symbol].text if v.symbol in old else "new", v.text,
                page.is_bad(v)] for v in after.answers]
    kind, words = state(after)
    return json.dumps({
        "answers": answers, "state": kind, "words": words,
        "added": [new[s].label for s in new if s not in old] if before else [],
        "removed": [old[s].label for s in old if s not in new]})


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


def status_part(script_id, fields):
    """The part of a record that archives, deletes, or restores a page."""
    state_word = fields.get("state")
    if state_word not in ("archived", "deleted", "active"):
        raise ValueError("Pick archive, delete, or restore.")
    run = showwork.Run(ROOT)
    if script_id not in run.scripts() or script_id.startswith(PRACTICE):
        raise ValueError("That page is not there now. Reload the page.")
    if state_word == "deleted":
        users = dependents(script_id)
        if users:
            names = " and ".join(dict.fromkeys(f"“{title}”" for title, _ in users))
            raise ValueError(f"{names} takes a number from this page. Remove that "
                             "link first, or archive this page.")
    instead = str(fields.get("instead") or "")
    if instead and (instead == script_id or instead not in run.scripts()):
        raise ValueError("Pick another page to use instead.")
    return {"state": state_word, "instead": instead,
            "reason": str(fields.get("reason") or "").strip()[:200]}


def person(name):
    """Refuse the name of a program."""
    if avatar.is_ai(name):
        raise ValueError("A person must sign this. Type your own name, "
                         "not the name of an AI.")


def hold_frozen(sheet, trial):
    """Refuse new official values that move a frozen number."""
    wanted = trial.get(sheet.id, {})
    changed = {v.symbol: wanted[v.symbol] for v in sheet.inputs
               if not v.link and v.symbol in wanted and wanted[v.symbol] != v.given}
    if design_page.freezes(sheet.run.records):
        design_page.keep_frozen(new_run(), new_run({sheet.id: changed}))


def new_record(kind, script_id, fields, trial="{}"):
    """The file that saves something a person did.

    kind: signoff, comment, flag, accept, close, version, freeze, quest, claim,
    found, person, report, fix, upload, link, status, mark, reason, require, tune, words,
    or tag (drop a quest, or mark a value as a fudge factor).
    script_id ""
    is for a person, a report, or a quest with no script.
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
    person(name)
    now = datetime.now(timezone.utc)
    record_id = now.strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(2)
    record = {"type": kind, "id": record_id, "script": script_id,
              "date": datetime.now().strftime("%Y-%m-%d"), "name": name}
    # These change what a page is. A new or a broken script must work here too.
    if kind in ("upload", "status", "link"):
        if not script_id:
            raise ValueError("Pick a script first.")
        if kind == "upload":
            record.update(upload_part(script_id, fields)[0])
        elif kind == "status":
            need("name", "Type your name.")
            record.update(status_part(script_id, fields))
        else:
            record.update(link_part(script_id, fields))
        record["at"] = now.strftime("%f")  # the latest one wins
        return saved(script_id, record)
    if script_id:
        sheet = load(script_id)  # official values only, never test values
        records = sheet.records
    elif kind in ("quest", "claim", "found", "close", "person", "report", "fix",
                  "qedit", "qnote", "trade", "fedit", "srcfile", "tag"):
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
    elif kind == "require":
        need("name", "Type your name.")
        record.update(require_part(sheet, records, fields))
        record["at"] = now.strftime("%f")
    elif kind == "tune":
        need("name", "Type your name.")
        record.update(tune_part(sheet, fields))
        record["at"] = now.strftime("%f")
    elif kind == "words":
        record.update(showwork_words.part(sheet, fields))
        record["at"] = now.strftime("%f")  # the latest one wins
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
        closable = ("flag", "accept", "comment", "quest", "claim", "found",
                    "require", "qnote", "trade", "freeze", "signoff")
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
    elif kind == "trade":
        need("name", "Type your name.")
        key = str(fields.get("trade") or "")
        if key and not any(t["key"] == key for t in trade_list.trades(records)):
            raise ValueError("That trade is not there now. Reload the page.")
        record.update(trade_list.part(fields, load), at=now.strftime("%f"))
        if key:
            record["trade"] = key  # an edit: the latest record of a key wins
    elif kind == "srcfile":
        # A file that a person adds to the Sources tab. The page puts the file itself in sources/.
        file = str(fields.get("file") or "").strip()
        if not re.fullmatch(r"\w[\w.-]*\.(" + "|".join(UPLOAD_TYPES) + ")", file, re.I):
            raise ValueError("A source must be a " + ", ".join(t.upper() for t in UPLOAD_TYPES)
                             + " file with a plain name.")
        size = int(fields.get("size") or 0)
        if size <= 0 or size > MAX_UPLOAD_MB * 1024 * 1024:
            raise ValueError(f"The file is too big. The limit is {MAX_UPLOAD_MB} MB.")
        need("name", "Type your name.")
        link = str(fields.get("link") or "").strip()
        if link and not GOOGLE_SHEET.fullmatch(link):
            raise ValueError("The link must start with https://docs.google.com/spreadsheets/")
        if link:
            record["link"] = link
        if any(r["type"] == "srcfile" and r.get("file", "").lower() == file.lower()
               for r in quest_list.live(records)):
            raise ValueError("A file with this name is there already. Rename your file.")
        record.update(file=file, size=size,
                      title=(str(fields.get("title") or "").strip() or file)[:140])
    elif kind == "fedit":
        # An edit of a result that a person turned in. The old value stays in the history.
        target = next((r for r in quest_list.live(records) if r["type"] == "found"
                       and r["id"] == fields.get("result")), None)
        if not target:
            raise ValueError("That result is not there now. Reload the page.")
        q = next((q for q in quest_list.quests(records, sheet)
                  if q["key"] == target.get("quest")), None)
        need("name", "Type your name.")
        source = source_of(fields)
        got, number = "", None  # a value of a script comes from the script, always the latest
        if not source["ref"]:
            got = need("got", "Type what you got.")
            if q and q["number"]:
                number = as_number(got)
                got = f"{got} {q['unit']}".strip()
        if fields.get("how") not in callout.HOW:
            raise ValueError("Pick how you got it.")
        record.update(result=target["id"], quest=target.get("quest", ""),
                      item=target.get("item", ""), label=target.get("label", ""),
                      got=got, number=number, how=fields["how"],
                      text=need("text", "Say how you got it."), **source,
                      at=now.strftime("%f"))  # the latest one wins
    elif kind in ("qedit", "qnote"):
        q = next((q for q in quest_list.quests(records, sheet)
                  if q["key"] == fields.get("quest")), None)
        if kind == "qnote":  # a comment also fits a finished quest
            if not q and any(r["type"] == "found" and r.get("quest") == fields.get("quest")
                             for r in quest_list.live(records)):
                q = {"key": fields.get("quest")}
            if not q:
                raise ValueError("That quest is not open now. Reload the page.")
        elif not q or q["results"]:
            raise ValueError("That quest is not open now. Reload the page.")
        need("name", "Type your name.")
        if kind == "qnote":
            record.update(quest=q["key"], text=need("text", "Write the comment first."))
        else:
            if fields.get("how") not in callout.HOW and fields.get("how"):
                raise ValueError("Pick how to get it.")
            priority = fields.get("priority") or ""
            if priority and priority not in quest_list.PRIORITY:
                raise ValueError("Pick High, Medium or Low.")
            record.update(quest=q["key"], title=need("title", "Say which value you need."),
                          how=fields.get("how") or "", priority=priority,
                          text=str(fields.get("text") or "").strip(),
                          at=now.strftime("%f"))  # the latest one wins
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
            source = source_of(fields)
            got, number = "", None  # a value of a script comes from the script, always the latest
            if not source["ref"]:
                got = need("got", "Type what you got.")
                if q["number"]:
                    number = as_number(got)
                    got = f"{got} {q['unit']}".strip()
            if fields.get("how") not in callout.HOW:
                raise ValueError("Pick how you got it.")
            proof = need("text", "Say how you got it.")
            need("name", "Type your name to sign off.")
            record.update(quest=q["key"], item=q["item"], label=q["title"],
                          got=got, number=number, how=fields["how"], text=proof,
                          **source)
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
        hold_frozen(sheet, json.loads(trial))
    elif kind == "freeze":
        need("name", "Type your name to freeze a value.")
        record.update(design_page.freeze_part(sheet.value(fields.get("item")), fields),
                      at=now.strftime("%f"))
    elif kind == "mark":
        v = sheet.value(fields.get("item"))
        if v.equation or v.code or v.link:
            raise ValueError("Only a starting value of this page can move.")
        record.update(item=v.symbol, label=v.label, trivial=bool(fields.get("trivial")),
                      at=now.strftime("%f"))
    elif kind == "tag":
        need("name", "Type your name.")
        tag = str(fields.get("tag") or "")
        if tag not in ("", "dropped", "fudge"):
            raise ValueError("Pick a mark from the list.")
        quest = str(fields.get("quest") or "")
        if quest:  # drop a quest, or bring it back
            if tag not in ("", "dropped"):
                raise ValueError("A quest can only be dropped or brought back.")
            q = next((q for q in quest_list.quests(records, sheet) if q["key"] == quest), None)
            if not q:
                raise ValueError("That quest is not there now. Reload the page.")
            record.update(quest=quest, item="", label=q["title"])
        else:  # mark a value, or clear the mark
            if tag == "dropped" or not sheet:
                raise ValueError("Pick a value to mark.")
            v = sheet.value(fields.get("item"))
            if v.link:
                raise ValueError("Mark the value on the script that makes it.")
            record.update(quest="", item=v.symbol, label=v.label)
        record.update(tag=tag, text=str(fields.get("text") or "").strip()[:300],
                      at=now.strftime("%f"))
    elif kind == "reason":
        v = sheet.value(fields.get("item"))
        record.update(item=v.symbol, label=v.label,
                      text=str(fields.get("text") or "").strip(),
                      at=now.strftime("%f"))
    else:
        raise ValueError(f"Unknown kind of record: {kind}")

    folder = "people" if kind == "person" else script_id or "general"
    if kind in ("report", "fix"):
        folder = "reports"
        if fields.get("practice"):  # from the Tutorial page: it stays there
            folder, record["practice"] = "tutorial/reports", True
    return saved(folder, record)


def saved(folder, record):
    return json.dumps({
        "path": f"records/{folder}/{record['id']}-{record['type']}.json",
        "content": json.dumps(record, indent=1, ensure_ascii=False) + "\n",
        "record": record})
