#!/usr/bin/env python3
"""Companion Treats art (1.7.17): the three Companion Beds for the Stroll nap, the fondness hearts
and the soft happy glow under a well-loved companion. Flat sticker style with the thick dark ink
outline of tools/vector_items.py, rendered by Chromium (tools/render_svg.js) like the rest of the
vector art, then written as power-of-two TGAs in Art/.

    python3 tools/make_companion_art.py            writes Art/comp_*.tga
    python3 tools/make_companion_art.py <out_dir>  writes PNG previews there instead
"""
import math, os, subprocess, sys, tempfile
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vector_items as V
from vector_items import P, LN, CI, EL, RC, INK, light, darker
from make_art import write_tga

ROOT = os.path.dirname(HERE)


def doc(body, w, h, cel=True):
    if cel: body = '<g filter="url(#cel)">%s</g>' % body
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d">%s%s</svg>' % (w, h, V.DEFS, body)


# ---------------------------------------------------------------- beds (256 x 128, the cat lies on top)
def bed_wicker():
    wood, dark = "#c98d4c", "#8a5a2e"
    body = "M 18 62 Q 20 118 128 120 Q 236 118 238 62 Z"
    s = '<defs><clipPath id="basket"><path d="%s"/></clipPath></defs>' % body
    # the basket: a deep oval, woven (the weave is clipped to the basket)
    s += P(body, wood, 5)
    weave = ""
    for i in range(1, 16):           # upright canes
        x = 10 + i * 236 / 16
        weave += LN("M %.1f 60 Q %.1f 96 %.1f 124" % (x, x + (x - 128) * 0.02, 128 + (x - 128) * 0.8), dark, 2.5, 0.75)
    for y in (78, 92, 106):          # woven bands
        weave += LN("M 0 %d Q 128 %d 256 %d" % (y, y + 18, y), dark, 3, 0.7)
    s += '<g clip-path="url(#basket)">%s</g>' % weave
    # the rim, a thick braided ring
    s += P("M 14 62 Q 128 44 242 62 Q 244 72 236 74 Q 128 60 20 74 Q 12 72 14 62 Z", light(wood, 0.15), 4)
    for x in range(26, 236, 14):
        s += LN("M %d 68 l 8 -5" % x, dark, 2.5, 0.75)
    # the gingham blanket, puffed up over the rim, a corner hanging over the side
    s += P("M 30 62 Q 40 34 128 32 Q 216 34 226 62 Q 200 70 128 70 Q 56 70 30 62 Z", "#f4ece0", 4)
    for x in range(50, 214, 20):
        s += LN("M %d 38 L %d 66" % (x, x - 3), "#d8443a", 5, 0.5)
    for y in (46, 58):
        s += LN("M 40 %d Q 128 %d 216 %d" % (y, y - 6, y), "#d8443a", 4, 0.5)
    s += P("M 190 62 Q 214 80 208 102 Q 194 96 182 68 Z", "#f4ece0", 3)
    s += LN("M 194 72 L 202 94", "#d8443a", 4, 0.5)
    s += LN("M 60 44 Q 90 36 120 36", "#ffffff", 4, 0.6)
    return s


def bed_silk():
    silk, deep, gold = "#9a5ad8", "#5e2e96", "#f2c14e"
    s = ""
    # a plump cushion, its corners pulled into tassels
    s += P("M 22 72 Q 14 50 40 46 Q 128 30 216 46 Q 242 50 234 72 Q 244 98 216 108 Q 128 122 40 108 Q 12 98 22 72 Z", silk, 5)
    s += P("M 40 58 Q 128 44 216 58 Q 222 78 214 96 Q 128 108 42 96 Q 34 78 40 58 Z", light(silk, 0.18), 0)
    # the tufted buttons and their creases
    for x, y in ((84, 74), (128, 70), (172, 74)):
        s += LN("M %d %d l -14 -8 M %d %d l 14 -8 M %d %d l -12 10 M %d %d l 12 10" % ((x, y) * 4), deep, 2.5, 0.6)
        s += CI(x, y, 5, gold, 3)
    # a silky sheen
    s += LN("M 56 56 Q 100 48 140 50", "#ffffff", 5, 0.45)
    # gold piping round the edge
    s += LN("M 24 80 Q 30 104 60 108 Q 128 120 196 108 Q 228 104 232 80", gold, 5, 1)
    # tassels at the corners
    for x, y, d in ((22, 74, -1), (234, 74, 1)):
        s += CI(x, y, 7, gold, 3)
        s += P("M %d %d L %d %d L %d %d Z" % (x - 6, y + 4, x + 6, y + 4, x + d * 10, y + 30), gold, 3)
        s += LN("M %d %d L %d %d" % (x, y + 8, x + d * 6, y + 28), darker(gold, 0.7), 2, 0.8)
    return s


def bed_anvil():
    iron, dark, red, gold = "#7d8696", "#4a4e5a", "#c8303c", "#f2c14e"
    s = ""
    # the anvil: a broad face, a waist and a heavy foot, the horn to the left
    s += P("M 34 70 L 222 70 L 230 80 L 196 86 Q 176 92 176 104 L 196 112 L 200 122 L 56 122 L 60 112 L 80 104 "
           "Q 80 92 60 86 L 40 84 Q 6 80 4 74 Q 16 70 34 70 Z", iron, 5)
    s += P("M 34 72 L 222 72 L 226 78 L 40 80 Z", light(iron, 0.35), 0)          # the polished face
    s += LN("M 86 100 L 170 100", dark, 4, 0.7)
    for x in (70, 128, 186):
        s += CI(x, 114, 3.5, gold, 2.5)                                          # brass rivets
    s += LN("M 12 75 Q 22 73 34 73", "#ffffff", 3, 0.5)
    # a hot ember glow along the foot, Ironforge style
    s += LN("M 64 118 L 192 118", "#ff8a2a", 3, 0.75)
    # the red velvet cushion on top
    s += P("M 30 68 Q 26 46 52 42 Q 128 32 204 42 Q 230 46 226 68 Q 128 78 30 68 Z", red, 5)
    s += LN("M 50 50 Q 96 42 140 44", "#ffffff", 4, 0.4)
    s += LN("M 34 64 Q 128 72 222 64", gold, 4, 1)
    for x in (88, 168):
        s += CI(x, 56, 4.5, gold, 3)
    return s


# ---------------------------------------------------------------- hearts (64 x 64)
HEART = "M 32 54 C 14 42 6 32 8 22 C 10 12 22 8 32 18 C 42 8 54 12 56 22 C 58 32 50 42 32 54 Z"


def heart(fill, shine, sparkle=False, op=1.0):
    s = '<g opacity="%s">' % op + P(HEART, fill, 4) + "</g>"
    s += LN("M 16 22 Q 17 16 23 15", shine, 4, 0.85)
    if sparkle:
        s += P("M 49 6 L 51 12 L 57 14 L 51 16 L 49 22 L 47 16 L 41 14 L 47 12 Z", "#fff7c8", 2)
    return s


# ---------------------------------------------------------------- the happy glow (PIL, soft)
def glow_ring():
    w, h = 256, 64
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    for y in range(h):
        for x in range(w):
            u, v = (x + 0.5 - w / 2) / (w / 2 - 6), (y + 0.5 - h / 2) / (h / 2 - 4)
            d = math.hypot(u, v)
            ring = max(0.0, 1 - abs(d - 0.78) / 0.24) ** 1.5
            core = max(0.0, 1 - d) ** 2 * 0.45
            a = min(1.0, ring * 0.9 + core)
            # pink at the rim, warm gold inside
            t = min(1.0, d)
            r, g, b = 255, int(200 - 90 * t), int(120 + 60 * t)
            px[x, y] = (r, g, b, int(255 * a))
    return im.filter(ImageFilter.GaussianBlur(1.2))


SVGS = {
    "comp_bed_wicker": (doc(bed_wicker(), 256, 128), 256, 128),
    "comp_bed_silk": (doc(bed_silk(), 256, 128), 256, 128),
    "comp_bed_anvil": (doc(bed_anvil(), 256, 128), 256, 128),
    "comp_heart": (doc(heart("#ff5a8a", "#ffd0dc"), 64, 64, cel=False), 64, 64),
    "comp_heart_gold": (doc(heart("#f6c43a", "#fff3b0", sparkle=True), 64, 64, cel=False), 64, 64),
    "comp_heart_empty": (doc(heart("#5a4a66", "#8a7a96", op=0.75), 64, 64, cel=False), 64, 64),
}


def render():
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        by_size = {}
        for name, (src, w, h) in SVGS.items():
            by_size.setdefault((w, h), []).append(name)
        for (w, h), names in by_size.items():
            d = os.path.join(tmp, "%dx%d" % (w, h))
            os.makedirs(d)
            for n in names:
                open(os.path.join(d, n + ".svg"), "w").write(SVGS[n][0])
            subprocess.check_call(["node", os.path.join(HERE, "render_svg.js"), d, str(w), str(h)])
            for n in names:
                out[n] = Image.open(os.path.join(d, n + ".png")).convert("RGBA")
    out["comp_glow"] = glow_ring()
    return out


def main():
    images = render()
    if len(sys.argv) > 1:
        os.makedirs(sys.argv[1], exist_ok=True)
        for n, im in images.items():
            im.save(os.path.join(sys.argv[1], n + ".png"))
        print("previews in", sys.argv[1])
        return
    for n, im in images.items():
        write_tga(im, os.path.join(ROOT, "Art", n + ".tga"))
    print("wrote", ", ".join("Art/%s.tga" % n for n in sorted(images)))


if __name__ == "__main__":
    main()
