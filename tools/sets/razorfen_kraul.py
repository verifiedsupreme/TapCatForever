"""Razorfen Kraul set (1.8.0): living quilboar tribal gear. Twisted bramble, ivory bone quills and boar
tusks, red-brown hide with red-ochre war paint, and Charlga's amber earth-stones. Its own effect is the
kraul growing: curved ivory thorns burst up out of the bramble, the quills and the ground around the
paws and sink back again, with kicked-up dust. The whole set is given for finishing the real Razorfen
Kraul (its last boss, Charlga Razorflank); each piece names the boss it belongs to.
  python3 tools/sets/razorfen_kraul.py            -> Art/v/k_rfk_*.tga, Art/rfk_*.tga, Sets/RazorfenKraul.lua
  python3 tools/set_preview.py tools/sets/razorfen_kraul.py <out>   -> animated preview
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: bramble wood, ivory thorn and bone, green vine, red-brown hide, red ochre, amber earth magic
BRAMBLE, BRAMBLE_DK = "#5e4127", "#36251a"
THORN, THORN_SH = "#eadfc2", "#b9ab8c"
VINE = "#6f7d34"
HIDE, HIDE_DK = "#9a4e32", "#5d2d1c"
OCHRE = "#c9562e"
EARTH, EARTH_GLOW = "#e1a43a", "#ffd36a"
DUST = "#cdb388"
BRAMBLE_L = "#8a6339"      # the lit side of a bramble strand
BRAMBLE_HL = "#a77a48"     # a highlight on bramble wood
IVORY_L = "#fffaea"        # a highlight on bone

def rgb(h): return [round(int(h[i:i + 2], 16) / 255.0, 3) for i in (1, 3, 5)]
DUSTC, AMBERC = rgb(DUST), [1.0, 0.78, 0.35]

def blur(s): return '<g filter="url(#blur)">%s</g>' % s

def sprite(inner, S=32):
    """a small glint sprite: the drawing centred in an exact S x S box (faint corner dots fix the crop)"""
    dots = '<rect x="2" y="2" width="1" height="1" fill="#fff" opacity=".03"/><rect x="%d" y="%d" width="1" height="1" fill="#fff" opacity=".03"/>' % (1 + S, 1 + S)
    return '<g transform="translate(%.1f %.1f)">%s</g>%s' % (2 + S / 2.0, 2 + S / 2.0, inner, dots)

def pt(p): return "%.1f %.1f" % p

# ---------------------------------------------------------------- shapes: quills, thorns, tusks, bramble
def spike_pts(bx, by, ang, L, W, bend=0.0):
    """a tapered spike standing on (bx, by), pointing ang degrees (0 = up, + = right), L long, W wide at
    the base, its tip bent sideways by bend units: base left, base right, tip, left and right controls"""
    a = math.radians(ang)
    ux, uy = math.sin(a), -math.cos(a)       # along
    vx, vy = math.cos(a), math.sin(a)        # across (to the right of the spike)
    tip = (bx + ux * L + vx * bend, by + uy * L + vy * bend)
    bl, br = (bx - vx * W / 2.0, by - vy * W / 2.0), (bx + vx * W / 2.0, by + vy * W / 2.0)
    m = 0.55
    cl = (bx + ux * L * m - vx * W * 0.32 + vx * bend * 0.7, by + uy * L * m - vy * W * 0.32 + vy * bend * 0.7)
    cr = (bx + ux * L * m + vx * W * 0.32 + vx * bend * 0.7, by + uy * L * m + vy * W * 0.32 + vy * bend * 0.7)
    cc = (bx + ux * L * m + vx * bend * 0.7, by + uy * L * m + vy * bend * 0.7)
    return bl, br, tip, cl, cr, cc, (ux, uy), (vx, vy)

def spike_d(bx, by, ang, L, W, bend=0.0):
    bl, br, tip, cl, cr = spike_pts(bx, by, ang, L, W, bend)[:5]
    return "M %s Q %s %s Q %s %s Z" % (pt(bl), pt(cl), pt(tip), pt(cr), pt(br))

def quill(bx, by, ang, L, W, ink=3.5, bands=True, bend=0.0, col=THORN, shade=DUST):
    """an ivory bone quill: a tapered spike with a shaded side and dark porcupine bands near its base"""
    bl, br, tip, cl, cr, cc, (ux, uy), (vx, vy) = spike_pts(bx, by, ang, L, W, bend)
    s = P(spike_d(bx, by, ang, L, W, bend), col, ink)
    s += P("M %.1f %.1f Q %s %s Q %s %s Z" % (bx, by, pt(cc), pt(tip), pt(cr), pt(br)), shade, 0)
    if bands:
        for t in (0.24,):
            hw = W / 2.0 * (1 - t * 0.9) - 0.6
            cx, cy = bx + ux * L * t + vx * bend * t * t, by + uy * L * t + vy * bend * t * t
            s += LN("M %.1f %.1f L %.1f %.1f" % (cx - vx * hw, cy - vy * hw, cx + vx * hw, cy + vy * hw), BRAMBLE_DK, max(2.0, W * 0.2))
    # a glint of light along the lit side
    t0, t1 = 0.4, 0.78
    p0 = (bx + ux * L * t0 - vx * W * 0.16, by + uy * L * t0 - vy * W * 0.16)
    p1 = (bx + ux * L * t1 - vx * W * 0.05 + vx * bend * 0.5, by + uy * L * t1 - vy * W * 0.05 + vy * bend * 0.5)
    s += LN("M %s L %s" % (pt(p0), pt(p1)), IVORY_L, max(1.2, W * 0.14))
    s += P(spike_d(bx, by, ang, L, W, bend), "none", ink)
    return s

def normals(pts):
    out = []
    for i, (x, y) in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1
        out.append((-dy / L, dx / L))
    return out

def poly(pts): return "M " + " L ".join(pt(p) for p in pts)

def braid(p0, p1, p2, w=6, amp=4.0, waves=5, thorns=6, thorn_len=8, leaves=(), seed=1, ink=3):
    """a twisted bramble vine along a quadratic curve: a dark core, two strands winding round each other,
    small ivory thorns poking out on alternating sides and a few green leaves"""
    rnd = random.Random(seed)
    pts = qpts(p0, p1, p2, 60)
    nrm = normals(pts)
    s = LN(poly(pts), INK, w + 2 * amp + ink * 2)
    s += LN(poly(pts), BRAMBLE_DK, w + 2 * amp)
    # thorns (drawn over the core, under the strands, so they grow out of the vine)
    for k in range(thorns):
        i = int((k + 0.5) * 60 / thorns)
        x, y = pts[i]; nx, ny = nrm[i]
        side = 1 if k % 2 == 0 else -1
        ang = math.degrees(math.atan2(nx * side, -ny * side))   # 0 = up
        r = amp + w / 2.0 - 1
        s += quill(x + nx * side * r, y + ny * side * r, ang + rnd.uniform(-18, 18), thorn_len * rnd.uniform(0.85, 1.15), thorn_len * 0.55,
                   ink=1.8, bands=False, bend=rnd.uniform(-2, 2))
    for ph, col in ((math.pi, BRAMBLE_L), (0.0, BRAMBLE_HL)):
        st = [(x + nx * amp * math.sin(2 * math.pi * waves * i / 60.0 + ph), y + ny * amp * math.sin(2 * math.pi * waves * i / 60.0 + ph))
              for i, ((x, y), (nx, ny)) in enumerate(zip(pts, nrm))]
        s += LN(poly(st), INK, w + ink) + LN(poly(st), col, w)
    for t, side, size in leaves:
        i = int(t * 60)
        x, y = pts[i]; nx, ny = nrm[i]
        s += leaf(x + nx * side * (amp + w * 0.3), y + ny * side * (amp + w * 0.3), math.degrees(math.atan2(nx * side, -ny * side)), size)
    return s

def leaf(x, y, ang, L, ink=1.8):
    """a small green bramble leaf pointing ang degrees (0 = up)"""
    a = math.radians(ang)
    ux, uy = math.sin(a), -math.cos(a); vx, vy = math.cos(a), math.sin(a)
    tip = (x + ux * L, y + uy * L)
    c1 = (x + ux * L * 0.5 - vx * L * 0.42, y + uy * L * 0.5 - vy * L * 0.42)
    c2 = (x + ux * L * 0.5 + vx * L * 0.42, y + uy * L * 0.5 + vy * L * 0.42)
    return P("M %.1f %.1f Q %s %s Q %s %.1f %.1f Z" % (x, y, pt(c1), pt(tip), pt(c2), x, y), VINE, ink) + LN("M %.1f %.1f L %.1f %.1f" % (x, y, x + ux * L * 0.75, y + uy * L * 0.75), darker(VINE, .65), 1.2)

def crescent(b1, b2, tip, co, ci, ink=4, col=THORN, shade=THORN_SH):
    """a curved boar tusk: base b1-b2, outer curve through co, inner curve through ci"""
    d = "M %s Q %s %s Q %s %s Z" % (pt(b1), pt(co), pt(tip), pt(ci), pt(b2))
    mid = ((b1[0] + b2[0]) / 2.0, (b1[1] + b2[1]) / 2.0)
    cm = ((co[0] + ci[0]) / 2.0, (co[1] + ci[1]) / 2.0)
    s = P(d, col, ink)
    s += P("M %s Q %s %s Q %s %s Z" % (pt(mid), pt(cm), pt(tip), pt(ci), pt(b2)), shade, 0)
    # a highlight along the outer curve
    hl = [((1 - u) ** 2 * b1[0] + 2 * (1 - u) * u * co[0] + u * u * tip[0], (1 - u) ** 2 * b1[1] + 2 * (1 - u) * u * co[1] + u * u * tip[1]) for u in (0.25, 0.45, 0.65)]
    hl = [(x * 0.82 + cm[0] * 0.18, y * 0.82 + cm[1] * 0.18) for x, y in hl]
    s += LN(poly(hl), IVORY_L, 2.2)
    s += P(d, "none", ink)
    return s, d

# ---------------------------------------------------------------- the thorn sprites (glints)
TILT = 23   # a glint turns 0.8 rad while it lives: drawn leaning the other way, it stands upright at its peak

def thorn_spike(bx, by, ang, L, W, bend, ink):
    return quill(bx, by, ang, L, W, ink=ink, bands=False, bend=bend)

def thorn_sprite():
    """one curved ivory thorn pointing up out of a small bramble knot"""
    s = thorn_spike(0, 18, 4, 50, 22, 7, 3.6)
    s += EL(0, 20, 19, 9, BRAMBLE, 3.4) + EL(-7, 22.5, 6, 3.4, BRAMBLE_DK, 0) + LN("M -12 19 Q -2 14 10 19", BRAMBLE_HL, 2.6)
    s += leaf(15, 19, 76, 11, 1.8)
    return sprite('<g transform="rotate(%d)">%s</g>' % (TILT, s), S=64)

def thorn_cluster():
    """the aura's bigger cluster: three thorns bursting out of one bramble knot"""
    s = thorn_spike(-11, 15, -34, 30, 11, -3, 2.8)
    s += thorn_spike(12, 15, 30, 27, 10, 3, 2.8)
    s += thorn_spike(0, 14, 2, 44, 15, 4, 3.0)
    s += EL(0, 18, 21, 8, BRAMBLE, 3) + EL(-9, 21, 7, 4, BRAMBLE_DK, 0) + LN("M -14 16 Q -2 12 13 16", BRAMBLE_HL, 2.4)
    s += leaf(16, 17, 72, 10, 1.6)
    return sprite('<g transform="rotate(%d)">%s</g>' % (TILT, s), S=64)

# ---------------------------------------------------------------- headdress (head space)
RING = ((48, 86), (128, 58), (208, 86))
QUILLS = [-62, -41, -20, 0, 20, 41, 62]
SKULL = (128, 74)
SKULL_K = 1.2
STONE = (128, 74 - 14 * 1.2)

def helm():
    s = ""
    # the fan of long bone quills behind the ring
    for i, a in enumerate(sorted(QUILLS, key=abs, reverse=True)):
        L = 44 + 30 * (1 - abs(a) / 62.0)
        bx = 128 + a * 1.1
        by = 82 - 16 * (1 - abs(a) / 62.0)
        s += quill(bx, by, a, L, 23 - abs(a) / 12.0, ink=4, bands=(QUILLS.index(a) % 2 == 1), bend=(-4 if a < 0 else 4) * (abs(a) > 10))
    # a feather and bead strand hanging by the left ear (drawn before the ring, which holds it)
    s += LN("M 53 84 Q 46 102 47 122", INK, 5.5) + LN("M 53 84 Q 46 102 47 122", BRAMBLE_L, 2.6)
    feather = "M 47 118 Q 29 140 39 172 Q 47 163 51 152 Q 61 134 47 118 Z"
    s += P(feather, THORN, 3)
    s += P("M 47 118 Q 54 132 50 150 Q 47 161 39 172 Q 44 150 47 118 Z", THORN_SH, 0)
    s += P("M 36 160 Q 38 167 39 172 Q 44 167 47 162 Q 41 162 36 160 Z", OCHRE, 0)     # an ochre-dipped tip
    s += LN("M 47 122 Q 43 146 39 170", BRAMBLE_DK, 1.8) + LN("M 41 138 L 47 134 M 40 148 L 47 143", THORN_SH, 1.4)
    for (x, y, r, c) in ((51, 95, 4.8, OCHRE), (49, 105, 4.2, THORN), (48, 114, 4.6, VINE)):
        s += CI(x, y, r, c, 2.5)
    s += P(feather, "none", 3)
    # the twisted bramble ring
    s += braid(*RING, w=9, amp=5.5, waves=7, thorns=10, thorn_len=11, seed=11,
               leaves=((0.16, 1, 11), (0.34, -1, 9), (0.66, -1, 9), (0.84, 1, 11)))
    # the boar skull at the front: ivory tusks, red-ochre stripes, an amber earth-stone in its brow
    s += '<g transform="translate(%d %d) scale(%.2f)">%s</g>' % (SKULL[0], SKULL[1], SKULL_K, boar_skull())
    return HEAD(s)

STONE_L = (0, -14)     # the stone in the skull's own space
def boar_skull():
    """a small quilboar boar skull centred on (0, 0): tusks, eye sockets, snout, ochre stripes, the earth-stone"""
    s = ""
    tusk = crescent((-9, 18), (-13, 12), (-28, -4), (-27, 20), (-18, 8), ink=3)[0]
    s += tusk + mirror(tusk, 0)
    sk = [(-20, -12), (-16, -24), (0, -25), (16, -24), (20, -12), (21, -1), (14, 6), (11, 18), (10, 27), (0, 28), (-10, 27), (-11, 18), (-14, 6), (-21, -1), (-20, -12)]
    skull = "M %s Q %s %s Q %s %s Q %s %s L %s Q %s %s Q %s %s L %s Q %s %s Z" % tuple(pt(p) for p in sk)
    s += P(skull, THORN, 3.5)
    s += P("M 3 -24 Q 18 -20 19 -4 L 11 20 Q 6 25 3 26 Z", DUST, 0)
    for sg in (-1, 1):   # red-ochre war stripes on the cheeks
        s += LN("M %d -8 L %d 4 M %d 1 L %d 9" % (sg * 18, sg * 11, sg * 19, sg * 14), OCHRE, 3.4)
    s += P(skull, "none", 3.5)
    for sg in (-1, 1):   # eye sockets
        s += EL(sg * 9, -2, 5, 3.8, BRAMBLE_DK, 2, sg * 18)
    s += EL(0, 21, 10, 7, DUST, 3) + EL(-4, 21, 1.9, 2.5, INK, 0) + EL(4, 21, 1.9, 2.5, INK, 0)
    s += LN("M 0 5 L 0 12", THORN_SH, 2)
    x, y = STONE_L     # Charlga's earth-stone
    s += EL(x, y, 7, 8, EARTH, 2.8) + EL(x, y + 1.5, 3.8, 4.6, EARTH_GLOW, 0) + CI(x - 2.2, y - 2.8, 1.5, "#ffffff", 0)
    return s

def helm_stone():
    x, y = STONE
    return HEAD(blur(CI(x, y, 11, EARTH, 0)) + blur(CI(x, y, 6, EARTH_GLOW, 0)) + EL(x, y + 1, 3.5, 4.5, "#fff3c4", 0))

# ---------------------------------------------------------------- shoulders (body space)
def pauldron():
    cx, cy = SH_C
    s = ""
    # the great tusk sweeping up and out (behind the dome, its root bound with bramble)
    t, _ = crescent((cx - 30, cy + 2), (cx - 12, cy - 12), (cx - 30, cy - 66), (cx - 62, cy - 26), (cx - 32, cy - 30), ink=4.5)
    s += t
    dome = "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 32, cy + 8, cx + 26, cy - 24, cx - 4, cy - 24,
        cx - 38, cy - 22, cx - 40, cy + 12, cx - 4, cy + 26, cx + 32, cy + 8)
    # short quills along the rim (behind the dome's edge)
    for (dx, dy, a, L) in ((-36, -4, -84, 16), (-34, -16, -58, 18), (-22, -24, -28, 18), (-6, -26, -6, 17), (10, -24, 16, 15), (24, -18, 38, 13)):
        s += quill(cx + dx, cy + dy, a, L + 4, 8.5, ink=2.4, bands=False)
    s += P(dome, HIDE, 5)
    clip = '<defs><clipPath id="rfkdome"><path d="%s"/></clipPath></defs>' % dome
    inner = ""
    # red-ochre war stripes and a darker hide patch
    inner += P("M %d %d Q %d %d %d %d L %d %d Q %d %d %d %d Z" % (cx - 2, cy - 26, cx + 20, cy - 8, cx + 34, cy + 10, cx + 40, cy + 30, cx + 6, cy + 14, cx - 14, cy - 26), HIDE_DK, 0)
    for k in range(3):
        o = k * 11
        inner += LN("M %d %d L %d %d" % (cx - 36 + o, cy - 6 - o * 0.2, cx - 22 + o, cy + 16 - o * 0.2), OCHRE, 4.5)
    s += '<g clip-path="url(#rfkdome)">%s</g>' % inner
    s = clip + s + P(dome, "none", 5)
    # the sinew-stitched seam
    seam = [(cx - 34, cy + 2), (cx - 20, cy - 6), (cx - 4, cy - 10), (cx + 14, cy - 8), (cx + 28, cy - 2)]
    s += LN(poly(seam), HIDE_DK, 2.5)
    for (x0, y0), (x1, y1) in zip(seam, seam[1:]):
        for u in (0.25, 0.75):
            x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
            s += LN("M %.1f %.1f L %.1f %.1f M %.1f %.1f L %.1f %.1f" % (x - 3, y - 3, x + 3, y + 3, x + 3, y - 3, x - 3, y + 3), THORN_SH, 1.8)
    # the bramble binding round the tusk's root
    s += braid((cx - 38, cy - 2), (cx - 24, cy - 16), (cx - 6, cy - 22), w=4.5, amp=2.6, waves=3, thorns=3, thorn_len=7, seed=21, ink=2.5)
    # the rim, a leather roll
    rim = "M %d %d Q %d %d %d %d" % (cx - 38, cy + 10, cx - 6, cy + 26, cx + 30, cy + 8)
    s += LN(rim, INK, 10) + LN(rim, HIDE_DK, 6) + LN(rim, BRAMBLE_L, 1.6)
    s += CI(cx - 6, cy + 6, 5.5, EARTH, 2.5) + CI(cx - 7.5, cy + 4.5, 1.6, "#fff3c4", 0)
    return BOTH(s)

# ---------------------------------------------------------------- jerkin (body space)
NECK = ((92, 138), (128, 192), (164, 138))
BEAD = (128, 170)
LEATHER = "#4a3022"    # bat-wing leather, between BRAMBLE and BRAMBLE_DK

def bat_panel():
    """a dark bat-wing leather panel on the left side: ivory finger-bones fan out from a clawed knuckle,
    with the scalloped membrane between them"""
    k = (66, 136)
    tips = [(106, 150), (108, 178), (98, 206)]
    d = "M 60 128 L %s Q 98 160 %s Q 96 188 %s Q 84 202 76 220 L 50 220 Z" % (pt(tips[0]), pt(tips[1]), pt(tips[2]))
    s = P(d, LEATHER, 4)
    s += P("M 66 136 L %s Q 98 160 %s Z" % (pt(tips[0]), pt(tips[1])), BRAMBLE, 0)
    for t in tips:
        dd = "M %s L %s" % (pt(k), pt(t))
        s += LN(dd, INK, 6) + LN(dd, THORN, 3)
    s += P(d, "none", 4)
    s += P("M 62 140 Q 56 128 66 122 Q 64 130 70 134 Z", THORN, 2.4)     # the wing's thumb claw
    s += CI(k[0], k[1], 5, THORN, 2.5)
    return s

def hand_print(x, y, r=1.0, rot=-12):
    """a red-ochre hand-print, painted (no outline)"""
    s = '<ellipse cx="0" cy="0" rx="%.1f" ry="%.1f" fill="%s"/>' % (7 * r, 8 * r, OCHRE)
    for fx, fy, a, L in ((-5.5, -7, -18, 8), (-2, -9, -6, 9.5), (2, -9, 6, 9.5), (5.5, -7, 18, 8), (8, 1, 62, 7)):
        s += '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" fill="%s" transform="rotate(%d %.1f %.1f)"/>' % (
            (fx - 1.8) * r, (fy - L) * r, 3.6 * r, L * r + 3, 1.8 * r, OCHRE, a, fx * r, fy * r)
    return '<g transform="translate(%.1f %.1f) rotate(%d)" opacity=".92">%s</g>' % (x, y, rot, s)

def chest():
    s = P(BODY_OUT, HIDE, 5)
    s += '<defs><clipPath id="rfkbody"><path d="%s"/></clipPath></defs>' % BODY_OUT
    inner = bat_panel() + mirror(bat_panel(), 128)
    # stitched centre seam
    inner += LN("M 128 160 L 128 216", HIDE_DK, 3)
    for y in range(168, 214, 10):
        inner += LN("M 123 %d L 133 %d M 133 %d L 123 %d" % (y, y + 5, y, y + 5), THORN_SH, 2)
    inner += hand_print(80, 168, 0.95, -16)
    # bristle tufts at the collar
    for x in range(80, 180, 7):
        yy = 118 + (abs(x - 128) / 52.0) ** 2 * -4 + 8
        inner += LN("M %d %.1f L %d %.1f" % (x, yy - 8, x + 2, yy + 2), HIDE_DK, 2.2)
    s += '<g clip-path="url(#rfkbody)">%s</g>' % inner
    s += P(BODY_OUT, "none", 5)
    # the necklace of fangs and quills round an amber totem bead
    cord = "M %s Q %s %s" % (pt(NECK[0]), pt(NECK[1]), pt(NECK[2]))
    pts = qpts(*NECK, n=12)
    nrm = normals(pts)
    hang = ""
    for i in range(1, 12):
        if i in (5, 6, 7): continue
        x, y = pts[i]; nx, ny = nrm[i]
        if ny < 0: nx, ny = -nx, -ny
        ang = math.degrees(math.atan2(nx, -ny))
        if i % 2: hang += quill(x, y, ang, 20, 5.5, ink=2.2, bands=True)
        else: hang += quill(x, y, ang, 12, 7, ink=2.4, bands=False, bend=(-2 if x < 128 else 2))
    s += hang + LN(cord, INK, 5) + LN(cord, BRAMBLE_DK, 2.6)
    for i in (3, 9):
        x, y = pts[i]; s += CI(x, y, 3.6, OCHRE, 2)
    for i in (5, 7):
        x, y = pts[i]; s += CI(x, y, 3.4, VINE, 2)
    bx, by = BEAD
    s += EL(bx, by, 10.5, 12.5, EARTH, 3.5)
    s += LN("M %d %d Q %d %d %d %d" % (bx - 9, by - 3, bx, by + 1, bx + 9, by - 3), HIDE_DK, 2) + LN("M %d %d Q %d %d %d %d" % (bx - 9, by + 4, bx, by + 8, bx + 9, by + 4), HIDE_DK, 2)
    s += EL(bx - 3.5, by - 5, 2.6, 3.4, EARTH_GLOW, 0) + CI(bx - 4, by - 6, 1.2, "#ffffff", 0)
    return s

def chest_bead():
    x, y = BEAD
    return blur(CI(x, y, 13, EARTH, 0)) + blur(CI(x, y, 7, EARTH_GLOW, 0)) + EL(x - 2, y - 3, 3, 4, "#fff3c4", 0)

# ---------------------------------------------------------------- drape (side drapes)
def drape_one():
    edge = DRAPE_EDGE[0]
    pts = qpts(*edge, n=10)
    s = ""
    # the frayed hem (behind the drape)
    hem = qpts((30, 196), (40, 214), (62, 210), 7)
    for i, (x, y) in enumerate(hem[:-1]):
        L = 9 + (i % 3) * 3
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - 4, y - 4, x - 1 + (i % 2) * 2, y + L, x + 5, y - 3), HIDE_DK, 2.2)
    # a row of tall bone quills along the outer edge, porcupine-style
    for i in range(1, 10):
        x, y = pts[i]
        ang = -38 - i * 7.5
        L = 24 + 8 * math.sin(math.pi * i / 10.0)
        s += quill(x + 3, y, ang, L, 7.5, ink=2.6, bands=(i % 2 == 1), bend=-2)
    s += P(DRAPE_OUT[0], HIDE_DK, 5) + P(DRAPE_IN[0], HIDE, 3)
    clip = '<defs><clipPath id="rfkdrape"><path d="%s"/></clipPath></defs>' % DRAPE_IN[0]
    inner = ""
    rnd = random.Random(5)
    for _ in range(34):   # bristles
        x, y = rnd.uniform(38, 96), rnd.uniform(118, 206)
        inner += LN("M %.1f %.1f l %.1f %.1f" % (x, y, -3 - rnd.random() * 2, 5 + rnd.random() * 3), HIDE_DK, 1.8)
    # the dark ridge stripe down the drape, laced with bramble cord
    ridge = ((86, 120), (52, 156), (50, 206))
    rd = "M %s Q %s %s" % (pt(ridge[0]), pt(ridge[1]), pt(ridge[2]))
    inner += LN(rd, BRAMBLE_DK, 11)
    rp = qpts(*ridge, n=40)
    for i in range(0, 40, 3):
        x, y = rp[i]
        inner += LN("M %.1f %.1f l -5 7 M %.1f %.1f l 5 7" % (x - 4, y - 2, x + 4, y - 2), BRAMBLE_DK, 2.2)
    rn = normals(rp)
    lace = [(x + nx * (6 if (i // 5) % 2 else -6), y + ny * (6 if (i // 5) % 2 else -6)) for i, ((x, y), (nx, ny)) in enumerate(zip(rp, rn)) if i % 5 == 0]
    inner += LN(poly(lace), INK, 5) + LN(poly(lace), BRAMBLE_L, 2.6)
    s += clip + '<g clip-path="url(#rfkdrape)">%s</g>' % inner + P(DRAPE_IN[0], "none", 3)
    # a couple of leaves on the lacing
    s += leaf(lace[2][0], lace[2][1], -120, 9) + leaf(lace[5][0], lace[5][1], -70, 9)
    return s

def cape():
    return drape_one() + mirror(drape_one().replace("rfkdrape", "rfkdrape2"), 128)

# ---------------------------------------------------------------- thornwood spear (right paw)
SPEAR_K = 0.92   # the whole spear, scaled about the grip so the tusk tip stays inside the canvas
TUSK = ((-10, -160), (10, -158), (6, -222), (-20, -196), (2, -190))

def spear():
    s = ""
    # red-ochre cloth strips hanging from the lashing (behind the shaft)
    for d in ("M -6 -154 Q -20 -138 -18 -114 L -11 -116 Q -12 -136 -2 -150 Z", "M -4 -150 Q -10 -132 -4 -112 L 2 -116 Q -4 -132 2 -148 Z"):
        s += P(d, OCHRE, 2.6)
    # the twisted bramble shaft
    s += braid((0, 30), (0, -60), (0, -152), w=7, amp=2.8, waves=7, thorns=5, thorn_len=10, seed=31, ink=3,
               leaves=((0.42, 1, 9), (0.7, -1, 8)))
    s += CI(0, 32, 6, THORN, 3) + CI(-1.5, 30.5, 1.6, IVORY_L, 0)
    # the leather grip
    for y in range(-6, 22, 6):
        s += RC(-7.5, y, 15, 6.5, HIDE, 2, 2.4)
    # the tusk blade, lashed on with leather
    t, d = crescent(*TUSK, ink=4.5)
    s += t
    for i, y in enumerate((-166, -159, -152)):
        s += RC(-11, y, 22, 7.5, HIDE_DK if i % 2 else HIDE, 2.5, 2.6)
    s += LN("M -8 -149 L 8 -168", OCHRE, 2.2)
    # bone fetishes and a tiny dangling skull on a cord
    s += LN("M 9 -154 Q 18 -142 20 -126", INK, 3.6) + LN("M 9 -154 Q 18 -142 20 -126", BRAMBLE_DK, 1.6)
    bone = '<g transform="rotate(64 16 -142)">%s</g>' % (RC(9, -144.5, 14, 5, THORN, 2, 2) + CI(9, -144.5, 2.8, THORN, 2) + CI(9, -139.5, 2.8, THORN, 2)
                                                        + CI(23, -144.5, 2.8, THORN, 2) + CI(23, -139.5, 2.8, THORN, 2) + RC(10, -143.5, 12, 3, THORN, 1, 0))
    s += bone
    s += P("M 13 -126 Q 13 -134 20 -134 Q 27 -134 27 -126 Q 27 -121 23 -119 L 23 -116 L 17 -116 L 17 -119 Q 13 -121 13 -126 Z", THORN, 2.4)
    s += CI(17.6, -126, 2, BRAMBLE_DK, 0) + CI(22.4, -126, 2, BRAMBLE_DK, 0)
    s += CI(-1, -126, 3.4, VINE, 2) + CI(3, -134, 3, OCHRE, 2)
    return RHAND('<g transform="scale(%.2f)">%s</g>' % (SPEAR_K, s))

def spear_tusk():
    d = "M %s Q %s %s Q %s %s Z" % (pt(TUSK[0]), pt(TUSK[3]), pt(TUSK[2]), pt(TUSK[4]), pt(TUSK[1]))
    return RHAND('<g transform="scale(%.2f)">%s</g>' % (SPEAR_K, P(d, "#ffffff", 0)))

# ---------------------------------------------------------------- the glints and the dust
def glint(art, n, spots, size, gap, life=0.7, at=None):
    g = {"kind": "glint", "sprite": "k_%s_thorn" % art, "n": n, "spots": spots, "size": size, "life": life, "gap": gap}
    if at: g["at"] = at
    return g

def dust(n, box, vx, vy, life, size, grow=1.0, alpha=0.45, at="behind"):
    return {"kind": "particles", "sprite": "a_wisp", "n": n, "box": box, "vx": vx, "vy": vy, "life": life, "size": size,
            "grow": grow, "color": DUSTC, "alpha": alpha, "blend": "BLEND", "at": at}

SET = {
    "key": "rfk", "name": "Razorfen Kraul", "zone": "rfk", "lua": "RazorfenKraul", "file": "razorfen_kraul",
    "about": "Razorfen Kraul set: quilboar bramble, tusks and bone quills, with thorns that burst up out of the ground and Charlga's earth magic. The whole set comes from finishing Razorfen Kraul.",
    "preview_fur": "fur_midnight",
    "pieces": [
        {"id": "set_rfk_headdress", "slot": "head", "kind": "head", "art": "rfk_headdress", "name": "Charlga's Thornwoven Headdress", "rarity": 5,
         "icon": "INV_Helmet_24", "boss": "Charlga Razorflank", "word": "headdress",
         "svg": helm(), "layers": {"stone": helm_stone(), "thorn": thorn_sprite()},
         "anim": [
             {"kind": "pulse", "key": K("rfk_headdress", "stone"), "a": [0.3, 1.0], "speed": 1.6, "blend": "ADD", "color": AMBERC},
             glint("rfk_headdress", 3, [[130, 108, 214, 132], [298, 108, 382, 132]], [52, 68], [0.4, 1.4], life=0.75),
         ]},
        {"id": "set_rfk_shoulders", "slot": "shoulder", "kind": "shoulder", "art": "rfk_shoulders", "name": "Ramtusk's Great-Tusk Pauldrons", "rarity": 4,
         "icon": "INV_Shoulder_12", "boss": "Overlord Ramtusk", "word": "shoulders",
         "svg": pauldron(), "layers": {"thorn": thorn_sprite()},
         "anim": [
             glint("rfk_shoulders", 2, [[60, 208, 110, 236], [402, 208, 452, 236]], [44, 58], [0.6, 1.6]),
         ]},
        {"id": "set_rfk_chest", "slot": "chest", "kind": "chest", "art": "rfk_chest", "name": "Blind Hunter's Leatherwing Jerkin", "rarity": 4,
         "icon": "INV_Chest_Leather_09", "boss": "Blind Hunter", "word": "jerkin",
         "svg": chest(), "layers": {"bead": chest_bead(), "thorn": thorn_sprite()},
         "anim": [
             {"kind": "pulse", "key": K("rfk_chest", "bead"), "a": [0.25, 0.9], "speed": 1.3, "blend": "ADD", "color": AMBERC},
             glint("rfk_chest", 1, [[192, 318, 222, 346], [290, 318, 320, 346]], [36, 46], [0.5, 1.4]),
         ]},
        {"id": "set_rfk_cape", "slot": "back", "kind": "back", "art": "rfk_cape", "name": "Agathelos' Bristleback Drape", "rarity": 4,
         "icon": "INV_Misc_Cape_19", "boss": "Agathelos the Raging", "word": "cape",
         "svg": cape(), "layers": {"thorn": thorn_sprite()},
         "anim": [
             glint("rfk_cape", 3, [[20, 240, 100, 420], [412, 240, 492, 420]], [36, 50], [0.4, 1.2]),
             dust(2, [26, 432, 96, 462], [-12, 0], [-14, -4], [1.4, 2.0], [28, 40], alpha=0.6, at="front"),
             dust(2, [416, 432, 486, 462], [0, 12], [-14, -4], [1.4, 2.0], [28, 40], alpha=0.6, at="front"),
         ]},
        {"id": "set_rfk_spear", "slot": "main", "kind": "weapon", "art": "rfk_spear", "name": "Jargba's Thornwood Spear", "rarity": 5,
         "icon": "INV_Spear_03", "boss": "Death Speaker Jargba", "word": "spear",
         "svg": spear(), "layers": {"thorn": thorn_sprite(), "tusk": spear_tusk()},
         "anim": [
             glint("rfk_spear", 2, [[340, 330, 362, 370], [360, 256, 382, 296], [380, 180, 400, 220]], [40, 52], [0.5, 1.5]),
             {"kind": "scroll", "sprite": "a_shine", "mask": K("rfk_spear", "tusk"), "scale": 80, "vx": 0, "vy": -50, "color": [1, 0.95, 0.8], "blend": "ADD", "alpha": 0.85},
         ]},
        {"id": "set_rfk_aura", "slot": "effect", "kind": "effect", "art": "fx_rfk_ward", "name": "Halmgar's Bramble Ward", "rarity": 4,
         "icon": "Spell_Nature_Thorns", "boss": "Earthcaller Halmgar", "word": "aura", "glow": (0.85, 0.65, 0.3),
         "fx": {"layer": "back", "anim": "pulse"},
         "layers": {"thorn": thorn_cluster()},
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [0.9, 0.65, 0.25], "a": [0.15, 0.45], "speed": 1.2, "blend": "ADD", "at": "behind"},
             glint("fx_rfk_ward", 4, [[30, 405, 175, 465], [337, 405, 482, 465]], [84, 110], [0.2, 0.8], life=0.9, at="front"),
             glint("fx_rfk_ward", 4, [[20, 330, 140, 430], [372, 330, 492, 430]], [104, 136], [0.25, 0.9], life=0.9, at="behind"),
             dust(5, [40, 446, 472, 478], [-14, 14], [-26, -10], [1.6, 2.4], [40, 60], grow=1.2, alpha=0.7, at="front"),
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
