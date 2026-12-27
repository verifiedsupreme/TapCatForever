"""Chess art (1.10.0, UI_Chess.lua): the twelve pieces, the board with its wooden frame, and the marks on it (a
legal move dot, a capture ring, the check glow). Drawn in tools/make_casino_art.py's style (flat stickers, thick
INK outlines, a white shine) as SVG, rendered by tools/render_svg.js and written as power-of-two .tga files.
Classic Staunton shapes, simple and bold so they read at the compact window's size (about 33 px on screen).
Black pieces get a thin light rim inside their outline, so they stand out on the dark squares.
usage: python3 tools/make_chess_art.py [work_dir] [sheet.png]   -> Art/chess/*.tga (and a contact sheet, if asked)
"""
import os, shutil, subprocess, sys, tempfile
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_art import write_tga

INK = "#3b2620"
WHITE, WHITE_SH = "#fff7ea", "#ead8bb"
BLACK, BLACK_RIM = "#3d3247", "#8a789c"
LIGHT_SQ, DARK_SQ = "#f3e0bd", "#c48d5c"
WOOD, WOOD2 = "#8a5634", "#6e4026"


def path(d, fill, w=7, extra=""):
    return '<path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round" stroke-linecap="round" %s/>' % (d, fill, INK, w, extra)


def circle(x, y, r, fill, w=7):
    return '<circle cx="%s" cy="%s" r="%s" fill="%s" stroke="%s" stroke-width="%s"/>' % (x, y, r, fill, INK if w else "none", w)


def ellipse(x, y, rx, ry, fill, w=7):
    return '<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="%s" stroke="%s" stroke-width="%s"/>' % (x, y, rx, ry, fill, INK if w else "none", w)


# every piece is a list of shapes, drawn back to front: ("p", d) a path, ("c", x, y, r), ("e", x, y, rx, ry);
# then details (lines, eyes) drawn in the piece's detail colour
BASE = [("p", "M 30 118 Q 30 106 40 104 L 88 104 Q 98 106 98 118 Z"), ("p", "M 38 106 Q 38 97 46 96 L 82 96 Q 90 97 90 106 Z")]
PIECES = {
    "p": {"shapes": [("p", "M 44 98 C 46 84 54 76 56 66 L 72 66 C 74 76 82 84 84 98 Z"), ("e", 64, 66, 17, 5.5), ("c", 64, 45, 16)],
          "shine": (57, 39, 5, 7)},
    "r": {"shapes": [("p", "M 42 98 L 46 58 L 82 58 L 86 98 Z"),
                     ("p", "M 37 60 L 37 28 L 50 28 L 50 38 L 58 38 L 58 28 L 70 28 L 70 38 L 78 38 L 78 28 L 91 28 L 91 60 Z")],
          "lines": ["M 46 78 L 82 78"], "shine": (46, 44, 4, 9)},
    "n": {"shapes": [("p", "M 44 98 C 46 86 52 78 60 70 C 52 72 44 74 37 71 C 30 68 27 61 30 55 C 34 45 44 36 55 28 L 59 13 L 69 26 "
                           "C 84 30 92 46 90 66 C 89 80 85 90 87 98 Z")],
          "lines": ["M 70 30 C 80 40 84 54 82 72"], "eye": (54, 42, 4), "nose": (36, 59, 2.4), "shine": (48, 40, 4, 7)},
    "b": {"shapes": [("p", "M 44 98 C 48 86 56 80 56 74 L 72 74 C 72 80 80 86 84 98 Z"), ("e", 64, 74, 16, 5),
                     ("p", "M 64 24 C 49 36 43 50 47 61 C 49 68 56 71 64 71 C 72 71 79 68 81 61 C 85 50 79 36 64 24 Z"),
                     ("c", 64, 18, 6.5)],
          "lines": ["M 71 39 L 60 54"], "shine": (54, 46, 4, 8)},
    "q": {"shapes": [("p", "M 42 98 C 46 84 54 78 54 68 L 74 68 C 74 78 82 84 86 98 Z"),
                     ("p", "M 40 68 L 33 37 L 45 52 L 49 29 L 57 50 L 64 23 L 71 50 L 79 29 L 83 52 L 95 37 L 88 68 Z"),
                     ("e", 64, 68, 25, 5.5), ("c", 33, 34, 5), ("c", 49, 26, 5), ("c", 64, 19, 5.5), ("c", 79, 26, 5), ("c", 95, 34, 5)],
          "shine": (50, 82, 4, 8)},
    "k": {"shapes": [("p", "M 42 98 C 46 84 54 78 54 68 L 74 68 C 74 78 82 84 86 98 Z"),
                     ("p", "M 59 10 L 69 10 L 69 19 L 77 19 L 77 28 L 69 28 L 69 42 L 59 42 L 59 28 L 51 28 L 51 19 L 59 19 Z"),
                     ("p", "M 40 68 C 34 54 37 40 50 38 C 56 37 60 42 64 47 C 68 42 72 37 78 38 C 91 40 94 54 88 68 Z"),
                     ("e", 64, 68, 25, 5.5)],
          "lines": ["M 64 50 L 64 64"], "shine": (50, 82, 4, 8)},
}


def shape_svg(s, fill, w=7):
    if s[0] == "p": return path(s[1], fill, w)
    if s[0] == "c": return circle(s[1], s[2], s[3], fill, w)
    return ellipse(s[1], s[2], s[3], s[4], fill, w)


def shape_d(s):
    if s[0] == "p": return '<path d="%s"/>' % s[1]
    if s[0] == "c": return '<circle cx="%s" cy="%s" r="%s"/>' % (s[1], s[2], s[3])
    return '<ellipse cx="%s" cy="%s" rx="%s" ry="%s"/>' % (s[1], s[2], s[3], s[4])


def piece(kind, color):
    spec = PIECES[kind]
    shapes = BASE + spec["shapes"]
    fill = WHITE if color == "w" else BLACK
    detail = INK if color == "w" else BLACK_RIM
    o = ""
    for i, s in enumerate(shapes):
        o += shape_svg(s, fill)
        if color == "b":
            # a light rim just inside the outline: a wide light stroke clipped to the shape, under the ink line
            cid = "k%d" % i
            o += '<clipPath id="%s">%s</clipPath>' % (cid, shape_d(s))
            light = shape_d(s).replace("/>", ' fill="none" stroke="%s" stroke-width="15" stroke-linejoin="round"/>' % BLACK_RIM)
            o += '<g clip-path="url(#%s)" opacity="0.8">%s</g>' % (cid, light)
            o += shape_svg(s, "none")
        else:
            # a soft shade along the right side
            cid = "k%d" % i
            o += '<clipPath id="%s">%s</clipPath>' % (cid, shape_d(s))
            o += '<g clip-path="url(#%s)"><rect x="76" y="0" width="60" height="128" fill="%s" opacity="0.55"/></g>' % (cid, WHITE_SH)
            o += shape_svg(s, "none")
    for d in spec.get("lines", []):
        o += '<path d="%s" fill="none" stroke="%s" stroke-width="4.5" stroke-linecap="round"/>' % (d, detail)
    if "eye" in spec:
        x, y, r = spec["eye"]
        o += '<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (x, y, r, INK if color == "w" else "#ffffff")
    if "nose" in spec:
        x, y, r = spec["nose"]
        o += '<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (x, y, r, detail)
    x, y, rx, ry = spec["shine"]
    o += '<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="#ffffff" opacity="%s" transform="rotate(-20 %s %s)"/>' % (x, y, rx, ry, 0.75 if color == "w" else 0.35, x, y)
    return o


def board():
    """the board as drawn at 456 x 456 (the full layout's size): a wooden frame 12 wide and 8 x 8 squares of 54"""
    o = '<rect x="2" y="2" width="452" height="452" rx="14" fill="%s" stroke="%s" stroke-width="4"/>' % (WOOD, INK)
    # a little grain on the frame
    for y in (6, 449):
        o += '<path d="M 20 %s L 436 %s" stroke="%s" stroke-width="1.5" opacity="0.6"/>' % (y, y, WOOD2)
    for x in (6, 449):
        o += '<path d="M %s 20 L %s 436" stroke="%s" stroke-width="1.5" opacity="0.6"/>' % (x, x, WOOD2)
    for r in range(8):
        for f in range(8):
            col = LIGHT_SQ if (r + f) % 2 == 0 else DARK_SQ
            o += '<rect x="%s" y="%s" width="54" height="54" fill="%s"/>' % (12 + f * 54, 12 + r * 54, col)
    o += '<rect x="12" y="12" width="432" height="432" fill="none" stroke="%s" stroke-width="3"/>' % INK
    return o


def dot():
    return '<circle cx="32" cy="32" r="10.5" fill="%s" opacity="0.42"/>' % INK


def ring():
    return '<circle cx="32" cy="32" r="27" fill="none" stroke="%s" stroke-width="6" opacity="0.42"/>' % INK


def check():
    return ('<defs><radialGradient id="g"><stop offset="0" stop-color="#ff2a1a" stop-opacity="0.95"/>'
            '<stop offset="0.55" stop-color="#ff3a20" stop-opacity="0.55"/><stop offset="1" stop-color="#ff3a20" stop-opacity="0"/></radialGradient></defs>'
            '<circle cx="32" cy="32" r="32" fill="url(#g)"/>')


def hint():
    return '<circle cx="32" cy="32" r="26" fill="none" stroke="#3fb8ff" stroke-width="7" opacity="0.9"/>'


# (size w, h, items): pieces 128, the board 512 (drawn from 456 units), marks 64
GROUPS = [
    (128, 128, None, {("%s%s" % (c, k)): (lambda c=c, k=k: piece(k, c)) for c in "wb" for k in "pnbrqk"}),
    (512, 512, "456", {"board": board}),
    (64, 64, None, {"dot": dot, "ring": ring, "check": check, "hintring": hint}),
]


def sheet(out_png, art):
    names = ["w" + k for k in "kqrbnp"] + ["b" + k for k in "kqrbnp"]
    sh = Image.new("RGBA", (6 * 140 + 20, 2 * 140 + 20 + 300), (60, 45, 40, 255))
    bd = Image.open(os.path.join(art, "board.tga")).convert("RGBA").resize((300, 300))
    sh.paste(bd, (10, 300), bd)
    for i, n in enumerate(names):
        im = Image.open(os.path.join(art, n + ".tga")).convert("RGBA")
        x, y = 10 + (i % 6) * 140, 10 + (i // 6) * 140
        bg = Image.new("RGBA", (128, 128), (243, 224, 189, 255) if (i % 2 == 0) else (196, 141, 92, 255))
        bg.paste(im, (0, 0), im)
        sh.paste(bg, (x, y))
        small = im.resize((33, 33), Image.LANCZOS)
        bg2 = Image.new("RGBA", (33, 33), (196, 141, 92, 255) if (i % 2 == 0) else (243, 224, 189, 255))
        bg2.paste(small, (0, 0), small)
        sh.paste(bg2, (330 + (i % 6) * 40, 320 + (i // 6) * 40))
    sh.save(out_png)


def main():
    work = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
    art = os.path.join(os.path.dirname(HERE), "Art", "chess")
    os.makedirs(art, exist_ok=True)
    n = 0
    for gi, (w, h, view, items) in enumerate(GROUPS):
        d = os.path.join(work, "c%d" % gi)
        shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
        vb = "0 0 %s %s" % ((view, view) if view else (w, h))
        for name, fn in items.items():
            open(os.path.join(d, name + ".svg"), "w").write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="%s">%s</svg>' % (vb, fn()))
        subprocess.check_call(["node", os.path.join(HERE, "render_svg.js"), d, str(w), str(h)])
        for name in items:
            write_tga(Image.open(os.path.join(d, name + ".png")).convert("RGBA"), os.path.join(art, name + ".tga"))
            n += 1
    print("chess art:", n, "files")
    if len(sys.argv) > 2:
        sheet(sys.argv[2], art)


if __name__ == "__main__":
    main()
