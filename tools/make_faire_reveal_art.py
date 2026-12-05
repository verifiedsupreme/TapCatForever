"""Faire reveal art (FaireReveal.lua): Sayge's cards as they are dealt, glow, flip and land. Polished cartoon
style with the dark ink outline of the other Faire art (tools/make_faire_bounty_art.py).

Every card texture is 128x256 with the card drawn in the top 128x192 (a 2:3 card); FaireReveal.lua shows
it with SetTexCoord(0, 1, 0, 0.75), so nothing is stretched.

  Art/faire/card_back.tga   128x256  the back's pattern in light greys, tinted by the chosen card back
  Art/faire/card_trim.tga   128x256  the back's gold border, corner stars and Sayge's eye (never tinted)
  Art/faire/card_face.tga   128x256  the face: warm parchment with a soft inner shade
  Art/faire/card_frame.tga  128x256  the face's ornate border, emblem window and name banner in white,
                                     tinted by the deck's colour (or the rarity colour for a Faire Prize)
  Art/faire/card_glow.tga   128x256  a soft rounded glow around a card (the honest tell), white
  Art/faire/shimmer.tga     256x64   a Gilded card's foil sweep: one bright diagonal band in the middle
  Art/faire/tag.tga         64x16    a small ribbon for NEW / GILDED / Spare, white (tinted)
  Art/faire/jar.tga         64x64    a glass tally jar for the Haul (outline, glass and lid)
  Art/faire/jar_fill.tga    64x64    what is inside the jar, white (tinted by rarity)

usage: python3 tools/make_faire_reveal_art.py [work_dir] [preview.png]
"""
import math, os, subprocess, sys, tempfile
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_art import write_tga

INK = "#2e1d26"
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "Art", "faire")
GOLD, GOLD2, GOLD3 = "#ffcf4a", "#c98a1c", "#fff1a8"
W, H = 128, 192          # the card inside its 128x256 texture


def P(d, fill, w=3, extra=""):
    return '<path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round" stroke-linecap="round" %s/>' % (d, fill, INK, w, extra)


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


def rrect(x, y, w, h, r):
    return "M %s %s H %s A %s %s 0 0 1 %s %s V %s A %s %s 0 0 1 %s %s H %s A %s %s 0 0 1 %s %s V %s A %s %s 0 0 1 %s %s Z" % (
        x + r, y, x + w - r, r, r, x + w, y + r, y + h - r, r, r, x + w - r, y + h, x + r, r, r, x, y + h - r, y + r, r, r, x + r, y)


CARD = rrect(3, 3, W - 6, H - 6, 11)


# ---------------------------------------------------------------- the back (tinted pattern + gold trim)
def card_back():
    d = "<defs>" + grad("bk", [(0, "#f2f2f2"), (0.5, "#d4d4d4"), (1, "#b8b8b8")]) + \
        '<clipPath id="cb"><path d="%s"/></clipPath></defs>' % CARD
    s = d + P(CARD, "url(#bk)", 0)
    # a diamond lattice with little dots where the lines cross
    lat = ""
    for k in range(-12, 14):
        x = k * 16
        lat += '<path d="M %d 0 L %d %d" stroke="#ffffff" stroke-width="2.2" opacity="0.75"/>' % (x, x + H, H)
        lat += '<path d="M %d 0 L %d %d" stroke="#ffffff" stroke-width="2.2" opacity="0.75"/>' % (x, x - H, H)
    for i in range(-1, 10):
        for j in range(-1, 14):
            cx, cy = i * 16 + (8 if j % 2 else 0), j * 16
            lat += '<circle cx="%d" cy="%d" r="2.2" fill="#8c8c8c" opacity="0.8"/>' % (cx, cy)
    s += '<g clip-path="url(#cb)">%s</g>' % lat
    # darker centre medallion so the eye stands out
    s += '<ellipse cx="64" cy="96" rx="40" ry="44" fill="#7a7a7a" opacity="0.85"/>'
    s += '<ellipse cx="64" cy="96" rx="34" ry="38" fill="#5c5c5c" opacity="0.9"/>'
    return s


def card_trim():
    d = "<defs>" + grad("tg", [(0, GOLD3), (0.5, GOLD), (1, GOLD2)]) + "</defs>"
    s = d
    # the ink outline of the card, a gold border line and a thin inner line
    s += '<path d="%s" fill="none" stroke="%s" stroke-width="4"/>' % (CARD, INK)
    s += '<path d="%s" fill="none" stroke="url(#tg)" stroke-width="3.2"/>' % rrect(9, 9, W - 18, H - 18, 7)
    s += '<path d="%s" fill="none" stroke="%s" stroke-width="1.2" opacity="0.8"/>' % (rrect(14, 14, W - 28, H - 28, 5), GOLD3)
    # corner stars
    for cx, cy in ((20, 20), (W - 20, 20), (20, H - 20), (W - 20, H - 20)):
        s += P(star(4, 6.5, 2.2, cx, cy), "url(#tg)", 1.4)
    # the medallion ring, a crescent moon and Sayge's eye
    s += '<ellipse cx="64" cy="96" rx="36" ry="40" fill="none" stroke="url(#tg)" stroke-width="3.4"/>'
    s += '<ellipse cx="64" cy="96" rx="36" ry="40" fill="none" stroke="%s" stroke-width="1" opacity="0.6"/>' % INK
    s += P("M 52 66 C 40 70 40 86 52 90 C 46 84 46 72 52 66 Z", "url(#tg)", 1.6)
    s += P("M 38 104 C 48 90 80 90 90 104 C 80 118 48 118 38 104 Z", "#fff6dc", 2.4)
    s += '<circle cx="64" cy="104" r="9" fill="url(#tg)" stroke="%s" stroke-width="2"/>' % INK
    s += '<circle cx="64" cy="104" r="3.6" fill="%s"/>' % INK
    s += '<circle cx="61" cy="101" r="1.6" fill="#ffffff"/>'
    for cx, cy, r in ((80, 76, 4.5), (86, 86, 2.6), (44, 128, 3.2), (84, 126, 4)):
        s += P(star(4, r, r * 0.34, cx, cy), GOLD3, 0.9)
    # the little Darkmoon tent peak at the top and a ticket stub at the bottom
    s += P("M 54 30 L 64 20 L 74 30 Z", "url(#tg)", 1.6)
    s += P("M 50 160 L 78 160 L 78 172 L 50 172 Z", "url(#tg)", 1.6)
    s += '<path d="M 56 166 H 72" stroke="%s" stroke-width="1.4" stroke-dasharray="2 2"/>' % INK
    return s


# ---------------------------------------------------------------- the face (parchment + tintable frame)
def card_face():
    d = "<defs>" + grad("pf", [(0, "#fff7e2"), (0.55, "#f6e7c4"), (1, "#e9d3a4")]) + \
        '<radialGradient id="ps" cx="0.5" cy="0.45" r="0.65"><stop offset="0.6" stop-color="#000" stop-opacity="0"/>' \
        '<stop offset="1" stop-color="#5a3b1a" stop-opacity="0.28"/></radialGradient></defs>'
    s = d + P(CARD, "url(#pf)", 0) + '<path d="%s" fill="url(#ps)"/>' % CARD
    # a few soft fibres
    for y in (40, 62, 128, 150):
        s += '<path d="M 18 %d C 44 %d 84 %d 110 %d" stroke="#d9c08a" stroke-width="1" opacity="0.45" fill="none"/>' % (y, y - 3, y + 3, y)
    return s


def card_frame():
    s = '<defs><linearGradient id="fw" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/>' \
        '<stop offset="1" stop-color="#cfcfcf"/></linearGradient></defs>'
    # outer border band (white, tinted in game), ink edges
    band = CARD + " " + rrect(11, 11, W - 22, H - 22, 7)
    s += '<path d="%s" fill="url(#fw)" fill-rule="evenodd" stroke="%s" stroke-width="2.4"/>' % (band, INK)
    s += '<path d="%s" fill="none" stroke="#ffffff" stroke-width="1" opacity="0.9"/>' % rrect(6, 6, W - 12, H - 12, 9)
    # the emblem window (x 26..102, y 30..106) with a bezel
    win = rrect(26, 30, 76, 76, 10)
    s += '<path d="%s %s" fill="url(#fw)" fill-rule="evenodd" stroke="%s" stroke-width="2.2"/>' % (rrect(20, 24, 88, 88, 14), win, INK)
    # corner flourishes
    for cx, cy in ((22, 120), (W - 22, 120)):
        s += P(star(4, 5, 1.8, cx, cy), "#ffffff", 1.2)
    # the name banner with folded ends
    s += P("M 12 136 L 22 132 L 106 132 L 116 136 L 116 160 L 106 164 L 22 164 L 12 160 Z", "url(#fw)", 2.2)
    s += P("M 12 136 L 4 140 L 10 148 L 4 156 L 12 160 Z", "#bdbdbd", 1.8) + P("M 116 136 L 124 140 L 118 148 L 124 156 L 116 160 Z", "#bdbdbd", 1.8)
    # the rarity gem seat at the top centre
    s += '<circle cx="64" cy="14" r="7" fill="#ffffff" stroke="%s" stroke-width="2"/>' % INK
    return s


def card_glow():
    # a soft halo filling the whole 128x192: brightest at the card's edge, fading out both ways
    s = '<defs><filter id="bl" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="9"/></filter></defs>'
    s += '<path d="%s" fill="none" stroke="#ffffff" stroke-width="22" filter="url(#bl)" opacity="0.95"/>' % rrect(24, 24, W - 48, H - 48, 14)
    s += '<path d="%s" fill="#ffffff" filter="url(#bl)" opacity="0.35"/>' % rrect(30, 30, W - 60, H - 60, 12)
    return s


def shimmer():
    s = '<defs><linearGradient id="sh" x1="0" y1="0" x2="1" y2="0">' \
        '<stop offset="0" stop-color="#ffffff" stop-opacity="0"/><stop offset="0.5" stop-color="#fff6c8" stop-opacity="0.95"/>' \
        '<stop offset="1" stop-color="#ffffff" stop-opacity="0"/></linearGradient></defs>'
    s += '<path d="M 112 0 L 140 0 L 120 64 L 92 64 Z" fill="url(#sh)"/>'
    s += '<path d="M 146 0 L 152 0 L 132 64 L 126 64 Z" fill="#ffffff" opacity="0.55"/>'
    return s


def tag():
    s = P("M 6 2 L 58 2 L 62 8 L 58 14 L 6 14 L 2 8 Z", "#ffffff", 1.6)
    s += '<path d="M 8 4.5 L 56 4.5" stroke="#ffffff" stroke-width="1" opacity="0.6"/>'
    return s


def jar():
    d = "<defs>" + grad("gl", [(0, "#ffffff"), (1, "#cfe6ff")], "1", "0") + grad("lid", [(0, GOLD3), (1, GOLD2)]) + "</defs>"
    s = d
    body = "M 16 18 C 10 22 10 30 10 36 L 10 52 C 10 58 16 61 32 61 C 48 61 54 58 54 52 L 54 36 C 54 30 54 22 48 18 Z"
    s += '<path d="%s" fill="url(#gl)" opacity="0.28" stroke="%s" stroke-width="3"/>' % (body, INK)
    s += '<path d="M 16 26 C 14 34 14 46 16 54" stroke="#ffffff" stroke-width="3" opacity="0.85" fill="none" stroke-linecap="round"/>'
    s += P("M 14 9 L 50 9 L 50 18 L 14 18 Z", "url(#lid)", 2.6)
    s += '<path d="M 18 13.5 H 46" stroke="%s" stroke-width="1.2" opacity="0.5"/>' % INK
    return s


def jar_fill():
    return '<path d="M 13 34 C 22 30 42 38 51 33 L 51 52 C 51 56 46 58 32 58 C 18 58 13 56 13 52 Z" fill="#ffffff"/>' \
           '<circle cx="24" cy="44" r="3" fill="#ffffff" opacity="0.6"/><circle cx="38" cy="50" r="2" fill="#ffffff" opacity="0.6"/>'


def in_card(body):
    """a card drawing (128x192) placed in its 128x256 texture"""
    return body


ITEMS = [
    ("card_back", card_back, 128, 256), ("card_trim", card_trim, 128, 256), ("card_face", card_face, 128, 256),
    ("card_frame", card_frame, 128, 256), ("card_glow", card_glow, 128, 256),
    ("shimmer", shimmer, 256, 64), ("tag", tag, 64, 16), ("jar", jar, 64, 64), ("jar_fill", jar_fill, 64, 64),
]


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
        sheet = Image.new("RGBA", (1100, 300), (40, 30, 50, 255))
        x = 10
        # the back as the game shows it: the pattern tinted Darkmoon purple, the trim on top
        back = out["card_back"].copy()
        px = back.load()
        for yy in range(back.height):
            for xx in range(back.width):
                r, g, b, a = px[xx, yy]
                px[xx, yy] = (int(r * 0.45), int(g * 0.20), int(b * 0.65), a)
        back.alpha_composite(out["card_trim"])
        face = out["card_face"].copy()
        fr = out["card_frame"].copy()
        px = fr.load()
        for yy in range(fr.height):
            for xx in range(fr.width):
                r, g, b, a = px[xx, yy]
                px[xx, yy] = (int(r * 0.30), int(g * 0.58), int(b * 1.0), a)
        face.alpha_composite(fr)
        for im in (back, face, out["card_glow"], out["card_back"], out["card_trim"], out["card_frame"]):
            sheet.alpha_composite(im.crop((0, 0, 128, 192)), (x, 10))
            x += 140
        sheet.alpha_composite(out["shimmer"], (10, 220))
        sheet.alpha_composite(out["tag"].resize((128, 32)), (280, 230))
        sheet.alpha_composite(out["jar"], (430, 220))
        sheet.alpha_composite(out["jar_fill"], (500, 220))
        sheet.save(preview)


if __name__ == "__main__":
    main()
