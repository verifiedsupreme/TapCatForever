#!/usr/bin/env python3
"""The War Banner look's display font (Skin_banner.lua): Cinzel's letters with Inter's figures.
Cinzel's own figures are titling ones (its 1 reads as a capital I), so every button, the TapCoins and the damage
numbers would need a second font. Here Inter's figures are drawn into Cinzel at Cinzel's cap height, so one font
does words and numbers alike. Both fonts are SIL OFL 1.1 with no Reserved Font Name; the result is named
"TCF Banner" (a Modified Version under the OFL) and ships with Fonts/OFL.txt.
usage: python3 tools/make_skin_banner_fonts.py  ->  Fonts/TCFBanner-Bold.ttf, Fonts/TCFBanner-Black.ttf"""
import os
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.cu2quPen import Cu2QuPen

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "fonts_src")
OUT = os.path.join(HERE, "..", "Fonts")
INTER = "/usr/share/fonts/opentype/inter"
FIGS = "0123456789"


def merge(cinzel, inter, out, family_style, widen=1.0):
    base = TTFont(os.path.join(SRC, cinzel))
    fig = TTFont(os.path.join(INTER, inter))
    bcm, fcm = base.getBestCmap(), fig.getBestCmap()
    fgs = fig.getGlyphSet()
    s = base["OS/2"].sCapHeight / fig["OS/2"].sCapHeight      # Inter's figures at Cinzel's cap height
    glyf, hmtx = base["glyf"], base["hmtx"]
    for ch in FIGS:
        src, dst = fcm[ord(ch)], bcm[ord(ch)]
        pen = TTGlyphPen(None)
        fgs[src].draw(TransformPen(Cu2QuPen(pen, max_err=1.0, reverse_direction=True), (s * widen, 0, 0, s, 0, 0)))
        g = pen.glyph()
        g.recalcBounds(glyf)
        glyf[dst] = g
        adv = round(fig["hmtx"][src][0] * s * widen)
        hmtx[dst] = (adv, g.xMin if hasattr(g, "xMin") else 0)
    # the figures' old kerning and hinting go with them
    if "prep" in base: del base["prep"]
    if "gasp" in base: del base["gasp"]
    fam, style = family_style
    name = base["name"]
    full = fam + " " + style
    ps = (fam + "-" + style).replace(" ", "")
    for rec in list(name.names):
        if rec.nameID in (1, 16): rec.string = fam
        elif rec.nameID in (2, 17): rec.string = style if rec.nameID == 17 else ("Bold" if style != "Regular" else "Regular")
        elif rec.nameID == 3: rec.string = ps + ";TapCatForever"
        elif rec.nameID == 4: rec.string = full
        elif rec.nameID == 6: rec.string = ps
        elif rec.nameID == 5: rec.string = "Version 1.000; Cinzel with Inter figures"
    if "STAT" in base: del base["STAT"]
    base.save(os.path.join(OUT, out))
    print("wrote", out)


if __name__ == "__main__":
    merge("Cinzel-Bold.ttf", "Inter-SemiBold.otf", "TCFBanner-Bold.ttf", ("TCF Banner", "Bold"))
    merge("Cinzel-Black.ttf", "Inter-ExtraBold.otf", "TCFBanner-Black.ttf", ("TCF Banner", "Black"))
