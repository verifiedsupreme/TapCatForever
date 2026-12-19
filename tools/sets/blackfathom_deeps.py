"""Blackfathom Deeps set (1.8.0): the dark deep under Ashenvale. Aku'mai's three-headed hydra crown with
swaying necks, shark-jaw spaulders, a Twilight's Hammer cult robe, a naga-fin drape whose hem splits into
curling tentacles, a driftwood rod with a glowing anglerfish lure, and an abyssal drift aura with light
shafts from the far-off surface. Its signature: glowing deep-sea motes that sink instead of rise (every
other wet thing in the game bubbles upward). The whole set comes from finishing Blackfathom Deeps.
  python3 tools/sets/blackfathom_deeps.py            -> Art/v/k_bfd_*.tga, Art/bfd_*.tga, Sets/BlackfathomDeeps.lua
  python3 tools/set_preview.py tools/sets/blackfathom_deeps.py <out>   -> animated preview
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: the abyss, deep teal, bio-luminescence, the Twilight's Hammer's violet and dusk, pearl, shark, barnacle
ABYSS, ABYSS2 = "#121c33", "#1d2f4d"
TEAL, TEAL_LT, BIO = "#1f6b70", "#3fa7a0", "#6ff5dc"
TWILIGHT, DUSK = "#6a3d9e", "#e2863a"
PEARL, SHARK, BARNACLE = "#e8f3f0", "#77839a", "#c9bea2"
WHITE = "#ffffff"
TWI_D, TWI_L = darker(TWILIGHT, 0.62), light(TWILIGHT, 0.3)
DUSK_L = light(DUSK, 0.45)
TEAL_D = darker(TEAL, 0.72)


def glow(s, op=1): return '<g filter="url(#blur)" opacity="%s">%s</g>' % (op, s)


def at(x, y, ang, s, sc=1.0, flipx=False):
    return '<g transform="translate(%.1f %.1f) rotate(%.1f) scale(%s%.3f %.3f)">%s</g>' % (x, y, ang, "-" if flipx else "", sc, sc, s)


def bio(x, y, r=2.2):
    """a bio-luminescent dot: a pale core on a teal glow ring"""
    return CI(x, y, r, BIO, 1.2) + '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>' % (x - r * 0.3, y - r * 0.3, r * 0.4, PEARL)


def scales(x0, y0, x1, y1, col, step=10, clip=None, w=2):
    pat = "".join('<path d="M %d %d q %d %d %d 0" fill="none" stroke="%s" stroke-width="%s"/>' % (x + (step // 2 if (y // step) % 2 else 0), y, step // 2, step * 0.8, step, col, w)
                  for y in range(y0, y1, step) for x in range(x0, x1, step))
    return '<g clip-path="url(#%s)">%s</g>' % (clip, pat) if clip else pat


def quad(p0, p1, p2, u):
    return ((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0], (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1])


# canvas helpers: a point in head space / body space / the right paw -> the 512 canvas (particle boxes)
def hc(x, y): return [round(2 * (128 + (x - 128) * 0.8)), round(2 * (16 + (y - 28) * 0.8 + 16))]
def bc(x, y): return [round(2 * x), round(2 * (y + 16))]
def rc(x, y):
    a = math.radians(14)
    return bc(166 + x * math.cos(a) - y * math.sin(a), 200 + x * math.sin(a) + y * math.cos(a))
def box_(p, q): return [min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1])]


def tentacle(x0, y0, a0, L, bend, curl, w0, w1=1.5, fill=TEAL, belly=TEAL_LT, sucker=PEARL, ink=3, n=26, side=1, suckers=True):
    """a tapering tentacle from (x0, y0): a0 is the start heading in degrees (0 = up, 90 = right), bend
    turns it evenly and curl winds the tip; suckers sit along one side (side 1 = its right)"""
    pts, ang = [(x0, y0)], []
    x, y = x0, y0
    for i in range(n):
        t = (i + 0.5) / n
        a = math.radians(a0 + bend * t + curl * t ** 3)
        ang.append(a)
        x += math.sin(a) * L / n; y -= math.cos(a) * L / n
        pts.append((x, y))
    ang.append(ang[-1])
    left, right = [], []
    for i, (px, py) in enumerate(pts):
        t = i / float(n)
        w = (w0 * (1 - t) + w1 * t) / 2.0
        nx, ny = math.cos(ang[i]), math.sin(ang[i])          # the heading's right-hand normal
        left.append((px - nx * w, py - ny * w)); right.append((px + nx * w, py + ny * w))
    d = "M " + " L ".join("%.1f %.1f" % p for p in left) + " L " + " L ".join("%.1f %.1f" % p for p in reversed(right)) + " Z"
    s = P(d, fill, ink)
    # the paler underside along the sucker side
    edge = right if side > 0 else left
    inner = []
    for i, (px, py) in enumerate(pts[:-3]):
        t = i / float(n)
        w = (w0 * (1 - t) + w1 * t) / 2.0
        nx, ny = math.cos(ang[i]), math.sin(ang[i])
        inner.append((px + side * nx * w * 0.45, py + side * ny * w * 0.45))
    s += LN("M " + " L ".join("%.1f %.1f" % p for p in inner), belly, max(1.5, w0 * 0.28))
    if suckers:
        for i in range(3, n - 4, 4):
            t = i / float(n)
            w = (w0 * (1 - t) + w1 * t) / 2.0
            px, py = pts[i]
            nx, ny = math.cos(ang[i]), math.sin(ang[i])
            r = max(1.1, w * 0.32)
            s += CI(px + side * nx * w * 0.5, py + side * ny * w * 0.5, r, sucker, 1.1)
    return s


# ---------------------------------------------------------------- hydra crown (head space)
BAND = "M 46 96 Q 40 70 60 62 Q 128 46 196 62 Q 216 70 210 96 Q 128 80 46 96 Z"
HEADS = [   # (neck base, control, head point, phase, front-facing)
    ((128, 56), (116, 44), (128, 28), 0.0, True),
    ((82, 62), (50, 64), (36, 32), 0.33, False),
    ((174, 62), (206, 64), (220, 32), 0.66, False),
]
HEAD_SC, FRONT_SC = 1.15, 1.3

def crown():
    s = '<defs><clipPath id="bfdband"><path d="%s"/></clipPath></defs>' % BAND
    s += P(BAND, TEAL, 5) + scales(36, 46, 220, 100, TEAL_D, 11, "bfdband", 2.4)
    s += LN("M 58 76 Q 128 58 198 76", TEAL_LT, 3)
    s += P(BAND, "none", 5)
    # bio-dots along the band
    for x in (60, 74, 92, 164, 182, 196):
        s += bio(x, 84 - (128 - abs(x - 128)) * 0.12, 2.6)
    # the scallop shell plate at the front
    x, y = 128, 86
    shell = "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (x - 20, y - 2, x - 22, y - 24, x, y - 26, x + 22, y - 24, x + 20, y - 2, x, y + 10, x - 20, y - 2)
    s += P(shell, BARNACLE, 4.5)
    for i in range(-3, 4):
        s += LN("M %d %d L %.1f %.1f" % (x, y + 6, x + i * 6, y - 22 + abs(i) * 1.5), darker(BARNACLE, 0.72), 1.8)
    s += P("M %d %d L %d %d L %d %d L %d %d Z" % (x - 8, y + 4, x - 4, y + 11, x + 4, y + 11, x + 8, y + 4), BARNACLE, 3)
    s += CI(x, y - 8, 5, ABYSS2, 2.5) + CI(x, y - 8, 3, BIO, 0)
    return HEAD(s)


def side_head():
    """a hydra head in profile, pointing +x, the neck joining at (0, 0)"""
    s = P("M -4 -6 L -20 -26 L -9 -20 L -6 -34 L 3 -18 L 12 -28 L 11 -10 Z", TEAL_LT, 3)          # fin frill
    s += LN("M -2 -8 L -14 -22 M 2 -10 L -4 -27 M 6 -10 L 10 -22", TEAL, 1.6)
    s += P("M 10 0 L 36 -1 L 32 9 L 8 7 Z", ABYSS, 0)                                            # the open mouth
    s += P("M 4 3 L 30 7 Q 30 13 18 13 Q 6 12 0 8 Z", TEAL, 3)                                   # lower jaw
    s += P("M -10 -6 Q 0 -17 16 -13 Q 32 -10 39 -3 Q 40 2 34 2 L 12 2 Q 0 8 -10 6 Z", TEAL, 3.5)  # skull
    s += LN("M -2 -11 Q 12 -15 26 -10", TEAL_LT, 2.2)
    for tx in (18, 25, 31):
        s += P("M %d 2 L %d 7 L %d 2 Z" % (tx - 2.5, tx, tx + 2.5), PEARL, 1.2)
    s += P("M 14 8 L 16 4 L 18 8 Z", PEARL, 1)
    s += EL(11, -6, 4.8, 3.6, BIO, 1.8, -10) + EL(12, -6, 1.3, 3, INK, 0, -10)
    s += CI(35, -4, 1, INK, 0)
    return s
SIDE_EYE = (11, -6)


def front_head():
    """the centre head looking forward and a little down: a short snout and an open muzzle, the neck joining at (0, 0)"""
    # the fin frill swept out and back on both sides, like the profile heads' frills
    s = ""
    for sx in (-1, 1):
        fr = "M %d -8 L %d -22 L %d -18 L %d -32 L %d -20 L %d -30 L %d -12 Z" % (sx * 10, sx * 30, sx * 22, sx * 24, sx * 14, sx * 10, sx * 4)
        s += P(fr, TEAL_LT, 3) + LN("M %d -11 L %d -20 M %d -15 L %d -29 M %d -16 L %d -27" % (sx * 10, sx * 26, sx * 9, sx * 22, sx * 6, sx * 10), TEAL, 1.6)
    # the lower jaw hanging open, the dark mouth inside
    s += P("M -11 6 Q -12 22 0 25 Q 12 22 11 6 Z", TEAL, 3)
    s += P("M -8 8 L 8 8 Q 8 17 0 19 Q -8 17 -8 8 Z", ABYSS, 0)
    for tx in (-5, 5):
        s += P("M %.1f 18 L %d 12 L %.1f 18 Z" % (tx - 2, tx, tx + 2), PEARL, 1)
    # skull and the short upper jaw pointing down-forward
    s += P("M -15 -6 Q -18 -27 0 -28 Q 18 -27 15 -6 Q 13 2 11 4 Q 12 12 8 14 Q 0 16 -8 14 Q -12 12 -11 4 Q -13 2 -15 -6 Z", TEAL, 3.5)
    s += LN("M -9 -21 Q 0 -25 9 -21", TEAL_LT, 2.2) + LN("M 0 -6 L 0 6", TEAL_LT, 2)
    for tx in (-6, -2.5, 2.5, 6):
        s += P("M %.1f 12.5 L %.1f 18 L %.1f 12.5 Z" % (tx - 1.8, tx, tx + 1.8), PEARL, 1)
    s += CI(-3, 9, 1, INK, 0) + CI(3, 9, 1, INK, 0)
    for sx in (-1, 1):
        s += EL(sx * 8, -13, 5, 3.6, BIO, 1.8, sx * 20) + EL(sx * 8, -13, 1.3, 3, INK, 0, sx * 20)
    return s
FRONT_EYES = ((-8, -13), (8, -13))


def head_pose(i, k):
    """where head i sits in sway frame k (k=None: at rest): neck path, head x, y, rotation, mirrored"""
    (bx, by), (cx, cy), (hx, hy), ph, front = HEADS[i]
    sw = 0 if k is None else math.sin(2 * math.pi * (k / 3.0 + ph))
    hx2, hy2 = hx + sw * 4, hy + abs(sw) * 1.5
    cx2 = cx + sw * 9
    q = ((bx, by), (cx2, cy), (hx2, hy2))
    px, py = quad(q[0], q[1], q[2], 0.85)
    tilt = math.degrees(math.atan2(hx2 - px, -(hy2 - py)))
    if front:
        return q, hx2, hy2, tilt * 0.6, False
    out = -1 if hx < 128 else 1
    # profile heads look outward and a little up
    return q, hx2, hy2, out * (-38) + (tilt - out * 60) * 0.4, out < 0


def crown_heads(k):
    """the three necks swaying, each a third of a beat apart"""
    s = ""
    for i in (1, 2, 0):
        q, hx, hy, rot, flip = head_pose(i, k)
        (bx, by), (cx, cy), _ = q
        d = "M %d %d Q %.1f %.1f %.1f %.1f" % (bx, by, cx, cy, hx, hy)
        s += LN(d, INK, 19) + LN(d, TEAL, 13)
        # the paler belly and bio-dots along the neck
        pts = [quad(q[0], q[1], q[2], u / 10.0) for u in range(11)]
        s += LN("M " + " L ".join("%.1f %.1f" % (x + 2.6, y) for x, y in pts[1:9]), TEAL_LT, 2.6)
        for x, y in pts[2:9:3]:
            s += bio(x - 2.5, y, 2)
        # the shell socket the neck rises out of: a teal ring with a bio-dot
        s += EL(bx, by + 2, 13, 6, TEAL_D, 3.5) + EL(bx, by + 1, 8.5, 3, TEAL, 0) + bio(bx, by + 2, 2.2)
        s += at(hx, hy, rot, front_head() if HEADS[i][4] else side_head(), FRONT_SC if HEADS[i][4] else HEAD_SC, flipx=flip)
    return HEAD(s)


def crown_eyes():
    s = ""
    for i in range(3):
        _, hx, hy, rot, flip = head_pose(i, None)
        eyes = FRONT_EYES if HEADS[i][4] else (SIDE_EYE,)
        s += at(hx, hy, rot, "".join(CI(x, y, 7.5, BIO, 0) for x, y in eyes), FRONT_SC if HEADS[i][4] else HEAD_SC, flipx=flip)
    return HEAD(glow(s))


# ---------------------------------------------------------------- shark-jaw spaulders (body space)
def jaw_rim(cx, cy):
    return ((cx - 38, cy + 6), (cx - 6, cy + 22), (cx + 30, cy + 4))

def pauldron():
    cx, cy = SH_C
    s = ""
    # dorsal fin: a classic shark fin rising off the dome, tall and swept back toward the arm, the
    # trailing edge curved in, the back half in the darker grey
    fin = "M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 8, cy - 18, cx + 4, cy - 52, cx - 32, cy - 66,
        cx - 14, cy - 40, cx - 26, cy - 18)
    s += '<defs><clipPath id="bfdfin"><path d="%s"/></clipPath></defs>' % fin
    s += P(fin, SHARK, 0)
    s += '<g clip-path="url(#bfdfin)">%s</g>' % P("M %d %d Q %d %d %d %d L %d %d L %d %d Z" % (cx - 2, cy - 16, cx - 4, cy - 46, cx - 34, cy - 68,
        cx - 50, cy - 60, cx - 40, cy - 10), darker(SHARK, 0.72), 0)
    s += P(fin, "none", 4) + LN("M %d %d Q %d %d %d %d" % (cx + 4, cy - 22, cx + 1, cy - 48, cx - 24, cy - 61), light(SHARK, 0.45), 2.2)
    dome = "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 32, cy + 6, cx + 28, cy - 24, cx - 4, cy - 24,
        cx - 38, cy - 22, cx - 40, cy + 10, cx - 4, cy + 26, cx + 32, cy + 6)
    s += P(dome, SHARK, 5)
    s += '<defs><clipPath id="bfdsh"><path d="%s"/></clipPath></defs>' % dome
    s += '<g clip-path="url(#bfdsh)">%s</g>' % (EL(cx - 6, cy - 16, 26, 6, light(SHARK, 0.18), 0) + EL(cx - 2, cy + 18, 40, 12, darker(SHARK, 0.8), 0))
    s += P(dome, "none", 5)
    # gills
    for i in range(3):
        s += LN("M %d %d q 4 6 0 12" % (cx + 14 + i * 5, cy - 14), darker(SHARK, 0.65), 2)
    # the open jaw along the rim: a dark mouth, two rows of teeth
    p0, p1, p2 = jaw_rim(cx, cy)
    rim = "M %d %d Q %d %d %d %d" % (p0 + p1 + p2)
    s += LN(rim, INK, 17) + LN(rim, ABYSS, 12)
    n = 9
    for i in range(n):
        u = (i + 0.5) / n
        x, y = quad(p0, p1, p2, u)
        x2, y2 = quad(p0, p1, p2, min(1, u + 0.01))
        a = math.atan2(y2 - y, x2 - x)
        nx, ny = -math.sin(a), math.cos(a)          # pointing down across the mouth
        tx, ty = math.cos(a) * 3.2, math.sin(a) * 3.2
        top = (x - nx * 6, y - ny * 6)
        bot = (x + nx * 6, y + ny * 6)
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (top[0] - tx, top[1] - ty, x + nx * 2.5, y + ny * 2.5, top[0] + tx, top[1] + ty), PEARL, 1.4)
        if 0 < i < n - 1:
            xb, yb = quad(p0, p1, p2, u + 0.5 / n)
            bot = (xb + nx * 6, yb + ny * 6)
            s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (bot[0] - tx, bot[1] - ty, xb - nx * 2, yb - ny * 2, bot[0] + tx, bot[1] + ty), PEARL, 1.4)
    lip = "M %d %d Q %d %d %d %d" % (p0[0] + 2, p0[1] + 8, p1[0], p1[1] + 9, p2[0] - 2, p2[1] + 8)
    s += LN(lip, INK, 8) + LN(lip, darker(SHARK, 0.85), 4)
    # a shark eye, barnacles and bio-dots
    s += EL(cx + 22, cy - 2, 3.6, 2.6, ABYSS, 1.8) + CI(cx + 21, cy - 3, 0.9, PEARL, 0)
    for bx, by, r in ((cx + 8, cy - 18, 4.5), (cx + 15, cy - 14, 3.2), (cx - 30, cy - 4, 3.6), (cx - 26, cy + 2, 2.6)):
        s += CI(bx, by, r, BARNACLE, 2) + CI(bx, by, r * 0.38, darker(BARNACLE, 0.5), 0)
    for x, y in DOTS:
        s += bio(cx + x, cy + y, 2.3)
    return BOTH(s)

DOTS = [(-30, -8), (-20, -14), (-10, -6), (2, -12), (-22, 2)]

def pauldron_dots():
    cx, cy = SH_C
    s = "".join(CI(cx + x, cy + y, 4.2, BIO, 0) for x, y in DOTS)
    core = "".join('<circle cx="%.1f" cy="%.1f" r="2" fill="%s"/>' % (cx + x, cy + y, PEARL) for x, y in DOTS)
    return BOTH(glow(s) + core)


# ---------------------------------------------------------------- Twilight's Hammer vestments (body space)
SIG = (128, 160)

def chest():
    s = P(BODY_OUT, TWILIGHT, 5)
    s += '<defs><clipPath id="bfdbody"><path d="%s"/></clipPath></defs>' % BODY_OUT
    inner = ""
    # robe folds and the dusk-trimmed front opening
    for d in ("M 90 132 Q 84 170 88 214", "M 166 132 Q 172 170 168 214"):
        inner += LN(d, TWI_D, 4)
    inner += P("M 118 124 L 112 214 L 144 214 L 138 124 Z", TWI_D, 0)
    inner += LN("M 118 124 L 112 214", DUSK, 4) + LN("M 138 124 L 144 214", DUSK, 4)
    # a tide-worn hem: ragged violet over the dusk trim, seaweed caught in it
    hem = "M 40 214 L 40 200 " + " ".join("L %d %d" % (x, 200 + (6 if i % 2 else -2) + (i * 7) % 5) for i, x in enumerate(range(48, 216, 8))) + " L 216 214 Z"
    inner += P(hem, TWI_D, 0)
    inner += LN("M 40 199 " + " ".join("L %d %d" % (x, 199 + (6 if i % 2 else -2) + (i * 7) % 5) for i, x in enumerate(range(48, 216, 8))), DUSK, 3.2)
    for x0, h, ph in ((72, 30, 0), (100, 22, 1), (156, 26, 2), (184, 32, 1)):
        d = "M %d 214 Q %d %d %d %d Q %d %d %d %d" % (x0, x0 - 8, 214 - h * 0.35, x0 + 2, 214 - h * 0.6, x0 + 10, 214 - h * 0.85, x0 + 2, 214 - h)
        inner += LN(d, INK, 6) + LN(d, TEAL_LT, 3.2)
        inner += EL(x0 + 5, 214 - h * 0.55, 4.5, 2.2, TEAL_LT, 1.4, -30 + ph * 20)
    s += '<g clip-path="url(#bfdbody)">%s</g>' % inner
    s += P(BODY_OUT, "none", 5)
    # the hood thrown back: its folds rise behind the neck on both sides of the head, dusk-edged
    fold = "M 62 128 Q 50 104 64 88 Q 74 80 88 84 Q 72 96 76 124 Z"
    fold_s = P(fold, darker(TWI_D, 0.85), 4.5) + LN("M 60 118 Q 54 100 66 90 Q 74 84 84 85", DUSK, 2.6) + LN("M 72 120 Q 68 102 78 92", TWILIGHT, 2.2)
    s += fold_s + mirror(fold_s, 128)
    # the high hooded collar
    hood = "M 66 124 Q 62 100 84 96 Q 128 120 172 96 Q 194 100 190 124 Q 128 142 66 124 Z"
    s += P(hood, TWI_D, 4.5) + LN("M 72 120 Q 128 136 184 120", DUSK, 3.5)
    s += LN("M 78 104 Q 82 114 92 116 M 178 104 Q 174 114 164 116", TWILIGHT, 3)
    # the sigil: a dark eclipse ringed in dusk, the hammer across it
    x, y = SIG
    s += CI(x, y, 24, DUSK, 4.5) + CI(x, y, 19, DUSK_L, 0) + CI(x + 3, y - 2, 18, ABYSS, 0)
    s += CI(x, y, 24, "none", 4.5)
    hm = RC(-3.5, -4, 7, 44, BARNACLE, 3, 3) + RC(-14, -18, 28, 15, SHARK, 3, 3.5) + RC(-4, -18, 8, 15, DUSK, 1.5, 0) + RC(-14, -18, 28, 15, "none", 3, 3.5)
    hm += LN("M -10 -14 L 10 -14", light(SHARK, 0.4), 1.8) + CI(0, 41, 3.6, DUSK, 2)
    s += at(x + 1, y - 6, 40, hm, 1.0)
    # twilight clasp beads on the collar
    for bx in (92, 164):
        s += CI(bx, 122, 4.5, DUSK, 2.5) + CI(bx - 1.2, 120.8, 1.4, DUSK_L, 0)
    return s

def chest_ring():
    x, y = SIG
    return glow('<circle cx="%d" cy="%d" r="25" fill="none" stroke="%s" stroke-width="9"/>' % (x, y, DUSK)) + \
        '<circle cx="%d" cy="%d" r="22" fill="none" stroke="%s" stroke-width="2" opacity=".9"/>' % (x, y, DUSK_L)


# ---------------------------------------------------------------- naga-fin drape (side drapes)
# the drapes end a little higher than the usual side drapes: their hem splits into tentacles (flip frames)
FIN_OUT = "M 74 108 Q 30 150 28 186 Q 44 198 66 194 Q 62 164 96 120 Z"
FIN_IN = "M 77 117 Q 41 154 38 184 Q 47 190 58 188 Q 58 160 91 125 Z"
FIN_EDGE = ((74, 108), (30, 150), (28, 186))

def cape():
    left = ""
    pts = qpts(*FIN_EDGE, n=7)
    # the fin membrane stretched past the outer edge between thin spines, its scalloped edge lit
    tips = []
    for i in range(1, 7):
        (x, y), (ax, ay) = pts[i], pts[i - 1]
        tx, ty = x - ax, y - ay
        n = math.hypot(tx, ty); tx, ty = tx / n, ty / n          # along the edge, downward
        out = 16 + i * 0.4                                        # out past the edge, swept down a little
        tips.append((x + (-ty * 0.9 + tx * 0.45) * out, y + (tx * 0.9 + ty * 0.45) * out))
    scal = ""
    for i in range(1, len(tips)):
        (px, py), (tx, ty) = tips[i - 1], tips[i]
        scal += "Q %.1f %.1f %.1f %.1f " % ((px + tx) / 2 + 8, (py + ty) / 2 - 1, tx, ty)   # scalloped in toward the drape
    mem = "M %.1f %.1f L %.1f %.1f %sL %.1f %.1f Z" % (pts[0][0] - 1, pts[0][1] + 2, tips[0][0], tips[0][1], scal, pts[6][0] + 2, pts[6][1])
    left += P(mem, TEAL_LT, 3.5)
    rimd = "M %.1f %.1f %s" % (tips[0][0], tips[0][1], scal)
    left += '<g transform="translate(2.4 0.6)">%s</g>' % LN(rimd, BIO, 2.4, 0.9)
    left += P(FIN_OUT, TEAL, 5) + P(FIN_IN, TEAL_D, 0)
    left += '<g clip-path="url(#bfdcapeL)">%s</g>' % scales(20, 104, 100, 150, ABYSS2, 9, None, 2.2)
    left += LN("M 70 128 Q 46 156 44 184", TEAL_LT, 2.2, 0.8)
    left += P(FIN_OUT, "none", 5)
    # thin dark spines through the membrane, out to the scalloped tips
    for (x, y), (tx, ty) in zip(pts[1:7], tips):
        d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x + 7, y - 5, x - 2, y + 3, tx, ty)
        left += LN(d, INK, 3.8) + LN(d, TEAL, 1.8)
    for x, y in ((60, 138), (52, 152), (46, 168), (56, 176), (66, 150)):
        left += bio(x, y, 2.1)
    # a pearl clasp at the shoulder
    left += CI(84, 118, 8, BARNACLE, 4) + CI(84, 118, 4.5, PEARL, 2) + CI(82.5, 116.5, 1.4, WHITE, 0)
    defs = '<defs><clipPath id="bfdcapeL"><path d="%s"/></clipPath></defs>' % FIN_OUT
    return defs + left + mirror(left, 128)

TENT_ROOTS = [((31, 188), 0.0, 40, 15), ((43, 193), 0.33, 46, 16), ((55, 194), 0.66, 36, 14)]   # left drape: root, phase, length, width

def cape_tentacles(k):
    s = ""
    for i, ((x, y), ph, L, w) in enumerate(TENT_ROOTS):
        sw = math.sin(2 * math.pi * (k / 3.0 + ph))
        a0 = (196, 184, 172)[i] + sw * 7
        s += tentacle(x, y, a0, L, bend=16 + sw * 12, curl=(150, 130, -140)[i] + sw * 45, w0=w, w1=2.5,
                      fill=TEAL, belly=TEAL_LT, side=1 if i < 2 else -1)
    return s + mirror(s, 128)


# ---------------------------------------------------------------- glowlure rod (right paw)
TIP = (40, -148)
LURE_L = 46

def rod():
    s = ""
    path = "M 0 34 Q -6 10 0 -18 Q 6 -50 -2 -80 Q -8 -108 8 -128 Q 20 -144 40 -148"
    s += LN(path, INK, 13) + LN(path, BARNACLE, 8)
    s += LN("M -1 26 Q -5 6 1 -18 M 1 -56 Q 3 -70 -2 -82 M 4 -116 Q 14 -134 30 -142", darker(BARNACLE, 0.7), 2)
    # a knot and a broken twig
    s += EL(-1, -64, 5, 3.5, darker(BARNACLE, 0.85), 2.2) + LN("M -4 -96 L -16 -104", INK, 7) + LN("M -4 -96 L -16 -104", BARNACLE, 3.5)
    # coral growing on the rod
    for d in ("M 2 -88 Q 12 -94 14 -106", "M 9 -93 Q 20 -94 24 -100", "M 12 -102 Q 10 -110 16 -114"):
        s += LN(d, INK, 7.5) + LN(d, DUSK, 4)
    for x, y in ((14, -106), (24, -100), (16, -114)):
        s += CI(x, y, 3, DUSK_L, 1.8)
    # the murloc fin lashed at the grip
    fin = "M -2 -4 Q -22 -10 -30 -34 Q -18 -30 -16 -40 Q -8 -30 -4 -36 Q -2 -22 2 -14 Z"
    s += P(fin, TEAL_LT, 3.2) + LN("M -2 -8 L -24 -30 M -2 -12 L -15 -35 M -1 -15 L -5 -32", TEAL, 1.6)
    for y in (-6, -14):
        s += LN("M -6 %d L 6 %d" % (y, y - 3), INK, 6) + LN("M -6 %d L 6 %d" % (y, y - 3), DUSK, 3)
    # the grip wrap
    for y in (8, 16, 24):
        s += LN("M -6 %d L 6 %d" % (y, y - 3), INK, 6) + LN("M -6 %d L 6 %d" % (y, y - 3), ABYSS2, 3)
    s += bio(-4, -46, 2.2) + bio(4, -74, 2) + bio(2, -122, 2)
    s += CI(TIP[0], TIP[1], 3, SHARK, 1.8)
    return RHAND(s)

def lure_frame(k):
    a = math.radians(9 * math.sin(2 * math.pi * k / 3.0))
    lx, ly = TIP[0] + math.sin(a) * LURE_L, TIP[1] + math.cos(a) * LURE_L
    s = LN("M %d %d L %.1f %.1f" % (TIP[0], TIP[1], lx, ly - 7), INK, 3.2) + LN("M %d %d L %.1f %.1f" % (TIP[0], TIP[1], lx, ly - 7), PEARL, 1.3)
    s += RC(lx - 3.5, ly - 11, 7, 5, ABYSS2, 1.5, 2)
    s += CI(lx, ly, 10, BIO, 3) + CI(lx - 3, ly - 3, 3, WHITE, 0)
    hook = "M %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f" % (lx, ly + 10, lx, ly + 17, lx, ly + 23, lx - 5, ly + 19)
    s += LN(hook, INK, 4.5) + LN(hook, SHARK, 2.2)
    return RHAND(s)

def lure_glow():
    lx, ly = TIP[0], TIP[1] + LURE_L
    return RHAND(glow(CI(lx, ly, 18, BIO, 0)) + glow(CI(lx, ly, 9, PEARL, 0)))


# ---------------------------------------------------------------- aura: abyssal drift
def rays_mask():
    """four slanted shafts of light from the far-off surface, leaning like the shine band ('/') so the
    scrolling band lights them one at a time; they fade in below the top edge"""
    s = '<defs><linearGradient id="bfdray" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>' \
        '<stop offset="0.12" stop-color="#fff" stop-opacity="1"/><stop offset="0.65" stop-color="#fff" stop-opacity=".7"/>' \
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>'
    shafts = ""
    for x, w0, w1, dx, h in ((64, 12, 24, -30, 200), (122, 9, 18, -38, 180), (184, 13, 26, -46, 210), (236, 9, 18, -54, 170)):
        shafts += "<path d=\"M %d -16 L %d -16 L %d %d L %d %d Z\" fill=\"url(#bfdray)\"/>" % (x - w0, x + w0, x + dx + w1, h, x + dx - w1, h)
    return s + '<g filter="url(#blur)">%s</g>' % shafts

AURA_TENTS = [((10, 246), 2, 176, 10, 120, 0.0, 1), ((46, 248), -14, 100, -8, -110, 0.45, 1),
              ((246, 246), -2, 180, -10, -120, 0.2, -1), ((210, 248), 14, 96, 8, 110, 0.7, -1)]   # root, heading, length, bend, curl, phase, side

def aura_tentacles(k):
    s = ""
    for (x, y), a0, L, bend, curl, ph, d in AURA_TENTS:
        sw = math.sin(2 * math.pi * (k / 3.0 + ph))
        s += tentacle(x, y, a0 + sw * 5, L, bend=bend + sw * 8, curl=curl + sw * 35, w0=26 if L > 120 else 20, w1=3,
                      fill=TWI_D, belly=TWILIGHT, sucker=light(TWILIGHT, 0.55), ink=3.5, side=-d, n=30)
    # the roots sink into the dark instead of stopping on the texture's bottom edge (body space: the
    # texture ends at y 240). (1.9.1) The mask reaches past the cat's square at the sides and top, where
    # the tentacles curl out (tools/catcanvas.py renders that far); it only fades them out at the bottom.
    fade = '<defs><linearGradient id="bfdsink" gradientUnits="userSpaceOnUse" x1="0" y1="200" x2="0" y2="240">' \
        '<stop offset="0" stop-color="#fff" stop-opacity="1"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>' \
        '<mask id="bfdsinkm" maskUnits="userSpaceOnUse" x="-64" y="-64" width="384" height="320"><rect x="-64" y="-64" width="384" height="320" fill="url(#bfdsink)"/></mask></defs>'
    return fade + '<g mask="url(#bfdsinkm)">%s</g>' % s


GLOWC, VIOLET = [0.45, 1.0, 0.9], [0.6, 0.4, 1.0]
SINK = {"kind": "particles", "sprite": "a_glow", "blend": "ADD", "color": GLOWC}

SET = {
    "key": "bfd", "name": "Blackfathom Deeps", "zone": "bfd", "lua": "BlackfathomDeeps", "file": "blackfathom_deeps",
    "about": "Blackfathom Deeps set: abyssal hydra, naga fins and the Twilight's Hammer, with glowing deep-sea motes that sink instead of rise. The whole set comes from finishing Blackfathom Deeps.",
    "preview_fur": "fur_peach",
    "pieces": [
        {"id": "set_bfd_crown", "slot": "head", "kind": "head", "art": "bfd_crown", "name": "Aku'mai's Hydra Crown", "rarity": 5,
         "icon": "INV_Helmet_50", "boss": "Aku'mai", "word": "crown",
         "svg": crown(), "layers": {"heads1": crown_heads(0), "heads2": crown_heads(1), "heads3": crown_heads(2), "eyes": crown_eyes()},
         "anim": [
             {"kind": "flip", "keys": [K("bfd_crown", "heads%d" % i) for i in range(1, 4)], "fps": 3},
             {"kind": "pulse", "key": K("bfd_crown", "eyes"), "color": GLOWC, "a": [0.3, 1.0], "speed": 2, "blend": "ADD"},
             dict(SINK, n=3, box=[150, 20, 362, 60], vx=[-6, 6], vy=[12, 26], life=[2.5, 3.5], size=[22, 32], sway=8, at="front"),
         ]},
        {"id": "set_bfd_shoulders", "slot": "shoulder", "kind": "shoulder", "art": "bfd_shoulders", "name": "Serra'kis' Sharkjaw Spaulders", "rarity": 4,
         "icon": "INV_Misc_MonsterFang_01", "boss": "Old Serra'kis", "word": "shoulders",
         "svg": pauldron(), "layers": {"dots": pauldron_dots()},
         "anim": [
             {"kind": "pulse", "key": K("bfd_shoulders", "dots"), "color": GLOWC, "a": [0.2, 0.9], "speed": 1.3, "blend": "ADD"},
             {"kind": "glint", "sprite": "t_sparkle", "n": 2, "spots": [box_(bc(30, 136), bc(96, 156)), box_(bc(160, 136), bc(226, 156))],
              "size": [14, 20], "gap": [0.5, 1.4], "color": [0.8, 1.0, 0.95], "at": "front"},
         ]},
        {"id": "set_bfd_chest", "slot": "chest", "kind": "chest", "art": "bfd_chest", "name": "Kelris' Twilight Vestments", "rarity": 4,
         "icon": "INV_Chest_Cloth_12", "boss": "Twilight Lord Kelris", "word": "vestments",
         "svg": chest(), "layers": {"ring": chest_ring()},
         "anim": [
             {"kind": "pulse", "key": K("bfd_chest", "ring"), "color": [0.89, 0.53, 0.23], "a": [0.25, 1.0], "speed": 1.1, "blend": "ADD"},
             {"kind": "glint", "sprite": "a_spark", "n": 1, "spots": [box_(bc(130, 134), bc(150, 152))], "size": [20, 28], "gap": [0.6, 1.5],
              "color": [0.75, 0.55, 1.0], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_bfd_cape", "slot": "back", "kind": "back", "art": "bfd_cape", "name": "Sarevess' Naga-Fin Drape", "rarity": 4,
         "icon": "INV_Misc_Cape_12", "boss": "Lady Sarevess", "word": "cape",
         "svg": cape(), "layers": {"tent1": cape_tentacles(0), "tent2": cape_tentacles(1), "tent3": cape_tentacles(2)},
         "anim": [
             {"kind": "flip", "keys": [K("bfd_cape", "tent%d" % i) for i in range(1, 4)], "fps": 3},
             dict(SINK, n=3, box=[30, 280, 100, 420], vx=[-4, 4], vy=[10, 24], life=[2.6, 3.6], size=[22, 30], sway=6, at="behind"),
             dict(SINK, n=3, box=[412, 280, 482, 420], vx=[-4, 4], vy=[10, 24], life=[2.6, 3.6], size=[22, 30], sway=6, at="behind"),
         ]},
        {"id": "set_bfd_rod", "slot": "main", "kind": "weapon", "art": "bfd_rod", "name": "Gelihast's Glowlure Rod", "rarity": 5,
         "icon": "INV_Fishingpole_01", "boss": "Gelihast", "word": "rod",
         "svg": rod(), "layers": {"lure1": lure_frame(0), "lure2": lure_frame(1), "lure3": lure_frame(2), "lureglow": lure_glow()},
         "anim": [
             {"kind": "flip", "keys": [K("bfd_rod", "lure%d" % i) for i in range(1, 4)], "fps": 3},
             {"kind": "pulse", "key": K("bfd_rod", "lureglow"), "color": GLOWC, "a": [0.35, 1.0], "speed": 2.4, "blend": "ADD"},
             dict(SINK, n=2, box=box_(rc(TIP[0] - 8, TIP[1] + LURE_L - 4), rc(TIP[0] + 8, TIP[1] + LURE_L + 8)), vx=[-4, 4], vy=[10, 22],
                  life=[2.5, 3.2], size=[22, 30], sway=6, at="front"),
         ]},
        {"id": "set_bfd_aura", "slot": "effect", "kind": "effect", "art": "fx_bfd_drift", "name": "Ghamoo-ra's Abyssal Drift", "rarity": 4,
         "icon": "INV_Misc_Gem_Pearl_04", "boss": "Ghamoo-ra", "word": "aura", "glow": (0.25, 0.95, 0.85),
         "fx": {"layer": "back", "anim": "float"},
         "layers": {"rays": rays_mask(), "tent1": aura_tentacles(0), "tent2": aura_tentacles(1), "tent3": aura_tentacles(2)},
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [0.1, 0.45, 0.6], "a": [0.12, 0.32], "speed": 0.8, "blend": "ADD", "at": "behind"},
             {"kind": "scroll", "sprite": "a_shine", "mask": K("fx_bfd_drift", "rays"), "scale": 448, "vx": 40, "vy": 0, "color": [0.6, 1.0, 0.95], "alpha": 0.35, "blend": "ADD", "at": "behind"},
             {"kind": "flip", "keys": [K("fx_bfd_drift", "tent%d" % i) for i in range(1, 4)], "fps": 2, "alpha": 0.7, "at": "behind"},
             # the front motes sink beside the face, not over it (an ADD mote on the fur goes white)
             dict(SINK, n=4, box=[28, 0, 118, 280], vx=[-6, 6], vy=[10, 28], life=[3.0, 4.5], size=[30, 46], sway=10, color2=VIOLET, at="front"),
             dict(SINK, n=4, box=[394, 0, 484, 280], vx=[-6, 6], vy=[10, 28], life=[3.0, 4.5], size=[30, 46], sway=10, color2=VIOLET, at="front"),
             dict(SINK, n=6, box=[40, 100, 472, 420], vx=[-4, 4], vy=[8, 20], life=[3.0, 4.5], size=[36, 56], alpha=0.5, color=[0.3, 0.7, 0.9], at="behind"),
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
