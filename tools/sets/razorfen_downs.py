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
FOGC = [0.93, 0.96, 0.98]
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
    """a white crust on a spike's tip: it hugs the spike (no wider than the spike where it starts), with a
    rounded top, a lumpy lower edge and one or two short drips down the sides"""
    pts, pt, L = spike_pts(bx, by, ang, L, W)
    t0 = L * (1 - frac)
    w0 = W * 0.2 + 0.8
    s = ""
    if drip:
        # a short rounded drip down the right side, and one down the left on the long spikes
        s += P("M %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Z" % (
            pt(t0 + 1, w0 * 1.02) + pt(t0 - 5, w0 * 1.05) + pt(t0 - 9, w0 * 0.8) + pt(t0 - 5, w0 * 0.5) + pt(t0 + 1, w0 * 0.45)), col, ink * 0.8)
        if L > 50:
            s += P("M %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Z" % (
                pt(t0 + 1, -w0 * 1.02) + pt(t0 - 3, -w0 * 1.05) + pt(t0 - 6, -w0 * 0.82) + pt(t0 - 3, -w0 * 0.55) + pt(t0 + 1, -w0 * 0.5)), col, ink * 0.8)
    m = t0 + (L - t0) * 0.88
    d = ("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
        pt(t0, -w0) + pt(m, -w0 * 0.7) + pt(L + 1.2, 0) + pt(m, w0 * 0.7) + pt(t0, w0)
        + pt(t0 - 3.5, w0 * 0.7) + pt(t0 - 0.5, w0 * 0.2) + pt(t0 - 4, -w0 * 0.25) + pt(t0 - 0.5, -w0 * 0.55) + pt(t0 - 2.5, -w0 * 0.9) + pt(t0, -w0)))
    s += P(d, col, ink)
    return s

def rime_glow_cap(bx, by, ang, L, W, frac=0.27):
    """the rime layer's version of a cap: a soft halo plus a crisp white crust"""
    pts, pt, L = spike_pts(bx, by, ang, L, W)
    tip = pt(L * (1 - frac * 0.45), 0)
    return blur('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#ffffff" opacity=".45"/>' % (tip[0], tip[1], W * 0.28 + 2)) + rime_cap(bx, by, ang, L, W, frac, "#ffffff", 0, drip=False)

def thorn_branch(d, w=5, col=DEADTHORN):
    hi = "#b3aaa0" if col == DEADTHORN_LT else DEADTHORN_LT
    return LN(d, INK, w + 4) + LN(d, col, w) + LN(d, hi, max(1.2, w * 0.3))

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
    """the grave fog: one wide, soft, flat bank of mist (white, tinted in game) filling its box, with a
    flat lower edge, so a row of them reads as one band rolling sideways along the ground"""
    d = ('<defs><radialGradient id="fogg" cx="0.5" cy="0.5" r="0.5">'
         '<stop offset="0" stop-color="#fff" stop-opacity="1"/><stop offset="0.45" stop-color="#fff" stop-opacity=".92"/>'
         '<stop offset="0.75" stop-color="#fff" stop-opacity=".5"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
         '<linearGradient id="fogm" gradientUnits="userSpaceOnUse" x1="0" y1="-32" x2="0" y2="32">'
         '<stop offset="0" stop-color="#fff"/><stop offset="0.6" stop-color="#fff"/><stop offset="0.74" stop-color="#000"/></linearGradient>'
         '<mask id="fogmask" maskUnits="userSpaceOnUse" x="-32" y="-32" width="64" height="64">'
         '<rect x="-32" y="-32" width="64" height="64" fill="url(#fogm)"/></mask></defs>')
    body = ('<g mask="url(#fogmask)"><ellipse cx="0" cy="2" rx="31" ry="17" fill="url(#fogg)"/>'
            '<ellipse cx="-5" cy="-2" rx="18" ry="11" fill="url(#fogg)" opacity=".6"/></g>')
    return sprite(d + body)
FOG_SPRITE = "k_fx_rfd_gravefrost_fog"

# ---------------------------------------------------------------- crown (head space)
# bone spikes standing on the band: (x, y, lean, length, width); the two outer ones are boar tusks (TUSK)
CROWN = [(88, 70, -20, 58, 20), (168, 70, 20, 58, 20), (108, 66, -8, 46, 18), (148, 66, 8, 46, 18), (128, 64, 0, 70, 24)]
# dead thorn spikes between them (grey, crooked); the THORNS_FRONT ones stand in front of the bone
THORNS = [(78, 74, -30, 34, 10), (178, 74, 30, 34, 10), (118, 64, -5, 30, 8), (138, 64, 5, 30, 8)]
THORNS_FRONT = [(99, 70, -15, 36, 10), (157, 70, 15, 36, 10)]
# the left tusk (mirrored for the right): outer edge base -> tip, inner edge tip -> base, both quadratic
TUSK_OUT = ((54, 92), (22, 72), (40, 34))
TUSK_IN = ((40, 34), (46, 64), (76, 80))
BAND_TOP = "M 56 80 Q 128 56 200 80"
BAND = "M 56 80 Q 128 56 200 80 L 204 100 Q 128 76 52 100 Z"
GEM_C = (128, 86)

def tusk_cap_d(frac=0.24):
    """the rime crust on the tusk's tip: the top frac of both edges, closed by a lumpy lower edge"""
    o = qpts(*TUSK_OUT, n=24)
    i = qpts(*TUSK_IN, n=24)
    k = int(round(24 * (1 - frac)))
    top = o[k:] + i[1:24 - k + 1]
    a, b = top[0], top[-1]
    mx, my = (a[0] + b[0]) / 2.0 + 1.5, (a[1] + b[1]) / 2.0 + 2.5
    d = "M " + " L ".join("%.1f %.1f" % p for p in top)
    d += " Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (b[0] - 0.5, b[1] + 4, mx, my, a[0] + 2.5, a[1] + 3.5, a[0], a[1])
    return d, a

def tusk():
    """a curved, yellowed boar tusk rising off the band's end, with a plum binding and a rime tip"""
    d = "M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (TUSK_OUT[0] + TUSK_OUT[1] + TUSK_OUT[2] + TUSK_IN[1] + TUSK_IN[2])
    s = P(d, "#efe5c8", 4.5)
    # the shaded inner curve and growth ridges
    s += P("M 40 34 Q 46 64 76 80 Q 60 78 50 64 Q 44 52 40 34 Z", BONE_SH, 0)
    for u in (0.3, 0.45):
        a = qpts(*TUSK_OUT, n=20)[int(u * 20)]
        b = qpts(*TUSK_IN, n=20)[20 - int(u * 20)]
        s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (a[0], a[1], (a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0 + 3, b[0], b[1]), BONE_SH, 1.8)
    # a plum cord binding it to the band
    a = qpts(*TUSK_OUT, n=20)[3]; b = qpts(*TUSK_IN, n=20)[17]
    s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (a[0] - 1, a[1], (a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0 + 4, b[0] + 1, b[1]), INK, 8.5)
    s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (a[0] - 1, a[1], (a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0 + 4, b[0] + 1, b[1]), PLUM_LT, 4.5)
    s += P(d, "none", 4.5)
    cap, a = tusk_cap_d()
    s += P("M %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Z" % (a[0] + 1, a[1] - 1, a[0] - 1, a[1] + 5, a[0] + 0.5, a[1] + 9, a[0] + 3, a[1] + 5, a[0] + 4, a[1]), RIME, 2)
    s += P(cap, RIME, 2.5)
    return s

def thorn_spike(c):
    return bone_spike(*c, jag=0.3, ink=3.5, fill=DEADTHORN_LT, shade=DEADTHORN)

def crown():
    s = ""
    for c in THORNS: s += thorn_spike(c)
    for c in THORNS: s += rime_cap(*c, frac=0.24, ink=2, drip=False)
    s += tusk() + mirror(tusk(), 128)
    for c in CROWN: s += bone_spike(*c)
    for c in CROWN: s += rime_cap(*c)
    for c in THORNS_FRONT: s += thorn_spike(c) + rime_cap(*c, frac=0.24, ink=2, drip=False)
    # the plum cloth band, wrapped round and stitched
    s += P(BAND, PLUM, 5)
    s += LN("M 60 88 Q 128 66 196 88", PLUM_LT, 3)
    for x in (70, 90, 166, 186):
        y = 80 - (1 - ((x - 128) / 72.0) ** 2) * 12 + 9
        s += LN("M %d %.1f L %d %.1f" % (x - 4, y - 4, x + 4, y + 4), BONE_SH, 2) + LN("M %d %.1f L %d %.1f" % (x + 4, y - 4, x - 4, y + 4), BONE_SH, 2)
    # dead thorn branches woven along the band, with barbs (pale grey, so they stand out on the plum)
    br = "M 50 92 Q 70 70 92 86 Q 110 98 128 78 Q 146 98 164 86 Q 186 70 206 92"
    s += thorn_branch(br, 4.5, DEADTHORN_LT)
    for x, y, a in ((60, 82, -40), (80, 78, 10), (100, 92, 160), (114, 86, -20), (142, 86, 20), (156, 92, 200), (176, 78, -10), (196, 82, 40)):
        s += barb(x, y, a, 8, DEADTHORN_LT, 2.4)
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
    s = "".join(rime_glow_cap(*c) for c in CROWN) + "".join(rime_glow_cap(*c, frac=0.25) for c in THORNS + THORNS_FRONT)
    cap, a = tusk_cap_d()
    t = blur('<circle cx="%.1f" cy="%.1f" r="7" fill="#ffffff" opacity=".45"/>' % TUSK_OUT[2]) + P(cap, "#ffffff", 0)
    s += t + mirror(t, 128)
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
    s = blur('<path d="%s" fill="#ffffff" opacity=".35"/>' % r) + P(r, "#ffffff", 0)
    web, beads = web_strands(cx, cy, "#ffffff", 1.6, 1)
    s += web + "".join(CI(x, y, 2.6, "#ffffff", 0) for x, y in beads)
    return BOTH(s)

# ---------------------------------------------------------------- stitched hide vest (body space)
# darker, mottled boar hides, so the vest stands off the cream belly
PATCHES = [("M 40 100 L 112 112 L 104 158 L 40 150 Z", "#8f7f66"),
           ("M 112 112 L 150 110 L 156 150 L 104 158 Z", "#a3916f"),
           ("M 150 110 L 220 100 L 220 160 L 156 150 Z", "#7a6a55"),
           ("M 40 150 L 104 158 L 98 230 L 40 230 Z", "#9a886a"),
           ("M 104 158 L 156 150 L 160 230 L 98 230 Z", "#85745c"),
           ("M 156 150 L 220 160 L 220 230 L 160 230 Z", "#a3916f")]
MOTTLE = [(72, 132, 9, 5, "#7a6a55"), (130, 128, 7, 4, "#8f7f66"), (188, 138, 8, 5, "#665845"), (64, 192, 8, 6, "#85745c"),
          (128, 196, 9, 5, "#a3916f"), (192, 196, 7, 5, "#8f7f66"), (88, 216, 6, 4, "#7a6a55"), (170, 172, 6, 4, "#9a886a")]
SEAMS = ["M 108 112 L 101 158 L 96 214", "M 152 110 L 157 150 L 162 214", "M 60 152 L 101 158 L 157 150 L 196 156"]
# the vest's open front edges and the rime down its outer sides and over the shoulder seams
COLLAR = "M 70 110 Q 128 134 186 110 L 190 122 Q 128 148 66 122 Z"
# patchy crusts along the left edge (mirrored for the right), each with a lumpy inner edge
SIDE_RIME = ["M 72 122 Q 66 132 63 142 Q 68 141 70 137 Q 72 140 75 136 Q 74 131 78 128 Q 75 124 79 121 Z",
             "M 60 152 Q 58 162 58 174 Q 62 172 64 168 Q 67 170 68 165 Q 65 161 68 157 Q 64 155 66 150 Z",
             "M 58 186 Q 58 194 59 200 Q 63 199 64 195 Q 67 196 67 191 Q 64 189 66 185 Z"]
SHOULDER_RIME = "M 74 112 Q 84 108 96 114 Q 92 120 86 118 Q 82 124 78 120 Q 74 124 72 118 Z"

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

def thread(d, n):
    """thick plum thread: inked x-stitches"""
    return stitches_on(d, n, INK, 5.6, 3) + stitches_on(d, n, "#5c4071", 2.8, 3)

def needle(x, y, ang, L=26):
    a = math.radians(ang)
    tx, ty = x + math.sin(a) * L, y - math.cos(a) * L
    s = LN("M %.1f %.1f L %.1f %.1f" % (x, y, tx, ty), INK, 6.5) + LN("M %.1f %.1f L %.1f %.1f" % (x, y, tx, ty), BONE_LT, 3)
    s += CI(tx, ty, 3.6, BONE, 2.2) + CI(tx, ty, 1.2, INK, 0)
    return s

RIB_C = (128, 140)
def ribcage(col=BONE_LT, ink=3):
    """the clasp at the collar: a small bone spine with two rib bars each side, over the closure"""
    cx, cy = RIB_C
    s = ""
    for dy, w in ((-4, 9), (3, 10)):
        for sx in (-1, 1):
            d = "M %d %d Q %d %d %d %d" % (cx + sx * 2, cy + dy, cx + sx * (w + 2), cy + dy - 2, cx + sx * w, cy + dy + 5)
            s += LN(d, INK, 6) + LN(d, col, 3)
    s += RC(cx - 3, cy - 9, 6, 19, col, 3, ink)
    for y in (-3, 4): s += LN("M %d %d L %d %d" % (cx - 2, cy + y, cx + 2, cy + y), BONE_SH, 1.4)
    return s

def vest():
    clip = '<defs><clipPath id="rfdbody"><path d="%s"/></clipPath></defs>' % BODY_OUT
    s = clip + P(BODY_OUT, PLUM, 5)
    inner = ""
    for d, c in PATCHES: inner += P(d, c, 0)
    for x, y, rx, ry, c in MOTTLE: inner += EL(x, y, rx, ry, c, 0)
    # bristle tufts and scars on the hides
    for x, y in ((70, 128), (182, 126), (66, 178), (190, 182), (124, 132), (146, 190), (112, 206), (84, 150)):
        inner += LN("M %d %d l 4 -6 M %d %d l 6 -4 M %d %d l 2 -7" % (x, y, x + 6, y + 2, x - 6, y + 2), DEADTHORN_DK, 2.5)
    inner += LN("M 178 190 Q 186 196 194 192", "#5e5040", 2) + LN("M 64 196 Q 72 190 80 196", "#5e5040", 2)
    for d in SEAMS: inner += LN(d, INK, 3)
    inner += thread(SEAMS[0], 4) + thread(SEAMS[1], 4) + thread(SEAMS[2], 6)
    # a plum edge all round (the cloth the hides are sewn onto) and a plum collar
    inner += LN(BODY_OUT, PLUM, 16)
    inner += '<g transform="translate(128 165) scale(.93) translate(-128 -165)">%s</g>' % LN(BODY_OUT, PLUM_LT, 2.5, 0.9)
    inner += P(COLLAR, PLUM, 4) + LN("M 72 116 Q 128 140 184 116", PLUM_LT, 2.5)
    # rime down the outer sides and over the shoulder seams
    for part in SIDE_RIME + [SHOULDER_RIME]: inner += P(part, RIME, 2.2) + mirror(P(part, RIME, 2.2), 128)
    s += '<g clip-path="url(#rfdbody)">%s</g>' % inner
    s += needle(80, 172, 35) + needle(176, 150, -40, 22)
    s += ribcage()
    # frost on the clasp
    cx, cy = RIB_C
    s += P("M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx - 5, cy - 9, cx - 4, cy - 14, cx, cy - 14, cx + 4, cy - 14, cx + 5, cy - 9, cx, cy - 7, cx - 5, cy - 9), RIME, 2)
    s += P(BODY_OUT, "none", 5)
    return s

def vest_stitches():
    s = ""
    for d, n in ((SEAMS[0], 4), (SEAMS[1], 4), (SEAMS[2], 6)):
        s += blur('<g opacity=".5">%s</g>' % stitches_on(d, n, "#ffffff", 4, 3)) + stitches_on(d, n, "#ffffff", 2.2, 3)
    return '<defs><clipPath id="rfdbody2"><path d="%s"/></clipPath></defs><g clip-path="url(#rfdbody2)">%s</g>' % (BODY_OUT, s)

def vest_rime():
    s = "".join(P(part, "#ffffff", 0) for part in SIDE_RIME + [SHOULDER_RIME])
    s = blur('<g opacity=".4">%s</g>' % s) + s
    s += mirror(s, 128)
    return '<defs><clipPath id="rfdbody3"><path d="%s"/></clipPath></defs><g clip-path="url(#rfdbody3)">%s</g>' % (BODY_OUT, s)

# ---------------------------------------------------------------- banshee shroud (side drapes)
# a wide plum lining (only a thin band of the sheer fog-white outer cloth shows outside it)
LINING = ("M 76 113 Q 37 152 37 195 Q 46 207 60 204 Q 60 168 93 123 Z",
          "M 180 113 Q 219 152 219 195 Q 210 207 196 204 Q 196 168 163 123 Z")

def shroud():
    s = "".join(P(p, FOG, 5, ' fill-opacity="0.92"') for p in DRAPE_OUT) + "".join(P(p, PLUM, 3) for p in LINING)
    for side in DRAPE_EDGE:
        pts = qpts(*side, n=8)
        sg = 1 if pts[0][0] < 128 else -1
        # a soft highlight on the sheer outer band, and folds in the plum lining
        d = "M " + " L ".join("%.1f %.1f" % (x + sg * 3, y) for x, y in pts[2:])
        s += LN(d, FOG_LT, 2.2)
        d2 = "M " + " L ".join("%.1f %.1f" % (x + sg * 14, y + 2) for x, y in pts[2:7])
        s += LN(d2, PLUM_LT, 2.5)
        d3 = "M " + " L ".join("%.1f %.1f" % (x + sg * 20, y + 6) for x, y in pts[3:7])
        s += LN(d3, PLUM_DK, 2.2)
        # a rime crust on the fold at mid-drape, straddling the outer band and the lining, with two drips
        ep = qpts(*side, n=40)[18:32]
        outer = [(x - sg * 1.5, y) for x, y in ep]
        inner = [(x + sg * (13 + 3 * math.sin(j * 1.7)), y + 1) for j, (x, y) in enumerate(ep)][::-1]
        c = "M " + " L ".join("%.1f %.1f" % p for p in outer) + " L %.1f %.1f" % inner[0]
        for j in range(0, len(inner) - 1, 2):
            a0 = inner[j]; a1 = inner[min(j + 2, len(inner) - 1)]
            c += " Q %.1f %.1f %.1f %.1f" % (a0[0] + sg * 3, (a0[1] + a1[1]) / 2.0, a1[0], a1[1])
        c += " Z"
        s += P(c, RIME, 2.5)
        bx, by = ep[-1]
        s += icicle(bx + sg * 4, by - 1, 8, 4.5, RIME, 2) + icicle(bx + sg * 10, by - 3, 6, 4, RIME, 2)
    return s

def hem(k):
    """the torn hem: frayed grey strips of uneven length hanging from the bottom of each drape, rippling (k = frame)"""
    rnd = random.Random(70)
    s = ""
    for sg, x0, x1 in ((1, 33, 62), (-1, 223, 194)):
        n = 4
        for i in range(n):
            u = (i + 0.5) / n
            x = x0 + (x1 - x0) * u
            y = 198 + 10 * u
            L = 20 + (1 - u) * 10 + (rnd.random() * 2 - 1) * 10
            sway = math.sin(k * 2.1 + i * 1.9) * 4.5
            w = 5.5 - u * 1.2 + rnd.random() * 1.5
            tx, ty = x + sway - sg * 5, min(y + L, 238)
            mx, my = x + sway * 0.4 - sg * 2, (y + ty) / 2
            # a strip with a ragged, unevenly torn end
            j1, j2 = rnd.random() * 4, rnd.random() * 5
            d = ("M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
                x - w, y - 8, mx - w * 0.9, my, tx - w * 0.8, ty - 4 - j1, tx - w * 0.5, ty, tx - w * 0.1, ty - 5, tx + w * 0.3, ty + 1 - j2 * 0.4,
                tx + w * 0.8, ty - 3 - j2, mx + w * 0.9, my - 2, x + w, y - 8))
            s += P(d, FOG_SH if i % 2 else "#8e9cab", 1.8)
            s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x + sg * 1.5, y - 2, mx, my, tx - sg * 1, ty - 7), "#7b8898", 1.2)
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
    # the skull sits up and out from the staff's top: a short thorn stalk bridges the gap
    s += thorn_branch("M 0 -112 Q 4 -122 10 -126", 4)
    for y in (-8, -62): s += RC(-9, y - 4, 18, 8, PLUM, 2, 3) + LN("M -7 %d L 7 %d" % (y, y), PLUM_LT, 1.6)
    # a dead thorn cage holding the skull (the skull and cage are drawn 1.3x around its centre)
    s += SKULL_TF % skull()
    return RHAND(s)

SKULL_TF = '<g transform="translate(10 -10) translate(0 -150) scale(1.05) translate(0 150)">%s</g>'
# Mordresh's eye: a small teardrop flame licking up out of the left socket
def eye_flame(x, y, k=1.0):
    return ("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
        x + 1 * k, y - 18 * k, x + 1 * k, y - 11 * k, x + 5 * k, y - 5 * k, x + 7.5 * k, y + 1 * k, x + 2 * k, y + 4 * k,
        x - 3.5 * k, y + 5.5 * k, x - 6.5 * k, y + 1 * k, x - 7 * k, y - 4 * k, x - 3 * k, y - 8 * k, x - 1 * k, y - 11 * k, x + 1 * k, y - 18 * k))

def frost_crust(ex, ey):
    """the frost crusted over the upper part of the right socket, with a jagged lower edge"""
    return ("M %d %d Q %d %d %d %d Q %d %d %d %d L %d %d L %d %d L %d %d L %d %d L %d %d L %d %d L %d %d Z" % (
        ex - 8.5, ey, ex - 9, ey - 8.5, ex, ey - 8.5, ex + 9, ey - 8.5, ex + 8.5, ey, ex + 6, ey - 1, ex + 3, ey + 2, ex + 1, ey - 2,
        ex - 1, ey + 1, ex - 3, ey - 1, ex - 5, ey + 2, ex - 7, ey - 2))

def skull():
    s = ""
    # the dead thorn cage: two branches climbing from the staff round both sides of the skull, ending open
    # above the brow in three crooked prongs
    cage = ["M -4 -116 Q -29 -122 -29 -150 Q -29 -176 -16 -188 Q -20 -194 -23 -201",
            "M 4 -116 Q 29 -122 29 -150 Q 29 -176 16 -188 Q 21 -195 18 -202",
            "M -16 -188 Q -8 -191 -6 -196 Q -4 -200 1 -201"]
    for d in cage: s += thorn_branch(d, 3.5)
    for x, y, a in ((-31, -140, -95), (-30, -162, -70), (30, -141, 150), (29, -162, 35), (-24, -124, -130), (24, -124, 130), (-20, -194, -60), (19, -195, 40)):
        s += barb(x, y, a, 7)
    # the quilboar skull: broad brow, long snout, tusks curving up
    head = ("M -24 -170 Q -26 -184 0 -186 Q 26 -184 24 -170 Q 26 -156 18 -146 Q 14 -132 12 -124 "
            "Q 0 -118 -12 -124 Q -14 -132 -18 -146 Q -26 -156 -24 -170 Z")
    s += P(head, BONE, 4.5)
    # shading only on the outer right cheek and under the brow
    s += P("M 16 -180 Q 27 -170 21 -152 Q 17 -140 12 -126 Q 13 -140 15 -150 Q 20 -165 16 -180 Z", BONE_SH, 0)
    s += P("M -20 -167 Q -9 -171 0 -167 Q 9 -171 20 -167 Q 9 -168 0 -165 Q -9 -168 -20 -167 Z", BONE_SH, 0)
    s += P(head, "none", 4.5)
    # brow ridge cracks
    s += LN("M -6 -182 L -3 -176 L -6 -172", BONE_SH, 1.6)
    # sockets
    for (ex, ey) in (EYE_F, EYE_I):
        s += EL(ex, ey, 8, 7, DEADTHORN_DK, 3)
    # the fire eye: a flame licking up out of the left socket
    ex, ey = EYE_F
    s += P(eye_flame(ex, ey), EMBER, 2) + P(eye_flame(ex + 0.3, ey + 1.5, 0.55), EMBER_LT, 0)
    # the right socket crusted over with frost: a jagged white crust over the dark hollow, two icicles
    ex, ey = EYE_I
    s += P(frost_crust(ex, ey), RIME, 2)
    s += icicle(ex + 3, ey + 1, 4.5, 3, RIME, 1.4) + icicle(ex - 3, ey + 1.5, 3.5, 2.6, RIME, 1.2)
    s += LN("M %d %d L %d %d M %d %d L %d %d" % (ex - 4, ey - 6, ex - 2, ey - 4, ex + 2, ey - 6, ex + 4, ey - 3), "#ffffff", 1.2)
    # snout and nostrils
    s += EL(0, -128, 10, 6, BONE_SH, 3) + EL(-3.5, -128, 2, 2.6, DEADTHORN_DK, 0) + EL(3.5, -128, 2, 2.6, DEADTHORN_DK, 0)
    # tusks curving up from the snout, rime on their tips
    tusk = "M -10 -132 Q -26 -134 -30 -152 Q -22 -144 -12 -140 Z"
    s += P(tusk, BONE_LT, 3) + mirror(P(tusk, BONE_LT, 3), 0)
    s += P("M -27 -146 L -30 -152 L -24 -148 Z", RIME, 2) + mirror(P("M -27 -146 L -30 -152 L -24 -148 Z", RIME, 2), 0)
    # the two thorn ends gripping the snout
    for sx in (-1, 1):
        d = "M %d -124 Q %d -134 %d -140" % (sx * 26, sx * 16, sx * 12)
        s += thorn_branch(d, 2.8)
    # rime on the brow and the prong tips
    s += P("M -16 -184 Q 0 -192 16 -184 Q 8 -182 0 -184 Q -8 -182 -16 -184 Z", RIME, 2)
    for x, y in ((-23, -201), (18, -202), (1, -201)):
        s += CI(x, y, 2.6, RIME, 1.6)
    return s

def staff_fire():
    x, y = EYE_F
    g = blur(P(eye_flame(x, y - 1, 1.5), EMBER, 0)) + P(eye_flame(x, y), EMBER, 0) + P(eye_flame(x + 0.3, y + 1.5, 0.6), EMBER_LT, 0)
    return RHAND(SKULL_TF % g)

def staff_ice():
    x, y = EYE_I
    # a cold gleam on the frost crust only, so the socket stays dark underneath
    return RHAND(SKULL_TF % (blur('<g opacity=".6">%s</g>' % P(frost_crust(x, y - 1), "#ffffff", 0)) + P(frost_crust(x, y), "#ffffff", 0)))

# ---------------------------------------------------------------- aura: grave frost (body space)
def gravefrost(k):
    """a flat floor of frost under the paws: rime patches, dead thorn sprigs lying on the ground and low
    crystals. Every frame has the same footprint; only which crystals stand, their height and the
    glints change, so playing the frames 1-2-3-2 shimmers instead of growing and snapping back"""
    rnd = random.Random(19)
    reach, gy = 104, 222
    s = blur('<ellipse cx="128" cy="%d" rx="%d" ry="9" fill="%s" opacity=".75"/>' % (gy, reach + 6, RIME))
    s += '<ellipse cx="128" cy="%d" rx="%d" ry="7" fill="%s" stroke="%s" stroke-width="2.5"/>' % (gy, reach, RIME, INK)
    s += '<ellipse cx="128" cy="%d" rx="%d" ry="3.5" fill="%s"/>' % (gy + 1, reach * 0.8, "#ffffff")
    # rime patches: lumpy flat crusts spilling past the ring's edge (the same in every frame)
    for x0, w in ((34, 22), (74, 18), (182, 18), (222, 22)):
        d = "M %.1f %.1f" % (x0 - w / 2.0, gy + 1)
        for j in range(4):
            xa = x0 - w / 2.0 + w * (j + 0.5) / 4.0; xb = x0 - w / 2.0 + w * (j + 1) / 4.0
            d += " Q %.1f %.1f %.1f %.1f" % (xa, gy - 4 - (j % 2) * 1.5, xb, gy + 1)
        d += " Q %.1f %.1f %.1f %.1f Z" % (x0, gy + 6, x0 - w / 2.0, gy + 1)
        s += P(d, "#ffffff", 0)
    # dead thorn sprigs lying along the ground, frosted (the same in every frame)
    for x, dirn, L in ((28, 1, 26), (228, -1, 26)):
        y = gy + 2
        tx = x + dirn * L
        d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x, y, (x + tx) / 2.0, y - 5, tx, y - 2)
        s += LN(d, INK, 5) + LN(d, DEADTHORN_LT, 2.8)
        s += barb(x + dirn * L * 0.35, y - 3.5, dirn * 35, 6, DEADTHORN_LT, 1.8)
        s += barb(x + dirn * L * 0.7, y - 3.5, -dirn * 30, 5, DEADTHORN_LT, 1.6)
        s += P("M %.1f %.1f q %.1f -4 %.1f -1 Z" % (x + dirn * L * 0.45, y - 3, dirn * 5, dirn * 9), RIME, 1.4)
    # low rime crystals: at most 8 tall; each frame shows a different set at different heights
    out = ""
    for i in range(22):
        x = 128 + ((i + 0.5) / 22 - 0.5) * 2 * (reach - 8)
        r1, r2, r3 = rnd.random(), rnd.random(), rnd.random()
        if int(r3 * 3) == k: continue
        y = gy + 1 + r1 * 2
        h = 4 + 4 * (0.5 + 0.5 * math.sin(r2 * 6.28 + k * 2.1))
        w = 2.5 + r2 * 2
        lean = max(-8.0, min(8.0, (x - 128) * 0.08))
        x = max(10.0, min(246.0, x))
        out += '<path d="M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" fill="%s" stroke="%s" stroke-width="1.1" stroke-linejoin="round"/>' % (
            x - w, y, x + lean * 0.4, y - h, x + w, y, RIME if i % 2 else "#ffffff", ICE_DK)
    # glints that move from frame to frame
    for j in range(5):
        x = 30 + ((j * 47 + k * 61) % 196)
        y = gy - 2 + ((j + k) % 3)
        out += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x, y - 4.5, x + 1.3, y, x, y + 4.5, x - 1.3, y), "#ffffff", 0)
        out += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - 4.5, y, x, y - 1.3, x + 4.5, y, x, y + 1.3), "#ffffff", 0)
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
             {"kind": "pulse", "key": K("rfd_crown", "rime"), "a": [0.25, 0.75], "speed": 0.7, "color": RIMEC, "blend": "ADD"},
             {"kind": "pulse", "key": K("rfd_crown", "gem"), "a": [0.3, 1.0], "speed": 2, "color": ICEC, "blend": "ADD"},
             {"kind": "particles", "sprite": FOG_SPRITE, "n": 3, "box": [110, 60, 402, 110], "vx": [-40, 40], "vy": [-8, 2], "life": [1.8, 2.6],
              "size": [50, 70], "grow": 0.7, "color": FOGC, "alpha": 0.6, "blend": "BLEND", "at": "front"},
         ]},
        {"id": "set_rfd_shoulders", "slot": "shoulder", "kind": "shoulder", "art": "rfd_shoulders", "name": "Tuten'kash's Web-Frost Spaulders", "rarity": 4,
         "icon": "INV_Misc_MonsterSpiderCarapace_01", "boss": "Tuten'kash", "word": "shoulders",
         "svg": pauldron(), "layers": {"rime": pauldron_rime()},
         "anim": [
             {"kind": "pulse", "key": K("rfd_shoulders", "rime"), "a": [0.15, 0.65], "speed": 0.9, "color": RIMEC, "blend": "ADD"},
             {"kind": "glint", "sprite": "t_sparkle", "n": 2, "spots": [[70, 236, 160, 300], [352, 236, 442, 300]], "size": [14, 20],
              "gap": [0.5, 1.4], "color": [0.85, 0.95, 1.0], "at": "front"},
         ]},
        {"id": "set_rfd_chest", "slot": "chest", "kind": "chest", "art": "rfd_chest", "name": "Glutton's Stitched Hide Vest", "rarity": 4,
         "icon": "INV_Chest_Leather_01", "boss": "Glutton", "word": "vest",
         "svg": vest(), "layers": {"stitches": vest_stitches(), "rime": vest_rime()},
         "anim": [
             {"kind": "pulse", "key": K("rfd_chest", "stitches"), "a": [0.1, 0.55], "speed": 1.4, "color": [0.61, 0.55, 1.0], "blend": "ADD"},
             {"kind": "pulse", "key": K("rfd_chest", "rime"), "a": [0.2, 0.8], "speed": 0.7, "phase": 1.5, "color": RIMEC, "blend": "ADD"},
         ]},
        {"id": "set_rfd_cape", "slot": "back", "kind": "back", "art": "rfd_cape", "name": "Falther'ess' Banshee Shroud", "rarity": 4,
         "icon": "INV_Misc_Cape_03", "boss": "Lady Falther'ess", "word": "shroud",
         "svg": shroud(), "layers": frames(3, hem, "hem"),
         "anim": [
             {"kind": "flip", "keys": [K("rfd_cape", "hem%d" % i) for i in range(1, 4)], "fps": 4},
             {"kind": "particles", "sprite": FOG_SPRITE, "n": 3, "box": [20, 380, 100, 430], "vx": [-45, -20], "vy": [-6, 6], "life": [2.0, 3.0],
              "size": [70, 100], "grow": 0.6, "color": FOGC, "alpha": 0.65, "blend": "BLEND", "at": "behind"},
             {"kind": "particles", "sprite": FOG_SPRITE, "n": 3, "box": [412, 380, 492, 430], "vx": [20, 45], "vy": [-6, 6], "life": [2.0, 3.0],
              "size": [70, 100], "grow": 0.6, "color": FOGC, "alpha": 0.65, "blend": "BLEND", "at": "behind"},
         ]},
        {"id": "set_rfd_staff", "slot": "main", "kind": "weapon", "art": "rfd_staff", "name": "Mordresh's Gazing Skull Staff", "rarity": 5,
         "icon": "INV_Staff_18", "boss": "Mordresh Fire Eye", "word": "staff",
         "svg": staff(), "layers": {"fire_eye": staff_fire(), "ice_eye": staff_ice()},
         "anim": [
             {"kind": "pulse", "key": K("rfd_staff", "fire_eye"), "a": [0.4, 1.0], "speed": 4, "flicker": True, "color": [1.0, 0.54, 0.23], "blend": "ADD"},
             {"kind": "pulse", "key": K("rfd_staff", "ice_eye"), "a": [0.2, 0.7], "speed": 1, "color": RIMEC, "blend": "ADD"},
             {"kind": "particles", "sprite": FOG_SPRITE, "n": 2, "box": [320, 100, 400, 170], "vx": [-30, 30], "vy": [-8, 2], "life": [1.8, 2.6],
              "size": [40, 60], "grow": 0.7, "color": FOGC, "alpha": 0.6, "blend": "BLEND", "at": "behind"},
         ]},
        {"id": "set_rfd_aura", "slot": "effect", "kind": "effect", "art": "fx_rfd_gravefrost", "name": "Ragglesnout's Grave Frost", "rarity": 4,
         "icon": "Spell_Frost_FrostArmor02", "boss": "Ragglesnout", "word": "aura", "glow": (0.4, 0.38, 0.5),
         "fx": {"layer": "back", "anim": "float"},
         "layers": dict(frames(3, gravefrost, "rime"), fog=fog_bank()),
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [0.7, 0.66, 0.85], "a": [0.08, 0.22], "speed": 0.9, "blend": "ADD", "at": "behind"},
             {"kind": "flip", "keys": [K("fx_rfd_gravefrost", "rime%d" % i) for i in (1, 2, 3, 2)], "fps": 1.5, "at": "behind"},
             {"kind": "particles", "sprite": FOG_SPRITE, "n": 8, "box": [0, 430, 512, 480], "vx": [-45, 45], "vy": [-3, 3], "life": [3.0, 4.5],
              "size": [110, 160], "grow": 0.4, "color": FOGC, "alpha": 0.65, "blend": "BLEND", "at": "front"},
             {"kind": "particles", "sprite": FOG_SPRITE, "n": 6, "box": [10, 395, 502, 445], "vx": [-35, 35], "vy": [-4, 2], "life": [3.0, 4.5],
              "size": [130, 170], "grow": 0.4, "color": [0.84, 0.84, 0.93], "alpha": 0.55, "blend": "BLEND", "at": "behind"},
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
