"""The Tycoon's Monument (1.7.17, Monument.lua): the statue of your cat at each look.

Drawn by hand in the sticker style of tools/vector_items.py (thick ink outline, flat colours with a
soft highlight and shade), one drawing per look: an empty plinth with a hammer and chisel, then a
sitting cat statue in stone, bronze, silver (with a monocle), gold (monocle and top hat), mithril
(and a coin held up) and diamond (cut facets and sparkles). Writes:
  Art/v/mon_<key>.tga      128 x 128, transparent, the Monument panel
  Art/v/ic_mon_<key>.tga   64 x 64, a square icon (dark background, a frame in the statue's metal)
With --preview <file.png> it also writes a strip of every look, for review.

usage: python3 tools/make_monument_art.py [--preview out.png]
"""
import os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from vector_items import P, LN, CI, EL, RC, INK, light, darker
from make_art import write_tga

OUT = os.path.join(ROOT, "Art", "v")

# key: (main, highlight, shade, frame colour of the icon)
MATS = {
    "plinth":  ("#a7a29a", "#d6d1c9", "#77726b", (150, 140, 128)),
    "stone":   ("#aaa59c", "#d8d3cb", "#79736b", (170, 160, 146)),
    "bronze":  ("#c8823c", "#efb877", "#8a5222", (205, 130, 60)),
    "silver":  ("#c9d1dc", "#f6f9fc", "#8b96a6", (215, 225, 238)),
    "gold":    ("#f2c14e", "#fff1a6", "#b8862a", (255, 205, 70)),
    "mithril": ("#9fd8f0", "#eafbff", "#5d9ab8", (150, 220, 255)),
    "diamond": ("#c6f6ff", "#ffffff", "#6cc4de", (205, 250, 255)),
}
ORDER = ["plinth", "stone", "bronze", "silver", "gold", "mithril", "diamond"]
MARBLE, MARBLE_HI, MARBLE_LO = "#efe6d6", "#fffaf0", "#cbbfa8"


def star(x, y, r, col="#ffffff", op=1):
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
        x, y - r, x + r * .15, y - r * .15, x + r, y, x + r * .15, y + r * .15, x, y + r,
        x - r * .15, y + r * .15, x - r, y, x - r * .15, y - r * .15, x, y - r)
    return '<path d="%s" fill="%s" opacity="%s"/>' % (d, col, op)


def pedestal(plaque):
    s = ""
    s += RC(40, 212, 176, 30, MARBLE, 7)                       # base slab
    s += '<rect x="46" y="216" width="164" height="8" rx="4" fill="%s" opacity=".8"/>' % MARBLE_HI
    s += RC(58, 180, 140, 36, MARBLE, 4)                       # the block
    s += '<rect x="62" y="184" width="16" height="28" rx="3" fill="%s" opacity=".9"/>' % MARBLE_HI
    s += '<rect x="178" y="184" width="16" height="28" rx="3" fill="%s" opacity=".9"/>' % MARBLE_LO
    s += RC(50, 168, 156, 16, MARBLE, 5)                       # top slab
    s += '<rect x="56" y="171" width="144" height="5" rx="2.5" fill="%s"/>' % MARBLE_HI
    s += RC(100, 188, 56, 20, plaque, 3, 3)                    # the plaque
    s += LN("M 110 195 L 146 195", darker(plaque, .55), 2.5) + LN("M 114 201 L 142 201", darker(plaque, .55), 2)
    return s


BODY = "M 128 72 C 92 76 80 120 84 150 Q 86 170 106 170 L 150 170 Q 170 170 172 150 C 176 120 164 76 128 72 Z"
HEAD = ("M 94 84 Q 90 62 99 48 L 103 26 Q 115 36 120 44 Q 128 42 136 44 Q 141 36 153 26 L 157 48 "
        "Q 166 62 162 84 Q 158 110 128 112 Q 98 110 94 84 Z")
TAIL = "M 160 164 Q 196 166 200 138 Q 204 112 186 104"


def cat_statue(key):
    main, hi, lo, _ = MATS[key]
    s = '<defs><clipPath id="cb"><path d="%s"/></clipPath><clipPath id="ch"><path d="%s"/></clipPath></defs>' % (BODY, HEAD)
    # tail behind the body: an ink line under a coloured one
    s += LN(TAIL, INK, 22) + LN(TAIL, main, 14) + LN("M 168 160 Q 192 158 194 136", hi, 4, .7)
    # body with its light and shade
    s += P(BODY, main, 5)
    s += '<g clip-path="url(#cb)"><ellipse cx="104" cy="112" rx="22" ry="44" fill="%s" opacity=".75"/>' % hi
    s += '<ellipse cx="176" cy="140" rx="24" ry="60" fill="%s" opacity=".7"/></g>' % lo
    s += P(BODY, "none", 5)
    # chest tuft
    s += P("M 112 118 Q 120 130 128 122 Q 136 130 144 118 Q 140 146 128 150 Q 116 146 112 118 Z", hi, 3)
    # front paws
    s += EL(110, 166, 14, 9, main, 4) + EL(146, 166, 14, 9, main, 4)
    s += LN("M 106 168 L 106 172 M 114 168 L 114 172 M 142 168 L 142 172 M 150 168 L 150 172", INK, 2)
    # head
    s += P(HEAD, main, 5)
    s += '<g clip-path="url(#ch)"><ellipse cx="108" cy="66" rx="18" ry="26" fill="%s" opacity=".75"/>' % hi
    s += '<ellipse cx="164" cy="92" rx="18" ry="30" fill="%s" opacity=".65"/></g>' % lo
    s += P(HEAD, "none", 5)
    s += P("M 104 34 L 107 50 L 116 44 Z", darker(main, .8), 2.5) + P("M 152 34 L 149 50 L 140 44 Z", darker(main, .8), 2.5)
    # a proud face: closed eyes, a little smile
    s += LN("M 106 80 Q 113 86 120 80", INK, 4) + LN("M 136 80 Q 143 86 150 80", INK, 4)
    s += P("M 123 90 L 133 90 L 128 96 Z", darker(main, .6), 2.5)
    s += LN("M 128 96 Q 124 102 118 99 M 128 96 Q 132 102 138 99", INK, 3)
    s += LN("M 98 94 L 82 92 M 98 99 L 84 102 M 158 94 L 174 92 M 158 99 L 172 102", darker(main, .6), 2, .8)
    if key in ("silver", "gold", "mithril", "diamond"):
        # a monocle on a chain
        s += '<circle cx="143" cy="80" r="11" fill="#ffffff" fill-opacity=".25" stroke="%s" stroke-width="4"/>' % INK
        s += '<circle cx="143" cy="80" r="11" fill="none" stroke="%s" stroke-width="2"/>' % hi
        s += LN("M 152 87 Q 160 110 150 128", darker(main, .5), 2)
    if key in ("gold", "mithril", "diamond"):
        # a tycoon's top hat between the ears
        hat = "#3a3344"
        s += P("M 100 48 Q 128 38 156 48 L 153 55 Q 128 47 103 55 Z", hat, 4)
        s += P("M 111 47 L 113 8 Q 128 3 143 8 L 145 47 Q 128 42 111 47 Z", hat, 4)
        s += P("M 112 34 L 144 34 L 144 41 Q 128 37 112 41 Z", main, 2.5)
        s += '<rect x="118" y="12" width="6" height="18" rx="3" fill="#ffffff" opacity=".22"/>'

    if key in ("mithril", "diamond"):
        # a big coin held up in the left paw
        s += LN("M 98 150 Q 78 130 72 108", INK, 18) + LN("M 98 150 Q 78 130 72 108", main, 11)
        s += CI(70, 96, 16, "#f6d064", 4) + CI(70, 96, 10, "none", 2.5)
        s += LN("M 70 89 L 70 103", "#a8781e", 3) + star(64, 90, 4)
    if key == "diamond":
        # cut facets
        s += '<g clip-path="url(#cb)" opacity=".55">' + LN("M 96 100 L 128 128 L 160 100 M 128 128 L 128 170 M 90 150 L 128 128 L 166 150", "#ffffff", 2.5) + "</g>"
        s += '<g clip-path="url(#ch)" opacity=".55">' + LN("M 100 60 L 128 74 L 156 60 M 128 74 L 128 112", "#ffffff", 2) + "</g>"
    return s


def ghost_and_tools():
    """the empty plinth: a chalk outline where the statue will stand, a hammer and a chisel"""
    s = '<path d="%s" fill="none" stroke="#ffffff" stroke-width="4" stroke-dasharray="10 8" opacity=".55"/>' % BODY
    s += '<path d="%s" fill="none" stroke="#ffffff" stroke-width="4" stroke-dasharray="10 8" opacity=".55"/>' % HEAD
    # hammer leaning on the slab
    s += '<g transform="rotate(-28 92 150)">' + RC(88, 112, 9, 58, "#9a6a3e", 3, 3) + RC(74, 104, 36, 16, "#8e98a6", 3) + "</g>"
    # chisel
    s += '<g transform="rotate(24 168 150)">' + RC(164, 122, 9, 30, "#5e3d24", 3, 3) + P("M 163 150 L 174 150 L 172 170 L 165 170 Z", "#c9d3e0", 3) + "</g>"
    return s


def drawing(key):
    plaque = MATS[key][0] if key != "plinth" else "#c88a42"
    body = pedestal(plaque)
    body += ghost_and_tools() if key == "plinth" else cat_statue(key)
    if key in ("gold", "mithril", "diamond"):
        for x, y, r in ((44, 60, 9), (210, 44, 7), (214, 118, 10), (36, 140, 6)):
            body += star(x, y, r, "#ffffff", .95)
    if key == "diamond":
        # a cool shimmer behind the statue
        body = ('<defs><radialGradient id="sh"><stop offset="0" stop-color="#bff6ff" stop-opacity=".75"/>'
                '<stop offset="1" stop-color="#bff6ff" stop-opacity="0"/></radialGradient></defs>'
                '<ellipse cx="128" cy="104" rx="104" ry="96" fill="url(#sh)"/>') + body
        for x, y, r in ((60, 26, 6), (190, 80, 5), (100, 150, 5)):
            body += star(x, y, r, "#e6fbff", .9)
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">%s</svg>' % body


def icon_from(im, key, size=64):
    """a WoW-style square icon: a dark background with a glow in the metal's colour, a frame in it"""
    fr = MATS[key][3]
    bg = Image.new("RGBA", (size, size))
    d = ImageDraw.Draw(bg)
    for y in range(size):
        t = y / (size - 1)
        d.line([(0, y), (size, y)], fill=(int(40 - 18 * t), int(34 - 16 * t), int(52 - 24 * t), 255))
    glow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([size * 0.1, size * 0.08, size * 0.9, size * 0.88], fill=fr + (110,))
    bg = Image.alpha_composite(bg, glow.filter(ImageFilter.GaussianBlur(size / 7)))
    pic = im.crop((0, 0, im.width, int(im.height * 0.86)))   # the statue big; the bottom slab off
    pic = pic.crop(pic.getbbox())
    pic.thumbnail((int(size * 0.86), int(size * 0.86)), Image.LANCZOS)
    bg.alpha_composite(pic, ((size - pic.width) // 2, (size - pic.height) // 2 + 1))
    d = ImageDraw.Draw(bg)
    d.rectangle([0, 0, size - 1, size - 1], outline=fr + (255,), width=3)
    d.rectangle([3, 3, size - 4, size - 4], outline=tuple(int(c * .45) for c in fr) + (255,), width=1)
    return bg


def build(preview=None):
    work = tempfile.mkdtemp()
    for key in ORDER:
        open(os.path.join(work, key + ".svg"), "w").write(drawing(key))
    subprocess.check_call(["node", os.path.join(HERE, "render_svg.js"), work, "512"])
    pics = {}
    for key in ORDER:
        im = Image.open(os.path.join(work, key + ".png")).convert("RGBA")
        pics[key] = im
        write_tga(im.resize((128, 128), Image.LANCZOS), os.path.join(OUT, "mon_%s.tga" % key))
        write_tga(icon_from(im, key), os.path.join(OUT, "ic_mon_%s.tga" % key))
    if preview:
        strip = Image.new("RGBA", (len(ORDER) * 200, 270), (34, 28, 44, 255))
        for i, key in enumerate(ORDER):
            strip.alpha_composite(pics[key].resize((192, 192), Image.LANCZOS), (i * 200 + 4, 4))
            ic = icon_from(pics[key], key).resize((64, 64), Image.NEAREST)
            strip.alpha_composite(ic, (i * 200 + 68, 200))
        strip.save(preview)
    print("wrote %d monument looks" % len(ORDER))


if __name__ == "__main__":
    out = None
    if "--preview" in sys.argv:
        out = sys.argv[sys.argv.index("--preview") + 1]
    build(out)
