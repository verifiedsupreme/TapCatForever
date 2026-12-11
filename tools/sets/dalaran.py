"""City of Dalaran set (1.8.x): magic gone wrong. Violet Kirin Tor finery with its enchantments backfiring:
a floppy archmage hat with a mana sphere orbiting it, construct pauldrons with cracked sputtering cores, a
robe whose rune drinks in mana, a cape torn open onto the arcane beyond, a silver staff overgrown by a fel
bough, and polymorph sheep popping out of little clouds around the cat. A set for WoW: Forever's own
dungeon (no Adventure zone): given whole the first time the cat finishes the City of Dalaran in WoW.
  python3 tools/sets/dalaran.py            -> Art/v/k_dalaran_*.tga, Art/dalaran_*.tga, Sets/CityOfDalaran.lua
  python3 tools/set_preview.py tools/sets/dalaran.py <out>   -> animated preview
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: Kirin Tor violet, silver filigree, arcane pink-white, mana blue, a little fel green
VIO, VIO2, VIO3, VIOD = "#8452e0", "#6a3cc4", "#b48cf5", "#45267f"
SILV, SILV2, SILVD, WHITE = "#e8ecf7", "#b3bbd3", "#7d86a3", "#ffffff"
PINK, PINK2, PINKL = "#ff7fe0", "#e04cc0", "#ffd8f6"
MANA, MANA2, MANAL = "#4db8ff", "#2479d8", "#c6ecff"
FEL, FEL2, FELL = "#86e83a", "#3f9e1a", "#dcffb0"
WOOD, WOOD2, WOODL = "#7d5434", "#5a3a22", "#a7764c"
STEEL, STEEL2, STEELD = "#aab3cc", "#838da9", "#5b6482"
VOIDC = "#1c1038"
PINKC, MANALC, FELC = [1.0, 0.55, 0.92], [0.75, 0.92, 1.0], [0.55, 1.0, 0.3]

def frames(n, fn, name="fl"):
    return {"%s%d" % (name, k + 1): fn(k) for k in range(n)}

# a blur whose region is the whole canvas, so the glow of a small shape is never cut off into a box
WIDEBLUR = ('<defs><filter id="wblur" filterUnits="userSpaceOnUse" x="-400" y="-400" width="1100" height="1100">'
            '<feGaussianBlur stdDeviation="%s"/></filter></defs>')
def blur(s, sd=5):
    fid = "wblur%d" % int(sd * 10)
    return WIDEBLUR.replace('id="wblur"', 'id="%s"' % fid) % sd + '<g filter="url(#%s)">%s</g>' % (fid, s)

def sprite(inner, S=64):
    """a small particle sprite: the drawing centred in an exact S x S box (faint corner dots fix the crop)"""
    dots = '<rect x="2" y="2" width="1" height="1" fill="#fff" opacity=".03"/><rect x="%d" y="%d" width="1" height="1" fill="#fff" opacity=".03"/>' % (1 + S, 1 + S)
    return '<g transform="translate(%.1f %.1f)">%s</g>%s' % (2 + S / 2.0, 2 + S / 2.0, inner, dots)

def star(x, y, r, inner=0.45, rot=0):
    pts = []
    for i in range(10):
        a = math.radians(rot + i * 36)
        rr = r if i % 2 == 0 else r * inner
        pts.append("%.1f %.1f" % (x + math.sin(a) * rr, y - math.cos(a) * rr))
    return "M " + " L ".join(pts) + " Z"

def spark4(x, y, r):
    """a four-pointed twinkle"""
    q = r * 0.28
    return "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
        x, y - r, x + q, y - q, x + r, y, x + q, y + q, x, y + r, x - q, y + q, x - r, y, x - q, y - q, x, y - r)

def kirin_eye(x, y, s=1.0, ink=3.5):
    """the Kirin Tor eye: a silver almond with a violet iris and little silver wings"""
    w, h = 17 * s, 9 * s
    wing = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
        x - w * 0.7, y - 2 * s, x - w * 1.3, y - 12 * s, x - w * 1.75, y - 6 * s, x - w * 1.45, y - 2 * s, x - w * 1.6, y + 4 * s, x - w * 1.1, y + 4 * s, x - w * 0.7, y + 2 * s)
    o = P(wing, SILV2, ink * 0.8) + mirror(P(wing, SILV2, ink * 0.8), x)
    o += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x - w, y, x, y - h * 2, x + w, y, x, y + h * 2, x - w, y), SILV, ink)
    o += CI(x, y, 6.5 * s, VIO, ink * 0.7) + CI(x, y, 3 * s, VIOD, 0) + CI(x - 2 * s, y - 2.2 * s, 1.6 * s, WHITE, 0)
    return o

# ---------------------------------------------------------------- hat (head space)
# a tall cone that sags over to the right, its tip crumpled where a spell went off in it
CONE = "M 64 74 C 74 46 90 12 114 0 C 140 -12 182 -10 206 10 C 222 24 230 40 228 54 C 216 38 196 26 172 26 C 176 44 184 60 192 74 Z"
BRIM = "M 18 84 C 30 66 92 60 128 60 C 164 60 226 66 238 84 C 230 102 170 100 128 100 C 86 100 26 102 18 84 Z"
BAND = "M 66 74 Q 128 56 190 74 L 192 88 Q 128 72 64 88 Z"
TIP = (226, 58)
HAT_STARS = [(98, 32, 8, 10), (132, 10, 7, -12), (152, 46, 6.5, 20), (178, 10, 5, 5), (84, 62, 4.5, 0)]

def hat():
    s = P(BRIM, VIO2, 5)
    s += P("M 28 90 C 60 98 100 98 128 98 C 156 98 196 98 228 90 C 222 99 170 100 128 100 C 86 100 34 99 28 90 Z", VIOD, 0)
    s += LN("M 26 88 C 60 97 100 97 128 97 C 156 97 196 97 230 88", SILV, 4)                 # silver edge of the brim
    s += P(CONE, VIO, 6)
    s += P("M 80 72 C 86 46 98 22 118 6 C 108 28 102 50 100 72 Z", VIO3, 0)                 # a lighter fold
    s += LN("M 176 26 C 196 26 212 34 222 46", VIO3, 3)
    s += LN("M 156 2 Q 166 14 172 26", VIO2, 3)                                                # the crease where it sags
    # a patch stitched over the spot where a spell went off inside it
    s += P("M 192 12 L 204 8 L 208 20 L 196 24 Z", VIO3, 2.5) + LN("M 194 13 L 197 16 M 201 10 L 204 14 M 199 22 L 202 18", INK, 1.5)
    s += CI(TIP[0], TIP[1], 7, SILV, 3.5) + CI(TIP[0] - 2, TIP[1] - 2, 2.2, WHITE, 0)        # silver bell at the tip
    for x, y, r, rot in HAT_STARS: s += P(star(x, y, r, rot=rot), SILV, 2)
    # silver filigree band and the Kirin Tor eye clasp
    s += P(BAND, SILV, 4.5)
    s += LN("M 72 80 Q 128 64 186 80", SILV2, 2)
    for x in (84, 104, 152, 172):
        y = 78 - 8 * (1 - ((x - 128) / 64.0) ** 2)
        s += LN("M %.1f %.1f q 4 -5 8 0 q -4 5 -8 0" % (x - 4, y), SILVD, 1.6)
    s += kirin_eye(128, 72, 1.0)
    return HEAD(s)

def hat_stars():
    """the star runes and the eye, burning brighter (pulsed with ADD)"""
    g = "".join(P(star(x, y, r * 1.5, rot=rot), PINK, 0) for x, y, r, rot in HAT_STARS)
    g = blur(g + CI(128, 72, 12, PINK, 0) + CI(TIP[0], TIP[1], 10, PINK, 0), 4)
    g += "".join(P(star(x, y, r * 0.6, rot=rot), PINKL, 0) for x, y, r, rot in HAT_STARS)
    return HEAD(g + CI(128, 72, 3, PINKL, 0))

# the Bounding Mana sphere orbiting the hat: an ellipse around the brim, tilted a little
ORBIT = (128, 46, 120, 30, -8)   # cx, cy, rx, ry, tilt (head space)
def orbit_pt(a):
    cx, cy, rx, ry, tilt = ORBIT
    x, y = math.cos(a) * rx, math.sin(a) * ry
    t = math.radians(tilt)
    return cx + x * math.cos(t) - y * math.sin(t), cy + x * math.sin(t) + y * math.cos(t)

def orb(x, y, r, ink=3.5):
    return (blur(CI(x, y, r * 1.9, PINK, 0), 4) + CI(x, y, r, PINK, ink) + CI(x + r * 0.15, y + r * 0.2, r * 0.62, PINKL, 0)
            + CI(x - r * 0.35, y - r * 0.35, r * 0.25, WHITE, 0))

def hat_orb(k, front):
    """frame k of the orbit; front frames draw the sphere when it passes in front of the hat, back
    frames (drawn behind the whole cat) when it passes behind"""
    a = math.radians(30 + k * 90)          # sin > 0: the near half of the ellipse
    near = math.sin(a) > 0
    if near != front:
        return HEAD('<rect x="127" y="45" width="2" height="2" fill="#fff" opacity=".03"/>')   # nothing this frame (a faint speck keeps the texture valid)
    x, y = orbit_pt(a)
    r = 14 if near else 10
    trail = ""
    for i in range(1, 7):
        tx, ty = orbit_pt(a - math.radians(i * 9))
        trail += CI(tx, ty, r * (1 - i * 0.12), PINK, 0)
    s = blur(trail, 2.5) + "".join(CI(*orbit_pt(a - math.radians(i * 9)), r * 0.28 * (1 - i * 0.13), PINKL, 0) for i in range(1, 6))
    return HEAD(s + orb(x, y, r))

# ---------------------------------------------------------------- shoulders (body space): runaway construct plates
def pauldron(mask=False):
    cx, cy = SH_C
    dome = "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 30, cy + 10, cx + 30, cy - 34, cx - 6, cy - 34,
        cx - 40, cy - 32, cx - 40, cy + 12, cx - 4, cy + 26, cx + 30, cy + 10)
    if mask: return P(dome, WHITE, 0)
    s = ""
    # a loose spring and a bent bolt sprung out of the plate
    pts = []
    for i in range(61):
        t = i / 60.0 * math.pi * 2 * 4.5
        pts.append((cx - 16 + 7 * math.cos(t) - i * 0.25, cy - 18 - i * 0.78 + 2.6 * math.sin(t)))
    coil = "M " + " L ".join("%.1f %.1f" % q for q in pts)
    s += LN(coil, INK, 7.5) + LN(coil, SILV, 3.5)
    s += CI(pts[-1][0], pts[-1][1] - 3, 4.5, SILV2, 2.5)
    s += P("M %d %d L %d %d L %d %d L %d %d Z" % (cx + 12, cy - 22, cx + 22, cy - 44, cx + 28, cy - 42, cx + 18, cy - 20), STEEL2, 3)
    s += RC(cx + 20, cy - 52, 12, 8, STEEL, 2, 3)
    # the plate: steel with a violet trim band and rivets
    lame = "M %d %d Q %d %d %d %d L %d %d Q %d %d %d %d Z" % (cx - 40, cy + 8, cx - 6, cy + 26, cx + 30, cy + 8, cx + 26, cy + 22, cx - 6, cy + 40, cx - 36, cy + 22)
    s += P(lame, STEEL2, 4.5)
    for i in range(5):
        t = (i + 0.5) / 5
        x = (1 - t) ** 2 * (cx - 36) + 2 * (1 - t) * t * (cx - 6) + t * t * (cx + 26)
        y = (1 - t) ** 2 * (cy + 22) + 2 * (1 - t) * t * (cy + 40) + t * t * (cy + 22)
        s += CI(x, y - 5, 2.2, SILV, 1.5)
    s += P(dome, STEEL, 5)
    s += P("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx - 30, cy - 12, cx - 20, cy - 24, cx + 4, cy - 22, cx - 12, cy - 16, cx - 30, cy - 4), "#d4daea", 0)
    rim = "M %d %d Q %d %d %d %d" % (cx - 40, cy + 8, cx - 6, cy + 26, cx + 30, cy + 8)
    s += LN(rim, INK, 10) + LN(rim, VIO, 6) + LN(rim, VIO3, 1.6)
    seam = "M %d %d Q %d %d %d %d" % (cx - 38, cy - 4, cx - 4, cy - 18, cx + 30, cy - 6)
    s += LN(seam, STEELD, 2.5)
    for i in range(6):
        t = (i + 0.5) / 6
        x = (1 - t) ** 2 * (cx - 38) + 2 * (1 - t) * t * (cx - 6) + t * t * (cx + 30)
        y = (1 - t) ** 2 * (cy + 8) + 2 * (1 - t) * t * (cy + 26) + t * t * (cy + 8)
        s += CI(x, y - 1, 2.4, SILV, 1.6)
    for x, y in ((cx - 32, cy - 14), (cx + 22, cy - 16), (cx - 20, cy + 6), (cx + 18, cy + 2)):
        s += CI(x, y, 2.6, SILV, 1.8)
    # the cracked crystal core in a socket
    kx, ky = cx - 4, cy - 2
    s += CI(kx, ky, 13, STEELD, 4) + CI(kx, ky, 9.5, MANA, 3) + CI(kx + 1, ky + 1, 5.5, MANAL, 0) + CI(kx - 3, ky - 3, 2, WHITE, 0)
    s += "".join(LN(c, VOIDC, 2.5) for c in core_cracks(kx, ky))
    # a crack running out across the plate
    s += LN("M %d %d L %d %d L %d %d L %d %d" % (kx + 12, ky - 4, kx + 18, ky - 8, kx + 21, ky - 4, kx + 27, ky - 9), INK, 2)
    return BOTH(s)

def core_cracks(kx, ky):
    """a star of jagged cracks running out from a chipped spot on the crystal core to its rim"""
    x, y = kx - 2, ky - 1
    return ["M %d %d L %d %d L %d %d" % (x, y, x - 3, y - 4, x - 8, y - 5),
            "M %d %d L %d %d L %d %d L %d %d" % (x, y, x + 3, y + 3, x + 2, y + 6, x + 5, y + 10),
            "M %d %d L %d %d L %d %d" % (x, y, x + 4, y - 3, x + 5, y - 8),
            "M %d %d L %d %d" % (x + 3, y + 3, x + 9, y + 4)]

def pauldron_cores():
    cx, cy = SH_C
    kx, ky = cx - 4, cy - 2
    g = blur(CI(kx, ky, 18, MANA, 0), 5) + blur(CI(kx, ky, 6, MANAL, 0), 2)
    g += "".join(LN(c, WHITE, 1.3) for c in core_cracks(kx, ky))                                # the cracks light up
    g += blur(LN("M %d %d L %d %d L %d %d L %d %d" % (kx + 12, ky - 4, kx + 18, ky - 8, kx + 21, ky - 4, kx + 27, ky - 9), MANA, 4), 2)
    return BOTH(g)

# ---------------------------------------------------------------- robe (body space)
COLLAR = ("M 74 116 Q 98 124 128 126 Q 158 124 182 116 Q 186 128 176 136 Q 156 140 146 152 "
          "Q 136 162 128 172 Q 120 162 110 152 Q 100 140 80 136 Q 70 128 74 116 Z")
RUNE = (128, 186)
def mana_rune(x, y, r, col, w):
    """the mana-drain rune: a ring with four hooks curling inward to a diamond"""
    s = '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="%s"/>' % (x, y, r, col, w)
    for i in range(4):
        a = math.radians(45 + i * 90)
        ox, oy = x + math.cos(a) * r, y + math.sin(a) * r
        ix, iy = x + math.cos(a) * r * 0.42, y + math.sin(a) * r * 0.42
        bx, by = x + math.cos(a + 0.7) * r * 0.75, y + math.sin(a + 0.7) * r * 0.75
        s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (ox, oy, bx, by, ix, iy), col, w)
    s += LN("M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x, y - r * 0.3, x + r * 0.3, y, x, y + r * 0.3, x - r * 0.3, y), col, w * 0.8)
    return s

def robe():
    s = P(BODY_OUT, VIO, 5)
    s += '<defs><clipPath id="dalbody"><path d="%s"/></clipPath></defs>' % BODY_OUT
    inner = ""
    # the robe opens a little at the front onto a darker violet panel with silver edging
    inner += P("M 112 150 L 104 216 L 152 216 L 144 150 Z", VIO2, 0)
    inner += LN("M 112 152 L 104 216", SILV, 3.5) + LN("M 144 152 L 152 216", SILV, 3.5)
    inner += LN("M 86 170 Q 82 194 80 214", VIO2, 3) + LN("M 170 170 Q 174 194 176 214", VIO2, 3)
    inner += RC(50, 204, 156, 14, SILV, 0, 0) + LN("M 50 204 L 206 204", INK, 3)
    for x in range(62, 200, 18): inner += P(star(x, 211, 3.6), VIO, 1.2)
    s += '<g clip-path="url(#dalbody)">%s</g>' % inner
    # silver filigree collar
    s += P(COLLAR, SILV, 4)
    s += LN("M 84 128 Q 104 134 118 150 Q 124 158 128 164", SILVD, 2) + mirror(LN("M 84 128 Q 104 134 118 150 Q 124 158 128 164", SILVD, 2), 128)
    for sx in (-1, 1):
        for (x, y) in ((102, 132), (114, 146)):
            px = 128 + sx * (128 - x)
            s += LN("M %.1f %.1f q %d -6 %d 0 q %d 5 %d -1" % (px, y, sx * 5, sx * 9, sx * -2, sx * -6), SILVD, 1.6)
    s += CI(128, 158, 4, PINK, 2.2)
    # the mana-drain rune on the chest
    x, y = RUNE
    s += CI(x, y, 17, VIOD, 4)
    s += mana_rune(x, y, 12, MANA, 2.6)
    return s

def robe_filigree():
    return P(COLLAR, WHITE, 0)

def robe_rune():
    x, y = RUNE
    return blur(CI(x, y, 22, MANA, 0), 5) + mana_rune(x, y, 12, MANAL, 3) + CI(x, y, 2.5, WHITE, 0)

# ---------------------------------------------------------------- cape (side drapes): torn open on the arcane beyond
def tear_path(side):
    """a jagged rift down the middle of the drape's visible band (between its silver edge and the body),
    about half its width, so violet cloth with star edging shows on both sides"""
    outer = qpts(*DRAPE_EDGE[side], n=10)
    sg = 1 if outer[0][0] < 128 else -1
    body = qpts((76, 116), (54, 160), (60, 214), n=10) if sg > 0 else qpts((180, 116), (202, 160), (196, 214), n=10)
    mid, half = [], []
    for o, b in list(zip(outer, body))[2:-1]:
        x0 = o[0] + sg * 10                                  # just inside the silver edging
        mid.append(((x0 + b[0]) / 2.0, (o[1] + b[1]) / 2.0))
        half.append(abs(b[0] - x0) * 0.25)
    left, right = [], []
    for j, (x, y) in enumerate(mid):
        w = max(2.0, half[j] * (0.5 + 0.5 * math.sin(math.pi * (j + 0.5) / len(mid))))
        jag = (2 if j % 2 else -2)
        left.append((x - w + jag, y + jag * 0.5))
        right.append((x + w + jag, y - jag * 0.5))
    pts = [(mid[0][0], mid[0][1] - 4)] + left[1:] + [(mid[-1][0], mid[-1][1] + 4)] + list(reversed(right[1:]))
    return "M " + " L ".join("%.1f %.1f" % p for p in pts) + " Z"

def cape():
    s = "".join(P(p, VIO, 5) for p in DRAPE_OUT) + "".join(P(p, VIO2, 3) for p in DRAPE_IN)
    for side in DRAPE_EDGE:
        pts = qpts(*side, n=8)
        sg = 1 if pts[0][0] < 128 else -1
        d = "M " + " L ".join("%.1f %.1f" % (x + sg * 6, y) for x, y in pts[1:])
        s += LN(d, INK, 7) + LN(d, SILV, 3.5)
        for x, y in pts[2:7:2]: s += P(star(x + sg * 6, y, 4.5), SILV, 1.6)
    for side in (0, 1):
        t = tear_path(side)
        s += P(t, VOIDC, 3.5)
    return s

def cape_rift():
    return "".join(P(tear_path(sd), WHITE, 0) for sd in (0, 1))

def cape_beam():
    o = "".join(LN(tear_path(sd), PINK, 5) for sd in (0, 1))
    return blur(o, 3) + "".join(LN(tear_path(sd), PINKL, 1.6) for sd in (0, 1))

# ---------------------------------------------------------------- staff (right paw): Dalaran silver overgrown by a fel bough
CRYS = (0, -158)
BUDS = [(-12, -36, -1), (11, -78, 1), (-11, -112, -1)]
def bough_path():
    d = "M 6 30"
    y = 30
    sgn = 1
    while y > -128:
        d += " C %d %d %d %d 0 %d" % (sgn * 14, y - 6, sgn * 14, y - 16, y - 22)
        y -= 22; sgn = -sgn
    return d

def staff():
    s = ""
    # silver shaft and pommel
    s += RC(-5, -136, 10, 176, SILV2, 4, 4) + LN("M -2 -130 L -2 36", WHITE, 2)
    s += CI(0, 42, 7, SILV, 3.5)
    for y in (-14, 10): s += RC(-8, y, 16, 7, SILV, 3, 2.5)
    # the living bough twisting up around it
    s += LN(bough_path(), INK, 10) + LN(bough_path(), WOOD, 6) + LN(bough_path(), WOODL, 1.6)
    # silver crescent claws holding the crystal, overgrown with two curling twigs
    claw = "M -4 -134 Q -26 -142 -22 -176 Q -14 -154 -4 -150 Z"
    s += P(claw, SILV, 3.5) + mirror(P(claw, SILV, 3.5), 0)
    twig = "M 2 -132 C 22 -140 26 -160 14 -178 C 22 -166 20 -150 6 -144"
    s += LN(twig, INK, 7) + LN(twig, WOOD, 3.5)
    twig2 = "M -2 -126 C -24 -128 -34 -146 -28 -160"
    s += LN(twig2, INK, 7) + LN(twig2, WOOD, 3.5)
    s += P("M -28 -160 Q -40 -168 -34 -178 Q -26 -170 -28 -160 Z", FEL, 2.2)
    s += P("M 14 -178 Q 8 -192 18 -194 Q 22 -184 14 -178 Z", FEL, 2.2)
    # the fel crystal
    x, y = CRYS
    s += P("M %d %d L %d %d L %d %d L %d %d L %d %d L %d %d Z" % (x, y - 24, x + 10, y - 12, x + 9, y + 10, x, y + 18, x - 9, y + 10, x - 10, y - 12), FEL, 4)
    s += P("M %d %d L %d %d L %d %d L %d %d Z" % (x, y - 22, x - 8, y - 11, x - 7, y + 8, x, y + 14), FELL, 0)
    s += LN("M %d %d L %d %d" % (x, y - 22, x, y + 16), FEL2, 1.6)
    # little leaves on the bough
    for lx, ly, sg in ((10, 2, 1), (-12, -58, -1), (12, -100, 1)):
        s += P("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (lx, ly, lx + sg * 10, ly - 10, lx + sg * 18, ly - 4, lx + sg * 10, ly + 2, lx, ly), FEL2, 2.2)
    return RHAND(s)

def bud(x, y, sg, k):
    """a bud on the bough: closed, opening, open (with a fel spark inside)"""
    s = LN("M %d %d q %d -2 %d -6" % (x - sg * 4, y + 4, sg * 2, sg * 4), WOOD2, 2.4)
    if k == 0:
        return s + EL(x, y - 3, 4.5, 6.5, FEL2, 2.2, sg * 20)
    if k == 1:
        for a in (-35, 35):
            s += EL(x + math.sin(math.radians(a)) * 4, y - 5, 3.8, 7, FEL, 2, a)
        return s + CI(x, y - 6, 2.4, FELL, 0)
    pet = ""
    for i in range(5):
        a = math.radians(i * 72)
        pet += EL(x + math.sin(a) * 6, y - 4 - math.cos(a) * 6, 3.6, 6, FEL if i % 2 else FELL, 1.8, i * 72)
    return s + pet + CI(x, y - 4, 3.6, FELL, 1.8) + CI(x, y - 4, 1.6, WHITE, 0)

def staff_buds(k):
    return RHAND("".join(bud(x, y, sg, k) for x, y, sg in BUDS))

def staff_glow():
    x, y = CRYS
    return RHAND(blur(EL(x, y - 2, 24, 32, FEL, 0), 6) + blur(EL(x, y - 2, 10, 16, FELL, 0), 3))

# ---------------------------------------------------------------- aura: polymorph sheep
def sheep():
    """a cartoon polymorph sheep (64-unit particle sprite)"""
    wool = [(-6, 2, 13), (6, 0, 12), (-14, -2, 9), (-2, -9, 10), (10, -8, 8), (-12, 9, 8), (4, 10, 9), (14, 5, 8)]
    s = ""
    for lx in (-12, -4, 6, 13):                           # legs
        s += RC(lx - 2.2, 12, 4.4, 10, "#4a3f55", 1.5, 2.2)
    s += "".join(CI(x, y, r, WHITE, 6) for x, y, r in wool)
    s += "".join(CI(x, y, r, WHITE, 0) for x, y, r in wool)
    for x, y, r in ((-8, -4, 4), (4, 4, 4.5), (-12, 8, 3)):
        s += '<path d="M %.1f %.1f a %.1f %.1f 0 0 1 %.1f 0" fill="none" stroke="#e4d8f2" stroke-width="1.6"/>' % (x - r, y, r, r, 2 * r)
    # head
    s += EL(20, -4, 8.5, 10.5, "#4a3f55", 2.6, -25)
    s += EL(13, -11, 5, 2.6, "#4a3f55", 2.2, -35)        # ear
    s += CI(20, -14, 4.2, WHITE, 2) + CI(23, -14, 3.5, WHITE, 0)   # tuft
    s += CI(22.5, -5, 2.8, WHITE, 0) + CI(23.2, -5, 1.5, INK, 0)  # eye
    s += EL(25, 3, 2.2, 1.4, PINK2, 0)                        # nose
    s += P(spark4(-20, -16, 5), PINKL, 1.4)                   # a little arcane twinkle
    return sprite('<g transform="scale(1.05) translate(-1.5 -2)">%s</g>' % s, 64)

def poof():
    """a cartoon cloud puff for the sheep to pop out of: white and pink-white lobes with a soft violet rim
    (64-unit sprite; everything stays inside the box, or the texture would grow and the puff shrink)"""
    lobes = [(-14, 6, 11), (0, 9, 12), (14, 6, 11), (-8, -5, 11), (8, -6, 12), (0, -14, 9), (-20, -2, 7), (21, -1, 7)]
    s = "".join('<circle cx="%d" cy="%d" r="%d" fill="%s" opacity=".4"/>' % (x, y, r + 5, VIO3) for x, y, r in lobes)   # soft violet halo
    s += "".join(CI(x, y, r, VIO3, 4) for x, y, r in lobes)                                # the violet rim
    s += "".join(CI(x, y, r, PINKL if i % 3 == 0 else WHITE, 0) for i, (x, y, r) in enumerate(lobes))
    s += "".join(CI(x - r * 0.3, y - r * 0.35, r * 0.35, WHITE, 0) for x, y, r in lobes[3:6])   # shine on the top lobes
    for x, y, r in ((-14, 8, 5), (0, 11, 5.5), (14, 8, 5)):
        s += '<path d="M %.1f %.1f a %.1f %.1f 0 0 0 %.1f 0" fill="none" stroke="#e6c8f4" stroke-width="1.8"/>' % (x - r, y, r, r, 2 * r)
    s += P(spark4(-18, -14, 5), PINKL, 1.2) + P(spark4(20, -12, 4), WHITE, 1.2)
    return sprite('<g transform="scale(0.88)">%s</g>' % s, 64)

SET = {
    "key": "dalaran", "name": "City of Dalaran", "foreverDungeon": "dalaran", "lua": "CityOfDalaran", "file": "dalaran",
    "about": "City of Dalaran set: Kirin Tor finery with its enchantments going wrong, given whole for finishing the City of Dalaran in WoW: Forever.",
    "preview_fur": "fur_ginger",
    "pieces": [
        {"id": "set_dalaran_hat", "slot": "head", "kind": "head", "art": "dalaran_hat", "name": "Shade's Archmage Hat", "rarity": 5,
         "icon": "INV_Helmet_29", "boss": "Shade of the Archmage", "word": "hat",
         "svg": hat(), "layers": dict(frames(4, lambda k: hat_orb(k, True), "of"), **frames(4, lambda k: hat_orb(k, False), "ob"), stars=hat_stars()),
         "anim": [
             {"kind": "flip", "keys": [K("dalaran_hat", "ob%d" % i) for i in range(1, 5)], "fps": 5, "at": "behind"},
             {"kind": "flip", "keys": [K("dalaran_hat", "of%d" % i) for i in range(1, 5)], "fps": 5, "at": "front"},
             {"kind": "pulse", "key": K("dalaran_hat", "stars"), "a": [0.2, 1.0], "speed": 2.6, "blend": "ADD"},
             {"kind": "particles", "sprite": "a_spark", "n": 4, "box": [300, 20, 400, 80], "vx": [-8, 8], "vy": [-50, -28], "life": [0.9, 1.4],
              "size": [12, 18], "color": PINKC, "blend": "ADD", "sway": 6, "at": "front"},
         ]},
        {"id": "set_dalaran_shoulders", "slot": "shoulder", "kind": "shoulder", "art": "dalaran_shoulders", "name": "Unstable Sentinel Pauldrons", "rarity": 4,
         "icon": "INV_Shoulder_29", "boss": "Unstable Sentinel", "word": "shoulders",
         "svg": pauldron(), "layers": {"cores": pauldron_cores()},
         "anim": [
             {"kind": "pulse", "key": K("dalaran_shoulders", "cores"), "a": [0.1, 1.0], "speed": 3.2, "blend": "ADD", "flicker": True},
             {"kind": "glint", "sprite": "a_spark", "n": 3, "spots": [[110, 270, 170, 300], [342, 270, 402, 300]], "size": [26, 36],
              "gap": [0.2, 0.7], "color": [0.7, 0.9, 1.0], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_dalaran_robe", "slot": "chest", "kind": "chest", "art": "dalaran_robe", "name": "Mana Devourer's Hungering Robe", "rarity": 4,
         "icon": "INV_Chest_Cloth_25", "boss": "Mana Devourer", "word": "robe",
         "svg": robe(), "layers": {"filigree": robe_filigree(), "rune": robe_rune()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K("dalaran_robe", "filigree"), "scale": 80, "vx": 50, "vy": 0, "color": [1.0, 0.92, 1.0], "blend": "ADD", "alpha": 0.8},
             {"kind": "pulse", "key": K("dalaran_robe", "rune"), "a": [0.2, 1.0], "speed": 2.4, "blend": "ADD"},
             {"kind": "particles", "sprite": "a_glow", "n": 4, "box": [120, 350, 150, 410], "vx": [110, 140], "vy": [-8, 8], "life": [0.85, 0.95],
              "size": [32, 42], "grow": -0.5, "color": MANALC, "blend": "ADD", "at": "front"},
             {"kind": "particles", "sprite": "a_glow", "n": 4, "box": [362, 350, 392, 410], "vx": [-140, -110], "vy": [-8, 8], "life": [0.85, 0.95],
              "size": [32, 42], "grow": -0.5, "color": MANALC, "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_dalaran_cape", "slot": "back", "kind": "back", "art": "dalaran_cape", "name": "Anomaly's Rift Cape", "rarity": 4,
         "icon": "INV_Misc_Cape_20", "boss": "Arcane Anomaly", "word": "cape",
         "svg": cape(), "layers": {"rift": cape_rift(), "beam": cape_beam()},
         "anim": [
             {"kind": "scroll", "sprite": "a_nebula", "mask": K("dalaran_cape", "rift"), "scale": 90, "vx": 20, "vy": -6, "color": [0.85, 0.6, 1.0], "blend": "ADD"},
             {"kind": "pulse", "key": K("dalaran_cape", "beam"), "a": [0.3, 0.95], "speed": 1.3, "blend": "ADD"},
         ]},
        {"id": "set_dalaran_staff", "slot": "main", "kind": "weapon", "art": "dalaran_staff", "name": "Fel Ancient's Wildwood Staff", "rarity": 5,
         "icon": "INV_Staff_30", "boss": "Fel Ancient", "word": "staff",
         "svg": staff(), "layers": dict(frames(3, staff_buds), glow=staff_glow()),
         "anim": [
             {"kind": "pulse", "key": K("dalaran_staff", "glow"), "a": [0.25, 0.95], "speed": 2.2, "blend": "ADD"},
             {"kind": "flip", "keys": [K("dalaran_staff", "fl%d" % i) for i in range(1, 4)], "fps": 2.5},
             {"kind": "particles", "sprite": "a_glow", "n": 4, "box": [350, 90, 460, 230], "vx": [-12, 12], "vy": [-32, -16], "life": [1.3, 2.0],
              "size": [18, 26], "color": FELC, "blend": "ADD", "sway": 8, "at": "front"},
         ]},
        {"id": "set_dalaran_aura", "slot": "effect", "kind": "effect", "art": "fx_dalaran_aura", "name": "Enigma's Manamorph", "rarity": 4,
         "icon": "Spell_Nature_Polymorph", "boss": "Arcanic Enigma", "word": "aura", "glow": (0.85, 0.55, 1.0),
         "fx": {"layer": "back", "anim": "pulse"},
         "layers": {"sheep": sheep(), "poof": poof()},
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [0.8, 0.5, 1.0], "a": [0.2, 0.5], "speed": 1.5, "blend": "ADD", "at": "behind"},
             # sheep rise beside the head and shoulders from a little cloud that goes poof where each one starts
             {"kind": "particles", "sprite": "k_fx_dalaran_aura_sheep", "n": 2, "box": [24, 326, 74, 352], "vx": [-6, 6], "vy": [-56, -40], "life": [1.6, 2.2],
              "size": [70, 86], "sway": 7, "fade": 0.3, "at": "front"},
             {"kind": "particles", "sprite": "k_fx_dalaran_aura_sheep", "n": 2, "box": [438, 326, 488, 352], "vx": [-6, 6], "vy": [-56, -40], "life": [1.6, 2.2],
              "size": [70, 86], "sway": 7, "fade": 0.3, "at": "front"},
             {"kind": "glint", "sprite": "k_fx_dalaran_aura_poof", "n": 3, "spots": [[34, 330, 64, 360], [448, 330, 478, 360]], "size": [70, 95], "life": 0.5,
              "gap": [0.2, 0.7], "at": "front"},
             {"kind": "particles", "sprite": "t_sparkle", "n": 6, "box": [30, 120, 482, 470], "vx": [-10, 10], "vy": [-30, -12], "life": [1.0, 1.6],
              "size": [18, 26], "color": [1.0, 0.8, 1.0], "blend": "ADD", "at": "behind"},
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
