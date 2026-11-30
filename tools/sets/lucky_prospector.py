"""Lucky Prospector (1.7.12): an Uncommon chest set. A cheerful treasure hunter: a khaki pith helmet with
brass goggles and a lucky four-leaf clover pin, canvas shoulder pads tied with rope and a little swinging
lantern, an olive vest with map pockets, a compass and a satchel strap, a patched cape that is an old
treasure map (its dashed trail marches to the red X), a trusty prospecting pick with a lucky horseshoe,
and an aura of cartoon dust puffs and tumbling copper coins. No zone and no bosses: Uncommon chests
drop its pieces (Core.lua TCF:RollItem).
  python3 tools/sets/lucky_prospector.py            -> Art/v/k_thpros_*.tga, Art/thpros_*.tga, Sets/LuckyProspector.lua
  python3 tools/set_preview.py tools/sets/lucky_prospector.py <out>   -> animated preview
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: khaki canvas, saddle leather, brass, parchment, olive, copper, lucky clover green
KHAKI, KHAKI2, KHAKID = "#dcc58e", "#efdcaa", "#b39a62"
CANVAS, CANVAS2, CANVASD = "#c4a574", "#dcc394", "#977b4f"
LEATH, LEATH2, LEATHD = "#8a5530", "#b27444", "#5e3a1f"
BRASS, BRASS2, BRASSD = "#d9ad4a", "#f6dc8a", "#9c7524"
OLIVE, OLIVE2, OLIVED = "#7f8a44", "#9ea95c", "#5a632e"
SHIRT, SHIRT2 = "#f3ead2", "#ffffff"
PARCH, PARCH2, PARCHD = "#ecd9a8", "#f8ecc8", "#c4a46a"
MAPRED, MAPBLUE, MAPINK = "#b8432e", "#4f86b8", "#7a5a3a"
COPPER, COPPER2, COPPERD = "#d07a42", "#f2a66a", "#97502a"
STEEL, STEEL2, STEELD = "#aeb9c6", "#e2e9f0", "#77838f"
WOOD, WOOD2 = "#8e5e34", "#b07c48"
CLOVER, CLOVER2, CLOVERD = "#3fae4a", "#8fe07a", "#2a7a34"
LENS, LENS2 = "#6cc4b0", "#c8f2e6"
FLAME, FLAME2 = "#ffb43a", "#fff2a0"
GOLDC = [1.0, 0.88, 0.5]

WIDEBLUR = ('<defs><filter id="thpblur" filterUnits="userSpaceOnUse" x="-400" y="-400" width="1100" height="1100">'
            '<feGaussianBlur stdDeviation="%s"/></filter></defs>')
def blur(s, sd=5): return WIDEBLUR % sd + '<g filter="url(#thpblur)">%s</g>' % s

def sprite(inner, S=32):
    """a small particle sprite: the drawing centred in an exact S x S box (faint corner dots fix the crop)"""
    dots = ('<rect x="2" y="2" width="1" height="1" fill="#fff" opacity=".03"/>'
            '<rect x="%d" y="%d" width="1" height="1" fill="#fff" opacity=".03"/>' % (1 + S, 1 + S))
    return '<g transform="translate(%.1f %.1f)">%s</g>%s' % (2 + S / 2.0, 2 + S / 2.0, inner, dots)

def rot(x, y, ang, s): return '<g transform="translate(%.1f %.1f) rotate(%.1f)">%s</g>' % (x, y, ang, s)
def frames(n, fn): return {"fl%d" % (k + 1): fn(k) for k in range(n)}
def DASH(d, col, w, dash, off=0, op=1):
    return ('<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-dasharray="%s" '
            'stroke-dashoffset="%s" opacity="%s"/>' % (d, col, w, dash, off, op))
def clip(cid, *paths):
    return '<defs><clipPath id="%s">%s</clipPath></defs>' % (cid, "".join('<path d="%s"/>' % p for p in paths))

# 512-canvas helpers for particle boxes and glint spots
def H(x, y): return 2 * (128 + 0.8 * (x - 128)), 2 * (32 + 0.8 * (y - 28))
def B(x, y): return 2 * x, 2 * (y + 16)
def R(x, y):
    a = math.radians(14)
    return B(166 + x * math.cos(a) - y * math.sin(a), 200 + x * math.sin(a) + y * math.cos(a))
def box(c, w, h=None): return [round(c[0] - w), round(c[1] - (w if h is None else h)), round(c[0] + w), round(c[1] + (w if h is None else h))]

def clover(x, y, r, ang=0, ink=2.2):
    """a lucky four-leaf clover: four heart leaves round a centre, and a little stem"""
    s = LN("M 0 2 Q %.1f %.1f %.1f %.1f" % (r * 0.4, r * 1.2, r * 1.1, r * 1.9), CLOVERD, max(1.6, r * 0.28))
    for a in (45, 135, 225, 315):
        leafd = "M 0 0 C %.1f %.1f %.1f %.1f 0 %.1f C %.1f %.1f %.1f %.1f 0 0 Z" % (-r * 0.9, -r * 0.3, -r * 0.95, -r * 1.25, -r * 0.85,
                                                                              r * 0.95, -r * 1.25, r * 0.9, -r * 0.3)
        s += rot(0, 0, a, P(leafd, CLOVER, ink) + LN("M 0 -1 L 0 %.1f" % (-r * 0.6), CLOVER2, max(1, r * 0.14), .8))
    s += CI(0, 0, r * 0.18, CLOVER2, 0)
    return rot(x, y, ang, s)

def coin(x, y, r, col=COPPER, ink=2.4):
    """a copper coin with a raised rim and a little clover stamp"""
    s = CI(x, y, r, col, ink) + '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="%.1f"/>' % (x, y, r * 0.72, darker(col, 0.75), max(1, r * 0.12))
    s += LN("M %.1f %.1f A %.1f %.1f 0 0 1 %.1f %.1f" % (x - r * 0.72, y - r * 0.1, r * 0.72, r * 0.72, x + r * 0.1, y - r * 0.72), COPPER2, max(1, r * 0.16), .9)
    for a in (45, 135, 225, 315):
        s += rot(x, y, a, '<ellipse cx="0" cy="%.1f" rx="%.1f" ry="%.1f" fill="%s"/>' % (-r * 0.24, r * 0.17, r * 0.24, darker(col, 0.72)))
    return s

# ---------------------------------------------------------------- pith helmet with brass goggles and a clover pin (head space)
DOME = "M 46 96 C 38 22 82 4 128 4 C 174 4 218 22 210 96 Z"
BRIM = "M 20 98 Q 128 68 236 98 Q 246 110 232 116 Q 128 92 24 116 Q 10 110 20 98 Z"
BAND = "M 44 74 Q 128 56 212 74 L 213 90 Q 128 74 43 90 Z"
LENSES = [(104, 72), (152, 72)]
CLOVER_PIN = (190, 76)

def helm():
    s = P(BRIM, KHAKID, 5)
    s += P("M 26 104 Q 128 80 230 104 Q 128 86 26 104 Z", KHAKI, 0)   # the brim's top face catching the light
    s += P(DOME, KHAKI, 5)
    s += clip("thpdome", DOME)
    sh = P("M 40 96 C 34 30 70 8 112 6 C 82 20 64 50 66 96 Z", KHAKI2, 0) + P("M 216 96 C 222 30 186 8 150 8 C 178 24 194 52 190 96 Z", KHAKID, 0, ' opacity=".6"')
    # stitched panel seams from the crown button down to the band
    seams = ""
    for x0, cx in ((128, 128), (92, 98), (164, 158), (62, 72), (194, 184)):
        d = "M 128 8 Q %d 30 %d 80" % (cx, x0)
        seams += LN(d, KHAKID, 2.2) + DASH(d, KHAKI2, 1.2, "3 4", 1)
    s += '<g clip-path="url(#thpdome)">%s</g>' % (sh + seams)
    s += P(DOME, "none", 5)
    # the little vented crown button
    s += EL(128, 7, 13, 6, KHAKI2, 3.5) + EL(128, 6, 6, 2.5, KHAKID, 0)
    # leather band
    s += P(BAND, LEATH, 3.5) + LN("M 46 78 Q 128 61 210 78", LEATH2, 2) + DASH("M 46 86 Q 128 70 210 86", LEATHD, 1.4, "3 3")
    # brim edge highlight and stitching
    s += LN("M 30 101 Q 128 76 226 101", KHAKI2, 2.2, .9) + DASH("M 34 110 Q 128 90 222 110", KHAKID, 1.4, "3 4")
    # brass goggles resting on the band
    s += LN("M 86 72 L 70 76", BRASSD, 4) + LN("M 170 72 L 186 76", BRASSD, 4)
    s += RC(120, 66, 16, 9, BRASS, 3, 3)
    for x, y in LENSES:
        s += CI(x, y, 18, BRASS, 4) + CI(x, y, 13, LENS, 3)
        s += P("M %d %d A 13 13 0 0 1 %d %d L %d %d A 9 9 0 0 0 %d %d Z" % (x - 13, y, x, y - 13, x, y - 9, x - 9, y), LENS2, 0, ' opacity=".85"')
        s += CI(x + 5, y + 5, 2.2, "#ffffff", 0)
        for a in (20, 110, 200, 290):
            s += CI(x + 15.5 * math.cos(math.radians(a)), y + 15.5 * math.sin(math.radians(a)), 1.6, BRASSD, 0)
        s += LN("M %d %d A 16 16 0 0 1 %d %d" % (x - 15, y - 4, x - 4, y - 15), BRASS2, 2, .9)
    # the lucky clover pin on the band
    px, py = CLOVER_PIN
    s += CI(px, py, 6, BRASS, 2.5) + clover(px, py - 2, 11, 12)
    return HEAD(s)

def helm_lens_mask():
    return HEAD("".join(CI(x, y, 13, "#ffffff", 0) for x, y in LENSES))

def helm_clover_glow():
    px, py = CLOVER_PIN
    return HEAD(blur(CI(px, py - 2, 18, CLOVER2, 0), 6) + '<g opacity=".55">%s</g>' % clover(px, py - 2, 11, 12, 0).replace(CLOVER, "#eaffd8"))

# ---------------------------------------------------------------- canvas shoulder pads, rope and a little lantern (body space)
def pad_shape(cx, cy):
    return "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 30, cy + 10, cx + 26, cy - 22, cx - 4, cy - 23,
        cx - 38, cy - 22, cx - 40, cy + 12, cx - 4, cy + 25, cx + 30, cy + 10)

def rope(d, w=7):
    """a twisted rope along a path"""
    return LN(d, INK, w + 3.5) + LN(d, "#d9b878", w) + DASH(d, "#9c7a40", w * 0.9, "2 4", 0, .9)

def rope_ring(x, y, r, w=5.5):
    """a coil of rope: a ring with twist marks"""
    s = '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="%.1f"/>' % (x, y, r, INK, w + 3.5)
    s += '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="#d9b878" stroke-width="%.1f"/>' % (x, y, r, w)
    s += '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="#9c7a40" stroke-width="%.1f" stroke-dasharray="2 3.5" opacity=".9"/>' % (x, y, r, w * 0.9)
    return s

def pad():
    cx, cy = SH_C
    shape = pad_shape(cx, cy)
    s = P(shape, CANVAS, 5)
    s += clip("thppad", shape)
    inner = P("M %d %d Q %d %d %d %d L %d %d Z" % (cx - 40, cy - 12, cx - 8, cy - 30, cx + 28, cy - 18, cx + 26, cy - 30), CANVAS2, 0)
    inner += P("M %d %d Q %d %d %d %d L %d %d Z" % (cx - 42, cy + 6, cx - 6, cy + 28, cx + 30, cy + 6, cx + 30, cy + 30), CANVASD, 0, ' opacity=".6"')
    # diamond-quilted canvas
    for k in range(-5, 6):
        a = "M %d %d L %d %d" % (cx + k * 12 - 30, cy + 30, cx + k * 12 + 10, cy - 30)
        b = "M %d %d L %d %d" % (cx + k * 12 + 30, cy + 30, cx + k * 12 - 10, cy - 30)
        inner += LN(a, CANVASD, 1.8, .8) + LN(b, CANVASD, 1.8, .8)
        inner += DASH(a, CANVAS2, 1, "2 3", 1, .8) + DASH(b, CANVAS2, 1, "2 3", 1, .8)
    s += '<g clip-path="url(#thppad)">%s</g>' % inner
    s += P(shape, "none", 5)
    # a coil of rope strapped on the outer face, its loose end hanging
    rx, ry = cx - 14, cy - 4
    s += rope("M %d %d Q %d %d %d %d" % (rx - 6, ry + 12, rx - 12, ry + 22, rx - 6, ry + 30), 4.5)
    s += rope_ring(rx, ry, 12) + rope_ring(rx + 1, ry - 1, 7, 4.5)
    s += RC(rx - 4, ry - 18, 8, 34, LEATH, 2, 2.6) + CI(rx, ry - 12, 2, BRASS, 1.4)
    # stitched leather trim with brass rivets
    tr = "M %d %d Q %d %d %d %d" % (cx - 39, cy + 9, cx - 4, cy + 25, cx + 29, cy + 8)
    s += LN(tr, INK, 10) + LN(tr, LEATH, 6.5) + DASH(tr, LEATH2, 1.3, "3 3")
    for x, y in ((cx - 30, cy + 13), (cx + 4, cy + 19), (cx + 18, cy + 14)): s += CI(x, y, 2.8, BRASS, 2)
    return BOTH(s)

HOOK = (SH_C[0] - 36, SH_C[1] + 10)
LANT_C = (HOOK[0], HOOK[1] + 30)   # the lantern's glass, for the glow

def lantern(swing):
    """the little lantern hanging off the left pad's hook, rotated by swing degrees"""
    s = LN("M 0 0 L 0 8", "#4a4e5a", 2.4)
    s += '<circle cx="0" cy="11" r="4" fill="none" stroke="%s" stroke-width="4.5"/><circle cx="0" cy="11" r="4" fill="none" stroke="%s" stroke-width="2"/>' % (INK, STEEL)
    s += P("M -8 22 L -5 15 L 5 15 L 8 22 Z", "#4a4e5a", 2.6)       # cap
    s += RC(-8.5, 21, 17, 18, FLAME, 2, 3)                           # glass
    s += P("M -3 37 Q -4 30 0 25 Q 4 30 3 37 Z", FLAME2, 0)          # flame
    s += LN("M -3 23 L -3 37 M 3 23 L 3 37", "#4a4e5a", 1.8)         # frame bars
    s += LN("M -6 24 L -6 34", "#ffffff", 1.6, .7)
    s += RC(-10, 38, 20, 5, "#4a4e5a", 2, 2.6)                       # base
    return rot(HOOK[0], HOOK[1], swing, s)

def pad_lantern(k):
    cx, cy = SH_C
    hook = LN("M %d %d Q %d %d %d %d" % (cx - 30, cy + 8, HOOK[0] - 6, HOOK[1] - 4, HOOK[0], HOOK[1]), "#4a4e5a", 3)
    return hook + lantern((-9, 0, 9, 0)[k])

def pad_glow():
    x, y = LANT_C
    return blur(CI(x, y, 16, FLAME, 0), 6) + CI(x, y, 4, FLAME2, 0)

# ---------------------------------------------------------------- olive map-pocket vest, compass and satchel strap (body space)
VEST_L = "M 76 116 Q 100 122 110 124 L 104 214 L 60 214 Q 54 160 76 116 Z"
STRAP = "M 88 116 Q 132 152 194 204"
COMPASS = (106, 136)

def pocket(x, y, w, h, flap=OLIVED):
    s = RC(x, y, w, h, OLIVE2, 3, 3) + DASH("M %d %d L %d %d L %d %d" % (x + 3, y + 4, x + 3, y + h - 3, x + w - 3, y + h - 3), OLIVED, 1.2, "2 3")
    s += P("M %d %d L %d %d L %d %d Q %d %d %d %d Z" % (x - 1, y - 1, x + w + 1, y - 1, x + w + 1, y + 7, x + w / 2.0, y + 12, x - 1, y + 7), flap, 3)
    s += CI(x + w / 2.0, y + 8, 2.6, BRASS, 1.8)
    return s

def chest():
    s = P(BODY_OUT, SHIRT, 5)
    # shirt placket and buttons down the middle, open collar
    s += LN("M 128 128 L 128 212", "#d8ccb0", 2.2)
    for y in (150, 170, 190): s += CI(132, y, 2.4, "#c9b892", 1.6)
    col = P("M 104 120 L 126 140 L 114 148 L 96 124 Z", SHIRT2, 3)
    s += col + mirror(col, 128)
    # the vest panels with their pockets
    panel = P(VEST_L, OLIVE, 5) + '<g clip-path="url(#chestclip)">%s</g>' % P("M 56 214 Q 62 160 82 118 L 66 118 L 50 214 Z", OLIVED, 0, ' opacity=".7"')
    panel += DASH("M 108 130 L 102 212", OLIVE2, 1.4, "3 3")
    s += panel + mirror(panel, 128)
    # left side: a pocket with a rolled map sticking out, and a lower pocket
    s += rot(84, 146, -14, RC(-7, -26, 14, 30, PARCH, 6, 3) + EL(0, -26, 7, 3, PARCH2, 2.4) + LN("M -7 -12 L 7 -12", MAPRED, 2.2))
    s += pocket(70, 144, 30, 22) + pocket(68, 178, 32, 22)
    # right side: a pencil and a little notebook peeking out of the pockets
    pen = rot(170, 146, 12, RC(-2.5, -24, 5, 26, "#f0c040", 1.5, 2.2) + P("M -2.5 -24 L 0 -31 L 2.5 -24 Z", "#f3dcb0", 1.8) + CI(0, -31, 0.8, INK, 0))
    s += pen + RC(150, 140, 14, 8, "#b8432e", 1.5, 2.4)
    s += pocket(156, 144, 30, 22) + pocket(156, 178, 32, 22)
    # the satchel strap across the chest with a brass buckle
    s += LN(STRAP, INK, 13) + LN(STRAP, LEATH, 9) + DASH(STRAP, LEATH2, 1.3, "3 3")
    s += rot(150, 164, 36, RC(-8, -7, 16, 14, BRASS, 2, 3) + RC(-3.5, -3, 7, 6, LEATH, 1, 1.6))
    # a brass compass clipped to the strap
    x, y = COMPASS
    s += CI(x, y - 13, 3, BRASS, 2) + CI(x, y, 11, BRASS, 3.5) + CI(x, y, 8, "#fff8e6", 2)
    s += P("M %d %d L %d %d L %d %d Z" % (x - 2, y, x + 5, y - 6, x + 2, y), MAPRED, 0) + P("M %d %d L %d %d L %d %d Z" % (x - 2, y, x - 5, y + 6, x + 2, y), "#4a4e5a", 0)
    s += CI(x, y, 1.4, BRASSD, 0)
    # belt with a brass buckle
    s += RC(60, 200, 136, 12, LEATH, 4, 4) + DASH("M 64 206 L 192 206", LEATH2, 1.3, "3 3")
    s += RC(118, 198, 20, 16, BRASS, 3, 3) + RC(123, 202, 10, 8, LEATH, 2, 2)
    # the satchel itself at the right hip
    s += P("M 184 182 L 212 180 Q 216 198 210 212 L 186 214 Q 180 198 184 182 Z", LEATH2, 4)
    s += P("M 182 180 L 214 178 L 212 194 Q 198 198 184 196 Z", LEATH, 3.5) + RC(194, 190, 8, 8, BRASS, 2, 2.2)
    s += clover(198, 204, 4.5, 0, 1.4)
    return s

def chest_mask():
    x, y = COMPASS
    return CI(x, y, 10, "#ffffff", 0) + rot(150, 164, 36, '<rect x="-7" y="-6" width="14" height="12" fill="#fff"/>') + '<rect x="119" y="199" width="18" height="14" fill="#fff"/>'

# ---------------------------------------------------------------- patched treasure-map cape (side drapes)
TRAIL_L = "M 84 120 Q 50 138 46 160 Q 42 180 58 196"
TRAIL_R = "M 172 120 Q 206 128 206 146 Q 206 160 218 168"
XMARK = (218, 168)   # high and far out, so the satchel and the dust never hide it

def mountain(x, y, w):
    return P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - w, y, x, y - w * 1.2, x + w, y), PARCH2, 1.6) + LN("M %.1f %.1f L %.1f %.1f L %.1f %.1f" % (x - w * 0.35, y - w * 0.8, x, y - w * 0.6, x + w * 0.3, y - w * 0.85), MAPINK, 1.2)

def compass_rose(x, y, r):
    s = '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="1.4"/>' % (x, y, r * 0.7, MAPINK)
    for a in range(0, 360, 90):
        s += rot(x, y, a, P("M 0 %.1f L %.1f 0 L 0 0 Z" % (-r, r * 0.25), MAPINK, 0) + P("M 0 %.1f L %.1f 0 L 0 0 Z" % (-r, -r * 0.25), MAPRED if a == 0 else PARCH2, 0)
                    + '<path d="M 0 %.1f L %.1f 0 L 0 %.1f L %.1f 0 Z" fill="none" stroke="%s" stroke-width="1"/>' % (-r, r * 0.25, 0, -r * 0.25, MAPINK))
    return s

def cape():
    s = "".join(P(p, PARCHD, 5) for p in DRAPE_OUT) + "".join(P(p, "#b8955c", 3) for p in DRAPE_IN)
    s += clip("thpdrape", *DRAPE_OUT)
    rnd = random.Random(77)
    m = P(DRAPE_OUT[0], PARCH, 0) + P(DRAPE_OUT[1], PARCH, 0)
    # old stains and scorched edges
    for _ in range(7):
        x = rnd.choice((rnd.uniform(28, 70), rnd.uniform(186, 228)))
        m += '<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="%s" opacity=".25"/>' % (x, rnd.uniform(130, 205), rnd.uniform(5, 10), rnd.uniform(3, 7), PARCHD)
    for side in DRAPE_EDGE:
        m += LN("M %d %d Q %d %d %d %d" % (side[0] + side[1] + side[2]), "#8a6a3a", 8, .45)
    m += LN("M 32 196 Q 40 214 62 210", "#8a6a3a", 8, .45) + LN("M 224 196 Q 216 214 194 210", "#8a6a3a", 8, .45)
    # map details: mountains, a river, a wood, a compass rose
    m += mountain(40, 186, 7) + mountain(52, 190, 5) + mountain(208, 146, 6)
    m += LN("M 70 128 Q 58 140 64 150 Q 70 162 56 172", MAPBLUE, 2.4, .85)
    m += LN("M 222 180 Q 212 190 220 198 Q 224 204 218 210", MAPBLUE, 2.4, .85)
    for x, y in ((214, 204), (206, 200)):
        m += CI(x, y, 3.6, "#7c9a52", 1.4) + LN("M %d %d L %d %d" % (x, y + 3, x, y + 6), MAPINK, 1.2)
    m += compass_rose(48, 142, 9)
    # sewn-on patches
    m += rot(42, 200, -8, RC(-8, -7, 16, 14, OLIVE2, 2, 2.4) + DASH("M -6 -5 L 6 -5 L 6 5 L -6 5 Z", OLIVED, 1.2, "2 2"))
    m += rot(206, 128, 10, RC(-7, -6, 14, 12, "#c98a58", 2, 2.4) + DASH("M -5 -4 L 5 -4 L 5 4 L -5 4 Z", LEATHD, 1.2, "2 2"))
    m += LN("M 32 170 L 40 168 M 34 174 L 38 166", MAPINK, 1.3)      # stitched tear
    # the red X
    x, y = XMARK
    m += LN("M %d %d L %d %d M %d %d L %d %d" % (x - 6, y - 6, x + 6, y + 6, x + 6, y - 6, x - 6, y + 6), INK, 6.5)
    m += LN("M %d %d L %d %d M %d %d L %d %d" % (x - 6, y - 6, x + 6, y + 6, x + 6, y - 6, x - 6, y + 6), MAPRED, 4)
    s += '<g clip-path="url(#thpdrape)">%s</g>' % m
    for p in DRAPE_OUT: s += P(p, "none", 5)
    # rope ties at the shoulders
    for sx in (-1, 1):
        x = 128 + sx * 52
        s += rope("M %d 110 Q %d 104 %d 114" % (x - sx * 16, x, x + sx * 12), 5) + CI(x, 109, 4, "#d9b878", 2.4)
    return s

def cape_trail(k):
    """the dashed trail marching down the map toward the X"""
    s = clip("thptrail", *DRAPE_OUT)
    t = ""
    for d in (TRAIL_L, TRAIL_R):
        t += DASH(d, "#7a2a1c", 3.6, "7 5", -k * 3) + DASH(d, MAPRED, 2.4, "7 5", -k * 3)
    return s + '<g clip-path="url(#thptrail)">%s</g>' % t

def cape_x_glow():
    x, y = XMARK
    return blur(CI(x, y, 11, "#ffd070", 0), 5) + LN("M %d %d L %d %d M %d %d L %d %d" % (x - 5, y - 5, x + 5, y + 5, x + 5, y - 5, x - 5, y + 5), "#ffe6a0", 2)

# ---------------------------------------------------------------- trusty prospecting pick with a lucky horseshoe (right paw)
# a long pick spike swept outward (away from the face) and a short square hammer poll on the inside
PICK = "M -30 -140 L -8 -142 Q 34 -139 60 -96 Q 32 -121 -8 -118 L -30 -120 Q -33 -130 -30 -140 Z"

def pick():
    s = RC(-6, -124, 12, 156, WOOD, 4, 4) + LN("M -2 -118 L -2 28", WOOD2, 2.2)
    for y in (-60, -30): s += LN("M -5 %d L 5 %d" % (y, y + 3), darker(WOOD, 0.75), 1.6)
    # leather grip wrap
    s += RC(-7.5, -14, 15, 34, LEATH, 3, 3.2)
    for k in range(4): s += LN("M -6 %d L 6 %d" % (-10 + k * 8, -6 + k * 8), LEATHD, 1.8)
    s += CI(0, 32, 5, BRASS, 2.6)
    # the pick head
    s += P(PICK, STEEL, 4.5)
    s += P("M -27 -136 L -8 -137 Q 28 -134 52 -106 Q 28 -126 -8 -128 L -27 -128 Z", STEEL2, 0)
    s += LN("M -6 -122 Q 24 -119 48 -104", STEELD, 1.6, .7) + LN("M -24 -137 L -24 -123", STEELD, 1.4, .6)
    s += P(PICK, "none", 4.5)
    # copper collar and a green lucky ribbon
    s += RC(-10, -142, 20, 26, COPPER, 3, 3.5) + LN("M -6 -138 L -6 -120", COPPER2, 2) + CI(0, -129, 2.6, COPPERD, 0)
    s += P("M -6 -106 Q -18 -100 -20 -88 L -14 -90 L -12 -84 Q -10 -98 -2 -102 Z", CLOVER, 2.4)
    s += P("M 6 -106 Q 16 -98 16 -86 L 11 -89 L 8 -84 Q 8 -98 2 -102 Z", CLOVERD, 2.4)
    s += RC(-6, -110, 12, 8, CLOVER, 3, 2.6)
    return RHAND(s)

def pick_mask():
    return RHAND(P(PICK, "#ffffff", 0) + '<rect x="-9" y="-141" width="18" height="24" fill="#fff"/>')

def horseshoe(k):
    """the lucky horseshoe charm swinging on a cord under the collar"""
    swing = (-14, 0, 14, 0)[k]
    hs = LN("M 0 0 L 0 12", LEATHD, 2)
    d = "M -7 10 L -8 18 Q -8 26 0 26 Q 8 26 8 18 L 7 10"
    hs += LN(d, INK, 8.5) + LN(d, BRASS, 5) + LN("M -6.5 12 L -7 18", BRASS2, 1.4, .9)
    for x, y in ((-7.5, 17), (7.5, 17), (-4, 24), (4, 24)): hs += CI(x, y, 0.9, BRASSD, 0)
    return RHAND(rot(10, -114, swing - 10, hs))

# ---------------------------------------------------------------- aura: cartoon dust puffs, tumbling copper coins, a lucky sparkle
def puff(x, y, r, rnd, op=.95):
    s = ""
    blobs = [(x + rnd.uniform(-r, r) * 0.9, y - rnd.uniform(0, r * 0.6), r * rnd.uniform(0.55, 0.85)) for _ in range(4)]
    blobs.sort(key=lambda b: -b[1])
    for bx, by, br in blobs: s += CI(bx, by, br, "#d9c39a", 2.2)
    for bx, by, br in blobs: s += CI(bx - br * 0.25, by - br * 0.3, br * 0.45, "#f2e4c4", 0)
    return '<g opacity="%s">%s</g>' % (op, s)

def dust(k):
    """dust kicked up at the cat's feet, billowing (4 frames)"""
    rnd = random.Random(500 + k)
    s = blur('<ellipse cx="128" cy="214" rx="100" ry="8" fill="#8a6a3a" opacity=".35"/>', 4)
    grow = (0.85, 1.0, 1.12, 0.95)[k]
    for x, y, r in ((34, 210, 11), (58, 214, 8), (222, 210, 11), (198, 214, 8)):
        s += puff(x + (k - 1.5) * (1.5 if x < 128 else -1.5), y, r * grow, rnd)
    # a couple of pebbles and a copper coin lying in the dirt
    s += EL(46, 216, 3.5, 2.5, "#9a8a70", 1.6) + EL(212, 217, 3, 2, "#9a8a70", 1.6)
    return s

def coin_sprite():
    return sprite(coin(0, 0, 12.5))

GLINT = {"kind": "glint", "sprite": "a_spark", "blend": "ADD", "color": GOLDC, "at": "front"}

def A(part): return "thpros_" + part
RARITY = 2

SET = {
    "key": "thpros", "name": "Lucky Prospector", "zone": None, "lua": "LuckyProspector", "file": "lucky_prospector",
    "chest": RARITY,
    "about": "Lucky Prospector set: an Uncommon chest set, a cheerful treasure hunter with a pith helmet, a treasure-map cape and a trusty pick.",
    "preview_fur": "fur_ginger",
    "pieces": [
        {"id": "set_thpros_head", "slot": "head", "kind": "head", "art": A("head"), "name": "Lucky Prospector's Pith Helmet", "rarity": RARITY,
         "icon": "INV_Helmet_15", "word": "helmet",
         "svg": helm(), "layers": {"lens": helm_lens_mask(), "clover": helm_clover_glow()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("head"), "lens"), "scale": 50, "vx": 40, "vy": 8, "color": [0.9, 1.0, 0.95], "blend": "ADD", "alpha": 0.7},
             {"kind": "pulse", "key": K(A("head"), "clover"), "a": [0.0, 0.7], "speed": 1.6, "blend": "ADD"},
             dict(GLINT, n=1, spots=[box(H(*CLOVER_PIN), 12)], size=[12, 18], gap=[1.2, 2.4], color=[0.75, 1.0, 0.6]),
         ]},
        {"id": "set_thpros_shoulders", "slot": "shoulder", "kind": "shoulder", "art": A("shoulders"), "name": "Rope and Lantern Shoulder Pads", "rarity": RARITY,
         "icon": "INV_Shoulder_07", "word": "shoulders",
         "svg": pad(), "layers": dict(frames(4, pad_lantern), glow=pad_glow()),
         "anim": [
             {"kind": "flip", "keys": [K(A("shoulders"), "fl%d" % i) for i in range(1, 5)], "fps": 3},
             {"kind": "pulse", "key": K(A("shoulders"), "glow"), "a": [0.3, 0.85], "speed": 5.0, "blend": "ADD"},
         ]},
        {"id": "set_thpros_chest", "slot": "chest", "kind": "chest", "art": A("chest"), "name": "Mapmaker's Pocket Vest", "rarity": RARITY,
         "icon": "INV_Chest_Leather_04", "word": "vest",
         "svg": chest(), "layers": {"brass": chest_mask()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("chest"), "brass"), "scale": 50, "vx": 35, "vy": 10, "color": [1.0, 0.95, 0.75], "blend": "ADD", "alpha": 0.75},
             dict(GLINT, n=1, spots=[box(B(*COMPASS), 10)], size=[12, 18], gap=[1.4, 2.8]),
         ]},
        {"id": "set_thpros_cape", "slot": "back", "kind": "back", "art": A("cape"), "name": "Patched Treasure Map Cape", "rarity": RARITY,
         "icon": "INV_Misc_Map_01", "word": "cape",
         "svg": cape(), "layers": dict(frames(4, cape_trail), x=cape_x_glow()),
         "anim": [
             {"kind": "flip", "keys": [K(A("cape"), "fl%d" % i) for i in range(1, 5)], "fps": 4},
             {"kind": "pulse", "key": K(A("cape"), "x"), "a": [0.0, 0.8], "speed": 2.0, "blend": "ADD"},
             dict(GLINT, n=1, spots=[box(B(*XMARK), 10)], size=[12, 18], gap=[1.0, 2.2]),
         ]},
        {"id": "set_thpros_weapon", "slot": "main", "kind": "weapon", "art": A("weapon"), "name": "Trusty Prospecting Pick", "rarity": RARITY,
         "icon": "INV_Pick_02", "word": "pick",
         "svg": pick(), "layers": dict(frames(4, horseshoe), mask=pick_mask()),
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("weapon"), "mask"), "scale": 60, "vx": 50, "vy": -12, "color": [1.0, 0.97, 0.85], "blend": "ADD", "alpha": 0.7},
             {"kind": "flip", "keys": [K(A("weapon"), "fl%d" % i) for i in range(1, 5)], "fps": 3},
             dict(GLINT, n=1, spots=[box(R(56, -100), 8)], size=[14, 20], gap=[1.2, 2.4]),
         ]},
        {"id": "set_thpros_aura", "slot": "effect", "kind": "effect", "art": A("aura"), "name": "Lucky Strike Dust", "rarity": RARITY,
         "icon": "INV_Misc_Coin_04", "word": "aura", "glow": (0.85, 0.72, 0.45),
         "fx": {"layer": "back", "anim": "pulse"},
         "layers": dict(frames(4, dust), coin=coin_sprite()),
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [0.9, 0.8, 0.5], "a": [0.04, 0.13], "speed": 1.2, "blend": "ADD", "at": "behind"},
             {"kind": "flip", "keys": [K(A("aura"), "fl%d" % i) for i in range(1, 5)], "fps": 3, "at": "front"},
             # coins tumble down the two side bands only, drifting outward, so they never cross the face
             {"kind": "particles", "sprite": "k_thpros_aura_coin", "n": 3, "box": [10, -10, 104, 120], "vx": [-10, -2], "vy": [55, 80],
              "life": [3.0, 4.2], "size": [34, 40], "sway": 8, "spin": [-4, 4], "at": "front"},
             {"kind": "particles", "sprite": "k_thpros_aura_coin", "n": 3, "box": [408, -10, 502, 120], "vx": [2, 10], "vy": [55, 80],
              "life": [3.0, 4.2], "size": [34, 40], "sway": 8, "spin": [-4, 4], "at": "front"},
             dict(GLINT, n=2, spots=[[40, 120, 472, 440]], size=[12, 18], gap=[0.8, 1.8]),
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
