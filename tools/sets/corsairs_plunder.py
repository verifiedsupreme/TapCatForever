"""Corsair's Plunder set (1.7.12): a Rare (blue) chest set. A dashing sea-cat captain who found a chest of jewels:
a big tricorn hat with a sweeping plume and a jewelled skull badge, gold-fringed epaulettes, a navy captain's coat
with a crimson sash studded with gems, a tattered sail cape tied on with ropes, a cutlass with a jewelled basket
guard and an aura of crashing sea spray, rising bubbles and tumbling gems. No zone, bosses or recipes: chests of
Rare quality drop its pieces.
  python3 tools/sets/corsairs_plunder.py            -> Art/v/k_thcors_*.tga, Art/thcors_*.tga, Sets/CorsairsPlunder.lua
  python3 tools/set_preview.py tools/sets/corsairs_plunder.py <out>   -> animated preview
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: navy coat, charcoal tricorn, pirate gold, crimson sash, sailcloth, rope, steel, sea
NAVY, NAVY2, NAVYD = "#24427a", "#3a64ab", "#162a52"
HAT, HAT2, HATD = "#2c2738", "#433b56", "#1c1826"
GOLD, GOLD2, GOLDD = "#f2c14e", "#ffe48a", "#b8862a"
SASH, SASH2, SASHD = "#c8303e", "#e8606e", "#86202c"
SHIRT, SHIRT2 = "#f8f4ea", "#ddd4c0"
SAIL, SAIL2, SAILD, PATCH = "#efe3c4", "#fbf4e0", "#cdb98e", "#d9c59a"
ROPE, ROPE2, ROPED = "#bf9056", "#ddb276", "#7e5a32"
STEEL, STEEL2, STEELD = "#cdd6e0", "#f2f6fa", "#8c9aaa"
LEATH = "#5a3a28"
BONE, BONE2 = "#f6eed8", "#d8ccac"
RUBY, EMER, SAPH, AMET, TOPAZ = "#e8304a", "#2fcf72", "#3a86ff", "#b05cf0", "#ffb52a"
SEA, SEA2, SEAD, FOAM = "#22a9b4", "#7ae6e0", "#167a8c", "#ffffff"
GOLDC = [1.0, 0.88, 0.45]
SEAC = [0.6, 0.95, 1.0]

def A(part): return "thcors_" + part

WIDEBLUR = ('<defs><filter id="wblur" filterUnits="userSpaceOnUse" x="-400" y="-400" width="1100" height="1100">'
            '<feGaussianBlur stdDeviation="%s"/></filter></defs>')
def blur(s, sd=5): return WIDEBLUR % sd + '<g filter="url(#wblur)">%s</g>' % s

def sprite(inner, S=32):
    """a small particle sprite: the drawing centred in an exact S x S box (faint corner dots fix the crop)"""
    dots = ('<rect x="2" y="2" width="1" height="1" fill="#fff" opacity=".03"/>'
            '<rect x="%d" y="%d" width="1" height="1" fill="#fff" opacity=".03"/>' % (1 + S, 1 + S))
    return '<g transform="translate(%.1f %.1f)">%s</g>%s' % (2 + S / 2.0, 2 + S / 2.0, inner, dots)

def rot(x, y, ang, s, sc=1.0):
    return '<g transform="translate(%.1f %.1f) rotate(%.1f) scale(%.3f)">%s</g>' % (x, y, ang, sc, s)

def frames(n, fn, name="fl"): return {"%s%d" % (name, k + 1): fn(k) for k in range(n)}

def cub(p0, p1, p2, p3, t):
    u = 1 - t
    return (u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
            u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1])

def H(x, y):   # head space -> 512 canvas
    return 2 * (128 + 0.8 * (x - 128)), 2 * (32 + 0.8 * (y - 28))
def B(x, y):   # body space -> 512 canvas
    return 2 * x, 2 * (y + 16)
def box(c, w, h): return [round(c[0] - w), round(c[1] - h), round(c[0] + w), round(c[1] + h)]

def cutgem(x, y, r, col, shape="round", ink=2.4, ang=0):
    """a faceted jewel: round brilliant, oval, square (emerald cut) or marquise, with a bright table and a highlight"""
    hi = light(col, 0.55)
    if shape == "square":
        s = RC(-r, -r, 2 * r, 2 * r, col, r * 0.3, ink) + RC(-r * 0.5, -r * 0.5, r, r, hi, r * 0.15, 0)
        s += LN("M %.1f %.1f L %.1f %.1f M %.1f %.1f L %.1f %.1f" % (-r, -r, -r * 0.5, -r * 0.5, r, r, r * 0.5, r * 0.5), darker(col, 0.75), 1)
    elif shape == "marquise":
        d = "M 0 %.1f Q %.1f 0 0 %.1f Q %.1f 0 0 %.1f Z" % (-r * 1.4, r * 1.1, r * 1.4, -r * 1.1, -r * 1.4)
        s = P(d, col, ink) + P("M 0 %.1f Q %.1f 0 0 %.1f Q %.1f 0 0 %.1f Z" % (-r * 0.8, r * 0.45, r * 0.8, -r * 0.45, -r * 0.8), hi, 0)
    elif shape == "oval":
        s = EL(0, 0, r * 0.8, r * 1.1, col, ink) + EL(0, -r * 0.1, r * 0.4, r * 0.6, hi, 0)
    else:
        s = CI(0, 0, r, col, ink)
        pts = [(math.cos(math.radians(a)) * r * 0.55, math.sin(math.radians(a)) * r * 0.55) for a in range(-90, 270, 45)]
        s += P("M " + " L ".join("%.1f %.1f" % p for p in pts) + " Z", hi, 0)
        s += LN(" ".join("M %.1f %.1f L %.1f %.1f" % (px, py, px * 1.8, py * 1.8) for px, py in pts), darker(col, 0.8), 0.9, .7)
    s += '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#fff" opacity=".95"/>' % (-r * 0.35, -r * 0.4, max(1.1, r * 0.24))
    return rot(x, y, ang, s)

def rope(d, w=6):
    """a twisted rope along a path: ink, tan, and dark diagonal twists drawn as a dash pattern"""
    return (LN(d, INK, w + 3.5) + LN(d, ROPE, w)
            + '<path d="%s" fill="none" stroke="%s" stroke-width="%.1f" stroke-dasharray="1.8 %.1f" opacity=".85"/>' % (d, ROPED, w, w * 0.75)
            + LN(d, ROPE2, w * 0.25, .7))

# ---------------------------------------------------------------- helm: tricorn with a plume and a jewelled skull (head space)
CROWN = "M 64 58 C 58 8 98 -4 128 -4 C 158 -4 198 8 192 58 Z"
BRIM_TOP = "M 252 38 C 238 44 218 30 198 18 C 180 40 158 58 128 56 C 98 58 76 40 58 18 C 38 30 18 44 4 38"
BRIM = BRIM_TOP + " C 18 78 70 102 128 106 C 186 102 238 78 252 38 Z"

def plume(p0, p1, p2, p3, W, col, shade, n=11, t0=0.0, t1=1.0, ink=3.2):
    """a fluffy ostrich plume along a cubic spine: scalloped upper edge, smoother lower edge, a quill"""
    sp = [cub(p0, p1, p2, p3, t0 + (t1 - t0) * i / float(n)) for i in range(n + 1)]
    up, lo = [], []
    for i, (x, y) in enumerate(sp):
        a, b = sp[max(i - 1, 0)], sp[min(i + 1, n)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1
        nx, ny = dy / L, -dx / L
        t = i / float(n)
        w = W * (math.sin(math.pi * min(0.15 + t * 0.95, 1.0)) ** 0.7) + 1.5
        up.append((x + nx * w, y + ny * w, nx, ny))
        lo.append((x - nx * w * 0.75, y - ny * w * 0.75, nx, ny))
    d = "M %.1f %.1f " % sp[0]
    d += "L %.1f %.1f " % up[0][:2]
    for i in range(n):
        (x0, y0, nx, ny), (x1, y1, _, _) = up[i], up[i + 1]
        d += "Q %.1f %.1f %.1f %.1f " % ((x0 + x1) / 2 + nx * 6, (y0 + y1) / 2 + ny * 6, x1, y1)
    d += "Q %.1f %.1f %.1f %.1f " % (sp[n][0] + (sp[n][0] - sp[n - 1][0]) * 1.2, sp[n][1] + (sp[n][1] - sp[n - 1][1]) * 1.2, lo[n][0], lo[n][1])
    for i in range(n, 0, -1):
        (x0, y0, nx, ny), (x1, y1, _, _) = lo[i], lo[i - 1]
        d += "Q %.1f %.1f %.1f %.1f " % ((x0 + x1) / 2 - nx * 3.5, (y0 + y1) / 2 - ny * 3.5, x1, y1)
    d += "Z"
    s = P(d, col, ink)
    # soft shade on the underside and a few frond strokes
    sh = "M %.1f %.1f " % sp[1] + " ".join("L %.1f %.1f" % (x - nx * w * 0.0, y - ny * 0.0) for x, y, nx, ny in [])
    s += LN("M " + " L ".join("%.1f %.1f" % ((sp[i][0] + lo[i][0]) / 2, (sp[i][1] + lo[i][1]) / 2) for i in range(1, n)), shade, W * 0.5, .55)
    for i in range(2, n - 1, 2):
        x, y = sp[i]; ux, uy = up[i][0], up[i][1]
        s += LN("M %.1f %.1f L %.1f %.1f" % (x, y, x + (ux - x) * 0.75, y + (uy - y) * 0.75), shade, 1.3, .7)
    s += LN("M " + " L ".join("%.1f %.1f" % p for p in sp[:-1]), darker(col, 0.72), 1.8)
    return s

PLUME_BASE = (182, 32)
def cockade():
    """a gold rosette pinning the plume to the hat, a ruby at its heart"""
    cx, cy = PLUME_BASE[0] + 2, PLUME_BASE[1] + 2
    s = ""
    for a in range(0, 360, 30):
        x, y = cx + math.cos(math.radians(a)) * 9, cy + math.sin(math.radians(a)) * 9
        s += CI(x, y, 4.6, GOLD, 2.2)
    s += CI(cx, cy, 8.5, GOLD2, 2.4) + cutgem(cx, cy, 5, RUBY, ink=2)
    return s

def plume_frame(k):
    sway = (-5, -1, 4, -1)[k]
    bx, by = PLUME_BASE
    s = rot(bx, by, sway * 0.6 - 2, plume((0, 0), (-4, -20), (26, -30), (54, -22), 7, SASH, SASHD, n=8))
    s += rot(bx, by, sway, plume((0, 0), (6, -20), (42, -28), (76, -8), 13, "#fbf8f0", "#c7d2e0"))
    s += rot(bx, by, sway, plume((0, 0), (6, -20), (42, -28), (76, -8), 8.5, SAPH, darker(SAPH, 0.7), n=5, t0=0.72, t1=1.0, ink=0))
    s += cockade()
    return HEAD(s)

SKULL = "M 112 78 C 106 56 150 56 144 78 C 144 84 140 86 139 92 L 117 92 C 116 86 112 84 112 78 Z"
def skull_badge():
    cx, cy = 128, 76
    s = ""
    # crossed gold cutlasses behind the skull
    for sx in (-1, 1):
        bl = "M %d %d Q %d %d %d %d" % (cx - sx * 26, cy + 24, cx - sx * 4, cy + 2, cx + sx * 24, cy - 20)
        s += LN(bl, INK, 7.5) + LN(bl, GOLD2, 4)
        s += CI(cx - sx * 26, cy + 24, 4, GOLD, 2.2)
    s += P(SKULL, BONE, 3.6)
    s += P("M 116 82 C 114 70 124 64 132 64 C 122 68 120 76 120 86 Z", "#ffffff", 0, ' opacity=".6"')
    for sx in (-1, 1):
        s += EL(cx + sx * 8, 77, 6, 5.5, "#2a1f2a", 0)
        s += cutgem(cx + sx * 8, 77, 3.8, EMER, ink=1.4)
    s += P("M 126 84 L 130 84 L 128 80 Z", "#2a1f2a", 0)
    for x in (121, 126, 131, 136):
        s += LN("M %d 88 L %d 92" % (x - 1 if x < 128 else x, x - 1 if x < 128 else x), BONE2, 1.6)
    s += LN("M 118 88 L 138 88", BONE2, 1.4)
    # the big diamond on the brow
    s += cutgem(cx, 63, 5.5, "#dff4ff", shape="square", ink=2.2, ang=45)
    return s

def helm():
    s = P(CROWN, HAT, 5)
    s += P("M 78 50 C 74 18 104 6 126 6 C 104 14 92 30 94 50 Z", HAT2, 0)
    # a crimson silk band peeking above the brim
    s += P("M 66 46 Q 128 38 190 46 L 190 56 Q 128 50 66 56 Z", SASH, 3)
    s += P(BRIM, HAT, 5)
    s += '<clipPath id="thcbrim"><path d="%s"/></clipPath>' % BRIM
    s += '<g clip-path="url(#thcbrim)">%s</g>' % (P("M 0 30 C 30 50 70 70 128 74 C 186 70 226 50 256 30 L 256 0 L 0 0 Z", HAT2, 0, ' opacity=".7"')
                                                  + LN("M 10 52 C 40 86 90 100 128 102 C 166 100 216 86 246 52", HATD, 6, .8))
    s += P(BRIM, "none", 5)
    # the gold braid along the turned-up brim, with studs
    s += LN(BRIM_TOP, INK, 12) + LN(BRIM_TOP, GOLD, 7.5) + LN(BRIM_TOP, GOLD2, 2.2, .9)
    s += skull_badge()
    return HEAD(s)

def helm_trim_mask():
    return HEAD('<path d="%s" fill="none" stroke="#fff" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>' % BRIM_TOP
                + '<path d="%s" fill="#fff"/>' % SKULL)

def helm_glow():
    s = ""
    for sx in (-1, 1):
        s += blur(CI(128 + sx * 8, 77, 6, EMER, 0), 3) + CI(128 + sx * 8, 77, 2, "#eafff0", 0)
    s += blur(CI(128, 63, 8, "#cfefff", 0), 3) + CI(128, 63, 2.2, "#ffffff", 0)
    return HEAD(s)

# ---------------------------------------------------------------- shoulders: gold-fringed epaulettes (body space)
def ep_pad():
    cx, cy = SH_C[0] - 4, SH_C[1] - 6
    return cx, cy

def epaulette():
    cx, cy = ep_pad()
    s = EL(cx, cy, 34, 17, GOLD, 4.5, rot=-12)
    s += EL(cx, cy - 1, 26, 11, NAVY, 2.4, rot=-12)
    s += EL(cx - 6, cy - 5, 14, 4, NAVY2, 0, rot=-12)
    # gold stitched rope border
    s += '<ellipse cx="%.1f" cy="%.1f" rx="30" ry="14" fill="none" stroke="%s" stroke-width="1.6" stroke-dasharray="2 3" transform="rotate(-12 %.1f %.1f)"/>' % (cx, cy, GOLDD, cx, cy)
    # an embroidered gold anchor and a sapphire stud
    ax, ay = cx - 2, cy - 2
    s += LN("M %d %d L %d %d M %d %d L %d %d" % (ax, ay - 7, ax, ay + 6, ax - 5, ay - 4, ax + 5, ay - 4), GOLD2, 2)
    s += LN("M %d %d Q %d %d %d %d Q %d %d %d %d" % (ax - 7, ay + 1, ax - 6, ay + 7, ax, ay + 7, ax + 6, ay + 7, ax + 7, ay + 1), GOLD2, 2)
    s += cutgem(cx + 14, cy - 6, 4.2, SAPH, ink=2) + cutgem(cx - 18, cy + 2, 3.4, RUBY, ink=1.8)
    # the button that holds it on, at the neck end
    s += CI(cx + 26, cy - 10, 4.5, GOLD2, 2.4)
    return BOTH(s)

def fringe(k):
    cx, cy = ep_pad()
    s = ""
    n = 10
    for i in range(n):
        a = math.radians(12 + 168 * i / float(n - 1))
        x0 = cx + math.cos(a) * 31 * math.cos(math.radians(-12)) - math.sin(a) * 14 * math.sin(math.radians(-12))
        y0 = cy + math.cos(a) * 31 * math.sin(math.radians(-12)) + math.sin(a) * 14 * math.cos(math.radians(-12))
        L = 17 + 5 * math.sin(i * math.pi / (n - 1))
        sw = math.sin(k * math.pi / 2 + i * 0.7) * 7 + (i - n / 2.0) * 1.5
        cord = RC(-2.8, 0, 5.6, L, GOLD if i % 2 else GOLD2, 2.8, 2) + CI(0, L + 1, 3.2, GOLDD, 1.8)
        s += rot(x0, y0 - 2, sw, cord)
    return BOTH(s)

def ep_mask():
    cx, cy = ep_pad()
    return BOTH(EL(cx, cy, 34, 17, "#fff", 0, rot=-12).replace('stroke="%s"' % INK, 'stroke="none"'))

def ep_glow():
    cx, cy = ep_pad()
    return BOTH(blur(CI(cx + 14, cy - 6, 7, SAPH, 0), 3) + CI(cx + 14, cy - 6, 1.8, "#eaf4ff", 0)
                + blur(CI(cx - 18, cy + 2, 6, RUBY, 0), 3))

# ---------------------------------------------------------------- chest: navy captain's coat, crimson sash of gems (body space)
SASH_C = ((62, 146), (118, 156), (160, 176), (198, 196))
def sash_pts(n, t0=0.12, t1=0.88):
    return [cub(*SASH_C, t=t0 + (t1 - t0) * i / float(n - 1)) for i in range(n)]
SASH_GEMS = [(EMER, "oval"), (SAPH, "round"), (TOPAZ, "square"), (AMET, "marquise"), (RUBY, "round")]

def sash_path():
    top = [(x, y - 11) for x, y in [cub(*SASH_C, t=i / 12.0) for i in range(13)]]
    bot = [(x, y + 11) for x, y in [cub(*SASH_C, t=i / 12.0) for i in range(13)]]
    return "M " + " L ".join("%.1f %.1f" % p for p in top) + " L " + " L ".join("%.1f %.1f" % p for p in reversed(bot)) + " Z", top, bot

def chest():
    s = P(BODY_OUT, NAVY, 5)
    inner = ""
    # the shirt with its ruffled jabot
    inner += P("M 102 116 Q 128 124 154 116 L 138 214 L 118 214 Z", SHIRT, 3.5)
    jab = "M 116 136 L 140 136"
    for i in range(6):
        y = 140 + i * 7.5
        w = 13 - i * 1.7
        jab += " L %.1f %.1f Q %.1f %.1f %.1f %.1f" % (128 + w + 2, y, 128 + w + 4, y + 4, 128 + w - 1, y + 6)
    jab += " L 128 188"
    for i in range(5, -1, -1):
        y = 140 + i * 7.5
        w = 13 - i * 1.7
        jab += " L %.1f %.1f Q %.1f %.1f %.1f %.1f" % (128 - w + 1, y + 6, 128 - w - 4, y + 4, 128 - w - 2, y)
    inner += P(jab + " Z", SHIRT, 2.6)
    for i in range(5):
        y = 146 + i * 7.5
        w = 10 - i * 1.7
        inner += LN("M %.1f %.1f Q 128 %.1f %.1f %.1f" % (128 - w, y, y + 3, 128 + w, y), SHIRT2, 1.4)
    inner += LN("M 128 140 L 128 184", SHIRT2, 1.2, .8)
    # navy lapels with gold edges and buttons
    for sx in (-1, 1):
        lap = "M %d 118 L %d 116 L %d 204 L %d 210 Q %d 168 %d 118 Z" % (128 + sx * 48, 128 + sx * 26, 128 + sx * 10, 128 + sx * 20, 128 + sx * 40, 128 + sx * 48)
        inner += P(lap, NAVY2, 3)
        inner += LN("M %d 117 L %d 205" % (128 + sx * 25, 128 + sx * 11), INK, 6.5) + LN("M %d 117 L %d 205" % (128 + sx * 25, 128 + sx * 11), GOLD, 3.6)
        for j, y in enumerate((150, 172, 194)):
            x = 128 + sx * (32 - (y - 120) * 0.14)
            inner += CI(x, y, 4.2, GOLD, 2.4) + CI(x - 1.2, y - 1.2, 1.3, "#ffffff", 0)
    # side shading of the coat
    inner += P("M 56 214 Q 58 160 80 116 L 66 116 Q 52 160 52 214 Z", NAVYD, 0) + P("M 200 214 Q 198 160 176 116 L 190 116 Q 204 160 204 214 Z", NAVYD, 0)
    # the sash, slung from the left shoulder to the right hip, studded with gems
    d, top, bot = sash_path()
    inner += P(d, SASH, 3.5)
    inner += LN("M " + " L ".join("%.1f %.1f" % (x, y + 4) for x, y in top), SASH2, 3, .8)
    inner += LN("M " + " L ".join("%.1f %.1f" % (x, y - 3) for x, y in bot), SASHD, 3, .8)
    for edge in (top, bot):
        inner += '<path d="M %s" fill="none" stroke="%s" stroke-width="1.6" stroke-dasharray="3 3"/>' % (" L ".join("%.1f %.1f" % (x, y + (2.5 if edge is top else -2.5)) for x, y in edge), GOLD)
    for (x, y), (col, shape) in zip(sash_pts(5), SASH_GEMS):
        inner += CI(x, y, 7.5, GOLD, 2.2) + cutgem(x, y, 5.2, col, shape, ink=2)
    # the wide belt and its big gold buckle
    inner += RC(52, 200, 152, 14, LEATH, 3, 4) + LN("M 56 207 L 200 207", "#3e271a", 1.6)
    inner += RC(114, 197, 28, 20, GOLD, 4, 3.5) + RC(120, 202, 16, 10, LEATH, 2, 2) + LN("M 118 200 L 138 200", GOLD2, 1.6)
    s += '<g clip-path="url(#chestclip)">%s</g>' % inner
    s += P(BODY_OUT, "none", 5)
    return s

def chest_gem_mask():
    s = ""
    for (x, y) in sash_pts(5): s += CI(x, y, 7.5, "#fff", 0)
    s += '<rect x="114" y="197" width="28" height="20" rx="4" fill="#fff"/>'
    return s

def chest_glow():
    s = ""
    for (x, y), (col, shape) in zip(sash_pts(5), SASH_GEMS):
        s += blur(CI(x, y, 9, col, 0), 3.5) + CI(x - 1.5, y - 2, 1.8, "#ffffff", 0)
    return s

# ---------------------------------------------------------------- cape: a tattered sail tied on with ropes (side drapes)
HEM = [(30, 196), (33, 212), (39, 202), (45, 217), (51, 205), (57, 215), (62, 209)]
NOTCHES = {5: 9, 8: 7}
def sail_out():
    pts = qpts((74, 108), (30, 150), (30, 196), 10)
    d = "M 74 108"
    for i, (x, y) in enumerate(pts[1:], 1):
        if i in NOTCHES:
            px, py = pts[i - 1]
            mx, my = (px + x) / 2.0, (py + y) / 2.0
            d += " L %.1f %.1f L %.1f %.1f" % (mx + NOTCHES[i], my + 2, x, y)
        else:
            d += " L %.1f %.1f" % (x, y)
    d += " " + " ".join("L %d %d" % p for p in HEM[1:])
    d += " Q 60 170 96 120 Z"
    return d

def side(s): return s + mirror(s, 128)

def cape():
    out = sail_out()
    s = side(P(out, SAIL, 5))
    clip = '<clipPath id="thcsail"><path d="%s"/></clipPath>' % out
    inner = ""
    # stitched sail panels running down the drape
    for k in range(4):
        a = 0.2 + k * 0.22
        x0, y0 = 74 + (96 - 74) * a, 108 + (120 - 108) * a
        inner += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x0 - 10 * a, y0, 34 + 30 * a, 150 + 8 * a, 34 + 22 * a, 216), SAILD, 2, .9)
    # two faded crimson sail stripes, edged with stitching
    for y0 in (134, 170):
        band = "M 10 %d Q 50 %d 100 %d L 100 %d Q 50 %d 10 %d Z" % (y0 + 14, y0 + 2, y0 - 8, y0 + 4, y0 + 14, y0 + 26)
        inner += P(band, SASH, 2.4, ' opacity=".85"')
        inner += '<path d="M 10 %d Q 50 %d 100 %d" fill="none" stroke="%s" stroke-width="1.2" stroke-dasharray="2 2.5"/>' % (y0 + 17, y0 + 5, y0 - 5, SAIL2)
    # a sewn-on patch and a torn hole
    inner += RC(38, 186, 15, 13, PATCH, 2, 2.4) + '<rect x="40" y="188" width="11" height="9" fill="none" stroke="%s" stroke-width="1.2" stroke-dasharray="1.5 2"/>' % ROPED
    inner += P("M 70 128 L 74 122 L 78 127 L 82 123 L 80 132 L 75 134 Z", "#5d4a32", 2)
    # shading toward the inside
    inner += P("M 80 118 Q 58 168 60 212 L 80 212 Q 78 170 98 122 Z", SAILD, 0, ' opacity=".6"')
    s += side(clip + '<g clip-path="url(#thcsail)">%s</g>' % inner)
    s += side(P(out, "none", 5))
    # the bolt rope sewn along the outer edge, and the lines tying the sail at the shoulder
    s += side(rope("M 72 110 Q 31 150 31 194", 4.2))
    s += side(rope("M 66 114 Q 82 104 98 116", 5) + CI(80, 108, 6.5, ROPE, 3) + LN("M 76 106 Q 80 112 84 106", ROPED, 1.6)
              + CI(70, 113, 4, "#9aa3ae", 2.2) + CI(70, 113, 1.6, "#5a6270", 0))
    return s

def cape_flutter(k):
    """a loose line and a few torn strips at the hem, flapping in the sea wind"""
    s = ""
    w = math.sin(k * math.pi / 2)
    w2 = math.cos(k * math.pi / 2)
    # a short loose line with a frayed tip, swinging from the knot at the shoulder
    ex, ey = 66 + w * 4, 138 + w2 * 2
    s += rope("M 78 110 Q %.1f %.1f %.1f %.1f" % (68 + w * 2, 122, ex, ey), 3.6)
    for j in (-1, 0, 1):
        s += LN("M %.1f %.1f L %.1f %.1f" % (ex, ey, ex + j * 2.5 + w * 1.5, ey + 7), ROPE2, 1.5)
    # torn sail ribbons at the hem
    for i, (x, y) in enumerate(((36, 208), (48, 212), (58, 212))):
        sw = math.sin(k * math.pi / 2 + i * 1.4) * 5
        s += P("M %d %d Q %.1f %.1f %.1f %.1f L %.1f %.1f Q %.1f %.1f %d %d Z" % (x - 3, y - 4, x - 4 + sw * 0.5, y + 5, x - 3 + sw, y + 12,
                                                                                   x + 1 + sw, y + 10, x + 2 + sw * 0.5, y + 4, x + 3, y - 4), SAIL, 2)
    return side(s)

# ---------------------------------------------------------------- weapon: a jewelled cutlass (right paw)
BLADE = "M -7 -20 C -8 -62 -4 -104 14 -136 L 22 -128 C 28 -104 26 -82 21 -62 C 17 -46 12 -32 9 -20 Z"
def cutlass():
    s = ""
    # the knuckle bow: a gold basket from the guard round to the pommel
    bow = "M -14 -18 C -32 -8 -28 18 -4 25"
    s += LN(bow, INK, 9) + LN(bow, GOLD, 5) + LN(bow, GOLD2, 1.6, .9)
    s += RC(-5, -16, 10, 38, LEATH, 3, 3.5)
    for k in range(4): s += LN("M -5 %d L 5 %d" % (-10 + k * 8, -6 + k * 8), "#2e1d14", 1.8)
    s += CI(0, 25, 7, GOLD, 3) + cutgem(0, 25, 3.6, RUBY, ink=1.6)
    # the blade
    s += P(BLADE, STEEL, 4.5)
    s += P("M -4 -24 C -5 -62 -1 -100 13 -128 C 5 -100 0 -62 1 -24 Z", STEEL2, 0, ' opacity=".9"')
    s += LN("M 13 -26 C 18 -46 22 -72 21 -94", STEELD, 2, .8)
    s += LN("M 4 -30 C 4 -62 8 -96 17 -122", STEELD, 1.6, .7)
    # the shell guard with its jewels
    s += P("M -18 -20 Q -16 -32 0 -34 Q 16 -32 20 -20 Q 10 -14 0 -16 Q -10 -14 -18 -20 Z", GOLD, 3.5)
    for x in (-10, -4, 4, 10):
        s += LN("M %d -19 L %d -30" % (x, x * 0.6), GOLDD, 1.4)
    s += P("M -20 -18 Q -30 -20 -28 -30 Q -24 -26 -18 -24 Z", GOLD, 2.4) + P("M 20 -18 Q 30 -16 30 -6 Q 26 -12 18 -14 Z", GOLD, 2.4)
    s += cutgem(0, -25, 5.6, RUBY, ink=2.2) + cutgem(-20, 2, 3.2, SAPH, ink=1.6) + cutgem(-13, 18, 2.8, EMER, ink=1.4)
    return RHAND(s)

def cutlass_mask():
    return RHAND('<path d="%s" fill="#fff"/>' % BLADE)

def cutlass_glow():
    return RHAND(blur(CI(0, -25, 9, RUBY, 0), 3.5) + CI(-1.5, -27, 1.8, "#fff", 0) + blur(CI(-20, 2, 5, SAPH, 0), 3) + blur(CI(-13, 18, 4.5, EMER, 0), 3))

# ---------------------------------------------------------------- aura: crashing waves, sea spray, bubbles and tumbling gems
def wave(k):
    """breaking waves curling in at both sides of the cat"""
    ph = k * math.pi / 2
    h = 30 + math.sin(ph) * 5
    cx = 38 + math.cos(ph) * 4
    top = 214 - h
    s = ""
    # the back swell (darker), then the curling breaker
    swell = "M 0 214 C 4 %.1f 20 %.1f 40 %.1f C 60 %.1f 76 %.1f 88 214 Z" % (top + 16, top + 8, top + 12, top + 14, top + 22)
    s += P(swell, SEAD, 3)
    curl = ("M 2 214 C 4 %.1f %.1f %.1f %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f "
            "C %.1f %.1f %.1f %.1f 76 214 Z") % (top + 12, cx - 26, top, cx, top,
                                                 cx + 18, top, cx + 26, top + 10, cx + 20, top + 16,
                                                 cx + 14, top + 10, cx + 4, top + 12, cx + 6, top + 22,
                                                 cx + 10, top + 30, 70, 206)
    s += P(curl, SEA, 3.5)
    s += LN("M 8 212 C 10 %.1f %.1f %.1f %.1f %.1f" % (top + 16, cx - 20, top + 8, cx - 2, top + 6), SEA2, 3, .8)
    # white foam on the lip of the wave
    foam = "M %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f" % (cx - 16, top + 4, cx - 8, top - 4, cx + 14, top - 4, cx + 22, top + 6,
                                                                                        cx + 26, top + 12, cx + 22, top + 18, cx + 18, top + 16)
    s += LN(foam, INK, 8) + LN(foam, FOAM, 5)
    rnd = random.Random(70 + k)
    for i in range(5):
        x = cx - 14 + i * 9 + rnd.uniform(-2, 2)
        y = top - 6 - rnd.uniform(0, 10) - math.sin(ph + i) * 3
        s += CI(x, y, rnd.uniform(1.8, 3.2), FOAM, 1.6)
    for i in range(3):
        x = 20 + i * 20 + rnd.uniform(-3, 3)
        s += CI(x, 208 - rnd.uniform(0, 8), 2, SEA2, 0)
    return side(s)

def gem_sprite():
    s = P("M -11 -3 L -6 -10 L 6 -10 L 11 -3 L 0 12 Z", "#f2f6ff", 2.4)
    s += LN("M -11 -3 L 11 -3 M -6 -10 L -3 -3 L 0 12 M 6 -10 L 3 -3 L 0 12 M -3 -3 L 0 -10 L 3 -3", "#9aa8c8", 1.1)
    s += P("M -5 -9 L -2 -4 L -9 -4 Z", "#ffffff", 0)
    return sprite(s)

GLINT = {"kind": "glint", "sprite": "t_sparkle", "life": 0.8, "color": GOLDC, "at": "front"}

SET = {
    "key": "thcors", "name": "Corsair's Plunder", "zone": None, "lua": "CorsairsPlunder", "file": "corsairs_plunder",
    "chest": 3,
    "about": "Corsair's Plunder: a Rare chest set, a sea-cat captain's tricorn, navy coat, sail cape and jewelled cutlass, dropped by Rare chests.",
    "preview_fur": "fur_ginger",
    "pieces": [
        {"id": "set_thcors_head", "slot": "head", "kind": "head", "art": A("head"), "name": "Corsair Captain's Plumed Tricorn", "rarity": 3,
         "icon": "INV_Helmet_66", "word": "hat",
         "svg": helm(), "layers": dict(frames(4, plume_frame), glow=helm_glow(), trim=helm_trim_mask()),
         "anim": [
             {"kind": "flip", "keys": [K(A("head"), "fl%d" % i) for i in range(1, 5)], "fps": 4},
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("head"), "trim"), "scale": 70, "vx": 60, "vy": 6, "color": [1.0, 0.95, 0.7], "blend": "ADD", "alpha": 0.8},
             {"kind": "pulse", "key": K(A("head"), "glow"), "a": [0.2, 1.0], "speed": 2.4, "blend": "ADD"},
             dict(GLINT, n=2, spots=[box(H(128, 70), 26, 18), box(H(40, 34), 30, 14), box(H(216, 34), 30, 14)], size=[14, 22], gap=[0.5, 1.4]),
         ]},
        {"id": "set_thcors_shoulders", "slot": "shoulder", "kind": "shoulder", "art": A("shoulders"), "name": "Gold-Fringed Corsair Epaulettes", "rarity": 3,
         "icon": "INV_Shoulder_25", "word": "shoulders",
         "svg": epaulette(), "layers": dict(frames(4, fringe), glow=ep_glow(), pad=ep_mask()),
         "anim": [
             {"kind": "flip", "keys": [K(A("shoulders"), "fl%d" % i) for i in range(1, 5)], "fps": 5},
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("shoulders"), "pad"), "scale": 60, "vx": 45, "vy": -20, "color": [1.0, 0.95, 0.7], "blend": "ADD", "alpha": 0.55},
             {"kind": "pulse", "key": K(A("shoulders"), "glow"), "a": [0.15, 0.85], "speed": 2.0, "blend": "ADD"},
             dict(GLINT, n=2, spots=[box(B(60, 125), 26, 12), box(B(196, 125), 26, 12)], size=[12, 20], gap=[0.6, 1.6]),
         ]},
        {"id": "set_thcors_chest", "slot": "chest", "kind": "chest", "art": A("chest"), "name": "Navy Captain's Jewelled Coat", "rarity": 3,
         "icon": "INV_Chest_Cloth_31", "word": "coat",
         "svg": chest(), "layers": {"gems": chest_gem_mask(), "glow": chest_glow()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("chest"), "gems"), "scale": 60, "vx": 50, "vy": 18, "color": [1.0, 0.97, 0.85], "blend": "ADD", "alpha": 0.8},
             {"kind": "pulse", "key": K(A("chest"), "glow"), "a": [0.15, 0.85], "speed": 1.8, "blend": "ADD"},
             dict(GLINT, n=2, spots=[box(B(*p), 10, 10) for p in sash_pts(5)], size=[12, 18], gap=[0.4, 1.2], color=[1.0, 1.0, 0.9]),
         ]},
        {"id": "set_thcors_cape", "slot": "back", "kind": "back", "art": A("cape"), "name": "Tattered Mainsail Cape", "rarity": 3,
         "icon": "INV_Misc_Cape_18", "word": "cape",
         "svg": cape(), "layers": frames(4, cape_flutter),
         "anim": [
             {"kind": "flip", "keys": [K(A("cape"), "fl%d" % i) for i in range(1, 5)], "fps": 4},
             {"kind": "particles", "sprite": "t_bubble", "n": 3, "box": [30, 320, 100, 430], "vx": [-14, -2], "vy": [-50, -26], "life": [1.4, 2.2],
              "size": [8, 14], "sway": 6, "color": SEAC, "alpha": 0.85, "at": "behind"},
             {"kind": "particles", "sprite": "t_bubble", "n": 3, "box": [412, 320, 482, 430], "vx": [2, 14], "vy": [-50, -26], "life": [1.4, 2.2],
              "size": [8, 14], "sway": 6, "color": SEAC, "alpha": 0.85, "at": "behind"},
         ]},
        {"id": "set_thcors_weapon", "slot": "main", "kind": "weapon", "art": A("weapon"), "name": "Jewel-Hilted Corsair Cutlass", "rarity": 3,
         "icon": "INV_Sword_30", "word": "cutlass",
         "svg": cutlass(), "layers": {"mask": cutlass_mask(), "glow": cutlass_glow()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("weapon"), "mask"), "scale": 80, "vx": 15, "vy": -70, "color": [0.9, 0.97, 1.0], "blend": "ADD", "alpha": 0.8},
             {"kind": "pulse", "key": K(A("weapon"), "glow"), "a": [0.2, 1.0], "speed": 2.6, "blend": "ADD"},
             dict(GLINT, n=2, spots=[[330, 120, 370, 160], [300, 360, 350, 400]], size=[14, 22], gap=[0.5, 1.3], color=[1.0, 1.0, 0.9]),
         ]},
        {"id": "set_thcors_aura", "slot": "effect", "kind": "effect", "art": A("aura"), "name": "Spray of the Plundered Seas", "rarity": 3,
         "icon": "INV_Misc_Gem_Variety_02", "word": "aura", "glow": (0.2, 0.85, 0.8),
         "fx": {"layer": "back", "anim": "pulse"},
         "layers": dict(frames(4, wave), gem=gem_sprite()),
         "anim": [
             {"kind": "particles", "sprite": "a_wisp", "n": 4, "box": [20, 400, 492, 450], "vx": [-12, 12], "vy": [-24, -10], "life": [1.4, 2.0],
              "size": [40, 60], "grow": 0.8, "color": [0.7, 0.95, 0.95], "alpha": 0.55, "at": "behind"},
             {"kind": "flip", "keys": [K(A("aura"), "fl%d" % i) for i in range(1, 5)], "fps": 4, "at": "front"},
             {"kind": "particles", "sprite": "k_thcors_aura_gem", "n": 5, "box": [60, 340, 452, 440], "vx": [-14, 14], "vy": [-70, -40], "life": [1.8, 2.6],
              "size": [14, 20], "spin": [-2.4, 2.4], "rainbow": True, "at": "front"},
             {"kind": "particles", "sprite": "t_bubble", "n": 5, "box": [40, 300, 472, 440], "vx": [-8, 8], "vy": [-60, -34], "life": [1.6, 2.4],
              "size": [8, 15], "sway": 8, "color": SEAC, "alpha": 0.85, "at": "behind"},
             {"kind": "particles", "sprite": "a_spark", "n": 6, "box": [50, 360, 140, 400], "vx": [-30, 30], "vy": [-70, -30], "life": [0.6, 1.0],
              "size": [8, 14], "color": [0.85, 1.0, 1.0], "blend": "ADD", "at": "front"},
             dict(GLINT, n=3, spots=[[60, 120, 160, 420], [352, 120, 452, 420]], size=[16, 26], gap=[0.3, 1.0]),
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
