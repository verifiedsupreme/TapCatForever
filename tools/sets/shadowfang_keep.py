"""Shadowfang Keep set (1.8.0): a Gilnean noble house in navy and tarnished silver, torn up by worgen. A silver
circlet with a snarling worgen head and tall ear-guards, wolf-head pelts on the shoulders, a clawed breastplate
glowing violet in its gouges, a navy drape shredded into tatters, a fang-curved blade bitten by a silver wolf,
and a full moon rising behind the cat. Signature effect: claw slashes ripping into view and fading. The whole
set is given for finishing the real Shadowfang Keep (its last boss, Archmage Arugal).
  python3 tools/sets/shadowfang_keep.py            -> Art/v/k_sfk_*.tga, Art/sfk_*.tga, Sets/ShadowfangKeep.lua
  python3 tools/set_preview.py tools/sets/shadowfang_keep.py <out>   -> animated preview
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: Gilnean navy, tarnished silver, worgen pelt, Arugal's violet shadow, the full moon
NAVY, NAVY_DK = "#24304d", "#151c30"
SILVER, SILVER_DK = "#b9bfcc", "#7d8494"
SILVER_LT = "#e2e6ee"
PELT, PELT_DK = "#6c6873", "#3c3843"
PELT_LT = "#9a96a2"
VIOLET, VIOLET_LT = "#8d4fe0", "#c9a6ff"
MOON, MOON_SH = "#edf0fa", "#c3cbe3"
FANG = "#efe7d4"
STEELD = "#5c6580"        # the breastplate's dark tarnished steel
BONE = "#d9d6cd"          # the blade's pale bone-steel
VIOC = [0.55, 0.3, 0.95]

def frames(n, fn, name="fl"):
    return {"%s%d" % (name, k + 1): fn(k) for k in range(n)}

# a blur whose region is the whole canvas, so the glow of a small shape is never cut off into a box
WIDEBLUR = ('<defs><filter id="wblur" filterUnits="userSpaceOnUse" x="-400" y="-400" width="1100" height="1100">'
            '<feGaussianBlur stdDeviation="%s"/></filter></defs>')
_bn = [0]
def blur(s, dev=5):
    _bn[0] += 1
    fid = "wblur%d" % _bn[0]
    return WIDEBLUR.replace('id="wblur"', 'id="%s"' % fid) % dev + '<g filter="url(#%s)">%s</g>' % (fid, s)

def sprite(inner, S=60):
    """a glint sprite: the drawing centred in an exact S x S box (faint corner dots fix the crop, so it stays square)"""
    dots = '<rect x="2" y="2" width="1" height="1" fill="#fff" opacity=".03"/><rect x="%d" y="%d" width="1" height="1" fill="#fff" opacity=".03"/>' % (1 + S, 1 + S)
    return '<g transform="translate(%.1f %.1f)">%s</g>%s' % (2 + S / 2.0, 2 + S / 2.0, inner, dots)

def quad(p0, c, p1, t):
    u = 1 - t
    return (u * u * p0[0] + 2 * u * t * c[0] + t * t * p1[0], u * u * p0[1] + 2 * u * t * c[1] + t * t * p1[1])

def stroke_shape(p0, c, p1, w, n=14, taper=0.85):
    """a tapered stroke along a quadratic curve: pointed at both ends, w wide in the middle (a claw mark)"""
    left, right = [], []
    for i in range(n + 1):
        t = i / float(n)
        x, y = quad(p0, c, p1, t)
        x2, y2 = quad(p0, c, p1, min(1, t + 0.01)); x1, y1 = quad(p0, c, p1, max(0, t - 0.01))
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L
        hw = w / 2.0 * (math.sin(math.pi * t) ** taper)
        left.append((x + nx * hw, y + ny * hw)); right.append((x - nx * hw, y - ny * hw))
    pts = left + right[::-1]
    return "M " + " L ".join("%.1f %.1f" % p for p in pts) + " Z"

def claw_paths(cx, cy, size, w, spread=0.34, bow=0.12):
    """three parallel curved claw marks from top right to bottom left, centred on (cx, cy); the middle one longest"""
    out = []
    for i, L in ((-1, 0.8), (0, 1.0), (1, 0.8)):
        ox, oy = cx + i * size * spread * 0.71, cy + i * size * spread * 0.71        # step towards bottom right
        h = size * 0.5 * L
        p0, p1 = (ox + h * 0.71, oy - h * 0.71), (ox - h * 0.71, oy + h * 0.71)
        c = (ox + size * bow, oy + size * bow)                                     # bowed towards bottom right
        out.append((p0, c, p1, w * (0.9 if i else 1.0)))
    return out

def slash_sprite(S=60):
    """the signature effect: three claw slashes, white core and violet edges, no ink (reads well with ADD)"""
    marks = claw_paths(-S * 0.004, -S * 0.004, S * 0.75, S * 0.12, spread=0.32)      # bounding box centred, so it turns in place
    glow = "".join(P(stroke_shape(p0, c, p1, w * 2.0), VIOLET, 0) for p0, c, p1, w in marks)
    edge = "".join(P(stroke_shape(p0, c, p1, w * 1.25), VIOLET_LT, 0) for p0, c, p1, w in marks)
    core = "".join(P(stroke_shape(p0, c, p1, w * 0.55), "#ffffff", 0) for p0, c, p1, w in marks)
    return sprite(blur(glow, S * 0.035) + edge + core, S)

def filigree_curl(x, y, r, col=SILVER_DK, w=2, flip=1):
    """a small silver scroll: a curl with a tail"""
    return LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f" % (
        x - flip * r * 1.6, y + r * 0.6, x - flip * r * 0.4, y + r * 1.1, x + flip * r * 0.6, y + r * 0.2,
        x + flip * r * 1.0, y - r * 0.9, x, y - r * 0.8, x - flip * r * 0.5, y - r * 0.4, x - flip * r * 0.1, y + r * 0.1), col, w)

# ---------------------------------------------------------------- diadem (head space)
EYE = "M 112 58 Q 119 56 124 60.5 Q 117 63 112 58 Z"
BAND = "M 42 82 Q 128 56 214 82 L 214 99 Q 128 73 42 99 Z"
def band_y(x):
    """the middle of the circlet band at x"""
    t = (x - 42) / 172.0
    return (1 - t) ** 2 * 82 + 2 * t * (1 - t) * 56 + t * t * 82 + 8.5

EG_OUT = "M 30 98 Q 20 46 34 2 Q 80 22 114 56 L 104 80 Z"     # the left ear-guard (a pointed frame around the ear)
EG_IN = "M 44 88 Q 40 50 50 18 Q 80 36 100 60 L 96 76 Z"
def ear_guard():
    s = '<path d="%s %s" fill="%s" fill-rule="evenodd" stroke="%s" stroke-width="5" stroke-linejoin="round"/>' % (EG_OUT, EG_IN, SILVER, INK)
    # a navy lining along the inner rim, so the frame reads as solid armour
    s += '<path d="%s" fill="none" stroke="%s" stroke-width="8" stroke-linejoin="round"/>' % (EG_IN, INK)
    s += '<path d="%s" fill="none" stroke="%s" stroke-width="3.6" stroke-linejoin="round"/>' % (EG_IN, NAVY)
    s += LN("M 30 80 Q 24 44 34 8", SILVER_LT, 2.5) + LN("M 40 6 Q 76 28 106 58", SILVER_DK, 2)
    s += CI(36, 64, 3.2, NAVY, 1.8) + CI(76, 34, 3, NAVY, 1.8)
    return s

WG_TF = 'transform="translate(128 58) scale(1.35) translate(-128 -58)"'
def WG(x): return "<g %s>%s</g>" % (WG_TF, x)

def worgen_head(eyes=True):
    """a snarling worgen head in silver relief, front on: tall ears, a long muzzle, jaws open"""
    s = ""
    ear = "M 110 44 L 98 12 L 124 36 Z"
    s += P(ear, SILVER, 3.5) + mirror(P(ear, SILVER, 3.5), 128)
    s += P("M 109 40 L 102 22 L 116 35 Z", SILVER_DK, 0) + mirror(P("M 109 40 L 102 22 L 116 35 Z", SILVER_DK, 0), 128)
    # shaggy cheek ruff behind the face
    ruff = "M 104 44 Q 90 58 96 72 L 102 70 Q 98 82 108 88 L 112 82 L 118 90 L 138 90 L 144 82 L 148 88 Q 158 82 154 70 L 160 72 Q 166 58 152 44 Z"
    s += P(ruff, PELT_DK, 3.5)
    skull = "M 106 42 Q 128 30 150 42 Q 156 54 148 64 L 140 70 L 116 70 L 108 64 Q 100 54 106 42 Z"
    s += P(skull, SILVER, 3.5)
    s += LN("M 112 44 Q 128 36 144 44", SILVER_LT, 2.2)
    # the long muzzle, wrinkled in a snarl, with the nose at its tip
    s += P("M 117 58 Q 128 55 139 58 L 138 80 Q 128 85 118 80 Z", SILVER_LT, 3)
    s += LN("M 120 66 Q 123 64 125 67 M 136 66 Q 133 64 131 67 M 121 72 Q 124 70 126 73 M 135 72 Q 132 70 130 73", SILVER_DK, 1.4)
    s += P("M 122 76 Q 128 73 134 76 Q 132 81 128 82 Q 124 81 122 76 Z", NAVY_DK, 1.8)
    # open jaws, fangs bared
    s += P("M 113 82 Q 128 86 143 82 Q 139 98 128 99 Q 117 98 113 82 Z", "#2a1640", 3)
    for x, d in ((118, 1), (138, -1)):
        s += P("M %.1f 83 L %.1f 84 L %.1f 96.5 Z" % (x - 4, x + 4, x + d * 1.5), FANG, 1.6)
    for x in (123, 133):
        s += P("M %.1f 97.5 L %.1f 97.5 L %d 87 Z" % (x - 3.4, x + 3.4, x), FANG, 1.4)
    s += LN("M 115 94 Q 128 102 141 94", INK, 2.6)
    # angry brows and deep-set eyes (dim; the eyes layers light them)
    s += LN("M 109 52 L 123 57", INK, 3) + LN("M 147 52 L 133 57", INK, 3)
    if eyes:
        s += P(EYE, "#4a2a7a", 1.6) + mirror(P(EYE, "#4a2a7a", 1.6), 128)
    # Arugal's violet gem in its forehead
    s += P("M 128 37 L 133.5 44 L 128 51 L 122.5 44 Z", VIOLET, 2.4) + P("M 128 39 L 124.5 44 L 128 49 Z", VIOLET_LT, 0)
    return WG(s)

def diadem():
    s = ear_guard() + mirror(ear_guard(), 128)
    s += P(BAND, SILVER, 5)
    s += LN("M 48 85 Q 128 61 208 85", SILVER_LT, 2.5)
    s += LN("M 46 95 Q 128 70 210 95", SILVER_DK, 2)
    # filigree scrolls and navy enamel along the band
    for x in (60, 90):
        y = band_y(x)
        s += filigree_curl(x, y, 4.2, SILVER_DK, 2) + mirror(filigree_curl(x, y, 4.2, SILVER_DK, 2), 128)
    for x in (75, 181):
        y = band_y(x)
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x, y - 5.5, x + 4.5, y, x, y + 5.5, x - 4.5, y), NAVY, 2)
    s += worgen_head()
    return HEAD(s)

def diadem_gem():
    return HEAD(WG(blur(CI(128, 44, 13, VIOLET, 0), 4) + P("M 128 38 L 132 44 L 128 50 L 124 44 Z", VIOLET_LT, 0) + CI(128, 43, 2, "#ffffff", 0)))

def diadem_eyes(k):
    if k == 0:   # dim: a dark violet smoulder
        s = P(EYE, "#5b2f9a", 1.6) + CI(118.5, 59, 1.2, VIOLET_LT, 0)
        return HEAD(WG(s + mirror(s, 128)))
    s = blur(EL(118, 59, 8, 5, VIOLET, 0), 3) + P(EYE, VIOLET_LT, 1.6) + CI(118.5, 59, 1.4, "#ffffff", 0)
    return HEAD(WG(s + mirror(s, 128)))

# ---------------------------------------------------------------- wolfpelt mantle (body space)
FUR_LT, MUZ = "#b7b3bf", "#d2cfd9"
def mantle_one():
    """a worgen pelt over the shoulder, capped by the wolf's head looking out, fangs over the front edge"""
    cx, cy = SH_C
    s = ""
    # shaggy pelt hanging under the head: rounded locks
    rnd = random.Random(41)
    xs = [cx - 46, cx - 36, cx - 26, cx - 15, cx - 4, cx + 7, cx + 18, cx + 30]
    d = "M %d %d" % (cx - 44, cy - 6)
    d += " L %.1f %.1f" % (xs[0], cy + 6)
    for i in range(len(xs) - 1):
        x0, x1 = xs[i], xs[i + 1]
        base = cy + 16 - abs(i - 3) * 1.5
        tip = base + 14 - abs(i - 3) * 1.8 + rnd.uniform(-1.5, 1.5)
        d += " Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x0 - 1, tip - 4, (x0 + x1) / 2 - 1.5, tip, x1 - 2, tip - 3, x1, base)
    d += " L %d %d Z" % (cx + 32, cy + 4)
    s += P(d, PELT, 4.5)
    for i in range(1, len(xs) - 1):
        s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (xs[i] - 3, cy + 18, xs[i] - 2, cy + 24, xs[i] - 5, cy + 27), PELT_DK, 1.6)
    # ears
    for ex, tip, ix in ((cx - 26, (cx - 38, cy - 44), cx - 10), (cx + 4, (cx + 16, cy - 44), cx + 20)):
        s += P("M %d %d L %d %d L %d %d Z" % (ex, cy - 18, tip[0], tip[1], ix, cy - 22), PELT, 4)
        s += P("M %d %d L %d %d L %d %d Z" % (ex + 3, cy - 20, tip[0] + (3 if tip[0] < ex else -3), tip[1] + 9, ix - 3, cy - 22), PELT_DK, 0)
    # the head: a broad furred dome
    dome = "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 30, cy + 6, cx + 28, cy - 26, cx - 6, cy - 26,
        cx - 40, cy - 26, cx - 40, cy + 8, cx - 6, cy + 14, cx + 30, cy + 6)
    s += P(dome, PELT, 5)
    s += LN("M %d %d Q %d %d %d %d" % (cx - 26, cy - 17, cx - 8, cy - 23, cx + 12, cy - 19), PELT_LT, 3.5)
    # a dark brow and eye-socket band, so the snarl reads
    s += P("M %d %d Q %d %d %d %d Q %d %d %d %d L %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx - 36, cy - 11, cx - 22, cy - 20, cx - 6, cy - 14,
           cx + 10, cy - 20, cx + 24, cy - 11, cx + 22, cy - 3, cx + 8, cy - 7, cx - 6, cy - 3, cx - 20, cy - 7, cx - 34, cy - 3), PELT_DK, 0)
    # cheek tufts
    for sx in (-1, 1):
        x0 = cx - 6 + sx * 30
        s += P("M %d %d L %d %d L %d %d L %d %d Z" % (x0, cy - 8, x0 + sx * 10, cy - 2, x0 + sx * 3, cy + 2, x0 + sx * 8, cy + 8), PELT, 3)
    # violet eyes
    for ex in (cx - 20, cx + 8):
        sg = -1 if ex < cx - 6 else 1
        s += P("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (ex - 6, cy - 9, ex, cy - 12, ex + 6, cy - 8, ex, cy - 6, ex - 6, cy - 9), NAVY_DK, 1.8)
        s += CI(ex + sg * 1, cy - 9, 1.8, VIOLET_LT, 0)
    # the muzzle, nose and upper jaw
    muz = "M %d %d Q %d %d %d %d L %d %d Q %d %d %d %d Z" % (cx - 16, cy - 6, cx - 6, cy - 10, cx + 4, cy - 6, cx + 6, cy + 12, cx - 6, cy + 17, cx - 18, cy + 12)
    # the open mouth: a dark gap behind the fangs
    s += P("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx - 32, cy + 7, cx - 6, cy + 20, cx + 20, cy + 8, cx - 6, cy + 30, cx - 32, cy + 7), "#2a1640", 2.5)
    s += P(muz, MUZ, 3.5)
    s += P("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx - 12, cy + 1, cx - 6, cy - 2, cx, cy + 1, cx - 6, cy + 7, cx - 12, cy + 1), NAVY_DK, 1.6)
    s += LN("M %d %d Q %d %d %d %d" % (cx - 14, cy - 4, cx - 11, cy - 6, cx - 9, cy - 3), PELT, 1.4)
    # fangs hanging over the front edge
    for x, y, L, w in ((cx - 30, cy + 10, 8, 2.6), (cx - 19, cy + 14, 13, 3.4), (cx - 11, cy + 16, 7, 2.2), (cx - 1, cy + 16, 7, 2.2), (cx + 7, cy + 14, 13, 3.4), (cx + 18, cy + 11, 8, 2.6)):
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - w, y - 2, x + w, y - 2, x, y + L), FANG, 2)
    return s

def mantle():
    return BOTH(mantle_one())

def mantle_tufts(k):
    """shaggy fur tufts along the pelt's hem and the head's crown, ruffling in the wind"""
    cx, cy = SH_C
    rnd = random.Random(900 + k)
    s = ""
    # (x, y, angle: 0 is up, 270 is out to the left, curl side, length)
    rim = [(cx - 12, cy - 19, 345, 1, 16), (cx - 36, cy - 14, 300, -1, 22), (cx - 43, cy + 1, 266, 1, 22), (cx - 44, cy + 15, 236, -1, 20)]
    for i, (x, y, a, side, L) in enumerate(rim):
        a = math.radians(a + (k - 1) * 12 * (1 if i % 2 else -1) + rnd.uniform(-4, 4))
        L = L + rnd.uniform(0, 3)
        dx, dy = math.sin(a), -math.cos(a)            # outwards
        px, py = math.cos(a), math.sin(a)             # across
        n = 3.0                                        # half width at the root: a lock about 6 wide
        curl = side * (3 + (k - 1) * 3)
        mx, my = x + dx * L * 0.5, y + dy * L * 0.5
        tx, ty = x + dx * L + px * curl * 0.9, y + dy * L + py * curl * 0.9
        s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
               x - px * n, y - py * n, mx - px * (n * 1.1 - curl), my - py * (n * 1.1 - curl), tx, ty,
               mx + px * (n * 1.1 + curl), my + py * (n * 1.1 + curl), x + px * n, y + py * n), FUR_LT, 2)
        s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x + dx * 3, y + dy * 3, mx + px * curl * 0.6, my + py * curl * 0.6,
                x + dx * L * 0.8 + px * curl * 0.7, y + dy * L * 0.8 + py * curl * 0.7), PELT_LT, 1.2)
    return BOTH(s)

# ---------------------------------------------------------------- breastplate (body space)
CREST = "M 110 134 L 146 134 Q 148 158 128 172 Q 108 158 110 134 Z"
GOUGES = claw_paths(83, 166, 54, 8.5, spread=0.33, bow=0.1)
def breastplate():
    s = P(BODY_OUT, STEELD, 5)
    # silver-trimmed plates: a gorget at the neck, side plates, a fauld at the waist
    s += LN("M 70 126 Q 128 140 186 126", SILVER, 8) + LN("M 70 126 Q 128 140 186 126", INK, 2)
    for sx in (-1, 1):
        x0 = 128 + sx * 50
        side = "M %d 140 Q %d 170 %d 198" % (x0, x0 + sx * 10, x0 + sx * 8)
        s += LN(side, INK, 7) + LN(side, SILVER_DK, 3.5)
    s += LN("M 84 136 Q 78 152 78 166", "#8c95ad", 3) + LN("M 172 136 Q 178 152 178 166", "#3f465a", 3)
    # tarnish spots
    for x, y, r in ((162, 156, 4), (150, 190, 5), (106, 192, 4)):
        s += CI(x, y, r, "#4a5166", 0)
    for x in (70, 186): s += CI(x, 150, 3, SILVER, 1.8)
    s += RC(60, 198, 136, 14, SILVER, 4, 4)
    for x in (74, 100, 156, 182): s += CI(x, 205, 3, NAVY, 1.8)
    # the Gilnean crest: a navy shield with a silver wolf head, cracked
    s += P(CREST, NAVY, 4)
    s += LN("M 115 138 L 141 138 Q 142 157 128 167 Q 114 157 115 138 Z", SILVER, 2.2)
    wolf = "M 120 158 L 116 141 L 123.5 147 L 128 144 L 132.5 147 L 140 141 L 136 158 L 128 164 Z"
    s += P(wolf, SILVER, 2.2) + LN("M 124 150 L 126.5 152 M 132 150 L 129.5 152", NAVY_DK, 1.8) + CI(128, 160, 1.6, NAVY_DK, 0)
    s += LN("M 144 135 L 138 145 L 141 151 L 134 163", INK, 2)
    # three claw gouges torn through the plate, violet inside
    for p0, c, p1, w in GOUGES:
        s += P(stroke_shape(p0, c, p1, w + 3), NAVY_DK, 3)
        s += P(stroke_shape(p0, c, p1, w * 0.45), "#6a3fb0", 0)
        # torn silver lip along the upper edge
        s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (p0[0] + 2, p0[1] - 2, c[0] - 3, c[1] - 3, p1[0] - 1, p1[1] - 3), "#a7aec0", 1.6)
    return s

def breastplate_gouges():
    s = ""
    for p0, c, p1, w in GOUGES:
        s += blur(P(stroke_shape(p0, c, p1, w + 6), VIOLET, 0), 4)
        s += P(stroke_shape(p0, c, p1, w * 0.5), VIOLET_LT, 0)
    return s

def breastplate_mask():
    return P(BODY_OUT, "#ffffff", 0)

# ---------------------------------------------------------------- drape (side drapes)
NAVY_MID, NAVY_LT = "#33436e", "#4a5d92"
OUTER = ((76, 108), (22, 146), (20, 178))        # the drape's outer edge (left side)
TATTERS = [((20, 178), (16, 226), (27, 190)), ((27, 190), (30, 236), (38, 194)), ((38, 194), (45, 230), (50, 194)), ((50, 194), (58, 228), (62, 188))]
def drape_left():
    """the left drape, its lower half shredded into long claw-torn tatters (each a pointed strip)"""
    d = "M %d %d Q %d %d %d %d" % (OUTER[0] + OUTER[1] + OUTER[2])
    for (r0, tip, r1) in TATTERS:
        mx = (r0[0] + r1[0]) / 2.0
        d += " Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f" % (r0[0] - 2, (r0[1] + tip[1]) / 2, tip[0], tip[1], r1[0], (r1[1] + tip[1]) / 2 - 4, r1[0], r1[1])
    d += " L 64 184 Q 64 158 98 120 Z"
    return d

def drape():
    one = P(drape_left(), NAVY_MID, 5)
    # folds and a lit ridge
    one += LN("M 60 128 Q 40 152 40 186", NAVY_DK, 2.2) + LN("M 66 140 Q 52 160 52 190", NAVY_DK, 2)
    one += LN("M 54 126 Q 34 150 32 176", NAVY_LT, 3)
    # claw rents torn through the cloth
    for p0, c, p1, w in claw_paths(44, 160, 30, 4.5, spread=0.32, bow=0.08):
        one += P(stroke_shape(p0, c, p1, w), NAVY_DK, 2)
    # silver filigree border along the outer edge, with scrolls inside it
    trim = "M %d %d Q %d %d %d %d" % (OUTER[0][0] - 2, OUTER[0][1] + 4, OUTER[1][0] + 5, OUTER[1][1] + 1, OUTER[2][0] + 4, OUTER[2][1])
    one += LN(trim, INK, 10) + LN(trim, SILVER, 5.5) + LN(trim, SILVER_LT, 1.6)
    for t in (0.3, 0.55, 0.8):
        x, y = quad((74, 112), (27, 147), (24, 178), t)
        one += filigree_curl(x + 7, y + 1, 3.2, SILVER, 2, -1)
    # Silverlaine's crest clasp at the shoulder
    one += CI(62, 122, 9, SILVER, 4) + CI(62, 122, 5.5, NAVY, 2)
    one += P("M 59 125.5 L 58 118.5 L 60.5 120.5 L 62 118.5 L 63.5 120.5 L 66 118.5 L 65 125.5 L 62 127.5 Z", SILVER_LT, 1.2)
    return one + mirror(one, 128)

def drape_trim():
    trim = "M %d %d Q %d %d %d %d" % (OUTER[0][0] - 2, OUTER[0][1] + 4, OUTER[1][0] + 5, OUTER[1][1] + 1, OUTER[2][0] + 4, OUTER[2][1])
    one = blur(LN(trim, "#ffffff", 7), 2.5) + LN(trim, "#ffffff", 2.5)
    return one + mirror(one, 128)

# ---------------------------------------------------------------- wolf-fang blade (right paw)
TIP = (8, -178)
BLADE = "M -11 -32 Q -17 -118 %d %d Q 20 -112 13 -32 Z" % TIP
EDGE = "M 6 -40 Q 11 -112 %d %d Q 20 -112 13 -32 Z" % TIP
RUNES = [(-1, -70), (0, -102), (2, -134)]
def rune(x, y, r, col, w):
    """a Gilnean-looking rune: a fang with a crossbar"""
    return LN("M %.1f %.1f L %.1f %.1f L %.1f %.1f M %.1f %.1f L %.1f %.1f" % (x - r * 0.6, y - r, x, y + r, x + r * 0.6, y - r,
              x - r * 0.5, y - r * 0.2, x + r * 0.5, y - r * 0.2), col, w)

def blade():
    s = ""
    # navy grip wrapped in silver wire, silver pommel with a violet gem
    s += RC(-5, -22, 10, 56, NAVY, 4, 4)
    for y in range(-16, 30, 7): s += LN("M -5 %d L 5 %d" % (y, y + 4), SILVER, 2)
    s += CI(0, 38, 8, SILVER, 3.5) + CI(0, 38, 3.5, VIOLET, 1.5)
    s += P(BLADE, BONE, 5)
    s += P(EDGE, MOON, 0)
    s += LN("M 6 -40 Q 11 -112 %d %d" % TIP, SILVER_DK, 1.6)
    s += LN("M -6 -40 Q -10 -112 %d %d" % (TIP[0] - 2, TIP[1] + 14), "#b5b2aa", 2.2)
    for x, y in RUNES: s += rune(x, y, 5.5, "#6a3fb0", 2.6)
    # the guard: a silver wolf head in profile, its open jaws biting the blade
    head = ("M 4 -46 Q 22 -54 34 -42 Q 42 -32 36 -18 Q 26 -10 12 -14 L 8 -22 L -10 -22 L -22 -17 Q -28 -22 -22 -28 "
            "L 4 -30 L -24 -36 Q -32 -42 -24 -46 Z")
    s += P("M 22 -48 L 34 -66 L 34 -44 Z", SILVER, 3.5) + P("M 24 -48 L 32 -60 L 32 -46 Z", SILVER_DK, 0)
    s += P(head, SILVER, 4)
    # mane tufts on the back of the head (a quillon)
    s += P("M 34 -40 L 46 -38 L 38 -30 L 46 -24 L 34 -20 Z", NAVY, 3)
    s += LN("M 2 -42 Q 16 -48 28 -42", SILVER_LT, 2.2) + LN("M 26 -44 Q 36 -40 36 -28", SILVER_LT, 2) + LN("M -20 -40 L 0 -36", SILVER_LT, 1.6)
    s += EL(-26, -42, 3.2, 2.6, NAVY_DK, 1.6)
    s += P("M 10 -40 Q 15 -43 20 -39 Q 15 -37 10 -40 Z", VIOLET, 1.4)
    # fangs closing on the blade
    for x in (-16, -6): s += P("M %d -31 L %d -31 L %d -25 Z" % (x - 2.5, x + 2.5, x), FANG, 1.4)
    for x in (-12, -1): s += P("M %d -22 L %d -22 L %d -27 Z" % (x - 2.2, x + 2.2, x), FANG, 1.3)
    return RHAND(s)

def blade_runes():
    s = ""
    for x, y in RUNES: s += blur(rune(x, y, 7, VIOLET, 6), 3) + rune(x, y, 5.5, VIOLET_LT, 2.2)
    return RHAND(s)

def blade_edge():
    return RHAND(P(EDGE, "#ffffff", 0))

# ---------------------------------------------------------------- aura: the full moon (body space)
MOON_C, MOON_R = (40, 46), 31
def moon():
    cx, cy = MOON_C
    s = blur(CI(cx, cy, MOON_R + 3, "#c7cdf5", 0), 3.5)
    s += '<circle cx="%d" cy="%d" r="%d" fill="%s"/>' % (cx, cy, MOON_R, MOON)
    for dx, dy, r in ((-10, -9, 7), (9, 7, 9.5), (-6, 16, 4.5)):
        s += blur('<circle cx="%d" cy="%d" r="%d" fill="%s"/>' % (cx + dx, cy + dy, r, MOON_SH), 1.6)
    s += '<circle cx="%d" cy="%d" r="%d" fill="none" stroke="%s" stroke-width="2.5"/>' % (cx, cy, MOON_R - 1, MOON_SH)
    return s

SET = {
    "key": "sfk", "name": "Shadowfang Keep", "zone": "sfk", "lua": "ShadowfangKeep", "file": "shadowfang_keep",
    "about": "Shadowfang Keep set: Gilnean nobility in navy and tarnished silver, savaged by worgen claws and Arugal's shadow under a full moon. The whole set comes from finishing Shadowfang Keep.",
    "preview_fur": "fur_cream",
    "pieces": [
        {"id": "set_sfk_diadem", "slot": "head", "kind": "head", "art": "sfk_diadem", "name": "Arugal's Wolfmoon Diadem", "rarity": 5,
         "icon": "INV_Helmet_36", "boss": "Archmage Arugal", "word": "diadem",
         "svg": diadem(), "layers": dict(frames(2, diadem_eyes, "eyes"), gem=diadem_gem()),
         "anim": [
             {"kind": "pulse", "key": K("sfk_diadem", "gem"), "a": [0.2, 1.0], "speed": 2.2, "color": [0.75, 0.55, 1.0], "blend": "ADD"},
             {"kind": "flip", "keys": [K("sfk_diadem", "eyes1"), K("sfk_diadem", "eyes2")], "fps": 1.5},
             {"kind": "particles", "sprite": "a_wisp", "n": 3, "box": [240, 70, 272, 96], "vx": [-8, 8], "vy": [-40, -20], "life": [1.0, 1.6],
              "size": [16, 24], "color": VIOC, "alpha": 0.7, "grow": 0.6, "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_sfk_shoulders", "slot": "shoulder", "kind": "shoulder", "art": "sfk_shoulders", "name": "Fenrus' Wolfpelt Mantle", "rarity": 4,
         "icon": "INV_Misc_Pelt_Wolf_02", "boss": "Fenrus the Devourer", "word": "mantle",
         "svg": mantle(), "layers": dict(frames(3, mantle_tufts, "tufts"), slash=slash_sprite()),
         "anim": [
             {"kind": "flip", "keys": [K("sfk_shoulders", "tufts%d" % i) for i in range(1, 4)], "fps": 4},
             {"kind": "glint", "sprite": "k_sfk_shoulders_slash", "n": 2, "spots": [[60, 236, 150, 330], [362, 236, 452, 330]], "size": [56, 72],
              "life": 0.45, "gap": [1.2, 2.6], "color": [0.85, 0.7, 1.0], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_sfk_chest", "slot": "chest", "kind": "chest", "art": "sfk_chest", "name": "Springvale's Tarnished Breastplate", "rarity": 4,
         "icon": "INV_Chest_Plate04", "boss": "Commander Springvale", "word": "chest",
         "svg": breastplate(), "layers": {"gouges": breastplate_gouges(), "plate": breastplate_mask()},
         "anim": [
             {"kind": "pulse", "key": K("sfk_chest", "gouges"), "a": [0.2, 0.95], "speed": 1.8, "color": [0.75, 0.55, 1.0], "blend": "ADD"},
             {"kind": "scroll", "sprite": "a_shine", "mask": K("sfk_chest", "plate"), "scale": 200, "vx": 30, "vy": 0, "color": [0.85, 0.9, 1.0], "blend": "ADD", "alpha": 0.4},
         ]},
        {"id": "set_sfk_cape", "slot": "back", "kind": "back", "art": "sfk_cape", "name": "Silverlaine's Moonlit Drape", "rarity": 4,
         "icon": "INV_Misc_Cape_10", "boss": "Baron Silverlaine", "word": "cape",
         "svg": drape(), "layers": {"trim": drape_trim(), "slash": slash_sprite()},
         "anim": [
             {"kind": "pulse", "key": K("sfk_cape", "trim"), "a": [0.1, 0.45], "speed": 1.0, "color": [0.8, 0.84, 0.95], "blend": "ADD"},
             {"kind": "glint", "sprite": "k_sfk_cape_slash", "n": 2, "spots": [[40, 290, 124, 430], [388, 290, 472, 430]], "size": [64, 84],
              "life": 0.45, "gap": [1.0, 2.4], "color": [0.85, 0.7, 1.0], "blend": "ADD", "at": "front"},
             {"kind": "particles", "sprite": "a_wisp", "n": 2, "box": [36, 420, 110, 490], "vx": [-14, -4], "vy": [-30, -15], "life": [1.2, 2.0],
              "size": [18, 28], "color": VIOC, "alpha": 0.5, "grow": 0.6, "blend": "ADD", "at": "behind"},
             {"kind": "particles", "sprite": "a_wisp", "n": 2, "box": [402, 420, 476, 490], "vx": [4, 14], "vy": [-30, -15], "life": [1.2, 2.0],
              "size": [18, 28], "color": VIOC, "alpha": 0.5, "grow": 0.6, "blend": "ADD", "at": "behind"},
         ]},
        {"id": "set_sfk_blade", "slot": "main", "kind": "weapon", "art": "sfk_blade", "name": "Deathsworn Wolf-Fang Blade", "rarity": 5,
         "icon": "INV_Sword_13", "boss": "Deathsworn Captain", "word": "blade",
         "svg": blade(), "layers": {"runes": blade_runes(), "edge": blade_edge(), "slash": slash_sprite()},
         "anim": [
             {"kind": "pulse", "key": K("sfk_blade", "runes"), "a": [0.2, 1.0], "speed": 2.6, "blend": "ADD"},
             {"kind": "scroll", "sprite": "a_shine", "mask": K("sfk_blade", "edge"), "scale": 70, "vx": 10, "vy": -60, "color": [0.85, 0.8, 1.0], "blend": "ADD", "alpha": 0.8},
             {"kind": "glint", "sprite": "k_sfk_blade_slash", "n": 1, "spots": [[440, 30, 505, 130]], "size": [64, 80],
              "life": 0.45, "gap": [1.6, 3.0], "color": [0.7, 0.45, 1.0], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_sfk_aura", "slot": "effect", "kind": "effect", "art": "fx_sfk_frenzy", "name": "Razorclaw's Moonlit Frenzy", "rarity": 4,
         "icon": "Ability_Druid_Rake", "boss": "Razorclaw the Butcher", "word": "aura", "glow": (0.62, 0.42, 1.0),
         "fx": {"layer": "back", "anim": "pulse"},
         "layers": {"moon": moon(), "slash": slash_sprite()},
         "anim": [
             {"kind": "pulse", "key": K("fx_sfk_frenzy", "moon"), "a": [0.65, 0.95], "speed": 0.6, "at": "behind"},
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [0.6, 0.35, 1.0], "a": [0.15, 0.4], "speed": 1.6, "blend": "ADD", "at": "behind"},
             {"kind": "glint", "sprite": "k_fx_sfk_frenzy_slash", "n": 4, "spots": [[440, 10, 500, 160], [0, 200, 50, 300], [0, 330, 50, 470], [462, 200, 512, 470]],
              "size": [130, 170], "life": 0.45, "gap": [0.5, 1.4], "color": [0.85, 0.7, 1.0], "blend": "ADD", "at": "front"},
             {"kind": "particles", "sprite": "a_wisp", "n": 5, "box": [60, 300, 452, 460], "vx": [-10, 10], "vy": [-40, -20], "life": [1.4, 2.2],
              "size": [26, 40], "color": [0.45, 0.25, 0.8], "alpha": 0.55, "grow": 0.8, "blend": "ADD", "at": "behind"},
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
