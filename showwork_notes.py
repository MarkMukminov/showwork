"""Plain text that a person gives to an AI, to revise a script.

It holds what the team said about a script: open comments, flags, accepted
checks, requirements, and the checks that fail now. It is not an AI. It only
collects words.
"""
from showwork_marks import FLAGS, KINDS


def place(sheet, item):
    """Where a comment sits, in words."""
    if not item:
        return "the whole script"
    if item.startswith("section:"):
        return f'the section "{item[len("section:"):]}"'
    value = next((v for v in sheet.values if v.symbol == item), None)
    return f'"{value.label}" ({item})' if value else item


def plain(number):
    return f"{number:g}" if isinstance(number, (int, float)) else str(number)


def open_lines(sheet):
    """One line for each open comment, flag, requirement, and accepted check."""
    closed = sheet.closed()
    lines = []
    for r in sheet.records:
        if r["id"] in closed:
            continue
        where = place(sheet, r.get("item", ""))
        who = r.get("name") or "Anonymous"
        head = f'by {who}, {r.get("date", "")}'
        if r["type"] == "comment":
            kind = r.get("kind") if r.get("kind") in KINDS else "note"
            text = r.get("text") or ""
            if kind == "expect":
                high = r.get("high")
                expects = f'expects {plain(r.get("low"))}' + (
                    f" to {plain(high)}" if high is not None else "")
                text = f"{expects}. {text}".strip()
            lines.append(f'- {KINDS[kind][0]} on {where}, {head}: {text or "(no words)"}')
        elif r["type"] == "flag":
            words = FLAGS.get(r.get("level"), ("", ""))[1]
            lines.append(f'- Flag on {where}, {head}: {words} {r.get("text", "")}'.rstrip())
        elif r["type"] == "accept":
            lines.append(f'- Accepted check "{r.get("check", "")}" on {where}, {head}: '
                         f'{r.get("reason", "")}')
    return lines


def problem_lines(sheet):
    """One line for each check that fails or warns now, and nobody accepted."""
    lines = []
    for v in sheet.values:
        for c in v.checks:
            if c.ok or c.accepted or c.flag:  # a flag has its own line
                continue
            kind = "FAIL" if c.level == "fail" else "WARNING"
            detail = f" Got {c.got}, expected {c.expected}." if c.got or c.expected else ""
            lines.append(f'- {kind}: {c.label} on "{v.label}" ({v.symbol}).{detail}')
    for v, c, r in sheet.removed:
        lines.append(f'- Removed check "{c.label}" on {place(sheet, v.symbol)}, '
                     f'by {r.get("name") or "Anonymous"}. {r.get("text", "")}'.rstrip())
    for v, c in sheet.every_check():
        if c.edited and not c.requirement:
            lines.append(f'- Edited check "{c.label}" on {place(sheet, v.symbol)}: '
                         f'allowed difference {c.within * 100:.3g}%.')
        if c.requirement:
            r = c.requirement
            lines.append(f'- Requirement on {place(sheet, r.get("item", ""))}, '
                         f'by {r.get("name") or "Anonymous"}: must be '
                         f'{c.expected or r.get("limit", "")}. {r.get("text", "")}'.rstrip())
    return lines


def comments_text(sheet, script_id):
    """The words of the team about one script."""
    out = [f"SCRIPT scripts/{script_id}.py: {sheet.title}"]
    said = open_lines(sheet)
    out += (["Comments, flags, requirements, and accepted checks that nobody closed:"]
            + said if said else ["No open comments."])
    bad = problem_lines(sheet)
    if bad:
        out += ["Checks that fail or warn now:"] + bad
    return "\n".join(out)


def files_text(run, script_id):
    """The code of a script, and its template if it has one."""
    return "\n\n".join(
        f"----- scripts/{script_id}{ending} -----\n{text.rstrip()}"
        for ending, text in zip((".py", ".audit.json"), run.code_of(script_id))
        if text is not None)
