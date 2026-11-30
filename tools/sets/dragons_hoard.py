"""Dragon's Hoard set (1.7.12): an Epic (purple) chest set. Treasure carried off from a dragon's lair: a gold crown
shaped like a dragon skull with ruby eyes and a ring of jewelled crown spikes, gold scale pauldrons gripped by
dragon talons and fringed with coins, a dragon-belly chestplate with gold coins and gems stuck in it around a great
ruby, a cape of purple dragon wings on gold bones lined with gold, a jewelled dragon scepter holding a ruby orb and
an aura of gold coins and gems raining down onto a glittering heap under shimmering gold light. No zone, bosses or
recipes: chests of Epic quality drop its pieces.
  python3 tools/sets/dragons_hoard.py            -> Art/v/k_thhoard_*.tga, Art/thhoard_*.tga, Sets/DragonsHoard.lua
  python3 tools/set_preview.py tools/sets/dragons_hoard.py <out>   -> animated preview
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

RARITY = 4

# palette: hoard gold, dragon-skull ivory gold, rubies, epic purple wing membrane and velvet, other gems
GOLD, GOLD2, GOLD3, GOLDD, GOLDDD = "#f2b928", "#ffd95a", "#fff2b0", "#c4861a", "#8a5410"
RUBY, RUBY2, RUBYD = "#e0203c", "#ff6a7e", "#8a0e22"
PURP, PURP2, PURPD, PURPDD = "#7a3cc8", "#a874f0", "#4e2290", "#2e1258"
EMER, SAPH, AMET = "#22c46a", "#3a86ff", "#c070ff"
TALON, TALON2 = "#3a2a3e", "#6a5470"
FANG = "#fff4d0"
GOLDC = [1.0, 0.85, 0.35]
RUBYC = [1.0, 0.35, 0.4]

def A(part): return "thhoard_" + part

WIDEBLUR = ('<defs><filter id="dhblur%d" filterUnits="userSpaceOnUse" x="-400" y="-400" width="1100" height="1100">'
            '<feGaussianBlur stdDeviation="%s"/></filter></defs>')
_bl = [0]
def blur(s, sd=5):
    _bl[0] += 1
    return WIDEBLUR % (_bl[0], sd) + '<g filter="url(#dhblur%d)">%s</g>' % (_bl[0], s)

def sprite(inner, S=32):
    """a small particle sprite: the drawing centred in an exact S x S box (faint corner dots fix the crop)"""
    dots = ('<rect x="2" y="2" width="1" height="1" fill="#fff" opacity=".03"/>'
            '<rect x="%d" y="%d" width="1" height="1" fill="#fff" opacity=".03"/>' % (1 + S, 1 + S))
    return '<g transform="translate(%.1f %.1f)">%s</g>%s' % (2 + S / 2.0, 2 + S / 2.0, inner, dots)

def rot(x, y, ang, s, sc=1.0):
    return '<g transform="translate(%.1f %.1f) rotate(%.1f) scale(%.3f)">%s</g>' % (x, y, ang, sc, s)

def frames(n, fn, name="fl"): return {"%s%d" % (name, k + 1): fn(k) for k in range(n)}

def clip(cid, *paths):
    return '<clipPath id="%s">%s</clipPath>' % (cid, "".join('<path d="%s"/>' % p for p in paths))

def H(x, y): return 2 * (128 + 0.8 * (x - 128)), 2 * (32 + 0.8 * (y - 28))   # head space -> 512 canvas
def B(x, y): return 2 * x, 2 * (y + 16)                                       # body space -> 512 canvas
def box(c, w, h=None): return [round(c[0] - w), round(c[1] - (w if h is None else h)), round(c[0] + w), round(c[1] + (w if h is None else h))]

def cutgem(x, y, r, col, shape="round", ink=2.4, ang=0):
    """a faceted jewel: round brilliant, oval, square or marquise, with a bright table and a highlight"""
    hi = light(col, 0.55)
    if shape == "square":
        s = RC(-r, -r, 2 * r, 2 * r, col, r * 0.3, ink) + RC(-r * 0.5, -r * 0.5, r, r, hi, r * 0.15, 0)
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

def coin(x, y, r, tilt=1.0, ang=0, ink=2.2, col=GOLD):
    """a gold coin (tilt < 1 squashes it into an ellipse seen at an angle) with a rim and a stamped crown"""
    s = EL(0, 0, r, r * tilt, col, ink) + EL(0, 0, r * 0.7, r * 0.7 * tilt, "none", 0)
    s += '<ellipse cx="0" cy="0" rx="%.1f" ry="%.1f" fill="none" stroke="%s" stroke-width="1.2"/>' % (r * 0.72, r * 0.72 * tilt, GOLDD)
    if tilt > 0.55:
        s += P("M %.1f %.1f L %.1f %.1f L 0 %.1f L %.1f %.1f L %.1f %.1f Z" % (-r * 0.34, r * 0.22 * tilt, -r * 0.36, -r * 0.22 * tilt, -r * 0.02 * tilt,
                                                                       r * 0.36, -r * 0.22 * tilt, r * 0.34, r * 0.22 * tilt), GOLDD, 0)
    s += '<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="#fff" opacity=".75"/>' % (-r * 0.42, -r * 0.42 * tilt, r * 0.2, r * 0.13 * tilt)
    return rot(x, y, ang, s)

def scales(x0, y0, x1, y1, r, col=GOLD, hi=GOLD2, edge=GOLDD, seed=1):
    """overlapping dragon scales pointing down, upper rows over lower ones"""
    s = ""
    rows = []
    y, row = y0, 0
    while y <= y1:
        off = r if row % 2 else 0
        x = x0 - off
        line = ""
        while x <= x1 + r:
            d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x - r, y, x - r, y + r * 1.25, x, y + r * 1.5, x + r, y + r * 1.25, x + r, y)
            line += '<path d="%s" fill="%s" stroke="%s" stroke-width="1.6"/>' % (d, col, edge)
            line += '<path d="M %.1f %.1f Q %.1f %.1f %.1f %.1f" fill="none" stroke="%s" stroke-width="1.6" stroke-linecap="round"/>' % (x - r * 0.55, y + r * 0.35, x - r * 0.5, y + r * 0.9, x - r * 0.1, y + r * 1.15, hi)
            x += 2 * r
        rows.append(line)
        y += r * 1.05; row += 1
    return "".join(reversed(rows))

def talon(x0, y0, x1, y1, bend, w, col=TALON, ink=3):
    """a curved dragon talon from a base (x0, y0) to a sharp tip (x1, y1), bending to one side"""
    mx, my = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    cx, cy = mx + nx * bend, my + ny * bend
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x0 - nx * w, y0 - ny * w, cx - nx * w * 0.5, cy - ny * w * 0.5, x1, y1,
                                                                     cx + nx * w * 0.5, cy + ny * w * 0.5, x0 + nx * w, y0 + ny * w)
    s = P(d, col, ink)
    s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x0 - nx * w * 0.35, y0 - ny * w * 0.35, cx - nx * w * 0.2, cy - ny * w * 0.2, x1 - dx * 0.12, y1 - dy * 0.12), TALON2, 1.8, .9)
    return s

# ---------------------------------------------------------------- crown: a gold dragon skull with ruby eyes (head space)
DOME = "M 42 98 C 34 54 72 22 128 20 C 184 22 222 54 214 98 Z"
EYES = [(86, 60), (170, 60)]
SPIKES = [(66, 40, -32, 22), (94, 26, -15, 26), (128, 20, 0, 30), (162, 26, 15, 26), (190, 40, 32, 22)]
FANGS = [(70, 9, 3.6), (88, 13, 4.2), (106, 22, 5.6), (150, 22, 5.6), (168, 13, 4.2), (186, 9, 3.6)]
BAND = "M 38 96 Q 128 80 218 96"

def band_y(x): return 96 - 16 * (1 - ((x - 128) / 90.0) ** 2) + 2

def fang(x, y, L, w, col=FANG, ink=2.4):
    s = P("M %.1f 0 Q %.1f %.1f 0 %.1f Q %.1f %.1f %.1f 0 Z" % (-w, -w * 0.8, L * 0.6, L, w * 0.8, L * 0.6, w), col, ink)
    s += LN("M %.1f 2 Q %.1f %.1f %.1f %.1f" % (-w * 0.45, -w * 0.4, L * 0.45, -w * 0.05, L * 0.8), "#ffffff", 1.2, .7)
    return rot(x, y, 0, s)

def spike(x, y, ang, L=40):
    """a crown point shaped like a dragon frill spike, a ruby on its tip"""
    s = P("M -11 6 Q -8 %.1f 0 %.1f Q 8 %.1f 11 6 Z" % (-L * 0.5, -L, -L * 0.5), GOLD, 3.5)
    s += P("M -3 2 Q -3 %.1f 0 %.1f Q -1 %.1f -6 2 Z" % (-L * 0.45, -L * 0.88, -L * 0.4), GOLD2, 0)
    s += cutgem(0, -L - 2, 6 if L >= 30 else 5, RUBY if ang == 0 else (AMET if abs(ang) > 20 else RUBY))
    return rot(x, y, ang, s)

def horn():
    """a long dragon horn from the left temple sweeping out and curling up, ivory banded with gold rings"""
    d = "M 58 74 C 30 70 8 58 2 30 C 0 16 6 4 14 -4 C 12 14 18 34 34 42 C 46 48 60 48 72 46 Z"
    s = P(d, FANG, 4)
    s += P("M 54 66 C 30 62 12 50 8 30 C 8 22 10 14 12 8 C 12 30 26 44 46 50 Z", "#e8d6a6", 0)
    for (x0, y0, x1, y1) in ((46, 72, 50, 47), (22, 64, 32, 42), (6, 42, 18, 34)):
        s += LN("M %d %d L %d %d" % (x0, y0, x1, y1), INK, 8) + LN("M %d %d L %d %d" % (x0, y0, x1, y1), GOLD, 4.5)
    return s + P(d, "none", 4)

def frill():
    """the gold cheek frill hanging down beside the face, like a dragon's jaw fin"""
    d = "M 44 92 Q 26 112 30 146 L 38 132 L 42 150 L 52 128 Q 50 110 60 98 Z"
    return P(d, GOLD, 4) + LN("M 40 100 Q 32 118 34 136", GOLD3, 2, .7) + cutgem(46, 112, 4.5, RUBY)

def helm():
    s = horn() + mirror(horn(), 128)
    s += frill() + mirror(frill(), 128)
    for x, y, a, L in SPIKES:
        s += spike(x, y + 8, a, L)
    s += P(DOME, GOLD, 5)
    s += clip("dhdome", DOME)
    s += '<g clip-path="url(#dhdome)">%s</g>' % (P("M 30 98 C 34 60 52 34 80 20 C 62 50 60 76 66 98 Z", GOLDD, 0)
                                                 + P("M 226 98 C 222 60 204 34 176 20 C 194 50 196 76 190 98 Z", GOLDD, 0)
                                                 + P("M 96 22 C 112 14 144 14 160 22 C 144 20 112 20 96 26 Z", GOLD3, 0))
    s += P(DOME, "none", 5)
    # angry eye sockets under heavy brows, rubies for eyes
    for sx in (-1, 1):
        ex, ey = EYES[0 if sx < 0 else 1]
        sock = "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (128 + sx * 72, 50, 128 + sx * 52, 44, 128 + sx * 22, 58,
                                                                       128 + sx * 30, 74, 128 + sx * 48, 74, 128 + sx * 68, 70, 128 + sx * 72, 50)
        s += P(sock, "#2a0c1a", 4)
        s += cutgem(ex + sx * 1, ey + 3, 7.5, RUBY, "oval", 2, ang=sx * 25)
        brow = "M %d %d Q %d %d %d %d L %d %d Q %d %d %d %d Z" % (128 + sx * 82, 50, 128 + sx * 54, 28, 128 + sx * 16, 52,
                                                                 128 + sx * 20, 60, 128 + sx * 52, 40, 128 + sx * 76, 58)
        s += P(brow, GOLD2, 4)
    # the snout ridge down the middle with nostrils, a big ruby on the forehead
    s += P("M 112 90 Q 108 58 128 40 Q 148 58 144 90 Z", GOLD2, 4)
    s += LN("M 128 46 L 128 70", GOLDD, 2)
    s += EL(120, 82, 4.5, 3, "#2a0c1a", 0, rot=-30) + EL(136, 82, 4.5, 3, "#2a0c1a", 0, rot=30)
    s += cutgem(128, 36, 8, RUBY, "marquise", 3)
    # the upper jaw: a gold crown band set with gems, fangs hanging over the brow
    s += LN(BAND, INK, 16) + LN(BAND, GOLDD, 11) + LN("M 44 93 Q 128 79 212 93", GOLD2, 3, .9)
    for x, L, w in FANGS:
        s += fang(x, band_y(x) + 3, L, w)
    for i, x in enumerate((56, 78, 178, 200)):
        s += cutgem(x, band_y(x) - 1, 4.2, (SAPH, EMER, EMER, SAPH)[i])
    return HEAD(s)

def helm_gold_mask():
    s = '<path d="%s" fill="#fff"/>' % DOME
    s += '<path d="%s" fill="none" stroke="#fff" stroke-width="14" stroke-linecap="round"/>' % BAND
    for x, y, a, L in SPIKES:
        s += rot(x, y + 8, a, '<path d="M -11 6 Q -8 %.1f 0 %.1f Q 8 %.1f 11 6 Z" fill="#fff"/>' % (-L * 0.5, -L, -L * 0.5))
    return HEAD(s)

def helm_eyes():
    s = ""
    for sx in (-1, 1):
        ex, ey = EYES[0 if sx < 0 else 1]
        s += blur(EL(ex + sx, ey + 3, 15, 10, "#ff3048", 0, rot=sx * 25)) + EL(ex + sx, ey + 3, 5, 6, "#ff9aa8", 0, rot=sx * 25) + CI(ex + sx - 1, ey + 1, 2, "#ffffff", 0)
    s += blur(CI(128, 36, 11, "#ff3048", 0), 4) + CI(128, 36, 3, "#ffd0d8", 0)
    return HEAD(s)

# ---------------------------------------------------------------- pauldrons: gold scales gripped by a dragon's foot (body space)
def paul_dome():
    cx, cy = SH_C
    return "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 32, cy + 10, cx + 28, cy - 28, cx - 6, cy - 26,
        cx - 42, cy - 24, cx - 44, cy + 12, cx - 4, cy + 26, cx + 32, cy + 10)

def paul_hem_pts(n):
    cx, cy = SH_C
    p0, p1, p2 = (cx - 42, cy + 14), (cx - 4, cy + 34), (cx + 30, cy + 12)
    return qpts(p0, p1, p2, n)

def ivory_claw(x0, y0, x1, y1, bend, w):
    """an ivory dragon claw with a darker tip"""
    s = talon(x0, y0, x1, y1, bend, w, FANG, 3.2)
    tx, ty = x0 + (x1 - x0) * 0.62, y0 + (y1 - y0) * 0.62
    s += talon(tx, ty, x1, y1, bend * 0.35, w * 0.42, "#c9a96a", 0)
    return s

TOES = [(-24, -2, -40, 20, -8), (-6, 4, -14, 30, -4), (12, 0, 20, 24, 8)]

def pauldron():
    cx, cy = SH_C
    dome = paul_dome()
    s = P(dome, GOLD, 5)
    s += clip("dhpaul", dome)
    s += '<g clip-path="url(#dhpaul)">%s%s</g>' % (scales(cx - 46, cy - 30, cx + 34, cy + 26, 7.5, seed=3),
                                                    P("M %d %d Q %d %d %d %d L %d %d Z" % (cx - 46, cy - 18, cx - 10, cy - 34, cx + 34, cy - 24, cx + 34, cy - 44), GOLD3, 0, ' opacity=".55"'))
    s += P(dome, "none", 5)
    # purple velvet hem with gold trim
    hem = "M %d %d Q %d %d %d %d" % (cx - 42, cy + 12, cx - 4, cy + 30, cx + 30, cy + 10)
    s += LN(hem, INK, 11) + LN(hem, PURP, 6.5) + LN(hem, GOLD2, 1.4, .8)
    # the dragon's foot: scaly toes over the top of the plate, ivory claws gripping its face
    kx, ky = cx - 8, cy - 22
    for ox, oy, tx, ty, b in TOES:
        toe = "M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (kx, ky, kx + ox * 0.6 - b * 0.3, ky + oy * 0.4 + 4, kx + ox, ky + oy + 10)
        s += LN(toe, INK, 15) + LN(toe, GOLDD, 10) + LN(toe, GOLD, 4, .9)
    for ox, oy, tx, ty, b in TOES:
        s += ivory_claw(kx + ox, ky + oy + 9, cx + tx, cy + ty, b, 5.2)
    s += EL(kx, ky - 1, 19, 12, GOLDD, 4) + EL(kx - 4, ky - 5, 11, 4.5, GOLD2, 0)
    s += cutgem(kx, ky - 1, 6, RUBY)
    return BOTH(s)

def pauldron_gold_mask():
    return BOTH('<path d="%s" fill="#fff"/>' % paul_dome())

def pauldron_glow():
    cx, cy = SH_C
    kx, ky = cx - 8, cy - 23
    return BOTH(blur(CI(kx, ky, 10, "#ff3a50", 0), 4) + CI(kx - 1, ky - 1, 2.2, "#ffe0e4", 0))

def pauldron_coins(k):
    """a fringe of gold coins on little chains under the hem, swaying and flashing as they turn"""
    s = ""
    for i, (x, y) in enumerate(paul_hem_pts(6)[1:-1]):
        a = math.sin(k * math.pi / 2 + i * 1.1) * 16
        c = LN("M 0 0 L 0 7", GOLDD, 1.8) + coin(0, 11, 5.5, [0.95, 0.6, 0.3, 0.6][(k + i) % 4])
        s += rot(x, y, a, c)
    return BOTH(s)

# ---------------------------------------------------------------- chest: a dragon-belly breastplate stuck with coins and gems (body space)
PLATE = "M 86 118 Q 128 132 170 118 Q 186 162 180 214 L 76 214 Q 70 162 86 118 Z"
STUCK = [(98, 140, "c", 7, 0.8, -20), (156, 136, "g", 5, EMER, "square"), (106, 176, "g", 5, SAPH, "round"),
         (152, 178, "c", 7.5, 0.6, 25), (92, 196, "c", 6.5, 0.95, 0), (164, 200, "g", 5, AMET, "oval"),
         (114, 132, "g", 3.6, RUBY, "round"), (144, 150, "c", 5.5, 0.5, 40), (118, 198, "g", 4, EMER, "round"),
         (138, 204, "c", 6, 0.75, -15), (172, 158, "c", 6, 0.85, 30), (84, 162, "g", 4.5, RUBY, "marquise")]

def chest():
    s = P(BODY_OUT, PURP, 5)
    s += clip("dhbody", BODY_OUT)
    s += '<g clip-path="url(#dhbody)">%s</g>' % (P("M 60 214 Q 66 150 84 116 L 60 116 Z", PURPD, 0) + P("M 196 214 Q 190 150 172 116 L 196 116 Z", PURPD, 0)
                                                 + LN("M 70 150 Q 66 180 68 210 M 186 150 Q 190 180 188 210", PURP2, 2, .6))
    s += P(PLATE, GOLD, 4.5)
    s += clip("dhplate", PLATE)
    belly = ""
    for i, y in enumerate((128, 144, 160, 176, 192, 208)):
        belly += P("M 60 %d Q 128 %d 196 %d L 196 %d Q 128 %d 60 %d Z" % (y, y + 10, y, y + 16, y + 26, y + 16), (GOLD, GOLD2)[i % 2], 0)
        belly += LN("M 60 %d Q 128 %d 196 %d" % (y + 16, y + 26, y + 16), GOLDD, 2.4)
        belly += LN("M 72 %d Q 128 %d 184 %d" % (y + 5, y + 14, y + 5), GOLD3, 1.4, .6)
    belly += P("M 70 214 Q 74 160 90 118 L 98 122 Q 84 166 86 214 Z", GOLDD, 0, ' opacity=".55"')
    belly += P("M 186 214 Q 182 160 166 118 L 158 122 Q 172 166 170 214 Z", GOLDD, 0, ' opacity=".55"')
    s += '<g clip-path="url(#dhplate)">%s</g>' % belly
    s += P(PLATE, "none", 4.5)
    # coins and gems stuck in the plate like a dragon that slept on its hoard
    for x, y, t, r, a, b in STUCK:
        s += coin(x, y, r, a, b) if t == "c" else cutgem(x, y, r, a, b, 2)
    # the great ruby in a claw setting
    px, py = 128, 160
    for ang in (-50, -10, 30, 70, 110, 150, 190, 230):
        a = math.radians(ang)
        s += talon(px + math.cos(a) * 10, py + math.sin(a) * 10, px + math.cos(a + 0.3) * 20, py + math.sin(a + 0.3) * 20, 3, 3, GOLDD, 2.2)
    s += cutgem(px, py, 13, RUBY, "round", 3.5)
    s += P(BODY_OUT, "none", 5)
    return s

def chest_gem_mask():
    s = ""
    for x, y, t, r, a, b in STUCK:
        s += CI(x, y, r + 1, "#ffffff", 0)
    return s + CI(128, 160, 13, "#ffffff", 0)

def chest_plate_mask():
    return '<path d="%s" fill="#fff"/>' % PLATE

def chest_glow():
    return blur(CI(128, 160, 18, "#ff2a44", 0), 6) + CI(124, 155, 3.5, "#ffe0e6", 0)

# ---------------------------------------------------------------- cape: purple dragon wings on gold bones, lined with gold (side drapes)
ROOT = (86, 112)              # where the wing meets the back (hidden behind the body)
WRIST = (22, 98)              # the wing's elbow joint, with its thumb claw
TIPS = [(4, 138), (6, 176), (20, 206), (50, 214)]
INNER = (70, 200)

def wing_path():
    """the left wing's outline: up the arm to the wrist, scalloped from finger tip to finger tip, back in behind the body"""
    d = "M %d %d L %d %d" % (ROOT + (WRIST[0] + 6, WRIST[1] - 4))
    prev = (WRIST[0] - 4, WRIST[1] + 2)
    d += " L %d %d" % prev
    for tx, ty in TIPS:
        mx, my = (prev[0] + tx) / 2.0, (prev[1] + ty) / 2.0
        nx, ny = ty - prev[1], -(tx - prev[0])
        L = math.hypot(nx, ny) or 1
        d += " Q %.1f %.1f %d %d" % (mx - nx / L * -9, my - ny / L * -9, tx, ty)
        prev = (tx, ty)
    d += " Q %d %d %d %d Q %d %d %d %d Z" % (64, 208, INNER[0], INNER[1], 72, 150, ROOT[0], ROOT[1] + 8)
    return d

def inset(s, f):
    return '<g transform="translate(%d %d) scale(%.3f) translate(%d %d)">%s</g>' % (ROOT[0], ROOT[1], f, -ROOT[0], -ROOT[1], s)

def wing():
    d = wing_path()
    s = P(d, GOLD, 5)                                   # the gold lining shows as a rim round the edge
    s += inset(P(d, PURP, 0), 0.9)
    s += clip("dhwing", d)
    shade = ""
    for (ax, ay), (bx, by) in zip([WRIST] + TIPS[:-1], TIPS):
        shade += P("M %d %d L %d %d L %d %d Z" % (ROOT + (ax, ay) + ((ax + bx) / 2, (ay + by) / 2)), PURPD, 0, ' opacity=".5"')
    s += '<g clip-path="url(#dhwing)">%s%s</g>' % (inset(shade, 0.9), LN("M %d %d Q 40 120 %d %d" % (WRIST + TIPS[0]), PURP2, 2, .5))
    s += P(d, "none", 5)
    # the arm and finger bones in gold, from the wrist down to each scallop point
    arm = "M %d %d Q %d %d %d %d" % (ROOT + (52, 96) + WRIST)
    s += LN(arm, INK, 11) + LN(arm, GOLD, 6.5) + LN(arm, GOLD3, 1.6, .8)
    for tx, ty in TIPS:
        bone = "M %d %d Q %.1f %.1f %d %d" % (WRIST + ((WRIST[0] + tx) / 2.0 + 6, (WRIST[1] + ty) / 2.0) + (tx, ty))
        s += LN(bone, INK, 7.5) + LN(bone, GOLD, 4) + LN(bone, GOLD3, 1.1, .8)
        s += CI(tx, ty, 3.4, GOLD2, 2.2)
    # thumb claw and a ruby on the wrist joint
    s += talon(WRIST[0] + 2, WRIST[1] - 4, WRIST[0] - 4, WRIST[1] - 24, 5, 4.5, FANG, 3)
    s += CI(WRIST[0], WRIST[1], 8.5, GOLDD, 3.5) + cutgem(WRIST[0], WRIST[1], 4.6, RUBY)
    return s

def cape():
    return BOTH(wing())

def cape_membrane_mask():
    return BOTH(inset('<path d="%s" fill="#fff"/>' % wing_path(), 0.9))

def cape_glow():
    return BOTH(blur(CI(WRIST[0], WRIST[1], 10, "#ff3a50", 0), 4) + CI(WRIST[0] - 1, WRIST[1] - 1, 2, "#ffe0e4", 0))

# ---------------------------------------------------------------- scepter: a jewelled dragon scepter clutching a ruby orb (right paw)
ORB = (0, -176)
SC = '<g transform="translate(0 6) scale(0.95)">%s</g>'
HEADD = "M -16 -196 Q -22 -206 -14 -214 Q 0 -222 14 -214 Q 22 -206 16 -196 Q 10 -190 6 -192 Q 0 -188 -6 -192 Q -10 -190 -16 -196 Z"
def scepter():
    ox, oy = ORB
    s = RC(-5, -132, 10, 172, GOLD, 4, 4) + LN("M -1.5 -128 L -1.5 36", GOLD3, 2.2)
    # purple velvet grip wound with gold
    s += RC(-7, -20, 14, 44, PURP, 4, 3.5)
    for y in (-14, -2, 10, 22):
        s += LN("M -6 %d L 6 %d" % (y, y - 7), GOLD2, 2.2)
    s += RC(-9, 24, 18, 8, GOLDD, 3, 3) + cutgem(0, 42, 6, AMET, "round", 2.4)
    s += RC(-9, -28, 18, 9, GOLDD, 3, 3)
    # jewelled collars up the shaft
    for y, col in ((-62, SAPH), (-100, EMER)):
        s += EL(0, y, 11, 7, GOLDD, 3.5) + cutgem(0, y, 4.2, col)
    # little purple dragon wings swept up from the head
    for sx in (-1, 1):
        w = "M %d -130 Q %d -142 %d -178 Q %d -164 %d -160 Q %d -154 %d -146 Z" % (sx * 6, sx * 34, sx * 44, sx * 30, sx * 20, sx * 26, sx * 8)
        s += P(w, PURP, 3.5) + LN("M %d -134 Q %d -146 %d -174" % (sx * 8, sx * 32, sx * 42), GOLD, 3)
    # the dragon's neck and claws cupping the orb
    s += P("M -14 -128 Q -20 -146 -14 -158 L 14 -158 Q 20 -146 14 -128 Z", GOLD, 4)
    s += LN("M -8 -138 L 8 -138 M -10 -148 L 10 -148", GOLDD, 2)
    s += CI(ox, oy, 17, RUBY, 4)
    s += CI(ox, oy, 10, RUBY2, 0) + CI(ox - 6, oy - 6, 4, "#ffffff", 0) + CI(ox + 4, oy + 6, 2, "#ffd0d8", 0)
    for sx in (-1, 1):
        s += talon(sx * 12, -158, sx * 19, -182, sx * 4, 4.2, GOLD2, 3)
    # the dragon's head over the orb: swept-back horns, ruby eyes, a snout and fangs biting down on it
    for sx in (-1, 1):
        s += talon(sx * 10, -208, sx * 24, -228, -sx * 5, 3.6, FANG, 2.6)
    s += P(HEADD, GOLD, 3.5)
    s += P("M -8 -212 Q 0 -218 8 -212 Q 0 -214 -8 -212 Z", GOLD3, 0)
    s += EL(-8, -205, 3.2, 2.2, RUBY, 1.4, rot=-25) + EL(8, -205, 3.2, 2.2, RUBY, 1.4, rot=25)
    s += LN("M -9 -210 L -2 -206 M 9 -210 L 2 -206", GOLDDD, 2)
    s += CI(-3, -196, 1.3, GOLDDD, 0) + CI(3, -196, 1.3, GOLDDD, 0)
    for x in (-8, 8):
        s += P("M %d -193 L %d -185 L %d -193 Z" % (x - 2, x, x + 2), FANG, 1.4)
    return RHAND(SC % s)

def scepter_gold_mask():
    s = RC(-5, -132, 10, 172, "#ffffff", 4, 0) + P("M -14 -128 Q -20 -146 -14 -158 L 14 -158 Q 20 -146 14 -128 Z", "#ffffff", 0)
    s += P(HEADD, "#ffffff", 0)
    return RHAND(SC % s)

def scepter_glow():
    ox, oy = ORB
    return RHAND(SC % (blur(CI(ox, oy, 26, "#ff2a44", 0), 7) + CI(ox - 5, oy - 5, 4, "#ffe6ea", 0)))

# ---------------------------------------------------------------- aura: gold coins and gems raining onto a glittering heap
HEAP = [(14, 214, 6, 0.45, 8), (30, 216, 6.5, 0.45, -6), (48, 216, 6, 0.45, 4), (66, 216, 6, 0.45, -4), (82, 216, 5.5, 0.45, 6),
        (22, 206, 6, 0.5, -10), (40, 206, 6.5, 0.5, 6), (58, 206, 6, 0.5, -6), (74, 207, 5.5, 0.5, 10),
        (30, 197, 6, 0.55, 8), (48, 196, 6.5, 0.55, -8), (64, 198, 5.5, 0.55, 4), (40, 188, 6, 0.6, 0), (56, 189, 5.5, 0.6, 12)]

def heap(k):
    """a heap of coins and gems at each side of the cat's feet; coins hop on top as the rain lands"""
    s = blur('<ellipse cx="128" cy="218" rx="122" ry="12" fill="#ffcc40" opacity=".6"/>', 6)
    part = P("M 4 222 Q 8 204 24 200 Q 34 182 52 182 Q 70 184 76 198 Q 90 206 92 222 Z", GOLDD, 3.5)
    for x, y, r, t, a in HEAP:
        part += coin(x, y, r, t, a, 1.8)
    part += cutgem(36, 212, 4.2, RUBY, "round", 1.8) + cutgem(70, 202, 3.8, EMER, "square", 1.8)
    part += cutgem(52, 210, 3.6, SAPH, "round", 1.6) + cutgem(24, 198, 3.6, AMET, "oval", 1.6)
    # coins hopping on the heap
    for x, ph in ((34, 0), (50, 1), (68, 2)):
        h = [12, 5, 0, 5][(k + ph) % 4]
        tilt = [0.95, 0.6, 0.3, 0.6][(k + ph) % 4]
        part += coin(x, 180 - h + (6 if x != 50 else 0), 5.5, tilt, ph * 10, 1.8)
    return s + part + mirror(part, 128)

def rays():
    """soft gold light falling from above, behind the cat"""
    s = ""
    for i, (x, w) in enumerate(((40, 18), (86, 24), (128, 30), (170, 24), (216, 18))):
        s += '<path d="M %.1f -12 L %.1f -12 L %.1f 226 L %.1f 226 Z" fill="#ffe08a" opacity="%.2f"/>' % (x - w * 0.4, x + w * 0.4, x + w, x - w, 0.55 if i == 2 else 0.4)
    return blur(s, 8)

def coin_sprite():
    return sprite(coin(0, 0, 13, 1.0, 0, 2.4))

def gem_sprite():
    return sprite(cutgem(0, 0, 9, RUBY, "round", 2.4))

GLINT = {"kind": "glint", "sprite": "t_sparkle", "life": 0.8, "color": [1.0, 0.92, 0.6], "at": "front"}

SET = {
    "key": "thhoard", "name": "Dragon's Hoard", "zone": None, "lua": "DragonsHoard", "file": "dragons_hoard",
    "chest": RARITY,
    "about": "Dragon's Hoard: an Epic chest set, a dragon-skull crown, gold scale pauldrons, a gem-studded chestplate, dragon wings and a jewelled scepter, dropped by Epic chests.",
    "preview_fur": "fur_midnight",
    "pieces": [
        {"id": "set_thhoard_head", "slot": "head", "kind": "head", "art": A("head"), "name": "Crown of the Wyrm King", "rarity": RARITY,
         "icon": "INV_Crown_02", "word": "crown",
         "svg": helm(), "layers": {"gold": helm_gold_mask(), "eyes": helm_eyes()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("head"), "gold"), "scale": 110, "vx": 60, "vy": 8, "color": [1.0, 0.9, 0.55], "blend": "ADD", "alpha": 0.5},
             {"kind": "pulse", "key": K(A("head"), "eyes"), "a": [0.3, 1.0], "speed": 2.2, "blend": "ADD"},
             dict(GLINT, n=3, spots=[box(H(128, 0), 70, 14), box(H(128, 92), 80, 8)], size=[14, 24], gap=[0.4, 1.2]),
         ]},
        {"id": "set_thhoard_shoulders", "slot": "shoulder", "kind": "shoulder", "art": A("shoulders"), "name": "Talon-Clasped Hoardscale Pauldrons", "rarity": RARITY,
         "icon": "INV_Shoulder_23", "word": "shoulders",
         "svg": pauldron(), "layers": dict(frames(4, pauldron_coins), gold=pauldron_gold_mask(), glow=pauldron_glow()),
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("shoulders"), "gold"), "scale": 90, "vx": 45, "vy": -20, "color": [1.0, 0.9, 0.55], "blend": "ADD", "alpha": 0.45},
             {"kind": "flip", "keys": [K(A("shoulders"), "fl%d" % i) for i in range(1, 5)], "fps": 5},
             {"kind": "pulse", "key": K(A("shoulders"), "glow"), "a": [0.2, 1.0], "speed": 2.0, "blend": "ADD"},
             dict(GLINT, n=2, spots=[box(B(60, 125), 26, 14), box(B(196, 125), 26, 14)], size=[12, 20], gap=[0.5, 1.4]),
         ]},
        {"id": "set_thhoard_chest", "slot": "chest", "kind": "chest", "art": A("chest"), "name": "Hoard-Encrusted Wyrmbelly Plate", "rarity": RARITY,
         "icon": "INV_Chest_Plate16", "word": "chestplate",
         "svg": chest(), "layers": {"gems": chest_gem_mask(), "plate": chest_plate_mask(), "glow": chest_glow()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("chest"), "plate"), "scale": 120, "vx": 40, "vy": 14, "color": [1.0, 0.9, 0.55], "blend": "ADD", "alpha": 0.35},
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("chest"), "gems"), "scale": 50, "vx": -50, "vy": 20, "color": [1.0, 1.0, 1.0], "blend": "ADD", "alpha": 0.9},
             {"kind": "pulse", "key": K(A("chest"), "glow"), "a": [0.2, 1.0], "speed": 1.8, "blend": "ADD"},
             dict(GLINT, n=2, spots=[box(B(x, y), 6) for x, y, t, r, a, b in STUCK[:6]], size=[12, 18], gap=[0.4, 1.2], color=[1.0, 1.0, 0.92]),
         ]},
        {"id": "set_thhoard_cape", "slot": "back", "kind": "back", "art": A("cape"), "name": "Gold-Lined Wings of the Hoardwyrm", "rarity": RARITY,
         "icon": "INV_Misc_Cape_20", "word": "wings",
         "svg": cape(), "layers": {"membrane": cape_membrane_mask(), "glow": cape_glow()},
         "anim": [
             {"kind": "scroll", "sprite": "a_nebula", "mask": K(A("cape"), "membrane"), "scale": 140, "vx": 4, "vy": -10, "color": [0.8, 0.5, 1.0], "blend": "ADD", "alpha": 0.35},
             {"kind": "pulse", "key": K(A("cape"), "glow"), "a": [0.2, 1.0], "speed": 2.0, "blend": "ADD"},
             {"kind": "particles", "sprite": "t_coin", "n": 3, "box": [30, 330, 100, 420], "vx": [-14, -4], "vy": [40, 70], "life": [1.0, 1.6],
              "size": [10, 14], "spin": [-3, 3], "at": "behind"},
             {"kind": "particles", "sprite": "t_coin", "n": 3, "box": [412, 330, 482, 420], "vx": [4, 14], "vy": [40, 70], "life": [1.0, 1.6],
              "size": [10, 14], "spin": [-3, 3], "at": "behind"},
         ]},
        {"id": "set_thhoard_weapon", "slot": "main", "kind": "weapon", "art": A("weapon"), "name": "Scepter of the Sleeping Wyrm", "rarity": RARITY,
         "icon": "INV_Staff_13", "word": "scepter",
         "svg": scepter(), "layers": {"gold": scepter_gold_mask(), "glow": scepter_glow()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("weapon"), "gold"), "scale": 90, "vx": 15, "vy": -70, "color": [1.0, 0.92, 0.6], "blend": "ADD", "alpha": 0.6},
             {"kind": "pulse", "key": K(A("weapon"), "glow"), "a": [0.25, 1.0], "speed": 2.4, "blend": "ADD"},
             {"kind": "particles", "sprite": "a_spark", "n": 4, "box": [395, 65, 440, 115], "vx": [-20, 20], "vy": [-40, -10], "life": [0.6, 1.0],
              "size": [8, 14], "color": RUBYC, "blend": "ADD", "at": "front"},
             dict(GLINT, n=2, spots=[[392, 62, 444, 118], [345, 290, 380, 330]], size=[14, 22], gap=[0.4, 1.2]),
         ]},
        {"id": "set_thhoard_aura", "slot": "effect", "kind": "effect", "art": A("aura"), "name": "Rain of the Dragon's Gold", "rarity": RARITY,
         "icon": "INV_Misc_Coin_02", "word": "aura", "glow": (1.0, 0.8, 0.3),
         "fx": {"layer": "back", "anim": "pulse"},
         "layers": dict(frames(4, heap), rays=rays(), coin=coin_sprite(), gem=gem_sprite()),
         "anim": [
             {"kind": "pulse", "key": K(A("aura"), "rays"), "a": [0.35, 0.85], "speed": 1.2, "blend": "ADD", "at": "behind"},
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [1.0, 0.78, 0.3], "a": [0.12, 0.32], "speed": 1.5, "blend": "ADD", "at": "behind"},
             {"kind": "flip", "keys": [K(A("aura"), "fl%d" % i) for i in range(1, 5)], "fps": 6, "at": "front"},
             {"kind": "particles", "sprite": "k_thhoard_aura_coin", "n": 8, "box": [10, -20, 502, 60], "vx": [-10, 10], "vy": [140, 190],
              "life": [2.4, 3.0], "size": [28, 36], "spin": [-6, 6], "at": "front"},
             {"kind": "particles", "sprite": "k_thhoard_aura_gem", "n": 4, "box": [30, -20, 482, 60], "vx": [-10, 10], "vy": [150, 200],
              "life": [2.2, 2.8], "size": [20, 26], "spin": [-4, 4], "rainbow": True, "at": "front"},
             dict(GLINT, n=4, spots=[[20, 40, 492, 460]], size=[16, 26], gap=[0.2, 0.8]),
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
