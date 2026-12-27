"""The Design page: what the team froze, what to settle, and what a change moves.

scripts/design.json puts values in groups and says which values a trade decides.
A "freeze" record holds a number that a person fixed. The cut dimensions come
from sheet.fusion. This file has no browser code and no math of its own.

The state of a value is the first rule of RULE that fits.
"""
import json
import math
import re
from pathlib import Path

import showwork
import showwork_avatar as avatar
import showwork_page as page
import showwork_quests as quest_list
import showwork_trades as trade_list
from showwork import parse_unit

esc = page.esc

RULE = (
    ("moved", "Moved", "A person froze the value, but the number is different now."),
    ("frozen", "Frozen", "The number is the one that a person froze."),
    ("held", "Held", "A frozen value is computed from this value."),
    ("open", "To settle", "A number behind it is not verified, a trade or quest about it is open, "
                          "or its own check fails and nobody accepted it."),
    ("flexible", "Flexible", "None of these."),
)
NAMES = {key: name for key, name, _ in RULE}
OTHERS = "Other inputs"
ORDER = "Before we order"
SAME = 1e-6  # two numbers this close are the same number


def _config(root):
    """The data of scripts/design.json, and a function that reads one ref."""
    data = json.loads((Path(root) / "scripts" / "design.json").read_text(encoding="utf-8"))

    def split(ref):
        script, _, symbol = ref.partition(":")
        return data.get("prefix", "") + script, symbol

    return data, split


def read_config(root):
    """[(name, value refs, check refs)] of the groups. A ref is (script id, symbol)."""
    data, split = _config(root)
    return [(g["name"], [split(r) for r in g["values"]], [split(r) for r in g.get("checks", [])])
            for g in data["groups"]]


def read_links(root):
    """[(trade key, value refs)]: the values that each trade decides."""
    data, split = _config(root)
    return [(t["key"], [split(r) for r in t["values"]]) for t in data.get("trades", [])]


def read_derived(root):
    """The refs of starting values that follow from another choice. The page leaves them out."""
    data, split = _config(root)
    return {split(r) for r in data.get("derived", {})}


def read_requirements(root):
    """The top level requirements of the system, with the values that answer each one."""
    data, split = _config(root)
    found = data.get("requirements") or {}
    return {**found, "items": [{"text": i["text"], "source": i.get("source", ""), "values": [split(r) for r in i.get("values", [])]}
                               for i in found.get("items", [])]}


# ---------------------------------------------------------------- freezes

def freezes(records):
    """{(script, symbol): record}: the newest freeze of each value, if nobody closed it.

    A program cannot freeze a value, see showwork_avatar.is_ai.
    """
    closed = {r.get("target") for r in records if r["type"] == "close"}
    newest = {}
    for r in sorted((r for r in records if r["type"] == "freeze"), key=showwork.order):
        name = str(r.get("name", "")).strip()
        if name and not avatar.is_ai(name):
            newest[r["script"], r.get("item")] = r
    return {key: r for key, r in newest.items() if r["id"] not in closed}


def matches(v, record):
    """True if the number of v is the number that the record froze."""
    try:
        scale, dims = parse_unit(record["unit"])
        frozen = float(record["value"]) * scale
    except (KeyError, TypeError, ValueError):
        return False
    return dims == v.dims and math.isclose(v.si, frozen, rel_tol=SAME)


def same_number(recorded, v):
    """True if the text of a record, such as "3.4 mm (0.134 in)", is the number of v now."""
    text = str(recorded).split(" (")[0].strip()
    found = re.match(r"([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s*(.*)$", text)
    if found:
        unit = found[2].replace("·", "*").replace("²", "^2").replace("³", "^3") or "-"
        try:
            scale, dims = parse_unit(unit)
            if dims == v.dims:  # a record shows four figures
                return math.isclose(v.si, float(found[1]) * scale, rel_tol=5e-4)
        except (KeyError, TypeError, ValueError):
            pass
    return text == v.plain.split(" (")[0]


def freeze_part(v, fields):
    """The part of a "freeze" record for one value.

    fields["seen"]: the number that the person saw, to refuse a number that
    changed since the page was drawn.
    """
    if v.link:
        raise ValueError(f"Freeze {v.label} on the script that computes it.")
    if v.verdict:
        raise ValueError("A person cannot freeze a check.")
    seen = fields.get("seen")
    if seen and seen != v.plain:
        raise ValueError(f"{v.label} is {v.plain} now. Reload the page and check it again.")
    return {"item": v.symbol, "label": v.label, "value": v.shown, "unit": v.unit,
            "shown": v.plain, "note": str(fields.get("note") or "").strip()[:300]}


def is_part(v):
    """True for a standard part that a rule picks from a table, such as an O-ring."""
    return bool(v.table and (v.equation or v.code))


def owner(v):
    """The value that computes a number. A copy in another script points to it."""
    while v.link:
        v = v.link
    return v


def moved(run):
    """The freeze records whose number is different now, or gone."""
    found = []
    for (script, symbol), record in freezes(run.records).items():
        if script.startswith("tutorial/") or run.status_of(script):
            continue
        try:
            v = run.load(script).value(symbol)
        except Exception:  # the script does not run, or the value is gone
            found.append(record)
            continue
        if not matches(v, record):
            found.append(record)
    return found


def keep_frozen(before, after):
    """Refuse a change that moves a frozen number.

    before, after: a showwork.Run with the old and with the new starting values.
    """
    found = []
    for (script, symbol), record in freezes(before.records).items():
        if script.startswith("tutorial/") or before.status_of(script):
            continue
        try:
            old = before.load(script).value(symbol)
        except Exception:  # it is gone already, so it cannot move more
            continue
        try:
            new = after.load(script).value(symbol)
        except Exception:
            found.append((old, record))
            continue
        other = (not math.isclose(old.si, new.si, rel_tol=SAME)
                 and not matches(new, record))  # back to the frozen number is fine
        # A number from a CSV file stays the same, but it is out of date then.
        stale = (any(u.stale for u in [new] + new.history(across=True))
                 and not any(u.stale for u in [old] + old.history(across=True)))
        if other or stale:
            found.append((old, record))
    if found:
        names = ", ".join(f"{v.label} (frozen at {r.get('shown', '')} by {r.get('name', '')})"
                          for v, r in found)
        raise ValueError(f"This change moves frozen values: {names}. "
                         "Unfreeze them first on the Design page.")


LOCK_PATH = ('<path d="M4.5 7V5a3.5 3.5 0 0 1 7 0v2H13v8H3V7zm1.7 0h3.6V5a1.8 1.8 0 0 0-3.6 0z"/>')


def lock(v, record):
    """A small lock for a frozen value. It is red if the number moved."""
    same = matches(v, record)
    words = (f"Frozen by {record.get('name', '')} on {record.get('date', '')}" if same else
             f"Moved: {record.get('name', '')} froze it at {record.get('shown', '')}")
    return (f'<svg class="dz-lock{"" if same else " moved"}" viewBox="0 0 16 16" role="img" '
            f'aria-label="{esc(words)}" data-tip="{esc(words)}">{LOCK_PATH}</svg>')


# ---------------------------------------------------------------- checks

def numbers(c):
    """What a check compares, with its numbers."""
    if not c.got:
        return c.if_not
    if c.requirement or c.limit or c.verdict or c.diff is None:
        return c.got
    return f"{c.got}, expected {c.expected} ({c.diff:+.0%})"


def is_unmet(c):
    return not c.ok and not c.accepted


def level_of(c):
    return "warn" if c.level == "warn" else "fail"


def check_line(v, c):
    """One check of the value v in a "Must hold" list."""
    if c.accepted:
        mark, sign = "accepted", "✓"
    elif c.ok:
        mark, sign = "pass", "✓"
    else:
        mark = level_of(c)
        sign = "!" if mark == "warn" else "✗"
    words = {"pass": "Met", "accepted": "Accepted", "warn": "Warning", "fail": "Not met"}[mark]
    who = ""
    said = c.requirement
    if said:
        limit = str(said.get("limit", ""))
        if limit and limit not in c.label:
            who += f" · limit: {esc(limit)}"
        who += f" · set by {esc(said.get('name', ''))}"
        if said.get("text"):
            who += f": {esc(said['text'])}"
    if c.accepted:
        who += (f" · accepted by {esc(c.accepted.get('name', ''))}: "
                f"{esc(c.accepted.get('reason', ''))}")
    key = (f' data-dz-check="{esc(ref_of(v))}|{esc(c.label)}" data-name="{esc(c.label)}"'
           if is_unmet(c) else "")
    return (f'<li class="{mark}"{key}><i class="dz-sign" role="img" aria-label="{words}">{sign}</i>'
            f"<span><b>{esc(c.label)}</b> · {esc(numbers(c))}"
            f'<span class="cite">{who}</span></span></li>')


# ---------------------------------------------------------------- the model

class Model:
    """Each listed value, with what it rests on and what rests on it."""

    def __init__(self, sheets, records, config, errors=None, links=(), derived=(),
                 requirements=None):
        """sheets: {script id: sheet} of the live scripts. records: all records."""
        self.sheets, self.records = sheets, records
        self.errors = errors or {}
        self.requirements = requirements or {}
        self.freeze = {key: r for key, r in freezes(records).items()
                       if key[0] in sheets or key[0] in self.errors}
        self.copies, self.children = {}, {}
        for sheet in sheets.values():
            for v in sheet.values:
                if v.link:
                    self.copies.setdefault(owner(v), []).append(v)
                for u in [*v.uses.values(), *([v.link] if v.link else [])]:
                    self.children.setdefault(u, []).append(v)
        self.trades = trade_list.trades([r for r in records if r["script"] == ""])
        by_key = {t["key"]: t for t in self.trades}
        self.linked = {}  # value -> the trades that decide it
        for key, refs in links:
            for v in map(self.find, refs):
                if v and key in by_key:
                    self.linked.setdefault(owner(v), []).append(by_key[key])
        self._quests, self._behind = {}, {}
        # The cut dimensions, as each script lists them for CAD.
        self.cuts = [(name, meaning, owner(v))
                     for sid in sorted(sheets)
                     for name, v, _, meaning in getattr(sheets[sid], "fusion", None) or []]
        cut = {v for _, _, v in self.cuts}
        self.groups, self.missing = [], {}
        listed, covered = set(), set()
        for name, refs, check_refs in config:
            values = [v for v in map(self.find, refs) if v]
            checks = [v for v in map(self.find, check_refs) if v]
            self.missing[name] = [f"{s}:{y}" for s, y in refs + check_refs if not self.find((s, y))]
            self.groups.append((name, values, checks))
            listed.update(values)
            covered.update(values + checks)
        # The other starting values that a person can change, and each other frozen value.
        extra = [v for sid in sorted(sheets) for v in sheets[sid].inputs
                 if not v.link and v not in listed and v not in cut
                 and ((sid, v.symbol) not in derived or (sid, v.symbol) in self.freeze)
                 and (v.group == "judgment" or (sid, v.symbol) in self.freeze)]
        for key in self.freeze:
            v = self.find(key)
            if v and v not in listed and v not in cut and v not in extra:
                extra.append(v)
        covered.update(extra)
        # A requirement on a value of no group still shows.
        loose = [v for sheet in sheets.values() for v in sheet.values
                 if not v.link and v not in covered
                 and any(c.requirement for _, c in self.checks(v))]
        self.others = (extra, loose)
        self.listed = listed | set(extra) | cut
        self.checked = {v for _, _, checks in self.groups for v in checks} | set(loose)
        self.held = {}  # value -> the frozen values that are computed from it
        for key in self.freeze:
            v = self.find(key)
            for u in self.behind(v) if v else []:
                if u is not v:
                    self.held.setdefault(u, []).append(v)

    def find(self, key):
        sheet = self.sheets.get(key[0])
        if not sheet:
            return None
        try:
            return sheet.value(key[1])
        except ValueError:
            return None

    def checks(self, v):
        """(value, check): the checks of v, and the marks and limits on its copies."""
        found = [(v, c) for c in v.checks]
        for copy in self.copies.get(v, []):
            found += [(copy, c) for c in copy.checks
                      if c.requirement or c.unverified or c.flag or c.reference is not None]
        return found

    def behind(self, v):
        """v and each value that it comes from, also in other scripts."""
        if v not in self._behind:
            self._behind[v] = page.unique(owner(u) for u in [v] + v.history(across=True))
        return self._behind[v]

    def not_verified(self, v):
        return any(c.unverified and is_unmet(c) for _, c in self.checks(v))

    def can_sign(self, v):
        """True if a sign-off clears the "not verified" mark of v."""
        return (not v.link and v in v.sheet.inputs
                and any(c.unverified and is_unmet(c) for c in v.checks))

    def unsettled(self, v):
        """The values behind v (also v) that nobody verified."""
        return [u for u in self.behind(v) if self.not_verified(u)]

    def failing(self, v):
        return [c for _, c in self.checks(v) if is_unmet(c) and not c.unverified]

    def open_trades(self, v):
        return [t for t in self.linked.get(v, []) if decided(t) is None]

    def quests_of(self, sheet):
        """The open quests of one script."""
        if sheet.id not in self._quests:
            self._quests[sheet.id] = [q for q in quest_list.quests(sheet.records, sheet)
                                      if quest_list.is_open(q)]
        return self._quests[sheet.id]

    def open_quests(self, v):
        return [q for x in [v] + self.copies.get(v, [])
                for q in self.quests_of(x.sheet) if q["item"] == x.symbol]

    def blockers(self, v):
        """The words for each thing to settle. The urgent ones come first."""
        found = [f"Trade open: {short_title(t)}" for t in self.open_trades(v)]
        found += [f"Check fails: {c.label}" for c in self.failing(v)]
        found += ["Not verified" if u is v else f"Not verified: {u.label}" for u in self.unsettled(v)]
        found += [f"Open quest: {q['title']}" for q in self.open_quests(v)]
        return page.unique(found)

    def record_of(self, v):
        return self.freeze.get((v.sheet.id, v.symbol))

    def state(self, v):
        record = self.record_of(v)
        if record:
            return "frozen" if matches(v, record) else "moved"
        if v in self.held:
            return "held"
        return "open" if self.blockers(v) else "flexible"

    def downstream(self, v):
        """Each value that can change when v changes."""
        seen, stack = {v: None}, [v]
        while stack:
            for w in self.children.get(stack.pop(), []):
                if w not in seen:
                    seen[w] = None
                    stack.append(w)
        return [w for w in page.unique(owner(w) for w in seen) if w is not v]

    def trades_of(self, v):
        """The trades that decide v, or that show v in a row."""
        found = list(self.linked.get(v, []))
        for t in self.trades:
            for cell in (c for row in t["rows"] for c in row["cells"] if "ref" in c):
                x = self.find(trade_list.split_ref(cell["ref"]))
                if x is not None and owner(x) is v and t not in found:
                    found.append(t)
        return found

    def signoffs(self, v):
        """The sign-off records of v and of its copies, without the ones taken back."""
        holders = {(x.sheet.id, x.symbol) for x in [v, *self.copies.get(v, [])]}
        taken_back = {r.get("target") for r in self.records if r["type"] == "close"}
        return [r for r in self.records if r["id"] not in taken_back
                and r["type"] == "signoff" and (r["script"], r.get("item")) in holders]

    def freeze_history(self, v):
        """(freeze record, the record that ended it or None), for each freeze of v."""
        closes = {r.get("target"): r for r in self.records if r["type"] == "close"}
        return [(r, closes.get(r["id"])) for r in self.records
                if (r["type"], r["script"], r.get("item")) == ("freeze", v.sheet.id, v.symbol)]

    def must_hold(self, values, checks):
        """(limits of a person, script checks) of one group, as (value, check)."""
        limits, rest = {}, {}
        for v in page.unique(values + checks):
            for _, c in self.checks(v):
                if c.unverified:
                    continue
                if c.requirement:
                    limits[id(c)] = (v, c)
                elif v in checks or is_unmet(c):
                    rest[id(c)] = (v, c)
        return list(limits.values()), list(rest.values())


def decided(trade):
    """The winner that a person picked, or None."""
    name = str(trade.get("name", "")).strip()
    won = trade.get("winner")
    if won is None or not name or avatar.is_ai(name):
        return None
    return trade["options"][won]


def short_title(trade):
    return str(trade.get("title", "")).split(":")[0]


# ---------------------------------------------------------------- HTML

def ref_of(v):
    return f"{v.sheet.id}:{v.symbol}"


def open_button(v, words=None):
    return f'<button type="button" class="dz-link" data-dz-go="{esc(ref_of(v))}">{esc(words or v.label)}</button>'


def who_when(record):
    return f"{record.get('name', '')} · {record.get('date', '')}"


def short_why(model, v, state):
    """The column "Blocker, or frozen by"."""
    record = model.record_of(v)
    tags = ""
    if state in ("frozen", "moved", "held") and model.open_trades(v):
        tags = ' <em class="tag warn">trade open</em>'
    if state == "frozen":
        if model.unsettled(v):
            tags += ' <em class="tag warn">not verified</em>'
        return esc(who_when(record)) + tags
    if state == "moved":
        return esc(f"Frozen at {record.get('shown', '')} by {who_when(record)}") + tags
    if state == "held":
        first, more = model.held[v][0], len(model.held[v]) - 1
        return esc(f"Held by frozen {first.label}" + (f" +{more}" if more else "")) + tags
    blockers = model.blockers(v)
    if not blockers:
        return ""
    more = f" +{len(blockers) - 1} more" if len(blockers) > 1 else ""
    return esc(blockers[0] + more)


def source_of(v):
    """Where a number comes from."""
    if v.equation or v.code:
        words = f'Computed by <a href="#/s/{esc(v.sheet.id)}?go={esc(v.key)}">{esc(v.sheet.title)}</a>.'
        source = v.equation.source if v.equation else None
        if source:
            words += " Equation from " + page.source_line(
                source, v.equation.where, None, True, v.equation.quote) + "."
        else:
            words += " This step has no source."
        return words
    if v.table and v.table.source:
        return page.source_line(v.table.source, v.table.title, None, True)
    if v.source:
        return page.source_line(v.source, "", None, True, v.quote)
    return "No source."


def history_of(model, v):
    """The recorded past of this one value, newest first."""
    found = []  # (order, words, the number that the record holds, or None)
    if not (v.equation or v.code):
        for r in v.sheet.versions:
            for label, was, now in r.get("changes", []):
                if label in (v.label, v.said_label):
                    who = who_when(r) if r.get("name") else r.get("date", "")
                    reason = f" {r['reason']}" if r.get("reason") else ""
                    found.append((showwork.order(r), f"{was} → {now}. {who}.{reason}", now))
    for r in model.signoffs(v):
        found.append((showwork.order(r), f"Signed off at {r.get('value', '')}. {who_when(r)}.",
                      r.get("value")))
    for r, end in model.freeze_history(v):
        note = f" {r['note']}" if r.get("note") else ""
        found.append((showwork.order(r), f"Frozen at {r.get('shown', '')}. {who_when(r)}.{note}",
                      r.get("shown")))
        if end:
            note = f" {end['text']}" if end.get("text") else ""
            found.append((showwork.order(end), f"Unfrozen. {who_when(end)}.{note}", None))
    found.sort(key=lambda f: f[0], reverse=True)
    lines = [words for _, words, _ in found]
    newest = next((number for _, _, number in found if number is not None), None)
    if newest is not None and not same_number(newest, v):
        lines.insert(0, f"Now {v.plain}, change not recorded.")
    return lines


def short_list(lines, key, first=3):
    """A list that shows its first lines. The others open in place."""
    def items(part):
        return "<ul>" + "".join(f"<li>{esc(line)}</li>" for line in part) + "</ul>"

    if len(lines) <= first + 1:  # do not hide one line only
        return items(lines)
    return (f'{items(lines[:first])}<details class="inner" id="{esc(key)}">'
            f"<summary>{len(lines) - first} more</summary>{items(lines[first:])}</details>")


def detail(model, v, state, key):
    """Level 3: all about one value. key: makes the ids of this place unique."""
    rows = []
    source = source_of(v)
    if source != "No source." or not model.not_verified(v):  # "Not verified" says it
        rows.append(("Source", source))
    if v.bounds:
        unit = f" {v.unit_text}" if v.unit_text else ""
        rows.append(("Range", esc(f"It can be {v.bounds[0]} to {v.bounds[1]}{unit}.")))
    blockers = model.blockers(v)
    if state == "open":  # the row shows the first one
        blockers = blockers[1:]
    if blockers:
        rows.append(("Also open" if state == "open" else "Blockers",
                     short_list(blockers, f"dz-blockers-{key}")))
    held = model.held.get(v, [])
    if len(held) > 1 or (held and state != "held"):
        rows.append(("Held by", ", ".join(open_button(f) for f in held)))

    down = model.downstream(v)
    values = [w for w in down if w in model.listed]
    frozen = [w for w in values if model.record_of(w)]
    if values:
        links = [open_button(w) + (" (frozen)" if w in frozen else "") for w in values]
        words = (f"A change can move {page.many(len(values), 'value')} on this page, "
                 f"{len(frozen)} of them frozen: ")
        if len(links) > 8:
            words += (" · ".join(links[:6]) + f'<details class="inner" id="dz-moves-{esc(key)}">'
                      f'<summary>{len(links) - 6} more</summary>{" · ".join(links[6:])}</details>')
        else:
            words += " · ".join(links)
    else:
        words = "A change moves no other value on this page."
    checks = [w for w in down if w in model.checked]
    if checks:
        words += (f'<details class="inner" id="dz-checks-{esc(key)}"><summary>It can also change '
                  f"{page.many(len(checks), 'check')}</summary>"
                  + esc(" · ".join(w.label for w in checks)) + "</details>")
    rows.append(("Change", words))

    past = history_of(model, v)
    if past:
        rows.append(("History", short_list(past, f"dz-history-{key}")))
    for t in model.trades_of(v):
        won = decided(t)
        said = f"decided: {won}" if won is not None else "open"
        rows.append(("Trade", f'<a href="#/trades">{esc(t["title"])}</a> · {esc(said)}'))

    note = f'<p class="dz-note">{esc(v.why)}</p>' if v.why else ""
    facts = "".join(f"<dt>{name}</dt><dd>{words}</dd>" for name, words in rows)
    if v.equation or v.code:
        go = f'<a class="button small" href="#/s/{esc(v.sheet.id)}?go={esc(v.key)}">Open its script</a>'
    else:
        go = (f'<button type="button" class="small" data-dz-try="{esc(ref_of(v))}" '
              f'data-script="{esc(v.sheet.id)}">Try a new value</button>')
    return (f"{note}<dl>{facts}</dl>"
            f'<div class="acts">{go}'
            f'<button type="button" class="small" data-dz-diagram data-script="{esc(v.sheet.id)}" '
            f'data-item="{esc(v.symbol)}">Show on Diagram</button>'
            f'<button type="button" class="small" data-dz-copy="{esc(ref_of(v))}">Copy link</button></div>')


def value_rows(model, v, group, label=None, symbol=None, show_script=False):
    """Level 2 row of one value, and its Level 3 row (hidden).

    label, symbol: the words of this place, if not those of the script.
    """
    state = model.state(v)
    record = model.record_of(v)
    label, symbol = label or v.label, symbol or v.symbol
    failing = model.failing(v)
    ends = model.freeze_history(v)
    find = " ".join(page.unique([label, v.label, symbol, v.symbol])).lower()
    data = {
        "ref": ref_of(v), "script": v.sheet.id, "item": v.symbol, "label": label,
        "symbol": symbol, "num": v.plain, "text": v.text, "state": state, "group": group,
        "find": find, "unverified": 1 if model.unsettled(v) else 0,
        "fails": json.dumps([f"{c.label}: {numbers(c)}" for c in failing]),
        "failing": json.dumps([c.label for c in failing]),
        "trades": json.dumps([short_title(t) for t in model.open_trades(v)]),
        "signed": json.dumps([[r["id"], r.get("name", "")] for r in model.signoffs(v)]),
        "unfrozen": json.dumps({r["id"]: end.get("name", "") for r, end in ends if end}),
    }
    if record:
        data |= {"freeze": record["id"], "name": record.get("name", ""),
                 "by": "Frozen by " + who_when(record)}
    attributes = "".join(f' data-{key}="{esc(value)}"' for key, value in data.items())
    tick, buttons = "", []
    if model.can_sign(v):
        buttons.append(("sign", "Sign off"))
    if state != "frozen":
        tick = f'<label class="dz-box"><input type="checkbox" aria-label="Tick {esc(label)}"></label>'
        buttons.append(("freeze", "Freeze again" if state == "moved" else "Freeze"))
    if record:
        buttons.append(("unfreeze", "Unfreeze"))
    buttons = "".join(f'<button type="button" class="small" data-dz-{kind}>{words}</button>'
                      for kind, words in buttons)
    script = f' <span class="cite">{esc(v.sheet.title)}</span>' if show_script else ""
    tagged = ' <em class="tag fudge">fudge factor</em>' if v.tag == "fudge" else ""
    key = f"{'order-' if group == ORDER else ''}{v.sheet.id.replace('/', '-')}-{symbol}"
    more = f"dz-more-{key}"
    return (f'<tr class="dz-row"{attributes}><td class="dz-tick">{tick}</td>'
            f'<td><span class="dz-state {state}">{NAMES[state]}</span></td>'
            f'<td class="dz-value"><button type="button" class="dz-name" aria-expanded="false" '
            f'aria-controls="{esc(more)}">{esc(label)}</button> <code>{esc(symbol)}</code>'
            f"{tagged}{script}</td>"
            f'<td class="n">{esc(v.text if is_part(v) else v.plain)}</td>'
            f'<td class="dz-why">{short_why(model, v, state)}</td>'
            f'<td class="dz-act">{buttons}</td></tr>'
            f'<tr class="dz-more" id="{esc(more)}" hidden><td colspan="6">'
            f"{detail(model, v, state, key)}</td></tr>")


def table(rows):
    return ('<table class="dz-table"><thead><tr><th><span class="dz-hide">Tick</span></th>'
            "<th>State</th><th>Value</th><th>Number</th><th>Blocker, or frozen by</th>"
            '<th><span class="dz-hide">Actions</span></th></tr></thead>'
            f"<tbody>{rows}</tbody></table>")


def must_block(limits, rest, key):
    """The "Must hold" list: what a person set, then what the script checks."""
    shown = limits + [(v, c) for v, c in rest if not c.ok or c.accepted]
    passed = [(v, c) for v, c in rest if c.ok and not c.accepted]
    out = ""
    if shown:
        out += '<ul class="dz-must">' + "".join(check_line(v, c) for v, c in shown) + "</ul>"
    if passed:
        words = page.many(len(passed), "script check") + (" passes" if len(passed) == 1 else " pass")
        out += (f'<details class="inner" id="dz-passed-{key}"><summary>{words}</summary>'
                f'<ul class="dz-must">{"".join(check_line(v, c) for v, c in passed)}</ul></details>')
    return f"<h4>Must hold</h4>{out}" if out else ""


def verdict_words(checks):
    """(class, words) such as "1 fail, 3 warn" for the checks of one group."""
    if not checks:
        return "", "no checks"
    levels = [level_of(c) for c in checks if is_unmet(c)]
    words = ", ".join(f"{levels.count(k)} {k}" for k in ("fail", "warn") if k in levels)
    return ("bad" if "fail" in levels else "warn" if levels else ""), words or "all pass"


def group_block(model, index, name, values, checks):
    """One row of Level 1, with its Level 2 inside."""
    states = [model.state(v) for v in values]
    limits, rest = model.must_hold(values, checks)
    tone, verdicts = verdict_words([c for _, c in limits + rest])
    first = " ".join(f"<span>{esc(v.label)} <b>{esc(v.plain)}</b></span>" for v in values[:3])
    summary = (f'<i class="chev">▸</i><span class="dz-title">{esc(name)}</span>'
               f'<span class="dz-first">{first}</span>'
               f'<span class="dz-count">{states.count("frozen")}/{len(values)} frozen</span>'
               f'<span class="dz-count">{states.count("open")} to settle</span>'
               f'<span class="dz-count {tone}">{verdicts}</span>')
    must = must_block(limits, rest, index)
    missing = model.missing.get(name)
    if missing:
        must += f'<p class="missing">Not found now: {esc(", ".join(missing))}.</p>'
    rows = "".join(value_rows(model, v, name) for v in values)
    return (f'<details class="dz-group" id="dz-group-{index}">'
            f'<summary>{summary}</summary><div class="dz-body">{must}{table(rows)}</div></details>')


def order_block(model):
    """"Before we order": one line with counts, and a row for each cut dimension."""
    if not model.cuts:
        return ""
    states = [model.state(v) for _, _, v in model.cuts]
    words = (f"{page.many(len(states), 'cut dimension')} · {states.count('frozen')} frozen · "
             f"{states.count('open')} to settle")
    if "moved" in states:
        words += f" · {states.count('moved')} moved"
    rows = "".join(value_rows(model, v, ORDER, label=meaning, symbol=name)
                   for name, meaning, v in model.cuts)
    return (f'<details class="dz-order" id="dz-order"><summary><i class="chev">▸</i>'
            f'<span class="dz-title">{ORDER}</span> <span class="dz-first">{words}</span></summary>'
            f'<div class="dz-body">{table(rows)}</div></details>')


def requirements_block(model):
    """The top level requirements, above everything else on the page."""
    req = model.requirements
    if not req.get("items"):
        return ""
    rows = ""
    for number, item in enumerate(req["items"], 1):
        found = [v for v in map(model.find, item["values"]) if v]
        now = ", ".join(f"{esc(v.label)} <b>{esc(v.plain)}</b>" for v in found)
        note = f'<br><span class="cite">{esc(item["source"])}</span>' if item["source"] else ""
        rows += f"<tr><td>{number}</td><td>{esc(item['text'])}{note}</td><td>{now or '—'}</td></tr>"
    source = esc(req.get("source", ""))
    if req.get("file"):
        source = f'<a href="{esc(req["file"])}" target="_blank">{source}</a>'
    return ('<section class="dz-req"><h4>System requirements</h4>'
            '<table><thead><tr><th></th><th>Requirement</th><th>In the design now</th></tr></thead>'
            f'<tbody>{rows}</tbody></table><p class="cite">{source}</p></section>')


def others_block(model):
    """The inputs of no group, behind one quiet line."""
    values, loose = model.others
    if not values and not loose:
        return ""
    limits, rest = model.must_hold(values, loose)
    order = {key: n for n, (key, _, _) in enumerate(RULE)}
    values = sorted(values, key=lambda v: (order[model.state(v)], v.sheet.id))
    rows = "".join(value_rows(model, v, OTHERS, show_script=True) for v in values)
    return (f'<details class="dz-others" id="dz-others"><summary>{page.many(len(values), "other input")}'
            f'</summary><div class="dz-body">{must_block(limits, rest, "others")}{table(rows)}</div></details>')


def moved_block(model):
    """The frozen values that are different now."""
    rows = ""
    for (script, symbol), record in model.freeze.items():
        frozen = f"frozen at {esc(record.get('shown', ''))} by {esc(who_when(record))}"
        v = model.find((script, symbol))
        if not v:
            why = "the script did not run" if script in model.errors else "the value is gone"
            rows += (f"<li>{esc(record.get('label', symbol))}: {frozen}, and {why}. "
                     f'<a href="#/s/{esc(script)}">Open the script</a></li>')
        elif not matches(v, record):
            rows += f"<li>{open_button(v)}: {frozen}, now <b>{esc(v.plain)}</b></li>"
    return f'<section class="dz-alert moved"><h4>Moved after freeze</h4><ul>{rows}</ul></section>' if rows else ""


def fails_block(model):
    """Each check that fails now, by name. Warnings show as counts on the groups."""
    places = [(f"dz-group-{i}", name, values, checks)
              for i, (name, values, checks) in enumerate(model.groups)]
    places.append(("dz-others", OTHERS, *model.others))
    places.append(("dz-order", ORDER, [v for _, _, v in model.cuts], []))
    seen, rows = set(), ""
    for key, name, values, checks in places:
        limits, rest = model.must_hold(values, checks)
        for _, c in limits + rest:
            if id(c) in seen or not is_unmet(c) or level_of(c) != "fail":
                continue
            seen.add(id(c))
            rows += (f'<li><button type="button" class="dz-link" data-dz-open="{key}">{esc(c.label)}</button>'
                     f' · {esc(numbers(c))} <span class="cite">{esc(name)}</span></li>')
    return f'<section class="dz-fails"><h4>Fails now</h4><ul>{rows}</ul></section>' if rows else ""


def settle_block(model):
    """High-priority quests, then the values that the most rows rest on. Then the trades."""
    def link(v):
        return (open_button(v) if v in model.listed else
                f'<a href="#/s/{esc(v.sheet.id)}?go={esc(v.key)}">{esc(v.label)}</a>')

    items, named = [], set()
    general = [r for r in model.records if r["script"] == ""]
    for q in quest_list.quests(general):
        if quest_list.is_open(q) and q["priority"] == "high":
            items.append(f'<a href="#/quests">{esc(q["title"])}</a> <span class="cite">High quest</span>')
    for sid in sorted(model.sheets):
        for q in model.quests_of(model.sheets[sid]):
            v = model.find((sid, q["item"]))
            if q["priority"] != "high" or (v and owner(v) in named):
                continue
            if not v:
                items.append(f'<a href="#/quests">{esc(q["title"])}</a> <span class="cite">High quest</span>')
                continue
            v = owner(v)
            named.add(v)
            about = "" if q["title"] == v.label else f": {esc(q['title'])}"
            items.append(f'{link(v)} <b>{esc(v.plain)}</b> <span class="cite">High quest{about}</span>')

    values = page.unique([v for _, group, _ in model.groups for v in group]
                         + [v for _, _, v in model.cuts])
    count = {}
    for v in values:
        for u in model.unsettled(v):
            count[u] = count.get(u, 0) + 1
    top = sorted((u for u in count if u not in named), key=lambda u: -count[u])[:3]
    for u in top:  # a tie keeps the page order
        rest = "value rests" if count[u] == 1 else "values rest"
        items.append(f'{link(u)} <b>{esc(u.plain)}</b> <span class="cite">Not verified. '
                     f"{count[u]} {rest} on it.</span>")

    said = []
    for t in model.trades:
        won = decided(t)
        said.append(f"{esc(short_title(t))}: <b>{esc(won)}</b>" if won is not None
                    else f"{esc(short_title(t))}: open")
    out = f"<h4>Settle next</h4><ol>{''.join(f'<li>{i}</li>' for i in items)}</ol>" if items else ""
    if said:
        out += f'<p class="dz-decisions">Decisions: {" · ".join(said)} · <a href="#/trades">Trades</a></p>'
    return f'<section class="dz-next">{out}</section>' if out else ""


def render(model):
    """The whole Design page."""
    groups = "".join(group_block(model, i, *group) for i, group in enumerate(model.groups)
                     if group[1] or group[2] or model.missing.get(group[0]))
    broken = "".join(f"<li>{esc(sid)}: {esc(error)}</li>" for sid, error in model.errors.items())
    broken = f'<section class="dz-alert"><h4>Did not run</h4><ul>{broken}</ul></section>' if broken else ""
    rule = "".join(f"<li><b>{name}</b>: {words}</li>" for _, name, words in RULE)
    return (
        '<div class="design"><h1>Design</h1>'
        '<input type="search" class="dz-search" data-dz-search autocomplete="off" '
        'placeholder="Can I change…? Type a name or a symbol" aria-label="Can I change a value?">'
        '<ul class="dz-hits" hidden></ul>'
        f"{requirements_block(model)}{order_block(model)}{moved_block(model)}"
        f'<section class="dz-changed"></section>{broken}{fails_block(model)}{settle_block(model)}'
        f'<div class="dz-groups">{groups}</div>{others_block(model)}'
        f'<details class="inner" id="dz-rule"><summary>How the page picks a state</summary>'
        f'<p class="cite">The first rule that fits wins.</p><ol>{rule}</ol>'
        '<p class="cite"><a href="#/diagram">The Diagram</a> shows how each number is computed.</p></details>'
        '<div class="dz-bar" hidden><b></b>'
        '<button type="button" class="small" data-dz-freeze-checked>Freeze checked</button>'
        '<button type="button" class="small" data-dz-clear>Clear</button></div></div>')
