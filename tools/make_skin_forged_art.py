#!/usr/bin/env python3
"""Art for the "Forged" window skin (Skin_forged.lua): a dark gunmetal launcher look with thin bronze-gold
hairlines and small angled corner brackets. Writes Art/skin/forged/*.tga (power-of-two, 32-bit RLE, top-left).
The glyph icons and the emblem are SVG drawn by tools/render_svg.js (playwright), the rest with PIL/numpy.
usage: python3 tools/make_skin_forged_art.py"""
import os, sys, math, subprocess, tempfile, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_art import write_tga
OUT = os.path.join(HERE, "..", "Art", "skin", "forged")
os.makedirs(OUT, exist_ok=True)

def save(im, name):
    w, h = im.size
    assert w & (w - 1) == 0 and h & (h - 1) == 0 and max(w, h) <= 1024, (name, im.size)
    write_tga(im.convert("RGBA"), os.path.join(OUT, name + ".tga"))

def from_arr(a):
    return Image.fromarray(np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8), "RGBA")

rng = np.random.default_rng(7)

# ---------------------------------------------------------------- brushed metal (tiles both ways, near white: tinted)
def metal(n=256):
    noise = rng.normal(0, 1, (n, n))
    # long horizontal streaks: blur along x with wrap (a box filter repeated)
    k = 41
    a = noise.copy()
    for _ in range(3):
        a = sum(np.roll(a, s, axis=1) for s in range(-(k // 2), k // 2 + 1)) / k
    a = a / (a.std() + 1e-6)
    fine = rng.normal(0, 1, (n, n))
    fine = (fine + np.roll(fine, 1, axis=1) + np.roll(fine, -1, axis=1)) / 3
    v = 0.90 + 0.045 * a + 0.018 * fine
    img = np.zeros((n, n, 4)); img[..., 0] = img[..., 1] = img[..., 2] = v; img[..., 3] = 1
    save(from_arr(img), "metal")
metal()

# ---------------------------------------------------------------- flat white (for tinted fills)
save(Image.new("RGBA", (8, 8), (255, 255, 255, 255)), "white")

# ---------------------------------------------------------------- 8-piece backdrop edges
def edge_strip(P, hair_a, bracket_len, bracket_w, chamfer, inner=None, name="edge"):
    """P: piece size in texture pixels. Pieces: left, right, top, bottom, TL, TR, BL, BR (WoW's order)."""
    S = 4   # supersample
    N = P * S
    strip = np.zeros((P, 8 * P, 4))
    def piece_img(draw_fn):
        im = Image.new("L", (N, N), 0); d = ImageDraw.Draw(im); draw_fn(d)
        return np.asarray(im.resize((P, P), Image.LANCZOS)) / 255.0
    def line_v(d, x, a, w=1):   # a vertical hairline at texture x (outer side = 0)
        d.rectangle([x * S, 0, (x + w) * S - 1, N], fill=int(255 * a))
    hair = piece_img(lambda d: line_v(d, 0, hair_a))
    if inner:
        ix, ia = inner
        hair = np.maximum(hair, piece_img(lambda d: line_v(d, ix, ia)))
    hair_r = hair[:, ::-1]
    # the top and bottom pieces are drawn turned a quarter by the client: the same as left / right
    pieces = [hair, hair_r, hair, hair_r]
    def corner(d):
        # the hairlines through the corner
        d.rectangle([0, 0, S - 1, N], fill=int(255 * hair_a)); d.rectangle([0, 0, N, S - 1], fill=int(255 * hair_a))
        if inner:
            ix, ia = inner
            d.rectangle([ix * S, ix * S, (ix + 1) * S - 1, N], fill=int(255 * ia))
            d.rectangle([ix * S, ix * S, N, (ix + 1) * S - 1], fill=int(255 * ia))
        # the bracket: two arms with the corner cut at 45 degrees
        L, W, C = bracket_len * S, bracket_w * S, chamfer * S
        poly = [(0, C), (C, 0), (L, 0), (L, W), (C + W * 0.41, W), (W, C + W * 0.41), (W, L), (0, L)]
        d.polygon(poly, fill=255)
        # clear the outer corner triangle (the chamfer)
        d.polygon([(0, 0), (C - 1, 0), (0, C - 1)], fill=0)
    c = piece_img(corner)
    tl = c; tr = c[:, ::-1]; bl = c[::-1, :]; br = c[::-1, ::-1]
    pieces += [tl, tr, bl, br]
    for i, p in enumerate(pieces):
        strip[:, i * P:(i + 1) * P, 0:3] = 1
        strip[:, i * P:(i + 1) * P, 3] = p
    save(from_arr(strip), name)

# panels: edgeSize 16 drawn from 32 px pieces (crisp at 2x)
edge_strip(32, 0.50, 20, 3.2, 6, name="edge")
# the window: edgeSize 32 from 64 px pieces, a second faint line inside
edge_strip(64, 0.55, 44, 4.5, 12, inner=(9, 0.22), name="edge_win")
# plain hairline (no brackets) for list rows and small boxes
def hairline(P=32, a=0.55):
    strip = np.zeros((P, 8 * P, 4)); strip[..., 0:3] = 1
    for i in range(8):
        p = np.zeros((P, P))
        if i in (0, 2): p[:, 0:2] = a
        elif i in (1, 3): p[:, P - 2:P] = a
        else:
            q = np.zeros((P, P)); q[:, 0:2] = a; q[0:2, :] = a
            if i == 5: q = q[:, ::-1]
            if i == 6: q = q[::-1, :]
            if i == 7: q = q[::-1, ::-1]
            p = q
        strip[:, i * P:(i + 1) * P, 3] = p
    save(from_arr(strip), "edge_hair")
hairline()

# ---------------------------------------------------------------- gradients
def grad_v(name, top, bottom, w=8, h=64):
    t = np.linspace(0, 1, h)[:, None]
    img = np.zeros((h, w, 4))
    for c in range(4): img[..., c] = top[c] + (bottom[c] - top[c]) * t
    save(from_arr(img), name)
def grad_h(name, left, right, w=256, h=8, power=1.0):
    t = (np.linspace(0, 1, w)[None, :]) ** power
    img = np.zeros((h, w, 4))
    for c in range(4): img[..., c] = left[c] + (right[c] - left[c]) * t
    save(from_arr(img), name)
grad_v("grad_v", (1, 1, 1, 1), (0.62, 0.62, 0.62, 1))          # buttons and bars: lighter on top
grad_v("fade_up", (0, 0, 0, 0), (0, 0, 0, 1))                 # black rising from the bottom (names over a fade)
grad_v("fade_down", (0, 0, 0, 1), (0, 0, 0, 0))
grad_v("glow_up", (1, 1, 1, 0), (1, 1, 1, 1))                 # white rising (tinted gold: hover glow)
grad_h("fade_right", (1, 1, 1, 1), (1, 1, 1, 0), power=0.8)   # active sidebar row glow
grad_h("fade_both", (1, 1, 1, 0), (1, 1, 1, 0))                # (placeholder, overwritten below)
t = np.linspace(-1, 1, 256)
a = np.clip(1 - np.abs(t) ** 2.2, 0, 1)
img = np.zeros((8, 256, 4)); img[..., 0:3] = 1; img[..., 3] = a[None, :]
save(from_arr(img), "fade_both")                              # a hairline fading at both ends

# ---------------------------------------------------------------- radial glows
def radial(name, n, inner=0.0, power=2.0, col=(1, 1, 1), squash=1.0, hsize=None):
    h = hsize or n
    y, x = np.mgrid[0:h, 0:n]
    dx = (x + 0.5 - n / 2) / (n / 2); dy = (y + 0.5 - h / 2) / (h / 2)
    r = np.sqrt(dx * dx + dy * dy)
    a = np.clip(1 - r, 0, 1) ** power
    img = np.zeros((h, n, 4)); img[..., 0], img[..., 1], img[..., 2] = col; img[..., 3] = a
    save(from_arr(img), name)
radial("glow", 256, power=1.8)                      # soft round glow (stage, ADD)
radial("floor", 256, power=1.4, hsize=64)           # an ellipse under a model
def vignette(n=256):
    y, x = np.mgrid[0:n, 0:n]
    dx = (x + 0.5 - n / 2) / (n / 2); dy = (y + 0.5 - n / 2) / (n / 2)
    r = np.sqrt((dx * dx) ** 1.0 + (dy * dy) ** 1.0) / math.sqrt(2)
    a = np.clip((r - 0.45) / 0.55, 0, 1) ** 1.6
    img = np.zeros((n, n, 4)); img[..., 3] = a
    save(from_arr(img), "vignette")
vignette()

# ---------------------------------------------------------------- bar fill: tinted, a soft sheen on top
def bar(w=128, h=16):
    img = np.ones((h, w, 4))
    t = np.linspace(0, 1, h)
    v = 0.78 + 0.22 * np.exp(-((t - 0.22) / 0.2) ** 2) - 0.18 * t
    img[..., 0:3] = np.clip(v, 0, 1)[:, None, None]
    img[0, :, 0:3] = 1.0
    save(from_arr(img), "bar")
bar()

# ---------------------------------------------------------------- bracket (one corner, top-left; flipped by tex coords)
def bracket(n=64):
    S = 4; N = n * S
    im = Image.new("L", (N, N), 0); d = ImageDraw.Draw(im)
    L, W, C = 30 * S, 4 * S, 9 * S
    d.polygon([(0, C), (C, 0), (L, 0), (L, W), (C + W * 0.41, W), (W, C + W * 0.41), (W, L), (0, L)], fill=255)
    a = np.asarray(im.resize((n, n), Image.LANCZOS)) / 255.0
    img = np.ones((n, n, 4)); img[..., 3] = a
    save(from_arr(img), "bracket")
bracket()

# ---------------------------------------------------------------- the chess board: gunmetal and stone, a bronze rim
def board(n=512):
    rim = 12 / 456 * n; sq = 54 / 456 * n
    img = np.zeros((n, n, 4)); img[..., 3] = 1
    y, x = np.mgrid[0:n, 0:n]
    # rim: dark steel with brushed streaks
    base = np.array([0.10, 0.105, 0.115])
    streak = 0.02 * np.sin(y * 0.9) * np.sin(x * 0.013 + y * 0.3)
    for c in range(3): img[..., c] = base[c] + streak
    fx = (x - rim) / sq; fy = (y - rim) / sq
    inside = (fx >= 0) & (fy >= 0) & (fx < 8) & (fy < 8)
    light = ((np.floor(fx) + np.floor(fy)) % 2 == 0)
    L = np.array([0.66, 0.63, 0.57]); D = np.array([0.36, 0.34, 0.32])
    noise = rng.normal(0, 0.012, (n, n))
    for c in range(3):
        img[..., c] = np.where(inside & light, L[c] + noise, img[..., c])
        img[..., c] = np.where(inside & ~light, D[c] + noise, img[..., c])
    # bronze hairlines: the rim's outer edge and around the squares
    gold = np.array([0.78, 0.64, 0.36])
    def hl(mask, a):
        for c in range(3): img[..., c] = np.where(mask, img[..., c] * (1 - a) + gold[c] * a, img[..., c])
    hl((x < 2) | (y < 2) | (x >= n - 2) | (y >= n - 2), 0.9)
    e0, e1 = rim - 2, rim + 8 * sq + 1
    ring = ((x >= e0) & (x < e0 + 2) | (x >= e1 - 1) & (x < e1 + 1)) & (y >= e0) & (y < e1 + 1)
    ring |= ((y >= e0) & (y < e0 + 2) | (y >= e1 - 1) & (y < e1 + 1)) & (x >= e0) & (x < e1 + 1)
    hl(ring, 0.95)
    save(from_arr(img), "board")
board()

# ---------------------------------------------------------------- SVG: glyph icons and the emblem
GLYPHS = {
  "i_gear": '<path fill-rule="evenodd" d="M32 5 C47 5 55 15 55 30 L55 52 L43 59 L43 45 L21 45 L21 59 L9 52 L9 30 C9 15 17 5 32 5 Z M16 25 H48 V31 H35.5 V45 H28.5 V31 H16 Z"/>',
  "i_appearance": '<path d="M21 7 L32 14 L43 7 L57 15 L51 29 L45 26 L45 57 L19 57 L19 26 L13 29 L7 15 Z"/><path d="M32 18 L32 54" stroke="#000" stroke-width="0" />',
  "i_adventure": '<g><polygon points="6,6 14,6 48,40 40,48 6,14"/><rect x="43" y="33" width="6" height="22" transform="rotate(-45 46 44)"/><rect x="47" y="47" width="5" height="12" transform="rotate(-45 49.5 53)"/></g>'
                 '<g transform="translate(64 0) scale(-1 1)"><polygon points="6,6 14,6 48,40 40,48 6,14"/><rect x="43" y="33" width="6" height="22" transform="rotate(-45 46 44)"/><rect x="47" y="47" width="5" height="12" transform="rotate(-45 49.5 53)"/></g>',
  "i_professions": '<path d="M6 22 H44 C44 29 50 31 58 31 L58 36 C49 36 44 39 42 43 L42 47 L50 56 L14 56 L22 47 L22 43 C17 39 11 35 6 33 Z"/><circle cx="50" cy="12" r="3"/><circle cx="58" cy="19" r="2.2"/><circle cx="42" cy="8" r="2"/>',
  "i_quests": '<path fill-rule="evenodd" d="M32 3 L61 32 L32 61 L3 32 Z M32 10 L54 32 L32 54 L10 32 Z"/><rect x="28.5" y="16" width="7" height="21" rx="2"/><circle cx="32" cy="44" r="4"/>',
  "i_shop": '<path fill-rule="evenodd" d="M7 27 C7 14 17 10 32 10 C47 10 57 14 57 27 Z M7 30 H57 V55 H7 Z M28 25 H36 V38 H28 Z"/><rect x="7" y="27" width="50" height="3" fill-opacity="0"/>',
  "i_casino": '<path fill-rule="evenodd" d="M14 8 H50 Q56 8 56 14 V50 Q56 56 50 56 H14 Q8 56 8 50 V14 Q8 8 14 8 Z"/><g fill="#000"><circle cx="20" cy="20" r="5"/><circle cx="44" cy="20" r="5"/><circle cx="32" cy="32" r="5"/><circle cx="20" cy="44" r="5"/><circle cx="44" cy="44" r="5"/></g>',
  "i_leaderboard": '<path d="M6 18 L19 31 L32 11 L45 31 L58 18 L53 47 H11 Z"/><rect x="11" y="51" width="42" height="6" rx="1"/>',
  "i_achievements": '<path d="M17 7 H47 V22 C47 33 40 39 32 39 C24 39 17 33 17 22 Z"/><path d="M17 12 H8 C8 24 13 28 19 29 M47 12 H56 C56 24 51 28 45 29" fill="none" stroke="#fff" stroke-width="4"/><rect x="28.5" y="38" width="7" height="10"/><rect x="18" y="48" width="28" height="8" rx="1"/>',
  "i_compendium": '<path d="M7 12 Q20 7 30 13 V56 Q20 50 7 54 Z"/><path d="M57 12 Q44 7 34 13 V56 Q44 50 57 54 Z"/>',
  "i_pane": '<path fill-rule="evenodd" d="M6 10 H58 V54 H6 Z M11 15 V49 H23 V15 Z M28 15 V49 H53 V15 Z"/>',
  "i_layout": '<path fill-rule="evenodd" d="M20 4 H44 Q49 4 49 9 V55 Q49 60 44 60 H20 Q15 60 15 55 V9 Q15 4 20 4 Z M20 10 V50 H44 V10 Z"/><circle cx="32" cy="55" r="2.5"/>',
  "i_close": '<path d="M14 10 L32 28 L50 10 L54 14 L36 32 L54 50 L50 54 L32 36 L14 54 L10 50 L28 32 L10 14 Z"/>',
  "i_check": '<path d="M8 33 L14 27 L26 39 L50 13 L56 19 L26 51 Z"/>',
  "i_diamond": '<path d="M32 4 L60 32 L32 60 L4 32 Z"/>',
}
def cog():
    pts = []
    n = 8
    for i in range(n * 4):
        ang = (i / (n * 4)) * 2 * math.pi
        r = 28 if (i % 4) in (1, 2) else 20
        pts.append("%.2f,%.2f" % (32 + r * math.cos(ang - math.pi / 16), 32 + r * math.sin(ang - math.pi / 16)))
    return '<path fill-rule="evenodd" d="M%s Z M32 23 A9 9 0 1 0 32.01 23 Z"/>' % " L".join(pts)
GLYPHS["i_settings"] = cog()
EMBLEM = '''<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f1d79a"/><stop offset="0.5" stop-color="#c8a25a"/><stop offset="1" stop-color="#8a6a32"/></linearGradient></defs>
<path fill="url(#g)" fill-rule="evenodd" d="M64 4 L116 24 L116 66 C116 96 92 114 64 124 C36 114 12 96 12 66 L12 24 Z M64 13 L107 30 L107 66 C107 90 88 105 64 114 C40 105 21 90 21 66 L21 30 Z"/>
<path fill="url(#g)" fill-rule="evenodd" d="M38 38 L52 52 C58 50 70 50 76 52 L90 38 L92 66 C92 84 80 96 64 96 C48 96 36 84 36 66 Z M48 66 L58 70 L48 74 Z M80 66 L70 70 L80 74 Z M60 80 L68 80 L64 85 Z"/>'''

def svg_render(items, size, dirname):
    d = tempfile.mkdtemp(prefix="forged_svg_")
    try:
        for name, body in items.items():
            vb = 128 if name == "emblem" else 64
            with open(os.path.join(d, name + ".svg"), "w") as f:
                f.write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" fill="#fff">%s</svg>' % (vb, vb, body))
        subprocess.check_call(["node", os.path.join(HERE, "render_svg.js"), d, str(size)])
        out = {}
        for name in items:
            out[name] = Image.open(os.path.join(d, name + ".png")).convert("RGBA")
        return out
    finally:
        shutil.rmtree(d, ignore_errors=True)

icons = svg_render(GLYPHS, 64, "glyphs")
icons_cache = icons
for name, im in icons.items():
    a = np.asarray(im).astype(np.float64) / 255.0
    # white glyphs (the black pips / cuts become holes), tinted by the client
    lum = a[..., 0]
    img = np.ones_like(a); img[..., 3] = a[..., 3] * lum
    save(from_arr(img), name)
em = svg_render({"emblem": EMBLEM}, 128, "emblem")["emblem"]
save(em, "emblem")

# ---------------------------------------------------------------- square outlines: a selected slot, a hovered one, a check box
def square(name, n, inset, width, glow, fill=None, glow_in=True):
    S = 4; N = n * S
    im = Image.new("L", (N, N), 0); d = ImageDraw.Draw(im)
    i0, i1 = inset * S, N - inset * S - 1
    d.rectangle([i0, i0, i1, i1], outline=255, width=int(width * S))
    line = np.asarray(im.resize((n, n), Image.LANCZOS)) / 255.0
    a = line.copy()
    if glow:
        g = Image.fromarray((line * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(glow))
        a = np.maximum(a, np.asarray(g) / 255.0 * 0.9)
    img = np.ones((n, n, 4)); img[..., 3] = np.clip(a, 0, 1)
    if fill is not None:
        m = np.zeros((n, n)); m[inset + width:n - inset - width, inset + width:n - inset - width] = 1
        for c in range(3): img[..., c] = np.where((m > 0) & (line < 0.5), fill[c], img[..., c])
        img[..., 3] = np.where((m > 0) & (line < 0.5), fill[3], img[..., 3])
    save(from_arr(img), name)
square("sel_sq", 64, 5, 2.5, 3)                          # a gold frame round a chosen slot (tinted gold, ADD)
square("hover_sq", 64, 2, 1.5, 4)                        # a soft edge under the mouse (ADD)
square("check_box", 64, 17, 2, 0, fill=(0.05, 0.05, 0.06, 0.95))   # the box inside a 32 px check button
def check_mark(n=64):
    im = icons_cache["i_check"].resize((30, 30), Image.LANCZOS)
    base = Image.new("RGBA", (n, n), (0, 0, 0, 0)); base.alpha_composite(im, (17, 16))
    a = np.asarray(base).astype(np.float64) / 255.0
    img = np.ones_like(a); img[..., 3] = a[..., 3] * a[..., 0]
    save(from_arr(img), "check_mark")
check_mark()
def thumb(n=32):
    S = 4; N = n * S
    im = Image.new("L", (N, N), 0); d = ImageDraw.Draw(im)
    d.polygon([(N / 2, 4 * S), (N - 8 * S, N / 2), (N / 2, N - 4 * S), (8 * S, N / 2)], fill=255)
    a = np.asarray(im.resize((n, n), Image.LANCZOS)) / 255.0
    img = np.ones((n, n, 4)); img[..., 3] = a
    save(from_arr(img), "thumb")
thumb()

print("wrote", len(os.listdir(OUT)), "files to", os.path.normpath(OUT))
