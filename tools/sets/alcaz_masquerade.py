"""Alcaz Masquerade set (1.8.x): WoW: Forever's own dungeon, Alcaz Prison. The masquerade and the reveal:
prison iron, jangling jail keys, Defias red and Strashaz naga teal, until the Defias leader Zarla Ober
pulls off her mask and is the black dragon Blazeroar. A torn Defias hood with a dragon eye peeking out of
the split, iron pauldrons hung with jail keys, a cutthroat's dagger vest, naga-fin drapes with pearl
clasps, an interrogation mace stamped with a red rune, and black dragon wings unfurling behind the cat
while Defias masks drift down. Given whole for finishing Alcaz Prison in WoW.
  python3 tools/sets/alcaz_masquerade.py            -> Art/v/k_alcaz_*.tga, Art/alcaz_*.tga, Sets/AlcazMasquerade.lua
  python3 tools/set_preview.py tools/sets/alcaz_masquerade.py <out>   -> animated preview
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: wet prison stone, iron, Defias red, naga teal and pearl, black dragon with molten orange
STONE, STONE2 = "#7c8783", "#56605d"
IRON, IRON2, IRONL, IROND = "#8a929c", "#5d646e", "#c9d0d8", "#3f454d"
DRED, DRED2, DREDL = "#c22a2e", "#86181d", "#ec6a58"
TEAL, TEAL2, TEALL, TEALP = "#1eb3a5", "#0e7570", "#93f2e4", "#5fd9c9"
PEARL, PEARL2 = "#f6f3ea", "#c9e4e2"
BLK, BLK2, BLK3 = "#1f1b21", "#342e37", "#514856"
MOLT, MOLTL, MOLTC = "#ff7a1c", "#ffb84a", "#ffe6a8"
LEATH, LEATH2, LEATHL = "#6e4429", "#4a2c1a", "#8f5c38"
BRASS, BRASS2, BRASSL = "#d6ac4c", "#9c7a2e", "#f4dc92"
RAG, RAG2 = "#8d9aa6", "#66727e"
STEEL, STEELL = "#c3ccd6", "#f2f6fa"

def A(part): return "alcaz_" + part

# a blur whose region is the whole canvas, so a glow is never cut off into a box
WIDEBLUR = ('<defs><filter id="wblur" filterUnits="userSpaceOnUse" x="-400" y="-400" width="1100" height="1100">'
            '<feGaussianBlur stdDeviation="5"/></filter></defs>')
def blur(s): return WIDEBLUR + '<g filter="url(#wblur)">%s</g>' % s

def sprite(inner, S=32):
    """a small particle sprite: the drawing centred in an exact S x S box (faint corner dots fix the crop)"""
    dots = ('<rect x="2" y="2" width="1" height="1" fill="#fff" opacity=".03"/>'
            '<rect x="%d" y="%d" width="1" height="1" fill="#fff" opacity=".03"/>' % (1 + S, 1 + S))
    return '<g transform="translate(%.1f %.1f)">%s</g>%s' % (2 + S / 2.0, 2 + S / 2.0, inner, dots)

def pts_d(pts, close=False):
    return "M " + " L ".join("%.1f %.1f" % p for p in pts) + (" Z" if close else "")

def rot(p, ang, c=(0, 0)):
    a = math.radians(ang)
    x, y = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a))

# ---------------------------------------------------------------- helm: Zarla's torn Defias hood (head space)
EYE = (128, 31)
HOOD = ("M 30 132 Q 14 30 90 14 L 98 26 L 94 34 L 106 40 L 104 48 L 116 52 L 128 60 L 140 52 L 152 48 L 150 40 "
        "L 162 34 L 158 26 L 166 14 Q 242 30 226 132 Q 230 178 196 184 L 60 184 Q 26 178 30 132 Z")
FACE = "M 58 126 Q 60 68 128 64 Q 196 68 198 126 Q 196 172 128 174 Q 60 172 58 126 Z"
HORN_L = "M 100 42 C 66 38 44 20 42 -12 C 58 6 86 10 120 22 Z"
CRACKS_L = ["M 106 32 L 96 30 L 86 27 L 76 22 L 66 16 L 56 6 L 50 -2", "M 86 27 L 82 19", "M 66 16 L 60 16"]

def horn_l():
    s = P(HORN_L, BLK, 0)
    # ridged rings across the horn
    for x, y in ((96, 34), (80, 28), (66, 20), (54, 8)):
        s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x - 4, y + 5, x, y, x + 7, y - 4), BLK3, 2)
    s += P("M 48 -2 Q 42 -6 42 -12 Q 48 -4 54 -2 Z", MOLT, 0)
    s += "".join(LN(d, MOLT, 2.5) for d in CRACKS_L)
    s += LN("M 106 26 Q 74 18 52 -4", "#ffffff", 1.6, .25)
    return s + P(HORN_L, "none", 4.5)

def helm():
    s = horn_l() + mirror(horn_l(), 128)
    # black dragon hide showing through the split in the hood
    hide = "M 84 44 Q 88 6 128 2 Q 168 6 172 44 L 160 66 L 96 66 Z"
    s += P(hide, BLK, 4)
    for x, y in ((106, 48), (150, 48), (116, 58), (140, 58), (128, 50)):
        s += LN("M %d %d Q %d %d %d %d" % (x - 7, y - 2, x, y + 7, x + 7, y - 2), BLK3, 2)
    # the eye socket in the split (the eye itself is the flipbook)
    ex, ey = EYE
    s += P("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (ex - 23, ey, ex, ey - 19, ex + 23, ey, ex, ey + 18, ex - 23, ey), BLK3, 3.5)
    # the Defias hood, torn open at the top
    s += '<path d="%s %s" fill="%s" fill-rule="evenodd" stroke="%s" stroke-width="5" stroke-linejoin="round"/>' % (HOOD, FACE, DRED, INK)
    for d in ("M 50 96 Q 44 130 50 168", "M 206 96 Q 212 130 206 168", "M 74 30 Q 62 46 56 70", "M 182 30 Q 194 46 200 70"):
        s += LN(d, DRED2, 3)
    s += LN("M 44 120 Q 46 70 82 34", DREDL, 2.5, .8)
    # frayed threads at the torn edges
    for x0, y0, x1, y1 in ((98, 28, 106, 24), (106, 42, 114, 38), (116, 54, 120, 46), (158, 28, 150, 24), (150, 42, 142, 38), (140, 54, 136, 46)):
        s += LN("M %d %d L %d %d" % (x0, y0, x1, y1), DREDL, 2)
    # black leather band round the face with brass studs
    s += LN(FACE, BLK2, 8) + LN(FACE, INK, 2.5)
    for a in range(200, 341, 28):
        r = math.radians(a)
        s += CI(128 + math.cos(r) * 70, 120 + math.sin(r) * 56, 3.2, BRASS, 1.8)
    # the masquerade mask she pulled off, hanging by its ribbon at the side of the hood
    s += LN("M 52 112 Q 40 126 40 140", BLK2, 2.5) + masq(38, 156, -10, 1.45)
    return HEAD(s)

def masq(x, y, ang, sc=1.0):
    """a black velvet masquerade mask with Defias red trim and a red feather"""
    g = P("M -20 -2 Q -18 -12 -6 -10 Q 0 -6 6 -10 Q 18 -12 20 -2 Q 18 10 6 8 Q 0 4 -6 8 Q -18 10 -20 -2 Z", BLK2, 3)
    g += LN("M -18 -3 Q -16 -9 -6 -8 Q 0 -4 6 -8 Q 16 -9 18 -3", BRASS, 2.2)
    g += EL(-9, -1, 5, 3.4, DRED, 2) + EL(9, -1, 5, 3.4, DRED, 2) + LN("M -16 -6 Q -10 -10 -4 -8", BLK3, 1.6)
    g += P("M 16 -8 Q 22 -26 30 -30 Q 28 -18 20 -6 Z", DRED, 2.2) + LN("M 18 -8 Q 23 -20 29 -28", DREDL, 1.4)
    return '<g transform="translate(%.1f %.1f) rotate(%.1f) scale(%.2f)">%s</g>' % (x, y, ang, sc, g)

def eye_frame(k):
    """the eye peeking out of the split: Defias eye, turning, dragon slit, blink"""
    ex, ey = EYE
    alm = "M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (ex - 19, ey, ex, ey - 15, ex + 19, ey, ex, ey + 14, ex - 19, ey)
    clip = '<defs><clipPath id="alceye%d"><path d="%s"/></clipPath></defs>' % (k, alm)
    if k == 3:   # blink: the lid shut, a hot seam
        lid = P(alm, BLK2, 3) + LN("M %d %d Q %d %d %d %d" % (ex - 17, ey + 1, ex, ey + 9, ex + 17, ey + 1), MOLT, 3) + LN("M %d %d Q %d %d %d %d" % (ex - 15, ey - 4, ex, ey - 9, ex + 15, ey - 4), BLK3, 2)
        return HEAD(lid)
    if k == 0:   # the Defias eye: white, brown iris, round pupil
        inner = P(alm, "#fbf7ee", 0) + CI(ex + 2, ey + 1, 9.5, "#8a5428", 2) + CI(ex + 2, ey + 1, 4.6, INK, 0) + CI(ex - 1, ey - 3, 2.4, "#ffffff", 0)
        inner += LN("M %d %d Q %d %d %d %d" % (ex - 19, ey - 1, ex, ey - 15, ex + 19, ey - 1), INK, 3.5)
    elif k == 1:  # turning: amber floods the white, the pupil narrows
        inner = P(alm, MOLTC, 0) + CI(ex + 1, ey + 1, 11.5, MOLT, 2) + EL(ex + 1, ey + 1, 3.4, 9, INK, 0) + CI(ex - 4, ey - 4, 2.4, "#ffffff", 0)
    else:        # the dragon's eye: molten orange with a slit
        inner = P(alm, MOLTL, 0) + EL(ex, ey + 1, 16, 11, MOLT, 0) + EL(ex, ey + 1, 2.4, 13, INK, 0) + CI(ex - 6, ey - 4, 2.4, "#ffffff", 0)
        inner += LN("M %d %d L %d %d M %d %d L %d %d" % (ex - 13, ey - 5, ex - 5, ey - 1, ex + 13, ey - 5, ex + 5, ey - 1), "#e0441a", 1.8)
    return HEAD(clip + '<g clip-path="url(#alceye%d)">%s</g>' % (k, inner) + P(alm, "none", 3))

def helm_cracks():
    """white crack lines in the horns: the mask the fire tile scrolls in"""
    s = "".join(LN(d, "#ffffff", 6) for d in CRACKS_L)
    return HEAD(s + mirror(s, 128))

def helm_glow():
    ex, ey = EYE
    return HEAD(blur(EL(ex, ey, 30, 22, MOLT, 0)))

# ---------------------------------------------------------------- shoulders: Wrex's keyring pauldrons (body space)
RING = (36, 160)
def dome_path():
    cx, cy = SH_C
    return "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 30, cy + 8, cx + 26, cy - 26, cx - 4, cy - 26,
        cx - 40, cy - 22, cx - 42, cy + 12, cx - 6, cy + 26, cx + 30, cy + 8)

def pauldron():
    cx, cy = SH_C
    dome = dome_path()
    s = '<defs><clipPath id="alcdome"><path d="%s"/></clipPath></defs>' % dome
    # a lower lame under the dome
    lame = "M %d %d Q %d %d %d %d L %d %d Q %d %d %d %d Z" % (cx - 44, cy + 4, cx - 8, cy + 30, cx + 28, cy + 10, cx + 26, cy + 20, cx - 8, cy + 40, cx - 46, cy + 16)
    s += P(lame, IRON2, 4)
    for t in (0.2, 0.5, 0.8):
        x, y = cx - 44 + t * 70, cy + 14 + math.sin(t * math.pi) * 14
        s += CI(x, y, 2.4, IRONL, 1.5)
    s += P(dome, IRON, 5)
    band = '<g clip-path="url(#alcdome)"><path d="M %d %d Q %d %d %d %d L %d %d Q %d %d %d %d Z" fill="%s"/></g>' % (
        cx - 50, cy - 4, cx - 6, cy - 22, cx + 40, cy - 4, cx + 40, cy + 8, cx - 6, cy - 10, cx - 50, cy + 8, DRED)
    s += band
    s += '<g clip-path="url(#alcdome)">%s</g>' % (LN("M %d %d Q %d %d %d %d" % (cx - 50, cy - 4, cx - 6, cy - 22, cx + 40, cy - 4), INK, 2.5)
        + LN("M %d %d Q %d %d %d %d" % (cx - 50, cy + 8, cx - 6, cy - 10, cx + 40, cy + 8), INK, 2.5))
    s += P(dome, "none", 5)
    s += LN("M %d %d Q %d %d %d %d" % (cx - 30, cy - 12, cx - 20, cy - 22, cx - 2, cy - 22), IRONL, 3, .9)
    # rivets round the rim
    for i in range(7):
        t = (i + 0.5) / 7.0
        a = math.radians(200 + t * 150)
        s += CI(cx - 6 + math.cos(a) * 34, cy + 4 + math.sin(a) * 24, 2.8, IRONL, 1.8)
    # the iron shackle the key ring hangs from
    rx, ry = RING
    s += P("M %d %d L %d %d L %d %d L %d %d Z" % (rx - 4, ry - 26, rx + 5, ry - 26, rx + 3, ry - 12, rx - 3, ry - 12), IROND, 2.5)
    return BOTH(s)

def key(x, y, ang, L=30, bit=0):
    """one big jail key hanging from the ring at (x, y), turned by ang (0 = straight down)"""
    g = CI(0, 7, 7.5, BRASS, 3) + CI(0, 7, 3, INK, 0)
    g += RC(-3, 13, 6, L - 10, BRASS, 2, 2.8)
    if bit % 2 == 0:
        g += P("M 2 %d L 12 %d L 12 %d L 8 %d L 8 %d L 2 %d Z" % (L - 8, L - 8, L + 1, L + 1, L - 3, L - 3), BRASS, 2.6)
    else:
        g += P("M 2 %d L 12 %d L 12 %d L 9 %d L 9 %d L 5 %d L 5 %d L 2 %d Z" % (L - 9, L - 9, L - 2, L - 2, L - 5, L - 5, L + 1, L + 1), BRASS, 2.6)
    g += LN("M -1 15 L -1 %d" % (L - 4), BRASSL, 1.6) + LN("M -4 4 Q -3 1 0 0", BRASSL, 1.6)
    return '<g transform="translate(%.1f %.1f) rotate(%.1f)">%s</g>' % (x, y, ang, g)

def keyring(k):
    """the ring of jail keys, swung to one side, the middle, then the other"""
    rx, ry = RING
    swing = (-18, 0, 18)[k]
    s = ""
    for i, (a, L) in enumerate(((-30, 28), (2, 34), (32, 26))):
        ang = a + swing + (i - 1) * (k - 1) * 4
        px, py = rot((0, 7), ang)
        s += key(rx + px, ry + py, ang, L, i)
    s += '<circle cx="%d" cy="%d" r="8" fill="none" stroke="%s" stroke-width="6.5"/>' % (rx, ry, INK)
    s += '<circle cx="%d" cy="%d" r="8" fill="none" stroke="%s" stroke-width="3"/>' % (rx, ry, IRONL)
    return BOTH(s)

# ---------------------------------------------------------------- chest: Katerina's cutthroat vest (body space)
# the visible chest is the band under the head (y 126-168), the middle and the waist; the paws cover the rest
STRAP_A = ((84, 124), (176, 182))
STRAP_B = ((172, 124), (80, 182))
CROSS = (128, 153)
def lerp(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
DAGGERS = [(lerp(*STRAP_A, t=0.2), -32), (lerp(*STRAP_B, t=0.2), 32)]
DAGGER_BLADE = "M -4.5 2 L 4.5 2 L 4 22 L 0 32 L -4 22 Z"

def dagger(x, y, tilt):
    g = RC(-3.5, -16, 7, 14, BLK2, 2, 2.6) + LN("M -3 -12 L 3 -10 M -3 -7 L 3 -5", BLK3, 1.5)
    g += CI(0, -18, 4, BRASS, 2.2)
    g += RC(-10, -3, 20, 6, BRASS, 2.5, 2.6)
    g += P(DAGGER_BLADE, STEEL, 2.6) + LN("M 1 5 L 1 24", STEELL, 1.8)
    return '<g transform="translate(%.1f %.1f) rotate(%.1f)">%s</g>' % (x, y, tilt, g)

def strap(a, b):
    d = "M %.1f %.1f L %.1f %.1f" % (a + b)
    return LN(d, INK, 13) + LN(d, LEATH2, 9) + LN(d, LEATHL, 1.5, .7)

def vest():
    s = P(BODY_OUT, LEATH, 5)
    s += '<defs><clipPath id="alcbody"><path d="%s"/></clipPath></defs>' % BODY_OUT
    inner = ""
    # stitched side panels and the red-trimmed opening down the middle
    for x in (84, 172):
        inner += LN("M %d 130 Q %d 170 %d 206" % (x, x + (6 if x < 128 else -6), x), LEATH2, 2.2)
    inner += P("M 118 120 L 128 214 L 138 120 Z", DRED, 0)
    inner += LN("M 118 120 L 124 214 M 138 120 L 132 214", DREDL, 5) + LN("M 118 120 L 124 214 M 138 120 L 132 214", INK, 2.2)
    for y in (176, 190, 204): inner += CI(128, y, 2.6, BRASS, 1.6)
    s += '<g clip-path="url(#alcbody)">%s</g>' % inner
    # the Defias red neckerchief under the chin
    s += P("M 98 122 Q 128 134 158 122 L 140 146 Q 128 152 116 146 Z", DRED, 4)
    s += LN("M 104 126 Q 128 136 152 126", DREDL, 2)
    s += strap(*STRAP_A) + strap(*STRAP_B)
    for (x, y), tilt in DAGGERS:
        s += dagger(x, y, tilt)
    # brass buckle where the bandoliers cross
    cx, cy = CROSS
    s += RC(cx - 11, cy - 10, 22, 20, BRASS, 3, 3.5) + RC(cx - 6, cy - 5, 12, 10, LEATH2, 1.5, 2) + LN("M %d %d L %d %d" % (cx, cy - 5, cx, cy + 5), BRASSL, 2)
    # the mop-rag sash, knotted at the hip with ragged ends
    s += P("M 59 194 Q 128 206 197 194 L 198 212 Q 128 222 58 212 Z", RAG, 4)
    s += LN("M 64 200 Q 128 212 192 200", RAG2, 2) + LN("M 80 207 L 84 212 M 104 209 L 106 215 M 150 209 L 148 215", RAG2, 2)
    s += P("M 166 194 L 188 192 L 192 212 L 168 216 Z", RAG, 3.5) + LN("M 172 198 L 184 208", RAG2, 2)
    s += P("M 170 212 L 164 222 L 171 220 L 173 225 L 180 214 Z", RAG, 3)
    s += P("M 182 211 L 187 222 L 191 218 L 196 222 L 192 208 Z", RAG2, 3)
    for x, y in ((92, 204), (140, 208), (176, 200)): s += EL(x, y, 4, 2.5, RAG2, 0)
    return s

def vest_mask():
    """the steel and brass: where the shine sweeps"""
    s = ""
    for (x, y), tilt in DAGGERS:
        s += '<g transform="translate(%.1f %.1f) rotate(%.1f)">%s</g>' % (x, y, tilt, P(DAGGER_BLADE, "#ffffff", 0) + RC(-10, -3, 20, 6, "#ffffff", 2.5, 0))
    cx, cy = CROSS
    s += RC(cx - 11, cy - 10, 22, 20, "#ffffff", 3, 0)
    return s

def dagger_spots():
    """glint boxes along each blade, in the 512 canvas"""
    out = []
    for (x, y), tilt in DAGGERS:
        a = math.radians(tilt)
        mx, my = x - math.sin(a) * 16, y + math.cos(a) * 16
        out.append([(mx - 8) * 2, (my + 16 - 10) * 2, (mx + 8) * 2, (my + 16 + 10) * 2])
    return out

# ---------------------------------------------------------------- cape: Ca'zass' tidecrest drapes
PEARLS = [(46, 140), (38, 182)]
def fin(side):
    """a webbed naga fin along one drape's outer edge: long spines and scalloped membrane"""
    pts = qpts(*side, n=8)
    sg = -1 if pts[0][0] < 128 else 1
    base = pts[1:-1]
    tips = []
    for i, (x, y) in enumerate(base):
        L = 20 + i * 2.5
        ang = math.radians(sg * (70 + i * 14))
        tips.append((x + math.sin(ang) * L, y - math.cos(ang) * L))
    mem = "M %.1f %.1f L %.1f %.1f" % (base[0] + tips[0])
    for i in range(1, len(tips)):
        p, t, b = tips[i - 1], tips[i], base[i]
        mx, my = (p[0] + t[0]) / 2, (p[1] + t[1]) / 2
        mem += " Q %.1f %.1f %.1f %.1f" % (mx + (b[0] - mx) * 0.4, my + (b[1] - my) * 0.4, t[0], t[1])
    mem += " L %.1f %.1f" % pts[-1]
    mem += " L " + " L ".join("%.1f %.1f" % p for p in reversed(base)) + " Z"
    s = P(mem, TEALP, 4)
    for b, t in zip(base, tips):
        s += LN("M %.1f %.1f L %.1f %.1f" % (b + t), TEAL2, 3)
        s += CI(t[0], t[1], 2.6, PEARL, 1.6)
    return s

def cape():
    s = ""
    for side in DRAPE_EDGE: s += fin(side)
    s += "".join(P(p, TEAL, 5) for p in DRAPE_OUT) + "".join(P(p, TEAL2, 3) for p in DRAPE_IN)
    # naga scales on the drapes
    for side in DRAPE_EDGE:
        pts = qpts(*side, n=7)
        sg = 1 if pts[0][0] < 128 else -1
        for j, (x, y) in enumerate(pts[1:-1]):
            for o in (12, 24):
                cx, cy = x + sg * o, y + (6 if o == 24 else 0)
                s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (cx - 5, cy - 2, cx, cy + 5, cx + 5, cy - 2), TEALL, 2)
    # pearl clasps in brass shell settings
    one = ""
    for x, y in PEARLS:
        one += P("M %d %d L %d %d L %d %d L %d %d Z" % (x - 13, y, x, y - 13, x + 13, y, x, y + 13), BRASS, 3.5)
        one += CI(x, y, 8, PEARL, 3) + CI(x - 2.5, y - 2.5, 2.6, "#ffffff", 0) + EL(x + 1.5, y + 2.5, 4.5, 2.5, PEARL2, 0)
    return s + BOTH(one)

def cape_pearls():
    one = "".join(blur(CI(x, y, 11, TEALP, 0)) + CI(x, y, 4, "#d8fff8", 0) for x, y in PEARLS)
    return BOTH(one)

# ---------------------------------------------------------------- weapon: the Questioner's fingerbreaker (right paw)
RUNE = "M 0 -142 L 12 -124 L 0 -106 L -12 -124 Z M 0 -142 L 0 -106 M -7 -132 L 7 -116"
def mace():
    s = RC(-5, -104, 10, 136, LEATH, 3, 4)
    for y in (-80, -50, -20, 8):
        s += RC(-7, y, 14, 7, IRON2, 2, 2.6)
    s += LN("M -1 -96 L -1 28", LEATHL, 1.8)
    s += CI(0, 36, 7, IRON, 3.5) + CI(0, 36, 2.5, IRONL, 0)
    s += RC(-13, -108, 26, 10, IRON2, 2, 3.5)
    # the square head: a heavy iron block with a stamp face
    s += P("M -28 -150 L 28 -150 L 30 -98 L -30 -98 Z", IRON, 5)
    s += P("M -20 -143 L 20 -143 L 21 -105 L -21 -105 Z", IROND, 3)
    s += LN("M -24 -146 L 24 -146", IRONL, 2.5, .9)
    for x, y in ((-24, -145), (24, -145), (-25, -103), (25, -103)):
        s += CI(x, y, 2.8, IRONL, 1.8)
    # square studs on the top and sides
    for x, y, w, h in ((-22, -160, 12, 10), (10, -160, 12, 10), (-38, -134, 10, 12), (28, -134, 10, 12)):
        s += RC(x, y, w, h, IRON2, 2, 3)
    s += LN(RUNE, "#5a0e12", 4)
    return RHAND(s)

def mace_rune():
    return RHAND(blur(LN(RUNE, "#ff2a20", 10)) + LN(RUNE, "#ff5a40", 4.5) + LN(RUNE, "#ffd0c0", 1.6))

# ---------------------------------------------------------------- aura: Blazeroar's unmasking
W_ROOT = (100, 124)
W_FOLD = {"wrist": (78, 30), "thumb": (86, 14), "tips": [(66, 90), (70, 130), (82, 160), (96, 182)], "base": (104, 190)}
W_OPEN = {"wrist": (30, -2), "thumb": (40, -12), "tips": [(12, 64), (12, 120), (24, 168), (56, 202)], "base": (106, 198)}

def wing(s_):
    L = lambda a, b: (a[0] + (b[0] - a[0]) * s_, a[1] + (b[1] - a[1]) * s_)
    w = L(W_FOLD["wrist"], W_OPEN["wrist"]); th = L(W_FOLD["thumb"], W_OPEN["thumb"])
    tips = [L(a, b) for a, b in zip(W_FOLD["tips"], W_OPEN["tips"])]
    base = L(W_FOLD["base"], W_OPEN["base"])
    d = "M %.1f %.1f L %.1f %.1f L %.1f %.1f" % (W_ROOT + w + tips[0])
    for i in range(1, len(tips)):
        p, t = tips[i - 1], tips[i]
        mx, my = (p[0] + t[0]) / 2, (p[1] + t[1]) / 2
        cx, cy = mx + (w[0] - mx) * 0.3, my + (w[1] - my) * 0.3
        d += " Q %.1f %.1f %.1f %.1f" % (cx, cy, t[0], t[1])
    d += " Q %.1f %.1f %.1f %.1f Z" % ((tips[-1][0] + base[0]) / 2 + 4, (tips[-1][1] + base[1]) / 2 - 10, base[0], base[1])
    s = blur(LN(d, "#ff5a14", 9)) + P(d, BLK2, 0)
    # veins of molten light through the black membrane
    for t in tips:
        s += LN("M %.1f %.1f L %.1f %.1f" % (w + t), "#c2461a", 4) + LN("M %.1f %.1f L %.1f %.1f" % (w + t), MOLT, 1.6)
    s += LN("M %.1f %.1f L %.1f %.1f" % (W_ROOT + w), BLK3, 7) + LN("M %.1f %.1f L %.1f %.1f" % (W_ROOT + w), MOLT, 2)
    # a hooked thumb claw
    s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (w[0] - 4, w[1], th[0] - 6, th[1] + 4, th[0], th[1], th[0] - 1, th[1] + 8, w[0] + 4, w[1]), BLK3, 0)
    s += LN(d, MOLTL, 2.2) + CI(w[0], w[1], 4.5, MOLT, 0)
    return s

def aura_wings(k):
    s = wing((0.35, 0.68, 1.0)[k])
    return s + mirror(s, 128)

def mask_sprite():
    g = LN("M -13 -1 Q -16 4 -14 11 M 13 -1 Q 16 4 14 11", DRED2, 2.2)
    g += P("M -14 -1 Q -13 -9 -4 -8 Q 0 -5 4 -8 Q 13 -9 14 -1 Q 13 8 4 7 Q 0 3 -4 7 Q -13 8 -14 -1 Z", DRED, 2.6)
    g += EL(-6.5, -1, 3.6, 2.4, INK, 0) + EL(6.5, -1, 3.6, 2.4, INK, 0) + LN("M -11 -4 Q -8 -7 -3 -6", DREDL, 1.4)
    return sprite(g, S=32)

EMBERS = {"kind": "particles", "sprite": "a_ember", "blend": "ADD", "color": [1.0, 0.62, 0.25], "color2": [0.95, 0.2, 0.08]}

SET = {
    "key": "alcaz", "name": "Alcaz Masquerade", "foreverDungeon": "alcaz", "lua": "AlcazMasquerade", "file": "alcaz_masquerade",
    "about": "Alcaz Masquerade set: prison iron, jail keys, Defias red and naga teal, until the Defias leader unmasks as a black dragon, given whole for finishing Alcaz Prison in WoW.",
    "preview_fur": "fur_silver",
    "pieces": [
        {"id": "set_alcaz_mask", "slot": "head", "kind": "head", "art": A("mask"), "name": "Zarla's Masquerade Mask", "rarity": 5,
         "icon": "INV_Misc_Bandana_03", "boss": "Blazeroar", "word": "mask",
         "svg": helm(), "layers": dict({"fl%d" % (k + 1): eye_frame(k) for k in range(4)}, cracks=helm_cracks(), glow=helm_glow()),
         "anim": [
             {"kind": "pulse", "key": K(A("mask"), "glow"), "a": [0.2, 0.8], "speed": 1.6, "blend": "ADD"},
             {"kind": "flip", "keys": [K(A("mask"), "fl%d" % i) for i in range(1, 5)], "fps": 2.5},
             {"kind": "scroll", "sprite": "a_firetile", "mask": K(A("mask"), "cracks"), "scale": 80, "vx": 6, "vy": -30, "color": [1.0, 0.55, 0.25], "blend": "ADD", "alpha": 0.9},
             dict(EMBERS, n=4, box=[130, 10, 382, 80], vx=[-10, 10], vy=[-60, -35], life=[0.8, 1.4], size=[9, 15], sway=6, at="front"),
         ]},
        {"id": "set_alcaz_shoulders", "slot": "shoulder", "kind": "shoulder", "art": A("shoulders"), "name": "Wrex's Keyring Pauldrons", "rarity": 4,
         "icon": "INV_Shoulder_09", "boss": "Overseer Wrex", "word": "shoulders",
         "svg": pauldron(), "layers": {"fl%d" % (k + 1): keyring(k) for k in range(3)},
         "anim": [
             {"kind": "flip", "keys": [K(A("shoulders"), "fl%d" % i) for i in (1, 2, 3, 2)], "fps": 6},
             {"kind": "glint", "sprite": "t_sparkle", "n": 2, "spots": [[44, 350, 104, 420], [408, 350, 468, 420]], "size": [16, 24],
              "gap": [0.4, 1.2], "at": "front"},
         ]},
        {"id": "set_alcaz_vest", "slot": "chest", "kind": "chest", "art": A("vest"), "name": "Katerina's Cutthroat Vest", "rarity": 4,
         "icon": "INV_Chest_Chain_15", "boss": "Katerina the Cleaner", "word": "vest",
         "svg": vest(), "layers": {"mask": vest_mask()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("vest"), "mask"), "scale": 80, "vx": 50, "vy": 0, "color": [0.9, 0.95, 1.0], "blend": "ADD", "alpha": 0.9},
             {"kind": "glint", "sprite": "a_spark", "n": 2, "spots": dagger_spots(),
              "size": [16, 26], "gap": [0.3, 1.0], "color": [0.9, 0.95, 1.0], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_alcaz_cape", "slot": "back", "kind": "back", "art": A("cape"), "name": "Ca'zass' Tidecrest Drape", "rarity": 4,
         "icon": "INV_Misc_Cape_05", "boss": "Tidemistress Ca'zass", "word": "cape",
         "svg": cape(), "layers": {"pearls": cape_pearls()},
         "anim": [
             {"kind": "pulse", "key": K(A("cape"), "pearls"), "a": [0.15, 0.8], "speed": 2.0, "blend": "ADD"},
             {"kind": "particles", "sprite": "a_spark", "n": 4, "box": [20, 280, 70, 420], "vx": [-200, -140], "vy": [-14, 14], "life": [0.4, 0.7],
              "size": [14, 22], "color": [0.55, 0.95, 1.0], "blend": "ADD", "at": "behind"},
             {"kind": "particles", "sprite": "a_spark", "n": 4, "box": [442, 280, 492, 420], "vx": [140, 200], "vy": [-14, 14], "life": [0.4, 0.7],
              "size": [14, 22], "color": [0.55, 0.95, 1.0], "blend": "ADD", "at": "behind"},
         ]},
        {"id": "set_alcaz_mace", "slot": "main", "kind": "weapon", "art": A("mace"), "name": "Questioner's Fingerbreaker", "rarity": 5,
         "icon": "INV_Hammer_04", "boss": "The Questioner", "word": "mace",
         "svg": mace(), "layers": {"rune": mace_rune()},
         "anim": [
             {"kind": "pulse", "key": K(A("mace"), "rune"), "a": [0.2, 1.0], "speed": 2.2, "blend": "ADD"},
             {"kind": "particles", "sprite": "a_wisp", "n": 4, "box": [330, 300, 380, 360], "vx": [12, 22], "vy": [-110, -85], "life": [1.0, 1.4],
              "size": [48, 66], "grow": -0.6, "color": [1.0, 0.22, 0.16], "blend": "ADD", "alpha": 1.0},
             {"kind": "glint", "sprite": "a_spark", "n": 1, "spots": [[360, 160, 430, 220]], "size": [16, 24], "gap": [0.6, 1.6],
              "color": [1.0, 0.85, 0.8], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_alcaz_aura", "slot": "effect", "kind": "effect", "art": "fx_alcaz_aura", "name": "Blazeroar's Unmasking", "rarity": 4,
         "icon": "INV_Misc_Head_Dragon_Black", "boss": "Zarla Ober", "word": "aura", "glow": (1.0, 0.5, 0.2),
         "fx": {"layer": "back", "anim": "flicker"},
         "layers": dict({"fl%d" % (k + 1): aura_wings(k) for k in range(3)}, mask=mask_sprite()),
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [1.0, 0.35, 0.12], "a": [0.25, 0.6], "speed": 1.3, "blend": "ADD", "at": "behind"},
             {"kind": "flip", "keys": [K("fx_alcaz_aura", "fl%d" % i) for i in (1, 2, 3, 2)], "fps": 3, "at": "behind"},
             dict(EMBERS, n=6, box=[60, 280, 452, 470], vx=[-12, 12], vy=[-80, -45], life=[1.4, 2.2], size=[13, 21], sway=8, at="front"),
             {"kind": "particles", "sprite": "k_fx_alcaz_aura_mask", "n": 2, "box": [60, 0, 452, 60], "vx": [-14, 14], "vy": [50, 75],
              "life": [4.0, 5.5], "size": [52, 64], "spin": [-1.2, 1.2], "sway": 14, "at": "front"},
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
