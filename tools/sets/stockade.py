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

# canvas helpers: a point in head space / body space -> the 512 canvas (for glint spots)
def hc(x, y): return [round(2 * (128 + (x - 128) * 0.8)), round(2 * (16 + (y - 28) * 0.8 + 16))]
def bc(x, y): return [round(2 * x), round(2 * (y + 16))]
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

HOLE = "#1b1a1f"
def olink(face, L, w, sw=2.2, col=IRON):
    """a chunkier link along +y for chains that must read at game size: face-on an oval with a dark hole,
    edge-on a narrow bar with a bright edge"""
    if face:
        return (EL(0, 0, w, L * 0.6, col, sw) + EL(0, 0, w * 0.42, L * 0.34, HOLE, 0)
                + LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (-w * 0.7, -L * 0.3, -w * 0.9, 0, -w * 0.7, L * 0.3), IRON_LT, 1.2))
    return RC(-w * 0.36, -L * 0.6, w * 0.72, L * 1.2, IRON_DK, w * 0.36, sw) + LN("M %.1f %.1f L %.1f %.1f" % (-w * 0.05, -L * 0.38, -w * 0.05, L * 0.38), IRON_LT, 1.1)

def curve_pts(p0, c, p1, n=40):
    return [((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * c[0] + u * u * p1[0], (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * c[1] + u * u * p1[1]) for u in (k / float(n) for k in range(n + 1))]

def chain_curve(p0, c, p1, L, w, sw=2.2, step=0.78, start=0):
    """distinct links laid along a quadratic curve from p0 to p1, alternating face-on and edge-on;
    returns (svg, number of links)"""
    pts = curve_pts(p0, c, p1)
    acc = [0.0]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]): acc.append(acc[-1] + math.hypot(x1 - x0, y1 - y0))
    total = acc[-1]
    n = max(2, int(round((total - L * 0.2) / (L * step))))
    links = []
    for i in range(n):
        d = L * 0.5 + i * (total - L) / max(1, n - 1)
        j = next((k for k in range(1, len(acc)) if acc[k] >= d), len(acc) - 1)
        (x0, y0), (x1, y1) = pts[j - 1], pts[j]
        t = (d - acc[j - 1]) / max(1e-6, acc[j] - acc[j - 1])
        ang = math.degrees(math.atan2(x1 - x0, y1 - y0))
        links.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, -ang, (i + start) % 2 == 0))
    # edge-on links first, face-on links over them, so each oval sits over its neighbours' ends
    s = "".join(rot(x, y, a, olink(f, L, w, sw)) for x, y, a, f in links if not f)
    s += "".join(rot(x, y, a, olink(f, L, w, sw)) for x, y, a, f in links if f)
    return s, n

def stud(x, y, r=3.6):
    """a dark iron stud: the anchor a chain hangs from"""
    return CI(x, y, r, IRON_DK, 2) + CI(x, y, r * 0.45, IRON, 0) + CI(x - r * 0.35, y - r * 0.35, r * 0.25, IRON_LT, 0)

def rivet(x, y, r=3.2):
    return CI(x, y, r, IRON_LT, 1.8) + CI(x - r * 0.3, y - r * 0.3, r * 0.35, "#ffffff", 0)

def rust_streak(x, y, L, w=3):
    return P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
        x - w, y, x - w * 0.6, y + L * 0.6, x, y + L, x + w * 0.5, y + L * 0.5, x + w, y), RUST, 0, ' opacity=".85"')

def padlock(cx, cy, s=1.0, open_=False, body=IRON, hi=IRON_LT):
    """a padlock: its shackle loop on top, an iron (or brass) body with a keyhole; cy is the top of the shackle"""
    w, h = 22 * s, 18 * s
    by = cy + 9 * s
    sh = "M %.1f %.1f L %.1f %.1f A %.1f %.1f 0 0 1 %.1f %.1f L %.1f %.1f" % (
        cx - 6.5 * s, by + 2, cx - 6.5 * s, cy + 6 * s, 6.5 * s, 6.5 * s, cx + 6.5 * s, cy + 6 * s, cx + 6.5 * s, by + (-3 * s if open_ else 2))
    out = LN(sh, INK, 6.5 * s) + LN(sh, IRON_LT, 3.2 * s)
    out += RC(cx - w / 2, by, w, h, body, 4 * s, 3 * s)
    out += RC(cx - w / 2 + 3 * s, by + 2.5 * s, w - 6 * s, 3 * s, hi, 1.5 * s, 0)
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
    # rust blotches with ragged edges (not a level band, which reads as liquid in a glass ball)
    blot = lambda ox, oy, sc: P("M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % tuple(
        v for q in ((-0.5, -0.3), (0.05, -0.55), (0.2, -0.2), (0.6, -0.35), (0.5, 0.25), (0.0, 0.5), (-0.45, 0.3))
        for v in (cx + (ox + q[0] * sc) * r, cy + (oy + q[1] * sc) * r)), RUST, 0)
    s += blot(0.3, 0.38, 0.9) + blot(-0.5, 0.15, 0.5) + blot(0.05, -0.35, 0.32)
    s += CI(cx + r * 0.28, cy + r * 0.3, r * 0.14, RUST_LT, 0) + CI(cx - r * 0.55, cy + r * 0.1, r * 0.1, RUST_LT, 0)
    # the riot-light catching its upper rim
    s += LN("M %.1f %.1f A %.1f %.1f 0 0 1 %.1f %.1f" % (cx - r * 0.78, cy - r * 0.38, r * 0.86, r * 0.86, cx + r * 0.62, cy - r * 0.58), LANTERN, r * 0.16, 0.9)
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
    """the gold Stormwind lion's head stamped on the band (a spiky mane round a face with a muzzle bump),
    half of it scratched through to bare iron"""
    pt = lambda dx, dy: (cx + dx * r, cy + dy * r)
    mane = []
    for i in range(22):
        a = math.radians(i * 360 / 22.0 - 90)
        rr = 1.0 if i % 2 == 0 else 0.74
        mane.append(pt(math.cos(a) * rr * 1.08, math.sin(a) * rr + 0.05))
    s = P("M " + " L ".join("%.1f %.1f" % q for q in mane) + " Z", "#c99a2e", 2.4)
    # ears, then the face: broad brow narrowing to the muzzle bump
    for sg in (-1, 1):
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (pt(sg * 0.28, -0.42) + pt(sg * 0.5, -0.72) + pt(sg * 0.58, -0.3)), SW_GOLD, 1.4)
    face = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
        pt(-0.55, -0.35) + pt(0, -0.62) + pt(0.55, -0.35) + pt(0.6, 0.1) + pt(0.3, 0.42) + pt(0.36, 0.82) + pt(0, 0.82)
        + pt(-0.36, 0.82) + pt(-0.3, 0.42) + pt(-0.6, 0.1) + pt(-0.55, -0.35))
    s += P(face, SW_GOLD, 1.6)
    s += EL(*(pt(0, 0.5) + (r * 0.3, r * 0.24, "#f2d272", 0)))
    s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (pt(-0.15, 0.28) + pt(0.15, 0.28) + pt(0, 0.44)), INK, 0)
    s += LN("M %.1f %.1f L %.1f %.1f M %.1f %.1f L %.1f %.1f" % (pt(-0.4, -0.08) + pt(-0.14, 0.02) + pt(0.4, -0.08) + pt(0.14, 0.02)), INK, r * 0.12)
    s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (pt(-0.5, -0.55) + pt(0, -1.1) + pt(0.5, -0.55)), "#f6e2a0", 1.0)
    # scratched through on the right half: a few thin bare-iron strokes
    for dx, dy, L in ((0.1, -0.75, 0.9), (0.2, -0.3, 1.0), (0.3, 0.15, 0.85), (0.15, 0.55, 0.7)):
        x, y = pt(dx, dy)
        s += LN("M %.1f %.1f L %.1f %.1f" % (x, y, x + L * r * 0.85, y + L * r * 0.3), IRON_LT, 0.9)
    return s

def helm():
    clip = '<defs><clipPath id="stbucket"><path d="%s"/></clipPath></defs>' % BUCKET
    # the barred visor flipped up on top: its hinge arms run down to the sides of the helm
    s = clip
    for sg in (-1, 1):
        x = 128 + sg * 80
        s += LN("M %d 60 L %d 16" % (x - sg, 128 + sg * 56), INK, 11) + LN("M %d 60 L %d 16" % (x - sg, 128 + sg * 56), IRON, 6)
    vis = "M 70 4 Q 128 -6 186 4 L 182 26 Q 128 18 74 26 Z"
    s += P(vis, IRON, 5)
    s += '<defs><clipPath id="stvisor"><path d="%s"/></clipPath></defs>' % vis
    slots = ""
    for i in range(6):
        x = 82 + i * 17.5
        slots += RC(x, -2, 9, 28, STRIPE_DK, 3, 0)
    s += '<g clip-path="url(#stvisor)">%s</g>' % slots + P(vis, "none", 5)
    for i in range(7):
        x = 77.5 + i * 17.5
        s += LN("M %.1f 2 L %.1f 23" % (x, x), IRON_LT, 2)
    s += LN("M 72 3 Q 128 -6.5 184 3", LANTERN, 2.2, 0.9)          # riot-light catching the top rail
    s += rivet(76, 8, 2.6) + rivet(180, 8, 2.6)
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
    for x, L in ((70, 22), (128, 14), (186, 26)): body += rust_streak(x, 46, L, 4)
    # rust eating along the lower rim above the band, at both corners
    body += P("M 44 80 Q 50 66 62 70 Q 70 62 80 70 Q 90 68 92 78 Z", RUST, 0, ' opacity=".9"') + LN("M 52 72 Q 62 66 72 70", RUST_LT, 2)
    body += P("M 212 80 Q 206 68 196 72 Q 186 64 176 72 L 174 80 Z", RUST, 0, ' opacity=".9"') + LN("M 198 72 Q 190 68 182 72", RUST_LT, 2)
    body += P(BAND, SW_BLUE, 0) + LN("M 47 83 Q 128 71 209 83", "#5578b8", 2)
    body += P("M 166 82 Q 184 80 198 84 L 200 96 Q 186 94 170 93 Z", IRON, 0) + LN("M 166 82 Q 184 80 198 84", IRON_LT, 1.2)    # blue paint chipped off the band
    s += '<g clip-path="url(#stbucket)">%s</g>' % body
    s += P(BUCKET, "none", 5) + LN("M 47 80 Q 128 68 209 80", INK, 3)
    s += LN("M 50 34 Q 128 16 206 34", LANTERN, 2.8, 0.9)          # warm riot-light along the rim
    for x in (58, 84, 172, 198):
        s += rivet(x, 85.5 + 6.5 * ((x - 128) / 82.0) ** 2, 3)
    for x in (70, 128, 186): s += rivet(x, 44, 3)
    s += lion_stamp(128, 83, 15)
    # visor hinge pivots on the sides
    for x in (49, 207): s += CI(x, 60, 6, IRON_LT, 3) + CI(x, 60, 2, INK, 0)
    # the iron eye of the snapped shackle on the right side
    s += CI(HELM_HANG[0], HELM_HANG[1], 5, IRON_LT, 3) + CI(HELM_HANG[0], HELM_HANG[1], 2, IRON_DK, 0)
    return HEAD(s)

HELM_SWING = 20
def helm_chain_body():
    """2 links and a snapped shackle ring hanging straight down from 0, 0 (short, so it ends above the pauldron)"""
    s, y = chain_down(2, 11, 4.4, 2.6)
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

SH_SCALE, SH_LIFT = 0.9, 4      # the dome a little smaller and higher, so its top meets the neckline
def sh_tf(x, y):
    """a point of the pauldron drawing -> body space (scaled about the dome's top, then raised)"""
    cx, cy = SH_C
    return cx + (x - cx) * SH_SCALE, cy - 24 - SH_LIFT + (y - (cy - 24)) * SH_SCALE

SH_HANG = sh_tf(SH_C[0] - 37, SH_C[1] + 12)
def pauldron():
    cx, cy = SH_C
    dome = dome_path(cx, cy)
    s = '<defs><clipPath id="stdome"><path d="%s"/></clipPath></defs>' % dome
    # a lower lame peeking out under the dome
    lame = "M %d %d Q %d %d %d %d L %d %d Q %d %d %d %d Z" % (cx - 42, cy + 6, cx - 6, cy + 26, cx + 30, cy + 8, cx + 28, cy + 20, cx - 6, cy + 36, cx - 38, cy + 20)
    s += P(lame, IRON_DK, 4.5)
    s += LN("M %d %d Q %d %d %d %d" % (cx - 38, cy + 24, cx - 6, cy + 38, cx + 26, cy + 22), RUST, 3, 0.85)
    for x in (cx - 30, cx - 6, cx + 18): s += rivet(x, cy + 24 - abs(x - cx + 6) * 0.2, 2.6)
    s += P(dome, IRON, 5)
    inner = P("M %d %d Q %d %d %d %d L %d %d Z" % (cx - 40, cy + 12, cx - 36, cy - 20, cx - 6, cy - 24, cx - 20, cy + 16), IRON_LT, 0, ' opacity=".45"')
    inner += EL(cx + 10, cy - 8, 9, 6, IRON_DK, 0, 20) + LN("M %d %d Q %d %d %d %d" % (cx + 3, cy - 12, cx + 10, cy - 16, cx + 18, cy - 10), IRON_LT, 1.8)
    # big rust patches eating the dome, and streaks running down from the rivets
    inner += P("M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (
        cx - 42, cy - 2, cx - 34, cy - 10, cx - 24, cy - 4, cx - 18, cy + 4, cx - 22, cy + 12, cx - 30, cy + 16, cx - 42, cy + 12, cx - 46, cy + 4, cx - 42, cy - 2), RUST, 0, ' opacity=".9"')
    inner += LN("M %d %d Q %d %d %d %d" % (cx - 38, cy - 2, cx - 32, cy - 6, cx - 25, cy - 2), RUST_LT, 2.2)
    inner += P("M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (
        cx + 16, cy - 2, cx + 26, cy - 8, cx + 34, cy, cx + 30, cy + 10, cx + 20, cy + 10, cx + 12, cy + 6, cx + 16, cy - 2), RUST, 0, ' opacity=".9"')
    inner += LN("M %d %d Q %d %d %d %d" % (cx + 18, cy - 2, cx + 24, cy - 6, cx + 30, cy - 2), RUST_LT, 1.8)
    for x, L in ((cx - 24, 22), (cx + 2, 16), (cx + 20, 20)): inner += rust_streak(x, cy - 14, L, 3.4)
    # the riot-light catching the top of the dome
    inner += LN("M %d %d Q %d %d %d %d Q %d %d %d %d" % (cx - 36, cy + 2, cx - 34, cy - 18, cx - 4, cy - 20, cx + 22, cy - 20, cx + 28, cy - 4), LANTERN, 3, 0.9)
    s += '<g clip-path="url(#stdome)">%s</g>' % inner + P(dome, "none", 5)
    rim = "M %d %d Q %d %d %d %d" % (cx - 38, cy + 8, cx - 6, cy + 22, cx + 30, cy + 6)
    s += LN(rim, INK, 9) + LN(rim, RUST, 5) + LN("M %d %d Q %d %d %d %d" % (cx - 34, cy + 7, cx - 6, cy + 19, cx + 26, cy + 5), RUST_LT, 1.6)
    for x in (cx - 30, cx - 18, cx - 6, cx + 6, cx + 18): s += rivet(x, cy + 13 + (2 if abs(x - cx + 6) < 14 else 0) - abs(x - cx) * 0.05, 2.4)
    for x, y in ((cx - 28, cy - 12), (cx - 10, cy - 19), (cx + 12, cy - 18)): s += rivet(x, y, 2.6)
    # a small brass hasp and padlock, off to the outer side so the dome reads first
    hx, hy = cx - 24, cy - 2
    s += RC(hx - 5, hy - 4, 10, 11, "#b8902e", 2, 2.2) + RC(hx - 3, hy - 2, 6, 2, "#f2d272", 1, 0)
    s += padlock(hx, hy + 1, 0.4, body=SW_GOLD, hi="#f6e2a0")
    # the iron eye on the outer edge the chain hangs from
    ex, ey = SH_C[0] - 37, SH_C[1] + 12
    s += CI(ex, ey, 4.5, IRON_LT, 2.6) + CI(ex, ey, 1.8, IRON_DK, 0)
    s = '<g transform="translate(%.2f %.2f) scale(%.3f) translate(%.2f %.2f)">%s</g>' % (cx, cy - 24 - SH_LIFT, SH_SCALE, -cx, -(cy - 24), s)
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
    """three studs down each outer edge: two loops of chain hang between them"""
    pts = qpts(*side, n=20)
    return [pts[i] for i in (3, 9, 15)]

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
        s += LN(d, INK, 6.5) + LN(d, SW_BLUE, 4.2) + LN("M " + " L ".join("%.1f %.1f" % (x + sg * 15, y) for x, y in pts[2:]), WOOL_LT, 2)
    # patches, stencilled S marks
    s += RC(36, 158, 14, 12, SW_BLUE, 2, 2.4) + LN("M 38 160 L 48 168 M 48 160 L 38 168", "#6a8acb", 1.2)
    s += RC(208, 172, 13, 13, WOOL_LT, 2, 2.4) + LN("M 210 175 L 219 175 M 210 182 L 219 182", WOOL_DK, 1.2)
    s += stencil_s(47, 186, 0.7) + stencil_s(212, 150, 0.7)
    # dark iron studs the chain loops hang between
    for side in DRAPE_EDGE:
        for x, y in drape_rivets(side): s += stud(x, y)
    # the eyes at the drape tips the balls hang from
    for x, y in CAPE_BALL_HANG: s += CI(x, y, 3.5, IRON_LT, 2.2)
    return s

CAPE_BALL_HANG = [(34, 202), (222, 202)]
CAPE_SWING = 20
def swag(p0, p1, sag, k):
    """the control point of a loop of chain hanging between two studs: well below the line between them,
    a little outward, its low point swaying sideways"""
    mx = (p0[0] + p1[0]) / 2.0
    return (mx - 28 + SWING[k] * 7, max(p0[1], p1[1]) + sag)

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
            c = swag(a, b, 12, k)
            if right: a, b, c = [(256 - x, y) for x, y in (a, b, c)]
            s += chain_curve(a, c, b, 10, 4.6, 2.4)[0]
    for x, y in CAPE_BALL_HANG:
        s += rot(x, y, -CAPE_SWING * SWING[k], cape_ball_body()[0])
    # the studs go back on top of the loops
    for side in DRAPE_EDGE:
        for x, y in drape_rivets(side): s += stud(x, y)
    # no cel shading here: on thin links running down-left its rim light washes the whole chain pale
    return s

def cape_spots():
    end = cape_ball_body()[1] - 6
    out = []
    for x, y in CAPE_BALL_HANG:
        pts = [bc(*swung(x, y, a, 0, end)) for a in (-CAPE_SWING, CAPE_SWING)]
        out.append(box(pts[0], pts[1], 10))
    return out

# ---------------------------------------------------------------- weapon: the ball and chain (right paw)
# a short handle tipped a little outward in the paw; the chain swings the ball through an arc above the paw
# and the shoulder, about vertical in the world (the paw itself is turned 14 degrees)
FL_TILT = 44                    # the handle's tilt in the paw: held out to the side, so the arc sits over the shoulder, clear of the face
FL_EYE = (0, -36)               # the iron eye at the handle's top, in the handle's own space
FL_ANG = (-4, 11, 26)           # world swing of the chain about vertical: left-high, top, right-high (frames 1, 2, 3); further left would cover the face
FL_R, FL_D = 13, 76             # the ball's radius and its centre's distance from the eye

def paw_to_body(x, y, extra=0):
    """a point in the handle's space -> body space (the handle tilt, then RIGHT_HAND)"""
    a = math.radians(extra)
    x, y = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
    t = math.radians(14)
    return 166 + x * math.cos(t) - y * math.sin(t), 200 + x * math.sin(t) + y * math.cos(t)

FL_PIVOT = paw_to_body(FL_EYE[0], FL_EYE[1] - 2, FL_TILT)

def flail():
    s = ""
    # the leather wrist loop
    loop = "M -4 10 Q -17 20 -4 27 Q 9 28 5 10"
    s += LN(loop, INK, 7.5) + LN(loop, "#7a4a2a", 4)
    # a short iron-banded wooden grip
    s += RC(-6, -32, 12, 44, WOOD, 4, 4) + LN("M -2 -28 L -2 8", "#a87444", 2)
    s += LN("M 2 -20 L 3 -12", WOOD_DK, 1.6)
    for y, hh in ((-34, 9), (6, 8)): s += RC(-8, y, 16, hh, IRON, 2.5, 3) + rivet(0, y + hh / 2.0, 1.8)
    s += LN("M -6 -33 L 6 -33", LANTERN, 1.4, 0.9)
    s += CI(FL_EYE[0], FL_EYE[1] - 2, 5, IRON_LT, 3) + CI(FL_EYE[0], FL_EYE[1] - 2, 2, IRON_DK, 0)
    return RHAND(rot(0, 0, FL_TILT, s))

def flail_ball_pos(ang):
    a = math.radians(ang)
    return FL_PIVOT[0] + math.sin(a) * FL_D, FL_PIVOT[1] - math.cos(a) * FL_D

def flail_ball(k):
    """the chain, distinct links sagging in a curve, and the rusty spiked ball at one point of the swing"""
    ang = FL_ANG[(0, 1, 2, 1)[k]]
    a = math.radians(ang)
    px, py = FL_PIVOT
    bx, by = flail_ball_pos(ang)
    ex, ey = px + math.sin(a) * (FL_D - FL_R * 0.8), py - math.cos(a) * (FL_D - FL_R * 0.8)
    # the middle sags below the line from the eye to the ball (to the right when it stands straight up)
    nx, ny = (-math.cos(a), -math.sin(a)) if ang < 0 else (math.cos(a), math.sin(a))
    bow = 4 + 9 * abs(math.sin(a))
    c = ((px + ex) / 2.0 + nx * bow, (py + ey) / 2.0 + ny * bow)
    s = chain_curve((px, py), c, (ex, ey), 11, 4.8, 2.4)[0]
    s += spiked_ball(bx, by, FL_R)
    # no cel shading: its rim light washes thin links pale
    return s

def flail_spots():
    out = []
    for a in (FL_ANG[0], FL_ANG[2]):
        p = bc(*flail_ball_pos(a))
        out.append([p[0] - 22, p[1] - 22, p[0] + 22, p[1] + 22])
    return out

# ---------------------------------------------------------------- aura: the jailbreak (custom sprites)
def key_sprite():
    """a brass jail key: warm, so it shows against grey iron and the dark night alike"""
    k = ""
    KEY = SW_GOLD
    k += P("M 7 2 L 7 8 L 10 8 L 10 5.5 L 12 5.5 L 12 9.5 L 14.5 9.5 L 14.5 2 Z", KEY, 2.4)
    k += P("M -2 -2.6 L 14.5 -2.6 L 14.5 2.6 L -2 2.6 Z", KEY, 2.4)
    k += '<path d="%s" transform="translate(-8 0)" fill="%s" fill-rule="evenodd" stroke="%s" stroke-width="2.4"/>' % (ring_path(7.5, 7.5, 3.6), KEY, INK)
    # the shaded underside in rusty brass, a bright edge on top
    k += LN("M 0 1.4 L 13.5 1.4", RUST_LT, 1.6) + LN("M -13.2 2 Q -12 6.2 -8 6.4 Q -4 6.2 -2.8 2", RUST_LT, 1.6)
    k += LN("M -12 -3 Q -11 -6 -7 -6", "#fff6d8", 1.3) + LN("M 0 -1.2 L 11 -1.2", "#fff6d8", 0.9, 0.8)
    return sprite(rot(0, 0, -28, k), 32)

def poster_sprite():
    p = ""
    p += P("M -10 -13 L 10 -13 L 10 7 L 6 13 L -10 13 Z", PARCH, 2)
    p += P("M 10 7 L 5 8 L 6 13 Z", "#c9b27a", 1.4)
    p += RC(-9, -12, 18, 8, RED, 1, 0)
    p += LN("M -7 -8 L -5 -8 M -3.4 -8 L -1 -8 M 0.6 -8 L 2.6 -8 M 4.2 -8 L 7 -8", PARCH, 1.7)
    p += EL(0, 4, 3.4, 2.9, INK, 0) + "".join(CI(x, y, 1.3, INK, 0) for x, y in ((-3.6, -0.6), (-1.2, -2.2), (1.2, -2.2), (3.6, -0.6)))
    p += LN("M -6 10 L 3 10", "#b49a63", 1)
    return sprite(rot(0, 0, 8, p), 32)

ART = "fx_stocks_jailbreak"
LANTERN_GLOW = [-100, 250, 440, 300]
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
             {"kind": "scroll", "sprite": "a_shine", "mask": K("stocks_chest", "tag"), "scale": 44, "vx": 40, "vy": 0, "color": [1, 0.95, 0.8], "blend": "ADD", "alpha": 0.55},
         ]},
        {"id": "set_stocks_cape", "slot": "back", "kind": "back", "art": "stocks_cape", "name": "Ironknuckle's Chain-Hem Drape", "rarity": 4,
         "icon": "INV_Misc_Cape_04", "boss": "Bruegal Ironknuckle", "word": "cape",
         "svg": cape(), "layers": {"chains%d" % (k + 1): cape_chains(k) for k in range(3)},
         "anim": [
             {"kind": "flip", "keys": [K("stocks_cape", "chains%d" % i) for i in (2, 3, 2, 1)], "fps": 5},   # a frame behind the pauldrons' swing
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
         "icon": "INV_Misc_Key_14", "boss": "Bazil Thredd", "word": "aura", "glow": (1.0, 0.5, 0.2),
         "fx": {"layer": "back", "anim": "flicker"},
         "layers": {"key": key_sprite(), "poster": poster_sprite()},
         "anim": [
             # a dropped lantern's fire-orange light, low and off to one side (rect is x, y, w, h)
             {"kind": "pulse", "sprite": "a_glow", "rect": LANTERN_GLOW, "color": [1, 0.55, 0.22], "a": [0.55, 1.0], "speed": 4, "flicker": True,
              "blend": "ADD", "at": "behind"},
             # keys flung up from the floor on both sides, arcing out against the dark
             {"kind": "particles", "sprite": "k_%s_key" % ART, "n": 2, "box": [30, 400, 130, 450], "vx": [-70, -25], "vy": [-120, -70], "life": [1.0, 1.6],
              "size": [54, 68], "spin": [-5, 5], "at": "front"},
             {"kind": "particles", "sprite": "k_%s_key" % ART, "n": 2, "box": [382, 400, 482, 450], "vx": [25, 70], "vy": [-120, -70], "life": [1.0, 1.6],
              "size": [54, 68], "spin": [-5, 5], "at": "front"},
             # wanted posters fluttering down two side lanes, clear of the helm
             {"kind": "particles", "sprite": "k_%s_poster" % ART, "n": 2, "box": [10, 0, 100, 40], "vx": [-8, 4], "vy": [30, 50], "life": [3.0, 4.2],
              "size": [40, 52], "spin": [-2, 2], "sway": 24, "at": "front"},
             {"kind": "particles", "sprite": "k_%s_poster" % ART, "n": 2, "box": [412, 0, 502, 40], "vx": [-4, 8], "vy": [30, 50], "life": [3.0, 4.2],
              "size": [40, 52], "spin": [-2, 2], "sway": 24, "at": "front"},
             {"kind": "glint", "sprite": "a_spark", "n": 3, "spots": [[60, 420, 452, 470]], "size": [14, 22], "gap": [0.4, 1.2],
              "color": SPARKC, "blend": "ADD", "at": "front"},
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
