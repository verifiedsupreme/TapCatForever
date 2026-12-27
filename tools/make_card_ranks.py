#!/usr/bin/env python3
"""Card corner ranks (1.9.3, UI_Casino.lua's playing card, shared by Blackjack and Solitaire): A, 2 to 10, J, Q, K
drawn once as white glyphs on a clear 64 x 64 texture, tinted in game (SetVertexColor) for red, black or the four
suit colours. A texture stays sharp and lands on the same spot at any UI scale, where a font string's game font
came out thin and a pixel or two off in the corner.

Every rank sits on one baseline with one cap height (Q's tail may dip below), centred across its 64 px; 10 is
squeezed to fit. Font: Inter ExtraBold (SIL Open Font License), which stays readable at 15 to 20 px.
usage: make_card_ranks.py [font path]   -> Art/casino/rank_<A|2..10|J|Q|K>.tga (and rank_sheet.png in $OUT if set)"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from make_art import write_tga

FONT = sys.argv[1] if len(sys.argv) > 1 else "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
SIZE, SS = 64, 8            # the texture, drawn 8x larger then scaled down
CAP = 46                    # cap height in the 64 px texture
TOP = (SIZE - CAP) // 2     # caps start here, so every rank shares a baseline
MAXW = 54                   # widest a rank may be (10 is squeezed to this)


def glyph(text):
    big = SIZE * SS
    # find the font size whose cap height ("H") is CAP * SS
    size = CAP * SS
    for _ in range(4):
        f = ImageFont.truetype(FONT, size)
        b = f.getbbox("H")
        size = int(round(size * CAP * SS / (b[3] - b[1])))
    f = ImageFont.truetype(FONT, size)
    hb = f.getbbox("H")
    canvas = Image.new("L", (big * 2, big), 0)
    d = ImageDraw.Draw(canvas)
    d.text((big // 2, TOP * SS - hb[1]), text, font=f, fill=255)
    ink = canvas.getbbox()
    piece = canvas.crop((ink[0], 0, ink[2], big))
    w = piece.width
    if w > MAXW * SS:
        piece = piece.resize((MAXW * SS, big), Image.LANCZOS)
        w = piece.width
    out = Image.new("L", (big, big), 0)
    out.paste(piece, ((big - w) // 2, 0))
    a = out.resize((SIZE, SIZE), Image.LANCZOS)
    im = Image.new("RGBA", (SIZE, SIZE), (255, 255, 255, 0))
    im.putalpha(a)
    return im


def main():
    dst = os.path.join(ROOT, "Art", "casino")
    ims = []
    for r in RANKS:
        im = glyph(r)
        write_tga(im, os.path.join(dst, "rank_%s.tga" % r))
        ims.append(im)
    print("ranks: %d textures -> %s" % (len(ims), dst))
    out = os.environ.get("OUT")
    if out:
        sheet = Image.new("RGBA", (SIZE * len(ims), SIZE), (250, 246, 236, 255))
        for i, im in enumerate(ims):
            col = (200, 40, 60) if i % 2 == 0 else (30, 25, 45)
            tinted = Image.new("RGBA", im.size, col + (0,)); tinted.putalpha(im.getchannel("A"))
            sheet.alpha_composite(tinted, (i * SIZE, 0))
        sheet.save(os.path.join(out, "rank_sheet.png"))


if __name__ == "__main__":
    main()
