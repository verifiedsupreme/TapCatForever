"""(1.9.1) Renders drawings of the cat canvas with room around them, so nothing is cut when the art is built.

Every cat drawing (tools/vector_items.py, tools/make_vector.py, the set files) is SVG in a 256-unit square
that CatVector.lua places on its 512-unit canvas. Before 1.9.1 each one was rendered inside that square
only and then cropped, so whatever reached past it (a wizard hat's curled tip, a party hat's pompom, a long
axe blade, flames over a crown) was cut flat when the art was built, and shipped that way.

Now every SVG is rendered PAD units bigger on every side. The crop keeps the whole drawing, and its place on
the 512 canvas can be negative or past 512 (CatVector.lua and CatAnim.lua place a texture anywhere). A
drawing that still touches the edge of the padded render stops the build (CropError) instead of shipping cut.

  render(folder, k)              every .svg in folder, padded, at k pixels per unit (1: items, 2: the cat)
  emit(png, tex_path, k)         crop, pad to powers of two, write the TGA; (x, y, w, h, u, v) on the 512 canvas
  square(png, k)                 the render cut back to the old 256 square (the pixel cat's 64x64 fallback)
"""
import glob, os, subprocess
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))

PAD = 64                      # units of the 256 square drawn past each side
SIDE = 256 + 2 * PAD
SQUARE = 'viewBox="0 0 256 256"'
PADDED = 'viewBox="%d %d %d %d"' % (-PAD, -PAD, SIDE, SIDE)


class CropError(Exception):
    pass


def pad_svg(text):
    """the same drawing with room around the 256 square"""
    if PADDED in text: return text
    if SQUARE not in text: raise ValueError("not a 256-unit cat canvas drawing (no %s)" % SQUARE)
    return text.replace(SQUARE, PADDED, 1)


def render(folder, k=1):
    """renders every .svg in folder to a .png with PAD units of room on every side, at k pixels per unit"""
    for f in glob.glob(os.path.join(folder, "*.svg")):
        text = open(f).read()
        padded = pad_svg(text)
        if padded != text: open(f, "w").write(padded)
    subprocess.check_call(["node", os.path.join(HERE, "render_svg.js"), folder, str(SIDE * k)])


def pow2(n):
    p = 8
    while p < n: p *= 2
    return p


def crop(png, k=1):
    """the drawing cut to its own box, and where that box sits in the 256 square (pixels at k per unit,
    negative past the top or left). None for an empty drawing; CropError if it reaches the padded edge."""
    im = Image.open(png).convert("RGBA") if isinstance(png, str) else png
    bb = im.getbbox()
    if not bb: return None
    x0, y0, x1, y1 = bb
    if x0 <= 0 or y0 <= 0 or x1 >= im.width or y1 >= im.height:
        raise CropError("%s reaches the edge of its padded render (%d units past the 256 square): move it in or raise "
                        "catcanvas.PAD" % (png if isinstance(png, str) else "a drawing", PAD))
    return im.crop(bb), x0 - PAD * k, y0 - PAD * k


def write_tex(im, path):
    """pads a cropped drawing to powers of two and writes it; returns the used part (u, v)"""
    from make_art import write_tga
    w, h = im.size
    tw, th = pow2(w), pow2(h)
    c = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); c.paste(im, (0, 0))
    write_tga(c, path)
    return w / tw, h / th


def emit(png, tex_path, k=1):
    """crops a render(…, k) picture and writes its texture; returns (x, y, w, h, u, v) on the 512 canvas
    (x and y can be negative or past 512), or None for an empty drawing"""
    assert k in (1, 2), "the 512 canvas needs a whole number of units per pixel"
    r = crop(png, k)
    if not r: return None
    im, x, y = r
    u, v = write_tex(im, tex_path)
    s = 2 // k       # 512 canvas units per pixel
    return x * s, y * s, im.width * s, im.height * s, u, v


def square(png, k=1):
    """a padded render cut back to the 256 square, as it was rendered before 1.9.1"""
    im = Image.open(png).convert("RGBA") if isinstance(png, str) else png
    return im.crop((PAD * k, PAD * k, (PAD + 256) * k, (PAD + 256) * k))
