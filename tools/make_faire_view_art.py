"""Faire view art (UI_Faire.lua): the featured banner's two backdrops and the pity meter's frame. Polished
cartoon style with the dark ink outline of the other Faire art (tools/make_faire_bounty_art.py).

  Art/faire/banner_goldshire.tga  512x128  the Faire at dusk outside Goldshire: Elwynn's green hills and pines,
                                           the striped big top, Sayge's wagon, bunting and lanterns
  Art/faire/banner_mulgore.tga    512x128  the Faire at sunset in Mulgore: golden plains, the mesas with
                                           Thunder Bluff's totems, the same tents, bunting and lanterns
  Art/faire/meter.tga             256x32   Sayge's Promise meter: a brass rim around a clear bar (the fill is
                                           a StatusBar under it), with a tiny star cap at each end

The banner alternates every fortnight (UI_Faire.lua), like the real Faire moved between Goldshire and Mulgore.
The left and right ends are kept quiet (sky and grass) because the featured prizes' names sit over them.

usage: python3 tools/make_faire_view_art.py [work_dir] [preview.png]
"""
import math, os, random, subprocess, sys, tempfile
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_art import write_tga

INK = "#2e1d26"
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "Art", "faire")
PURPLE, PURPLE2, PURPLE3 = "#7d3fc0", "#58248f", "#a876e6"
GOLD, GOLD2, GOLD3 = "#ffcf4a", "#c98a1c", "#fff1a8"
TEAL = "#3fb8a8"
BRASS, BRASS2, BRASS3 = "#d9a441", "#9a6a1e", "#f6d98a"


def P(d, fill, w=2.4, extra=""):
    return '<path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round" stroke-linecap="round" %s/>' % (d, fill, INK, w, extra)


def CI(x, y, r, fill, w=2, extra=""):
    return '<circle cx="%s" cy="%s" r="%s" fill="%s" stroke="%s" stroke-width="%s" %s/>' % (x, y, r, fill, INK, w, extra)


def line(x1, y1, x2, y2, col, w):
    return '<path d="M %s %s L %s %s" stroke="%s" stroke-width="%s" stroke-linecap="round" fill="none"/>' % (x1, y1, x2, y2, col, w)


def grad(gid, stops, x2="0", y2="1"):
    s = "".join('<stop offset="%s" stop-color="%s"/>' % (o, c) for o, c in stops)
    return '<linearGradient id="%s" x1="0" y1="0" x2="%s" y2="%s">%s</linearGradient>' % (gid, x2, y2, s)


def rgrad(gid, stops):
    s = "".join('<stop offset="%s" stop-color="%s" stop-opacity="%s"/>' % (o, c, a) for o, c, a in stops)
    return '<radialGradient id="%s">%s</radialGradient>' % (gid, s)


def star(n, r1, r2, cx, cy, rot=-90):
    pts = []
    for k in range(n * 2):
        a = math.radians(rot + k * 180 / n)
        r = r1 if k % 2 == 0 else r2
        pts.append("%.1f %.1f" % (cx + math.cos(a) * r, cy + math.sin(a) * r))
    return "M " + " L ".join(pts) + " Z"


# ---------------------------------------------------------------- shared pieces
def tent(cx, base, w, h, c1, c2, flag=GOLD, stripes=6):
    """a striped Faire tent: a cone roof over a short wall, a pennant on top"""
    half = w / 2
    top = base - h
    wall = base - h * 0.38
    s = ""
    # the wall, in stripes
    sw = w / stripes
    for k in range(stripes):
        x0 = cx - half + k * sw
        s += '<path d="M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" fill="%s"/>' % (
            x0, wall, x0 + sw, wall, x0 + sw, base, x0, base, c1 if k % 2 == 0 else c2)
    s += '<path d="M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" fill="none" stroke="%s" stroke-width="2.4" stroke-linejoin="round"/>' % (
        cx - half, wall, cx + half, wall, cx + half, base, cx - half, base, INK)
    # the door: a dark slit with the flaps tied back
    s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (cx - w * 0.09, base, cx, wall + 2, cx + w * 0.09, base), "#2a1630", 1.8)
    # scalloped roof edge
    sc = ""
    n = stripes + 2
    for k in range(n):
        xa = cx - half - 3 + k * (w + 6) / n
        xb = xa + (w + 6) / n
        sc += "Q %.1f %.1f %.1f %.1f " % ((xa + xb) / 2, wall + 7, xb, wall + 1)
    s += '<path d="M %.1f %.1f %s Z" fill="%s" stroke="%s" stroke-width="2" stroke-linejoin="round"/>' % (
        cx - half - 3, wall + 1, sc, c2, INK)
    # the roof: stripes that meet at the top
    rs = stripes + 2
    for k in range(rs):
        xa = cx - half - 3 + k * (w + 6) / rs
        xb = xa + (w + 6) / rs
        s += '<path d="M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" fill="%s"/>' % (cx, top, xa, wall + 1, xb, wall + 1, c2 if k % 2 == 0 else c1)
    s += '<path d="M %.1f %.1f L %.1f %.1f L %.1f %.1f" fill="none" stroke="%s" stroke-width="2.4" stroke-linejoin="round"/>' % (
        cx - half - 3, wall + 1, cx, top, cx + half + 3, wall + 1, INK)
    # pole and pennant
    s += line(cx, top, cx, top - 11, INK, 2)
    s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (cx, top - 11, cx + 11, top - 8, cx, top - 5), flag, 1.6)
    s += '<circle cx="%.1f" cy="%.1f" r="1.6" fill="%s"/>' % (cx, top - 12, GOLD3)
    # a soft shine on the roof
    s += '<path d="M %.1f %.1f L %.1f %.1f" stroke="#ffffff" stroke-opacity="0.35" stroke-width="3" stroke-linecap="round"/>' % (
        cx - 3, top + 6, cx - w * 0.22, wall - 3)
    return s


def bunting(x1, y1, x2, y2, sag, n, seed):
    """a rope of little triangle flags between two posts"""
    rnd = random.Random(seed)
    cols = [PURPLE3, GOLD, TEAL, "#e2546a"]
    s = '<path d="M %s %s Q %s %s %s %s" stroke="%s" stroke-width="1.6" fill="none"/>' % (x1, y1, (x1 + x2) / 2, (y1 + y2) / 2 + sag * 2, x2, y2, INK)
    for k in range(1, n):
        t = k / n
        x = (1 - t) ** 2 * x1 + 2 * (1 - t) * t * (x1 + x2) / 2 + t * t * x2
        y = (1 - t) ** 2 * y1 + 2 * (1 - t) * t * ((y1 + y2) / 2 + sag * 2) + t * t * y2
        c = cols[(k + seed) % len(cols)]
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - 4, y, x + 4, y, x, y + 9 + rnd.random() * 2), c, 1.2)
    return s


def lantern(x, y, r=3.2):
    s = '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="url(#lg)"/>' % (x, y, r * 4.2)
    s += CI(x, y, r, "#ffe08a", 1.4)
    s += '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#ffffff" opacity="0.8"/>' % (x - r * 0.3, y - r * 0.3, r * 0.35)
    return s


def wagon(x, base):
    """Sayge's little fortune wagon: a round-topped caravan with a crescent moon on its side"""
    s = P("M %.1f %.1f L %.1f %.1f L %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f Z" % (
        x, base - 8, x + 44, base - 8, x + 44, base - 26, x + 40, base - 44, x + 4, base - 44, x, base - 26), "url(#wg)", 2.4)
    s += P("M %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f" % (x - 2, base - 27, x + 4, base - 47, x + 40, base - 47, x + 46, base - 27), "none", 2.6)
    s += '<path d="M %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f" stroke="%s" stroke-width="3" fill="none"/>' % (
        x - 2, base - 27, x + 4, base - 47, x + 40, base - 47, x + 46, base - 27, GOLD)
    s += CI(x + 22, base - 26, 8, "#2a1640", 1.8)
    s += P("M %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f Z" % (
        x + 24, base - 32, x + 18, base - 30, x + 18, base - 21, x + 24, base - 20, x + 15, base - 18, x + 13, base - 33, x + 24, base - 32), GOLD3, 1)
    s += P(star(5, 2.4, 1, x + 27, base - 27), GOLD3, 0.8)
    for wx in (x + 10, x + 34):
        s += CI(wx, base - 6, 6.5, "#8a5a36", 2.2) + CI(wx, base - 6, 2, GOLD2, 1.2)
        for k in range(4):
            a = math.radians(k * 45)
            s += line(wx - math.cos(a) * 5, base - 6 - math.sin(a) * 5, wx + math.cos(a) * 5, base - 6 + math.sin(a) * 5, INK, 0.9)
    return s


def stars_sky(seed, n, ymax):
    rnd = random.Random(seed)
    s = ""
    for _ in range(n):
        x, y = rnd.uniform(4, 508), rnd.uniform(4, ymax)
        r = rnd.uniform(0.6, 1.5)
        s += '<circle cx="%.1f" cy="%.1f" r="%.2f" fill="#fff6d0" opacity="%.2f"/>' % (x, y, r, rnd.uniform(0.45, 0.95))
    for _ in range(4):
        x, y = rnd.uniform(40, 470), rnd.uniform(6, ymax * 0.7)
        s += '<path d="%s" fill="#fff6d0" opacity="0.9"/>' % star(4, 3.2, 0.9, x, y)
    return s


# ---------------------------------------------------------------- Goldshire at dusk
def goldshire():
    d = "<defs>" + grad("sky", [(0, "#21143a"), (0.45, "#4a2a63"), (0.78, "#c4627a"), (1, "#f2a35a")])
    d += grad("h1", [(0, "#5c9a3e"), (1, "#3b6e2a")]) + grad("h2", [(0, "#4b8636"), (1, "#2c5620")])
    d += grad("h3", [(0, "#6aa848"), (1, "#40762c")]) + grad("wg", [(0, PURPLE3), (1, PURPLE2)])
    d += rgrad("lg", [(0, "#ffe7a0", 0.75), (0.5, "#ffc860", 0.25), (1, "#ffb000", 0)])
    d += rgrad("moon", [(0, "#fff8dc", 0.6), (1, "#fff8dc", 0)]) + "</defs>"
    s = d + '<rect x="0" y="0" width="512" height="128" fill="url(#sky)"/>'
    s += stars_sky(7, 60, 60)
    # the moon (the Darkmoon is a crescent)
    s += '<circle cx="86" cy="26" r="22" fill="url(#moon)"/>'
    s += P("M 92 13 C 80 14 76 36 92 40 C 82 44 70 36 70 26 C 70 16 82 9 92 13 Z", "#fff2c4", 1.8)
    # far hills with a line of pines
    s += P("M -4 86 C 40 70 90 74 140 80 C 200 66 260 70 300 78 C 350 68 420 66 516 78 L 516 130 L -4 130 Z", "url(#h2)", 2)
    rnd = random.Random(3)
    for k in range(26):
        x = 6 + k * 20 + rnd.uniform(-5, 5)
        if 150 < x < 380 and k % 2 == 0:
            continue
        h = rnd.uniform(14, 24)
        y = 80 + rnd.uniform(-3, 4)
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - h * 0.32, y, x, y - h, x + h * 0.32, y), "#244a1c", 1.4)
    # the near hill the Faire stands on
    s += P("M -4 100 C 60 88 140 90 220 94 C 300 86 400 88 516 96 L 516 130 L -4 130 Z", "url(#h1)", 2.4)
    # bunting and lantern posts across the middle
    for px in (150, 236, 330, 412):
        s += P("M %d 98 L %d 58 L %d 58 L %d 98 Z" % (px - 1.6, px - 1.6, px + 1.6, px + 1.6), "#6e4325", 1.4)
    s += bunting(150, 60, 236, 60, 5, 8, 1) + bunting(236, 60, 330, 60, 6, 9, 2) + bunting(330, 60, 412, 60, 5, 8, 3)
    for lx, ly in ((172, 70), (210, 71), (262, 71), (300, 72), (356, 71), (392, 70)):
        s += lantern(lx, ly)
    # the tents: a small one, the big top and one more
    s += tent(184, 104, 40, 40, PURPLE, GOLD, flag=TEAL, stripes=5)
    s += tent(282, 108, 82, 70, "#8a3fd0", GOLD, flag="#e2546a", stripes=8)
    s += tent(372, 104, 46, 44, TEAL, "#f4ead2", flag=GOLD, stripes=5)
    # Sayge's wagon by the big top
    s += wagon(318, 112)
    # the near grass edge, with a few flowers
    s += P("M -4 112 C 80 104 180 108 260 112 C 340 106 430 104 516 110 L 516 130 L -4 130 Z", "url(#h3)", 2.2)
    for k in range(18):
        x = 10 + k * 28 + rnd.uniform(-6, 6)
        y = 116 + rnd.uniform(-2, 6)
        s += '<circle cx="%.1f" cy="%.1f" r="1.8" fill="%s" stroke="%s" stroke-width="0.8"/>' % (x, y, ["#ffe27a", "#f6a0c0", "#ffffff"][k % 3], INK)
    return s


# ---------------------------------------------------------------- Mulgore at sunset
def mulgore():
    d = "<defs>" + grad("sky", [(0, "#2a1740"), (0.40, "#6a3a6e"), (0.72, "#e07a4e"), (1, "#ffd07a")])
    d += grad("m1", [(0, "#d8894a"), (1, "#9c5428")]) + grad("m2", [(0, "#b8703c"), (1, "#7a3e1c")])
    d += grad("pl", [(0, "#e6c46a"), (1, "#b88d36")]) + grad("pl2", [(0, "#f0d27e"), (1, "#c79c40")])
    d += grad("wg", [(0, PURPLE3), (1, PURPLE2)])
    d += rgrad("lg", [(0, "#ffe7a0", 0.75), (0.5, "#ffc860", 0.25), (1, "#ffb000", 0)])
    d += rgrad("sun", [(0, "#fff2b0", 0.95), (0.6, "#ffcf6a", 0.45), (1, "#ff9a40", 0)]) + "</defs>"
    s = d + '<rect x="0" y="0" width="512" height="128" fill="url(#sky)"/>'
    s += stars_sky(11, 34, 40)
    # the setting sun behind the mesas
    s += '<circle cx="250" cy="78" r="44" fill="url(#sun)"/>'
    s += CI(250, 78, 16, "#ffe9a0", 1.6)
    # the mesas: flat tops, striped cliffs; Thunder Bluff's totems on the tall one
    s += P("M 40 92 L 52 56 L 112 54 L 126 92 Z", "url(#m2)", 2.4)
    s += P("M 360 92 L 372 46 L 446 44 L 462 92 Z", "url(#m1)", 2.4)
    for y in (64, 72, 80):
        s += line(52 + (y - 56) * 0.33, y, 112 + (92 - y) * -0.3 + 10, y, "#7a3e1c", 1.2)
        s += line(372 - (y - 46) * 0.0 + 2, y, 452, y, "#9c5428", 1.2)
    for tx in (384, 404, 426):
        s += P("M %d 44 L %d 26 L %d 26 L %d 44 Z" % (tx - 3, tx - 3, tx + 3, tx + 3), "#6e4325", 1.4)
        s += P("M %d 26 L %d 20 L %d 26 Z" % (tx - 6, tx, tx + 6), "#e2546a", 1.2)
        s += line(tx - 3, 32, tx + 3, 32, GOLD, 1.2) + line(tx - 3, 37, tx + 3, 37, TEAL, 1.2)
    # the plains
    s += P("M -4 90 C 80 84 180 86 260 90 C 340 84 430 84 516 88 L 516 130 L -4 130 Z", "url(#pl)", 2.4)
    # bunting and lanterns
    for px in (150, 236, 330, 412):
        s += P("M %d 98 L %d 58 L %d 58 L %d 98 Z" % (px - 1.6, px - 1.6, px + 1.6, px + 1.6), "#6e4325", 1.4)
    s += bunting(150, 60, 236, 60, 5, 8, 2) + bunting(236, 60, 330, 60, 6, 9, 3) + bunting(330, 60, 412, 60, 5, 8, 4)
    for lx, ly in ((172, 70), (210, 71), (262, 71), (300, 72), (356, 71), (392, 70)):
        s += lantern(lx, ly)
    # tents: Mulgore's colours lean warm
    s += tent(184, 104, 40, 40, "#c0392b", "#f4ead2", flag=GOLD, stripes=5)
    s += tent(282, 108, 82, 70, PURPLE, GOLD, flag=TEAL, stripes=8)
    s += tent(372, 104, 46, 44, PURPLE3, "#f4ead2", flag="#e2546a", stripes=5)
    s += wagon(318, 112)
    # golden grass in front
    s += P("M -4 112 C 80 106 180 108 260 112 C 340 106 430 106 516 110 L 516 130 L -4 130 Z", "url(#pl2)", 2.2)
    rnd = random.Random(5)
    for k in range(40):
        x = 4 + k * 13 + rnd.uniform(-4, 4)
        y = 118 + rnd.uniform(-2, 6)
        s += '<path d="M %.1f %.1f q 2 -7 %.1f -9" stroke="#a07a26" stroke-width="1.2" fill="none" stroke-linecap="round"/>' % (x, y, rnd.uniform(-3, 3))
    return s


# ---------------------------------------------------------------- the pity meter's frame
def meter():
    d = "<defs>" + grad("rim", [(0, BRASS3), (0.5, BRASS), (1, BRASS2)]) + "</defs>"
    s = d
    # the rim: a rounded brass band with a clear window (x 12..244, y 9..23) for the StatusBar under it
    s += ('<path d="M 14 3 L 242 3 A 13 13 0 0 1 242 29 L 14 29 A 13 13 0 0 1 14 3 Z '
          'M 16 9 L 240 9 A 7 7 0 0 1 240 23 L 16 23 A 7 7 0 0 1 16 9 Z" fill="url(#rim)" fill-rule="evenodd" stroke="%s" stroke-width="2.2"/>' % INK)
    s += '<path d="M 18 6 L 236 6" stroke="#ffffff" stroke-opacity="0.45" stroke-width="1.6" stroke-linecap="round"/>'
    for x in (64, 120, 176):
        s += '<circle cx="%d" cy="26" r="1.2" fill="%s"/>' % (x, BRASS2)
    s += P(star(5, 7, 3, 9, 16), GOLD, 1.4) + P(star(5, 7, 3, 247, 16), GOLD, 1.4)
    return s


ITEMS = [("banner_goldshire", goldshire, 512, 128), ("banner_mulgore", mulgore, 512, 128), ("meter", meter, 256, 32)]


def render(work, name, body, w, h):
    open(os.path.join(work, name + ".svg"), "w").write(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d">%s</svg>' % (w, h, body))
    env = dict(os.environ)
    env.setdefault("NODE_PATH", "/opt/node22/lib/node_modules")
    subprocess.check_call(["node", os.path.join(HERE, "render_svg.js"), work, str(w), str(h)], env=env)


def main():
    work = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
    preview = sys.argv[2] if len(sys.argv) > 2 else None
    os.makedirs(OUT, exist_ok=True)
    out = {}
    for name, fn, w, h in ITEMS:
        d = os.path.join(work, name)
        os.makedirs(d, exist_ok=True)
        render(d, name, fn(), w, h)
        im = Image.open(os.path.join(d, name + ".png")).convert("RGBA")
        write_tga(im, os.path.join(OUT, name + ".tga"))
        out[name] = im
    if preview:
        sheet = Image.new("RGBA", (1060, 600), (30, 22, 40, 255))
        sheet.alpha_composite(out["banner_goldshire"].resize((1024, 256)), (18, 10))
        sheet.alpha_composite(out["banner_mulgore"].resize((1024, 256)), (18, 276))
        sheet.alpha_composite(out["meter"], (18, 550))
        sheet.save(preview)


if __name__ == "__main__":
    main()
