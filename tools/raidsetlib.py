"""Shared drawing helpers for the Burning Crusade raid sets (2.0): tools/sets/karazhan.py and the seven after it.

The raid sets are ordinary cosmetic sets (tools/setlib.py, tools/sets/README.md) with "advRaid" instead of a
zone: the whole set is given once to each cat on its first clear of that raid in Adventure (CosmeticSets.lua
TCF:GrantRaidSet). This file only holds what their drawings share (soft glows, gradients, flames, little
fliers for the "orbit" layer, canvas maths), so each set file stays about its own look. It lives outside
tools/sets/ on purpose: every tools/sets/*.py is one set (tools/tests/test_art_sets.py counts them).

Coordinates: drawings are in body space (the 256 square of tools/vector_items.py, y from -16 to 240 once
svg() drops everything 16 down), animation layers in the 512 canvas of CatVector.lua: cv(x, y) converts.
On the cat: ears (72, 16) and (184, 16), eyes (104, 82) and (152, 82), nose (128, 94), head sides x 60..196,
chin y 124, shoulders (74, 120) and (182, 120), paws y 168..198, feet y 214.
"""
import math, random
from setlib import P, LN, CI, EL, RC, GEM, INK, mirror


def cv(x, y):
    """body space -> the 512 canvas (CatAnim boxes, orbit centres)"""
    return [round(2 * x), round(2 * (y + 16))]


def cbox(x0, y0, x1, y1):
    a, b = cv(x0, y0), cv(x1, y1)
    return [a[0], a[1], b[0], b[1]]


class Ids:
    """unique SVG ids per set (several drawings end up in one Chromium page)"""
    def __init__(self, prefix):
        self.prefix, self.n = prefix, 0

    def __call__(self, p="u"):
        self.n += 1
        return "%s%s%d" % (self.prefix, p, self.n)


def blur(ids, s, sd=5, op=1.0):
    """a soft glow: s blurred by sd; the filter region is the whole canvas so it never shows as a box"""
    fid = ids("bl")
    return ('<defs><filter id="%s" filterUnits="userSpaceOnUse" x="-400" y="-400" width="1100" height="1100">'
            '<feGaussianBlur stdDeviation="%s"/></filter></defs><g filter="url(#%s)" opacity="%s">%s</g>' % (fid, sd, fid, op, s))


def halo(ids, d, col, w=8, sd=4, op=0.8):
    """a coloured glow round a shape (draw it behind the shape)"""
    return blur(ids, '<path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round" opacity="%s"/>' % (d, col, col, w, op), sd)


def lgrad(gid, stops, x1=0, y1=0, x2=0, y2=1):
    st = "".join('<stop offset="%s" stop-color="%s"%s/>' % (o, c[0] if isinstance(c, tuple) else c,
                 (' stop-opacity="%s"' % c[1]) if isinstance(c, tuple) else "") for o, c in stops)
    return '<defs><linearGradient id="%s" x1="%s" y1="%s" x2="%s" y2="%s">%s</linearGradient></defs>' % (gid, x1, y1, x2, y2, st)


def rgrad(gid, stops, cx=0.5, cy=0.5, r=0.5):
    st = "".join('<stop offset="%s" stop-color="%s" stop-opacity="%s"/>' % (o, c, a) for o, c, a in stops)
    return '<defs><radialGradient id="%s" cx="%s" cy="%s" r="%s">%s</radialGradient></defs>' % (gid, cx, cy, r, st)


def url(gid): return "url(#%s)" % gid


def clip(ids, d, inner):
    cid = ids("cl")
    return '<defs><clipPath id="%s"><path d="%s"/></clipPath></defs><g clip-path="url(#%s)">%s</g>' % (cid, d, cid, inner)


def pts_d(pts, close=False):
    return "M " + " L ".join("%.1f %.1f" % p for p in pts) + (" Z" if close else "")


def rot(p, c, a):
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    return (c[0] + (p[0] - c[0]) * ca - (p[1] - c[1]) * sa, c[1] + (p[0] - c[0]) * sa + (p[1] - c[1]) * ca)


def qb(p0, p1, p2, t):
    u = 1 - t
    return (u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0], u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1])


def frames(n, fn, seed=2000, name="fl"):
    """n flipbook frames: fn(rnd, k) draws frame k with its own random flicker"""
    return {"%s%d" % (name, k + 1): fn(random.Random(seed + k), k) for k in range(n)}


def at(body, x, y, sc=1.0, r=0, flip=False):
    """body drawn round (0, 0), moved to (x, y), scaled and turned"""
    return '<g transform="translate(%.2f %.2f) rotate(%.1f) scale(%.3f %.3f)">%s</g>' % (x, y, r, -sc if flip else sc, sc, body)


def flame(x, y, h, w, lean=0.0, ink=3.0, cols=("#ff4a14", "#ff8c1e", "#ffc83a", "#fff6cf")):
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


FEL = ("#1f7a12", "#3fcf1c", "#9dff4a", "#eaffc8")       # Archimonde's and Illidan's green fire
ARC = ("#6a2bd6", "#9b5bff", "#d2b4ff", "#f6eeff")       # arcane violet
SUN = ("#ff6a10", "#ffa424", "#ffd84a", "#fffbe0")       # phoenix and sun gold
HOLY = ("#f0a820", "#ffd85a", "#fff2b0", "#ffffff")      # the Sunwell's light


def star4(x, y, r, fill, ink=2.0, thin=0.28):
    """a four-point sparkle"""
    t = r * thin
    d = ("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z"
         % (x, y - r, x + t, y - t, x + r, y, x + t, y + t, x, y + r, x - t, y + t, x - r, y, x - t, y - t, x, y - r))
    return P(d, fill, ink)


def gem_cut(x, y, rx, ry, col, light, ink=3.0):
    """a faceted oval gem with a shine"""
    s = EL(x, y, rx, ry, col, ink)
    s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - rx * 0.6, y - ry * 0.1, x, y - ry * 0.75, x + rx * 0.2, y - ry * 0.05), light, 0)
    s += '<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="#ffffff" opacity=".85"/>' % (x - rx * 0.35, y - ry * 0.4, rx * 0.22, ry * 0.18)
    return s


def chain(ids, p0, p1, n, col="#5a5f6a", hi="#9aa0aa", w=5.0, ink=2.2):
    """a chain of n links from p0 to p1, links turning flat and edge-on in turn"""
    s = ""
    ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / n
    for i in range(n):
        t = (i + 0.5) / n
        x, y = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
        if i % 2 == 0:
            s += EL(x, y, L * 0.62, w * 0.9, "none", ink + 2.6, rot=ang)
            s += '<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="none" stroke="%s" stroke-width="%.1f" transform="rotate(%.1f %.1f %.1f)"/>' % (
                x, y, L * 0.62, w * 0.9, col, ink + 0.6, ang, x, y)
            s += '<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="none" stroke="%s" stroke-width="1" opacity=".8" transform="rotate(%.1f %.1f %.1f)"/>' % (
                x, y - 0.8, L * 0.5, w * 0.6, hi, ang, x, y)
        else:
            dx, dy = math.cos(math.radians(ang)) * L * 0.6, math.sin(math.radians(ang)) * L * 0.6
            s += LN("M %.1f %.1f L %.1f %.1f" % (x - dx, y - dy, x + dx, y + dy), INK, ink + 4.2)
            s += LN("M %.1f %.1f L %.1f %.1f" % (x - dx, y - dy, x + dx, y + dy), col, ink + 1.2)
            s += LN("M %.1f %.1f L %.1f %.1f" % (x - dx * 0.7, y - dy * 0.7 - 0.8, x + dx * 0.7, y + dy * 0.7 - 0.8), hi, 1, .8)
    return s


def orbit_pose(center, radius, th, dip=0.0, depth=(0.7, 1.0), dim=0.6):
    """where an orbit layer's flier is at angle th (degrees): body-space x, y, its size factor, near side,
    flying left, brightness (the same maths as CatAnim.lua's orbit), for still poses drawn into a piece"""
    sn, cs = math.sin(math.radians(th)), math.cos(math.radians(th))
    cx = center[0] + radius[0] * cs
    cy = center[1] + radius[1] * sn + (dip * sn * sn if sn > 0 else 0)
    k = 0.5 + 0.5 * sn
    return cx / 2.0, cy / 2.0 - 16, depth[0] + (depth[1] - depth[0]) * k, sn >= 0, sn > 0, dim + (1 - dim) * k


def ground_ring(ids, cy, rx, ry, col, w=4, op=0.9, sd=1.6):
    """a glowing ellipse on the ground round the cat's feet"""
    e = '<ellipse cx="128" cy="%.1f" rx="%.1f" ry="%.1f" fill="none" stroke="%s" stroke-width="%s" opacity="%s"/>' % (cy, rx, ry, col, w, op)
    return blur(ids, e, sd) + e.replace('stroke-width="%s"' % w, 'stroke-width="%s"' % max(1, w * 0.35))
