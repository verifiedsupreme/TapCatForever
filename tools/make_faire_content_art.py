"""The Darkmoon Faire's prize looks (FaireContent.lua): each deck's Darkmoon Card cosmetic from Professor
Paleo's turn-in, the Tarot Halo of a full Gilded deck, and the Twisting Nether Veil (a featured Legendary).
Flat sticker style with the dark ink outline of the other effects.

  Art/fx_faire_maelstrom.tga  256x256 back effect (Elementals: Maelstrom): storm clouds turning round the
                              cat with forks of lightning and spray. Full colour.
  Art/fx_faire_nether.tga     256x256 back effect (Portals: Twisting Nether): a purple swirl of nether
                              behind the cat, its arms full of little stars. Full colour.
  Art/fx_faire_halo.tga       256x256 back effect (a full Gilded deck): a ring of eight tarot cards. Pale, so
                              each deck's halo tints it in the deck's colour.
  Art/fx_faire_veil.tga       256x256 back effect (the Twisting Nether Veil): an arch of nether ribbons in
                              violet and green behind the cat, with stars caught in it. Full colour.
  Art/v/t_faire_whelp.tga     64x64 pet effect sprite (Beasts: Blue Dragon): a tiny blue whelp.
  Art/v/t_faire_heroism.tga   64x64 tap effect sprite (Warlords: Heroism): a golden burst.

The cat covers the middle of the 256 effect square (about x 25-230, y 50-230), so back effects show
round its edge.

usage: python3 tools/make_faire_content_art.py [work_dir] [preview.png]
"""
import math, os, random, subprocess, sys, tempfile
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_art import write_tga

INK = "#3b2620"
ROOT = os.path.dirname(HERE)


def P(d, fill, w=4, extra=""):
    return '<path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round" stroke-linecap="round" %s/>' % (d, fill, INK, w, extra)


def LN(d, col=INK, w=3, op=1):
    return '<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linejoin="round" stroke-linecap="round" opacity="%s"/>' % (d, col, w, op)


def CI(x, y, r, fill, w=3, extra=""):
    return '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="%s" stroke-width="%s" %s/>' % (x, y, r, fill, INK, w, extra)


def BLUR(s, sd, gid):
    return ('<defs><filter id="%s" x="-50%%" y="-50%%" width="200%%" height="200%%"><feGaussianBlur stdDeviation="%s"/></filter></defs>'
            '<g filter="url(#%s)">%s</g>') % (gid, sd, gid, s)


def star4(x, y, r, fill="#ffffff", ink=2, thin=0.3):
    t = r * thin
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
        x, y - r, x + t, y - t, x + r, y, x + t, y + t, x, y + r, x - t, y + t, x - r, y, x - t, y - t, x, y - r)
    return P(d, fill, ink)


def rot(x, y, ang, s, sc=1.0):
    return '<g transform="translate(%.1f %.1f) rotate(%.1f) scale(%.3f)">%s</g>' % (x, y, ang, sc, s)


def spiral(cx, cy, r0, r1, a0, turns, n=40):
    pts = []
    for i in range(n + 1):
        t = i / float(n)
        a = a0 + turns * 2 * math.pi * t
        r = r0 + (r1 - r0) * t
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


def arm(cx, cy, r0, r1, a0, turns, w0, w1):
    """a tapering swirl arm: a closed band along a spiral, w0 wide at r0 and w1 at r1"""
    n = 36
    left, right = [], []
    for i in range(n + 1):
        t = i / float(n)
        a = a0 + turns * 2 * math.pi * t
        r = r0 + (r1 - r0) * t
        w = (w0 + (w1 - w0) * t) / 2
        left.append((cx + math.cos(a) * (r - w), cy + math.sin(a) * (r - w)))
        right.append((cx + math.cos(a) * (r + w), cy + math.sin(a) * (r + w)))
    pts = left + right[::-1]
    return "M " + " L ".join("%.1f %.1f" % p for p in pts) + " Z"


# ---------------------------------------------------------------- Maelstrom: storm clouds and lightning
def bolt(x, y, ang, L, col="#e9fffb"):
    pts = [(0, 0), (L * 0.18, L * 0.3), (L * 0.02, L * 0.34), (L * 0.22, L * 0.7), (L * 0.06, L * 0.64), (L * 0.2, L)]
    d = "M " + " L ".join("%.1f %.1f" % p for p in pts)
    s = '<path d="%s" fill="none" stroke="%s" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"/>' % (d, INK)
    s += '<path d="%s" fill="none" stroke="%s" stroke-width="3.6" stroke-linejoin="round" stroke-linecap="round"/>' % (d, col)
    return rot(x, y, ang, s)


def cloud(x, y, sc, col, col2):
    s = ""
    for dx, dy, r in ((-14, 2, 11), (0, -6, 14), (15, 1, 11), (6, 8, 9), (-6, 8, 9)):
        s += CI(dx, dy, r, col, 3.2)
    for dx, dy, r in ((-14, 2, 11), (0, -6, 14), (15, 1, 11), (6, 8, 9), (-6, 8, 9)):
        s += CI(dx, dy, r - 1.6, col, 0)
    s += '<path d="M -16 -2 Q -6 -12 6 -10" fill="none" stroke="%s" stroke-width="2.6" stroke-linecap="round" opacity=".9"/>' % col2
    return rot(x, y, 0, s, sc)


def maelstrom():
    s = BLUR('<circle cx="128" cy="128" r="104" fill="none" stroke="#3fd6bf" stroke-width="18" opacity=".55"/>', 8, "mb")
    # three swirling water arms
    for k in range(3):
        a0 = k * 2 * math.pi / 3
        s += P(arm(128, 128, 86, 110, a0, 0.3, 8, 18), "#2fa59a", 3)
        s += '<path d="%s" fill="#8ff0e2" opacity=".55"/>' % arm(128, 128, 88, 107, a0 + 0.06, 0.26, 2, 6)
    # storm clouds riding the ring, forks of lightning between them, spray
    for k in range(4):
        a = math.radians(45 + k * 90)
        s += cloud(128 + math.cos(a) * 100, 128 + math.sin(a) * 100, 0.95, "#6f8aa6", "#c9dbeb")
        b = math.radians(k * 90)
        s += bolt(128 + math.cos(b) * 86, 128 + math.sin(b) * 86, math.degrees(b) - 90 - 30, 26)
    rnd = random.Random(7)
    for i in range(14):
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(92, 114)
        s += CI(128 + math.cos(a) * r, 128 + math.sin(a) * r, rnd.uniform(1.6, 3), "#d8fff8", 1.4)
    return s


# ---------------------------------------------------------------- Twisting Nether: a purple swirl
def nether():
    s = BLUR('<circle cx="128" cy="128" r="96" fill="#7a2fd0" opacity=".55"/>', 12, "nb")
    cols = ("#5b2a9c", "#8a4fd0", "#b47cf0")
    for k in range(5):
        a0 = k * 2 * math.pi / 5
        s += P(arm(128, 128, 30, 106, a0, 0.55, 10, 22), cols[k % 3], 3)
        s += '<path d="%s" fill="#e3c8ff" opacity=".45"/>' % arm(128, 128, 40, 102, a0 + 0.08, 0.5, 2, 6)
    rnd = random.Random(11)
    for i in range(18):
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(70, 112)
        x, y = 128 + math.cos(a) * r, 128 + math.sin(a) * r
        s += star4(x, y, rnd.uniform(3, 6), "#ffffff", 1.4) if i % 3 == 0 else CI(x, y, rnd.uniform(1.2, 2.2), "#f4e8ff", 0)
    return s


# ---------------------------------------------------------------- Tarot Halo: a ring of eight cards (pale, tinted)
def card(w=26, h=38):
    s = '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="4" fill="#e9e9ef" stroke="%s" stroke-width="3.4"/>' % (-w / 2, -h / 2, w, h, INK)
    s += '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="2" fill="#ffffff" stroke="%s" stroke-width="1.4" opacity=".95"/>' % (-w / 2 + 3.5, -h / 2 + 3.5, w - 7, h - 7, "#9a9aa6")
    s += star4(0, -2, 7.5, "#d8d8e2", 1.6)
    s += CI(0, h * 0.3, 2, "#b8b8c4", 0)
    return s


def halo():
    s = BLUR('<circle cx="128" cy="128" r="104" fill="none" stroke="#ffffff" stroke-width="14" opacity=".6"/>', 7, "hb")
    s += '<circle cx="128" cy="128" r="104" fill="none" stroke="%s" stroke-width="6"/>' % INK
    s += '<circle cx="128" cy="128" r="104" fill="none" stroke="#f4f4f8" stroke-width="3"/>'
    for k in range(8):
        a = math.radians(k * 45 - 90)
        x, y = 128 + math.cos(a) * 104, 128 + math.sin(a) * 104
        s += rot(x, y, k * 45, card())
        b = math.radians(k * 45 - 67.5)
        s += star4(128 + math.cos(b) * 104, 128 + math.sin(b) * 104, 5, "#ffffff", 1.6)
    return s


# ---------------------------------------------------------------- the Twisting Nether Veil: an arch of ribbons
def veil():
    s = BLUR('<path d="M 14 240 L 14 110 Q 14 8 128 8 Q 242 8 242 110 L 242 240" fill="none" stroke="#9a4aff" stroke-width="30" opacity=".55"/>', 10, "vb")
    s += ('<defs><radialGradient id="vg" cx="50%" cy="55%" r="55%"><stop offset="0" stop-color="#2fd08a" stop-opacity=".55"/>'
          '<stop offset=".55" stop-color="#7a3fd0" stop-opacity=".5"/><stop offset="1" stop-color="#3a1670" stop-opacity=".2"/></radialGradient></defs>')
    s += '<path d="M 22 244 L 22 116 Q 22 12 128 12 Q 234 12 234 116 L 234 244 Z" fill="url(#vg)"/>'
    rnd0 = random.Random(3)
    for i in range(16):
        x, y = rnd0.uniform(36, 220), rnd0.uniform(30, 236)
        s += CI(x, y, rnd0.uniform(1, 2.2), "#f0e4ff", 0, 'opacity=".8"')
    ribbons = (("#4a1d86", 0, 22), ("#7a3fd0", 9, 16), ("#3fbf7a", 17, 10), ("#b47cf0", 23, 6))
    for col, inset, w in ribbons:
        r = 116 - inset
        top = 118 - r
        d = "M %d 244 L %d 116 Q %d %d 128 %d Q %d %d %d 116 L %d 244" % (
            128 - r, 128 - r, 128 - r, top, top, 128 + r, top, 128 + r, 128 + r)
        s += '<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round"/>' % (d, INK, w + 6)
        s += '<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round"/>' % (d, col, w)
    # little waves along the ribbons and stars caught in them
    for k in range(9):
        a = math.radians(180 + k * 22.5)
        x, y = 128 + math.cos(a) * 104, 116 + math.sin(a) * 104
        s += '<path d="M %.1f %.1f q 5 -4 10 0" fill="none" stroke="#d9fff0" stroke-width="2" opacity=".8" transform="rotate(%.1f %.1f %.1f)"/>' % (x - 5, y, k * 22.5 - 90, x, y)
    rnd = random.Random(5)
    for i in range(12):
        side = -1 if i % 2 else 1
        x = 128 + side * rnd.uniform(92, 118)
        y = rnd.uniform(110, 236)
        s += star4(x, y, rnd.uniform(3.5, 6.5), "#ffffff" if i % 3 else "#c9ffe0", 1.5)
    for k in range(5):
        a = math.radians(200 + k * 35)
        s += star4(128 + math.cos(a) * 108, 116 + math.sin(a) * 108, 6, "#ffffff", 1.6)
    return s


# ---------------------------------------------------------------- 64x64 sprites
def whelp():
    s = ""
    # wings behind, body, belly, head, little horns, eyes, tail
    s += P("M 30 30 Q 14 10 4 20 Q 12 22 10 30 Q 18 28 20 36 Z", "#7ab8ff", 2.6)
    s += P("M 36 28 Q 46 4 60 12 Q 52 16 54 24 Q 46 22 44 32 Z", "#7ab8ff", 2.6)
    s += P("M 22 46 Q 10 54 6 48 Q 12 46 14 40 Z", "#3d7be0", 2.4)
    s += P("M 18 40 Q 16 26 30 24 Q 44 24 44 38 Q 42 52 30 52 Q 18 52 18 40 Z", "#4d94ff", 3)
    s += P("M 25 38 Q 30 32 36 38 Q 36 48 30 48 Q 24 48 25 38 Z", "#cfe6ff", 2)
    s += P("M 30 24 Q 28 10 40 8 Q 52 8 52 18 Q 52 28 40 28 Q 32 28 30 24 Z", "#4d94ff", 3)
    s += P("M 36 9 L 33 2 L 40 7 Z", "#fff3dc", 1.8) + P("M 45 8 L 46 1 L 50 8 Z", "#fff3dc", 1.8)
    s += CI(42, 16, 3.2, "#ffffff", 1.6) + CI(43, 16.5, 1.6, INK, 0) + CI(43.6, 15.6, 0.6, "#ffffff", 0)
    s += '<path d="M 47 22 Q 49 23 51 22" fill="none" stroke="%s" stroke-width="1.6" stroke-linecap="round"/>' % INK
    s += CI(50, 18, 1.2, "#ff9fb0", 0)
    return s


def heroism():
    pts = []
    for i in range(16):
        a = math.radians(i * 22.5 - 90)
        r = 29 if i % 2 == 0 else 13
        pts.append("%.1f %.1f" % (32 + math.cos(a) * r, 32 + math.sin(a) * r))
    s = BLUR('<circle cx="32" cy="32" r="18" fill="#ffcf4a"/>', 4, "hg")
    s += P("M " + " L ".join(pts) + " Z", "#ffb83a", 2.6)
    s += CI(32, 32, 11, "#ffe08a", 2.2) + CI(32, 32, 6, "#fffbe6", 0)
    s += star4(32, 32, 5, "#ffffff", 0, 0.3)
    return s


BIG = {"fx_faire_maelstrom": maelstrom, "fx_faire_nether": nether, "fx_faire_halo": halo, "fx_faire_veil": veil}
SPRITES = {"faire_whelp": whelp, "faire_heroism": heroism}


def render(work, items, size):
    for name, body in items.items():
        open(os.path.join(work, name + ".svg"), "w").write(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d">%s</svg>' % (size, size, body))
    env = dict(os.environ)
    env.setdefault("NODE_PATH", "/opt/node22/lib/node_modules")
    subprocess.check_call(["node", os.path.join(HERE, "render_svg.js"), work, str(size)], env=env)


def main():
    work = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
    preview = sys.argv[2] if len(sys.argv) > 2 else None
    big, small = os.path.join(work, "big"), os.path.join(work, "small")
    os.makedirs(big, exist_ok=True); os.makedirs(small, exist_ok=True)
    render(big, {k: f() for k, f in BIG.items()}, 256)
    render(small, {k: f() for k, f in SPRITES.items()}, 64)
    for k in BIG:
        write_tga(Image.open(os.path.join(big, k + ".png")).convert("RGBA"), os.path.join(ROOT, "Art", k + ".tga"))
    for k in SPRITES:
        write_tga(Image.open(os.path.join(small, k + ".png")).convert("RGBA"), os.path.join(ROOT, "Art", "v", "t_" + k + ".tga"))
    if preview:
        sheet = Image.new("RGBA", (256 * len(BIG) + 64 * len(SPRITES) + 40, 256), (40, 32, 56, 255))
        for i, k in enumerate(BIG):
            sheet.alpha_composite(Image.open(os.path.join(big, k + ".png")).convert("RGBA"), (i * 256, 0))
        for i, k in enumerate(SPRITES):
            sheet.alpha_composite(Image.open(os.path.join(small, k + ".png")).convert("RGBA"), (256 * len(BIG) + 20 + i * 64, 96))
        sheet.save(preview)
    print("faire content art: %d effects, %d sprites" % (len(BIG), len(SPRITES)))


if __name__ == "__main__":
    main()
