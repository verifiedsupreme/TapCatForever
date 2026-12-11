"""Shaper's Terrace set (1.8.x): WoW: Forever's own dungeon, The Shaper's Terrace in Un'Goro Crater. A titan
keeper's dinosaur park, powered by the four Un'Goro power crystals: polished titan gold and bronze, jungle
green and tar black, with red, blue, yellow and green crystals that light up one after another. Nanaya's
crown with its four crystals in a row, Titanosaur back plates edged in gold, a direhorn frill around a
heart crystal, a vine drape threaded with green shards, a titan hammer shaped like a dinosaur hoof, and
crystal motes from Bolt's overloaded consoles circling up from a titan glyph ring. Given whole for
finishing The Shaper's Terrace in WoW.
  python3 tools/sets/shapers_terrace.py            -> Art/v/k_shapers_*.tga, Art/shapers_*.tga, Sets/ShapersTerrace.lua
  python3 tools/set_preview.py tools/sets/shapers_terrace.py <out>   -> animated preview
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: titan gold and bronze, Un'Goro jungle green, tar black, the four power crystals
GOLD, GOLD2, GOLDL = "#f4c542", "#c98f24", "#fff0a8"
BRZ, BRZ2, BRZL = "#c07a3a", "#8a4f22", "#e3a868"
JUN, JUN2, JUNL = "#4aa346", "#2b6e30", "#9edb6a"
TAR, TAR2, TAR3 = "#2a2630", "#3c3644", "#57505f"
IVORY, IVORY2 = "#f3e8c8", "#cdbd94"
VINE, VINE2 = "#6b7a2c", "#4a5520"
# the crystals: (base, light, dark)
RED = ("#ff4636", "#ffb4a6", "#b81e1a")
BLUE = ("#2a74ff", "#a8c4ff", "#1440b8")
YEL = ("#ffd21f", "#fff4a6", "#c48a00")
GRN = ("#35d65e", "#b8ffc6", "#13893a")
HEART = ("#ff3f7c", "#ffc0d4", "#b0164a")
# the light each crystal adds when it is lit (drawn with ADD, so deep colours stay their own hue)
LIT = {RED: "#d0200c", BLUE: "#0018ff", YEL: "#b08800", GRN: "#0aa02c"}
CRYSTALS = (RED, BLUE, YEL, GRN)
# the bright core of a lit crystal (blue gets a violet-white one: a cyan core turned it teal next to the green)
CORE = {BLUE: "#7d8cff"}
RGB = {RED: [1.0, 0.32, 0.24], BLUE: [0.3, 0.66, 1.0], YEL: [1.0, 0.86, 0.22], GRN: [0.32, 1.0, 0.45]}

def A(part): return "shapers_" + part

# a blur whose region is the whole canvas, so a glow is never cut off into a box
WIDEBLUR = ('<defs><filter id="wblur" filterUnits="userSpaceOnUse" x="-400" y="-400" width="1100" height="1100">'
            '<feGaussianBlur stdDeviation="5"/></filter></defs>')
def blur(s): return WIDEBLUR + '<g filter="url(#wblur)">%s</g>' % s

def pts_d(pts, close=True):
    return "M " + " L ".join("%.1f %.1f" % p for p in pts) + (" Z" if close else "")

def rot(p, ang, c=(0, 0)):
    a = math.radians(ang)
    x, y = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a))

def crystal_pts(x, y, w, h, ang=0):
    """an upright six-sided crystal centred on (x, y), turned by ang degrees"""
    p = [(0, -h / 2), (w / 2, -h / 4), (w / 2, h / 3), (0, h / 2), (-w / 2, h / 3), (-w / 2, -h / 4)]
    return [rot((x + a, y + b), ang, (x, y)) for a, b in p]

def crystal(x, y, w, h, col, ang=0, ink=3.5):
    """a faceted crystal: a light face on the left, a dark sliver on the right, a white glint"""
    base, li, dk = col
    pts = crystal_pts(x, y, w, h, ang)
    s = P(pts_d(pts), base, ink)
    # facets: the left face lighter, the right face darker, a centre ridge
    c = rot((x - w * 0.12, y), ang, (x, y))
    s += P(pts_d([pts[0], pts[5], pts[4], pts[3], c]), li, 0, 'opacity=".55"')
    s += P(pts_d([pts[0], pts[1], pts[2], pts[3], rot((x + w * 0.18, y), ang, (x, y))]), dk, 0, 'opacity=".45"')
    s += LN("M %.1f %.1f L %.1f %.1f L %.1f %.1f" % (pts[0] + c + pts[3]), dk, 1.4, .6)
    g0, g1 = rot((x - w * 0.28, y - h * 0.22), ang, (x, y)), rot((x - w * 0.28, y + h * 0.08), ang, (x, y))
    s += LN("M %.1f %.1f L %.1f %.1f" % (g0 + g1), "#ffffff", max(1.6, w * 0.13), .9)
    return s + P(pts_d(pts), "none", ink)

def crystal_glow(x, y, w, h, col, ang=0, r=None):
    """the lit crystal: a soft halo of its colour and a bright core in its shape (drawn with ADD)"""
    base, li, dk = col
    lit = LIT.get(col, base)
    r = r or max(w, h) * 0.75
    return blur(CI(x, y, r, lit, 0)) + P(pts_d(crystal_pts(x, y, w * 0.85, h * 0.85, ang)), lit, 0) + \
        P(pts_d(crystal_pts(x, y, w * 0.35, h * 0.4, ang)), CORE.get(col, li), 0)

def glyph(x, y, r, col, w=2):
    """a small titan glyph: a ring cut by a bar, two ticks"""
    return ('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="%s"/>' % (x, y, r, col, w) +
            LN("M %.1f %.1f L %.1f %.1f" % (x, y - r * 1.5, x, y + r * 1.5), col, w) +
            LN("M %.1f %.1f L %.1f %.1f M %.1f %.1f L %.1f %.1f" % (x - r * 1.6, y, x - r * 1.1, y, x + r * 1.1, y, x + r * 1.6, y), col, w))

# ---------------------------------------------------------------- crown: Nanaya's Four-Crystal Crown (head space)
CROWN_X = (88, 109, 147, 168)   # close to the centre, so the hammer head never covers the green one
CROWN_CY = (45, 39, 39, 45)
CROWN_W, CROWN_H = (17, 19, 19, 17), (30, 36, 36, 30)
BAND = "M 48 100 Q 128 80 208 100 L 206 74 Q 128 54 50 74 Z"

def band_top(x):
    """the y of the band's top edge at x (the quadratic from (50, 74) through (128, 54) to (206, 74))"""
    t = (x - 50) / 156.0
    return (1 - t) ** 2 * 74 + 2 * t * (1 - t) * 54 + t * t * 74

def setting(x, w, h):
    """an angular bronze plate behind a crystal, rising from the band"""
    yb = band_top(x) + 4
    top = yb - h
    return pts_d([(x - w / 2 - 6, yb), (x - w / 2 - 6, top + h * 0.45), (x - w / 2 + 1, top + h * 0.2), (x, top),
                  (x + w / 2 - 1, top + h * 0.2), (x + w / 2 + 6, top + h * 0.45), (x + w / 2 + 6, yb)])

def crown():
    s = ""
    # the angular bronze settings, gold-edged, behind each crystal
    for x, cy, w, h in zip(CROWN_X, CROWN_CY, CROWN_W, CROWN_H):
        sh = band_top(x) + 4 - (cy - h / 2 - 6)
        s += P(setting(x, w + 6, sh), BRZ, 4)
        s += LN(setting(x, w - 2, sh - 6).replace(" Z", ""), GOLD, 2.2)
    # the tall centre spike with a titan glyph
    cx = 128
    spike = pts_d([(cx - 11, 62), (cx - 11, 34), (cx - 5, 22), (cx, 6), (cx + 5, 22), (cx + 11, 34), (cx + 11, 62)])
    s += P(spike, GOLD, 4) + LN("M %d 58 L %d 36 L %d 18" % (cx - 7, cx - 7, cx - 2), GOLDL, 2.2)
    s += glyph(cx, 40, 4.5, BRZ2, 2.2)
    # the band: bronze with gold rims and stepped titan plates
    s += P(BAND, BRZ, 5)
    s += LN("M 52 79 Q 128 59 204 79", GOLD, 3.5) + LN("M 50 95 Q 128 75 206 95", GOLD, 3.5)
    for x in (66, 98, 158, 190):
        yt = band_top(x)
        s += LN("M %d %.1f L %d %.1f" % (x, yt + 8, x, yt + 19), BRZ2, 2.4)
    for x in CROWN_X:
        yt = band_top(x)
        s += P(pts_d([(x - 6, yt + 13.5), (x, yt + 9), (x + 6, yt + 13.5), (x, yt + 18)]), GOLD, 2)
    s += RC(cx - 9, band_top(cx) + 6, 18, 14, GOLD, 2, 2.5) + glyph(cx, band_top(cx) + 13, 3, BRZ2, 1.8)
    # the four crystals in a row: red, blue, yellow, green
    for x, cy, w, h, col in zip(CROWN_X, CROWN_CY, CROWN_W, CROWN_H, CRYSTALS):
        s += crystal(x, cy, w, h, col)
    return HEAD(s)

def crown_glow(i):
    x, cy, w, h, col = CROWN_X[i], CROWN_CY[i], CROWN_W[i], CROWN_H[i], CRYSTALS[i]
    return HEAD(crystal_glow(x, cy, w, h, col, r=17))

# ---------------------------------------------------------------- shoulders: Titanosaur Back-Plate Pauldrons (body space)
def plate_d(bx, by, ang, L, W, s=1.0):
    """a pointed stegosaur back plate rising from (bx, by), leaning ang degrees, scaled by s about its base"""
    pts = [(-W * 0.5, 0), (-W * 0.6, -L * 0.36), (-W * 0.34, -L * 0.72), (0, -L), (W * 0.34, -L * 0.72), (W * 0.6, -L * 0.36), (W * 0.5, 0)]
    pts = [rot((bx + x * s, by + y * s), ang, (bx, by)) for x, y in pts]
    p = pts
    return ("M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f Z" %
            (p[0] + p[1] + p[2] + p[3] + p[4] + p[5] + p[6]))

PLATES = [(-22, -6, -60, 46, 30), (-12, -16, -34, 72, 38), (2, -20, -10, 62, 32)]   # dx, dy, lean, length, width
PLATE, PLATE2 = "#a8632c", "#6e3c1a"   # the plates' deep bronze and their scale lines

def dome_d():
    cx, cy = SH_C
    return "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 32, cy + 8, cx + 28, cy - 24, cx - 4, cy - 24,
        cx - 38, cy - 22, cx - 40, cy + 12, cx - 4, cy + 24, cx + 32, cy + 8)

def pauldron():
    cx, cy = SH_C
    s = ""
    for dx, dy, a, L, W in PLATES:
        bx, by = cx + dx, cy + dy
        s += P(plate_d(bx, by, a, L, W), GOLD, 4.5)
        s += P(plate_d(bx, by, a, L, W, 0.78), PLATE, 0)
        # scale lines across the plate and a dark ridge up its middle
        for f in (0.22, 0.4, 0.56):
            p0 = rot((bx - W * 0.26, by - L * f), a, (bx, by)); p1 = rot((bx, by - L * f - 5), a, (bx, by)); p2 = rot((bx + W * 0.26, by - L * f), a, (bx, by))
            s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (p0 + p1 + p2), PLATE2, 2)
        r0, r1 = rot((bx, by), a, (bx, by)), rot((bx, by - L * 0.74), a, (bx, by))
        s += LN("M %.1f %.1f L %.1f %.1f" % (r0 + r1), TAR, 3.2)
        hi0, hi1 = rot((bx - W * 0.2, by - L * 0.16), a, (bx, by)), rot((bx - W * 0.14, by - L * 0.52), a, (bx, by))
        s += LN("M %.1f %.1f L %.1f %.1f" % (hi0 + hi1), BRZL, 2.4, .9)
        s += P(plate_d(bx, by, a, L, W, 0.78), "none", 1.6)
    # the bronze titan cup, its rim and a glyph
    s += P(dome_d(), BRZ, 5)
    for k, dy in enumerate((-12, -2)):
        s += LN("M %d %d Q %d %d %d %d" % (cx - 34, cy + dy + 4, cx - 6, cy + dy - 8, cx + 26, cy + dy + 2), BRZ2, 2.4)
    for dx in (-22, 10):
        s += CI(cx + dx, cy - 14, 2.6, GOLD, 1.6)
    s += LN("M %d %d Q %d %d %d %d" % (cx - 30, cy - 16, cx - 14, cy - 22, cx + 4, cy - 21), BRZL, 2.4, .9)
    rim = "M %d %d Q %d %d %d %d" % (cx - 38, cy + 8, cx - 6, cy + 22, cx + 30, cy + 6)
    s += LN(rim, INK, 12) + LN(rim, GOLD, 8) + LN(rim, GOLDL, 2)
    s += CI(cx - 6, cy + 4, 7, GOLD, 3) + glyph(cx - 6, cy + 4, 2.6, BRZ2, 1.6)
    return BOTH(s)

def pauldron_mask():
    """the gold edging of the plates and the rim: white, for the shine to run through"""
    cx, cy = SH_C
    s = ""
    for dx, dy, a, L, W in PLATES:
        bx, by = cx + dx, cy + dy
        s += '<path d="%s %s" fill="#ffffff" fill-rule="evenodd"/>' % (plate_d(bx, by, a, L, W), plate_d(bx, by, a, L, W, 0.78))
    s += P(dome_d(), "#000000", 0)   # the cup hides the plates' feet
    rim = "M %d %d Q %d %d %d %d" % (cx - 38, cy + 8, cx - 6, cy + 22, cx + 30, cy + 6)
    s += LN(rim, "#ffffff", 9) + CI(cx - 6, cy + 4, 7, "#ffffff", 0)
    return BOTH(s)

# ---------------------------------------------------------------- chest: Direhorn Matriarch's Frill Plate (body space)
FRILL_C = (128, 200)
def frill_pts(r, n=7, a0=192, a1=348):
    return [(FRILL_C[0] + math.cos(math.radians(a0 + (a1 - a0) * i / n)) * r * 1.08,
             FRILL_C[1] + math.sin(math.radians(a0 + (a1 - a0) * i / n)) * r) for i in range(n + 1)]

def frill_d(r=62, n=7):
    """the fanned frill: scalloped lobes between n+1 spokes, closed at the heart"""
    pts = frill_pts(r, n)
    d = "M %.1f %.1f L %.1f %.1f" % (FRILL_C + pts[0])
    for i in range(1, len(pts)):
        a = math.radians(192 + 156.0 * (i - 0.5) / n)
        mx, my = FRILL_C[0] + math.cos(a) * r * 1.26 * 1.08, FRILL_C[1] + math.sin(a) * r * 1.26
        d += " Q %.1f %.1f %.1f %.1f" % (mx, my, pts[i][0], pts[i][1])
    return d + " Z"

def frill_clip():
    return '<defs><clipPath id="shfrill"><path d="%s"/></clipPath></defs>' % BODY_OUT

def chest():
    s = P(BODY_OUT, TAR, 5)
    # a bronze trim along the tar vest's edge, so the tar black reads on dark fur
    s += frill_clip() + '<g clip-path="url(#shfrill)">%s</g>' % (LN(BODY_OUT.replace(" Z", ""), BRZ, 14) + LN(BODY_OUT.replace(" Z", ""), INK, 3.5).replace('opacity="1"', 'opacity=".8"'))
    s += P(BODY_OUT, "none", 5)
    s += LN("M 96 132 Q 88 170 94 210", TAR3, 2.5) + LN("M 160 132 Q 168 170 162 210", TAR3, 2.5)
    fr = ""
    # horn spikes at the frill's spokes (behind the frill)
    for i, (x, y) in enumerate(frill_pts(62)):
        if i in (0, 7): continue
        a = math.atan2(y - FRILL_C[1], (x - FRILL_C[0]) / 1.08)
        tip = (FRILL_C[0] + math.cos(a) * 78 * 1.08, FRILL_C[1] + math.sin(a) * 78)
        side = (math.cos(a + 1.57) * 5, math.sin(a + 1.57) * 5)
        fr += P(pts_d([(x + side[0], y + side[1]), tip, (x - side[0], y - side[1])]), IVORY, 3)
    # the frill: bronze, with a gold scalloped edge and green scale spots inside the lobes
    fr += P(frill_d(), BRZ, 4.5)
    fr += LN(frill_d(), GOLD, 12) + LN(frill_d(r=55), BRZ2, 2.2)
    for i in range(7):
        a = math.radians(192 + 156.0 * (i + 0.5) / 7)
        for rr, sz in ((46, 5.5), (32, 4)):
            fr += EL(FRILL_C[0] + math.cos(a) * rr * 1.08, FRILL_C[1] + math.sin(a) * rr, sz, sz * 0.7, JUN, 1.8, math.degrees(a) + 90)
    for i, (x, y) in enumerate(frill_pts(62)):
        if i in (0, 7): continue
        fr += LN("M %.1f %.1f L %.1f %.1f" % (FRILL_C[0] + (x - FRILL_C[0]) * 0.4, FRILL_C[1] + (y - FRILL_C[1]) * 0.4, x, y), BRZ2, 3)
        fr += LN("M %.1f %.1f L %.1f %.1f" % (FRILL_C[0] + (x - FRILL_C[0]) * 0.45 - 2, FRILL_C[1] + (y - FRILL_C[1]) * 0.45, x - 2, y + 1), BRZL, 1.4, .7)
    # the titan gold collar ring around the heart
    fr += '<path d="M %d %d A 34 30 0 0 1 %d %d" fill="none" stroke="%s" stroke-width="12"/>' % (FRILL_C[0] - 34, FRILL_C[1], FRILL_C[0] + 34, FRILL_C[1], INK)
    fr += '<path d="M %d %d A 34 30 0 0 1 %d %d" fill="none" stroke="%s" stroke-width="7"/>' % (FRILL_C[0] - 34, FRILL_C[1], FRILL_C[0] + 34, FRILL_C[1], GOLD)
    for k in range(5):
        a = math.radians(200 + k * 35)
        fr += CI(FRILL_C[0] + math.cos(a) * 34, FRILL_C[1] + math.sin(a) * 30, 2.4, BRZ2, 0)
    s += frill_clip() + '<g clip-path="url(#shfrill)">%s</g>' % fr
    s += P(frill_d(), "none", 4.5)
    # the heart crystal in an angular gold setting
    hx, hy = 128, 182
    s += P(pts_d([(hx - 18, hy - 6), (hx - 10, hy - 18), (hx + 10, hy - 18), (hx + 18, hy - 6), (hx + 12, hy + 12), (hx, hy + 20), (hx - 12, hy + 12)]), GOLD, 4)
    heart = "M %d %d C %d %d %d %d %d %d C %d %d %d %d %d %d Z" % (hx, hy + 13, hx - 18, hy + 2, hx - 12, hy - 15, hx, hy - 6,
                                                                    hx + 12, hy - 15, hx + 18, hy + 2, hx, hy + 13)
    s += P(heart, HEART[0], 3.5)
    s += P("M %d %d C %d %d %d %d %d %d L %d %d Z" % (hx, hy + 13, hx - 18, hy + 2, hx - 12, hy - 15, hx, hy - 6, hx - 2, hy + 4), HEART[1], 0, 'opacity=".55"')
    s += LN("M %d %d L %d %d L %d %d" % (hx, hy - 6, hx - 2, hy + 4, hx, hy + 13), HEART[2], 1.4, .7)
    s += LN("M %d %d Q %d %d %d %d" % (hx - 9, hy - 6, hx - 10, hy - 1, hx - 7, hy + 3), "#ffffff", 2, .9)
    s += P(heart, "none", 3.5)
    # a bronze belt with gold studs
    s += RC(58, 202, 140, 11, BRZ, 4, 4) + "".join(RC(x - 4, 204, 8, 7, GOLD, 2, 2) for x in (76, 100, 156, 180))
    return s

def chest_mask():
    return frill_clip() + '<g clip-path="url(#shfrill)">%s</g>' % P(frill_d(), "#ffffff", 0)

def chest_heart():
    return blur(CI(128, 180, 20, HEART[0], 0)) + CI(128, 180, 9, HEART[1], 0) + CI(128, 180, 4, "#ffffff", 0)

# ---------------------------------------------------------------- cape: Vitrix's Regrowth Drape (side drapes)
SHARD_W, SHARD_H = 13, 27
VINEK = "#2f3a16"   # the vine: a dark olive, so it reads on the green drape

def leaf(x, y, ang, L, col, ink=3.5):
    """a broad leaf: wide enough that the cel shading's light rim stays a rim, not a halo"""
    tip = (x + math.sin(math.radians(ang)) * L, y - math.cos(math.radians(ang)) * L)
    n = (math.cos(math.radians(ang)) * L * 0.62, math.sin(math.radians(ang)) * L * 0.62)
    mx, my = (x + tip[0]) / 2, (y + tip[1]) / 2
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x, y, mx + n[0], my + n[1], tip[0], tip[1], mx - n[0], my - n[1], x, y)
    return P(d, col, ink) + LN("M %.1f %.1f L %.1f %.1f" % (x, y, mx * 0.4 + tip[0] * 0.6, my * 0.4 + tip[1] * 0.6), JUN2, 2)

def vine_pts(side):
    pts = qpts(*side, n=9)
    sg = 1 if pts[0][0] < 128 else -1
    out = []
    for i, (x, y) in enumerate(pts):
        out.append((x + sg * (14 + 6 * math.sin(i * 1.4)), y + 2))
    return out, sg

def shard_spots():
    spots = []
    for side in DRAPE_EDGE:
        vp, sg = vine_pts(side)
        for i in (3, 5, 7):
            x, y = vp[i]
            spots.append((x + sg * 3, y, -sg * 16 if i != 5 else sg * 12))
    return spots

def clasp(x, y):
    """a titan-gold clasp: a gold diamond with a bronze glyph, pinned at the top of a drape"""
    return (P(pts_d([(x - 12, y), (x, y - 11), (x + 12, y), (x, y + 11)]), GOLD, 3.5) +
            LN("M %d %d L %d %d" % (x - 6, y - 3, x, y - 8), GOLDL, 2, .9) + glyph(x, y, 2.6, BRZ2, 1.6))

def cape():
    s = "".join(P(p, JUN, 5) for p in DRAPE_OUT) + "".join(P(p, JUN2, 3) for p in DRAPE_IN)
    for side in DRAPE_EDGE:
        pts = qpts(*side, n=9)
        sg = 1 if pts[0][0] < 128 else -1
        # broad leaves along the outer edge, overlapping one another, their bases tucked into the drape
        for i, (x, y) in enumerate(qpts(*side, n=7)[1:]):
            s += leaf(x + sg * 5, y, -sg * (64 + i * 13), 26 + (i % 2) * 4, JUN if i % 2 else "#6cbd45", 4.2)
        # the vine winding down, with small leaves
        vp, _ = vine_pts(side)
        d = "M %.1f %.1f" % vp[0] + "".join(" L %.1f %.1f" % p for p in vp[1:])
        s += LN(d, INK, 7.5) + LN(d, VINEK, 4.5)
        for i in (2, 4, 6, 8):
            x, y = vp[i]
            s += leaf(x, y, sg * (40 if i % 4 else -30), 12, JUNL, 2.4)
    # green crystal shards threaded on the vine: big, ink-outlined, with a light facet
    for x, y, a in shard_spots():
        s += crystal(x, y, SHARD_W, SHARD_H, GRN, a, 3.4)
    # titan gold clasps at the top of each drape
    for x in (58, 198):
        s += clasp(x, 128)
    return s

def cape_shards():
    return "".join(crystal_glow(x, y, SHARD_W, SHARD_H, GRN, a, r=11) for x, y, a in shard_spots())

# ---------------------------------------------------------------- hammer: Thunderhoof's Thundering Hammer (right paw)
HEAD_Y = -156
HX, HS = 12, 0.8   # the head sits a little right of the haft and is drawn at 0.8, so it clears the crown's crystals
KER, KER2, KERL = "#4a3328", "#2e1f1a", "#7a5a44"   # hoof keratin

def head_tf(s):
    return '<g transform="translate(%d %d) scale(%s)">%s</g>' % (HX, HEAD_Y, HS, s)

def hammer():
    top = HEAD_Y + 12
    s = RC(-5, top, 10, 38 - top, BRZ2, 4, 4)
    s += LN("M -2 %d L -2 32" % (top + 6), BRZL, 2, .8)
    s += RC(-8, -110, 16, 8, GOLD, 2, 3)
    # dark tar grip wraps over the lower haft, between two gold rings
    s += RC(-7, -64, 14, 86, TAR, 3, 3.5)
    for y in range(-58, 18, 10):
        s += LN("M -6 %d L 6 %d" % (y + 6, y), TAR3, 2.6)
    for y in (-72, 22): s += RC(-8, y, 16, 8, GOLD, 2, 3)
    s += P(pts_d([(-7, 34), (7, 34), (10, 42), (0, 52), (-10, 42)]), GOLD, 3.5)
    h = ""
    # the hoof end: a cloven keratin hoof whose two toes face the viewer, each capped with a big ivory toenail
    hoof = "M -22 -26 L -44 -32 Q -62 -30 -64 -14 L -56 -2 L -64 10 Q -62 30 -44 32 L -22 26 Z"
    h += P(hoof, KER, 4.5)
    h += LN("M -28 -22 Q -42 -26 -52 -22", KERL, 2.6, .9)
    h += LN("M -60 -2 L -40 -1", KER2, 3.5)   # the cleft between the toes
    for ty, sg in ((-15, -1), (15, 1)):
        nail = "M -46 %d Q -66 %d -66 %d Q -66 %d -46 %d Q -54 %d -46 %d Z" % (ty - 11, ty - 12, ty, ty + 12, ty + 11, ty, ty - 11)
        h += P(nail, IVORY, 3.5)
        h += LN("M -60 %d Q -62 %d -60 %d" % (ty - 6, ty, ty + 6), "#ffffff", 2, .8)
        h += LN("M -51 %d Q -55 %d -51 %d" % (ty - 6, ty, ty + 6), IVORY2, 1.8)
    h += RC(-28, -30, 9, 60, GOLD, 2, 3.5)   # the gold cuff where the hoof meets the head
    # the block and the titan-gold striking face
    h += P(pts_d([(-20, -28), (20, -28), (28, -20), (28, 20), (20, 28), (-20, 28)]), BRZ, 4.5)
    h += P(pts_d([(26, -32), (40, -24), (40, 24), (26, 32)]), GOLD, 4)
    h += LN("M 31 -22 L 31 20", GOLDL, 2.2)
    for gy in (-18, 18): h += glyph(14, gy, 3, BRZ2, 1.8)
    # the yellow crystal set in the head
    h += P(pts_d(crystal_pts(2, 0, 22, 38)), GOLD, 3.5)
    h += crystal(2, 0, 16, 30, YEL, 0, 3)
    return RHAND(s + head_tf(h))

def hammer_glow():
    return RHAND(head_tf(crystal_glow(2, 0, 16, 30, YEL, r=26)))

def crackle(k):
    """bolts from the head out to the right and up, away from the cat's head and crown"""
    rnd = random.Random(70 + k * 13)
    s = ""
    for j in range(3):
        a = math.radians(-110 + 50 * j + rnd.uniform(0, 50))
        r0, r1 = 30, 54 + rnd.random() * 10
        pts = []
        for t in range(6):
            rr = r0 + (r1 - r0) * t / 5.0
            aa = a + (rnd.random() - 0.5) * 0.4
            pts.append((math.cos(aa) * rr * 1.2, math.sin(aa) * rr))
        d = "M %.1f %.1f" % pts[0] + "".join(" L %.1f %.1f" % p for p in pts[1:])
        s += LN(d, INK, 5.5) + LN(d, YEL[0], 3.2) + LN(d, "#ffffff", 1.2)
        s += CI(pts[-1][0], pts[-1][1], 3, YEL[1], 1.8)
    return RHAND('<g transform="translate(%d %d)">%s</g>' % (HX + 2 * HS, HEAD_Y, s))

# ---------------------------------------------------------------- aura: Bolt's Console Overload
RING_CY = 216   # the ring sits on the floor line, its front edge inside the canvas
def hex_ring(cx=128, cy=RING_CY, rx=122, ry=17):
    return [(cx + math.cos(math.radians(i * 60)) * rx, cy + math.sin(math.radians(i * 60)) * ry) for i in range(6)]

def ring_mask():
    s = '<path d="%s" fill="none" stroke="#ffffff" stroke-width="12" stroke-linejoin="miter"/>' % pts_d(hex_ring())
    s += '<path d="%s" fill="none" stroke="#ffffff" stroke-width="3"/>' % pts_d(hex_ring(rx=104, ry=12))
    # glyph ticks across the ring
    for i in range(12):
        a = math.radians(i * 30 + 15)
        x0, y0 = 128 + math.cos(a) * 102, RING_CY + math.sin(a) * 11
        x1, y1 = 128 + math.cos(a) * 120, RING_CY + math.sin(a) * 16
        s += LN("M %.1f %.1f L %.1f %.1f" % (x0, y0, x1, y1), "#ffffff", 3)
    return s

def ring_base():
    """the titan glyph ring itself, in gold: an outer hexagon, a thin inner one, glyph ticks across them and
    the four power crystals set in its front corners (red, blue, yellow, green, left to right)"""
    outer, inner = pts_d(hex_ring()), pts_d(hex_ring(rx=104, ry=12))
    s = '<path d="%s" fill="none" stroke="%s" stroke-width="16" stroke-linejoin="miter"/>' % (outer, INK)
    s += '<path d="%s" fill="none" stroke="%s" stroke-width="10" stroke-linejoin="miter"/>' % (outer, GOLD)
    s += '<path d="%s" fill="none" stroke="%s" stroke-width="2.5" stroke-linejoin="miter"/>' % (outer, GOLDL)
    s += '<path d="%s" fill="none" stroke="%s" stroke-width="5.5"/>' % (inner, INK)
    s += '<path d="%s" fill="none" stroke="%s" stroke-width="2.5"/>' % (inner, GOLD2)
    for i in range(12):
        a = math.radians(i * 30 + 15)
        x0, y0 = 128 + math.cos(a) * 102, RING_CY + math.sin(a) * 11
        x1, y1 = 128 + math.cos(a) * 120, RING_CY + math.sin(a) * 16
        s += LN("M %.1f %.1f L %.1f %.1f" % (x0, y0, x1, y1), INK, 5) + LN("M %.1f %.1f L %.1f %.1f" % (x0, y0, x1, y1), GOLD2, 2.4)
    hx = hex_ring()
    for (x, y), col in zip((hx[3], hx[2], hx[1], hx[0]), CRYSTALS):
        s += crystal(x, y - 3, 11, 19, col, 0, 3)
    return s

def motes(col, box, vx):
    return {"kind": "particles", "sprite": "t_sparkle", "n": 4, "box": box, "vx": vx, "vy": [-75, -50], "life": [1.6, 2.4],
            "size": [48, 64], "color": RGB[col], "sway": 22, "spin": [-1.5, 1.5], "at": "front"}

SET = {
    "key": "shapers", "name": "Shaper's Terrace", "foreverDungeon": "shapers", "lua": "ShapersTerrace", "file": "shapers_terrace",
    "about": "Shaper's Terrace set: titan gold and bronze over Un'Goro dinosaurs, lit by the four power crystals, given whole for finishing The Shaper's Terrace in WoW.",
    "preview_fur": "fur_midnight",
    "pieces": [
        {"id": "set_shapers_crown", "slot": "head", "kind": "head", "art": A("crown"), "name": "Nanaya's Four-Crystal Crown", "rarity": 5,
         "icon": "INV_Crown_02", "boss": "Nanaya", "word": "crown",
         "svg": crown(), "layers": {"c%d" % (i + 1): crown_glow(i) for i in range(4)},
         "anim": [
             {"kind": "pulse", "key": K(A("crown"), "c%d" % (i + 1)), "a": [0.0, 0.8 if i == 1 else 1.0], "speed": 2.2, "phase": round(-i * math.pi / 2, 3), "blend": "ADD"}
             for i in range(4)
         ] + [
             {"kind": "glint", "sprite": "a_spark", "n": 2, "spots": [[150, 140, 362, 170]], "size": [18, 26], "gap": [0.5, 1.3],
              "color": [1, 0.92, 0.6], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_shapers_shoulders", "slot": "shoulder", "kind": "shoulder", "art": A("shoulders"), "name": "Titanosaur Back-Plate Pauldrons", "rarity": 4,
         "icon": "INV_Shoulder_19", "boss": "Titanosaur", "word": "shoulders",
         "svg": pauldron(), "layers": {"mask": pauldron_mask()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("shoulders"), "mask"), "scale": 90, "vx": 45, "vy": 0, "color": [1.0, 0.92, 0.6], "blend": "ADD", "alpha": 0.95},
             {"kind": "glint", "sprite": "a_spark", "n": 2, "spots": "pieceSides", "size": [16, 24],
              "gap": [0.5, 1.4], "color": [1, 0.92, 0.6], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_shapers_chest", "slot": "chest", "kind": "chest", "art": A("chest"), "name": "Direhorn Matriarch's Frill Plate", "rarity": 4,
         "icon": "INV_Chest_Plate06", "boss": "Direhorn Matriarch", "word": "chest",
         "svg": chest(), "layers": {"mask": chest_mask(), "heart": chest_heart()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("chest"), "mask"), "scale": 90, "vx": 50, "vy": 0, "color": [1.0, 0.9, 0.6], "blend": "ADD", "alpha": 0.7},
             {"kind": "pulse", "key": K(A("chest"), "heart"), "a": [0.15, 1.0], "speed": 2.6, "blend": "ADD"},
         ]},
        {"id": "set_shapers_cape", "slot": "back", "kind": "back", "art": A("cape"), "name": "Vitrix's Regrowth Drape", "rarity": 4,
         "icon": "INV_Misc_Cape_16", "boss": "Vitrix", "word": "cape",
         "svg": cape(), "layers": {"shards": cape_shards()},
         "anim": [
             {"kind": "pulse", "key": K(A("cape"), "shards"), "a": [0.05, 0.7], "speed": 2.0, "blend": "ADD"},
             {"kind": "particles", "sprite": "a_glow", "n": 3, "box": [66, 300, 112, 420], "vx": [-6, 4], "vy": [-30, -16], "life": [1.6, 2.4],
              "size": [22, 32], "color": RGB[GRN], "blend": "ADD", "alpha": 0.45, "sway": 5, "at": "front"},
             {"kind": "particles", "sprite": "a_glow", "n": 3, "box": [400, 300, 446, 420], "vx": [-4, 6], "vy": [-30, -16], "life": [1.6, 2.4],
              "size": [22, 32], "color": RGB[GRN], "blend": "ADD", "alpha": 0.45, "sway": 5, "at": "front"},
         ]},
        {"id": "set_shapers_hammer", "slot": "main", "kind": "weapon", "art": A("hammer"), "name": "Thunderhoof's Thundering Hammer", "rarity": 5,
         "icon": "INV_Hammer_10", "boss": "Thunderhoof", "word": "hammer",
         "svg": hammer(), "layers": dict({"fl%d" % (k + 1): crackle(k) for k in range(3)}, glow=hammer_glow()),
         "anim": [
             {"kind": "pulse", "key": K(A("hammer"), "glow"), "a": [0.25, 1.0], "speed": 3.0, "blend": "ADD", "flicker": True},
             {"kind": "flip", "keys": [K(A("hammer"), "fl%d" % i) for i in range(1, 4)], "fps": 8},
             {"kind": "glint", "sprite": "a_spark", "n": 1, "spots": "piece", "size": [16, 24], "gap": [0.6, 1.5],
              "color": [1, 0.95, 0.7], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_shapers_aura", "slot": "effect", "kind": "effect", "art": "fx_shapers_aura", "name": "Bolt's Console Overload", "rarity": 4,
         "icon": "Spell_Nature_Lightning", "boss": "Bolt", "word": "aura", "glow": (0.8, 0.8, 0.86),
         "fx": {"layer": "back", "anim": "pulse"},
         "layers": {"ring": ring_mask(), "base": ring_base()},
         "anim": [
             # the gold glyph ring on the floor, breathing, with a shine sweeping round it; the four crystal colours
             # rise beside the cat as motes, so they carry the aura rather than a gold halo
             {"kind": "pulse", "key": K("fx_shapers_aura", "base"), "a": [0.5, 0.85], "speed": 1.2, "at": "behind"},
             {"kind": "scroll", "sprite": "a_shine", "mask": K("fx_shapers_aura", "ring"), "scale": 128, "vx": 90, "vy": 0, "color": [1.0, 0.85, 0.4], "blend": "ADD", "alpha": 1.0, "at": "behind"},
             motes(RED, [26, 300, 108, 470], [-12, 8]),
             motes(GRN, [34, 240, 112, 420], [-12, 8]),
             motes(BLUE, [404, 300, 486, 470], [-8, 12]),
             motes(YEL, [400, 240, 478, 420], [-8, 12]),
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
