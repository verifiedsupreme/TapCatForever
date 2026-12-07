"""Hall of Thanes set (1.8.x, WoW: Forever's own dungeon): a candlelit royal tomb beneath Old Ironforge.
A stolen bronze kings' crown with tomb candles on its spires, carved granite guardian pauldrons shedding
grit, a sarcophagus-lid breastplate with a ghostly anvil, a tomb robber's soot cloak hung with stolen
brooches, a hammer whose head is a lit tomb brazier, and the restless thane's ghost looming over a ring
of candles. The whole set is given at once for finishing The Hall of Thanes in WoW (Durgen Dirgehammer).
  python3 tools/sets/hall_of_thanes.py            -> Art/v/k_thanes_*.tga, Art/thanes_*.tga, Sets/HallOfThanes.lua
  python3 tools/set_preview.py tools/sets/hall_of_thanes.py <out>   -> animated preview
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: tomb granite, royal bronze and old gold, spectral ice-blue, candle amber, soot black
GRAN, GRAN2, GRAND = "#8e909c", "#b9bcc6", "#62646f"
BRZ, BRZ2, BRZD = "#c4863c", "#e8b464", "#8a5626"
OLDG, OLDG2 = "#dcb246", "#f6dc84"
ICE, ICE2, ICED = "#7fd0ff", "#d6f3ff", "#3f8fc8"
AMB, AMB2 = "#ffad32", "#ffe08a"
SOOT, SOOT2, SOOTL = "#3a3334", "#4a4142", "#6a5e60"
WAX, WAX2, WAXD = "#f2e2bc", "#fff6dc", "#c9b184"
IRON, IRON2, IRONL = "#4a4650", "#67626e", "#8a8592"
WOOD, WOODD = "#7a4a2a", "#55301a"
COAL, EMB = "#5a1a12", "#ff6a1e"
FLAMEC = [1.0, 0.74, 0.3]
ICEC, AMBC, GRITC = [0.55, 0.85, 1.0], [1.0, 0.72, 0.3], [0.55, 0.53, 0.5]


def A(part): return "thanes_" + part
def H(x, y): return 2 * (128 + 0.8 * (x - 128)), 2 * (32 + 0.8 * (y - 28))       # head space -> 512 canvas
def B(x, y): return 2 * x, 2 * (y + 16)                                            # body space -> 512 canvas
def HAND(x, y):                                                                    # right-paw space -> 512 canvas
    a = math.radians(14)
    return B(166 + x * math.cos(a) - y * math.sin(a), 200 + x * math.sin(a) + y * math.cos(a))
def box(c, w, h): return [round(c[0] - w), round(c[1] - h), round(c[0] + w), round(c[1] + h)]
def frames(n, fn): return {"fl%d" % (k + 1): fn(k) for k in range(n)}
def blur(s): return '<g filter="url(#blur)">%s</g>' % s
def clip(cid, d, inner): return '<defs><clipPath id="%s"><path d="%s"/></clipPath></defs><g clip-path="url(#%s)">%s</g>' % (cid, d, cid, inner)


def candle(x, y, h, w, ink=2.6):
    """a tomb candle stub standing on (x, y), wick on top, wax drips down its sides"""
    s = RC(x - w / 2.0, y - h, w, h, WAX, w * 0.25, ink)
    s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x - w / 2.0, y - h + 1, x - w / 2.0 - 1, y - h * 0.4, x - w * 0.3, y - h * 0.45,
           x - w * 0.15, y - h * 0.7, x - w * 0.05, y - h + 1), WAX2, 0)
    s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x + w * 0.25, y - h + 1, x + w * 0.3, y - h * 0.55, x + w * 0.2, y - h * 0.4), WAXD, 1.4)
    s += LN("M %.1f %.1f L %.1f %.1f" % (x, y - h, x + 0.6, y - h - 3.5), INK, 1.8)
    return s


def flame(x, y, h, w, lean=0.0, ink=3.0, cols=(AMB, AMB2, "#fffbe6")):
    """a sticker flame standing on (x, y): tip h above, base half-width w"""
    tx = x + lean
    out = P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
        x - w, y - h * 0.15, x - w * 0.9, y - h * 0.65, tx, y - h, x + w * 0.9, y - h * 0.65, x + w, y - h * 0.15, x, y + w * 0.6, x - w, y - h * 0.15), cols[0], ink)
    out += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
        x - w * 0.55, y - h * 0.15, x - w * 0.5, y - h * 0.5, x + lean * 0.7, y - h * 0.75, x + w * 0.5, y - h * 0.5, x + w * 0.55, y - h * 0.15, x, y + w * 0.25, x - w * 0.55, y - h * 0.15), cols[1], 0)
    out += EL(x + lean * 0.3, y - h * 0.22, w * 0.25, h * 0.14, cols[2], 0)
    return out


def rune(x, y, s, k):
    """one angular dwarven rune, kind k, centred on (x, y), s its half height"""
    shapes = ["M %.1f %.1f L %.1f %.1f M %.1f %.1f L %.1f %.1f L %.1f %.1f" % (x, y - s, x, y + s, x - s * 0.6, y - s * 0.4, x, y + s * 0.1, x + s * 0.6, y - s * 0.4),
              "M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f" % (x - s * 0.6, y + s, x - s * 0.6, y - s, x + s * 0.6, y, x - s * 0.6, y + s * 0.2),
              "M %.1f %.1f L %.1f %.1f L %.1f %.1f M %.1f %.1f L %.1f %.1f" % (x - s * 0.6, y - s, x + s * 0.6, y, x - s * 0.6, y + s, x, y - s, x, y + s),
              "M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x, y - s, x + s * 0.6, y, x, y + s, x - s * 0.6, y)]
    return shapes[k % len(shapes)]


# ---------------------------------------------------------------- the stolen crown (head space)
CROWN_TILT, CROWN_SCALE = -7, 1.08     # too big and slipped to one side: it was made for a dwarf king
CROWN_TF = "rotate(%d 128 76) translate(128 76) scale(%.2f) translate(-128 -76)" % (CROWN_TILT, CROWN_SCALE)
BAND = "M 40 96 Q 128 78 216 96 L 210 62 Q 128 44 46 62 Z"
SPIRES = [(84, 54, 17, 30), (128, 48, 20, 38), (172, 54, 17, 30)]      # x, base y, half width, height
SMALL_POINTS = [(52, 62, 9, 16), (204, 62, 9, 16)]                     # little crown points at the ends, no candles
def spire_path(x, y, hw, h):
    """a classic crown point: concave sides meeting in a sharp tip"""
    return "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x - hw, y + 6, x - hw * 0.35, y - h * 0.35, x, y - h,
                                                                       x + hw * 0.35, y - h * 0.35, x + hw, y + 6)
def spire_tip(x, y, hw, h): return x, y - h - 8          # top of the drip pan on the finial


CROWN_RUNES = [(64, 78, 0), (90, 74, 1), (166, 74, 2), (192, 78, 3)]
def crown():
    s = ""
    for x, y, hw, h in SMALL_POINTS:
        s += P(spire_path(x, y, hw, h), BRZ, 4) + CI(x, y - h - 2, 3, OLDG, 2.5)
    for x, y, hw, h in SPIRES:
        s += P(spire_path(x, y, hw, h), BRZ, 4.5)
        s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x - hw * 0.6, y + 2, x - hw * 0.3, y - h * 0.3, x - 2, y - h + 6), BRZ2, 2.6)
        s += CI(x, y - h - 2, 3.6, OLDG, 2.5)                                        # the finial knob
        tx, ty = spire_tip(x, y, hw, h)
        s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (tx - 8, ty, tx, ty + 6, tx + 8, ty), OLDG, 2.5)   # drip pan
        s += LN("M %.1f %.1f q 1 3 0 5" % (tx - 5, ty + 1), WAX, 2)                    # wax run over its lip
        s += candle(tx, ty, 13 if x == 128 else 11, 11 if x == 128 else 10)
        s += GEM(x, y - h * 0.22, 4.2 if x == 128 else 3.4, ICE)
    s += P(BAND, BRZ, 5)
    s += clip("thcband", BAND, LN("M 30 90 Q 128 72 226 90", BRZD, 7) + LN("M 40 62 Q 128 44 216 62", BRZ2, 5))
    s += LN("M 44 69 Q 128 52 212 69", OLDG, 3) + LN("M 42 89 Q 128 72 214 89", OLDG, 3)
    for x, y, k in CROWN_RUNES: s += LN(rune(x, y, 6.5, k), BRZD, 3)
    # the royal boss: an old gold plate with an ice-blue stone
    s += P("M 128 58 L 146 72 L 128 88 L 110 72 Z", OLDG, 4) + GEM(128, 73, 7, ICE)
    for x in (52, 204): s += CI(x, 80, 2.6, OLDG2, 1.6)
    return HEAD('<g transform="%s">%s</g>' % (CROWN_TF, s))

def crown_mask():
    return HEAD('<g transform="%s">%s</g>' % (CROWN_TF, P(BAND, "#ffffff", 0)))

def crown_grooves():
    s = "".join(LN(rune(x, y, 6.5, k), AMB2, 3.2) for x, y, k in CROWN_RUNES)
    s = blur("".join(LN(rune(x, y, 6.5, k), AMB, 8) for x, y, k in CROWN_RUNES)) + s
    return HEAD('<g transform="%s">%s</g>' % (CROWN_TF, s))

def crown_wicks():
    """the three wicks on the 512 canvas, after the head transform and the crown's scale and tilt"""
    out = []
    a = math.radians(CROWN_TILT)
    for x, y, hw, h in SPIRES:
        tx, ty = spire_tip(x, y, hw, h)
        ty -= (13 if x == 128 else 11) + 4
        tx, ty = 128 + (tx - 128) * CROWN_SCALE, 76 + (ty - 76) * CROWN_SCALE
        rx = 128 + (tx - 128) * math.cos(a) - (ty - 76) * math.sin(a)
        ry = 76 + (tx - 128) * math.sin(a) + (ty - 76) * math.cos(a)
        out.append(H(rx, ry))
    return out


# ---------------------------------------------------------------- granite guardian pauldrons (body space)
def dome_path():
    cx, cy = SH_C
    return "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 32, cy + 12, cx + 30, cy - 26, cx - 4, cy - 26,
        cx - 42, cy - 24, cx - 42, cy + 16, cx - 6, cy + 26, cx + 32, cy + 12)

def pauldron():
    cx, cy = SH_C
    dome = dome_path()
    s = P(dome, GRAN, 5)
    inner = LN("M %d %d Q %d %d %d %d" % (cx - 34, cy - 4, cx - 30, cy - 20, cx - 10, cy - 20), GRAN2, 4)
    inner += LN("M %d %d l 6 4 l -2 6" % (cx + 16, cy - 16), GRAND, 2) + LN("M %d %d l -5 5" % (cx - 30, cy + 4), GRAND, 2)
    s += clip("thdome", dome, inner)
    # the guardian's face: a heavy brow, deep-set rune eyes, a blocky nose; the beard comes after the rim
    s += P("M %d %d Q %d %d %d %d L %d %d Q %d %d %d %d Z" % (cx - 30, cy - 12, cx - 6, cy - 22, cx + 18, cy - 12, cx + 16, cy - 6, cx - 6, cy - 14, cx - 28, cy - 6), GRAND, 3)
    for ex in (cx - 19, cx + 7): s += EL(ex, cy - 3, 5.5, 3.2, SOOT, 2.5)
    s += P("M %d %d L %d %d L %d %d Q %d %d %d %d Z" % (cx - 9, cy - 8, cx - 3, cy - 8, cx, cy + 4, cx - 6, cy + 7, cx - 12, cy + 4), GRAN2, 2.5)
    rim = "M %d %d Q %d %d %d %d" % (cx - 42, cy + 14, cx - 6, cy + 30, cx + 32, cy + 12)
    s += LN(rim, INK, 11) + LN(rim, BRZ, 7) + LN(rim, BRZ2, 2.2)
    for t in (0.1, 0.9):
        x = (1 - t) ** 2 * (cx - 42) + 2 * (1 - t) * t * (cx - 6) + t * t * (cx + 32)
        y = (1 - t) ** 2 * (cy + 14) + 2 * (1 - t) * t * (cy + 30) + t * t * (cy + 12)
        s += CI(x, y, 3, OLDG, 2)
    # a bronze beard in three braids hanging over the rim, under a carved granite moustache
    beard = "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (
        cx - 26, cy + 6, cx - 6, cy + 2, cx + 14, cy + 6, cx + 16, cy + 28, cx - 6, cy + 42, cx - 28, cy + 28, cx - 26, cy + 6)
    s += P(beard, BRZ, 3.5)
    for bx in (-17, -6, 5):
        s += LN("M %d %d l 3 4 l -3 4 l 3 4 l -3 4 l 3 4" % (cx + bx, cy + 12), BRZD, 2)
        s += LN("M %d %d q 4 3 8 0" % (cx + bx - 4, cy + 10), BRZ2, 1.6)
    s += CI(cx - 6, cy + 39, 2.6, OLDG, 1.8)
    must = "M %d %d Q %d %d %d %d Q %d %d %d %d" % (cx - 24, cy + 12, cx - 16, cy + 2, cx - 6, cy + 6, cx + 4, cy + 2, cx + 12, cy + 12)
    s += LN(must, INK, 8) + LN(must, GRAN2, 4)
    # a bronze crest on top
    s += P("M %d %d L %d %d L %d %d Z" % (cx - 14, cy - 24, cx - 6, cy - 40, cx + 2, cy - 24), BRZ, 3.5)
    return BOTH(s)

def sprite(inner, S=32):
    """a small particle sprite: the drawing centred in an exact S x S box (faint corner dots fix the crop)"""
    dots = '<rect x="2" y="2" width="1" height="1" fill="#fff" opacity=".03"/><rect x="%d" y="%d" width="1" height="1" fill="#fff" opacity=".03"/>' % (1 + S, 1 + S)
    return '<g transform="translate(%.1f %.1f)">%s</g>%s' % (2 + S / 2.0, 2 + S / 2.0, inner, dots)

def grit():
    """a little clump of falling stone: three lumps of grit (tinted grey by the particle colour)"""
    s = P("M -11 -2 L -6 -8 L 1 -6 L 2 1 L -4 5 L -10 3 Z", "#f2efea", 3)
    s += P("M 3 -4 L 9 -6 L 12 0 L 8 5 L 3 3 Z", "#dcd8d2", 3)
    s += P("M -3 6 L 2 5 L 4 10 L -1 12 L -4 10 Z", "#e6e2dc", 2.6)
    s += LN("M -8 -4 L -4 -6", "#ffffff", 1.6)
    return sprite(s)

def pauldron_eyes():
    cx, cy = SH_C
    s = blur("".join(EL(ex, cy - 3, 9, 6, AMB, 0) for ex in (cx - 19, cx + 7)))
    s += "".join(EL(ex, cy - 3, 3.6, 1.8, AMB2, 0) for ex in (cx - 19, cx + 7))
    return BOTH(s)


# ---------------------------------------------------------------- sarcophagus-lid breastplate (body space)
TBRZ, TBRZ2, TBRZD, VERD = "#8e5f2e", "#b98446", "#5e3a1a", "#6f8f78"      # tarnished bronze and verdigris
LID = "M 128 120 L 172 134 L 166 214 L 90 214 L 84 134 Z"
# the anvil, horn pointing left, standing on the effigy's beard above the paws
ANVIL = ("M 102 145 L 158 145 L 158 156 L 146 158 Q 139 160 139 165 L 141 171 L 151 171 L 151 176 L 105 176 L 105 171 "
         "L 115 171 L 117 165 Q 116 159 108 157 Q 94 155 80 148 Q 92 145 102 145 Z")
def chest():
    s = P(BODY_OUT, TBRZ, 7)
    plate = LN("M 66 130 Q 62 170 66 214", TBRZ2, 6) + LN("M 190 130 Q 196 170 190 214", TBRZD, 9)
    for x, y, rx, ry, r in ((70, 150, 7, 4, 20), (76, 192, 5, 3, -10), (186, 172, 6, 4, 30), (180, 132, 4, 3, 0)):
        plate += EL(x, y, rx, ry, VERD, 0, r) + EL(x + 3, y + 2, rx * 0.5, ry * 0.5, "#88aa92", 0, r)
    s += clip("thbody", BODY_OUT, plate)
    for x, y, k in ((74, 170, 1), (182, 154, 2), (182, 194, 0)): s += LN(rune(x, y, 6, k), TBRZD, 2.6)
    # the granite lid: the carved effigy of a dwarf king, his braided beard spreading under the anvil
    s += P(LID, GRAN, 5)
    beard = "M 100 136 Q 128 146 156 136 Q 164 170 150 204 L 140 212 L 128 202 L 116 212 L 106 204 Q 92 170 100 136 Z"
    s += clip("thlid", LID, LN("M 90 138 L 128 124 L 166 138", GRAN2, 4) + LN("M 164 140 L 160 214", GRAND, 5)
              + P(beard, GRAND, 0) + "".join(LN("M %d 150 Q %d 176 %d 206" % (x, x + (x - 128) * 0.25, x + (x - 128) * 0.1), GRAN, 2.4) for x in (106, 117, 139, 150)))
    s += LN("M 128 126 L 166 139 L 161 208 L 95 208 L 90 139 Z", TBRZ2, 2.4)
    # the effigy's carved brow, shut eyes and heavy moustache, just under the cat's chin
    s += LN("M 112 133 q 5 3 10 0 M 134 133 q 5 3 10 0", INK, 2.2)
    must = "M 98 143 Q 112 132 128 138 Q 144 132 158 143"
    s += LN(must, INK, 8) + LN(must, GRAN2, 4)
    for bx in (112, 144): s += CI(bx, 206, 3.2, TBRZ2, 2)                                    # bronze braid rings
    s += P(ANVIL, IRON, 4.5) + LN("M 104 148.5 L 156 148.5", IRONL, 2.4) + LN("M 86 149 Q 96 151 104 151", IRON2, 2)
    s += LN("M 121 163 L 135 163", ICED, 2.5)
    s += RC(58, 202, 140, 12, TBRZ, 4, 5) + "".join(CI(x, 208, 3, TBRZ2, 1.8) for x in (72, 94, 162, 184))
    return s

def chest_mask():
    return P(BODY_OUT, "#ffffff", 0)

def chest_anvil():
    """the ghostly ice-blue light running round the anvil's outline (pulses)"""
    outside = '<defs><clipPath id="thanvout"><path clip-rule="evenodd" d="M 0 0 L 256 0 L 256 256 L 0 256 Z %s"/></clipPath></defs>' % ANVIL
    halo = '%s<g clip-path="url(#thanvout)">%s</g>' % (outside, blur(LN(ANVIL, ICE, 8)))
    return halo + LN(ANVIL, ICE2, 2.4) + LN("M 121 163 L 135 163", ICE2, 3)


# ---------------------------------------------------------------- the tomb robber's soot cloak (side drapes)
ASH, CHAR, RUBY = "#6e6466", "#1e1714", "#d8324a"
# stolen heirlooms, three a side, each a different piece of jewellery, stitched on wherever they would fit
BROOCHES = (((0.22, "cameo"), (0.47, "diamond"), (0.80, "boss")), ((0.30, "boss"), (0.56, "cameo"), (0.78, "diamond")))
def brooch_points():
    out = []
    for side, picks in zip(DRAPE_EDGE, BROOCHES):
        (x0, y0), (x1, y1), (x2, y2) = side
        sg = 1 if x0 < 128 else -1
        for u, kind in picks:
            x = (1 - u) ** 2 * x0 + 2 * (1 - u) * u * x1 + u * u * x2
            y = (1 - u) ** 2 * y0 + 2 * (1 - u) * u * y1 + u * u * y2
            out.append((x + sg * 9, y, kind))
    return out

def brooch(x, y, kind):
    if kind == "cameo":          # an oval cameo: an ivory profile on a gold frame
        s = EL(x, y, 7.5, 9.5, OLDG, 3) + EL(x, y, 5, 7, "#e9d6c0", 0)
        s += P("M %.1f %.1f q 3 -1 2 3 l 2 1 l -2 1 q 1 3 -2 4 Z" % (x - 1, y - 5), "#a8836a", 0)
        return s
    if kind == "diamond":        # a diamond-set lozenge
        d = "M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x, y - 10, x + 7.5, y, x, y + 10, x - 7.5, y)
        return P(d, OLDG, 3) + P("M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x, y - 5.5, x + 4, y, x, y + 5.5, x - 4, y), ICE2, 1.6)
    s = CI(x, y, 8.5, BRZ, 3)    # a round boss with a ruby
    for k in range(6):
        a = k * math.pi / 3
        s += CI(x + 6 * math.cos(a), y + 6 * math.sin(a), 1.4, OLDG2, 0)
    return s + GEM(x, y, 3.6, RUBY)

HEMS = ((((26, 186), (64, 212)), 1), (((230, 186), (192, 212)), -1))
def tatters(p0, p1, rnd):
    """the charred, ragged hem of one drape: a filled strip with torn teeth hanging below; also the hottest notches"""
    n = 9
    top, bot, hot = [], [], []
    for i in range(n + 1):
        t = i / float(n)
        x = p0[0] + (p1[0] - p0[0]) * t
        y = p0[1] + (p1[1] - p0[1]) * t
        top.append((x, y - 10))
        deep = (rnd.uniform(5, 11) if i % 2 else rnd.uniform(0, 3))
        bot.append((x + rnd.uniform(-1.5, 1.5), y + deep))
        if i % 2 == 0 and i in (2, 6): hot.append((x, y + deep))
    d = "M " + " L ".join("%.1f %.1f" % p for p in top + bot[::-1]) + " Z"
    return d, bot, hot

def cape():
    rnd = random.Random(7)
    s = "".join(P(p, SOOT, 5) for p in DRAPE_OUT)
    for i, p in enumerate(DRAPE_IN):
        sg = 1 if i == 0 else -1
        ash = ""
        for (x, y, rx, ry) in ((52, 150, 9, 5), (44, 178, 7, 4), (62, 132, 6, 3), (40, 196, 8, 3)):
            ash += EL(128 + sg * (x - 128), y, rx, ry, ASH, 0, 30 * sg)
        ash += LN("M %.1f 140 Q %.1f 170 %.1f 200" % (128 + sg * (48 - 128), 128 + sg * (40 - 128), 128 + sg * (46 - 128)), SOOTL, 2.5)
        s += P(p, SOOT2, 3) + clip("thdrape%d" % i, p, '<g opacity=".55">%s</g>' % ash)
    for i, side in enumerate(DRAPE_EDGE):
        pts = qpts(*side, n=8)
        sg = 1 if pts[0][0] < 128 else -1
        d = "M " + " L ".join("%.1f %.1f" % (x + sg * 5, y) for x, y in pts[1:])
        s += LN(d, SOOTL, 2.5)
        for x, y in pts[3:8:2]: s += EL(x + sg * 20, y + 4, 5, 3, "#1a1617", 0, 20 * sg)       # singed holes
    # charred, torn hems: brown-black tatters with a dark ember line inside
    for (p0, p1), sg in HEMS:
        d, bot, hot = tatters(p0, p1, rnd)
        s += P(d, CHAR, 3.5)
        for x, y in bot[1::3]: s += LN("M %.1f %.1f l 1 -6" % (x, y - 2), "#4a2a1c", 1.8)              # torn threads
    # the stolen brooches
    for x, y, kind in brooch_points():
        s += brooch(x, y, kind)
    return s

def cape_hem():
    """the embers under the charred hems (pulses): a soft glow, and fine amber only on the hottest notches"""
    s = ""
    rnd = random.Random(7)
    for (p0, p1), sg in HEMS:
        d, bot, hot = tatters(p0, p1, rnd)
        s += blur("".join(EL(x, y + 1, 6, 4, EMB, 0) for x, y in bot[::2]))
        for x, y in hot: s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x - 3, y - 2, x, y, x + 3, y - 2), AMB2, 1.8)
    return s


# ---------------------------------------------------------------- Magmatus' brazier hammer (right paw)
BRAZ_Y = -142     # the brazier sits high on the shaft, above the cat's ear line, so the head never covers the face
def hammer():
    d = 24            # the whole head is raised this much above where a plain hammer's would be
    s = RC(-5, -104 - d, 10, 136 + d, WOOD, 4, 4) + LN("M -2 %d L -2 26" % (-96 - d), "#9a6640", 2)
    for y in (-96, -60, -26): s += RC(-7.5, y, 15, 8, BRZ, 2.5, 3)
    s += RC(-7, 10, 14, 22, WOODD, 3, 3.5) + LN("M -7 16 L 7 22 M -7 24 L 7 30", BRZ, 2)
    s += P("M -9 32 L 9 32 L 6 44 L -6 44 Z", BRZ, 3.5)
    # the hammer's striking faces either side of the brazier: a long face outward, a short peen towards the cat
    for sg, x0, x1 in ((-1, -30, -40), (1, 26, 46)):
        face = "M %d %d L %d %d L %d %d L %d %d Z" % (x0, -128 - d, x1, -126 - d, x1, -98 - d, x0, -96 - d)
        s += P(face, IRON2, 4) + RC(x1 - (6 if sg > 0 else 0), -130 - d, 6, 36, BRZ, 2, 3.5)
        if sg > 0: s += LN("M %d %d L %d %d" % (30, -124 - d, 30, -100 - d), IRONL, 2)
    # the brazier: an iron bowl on a collar, banded in bronze, coals inside
    s += P("M -10 %d L 10 %d L 14 %d L -14 %d Z" % (-100 - d, -100 - d, -90 - d, -90 - d), BRZ, 3.5)
    bowl = "M -34 {a} L 34 {a} Q 32 {b} 18 {c} L -18 {c} Q -32 {b} -34 {a} Z".format(a=-138 - d, b=-108 - d, c=-100 - d)
    s += P(bowl, IRON, 4.5)
    s += clip("thbowl", bowl, LN("M -26 %d Q -24 %d -12 %d" % (-134 - d, -112 - d, -104 - d), IRONL, 3))
    s += LN("M -32 %d Q 0 %d 32 %d" % (-126 - d, -122 - d, -126 - d), BRZ, 3.5) + LN("M -24 %d Q 0 %d 24 %d" % (-110 - d, -106 - d, -110 - d), BRZ, 3)
    for x in (-18, 0, 18): s += RC(x - 4, -124 - d, 8, 10, "#2a1410", 1.5, 2)          # vent slots
    s += EL(0, BRAZ_Y + 4, 34, 6, "#2a1410", 4)
    return RHAND(s)

def hammer_coals(k):
    rnd = random.Random(40 + k)
    s = ""
    y0 = BRAZ_Y + 2
    for i, x in enumerate((-24, -12, 0, 12, 24)):
        r = 7 + rnd.uniform(0, 2)
        s += CI(x + rnd.uniform(-1.5, 1.5), y0 - (3 if i % 2 else 0), r, COAL if (i + k) % 3 else "#7a2414", 2.5)
        s += CI(x + rnd.uniform(-2, 2), y0 - 1 - (3 if i % 2 else 0), r * 0.45, EMB if (i + k) % 2 else AMB, 0)
    flames = ""
    for j, (x, h, w) in enumerate(((-14, 22, 8), (0, 32, 10), (14, 24, 8))):
        hh = h * (0.8 + 0.25 * ((j + k) % 3) / 2.0)
        flames += flame(x, y0 - 2, hh, w, lean=(-4, 3, 5)[(j + k) % 3], ink=3)
    return RHAND(flames + s)

def hammer_glow():
    return RHAND(blur(CI(0, BRAZ_Y - 8, 32, EMB, 0)) + blur(CI(0, BRAZ_Y - 4, 18, AMB, 0)))


# ---------------------------------------------------------------- aura: the restless thane over a ring of candles
CANDLES = [(14, 194, 22, 11), (30, 216, 18, 10), (60, 232, 15, 9), (100, 238, 13, 8), (242, 194, 22, 11), (226, 216, 18, 10), (196, 232, 15, 9), (156, 238, 13, 8)]
def aura_candles():
    s = ""
    for x, y, h, w in CANDLES:
        s += EL(x, y, w * 0.9, 2.6, WAXD, 1.8)          # a little puddle of wax
        s += candle(x, y, h, w, ink=2.4)
    return s

def candle_wicks():
    return [B(x, y - h - 4) for x, y, h, w in CANDLES]

def ghost(k):
    """the restless thane, drawn for ADD blending behind the cat: a crowned, bearded dwarf king leaning in from the
    upper left, one bent arm with the hand resting on the cat's head, his robe trailing off into wisps (bobs on frame k)"""
    dy = 3.0 * math.sin(k * 2 * math.pi / 3)
    sw = 3.0 * math.sin(k * 2 * math.pi / 3 + 1.2)
    G, G2, GL, GW = "#245e9a", "#4a9be0", "#9fdcff", "#e6f9ff"
    s = ""
    # robe: from the shoulders (leaning in over the cat) down the left side, ending in tattered wisps; kept well
    # inside the canvas so its blur fades out before the edge
    robe = ("M 24 %.1f Q 56 %.1f 98 %.1f L 72 %.1f Q 50 %.1f 42 %.1f Q 34 %.1f 28 %.1f Q 22 %.1f 22 %.1f Z") % (
        64 + dy, 40 + dy, 58 + dy, 150 + dy, 172 + dy, 196 + dy + sw, 180 + dy, 200 + dy - sw, 178 + dy, 140 + dy)
    s += blur(P(robe, G, 0)) + LN(robe, G2, 3, .9)
    for j, x in enumerate((28, 38, 50)):
        s += LN("M %.1f %.1f q %.1f 10 %.1f 22" % (x, 186 + dy + j * 3, 4 + sw, -3), G2, 4, .8)
    # one arm, bent at the elbow, the hand resting on the top of the cat's head (fainter than the face)
    arm = "M 84 %.1f Q 80 %.1f 104 %.1f" % (54 + dy, 2 + dy, 6 + dy - sw * 0.5)
    s += '<g opacity=".6">%s</g>' % blur(LN(arm, G, 18)) + LN(arm, G2, 10, .5) + LN(arm, GL, 2.5, .5)
    hx, hy = 112, 12 + dy - sw * 0.5
    s += '<g opacity=".6">%s</g>' % blur(EL(hx, hy, 14, 11, G, 0)) + '<g opacity=".55">%s</g>' % EL(hx, hy, 10, 8, G2, 0)
    for fx, fy in ((-4, 12), (2, 13), (8, 11), (12, 7)):
        s += LN("M %.1f %.1f l %.1f %.1f" % (hx + fx * 0.6, hy + 3, fx * 0.4, fy), GL, 3.5, .55)
    # head, 1.3x, leaning in towards the cat beside its left ear
    hx, hy = 46, 30 + dy
    head = '<g transform="translate(%.1f %.1f) rotate(9) scale(1.3) translate(%.1f %.1f)">' % (hx, hy, -hx, -hy)
    head += blur(EL(hx, hy + 6, 22, 26, G, 0))
    head += EL(hx, hy, 20, 18, G2, 0)
    # beard: broad and braided, falling over the chest
    beard = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
        hx - 22, hy + 4, hx - 26, hy + 40, hx, hy + 62 + sw, hx + 26, hy + 40, hx + 22, hy + 4, hx, hy + 16, hx - 22, hy + 4)
    head += P(beard, G2, 0) + LN(beard, GL, 2.5)
    for bx in (-10, 0, 10): head += LN("M %.1f %.1f q 3 14 0 30" % (hx + bx, hy + 18), GL, 2, .9)
    head += CI(hx, hy + 60 + sw, 4, GW, 0)
    # thane's crown
    head += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (
        hx - 20, hy - 10, hx - 22, hy - 28, hx - 9, hy - 18, hx, hy - 32, hx + 9, hy - 18, hx + 22, hy - 28, hx + 20, hy - 10), GL, 0)
    head += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (hx - 21, hy - 10, hx, hy - 14, hx + 21, hy - 10), GW, 3)
    # heavy brows, glowing eyes, a big nose and moustache
    head += LN("M %.1f %.1f L %.1f %.1f M %.1f %.1f L %.1f %.1f" % (hx - 16, hy - 6, hx - 4, hy - 2, hx + 16, hy - 6, hx + 4, hy - 2), GW, 3.5)
    for ex in (-8, 8): head += CI(hx + ex, hy + 2, 3.2, GW, 0)
    head += EL(hx, hy + 8, 4, 5, GL, 0)
    head += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f" % (hx - 14, hy + 16, hx - 6, hy + 10, hx, hy + 13, hx + 6, hy + 10, hx + 14, hy + 16), GW, 3)
    head += "</g>"
    return s + head


SET = {
    "key": "thanes", "name": "Hall of Thanes", "foreverDungeon": "thanes", "lua": "HallOfThanes", "file": "hall_of_thanes",
    "about": "Hall of Thanes set: a candlelit royal tomb under Old Ironforge, bronze and granite with ice-blue thane ghosts, given whole for finishing The Hall of Thanes in WoW.",
    "preview_fur": "fur_ginger",
    "pieces": [
        {"id": "set_thanes_crown", "slot": "head", "kind": "head", "art": A("crown"), "name": "Dirgehammer's Stolen Crown", "rarity": 5,
         "icon": "INV_Crown_01", "boss": "Durgen Dirgehammer", "word": "crown",
         "svg": crown(), "layers": {"mask": crown_mask(), "grooves": crown_grooves()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("crown"), "mask"), "scale": 130, "vx": 36, "vy": 0, "color": [1.0, 0.9, 0.65],
              "blend": "ADD", "alpha": 0.55},
             {"kind": "pulse", "key": K(A("crown"), "grooves"), "a": [0.15, 1.0], "speed": 1.6, "blend": "ADD"},
         ] + [
             {"kind": "glint", "sprite": "t_flame", "n": 1, "spots": [box(w, 2, 2)], "life": 1.5, "size": [40, 50], "gap": [0.05, 0.35],
              "color": FLAMEC, "at": "front"} for w in crown_wicks()
         ]},
        {"id": "set_thanes_shoulders", "slot": "shoulder", "kind": "shoulder", "art": A("shoulders"), "name": "Plunder's Granite Pauldrons", "rarity": 4,
         "icon": "INV_Shoulder_10", "boss": "Plunder", "word": "shoulders",
         "svg": pauldron(), "layers": {"eyes": pauldron_eyes(), "grit": grit()},
         "anim": [
             {"kind": "pulse", "key": K(A("shoulders"), "eyes"), "a": [0.1, 1.0], "speed": 1.4, "blend": "ADD"},
             {"kind": "particles", "sprite": "k_" + A("shoulders") + "_grit", "n": 3, "box": [56, 300, 170, 330],
              "vx": [-6, 6], "vy": [24, 46], "life": [1.0, 1.6], "size": [10, 14], "spin": [-1.5, 1.5], "color": GRITC, "alpha": 1.0, "at": "front"},
             {"kind": "particles", "sprite": "k_" + A("shoulders") + "_grit", "n": 3, "box": [342, 300, 456, 330],
              "vx": [-6, 6], "vy": [24, 46], "life": [1.0, 1.6], "size": [10, 14], "spin": [-1.5, 1.5], "color": GRITC, "alpha": 1.0, "at": "front"},
         ]},
        {"id": "set_thanes_chest", "slot": "chest", "kind": "chest", "art": A("chest"), "name": "Runebound Tomb-Plate", "rarity": 4,
         "icon": "INV_Chest_Plate07", "boss": "Faldrim Anvilmar", "word": "chest",
         "svg": chest(), "layers": {"mask": chest_mask(), "anvil": chest_anvil()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("chest"), "mask"), "scale": 90, "vx": 46, "vy": 0, "color": [1.0, 0.88, 0.6],
              "blend": "ADD", "alpha": 0.45},
             {"kind": "pulse", "key": K(A("chest"), "anvil"), "a": [0.1, 0.8], "speed": 1.5, "blend": "ADD"},
         ]},
        {"id": "set_thanes_cape", "slot": "back", "kind": "back", "art": A("cape"), "name": "Tomb Robber's Soot Cloak", "rarity": 4,
         "icon": "INV_Misc_Cape_10", "boss": "Durgen Dirgehammer", "word": "cloak",
         "svg": cape(), "layers": {"hem": cape_hem()},
         "anim": [
             {"kind": "pulse", "key": K(A("cape"), "hem"), "a": [0.2, 0.9], "speed": 2.2, "blend": "ADD", "flicker": True},
             {"kind": "glint", "sprite": "t_sparkle", "n": 2, "spots": [box(B(x, y), 5, 5) for x, y, _ in brooch_points()], "life": 0.8, "size": [12, 18],
              "gap": [0.6, 1.6], "color": [1.0, 0.92, 0.7], "at": "front"},
             {"kind": "particles", "sprite": "a_ember", "n": 3, "box": [56, 404, 128, 436], "vx": [-14, 0], "vy": [-40, -20], "life": [0.9, 1.5],
              "size": [8, 12], "color": AMBC, "blend": "ADD", "sway": 5, "at": "behind"},
             {"kind": "particles", "sprite": "a_ember", "n": 3, "box": [384, 404, 456, 436], "vx": [0, 14], "vy": [-40, -20], "life": [0.9, 1.5],
              "size": [8, 12], "color": AMBC, "blend": "ADD", "sway": 5, "at": "behind"},
         ]},
        {"id": "set_thanes_hammer", "slot": "main", "kind": "weapon", "art": A("hammer"), "name": "Magmatus' Brazier Hammer", "rarity": 5,
         "icon": "INV_Hammer_09", "boss": "Magmatus", "word": "hammer",
         "svg": hammer(), "layers": dict(frames(3, hammer_coals), glow=hammer_glow()),
         "anim": [
             {"kind": "pulse", "key": K(A("hammer"), "glow"), "a": [0.3, 0.9], "speed": 2.6, "blend": "ADD", "flicker": True},
             {"kind": "flip", "keys": [K(A("hammer"), "fl%d" % i) for i in range(1, 4)], "fps": 8},
             {"kind": "particles", "sprite": "a_ember", "n": 5, "box": box(HAND(0, BRAZ_Y - 42), 22, 8), "vx": [-12, 12], "vy": [-70, -40], "life": [0.8, 1.3],
              "size": [8, 13], "color": [1.0, 0.6, 0.2], "color2": [1.0, 0.85, 0.4], "blend": "ADD", "sway": 6, "at": "front"},
         ]},
        {"id": "set_thanes_aura", "slot": "effect", "kind": "effect", "art": "fx_thanes_vigil", "name": "Faldrim's Restless Vigil", "rarity": 4,
         "icon": "Spell_Holy_PrayerOfSpirit", "boss": "Faldrim Anvilmar", "word": "aura", "glow": (0.55, 0.8, 1.0),
         "fx": {"layer": "back", "anim": "float"},
         "layers": dict(frames(3, ghost), candles=aura_candles()),
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [0.5, 0.8, 1.0], "a": [0.2, 0.5], "speed": 1.2, "blend": "ADD", "at": "behind"},
             {"kind": "flip", "keys": [K("fx_thanes_vigil", "fl%d" % i) for i in range(1, 4)], "fps": 3, "alpha": 0.95, "blend": "ADD", "at": "behind"},
             {"kind": "pulse", "key": K("fx_thanes_vigil", "candles"), "a": [1.0, 1.0], "speed": 1.0, "at": "front"},
             {"kind": "glint", "sprite": "t_flame", "n": 6, "spots": [box(w, 2, 2) for w in candle_wicks()], "life": 1.4, "size": [38, 50],
              "gap": [0.05, 0.25], "color": FLAMEC, "at": "front"},
             {"kind": "particles", "sprite": "a_wisp", "n": 4, "box": [30, 300, 482, 460], "vx": [-8, 8], "vy": [-34, -18], "life": [1.8, 2.8],
              "size": [22, 32], "color": ICEC, "blend": "ADD", "sway": 10, "at": "behind"},
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
