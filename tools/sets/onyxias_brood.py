"""Onyxia's Brood set (1.9.0): Onyxia herself, shrunk to a cartoon black dragon curled on the cat's head
(her wings slowly beat, her violet eye glows and smoke curls from her nostril), black dragonscale
spaulders gripped by bone talons, a scale vest with an Onyxia tooth pendant, the Onyxia Scale Cloak with
its fire-proof ember hem, a dragon-fang axe and Deep Breath: a carpet of fire with Onyxian whelps
flitting about. Black scales, purple and violet accents, orange-red fire.
Given whole only for killing Onyxia in WoW with TapCatForever on (RealDungeons.lua), never in Adventure.
  python3 tools/sets/onyxias_brood.py            -> Art/v/k_onyxia_*.tga, Art/onyxia_*.tga, Sets/OnyxiasBrood.lua
  python3 tools/set_preview.py tools/sets/onyxias_brood.py <out>   -> animated preview
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: black dragon scale with a violet sheen, purple wing membrane, bone horns, dragonfire
BLK, BLK2, BLK3 = "#262030", "#372d42", "#56486a"
BELLY, BELLY2 = "#6a4a8c", "#8a68b0"
VIO, VIO2, VIO3, VIOC = "#6d34a8", "#9a5ae0", "#c58cff", "#f0dcff"
MEMB, MEMB2, MEMBV = "#3d1858", "#56237c", "#261038"
BONE, BONE2, BONED = "#ece2cc", "#cbbd9e", "#8c7f66"
FIRE, FIRE2, FIRE3, FIREC = "#d8321a", "#ff6a1e", "#ffa53a", "#ffe6a6"
LEATH = "#3e2552"

def frames(n, fn, seed=1900):
    return {"fl%d" % (k + 1): fn(random.Random(seed + k), k) for k in range(n)}

# a blur whose region is the whole canvas, so a glow is never cut off into a box
WIDEBLUR = ('<defs><filter id="wblur" filterUnits="userSpaceOnUse" x="-400" y="-400" width="1100" height="1100">'
            '<feGaussianBlur stdDeviation="5"/></filter></defs>')
def blur(s): return WIDEBLUR + '<g filter="url(#wblur)">%s</g>' % s

def sprite(inner, S=64):
    """a particle sprite: the drawing centred in an exact S x S box (faint corner dots fix the crop)"""
    dots = ('<rect x="2" y="2" width="1" height="1" fill="#fff" opacity=".03"/>'
            '<rect x="%d" y="%d" width="1" height="1" fill="#fff" opacity=".03"/>' % (1 + S, 1 + S))
    return '<g transform="translate(%.1f %.1f)">%s</g>%s' % (2 + S / 2.0, 2 + S / 2.0, inner, dots)

def cub(p0, p1, p2, p3, t):
    u = 1 - t
    return (u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
            u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1])

def pts_d(pts, close=False):
    return "M " + " L ".join("%.1f %.1f" % p for p in pts) + (" Z" if close else "")

def rot(x, y, cx, cy, a):
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    return (cx + (x - cx) * ca - (y - cy) * sa, cy + (x - cx) * sa + (y - cy) * ca)

def ribbon(pts, w0, w1):
    """the outline of a tapering ribbon along a polyline, w0 wide at the start, w1 at the end"""
    L, R = [], []
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        a = pts[max(0, i - 1)]; b = pts[min(n - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln, dx / ln
        w = (w0 + (w1 - w0) * i / float(n - 1)) / 2.0
        L.append((x + nx * w, y + ny * w)); R.append((x - nx * w, y - ny * w))
    return pts_d(L + R[::-1], True)

def smooth(pts, k=3):
    """Catmull-Rom style resampling of a polyline, k points per segment"""
    out = []
    P_ = [pts[0]] + pts + [pts[-1]]
    for i in range(1, len(P_) - 2):
        p0, p1, p2, p3 = P_[i - 1], P_[i], P_[i + 1], P_[i + 2]
        for j in range(k):
            t = j / float(k)
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[c]) + (-p0[c] + p2[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t2 + (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * t3) for c in (0, 1)))
    out.append(pts[-1])
    return out

def flame(x, y, h, w, lean=0.0, ink=3.0, cols=(FIRE, FIRE2, FIRE3, FIREC)):
    """a small sticker flame standing on (x, y), in dragonfire colours"""
    out = ""
    for k, (s, col) in enumerate(zip((1.0, 0.72, 0.46, 0.24), cols)):
        hh, ww, tx = h * s, w * s, x + lean * s
        by = y - h * (1 - s) * 0.18
        d = ("M %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z"
             % (x - ww, by, x - ww * 1.15, by - hh * 0.45, tx - ww * 0.45, by - hh * 0.72, tx, by - hh,
                tx + ww * 0.55, by - hh * 0.66, x + ww * 1.15, by - hh * 0.42, x + ww, by, x, by + ww * 0.95, x - ww, by))
        out += P(d, col, ink if k == 0 else 0)
    return out

def dscales(x0, y0, x1, y1, r, fill=BLK2, rim=VIO, clip=None, rims_only=False, rimw=2.0):
    """rows of pointed dragon scales filling a box; upper rows overlap lower ones, every scale has a violet rim"""
    rows = []
    y, row = y0, 0
    while y <= y1:
        rows.append((y, row)); y += r * 1.0; row += 1
    s = ""
    for y, row in reversed(rows):
        x = x0 + (r if row % 2 else 0)
        while x <= x1 + r:
            rd = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x - r * 0.72, y + r * 0.55, x - r * 0.5, y + r * 1.15, x, y + r * 1.36,
                                                                           x + r * 0.5, y + r * 1.15, x + r * 0.72, y + r * 0.55)
            if rims_only:
                s += LN(rd, "#ffffff", rimw)
            else:
                d = "M %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Z" % (
                    x - r, y, x - r, y + r * 0.5, x - r * 0.7, y + r * 1.3, x, y + r * 1.62, x + r * 0.7, y + r * 1.3, x + r, y + r * 0.5, x + r, y)
                s += '<path d="%s" fill="%s" stroke="%s" stroke-width="1.8" stroke-linejoin="round"/>' % (d, fill, INK)
                s += LN(rd, rim, rimw)
                s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x - r * 0.6, y + r * 0.35, x - r * 0.35, y + r * 0.15, x - r * 0.05, y + r * 0.2), BLK3, 1.6)
            x += 2 * r
    if clip: s = '<g clip-path="url(#%s)">%s</g>' % (clip, s)
    return s

def horn(b0, c1, c2, tip, c3, c4, b1, col=BONE, tipcol=BLK2, rings=3, ink=3.5):
    """a curved horn or spike: outer curve b0 -> tip, inner curve tip -> b1, ridges and a dark tip"""
    d = "M %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f Z" % (b0 + c1 + c2 + tip + c3 + c4 + b1)
    s = P(d, col, 0)
    tt = 0.7
    poly = [cub(b0, c1, c2, tip, tt + (1 - tt) * i / 8.0) for i in range(9)] + [cub(tip, c3, c4, b1, (1 - tt) * i / 8.0) for i in range(1, 9)]
    s += P(pts_d(poly, True), tipcol, 0)
    for k in range(1, rings + 1):
        t = 0.12 + 0.5 * k / float(rings + 1)
        a, b = cub(b0, c1, c2, tip, t), cub(tip, c3, c4, b1, 1 - t)
        s += LN("M %.1f %.1f L %.1f %.1f" % (a[0], a[1], b[0], b[1]), BONED, 1.8)
    return s + P(d, "none", ink)

# ---------------------------------------------------------------- helm: Onyxia curled on the head (head space)
# She lies across the top of the head facing left: her head and long neck on the left, her body on the crown,
# her tail curling down past the right ear, one front claw hooked over the brow. The wings are animation
# frames (the base drawing has none), so they can beat.
EYE = (47, 4)
NOSE = (13, 10)
MOUTH = (24, 22)
WROOT = (150, 6)
# she sits lower than she is drawn (so her wings and horns stay inside the canvas), her head a size up
SHIFT = 'transform="translate(0 24)"'
HEADG = 'transform="translate(76 10) scale(1.3) translate(-76 -10)"'
def lower(s): return '<g %s>%s</g>' % (SHIFT, s)
def onhead(s): return HEAD(lower('<g %s>%s</g>' % (HEADG, s)))

BODY = "M 98 44 C 96 22 116 4 146 2 C 176 0 196 14 198 34 C 200 48 184 54 160 52 C 136 54 112 54 98 44 Z"
NECK = "M 112 12 C 98 2 88 -4 74 -6 L 66 20 C 80 22 92 30 104 42 Z"
HEADP = ("M 84 -2 C 80 -10 66 -14 54 -10 C 44 -8 36 -4 26 0 C 16 2 8 4 6 10 C 4 15 8 18 14 18 "
         "L 38 18 C 30 20 18 22 14 26 C 12 30 18 33 26 32 C 40 31 56 30 68 26 C 80 22 88 12 84 -2 Z")
SNOUT_TOP = "M 54 -10 C 44 -8 36 -4 26 0 C 16 2 8 4 6 10"
MOUTH_D = "M 14 18 L 38 18 C 30 20 18 22 14 26 Z"
TAIL = [(194, 34), (212, 44), (222, 62), (218, 82), (206, 94), (196, 96)]

def spine(x, y, h, lean=0.0, w=5.0):
    """one dorsal spike: dark with a violet tip"""
    tx, ty = x + lean, y - h
    return (P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - w, y, tx, ty, x + w, y), BLK2, 2.6)
            + P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - w * 0.45 + lean * 0.55, y - h * 0.55, tx, ty, x + w * 0.45 + lean * 0.55, y - h * 0.55), VIO2, 0))

def claw(x, y, sx=1.0, n=3, sz=1.0):
    """a little foot hooked over an edge: a scaly toe pad and bone talons pointing down"""
    s = P("M %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f Z" % (
        x - 10 * sz, y - 4 * sz, x - 12 * sz, y + 6 * sz, x - 6 * sz, y + 10 * sz, x, y + 10 * sz,
        x + 6 * sz, y + 10 * sz, x + 12 * sz, y + 6 * sz, x + 10 * sz, y - 4 * sz), BLK2, 3)
    for i in range(n):
        tx = x + (i - (n - 1) / 2.0) * 6.5 * sz
        s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (tx - 2.6 * sz, y + 8 * sz, tx - 2 * sz, y + 13 * sz,
                                                                         tx + sx * 1.5 * sz, y + 17 * sz, tx + 1.5 * sz, y + 12 * sz, tx + 2.6 * sz, y + 8 * sz), BONE, 1.8)
    return s

def tail():
    pts = smooth(TAIL, 4)
    d = ribbon(pts, 22, 5)
    s = P(d, BLK, 3.5)
    # belly stripe along the inner side, spikes along the outer side
    inner = [(x - 4, y + 2) for x, y in pts[2:-3]]
    s += LN(pts_d(inner), BELLY, 3, .9)
    for t in (0.18, 0.42, 0.64):
        i = int(t * (len(pts) - 1))
        (x, y), (x2, y2) = pts[i], pts[i + 1]
        dx, dy = x2 - x, y2 - y
        ln = math.hypot(dx, dy) or 1
        nx, ny = dy / ln, -dx / ln     # outward (right-hand side of the curve)
        w = 11 * (1 - t * 0.7)
        bx, by = x + nx * w * 0.7, y + ny * w * 0.7
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (bx - dx / ln * 4, by - dy / ln * 4, bx + nx * 9, by + ny * 9, bx + dx / ln * 4, by + dy / ln * 4), VIO2, 2)
    # the spade at the tip
    x, y = TAIL[-1]
    s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x + 6, y - 4, x - 6, y - 10, x - 16, y + 2, x - 4, y + 8), VIO, 3)
    s += LN("M %.1f %.1f L %.1f %.1f" % (x + 3, y - 1, x - 11, y + 1), VIO3, 1.6)
    return s

def wing(angle, far=False):
    """one wing raised from the shoulder (WROOT), turned by angle; the far one is darker and behind"""
    rx, ry = WROOT
    arm = [(rx, ry), (rx + 20, ry - 13), (rx + 42, ry - 16)]       # shoulder, elbow, wrist
    tips = [(rx + 92, ry - 12), (rx + 90, ry + 10), (rx + 74, ry + 28), (rx + 48, ry + 34)]
    if far:
        arm = [(x - 34, y - 2) for x, y in arm]
        tips = [(rx - 34 + (x - rx) * 0.86, y - 6) for x, y in tips]
    R = lambda p: rot(p[0], p[1], arm[0][0], arm[0][1], angle)
    arm = [R(p) for p in arm]; tips = [R(p) for p in tips]
    wx, wy = arm[2]
    # membrane: shoulder -> wrist -> first tip, then scallops between finger tips back to the body
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f" % (arm[0] + arm[1] + arm[2] + tips[0])
    prev = tips[0]
    for t in tips[1:]:
        mx, my = (prev[0] + t[0]) / 2.0, (prev[1] + t[1]) / 2.0
        cx, cy = mx + (wx - mx) * 0.28, my + (wy - my) * 0.28
        d += " Q %.1f %.1f %.1f %.1f" % (cx, cy, t[0], t[1])
        prev = t
    end = (arm[0][0] + 6, arm[0][1] + 22) if not far else (arm[0][0] + 4, arm[0][1] + 16)
    end = R(end) if False else end
    d += " Q %.1f %.1f %.1f %.1f Z" % ((prev[0] + end[0]) / 2.0 + 4, (prev[1] + end[1]) / 2.0 + 4, end[0], end[1])
    mem, mem2 = (MEMB, MEMB2) if not far else ("#2a1040", "#3a1756")
    s = P(d, mem, 3.5)
    # a lighter inner panel and veins
    for t in tips[1:]:
        s += LN("M %.1f %.1f L %.1f %.1f" % (wx, wy, (wx + t[0]) / 2.0 + 2, (wy + t[1]) / 2.0 + 2), mem2, 7 if not far else 5, .8)
    # finger bones from the wrist to every tip
    for t in tips:
        dd = "M %.1f %.1f L %.1f %.1f" % (wx, wy, t[0], t[1])
        s += LN(dd, INK, 5.5) + LN(dd, BLK3 if not far else BLK2, 2.6)
    # the arm along the leading edge and the thumb claw at the wrist
    ad = "M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (arm[0] + arm[1] + arm[2])
    s += LN(ad, INK, 10) + LN(ad, BLK2 if not far else BLK, 6)
    if not far:
        s += LN(ad, BLK3, 1.6)
    s += CI(wx, wy, 4.5, BLK2, 3)
    th = R((rx + 42, ry - 16))
    s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (th[0] - 3, th[1] - 2, th[0] - 2 + (wx - arm[1][0]) * 0.0, th[1] - 12, th[0] + 3, th[1] - 3), BONE, 1.8)
    # violet glow along the trailing edge of the near wing
    if not far:
        s += LN("M " + " L ".join("%.1f %.1f" % t for t in tips), VIO2, 1.6, .9)
    return s

def dragon(pose=None):
    """the whole dragon; pose = (near wing angle, far wing angle) adds the wings, None leaves them out"""
    s = ""
    if pose: s += wing(pose[1], far=True)
    s += tail()
    # the hind leg behind the body, its foot gripping the head
    s += P("M 168 40 C 176 44 180 52 176 58 L 160 58 C 158 50 160 44 168 40 Z", BLK, 3) + claw(170, 54, 1, 3, 0.85)
    # the body with belly plates along its underside and spines along the back
    for x, h in ((120, 9), (136, 11), (152, 11), (168, 10), (184, 8)):
        y = 4 + ((x - 148) / 52.0) ** 2 * 18
        s += spine(x, y + 4, h, lean=4)
    s += P(BODY, BLK, 4.5)
    s += '<clipPath id="onybody"><path d="%s"/></clipPath>' % BODY
    s += dscales(96, 2, 200, 40, 6.5, fill=BLK, rim=BLK3, clip="onybody", rimw=1.4)
    s += P("M 104 46 C 130 52 160 52 190 44 C 184 54 160 56 140 55 C 122 55 110 52 104 46 Z", BELLY, 0)
    for x in (116, 130, 144, 158, 172): s += LN("M %d %d L %d %d" % (x, 47 + abs(x - 144) * -0.02, x - 2, 54), BLK, 1.6)
    s += P(BODY, "none", 4.5)
    s += LN("M 112 18 C 126 8 150 4 176 10", "#5a4a68", 2.2, .8)
    # the neck: spines on top, belly plates underneath
    for x, y, h in ((98, 0, 8), (86, -4, 8)):
        s += spine(x, y + 3, h, lean=3, w=4.5)
    s += P(NECK, BLK, 4.5)
    s += P("M 66 20 C 80 22 92 30 104 42 L 98 44 C 88 34 78 28 66 26 Z", BELLY, 0)
    for x, y in ((76, 24), (86, 30), (95, 37)): s += LN("M %d %d l -3 5" % (x, y), BLK, 1.5)
    s += P(NECK, "none", 4.5)
    # the front claw hooked over the brow
    s += P("M 104 30 C 110 34 114 44 112 54 L 100 54 C 98 46 98 38 104 30 Z", BLK, 3) + claw(106, 50, -1, 3, 0.9)
    # horns sweeping back from the crown of her head, a frill at the jaw (the head is drawn a size up: HEADG)
    s += '<g %s>' % HEADG
    s += horn((70, -2), (78, -8), (90, -12), (101, -19), (94, -8), (86, -2), (78, 4), rings=3)
    s += horn((60, -8), (66, -14), (76, -17), (86, -19), (80, -12), (72, -6), (68, -2), rings=2, ink=3)
    s += horn((72, 22), (80, 26), (88, 30), (96, 34), (88, 26), (82, 20), (78, 14), col=BLK3, tipcol=VIO2, rings=0, ink=2.6)
    # the head
    s += P(HEADP, BLK, 4.5)
    s += P(MOUTH_D, "#3a0a10", 0)
    s += '<g opacity=".95">%s</g>' % P("M 16 19 L 36 19 C 28 21 20 22 16 24 Z", FIRE2, 0)
    for x in (18, 25, 32): s += P("M %d 18 L %d 21.5 L %d 18 Z" % (x - 1.8, x, x + 1.8), BONE, 1)
    s += P("M 20 25.5 L 22 23 L 24 25.2 Z", BONE, 1)
    s += LN(SNOUT_TOP, "#5a4a68", 2.2, .9)
    s += P("M 26 32 C 40 31 56 30 68 26 L 66 22 C 54 26 40 27 26 28 Z", BELLY, 0)
    # brow ridge, nostril, cheek scales
    s += P("M 36 -2 C 42 -8 54 -8 60 -2 C 54 -4 44 -4 36 -2 Z", BLK3, 2.4)
    s += EL(NOSE[0], NOSE[1], 3.2, 1.8, "#08050a", 0, rot=-20)
    for x, y in ((60, 10), (68, 6), (64, 16)): s += LN("M %d %d q 3 3 6 0" % (x, y), BLK3, 1.4)
    # the eye: violet with a slit pupil and a white glint
    ex, ey = EYE
    s += EL(ex, ey, 7.5, 4.6, VIO3, 2.4, rot=-8) + EL(ex, ey, 4.4, 3.4, VIO2, 0, rot=-8)
    s += EL(ex + 0.5, ey, 1.2, 3.4, "#160a22", 0) + CI(ex - 2.4, ey - 1.6, 1.3, "#ffffff", 0)
    s += '</g>'
    if pose: s += wing(pose[0])
    return HEAD(lower(s))

WING_POSES = [(-8, -6), (4, 4), (16, 14)]
def helm(): return dragon(None)
def helm_wings(k): return (dragon(WING_POSES[k]), True)

def helm_eye():
    ex, ey = EYE
    return onhead(blur(EL(ex, ey, 12, 8, VIO3, 0)) + EL(ex, ey, 4.4, 3.4, VIOC, 0, rot=-8) + EL(ex + 0.5, ey, 1.2, 3.4, "#2a1040", 0))

def helm_mouth():
    x, y = MOUTH
    return onhead(blur(EL(x - 2, y, 14, 6, FIRE2, 0)) + P("M 16 19 L 36 19 C 28 21 20 22 16 24 Z", FIRE3, 0))

# ---------------------------------------------------------------- shoulders: talon-gripped dragonscale (body space)
def pauldron_dome():
    cx, cy = SH_C
    return "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 32, cy + 10, cx + 28, cy - 26, cx - 6, cy - 24,
        cx - 40, cy - 22, cx - 42, cy + 12, cx - 4, cy + 26, cx + 32, cy + 10)

def pauldron():
    cx, cy = SH_C
    s = ""
    # two swept black horns with violet tips
    s += horn((cx - 34, cy - 12), (cx - 50, cy - 20), (cx - 60, cy - 34), (cx - 62, cy - 52), (cx - 50, cy - 38), (cx - 38, cy - 28), (cx - 20, cy - 20),
              col=BLK3, tipcol=VIO2, rings=2)
    s += horn((cx - 16, cy - 20), (cx - 24, cy - 34), (cx - 24, cy - 48), (cx - 16, cy - 62), (cx - 12, cy - 46), (cx - 4, cy - 34), (cx + 2, cy - 22),
              col=BLK3, tipcol=VIO2, rings=2)
    dome = pauldron_dome()
    s += P(dome, BLK, 5)
    s += '<clipPath id="onypaul"><path d="%s"/></clipPath>' % dome
    s += dscales(cx - 46, cy - 30, cx + 36, cy + 22, 8, clip="onypaul")
    s += P(dome, "none", 5)
    # three bone talons gripping over the top of the dome
    for x0, y0, x1, y1 in ((cx - 30, cy - 18, cx - 38, cy + 4), (cx - 10, cy - 24, cx - 14, cy + 2), (cx + 12, cy - 20, cx + 18, cy + 2)):
        d = "M %d %d Q %d %d %d %d" % (x0, y0, (x0 + x1) / 2 - 8, (y0 + y1) / 2 - 4, x1, y1)
        s += LN(d, INK, 9) + LN(d, BONE, 5) + LN(d, "#ffffff", 1.4, .6)
        s += P("M %d %d L %d %d L %d %d Z" % (x1 - 4, y1 - 2, x1 + 1, y1 + 8, x1 + 4, y1 - 1), BONE, 2)
    # violet leather hem with ember studs
    hem = "M %d %d Q %d %d %d %d" % (cx - 40, cy + 10, cx - 6, cy + 26, cx + 30, cy + 8)
    s += LN(hem, INK, 10) + LN(hem, LEATH, 6)
    for t in (0.15, 0.4, 0.65, 0.88):
        x, y = cub((cx - 40, cy + 10), (cx - 28, cy + 21), (cx + 18, cy + 20), (cx + 30, cy + 8), t)
        s += CI(x, y, 2.8, FIRE3, 1.8)
    # a violet gem between the talons
    s += GEM(cx - 4, cy - 6, 6, VIO2)
    return BOTH(s)

def pauldron_rims():
    cx, cy = SH_C
    return BOTH('<clipPath id="onypaulm"><path d="%s"/></clipPath>' % pauldron_dome()
                + dscales(cx - 46, cy - 30, cx + 36, cy + 22, 8, clip="onypaulm", rims_only=True))

def pauldron_glow():
    cx, cy = SH_C
    return BOTH(blur(CI(cx - 4, cy - 6, 12, VIO3, 0)) + CI(cx - 4, cy - 6, 3.5, VIOC, 0))

# ---------------------------------------------------------------- chest: scale vest with the Onyxia tooth pendant (body space)
FANGS = [(-44, 132, 6), (-32, 142, 7), (-18, 150, 8), (18, 150, 8), (32, 142, 7), (44, 132, 6)]
PEND = (128, 164)
def chest():
    s = P(BODY_OUT, BLK, 5)
    s += dscales(56, 110, 204, 214, 9, clip="chestclip")
    s += P(BODY_OUT, "none", 5)
    # violet sash down the middle
    s += P("M 116 124 L 140 124 L 146 214 L 110 214 Z", LEATH, 3.5)
    s += LN("M 120 130 L 116 210", VIO, 1.6) + LN("M 136 130 L 140 210", VIO, 1.6)
    # the cord of the pendant and its little fangs
    cord = "M 82 124 Q 128 170 174 124"
    s += LN(cord, INK, 7) + LN(cord, "#7a5a3a", 3.5)
    for dx, y, L in FANGS:
        x = 128 + dx
        s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x - 3, y - 2, x - 2, y + L * 0.6, x + (0.5 if dx > 0 else -0.5), y + L,
                                                                         x + 2, y + L * 0.6, x + 3, y - 2), BONE, 2)
    # the tooth: a big curved fang in a black claw setting with an ember gem
    px, py = PEND
    s += P("M %d %d C %d %d %d %d %d %d C %d %d %d %d %d %d Z" % (px - 11, py - 4, px - 12, py + 14, px - 6, py + 28, px + 4, py + 38,
                                                               px + 2, py + 26, px + 12, py + 12, px + 11, py - 4), BONE, 3.5)
    s += LN("M %d %d C %d %d %d %d" % (px - 5, py, px - 6, py + 12, px - 2, py + 24), "#ffffff", 2, .7)
    s += LN("M %d %d C %d %d %d %d" % (px + 5, py + 2, px + 5, py + 14, px + 2, py + 26), BONED, 1.6)
    s += P("M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (px - 14, py - 2, px - 14, py - 14, px, py - 16, px + 14, py - 14, px + 14, py - 2,
                                                               px, py + 4, px - 14, py - 2), BLK2, 3)
    s += GEM(px, py - 6, 5.5, FIRE2)
    # belt with violet studs
    s += RC(60, 198, 136, 14, LEATH, 4, 4)
    for x in (72, 90, 108, 148, 166, 184): s += CI(x, 205, 2.6, VIO2, 1.6)
    s += RC(116, 195, 24, 19, BLK2, 4, 4) + GEM(128, 204.5, 4.5, VIO2)
    return s

def chest_rims():
    return dscales(56, 110, 204, 214, 9, clip="chestclip", rims_only=True)

def chest_glow():
    px, py = PEND
    return blur(CI(px, py - 6, 14, FIRE2, 0)) + CI(px, py - 6, 3.6, FIREC, 0)

# ---------------------------------------------------------------- cape: the Onyxia Scale Cloak (side drapes)
def cape():
    s = ""
    for i, (out, inn) in enumerate(zip(DRAPE_OUT, DRAPE_IN)):
        cid = "onycape%d" % i
        s += P(out, BLK, 5)
        s += '<clipPath id="%s"><path d="%s"/></clipPath>' % (cid, out)
        s += dscales(20, 100, 236, 216, 8, fill=BLK2, rim=VIO, clip=cid, rimw=1.6)
        s += P(out, "none", 5)
        s += P(inn, MEMB2, 3)
        s += LN(inn.split(" Z")[0], VIO, 1.4, .7)
    # the ember hem along the outer edges (Onyxia's scales shrug off fire)
    for side in DRAPE_EDGE:
        pts = qpts(*side, n=8)
        d = "M " + " L ".join("%.1f %.1f" % (x + (4 if x < 128 else -4), y) for x, y in pts)
        s += LN(d, INK, 9) + LN(d, FIRE, 6) + LN(d, FIRE3, 2.2)
    # clasps at the collar: little black dragon heads
    for sx in (-1, 1):
        x, y = 128 + sx * 50, 112
        s += CI(x, y, 6.5, BLK2, 3.5) + CI(x - sx * 1.5, y - 1, 1.6, VIO3, 0)
    return s

def cape_hem():
    s = ""
    for side in DRAPE_EDGE:
        pts = qpts(*side, n=8)
        d = "M " + " L ".join("%.1f %.1f" % (x + (4 if x < 128 else -4), y) for x, y in pts)
        s += LN(d, "#ffffff", 7)
    return s

# ---------------------------------------------------------------- weapon: Broodfang axe (right paw)
HL = 112
def axe_blade():
    y = -HL
    return ("M 4 %d C 24 %d 44 %d 50 %d C 52 %d 46 %d 36 %d C 32 %d 20 %d 4 %d Z"
            % (y - 30, y - 42, y - 38, y - 14, y + 6, y + 24, y + 36, y + 28, y + 18, y + 16))

def axe():
    y = -HL
    s = ""
    # the shaft: dark wood wrapped in violet leather
    s += RC(-5.5, y - 36, 11, HL + 66, "#2e2226", 4)
    for yy in range(-30, 20, 12): s += LN("M -5 %d L 5 %d" % (yy, yy - 5), VIO, 2.4)
    s += CI(0, 32, 7, BLK2, 3.5) + P("M -4 37 L 0 50 L 4 37 Z", BONE, 2)
    # the blade: a great curved black fang with a violet edge
    blade = axe_blade()
    s += P(blade, BLK2, 5)
    s += P("M 26 %d C 38 %d 46 %d 47 %d C 46 %d 41 %d 36 %d C 36 %d 33 %d 26 %d Z" % (y - 34, y - 32, y - 22, y - 12, y + 4, y + 18, y + 28, y + 12, y - 12, y - 34), BLK3, 0)
    s += LN("M 8 %d C 26 %d 44 %d 50 %d C 52 %d 46 %d 36 %d" % (y - 28, y - 40, y - 36, y - 14, y + 6, y + 24, y + 36), VIO2, 2.6)
    # a back spike of bone and the fang tip on top
    s += horn((-4, y - 6), (-16, y - 8), (-28, y - 2), (-40, y + 8), (-26, y + 6), (-14, y + 6), (-4, y + 8), rings=2, ink=3)
    s += horn((-6, y - 32), (-6, y - 46), (-2, y - 60), (4, y - 72), (6, y - 58), (8, y - 46), (6, y - 32), rings=2, ink=3)
    # the socket where blade meets shaft: a black claw grip with an ember gem
    s += RC(-10, y - 34, 20, 50, BLK, 4, 4)
    for yy in (y - 26, y + 6): s += LN("M -8 %d L 8 %d" % (yy, yy), BLK3, 2)
    s += GEM(0, y - 10, 5.5, FIRE2)
    return RHAND(s)

def axe_edge():
    y = -HL
    d = "M 8 %d C 26 %d 44 %d 50 %d C 52 %d 46 %d 36 %d" % (y - 28, y - 40, y - 36, y - 14, y + 6, y + 24, y + 36)
    return RHAND(blur(LN(d, VIO3, 7)) + LN(d, VIOC, 2) + blur(CI(0, y - 10, 9, FIRE2, 0)))

def axe_flames(rnd, k):
    y = -HL
    s = ""
    for t in (0.15, 0.45, 0.75):
        x, yy = cub((8, y - 28), (26, y - 40), (44, y - 36), (50, y - 14), t)
        s += flame(x + 2, yy + 4, 13 * (0.75 + rnd.random() * 0.5), 4.2, lean=rnd.uniform(-3, 5), ink=2.4,
                   cols=(VIO, VIO2, VIO3, VIOC))
    return RHAND(s)

# ---------------------------------------------------------------- aura: Deep Breath, with whelps
def ground(rnd, k):
    s = blur('<ellipse cx="128" cy="212" rx="114" ry="15" fill="%s" opacity=".7"/>' % FIRE)
    s += blur('<ellipse cx="128" cy="212" rx="72" ry="8" fill="%s" opacity=".7"/>' % FIRE3)
    for i in range(9):
        x = 20 + i * 27 + rnd.uniform(-6, 6)
        if 76 < x < 180: continue
        s += flame(x, 216, rnd.uniform(16, 28), 6, lean=rnd.uniform(-7, 7), ink=2.6)
    return s

def whelp():
    """a cartoon Onyxian whelp in flight, facing left: round body, big head, purple wings up"""
    s = ""
    # far wing
    s += P("M 2 -6 L 16 -24 L 22 -10 L 14 -4 Z", "#2a1040", 2.2)
    # tail
    s += P("M 8 4 Q 20 8 26 2 Q 22 10 10 10 Z", BLK, 2.2) + P("M 26 2 L 30 -2 L 28 6 Z", VIO2, 1.6)
    # body and belly
    s += EL(2, 2, 12, 9, BLK, 2.6) + P("M -8 6 Q 2 12 12 6 Q 4 10 -8 6 Z", BELLY, 0)
    # head
    s += CI(-12, -6, 9, BLK, 2.6) + P("M -18 -4 Q -28 -4 -28 0 Q -24 4 -14 2 Z", BLK, 2.4)
    s += P("M -8 -13 L -2 -21 L -4 -11 Z", BONE, 1.6)
    s += CI(-13, -7, 3.4, VIO3, 1.4) + CI(-14, -8, 1.1, "#ffffff", 0)
    s += EL(-26, -1, 1.2, 0.8, "#08050a", 0)
    # near wing
    s += P("M 0 -4 L 10 -26 Q 14 -18 22 -18 Q 16 -12 20 -6 Q 10 -6 4 2 Z", MEMB2, 2.4)
    s += LN("M 2 -4 L 10 -24", BLK3, 1.6)
    return s

def whelp_sprite():
    return sprite(whelp(), 64)

def A(part): return "onyxia_" + part

FIRE_P = {"kind": "particles", "sprite": "a_ember", "blend": "ADD", "color": [1.0, 0.7, 0.3], "color2": [0.95, 0.2, 0.06]}
SMOKE = {"kind": "particles", "sprite": "a_wisp", "color": [0.62, 0.48, 0.8], "color2": [0.3, 0.22, 0.42], "alpha": 0.7}

SET = {
    "key": "onyxia", "name": "Onyxia's Brood", "realRaid": "ony", "lua": "OnyxiasBrood", "file": "onyxias_brood",
    "about": "Onyxia's Brood set: Onyxia curled on the cat's head, black dragonscale with violet and dragonfire, given whole for killing Onyxia in WoW.",
    "preview_fur": "fur_cream",
    "pieces": [
        {"id": "set_onyxia_helm", "slot": "head", "kind": "head", "art": A("helm"), "name": "Onyxia, Curled and Watching", "rarity": 5,
         "icon": "INV_Misc_Head_Dragon_Black", "boss": "Onyxia", "word": "helm",
         "svg": helm(), "layers": {"w1": helm_wings(0), "w2": helm_wings(1), "w3": helm_wings(2), "eye": helm_eye(), "mouth": helm_mouth()},
         "anim": [
             {"kind": "flip", "keys": [K(A("helm"), "w1"), K(A("helm"), "w2"), K(A("helm"), "w3"), K(A("helm"), "w2")], "fps": 5},
             {"kind": "pulse", "key": K(A("helm"), "eye"), "a": [0.35, 1.0], "speed": 1.6, "blend": "ADD"},
             {"kind": "pulse", "key": K(A("helm"), "mouth"), "a": [0.2, 0.9], "speed": 2.4, "blend": "ADD", "flicker": True},
             dict(SMOKE, n=3, box=[56, 6, 84, 30], vx=[-14, -4], vy=[-34, -20], life=[1.2, 1.8], size=[16, 26], sway=5, grow=1.6, at="front"),
         ]},
        {"id": "set_onyxia_shoulders", "slot": "shoulder", "kind": "shoulder", "art": A("shoulders"), "name": "Broodmother's Talon Spaulders", "rarity": 4,
         "icon": "INV_Shoulder_18", "boss": "Onyxia", "word": "shoulders",
         "svg": pauldron(), "layers": {"rims": pauldron_rims(), "glow": pauldron_glow()},
         "anim": [
             {"kind": "scroll", "sprite": "a_swirl", "mask": K(A("shoulders"), "rims"), "scale": 120, "vx": 10, "vy": -14, "color": [0.75, 0.45, 1.0], "blend": "ADD", "alpha": 0.7},
             {"kind": "pulse", "key": K(A("shoulders"), "glow"), "a": [0.2, 0.95], "speed": 2.0, "blend": "ADD"},
         ]},
        {"id": "set_onyxia_chest", "slot": "chest", "kind": "chest", "art": A("chest"), "name": "Onyxia Tooth Scalevest", "rarity": 4,
         "icon": "INV_Chest_Leather_03", "boss": "Onyxia", "word": "chest",
         "svg": chest(), "layers": {"rims": chest_rims(), "glow": chest_glow()},
         "anim": [
             {"kind": "scroll", "sprite": "a_swirl", "mask": K(A("chest"), "rims"), "scale": 130, "vx": -8, "vy": -16, "color": [0.7, 0.4, 1.0], "blend": "ADD", "alpha": 0.55},
             {"kind": "pulse", "key": K(A("chest"), "glow"), "a": [0.2, 1.0], "speed": 2.2, "blend": "ADD", "flicker": True},
         ]},
        {"id": "set_onyxia_cape", "slot": "back", "kind": "back", "art": A("cape"), "name": "Onyxia Scale Cloak", "rarity": 4,
         "icon": "INV_Misc_Cape_05", "boss": "Onyxia", "word": "cape",
         "svg": cape(), "layers": {"hem": cape_hem()},
         "anim": [
             {"kind": "scroll", "sprite": "a_firetile", "mask": K(A("cape"), "hem"), "scale": 110, "vx": 0, "vy": -30, "blend": "ADD", "alpha": 0.8},
             dict(FIRE_P, n=3, box=[50, 300, 100, 430], vx=[-14, 4], vy=[-55, -30], life=[1.2, 2.0], size=[9, 15], sway=5, at="behind"),
             dict(FIRE_P, n=3, box=[412, 300, 462, 430], vx=[-4, 14], vy=[-55, -30], life=[1.2, 2.0], size=[9, 15], sway=5, at="behind"),
         ]},
        {"id": "set_onyxia_axe", "slot": "main", "kind": "weapon", "art": A("axe"), "name": "Broodfang Reaver", "rarity": 5,
         "icon": "INV_Axe_09", "boss": "Onyxia", "word": "axe",
         "svg": axe(), "layers": dict(frames(3, axe_flames), edge=axe_edge()),
         "anim": [
             {"kind": "flip", "keys": [K(A("axe"), "fl%d" % i) for i in range(1, 4)], "fps": 8},
             {"kind": "pulse", "key": K(A("axe"), "edge"), "a": [0.25, 1.0], "speed": 2.6, "blend": "ADD"},
         ]},
        {"id": "set_onyxia_aura", "slot": "effect", "kind": "effect", "art": A("aura"), "name": "Onyxia's Deep Breath", "rarity": 5,
         "icon": "Spell_Fire_Fire", "boss": "Onyxia", "word": "aura", "glow": (0.72, 0.38, 1.0),
         "fx": {"layer": "back", "anim": "flicker"},
         "layers": dict(frames(3, ground), whelp=whelp_sprite()),
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [0.6, 0.3, 1.0], "a": [0.2, 0.5], "speed": 1.4, "blend": "ADD", "at": "behind"},
             {"kind": "flip", "keys": [K(A("aura"), "fl%d" % i) for i in range(1, 4)], "fps": 7, "at": "behind"},
             dict(FIRE_P, n=7, box=[40, 360, 472, 470], vx=[-10, 10], vy=[-90, -50], life=[1.0, 1.8], size=[12, 20], sway=8, at="front"),
             dict(SMOKE, n=5, box=[40, 200, 472, 440], vx=[-8, 8], vy=[-40, -20], life=[2.0, 3.0], size=[30, 50], sway=10, grow=1.5, at="behind"),
             {"kind": "particles", "sprite": "k_onyxia_aura_whelp", "n": 1, "box": [400, 120, 512, 300], "vx": [-70, -45], "vy": [-14, 10], "life": [2.4, 3.2],
              "size": [70, 84], "sway": 14, "fade": [0.12, 0.8], "at": "front"},
             {"kind": "particles", "sprite": "k_onyxia_aura_whelp", "n": 1, "box": [380, 20, 512, 160], "vx": [-60, -40], "vy": [-6, 14], "life": [2.8, 3.6],
              "size": [56, 70], "sway": 10, "fade": [0.12, 0.8], "at": "behind"},
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
