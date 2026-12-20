"""Who is who: each person claims a Mario character as their avatar.

A claim is a "person" record with a name and a character. The records are read
oldest first. The first person to claim a character keeps it. A person who
claims another character gives up the old one.
"""
from html import escape

from showwork_characters import CHARACTERS

LETTER_BACKS = ("#cfe6ff", "#cdeedb", "#ffe9a8", "#ffd6de", "#e2d8ff")

ME = {}  # who is signed in on this computer: {"name": ..., "character": ...}

_team = {}      # name in lower case -> {"name": ..., "character": ...}
_practice = {}  # the same, for the made-up people of the tutorial


def _key(name):
    return str(name or "").strip().lower()


NOT_PEOPLE = {"claude", "anthropic", "assistant", "ai", "bot", "llm", "gpt",
              "chatgpt", "gemini", "copilot", "codex", "cursor"}


def is_ai(name):
    """True if the name is a program, not a person.

    A person must sign every record, because a team can hold a person
    accountable and cannot hold a program accountable.
    """
    words = "".join(c if c.isalnum() else " " for c in _key(name)).split()
    return any(w in NOT_PEOPLE for w in words)


def title(character):
    return CHARACTERS[character][0]


def draw(character, tip=""):
    """One character as an SVG picture."""
    _, back, art = CHARACTERS[character]
    words = escape(tip, quote=True)
    label = f' data-tip="{words}" aria-label="{words}"' if tip else ' aria-hidden="true"'
    return (f'<svg class="face" viewBox="0 0 64 64" role="img"{label}>'
            f'<circle cx="32" cy="32" r="31.500" fill="{back}"/>{art()}</svg>')


def use(records):
    """Learn who has which character."""
    _team.clear()
    _practice.clear()
    claims = sorted(
        (r for r in records if r["type"] == "person"),
        # the id starts with the date and the time to the second
        key=lambda r: (str(r.get("id", ""))[:15], str(r.get("at", ""))))
    for r in claims:
        # A tutorial person never takes a character away from a real one.
        practice = str(r.get("script", "")).startswith("tutorial/")
        people_here = _practice if practice else _team
        name, character = str(r.get("name") or "").strip(), r.get("character")
        if not name or str(character) not in CHARACTERS:
            continue
        if any(p["character"] == character and k != _key(name)
               for k, p in people_here.items()):
            continue  # somebody else was first
        people_here[_key(name)] = {"name": name, "character": character}


def people():
    """The real people of the team who have a character."""
    return sorted(_team.values(), key=lambda p: p["name"].lower())


def owner(character):
    """The name that has this character, or ""."""
    return next((p["name"] for p in _team.values() if p["character"] == character), "")


def saved(name):
    """The character that the whole team sees for this name, or ""."""
    return _team.get(_key(name), {}).get("character", "")


def of(name):
    """The character to show for a name, or "".

    On this computer, your own claim shows before you save it for the team,
    unless somebody else has that character.
    """
    mine = str(ME.get("character", ""))
    if (_key(name) and _key(name) == _key(ME.get("name")) and mine in CHARACTERS
            and _key(owner(mine)) in ("", _key(name))):
        return mine
    person = _team.get(_key(name)) or _practice.get(_key(name))
    return person["character"] if person else ""


def face(name):
    """The small picture for a name: their character, or their first letter."""
    name = str(name or "").strip()
    if not name:
        return ""
    character = of(name)
    if character:
        return draw(character, f"{name} ({title(character)})")
    color = LETTER_BACKS[sum(map(ord, name.lower())) % len(LETTER_BACKS)]
    words = escape(name, quote=True)
    return (f'<svg class="face" viewBox="0 0 64 64" role="img" data-tip="{words}" '
            f'aria-label="{words}"><circle cx="32" cy="32" r="31.500" fill="{color}"/>'
            '<text x="32" y="43" text-anchor="middle" font-size="32" font-weight="600" '
            f'fill="#333">{escape(name[0].upper())}</text></svg>')


def who(name):
    """A picture, then the name."""
    return f"{face(name)}<b>{escape(str(name or ''), quote=True)}</b>"


def roster():
    """Every character: free, taken, or yours."""
    mine = of(ME.get("name"))
    cards = ""
    for character in CHARACTERS:
        name, holder = title(character), owner(character)
        if character == mine:
            state, under, tip = "mine", "you", f"{name}: this is you"
            holder = ME.get("name", "")
        elif holder:
            state, under, tip = "taken", holder, f"{name}: {holder} claimed it"
        else:
            state, under, tip = "free", "", f"{name}: free"
        cards += (f'<button type="button" class="pick {state}" data-pick="{character}" '
                  f'data-name="{escape(name)}" data-holder="{escape(holder, quote=True)}" '
                  f'data-tip="{escape(tip, quote=True)}">{draw(character)}'
                  f"<b>{escape(name)}</b><small>{escape(under)}</small></button>")
    return f'<div class="roster">{cards}</div>'
