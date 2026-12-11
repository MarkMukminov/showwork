"""Thirty Mario characters, drawn as small pictures.

These are fan drawings. Mario and the other characters belong to Nintendo.

Each drawing uses a 64 x 64 grid, on a round background. To add a character,
write a function, then add a line to CHARACTERS at the end of this file.
"""

K = "#1d1d1d"      # the outline
SKIN = "#fbcba2"
RED = "#e52521"
GOLD = "#ffcf2e"
WHITE = "#fff"


# ---------------------------------------------------------------- tools

def shape(d, fill, w=1.4):
    """A filled outline. w=0 gives no line around it."""
    edge = f' stroke="{K}" stroke-width="{w}" stroke-linejoin="round"' if w else ""
    return f'<path d="{d}" fill="{fill}"{edge}/>'


def oval(cx, cy, rx, ry, fill, w=1.4):
    edge = f' stroke="{K}" stroke-width="{w}"' if w else ""
    return f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{fill}"{edge}/>'


def dot(cx, cy, r, fill, w=1.4):
    return oval(cx, cy, r, r, fill, w)


def pen(d, color=K, w=1.5):
    """A line with no fill."""
    return (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" '
            'stroke-linecap="round" stroke-linejoin="round"/>')


def both(part):
    """The part, and its mirror image on the other side."""
    return f'{part}<g transform="matrix(-1 0 0 1 64 0)">{part}</g>'


def eyes(y, gap=4.8, rx=2.7, ry=3.8, iris="#2563c9", x=32):
    out = ""
    for cx in (x - gap, x + gap):
        out += (oval(cx, y, rx, ry, WHITE, 1)
                + oval(cx, y + 0.7, round(rx * .62, 2), round(ry * .6, 2), iris, 0)
                + oval(cx, y + 0.9, round(rx * .32, 2), round(ry * .34, 2), K, 0))
    return out


def body(color):
    """Shoulders at the bottom of the picture."""
    return shape("M14 57c3-7 10-11 18-11s15 4 18 11c-5 4.5-11 6.5-18 6.5S19 61.5 14 57z", color)


# ---------------------------------------------------------------- heroes

def mario():
    return (
        body(RED) + both(shape("M22.5 50h4v12.5l-4-1.5z", "#2850b8", 1))
        + both(shape("M15.5 28c-3 5-2 13 4 16l3-6-1-10z", "#5a3416"))
        + both(dot(16, 36, 3.8, SKIN))
        + oval(32, 36, 15, 15, SKIN)
        + eyes(31.5)
        + shape("M19 42c3-4 8.500-3.500 13-1.500 4.500-2 10-2.500 13 1.500-1 4-4 3.500-5.500 2.500"
                "-1 3-4.500 3.500-7.500 1.500-3 2-6.500 1.500-7.500-1.500-1.500 1-4.500 1.500-5.500-2.500z",
                "#2b1708")
        + oval(32, 39, 5, 4, "#f7b58a")
        + shape("M13.5 28.500C13 15 21 8 32 8s19 7 18.500 20.500c-12-6-25-6-37 0z", RED)
        + dot(32, 16.5, 6, WHITE, 1)
        + pen("M28.800 19.500v-5.800l3.200 4 3.200-4v5.800", RED, 1.8)
    )


def luigi():
    green = "#2e9e47"
    return (
        body(green) + both(shape("M22.5 50h4v12.5l-4-1.5z", "#26337a", 1))
        + both(shape("M17 28c-3 5-2 13 4 17l3-7-1-10z", "#3d2410"))
        + both(dot(17.5, 36, 3.8, SKIN))
        + oval(32, 36.5, 13.5, 16, SKIN)
        + eyes(31.5, 4.4, 2.5, 4)
        + shape("M20.500 42.500c3.500-2.500 7.500-3 11.500-1.500 4-1.500 8-1 11.500 1.500"
                "-3 4-8 4-11.500 1.500-3.500 2.500-8.500 2.500-11.500-1.500z", "#1f1208")
        + oval(32, 39, 4.2, 3.8, "#f7b58a")
        + pen("M29 48.500c2 1.500 4 1.500 6 0")
        + shape("M15 28.500C14 13 21.500 5.500 32 5.500s18 7.500 17 23c-11-6-23-6-34 0z", green)
        + dot(32, 15, 6, WHITE, 1)
        + pen("M30 11.500v7h4.800", green, 2)
    )


def princess(hair, dress, gem, hair_back, bangs, skin=SKIN):
    return (
        shape(hair_back, hair)
        + body(dress) + dot(32, 53.5, 3, gem, 1)
        + oval(32, 34.5, 13, 14, skin)
        + eyes(35, 5, 2.4, 3.5)
        + both(pen("M23.500 31.500l2 1", K, 1.2))
        + shape(bangs, hair)
        + shape("M28.500 43c2.500 4 4.500 4 7 0-2.500.800-4.500.800-7 0z", "#e0457b", 1)
        + shape("M24 18l-1.500-12 5.500 5.500 4-7.500 4 7.500 5.500-5.500L40 18z", GOLD)
        + dot(32, 13.5, 2, gem, .8)
    )


def peach():
    return (princess(
        "#f9d548", "#f48fb8", "#3aa0e8",
        "M11 51C9 30 15 11 32 11s23 19 21 40c-5 1-9-1-10-5H21c-1 4-5 6-10 5z",
        "M18.500 34c0-11 6-18 13.500-18s13.500 7 13.500 18c-4-2-7-5.500-8.500-10-3 5.500-10 10-18.500 10z")
        + both(dot(19, 41, 2.4, "#3aa0e8", 1)))


def daisy():
    return (princess(
        "#b4531c", "#f7971e", "#24b894",
        "M11 45c4-2 4-7 4-13 0-12 7-20 17-20s17 8 17 20c0 6 0 11 4 13-4 4-10 3-12-1H23c-2 4-8 5-12 1z",
        "M19 33c0-11 5.500-17 13-17s13 6 13 17c-3-1-6.500-4-7.500-8-2.500 4-6 5.500-9.500 5.500l2-4"
        "c-3 3.500-6.500 6-11 6.500z", "#f2b98b")
        + both(dot(19, 41, 3, WHITE, 1) + dot(19, 41, 1.2, GOLD, 0)))


def rosalina():
    blonde = "#f6e39b"
    return (
        shape("M11 57C9 33 15 11 32 11s23 22 21 46c-6 0-10-3-11-9H22c-1 6-5 9-11 9z", blonde)
        + body("#5ecbc6") + dot(32, 54, 3, GOLD, 1)
        + oval(32, 35, 12.5, 13.5, SKIN)
        + eyes(35.5, 5, 2.4, 3.5, "#1fa3bd")
        + pen("M23.500 32l2 1", K, 1.2)
        + shape("M19.500 34C19 22 25 16.500 32 16.500c8.500 0 14.500 7 14 18.500-.500 6-2 10-5 11"
                " .500-2 .500-5 0-7-7-1-11-7-9.500-12.500-3.500 4.500-7 7-12 7.500z", blonde)
        + pen("M28.500 44c1.500 2 3.500 2 5 0", "#c23a6b", 1.8)
        + shape("M25 18l-1.500-11 5 5L32 4.500l3.500 7.500 5-5L39 18z", "#dfe8f2")
        + dot(32, 13.5, 2, "#ee6fb0", .8)
        + dot(19, 42, 2.3, GOLD, 1)
    )


def mushroom(cap, spot, vest, face_extra=""):
    return (
        body(vest) + pen("M26 49l6 13 6-13", GOLD, 2)
        + oval(32, 40, 12.5, 11.5, SKIN)
        + both(oval(27.3, 39, 1.8, 3.3, K, 0) + dot(27.8, 37.6, .7, WHITE, 0))
        + shape("M27.500 45c1.500 5 7.500 5 9 0z", "#8e2b2b", 1)
        + face_extra
        + shape("M9.500 30C9.500 16 19.500 7 32 7s22.500 9 22.500 23c0 4.500-3.500 6.500-7.500 5"
                "-8-4-22-4-30 0-4 1.500-7.500-.500-7.500-5z", cap)
        + dot(32, 16.5, 7, spot, 1)
        + both(shape("M10.500 27c1-5 4-8.500 8-9 3 4 2 10-3 13-3 1.500-5.500-.500-5-4z", spot, 1))
    )


def toad():
    return mushroom(WHITE, RED, "#2c5fd0")


def toadette():
    pink = "#f0609f"
    braids = both(dot(12.5, 45, 7, pink) + dot(11.5, 45.5, 2.8, WHITE, 0))
    lashes = both(pen("M24 36l2 .800", K, 1.2))
    return mushroom(pink, WHITE, "#d63b6f", lashes) + braids


def yoshi():
    green = "#57c13c"
    return (
        shape("M43 15l12 1-6 5.500 10 3.500-8 4.500 6 6-11 1z", "#ee4b2b")
        + shape("M22 44c-4 6-4 13-1 17 7 3 15 3 22 0 3-6 1-13-3-17z", green)
        + oval(31, 59, 7, 5, WHITE, 1)
        + oval(33, 31, 14, 14, green)
        + both_eyes_yoshi()
        + oval(30, 39, 17.5, 12, green)
        + shape("M13.500 41c2 8.500 8.500 11.500 16.500 11.500S45 49 47 42c-9 5-23 5-33.500-1z", WHITE)
        + oval(23, 34.5, 1.4, 2.1, K, 0) + oval(32, 33.5, 1.4, 2.1, K, 0)
    )


def both_eyes_yoshi():
    return (oval(28, 19, 6, 9.5, WHITE) + oval(39.5, 19, 6, 9.5, WHITE)
            + oval(29.5, 20.5, 2.3, 4.2, K, 0) + oval(38.5, 20.5, 2.3, 4.2, K, 0)
            + dot(30.2, 18.8, .9, WHITE, 0) + dot(39.2, 18.8, .9, WHITE, 0))


def birdo():
    pink = "#f46fae"
    return (
        shape("M25 44c-3 6-3 12 0 17 6 2.500 12 2.500 18 0 2-6 1-12-2-17z", pink)
        + oval(36, 31, 15, 15.5, pink)
        + shape("M36 15L22 6.500v15zM36 15l14-8.500v15z", RED)
        + dot(36, 15, 3.8, RED)
        + oval(33, 28, 3.8, 6, WHITE) + oval(43, 28, 3.8, 6, WHITE)
        + oval(32.5, 29, 1.8, 3.4, K, 0) + oval(42.5, 29, 1.8, 3.4, K, 0)
        + pen("M30 22.500l-2-2.500M46 22.500l2-2.500", K, 1.3)
        + oval(22, 42, 11.5, 10, pink)
        + oval(17.5, 43, 6.5, 7, "#fba6cd")
        + oval(17, 43.5, 3.4, 4, "#6e1636", 0)
    )


def donkey_kong():
    fur, tan = "#8a4a1d", "#eab780"
    return (
        shape("M26 49h12l4 13-10 2-10-2z", RED)
        + '<text x="32" y="61" font-family="Arial,sans-serif" font-size="8" font-weight="700" '
          f'text-anchor="middle" fill="{GOLD}">DK</text>'
        + both(dot(13, 32, 6, fur) + dot(13, 32, 2.8, tan, 0))
        + shape("M33 3c1 4 4 6 5 9 8 3 13 11 13 21 0 11-8 18-19 18s-19-7-19-18c0-10 6-18 15-21"
                " 0-4 2-7 5-9z", fur)
        + shape("M32 24c3-6 14-6 15 3 .500 5-2 8-2 11 0 7-6 11-13 11s-13-4-13-11c0-3-2.500-6-2-11"
                " 1-9 12-9 15-3z", tan)
        + eyes(28.5, 5, 2.7, 3.2, "#5a3416")
        + both(pen("M22 24.500c3-2.500 6.500-2 8.500.500", "#4a2509", 2.4))
        + oval(32, 40.5, 11, 7.5, "#f5cd9c")
        + both(oval(29, 37.3, 1.4, 1.8, K, 0))
        + pen("M25 42.500c4 4 10 4 14 0")
    )


def diddy_kong():
    fur, tan = "#7d3f17", "#eab780"
    return (
        body(RED) + dot(24, 55, 1.8, GOLD, 0) + dot(40, 55, 1.8, GOLD, 0)
        + both(dot(13.5, 34, 7.5, tan) + dot(13.5, 34, 3.4, "#d08f5c", 0))
        + oval(32, 34, 15, 15, fur)
        + shape("M32 28c4-5 12-3 12 4 0 3-2 4.500-2 7 0 7-4.500 11-10 11s-10-4-10-11c0-2.500-2-4-2-7"
                " 0-7 8-9 12-4z", tan)
        + eyes(31.5, 4.5, 2.5, 3.4, "#5a3416")
        + oval(32, 38.5, 3, 2.1, "#7a4320", 0)
        + shape("M25 42c1.500 7.500 12.500 7.500 14 0z", WHITE)
        + shape("M15.500 25c0-10 7.500-16 16.500-16s16.500 6 16.500 16c-10-4.500-23-4.500-33 0z", RED)
        + shape("M32 11.500l1.700 3.600 3.900.500-2.900 2.700.700 3.900-3.400-1.900-3.400 1.900.700-3.900"
                "-2.900-2.700 3.900-.500z", GOLD, .8)
    )


def wario():
    yellow = "#ffd21f"
    return (
        body(yellow) + both(shape("M21.500 50h5v12.5l-5-2z", "#7b35a8", 1))
        + both(shape("M18 31l-10-7 3 13 7 5z", SKIN))
        + oval(32, 37, 16.5, 15.5, SKIN)
        + eyes(31.5, 5, 2.6, 3.3, "#2f8f3a")
        + both(pen("M22 26l8 3.500", "#2b1708", 2.4))
        + shape("M23 48c4 7.500 14 7.500 18 0z", WHITE)
        + pen("M32 49v5", K, 1)
        + shape("M32 41.500l6-3 1.500 3 6-3.500 .500 5 6-2.500-4 9.500-5-2.500-2.500 3.500-4-3.500"
                "-4.500 2-4.500-2-4 3.500-2.500-3.500-5 2.500-4-9.500 6 2.500.500-5 6 3.500 1.500-3z",
                "#2b1708", 1)
        + oval(32, 38.5, 6.5, 5, "#f28c8c")
        + shape("M13 27.500C12 14 21 8 32 8s20 6 19 19.500c-12-5.500-26-5.500-38 0z", yellow)
        + dot(32, 16, 6.2, WHITE, 1)
        + pen("M28 13.500l1.800 5.800 2.200-4 2.200 4 1.800-5.800", "#2850b8", 1.7)
    )


def waluigi():
    purple = "#7b35a8"
    return (
        body(purple) + both(shape("M22 50h4.500v12.5L22 61z", "#2b2b3a", 1))
        + both(shape("M20 30l-9-6 3 12 7 4z", SKIN))
        + shape("M18.500 27c0 13 4 20 13.500 31 9.500-11 13.500-18 13.500-31z", SKIN)
        + eyes(31.5, 5, 2.5, 3.2, "#2f8f3a")
        + both(pen("M22.500 29h8", K, 2))
        + shape("M32 43c4-3 9-1.500 12.500-5l3.500-8c3 8-1 17-9 17-3 0-5-1.500-7-1.500s-4 1.500-7 1.500"
                "c-8 0-12-9-9-17l3.500 8c3.500 3.500 8.500 2 12.500 5z", "#2b1708", 1)
        + oval(32, 39, 4, 5.2, "#f291ab")
        + pen("M28.500 50c2 1.500 5 1.500 7 0")
        + shape("M16 27.500C14 14 21 4.500 32 4.500s18 9.500 16 23c-10-5.500-22-5.500-32 0z", purple)
        + dot(32, 15, 6, WHITE, 1)
        + pen("M34.800 18.500v-7h-5", "#d69a00", 2)
    )


# ---------------------------------------------------------------- the other side

def bowser():
    green, hair = "#4e9a2f", "#e4481c"
    return (
        body("#2f7a32")
        + both(shape("M20 26c-9-2-11.500-9-8-15.500 2 5.500 7 7.500 13 7.500z", "#f6eed4"))
        + oval(32, 32, 17.5, 17, green)
        + shape("M21 19l-3-10 7 4.500 2-10 5.500 8 5-8 2 10 7-4.500-3.500 10c-6.500-2.500-15.500-2.500-22 0z",
                hair)
        + shape("M18 33c0-8 6-11 14-11s14 3 14 11v8H18z", "#f2b42c")
        + eyes(31.5, 6, 3, 3, "#c4231c")
        + both(shape("M18.500 23.500L31 29.500l-1-5z", hair, 1))
        + oval(32, 43, 13.5, 9.5, "#f8d98e")
        + both(oval(28, 38.5, 1.5, 1.9, K, 0))
        + pen("M22.500 45c5 5 14 5 19 0")
        + both(shape("M24.500 46.500l2.500 5 2-3.300z", WHITE, 1))
        + shape("M17 55c9 4 21 4 30 0v5c-9 4-21 4-30 0z", "#333")
        + "".join(shape(f"M{x} 60l2.500-6 2.500 6z", WHITE, .8) for x in (21.5, 29.5, 37.5))
    )


def bowser_jr():
    skin, hair = "#f6c239", "#e4481c"
    return (
        body("#2f8f3a")
        + both(shape("M20 22c-6-1-8.500-5-7.500-10 3 4 6.500 5 11.500 5z", "#f6eed4"))
        + oval(32, 31, 16, 16, skin)
        + shape("M18.500 22c3-7 8-9 13.500-9s10.500 2 13.500 9c-9-3.500-18-3.500-27 0z", "#4e9a2f")
        + shape("M31 14c-6-3-6-10-1-12.500-1 5 4 5 8 3-1 6-3 9-7 9.500z", hair)
        + eyes(28, 6, 3.4, 4.2, "#c4231c")
        + both(pen("M20.500 21.500l9 2.500", hair, 2.6))
        + shape("M16 37c10 3 22 3 32 0l-4.500 14L32 58.500 20.500 51z", WHITE)
        + shape("M21 41.500c7 2 15 2 22 0-1 8-5 11.500-11 11.500s-10-3.500-11-11.500z", RED, 1)
        + shape("M23 42.500l3 5 3-4.500 3 5 3-5 3 4.500 3-5c-6 1.500-12 1.500-18 0z", WHITE, .8)
    )


def koopa():
    yellow = "#ffd449"
    return (
        oval(32, 52, 20, 12, "#2fa84f") + pen("M16 55c9 6 23 6 32 0", WHITE, 3)
        + shape("M26 40h12v14c-4 2-8 2-12 0z", yellow)
        + oval(32, 27, 14, 16, yellow)
        + both(oval(27, 22, 4.3, 7.5, WHITE) + oval(28, 23.5, 1.9, 3.8, K, 0))
        + oval(32, 38.5, 12, 8.5, yellow)
        + both(dot(28.5, 35, .9, K, 0))
        + pen("M23 40c5 5 13 5 18 0")
    )


def dry_bones():
    bone = "#e9e7da"
    return (
        oval(32, 53, 19, 11, "#bdbbab") + pen("M20 51l5 4-2 5M43 50l-4 5 3 4", K, 1.2)
        + oval(32, 29, 15.5, 17, bone)
        + both(oval(26, 26.5, 4.8, 6.3, "#26262e", 0) + dot(27, 28, 1.7, "#ff6a2b", 0))
        + oval(32, 41, 11, 8, bone)
        + both(dot(29, 37.5, 1, K, 0))
        + pen("M24 43.500h16M27.500 41v5M32 41.500v5.500M36.500 41v5", K, 1.3)
        + pen("M33 12.500l-3 5 4 3-2 4.500", K, 1.3)
    )


def goomba():
    brown = "#a05b22"
    return (
        both(oval(22.5, 55, 9, 4.8, "#2e1b0d"))
        + shape("M20.500 40c0 10 4.500 15 11.500 15s11.500-5 11.500-15z", "#f6d3a2")
        + shape("M32 7c11 0 24.500 17 24.500 27.500 0 6-5.500 8.500-11.500 8.500-4-2.500-22-2.500-26 0"
                "-6 0-11.500-2.500-11.500-8.500C7.500 24 21 7 32 7z", brown)
        + both(oval(24.5, 26.5, 4.2, 5.8, WHITE, 1) + oval(26, 28, 1.9, 3.1, K, 0))
        + both(shape("M16 16.500l15 7.500-2 4-14.500-8z", K, 0))
        + pen("M22.500 41c5-5 14-5 19 0", K, 1.8)
        + both(shape("M24 39.800l1.500-6 3.500 3.700z", WHITE, 1))
    )


def ghost(fill=WHITE):
    return (shape("M31 11c13.500 0 23 10 23 23 0 5-1.500 9-3.500 12l7 3.500c-4 4.500-10 5-15 2.500"
                  "-3.500 2-7.500 3-11.500 3C17.500 55 8 45 8 33c0-12 9.500-22 23-22z", fill)
            + oval(9, 41, 5.5, 3.8, fill))


def boo():
    return (
        ghost()
        + oval(23.5, 27, 3.2, 4.8, K, 0) + oval(37.5, 27, 3.2, 4.8, K, 0)
        + dot(24.5, 25, 1, WHITE, 0) + dot(38.5, 25, 1, WHITE, 0)
        + shape("M19 36c7 2.500 17 2.500 24 0-1 10-6.500 14-12 14s-11-4-12-14z", "#8a1233")
        + shape("M27 45c1-4 4-5 6.500-4s5.500 3 4 6.500c-2.500 4-9 3-10.500-2.500z", "#f4738f", 1)
        + shape("M22.500 37.200l2.300 4.800 2.400-4zM39.500 37.200l-2.300 4.800-2.400-4z", WHITE, .8)
    )


def king_boo():
    return (
        ghost("#f4f1ff")
        + both(shape("M19 24l11 4.500c-1 6-9 6-11-4.500z", "#7b2fb3", 1))
        + shape("M18 36c9 3.500 19 3.500 28 0-1.500 10-7.500 14.500-14 14.500S19.500 46 18 36z", "#7b2fb3")
        + shape("M22 37.500l3 5 3-4 4 5 4-5 3 4 3-5c-6.500 1.500-13.500 1.500-20 0z", WHITE, .8)
        + shape("M18.500 18L16 3.500l9 7L32 2l7 8.500 9-7L45.500 18c-8-2.500-19-2.500-27 0z", GOLD)
        + oval(32, 12.5, 3, 3.8, RED, 1)
    )


def shy_guy():
    return (
        shape("M32 7c14 0 20 11 20 27 0 10 2 17 4.500 22-6.500 5-15.500 7-24.500 7S14 61 7.500 56"
              "C10 51 12 44 12 34 12 18 18 7 32 7z", "#d9282f")
        + oval(32, 31, 13.5, 15.5, WHITE)
        + both(oval(26.5, 26.5, 3, 4.6, "#16161a", 0))
        + oval(32, 39, 3.2, 4.2, "#16161a", 0)
        + shape("M11 50c13 5 29 5 42 0l1.500 5c-14 6-31 6-45 0z", "#2e2e36")
        + dot(32, 56, 3.6, WHITE, 1)
    )


def piranha_plant():
    green = "#34ad47"
    return (
        shape("M28.500 40h7v17h-7z", green)
        + both(shape("M29 53c-9 1-15-3-17-11 8-.500 15 3 17 11z", green))
        + shape("M20 54h24v9c-7 1.500-17 1.500-24 0z", "#1d8038")
        + oval(32, 25, 20, 19, RED)
        + both(dot(19, 16.5, 3.8, WHITE, 0)) + dot(32, 11.5, 3.2, WHITE, 0)
        + shape("M14 25c9-4 27-4 36 0-1.500 11-9 17-18 17s-16.500-6-18-17z", "#7c1128")
        + pen("M14 25c9-4 27-4 36 0", WHITE, 4.5)
        + "".join(shape(f"M{x} 26l3 7 3-7z", WHITE, .8) for x in (19, 29, 39))
        + shape("M24 40.500l3-6 3 7.500zM34 42l3-7.500 3 6z", WHITE, .8)
    )


def lakitu():
    yellow = "#ffd449"
    return (
        oval(32, 25, 14.5, 15, yellow)
        + pen("M29 10.500c0-4 3-6 6-5.500M33 10c2-3 5-3.500 7-2", K, 1.6)
        + both(dot(25.5, 22, 6.5, WHITE, 2.2) + oval(26.5, 22.5, 2, 3, K, 0))
        + pen("M31.500 21h1", K, 2)
        + pen("M26 33c3.500 3.500 8.500 3.500 12 0")
        + shape("M12 54c-7-1-8-11 0-12.500 0-7 9-9 13-4 4-4.500 10-4.500 14 0 4-5 13-3 13 4 8 1.500 7 11.500 0 12.500"
                "-1 7-10 8.500-14 4-4 5-9 5-13 0-4 4.500-12 3-13-4z", WHITE)
        + both(oval(26, 46, 1.6, 3, K, 0))
        + pen("M27 53c3 3 7 3 10 0")
    )


def kamek():
    blue, yellow = "#2f62c8", "#ffd449"
    return (
        body(blue) + pen("M25 49l7 9 7-9", WHITE, 2.4)
        + oval(32, 36, 13, 13, yellow)
        + both(shape("M20 31l-9 3 6 3-4 5 9-2z", WHITE, 1))
        + both(dot(26, 33, 6, "#e8f6ff", 1.8) + oval(27, 33.5, 1.7, 2.7, K, 0))
        + shape("M25 42.500c3-3.500 11-3.500 14 0-3 6-11 6-14 0z", "#f59f1f")
        + pen("M26.500 43.500h11", K, 1)
        + shape("M33 2c6 7 11 15 13.500 24h-29C20 17 25 9 33 2z", blue)
        + shape("M12 27c11-6 29-6 40 0l-2.500 4c-10-4.500-25-4.500-35 0z", blue)
        + dot(32, 17, 3, GOLD, 1)
    )


def chain_chomp():
    link = "".join(
        f'<ellipse cx="{x}" cy="{y}" rx="4.5" ry="3.2" fill="none" stroke="{c}" stroke-width="{w}"/>'
        for x, y in ((47, 17), (52, 14))
        for c, w in ((K, 4.4), ("#b9bfc9", 2)))
    return (
        link
        + dot(30, 36, 22.5, "#23232c")
        + oval(19, 22, 5, 3, "#5c5c70", 0)
        + both_chomp_eyes()
        + shape("M10 37c10 4 30 4 40 0-1.500 12-9 18.500-20 18.500S11.500 49 10 37z", "#c9203a")
        + shape("M12 38l3.500 7 4-5.500 4 7.500 4-6.500 4.500 7 4-7.500 4 6.500 3.500-7.500 3 5 2.500-6"
                "c-11 3.500-26 3.500-37 0z", WHITE, .8)
        + shape("M17 50.500l4-5 4 6.500 5-6 5 6 4-6.500 4 5c-7 6.500-19 6.500-26 0z", WHITE, .8)
    )


def both_chomp_eyes():
    return (oval(23, 26, 5.5, 7, WHITE, 1) + oval(37, 26, 5.5, 7, WHITE, 1)
            + oval(25, 27.5, 2, 3.2, K, 0) + oval(35, 27.5, 2, 3.2, K, 0))


def bob_omb():
    return (
        both(oval(22, 56, 8.5, 4.8, "#f6a31f"))
        + shape("M26 12.500h12v7H26z", "#8d93a0")
        + pen("M32 13c0-5 4-6.500 8-4.500", "#a87b3c", 3)
        + shape("M42.500 3.500l1.600 3.800 4-.600-2.700 3.100 2.700 3.100-4-.600-1.600 3.800-1.600-3.800-2.700-.700"
                " 2.500-2.500-.900-4.500 2.500 2.200z", GOLD, 1)
        + dot(32, 36.5, 19.5, "#222230")
        + oval(21.5, 27, 4.5, 2.8, "#5c5c74", 0)
        + both(oval(26.5, 35, 3, 7.2, WHITE, 0))
    )


def cheep_cheep():
    return (
        shape("M45 34l15-13-3.500 13.500L60 47z", WHITE)
        + shape("M22 20l10-12 11 12z", WHITE)
        + oval(31, 35, 19.5, 18, "#e93a2f")
        + shape("M14 43c6 8 22 13 34 2-3 6-9.500 8.500-17 8.500S17 50 14 43z", "#fff1d6", 1)
        + shape("M33 39c7-3 12 0 13 7-6 1-11-1-13-7z", WHITE)
        + dot(26, 28, 7.5, WHITE) + oval(23.5, 28.5, 2.8, 3.8, K, 0)
        + oval(13, 40, 7, 5.5, "#ffc62e")
        + pen("M7 40.500h11", K, 1.4)
    )


def blooper():
    return (
        shape("M22 42c-2 8-9 9-11 16 7 1.500 12-2 14-8l1 13 6-12 6 12 1-13c2 6 7 9.500 14 8"
              "-2-7-9-8-11-16z", WHITE)
        + shape("M32 4c4.500 6 10 10 20 16l-7 3.500c2.500 7 3 13 1 21-9 5.500-19 5.500-28 0"
                "-2-8-1.500-14 1-21L12 20C22 14 27.500 10 32 4z", WHITE)
        + shape("M19.500 31c4.500-5 20.500-5 25 0 0 9-7 11-12.500 5.500C26.500 42 19.500 40 19.500 31z",
                K, 0)
        + both(oval(26, 33, 3.4, 4, WHITE, 0) + oval(27, 33.5, 1.5, 2.2, K, 0))
    )


def thwomp():
    stone = "#8fa0b8"
    spikes = "".join(
        shape(d, "#c3cddb", 1.2) for d in (
            "M20 15l4-9 4 9z", "M36 15l4-9 4 9z", "M20 50l4 9 4-9z", "M36 50l4 9 4-9z",
            "M15 21l-9 4 9 4z", "M15 36l-9 4 9 4z", "M49 21l9 4-9 4z", "M49 36l9 4-9 4z"))
    return (
        spikes
        + '<rect x="13.5" y="13.5" width="37" height="38" rx="5" '
          f'fill="{stone}" stroke="{K}" stroke-width="1.6"/>'
        + pen("M17 17l5 4-2 4M47 47l-5-3 1-4", "#55647c", 1.3)
        + both(oval(24, 30, 4.3, 4.3, WHITE, 1) + dot(25, 31, 2, K, 0))
        + both(shape("M17.500 20.500l14 7v-4.500z", "#3f4b60", 1))
        + shape("M21 40c6-3 16-3 22 0v7c-6 2-16 2-22 0z", WHITE)
        + pen("M21 43.500h22M27 38.500v10M32 38v11M37 38.500v10", K, 1.2)
    )


def luma():
    return (
        dot(10, 22, 1.2, WHITE, 0) + dot(53, 16, 1.6, WHITE, 0) + dot(50, 52, 1, WHITE, 0)
        + shape("M32 6c3.500 0 6 8 9 13.500 7 1.500 16 2 16.500 6.500s-7 8.500-11 12.500c1 6.500 4.500 15 .500 17.500"
                "s-10-2.500-15-5c-5 2.500-11 7.500-15 5s-.500-11 .500-17.500c-4-4-11.500-8-11-12.500"
                "s9.500-5 16.500-6.500C26 14 28.500 6 32 6z", "#ffd93b")
        + both(oval(27, 31, 2.4, 5.6, K, 0) + dot(27.4, 28.4, .9, WHITE, 0))
        + pen("M29.500 40.500c1.500 1.800 3.500 1.800 5 0")
    )


# id: (name, background color, drawing). The id goes into saved files, so
# do not change one.
CHARACTERS = {
    "mario": ("Mario", "#cfe6ff", mario),
    "luigi": ("Luigi", "#d9f2d0", luigi),
    "peach": ("Princess Peach", "#ffd6e6", peach),
    "daisy": ("Princess Daisy", "#ffedb0", daisy),
    "rosalina": ("Rosalina", "#cfdcff", rosalina),
    "toad": ("Toad", "#ffe1c2", toad),
    "toadette": ("Toadette", "#e2d8ff", toadette),
    "yoshi": ("Yoshi", "#cfe6ff", yoshi),
    "birdo": ("Birdo", "#ffedb0", birdo),
    "donkeykong": ("Donkey Kong", "#ffe49a", donkey_kong),
    "diddykong": ("Diddy Kong", "#cdeedb", diddy_kong),
    "wario": ("Wario", "#e2d8ff", wario),
    "waluigi": ("Waluigi", "#ffedb0", waluigi),
    "bowser": ("Bowser", "#ffd5bd", bowser),
    "bowserjr": ("Bowser Jr.", "#cfe6ff", bowser_jr),
    "koopa": ("Koopa Troopa", "#bfe3ff", koopa),
    "drybones": ("Dry Bones", "#4a4f73", dry_bones),
    "goomba": ("Goomba", "#ffe9a8", goomba),
    "boo": ("Boo", "#39406b", boo),
    "kingboo": ("King Boo", "#2f2454", king_boo),
    "shyguy": ("Shy Guy", "#bfe3ff", shy_guy),
    "piranha": ("Piranha Plant", "#cdeedb", piranha_plant),
    "lakitu": ("Lakitu", "#8cc8ff", lakitu),
    "kamek": ("Kamek", "#ffe49a", kamek),
    "chainchomp": ("Chain Chomp", "#ffd5bd", chain_chomp),
    "bobomb": ("Bob-omb", "#ffd6de", bob_omb),
    "cheepcheep": ("Cheep Cheep", "#8fd3ff", cheep_cheep),
    "blooper": ("Blooper", "#58afe6", blooper),
    "thwomp": ("Thwomp", "#ffe9a8", thwomp),
    "luma": ("Luma", "#2f2454", luma),
}
