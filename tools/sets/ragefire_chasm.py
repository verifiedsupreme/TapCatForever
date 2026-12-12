"""Ragefire Chasm set (1.8.0): the Searing Blade cult's den under Orgrimmar. Not a fire lord's regalia
(that is Molten Core): crude and occult, jagged basalt lashed on with leather thongs, the cult's crimson
leathers, curved sickle blades, trogg bone fetishes, and Taragaman's demon horns and hungry maw. The cult's
sigil, a sickle blade in a ring of three flame-licks, is stitched or burnt into several pieces.
Its own effect: cooling drips. Magma drips off the horns, blades and hems, falls white-orange and cools to
grey stone as it falls. The whole set comes from finishing Ragefire Chasm in WoW.
  python3 tools/sets/ragefire_chasm.py            -> Art/v/k_rfc_*.tga, Art/rfc_*.tga, Sets/RagefireChasm.lua
  python3 tools/set_preview.py tools/sets/ragefire_chasm.py <out>   -> animated preview
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: cave basalt, trogg stone, cult crimson, leather, bone, magma
BASALT, BASALT2, TROGG = "#2b2426", "#4a3c3a", "#7a6a5c"
CULT, CULT_DK, LEATHER, BONE = "#a8202c", "#5e1218", "#5a3a26", "#e6d6b0"
MAGMA, HOT, CORE, COOLED = "#ff6a1a", "#ffc23a", "#fff0b8", "#514846"
BASALT3 = "#6a5a56"     # a lit basalt edge
FACET = "#8a7a72"       # the sunlit top facet of a basalt chunk
LEATHER2 = "#7a5034"    # lit leather
BONE2 = "#bfa882"       # bone in shadow
STEEL = "#3a3436"       # dark basalt-steel

# the drip: white-orange when it leaves, grey stone when it lands (BLEND, so it ends as an opaque pebble):
# the colour is grey by 60% of its life (ease) and it stays opaque to 90% (fade), so the pebble shows
DRIP_HOT, DRIP_COLD = [1.0, 0.78, 0.4], [0.56, 0.52, 0.5]
def drip(sprite_key, box, n=2, vy=(45, 90), life=(0.8, 1.4), size=(22, 30), at="front"):
    L = {"kind": "particles", "sprite": sprite_key, "n": n, "box": box, "vx": [-3, 3], "vy": list(vy), "life": list(life),
         "size": list(size), "sway": 0, "color": DRIP_HOT, "color2": DRIP_COLD, "fade": [0.1, 0.9], "ease": 0.6, "blend": "BLEND"}
    if at: L["at"] = at
    return L

# ---------------------------------------------------------------- shared helpers
WIDEBLUR = ('<defs><filter id="wblur" filterUnits="userSpaceOnUse" x="-400" y="-400" width="1100" height="1100">'
            '<feGaussianBlur stdDeviation="4"/></filter></defs>')
def blur(s): return WIDEBLUR + '<g filter="url(#wblur)">%s</g>' % s

def sprite(inner, S=32):
    """a small particle sprite: the drawing centred in an exact S x S box (faint corner dots fix the crop)"""
    dots = '<rect x="2" y="2" width="1" height="1" fill="#fff" opacity=".03"/><rect x="%d" y="%d" width="1" height="1" fill="#fff" opacity=".03"/>' % (1 + S, 1 + S)
    return '<g transform="translate(%.1f %.1f)">%s</g>%s' % (2 + S / 2.0, 2 + S / 2.0, inner, dots)

def drop_sprite():
    """the falling drip: a white teardrop with an ink outline and a small highlight (tinted by the particle colour)"""
    d = "M 0 -14 C 3 -7 10 -1 10 5 A 10 10 0 0 1 -10 5 C -10 -1 -3 -7 0 -14 Z"
    shade = "M 7.5 1 A 8 8 0 0 1 -2 12.5 A 9 9 0 0 0 7.5 1 Z"
    return sprite(P(d, "#ffffff", 2.4) + '<path d="%s" fill="#bdbdbd"/>' % shade + EL(-4, 2.5, 2.4, 3.8, "#ffffff", 0, 20))

# 512-canvas points for particle boxes: head space, body space and the right paw
def hc(x, y): return [round(2 * (128 + (x - 128) * 0.8)), round(2 * (16 + (y - 28) * 0.8 + 16))]
def bc(x, y): return [round(2 * x), round(2 * (y + 16))]
def rc(x, y):
    a = math.radians(14)
    return bc(166 + x * math.cos(a) - y * math.sin(a), 200 + x * math.sin(a) + y * math.cos(a))
def around(p, rx, ry=None):
    ry = rx if ry is None else ry
    return [p[0] - rx, p[1] - ry, p[0] + rx, p[1] + ry]
def mirror512(b): return [512 - b[2], b[1], 512 - b[0], b[3]]

def bez(p0, p1, p2, p3, t):
    u = 1 - t
    return (u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
            u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1])

def ribbon(ctrl, width, n=24):
    """a tapering shape along a cubic centreline: returns (outline path, left edge, right edge, centre points)"""
    pts = [bez(*ctrl, t=k / float(n)) for k in range(n + 1)]
    L, R = [], []
    for k, (x, y) in enumerate(pts):
        a, b = pts[max(0, k - 1)], pts[min(n, k + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        m = math.hypot(dx, dy) or 1
        nx, ny = -dy / m, dx / m
        w = width(k / float(n))
        L.append((x + nx * w, y + ny * w)); R.append((x - nx * w, y - ny * w))
    d = "M " + " L ".join("%.1f %.1f" % p for p in L + R[::-1]) + " Z"
    return d, L, R, pts

def poly(pts, close=True):
    return "M " + " L ".join("%.1f %.1f" % p for p in pts) + (" Z" if close else "")

def rot(p, a, c=(0, 0)):
    a = math.radians(a)
    x, y = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a))

# ---------------------------------------------------------------- the Searing Blade sigil
def sigil_parts(cx, cy, r):
    """the cult's sigil: three flame-licks round a ring, a crescent sickle blade inside. Returns path strings"""
    flames = []
    for i in range(3):
        a = -90 + i * 120
        # a flame-lick standing on the ring, its tip curling clockwise
        base = [(-0.34, 0), (-0.30, -0.32), (0.05, -0.55), (0.30, -0.86), (0.18, -0.48), (0.34, 0)]
        pts = []
        for bx, by in base:
            px, py = bx * r, -0.62 * r + by * r          # standing up from the ring (ring radius 0.62 r)
            pts.append(rot((px, py), a + 90))
        p = [(cx + x, cy + y) for x, y in pts]
        d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (p[0] + p[1] + p[2] + p[3] + p[4] + p[5])
        flames.append(d)
    ring = "M %.1f %.1f A %.1f %.1f 0 1 1 %.1f %.1f A %.1f %.1f 0 1 1 %.1f %.1f" % (
        cx - 0.62 * r, cy, 0.62 * r, 0.62 * r, cx + 0.62 * r, cy, 0.62 * r, 0.62 * r, cx - 0.62 * r, cy)
    s = r / 1.0
    sick = "M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
        cx + 0.26 * s, cy - 0.40 * s, cx - 0.52 * s, cy - 0.30 * s, cx - 0.10 * s, cy + 0.30 * s,
        cx + 0.02 * s, cy + 0.26 * s, cx - 0.26 * s, cy - 0.16 * s, cx + 0.26 * s, cy - 0.40 * s)
    handle = "M %.1f %.1f L %.1f %.1f" % (cx - 0.04 * s, cy + 0.28 * s, cx + 0.10 * s, cy + 0.46 * s)
    return flames, ring, sick, handle

def sigil_stitched(cx, cy, r, ink=2.2):
    """embroidered: bright flames, a bone ring and a bone sickle"""
    flames, ring, sick, handle = sigil_parts(cx, cy, r)
    s = LN(ring, INK, 4.2) + LN(ring, BONE, 2)
    s += "".join(P(f, MAGMA, ink) for f in flames)
    s += LN(handle, INK, 4) + LN(handle, LEATHER2, 2)
    s += P(sick, BONE, ink)
    return s

def sigil_lines(cx, cy, r, col, w):
    flames, ring, sick, handle = sigil_parts(cx, cy, r)
    return LN(ring, col, w) + "".join(LN(f, col, w) for f in flames) + LN(sick, col, w) + LN(handle, col, w)

# ---------------------------------------------------------------- helm (head space): Taragaman's horns
HORN = ((86, 86), (32, 88), (0, 46), (28, -4))       # cubic centreline, base hidden under the band end
def horn_w(t): return 1.4 + 21 * (1 - t) ** 0.8
RIDGES = (0.16, 0.31, 0.45, 0.58)
def horn_shape():
    return ribbon(HORN, horn_w, 40)

def horn_cracks():
    """zig-zag cracks over the top third of the horn"""
    _, L, R, pts = horn_shape()
    out = []
    n = len(pts) - 1
    for side, off in ((0, 0.25), (1, -0.3)):
        path = []
        for k in range(int(n * 0.66), int(n * 0.95) + 1, 2):
            x, y = pts[k]
            lx, ly = L[k]; rx, ry = R[k]
            j = off + (0.32 if (k // 2) % 2 else -0.22)
            path.append((x + (lx - x) * j, y + (ly - y) * j))
        out.append(poly(path, False))
    # a few short branches
    for k in (int(n * 0.72), int(n * 0.82)):
        x, y = pts[k]; lx, ly = L[k]
        out.append("M %.1f %.1f L %.1f %.1f" % (x, y, x + (lx - x) * 0.85, y + (ly - y) * 0.85 - 2))
    return out

def horn():
    d, L, R, pts = horn_shape()
    n = len(pts) - 1
    s = P(d, BASALT2, 5)
    # lit inner side and a dark outer side
    s += LN(poly([((L[k][0] * 2 + pts[k][0]) / 3, (L[k][1] * 2 + pts[k][1]) / 3) for k in range(2, int(n * 0.92))], False), BASALT3, 3)
    # the magma-dipped top third: dark red under the cracks
    k0 = int(n * 0.64)
    top = poly(L[k0:] + R[k0:][::-1])
    s += P(top, CULT_DK, 0)
    for c in horn_cracks(): s += LN(c, BASALT, 4) + LN(c, MAGMA, 2)
    # four bone ridge rings
    for t in RIDGES:
        k = int(round(t * n))
        a, b = L[k], R[k]
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        # bowed a little toward the tip
        tx, ty = pts[min(n, k + 2)]
        cxp, cyp = mx + (tx - mx) * 1.1, my + (ty - my) * 1.1
        ring = "M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (a[0], a[1], cxp, cyp, b[0], b[1])
        s += LN(ring, INK, 8) + LN(ring, BONE, 4.5)
    s += P(d, "none", 5)
    return s

def horn_veins():
    """the glowing cracks, clipped to the horn so the bloom never spills over its ink outline"""
    s = ""
    for c in horn_cracks(): s += blur(LN(c, MAGMA, 5)) + LN(c, HOT, 2.6) + LN(c, CORE, 1.2)
    d = horn_shape()[0]
    return '<defs><clipPath id="rfchorn"><path d="%s"/></clipPath></defs><g clip-path="url(#rfchorn)">%s</g>' % (d, s)

def band_edges(x):
    k = ((x - 128) / 72.0) ** 2
    return 60 + 9 * k, 89 + 8 * k

# the band is five big basalt chunks lashed together: flat-topped facets of uneven height, a deep notch
# at each join (the crimson cloth wraps sit over two of the joins)
BAND_JOINS = (54, 84, 110, 146, 172, 202)
BAND_RISE = ((5, 8), (9, 6), (7, 7), (6, 9), (8, 5))
def band_chunks():
    """(left top, right top) of each chunk's flat facet"""
    out = []
    for (x0, x1), (h0, h1) in zip(zip(BAND_JOINS, BAND_JOINS[1:]), BAND_RISE):
        out.append(((x0 + 7, band_edges(x0 + 7)[0] - h0), (x1 - 7, band_edges(x1 - 7)[0] - h1)))
    return out

def brow_band():
    top = [(BAND_JOINS[0], band_edges(BAND_JOINS[0])[0] + 2)]
    for i, (a, b) in enumerate(band_chunks()):
        top += [a, b]
        x = BAND_JOINS[i + 1]
        top.append((x, band_edges(x)[0] + (2 if i == len(BAND_RISE) - 1 else 7)))
    xs = list(range(54, 203, 9)) + [202]
    bot = [(x, band_edges(x)[1] + (2 if i % 2 else 0)) for i, x in enumerate(xs)][::-1]
    return poly(top + bot)

MAW = "M 100 72 L 109 58 L 119 64 L 128 55 L 137 64 L 147 58 L 156 72 L 152 92 L 128 102 L 104 92 Z"
# a tall open mouth (y 70-94) with a dark throat
MOUTH = "M 106 82 Q 128 58 150 82 Q 128 106 106 82 Z"
def mouth_top(x): return 70 + 12 * ((x - 128) / 22.0) ** 2
def mouth_bot(x): return 94 - 12 * ((x - 128) / 22.0) ** 2
def fangs():
    """three long top fangs and three bottom ones, bone with an ink outline (they read even when the glow is dim)"""
    s = ""
    for x, L in ((116, 10), (128, 11), (140, 10)):
        y = mouth_top(x) - 1
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - 3.6, y, x, y + L, x + 3.6, y), BONE, 1.8)
    for x, L in ((120, 9), (128, 9), (136, 9)):
        y = mouth_bot(x) + 1
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - 3.2, y, x, y - L, x + 3.2, y), BONE, 1.8)
    return s

def throat(r):
    """the ember at the back of the throat (about 40% of the mouth), r scales it"""
    return (EL(128, 84, 9 * r, 6 * r, MAGMA, 0) + EL(128, 84.5, 5.5 * r, 3.6 * r, HOT, 0) + EL(128, 85, 2.6 * r, 1.7 * r, CORE, 0))

MAW_TF = '<g transform="translate(128 80) scale(1.15) translate(-128 -80)">%s</g>'
def maw_plate():
    return MAW_TF % maw_plate0()
def maw_plate0():
    s = P(MAW, BASALT, 4.5)
    s += LN("M 106 67 L 117 65 L 128 60 L 139 65 L 150 67", BASALT3, 2.2)
    # a dark throat, a small ember deep inside, then the fangs
    s += '<defs><clipPath id="rfcmaw0"><path d="%s"/></clipPath></defs>' % MOUTH
    s += P(MOUTH, BASALT, 0) + '<g clip-path="url(#rfcmaw0)">%s%s</g>' % (EL(128, 86, 15, 9, CULT_DK, 0), throat(0.8))
    s += LN(MOUTH, INK, 3.5)
    s += fangs()
    return s

def maw_frame(k):
    """the glow inside the open maw, a different shape each frame (it breathes)"""
    clip = '<defs><clipPath id="rfcmaw"><path d="%s"/></clipPath></defs>' % MOUTH
    shapes = EL(128, 86, 15, 9, CULT_DK, 0) + throat((0.8, 1.1, 0.95)[k])
    s = clip + P(MOUTH, BASALT, 0) + '<g clip-path="url(#rfcmaw)">%s</g>' % shapes
    s += LN(MOUTH, INK, 3.5) + fangs()
    return HEAD(MAW_TF % s)

def fetish():
    """a trogg-bone fetish hanging by the ear: a thong, a knuckle bone and a fang"""
    s = LN("M 56 96 Q 50 104 52 114", INK, 4) + LN("M 56 96 Q 50 104 52 114", LEATHER2, 2)
    s += P("M 44 113 Q 47 110 50 113 L 56 113 Q 59 110 62 113 Q 64 116 62 119 Q 59 122 56 119 L 50 119 Q 47 122 44 119 Q 42 116 44 113 Z", BONE, 2.4)
    s += LN("M 53 120 L 53 126", INK, 2.5)
    s += P("M 49 126 L 57 126 L 53 140 Z", BONE, 2.4)
    s += CI(53, 96, 4, CULT, 2.2)
    return s

def helm():
    one = horn() + fetish()
    s = one + mirror(one, 128)
    return HEAD(s + band_group())

def band_group():
    """the basalt brow band with its cloth wraps, thongs and the maw plate"""
    band = brow_band()
    s = P(band, BASALT2, 5)
    # a lit facet just inside each chunk's flat top, and a crack or two
    for (ax, ay), (bx, by) in band_chunks():
        # a hard-edged lit facet under the chunk's top edge (the house highlight lands on it as a lit rock rim),
        # closed off by a crisp shadow line
        s += P(poly([(ax + 1.5, ay + 2.5), (bx - 1.5, by + 2.5), (bx - 2.5, by + 7), (ax + 2.5, ay + 7)]), FACET, 0)
        s += LN("M %.1f %.1f L %.1f %.1f" % (ax + 2.5, ay + 7.5, bx - 2.5, by + 7.5), BASALT, 1.6)
        # the chamfered side facets of each chunk, in shadow, so the notches between them read
        s += LN("M %.1f %.1f L %.1f %.1f" % (ax + 1, ay + 3, ax - 3, ay + 9), BASALT, 1.8) + LN("M %.1f %.1f L %.1f %.1f" % (bx - 1, by + 3, bx + 3, by + 9), BASALT, 1.8)
    for x in (68, 188):
        t, b = band_edges(x)
        s += LN("M %.1f %.1f L %.1f %.1f L %.1f %.1f" % (x, t + 2, x + 4, (t + b) / 2, x - 2, b - 3), BASALT, 2.4)
    # crimson cult cloth wrapped round the band, with leather thongs
    for x in (84, 172):
        t, b = band_edges(x)
        sk = 6 if x < 128 else -6
        w = "M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - 9 - sk, t - 6, x + 7 - sk, t - 6, x + 9 + sk, b + 4, x - 7 + sk, b + 4)
        s += P(w, CULT, 3.5) + LN("M %.1f %.1f L %.1f %.1f" % (x - 2 - sk, t - 3, x + 2 + sk, b + 1), CULT_DK, 2.2)
    for x in (62, 194):
        t, b = band_edges(x)
        s += LN("M %.1f %.1f L %.1f %.1f M %.1f %.1f L %.1f %.1f" % (x - 5, t + 2, x + 5, b - 2, x + 5, t + 2, x - 5, b - 2), INK, 4.5)
        s += LN("M %.1f %.1f L %.1f %.1f M %.1f %.1f L %.1f %.1f" % (x - 5, t + 2, x + 5, b - 2, x + 5, t + 2, x - 5, b - 2), LEATHER2, 2.2)
    s += maw_plate()
    return s

def helm_band():
    """the band again without the house cel shading, laid over the main drawing: on a dark band the cel
    highlight turns the top edge's ink into a soft grey strip that reads as smoke or fur. Here the top
    edge stays crisp ink over a lit rock facet, with its own shadow along the bottom edge"""
    xs = list(range(58, 199, 6))
    shade = LN(poly([(x, band_edges(x)[1] - 4) for x in xs], False), BASALT, 3)
    return HEAD(band_group().replace(maw_plate(), shade + maw_plate()))

def helm_veins():
    return HEAD(horn_veins() + mirror(horn_veins(), 128))

HORN_TIP = bez(*HORN, t=0.97)

# ---------------------------------------------------------------- shoulders (body space): Jergosh's spaulders
# a short sickle laid along the cap rim: a bone handle on the cap, the blade reaching out past the
# shoulder and curving down, its tip about 30 degrees below level (nothing leans in behind the head)
def sickle_handle(cx, cy): return ((cx - 6, cy + 13), (cx - 30, cy + 9))
def sickle_ctrl(cx, cy):
    bx, by = cx - 30, cy + 9
    return ((bx, by), (bx - 9, by - 6), (bx - 19, by - 3), (bx - 25, by + 3))
def sickle_w(t): return 0.4 + 7.0 * math.sin(math.pi * (0.2 + 0.8 * t)) ** 0.7

def pauldron_parts():
    cx, cy = SH_C
    slab = poly([(cx - 46, cy + 6), (cx - 42, cy - 14), (cx - 28, cy - 24), (cx - 8, cy - 30), (cx + 12, cy - 25),
                 (cx + 28, cy - 14), (cx + 34, cy + 6), (cx + 20, cy + 18), (cx - 8, cy + 24), (cx - 34, cy + 20)])
    cap = "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx - 40, cy + 4, cx - 36, cy - 24, cx - 6, cy - 25,
        cx + 26, cy - 24, cx + 30, cy + 2, cx - 4, cy + 14, cx - 40, cy + 4)
    lame = "M %d %d Q %d %d %d %d L %d %d Q %d %d %d %d Z" % (cx - 42, cy + 2, cx - 4, cy + 20, cx + 32, cy, cx + 30, cy + 10,
        cx - 4, cy + 30, cx - 40, cy + 14)
    return slab, cap, lame

def bone_string(cx, cy):
    x0, y0 = cx - 40, cy + 10
    s = LN("M %d %d Q %d %d %d %d" % (x0, y0, x0 - 6, y0 + 14, x0 - 2, y0 + 30), INK, 3.6) + LN("M %d %d Q %d %d %d %d" % (x0, y0, x0 - 6, y0 + 14, x0 - 2, y0 + 30), LEATHER2, 1.6)
    for yy in (y0 + 9, y0 + 18):
        xx = x0 - 4.5
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (xx - 4, yy - 2.5, xx + 4, yy - 2.5, xx + 4, yy + 2.5, xx - 4, yy + 2.5), BONE, 1.8)
    # the tiny trogg skull
    sx, sy = x0 - 2, y0 + 34
    s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
        sx - 7, sy, sx - 7, sy - 9, sx, sy - 9, sx + 7, sy - 9, sx + 7, sy, sx + 4, sy + 6, sx - 4, sy + 6, sx - 7, sy + 3, sx - 7, sy), BONE, 2.2)
    s += CI(sx - 2.8, sy - 2, 1.9, INK, 0) + CI(sx + 2.8, sy - 2, 1.9, INK, 0) + LN("M %.1f %.1f L %.1f %.1f" % (sx - 2, sy + 4, sx + 2, sy + 4), INK, 1.4)
    return s

def sickle(cx, cy):
    d, L, R, pts = ribbon(sickle_ctrl(cx, cy), sickle_w, 30)
    s = P(d, STEEL, 3.4)
    # the white-hot inner (concave, lower) edge: the R side
    edge = poly(R[3:-1], False)
    s += LN(edge, MAGMA, 3) + LN(edge, CORE, 1.2)
    s += LN(poly([((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(L[3:-5], pts[3:-5])], False), BASALT3, 1.6)
    # the trogg-bone handle lying on the cap, a knuckle knob at its end and a crimson wrap at the blade
    (hx0, hy0), (hx1, hy1) = sickle_handle(cx, cy)
    hd = "M %.1f %.1f L %.1f %.1f" % (hx0, hy0, hx1, hy1)
    s += LN(hd, INK, 9) + LN(hd, BONE, 5.4) + LN("M %.1f %.1f L %.1f %.1f" % (hx0 - 1, hy0 + 2, hx1 + 1, hy1 + 2), BONE2, 1.4)
    s += CI(hx0, hy0, 4.6, BONE, 2.2)
    mx, my = hx1 + (hx0 - hx1) * 0.18, hy1 + (hy0 - hy1) * 0.18
    s += EL(mx, my, 4, 5.6, CULT, 2, -16) + LN("M %.1f %.1f L %.1f %.1f" % (mx - 1.5, my - 4.5, mx + 1.5, my + 4.5), CULT_DK, 1.4)
    return s

def sickle_edge_mask(cx, cy):
    d, L, R, pts = ribbon(sickle_ctrl(cx, cy), sickle_w, 30)
    clip = '<defs><clipPath id="rfcsk"><path d="%s"/></clipPath></defs>' % d
    return clip + '<g clip-path="url(#rfcsk)">%s</g>' % LN(poly(R[1:], False), "#ffffff", 7)

SICKLE_TIP = None
def pauldron():
    cx, cy = SH_C
    slab, cap, lame = pauldron_parts()
    s = P(slab, BASALT2, 5)
    s += LN("M %d %d L %d %d L %d %d" % (cx - 30, cy - 18, cx - 22, cy - 6, cx - 28, cy + 8), BASALT, 2.2)
    s += LN("M %d %d L %d %d" % (cx + 16, cy - 20, cx + 24, cy - 6), BASALT, 2.2)
    s += P(lame, LEATHER, 4)
    s += P(cap, CULT, 4.5)
    # stitches round the cap rim
    s += '<path d="M %d %d Q %d %d %d %d" fill="none" stroke="%s" stroke-width="1.8" stroke-dasharray="3 3"/>' % (
        cx - 36, cy + 1, cx - 4, cy + 14, cx + 26, cy, BONE)
    s += LN("M %d %d Q %d %d %d %d" % (cx - 30, cy - 12, cx - 22, cy - 22, cx - 6, cy - 22), "#d24a50", 2.6)
    s += sigil_stitched(cx - 6, cy - 6, 12, 1.8)
    # rivets on the lame
    for dx in (-30, -4, 22): s += CI(cx + dx, cy + 15 + (4 if dx == -4 else 0), 2.6, TROGG, 1.8)
    s += sickle(cx, cy)
    s += bone_string(cx, cy)
    return BOTH(s)

def pauldron_edge():
    cx, cy = SH_C
    return BOTH(sickle_edge_mask(cx, cy))

def pauldron_glow():
    cx, cy = SH_C
    d, L, R, pts = ribbon(sickle_ctrl(cx, cy), sickle_w, 30)
    edge = poly(R[3:-1], False)
    flames = sigil_parts(cx - 6, cy - 6, 12)[0]
    s = blur(LN(edge, MAGMA, 7)) + LN(edge, HOT, 2.4)
    s += blur("".join(P(f, MAGMA, 0) for f in flames)) + "".join(P(f, HOT, 0) for f in flames)
    return BOTH(s)

def sickle_tip():
    cx, cy = SH_C
    return bez(*sickle_ctrl(cx, cy), t=0.96)

# ---------------------------------------------------------------- chest (body space): the hunger-brand vest
PATCH_C = (128, 147)    # high enough that the paws never cover the brand
def chest():
    s = P(BODY_OUT, CULT, 5)
    s += '<defs><clipPath id="rfcbody"><path d="%s"/></clipPath></defs>' % BODY_OUT
    inner = ""
    # folds in the crimson leather
    inner += LN("M 100 130 Q 96 160 100 196", CULT_DK, 2.4) + LN("M 156 130 Q 160 160 156 196", CULT_DK, 2.4)
    # basalt plates down the sides, lashed on with thongs
    plate = poly([(50, 124), (78, 126), (86, 146), (80, 168), (88, 186), (82, 214), (46, 214)])
    inner += P(plate, BASALT2, 4) + mirror(P(plate, BASALT2, 4), 128)
    for crack in ("M 66 136 L 72 150 L 66 162", "M 70 182 L 76 196"):
        inner += LN(crack, BASALT, 2.2) + mirror(LN(crack, BASALT, 2.2), 128)
    inner += LN("M 58 130 L 76 132", BASALT3, 2) + mirror(LN("M 58 130 L 76 132", BASALT3, 2), 128)
    for y in (144, 176):
        th = "M %d %d L %d %d M %d %d L %d %d" % (78, y - 6, 92, y + 6, 78, y + 6, 92, y - 6)
        inner += LN(th, INK, 4.4) + LN(th, LEATHER2, 2.2) + mirror(LN(th, INK, 4.4) + LN(th, LEATHER2, 2.2), 128)
    # crossed leather straps behind the brand patch
    for a, b in (((86, 118), (178, 214)), ((170, 118), (78, 214))):
        st = "M %d %d L %d %d" % (a + b)
        inner += LN(st, INK, 13) + LN(st, LEATHER, 9) + LN(st, LEATHER2, 2)
    # the ragged hem
    teeth = [(54, 198)]
    for i in range(12):
        x = 60 + i * 12
        teeth += [(x + 3, 198 + (3 if i % 2 else 0)), (x + 7, 210 - (i % 3) * 2), (x + 11, 199)]
    teeth += [(204, 198), (204, 218), (52, 218)]
    inner += P(poly(teeth), CULT_DK, 2.5)
    s += '<g clip-path="url(#rfcbody)">%s</g>' % inner
    # bone toggles on the straps
    for x, y, a in ((100, 133, 45), (156, 133, -45), (104, 186, -45), (152, 186, 45)):
        s += EL(x, y, 7, 3.2, BONE, 2.2, a)
    # the raised leather patch with the burnt sigil
    cx, cy = PATCH_C
    patch = poly([(cx - 22, cy - 18), (cx - 6, cy - 24), (cx + 14, cy - 22), (cx + 24, cy - 8), (cx + 22, cy + 14),
                  (cx + 8, cy + 24), (cx - 12, cy + 22), (cx - 24, cy + 8)])
    s += P(patch, LEATHER2, 4)
    s += '<path d="%s" fill="none" stroke="%s" stroke-width="1.8" stroke-dasharray="3 3" transform="translate(%d %d) scale(0.84) translate(%d %d)"/>' % (
        patch, BONE, cx, cy, -cx, -cy)
    s += sigil_lines(cx, cy + 1, 19, "#2a1412", 3.6)
    return s

def chest_brand_hot():
    cx, cy = PATCH_C
    return sigil_lines(cx, cy + 1, 19, HOT, 3) + sigil_lines(cx, cy + 1, 19, CORE, 1.2)

def chest_brand_rim():
    cx, cy = PATCH_C
    return blur(sigil_lines(cx, cy + 1, 19, MAGMA, 7))

# ---------------------------------------------------------------- cape (side drapes): Jergosh's cult drape
CAPE_OUT = "#3a3032"
SCORCH = "#4e1e1a"      # charred crimson cloth
HEM_BOT = ((30, 196), (40, 214), (62, 210))     # the left drape's bottom hem (DRAPE_OUT)
def stalactites():
    """three stubby frozen-magma stalactites hanging straight down from each drape's bottom hem"""
    out = []
    for t, L, W in ((0.22, 12, 9), (0.5, 16, 10), (0.8, 11, 8)):
        u = 1 - t
        p0, p1, p2 = HEM_BOT
        x = u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0]
        y = u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]
        out.append((x, y - 3, 180, L + 3, W))
    return out + [(256 - x, y, a, L, W) for x, y, a, L, W in out]    # left three, then right three

def spike(bx, by, ang, L, W):
    a = math.radians(ang)
    ux, uy = math.sin(a), -math.cos(a)
    vx, vy = math.cos(a), math.sin(a)
    pt = lambda t, s: (bx + ux * t + vx * s, by + uy * t + vy * s)
    pts = [pt(0, -W / 2.0), pt(L * 0.5, -W * 0.36), pt(L, 0), pt(L * 0.5, W * 0.3), pt(0, W / 2.0)]
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (pts[0] + pts[1] + pts[2] + pts[3] + pts[4])
    return d, pt(L, 0), pt(L * 0.72, 0)

def hem_teeth(side):
    pts = qpts(*side, n=16)
    sg = -1 if pts[0][0] < 128 else 1
    out = []
    for i, (x, y) in enumerate(pts[3:], 3):
        # four broad torn flaps, not a fine comb (spikes there read as quills)
        o = {4: 4, 5: 7, 6: 3, 8: 5, 9: 8, 10: 4, 12: 4, 13: 7, 15: 5, 16: 8}.get(i, 0.5)
        out.append((x + sg * o, y + o * 0.4))
    return pts, out

def cape():
    s = ""
    for side in DRAPE_EDGE:
        pts, teeth = hem_teeth(side)
        # scorched ragged hem: four broad torn flaps outside the edge, in charred crimson
        rag = poly(pts[2:] + teeth[::-1])
        s += P(rag, SCORCH, 3)
    s += "".join(P(p, CAPE_OUT, 5) for p in DRAPE_OUT) + "".join(P(p, CULT, 3) for p in DRAPE_IN)
    # heavy folds in the basalt cloth
    for d in ("M 60 128 Q 44 156 46 196", "M 70 124 Q 54 160 56 204"):
        s += LN(d, BASALT, 2.4) + mirror(LN(d, BASALT, 2.4), 128)
    # the scorched hem: dull embers in patches along it
    for side in DRAPE_EDGE:
        for d in hem_patches(side): s += LN(d, "#7a2a1e", 4)
    # frozen-magma stalactites hanging off the bottom hem
    for d, tip, mid in (spike(*c) for c in stalactites()):
        s += P(d, COOLED, 2.4)
        s += LN("M %.1f %.1f L %.1f %.1f" % (tip[0] - 2.2, tip[1] - 12, tip[0] - 1.2, tip[1] - 6), TROGG, 1.6)
        s += CI(tip[0], tip[1] - 2.2, 2.6, MAGMA, 0) + CI(tip[0], tip[1] - 2, 1.2, CORE, 0)
    # a small stitched sigil near the top of each drape
    s += sigil_stitched(SIGIL_C[0], SIGIL_C[1], 9, 1.6) + mirror(sigil_stitched(SIGIL_C[0], SIGIL_C[1], 9, 1.6), 128)
    return s

SIGIL_C = (58, 146)
def hem_patches(side):
    """the smouldering hem: a smooth line just inside the ragged teeth, broken into five patches"""
    pts = qpts(*side, n=16)
    sg = -1 if pts[0][0] < 128 else 1
    line = [(x + sg * 3.5, y + 1) for x, y in pts]
    return [poly(line[a:b + 1], False) for a, b in ((5, 7), (8, 9), (10, 12), (13, 16))]

def cape_hem():
    s = ""
    for side in DRAPE_EDGE:
        patches = hem_patches(side)
        s += blur("".join(LN(d, MAGMA, 9) for d in patches)) + "".join(LN(d, MAGMA, w) for d, w in zip(patches, (3.5, 4.5, 5, 6)))
        # a few small white-hot spots in the embers
        pts = qpts(*side, n=16)
        sg = -1 if pts[0][0] < 128 else 1
        for i in (9, 12, 15):
            x, y = pts[i]
            s += CI(x + sg * 3.5, y + 1, 2, HOT, 0)
    for d, tip, mid in (spike(*c) for c in stalactites()):
        s += blur(CI(tip[0], tip[1] - 2, 5, MAGMA, 0)) + CI(tip[0], tip[1] - 2, 2.2, CORE, 0)
    return s

# ---------------------------------------------------------------- weapon (right paw): the Searing Blade
# a khopesh: a broad crescent belly, not a thin hook
BLADE = ("M -9 -32 L -25 -88 C -42 -146 -12 -192 22 -188 C 52 -184 60 -146 47 -114 "
         "C 43 -134 33 -146 19 -145 C 5 -144 -1 -128 1 -100 L 8 -32 Z")
# the cutting edge is the outer (convex) curve, as on a real khopesh: a glowing rim along the back and over
# the top down to the hook, so the blade reads as a blade and not as a glowing cane
OUTER = "M -9 -36 L -25 -88 C -42 -146 -12 -192 22 -188 C 52 -184 60 -146 47 -114"
HOOK_TIP = (47, -114)
BSC = 0.86     # the blade is drawn a little smaller round the guard, so it clears the cat's face
def BT(s): return '<g transform="translate(0 -32) scale(%s) translate(0 32)">%s</g>' % (BSC, s)
def bt(x, y): return (x * BSC, -32 + (y + 32) * BSC)
def blade():
    s = ""
    # crimson cult tassels hanging from the jaw guard
    for x, sg in ((-24, -1), (24, 1)):
        cord = "M %d -30 Q %d -20 %d -14" % (x, x + sg * 4, x + sg * 2)
        s += LN(cord, INK, 3.6) + LN(cord, CULT, 1.8)
        tx = x + sg * 2
        s += P("M %d -14 L %d -12 L %d 6 L %d 2 L %d 7 L %d 2 L %d 6 L %d -12 Z" % (tx, tx - 5, tx - 6, tx - 3, tx, tx + 3, tx + 6, tx + 5), CULT, 2.4)
        s += RC(tx - 4.5, -17, 9, 5, BONE, 1.5, 2)
    # grip and trogg-bone pommel
    # (a short grip, so the pommel knob clears the bottom of the canvas)
    s += RC(-5, -18, 10, 42, LEATHER, 3, 4)
    for y in (-12, -2, 8): s += LN("M -5 %d L 5 %d" % (y, y + 5), LEATHER2, 2.2)
    s += P("M -9 26 Q -12 22 -8 20 L 8 20 Q 12 22 9 26 Q 12 32 8 34 L -8 34 Q -12 32 -9 26 Z", BONE, 3)
    s += LN("M -4 27 L 4 27", BONE2, 1.6)
    # the hooked sickle-sword in basalt-steel
    b = P(BLADE, STEEL, 5)
    # a lit bevel along the blunt inner curve, and a few chips
    b += LN("M 4 -44 L -4 -100 C -6 -130 2 -150 19 -151 C 34 -152 46 -138 49 -122", BASALT3, 2.6)
    b += LN("M -6 -60 L -2 -70 L -8 -80", BASALT, 2) + LN("M -16 -130 L -8 -126 L -12 -118", BASALT, 2)
    # the white-hot cutting edge, inside the outline
    b += '<defs><clipPath id="rfcbl0"><path d="%s"/></clipPath></defs>' % BLADE
    b += '<g clip-path="url(#rfcbl0)">%s</g>' % (LN(OUTER, MAGMA, 13) + LN(OUTER, HOT, 6) + LN(OUTER, CORE, 2.6))
    b += P(BLADE, "none", 5)
    s += BT(b)
    # the demon-jaw guard: its fangs bite the base of the blade
    for x in (-13, -5, 5, 13):
        s += P("M %d -26 L %d -42 L %d -26 Z" % (x - 3.5, x, x + 3.5), BONE, 2)
    jaw = "M -30 -46 Q -32 -24 -12 -18 L 12 -18 Q 32 -24 30 -46 Q 22 -30 14 -30 L -14 -30 Q -22 -30 -30 -46 Z"
    s += P(jaw, BASALT2, 4)
    s += LN("M -24 -34 Q -20 -24 -10 -22", BASALT3, 1.8) + CI(-17, -25, 2.2, MAGMA, 0) + CI(17, -25, 2.2, MAGMA, 0)
    return RHAND(s)

def blade_edge_mask():
    clip = '<defs><clipPath id="rfcbl"><path d="%s"/></clipPath></defs>' % BLADE
    return RHAND(BT(clip + '<g clip-path="url(#rfcbl)">%s</g>' % LN(OUTER, "#ffffff", 14)))

def blade_glow():
    clip = '<defs><clipPath id="rfcbl2"><path d="%s"/></clipPath></defs>' % BLADE
    return RHAND(BT(blur(LN(OUTER, MAGMA, 9)) + clip + '<g clip-path="url(#rfcbl2)">%s</g>' % LN(OUTER, HOT, 6))
                 + blur(CI(17, -25, 4, MAGMA, 0) + CI(-17, -25, 4, MAGMA, 0)))

# ---------------------------------------------------------------- aura: the Ragefire fissure
FX0, FX1, FY = 22, 234, 222
def offset_line(pts, width):
    """both edges of a polyline widened by width(u): (left = upper, right = lower) point lists"""
    n = len(pts) - 1
    up, lo = [], []
    for i, (x, y) in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(n, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        m = math.hypot(dx, dy) or 1
        nx, ny = dy / m, -dx / m          # points up (-y) for a line running left to right
        w = width(i / float(n))
        up.append((x + nx * w, y + ny * w)); lo.append((x - nx * w, y - ny * w))
    return up, lo

def crack_path():
    """the zig-zag centreline of the ground crack, left to right"""
    rnd = random.Random(31)
    n = 16
    pts = []
    for i in range(n + 1):
        u = i / float(n)
        zig = (1 if i % 2 else -1) * rnd.uniform(2.5, 5.0) * (0.5 + 0.5 * math.sin(math.pi * u))
        pts.append((FX0 + (FX1 - FX0) * u + rnd.uniform(-2, 2) * (0 < i < n), FY + zig))
    return pts

def crack_w(u): return 0.7 + 8.0 * max(0.0, math.sin(math.pi * u)) ** 1.6

def crack_at(u):
    pts = crack_path()
    f = u * (len(pts) - 1); i = min(len(pts) - 2, int(f)); t = f - i
    return (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t)

# forked side cracks: (where on the crack, direction in degrees (0 right, -90 up), length); they start
# past the basalt lips so they show
BRANCHES = ((0.30, -150, 30), (0.52, 160, 24), (0.66, -25, 30), (0.80, 20, 22))
def branch_lines():
    out = []
    pts = crack_path()
    up, lo = offset_line(pts, crack_w)
    for u, ang, L in BRANCHES:
        x0, y0 = crack_at(u)
        a = math.radians(ang)
        x0, y0 = x0 + math.cos(a) * 6, y0 + (-9 if math.sin(a) < 0 else 7)
        x1, y1 = x0 + math.cos(a) * L, y0 + math.sin(a) * L * 0.45
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2 + (3 if math.sin(a) < 0 else -3)
        out.append(poly([(x0, y0), (mx, my), (x1, y1)], False))
        for da, f in ((-22, 0.5), (30, 0.35)):
            b = math.radians(ang + da)
            out.append("M %.1f %.1f L %.1f %.1f" % (x1, y1, x1 + math.cos(b) * L * f, y1 + math.sin(b) * L * f * 0.6))
    # the crack's own ends run on as jagged hairlines, one with a short offshoot
    y0, y1 = pts[0][1], pts[-1][1]
    out.append(poly([(FX0, y0), (FX0 - 6, y0 - 2), (FX0 - 10, y0 + 1), (FX0 - 16, y0 - 1)], False))
    out.append("M %.1f %.1f L %.1f %.1f" % (FX0 - 6, y0 - 2, FX0 - 9, y0 - 6))
    out.append(poly([(FX1, y1), (FX1 + 5, y1 + 2), (FX1 + 11, y1 + 1), (FX1 + 15, y1 + 3)], False))
    return out

def lip_plates(side):
    """broken basalt plates along one lip of the crack, of uneven height; side -1 upper, 1 lower"""
    pts = crack_path()
    up, lo = offset_line(pts, crack_w)
    edge = up if side < 0 else lo
    rnd = random.Random(40 + side)
    n = len(pts) - 1
    plates = []
    i = 2
    while i < n - 2:
        j = min(n - 2, i + rnd.choice((1, 2, 2, 3)))
        h0, h1 = rnd.uniform(3, 11), rnd.uniform(3, 11)
        if side > 0: h0, h1 = h0 * 0.7, h1 * 0.7      # the near lip is seen flatter
        e = edge[i:j + 1]
        e = [(x + (1.2 if k == 0 else -1.2 if k == len(e) - 1 else 0), y) for k, (x, y) in enumerate(e)]   # a gap between plates
        outer = [(e[-1][0] - 1, e[-1][1] + side * h1), (e[0][0] + 1, e[0][1] + side * h0)]
        plates.append((e + outer, outer))
        i = j
    return plates

def fissure(k):
    pts = crack_path()
    up, lo = offset_line(pts, crack_w)
    s = blur('<ellipse cx="128" cy="%d" rx="96" ry="10" fill="%s" opacity="%.2f"/>' % (FY, MAGMA, (0.45, 0.62, 0.52)[k]))
    # the side cracks first, so the plates sit on their roots
    for d in branch_lines(): s += LN(d, BASALT, 3.6)
    for d in branch_lines(): s += LN(d, (MAGMA, HOT, MAGMA, MAGMA)[k % 3], 1.5)
    for side in (-1, 1):
        for plate, outer in lip_plates(side):
            s += P(poly(plate), BASALT2, 2.6)
            # a lit facet just inside the plate's top edge
            if side < 0:
                (x1, y1), (x0, y0) = outer
                s += LN("M %.1f %.1f L %.1f %.1f" % (x0 + 1.5, y0 + 2, x1 - 1.5, y1 + 2), BASALT3, 1.6)
    gap = poly(up + lo[::-1])
    s += P(gap, MAGMA, 2.2)
    s += '<defs><clipPath id="rfcgap%d"><path d="%s"/></clipPath></defs>' % (k, gap)
    hot = LN(poly(pts, False), HOT, 3.2)
    # a bright bead running along the crack, left to right, one place a frame
    bx, by = crack_at((0.30, 0.50, 0.70)[k])
    hot += EL(bx, by, 11, 6, CORE, 0) + EL(bx, by, 18, 7, HOT, 0, 0)
    # and dimmer embers that come and go
    r2 = random.Random(500 + k * 31)
    for j in range(3):
        ex, ey = crack_at(r2.uniform(0.15, 0.85))
        hot += EL(ex, ey, r2.uniform(4, 7), 2.4, CORE, 0)
    s += '<g clip-path="url(#rfcgap%d)">%s</g>' % (k, hot)
    return s

PIECES = {"head": "rfc_horns", "shoulders": "rfc_shoulders", "chest": "rfc_chest", "cape": "rfc_cape", "blade": "rfc_blade", "aura": "fx_rfc_fissure"}
DK = lambda art: "k_%s_drip" % art

# particle boxes (512 canvas), from the drawings
_HT = hc(*HORN_TIP)
HORN_BOX_L = around(_HT, 10, 8)
HORN_BOX_R = mirror512(HORN_BOX_L)
_ST = bc(*sickle_tip())
SICKLE_BOX_L = around(_ST, 8, 6)
SICKLE_BOX_R = mirror512(SICKLE_BOX_L)
_tips = [bc(*spike(*c)[1]) for c in stalactites()]
CAPE_BOX_L = [min(p[0] for p in _tips[:3]) - 4, min(p[1] for p in _tips[:3]) - 6, max(p[0] for p in _tips[:3]) + 4, max(p[1] for p in _tips[:3]) - 2]
CAPE_BOX_R = mirror512(CAPE_BOX_L)
HOOK_BOX = around(rc(*bt(*HOOK_TIP)), 5, 4)
# the aura: drips from the cave ceiling on both sides of the cat, falling into the fissure (512 y about 444)
CEIL_BOX_L = [56, 0, 108, 40]     # outside the cheeks and whiskers, over the fissure's left end (the body starts at x 121)
CEIL_BOX_R = mirror512(CEIL_BOX_L)
AURA_VY, AURA_LIFE = (130, 150), (3.2, 3.4)    # still opaque at y about 436, gone by the crack (y 476)

SET = {
    "key": "rfc", "name": "Ragefire Chasm", "zone": "rfc", "lua": "RagefireChasm", "file": "ragefire_chasm",
    "about": "Ragefire Chasm set: the Searing Blade cult's crimson leathers and trogg-cave basalt, with magma that drips and cools to stone. The whole set comes from finishing Ragefire Chasm.",
    "preview_fur": "fur_snow",
    "pieces": [
        {"id": "set_rfc_horns", "slot": "head", "kind": "head", "art": "rfc_horns", "name": "Taragaman's Hungering Horns", "rarity": 5,
         "icon": "INV_Misc_Bone_OrcSkull_01", "boss": "Taragaman the Hungerer", "word": "horns",
         "svg": helm(), "layers": {"maw1": maw_frame(0), "maw2": maw_frame(1), "maw3": maw_frame(2), "veins": helm_veins(), "band": helm_band(), "drip": drop_sprite()},
         "anim": [
             {"kind": "pulse", "key": K("rfc_horns", "band"), "a": [1, 1], "speed": 0, "blend": "BLEND"},
             {"kind": "flip", "keys": [K("rfc_horns", "maw%d" % i) for i in (1, 2, 3, 2)], "fps": 6},
             {"kind": "pulse", "key": K("rfc_horns", "veins"), "a": [0.25, 0.85], "speed": 2.8, "blend": "ADD"},
             drip(DK("rfc_horns"), HORN_BOX_L, n=3),
             drip(DK("rfc_horns"), HORN_BOX_R, n=3),
         ]},
        {"id": "set_rfc_shoulders", "slot": "shoulder", "kind": "shoulder", "art": "rfc_shoulders", "name": "Jergosh's Invoker Spaulders", "rarity": 4,
         "icon": "INV_Shoulder_03", "boss": "Jergosh the Invoker", "word": "shoulders",
         "svg": pauldron(), "layers": {"edge": pauldron_edge(), "glow": pauldron_glow(), "drip": drop_sprite()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K("rfc_shoulders", "edge"), "scale": 60, "vx": 0, "vy": -40, "color": [1.0, 0.6, 0.25], "blend": "ADD"},
             {"kind": "pulse", "key": K("rfc_shoulders", "glow"), "a": [0.2, 0.9], "speed": 3.2, "blend": "ADD", "flicker": True},
             drip(DK("rfc_shoulders"), SICKLE_BOX_L, n=3, vy=(40, 75)),
             drip(DK("rfc_shoulders"), SICKLE_BOX_R, n=3, vy=(40, 75)),
         ]},
        {"id": "set_rfc_chest", "slot": "chest", "kind": "chest", "art": "rfc_chest", "name": "Taragaman's Hunger-Brand Vest", "rarity": 4,
         "icon": "INV_Chest_Leather_10", "boss": "Taragaman the Hungerer", "word": "vest",
         "svg": chest(), "layers": {"brand_hot": chest_brand_hot(), "brand_rim": chest_brand_rim()},
         "anim": [
             {"kind": "pulse", "key": K("rfc_chest", "brand_hot"), "a": [0.1, 1.0], "speed": 1.6, "blend": "ADD"},
             {"kind": "pulse", "key": K("rfc_chest", "brand_rim"), "a": [0.3, 0.8], "speed": 1.6, "phase": 1.2, "blend": "ADD"},
             {"kind": "glint", "sprite": "a_spark", "n": 2, "spots": [bc(PATCH_C[0] - 20, PATCH_C[1] - 20) + bc(PATCH_C[0] + 20, PATCH_C[1] + 20)],
              "size": [16, 24], "gap": [0.6, 1.6], "color": [1.0, 0.7, 0.3], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_rfc_cape", "slot": "back", "kind": "back", "art": "rfc_cape", "name": "Jergosh's Smouldering Cult Drape", "rarity": 4,
         "icon": "INV_Misc_Cape_05", "boss": "Jergosh the Invoker", "word": "cape",
         "svg": cape(), "layers": {"hem": cape_hem(), "drip": drop_sprite()},
         "anim": [
             {"kind": "pulse", "key": K("rfc_cape", "hem"), "a": [0.15, 0.7], "speed": 2.0, "blend": "ADD", "flicker": True},
             drip(DK("rfc_cape"), CAPE_BOX_L, n=3, vy=(50, 90), at="behind"),
             drip(DK("rfc_cape"), CAPE_BOX_R, n=3, vy=(50, 90), at="behind"),
         ]},
        {"id": "set_rfc_blade", "slot": "main", "kind": "weapon", "art": "rfc_blade", "name": "Taragaman's Searing Blade", "rarity": 5,
         "icon": "INV_Weapon_ShortBlade_05", "boss": "Taragaman the Hungerer", "word": "blade",
         "svg": blade(), "layers": {"edge": blade_edge_mask(), "glow": blade_glow(), "drip": drop_sprite()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K("rfc_blade", "edge"), "scale": 60, "vx": 0, "vy": -60, "color": [1.0, 0.65, 0.3], "blend": "ADD"},
             {"kind": "pulse", "key": K("rfc_blade", "glow"), "a": [0.25, 1.0], "speed": 3.4, "blend": "ADD", "flicker": True},
             drip(DK("rfc_blade"), HOOK_BOX, n=3, at=None),
             {"kind": "glint", "sprite": "a_spark", "n": 1, "spots": [around(rc(*bt(-28, -132)), 6, 12), around(rc(*bt(14, -186)), 12, 5), around(rc(*bt(52, -150)), 5, 10)],
              "size": [16, 24], "gap": [0.6, 1.6], "color": [1.0, 0.8, 0.45], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_rfc_aura", "slot": "effect", "kind": "effect", "art": "fx_rfc_fissure", "name": "Jergosh's Ragefire Fissure", "rarity": 4,
         "icon": "Spell_Fire_Volcano", "boss": "Jergosh the Invoker", "word": "aura", "glow": (1.0, 0.32, 0.12), "glow_shape": "ground",
         "fx": {"layer": "back", "anim": "flicker"},
         "layers": {"fiss1": fissure(0), "fiss2": fissure(1), "fiss3": fissure(2), "drip": drop_sprite()},
         "anim": [
             {"kind": "flip", "keys": [K("fx_rfc_fissure", "fiss%d" % i) for i in (1, 2, 3)], "fps": 5, "at": "behind"},
             # ceiling drips fall beside the cat, not on its face, and land in the fissure as grey pebbles
             drip(DK("fx_rfc_fissure"), CEIL_BOX_L, n=3, vy=AURA_VY, life=AURA_LIFE, size=(26, 36), at="behind"),
             drip(DK("fx_rfc_fissure"), CEIL_BOX_R, n=3, vy=AURA_VY, life=AURA_LIFE, size=(26, 36), at="behind"),
             {"kind": "particles", "sprite": "a_wisp", "n": 4, "box": [120, 420, 392, 460], "vx": [-6, 6], "vy": [-30, -15], "life": [1.4, 2.2],
              "size": [50, 80], "color": [1.0, 0.45, 0.15], "alpha": 0.55, "grow": 0.8, "blend": "ADD", "at": "behind"},
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
