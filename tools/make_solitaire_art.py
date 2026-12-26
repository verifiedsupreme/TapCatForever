"""Solitaire art (2.0, UI_Solitaire.lua): 38 card backs (Lucky Paw is the Casino's card_back.tga, never redrawn),
the glow layers of the four showpiece backs, the table (sol_felt: the Casino's wood with a thin rail and no betting
arcs; sol_cloth: a grey cloth the chosen felt colour tints), an empty pile, the pick ring, a lock, the stock's
turn-over arrow and white suits for the Four Colour cards. Drawn in tools/make_casino_art.py's style (flat stickers,
thick INK outlines) as SVG, rendered by tools/render_svg.js and written as .tga.
A back is 128 x 256 like card_back.tga: the card is the top 128 x 180.
usage: python3 tools/make_solitaire_art.py [work_dir] [sheet.png]
   -> Art/casino/backs/<key>.tga, Art/casino/sol_*.tga (and a contact sheet of every back, if asked)
"""
import math, os, shutil, subprocess, sys, tempfile
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_art import write_tga
import make_casino_art as A
from make_casino_art import P, L, C, E, R, shine, star, paw_print, cat_face, crown, INK, FUR, CREAM, PINK, RED, RED2, GOLD, GOLD2, GREEN

CLIP_IN = '<clipPath id="ci"><rect x="14" y="14" width="100" height="152" rx="9"/></clipPath>'
CLIP_ALL = '<clipPath id="ca"><rect x="5" y="5" width="118" height="170" rx="14"/></clipPath>'


def g_in(body, op=1):
    return CLIP_IN + '<g clip-path="url(#ci)" opacity="%s">%s</g>' % (op, body)


def g_all(body, op=1):
    return CLIP_ALL + '<g clip-path="url(#ca)" opacity="%s">%s</g>' % (op, body)


def frame(bg, inner, line="#ffffff"):
    return R(5, 5, 118, 170, 14, bg, 6) + R(14, 14, 100, 152, 9, inner, 3, 1, stroke=line)


def border(line, op=.9):
    return R(14, 14, 100, 152, 9, "none", 3, op, stroke=line)


def outer():
    return R(5, 5, 118, 170, 14, "none", 6)


def scatter(fn, rows=5, cols=3, skip_mid=True):
    o = ""
    for row in range(rows):
        for col in range(cols):
            x, y = 34 + col * 30, 32 + row * 29
            if skip_mid and col == 1 and row in (1, 2, 3):
                continue
            o += fn(x, y)
    return o


def grid(fn, dx, dy, x0=14, y0=14, x1=114, y1=166, stagger=True):
    o = ""
    row = 0
    y = y0
    while y < y1 + dy:
        x = x0 + (dx / 2 if stagger and row % 2 else 0)
        while x < x1 + dx:
            o += fn(x, y)
            x += dx
        y += dy; row += 1
    return o


def medal(fill="#fff", ring=CREAM, r=27):
    return C(64, 90, r, ring, 5) + C(64, 90, r - 6, fill, 0, .35)


def txt(x, y, s, size, fill, stroke=INK, sw=3):
    return '<text x="%s" y="%s" text-anchor="middle" font-family="Arial Black,Arial" font-weight="900" font-size="%s" fill="%s" stroke="%s" stroke-width="%s" paint-order="stroke">%s</text>' % (x, y, size, fill, stroke, sw, s)


# ---------------------------------------------------------------- small motifs (centred on x, y)
def m_paw(col): return lambda x, y: paw_print(x, y, .16, col, None, 0)
def m_dot(col, rr=3.2): return lambda x, y: C(x, y, rr, col, 0)
def m_star(col, r1=6, r2=2.6): return lambda x, y: P(star(5, r1, r2, x, y), col, 0)
def m_heart(col): return lambda x, y: P("M %s %s C %s %s %s %s %s %s C %s %s %s %s %s %s Z" % (x, y + 5, x - 8, y - 1, x - 4, y - 8, x, y - 3, x + 4, y - 8, x + 8, y - 1, x, y + 5), col, 0)
def m_fish(col): return lambda x, y: E(x - 1, y, 6, 3.5, col, 0) + P("M %s %s L %s %s L %s %s Z" % (x + 4, y, x + 9, y - 4, x + 9, y + 4), col, 0)
def m_diamond(col): return lambda x, y: P("M %s %s L %s %s L %s %s L %s %s Z" % (x, y - 6, x + 5, y, x, y + 6, x - 5, y), col, 0)
def m_leaf(col): return lambda x, y: P("M %s %s Q %s %s %s %s Q %s %s %s %s Z" % (x - 6, y + 5, x - 6, y - 6, x + 6, y - 5, x + 6, y + 6, x - 6, y + 5), col, 0)
def m_moon(col): return lambda x, y: P("M %s %s A 6 6 0 1 0 %s %s A 4.5 4.5 0 1 1 %s %s Z" % (x + 2, y - 6, x + 2, y + 6, x + 2, y - 6), col, 0)
def m_yarn(col): return lambda x, y: C(x, y, 4.5, col, 0) + L("M %s %s Q %s %s %s %s" % (x - 3, y - 1, x, y - 4, x + 3, y), "#00000030", 1.2)


def gear_path(cx, cy, r, teeth=10, depth=.22):
    pts = []
    for k in range(teeth * 4):
        a = 2 * math.pi * k / (teeth * 4)
        rr = r if (k % 4) in (0, 1) else r * (1 - depth)
        pts.append("%.1f %.1f" % (cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    return "M " + " L ".join(pts) + " Z"


def stripes(col, op=.35, step=14, w=6, slope=90):
    o = ""
    for k in range(-12, 16):
        o += L("M %s 0 L %s 190" % (k * step, k * step + slope), col, w)
    return g_in(o, op)


# ---------------------------------------------------------------- emblems and scenes
def e_paw(fill, pad=PINK): return medal() + paw_print(64, 92, .42, fill, pad, 3)


def e_yarn():
    return medal() + C(64, 90, 18, "#ff7da8", 4) + L("M 50 82 Q 64 74 78 84", INK, 2.5) + L("M 48 92 Q 64 84 80 94", INK, 2.5) + \
        L("M 52 101 Q 64 95 76 102", INK, 2.5) + L("M 80 100 Q 92 110 86 120", "#ff7da8", 3)


def e_fishbone():
    return medal() + L("M 44 90 L 82 90", INK, 4) + "".join(L("M %s 80 L %s 100" % (x, x), INK, 3.5) for x in (52, 60, 68)) + \
        P("M 82 90 L 92 80 L 92 100 Z", "#dfe7f0", 4) + C(42, 90, 6, "#dfe7f0", 4)


def e_leaf():
    return medal() + P("M 64 110 Q 40 92 54 70 Q 64 78 64 70 Q 64 78 74 70 Q 88 92 64 110 Z", "#5cc46d", 4) + L("M 64 108 L 64 78", INK, 2.5)


def e_zzz():
    return medal() + cat_face(64, 98, .42, "#b7a6d9", PINK, "closed") + txt(82, 76, "z", 14, INK, INK, 0) + txt(90, 66, "z", 10, INK, INK, 0)


def e_cat(fur, inner=PINK):
    return medal() + cat_face(64, 94, .48, fur, inner)


def e_mask():
    return medal() + cat_face(64, 94, .48, "#8a8f9c") + P("M 40 88 Q 64 78 88 88 L 86 96 Q 64 90 42 96 Z", "#2b2433", 3)


def e_moon():
    return C(64, 90, 27, "#2c2b52", 5) + C(60, 90, 17, "#fff3c4", 4) + C(70, 84, 14, "#2c2b52", 0) + cat_face(76, 104, .2, "#3b3440")


def e_box():
    return medal() + P("M 44 92 L 84 92 L 84 114 L 44 114 Z", "#c99a62", 4) + cat_face(64, 88, .34, FUR) + P("M 40 92 L 88 92 L 84 86 L 44 86 Z", "#ddb27c", 3)


def e_crown(): return medal() + cat_face(64, 100, .42, "#ffd35c") + crown(64, 74, .55)


def e_cosmic():
    return C(64, 90, 27, "#1d1640", 5) + cat_face(64, 94, .44, "#6a5ad6", "#ff9fe0") + P(star(4, 6, 1.5, 46, 72), "#fff", 0) + P(star(4, 5, 1.3, 84, 110), "#fff", 0)


def e_tent():
    return medal() + P("M 40 110 L 64 70 L 88 110 Z", "#7a3aa8", 4) + P("M 52 110 L 64 70 L 64 110 Z", "#e05a9c", 0) + L("M 64 70 L 64 62", INK, 3) + P("M 64 62 L 74 66 L 64 70 Z", GOLD, 2.5)


# ---- goal backs: full scenes and patterns
def s_firstwin():
    # confetti on blue, a big ribboned rosette
    cols = ["#ffcf3f", "#ff7da8", "#7ef0c0", "#ffffff", "#ff9a4a"]
    conf = ""
    k = 0
    for y in range(18, 170, 13):
        for x in range(18, 116, 14):
            k += 1
            xx, yy = x + (k * 37 % 9) - 4, y + (k * 53 % 7) - 3
            conf += R(xx, yy, 5, 2.4, 1, cols[k % 5], 0) if k % 3 else C(xx, yy, 2, cols[k % 5], 0)
    o = frame("#2f6fb0", "#3f86cc", "#e0f2ff") + g_in(conf, .9) + border("#e0f2ff")
    o += P("M 50 104 L 40 142 L 52 136 L 58 148 L 64 110 Z", RED, 4) + P("M 78 104 L 88 142 L 76 136 L 70 148 L 64 110 Z", RED, 4)
    o += P(star(16, 30, 24, 64, 88), GOLD, 4) + C(64, 88, 18, "#fff6c9", 3.5) + P(star(5, 12, 5, 64, 89), GOLD2, 3)
    return o


def s_laser():
    # a dark room, the red dot, a tuxedo cat about to pounce on it
    o = frame("#2b2433", "#1e1a28", "#ff6b7a")
    trail = L("M 20 30 Q 74 8 62 48 T 92 72", "#ff3b4f", 2.2, .5)
    o += g_in(grid(m_dot("#3a3248", 1.6), 16, 16) + trail + C(92, 72, 12, "#ff3b4f", 0, .22) + C(92, 72, 6, "#ff3b4f", 0) + C(91, 71, 2.2, "#ffd0d6", 0))
    o += g_in(E(52, 160, 40, 26, "#3b3440", 5) + cat_face(50, 126, .5, "#3b3440", PINK) + E(50, 134, 10, 6, "#ffffff", 0) +
              '<g transform="rotate(-35 84 104)">%s</g>' % (E(84, 116, 7, 14, "#3b3440", 4) + paw_print(84, 102, .2, "#3b3440", PINK, 3)))
    return o + border("#ff6b7a")


def s_quick():
    # a stopwatch over speed lines
    o = frame("#2f7a6a", "#3e9583", "#dcfff4")
    lines = "".join(L("M %s %s L %s %s" % (16, y, 16 + ln, y), "#dcfff4", 3, .5) for y, ln in ((50, 30), (64, 44), (120, 40), (134, 26), (148, 36)))
    o += g_in(lines + grid(m_dot("#4ea896", 2), 18, 18), 1)
    o += C(70, 92, 30, "#fff", 5) + C(70, 92, 23, "none", 2, .4) + R(64, 54, 12, 9, 2, GOLD, 4) + R(62, 48, 16, 7, 3, GOLD2, 3.5)
    o += "".join(L("M %.1f %.1f L %.1f %.1f" % (70 + 19 * math.cos(a), 92 + 19 * math.sin(a), 70 + 23 * math.cos(a), 92 + 23 * math.sin(a)), INK, 2.5) for a in [k * math.pi / 6 for k in range(12)])
    o += L("M 70 92 L 70 74", INK, 3.5) + L("M 70 92 L 83 99", RED, 3) + C(70, 92, 3, INK, 0)
    return o + border("#dcfff4")


def s_lightning():
    # a storm sky, bolts across it
    o = frame("#3b3a7a", "#2b2a5e", "#fff6c9")
    clouds = E(30, 32, 30, 16, "#5a5a9a", 0) + E(84, 28, 34, 18, "#5a5a9a", 0) + E(60, 40, 30, 14, "#6a6aaa", 0)
    bolts = P("M 40 50 L 30 80 L 40 80 L 32 108 L 52 72 L 42 72 L 50 50 Z", "#fff6c9", 3) + P("M 96 60 L 86 86 L 96 86 L 90 106 L 106 80 L 96 80 L 102 60 Z", "#fff6c9", 3)
    o += g_in(clouds + bolts + E(64, 168, 70, 22, "#2a2850", 0), 1)
    o += C(66, 118, 25, "#ffcf3f", 5) + P("M 70 96 L 56 122 L 66 122 L 60 142 L 78 112 L 68 112 Z", "#fff", 3.5)
    return o + border("#fff6c9")


def s_nine():
    # nine little cat faces, one of them winking
    o = frame("#a83a5a", "#c45274", "#ffe0ea")
    furs = ["#f5a04a", "#3b3440", "#fff1d6", "#8a8f9c", "#f7e3c0", "#c9c3d6", "#e8873a", "#5a4a40", "#ffd35c"]
    faces = ""
    k = 0
    for row in range(3):
        for col in range(3):
            faces += cat_face(34 + col * 30, 46 + row * 46, .22, furs[k], PINK, "closed" if k == 4 else "open")
            k += 1
    o += g_in(grid(m_heart("#d8708e"), 20, 20) + faces)
    o += C(100, 152, 11, "#fff", 3.5) + txt(100, 158, "9", 15, GOLD, INK, 2.5)
    return o + border("#ffe0ea")


def s_three():
    # three fanned cards with a grey tabby peeking over
    o = frame("#5a7a2a", "#6f9338", "#eaffc9") + g_in(grid(m_paw("#86a84c"), 22, 22))
    for rot, col in ((-20, "#fffaf0"), (0, "#fffaf0"), (20, "#fffaf0")):
        o += '<g transform="rotate(%d 64 150)">%s</g>' % (rot, R(46, 82, 36, 52, 5, col, 3.5) + P(star(5, 7, 3, 64, 100), RED if rot == 0 else INK, 0))
    o += cat_face(64, 70, .4, "#a8a8a8")
    o += L("M 56 59 L 58 64", INK, 2.2) + L("M 64 57 L 64 63", INK, 2.2) + L("M 72 59 L 70 64", INK, 2.2)
    return o + border("#eaffc9")


def s_trophy():
    # a trophy on a pedestal between red curtains
    o = frame("#5a2a1a", "#6e3a28", "#ffe3b8")
    curtains = P("M 14 14 L 46 14 Q 40 80 18 120 L 14 166 Z", "#b0303a", 0) + P("M 114 14 L 82 14 Q 88 80 110 120 L 114 166 Z", "#b0303a", 0)
    folds = "".join(L("M %s 14 Q %s 80 %s 160" % (x, x + 4, x - 6), "#8a1f28", 2) for x in (22, 32, 96, 106))
    o += g_in(R(14, 14, 100, 152, 0, "#4a2418", 0) + curtains + folds + R(14, 140, 100, 26, 0, "#8a5634", 0))
    o += R(48, 120, 32, 20, 3, "#a8683d", 4) + P("M 46 62 L 82 62 L 79 90 Q 64 104 49 90 Z", GOLD, 4)
    o += L("M 46 68 Q 34 70 40 84 L 50 88", INK, 3.5) + L("M 82 68 Q 94 70 88 84 L 78 88", INK, 3.5)
    o += R(58, 100, 12, 8, 2, GOLD2, 3) + R(52, 108, 24, 8, 2, "#8a5634", 3) + paw_print(64, 78, .16, "#fff6c9", None, 0) + shine(54, 70, 3, 6, 10)
    return o + border("#ffe3b8")


def s_regular():
    # a wall of calendar pages, every day ticked
    o = frame("#c0445a", "#d85c72", "#ffe3e6")
    pages = ""
    for row in range(5):
        for col in range(3):
            x, y = 20 + col * 31, 20 + row * 29
            pages += R(x, y, 26, 24, 3, "#fff", 2.5) + R(x, y, 26, 7, 2, RED, 2.5) + L("M %s %s L %s %s L %s %s" % (x + 7, y + 15, x + 11, y + 19, x + 19, y + 10), "#2f9e6b", 2.5)
    o += g_in(pages)
    o += C(64, 90, 18, "#fff", 4) + txt(64, 97, "7", 20, RED, INK, 2.5)
    return o + border("#ffe3e6")


def s_tiger():
    # tiger stripes, full card, a fierce tiger face
    o = R(5, 5, 118, 170, 14, "#d0602a", 6)
    st = ""
    for k in range(9):
        y = 14 + k * 19
        st += P("M 5 %s Q 30 %s 52 %s Q 30 %s 5 %s Z" % (y, y + 4, y + 8, y + 10, y + 12), "#4a1a08", 0)
        st += P("M 123 %s Q 98 %s 76 %s Q 98 %s 123 %s Z" % (y + 6, y + 10, y + 14, y + 16, y + 18), "#4a1a08", 0)
    o += g_all(st)
    o += cat_face(64, 94, .6, "#ff9a3a", "#ffb8a0")
    o += L("M 48 66 L 54 76", INK, 3.5) + L("M 80 66 L 74 76", INK, 3.5) + L("M 64 62 L 64 74", INK, 3.5) + L("M 30 92 L 40 94", INK, 3) + L("M 98 92 L 88 94", INK, 3)
    return o + outer()


def s_lion():
    # the lion itself: a big friendly lion face with a mane, on Stormwind blue and gold
    o = frame("#1c3d8c", "#2a52a8", "#ffd35c") + g_in(grid(m_diamond("#3a62b8"), 20, 20))
    mane = ""
    for k in range(16):
        a = 2 * math.pi * k / 16
        mane += E(64 + 26 * math.cos(a), 92 + 28 * math.sin(a), 11, 14, "#c9781e", 4, 1, math.degrees(a) + 90)
    o += mane + C(64, 92, 26, "#c9781e", 0)
    o += E(64, 94, 22, 21, "#ffcf5c", 4)
    o += E(50, 74, 6, 6, "#ffcf5c", 4) + E(78, 74, 6, 6, "#ffcf5c", 4)
    o += E(64, 104, 11, 8, "#fff1d6", 0) + C(56, 90, 3, INK, 0) + C(72, 90, 3, INK, 0) + C(57, 89, 1, "#fff", 0) + C(73, 89, 1, "#fff", 0)
    o += P("M 60 98 L 68 98 L 64 103 Z", INK, 2) + L("M 59 107 Q 64 111 69 107", INK, 2.5)
    return o + border("#ffd35c")


def s_wolf():
    # a grey wolf in front of a red moon over the Orgrimmar hills
    o = frame("#7a1414", "#962222", "#ffb27a")
    o += g_in(C(64, 62, 40, "#ffb27a", 0, .85) + P("M 14 150 Q 40 124 64 138 Q 90 120 114 136 L 114 166 L 14 166 Z", "#4a0c0c", 0))
    o += P("M 40 84 L 42 46 L 60 70 Z", "#6a6a78", 4) + P("M 88 84 L 86 46 L 68 70 Z", "#6a6a78", 4)
    o += P("M 44 78 L 45 56 L 55 70 Z", "#d88a8a", 0) + P("M 84 78 L 83 56 L 73 70 Z", "#d88a8a", 0)
    o += P("M 36 84 Q 38 64 64 64 Q 90 64 92 84 L 96 98 L 84 104 Q 76 128 64 130 Q 52 128 44 104 L 32 98 Z", "#6a6a78", 4)
    o += P("M 52 100 Q 64 92 76 100 L 72 120 Q 64 128 56 120 Z", "#e2e2ea", 3)
    o += E(64, 118, 6, 4, INK, 0) + L("M 64 122 L 64 126", INK, 2)
    for sx in (-1, 1):
        o += P("M %s 88 Q %s 82 %s 88 Q %s 92 %s 88 Z" % (64 + sx * 18, 64 + sx * 12, 64 + sx * 6, 64 + sx * 12, 64 + sx * 18), "#ffcf3f", 2.5)
        o += C(64 + sx * 12, 88, 1.8, INK, 0) + L("M %s 80 L %s 83" % (64 + sx * 20, 64 + sx * 6), INK, 3)
    return o + border("#ffb27a")


def s_bootybay():
    # a treasure chest of coins on a pier over the water
    o = frame("#2f6e4a", "#3f8a5e", "#ffe08a")
    sea = R(14, 120, 100, 46, 0, "#2a7ab0", 0) + "".join(L("M %s %s q 6 -4 12 0 t 12 0" % (x, y), "#8fd0ff", 2, .7) for x, y in ((20, 132), (60, 140), (34, 152), (80, 156), (90, 128)))
    o += g_in(R(14, 14, 100, 106, 0, "#7ac8e8", 0) + C(96, 34, 9, "#fff3a0", 0) + sea + R(14, 112, 100, 10, 0, "#8a5634", 0))
    o += R(36, 80, 56, 34, 4, "#a8683d", 4) + P("M 36 80 Q 64 54 92 80 Z", "#c48048", 4) + R(60, 84, 8, 10, 2, GOLD, 3)
    o += E(50, 76, 7, 3, GOLD, 3) + E(64, 70, 7, 3, GOLD, 3) + E(78, 76, 7, 3, GOLD, 3) + E(58, 64, 6, 3, GOLD, 3)
    o += C(28, 100, 6, GOLD, 3.5) + C(100, 104, 5, GOLD, 3.5)
    return o + border("#ffe08a")


def s_murloc():
    # under the sea: bubbles, seaweed and a cheerful murloc
    o = frame("#1f6e7a", "#2a8a98", "#d9fff8")
    weed = "".join(P("M %s 166 Q %s 130 %s 110 Q %s 130 %s 166 Z" % (x, x - 8, x + 2, x + 8, x + 6), "#3fa860", 0) for x in (20, 34, 96, 108))
    bub = "".join(C(x, y, r, "none", 0) + '<circle cx="%s" cy="%s" r="%s" fill="none" stroke="#d9fff8" stroke-width="1.6" opacity=".8"/>' % (x, y, r) for x, y, r in ((24, 40, 4), (30, 28, 2.5), (100, 50, 5), (94, 34, 3), (106, 24, 2)))
    o += g_in(weed + bub + R(14, 150, 100, 16, 0, "#e8d8a0", 0))
    o += E(64, 104, 26, 22, "#4fb3a8", 4) + P("M 40 96 L 30 72 L 50 88 Z", "#ff9a4a", 3.5) + P("M 88 96 L 98 72 L 78 88 Z", "#ff9a4a", 3.5)
    o += C(54, 96, 7, "#fff", 3) + C(74, 96, 7, "#fff", 3) + C(55, 97, 3, INK, 0) + C(75, 97, 3, INK, 0)
    o += P("M 50 110 Q 64 124 78 110 Z", "#c0445a", 3) + P("M 56 110 L 58 114 L 60 110 M 68 110 L 70 114 L 72 110", "#fff", 1.5)
    return o + border("#d9fff8")


def s_hearth():
    # the hearthstone glowing by a fireplace
    o = frame("#4a5a7a", "#5d6e90", "#cfe9ff")
    bricks = ""
    for row in range(8):
        for col in range(6):
            x = 14 + col * 20 - (10 if row % 2 else 0)
            bricks += R(x, 14 + row * 12, 19, 11, 1, "#6a5a5a", 0)
    o += g_in(R(14, 14, 100, 152, 0, "#5a4a4a", 0) + bricks + R(30, 110, 68, 56, 6, "#2a1a18", 0) + P("M 50 166 Q 46 140 58 130 Q 60 144 66 140 Q 64 124 74 118 Q 80 140 84 166 Z", "#ff8a2a", 0) + R(14, 104, 100, 8, 0, "#8a6a5a", 0))
    o += E(64, 72, 22, 24, "#9aa2ae", 4) + E(64, 72, 14, 16, "#5ec8f0", 3) + P(star(4, 8, 2, 64, 72), "#fff", 0) + shine(56, 62, 4, 2.5)
    return o + border("#cfe9ff")


def s_gears():
    # interlocking gears, full card
    o = frame("#5a5f6c", "#6a6f7c", "#e6ecf5")
    o += g_in(P(gear_path(30, 40, 24), "#8a8f9c", 3.5) + C(30, 40, 7, "#4a4f5a", 3) + P(gear_path(86, 62, 30, 12), "#a8adb8", 3.5) + C(86, 62, 9, "#4a4f5a", 3) +
              P(gear_path(40, 132, 30, 12), "#a8adb8", 3.5) + C(40, 132, 9, "#4a4f5a", 3) + P(gear_path(98, 146, 20, 9), "#8a8f9c", 3.5) + C(98, 146, 6, "#4a4f5a", 3))
    o += C(64, 94, 16, "#ffcf3f", 4) + P(gear_path(64, 94, 11, 8, .3), GOLD2, 2.5) + C(64, 94, 3.5, INK, 0)
    return o + border("#e6ecf5")


def s_elune():
    # the full moon over Moonglade, an owl on a branch
    o = frame("#262a66", "#1e2258", "#c8d2ff")
    stars = "".join(P(star(4, 3, .9, x, y), "#fff", 0) for x, y in ((24, 26), (100, 30), (40, 60), (108, 76), (22, 96), (90, 112)))
    o += g_in(stars + C(64, 62, 30, "#e6ecff", 0, .25) + C(64, 62, 24, "#eef2ff", 4) + C(56, 56, 4, "#c8d2f2", 0) + C(72, 68, 3, "#c8d2f2", 0) + C(66, 50, 2, "#c8d2f2", 0) +
              P("M 14 140 Q 50 128 114 136 L 114 142 Q 60 136 14 148 Z", "#4a3a2a", 3) + E(64, 166, 70, 16, "#14183e", 0))
    owl = E(64, 116, 16, 20, "#8a6a4a", 4) + P("M 50 102 L 52 92 L 58 100 Z", "#8a6a4a", 3) + P("M 78 102 L 76 92 L 70 100 Z", "#8a6a4a", 3)
    owl += C(57, 108, 6, "#fff3c4", 3) + C(71, 108, 6, "#fff3c4", 3) + C(57, 108, 2.6, INK, 0) + C(71, 108, 2.6, INK, 0) + P("M 61 114 L 67 114 L 64 119 Z", GOLD, 2) + E(64, 126, 9, 7, "#c8a880", 0)
    return o + owl + border("#c8d2ff")


def s_molten():
    # a river of lava, embers rising, the Firelord's flame
    o = frame("#3a1410", "#2a0e0a", "#ffb04a")
    lava = P("M 14 120 Q 40 108 64 122 Q 90 136 114 118 L 114 166 L 14 166 Z", "#ff5a1a", 0) + P("M 14 136 Q 44 124 64 138 Q 88 150 114 134 L 114 166 L 14 166 Z", "#ffb02a", 0)
    rocks = P("M 14 14 L 40 14 L 30 40 Z", "#1e0a08", 0) + P("M 114 14 L 84 14 L 100 46 Z", "#1e0a08", 0)
    embers = "".join(C(x, y, r, "#ffb04a", 0, .85) for x, y, r in ((24, 90, 2), (40, 70, 1.5), (96, 84, 2), (104, 60, 1.5), (30, 50, 1.2), (88, 40, 1.5)))
    o += g_in(rocks + lava + embers)
    o += P("M 64 116 Q 38 104 48 80 Q 54 94 60 88 Q 52 68 68 54 Q 70 74 82 80 Q 92 104 64 116 Z", "#ff7a2a", 4) + P("M 64 108 Q 54 100 60 88 Q 66 98 70 94 Q 74 104 64 108 Z", "#ffd35c", 0)
    return o + border("#ffb04a")


def s_onyxia():
    # black dragon scales, a burning eye
    o = frame("#2b2433", "#3d3448", "#9a8aa8")
    sc = ""
    for row in range(12):
        for col in range(6):
            x = 14 + col * 20 + (10 if row % 2 else 0)
            y = 14 + row * 14
            sc += P("M %s %s Q %s %s %s %s Q %s %s %s %s Z" % (x - 10, y, x, y + 16, x + 10, y, x, y + 6, x - 10, y), "#4a3f58", 1.5)
    o += g_in(sc)
    o += P("M 34 92 Q 64 62 94 92 Q 64 122 34 92 Z", "#ffb02a", 4) + C(64, 92, 12, "#ff6a1a", 0) + E(64, 92, 3, 12, INK, 0) + shine(56, 86, 3, 2)
    return o + border("#9a8aa8")


def s_frost():
    # frost crystals on deep blue, a frost wyrm's skull in the ice
    o = frame("#1c3550", "#284a6e", "#cfe6ff")
    def flake(x, y, s):
        out = ""
        for k in range(3):
            a = k * math.pi / 3
            out += L("M %.1f %.1f L %.1f %.1f" % (x - s * math.cos(a), y - s * math.sin(a), x + s * math.cos(a), y + s * math.sin(a)), "#cfe6ff", 1.8, .8)
        return out
    o += g_in("".join(flake(x, y, s) for x, y, s in ((26, 30, 8), (98, 34, 6), (24, 140, 7), (104, 150, 9), (30, 86, 5), (100, 96, 5), (64, 22, 4), (64, 160, 4))))
    o += P("M 40 80 Q 40 56 64 56 Q 88 56 88 80 L 84 100 L 76 98 L 72 112 L 56 112 L 52 98 L 44 100 Z", "#e6f2ff", 4)
    o += E(54, 80, 6, 7, "#5ec8f0", 0) + E(74, 80, 6, 7, "#5ec8f0", 0) + P("M 61 92 L 67 92 L 64 97 Z", INK, 0)
    o += P("M 44 66 L 30 50 L 40 70 Z", "#e6f2ff", 3) + P("M 84 66 L 98 50 L 88 70 Z", "#e6f2ff", 3)
    return o + border("#cfe6ff")


def s_thunderfury():
    # a sword in a gust of wind and lightning
    o = frame("#2b3f74", "#22325e", "#8fe3ff")
    wind = "".join(L("M %s %s q 20 -10 40 0 t 40 0" % (x, y), "#8fe3ff", 2.5, .55) for x, y in ((6, 40), (26, 64), (0, 120), (36, 146)))
    o += g_in(wind + P("M 96 22 L 84 48 L 92 48 L 82 72 L 104 42 L 94 42 Z", "#fff6c9", 2.5, .9))
    o += '<g transform="rotate(30 64 92)">%s</g>' % (P("M 60 40 L 68 40 L 70 116 L 64 124 L 58 116 Z", "#e9f6ff", 3.5) + L("M 64 46 L 64 114", "#8fe3ff", 2) +
                                                      P("M 44 116 L 84 116 L 80 124 L 48 124 Z", GOLD, 3.5) + R(60, 124, 8, 22, 2, "#3a5aa8", 3) + C(64, 150, 5, GOLD, 3))
    return o + border("#8fe3ff")


def s_ashbringer():
    o = frame("#e6ddc4", "#f2ead6", "#c9a24a") + g_in(grid(m_star("#e2d2a6"), 22, 22))
    o += C(64, 92, 36, "#fff6c9", 0, .7) + C(64, 92, 26, "#fffbe6", 0, .9)
    o += P("M 60 34 L 68 34 L 70 112 L 64 120 L 58 112 Z", "#f6f8ff", 3.5) + L("M 64 40 L 64 110", "#d8c070", 2)
    o += P("M 40 108 Q 64 100 88 108 L 84 118 Q 64 112 44 118 Z", GOLD, 3.5) + C(64, 112, 4, "#ff5a5a", 2) + R(60, 118, 8, 22, 2, "#8a5634", 3) + C(64, 144, 5, GOLD, 3)
    return o + border("#c9a24a")


def s_scarab():
    # desert dunes under a gold sky, the scarab gong
    o = frame("#c9a24a", "#ddb85e", "#6a4a10")
    o += g_in(R(14, 14, 100, 80, 0, "#f2c86a", 0) + C(90, 36, 10, "#fff3c4", 0) + P("M 14 120 Q 50 96 80 116 Q 100 104 114 110 L 114 166 L 14 166 Z", "#d8a040", 0) +
              P("M 14 140 Q 40 126 70 140 Q 96 128 114 136 L 114 166 L 14 166 Z", "#b88030", 0))
    o += C(64, 84, 26, "#e0b040", 4) + C(64, 84, 20, "none", 2, .5)
    o += E(64, 86, 10, 13, "#2f8c8c", 3.5) + L("M 64 74 L 64 98", INK, 2) + C(64, 71, 5, "#2f8c8c", 3) + L("M 54 80 L 46 76 M 74 80 L 82 76 M 54 92 L 46 96 M 74 92 L 82 96", INK, 2.5)
    return o + border("#6a4a10")


def s_emerald():
    # a cat asleep on a cloud in the Emerald Dream, green mist swirling
    o = frame("#14402a", "#1f5a3a", "#7ef0a0")
    mist = "".join(L("M %s %s q 14 -12 28 0 t 28 0 t 28 0" % (x, y), "#7ef0a0", 3, .35) for x, y in ((8, 36), (0, 64), (14, 140), (4, 160)))
    o += g_in(mist + C(64, 92, 40, "#2a8a50", 0, .5) + P(star(4, 4, 1, 24, 24), "#d8ffe4", 0) + P(star(4, 3, 1, 104, 40), "#d8ffe4", 0) + P(star(4, 3.5, 1, 100, 150), "#d8ffe4", 0))
    o += E(64, 118, 34, 12, "#c8f8d8", 4) + E(50, 112, 14, 9, "#c8f8d8", 0) + E(78, 112, 14, 9, "#c8f8d8", 0)
    o += cat_face(64, 94, .4, "#9adfb0", PINK, "closed") + txt(88, 72, "z", 12, "#d8ffe4", INK, 2)
    return o + border("#7ef0a0")


# ---- the showpieces' glow layers (drawn with ADD over the back; UI_Solitaire.lua moves or pulses them)
def fx_drift():
    # a starfield that tiles left to right: Cosmic Cat scrolls it slowly
    o = ""
    pts = ((12, 30, 2.4), (40, 18, 1.4), (70, 40, 2), (100, 24, 1.6), (24, 70, 1.4), (60, 82, 1.2), (110, 64, 2.2), (14, 120, 1.8),
           (48, 132, 2.4), (86, 118, 1.4), (118, 150, 1.6), (34, 164, 1.2), (80, 160, 2), (96, 96, 1.2))
    for x, y, r in pts:
        for dx in (0, 128):
            o += C(x + dx - 128, y, r * 2.4, "#6a5aff", 0, .25) + C(x + dx - 128, y, r, "#ffffff", 0)
            o += C(x + dx, y, r * 2.4, "#6a5aff", 0, .25) + C(x + dx, y, r, "#ffffff", 0)
    return '<rect x="0" y="0" width="128" height="180" fill="#000"/>' + o


def fx_shine():
    # a soft diagonal band of light: Golden Tabby sweeps it across
    return ('<defs><linearGradient id="sh" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#000"/><stop offset=".42" stop-color="#000"/>'
            '<stop offset=".5" stop-color="#fff6c0"/><stop offset=".58" stop-color="#000"/><stop offset="1" stop-color="#000"/></linearGradient></defs>'
            '<rect x="0" y="0" width="128" height="180" fill="url(#sh)" transform="skewX(-20)"/>')


def fx_glow(col):
    return ('<defs><radialGradient id="gl"><stop offset="0" stop-color="%s"/><stop offset=".6" stop-color="%s" stop-opacity=".35"/>'
            '<stop offset="1" stop-color="#000"/></radialGradient></defs><rect x="0" y="0" width="128" height="180" fill="#000"/>'
            '<circle cx="64" cy="90" r="62" fill="url(#gl)"/>' % (col, col))


# ---------------------------------------------------------------- the list (keys match SolitaireBacks.lua)
def plain(bg, inner, line, motif, emblem, extra=None, motif_all=False):
    def f():
        o = frame(bg, inner, line)
        if extra:
            o += extra()
        o += g_in(grid(motif, 26, 26) if motif_all else scatter(motif))
        return o + border(line) + emblem()
    return f


BACKS = {
    "baize": plain("#2f9e6b", "#43b783", "#d8ffe9", m_paw("#d8ffe9"), lambda: e_paw("#fff1d6")),
    "yarn": plain("#e86a9a", "#f58bb3", "#ffe0ec", m_yarn("#ffd0e2"), e_yarn, motif_all=True),
    "fishbone": plain("#4b8fd1", "#69a8e3", "#e0f0ff", m_fish("#e0f0ff"), e_fishbone),
    "catnip": plain("#3f9c4a", "#5cb867", "#e3ffd9", m_leaf("#e3ffd9"), e_leaf, motif_all=True),
    "sleepy": plain("#6d5bb0", "#8675cc", "#ece4ff", m_star("#ece4ff"), e_zzz),
    "tabby": plain("#e8873a", "#f29d55", "#fff0da", lambda x, y: "", lambda: e_cat(FUR), extra=lambda: stripes("#c4601e", .55, 16, 7)),
    "calico": plain("#fff1d6", "#fff6e6", "#e8873a", lambda x, y: "", lambda: e_cat("#fff1d6"),
                    extra=lambda: g_in("".join(E(x, y, rx, ry, col, 0, .9) for x, y, rx, ry, col in ((30, 40, 26, 20, "#e8873a"), (96, 70, 24, 30, "#3b2a30"), (40, 140, 30, 22, "#3b2a30"), (100, 150, 22, 18, "#e8873a"))))),
    "tuxedo": plain("#2b2433", "#3d3448", "#ffffff", m_dot("#ffffff", 2.2), lambda: e_cat("#3b3440", PINK)),
    "tent": plain("#3a1f5a", "#4f2a78", "#ffcf3f", m_star("#ffcf3f"), e_tent, extra=lambda: stripes("#6a3a98", .5, 20, 9, 0)),
    "siamese": plain("#d9c6a6", "#e6d7bd", "#6b4a3a", m_paw("#6b4a3a"), lambda: e_cat("#efe3cc")),
    "burglar": plain("#454a58", "#5a6070", "#c8cdda", m_diamond("#c8cdda"), e_mask),
    "moonlit": plain("#232650", "#2f3366", "#fff3c4", m_star("#fff3c4"), e_moon),
    "box": plain("#b88a56", "#c99a62", "#f5dfba", lambda x, y: "", e_box, extra=lambda: stripes("#a8784a", .35, 22, 3)),
    "golden": plain(GOLD2, GOLD, "#fff6c9", m_star("#fff6c9"), e_crown),
    "cosmic": plain("#1d1640", "#2a2160", "#b7a6ff", m_star("#b7a6ff", 4, 1.6), e_cosmic, motif_all=True),
    "firstwin": s_firstwin,
    "laser": s_laser,
    "quick": s_quick,
    "lightning": s_lightning,
    "ninelives": s_nine,
    "threecard": s_three,
    "hallofpaws": s_trophy,
    "regular": s_regular,
    "bloodfang": s_tiger,
    "lion": s_lion,
    "wolf": s_wolf,
    "bootybay": s_bootybay,
    "mrgl": s_murloc,
    "hearth": s_hearth,
    "gears": s_gears,
    "elune": s_elune,
    "molten": s_molten,
    "onyxia": s_onyxia,
    "frostwyrm": s_frost,
    "thunderfury": s_thunderfury,
    "ashbringer": s_ashbringer,
    "scarab": s_scarab,
    "emerald": s_emerald,
}
FX = {"cosmic_fx": fx_drift, "golden_fx": fx_shine, "elune_fx": lambda: fx_glow("#b8c8ff"), "emerald_fx": lambda: fx_glow("#6af09a")}


# ---------------------------------------------------------------- the table and small pieces
def sol_felt():
    """the Casino's wooden table with a thin rail and no betting arcs (the cloth goes on top, tinted)"""
    o = R(0, 0, 1024, 512, 0, "#4a2d22", 0)
    o += R(8, 8, 1008, 496, 46, "#8a5634", 6)
    o += R(18, 18, 988, 476, 38, "#a8683d", 0, .5)
    o += R(26, 26, 972, 460, 32, "#1d5a3c", 5)
    return o


def sol_cloth():
    """grey cloth for the felt area: near white, so a tint gives its colour; paw prints very faint"""
    o = R(26, 26, 972, 460, 32, "#e8e8e8", 0)
    o += R(36, 36, 952, 440, 26, "none", 3, .45, stroke="#ffffff")
    for x, y, r in ((90, 90, -20), (934, 90, 20), (90, 422, 15), (934, 422, -15), (512, 470, 0)):
        o += '<g transform="rotate(%d %d %d)" opacity=".16">%s</g>' % (r, x, y, paw_print(x, y, 0.42, "#ffffff", None, 0))
    o += '<defs><radialGradient id="vg" cx=".5" cy=".45" r=".7"><stop offset=".6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".22"/></radialGradient></defs>'
    o += R(26, 26, 972, 460, 32, "url(#vg)", 0)
    return o


def sol_slot():
    """an empty pile: a card-shaped outline"""
    return R(7, 7, 114, 166, 13, "#ffffff", 0, .10) + '<rect x="9" y="9" width="110" height="162" rx="12" fill="none" stroke="#ffffff" stroke-width="5" stroke-dasharray="14 8" opacity=".55"/>'


def sol_ring():
    """the pick, drop and hint ring: a soft white outline a little bigger than the card (tinted in the game)"""
    return ('<defs><filter id="b"><feGaussianBlur stdDeviation="3"/></filter></defs>'
            '<rect x="7" y="7" width="114" height="166" rx="15" fill="none" stroke="#ffffff" stroke-width="9" filter="url(#b)" opacity=".9"/>'
            '<rect x="7" y="7" width="114" height="166" rx="15" fill="none" stroke="#ffffff" stroke-width="4"/>')


def sol_lock():
    return R(14, 28, 36, 28, 6, GOLD, 4) + L("M 22 28 L 22 20 Q 22 8 32 8 Q 42 8 42 20 L 42 28", INK, 5) + L("M 22 28 L 22 20 Q 22 8 32 8 Q 42 8 42 20 L 42 28", "#c8cdda", 2.5) + C(32, 40, 4, INK, 0) + R(30, 40, 4, 9, 1, INK, 0)


def sol_recycle():
    """the empty stock: click to turn the waste over"""
    return ('<path d="M 32 10 A 22 22 0 1 1 11 38" fill="none" stroke="#ffffff" stroke-width="7" stroke-linecap="round" opacity=".8"/>'
            '<path d="M 4 28 L 12 44 L 24 30 Z" fill="#ffffff" opacity=".8"/>')


def white_suit(fn):
    """the Casino's suit, filled white (Four Colour tints it); the outline stays dark"""
    return lambda: fn().replace('fill="#ef4a5d"', 'fill="#f4f4f4"').replace('fill="#3a3550"', 'fill="#f4f4f4"')


GROUPS = [
    (128, 256, "backs", BACKS),
    (128, 256, "backs", FX),
    (1024, 512, "", {"sol_felt": sol_felt, "sol_cloth": sol_cloth}),
    (128, 256, "", {"sol_slot": sol_slot, "sol_ring": sol_ring}),
    (64, 64, "", {"sol_lock": sol_lock, "sol_recycle": sol_recycle, "sol_suit_hearts": white_suit(A.suit_heart), "sol_suit_diamonds": white_suit(A.suit_diamond),
                  "sol_suit_spades": white_suit(A.suit_spade), "sol_suit_clubs": white_suit(A.suit_club)}),
]


def sheet(out_png, art):
    from PIL import ImageDraw, ImageFont
    names = ["luckypaw"] + list(BACKS)
    cols = 10
    rows = (len(names) + cols - 1) // cols
    sh = Image.new("RGB", (cols * 136 + 8, rows * 196 + 8), (40, 28, 36))
    dr = ImageDraw.Draw(sh)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 10)
    except OSError:
        font = None
    for i, n in enumerate(names):
        p = os.path.join(art, "card_back.tga" if n == "luckypaw" else os.path.join("backs", n + ".tga"))
        im = Image.open(p).convert("RGBA").crop((0, 0, 128, 180))
        x, y = 8 + (i % cols) * 136, 8 + (i // cols) * 196
        sh.paste(im, (x, y), im)
        dr.text((x + 64, y + 184), n, fill=(255, 215, 90), anchor="mt", font=font)
    sh.save(out_png)


def main():
    work = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
    art = os.path.join(os.path.dirname(HERE), "Art", "casino")
    n = 0
    for gi, (w, h, sub, items) in enumerate(GROUPS):
        d = os.path.join(work, "s%d" % gi)
        shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
        out = os.path.join(art, sub) if sub else art
        os.makedirs(out, exist_ok=True)
        for name, fn in items.items():
            open(os.path.join(d, name + ".svg"), "w").write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d">%s</svg>' % (w, h, fn()))
        subprocess.check_call(["node", os.path.join(HERE, "render_svg.js"), d, str(w), str(h)])
        for name in items:
            write_tga(Image.open(os.path.join(d, name + ".png")).convert("RGBA"), os.path.join(out, name + ".tga"))
            n += 1
    print("solitaire art:", n, "files")
    if len(sys.argv) > 2:
        sheet(sys.argv[2], art)


if __name__ == "__main__":
    main()
