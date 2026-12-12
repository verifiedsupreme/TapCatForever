"""Onyxia's Brood set (1.9.0): the Broodmother's trophy, one black dragon from horns to fire.
The cat sits in Onyxia's open jaws. Her upper jaw is thrown back over its head, so from the front you look
up into her molten throat, framed by a V of bone fangs meeting at her snout and its two burning nostrils;
her lower jaw runs round the cat's face to under its chin (never over its eyes or mouth). Her glossy black
head, lit violet at the edges, covers the top of its head, her molten gold eyes glare from either side of
the upper jaw, long bone horns sweep up and out, and black spikes break out at her jaw hinges. Her wings
rise in a V from the cat's shoulder blades, black membrane deepening to violet, and beat; with animations
off they stay spread. Glossy black spaulders with two bone claws rising from each and one molten seam, a
black breastplate with a narrow molten chevron belly, the Broodfang Reaver (an obsidian crescent axe with
a molten edge, held up at the right, its haft outside the cat's face), and Deep Breath: a pool of
dragonfire round the cat's feet with a few tall tongues of flame up its sides, embers and dark smoke (and
the pool still burning, smaller, with animations off).
Three Onyxian whelps (glossy black, violet wings, glowing orange eyes and bellies) fly a loop round the helm,
in front of her brow on the near side (mostly clear of her eyes) and behind her horns and snout on the far side,
smaller and darker there, flapping, turning round at the ends of the loop, trailing embers, with a little puff
of fire now and then, all inside the canvas; with animations off they sit round the helm in a still pose (the helm's own drawing; animated, it swaps to the helm alone).
Glow: molten light leaking round her fangs and from cracks between her scales, a violet vein with runes up
each horn, a hot rim under the jaw, her throat and eyes pulsing slowly, glowing violet veins in the wings with
the fire's heat on their trailing edge, a heat halo behind the cat from the pool of fire.
Three colours: glossy black with a violet rim light, ivory bone (horns, fangs and claws only), molten
orange and gold. Black pieces skip the cel shading (its white edge turned thin black spikes grey).
Given whole only for killing Onyxia in WoW with TapCatForever on (RealDungeons.lua), never in Adventure.
  python3 tools/sets/onyxias_brood.py            -> Art/v/k_onyxia_*.tga, Art/onyxia_*.tga, Sets/OnyxiasBrood.lua
  python3 tools/set_preview.py tools/sets/onyxias_brood.py <out>   -> animated preview
Everything here is drawn in body space (no HEAD wrapper), on the cat as tools/vector_items.py places it:
ears at (72, 16) and (184, 16), eyes at (104, 82) and (152, 82) (radius 8), nose (128, 94), head sides
x 60..196, chin y 124, shoulders (74, 120) and (182, 120), paws y 168..198, feet y 214. The canvas runs
from x 0 to 256 and y -16 to 240 in body space. Nothing comes within 8 canvas units (4 here) of its edges
and only a faint glow within 16 (test_onyxia_set checks), so the set's outline is its own: horns, snout
and wing tips on top, wings at the sides, the fire pool narrowing under the feet, never the canvas square.
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: glossy black dragon scale with a violet rim light, ivory bone, molten dragonfire and gold
K0, K1, K2, K3 = "#09070d", "#141019", "#211a2b", "#33284a"
RIM, RIM2 = "#9b6bff", "#c3a4ff"
DEEP, DEEP2 = "#3a1a6e", "#5a2aa8"
BONE2, BONED = "#d9c7a0", "#8f7a58"
F1, F2, F3, F4 = "#ff4a14", "#ff8c1e", "#ffc83a", "#fff6cf"
GOLD, GOLD2, GOLDC = "#ff9a10", "#ffd23c", "#fff3b0"
MAW = "#3c0907"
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

def halo(d, col, w=8, sd=4, op=0.8):
    """a soft coloured glow round a shape (drawn behind it), so black reads on a dark background"""
    return blur('<path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round" opacity="%s"/>' % (d, col, col, w, op), sd)

def GRAD(gid, stops, x1=0, y1=0, x2=0, y2=1):
    st = "".join('<stop offset="%s" stop-color="%s"%s/>' % (o, c[0] if isinstance(c, tuple) else c,
                 (' stop-opacity="%s"' % c[1]) if isinstance(c, tuple) else "") for o, c in stops)
    return '<defs><linearGradient id="%s" x1="%s" y1="%s" x2="%s" y2="%s">%s</linearGradient></defs>' % (gid, x1, y1, x2, y2, st)

def RGRAD(gid, stops, cx=0.5, cy=0.5, r=0.5):
    st = "".join('<stop offset="%s" stop-color="%s" stop-opacity="%s"/>' % (o, c, a) for o, c, a in stops)
    return '<defs><radialGradient id="%s" cx="%s" cy="%s" r="%s">%s</radialGradient></defs>' % (gid, cx, cy, r, st)

GK = GRAD("ogk", [(0, "#3a2c5c"), (0.3, "#1c1530"), (1, "#0a080e")])
GB = GRAD("ogb", [(0, "#fffaf0"), (0.55, "#efe2c4"), (1, "#c4ad82")], x2=1, y2=1)
GE = GRAD("oge", [(0, GOLDC), (0.45, GOLD2), (1, GOLD)])
GHI = RGRAD("oghi", [(0, "#e8dcff", 0.55), (0.5, "#b89cff", 0.18), (1, "#9b6bff", 0)])
DEFS_ALL = GK + GB + GE + GHI
def url(gid): return "url(#%s)" % gid

def gloss(d, base="ogk", rim=RIM, k=(2.2, 2.6), ink=4.0, hi=None):
    """a glossy black shape: a thin violet rim light along its upper-left edges, one broad soft highlight
    (hi = (cx, cy, rx, ry)) and the ink outline"""
    c1 = uid("g")
    kx, ky = k
    s = '<defs><clipPath id="%s"><path d="%s"/></clipPath></defs>' % (c1, d)
    s += '<g clip-path="url(#%s)">' % c1
    s += '<path d="%s" fill="%s"/>' % (d, rim)
    s += '<path d="%s" fill="%s" transform="translate(%.1f %.1f)"/>' % (d, url(base), kx, ky)
    if hi:
        s += '<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="url(#oghi)"/>' % hi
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

def fang(x, y, L, w, down=True, lean=0.0, col=None, ink=2.6):
    """a fang hanging from (x, y) (or standing on it if down is False), length L, half-width w"""
    sg = 1 if down else -1
    tx, ty = x + lean, y + sg * L
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x - w, y, x - w * 0.7 + lean * 0.3, y + sg * L * 0.6, tx, ty,
                                                                     x + w * 0.9 + lean * 0.4, y + sg * L * 0.5, x + w, y)
    return P(d, col or url("ogb"), ink)

def horn(base_a, base_b, c1, c2, tip, rings=3, ink=4.0):
    """a long polished bone horn: base_a -> tip along the outer curve (control c1), tip -> base_b along the
    inner one (c2); ridges across it, darkening to a black point, a white shine along the outer side"""
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (base_a + c1 + tip + c2 + base_b)
    s = P(d, url("ogb"), 0)
    poly = [qb(base_a, c1, tip, 0.72 + 0.28 * i / 8.0) for i in range(9)] + [qb(tip, c2, base_b, 0.28 * i / 8.0) for i in range(1, 9)]
    s += P(pts_d(poly, True), K2, 0)
    for k in range(1, rings + 1):
        t = 0.1 + 0.55 * k / float(rings + 1)
        a, b = qb(base_a, c1, tip, t), qb(tip, c2, base_b, 1 - t)
        s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (a + ((a[0] + b[0]) / 2 + 1.5, (a[1] + b[1]) / 2 + 2) + b), BONED, 1.8, .8)
    g = []
    for i in range(8):
        t = 0.08 + 0.55 * i / 7.0
        o, n = qb(base_a, c1, tip, t), qb(tip, c2, base_b, 1 - t)
        g.append((o[0] * 0.7 + n[0] * 0.3, o[1] * 0.7 + n[1] * 0.3))
    s += LN(pts_d(g), "#ffffff", 2.2, .75)
    return s + P(d, "none", ink)

def spike(base_a, base_b, c, tip, ink=3.4, rim=RIM, claw=0.0):
    """a curved black spike (frill or claw): base_a -> tip -> base_b, bulging towards c; a violet rim light
    on its outer side and, with claw > 0, a bone tip over that last part of it"""
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (base_a + c + tip + ((c[0] + base_b[0]) / 2, (c[1] + base_b[1]) / 2) + base_b)
    s = P(d, K1, 0)
    s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (base_a + c + tip), rim, 2.2, .95)
    if claw:
        pts = [qb(base_a, c, tip, 1 - claw + claw * i / 6.0) for i in range(7)]
        m = ((c[0] + base_b[0]) / 2, (c[1] + base_b[1]) / 2)
        pts += [qb(tip, m, base_b, claw * i / 6.0) for i in range(1, 7)]
        s += P(pts_d(pts, True), url("ogb"), 0)
    return s + P(d, "none", ink)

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

# ================================================================ Onyxian whelps (circling the helm)
# Little black whelps, side view, flying right: a big head with a short snout and two bone horns, a glowing
# orange eye, a molten belly, a curling tail with a spade tip and bat wings with violet membranes. Drawn in
# their own units (about 44 wide, 1 unit = 1 body unit at scale 1) round WC, WS times their size so the
# texture stays crisp; the orbit layer shrinks them back (CatAnim.lua "orbit").
WC = (128, 112)        # body space: canvas (256, 256), the orbit's anchor
WS = 3.0
WSCALE = 1.25          # whelp size on the near side of the loop (body units per whelp unit)
GWB = GRAD("ogwb", [(0, "#24123f"), (0.55, "#4a2390"), (1, "#7a46e0")], x1=1, y1=1, x2=0, y2=0)
GWF = GRAD("ogwf", [(0, "#120a20"), (1, "#3a1c70")], x1=1, y1=1, x2=0, y2=0)
# (angle, distance) from the shoulder of the wrist and the three finger tips, wings up / level / down
W_UP = [(-104, 12), (-88, 25), (-116, 24), (-142, 19)]
W_MID = [(-158, 12), (-138, 24), (-162, 23), (176, 17)]
W_DOWN = [(150, 11), (122, 21), (148, 21), (172, 16)]
W_POSES = [W_UP, W_MID, W_DOWN]
W_SH = (1.5, -3.5)

def whelp_wing(pose, far=False):
    sh = (W_SH[0] + (2.5 if far else 0), W_SH[1] - (1.5 if far else 0))
    sc = 0.82 if far else 1.0
    pts = [(sh[0] + r * sc * math.cos(math.radians(a)), sh[1] + r * sc * math.sin(math.radians(a))) for a, r in pose]
    W, tips = pts[0], pts[1:]
    back = (sh[0] - 7.5, sh[1] + 2.5)
    d = "M %.1f %.1f L %.1f %.1f L %.1f %.1f" % (sh + W + tips[0])
    prev = tips[0]
    for t in tips[1:] + [back]:
        mx_, my_ = (prev[0] + t[0]) / 2.0, (prev[1] + t[1]) / 2.0
        c = (mx_ + (W[0] - mx_) * 0.35, my_ + (W[1] - my_) * 0.35)
        d += " Q %.1f %.1f %.1f %.1f" % (c + t)
        prev = t
    d += " Z"
    if far:
        return P(d, url("ogwf"), 1.5) + LN("M %.1f %.1f L %.1f %.1f" % (sh + W), K2, 1.6)
    s = halo(d, RIM, 1.6, 0.8, 0.7)
    s += P(d, url("ogwb"), 1.6)
    # glowing violet veins along the fingers
    for t in tips:
        dd = "M %.1f %.1f L %.1f %.1f" % (W + t)
        s += blur(LN(dd, RIM2, 1.4, .9), 0.5) + LN(dd, "#e2d2ff", 0.55, .95)
    arm = "M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (sh + ((sh[0] + W[0]) / 2 + 1.2, (sh[1] + W[1]) / 2 - 1.2) + W)
    s += LN(arm, INK, 2.6) + LN(arm, K2, 1.2) + LN(arm, RIM2, 0.5, .9)
    s += P("M %.1f %.1f l -1.2 -2.6 l 2.4 0.6 Z" % W, url("ogb"), 0.8)
    return s

W_BODY = "M -9 2 C -9 -4 -2 -7 4 -6 C 9 -5 11 0 9 4.5 C 6.5 8.5 -4 9 -9 2 Z"
W_HEAD = ("M 4 -6 C 4 -12 9 -16 14 -14.5 C 17 -13.5 18 -11.5 21.5 -10.5 C 23.5 -10 24 -7.5 22.5 -6.5 "
          "C 20.5 -5 17 -5 14.5 -3.5 C 11 -1.5 6 -1 4 -6 Z")
W_TAIL = "M -8 0 C -14 0 -19 -1 -23 -6 C -21.5 -2 -18.5 2.5 -13 4 C -11 4.5 -9 4.5 -7 4 Z"
W_SPADE = "M -23 -6 L -28.5 -7.5 L -25 -3 L -26.5 1 L -21.6 -3.2 Z"
W_BELLY = "M 15 -4.5 C 10 -2 7 1 3 5 C -1 7.5 -6 7 -9 3"

def whelp(beat, glow=True):
    """one whelp, flying right, its wings at pose beat (0 up, 1 level, 2 down); drawn round (0, 0)"""
    s = DEFS_ALL + GWB + GWF
    if glow:
        # a soft violet glow round it and a warm one under its belly, so the black reads on any background
        s += halo(W_BODY + " " + W_HEAD, RIM, 2.4, 1.3, 0.75)
        s += blur(LN(W_BELLY, F2, 4.5, .55), 2.2)
    s += whelp_wing(W_POSES[beat], far=True)
    s += P(W_TAIL, K1, 1.5) + LN("M -9 0.5 C -14 0.5 -19 -1 -22.5 -5.5", RIM, 0.8, .9)
    s += P(W_SPADE, K1, 1.4) + LN("M -23.5 -6 L -27.8 -7.2", RIM2, 0.7, .9)
    # little legs tucked under, bone claws
    for x in (-3.5, 3.5):
        s += P("M %.1f 5 C %.1f 9 %.1f 10 %.1f 10.5 L %.1f 9 C %.1f 8 %.1f 7 %.1f 5 Z" % (x - 2, x - 2, x - 0.5, x + 1.5, x + 1.8, x + 1, x + 1, x + 1.5), K1, 1.2)
    s += gloss(W_BODY, k=(0.7, 0.9), ink=1.7, hi=(-2, -4.5, 5, 2.4))
    # the molten belly: glowing scale plates along its underside, clipped to the body and neck
    cid = uid("wb")
    s += '<defs><clipPath id="%s"><path d="%s"/><path d="%s"/></clipPath></defs>' % (cid, W_BODY, W_HEAD)
    plates = LN(W_BELLY, "#ff6a18", 5.2) + LN(W_BELLY, F3, 2.4, .9)
    segs = (((15, -4.5), (10, -2), (7, 1), (3, 5)), ((3, 5), (-1, 7.5), (-6, 7), (-9, 3)))
    for seg, t in ((0, 0.4), (0, 0.85), (1, 0.3), (1, 0.7)):
        a, b = cub(*(segs[seg] + (t,))), cub(*(segs[seg] + (t + 0.02,)))
        nx, ny = -(b[1] - a[1]), b[0] - a[0]
        ln = math.hypot(nx, ny); nx, ny = nx / ln * 3, ny / ln * 3
        plates += LN("M %.1f %.1f L %.1f %.1f" % (a[0] - nx, a[1] - ny, a[0] + nx, a[1] + ny), "#a32a0a", 0.7, .8)
    s += '<g clip-path="url(#%s)">%s</g>' % (cid, plates)
    s += P(W_BODY, "none", 1.7)
    # head: horns first, then the head itself
    for (bx, by), (tx, ty), (qx, qy) in (((8.5, -13.5), (3.5, -19.5), (4.5, -15)), ((12, -14.8), (9.5, -21), (9.5, -17))):
        s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (bx - 1.6, by + 0.6, qx, qy, tx, ty, qx + 2.2, qy + 0.6, bx + 1.6, by - 0.2), url("ogb"), 1.1)
    s += gloss(W_HEAD, k=(0.7, 0.9), ink=1.7, hi=(11, -13, 4, 2))
    # a molten mouth line and nostril
    s += LN("M 23 -7 C 20 -6.2 17.5 -5.6 15.5 -4.8", "#ff5a14", 1.1) + CI(21.2, -10.4, 0.7, F3, 0)
    # the eye: bright gold, glowing, a slit pupil
    s += blur(CI(15, -10.2, 3.6, F2), 1.0) + blur(CI(15, -10.2, 2.4, GOLD2), 0.6)
    s += P("M 11.6 -10.4 Q 14.8 -14 18.2 -10.2 Q 14.8 -7.8 11.6 -10.4 Z", url("oge"), 0.9) + CI(13.6, -11, 0.6, "#ffffff", 0)
    s += EL(15.2, -10.4, 0.6, 1.6, "#3a0a04", 0)
    s += whelp_wing(W_POSES[beat])
    return s

def whelp_puff():
    """a little breath of fire from the whelp's mouth, drawn round the same point as the whelp"""
    s = blur(EL(28, -8, 7, 3.5, F2, 0), 1.6)
    s += '<g transform="rotate(100 23.5 -7.5)">%s</g>' % flame(23.5, -7.5, 11, 3.2, ink=1.3)
    return s

def at_whelp(body, x=WC[0], y=WC[1], sc=WS, flip=False):
    return '<g transform="translate(%.2f %.2f) scale(%.3f %.3f)">%s</g>' % (x, y, -sc if flip else sc, sc, body)

# the loop round the helm (canvas units, as CatAnim.lua's orbit takes it): centred above her snout, wide enough
# that a whelp is clear of the head where it changes sides, a flatter near half (DIP) that crosses her
# brow and spends little time over her eyes, and high enough on the far side to pass behind her snout and horn tips; nothing leaves the
# canvas, wings up on the far side, on small cats too (test_onyxia_set flies a lap and checks)
ORBIT_C, ORBIT_R = (256, 78), (184, 30)
DIP = -16              # the near half's front sits this much higher (eased in): flatter there, so a whelp
                       # crossing in front of her eyes covers one for about an eighth of the lap, not a third
DEPTH, DIM = (0.5, 1.0), 0.5
def orbit_pose(th):
    """where a whelp is at angle th (degrees) of the loop: body-space x, y, its size and whether it is on
    the near side and flying left (the loop runs left along its near side)"""
    sn, cs = math.sin(math.radians(th)), math.cos(math.radians(th))
    cx, cy = ORBIT_C[0] + ORBIT_R[0] * cs, ORBIT_C[1] + ORBIT_R[1] * sn + (DIP * sn * sn if sn > 0 else 0)
    k = 0.5 + 0.5 * sn
    return cx / 2.0, cy / 2.0 - 16, WSCALE * (DEPTH[0] + (DEPTH[1] - DEPTH[0]) * k), sn >= 0, sn > 0, DIM + (1 - DIM) * k
STILL = ((30, 0), (150, 2), (258, 1))      # (angle, wing pose) of the three whelps with animations off
def still_whelps(near):
    s = ""
    for th, beat in STILL:
        x, y, sc, isnear, left, d = orbit_pose(th)
        if isnear != near: continue
        w = at_whelp(whelp(beat), x, y, sc, left)
        s += w if d > 0.97 else '<g style="filter: brightness(%.2f)">%s</g>' % (d, w)
    return s

# ================================================================ helm: Onyxia's head, jaws wide (body space)
# The cat sits in Onyxia's open mouth. Her upper jaw is thrown back over its head: from the front you look
# up into her molten throat and palate, framed by a V of bone fangs that meets at the tip of her snout
# (two flared nostrils on top). Her lower jaw runs round the cat's face to under its chin, fangs up. Her
# head, black and glossy with a violet rim light, covers the top of the cat's head; her molten gold eyes
# glare from either side of the upper jaw, long bone horns sweep up and back from her temples and spiked
# frills break out at her jaw hinges. Nothing covers the cat's eyes or mouth.
HEAD = ("M 46 70 C 38 54 40 34 52 22 C 62 12 78 8 92 12 C 100 14 104 18 106 22 "
        "L 150 22 C 152 18 156 14 164 12 C 178 8 194 12 204 22 C 216 34 218 54 210 70 "
        "C 196 64 180 62 166 63 L 90 63 C 76 62 60 64 46 70 Z")
# the upper jaw seen from below: the black outer rim, and the palate inside it
UJAW = ("M 86 64 C 90 46 104 22 116 6 C 119 1 123 -2 128 -2 C 133 -2 137 1 140 6 "
        "C 152 22 166 46 170 64 C 158 60 142 58 128 58 C 114 58 98 60 86 64 Z")
PALATE = ("M 98 62 C 102 48 112 30 122 16 C 124 13 126 12 128 12 C 130 12 132 13 134 16 "
          "C 144 30 154 48 158 62 C 148 60 138 59 128 59 C 118 59 108 60 98 62 Z")
PAL_L = ((99, 60), (106, 44), (114, 30), (123, 16))   # the left edge of the palate, base to tip
NOSTRILS = ((122, 4), (134, 4))
EYES = ((76, 40), (180, 40))
JAW = ("M 50 64 C 42 78 42 100 52 114 C 66 130 96 138 128 138 C 160 138 190 130 204 114 C 214 100 214 78 206 64 "
       "C 204 78 202 92 196 102 C 186 118 160 126 128 126 C 96 126 70 118 60 102 C 54 92 52 78 50 64 Z")
JAW_IN = "M 52 70 C 54 84 56 94 62 103 C 72 118 98 126 128 126 C 158 126 184 118 194 103 C 200 94 202 84 204 70"
BROW_IN = "M 50 69 C 62 64 76 62 90 63 L 166 63 C 180 62 194 64 206 69"

def eye(ex, ey, sx, glow=True):
    """a molten gold dragon eye, slanting down towards her snout, black slit pupil, white glint"""
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (ex - sx * 14, ey - 5, ex - sx * 2, ey - 11, ex + sx * 13, ey + 4,
                                                                     ex - sx * 2, ey + 8, ex - sx * 14, ey - 5)
    s = ""
    if glow: s += blur(EL(ex, ey, 18, 10, F1, 0, rot=sx * -18), 4) + blur(EL(ex, ey, 14, 7, GOLD, 0, rot=sx * -18), 2.2)
    s += P(d, url("oge"), 3.0)
    s += EL(ex + sx * 0.5, ey, 2.0, 6.2, K0, 0, rot=sx * -8)
    s += CI(ex - sx * 6, ey - 3.5, 2.0, "#ffffff", 0)
    return s

def nostril(nx, ny, sx, glow=True):
    """a flared nostril on the tip of her snout, slanting out, molten inside"""
    s = ""
    if glow: s += blur(EL(nx, ny, 7, 4.5, F2, 0, rot=sx * -30), 2.2)
    s += EL(nx, ny, 4.6, 2.6, MAW, 2.2, rot=sx * -30) + EL(nx + sx * 0.4, ny + 0.3, 3.0, 1.3, F3, 0, rot=sx * -30)
    return s

GPAL = RGRAD("ogpal", [(0, F4, 1), (0.25, F3, 1), (0.55, F2, 1), (0.8, "#d8360e", 1), (1, "#6e1006", 1)], cx=0.5, cy=0.9, r=0.75)
def palate(bright=False):
    """her throat and palate glowing like a forge, ridged, under the V of fangs"""
    s = GPAL + P(PALATE, url("ogpal"), 0)
    for y in (24, 34, 44, 53):
        w = (y - 12) * 0.62
        s += LN("M %.1f %.1f Q 128 %.1f %.1f %.1f" % (128 - w, y + 2, y - 3, 128 + w, y + 2), "#b02a0a", 1.6, .55 if not bright else .3)
    return s

def frill():
    """black spikes breaking out from her left jaw hinge (mirror for the right)"""
    s = spike((50, 62), (50, 74), (38, 60), (26, 58), ink=3.0)
    s += spike((48, 80), (52, 92), (38, 86), (30, 98), ink=3.0)
    return s

# molten cracks between her scales (left side; the helm mirrors them): under each eye, by the horn root and
# along the bottom of the lower jaw, clear of the cat's face
CRACKS = ["M 46 53 Q 52 61 60 56", "M 59 57 Q 66 65 74 59",
          "M 55 19 Q 60 27 68 23",
          "M 86 127 Q 92 134 100 130", "M 100 131 Q 107 137 115 132"]
def cracks(width=1.0):
    s = ""
    for d in CRACKS:
        s += LN(d, "#2a0805", 3.2 * width) + LN(d, F1, 1.8 * width) + LN(d, F3, 0.7 * width, .9)
    return s + mirror(s, 128)

def crack_glow():
    s = ""
    for d in CRACKS: s += LN(d, F2, 6)
    return blur(s + mirror(s, 128), 2.4)

def horn_vein(base_a, base_b, c1, c2, tip):
    """a glowing violet vein running up the middle of a horn, with three rune marks across it"""
    mid = [((qb(base_a, c1, tip, t)[0] + qb(tip, c2, base_b, 1 - t)[0]) / 2, (qb(base_a, c1, tip, t)[1] + qb(tip, c2, base_b, 1 - t)[1]) / 2)
           for t in [0.06 + 0.62 * i / 10.0 for i in range(11)]]
    d = pts_d(mid)
    s = blur(LN(d, RIM, 3.6, .9), 1.4) + LN(d, "#4a2a8a", 2.0) + LN(d, RIM2, 1.0) + LN(d, "#f0e6ff", 0.45, .9)
    for i in (2, 5, 8):
        (x0, y0), (x1, y1) = mid[i - 1], mid[i + 1]
        nx, ny = -(y1 - y0), x1 - x0
        ln = math.hypot(nx, ny); nx, ny = nx / ln * 3.4, ny / ln * 3.4
        x, y = mid[i]
        r = "M %.1f %.1f L %.1f %.1f L %.1f %.1f" % (x - nx, y - ny, x + (x1 - x0) * 0.35, y + (y1 - y0) * 0.35, x + nx, y + ny)
        s += blur(LN(r, RIM, 2.8, .8), 1.0) + LN(r, "#4a2a8a", 1.6) + LN(r, RIM2, 0.8)
    return s

HORN = ((82, 22), (100, 16), (70, 2), (84, -4), (46, -6))
UFANGS = ((60, 66, 24, 5.2, 3), (74, 64, 13, 3.6, 1.5))
LFANGS = ((64, 108, 14, 4.2, 3), (78, 118, 9, 3.2, 2))
def fang_light():
    """molten light leaking round her fangs, as if her throat shone through her teeth"""
    s = ""
    for x, y, L, w, lean in UFANGS: s += fang(x, y + 1, L + 3, w + 2.6, lean=lean, col=F2, ink=0)
    for x, y, L, w, lean in LFANGS: s += fang(x, y - 1, L + 3, w + 2.4, down=False, lean=lean, col=F2, ink=0)
    return blur(s + mirror(s, 128), 2.2)

def helm(static=True, whelps=True):
    """Onyxia's head; static: the glows the pulse layer brightens are drawn in too (always, now); whelps: the
    three whelps in their still pose (the helm's own drawing, what shows with animations off): two in front,
    beside her eyes and clear of them, and the far one behind her left horn and snout"""
    s = DEFS_ALL
    # a violet glow round the head so the black reads on a dark background, and the fire pool's heat under it
    s += halo(JAW, F1, 7, 4, 0.6) + halo(HEAD, RIM, 6, 3, 0.6) + halo(UJAW, RIM, 6, 3, 0.6)
    if whelps: s += still_whelps(False)
    # the great horns, from her temples, sweeping up and back, a violet vein glowing up each one
    hn = horn(*HORN, rings=2, ink=3.6) + horn_vein(*HORN)
    # jaw-hinge spikes and the lower jaw with its fangs, round the cat's face; molten light round every fang
    fr = frill()
    s += fr + mirror(fr, 128)
    s += fang_light()
    for x, y, L, w, lean in LFANGS:
        s += fang(x, y, L, w, down=False, lean=lean) + fang(256 - x, y, L, w, down=False, lean=-lean)
    s += gloss(JAW, k=(1.8, 2.4), ink=4, hi=(84, 116, 26, 8))
    # a hot rim along the bottom of the jaw: the fire pool's light from below
    cid = uid("jr")
    s += '<defs><clipPath id="%s"><path d="%s"/></clipPath></defs>' % (cid, JAW)
    s += '<g clip-path="url(#%s)">%s</g>' % (cid, blur(LN("M 46 92 C 52 116 80 136 128 138 C 176 136 204 116 210 92", F1, 6, .9), 2) +
                                               LN("M 46 92 C 52 116 80 136 128 138 C 176 136 204 116 210 92", F3, 1.6, .8))
    # firelight from her throat on the inside edge of the jaw, so the cat's face stands out from the black
    s += blur(LN(JAW_IN, F2, 5.5, 1), 1.8) + LN(JAW_IN, F3, 1.6, .9)
    # her head: polished black, a thin violet rim, one broad soft highlight on each side
    s += gloss(HEAD, k=(2.4, 2.8), ink=4.5, hi=(70, 24, 26, 12))
    s += '<ellipse cx="186" cy="24" rx="20" ry="9" fill="url(#oghi)" opacity=".6"/>'
    # molten cracks between her scales
    s += crack_glow() + cracks()
    # big upper fangs at her jaw hinges, outside the cat's eyes, above the eye line
    for x, y, L, w, lean in UFANGS:
        s += fang(x, y, L, w, lean=lean) + fang(256 - x, y, L, w, lean=-lean)
    s += blur(LN(BROW_IN, F2, 5, .95), 1.8) + LN(BROW_IN, F3, 1.5, .85)
    s += hn + mirror(hn, 128)
    # the upper jaw thrown back: black rim, molten palate, a V of fangs meeting at the snout; its heat spills
    # over the rim
    s += gloss(UJAW, k=(1.6, 1.8), ink=4.2, hi=(116, 18, 8, 16))
    s += blur(P(PALATE, F2, 0), 3.2)
    s += palate()
    fg = ""
    for t, L, w in ((0.0, 15, 4.4), (0.28, 11, 3.6), (0.54, 9, 3.0), (0.78, 7, 2.6)):
        x, y = cub(*(PAL_L + (t,)))
        # pointing in across the palate and down
        fg += '<g transform="rotate(%.1f %.1f %.1f)">%s</g>' % (-38 + 30 * t, x, y, fang(x, y, L, w, lean=1.5))
    s += fg + mirror(fg, 128)
    s += P(PALATE, "none", 3.0)
    s += LN("M 115 8 C 106 22 96 40 90 58", RIM2, 1.8, .9) + LN("M 141 8 C 150 22 160 40 166 58", RIM, 1.6, .6)
    for (nx, ny), sx in zip(NOSTRILS, (-1, 1)): s += nostril(nx, ny, sx, glow=static)
    # brow ridges, heavy and angry, slanting down to her upper jaw, a violet edge
    br = P("M 54 34 C 66 24 86 24 100 38 L 94 48 C 84 38 70 36 58 42 Z", K1, 3.2)
    br += LN("M 58 32 C 70 24 86 26 98 36", RIM2, 1.8, .9)
    s += br + mirror(br, 128)
    for sx, (ex, ey) in zip((-1, 1), EYES): s += eye(ex, ey, sx, glow=static)
    if whelps: s += still_whelps(True)
    return s

def helm_eyes():
    """the slow pulse over her eyes, nostrils, throat, cracks and fangs: a stronger glow (they already glow
    in the helm)"""
    s = GE + blur(P(PALATE, F3, 0), 3.4) + crack_glow() + fang_light()
    for sx, (ex, ey) in zip((-1, 1), EYES):
        s += blur(EL(ex, ey, 17, 9, F2, 0, rot=sx * -18), 4) + eye(ex, ey, sx, glow=False)
    for (nx, ny), sx in zip(NOSTRILS, (-1, 1)):
        s += blur(EL(nx, ny, 8, 5, F2, 0), 2.5) + EL(nx + sx * 0.4, ny + 0.3, 3.0, 1.3, F4, 0, rot=sx * -30)
    return s

def nostril_fire(rnd, k):
    """little jets of flame from her nostrils, flickering and leaning out"""
    s = ""
    for (nx, ny), sx in zip(NOSTRILS, (-1, 1)):
        h = 6 + 4 * abs(math.sin(k * 1.9 + sx)) + rnd.uniform(-0.5, 0.5)
        s += flame(nx + sx * 1.5, ny + 1, h, 3.0, lean=sx * rnd.uniform(4, 7), ink=1.8)
    return s

# ================================================================ cape: Onyxia's wings (behind the cat)
# Rooted at the cat's shoulder blades, rising in a V. The beat lifts the arm and the upper fingers while the
# lowest finger and the trailing edge stay put, so every beat frame covers the resting pose (the cape's
# own drawing, which is what shows with animations off: spread, not folded away).
GW = GRAD("ogw", [(0, "#1a0f2c"), (0.3, "#301858"), (0.7, "#45208a"), (1, "#5a2cb0")], x1=1, y1=1, x2=0, y2=0)
GW2 = GRAD("ogw2", [(0, (DEEP2, 0)), (0.5, DEEP2), (1, "#7a44d8")], x1=1, y1=1, x2=0, y2=0)
ROOT = (98, 112)
END = (64, 150)
# (angle in degrees, distance from ROOT) of the wrist and the four finger tips, resting and raised. Raised,
# each finger swings up past where the finger above it rested and reaches further, so every beat frame
# covers the resting wing
WING_REST = [(-124, 76), (-128, 100), (-146, 94), (-164, 76), (-182, 60)]
WING_UP = [(-108, 84), (-112, 116), (-128, 108), (-148, 96), (-172, 82)]
def wing_pts(lift):
    """the left wing, lift 0 (resting) .. 1 (raised): wrist and finger tips from the top one down"""
    out = []
    for (a0, r0), (a1, r1) in zip(WING_REST, WING_UP):
        a, r = math.radians(a0 + (a1 - a0) * lift), r0 + (r1 - r0) * lift
        out.append((ROOT[0] + r * math.cos(a), ROOT[1] + r * math.sin(a)))
    return out[0], out[1:]

def wing_outline(W, tips, scale=1.0):
    R = ROOT
    sc = lambda p: (R[0] + (p[0] - R[0]) * scale, R[1] + (p[1] - R[1]) * scale)
    W, tips = sc(W), [sc(t) for t in tips]
    E = ((R[0] + W[0]) / 2 + 6, (R[1] + W[1]) / 2 - 6)
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f" % (R + E + W + tips[0])
    trail = "M %.1f %.1f" % tips[0]
    prev = tips[0]
    for t in tips[1:] + [END]:
        mx_, my_ = (prev[0] + t[0]) / 2.0, (prev[1] + t[1]) / 2.0
        c = (mx_ + (W[0] - mx_) * 0.2, my_ + (W[1] - my_) * 0.2)
        d += " Q %.1f %.1f %.1f %.1f" % (c + t)
        trail += " Q %.1f %.1f %.1f %.1f" % (c + t)
        prev = t
    d += " L %.1f %.1f Z" % (R[0] - 4, R[1] + 30)
    return d, W, tips, E, trail

def wing(lift, scale=1.0):
    d, W, tips, E, trail = wing_outline(*wing_pts(lift), scale=scale)
    R = ROOT
    gid = uid("wc")
    s = halo(d, RIM, 7, 3.2, 0.85)
    s += P(d, url("ogw"), 4.2)
    s += '<defs><clipPath id="%s"><path d="%s"/></clipPath></defs>' % (gid, d)
    # lighter violet panels between every other pair of fingers, fading towards the trailing edge
    panels = ""
    allt = tips + [END]
    for i in range(len(allt) - 1):
        p0, p1 = allt[i], allt[i + 1]
        if i % 2 == 0:
            panels += '<path d="M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" fill="url(#ogw2)" opacity=".8"/>' % (W + p0 + p1)
    # glowing violet veins branching from the fingers into the membrane
    veins = ""
    for i in range(len(allt) - 1):
        p0, p1 = allt[i], allt[i + 1]
        for f in (0.45, 0.72):
            a = (W[0] + (p0[0] - W[0]) * f, W[1] + (p0[1] - W[1]) * f)
            b = (W[0] + (p1[0] - W[0]) * (f + 0.12), W[1] + (p1[1] - W[1]) * (f + 0.12))
            m = ((a[0] + b[0]) / 2 + (W[0] - (a[0] + b[0]) / 2) * 0.18, (a[1] + b[1]) / 2 + (W[1] - (a[1] + b[1]) / 2) * 0.18)
            veins += "M %.1f %.1f Q %.1f %.1f %.1f %.1f " % (a + m + b)
    panels += blur(LN(veins, RIM, 3.2, .8), 1.6) + LN(veins, RIM2, 1.1, .85)
    # the fire pool's heat along the trailing edge, under a violet rim
    panels += blur(LN(trail, F1, 9, .5), 3.5) + blur(LN(trail, RIM, 5, .7), 2.2)
    s += '<g clip-path="url(#%s)">%s</g>' % (gid, panels)
    s += LN(trail, RIM2, 2.0, .95)
    # finger bones from the wrist: black, a glowing violet vein along each
    for t in tips:
        dd = "M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (W + ((W[0] + t[0]) / 2 + 3, (W[1] + t[1]) / 2 + 2) + t)
        s += LN(dd, INK, 6.5) + LN(dd, K2, 3.4) + blur(LN(dd, RIM, 4, .9), 1.5) + LN(dd, RIM2, 1.5) + LN(dd, "#f0e6ff", 0.6, .9)
    # the arm along the leading edge, the wrist knuckle and its bone thumb claw
    ad = "M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (R + E + W)
    s += LN(ad, INK, 12) + LN(ad, K2, 7.5) + LN(ad, RIM, 2.2, .95)
    s += CI(W[0], W[1], 5.5, K2, 3)
    th = (W[0] + 4, W[1] - 13)
    s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Z" % (W[0] - 4, W[1] - 2, W[0] - 3, W[1] - 10, th[0], th[1], W[0] + 4, W[1] - 1), url("ogb"), 2.4)
    # hooked bone claws on the finger tips
    for t in tips[:3]:
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (t[0] - 2.5, t[1] + 2, t[0] - 1, t[1] - 6, t[0] + 3, t[1] + 1), url("ogb"), 2)
    return s

def wings(lift, scale=1.0):
    return DEFS_ALL + GW + GW2 + wing(lift, scale) + mirror(wing(lift, scale), 128)

BEAT = [0.0, 0.55, 1.0]

# ================================================================ shoulders: clawed wing-joint spaulders
def spaulder_dome():
    cx, cy = SH_C
    return ("M %d %d C %d %d %d %d %d %d C %d %d %d %d %d %d C %d %d %d %d %d %d Z" % (
        cx + 26, cy + 10, cx + 28, cy - 14, cx + 8, cy - 24, cx - 10, cy - 22,
        cx - 30, cy - 20, cx - 40, cy - 4, cx - 36, cy + 12, cx - 26, cy + 28, cx + 4, cy + 28, cx + 26, cy + 10))

def SEAM(cx, cy): return "M %d %d C %d %d %d %d %d %d" % (cx - 32, cy + 8, cx - 20, cy + 2, cx - 4, cy + 6, cx + 16, cy - 4)
def spaulder():
    cx, cy = SH_C
    f = lambda p: (cx + p[0], cy + p[1])
    s = DEFS_ALL
    # two great curved claws rising from the joint, up and out above the shoulder line
    s += horn(f((-30, -14)), f((-16, -22)), f((-50, -26)), f((-34, -34)), f((-40, -48)), rings=2, ink=3.6)
    s += horn(f((-40, 0)), f((-34, -14)), f((-58, -6)), f((-44, -16)), f((-50, -28)), rings=1, ink=3.4)
    dome = spaulder_dome()
    s += halo(dome, RIM, 4, 2.5, 0.45)
    s += gloss(dome, k=(2.4, 2.8), ink=0, hi=(cx - 14, cy - 12, 16, 8))
    s += LN("M %d %d C %d %d %d %d %d %d" % (cx - 32, cy - 8, cx - 24, cy - 18, cx - 10, cy - 22, cx + 6, cy - 19), RIM2, 1.8, .9)
    # one molten seam
    s += LN(SEAM(cx, cy), "#2a0a06", 5) + LN(SEAM(cx, cy), F1, 2.4) + LN(SEAM(cx, cy), F3, 1.0, .8)
    # a bone claw hooked over the front edge
    s += fang(cx - 8, cy + 26, 10, 3.4, lean=-2)
    s += P(dome, "none", 4.5)
    return BOTH(s)

def spaulder_glow():
    cx, cy = SH_C
    return BOTH(blur(LN(SEAM(cx, cy), F1, 7), 3) + LN(SEAM(cx, cy), F3, 2))

# ================================================================ chest: glossy black dragonscale, molten chevrons
CHEV = [(130, 14), (143, 13), (156, 12), (169, 10.5), (182, 9), (194, 7)]
def chev(y, hw, dy=6):
    return "M %.1f %.1f L 128 %.1f L %.1f %.1f L %.1f %.1f L 128 %.1f L %.1f %.1f Z" % (
        128 - hw, y, y + dy, 128 + hw, y, 128 + hw, y + 9, y + 9 + dy, 128 - hw, y + 9)

def chest():
    s = DEFS_ALL + gloss(BODY_OUT, k=(2.4, 2.8), ink=5, hi=(98, 140, 24, 18))
    # a few broad scale rows on each side (no fine mesh): soft and low in contrast
    sc = ""
    for y in (140, 164, 188):
        for x0 in (74, 92):
            sc += LN("M %d %d Q %d %d %d %d" % (x0, y, x0 + 8, y + 9, x0 + 16, y), K3, 2.0, .6)
    s += sc + mirror(sc, 128)
    # the molten belly: narrow chevron scales tapering to a point, deep red to orange, glowing seams
    s += P("M 113 128 L 143 128 L 140 200 L 128 212 L 116 200 Z", "#1c0705", 0)
    for i, (y, hw) in enumerate(CHEV):
        t = i / float(len(CHEV) - 1)
        col = "#%02x%02x%02x" % (int(0x5a + (0x86 - 0x5a) * t), int(0x10 + (0x24 - 0x10) * t), int(0x0c + 0x04 * t))
        s += P(chev(y, hw), col, 2.2)
        s += LN("M %.1f %.1f L 128 %.1f L %.1f %.1f" % (128 - hw + 3, y + 2.5, y + 7.5, 128 + hw - 3, y + 2.5), "#ff8a40", 1.0, .35)
    # a thin violet rim down the sides of the breastplate
    s += LN("M 76 122 Q 60 160 63 208", RIM, 1.8, .8) + LN("M 180 122 Q 196 160 193 208", RIM, 1.6, .45)
    s += P(BODY_OUT, "none", 5)
    return s

def chest_glow():
    s = ""
    for y, hw in CHEV:
        s += LN("M %.1f %.1f L 128 %.1f L %.1f %.1f" % (128 - hw + 1, y + 10, y + 16, 128 + hw - 1, y + 10), F1, 2.4)
    return blur(s, 1.6) + blur(P("M 118 130 L 138 130 L 136 198 L 128 206 L 120 198 Z", F1, 0), 5)

# ================================================================ weapon: Broodfang Reaver (right paw)
# Held up on the cat's right, leaning out, so the haft runs outside the cat's face and her jaw and the head
# stands beside the shoulder under the right wing: an obsidian crescent with a molten edge.
GRIP = 'transform="translate(5 0) rotate(9)"'
HAFT_TOP = -124
BLADE = ("M 3 -134 C 18 -134 27 -120 28 -100 C 29 -82 23 -66 11 -58 C 13 -70 12 -80 9 -86 "
         "C 7 -89 5 -90 3 -90 Z")
EDGE = (((3, -134), (18, -134), (27, -120), (28, -100)), ((28, -100), (29, -82), (23, -66), (11, -58)))
def HOLD(s): return '<g %s>%s</g>' % (GRIP, s)
def axe():
    s = DEFS_ALL
    # haft: plain black, two wraps
    s += RC(-4.5, HAFT_TOP, 9, 138, K2, 4, 4)
    s += LN("M -1.5 %d L -1.5 8" % (HAFT_TOP + 8), RIM, 1.4, .7)
    for yy in (-50, -12): s += RC(-6.5, yy, 13, 9, BONE2, 2.5, 2.8)
    s += P("M -6 14 L 0 22 L 6 14 Z", K2, 2.6)
    # the blade: a big obsidian crescent, glossy, a molten cutting edge
    s += halo(BLADE, F1, 5, 3, 0.5)
    s += gloss(BLADE, k=(2.2, 2.2), ink=0, hi=(11, -114, 7, 14))
    for e in EDGE:
        dd = "M %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f" % (e[0] + e[1] + e[2] + e[3])
        s += LN(dd, F1, 6.5) + LN(dd, F3, 2.8) + LN(dd, F4, 1.1)
    s += P(BLADE, "none", 4.5)
    # a back spike, the top spike and the socket
    s += spike((-3, -116), (-3, -104), (-13, -114), (-17, -120), ink=3.0)
    s += spike((-4, HAFT_TOP - 10), (4, HAFT_TOP - 10), (-2, HAFT_TOP - 18), (0, HAFT_TOP - 26), ink=3.0)
    s += RC(-7.5, HAFT_TOP - 14, 15, 38, K1, 4, 4)
    s += LN("M -3.5 %d L -3.5 %d" % (HAFT_TOP - 8, HAFT_TOP + 18), RIM, 1.5, .85)
    return RHAND(HOLD(s))

def axe_glow():
    s = ""
    for e in EDGE: s += LN("M %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f" % (e[0] + e[1] + e[2] + e[3]), F2, 8)
    return RHAND(HOLD(blur(s, 2.5)))

def axe_flames(rnd, k):
    s = ""
    for i, t in enumerate((0.15, 0.5, 0.85)):
        x, y = cub(*(EDGE[0] + (t,)))
        s += flame(x - 1, y + 3, 11 * (0.7 + 0.5 * abs(math.sin(k * 1.7 + i * 2.1))) * rnd.uniform(0.9, 1.1), 3.6, lean=rnd.uniform(-5, -1), ink=2.2)
    return RHAND(HOLD(s))

# ================================================================ aura: Deep Breath, a pool of dragonfire
def tongue(x, y, h, w, lean, curl, ink=3.0, cols=FIRE_COLS):
    """a tall tongue of fire: wide at the ground, an S-bend, the tip curling over by curl"""
    out = ""
    for k, (s, col) in enumerate(zip((1.0, 0.72, 0.48, 0.26), cols)):
        hh, ww = h * s, w * s
        by = y - h * (1 - s) * 0.1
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

def sheet(x0, x1, y, peaks, depth=8, ink=2.8, cols=FIRE_COLS):
    """a ragged sheet of fire along the ground from x0 to x1: one shape with peaks (x, height, lean) of
    different heights and shallow valleys between them, in four layers from red to a white-hot core"""
    out = ""
    for k, (sc, col) in enumerate(zip((1.0, 0.74, 0.5, 0.26), cols)):
        cx = (x0 + x1) / 2.0
        pull = lambda x: cx + (x - cx) * (0.55 + 0.45 * sc)
        yb = y - (1 - sc) * 3
        pk = [(pull(px), yb - h * sc, lean * sc, h * sc) for px, h, lean in peaks]
        start, end = (pull(x0), yb), (pull(x1), yb)
        d = "M %.1f %.1f" % start
        prev = start
        for i, (px, ty, lean, h) in enumerate(pk):
            if i + 1 < len(pk):
                nx, nh = pk[i + 1][0], pk[i + 1][3]
                valley = ((px + nx) / 2.0, yb - min(h, nh) * 0.28)
            else:
                valley = end
            d += " C %.1f %.1f %.1f %.1f %.1f %.1f" % (prev[0] + (px - prev[0]) * 0.55, prev[1], px - lean * 0.4 - 1, ty + h * 0.45, px + lean, ty)
            d += " C %.1f %.1f %.1f %.1f %.1f %.1f" % (px + lean * 0.2 + 1, ty + h * 0.45, valley[0] - (valley[0] - px) * 0.55, valley[1], valley[0], valley[1])
            prev = valley
        d += " Q %.1f %.1f %.1f %.1f Z" % (cx, yb + depth * sc, start[0], start[1])
        out += P(d, col, ink if k == 0 else 0)
    return out

# (x, height, half width, lean sign) of the tall tongues: the tallest on the left, rising beside the
# spaulder into the gap under the wing; two on the right under the axe head, and a small one on the left
TONGUES = [(44, 116, 13, -1), (62, 58, 10, -1), (196, 58, 10, 1), (212, 90, 13, 1)]
def firepool(rnd, k, scale=1.0):
    """behind the cat: the pool's glow, a sheet of fire and the tall tongues, rising and falling out of step
    (scale shrinks the flames, for the still pool under them)"""
    s = ""
    if scale == 1.0:
        # the heat of the pool rising behind the cat: a soft orange halo, hottest low down
        s += blur('<ellipse cx="128" cy="152" rx="64" ry="40" fill="%s" opacity="%.2f"/>' % (F1, 0.5 + 0.06 * math.sin(k * math.pi / 2)), 11)
        s += blur('<ellipse cx="128" cy="194" rx="66" ry="16" fill="%s" opacity=".55"/>' % F2, 7)
    s += blur('<ellipse cx="128" cy="204" rx="84" ry="10" fill="%s" opacity=".95"/>' % F1, 4.5)
    s += blur('<ellipse cx="128" cy="206" rx="62" ry="5" fill="%s" opacity=".9"/>' % F3, 3.5)
    ph = k * math.pi / 2
    pk = [(52, 36 + 8 * math.sin(ph), -3), (74, 27 + 6 * math.sin(ph + 2), -2), (98, 18, 0), (158, 18, 0),
          (182, 27 + 6 * math.sin(ph + 1), 2), (204, 38 + 8 * math.sin(ph + 3), 3)]
    pk = [(x, h * scale, l) for x, h, l in pk]
    s += sheet(40, 216, 212, pk, depth=7, ink=2.8)
    for i, (x, h, w, sx) in enumerate(TONGUES):
        hh = h * (0.8 + 0.2 * math.sin(ph + i * 2.3)) * rnd.uniform(0.96, 1.04) * scale
        s += tongue(x + rnd.uniform(-1, 1), 210, hh, w * (0.6 + 0.4 * scale), lean=sx * rnd.uniform(1, 4), curl=sx * (3 + 6 * abs(math.sin(ph * 0.5 + i))), ink=3)
    # a flame breaking off the top of the tallest tongue and rising
    x, h = TONGUES[0][0], TONGUES[0][1]
    if k < 3 and scale == 1.0: s += flame(x - 1, 210 - h * 0.84 - 8 - k * 7, 13 - k * 3, 4.6 - k, lean=-1, ink=2.2)
    return s

def frontfire(rnd, k):
    """in front of the cat's feet: a low ragged sheet of flame with white-hot cores, under the paws"""
    ph = k * 2.1
    pk = [(56, 30 + 6 * math.sin(ph), -4), (84, 14 + 4 * math.sin(ph + 1.7), -1), (110, 18 + 4 * math.sin(ph + 2.5), 0),
          (146, 16 + 4 * math.sin(ph + 3.1), 1), (172, 14 + 4 * math.sin(ph + 0.9), 1), (200, 30 + 6 * math.sin(ph + 4), 4)]
    return blur('<ellipse cx="128" cy="212" rx="74" ry="5" fill="%s" opacity=".85"/>' % F2, 3) + sheet(44, 212, 218, pk, depth=5, ink=2.6)

def aura_base(path):
    """the aura's base texture, Art/onyxia_aura.tga: Cat.lua draws it behind the cat at 1.25 times its size,
    with or without animations, under the animated fire. A still pool of fire with smaller tongues than any
    flipbook frame (so the frames cover them), so Deep Breath still shows with animations off."""
    import subprocess, tempfile
    from PIL import Image
    from make_art import write_tga
    work = tempfile.mkdtemp(prefix="onyxia_aura_")
    body = firepool(random.Random(7), 0, scale=0.74)
    # the texture covers the 512 canvas and 64 units more all round: body x -32..288, y -48..272
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-32 -48 320 320">%s</svg>' % body
    open(os.path.join(work, "aura.svg"), "w").write(svg)
    subprocess.check_call(["node", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "render_svg.js"), work, "256"])
    write_tga(Image.open(os.path.join(work, "aura.png")).convert("RGBA"), path)

def A(part): return "onyxia_" + part

FIRE_P = {"kind": "particles", "sprite": "a_ember", "blend": "ADD", "color": [1.0, 0.75, 0.3], "color2": [1.0, 0.25, 0.05]}
SMOKE = {"kind": "particles", "sprite": "a_glow", "color": [0.16, 0.12, 0.2], "color2": [0.1, 0.08, 0.12], "alpha": 0.55, "blend": "BLEND"}

SET = {
    "key": "onyxia", "name": "Onyxia's Brood", "realRaid": "ony", "lua": "OnyxiasBrood", "file": "onyxias_brood",
    "about": "Onyxia's Brood set: Onyxia's head worn as a helm, her wings, dragonscale spaulders and a pool of dragonfire, given whole for killing Onyxia in WoW.",
    "preview_fur": "fur_cream",
    "pieces": [
        {"id": "set_onyxia_helm", "slot": "head", "kind": "head", "art": A("helm"), "cel": False, "name": "Head of Onyxia", "rarity": 5,
         "icon": "INV_Misc_Head_Dragon_Black", "boss": "Onyxia", "word": "helm",
         "svg": helm(), "layers": dict(eye=helm_eyes(), core=helm(whelps=False), puff=at_whelp(whelp_puff()),
                                       **dict(frames(3, nostril_fire, seed=1950, name="nf"), **{"wh%d" % (i + 1): at_whelp(whelp(i)) for i in range(3)})),
         "anim": [
             # the helm's own drawing holds the whelps' still pose; while animations play it is the helm alone
             # and the whelps fly round it
             {"kind": "swap", "key": K(A("helm"), "core")},
             {"kind": "orbit", "keys": [K(A("helm"), "wh1"), K(A("helm"), "wh2"), K(A("helm"), "wh3"), K(A("helm"), "wh2")], "fps": 9,
              "n": 3, "center": list(ORBIT_C), "radius": list(ORBIT_R), "period": 7.5, "anchor": [WC[0] * 2, (WC[1] + 16) * 2],
              "scale": round(WSCALE / WS, 4), "depth": list(DEPTH), "dim": DIM, "bob": 3, "dip": DIP, "front": "front", "back": "hat_back",
              "puff": K(A("helm"), "puff"), "puffGap": [2.5, 5.5],
              "smallScale": 1.1, "trail": {"sprite": "a_ember", "n": 6, "size": 30, "gap": 0.085, "lead": 3.5, "scatter": 5, "color": [1.0, 0.78, 0.34], "alpha": 1.0}},
             {"kind": "pulse", "key": K(A("helm"), "eye"), "a": [0.05, 0.6], "speed": 1.3, "blend": "ADD"},
             {"kind": "flip", "keys": [K(A("helm"), "nf%d" % i) for i in range(1, 4)], "fps": 10},
             dict(SMOKE, n=4, box=[226, 30, 286, 44], vx=[-8, 8], vy=[-24, -14], life=[0.8, 1.2], size=[16, 26], sway=6, grow=1.7, fade=[0.2, 0.5]),
         ]},
        {"id": "set_onyxia_shoulders", "slot": "shoulder", "kind": "shoulder", "art": A("shoulders"), "cel": False, "name": "Broodmother's Claw Spaulders", "rarity": 4,
         "icon": "INV_Shoulder_18", "boss": "Onyxia", "word": "shoulders",
         "svg": spaulder(), "layers": {"glow": spaulder_glow()},
         "anim": [
             {"kind": "pulse", "key": K(A("shoulders"), "glow"), "a": [0.3, 1.0], "speed": 1.8, "blend": "ADD"},
         ]},
        {"id": "set_onyxia_chest", "slot": "chest", "kind": "chest", "art": A("chest"), "cel": False, "name": "Onyxia Scale Breastplate", "rarity": 4,
         "icon": "INV_Chest_Leather_03", "boss": "Onyxia", "word": "chest",
         "svg": chest(), "layers": {"glow": chest_glow()},
         "anim": [
             {"kind": "pulse", "key": K(A("chest"), "glow"), "a": [0.2, 0.75], "speed": 1.3, "blend": "ADD"},
         ]},
        {"id": "set_onyxia_cape", "slot": "back", "kind": "back", "art": A("cape"), "cel": False, "name": "Wings of the Broodmother", "rarity": 5,
         "icon": "INV_Misc_Cape_05", "boss": "Onyxia", "word": "wings",
         "svg": wings(BEAT[0], 0.94), "layers": {"w%d" % (i + 1): wings(a) for i, a in enumerate(BEAT)},
         "anim": [
             {"kind": "flip", "keys": [K(A("cape"), "w1"), K(A("cape"), "w2"), K(A("cape"), "w3"), K(A("cape"), "w2")], "fps": 5},
         ]},
        {"id": "set_onyxia_axe", "slot": "main", "kind": "weapon", "art": A("axe"), "cel": False, "name": "Broodfang Reaver", "rarity": 5,
         "icon": "INV_Axe_09", "boss": "Onyxia", "word": "axe",
         "svg": axe(), "layers": dict(frames(3, axe_flames), edge=axe_glow()),
         "anim": [
             {"kind": "flip", "keys": [K(A("axe"), "fl%d" % i) for i in range(1, 4)], "fps": 9},
             {"kind": "pulse", "key": K(A("axe"), "edge"), "a": [0.35, 1.0], "speed": 2.6, "blend": "ADD"},
         ]},
        {"id": "set_onyxia_aura", "slot": "effect", "kind": "effect", "art": A("aura"), "name": "Onyxia's Deep Breath", "rarity": 5,
         "icon": "Spell_Fire_Fire", "boss": "Onyxia", "word": "aura", "glow": (1.0, 0.45, 0.12), "glow_draw": aura_base,
         "fx": {"layer": "back"},
         "layers": dict(frames(4, firepool), **frames(3, frontfire, seed=2000, name="gf")),
         "anim": [
             {"kind": "pulse", "sprite": "a_glow", "rect": [48, 24, 416, 380], "color": [0.55, 0.3, 1.0], "a": [0.5, 0.85], "speed": 1.1, "blend": "ADD", "at": "behind"},
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [1.0, 0.42, 0.12], "a": [0.7, 1.0], "speed": 1.6, "blend": "ADD", "flicker": True, "at": "behind"},
             {"kind": "flip", "keys": [K(A("aura"), "fl%d" % i) for i in range(1, 5)], "fps": 7, "at": "behind"},
             {"kind": "flip", "keys": [K(A("aura"), "gf%d" % i) for i in range(1, 4)], "fps": 10, "at": "front"},
             dict(FIRE_P, n=8, box=[60, 240, 452, 440], vx=[-14, 14], vy=[-110, -60], life=[0.9, 1.6], size=[10, 18], sway=10, at="front"),
             dict(SMOKE, n=4, box=[24, 190, 110, 280], vx=[-10, 6], vy=[-34, -18], life=[1.8, 2.6], size=[44, 70], sway=8, grow=1.6, at="behind"),
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
