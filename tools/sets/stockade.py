"""The Stockade set (1.8.0): Stormwind's prison during Bazil Thredd's riot. A dented jailer's bucket-helm
with its barred visor flipped up, riveted manacle pauldrons, a convict-striped vest with a padlock buckle,
a prison-blanket drape hung with chains, a ball and chain, and a jailbreak of flung keys and fluttering
wanted posters. Everything that hangs swings like a pendulum (a ping-pong flipbook turned about its hang
point). The whole set comes from finishing the real dungeon (RealDungeons.lua); The Stockade has three
Adventure bosses, so each gives two pieces.
  python3 tools/sets/stockade.py            -> Art/v/k_stocks_*.tga, Art/stocks_*.tga, Sets/Stockade.lua
  python3 tools/set_preview.py tools/sets/stockade.py <out>   -> animated preview
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: prison iron and rust, convict stripes, grey wool, Stormwind blue and gold, riot lantern-light
IRON, IRON_DK, IRON_LT = "#5e626a", "#383b42", "#8e939c"
RUST, RUST_LT = "#a4552c", "#d27b3d"
STRIPE_DK, STRIPE_LT = "#2d2d33", "#e8e0ca"
WOOL, WOOL_DK, WOOL_LT = "#8a8580", "#67625e", "#a9a49e"
SW_BLUE, SW_GOLD = "#2d4f8f", "#e0b84a"
LANTERN, PARCH = "#ffc35a", "#e7d4a2"
ROPE, ROPE_DK = "#c9a46a", "#8c6a3a"
WOOD, WOOD_DK = "#8a5a32", "#5e3a1e"
RED = "#b8332a"

SWING = (-1, 0, 1, 0)          # the pendulum: left, centre, right, centre (frames 1, 2, 3, 2)

def blur(s): return '<g filter="url(#blur)">%s</g>' % s
def rot(x, y, ang, s, sc=1.0):
    return '<g transform="translate(%.1f %.1f) rotate(%.1f) scale(%.3f)">%s</g>' % (x, y, ang, sc, s)

def sprite(inner, S=32):
    """a small particle sprite: the drawing centred in an exact S x S box (faint corner dots fix the crop)"""
    dots = ('<rect x="2" y="2" width="1" height="1" fill="#fff" opacity=".03"/>'
            '<rect x="%d" y="%d" width="1" height="1" fill="#fff" opacity=".03"/>' % (1 + S, 1 + S))
    return '<g transform="translate(%.1f %.1f)">%s</g>%s' % (2 + S / 2.0, 2 + S / 2.0, inner, dots)

# canvas helpers: a point in head space / body space / the right paw -> the 512 canvas (for glint spots)
def hc(x, y): return [round(2 * (128 + (x - 128) * 0.8)), round(2 * (16 + (y - 28) * 0.8 + 16))]
def bc(x, y): return [round(2 * x), round(2 * (y + 16))]
def rc(x, y):
    a = math.radians(14)
    return bc(166 + x * math.cos(a) - y * math.sin(a), 200 + x * math.sin(a) + y * math.cos(a))
def box(p, q, pad=0): return [min(p[0], q[0]) - pad, min(p[1], q[1]) - pad, max(p[0], q[0]) + pad, max(p[1], q[1]) + pad]
def swung(hx, hy, ang, dx, dy):
    """where a point (dx, dy) below a hang point lands when the pendulum is turned by ang degrees"""
    a = math.radians(-ang)
    return hx + dx * math.cos(a) - dy * math.sin(a), hy + dx * math.sin(a) + dy * math.cos(a)

# ---------------------------------------------------------------- iron bits
def ring_path(rx, ry, t):
    """an oval ring (a chain link seen face-on) centred on 0, 0: outer and inner ovals, even-odd filled"""
    return ("M %.1f 0 A %.1f %.1f 0 1 0 %.1f 0 A %.1f %.1f 0 1 0 %.1f 0 Z "
            "M %.1f 0 A %.1f %.1f 0 1 0 %.1f 0 A %.1f %.1f 0 1 0 %.1f 0 Z") % (
        -rx, rx, ry, rx, rx, ry, -rx, -(rx - t), rx - t, ry - t, rx - t, rx - t, ry - t, -(rx - t))

def link(face, L, w, sw=2.4, col=IRON):
    """one link hanging along +y, centred on 0, 0: face-on (an open oval) or edge-on (a flat bar)"""
    if face:
        s = '<path d="%s" fill="%s" fill-rule="evenodd" stroke="%s" stroke-width="%s"/>' % (ring_path(w, L * 0.62, w * 0.55), col, INK, sw)
        return s + LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (-w * 0.62, -L * 0.3, -w * 0.82, 0, -w * 0.62, L * 0.3), IRON_LT, 1.2)
    return RC(-w * 0.42, -L * 0.62, w * 0.84, L * 1.24, col, w * 0.42, sw) + LN("M %.1f %.1f L %.1f %.1f" % (-w * 0.1, -L * 0.4, -w * 0.1, L * 0.4), IRON_LT, 1.1)

def chain_down(n, L, w, sw=2.4, start=0):
    """n links hanging straight down from 0, 0 (the hang point); returns (svg, y of the last link's bottom)"""
    s = ""
    for i in range(n):
        y = L * 0.5 + i * L * 0.78
        s += rot(0, y, 0, link((i + start) % 2 == 0, L, w, sw))
    return s, L * 0.5 + (n - 1) * L * 0.78 + L * 0.5

def chain_along(pts, L, w, sw=2.2):
    """links laid along a polyline (for the swags on the drape)"""
    s = ""
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        ang = math.degrees(math.atan2(x1 - x0, y1 - y0))
        s += rot((x0 + x1) / 2, (y0 + y1) / 2, -ang, link(i % 2 == 0, L, w, sw))
    return s

def rivet(x, y, r=3.2):
    return CI(x, y, r, IRON_LT, 1.8) + CI(x - r * 0.3, y - r * 0.3, r * 0.35, "#ffffff", 0)

def rust_streak(x, y, L, w=3):
    return P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
        x - w, y, x - w * 0.6, y + L * 0.6, x, y + L, x + w * 0.5, y + L * 0.5, x + w, y), RUST, 0, ' opacity=".85"')

def padlock(cx, cy, s=1.0, open_=False):
    """a padlock: its shackle loop on top, an iron body with a keyhole; cy is the top of the shackle"""
    w, h = 22 * s, 18 * s
    by = cy + 9 * s
    sh = "M %.1f %.1f L %.1f %.1f A %.1f %.1f 0 0 1 %.1f %.1f L %.1f %.1f" % (
        cx - 6.5 * s, by + 2, cx - 6.5 * s, cy + 6 * s, 6.5 * s, 6.5 * s, cx + 6.5 * s, cy + 6 * s, cx + 6.5 * s, by + (-3 * s if open_ else 2))
    out = LN(sh, INK, 6.5 * s) + LN(sh, IRON_LT, 3.2 * s)
    out += RC(cx - w / 2, by, w, h, IRON, 4 * s, 3 * s)
    out += RC(cx - w / 2 + 3 * s, by + 2.5 * s, w - 6 * s, 3 * s, IRON_LT, 1.5 * s, 0)
    out += CI(cx, by + h * 0.48, 2.6 * s, STRIPE_DK, 0) + P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (
        cx - 1.6 * s, by + h * 0.5, cx + 1.6 * s, by + h * 0.5, cx, by + h * 0.8), STRIPE_DK, 0)
    out += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Z" % (
        cx + w / 2 - 6 * s, by + h - 1, cx + w / 2 - 2 * s, by + h - 6 * s, cx + w / 2 - 1, by + h * 0.4, cx + w / 2 - 1, by + h - 1), RUST, 0, ' opacity=".8"')
    return out

def manacle(cx, cy, r, sw=3.2, gap=40):
    """an open manacle: a thick iron cuff ring with a hinge and its jaw swung open (cy is the top of the ring)"""
    c = cy + r
    a0, a1 = math.radians(90 - gap / 2.0 + 180), math.radians(90 + gap / 2.0 + 180)
    p = lambda a, rr: (cx + math.cos(a) * rr, c - math.sin(a) * rr)
    # the cuff: an arc from one side of the gap all round to the other
    ro, ri = r, r * 0.55
    x0, y0 = p(math.radians(-90 + gap / 2.0 + 20), ro)
    d = "M %.1f %.1f A %.1f %.1f 0 1 0 %.1f %.1f L %.1f %.1f A %.1f %.1f 0 1 1 %.1f %.1f Z" % (
        p(math.radians(-60), ro) + (ro, ro) + p(math.radians(-120), ro) + p(math.radians(-120), ri) + (ri, ri) + p(math.radians(-60), ri))
    s = P(d, IRON, sw)
    s += LN("M %.1f %.1f A %.1f %.1f 0 0 1 %.1f %.1f" % (p(math.radians(200), r * 0.78) + (r * 0.78, r * 0.78) + p(math.radians(110), r * 0.78)), IRON_LT, 1.6)
    # the hinge at the top and the latch lugs at the open jaw
    s += CI(cx, c - r * 0.78, r * 0.28, IRON_LT, sw * 0.7)
    for a in (-60, -120):
        x, y = p(math.radians(a), r * 0.78)
        s += RC(x - r * 0.22, y - r * 0.14, r * 0.44, r * 0.36, IRON_DK, r * 0.1, sw * 0.6)
    s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Z" % (cx - r * 0.95, c + r * 0.1, cx - r * 0.9, c + r * 0.5, cx - r * 0.55, c + r * 0.62, cx - r * 0.7, c + r * 0.1), RUST, 0, ' opacity=".8"')
    return s

def spiked_ball(cx, cy, r):
    s = ""
    for i in range(8):
        a = math.radians(i * 45 + 22.5)
        b0 = (cx + math.cos(a - 0.32) * r * 0.86, cy + math.sin(a - 0.32) * r * 0.86)
        b1 = (cx + math.cos(a + 0.32) * r * 0.86, cy + math.sin(a + 0.32) * r * 0.86)
        tip = (cx + math.cos(a) * r * 1.5, cy + math.sin(a) * r * 1.5)
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (b0 + tip + b1), IRON_LT, r * 0.16)
    s += CI(cx, cy, r, IRON, r * 0.2)
    s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
        cx + r * 0.1, cy + r * 0.35, cx + r * 0.55, cy + r * 0.15, cx + r * 0.6, cy + r * 0.55, cx + r * 0.3, cy + r * 0.8, cx + r * 0.1, cy + r * 0.35), RUST, 0)
    s += EL(cx - r * 0.45, cy - r * 0.1, r * 0.2, r * 0.13, RUST_LT, 0, 30)
    s += EL(cx - r * 0.3, cy - r * 0.45, r * 0.32, r * 0.18, IRON_LT, 0, -35) + CI(cx - r * 0.38, cy - r * 0.5, r * 0.1, "#ffffff", 0)
    s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (cx + r * 0.75, cy - r * 0.2, cx + r * 0.6, cy + r * 0.5, cx + r * 0.05, cy + r * 0.78), IRON_DK, r * 0.14)
    return s

def plain_ball(cx, cy, r):
    return (CI(cx, cy, r, IRON, r * 0.3) + EL(cx - r * 0.3, cy - r * 0.35, r * 0.38, r * 0.24, IRON_LT, 0, -30)
            + CI(cx + r * 0.3, cy + r * 0.3, r * 0.22, RUST, 0))

def digit(ch, x, y, h, col, w):
    """plain stamped digits for the number tag"""
    W = h * 0.55
    if ch == "2":
        d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f L %.1f %.1f" % (
            x, y + h * 0.25, x + W * 0.5, y - h * 0.08, x + W, y + h * 0.25, x + W, y + h * 0.5, x + W * 0.3, y + h * 0.78, x, y + h, x + W, y + h)
    else:
        return (EL(x + W / 2, y + h * 0.25, W * 0.42, h * 0.24, "none", w) + EL(x + W / 2, y + h * 0.72, W * 0.5, h * 0.27, "none", w)).replace(INK, col)
    return LN(d, col, w)

# ---------------------------------------------------------------- helm: the jailer's bucket-helm (head space)
BUCKET = "M 46 102 L 52 32 Q 128 14 204 32 L 210 102 Q 128 88 46 102 Z"
BAND = "M 47 80 Q 128 68 209 80 L 211 104 Q 128 90 45 104 Z"
HELM_HANG = (42, 96)          # the cat's right side (the viewer's left), clear of the flail
def lion_stamp(cx, cy, r):
    """the gold Stormwind lion stamped on the band, half of it scratched off"""
    s = CI(cx, cy, r, SW_GOLD, 2.6)
    mane = ""
    for i in range(10):
        a = math.radians(i * 36)
        mane += CI(cx + math.cos(a) * r * 0.62, cy + math.sin(a) * r * 0.62, r * 0.24, "#c99a2e", 0)
    s += mane + CI(cx, cy + r * 0.05, r * 0.48, SW_GOLD, 1.6)
    s += CI(cx - r * 0.18, cy - r * 0.05, r * 0.07, INK, 0) + CI(cx + r * 0.18, cy - r * 0.05, r * 0.07, INK, 0)
    s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (cx - r * 0.12, cy + r * 0.15, cx + r * 0.12, cy + r * 0.15, cx, cy + r * 0.28), INK, 0)
    # scratched off on the right half: the blue band showing through in rough strokes
    for i, (dx, dy, L) in enumerate(((0.15, -0.7, 0.8), (0.35, -0.35, 0.9), (0.3, 0.1, 0.9), (0.45, 0.5, 0.7))):
        x, y = cx + dx * r, cy + dy * r
        s += LN("M %.1f %.1f L %.1f %.1f" % (x, y, x + L * r * 0.7, y + L * r * 0.35), SW_BLUE, r * 0.22)
    s += LN("M %.1f %.1f L %.1f %.1f" % (cx - r * 0.1, cy - r * 0.85, cx + r * 1.1, cy - r * 0.1), "#f6e2a0", 1.0)
    return s

def helm():
    clip = '<defs><clipPath id="stbucket"><path d="%s"/></clipPath></defs>' % BUCKET
    # the barred visor flipped up on top: its hinge arms run down to the sides of the helm
    s = clip
    for sg in (-1, 1):
        x = 128 + sg * 80
        s += LN("M %d 60 L %d 10" % (x - sg, 128 + sg * 56), INK, 11) + LN("M %d 60 L %d 10" % (x - sg, 128 + sg * 56), IRON, 6)
    vis = "M 70 -4 Q 128 -14 186 -4 L 182 26 Q 128 18 74 26 Z"
    s += P(vis, IRON, 5)
    s += '<defs><clipPath id="stvisor"><path d="%s"/></clipPath></defs>' % vis
    slots = ""
    for i in range(6):
        x = 82 + i * 17.5
        slots += RC(x, -10, 9, 34, STRIPE_DK, 3, 0)
    s += '<g clip-path="url(#stvisor)">%s</g>' % slots + P(vis, "none", 5)
    for i in range(7):
        x = 77.5 + i * 17.5
        s += LN("M %.1f -6 L %.1f 23" % (x, x), IRON_LT, 2)
    s += rivet(76, 0, 2.6) + rivet(180, 0, 2.6)
    # the bucket
    s += P(BUCKET, IRON, 5)
    body = ""
    body += P("M 50 34 Q 70 30 84 28 L 76 104 L 44 104 Z", IRON_LT, 0, ' opacity=".55"')
    body += P("M 206 34 Q 190 30 176 28 L 182 104 L 212 104 Z", IRON_DK, 0, ' opacity=".55"')
    # dents and scratches
    body += EL(152, 50, 13, 8, IRON_DK, 0, -12) + LN("M 140 46 Q 152 40 165 48", IRON_LT, 2.2)
    body += EL(96, 60, 9, 6, IRON_DK, 0, 10) + LN("M 88 57 Q 96 53 105 57", IRON_LT, 2)
    body += LN("M 118 38 L 132 46 M 172 64 L 186 58", IRON_LT, 1.6)
    # rust streaks running down from the rivets
    for x, L in ((70, 18), (128, 12), (186, 22)): body += rust_streak(x, 46, L)
    body += P(BAND, SW_BLUE, 0) + LN("M 47 83 Q 128 71 209 83", "#5578b8", 2)
    body += P("M 166 82 Q 184 80 198 84 L 200 96 Q 186 94 170 93 Z", IRON, 0) + LN("M 166 82 Q 184 80 198 84", IRON_LT, 1.2)    # blue paint chipped off the band
    s += '<g clip-path="url(#stbucket)">%s</g>' % body
    s += P(BUCKET, "none", 5) + LN("M 47 80 Q 128 68 209 80", INK, 3)
    s += LN("M 50 34 Q 128 16 206 34", IRON_LT, 2.5)
    for x in (58, 84, 172, 198):
        s += rivet(x, 85.5 + 6.5 * ((x - 128) / 82.0) ** 2, 3)
    for x in (70, 128, 186): s += rivet(x, 44, 3)
    s += lion_stamp(128, 84, 13)
    # visor hinge pivots on the sides
    for x in (49, 207): s += CI(x, 60, 6, IRON_LT, 3) + CI(x, 60, 2, INK, 0)
    # the iron eye of the snapped shackle on the right side
    s += CI(HELM_HANG[0], HELM_HANG[1], 5, IRON_LT, 3) + CI(HELM_HANG[0], HELM_HANG[1], 2, IRON_DK, 0)
    return HEAD(s)

HELM_SWING = 20
def helm_chain_body():
    """3 links and a snapped shackle ring hanging straight down from 0, 0"""
    s, y = chain_down(3, 11, 4.4, 2.6)
    # the snapped shackle: a ring with a broken gap at the bottom, its jagged ends bright
    r, cy = 9, y + 7
    pt = lambda deg: (r * math.cos(math.radians(deg)), cy + r * math.sin(math.radians(deg)))
    d = "M %.1f %.1f A %.1f %.1f 0 1 1 %.1f %.1f" % (pt(120) + (r, r) + pt(60))
    s += LN(d, INK, 8.5) + LN(d, IRON, 4.6)
    s += LN("M %.1f %.1f A %.1f %.1f 0 0 1 %.1f %.1f" % (pt(170) + (r, r) + pt(250)), IRON_LT, 1.4)
    for deg in (60, 120):
        x, yy = pt(deg)
        s += P("M %.1f %.1f l 2.5 2 l -2 1 l 1.5 2.5 l -4 -2 Z" % (x - 1.2, yy - 1.5), IRON_LT, 1.2)
    return s, cy + r

def helm_chain(k):
    return (HEAD(rot(HELM_HANG[0], HELM_HANG[1], -HELM_SWING * SWING[k], helm_chain_body()[0])), True)

def helm_spark_spot():
    end = helm_chain_body()[1]
    pts = [hc(*swung(HELM_HANG[0], HELM_HANG[1], a, 0, end)) for a in (-HELM_SWING, HELM_SWING)]
    return box(pts[0], pts[1], 10)

# ---------------------------------------------------------------- shoulders (body space)
def dome_path(cx, cy):
    return "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 32, cy + 8, cx + 28, cy - 24, cx - 4, cy - 24,
        cx - 38, cy - 22, cx - 40, cy + 12, cx - 4, cy + 24, cx + 32, cy + 8)

SH_HANG = (SH_C[0] - 37, SH_C[1] + 12)
def pauldron():
    cx, cy = SH_C
    dome = dome_path(cx, cy)
    s = '<defs><clipPath id="stdome"><path d="%s"/></clipPath></defs>' % dome
    # a lower lame peeking out under the dome
    lame = "M %d %d Q %d %d %d %d L %d %d Q %d %d %d %d Z" % (cx - 42, cy + 6, cx - 6, cy + 26, cx + 30, cy + 8, cx + 28, cy + 20, cx - 6, cy + 36, cx - 38, cy + 20)
    s += P(lame, IRON_DK, 4.5)
    for x in (cx - 30, cx - 6, cx + 18): s += rivet(x, cy + 24 - abs(x - cx + 6) * 0.2, 2.6)
    s += P(dome, IRON, 5)
    inner = P("M %d %d Q %d %d %d %d L %d %d Z" % (cx - 40, cy + 12, cx - 36, cy - 20, cx - 6, cy - 24, cx - 20, cy + 16), IRON_LT, 0, ' opacity=".45"')
    inner += EL(cx + 10, cy - 8, 9, 6, IRON_DK, 0, 20) + LN("M %d %d Q %d %d %d %d" % (cx + 3, cy - 12, cx + 10, cy - 16, cx + 18, cy - 10), IRON_LT, 1.8)
    for x, L in ((cx - 24, 22), (cx + 2, 16), (cx + 20, 20)): inner += rust_streak(x, cy - 14, L, 2.6)
    s += '<g clip-path="url(#stdome)">%s</g>' % inner + P(dome, "none", 5)
    rim = "M %d %d Q %d %d %d %d" % (cx - 38, cy + 8, cx - 6, cy + 22, cx + 30, cy + 6)
    s += LN(rim, INK, 9) + LN(rim, IRON_LT, 5)
    for x in (cx - 30, cx - 18, cx - 6, cx + 6, cx + 18): s += rivet(x, cy + 13 + (2 if abs(x - cx + 6) < 14 else 0) - abs(x - cx) * 0.05, 2.4)
    for x, y in ((cx - 28, cy - 12), (cx - 10, cy - 19), (cx + 12, cy - 18)): s += rivet(x, y, 2.6)
    # the padlock hasp on the front of the dome
    s += RC(cx - 12, cy - 6, 14, 16, IRON_DK, 2, 2.6) + RC(cx - 9, cy - 3, 8, 3, IRON_LT, 1, 0)
    s += padlock(cx - 5, cy + 2, 0.55)
    # the iron eye on the outer edge the chain hangs from
    s += CI(SH_HANG[0], SH_HANG[1], 4.5, IRON_LT, 2.6) + CI(SH_HANG[0], SH_HANG[1], 1.8, IRON_DK, 0)
    return BOTH(s)

SH_SWING = 22
def manacle_body():
    s, y = chain_down(3, 10, 4, 2.4)
    s += manacle(0, y - 2, 10, 3)
    return s, y - 2 + 20

def pauldron_manacle(k):
    return (BOTH(rot(SH_HANG[0], SH_HANG[1], -SH_SWING * SWING[k], manacle_body()[0])), True)

def manacle_spots():
    end = manacle_body()[1] - 8
    pts = [bc(*swung(SH_HANG[0], SH_HANG[1], a, 0, end)) for a in (-SH_SWING, SH_SWING)]
    b = box(pts[0], pts[1], 12)
    return [b, [512 - b[2], b[1], 512 - b[0], b[3]]]

# ---------------------------------------------------------------- chest: the convict vest (body space)
BELT_Y = 182
LOCK_HANG = (128, BELT_Y + 4)
TAG = (88, 148, 30, 22)        # x, y, w, h of the tin number tag
def stripes():
    s = ""
    for i in range(12):
        y = 104 + i * 10
        if i % 2 == 0: s += RC(40, y, 176, 10, STRIPE_DK, 0, 0)
    return s

def chest():
    s = '<defs><clipPath id="stbody"><path d="%s"/></clipPath></defs>' % BODY_OUT
    s += P(BODY_OUT, STRIPE_LT, 5)
    inner = stripes()
    # one patch, stitched on the lower right
    inner += RC(150, 150, 24, 20, WOOL, 2, 2.6)
    for i in range(4):
        inner += LN("M %d 150 L %d 154 M %d 170 L %d 166" % (154 + i * 6, 154 + i * 6, 154 + i * 6, 154 + i * 6), STRIPE_LT, 1.4)
    # wear and soot
    inner += P("M 60 214 Q 70 196 84 206 Q 96 196 110 214 Z", "#00000022", 0)
    s += '<g clip-path="url(#stbody)">%s</g>' % inner + P(BODY_OUT, "none", 5)
    # torn sleeve edges: ragged notches down both sides
    for sg in (-1, 1):
        x0 = 128 + sg * 51
        tear = "M %d 124 L %d 132 L %d 136 L %d 144 L %d 148 L %d 156 L %d 160" % (
            x0, x0 + sg * 6, x0 + sg * 1, x0 + sg * 8, x0 + sg * 3, x0 + sg * 9, x0 + sg * 5)
        s += P(tear + " L %d 160 Z" % (x0 - sg * 2), STRIPE_LT, 2.6)
        s += LN("M %d 134 l %d 2 M %d 146 l %d 2" % (x0 + sg * 2, sg * 5, x0 + sg * 3, sg * 5), STRIPE_DK, 1.6)
    # the rope belt
    rope = "M 62 %d Q 128 %d 194 %d" % (BELT_Y - 2, BELT_Y + 6, BELT_Y - 2)
    s += LN(rope, INK, 11) + LN(rope, ROPE, 7)
    for i in range(16):
        x = 66 + i * 8
        y = BELT_Y - 2 + 8 * (1 - ((x - 128) / 66.0) ** 2) * 0.5
        s += LN("M %.1f %.1f L %.1f %.1f" % (x - 2, y - 3, x + 2, y + 3), ROPE_DK, 1.6)
    s += CI(LOCK_HANG[0], LOCK_HANG[1] - 1, 4.5, IRON_LT, 2.6)
    # the stamped tin number tag
    x, y, w, h = TAG
    s += LN("M %d %d L %d %d" % (x + 4, y + 2, x + 2, y - 8), INK, 3) + LN("M %d %d L %d %d" % (x + w - 4, y + 2, x + w - 2, y - 8), INK, 3)
    s += RC(x, y, w, h, IRON_LT, 3, 3) + RC(x + 2, y + 2, w - 4, 4, "#c4c8ce", 1, 0)
    s += digit("2", x + 5, y + 5, 12, STRIPE_DK, 2.4) + digit("8", x + 16, y + 5, 12, STRIPE_DK, 2.2)
    s += rivet(x + 3.5, y + 3.5, 1.6) + rivet(x + w - 3.5, y + 3.5, 1.6)
    return s

LOCK_SWING = 18
def lock_body():
    return padlock(0, 0, 0.95)

def chest_lock(k):
    return (rot(LOCK_HANG[0], LOCK_HANG[1], -LOCK_SWING * SWING[k], lock_body()), True)

def chest_tag_mask():
    x, y, w, h = TAG
    return RC(x, y, w, h, "#ffffff", 3, 0)

# ---------------------------------------------------------------- cape: the prison-blanket drape (side drapes)
def drape_rivets(side):
    pts = qpts(*side, n=6)
    return [pts[i] for i in (1, 2, 3, 4)]

def stencil_s(cx, cy, sc):
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f" % (
        cx + 6 * sc, cy - 9 * sc, cx - 2 * sc, cy - 14 * sc, cx - 6 * sc, cy - 7 * sc,
        cx - 8 * sc, cy - 1 * sc, cx, cy, cx + 8 * sc, cy + 2 * sc, cx + 5 * sc, cy + 9 * sc, cx - 2 * sc, cy + 14 * sc, cx - 7 * sc, cy + 8 * sc)
    return LN(d, STRIPE_DK, 4.2 * sc, 0.85)

def cape():
    s = "".join(P(p, WOOL, 5) for p in DRAPE_OUT) + "".join(P(p, WOOL_DK, 3) for p in DRAPE_IN)
    # coarse blanket weave and the dark border stripe of an old prison blanket
    for side in DRAPE_EDGE:
        pts = qpts(*side, n=8)
        sg = 1 if pts[0][0] < 128 else -1
        d = "M " + " L ".join("%.1f %.1f" % (x + sg * 9, y) for x, y in pts[1:])
        s += LN(d, STRIPE_DK, 4) + LN("M " + " L ".join("%.1f %.1f" % (x + sg * 15, y) for x, y in pts[2:]), WOOL_LT, 2)
    # patches, stencilled S marks
    s += RC(36, 158, 14, 12, SW_BLUE, 2, 2.4) + LN("M 38 160 L 48 168 M 48 160 L 38 168", "#6a8acb", 1.2)
    s += RC(208, 172, 13, 13, WOOL_LT, 2, 2.4) + LN("M 210 175 L 219 175 M 210 182 L 219 182", WOOL_DK, 1.2)
    s += stencil_s(47, 186, 0.7) + stencil_s(212, 150, 0.7)
    # rivets the chain loops hang between
    for side in DRAPE_EDGE:
        for x, y in drape_rivets(side): s += rivet(x, y, 3.4)
    # the eyes at the drape tips the balls hang from
    for x, y in CAPE_BALL_HANG: s += CI(x, y, 3.5, IRON_LT, 2.2)
    return s

CAPE_BALL_HANG = [(34, 202), (222, 202)]
CAPE_SWING = 20
def swag(p0, p1, sag, k):
    """a loop of chain hanging between two rivets, its low point swaying sideways"""
    mx, my = (p0[0] + p1[0]) / 2.0, (p0[1] + p1[1]) / 2.0
    ctrl = (mx - 12 + SWING[k] * 6, my + sag)          # sags outward (left of the edge) and down
    pts = []
    for i in range(5):
        u = i / 4.0
        pts.append(((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * ctrl[0] + u * u * p1[0], (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * ctrl[1] + u * u * p1[1]))
    return pts

def cape_ball_body():
    s, y = chain_down(3, 8, 3.4, 2.2)
    return s + plain_ball(0, y + 6, 7.5), y + 13

def cape_chains(k):
    s = ""
    for side in DRAPE_EDGE:
        rv = drape_rivets(side)
        right = rv[0][0] > 128
        for a, b in zip(rv, rv[1:]):
            if right: a, b = (256 - a[0], a[1]), (256 - b[0], b[1])
            pts = swag(a, b, 12, k)
            if right: pts = [(256 - x, y) for x, y in pts]
            s += chain_along(pts, 9, 3.8, 2.2)
    for x, y in CAPE_BALL_HANG:
        s += rot(x, y, -CAPE_SWING * SWING[k], cape_ball_body()[0])
    # the rivet heads go back on top of the loops
    for side in DRAPE_EDGE:
        for x, y in drape_rivets(side): s += rivet(x, y, 3.4)
    return (s, True)

def cape_spots():
    end = cape_ball_body()[1] - 6
    out = []
    for x, y in CAPE_BALL_HANG:
        pts = [bc(*swung(x, y, a, 0, end)) for a in (-CAPE_SWING, CAPE_SWING)]
        out.append(box(pts[0], pts[1], 10))
    return out

# ---------------------------------------------------------------- weapon: the ball and chain (right paw)
FL_TOP = (0, -88)
FL_ANG = (-12, 14, 36)          # left-high, top, right-high (frames 1, 2, 3)
def flail():
    s = ""
    # the leather wrist loop
    loop = "M -4 14 Q -17 24 -4 31 Q 9 32 5 14"
    s += LN(loop, INK, 7.5) + LN(loop, "#7a4a2a", 4)
    s += RC(-6, -82, 12, 102, WOOD, 4, 4) + LN("M -2 -76 L -2 14", "#a87444", 2)
    s += LN("M 2 -60 L 3 -50 M 1 -30 L 2 -18", WOOD_DK, 1.6)
    for y, hh in ((-86, 12), (-50, 8), (-14, 8), (14, 9)): s += RC(-8, y, 16, hh, IRON, 2.5, 3) + rivet(0, y + hh / 2.0, 1.8)
    s += CI(FL_TOP[0], FL_TOP[1] - 2, 5, IRON_LT, 3) + CI(FL_TOP[0], FL_TOP[1] - 2, 2, IRON_DK, 0)
    return RHAND(s)

def flail_body():
    """the chain and spiked ball pointing straight up from the handle's eye (0, 0)"""
    s, y = chain_down(6, 10, 3.8, 2.4)
    s += spiked_ball(0, y + 12, 14)
    return '<g transform="scale(1,-1)">%s</g>' % s, y + 12

def flail_ball(k):
    a = FL_ANG[(0, 1, 2, 1)[k]]
    return (RHAND(rot(FL_TOP[0], FL_TOP[1] - 4, a, flail_body()[0])), True)

def flail_spots():
    R = flail_body()[1]
    out = []
    for a in (FL_ANG[0], FL_ANG[2]):
        x = FL_TOP[0] + math.sin(math.radians(a)) * R
        y = FL_TOP[1] - 4 - math.cos(math.radians(a)) * R
        p = rc(x, y)
        out.append([p[0] - 22, p[1] - 22, p[0] + 22, p[1] + 22])
    return out

# ---------------------------------------------------------------- aura: the jailbreak (custom sprites)
def key_sprite():
    k = ""
    KEY = "#b4b9c2"
    k += P("M 7 2 L 7 8 L 10 8 L 10 5.5 L 12 5.5 L 12 9.5 L 14.5 9.5 L 14.5 2 Z", KEY, 2.4)
    k += P("M -2 -2.6 L 14.5 -2.6 L 14.5 2.6 L -2 2.6 Z", KEY, 2.4)
    k += '<path d="%s" transform="translate(-8 0)" fill="%s" fill-rule="evenodd" stroke="%s" stroke-width="2.4"/>' % (ring_path(7.5, 7.5, 3.6), KEY, INK)
    k += LN("M -12 -3 Q -11 -6 -7 -6", "#ffffff", 1.2) + LN("M 0 -1 L 11 -1", "#ffffff", 0.9, 0.7)
    return sprite(rot(0, 0, -28, k), 32)

def poster_sprite():
    p = ""
    p += P("M -10 -13 L 10 -13 L 10 7 L 6 13 L -10 13 Z", PARCH, 2)
    p += P("M 10 7 L 5 8 L 6 13 Z", "#c9b27a", 1.4)
    p += RC(-8, -11, 16, 6, RED, 1, 0)
    p += LN("M -6 -8 L -4.5 -8 M -3 -8 L -1 -8 M 0.5 -8 L 2 -8 M 3.5 -8 L 6 -8", PARCH, 1.4)
    p += EL(0, 4, 3.4, 2.9, INK, 0) + "".join(CI(x, y, 1.3, INK, 0) for x, y in ((-3.6, -0.6), (-1.2, -2.2), (1.2, -2.2), (3.6, -0.6)))
    p += LN("M -6 10 L 3 10", "#b49a63", 1)
    return sprite(rot(0, 0, 8, p), 32)

ART = "fx_stocks_jailbreak"
SPARKC = [1, 0.8, 0.45]
SET = {
    "key": "stocks", "name": "The Stockade", "zone": "stocks", "lua": "Stockade", "file": "stockade",
    "about": "Stockade set: riveted prison iron, convict stripes and chains that swing, with keys and wanted posters flying in the riot. The whole set comes from finishing The Stockade.",
    "preview_fur": "fur_golden",
    "pieces": [
        {"id": "set_stocks_helm", "slot": "head", "kind": "head", "art": "stocks_helm", "name": "Thredd's Broken Shackle Helm", "rarity": 5,
         "icon": "INV_Helmet_01", "boss": "Bazil Thredd", "word": "helm",
         "svg": helm(), "layers": {"chain%d" % (k + 1): helm_chain(k) for k in range(3)},
         "anim": [
             {"kind": "flip", "keys": [K("stocks_helm", "chain%d" % i) for i in (1, 2, 3, 2)], "fps": 4},
             {"kind": "glint", "sprite": "a_spark", "n": 1, "spots": [helm_spark_spot()], "size": [16, 24], "gap": [0.5, 1.4],
              "color": [1, 0.8, 0.45], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_stocks_shoulders", "slot": "shoulder", "kind": "shoulder", "art": "stocks_shoulders", "name": "Ironknuckle's Manacle Pauldrons", "rarity": 4,
         "icon": "INV_Shoulder_20", "boss": "Bruegal Ironknuckle", "word": "shoulders",
         "svg": pauldron(), "layers": {"manacle%d" % (k + 1): pauldron_manacle(k) for k in range(3)},
         "anim": [
             {"kind": "flip", "keys": [K("stocks_shoulders", "manacle%d" % i) for i in (1, 2, 3, 2)], "fps": 4},
             {"kind": "glint", "sprite": "a_spark", "n": 2, "spots": manacle_spots(), "size": [14, 22], "gap": [0.8, 2.0],
              "color": [1, 0.75, 0.4], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_stocks_chest", "slot": "chest", "kind": "chest", "art": "stocks_chest", "name": "Deepfury's Convict Stripes", "rarity": 4,
         "icon": "INV_Shirt_16", "boss": "Kam Deepfury", "word": "vest",
         "svg": chest(), "layers": dict({"lock%d" % (k + 1): chest_lock(k) for k in range(3)}, tag=chest_tag_mask()),
         "anim": [
             {"kind": "flip", "keys": [K("stocks_chest", "lock%d" % i) for i in (1, 2, 3, 2)], "fps": 4},
             {"kind": "scroll", "sprite": "a_shine", "mask": K("stocks_chest", "tag"), "scale": 60, "vx": 40, "vy": 0, "color": [1, 0.95, 0.8], "blend": "ADD", "alpha": 0.8},
         ]},
        {"id": "set_stocks_cape", "slot": "back", "kind": "back", "art": "stocks_cape", "name": "Ironknuckle's Chain-Hem Drape", "rarity": 4,
         "icon": "INV_Misc_Cape_04", "boss": "Bruegal Ironknuckle", "word": "cape",
         "svg": cape(), "layers": {"chains%d" % (k + 1): cape_chains(k) for k in range(3)},
         "anim": [
             {"kind": "flip", "keys": [K("stocks_cape", "chains%d" % i) for i in (1, 2, 3, 2)], "fps": 5},
             {"kind": "glint", "sprite": "a_spark", "n": 2, "spots": cape_spots(), "size": [14, 22], "gap": [0.8, 2.2],
              "color": SPARKC, "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_stocks_flail", "slot": "main", "kind": "weapon", "art": "stocks_flail", "name": "Deepfury's Ball and Chain", "rarity": 5,
         "icon": "INV_Mace_01", "boss": "Kam Deepfury", "word": "flail",
         "svg": flail(), "layers": {"ball%d" % (k + 1): flail_ball(k) for k in range(3)},
         "anim": [
             {"kind": "flip", "keys": [K("stocks_flail", "ball%d" % i) for i in (1, 2, 3, 2)], "fps": 5},
             {"kind": "glint", "sprite": "a_spark", "n": 2, "spots": flail_spots(), "size": [16, 26], "gap": [0.4, 1.2],
              "color": [1, 0.8, 0.4], "blend": "ADD"},
         ]},
        {"id": "set_stocks_aura", "slot": "effect", "kind": "effect", "art": ART, "name": "Thredd's Jailbreak", "rarity": 4,
         "icon": "INV_Misc_Key_14", "boss": "Bazil Thredd", "word": "aura", "glow": (1.0, 0.78, 0.35),
         "fx": {"layer": "back", "anim": "flicker"},
         "layers": {"key": key_sprite(), "poster": poster_sprite()},
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [1, 0.7, 0.3], "a": [0.15, 0.45], "speed": 4, "flicker": True,
              "blend": "ADD", "at": "behind"},
             {"kind": "particles", "sprite": "k_%s_key" % ART, "n": 4, "box": [100, 370, 412, 440], "vx": [-50, 50], "vy": [-80, -45], "life": [1.0, 1.6],
              "size": [34, 44], "spin": [-5, 5], "at": "front"},
             {"kind": "particles", "sprite": "k_%s_poster" % ART, "n": 4, "box": [40, 0, 472, 40], "vx": [-10, 10], "vy": [30, 50], "life": [3.0, 4.2],
              "size": [40, 52], "spin": [-1, 1], "sway": 14, "at": "front"},
             {"kind": "glint", "sprite": "a_spark", "n": 3, "spots": [[60, 420, 452, 470]], "size": [14, 22], "gap": [0.4, 1.2],
              "color": SPARKC, "blend": "ADD", "at": "front"},
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
