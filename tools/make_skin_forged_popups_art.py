#!/usr/bin/env python3
"""Art for the "Forged" skin's popups (Skin_forged_popups.lua): the windows and boxes outside the main window and the
addon's own tooltips. Writes Art/skin/forged/popups/*.tga (power-of-two, 32-bit RLE, top-left), white on clear so the
game tints them. The rest of the Forged art is tools/make_skin_forged_art.py.
usage: python3 tools/make_skin_forged_popups_art.py"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_art import write_tga
OUT = os.path.join(HERE, "..", "Art", "skin", "forged", "popups")
os.makedirs(OUT, exist_ok=True)

def save(im, name):
    w, h = im.size
    assert w & (w - 1) == 0 and h & (h - 1) == 0 and max(w, h) <= 1024, (name, im.size)
    write_tga(im.convert("RGBA"), os.path.join(OUT, name + ".tga"))

def from_arr(a):
    return Image.fromarray(np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8), "RGBA")

S = 4   # supersample

def piece(P, draw_fn):
    N = P * S
    im = Image.new("L", (N, N), 0); d = ImageDraw.Draw(im); draw_fn(d, N)
    return np.asarray(im.resize((P, P), Image.LANCZOS)) / 255.0

# ---------------------------------------------------------------- a small box's edge: a hairline with short angled
# brackets in the corners (tooltips, the small prompts and the StaticPopup boxes; edgeSize 16)
def edge_small(P=32, hair_a=0.55, L=13, W=2.2, C=4, name="edge_tip"):
    strip = np.zeros((P, 8 * P, 4)); strip[..., 0:3] = 1
    hair = piece(P, lambda d, N: d.rectangle([0, 0, S - 1, N], fill=int(255 * hair_a)))
    pieces = [hair, hair[:, ::-1], hair, hair[:, ::-1]]
    def corner(d, N):
        d.rectangle([0, 0, S - 1, N], fill=int(255 * hair_a)); d.rectangle([0, 0, N, S - 1], fill=int(255 * hair_a))
        l, w, c = L * S, W * S, C * S
        d.polygon([(0, c), (c, 0), (l, 0), (l, w), (c + w * 0.41, w), (w, c + w * 0.41), (w, l), (0, l)], fill=255)
        d.polygon([(0, 0), (c - 1, 0), (0, c - 1)], fill=0)
    c = piece(P, corner)
    pieces += [c, c[:, ::-1], c[::-1, :], c[::-1, ::-1]]
    for i, p in enumerate(pieces): strip[:, i * P:(i + 1) * P, 3] = p
    save(from_arr(strip), name)
edge_small()

# ---------------------------------------------------------------- a divider under a popup's title: a hairline fading out
# at both ends with a small diamond in the middle
def rule(w=256, h=16):
    img = np.zeros((h, w, 4)); img[..., 0:3] = 1
    t = np.linspace(-1, 1, w)
    line = np.clip(1 - np.abs(t) ** 1.8, 0, 1) * 0.9
    mid = h // 2
    img[mid, :, 3] = line
    im = Image.new("L", (w * S, h * S), 0); d = ImageDraw.Draw(im)
    cx, cy, r = w * S / 2, h * S / 2 + S / 2, 4.5 * S
    d.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=255)
    dia = np.asarray(im.resize((w, h), Image.LANCZOS)) / 255.0
    # a gap round the diamond
    gap = np.abs(np.arange(w) - w / 2) < 9
    img[mid, gap, 3] = 0
    img[..., 3] = np.maximum(img[..., 3], dia)
    save(from_arr(img), "rule")
rule()

# ---------------------------------------------------------------- light falling on a popup's header band from above
def head(w=8, h=64):
    t = np.linspace(0, 1, h)[:, None]
    img = np.zeros((h, w, 4)); img[..., 0:3] = 1
    img[..., 3] = 0.10 * (1 - t) ** 1.5
    save(from_arr(img), "head")
head()

# ---------------------------------------------------------------- a small arrow pointing down (the chest reel's marker)
def caret(n=32):
    im = Image.new("L", (n * S, n * S), 0); d = ImageDraw.Draw(im)
    d.polygon([(5 * S, 9 * S), (27 * S, 9 * S), (16 * S, 23 * S)], fill=255)
    a = np.asarray(im.resize((n, n), Image.LANCZOS)) / 255.0
    img = np.ones((n, n, 4)); img[..., 3] = a
    save(from_arr(img), "caret")
caret()

print("wrote", len(os.listdir(OUT)), "files to", os.path.normpath(OUT))
