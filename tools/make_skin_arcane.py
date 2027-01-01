#!/usr/bin/env python3
# The Arcane Glass look's art (Art/skin/arcane/*.tga): the nebula behind the window, frosted glass fills, the glass
# edge (WoW's 8-piece backdrop edge), glows, gradients, bar fills, the rune ring and the rune icons of the sidebar.
# usage: python3 tools/make_skin_arcane.py      (the icons need node + playwright: tools/render_svg.js)
import os, sys, math, subprocess, tempfile
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from make_art import write_tga

OUT = os.path.join(ROOT, "Art", "skin", "arcane")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(1977)


def save(arr, name):
    """arr: h x w x 4 floats 0..1 (straight alpha)"""
    a = np.clip(arr, 0, 1)
    im = Image.fromarray((a * 255 + 0.5).astype(np.uint8), "RGBA")
    write_tga(im, os.path.join(OUT, name + ".tga"))
    return im


def blur_wrap(x, sigma):
    """a gaussian blur that wraps round (tileable), by FFT"""
    h, w = x.shape
    fy = np.fft.fftfreq(h)[:, None]; fx = np.fft.fftfreq(w)[None, :]
    g = np.exp(-2 * (math.pi ** 2) * (sigma ** 2) * (fx ** 2 + fy ** 2))
    return np.real(np.fft.ifft2(np.fft.fft2(x) * g))


def norm(x):
    x = x - x.min(); return x / max(1e-9, x.max())


def fbm(h, w, octaves=6, base=48.0, seed=0):
    r = np.random.default_rng(seed)
    out = np.zeros((h, w)); amp = 1.0; tot = 0
    s = base
    for _ in range(octaves):
        out += amp * norm(blur_wrap(r.standard_normal((h, w)), s)); tot += amp
        amp *= 0.55; s /= 2.0
    return out / tot


def down(arr, k):
    """box-downsample a supersampled h x w x c array by k"""
    h, w = arr.shape[:2]
    return arr.reshape(h // k, k, w // k, k, -1).mean(axis=(1, 3))


# ------------------------------------------------------------------ the nebula behind the window (1024 x 512)
def nebula():
    H, W = 512, 1024
    y, x = np.mgrid[0:H, 0:W].astype(np.float64)
    base = np.zeros((H, W, 3))
    # deep blue-violet, darker at the edges
    top = np.array([0.035, 0.045, 0.13]); bot = np.array([0.055, 0.03, 0.12])
    t = (y / H)[..., None]
    base[:] = top * (1 - t) + bot * t
    n1 = fbm(H, W, 6, 90, 3); n2 = fbm(H, W, 6, 70, 11); n3 = fbm(H, W, 5, 40, 29)
    blue = np.array([0.16, 0.34, 0.78]); violet = np.array([0.42, 0.18, 0.70]); cyan = np.array([0.25, 0.65, 0.95])
    c1 = np.clip((n1 - 0.36) * 1.9, 0, 1) ** 1.3
    c2 = np.clip((n2 - 0.38) * 2.0, 0, 1) ** 1.4
    c3 = np.clip((n3 - 0.52) * 2.6, 0, 1) ** 1.8
    # the clouds gather in two soft bands (upper left blue, lower right violet)
    band1 = np.exp(-(((x - 330) / 420) ** 2 + ((y - 170) / 210) ** 2))
    band2 = np.exp(-(((x - 760) / 380) ** 2 + ((y - 360) / 200) ** 2))
    img = base + blue[None, None] * (c1 * band1 * 1.05)[..., None] + violet[None, None] * (c2 * band2 * 1.0)[..., None]
    img += cyan[None, None] * (c3 * (band1 + band2) * 0.45)[..., None]
    # a rune circle, faint, right of middle
    cx, cy = 640.0, 256.0
    r = np.hypot(x - cx, y - cy); ang = np.arctan2(y - cy, x - cx)
    ring = np.zeros((H, W))
    for R, wdt, a in ((228, 1.3, 0.55), (214, 0.8, 0.35), (168, 1.0, 0.45), (120, 0.8, 0.30), (70, 0.8, 0.25)):
        ring += a * np.exp(-((r - R) / wdt) ** 2)
    # ticks between the two outer rings, and runes (short strokes) in the band
    tick = (np.abs(((ang / (2 * math.pi) * 72) % 1) - 0.5) < 0.06) & (r > 216) & (r < 226)
    ring += 0.45 * tick
    rune = (np.abs(((ang / (2 * math.pi) * 18) % 1) - 0.5) < 0.012) & (r > 172) & (r < 208)
    ring += 0.35 * rune
    # a hexagram inside the middle ring
    for k in range(6):
        a0 = k * math.pi / 3 + math.pi / 6; a1 = a0 + 2 * math.pi / 3
        x0, y0 = cx + 168 * math.cos(a0), cy + 168 * math.sin(a0)
        x1, y1 = cx + 168 * math.cos(a1), cy + 168 * math.sin(a1)
        dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy)
        tt = np.clip(((x - x0) * dx + (y - y0) * dy) / (L * L), 0, 1)
        d = np.hypot(x - (x0 + tt * dx), y - (y0 + tt * dy))
        ring += 0.28 * np.exp(-(d / 0.8) ** 2)
    ring = np.clip(ring, 0, 1)
    glowring = blur_wrap(ring, 4.0) * 3.0
    img += np.array([0.35, 0.60, 1.0])[None, None] * (ring * 0.20 + glowring * 0.10)[..., None]
    # stars
    stars = rng.random((H, W)) > 0.9993
    sv = blur_wrap(stars.astype(float) * rng.random((H, W)) * 6, 0.7)
    img += np.clip(sv, 0, 1)[..., None] * np.array([0.8, 0.88, 1.0])[None, None]
    # a soft vignette
    v = np.exp(-(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.70)) ** 2))
    img *= (0.55 + 0.45 * v)[..., None]
    out = np.concatenate([img, np.ones((H, W, 1))], axis=2)
    return save(out, "bg")


# ------------------------------------------------------------------ frosted fills (tileable)
def frost():
    n = fbm(64, 64, 4, 6, 5) * 0.6 + norm(rng.standard_normal((64, 64))) * 0.4
    v = 0.86 + 0.14 * norm(n)
    img = np.stack([v, v, v, np.ones_like(v)], axis=2)
    save(img, "frost")
    # the dark glass of the dialogs and the window (its colour is in the picture: callers set no colour)
    d = 0.9 + 0.1 * norm(n)
    img = np.stack([0.045 * d, 0.055 * d, 0.13 * d, np.full_like(d, 0.96)], axis=2)
    img = np.repeat(np.repeat(img, 2, axis=0), 2, axis=1)
    save(img, "dialog")


# ------------------------------------------------------------------ the glass edge: WoW's 8 pieces in a row
def rrect_sdf(x, y, x0, y0, x1, y1, rad):
    cx = np.clip(x, x0 + rad, x1 - rad); cy = np.clip(y, y0 + rad, y1 - rad)
    inside = (x > x0) & (x < x1) & (y > y0) & (y < y1)
    d = np.hypot(x - cx, y - cy) - rad
    return d  # ~ distance to the rounded outline (negative inside the corner arcs' core)


def edge(name, inset, rad, core, glow, glowA, S=32, top=1.0, side=0.8, bottom=0.55):
    SS = 4
    N = 3 * S * SS
    y, x = (np.mgrid[0:N, 0:N].astype(np.float64) + 0.5) / SS
    d = np.abs(rrect_sdf(x, y, inset, inset, 3 * S - inset, 3 * S - inset, rad))
    a_core = np.exp(-(d / core) ** 2)
    a_glow = glowA * np.exp(-(d / glow) ** 2)
    # the light falls from above: brighter top, dimmer bottom
    yy = y / (3 * S)
    shade = np.where(yy < 1 / 3, top, np.where(yy > 2 / 3, bottom, side))
    # a smooth change on the corners
    shade = top + (bottom - top) * np.clip((y - inset) / (3 * S - 2 * inset), 0, 1)
    shade = np.where((y > S) & (y < 2 * S), side, shade)
    a = np.clip(a_core + a_glow, 0, 1) * shade
    # white core, blue glow
    wcore = a_core / np.maximum(1e-6, a_core + a_glow)
    col = np.stack([0.62 + 0.38 * wcore, 0.80 + 0.20 * wcore, np.ones_like(wcore)], axis=2)
    B = down(np.concatenate([col, a[..., None]], axis=2), SS)  # 3S x 3S x 4
    P = {}
    P[0] = B[S:2 * S, 0:S]; P[1] = B[S:2 * S, 2 * S:3 * S]
    P[2] = np.rot90(B[0:S, S:2 * S], 1); P[3] = np.rot90(B[2 * S:3 * S, S:2 * S], 1)
    P[4] = B[0:S, 0:S]; P[5] = B[0:S, 2 * S:3 * S]; P[6] = B[2 * S:3 * S, 0:S]; P[7] = B[2 * S:3 * S, 2 * S:3 * S]
    out = np.concatenate([P[i] for i in range(8)], axis=1)
    return save(out, name)


# ------------------------------------------------------------------ glows and gradients
def glow():
    N = 128
    y, x = np.mgrid[0:N, 0:N].astype(np.float64) + 0.5
    r = np.hypot(x - N / 2, y - N / 2) / (N / 2)
    a = np.clip(np.exp(-(r / 0.45) ** 2) - np.exp(-(1 / 0.45) ** 2), 0, 1)
    save(np.stack([np.ones_like(a), np.ones_like(a), np.ones_like(a), a], 2), "glow")
    # a floor ellipse for a model's stage (128 x 32)
    y, x = np.mgrid[0:32, 0:128].astype(np.float64) + 0.5
    r = np.hypot((x - 64) / 64, (y - 16) / 16)
    a = np.clip(1 - r, 0, 1) ** 1.6
    save(np.stack([np.ones_like(a), np.ones_like(a), np.ones_like(a), a], 2), "floor")


def grads():
    t = (np.arange(64) + 0.5) / 64
    a = (1 - t)
    v = np.ones((64, 16, 4)); v[..., 3] = a[:, None]
    save(v, "grad_v")
    h = np.ones((16, 64, 4)); h[..., 3] = a[None, :]
    save(h, "grad_h")
    # a soft line: full in the middle, fading to both ends (64 x 4)
    m = np.ones((4, 64, 4)); m[..., 3] = (np.sin(math.pi * t) ** 1.2)[None, :]
    save(m, "line_fade")
    # a bar fill: white, lighter top half, a faint sheen line
    y = (np.arange(16) + 0.5) / 16
    v = 0.78 + 0.22 * (1 - y) + 0.18 * np.exp(-((y - 0.28) / 0.08) ** 2)
    b = np.ones((16, 64, 4)); b[..., 0] = b[..., 1] = b[..., 2] = np.clip(v, 0, 1)[:, None]
    save(b, "bar")
    # the diagonal shimmer band (128 x 32)
    y, x = np.mgrid[0:32, 0:128].astype(np.float64) + 0.5
    d = (x - 64) + (y - 16) * 0.6
    a = np.exp(-(d / 10) ** 2) * 0.9
    save(np.stack([np.ones_like(a), np.ones_like(a), np.ones_like(a), a], 2), "shimmer")
    # a vignette for the model showcases (256 x 128): dark edges, clear middle
    y, x = np.mgrid[0:128, 0:256].astype(np.float64) + 0.5
    e = np.minimum(np.minimum(x, 256 - x) / 60, np.minimum(y, 128 - y) / 34)
    a = np.clip(1 - e, 0, 1) ** 1.8 * 0.85
    z = np.zeros_like(a)
    save(np.stack([z, z + 0.01, z + 0.04, a], 2), "vignette")


def ring():
    SS = 4; N = 128 * SS
    y, x = (np.mgrid[0:N, 0:N].astype(np.float64) + 0.5) / SS
    r = np.hypot(x - 64, y - 64); ang = np.arctan2(y - 64, x - 64)
    a = np.exp(-((r - 60) / 1.1) ** 2) + 0.55 * np.exp(-((r - 55) / 0.7) ** 2)
    tick = (np.abs(((ang / (2 * math.pi) * 24) % 1) - 0.5) < 0.05) & (r > 56.5) & (r < 59.2)
    a += 0.8 * tick
    a += 0.35 * np.exp(-((r - 60) / 4.0) ** 2)
    a = np.clip(a, 0, 1)
    col = np.ones((N, N, 3)) * np.array([0.78, 0.9, 1.0])
    img = down(np.concatenate([col, a[..., None]], 2), SS)
    save(img, "ring")


def glyphs():
    """the check mark, the close cross and the slider thumb"""
    SS = 4
    def canvas(n):
        y, x = (np.mgrid[0:n * SS, 0:n * SS].astype(np.float64) + 0.5) / SS
        return x, y
    def seg(x, y, p0, p1):
        (x0, y0), (x1, y1) = p0, p1
        dx, dy = x1 - x0, y1 - y0; L2 = dx * dx + dy * dy
        t = np.clip(((x - x0) * dx + (y - y0) * dy) / L2, 0, 1)
        return np.hypot(x - (x0 + t * dx), y - (y0 + t * dy))
    x, y = canvas(32)
    d = np.minimum(seg(x, y, (7, 17), (13, 23)), seg(x, y, (13, 23), (25, 9)))
    a = np.clip(1.6 - d, 0, 1) + 0.45 * np.exp(-(d / 3) ** 2)
    save(down(np.stack([np.ones_like(a), np.ones_like(a), np.ones_like(a), np.clip(a, 0, 1)], 2), SS), "check")
    d = np.minimum(seg(x, y, (10, 10), (22, 22)), seg(x, y, (22, 10), (10, 22)))
    a = np.clip(1.2 - d, 0, 1) + 0.35 * np.exp(-(d / 3) ** 2)
    save(down(np.stack([np.ones_like(a), np.ones_like(a), np.ones_like(a), np.clip(a, 0, 1)], 2), SS), "close")
    # the check box: a rounded square outline with a faint glass fill
    d = np.abs(rrect_sdf(x, y, 5, 5, 27, 27, 5))
    inside = (x > 5) & (x < 27) & (y > 5) & (y < 27)
    a = np.clip(1.3 - d, 0, 1) + 0.35 * np.exp(-(d / 2.5) ** 2) + 0.16 * inside
    save(down(np.stack([np.ones_like(a), np.ones_like(a), np.ones_like(a), np.clip(a, 0, 1)], 2), SS), "box")
    # a diamond thumb with a glow
    d = (np.abs(x - 16) + np.abs(y - 16))
    a = np.clip(7.5 - d, 0, 1) + 0.5 * np.exp(-((d - 7) / 3.5) ** 2)
    c = np.clip(1 - np.abs(d - 7) / 1.2, 0, 1)
    img = np.stack([0.55 + 0.45 * c, 0.78 + 0.22 * c, np.ones_like(c), np.clip(a, 0, 1)], 2)
    save(down(img, SS), "thumb")


# ------------------------------------------------------------------ the sidebar's rune icons (64 x 64, white line art)
ICONS = {
    "gear": '<path d="M15 45 V30 C15 19 22 13 32 13 C42 13 49 19 49 30 V45 L43 52 H37 V37 H27 V52 H21 Z"/><path d="M21 31 H43"/><path d="M32 13 V24"/>',
    "adventure": '<path d="M47 12 H52 V17 L27 42 L22 37 Z"/><path d="M17 33 L31 47"/><path d="M23 41 L14 50"/><circle cx="12.5" cy="51.5" r="2.5"/>',
    "professions": '<path d="M19 13 H43 C45 13 46 14 46 16 V22 C46 24 45 25 43 25 H19 C17 25 16 24 16 22 V16 C16 14 17 13 19 13 Z"/><path d="M46 19 H52"/><path d="M28 25 V50 C28 52 29.5 53 31 53 H33 C34.5 53 36 52 36 50 V25"/>',
    "appearance": '<path d="M28 18 a4.5 4.5 0 1 1 6 4 c-2 1 -2 2.5 -2 5"/><path d="M32 27 L12 43 C11 44 11.5 46 13 46 H51 C52.5 46 53 44 52 43 Z"/>',
    "quests": '<path d="M19 14 H43 C46 14 47 16 47 18 V46 C47 49 45 50 43 50 H21 C18 50 17 48 17 46 V20"/><path d="M13 20 H21 V16 C21 14 19 13 17 13 C15 13 13 14 13 16 Z"/><path d="M25 25 H40"/><path d="M25 32 H40"/><path d="M25 39 H35"/>',
    "shop": '<path d="M13 31 H51 V49 H13 Z"/><path d="M13 31 C13 21 19 16 32 16 C45 16 51 21 51 31"/><path d="M29 29 H35 V37 H29 Z"/>',
    "casino": '<rect x="15" y="15" width="34" height="34" rx="7"/><circle cx="24" cy="24" r="2.6" class="f"/><circle cx="32" cy="32" r="2.6" class="f"/><circle cx="40" cy="40" r="2.6" class="f"/><circle cx="40" cy="24" r="2.6" class="f"/><circle cx="24" cy="40" r="2.6" class="f"/>',
    "leaderboard": '<path d="M13 44 L15 20 L24 31 L32 14 L40 31 L49 20 L51 44 Z"/><path d="M15 51 H49"/><circle cx="32" cy="36" r="2.4" class="f"/>',
    "achievements": '<path d="M32 11 L38 24 L52 25.5 L41.5 35 L44.5 49 L32 42 L19.5 49 L22.5 35 L12 25.5 L26 24 Z"/>',
    "settings": '<circle cx="32" cy="32" r="7.5"/><path d="M32 10 V17 M32 47 V54 M10 32 H17 M47 32 H54 M16.4 16.4 L21.4 21.4 M42.6 42.6 L47.6 47.6 M16.4 47.6 L21.4 42.6 M42.6 21.4 L47.6 16.4"/><circle cx="32" cy="32" r="15"/>',
    "compendium": '<path d="M32 19 C26 15 18 15 13 17 V49 C18 47 26 47 32 51 C38 47 46 47 51 49 V17 C46 15 38 15 32 19 Z"/><path d="M32 19 V51"/>',
    "compact": '<rect x="21" y="11" width="22" height="42" rx="4"/><path d="M29 47 H35"/>',
    "wide": '<rect x="10" y="16" width="44" height="30" rx="4"/><path d="M24 53 H40"/><path d="M32 46 V53"/>',
    "st_power": '<path d="M36 9 L17 36 H30 L27 55 L47 27 H34 Z"/>',
    "st_dps": '<path d="M47 12 H52 V17 L27 42 L22 37 Z"/><path d="M17 33 L31 47"/><path d="M23 41 L14 50"/>',
    "st_health": '<path d="M32 50 C20 41 12 34 12 25 C12 18 17 14 23 14 C27 14 30 16 32 20 C34 16 37 14 41 14 C47 14 52 18 52 25 C52 34 44 41 32 50 Z"/>',
    "st_armor": '<path d="M32 10 L50 17 V31 C50 42 42 50 32 54 C22 50 14 42 14 31 V17 Z"/>',
    "st_crit": '<circle cx="32" cy="32" r="16"/><circle cx="32" cy="32" r="5.5"/><path d="M32 8 V16 M32 48 V56 M8 32 H16 M48 32 H56"/>',
    "st_ilvl": '<path d="M20 14 H44 L53 26 L32 52 L11 26 Z"/><path d="M11 26 H53"/><path d="M26 14 L32 26 L38 14"/><path d="M32 26 V52"/>',
    "character": '<path d="M18 48 V28 L14 14 L25 21 H39 L50 14 L46 28 V48 Z"/><circle cx="26" cy="33" r="2.4" class="f"/><circle cx="38" cy="33" r="2.4" class="f"/><path d="M29 41 Q32 44 35 41"/>',
}


def icons():
    tmp = tempfile.mkdtemp(prefix="arcane_icons_")
    for k, body in ICONS.items():
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
               '<defs><filter id="g" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="2.2" result="b"/>'
               '<feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>'
               '<style>path,rect,circle{fill:none;stroke:#fff;stroke-width:3.2;stroke-linecap:round;stroke-linejoin:round}'
               '.f{fill:#fff;stroke:none}</style><g filter="url(#g)">' + body + '</g></svg>')
        open(os.path.join(tmp, k + ".svg"), "w").write(svg)
    subprocess.check_call(["node", os.path.join(ROOT, "tools", "render_svg.js"), tmp, "64"])
    for k in ICONS:
        im = Image.open(os.path.join(tmp, k + ".png")).convert("RGBA")
        a = np.asarray(im).astype(np.float64) / 255
        # the glow a little blue, the lines white
        lum = a[..., 3]
        core = np.clip((a[..., 0] - 0.0), 0, 1)
        out = np.stack([np.ones_like(lum), np.ones_like(lum), np.ones_like(lum), lum], 2)
        save(out, "ic_" + k)


def extras():
    """(polish) the glossy bar fill, the chevron, the badge capsule, the primary button's fill"""
    # a bar fill: a bright top edge, a soft highlight band, darker at the bottom (tinted by the bar's colour)
    y = (np.arange(16) + 0.5) / 16
    v = 0.62 + 0.38 * (1 - y) ** 1.4 + 0.30 * np.exp(-((y - 0.22) / 0.07) ** 2) + 0.25 * np.exp(-((y - 0.03) / 0.04) ** 2)
    b = np.ones((16, 64, 4)); b[..., 0] = b[..., 1] = b[..., 2] = np.clip(v, 0, 1)[:, None]
    save(b, "bar")
    # the spark at a bar's leading edge (16 x 64: a tall soft streak)
    yy, xx = np.mgrid[0:64, 0:16].astype(np.float64) + 0.5
    a = np.exp(-(((xx - 8) / 3.2) ** 2)) * np.exp(-(((yy - 32) / 24) ** 2))
    save(np.stack([np.ones_like(a), np.ones_like(a), np.ones_like(a), np.clip(a, 0, 1)], 2), "spark")
    SS = 4
    y, x = (np.mgrid[0:32 * SS, 0:32 * SS].astype(np.float64) + 0.5) / SS
    def seg(p0, p1):
        (x0, y0), (x1, y1) = p0, p1
        dx, dy = x1 - x0, y1 - y0; L2 = dx * dx + dy * dy
        t = np.clip(((x - x0) * dx + (y - y0) * dy) / L2, 0, 1)
        return np.hypot(x - (x0 + t * dx), y - (y0 + t * dy))
    d = np.minimum(seg((12, 8), (21, 16)), seg((21, 16), (12, 24)))
    a = np.clip(1.5 - d, 0, 1) + 0.35 * np.exp(-(d / 2.5) ** 2)
    save(down(np.stack([np.ones_like(a), np.ones_like(a), np.ones_like(a), np.clip(a, 0, 1)], 2), SS), "chev")
    # a capsule (64 x 32) for the count badges
    y, x = (np.mgrid[0:32 * SS, 0:64 * SS].astype(np.float64) + 0.5) / SS
    d = rrect_sdf(x, y, 2, 2, 62, 30, 14)
    inside = np.clip(0.5 - d, 0, 1)
    yy = y / 32
    shade = 0.82 + 0.18 * (1 - yy)
    rim = np.exp(-(np.abs(d) / 0.9) ** 2) * 0.6
    a = np.clip(inside + rim * 0.4, 0, 1)
    col = np.clip(shade + rim * 0.4, 0, 1)
    save(down(np.stack([col, col, col, a], 2), SS), "pill")
    # the primary button's fill (16 x 64): light from the top, deeper below, a lit top rim
    y = (np.arange(64) + 0.5) / 64
    v = 0.70 + 0.30 * (1 - y) + 0.25 * np.exp(-((y - 0.04) / 0.04) ** 2)
    b = np.ones((64, 16, 4)); b[..., 0] = b[..., 1] = b[..., 2] = np.clip(v, 0, 1)[:, None]
    save(b, "cta")


if __name__ == "__main__":
    if sys.argv[1:] == ["extras"]:
        extras(); icons(); print("wrote extras"); sys.exit(0)
    nebula(); frost()
    edge("edge", inset=7.5, rad=9, core=0.9, glow=4.5, glowA=0.32)
    edge("edge_thin", inset=6.5, rad=7, core=0.8, glow=2.5, glowA=0.18, top=1.0, side=0.85, bottom=0.7)
    glow(); grads(); ring(); glyphs(); icons(); extras()
    print("wrote", sorted(os.listdir(OUT)))
