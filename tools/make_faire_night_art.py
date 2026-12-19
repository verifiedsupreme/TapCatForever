"""Cozy Night Fair art (1.9.1, UI_FaireNight.lua, UI_Faire.lua, UI_FaireBounties.lua, FaireReveal.lua): the Darkmoon
Faire side as a warm night at the fair. Cartoon style with the dark night ink outline (NK) of the mockups, drawn as
SVG, rendered by tools/render_svg.js (headless Chromium) and written as power-of-two .tga files by PIL.

  Art/faire/n_sky.tga        256x256  the night sky: deep purple to near black, stars, and distant tents with warm
                                      windows along the bottom (stretched over the whole page)
  Art/faire/n_lights.tga     512x32   string lights: a sagging wire with 8 big glowing bulbs (repeated along the page's top)
  Art/faire/n_plush.tga      64x64    the plush velvet panel, nine-slice (16 px corners): rounded, inked edge, a
                                      soft top sheen and the stitching in its corners (tinted with SetVertexColor)
  Art/faire/n_stitch.tga     512x4    the stitching along a panel's top and bottom edges (cropped to the length)
  Art/faire/n_stitchv.tga    4x512    and along its sides
  Art/faire/n_sign.tga       256x64   a wooden hanging sign for a stall's title, with its two strings
  Art/faire/n_btn_amber.tga  128x64   the amber lantern button (3-slice, 32 px caps): a glossy face on a darker lip
  Art/faire/n_btn_plum.tga   128x64   the same in plum, for the quieter buttons
  Art/faire/n_orbs.tga       256x128  two round glowing orb buttons: rose (the Reading) and teal (the Deck Box)
  Art/faire/n_pill.tga       64x64    a dark counter pill (top half) and a lit pill (bottom half), 3-slice
  Art/faire/n_icons.tga      256x256  a 4 x 4 atlas of 64 px icons (see ICON_CELLS)
  Art/faire/n_turban.tga     128x128  Sayge's turban with its gem and a pink feather, worn over the cat's own drawing
  Art/faire/n_tent_back.tga  256x128  the inside of Sayge's tent: the warm back wall and the ceiling's stripes
  Art/faire/n_tent_front.tga 512x256  the tent's front: the curtains pulled back, the valance and the table with
                                      two cards face down (the middle is clear, so the cat sits between the two)
  Art/faire/n_curios.tga     128x64   Lhara's little striped tent with a glowing doorway and a flag
  Art/faire/n_tile.tga       64x64    a rounded tile with an inked edge, white so it takes any colour (the Album's
                                      Lately tiles, the star prize's frame)

usage: python3 tools/make_faire_night_art.py [work_dir] [preview.png]   (ONLY=n_lights,n_tile makes just those)
"""
import math, os, random, subprocess, sys, tempfile
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_art import write_tga

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "Art", "faire")
NK = "#221232"                        # the night ink
NIGHT_T, NIGHT_B = "#3a2066", "#160c2c"
VEL, VEL_D, VEL_L = "#56347f", "#3c2262", "#6a4498"
STITCH = "#be96eb"
GOLDT = "#ffd278"
WARM = "#ffc464"
AMBER, AMBER_L, AMBER_D = "#faaa3c", "#ffe296", "#aa5a1e"
PLUM, PLUM_L, PLUM_D = "#7850b4", "#af8ce6", "#462878"
ROSE, ROSE_L, ROSE_D = "#f06ea0", "#ffbed7", "#a03269"
TEAL, TEAL_L, TEAL_D = "#46bec8", "#a0f0eb", "#1e6e82"
CREAM = "#fff0d6"


def P(d, fill, w=2.2, extra=""):
    return '<path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round" stroke-linecap="round" %s/>' % (d, fill, NK, w, extra)


def L(d, col=NK, w=2, op=1):
    return '<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linejoin="round" stroke-linecap="round" opacity="%s"/>' % (d, col, w, op)


def CI(x, y, r, fill, w=2, op=1, stroke=NK):
    return '<circle cx="%.2f" cy="%.2f" r="%.2f" fill="%s" stroke="%s" stroke-width="%s" opacity="%s"/>' % (x, y, r, fill, stroke if w else "none", w, op)


def E(x, y, rx, ry, fill, w=2, op=1):
    return '<ellipse cx="%.2f" cy="%.2f" rx="%.2f" ry="%.2f" fill="%s" stroke="%s" stroke-width="%s" opacity="%s"/>' % (x, y, rx, ry, fill, NK if w else "none", w, op)


def R(x, y, w, h, rx, fill, sw=2, op=1, stroke=NK):
    return '<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" rx="%.2f" fill="%s" stroke="%s" stroke-width="%s" opacity="%s"/>' % (
        x, y, w, h, rx, fill, stroke if sw else "none", sw, op)


def lg(gid, stops, x2=0, y2=1):
    s = "".join('<stop offset="%s" stop-color="%s" stop-opacity="%s"/>' % (o, c, a) for o, c, a in stops)
    return '<linearGradient id="%s" x1="0" y1="0" x2="%s" y2="%s">%s</linearGradient>' % (gid, x2, y2, s)


def rg(gid, stops, cx=0.5, cy=0.5, r=0.5):
    s = "".join('<stop offset="%s" stop-color="%s" stop-opacity="%s"/>' % (o, c, a) for o, c, a in stops)
    return '<radialGradient id="%s" cx="%s" cy="%s" r="%s">%s</radialGradient>' % (gid, cx, cy, r, s)


def star(n, r1, r2, cx, cy, rot=-90):
    pts = []
    for k in range(n * 2):
        a = math.radians(rot + k * 180 / n)
        r = r1 if k % 2 == 0 else r2
        pts.append("%.2f %.2f" % (cx + math.cos(a) * r, cy + math.sin(a) * r))
    return "M " + " L ".join(pts) + " Z"


def sparkle(cx, cy, r, col="#fff6e0", op=1):
    return '<path d="%s" fill="%s" opacity="%s"/>' % (star(4, r, r * 0.24, cx, cy), col, op)


# ---------------------------------------------------------------- the sky
def sky():
    s = "<defs>" + lg("sk", [(0, NIGHT_T, 1), (1, NIGHT_B, 1)]) + rg("win", [(0, WARM, 0.9), (1, WARM, 0)]) + "</defs>"
    s += '<rect x="0" y="0" width="256" height="256" fill="url(#sk)"/>'
    rnd = random.Random(2)
    for _ in range(70):
        x, y = rnd.uniform(2, 254), rnd.uniform(2, 210)
        s += '<circle cx="%.1f" cy="%.1f" r="%.2f" fill="#fff4dc" opacity="%.2f"/>' % (x, y, rnd.uniform(0.35, 0.8), rnd.uniform(0.4, 0.95))
    for _ in range(6):
        s += sparkle(rnd.uniform(10, 246), rnd.uniform(10, 190), rnd.uniform(1.6, 2.6), op=0.85)
    # distant tents along the bottom, with warm windows
    for tx, tw, th in ((6, 56, 34), (58, 74, 46), (150, 52, 30), (200, 70, 42)):
        base = 256
        s += '<path d="M %.1f %d L %.1f %.1f L %.1f %d Z" fill="#2a1648"/>' % (tx, base, tx + tw / 2, base - th, tx + tw, base)
        s += '<path d="M %.1f %.1f L %.1f %.1f" stroke="#2a1648" stroke-width="1.2"/>' % (tx + tw / 2, base - th, tx + tw / 2, base - th - 6)
        s += '<path d="M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" fill="#3a2058"/>' % (tx + tw / 2, base - th - 6, tx + tw / 2 + 6, base - th - 4, tx + tw / 2, base - th - 2)
        s += '<ellipse cx="%.1f" cy="%.1f" rx="12" ry="9" fill="url(#win)"/>' % (tx + tw / 2, base - 8)
        s += R(tx + tw / 2 - 3, base - 12, 6, 12, 3, "#ffbe64", 0, 0.75)
    return s


# ---------------------------------------------------------------- string lights
LIGHT_COLS = ["#ffcd6e", "#ffaa78", "#ffe696", "#ff96aa"]


def lights():
    # (1.9.1 review) eight big bulbs on a wire that sags between hooks at x 0, 64, 128 ...; the ends meet, so the
    # strip repeats along a page. Shown 16 to 18 px tall, a bulb is about 8 x 11 px.
    s = "<defs>"
    for i, c in enumerate(LIGHT_COLS):
        s += rg("g%d" % i, [(0, c, 0.9), (0.4, c, 0.4), (1, c, 0)])
    s += "</defs>"
    def wire_y(x):
        u = (x % 64) / 64.0
        return 1.6 + 5.2 * math.sin(math.pi * u)
    pts = " ".join("%.1f %.2f" % (x, wire_y(x)) for x in [i * 2 for i in range(257)])
    s += '<polyline points="%s" fill="none" stroke="#140a20" stroke-width="1.6"/>' % pts
    for i in range(8):
        x = 32 + 64 * i
        y = wire_y(x)
        c = LIGHT_COLS[i % 4]
        s += '<ellipse cx="%.1f" cy="%.1f" rx="15" ry="14" fill="url(#g%d)"/>' % (x, y + 14, i % 4)
        s += R(x - 3.2, y - 0.6, 6.4, 5.2, 1.4, "#3a2a2a", 0)
        s += E(x, y + 14.2, 7.6, 9.2, c, 1.6)
        s += E(x - 2.4, y + 10.6, 2.0, 3.0, "#ffffee", 0, 0.9)
    return s


# ---------------------------------------------------------------- (1.9.1 review) a rounded tile, white to be tinted
def tile():
    s = "<defs>" + lg("tl", [(0, "#ffffff", 1), (1, "#d8d0e0", 1)]) + "</defs>"
    s += R(2, 2, 60, 60, 13, "url(#tl)", 2.6)
    s += R(7, 6, 50, 10, 5, "#ffffff", 0, 0.35)
    return s


# ---------------------------------------------------------------- plush panel (nine-slice) and stitching
def plush():
    s = "<defs>" + lg("pl", [(0, VEL_L, 1), (0.35, VEL, 1), (1, VEL_D, 1)]) + "</defs>"
    s += R(1.5, 1.5, 61, 61, 14, "url(#pl)", 2.2)
    s += R(4, 3.5, 56, 10, 6, "#ffffff", 0, 0.07)
    # the corner stitching: a dashed rounded rect inset 5; only its corners are kept (the edges come from n_stitch)
    s += ('<rect x="6" y="6" width="52" height="52" rx="10" fill="none" stroke="%s" stroke-width="1.2" stroke-opacity="0.6" '
          'stroke-dasharray="3.2 2.6"/>' % STITCH)
    # keep only the corner arcs: paint over the straight edge middles with the panel's own fill
    s += '<rect x="16" y="4.8" width="32" height="2.6" fill="url(#pl)"/>'
    s += '<rect x="16" y="56.6" width="32" height="2.6" fill="url(#pl)"/>'
    s += '<rect x="4.8" y="16" width="2.6" height="32" fill="url(#pl)"/>'
    s += '<rect x="56.6" y="16" width="2.6" height="32" fill="url(#pl)"/>'
    return s


def stitch():
    s = ""
    x = 0.0
    while x < 512:
        s += '<rect x="%.1f" y="1.4" width="3.4" height="1.2" fill="%s" opacity="0.6"/>' % (x, STITCH)
        x += 6
    return s


def stitchv():
    s = ""
    y = 0.0
    while y < 512:
        s += '<rect x="1.4" y="%.1f" width="1.2" height="3.4" fill="%s" opacity="0.6"/>' % (y, STITCH)
        y += 6
    return s


# ---------------------------------------------------------------- the wooden sign
def sign():
    s = "<defs>" + lg("wd", [(0, "#b4764a", 1), (1, "#784828", 1)]) + "</defs>"
    s += L("M 34 0 L 34 18", "#140a20", 2.2) + L("M 222 0 L 222 18", "#140a20", 2.2)
    s += R(4, 14, 248, 44, 12, "#0e0618", 0, 0.45)
    s += R(4, 12, 248, 44, 12, "url(#wd)", 2.6)
    rnd = random.Random(4)
    for k in range(5):
        y = 20 + k * 7 + rnd.uniform(-1, 1)
        s += L("M %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f" % (14, y, 80, y + rnd.uniform(-3, 3), 170, y + rnd.uniform(-3, 3), 242, y), "#5a321a", 1, 0.45)
    s += R(8, 15, 240, 8, 5, "#ffffff", 0, 0.12)
    for x in (34, 222):
        s += CI(x, 19, 3, GOLDT, 1.3)
    return s


# ---------------------------------------------------------------- lantern buttons (3-slice)
def button(base, light, dark):
    s = "<defs>" + lg("bf", [(0, light, 1), (0.5, base, 1), (1, dark, 0.55)]) + lg("bf2", [(0, base, 1), (1, base, 1)]) + "</defs>"
    # the lip under the face
    s += R(2, 10, 124, 50, 24, dark, 2.4)
    s += R(2, 3, 124, 50, 24, base, 2.4)
    s += R(3.2, 4.2, 121.6, 47.6, 23, "url(#bf)", 0)
    s += R(18, 7, 92, 13, 6.5, "#ffffff", 0, 0.32)
    s += E(64, 28, 34, 12, "#fffff0", 0, 0.12)
    return s


def btn_amber():
    return button(AMBER, AMBER_L, AMBER_D)


def btn_plum():
    return button(PLUM, PLUM_L, PLUM_D)


# ---------------------------------------------------------------- orbs
def orb(cx, base, light, dark, gid):
    s = "<defs>" + rg(gid, [(0, light, 1), (0.55, base, 1), (1, dark, 1)], 0.38, 0.32, 0.75) + "</defs>"
    s += CI(cx, 68, 54, dark, 2.6)
    s += CI(cx, 62, 54, "url(#%s)" % gid, 2.6)
    s += '<ellipse cx="%.1f" cy="34" rx="20" ry="9" fill="#ffffff" opacity="0.45" transform="rotate(-20 %.1f 34)"/>' % (cx - 18, cx - 18)
    s += CI(cx + 30, 92, 4, "#ffffff", 0, 0.25)
    return s


def orbs():
    return orb(64, ROSE, ROSE_L, ROSE_D, "o1") + orb(192, TEAL, TEAL_L, TEAL_D, "o2")


# ---------------------------------------------------------------- pills
def pill():
    s = "<defs>" + lg("pk", [(0, "#a07ad2", 1), (1, "#6a44a6", 1)]) + "</defs>"
    s += R(1.5, 3, 61, 26, 13, "#1e1032", 1.8, 1, "#7a5aaa")
    s += R(5, 5, 54, 7, 3.5, "#ffffff", 0, 0.07)
    s += R(1.5, 35, 61, 26, 13, "url(#pk)", 1.8, 1, "#ffd282")
    s += R(5, 37, 54, 7, 3.5, "#ffffff", 0, 0.22)
    return s


# ---------------------------------------------------------------- the icon atlas (64 px cells)
ICON_CELLS = ["ticket", "token", "gift", "deckbox",
              "crystal", "album", "moon", "badge",
              "lantern_on", "lantern_off", "lantern_hang", "help",
              "star", "dot", "close", "ring"]


def ticket(ox, oy):
    s = '<g transform="translate(%d %d) rotate(-14 32 32)">' % (ox, oy)
    s += R(6, 18, 52, 30, 6, "#ff9a5a", 2.6)
    s += CI(6, 33, 6, "#ffe0b0", 2.2) + CI(58, 33, 6, "#ffe0b0", 2.2)
    s += R(14, 23, 36, 20, 4, "#ffdcaa", 0)
    s += P(star(5, 8, 3.6, 32, 33), "#ffde50", 1.6)
    s += "</g>"
    return s


def token(ox, oy):
    s = CI(ox + 32, oy + 32, 24, "#ffc43c", 2.8)
    s += CI(ox + 32, oy + 32, 17, "#ffdc6e", 0)
    s += CI(ox + 30, oy + 32, 10, "#aa64dc", 0)
    s += CI(ox + 35, oy + 29, 9, "#ffdc6e", 0)
    s += E(ox + 22, oy + 21, 4, 2.6, "#fffff0", 0, 0.9)
    return s


def gift(ox, oy):
    cx, cy = ox + 32, oy + 36
    s = R(cx - 19, cy - 8, 38, 24, 4, "#fff0f6", 2.4)
    s += R(cx - 22, cy - 17, 44, 11, 4, "#ffe6f0", 2.4)
    s += R(cx - 4, cy - 17, 8, 33, 1, "#ffc85a", 1.8)
    s += E(cx - 8, cy - 22, 8, 5, "#ffc85a", 2) + E(cx + 8, cy - 22, 8, 5, "#ffc85a", 2) + CI(cx, cy - 20, 3.5, "#ffc85a", 2)
    return s


def deckbox(ox, oy):
    cx, cy = ox + 32, oy + 33
    s = R(cx - 21, cy - 15, 42, 32, 6, "#7850c8", 2.4)
    s += R(cx - 21, cy - 15, 42, 11, 6, "#9a76e0", 2.4)
    s += CI(cx, cy + 5, 7, "#ffe164", 2)
    s += '<path d="%s" fill="#ffffff"/>' % star(5, 4.4, 1.9, cx, cy + 5)
    return s


def crystal(ox, oy):
    cx = ox + 32
    s = "<defs>" + rg("cb", [(0, "#e6f4ff", 1), (0.5, "#96cdff", 1), (1, "#6a8ce6", 1)], 0.36, 0.3, 0.8) + "</defs>"
    s += R(cx - 15, oy + 50, 30, 8, 3, "#c8964a", 2)
    s += CI(cx, oy + 30, 20, "url(#cb)", 2.4)
    s += CI(cx + 3, oy + 33, 9, "#c8a0ff", 0, 0.55)
    s += E(cx - 7, oy + 21, 5, 3.2, "#ffffff", 0, 0.9)
    return s


def album(ox, oy):
    cx, cy = ox + 32, oy + 32
    s = R(cx - 22, cy - 18, 44, 36, 4, "#aa6edc", 2.4)
    s += R(cx - 3, cy - 18, 6, 36, 1, "#643c96", 0)
    s += '<path d="%s" fill="%s"/>' % (star(5, 6.5, 2.8, cx - 11, cy), GOLDT)
    s += '<path d="%s" fill="%s"/>' % (star(5, 6.5, 2.8, cx + 11, cy), GOLDT)
    return s


def moon(ox, oy):
    cx, cy = ox + 32, oy + 32
    s = CI(cx, cy, 26, "#ffe8aa", 2.8)
    s += E(cx - 11, cy - 12, 5, 3.5, "#f0d296", 0) + E(cx + 13, cy + 11, 4, 3, "#f0d296", 0) + E(cx + 12, cy - 9, 2.6, 2, "#f0d296", 0)
    s += E(cx - 8, cy - 18, 7, 3, "#ffffff", 0, 0.5)
    return s


def badge(ox, oy):
    cx, cy = ox + 32, oy + 32
    return CI(cx, cy, 24, "#f05070", 3.2) + E(cx - 7, cy - 11, 9, 4, "#ffffff", 0, 0.35)


def lantern_small(ox, oy, on):
    cx = ox + 32
    body = "#ffd26e" if on else "#50406e"
    s = ""
    if on:
        s += "<defs>" + rg("lw", [(0, "#ffe6a0", 0.9), (1, "#ffc864", 0)]) + "</defs>"
        s += E(cx, oy + 34, 26, 28, "url(#lw)", 0)
    s += L("M %d %d L %d %d" % (cx, oy + 2, cx, oy + 12), NK, 2)
    s += R(cx - 13, oy + 12, 26, 38, 11, body, 2.6)
    s += R(cx - 11, oy + 9, 22, 7, 3, "#6e4628" if on else "#3a2c50", 2)
    s += R(cx - 8, oy + 47, 16, 7, 3, "#6e4628" if on else "#3a2c50", 2)
    if on:
        s += R(cx - 7, oy + 17, 5, 22, 2.5, "#ffffff", 0, 0.5)
    return s


def lantern_hang(ox, oy):
    cx = ox + 32
    s = "<defs>" + rg("lh", [(0, "#ffe6a0", 0.8), (1, "#ffc864", 0)]) + "</defs>"
    s += E(cx, oy + 36, 30, 28, "url(#lh)", 0)
    s += L("M %d %d L %d %d" % (cx, oy, cx, oy + 9), NK, 2)
    s += CI(cx, oy + 9, 3, "none", 1.6)
    s += R(cx - 14, oy + 13, 28, 8, 3, "#6e4628", 2)
    s += R(cx - 11, oy + 19, 22, 30, 7, "#ffd278", 2.4)
    s += L("M %d %d L %d %d" % (cx, oy + 20, cx, oy + 48), "#c8823c", 1.4)
    s += R(cx - 9, oy + 48, 18, 7, 3, "#6e4628", 2)
    s += R(cx - 7, oy + 23, 4, 20, 2, "#ffffff", 0, 0.55)
    return s


def help_(ox, oy):
    cx, cy = ox + 32, oy + 32
    s = CI(cx, cy, 24, "#6e50aa", 2.8)
    s += E(cx - 7, cy - 11, 9, 4, "#ffffff", 0, 0.25)
    s += '<text x="%d" y="%d" font-family="DejaVu Sans, sans-serif" font-weight="bold" font-size="32" text-anchor="middle" fill="%s">?</text>' % (cx, cy + 11, CREAM)
    return s


def star_icon(ox, oy):
    return P(star(5, 24, 11, ox + 32, oy + 34), GOLDT, 2.6) + '<path d="%s" fill="#ffffff" opacity="0.4"/>' % star(5, 10, 4.5, ox + 28, oy + 28)


def dot(ox, oy):
    return CI(ox + 32, oy + 32, 26, "#ffffff", 0)


def close(ox, oy):
    cx, cy = ox + 32, oy + 32
    s = CI(cx, cy, 22, "#6a3a9a", 2.8)
    s += L("M %d %d L %d %d M %d %d L %d %d" % (cx - 8, cy - 8, cx + 8, cy + 8, cx - 8, cy + 8, cx + 8, cy - 8), CREAM, 4.4)
    return s


def ring(ox, oy):
    return CI(ox + 32, oy + 32, 25, "none", 3.2, 1, "#ffd278")


def icons():
    fns = {"ticket": ticket, "token": token, "gift": gift, "deckbox": deckbox, "crystal": crystal, "album": album,
           "moon": moon, "badge": badge, "lantern_on": lambda x, y: lantern_small(x, y, True),
           "lantern_off": lambda x, y: lantern_small(x, y, False), "lantern_hang": lantern_hang, "help": help_,
           "star": star_icon, "dot": dot, "close": close, "ring": ring}
    s = ""
    for i, name in enumerate(ICON_CELLS):
        s += fns[name]((i % 4) * 64, (i // 4) * 64)
    return s


# ---------------------------------------------------------------- Sayge's turban (worn over the cat)
def turban():
    s = "<defs>" + rg("gm", [(0, "#ffffff", 0.9), (0.4, "#5ae6ff", 0.6), (1, "#5ae6ff", 0)]) + "</defs>"
    cx, base, w = 64, 110, 96
    # the feather, tucked behind the gem
    x0, y0 = cx + w * 0.10, base - w * 0.40
    c1x, c1y = cx + w * 0.10, base - w * 0.85
    x1, y1 = cx + w * 0.42, base - w * 1.0
    def bz(t):
        return ((1 - t) ** 2 * x0 + 2 * (1 - t) * t * c1x + t * t * x1, (1 - t) ** 2 * y0 + 2 * (1 - t) * t * c1y + t * t * y1)
    left, right, spine = [], [], []
    for i in range(15):
        t = i / 14
        px, py = bz(t)
        qx, qy = bz(min(1, t + 0.01))
        rx, ry = bz(max(0, t - 0.01))
        dx, dy = qx - rx, qy - ry
        ln = (dx * dx + dy * dy) ** 0.5 or 1
        nx, ny = -dy / ln, dx / ln
        wd = w * 0.12 * math.sin(math.pi * min(1, t * 1.15)) ** 0.7
        left.append((px + nx * wd, py + ny * wd)); right.append((px - nx * wd, py - ny * wd)); spine.append((px, py))
    s += P("M " + " L ".join("%.1f %.1f" % p for p in left + right[::-1]) + " Z", "#ff96c8", 2)
    s += L("M " + " L ".join("%.1f %.1f" % p for p in spine[1:-2]), "#c85096", 1.4)
    # the wraps
    s += E(cx, base - w * 0.18, w * 0.58, w * 0.30, "#7846be", 2.6)
    s += E(cx, base - w * 0.40, w * 0.42, w * 0.24, "#a06ee6", 2.4)
    s += L("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (cx - w * 0.5, base - w * 0.12, cx, base - w * 0.34, cx + w * 0.5, base - w * 0.12), "#5a3296", 2)
    s += L("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (cx - w * 0.34, base - w * 0.36, cx, base - w * 0.52, cx + w * 0.34, base - w * 0.36), "#7846be", 1.6)
    s += E(cx, base - w * 0.64, w * 0.12, w * 0.09, "#a06ee6", 2)
    # the gem
    s += CI(cx, base - w * 0.2, w * 0.18, "url(#gm)", 0)
    s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (cx, base - w * 0.33, cx + w * 0.09, base - w * 0.2, cx, base - w * 0.07, cx - w * 0.09, base - w * 0.2), "#5ae6ff", 1.8)
    s += CI(cx - w * 0.025, base - w * 0.23, w * 0.022, "#ffffff", 0)
    s += E(cx - w * 0.3, base - w * 0.3, w * 0.12, w * 0.05, "#ffffff", 0, 0.25)
    return s


# ---------------------------------------------------------------- Sayge's tent
def tent_back():
    s = "<defs>" + lg("tw", [(0, "#5a2e6e", 1), (1, "#361c50", 1)]) + rg("tg", [(0, "#ffaa6e", 0.55), (1, "#ffaa6e", 0)]) + "</defs>"
    s += '<rect x="0" y="0" width="256" height="128" fill="url(#tw)"/>'
    s += '<ellipse cx="128" cy="76" rx="96" ry="56" fill="url(#tg)"/>'
    for k in range(-5, 6):
        x2 = 128 + k * 30
        s += '<path d="M 128 0 L %.1f 44 L %.1f 44 Z" fill="#78348c" opacity="0.5"/>' % (x2 - 7, x2 + 7)
    return s


def tent_front():
    W, H = 512, 256
    s = "<defs>" + lg("cl", [(0, "#c83c82", 1), (1, "#7c2058", 1)]) + lg("ct", [(0, "#7a2a7a", 1), (1, "#5a1e60", 1)]) + "</defs>"
    # the table along the bottom
    ty = 196
    s += R(14, ty, W - 28, 58, 12, "url(#cl)", 3)
    s += R(14, ty, W - 28, 13, 7, "#e05a9a", 3)
    for i in range(14):
        fx = 30 + (W - 60) * (i + 0.5) / 14
        s += CI(fx, ty + 24, 4.4, GOLDT, 1.4)
    for i in range(13):
        fx = 30 + (W - 60) * (i + 1) / 14
        s += L("M %.1f %d L %.1f %d" % (fx, ty + 32, fx, ty + 52), "#9a2c6a", 1.6, 0.8)
    # two cards face down on the table, at the left
    for k, (x, rot) in enumerate(((92, -12), (120, 6))):
        s += '<g transform="rotate(%d %d %d)">' % (rot, x + 14, ty - 10)
        s += R(x, ty - 32, 28, 40, 4, "#7a48d0", 2.4)
        s += R(x + 4, ty - 28, 20, 32, 3, "none", 1.4, 1, GOLDT)
        s += CI(x + 14, ty - 12, 5, GOLDT, 1.2)
        s += CI(x + 14, ty - 12, 2, NK, 0)
        s += "</g>"
    # the curtains, pulled back to each side with gold tie-backs
    for side in (0, 1):
        sgn = 1 if side == 0 else -1
        cx = 4 if side == 0 else W - 4
        pts = [(cx, 4), (cx + sgn * 104, 4), (cx + sgn * 40, 118), (cx + sgn * 60, H - 4), (cx, H - 4)]
        s += P("M " + " L ".join("%.1f %.1f" % p for p in pts) + " Z", "url(#ct)", 3)
        s += '<path d="M %.1f 8 L %.1f 8 L %.1f 118 L %.1f 160 Z" fill="#a04aa0" opacity="0.7"/>' % (cx + sgn * 6, cx + sgn * 52, cx + sgn * 22, cx + sgn * 6)
        for k in range(3):
            fx = cx + sgn * (14 + k * 14)
            s += L("M %.1f 10 Q %.1f 70 %.1f 116" % (fx, fx + sgn * 6, cx + sgn * (30 + k * 4)), "#4a1650", 1.6, 0.6)
        s += R(cx + sgn * 40 - 10, 110, 20, 14, 7, GOLDT, 2.2)
    # the valance with gold dots
    s += R(4, 2, W - 8, 18, 9, "#7a2a7a", 3)
    for i in range(int((W - 24) / 24)):
        s += CI(16 + i * 24, 20, 4.4, GOLDT, 1.4)
    return s


# ---------------------------------------------------------------- Lhara's little tent
def curios():
    s = "<defs>" + rg("dg", [(0, WARM, 0.9), (1, WARM, 0)]) + "</defs>"
    cx, base, w, h = 64, 60, 92, 54
    wall_t = base - h * 0.48
    s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (cx - w * 0.42, base, cx - w * 0.36, wall_t, cx + w * 0.36, wall_t, cx + w * 0.42, base), "#ffe8c8", 2.2)
    for i in range(1, 6, 2):
        a0, a1 = i / 6, (i + 1) / 6
        bl = lambda a: cx - w * 0.42 + a * w * 0.84
        tl = lambda a: cx - w * 0.36 + a * w * 0.72
        s += '<path d="M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" fill="#be5ac8"/>' % (bl(a0), base - 1.2, tl(a0), wall_t + 1, tl(a1), wall_t + 1, bl(a1), base - 1.2)
    s += E(cx, base - h * 0.2, w * 0.16, h * 0.24, "url(#dg)", 0)
    s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (cx - w * 0.11, base, cx, wall_t + h * 0.08, cx + w * 0.11, base), "#ffcd78", 1.8)
    apex = (cx, base - h * 0.95)
    s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (cx - w * 0.48, wall_t + 2, apex[0], apex[1], cx + w * 0.48, wall_t + 2), "#963c96", 2.2)
    for i in range(1, 6, 2):
        a0, a1 = i / 6, (i + 1) / 6
        ex = lambda a: cx - w * 0.48 + a * w * 0.96
        s += '<path d="M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" fill="#e678be"/>' % (ex(a0), wall_t + 1, apex[0], apex[1], ex(a1), wall_t + 1)
    s += L("M %.1f %.1f L %.1f %.1f L %.1f %.1f" % (cx - w * 0.48, wall_t + 2, apex[0], apex[1], cx + w * 0.48, wall_t + 2), NK, 2.2)
    for i in range(6):
        sx = cx - w * 0.48 + (i + 0.5) * w * 0.16
        s += E(sx, wall_t + 2.5, w * 0.06, 3, GOLDT, 1.1)
    s += L("M %.1f %.1f L %.1f %.1f" % (apex[0], apex[1], apex[0], apex[1] - 6), NK, 1.8)
    s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (apex[0], apex[1] - 6, apex[0] + 11, apex[1] - 3.5, apex[0], apex[1] - 1), GOLDT, 1.2)
    return s


ITEMS = [("n_sky", sky, 256, 256), ("n_lights", lights, 512, 32), ("n_plush", plush, 64, 64), ("n_stitch", stitch, 512, 4),
         ("n_stitchv", stitchv, 4, 512), ("n_sign", sign, 256, 64), ("n_btn_amber", btn_amber, 128, 64),
         ("n_btn_plum", btn_plum, 128, 64), ("n_orbs", orbs, 256, 128), ("n_pill", pill, 64, 64), ("n_icons", icons, 256, 256),
         ("n_turban", turban, 128, 128), ("n_tent_back", tent_back, 256, 128), ("n_tent_front", tent_front, 512, 256),
         ("n_curios", curios, 128, 64), ("n_tile", tile, 64, 64)]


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
    only = [x for x in os.environ.get("ONLY", "").split(",") if x]
    for name, fn, w, h in ITEMS:
        if only and name not in only:
            continue
        d = os.path.join(work, name)
        os.makedirs(d, exist_ok=True)
        render(d, name, fn(), w, h)
        im = Image.open(os.path.join(d, name + ".png")).convert("RGBA")
        write_tga(im, os.path.join(OUT, name + ".tga"))
        out[name] = im
    if preview and not only:
        sheet = Image.new("RGBA", (1100, 1000), (60, 50, 70, 255))
        x, y, rowh = 10, 10, 0
        for name, _, w, h in ITEMS:
            im = out[name]
            k = 2 if max(w, h) <= 128 else 1
            im = im.resize((w * k, h * k), Image.NEAREST)
            if x + im.size[0] > 1090:
                x, y, rowh = 10, y + rowh + 10, 0
            sheet.alpha_composite(im, (x, y))
            x += im.size[0] + 10
            rowh = max(rowh, im.size[1])
        sheet.save(preview)


if __name__ == "__main__":
    main()
