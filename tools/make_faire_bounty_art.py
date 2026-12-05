"""Faire Bounties art (FaireBounties.lua, UI_FaireBounties.lua): the quest page's Faire strip. Polished
cartoon style with the dark ink outline of the other Faire and Guild art (tools/make_guild_art.py).

  Art/faire/purse.tga        64x64   Silas's Purse: a purple velvet coin purse, gold drawstring, a ticket
  Art/faire/coffer.tga       64x64   Yebb Neblegear's Time-Lock Coffer: a brass-bound gnomish box, clock dial
  Art/faire/coffer_gold.tga  64x64   the same, Golden (gilded panels, a glowing dial)
  Art/faire/gauge.tga        64x64   a brass pressure gauge face (the needle is separate, so it can turn)
  Art/faire/needle.tga       64x64   the gauge needle, pointing up from the centre (Texture:SetRotation)
  Art/faire/punchcard.tga    256x64  the Faire Week punch card: a ticket with notched ends (holes on top in Lua)
  Art/faire/punch_hole.tga   32x32   an unpunched spot on the card
  Art/faire/punch_stamp.tga  32x32   a stamped spot: Silas's gold Darkmoon star
  Art/faire/deckbox.tga      64x64   a Darkmoon Deck Box: a purple card box with a gold tarot eye

usage: python3 tools/make_faire_bounty_art.py [work_dir] [preview.png]
"""
import math, os, subprocess, sys, tempfile
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_art import write_tga

INK = "#2e1d26"
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "Art", "faire")

PURPLE, PURPLE2, PURPLE3 = "#7d3fc0", "#58248f", "#a876e6"
GOLD, GOLD2, GOLD3 = "#ffcf4a", "#c98a1c", "#fff1a8"
BRASS, BRASS2, BRASS3 = "#d9a441", "#9a6a1e", "#f6d98a"


def P(d, fill, w=3, extra=""):
    return '<path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round" stroke-linecap="round" %s/>' % (d, fill, INK, w, extra)


def CI(x, y, r, fill, w=3, extra=""):
    return '<circle cx="%s" cy="%s" r="%s" fill="%s" stroke="%s" stroke-width="%s" %s/>' % (x, y, r, fill, INK, w, extra)


def line(x1, y1, x2, y2, col, w):
    return '<path d="M %s %s L %s %s" stroke="%s" stroke-width="%s" stroke-linecap="round" fill="none"/>' % (x1, y1, x2, y2, col, w)


def star(n, r1, r2, cx, cy, rot=-90):
    pts = []
    for k in range(n * 2):
        a = math.radians(rot + k * 180 / n)
        r = r1 if k % 2 == 0 else r2
        pts.append("%.1f %.1f" % (cx + math.cos(a) * r, cy + math.sin(a) * r))
    return "M " + " L ".join(pts) + " Z"


def grad(gid, stops, x2="0", y2="1"):
    s = "".join('<stop offset="%s" stop-color="%s"/>' % (o, c) for o, c in stops)
    return '<linearGradient id="%s" x1="0" y1="0" x2="%s" y2="%s">%s</linearGradient>' % (gid, x2, y2, s)


def rgrad(gid, stops):
    s = "".join('<stop offset="%s" stop-color="%s" stop-opacity="%s"/>' % (o, c, a) for o, c, a in stops)
    return '<radialGradient id="%s" cx="0.5" cy="0.5" r="0.5">%s</radialGradient>' % (gid, s)


def shine(x, y, rx=4, ry=2.2, rot=-30, a=0.75):
    return '<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="#ffffff" opacity="%s" transform="rotate(%s %s %s)"/>' % (x, y, rx, ry, a, rot, x, y)


# ---------------------------------------------------------------- Silas's Purse
def purse():
    d = "<defs>" + grad("pv", [(0, PURPLE3), (0.45, PURPLE), (1, PURPLE2)]) + grad("pg", [(0, GOLD3), (0.5, GOLD), (1, GOLD2)]) + "</defs>"
    s = d
    # a prize ticket peeking out behind the neck
    s += P("M 37 4 L 50 9 L 45 22 L 32 17 Z", "#f3d36a", 2.4)
    s += line(38.5, 9.5, 46, 12.4, "#b0781c", 1.4)
    # the body: a round velvet pouch
    s += P("M 20 22 C 8 30 6 44 12 52 C 18 60 46 60 52 52 C 58 44 56 30 44 22 Z", "url(#pv)", 3.2)
    # gathered neck and ruffle
    s += P("M 19 23 C 24 19 40 19 45 23 C 43 27 21 27 19 23 Z", PURPLE2, 2.6)
    s += P("M 22 21 C 20 13 26 10 28 15 C 29 10 35 10 36 15 C 38 10 45 12 42 21 Z", PURPLE, 2.6)
    # gold drawstring with tassels
    s += P("M 18 25 C 26 29 38 29 46 25", "none", 3.6, 'stroke-opacity="1"')
    s += '<path d="M 18 25 C 26 29 38 29 46 25" stroke="%s" stroke-width="2" fill="none" stroke-linecap="round"/>' % GOLD
    s += P("M 46 25 C 52 28 53 34 50 38", "none", 3.4) + '<path d="M 46 25 C 52 28 53 34 50 38" stroke="%s" stroke-width="1.8" fill="none"/>' % GOLD
    s += P("M 48 37 L 53 37 L 54 44 L 47 44 Z", "url(#pg)", 2.2)
    # Silas's moon emblem on the front
    s += CI(32, 42, 9, "url(#pg)", 2.6)
    s += P("M 35 36 C 29 37 28 47 35 48 C 31 50 25 46 25 42 C 25 37 30 34 35 36 Z", PURPLE2, 1.6)
    s += P(star(5, 2.6, 1.1, 36.5, 41.5), GOLD3, 1)
    # velvet shine and spilled coins
    s += shine(18, 38, 3.2, 7, 20, 0.35) + shine(22, 30, 2.5, 1.4, -35, 0.6)
    s += CI(12, 56, 5, "url(#pg)", 2.2) + line(10, 56, 14, 56, GOLD2, 1.4)
    s += CI(54, 57, 4.2, "url(#pg)", 2) + shine(52.5, 55.5, 1.4, 0.8, -30, 0.9)
    return s


# ---------------------------------------------------------------- the Time-Lock Coffer
def coffer(golden):
    if golden:
        body = [(0, "#ffe27a"), (0.5, "#f0b52e"), (1, "#b77714")]
        lid = [(0, "#fff1a8"), (1, "#e0a024")]
        band, band2, face, face2 = "#fff4c4", "#c98a1c", "#fffbe6", "#ffe58a"
    else:
        body = [(0, "#8a5a36"), (0.5, "#6e4325"), (1, "#4e2c16")]
        lid = [(0, "#a06c42"), (1, "#6e4325")]
        band, band2, face, face2 = BRASS, BRASS2, "#f4ead2", "#d8c9a2"
    d = "<defs>" + grad("cb", body) + grad("cl", lid) + grad("br", [(0, BRASS3 if not golden else "#fffbe0"), (1, band2)])
    d += rgrad("cg", [(0, "#fff6b0", 0.95), (0.55, "#ffd64a", 0.45), (1, "#ffb000", 0)]) + "</defs>"
    s = d
    if golden:
        s += '<circle cx="32" cy="34" r="31" fill="url(#cg)"/>'
    # gears peeking out of the back
    s += P(star(8, 9, 6.5, 50, 16, 0), "url(#br)", 2.2) + CI(50, 16, 2.6, band2, 1.6)
    # body
    s += P("M 7 30 L 57 30 L 55 56 C 55 58 53 59 51 59 L 13 59 C 11 59 9 58 9 56 Z", "url(#cb)", 3)
    # lid
    s += P("M 6 30 C 6 17 14 13 32 13 C 50 13 58 17 58 30 Z", "url(#cl)", 3)
    # brass bands and rivets
    s += P("M 13 14.5 L 19 14 L 19 30 L 13 30 Z", "url(#br)", 2.2) + P("M 45 14 L 51 14.5 L 51 30 L 45 30 Z", "url(#br)", 2.2)
    s += P("M 13 30 L 19 30 L 19 59 L 13 59 Z", "url(#br)", 2.2) + P("M 45 30 L 51 30 L 51 59 L 45 59 Z", "url(#br)", 2.2)
    for y in (36, 46, 54):
        s += '<circle cx="16" cy="%d" r="1.4" fill="%s"/><circle cx="48" cy="%d" r="1.4" fill="%s"/>' % (y, band2, y, band2)
    s += P("M 5 29 L 59 29 L 59 33 L 5 33 Z", "url(#br)", 2.4)
    # the clock dial lock
    s += CI(32, 44, 11, "url(#br)", 2.8)
    s += CI(32, 44, 8, face, 1.8)
    for k in range(12):
        a = math.radians(k * 30)
        r1, r2 = (5.4, 7.2) if k % 3 else (4.4, 7.2)
        s += line(32 + math.cos(a) * r1, 44 + math.sin(a) * r1, 32 + math.cos(a) * r2, 44 + math.sin(a) * r2, INK, 1)
    s += line(32, 44, 32, 38.5, INK, 1.8) + line(32, 44, 36.5, 46, "#c0392b", 1.4) + CI(32, 44, 1.4, INK, 0.5)
    s += '<ellipse cx="32" cy="41" rx="5" ry="2" fill="%s" opacity="0.5"/>' % face2
    # keyhole tab at the lid
    s += P("M 28 26 L 36 26 L 36 32 L 28 32 Z", "url(#br)", 2)
    # shines
    s += shine(24, 18, 7, 2.2, -8, 0.5) + shine(15.5, 20, 1.2, 4, 0, 0.7)
    if golden:
        s += P(star(4, 5, 1.4, 10, 10), "#ffffff", 1.2) + P(star(4, 4, 1.2, 58, 40), "#fff6b0", 1.1) + P(star(4, 3, 1, 6, 46), "#ffffff", 1)
    return s


# ---------------------------------------------------------------- the brass gauge
def gauge():
    d = "<defs>" + grad("rim", [(0, BRASS3), (0.5, BRASS), (1, BRASS2)]) + rgrad("fc", [(0, "#fffaf0", 1), (0.8, "#f1e4c4", 1), (1, "#d7c59a", 1)]) + "</defs>"
    s = d
    s += CI(32, 32, 28, "url(#rim)", 3.2)
    s += CI(32, 32, 21.5, "url(#fc)", 2.2)
    # the dial runs from lower left (-135 degrees) to lower right (+135), clockwise; the end zone is gold
    cx, cy = 32, 32

    def pt(deg, r):
        a = math.radians(deg - 90)
        return cx + math.cos(a) * r, cy + math.sin(a) * r
    x1, y1 = pt(75, 17); x2, y2 = pt(135, 17)
    s += '<path d="M %.1f %.1f A 17 17 0 0 1 %.1f %.1f" stroke="%s" stroke-width="5" fill="none"/>' % (x1, y1, x2, y2, GOLD)
    for k in range(11):
        deg = -135 + k * 27
        r1 = 14 if k % 5 == 0 else 16
        a, b = pt(deg, r1), pt(deg, 19.5)
        s += line(a[0], a[1], b[0], b[1], INK, 2 if k % 5 == 0 else 1.3)
    s += shine(24, 20, 7, 2.4, -35, 0.55)
    # screws on the rim
    for deg in (0, 120, 240):
        x, y = pt(deg + 60, 24.8)
        s += '<circle cx="%.1f" cy="%.1f" r="1.8" fill="%s"/>' % (x, y, BRASS2)
    return s


def needle():
    s = P("M 32 8 L 37 32 L 27 32 Z", "#d8402e", 2.2)
    s += '<path d="M 32 11 L 33.6 28" stroke="#ff9a80" stroke-width="1.4" stroke-linecap="round"/>'
    s += P("M 28.5 32 L 35.5 32 L 34 41 L 30 41 Z", INK, 1.2)
    s += CI(32, 32, 5.2, BRASS, 2.2) + '<circle cx="30.8" cy="30.8" r="1.6" fill="#ffffff" opacity="0.85"/>'
    return s


# ---------------------------------------------------------------- the punch card
def punchcard():
    d = "<defs>" + grad("pc", [(0, "#fbecc4"), (1, "#ecd193")]) + "</defs>"
    s = d
    # a ticket with notched ends and a deckle of Darkmoon purple at the edges
    s += P("M 10 4 L 246 4 C 246 14 252 18 252 22 L 252 42 C 252 46 246 50 246 60 L 10 60 C 10 50 4 46 4 42 L 4 22 C 4 18 10 14 10 4 Z", "url(#pc)", 3)
    s += '<path d="M 16 10 L 240 10 L 240 54 L 16 54 Z" fill="none" stroke="%s" stroke-width="1.6" stroke-dasharray="4 3"/>' % PURPLE
    # little moons and stars along the border
    for x in (22, 234):
        s += P(star(5, 3.4, 1.4, x, 32), GOLD, 1)
    s += shine(60, 8, 30, 1.4, 0, 0.5)
    return s


def punch_hole():
    s = '<circle cx="16" cy="16" r="10.5" fill="#d9bf86" stroke="%s" stroke-width="1.6" stroke-dasharray="3 2"/>' % PURPLE2
    s += '<circle cx="16" cy="16" r="6.5" fill="#c7a967" opacity="0.6"/>'
    return s


def punch_stamp():
    d = "<defs>" + grad("sg", [(0, GOLD3), (0.5, GOLD), (1, GOLD2)]) + "</defs>"
    s = d + CI(16, 16, 12.5, PURPLE, 2.2)
    s += P(star(5, 9.5, 4, 16, 16.5), "url(#sg)", 1.8)
    s += '<circle cx="12" cy="11" r="1.6" fill="#ffffff" opacity="0.85"/>'
    return s


# ---------------------------------------------------------------- the Darkmoon Deck Box
def deckbox():
    d = "<defs>" + grad("db", [(0, PURPLE3), (0.5, PURPLE), (1, PURPLE2)]) + grad("dg", [(0, GOLD3), (1, GOLD2)]) + "</defs>"
    s = d
    # cards fanned out of the top
    s += P("M 18 16 L 30 5 L 40 15 L 28 26 Z", "#f6ecd2", 2.2) + P("M 27 13 L 41 6 L 47 19 L 33 26 Z", "#fff6dc", 2.2)
    s += P(star(4, 3, 1, 38, 15), PURPLE, 0.8)
    # the box
    s += P("M 12 22 L 52 22 L 50 58 L 14 58 Z", "url(#db)", 3)
    s += P("M 10 19 L 54 19 L 54 27 L 10 27 Z", "url(#dg)", 2.4)
    # the tarot eye
    s += P("M 19 42 C 25 33 39 33 45 42 C 39 51 25 51 19 42 Z", "#fff6dc", 2.2)
    s += CI(32, 42, 5, "url(#dg)", 1.8) + '<circle cx="32" cy="42" r="2" fill="%s"/>' % INK
    s += P(star(4, 3.4, 1.1, 20, 33), GOLD3, 0.9) + P(star(4, 3, 1, 45, 52), GOLD3, 0.9)
    s += shine(18, 30, 2, 6, 0, 0.35)
    return s


ITEMS = {
    "purse": (purse, 64), "coffer": (lambda: coffer(False), 64), "coffer_gold": (lambda: coffer(True), 64),
    "gauge": (gauge, 64), "needle": (needle, 64), "deckbox": (deckbox, 64),
    "punch_hole": (punch_hole, 32), "punch_stamp": (punch_stamp, 32),
}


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
    jobs = [(n, fn(), sz, sz) for n, (fn, sz) in ITEMS.items()] + [("punchcard", punchcard(), 256, 64)]
    for name, body, w, h in jobs:
        d = os.path.join(work, name)
        os.makedirs(d, exist_ok=True)
        # drawn at the art's own size, in a viewBox of the same size (the punch card is 256x64)
        render(d, name, body, w, h)
        im = Image.open(os.path.join(d, name + ".png")).convert("RGBA")
        write_tga(im, os.path.join(OUT, name + ".tga"))
        out[name] = im
    if preview:
        sheet = Image.new("RGBA", (1400, 128), (40, 30, 50, 255))
        x = 10
        for name, im in out.items():
            big = im.resize((im.width * (2 if im.width <= 64 else 1), im.height * (2 if im.width <= 64 else 1)), Image.LANCZOS)
            sheet.alpha_composite(big, (x, 0))
            x += big.width + 4
        sheet.save(preview)


if __name__ == "__main__":
    main()
