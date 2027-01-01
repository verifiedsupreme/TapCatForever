#!/usr/bin/env python3
# Town Hub look, polish pass: the soft light pieces drawn straight in pixels (no SVG): the homestead's
# vignette, the window's drop shadow and the top bar's selected-icon light. Writes Art/skin/town/ui_*.tga.
#   python3 tools/town/make_polish_art.py
import os, sys, math
from PIL import Image, ImageFilter, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_town_art import write_tga, OUT

def vignette(n=256):
    # dark edges, clear middle: an ellipse, the alpha rising with the distance past 0.55 of the radius
    im = Image.new("RGBA", (n, n))
    px = im.load()
    for y in range(n):
        for x in range(n):
            dx, dy = (x + 0.5) / n * 2 - 1, (y + 0.5) / n * 2 - 1
            d = math.sqrt(dx * dx * 0.9 + dy * dy * 1.1)
            a = max(0.0, min(1.0, (d - 0.42) / 0.78)) ** 1.35
            px[x, y] = (6, 8, 18, int(a * 250))
    return im

def shadow(n=256, inset=44, blur=20):
    # a soft dark box: stretched round a window, its middle hidden under it
    im = Image.new("L", (n, n), 0)
    ImageDraw.Draw(im).rounded_rectangle((inset, inset, n - inset, n - inset), radius=18, fill=220)
    im = im.filter(ImageFilter.GaussianBlur(blur))
    out = Image.new("RGBA", (n, n), (2, 3, 8, 0))
    out.putalpha(im)
    return out

def underline(w=128, h=16):
    # the selected icon's bar: a gold line that fades at both ends, with a soft glow round it
    im = Image.new("RGBA", (w, h))
    px = im.load()
    for y in range(h):
        for x in range(w):
            fx = 1 - abs((x + 0.5) / w * 2 - 1)
            fx = min(1, fx * 2.2)
            fy = max(0.0, 1 - abs((y + 0.5) - h / 2) / (h / 2))
            core = 1.0 if abs((y + 0.5) - h / 2) <= 1.6 else 0.0
            a = fx * max(core, fy ** 2.5 * 0.55)
            r, g, b = (255, 236, 170) if core else (255, 190, 70)
            px[x, y] = (r, g, b, int(a * 255))
    return im

if __name__ == "__main__":
    write_tga(vignette(), os.path.join(OUT, "ui_vignette.tga"))
    write_tga(shadow(), os.path.join(OUT, "ui_shadow.tga"))
    write_tga(underline(), os.path.join(OUT, "ui_underline.tga"))
    print("wrote ui_vignette, ui_shadow, ui_underline to", OUT)
