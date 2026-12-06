"""Rush Hour at the Lion's Pride art (UI_Kitchen.lua, UI_KitchenHub.lua, Kitchen.lua): the kitchen
backdrop (the Lion's Pride Inn's kitchen in Goldshire: plaster and timber walls, the ticket rail, the
iron range, the pass window), the kitchen's look (a checkered floor, a copper pan wall, string
lanterns, the Golden Ladle on the wall, a Stormwind chandelier and a gilded lion), the stove pieces
(a pot, a burner ring and its flame, two fire frames, the grill), the ticket, the larder shelf and its
crate, a plate, the cooking ring's dot, the customers' faces (8 walk-ins and the 12 regulars, 16 across) and icons (Kitchen
Star, Toque, the service bell, a medal, a regular's heart, a grill mark).
Also four cosmetics drawn in the cosmetics canvas of tools/vector_items.py: the Lion's Pride Apron
(chest), the Flaming Skillet (held in the off hand), the Golden Ladle (a weapon in the main hand) and
the Pinch of Spice tap effect.
Same flat sticker style with thick dark outlines (INK) as the Casino, the mini-game kit and the cat.
Drawn as SVG, rendered by tools/render_svg.js (headless Chromium) and written as .tga by PIL.
usage: python3 tools/make_kitchen_art.py [work_dir]
  -> Art/kitchen/<name>.tga, Art/v/k_kitchen_*_f.tga, Art/v/t_kitchen_spice.tga, Art/kitchen_*.tga
     (the old pixel cat's fallback) and KitchenArt.lua (the cosmetics' drawing data)
"""
import math, os, random, shutil, subprocess, sys, tempfile
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from make_art import write_tga
from make_casino_art import P, L, C, E, R, shine, star, cat_face, INK, GOLD, GOLD2
import vector_items as V
import setlib

FW, FH = 640, 456   # the kitchen field in game units (the backdrop is drawn in the top left of 1024 x 512)
WOOD, WOOD2, WOOD3 = "#b97a45", "#d39558", "#8a5634"
PLASTER, PLASTER2 = "#f1dfbd", "#e4cc9f"
IRON, IRON2, IRON3 = "#4a4c55", "#686b77", "#2f3037"
COPPER, COPPER2 = "#d9824a", "#f2a66d"
CREAM = "#fff4dc"


def grad(gid, stops, kind="linear", **kw):
    s = "".join('<stop offset="%s" stop-color="%s" stop-opacity="%s"/>' % (st + ("1",) if len(st) == 2 else st) for st in stops)
    attrs = " ".join('%s="%s"' % (k, v) for k, v in kw.items())
    tag = "linearGradient" if kind == "linear" else "radialGradient"
    return '<defs><%s id="%s" %s>%s</%s></defs>' % (tag, gid, attrs, s, tag)


# ---------------------------------------------------------------- the backdrop (640 x 456 in a 1024 x 512 canvas)
def backdrop():
    rng = random.Random(7)
    o = grad("wall", [("0", "#f6e6c6"), ("1", "#e2c796")], x1="0", y1="0", x2="0", y2="1")
    o += grad("warm", [("0", "#ffd98a", ".55"), ("1", "#ffd98a", "0")], kind="radial", cx=".5", cy=".5", r=".5")
    o += grad("hood", [("0", "#7a4a2c"), ("1", "#5b3520")], x1="0", y1="0", x2="0", y2="1")
    o += grad("floorg", [("0", "#8a5a36"), ("1", "#6b4428")], x1="0", y1="0", x2="0", y2="1")
    o += '<rect x="0" y="0" width="1024" height="512" fill="#2a1a12"/>'
    # plaster wall with timber beams (Goldshire's half-timbered inn)
    o += '<rect x="0" y="0" width="%d" height="%d" fill="url(#wall)"/>' % (FW, FH)
    for _ in range(40):
        x, y = rng.uniform(0, FW), rng.uniform(150, 340)
        o += E(round(x, 1), round(y, 1), rng.uniform(6, 18), rng.uniform(3, 7), PLASTER2, 0, .5)
    for x in (0, 212, 428, 636):
        o += R(x - 8, 0, 16, 360, 2, WOOD3, 4)
    o += R(-4, 140, FW + 8, 14, 2, WOOD3, 4)
    for x in (100, 320, 540):
        o += L("M %d 154 L %d 190" % (x - 40, x), WOOD3, 10) + L("M %d 154 L %d 190" % (x + 40, x), WOOD3, 10)
    # a warm window glow behind the rail (evening in Goldshire)
    o += E(320, 70, 300, 90, "url(#warm)", 0)
    # the ticket rail: a dark plank with a brass bar along the top
    o += R(-6, 0, FW + 12, 150, 0, "#5b3a24", 0, .9)
    for x in range(0, FW, 64):
        o += L("M %d 0 L %d 150" % (x, x), "#4a2e1c", 3, .6)
    o += R(-6, 2, FW + 12, 12, 4, "#e0a21b", 4) + L("M 0 6 L %d 6" % FW, "#fff1b0", 3, .7)
    o += R(-6, 142, FW + 12, 10, 3, WOOD3, 4)
    # a hanging copper hood over the range
    o += P("M 20 196 L 620 196 L 600 176 L 40 176 Z", "url(#hood)", 5)
    # the iron range (the pots sit on its burners)
    o += R(10, 270, 470, 74, 10, IRON, 6)
    o += R(10, 262, 470, 18, 6, IRON2, 5)
    for x in range(40, 470, 90):
        o += R(x, 300, 50, 30, 6, IRON3, 4) + C(x + 25, 315, 5, "#e0a21b", 3)
    # the pass window on the right: a warm doorway to the dining room
    o += R(494, 168, 140, 130, 10, "#3b2416", 6)
    o += R(504, 178, 120, 110, 6, "#ffcf80", 0, .85)
    o += E(564, 240, 60, 50, "url(#warm)", 0)
    for x in (522, 560, 600):
        o += C(x, 252, 10, "#6b3a22", 0, .5) + C(x, 236, 8, "#6b3a22", 0, .5)
    o += R(486, 290, 156, 22, 6, WOOD2, 5)
    o += R(486, 352, 156, 104, 6, WOOD, 5)
    for y in (380, 412):
        o += L("M 492 %d L 636 %d" % (y, y), WOOD3, 3, .6)
    # the larder wall behind the shelf
    o += R(-6, 344, 486, 112, 0, "#cfae7f", 0)
    for y in range(352, 456, 22):
        for x in range(-20 + (0 if (y // 22) % 2 else 22), 486, 44):
            o += R(x, y, 42, 20, 3, "#c49d6a", 2, .7, stroke="#9c7546")
    o += '<rect x="0" y="0" width="%d" height="%d" fill="none" stroke="%s" stroke-width="6"/>' % (FW, FH, INK)
    return o


def floor():
    o = ""
    for row in range(5):
        for col in range(0, 24):
            x, y = col * 40 - (20 if row % 2 else 0), 16 + row * 24
            o += '<polygon points="%d,%d %d,%d %d,%d %d,%d" fill="%s" stroke="%s" stroke-width="2"/>' % (
                x, y, x + 40, y, x + 40, y + 24, x, y + 24, "#f5efe4" if (col + row) % 2 == 0 else "#2f2b2b", INK)
    o += R(-4, 0, FW + 8, 18, 3, WOOD3, 4)
    return o


def pans():
    o = R(8, 10, 240, 10, 4, IRON, 4)
    for i, (x, r, kind) in enumerate(((34, 22, "pan"), (84, 16, "pot"), (128, 26, "pan"), (180, 18, "ladle"), (222, 20, "pan"))):
        o += L("M %d 18 L %d 34" % (x, x), INK, 3) + C(x, 18, 4, GOLD, 2)
        if kind == "pan":
            o += R(x - 4, 32, 8, 26, 3, WOOD3, 3) + C(x, 58 + r, r, COPPER, 5) + C(x, 58 + r, r - 7, COPPER2, 0) + shine(x - r * .35, 58 + r * .65, r * .3, r * .16)
        elif kind == "pot":
            o += R(x - r, 40, 2 * r, 2 * r + 6, 8, COPPER, 5) + R(x - r - 6, 44, 10, 8, 3, COPPER, 3) + R(x + r - 4, 44, 10, 8, 3, COPPER, 3) + shine(x - r * .4, 56, 4, 10, 0)
        else:
            o += R(x - 3, 32, 6, 46, 3, "#c9d3e0", 3) + E(x, 84, 13, 10, "#c9d3e0", 4)
    return o


def lanterns():
    o = L("M 0 10 Q 160 38 320 12 Q 480 38 640 10", INK, 3)
    for x in range(40, 640, 80):
        y = 10 + 22 * math.sin(math.pi * ((x % 320) / 320.0)) + 2
        col = ("#ff8a5a", "#ffd25a", "#8ad06a", "#7ab8ff")[(x // 80) % 4]
        o += L("M %d %d L %d %d" % (x, y, x, y + 8), INK, 2)
        o += E(x, y + 20, 10, 13, col, 3) + E(x, y + 20, 5, 8, "#fff6c8", 0, .8) + R(x - 6, y + 6, 12, 5, 2, IRON, 2)
    return o


def chandelier():
    o = grad("cg", [("0", "#fff2a8", ".9"), ("1", "#fff2a8", "0")], kind="radial", cx=".5", cy=".5", r=".5")
    o += E(64, 82, 60, 34, "url(#cg)", 0)
    o += L("M 64 0 L 64 40", INK, 4)
    o += E(64, 76, 46, 12, IRON, 5) + E(64, 72, 30, 6, IRON2, 0)
    for x in (24, 44, 64, 84, 104):
        o += R(x - 4, 50, 8, 20, 2, CREAM, 3) + P("M %d 50 Q %d 36 %d 30 Q %d 38 %d 50 Z" % (x - 4, x - 4, x, x + 4, x + 4), "#ffb347", 2)
    o += P("M 54 84 L 64 104 L 74 84 Z", "#3d6fd8", 3) + P("M 60 86 L 64 94 L 68 86 Z", GOLD, 0)
    return o


def lion():
    o = R(14, 92, 100, 30, 6, "#8a6a4a", 5)
    o += E(64, 70, 44, 30, GOLD2, 5)
    mane = ""
    for k in range(12):
        a = k * math.pi / 6
        mane += E(round(40 + math.cos(a) * 20, 1), round(42 + math.sin(a) * 20, 1), 12, 9, GOLD2, 3, round(math.degrees(a)))
    o += mane + C(40, 42, 18, GOLD, 4)
    o += C(34, 38, 3, INK, 0) + C(46, 38, 3, INK, 0) + P("M 37 47 L 43 47 L 40 51 Z", INK, 0) + L("M 34 54 Q 40 58 46 54", INK, 2.5)
    o += P("M 100 66 Q 120 50 112 34", "none", 5) + C(112, 32, 6, GOLD2, 3)
    o += shine(52, 62, 12, 5) + shine(34, 32, 5, 3)
    return o


def ladle_wall():
    o = R(22, 6, 20, 10, 3, WOOD3, 3)
    o += R(28, 10, 8, 80, 4, GOLD, 4) + E(32, 104, 20, 14, GOLD, 5) + E(32, 100, 13, 7, GOLD2, 0) + shine(25, 104, 6, 3)
    o += P(star(4, 7, 2, 44, 30), "#ffffff", 0)
    return o


# ---------------------------------------------------------------- the stove
def pot():
    o = grad("broth", [("0", "#e8a45a"), ("1", "#b8652e")], kind="radial", cx=".5", cy=".4", r=".6")
    o += R(4, 46, 20, 12, 5, IRON2, 4) + R(104, 46, 20, 12, 5, IRON2, 4)
    o += P("M 16 44 Q 16 116 64 118 Q 112 116 112 44 Z", IRON, 6)
    o += P("M 24 54 Q 26 104 52 110", "none", 0) + L("M 26 58 Q 28 98 48 108", IRON2, 6, .8)
    o += E(64, 44, 50, 16, "#2e2f36", 6) + E(64, 46, 42, 11, "url(#broth)", 0)
    o += E(50, 44, 8, 3, "#ffffff", 0, .45) + C(76, 47, 3, "#ffe0a8", 0, .8) + C(60, 49, 2, "#ffe0a8", 0, .8)
    o += shine(34, 70, 5, 16, 10, .35)
    return o


def burner():
    o = E(64, 32, 58, 22, IRON3, 6) + E(64, 30, 44, 15, "#22232a", 0)
    for k in range(8):
        a = k * math.pi / 4
        o += L("M %.1f %.1f L %.1f %.1f" % (64 + math.cos(a) * 20, 30 + math.sin(a) * 7, 64 + math.cos(a) * 52, 32 + math.sin(a) * 19), IRON2, 5)
    return o


def flame():
    o = grad("fl", [("0", "#ffffff"), (".4", "#7ab8ff"), ("1", "#3d6fd8", "0")], x1="0", y1="1", x2="0", y2="0")
    for x in range(10, 128, 14):
        o += P("M %d 30 Q %d 14 %d 4 Q %d 16 %d 30 Z" % (x - 6, x - 7, x, x + 7, x + 6), "url(#fl)", 0)
    return o


def fire(frame):
    o = grad("f1", [("0", "#fff6b0"), (".45", "#ffb030"), ("1", "#e8402a")], x1="0", y1="1", x2="0", y2="0")
    o += grad("f2", [("0", "#ffffff"), ("1", "#ffe070")], x1="0", y1="1", x2="0", y2="0")
    sh = 6 if frame == 2 else 0
    outer = "M 16 118 Q 6 80 26 56 Q 28 76 40 78 Q 30 42 56 %d Q 60 40 70 50 Q 78 %d 92 30 Q 92 60 104 64 Q 112 52 108 40 Q 128 76 112 118 Z" % (8 + sh, 26 - sh)
    o += P(outer, "url(#f1)", 6)
    inner = "M 36 116 Q 30 92 44 80 Q 48 94 56 92 Q 54 66 70 %d Q 70 80 82 86 Q 90 78 88 70 Q 102 96 92 116 Z" % (54 + sh)
    o += P(inner, "url(#f2)", 0)
    return o


def grill():
    o = grad("coal", [("0", "#ffb347"), ("1", "#c8401e")], kind="radial", cx=".5", cy=".5", r=".6")
    o += R(6, 30, 116, 80, 12, IRON, 6)
    o += R(14, 38, 100, 64, 8, "url(#coal)", 0)
    for k in range(9):
        x = 18 + k * 12
        o += C(x, 92 - (k % 3) * 8, 6, "#5b2a1a", 0, .5)
    for x in range(20, 116, 12):
        o += L("M %d 38 L %d 102" % (x, x), IRON3, 5)
    o += R(4, 24, 120, 12, 5, IRON2, 5)
    o += R(16, 108, 10, 16, 3, IRON3, 4) + R(102, 108, 10, 16, 3, IRON3, 4)
    return o


# ---------------------------------------------------------------- the rail, the shelf, the pass
def ticket():
    o = P("M 8 6 L 120 6 L 120 116 L 110 122 L 98 116 L 86 122 L 74 116 L 62 122 L 50 116 L 38 122 L 26 116 L 14 122 L 8 116 Z", "#fffaf0", 5)
    for y in (38, 62, 86, 108):
        o += L("M 14 %d L 114 %d" % (y, y), "#d9cbb0", 2, .7)
    o += R(8, 6, 112, 6, 2, "#f2c14e", 0, .8)
    o += C(64, 8, 6, "#e8505b", 3) + C(62, 6, 2, "#ffffff", 0, .8)
    return o


def shelf():
    o = R(2, 8, 508, 22, 4, WOOD2, 5) + L("M 8 14 L 504 14", "#f0b97a", 3, .6)
    o += R(2, 28, 508, 10, 3, WOOD3, 4)
    for x in (20, 250, 490):
        o += P("M %d 38 L %d 58 L %d 38 Z" % (x - 8, x, x + 8), WOOD3, 4)
    return o


def crate():
    o = R(4, 6, 56, 52, 6, WOOD2, 5)
    o += L("M 8 20 L 56 20 M 8 44 L 56 44", WOOD3, 3, .8)
    o += C(12, 13, 2.5, INK, 0) + C(52, 13, 2.5, INK, 0) + C(12, 51, 2.5, INK, 0) + C(52, 51, 2.5, INK, 0)
    o += R(10, 26, 44, 14, 4, "#6b4428", 0, .35)
    return o


def plate():
    o = C(32, 32, 27, "#ffffff", 4) + C(32, 32, 18, "#f1f4f8", 0) + L("M 14 24 Q 18 14 28 10", "#ffffff", 3, .9)
    o += '<circle cx="32" cy="32" r="22" fill="none" stroke="#9cc8f0" stroke-width="2" opacity=".7"/>'
    return o


def dot():
    return C(8, 8, 6, "#ffffff", 2)


# ---------------------------------------------------------------- faces (20 cats, 64 each, 16 across, 2 rows)
# 1-8: the walk-in customers. 9-20: the twelve regulars (KitchenData.lua K.REGULARS), each with a face
# of their own: Innkeeper Farley's cap, Marshal Dughan's helmet, Nat Pagle's fishing hat and so on.
FACES = [
    ("#f5a04a", "#ff9fb2"),   # ginger
    ("#9a9aa6", "#ffb0c0"),   # grey
    ("#3b3b44", "#ff9fb2"),   # black (a Stormwind guard's helmet)
    ("#fff1d6", "#ffb0c0"),   # cream
    ("#c98a52", "#ffb0c0"),   # tabby brown (a miner's lamp)
    ("#e8e2d8", "#ffb0c0"),   # white
    ("#8a5a36", "#ffb0c0"),   # chocolate (a straw hat)
    ("#f2c14e", "#ffb0c0"),   # golden
]
STEEL, STEEL2 = "#c9d3e0", "#9aa6b8"


def walkin_hat(i, cx, top):
    if i == 2:   # a guard's helmet
        return P("M %d %d Q %d %d %d %d Z" % (cx - 20, top + 16, cx, top - 2, cx + 20, top + 16), STEEL, 3) + R(cx - 3, top, 6, 8, 2, "#d8443a", 2)
    if i == 4:   # a miner's lamp
        return R(cx - 16, top + 8, 32, 8, 3, "#8a5a36", 3) + C(cx, top + 10, 4, "#fff27a", 2)
    if i == 6:   # a straw hat
        return E(cx, top + 14, 26, 5, "#e9c46a", 3) + E(cx, top + 10, 13, 7, "#e9c46a", 3)
    return ""


def regular(key, cx, top):
    """(fur, inner, hat drawn after the face, extra drawn before it) for one regular"""
    cy = top + 38
    if key == "farley":     # a red innkeeper's cap
        hat = P("M %d %d Q %d %d %d %d Z" % (cx - 18, top + 14, cx, top, cx + 18, top + 14), "#d8443a", 3) + R(cx - 20, top + 12, 40, 5, 2, "#a92a3a", 2)
        return "#f5a04a", "#ff9fb2", hat, ""
    if key == "remy":       # a merchant's green flat cap, worn twice as proudly
        hat = E(cx + 3, top + 15, 21, 6, "#4f8a3c", 3) + E(cx - 2, top + 11, 15, 6, "#6aa84f", 3) + C(cx - 2, top + 6, 2.5, "#2f5a22", 1.5)
        return "#9a9aa6", "#ffb0c0", hat, ""
    if key == "dughan":     # the Marshal's steel helmet with a blue plume, and a moustache
        hat = P("M %d %d Q %d %d %d %d Z" % (cx - 21, top + 17, cx, top - 3, cx + 21, top + 17), STEEL, 3) + R(cx - 22, top + 14, 44, 5, 2, STEEL2, 2)
        hat += P("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx - 3, top + 6, cx + 8, top + 1, cx + 17, top + 3, cx + 7, top + 5, cx + 3, top + 8), "#3c6fd8", 2)
        hat += P("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx - 12, cy + 15, cx - 6, cy + 9, cx, cy + 13, cx + 6, cy + 9, cx + 12, cy + 15), "#d9d2c4", 2)
        return "#e8e2d8", "#ffb0c0", hat, ""
    if key == "salma":      # a farmer's red kerchief with white dots
        hat = P("M %d %d Q %d %d %d %d L %d %d Z" % (cx - 22, top + 18, cx, top - 2, cx + 22, top + 18, cx, top + 12), "#d8443a", 3)
        for dx, dy in ((-10, 10), (0, 5), (10, 10), (-3, 13), (6, 13)):
            hat += C(cx + dx, top + dy, 1.6, "#ffffff", 0)
        return "#fff1d6", "#ffb0c0", hat, ""
    if key == "tharynn":    # a trader's green hat with a feather
        hat = E(cx, top + 15, 24, 5, "#3f7a4a", 3) + P("M %d %d Q %d %d %d %d Z" % (cx - 13, top + 14, cx, top - 2, cx + 13, top + 14), "#3f7a4a", 3)
        hat += L("M %d %d Q %d %d %d %d" % (cx + 8, top + 10, cx + 18, top + 4, cx + 24, top + 2), "#e2533c", 3)
        return "#c98a52", "#ffb0c0", hat, ""
    if key == "kelsey":     # a cook's tall white toque
        hat = P("M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (
            cx - 12, top + 15, cx - 20, top + 6, cx - 8, top + 4, cx, top + 1, cx + 8, top + 4, cx + 20, top + 6, cx + 12, top + 15), "#ffffff", 3)
        hat += R(cx - 13, top + 11, 26, 6, 2, "#f1eee6", 2)
        return "#3b3b44", "#ff9fb2", hat, ""
    if key == "heming":     # an old fisherman: a yellow rain hat and a white beard
        hat = E(cx, top + 15, 25, 5, "#f2c94c", 3) + P("M %d %d Q %d %d %d %d Z" % (cx - 14, top + 14, cx, top - 1, cx + 14, top + 14), "#f2c94c", 3)
        hat += P("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx - 14, cy + 12, cx - 10, cy + 26, cx, cy + 27, cx + 10, cy + 26, cx + 14, cy + 12), "#f4f1ea", 2)
        return "#b9b4aa", "#ffb0c0", hat, ""
    if key == "dirge":      # Gadgetzan goggles pushed up on the forehead
        hat = L("M %d %d L %d %d" % (cx - 22, top + 18, cx + 22, top + 18), "#6b4a2b", 4)
        hat += C(cx - 9, top + 17, 7, "#9ad8ff", 3) + C(cx + 9, top + 17, 7, "#9ad8ff", 3)
        hat += C(cx - 11, top + 15, 2, "#ffffff", 0) + C(cx + 7, top + 15, 2, "#ffffff", 0)
        return "#7fb069", "#ffb0c0", hat, ""
    if key == "nat":        # Nat Pagle's wide fishing hat with a red and white bobber
        hat = E(cx, top + 15, 27, 5, "#8a6a3f", 3) + P("M %d %d Q %d %d %d %d Z" % (cx - 14, top + 14, cx, top - 1, cx + 14, top + 14), "#a5834f", 3)
        hat += L("M %d %d L %d %d" % (cx + 20, top + 17, cx + 22, top + 27), INK, 1.5) + C(cx + 22, top + 29, 3.5, "#e2533c", 2)
        return "#d9a066", "#ffb0c0", hat, ""
    if key == "daryl":      # an Ironforge cook: a big braided orange beard
        hat = P("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx - 18, cy + 8, cx - 16, cy + 26, cx, cy + 27, cx + 16, cy + 26, cx + 18, cy + 8), "#e07b39", 3)
        hat += L("M %d %d L %d %d M %d %d L %d %d" % (cx - 6, cy + 16, cx - 6, cy + 24, cx + 6, cy + 16, cx + 6, cy + 24), "#b5541d", 2)
        hat += R(cx - 20, top + 12, 40, 6, 2, STEEL2, 2) + P("M %d %d Q %d %d %d %d Z" % (cx - 18, top + 14, cx, top + 1, cx + 18, top + 14), STEEL, 3)
        return "#8a5a36", "#ffb0c0", hat, ""
    if key == "gubber":     # a sailor's blue knit cap from Auberdine's docks
        hat = P("M %d %d Q %d %d %d %d Z" % (cx - 20, top + 16, cx, top - 2, cx + 20, top + 16), "#3f6fb5", 3) + R(cx - 21, top + 12, 42, 7, 3, "#5a8ad0", 2)
        hat += C(cx, top + 4, 3.5, "#ffffff", 2)
        return "#9aa8b8", "#ffb0c0", hat, ""
    if key == "kah":        # a Thunder Bluff traveller: horns and a feather
        extra = P("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx - 18, top + 22, cx - 34, top + 16, cx - 30, top + 2, cx - 26, top + 12, cx - 14, top + 16), "#efe3c8", 2.5)
        extra += P("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 18, top + 22, cx + 34, top + 16, cx + 30, top + 2, cx + 26, top + 12, cx + 14, top + 16), "#efe3c8", 2.5)
        hat = P("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 12, top + 18, cx + 20, top + 6, cx + 17, top + 1, cx + 12, top + 8, cx + 10, top + 18), "#f2f2f2", 2)
        hat += L("M %d %d L %d %d" % (cx + 16, top + 3, cx + 15, top + 7), "#2a2a2a", 3)
        return "#7a5232", "#ffb0c0", hat, extra
    return "#f5a04a", "#ff9fb2", "", ""


REGULAR_KEYS = ["farley", "remy", "dughan", "salma", "tharynn", "kelsey", "heming", "dirge", "nat", "daryl", "gubber", "kah"]


def faces():
    o = ""
    for i, (fur, inner) in enumerate(FACES):
        cx = 32 + i * 64
        o += cat_face(cx, 38, 0.5, fur=fur, inner=inner, hat=walkin_hat(i, cx, 0))
        if i in (2, 6):   # tabby stripes
            o += L("M %d 24 L %d 30 M %d 24 L %d 30" % (cx - 4, cx - 4, cx + 4, cx + 4), INK, 1.5, .5)
    for j, key in enumerate(REGULAR_KEYS):
        n = 8 + j
        cx, top = 32 + (n % 16) * 64, (n // 16) * 64
        fur, inner, hat, extra = regular(key, cx, top)
        o += extra + cat_face(cx, top + 38, 0.5, fur=fur, inner=inner, hat=hat)
    return o


# ---------------------------------------------------------------- icons
def star_icon():
    return P(star(5, 14, 6.5, 16, 17), GOLD, 2.5) + shine(12, 12, 3, 1.6)


def toque():
    o = R(14, 40, 36, 14, 4, "#ffffff", 4)
    o += P("M 16 42 Q 4 28 16 18 Q 18 6 32 10 Q 46 6 48 18 Q 60 28 48 42 Z", "#ffffff", 4)
    o += L("M 26 22 L 24 40 M 38 22 L 40 40", "#d8dbe6", 2.5)
    return o


def bell():
    o = R(10, 46, 44, 8, 3, WOOD3, 4)
    o += P("M 14 46 Q 14 18 32 16 Q 50 18 50 46 Z", GOLD, 5) + C(32, 13, 4, GOLD2, 3)
    o += shine(24, 30, 4, 9, 20)
    return o


def medal():
    return C(16, 16, 12, "#ffffff", 3) + P(star(5, 7, 3, 16, 16), "#d8d8d8", 0)


def heart():
    return P("M 16 27 Q 2 17 6 9 Q 11 3 16 10 Q 21 3 26 9 Q 30 17 16 27 Z", "#b47cf0", 3) + shine(10, 10, 2.5, 1.5)


def grillmark():
    o = P("M 16 30 Q 4 24 8 14 Q 12 18 14 16 Q 10 8 18 2 Q 20 10 24 12 Q 28 10 26 6 Q 32 18 26 26 Q 22 30 16 30 Z", "#ff8a2a", 2.5)
    o += P("M 16 28 Q 10 24 12 19 Q 15 22 17 20 Q 16 15 20 12 Q 24 20 21 25 Q 19 28 16 28 Z", "#ffe070", 0)
    return o


# ---------------------------------------------------------------- cosmetics (the 256-unit cosmetics canvas)
def apron():
    """the Lion's Pride Apron: a cream shirt under a white bib apron with the inn's red lion (body space)"""
    s = V.P(V.BODY_OUT, "#f3e4c6", 5)
    s += V.LN("M 96 120 L 100 214 M 160 120 L 156 214", "#d9c39a", 2.5)
    bib = "M 100 132 Q 128 138 156 132 L 158 168 Q 176 172 180 214 L 76 214 Q 80 172 98 168 Z"
    s += V.P(bib, "#ffffff", 5)
    s += V.LN("M 100 134 L 82 118 M 156 134 L 174 118", "#e8505b", 5) + V.LN("M 100 134 L 82 118 M 156 134 L 174 118", V.INK, 1.5)
    s += V.LN("M 80 170 Q 128 178 176 170", "#e8505b", 6) + V.LN("M 80 170 Q 128 178 176 170", V.INK, 1.5)
    s += V.P("M 128 176 L 118 196 L 128 192 L 138 196 Z", "#e8505b", 2.5)
    # the red lion of the Lion's Pride on the bib
    s += V.CI(128, 152, 11, "#e8505b", 3)
    for k in range(8):
        a = k * math.pi / 4
        s += V.EL(round(128 + math.cos(a) * 11, 1), round(152 + math.sin(a) * 11, 1), 5, 3.5, "#c8343e", 2, round(math.degrees(a)))
    s += V.CI(128, 152, 7, "#f2c14e", 2.5) + V.CI(125.5, 150.5, 1.2, V.INK, 0) + V.CI(130.5, 150.5, 1.2, V.INK, 0)
    s += V.RC(144, 182, 18, 14, "#f6f6f2", 2, 3) + V.LN("M 146 186 L 160 186", "#d9cbb0", 1.5)
    return s


def skillet():
    """the Flaming Skillet: a black iron pan with a fried egg and a lick of flame, in the left paw"""
    x, y = V.LEFT_HAND
    fl = V.P("M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (
        x - 30, y - 30, x - 40, y - 60, x - 18, y - 78, x - 12, y - 58, x - 2, y - 72, x + 6, y - 52, x + 18, y - 60, x + 26, y - 38, x - 30, y - 30), "#ff8a2a", 3)
    inner = V.P("M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (
        x - 20, y - 32, x - 24, y - 52, x - 12, y - 62, x - 4, y - 46, x + 6, y - 56, x + 14, y - 36, x - 20, y - 32), "#ffe070", 0)
    s = V.GLOW(fl, "#ff8a2a") + fl + inner
    s += V.RC(x - 6, y - 4, 12, 52, "#3a2a22", 4, 4) + V.RC(x - 7, y + 30, 14, 10, "#8a5a36", 3, 3)
    s += V.EL(x, y - 26, 38, 16, "#34343c", 5) + V.EL(x, y - 28, 30, 11, "#4a4c55", 0)
    s += V.EL(x - 4, y - 28, 14, 7, "#ffffff", 2.5) + V.CI(x - 2, y - 29, 4.5, "#ffcf3f", 2)
    s += V.EL(x + 14, y - 31, 4, 2, "#ffffff", 0)
    return '<g transform="translate(-12 18)">%s</g>' % s


def ladle():
    """the Golden Ladle: a long golden ladle held up like a sceptre (right paw)"""
    b = V.RC(-4, -78, 8, 96, "#f2c14e", 3, 4) + V.RC(-6, 6, 12, 14, "#e0a21b", 3, 3)
    cup = V.EL(0, -88, 18, 13, "#f2c14e", 5) + V.EL(0, -92, 12, 6, "#ffe9a0", 0)
    s = V.GLOW(cup, "#fff27a") + b + cup
    s += '<circle cx="-6" cy="-92" r="2.5" fill="#fff" opacity=".85"/>'
    s += V.P(star(4, 7, 2, 12, -104), "#ffffff", 1.5)
    return "<g %s>%s</g>" % (V.RIGHT_HAND, s)


def spice():
    """the Pinch of Spice tap effect: a puff of spice specks around a sparkle (pale, tinted in game)"""
    o = P(star(4, 22, 6, 32, 32), "#ffffff", 3)
    for x, y, r in ((12, 16, 4), (52, 14, 3.5), (54, 48, 4.5), (12, 50, 3.5), (32, 6, 3), (32, 58, 3)):
        o += C(x, y, r, "#fff4dc", 2)
    return o


# ---------------------------------------------------------------- render
def render(d, items, w, h=None, box=None):
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    vb = box or (w, h or w)
    for name, fn in items.items():
        open(os.path.join(d, name + ".svg"), "w").write(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" preserveAspectRatio="none">%s</svg>' % (vb[0], vb[1], fn()))
    env = dict(os.environ)
    env.setdefault("NODE_PATH", "/opt/node22/lib/node_modules")
    subprocess.check_call(["node", os.path.join(HERE, "render_svg.js"), d, str(w), str(h or w)], env=env)


GROUPS = [
    ("wide1024", {"backdrop": backdrop}, 1024, 512, None),
    ("floor", {"floor": floor}, 1024, 128, None),
    ("lanterns", {"lanterns": lanterns}, 1024, 64, None),
    ("w256", {"pans": pans}, 256, 128, None),
    ("big", {"chandelier": chandelier, "lion": lion, "pot": pot, "fire1": lambda: fire(1), "fire2": lambda: fire(2),
             "grill": grill, "ticket": ticket}, 128, 128, None),
    ("tall", {"ladle": ladle_wall}, 64, 128, None),
    ("burner", {"burner": burner}, 128, 64, None),
    ("flame", {"flame": flame}, 128, 32, None),
    ("shelf", {"shelf": shelf}, 512, 64, None),
    ("icons", {"crate": crate, "plate": plate, "toque": toque, "bell": bell}, 64, 64, None),
    ("small", {"star": star_icon, "medal": medal, "heart": heart, "grillmark": grillmark}, 32, 32, None),
    ("dot", {"dot": dot}, 16, 16, None),
    ("faces", {"faces": faces}, 1024, 128, None),
]


def main():
    work = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(prefix="kitchen_art_")
    os.makedirs(work, exist_ok=True)
    out = os.path.join(ROOT, "Art", "kitchen")
    out_v = os.path.join(ROOT, "Art", "v")
    os.makedirs(out, exist_ok=True)
    n = 0
    for gname, items, w, h, box in GROUPS:
        d = os.path.join(work, gname)
        render(d, items, w, h, box)
        for name in items:
            write_tga(Image.open(os.path.join(d, name + ".png")).convert("RGBA"), os.path.join(out, name + ".tga")); n += 1
    # the tap effect (Art/v/t_<art>.tga, 64 x 64, pale: tinted by the item's colour)
    d = os.path.join(work, "tap")
    render(d, {"t_kitchen_spice": spice}, 64)
    write_tga(Image.open(os.path.join(d, "t_kitchen_spice.png")).convert("RGBA"), os.path.join(out_v, "t_kitchen_spice.tga")); n += 1
    # the cosmetics: the cosmetics canvas, cropped onto the 512 canvas of CatVector.lua (tools/setlib.py)
    d = os.path.join(work, "cos")
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    cos = {"kitchen_apron": (apron(), "chest"),
           "kitchen_skillet": (skillet(), "held"),
           "kitchen_ladle": (ladle(), "weapon")}
    for art, (body, kind) in cos.items():
        open(os.path.join(d, art + ".svg"), "w").write(V.svg(body, cel=True))
    env = dict(os.environ)
    env.setdefault("NODE_PATH", "/opt/node22/lib/node_modules")
    subprocess.check_call(["node", os.path.join(HERE, "render_svg.js"), d, "256"], env=env)
    lines = []
    for art, (body, kind) in cos.items():
        tex = "k_%s_f" % art
        r = setlib.emit(os.path.join(d, art + ".png"), os.path.join(out_v, tex + ".tga"))
        setlib.pixel_fallback(os.path.join(d, art + ".png"), os.path.join(ROOT, "Art", art + ".tga"))
        lines.append('V["cos:%s:f"]={"%s",%d,%d,%d,%d,%.4f,%.4f,"%s"}' % (art, tex, r[0], r[1], r[2], r[3], r[4], r[5], kind))
        n += 2
    with open(os.path.join(ROOT, "KitchenArt.lua"), "w") as f:
        f.write("-- Generated by tools/make_kitchen_art.py. Do not edit by hand: change the drawing there and run it again.\n")
        f.write("-- Rush Hour cosmetics (the Lion's Pride Apron, the Flaming Skillet, the Golden Ladle): texture, x, y, w, h (512 canvas), used u, v, kind\n")
        f.write("local ADDON, TCF = ...\nlocal V = TCF.VEC\n")
        f.write("\n".join(lines) + "\n")
    print("rush hour art: %d files" % n)
    return work


if __name__ == "__main__":
    main()
