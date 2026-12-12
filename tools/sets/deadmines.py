"""The Deadmines set (1.8.0): working pirates and saboteurs. Black and brown Defias leather, crimson
bandanas, gunmetal goblin cannons with brass bands that really fire (a cartoon muzzle flash pops at the
muzzle and grey smoke drifts out), rope, dynamite with a lit fuse racing down the drape, an anchor
buckle and Cookie's kitchen. The whole set is given for finishing the real Deadmines (its zone key).
  python3 tools/sets/deadmines.py            -> Art/v/k_dm_*.tga, Art/dm_*.tga, Art/v/k_fx_dm_*.tga, Sets/Deadmines.lua
  python3 tools/set_preview.py tools/sets/deadmines.py <out>   -> animated preview
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: Defias crimson, black and brown leather, goblin gunmetal and brass, ship's rope and canvas
DEFIAS, DEFIAS_DK, DEFIAS_LT = "#b3202a", "#6e1218", "#d8454a"
LEATHER_BK, LEATHER_BK2, LEATHER_BR, LEATHER_BR2 = "#2b2523", "#4a3f3a", "#6e4a2c", "#94683f"
GUNMETAL, GUNMETAL_LT, GUNMETAL_DK = "#4a5059", "#7b8590", "#30353c"
BRASS, BRASS_LT, BRASS_DK = "#d6a23e", "#f3d687", "#9a6e22"
ROPE, ROPE_DK = "#c9a86a", "#8f7240"
CANVAS, CANVAS_BR, CANVAS_BR2 = "#d9c9a3", "#8a6a44", "#a8875a"
FLASH, FLASH_LT, FLASH_OR, SMOKE, SMOKE_DK = "#ffb52e", "#ffe680", "#ff8a1c", "#d8d4cc", "#a9a49b"
DYNAMITE = "#d23a2c"
FLASHC = [1, 0.8, 0.35]


def frames(n, fn, name="fl"):
    return {"%s%d" % (name, k + 1): fn(k) for k in range(n)}


def DASH(d, col, w=1.6, on=3, off=3, op=1):
    """stitching: a dashed line"""
    return ('<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-dasharray="%s %s" stroke-linecap="round" opacity="%s"/>'
            % (d, col, w, on, off, op))


def OUTLN(d, col, w):
    """a line with an ink outline (rope, cords, brass wire)"""
    return LN(d, INK, w + 3) + LN(d, col, w)


def ROPELN(d, w=5):
    """ship's rope: an outlined cord with twist marks"""
    return OUTLN(d, ROPE, w) + '<path d="%s" fill="none" stroke="%s" stroke-width="%.1f" stroke-dasharray="1.8 %.1f"/>' % (d, ROPE_DK, w, w * 0.8)


def poly(pts):
    return "M " + " L ".join("%.1f %.1f" % p for p in pts) + " Z"


# positions: body space (256) -> the 512 canvas of CatVector.lua (drawings are dropped 16 units)
def canvas(x, y): return (2 * x, 2 * (y + 16))
def head_to_body(x, y): return (128 + (x - 128) * 0.8, 16 + (y - 28) * 0.8)
def hand_to_body(x, y):
    a = math.radians(14)
    return (166 + x * math.cos(a) - y * math.sin(a), 200 + x * math.sin(a) + y * math.cos(a))
def box(c, r): return [round(c[0] - r), round(c[1] - r), round(c[0] + r), round(c[1] + r)]


# ---------------------------------------------------------------- the muzzle flash (a glint sprite)
def sprite(inner, S):
    """a sprite: the drawing centred in an exact S x S box (faint corner dots fix the crop, so the
    texture is exactly the drawing and the glint centres it)"""
    dots = '<rect x="2" y="2" width="1" height="1" fill="#fff" opacity=".03"/><rect x="%d" y="%d" width="1" height="1" fill="#fff" opacity=".03"/>' % (1 + S, 1 + S)
    return '<g transform="translate(%.1f %.1f)">%s</g>%s' % (2 + S / 2.0, 2 + S / 2.0, inner, dots)


def blast(R, seed=7):
    """a cartoon muzzle flash centred on 0,0: a 6-point jagged orange-yellow starburst with a white core
    and an ink outline, ringed by a ring of grey smoke puffs"""
    rnd = random.Random(seed)
    ink = max(1.6, R * 0.075)
    s = ""
    # the smoke ring behind
    for i in range(9):
        a = math.radians(i * 40 + 20)
        r = R * (0.2 + rnd.random() * 0.05)
        d = R * 0.7
        s += CI(math.cos(a) * d, math.sin(a) * d, r, SMOKE, ink * 0.8)
    for i in range(9):
        a = math.radians(i * 40 + 20)
        d = R * 0.7
        s += CI(math.cos(a) * d - R * 0.05, math.sin(a) * d - R * 0.05, R * 0.08, "#f2f0eb", 0)

    def star(r_main, r_minor, r_in, col, w, rot):
        pts = []
        for i in range(6):
            a = math.radians(rot + i * 60)
            jit = 0.9 + rnd.random() * 0.12
            pts.append((math.sin(a) * r_main * jit, -math.cos(a) * r_main * jit))
            for k, rr in ((15, r_in), (30, r_minor * (0.92 + rnd.random() * 0.12)), (45, r_in * 1.05)):
                b = math.radians(rot + i * 60 + k)
                pts.append((math.sin(b) * rr, -math.cos(b) * rr))
        return P(poly(pts), col, w)
    s += star(R * 0.98, R * 0.7, R * 0.52, FLASH_OR, ink, 8)
    s += star(R * 0.74, R * 0.54, R * 0.4, FLASH, 0, 8)
    s += star(R * 0.5, R * 0.38, R * 0.3, FLASH_LT, 0, 8)
    s += CI(0, 0, R * 0.24, "#ffffff", 0)
    s += CI(-R * 0.06, -R * 0.06, R * 0.12, "#ffffff", 0)
    return s


# ---------------------------------------------------------------- helm: VanCleef's Crimson Mask (head space)
COWL = ("M 34 148 Q 28 112 40 80 L 46 72 Q 68 66 92 56 Q 128 32 164 56 Q 188 66 210 72 L 216 80 Q 228 112 222 148 "
        "Q 212 142 206 128 Q 204 112 200 98 Q 128 84 56 98 Q 52 112 50 128 Q 44 142 34 148 Z")
BAND = "M 42 82 Q 128 60 214 82 L 214 98 Q 128 78 42 98 Z"
BRIM = ("M 44 94 Q 128 76 212 94 L 212 106 Q 192 108 174 104 Q 158 86 142 104 Q 135 108 128 109 Q 121 108 114 104 "
        "Q 98 86 82 104 Q 64 108 44 106 Z")
KNOT = (44, 88)
SEAM = "#3e3430"           # dark seam stitching on the black leather
COWL_HEM = ("M 36 146 Q 45 140 50 128 Q 52 112 56 99", "M 220 146 Q 211 140 206 128 Q 204 112 200 99")


def helm():
    s = P(COWL, LEATHER_BK, 5)
    # leather sheen and seams on the cowl
    s += LN("M 70 72 Q 96 50 126 44", LEATHER_BK2, 5, 0.5)
    s += DASH("M 128 42 Q 130 58 128 74", SEAM, 1.8, 3, 3)
    s += DASH("M 96 62 Q 104 70 104 80", SEAM, 1.6, 3, 3) + DASH("M 160 62 Q 152 70 152 80", SEAM, 1.6, 3, 3)
    # a thin brown leather hem along the lower edge of each side flap
    for d in COWL_HEM: s += OUTLN(d, LEATHER_BR, 3) + DASH(d, LEATHER_BR2, 1.1, 2, 2.5)
    # the slits the ears come through: a rolled brown hem along each ear's base
    for d in ("M 44 74 Q 68 68 92 56", "M 164 56 Q 188 68 212 74"):
        s += OUTLN(d, LEATHER_BR, 4) + DASH(d, LEATHER_BR2, 1.3, 2, 2.5)
    # side flaps' stitching
    s += DASH("M 44 104 Q 40 122 40 138", SEAM, 1.6, 3, 3) + DASH("M 212 104 Q 216 122 216 138", SEAM, 1.6, 3, 3)
    # the mask brim above the eyes (never over them), with eye notches and a stitched hem
    s += P(BRIM, DEFIAS_DK, 4)
    s += DASH("M 50 101 Q 64 103 80 100 M 116 101 Q 128 105 140 101 M 176 100 Q 192 103 206 101", DEFIAS_LT, 1.4, 2.5, 2.5)
    # the crimson bandana band wrapped round the brow, with folds
    s += P(BAND, DEFIAS, 4.5)
    s += LN("M 50 86 Q 128 68 206 86", DEFIAS_LT, 2.2, 0.8)
    for x in (62, 84, 108, 150, 174, 196):
        y = 92 - (16 - abs(x - 128) * 0.19) + 4
        s += LN("M %d %.1f L %d %.1f" % (x - 3, y - 6, x + 4, y + 6), DEFIAS_DK, 2)
    return HEAD(s)


def tail(x0, y0, x1, y1, w0, w1, phase, amp):
    """a ribbon tail from (x0, y0) to (x1, y1), waving, with a V-cut end"""
    n = 9
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy); ux, uy = dx / L, dy / L; px, py = -uy, ux
    left, right = [], []
    for i in range(n + 1):
        t = i / float(n)
        off = math.sin(phase + t * math.pi * 1.6) * amp * t
        cx, cy = x0 + dx * t + px * off, y0 + dy * t + py * off
        w = (w0 + (w1 - w0) * t) / 2.0
        left.append((cx + px * w, cy + py * w)); right.append((cx - px * w, cy - py * w))
    tipx, tipy = (left[-1][0] + right[-1][0]) / 2 - ux * 5, (left[-1][1] + right[-1][1]) / 2 - uy * 5
    pts = left + [(tipx, tipy)] + right[::-1]
    s = P(poly(pts), DEFIAS, 3.5)
    mid = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(left, right)][1:-1]
    s += LN("M " + " L ".join("%.1f %.1f" % p for p in mid), DEFIAS_DK, 1.8, 0.8)
    return s


def dagger(cx, cy, ang, L=17):
    """a tiny brass dagger centred on (cx, cy), turned ang degrees (0 = blade up)"""
    s = P("M 0 %.1f L 2.6 -2 L -2.6 -2 Z" % (-L * 0.62), BRASS_LT, 1.6)
    s += RC(-5, -2.6, 10, 3, BRASS, 1, 1.4) + RC(-1.6, 0.4, 3.2, L * 0.24, BRASS_DK, 1, 1.2) + CI(0, L * 0.3, 1.9, BRASS, 1.2)
    return '<g transform="translate(%.1f %.1f) rotate(%.1f)">%s</g>' % (cx, cy, ang, s)


def helm_tails(k):
    """the knot at the left side (viewer's left, away from the mallet) with its two long tails (fluttering),
    and the crossed-daggers pin"""
    ph = k * 2.1
    s = tail(42, 90, 20, 152, 11, 8, ph, 6) + tail(46, 84, 8, 132, 11, 8, ph + 1.3, 5)
    kx, ky = KNOT
    s += EL(kx, ky, 12, 10, DEFIAS, 4) + LN("M %d %d Q %d %d %d %d" % (kx - 7, ky - 5, kx, ky - 1, kx + 6, ky - 6), DEFIAS_DK, 2)
    s += LN("M %d %d Q %d %d %d %d" % (kx - 6, ky + 5, kx + 1, ky + 1, kx + 7, ky + 5), DEFIAS_DK, 2)
    s += CI(kx, ky, 6.5, BRASS, 2) + dagger(kx, ky, -40) + dagger(kx, ky, 40)
    return HEAD(s)


# ---------------------------------------------------------------- shoulders: goblin foundry cannons (body space)
MOUNT = (54, 118)          # where the cannon sits on the left pad
CANNON_ANG = 40            # pointing outward and up
CANNON_LEN = 40
CANNON_SCALE = 1.2


def cannon_local():
    """a stubby goblin cannon with its muzzle toward -x and its top toward -y"""
    L = CANNON_LEN
    s = LN("M -14 6 L -14 18", INK, 8) + LN("M -14 6 L -14 18", BRASS, 4)        # bracket into the pad
    s += P("M 0 -10 Q 11 -10 11 0 Q 11 10 0 10 L %d 7.5 L %d -7.5 Z" % (-L + 6, -L + 6), GUNMETAL, 4)
    s += CI(14, 0, 4.5, GUNMETAL, 3)                                                # the breech knob
    s += LN("M 2 -5 L %d -4" % (-L + 8), GUNMETAL_LT, 3)                           # highlight
    s += RC(-L - 2, -10.5, 9, 21, GUNMETAL, 3, 3.5)                                 # muzzle lip
    s += EL(-L - 2, 0, 3.2, 7.5, INK, 0)                                            # the bore
    for x in (-10, -L + 14):                                                       # two brass bands, riveted
        s += RC(x - 3, -10.5, 6.5, 21, BRASS, 2, 3)
        s += CI(x + 0.2, -6, 1.3, BRASS_DK, 0) + CI(x + 0.2, 5, 1.3, BRASS_DK, 0)
    s += LN("M %d -9 L %d 9" % (-L + 1, -L + 1), GUNMETAL_LT, 1.6)
    s += CI(-14, 0, 3.6, BRASS, 2.5) + CI(-14.6, -0.6, 1.2, BRASS_LT, 0)          # trunnion pin
    # the fuse nub on top of the breech
    s += LN("M 3 -10 Q 4 -15 8 -17", INK, 4.5) + LN("M 3 -10 Q 4 -15 8 -17", ROPE, 2.2) + CI(8.5, -17.5, 2, FLASH, 1.2)
    return s


def cannon_point(lx, ly=0):
    """a point of the left cannon (local coordinates) in body space"""
    a = math.radians(CANNON_ANG)
    lx, ly = lx * CANNON_SCALE, ly * CANNON_SCALE
    return (MOUNT[0] + lx * math.cos(a) - ly * math.sin(a), MOUNT[1] + lx * math.sin(a) + ly * math.cos(a))


def pad():
    cx, cy = SH_C
    cap = "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 26, cy + 6, cx + 20, cy - 20, cx - 4, cy - 20,
          cx - 32, cy - 18, cx - 32, cy + 10, cx - 4, cy + 20, cx + 26, cy + 6)
    s = P("M %d %d Q %d %d %d %d L %d %d Q %d %d %d %d Z" % (cx - 36, cy + 2, cx - 6, cy + 24, cx + 28, cy + 2, cx + 26, cy + 16,
          cx - 6, cy + 34, cx - 34, cy + 16), LEATHER_BK, 4.5)                        # black lower lame
    s += DASH("M %d %d Q %d %d %d %d" % (cx - 30, cy + 14, cx - 6, cy + 28, cx + 22, cy + 12), "#6a5a52", 1.6, 3, 3)
    s += P(cap, LEATHER_BR, 5)
    s += LN("M %d %d Q %d %d %d %d" % (cx - 22, cy - 8, cx - 8, cy - 15, cx + 10, cy - 13), LEATHER_BR2, 4)
    s += DASH("M %d %d Q %d %d %d %d" % (cx - 26, cy + 6, cx - 4, cy + 14, cx + 20, cy + 4), "#c09060", 1.6, 3, 3)
    # rope lashing holding the gun on
    s += ROPELN("M %d %d Q %d %d %d %d" % (cx - 26, cy - 2, cx - 16, cy - 16, cx - 4, cy - 20), 3.5)
    for x, y in ((cx + 16, cy + 2), (cx - 24, cy + 6)): s += CI(x, y, 2.6, BRASS, 1.8)
    s += '<g transform="translate(%d %d) rotate(%d) scale(%.2f)">%s</g>' % (MOUNT[0], MOUNT[1], CANNON_ANG, CANNON_SCALE, cannon_local())
    return s


def shoulders():
    return BOTH(pad())


def shoulders_blast():
    return sprite(blast(29, seed=11), 64)


# ---------------------------------------------------------------- chest: Smite's Blackened Jerkin (body space)
SASH_A, SASH_B = (87, 116), (151, 147)    # the bandana sash: right shoulder down to a knot above the paw
SASH_KNOT = (154, 150)
JERKIN_STITCH = "M 78 124 Q 61 160 63 207 M 178 124 Q 197 160 191 207"
ANCHOR = (128, 184)
HORN = (176, 136)


def anchor(cx, cy, col, out=True):
    ring = "M %d %d m -4 0 a 4 4 0 1 0 8 0 a 4 4 0 1 0 -8 0" % (cx, cy - 4)
    shank = "M %d %d L %d %d" % (cx, cy, cx, cy + 24)
    stock = "M %d %d L %d %d" % (cx - 8, cy + 4, cx + 8, cy + 4)
    arms = "M %d %d Q %d %d %d %d Q %d %d %d %d" % (cx - 13, cy + 14, cx - 12, cy + 26, cx, cy + 26, cx + 12, cy + 26, cx + 13, cy + 14)
    flukes = "M %d %d L %d %d L %d %d Z M %d %d L %d %d L %d %d Z" % (cx - 16, cy + 13, cx - 10, cy + 12, cx - 13, cy + 19,
                                                                cx + 16, cy + 13, cx + 10, cy + 12, cx + 13, cy + 19)
    s = ""
    if out:
        for d in (ring, shank, stock, arms): s += LN(d, INK, 7.5)
        s += P(flukes, col, 2.5)
    else:
        s += P(flukes, col, 0) + '<path d="%s" fill="%s"/>' % (flukes, col)
    for d in (ring, shank, stock, arms): s += LN(d, col, 4)
    if out: s += LN("M %d %d L %d %d" % (cx - 1, cy + 2, cx - 1, cy + 20), BRASS_LT, 1.4)
    return s


def horn_shape():
    x, y = HORN
    return "M %d %d Q %d %d %d %d L %d %d Q %d %d %d %d Z" % (x - 14, y - 4, x + 14, y - 6, x + 12, y + 30, x + 6, y + 31, x + 4, y + 4, x - 14, y + 6)


def horn_caps(col, w):
    x, y = HORN
    return (P("M %d %d L %d %d L %d %d L %d %d Z" % (x - 18, y - 6, x - 12, y - 5, x - 12, y + 7, x - 18, y + 8), col, w)
            + P("M %d %d L %d %d L %d %d Z" % (x + 5, y + 30, x + 13, y + 29, x + 9, y + 38), col, w))


def sash_edges():
    """the bandana sash as soft cloth: its two edges bulge between three pinched folds"""
    (x0, y0), (x1, y1) = SASH_A, SASH_B
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy); px, py = -dy / L, dx / L
    up, lo = [], []
    n = 18
    for i in range(n + 1):
        t = i / float(n)
        w = 12.5 + 2.2 * abs(math.sin(t * math.pi * 3)) - 3.5 * t
        cx, cy = x0 + dx * t, y0 + dy * t
        up.append((cx - px * w, cy - py * w)); lo.append((cx + px * w, cy + py * w))
    return up, lo


def sash():
    up, lo = sash_edges()
    s = P(poly(up + lo[::-1]), DEFIAS, 4)
    # the darker underside along the lower edge, a light fold along the top
    inner_lo = [(a[0] * 0.25 + b[0] * 0.75, a[1] * 0.25 + b[1] * 0.75) for a, b in zip(up, lo)]
    s += P(poly(inner_lo[1:] + lo[1:][::-1]), DEFIAS_DK, 0)
    mid = [((a[0] * 0.8 + b[0] * 0.2), (a[1] * 0.8 + b[1] * 0.2)) for a, b in zip(up, lo)][1:-1]
    s += LN("M " + " L ".join("%.1f %.1f" % q for q in mid), DEFIAS_LT, 1.6, 0.7)
    # pinched folds: short creases across the cloth where the bulges meet
    for t in (1 / 3.0, 2 / 3.0):
        i = int(round(t * (len(up) - 1)))
        a, b = up[i], lo[i]
        s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (a[0] + 2, a[1], (a[0] + b[0]) / 2 + 3, (a[1] + b[1]) / 2 - 1, b[0], b[1] - 1), DEFIAS_DK, 1.8)
    s += P(poly(up + lo[::-1]), "none", 4)
    return s


def sash_knot():
    """the hip knot with two short tails, like the helm's"""
    kx, ky = SASH_KNOT
    s = tail(kx - 3, ky + 3, kx - 13, ky + 19, 11, 8, 0.6, 2) + tail(kx + 3, ky + 3, kx + 8, ky + 21, 11, 8, 2.2, 2)
    s += EL(kx, ky, 9, 7.5, DEFIAS, 3.5, -30)
    s += LN("M %d %d Q %d %d %d %d" % (kx - 5, ky - 4, kx, ky - 1, kx + 5, ky - 5), DEFIAS_DK, 1.8)
    s += LN("M %d %d Q %d %d %d %d" % (kx - 5, ky + 4, kx + 1, ky + 1, kx + 6, ky + 3), DEFIAS_DK, 1.8)
    return s


def chest():
    s = P(BODY_OUT, LEATHER_BK, 5)
    inner = ""
    # brown shoulder straps
    for d in ("M 84 116 L 98 116 L 94 214 L 80 214 Z", "M 158 116 L 172 116 L 176 214 L 162 214 Z"):
        inner += P(d, LEATHER_BR, 3.5)
    inner += DASH("M 87 120 L 84 210 M 95 120 L 91 210 M 161 120 L 165 210 M 169 120 L 173 210", "#c09060", 1.4, 2.5, 2.5)
    # the laced front seam and heavy stitching
    inner += LN("M 128 124 L 128 214", "#1a1513", 3)
    for y in range(134, 176, 9):
        inner += LN("M 123 %d L 133 %d M 133 %d L 123 %d" % (y, y + 6, y, y + 6), ROPE, 1.8)
    inner += LN("M 104 128 Q 112 150 108 168", "#5c4f49", 5) + LN("M 150 128 Q 146 146 150 160", "#5c4f49", 4, 0.85)
    # a stitched brown leather hem round the jerkin's edge, so its shape reads on a dark background
    inner += LN(BODY_OUT, LEATHER_BR, 15)
    inner += DASH(JERKIN_STITCH, "#c09060", 1.4, 2.5, 2.5)
    # the crimson bandana sash, right shoulder to a knot at the left hip
    inner += sash()
    # the belt, then the sash's knot over it
    inner += RC(56, 196, 144, 14, LEATHER_BR, 3, 3.5) + DASH("M 60 199 L 196 199 M 60 207 L 196 207", "#c09060", 1.3, 2.5, 2.5)
    inner += sash_knot()
    s += '<defs><clipPath id="dmbody"><path d="%s"/></clipPath></defs><g clip-path="url(#dmbody)">%s</g>' % (BODY_OUT, inner)
    s += P(BODY_OUT, "none", 5)
    # the powder horn on its cord at the side
    x, y = HORN
    s += OUTLN("M %d %d Q %d %d %d %d" % (x - 12, y - 4, x - 8, y - 18, x - 18, y - 22), ROPE, 2)
    s += OUTLN("M %d %d Q %d %d %d %d" % (x + 10, y + 26, x + 22, y + 10, x + 8, y - 12), ROPE, 2)
    s += P(horn_shape(), CANVAS, 3.5) + LN("M %d %d Q %d %d %d %d" % (x - 6, y - 1, x + 8, y + 2, x + 8, y + 24), "#fff6dc", 2)
    for dx in (-4, 2): s += LN("M %d %d L %d %d" % (x + dx, y - 4, x + dx + 1, y + 5), "#b8a57c", 1.6)
    s += horn_caps(BRASS, 2.5)
    # the brass anchor buckle on a black plate
    ax, ay = ANCHOR
    s += RC(ax - 18, ay - 12, 36, 42, LEATHER_BK, 6, 3.5)
    s += anchor(ax, ay, BRASS)
    return s


def chest_brass():
    ax, ay = ANCHOR
    return anchor(ax, ay, "#ffffff", out=False) + horn_caps("#ffffff", 0)


# ---------------------------------------------------------------- cape: Miner Johnson's Fuse-Line Drape
def mirror_path(d):
    """a path of plain numbers mirrored onto the other side of the cat"""
    t = d.split(); out = []; i = 0; xs = True
    for w in t:
        try:
            v = float(w)
            out.append("%g" % (256 - v if xs else v)); xs = not xs
        except ValueError:
            out.append(w); xs = True
    return " ".join(out)


# the drapes, a little wider than the usual side drapes so the canvas, fuse and dynamite read
CAPE_OUT_L = "M 74 108 Q 20 148 20 198 Q 32 218 62 212 Q 60 170 96 120 Z"
CAPE_IN_L = "M 76 116 Q 30 154 30 196 Q 40 208 60 204 Q 60 168 92 124 Z"
CAPE_OUT = (CAPE_OUT_L, mirror_path(CAPE_OUT_L))
CAPE_IN = (CAPE_IN_L, mirror_path(CAPE_IN_L))
CAPE_EDGE = (((74, 108), (20, 148), (20, 198)), ((182, 108), (236, 148), (236, 198)))


def fuse_pts(side):
    """points along one fuse cord: down the drape's outer edge, a little inside it, into the dynamite"""
    p0, p1, p2 = CAPE_EDGE[side]
    sg = 1 if p0[0] < 128 else -1
    pts = [(x + sg * 13, y) for x, y in qpts(p0, p1, p2, 12)[2:9]]
    bx, by = dyn_pos(side)
    pts.append((bx + sg * 2, by - 18))
    return pts


def dyn_pos(side):
    return (34, 188) if side == 0 else (222, 188)


def smooth(pts):
    d = "M %.1f %.1f" % pts[0]
    for i in range(1, len(pts) - 1):
        mx, my = (pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2
        d += " Q %.1f %.1f %.1f %.1f" % (pts[i][0], pts[i][1], mx, my)
    return d + " L %.1f %.1f" % pts[-1]


def dynamite(side):
    bx, by = dyn_pos(side)
    sg = 1 if side == 0 else -1
    s = ""
    for dx in (-9, 9, 0):
        x = dx
        s += RC(x - 5, -15 + (2 if dx == 0 else 0), 10, 30, DYNAMITE, 3, 3)
        s += EL(x, -15 + (2 if dx == 0 else 0), 4.4, 1.8, "#f0dfb8", 1.6)
        s += LN("M %d %d L %d %d" % (x - 2, -10, x - 2, 10), "#ef7a6a", 1.6, 0.8)
    for y in (-6, 7):
        s += LN("M -15 %d Q 0 %d 15 %d" % (y, y + 3, y), INK, 6) + LN("M -15 %d Q 0 %d 15 %d" % (y, y + 3, y), ROPE, 3)
    s += CI(15, 0.5, 2.6, ROPE, 1.6)
    return '<g transform="translate(%d %d) rotate(%d)">%s</g>' % (bx, by, -12 * sg, s)


def cape():
    s = "".join(P(p, DEFIAS, 5) for p in CAPE_OUT) + "".join(P(p, CANVAS_BR, 3) for p in CAPE_IN)
    for side in (0, 1):
        sg = 1 if side == 0 else -1
        # rough canvas: weave marks between the fuse and the body
        for i, (x, y) in enumerate(qpts(*CAPE_EDGE[side], n=8)[2:7]):
            s += LN("M %.1f %.1f l %.1f 4" % (x + sg * 22, y, sg * 5), CANVAS_BR2, 1.6, 0.8)
        # the fuse cord down the outer edge into the bundle of dynamite
        d = smooth(fuse_pts(side))
        s += LN(d, INK, 6.5) + LN(d, "#4a3a30", 3.8) + DASH(d, "#8a7258", 3.8, 1.2, 3.2)
        s += dynamite(side)
        # a glowing ember where the fuse enters the bundle
        ex, ey = fuse_pts(side)[-1]
        s += CI(ex, ey, 3.6, FLASH, 1.8) + CI(ex - 0.8, ey - 0.8, 1.4, FLASH_LT, 0)
    return s


def cape_fuse():
    return "".join(LN(smooth(fuse_pts(side)), "#ffffff", 10) for side in (0, 1))


def fuse_spots(side):
    """glint spots along the lower part of a fuse cord (canvas units)"""
    pts = fuse_pts(side)[2:]
    return [box(canvas(*p), 6) for p in pts]


# ---------------------------------------------------------------- weapon: Cookie's Galley Tenderizer (right paw)
HEADY = -122           # centre of the tenderizer head
RAGY = -40             # the rag wrap, just above the paw
STUDS = [(-14, -10), (0, -10), (14, -10), (-14, 4), (0, 4), (14, 4)]


def stud(x, y, r, mask=False):
    """a pyramid stud seen from the front: four facets"""
    if mask: return P("M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x, y - r, x + r, y, x, y + r, x - r, y), "#ffffff", 0)
    s = P("M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x, y - r, x + r, y, x, y + r, x - r, y), GUNMETAL, 1.6)
    s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x, y - r, x - r, y, x, y), GUNMETAL_LT, 0)
    s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x, y + r, x + r, y, x, y), GUNMETAL_DK, 0)
    return s


def teeth(x, sg, mask=False):
    """pyramid teeth on an end face, sticking out sideways"""
    s = ""
    for k in range(4):
        y = HEADY - 15 + k * 10
        d = "M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x, y - 4.5, x + sg * 6, y, x, y + 4.5)
        s += P(d, "#ffffff", 0) if mask else P(d, GUNMETAL_LT, 2)
    return s


def mallet():
    s = ""
    # handle: chunky wood, pommel knob
    s += RC(-6.5, -100, 13, 132, "#8a5a32", 5, 4) + LN("M -2.5 -94 L -2.5 24", "#b07a46", 2.5)
    for y in (-70, -40): s += LN("M -6 %d Q 0 %d 6 %d" % (y, y + 3, y - 1), "#5e3d24", 1.6)
    s += CI(0, 34, 8, "#5e3d24", 4) + CI(-2, 32, 2.4, "#8a5a32", 0)
    # red rag wrapped round the grip
    s += RC(-9, RAGY - 4, 18, 24, DEFIAS, 3, 3.5)
    for y in (0, 7, 14): s += LN("M -9 %d L 9 %d" % (RAGY + y, RAGY + y + 4), DEFIAS_DK, 1.8)
    # the fish skeleton tied to the neck with string
    s += LN("M 6 -96 Q 14 -86 16 -74", "#efe6cc", 1.4) + LN("M 6 -96 Q 14 -86 16 -74", INK, 0.6, 0.6)
    fx, fy = 17, -60
    s += LN("M %d %d L %d %d" % (fx, fy - 14, fx, fy + 10), INK, 4) + LN("M %d %d L %d %d" % (fx, fy - 14, fx, fy + 10), "#efe6cc", 2)
    for k in range(4):
        y = fy - 8 + k * 4.5
        s += LN("M %d %.1f Q %d %.1f %d %.1f" % (fx - 6, y + 2, fx, y - 2, fx + 6, y + 2), INK, 3.2) + LN("M %d %.1f Q %d %.1f %d %.1f" % (fx - 6, y + 2, fx, y - 2, fx + 6, y + 2), "#efe6cc", 1.6)
    s += P("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (fx - 6, fy - 14, fx, fy - 26, fx + 6, fy - 14, fx, fy - 10, fx - 6, fy - 14), "#efe6cc", 2)
    s += CI(fx - 1, fy - 17, 1.4, INK, 0)
    s += P("M %d %d L %d %d L %d %d Z" % (fx, fy + 9, fx - 6, fy + 16, fx + 6, fy + 16), "#efe6cc", 2)
    # the iron head: a big square block, studded front, teeth on both end faces
    s += teeth(-27, -1) + teeth(27, 1)
    s += RC(-28, HEADY - 22, 56, 44, GUNMETAL, 5, 4.5)
    s += RC(-28, HEADY - 22, 7, 44, GUNMETAL_DK, 2, 0) + RC(21, HEADY - 22, 7, 44, GUNMETAL_DK, 2, 0)
    s += RC(-28, HEADY - 22, 56, 44, "none", 5, 4.5)
    s += LN("M -20 %d L 20 %d" % (HEADY - 18, HEADY - 18), GUNMETAL_LT, 2.5)
    for x, y in STUDS: s += stud(x, HEADY + y + 1, 6.5)
    # ship's rope binding the head to the handle
    for k in range(3):
        y = HEADY + 24 + k * 6
        s += ROPELN("M -10 %d Q 0 %d 10 %d" % (y, y + 4, y - 2), 4)
    s += ROPELN("M -26 %d L 26 %d" % (HEADY + 13, HEADY + 13), 3.5)
    return RHAND(s)


def mallet_studs():
    return RHAND("".join(stud(x, HEADY + y + 1, 6.5, mask=True) for x, y in STUDS) + teeth(-27, -1, True) + teeth(27, 1, True))


def mallet_rag(k):
    """the rag's loose ends fluttering off the grip"""
    sw = (-5, 5)[k]
    s = P("M 8 2 Q %d %d %d %d L %d %d Q %d %d 8 10 Z" % (18, 0 + sw, 30, 4 + sw * 1.6, 27, 11 + sw * 1.6, 18, 9 + sw, ), DEFIAS, 3)
    s += P("M 8 10 Q %d %d %d %d L %d %d Q %d %d 8 16 Z" % (16, 14 - sw, 24, 22 - sw * 0.6, 19, 26 - sw * 0.6, 14, 19 - sw), DEFIAS_DK, 3)
    return RHAND('<g transform="translate(0 %d)">%s</g>' % (RAGY, s))


# ---------------------------------------------------------------- aura: Greenskin's Broadside
def aura_blast():
    return sprite(blast(60, seed=23), 128)


# ---------------------------------------------------------------- positions for the effects
MUZZLE_L = canvas(*cannon_point(-CANNON_LEN - 9))
MUZZLE_R = (512 - MUZZLE_L[0], MUZZLE_L[1])
PIN = canvas(*head_to_body(*KNOT))
BUCKLE = canvas(ANCHOR[0], ANCHOR[1] + 8)
HORN_TIP = canvas(HORN[0] + 9, HORN[1] + 36)
STUD_C = canvas(*hand_to_body(0, HEADY))

SMOKEC = [0.85, 0.83, 0.8]
SET = {
    "key": "dm", "name": "The Deadmines", "zone": "dm", "lua": "Deadmines", "file": "deadmines",
    "about": "Deadmines set: Defias Brotherhood leathers and goblin foundry cannons that really fire, with a lit fuse racing down the drape. The whole set comes from finishing The Deadmines.",
    "preview_fur": "fur_ginger",
    "pieces": [
        {"id": "set_dm_mask", "slot": "head", "kind": "head", "art": "dm_mask", "name": "VanCleef's Crimson Mask", "rarity": 5,
         "icon": "INV_Misc_Bandana_03", "boss": "Edwin VanCleef", "word": "mask",
         "svg": helm(), "layers": frames(3, helm_tails, "tails"),
         "anim": [
             {"kind": "flip", "keys": [K("dm_mask", "tails%d" % i) for i in range(1, 4)], "fps": 6},
             {"kind": "glint", "sprite": "a_spark", "n": 1, "spots": [box(PIN, 6)], "size": [16, 24], "gap": [0.8, 2.0],
              "color": [1, 0.85, 0.5], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_dm_shoulders", "slot": "shoulder", "kind": "shoulder", "art": "dm_shoulders", "name": "Gilnid's Foundry Cannon Pauldrons", "rarity": 4,
         "icon": "INV_Shoulder_06", "boss": "Gilnid", "word": "shoulders",
         "svg": shoulders(), "layers": {"blast": shoulders_blast()},
         "anim": [
             {"kind": "glint", "sprite": "k_dm_shoulders_blast", "n": 1, "spots": [box(MUZZLE_L, 4)], "size": [72, 96], "life": 0.4,
              "gap": [1.4, 3.0], "at": "front"},
             {"kind": "glint", "sprite": "k_dm_shoulders_blast", "n": 1, "spots": [box(MUZZLE_R, 4)], "size": [72, 96], "life": 0.4,
              "gap": [1.4, 3.0], "at": "front"},
             {"kind": "particles", "sprite": "t_puff", "n": 2, "box": box(MUZZLE_L, 10), "vx": [-30, -12], "vy": [-30, -14], "life": [1.0, 1.6],
              "size": [14, 22], "grow": 1.2, "color": SMOKEC, "alpha": 0.75, "at": "front"},
             {"kind": "particles", "sprite": "t_puff", "n": 2, "box": box(MUZZLE_R, 10), "vx": [12, 30], "vy": [-30, -14], "life": [1.0, 1.6],
              "size": [14, 22], "grow": 1.2, "color": SMOKEC, "alpha": 0.75, "at": "front"},
         ]},
        {"id": "set_dm_chest", "slot": "chest", "kind": "chest", "art": "dm_chest", "name": "Smite's Blackened Jerkin", "rarity": 4,
         "icon": "INV_Chest_Leather_08", "boss": "Mr. Smite", "word": "jerkin",
         "svg": chest(), "layers": {"brass": chest_brass()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K("dm_chest", "brass"), "scale": 80, "vx": 0, "vy": 20, "color": [1, 0.9, 0.6], "blend": "ADD"},
             {"kind": "glint", "sprite": "a_spark", "n": 2, "spots": [box(BUCKLE, 8), box(HORN_TIP, 4)], "size": [16, 24], "gap": [0.6, 1.6],
              "color": [1, 0.9, 0.6], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_dm_cape", "slot": "back", "kind": "back", "art": "dm_cape", "name": "Miner Johnson's Fuse-Line Drape", "rarity": 4,
         "icon": "INV_Misc_Cape_08", "boss": "Miner Johnson", "word": "cape",
         "svg": cape(), "layers": {"fuse": cape_fuse()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K("dm_cape", "fuse"), "scale": 40, "vx": 0, "vy": 45, "color": [1, 0.7, 0.25], "blend": "ADD"},
             {"kind": "glint", "sprite": "a_spark", "n": 2, "spots": fuse_spots(0), "size": [14, 22], "gap": [0.1, 0.4],
              "color": [1, 0.8, 0.35], "blend": "ADD", "at": "front"},
             {"kind": "glint", "sprite": "a_spark", "n": 2, "spots": fuse_spots(1), "size": [14, 22], "gap": [0.1, 0.4],
              "color": [1, 0.8, 0.35], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_dm_mallet", "slot": "main", "kind": "weapon", "art": "dm_mallet", "name": "Cookie's Galley Tenderizer", "rarity": 5,
         "icon": "INV_Mace_05", "boss": "Cookie", "word": "mallet",
         "svg": mallet(), "layers": dict(studs=mallet_studs(), **frames(2, mallet_rag, "rag")),
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K("dm_mallet", "studs"), "scale": 80, "vx": 0, "vy": -50, "color": [0.9, 0.95, 1], "blend": "ADD"},
             {"kind": "flip", "keys": [K("dm_mallet", "rag1"), K("dm_mallet", "rag2")], "fps": 4},
             {"kind": "glint", "sprite": "a_spark", "n": 1, "spots": [box(STUD_C, 20)], "size": [16, 24], "gap": [0.6, 1.6],
              "color": [0.9, 0.95, 1], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_dm_aura", "slot": "effect", "kind": "effect", "art": "fx_dm_broadside", "name": "Greenskin's Broadside", "rarity": 4,
         "icon": "INV_Misc_Bomb_04", "boss": "Captain Greenskin", "word": "aura", "glow": (1.0, 0.7, 0.3),
         "fx": {"layer": "back", "anim": "flicker"},
         "layers": {"blast": aura_blast()},
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [1, 0.55, 0.15], "a": [0.1, 0.35], "speed": 3,
              "flicker": True, "blend": "ADD", "at": "behind"},
             {"kind": "glint", "sprite": "k_fx_dm_broadside_blast", "n": 3, "spots": [[0, 150, 60, 230], [452, 150, 512, 230], [150, 30, 362, 110]],
              "size": [84, 116], "life": 0.45, "gap": [0.8, 2.2], "at": "behind"},
             {"kind": "particles", "sprite": "t_puff", "n": 7, "box": [0, 280, 512, 440], "vx": [-14, 14], "vy": [-26, -10], "life": [2.2, 3.2],
              "size": [40, 64], "grow": 1.6, "sway": 6, "color": [0.78, 0.76, 0.73], "alpha": 0.6, "at": "behind"},
             {"kind": "particles", "sprite": "a_spark", "n": 3, "box": [30, 200, 140, 380], "vx": [-60, 20], "vy": [-60, -20], "life": [0.3, 0.6],
              "size": [8, 12], "color": [1, 0.75, 0.3], "blend": "ADD", "at": "front"},
             {"kind": "particles", "sprite": "a_spark", "n": 3, "box": [372, 200, 482, 380], "vx": [-20, 60], "vy": [-60, -20], "life": [0.3, 0.6],
              "size": [8, 12], "color": [1, 0.75, 0.3], "blend": "ADD", "at": "front"},
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
