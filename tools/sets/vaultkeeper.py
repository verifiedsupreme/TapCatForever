"""Vaultkeeper set (chest set, Legendary): the keeper of the greatest treasure vault in the cosmos. Gold and
midnight: a radiant crown with a starlit gem under a ring of orbiting golden keys, celestial pauldrons with
golden constellation lines, a midnight robe with a glowing keyhole sigil, a starfield cape with stars drifting
inside the drapes, a giant ornate golden key and an aura of slowly orbiting keys and coins with drifting stars
and a golden glow. No zone, bosses or recipes: Legendary chests (rarity 5) drop its pieces.
  python3 tools/sets/vaultkeeper.py            -> Art/v/k_thvault_*.tga, Art/thvault_*.tga, Sets/Vaultkeeper.lua
  python3 tools/set_preview.py tools/sets/vaultkeeper.py <out>   -> animated preview
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: vault gold, midnight velvet, starlit sapphire, starlight
GOLD, GOLD2, GOLD3, GOLDD, GOLDS = "#f6c443", "#ffe48a", "#fff4c8", "#d0901f", "#a8661a"
NAVY, NAVY2, NAVY3 = "#151845", "#232a6c", "#38419a"
SAPH, SAPH2, SAPH3 = "#2f5fe0", "#6f9dff", "#c8dcff"
STARC = "#fff8dc"
GLOWG = "#ffbf3a"     # the blurred golden glows
GOLDC = [1.0, 0.83, 0.42]
STARRGB = [1.0, 0.95, 0.75]

WIDEBLUR = ('<defs><filter id="wblur%s" filterUnits="userSpaceOnUse" x="-400" y="-400" width="1100" height="1100">'
            '<feGaussianBlur stdDeviation="%s"/></filter></defs>')
def blur(s, sd=5):
    tag = str(sd).replace(".", "_")
    return (WIDEBLUR % (tag, sd)) + '<g filter="url(#wblur%s)">%s</g>' % (tag, s)

def sprite(inner, S=32):
    """a small particle sprite: the drawing centred in an exact S x S box (faint corner dots fix the crop)"""
    dots = ('<rect x="2" y="2" width="1" height="1" fill="#fff" opacity=".03"/>'
            '<rect x="%d" y="%d" width="1" height="1" fill="#fff" opacity=".03"/>' % (1 + S, 1 + S))
    return '<g transform="translate(%.1f %.1f)">%s</g>%s' % (2 + S / 2.0, 2 + S / 2.0, inner, dots)

def frames(n, fn, seed=5100):
    return {"fl%d" % (k + 1): fn(random.Random(seed + k), k) for k in range(n)}

# canvas helpers: a point in head space / body space / the right paw -> the 512 canvas (for particle boxes)
def hc(x, y): return [round(2 * (128 + (x - 128) * 0.8)), round(2 * (16 + (y - 28) * 0.8 + 16))]
def bc(x, y): return [round(2 * x), round(2 * (y + 16))]
def rc(x, y):
    a = math.radians(14)
    return bc(166 + x * math.cos(a) - y * math.sin(a), 200 + x * math.sin(a) + y * math.cos(a))
def box(p, q): return [min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1])]

def rot(x, y, ang, s, sc=1.0):
    return '<g transform="translate(%.1f %.1f) rotate(%.1f) scale(%.3f)">%s</g>' % (x, y, ang, sc, s)

def star4(x, y, r, fill=STARC, ink=2.5, thin=0.3):
    """a four-pointed twinkle star"""
    t = r * thin
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
        x, y - r, x + t, y - t, x + r, y, x + t, y + t, x, y + r, x - t, y + t, x - r, y, x - t, y - t, x, y - r)
    return P(d, fill, ink)

def star5(x, y, r, fill=GOLD, ink=2.5, rot_=0, inner=0.45):
    pts = []
    for i in range(10):
        a = math.radians(rot_ - 90 + i * 36)
        rr = r if i % 2 == 0 else r * inner
        pts.append("%.1f %.1f" % (x + rr * math.cos(a), y + rr * math.sin(a)))
    return P("M " + " L ".join(pts) + " Z", fill, ink)

def keyhole_d(x, y, s):
    """a keyhole: a round top and a flared slot below, centred on (x, y), s = overall height"""
    r = s * 0.27
    cy = y - s * 0.18
    return ("M %.1f %.1f A %.1f %.1f 0 1 1 %.1f %.1f L %.1f %.1f L %.1f %.1f Z" %
            (x - r * 0.55, cy + r * 0.8, r, r, x + r * 0.55, cy + r * 0.8, x + s * 0.2, y + s * 0.5, x - s * 0.2, y + s * 0.5))

def key(L=40, col=GOLD, ink=2.6, gem=SAPH):
    """an ornate golden key pointing down from its bow at (0, 0); L = full length"""
    rb = L * 0.2
    sw = max(2.6, L * 0.075)
    s = ""
    # the shaft and the bit with its notched teeth
    s += RC(-sw / 2, rb * 0.6, sw, L - rb * 0.6, col, 1, ink)
    bt = L * 0.68
    s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (
        sw / 2 - 0.5, bt, L * 0.26, bt, L * 0.26, bt + L * 0.1, L * 0.17, bt + L * 0.1, L * 0.17, bt + L * 0.18,
        L * 0.26, bt + L * 0.18, sw / 2 - 0.5, L - 0.5), col, ink)
    s += LN("M %.1f %.1f L %.1f %.1f" % (-sw * 0.1, rb, -sw * 0.1, L - 2), GOLD3, max(1.0, sw * 0.35), .8)
    # the bow: a trefoil ring of three lobes around a gem
    for a in (-90, 30, 150):
        ax, ay = math.cos(math.radians(a)) * rb * 0.55, math.sin(math.radians(a)) * rb * 0.55
        s += CI(ax, ay, rb * 0.62, col, ink)
    s += CI(0, 0, rb * 0.62, col, 0)
    s += CI(0, 0, rb * 0.42, gem, ink * 0.8) + CI(-rb * 0.14, -rb * 0.14, rb * 0.13, "#ffffff", 0)
    s += RC(-sw * 0.9, rb * 0.7, sw * 1.8, L * 0.06, GOLDD, 1, ink * 0.8)
    return s

# ---------------------------------------------------------------- crown (head space)
def crown_pts():
    left = [(50, 98), (52, 72), (40, 36), (72, 58), (88, 24), (108, 52), (128, 6)]
    right = [(256 - x, y) for x, y in reversed(left[:-1])]
    return left + right

def crown_d():
    return "M " + " L ".join("%d %d" % p for p in crown_pts()) + " Z"

TIPS = [(40, 36), (88, 24), (168, 24), (216, 36)]
BAND = "M 50 98 Q 128 82 206 98 L 204 74 Q 128 58 52 74 Z"
CAP = "M 60 80 Q 56 26 128 18 Q 200 26 196 80 Z"
GEM_C = (128, 46)
def gem_d(x, y, w=15, h=21):
    return "M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (
        x, y - h, x + w, y - h * 0.35, x + w * 0.7, y + h * 0.55, x, y + h, x - w * 0.7, y + h * 0.55, x - w, y - h * 0.35)

def crown():
    s = P(CAP, NAVY, 5)
    for x, y, r in ((86, 50, 2), (104, 34, 1.6), (150, 34, 1.6), (172, 52, 2), (118, 66, 1.4), (140, 66, 1.4), (76, 70, 1.4), (182, 70, 1.4)):
        s += CI(x, y, r, STARC, 0)
    cd = crown_d()
    s += P(cd, GOLD, 5)
    s += '<clipPath id="tvcrown"><path d="%s"/></clipPath>' % cd
    # the lower half of the points and the band a shade deeper, a bright edge along the left of each point
    s += '<g clip-path="url(#tvcrown)">%s</g>' % (
        P("M 30 100 L 30 80 Q 128 62 226 80 L 226 100 Z", GOLDD, 0)
        + "".join(LN("M %d %d L %d %d" % (x0, y0, x1, y1), GOLD3, 2.5, .8) for x0, y0, x1, y1 in
                  ((50, 66, 44, 42), (80, 50, 89, 32), (118, 40, 127, 14), (138, 40, 129, 14), (178, 50, 167, 32), (206, 66, 212, 42))))
    s += P(cd, "none", 5)
    s += P(BAND, GOLD, 4.5)
    s += LN("M 56 79 Q 128 63 200 79", GOLD3, 2.2, .85) + LN("M 54 93 Q 128 77 202 93", GOLDS, 2.2, .8)
    # a row of tiny sapphires and two engraved keyholes on the band
    for x in (66, 100, 156, 190):
        y = 86 - 12 * (1 - ((x - 128) / 78.0) ** 2) + 1
        s += GEM(x, y, 3.4, SAPH2)
    for sx in (-1, 1):
        x = 128 + sx * 44
        y = 84 - 12 * (1 - ((x - 128) / 78.0) ** 2) + 1
        s += P(keyhole_d(x, y, 12), NAVY, 2)
    # star finials on the points
    for x, y in TIPS:
        s += star4(x, y - 3, 8, GOLD3, 2.6)
    # the starlit gem on the centre spire, set in a gold collet with a little star inside
    gx, gy = GEM_C
    s += P(gem_d(gx, gy, 18, 25), GOLD2, 4)
    s += P(gem_d(gx, gy), NAVY2, 3.5)
    s += P("M %d %d L %d %d L %d %d Z" % (gx, gy - 21, gx + 15, gy - 7, gx, gy - 4), NAVY3, 0)
    s += P("M %d %d L %d %d L %d %d Z" % (gx, gy - 21, gx - 15, gy - 7, gx, gy - 4), SAPH, 0)
    s += P(gem_d(gx, gy), "none", 3.5)
    s += star4(gx, gy + 1, 8, STARC, 0, 0.22) + CI(gx - 6, gy - 10, 1.8, "#ffffff", 0) + CI(gx + 6, gy + 9, 1.2, "#ffffff", 0)
    return HEAD(s)

def crown_gold_mask():
    return HEAD(P(crown_d(), "#ffffff", 0) + P(BAND, "#ffffff", 0))

def crown_cap_mask():
    return HEAD('<mask id="tvcapm"><path d="%s" fill="#fff"/><path d="%s" fill="#000"/></mask>'
                '<path d="%s" fill="#fff" mask="url(#tvcapm)"/>' % (CAP, crown_d(), CAP))

def crown_glow():
    gx, gy = GEM_C
    s = blur(CI(gx, gy, 24, GLOWG, 0), 7) + blur(P(gem_d(gx, gy), SAPH2, 0), 3)
    s += blur("".join(CI(x, y - 3, 9, GLOWG, 0) for x, y in TIPS), 4)
    s += star4(gx, gy + 1, 7, "#ffffff", 0, 0.2) + "".join(star4(x, y - 3, 4, "#ffffff", 0, 0.22) for x, y in TIPS)
    return HEAD(s)

ORB = (128, 62, 112, 20)     # the ring of keys around the head: centre, radii (head space)
def crown_orbit(rnd, k, front):
    """six golden keys circling the crown (4 frames x 15 degrees = a sixth of a turn: loops). The keys behind
    the head are drawn on a layer behind the whole cat, the keys in front on the hat's layer."""
    cx, cy, rx, ry = ORB
    s = ""
    items = []
    for i in range(6):
        a = math.radians(k * 15 + i * 60)
        x, y = cx + rx * math.cos(a), cy + ry * math.sin(a)
        depth = math.sin(a)          # 1 = nearest
        if (depth >= 0) != front: continue
        items.append((depth, x, y, a))
    for depth, x, y, a in sorted(items):
        sc = 0.78 + 0.22 * depth
        tilt = -math.degrees(math.atan2(ry * math.cos(a), -rx * math.sin(a))) * 0.25 + 90
        s += blur(CI(x, y, 13 * sc, GLOWG, 0), 4)
        s += rot(x, y - 17 * sc, tilt - 90 + 8 * math.cos(a), key(36, GOLD, 2.4), sc)
    return HEAD(s)

# ---------------------------------------------------------------- pauldrons (body space, both sides)
def sh_dome():
    cx, cy = SH_C
    return "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 32, cy + 10, cx + 28, cy - 26, cx - 6, cy - 26,
        cx - 42, cy - 24, cx - 44, cy + 12, cx - 6, cy + 28, cx + 32, cy + 10)

CONST = [(-30, -6), (-20, -16), (-6, -14), (6, -4), (18, -12), (2, 10), (-14, 6)]   # a key-shaped constellation
CONST_LINKS = [(0, 1), (1, 2), (2, 3), (3, 4), (3, 5), (5, 6), (6, 0)]

def sh_rays():
    """three golden sunburst rays fanning up from the outer top of the pauldron"""
    cx, cy = SH_C
    s = ""
    for ang, L, w in ((-70, 40, 17), (-40, 48, 19), (-10, 36, 16)):
        a = math.radians(ang - 90)
        bx, by = cx - 12 + math.cos(a) * 10, cy - 12 + math.sin(a) * 10
        tx, ty = cx - 12 + math.cos(a) * L, cy - 12 + math.sin(a) * L
        nx, ny = -math.sin(a) * w / 2, math.cos(a) * w / 2
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (bx + nx, by + ny, tx, ty, bx - nx, by - ny), GOLD, 3.5)
        s += LN("M %.1f %.1f L %.1f %.1f" % (bx + nx * 0.4, by + ny * 0.4, tx - (tx - bx) * 0.15, ty - (ty - by) * 0.15), GOLD3, 1.8, .8)
    return s

def pauldron():
    cx, cy = SH_C
    s = sh_rays()
    # gold lames under the dome, a navy band between them
    for i, (dy, col) in enumerate(((10, GOLD),)):
        d = "M %d %d Q %d %d %d %d Q %d %d %d %d L %d %d Q %d %d %d %d Z" % (
            cx - 46, cy + 2 + dy - 14, cx - 50, cy + dy + 18, cx - 14, cy + dy + 22, cx + 14, cy + dy + 20, cx + 30, cy + dy - 2,
            cx + 28, cy + dy - 12, cx - 4, cy + dy + 6, cx - 46, cy + 2 + dy - 14)
        s += P(d, col, 4)
    dome = sh_dome()
    s += P(dome, NAVY, 5)
    s += '<clipPath id="tvpaul"><path d="%s"/></clipPath>' % dome
    s += '<g clip-path="url(#tvpaul)">%s</g>' % P("M %d %d Q %d %d %d %d L %d %d Z" % (cx - 46, cy - 18, cx - 8, cy - 32, cx + 34, cy - 22, cx + 34, cy - 44), NAVY2, 0)
    # the constellation in gold
    pts = [(cx + x, cy + y) for x, y in CONST]
    for a, b in CONST_LINKS:
        s += LN("M %.1f %.1f L %.1f %.1f" % (pts[a] + pts[b]), GOLD2, 1.6, .85)
    for i, (x, y) in enumerate(pts):
        s += star4(x, y, 4.5 if i in (1, 3, 5) else 3.2, GOLD3, 0, 0.28)
    s += P(dome, "none", 5)
    # a heavy gold rim along the top of the dome and the hem
    rim = "M %d %d Q %d %d %d %d Q %d %d %d %d" % (cx - 43, cy + 8, cx - 42, cy - 24, cx - 6, cy - 26, cx + 28, cy - 26, cx + 31, cy + 6)
    s += LN(rim, INK, 12) + LN(rim, GOLD, 7.5) + LN(rim, GOLD3, 2, .7)
    hem = "M %d %d Q %d %d %d %d" % (cx - 43, cy + 12, cx - 6, cy + 28, cx + 31, cy + 10)
    s += LN(hem, INK, 10) + LN(hem, GOLD, 6) + LN(hem, GOLDS, 1.6, .6)
    for t in (0.15, 0.5, 0.85):
        u = 1 - t
        x = u * u * (cx - 43) + 2 * u * t * (cx - 6) + t * t * (cx + 31)
        y = u * u * (cy + 12) + 2 * u * t * (cy + 28) + t * t * (cy + 10)
        s += CI(x, y, 2.4, GOLD3, 1.6)
    # a round star medallion with a sapphire on the outer side
    mx, my = cx - 30, cy + 2
    s += CI(mx, my, 10, GOLD, 3.5) + star5(mx, my, 8, GOLD2, 1.4) + GEM(mx, my, 3.6, SAPH)
    return BOTH(s)

def pauldron_mask():
    return BOTH(P(sh_dome(), "#ffffff", 0))

def pauldron_glow():
    cx, cy = SH_C
    pts = [(cx + x, cy + y) for x, y in CONST]
    lines = "".join(LN("M %.1f %.1f L %.1f %.1f" % (pts[a] + pts[b]), GLOWG, 4) for a, b in CONST_LINKS)
    s = blur(lines + "".join(CI(x, y, 5, GLOWG, 0) for x, y in pts), 3)
    s += "".join(LN("M %.1f %.1f L %.1f %.1f" % (pts[a] + pts[b]), GOLD3, 1.4) for a, b in CONST_LINKS)
    s += "".join(star4(x, y, 3.5, "#ffffff", 0, 0.25) for x, y in pts)
    s += blur(CI(cx - 30, cy + 2, 8, SAPH2, 0), 3)
    return BOTH(s)

def pauldron_gold_mask():
    cx, cy = SH_C
    rim = "M %d %d Q %d %d %d %d Q %d %d %d %d" % (cx - 43, cy + 8, cx - 42, cy - 24, cx - 6, cy - 26, cx + 28, cy - 26, cx + 31, cy + 6)
    s = sh_rays().replace(INK, "#fff").replace(GOLD3, "#fff").replace(GOLD, "#fff")
    return BOTH(s + LN(rim, "#ffffff", 10) + CI(cx - 30, cy + 2, 10, "#ffffff", 0))

# ---------------------------------------------------------------- robe (body space)
SIG = (128, 166)   # the keyhole sigil
PANEL = "M 108 124 Q 128 130 148 124 L 158 214 L 98 214 Z"

def chest():
    s = P(BODY_OUT, NAVY, 5)
    # deeper folds at the sides and scattered gold stars on the midnight cloth
    s += '<g clip-path="url(#chestclip)">%s</g>' % (P("M 56 214 Q 64 160 84 118 L 56 118 Z", "#10123a", 0) + P("M 200 214 Q 192 160 172 118 L 200 118 Z", "#10123a", 0))
    for sx in (-1, 1):
        for x, y, r in ((80, 140, 3.2), (90, 168, 2.4), (74, 188, 3.6), (94, 200, 2.2), (86, 128, 2)):
            X = 128 + sx * (128 - x)
            s += star4(X, y, r, GOLD2, 0, 0.28) if r > 2.5 else CI(X, y, r * 0.6, STARC, 0)
    # the gold-embroidered front panel
    s += P(PANEL, NAVY2, 4)
    for sx in (-1, 1):
        d = "M %d 126 L %d 214" % (128 + sx * 20, 128 + sx * 30)
        s += LN(d, INK, 9) + LN(d, GOLD, 5) + LN(d, GOLD3, 1.4, .7)
        for t in (0.12, 0.88):
            s += CI(128 + sx * (20 + 10 * t), 126 + 88 * t, 2.2, GOLD3, 1.4)
    # the keyhole sigil: a gold ring with eight star points, a midnight disc and a glowing keyhole
    x, y = SIG
    for i in range(8):
        a = math.radians(i * 45 - 90)
        L = 30 if i % 2 == 0 else 24
        tx, ty = x + math.cos(a) * L, y + math.sin(a) * L
        nx, ny = -math.sin(a) * 6, math.cos(a) * 6
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x + math.cos(a) * 16 + nx, y + math.sin(a) * 16 + ny, tx, ty,
                                                       x + math.cos(a) * 16 - nx, y + math.sin(a) * 16 - ny), GOLD if i % 2 == 0 else GOLDD, 2.6)
    s += CI(x, y, 19, GOLD, 4) + CI(x, y, 13.5, NAVY, 3)
    s += '<circle cx="%d" cy="%d" r="16.5" fill="none" stroke="%s" stroke-width="1.4" stroke-dasharray="2 3.2"/>' % (x, y, GOLDS)
    s += P(keyhole_d(x, y, 18), GOLD2, 2.4)
    # a high gold mantle collar
    s += P("M 92 118 Q 110 134 128 137 Q 146 134 164 118 L 172 122 Q 152 146 128 149 Q 104 146 84 122 Z", GOLD, 4)
    s += LN("M 96 124 Q 112 138 128 141 Q 144 138 160 124", GOLD3, 1.8, .8)
    s += star4(128, 143, 5, STARC, 2)
    # a gold sash with a key-bow buckle
    s += RC(60, 198, 136, 14, GOLD, 4, 4) + LN("M 64 203 L 192 203", GOLD3, 1.6, .7) + LN("M 64 208 L 192 208", GOLDS, 1.4, .6)
    s += rot(128, 205, -90, key(30, GOLD2, 2.6), 1.0)
    return s

def chest_cloth():
    return '<mask id="tvrobem"><path d="%s" fill="#fff"/><path d="%s" fill="#000"/><circle cx="%d" cy="%d" r="31" fill="#000"/>' \
           '<path d="M 84 116 L 172 116 L 172 150 L 84 150 Z" fill="#000"/><rect x="56" y="196" width="144" height="20" fill="#000"/></mask>' \
           '<path d="%s" fill="#fff" mask="url(#tvrobem)"/>' % (BODY_OUT, PANEL, SIG[0], SIG[1], BODY_OUT)

def chest_gold():
    x, y = SIG
    s = CI(x, y, 19, "#ffffff", 0) + RC(60, 198, 136, 14, "#ffffff", 4, 0)
    s += P("M 92 118 Q 110 134 128 137 Q 146 134 164 118 L 172 122 Q 152 146 128 149 Q 104 146 84 122 Z", "#ffffff", 0)
    for sx in (-1, 1):
        s += LN("M %d 126 L %d 214" % (128 + sx * 20, 128 + sx * 30), "#ffffff", 6)
    return s

def chest_glow():
    x, y = SIG
    s = blur(CI(x, y, 26, GLOWG, 0), 7) + blur(P(keyhole_d(x, y, 20), "#fff2b0", 0), 2.5)
    s += P(keyhole_d(x, y, 13), "#ffffff", 0)
    return s

# ---------------------------------------------------------------- starfield cape (side drapes)
def edge_d(side, inset=4):
    pts = qpts(*side, n=10)
    return "M " + " L ".join("%.1f %.1f" % (x + (inset if x < 128 else -inset), y) for x, y in pts)

def cape():
    s = "".join(P(p, NAVY, 5) for p in DRAPE_OUT) + "".join(P(p, "#0e1035", 3) for p in DRAPE_IN)
    s += '<clipPath id="tvdrape"><path d="%s"/><path d="%s"/></clipPath>' % DRAPE_OUT
    stars = ""
    rnd = random.Random(77)
    for i in range(26):
        x = rnd.uniform(30, 96); y = rnd.uniform(118, 210)
        for X in (x, 256 - x):
            stars += CI(X, y, rnd.choice((0.9, 1.2, 1.6)), STARC, 0)
    for x, y, r in ((50, 160, 5), (44, 188, 4), (66, 136, 3.5)):
        stars += star4(x, y, r, GOLD3, 0, 0.26) + star4(256 - x, y + 6, r, GOLD3, 0, 0.26)
    s += '<g clip-path="url(#tvdrape)">%s</g>' % stars
    for p in DRAPE_OUT: s += P(p, "none", 5)
    # a broad gold border along the outer edges and the hems, studded with gold stars
    for side in DRAPE_EDGE:
        d = edge_d(side)
        s += LN(d, INK, 11) + LN(d, GOLD, 6.5) + LN(d, GOLD3, 1.6, .7)
        for i, (x, y) in enumerate(qpts(*side, n=5)[1:]):
            out = -1 if x < 128 else 1
            s += star5(x - out * 3, y, 5.5 if i % 2 == 0 else 4.2, GOLD2, 2)
    for sx in (-1, 1):
        hem = "M %d 204 Q %d 214 %d 210" % (128 + sx * 96, 128 + sx * 86, 128 + sx * 66)
        s += LN(hem, INK, 9) + LN(hem, GOLD, 5)
    # gold star clasps at the shoulders and little hanging keys at the hems
    for sx in (-1, 1):
        x = 128 + sx * 52
        s += star5(x, 113, 9, GOLD, 3) + GEM(x, 113, 3.2, SAPH)
        hx = 128 + sx * 88
        s += LN("M %d 208 L %d 216" % (hx, hx), GOLDS, 2.5) + star5(hx, 224, 10, GOLD, 3) + GEM(hx, 224, 3, SAPH2)
    return s

def cape_mask():
    return "".join(P(p, "#ffffff", 0) for p in DRAPE_OUT)

def cape_glow():
    s = ""
    for side in DRAPE_EDGE:
        d = edge_d(side)
        s += blur(LN(d, GLOWG, 9), 4) + LN(d, GOLD3, 1.6)
    for sx in (-1, 1):
        s += blur(CI(128 + sx * 52, 113, 10, GLOWG, 0), 4)
    return s

# ---------------------------------------------------------------- the great vault key (right paw)
SH_TOP = -150
BIT = "M 5 -154 L 26 -154 Q 32 -154 32 -148 L 32 -142 L 38 -142 L 38 -134 L 32 -134 L 32 -128 L 40 -128 L 40 -118 L 32 -118 L 32 -112 L 36 -112 L 36 -106 Q 36 -102 32 -102 L 5 -102 Z"
BOW_C = (0, 17)

def bow_lobes(col, ink, grow=0):
    cx, cy = BOW_C
    s = ""
    for a in (90, 210, 330):
        ax, ay = cx + math.cos(math.radians(a)) * 8, cy + math.sin(math.radians(a)) * 8
        s += CI(ax, ay, 9.5 + grow, col, ink)
    return s

def vault_key():
    cx, cy = BOW_C
    s = ""
    # the bow below the paw: a trefoil ring with the starlit gem
    s += bow_lobes(GOLD, 4) + CI(cx, cy, 11, GOLD, 0)
    s += CI(cx, cy, 7.5, NAVY2, 3) + star4(cx, cy, 5, STARC, 0, 0.24) + CI(cx - 3, cy - 3, 1.3, "#ffffff", 0)
    for a in (90, 210, 330):
        ax, ay = cx + math.cos(math.radians(a)) * 12, cy + math.sin(math.radians(a)) * 12
        s += CI(ax, ay, 2.2, SAPH2, 1.4)
    # the shaft with gold collars and a little guard above the paw
    s += RC(-6.5, SH_TOP, 13, -SH_TOP + 8, GOLD, 4, 4.5)
    s += LN("M -2.5 %d L -2.5 10" % (SH_TOP + 6), GOLD3, 2.4, .85) + LN("M 3.5 %d L 3.5 10" % (SH_TOP + 6), GOLDS, 1.6, .6)
    for y0 in (-96, -58):
        s += RC(-9.5, y0, 19, 9, GOLD2, 3, 3.5) + GEM(0, y0 + 4.5, 2.6, SAPH)
    s += P("M -24 -22 Q -12 -30 0 -28 Q 12 -30 24 -22 Q 14 -14 0 -16 Q -14 -14 -24 -22 Z", GOLD, 4)
    s += GEM(0, -22, 4, SAPH)
    # the great bit with a keyhole cut through it
    s += P(BIT, GOLD, 4.5)
    s += LN("M 9 -150 L 27 -150", GOLD3, 1.8, .8) + LN("M 9 -106 L 30 -106", GOLDS, 1.6, .6)
    s += P(keyhole_d(18, -127, 14), NAVY, 2)
    # the crowned tip with a star finial
    s += P("M -11 %d L -14 %d L -6 %d L 0 %d L 6 %d L 14 %d L 11 %d Z" % (SH_TOP + 2, SH_TOP - 14, SH_TOP - 8, SH_TOP - 18, SH_TOP - 8, SH_TOP - 14, SH_TOP + 2), GOLD, 4)
    s += star4(0, SH_TOP - 32, 12, GOLD3, 3.2)
    return RHAND(s)

def key_mask():
    s = RC(-6.5, SH_TOP, 13, -SH_TOP + 8, "#ffffff", 4, 0) + P(BIT, "#ffffff", 0) + bow_lobes("#ffffff", 0)
    s += P("M -24 -22 Q -12 -30 0 -28 Q 12 -30 24 -22 Q 14 -14 0 -16 Q -14 -14 -24 -22 Z", "#ffffff", 0)
    return RHAND(s)

def key_glow():
    cx, cy = BOW_C
    s = blur(CI(0, SH_TOP - 32, 18, GLOWG, 0), 6) + star4(0, SH_TOP - 32, 7, "#ffffff", 0, 0.2)
    s += blur(CI(cx, cy, 9, SAPH2, 0), 4) + star4(cx, cy, 3.5, "#ffffff", 0, 0.22)
    s += blur(P(keyhole_d(18, -127, 14), GLOWG, 0), 2.5) + P(keyhole_d(18, -127, 9), "#fff4c0", 0)
    return RHAND(s)

def key_rays(rnd, k):
    """eight light rays wheeling slowly behind the star at the tip (4 frames x 11.25 degrees: loops)"""
    x0, y0 = 0, SH_TOP - 32
    s = ""
    for i in range(8):
        a = math.radians(k * 11.25 + i * 45)
        L = 34 if i % 2 == 0 else 24
        ca, sa = math.cos(a), math.sin(a)
        tip = (x0 + ca * L, y0 + sa * L)
        l = (x0 + ca * 10 - sa * 3.5, y0 + sa * 10 + ca * 3.5)
        r = (x0 + ca * 10 + sa * 3.5, y0 + sa * 10 - ca * 3.5)
        s += '<path d="M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" fill="%s" opacity=".85"/>' % (l[0], l[1], tip[0], tip[1], r[0], r[1], GLOWG)
    return RHAND(blur(s, 2))

# ---------------------------------------------------------------- aura: orbiting keys and coins, drifting stars, golden glow
RING_K = (128, 150, 124, 24)    # keys: centre, radii (body space)
RING_C = (128, 206, 108, 14)    # coins, lower and the other way round

def coin(x, y, r, spin):
    """a gold vault coin stamped with a star; spin squashes it as it turns"""
    w = max(0.3, abs(math.cos(spin)))
    s = EL(0, 0, r, r, GOLD, 2.4) + EL(0, 0, r * 0.7, r * 0.7, "none", 0)
    s += '<circle cx="0" cy="0" r="%.1f" fill="none" stroke="%s" stroke-width="1.3"/>' % (r * 0.72, GOLDS)
    s += star5(0, 0, r * 0.45, GOLD2, 1.1)
    s += '<path d="M %.1f %.1f A %.1f %.1f 0 0 1 %.1f %.1f" fill="none" stroke="#fff" stroke-width="1.4" opacity=".7"/>' % (-r * 0.6, -r * 0.3, r * 0.7, r * 0.7, -r * 0.1, -r * 0.68)
    return '<g transform="translate(%.1f %.1f) scale(%.3f 1)">%s</g>' % (x, y, w, s)

def aura_ring(k, front):
    s = ""
    items = []
    cx, cy, rx, ry = RING_K
    for i in range(6):
        a = math.radians(k * 15 + i * 60)
        x, y, d = cx + rx * math.cos(a), cy + ry * math.sin(a), math.sin(a)
        if (d >= 0) == front: items.append((d, "k", x, y, a, i))
    cx2, cy2, rx2, ry2 = RING_C
    for i in range(8):
        a = math.radians(-k * 11.25 + i * 45 + 20)
        x, y, d = cx2 + rx2 * math.cos(a), cy2 + ry2 * math.sin(a), math.sin(a)
        if (d >= 0) == front: items.append((d, "c", x, y, a, i))
    for d, kind, x, y, a, i in sorted(items):
        sc = 0.7 + 0.3 * d
        if kind == "k":
            s += blur(CI(x, y, 15 * sc, GLOWG, 0), 4)
            s += rot(x, y - 16 * sc, 18 * math.cos(a) + (i % 2) * 10 - 5, key(34, GOLD, 2.5), sc)
        else:
            s += blur(CI(x, y, 12 * sc, GLOWG, 0), 3)
            s += coin(x, y, 10 * sc, a * 2 + i)
    return s

def aura_back(rnd, k): return aura_ring(k, False)
def aura_front(rnd, k): return aura_ring(k, True)

def coin_sprite():
    return sprite(coin(0, 0, 12, 0))

GLINT = {"kind": "glint", "sprite": "a_spark", "blend": "ADD", "color": GOLDC, "at": "front"}

def A(part): return "thvault_" + part

SET = {
    "key": "thvault", "name": "Vaultkeeper", "zone": None, "lua": "Vaultkeeper", "file": "vaultkeeper", "chest": 5,
    "about": "Vaultkeeper set: a Legendary chest set, the keeper of the cosmos' greatest vault in gold and midnight, orbiting keys, stars and coins.",
    "preview_fur": "fur_snow",
    "pieces": [
        {"id": "set_thvault_head", "slot": "head", "kind": "head", "art": A("head"), "name": "Crown of the Endless Vault", "rarity": 5,
         "icon": "INV_Crown_02", "word": "crown",
         "svg": crown(), "layers": dict(fl1=crown_orbit(None, 0, True), fl2=crown_orbit(None, 1, True), fl3=crown_orbit(None, 2, True), fl4=crown_orbit(None, 3, True),
                                        bk1=crown_orbit(None, 0, False), bk2=crown_orbit(None, 1, False), bk3=crown_orbit(None, 2, False), bk4=crown_orbit(None, 3, False),
                                        gold=crown_gold_mask(), cap=crown_cap_mask(), glow=crown_glow()),
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("head"), "gold"), "scale": 80, "vx": 46, "vy": 6, "color": [1.0, 0.95, 0.7], "blend": "ADD", "alpha": 0.6},
             {"kind": "scroll", "sprite": "a_stars", "mask": K(A("head"), "cap"), "scale": 90, "vx": 8, "vy": -6, "color": STARRGB, "blend": "ADD"},
             {"kind": "pulse", "key": K(A("head"), "glow"), "a": [0.35, 1.0], "speed": 2.2, "blend": "ADD"},
             {"kind": "flip", "keys": [K(A("head"), "bk%d" % i) for i in range(1, 5)], "fps": 6, "at": "behind"},
             {"kind": "flip", "keys": [K(A("head"), "fl%d" % i) for i in range(1, 5)], "fps": 6},
             dict(GLINT, n=3, spots=[box(hc(40, 0), hc(216, 60)), box(hc(110, 20), hc(146, 70))], size=[14, 24], gap=[0.3, 1.0]),
         ]},
        {"id": "set_thvault_shoulders", "slot": "shoulder", "kind": "shoulder", "art": A("shoulders"), "name": "Starbound Vault Pauldrons", "rarity": 5,
         "icon": "INV_Shoulder_29", "word": "shoulders",
         "svg": pauldron(), "layers": {"mask": pauldron_mask(), "glow": pauldron_glow(), "gold": pauldron_gold_mask()},
         "anim": [
             {"kind": "scroll", "sprite": "a_stars", "mask": K(A("shoulders"), "mask"), "scale": 100, "vx": 6, "vy": -10, "color": STARRGB, "blend": "ADD"},
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("shoulders"), "gold"), "scale": 70, "vx": 40, "vy": -20, "color": [1.0, 0.95, 0.7], "blend": "ADD", "alpha": 0.5},
             {"kind": "pulse", "key": K(A("shoulders"), "glow"), "a": [0.25, 1.0], "speed": 1.6, "blend": "ADD"},
             dict(GLINT, n=3, spots="pieceSides", size=[14, 22], gap=[0.4, 1.2]),
         ]},
        {"id": "set_thvault_chest", "slot": "chest", "kind": "chest", "art": A("chest"), "name": "Keyhole Robe of the Starlit Vault", "rarity": 5,
         "icon": "INV_Chest_Cloth_47", "word": "robe",
         "svg": chest(), "layers": {"cloth": chest_cloth(), "gold": chest_gold(), "glow": chest_glow()},
         "anim": [
             {"kind": "scroll", "sprite": "a_stars", "mask": K(A("chest"), "cloth"), "scale": 110, "vx": 4, "vy": -12, "color": STARRGB, "blend": "ADD"},
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("chest"), "gold"), "scale": 90, "vx": 40, "vy": 12, "color": [1.0, 0.95, 0.7], "blend": "ADD", "alpha": 0.5},
             {"kind": "pulse", "key": K(A("chest"), "glow"), "a": [0.35, 1.0], "speed": 2.0, "blend": "ADD"},
             {"kind": "particles", "sprite": "a_glow", "n": 4, "box": box(bc(118, 158), bc(138, 172)), "vx": [-12, 12], "vy": [-34, -18], "life": [0.9, 1.5],
              "size": [8, 13], "color": GOLDC, "blend": "ADD", "at": "front"},
             dict(GLINT, n=2, spots=[box(bc(98, 136), bc(158, 196))], size=[12, 20], gap=[0.5, 1.3]),
         ]},
        {"id": "set_thvault_cape", "slot": "back", "kind": "back", "art": A("cape"), "name": "Starfield Mantle of the Keeper", "rarity": 5,
         "icon": "INV_Misc_Cape_13", "word": "cape",
         "svg": cape(), "layers": {"mask": cape_mask(), "glow": cape_glow()},
         "anim": [
             {"kind": "scroll", "sprite": "a_stars", "mask": K(A("cape"), "mask"), "scale": 110, "vx": 5, "vy": 14, "color": STARRGB, "blend": "ADD"},
             {"kind": "scroll", "sprite": "a_nebula", "mask": K(A("cape"), "mask"), "scale": 200, "vx": -6, "vy": 5, "color": [0.75, 0.55, 1.0], "blend": "ADD", "alpha": 0.4},
             {"kind": "pulse", "key": K(A("cape"), "glow"), "a": [0.2, 0.85], "speed": 1.5, "blend": "ADD"},
             dict(GLINT, n=2, spots=[box(bc(32, 130), bc(80, 206)), box(bc(176, 130), bc(224, 206))], size=[12, 20], gap=[0.5, 1.4]),
             {"kind": "particles", "sprite": "t_star", "n": 4, "box": [40, 300, 470, 420], "vx": [-6, 6], "vy": [18, 34], "life": [1.6, 2.4],
              "size": [8, 12], "spin": [-1.5, 1.5], "color": [1.0, 0.9, 0.55], "at": "behind"},
         ]},
        {"id": "set_thvault_weapon", "slot": "main", "kind": "weapon", "art": A("weapon"), "name": "The Key to Everything", "rarity": 5,
         "icon": "INV_Misc_Key_03", "word": "key",
         "svg": vault_key(), "layers": dict(frames(4, key_rays), mask=key_mask(), glow=key_glow()),
         "anim": [
             {"kind": "flip", "keys": [K(A("weapon"), "fl%d" % i) for i in range(1, 5)], "fps": 6},
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("weapon"), "mask"), "scale": 80, "vx": 24, "vy": -60, "color": [1.0, 0.95, 0.7], "blend": "ADD", "alpha": 0.8},
             {"kind": "pulse", "key": K(A("weapon"), "glow"), "a": [0.35, 1.0], "speed": 2.4, "blend": "ADD"},
             {"kind": "particles", "sprite": "t_sparkle", "n": 4, "box": box(rc(-24, SH_TOP - 50), rc(36, SH_TOP + 40)), "vx": [-10, 10], "vy": [-24, -8],
              "life": [0.9, 1.5], "size": [8, 13], "color": [1.0, 0.92, 0.6], "at": "front"},
             dict(GLINT, n=2, spots=[box(rc(-16, SH_TOP - 48), rc(16, SH_TOP - 16)), box(rc(4, -154), rc(40, -102))], size=[16, 26], gap=[0.4, 1.1]),
         ]},
        {"id": "set_thvault_aura", "slot": "effect", "kind": "effect", "art": A("aura"), "name": "Orbit of the Infinite Hoard", "rarity": 5,
         "icon": "Spell_Holy_HolyNova", "word": "aura", "glow": (1.0, 0.78, 0.3),
         "fx": {"layer": "back", "anim": "pulse"},
         "layers": dict(bk1=aura_back(None, 0), bk2=aura_back(None, 1), bk3=aura_back(None, 2), bk4=aura_back(None, 3),
                        fl1=aura_front(None, 0), fl2=aura_front(None, 1), fl3=aura_front(None, 2), fl4=aura_front(None, 3), coin=coin_sprite()),
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [1.0, 0.74, 0.25], "a": [0.18, 0.42], "speed": 1.2, "blend": "ADD", "at": "behind"},
             {"kind": "flip", "keys": [K(A("aura"), "bk%d" % i) for i in range(1, 5)], "fps": 4, "at": "behind"},
             {"kind": "flip", "keys": [K(A("aura"), "fl%d" % i) for i in range(1, 5)], "fps": 4, "at": "front"},
             {"kind": "particles", "sprite": "k_thvault_aura_coin", "n": 5, "box": [40, 380, 472, 440], "vx": [-10, 10], "vy": [-60, -36], "life": [1.6, 2.4],
              "size": [12, 18], "spin": [-2.5, 2.5], "at": "behind"},
             {"kind": "particles", "sprite": "t_star", "n": 6, "box": [20, 20, 492, 300], "vx": [-8, 8], "vy": [10, 26], "life": [2.0, 3.0],
              "size": [9, 15], "spin": [-1.2, 1.2], "sway": 8, "color": [1.0, 0.9, 0.55], "at": "front"},
             dict(GLINT, n=5, spots=[[30, 40, 482, 470]], size=[14, 26], gap=[0.2, 0.7]),
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
