"""Shared mini-game kit art (UI_ProfGames.lua): the particle atlas (rock chips, dust, sparks,
embers, a sparkle, petals, leaves, pollen, a water drop, steam, a crystal shard, a thread snip,
a coin), a shockwave ring, a soft glow, the Fresh charge pips, the grade stamp and the wooden
takeover sign. Same flat sticker style with thick dark outlines (INK) as the Casino and the cat.
Light parts are drawn pale so SetVertexColor can tint them (rock colour by biome, and so on).
Drawn as SVG, rendered by tools/render_svg.js (headless Chromium) and written as .tga by PIL.
usage: python3 tools/make_profgames_art.py [work_dir] -> Art/profgames/<name>.tga
"""
import math, os, shutil, subprocess, sys, tempfile
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_art import write_tga
from make_casino_art import P, L, C, E, R, shine, star, paw_print, INK, GOLD, GOLD2, RED

WOOD, WOOD2, WOOD3 = "#b97a45", "#d39558", "#8a5634"


def grad(gid, stops):
    s = "".join('<stop offset="%s" stop-color="%s" stop-opacity="%s"/>' % st for st in stops)
    return '<defs><radialGradient id="%s">%s</radialGradient></defs>' % (gid, s)


# ---------------------------------------------------------------- particle cells (32 x 32 each)
def chip(seed):
    pts = {0: "M 7 18 L 12 8 L 22 6 L 26 15 L 21 25 L 11 25 Z",
           1: "M 9 12 L 19 7 L 25 13 L 23 23 L 12 24 Z",
           2: "M 11 14 L 18 10 L 22 17 L 17 22 L 11 20 Z"}[seed]
    return P(pts, "#e6e2dc", 2.6) + L("M 12 12 L 17 10", "#ffffff", 2, .8)


def dust(seed):
    o = grad("d%d" % seed, [("0", "#ffffff", ".9"), (".6", "#ffffff", ".45"), ("1", "#ffffff", "0")])
    if seed == 0:
        o += C(13, 17, 9, "url(#d0)", 0) + C(20, 14, 8, "url(#d0)", 0) + C(18, 21, 7, "url(#d0)", 0)
    else:
        o += C(16, 16, 12, "url(#d1)", 0) + C(10, 12, 6, "url(#d1)", 0)
    return o


def spark():
    o = grad("s", [("0", "#ffffff", "1"), (".5", "#fff2a8", ".7"), ("1", "#ffb020", "0")])
    return o + C(16, 16, 15, "url(#s)", 0) + P(star(4, 14, 2.5, 16, 16), "#ffffff", 0)


def ember():
    o = grad("e", [("0", "#fff4c0", "1"), (".35", "#ffb347", ".9"), ("1", "#ff5a1f", "0")])
    return o + C(16, 16, 14, "url(#e)", 0)


def sparkle():
    return P(star(4, 14, 3.5, 16, 16), "#fff3a0", 2) + C(16, 16, 2.5, "#ffffff", 0)


def petal():
    return P("M 16 5 Q 26 13 16 27 Q 6 13 16 5 Z", "#ffb7cf", 2.4) + L("M 16 9 L 16 22", "#ff8fb1", 1.6, .8)


def leaf():
    return P("M 6 26 Q 6 8 26 6 Q 24 24 6 26 Z", "#8fd16a", 2.4) + L("M 8 24 Q 15 16 22 9", "#4f9a3a", 1.6)


def pollen():
    o = grad("p", [("0", "#fffbe0", "1"), (".5", "#ffe46b", ".85"), ("1", "#ffcc33", "0")])
    return o + C(16, 16, 13, "url(#p)", 0) + C(16, 16, 4, "#fff6b0", 0)


def drop():
    return P("M 16 5 Q 25 17 22 22 Q 16 29 10 22 Q 7 17 16 5 Z", "#7cc8ff", 2.4) + E(13, 19, 2, 3, "#ffffff", 0, .85)


def steam():
    o = grad("st", [("0", "#ffffff", ".85"), (".7", "#ffffff", ".35"), ("1", "#ffffff", "0")])
    return o + C(12, 18, 9, "url(#st)", 0) + C(19, 13, 9, "url(#st)", 0) + C(21, 20, 7, "url(#st)", 0)


def shard():
    return P("M 16 3 L 24 14 L 18 29 L 9 16 Z", "#9ff3ff", 2.4) + P("M 16 6 L 19 15 L 16 24 Z", "#e8feff", 0) \
        + L("M 12 15 L 16 6", "#ffffff", 1.4, .9)


def thread():
    return L("M 5 22 Q 10 6 16 16 Q 22 26 27 10", INK, 5) + L("M 5 22 Q 10 6 16 16 Q 22 26 27 10", "#ffffff", 2.6)


def coin():
    return C(16, 16, 12, GOLD, 2.6) + C(16, 16, 7.5, GOLD2, 0) + paw_print(16, 17, 0.12, "#fff2b0", None, 0) \
        + shine(11, 10, 3, 1.6, -35, .9)


CELLS = [lambda: chip(0), lambda: chip(1), lambda: chip(2), lambda: dust(0), lambda: dust(1), spark, ember, sparkle,
         petal, leaf, pollen, drop, steam, shard, thread, coin]


def particles():
    """the 256 x 64 atlas: 8 x 2 cells of 32 px (UI_ProfGames.lua UPG.CELLS)"""
    o = ""
    for i, fn in enumerate(CELLS):
        cx, cy = (i % 8) * 32, (i // 8) * 32
        o += '<g transform="translate(%d %d)">%s</g>' % (cx, cy, fn())
    return o


# ---------------------------------------------------------------- bits
def ring():
    o = grad("r", [("0", "#ffffff", "0"), (".72", "#ffffff", "0"), (".84", "#ffffff", ".95"), ("1", "#ffffff", "0")])
    return o + '<rect width="128" height="128" fill="url(#r)"/>'


def glow():
    return grad("g", [("0", "#ffffff", "1"), (".45", "#ffffff", ".5"), ("1", "#ffffff", "0")]) + '<rect width="128" height="128" fill="url(#g)"/>'


def pips():
    """a full Fresh pip (a lit candle flame in a ring) and an empty one, side by side (64 x 32)"""
    o = C(16, 16, 12, "#ffd25a", 3) + C(16, 16, 6.5, "#fff3c0", 0) + shine(12, 11, 3, 1.8, -35, .9)
    o += C(48, 16, 12, "#3a3046", 3) + C(48, 16, 6.5, "#2a2233", 0)
    return o


def stamp():
    """a pale wax-seal ring for grades (tinted by the grade colour)"""
    o = ""
    pts = []
    for k in range(32):
        a = math.radians(k * 360 / 32)
        r = 58 if k % 2 == 0 else 53
        pts.append("%.1f %.1f" % (64 + math.cos(a) * r, 64 + math.sin(a) * r))
    o += P("M " + " L ".join(pts) + " Z", "#f2f2f2", 5)
    o += C(64, 64, 42, "#ffffff", 4) + C(64, 64, 36, "#e9e9e9", 0, .6)
    o += shine(44, 40, 10, 5, -35, .7)
    return o


def sign():
    """a wooden plank sign with nails (the takeover views' sign plate), 512 x 128"""
    o = P("M 14 30 Q 10 22 20 18 L 492 14 Q 502 18 498 30 L 500 98 Q 504 110 492 112 L 22 116 Q 10 112 12 100 Z", WOOD, 6)
    o += L("M 30 44 Q 200 38 480 42", WOOD2, 4, .8) + L("M 34 72 Q 240 80 476 70", WOOD3, 3, .6)
    o += L("M 28 98 Q 260 92 484 98", WOOD2, 3, .6)
    o += R(40, 30, 432, 70, 16, "#4a2f20", 4)
    for x, y in ((28, 28), (484, 26), (28, 102), (486, 100)):
        o += C(x, y, 5, "#c9c3b8", 2.5) + C(x - 1.5, y - 1.5, 1.6, "#ffffff", 0)
    return o


GROUPS = [
    (256, 64, {"particles": particles}),
    (128, 128, {"ring": ring, "glow": glow, "stamp": stamp}),
    (64, 32, {"pips": pips}),
    (512, 128, {"sign": sign}),
]


def main():
    work = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
    out = os.path.join(os.path.dirname(HERE), "Art", "profgames")
    os.makedirs(out, exist_ok=True)
    n = 0
    for gi, (w, h, items) in enumerate(GROUPS):
        d = os.path.join(work, "g%d" % gi)
        shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
        for name, fn in items.items():
            open(os.path.join(d, name + ".svg"), "w").write(
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d">%s</svg>' % (w, h, fn()))
        subprocess.check_call(["node", os.path.join(HERE, "render_svg.js"), d, str(w), str(h)])
        for name in items:
            write_tga(Image.open(os.path.join(d, name + ".png")).convert("RGBA"), os.path.join(out, name + ".tga"))
            n += 1
    print("mini-game kit art:", n, "files in", out)


if __name__ == "__main__":
    main()
