# Town Hub look: the side-view battle's art (Art/skin/town/bt_*.tga). name -> (w, h, svg)
import math, random
from svglib import *
from uiart import GOLD, GOLD_H

BT = {}
def bt(name, w, h):
    def deco(fn):
        BT[name] = (w, h, fn)
        return fn
    return deco

@bt("vignette", 256, 256)
def vignette():
    # dark edges, clear middle (over the stage, under the HUD)
    return R(0, 0, 256, 256, rad([(0, "#000", 0), (0.55, "#000", 0), (0.85, "#000", 0.45), (1, "#000", 0.8)], 0.5, 0.5, 0.72), stroke=None)

@bt("shade", 64, 256)
def shade_v():
    # black at the top, clear at the bottom (the HUD's backing; turned over for the bottom strip)
    return R(0, 0, 64, 256, lin([(0, "#000", 0.86), (0.45, "#000", 0.5), (1, "#000", 0)]), stroke=None)

@bt("burst", 256, 256)
def burst():
    # a critical hit's burst behind the number: a spiky star with an ink outline
    def star(cx, cy, n, r0, r1, rot=0, jitter=0.0, seed=3):
        rnd = random.Random(seed)
        pts = []
        for k in range(2 * n):
            a = rot + math.pi * k / n
            r = (r1 if k % 2 == 0 else r0) * (1 + (rnd.random() - 0.5) * jitter)
            pts.append("%.1f %.1f" % (cx + math.cos(a) * r, cy + math.sin(a) * r))
        return "M" + " L".join(pts) + " Z"
    o = [C(128, 128, 118, rad([(0, "#ffd070", 0.55), (0.6, "#ff7a20", 0.25), (1, "#ff5010", 0)]), stroke=None)]
    o.append(P(star(128, 128, 14, 64, 118, 0.1, 0.25), rad([(0, "#fff6c8"), (0.45, "#ffc640"), (0.8, "#f07a1a"), (1, "#c0401a")]), stroke=INK, sw=6))
    o.append(P(star(128, 128, 14, 42, 78, 0.32, 0.2, 7), rad([(0, "#ffffff"), (0.6, "#fff0a0"), (1, "#ffc640")]), stroke=None, extra='opacity=".9"'))
    return "".join(o)

@bt("fg", 1024, 128)
def fg():
    # the foreground: rocks and grass along the bottom, dark (tinted by zone in the game); tiles left to right
    rnd = random.Random(11)
    base = "#26232b"
    top = []
    x = 0
    pts = [(0, 96)]
    while x < 1024:
        x += rnd.randint(24, 70)
        pts.append((min(1024, x), rnd.randint(70, 104)))
    pts[-1] = (1024, 96)
    d = "M0 128 L" + " L".join("%d %d" % p for p in pts) + " L1024 128 Z"
    o = [P(d, lin([(0, "#3a3640"), (0.3, base), (1, "#121016")]), stroke=INK, sw=4)]
    # rocks
    for k in range(9):
        cx = 40 + k * 118 + rnd.randint(-20, 20); w = rnd.randint(50, 90); h = rnd.randint(26, 44)
        y = 100
        rock = "M%d %d Q%d %d %d %d Q%d %d %d %d Z" % (cx - w / 2, y, cx - w / 3, y - h, cx, y - h - 4, cx + w / 2.5, y - h + 6, cx + w / 2, y)
        o.append(P(rock, lin([(0, "#4a4550"), (1, "#1e1b22")]), stroke=INK, sw=4))
        o.append(P("M%d %d Q%d %d %d %d" % (cx - w / 4, y - h * 0.6, cx, y - h - 2, cx + w / 4, y - h * 0.7), stroke="#6a6470", sw=2.5, extra='opacity=".7"'))
    # grass tufts
    for k in range(26):
        cx = rnd.randint(10, 1014); y = rnd.randint(92, 112)
        blades = []
        for j in range(5):
            a = -math.pi / 2 + (j - 2) * 0.32 + (rnd.random() - 0.5) * 0.2
            L = rnd.randint(14, 30)
            blades.append("M%d %d Q%.1f %.1f %.1f %.1f" % (cx + (j - 2) * 3, y, cx + (j - 2) * 5, y - L * 0.6, cx + math.cos(a) * L, y + math.sin(a) * L))
        o.append(P(" ".join(blades), stroke=INK, sw=5))
        o.append(P(" ".join(blades), stroke="#3c3844", sw=2.4))
    return "".join(o)

@bt("abar", 512, 128)
def abar():
    # the ability bar's frame: gold rails round a dark panel, red gems and gold wings at the ends
    # (three slices in the game: 0-112, 112-400 stretched, 400-512)
    o = []
    for side in (0, 1):
        def X(x): return x if side == 0 else 512 - x
        wing = "M%g 64 L%g 22 L%g 40 L%g 30 L%g 52 L%g 64 L%g 76 L%g 98 L%g 88 L%g 106 Z" % (
            X(20), X(72), X(64), X(92), X(92), X(112), X(92), X(92), X(64), X(72))
        o.append(P(wing, lin([(0, "#b0222a"), (1, "#4a0a10")]), stroke=INK, sw=3.5))
        o.append(P("M%g 64 L%g 34 L%g 64 L%g 94 Z" % (X(56), X(100), X(112), X(100)), lin(GOLD), stroke=INK, sw=3))
        o.append(C(X(84), 64, 12, rad([(0, "#ffb0b0"), (0.4, "#e0283a"), (1, "#6a0812")], 0.35, 0.35, 0.7), stroke=INK, sw=2.5))
        o.append(C(X(80), 60, 3.5, "#ffffff", stroke=None, extra='opacity=".85"'))
    o.append(R(104, 26, 304, 76, lin([(0, "#24324f"), (0.5, "#141d33"), (1, "#0a0f1c")]), rx=10, stroke=INK, sw=4))
    o.append(R(104, 26, 304, 76, "none", rx=10, stroke=lin(GOLD), sw=5))
    o.append(R(110, 32, 292, 64, "none", rx=7, stroke="#3a2408", sw=2))
    o.append(R(112, 34, 288, 10, "#8aa0d8", rx=5, stroke=None, extra='opacity=".12"'))
    return "".join(o)

@bt("beam", 128, 512)
def beam():
    # a shaft of light from above (added, tinted by zone)
    return P("M44 0 L84 0 L128 512 L0 512 Z", lin([(0, "#ffffff", 0.9), (0.6, "#ffffff", 0.35), (1, "#ffffff", 0)]), stroke=None)

@bt("ring", 256, 128)
def ring():
    # a glowing ring on the ground under a fighter (added): two arcs with gaps, as in browser battlers
    o = [E(128, 64, 116, 48, "none", stroke="#ffb040", sw=9, extra='opacity=".35"')]
    o.append(P("M20 70 A116 48 0 0 0 236 70", stroke="#ffd070", sw=7))
    o.append(P("M40 34 A116 48 0 0 1 100 18", stroke="#ffd070", sw=5, extra='opacity=".8"'))
    o.append(P("M156 18 A116 48 0 0 1 216 34", stroke="#ffd070", sw=5, extra='opacity=".8"'))
    o.append(E(128, 64, 100, 38, rad([(0, "#ffb040", 0.35), (1, "#ffb040", 0)]), stroke=None))
    return "".join(o)

@bt("unit", 512, 128)
def unit():
    # the party frame's plate (top left of the battle): a dark plate with a gold rim, a notch for the portrait
    o = [P("M60 14 H470 Q494 14 494 38 V90 Q494 114 470 114 H60 Z", "#0a0604", stroke=None, extra='opacity=".85"')]
    o.append(P("M64 18 H468 Q490 18 490 40 V88 Q490 110 468 110 H64 Z", lin([(0, "#263454"), (1, "#0e1628")]), stroke=lin(GOLD), sw=4))
    o.append(P("M70 24 H466", stroke="#8aa0d8", sw=3, extra='opacity=".2"'))
    return "".join(o)
