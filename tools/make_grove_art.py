"""Cross-Pollination art (UI_Grove.lua, UI_GroveHub.lua, Grove.lua): the five flower beds (Elwynn
Meadow, Stranglethorn Thicket, Un'Goro Crater, Felwood, Moonglade), the bumblebee (two wing frames),
the wasp and the Felwood Hornet, a flower in three layers (leaves, pale petals tinted per species,
the centre), a pollen load, rotting Plaguebloom, the smoke pot, a dandelion gust, the hive, the
start flower, and icons (Blessed Seed, honey jar, Royal Jelly, the hybrid seal), and the Tycoon's
Monument's beehive and flower wreath (Grove Mastery 10 and 20). Also the Pollen
Dust and Bee Swarm effect sprites and three cosmetics drawn in the cosmetics canvas of
tools/vector_items.py: the Peacebloom and Moonpetal Flower Crowns (head) and the Tiny Bumblebee
(accessory).
Same flat sticker style with thick dark outlines (INK) as the Casino, the mini-game kit and the cat.
Drawn as SVG, rendered by tools/render_svg.js (headless Chromium) and written as .tga by PIL.
usage: python3 tools/make_grove_art.py [work_dir]
  -> Art/grove/<name>.tga, Art/fx_grove_*.tga, Art/v/k_grove_*_f.tga, Art/grove_*.tga (the old pixel
     cat's fallback) and GroveArt.lua (the cosmetics' drawing data)
"""
import math, os, random, shutil, subprocess, sys, tempfile
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from make_art import write_tga
from make_casino_art import P, L, C, E, R, shine, star, INK
import vector_items as V
import setlib

BW, BH = 620, 400   # the bed's own units (GroveBed.lua); the texture is 512 x 512, stretched back in game


def grad(gid, stops, kind="linear", **kw):
    s = "".join('<stop offset="%s" stop-color="%s" stop-opacity="%s"/>' % (st + ("1",) if len(st) == 2 else st) for st in stops)
    attrs = " ".join('%s="%s"' % (k, v) for k, v in kw.items())
    tag = "linearGradient" if kind == "linear" else "radialGradient"
    return '<defs><%s id="%s" %s>%s</%s></defs>' % (tag, gid, attrs, s, tag)


# ---------------------------------------------------------------- bed backgrounds (620 x 400 units)
def tuft(x, y, col, s=1.0):
    return L("M %.1f %.1f q %.1f %.1f %.1f %.1f M %.1f %.1f q %.1f %.1f %.1f %.1f M %.1f %.1f q %.1f %.1f %.1f %.1f" % (
        x, y, -3 * s, -6 * s, -6 * s, -11 * s, x, y, 0, -7 * s, 1 * s, -13 * s, x, y, 3 * s, -6 * s, 7 * s, -10 * s), col, 2.2 * s)


def ground(rng, base, top, bottom, blob, blob2, tuftc, n_blobs=26, n_tufts=70, vignette=".45"):
    o = grad("sky", [("0", top), ("1", bottom)], x1="0", y1="0", x2="0", y2="1")
    o += '<rect width="%d" height="%d" fill="url(#sky)"/>' % (BW, BH)
    for _ in range(n_blobs):
        x, y = rng.uniform(0, BW), rng.uniform(0, BH)
        o += E(round(x), round(y), round(rng.uniform(40, 110)), round(rng.uniform(18, 40)), rng.choice((blob, blob2)), 0, .35)
    for _ in range(n_tufts):
        o += tuft(rng.uniform(10, BW - 10), rng.uniform(40, BH - 6), tuftc, rng.uniform(.8, 1.3))
    return o


def vignette(op=".5"):
    return (grad("vig", [("0", "#000000", "0"), (".7", "#000000", "0"), ("1", "#000000", op)], "radial", cx=".5", cy=".5", r=".75")
            + '<rect width="%d" height="%d" fill="url(#vig)"/>' % (BW, BH))


def pebble(x, y, s, col="#b9b2a6"):
    return E(x, y, 7 * s, 5 * s, col, 2) + shine(x - 2 * s, y - 2 * s, 2.5 * s, 1.2 * s, -20, .6)


def mushroom(x, y, s=1.0, cap="#d9473f"):
    o = R(x - 3 * s, y - 2 * s, 6 * s, 10 * s, 2, "#f3ead8", 2)
    o += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x - 11 * s, y, x, y - 16 * s, x + 11 * s, y), cap, 2.4)
    o += C(x - 4 * s, y - 5 * s, 1.8 * s, "#ffffff", 0) + C(x + 4 * s, y - 7 * s, 1.4 * s, "#ffffff", 0)
    return o


def little_flower(x, y, col, s=1.0):
    o = ""
    for k in range(5):
        a = k * 2 * math.pi / 5
        o += C(round(x + math.cos(a) * 3.2 * s, 1), round(y + math.sin(a) * 3.2 * s, 1), 2.6 * s, col, 0, .9)
    return o + C(x, y, 1.6 * s, "#fff4a0", 0)


def fence():
    o = ""
    o += L("M -4 22 L 624 18", INK, 9) + L("M -4 22 L 624 18", "#b07a45", 5)
    o += L("M -4 36 L 624 33", INK, 9) + L("M -4 36 L 624 33", "#a06c3c", 5)
    for x in range(14, 640, 70):
        o += R(x - 6, 4, 12, 44, 3, "#c48a52", 3) + L("M %d 10 L %d 40" % (x - 1, x - 1), "#dca169", 2, .7)
    return o


def bed_elwynn():
    rng = random.Random(11)
    o = ground(rng, "#7cc95a", "#86d062", "#69b84e", "#5fae47", "#94da70", "#4f9a3a")
    # a dirt path along the bottom left
    o += P("M -10 330 Q 120 300 220 340 Q 300 372 360 410 L -10 410 Z", "#d8b27a", 3, .9)
    o += P("M -10 344 Q 110 318 210 352 Q 270 376 320 410 L -10 410 Z", "#e6c48e", 0, .8)
    for x, y in ((40, 360), (120, 340), (200, 372)):
        o += pebble(x, y, .9)
    for _ in range(26):
        o += little_flower(rng.uniform(20, 600), rng.uniform(60, 390), rng.choice(("#ffffff", "#ffe36b", "#ff9fc4", "#c5a8ff")), rng.uniform(.8, 1.1))
    o += mushroom(560, 360, 1.1) + mushroom(578, 368, .8) + mushroom(30, 120, .9)
    o += fence()
    return o + vignette(".35")


def frond(x, y, ang, s, col="#3f8f3a", col2="#2f6f2c"):
    o = '<g transform="translate(%s %s) rotate(%s) scale(%s)">' % (x, y, ang, s)
    o += P("M 0 0 Q 50 -30 120 -6 Q 60 6 0 0 Z", col, 3)
    o += L("M 4 -1 Q 60 -14 116 -6", col2, 2.4)
    for k in range(1, 7):
        o += L("M %d %d L %d %d" % (k * 16, -k * 2.0 + 1 - 4, k * 16 + 8, -18 + k), col2, 1.6, .8)
    return o + "</g>"


def bed_stv():
    rng = random.Random(23)
    o = ground(rng, "#3f9a4a", "#3c9346", "#2f7d3c", "#2b7336", "#4fae58", "#23602c", n_tufts=60)
    # old troll ruin stones
    o += R(470, 300, 90, 60, 8, "#8d9a8c", 4) + L("M 478 322 L 552 322 M 504 300 L 504 360", "#6f7c6e", 3)
    o += P("M 480 304 Q 500 290 520 300", "#5aa04a", 3, .9)
    o += R(28, 250, 54, 74, 8, "#8d9a8c", 4) + C(55, 280, 12, "#6f7c6e", 3)
    # vines hanging from the top edge
    for x in (60, 190, 330, 450, 580):
        o += L("M %d -4 Q %d 30 %d 64" % (x, x + 16, x - 6), "#2f6f2c", 4)
        for k in range(3):
            o += E(x + 4 + (k % 2) * 6, 18 + k * 16, 7, 4, "#4fae58", 2, 1, 30 if k % 2 else -30)
    # big jungle fronds in the corners
    o += frond(-20, 410, -30, 1.4) + frond(-10, 380, -55, 1.1, "#4fae58") + frond(640, 410, -150, 1.4) + frond(630, 370, -125, 1.1, "#4fae58")
    for _ in range(14):
        o += little_flower(rng.uniform(30, 590), rng.uniform(70, 380), rng.choice(("#ff6a3d", "#ffd23f", "#ff9fc4")), 1.1)
    return o + vignette(".45")


def bed_ungoro():
    rng = random.Random(37)
    o = ground(rng, "#9c7a4e", "#a8865a", "#8a6a44", "#7da14a", "#6c8f3e", "#5f7f33", n_blobs=34, n_tufts=46)
    # green Un'Goro power crystals
    for x, y, s in ((560, 110, 1.2), (60, 330, 1.0), (590, 330, .8)):
        o += '<g transform="translate(%s %s) scale(%s)">' % (x, y, s)
        o += P("M -14 0 L -8 -34 L 0 -44 L 6 -30 L 4 0 Z", "#6fe08a", 3) + P("M 2 0 L 10 -24 L 18 -18 L 16 0 Z", "#43c46a", 3)
        o += L("M -6 -30 L -2 -10", "#e6fff0", 2.4, .9) + "</g>"
    # steam vents
    o += grad("stm", [("0", "#ffffff", ".75"), ("1", "#ffffff", "0")], "radial")
    for x, y in ((120, 120), (420, 360), (300, 70)):
        o += E(x, y + 6, 18, 7, "#5a4632", 3) + E(x, y + 6, 11, 4, "#2e2318", 0)
        o += C(x - 6, y - 14, 18, "url(#stm)", 0) + C(x + 8, y - 30, 22, "url(#stm)", 0) + C(x, y - 50, 16, "url(#stm)", 0)
    o += frond(-20, 60, 25, 1.2, "#5f9a3e", "#3f6f2a") + frond(640, 20, 160, 1.1, "#5f9a3e", "#3f6f2a")
    for x, y in ((240, 330), (380, 200), (500, 260)):
        o += pebble(x, y, 1.2, "#a3917a")
    return o + vignette(".45")


def bed_felwood():
    rng = random.Random(41)
    o = ground(rng, "#3d4a34", "#46523a", "#323d2c", "#4b3f55", "#2f3a2a", "#5a6b3c", n_tufts=40)
    # fel ooze puddles
    o += grad("ooze", [("0", "#b4ff5a", ".95"), (".6", "#6fd13a", ".7"), ("1", "#3f8f2a", "0")], "radial")
    for x, y, rx in ((150, 300, 46), (470, 140, 36), (560, 340, 28)):
        o += E(x, y, rx + 12, rx * .45 + 8, "url(#ooze)", 0, .45) + E(x, y, rx, rx * .4, "#5fae3a", 3, .6)
        o += C(x - rx * .3, y - 3, 3, "#e8ffc0", 0) + C(x + rx * .2, y + 2, 2, "#e8ffc0", 0)
    # dead tree stumps
    for x, y in ((70, 120), (560, 250)):
        o += P("M %d %d L %d %d L %d %d L %d %d L %d %d Z" % (x - 22, y + 18, x - 16, y - 20, x, y - 30, x + 16, y - 20, x + 22, y + 18), "#4a3a30", 4)
        o += E(x, y - 22, 14, 5, "#6b5545", 3) + L("M %d %d Q %d %d %d %d" % (x - 6, y - 10, x - 2, y, x - 8, y + 12), "#2e241e", 2.4)
    for _ in range(18):
        x, y = rng.uniform(20, 600), rng.uniform(60, 390)
        o += C(round(x), round(y), round(rng.uniform(1.5, 3.2), 1), "#b4ff5a", 0, .55)
    return o + vignette(".6")


def bed_moonglade():
    rng = random.Random(53)
    o = ground(rng, "#2f5f63", "#2c5d6b", "#244a5a", "#2b6a6a", "#356f7a", "#3f8a80", n_tufts=56)
    # moonlight from the top
    o += grad("moon", [("0", "#dff2ff", ".55"), ("1", "#dff2ff", "0")], "radial", cx=".75", cy="0", r=".8")
    o += '<rect width="%d" height="%d" fill="url(#moon)"/>' % (BW, BH)
    # Lake Elune'ara along the bottom
    o += P("M -10 352 Q 160 322 330 344 Q 480 362 630 332 L 630 410 L -10 410 Z", "#2f6fa0", 4)
    o += P("M -10 366 Q 160 340 330 360 Q 480 376 630 350 L 630 410 L -10 410 Z", "#3f86b8", 0, .9)
    for x in (80, 230, 400, 540):
        o += L("M %d 376 L %d 376" % (x, x + 34), "#bfe6ff", 2.4, .8)
    # a ring of standing stones (the druids' grove)
    for x, y in ((40, 90), (580, 80), (300, 64), (600, 250), (24, 260)):
        o += P("M %d %d L %d %d Q %d %d %d %d L %d %d Z" % (x - 10, y + 22, x - 8, y - 18, x, y - 28, x + 8, y - 18, x + 10, y + 22), "#9aa6b8", 3.5)
        o += L("M %d %d L %d %d" % (x - 3, y - 14, x - 3, y + 10), "#c9d3e2", 2, .8)
    for _ in range(26):
        x, y = rng.uniform(20, 600), rng.uniform(60, 330)
        r = round(rng.uniform(1.4, 2.8), 1)
        o += C(round(x), round(y), r * 2.6, "#fff8c0", 0, .18) + C(round(x), round(y), r, "#fff8c0", 0, .9)
    return o + vignette(".5")


BEDS = {"bed_elwynn": bed_elwynn, "bed_stv": bed_stv, "bed_ungoro": bed_ungoro, "bed_felwood": bed_felwood, "bed_moonglade": bed_moonglade}


# ---------------------------------------------------------------- sprites (64 x 64 unless said)
def bee(frame):
    """the bumblebee seen from above, facing right; frame 1 wings up, frame 2 wings down"""
    o = ""
    wy = -2 if frame == 1 else 5
    for dx, rot in ((-2, -35), (8, -20)):
        o += E(26 + dx, 20 + wy, 12, 7, "#e8f6ff", 2.4, .85, rot)
        o += L("M %d %d L %d %d" % (22 + dx, 22 + wy, 31 + dx, 17 + wy), "#ffffff", 1.6, .9)
    o += E(30, 36, 19, 14, "#ffcf3f", 3.2)
    o += P("M 22 23 Q 18 36 22 49 L 27 49 Q 23 36 27 23 Z", INK, 0) + P("M 33 22 Q 29 36 33 50 L 38 50 Q 34 36 38 22 Z", INK, 0)
    o += E(30, 36, 19, 14, "none", 3.2)
    o += P("M 11 36 L 4 34 L 4 38 Z", INK, 1.6)
    o += C(49, 34, 9.5, "#3b2620", 2.6) + C(52, 31, 2.6, "#ffffff", 0) + C(47, 31, 2.2, "#ffffff", 0)
    o += L("M 52 26 Q 56 18 60 17 M 48 26 Q 50 18 54 15", INK, 2)
    o += shine(28, 29, 6, 2.6, -15, .7)
    return o


def wasp(frame, hornet=False):
    body, band, wing = ("#e04f3a", "#2e1a14", "#ffd9d0") if hornet else ("#ffd23f", INK, "#e8f6ff")
    o = ""
    wy = -2 if frame == 1 else 5
    o += E(26, 22 + wy, 12, 6, wing, 2.2, .8, -30) + E(34, 22 + wy, 11, 6, wing, 2.2, .8, -12)
    # a long pointy abdomen, a waist, a thorax and a head
    o += P("M 6 36 Q 12 26 24 30 Q 30 36 24 42 Q 12 46 6 36 Z", body, 2.8)
    for x in (12, 18):
        o += L("M %d 30 Q %d 36 %d 43" % (x, x - 2, x), band, 3.2)
    o += P("M 2 36 L 7 34 L 7 38 Z", INK, 1.4)
    o += E(33, 36, 8, 7, body, 2.8) + C(46, 35, 7, body, 2.6)
    o += E(49, 32, 3, 2.4, INK, 0) + C(50, 31, 1, "#ffffff", 0)
    o += L("M 49 29 Q 53 21 58 20 M 45 29 Q 46 22 50 18", INK, 1.8)
    if hornet:
        o += P("M 50 39 L 56 41 L 50 43 Z", "#ffe7b0", 1.4) + E(30, 36, 4, 2.5, "#ff9a6a", 0, .7)
    return o + shine(16, 32, 4, 1.8, -10, .6)


def petals():
    """five round petals, drawn pale so the game tints them per species"""
    o = ""
    for k in range(5):
        a = math.radians(-90 + k * 72)
        o += E(round(32 + math.cos(a) * 13, 1), round(32 + math.sin(a) * 13, 1), 11, 9, "#f6f6f6", 2.8, 1, round(math.degrees(a)))
    for k in range(5):
        a = math.radians(-90 + k * 72)
        o += L("M %.1f %.1f L %.1f %.1f" % (32 + math.cos(a) * 8, 32 + math.sin(a) * 8, 32 + math.cos(a) * 18, 32 + math.sin(a) * 18), "#d6d6d6", 2, .8)
        o += shine(round(32 + math.cos(a) * 15 - 2, 1), round(32 + math.sin(a) * 15 - 2, 1), 3, 1.6, round(math.degrees(a)), .8)
    return o


def center():
    o = C(32, 32, 8.5, "#ffcf3f", 2.6)
    for k in range(6):
        a = k * math.pi / 3
        o += C(round(32 + math.cos(a) * 4, 1), round(32 + math.sin(a) * 4, 1), 1.3, "#c98a1a", 0)
    return o + shine(29, 29, 2.6, 1.4, -30, .8)


def leaves():
    o = P("M 32 34 Q 10 30 4 44 Q 20 50 32 38 Z", "#5fae47", 2.6) + P("M 32 34 Q 54 30 60 44 Q 44 50 32 38 Z", "#4f9a3a", 2.6)
    o += L("M 30 36 Q 18 40 9 43", "#3d7a2c", 1.6) + L("M 34 36 Q 46 40 55 43", "#3d7a2c", 1.6)
    return o


def load():
    """a pollen ball (the HUD shows your loads), pale so it is tinted per species"""
    return C(16, 16, 11, "#f8f8f8", 2.6) + C(12, 12, 2, "#ffffff", 0) + C(19, 19, 1.6, "#d8d8d8", 0) + C(20, 12, 1.4, "#d8d8d8", 0) \
        + C(13, 20, 1.4, "#d8d8d8", 0) + shine(12, 11, 3.5, 1.8, -35, .9)


def plague():
    """rotting Plaguebloom (128): a sickly purple bloom in a cloud of green fumes"""
    o = grad("pf", [("0", "#a6e05a", ".7"), (".6", "#7ab83a", ".35"), ("1", "#5a8a2a", "0")], "radial")
    o += C(64, 64, 60, "url(#pf)", 0)
    for k in range(6):
        a = math.radians(k * 60 + 15)
        o += E(round(64 + math.cos(a) * 20, 1), round(66 + math.sin(a) * 18, 1), 16, 11, "#7a4a8a", 3, 1, round(math.degrees(a)))
        o += E(round(64 + math.cos(a) * 24, 1), round(66 + math.sin(a) * 22, 1), 4, 3, "#a6e05a", 0, .9, 0)
    o += C(64, 66, 13, "#4a2a52", 3) + C(60, 62, 3, "#a6e05a", 0) + C(68, 70, 2.4, "#a6e05a", 0)
    for x, y, r in ((40, 30, 7), (88, 26, 6), (100, 52, 5)):
        o += C(x, y, r, "#b4e06a", 2, .75)
    return o


def smokepot():
    o = E(32, 50, 20, 7, "#6b4a32", 2.6) + P("M 14 30 Q 14 52 32 54 Q 50 52 50 30 Z", "#9a6a44", 3)
    o += E(32, 30, 18, 6, "#5a3e2a", 3) + E(32, 30, 12, 3.5, "#2e2014", 0)
    o += L("M 20 40 Q 32 46 44 40", "#c48a5a", 2, .8)
    o += C(26, 18, 7, "#e9e9e9", 2, .9) + C(36, 12, 8, "#f4f4f4", 2, .9) + C(30, 4, 5, "#ffffff", 2, .8)
    return o


def gust():
    """a dandelion gust (128 x 64): seed fluff riding wind streaks, blowing right"""
    o = ""
    for y, x0, x1 in ((18, 6, 100), (34, 20, 120), (50, 0, 90)):
        o += L("M %d %d Q %d %d %d %d" % (x0, y, (x0 + x1) // 2, y - 8, x1, y), "#ffffff", 3, .85)
    for x, y in ((60, 14), (96, 30), (40, 46), (112, 46)):
        o += L("M %d %d L %d %d" % (x - 8, y + 4, x, y), "#ffffff", 1.6)
        for k in range(6):
            a = math.radians(-90 + k * 30 - 60)
            o += L("M %d %d L %.1f %.1f" % (x, y, x + math.cos(a) * 6, y + math.sin(a) * 6), "#ffffff", 1.2, .9)
    return o


def hive():
    """the helper bee's hive (a skep)"""
    o = E(32, 56, 22, 5, "#5a3e2a", 0, .5)
    o += P("M 10 54 Q 6 20 32 8 Q 58 20 54 54 Z", "#e0a63e", 3.2)
    for y in (20, 30, 40, 50):
        w = 12 + (y - 8) * 0.48
        o += L("M %.1f %d Q 32 %d %.1f %d" % (32 - w, y, y + 4, 32 + w, y), "#b07a24", 2.4)
    o += E(32, 46, 6, 5, "#3b2620", 2.4)
    return o + shine(22, 22, 4, 2, -40, .7)


def startflower():
    """the start flower (128): a big daisy the bee flies onto to begin"""
    o = ""
    for k in range(10):
        a = math.radians(k * 36)
        o += E(round(64 + math.cos(a) * 30, 1), round(64 + math.sin(a) * 30, 1), 20, 11, "#ffffff", 3, 1, round(math.degrees(a)))
    o += C(64, 64, 20, "#ffcf3f", 3.2)
    for k in range(8):
        a = k * math.pi / 4
        o += C(round(64 + math.cos(a) * 10, 1), round(64 + math.sin(a) * 10, 1), 2, "#c98a1a", 0)
    return o + shine(56, 56, 6, 3, -30, .8)


def seed():
    """a Blessed Seed: a golden seed with a little sprout and a sparkle"""
    o = grad("sg", [("0", "#fff6c0", ".9"), ("1", "#ffe070", "0")], "radial")
    o += C(32, 36, 28, "url(#sg)", 0)
    o += P("M 32 18 Q 48 30 44 46 Q 38 56 32 56 Q 26 56 20 46 Q 16 30 32 18 Z", "#e8b04a", 3)
    o += L("M 32 24 Q 36 38 32 52", "#c48a2a", 2.2)
    o += P("M 32 18 Q 28 8 20 6 Q 22 16 32 18 Z", "#7ad06a", 2.4) + P("M 32 18 Q 38 8 46 8 Q 42 16 32 18 Z", "#5fae47", 2.4)
    o += P(star(4, 8, 2, 50, 18), "#ffffff", 1.6) + shine(26, 32, 4, 2.4, -30, .8)
    return o


def honey():
    """a jar of honey"""
    o = R(14, 22, 36, 34, 10, "#ffb32e", 3.2) + R(14, 22, 36, 34, 10, "none", 3.2)
    o += R(18, 30, 28, 22, 6, "#ffcf5a", 0, .7)
    o += R(16, 12, 32, 12, 4, "#c98a4a", 3) + L("M 18 18 L 46 18", "#e0a66a", 2, .8)
    o += P("M 20 22 Q 22 32 26 30 Q 28 24 32 30 Q 36 36 38 26 Q 42 22 44 22 Z", "#ffd76a", 2)
    o += C(48, 44, 6, "#ffcf3f", 2.2) + E(46, 41, 2, 1.6, "#ffffff", 0, .8)
    return o + shine(22, 38, 3, 7, -10, .7)


def jelly():
    """Royal Jelly: a creamy drop in a crowned honeycomb cell"""
    hexp = " L ".join("%.1f %.1f" % (32 + math.cos(math.radians(30 + 60 * k)) * 22, 36 + math.sin(math.radians(30 + 60 * k)) * 22) for k in range(6))
    o = P("M " + hexp + " Z", "#ffcf3f", 3.2)
    hexi = " L ".join("%.1f %.1f" % (32 + math.cos(math.radians(30 + 60 * k)) * 14, 36 + math.sin(math.radians(30 + 60 * k)) * 14) for k in range(6))
    o += P("M " + hexi + " Z", "#e0a63e", 2.2)
    o += P("M 32 24 Q 42 36 40 42 Q 36 48 32 48 Q 28 48 24 42 Q 22 36 32 24 Z", "#fff6e0", 2.4) + shine(29, 38, 2, 4, -10, .9)
    o += P("M 20 14 L 24 4 L 32 10 L 40 4 L 44 14 Z", "#ffe070", 2.6)
    return o


def seal():
    """the Hybrid Journal's seal: a purple rosette with a two-colour flower"""
    o = ""
    for k in range(12):
        a = math.radians(k * 30)
        o += C(round(32 + math.cos(a) * 20, 1), round(32 + math.sin(a) * 20, 1), 8, "#a678e0", 2.4)
    o += C(32, 32, 20, "#c79bff", 0)
    for k in range(5):
        a = math.radians(-90 + k * 72)
        o += E(round(32 + math.cos(a) * 9, 1), round(32 + math.sin(a) * 9, 1), 6, 5, "#ffd23f" if k % 2 else "#66c6ff", 2, 1, round(math.degrees(a)))
    return o + C(32, 32, 4.5, "#ffffff", 2)


def mon_hive():
    """the Monument's beehive (Grove Mastery 10): a skep on a little tuft of grass with two bees"""
    o = E(32, 58, 26, 5, "#3f8f3a", 2.4)
    o += tuft(14, 58, "#2f6f2c", .8) + tuft(50, 58, "#2f6f2c", .8)
    o += '<g transform="translate(32 34) scale(.86) translate(-32 -32)">%s</g>' % hive()
    for x, y, f in ((12, 14, 1), (50, 10, 2)):
        o += '<g transform="translate(%d %d) scale(.3) translate(-32 -36)">%s</g>' % (x, y, bee(f))
    return o


def mon_wreath():
    """the Monument's flower wreath (Grove Mastery 20, 128 x 64): a garland of Peacebloom, Mageroyal
    and Fadeleaf swagged across the plinth, with a gold ribbon"""
    o = L("M 6 14 Q 64 52 122 14", "#2f6f2c", 9) + L("M 6 14 Q 64 52 122 14", "#4f9a3a", 5)
    for k in range(9):
        t = (k + .5) / 9
        x = (1 - t) ** 2 * 6 + 2 * (1 - t) * t * 64 + t * t * 122
        y = (1 - t) ** 2 * 14 + 2 * (1 - t) * t * 52 + t * t * 14
        o += E(round(x + 5, 1), round(y + 4, 1), 7, 3.6, "#7ad06a", 2, 1, 30 if k % 2 else -30)
    cols = ("#ffffff", "#ff8fb8", "#ffffff", "#c49bff", "#ffffff", "#ff8fb8", "#ffffff")
    for k in range(7):
        t = (k + .5) / 7
        x = (1 - t) ** 2 * 6 + 2 * (1 - t) * t * 64 + t * t * 122
        y = (1 - t) ** 2 * 14 + 2 * (1 - t) * t * 52 + t * t * 14
        r = 7 if k == 3 else 5.5
        for j in range(5):
            a = j * 2 * math.pi / 5 - math.pi / 2
            o += C(round(x + math.cos(a) * r * .8, 1), round(y + math.sin(a) * r * .8, 1), round(r * .62, 1), cols[k], 1.8)
        o += C(round(x, 1), round(y, 1), round(r * .38, 1), "#ffcf3f", 1.6)
    # the ribbon ends at both nails
    for x in (6, 122):
        o += P("M %d 12 L %d 30 L %d 26 L %d 32 L %d 12 Z" % (x - 4, x - 7, x - 2, x + 3, x + 4), "#ffcf3f", 2)
        o += C(x, 12, 4, "#e0a63e", 2)
    return o + shine(60, 40, 5, 2, -10, .6)


ICONS = {"bee1": lambda: bee(1), "bee2": lambda: bee(2), "wasp1": lambda: wasp(1), "wasp2": lambda: wasp(2),
         "hornet1": lambda: wasp(1, True), "hornet2": lambda: wasp(2, True), "petals": petals, "center": center,
         "leaves": leaves, "smokepot": smokepot, "hive": hive, "seed": seed, "honey": honey, "jelly": jelly, "seal": seal,
         "mon_hive": mon_hive}
BIG = {"plague": plague, "startflower": startflower}
SMALL = {"load": load}
WIDE = {"gust": gust, "mon_wreath": mon_wreath}


# ---------------------------------------------------------------- effect sprites (256)
def fx_pollen():
    """Pollen Dust (front, floats): pale glowing pollen motes and tiny sparkles around the cat"""
    rng = random.Random(7)
    o = grad("pm", [("0", "#ffffff", "1"), (".5", "#ffffff", ".55"), ("1", "#ffffff", "0")], "radial")
    pts = []
    while len(pts) < 22:
        x, y = rng.uniform(24, 232), rng.uniform(24, 232)
        if math.hypot(x - 128, y - 136) < 70: continue
        if any(math.hypot(x - a, y - b) < 26 for a, b in pts): continue
        pts.append((x, y))
    for i, (x, y) in enumerate(pts):
        r = rng.uniform(5, 9)
        o += C(round(x), round(y), round(r * 1.8, 1), "url(#pm)", 0) + C(round(x), round(y), round(r * .45, 1), "#ffffff", 0)
        if i % 4 == 0:
            o += P(star(4, 7, 1.6, round(x + 9), round(y - 9)), "#ffffff", 0)
    return o


def fx_swarm():
    """Bee Swarm (back, slow spin): a loose ring of little bumblebees circling the cat"""
    o = ""
    n = 9
    for k in range(n):
        a = k * 2 * math.pi / n
        r = 104 + (8 if k % 2 else -6)
        x, y = 128 + math.cos(a) * r, 128 + math.sin(a) * r
        rot = math.degrees(a) + 90
        o += '<g transform="translate(%.1f %.1f) rotate(%.1f) scale(.42) translate(-32 -36)">%s</g>' % (x, y, rot, bee(1 + k % 2))
        # a dotted flight trail behind each bee
        for j in (1, 2, 3):
            b = a - j * 0.09
            o += C(round(128 + math.cos(b) * r, 1), round(128 + math.sin(b) * r, 1), 2.2 - j * .4, "#fff2a8", 0, .8 - j * .2)
    return o


# ---------------------------------------------------------------- cosmetics (the 256-unit cosmetics canvas)
def crown(moon=False):
    """a flower crown of Peacebloom (white and gold) or Moonpetal (pale blue and silver), head space"""
    vine = "#4f9a3a" if not moon else "#3f8a80"
    o = V.P("M 46 86 Q 128 50 210 86 L 208 98 Q 128 64 48 98 Z", vine, 3.5)
    for x in (66, 110, 150, 190):
        y = 84 - math.sin((x - 46) / 164 * math.pi) * 24
        o += V.EL(x + 10, y + 6, 9, 5, "#7ad06a" if not moon else "#6fc7b8", 2.5, -25)
    pet, mid, accent = (("#ffffff", "#ffcf3f", "#ffe9a0") if not moon else ("#cfe6ff", "#e9f2ff", "#9cc8ff"))
    for k, x in enumerate(range(58, 204, 24)):
        y = 82 - math.sin((x - 46) / 164 * math.pi) * 24
        big = k == 3
        rr, pr = (9.5, 10) if big else (7.5, 8)
        for j in range(5):
            a = j * 2 * math.pi / 5 - math.pi / 2
            o += V.EL(round(x + math.cos(a) * rr, 1), round(y + math.sin(a) * rr, 1), pr, pr * .8, pet if j % 2 == 0 or not moon else accent, 2.5, round(math.degrees(a)))
        o += V.CI(x, y, 4.5 if not big else 6, mid, 2.2)
        if moon and big:
            o += V.GLOW(V.CI(x, y, 6, "#ffffff", 0), "#bfe0ff")
    if moon:
        # a silver crescent moon in the middle
        o += '<g transform="translate(128 40) scale(1.7) translate(-120 -42)">%s</g>' % V.P("M 128 30 Q 112 40 120 56 Q 108 40 122 28 Q 126 27 128 30 Z", "#e9f0ff", 2)
    else:
        o += V.P(star(4, 6, 1.6, 150, 44), "#ffffff", 1.6)
    return o


def tinybee():
    """the Tiny Bumblebee, perched on the right ear (head space)"""
    s = '<g transform="translate(166 30) scale(.72)">'
    s += V.EL(20, 8, 12, 7, "#e8f6ff", 2.4, -30) + V.EL(32, 8, 11, 7, "#e8f6ff", 2.4, -10)
    s += V.EL(26, 28, 20, 15, "#ffcf3f", 3.5)
    s += V.P("M 18 15 Q 14 28 18 42 L 23 42 Q 19 28 23 15 Z", V.INK, 0) + V.P("M 29 14 Q 25 28 29 43 L 34 43 Q 30 28 34 14 Z", V.INK, 0)
    s += V.EL(26, 28, 20, 15, "none", 3.5)
    s += V.CI(46, 26, 10, "#3b2620", 3) + V.CI(49, 23, 2.8, "#ffffff", 0) + V.CI(44, 23, 2.4, "#ffffff", 0)
    s += V.LN("M 48 17 Q 52 8 57 6 M 44 17 Q 45 9 49 5", V.INK, 2.2)
    s += V.P("M 6 28 L -2 26 L -2 30 Z", V.INK, 1.6)
    s += "</g>"
    return s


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


def main():
    work = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(prefix="grove_art_")
    os.makedirs(work, exist_ok=True)
    out = os.path.join(ROOT, "Art", "grove")
    out_v = os.path.join(ROOT, "Art", "v")
    os.makedirs(out, exist_ok=True)
    n = 0
    groups = [("beds", BEDS, 512, 512, (BW, BH)), ("icons", ICONS, 64, 64, None), ("big", BIG, 128, 128, None),
              ("small", SMALL, 32, 32, None), ("wide", WIDE, 128, 64, None)]
    for gname, items, w, h, box in groups:
        d = os.path.join(work, gname)
        render(d, items, w, h, box)
        for name in items:
            write_tga(Image.open(os.path.join(d, name + ".png")).convert("RGBA"), os.path.join(out, name + ".tga")); n += 1
    d = os.path.join(work, "fx")
    render(d, {"fx_grove_pollen": fx_pollen, "fx_grove_swarm": fx_swarm}, 256)
    for name in ("fx_grove_pollen", "fx_grove_swarm"):
        write_tga(Image.open(os.path.join(d, name + ".png")).convert("RGBA"), os.path.join(ROOT, "Art", name + ".tga")); n += 1
    # the cosmetics: the cosmetics canvas, cropped onto the 512 canvas of CatVector.lua (tools/setlib.py)
    d = os.path.join(work, "cos")
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    cos = {"grove_crown": ('<g %s>%s</g>' % (V.HEAD_TF, crown(False)), "head"),
           "grove_moon": ('<g %s>%s</g>' % (V.HEAD_TF, crown(True)), "head"),
           "grove_bee": ('<g %s>%s</g>' % (V.HEAD_TF, tinybee()), "acc")}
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
    with open(os.path.join(ROOT, "GroveArt.lua"), "w") as f:
        f.write("-- Generated by tools/make_grove_art.py. Do not edit by hand: change the drawing there and run it again.\n")
        f.write("-- Cross-Pollination cosmetics (the Peacebloom and Moonpetal Flower Crowns, the Tiny Bumblebee): texture, x, y, w, h (512 canvas), used u, v, kind\n")
        f.write("local ADDON, TCF = ...\nlocal V = TCF.VEC\n")
        f.write("\n".join(lines) + "\n")
    print("cross-pollination art: %d files" % n)
    return work


if __name__ == "__main__":
    main()
