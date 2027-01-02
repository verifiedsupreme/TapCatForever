#!/usr/bin/env python3
"""Art for the Forged look's game pages (Skin_forged_games.lua): the Casino's stage behind the slot machine, the
blackjack and Solitaire tables in gunmetal with a thin gold inlay, the death roll arena's number plate and "?"
badge, and the Darkmoon Faire side's button faces and counter pill. The game art itself (cards, reels, pieces,
the carnival, the mine) is not touched. Writes Art/skin/forged/games/*.tga (power-of-two, 32-bit RLE, top-left).
Flat shapes and smooth gradients only, so the files stay small.
usage: python3 tools/make_skin_forged_games_art.py"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_art import write_tga
OUT = os.path.join(HERE, "..", "Art", "skin", "forged", "games")
FONTS = os.path.join(HERE, "..", "Fonts")
os.makedirs(OUT, exist_ok=True)

GOLD = (0.784, 0.635, 0.353)
GOLD_HI = (0.93, 0.80, 0.52)
LINE = (0.27, 0.28, 0.31)

def save(a, name):
    h, w = a.shape[:2]
    assert w & (w - 1) == 0 and h & (h - 1) == 0 and max(w, h) <= 1024, (name, a.shape)
    # quantise a little (7 bits a channel) so the RLE runs stay long on the gradients
    q = np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8)
    q[..., 0:3] = (q[..., 0:3] // 2) * 2
    write_tga(Image.fromarray(q, "RGBA"), os.path.join(OUT, name + ".tga"))

def mask(w, h, draw, S=4):
    """an anti-aliased coverage mask: draw(d, S) on a canvas S times bigger"""
    im = Image.new("L", (w * S, h * S), 0)
    draw(ImageDraw.Draw(im), S)
    return np.asarray(im.resize((w, h), Image.LANCZOS)) / 255.0

def chamfer_poly(x0, y0, x1, y1, c):
    return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]

def paint(img, m, col, a=1.0):
    """paint colour col over img where mask m is (alpha a)"""
    k = (m * a)[..., None]
    img[..., 0:3] = img[..., 0:3] * (1 - k) + np.array(col)[None, None, :] * k

# ---------------------------------------------------------------- the Casino stage (behind the slot machine)
def room(w=512, h=256):
    y, x = np.mgrid[0:h, 0:w]
    u, v = (x + 0.5) / w, (y + 0.5) / h
    img = np.ones((h, w, 4))
    base = 0.052 + 0.022 * (1 - v)
    img[..., 0], img[..., 1], img[..., 2] = base * 1.02, base * 1.03, base * 1.16
    # a warm light from above, on the machine (which stands left of the middle)
    d = np.sqrt(((u - 0.27) / 0.42) ** 2 + ((v - 0.05) / 0.9) ** 2)
    g = np.clip(1 - d, 0, 1) ** 1.6 * 0.11
    for c in range(3): img[..., c] += g * GOLD[c]
    # the floor: a lighter gunmetal band under a thin gold line
    floor_y = 0.80
    fl = v >= floor_y
    img[fl, 0:3] = np.array([0.078, 0.080, 0.088]) + (0.02 * (1 - (v[fl] - floor_y) / (1 - floor_y)))[:, None]
    line = np.exp(-(((v - floor_y) * h) / 0.6) ** 2)
    fade = np.clip(1 - np.abs(u - 0.5) * 1.6, 0, 1) ** 0.6
    for c in range(3): img[..., c] = img[..., c] * (1 - line * fade * 0.8) + GOLD[c] * line * fade * 0.8
    # faint vertical panels on the back wall
    panel = ((x % 64) < 1) & (v < floor_y - 0.02)
    img[panel, 0:3] *= 1.35
    # a vignette
    r = np.sqrt(((u - 0.5) / 0.62) ** 2 + ((v - 0.45) / 0.78) ** 2)
    vig = np.clip((r - 0.55) / 0.6, 0, 1) ** 1.4 * 0.7
    img[..., 0:3] *= (1 - vig)[..., None]
    save(img, "room")

# ---------------------------------------------------------------- card tables: a gunmetal rim, a gold inlay, the cloth
def table(name, rim, radius, felt_col, arcs=False, w=1024, h=512):
    """rim: the rim's width, or (top, sides, bottom): the blackjack table keeps a wide rim at the top (the dealer's
    name sits on it) and a thin one at the sides and the bottom, so the bet and the buttons stay on the cloth"""
    rt, rs, rb = (rim, rim, rim) if isinstance(rim, (int, float)) else rim
    img = np.ones((h, w, 4))
    y, x = np.mgrid[0:h, 0:w]
    v = (y + 0.5) / h
    # the rim: dark gunmetal, lighter along its top, with a second darker step inside
    rimc = 0.090 + 0.035 * (1 - v)
    img[..., 0], img[..., 1], img[..., 2] = rimc * 1.0, rimc * 1.03, rimc * 1.12
    outer = mask(w, h, lambda d, S: d.rectangle([2 * S, 2 * S, (w - 2) * S, (h - 2) * S], outline=255, width=S))
    paint(img, outer, (0.19, 0.195, 0.21), 0.9)
    step = mask(w, h, lambda d, S: d.rounded_rectangle([(rs - 10) * S, (rt - 10) * S, (w - rs + 10) * S, (h - rb + 10) * S],
                                                     radius=(radius + 10) * S, fill=255))
    paint(img, step, (0.055, 0.057, 0.064), 1.0)
    # the gold inlay just outside the cloth
    inlay = mask(w, h, lambda d, S: d.rounded_rectangle([(rs - 4) * S, (rt - 4) * S, (w - rs + 4) * S, (h - rb + 4) * S],
                                                      radius=(radius + 4) * S, outline=255, width=int(1.6 * S)))
    paint(img, inlay, GOLD, 0.95)
    # the cloth
    cloth = mask(w, h, lambda d, S: d.rounded_rectangle([rs * S, rt * S, (w - rs) * S, (h - rb) * S], radius=radius * S, fill=255))
    u = (x + 0.5) / w
    r = np.sqrt(((u - 0.5) / 0.7) ** 2 + ((v - 0.45) / 0.8) ** 2)
    shade = 1.0 - 0.42 * np.clip(r, 0, 1) ** 1.5
    fc = np.stack([felt_col[0] * shade, felt_col[1] * shade, felt_col[2] * shade], -1)
    k = cloth[..., None]
    img[..., 0:3] = img[..., 0:3] * (1 - k) + fc * k
    # an inner shadow under the rim
    inner = mask(w, h, lambda d, S: d.rounded_rectangle([(rs + 1) * S, (rt + 1) * S, (w - rs - 1) * S, (h - rb - 1) * S],
                                                      radius=radius * S, outline=255, width=3 * S))
    paint(img, inner * cloth, (0, 0, 0), 0.35)
    if arcs:
        # the insurance and dealer arcs, as thin gold lines on the cloth (the blackjack table's)
        def arc(d, S):
            for (cy, ry, a) in ((-0.55, 1.18, 255), (-0.42, 1.08, 150)):
                cx, rx = w / 2, w * 0.56
                box = [(cx - rx) * S, (h * cy - h * ry + h) * S, (cx + rx) * S, (h * cy + h * ry + h) * S]
                d.arc(box, 62, 118, fill=a, width=int(1.5 * S))
        am = mask(w, h, arc)
        paint(img, am * cloth, GOLD, 0.45)
    save(img, name)

# ---------------------------------------------------------------- the death roll arena's number plate (256 x 128)
def plate(w=256, h=128):
    img = np.zeros((h, w, 4))
    c = 14
    body = mask(w, h, lambda d, S: d.polygon([(p[0] * S, p[1] * S) for p in chamfer_poly(6, 10, w - 6, h - 10, c)], fill=255))
    y = np.mgrid[0:h, 0:w][0]
    v = (y + 0.5) / h
    col = 0.085 + 0.05 * (1 - v)
    img[..., 0], img[..., 1], img[..., 2] = col, col * 1.03, col * 1.14
    img[..., 3] = body * 0.94
    edge = mask(w, h, lambda d, S: d.line([(p[0] * S, p[1] * S) for p in chamfer_poly(7, 11, w - 7, h - 11, c)] +
                                           [(chamfer_poly(7, 11, w - 7, h - 11, c)[0][0] * S, 11 * S)], fill=255, width=int(1.6 * S)))
    k = edge[..., None] * 0.95
    img[..., 0:3] = img[..., 0:3] * (1 - k) + np.array(GOLD)[None, None, :] * k
    img[..., 3] = np.maximum(img[..., 3], edge * 0.95)
    # a soft top sheen
    sheen = mask(w, h, lambda d, S: d.line([(20 * S, 14 * S), ((w - 20) * S, 14 * S)], fill=255, width=S))
    img[..., 0:3] += sheen[..., None] * 0.05
    save(img, "plate")

# ---------------------------------------------------------------- the "?" badge (64 x 64): a gold ring with a "?"
def help_badge(n=64):
    img = np.zeros((n, n, 4))
    disc = mask(n, n, lambda d, S: d.ellipse([4 * S, 4 * S, (n - 4) * S, (n - 4) * S], fill=255))
    ring = mask(n, n, lambda d, S: d.ellipse([5 * S, 5 * S, (n - 5) * S, (n - 5) * S], outline=255, width=int(3 * S)))
    font = ImageFont.truetype(os.path.join(HERE, "fonts_src", "InterDisplay-Bold.otf"), 36 * 4)
    def q(d, S):
        d.text((n * S / 2, n * S / 2 + 1 * S), "?", font=font, fill=255, anchor="mm")
    qm = mask(n, n, q)
    img[..., 0], img[..., 1], img[..., 2] = 0.07, 0.072, 0.08
    img[..., 3] = disc * 0.95
    paint(img, ring, GOLD, 1.0)
    paint(img, qm, GOLD_HI, 1.0)
    img[..., 3] = np.maximum(img[..., 3], np.maximum(ring, qm))
    save(img, "help")

# ---------------------------------------------------------------- the Faire's button faces (3-sliced by the client)
def face(name, top, bottom, n=64):
    t = np.linspace(0, 1, n)[:, None]
    img = np.ones((n, n, 4))
    for c in range(3): img[..., c] = top[c] + (bottom[c] - top[c]) * t
    img[0, :, 0:3] = np.minimum(1, img[0, :, 0:3] + 0.10)   # a light top edge
    save(img, name)

# ---------------------------------------------------------------- the Faire's counter pill: dark (top half), lit (bottom)
def pill(w=64, h=64):
    img = np.ones((h, w, 4))
    half = h // 2
    for k, (edge, a) in enumerate(((LINE, 1.0), (GOLD, 1.0))):
        y0 = k * half
        t = np.linspace(0, 1, half)[:, None]
        col = 0.045 + 0.03 * (1 - t)
        img[y0:y0 + half, :, 0] = col; img[y0:y0 + half, :, 1] = col * 1.03; img[y0:y0 + half, :, 2] = col * 1.12
        # a 1 px edge on all sides of the half (the caps keep the sides)
        for yy in (y0 + 3, y0 + half - 4):
            img[yy, :, 0:3] = edge
        img[y0 + 3:y0 + half - 3, 0, 0:3] = edge
        img[y0 + 3:y0 + half - 3, w - 1, 0:3] = edge
        img[y0:y0 + 3, :, 3] = 0; img[y0 + half - 3:y0 + half, :, 3] = 0
    save(img, "pill")

# ---------------------------------------------------------------- chess: white move dots and capture rings (tinted gold)
def chess_marks(n=64):
    dot = mask(n, n, lambda d, S: d.ellipse([22 * S, 22 * S, 42 * S, 42 * S], fill=255))
    img = np.ones((n, n, 4)); img[..., 3] = dot
    save(img, "dot")
    ring = mask(n, n, lambda d, S: d.ellipse([3 * S, 3 * S, (n - 3) * S, (n - 3) * S], outline=255, width=int(4 * S)))
    img = np.ones((n, n, 4)); img[..., 3] = ring
    save(img, "ring")

room()
chess_marks()
table("felt", rim=(40, 16, 16), radius=26, felt_col=(0.085, 0.265, 0.190), arcs=True)
table("sol_felt", rim=27, radius=24, felt_col=(0.06, 0.16, 0.12))
plate()
help_badge()
face("btn_gold", (0.90, 0.73, 0.42), (0.70, 0.53, 0.26))
face("btn_dark", (0.19, 0.195, 0.215), (0.11, 0.115, 0.128))
pill()
print("wrote", sorted(os.listdir(OUT)))
