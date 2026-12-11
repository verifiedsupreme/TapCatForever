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
RAG, RAG2, RAGD = "#cfc6a8", "#a3987a", "#7d7358"   # a dingy mop rag, cream gone khaki, with damp streaks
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
EYE = (128, 30)
HOOD = ("M 30 132 Q 14 30 90 14 L 98 26 L 94 34 L 106 40 L 104 48 L 116 52 L 128 60 L 140 52 L 152 48 L 150 40 "
        "L 162 34 L 158 26 L 166 14 Q 242 30 226 132 Q 230 178 196 184 L 60 184 Q 26 178 30 132 Z")
FACE = "M 58 126 Q 60 68 128 64 Q 196 68 198 126 Q 196 172 128 174 Q 60 172 58 126 Z"
# the left dragon horn: its root is in the torn split (x 100-118), it sweeps back and out over the hood
# and curls up at the tip (the canvas ends at head y -12, so the horns sweep sideways, not up like ears)
HORN_L = ("M 102 34 C 80 30 58 28 44 18 C 36 12 32 2 30 -9 "
          "C 38 -1 44 6 54 10 C 70 14 96 8 122 14 Z")
CRACKS_L = ["M 113 22 L 104 21 L 96 23 L 88 21", "M 96 23 L 93 29",
            "M 76 20 L 68 19 L 60 16", "M 68 19 L 66 25"]

def horn_l():
    s = P(HORN_L, BLK, 0)
    # ridged rings across the horn
    for x, t, b in ((98, 11, 32), (84, 13, 30), (70, 14, 28), (58, 11, 25), (46, 4, 18)):
        s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x + 1, t + 1, x - 3, (t + b) / 2.0, x + 1, b - 1), BLK3, 2)
    # a hot rim underneath and a cool sheen on top, so the black horn keeps its shape on a dark background
    s += LN("M 100 32 C 80 28 60 26 46 18", "#c2461a", 1.8, .8)
    s += LN("M 118 14 C 96 9 72 13 56 9 C 46 5 40 0 34 -4", "#8a8092", 1.6, .55)
    s += "".join(LN(d, MOLT, 3.6) for d in CRACKS_L)
    s += LN(CRACKS_L[0], MOLTC, 1.2, .8) + LN(CRACKS_L[2], MOLTC, 1.2, .8)
    return s + P(HORN_L, "none", 4.5)

def helm_horns():
    """the horns as their own layer, so the cel shading does not grey them: they stay black. The black cap
    of hide between them is here too (in the main drawing its top edge would get the grey cel rim)"""
    s = horn_l()
    cap = P("M 86 19 Q 88 4 128 0 Q 168 4 170 19 L 150 17 Q 128 8 106 17 Z", BLK, 0) + LN("M 86 19 Q 88 4 128 0 Q 168 4 170 19", INK, 4)
    return HEAD(cap + s + mirror(s, 128))

def brow_mask():
    """Zarla's Defias masquerade mask, red velvet with gold trim, pushed up onto the brow and to one side"""
    body = ("M -52 -6 Q -50 -24 -26 -21 Q -8 -19 0 -11 Q 8 -19 26 -21 Q 50 -24 52 -6 "
            "Q 52 14 28 16 Q 9 17 0 7 Q -9 17 -28 16 Q -52 14 -52 -6 Z")
    hole = lambda sx: ("M %d -3 Q %d -13 %d -11 Q %d -9 %d -1 Q %d 7 %d 7 Q %d 5 %d -3 Z"
                       % (sx * 9, sx * 18, sx * 38, sx * 44, sx * 42, sx * 30, sx * 22, sx * 10, sx * 9))
    holes = hole(-1) + " " + hole(1)
    g = '<path d="%s %s" fill="%s" fill-rule="evenodd" stroke="%s" stroke-width="4.5" stroke-linejoin="round"/>' % (body, holes, "#a81d26", INK)
    g += '<defs><clipPath id="alcmask"><path d="%s %s" clip-rule="evenodd"/></clipPath></defs>' % (body, holes)
    # velvet: a darker fold along the bottom, a soft sheen on top
    g += '<g clip-path="url(#alcmask)">%s%s</g>' % (LN("M -52 12 Q -26 20 0 10 Q 26 20 52 12", DRED2, 9),
                                                     LN("M -44 -14 Q -30 -20 -12 -16 M 12 -16 Q 30 -20 44 -14", DRED, 4, .9))
    # gold trim round the top edge and the eye holes, and a gold flourish on the bridge
    g += LN("M -48 -8 Q -46 -20 -26 -18 Q -8 -16 0 -8 Q 8 -16 26 -18 Q 46 -20 48 -8", BRASS, 2.6)
    g += LN(holes, BRASS, 2.4) + LN(holes, INK, 1.2)
    g += P("M 0 -9 L 4 -3 L 0 3 L -4 -3 Z", BRASS, 2) + CI(-50, -7, 3, BRASS, 1.8) + CI(50, -7, 3, BRASS, 1.8)
    # the tie that has come loose on the peeled side, and a small red feather
    g += P("M 44 -18 Q 54 -36 66 -40 Q 62 -26 52 -14 Z", DRED, 2.6) + LN("M 48 -16 Q 55 -30 64 -38", DREDL, 1.4)
    return g

def helm():
    # black dragon hide showing through the split in the hood
    hide = "M 84 44 Q 88 4 128 0 Q 168 4 172 44 L 160 66 L 96 66 Z"
    s = P(hide, BLK, 4)
    for x, y in ((106, 48), (150, 48), (116, 58), (140, 58), (128, 52)):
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
    # the masquerade mask, pushed up off her eyes: it leaves the bottom of the split covered and the eye looks out above it
    s += '<g transform="translate(136 76) rotate(-11)">%s</g>' % brow_mask()
    return HEAD(s)

EYE_ALM = "M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (EYE[0] - 19, EYE[1], EYE[0], EYE[1] - 15, EYE[0] + 19, EYE[1], EYE[0], EYE[1] + 14, EYE[0] - 19, EYE[1])
def eye_frame(k):
    """the eye peeking out of the split: 0 the Defias eye, 1 turning amber, 2 the dragon's slit"""
    ex, ey = EYE
    alm = EYE_ALM
    clip = '<defs><clipPath id="alceye%d"><path d="%s"/></clipPath></defs>' % (k, alm)
    if k == 0:   # the Defias eye: white, brown iris, round pupil
        inner = P(alm, "#fbf7ee", 0) + CI(ex + 2, ey + 1, 9.5, "#8a5428", 2) + CI(ex + 2, ey + 1, 4.6, INK, 0) + CI(ex - 1, ey - 3, 2.4, "#ffffff", 0)
        inner += LN("M %d %d Q %d %d %d %d" % (ex - 19, ey - 1, ex, ey - 15, ex + 19, ey - 1), INK, 3.5)
    elif k == 1:  # turning: amber floods the white, the pupil narrows
        inner = P(alm, MOLTC, 0) + CI(ex + 1, ey + 1, 11.5, MOLT, 2) + EL(ex + 1, ey + 1, 3.4, 9, INK, 0) + CI(ex - 4, ey - 4, 2.4, "#ffffff", 0)
    else:        # the dragon's eye: molten orange with a slit
        inner = P(alm, MOLTL, 0) + EL(ex, ey + 1, 16, 11, MOLT, 0) + EL(ex, ey + 1, 2.4, 13, INK, 0) + CI(ex - 6, ey - 4, 2.4, "#ffffff", 0)
        inner += LN("M %d %d L %d %d M %d %d L %d %d" % (ex - 13, ey - 5, ex - 5, ey - 1, ex + 13, ey - 5, ex + 5, ey - 1), "#e0441a", 1.8)
    return HEAD(clip + '<g clip-path="url(#alceye%d)">%s</g>' % (k, inner) + P(alm, "none", 3))

def eye_none():
    """an empty frame (one faint dot on the eye) for the flipbook that only shows the amber eye now and then"""
    return HEAD('<rect x="%d" y="%d" width="2" height="2" fill="#fff" opacity=".03"/>' % EYE)

def helm_cracks():
    """white crack lines in the horns: the mask the fire tile scrolls in"""
    s = "".join(LN(d, "#ffffff", 6) for d in CRACKS_L)
    return HEAD(s + mirror(s, 128))

def helm_glow():
    ex, ey = EYE
    return HEAD(blur(EL(ex, ey, 30, 22, MOLT, 0)))

# ---------------------------------------------------------------- shoulders: Wrex's keyring pauldrons (body space)
RING = (31, 146)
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

def key(x, y, ang, L=38, bit=0, side=1):
    """one big jail key hanging from the ring at (x, y), turned by ang (0 = straight down): a round bow,
    a thick shaft and a toothed bit on one side (side 1: +x, -1: -x)"""
    g = RC(-4, 16, 8, L - 14, BRASS, 2, 3)
    if bit % 2 == 0:   # a square bit with one notch
        b = "M 3 %d L 16 %d L 16 %d L 10 %d L 10 %d L 3 %d Z" % (L - 12, L - 12, L + 2, L + 2, L - 4, L - 4)
    else:              # two teeth
        b = "M 3 %d L 16 %d L 16 %d L 12 %d L 12 %d L 8 %d L 8 %d L 3 %d Z" % (L - 13, L - 13, L - 5, L - 5, L + 2, L + 2, L - 2, L - 2)
    g += P(b, BRASS, 3) if side > 0 else '<g transform="scale(-1 1)">%s</g>' % P(b, BRASS, 3)
    g += CI(0, 10, 10, BRASS, 3.2) + CI(0, 10, 4, INK, 0)
    g += LN("M -1.5 20 L -1.5 %d" % (L - 5), BRASSL, 2) + LN("M -6 5 Q -4 1 0 0", BRASSL, 2)
    return '<g transform="translate(%.1f %.1f) rotate(%.1f)">%s</g>' % (x, y, ang, g)

# (angle, length, bit side): one key swung in over the iron, two hanging down and out; the gap between
# them is where the cape's lower pearl clasp shows in the full set
KEYS = ((-56, 38, 1), (8, 40, -1), (32, 32, 1))
def keyring(k):
    """the ring of three jail keys fanned wide, swung to one side, the middle, then the other"""
    rx, ry = RING
    swing = (-5, 0, 5)[k]
    s = ""
    for i, (a, L, side) in enumerate(KEYS):
        ang = a + swing + (i - 1) * (k - 1) * 2
        px, py = rot((0, 6), ang)
        s += key(rx + px, ry + py, ang, L, i, side)
    s += '<circle cx="%d" cy="%d" r="9" fill="none" stroke="%s" stroke-width="7"/>' % (rx, ry, INK)
    s += '<circle cx="%d" cy="%d" r="9" fill="none" stroke="%s" stroke-width="3.2"/>' % (rx, ry, IRONL)
    return BOTH(s)

# ---------------------------------------------------------------- chest: Katerina's cutthroat vest (body space)
# the visible chest is the band under the head (y 126-168), the middle and the waist; the paws cover the rest
STRAP_A = ((84, 124), (176, 182))
STRAP_B = ((172, 124), (80, 182))
CROSS = (128, 153)
def lerp(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
DAGGERS = [(lerp(*STRAP_A, t=0.2), -32), (lerp(*STRAP_B, t=0.2), 32)]
DAGGER_BLADE = "M -4.5 2 L 4.5 2 L 4 28 L 0 39 L -4 28 Z"

def dagger(x, y, tilt):
    g = RC(-3.5, -16, 7, 14, BLK2, 2, 2.6) + LN("M -3 -12 L 3 -10 M -3 -7 L 3 -5", BLK3, 1.5)
    g += CI(0, -18, 4, BRASS, 2.2)
    g += RC(-10, -3, 20, 6, BRASS, 2.5, 2.6)
    g += P(DAGGER_BLADE, STEEL, 2.6) + LN("M 1 5 L 1 30", STEELL, 1.8)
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
    # the mop-rag sash, knotted at the hip, with loose mop strands hanging from the knot
    s += P("M 59 194 Q 128 206 197 194 L 198 212 Q 128 222 58 212 Z", RAG, 4)
    s += LN("M 64 200 Q 128 212 192 200", RAG2, 2) + LN("M 80 207 L 84 212 M 104 209 L 106 215 M 150 209 L 148 215", RAG2, 2)
    # damp grey-brown streaks soaked into the rag
    s += '<g clip-path="url(#alcsash)">%s</g>' % (LN("M 70 196 L 66 214 M 96 199 L 94 218 M 122 202 L 124 220 M 140 201 L 136 220", RAGD, 4, .45)
                                                + EL(110, 210, 9, 3.5, RAGD, 0).replace('stroke-width="0"', 'stroke-width="0" opacity=".35"'))
    s += '<defs><clipPath id="alcsash"><path d="M 59 194 Q 128 206 197 194 L 198 212 Q 128 222 58 212 Z"/></clipPath></defs>'
    strands = (("M 168 212 Q 162 220 164 228 Q 166 234 161 238", 1), ("M 173 213 Q 170 222 174 230", 0),
               ("M 178 214 Q 182 224 177 232 Q 174 236 177 239", 1), ("M 183 213 Q 186 220 183 226", 0),
               ("M 187 212 Q 192 222 189 230 Q 187 235 191 239", 1), ("M 190 210 Q 197 216 198 224", 0),
               ("M 165 208 Q 157 214 156 222", 0))
    for d, w in strands:
        s += LN(d, INK, 6) + LN(d, RAG if w else RAG2, 3)
    s += P("M 166 194 L 188 192 L 192 212 L 168 216 Z", RAG, 3.5) + LN("M 172 198 L 184 208", RAG2, 2) + LN("M 170 204 L 178 214", RAGD, 2.5, .5)
    for x, y in ((92, 204), (140, 208)): s += EL(x, y, 4, 2.5, RAG2, 0)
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
        mx, my = x - math.sin(a) * 22, y + math.cos(a) * 22 + 16   # the blade's middle (+16: the canvas drop)
        out.append([(mx - 9) * 2, (my - 13) * 2, (mx + 9) * 2, (my + 13) * 2])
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

def frost_shard(sg=-1):
    """a frostbolt shard for the volley, flying left (sg -1) or right (1): an ice point with a pale trail"""
    m = lambda d: d if sg < 0 else '<g transform="scale(-1 1)">%s</g>' % d
    g = '<path d="M 4 -8 L 30 -3 L 31 3 L 4 8 Z" fill="#c8f6ff" opacity=".55"/>'
    g += '<path d="M 10 -4.5 L 30 -1.5 L 30 1.5 L 10 4.5 Z" fill="#ffffff" opacity=".7"/>'
    g += P("M -29 0 L -8 -12 L 12 -8 L 6 0 L 12 8 L -8 12 Z", "#b6f0ff", 3.4)
    g += P("M -25 0 L -8 -5 L 5 -3 L 5 3 L -8 5 Z", "#ffffff", 0) + LN("M -8 -12 L -3 0 L -8 12", TEALL, 1.8)
    return sprite(m(g), S=64)

def pearl_box(i, side):
    """a small spawn box on one pearl clasp, in the 512 canvas (+16: the canvas drop)"""
    x, y = PEARLS[i]
    if side > 0: x = 256 - x
    return [(x - 5) * 2, (y + 16 - 5) * 2, (x + 5) * 2, (y + 16 + 5) * 2]

def volley(i, side):
    vx = [-170, -120] if side < 0 else [120, 170]
    return {"kind": "particles", "sprite": "k_alcaz_cape_shard" + ("l" if side < 0 else "r"), "n": 2, "box": pearl_box(i, side),
            "vx": vx, "vy": [-18, 18], "life": [0.6, 0.9], "size": [36, 50], "alpha": 1.0}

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
    """a falling Defias domino mask: wide with upswept corners, big eye holes, a thick outline and two trailing ties"""
    g = ""
    for sx in (-1, 1):
        tie = "M %d -6 Q %d 6 %d 14 Q %d 22 %d 30" % (sx * 28, sx * 35, sx * 29, sx * 24, sx * 31)
        g += LN(tie, INK, 8.5) + LN(tie, DRED2, 4.5)
        g += P("M %d -10 L %d -2 L %d -4 Z" % (sx * 26, sx * 36, sx * 30), DRED2, 3)
    g += P("M -34 -13 Q -20 -18 -8 -14 Q -2 -12 0 -8 Q 2 -12 8 -14 Q 20 -18 34 -13 "
           "Q 33 2 25 8 Q 13 14 4 7 Q 0 4 -4 7 Q -13 14 -25 8 Q -33 2 -34 -13 Z", DRED, 5)
    g += LN("M -29 -11 Q -20 -15 -10 -12", DREDL, 2.4)
    for sx in (-1, 1):
        g += P("M %d -3 Q %d -10 %d -5 Q %d 3 %d -3 Z" % (sx * 27, sx * 17, sx * 6, sx * 15, sx * 27), INK, 0)
    return sprite('<g transform="scale(0.8)">%s</g>' % g, S=64)

EMBERS = {"kind": "particles", "sprite": "a_ember", "blend": "ADD", "color": [1.0, 0.62, 0.25], "color2": [0.95, 0.2, 0.08]}

SET = {
    "key": "alcaz", "name": "Alcaz Masquerade", "foreverDungeon": "alcaz", "lua": "AlcazMasquerade", "file": "alcaz_masquerade",
    "about": "Alcaz Masquerade set: prison iron, jail keys, Defias red and naga teal, until the Defias leader unmasks as a black dragon, given whole for finishing Alcaz Prison in WoW.",
    "preview_fur": "fur_silver",
    "pieces": [
        {"id": "set_alcaz_mask", "slot": "head", "kind": "head", "art": A("mask"), "name": "Zarla's Masquerade Mask", "rarity": 5,
         "icon": "INV_Misc_Bandana_03", "boss": "Blazeroar", "word": "mask",
         "svg": helm(), "layers": dict({"fl%d" % (k + 1): eye_frame(k) for k in range(3)}, none=eye_none(), horns=helm_horns(),
                                       cracks=helm_cracks(), glow=helm_glow()),
         "anim": [
             {"kind": "pulse", "key": K(A("mask"), "glow"), "a": [0.2, 0.8], "speed": 1.6, "blend": "ADD"},
             # the horns: a still layer (no cel shading, so they stay black)
             {"kind": "pulse", "key": K(A("mask"), "horns"), "a": [1, 1], "speed": 0},
             # the eye: Defias for 1.5 s, amber, the dragon's slit for 1.5 s, amber, and back. Two flipbooks on one
             # clock: the slow one holds the Defias eye and the slit (2 s each), the fast one puts the amber eye
             # over the last half second of each
             {"kind": "flip", "keys": [K(A("mask"), "fl1"), K(A("mask"), "fl3")], "fps": 0.5},
             {"kind": "flip", "keys": [K(A("mask"), "none"), K(A("mask"), "none"), K(A("mask"), "none"), K(A("mask"), "fl2")], "fps": 2},
             {"kind": "scroll", "sprite": "a_firetile", "mask": K(A("mask"), "cracks"), "scale": 80, "vx": 6, "vy": -30, "color": [1.0, 0.55, 0.25], "blend": "ADD", "alpha": 0.9},
             dict(EMBERS, n=4, box=[130, 10, 382, 80], vx=[-10, 10], vy=[-60, -35], life=[0.8, 1.4], size=[9, 15], sway=6, at="front"),
         ]},
        {"id": "set_alcaz_shoulders", "slot": "shoulder", "kind": "shoulder", "art": A("shoulders"), "name": "Wrex's Keyring Pauldrons", "rarity": 4,
         "icon": "INV_Shoulder_09", "boss": "Overseer Wrex", "word": "shoulders",
         "svg": pauldron(), "layers": {"fl%d" % (k + 1): keyring(k) for k in range(3)},
         "anim": [
             {"kind": "flip", "keys": [K(A("shoulders"), "fl%d" % i) for i in (1, 2, 3, 2)], "fps": 6},
             {"kind": "glint", "sprite": "t_sparkle", "n": 2, "spots": [[16, 350, 100, 424], [412, 350, 496, 424]], "size": [16, 24],
              "gap": [0.4, 1.2], "at": "front"},
         ]},
        {"id": "set_alcaz_vest", "slot": "chest", "kind": "chest", "art": A("vest"), "name": "Katerina's Cutthroat Vest", "rarity": 4,
         "icon": "INV_Chest_Chain_15", "boss": "Katerina the Cleaner", "word": "vest",
         "svg": vest(), "layers": {"mask": vest_mask()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("vest"), "mask"), "scale": 80, "vx": 50, "vy": 0, "color": [0.9, 0.95, 1.0], "blend": "ADD", "alpha": 1.0},
             {"kind": "glint", "sprite": "a_spark", "n": 2, "spots": dagger_spots(),
              "size": [26, 36], "gap": [0.3, 1.0], "color": [0.9, 0.95, 1.0], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_alcaz_cape", "slot": "back", "kind": "back", "art": A("cape"), "name": "Ca'zass' Tidecrest Drape", "rarity": 4,
         "icon": "INV_Misc_Cape_05", "boss": "Tidemistress Ca'zass", "word": "cape",
         "svg": cape(), "layers": {"pearls": cape_pearls(), "shardl": frost_shard(-1), "shardr": frost_shard(1)},
         "anim": [
             {"kind": "pulse", "key": K(A("cape"), "pearls"), "a": [0.15, 0.8], "speed": 2.0, "blend": "ADD"},
             # the Frostbolt Volley: ice shards shot sideways out of each pearl clasp
             volley(0, -1), volley(1, -1), volley(0, 1), volley(1, 1),
         ]},
        {"id": "set_alcaz_mace", "slot": "main", "kind": "weapon", "art": A("mace"), "name": "Questioner's Fingerbreaker", "rarity": 5,
         "icon": "INV_Hammer_04", "boss": "The Questioner", "word": "mace",
         "svg": mace(), "layers": {"rune": mace_rune()},
         "anim": [
             {"kind": "pulse", "key": K(A("mace"), "rune"), "a": [0.2, 1.0], "speed": 2.2, "blend": "ADD"},
             # Drain Life: red wisps rise from the paw along the shaft and fade as they reach the rune in the head
             # (grip about (332, 432), rune about (392, 191) in the 512 canvas)
             {"kind": "particles", "sprite": "a_wisp", "n": 4, "box": [326, 392, 350, 426], "vx": [36, 46], "vy": [-165, -150], "life": [1.3, 1.45],
              "size": [44, 58], "grow": 0.1, "color": [1.0, 0.22, 0.16], "blend": "ADD", "alpha": 1.0},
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
             # Defias masks tumbling down at the sides, behind the cat, so they never sit on the head
             {"kind": "particles", "sprite": "k_fx_alcaz_aura_mask", "n": 2, "box": [10, 0, 70, 60], "vx": [-20, 0], "vy": [100, 140],
              "life": [2.8, 3.2], "size": [80, 100], "spin": [-2.2, 2.2], "sway": 10, "at": "behind"},
             {"kind": "particles", "sprite": "k_fx_alcaz_aura_mask", "n": 2, "box": [442, 0, 502, 60], "vx": [0, 20], "vy": [100, 140],
              "life": [2.8, 3.2], "size": [80, 100], "spin": [-2.2, 2.2], "sway": 10, "at": "behind"},
         ]},
    ],
}

def pixel_fallbacks(work, pix_dir):
    """the old pixel cat's textures, with the set's signature details baked in: the black horns and the
    dragon's slit eye on the mask, one ring of keys on the pauldrons, the half-open wings on the aura"""
    def png(art, layer): return Image.open(os.path.join(work, "%s__%s.png" % (art, layer))).convert("RGBA")
    for art, layers in ((A("mask"), ("horns", "fl3")), (A("shoulders"), ("fl2",))):
        im = png(art, "f")
        for layer in layers: im.alpha_composite(png(art, layer))
        write_tga(im.resize((64, 64), Image.LANCZOS), os.path.join(pix_dir, art + ".tga"))
    # the aura texture is drawn at 1.25 times the cat's size behind it: the wings go in its middle 80%
    path = os.path.join(pix_dir, "fx_alcaz_aura.tga")
    ring = Image.open(path).convert("RGBA")
    wings = png("fx_alcaz_aura", "fl2").resize((51, 51), Image.LANCZOS)
    ring.alpha_composite(wings, (6, 6))
    write_tga(ring, path)

if __name__ == "__main__":
    import argparse, tempfile
    ap = argparse.ArgumentParser(description="Build the %s cosmetic set" % SET["name"])
    ap.add_argument("--out", help="write into this folder instead of the addon (for previews)")
    a = ap.parse_args()
    work = tempfile.mkdtemp(prefix="set_alcaz_")
    build(SET, a.out, work)
    pixel_fallbacks(work, a.out or os.path.join(ROOT, "Art"))
