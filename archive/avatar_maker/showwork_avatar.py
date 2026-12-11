"""Little faces that people build from parts.

A face is a set of numbers: which skin, hair, eyes, and so on. To add a part,
add a line to its list. Add it at the end, so saved faces stay the same.
"""
import random
from html import escape

LINE = 'stroke="#222" stroke-width="1.5" stroke-linejoin="round"'
PEN = 'fill="none" stroke="#1d1d1d" stroke-width="2" stroke-linecap="round"'

STAR = "M25 26.500l1.400 3 3.300.300-2.500 2.200.800 3.200-3-1.700-3 1.700.800-3.200-2.500-2.200 3.300-.300z"

# Each list: (name, color or drawing). {hair} becomes the hair color.
# The drawings use a 64 x 64 grid.
SKIN = [("Peach", "#f6d3b3"), ("Tan", "#e0ac7e"), ("Brown", "#a8714a"),
        ("Deep brown", "#7a5038"), ("Alien green", "#a6dc85"),
        ("Robot gray", "#c6ced6")]

HAIR_COLOR = [("Black", "#2a2523"), ("Brown", "#7a4b25"), ("Blonde", "#edca5f"),
              ("Red", "#c94b2c"), ("Blue", "#3b7be0"), ("Pink", "#ee74ae")]

BACKGROUND = [("Sky", "#cfe6ff"), ("Mint", "#cdeedb"), ("Sunshine", "#ffe9a8"),
              ("Rose", "#ffd6de"), ("Lavender", "#e2d8ff"), ("Night", "#39406b")]

HAIR = [
    ("No hair", ""),
    ("Short hair", f'<path d="M15.500 29C15 18 22 12.500 32 12.500S49 18 48.500 29c-3-6-6-8-9-8'
                   f'-6 3.500-13 4-19 3-2 1-4 2.500-5 5z" fill="{{hair}}" {LINE}/>'),
    ("Spiky hair", f'<path d="M15 29l1-11 5 3 1-11 7 6 5-9 4 9 9-5-1 9 5 0-2 10c-4-7-9-9-17-9'
                   f's-13 3-17 8z" fill="{{hair}}" {LINE}/>'),
    ("Long hair", f'<path d="M15.500 31c0-12 7-19 16.500-19s16.500 7 16.500 19c-7-2-13-5-16-10'
                  f'-4 5.500-10 9-17 10z" fill="{{hair}}" {LINE}/>'),
    ("Hair bun", f'<circle cx="32" cy="10.500" r="6" fill="{{hair}}" {LINE}/>'
                 f'<path d="M15.500 29C15 18 22 14 32 14s17 4 16.500 15c-5-7-10-9-16.500-9'
                 f's-11.500 2-16.500 9z" fill="{{hair}}" {LINE}/>'),
    ("Curly hair", "".join(
        f'<circle cx="{x}" cy="{y}" r="6" fill="{{hair}}" {LINE}/>'
        for x, y in ((17.5, 26), (20, 18.5), (27, 14), (37, 14), (44, 18.5), (46.5, 26)))),
    ("Mohawk", f'<path d="M26.500 20c-2-7 0-13 5.500-16 5.500 3 7.500 9 5.500 16-3.500-2-7.500-2-11 0z" '
               f'fill="{{hair}}" {LINE}/>'),
]

# Long hair also needs a part behind the head.
BEHIND = {3: f'<path d="M12 53V31c0-13 9-21 20-21s20 8 20 21v22h-10V31H22v22z" '
             f'fill="{{hair}}" {LINE}/>'}

EYES = [
    ("Dot eyes", '<circle cx="25" cy="31" r="2.500" fill="#1d1d1d"/>'
                 '<circle cx="39" cy="31" r="2.500" fill="#1d1d1d"/>'),
    ("Happy eyes", f'<path d="M22 32.500c1.500-4 4.500-4 6 0M36 32.500c1.500-4 4.500-4 6 0" {PEN}/>'),
    ("Wide eyes", '<g fill="#fff" stroke="#222" stroke-width="1.200">'
                  '<circle cx="25" cy="31" r="4.500"/><circle cx="39" cy="31" r="4.500"/></g>'
                  '<circle cx="25.500" cy="31.500" r="2" fill="#1d1d1d"/>'
                  '<circle cx="38.500" cy="31.500" r="2" fill="#1d1d1d"/>'),
    ("Wink", f'<circle cx="25" cy="31" r="2.500" fill="#1d1d1d"/><path d="M36 31.500h6" {PEN}/>'),
    ("Sleepy eyes", f'<path d="M21.500 30h7M35.500 30h7" {PEN}/>'
                    '<path d="M23 30.500a2 2 0 004 0zM37 30.500a2 2 0 004 0z" fill="#1d1d1d"/>'),
    ("Star eyes", f'<g fill="#ffb300" stroke="#5c3d00" stroke-width=".900">'
                  f'<path d="{STAR}"/><path d="{STAR}" transform="translate(14 0)"/></g>'),
]

MOUTH = [
    ("Smile", f'<path d="M26 39.500c3 4 9 4 12 0" {PEN}/>'),
    ("Big grin", '<path d="M24.500 38.500h15c-.800 5-3.800 7.500-7.500 7.500s-6.700-2.500-7.500-7.500z" '
                 'fill="#7a1f1f" stroke="#1d1d1d" stroke-width="1.300" stroke-linejoin="round"/>'
                 '<path d="M25.500 39.300h13l-.400 1.800H25.900z" fill="#fff"/>'),
    ("Straight face", f'<path d="M27 41.500h10" {PEN}/>'),
    ("Surprised", '<ellipse cx="32" cy="42" rx="3" ry="3.800" fill="#7a1f1f" stroke="#1d1d1d" '
                  'stroke-width="1.300"/>'),
    ("Tongue out", '<path d="M29.500 41.500v2c0 3.600 5.500 3.600 5.500 0v-2z" fill="#ee7488" '
                   'stroke="#1d1d1d" stroke-width="1.200"/>'
                   f'<path d="M26 39.500c3 3 9 3 12 0" {PEN}/>'),
    ("Smirk", f'<path d="M27 42.500c4 1 8-.500 10.500-3.500" {PEN}/>'),
]

EXTRA = [
    ("Nothing extra", ""),
    ("Round glasses", '<g fill="none" stroke="#222" stroke-width="1.600">'
                      '<circle cx="25" cy="31" r="5.800"/><circle cx="39" cy="31" r="5.800"/>'
                      '<path d="M30.800 31h2.400M19.200 30l-4-1M44.800 30l4-1"/></g>'),
    ("Sunglasses", '<path d="M18.500 27.500h11.500v4c0 3-2 5-5.700 5s-5.800-2-5.800-5zM34 27.500h11.500v4'
                   'c0 3-2.100 5-5.800 5S34 34.500 34 31.500z" fill="#111"/>'
                   '<path d="M30 29h4M18.500 28.500l-3.500 1M45.500 28.500l3.500 1" stroke="#111" '
                   'stroke-width="1.600"/>'),
    ("Safety goggles", '<path d="M14.500 31h3M46.500 31h3" stroke="#555" stroke-width="3.500"/>'
                       '<rect x="17.500" y="24.500" width="29" height="13" rx="6.500" fill="#bfe6ff" '
                       'fill-opacity=".300" stroke="#e89000" stroke-width="2.200"/>'),
    ("Hard hat", f'<path d="M15.500 22c.800-9.500 7.500-15 16.500-15s15.700 5.500 16.500 15z" fill="#ffcb05" {LINE}/>'
                 f'<rect x="11.500" y="20.500" width="41" height="4.500" rx="2.200" fill="#ffcb05" {LINE}/>'
                 '<path d="M28.500 8v12M35.500 8v12" stroke="#222" stroke-width="1"/>'),
    ("Mission control headset",
     '<path d="M14.500 32C14.500 18.500 22 11.500 32 11.500S49.500 18.500 49.500 32" fill="none" '
     'stroke="#222" stroke-width="2.600"/>'
     '<rect x="11" y="27.500" width="7" height="11" rx="3" fill="#444"/>'
     '<rect x="46" y="27.500" width="7" height="11" rx="3" fill="#444"/>'
     '<path d="M49.500 38.500c0 6-5 8.500-11 8.500" fill="none" stroke="#222" stroke-width="1.800"/>'
     '<circle cx="37" cy="47" r="2.300" fill="#222"/>'),
    ("Mustache", '<path d="M32 36.500c-2.500-2-7-1.500-9.500 2 3.500 2 7.500 1.500 9.500-.500 2 2 6 2.500 9.500.500'
                 '-2.500-3.500-7-4-9.500-2z" fill="{hair}" stroke="#222" stroke-width=".800"/>'),
    ("Beard", ""),  # drawn under the mouth, see BEARD
]

BEARD = (f'<path d="M16.500 33c0 12 7 18.500 15.500 18.500S47.500 45 47.500 33c-3 4-5.500 5.500-8.500 5.500'
         f'-3-1.500-11-1.500-14 0-3 0-5.500-1.500-8.500-5.500z" fill="{{hair}}" {LINE}/>')

# key: (title, list of parts). The order here is the order in the builder.
PARTS = {
    "skin": ("Skin", SKIN),
    "hair": ("Hair", HAIR),
    "color": ("Hair color", HAIR_COLOR),
    "eyes": ("Eyes", EYES),
    "mouth": ("Mouth", MOUTH),
    "extra": ("Extra", EXTRA),
    "back": ("Background", BACKGROUND),
}
COLORS = ("skin", "color", "back")


def clean(face):
    """A face with a legal number for every part. Saved files can hold anything."""
    face = face if isinstance(face, dict) else {}
    good = {}
    for key, (_, choices) in PARTS.items():
        n = face.get(key)
        good[key] = n if type(n) is int and 0 <= n < len(choices) else 0
    return good


def random_face():
    return {key: random.randrange(len(choices)) for key, (_, choices) in PARTS.items()}


def draw(face, tip=""):
    """The face as one SVG picture."""
    f = clean(face)
    skin, hair = SKIN[f["skin"]][1], HAIR_COLOR[f["color"]][1]
    beard = BEARD if EXTRA[f["extra"]][0] == "Beard" else ""
    inside = (
        f'<circle cx="32" cy="32" r="31.500" fill="{BACKGROUND[f["back"]][1]}"/>'
        f'<path d="M14 57c3-8 10-11 18-11s15 3 18 11c-5 4.500-11 6.500-18 6.500S19 61.500 14 57z" '
        f'fill="#7c879c" {LINE}/>'
        + BEHIND.get(f["hair"], "")
        + f'<circle cx="15.500" cy="32" r="3.800" fill="{skin}" {LINE}/>'
        f'<circle cx="48.500" cy="32" r="3.800" fill="{skin}" {LINE}/>'
        f'<circle cx="32" cy="31" r="17" fill="{skin}" {LINE}/>'
        + beard + EYES[f["eyes"]][1] + MOUTH[f["mouth"]][1]
        + HAIR[f["hair"]][1] + EXTRA[f["extra"]][1]
    ).replace("{hair}", hair)
    words = escape(tip, quote=True)
    label = f' data-tip="{words}" aria-label="{words}"' if tip else ' aria-hidden="true"'
    return f'<svg class="face" viewBox="0 0 64 64" role="img"{label}>{inside}</svg>'


# ---------------------------------------------------------------- the team

_people = {}  # name in lower case -> {"name": ..., "face": ...}


def use(records, me=None):
    """Learn the faces of the team. The newest save of a name wins.

    me: the face on this computer, which can be newer than the saved one.
    """
    _people.clear()
    for person in [r for r in records if r["type"] == "person"] + [me or {}]:
        name = str(person.get("name") or "").strip()
        if name and isinstance(person.get("face"), dict):
            # A tutorial character has a face, but nobody can sign in as it.
            practice = str(person.get("script", "")).startswith("tutorial/")
            _people[name.lower()] = {"name": name, "face": clean(person["face"]),
                                     "practice": practice}


def people():
    """The real people of the team."""
    return sorted((p for p in _people.values() if not p["practice"]),
                  key=lambda p: p["name"].lower())


def find(name):
    return _people.get(str(name or "").strip().lower())


def face(name):
    """The small picture for a name: their face, or their first letter."""
    name = str(name or "").strip()
    known = find(name)
    if known:
        return draw(known["face"], known["name"])
    if not name:
        return ""
    color = BACKGROUND[sum(map(ord, name.lower())) % 5][1]
    words = escape(name, quote=True)
    return (f'<svg class="face" viewBox="0 0 64 64" role="img" data-tip="{words}" '
            f'aria-label="{words}"><circle cx="32" cy="32" r="31.500" fill="{color}"/>'
            '<text x="32" y="43" text-anchor="middle" font-size="32" font-weight="600" '
            f'fill="#333">{escape(name[0].upper())}</text></svg>')


def who(name):
    """A face, then the name."""
    return f"{face(name)}<b>{escape(str(name or ''), quote=True)}</b>"


def builder(current):
    """The big preview and the rows of parts to choose from."""
    f = clean(current)
    rows = ""
    for key, (title, choices) in PARTS.items():
        buttons = ""
        for i, (name, art) in enumerate(choices):
            sample = (f'<i class="swatch" style="background:{art}"></i>'
                      if key in COLORS else draw({**f, key: i}))
            on = f[key] == i
            buttons += (f'<button type="button" class="option{" on" if on else ""}" '
                        f'data-part="{key}" data-option="{i}" data-tip="{name}" '
                        f'aria-label="{title}: {name}" aria-pressed="{str(on).lower()}">'
                        f"{sample}</button>")
        rows += f'<div class="parts"><b>{title}</b><div>{buttons}</div></div>'
    return f'<div class="preview">{draw(f)}</div><div class="choices">{rows}</div>'
