"""The Rare Hunt art (UI_Hunt.lua, UI_HuntCamp.lua, Hunt.lua): a backdrop for each of the nine
hunting grounds (the Barrens, the Wetlands, Stranglethorn, Feralas, Winterspring, Un'Goro, Zul'Gurub,
Molten Core and Ahn'Qiraj), the trail's prints, a scent wisp, cover (leafy, snowy, rock and sandstone),
the stalking cat (two frames), the pounce mark, the look and warning bubbles, a wrong-print cross, a snare, the wind arrow,
the pelt on its drying frame, the skinning knife, the Spoor icon, the Hunting Camp and the Lodge
Patronage pieces (striped tent, trophy plinth, Lodge banner, pavilion), a trophy plaque, and the
cosmetics: nine trophies and their pale Albino versions plus the Lodge Huntmaster's Tabard, drawn in
the cosmetics canvas of tools/vector_items.py like every other cartoon piece.
Same flat sticker style with thick dark outlines (INK) as the Casino, the mini-game kit and the cat.
Drawn as SVG, rendered by tools/render_svg.js (headless Chromium) and written as .tga by PIL.
usage: python3 tools/make_hunt_art.py [work_dir]
  -> Art/hunt/<name>.tga, Art/v/k_hunt_*_f.tga, Art/hunt_*.tga (the old pixel cat's fallback),
     Art/fx_hunt_banner.tga (the Patronage banner, a back effect) and HuntArt.lua (the cosmetics' drawing data)
"""
import math, os, random, shutil, subprocess, sys, tempfile
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from make_art import write_tga
from make_casino_art import P, L, C, E, R, shine, star, paw_print, INK, GOLD, GOLD2
import vector_items as V
import setlib


def grad(gid, stops, kind="linear", **kw):
    s = "".join('<stop offset="%s" stop-color="%s" stop-opacity="%s"/>' % (st + ("1",) if len(st) == 2 else st) for st in stops)
    attrs = " ".join('%s="%s"' % (k, v) for k, v in kw.items())
    tag = "linearGradient" if kind == "linear" else "radialGradient"
    return '<defs><%s id="%s" %s>%s</%s></defs>' % (tag, gid, attrs, s, tag)


# ---------------------------------------------------------------- the nine hunting grounds (512 x 256)
ZONES = {
    "bg_1": dict(sky=("#ffd89a", "#fff1cc"), far="#d9a866", mid="#c58c4c", ground=("#d9b25e", "#b98e44"), tuft="#a77d36", props="savanna"),
    "bg_2": dict(sky=("#9fb8a8", "#d9e4d2"), far="#6d8c6a", mid="#557552", ground=("#7d8f4e", "#5f6f3a"), tuft="#4a5a2c", props="marsh"),
    "bg_3": dict(sky=("#7fd0c8", "#d8f4dc"), far="#2f8a55", mid="#2a7246", ground=("#5aa548", "#3f8236"), tuft="#2f6a28", props="jungle"),
    "bg_4": dict(sky=("#a9cbe0", "#e6f1f6"), far="#7f9fb0", mid="#5d8466", ground=("#cfdde2", "#9fb6b8"), tuft="#7e9a8e", props="highland"),
    "bg_5": dict(sky=("#b7d4f0", "#f2f8ff"), far="#c6d8ec", mid="#9fb9d6", ground=("#f4f8fc", "#d2e0ee"), tuft="#b4c8dc", props="snow"),
    "bg_6": dict(sky=("#f0b37a", "#ffe2b0"), far="#6e7f4a", mid="#4f7a3a", ground=("#7cb24a", "#5a8d34"), tuft="#3f6e26", props="crater"),
    "bg_7": dict(sky=("#6a4c8c", "#e29a7a"), far="#3f4a5e", mid="#2e5a3e", ground=("#5b7a3e", "#3f5a2c"), tuft="#2e4422", props="ruins"),
    "bg_8": dict(sky=("#3a1410", "#7a2a16"), far="#4a2218", mid="#3a1c16", ground=("#5a3428", "#3e231c"), tuft="#2a1612", props="lava"),
    "bg_9": dict(sky=("#f2a65a", "#ffe0a0"), far="#d99a56", mid="#c8873f", ground=("#e8c27a", "#cfa45a"), tuft="#b68a46", props="dunes"),
}


def hills(rng, y0, amp, n, col, w=4):
    pts = []
    for k in range(n + 1):
        x = k * 512 / n
        pts.append((x, y0 - amp * (0.4 + 0.6 * rng.random())))
    d = "M -10 260 L -10 %.1f " % pts[0][1]
    for k in range(1, len(pts)):
        px, py = pts[k - 1]; x, y = pts[k]
        d += "Q %.1f %.1f %.1f %.1f " % ((px + x) / 2, min(py, y) - amp * 0.3, x, y)
    d += "L 522 260 Z"
    return P(d, col, w)


def tree_acacia(x, y, s):
    o = P("M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - 4 * s, y, x - 2 * s, y - 40 * s, x + 2 * s, y - 40 * s, x + 4 * s, y), "#7a5230", 3)
    o += L("M %.1f %.1f L %.1f %.1f M %.1f %.1f L %.1f %.1f" % (x, y - 30 * s, x - 16 * s, y - 44 * s, x, y - 32 * s, x + 18 * s, y - 46 * s), "#7a5230", 4)
    o += E(x, y - 50 * s, 40 * s, 10 * s, "#8a9a3a", 3)
    return o


def tree_round(x, y, s, leaf, trunk="#6a4428"):
    o = R(x - 4 * s, y - 34 * s, 8 * s, 34 * s, 2, trunk, 3)
    o += C(x, y - 46 * s, 22 * s, leaf, 3) + C(x - 16 * s, y - 36 * s, 14 * s, leaf, 3) + C(x + 16 * s, y - 38 * s, 15 * s, leaf, 3)
    return o


def palm(x, y, s):
    o = L("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x, y, x + 6 * s, y - 30 * s, x + 2 * s, y - 60 * s), INK, 9 * s)
    o += L("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x, y, x + 6 * s, y - 30 * s, x + 2 * s, y - 60 * s), "#8a6234", 6 * s)
    for a in (-150, -110, -60, -20, 20):
        r = math.radians(a)
        ex, ey = x + 2 * s + math.cos(r) * 30 * s, y - 60 * s + math.sin(r) * 18 * s + 6 * s
        o += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x + 2 * s, y - 60 * s, (x + ex) / 2, y - 76 * s, ex, ey,
                                                                          (x + ex) / 2, y - 62 * s, x + 2 * s, y - 60 * s), "#3e9a44", 2.5)
    return o


def pine(x, y, s, col="#2f5e4a", snow=False):
    o = R(x - 3 * s, y - 10 * s, 6 * s, 10 * s, 1, "#5a3c26", 2.5)
    for k, (w, hy) in enumerate(((22, 0), (17, 14), (12, 27))):
        top = y - 10 * s - (hy + 20) * s
        o += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - w * s, y - (10 + hy) * s, x, top, x + w * s, y - (10 + hy) * s), col, 2.5)
        if snow:
            o += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x - w * 0.5 * s, top + 10 * s, x, top, x + w * 0.5 * s, top + 10 * s,
                                                                                x, top + 14 * s, x - w * 0.5 * s, top + 10 * s), "#ffffff", 0)
    return o


def ziggurat(x, y, s):
    o = ""
    for k in range(4):
        w = (70 - k * 15) * s
        o += R(x - w, y - (k + 1) * 14 * s, 2 * w, 14 * s, 1, "#5e5a4e" if k % 2 == 0 else "#6c6858", 3)
    o += R(x - 6 * s, y - 56 * s - 10 * s, 12 * s, 10 * s, 1, "#3a3630", 2.5)
    return o


def temple(x, y, s):
    o = P("M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - 60 * s, y, x - 34 * s, y - 50 * s, x + 34 * s, y - 50 * s, x + 60 * s, y), "#b77a3c", 3)
    o += R(x - 14 * s, y - 34 * s, 28 * s, 34 * s, 4, "#7a4a22", 3)
    for dx in (-44, 44):
        o += R(x + dx * s - 5 * s, y - 70 * s, 10 * s, 70 * s, 2, "#c88a48", 3)
    return o


def background(name, z):
    rng = random.Random(name)
    o = grad("sky", [("0", z["sky"][0]), ("1", z["sky"][1])], x1="0", y1="0", x2="0", y2="1")
    o += '<rect x="0" y="0" width="512" height="256" fill="url(#sky)"/>'
    pr = z["props"]
    if pr == "lava":
        # a cavern roof and glowing lava pools
        o += P("M -10 -10 L 522 -10 L 522 40 Q 470 70 420 44 Q 380 80 330 50 Q 280 86 230 52 Q 180 84 130 48 Q 80 76 40 46 L -10 60 Z", "#2a0e0a", 4)
        for x in (60, 190, 330, 460):
            o += P("M %d 40 L %d 72 L %d 44 Z" % (x - 8, x, x + 8), "#2a0e0a", 3)
        o += C(256, 120, 160, "#ff7a2a", 0, .18)
    if pr == "snow" or pr == "highland":
        o += C(420, 50, 22, "#fffbe6", 0, .9)
    elif pr in ("savanna", "dunes", "crater"):
        o += C(410, 62, 30, "#fff3b0", 0, .85) + C(410, 62, 44, "#fff3b0", 0, .25)
    elif pr == "ruins":
        o += C(380, 70, 26, "#ffd0a0", 0, .8)
    # far hills
    o += hills(rng, 120, 30, 6, z["far"], 3)
    if pr == "crater":
        # Fire Plume Ridge smoking on the horizon
        o += P("M 300 120 L 340 66 L 362 66 L 400 120 Z", "#5e4a3e", 3) + E(352, 56, 18, 10, "#cfc6bc", 0, .8) + E(366, 40, 22, 12, "#e0d8ce", 0, .7)
    if pr == "ruins":
        o += ziggurat(120, 132, 1.1)
    if pr == "dunes":
        o += temple(380, 130, 1.0)
    o += hills(rng, 146, 22, 5, z["mid"], 3)
    # props on the mid line
    for k in range(7):
        x = 20 + k * 78 + rng.randint(-14, 14)
        y = 150 + rng.randint(-4, 6)
        s = 0.7 + rng.random() * 0.35
        if pr == "savanna" and k % 2 == 0: o += tree_acacia(x, y, s)
        elif pr == "marsh": o += tree_round(x, y, s * 0.9, "#4e7a4a", "#4a3a2a") if k % 3 == 0 else ""
        elif pr == "jungle": o += palm(x, y, s) if k % 2 == 0 else tree_round(x, y, s, "#2f8a3e")
        elif pr == "highland": o += pine(x, y, s, "#3e6a56", snow=True) if k % 2 else ""
        elif pr == "snow": o += pine(x, y, s, "#3a6a5a", snow=True)
        elif pr == "crater": o += palm(x, y, s * 1.1) if k % 3 == 0 else ""
        elif pr == "ruins": o += palm(x, y, s) if k % 3 == 1 else ""
        elif pr == "lava": o += P("M %d %d L %d %d L %d %d Z" % (x - 10, y + 4, x, y - 30 * s, x + 12, y + 4), "#3a1c16", 3)
    # the ground
    o += grad("gr", [("0", z["ground"][0]), ("1", z["ground"][1])], x1="0", y1="0", x2="0", y2="1")
    o += P("M -10 150 Q 128 140 256 148 Q 384 156 522 146 L 522 266 L -10 266 Z", "url(#gr)", 4)
    if pr == "lava":
        for (x, y, rx) in ((90, 230, 60), (300, 210, 46), (450, 240, 70)):
            o += E(x, y, rx, 10, "#ff8a2a", 3) + E(x, y - 2, rx * 0.6, 5, "#ffd24a", 0, .9)
    if pr == "marsh":
        for (x, y, rx) in ((120, 220, 50), (380, 236, 66)):
            o += E(x, y, rx, 9, "#6c8a8a", 3, .9) + E(x - 10, y - 2, rx * 0.4, 3, "#a8c4c4", 0, .8)
    # tufts and pebbles
    for _ in range(46):
        x, y = rng.randint(0, 512), rng.randint(160, 252)
        if pr in ("snow",):
            o += E(x, y, rng.randint(6, 14), 3, "#ffffff", 0, .8)
        elif pr in ("lava", "dunes"):
            o += E(x, y, rng.randint(2, 5), 2, z["tuft"], 0, .8)
        else:
            o += L("M %d %d L %d %d M %d %d L %d %d M %d %d L %d %d" % (x - 4, y, x - 6, y - 7, x, y, x, y - 9, x + 4, y, x + 6, y - 7), z["tuft"], 2.2, .9)
    if pr == "highland":
        for _ in range(10):
            x, y = rng.randint(0, 512), rng.randint(162, 250)
            o += E(x, y, rng.randint(14, 30), rng.randint(4, 7), "#ffffff", 0, .75)
    return o


# ---------------------------------------------------------------- prints (256 x 128 atlas, 64 px cells)
PRINT_FILL, PRINT_DEEP = "#e6dfd6", "#b8ada2"


def cell(i, body):
    cx, cy = (i % 4) * 64 + 32, (i // 4) * 64 + 32
    return '<g transform="translate(%d %d)">%s</g>' % (cx, cy, body)


def print_paw():
    o = E(0, 8, 12, 10, PRINT_FILL, 0) + E(0, 9, 8, 6, PRINT_DEEP, 0)
    for dx, dy in ((-12, -6), (-5, -14), (5, -14), (12, -6)):
        o += E(dx, dy, 4.5, 5.5, PRINT_FILL, 0) + E(dx, dy + 1, 2.5, 3, PRINT_DEEP, 0)
    return o


def print_claw():
    o = E(0, 10, 6, 6, PRINT_FILL, 0)
    for a in (-35, 0, 35):
        r = math.radians(a - 90)
        x, y = math.cos(r) * 22, math.sin(r) * 22 + 8
        o += L("M 0 8 L %.1f %.1f" % (x, y), PRINT_FILL, 6) + L("M 0 8 L %.1f %.1f" % (x * .9, y * .9 + 1), PRINT_DEEP, 2.5)
        o += P("M %.1f %.1f l %.1f %.1f l %.1f %.1f Z" % (x - 2, y, 2, -6, 2, 6), PRINT_DEEP, 0)
    o += L("M 0 10 L 0 24", PRINT_FILL, 5)
    return o


def print_foot():
    o = E(0, 4, 12, 18, PRINT_FILL, 0) + E(0, 6, 8, 13, PRINT_DEEP, 0)
    for dx in (-10, -3, 4, 11):
        o += E(dx, -18, 4, 4, PRINT_FILL, 0)
    return o


def print_dino():
    o = E(0, 14, 11, 9, PRINT_FILL, 0)
    for a in (-30, 0, 30):
        r = math.radians(a - 90)
        x, y = math.cos(r) * 24, math.sin(r) * 24 + 12
        o += L("M 0 12 L %.1f %.1f" % (x, y), PRINT_FILL, 11) + L("M 0 12 L %.1f %.1f" % (x * .8, y * .8 + 3), PRINT_DEEP, 4)
    return o


def print_drop():
    o = P("M 0 -12 Q 9 2 0 10 Q -9 2 0 -12 Z", PRINT_FILL, 0) + E(0, 3, 4, 4, PRINT_DEEP, 0)
    for dx, dy in ((-14, 8), (13, 6), (-6, 16), (8, 16)):
        o += C(dx, dy, 2.5, PRINT_FILL, 0)
    return o


def print_hound():
    o = E(0, 9, 14, 11, PRINT_FILL, 0) + E(0, 10, 9, 7, PRINT_DEEP, 0)
    for dx, dy in ((-14, -6), (-5, -15), (5, -15), (14, -6)):
        o += E(dx, dy, 5, 6, PRINT_FILL, 0) + P("M %d %d l -2 -8 l 4 0 Z" % (dx, dy - 4), PRINT_DEEP, 0)
    return o


def print_bug():
    o = ""
    for dx, dy, a in ((-12, -10, -20), (0, -2, 0), (12, -10, 20), (-12, 12, 20), (12, 12, -20)):
        o += E(dx, dy, 3, 7, PRINT_FILL, 0, 1, a) + E(dx, dy, 1.5, 4, PRINT_DEEP, 0, 1, a)
    o += L("M -16 2 Q 0 -4 16 2", PRINT_DEEP, 2)
    return o


def print_snow():
    """the snow that drifts into a yeti's print"""
    return E(0, 0, 18, 16, "#ffffff", 0, .9) + E(-6, -4, 8, 6, "#ffffff", 0, 1) + E(8, 6, 6, 4, "#f4fbff", 0, 1)


def prints():
    fns = [print_paw, print_claw, print_foot, print_dino, print_drop, print_hound, print_bug, print_snow]
    return "".join(cell(i, f()) for i, f in enumerate(fns))


def wisp():
    o = grad("w", [("0", "#ffffff", ".0"), (".3", "#ffffff", ".9"), ("1", "#ffffff", ".0")], x1="0", y1="1", x2="0", y2="0")
    o += L("M 32 60 C 18 48 46 40 32 30 C 20 22 42 14 34 4", "url(#w)", 7)
    o += L("M 24 58 C 14 50 30 44 22 36", "url(#w)", 4)
    o += L("M 42 56 C 50 48 38 42 46 34", "url(#w)", 4)
    return o


# ---------------------------------------------------------------- cover (128 x 128)
def bush_leaf():
    o = E(64, 112, 52, 8, "#000000", 0, .2)
    for (x, y, r, c) in ((36, 84, 26, "#4e9a3e"), (92, 84, 26, "#4e9a3e"), (64, 64, 32, "#5cae46"), (46, 54, 20, "#64b84c"), (86, 56, 22, "#64b84c"), (64, 96, 30, "#4e9a3e")):
        o += C(x, y, r, c, 4)
    for (x, y) in ((50, 50), (78, 46), (64, 70), (40, 78), (90, 80)):
        o += E(x, y, 6, 3, "#8ad46a", 0, .9, -30)
    for (x, y) in ((48, 88), (80, 74)):
        o += C(x, y, 4, "#e0464e", 2)
    return o


def bush_snow():
    o = E(64, 112, 52, 8, "#000000", 0, .15)
    for (x, y, r) in ((36, 86, 26), (92, 86, 26), (64, 66, 32), (64, 98, 30)):
        o += C(x, y, r, "#3f7a62", 4)
    o += P("M 34 64 Q 64 30 96 62 Q 84 58 76 66 Q 64 56 52 66 Q 44 58 34 64 Z", "#ffffff", 3)
    o += P("M 14 84 Q 30 66 48 80 Q 40 82 34 88 Q 24 82 14 84 Z", "#ffffff", 3) + P("M 80 80 Q 98 64 114 84 Q 104 82 96 88 Q 88 82 80 80 Z", "#ffffff", 3)
    return o


def bush_rock():
    o = E(64, 112, 52, 8, "#000000", 0, .3)
    o += P("M 14 108 L 22 70 L 48 48 L 80 44 L 108 66 L 116 108 Z", "#3a2a26", 4)
    o += P("M 30 104 L 38 76 L 58 62 L 70 80 L 60 104 Z", "#4e3a32", 3)
    o += L("M 60 64 L 72 86 L 66 100", "#ff8a2a", 3) + L("M 88 60 L 96 84", "#ff8a2a", 3)
    return o


def bush_sand():
    o = E(64, 112, 52, 8, "#000000", 0, .2)
    o += P("M 12 108 L 20 78 L 44 60 L 56 34 L 84 40 L 104 70 L 116 108 Z", "#d4a35c", 4)
    o += L("M 26 90 L 100 88 M 30 74 L 92 72", "#b8823e", 3) + P("M 56 36 L 84 42 L 74 56 L 52 50 Z", "#e8bf7a", 3)
    return o


# ---------------------------------------------------------------- the stalking cat (256 x 128: two frames)
def stalk_cat(frame):
    FUR, FUR2, PINK = "#f0a24a", "#d07e2c", "#ffb7b7"
    ox = frame * 128
    o = '<g transform="translate(%d 0)">' % ox
    k = 3 if frame == 0 else -3
    # tail
    o += L("M 26 82 Q 6 70 12 46 Q 16 36 24 40", INK, 13) + L("M 26 82 Q 6 70 12 46 Q 16 36 24 40", FUR, 8)
    # back legs, body low to the ground
    o += E(38 + k, 98, 9, 14, FUR2, 4) + E(84 - k, 100, 8, 12, FUR2, 4)
    o += E(60, 84, 38, 18, FUR, 5)
    o += E(46 - k, 102, 8, 12, FUR, 4) + E(92 + k, 102, 8, 12, FUR, 4)
    for x in (44, 56, 68):
        o += L("M %d 70 Q %d 78 %d 86" % (x, x + 2, x), FUR2, 4)
    # head, low and forward, ears flat
    o += P("M 96 66 L 98 48 L 108 60 Z", FUR, 4) + P("M 112 62 L 120 48 L 122 66 Z", FUR, 4)
    o += C(108, 76, 17, FUR, 5)
    o += E(116, 80, 7, 5, "#fff3e0", 0)
    o += E(103, 73, 3.2, 4.2, INK, 0) + E(115, 73, 3.2, 4.2, INK, 0)
    o += C(104, 72, 1.2, "#ffffff", 0) + C(116, 72, 1.2, "#ffffff", 0)
    o += P("M 109 79 L 113 79 L 111 82 Z", PINK, 1.5)
    o += L("M 120 80 L 128 78 M 120 83 L 128 84", INK, 1.5)
    o += "</g>"
    return o


# ---------------------------------------------------------------- small sprites (64 x 64)
def mark():
    o = ""
    for k in range(12):
        a0 = k * 30
        a1 = a0 + 16
        r = 26
        x0, y0 = 32 + r * math.cos(math.radians(a0)), 32 + r * math.sin(math.radians(a0))
        x1, y1 = 32 + r * math.cos(math.radians(a1)), 32 + r * math.sin(math.radians(a1))
        o += L("M %.1f %.1f A %d %d 0 0 1 %.1f %.1f" % (x0, y0, r, r, x1, y1), "#ffffff", 5)
    o += paw_print(32, 34, 0.42, "#ffffff", None, 0)
    return o


def bubbles():
    o = P("M 8 6 L 56 6 Q 60 6 60 10 L 60 42 Q 60 46 56 46 L 38 46 L 32 58 L 26 46 L 8 46 Q 4 46 4 42 L 4 10 Q 4 6 8 6 Z", "#ffd24a", 4)
    o += R(28, 12, 8, 20, 3, INK, 0) + C(32, 38, 4, INK, 0)
    q = P("M 72 6 L 120 6 Q 124 6 124 10 L 124 42 Q 124 46 120 46 L 102 46 L 96 58 L 90 46 L 72 46 Q 68 46 68 42 L 68 10 Q 68 6 72 6 Z", "#ffffff", 4)
    q += L("M 88 18 Q 88 10 96 10 Q 104 10 104 18 Q 104 24 96 26 L 96 31", INK, 5) + C(96, 38, 3.5, INK, 0)
    return o + q


def snare():
    o = R(29, 20, 6, 38, 2, "#8a5a34", 3) + P("M 26 22 L 32 10 L 38 22 Z", "#8a5a34", 3)
    o += E(32, 46, 22, 9, "none", 0) + L("M 12 46 A 20 8 0 1 0 52 46 A 20 8 0 1 0 12 46", INK, 6) + L("M 12 46 A 20 8 0 1 0 52 46 A 20 8 0 1 0 12 46", "#d8b27a", 3)
    o += L("M 32 26 Q 40 34 46 40", INK, 5) + L("M 32 26 Q 40 34 46 40", "#d8b27a", 2.5)
    return o


def cross():
    """a wrong print on the trail: a red cross"""
    o = ""
    for d in ("M 16 16 L 48 48", "M 48 16 L 16 48"):
        o += L(d, INK, 15)
    for d in ("M 16 16 L 48 48", "M 48 16 L 16 48"):
        o += L(d, "#e0453a", 8) + L(d, "#ff8a7a", 2.5, .8)
    return o


def wind():
    o = L("M 6 34 Q 22 22 38 32 Q 50 40 54 32", INK, 9) + L("M 6 34 Q 22 22 38 32 Q 50 40 54 32", "#e8f6ff", 5)
    o += P("M 46 22 L 60 32 L 46 42 Z", "#e8f6ff", 3)
    o += L("M 10 46 Q 22 40 32 46", INK, 6) + L("M 10 46 Q 22 40 32 46", "#e8f6ff", 3)
    o += L("M 12 20 Q 20 16 28 20", INK, 6) + L("M 12 20 Q 20 16 28 20", "#e8f6ff", 3)
    return o


def knife():
    o = P("M 10 54 L 22 42 L 28 48 L 16 60 Q 10 60 10 54 Z", "#7a4a26", 3)
    o += R(20, 38, 12, 5, 2, "#c9a24a", 2.5)
    o += P("M 26 40 Q 44 14 58 6 Q 52 24 30 46 Z", "#dfe6ee", 3.5) + L("M 30 40 Q 44 22 54 12", "#ffffff", 2, .9)
    return o


def spoor():
    return paw_print(32, 34, 0.62, "#e08a3a", "#ffd08a", 4)


def plaque():
    o = P("M 10 8 L 54 8 L 56 40 Q 32 62 8 40 Z", "#9a6236", 4)
    o += P("M 16 14 L 48 14 L 49 38 Q 32 54 15 38 Z", "#c88a52", 2.5)
    o += C(32, 10, 3, "#e8c25a", 2)
    return o


def plinth():
    o = R(14, 30, 36, 30, 3, "#b8aa94", 4) + R(10, 24, 44, 10, 3, "#d2c6b0", 4) + R(10, 56, 44, 6, 2, "#9a8c76", 3)
    o += L("M 20 40 L 44 40 M 20 48 L 44 48", "#9a8c76", 2)
    return o


def banner():
    o = R(30, 4, 5, 124, 2, "#6a4428", 3) + C(32, 6, 5, GOLD, 3)
    o += P("M 6 14 L 58 14 L 58 92 L 32 108 L 6 92 Z", "#2f6a3a", 4)
    o += P("M 12 20 L 52 20 L 52 88 L 32 100 L 12 88 Z", "#3d8a4a", 0)
    o += P("M 20 40 Q 32 30 44 40 Q 46 58 32 72 Q 18 58 20 40 Z", "#c89a5c", 3)
    o += L("M 26 46 L 38 60 M 38 46 L 26 60", "#7a4a26", 2.5)
    o += L("M 6 14 L 58 14", GOLD, 4)
    return o


# the Lodge Patronage banner as a back effect behind the cat (256 x 256, Art/fx_hunt_banner.tga): two
# upright poles, each flying the Lodge's green banner with its crossed skinning knives, a pelt tied
# below. Upright poles, so it never looks like the guilds' crossed banners (tools/make_guild_art.py).
def fx_banner():
    o = ""
    for side in (-1, 1):
        x = 128 + side * 92
        o += R(x - 4, 14, 8, 232, 3, "#6a4428", 4) + L("M %d 20 L %d 236" % (x - 1, x - 1), "#9a6a3c", 2)
        o += C(x, 14, 7, GOLD, 3) + C(x - 2, 12, 2.4, "#fff3b0", 0)
        bx = x - 30
        o += L("M %d 30 L %d 30" % (bx - 2, bx + 62), INK, 9) + L("M %d 30 L %d 30" % (bx - 2, bx + 62), "#9a6a3c", 4.5)
        o += P("M %d 34 L %d 34 L %d 126 L %d 146 L %d 126 Z" % (bx, bx + 60, bx + 60, bx + 30, bx), "#2f6a3a", 4)
        o += P("M %d 40 L %d 40 L %d 122 L %d 138 L %d 122 Z" % (bx + 6, bx + 54, bx + 54, bx + 30, bx + 6), "#3d8a4a", 0)
        o += L("M %d 34 L %d 34" % (bx, bx + 60), GOLD, 4)
        o += P("M %d 62 Q %d 52 %d 62 Q %d 82 %d 98 Q %d 82 %d 62 Z" % (bx + 16, bx + 30, bx + 44, bx + 46, bx + 30, bx + 14, bx + 16), "#c89a5c", 3)
        o += L("M %d 68 L %d 88 M %d 68 L %d 88" % (bx + 23, bx + 37, bx + 37, bx + 23), "#7a4a26", 3)
        o += C(bx + 30, 78, 2.5, GOLD, 0)
        # a small pelt tied to the pole
        o += P("M %d 168 Q %d 162 %d 168 Q %d 186 %d 204 Q %d 210 %d 204 Q %d 186 %d 168 Z"
               % (x - 14, x, x + 14, x + 17, x + 12, x, x - 12, x - 17, x - 14), "#b07a48", 3)
        o += E(x, 186, 6, 9, "#d6a26a", 0, .8)
        o += L("M %d 170 L %d 170" % (x - 16, x + 16), "#d8b27a", 3)
    return o


# ---------------------------------------------------------------- the pelt on its frame (256 x 256: frame, hide)
def drying_frame():
    W, W2 = "#8a5a34", "#6a4428"
    o = R(14, 18, 14, 224, 4, W, 5) + R(228, 18, 14, 224, 4, W, 5)
    o += R(6, 22, 244, 14, 4, W2, 5) + R(6, 214, 244, 14, 4, W2, 5)
    for (x, y) in ((40, 40), (216, 40), (40, 210), (216, 210), (128, 36), (128, 214), (30, 125), (226, 125)):
        o += L("M %d %d L %d %d" % (x, y, (x * 3 + 128) / 4, (y * 3 + 125) / 4), "#d8b27a", 3)
    return o


def hide():
    d = ("M 52 58 Q 90 46 128 52 Q 166 46 204 58 Q 214 92 206 126 Q 214 160 204 194 Q 166 206 128 200 Q 90 206 52 194 "
         "Q 42 160 50 126 Q 42 92 52 58 Z")
    o = P(d, "#ffffff", 5)
    o += P("M 66 72 Q 128 60 190 72 Q 198 126 190 180 Q 128 192 66 180 Q 58 126 66 72 Z", "#f2ece4", 0)
    for (x, y) in ((86, 96), (150, 84), (170, 150), (100, 160), (128, 124)):
        o += E(x, y, 14, 6, "#e6ded2", 0, .8, 20)
    return o


# ---------------------------------------------------------------- the Hunting Camp (1024 x 256) and patronage pieces
# UI_HuntCamp.lua shows rows 40-216 at 0.85 (870 x 150, the aspect kept): image x = page x / 0.85,
# image y = page y / 0.85 + 40. The page's left 250 (image 0-294) is under the tier text's shade and its
# right 270 (image 699-1016) under the Camp Cache panel, so the plain tent and the kennel stand there and
# the middle is the campfire's (page x 545) with open grass on its left for the Patronage pieces
# (the banner, the striped tent or the pavilion and the trophy plinths, page x 254-500).
CAMP_W = 1024


def camp():
    rng = random.Random(9)
    W = CAMP_W
    o = grad("ns", [("0", "#2a3d6a"), (".7", "#6a5a8a"), ("1", "#e09a6a")], x1="0", y1="0", x2="0", y2="1")
    o += '<rect x="0" y="0" width="%d" height="256" fill="url(#ns)"/>' % W
    for _ in range(52):
        o += C(rng.randint(0, W), rng.randint(36, 120), rng.choice((1, 1.5, 2)), "#ffffff", 0, .8)
    o += C(420, 76, 16, "#fff4d0", 0, .95)
    pts = []
    for k in range(13):
        pts.append((k * W / 12, 150 - 24 * (0.4 + 0.6 * rng.random())))
    d = "M -10 266 L -10 %.1f " % pts[0][1]
    for k in range(1, len(pts)):
        px, py = pts[k - 1]; x, y = pts[k]
        d += "Q %.1f %.1f %.1f %.1f " % ((px + x) / 2, min(py, y) - 7, x, y)
    o += P(d + "L %d 266 Z" % (W + 10), "#3e4a5e", 3)
    for k in range(12):
        o += pine(30 + k * 88 + rng.randint(-10, 10), 156, 0.9, "#2a4a3e")
    o += P("M -10 158 Q %d 146 %d 160 L %d 266 L -10 266 Z" % (W / 2, W + 10, W + 10), "#5a6a3a", 4)
    for _ in range(80):
        x, y = rng.randint(0, W), rng.randint(168, 250)
        o += L("M %d %d L %d %d M %d %d L %d %d" % (x - 3, y, x - 5, y - 6, x + 3, y, x + 5, y - 6), "#46542e", 2, .9)
    # the plain tent (left, under the tier text), the campfire (middle), the kennel and a drying rack (right)
    o += P("M 90 208 L 170 98 L 250 208 Z", "#c8a46a", 5) + P("M 154 208 L 170 132 L 186 208 Z", "#5a3c26", 3)
    o += L("M 170 98 L 170 86", "#6a4428", 4)
    fx, fy = 641, 192
    o += C(fx, fy - 18, 74, "#ffb04a", 0, .12) + C(fx, fy - 18, 44, "#ffc46a", 0, .12)
    o += E(fx, fy + 4, 36, 8, "#3a2a1e", 0, .6)
    for a in (-30, 30, 90, 150, 210):
        r = math.radians(a)
        o += R(fx + math.cos(r) * 20 - 14, fy - 2 + math.sin(r) * 4 - 3, 28, 7, 3, "#7a4a26", 2.5)
    o += P("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (fx - 18, fy - 2, fx - 20, fy - 34, fx, fy - 56, fx + 20, fy - 34, fx + 18, fy - 2), "#ff9a2a", 3)
    o += P("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (fx - 10, fy - 2, fx - 10, fy - 24, fx, fy - 38, fx + 10, fy - 24, fx + 10, fy - 2), "#ffd24a", 0)
    for k in range(5):
        o += C(fx - 14 + k * 7 + rng.randint(-3, 3), fy - 66 - rng.randint(0, 24), 1.6, "#ffd24a", 0, .85)
    kx = 770
    o += R(kx, 150, 96, 56, 4, "#8a5a34", 5) + P("M %d 152 L %d 120 L %d 152 Z" % (kx - 8, kx + 48, kx + 104), "#6a4428", 5)
    o += P("M %d 206 L %d 176 Q %d 160 %d 176 L %d 206 Z" % (kx + 32, kx + 32, kx + 48, kx + 64, kx + 64), "#2a1c14", 3)
    rx = 900
    o += R(rx, 120, 8, 86, 2, "#6a4428", 3) + R(rx + 30, 120, 8, 86, 2, "#6a4428", 3) + R(rx - 4, 124, 46, 6, 2, "#6a4428", 3)
    o += P("M %d 130 L %d 130 L %d 176 L %d 176 Z" % (rx + 4, rx + 36, rx + 32, rx + 8), "#c89a5c", 3)
    return o


def tent_striped():
    o = P("M 20 236 L 128 46 L 236 236 Z", "#e8dcc0", 5)
    for k in range(-3, 4):
        if k % 2 == 0: continue
        x = 128 + k * 26
        o += P("M 128 46 L %d 236 L %d 236 Z" % (x - 13, x + 13), "#b8402e", 0)
    o += L("M 20 236 L 128 46 L 236 236", INK, 5)
    o += P("M 104 236 L 128 110 L 152 236 Z", "#5a3c26", 4) + L("M 128 46 L 128 22", "#6a4428", 5) + P("M 128 22 L 150 30 L 128 38 Z", "#2f6a3a", 3)
    return o


def pavilion():
    o = R(30, 110, 196, 126, 4, "#f2e6c8", 5)
    for k in range(7):
        o += R(30 + k * 28, 110, 14, 126, 0, "#2f6a3a", 0)
    o += L("M 30 110 L 226 110", INK, 4) + R(30, 110, 196, 126, 4, "none", 5)
    o += P("M 16 116 L 128 30 L 240 116 Z", "#2f6a3a", 5) + L("M 22 112 L 128 34 L 234 112", GOLD, 4)
    o += P("M 100 236 Q 100 170 128 160 Q 156 170 156 236 Z", "#3a2a1e", 4)
    o += L("M 128 30 L 128 8", "#6a4428", 5) + P("M 128 8 L 154 16 L 128 24 Z", GOLD, 3)
    for x in (30, 226):
        o += C(x, 112, 6, GOLD, 3)
    return o


# ---------------------------------------------------------------- cosmetics (256-unit cosmetics canvas)
NORMAL = {
    "mane": ("#d9952e", "#f2b84c", "#a8651e"), "claws": ("#f2e6c8", "#8a5a34", "#4cc3c9"),
    "tiger": ("#f08a2a", "#2a1c14", "#fff3e0"), "yeti": ("#c8ccd6", "#9aa2b2", "#f4f6fa"),
    "frost": ("#dde8f6", "#3a5a8a", "#ffffff"), "tooth": ("#f4ead2", "#7a4a26", "#e0464e"),
    "bat": ("#6a4c5a", "#3e2a36", "#d88a9a"), "collar": ("#3a2a26", "#ff7a2a", "#ffd24a"),
    "crest": ("#d9a84c", "#8a6a2e", "#6ac0c8"), "tabard": ("#2f6a3a", "#c89a5c", "#e8c25a"),
}
ALBINO = {
    "mane": ("#f6efe2", "#ffffff", "#e8cfc8"), "claws": ("#ffffff", "#d8c8b8", "#ff9ab0"),
    "tiger": ("#f8f6f2", "#a8b2c4", "#ffffff"), "yeti": ("#ffffff", "#e2ecf8", "#ffffff"),
    "frost": ("#ffffff", "#b8c8dc", "#ffffff"), "tooth": ("#ffffff", "#d8c0a8", "#ff9ab0"),
    "bat": ("#f2ecee", "#d8c8d0", "#ff9ab0"), "collar": ("#e8e4e0", "#7ac8ff", "#e8f6ff"),
    "crest": ("#fbf6ee", "#d8ccb8", "#ff9ab0"),
}


def mane(c):
    a, b, d = c

    def tuft(ang, rb, rt, half, col, lw):
        cx, cy = 128, 104
        r = math.radians(ang)
        def pt(rx, ry, t):
            return cx + math.cos(t) * rx, cy + math.sin(t) * ry
        bx1, by1 = pt(rb[0], rb[1], r - half)
        bx2, by2 = pt(rb[0], rb[1], r + half)
        tx, ty = pt(rt[0], rt[1], r)
        mx1, my1 = pt((rb[0] + rt[0]) / 2, (rb[1] + rt[1]) / 2, r - half * 1.3)
        mx2, my2 = pt((rb[0] + rt[0]) / 2, (rb[1] + rt[1]) / 2, r + half * 1.3)
        return V.P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (bx1, by1, mx1, my1, tx, ty, mx2, my2, bx2, by2), col, lw)

    o = ""
    # back layer of darker tufts, offset half a step
    for k in range(10):
        ang = 14 + k * 16.9
        o += tuft(ang, (52, 16), (84, 52), math.radians(10), d, 4)
    # front layer
    for k in range(11):
        ang = 6 + k * 16.8
        o += tuft(ang, (48, 14), (76, 44), math.radians(9), a, 4)
    # soft collar band under the chin
    o += V.P("M 80 110 Q 128 132 176 110 Q 172 126 128 134 Q 84 126 80 110 Z", b, 3)
    for k in range(5):
        x = 100 + k * 14
        o += V.LN("M %d 128 Q %d 138 %d 146" % (x, x + (x - 128) * 0.15, x + (x - 128) * 0.3), d, 2.5)
    return o


def claws(c):
    bone, cord, bead = c
    o = V.LN("M 84 122 Q 128 156 172 122", V.INK, 5) + V.LN("M 84 122 Q 128 156 172 122", cord, 3)
    for (x, y, rot) in ((106, 140, 20), (128, 146, 0), (150, 140, -20)):
        o += '<g transform="rotate(%d %d %d)">%s</g>' % (rot, x, y, V.P("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (x - 6, y, x - 6, y + 18, x + 2, y + 30, x + 4, y + 14, x + 6, y), bone, 3))
    for x in (96, 117, 139, 160):
        o += V.CI(x, 134 + (abs(x - 128) * -0.2) + 4, 4.5, bead, 2.5)
    return o


def drapes(c, stripes=True, fur=False):
    base, stripe, trim = c
    o = "".join(V.P(p, base, 5) for p in V.DRAPE_OUT) + "".join(V.P(p, V.darker(base, 0.85), 3) for p in V.DRAPE_IN)
    if stripes:
        for side in V.DRAPE_EDGE:
            pts = V.qpts(*side, n=6)
            for (x, y) in pts[1:-1]:
                inward = 14 if x < 128 else -14
                o += V.P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x + (3 if x < 128 else -3), y - 3, x + inward, y + 2, x + inward * 1.6, y + 8,
                                                                                    x + inward * 0.8, y + 4, x + (3 if x < 128 else -3), y + 4), stripe, 0)
    if fur:
        for side in V.DRAPE_EDGE:
            for (x, y) in V.qpts(*side, n=9):
                o += V.CI(x + (3 if x < 128 else -3), y, 6.5, trim, 2.5)
    return o


def tigercape(c): return drapes(c, True, False)
def frostmantle(c): return drapes(c, True, True)


def tooth(c):
    ivory, cord, gem = c
    o = V.LN("M 86 122 Q 128 150 170 122", V.INK, 5) + V.LN("M 86 122 Q 128 150 170 122", cord, 3)
    o += V.P("M 116 140 Q 128 134 140 140 Q 138 170 128 196 Q 118 170 116 140 Z", ivory, 4)
    o += V.LN("M 124 146 Q 124 166 128 184", "#ffffff", 2.5, .9)
    o += V.RC(114, 134, 28, 10, cord, 3, 3) + V.GEM(128, 139, 4.5, gem)
    return o


def collar(c):
    band, glow, hot = c
    o = V.P("M 78 116 Q 128 142 178 116 L 180 132 Q 128 160 76 132 Z", band, 4)
    o += V.LN("M 84 126 Q 128 150 172 126", glow, 3)
    for k in range(6):
        x = 90 + k * 15.2
        y = 132 + (1 - ((x - 128) / 50) ** 2) * 12
        o += V.P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - 5, y - 2, x, y + 12, x + 5, y - 2), "#c8ccd6", 3)
    o += V.CI(128, 148, 7, hot, 3) + V.CI(128, 148, 3, "#ffffff", 0)
    return o


def yetihood(c):
    fur, shade, hi = c
    o = V.P("M 40 132 Q 26 50 128 24 Q 230 50 216 132 Q 206 96 128 86 Q 50 96 40 132 Z", fur, 5)
    for k in range(9):
        x = 52 + k * 19
        o += V.EL(x, 96 + abs(x - 128) * 0.25, 12, 9, fur, 3, (x - 128) * 0.3)
    o += V.P("M 60 52 Q 128 30 196 52 Q 160 44 128 46 Q 96 44 60 52 Z", hi, 0)
    for (x, y) in ((86, 60), (128, 46), (170, 60), (104, 74), (152, 74)):
        o += V.LN("M %d %d Q %d %d %d %d" % (x, y, x + 3, y + 6, x, y + 12), shade, 3)
    return '<g %s><g transform="translate(0 -10)">%s</g></g>' % (V.HEAD_TF, o)


def batears(c):
    skin, dark, inner = c
    o = ""
    for sx in (1, -1):
        def X(x): return 128 + sx * (x - 128)
        o += V.P("M %d 74 Q %d 20 %d -6 Q %d 26 %d 40 Q %d 50 %d 78 Z" % (X(82), X(54), X(40), X(66), X(76), X(80), X(98)), skin, 4)
        o += V.P("M %d 66 Q %d 30 %d 12 Q %d 34 %d 46 Z" % (X(84), X(64), X(52), X(70), X(80)), inner, 0)
    o += V.P("M 60 82 Q 128 56 196 82 L 194 94 Q 128 70 62 94 Z", dark, 4)
    o += V.GEM(128, 74, 5, "#e0464e")
    return '<g %s><g transform="translate(0 -8)">%s</g></g>' % (V.HEAD_TF, o)


def crest(c):
    chitin, dark, gem = c
    o = V.P("M 62 90 Q 70 40 128 30 Q 186 40 194 90 Q 160 76 128 78 Q 96 76 62 90 Z", chitin, 5)
    for k in range(4):
        y = 44 + k * 11
        w = 52 - k * 6 + (3 - k) * 4
        o += V.LN("M %d %d Q 128 %d %d %d" % (128 - w, y + 8, y - 4, 128 + w, y + 8), dark, 3)
    o += V.LN("M 104 34 Q 86 4 66 -8", V.INK, 5) + V.LN("M 104 34 Q 86 4 66 -8", chitin, 2.5)
    o += V.LN("M 152 34 Q 170 4 190 -8", V.INK, 5) + V.LN("M 152 34 Q 170 4 190 -8", chitin, 2.5)
    o += V.GEM(128, 60, 7, gem)
    return '<g %s><g transform="translate(0 -6)">%s</g></g>' % (V.HEAD_TF, o)


def tabard(c):
    cloth, emblem, trim = c
    o = V.P("M 92 120 Q 128 130 164 120 L 170 210 L 86 210 Z", cloth, 4)
    o += V.LN("M 92 122 L 86 210 M 164 122 L 170 210", trim, 3)
    o += V.P("M 110 146 Q 128 136 146 146 Q 150 170 128 190 Q 106 170 110 146 Z", emblem, 3)
    o += V.LN("M 118 154 L 138 176 M 138 154 L 118 176", "#6a4428", 3)
    o += V.LN("M 88 206 L 168 206", trim, 4)
    return o


# art key -> (drawing, palette key, kind)
COS = {
    "hunt_mane": (mane, "mane", "acc"), "hunt_claws": (claws, "claws", "acc"), "hunt_tigercape": (tigercape, "tiger", "back"),
    "hunt_yetihood": (yetihood, "yeti", "head"), "hunt_frostmantle": (frostmantle, "frost", "back"), "hunt_tooth": (tooth, "tooth", "acc"),
    "hunt_batears": (batears, "bat", "head"), "hunt_collar": (collar, "collar", "acc"), "hunt_crest": (crest, "crest", "head"),
}


def render(d, items, w, h=None):
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    for name, fn in items.items():
        open(os.path.join(d, name + ".svg"), "w").write(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d">%s</svg>' % (w, h or w, fn()))
    env = dict(os.environ)
    env.setdefault("NODE_PATH", "/opt/node22/lib/node_modules")
    subprocess.check_call(["node", os.path.join(HERE, "render_svg.js"), d, str(w), str(h or w)], env=env)


def main():
    work = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(prefix="hunt_art_")
    os.makedirs(work, exist_ok=True)
    out = os.path.join(ROOT, "Art", "hunt")
    out_v = os.path.join(ROOT, "Art", "v")
    os.makedirs(out, exist_ok=True)
    n = 0
    bgs = {k: (lambda k=k, z=z: background(k, z)) for k, z in ZONES.items()}
    groups = [("bg", bgs, 512, 256),
              ("camp", {"camp": camp}, CAMP_W, 256),
              ("atlas", {"prints": prints, "stalkcat": lambda: stalk_cat(0) + stalk_cat(1), "bubbles": bubbles}, 256, 128),
              ("cover", {"bush_leaf": bush_leaf, "bush_snow": bush_snow, "bush_rock": bush_rock, "bush_sand": bush_sand, "banner": banner}, 128, 128),
              ("big", {"frame": drying_frame, "hide": hide, "tent": tent_striped, "pavilion": pavilion}, 256, 256),
              ("small", {"wisp": wisp, "mark": mark, "snare": snare, "cross": cross, "wind": wind, "knife": knife, "spoor": spoor, "plaque": plaque, "plinth": plinth}, 64, 64)]
    for gname, items, w, h in groups:
        d = os.path.join(work, gname)
        render(d, items, w, h)
        for name in items:
            write_tga(Image.open(os.path.join(d, name + ".png")).convert("RGBA"), os.path.join(out, name + ".tga")); n += 1
    # bubbles: the atlas is drawn 128 x 64 in a 256 x 128 render; crop it to 128 x 64
    im = Image.open(os.path.join(work, "atlas", "bubbles.png")).convert("RGBA").crop((0, 0, 128, 64))
    write_tga(im, os.path.join(out, "bubbles.tga"))
    # the cosmetics: the cosmetics canvas, cropped onto the 512 canvas of CatVector.lua (tools/setlib.py)
    d = os.path.join(work, "cos")
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    cos = {}
    for art, (fn, pal, kind) in COS.items():
        cos[art] = (fn(NORMAL[pal]), kind)
        cos[art + "_w"] = (fn(ALBINO[pal]), kind)
    cos["hunt_tabard"] = (tabard(NORMAL["tabard"]), "chest")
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
    with open(os.path.join(ROOT, "HuntArt.lua"), "w") as f:
        f.write("-- Generated by tools/make_hunt_art.py. Do not edit by hand: change the drawing there and run it again.\n")
        f.write("-- The Rare Hunt's cosmetics (nine trophies, their Albino versions, the Lodge Huntmaster's Tabard): texture, x, y, w, h (512 canvas), used u, v, kind\n")
        f.write("local ADDON, TCF = ...\nlocal V = TCF.VEC\n")
        f.write("\n".join(lines) + "\n")
    n += fx_art(work)
    print("rare hunt art: %d files" % n)


def cross_art(work):
    """the wrong-print cross alone: python3 -c 'import make_hunt_art as m; m.cross_art("/tmp/x")'"""
    d = os.path.join(work, "cross")
    render(d, {"cross": cross}, 64, 64)
    write_tga(Image.open(os.path.join(d, "cross.png")).convert("RGBA"), os.path.join(ROOT, "Art", "hunt", "cross.tga"))
    return 1


def camp_art(work):
    """the Hunting Camp alone: python3 -c 'import make_hunt_art as m; m.camp_art("/tmp/x")'"""
    d = os.path.join(work, "camp")
    render(d, {"camp": camp}, CAMP_W, 256)
    write_tga(Image.open(os.path.join(d, "camp.png")).convert("RGBA"), os.path.join(ROOT, "Art", "hunt", "camp.tga"))
    return 1


def fx_art(work):
    """the Patronage banner's back effect alone: python3 -c 'import make_hunt_art as m; m.fx_art("/tmp/x")'"""
    d = os.path.join(work, "fx")
    render(d, {"fx_hunt_banner": fx_banner}, 256, 256)
    write_tga(Image.open(os.path.join(d, "fx_hunt_banner.png")).convert("RGBA"), os.path.join(ROOT, "Art", "fx_hunt_banner.tga"))
    return 1


if __name__ == "__main__":
    main()
