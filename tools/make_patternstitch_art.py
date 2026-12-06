"""Pattern Stitch art (UI_PatternStitch.lua, PatternStitch.lua): the cutting table, a bolt of cloth
(pale, tinted per cloth in the game), the needle and the Silver Thimble needle, a pin, a glint, the
Workroom backdrop and small icons (thimble, spool of gold thread, bolt, kitten, finishing seam,
monogram crest, and the Mage, Priest and Warlock crests), the Chalk Dust tap effect sprite and two cosmetics: the Tailor's Measuring Tape
(accessory) and the Royal Pincushion Cap (head), drawn in the cosmetics canvas of
tools/vector_items.py like every other cartoon piece.
Same flat sticker style with thick dark outlines (INK) as the Casino, the mini-game kit and the cat.
Drawn as SVG, rendered by tools/render_svg.js (headless Chromium) and written as .tga by PIL.
usage: python3 tools/make_patternstitch_art.py [work_dir]
  -> Art/patternstitch/<name>.tga, Art/v/t_ps_chalk.tga, Art/v/k_ps_*_f.tga, Art/ps_*.tga (the old
     pixel cat's fallback) and PatternStitchArt.lua (the cosmetics' drawing data)
"""
import math, os, random, shutil, subprocess, sys, tempfile
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from make_art import write_tga
from make_casino_art import P, L, C, E, R, shine, star, INK, GOLD, GOLD2
import vector_items as V
import setlib

WOOD, WOOD2, WOOD3, WOOD4 = "#c88a52", "#dca169", "#9a6236", "#7a4a28"
SILVER, SILVER2 = "#e9edf5", "#a9b2c4"


def grad(gid, stops, kind="linear", **kw):
    s = "".join('<stop offset="%s" stop-color="%s" stop-opacity="%s"/>' % (st + ("1",) if len(st) == 2 else st) for st in stops)
    attrs = " ".join('%s="%s"' % (k, v) for k, v in kw.items())
    tag = "linearGradient" if kind == "linear" else "radialGradient"
    return '<defs><%s id="%s" %s>%s</%s></defs>' % (tag, gid, attrs, s, tag)


# ---------------------------------------------------------------- the cutting table (512 x 512, shown 640 x 440)
def table():
    rng = random.Random(7)
    o = R(4, 4, 504, 504, 26, WOOD, 8)
    # planks with grain
    for k in range(1, 6):
        y = 4 + k * 84
        o += L("M 10 %d L 502 %d" % (y, y), WOOD4, 4, .7)
    for k in range(6):
        y0 = 4 + k * 84
        for _ in range(5):
            y = y0 + rng.randint(12, 72)
            x0 = rng.randint(10, 300); x1 = x0 + rng.randint(80, 200)
            o += L("M %d %d Q %d %d %d %d" % (x0, y, (x0 + x1) // 2, y + rng.choice((-4, 4)), x1, y), rng.choice((WOOD2, WOOD3)), 3, .55)
        kx = rng.randint(40, 470); ky = y0 + rng.randint(25, 60)
        o += E(kx, ky, 9, 5, WOOD3, 2.5, .8) + E(kx, ky, 4, 2, WOOD4, 0, .8)
    # a brass ruler along the top edge, with ticks
    o += R(18, 14, 476, 30, 6, "#e8c25a", 5)
    for k in range(0, 47):
        x = 26 + k * 10
        h = 12 if k % 5 == 0 else 6
        o += L("M %d 18 L %d %d" % (x, x, 18 + h), INK, 2 if k % 5 == 0 else 1.4, .85)
    o += L("M 24 38 L 488 38", "#fff4c0", 2, .6)
    # corners: a chalk block, a spool of thread, scissors, a pincushion
    o += P("M 30 470 L 70 452 L 84 476 L 44 494 Z", "#f6f2ea", 4) + L("M 40 476 L 72 462", "#ffffff", 3, .8)
    o += R(440, 440, 44, 14, 4, "#c99a62", 4) + R(446, 454, 32, 30, 3, "#d6506a", 4) + R(440, 482, 44, 14, 4, "#c99a62", 4)
    for y in (460, 467, 474):
        o += L("M 446 %d L 478 %d" % (y, y), "#a83048", 1.6, .7)
    o += L("M 478 470 Q 500 474 494 500", "#d6506a", 3)
    # scissors at the bottom, between the chalk and the spool
    sc = E(340, 486, 11, 8, "none", 5, 1, -10) + E(340, 486, 11, 8, "none", 3, 1, -10).replace(INK, "#c0392b")
    sc += E(352, 500, 11, 8, "none", 5, 1, 10) + E(352, 500, 11, 8, "none", 3, 1, 10).replace(INK, "#c0392b")
    sc += P("M 348 488 L 410 476 L 412 480 L 352 494 Z", SILVER, 3) + P("M 356 496 L 414 486 L 414 490 L 358 500 Z", SILVER2, 3)
    o += sc
    # a tomato pincushion at the top left
    o += C(44, 80, 20, "#e0464e", 4) + P("M 32 64 Q 44 54 56 64 Q 48 60 44 66 Q 40 60 32 64 Z", "#4fa04a", 3)
    for x, y, c in ((38, 70, "#ffe14d"), (52, 76, "#4db8ff"), (44, 90, "#ffffff")):
        o += L("M %d %d L %d %d" % (x, y, x - 8, y - 14), SILVER2, 2) + C(x - 8, y - 14, 3.2, c, 2)
    o += shine(36, 76, 5, 3, -30, .6)
    return o


# ---------------------------------------------------------------- a bolt of cloth, laid out (512 x 256, shown 560 x 300)
def cloth():
    # pinked edges (a zigzag, as cut with pinking shears), a soft weave and a fold shadow
    pts = []
    n = 48
    for k in range(n + 1):
        x = 10 + k * (492 / n)
        pts.append("%.1f %.1f" % (x, 10 if k % 2 == 0 else 16))
    for k in range(1, 23):
        y = 10 + k * (236 / 23)
        pts.append("%.1f %.1f" % (502 if k % 2 == 0 else 496, y))
    for k in range(n, -1, -1):
        x = 10 + k * (492 / n)
        pts.append("%.1f %.1f" % (x, 246 if k % 2 == 0 else 240))
    for k in range(22, 0, -1):
        y = 10 + k * (236 / 23)
        pts.append("%.1f %.1f" % (10 if k % 2 == 0 else 16, y))
    edge = "M " + " L ".join(pts) + " Z"
    o = '<defs><clipPath id="cl"><path d="%s"/></clipPath></defs>' % edge
    o += P(edge, "#f4f1ea", 5)
    w = ""
    for x in range(14, 500, 6):
        w += L("M %d 10 L %d 246" % (x, x), "#d8d2c6", 1.2, .55)
    for y in range(12, 246, 6):
        w += L("M 10 %d L 502 %d" % (y, y), "#e3ddd2", 1.2, .5)
    w += '<rect x="10" y="190" width="492" height="56" fill="#b8b0a0" opacity=".18"/>'
    w += '<rect x="10" y="10" width="492" height="18" fill="#ffffff" opacity=".25"/>'
    o += '<g clip-path="url(#cl)">%s</g>' % w
    return o


# ---------------------------------------------------------------- the needle (64 x 64): the tip at the bottom left
def needle(silver=False):
    body = grad("n", [("0", "#ffffff"), ("1", SILVER2 if not silver else "#9fb7d8")], x1="0", y1="0", x2="1", y2="1")
    o = body + P("M 50 6 C 57 4 61 10 58 16 L 8 58 L 5 56 L 4 53 Z", "url(#n)", 3)
    o += E(52, 11, 2.2, 4.6, INK, 0, 1, 45)
    o += L("M 47 14 L 14 50", "#ffffff", 1.6, .85)
    if silver:
        # a little silver thimble riding on the needle's eye end
        o += P("M 40 18 Q 40 6 52 4 Q 62 8 60 20 Q 52 26 40 18 Z", "#d7e2f2", 3)
        for x, y in ((46, 12), (51, 9), (55, 13), (50, 16), (45, 17), (56, 18)):
            o += C(x, y, 1.1, "#8fa2c0", 0)
        o += P(star(4, 6, 1.6, 14, 14), "#fff7b0", 1.6)
    return o


def pin():
    """a dressmaker's pin: a pale round head (tinted in the game) on a silver shank (32 x 32)"""
    return L("M 12 12 L 27 27", INK, 4) + L("M 12 12 L 27 27", "#dfe4ee", 2) + C(11, 11, 7, "#f4f4f4", 3) + shine(8.5, 8.5, 2.6, 1.6, -40, .9)


def glint():
    o = grad("gl", [("0", "#ffffff", "1"), (".45", "#fff2a0", ".8"), ("1", "#ffcf3f", "0")], "radial")
    return '<rect width="32" height="32" fill="url(#gl)"/>' + P(star(4, 13, 3.2, 16, 16), "#fff6b8", 1.8) + C(16, 16, 2.4, "#ffffff", 0)


def needle_hole():
    """where the needle starts: a pale ring (tinted green in the game) (32 x 32)"""
    return C(16, 16, 11, "none", 4) .replace(INK, "#ffffff") + C(16, 16, 11, "none", 1.6)


# ---------------------------------------------------------------- icons (64 x 64)
def thimble():
    o = grad("t", [("0", "#f4f7fb"), ("1", "#9aa7bd")], x1="0", y1="0", x2="1", y2="0")
    o += P("M 16 54 L 14 30 Q 14 8 32 8 Q 50 8 50 30 L 48 54 Q 32 60 16 54 Z", "url(#t)", 4)
    for row in range(4):
        y = 16 + row * 8
        for k in range(-3, 4):
            x = 32 + k * 5 + (2.5 if row % 2 else 0)
            if abs(x - 32) < 14 - (2 if row == 0 else 0):
                o += C(x, y, 1.5, "#6f7d96", 0)
    o += P("M 14 50 Q 32 58 50 50 L 50 56 Q 32 63 14 56 Z", GOLD, 3) + shine(22, 22, 3, 7, 0, .8)
    return o


def spool():
    o = P("M 12 10 L 52 10 L 48 18 L 16 18 Z", "#c99a62", 3)
    o += grad("s", [("0", "#ffe27a"), ("1", "#d99a14")], x1="0", y1="0", x2="1", y2="0")
    o += P("M 18 18 L 46 18 L 46 46 L 18 46 Z", "url(#s)", 3)
    o += "".join(L("M 18 %d L 46 %d" % (y - 2, y + 1), "#b77a0a", 1.6, .7) for y in (24, 30, 36, 42))
    o += P("M 12 54 L 52 54 L 48 46 L 16 46 Z", "#c99a62", 3)
    o += L("M 46 32 C 56 34 60 44 54 52", INK, 3.4) + L("M 46 32 C 56 34 60 44 54 52", "#ffd24a", 1.8)
    o += P(star(4, 7, 2, 12, 34), "#fff6b8", 1.6) + shine(24, 26, 2, 6, 0, .7)
    return o


def bolt():
    """a bolt of cloth on its board"""
    o = P("M 8 22 L 44 10 L 58 18 L 22 30 Z", "#f0e4ff", 3)
    o += P("M 8 22 L 22 30 L 22 54 L 8 46 Z", "#b88ae8", 3) + P("M 22 30 L 58 18 L 58 42 L 22 54 Z", "#9b6bd8", 3)
    for k in range(4):
        y = 34 + k * 5
        o += L("M 24 %d L 56 %d" % (y, y - 11), "#7a4bc4", 1.6, .7)
    o += P("M 30 26 L 50 19 L 50 23 L 30 30 Z", "#ffd24a", 2)
    return o


def seam():
    """a Finishing Seam: a neat running stitch on a cloth swatch with a gold knot"""
    o = P("M 6 14 L 58 8 L 56 52 L 8 58 Z", "#f4ecda", 3)
    for k in range(6):
        x0 = 10 + k * 8
        o += L("M %d %d L %d %d" % (x0, 36 - k * 0.6, x0 + 5, 35 - k * 0.6), "#3aa05a", 3.4)
    o += C(56, 31, 4.5, GOLD, 2.4) + L("M 56 34 Q 58 44 52 50", GOLD2, 2)
    return o


def kitten():
    """an apprentice kitten with a ball of yarn"""
    o = C(46, 46, 11, "#e86a8a", 3) + L("M 38 42 Q 46 38 54 44 M 40 50 Q 48 46 54 52", "#b8405e", 1.6) + L("M 36 50 Q 26 58 14 56", "#e86a8a", 2.2)
    o += P("M 10 52 Q 8 30 22 26 L 20 12 L 28 22 L 36 22 L 42 12 L 42 28 Q 50 38 40 52 Z", "#f5a04a", 3)
    o += E(24, 36, 2.2, 3, INK, 0) + E(36, 36, 2.2, 3, INK, 0) + P("M 28 41 L 32 41 L 30 43 Z", "#ff9fb2", 1.4)
    o += L("M 22 44 Q 30 48 38 44", INK, 1.6)
    return o


def crest():
    """the Monogram crest: a shield with a chevron, embroidered"""
    o = P("M 32 6 L 54 14 Q 56 40 32 58 Q 8 40 10 14 Z", "#5b8ae0", 3.5)
    o += P("M 14 34 L 32 20 L 50 34 L 50 42 L 32 28 L 14 42 Z", GOLD, 2.6)
    o += L("M 32 10 L 50 16 Q 52 38 32 53 Q 12 38 14 16 Z", "#ffffff", 1.4, .6)
    return o


def _shield(fill, rim):
    o = P("M 32 6 L 54 14 Q 56 40 32 58 Q 8 40 10 14 Z", fill, 3.5)
    o += L("M 32 10 L 50 16 Q 52 38 32 53 Q 12 38 14 16 Z", rim, 1.4, .6)
    return o


def crest_mage():
    """the Mage's Monogram crest: an arcane star on a deep blue shield"""
    o = _shield("#3b4fb8", "#a8c8ff")
    o += P(star(4, 15, 4.5, 32, 30), "#bfe6ff", 2.6)
    o += P(star(4, 6, 2, 32, 30), "#ffffff", 0)
    for x, y in ((20, 20), (45, 22), (24, 44), (42, 42)):
        o += C(x, y, 1.6, "#ffffff", 0)
    return o + shine(24, 18, 5, 3, -30, .45)


def crest_priest():
    """the Priest's Monogram crest: a holy sun and its beam of light on a white shield"""
    o = _shield("#f2eee2", "#ffffff")
    o += P("M 29 32 L 35 32 L 39 48 L 25 48 Z", "#ffe680", 0, .75)
    for a in range(0, 360, 45):
        x0, y0 = 32 + 11 * math.cos(math.radians(a)), 24 + 11 * math.sin(math.radians(a))
        x1, y1 = 32 + 16 * math.cos(math.radians(a)), 24 + 16 * math.sin(math.radians(a))
        o += L("M %.1f %.1f L %.1f %.1f" % (x0, y0, x1, y1), GOLD2, 2.6)
    o += C(32, 24, 8.5, GOLD, 2.6) + C(32, 24, 4, "#fff6c8", 0)
    return o + shine(24, 18, 5, 3, -30, .5)


def crest_warlock():
    """the Warlock's Monogram crest: fel horns over a shadow crown on a violet shield"""
    o = _shield("#4a2466", "#c79bff")
    o += P("M 18 16 Q 16 34 32 38 Q 48 34 46 16 Q 42 30 32 31 Q 22 30 18 16 Z", "#e8dcc4", 2.6)
    o += P("M 22 46 L 24 38 L 28 43 L 32 36 L 36 43 L 40 38 L 42 46 Z", "#2a1238", 2.4)
    o += P("M 32 18 Q 27 24 30 29 Q 32 31 34 29 Q 37 24 32 18 Z", "#7dff5a", 1.8)
    return o + shine(24, 18, 5, 3, -30, .4)


def lens():
    o = C(26, 26, 16, "#d8f0ff", 4) + C(26, 26, 11, "none", 2).replace(INK, "#ffffff") + L("M 38 38 L 56 56", INK, 9) + L("M 38 38 L 56 56", "#b07a44", 5)
    return o + P(star(4, 6, 1.6, 26, 26), "#fff2a0", 1.4)


# ---------------------------------------------------------------- the Workroom backdrop (512 x 256)
def workroom():
    o = R(0, 0, 512, 256, 0, "#5a3c5e", 0)
    # wallpaper stripes
    for x in range(0, 512, 32):
        o += '<rect x="%d" y="0" width="16" height="196" fill="#634468"/>' % x
    # a window with moonlight
    o += R(196, 20, 120, 110, 10, "#20305a", 6) + L("M 256 24 L 256 126 M 200 76 L 312 76", "#8a5634", 6)
    o += C(284, 46, 10, "#fff6c8", 0) + C(288, 43, 9, "#20305a", 0)
    for x, y in ((214, 40), (230, 100), (296, 106), (220, 64)):
        o += C(x, y, 1.6, "#ffffff", 0, .8)
    # shelves with bolts and spools
    for y in (60, 132):
        o += R(14, y, 168, 12, 3, WOOD, 4) + R(330, y, 168, 12, 3, WOOD, 4)
    cols = ["#d9534f", "#5bc0de", "#f0ad4e", "#9b6bd8", "#5cb85c", "#e86a8a", "#f4f1ea", "#3f6fb8"]
    for i in range(5):
        c = cols[i]
        o += R(22 + i * 31, 24, 26, 36, 4, c, 3.5) + L("M %d 30 L %d 54" % (30 + i * 31, 30 + i * 31), "#ffffff", 2, .35)
        c2 = cols[(i + 3) % len(cols)]
        o += R(338 + i * 31, 24, 26, 36, 4, c2, 3.5) + L("M %d 30 L %d 54" % (346 + i * 31, 346 + i * 31), "#ffffff", 2, .35)
    for i in range(6):
        c = cols[(i + 5) % len(cols)]
        x = 24 + i * 26
        o += R(x, 104, 18, 4, 2, "#c99a62", 2.5) + R(x + 2, 108, 14, 18, 2, c, 2.5) + R(x, 126, 18, 4, 2, "#c99a62", 2.5)
        c = cols[(i + 2) % len(cols)]
        x = 340 + i * 26
        o += R(x, 104, 18, 4, 2, "#c99a62", 2.5) + R(x + 2, 108, 14, 18, 2, c, 2.5) + R(x, 126, 18, 4, 2, "#c99a62", 2.5)
    # a dress form in the middle and the floor
    o += R(0, 196, 512, 60, 0, WOOD3, 0)
    for x in range(0, 512, 64):
        o += L("M %d 196 L %d 256" % (x, x - 20), WOOD4, 3, .6)
    o += L("M 0 196 L 512 196", INK, 5)
    o += P("M 236 150 Q 226 118 236 96 Q 256 86 276 96 Q 286 118 276 150 Q 256 160 236 150 Z", "#c9a8ff", 4)
    o += L("M 256 150 L 256 200 M 236 204 L 276 204", "#8a5634", 6) + L("M 240 112 Q 256 120 272 112", GOLD, 3)
    return o


# ---------------------------------------------------------------- the Chalk Dust tap effect (64 x 64, white: tinted by the item)
def chalk_tap():
    o = grad("cd", [("0", "#ffffff", ".95"), (".6", "#ffffff", ".45"), ("1", "#ffffff", "0")], "radial")
    o += C(26, 34, 16, "url(#cd)", 0) + C(40, 28, 13, "url(#cd)", 0) + C(36, 42, 11, "url(#cd)", 0)
    o += P("M 18 30 L 36 20 L 44 34 L 26 44 Z", "#f6f4ee", 3.5) + L("M 22 32 L 36 24", "#ffffff", 2.4, .9)
    o += P(star(4, 6, 1.6, 50, 16), "#ffffff", 1.6) + C(12, 18, 2.4, "#ffffff", 1.4)
    return o


# ---------------------------------------------------------------- cosmetics (the 256-unit cosmetics canvas)
def tape():
    """the Tailor's Measuring Tape: a yellow tape around the neck, both ends down the chest"""
    Y, Y2 = "#ffd84a", "#e0a21b"
    band = V.P("M 84 122 Q 128 144 172 122 L 174 132 Q 128 156 82 132 Z", Y, 4)
    left = V.P("M 94 132 Q 88 168 96 206 L 112 206 Q 106 170 110 138 Z", Y, 4)
    right = V.P("M 148 138 Q 154 166 148 196 L 164 198 Q 170 166 164 134 Z", Y, 4)
    o = band + left + right
    for k in range(7):
        y = 146 + k * 9
        o += LN_(98 + (y - 132) * -0.02, y, 104, y, 1.8)
    for k in range(6):
        y = 146 + k * 9
        o += LN_(152, y, 158, y, 1.8)
    for k in range(8):
        x = 92 + k * 10
        yy = 128 + (abs(x - 128) * -0.18) + 10
        o += LN_(x, yy - 3, x, yy + 2, 1.6)
    # brass end tips and a tiny "60" on the tip
    o += V.RC(97, 204, 14, 9, "#c9a24a", 2, 3) + V.RC(149, 196, 14, 9, "#c9a24a", 2, 3)
    o += V.LN("M 100 160 L 106 160", "#c0392b", 2.4)
    return o


def LN_(x0, y0, x1, y1, w):
    return V.LN("M %.1f %.1f L %.1f %.1f" % (x0, y0, x1, y1), V.INK, w)


def pincushion():
    """the Royal Pincushion Cap: a plump red velvet pincushion with a gold band, pins and a
    strawberry emery, worn like a cap (head space)"""
    RED, RED2, DK = "#d8344a", "#f0566a", "#a82034"
    o = V.P("M 54 92 Q 46 30 128 22 Q 210 30 202 92 Q 128 78 54 92 Z", RED, 5)
    for x in (88, 128, 168):
        o += V.LN("M %d 30 Q %d 56 %d 86" % (x, x + (x - 128) * .2, x + (x - 128) * .3), DK, 3)
    o += V.EL(98, 44, 16, 8, RED2, 0, -20)
    # gold band with a little crown trim
    o += V.P("M 50 88 Q 128 72 206 88 L 204 104 Q 128 88 52 104 Z", "#ffcf3f", 4)
    for x in (80, 128, 176):
        o += V.P("M %d 84 L %d 70 L %d 84 Z" % (x - 8, x, x + 8), "#ffcf3f", 3)
        o += V.GEM(x, 92, 4.5, "#5bc0de" if x != 128 else "#9b6bd8")
    # pins with coloured heads, stuck in at angles
    for (x, y, dx, dy, c) in ((96, 40, -10, -26, "#ffe14d"), (120, 30, -2, -30, "#5bc0de"), (146, 32, 8, -28, "#ffffff"),
                              (170, 46, 18, -22, "#7ad06a"), (110, 54, -16, -14, "#b98aff")):
        o += V.LN("M %d %d L %d %d" % (x, y, x + dx, y + dy), V.INK, 4) + V.LN("M %d %d L %d %d" % (x, y, x + dx, y + dy), "#dfe4ee", 2)
        o += V.CI(x + dx, y + dy, 6, c, 3)
    # a strawberry emery hanging from the band on a ribbon
    o += V.LN("M 196 98 Q 206 112 204 126", "#4fa04a", 3)
    o += V.P("M 196 126 Q 204 118 212 126 Q 214 140 204 148 Q 194 140 196 126 Z", "#e0464e", 3)
    o += V.P("M 196 126 L 200 120 L 204 124 L 208 120 L 212 126 Z", "#4fa04a", 2.5)
    for x, y in ((201, 132), (207, 134), (204, 140)):
        o += V.CI(x, y, 1, "#ffe14d", 0)
    return o


SMALL = {"pin": pin, "glint": glint, "start": needle_hole}
ICONS = {"needle": needle, "needle_silver": lambda: needle(True), "thimble": thimble, "spool": spool, "bolt": bolt,
         "seam": seam, "kitten": kitten, "crest": crest, "lens": lens,
         "crest_mage": crest_mage, "crest_priest": crest_priest, "crest_warlock": crest_warlock}


def render(d, items, w, h=None):
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    for name, fn in items.items():
        open(os.path.join(d, name + ".svg"), "w").write(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d">%s</svg>' % (w, h or w, fn()))
    env = dict(os.environ)
    env.setdefault("NODE_PATH", "/opt/node22/lib/node_modules")
    subprocess.check_call(["node", os.path.join(HERE, "render_svg.js"), d, str(w), str(h or w)], env=env)


def main():
    work = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(prefix="ps_art_")
    os.makedirs(work, exist_ok=True)
    out = os.path.join(ROOT, "Art", "patternstitch")
    out_v = os.path.join(ROOT, "Art", "v")
    os.makedirs(out, exist_ok=True)
    n = 0
    groups = [("table", {"table": table}, 512, 512), ("cloth", {"cloth": cloth}, 512, 256),
              ("room", {"workroom": workroom}, 512, 256), ("icons", ICONS, 64, 64), ("small", SMALL, 32, 32)]
    for gname, items, w, h in groups:
        d = os.path.join(work, gname)
        render(d, items, w, h)
        for name in items:
            write_tga(Image.open(os.path.join(d, name + ".png")).convert("RGBA"), os.path.join(out, name + ".tga")); n += 1
    d = os.path.join(work, "tap")
    render(d, {"t_ps_chalk": chalk_tap}, 64)
    write_tga(Image.open(os.path.join(d, "t_ps_chalk.png")).convert("RGBA"), os.path.join(out_v, "t_ps_chalk.tga")); n += 1
    # the cosmetics: the cosmetics canvas, cropped onto the 512 canvas of CatVector.lua (tools/setlib.py)
    d = os.path.join(work, "cos")
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    cos = {"ps_tape": (tape(), "acc"),
           "ps_pincushion": ('<g %s><g transform="translate(0 -24)">%s</g></g>' % (V.HEAD_TF, pincushion()), "head")}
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
    with open(os.path.join(ROOT, "PatternStitchArt.lua"), "w") as f:
        f.write("-- Generated by tools/make_patternstitch_art.py. Do not edit by hand: change the drawing there and run it again.\n")
        f.write("-- Pattern Stitch cosmetics (the Tailor's Measuring Tape, the Royal Pincushion Cap): texture, x, y, w, h (512 canvas), used u, v, kind\n")
        f.write("local ADDON, TCF = ...\nlocal V = TCF.VEC\n")
        f.write("\n".join(lines) + "\n")
    print("pattern stitch art: %d files" % n)


if __name__ == "__main__":
    main()
