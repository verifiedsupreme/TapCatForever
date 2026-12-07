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
BLUE = ("#2f9bff", "#b6e2ff", "#1458b8")
YEL = ("#ffd21f", "#fff4a6", "#c48a00")
GRN = ("#35d65e", "#b8ffc6", "#13893a")
HEART = ("#ff3f7c", "#ffc0d4", "#b0164a")
# the light each crystal adds when it is lit (drawn with ADD, so deep colours stay their own hue)
LIT = {RED: "#d0200c", BLUE: "#0a3cf0", YEL: "#b08800", GRN: "#0aa02c"}
CRYSTALS = (RED, BLUE, YEL, GRN)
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
        P(pts_d(crystal_pts(x, y, w * 0.35, h * 0.4, ang)), li, 0)

def glyph(x, y, r, col, w=2):
    """a small titan glyph: a ring cut by a bar, two ticks"""
    return ('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="%s"/>' % (x, y, r, col, w) +
            LN("M %.1f %.1f L %.1f %.1f" % (x, y - r * 1.5, x, y + r * 1.5), col, w) +
            LN("M %.1f %.1f L %.1f %.1f M %.1f %.1f L %.1f %.1f" % (x - r * 1.6, y, x - r * 1.1, y, x + r * 1.1, y, x + r * 1.6, y), col, w))

# ---------------------------------------------------------------- crown: Nanaya's Four-Crystal Crown (head space)
CROWN_X = (78, 104, 152, 178)
CROWN_CY = (46, 40, 40, 46)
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
    spike = pts_d([(cx - 13, 62), (cx - 13, 34), (cx - 6, 22), (cx, 6), (cx + 6, 22), (cx + 13, 34), (cx + 13, 62)])
    s += P(spike, GOLD, 4) + LN("M %d 58 L %d 36 L %d 18" % (cx - 7, cx - 7, cx - 2), GOLDL, 2.2)
    s += glyph(cx, 40, 4.5, BRZ2, 2.2)
    # the band: bronze with gold rims and stepped titan plates
    s += P(BAND, BRZ, 5)
    s += LN("M 52 79 Q 128 59 204 79", GOLD, 3.5) + LN("M 50 95 Q 128 75 206 95", GOLD, 3.5)
    for x in (64, 90, 116, 140, 166, 192):
        yt = band_top(x)
        s += LN("M %d %.1f L %d %.1f" % (x, yt + 8, x, yt + 19), BRZ2, 2.4)
    for x in (77, 103, 153, 179):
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
    """a dinosaur back plate rising from (bx, by), leaning ang degrees, scaled by s about its base"""
    pts = [(-W * 0.5, 0), (-W * 0.62, -L * 0.42), (-W * 0.3, -L * 0.85), (0, -L), (W * 0.36, -L * 0.8), (W * 0.6, -L * 0.38), (W * 0.5, 0)]
    pts = [rot((bx + x * s, by + y * s), ang, (bx, by)) for x, y in pts]
    p = pts
    return ("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" %
            (p[0] + p[1] + p[2] + p[3] + p[4] + p[5] + p[6]))

PLATES = [(-32, -6, -78, 40, 30), (-20, -16, -48, 54, 36), (-2, -20, -16, 46, 32)]   # dx, dy, lean, length, width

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
        s += P(plate_d(bx, by, a, L, W, 0.74), JUN, 0)
        # scaly ridges across the plate
        for f in (0.25, 0.45, 0.62):
            p0 = rot((bx - W * 0.28, by - L * f), a, (bx, by)); p1 = rot((bx, by - L * f - 5), a, (bx, by)); p2 = rot((bx + W * 0.28, by - L * f), a, (bx, by))
            s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (p0 + p1 + p2), JUN2, 2.2)
        hi0, hi1 = rot((bx - W * 0.2, by - L * 0.2), a, (bx, by)), rot((bx - W * 0.12, by - L * 0.58), a, (bx, by))
        s += LN("M %.1f %.1f L %.1f %.1f" % (hi0 + hi1), JUNL, 2.4, .9)
        s += P(plate_d(bx, by, a, L, W, 0.74), "none", 1.6)
    # the bronze titan cup, its rim and a glyph
    s += P(dome_d(), BRZ, 5)
    for dx in (-26, -10, 8):
        s += LN("M %d %d L %d %d L %d %d" % (cx + dx - 6, cy - 4, cx + dx, cy - 12, cx + dx + 6, cy - 4), BRZ2, 2.4)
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
        s += '<path d="%s %s" fill="#ffffff" fill-rule="evenodd"/>' % (plate_d(bx, by, a, L, W), plate_d(bx, by, a, L, W, 0.74))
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
    s += LN("M 94 128 Q 86 170 92 212", TAR3, 2.5) + LN("M 162 128 Q 170 170 164 212", TAR3, 2.5)
    fr = ""
    # horn spikes at the frill's spokes (behind the frill)
    for i, (x, y) in enumerate(frill_pts(62)):
        if i in (0, 7): continue
        a = math.atan2(y - FRILL_C[1], (x - FRILL_C[0]) / 1.08)
        tip = (FRILL_C[0] + math.cos(a) * 78 * 1.08, FRILL_C[1] + math.sin(a) * 78)
        side = (math.cos(a + 1.57) * 5, math.sin(a + 1.57) * 5)
        fr += P(pts_d([(x + side[0], y + side[1]), tip, (x - side[0], y - side[1])]), IVORY, 3)
    fr += P(frill_d(), JUN, 4.5)
    # alternating lobes and ribs
    for i in range(7):
        a = math.radians(192 + 156.0 * (i + 0.5) / 7)
        x1, y1 = FRILL_C[0] + math.cos(a) * 68 * 1.08, FRILL_C[1] + math.sin(a) * 68
        if i % 2 == 0:
            fr += EL(FRILL_C[0] + math.cos(a) * 50 * 1.08, FRILL_C[1] + math.sin(a) * 50, 6, 4, JUNL, 0, math.degrees(a) + 90)
        fr += LN("M %.1f %.1f L %.1f %.1f" % (FRILL_C[0] + math.cos(a) * 24, FRILL_C[1] + math.sin(a) * 22, x1, y1), JUN2, 2.4)
    for i, (x, y) in enumerate(frill_pts(62)):
        if i in (0, 7): continue
        fr += LN("M %.1f %.1f L %.1f %.1f" % (FRILL_C[0] + (x - FRILL_C[0]) * 0.4, FRILL_C[1] + (y - FRILL_C[1]) * 0.4, x, y), JUN2, 3)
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
def leaf(x, y, ang, L, col, ink=2.5):
    tip = (x + math.sin(math.radians(ang)) * L, y - math.cos(math.radians(ang)) * L)
    n = (math.cos(math.radians(ang)) * L * 0.5, math.sin(math.radians(ang)) * L * 0.5)
    mx, my = (x + tip[0]) / 2, (y + tip[1]) / 2
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x, y, mx + n[0], my + n[1], tip[0], tip[1], mx - n[0], my - n[1], x, y)
    return P(d, col, ink) + LN("M %.1f %.1f L %.1f %.1f" % (x, y, mx * 0.4 + tip[0] * 0.6, my * 0.4 + tip[1] * 0.6), JUN2, 1.4)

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
            spots.append((x + sg * 4, y, -sg * 18 if i != 5 else sg * 14))
    return spots

def cape():
    s = "".join(P(p, JUN, 5) for p in DRAPE_OUT) + "".join(P(p, JUN2, 3) for p in DRAPE_IN)
    for side in DRAPE_EDGE:
        pts = qpts(*side, n=9)
        sg = 1 if pts[0][0] < 128 else -1
        # leaves along the outer edge, pointing out and down
        for i, (x, y) in enumerate(qpts(*side, n=6)[1:]):
            s += leaf(x - sg * 4, y, -sg * (62 + i * 16), 22 + (i % 2) * 4, JUN if i % 2 else "#7cc94e", 3)
        # the vine winding down, with small leaves
        vp, _ = vine_pts(side)
        d = "M %.1f %.1f" % vp[0] + "".join(" L %.1f %.1f" % p for p in vp[1:])
        s += LN(d, INK, 6) + LN(d, VINE, 3.5)
        for i in (2, 4, 6, 8):
            x, y = vp[i]
            s += leaf(x, y, sg * (40 if i % 4 else -30) + (0 if sg > 0 else 0), 11, JUNL, 2)
    # green crystal shards threaded on the vine
    for x, y, a in shard_spots():
        s += crystal(x, y, 9, 20, GRN, a, 2.8)
    # titan gold clasps at the top
    for x in (80, 176):
        s += P(pts_d([(x - 9, 114), (x, 106), (x + 9, 114), (x, 122)]), GOLD, 3)
    return s

def cape_shards():
    return "".join(crystal_glow(x, y, 9, 20, GRN, a, r=14) for x, y, a in shard_spots())

# ---------------------------------------------------------------- hammer: Thunderhoof's Thundering Hammer (right paw)
HEAD_Y = -150
def hammer():
    s = RC(-5, -128, 10, 166, BRZ2, 4, 4)
    s += LN("M -2 -122 L -2 32", BRZL, 2, .8)
    for y in (-100, -54, -8): s += RC(-8, y, 16, 8, GOLD, 2, 3)
    s += P(pts_d([(-7, 34), (7, 34), (10, 42), (0, 52), (-10, 42)]), GOLD, 3.5)
    y = HEAD_Y
    # the hoof end: a rounded titan-bronze hoof with ivory toenails on its face
    hoof = "M -20 %d Q -60 %d -60 %d Q -60 %d -20 %d Z" % (y - 30, y - 30, y, y + 30, y + 30)
    s += P(hoof, BRZ, 4.5)
    s += LN("M -26 %d Q -50 %d -50 %d" % (y - 22, y - 20, y - 4), BRZL, 2.6, .9)
    for ty in (-17, 0, 17):
        s += P("M -50 %d Q -66 %d -50 %d Z" % (y + ty - 8, y + ty, y + ty + 8), IVORY, 3)
        s += LN("M -54 %d Q -58 %d -54 %d" % (y + ty - 4, y + ty, y + ty + 4), IVORY2, 1.4)
    # the block and the titan-gold striking face
    s += P(pts_d([(-24, y - 28), (24, y - 28), (32, y - 20), (32, y + 20), (24, y + 28), (-24, y + 28)]), BRZ, 4.5)
    s += P(pts_d([(30, y - 32), (44, y - 24), (44, y + 24), (30, y + 32)]), GOLD, 4)
    s += LN("M 35 %d L 35 %d" % (y - 22, y + 20), GOLDL, 2.2)
    s += RC(-24, y - 32, 8, 64, GOLD, 2, 3.5)
    for gy in (-18, 18): s += glyph(14, y + gy, 3, BRZ2, 1.8)
    # the yellow crystal set in the head
    s += P(pts_d(crystal_pts(4, y, 22, 38)), GOLD, 3.5)
    s += crystal(4, y, 16, 30, YEL, 0, 3)
    return RHAND(s)

def hammer_glow():
    return RHAND(crystal_glow(4, HEAD_Y, 16, 30, YEL, r=26))

def crackle(k):
    rnd = random.Random(70 + k * 13)
    s = ""
    for j in range(3):
        a = math.radians(rnd.uniform(0, 360) + j * 120)
        r0, r1 = 26, 50 + rnd.random() * 10
        pts = []
        for t in range(6):
            rr = r0 + (r1 - r0) * t / 5.0
            aa = a + (rnd.random() - 0.5) * 0.5
            pts.append((4 + math.cos(aa) * rr * 1.2, HEAD_Y + math.sin(aa) * rr))
        d = "M %.1f %.1f" % pts[0] + "".join(" L %.1f %.1f" % p for p in pts[1:])
        s += LN(d, INK, 5.5) + LN(d, YEL[0], 3.2) + LN(d, "#ffffff", 1.2)
        s += CI(pts[-1][0], pts[-1][1], 3, YEL[1], 1.8)
    return RHAND(s)

# ---------------------------------------------------------------- aura: Bolt's Console Overload
def hex_ring(cx=128, cy=222, rx=122, ry=17):
    return [(cx + math.cos(math.radians(i * 60)) * rx, cy + math.sin(math.radians(i * 60)) * ry) for i in range(6)]

def ring_mask():
    s = '<path d="%s" fill="none" stroke="#ffffff" stroke-width="12" stroke-linejoin="miter"/>' % pts_d(hex_ring())
    s += '<path d="%s" fill="none" stroke="#ffffff" stroke-width="3"/>' % pts_d(hex_ring(rx=104, ry=12))
    # glyph ticks across the ring
    for i in range(12):
        a = math.radians(i * 30 + 15)
        x0, y0 = 128 + math.cos(a) * 102, 222 + math.sin(a) * 11
        x1, y1 = 128 + math.cos(a) * 120, 222 + math.sin(a) * 16
        s += LN("M %.1f %.1f L %.1f %.1f" % (x0, y0, x1, y1), "#ffffff", 3)
    return s

def motes(col, box, at, vx):
    return {"kind": "particles", "sprite": "t_sparkle", "n": 3, "box": box, "vx": vx, "vy": [-75, -50], "life": [1.6, 2.4],
            "size": [36, 50], "color": RGB[col], "sway": 26, "spin": [-1.5, 1.5], "at": at}

SET = {
    "key": "shapers", "name": "Shaper's Terrace", "foreverDungeon": "shapers", "lua": "ShapersTerrace", "file": "shapers_terrace",
    "about": "Shaper's Terrace set: titan gold and bronze over Un'Goro dinosaurs, lit by the four power crystals, given whole for finishing The Shaper's Terrace in WoW.",
    "preview_fur": "fur_midnight",
    "pieces": [
        {"id": "set_shapers_crown", "slot": "head", "kind": "head", "art": A("crown"), "name": "Nanaya's Four-Crystal Crown", "rarity": 5,
         "icon": "INV_Crown_02", "boss": "Nanaya", "word": "crown",
         "svg": crown(), "layers": {"c%d" % (i + 1): crown_glow(i) for i in range(4)},
         "anim": [
             {"kind": "pulse", "key": K(A("crown"), "c%d" % (i + 1)), "a": [0.0, 1.0], "speed": 2.2, "phase": round(-i * math.pi / 2, 3), "blend": "ADD"}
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
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("chest"), "mask"), "scale": 90, "vx": 50, "vy": 0, "color": [0.8, 1.0, 0.6], "blend": "ADD", "alpha": 0.8},
             {"kind": "pulse", "key": K(A("chest"), "heart"), "a": [0.15, 1.0], "speed": 2.6, "blend": "ADD"},
         ]},
        {"id": "set_shapers_cape", "slot": "back", "kind": "back", "art": A("cape"), "name": "Vitrix's Regrowth Drape", "rarity": 4,
         "icon": "INV_Misc_Cape_16", "boss": "Vitrix", "word": "cape",
         "svg": cape(), "layers": {"shards": cape_shards()},
         "anim": [
             {"kind": "pulse", "key": K(A("cape"), "shards"), "a": [0.1, 0.95], "speed": 2.0, "blend": "ADD"},
             {"kind": "particles", "sprite": "a_glow", "n": 3, "box": [56, 300, 116, 440], "vx": [-8, 4], "vy": [-34, -18], "life": [1.6, 2.4],
              "size": [24, 36], "color": RGB[GRN], "blend": "ADD", "alpha": 0.8, "sway": 6, "at": "behind"},
             {"kind": "particles", "sprite": "a_glow", "n": 3, "box": [396, 300, 456, 440], "vx": [-4, 8], "vy": [-34, -18], "life": [1.6, 2.4],
              "size": [24, 36], "color": RGB[GRN], "blend": "ADD", "alpha": 0.8, "sway": 6, "at": "behind"},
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
         "icon": "Spell_Nature_Lightning", "boss": "Bolt", "word": "aura", "glow": (1.0, 0.9, 0.4),
         "fx": {"layer": "back", "anim": "pulse"},
         "layers": {"ring": ring_mask()},
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [1.0, 0.78, 0.32], "a": [0.2, 0.55], "speed": 1.2, "blend": "ADD", "at": "behind"},
             {"kind": "scroll", "sprite": "a_shine", "mask": K("fx_shapers_aura", "ring"), "scale": 72, "vx": 90, "vy": 0, "color": [1.0, 0.85, 0.4], "blend": "ADD", "alpha": 1.0, "at": "behind"},
             motes(RED, [40, 330, 220, 480], "front", [-10, 20]),
             motes(BLUE, [292, 330, 472, 480], "behind", [-20, 10]),
             motes(YEL, [292, 300, 472, 460], "front", [-20, 10]),
             motes(GRN, [40, 300, 220, 460], "behind", [-10, 20]),
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
