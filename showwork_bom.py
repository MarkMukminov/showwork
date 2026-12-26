"""The Bill of materials page: each part that the engine needs.

scripts/bom.json holds the list. A "{script:symbol}" in a text takes the number
from that script, so a row changes when the script changes. This file has no
engineering math. The only sum is a count times the number of parts on each rod.

A token in braces is one of these:
  {script:symbol}         a value of a script
  {script:fusion:name}    a value in the CAD list of a script
  {trade:key}             the winner of a saved trade
A value can end with |tag (the part name of a rule), |frac (a fraction of an
inch), or |plain (no second unit). "refs" lists values that a row links to but
does not show.

A row is "To decide" if it has "open", if one of its flags holds, if a check of
one of its values fails, or if a reference is broken.
"""
import csv
import io
import json
import math
import re
from fractions import Fraction
from html import escape

TOKEN = re.compile(r"\{([^{}]+)\}")
COLUMNS = ("Group", "Item", "Quantity", "Size or spec", "Where it goes", "State",
           "To decide", "Check before you order", "Behind it")


def read(root):
    return json.loads((root / "scripts" / "bom.json").read_text(encoding="utf-8"))


class Refs:
    """Read the tokens of the list. load(script id) gives the sheet of a script."""

    def __init__(self, load, trades=()):
        self.load = load
        self.trades = {t["key"]: t for t in trades}

    def value(self, ref):
        script, _, name = ref.partition("|")[0].partition(":")
        sheet = self.load(script)
        if not name.startswith("fusion:"):
            return sheet.value(name)
        for listed, value, _, _ in getattr(sheet, "fusion", []):
            if listed == name[len("fusion:"):]:
                return value
        raise ValueError(f"The CAD list of {script} has no {name[len('fusion:'):]}")

    def token(self, token):
        """(text, link, label, Value or None) of one token."""
        ref, _, how = token.partition("|")
        if ref.startswith("trade:"):
            trade = self.trades.get(ref[len("trade:"):])
            if not trade or trade.get("winner") is None:
                raise ValueError(f"The trade {ref[6:]} has no winner")
            return (trade["options"][trade["winner"]], "#/trades",
                    f"Trade: {trade['title']}", None)
        v = self.value(ref)
        if how == "tag":
            text = v.equation.tag(v.shown)
        elif how == "frac":
            text = str(Fraction(v.shown).limit_denominator(16))
        elif how == "plain":
            text = v.plain
        elif how:
            raise ValueError(f"Unknown form {how}")
        else:
            text = v.text
        label = f"{v.label}: {text if how == 'tag' else v.plain}"
        return text, f"#/s/{v.sheet.id}?go={v.key}", label, v


class Row:
    def __init__(self, spec, refs):
        self.spec, self.refs = spec, refs
        self.id, self.item = spec["id"], spec["item"]
        self.behind = {}   # token without its form -> (link, label)
        self.values = {}   # the Values that the row shows
        self.broken = []
        self.inline = set()  # the refs that the open part links in its text
        self.flags = []    # (short name, plain text, html)
        self.where = self.text("where")[0]
        self.size = self.text("size")[0]
        self.detail = self.shown("detail")
        self.note = self.shown("note")
        self.open = self.shown("open")
        self.what = spec.get("what", "")
        self.qty = self.count()
        for ref in spec.get("refs", []):  # the page behind the words: a link only
            self.token(ref, shown=False)
        self.check()
        for why in self.broken:
            self.flags.append(("A reference is broken", why, escape(why)))
        self.todo = bool(self.open[0] or self.flags or spec.get("qty") is None)
        self.files = spec.get("files", []) + spec.get("sources", [])

    def token(self, token, shown=True):
        try:
            text, link, label, value = self.refs.token(token)
        except Exception as error:  # show it on the page, for any bug
            why = f"{token}: {error}"
            if why not in self.broken:
                self.broken.append(why)
            return "?", ""
        ref = token.partition("|")[0]
        self.behind[ref] = (link, label)
        if value is not None and shown:
            self.values[ref] = value
        return text, link

    def render(self, template):
        """(plain text, html) of a text with tokens."""
        plain, html, last = [], [], 0
        for found in TOKEN.finditer(template):
            before = template[last:found.start()]
            text, link = self.token(found[1])
            plain += [before, text]
            html += [escape(before),
                     f'<a href="{escape(link)}">{escape(text)}</a>' if link else escape(text)]
            last = found.end()
        plain.append(template[last:])
        html.append(escape(template[last:]))
        return "".join(plain), "".join(html)

    def text(self, field):
        return self.render(self.spec.get(field, ""))

    def shown(self, field, template=None):
        """A text that the open part shows, with its links."""
        template = self.spec.get(field, "") if template is None else template
        self.inline |= {token.partition("|")[0] for token in TOKEN.findall(template)}
        return self.render(template)

    def count(self):
        qty = self.spec.get("qty")
        if qty is None:
            return "To decide"
        times = self.spec.get("times")
        if not times:
            return self.render(str(qty))[0]
        text = self.render(qty)[0]
        return str(int(text) * times) if text.isdigit() else "?"

    def holds(self, flag):
        """True if the facts of a flag are still true."""
        for ref, number in flag.get("when", {}).items():
            if not math.isclose(self.refs.value(ref).shown, number, rel_tol=1e-3):
                return False
        if "over" in flag:
            one, limit = (self.refs.value(ref) for ref in flag["over"])
            return one.si > limit.si * (1 + 1e-9)
        return True

    def flag(self, short, template):
        plain, html = self.shown("", template)
        self.flags.append((short, plain, html))

    def check(self):
        for flag in self.spec.get("flags", []):
            try:
                holds = self.holds(flag)
            except Exception as error:  # a broken page or a missing value
                self.broken.append(f"{flag['short']}: {error}")
                continue
            if holds:
                self.flag(flag["short"], flag["text"])
        # A fixed word in the text, such as a thread name, rests on a number.
        for ref, number in self.spec.get("expect", {}).items():
            try:
                v = self.refs.value(ref)
            except Exception as error:
                self.broken.append(f"{ref}: {error}")
                continue
            if not math.isclose(v.shown, number, rel_tol=1e-3):
                self.flag("A value changed",
                          "{%s} changed. Check the words of this row." % ref)
        for v in list(self.values.values()):
            for c in v.checks:
                if not c.ok and not c.accepted and (c.level == "fail" or c.requirement):
                    words = f"{c.label}. The value is {v.plain}."
                    self.flags.append(("A check fails", words, escape(words)))
            for up in v.failed_upstream:
                words = f"{v.label} rests on a failed check of {up.label}."
                self.flags.append(("A check fails", words, escape(words)))


def build(data, load, trades=()):
    """[{id, title, head, rows}] from the list. trades: from showwork_trades."""
    refs = Refs(load, trades)
    groups = []
    for spec in data["groups"]:
        head = Row({"id": spec["id"], "item": "", "where": spec.get("head", ""), "qty": 0}, refs)
        groups.append({"id": spec["id"], "title": spec["title"], "head": head.where,
                       "broken": head.broken,
                       "rows": [Row(row, refs) for row in spec["rows"]]})
    return groups


# ---------------------------------------------------------------- the page

def row_html(row):
    state = "To decide" if row.todo else "Decided"
    what = f"<small>{escape(row.what)}</small>" if row.todo and row.what else ""
    more = "".join(f'<p class="bom-flag"><b>Check:</b> {html}</p>' for _, _, html in row.flags)
    if row.open[1]:
        more += f"<p><b>To decide:</b> {row.open[1]}</p>"
    for _, html in (row.detail, row.note):
        if html:
            more += f"<p>{html}</p>"
    behind = [f'<a href="{escape(link)}">{escape(label)}</a>'  # not twice
              for ref, (link, label) in row.behind.items() if link and ref not in row.inline]
    for file in row.files:
        path = file["path"]
        link = path
        if path.startswith("sources/"):
            link = "#/source/" + path[len("sources/"):]
            if file.get("has"):
                link += "?q=" + file["has"].replace(" ", "%20")
        behind.append(f'<a href="{escape(link)}">{escape(path)}</a>')
    if behind:
        more += f'<p class="cite">Behind it: {" · ".join(behind)}</p>'
    return (f'<details class="bom-row{" todo" if row.todo else ""}" id="bom-{escape(row.id)}">'
            f'<summary><i class="chev">›</i><span class="bom-item">{escape(row.item)}'
            f"<small>{escape(row.where)}</small></span>"
            f'<span class="bom-qty">{escape(row.qty)}</span>'
            f'<span class="bom-size">{escape(row.size)}</span>'
            f'<span class="bom-state"><em class="tag {"warn" if row.todo else "pass"}">{state}</em>'
            f"{what}</span></summary>"
            f'<div class="bom-more">{more}</div></details>')


def alerts(groups):
    """The rows with a check, by the name of the check."""
    found = {}
    for group in groups:
        for row in group["rows"]:
            for short in dict.fromkeys(short for short, _, _ in row.flags):
                found.setdefault(short, []).append(
                    f'<a data-bom-go="bom-{escape(row.id)}">{escape(row.item)}</a>')
    if not found:
        return ""
    lines = "".join(f"<li><span>{escape(short)}:</span> {', '.join(rows)}</li>"
                    for short, rows in found.items())
    return f'<div class="verdict warn bom-alert"><b>Check before you order</b><ul>{lines}</ul></div>'


def page(groups):
    rows = [row for group in groups for row in group["rows"]]
    todo = sum(row.todo for row in rows)
    body = []
    for group in groups:
        left = sum(row.todo for row in group["rows"])
        tag = (f'<em class="tag warn">{left} to decide</em>' if left
               else '<em class="tag pass">All decided</em>')
        body.append(
            f'<details class="bom-group" id="bom-g-{escape(group["id"])}"><summary><i class="chev">›</i>'
            f'<b>{escape(group["title"])}</b><span class="bom-head">{escape(group["head"])}</span>'
            f"{tag}</summary>"
            '<div class="bom-cols"><span></span><span>Item and place</span><span>Qty</span>'
            "<span>Size or spec</span><span>State</span></div>"
            + "".join(map(row_html, group["rows"])) + "</details>")
    return ('<div class="bom"><header><h1>Bill of materials</h1><p class="sub">Each part of the '
            "injector and the chamber. Open a group, then a part. All sizes are finished "
            "sizes, so stock needs extra.</p></header>"
            + alerts(groups)
            + '<div class="dtools"><label class="check-line"><input type="checkbox" data-bom-hide> '
            "Hide decided</label><button class=\"small\" data-bom-all>Open all</button>"
            '<button class="small" data-bom-csv>Download CSV</button>'
            f'<span class="dcount">{len(rows)} parts, {todo} to decide</span></div>'
            + "".join(body) + "</div>")


def csv_text(groups):
    out = io.StringIO()
    sheet = csv.writer(out, lineterminator="\n")
    sheet.writerow(COLUMNS)
    for group in groups:
        for row in group["rows"]:
            behind = list(row.behind) + [file["path"] for file in row.files]
            sheet.writerow([
                group["title"], row.item, row.qty, row.size,
                " ".join(t for t in (row.where, row.detail[0], row.note[0]) if t),
                "To decide" if row.todo else "Decided", row.open[0],
                " ".join(plain for _, plain, _ in row.flags), "; ".join(behind)])
    return out.getvalue()
