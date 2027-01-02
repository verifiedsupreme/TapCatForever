#!/usr/bin/env python3
"""The Forged look's fonts (Skin_forged*.lua): Inter and Inter Display as TrueType files in Fonts/.

The Inter release ships OpenType (CFF) files; the game's font renderer is only known to read TrueType files in every
client, so each one is converted here: every character the font maps is kept (the hair space the titles use
included), the outlines go from cubic to quadratic curves (within 1 unit of 2048), and the OpenType layout extras
the game never uses (alternates, ligatures) are left out, which also keeps the files small. The sources are in
tools/fonts_src/ (the release, unchanged); the licence is Fonts/OFL.txt.
usage: python3 tools/make_skin_forged_fonts.py"""
import os
from fontTools.ttLib import TTFont, newTable
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools import subset

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "fonts_src")
OUT = os.path.join(HERE, "..", "Fonts")
NAMES = ["Inter-Medium", "Inter-SemiBold", "Inter-Bold", "InterDisplay-Bold", "InterDisplay-ExtraBold", "InterDisplay-Black"]

def convert(src, dst):
    font = TTFont(src)
    opts = subset.Options()
    opts.layout_features = ["kern"]
    opts.name_IDs, opts.name_languages = ["*"], ["*"]
    opts.glyph_names, opts.notdef_outline, opts.hinting = False, True, False
    opts.drop_tables += ["VORG"]
    s = subset.Subsetter(opts)
    s.populate(unicodes=font.getBestCmap().keys())
    s.subset(font)
    order = font.getGlyphOrder()
    gs = font.getGlyphSet()
    glyf = newTable("glyf"); glyf.glyphOrder = order; glyf.glyphs = {}
    for n in order:
        pen = TTGlyphPen(gs)
        gs[n].draw(Cu2QuPen(pen, 1.0, reverse_direction=True))
        glyf[n] = pen.glyph()
    font["glyf"] = glyf
    font["loca"] = newTable("loca")
    del font["CFF "]
    font["head"].glyphDataFormat = 0
    maxp = font["maxp"]
    maxp.tableVersion = 0x00010000
    for k in ("maxTwilightPoints", "maxStorage", "maxFunctionDefs", "maxInstructionDefs", "maxStackElements",
              "maxSizeOfInstructions", "maxComponentElements", "maxComponentDepth"):
        setattr(maxp, k, 0)
    maxp.maxZones = 1
    post = font["post"]
    post.formatType = 2.0; post.extraNames = []; post.mapping = {}; post.glyphOrder = order
    font.sfntVersion = "\000\001\000\000"
    font.save(dst)
    return len(order), os.path.getsize(dst)

if __name__ == "__main__":
    for n in NAMES:
        g, size = convert(os.path.join(SRC, n + ".otf"), os.path.join(OUT, n + ".ttf"))
        print("%s.ttf: %d glyphs, %d KB" % (n, g, size // 1024))
