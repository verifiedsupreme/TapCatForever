#!/usr/bin/env python3
"""Art for the War Banner window look (Skin_banner.lua): dark carved stone, dark wood, iron bands with
rivets, hammered metal buttons, cloth war banners and the showcase lights for the 3D models.
Everything is drawn here with numpy (no source pictures), so it can be made again and changed.
Cloth, enamel and bar fills are grey so the game tints them (the Horde red or the Alliance blue).
usage: python3 tools/make_skin_banner_art.py [preview.png]  ->  Art/skin/banner/<name>.tga"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_art import write_tga

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "Art", "skin", "banner")
RNG = np.random.default_rng(1622)
SS = 4
ART = {}


# ---------------------------------------------------------------- helpers
def noise(w, h, beta=1.6, lo=1.0, hi=None, ax=1.0, ay=1.0, rng=RNG):
    """Tileable fBm noise (0..1): white noise shaped in frequency space. ax/ay stretch it (ax < 1: long along x)."""
    n = rng.standard_normal((h, w))
    F = np.fft.fft2(n)
    fy = np.fft.fftfreq(h)[:, None] * h
    fx = np.fft.fftfreq(w)[None, :] * w
    f = np.sqrt((fx * ax) ** 2 + (fy * ay) ** 2)
    f[0, 0] = 1
    amp = f ** (-beta)
    amp[f < lo] = 0
    if hi: amp[f > hi] = 0
    amp[0, 0] = 0
    r = np.real(np.fft.ifft2(F * amp))
    r -= r.min(); r /= max(1e-9, r.max())
    return r


def shade_from_height(hf, strength=1.0, light=(-0.6, -0.8)):
    """Lambert-ish shading of a (tileable) height field: >0 lit, <0 shadow."""
    gy = (np.roll(hf, -1, 0) - np.roll(hf, 1, 0)) * 0.5
    gx = (np.roll(hf, -1, 1) - np.roll(hf, 1, 1)) * 0.5
    return -(gx * light[0] + gy * light[1]) * strength


def hammer(w, h, cell=7, depth=1.0, rng=RNG):
    """Hammered metal: overlapping round dimples, as a tileable height field."""
    hf = np.zeros((h, w))
    yy, xx = np.mgrid[0:h, 0:w]
    n = int(w * h / (cell * cell) * 1.3)
    for _ in range(n):
        cx, cy = rng.uniform(0, w), rng.uniform(0, h)
        r = rng.uniform(cell * 0.6, cell * 1.1)
        dx = (xx - cx + w / 2) % w - w / 2
        dy = (yy - cy + h / 2) % h - h / 2
        d2 = (dx * dx + dy * dy) / (r * r)
        hf -= np.clip(1 - d2, 0, None) ** 1.5 * rng.uniform(0.6, 1.0)
    hf -= hf.min(); hf /= max(1e-9, hf.max())
    return hf * depth


def rgba(rgb, a=None):
    h, w = rgb.shape[:2]
    out = np.zeros((h, w, 4))
    out[..., :3] = rgb
    out[..., 3] = 1 if a is None else a
    return out


def img(arr):
    a = np.clip(arr, 0, 1)
    return Image.fromarray((a * 255 + 0.5).astype(np.uint8), "RGBA")


def col(*c):
    return np.array(c, float) / 255.0


def lerp(a, b, t):
    t = np.asarray(t)[..., None] if np.ndim(t) else t
    return a + (b - a) * t


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def put(name, arr):
    ART[name] = img(arr) if isinstance(arr, np.ndarray) else arr


def supersample(draw_fn, w, h):
    """Draw with PIL at SS x, then shrink (smooth edges). draw_fn(draw, s) draws in SS-scaled coords."""
    im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(im), SS)
    return im.resize((w, h), Image.LANCZOS)


def mask_poly(w, h, pts):
    """Anti-aliased polygon coverage (0..1)."""
    im = Image.new("L", (w * SS, h * SS), 0)
    ImageDraw.Draw(im).polygon([(x * SS, y * SS) for x, y in pts], fill=255)
    return np.asarray(im.resize((w, h), Image.LANCZOS)).astype(float) / 255


def chamfer_pts(x0, y0, x1, y1, c):
    return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]


def rivet(arr, cx, cy, r, base=col(92, 88, 84), spec=0.9):
    """A domed iron rivet with its shadow, drawn into arr (RGBA float)."""
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    # shadow, a little down and right
    ds = np.sqrt((xx - cx - r * 0.25) ** 2 + (yy - cy - r * 0.35) ** 2)
    sh = np.clip(1 - (ds - r) / (r * 0.6), 0, 1) * (ds > r * 0.2)
    arr[..., :3] *= (1 - 0.55 * sh)[..., None]
    arr[..., 3] = np.maximum(arr[..., 3], sh * 0.6)
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
    inside = np.clip((1 - d) * r * 1.2, 0, 1)
    nz = np.sqrt(np.clip(1 - d * d, 0, 1))
    nx, ny = (xx - cx) / r, (yy - cy) / r
    L = np.array([-0.45, -0.6, 0.66]); L /= np.linalg.norm(L)
    lam = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)
    hv = np.array([L[0], L[1], L[2] + 1]); hv /= np.linalg.norm(hv)
    sp = np.clip(nx * hv[0] + ny * hv[1] + nz * hv[2], 0, 1) ** 24 * spec
    c = base[None, None, :] * (0.25 + 1.0 * lam[..., None]) + sp[..., None]
    rim = smooth(0.75, 1.0, d)[..., None]
    c = c * (1 - 0.6 * rim)
    arr[..., :3] = arr[..., :3] * (1 - inside[..., None]) + c * inside[..., None]
    arr[..., 3] = np.maximum(arr[..., 3], inside)


# ---------------------------------------------------------------- stone and wood
def stone(n=256):
    """Dark ashlar: staggered blocks with worn grooves, chisel marks and grain; tileable."""
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    rows, bw = 4, n / 2
    rh = n / rows
    row = (yy // rh).astype(int)
    off = (row % 2) * bw / 2
    bx = ((xx + off) % bw)
    by = yy % rh
    bid = (row * 7 + ((xx + off) // bw).astype(int) * 3) % 11
    de = np.minimum(np.minimum(bx, bw - bx), np.minimum(by, rh - by))
    grain = noise(n, n, beta=1.7, lo=2) * 0.7 + noise(n, n, beta=1.0, lo=20) * 0.3
    hf = smooth(0, 7, de) * 0.9 + grain * 0.35 + noise(n, n, beta=2.2, lo=1) * 0.25
    lit = shade_from_height(hf, 6)
    tone = 0.92 + (bid / 10.0 - 0.5) * 0.14
    base = lerp(col(30, 28, 26), col(58, 53, 48), grain * 0.8 + 0.1)
    c = base * tone[..., None] * (1 + np.clip(lit, -0.5, 0.6)[..., None])
    groove = 1 - smooth(0.5, 3.5, de)
    c *= (1 - 0.7 * groove)[..., None]
    # a warm hint, as if torches light the hall
    c *= col(255, 244, 232)
    return rgba(c)


def wood(w=256, h=256, planks=8, vertical=False):
    """Dark walnut planks with long grain, seams and a few knots; tileable."""
    if vertical: w, h = h, w
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    ph = h / planks
    pid = (yy // ph).astype(int)
    seam_off = ((pid * 97) % 5) * w / 5
    g1 = noise(w, h, beta=1.4, lo=1, ax=0.08, ay=1.0)
    g2 = noise(w, h, beta=1.0, lo=8, ax=0.15, ay=1.0)
    ring = 0.5 + 0.5 * np.sin((yy + g1 * 40 + pid * 13) * 0.9)
    t = np.clip(g1 * 0.55 + g2 * 0.25 + ring * 0.2, 0, 1)
    tone = 0.85 + ((pid * 37) % 7) / 7.0 * 0.3
    c = lerp(col(24, 15, 10), col(62, 40, 25), t) * tone[..., None]
    py = yy % ph
    seam = 1 - smooth(0, 1.6, np.minimum(py, ph - py))
    joint = (((xx + seam_off) % w) < 1.5).astype(float)
    c *= (1 - 0.75 * np.maximum(seam, joint * (py > 1) * (py < ph - 1)))[..., None]
    c *= (1 + 0.15 * smooth(1.5, 3, py) * (1 - smooth(3, 5, py)))[..., None]   # a lit edge under each seam
    out = rgba(c)
    if vertical: out = np.transpose(out, (1, 0, 2))[:, ::-1]
    return out


def pillar(w=256, h=1024):
    """The sidebar's wood: vertical boards with a darker edge, one picture (stretched, not tiled)."""
    a = wood(w, h // 2, planks=5, vertical=True)
    b = np.concatenate([a, a[::-1]], axis=0)
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    edge = smooth(0, 40, np.minimum(xx, w - xx))
    b[..., :3] *= (0.55 + 0.45 * edge)[..., None]
    return b


# ---------------------------------------------------------------- iron
IRON = col(70, 68, 66)


def band_profile(t):
    """Colour and alpha across an iron band (t: 0 outside edge .. 1 inside). A raised band with a lit outer bevel."""
    c = np.zeros(t.shape + (3,)); a = np.ones(t.shape)
    body = IRON * (1 - 0.25 * smooth(0.2, 0.75, t))[..., None]
    c[:] = body
    c = np.where((t < 0.07)[..., None], col(14, 13, 13), c)
    hl = smooth(0.07, 0.12, t) * (1 - smooth(0.16, 0.26, t))
    c = c + (col(150, 146, 140) - c) * hl[..., None]
    sh = smooth(0.66, 0.74, t) * (1 - smooth(0.80, 0.84, t))
    c = c * (1 - 0.6 * sh)[..., None]
    c = np.where((t > 0.80)[..., None], col(10, 9, 9), c)
    a = np.where(t > 0.86, np.clip(1 - (t - 0.86) / 0.1, 0, 1) * 0.0, a)
    a = np.where((t > 0.80) & (t <= 0.86), 0.85, a)
    return c, a


def edge_file(S=64, heavy=True):
    """A backdrop edge file: 8 pieces of S x S (left, right, top, bottom, the four corners)."""
    out = np.zeros((S, S * 8, 4))
    yy, xx = np.mgrid[0:S, 0:S].astype(float)
    ham = hammer(S * 4, S, cell=S / 9)
    hs = shade_from_height(ham, 2.2)

    def strip(t, tex):
        c, a = band_profile(t)
        c = c * (1 + np.clip(tex, -0.35, 0.35))[..., None] if heavy else c
        return np.concatenate([c, a[..., None]], axis=2)
    band = 0.62 if heavy else 0.9          # how much of the piece the band covers
    t = xx / (S * band)
    left = strip(t, hs[:, :S])
    right = strip(t[:, ::-1], hs[:, S:2 * S])
    out[:, 0:S] = left
    out[:, S:2 * S] = right
    out[:, 2 * S:3 * S] = strip(t, hs[:, 2 * S:3 * S])
    out[:, 3 * S:4 * S] = strip(t[:, ::-1], hs[:, 3 * S:4 * S])
    # corners: the band turns, with an iron plate and a rivet on it
    tl = strip(np.minimum(xx, yy) / (S * band), hs[:, :S])
    if heavy:
        plate = np.zeros((S, S, 4))
        p = S * 0.78
        m = mask_poly(S, S, chamfer_pts(0, 0, p, p, S * 0.12))
        pc = IRON * 1.15 * (1 + np.clip(hs[:, S:2 * S], -0.3, 0.3))[..., None]
        de = np.minimum(np.minimum(xx, yy), np.minimum(p - xx, p - yy))
        pc = pc * (1 + 0.5 * (1 - smooth(0, 3, de)) * (xx + yy < p) - 0.5 * (1 - smooth(0, 3, de)) * (xx + yy >= p))[..., None]
        plate[..., :3] = pc; plate[..., 3] = m
        dk = (1 - smooth(0, 1.6, de)) * m
        plate[..., :3] *= (1 - 0.7 * dk)[..., None]
        a = plate[..., 3:4]
        tl[..., :3] = tl[..., :3] * (1 - a) + plate[..., :3] * a
        tl[..., 3] = np.maximum(tl[..., 3], plate[..., 3])
        rivet(tl, p * 0.46, p * 0.46, S * 0.12)
    else:
        rivet(tl, S * 0.32, S * 0.32, S * 0.16, base=col(120, 104, 80))
    out[:, 4 * S:5 * S] = tl
    out[:, 5 * S:6 * S] = tl[:, ::-1]
    out[:, 6 * S:7 * S] = tl[::-1, :]
    out[:, 7 * S:8 * S] = tl[::-1, ::-1]
    return out


def card_edge(S=32):
    """A thin edge for cards and rows: a dark line, a fine bronze line inside, tiny studs at the corners."""
    out = np.zeros((S, S * 8, 4))
    yy, xx = np.mgrid[0:S, 0:S].astype(float)

    def prof(t):
        c = np.zeros(t.shape + (3,)); a = np.zeros(t.shape)
        line = (t < 0.09)
        c[line] = col(12, 10, 9); a[line] = 1
        br = (t >= 0.09) & (t < 0.19)
        c[br] = col(122, 98, 66); a[br] = 1
        inner = (t >= 0.19) & (t < 0.30)
        c[inner] = col(8, 7, 6); a[inner] = 0.55
        return np.concatenate([c, a[..., None]], axis=2)
    t = xx / S
    out[:, 0:S] = prof(t); out[:, S:2 * S] = prof(t[:, ::-1])
    out[:, 2 * S:3 * S] = prof(t); out[:, 3 * S:4 * S] = prof(t[:, ::-1])
    tl = prof(np.minimum(xx, yy) / S)
    rivet(tl, S * 0.2, S * 0.2, S * 0.12, base=col(150, 124, 84), spec=0.6)
    out[:, 4 * S:5 * S] = tl; out[:, 5 * S:6 * S] = tl[:, ::-1]
    out[:, 6 * S:7 * S] = tl[::-1, :]; out[:, 7 * S:8 * S] = tl[::-1, ::-1]
    return out


def band_h(w=512, h=32):
    """A horizontal iron band (the header's lower edge, the sidebar's seams), stretched along its length."""
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    t = np.abs(yy - (h - 1) / 2) / (h / 2)          # 0 middle .. 1 edges
    hs = shade_from_height(hammer(w, h, cell=5), 2.0)
    c = IRON * (1.05 - 0.35 * t)[..., None] * (1 + np.clip(hs, -0.3, 0.3))[..., None]
    top = smooth(0.0, 3, yy) * (1 - smooth(3, 5, yy))
    c = c + (col(160, 154, 146) - c) * (top * 0.8)[..., None]
    c = np.where(((yy < 1.2) | (yy > h - 2.2))[..., None], col(10, 9, 9), c)
    out = rgba(c)
    for x in range(24, w, 64):
        rivet(out, x, h / 2, h * 0.2)
    return out


def corner(S=128):
    """An iron corner bracket for the window (top-left; mirrored for the others): an L of two straps, three rivets."""
    out = np.zeros((S, S, 4))
    yy, xx = np.mgrid[0:S, 0:S].astype(float)
    hs = shade_from_height(hammer(S, S, cell=7), 2.4)
    w1 = S * 0.22
    shape = mask_poly(S, S, [(0, 0), (S, 0), (S - w1 * 0.5, w1), (w1, w1), (w1, S - w1 * 0.5), (0, S)])
    shape = np.maximum(shape, mask_poly(S, S, chamfer_pts(0, 0, S * 0.42, S * 0.42, S * 0.08)))
    d = np.asarray(Image.fromarray((shape * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(5))).astype(float) / 255
    c = IRON * 1.1 * (1 + np.clip(hs, -0.35, 0.35))[..., None]
    rimc = np.clip(shape - d, 0, 1)
    c = c * (1 - 0.75 * rimc)[..., None]
    c = c + (col(170, 164, 154) - c) * (np.clip(shape - np.roll(np.roll(shape, 2, 0), 2, 1), 0, 1) * 0.6)[..., None]
    out[..., :3] = c; out[..., 3] = shape
    for (x, y) in ((S * 0.2, S * 0.2), (S * 0.72, S * 0.11), (S * 0.11, S * 0.72)):
        rivet(out, x, y, S * 0.06)
    return out


# ---------------------------------------------------------------- buttons
BW, BH, CAP = 256, 64, 24


def plate(state):
    """A hammered iron button plate, 3-sliced by the game (caps CAP px of BW). state: n, p (pressed), d (disabled)."""
    w, h = BW, BH
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    c0 = 10
    m = mask_poly(w, h, chamfer_pts(1, 2, w - 1, h - 2, c0))
    inner = mask_poly(w, h, chamfer_pts(4, 5, w - 4, h - 5, c0 - 2))
    face = mask_poly(w, h, chamfer_pts(7, 8, w - 7, h - 8, c0 - 4))
    hs = shade_from_height(hammer(w, h, cell=6), 2.6)
    v = yy / h
    if state == "p":
        base = lerp(col(40, 38, 37), col(66, 63, 60), v)
    else:
        base = lerp(col(104, 100, 95), col(48, 46, 44), v)
    c = base * (1 + np.clip(hs, -0.3, 0.3))[..., None]
    # the bevel between the outline and the face: lit on top, dark below (the other way when pressed)
    bev = np.clip(inner - face, 0, 1)
    top = (yy < h / 2)
    lit, dark = (col(150, 144, 136), col(22, 21, 20))
    if state == "p": lit, dark = dark, col(92, 88, 84)
    c = np.where((bev > 0.01)[..., None], c * (1 - bev)[..., None] + np.where(top[..., None], lit, dark) * bev[..., None], c)
    ring = np.clip(m - inner, 0, 1)
    c = c * (1 - ring)[..., None] + col(12, 11, 10) * ring[..., None]
    # a fine engraved line around the face
    fine = np.clip(face - mask_poly(w, h, chamfer_pts(9, 10, w - 9, h - 10, c0 - 5)), 0, 1)
    c = c * (1 - 0.45 * fine)[..., None]
    if state == "p": c *= (1 - 0.35 * (1 - smooth(8, 20, yy)))[..., None]   # inner shadow at the top
    out = rgba(c, m)
    for x in (CAP * 0.55, w - CAP * 0.55):
        rivet(out, x, h / 2, 4.6, base=col(80, 77, 74) if state != "p" else col(62, 60, 58))
    if state == "d":
        g = out[..., :3].mean(axis=2, keepdims=True)
        out[..., :3] = g * 0.55 + 0.03
    return out


def enamel():
    """The lit (chosen) look's face: grey enamel the game tints with the banner colour."""
    w, h = BW, BH
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    face = mask_poly(w, h, chamfer_pts(5, 6, w - 5, h - 6, 7))
    v = yy / h
    lum = 0.95 - 0.45 * v + 0.1 * (1 - smooth(6, 14, yy))
    lum = lum * (0.93 + 0.07 * noise(w, h, beta=1.2, lo=6))
    glowc = 1 - smooth(0, 1, np.abs(xx - w / 2) / (w / 2))
    lum = lum + 0.08 * glowc
    c = np.repeat(lum[..., None], 3, axis=2)
    return rgba(c, face)


def rim():
    """Gold trim for the lit look: a bright line around the face and two brass rivets (not tinted)."""
    w, h = BW, BH
    out = np.zeros((h, w, 4))
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    a = mask_poly(w, h, chamfer_pts(4, 5, w - 4, h - 5, 8)) - mask_poly(w, h, chamfer_pts(6.2, 7.2, w - 6.2, h - 7.2, 6.5))
    a = np.clip(a, 0, 1)
    c = lerp(col(255, 226, 140), col(176, 120, 40), yy / h)
    out[..., :3] = c; out[..., 3] = a
    for x in (CAP * 0.55, w - CAP * 0.55):
        rivet(out, x, h / 2, 4.6, base=col(230, 180, 80), spec=1.0)
    return out


def glow_btn():
    """The hover light (drawn added): warm torch light from below, brightest along the lower edge."""
    w, h = BW, BH
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    face = mask_poly(w, h, chamfer_pts(4, 5, w - 4, h - 5, 8))
    v = yy / h
    a = (0.25 + 0.75 * smooth(0.2, 1.0, v)) * face
    edge = np.clip(face - mask_poly(w, h, chamfer_pts(7, 8, w - 7, h - 8, 6)), 0, 1)
    a = np.clip(a * 0.7 + edge * 0.8, 0, 1)
    c = lerp(col(255, 120, 30), col(255, 200, 110), 1 - v)
    return rgba(c, a)


def square(state, n=64):
    """A square iron frame for icon buttons (the sidebar's bottom row, the Treasure Bag, the close button)."""
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    m = mask_poly(n, n, chamfer_pts(1, 1, n - 1, n - 1, 8))
    inner = mask_poly(n, n, chamfer_pts(7, 7, n - 7, n - 7, 5))
    hs = shade_from_height(hammer(n, n, cell=5), 2.4)
    base = lerp(col(108, 104, 98), col(46, 44, 42), yy / n)
    if state == "p": base = lerp(col(40, 38, 37), col(70, 67, 64), yy / n)
    c = base * (1 + np.clip(hs, -0.3, 0.3))[..., None]
    ring = np.clip(m - mask_poly(n, n, chamfer_pts(3, 3, n - 3, n - 3, 7)), 0, 1)
    c = c * (1 - ring)[..., None] + col(10, 9, 9) * ring[..., None]
    c = c * (1 - inner)[..., None] + col(8, 7, 7) * inner[..., None]
    a = np.clip(m - inner * 0.0, 0, 1)
    out = rgba(c, a)
    out[..., 3] = np.where(inner > 0.5, 0.9, out[..., 3])
    for (x, y) in ((4.5, 4.5), (n - 4.5, 4.5), (4.5, n - 4.5), (n - 4.5, n - 4.5)):
        rivet(out, x, y, 2.6, base=col(96, 92, 88))
    return out


def close_btn(state, n=64):
    out = square(state, n)
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    # an engraved X, lit (red-hot when hovered is the glow's job)
    d1 = np.abs((xx - yy)) / np.sqrt(2)
    d2 = np.abs((xx + yy - n)) / np.sqrt(2)
    inx = (np.abs(xx - n / 2) < n * 0.24) & (np.abs(yy - n / 2) < n * 0.24)
    x = np.clip(1 - (np.minimum(d1, d2) - 3.4), 0, 1) * inx
    off = 1 if state == "p" else 0
    x = np.roll(np.roll(x, off, 0), off, 1)
    c = col(214, 196, 160) if state != "p" else col(170, 150, 120)
    sh = np.roll(np.roll(x, 2, 0), 2, 1)
    out[..., :3] = out[..., :3] * (1 - 0.8 * sh)[..., None]
    out[..., :3] = out[..., :3] * (1 - x)[..., None] + c * x[..., None]
    return out


def check_box(n=64):
    """A check box: a thick bright iron frame (it is shown small), a dark well with a thin bronze line."""
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    m = mask_poly(n, n, chamfer_pts(2, 2, n - 2, n - 2, 9))
    inner = mask_poly(n, n, chamfer_pts(13, 13, n - 13, n - 13, 4))
    line = np.clip(mask_poly(n, n, chamfer_pts(11, 11, n - 11, n - 11, 5)) - inner, 0, 1)
    hs = shade_from_height(hammer(n, n, cell=6), 2.2)
    base = lerp(col(150, 145, 136), col(74, 70, 66), yy / n)
    c = base * (1 + np.clip(hs, -0.3, 0.3))[..., None]
    edge = np.clip(m - mask_poly(n, n, chamfer_pts(4, 4, n - 4, n - 4, 8)), 0, 1)
    c = c * (1 - edge)[..., None] + col(14, 12, 11) * edge[..., None]
    c = c * (1 - line)[..., None] + col(170, 128, 70) * line[..., None]
    c = c * (1 - inner)[..., None] + lerp(col(4, 4, 4), col(22, 19, 17), yy / n) * inner[..., None]
    return rgba(c, m)


def check_mark(n=64):
    """A gold check for the check boxes."""
    def d(dr, s):
        w = 7 * s
        dr.line([(16 * s, 33 * s), (28 * s, 46 * s), (50 * s, 16 * s)], fill=(255, 214, 110, 255), width=int(w), joint="curve")
    im = supersample(d, n, n)
    a = np.asarray(im).astype(float) / 255
    sh = np.roll(np.roll(a[..., 3], 2, 0), 2, 1)
    out = np.zeros((n, n, 4))
    out[..., 3] = np.maximum(a[..., 3], sh * 0.7)
    yy = np.mgrid[0:n, 0:n][0] / n
    gold = lerp(col(255, 236, 160), col(210, 140, 40), yy)
    out[..., :3] = gold * a[..., 3:4]
    return out


# ---------------------------------------------------------------- cloth
def weave(w, h, rng=RNG):
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    wv = 0.5 + 0.25 * np.sin(xx * 2 * np.pi / 3.0) + 0.25 * np.sin(yy * 2 * np.pi / 3.0)
    return wv


def pennant(w=512, h=128):
    """A cloth war pennant (grey, the game tints it): swallowtail at the right end, folds, an embroidered hem."""
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    notch = 46
    m = mask_poly(w, h, [(0, 2), (w - 2, 2), (w - notch, h / 2), (w - 2, h - 2), (0, h - 2)])
    fold = 0.86 + 0.14 * np.sin(xx / w * 2 * np.pi * 2.6 + 0.6) * (0.6 + 0.4 * np.sin(yy / h * np.pi))
    fold += 0.05 * np.sin(xx / w * 2 * np.pi * 7.1 + 1.3)
    nz = noise(w, h, beta=1.3, lo=4, ax=1.0, ay=0.35)
    lum = 0.72 * fold * (0.9 + 0.1 * nz) * (0.94 + 0.06 * weave(w, h))
    hem = ((np.abs(yy - 13) < 3.0) | (np.abs(yy - (h - 14)) < 3.0)).astype(float)
    lum = lum * (1 + 0.35 * hem)
    lum *= (0.6 + 0.4 * smooth(0, 60, xx))          # shadow by the pole
    lum *= (1 - 0.35 * (1 - smooth(0, 8, np.minimum(yy, h - yy))))
    c = np.repeat(lum[..., None], 3, axis=2)
    return rgba(c, m)


def pennant_trim(w=512, h=128):
    """Gold embroidery along the pennant's hems and tail (not tinted; shown on the chosen one)."""
    notch = 46
    def d(dr, s):
        g = (240, 196, 96, 255)
        for y in (13, h - 14):
            dr.line([(0, y * s), ((w - 2 - notch * abs(y - h / 2) / (h / 2) * 0 - (notch * (1 - abs(y - h / 2) / (h / 2)))) * s, y * s)], fill=g, width=int(3.2 * s))
        dr.line([((w - 8) * s, 6 * s), ((w - notch - 6) * s, h / 2 * s), ((w - 8) * s, (h - 6) * s)], fill=g, width=int(3.2 * s))
    im = supersample(d, w, h)
    a = np.asarray(im).astype(float) / 255
    out = np.zeros((h, w, 4))
    yy = np.mgrid[0:h, 0:w][0].astype(float)
    out[..., :3] = lerp(col(255, 230, 150), col(200, 140, 50), (yy % 32) / 32)
    out[..., 3] = a[..., 3]
    return out


def standard(w=256, h=512):
    """The tall hanging war banner at the top of the sidebar (grey, tinted): folds, a point at the foot."""
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    pt = 70
    m = mask_poly(w, h, [(4, 0), (w - 4, 0), (w - 4, h - pt), (w / 2, h - 4), (4, h - pt)])
    fold = 0.82 + 0.18 * np.sin(xx / w * 2 * np.pi * 2.0 + 0.9)
    fold += 0.06 * np.sin(xx / w * 2 * np.pi * 5.3 + 0.2)
    nz = noise(w, h, beta=1.3, lo=4, ax=0.35, ay=1.0)
    lum = 0.74 * fold * (0.9 + 0.1 * nz) * (0.94 + 0.06 * weave(w, h))
    lum *= (0.55 + 0.45 * smooth(0, 40, yy))         # shadow under the bar
    c = np.repeat(lum[..., None], 3, axis=2)
    return rgba(c, m)


def standard_trim(w=256, h=512):
    pt = 70
    def d(dr, s):
        g = (236, 190, 90, 255)
        k = 14
        dr.line([(k * s, 0), (k * s, (h - pt - 4) * s), (w / 2 * s, (h - 18) * s), ((w - k) * s, (h - pt - 4) * s), ((w - k) * s, 0)],
                fill=g, width=int(4 * s), joint="curve")
        k = 24
        dr.line([(k * s, 0), (k * s, (h - pt - 12) * s), (w / 2 * s, (h - 34) * s), ((w - k) * s, (h - pt - 12) * s), ((w - k) * s, 0)],
                fill=g, width=int(1.6 * s), joint="curve")
    im = supersample(d, w, h)
    a = np.asarray(im).astype(float) / 255
    out = np.zeros((h, w, 4))
    yy = np.mgrid[0:h, 0:w][0].astype(float)
    out[..., :3] = lerp(col(255, 228, 150), col(190, 130, 45), (yy % 64) / 64)
    out[..., 3] = a[..., 3]
    return out


def rod(w=256, h=32):
    """An iron rod with round finials (the standard hangs from it)."""
    out = np.zeros((h, w, 4))
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    t = (yy - h / 2) / (h * 0.18)
    cyl = np.abs(t) < 1
    nz = np.sqrt(np.clip(1 - t * t, 0, 1))
    lum = 0.25 + 0.9 * np.clip(-t * 0.5 + nz * 0.8, 0, 1)
    c = IRON[None, None, :] * lum[..., None] * 1.3
    out[..., :3] = c; out[..., 3] = cyl * (xx > 10) * (xx < w - 10)
    for x in (12, w - 12):
        rivet(out, x, h / 2, h * 0.32, base=col(110, 104, 96))
    return out


def pole(w=32, h=256):
    """The sidebar's vertical iron pole (stretched)."""
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    t = (xx - w / 2) / (w * 0.3)
    nz = np.sqrt(np.clip(1 - t * t, 0, 1))
    lum = 0.2 + 0.95 * np.clip(-t * 0.55 + nz * 0.75, 0, 1)
    c = IRON[None, None, :] * lum[..., None] * 1.25
    a = np.clip((1 - np.abs(t)) * w * 0.3, 0, 1)
    return rgba(c, a)


def ring(n=32):
    """An iron ring where a pennant hangs on the pole."""
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    d = np.sqrt((xx - n / 2 + 0.5) ** 2 + (yy - n / 2 + 0.5) ** 2)
    r0, r1 = n * 0.26, n * 0.44
    a = np.clip(d - r0 + 1, 0, 1) * np.clip(r1 - d + 1, 0, 1)
    t = (d - (r0 + r1) / 2) / ((r1 - r0) / 2)
    lum = 0.3 + 0.9 * np.clip(0.7 - 0.5 * t - 0.4 * (yy - n / 2) / n, 0, 1)
    c = IRON[None, None, :] * lum[..., None] * 1.3
    return rgba(c, a)


def medal(n=128):
    """A round iron frame for the compact window's round tab buttons: a hammered band with six rivets,
    its hole as big as the icon (0.76 of the button)."""
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    cx = cy = n / 2 - 0.5
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    r0, r1 = n * 0.365, n * 0.49
    a = np.clip(d - r0 + 1, 0, 1) * np.clip(r1 - d + 1, 0, 1)
    hs = shade_from_height(hammer(n, n, cell=7), 2.0)
    t = (d - (r0 + r1) / 2) / ((r1 - r0) / 2)          # -1 inside edge .. 1 outside edge
    lum = 0.55 + 0.45 * np.clip(-(yy - cy) / n * 2.2, -1, 1) * np.sign(-t + 0.0001) * 0.6 + 0.25 * (1 - t * t)
    base = col(120, 115, 108) * lum[..., None] * (1 + np.clip(hs, -0.3, 0.3))[..., None]
    for rr in (r0 + 1.2, r1 - 1.2):
        e = np.clip(1.4 - np.abs(d - rr), 0, 1)
        base = base * (1 - e)[..., None] + col(14, 12, 11) * e[..., None]
    out = rgba(base, a)
    import math
    for k in range(6):
        ang = math.pi / 6 + k * math.pi / 3
        rivet(out, cx + math.cos(ang) * (r0 + r1) / 2, cy + math.sin(ang) * (r0 + r1) / 2, 3.4, base=col(110, 104, 98))
    return out


# ---------------------------------------------------------------- lights, bars and small parts
def radial(n=256, power=1.6):
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    d = np.sqrt((xx - n / 2 + 0.5) ** 2 + (yy - n / 2 + 0.5) ** 2) / (n / 2)
    a = np.clip(1 - d, 0, 1) ** power
    return rgba(np.ones((n, n, 3)), a)


def floor_glow(w=256, h=64):
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    a = np.clip(1 - d, 0, 1) ** 1.3
    return rgba(np.ones((h, w, 3)), a)


def vignette(n=256):
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    dx = np.abs(xx - n / 2 + 0.5) / (n / 2); dy = np.abs(yy - n / 2 + 0.5) / (n / 2)
    d = np.maximum(dx, dy) * 0.55 + np.sqrt(dx * dx + dy * dy) * 0.45
    a = smooth(0.55, 1.05, d) * 0.9
    return rgba(np.zeros((n, n, 3)), a)


def fade(h=128, w=8):
    """Black at the bottom fading to nothing at the top (names over a fade, the bottom of the showcases)."""
    yy = np.mgrid[0:h, 0:w][0].astype(float)
    a = smooth(0, 1, yy / h) ** 1.4
    return rgba(np.zeros((h, w, 3)), a)


def bar_fill(w=256, h=32):
    """A status bar fill (grey, tinted by the bar's colour): a glassy top, hammered body, dark foot."""
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    v = yy / h
    lum = 0.95 - 0.5 * v + 0.35 * (1 - smooth(0.05, 0.42, v)) * smooth(0, 0.05, v)
    lum *= 0.94 + 0.06 * noise(w, h, beta=1.0, lo=6, ax=0.3)
    lum *= 1 - 0.5 * (1 - smooth(0, 0.12, 1 - v))
    c = np.repeat(lum[..., None], 3, axis=2)
    return rgba(c)


def rule(w=256, h=16):
    """A short gold rule with a diamond in the middle (under the page title, between sidebar sections)."""
    def d(dr, s):
        g = (214, 170, 80, 255)
        dr.line([(8 * s, h / 2 * s), ((w / 2 - 12) * s, h / 2 * s)], fill=g, width=int(1.6 * s))
        dr.line([((w / 2 + 12) * s, h / 2 * s), ((w - 8) * s, h / 2 * s)], fill=g, width=int(1.6 * s))
        c = w / 2
        dr.polygon([((c - 7) * s, h / 2 * s), (c * s, (h / 2 - 6) * s), ((c + 7) * s, h / 2 * s), (c * s, (h / 2 + 6) * s)], fill=(240, 200, 110, 255))
    im = supersample(d, w, h)
    a = np.asarray(im).astype(float) / 255
    xx = np.mgrid[0:h, 0:w][1].astype(float)
    fadex = smooth(0, 60, xx) * smooth(0, 60, w - xx)
    out = a.copy(); out[..., 3] *= np.maximum(fadex, (np.abs(xx - w / 2) < 16))
    return out


def line_r(w=512, h=16):
    """A long thin bronze line that fades in from the left and ends in a small diamond (page titles, sections)."""
    def d(dr, s):
        g = (214, 170, 84, 255)
        dr.line([(0, h / 2 * s), ((w - 14) * s, h / 2 * s)], fill=g, width=int(1.5 * s))
        c = w - 8
        dr.polygon([((c - 6) * s, h / 2 * s), (c * s, (h / 2 - 5) * s), ((c + 6) * s, h / 2 * s), (c * s, (h / 2 + 5) * s)], fill=(240, 200, 110, 255))
    im = supersample(d, w, h)
    a = np.asarray(im).astype(float) / 255
    xx = np.mgrid[0:h, 0:w][1].astype(float)
    a[..., 3] *= np.maximum(smooth(0, w * 0.5, xx), (xx > w - 20))
    return a


def crest(n=128):
    """The war standard's emblem, embroidered in gold: two crossed swords behind a fierce cat's head."""
    import math
    def d(dr, s):
        ink, gold, gold2, dgold = (40, 22, 8, 255), (238, 188, 84, 255), (255, 228, 156, 255), (186, 124, 40, 255)
        def sword(angle):
            ca, sa = math.cos(angle), math.sin(angle)
            def P(x, y):  # sword space (y along the blade, 0 at the guard) -> picture
                return ((n / 2 + x * ca - y * sa) * s, (n / 2 + 18 + x * sa + y * ca) * s)
            for pad, col in ((3.0, ink), (0, gold)):
                dr.polygon([P(-4.5 - pad, 0), P(4.5 + pad, 0), P(4.5 + pad, -66 - pad), P(0, -80 - pad * 1.6), P(-4.5 - pad, -66 - pad)], fill=col)
                dr.polygon([P(-16 - pad, -pad - 1), P(16 + pad, -pad - 1), P(16 + pad, 5 + pad), P(-16 - pad, 5 + pad)], fill=col)
                dr.polygon([P(-3 - pad, 5), P(3 + pad, 5), P(3 + pad, 18 + pad), P(-3 - pad, 18 + pad)], fill=col)
                r = 5 + pad
                cx, cy = P(0, 22)
                dr.ellipse([cx - r * s, cy - r * s, cx + r * s, cy + r * s], fill=col)
            dr.line([P(0, -6), P(0, -68)], fill=gold2, width=int(1.6 * s))
        sword(math.radians(-42)); sword(math.radians(42))
        # the cat's head: angular, ears up, narrowed eyes
        cx, cy = n / 2, n / 2 + 10
        def head(pad):
            return [((cx - 25 - pad) * s, (cy - 8) * s), ((cx - 24 - pad) * s, (cy - 40 - pad * 1.5) * s), ((cx - 9) * s, (cy - 25 - pad) * s),
                    ((cx + 9) * s, (cy - 25 - pad) * s), ((cx + 24 + pad) * s, (cy - 40 - pad * 1.5) * s), ((cx + 25 + pad) * s, (cy - 8) * s),
                    ((cx + 18 + pad) * s, (cy + 10 + pad) * s), (cx * s, (cy + 19 + pad) * s), ((cx - 18 - pad) * s, (cy + 10 + pad) * s)]
        dr.polygon(head(3.5), fill=ink)
        dr.polygon(head(0), fill=gold)
        for sx in (-1, 1):
            dr.polygon([((cx + sx * 20) * s, (cy - 32) * s), ((cx + sx * 20) * s, (cy - 17) * s), ((cx + sx * 11) * s, (cy - 21) * s)], fill=dgold)
            # eyes: slanted, narrowed
            dr.polygon([((cx + sx * 4) * s, (cy - 5) * s), ((cx + sx * 18) * s, (cy - 11) * s), ((cx + sx * 15) * s, (cy - 3) * s), ((cx + sx * 7) * s, (cy - 1) * s)], fill=ink)
            dr.polygon([((cx + sx * 10) * s, (cy - 6) * s), ((cx + sx * 14) * s, (cy - 8) * s), ((cx + sx * 13) * s, (cy - 4) * s)], fill=gold2)
        dr.polygon([((cx - 4) * s, (cy + 5) * s), ((cx + 4) * s, (cy + 5) * s), (cx * s, (cy + 9) * s)], fill=ink)
        dr.line([(cx * s, (cy + 9) * s), (cx * s, (cy + 12) * s)], fill=ink, width=int(2 * s))
        for sx in (-1, 1):
            dr.line([((cx + sx * 7) * s, (cy + 6) * s), ((cx + sx * 22) * s, (cy + 3) * s)], fill=dgold, width=int(1.4 * s))
            dr.line([((cx + sx * 7) * s, (cy + 9) * s), ((cx + sx * 21) * s, (cy + 10) * s)], fill=dgold, width=int(1.4 * s))
    im = supersample(d, n, n)
    a = np.asarray(im).astype(float) / 255
    yy = np.mgrid[0:n, 0:n][0].astype(float) / n
    a[..., :3] *= (1.1 - 0.3 * yy)[..., None] * (0.92 + 0.08 * weave(n, n))[..., None]
    sh = np.roll(np.roll(a[..., 3], 3, 0), 2, 1)
    out = np.zeros_like(a)
    out[..., 3] = np.maximum(a[..., 3], sh * 0.55)
    out[..., :3] = a[..., :3] * (a[..., 3:4] / np.maximum(out[..., 3:4], 1e-6))
    return np.clip(out, 0, 1)


def sign(w=512, h=128):
    """The Casino's sign: a dark wood board bound with iron, hung on two chains (the top tenth is the chains)."""
    out = np.zeros((h, w, 4))
    top = int(h * 0.12)
    bd = wood(w, 128, planks=3)[:h - top - 2]
    m = mask_poly(w, h, chamfer_pts(3, top, w - 3, h - 3, 14))
    board = np.zeros((h, w, 4))
    board[top:top + bd.shape[0]] = bd
    board[..., :3] *= 1.15
    board[..., 3] = m
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    # iron bands across both ends
    for x0 in (22, w - 46):
        bandm = (xx >= x0) & (xx < x0 + 24) & (m > 0.5)
        bc = IRON * (1.05 - 0.4 * np.abs(xx - x0 - 12) / 12)[..., None]
        board[..., :3] = np.where(bandm[..., None], bc, board[..., :3])
    rimm = np.clip(m - mask_poly(w, h, chamfer_pts(8, top + 5, w - 8, h - 8, 11)), 0, 1)
    board[..., :3] = board[..., :3] * (1 - rimm)[..., None] + IRON * 0.9 * rimm[..., None]
    out = board
    for x0 in (22, w - 46):
        for y in (top + 14, h - 16):
            rivet(out, x0 + 12, y, 4.2)
    # chains
    for x in (60, w - 60):
        for k in range(3):
            y = k * (top / 3) + 2
            sub = np.zeros((h, w, 4))
            yy2 = yy - y - 3; xx2 = xx - x
            d = np.sqrt((xx2 / 3.2) ** 2 + (yy2 / 4.2) ** 2)
            a = np.clip(1.2 - np.abs(d - 0.8) * 4, 0, 1)
            out[..., :3] = out[..., :3] * (1 - a)[..., None] + IRON * 1.4 * a[..., None]
            out[..., 3] = np.maximum(out[..., 3], a)
    return out


# ---------------------------------------------------------------- the polish pass (own random stream, so the
# pictures above come out the same as before)
RNG2 = np.random.default_rng(2027)


def hall(n=512):
    """The window's back wall: big dark slabs, quiet joints, soft mottling; tileable. Much calmer than stone()."""
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    rows, bw = 3, n / 2
    rh = n / rows
    row = (yy // rh).astype(int)
    off = (row % 2) * bw / 2 + (row == 2) * bw / 4
    bx = ((xx + off) % bw)
    by = yy % rh
    bid = (row * 5 + ((xx + off) // bw).astype(int) * 3) % 7
    de = np.minimum(np.minimum(bx, bw - bx), np.minimum(by, rh - by))
    mott = noise(n, n, beta=2.0, lo=1, rng=RNG2)
    grain = noise(n, n, beta=1.1, lo=16, rng=RNG2)
    hf = smooth(0, 5, de) * 0.6 + mott * 0.25 + grain * 0.08
    lit = shade_from_height(hf, 4)
    tone = 0.94 + (bid / 6.0 - 0.5) * 0.08
    base = lerp(col(17, 16, 16), col(33, 30, 28), mott * 0.75 + grain * 0.25)
    c = base * tone[..., None] * (1 + np.clip(lit, -0.35, 0.35)[..., None])
    groove = 1 - smooth(0.4, 2.6, de)
    c *= (1 - 0.45 * groove)[..., None]
    c *= col(255, 246, 238)
    return rgba(c)


def chess_board(n=512):
    """The chess board in this look: bone and oak squares (bone in the a8 corner, as the game's board), an iron
    rim 12/456 of the picture wide with a thin gold line inside it."""
    rim = n * 12 / 456
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    sq = (n - 2 * rim) / 8
    fx, fy = (xx - rim) / sq, (yy - rim) / sq
    inside = (fx >= 0) & (fx < 8) & (fy >= 0) & (fy < 8)
    light = ((np.floor(fx) + np.floor(fy)) % 2 == 0)
    marble = noise(n, n, beta=1.6, lo=3, rng=RNG2)
    grain = noise(n, n, beta=1.3, lo=2, ax=0.12, ay=1.0, rng=RNG2)
    bone = lerp(col(196, 180, 150), col(222, 208, 180), marble)
    oak = lerp(col(98, 68, 46), col(134, 96, 64), grain)
    c = np.where(light[..., None], bone, oak)
    # a soft inner bevel on each square
    ex = np.minimum(fx - np.floor(fx), np.ceil(fx) - fx) * sq
    ey = np.minimum(fy - np.floor(fy), np.ceil(fy) - fy) * sq
    e = np.minimum(ex, ey)
    c = c * (0.9 + 0.1 * smooth(0, 3, e))[..., None]
    # the rim: hammered iron, lit from the top left
    d = np.minimum(np.minimum(xx, n - 1 - xx), np.minimum(yy, n - 1 - yy))
    hs = shade_from_height(hammer(n, n, cell=9, rng=RNG2), 1.6)
    t = d / rim
    lum = 0.55 + 0.35 * (1 - t) * (xx + yy < n) + 0.1 * np.clip(hs, -1, 1)
    iron = col(84, 80, 76) * lum[..., None]
    outer = np.clip(1.2 - d, 0, 1)
    iron = iron * (1 - outer)[..., None] + col(10, 9, 8) * outer[..., None]
    c = np.where(inside[..., None], c, iron)
    gold = np.clip(1.3 - np.abs(d - (rim - 1.5)), 0, 1) * (d < rim)
    c = c * (1 - gold)[..., None] + col(214, 170, 84) * gold[..., None]
    out = rgba(c)
    for (px, py) in ((rim / 2, rim / 2), (n - rim / 2, rim / 2), (rim / 2, n - rim / 2), (n - rim / 2, n - rim / 2)):
        rivet(out, px, py, rim * 0.33, base=col(120, 112, 100))
    return out


def tile(w=128, h=64):
    """A stat tile: a dark inset with a lit bronze hairline on top and a shade at the foot (stretched)."""
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    v = yy / h
    c = lerp(col(24, 21, 19), col(12, 11, 10), v)
    d = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
    edge = np.clip(1.5 - d, 0, 1)
    c = c * (1 - edge)[..., None] + col(96, 78, 52) * edge[..., None]
    top = np.clip(1.5 - np.abs(yy - 1), 0, 1) * smooth(0, 30, xx) * smooth(0, 30, w - xx)
    c = c * (1 - top)[..., None] + col(214, 170, 84) * top[..., None]
    return rgba(c)


def tray(w=512, h=64):
    """The ability bar's tray: a dark iron trough with bevelled lips and faded ends (stretched)."""
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    v = yy / h
    lum = 0.32 + 0.25 * np.exp(-((v - 0.12) / 0.08) ** 2) - 0.12 * v + 0.2 * np.exp(-((v - 0.9) / 0.06) ** 2)
    hs = shade_from_height(hammer(w, h, cell=8, rng=RNG2), 1.2)
    c = col(70, 66, 62) * (lum * (1 + 0.15 * np.clip(hs, -1, 1)))[..., None]
    a = smooth(0, 60, xx) * smooth(0, 60, w - xx)
    return rgba(c, a * 0.95)


def main():
    os.makedirs(OUT, exist_ok=True)
    stone()   # (no longer shipped: hall() is the wall; still drawn so the random stream below stays the same)
    put("wood", wood())
    put("pillar", pillar())
    put("edge_iron", edge_file(64, True))
    put("edge_card", card_edge(32))
    put("band", band_h())
    put("corner", corner())
    for s in ("n", "p", "d"): put("btn_" + s, plate(s))
    put("btn_enamel", enamel()); put("btn_rim", rim()); put("btn_glow", glow_btn())
    put("sq_n", square("n")); put("sq_p", square("p"))
    put("close_n", close_btn("n")); put("close_p", close_btn("p"))
    put("check_box", check_box()); put("check_mark", check_mark())
    put("pennant", pennant()); put("pennant_trim", pennant_trim())
    put("standard", standard()); put("standard_trim", standard_trim())
    put("rod", rod()); put("pole", pole()); put("medal", medal())
    put("radial", radial()); put("floor", floor_glow()); put("vignette", vignette()); put("fade", fade())
    put("bar", bar_fill()); put("rule", rule()); put("line", line_r()); put("crest", crest()); put("sign", sign())
    put("white", rgba(np.ones((8, 8, 3))))
    put("hall", hall()); put("chess_board", chess_board()); put("tile", tile()); put("tray", tray())
    for name, im in ART.items():
        w, h = im.size
        assert w & (w - 1) == 0 and h & (h - 1) == 0 and max(w, h) <= 1024, name
        write_tga(im, os.path.join(OUT, name + ".tga"))
    if len(sys.argv) > 1:
        # a contact sheet on a mid grey, to look at
        pad, x, y, rowh = 12, 12, 12, 0
        sheet = Image.new("RGBA", (1600, 1500), (60, 60, 64, 255))
        for name, im in ART.items():
            s = im if max(im.size) <= 512 else im.resize((im.size[0] // 2, im.size[1] // 2))
            if x + s.size[0] > 1600 - pad: x, y, rowh = pad, y + rowh + pad + 14, 0
            sheet.alpha_composite(s, (x, y + 14))
            ImageDraw.Draw(sheet).text((x, y), name, fill=(255, 255, 255, 255))
            x += s.size[0] + pad; rowh = max(rowh, s.size[1])
        sheet.save(sys.argv[1])
    print("wrote", len(ART), "pictures to", OUT)


if __name__ == "__main__":
    main()
