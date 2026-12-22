"""The callouts that people put on a value, and their icons.

To add a callout type, draw an icon, then add a line to TIPS and to KINDS.
The icons are small drawings of our own, as a nod to the originals.
"""
from html import escape

# Each drawing uses a 24 x 24 grid.
ICONS = {
    # Among Us crewmate
    "sus": (
        '<rect x="2.5" y="9" width="6" height="9" rx="2.5" fill="#a50f15" '
        'stroke="#111" stroke-width="1.5"/>'
        '<path d="M6.5 9.5c0-4.5 3-7 6.8-7s6.7 2.500 6.7 7V22h-4.500v-3.500h-4.2V22H6.500z" '
        'fill="#e0201c" stroke="#111" stroke-width="1.5" stroke-linejoin="round"/>'
        '<rect x="11" y="6.500" width="11" height="6" rx="3" fill="#a8dcef" '
        'stroke="#111" stroke-width="1.5"/>'),
    # Eye of Sauron
    "check": (
        '<path d="M1 12C4.500 6 8 4 12 4s7.500 2 11 8c-3.500 6-7 8-11 8s-7.500-2-11-8z" '
        'fill="#f2740d" stroke="#8a2b00" stroke-width="1.4"/>'
        '<ellipse cx="12" cy="12" rx="5.2" ry="6.4" fill="#ffd23f"/>'
        '<ellipse cx="12" cy="12" rx="1.4" ry="6.2" fill="#111"/>'),
    # Magic 8-Ball
    "expect": (
        '<circle cx="12" cy="12" r="10.5" fill="#171717"/>'
        '<circle cx="12" cy="10" r="5.6" fill="#fff"/>'
        '<circle cx="12" cy="8.300" r="1.7" fill="none" stroke="#171717" stroke-width="1.4"/>'
        '<circle cx="12" cy="11.900" r="2" fill="none" stroke="#171717" stroke-width="1.4"/>'),
    # the ? block from Super Mario
    "question": (
        '<rect x="2" y="2" width="20" height="20" rx="3" fill="#f5b320" '
        'stroke="#7a3b00" stroke-width="1.6"/>'
        '<path d="M8.500 9.500c0-5 7.500-5 7.500-.5 0 3-4 3-4 6" fill="none" '
        'stroke="#fff" stroke-width="3" stroke-linecap="round"/>'
        '<circle cx="12" cy="18.500" r="1.7" fill="#fff"/>'),
    # 1-Up mushroom
    "idea": (
        '<path d="M7 13h10v5.500c0 2-2 3.500-5 3.500s-5-1.500-5-3.500z" fill="#fbe3c0" '
        'stroke="#111" stroke-width="1.4"/>'
        '<path d="M2 12.500C2 6.500 6.500 2 12 2s10 4.500 10 10.500c0 2-3 3-10 3s-10-1-10-3z" '
        'fill="#2fae3e" stroke="#111" stroke-width="1.4"/>'
        '<circle cx="12" cy="7.500" r="3" fill="#fff"/>'
        '<circle cx="4.800" cy="11.500" r="1.8" fill="#fff"/>'
        '<circle cx="19.200" cy="11.500" r="1.8" fill="#fff"/>'),
    # a plain speech bubble
    "note": (
        '<path d="M3 5.500a2.500 2.500 0 012.500-2.500h13A2.500 2.500 0 0121 5.500v8a2.500 2.500 0 01-2.500 2.500H11'
        'l-5.500 4.500V16A2.500 2.500 0 013 13.500z" fill="#fff" stroke="#555" '
        'stroke-width="1.7" stroke-linejoin="round"/>'),
    # banana peel from Mario Kart: careful
    "warn": (
        '<path d="M10 4.500h4l.5 7c3 .5 6.500 3 8 8-3.500.500-6-.800-7.500-3l-.500 4.500c-1.500 1.500-3.500 1.500-5 0'
        'L9 16.500c-1.500 2.200-4 3.500-7.500 3 1.500-5 5-7.500 8-8z" fill="#ffd426" stroke="#5c4300" '
        'stroke-width="1.4" stroke-linejoin="round"/>'
        '<path d="M10.300 1.500h3.400l.3 3h-4z" fill="#5c4300"/>'
        '<path d="M9.500 11.500c1 2 4 2 5 0" fill="none" stroke="#5c4300" stroke-width="1.2"/>'),
    # red shell from Mario Kart: you got hit
    "fail": (
        '<path d="M2.500 15C2.500 8.500 6.500 3.500 12 3.500s9.500 5 9.500 11.500z" fill="#d7261e" '
        'stroke="#111" stroke-width="1.5" stroke-linejoin="round"/>'
        '<path d="M12 6.500l4 3-1.500 4.500h-5L8 9.500z" fill="none" stroke="#7d0f0b" stroke-width="1.5"/>'
        '<rect x="2" y="14.500" width="20" height="5.500" rx="2.700" fill="#fff" stroke="#111" '
        'stroke-width="1.5"/>'),
    # the "deal with it" sunglasses
    "accept": (
        '<path d="M1 7h22v3h-1v4h-2v2h-5v-2h-2v-4h-2v4H9v2H4v-2H2v-4H1z" fill="#111"/>'
        '<path d="M4 10h2v2H4zM6 12h2v2H6zM15 10h2v2h-2zM17 12h2v2h-2z" fill="#fff"/>'),
    # World of Warcraft: a quest is free to take
    "quest": (
        '<path d="M8.500 2h7l-1.500 13h-4z" fill="#ffd100" stroke="#5a3d00" '
        'stroke-width="1.5" stroke-linejoin="round"/>'
        '<circle cx="12" cy="19.500" r="2.800" fill="#ffd100" stroke="#5a3d00" stroke-width="1.5"/>'),
    # World of Warcraft: somebody has the quest
    "claimed": (
        '<path d="M6.500 8C6.500 0 18 0 18 7.500c0 4-4.500 4-4.500 8h-3.500c0-5 4.500-5 4.500-8 '
        '0-3-4.500-3-4.500.500z" fill="#cfcfcf" stroke="#444" stroke-width="1.4" stroke-linejoin="round"/>'
        '<circle cx="11.800" cy="19.800" r="2.600" fill="#cfcfcf" stroke="#444" stroke-width="1.4"/>'),
    # MythBusters: you blew it up to find out
    "test": (
        '<g transform="rotate(25 10 15)"><rect x="6" y="8" width="8" height="14" rx="1.500" '
        'fill="#d7261e" stroke="#111" stroke-width="1.4"/><path d="M6 12h8M6 18h8" '
        'stroke="#111" stroke-width="1"/></g>'
        '<path d="M13.500 8.500c0-3 2-4.500 4.500-3.500" fill="none" stroke="#111" '
        'stroke-width="1.5" stroke-linecap="round"/>'
        '<path d="M19 1.500l1 2.800 3 .2-2.300 1.900.8 2.900-2.500-1.600-2.500 1.600.8-2.900-2.300-1.900 3-.2z" '
        'fill="#ffb000"/>'),
    # The Matrix: red pill, blue pill
    "sim": (
        '<g transform="rotate(35 7.500 12)"><rect x="4.300" y="4" width="6.400" height="16" rx="3.200" '
        'fill="#d7261e" stroke="#111" stroke-width="1.2"/><path d="M4.300 12h6.400" stroke="#111" '
        'stroke-width="1"/><path d="M6.300 7v3" stroke="#fff" stroke-width="1.3" stroke-linecap="round"/></g>'
        '<g transform="rotate(35 16.500 12)"><rect x="13.300" y="4" width="6.400" height="16" rx="3.200" '
        'fill="#2563d9" stroke="#111" stroke-width="1.2"/><path d="M13.300 12h6.400" stroke="#111" '
        'stroke-width="1"/><path d="M15.300 7v3" stroke="#fff" stroke-width="1.3" stroke-linecap="round"/></g>'),
    # Good Will Hunting: the math on the chalkboard
    "calc": (
        '<rect x="2" y="3.500" width="20" height="15" rx="1.500" fill="#2f6b4f" stroke="#7a5229" '
        'stroke-width="2"/><path d="M5.500 8h5M8 5.800v4.400M13.500 8h5M6 13.500h4M13.500 12.500h5'
        'M13.500 15h5" fill="none" stroke="#fff" stroke-width="1.3" stroke-linecap="round"/>'
        '<path d="M4 21.500h16" stroke="#7a5229" stroke-width="1.8" stroke-linecap="round"/>'),
    # Indiana Jones: the hat of a researcher
    "paper": (
        '<path d="M6 15.500c.500-6 1.800-11 3.500-11 1 0 1.500 1.200 2.500 1.200s1.500-1.200 2.500-1.200'
        'c1.700 0 3 5 3.500 11z" fill="#9a6a35" stroke="#2e1a07" stroke-width="1.4" stroke-linejoin="round"/>'
        '<path d="M6.400 12h11.200l.4 3.500H6z" fill="#3b2410"/>'
        '<path d="M1.500 16.500c3 4.500 18 4.500 21 0-3-2-18-2-21 0z" fill="#9a6a35" stroke="#2e1a07" '
        'stroke-width="1.4" stroke-linejoin="round"/>'),
    # Harry Potter: the Golden Snitch
    "other": (
        '<path d="M9 11C6.500 6 3.500 4.500 1 5.500c2 1 2 2.200 3.200 3.200-1.200 0-2 .3-2.700.8 '
        '2.300.5 3 2.300 5.500 3z" fill="#fff" stroke="#777" stroke-width="1"/>'
        '<path d="M15 11c2.500-5 5.500-6.500 8-5.500-2 1-2 2.200-3.200 3.200 1.200 0 2 .3 2.700.8'
        '-2.300.5-3 2.300-5.500 3z" fill="#fff" stroke="#777" stroke-width="1"/>'
        '<circle cx="12" cy="13.500" r="5.200" fill="#f2c230" stroke="#7a5600" stroke-width="1.4"/>'),
}

# key: (name on the button, hint in the text box, must it have text?)
KINDS = {
    "note": ("Comment", "What do you want to say?", True),
    "sus": ("Sus", "What looks suspicious? (optional)", False),
    "check": ("Look at this", "What must someone check? (optional)", False),
    "expect": ("I predict", "Why do you expect this? (optional)", False),
    "question": ("Question", "What do you want to know?", True),
    "idea": ("Idea", "What is your idea?", True),
}

# These stay at the top of the page until a person clicks Done.
CALLOUTS = ("sus", "check", "question")

# How a person gets a value: key: (name, the trophy it earns).
HOW = {
    "test": ("Test", "MythBuster"),
    "sim": ("Simulation", "Neo"),
    "calc": ("Hand calculation", "Good Will Hunting"),
    "paper": ("Paper or datasheet", "Indiana Jones"),
    "other": ("Something else", "Golden Snitch"),
}

# A flag changes the color of a value, and of everything after it.
FLAGS = {
    "warn": ("I have a bad feeling about this", "Warning: use it with care."),
    "fail": ("Houston, we have a problem", "Failed: do not use it."),
}


# The words that show when a person points at an icon.
TIPS = {
    "sus": "Sus (Among Us crewmate): this looks suspicious.",
    "check": "Look at this (Eye of Sauron): someone wants the team to check this.",
    "expect": "I predict (Magic 8-Ball): the number that someone expects.",
    "question": "Question (Mario ? block): someone wants to know something.",
    "idea": "Idea (1-Up mushroom): a suggestion.",
    "note": "Comment: a plain note.",
    "warn": "Warning flag (Mario Kart banana peel): a person says to use this with care.",
    "fail": "Failed flag (Mario Kart red shell): a person says to not use this.",
    "accept": "Accepted (deal-with-it sunglasses): a person passed a check that did not pass.",
    "quest": "Open quest (World of Warcraft !): we need this value, and nobody has it.",
    "claimed": "Claimed quest (World of Warcraft ?): someone works on this value.",
    "test": "MythBuster trophy: got a value by test.",
    "sim": "Neo trophy (The Matrix pills): got a value by simulation.",
    "calc": "Good Will Hunting trophy: got a value by hand calculation.",
    "paper": "Indiana Jones trophy: got a value from research.",
    "other": "Golden Snitch trophy: got a value some other way.",
}


def icon(name, tip=None):
    """The drawing of one icon. tip replaces the usual words."""
    words = escape(tip or TIPS[name], quote=True)
    return (f'<svg class="ico" viewBox="0 0 24 24" role="img" aria-label="{words}" '
            f'data-tip="{words}">{ICONS[name]}</svg>')
