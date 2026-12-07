"""Razorfen Downs set (1.8.0): the withered kraul taken by the Scourge. Bleached bone, grey dead thorns,
stitched boar hides, Death's Head plum cloth and Amnennar's rime on every tip, with one warm accent:
Mordresh's fire eye. Its own effect is a grave fog that rolls sideways along the ground (nothing else in
the game moves sideways), and every piece has a white rime cap that slowly forms and clears. The whole
set comes from finishing the real Razorfen Downs (its last boss, Amnennar the Coldbringer).
  python3 tools/sets/razorfen_downs.py            -> Art/v/k_rfd_*.tga, Art/rfd_*.tga, Sets/RazorfenDowns.lua
  python3 tools/set_preview.py tools/sets/razorfen_downs.py <out>   -> animated preview
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: bleached bone, dead thorn, Death's Head plum, lich rime and ice, one ember
BONE, BONE_SH, BONE_LT = "#e9e2d0", "#b6ad98", "#f7f3e8"
DEADTHORN, DEADTHORN_DK, DEADTHORN_LT = "#6b6158", "#3a3430", "#8d8379"
PLUM, PLUM_LT, PLUM_DK = "#3f2b4c", "#6b4c80", "#2a1c33"
RIME, ICE, ICE_DK, LICH = "#d9f3ff", "#73c6ff", "#3f86b8", "#9b8cff"
FOG, FOG_LT, FOG_SH = "#d8e6f3", "#eef5fb", "#a9bccd"
EMBER, EMBER_LT = "#ff8a3a", "#ffe0a0"
CARA, CARA_LT = "#23202a", "#4b4658"
FOGC = [0.85, 0.9, 0.95]
RIMEC = [0.85, 0.95, 1.0]
ICEC = [0.45, 0.78, 1.0]

def frames(n, fn, name="fl"):
    return {"%s%d" % (name, k + 1): fn(k) for k in range(n)}

# a blur whose region is the whole canvas, so the glow of a small shape is never cut off into a box
WIDEBLUR = ('<defs><filter id="wblur" filterUnits="userSpaceOnUse" x="-400" y="-400" width="1100" height="1100">'
            '<feGaussianBlur stdDeviation="4"/></filter></defs>')
def blur(s): return WIDEBLUR + '<g filter="url(#wblur)">%s</g>' % s

def spike_pts(bx, by, ang, L, W, jag=0.0):
    """a spike standing on (bx, by), leaning ang degrees (0 = up); jag cuts a notch into its left side"""
    a = math.radians(ang)
    ux, uy = math.sin(a), -math.cos(a)
    vx, vy = math.cos(a), math.sin(a)
    pt = lambda t, s: (bx + ux * t + vx * s, by + uy * t + vy * s)
    return [pt(0, -W / 2.0), pt(L * 0.45, -W * 0.36), pt(L * 0.5, -W * (0.36 - jag)), pt(L * 0.62, -W * 0.3), pt(L, 0),
            pt(L * 0.55, W * 0.32), pt(0, W / 2.0)], pt, L

def spike_d(pts):
    return "M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % tuple(
        c for p in (pts[0], pts[1], pts[2], pts[3], pts[3], pts[4], pts[5], pts[6]) for c in p)

def bone_spike(bx, by, ang, L, W, jag=0.18, ink=4, fill=BONE, shade=BONE_SH):
    pts, pt, L = spike_pts(bx, by, ang, L, W, jag)
    s = P(spike_d(pts), fill, ink)
    # the shaded right half and a crack
    s += P("M %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Z" % (pt(0, 0) + pt(L * 0.95, 0) + pt(L * 0.55, W * 0.3) + pts[6] + pt(0, 0)), shade, 0)
    s += LN("M %.1f %.1f L %.1f %.1f L %.1f %.1f" % (pt(L * 0.2, -W * 0.05) + pt(L * 0.32, W * 0.08) + pt(L * 0.42, -W * 0.02)), shade, 1.6)
    s += P(spike_d(pts), "none", ink)
    return s

def rime_cap(bx, by, ang, L, W, frac=0.25, col=RIME, ink=2.5, drip=True):
    """a white crust on a spike's tip: covers the top frac of it, with a lumpy lower edge and an icicle"""
    pts, pt, L = spike_pts(bx, by, ang, L, W)
    t0 = L * (1 - frac)
    w0 = W * 0.5 * (1 - (1 - frac) * 0.35) + 1.5
    d = "M %.1f %.1f L %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
        pt(t0, -w0) + pt(L + 1.5, 0) + pt(t0, w0) + pt(t0 - 3, w0 * 0.5) + pt(t0 + 1, 0) + pt(t0 - 3, -w0 * 0.5) + pt(t0, -w0))
    s = P(d, col, ink)
    if drip:
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (pt(t0 + 1, w0 * 0.2) + pt(t0 - 7, w0 * 0.35) + pt(t0 + 1, w0 * 0.75)), col, ink * 0.7)
    return s

def rime_glow_cap(bx, by, ang, L, W, frac=0.27):
    """the rime layer's version of a cap: a soft halo plus a crisp white crust"""
    pts, pt, L = spike_pts(bx, by, ang, L, W)
    tip = pt(L * (1 - frac * 0.45), 0)
    return blur('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#ffffff" opacity=".5"/>' % (tip[0], tip[1], W * 0.4 + 2)) + rime_cap(bx, by, ang, L, W, frac, "#ffffff", 0, drip=False)

def thorn_branch(d, w=5, col=DEADTHORN):
    return LN(d, INK, w + 4) + LN(d, col, w) + LN(d, DEADTHORN_LT, max(1.2, w * 0.3))

def barb(x, y, ang, L=8, col=DEADTHORN, ink=2.2):
    """a small hooked thorn sticking out of a branch"""
    a = math.radians(ang)
    tx, ty = x + math.sin(a) * L, y - math.cos(a) * L
    nx, ny = math.cos(a) * L * 0.3, math.sin(a) * L * 0.3
    return P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - nx, y - ny, tx, ty, x + nx, y + ny), col, ink)

def icicle(x, y, L, W=6, col=RIME, ink=2.5):
    return P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - W / 2.0, y, x, y + L, x + W / 2.0, y), col, ink) + \
        LN("M %.1f %.1f L %.1f %.1f" % (x - W * 0.15, y + 1.5, x - W * 0.05, y + L * 0.6), "#ffffff", 1.2)

def sprite(inner, S=64):
    """a particle sprite: the drawing centred in an exact S x S box (faint corner dots fix the crop)"""
    dots = '<rect x="2" y="2" width="1" height="1" fill="#fff" opacity=".03"/><rect x="%d" y="%d" width="1" height="1" fill="#fff" opacity=".03"/>' % (1 + S, 1 + S)
    return '<g transform="translate(%.1f %.1f)">%s</g>%s' % (2 + S / 2.0, 2 + S / 2.0, inner, dots)

def fog_bank():
    """the grave fog: a low, wide bank of lumpy mist (white, tinted in game), flat so it reads as rolling sideways"""
    lumps = [(-13, 3, 11, 7), (0, -2, 13, 9), (13, 3, 11, 6), (0, 8, 22, 5), (-7, -6, 8, 6), (8, -5, 8, 6)]
    body = "".join('<ellipse cx="%d" cy="%d" rx="%d" ry="%d" fill="#ffffff" opacity=".95"/>' % l for l in lumps)
    return sprite('<g filter="url(#fblur)">%s</g>' % body)
FOGBLUR = '<defs><filter id="fblur" filterUnits="userSpaceOnUse" x="-400" y="-400" width="1100" height="1100"><feGaussianBlur stdDeviation="2.6"/></filter></defs>'
FOG_SPRITE = "k_fx_rfd_gravefrost_fog"

# ---------------------------------------------------------------- crown (head space)
# bone spikes standing on the band: (x, y, lean, length, width)
CROWN = [(68, 78, -36, 40, 18), (188, 78, 36, 40, 18), (88, 70, -20, 58, 20), (168, 70, 20, 58, 20),
         (108, 66, -8, 46, 18), (148, 66, 8, 46, 18), (128, 64, 0, 74, 24)]
# dead thorn spikes between them (darker, crooked)
THORNS = [(78, 74, -30, 34, 10), (178, 74, 30, 34, 10), (98, 67, -14, 32, 9), (158, 67, 14, 32, 9), (118, 64, -5, 30, 8), (138, 64, 5, 30, 8)]
BAND_TOP = "M 56 80 Q 128 56 200 80"
BAND = "M 56 80 Q 128 56 200 80 L 204 100 Q 128 76 52 100 Z"
GEM_C = (128, 86)

def crown():
    s = ""
    for c in THORNS: s += bone_spike(*c, jag=0.3, ink=3, fill=DEADTHORN, shade=DEADTHORN_DK)
    for c in THORNS: s += rime_cap(*c, frac=0.24, ink=2, drip=False)
    for c in CROWN: s += bone_spike(*c)
    for c in CROWN: s += rime_cap(*c)
    # the plum cloth band, wrapped round and stitched
    s += P(BAND, PLUM, 5)
    s += LN("M 60 88 Q 128 66 196 88", PLUM_LT, 3)
    for x in (70, 90, 166, 186):
        y = 80 - (1 - ((x - 128) / 72.0) ** 2) * 12 + 9
        s += LN("M %d %.1f L %d %.1f" % (x - 4, y - 4, x + 4, y + 4), BONE_SH, 2) + LN("M %d %.1f L %d %.1f" % (x + 4, y - 4, x - 4, y + 4), BONE_SH, 2)
    # dead thorn branches woven along the band, with barbs
    br = "M 50 92 Q 70 70 92 86 Q 110 98 128 78 Q 146 98 164 86 Q 186 70 206 92"
    s += thorn_branch(br, 4.5)
    for x, y, a in ((60, 82, -40), (80, 78, 10), (100, 92, 160), (114, 86, -20), (142, 86, 20), (156, 92, 200), (176, 78, -10), (196, 82, 40)):
        s += barb(x, y, a)
    # small icicles hanging under the band
    for x in (64, 78, 96, 160, 178, 192):
        yb = 100 - (1 - ((x - 128) / 76.0) ** 2) * 24 + 1
        s += icicle(x, yb, 7 + (x % 3) * 2, 5)
    # the phylactery: a faceted ice gem in a bone-claw setting
    gx, gy = GEM_C
    for sx in (-1, 1):
        claw = "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (gx + sx * 6, gy + 16, gx + sx * 22, gy + 12, gx + sx * 18, gy - 12,
              gx + sx * 14, gy - 2, gx + sx * 10, gy + 6, gx + sx * 8, gy + 10, gx + sx * 6, gy + 16)
        s += P(claw, BONE, 3.5) + LN("M %d %d L %d %d" % (gx + sx * 16, gy + 2, gx + sx * 20, gy), BONE_SH, 1.6)
    s += P("M %d %d L %d %d L %d %d L %d %d L %d %d L %d %d Z" % (gx, gy - 17, gx + 12, gy - 6, gx + 9, gy + 11, gx, gy + 17, gx - 9, gy + 11, gx - 12, gy - 6), ICE, 4)
    s += P("M %d %d L %d %d L %d %d L %d %d Z" % (gx, gy - 17, gx - 12, gy - 6, gx - 4, gy - 2, gx, gy - 6), RIME, 0)
    s += P("M %d %d L %d %d L %d %d Z" % (gx, gy - 6, gx + 12, gy - 6, gx + 9, gy + 11), ICE_DK, 0)
    s += LN("M %d %d L %d %d L %d %d M %d %d L %d %d" % (gx - 12, gy - 6, gx, gy - 6, gx + 12, gy - 6, gx, gy - 6, gx, gy + 17), "#ffffff", 1.4, 0.7)
    s += P("M %d %d L %d %d L %d %d L %d %d L %d %d L %d %d Z" % (gx, gy - 17, gx + 12, gy - 6, gx + 9, gy + 11, gx, gy + 17, gx - 9, gy + 11, gx - 12, gy - 6), "none", 4)
    # the bone talons gripping over the gem's edge
    for sx in (-1, 1):
        s += P("M %d %d Q %d %d %d %d L %d %d Z" % (gx + sx * 14, gy - 4, gx + sx * 12, gy - 16, gx + sx * 4, gy - 16, gx + sx * 10, gy - 8), BONE, 2.5)
    s += P("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (gx - 6, gy + 16, gx, gy + 24, gx + 6, gy + 16, gx, gy + 13, gx - 6, gy + 16), BONE, 2.5)
    return HEAD(s)

def crown_rime():
    s = "".join(rime_glow_cap(*c) for c in CROWN) + "".join(rime_glow_cap(*c, frac=0.25) for c in THORNS)
    return HEAD(s)

def crown_gem():
    gx, gy = GEM_C
    s = blur(CI(gx, gy, 20, ICE, 0)) + blur(CI(gx, gy, 11, "#ffffff", 0))
    s += P("M %d %d L %d %d L %d %d L %d %d Z" % (gx, gy - 11, gx + 7, gy, gx, gy + 11, gx - 7, gy), "#ffffff", 0)
    return HEAD(s)

# ---------------------------------------------------------------- spider-carapace pauldrons (body space)
def spider_leg(pts, w=7):
    """a jointed black spider leg through pts, with knobbly joints, frost on the knees and a sharp tip"""
    d = "M " + " L ".join("%.1f %.1f" % p for p in pts)
    s = LN(d, INK, w + 4.5) + LN(d, CARA, w) + LN(d, CARA_LT, 2)
    for x, y in pts[1:-1]: s += CI(x, y, w * 0.5 + 1.5, CARA, 2.5) + CI(x - 1, y - 1.5, 1.8, RIME, 0)
    tx, ty = pts[-1]; px, py = pts[-2]
    L = math.hypot(tx - px, ty - py)
    ux, uy = (tx - px) / L, (ty - py) / L
    s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (tx - uy * 3.5, ty + ux * 3.5, tx + ux * 9, ty + uy * 9, tx + uy * 3.5, ty - ux * 3.5), BONE, 2.2)
    return s

def web_strands(cx, cy, col="#ffffff", w=1.5, op=0.8):
    """a frosted cobweb draped over the top-outer corner of the shell: a fan of threads and sagging rings"""
    s, beads = "", []
    hub = (cx - 30, cy - 18)
    ends = [(cx - 2, cy - 22), (cx + 4, cy - 6), (cx - 6, cy + 12), (cx - 26, cy + 16)]
    for e in ends: s += LN("M %.1f %.1f L %.1f %.1f" % (hub + e), col, w, op)
    for r in (0.4, 0.75):
        pts = [(hub[0] + (e[0] - hub[0]) * r, hub[1] + (e[1] - hub[1]) * r) for e in ends]
        d = "M %.1f %.1f" % pts[0]
        for a, b in zip(pts, pts[1:]):
            d += " Q %.1f %.1f %.1f %.1f" % ((a[0] + b[0]) / 2 + 3, (a[1] + b[1]) / 2 + 1, b[0], b[1])
        s += LN(d, col, w * 0.9, op)
        beads += pts[1:3]
    return s, beads

SH_DOME = None
def dome_d(cx, cy):
    return "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 34, cy + 10, cx + 30, cy - 26, cx - 4, cy - 26,
        cx - 40, cy - 24, cx - 44, cy + 14, cx - 4, cy + 30, cx + 34, cy + 10)

def rime_ridge(cx, cy):
    return "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (
        cx - 36, cy - 12, cx - 32, cy - 26, cx - 4, cy - 26, cx + 26, cy - 26, cx + 30, cy - 8,
        cx + 22, cy - 10, cx + 14, cy - 16, cx + 2, cy - 11, cx - 10, cy - 17, cx - 22, cy - 10, cx - 36, cy - 12)

def pauldron():
    cx, cy = SH_C
    s = ""
    # two spider legs curling out from under the shell and over its outer edge
    s += spider_leg([(cx - 14, cy - 16), (cx - 30, cy - 40), (cx - 46, cy - 34), (cx - 50, cy - 16)])
    s += spider_leg([(cx - 22, cy + 4), (cx - 42, cy - 4), (cx - 52, cy + 12), (cx - 46, cy + 32)])
    dome = dome_d(cx, cy)
    s += P(dome, CARA, 5)
    # glossy plates of the shell, with a plum sheen
    s += LN("M %d %d Q %d %d %d %d" % (cx - 38, cy + 2, cx - 4, cy - 10, cx + 30, cy - 2), INK, 2.5)
    s += LN("M %d %d Q %d %d %d %d" % (cx - 32, cy + 17, cx - 4, cy + 7, cx + 26, cy + 13), INK, 2.5)
    s += LN("M %d %d Q %d %d %d %d" % (cx - 34, cy + 6, cx - 4, cy - 4, cx + 26, cy + 3), PLUM_LT, 2.5, 0.8)
    s += LN("M %d %d Q %d %d %d %d" % (cx - 30, cy - 12, cx - 12, cy - 20, cx + 8, cy - 18), "#8a84a0", 4)
    s += LN("M %d %d Q %d %d %d %d" % (cx - 22, cy + 13, cx - 10, cy + 10, cx + 2, cy + 11), "#6c6680", 2.5)
    # the bleached hourglass marking
    s += P("M %d %d L %d %d L %d %d L %d %d L %d %d L %d %d Z" % (cx - 10, cy - 4, cx - 2, cy + 3, cx + 6, cy - 4, cx + 4, cy + 12, cx - 2, cy + 7, cx - 8, cy + 12), BONE, 2.2)
    # rime along the top ridge, with icicles
    s += P(rime_ridge(cx, cy), RIME, 3)
    for x, L in ((-28, 6), (-14, 8), (2, 6), (16, 7)): s += icicle(cx + x, cy - 13 + (2 if x in (-28, 16) else 0), L, 4, RIME, 2)
    # a frosted cobweb with ice beads
    web, beads = web_strands(cx, cy)
    s += web
    for x, y in beads: s += CI(x, y, 2.2, ICE, 1.4)
    s += P(dome, "none", 5)
    return BOTH(s)

def pauldron_rime():
    cx, cy = SH_C
    r = rime_ridge(cx, cy)
    s = blur('<path d="%s" fill="#ffffff" opacity=".6"/>' % r) + P(r, "#ffffff", 0)
    web, beads = web_strands(cx, cy, "#ffffff", 1.6, 1)
    s += web + "".join(CI(x, y, 2.6, "#ffffff", 0) for x, y in beads)
    return BOTH(s)

# ---------------------------------------------------------------- stitched hide vest (body space)
PATCHES = [("M 40 100 L 112 112 L 104 158 L 40 150 Z", "#cbbd9f"),
           ("M 112 112 L 150 110 L 156 150 L 104 158 Z", "#ddd2ba"),
           ("M 150 110 L 220 100 L 220 160 L 156 150 Z", "#b9aa8c"),
           ("M 40 150 L 104 158 L 98 230 L 40 230 Z", "#a99a7e"),
           ("M 104 158 L 156 150 L 160 230 L 98 230 Z", "#d3c7ad"),
           ("M 156 150 L 220 160 L 220 230 L 160 230 Z", "#c4b597")]
SEAMS = ["M 108 112 L 101 158 L 96 214", "M 152 110 L 157 150 L 162 214", "M 60 152 L 101 158 L 157 150 L 196 156"]

def stitches_on(d, n, col=PLUM, w=2.8, size=3.6):
    """crude x-stitches along a seam (a polyline path 'M x y L x y ...')"""
    nums = [float(v) for v in d.replace("M", " ").replace("L", " ").split()]
    pts = list(zip(nums[0::2], nums[1::2]))
    segs = list(zip(pts, pts[1:]))
    tot = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in segs)
    s = ""
    for i in range(n):
        t = tot * (i + 0.5) / n
        for a, b in segs:
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if t <= L:
                u = t / L
                x, y = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
                s += LN("M %.1f %.1f L %.1f %.1f M %.1f %.1f L %.1f %.1f" % (x - size, y - size, x + size, y + size, x + size, y - size, x - size, y + size), col, w)
                break
            t -= L
    return s

def needle(x, y, ang, L=26):
    a = math.radians(ang)
    tx, ty = x + math.sin(a) * L, y - math.cos(a) * L
    s = LN("M %.1f %.1f L %.1f %.1f" % (x, y, tx, ty), INK, 6.5) + LN("M %.1f %.1f L %.1f %.1f" % (x, y, tx, ty), BONE_LT, 3)
    s += CI(tx, ty, 3.6, BONE, 2.2) + CI(tx, ty, 1.2, INK, 0)
    return s

RIB_C = (128, 166)
def ribcage(col=BONE_LT, ink=3.5):
    cx, cy = RIB_C
    s = ""
    for i, (dy, w) in enumerate(((-10, 17), (-1, 20), (8, 18))):
        for sx in (-1, 1):
            d = "M %d %d Q %d %d %d %d" % (cx + sx * 4, cy + dy, cx + sx * (w + 4), cy + dy - 4, cx + sx * w, cy + dy + 9)
            s += LN(d, INK, 7.5) + LN(d, col, 4)
    s += RC(cx - 5, cy - 18, 10, 38, col, 4, ink)
    for y in (-7, 2, 11): s += LN("M %d %d L %d %d" % (cx - 4, cy + y, cx + 4, cy + y), BONE_SH, 1.8)
    return s

def vest():
    clip = '<defs><clipPath id="rfdbody"><path d="%s"/></clipPath></defs>' % BODY_OUT
    s = clip + P(BODY_OUT, BONE, 5)
    inner = ""
    for d, c in PATCHES: inner += P(d, c, 0)
    # hair tufts and scars on the hides
    for x, y in ((70, 128), (182, 126), (66, 178), (190, 182), (124, 132), (146, 190)):
        inner += LN("M %d %d l 4 -6 M %d %d l 6 -4 M %d %d l 2 -7" % (x, y, x + 6, y + 2, x - 6, y + 2), "#8a7c62", 1.8)
    inner += LN("M 178 190 Q 186 196 194 192", BONE_SH, 2) + LN("M 64 196 Q 72 190 80 196", BONE_SH, 2)
    for d in SEAMS: inner += LN(d, INK, 3) + LN(d, "#8a7c62", 1.2)
    inner += stitches_on(SEAMS[0], 5) + stitches_on(SEAMS[1], 5) + stitches_on(SEAMS[2], 8)
    # rime along the neckline and the hem
    inner += P("M 60 118 Q 128 136 196 118 L 196 112 L 60 112 Z", RIME, 0)
    inner += P("M 56 214 L 56 204 Q 64 210 72 204 Q 82 212 92 205 Q 104 213 116 205 Q 128 213 140 205 Q 152 213 164 205 Q 174 212 184 204 Q 192 210 200 204 L 200 214 Z", RIME, 2.5)
    s += '<g clip-path="url(#rfdbody)">%s</g>' % inner
    s += needle(80, 168, 35) + needle(176, 140, -40, 22)
    s += ribcage()
    # frost on the clasp
    cx, cy = RIB_C
    s += P("M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx - 7, cy - 18, cx - 6, cy - 24, cx, cy - 24, cx + 6, cy - 24, cx + 7, cy - 18, cx, cy - 15, cx - 7, cy - 18), RIME, 2)
    s += P(BODY_OUT, "none", 5)
    return s

def vest_stitches():
    s = ""
    for d, n in ((SEAMS[0], 5), (SEAMS[1], 5), (SEAMS[2], 8)):
        s += blur('<g opacity=".7">%s</g>' % stitches_on(d, n, "#ffffff", 4.5, 4)) + stitches_on(d, n, "#ffffff", 2.2, 3.6)
    return '<defs><clipPath id="rfdbody2"><path d="%s"/></clipPath></defs><g clip-path="url(#rfdbody2)">%s</g>' % (BODY_OUT, s)

def vest_rime():
    s = P("M 60 120 Q 128 138 196 120 L 196 112 L 60 112 Z", "#ffffff", 0)
    s += P("M 56 214 L 56 204 Q 64 210 72 204 Q 82 212 92 205 Q 104 213 116 205 Q 128 213 140 205 Q 152 213 164 205 Q 174 212 184 204 Q 192 210 200 204 L 200 214 Z", "#ffffff", 0)
    s = blur(s) + s
    cx, cy = RIB_C
    s += blur('<g opacity=".6">%s</g>' % ribcage("#ffffff", 0))
    return '<defs><clipPath id="rfdbody3"><path d="%s"/></clipPath></defs><g clip-path="url(#rfdbody3)">%s</g>' % (BODY_OUT, s)

# ---------------------------------------------------------------- banshee shroud (side drapes)
def shroud():
    s = "".join(P(p, FOG, 5, ' fill-opacity="0.9"') for p in DRAPE_OUT) + "".join(P(p, PLUM, 3) for p in DRAPE_IN)
    # soft folds of the sheer cloth along the outer drape
    for side in DRAPE_EDGE:
        pts = qpts(*side, n=8)
        sg = 1 if pts[0][0] < 128 else -1
        d = "M " + " L ".join("%.1f %.1f" % (x + sg * 6, y) for x, y in pts[1:])
        s += LN(d, FOG_LT, 4)
        d2 = "M " + " L ".join("%.1f %.1f" % (x + sg * 12, y + 2) for x, y in pts[2:])
        s += LN(d2, FOG_SH, 2)
        # rime on the top folds by the shoulders
        x0, y0 = pts[0]; x1, y1 = pts[2]
        s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
            x0 + sg * 2, y0 + 2, x0 - sg * 14, y0 + 10, x1 - sg * 2, y1 + 6, x1 + sg * 10, y1 + 10, x0 + sg * 2, y0 + 18, x0 + sg * 14, y0 + 10), RIME, 2.5)
    return s

def hem(k):
    """the torn hem: long fraying strips hanging from the bottom of each drape, rippling (k = frame)"""
    rnd = random.Random(70)
    s = ""
    for sg, x0, x1 in ((1, 33, 62), (-1, 223, 194)):
        n = 4
        for i in range(n):
            u = (i + 0.5) / n
            x = x0 + (x1 - x0) * u
            y = 198 + 10 * u
            L = 20 + (1 - u) * 12 + rnd.random() * 4
            sway = math.sin(k * 2.1 + i * 1.9) * 4.5
            w = 6.5 - u * 1.5
            tx, ty = x + sway - sg * 5, min(y + L, 236)
            mx, my = x + sway * 0.4 - sg * 2, (y + ty) / 2
            # a strip with a forked, frayed end
            d = ("M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
                x - w, y - 8, mx - w * 0.9, my, tx - w * 0.8, ty - 5, tx - w * 0.55, ty, tx, ty - 4, tx + w * 0.45, ty + 1, tx + w * 0.8, ty - 6,
                mx + w * 0.9, my - 2, x + w, y - 8))
            s += P(d, FOG if i % 2 else FOG_LT, 2.5)
            s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x + sg * 1.5, y - 2, mx, my, tx - sg * 1, ty - 7), FOG_SH, 1.6)
    return s

# ---------------------------------------------------------------- gazing skull staff (right paw)
SKULL = (0, -150)
EYE_F = (-9, -156)   # Mordresh's fire eye (viewer's left)
EYE_I = (9, -156)    # the frosted socket

def femur(y0, y1):
    """one bleached femur from y0 (bottom) up to y1, knobbly ends"""
    s = RC(-5, y1 + 4, 10, y0 - y1 - 8, BONE, 4, 4)
    s += LN("M 2 %d L 2 %d" % (y1 + 8, y0 - 8), BONE_SH, 2.5)
    for y in (y0, y1):
        s += EL(-5, y, 7, 6, BONE, 3.5) + EL(5, y, 7, 6, BONE, 3.5)
    return s

def staff():
    s = femur(36, -8) + femur(-8, -62) + femur(-62, -116)
    for y in (-8, -62): s += RC(-9, y - 4, 18, 8, PLUM, 2, 3) + LN("M -7 %d L 7 %d" % (y, y), PLUM_LT, 1.6)
    # a dead thorn cage holding the skull (the skull and cage are drawn 1.3x around its centre)
    s += SKULL_TF % skull()
    return RHAND(s)

SKULL_TF = '<g transform="translate(0 -150) scale(1.3) translate(0 150)">%s</g>'
def skull():
    s = ""
    # the dead thorn cage: two branches climbing from the staff round both sides of the skull to meet over the brow
    cage = ["M -4 -116 Q -30 -122 -30 -150 Q -30 -176 -14 -186 Q -4 -192 4 -194", "M 4 -116 Q 30 -122 30 -150 Q 30 -176 14 -186 Q 4 -192 -4 -194"]
    for d in cage: s += thorn_branch(d, 3.5)
    for x, y, a in ((-31, -140, -95), (-30, -162, -70), (-20, -182, -35), (31, -140, 95), (30, -162, 70), (20, -182, 35), (-24, -124, -130), (24, -124, 130)):
        s += barb(x, y, a, 7)
    # the quilboar skull: broad brow, long snout, tusks curving up
    head = ("M -24 -170 Q -26 -184 0 -186 Q 26 -184 24 -170 Q 26 -156 18 -146 Q 14 -132 12 -124 "
            "Q 0 -118 -12 -124 Q -14 -132 -18 -146 Q -26 -156 -24 -170 Z")
    s += P(head, BONE, 4.5)
    s += P("M 4 -184 Q 22 -182 22 -168 Q 22 -156 14 -146 Q 10 -134 10 -126 Q 4 -124 2 -126 Z", BONE_SH, 0)
    s += P(head, "none", 4.5)
    # brow ridge cracks
    s += LN("M -6 -182 L -3 -176 L -6 -172", BONE_SH, 1.6)
    # sockets
    for (ex, ey) in (EYE_F, EYE_I):
        s += EL(ex, ey, 8, 7, DEADTHORN_DK, 3)
    s += CI(EYE_F[0], EYE_F[1], 3.5, EMBER, 0) + CI(EYE_F[0] - 0.5, EYE_F[1] - 0.5, 1.6, EMBER_LT, 0)
    # the right socket frosted over
    ex, ey = EYE_I
    s += P("M %d %d L %d %d L %d %d L %d %d L %d %d Z" % (ex - 6, ey - 1, ex - 2, ey - 6, ex + 5, ey - 4, ex + 6, ey + 3, ex - 1, ey + 5), ICE, 2)
    s += P("M %d %d L %d %d L %d %d Z" % (ex - 6, ey - 1, ex - 2, ey - 6, ex, ey), RIME, 0)
    # snout and nostrils
    s += EL(0, -128, 10, 6, BONE_SH, 3) + EL(-3.5, -128, 2, 2.6, DEADTHORN_DK, 0) + EL(3.5, -128, 2, 2.6, DEADTHORN_DK, 0)
    # tusks curving up from the snout, rime on their tips
    tusk = "M -10 -132 Q -26 -134 -30 -152 Q -22 -144 -12 -140 Z"
    s += P(tusk, BONE_LT, 3) + mirror(P(tusk, BONE_LT, 3), 0)
    s += P("M -27 -146 L -30 -152 L -24 -148 Z", RIME, 2) + mirror(P("M -27 -146 L -30 -152 L -24 -148 Z", RIME, 2), 0)
    # cheek hollows under the sockets, and the two thorn ends gripping the snout
    s += EL(-13, -145, 4, 2.5, BONE_SH, 0) + EL(13, -145, 4, 2.5, BONE_SH, 0)
    for sx in (-1, 1):
        d = "M %d -124 Q %d -134 %d -140" % (sx * 26, sx * 16, sx * 12)
        s += thorn_branch(d, 2.8)
    # rime on the cage and brow
    s += P("M -16 -184 Q 0 -192 16 -184 Q 8 -182 0 -184 Q -8 -182 -16 -184 Z", RIME, 2)
    s += P("M -4 -188 L 0 -196 L 4 -188 Z", RIME, 2)
    return s

def staff_fire():
    x, y = EYE_F
    return RHAND(SKULL_TF % (blur(CI(x, y, 10, EMBER, 0)) + CI(x, y, 4.5, EMBER, 0) + CI(x - 0.5, y - 0.5, 2.4, EMBER_LT, 0)))

def staff_ice():
    x, y = EYE_I
    return RHAND(SKULL_TF % (blur(CI(x, y, 9, ICE, 0)) + CI(x, y, 3, "#ffffff", 0)))

# ---------------------------------------------------------------- aura: grave frost (body space)
def gravefrost(k):
    """frost creeping across the ground under the paws: dead thorn sprigs and rime crystals spreading
    from small (k = 0) to large (k = 2); taller towards the edges, where they show beside the cat"""
    rnd = random.Random(19)
    reach = (66, 96, 118)[k]
    gy = 222
    s = blur('<ellipse cx="128" cy="%d" rx="%d" ry="%d" fill="%s" opacity=".85"/>' % (gy, reach + 8, 8 + k * 2, RIME))
    s += '<ellipse cx="128" cy="%d" rx="%d" ry="%.1f" fill="%s" stroke="%s" stroke-width="2.5"/>' % (gy, reach, 6 + k * 1.5, RIME, INK)
    s += '<ellipse cx="128" cy="%d" rx="%d" ry="%.1f" fill="%s"/>' % (gy + 1, reach * 0.8, 3 + k, "#ffffff")
    items = []
    for i in range(26):
        u = (i + 0.5) / 26
        x = 128 + (u - 0.5) * 2 * 118
        items.append((x, rnd.random(), rnd.random(), i))
    out = ""
    for x, r1, r2, i in sorted(items, key=lambda t: t[1]):
        if abs(x - 128) > reach - 4: continue
        e = abs(x - 128) / 118.0
        ry = 6 + k * 1.5
        y = gy - ry * math.sqrt(max(0.0, 1 - ((x - 128) / float(reach)) ** 2)) * (0.2 + r1 * 0.9) + 3
        h = (10 + r2 * 10) * (0.75 + 0.9 * e) * (0.8 + 0.12 * k)
        if i % 3 == 0:
            # a dead thorn sprig
            lean = (x - 128) * 0.12
            d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x, y, x + lean * 0.3, y - h * 0.6, x + lean, y - h * 1.15)
            out += LN(d, INK, 5.5) + LN(d, DEADTHORN, 3)
            out += barb(x + lean * 0.2, y - h * 0.45, 55 if lean >= 0 else -55, 6, DEADTHORN, 1.8)
            out += barb(x + lean * 0.5, y - h * 0.8, -50 if lean >= 0 else 50, 5, DEADTHORN, 1.6)
            out += P("M %.1f %.1f l -3 2.5 l 6 0 Z" % (x + lean, y - h * 1.15), RIME, 1.6)
        else:
            # a rime crystal, leaning outward
            w = 3.5 + r2 * 3
            ang = (x - 128) * 0.22
            body = P("M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - w, y, x - w * 0.3, y - h * 0.8, x, y - h, x + w * 0.7, y), RIME if i % 2 else FOG_LT, 2.2)
            body += LN("M %.1f %.1f L %.1f %.1f" % (x - w * 0.2, y - 1, x - w * 0.15, y - h * 0.75), "#ffffff", 1.4)
            out += '<g transform="rotate(%.1f %.1f %.1f)">%s</g>' % (ang, x, y, body)
    return s + out

SET = {
    "key": "rfd", "name": "Razorfen Downs", "zone": "rfd", "lua": "RazorfenDowns", "file": "razorfen_downs",
    "about": "Razorfen Downs set: the withered kraul taken by the Scourge: bleached bone, dead thorns and Amnennar's rime, with a grave fog that rolls along the ground. The whole set comes from finishing Razorfen Downs.",
    "preview_fur": "fur_ginger",
    "pieces": [
        {"id": "set_rfd_crown", "slot": "head", "kind": "head", "art": "rfd_crown", "name": "Amnennar's Rimebone Crown", "rarity": 5,
         "icon": "INV_Helmet_62", "boss": "Amnennar the Coldbringer", "word": "crown",
         "svg": crown(), "layers": {"rime": crown_rime(), "gem": crown_gem()},
         "anim": [
             {"kind": "pulse", "key": K("rfd_crown", "rime"), "a": [0.3, 1.0], "speed": 0.7, "color": RIMEC, "blend": "ADD"},
             {"kind": "pulse", "key": K("rfd_crown", "gem"), "a": [0.3, 1.0], "speed": 2, "color": ICEC, "blend": "ADD"},
             {"kind": "particles", "sprite": FOG_SPRITE, "n": 3, "box": [180, 40, 332, 90], "vx": [-40, 40], "vy": [-6, 4], "life": [1.6, 2.4],
              "size": [30, 40], "grow": 0.8, "color": FOGC, "alpha": 0.5, "blend": "BLEND", "at": "front"},
         ]},
        {"id": "set_rfd_shoulders", "slot": "shoulder", "kind": "shoulder", "art": "rfd_shoulders", "name": "Tuten'kash's Web-Frost Spaulders", "rarity": 4,
         "icon": "INV_Misc_MonsterSpiderCarapace_01", "boss": "Tuten'kash", "word": "shoulders",
         "svg": pauldron(), "layers": {"rime": pauldron_rime()},
         "anim": [
             {"kind": "pulse", "key": K("rfd_shoulders", "rime"), "a": [0.2, 0.9], "speed": 0.9, "color": RIMEC, "blend": "ADD"},
             {"kind": "glint", "sprite": "t_sparkle", "n": 2, "spots": [[70, 236, 160, 300], [352, 236, 442, 300]], "size": [14, 20],
              "gap": [0.5, 1.4], "color": [0.85, 0.95, 1.0], "at": "front"},
         ]},
        {"id": "set_rfd_chest", "slot": "chest", "kind": "chest", "art": "rfd_chest", "name": "Glutton's Stitched Hide Vest", "rarity": 4,
         "icon": "INV_Chest_Leather_01", "boss": "Glutton", "word": "vest",
         "svg": vest(), "layers": {"stitches": vest_stitches(), "rime": vest_rime()},
         "anim": [
             {"kind": "pulse", "key": K("rfd_chest", "stitches"), "a": [0.15, 0.8], "speed": 1.4, "color": [0.61, 0.55, 1.0], "blend": "ADD"},
             {"kind": "pulse", "key": K("rfd_chest", "rime"), "a": [0.2, 0.8], "speed": 0.7, "phase": 1.5, "color": RIMEC, "blend": "ADD"},
         ]},
        {"id": "set_rfd_cape", "slot": "back", "kind": "back", "art": "rfd_cape", "name": "Falther'ess' Banshee Shroud", "rarity": 4,
         "icon": "INV_Misc_Cape_03", "boss": "Lady Falther'ess", "word": "shroud",
         "svg": shroud(), "layers": frames(3, hem, "hem"),
         "anim": [
             {"kind": "flip", "keys": [K("rfd_cape", "hem%d" % i) for i in range(1, 4)], "fps": 4},
             {"kind": "particles", "sprite": FOG_SPRITE, "n": 3, "box": [20, 380, 100, 430], "vx": [-45, -20], "vy": [-6, 6], "life": [2.0, 3.0],
              "size": [40, 54], "grow": 0.9, "color": FOGC, "alpha": 0.5, "blend": "BLEND", "at": "behind"},
             {"kind": "particles", "sprite": FOG_SPRITE, "n": 3, "box": [412, 380, 492, 430], "vx": [20, 45], "vy": [-6, 6], "life": [2.0, 3.0],
              "size": [40, 54], "grow": 0.9, "color": FOGC, "alpha": 0.5, "blend": "BLEND", "at": "behind"},
         ]},
        {"id": "set_rfd_staff", "slot": "main", "kind": "weapon", "art": "rfd_staff", "name": "Mordresh's Gazing Skull Staff", "rarity": 5,
         "icon": "INV_Staff_18", "boss": "Mordresh Fire Eye", "word": "staff",
         "svg": staff(), "layers": {"fire_eye": staff_fire(), "ice_eye": staff_ice()},
         "anim": [
             {"kind": "pulse", "key": K("rfd_staff", "fire_eye"), "a": [0.4, 1.0], "speed": 4, "flicker": True, "color": [1.0, 0.54, 0.23], "blend": "ADD"},
             {"kind": "pulse", "key": K("rfd_staff", "ice_eye"), "a": [0.3, 0.9], "speed": 1, "color": ICEC, "blend": "ADD"},
             {"kind": "particles", "sprite": FOG_SPRITE, "n": 2, "box": [378, 110, 432, 160], "vx": [-30, 30], "vy": [-6, 4], "life": [1.6, 2.4],
              "size": [24, 34], "grow": 0.8, "color": FOGC, "alpha": 0.45, "blend": "BLEND"},
         ]},
        {"id": "set_rfd_aura", "slot": "effect", "kind": "effect", "art": "fx_rfd_gravefrost", "name": "Ragglesnout's Grave Frost", "rarity": 4,
         "icon": "Spell_Frost_FrostArmor02", "boss": "Ragglesnout", "word": "aura", "glow": (0.72, 0.85, 1.0),
         "fx": {"layer": "back", "anim": "float"},
         "layers": dict(frames(3, gravefrost, "rime"), fog=FOGBLUR + fog_bank()),
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [0.55, 0.7, 1.0], "a": [0.15, 0.4], "speed": 0.9, "blend": "ADD", "at": "behind"},
             {"kind": "flip", "keys": [K("fx_rfd_gravefrost", "rime%d" % i) for i in range(1, 4)], "fps": 1.5, "at": "behind"},
             {"kind": "particles", "sprite": FOG_SPRITE, "n": 8, "box": [0, 425, 512, 490], "vx": [-50, 50], "vy": [-4, 4], "life": [3.0, 4.5],
              "size": [70, 100], "grow": 0.6, "color": FOGC, "alpha": 0.5, "blend": "BLEND", "at": "front"},
             {"kind": "particles", "sprite": FOG_SPRITE, "n": 6, "box": [0, 300, 512, 440], "vx": [-35, 35], "vy": [-6, 2], "life": [3.0, 4.5],
              "size": [80, 100], "grow": 0.6, "color": [0.75, 0.8, 1.0], "alpha": 0.4, "blend": "BLEND", "at": "behind"},
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
