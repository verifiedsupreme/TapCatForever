#!/usr/bin/env python3
"""The small gold pencil after your cat's title in the main window (1.9.2): it opens the title picker
in place of 1.9.1's big Change button. Flat sticker style with a thick dark outline, like the window's
other gold art; drawn on a 32 px square (a power of two) and shown at 14 px.
usage: python3 tools/make_title_edit_art.py  ->  Art/ui_edit.tga"""
import os, sys, math
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_art import write_tga

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "Art", "ui_edit.tga")
INK = (59, 38, 32, 255)
GOLD, GOLD_HI, GOLD_LO = (242, 186, 72, 255), (255, 226, 140, 255), (196, 132, 40, 255)
WOOD, LEAD, PINK = (255, 228, 170, 255), (70, 52, 44, 255), (255, 159, 178, 255)
N, SS = 32, 8  # the size, supersampling


def pencil():
    im = Image.new("RGBA", (N * SS, N * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # the pencil lies from the bottom left (its point) to the top right (the eraser), at 45 degrees
    ux, uy = math.cos(math.radians(-45)), math.sin(math.radians(-45))   # along the pencil, towards the eraser
    vx, vy = -uy, ux                                                     # across it
    ox, oy = 5.0, 27.0                                                   # the point

    def poly(pts, fill, grow=0.0):
        out = []
        for (a, b) in pts:
            # a: along, b: across (half widths); grow widens the outline
            bb = b + (grow if b > 0 else -grow if b < 0 else 0)
            out.append(((ox + ux * a + vx * bb) * SS, (oy + uy * a + vy * bb) * SS))
        d.polygon(out, fill=fill)

    L, HW = 29.0, 4.6        # length and half width of the body
    TIP = 8.0                # the sharpened end
    # the outline first: everything a little wider and longer
    poly([(-1.6, 0), (TIP, -HW), (L + 1.4, -HW), (L + 1.4, HW), (TIP, HW)], INK, grow=1.8)
    # the wood of the sharpened end and its lead point
    poly([(0, 0), (TIP, -HW), (TIP, HW)], WOOD)
    poly([(0, 0), (3.2, -1.85), (3.2, 1.85)], LEAD)
    # the gold body: a light stripe on top, a dark one underneath
    poly([(TIP, -HW), (L - 6, -HW), (L - 6, HW), (TIP, HW)], GOLD)
    poly([(TIP, -HW), (L - 6, -HW), (L - 6, -HW / 3), (TIP, -HW / 3)], GOLD_HI)
    poly([(TIP, HW / 3), (L - 6, HW / 3), (L - 6, HW), (TIP, HW)], GOLD_LO)
    # the band and the eraser
    poly([(L - 6, -HW), (L - 3.6, -HW), (L - 3.6, HW), (L - 6, HW)], INK)
    poly([(L - 3.6, -HW), (L, -HW), (L, HW), (L - 3.6, HW)], PINK)
    return im.resize((N, N), Image.LANCZOS)


if __name__ == "__main__":
    write_tga(pencil(), OUT)
    print("wrote", OUT)
