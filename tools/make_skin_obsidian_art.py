#!/usr/bin/env python3
"""The Obsidian look's art (Skin_obsidian.lua): flat shapes, glows and line icons, all white or grey so the
skin tints them with vertex colours. Writes Art/skin/obsidian/*.tga (power-of-two sizes).
usage: python3 tools/make_skin_obsidian_art.py   (the icons need node + playwright: tools/render_svg.js)"""
import os, sys, math, subprocess, tempfile, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
from make_art import write_tga

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "Art", "skin", "obsidian")
SS = 8  # supersampling


def save(im, name):
    os.makedirs(OUT, exist_ok=True)
    write_tga(im.convert("RGBA"), os.path.join(OUT, name + ".tga"))


def from_alpha(a, rgb=(255, 255, 255)):
    a = np.clip(a, 0, 1)
    arr = np.zeros(a.shape + (4,), np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = rgb
    arr[..., 3] = (a * 255 + 0.5).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def rrect_mask(w, h, r, line=None):
    """a rounded rectangle (filled, or an outline `line` px thick), antialiased, w x h px"""
    im = Image.new("L", (w * SS, h * SS), 0)
    d = ImageDraw.Draw(im)
    if line is None:
        d.rounded_rectangle([0, 0, w * SS - 1, h * SS - 1], r * SS, fill=255)
    else:
        d.rounded_rectangle([0, 0, w * SS - 1, h * SS - 1], r * SS, outline=255, width=int(line * SS))
    return np.asarray(im.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255


def edge_file(seg, radius, line, name):
    """a backdrop edge file: 8 segments seg x seg (left, right, top, bottom, TL, TR, BL, BR). The top and bottom
    segments are stored turned a quarter (WoW's backdrop samples them rotated): the same as left and right."""
    big = rrect_mask(seg * 2, seg * 2, radius, line)   # a whole rounded outline two segments square
    tl, tr = big[:seg, :seg], big[:seg, seg:]
    bl, br = big[seg:, :seg], big[seg:, seg:]
    left = np.zeros((seg, seg), np.float32); left[:, :0] = 0
    left[:, :int(line)] = 1.0
    if line % 1: left[:, int(line)] = line % 1
    right = left[:, ::-1]
    segs = [left, right, left, right, tl, tr, bl, br]
    save(from_alpha(np.concatenate(segs, axis=1)), name)


def radial(w, h, power=1.6, edge=1.0):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    dx, dy = (x + 0.5 - w / 2) / (w / 2), (y + 0.5 - h / 2) / (h / 2)
    d = np.sqrt(dx * dx + dy * dy) / edge
    return np.clip(1 - d, 0, 1) ** power


def shadow_edge(seg, name):
    """a soft drop shadow as an edge file: dark at the inner side of each segment, clear outside"""
    t = np.linspace(0, 1, seg, dtype=np.float32)
    ramp = (t ** 2.2)[None, :].repeat(seg, 0) * 0.85   # left segment: clear at x 0, dark at the inner edge
    left, right = ramp, ramp[:, ::-1]
    y, x = np.mgrid[0:seg, 0:seg].astype(np.float32)
    d = np.sqrt((seg - x - 0.5) ** 2 + (seg - y - 0.5) ** 2) / seg
    tl = (np.clip(1 - d, 0, 1) ** 2.2) * 0.85
    tr, bl, br = tl[:, ::-1], tl[::-1, :], tl[::-1, ::-1]
    save(from_alpha(np.concatenate([left, right, left, right, tl, tr, bl, br], axis=1), (0, 0, 0)), name)


def pill(w, h, on):
    """a toggle: the track and its knob (baked colours: the toggle is the one place the accent is drawn in)"""
    W, H = w * SS, h * SS
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    track = (63, 208, 201, 255) if on else (42, 47, 54, 255)
    d.rounded_rectangle([0, 0, W - 1, H - 1], H // 2, fill=track)
    if not on: d.rounded_rectangle([0, 0, W - 1, H - 1], H // 2, outline=(64, 71, 80, 255), width=SS)
    m = int(3 * SS)
    k = H - 2 * m
    x0 = W - m - k if on else m
    d.ellipse([x0, m, x0 + k, m + k], fill=(255, 255, 255, 255) if on else (150, 158, 170, 255))
    return im.resize((w, h), Image.LANCZOS)


def cross(n, line):
    im = Image.new("L", (n * SS, n * SS), 0)
    d = ImageDraw.Draw(im)
    p = n * SS * 0.28
    q = n * SS - p
    d.line([p, p, q, q], fill=255, width=int(line * SS))
    d.line([p, q, q, p], fill=255, width=int(line * SS))
    return np.asarray(im.resize((n, n), Image.LANCZOS)).astype(np.float32) / 255


ICON_SVG = {
    # 24 x 24 line icons, drawn white (the skin tints them)
    "ic_gear": '<path d="M4 15c0-6 3.6-10 8-10s8 4 8 10v4h-5.5l-.8-4h-3.4l-.8 4H4z"/><path d="M12 5v6"/><path d="M8 12h8"/>',
    "ic_appearance": '<path d="M8.5 3.5 4 6.5l2 4.2 2-1V20h8V9.7l2 1 2-4.2-4.5-3c-.8 1.4-2.2 2.2-3.5 2.2s-2.7-.8-3.5-2.2z"/>',
    "ic_adventure": '<polyline points="14.5 17.5 3 6 3 3 6 3 17.5 14.5"/><line x1="13" y1="19" x2="19" y2="13"/><line x1="16" y1="16" x2="20" y2="20"/><line x1="19" y1="21" x2="21" y2="19"/><polyline points="14.5 6.5 18 3 21 3 21 6 17.5 9.5"/><line x1="5" y1="14" x2="9" y2="18"/><line x1="7" y1="17" x2="4" y2="20"/><line x1="3" y1="19" x2="5" y2="21"/>',
    "ic_professions": '<path d="M14 12 5.5 20.5a2.1 2.1 0 0 1-3-3L11 9"/><path d="M11 9 9 6.5 12.5 3h3l5.5 5.5-3.5 3.5-2.5-2"/><path d="M15 10l-3-3"/>',
    "ic_quests": '<path d="M19 17V5a2 2 0 0 0-2-2H4"/><path d="M8 21h11a2 2 0 0 0 2-2v-2H10v2a2 2 0 1 1-4 0V5a2 2 0 1 0-4 0v3h4"/><path d="M10 8h5"/><path d="M10 12h5"/>',
    "ic_shop": '<path d="M6 2 3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z"/><path d="M3 6h18"/><path d="M16 10a4 4 0 0 1-8 0"/>',
    "ic_casino": '<rect x="3" y="3" width="18" height="18" rx="3.5"/><circle cx="8" cy="8" r="1.3" fill="white" stroke="none"/><circle cx="16" cy="8" r="1.3" fill="white" stroke="none"/><circle cx="12" cy="12" r="1.3" fill="white" stroke="none"/><circle cx="8" cy="16" r="1.3" fill="white" stroke="none"/><circle cx="16" cy="16" r="1.3" fill="white" stroke="none"/>',
    "ic_leaderboard": '<path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6"/><path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18"/><path d="M4 22h16"/><path d="M10 14.7V17c0 .6-.5 1-1 1.2C7.9 18.8 7 20.2 7 22"/><path d="M14 14.7V17c0 .6.5 1 1 1.2 1.1.6 2 2 2 3.8"/><path d="M18 2H6v7a6 6 0 0 0 12 0z"/>',
    "ic_achievements": '<circle cx="12" cy="8.5" r="6"/><path d="M15.5 13.4 17 22l-5-3-5 3 1.5-8.6"/>',
    "ic_compendium": '<path d="M2 4h6a4 4 0 0 1 4 4v13a3 3 0 0 0-3-3H2z"/><path d="M22 4h-6a4 4 0 0 0-4 4v13a3 3 0 0 1 3-3h7z"/>',
    "ic_pane": '<rect x="3" y="4" width="18" height="16" rx="2.5"/><path d="M9.5 4v16"/>',
    "ic_phone": '<rect x="6" y="2.5" width="12" height="19" rx="2.5"/><path d="M11 18.5h2"/>',
    "ic_wide": '<rect x="2.5" y="4" width="19" height="13" rx="2"/><path d="M8 21h8"/><path d="M12 17v4"/>',
    "ic_bag": '<path d="M9 4.5h6l-1.5 3h-3z"/><path d="M10.5 7.5C6 9 4 13 4 16.5 4 19.5 6.5 21 12 21s8-1.5 8-4.5c0-3.5-2-7.5-6.5-9"/>',
    "chev_l": '<polyline points="14.5 5.5 8 12 14.5 18.5"/>',
    "chev_r": '<polyline points="9.5 5.5 16 12 9.5 18.5"/>',
    "mark": '<path d="M4.5 19.5V7.5L8 3l3 4h2l3-4 3.5 4.5v12a1.5 1.5 0 0 1-1.5 1.5H6a1.5 1.5 0 0 1-1.5-1.5z"/><circle cx="9" cy="13" r="1.2" fill="white" stroke="none"/><circle cx="15" cy="13" r="1.2" fill="white" stroke="none"/>',
}


def cog_svg():
    pts = []
    n = 8
    for i in range(n * 4):
        a = (i / (n * 4)) * 2 * math.pi
        r = 9.6 if (i % 4) in (1, 2) else 7.4
        pts.append("%.2f,%.2f" % (12 + r * math.cos(a), 12 + r * math.sin(a)))
    return '<polygon points="%s"/><circle cx="12" cy="12" r="3"/>' % " ".join(pts)


def icons():
    ICON_SVG["ic_settings"] = cog_svg()
    tmp = tempfile.mkdtemp()
    for name, body in ICON_SVG.items():
        with open(os.path.join(tmp, name + ".svg"), "w") as f:
            f.write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="white" '
                    'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">%s</svg>' % body)
    subprocess.check_call(["node", os.path.join(ROOT, "tools", "render_svg.js"), tmp, "64"])
    for name in ICON_SVG:
        im = Image.open(os.path.join(tmp, name + ".png")).convert("RGBA")
        a = np.asarray(im)[..., 3].astype(np.float32) / 255
        save(from_alpha(a), name)
    shutil.rmtree(tmp)


def main():
    save(Image.new("RGBA", (8, 8), (255, 255, 255, 255)), "white")
    edge_file(16, 5, 2, "edge")            # buttons, panels, cards: 1 px line, 2.5 px corners at edgeSize 8
    edge_file(16, 5, 4, "edge2")           # the selected / focused outline: 2 px
    shadow_edge(32, "shadow")              # the window's drop shadow (edgeSize 16)
    save(from_alpha(radial(128, 128, 1.7)), "glow")
    save(from_alpha(radial(256, 64, 1.5)), "floor")
    # a soft dark rim (the showcase frames' vignette): clear in the middle, dark at the edges
    y, x = np.mgrid[0:256, 0:256].astype(np.float32)
    dx, dy = (x + 0.5 - 128) / 128, (y + 0.5 - 128) / 128
    v = np.clip((np.sqrt(dx * dx * 0.8 + dy * dy) - 0.55) / 0.75, 0, 1) ** 1.4
    save(from_alpha(v, (0, 0, 0)), "vignette")
    t = np.linspace(0, 1, 64, dtype=np.float32)
    save(from_alpha(np.repeat(t[:, None], 16, 1)), "vfade")        # clear at the top, solid at the bottom
    save(from_alpha(np.repeat((1 - t)[None, :], 16, 0)), "hfade")  # solid on the left, clear on the right
    # the status bar's fill: white (the bar's colour shows through), a bright top sheen over a soft fall to the
    # bottom, and a thin dark foot so a bar reads as a raised strip
    shade = np.linspace(1.0, 0.66, 16, dtype=np.float32)
    shade[0], shade[1], shade[2] = 1.0, 1.0, 0.97
    shade[-1] = 0.5
    arr = np.zeros((16, 16, 4), np.uint8)
    arr[..., :3] = (np.repeat(shade[:, None], 16, 1)[..., None] * 255).astype(np.uint8)
    arr[..., 3] = 255
    save(Image.fromarray(arr, "RGBA"), "bar")
    # the resize corner: three short diagonal strokes
    im = Image.new("L", (32 * SS, 32 * SS), 0)
    d = ImageDraw.Draw(im)
    for k in (10, 18, 26):
        d.line([(32 * SS - 4 * SS, (32 - k) * SS), ((32 - k) * SS, 32 * SS - 4 * SS)], fill=255, width=int(2 * SS))
    save(from_alpha(np.asarray(im.resize((32, 32), Image.LANCZOS)).astype(np.float32) / 255), "grip")
    save(pill(64, 32, False), "toggle_off")
    save(pill(64, 32, True), "toggle_on")
    save(from_alpha(cross(32, 2.2)), "close")
    # the selected slot: a rounded outline with a soft glow outside it
    n = 64
    ring = rrect_mask(n - 16, n - 16, 7, 3.2)
    big = np.zeros((n, n), np.float32); big[8:-8, 8:-8] = ring
    glow = np.asarray(Image.fromarray((big * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))).astype(np.float32) / 255
    save(from_alpha(np.clip(big + glow * 0.9, 0, 1)), "sel")
    # the compact window's round tab buttons: a thin ring and the disc under the icon
    ring = np.asarray(Image.new("L", (1, 1))).astype(np.float32)
    im = Image.new("L", (64 * SS, 64 * SS), 0)
    ImageDraw.Draw(im).ellipse([SS, SS, 63 * SS - 1, 63 * SS - 1], outline=255, width=int(2.5 * SS))
    save(from_alpha(np.asarray(im.resize((64, 64), Image.LANCZOS)).astype(np.float32) / 255), "ring")
    im = Image.new("L", (64 * SS, 64 * SS), 0)
    ImageDraw.Draw(im).ellipse([SS, SS, 63 * SS - 1, 63 * SS - 1], fill=255)
    save(from_alpha(np.asarray(im.resize((64, 64), Image.LANCZOS)).astype(np.float32) / 255), "disc")
    icons()


if __name__ == "__main__":
    main()
