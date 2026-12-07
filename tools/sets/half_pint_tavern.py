"""Half-Pint Tavern set (1.8.x, WoW: Forever's own dungeon, datamined and not released yet): a tavern brawl.
An upturned oak tankard worn as a helm with ale foam spilling over its rim, half-barrel pauldrons with
dripping spigots, a brawler's vest with a bubbling tankard buckle, a checked tablecloth cape dripping ale,
a bar stool swung like a club that lands cartoon POW bursts, and Last Call: a swinging tavern lantern,
rising foam and POW bursts popping around the cat. The whole set is given at once for finishing
Half-Pint Tavern in WoW (Crushfist Bloodbreaker, a guess from the encounter order).
  python3 tools/sets/half_pint_tavern.py            -> Art/v/k_halfpint_*.tga, Art/halfpint_*.tga, Sets/HalfPintTavern.lua
  python3 tools/set_preview.py tools/sets/half_pint_tavern.py <out>   -> animated preview
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: ale amber, foam white, oak brown, iron hoops, brass, bruise purple, brawler red
AMB, AMB2, AMBL = "#f2a227", "#c4720f", "#ffd877"
FOAM, FOAM2, FOAMD = "#fffdf4", "#f1e8d2", "#d9c9a6"
OAK, OAK2, OAKL = "#a0663a", "#74441f", "#c98f5c"
IRON, IRON2, IRONL = "#6f7784", "#4c525c", "#a7b0bc"
BRASS, BRASS2, BRASSL = "#e4b24a", "#a9791f", "#fde39a"
BRU, BRU2, BRUL = "#9152c4", "#62318e", "#c79bea"
RED, RED2 = "#cf4436", "#9a2a22"
FOAMC, AMBC, BRUC = [1.0, 0.98, 0.92], [1.0, 0.72, 0.25], [0.75, 0.5, 1.0]


def A(part): return "halfpint_" + part
FX = "fx_halfpint_lastcall"
def H(x, y): return 2 * (128 + 0.8 * (x - 128)), 2 * (32 + 0.8 * (y - 28))       # head space -> 512 canvas
def B(x, y): return 2 * x, 2 * (y + 16)                                            # body space -> 512 canvas
def HAND(x, y):                                                                    # right-paw space -> 512 canvas
    a = math.radians(14)
    return B(166 + x * math.cos(a) - y * math.sin(a), 200 + x * math.sin(a) + y * math.cos(a))
def box(c, w, h): return [round(c[0] - w), round(c[1] - h), round(c[0] + w), round(c[1] + h)]
def frames(n, fn, pre="fl"): return {"%s%d" % (pre, k + 1): fn(k) for k in range(n)}
def blur(s): return '<g filter="url(#blur)">%s</g>' % s
def clip(cid, d, inner): return '<defs><clipPath id="%s"><path d="%s"/></clipPath></defs><g clip-path="url(#%s)">%s</g>' % (cid, d, cid, inner)


def sprite(inner, S=32):
    """a particle sprite: the drawing centred in an exact S x S box (faint corner dots fix the crop)"""
    dots = '<rect x="2" y="2" width="1" height="1" fill="#fff" opacity=".03"/><rect x="%d" y="%d" width="1" height="1" fill="#fff" opacity=".03"/>' % (1 + S, 1 + S)
    return '<g transform="translate(%.1f %.1f)">%s</g>%s' % (2 + S / 2.0, 2 + S / 2.0, inner, dots)


# ---------------------------------------------------------------- shared sprites: foam drop, ale drop, foam bubble, POW burst
def drop(col, hi):
    s = P("M 0 -11 Q 8 0 8 4 Q 8 11 0 11 Q -8 11 -8 4 Q -8 0 0 -11 Z", col, 2.6)
    return s + EL(-2.8, 3, 2, 3.2, hi, 0, -20)

def foam_drop_sprite(): return sprite(drop(FOAM, "#ffffff"))
def ale_drop_sprite(): return sprite(drop(AMB, AMBL))

def ale_bubble_sprite():
    """a fat ale bubble: amber with an ink ring and a foam-white shine, so it shows on the white belly too"""
    return sprite(CI(0, 0, 12, AMBL, 2.8) + CI(2, 2, 7, AMB, 0) + EL(-4.5, -4.5, 3.8, 2.4, "#ffffff", 0, -35))

def star_burst(r, n=10, inner=0.6, rot=0):
    pts = []
    for i in range(2 * n):
        a = math.radians(rot + i * 180.0 / n)
        rr = r if i % 2 == 0 else r * inner
        pts.append("%.1f %.1f" % (math.sin(a) * rr, -math.cos(a) * rr))
    return "M " + " L ".join(pts) + " Z"

def pow_letters(sc=1.0, col=BRU2):
    """POW drawn as strokes (no font): thick ink under a coloured stroke"""
    P_ = "M -15 7 L -15 -7 Q -8 -8 -8 -3 Q -8 1 -15 1"
    O_ = "M -2 -6 Q 4 -7 4 0 Q 4 7 -2 7 Q -7 7 -7 0 Q -7 -7 -2 -6"
    W_ = "M 7 -7 L 9 7 L 12 0 L 15 7 L 17 -7"
    s = ""
    for d in (P_, O_, W_):
        s += LN(d, INK, 5.2 * sc) + LN(d, col, 2.8 * sc)
    return '<g transform="scale(%.2f)">%s</g>' % (sc, s)

def pow_sprite():
    """the brawl's signature: a jagged comic burst, foam white on bruise purple, with POW across it"""
    s = P(star_burst(29, 11, 0.7, 8), BRU, 2.8)
    s += P(star_burst(22, 11, 0.72, 0), FOAM, 0)
    s += P(star_burst(15, 9, 0.75, 12), AMBL, 0)
    s += pow_letters(1.0)
    return sprite(s, 64)


# ---------------------------------------------------------------- helm: Crushfist's Tankard Helm (head space)
TANK = "M 72 26 Q 128 18 184 26 L 204 92 Q 128 104 52 92 Z"
LIFT = -18    # the helm sits high, so the foam stops above the eyes
DISC = "M 68 28 Q 128 14 188 28 Q 188 18 128 10 Q 68 18 68 28 Z"
RIM = "M 48 88 Q 128 100 208 88 L 210 102 Q 128 116 46 102 Z"
def foam_rim(k=None, ink=4):
    """the foam bulging out from under the rim and running down the cheeks; k turns the bubbles"""
    rnd = random.Random(7 if k is None else 11 + k)
    s = ""
    blobs = [(50, 112, 13), (68, 116, 12), (88, 118, 11), (108, 116, 10), (128, 117, 10), (148, 116, 10), (168, 118, 11),
             (188, 116, 12), (206, 112, 13)]
    d = "M 44 100 "
    for x, y, r in blobs:
        rr = r + (rnd.random() - 0.5) * (3 if k is not None else 0)
        d += "Q %.1f %.1f %.1f %.1f " % (x, y + rr * (0.5 if 76 < x < 180 else 0.9), x + 10, y - 2)
    d += "L 212 98 Q 128 112 44 100 Z"
    s += P(d, FOAM, ink)
    # drips running down the sides of the face
    for x, L, w in ((47, 20, 8), (64, 9, 6), (192, 9, 6), (209, 20, 8)):
        Lk = L + (0 if k is None else ((k + int(x)) % 3) * 3)
        # a runny trickle that ends in a fat round drop
        s += P("M %.1f 102 Q %.1f %.1f %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f 102 Z" % (
            x - w, x - w * 0.5, 102 + Lk * 0.5, x - w * 0.45, 102 + Lk, x + w * 0.45, 102 + Lk, x + w * 0.5, 102 + Lk * 0.5, x + w), FOAM, ink * 0.8)
        s += CI(x, 104 + Lk, w * 0.75, FOAM, ink * 0.8) + '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (x - w * 0.42, 98 + Lk, w * 0.84, 6, FOAM)
    # bubbles in the foam
    for i in range(7):
        bx = 58 + i * 23 + rnd.random() * 8
        by = 106 + rnd.random() * 3
        s += CI(bx, by, 2.4 + rnd.random() * 1.6, "#ffffff", 1.3)
    return s

def helm():
    s = P(TANK, OAK, 5)
    staves = ""
    for i in range(1, 8):
        u = i / 8.0
        x0, x1 = 72 + 112 * u, 52 + 152 * u
        staves += LN("M %.1f 16 L %.1f 96" % (x0, x1), OAK2, 2.4)
        staves += LN("M %.1f 20 L %.1f 94" % (x0 + 4, x1 + 4.5), OAKL, 1.4, 0.7)
    s += clip("hptank", TANK, staves)
    # iron hoops
    for y, w in ((32, 10), (66, 10)):
        dx = (y - 22) / 70.0 * 18
        hoop = "M %.1f %.1f Q 128 %.1f %.1f %.1f L %.1f %.1f Q 128 %.1f %.1f %.1f Z" % (
            72 - dx - 2, y, y - 8, 184 + dx + 2, y, 184 + dx + 2, y + w, y + w - 8, 72 - dx - 2, y + w)
        s += P(hoop, IRON, 3.4)
        s += LN("M %.1f %.1f Q 128 %.1f %.1f %.1f" % (74 - dx, y + 3, y - 4.5, 182 + dx, y + 3), IRONL, 1.8)
        for x in (84 - dx * 0.6, 128, 172 + dx * 0.6): s += CI(x, y + w / 2.0 - 1, 2.6, IRON2, 1.6)
    # the base of the tankard is the crown of the helm: a thick oak disc
    s += P(DISC, OAKL, 4) + LN("M 80 21 Q 128 12 176 21", OAK, 2)
    # brass lip (the rim of the tankard sits on the brow)
    s += P(RIM, BRASS, 4.5) + LN("M 54 95 Q 128 106 202 95", BRASSL, 2.2)
    # the handle sticking out at the cat's right
    handle = "M 196 26 Q 242 22 238 54 Q 236 80 204 78 L 202 66 Q 224 66 224 52 Q 224 36 198 38 Z"
    s += P(handle, OAK, 4.5) + LN("M 206 30 Q 232 30 230 52", OAKL, 1.8)
    s += RC(197, 22, 10, 18, IRON, 2, 3) + RC(199, 64, 10, 16, IRON, 2, 3)
    # thumb lever on top of the handle
    s += P("M 200 22 Q 214 6 230 10 Q 226 18 210 26 Z", BRASS, 3.4)
    # a dent from Crushfist's fist
    s += LN("M 100 34 Q 108 40 104 48", OAK2, 3)
    s += foam_rim()
    return HEAD(up(s))

def up(s): return '<g transform="translate(0 %d)">%s</g>' % (LIFT, s)
def helm_foam(k): return HEAD(up(foam_rim(k, 4)))

def helm_rim_mask(): return HEAD(up(P(RIM, "#ffffff", 0)))

# ---------------------------------------------------------------- shoulders: Deathulus' Barrel-Hoop Pauldrons (body space)
def half_barrel(cx, cy):
    """a half barrel lying across the shoulder: staves, two iron hoops, a brass spigot at the outer end"""
    dome = "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 30, cy + 12, cx + 26, cy - 26, cx - 4, cy - 26,
        cx - 36, cy - 24, cx - 40, cy + 14, cx - 4, cy + 24, cx + 30, cy + 12)
    return dome

def pauldron():
    cx, cy = SH_C
    dome = half_barrel(cx, cy)
    s = P(dome, OAK, 5)
    st = ""
    for i in range(-4, 5):
        x = cx - 4 + i * 9
        st += LN("M %d %d Q %d %d %d %d" % (x, cy - 30, x + i * 1.5, cy, x + i * 0.5, cy + 30), OAK2, 2.4)
        st += LN("M %d %d Q %d %d %d %d" % (x + 3, cy - 30, x + 3 + i * 1.5, cy, x + 3 + i * 0.5, cy + 30), OAKL, 1.2, 0.6)
    for dx in (-22, 14):
        x = cx + dx
        st += P("M %d %d Q %d %d %d %d L %d %d Q %d %d %d %d Z" % (x - 5, cy - 30, x - 9, cy, x - 5, cy + 30, x + 5, cy + 30, x + 1, cy, x + 5, cy - 30), IRON, 3)
        st += LN("M %d %d Q %d %d %d %d" % (x - 2, cy - 26, x - 5, cy - 2, x - 2, cy + 22), IRONL, 1.6)
        for y in (cy - 14, cy + 6): st += CI(x - 2, y, 2.2, IRON2, 1.4)
    s += clip("hpbarrel", dome, st)
    s += P(dome, "none", 5)
    # the barrel's end (the outer lid), seen edge on, and the spigot
    s += EL(cx - 38, cy - 4, 7, 20, OAKL, 4, -8) + LN("M %d %d L %d %d" % (cx - 40, cy - 18, cx - 37, cy + 10), OAK2, 2)
    sx, sy = cx - 46, cy + 2
    s += RC(sx - 6, sy - 4, 12, 8, BRASS, 2, 3) + P("M %d %d L %d %d L %d %d L %d %d Z" % (sx - 6, sy + 2, sx - 10, sy + 12, sx - 4, sy + 12, sx - 1, sy + 4), BRASS, 3)
    s += RC(sx - 3, sy - 12, 6, 9, BRASS2, 2, 2.6)
    # a foam crest on top, where the barrel was tapped
    s += P("M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx - 18, cy - 22, cx - 16, cy - 36, cx - 6, cy - 32,
           cx - 2, cy - 42, cx + 8, cy - 32, cx + 18, cy - 34, cx + 16, cy - 22, cx, cy - 18, cx - 18, cy - 22), FOAM, 3.4)
    s += CI(cx - 6, cy - 28, 2.2, "#ffffff", 1.2) + CI(cx + 8, cy - 27, 1.8, "#ffffff", 1.2)
    return BOTH(s)

def pauldron_hoops():
    cx, cy = SH_C
    st = ""
    for dx in (-22, 14):
        x = cx + dx
        st += P("M %d %d Q %d %d %d %d L %d %d Q %d %d %d %d Z" % (x - 5, cy - 30, x - 9, cy, x - 5, cy + 30, x + 5, cy + 30, x + 1, cy, x + 5, cy - 30), "#ffffff", 0)
    return BOTH(clip("hpbarrelm", half_barrel(cx, cy), st))

# ---------------------------------------------------------------- chest: Crushfist's Brawler Vest (body space)
BUCKLE = (128, 186)
def mug(cx, cy, sc=1.0, foam=True):
    """a little tankard (the buckle and badges)"""
    s = RC(cx - 11 * sc, cy - 10 * sc, 22 * sc, 22 * sc, BRASS, 3 * sc, 3.2)
    s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f" % (cx + 11 * sc, cy - 6 * sc, cx + 21 * sc, cy - 6 * sc, cx + 20 * sc, cy + 2 * sc,
           cx + 19 * sc, cy + 6 * sc, cx + 15 * sc, cy + 8 * sc, cx + 11 * sc, cy + 7 * sc), "none", 3.2 * sc)
    s += LN("M %.1f %.1f L %.1f %.1f" % (cx - 11 * sc, cy - 2 * sc, cx + 11 * sc, cy - 2 * sc), BRASS2, 2 * sc)
    s += LN("M %.1f %.1f L %.1f %.1f" % (cx - 11 * sc, cy + 7 * sc, cx + 11 * sc, cy + 7 * sc), BRASS2, 2 * sc)
    s += LN("M %.1f %.1f L %.1f %.1f" % (cx - 6 * sc, cy - 6 * sc, cx - 6 * sc, cy + 9 * sc), BRASSL, 2 * sc)
    if foam:
        s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
            cx - 13 * sc, cy - 9 * sc, cx - 14 * sc, cy - 19 * sc, cx - 4 * sc, cy - 17 * sc, cx + 2 * sc, cy - 24 * sc, cx + 8 * sc, cy - 16 * sc,
            cx + 16 * sc, cy - 17 * sc, cx + 13 * sc, cy - 9 * sc, cx, cy - 7 * sc, cx - 13 * sc, cy - 9 * sc), FOAM, 3 * sc)
    return s

def chest():
    s = P(BODY_OUT, FOAM2, 5)
    inner = ""
    # shirt stripes
    for x in range(64, 200, 14): inner += LN("M %d 110 L %d 220" % (x, x), FOAMD, 2.2)
    # leather vest panels, open down the middle
    L = "M 60 110 L 112 124 Q 104 160 110 200 L 56 214 Z"
    inner += P(L, OAK, 4.5) + mirror(P(L, OAK, 4.5), 128)
    for side in (1, -1):
        g = ""
        g += LN("M 104 130 Q 98 162 102 196", OAK2, 2.4) + LN("M 70 124 Q 64 160 68 204", OAKL, 1.6, 0.8)
        for y in (140, 158, 176): g += CI(106, y, 3.2, BRASS, 2)
        # stitched pocket
        g += RC(70, 150, 22, 18, OAK2, 3, 2.6) + LN("M 72 156 L 90 156", OAKL, 1.4, 0.8)
        inner += g if side == 1 else mirror(g, 128)
    # laces across the open front
    for y in (136, 152, 168):
        inner += LN("M 110 %d L 146 %d M 110 %d L 146 %d" % (y, y + 10, y + 10, y), BRU2, 4) + LN("M 110 %d L 146 %d M 110 %d L 146 %d" % (y, y + 10, y + 10, y), BRU, 2)
    s += clip("hpbody", BODY_OUT, inner)
    s += P(BODY_OUT, "none", 5)
    # bruise-purple sash belt with the tankard buckle
    s += P("M 58 182 Q 128 194 198 182 L 198 198 Q 128 210 58 198 Z", BRU, 4) + LN("M 62 188 Q 128 199 194 188", BRUL, 1.8)
    s += P("M 168 196 Q 176 204 172 212 L 184 210 Q 186 202 180 194 Z", BRU2, 3)
    s += mug(*BUCKLE, sc=1.1)
    return s

def chest_brass():
    return clip("hpbuckm", "M 100 150 L 160 150 L 160 210 L 100 210 Z", RC(BUCKLE[0] - 12, BUCKLE[1] - 11, 24, 24, "#ffffff", 3, 0))

def chest_glow():
    return blur(CI(BUCKLE[0], BUCKLE[1] - 4, 18, AMBL, 0)) + CI(BUCKLE[0], BUCKLE[1] - 2, 5, "#fff6d0", 0)

# ---------------------------------------------------------------- cape: Deathulus' Tablecloth Cape (side drapes)
def gingham():
    g = ""
    for i in range(0, 260, 14):
        g += '<rect x="%d" y="90" width="8" height="140" fill="%s" opacity=".6"/>' % (i, RED)
        g += '<rect x="0" y="%d" width="256" height="8" fill="%s" opacity=".6"/>' % (i, RED)
    return g

def cape():
    s = "".join(P(p, FOAM2, 5) for p in DRAPE_OUT)
    s += "".join(clip("hpdrape%d" % i, p, gingham()) for i, p in enumerate(DRAPE_OUT))
    s += "".join(P(p, "none", 5) for p in DRAPE_OUT)
    s += "".join(P(p, RED2, 3) for p in DRAPE_IN)
    # ale stains and a brass clasp at each shoulder
    for side in DRAPE_EDGE:
        pts = qpts(*side, n=8)
        sg = 1 if pts[0][0] < 128 else -1
        x, y = pts[5]
        s += EL(x + sg * 14, y + 4, 8, 5, AMB, 0, 20 * sg) + EL(x + sg * 14, y + 4, 8, 5, "none", 0)
        s += '<ellipse cx="%.1f" cy="%.1f" rx="8" ry="5" fill="%s" opacity=".5"/>' % (x + sg * 14, y + 4, AMB2)
    for x, y in ((80, 116), (176, 116)): s += CI(x, y, 7, BRASS, 3.4) + CI(x - 2, y - 2, 2.4, BRASSL, 0)
    return s

def cape_hem(k):
    """a frilly foam-white hem along the bottom of each drape, rippling"""
    s = ""
    for side in DRAPE_EDGE:
        pts = qpts(*side, n=8)
        left = pts[0][0] < 128
        bx0 = 28 if left else 192
        bx1 = 66 if left else 230
        n = 5
        d = "M %.1f 204 " % bx0
        for i in range(n):
            x = bx0 + (bx1 - bx0) * (i + 0.5) / n
            w = 1 if (i + k) % 2 else 0
            d += "Q %.1f %.1f %.1f %.1f " % (x, 216 + w * 4, bx0 + (bx1 - bx0) * (i + 1) / n, 206 - (i == n - 1) * 2)
        d += "L %.1f 200 Q %.1f 206 %.1f 200 Z" % (bx1, (bx0 + bx1) / 2.0, bx0)
        s += P(d, FOAM, 3)
    return s

# ---------------------------------------------------------------- weapon: Crushfist's Bar Stool (right paw)
SEAT = (24, -124)   # the seat sits outward of the held leg (a stool is gripped by one leg at the seat's edge), clear of the face
STOOL_SC = 0.85
SEAT_R = 40
def stool():
    s = ""
    sx, sy = SEAT
    # the two far legs, hanging from the seat's far side and splaying down
    for x0, x1 in ((sx + 4, sx - 2), (sx + 30, sx + 22)):
        s += P("M %d %d L %d -40 L %d -40 L %d %d Z" % (x0 - 5, sy + 8, x1 - 4, x1 + 4, x0 + 5, sy + 8), OAK2, 4)
        s += RC(x1 - 6, -46, 12, 7, IRON, 2, 2.6)
    s += P("M -2 -72 L %d -72 L %d -64 L -2 -64 Z" % (sx + 28, sx + 28), OAK2, 3)
    # the held leg (the grip), joined to the seat near its inner edge
    s += P("M -6 %d L -5 36 L 5 36 L 6 %d Z" % (sy + 8, sy + 8), OAK, 4) + LN("M -2 %d L -1 30" % (sy + 14), OAKL, 1.8)
    for y in (-10, 6, 22): s += RC(-7, y, 14, 5, RED2, 2, 2.2)
    s += CI(0, 38, 5, IRON, 2.6)
    # the round seat, seen from below at an angle
    R = SEAT_R
    s += P("M %d %d L %d %d Q %d %d %d %d L %d %d Q %d %d %d %d Z" % (sx - R, sy, sx - R, sy + 11, sx, sy + 26, sx + R, sy + 11, sx + R, sy,
           sx, sy + 15, sx - R, sy), OAK2, 4)
    s += EL(sx, sy, R, 14, OAK, 4.5)
    s += EL(sx, sy, R - 11, 9, OAKL, 0) + EL(sx, sy, R - 17, 6, OAK, 0)
    s += LN("M %d %d Q %d %d %d %d" % (sx - R + 14, sy - 2, sx, sy + 4, sx + R - 14, sy - 3), OAK2, 1.6)
    for x in (-0.82, -0.43, 0, 0.43, 0.82):
        y = sy + 11 + (1 - x ** 2) * 13
        s += CI(sx + x * R, y - 2, 2.8, BRASS, 1.6)
    # an iron band round the seat edge
    s += LN("M %d %d Q %d %d %d %d" % (sx - R, sy + 6, sx, sy + 22, sx + R, sy + 6), IRON, 3)
    return RHAND(small(s))

def small(s): return '<g transform="scale(%.2f)">%s</g>' % (STOOL_SC, s)

def stool_mask():
    sx, sy = SEAT
    return RHAND(small(EL(sx, sy, SEAT_R - 11, 9, "#ffffff", 0)))

def stool_swoosh(k):
    """speed lines behind the seat as it swings"""
    sx, sy = SEAT
    s = ""
    for i, r in enumerate((52, 63, 74)):
        a0 = -122 + k * 8 + i * 4
        a1 = a0 + 50 - i * 8
        p = lambda a: (sx + 4 + math.cos(math.radians(a)) * r, sy + 16 + math.sin(math.radians(a)) * r * 0.8)
        d = "M %.1f %.1f A %.1f %.1f 0 0 1 %.1f %.1f" % (p(a0) + (r, r * 0.8) + p(a1))
        s += LN(d, INK, 7.4 - i) + LN(d, FOAM if i != 1 else BRUL, 4.2 - i * 0.6)
    return RHAND(small(s))

# ---------------------------------------------------------------- aura: Last Call (a swinging tavern lantern, foam and POW bursts)
PIV = (30, -6)
def lantern(k):
    ang = (-13, 0, 13)[k]
    s = LN("M %d %d L %d %d" % (PIV[0], PIV[1], PIV[0], PIV[1] + 26), INK, 4.4) + LN("M %d %d L %d %d" % (PIV[0], PIV[1], PIV[0], PIV[1] + 26), IRONL, 1.8)
    x, y = PIV[0], PIV[1] + 26
    s += CI(x, y + 3, 5, "none", 3)
    s += P("M %d %d L %d %d L %d %d Z" % (x - 12, y + 16, x, y + 6, x + 12, y + 16), IRON2, 3.4)
    s += RC(x - 12, y + 16, 24, 30, AMBL, 3, 3.6)
    s += RC(x - 7, y + 20, 14, 22, "#fff6c8", 2, 0)
    s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x - 4, y + 38, x - 4, y + 28, x, y + 24, x + 4, y + 28, x + 4, y + 38), AMB, 1.6)
    s += LN("M %d %d L %d %d M %d %d L %d %d" % (x - 12, y + 31, x + 12, y + 31, x, y + 16, x, y + 46), IRON2, 2.4)
    s += RC(x - 14, y + 44, 28, 6, IRON, 2, 3.2)
    s += CI(x, y + 54, 3, IRON2, 2)
    return '<g transform="rotate(%d %d %d)">%s</g>' % (ang, PIV[0], PIV[1], s)

def lantern_glow():
    x, y = PIV[0], PIV[1] + 57
    return blur(CI(x, y, 30, AMB, 0)) + blur(CI(x, y, 16, AMBL, 0))

def foam_floor():
    """a puffy bank of ale foam the cat sits in: overlapping puffs drawn as one cloud (outline pass, then fill)"""
    rnd = random.Random(5)
    puffs = []
    x = 30
    while x < 228:
        r = 9 + rnd.random() * 7
        puffs.append((x, 218 - rnd.random() * 5, r))
        x += r * 1.3
    puffs += [(x0, 226, 9) for x0 in range(36, 224, 16)]
    s = "".join(CI(x, y, r, FOAM, 8) for x, y, r in puffs)
    s += "".join('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>' % (x, y, r, FOAM) for x, y, r in puffs)
    s += "".join('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>' % (x + r * 0.15, y + r * 0.35, r * 0.6, FOAM2) for x, y, r in puffs[::2])
    for x, y, r in puffs[1::3]: s += EL(x - r * 0.35, y - r * 0.4, r * 0.3, r * 0.18, "#ffffff", 0, -30)
    # a few amber splashes of ale in the foam
    for x in (56, 200): s += EL(x, 228, 9, 3.5, AMB, 2)
    return s

SET = {
    "key": "halfpint", "name": "Half-Pint Brawler", "foreverDungeon": "halfpint", "lua": "HalfPintTavern", "file": "half_pint_tavern",
    "about": "Half-Pint Brawler set: a tavern brawl, given whole for finishing Half-Pint Tavern in WoW: Forever.",
    "preview_fur": "fur_silver",
    "pieces": [
        {"id": "set_halfpint_helm", "slot": "head", "kind": "head", "art": A("helm"), "name": "Crushfist's Tankard Helm", "rarity": 5,
         "icon": "INV_Drink_05", "boss": "Crushfist Bloodbreaker", "word": "helm",
         "svg": helm(), "layers": dict(frames(3, helm_foam), rim=helm_rim_mask(), drop=foam_drop_sprite()),
         "anim": [
             {"kind": "flip", "keys": [K(A("helm"), "fl%d" % i) for i in (1, 2, 3, 2)], "fps": 5},
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("helm"), "rim"), "scale": 90, "vx": 46, "vy": 0, "color": [1, 0.92, 0.6], "blend": "ADD", "alpha": 0.9},
             {"kind": "particles", "sprite": "k_" + A("helm") + "_drop", "n": 4, "box": list(H(40, 126)) + list(H(54, 130)), "vx": [-4, 4], "vy": [50, 80],
              "life": [0.6, 0.9], "size": [18, 26], "at": "front"},
             {"kind": "particles", "sprite": "k_" + A("helm") + "_drop", "n": 4, "box": list(H(202, 126)) + list(H(216, 130)), "vx": [-4, 4], "vy": [50, 80],
              "life": [0.6, 0.9], "size": [18, 26], "at": "front"},
             {"kind": "glint", "sprite": "a_spark", "n": 2, "spots": [box(H(220, 26), 24, 24), box(H(128, 76), 60, 4)], "size": [18, 26], "gap": [0.5, 1.4],
              "color": [1, 0.92, 0.6], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_halfpint_shoulders", "slot": "shoulder", "kind": "shoulder", "art": A("shoulders"), "name": "Deathulus' Barrel-Hoop Pauldrons", "rarity": 4,
         "icon": "INV_Shoulder_08", "boss": "Deathulus", "word": "shoulders",
         "svg": pauldron(), "layers": {"hoops": pauldron_hoops(), "drop": ale_drop_sprite()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("shoulders"), "hoops"), "scale": 80, "vx": 0, "vy": 50, "color": [0.85, 0.92, 1.0], "blend": "ADD", "alpha": 0.9},
             {"kind": "particles", "sprite": "k_" + A("shoulders") + "_drop", "n": 3, "box": box(B(SH_C[0] - 53, SH_C[1] + 16), 2, 2), "vx": [0, 0], "vy": [70, 100],
              "life": [0.5, 0.7], "size": [18, 24], "at": "front"},
             {"kind": "particles", "sprite": "k_" + A("shoulders") + "_drop", "n": 3, "box": box(B(256 - SH_C[0] + 53, SH_C[1] + 16), 2, 2), "vx": [0, 0], "vy": [70, 100],
              "life": [0.5, 0.7], "size": [18, 24], "at": "front"},
             {"kind": "glint", "sprite": "a_spark", "n": 2, "spots": "pieceSides", "size": [16, 24], "gap": [0.5, 1.4], "color": [1, 0.95, 0.75], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_halfpint_chest", "slot": "chest", "kind": "chest", "art": A("chest"), "name": "Crushfist's Brawler Vest", "rarity": 4,
         "icon": "INV_Chest_Leather_07", "boss": "Crushfist Bloodbreaker", "word": "vest",
         "svg": chest(), "layers": {"brass": chest_brass(), "glow": chest_glow(), "bubble": ale_bubble_sprite()},
         "anim": [
             {"kind": "pulse", "key": K(A("chest"), "glow"), "a": [0.15, 0.85], "speed": 2.4, "blend": "ADD"},
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("chest"), "brass"), "scale": 60, "vx": 40, "vy": 0, "color": [1, 0.92, 0.6], "blend": "ADD", "alpha": 0.9},
             {"kind": "particles", "sprite": "k_" + A("chest") + "_bubble", "n": 4, "box": box(B(BUCKLE[0], BUCKLE[1] - 24), 10, 2), "vx": [-10, 10], "vy": [-40, -24],
              "life": [0.8, 1.2], "size": [12, 18], "sway": 4, "at": "front"},
         ]},
        {"id": "set_halfpint_cape", "slot": "back", "kind": "back", "art": A("cape"), "name": "Deathulus' Tablecloth Cape", "rarity": 4,
         "icon": "INV_Misc_Cape_18", "boss": "Deathulus", "word": "cape",
         "svg": cape(), "layers": dict(frames(2, cape_hem), drop=ale_drop_sprite()),
         "anim": [
             {"kind": "flip", "keys": [K(A("cape"), "fl1"), K(A("cape"), "fl2")], "fps": 3},
             {"kind": "particles", "sprite": "k_" + A("cape") + "_drop", "n": 3, "box": list(B(32, 214)) + list(B(62, 218)), "vx": [0, 0], "vy": [60, 90],
              "life": [0.5, 0.8], "size": [18, 24], "at": "behind"},
             {"kind": "particles", "sprite": "k_" + A("cape") + "_drop", "n": 3, "box": list(B(194, 214)) + list(B(224, 218)), "vx": [0, 0], "vy": [60, 90],
              "life": [0.5, 0.8], "size": [18, 24], "at": "behind"},
         ]},
        {"id": "set_halfpint_stool", "slot": "main", "kind": "weapon", "art": A("stool"), "name": "Crushfist's Bar Stool", "rarity": 5,
         "icon": "INV_Misc_Bowl_01", "boss": "Crushfist Bloodbreaker", "word": "bar stool",
         "svg": stool(), "layers": dict(frames(3, stool_swoosh), seat=stool_mask(), pow=pow_sprite()),
         "anim": [
             {"kind": "flip", "keys": [K(A("stool"), "fl%d" % i) for i in (1, 2, 3, 2)], "fps": 8, "at": "behind"},
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("stool"), "seat"), "scale": 80, "vx": 36, "vy": 0, "color": [1, 0.9, 0.7], "blend": "ADD", "alpha": 0.6},
             {"kind": "glint", "sprite": "k_" + A("stool") + "_pow", "n": 1, "spots": [box(HAND((SEAT[0] + 4) * STOOL_SC, (SEAT[1] - 52) * STOOL_SC), 16, 12)], "size": [110, 140],
              "life": 0.7, "gap": [0.8, 1.6], "at": "front"},
         ]},
        {"id": "set_halfpint_aura", "slot": "effect", "kind": "effect", "art": FX, "name": "Deathulus' Last Call", "rarity": 4,
         "icon": "INV_Drink_04", "boss": "Deathulus", "word": "aura", "glow": (1.0, 0.72, 0.3),
         "fx": {"layer": "back", "anim": "pulse"},
         "layers": dict(frames(3, lantern), glow=lantern_glow(), foam=foam_floor(), bubble=ale_bubble_sprite(), pow=pow_sprite()),
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [1.0, 0.66, 0.22], "a": [0.2, 0.45], "speed": 1.2, "blend": "ADD", "at": "behind"},
             {"kind": "pulse", "key": K(FX, "glow"), "a": [0.45, 0.95], "speed": 3.0, "flicker": True, "blend": "ADD", "at": "behind"},
             {"kind": "flip", "keys": [K(FX, "fl%d" % i) for i in (1, 2, 3, 2)], "fps": 3, "at": "behind"},
             {"kind": "particles", "sprite": "k_" + FX + "_bubble", "n": 7, "box": [40, 430, 472, 456], "vx": [-8, 8], "vy": [-70, -40], "life": [1.8, 2.6],
              "size": [26, 40], "sway": 8, "at": "front"},
             {"kind": "glint", "sprite": "k_" + FX + "_pow", "n": 2, "spots": [[24, 150, 110, 300], [402, 150, 488, 300], [60, 20, 140, 90]], "size": [110, 150],
              "life": 0.7, "gap": [0.9, 2.0], "at": "front"},
             {"kind": "pulse", "key": K(FX, "foam"), "a": [0.92, 1.0], "speed": 1.0, "at": "behind"},
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
