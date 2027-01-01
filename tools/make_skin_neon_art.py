#!/usr/bin/env python3
"""The Neon Arcade skin's art (Skin_neon.lua): Art/skin/neon/*.tga.

Everything is drawn here from numbers (no source pictures): the chamfered panel edge (WoW's 8-piece backdrop
edge: left, right, top, bottom, then the four corners; the top and bottom pieces are stored like the left and
right ones, the game turns them), the glassy panel fill, the accent gradients, glows, bars, the check box, the
close button, the chamfered icon tile, the Casino's neon sign, the chess board and the wordmark.

  python3 tools/make_skin_neon_art.py
"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from make_art import write_tga

OUT = os.path.join(ROOT, "Art", "skin", "neon")
FONTS = os.path.join(ROOT, "Fonts")
SS = 4   # drawn this many times larger, then scaled down (smooth edges)

CYAN = np.array([34, 229, 255], np.float32) / 255
MAGENTA = np.array([255, 61, 242], np.float32) / 255
INK = np.array([11, 14, 26], np.float32) / 255


def save(arr, name):
    """arr: h x w x 4 floats 0..1 (straight alpha) at SS times the size"""
    im = Image.fromarray((np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
    if SS > 1 and arr.shape[0] % SS == 0 and arr.shape[1] % SS == 0 and arr.shape[0] >= SS * 8:
        # premultiplied downscale, so transparent pixels don't darken the edges
        a = np.asarray(im).astype(np.float32) / 255
        pm = a.copy(); pm[..., :3] *= pm[..., 3:4]
        h, w = a.shape[0] // SS, a.shape[1] // SS
        pm = pm.reshape(h, SS, w, SS, 4).mean(axis=(1, 3))
        rgb = np.where(pm[..., 3:4] > 1e-4, pm[..., :3] / np.maximum(pm[..., 3:4], 1e-4), 0)
        out = np.concatenate([rgb, pm[..., 3:4]], axis=2)
        im = Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
    os.makedirs(OUT, exist_ok=True)
    write_tga(im, os.path.join(OUT, name + ".tga"))
    return im


def grid(w, h):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return (x + 0.5) / SS, (y + 0.5) / SS   # in output pixels


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- the chamfered edge (8 pieces of 32)
P = 32
LINE = 3.2          # the line, in piece pixels (edgeSize 12: 1.2 UI px)
GLOW = 12.0         # the inner glow behind it
CHAMFER = 16.0      # half the piece: with insets of a quarter of the edge size, the centre's corner touches the cut


def edge_piece(kind):
    x, y = grid(P * SS, P * SS)
    inf = np.full_like(x, 1e9)
    if kind == "L": d = x
    elif kind == "R": d = P - x
    elif kind == "TL": d = np.minimum(np.minimum(x, y), (x + y - CHAMFER) / math.sqrt(2))
    elif kind == "TR": d = np.minimum(y, P - x)
    elif kind == "BL": d = np.minimum(x, P - y)
    elif kind == "BR":
        xx, yy = P - x, P - y
        d = np.minimum(np.minimum(xx, yy), (xx + yy - CHAMFER) / math.sqrt(2))
    # the band between the line and the backdrop's centre (inset a quarter of the edge: 8 px here) is filled
    # dark, so nothing under the panel shows through it; the glow of the line lies over band and centre
    INSET = P / 4.0
    if kind in ("L",): outside = x < INSET
    elif kind == "R": outside = x > P - INSET
    elif kind == "TL": outside = (x < INSET) | (y < INSET)
    elif kind == "TR": outside = (y < INSET) | (x > P - INSET)
    elif kind == "BL": outside = (x < INSET) | (y > P - INSET)
    else: outside = (x > P - INSET) | (y > P - INSET)
    inside = d >= 0
    glow = np.zeros_like(x)
    glow[inside & (d < LINE)] = 1.0
    g = inside & (d >= LINE)
    glow[g] = 0.34 * (1 - smooth(LINE, LINE + GLOW, d[g])) ** 1.6
    fill = np.where(inside & outside & (d >= LINE * 0.5), 0.88, 0.0)
    a = glow + fill * (1 - glow)
    v = np.where(a > 1e-4, glow / np.maximum(a, 1e-4), 1.0)   # white glow over a black band
    arr = np.ones(x.shape + (4,), np.float32)
    arr[..., 0] = arr[..., 1] = arr[..., 2] = v
    arr[..., 3] = a
    return arr


def make_edge():
    pieces = [edge_piece(k) for k in ("L", "R", "L", "R", "TL", "TR", "BL", "BR")]
    save(np.concatenate(pieces, axis=1), "edge")


def make_bg():
    # the glass: brighter at the top, a soft sheen in the first fifth (multiplied by the backdrop colour)
    x, y = grid(32 * SS, 128 * SS)
    t = y / 128
    v = 1.0 - 0.30 * t
    v = v + 0.10 * (1 - smooth(0.0, 0.22, t))
    arr = np.ones(x.shape + (4,), np.float32)
    arr[..., 0] = arr[..., 1] = arr[..., 2] = np.clip(v, 0, 1)
    save(arr, "bg")


def gradient_h(w, h, c1, c2):
    x, y = grid(w * SS, h * SS)
    t = (x / w)[..., None]
    arr = np.ones(x.shape + (4,), np.float32)
    arr[..., :3] = c1 * (1 - t) + c2 * t
    return arr


def make_accents():
    save(gradient_h(256, 16, CYAN, MAGENTA), "accent_h")
    x, y = grid(16 * SS, 256 * SS)
    t = (y / 256)[..., None]
    arr = np.ones(x.shape + (4,), np.float32); arr[..., :3] = CYAN * (1 - t) + MAGENTA * t
    save(arr, "accent_v")
    # the accent fading out to the right (the lit sidebar row, the lit tab's wash)
    a = gradient_h(256, 16, CYAN, MAGENTA)
    x, _ = grid(256 * SS, 16 * SS)
    a[..., 3] = (1 - x / 256) ** 1.3
    save(a, "accent_fade")


def make_glows():
    x, y = grid(256 * SS, 256 * SS)
    r = np.hypot(x - 128, y - 128) / 128
    arr = np.ones(x.shape + (4,), np.float32)
    arr[..., 3] = np.clip(1 - r, 0, 1) ** 2.2
    save(arr, "glow")
    # the floor under a model: a flat ellipse
    x, y = grid(256 * SS, 64 * SS)
    r = np.hypot((x - 128) / 128, (y - 32) / 32)
    arr = np.ones(x.shape + (4,), np.float32)
    arr[..., 3] = np.clip(1 - r, 0, 1) ** 1.5
    save(arr, "floor")
    # the vignette: dark edges, a clear middle
    x, y = grid(256 * SS, 256 * SS)
    r = np.maximum(np.abs(x - 128) / 128, np.abs(y - 128) / 128) * 0.55 + np.hypot((x - 128) / 128, (y - 128) / 128) * 0.45
    arr = np.zeros(x.shape + (4,), np.float32)
    arr[..., 3] = smooth(0.62, 1.05, r) * 0.85
    save(arr, "vignette")
    # a fade from clear (top) to black (bottom), for a name over a picture
    x, y = grid(16 * SS, 128 * SS)
    arr = np.zeros(x.shape + (4,), np.float32)
    arr[..., 3] = smooth(0.0, 1.0, y / 128) ** 1.4
    save(arr, "fade_b")


def make_bars():
    x, y = grid(256 * SS, 32 * SS)
    t = y / 32
    v = np.where(t < 0.45, 1.0 - 0.1 * t, 0.80 - 0.25 * (t - 0.45))
    v = v + 0.25 * np.exp(-((t - 0.12) / 0.07) ** 2)
    arr = np.ones(x.shape + (4,), np.float32)
    arr[..., 0] = arr[..., 1] = arr[..., 2] = np.clip(v, 0, 1)
    save(arr, "bar")
    acc = gradient_h(256, 32, CYAN, MAGENTA)
    acc[..., :3] *= np.clip(v, 0, 1.2)[..., None]
    acc[..., :3] = np.clip(acc[..., :3], 0, 1)
    save(acc, "bar_accent")


def chamfer_mask(w, h, c, x, y):
    """inside a w x h box with its top-left and bottom-right corners cut by c"""
    return (x + y >= c) & ((w - x) + (h - y) >= c) & (x >= 0) & (y >= 0) & (x <= w) & (y <= h)


def chamfer_dist(w, h, c, x, y):
    return np.minimum.reduce([x, y, w - x, h - y, (x + y - c) / math.sqrt(2), ((w - x) + (h - y) - c) / math.sqrt(2)])


def make_tiles():
    # a chamfered icon tile: line and inner glow (tinted by its vertex colour), and the same shape filled
    S = 64
    x, y = grid(S * SS, S * SS)
    d = chamfer_dist(S - 2, S - 2, 18, x - 1, y - 1)
    arr = np.ones(x.shape + (4,), np.float32)
    a = np.zeros_like(x)
    a[(d >= 0) & (d < 2.4)] = 1
    g = d >= 2.4
    a[g] = 0.38 * (1 - smooth(2.4, 14, d[g])) ** 1.5
    arr[..., 3] = a
    save(arr, "tile")
    fill = np.ones(x.shape + (4,), np.float32)
    fill[..., 3] = smooth(-0.6, 0.6, d)
    save(fill, "tile_fill")


def make_check():
    S = 32
    x, y = grid(S * SS, S * SS)
    # the box: 16 px, chamfered, in the middle of the 32 (as WoW's check box art)
    bx, by = x - 8, y - 8
    d = chamfer_dist(16, 16, 6, bx, by)
    arr = np.zeros(x.shape + (4,), np.float32)
    fillm = d >= 0
    arr[fillm, :3] = INK * 1.6; arr[fillm, 3] = 0.95
    line = (d >= 0) & (d < 1.4)
    arr[line, :3] = CYAN * 0.75 + 0.1; arr[line, 3] = 1
    save(arr, "check")
    # the mark: a filled, glowing square inside the box
    arr = np.zeros(x.shape + (4,), np.float32)
    d2 = chamfer_dist(10, 10, 4, x - 11, y - 11)
    t = ((x - 11) / 10)[..., None]
    col = CYAN * (1 - t) + MAGENTA * t
    m = d2 >= 0
    arr[..., :3] = col
    arr[..., 3] = np.where(m, 1.0, 0.45 * np.clip(1 + d2 / 3.5, 0, 1) ** 2)
    save(arr, "check_mark")
    # hover: the box's line lit
    arr = np.zeros(x.shape + (4,), np.float32)
    g = (d > -3) & (d < 3)
    arr[..., :3] = CYAN
    arr[..., 3] = np.where(g, 0.55 * (1 - np.abs(d) / 3), 0)
    save(arr, "check_hl")


def make_close():
    S = 64
    for name, lit in (("close", False), ("close_hi", True)):
        x, y = grid(S * SS, S * SS)
        d = chamfer_dist(44, 44, 14, x - 10, y - 10)
        arr = np.zeros(x.shape + (4,), np.float32)
        m = d >= 0
        arr[m, :3] = (INK * 2.2) if not lit else (MAGENTA * 0.45 + INK)
        arr[m, 3] = 0.95
        line = (d >= 0) & (d < 2.2)
        arr[line, :3] = (MAGENTA * 0.8 + 0.1) if lit else np.array([0.45, 0.55, 0.75])
        arr[line, 3] = 1
        # the cross
        cx, cy = x - 32, y - 32
        k = np.minimum(np.abs(cx - cy), np.abs(cx + cy)) / math.sqrt(2)
        cross = (k < 2.6) & (np.abs(cx) < 9.5) & (np.abs(cy) < 9.5)
        arr[cross, :3] = 1.0 if lit else 0.86
        arr[cross, 3] = 1
        save(arr, name)


def font(name, px):
    return ImageFont.truetype(os.path.join(FONTS, name), px)


def sysfont(name, px):
    # the wordmark's face is only drawn into logo.tga, so it isn't shipped in Fonts/
    for d in (FONTS, "/usr/share/fonts/opentype/inter"):
        if os.path.exists(os.path.join(d, name)): return ImageFont.truetype(os.path.join(d, name), px)
    raise SystemExit("font not found: " + name)


def make_sign():
    # the Casino's sign: a dark glass plate, a magenta tube outside and a cyan one inside (shown 300 x 56)
    W, H = 512, 128
    x, y = grid(W * SS, H * SS)
    arr = np.zeros(x.shape + (4,), np.float32)
    d = chamfer_dist(W - 8, H - 24, 26, x - 4, y - 12)
    m = d >= 0
    t = ((y - 12) / (H - 24))[..., None]
    plate = INK * (1.9 - 0.9 * t)
    arr[..., :3] = np.where(m[..., None], plate, 0)
    arr[..., 3] = np.where(m, 0.97, 0)
    def tube(d0, col, width, glow):
        dd = np.abs(d - d0)
        core = np.clip(1 - dd / width, 0, 1)
        halo = np.exp(-(dd / glow) ** 2) * 0.55
        return core, halo
    for d0, col in ((3.5, MAGENTA), (10.5, CYAN)):
        core, halo = tube(d0, col, 1.6, 5.0)
        a = np.clip(core + halo, 0, 1)
        c = col * (1 - core[..., None]) + (col * 0.35 + 0.65) * core[..., None]
        arr[..., :3] = arr[..., :3] * (1 - a[..., None]) + c * a[..., None]
        arr[..., 3] = np.maximum(arr[..., 3], np.where(d > -6, a, 0))
    save(arr, "sign")


def make_board():
    # the chess board: 512 px for the game's 456 (a rim of 12 and eight squares of 54)
    W = 512
    k = W / 456.0
    rim, sq = 12 * k, 54 * k
    x, y = grid(W * SS, W * SS)
    arr = np.ones(x.shape + (4,), np.float32)
    light = np.array([72, 86, 130], np.float32) / 255
    dark = np.array([34, 42, 72], np.float32) / 255
    fx, fy = (x - rim) / sq, (y - rim) / sq
    inb = (fx >= 0) & (fx < 8) & (fy >= 0) & (fy < 8)
    par = (np.floor(fx) + np.floor(fy)) % 2
    sqcol = np.where((par == 0)[..., None], light, dark)
    # a faint sheen on each square, brighter at its top
    sheen = 1.0 + 0.06 * (1 - (fy - np.floor(fy)))
    sqcol = sqcol * sheen[..., None]
    rimcol = INK * 1.3
    arr[..., :3] = np.where(inb[..., None], sqcol, rimcol)
    # the rim: a cyan line along the squares, a magenta one near the outer edge, cut corners
    d_out = chamfer_dist(W, W, 40, x, y)
    arr[..., 3] = np.where(d_out >= 0, 1, 0)
    d_in = np.minimum.reduce([x - rim, y - rim, (W - rim) - x, (W - rim) - y])
    lin = np.exp(-(np.abs(d_in + 1.2) / 1.3) ** 2)
    arr[..., :3] = arr[..., :3] * (1 - lin[..., None]) + CYAN * lin[..., None]
    lo = np.exp(-(np.abs(d_out - 3.2) / 1.2) ** 2) * (d_out >= 0)
    arr[..., :3] = arr[..., :3] * (1 - lo[..., None]) + MAGENTA * lo[..., None]
    save(arr, "chessboard")


def make_logo():
    # the wordmark: TAPCAT in white, FOREVER in the accent gradient (512 x 128, shown 160 x 40)
    W, H = 512, 128
    big = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    f = sysfont("InterDisplay-BlackItalic.otf", 70 * SS)
    d = ImageDraw.Draw(big)
    a, b = "TAPCAT", "FOREVER"
    wa = d.textlength(a, font=f); wb = d.textlength(b, font=f)
    gap = 10 * SS
    total = wa + gap + wb
    scale = min(1.0, (W * SS - 16 * SS) / total)
    if scale < 1:
        f = sysfont("InterDisplay-BlackItalic.otf", int(70 * SS * scale))
        wa = d.textlength(a, font=f); wb = d.textlength(b, font=f); gap = int(gap * scale)
    x0 = 8 * SS
    asc, desc = f.getmetrics()
    y0 = (H * SS - (asc + desc)) // 2 + 4 * SS
    white = Image.new("L", big.size, 0); ImageDraw.Draw(white).text((x0, y0), a, font=f, fill=255)
    grad = Image.new("L", big.size, 0); ImageDraw.Draw(grad).text((x0 + wa + gap, y0), b, font=f, fill=255)
    arr = np.zeros((H * SS, W * SS, 4), np.float32)
    wm = np.asarray(white).astype(np.float32) / 255
    gm = np.asarray(grad).astype(np.float32) / 255
    xs = np.arange(W * SS, dtype=np.float32)[None, :]
    t = np.clip((xs - (x0 + wa + gap)) / max(1, wb), 0, 1)[..., None]
    gcol = CYAN * (1 - t) + MAGENTA * t
    arr[..., :3] = np.where(wm[..., None] > 0, np.array([0.96, 0.98, 1.0], np.float32), gcol)
    # a soft glow under the gradient word
    glow = np.asarray(Image.fromarray((gm * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(7 * SS))).astype(np.float32) / 255
    arr[..., 3] = np.clip(wm + gm + glow * 0.6 * (1 - wm), 0, 1)
    save(arr, "logo")


def make_dot():
    S = 16
    x, y = grid(S * SS, S * SS)
    d = np.abs(x - 8) + np.abs(y - 8)
    arr = np.ones(x.shape + (4,), np.float32)
    arr[..., 3] = smooth(5.2, 4.2, d)
    save(arr, "diamond")


def main():
    make_edge(); make_bg(); make_accents(); make_glows(); make_bars(); make_tiles(); make_check(); make_close()
    make_sign(); make_board(); make_logo(); make_dot()
    print("wrote", sorted(os.listdir(OUT)))


if __name__ == "__main__":
    main()
