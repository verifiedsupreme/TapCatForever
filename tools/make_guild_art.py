"""Guild Quartermaster cosmetics (GuildMarks.lua): the three guilds' banners behind the cat, their pet
effects and their tap effects. Flat sticker style with the dark ink outline of the other effects.

  Art/fx_gm_banner_<g>.tga  256x256 back effect: two crossed poles behind the cat, a swallowtail banner
                            in the guild's colours on each, with its emblem. Full colour (white tint).
  Art/v/t_gm_<name>.tga     64x64 full-colour sprites: pet effects (anvil, spool, tracks) and tap
                            effects (hammer, needle, arrowhead), drawn like tools/make_petfx.py.

The cat covers the middle of the 256 effect square (about x 25-230, y 50-230: the effect is 1.25 times
the cat), so the banners sit in the top corners where they peek out beside the ears.

usage: python3 tools/make_guild_art.py [work_dir] [preview.png]
"""
import math, os, subprocess, sys, tempfile
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_art import write_tga

INK = "#3b2620"
ROOT = os.path.dirname(HERE)

# guild colours: field, its shade, trim, trim shade, emblem fill, accent, the badge behind the emblem
GUILDS = {
    "bs": {"field": "#c8321e", "field2": "#9e2214", "trim": "#2b2426", "trim2": "#4a3f42", "emblem": "#2b2426", "accent": "#ffb43a", "badge": "#f6d9a8"},
    "tl": {"field": "#7a4bc4", "field2": "#5c3399", "trim": "#d9dde6", "trim2": "#aeb4c2", "emblem": "#eef0f6", "accent": "#c9a8ff", "badge": "#5c3399"},
    "lw": {"field": "#3f7a3a", "field2": "#2c5c2a", "trim": "#7a5230", "trim2": "#5a3a20", "emblem": "#e8c890", "accent": "#a8d67a", "badge": "#2c5c2a"},
}


def P(d, fill, w=4, extra=""):
    return '<path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round" stroke-linecap="round" %s/>' % (d, fill, INK, w, extra)


def CI(x, y, r, fill, w=3, extra=""):
    return '<circle cx="%s" cy="%s" r="%s" fill="%s" stroke="%s" stroke-width="%s" %s/>' % (x, y, r, fill, INK, w, extra)


def star(n, r1, r2, cx, cy, rot=-90):
    pts = []
    for k in range(n * 2):
        a = math.radians(rot + k * 180 / n)
        r = r1 if k % 2 == 0 else r2
        pts.append("%.1f %.1f" % (cx + math.cos(a) * r, cy + math.sin(a) * r))
    return "M " + " L ".join(pts) + " Z"


# ---------------------------------------------------------------- emblems (centred on 0,0, about 34 wide)
def emblem_anvil(c):
    body = P("M -17 -7 L 15 -7 C 19 -7 21 -5 21 -3 L 9 -1 L 7 5 L 12 12 L -12 12 L -7 5 L -9 -1 L -15 -2 C -20 -3 -21 -7 -17 -7 Z", c["emblem"], 2.6)
    shine = '<path d="M -12 -4.5 L 10 -4.5" stroke="#6a6064" stroke-width="2" stroke-linecap="round"/>'
    sparks = P(star(4, 6, 1.8, 10, -16), c["accent"], 1.6) + P(star(4, 4, 1.4, -4, -19), "#fff1a8", 1.4) + P(star(4, 3.5, 1.2, 18, -9), c["accent"], 1.2)
    return body + shine + sparks


def emblem_spool(c):
    s = ""
    s += P("M -13 -16 L 13 -16 L 11 -11 L -11 -11 Z", c["trim2"], 2.4)
    s += P("M -9 -11 L 9 -11 L 9 11 L -9 11 Z", c["accent"], 2.4)
    for y in (-6, -1, 4, 9):
        s += '<path d="M -9 %s L 9 %s" stroke="%s" stroke-width="1.6" opacity=".7"/>' % (y - 2, y, c["field2"])
    s += P("M -13 16 L 13 16 L 11 11 L -11 11 Z", c["trim2"], 2.4)
    # the needle and its loose thread
    s += P("M 14 -18 L 19 -20 L 6 18 L 4 17 Z", c["emblem"], 1.8)
    s += '<path d="M 9 3 C 18 6 20 14 12 19" stroke="%s" stroke-width="2" fill="none" stroke-linecap="round"/>' % c["accent"]
    return s


def emblem_paw(c):
    s = CI(0, 6, 10, c["emblem"], 2.6)
    for x, y in ((-12, -6), (-5, -14), (5, -14), (12, -6)):
        s += CI(x, y, 4.6, c["emblem"], 2.2)
    # crossed leaves under the paw
    s += P("M -18 18 C -14 10 -6 10 -2 14 C -6 20 -14 20 -18 18 Z", c["accent"], 1.8)
    s += P("M 18 18 C 14 10 6 10 2 14 C 6 20 14 20 18 18 Z", c["accent"], 1.8)
    return s


EMBLEMS = {"bs": emblem_anvil, "tl": emblem_spool, "lw": emblem_paw}


def flag(c, emblem, x0, x1, top, bottom, flip):
    """a swallowtail banner hanging from a crossbar at `top`, between x0 and x1"""
    w = x1 - x0
    cut = 16
    body = "M %s %s L %s %s L %s %s L %s %s L %s %s Z" % (x0, top, x1, top, x1, bottom, (x0 + x1) / 2, bottom - cut, x0, bottom)
    s = P(body, c["field"], 4)
    # a shaded fold down one side
    fold_x = x0 + w * 0.68 if not flip else x0 + w * 0.32
    side = x1 if not flip else x0
    s += '<path d="M %s %s L %s %s L %s %s L %s %s Z" fill="%s" opacity=".55"/>' % (
        fold_x, top + 2, side - (2 if not flip else -2), top + 2, side - (2 if not flip else -2), bottom - 3,
        fold_x, bottom - cut * (1 - abs(fold_x - (x0 + x1) / 2) / (w / 2)) - 3, c["field2"])
    # trim band along the top and the two tails
    s += P("M %s %s L %s %s L %s %s L %s %s Z" % (x0, top, x1, top, x1, top + 9, x0, top + 9), c["trim"], 3)
    s += '<path d="M %s %s L %s %s L %s %s M %s %s L %s %s" stroke="%s" stroke-width="3.5" fill="none" stroke-linejoin="round"/>' % (
        x0 + 5, bottom - 6, (x0 + x1) / 2, bottom - cut - 6, x1 - 5, bottom - 6, x0 + 5, top + 14, x0 + 5, bottom - 8, c["trim"])
    s += '<path d="M %s %s L %s %s" stroke="%s" stroke-width="3.5"/>' % (x1 - 5, top + 14, x1 - 5, bottom - 8, c["trim"])
    # tassels under the crossbar ends
    for x in (x0 - 2, x1 + 2):
        s += '<path d="M %s %s L %s %s" stroke="%s" stroke-width="2.5" stroke-linecap="round"/>' % (x, top, x, top + 14, INK)
        s += P("M %s %s L %s %s L %s %s Z" % (x - 4, top + 12, x + 4, top + 12, x, top + 22), c["accent"], 1.8)
    # a round badge with the emblem
    cx, cy = (x0 + x1) / 2, top + (bottom - top) * 0.52
    s += CI(cx, cy, 21, c["trim"], 3.5)
    s += CI(cx, cy, 17, c["badge"], 0)
    s += '<g transform="translate(%s,%s) scale(0.82)">%s</g>' % (cx, cy, emblem(c))
    return s


def banner(key):
    c = GUILDS[key]
    em = EMBLEMS[key]
    s = ""
    # two crossed poles (they cross behind the cat's body)
    for (xa, ya, xb, yb) in ((44, 12, 196, 246), (212, 12, 60, 246)):
        s += '<path d="M %s %s L %s %s" stroke="%s" stroke-width="13" stroke-linecap="round"/>' % (xa, ya, xb, yb, INK)
        s += '<path d="M %s %s L %s %s" stroke="#9a6a3c" stroke-width="7" stroke-linecap="round"/>' % (xa, ya, xb, yb)
        s += '<path d="M %s %s L %s %s" stroke="#c99a62" stroke-width="2.4" stroke-linecap="round" opacity=".8"/>' % (xa + 2, ya + 3, (xa + xb) / 2 + 2, (ya + yb) / 2)
    # crossbars and flags
    s += '<path d="M 14 38 L 84 38" stroke="%s" stroke-width="10" stroke-linecap="round"/><path d="M 14 38 L 84 38" stroke="#9a6a3c" stroke-width="5" stroke-linecap="round"/>' % INK
    s += '<path d="M 172 38 L 242 38" stroke="%s" stroke-width="10" stroke-linecap="round"/><path d="M 172 38 L 242 38" stroke="#9a6a3c" stroke-width="5" stroke-linecap="round"/>' % INK
    s += flag(c, em, 20, 76, 41, 128, False)
    s += flag(c, em, 180, 236, 41, 128, True)
    # gold finials on the pole tops
    for x in (44, 212):
        s += P(star(4, 11, 4, x, 12), "#ffd24a", 3) + CI(x, 12, 4, "#fff3b0", 2)
    return s


# ---------------------------------------------------------------- 64x64 sprites
def grad(gid, stops, kind="linear", **kw):
    st = "".join('<stop offset="%s" stop-color="%s"/>' % (o, col) for o, col in stops)
    if kind == "radial":
        a = " ".join('%s="%s"' % (k, v) for k, v in (kw or {"cx": "50%", "cy": "45%", "r": "60%"}).items())
        return '<radialGradient id="%s" %s>%s</radialGradient>' % (gid, a, st)
    a = " ".join('%s="%s"' % (k, v) for k, v in (kw or {"x1": "0", "y1": "0", "x2": "0", "y2": "1"}).items())
    return '<linearGradient id="%s" %s>%s</linearGradient>' % (gid, a, st)


def shine(x, y, rx=4, ry=2.5, rot=-30):
    return '<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="#fff" opacity=".75" transform="rotate(%s %s %s)"/>' % (x, y, rx, ry, rot, x, y)


SPRITES = {
    # Thorium Brotherhood: a little anvil throwing sparks (pet), a smithing hammer (tap)
    "gm_anvil": grad("g", [("0", "#8d8a94"), ("1", "#4a4652")])
        + P("M 6 22 L 50 22 C 56 22 60 25 60 28 L 44 31 L 41 40 L 48 50 L 16 50 L 23 40 L 20 31 L 12 30 C 5 29 3 24 6 22 Z", "url(#g)", 3)
        + '<path d="M 11 25.5 L 46 25.5" stroke="#c9c6d0" stroke-width="2.4" stroke-linecap="round"/>'
        + P("M 12 50 L 52 50 L 52 57 L 12 57 Z", "#5a3a20", 3)
        + P(star(4, 8, 2.4, 44, 11), "#ffb43a", 2) + P(star(4, 5.5, 1.8, 30, 8), "#fff1a8", 1.6) + P(star(4, 4.5, 1.5, 56, 16), "#ff7a2a", 1.4),
    "gm_hammer": grad("g", [("0", "#b9b6c2"), ("1", "#5a5662")])
        + P("M 30 26 L 36 26 L 38 60 L 28 60 Z", "#b07a44", 3)
        + '<path d="M 31.5 30 L 32.5 56" stroke="#d9a868" stroke-width="2" stroke-linecap="round"/>'
        + P("M 8 10 L 50 10 C 56 10 58 14 58 18 L 58 22 C 58 26 56 28 50 28 L 8 28 C 6 28 6 26 6 24 L 6 14 C 6 12 6 10 8 10 Z", "url(#g)", 3)
        + '<path d="M 12 15 L 48 15" stroke="#e6e4ec" stroke-width="2.4" stroke-linecap="round"/>'
        + P(star(4, 6, 1.8, 56, 40), "#ffd24a", 1.6),
    # The Silken Thread: a tumbling thread spool (pet), a silver needle with its thread (tap)
    "gm_spool": grad("g", [("0", "#c9a8ff"), ("1", "#7a4bc4")], x1="0", y1="0", x2="1", y2="0")
        + P("M 12 8 L 52 8 L 48 16 L 16 16 Z", "#c99a62", 3)
        + P("M 18 16 L 46 16 L 46 48 L 18 48 Z", "url(#g)", 3)
        + "".join('<path d="M 18 %s L 46 %s" stroke="#5c3399" stroke-width="1.8" opacity=".6"/>' % (y - 3, y) for y in (23, 30, 37, 44))
        + P("M 12 56 L 52 56 L 48 48 L 16 48 Z", "#c99a62", 3)
        + '<path d="M 46 36 C 56 38 60 48 54 56 C 50 60 46 58 48 54" stroke="%s" stroke-width="3" fill="none" stroke-linecap="round"/>' % INK
        + '<path d="M 46 36 C 56 38 60 48 54 56 C 50 60 46 58 48 54" stroke="#c9a8ff" stroke-width="1.6" fill="none" stroke-linecap="round"/>'
        + shine(24, 26, 2, 6, 0),
    "gm_needle": grad("g", [("0", "#ffffff"), ("1", "#aeb4c2")], x1="0", y1="0", x2="1", y2="1")
        + P("M 46 6 C 52 4 58 10 56 16 L 18 58 L 12 56 L 10 50 Z", "url(#g)", 3)
        + '<ellipse cx="49" cy="12" rx="2.4" ry="4.6" fill="%s" transform="rotate(45 49 12)"/>' % INK
        + '<path d="M 49 12 C 36 4 18 10 14 22 C 10 34 26 38 30 30" stroke="%s" stroke-width="4" fill="none" stroke-linecap="round"/>' % INK
        + '<path d="M 49 12 C 36 4 18 10 14 22 C 10 34 26 38 30 30" stroke="#a46bf0" stroke-width="2.2" fill="none" stroke-linecap="round"/>',
    # The Hide and Hunt Lodge: little muddy paw prints with a leaf (pet), a flint arrowhead (tap)
    "gm_tracks": CI(26, 40, 11, "#8a5a32", 3) + CI(12, 28, 5.2, "#8a5a32", 2.4) + CI(20, 19, 5.2, "#8a5a32", 2.4)
        + CI(32, 19, 5.2, "#8a5a32", 2.4) + CI(40, 28, 5.2, "#8a5a32", 2.4)
        + '<ellipse cx="23" cy="37" rx="4" ry="2.4" fill="#c08a5a" opacity=".9"/>'
        + P("M 40 60 C 40 46 50 38 62 38 C 62 50 54 60 40 60 Z", "#5ea84a", 2.6)
        + '<path d="M 42 58 L 58 42" stroke="%s" stroke-width="1.8"/>' % INK,
    "gm_arrowhead": grad("g", [("0", "#d6d3cc"), ("1", "#7d786e")], x1="0", y1="0", x2="1", y2="1")
        + P("M 28 34 L 32 38 L 12 58 L 6 58 L 6 52 Z", "#9a6a3c", 3)
        + P("M 58 6 L 48 34 L 40 30 L 34 24 L 30 16 Z", "url(#g)", 3)
        + '<path d="M 52 12 L 41 26" stroke="#f2f0ea" stroke-width="2" stroke-linecap="round"/>'
        + P("M 30 28 L 38 36 L 33 41 L 25 33 Z", "#3f7a3a", 2.4)
        + P("M 8 50 L 2 48 L 4 54 L 10 56 Z M 14 56 L 12 62 L 18 60 L 20 54 Z", "#e8c890", 2),
}


def render(work, items, size):
    for name, (body, vb) in items.items():
        open(os.path.join(work, name + ".svg"), "w").write(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d"><defs></defs>%s</svg>' % (vb, vb, body))
    env = dict(os.environ)
    env.setdefault("NODE_PATH", "/opt/node22/lib/node_modules")
    subprocess.check_call(["node", os.path.join(HERE, "render_svg.js"), work, str(size)], env=env)


def main():
    work = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
    preview = sys.argv[2] if len(sys.argv) > 2 else None
    os.makedirs(work, exist_ok=True)
    big = os.path.join(work, "banners"); small = os.path.join(work, "sprites")
    os.makedirs(big, exist_ok=True); os.makedirs(small, exist_ok=True)
    render(big, {"fx_gm_banner_" + k: (banner(k), 256) for k in GUILDS}, 256)
    render(small, {k: (v, 64) for k, v in SPRITES.items()}, 64)
    out_v = os.path.join(ROOT, "Art", "v")
    for k in GUILDS:
        im = Image.open(os.path.join(big, "fx_gm_banner_" + k + ".png")).convert("RGBA")
        write_tga(im, os.path.join(ROOT, "Art", "fx_gm_banner_" + k + ".tga"))
    for name in SPRITES:
        write_tga(Image.open(os.path.join(small, name + ".png")).convert("RGBA"), os.path.join(out_v, "t_" + name + ".tga"))
    if preview:
        sheet = Image.new("RGBA", (256 * 3 + 64 * 6 + 40, 256), (60, 70, 90, 255))
        for i, k in enumerate(GUILDS):
            sheet.alpha_composite(Image.open(os.path.join(big, "fx_gm_banner_" + k + ".png")).convert("RGBA"), (i * 256, 0))
        for i, name in enumerate(SPRITES):
            sheet.alpha_composite(Image.open(os.path.join(small, name + ".png")).convert("RGBA"), (768 + 20 + i * 64, 96))
        sheet.save(preview)
    print("guild art: %d banners, %d sprites" % (len(GUILDS), len(SPRITES)))


if __name__ == "__main__":
    main()
