"""Onyxia's Brood set (1.9.0): the Broodmother's trophy. The cat wears Onyxia's own head as a helm: her
glossy black scaled skull over its brow, her snout between its eyes with a ridge of bone spikes and smoking
nostrils, her molten gold eyes under angry gold-lit brows, her fangs and spiked jaws framing its face, bone
horns. Her violet wings spread into the top corners behind the cat, firelit underneath, and beat (folded
behind the shoulders with animations off); dragonscale spaulders with bone claws and a molten seam, a
glossy black dragonscale breastplate with a molten belly, a bone-bladed axe with a burning edge held out
past her jaw, and Deep Breath: her fire rolls up both sides of the cat from behind in four-frame surges
that break off into fireballs and smoke, over a ragged sea of flames at its feet.
Three colours: glossy black scale with a violet rim light, ivory bone, molten orange and gold.
Given whole only for killing Onyxia in WoW with TapCatForever on (RealDungeons.lua), never in Adventure.
  python3 tools/sets/onyxias_brood.py            -> Art/v/k_onyxia_*.tga, Art/onyxia_*.tga, Sets/OnyxiasBrood.lua
  python3 tools/set_preview.py tools/sets/onyxias_brood.py <out>   -> animated preview
Everything here is drawn in body space (no HEAD wrapper), on the cat as tools/vector_items.py places it:
ears at (72, 16) and (184, 16), eyes at (104, 82) and (152, 82) (radius 8), nose (128, 94), head sides
x 60..196, chin y 118, shoulders (74, 120) and (182, 120), paws y 170..200, feet y 214. The canvas runs
from y -16 to 240 in body space.
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: glossy black dragon scale with a violet rim light, ivory bone, molten dragonfire and gold
K0, K1, K2, K3 = "#0c0911", "#18131f", "#251e31", "#3a3050"
SHEEN, RIM, RIM2, GLOSS = "#6c56a8", "#a27eff", "#c7aaff", "#efe6ff"
WARM = "#5a2018"
BONE, BONE2, BONED = "#f3e8cf", "#d6c6a2", "#8f7f62"
F0, F1, F2, F3, F4 = "#b0180a", "#ff4a14", "#ff8c1e", "#ffc83a", "#fff4c2"
GOLD, GOLD2, GOLDC = "#ff9a10", "#ffd23c", "#fff3b0"
MEM0, MEM1, MEM2, MEM3 = "#2c1248", "#4f1c80", "#7a32c0", "#a860f0"
VIO = "#9a5cff"
MAW, MAW2 = "#3c0907", "#7a1508"
SMOKE_C = "#4a3d58"
FIRE_COLS = (F1, F2, F3, F4)

def frames(n, fn, seed=1900, name="fl"):
    return {"%s%d" % (name, k + 1): fn(random.Random(seed + k), k) for k in range(n)}

_uid = [0]
def uid(p="u"):
    _uid[0] += 1
    return "ony%s%d" % (p, _uid[0])

def blur(s, sd=5):
    """a soft glow: s blurred by sd, the blur region the whole canvas so it is never cut off into a box"""
    fid = uid("bl")
    return ('<defs><filter id="%s" filterUnits="userSpaceOnUse" x="-400" y="-400" width="1100" height="1100">'
            '<feGaussianBlur stdDeviation="%s"/></filter></defs><g filter="url(#%s)">%s</g>' % (fid, sd, fid, s))

def edgefade(s, m=8, sd=2.5, top=None):
    """fades a drawing out over the last few units before the canvas edges (body space: the canvas is
    x 0..256, y -16..240), so a glow or a wing tip never ends in a hard cut"""
    k, f = uid("ef"), uid("eb")
    return ('<defs><filter id="%s" filterUnits="userSpaceOnUse" x="-60" y="-80" width="380" height="380"><feGaussianBlur stdDeviation="%.1f"/></filter>'
            '<mask id="%s" maskUnits="userSpaceOnUse" x="-60" y="-80" width="380" height="380">'
            '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#fff" filter="url(#%s)"/></mask></defs><g mask="url(#%s)">%s</g>'
            % (f, sd, k, m, m - 16 if top is None else top, 256 - 2 * m, 256 - 2 * m + (m - 16 - top if top is not None else 0), f, k, s))

def halo(d, col, w=10, sd=5, op=0.9):
    """a soft coloured glow around a shape (drawn behind it), so black reads on a dark background"""
    return blur('<path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round" opacity="%s"/>' % (d, col, col, w, op), sd)

def gloss(d, base=K1, rim=RIM, warm=None, k=(3.0, 3.6), ink=4.0, mid=K2):
    """a glossy black shape: violet rim light along its upper-left edges, an optional warm (firelit) tone
    along its lower-right edges, a soft inner sheen and the ink outline"""
    c1, c2 = uid("g"), uid("g")
    kx, ky = k
    s = '<defs><clipPath id="%s"><path d="%s"/></clipPath>' % (c1, d)
    s += '<clipPath id="%s"><path d="%s" transform="translate(%.1f %.1f)"/></clipPath></defs>' % (c2, d, -kx * 0.8, -ky * 0.8)
    s += '<g clip-path="url(#%s)">' % c1
    s += '<path d="%s" fill="%s"/>' % (d, warm or base)
    s += '<g clip-path="url(#%s)"><path d="%s" fill="%s"/>' % (c2, d, rim)
    s += '<path d="%s" fill="%s" transform="translate(%.1f %.1f)"/>' % (d, mid, kx * 0.45, ky * 0.45)
    s += '<path d="%s" fill="%s" transform="translate(%.1f %.1f)"/></g>' % (d, base, kx * 1.1, ky * 1.1)
    s += '</g>'
    if ink: s += P(d, "none", ink)
    return s

def cub(p0, p1, p2, p3, t):
    u = 1 - t
    return (u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
            u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1])

def qb(p0, p1, p2, t):
    u = 1 - t
    return (u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0], u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1])

def pts_d(pts, close=False):
    return "M " + " L ".join("%.1f %.1f" % p for p in pts) + (" Z" if close else "")

def rot(p, c, a):
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    return (c[0] + (p[0] - c[0]) * ca - (p[1] - c[1]) * sa, c[1] + (p[0] - c[0]) * sa + (p[1] - c[1]) * ca)

def smooth(pts, k=3):
    """a Catmull-Rom curve through pts, k points per span"""
    out = []
    P_ = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(P_) - 2):
        p0, p1, p2, p3 = P_[i - 1], P_[i], P_[i + 1], P_[i + 2]
        for j in range(k):
            t = j / float(k)
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[c]) + (-p0[c] + p2[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t2
                                    + (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * t3) for c in (0, 1)))
    out.append(pts[-1])
    return out

def normals(pts):
    out = []
    n = len(pts)
    for i in range(n):
        a = pts[max(0, i - 1)]; b = pts[min(n - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy) or 1
        out.append((-dy / ln, dx / ln, dx / ln, dy / ln))
    return out

def flame(x, y, h, w, lean=0.0, ink=3.0, cols=FIRE_COLS):
    """a sticker flame standing on (x, y): tip h above, base half-width w, tip pushed sideways by lean"""
    out = ""
    for k, (s, col) in enumerate(zip((1.0, 0.72, 0.46, 0.24), cols)):
        hh, ww, tx = h * s, w * s, x + lean * s
        by = y - h * (1 - s) * 0.18
        d = ("M %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z"
             % (x - ww, by, x - ww * 1.15, by - hh * 0.45, tx - ww * 0.45, by - hh * 0.72, tx, by - hh,
                tx + ww * 0.55, by - hh * 0.66, x + ww * 1.15, by - hh * 0.42, x + ww, by, x, by + ww * 0.95, x - ww, by))
        out += P(d, col, ink if k == 0 else 0)
    return out

def dscales(x0, y0, x1, y1, r, fill=K2, rim=K3, clip=None, rims_only=False, rimw=1.8):
    """rows of pointed dragon scales filling a box; upper rows overlap lower ones"""
    rows = []
    y, row = y0, 0
    while y <= y1:
        rows.append((y, row)); y += r * 1.0; row += 1
    s = ""
    for y, row in reversed(rows):
        x = x0 + (r if row % 2 else 0)
        while x <= x1 + r:
            rd = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x - r * 0.72, y + r * 0.55, x - r * 0.5, y + r * 1.15, x, y + r * 1.36,
                                                                           x + r * 0.5, y + r * 1.15, x + r * 0.72, y + r * 0.55)
            if rims_only:
                s += LN(rd, "#ffffff", rimw)
            else:
                d = "M %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Z" % (
                    x - r, y, x - r, y + r * 0.5, x - r * 0.7, y + r * 1.3, x, y + r * 1.62, x + r * 0.7, y + r * 1.3, x + r, y + r * 0.5, x + r, y)
                s += '<path d="%s" fill="%s" stroke="%s" stroke-width="1.6" stroke-linejoin="round"/>' % (d, fill, K0)
                s += LN(rd, rim, rimw)
            x += 2 * r
    if clip: s = '<g clip-path="url(#%s)">%s</g>' % (clip, s)
    return s

def fang(x, y, L, w, down=True, lean=0.0, col=BONE):
    """a fang hanging from (x, y) (or standing on it if down is False), length L, half-width w"""
    sg = 1 if down else -1
    tx, ty = x + lean, y + sg * L
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x - w, y, x - w * 0.7 + lean * 0.3, y + sg * L * 0.6, tx, ty,
                                                                     x + w * 0.9 + lean * 0.4, y + sg * L * 0.5, x + w, y)
    return P(d, col, 2.6) + LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x - w * 0.35, y + sg * 2, x - w * 0.3, y + sg * L * 0.45, tx - w * 0.1, ty - sg * L * 0.2), "#ffffff", 1.4, .7)

# glossy fills: black scale lit from above, polished bone, molten gold
def GRAD(gid, stops, x2=0, y2=1):
    st = "".join('<stop offset="%s" stop-color="%s"/>' % (o, c) for o, c in stops)
    return '<defs><linearGradient id="%s" x1="0" y1="0" x2="%s" y2="%s">%s</linearGradient></defs>' % (gid, x2, y2, st)
GK = GRAD("gk", [(0, "#4b3d72"), (0.28, "#251d36"), (0.7, "#130f1b"), (1, "#0b0810")])
GB = GRAD("gb", [(0, "#fffaf0"), (0.55, "#efe2c4"), (1, "#c9b48c")], 1, 1)
GE = GRAD("ge", [(0, GOLDC), (0.45, GOLD2), (1, GOLD)])
def gfill(gid): return "url(#%s)" % gid

def bhorn(base_a, base_b, c1, c2, tip, rings=2, ink=4.0, tipcol=K1, tipfrom=0.66):
    """a long polished bone horn: base_a -> tip along the outer curve (control c1), tip -> base_b along the
    inner one (c2); a few thin ridges, a black tip, a white shine along the outer side"""
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (base_a + c1 + tip + c2 + base_b)
    s = P(d, gfill("gb"), 0)
    poly = [qb(base_a, c1, tip, tipfrom + (1 - tipfrom) * i / 8.0) for i in range(9)] + [qb(tip, c2, base_b, (1 - tipfrom) * i / 8.0) for i in range(1, 9)]
    s += P(pts_d(poly, True), tipcol, 0)
    for k in range(1, rings + 1):
        t = 0.12 + 0.42 * k / float(rings + 1)
        a, b = qb(base_a, c1, tip, t), qb(tip, c2, base_b, 1 - t)
        s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (a + ((a[0] + b[0]) / 2 + 2, (a[1] + b[1]) / 2 + 2) + b), BONED, 1.6, .8)
    g = []
    for i in range(8):
        t = 0.06 + 0.6 * i / 7.0
        o, n = qb(base_a, c1, tip, t), qb(tip, c2, base_b, 1 - t)
        g.append((o[0] * 0.72 + n[0] * 0.28, o[1] * 0.72 + n[1] * 0.28))
    s += LN(pts_d(g), "#ffffff", 2.4, .8)
    return s + P(d, "none", ink)

# ================================================================ helm: Onyxia's head, worn (body space)
# Front view of her head: the skull hugs the top of the cat's head, her snout comes down between the cat's
# eyes to a broad nose with two smoking nostrils, her upper fangs hang beside the cat's eyes and her lower
# jaw runs round its face from ear to chin, so the cat looks out of her open mouth. Bone horns sweep out
# and up from her temples; her eyes are molten gold slits under heavy, angry brows.
SKULL = ("M 50 70 C 42 60 40 46 46 34 C 52 22 64 12 82 8 C 100 4 116 4 124 -2 L 128 -8 L 132 -2 "
         "C 140 4 156 4 174 8 C 192 12 204 22 210 34 C 216 46 214 60 206 70 "
         "C 196 66 178 64 164 66 L 150 66 C 148 72 138 75 128 75 C 118 75 108 72 106 66 L 92 66 C 78 64 60 66 50 70 Z")
EYES = ((84, 38), (172, 38))
NOSTRILS = ((115, 60), (141, 60))
# her snout: narrow at the brow, a broad nose pad over the cat's nose bridge
SNOUT = ("M 120 6 C 124 2 132 2 136 6 L 145 40 C 152 46 155 56 151 66 C 148 73 141 77 134 75 "
         "C 130 74 126 74 122 75 C 115 77 108 73 105 66 C 101 56 104 46 111 40 Z")
SNOUT_TOP = "M 121 8 C 125 5 131 5 135 8 L 142 40 C 136 44 120 44 114 40 Z"
# the lower jaw: from the hinge beside the ear down round the cheek to under the chin
JAW = ("M 52 62 C 42 74 40 96 48 110 C 60 126 92 132 128 132 C 164 132 196 126 208 110 C 216 96 214 74 204 62 "
       "C 202 74 200 88 196 98 C 188 114 160 122 128 122 C 96 122 68 114 60 98 C 56 88 54 74 52 62 Z")
MAWBAND = ("M 52 69 C 62 66 76 66 92 67 L 106 67 L 128 79 L 150 67 L 164 67 C 180 66 194 66 204 69 "
           "C 194 74 180 74 164 73 L 128 83 L 92 73 C 76 74 62 74 52 69 Z")
def jaw():
    s = ""
    # lower fangs standing up beside the cheeks
    for x, y, L, w, lean in ((62, 104, 16, 4.4, 3), (76, 114, 10, 3.4, 2), (96, 121, 7, 2.8, 1)):
        s += fang(x, y, L, w, down=False, lean=lean) + fang(256 - x, y, L, w, down=False, lean=-lean)
    sp = bhorn((44, 80), (42, 96), (26, 82), (30, 94), (16, 96), rings=0, ink=3.2, tipfrom=0.6) + bhorn((50, 104), (58, 116), (36, 110), (44, 118), (30, 122), rings=0, ink=3.0, tipfrom=0.6)
    s += sp + mirror(sp, 128)
    s += gloss(JAW, warm=WARM, k=(2.4, 2.8), ink=4)
    s += LN("M 47 84 C 47 98 54 112 70 120", RIM2, 2, .9) + LN("M 209 84 C 209 98 202 112 186 120", RIM2, 2, .6)
    s += LN("M 100 128 C 112 130 122 130 132 130", GLOSS, 2, .35)
    return s

def eye(ex, ey, sx):
    """a molten gold dragon eye, slanting down towards her snout, black slit pupil, white glint"""
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (ex - sx * 16, ey - 4, ex, ey - 12, ex + sx * 15, ey + 5, ex - sx * 2, ey + 9, ex - sx * 16, ey - 4)
    s = P(d, gfill("ge"), 3.2)
    s += EL(ex + sx * 1, ey + 0.5, 2.2, 7, K0, 0, rot=sx * -7)
    s += CI(ex - sx * 6, ey - 3, 2.2, "#ffffff", 0)
    return s

def helm():
    s = GK + GB + GE
    # a violet glow round her whole head, so the black reads on a dark background
    s += halo(SKULL, RIM, 10, 6, 0.7) + halo(JAW, RIM, 8, 5, 0.5)
    # the great horns, behind the skull
    hn = bhorn((50, 40), (64, 20), (34, 22), (56, 8), (50, -9), rings=2, ink=4.0, tipfrom=0.68)
    s += hn + mirror(hn, 128)
    s += jaw()
    # the molten maw under her upper jaw, between the fangs
    s += P(MAWBAND, MAW, 0)
    # upper fangs: big ones outside the cat's eyes, little ones between them
    for x, y, L, w, lean in ((62, 67, 28, 5.6, 3), (77, 66, 15, 3.8, 1.5), (90, 67, 6, 2.6, 0)):
        s += fang(x, y, L, w, lean=lean) + fang(256 - x, y, L, w, lean=-lean)
    # the skull: polished black, violet rim light, firelit from below
    s += gloss(SKULL, warm=WARM, k=(4, 4.6), ink=4.5)
    # scales over her skull, the rows catching the violet light
    s += '<clipPath id="onyskull"><path d="%s"/></clipPath>' % SKULL
    s += '<g opacity=".8">%s</g>' % dscales(40, -10, 216, 64, 9, fill="none", rim="#3a3050", clip="onyskull", rimw=1.6)
    s += LN("M 58 28 C 66 18 80 12 98 9", GLOSS, 3, .5)
    # her snout: the top plane catches the light, the nose pad juts out over the cat's nose bridge
    s += blur(P("M 104 70 C 112 80 144 80 152 70 L 150 78 C 140 84 116 84 106 78 Z", "#000000", 0), 1.5)
    s += gloss(SNOUT, base=K2, mid=K3, rim=RIM2, k=(3, 3.4), ink=4)
    s += P(SNOUT_TOP, "#4b3d72", 0) + LN("M 121 8 L 114 40", RIM2, 2.6, .9) + LN("M 135 8 L 142 40", RIM, 2.2, .7) + LN("M 123 12 L 118 36", GLOSS, 2, .6)
    for y in (18, 28): s += LN("M %d %d Q 128 %d %d %d" % (121, y, y + 3, 135, y), K3, 1.6)
    s += LN("M 106 64 C 110 72 120 74 128 72 C 136 74 146 72 150 64", K3, 1.8)
    # a ridge of bone spikes up the top of her snout
    for y, w, L in ((38, 5, 12), (24, 4.4, 11), (11, 4, 10)):
        s += P("M %.1f %.1f Q %.1f %.1f 128 %.1f Q %.1f %.1f %.1f %.1f Z" % (128 - w, y, 127, y - L * 0.4, y - L, 129, y - L * 0.4, 128 + w, y), gfill("gb"), 2.4)
    for (nx, ny), sx in zip(NOSTRILS, (-1, 1)):
        s += EL(nx, ny, 6, 2.2, K0, 2.4, rot=sx * -38) + EL(nx, ny + 0.4, 3.4, 0.9, MAW2, 0, rot=sx * -38)
    # brow ridges, heavy and angry, slanting down to the snout, gold-lit edge
    br = P("M 52 26 C 68 14 96 12 120 32 L 116 42 C 96 30 74 28 56 34 Z", K1, 3.6)
    br += LN("M 58 22 C 76 14 98 16 116 32", GOLD2, 2.2, .85) + LN("M 64 20 C 74 16 86 15 94 17", "#ffffff", 1.6, .6)
    s += br + mirror(br, 128)
    for sx, (ex, ey) in zip((-1, 1), EYES): s += eye(ex, ey, sx)
    # rim light along the top of the skull
    s += LN("M 46 34 C 52 22 64 12 82 8 C 100 4 116 4 124 -2", RIM2, 2.6, .9) + LN("M 132 -2 C 140 4 156 4 174 8 C 192 12 204 22 210 34", RIM2, 2.2, .6)
    s += LN("M 60 14 C 70 8 84 4 98 3", GLOSS, 2.6, .55)
    # her glow fades out just under the top of the canvas, so nothing is cut off flat there
    return edgefade(s, m=4, sd=1.0, top=-12.5)

def helm_shine():
    """a white mask of her skull and snout (not her jaw, which runs round the cat's face), for a shine
    sweeping across them"""
    return P(SKULL, "#ffffff", 0) + P(SNOUT, "#ffffff", 0)

def helm_eyes():
    s = ""
    for sx, (ex, ey) in zip((-1, 1), EYES):
        s += blur(EL(ex, ey, 18, 10, GOLD, 0, rot=sx * -18), 4) + eye(ex, ey, sx)
    return GE + s

def helm_maw():
    """the molten glow of her throat: along her upper jaw and in her nostrils, not on the cat's face"""
    s = P(MAWBAND, F2, 0)
    s += P("M 60 70 C 80 68 104 69 128 80 C 152 69 176 68 196 70 C 176 72 150 73 128 82 C 106 73 80 72 60 70 Z", F3, 0)
    return s

# ================================================================ cape: Onyxia's wings (behind the cat)
GW = GRAD("gw", [(0, MEM2), (0.45, MEM1), (0.8, "#5a1a30"), (1, "#b0401a")])
GW2 = GRAD("gw2", [(0, MEM3), (0.45, MEM2), (0.8, "#7a2a38"), (1, "#d0581c")])
ROOT = (92, 100)
def wing_pts(a):
    """the left wing in pose a (degrees, - lifts it out and up): elbow, wrist, finger tips, where the
    membrane ends. The wrist sits high out by the canvas corner and the fingers fan down the side."""
    E, W = (58, 46), (28, 6)
    tips = [(16, -12), (10, 26), (13, 62), (24, 98)]
    end = (48, 144)
    E2, W2 = rot(E, ROOT, a), rot(W, ROOT, a)
    tips2 = [rot(rot(t, ROOT, a), W2, a * 0.5) for t in tips]
    return E2, W2, tips2, rot(end, ROOT, a * 0.3)

def trailing(W, tips, end):
    out = []
    prev = tips[0]
    for t in tips[1:] + [end]:
        mx_, my_ = (prev[0] + t[0]) / 2.0, (prev[1] + t[1]) / 2.0
        out.append(((mx_ + (W[0] - mx_) * 0.24, my_ + (W[1] - my_) * 0.24), t))
        prev = t
    return out

def wing(a):
    E, W, tips, end = wing_pts(a)
    R = ROOT
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f L %.1f %.1f" % (R + (E[0] + 4, E[1] - 6) + E + W + tips[0])
    tr = trailing(W, tips, end)
    for c, t in tr: d += " Q %.1f %.1f %.1f %.1f" % (c + t)
    d += " L %.1f %.1f Z" % (R[0] + 4, R[1] + 50)
    gid = uid("wc")
    s = halo(d, MEM3, 8, 6, 0.75)
    s += P(d, gfill("gw"), 4.5)
    s += '<clipPath id="%s"><path d="%s"/></clipPath>' % (gid, d)
    # lighter panels of membrane between every other pair of fingers, and fine veins
    panels = ""
    allt = tips + [end]
    for i in range(len(allt) - 1):
        p0, p1 = allt[i], allt[i + 1]
        c = tr[i][0]
        if i % 2 == 0:
            panels += '<path d="M %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f Z" fill="url(#gw2)" opacity=".9"/>' % (W + p0 + c + p1)
        vx, vy = (p0[0] + p1[0]) / 2.0 * 0.7 + W[0] * 0.3, (p0[1] + p1[1]) / 2.0 * 0.7 + W[1] * 0.3
        panels += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (W + ((W[0] + vx) / 2 + 3, (W[1] + vy) / 2) + (vx, vy)), MEM3, 1.2, .6)
    s += '<g clip-path="url(#%s)">%s</g>' % (gid, panels)
    # firelight on the membrane along the scalloped trailing edge
    glow = ""
    prev = tips[0]
    for i, (c, t) in enumerate(tr):
        glow += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (prev + c + t), F2, 8, 0.45 + 0.12 * i)
        prev = t
    s += '<g clip-path="url(#%s)">%s</g>' % (gid, blur(glow, 3))
    # finger bones from the wrist
    for t in tips:
        dd = "M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (W + ((W[0] + t[0]) / 2 + 5, (W[1] + t[1]) / 2 - 2) + t)
        s += LN(dd, INK, 7) + LN(dd, K2, 3.6) + LN(dd, RIM, 1.3, .8)
    # the arm along the leading edge, knuckles and the thumb claw at the wrist
    ad = "M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f" % (R + (E[0] + 4, E[1] - 6) + E + W)
    s += LN(ad, INK, 13) + LN(ad, K2, 8) + LN(ad, RIM, 2.4, .95)
    s += CI(E[0], E[1], 5.5, K2, 3) + CI(W[0], W[1], 6, K2, 3)
    th = rot((W[0] + 8, W[1] - 16), W, a * 0.6)
    s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Z" % (W[0] - 4, W[1] - 2, W[0] - 2, W[1] - 12, th[0], th[1], W[0] + 5, W[1] + 1), gfill("gb"), 2.6)
    # hooked claws on the finger tips
    for t in tips[1:3]:
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (t[0] - 3, t[1] - 3, t[0] - 4, t[1] + 7, t[0] + 3, t[1]), gfill("gb"), 2)
    # the edge glow (drawn outside the cel shading): molten along the trailing edge
    trail = "M %.1f %.1f" % tips[0]
    for c, t in tr: trail += " Q %.1f %.1f %.1f %.1f" % (c + t)
    edge = blur(LN(ad, VIO, 10, .9), 4) + blur(LN(trail, F1, 10, 1), 4) + blur(LN(trail, F3, 3, .9), 1.5)
    return s, edge

def wings(a):
    gl, el = wing(a)
    gr, er = wing(a)
    return GW + GW2 + GB + gl + mirror(gr, 128), el + mirror(er, 128)

def wings_folded():
    """the cape without animation: her wings folded tight behind the cat's shoulders, a black wing joint with
    a bone claw and a fold of violet membrane (every beat frame covers it, so it never shows under them)"""
    s = GW + GW2 + GB
    d = "M 92 100 C 74 104 62 116 56 132 L 62 133 L 64 141 L 70 137 L 75 143 L 79 135 C 81 122 86 110 94 104 Z"
    w = P(d, gfill("gw2"), 4)
    w += LN("M 90 102 C 76 108 64 118 58 130", K2, 4.4) + LN("M 90 102 C 76 108 64 118 58 130", RIM, 1.6, .9)
    w += LN("M 62 133 L 64 141 L 70 137 L 75 143 L 79 135", F1, 2.2, .9)
    w += P("M 90 102 L 82 92 L 96 99 Z", gfill("gb"), 2.2)
    return s + w + mirror(w, 128)

def wing_frame(a):
    body, edge = wings(a)
    return edgefade(edge + '<g filter="url(#cel)">%s</g>' % body)

# ================================================================ shoulders: dragonscale spaulders (body space)
def spaulder_dome():
    cx, cy = SH_C
    return "M %d %d C %d %d %d %d %d %d C %d %d %d %d %d %d C %d %d %d %d %d %d Z" % (
        cx + 30, cy + 12, cx + 32, cy - 18, cx + 8, cy - 32, cx - 16, cy - 30,
        cx - 44, cy - 28, cx - 56, cy - 4, cx - 50, cy + 18, cx - 32, cy + 34, cx + 6, cy + 30, cx + 30, cy + 12)

def spaulder():
    cx, cy = SH_C
    s = GK + GB
    f = lambda p: (cx + p[0], cy + p[1])
    # two hooked dragon claws curving out from the pauldron
    s += bhorn(f((-50, 2)), f((-46, -14)), f((-62, 8)), f((-58, -8)), f((-60, 0)), rings=1, ink=3.8, tipfrom=0.7)
    s += bhorn(f((-34, -24)), f((-20, -30)), f((-50, -36)), f((-30, -42)), f((-52, -50)), rings=1, ink=3.6, tipfrom=0.7)
    dome = spaulder_dome()
    s += gloss(dome, warm=WARM, k=(4, 4.6), ink=0)
    s += '<clipPath id="onypaul"><path d="%s"/></clipPath>' % dome
    s += dscales(cx - 60, cy - 36, cx + 34, cy + 32, 8, fill="none", rim="#3a3050", clip="onypaul")
    s += LN("M %d %d C %d %d %d %d %d %d" % (cx - 46, cy - 10, cx - 38, cy - 24, cx - 18, cy - 30, cx + 4, cy - 26), RIM2, 2.8)
    s += LN("M %d %d C %d %d %d %d" % (cx - 40, cy - 16, cx - 32, cy - 22, cx - 20, cy - 25), GLOSS, 2.6, .7)
    # bone rim with fangs and a molten core
    hem = "M %d %d C %d %d %d %d %d %d" % (cx - 50, cy + 18, cx - 34, cy + 36, cx + 4, cy + 34, cx + 30, cy + 12)
    s += LN(hem, INK, 10) + LN(hem, BONE2, 6)
    for t in (0.16, 0.38, 0.6, 0.82):
        x, y = cub((cx - 50, cy + 18), (cx - 34, cy + 36), (cx + 4, cy + 34), (cx + 30, cy + 12), t)
        s += fang(x, y + 1, 9, 3)
    # a molten seam between the scales
    s += LN("M %d %d C %d %d %d %d %d %d" % (cx - 44, cy + 8, cx - 28, cy + 2, cx - 10, cy + 6, cx + 14, cy - 4), "#2a0a06", 5) + LN("M %d %d C %d %d %d %d %d %d" % (cx - 44, cy + 8, cx - 28, cy + 2, cx - 10, cy + 6, cx + 14, cy - 4), F1, 2.4)
    s += P(dome, "none", 5)
    return BOTH(s)

def spaulder_glow():
    cx, cy = SH_C
    d = "M %d %d C %d %d %d %d %d %d" % (cx - 44, cy + 8, cx - 28, cy + 2, cx - 10, cy + 6, cx + 14, cy - 4)
    return BOTH(blur(LN(d, F1, 7), 3) + LN(d, F3, 2))

def spaulder_rims():
    cx, cy = SH_C
    return BOTH('<clipPath id="onypaulm"><path d="%s"/></clipPath>' % spaulder_dome()
                + dscales(cx - 60, cy - 36, cx + 34, cy + 32, 8, clip="onypaulm", rims_only=True, rimw=2.4)
                + LN("M %d %d C %d %d %d %d %d %d" % (cx - 46, cy - 10, cx - 38, cy - 24, cx - 18, cy - 30, cx + 4, cy - 26), "#ffffff", 4))

# ================================================================ chest: dragonscale with molten belly plates
PLATES = [(126, 24, 14), (142, 25, 14), (158, 25, 14), (174, 24, 14), (190, 21, 13)]
def chest():
    s = GK + P(BODY_OUT, gfill("gk"), 5)
    s += dscales(54, 108, 206, 216, 8.5, fill="none", rim="#3a2f52", clip="chestclip")
    # the belly plates down the middle, dark seams between them that glow faintly
    s += P("M 104 124 L 152 124 L 148 208 L 108 208 Z", "#3a0c08", 0)
    for y, hw, h in PLATES:
        d = "M %d %d L %d %d C %d %d %d %d %d %d C %d %d %d %d %d %d Z" % (
            128 - hw, y, 128 + hw, y, 128 + hw + 1, y + h * 0.7, 128 + hw * 0.5, y + h + 1, 128, y + h + 1,
            128 - hw * 0.5, y + h + 1, 128 - hw - 1, y + h * 0.7, 128 - hw, y)
        s += P(d, "#2a2136", 3)
        s += LN("M %d %d Q %d %d %d %d" % (128 - hw + 5, y + 4, 128, y + 2, 128 + hw - 5, y + 4), SHEEN, 2.2, .9)
    # rim light down the sides of the breastplate
    s += LN("M 74 122 Q 58 160 62 210", RIM, 2.4, .8) + LN("M 182 122 Q 198 160 194 210", RIM, 2.4, .5)
    # collar of fangs at the neck
    for dx in (-36, -24, -12, 12, 24, 36):
        s += fang(128 + dx, 120 + abs(dx) * -0.08, 8 - abs(dx) * 0.06, 2.8)
    s += P(BODY_OUT, "none", 5)
    return s

def chest_rims():
    return dscales(54, 108, 206, 216, 8.5, clip="chestclip", rims_only=True, rimw=2.4)

def chest_glow():
    s = ""
    for y, hw, h in PLATES:
        s += LN("M %d %d Q %d %d %d %d" % (128 - hw + 2, y + h - 1, 128, y + h + 4, 128 + hw - 2, y + h - 1), F1, 4)
    return blur(s, 2.5) + blur(P("M 108 126 L 148 126 L 144 206 L 112 206 Z", F1, 0), 6)

# ================================================================ weapon: Broodfang Reaver (right paw, held out wide)
# gripped at the outer edge of the paw and leaning out, so the haft passes outside her jaw and the blade,
# a great curved fang of bone with a molten edge, stands out over the right spaulder
GRIP = 'transform="rotate(-14) translate(32 6) rotate(10)"'
HAFT_TOP = -116
BLADE = ("M 4 -116 C 18 -130 32 -122 34 -98 C 28 -86 26 -68 30 -48 C 22 -54 16 -50 13 -42 "
         "C 10 -48 7 -52 4 -50 Z")
EDGE = [((34, -98), (28, -86), (26, -68), (30, -48)), ((30, -48), (22, -54), (16, -50), (13, -42))]
def HOLD(s): return '<g %s>%s</g>' % (GRIP, s)
def axe():
    s = GB
    # haft: black, bound in bone
    s += RC(-5.5, HAFT_TOP, 11, 150, K2, 4, 4)
    s += LN("M -2 %d L -2 30" % (HAFT_TOP + 8), SHEEN, 1.6, .8)
    for yy in (-30, -14, 8): s += RC(-7.5, yy, 15, 7, gfill("gb"), 3, 2.6)
    s += P("M -7 34 L 0 46 L 7 34 Z", gfill("gb"), 2.6)
    # the blade: polished bone, a black spine, its whole outer edge molten
    s += P(BLADE, gfill("gb"), 4.5)
    s += P("M 4 -116 C 13 -125 23 -126 29 -118 C 20 -112 12 -104 4 -96 Z", K1, 0)
    for a_, b_ in (((10, -98), (26, -94)), ((10, -82), (24, -76)), ((10, -66), (22, -60))):
        s += LN("M %d %d L %d %d" % (a_ + b_), BONED, 2.2)
    for e in EDGE:
        dd = "M %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f" % (e[0] + e[1] + e[2] + e[3])
        s += LN(dd, F1, 8) + LN(dd, F3, 3.4) + LN(dd, F4, 1.4)
    s += P(BLADE, "none", 4.5)
    # a back spike and the fang spike on top
    s += bhorn((-4, -104), (-4, -86), (-24, -104), (-14, -92), (-32, -86), rings=0, ink=3.2)
    s += bhorn((-6, HAFT_TOP + 2), (6, HAFT_TOP + 2), (-8, HAFT_TOP - 16), (6, HAFT_TOP - 14), (-2, HAFT_TOP - 30), rings=1, ink=3.4)
    # the socket: a black claw grip
    s += RC(-10, HAFT_TOP - 4, 20, 50, K1, 5, 4)
    s += LN("M -4 %d L -4 %d" % (HAFT_TOP + 2, HAFT_TOP + 40), RIM, 1.8, .8)
    return RHAND(HOLD(s))

def axe_glow():
    s = ""
    for e in EDGE: s += LN("M %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f" % (e[0] + e[1] + e[2] + e[3]), F2, 10)
    return edgefade(RHAND(HOLD(blur(s, 3))))

def axe_flames(rnd, k):
    s = ""
    for t in (0.05, 0.35, 0.65, 0.95):
        x, y = cub(*(EDGE[0] + (t,)))
        s += flame(x - 2, y + 4, 20 * (0.7 + rnd.random() * 0.6), 4.6, lean=rnd.uniform(-8, -1), ink=2.4)
    x, y = cub(*(EDGE[1] + (0.5,)))
    s += flame(x, y + 4, 13 * (0.7 + rnd.random() * 0.6), 4.4, lean=rnd.uniform(-2, 4), ink=2.4)
    return edgefade(RHAND(HOLD(s)))

# ================================================================ aura: a sea of dragonfire around the cat
def tongue(x, y, h, w, lean, curl, ink=3.0, cols=FIRE_COLS):
    """a tall tongue of fire: wide at the ground, an S-bend, the tip curling over by curl"""
    out = ""
    for k, (s, col) in enumerate(zip((1.0, 0.74, 0.5, 0.28), cols)):
        hh, ww = h * s, w * s
        by = y - h * (1 - s) * 0.12
        tx, ty = x + lean * s + curl * s, by - hh
        d = ("M %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f "
             "C %.1f %.1f %.1f %.1f %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
                 x - ww, by,
                 x - ww * 1.3, by - hh * 0.3, x + lean * s * 0.4 - ww * 0.9, by - hh * 0.5, x + lean * s * 0.6 - ww * 0.5, by - hh * 0.7,
                 x + lean * s * 0.8 - ww * 0.2, by - hh * 0.85, tx - curl * s * 0.6, ty + hh * 0.08, tx, ty,
                 tx + curl * s * 0.1, ty + hh * 0.18, x + lean * s * 0.7 + ww * 0.5, by - hh * 0.6, x + lean * s * 0.5 + ww * 0.7, by - hh * 0.45,
                 x + lean * s * 0.3 + ww * 1.0, by - hh * 0.3, x + ww * 1.2, by - hh * 0.12, x + ww, by,
                 x, by + ww * 0.6, x - ww, by))
        out += P(d, col, ink if k == 0 else 0)
    return out

# ---- Deep Breath: her fire rolls up both sides of the cat from behind, in a four-frame life: it surges
# up from the ground, swells, rolls over at the top in a curling crest with embers, then the crest breaks
# off as a fireball that goes up in smoke while the next surge starts low. The two sides run half a cycle
# apart, so one side roars while the other gathers.
PLUME = [(48, 236), (34, 212), (24, 182), (20, 150), (22, 124), (32, 104), (46, 92)]
def stream(pts, w0, w1, wob, rnd, ph):
    """a flame ribbon along pts, w0 wide at the start to w1 at the end, wobbling edges"""
    n = len(pts)
    nm = normals(pts)
    L, R = [], []
    for i, ((x, y), (nx, ny, tx, ty)) in enumerate(zip(pts, nm)):
        t = i / float(max(1, n - 1))
        w = (w0 + (w1 - w0) * t) / 2.0
        wl = w * (1 + wob * math.sin(i * 1.7 + ph + rnd.uniform(-.3, .3)))
        wr = w * (1 + wob * math.sin(i * 2.1 + ph * 1.3 + 1.7 + rnd.uniform(-.3, .3)))
        L.append((x + nx * wl, y + ny * wl)); R.append((x - nx * wr, y - ny * wr))
    return pts_d(smooth(L, 2) + smooth(R, 2)[::-1], True)

def fireball(x, y, r, rnd, ink=3.0):
    """a round puff of fire with licking edges"""
    s = ""
    for k, (sc, col) in enumerate(zip((1.0, 0.76, 0.52, 0.28), (F1, F2, F3, F4))):
        pts = []
        for i in range(14):
            a = i / 14.0 * 2 * math.pi
            rr = r * sc * (1 + (0.22 if i % 2 == 0 else -0.05) * (1 if k == 0 else 0.5) + rnd.uniform(-0.06, 0.06))
            pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr - (r * sc * 0.35 if math.sin(a) < -0.3 else 0)))
        s += P(pts_d(smooth(pts + [pts[0]], 2), True), col, ink if k == 0 else 0)
    return s

def puff(x, y, r, rnd, col=SMOKE_C, op=0.9):
    s = ""
    for i in range(6):
        a = i / 6.0 * 2 * math.pi + rnd.uniform(-.3, .3)
        s += '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" opacity="%.2f"/>' % (x + math.cos(a) * r * 0.55, y + math.sin(a) * r * 0.45, r * rnd.uniform(0.5, 0.7), col, op)
    return blur(s, 1.5)

def fire_ribbon(pts, w0, w1, rnd, ph, wob=0.16):
    s = blur(P(stream(pts, w0 * 1.25, w1 * 1.25, 0.1, rnd, ph), F2, 0), 5)
    for col, sc in ((F1, 1.0), (F2, 0.74), (F3, 0.48), (F4, 0.22)):
        s += P(stream(pts, w0 * sc, w1 * sc, wob, rnd, ph), col, 3 if col == F1 else 0)
    return s

def plume_side(rnd, k):
    pts = smooth(PLUME, 6)
    n = len(pts)
    s = ""
    if k == 0:      # a low surge from the ground
        part = pts[: int(n * 0.36)]
        s += fire_ribbon(part, 34, 16, rnd, 0.0)
    elif k == 1:    # swelling up the side
        part = pts[: int(n * 0.7)]
        s += fire_ribbon(part, 36, 22, rnd, 1.0)
        e = part[-1]
        s += fireball(e[0] + 2, e[1], 13, rnd)
    elif k == 2:    # rolling over at the top: the whole plume, a curling crest, embers flying
        s += fire_ribbon(pts, 38, 24, rnd, 2.0, wob=0.2)
        e = pts[-1]
        s += fireball(e[0], e[1] - 2, 17, rnd)
        for _ in range(6):
            i = rnd.randrange(n // 2, n)
            s += CI(pts[i][0] + rnd.uniform(-16, 16), pts[i][1] + rnd.uniform(-18, 6), rnd.uniform(1.4, 2.4), F3, 0)
    else:           # the crest breaks off as a fireball and goes up in smoke; the next surge starts low
        part = pts[: int(n * 0.22)]
        s += fire_ribbon(part, 30, 18, rnd, 3.0)
        tail = pts[int(n * 0.55): int(n * 0.85)]
        for col, sc in ((F1, 1.0), (F2, 0.55)):
            s += P(stream(tail, 6 * sc, 16 * sc, 0.25, rnd, 3.0), col, 2.4 if col == F1 else 0)
        e = pts[-1]
        s += puff(e[0] + 2, e[1] - 16, 20, rnd) + fireball(e[0] + 2, e[1] - 10, 10, rnd, ink=2.4)
        for _ in range(7):
            s += CI(e[0] + rnd.uniform(-20, 20), e[1] + rnd.uniform(-36, 4), rnd.uniform(1.2, 2.2), F3, 0)
    return s

def deep_breath(rnd, k):
    """frame k: the left plume at phase k, the right one half a cycle on"""
    left = plume_side(rnd, k)
    right = plume_side(random.Random(rnd.random()), (k + 2) % 4)
    return left + mirror(right, 128)

# behind the cat: (x, height, width) of each tongue, tallest at the sides, varied, tilting outwards
WALL = [(40, 70, 15), (62, 56, 13), (86, 44, 12), (110, 32, 11), (146, 36, 11), (170, 48, 12), (194, 60, 13), (216, 74, 15)]
def firewall(rnd, k):
    s = blur('<ellipse cx="128" cy="212" rx="118" ry="16" fill="%s" opacity=".85"/>' % F1, 6)
    s += blur('<ellipse cx="128" cy="216" rx="90" ry="9" fill="%s" opacity=".9"/>' % F3, 5)
    s += blur('<ellipse cx="128" cy="180" rx="124" ry="64" fill="%s" opacity=".3"/>' % F1, 14)
    ph = k * math.pi / 2
    for i, (x, h, w) in enumerate(WALL):
        sx = 1 if x > 128 else -1
        hh = h * (0.86 + 0.16 * math.sin(ph + i * 1.9)) * rnd.uniform(0.94, 1.06)
        s += tongue(x + rnd.uniform(-2, 2), 224, hh, w, lean=sx * rnd.uniform(4, 14), curl=sx * rnd.uniform(6, 16), ink=3)
    s += deep_breath(rnd, k)
    return edgefade(s)

def groundfire(rnd, k):
    """in front: a low, ragged lip of flames along the ground, licking higher at the sides"""
    s = ""
    for x, hmax in ((22, 46), (36, 30), (220, 30), (234, 46)):
        h = hmax * rnd.uniform(0.75, 1.1)
        sx = 1 if x > 128 else -1
        s += tongue(x + rnd.uniform(-2, 2), 234, h, 8 + h * 0.1, lean=sx * rnd.uniform(2, 8), curl=sx * rnd.uniform(3, 8), ink=2.6)
    # clusters of flames along the front, big and small, leaning out from the middle, each frame different
    for x, h0 in ((48, 30), (60, 14), (72, 20), (94, 12), (112, 24), (126, 10), (142, 18), (162, 12), (184, 26), (198, 14), (210, 22)):
        h = h0 * (0.75 + 0.5 * abs(math.sin(x * 0.37 + k * 2.1))) * rnd.uniform(0.9, 1.1)
        sx = 1 if x > 128 else -1
        s += flame(x + rnd.uniform(-3, 3), 236 - rnd.uniform(0, 4), h, 4.5 + h * 0.16, lean=sx * rnd.uniform(0, 7) + rnd.uniform(-2, 2), ink=2.4)
    return edgefade(s)

def A(part): return "onyxia_" + part

FIRE_P = {"kind": "particles", "sprite": "a_ember", "blend": "ADD", "color": [1.0, 0.75, 0.3], "color2": [1.0, 0.25, 0.05]}
SMOKE = {"kind": "particles", "sprite": "a_wisp", "color": [0.36, 0.28, 0.44], "color2": [0.14, 0.11, 0.18], "alpha": 0.75}
BEAT = [8, 0, -8]

SET = {
    "key": "onyxia", "name": "Onyxia's Brood", "realRaid": "ony", "lua": "OnyxiasBrood", "file": "onyxias_brood",
    "about": "Onyxia's Brood set: Onyxia's head worn as a helm, her wings, dragonscale spaulders and a sea of dragonfire, given whole for killing Onyxia in WoW.",
    "preview_fur": "fur_cream",
    "pieces": [
        {"id": "set_onyxia_helm", "slot": "head", "kind": "head", "art": A("helm"), "name": "Head of Onyxia", "rarity": 5,
         "icon": "INV_Misc_Head_Dragon_Black", "boss": "Onyxia", "word": "helm",
         "svg": helm(), "layers": dict(eye=helm_eyes(), mouth=helm_maw(), shine=helm_shine()),
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("helm"), "shine"), "scale": 170, "vx": 34, "vy": 10, "color": [0.8, 0.7, 1.0], "blend": "ADD", "alpha": 0.25},
             {"kind": "pulse", "key": K(A("helm"), "eye"), "a": [0.4, 1.0], "speed": 1.8, "blend": "ADD"},
             {"kind": "pulse", "key": K(A("helm"), "mouth"), "a": [0.35, 1.0], "speed": 2.6, "blend": "ADD", "flicker": True},
             dict(SMOKE, n=4, box=[220, 148, 292, 160], vx=[-10, 10], vy=[-44, -26], life=[1.2, 1.9], size=[16, 28], sway=6, grow=1.8, at="front"),
         ]},
        {"id": "set_onyxia_shoulders", "slot": "shoulder", "kind": "shoulder", "art": A("shoulders"), "name": "Broodmother's Claw Spaulders", "rarity": 4,
         "icon": "INV_Shoulder_18", "boss": "Onyxia", "word": "shoulders",
         "svg": spaulder(), "layers": {"rims": spaulder_rims(), "glow": spaulder_glow()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("shoulders"), "rims"), "scale": 140, "vx": 30, "vy": 12, "color": [0.75, 0.6, 1.0], "blend": "ADD", "alpha": 0.8},
             {"kind": "pulse", "key": K(A("shoulders"), "glow"), "a": [0.3, 1.0], "speed": 1.8, "blend": "ADD"},
         ]},
        {"id": "set_onyxia_chest", "slot": "chest", "kind": "chest", "art": A("chest"), "name": "Onyxia Scale Breastplate", "rarity": 4,
         "icon": "INV_Chest_Leather_03", "boss": "Onyxia", "word": "chest",
         "svg": chest(), "layers": {"rims": chest_rims(), "glow": chest_glow()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("chest"), "rims"), "scale": 150, "vx": -26, "vy": 14, "color": [0.75, 0.6, 1.0], "blend": "ADD", "alpha": 0.7},
             {"kind": "pulse", "key": K(A("chest"), "glow"), "a": [0.35, 0.95], "speed": 1.4, "blend": "ADD"},
         ]},
        {"id": "set_onyxia_cape", "slot": "back", "kind": "back", "art": A("cape"), "name": "Wings of the Broodmother", "rarity": 5,
         "icon": "INV_Misc_Cape_05", "boss": "Onyxia", "word": "wings",
         "svg": wings_folded(), "layers": {"w%d" % (i + 1): wing_frame(a) for i, a in enumerate(BEAT)},
         "anim": [
             {"kind": "flip", "keys": [K(A("cape"), "w1"), K(A("cape"), "w2"), K(A("cape"), "w3"), K(A("cape"), "w2")], "fps": 5},
         ]},
        {"id": "set_onyxia_axe", "slot": "main", "kind": "weapon", "art": A("axe"), "name": "Broodfang Reaver", "rarity": 5,
         "icon": "INV_Axe_09", "boss": "Onyxia", "word": "axe",
         "svg": axe(), "layers": dict(frames(3, axe_flames), edge=axe_glow()),
         "anim": [
             {"kind": "flip", "keys": [K(A("axe"), "fl%d" % i) for i in range(1, 4)], "fps": 9},
             {"kind": "pulse", "key": K(A("axe"), "edge"), "a": [0.35, 1.0], "speed": 2.6, "blend": "ADD"},
         ]},
        {"id": "set_onyxia_aura", "slot": "effect", "kind": "effect", "art": A("aura"), "name": "Onyxia's Deep Breath", "rarity": 5,
         "icon": "Spell_Fire_Fire", "boss": "Onyxia", "word": "aura", "glow": (1.0, 0.45, 0.12), "glow_shape": "ground",
         "fx": {"layer": "back", "anim": "flicker"},
         "layers": dict(frames(4, firewall), **frames(3, groundfire, seed=2000, name="gf")),
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [1.0, 0.42, 0.12], "a": [0.45, 0.85], "speed": 1.6, "blend": "ADD", "at": "behind"},
             {"kind": "flip", "keys": [K(A("aura"), "fl%d" % i) for i in range(1, 5)], "fps": 6, "at": "behind"},
             {"kind": "flip", "keys": [K(A("aura"), "gf%d" % i) for i in range(1, 4)], "fps": 10, "at": "front"},
             dict(FIRE_P, n=8, box=[20, 300, 492, 470], vx=[-14, 14], vy=[-120, -60], life=[0.9, 1.6], size=[10, 18], sway=10, at="front"),
             dict(SMOKE, n=5, box=[20, 60, 492, 300], vx=[-10, 10], vy=[-36, -18], life=[2.0, 3.0], size=[40, 64], sway=10, grow=1.6, at="behind"),
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
