"""The Claim Journal's art (1.9.0, the endless mine, build step 7; UI_MineJournal.lua), drawn in the camp's flat sticker
style (thick ink outlines, a white shine) with make_casino_art.py's SVG helpers and rendered by tools/render_svg.js.

  curios.tga   1024 x 1024, 16 x 16 cells of 64 px: the 168 curios of MineJournalData.lua in its order (place by place,
               Fossils, Relics, Lore, 2 common, 1 uncommon, 1 rare each), then the Journal itself (168), a Lore page (169),
               an Old Curio (170), the stand (171) and a square picture of each place's Wonder (172 to 185)
  wonders.tga  512 x 512: each place's Wonder drawn big, w x h cells at 32 px a cell, from the top left of a 160 x 96 box
               (3 boxes to a row); the mine draws a dug cell's part of it in the back wall, and the camp the whole of it
  old_curio.tga  64 x 64, the Bag's icon of an Old Curio

Each curio line in MineJournalData.lua names its shape (a drawing below), two colours and a mark (gem, dots, rust, glow,
runes, crack). A theme's finish pages (Gilded, Frosted, Ember) are the same icons, tinted by the screen.

usage: python3 tools/make_mine_art.py --journal
"""
import math, os, re
from make_casino_art import P, L, C, E, R, shine, star, INK, GOLD, GOLD2

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
W = 2.6   # ink width at 64 px


def shade(h, k):
    """h darker (k < 1) or lighter (k > 1, towards white)"""
    h = h.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    if k <= 1:
        r, g, b = r * k, g * k, b * k
    else:
        t = min(1, k - 1)
        r, g, b = r + (255 - r) * t, g + (255 - g) * t, b + (255 - b) * t
    return "#%02x%02x%02x" % (int(max(0, min(255, r))), int(max(0, min(255, g))), int(max(0, min(255, b))))


# ---------------------------------------------------------------- the data (read from MineJournalData.lua)
LINE = re.compile(r'^\s*\{ "((?:[^"\\]|\\.)*)", "([a-z_]+)", "(#[0-9a-f]{6})", "(#[0-9a-f]{6})", "([a-z]*)", "')
WONDER = re.compile(r'^\s*wonder = \{ "([^"]+)", (\d+), (\d+), ')


def journal_data():
    """[(name, shape, c1, c2, mark)] x 168 and [(name, w, h)] x 14, in the file's order"""
    curios, wonders = [], []
    for line in open(os.path.join(ROOT, "MineJournalData.lua"), encoding="utf-8"):
        m = LINE.match(line)
        if m:
            curios.append((m.group(1), m.group(2), m.group(3), m.group(4), m.group(5)))
        w = WONDER.match(line)
        if w:
            wonders.append((w.group(1), int(w.group(2)), int(w.group(3))))
    assert len(curios) == 168, len(curios)
    assert len(wonders) == 14, len(wonders)
    return curios, wonders


# ---------------------------------------------------------------- the shapes (64 x 64, centred about 32, 32)
def s_snail(a, b):
    o = P("M 10 50 Q 8 40 20 40 L 50 40 Q 58 42 56 50 Z", shade(b, 1.35), W)
    o += C(30, 32, 15, a, W)
    o += L("M 30 32 m -9 0 a 9 9 0 1 1 9 9 a 5 5 0 1 1 -5 -5", shade(a, .55), 2.2)
    o += L("M 50 40 L 54 30 M 54 40 L 58 31", INK, 2)
    return o + shine(24, 24, 4, 2)


def s_fern(a, b):
    o = R(10, 8, 44, 48, 6, shade(b, 1.6), W)
    o += L("M 32 50 Q 30 30 34 14", shade(a, .6), 2.6)
    for i, y in enumerate((44, 38, 32, 26, 20)):
        s = 12 - i * 1.6
        o += P("M 32 %d Q %d %d %d %d Q %d %d 32 %d Z" % (y, 32 - s, y - 4, 32 - s - 2, y - 7, 32 - s / 2, y - 2, y - 1), a, 1.6)
        o += P("M 32 %d Q %d %d %d %d Q %d %d 32 %d Z" % (y, 32 + s, y - 4, 32 + s + 2, y - 7, 32 + s / 2, y - 2, y - 1), a, 1.6)
    return o


def s_jaw(a, b):
    o = P("M 8 22 Q 8 46 30 48 Q 50 48 56 40 L 52 34 Q 40 40 28 38 Q 18 36 16 22 Z", a, W)
    for x in (22, 28, 34, 40, 46):
        o += P("M %d 37 L %d 30 L %d 37 Z" % (x - 2, x, x + 2), "#ffffff", 1.6)
    return o + L("M 14 40 Q 26 44 44 44", b, 1.8, .8)


def s_horn(a, b):
    o = P("M 10 50 Q 14 20 50 10 Q 42 22 40 32 Q 30 44 22 54 Z", a, W)
    for t in (0.3, 0.5, 0.7):
        x, y = 10 + 40 * t, 50 - 40 * t
        o += L("M %.0f %.0f l 8 6" % (x - 2, y - 2), b, 1.8, .8)
    return o + shine(36, 22, 5, 2, -40)


def s_candle(a, b):
    o = E(32, 54, 16, 4, shade(a, .7), W)
    o += R(23, 26, 18, 28, 3, a, W)
    o += P("M 24 30 Q 22 40 26 42 Q 28 36 27 30 Z", shade(a, 1.3), 0)
    o += L("M 32 26 L 32 20", INK, 2)
    o += P("M 32 6 Q 40 14 32 20 Q 24 14 32 6 Z", "#ffb43a", 2) + P("M 32 11 Q 35 15 32 18 Q 29 15 32 11 Z", "#fff0a0", 0)
    return o + C(33, 42, 2.4, b, 0)


def s_coin(a, b):
    o = C(32, 32, 22, a, W) + C(32, 32, 16, shade(a, .85), 1.8)
    o += P(star(5, 9, 4, 32, 32), shade(a, 1.3), 1.6)
    return o + shine(24, 22, 6, 3)


def s_horseshoe(a, b):
    o = P("M 14 52 L 14 30 Q 14 10 32 10 Q 50 10 50 30 L 50 52 L 40 52 L 40 30 Q 40 20 32 20 Q 24 20 24 30 L 24 52 Z", a, W)
    for x, y in ((19, 26), (19, 40), (45, 26), (45, 40)):
        o += C(x, y, 1.8, INK, 0)
    return o + L("M 18 16 Q 26 12 30 13", shade(a, 1.4), 1.8, .8)


def s_ring(a, b):
    o = C(32, 38, 17, "none", 7).replace(INK, a) + C(32, 38, 17, "none", 1.6) + C(32, 38, 21, "none", 1.6)
    o += P("M 22 18 L 32 8 L 42 18 L 32 26 Z", b, W) + P("M 28 16 L 32 12 L 36 16 Z", "#ffffff", 0, .7)
    return o


def s_page(a, b):
    o = P("M 14 8 L 44 8 L 52 16 L 52 56 L 14 56 Z", a, W) + P("M 44 8 L 44 16 L 52 16", shade(a, .8), 1.8)
    for y in (22, 29, 36, 43):
        o += L("M 20 %d L %d %d" % (y, 46 - (y % 3) * 4, y), b, 1.8, .8)
    return o


def s_map(a, b):
    o = P("M 8 14 L 22 10 L 42 16 L 56 12 L 56 52 L 42 56 L 22 50 L 8 54 Z", a, W)
    o += L("M 22 10 L 22 50 M 42 16 L 42 56", shade(a, .7), 1.6)
    o += L("M 14 44 Q 22 30 32 34 Q 40 38 46 26", b, 2, .9).replace('stroke-linecap="round"', 'stroke-dasharray="3 3" stroke-linecap="round"')
    return o + L("M 44 22 L 50 28 M 50 22 L 44 28", "#c0392b", 2.4)


def s_carving(a, b):
    o = P("M 16 8 L 30 6 L 48 54 L 34 58 Z", a, W)
    for t in (0.2, 0.35, 0.5, 0.65, 0.8):
        x, y = 23 + 18 * t, 7 + 49 * t
        o += L("M %.0f %.0f l 7 -3" % (x - 3, y), b, 1.8)
    return o


def s_scroll(a, b):
    o = R(14, 14, 36, 36, 2, a, W)
    o += R(10, 10, 44, 8, 4, shade(a, .85), W) + R(10, 46, 44, 8, 4, shade(a, .85), W)
    for y in (26, 32, 38):
        o += L("M 20 %d L 44 %d" % (y, y), shade(a, .55), 1.6, .8)
    return o + C(32, 50, 3.5, b, 1.6)


def s_shell(a, b):
    o = P("M 32 54 L 10 28 Q 14 10 32 10 Q 50 10 54 28 Z", a, W)
    for x in (18, 25, 32, 39, 46):
        o += L("M 32 52 L %d 14" % x, shade(a, .7), 1.6)
    o += P("M 26 54 L 38 54 L 32 60 Z", b, 1.6)
    return o + shine(26, 18, 4, 2)


def s_amber(a, b):
    o = P("M 32 6 Q 54 14 54 34 Q 52 56 32 58 Q 12 56 10 34 Q 10 14 32 6 Z", a, W, .95)
    o += E(32, 34, 7, 10, b, 1.6) + C(32, 22, 4, b, 1.4)
    o += L("M 25 28 L 18 24 M 25 36 L 17 38 M 39 28 L 46 24 M 39 36 L 47 38 M 30 19 L 27 14 M 34 19 L 37 14", INK, 1.4)
    return o + shine(22, 18, 6, 3)


def s_skull(a, b):
    o = P("M 10 30 Q 10 10 32 10 Q 54 10 54 30 Q 54 40 46 42 L 46 52 L 18 52 L 18 42 Q 10 40 10 30 Z", a, W)
    o += E(23, 30, 6, 7, INK, 0) + E(41, 30, 6, 7, INK, 0)
    o += P("M 32 36 L 29 42 L 35 42 Z", INK, 0)
    for x in (24, 30, 36, 42):
        o += L("M %d 46 L %d 52" % (x, x), INK, 1.6)
    return o + shine(22, 18, 5, 2)


def s_ammonite(a, b):
    o = C(32, 32, 24, a, W)
    pts = []
    for k in range(80):
        t = k / 79 * 4.2 * math.pi
        r = 22 * math.exp(-0.19 * t)
        pts.append("%.1f %.1f" % (32 + r * math.cos(t), 32 + r * math.sin(t)))
    o += L("M " + " L ".join(pts), shade(a, .55), 2.2)
    for k in range(12):
        t = k / 12 * 2 * math.pi
        o += L("M %.1f %.1f L %.1f %.1f" % (32 + 14 * math.cos(t), 32 + 14 * math.sin(t), 32 + 22 * math.cos(t), 32 + 22 * math.sin(t)), shade(a, .7), 1.4, .8)
    return o + shine(22, 18, 6, 3)


def s_spoon(a, b):
    o = P("M 30 30 L 14 56 Q 12 60 16 58 L 34 32 Z", a, W)
    o += E(40, 20, 12, 15, a, W, 1, 35) + E(40, 20, 7, 10, shade(a, .8), 0, 1, 35)
    return o + shine(44, 14, 3, 2)


def s_chisel(a, b):
    o = R(26, 6, 12, 26, 3, b, W)
    o += P("M 26 32 L 38 32 L 36 54 L 32 60 L 28 54 Z", a, W)
    return o + L("M 30 36 L 30 52", shade(a, 1.4), 1.6, .8)


def s_bolt(a, b):
    o = P("M 18 10 L 46 10 L 50 20 L 14 20 Z", a, W)
    o += R(26, 20, 12, 34, 2, a, W)
    for y in (26, 32, 38, 44, 50):
        o += L("M 26 %d L 38 %d" % (y, y - 3), shade(a, .6), 1.4)
    return o + C(32, 15, 2.4, b, 0)


def s_crown(a, b):
    o = P("M 10 46 L 8 18 L 20 30 L 32 12 L 44 30 L 56 18 L 54 46 Z", a, W)
    o += R(9, 44, 46, 10, 2, shade(a, .85), W)
    for x in (20, 32, 44):
        o += C(x, 49, 2.6, b, 1.4)
    return o + C(32, 12, 3.4, b, 1.6) + shine(22, 34, 4, 2)


def s_tablet(a, b):
    o = P("M 12 12 Q 32 4 52 12 L 52 56 L 12 56 Z", a, W)
    for y in (22, 30, 38, 46):
        o += L("M 18 %d L 46 %d" % (y, y), b, 2, .85)
    return o


def s_letter(a, b):
    o = R(8, 16, 48, 34, 3, a, W)
    o += L("M 8 16 L 32 36 L 56 16", shade(a, .6), 2)
    return o + C(32, 36, 5.5, b, 1.8) + C(32, 36, 2.4, shade(b, 1.4), 0)


def s_book(a, b):
    o = R(12, 8, 40, 48, 3, a, W) + R(16, 10, 34, 44, 2, shade(a, 1.15), 1.4)
    o += R(12, 8, 7, 48, 2, shade(a, .7), 1.8)
    o += R(26, 22, 18, 12, 2, b, 1.6)
    return o + L("M 50 52 L 50 12", "#f4ead0", 2.4)


def s_coral(a, b):
    o = P("M 28 58 L 30 40 Q 18 34 16 18 M 30 40 Q 40 30 38 14 M 34 44 Q 48 40 50 26", "none", 9).replace(INK, INK)
    o += L("M 28 58 L 30 40 Q 18 34 16 18 M 30 40 Q 40 30 38 14 M 34 44 Q 48 40 50 26", a, 5)
    for x, y in ((16, 18), (38, 14), (50, 26), (24, 28), (44, 34)):
        o += C(x, y, 3, shade(a, 1.3), 1.4)
    return o + E(30, 58, 12, 3, b, 1.6)


def s_leaf(a, b):
    o = P("M 32 6 Q 56 24 34 56 Q 8 26 32 6 Z", a, W)
    o += L("M 32 10 Q 34 34 33 54", shade(a, .6), 1.8)
    for y in (20, 28, 36, 44):
        o += L("M 33 %d L 24 %d M 33 %d L 42 %d" % (y, y - 5, y, y - 5), shade(a, .65), 1.3)
    return o + L("M 33 54 L 34 60", INK, 2) + shine(26, 20, 3, 2)


def s_crab(a, b):
    o = E(32, 38, 16, 11, a, W)
    o += P("M 12 30 Q 4 22 10 14 Q 16 20 14 26 Z", a, 2.2) + P("M 52 30 Q 60 22 54 14 Q 48 20 50 26 Z", a, 2.2)
    o += L("M 18 44 L 10 50 M 20 48 L 14 56 M 46 44 L 54 50 M 44 48 L 50 56", INK, 2)
    o += C(27, 30, 2.4, INK, 0) + C(37, 30, 2.4, INK, 0)
    return o + shine(26, 34, 4, 2)


def s_tooth(a, b):
    o = P("M 20 8 Q 32 4 44 8 Q 42 30 34 56 Q 32 60 30 56 Q 22 30 20 8 Z", a, W)
    return o + L("M 22 14 Q 32 10 42 14", b, 2, .8) + shine(28, 20, 3, 6)


def s_gear(a, b):
    o = ""
    pts = []
    for k in range(16):
        t = k / 16 * 2 * math.pi
        r = 24 if k % 2 == 0 else 18
        pts.append("%.1f %.1f" % (32 + r * math.cos(t), 32 + r * math.sin(t)))
    o += P("M " + " L ".join(pts) + " Z", a, W)
    o += C(32, 32, 7, shade(a, .6), 2)
    return o + shine(24, 22, 4, 2)


def s_brooch(a, b):
    o = E(32, 32, 20, 16, GOLD, W) + E(32, 32, 14, 10, a, 1.8)
    for k in range(8):
        t = k / 8 * 2 * math.pi
        o += C(32 + 17 * math.cos(t), 32 + 13 * math.sin(t), 1.6, GOLD2, 0)
    return o + shine(26, 27, 4, 2)


def s_bottle(a, b):
    o = P("M 26 6 L 38 6 L 38 20 Q 50 26 50 40 L 50 54 Q 50 58 46 58 L 18 58 Q 14 58 14 54 L 14 40 Q 14 26 26 20 Z", a, W, .95)
    o += R(25, 4, 14, 7, 2, "#a07a50", 2) + R(20, 36, 24, 14, 2, b, 1.6)
    return o + shine(22, 30, 3, 7, 0)


def s_compass(a, b):
    o = C(32, 34, 22, a, W) + C(32, 34, 16, "#f4ead0", 1.8)
    o += P("M 32 20 L 36 34 L 32 48 L 28 34 Z", b, 1.4) + P("M 32 20 L 36 34 L 28 34 Z", "#c0392b", 0)
    o += C(32, 34, 2.2, INK, 0) + R(28, 8, 8, 6, 2, a, 2)
    return o


def s_sign(a, b):
    o = R(8, 10, 48, 34, 3, a, W) + L("M 24 44 L 22 58 M 40 44 L 42 58", "#7a5a3a", 3)
    o += L("M 14 20 L 50 20 M 14 28 L 42 28", INK, 2, .8)
    return o + P("M 34 32 Q 42 30 46 38 Q 38 40 34 32 Z", b, 1.4)


def s_fish(a, b):
    o = P("M 8 32 Q 20 14 40 22 L 54 14 L 52 32 L 54 50 L 40 42 Q 20 50 8 32 Z", a, W)
    o += C(17, 29, 2.4, INK, 0)
    for x in (24, 30, 36):
        o += L("M %d 22 Q %d 32 %d 42" % (x, x + 3, x), shade(a, .6), 1.4)
    return o + L("M 14 36 L 20 36", b, 1.6)


def s_bone(a, b):
    o = P("M 18 22 L 42 46", "none", 0)
    o += L("M 18 22 L 44 46", INK, 12) + L("M 18 22 L 44 46", a, 7)
    for x, y in ((14, 24), (20, 16), (44, 50), (50, 42)):
        o += C(x, y, 7, a, W)
    o += L("M 18 22 L 44 46", a, 7)
    return o + shine(28, 30, 5, 1.5, 45)


def s_pipe(a, b):
    o = P("M 8 26 L 34 32 L 34 38 L 8 32 Z", b, 2.2)
    o += P("M 32 26 L 54 26 L 52 50 Q 43 56 34 50 Z", a, W)
    o += E(43, 26, 11, 3.4, shade(a, .5), 2)
    return o + L("M 40 12 Q 44 8 42 4 M 46 16 Q 50 12 48 8", "#cfcfcf", 1.8, .7)


def s_lantern(a, b):
    o = L("M 24 12 Q 32 2 40 12", INK, 2.4)
    o += R(20, 12, 24, 6, 2, a, W) + R(22, 18, 20, 28, 3, "#fff0a0", W, .9) + R(20, 46, 24, 8, 2, a, W)
    o += L("M 27 18 L 27 46 M 37 18 L 37 46", a, 2)
    return o + P("M 32 24 Q 37 32 32 38 Q 27 32 32 24 Z", b, 1.2)


def s_goggles(a, b):
    o = L("M 6 30 Q 32 20 58 30", "#5a3a22", 4)
    o += C(20, 34, 11, a, W) + C(44, 34, 11, a, W)
    o += C(20, 34, 7, b, 1.6) + C(44, 34, 7, b, 1.6) + R(29, 31, 6, 5, 2, a, 1.6)
    return o + shine(17, 31, 2.5, 1.5) + shine(41, 31, 2.5, 1.5)


def s_trilobite(a, b):
    o = E(32, 34, 16, 22, a, W)
    o += P("M 18 22 Q 32 8 46 22 Q 32 26 18 22 Z", shade(a, .85), 2)
    for y in (28, 34, 40, 46, 52):
        o += L("M 19 %d Q 32 %d 45 %d" % (y, y + 2, y), shade(a, .55), 1.4)
    o += L("M 26 24 L 26 54 M 38 24 L 38 54", shade(a, .6), 1.4)
    return o + C(27, 18, 1.6, INK, 0) + C(37, 18, 1.6, INK, 0)


def s_claw(a, b):
    o = P("M 14 56 Q 10 28 34 10 Q 50 4 54 12 Q 38 16 30 30 Q 24 42 26 56 Z", a, W)
    return o + L("M 20 46 Q 22 30 34 20", b, 1.8, .8) + shine(40, 12, 4, 1.5, -20)


def s_idol(a, b):
    o = R(18, 50, 28, 8, 2, shade(a, .7), W)
    o += P("M 22 50 L 20 28 Q 20 8 32 8 Q 44 8 44 28 L 42 50 Z", a, W)
    o += C(27, 22, 2.8, b, 1) + C(37, 22, 2.8, b, 1)
    o += L("M 26 34 Q 32 38 38 34 M 32 40 L 32 48", INK, 1.8)
    return o + shine(26, 14, 3, 2)


def s_disc(a, b):
    o = C(32, 32, 24, a, W) + C(32, 32, 9, shade(a, .85), 1.8) + C(32, 32, 3, INK, 0)
    o += L("M 32 32 m -16 0 a 16 16 0 0 1 16 -16", b, 2, .8)
    return o + shine(22, 18, 6, 3)


def s_runestone(a, b):
    o = P("M 16 58 L 12 22 Q 14 6 32 6 Q 50 6 52 22 L 48 58 Z", a, W)
    o += L("M 26 18 L 26 34 L 34 26 M 38 20 L 32 44 M 22 42 L 42 50", b, 2.6)
    return o + L("M 26 18 L 26 34 L 34 26 M 38 20 L 32 44 M 22 42 L 42 50", "#ffffff", 1, .5)


def s_egg(a, b):
    o = P("M 32 6 Q 52 8 52 36 Q 52 58 32 58 Q 12 58 12 36 Q 12 8 32 6 Z", a, W)
    o += C(24, 26, 3, shade(a, 1.3), 0) + C(38, 40, 4, shade(a, 1.3), 0) + C(40, 22, 2, shade(a, 1.3), 0)
    return o + shine(24, 18, 4, 6, -20)


def s_medal(a, b):
    o = P("M 22 6 L 32 26 L 42 6 L 36 6 L 32 16 L 28 6 Z", b, 2) + P("M 22 6 L 28 6 L 34 22 L 30 26 Z", shade(b, .7), 0)
    o += C(32, 40, 16, a, W) + P(star(5, 10, 4.5, 32, 40), shade(a, 1.35), 1.6)
    return o + shine(25, 33, 4, 2)


def s_cup(a, b):
    o = P("M 14 14 L 44 14 L 42 52 Q 42 56 38 56 L 20 56 Q 16 56 16 52 Z", a, W)
    o += P("M 44 22 Q 58 22 56 36 Q 54 46 43 44", "none", W) + L("M 44 22 Q 58 22 56 36 Q 54 46 43 44", a, 3)
    o += P("M 12 14 Q 16 4 30 8 Q 44 4 46 14 Z", b, 2)
    return o + L("M 20 22 L 20 48", shade(a, 1.35), 2, .8)


def s_key(a, b):
    o = C(18, 22, 11, a, W) + C(18, 22, 4.5, shade(a, .3), 1.6)
    o += R(26, 19, 30, 7, 2, a, W)
    o += R(44, 26, 5, 10, 1, a, 2) + R(51, 26, 5, 7, 1, a, 2)
    return o + shine(14, 17, 3, 2)


def s_hammer(a, b):
    o = R(29, 22, 7, 36, 2, "#8a5a3a", W)
    o += R(12, 8, 40, 16, 3, a, W) + R(12, 8, 8, 16, 2, shade(a, .7), 1.6)
    return o + L("M 22 12 L 48 12", shade(a, 1.4), 1.6, .8) + C(32, 16, 2, b, 0)


def s_feather(a, b):
    o = P("M 50 6 Q 60 30 34 48 Q 20 56 14 52 Q 12 34 30 18 Q 40 8 50 6 Z", a, W)
    o += L("M 10 58 Q 30 36 50 6", shade(a, .55), 2)
    for k in range(5):
        x, y = 22 + k * 6, 44 - k * 8
        o += L("M %d %d l -6 -2 M %d %d l 3 6" % (x, y, x, y), shade(a, .7), 1.2)
    return o + C(42, 20, 3, b, 0, .8)


def s_vertebra(a, b):
    o = E(32, 36, 14, 10, a, W)
    o += P("M 26 28 L 32 6 L 38 28 Z", a, W)
    o += P("M 18 34 L 4 30 L 6 40 L 18 40 Z", a, 2.2) + P("M 46 34 L 60 30 L 58 40 L 46 40 Z", a, 2.2)
    o += E(32, 38, 5, 4, shade(a, .5), 1.4)
    return o + shine(26, 32, 3, 2)


def s_bell(a, b):
    o = P("M 14 48 Q 14 14 32 10 Q 50 14 50 48 Z", a, W)
    o += R(10, 46, 44, 7, 3, shade(a, .8), W) + C(32, 57, 4, b, 2)
    o += R(28, 4, 8, 7, 2, shade(a, .7), 2)
    return o + shine(24, 22, 3, 8, -15)


def s_necklace(a, b):
    o = L("M 10 10 Q 12 40 32 44 Q 52 40 54 10", "#c9b48a", 2)
    for k in range(7):
        t = (k + 0.5) / 7
        x = 10 + 44 * t
        y = 10 + 34 * math.sin(math.pi * t)
        o += C(x, y, 3.4, b, 1.4)
    o += P("M 32 42 L 42 52 L 32 62 L 22 52 Z", a, W)
    return o + shine(29, 48, 2.5, 1.5)


def s_mask(a, b):
    o = P("M 10 14 Q 32 4 54 14 Q 56 40 32 58 Q 8 40 10 14 Z", a, W)
    o += P("M 16 26 Q 22 20 28 26 Q 22 30 16 26 Z", INK, 0) + P("M 36 26 Q 42 20 48 26 Q 42 30 36 26 Z", INK, 0)
    o += L("M 22 42 Q 32 48 42 42", INK, 2.2)
    return o + L("M 14 16 Q 32 8 50 16", b, 2.4)


def s_dagger(a, b):
    o = P("M 32 4 L 38 38 L 26 38 Z", a, W)
    o += R(16, 38, 32, 6, 2, b, W) + R(28, 44, 8, 12, 2, "#5a3a22", 2) + C(32, 58, 3, b, 1.6)
    return o + L("M 32 10 L 32 34", shade(a, 1.5), 1.4, .8)


def s_spectacles(a, b):
    o = C(18, 34, 11, b, W, .55) + C(46, 34, 11, b, W, .55)
    o += C(18, 34, 11, "none", W) + C(46, 34, 11, "none", W)
    o += L("M 29 32 Q 32 28 35 32", INK, 2.4) + L("M 7 32 L 2 26 M 57 32 L 62 26", INK, 2.4)
    return o + shine(14, 30, 3, 2) + shine(42, 30, 3, 2) + L("M 7 34 A 11 11 0 0 1 29 34", a, 2, .9)


def s_root(a, b):
    o = L("M 32 6 Q 28 24 32 36 Q 36 48 26 58 M 32 30 Q 18 34 12 46 M 32 36 Q 46 38 52 52 M 30 18 Q 42 16 48 8", INK, 8)
    o += L("M 32 6 Q 28 24 32 36 Q 36 48 26 58 M 32 30 Q 18 34 12 46 M 32 36 Q 46 38 52 52 M 30 18 Q 42 16 48 8", a, 4.5)
    return o + C(20, 24, 3, b, 1.2) + C(44, 28, 2.4, b, 1.2)


def s_doll(a, b):
    o = P("M 18 56 L 22 34 L 42 34 L 46 56 Z", a, W)
    o += C(32, 22, 12, shade(a, 1.2), W)
    o += C(28, 21, 1.8, INK, 0) + C(36, 21, 1.8, INK, 0) + L("M 29 27 Q 32 29 35 27", INK, 1.4)
    return o + L("M 22 44 L 42 44", b, 2.4)


def s_starfish(a, b):
    o = P(star(5, 26, 11, 32, 34), a, W)
    for k in range(5):
        t = math.radians(-90 + k * 72)
        for d in (8, 14, 20):
            o += C(32 + d * math.cos(t), 34 + d * math.sin(t), 1.6, b, 0)
    return o + shine(26, 26, 3, 2)


def s_dice(a, b):
    o = P("M 12 22 L 32 12 L 54 22 L 34 32 Z", shade(a, 1.15), W)
    o += P("M 12 22 L 34 32 L 34 56 L 12 46 Z", a, W) + P("M 34 32 L 54 22 L 54 46 L 34 56 Z", shade(a, .8), W)
    for x, y in ((22, 34), (26, 44), (40, 36), (48, 40), (44, 46), (32, 22)):
        o += C(x, y, 2.2, b, 0)
    return o


SHAPES = {k[2:]: v for k, v in globals().items() if k.startswith("s_")}


def mark(kind, a, b):
    """the mark drawn over a curio (its uncommon and rare ones are marked a little more)"""
    if kind == "gem":
        return P("M 32 24 L 38 30 L 32 38 L 26 30 Z", b, 1.8) + P("M 32 26 L 35 30 L 32 34 Z", "#ffffff", 0, .7)
    if kind == "dots":
        return "".join(C(x, y, 1.8, shade(b, .8), 0) for x, y in ((24, 26), (34, 22), (40, 34), (28, 38), (22, 46)))
    if kind == "rust":
        return "".join(C(x, y, r, "#a0522d", 0, .55) for x, y, r in ((20, 30, 3), (44, 40, 4), (36, 18, 2.5)))
    if kind == "crack":
        return L("M 24 14 L 30 26 L 26 34 L 34 44", INK, 1.8)
    if kind == "runes":
        return L("M 24 26 L 24 34 L 29 30 M 36 24 L 40 32 M 40 24 L 36 32", b, 1.8, .95)
    if kind == "glow":
        return ""
    return ""


def glow(kind, b):
    """a soft halo under the drawing (a glowing curio)"""
    if kind != "glow":
        return ""
    return C(32, 32, 29, shade(b, 1.55), 0, .18) + C(32, 32, 23, shade(b, 1.35), 0, .22)


def curio_svg(shape, a, b, kind):
    return glow(kind, b) + SHAPES[shape](a, b) + mark(kind, a, b)


# ---------------------------------------------------------------- the Journal's own pieces
def journal_book():
    o = R(10, 8, 44, 50, 4, "#7c4a26", W) + R(14, 10, 38, 46, 3, "#a8683a", 1.6)
    o += R(10, 8, 8, 50, 3, "#5a3a22", 1.8)
    o += C(36, 30, 10, GOLD, 2.2) + P("M 30 32 L 36 22 L 42 32 Z", "#7c4a26", 1.4) + L("M 36 32 L 36 38", "#7c4a26", 2)
    return o + L("M 52 52 L 52 14", "#f4ead0", 2.6) + shine(24, 16, 3, 2)


def lore_page():
    o = P("M 12 10 Q 22 6 32 10 Q 42 6 52 10 L 52 56 Q 42 52 32 56 Q 22 52 12 56 Z", "#f1e3c0", W)
    o += L("M 32 10 L 32 56", "#c9b48a", 1.8)
    for y in (20, 27, 34, 41):
        o += L("M 16 %d L 28 %d M 36 %d L 48 %d" % (y, y, y, y), "#8a6a3a", 1.6, .8)
    return o + P(star(4, 5, 1.8, 46, 48, 45), GOLD, 1.2)


def old_curio():
    o = R(10, 30, 44, 26, 3, "#8a6a42", W) + L("M 10 40 L 54 40", "#6a4a2a", 1.8)
    o += s_bone("#e8dcc0", "#a08a60").replace("M 18 22", "M 18 22")
    o += C(44, 24, 7, "#d98a4e", 2) + P("M 20 18 L 30 10 L 34 22 Z", "#8a8f96", 2)
    return o


def stand():
    o = E(32, 60, 16, 3, "#000000", 0, .25)
    o += R(18, 50, 28, 10, 2, "#7c5a3a", 2.4) + R(22, 40, 20, 10, 2, "#a07a50", 2.2)
    return o + L("M 24 44 L 40 44", "#d0a878", 1.6, .9)


# ---------------------------------------------------------------- the Wonders (drawn w x h cells at 32 px; viewBox 0 0 32w 32h)
def w_mole(w, h):
    X, Y = 32 * w, 32 * h
    o = E(62, 34, 40, 18, "#efe2c4", 3)
    for k in range(7):
        x = 34 + k * 9
        o += L("M %d 20 Q %d 34 %d 48" % (x, x + 3, x), "#b89c70", 2)
    o += P("M 96 30 Q 120 22 124 34 Q 118 44 98 40 Z", "#efe2c4", 3) + C(110, 32, 3, INK, 0)
    o += L("M 30 48 L 22 58 M 46 50 L 42 60 M 84 50 L 88 60 M 98 46 L 106 58", INK, 3)
    o += L("M 24 34 Q 10 30 6 40", "#efe2c4", 4)
    return o


def w_throne(w, h):
    o = R(18, 8, 60, 70, 6, "#d98a4e", 3.4) + R(26, 16, 44, 40, 4, "#4cc3a0", 2.4, .8)
    o += R(10, 50, 76, 14, 4, "#c0763c", 3) + R(14, 64, 10, 26, 3, "#c0763c", 3) + R(72, 64, 10, 26, 3, "#c0763c", 3)
    for x in (24, 48, 72):
        o += R(x - 3, 0, 6, 10, 2, "#f4e4b0", 2) + P("M %d -4 Q %d 0 %d 2 Q %d 0 %d -4 Z" % (x, x + 3, x, x - 3, x), "#ffb43a", 1)
    return o + C(48, 32, 7, "#ffcf3f", 2.4)


def w_bell(w, h):
    o = P("M 18 76 Q 18 18 48 12 Q 78 18 78 76 Z", "#c99a3a", 3.4)
    o += R(10, 72, 76, 12, 4, "#a07a2a", 3.2) + C(48, 90, 6, "#6a4a2a", 3)
    o += R(40, 2, 16, 12, 3, "#8a6a2a", 3)
    o += E(30, 60, 6, 3, "#4a8a5a", 0, .8) + E(64, 44, 5, 3, "#4a8a5a", 0, .8) + E(52, 66, 4, 2, "#d8d0c0", 0, .9)
    return o + shine(34, 34, 5, 14, -15)


def w_wheel(w, h):
    o = C(48, 48, 40, "#8a6a42", 4) + C(48, 48, 32, "none", 2.4)
    for k in range(8):
        t = k / 8 * 2 * math.pi
        o += L("M 48 48 L %.0f %.0f" % (48 + 38 * math.cos(t), 48 + 38 * math.sin(t)), "#6a4a2a", 4)
        o += R(48 + 38 * math.cos(t) - 6, 48 + 38 * math.sin(t) - 4, 12, 8, 2, "#c0c8d0", 2)
    return o + C(48, 48, 9, "#c0c8d0", 3)


def w_hand(w, h):
    o = P("M 20 92 L 24 54 Q 18 40 12 30 Q 10 22 18 24 L 32 42 L 32 12 Q 36 4 42 12 L 44 40 L 50 6 Q 56 0 60 8 L 58 40 "
          "L 70 12 Q 76 6 80 14 L 72 46 L 92 32 Q 104 32 96 44 L 76 66 L 76 92 Z", "#a8a090", 3.6)
    o += L("M 38 60 L 60 62 M 34 74 L 66 76", "#4a8ab0", 2.6, .9)
    return o + shine(46, 30, 4, 10)


def w_lizard(w, h):
    o = P("M 6 34 Q 20 8 70 12 Q 130 14 154 34 Q 130 52 70 54 Q 20 58 6 34 Z", "#d8c8a8", 3.6)
    o += C(52, 26, 7, INK, 0) + C(54, 24, 2, "#ff7a1a", 0)
    o += P("M 30 12 L 22 0 L 40 10 Z M 80 12 L 84 -2 L 92 12 Z", "#d8c8a8", 3)
    for x in range(78, 150, 10):
        o += P("M %d 40 L %d 48 L %d 40 Z" % (x, x + 4, x + 8), "#ffffff", 2)
    return o + L("M 70 38 Q 110 44 150 36", INK, 2.4)


def w_golem(w, h):
    o = R(10, 10, 76, 76, 10, "#4a4448", 4) + R(18, 18, 60, 22, 4, "#3a3438", 2.6)
    o += R(24, 24, 16, 10, 2, "#ff7a1a", 2) + R(56, 24, 16, 10, 2, "#ff7a1a", 2)
    o += R(28, 56, 40, 16, 3, "#2a2428", 2.6)
    for x in (34, 44, 54, 62):
        o += L("M %d 56 L %d 72" % (x, x), "#6a6468", 2)
    for x, y in ((14, 14), (82, 14), (14, 82), (82, 82)):
        o += C(x, y, 3, "#8a8488", 2)
    return o


def w_fist(w, h):
    o = R(14, 30, 100, 62, 18, "#5a3a32", 4)
    for x in (18, 42, 66, 90):
        o += R(x, 18, 22, 30, 10, "#6a4438", 3.4)
    o += L("M 30 62 L 46 76 L 40 90 M 76 60 L 90 74 L 86 88", "#ff7a1a", 3)
    return o + L("M 30 62 L 46 76 L 40 90 M 76 60 L 90 74 L 86 88", "#fff0a0", 1.2)


def w_flamemask(w, h):
    o = P("M 8 16 Q 48 -4 88 16 Q 92 70 48 94 Q 4 70 8 16 Z", "#c0392b", 4)
    o += P("M 20 36 Q 32 26 42 38 Q 32 42 20 36 Z", "#ffcf3f", 2) + P("M 54 38 Q 64 26 76 36 Q 64 42 54 38 Z", "#ffcf3f", 2)
    o += P("M 32 64 Q 48 74 64 64 Q 48 82 32 64 Z", "#3a1a10", 2.4)
    for x in (20, 48, 76):
        o += P("M %d 14 Q %d 0 %d -6 Q %d 4 %d 14 Z" % (x - 6, x - 4, x, x + 6, x + 6), "#ff7a1a", 2)
    return o


def w_wyrm(w, h):
    o = P("M 4 30 Q 20 4 80 8 Q 140 10 156 28 L 140 40 L 150 52 Q 110 60 70 54 Q 20 56 4 30 Z", "#221c2a", 3.6)
    o += C(58, 24, 8, "#b08af0", 2) + C(58, 24, 3, "#ffffff", 0)
    o += P("M 30 10 L 14 -4 L 44 8 Z M 74 8 L 80 -6 L 90 8 Z", "#3a2a48", 3)
    for x in range(96, 150, 9):
        o += P("M %d 44 L %d 34 L %d 44 Z" % (x, x + 4, x + 8), "#e8e0f8", 2)
    return o + L("M 20 30 Q 70 40 140 34", "#b08af0", 2, .7)


def w_spire(w, h):
    o = P("M 48 2 L 64 40 L 58 94 L 38 94 L 32 40 Z", "#a8e0ff", 3.6, .95)
    o += P("M 22 50 L 30 32 L 38 94 L 20 94 Z", "#8ad0f0", 3) + P("M 74 50 L 66 32 L 58 94 L 76 94 Z", "#8ad0f0", 3)
    o += L("M 48 8 L 46 90", "#ffffff", 2.4, .6)
    return o + C(48, 34, 6, "#e8a0d0", 2)


def w_face(w, h):
    o = R(8, 4, 112, 88, 16, "#d8d0b8", 4)
    o += L("M 26 36 Q 40 30 54 36 M 74 36 Q 88 30 102 36", INK, 3.6)
    o += P("M 60 40 L 54 62 L 70 62 Z", "#c8c0a0", 2.6)
    o += L("M 44 74 Q 64 80 84 74", INK, 3)
    for x in (20, 108):
        o += L("M %d 16 L %d 80" % (x, x), "#4cc3c9", 2.4, .8)
    return o + L("M 30 10 L 98 10", "#ffcf3f", 3)


def w_root(w, h):
    o = L("M 4 40 Q 40 20 80 32 Q 120 44 156 22", INK, 26) + L("M 4 40 Q 40 20 80 32 Q 120 44 156 22", "#8a6a4a", 20)
    o += L("M 60 30 Q 70 50 66 62 M 110 38 Q 112 54 124 62", INK, 9) + L("M 60 30 Q 70 50 66 62 M 110 38 Q 112 54 124 62", "#8a6a4a", 5)
    for x, y in ((30, 30), (90, 34), (130, 30)):
        o += E(x, y, 6, 3, "#6a9a4a", 0, .9)
    return o + L("M 10 36 Q 40 20 80 28", "#b08a6a", 2, .7)


def w_storm(w, h):
    o = C(48, 48, 40, "#8a6ac8", 0, .3) + C(48, 48, 30, "#5a4a8a", 3.6)
    o += P("M 52 18 L 36 50 L 50 50 L 42 80 L 64 42 L 50 42 L 60 18 Z", "#ffe060", 2.6)
    for k in range(6):
        t = k / 6 * 2 * math.pi
        o += C(48 + 38 * math.cos(t), 48 + 38 * math.sin(t), 4, "#c0e8ff", 2)
    return o


WONDER_FN = [w_mole, w_throne, w_bell, w_wheel, w_hand, w_lizard, w_golem, w_fist, w_flamemask, w_wyrm, w_spire, w_face,
             w_root, w_storm]


def wonder_svg(i, w, h):
    return WONDER_FN[i](w, h)


# ---------------------------------------------------------------- decor and the camp's cabinet
def d_display_case():
    o = E(32, 61, 18, 3, "#000000", 0, .25)
    o += R(12, 50, 40, 10, 2, "#7c5a3a", 2.4)
    o += R(14, 20, 36, 30, 3, "#bfe6ff", 2.4, .55)
    o += C(24, 40, 4, "#e8dcc0", 1.6) + P("M 34 44 L 40 34 L 44 44 Z", "#d98a4e", 1.6)
    return o + R(12, 16, 40, 6, 2, "#7c5a3a", 2.4) + L("M 18 24 L 22 34", "#ffffff", 1.6, .8)


def d_grand_case():
    o = E(32, 61, 22, 3, "#000000", 0, .25)
    o += R(8, 52, 48, 9, 2, "#5a3a22", 2.4)
    o += R(10, 12, 44, 40, 3, "#bfe6ff", 2.4, .5)
    o += L("M 10 32 L 54 32", "#7c5a3a", 2.4)
    o += C(20, 26, 4, "#ffcf3f", 1.4) + C(36, 25, 3.5, "#e8dcc0", 1.4) + E(46, 27, 4, 3, "#4cc3a0", 1.4)
    o += C(22, 45, 4, "#c0392b", 1.4) + P("M 34 48 L 38 38 L 44 48 Z", "#8a8f96", 1.4)
    o += P("M 8 12 L 32 2 L 56 12 Z", "#ffcf3f", 2.4)
    return o + L("M 14 16 L 18 28", "#ffffff", 1.6, .8)


def d_curio_stand():
    o = E(32, 61, 16, 3, "#000000", 0, .25)
    o += R(16, 54, 32, 7, 2, "#5a3a22", 2.4) + R(24, 34, 16, 20, 2, "#a07a50", 2.4)
    o += R(18, 30, 28, 6, 2, "#7c5a3a", 2.4)
    return o + L("M 28 38 L 28 50", "#d0a878", 1.6, .9)


def b_cabinet():
    """the Curio Cabinet: a tall glass-fronted cabinet on the grass, shelves of curios inside"""
    o = E(64, 122, 44, 5, "#000000", 0, .22)
    o += R(26, 22, 76, 100, 6, "#7c4a26", 3.6) + P("M 20 26 L 64 6 L 108 26 Z", "#5a3a22", 3.4)
    o += R(34, 30, 60, 86, 3, "#bfe6ff", 2.6, .5)
    for y in (54, 80, 106):
        o += R(34, y, 60, 5, 1, "#a8683a", 2)
    o += C(46, 46, 6, "#d98a4e", 2) + P("M 60 52 L 66 38 L 72 52 Z", "#e8dcc0", 2) + C(84, 46, 5, "#4cc3a0", 2)
    o += E(46, 73, 7, 5, "#ffcf3f", 2) + R(60, 64, 10, 14, 2, "#f1e3c0", 1.8) + C(84, 72, 6, "#8a6ac8", 2)
    o += C(48, 99, 5, "#c0392b", 2) + P("M 62 104 L 70 88 L 78 104 Z", "#8a8f96", 2) + C(86, 98, 5, "#a8e0ff", 2)
    o += L("M 64 30 L 64 116", "#7c4a26", 2.4) + C(60, 76, 2, GOLD, 0) + C(68, 76, 2, GOLD, 0)
    return o + L("M 40 36 L 48 60", "#ffffff", 2, .7)
