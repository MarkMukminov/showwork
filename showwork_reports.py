"""Bugs and ideas: one list that the whole team reads.

A report is a record, like a comment. A "fix" record says that a report is
fixed, or that it is open again. The newest one counts.
"""
import showwork_avatar as avatar
from showwork_page import esc, many

WHAT = {
    "bug": ("🐛", "Bug: something is broken"),
    "idea": ("💡", "Idea: something new"),
}


def states(records):
    """{id of a report: the newest fix record about it}."""
    fixes = [r for r in records if r["type"] == "fix"]
    # Two can fall in the same second, so sort by the microseconds too.
    fixes.sort(key=lambda r: (r["id"][:15], str(r.get("at", ""))))
    return {r.get("report"): r for r in fixes}


def who(name):
    if name:
        return avatar.who(name)
    return avatar.draw("boo", "Anonymous: posted with no name") + "Anonymous"


def card(report, fix, waiting):
    icon, tip = WHAT.get(report.get("what"), WHAT["bug"])
    fixed = bool(fix) and fix.get("state") == "fixed"
    local = ('<em class="tag" data-tip="Share it, and then your team sees it.">'
             "only on this computer</em>"
             if report["id"] in waiting or (fix and fix["id"] in waiting) else "")
    where = str(report.get("page", ""))
    link = (f' · <a href="{esc(where)}">page where it happened</a>'
            if where.startswith("#/") and where not in ("#/", "#/reports") else "")
    text = f'<p>{esc(report["text"])}</p>' if report.get("text") else ""
    change = ""
    if fix:
        words = "Fixed" if fixed else "Open again"
        note = f": {esc(fix['text'])}" if fix.get("text") else ""
        change = (f'<p class="{"done" if fixed else "again"}">'
                  f'{"✓ " if fixed else ""}{words} · {who(fix.get("name", ""))} · '
                  f'{esc(fix.get("date", ""))}{note}</p>')
    button = (f'<button data-fix="{esc(report["id"])}" data-state="open">'
              "It is not fixed</button>" if fixed else
              f'<button data-fix="{esc(report["id"])}" data-state="fixed">'
              "Mark as fixed</button>")
    return (f'<div class="report{" fixed" if fixed else ""}">'
            f'<b><span class="emo" data-tip="{tip}">{icon}</span> '
            f'{esc(report.get("title", ""))}</b> {local}'
            f'<span class="cite">{who(report.get("name", ""))} · '
            f'{esc(report.get("date", ""))}{link}</span>'
            f'{text}{change}<div class="acts">{button}</div></div>')


def lists(records, waiting=(), practice=False):
    """The open reports, then the fixed ones. Newest first."""
    found = [r for r in records if r["type"] == "report"
             and bool(r.get("practice")) == practice]
    latest = states(records)
    open_, fixed = [], []
    for r in reversed(found):
        fix = latest.get(r["id"])
        done = bool(fix) and fix.get("state") == "fixed"
        (fixed if done else open_).append(card(r, fix, set(waiting)))
    out = (f'<h2>Not fixed yet <span>{many(len(open_), "report")}</span></h2>'
           + ("".join(open_) or "<p>Nothing is open.</p>"))
    out += (f'<h2>Fixed <span>{many(len(fixed), "report")}</span></h2>'
            + ("".join(fixed) or "<p>Nothing is fixed yet.</p>"))
    return f'<div class="reports">{out}</div>'


def page(records, waiting=()):
    return (
        "<h1>Bugs and ideas</h1>"
        '<p class="sub">One list for the whole team. Say what is broken, or '
        "what you want.</p>"
        '<div class="acts"><button class="primary" data-report="bug">Report a '
        'bug</button><button data-report="idea">Ask for a feature</button></div>'
        + lists(records, waiting))
