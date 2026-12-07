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
SOOT, SOOT2, SOOTL = "#2b2627", "#433a3b", "#5c5052"
WAX, WAX2, WAXD = "#f2e2bc", "#fff6dc", "#c9b184"
IRON, IRON2, IRONL = "#4a4650", "#67626e", "#8a8592"
WOOD, WOODD = "#7a4a2a", "#55301a"
COAL, EMB = "#5a1a12", "#ff6a1e"
FLAMEC = [1.0, 0.74, 0.3]
ICEC, AMBC, DUSTC = [0.55, 0.85, 1.0], [1.0, 0.72, 0.3], [0.72, 0.7, 0.68]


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
CROWN_TF = "rotate(-4 128 76)"         # slipped a little to one side: it was made for a dwarf king
BAND = "M 40 96 Q 128 78 216 96 L 210 62 Q 128 44 46 62 Z"
SPIRES = [(84, 54, 19, 24), (128, 48, 22, 30), (172, 54, 19, 24)]      # x, base y, half width, height
def spire_path(x, y, hw, h):
    return "M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - hw, y + 6, x - hw * 0.55, y - h, x + hw * 0.55, y - h, x + hw, y + 6)
def spire_tip(x, y, hw, h): return x, y - h - 4


CROWN_RUNES = [(64, 78, 0), (90, 74, 1), (166, 74, 2), (192, 78, 3)]
def crown():
    s = ""
    for x, y, hw, h in SPIRES:
        s += P(spire_path(x, y, hw, h), BRZ, 4.5)
        s += LN("M %.1f %.1f L %.1f %.1f" % (x - hw * 0.5, y + 2, x - hw * 0.3, y - h + 3), BRZ2, 3)
        s += RC(x - hw * 0.7, y - h - 4, hw * 1.4, 7, OLDG, 2, 3.5)               # cap plate
        s += candle(x, y - h - 4, 13 if x == 128 else 11, 11 if x == 128 else 10)
        s += GEM(x, y - h * 0.35, 4.5 if x == 128 else 3.5, ICE)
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
    """the three wicks on the 512 canvas, after the head transform and the crown's tilt"""
    out = []
    a = math.radians(-4)
    for x, y, hw, h in SPIRES:
        tx, ty = spire_tip(x, y, hw, h)
        ty -= (13 if x == 128 else 11) + 4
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
    # the guardian's face: a heavy brow, rune-slot eyes, a blocky nose, a bronze-trimmed beard on the rim
    s += P("M %d %d Q %d %d %d %d L %d %d Q %d %d %d %d Z" % (cx - 30, cy - 8, cx - 6, cy - 18, cx + 18, cy - 8, cx + 16, cy - 2, cx - 6, cy - 10, cx - 28, cy - 2), GRAND, 3)
    for ex in (cx - 19, cx + 7): s += RC(ex - 6, cy - 2, 12, 6, SOOT, 2, 2.5)
    s += P("M %d %d L %d %d L %d %d L %d %d Z" % (cx - 9, cy - 4, cx - 3, cy - 4, cx - 1, cy + 9, cx - 11, cy + 9), GRAN2, 2.5)
    beard = "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx - 30, cy + 10, cx - 6, cy + 4, cx + 22, cy + 10,
        cx + 14, cy + 30, cx - 6, cy + 32, cx - 26, cy + 30, cx - 30, cy + 10)
    s += P(beard, GRAN2, 3.5)
    for bx in (-20, -10, 0, 10): s += LN("M %d %d q 2 8 -1 14" % (cx + bx, cy + 12), GRAND, 2)
    rim = "M %d %d Q %d %d %d %d" % (cx - 42, cy + 14, cx - 6, cy + 30, cx + 32, cy + 12)
    s += LN(rim, INK, 11) + LN(rim, BRZ, 7) + LN(rim, BRZ2, 2.2)
    for t in (0.15, 0.5, 0.85):
        x = (1 - t) ** 2 * (cx - 42) + 2 * (1 - t) * t * (cx - 6) + t * t * (cx + 32)
        y = (1 - t) ** 2 * (cy + 14) + 2 * (1 - t) * t * (cy + 30) + t * t * (cy + 12)
        s += CI(x, y, 3, OLDG, 2)
    # a bronze crest on top
    s += P("M %d %d L %d %d L %d %d Z" % (cx - 14, cy - 24, cx - 6, cy - 40, cx + 2, cy - 24), BRZ, 3.5)
    return BOTH(s)

def pauldron_eyes():
    cx, cy = SH_C
    s = blur("".join(EL(ex, cy + 1, 10, 6, AMB, 0) for ex in (cx - 19, cx + 7)))
    s += "".join(RC(ex - 4.5, cy - 0.5, 9, 3, AMB2, 1.5, 0) for ex in (cx - 19, cx + 7))
    return BOTH(s)


# ---------------------------------------------------------------- sarcophagus-lid breastplate (body space)
LID = "M 128 128 L 160 142 L 152 214 L 104 214 L 96 142 Z"
ANVIL = "M 106 156 L 150 156 Q 154 156 156 152 L 158 160 Q 148 164 142 166 L 138 174 L 146 180 L 110 180 L 118 174 L 114 166 Q 106 164 100 158 Z"
def chest():
    s = P(BODY_OUT, BRZ, 5)
    s += clip("thbody", BODY_OUT, LN("M 66 130 Q 62 170 66 214", BRZ2, 6) + LN("M 190 130 Q 196 170 190 214", BRZD, 8))
    for x, y, k in ((78, 160, 1), (78, 188, 3), (178, 160, 2), (178, 188, 0)): s += LN(rune(x, y, 6, k), BRZD, 2.6)
    s += P(LID, GRAN, 4.5)
    s += clip("thlid", LID, LN("M 100 144 L 128 132 L 156 144", GRAN2, 4) + LN("M 150 160 L 146 214", GRAND, 4))
    s += LN("M 128 136 L 152 147 L 146 208 L 110 208 L 104 147 Z", OLDG, 2.4)
    s += P(ANVIL, IRON2, 3.5) + LN("M 110 160 L 150 160", IRONL, 2)
    s += LN("M 118 170 L 138 170", ICED, 2.5)
    s += RC(58, 202, 140, 12, BRZ, 4, 4) + "".join(CI(x, 208, 3, OLDG2, 1.8) for x in (72, 94, 162, 184))
    return s

def chest_mask():
    return P(BODY_OUT, "#ffffff", 0)

def chest_anvil():
    return blur(P(ANVIL, ICE, 0)) + LN("M 110 160 L 150 160", ICE2, 2.5) + LN("M 118 170 L 138 170", ICE2, 3) + CI(128, 192, 3, ICE2, 0)


# ---------------------------------------------------------------- the tomb robber's soot cloak (side drapes)
def brooch_points():
    out = []
    for side in DRAPE_EDGE:
        pts = qpts(*side, n=8)
        sg = 1 if pts[0][0] < 128 else -1
        for x, y in (pts[2], pts[4], pts[6]): out.append((x + sg * 11, y))
    return out

def burnt_hem(p0, p1, sg, rnd):
    """a ragged, scorched hem between p0 and p1 (zigzag), ember-lit"""
    n = 7
    pts = []
    for i in range(n + 1):
        t = i / float(n)
        x = p0[0] + (p1[0] - p0[0]) * t
        y = p0[1] + (p1[1] - p0[1]) * t + (6 if i % 2 else -2) + rnd.uniform(-1.5, 1.5)
        pts.append((x, y))
    return "M " + " L ".join("%.1f %.1f" % p for p in pts)

def cape():
    rnd = random.Random(7)
    s = "".join(P(p, SOOT, 5) for p in DRAPE_OUT) + "".join(P(p, SOOT2, 3) for p in DRAPE_IN)
    for i, side in enumerate(DRAPE_EDGE):
        pts = qpts(*side, n=8)
        sg = 1 if pts[0][0] < 128 else -1
        d = "M " + " L ".join("%.1f %.1f" % (x + sg * 5, y) for x, y in pts[1:])
        s += LN(d, SOOTL, 2.5)
        # soot smudges and a few singed holes
        for x, y in pts[3:8:2]: s += EL(x + sg * 20, y + 4, 5, 3, "#1a1617", 0, 20 * sg)
    # scorched hems along the bottom of each drape
    for (p0, p1), sg in ((((30, 196), (62, 210)), 1), (((226, 196), (194, 210)), -1)):
        hem = burnt_hem(p0, p1, sg, rnd)
        s += LN(hem, INK, 7) + LN(hem, "#7a2a12", 4.5) + LN(hem, EMB, 2)
    # stolen heirloom brooches stitched along the edge
    for x, y in brooch_points():
        s += CI(x, y, 7, BRZ, 3) + CI(x, y, 4.2, OLDG, 0) + GEM(x, y, 2.8, ICE)
        s += LN("M %.1f %.1f l -3 -3 M %.1f %.1f l 3 -3" % (x - 6, y + 6, x + 6, y + 6), WAXD, 1.5)
    return s

def cape_hem():
    s = ""
    rnd = random.Random(7)
    for (p0, p1), sg in ((((30, 196), (62, 210)), 1), (((226, 196), (194, 210)), -1)):
        hem = burnt_hem(p0, p1, sg, rnd)
        s += blur(LN(hem, EMB, 10)) + LN(hem, AMB2, 2.2)
    return s


# ---------------------------------------------------------------- Magmatus' brazier hammer (right paw)
BRAZ_Y = -118
def hammer():
    s = RC(-5, -104, 10, 136, WOOD, 4, 4) + LN("M -2 -96 L -2 26", "#9a6640", 2)
    for y in (-72, -30): s += RC(-7.5, y, 15, 8, BRZ, 2.5, 3)
    s += RC(-7, 10, 14, 22, WOODD, 3, 3.5) + LN("M -7 16 L 7 22 M -7 24 L 7 30", BRZ, 2)
    s += P("M -9 32 L 9 32 L 6 44 L -6 44 Z", BRZ, 3.5)
    # the hammer's striking faces either side of the brazier
    for sg in (-1, 1):
        face = "M %d -128 L %d -128 L %d -96 L %d -96 Z" % (sg * 26, sg * 46, sg * 46, sg * 26)
        s += P(face, IRON2, 4) + RC(sg * 46 - (6 if sg > 0 else 0), -132, 6, 40, BRZ, 2, 3.5)
        s += LN("M %d -124 L %d -100" % (sg * 30, sg * 30), IRONL, 2)
    # the brazier: an iron bowl on a collar, banded in bronze, coals inside
    s += P("M -10 -100 L 10 -100 L 14 -90 L -14 -90 Z", BRZ, 3.5)
    bowl = "M -34 -138 L 34 -138 Q 32 -108 18 -100 L -18 -100 Q -32 -108 -34 -138 Z"
    s += P(bowl, IRON, 4.5)
    s += clip("thbowl", bowl, LN("M -26 -134 Q -24 -112 -12 -104", IRONL, 3))
    s += LN("M -32 -126 Q 0 -122 32 -126", BRZ, 3.5) + LN("M -24 -110 Q 0 -106 24 -110", BRZ, 3)
    for x in (-18, 0, 18): s += RC(x - 4, -124, 8, 10, "#2a1410", 1.5, 2)          # vent slots
    s += EL(0, -138, 34, 6, "#2a1410", 4)
    return RHAND(s)

def hammer_coals(k):
    rnd = random.Random(40 + k)
    s = ""
    for i, x in enumerate((-24, -12, 0, 12, 24)):
        r = 7 + rnd.uniform(0, 2)
        s += CI(x + rnd.uniform(-1.5, 1.5), -140 - (3 if i % 2 else 0), r, COAL if (i + k) % 3 else "#7a2414", 2.5)
        s += CI(x + rnd.uniform(-2, 2), -141 - (3 if i % 2 else 0), r * 0.45, EMB if (i + k) % 2 else AMB, 0)
    flames = ""
    for j, (x, h, w) in enumerate(((-14, 22, 8), (0, 32, 10), (14, 24, 8))):
        hh = h * (0.8 + 0.25 * ((j + k) % 3) / 2.0)
        flames += flame(x, -142, hh, w, lean=(-4, 3, 5)[(j + k) % 3], ink=3)
    return RHAND(flames + s)

def hammer_glow():
    return RHAND(blur(CI(0, -150, 32, EMB, 0)) + blur(CI(0, -146, 18, AMB, 0)))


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
    upper left, one great hand reaching over the cat's head, his robe trailing off into wisps (bobs on frame k)"""
    dy = 3.0 * math.sin(k * 2 * math.pi / 3)
    sw = 3.0 * math.sin(k * 2 * math.pi / 3 + 1.2)
    G, G2, GL, GW = "#245e9a", "#4a9be0", "#9fdcff", "#e6f9ff"
    s = ""
    # robe: from the shoulders down the left side, ending in tattered wisps
    robe = ("M 6 %.1f Q 40 %.1f 70 %.1f L 64 %.1f Q 40 %.1f 30 %.1f Q 22 %.1f 14 %.1f Q 8 %.1f 2 %.1f Z") % (
        66 + dy, 56 + dy, 70 + dy, 150 + dy, 170 + dy, 196 + dy + sw, 178 + dy, 200 + dy - sw, 176 + dy, 150 + dy)
    s += blur(P(robe, G, 0)) + LN(robe, G2, 3, .9)
    for j, x in enumerate((10, 22, 36)):
        s += LN("M %.1f %.1f q %.1f 12 %.1f 26" % (x, 186 + dy + j * 4, 5 + sw, -3), G2, 4, .8)
    # the reaching arm, arcing over the cat's head, and the open hand on the right
    arm = "M 40 %.1f Q 128 %.1f 206 %.1f" % (40 + dy, -26 + dy, 26 + dy - sw)
    s += blur(LN(arm, G, 22)) + LN(arm, G2, 12) + LN(arm, GL, 3)
    hx, hy = 214, 34 + dy - sw
    s += blur(EL(hx, hy, 18, 16, G, 0)) + EL(hx, hy, 12, 11, G2, 0)
    for f, (fx, fy) in enumerate(((-12, 10), (-2, 16), (8, 16), (16, 8))):
        s += LN("M %.1f %.1f l %.1f %.1f" % (hx + fx * 0.5, hy + 4, fx * 0.6, fy), GL, 4.5)
    s += LN("M %.1f %.1f l -10 -6" % (hx - 8, hy - 2), GL, 4.5)
    # head, leaning in towards the cat
    hx, hy = 34, 34 + dy
    head = '<g transform="rotate(14 %.1f %.1f)">' % (hx, hy)
    head += blur(EL(hx, hy + 6, 30, 30, G, 0))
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
         "svg": pauldron(), "layers": {"eyes": pauldron_eyes()},
         "anim": [
             {"kind": "pulse", "key": K(A("shoulders"), "eyes"), "a": [0.1, 1.0], "speed": 1.4, "blend": "ADD"},
             {"kind": "particles", "sprite": "a_spark", "n": 3, "box": [56, 300, 170, 330], "vx": [-6, 6], "vy": [20, 40], "life": [1.0, 1.6],
              "size": [9, 13], "color": DUSTC, "alpha": 1.0, "at": "front"},
             {"kind": "particles", "sprite": "a_spark", "n": 3, "box": [342, 300, 456, 330], "vx": [-6, 6], "vy": [20, 40], "life": [1.0, 1.6],
              "size": [9, 13], "color": DUSTC, "alpha": 1.0, "at": "front"},
         ]},
        {"id": "set_thanes_chest", "slot": "chest", "kind": "chest", "art": A("chest"), "name": "Runebound Tomb-Plate", "rarity": 4,
         "icon": "INV_Chest_Plate07", "boss": "Faldrim Anvilmar", "word": "chest",
         "svg": chest(), "layers": {"mask": chest_mask(), "anvil": chest_anvil()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("chest"), "mask"), "scale": 90, "vx": 46, "vy": 0, "color": [1.0, 0.88, 0.6],
              "blend": "ADD", "alpha": 0.7},
             {"kind": "pulse", "key": K(A("chest"), "anvil"), "a": [0.1, 0.95], "speed": 1.5, "blend": "ADD"},
         ]},
        {"id": "set_thanes_cape", "slot": "back", "kind": "back", "art": A("cape"), "name": "Tomb Robber's Soot Cloak", "rarity": 4,
         "icon": "INV_Misc_Cape_10", "boss": "Durgen Dirgehammer", "word": "cloak",
         "svg": cape(), "layers": {"hem": cape_hem()},
         "anim": [
             {"kind": "pulse", "key": K(A("cape"), "hem"), "a": [0.2, 0.9], "speed": 2.2, "blend": "ADD", "flicker": True},
             {"kind": "glint", "sprite": "t_sparkle", "n": 2, "spots": [box(B(*p), 5, 5) for p in brooch_points()], "life": 0.8, "size": [12, 18],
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
             {"kind": "particles", "sprite": "a_ember", "n": 5, "box": box(HAND(0, -160), 22, 8), "vx": [-12, 12], "vy": [-70, -40], "life": [0.8, 1.3],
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
