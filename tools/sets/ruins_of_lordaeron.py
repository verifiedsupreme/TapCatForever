"""Ruins of Lordaeron set (WoW: Forever dungeon): fallen royal glory. Terenas' tall crown, cracked and
blackened, with a necromancer's violet gem pushed into it; patchwork abomination pauldrons with meat hooks;
a torn Lordaeron blue tabard with a gold lion; a grey plague-silk cape dripping poison; a soot-black
butcher's cleaver; and the keepsakes the Forsaken dig up, drifting around the cat while ash falls.
Everything here falls instead of rising: ash flakes and green poison drips. The whole set is given at once
the first time a cat finishes the Ruins of Lordaeron in WoW (its last boss, Rath'mael).
  python3 tools/sets/ruins_of_lordaeron.py            -> Art/v/k_lordaeron_*.tga, Art/lordaeron_*.tga, Sets/RuinsOfLordaeron.lua
  python3 tools/set_preview.py tools/sets/ruins_of_lordaeron.py <out>   -> animated preview
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: Lordaeron royal blue, tarnished gold, ash grey, plague yellow-green, necrotic violet
ROYAL, ROYAL2, ROYALL = "#2f5bc0", "#1d3a82", "#7fa6ee"
GOLD, GOLD2, GOLDL = "#d9ab42", "#9e7528", "#f6dd8e"
ASH, ASH2, ASHL, ASHD = "#8d8e9a", "#5f6070", "#c6c7d0", "#3e3c48"
PLAGUE, PLAGUE2, PLAGUEL = "#a8d83a", "#6c9a1c", "#e6fa8c"
NECRO, NECRO2, NECROL, NECROD = "#9a56e8", "#5e2aa6", "#dcbcff", "#2a1240"
STEEL, STEEL2, STEELL = "#9aa4b4", "#646e80", "#dfe6f0"
FLESH, FLESH2, FLESH3 = "#b6c49c", "#cfa9a2", "#98a685"
WOOD, WOOD2 = "#7a4a2c", "#a4693e"
SOOT = "#2e2a32"

VIOLETC = [0.72, 0.42, 1.0]
PLAGUEC = [0.72, 0.95, 0.3]
ASHC = [0.62, 0.62, 0.68]

def frames(n, fn):
    return {"fl%d" % (k + 1): fn(k) for k in range(n)}

_bl = [0]
def blur(s, sd=5):
    """a blur whose region is the whole canvas, so the glow of a small shape is never cut into a box"""
    _bl[0] += 1
    return ('<defs><filter id="lorblur%d" filterUnits="userSpaceOnUse" x="-400" y="-400" width="1100" height="1100">'
            '<feGaussianBlur stdDeviation="%s"/></filter></defs><g filter="url(#lorblur%d)">%s</g>' % (_bl[0], sd, _bl[0], s))

_cl = [0]
def clip(shape, inner):
    _cl[0] += 1
    return '<defs><clipPath id="lorclip%d"><path d="%s"/></clipPath></defs><g clip-path="url(#lorclip%d)">%s</g>' % (_cl[0], shape, _cl[0], inner)

def sprite(inner, S=32):
    """a small particle sprite: the drawing centred in an exact S x S box (faint corner dots fix the crop)"""
    dots = ('<rect x="2" y="2" width="1" height="1" fill="#fff" opacity=".03"/>'
            '<rect x="%d" y="%d" width="1" height="1" fill="#fff" opacity=".03"/>' % (1 + S, 1 + S))
    return '<g transform="translate(%.1f %.1f)">%s</g>%s' % (2 + S / 2.0, 2 + S / 2.0, inner, dots)

def rot(x, y, ang, s):
    return '<g transform="translate(%.1f %.1f) rotate(%.1f)">%s</g>' % (x, y, ang, s)

def drop(x, y, L, r, col, ink=2.5):
    """a hanging drip: a thin neck from (x, y) swelling into a round drop L below"""
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f A %.1f %.1f 0 1 0 %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
        x - r * 0.45, y, x - r * 0.5, y + L * 0.6, x - r, y + L, r, r, x + r, y + L, x + r * 0.5, y + L * 0.6, x + r * 0.45, y)
    return P(d, col, ink) + CI(x - r * 0.35, y + L - r * 0.2, r * 0.3, PLAGUEL, 0)

# ---------------------------------------------------------------- crown (head space)
# Terenas' crown: a narrow band above the brow and tall slender points, the middle three with fleur tips
SPIRES = [(72, 30, 9), (98, 12, 10), (128, 4, 11), (158, 12, 10), (184, 30, 9)]   # x, tip y, half width at the band
BAND = "M 64 94 Q 128 80 192 94 L 189 66 Q 128 54 67 66 Z"
def spire_path(x, tip, w):
    return "M %d 66 Q %.1f %.1f %.1f %.1f L %d %.1f L %.1f %.1f Q %.1f %.1f %d 66 Z" % (
        x - w, x - w * 0.5, (66 + tip) / 2.0, x - 3, tip + 14, x, tip + 6, x + 3, tip + 14, x + w * 0.5, (66 + tip) / 2.0, x + w)

def fleur(x, y, sc=1.0, col=GOLD):
    """a small fleur-de-lis tip"""
    pet = "M 0 6 Q -9 4 -9 -4 Q -4 -2 -1 2 Z"
    s = P(pet, col, 2.6) + mirror(P(pet, col, 2.6), 0)
    s += P("M 0 8 Q -5 -2 0 -10 Q 5 -2 0 8 Z", col, 2.6)
    s += RC(-5, 4, 10, 4, GOLD2, 1.5, 2)
    return '<g transform="translate(%.1f %.1f) scale(%.2f)">%s</g>' % (x, y, sc, s)

def crown_shape():
    return BAND + " " + " ".join(spire_path(*sp) for sp in SPIRES)

CRACKS = [
    "M 129 38 L 125 46 L 131 54 L 126 63",            # up from the gem into the wide base of the middle point
    "M 99 34 L 96 44 L 101 54 L 97 65 L 101 74",
    "M 73 48 L 75 58 L 71 68 L 75 78 L 72 88",
    "M 184 70 L 178 76 L 182 83 L 175 89",
    "M 142 84 L 150 80 L 154 87 L 160 84",            # across the band, out of the gem's right claw
]

def crown():
    # the royal velvet cap inside the crown
    s = P("M 72 68 Q 70 22 128 18 Q 186 22 184 68 Z", ROYAL2, 4.5)
    s += LN("M 88 60 Q 88 34 116 28", ROYAL, 4)
    for x, tip, w in SPIRES:
        s += P(spire_path(x, tip, w), GOLD, 4)
        s += LN("M %.1f 62 Q %.1f %.1f %.1f %.1f" % (x - w * 0.45, x - w * 0.35, (66 + tip) / 2.0, x - 1.5, tip + 18), GOLDL, 2.2)
    s += P(BAND, GOLD, 5)
    s += LN("M 70 71 Q 128 60 186 71", GOLD2, 2.2) + LN("M 68 88 Q 128 76 188 88", GOLD2, 2.2)
    for x in (80, 104, 152, 176):
        s += CI(x, 80 - (2 if abs(x - 128) < 30 else 0), 2.4, GOLDL, 1.4)
    # soot: the band's lower edge and the left points blackened by fire
    soot = ('<path d="M 40 110 Q 70 80 92 90 Q 120 74 150 90 Q 178 80 216 100 L 216 120 L 40 120 Z" fill="%s" opacity=".55"/>' % SOOT
            + '<ellipse cx="72" cy="50" rx="12" ry="18" fill="#3a2414" opacity=".55"/>'
            + '<ellipse cx="100" cy="36" rx="7" ry="12" fill="#3a2414" opacity=".4"/>'
            + '<ellipse cx="180" cy="70" rx="14" ry="9" fill="%s" opacity=".4"/>' % SOOT)
    s += clip(crown_shape(), soot)
    for x, tip, w in SPIRES:
        if x in (98, 128, 158): s += fleur(x, tip + 1, 1.3 if x == 128 else 1.15, GOLD2)
        else: s += CI(x, tip + 3, 6, GOLD2, 3) + CI(x - 1.5, tip + 1.5, 2, GOLDL, 0)
    # the cracks: thin violet seams split into the gold, never past its edge
    s += clip(crown_shape(), "".join(LN(c, INK, 4.5) + LN(c, NECRO2, 2.6) + LN(c, NECRO, 1.2) for c in CRACKS))
    # Lordaeron sapphires on the band, one long gone (an empty socket)
    s += GEM(92, 79, 6.5, ROYAL) + EL(164, 79, 6.5, 7, SOOT, 3) + EL(165, 81, 2.8, 2.8, "#141018", 0)
    # the necromancer's violet gem, pushed into the band with crude iron claws
    for a in (-50, 50, 130, 230):
        r = math.radians(a)
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (128 + math.sin(r) * 9, 79 - math.cos(r) * 9 - 2, 128 + math.sin(r) * 19, 79 - math.cos(r) * 19,
               128 + math.sin(r) * 9 + 3, 79 - math.cos(r) * 9 + 2), "#4a4458", 2.5)
    gem = "M 128 63 L 141 79 L 128 96 L 115 79 Z"
    s += P(gem, NECRO, 4) + P("M 128 63 L 115 79 L 128 79 Z", NECROL, 0) + P("M 128 96 L 141 79 L 128 79 Z", NECRO2, 0)
    s += P(gem, "none", 4)
    return HEAD(s)

def crown_cracks():
    return HEAD(clip(crown_shape(), "".join(LN(c, "#ffffff", 3.2) for c in CRACKS)))

def crown_gold():
    return HEAD(P(crown_shape(), "#ffffff", 0))

def crown_gem_glow():
    return HEAD(blur(CI(128, 79, 22, NECRO, 0), 6) + blur(P("M 128 66 L 139 79 L 128 93 L 117 79 Z", NECROL, 0), 2))

# ---------------------------------------------------------------- shoulders (body space)
def dome(cx, cy):
    return "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 30, cy + 8, cx + 26, cy - 30, cx - 4, cy - 30,
        cx - 40, cy - 28, cx - 42, cy + 12, cx - 4, cy + 24, cx + 30, cy + 8)

SEAMS = [((-30, -26), (-12, -6), (-18, 20)), ((-4, -30), (8, -10), (30, 0))]   # patch seams, relative to SH_C
def seam_pts(cx, cy, n=4):
    return [qpts(*[(cx + x, cy + y) for x, y in sm], n=n) for sm in SEAMS]

def stitches(pts, L=7):
    """big cartoon stitches across a seam, at its inner points"""
    out = []
    for i in range(1, len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i - 1], pts[i + 1]
        dx, dy = x1 - x0, y1 - y0
        n = math.hypot(dx, dy) or 1
        nx, ny = -dy / n * L, dx / n * L
        x, y = pts[i]
        out.append("M %.1f %.1f L %.1f %.1f" % (x - nx, y - ny, x + nx, y + ny))
    return out

def hook(x, y, ang, sc=1.0):
    """a butcher's meat hook standing up out of the pauldron, its point curling outwards"""
    d = "M 0 10 L 0 -22 Q 0 -38 -13 -38 Q -26 -38 -26 -24 L -26 -16"
    s = LN(d, INK, 9) + LN(d, STEEL, 5) + LN("M 1.4 4 L 1.4 -22", STEELL, 1.6)
    s += P("M -31.5 -18 L -26 -5 L -20.5 -18 Z", STEEL, 2.5)
    s += CI(0, 10, 5, STEEL2, 3)
    return '<g transform="translate(%.1f %.1f) rotate(%.1f) scale(%.2f)">%s</g>' % (x, y, ang, sc, s)

def pauldron():
    cx, cy = SH_C
    D = dome(cx, cy)
    s = hook(cx - 20, cy - 22, -16, 1.05)
    s += P(D, FLESH, 5)
    patches = (P("M %d %d L %d %d Q %d %d %d %d L %d %d Z" % (cx - 70, cy - 50, cx - 30, cy - 26, cx - 12, cy - 6, cx - 18, cy + 20, cx - 70, cy + 40), FLESH2, 0) +
               P("M %d %d Q %d %d %d %d L %d %d L %d %d Z" % (cx - 4, cy - 30, cx + 8, cy - 10, cx + 30, cy + 0, cx + 60, cy - 10, cx + 20, cy - 60), FLESH3, 0) +
               '<ellipse cx="%d" cy="%d" rx="7" ry="5" fill="%s" opacity=".55"/>' % (cx + 2, cy + 6, "#8e6f86") +
               '<ellipse cx="%d" cy="%d" rx="5" ry="4" fill="%s" opacity=".5"/>' % (cx - 30, cy - 2, "#9a6f70") +
               LN("M %d %d Q %d %d %d %d" % (cx - 30, cy - 16, cx - 34, cy - 4, cx - 30, cy + 6), "#e2c3bc", 3, 0.7) +
               LN("M %d %d Q %d %d %d %d" % (cx - 8, cy - 22, cx - 2, cy - 18, cx + 2, cy - 24), "#d8e2c4", 3, 0.7))
    s += clip(D, patches)
    for sp in seam_pts(cx, cy):
        s += LN("M " + " L ".join("%.1f %.1f" % p for p in sp), "#5e4450", 3.2)
        for st in stitches(sp):
            s += LN(st, INK, 5) + LN(st, "#f4ead6", 2.2)
    s += P(D, "none", 5)
    # a dark leather strap along the rim with iron rivets
    rim = "M %d %d Q %d %d %d %d" % (cx - 42, cy + 8, cx - 6, cy + 22, cx + 30, cy + 6)
    s += LN(rim, INK, 11) + LN(rim, "#5a3a2e", 7) + LN(rim, "#7c5440", 2)
    for x, y in qpts((cx - 42, cy + 8), (cx - 6, cy + 22), (cx + 30, cy + 6), 4)[1:-1]:
        s += CI(x, y - 0.5, 2.6, STEEL, 1.6)
    # a smaller hook on a chain, swinging under the rim
    s += LN("M %d %d L %d %d" % (cx - 34, cy + 12, cx - 38, cy + 26), INK, 5) + LN("M %d %d L %d %d" % (cx - 34, cy + 12, cx - 38, cy + 26), STEEL2, 2.4)
    d = "M %d %d L %d %d Q %d %d %d %d Q %d %d %d %d" % (cx - 38, cy + 24, cx - 38, cy + 34, cx - 38, cy + 44, cx - 30, cy + 44, cx - 22, cy + 44, cx - 22, cy + 36)
    s += LN(d, INK, 7) + LN(d, STEEL, 3.5) + P("M %d %d L %d %d L %d %d Z" % (cx - 26, cy + 37, cx - 22, cy + 28, cx - 18, cy + 37), STEEL, 2)
    return BOTH(s)

def pauldron_stitch_glow():
    cx, cy = SH_C
    s = ""
    for sp in seam_pts(cx, cy):
        d = "M " + " L ".join("%.1f %.1f" % p for p in sp)
        s += blur(LN(d, PLAGUE, 5), 2.5)
    return BOTH(s)

# ---------------------------------------------------------------- chest (body space)
# the left edge has a ragged notch torn out of it above the paw
TABARD = ("M 76 116 Q 128 128 180 116 Q 202 160 196 210 L 190 210 L 184 200 L 178 210 L 82 210 L 76 198 L 72 206 L 66 196 "
          "L 62 210 L 60 210 Q 56 190 57 176 L 66 172 L 61 167 L 69 162 L 59 156 Q 61 134 76 116 Z")
SHIELD = "M 102 130 Q 128 124 154 130 L 154 152 Q 154 174 128 184 Q 102 174 102 152 Z"
def lion(cx, cy, r):
    """a gold lion's head, front on: a spiky mane, round face, ears, eyes, a nose and a frown"""
    mane = ""
    pts = []
    for i in range(14):
        a = math.radians(i * 360 / 14.0)
        rr = r if i % 2 == 0 else r * 0.74
        pts.append((cx + math.sin(a) * rr, cy - math.cos(a) * rr * 0.95))
    mane += P("M " + " L ".join("%.1f %.1f" % p for p in pts) + " Z", GOLD, 3)
    mane += CI(cx, cy + 1, r * 0.55, GOLDL, 2.6)
    mane += CI(cx - r * 0.42, cy - r * 0.42, r * 0.16, GOLDL, 2.2) + CI(cx + r * 0.42, cy - r * 0.42, r * 0.16, GOLDL, 2.2)
    mane += CI(cx - r * 0.2, cy - r * 0.08, 1.6, INK, 0) + CI(cx + r * 0.2, cy - r * 0.08, 1.6, INK, 0)
    mane += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (cx - 3, cy + r * 0.12, cx + 3, cy + r * 0.12, cx, cy + r * 0.26), GOLD2, 1.5)
    mane += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f" % (cx - 5, cy + r * 0.4, cx - 2, cy + r * 0.3, cx, cy + r * 0.3,
               cx + 2, cy + r * 0.3, cx + 5, cy + r * 0.4), INK, 1.4)
    return mane

def chest():
    s = P(TABARD, ROYAL, 5)
    inner = (LN("M 90 124 Q 84 160 88 214", GOLD, 5) + LN("M 166 124 Q 172 160 168 214", GOLD, 5) +
             '<path d="M 40 120 L 90 120 Q 84 160 88 214 L 40 214 Z" fill="%s"/>' % ROYAL2 +
             '<path d="M 216 120 L 166 120 Q 172 160 168 214 L 216 214 Z" fill="%s"/>' % ROYAL2 +
             LN("M 90 124 Q 84 160 88 214", INK, 8) + LN("M 166 124 Q 172 160 168 214", INK, 8) +
             LN("M 90 124 Q 84 160 88 214", GOLD, 4.5) + LN("M 166 124 Q 172 160 168 214", GOLD, 4.5) +
             # ash and scorch on the cloth: around the notch and the burned rip
             '<ellipse cx="66" cy="166" rx="12" ry="16" fill="%s" opacity=".45"/>' % SOOT +
             '<ellipse cx="176" cy="152" rx="15" ry="22" fill="%s" opacity=".45"/>' % SOOT +
             LN("M 112 128 Q 128 134 144 128", ROYALL, 3))
    s += clip(TABARD, inner)
    s += P(TABARD, "none", 5)
    # a burned rip in the right panel, beside the crest, its edge still glowing
    rip = "M 170 142 L 176 140 L 179 147 L 183 151 L 179 156 L 181 163 L 174 165 L 171 158 L 167 155 L 170 149 Z"
    s += P(rip, "#121a30", 2.8) + LN("M 176 140 L 179 147 L 183 151 L 179 156 L 181 163", "#e08a3a", 1.4, 0.85)
    s += LN("M 172 152 L 177 150", "#2a3456", 1.4)
    # the gold crest: a shield with a lion's head
    s += P(SHIELD, GOLD, 4.5) + P("M 109 136 Q 128 131 147 136 L 147 152 Q 147 168 128 177 Q 109 168 109 152 Z", ROYAL2, 2.5)
    s += lion(128, 153, 18)
    # a gold collar trim at the neck
    s += LN("M 82 122 Q 128 134 174 122", INK, 9) + LN("M 82 122 Q 128 134 174 122", GOLD, 5)
    # scorch smeared over the collar's left end and the shield's top corner
    s += blur('<path d="M 88 124 Q 106 122 116 132 Q 122 142 118 156 Q 108 154 103 144 Q 94 140 88 138 Q 82 130 88 124 Z" '
              'fill="#1a161e" opacity=".9"/>', 1.2)
    s += LN("M 96 131 Q 104 132 110 140", "#4a3024", 2, 0.7) + LN("M 100 138 Q 106 141 109 147", "#4a3024", 1.5, 0.6)
    return s

def chest_crest_mask():
    return P(SHIELD, "#ffffff", 0)

def chest_shell():
    """Bjork's Anti-Magic Shield: a pale green bubble over the chest"""
    s = blur('<ellipse cx="128" cy="166" rx="78" ry="56" fill="none" stroke="%s" stroke-width="9"/>' % PLAGUE, 4)
    s += '<ellipse cx="128" cy="166" rx="78" ry="56" fill="%s" fill-opacity=".10" stroke="%s" stroke-width="2.5"/>' % (PLAGUEL, PLAGUEL)
    hexes = ""
    for row in range(-3, 4):
        for col in range(-5, 6):
            x = 128 + col * 22 + (11 if row % 2 else 0)
            y = 166 + row * 19
            hexes += '<path d="M %.1f %.1f l 11 -6 l 11 6 l 0 12 l -11 6 l -11 -6 Z" fill="none" stroke="%s" stroke-width="1.2"/>' % (x - 11, y - 6, PLAGUEL)
    # the hexes only show near the rim, fading towards the middle
    s += ('<defs><radialGradient id="lorshellg"><stop offset="0.55" stop-color="#000"/><stop offset="1" stop-color="#fff"/></radialGradient>'
          '<mask id="lorshellm"><ellipse cx="128" cy="166" rx="76" ry="54" fill="url(#lorshellg)"/></mask></defs>'
          '<g mask="url(#lorshellm)" opacity=".7">%s</g>' % hexes)
    s += LN("M 64 146 Q 80 118 116 112", "#ffffff", 4, 0.85) + CI(64, 160, 2.5, "#ffffff", 0)
    return s

# ---------------------------------------------------------------- cape (side drapes)
# wider drapes than the usual DRAPE_OUT, so the web woven into the silk shows beside the body
CAPE_EDGE = ((74, 108), (16, 150), (12, 204))
CAPE_L = "M 74 108 Q 16 150 12 204 Q 30 218 62 210 Q 60 170 96 120 Z"
CAPE_IN_L = "M 76 116 Q 28 156 24 198 Q 40 208 58 204 Q 58 168 92 124 Z"
def both_sides(fn):
    return fn() + mirror(fn(), 128)

BORDER_SEGS = [(2, 6), (9, 11), (14, 16)]   # runs of edge points (of 16) the royal border still covers

def cape_side():
    s = P(CAPE_L, ASH, 5) + P(CAPE_IN_L, ASH2, 3)
    # a spider web woven into the silk, spun from the shoulder
    hub = (80, 112)
    rim = qpts(CAPE_EDGE[0], CAPE_EDGE[1], CAPE_EDGE[2], 7)[1:] + [(30, 214), (48, 214)]
    web = "".join(LN("M %.1f %.1f L %.1f %.1f" % (hub + p), ASHL, 1.8) for p in rim)
    for k in (0.3, 0.5, 0.7, 0.88):
        ring = [(hub[0] + (x - hub[0]) * k, hub[1] + (y - hub[1]) * k) for x, y in rim]
        d = "M %.1f %.1f" % ring[0]
        for (x0, y0), (x1, y1) in zip(ring[:-1], ring[1:]):
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            d += " Q %.1f %.1f %.1f %.1f" % (mx + (hub[0] - mx) * 0.08, my + (hub[1] - my) * 0.08, x1, y1)
        web += LN(d, ASHL, 1.5)
    s += clip(CAPE_L, web)
    s += P(CAPE_L, "none", 5)
    # the royal border along the outer edge: a blue band with gold studs, a thin dashed gold trim inside it,
    # and two places where the hem has torn away and the web shows through
    pts = qpts(*CAPE_EDGE, n=16)
    for seg in BORDER_SEGS:
        sp = pts[seg[0]:seg[1] + 1]
        band = "M " + " L ".join("%.1f %.1f" % (x + 6, y) for x, y in sp)
        s += LN(band, INK, 11) + LN(band, ROYAL, 7.5) + LN(band, ROYALL, 1.4, 0.8)
        trim = "M " + " L ".join("%.1f %.1f" % (x + 13, y) for x, y in sp)
        s += ('<path d="%s" fill="none" stroke="%s" stroke-width="4" stroke-linecap="round" stroke-dasharray="5 5"/>' % (trim, INK) +
              '<path d="%s" fill="none" stroke="%s" stroke-width="2" stroke-linecap="round" stroke-dasharray="5 5"/>' % (trim, GOLD))
        # frayed blue threads where the band is torn off
        for end, nb in ((seg[0], seg[0] + 1), (seg[1], seg[1] - 1)):
            if end in (BORDER_SEGS[0][0], BORDER_SEGS[-1][1]): continue
            (x0, y0), (x1, y1) = pts[end], pts[nb]
            dx, dy = x0 - x1, y0 - y1
            n = math.hypot(dx, dy) or 1
            dx, dy = dx / n, dy / n
            for k, off in enumerate((2.5, 6, 9.5)):
                L = (5, 3, 4.5)[k]
                d = "M %.1f %.1f L %.1f %.1f" % (x0 + off, y0, x0 + off + dx * L + (k - 1) * 0.8, y0 + dy * L)
                s += LN(d, INK, 3) + LN(d, ROYAL, 1.4)
    # gold studs along the blue band
    for i in range(BORDER_SEGS[0][0] + 1, BORDER_SEGS[-1][1]):
        if any(a < i < b for a, b in BORDER_SEGS):
            x, y = pts[i]
            s += CI(x + 6, y, 2.1, GOLD, 1.3) + CI(x + 5.4, y - 0.6, 0.7, GOLDL, 0)
    # poison drips hanging from the hem
    for x, y, L, r in ((16, 206, 14, 4.4), (30, 212, 10, 3.4), (46, 213, 7, 2.8)):
        s += drop(x, y, L, r, PLAGUE)
    return s

def cape():
    return both_sides(cape_side)

def cape_edge_glow():
    """the poison glow gathers at the hem and the drips, not along the whole edge"""
    pts = qpts(*CAPE_EDGE, n=16)
    d = "M " + " L ".join("%.1f %.1f" % (x - 1, y) for x, y in pts[13:])
    s = blur(LN(d, PLAGUE, 5) + LN("M 12 206 Q 30 218 52 212", PLAGUE, 5) +
             CI(16, 214, 5, PLAGUE, 0) + CI(30, 218, 4, PLAGUE, 0) + CI(46, 217, 3.5, PLAGUE, 0), 3)
    return s + mirror(s, 128)

# ---------------------------------------------------------------- cleaver (right paw)
# a broad butcher's cleaver: the spine on the left over the handle, the cutting edge on the right, a squared heel.
# The paw's own tilt is eased a little so the wide blade stays on the canvas.
CLEAVER_TF = "rotate(-10)"
BLADE = "M -10 -26 L -10 -118 Q -10 -124 -4 -124 L 60 -124 Q 66 -124 66 -118 L 66 -32 Q 66 -26 60 -26 Z"
EDGE = "M 52 -124 L 60 -124 Q 66 -124 66 -118 L 66 -32 Q 66 -26 60 -26 L 52 -26 Q 55 -75 52 -124 Z"
OOZE = ("M 26 -130 Q 42 -134 54 -129 Q 68 -132 72 -120 Q 72 -110 68 -104 Q 69 -92 66 -80 Q 67 -68 63 -60 "
        "Q 59 -66 59 -76 Q 56 -86 58 -96 Q 52 -104 46 -110 Q 40 -114 38 -120 Q 32 -118 28 -122 Q 22 -126 26 -130 Z")
DRIPS = [(68, -103, 8), (67, -82, 12), (63, -60, 9), (52, -108, 6)]   # where the ooze runs off the edge: x, y, length

def cleaver():
    s = ""
    # handle: dark wood with brass rivets and a hanging loop
    s += '<circle cx="0" cy="44" r="7" fill="none" stroke="%s" stroke-width="7"/><circle cx="0" cy="44" r="7" fill="none" stroke="%s" stroke-width="3.5"/>' % (INK, STEEL)
    s += RC(-6, -28, 12, 66, WOOD, 4, 4) + LN("M -2 -22 L -2 32", WOOD2, 2)
    for y in (-8, 18): s += CI(0, y, 3, GOLD, 2)
    # the blade
    s += P(BLADE, "#8f99aa", 5)
    s += P(EDGE, "#c6cfdb", 0)
    s += LN("M 51 -120 Q 54 -75 51 -30", STEEL2, 2)
    s += LN("M -4 -116 L 46 -116", "#c4ccd8", 2.5)
    # soot: a black band along the spine and the top, like a chimney flue, and sooty finger smears on the face
    soot = ('<defs><linearGradient id="lorsootl" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="%s" stop-opacity=".9"/>'
            '<stop offset="1" stop-color="%s" stop-opacity="0"/></linearGradient>'
            '<linearGradient id="lorsoott" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="%s" stop-opacity=".85"/>'
            '<stop offset="1" stop-color="%s" stop-opacity="0"/></linearGradient></defs>' % (SOOT, SOOT, SOOT, SOOT) +
            '<rect x="-14" y="-128" width="30" height="104" fill="url(#lorsootl)"/>' +
            '<rect x="-14" y="-128" width="84" height="26" fill="url(#lorsoott)"/>' +
            LN("M 20 -96 Q 24 -76 20 -52", SOOT, 6, 0.4) + LN("M 32 -92 Q 35 -74 31 -58", SOOT, 5, 0.35))
    s += clip(BLADE, soot)
    s += P(BLADE, "none", 5)
    # a short steel bolster where the blade meets the handle
    s += RC(-10, -36, 20, 12, STEEL2, 3, 3.5) + LN("M -6 -32 L 6 -32", STEELL, 1.5)
    # the hanging hole by the spine
    s += CI(4, -104, 6, "#1c1820", 3.5)
    # green ooze splashed over the top corner, running down the cheek to the cutting edge
    s += P(OOZE, PLAGUE, 3.5)
    s += LN("M 40 -127 Q 54 -130 64 -124", PLAGUEL, 2.5) + LN("M 64 -110 Q 65 -96 63 -86", PLAGUEL, 2)
    s += CI(18, -128, 3, PLAGUE, 2.2) + CI(10, -122, 2, PLAGUE, 1.8)
    return RHAND('<g transform="%s">%s</g>' % (CLEAVER_TF, s))

def cleaver_edge():
    return RHAND('<g transform="%s">%s</g>' % (CLEAVER_TF, blur(P(EDGE, PLAGUE, 0), 3)))

def cleaver_ooze(k):
    """ooze dripping off the cutting edge: the drips stretch, fall and grow again"""
    s = ""
    for i, (x, y, L) in enumerate(DRIPS):
        ph = (k + i) % 3
        Lk = L + ph * 6
        s += drop(x, y, Lk, 3.0 + ph * 0.4, PLAGUE, 2.2)
        if ph == 2:
            s += CI(x, y + Lk + 11, 2.4, PLAGUE, 1.8)
    return RHAND('<g transform="%s">%s</g>' % (CLEAVER_TF, s))

# ---------------------------------------------------------------- aura: memories of the Abandoned
def locket():
    s = '<path d="M 0 -13 Q -6 -20 0 -24 Q 6 -20 0 -13" fill="none" stroke="%s" stroke-width="4"/>' % INK
    s += '<path d="M 0 -13 Q -6 -20 0 -24 Q 6 -20 0 -13" fill="none" stroke="%s" stroke-width="2"/>' % GOLD
    s += EL(0, 0, 11, 13, GOLD, 2.6) + EL(0, 0, 7.5, 9.5, GOLDL, 1.6)
    s += P("M 0 5 Q -6 0 -5 -3 Q -4 -6 0 -3 Q 4 -6 5 -3 Q 6 0 0 5 Z", ROYAL, 1.4)
    s += CI(-4, -6, 1.6, "#ffffff", 0)
    return sprite('<g transform="scale(1.6) translate(0 5.5)">%s</g>' % s, 64)

def letter():
    s = P("M -14 -9 L 14 -9 L 14 9 L -14 9 Z", "#f1e6cc", 2.4)
    s += LN("M -14 -9 L 0 3 L 14 -9", "#b9a57e", 1.8)
    s += CI(0, 3, 4.2, ROYAL, 1.8) + CI(-1, 2, 1.3, ROYALL, 0)
    s += LN("M -10 6 L -4 6", "#b9a57e", 1.2)
    return sprite('<g transform="scale(1.8)">%s</g>' % rot(0, 0, -10, s), 64)

def ash_flake():
    """a thin curled sliver of ash: a long narrow crescent, no ink outline, a pale edge along its outer curve"""
    s = '<path d="M -9.5 3.5 Q -3 -8 9.5 -2.5 Q 1 0.5 -9.5 3.5 Z" fill="%s"/>' % ASH
    s += '<path d="M -8.6 2.6 Q -3 -6.8 8.6 -2.4" fill="none" stroke="%s" stroke-width="1.3" stroke-linecap="round"/>' % ASHL
    return sprite('<g transform="scale(1.6)">%s</g>' % s, 32)

SET = {
    "key": "lordaeron", "name": "Ruins of Lordaeron", "foreverDungeon": "lordaeron", "lua": "RuinsOfLordaeron", "file": "ruins_of_lordaeron",
    "about": "Ruins of Lordaeron set: fallen royal glory, tarnished blue and gold under falling ash, given whole for finishing the Ruins of Lordaeron in WoW.",
    "preview_fur": "fur_midnight",
    "pieces": [
        {"id": "set_lordaeron_crown", "slot": "head", "kind": "head", "art": "lordaeron_crown", "name": "Rath'mael's Usurped Crown", "rarity": 5,
         "icon": "INV_Crown_02", "boss": "Rath'mael", "word": "crown",
         "svg": crown(), "layers": {"cracks": crown_cracks(), "gold": crown_gold(), "gem": crown_gem_glow()},
         "anim": [
             {"kind": "scroll", "sprite": "a_firetile", "mask": K("lordaeron_crown", "cracks"), "scale": 60, "vx": 4, "vy": -26, "color": VIOLETC, "blend": "ADD"},
             {"kind": "scroll", "sprite": "a_shine", "mask": K("lordaeron_crown", "gold"), "scale": 90, "vx": 40, "vy": 0, "color": [1, 0.9, 0.65], "blend": "ADD", "alpha": 0.7},
             {"kind": "pulse", "key": K("lordaeron_crown", "gem"), "a": [0.3, 0.95], "speed": 1.6, "blend": "ADD"},
             {"kind": "particles", "sprite": "a_glow", "n": 4, "box": [242, 128, 270, 146], "vx": [-10, 10], "vy": [-55, -35], "life": [1.4, 2.0],
              "size": [14, 22], "color": VIOLETC, "blend": "ADD", "sway": 6, "at": "front"},
         ]},
        {"id": "set_lordaeron_shoulders", "slot": "shoulder", "kind": "shoulder", "art": "lordaeron_shoulders", "name": "The Baron's Stitched Pauldrons", "rarity": 4,
         "icon": "INV_Shoulder_25", "boss": "The Baron", "word": "shoulders",
         "svg": pauldron(), "layers": {"stitch": pauldron_stitch_glow()},
         "anim": [
             {"kind": "pulse", "key": K("lordaeron_shoulders", "stitch"), "a": [0.0, 0.6], "speed": 2.0, "blend": "ADD"},
             {"kind": "glint", "sprite": "a_spark", "n": 2, "spots": [[24, 170, 84, 214], [428, 170, 488, 214]], "size": [16, 24],
              "gap": [0.5, 1.4], "color": [0.9, 0.95, 1.0], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_lordaeron_chest", "slot": "chest", "kind": "chest", "art": "lordaeron_chest", "name": "Bjork's Royal Tabard", "rarity": 4,
         "icon": "INV_Shirt_GuildTabard_01", "boss": "Bjork", "word": "tabard",
         "svg": chest(), "layers": {"crest": chest_crest_mask(), "shell": chest_shell()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K("lordaeron_chest", "crest"), "scale": 80, "vx": 45, "vy": 0, "color": [1, 0.92, 0.65], "blend": "ADD", "alpha": 0.85},
             {"kind": "pulse", "key": K("lordaeron_chest", "shell"), "a": [0.0, 0.65], "speed": 0.8, "blend": "ADD"},
         ]},
        {"id": "set_lordaeron_cape", "slot": "back", "kind": "back", "art": "lordaeron_cape", "name": "Witherfang's Leech-Silk Cape", "rarity": 4,
         "icon": "INV_Misc_Cape_18", "boss": "Witherfang", "word": "cape",
         "svg": cape(), "layers": {"edge": cape_edge_glow()},
         "anim": [
             {"kind": "pulse", "key": K("lordaeron_cape", "edge"), "a": [0.0, 0.5], "speed": 1.4, "blend": "ADD"},
             {"kind": "particles", "sprite": "a_glow", "n": 4, "box": [24, 448, 76, 458], "vx": [-4, 4], "vy": [40, 70], "life": [0.7, 1.1],
              "size": [12, 18], "color": PLAGUEC, "at": "behind"},
             {"kind": "particles", "sprite": "a_glow", "n": 4, "box": [436, 448, 488, 458], "vx": [-4, 4], "vy": [40, 70], "life": [0.7, 1.1],
              "size": [12, 18], "color": PLAGUEC, "at": "behind"},
         ]},
        {"id": "set_lordaeron_cleaver", "slot": "main", "kind": "weapon", "art": "lordaeron_cleaver", "name": "Viktor's Chimney-Soot Cleaver", "rarity": 5,
         "icon": "INV_Axe_06", "boss": "Viktor the Vile", "word": "cleaver",
         "svg": cleaver(), "layers": dict(frames(3, cleaver_ooze), edge=cleaver_edge()),
         "anim": [
             {"kind": "flip", "keys": [K("lordaeron_cleaver", "fl%d" % i) for i in range(1, 4)], "fps": 4},
             {"kind": "pulse", "key": K("lordaeron_cleaver", "edge"), "a": [0.05, 0.6], "speed": 2.2, "blend": "ADD"},
             {"kind": "particles", "sprite": "a_ember", "n": 4, "box": [390, 110, 470, 135], "vx": [-4, 12], "vy": [-48, -30], "life": [1.6, 2.2],
              "size": [36, 48], "grow": 2.2, "sway": 6, "color": [0.72, 0.72, 0.78], "alpha": 0.75, "at": "front"},
         ]},
        {"id": "set_lordaeron_aura", "slot": "effect", "kind": "effect", "art": "fx_lordaeron_aura", "name": "Memories of the Abandoned", "rarity": 4,
         "icon": "Spell_Shadow_LifeDrain02", "boss": "The Abandoned", "word": "aura", "glow": (0.75, 0.7, 0.95),
         "fx": {"layer": "back", "anim": "pulse"},
         "layers": {"locket": locket(), "letter": letter(), "ash": ash_flake()},
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [0.75, 0.7, 0.95], "a": [0.2, 0.45], "speed": 1.2, "blend": "ADD", "at": "behind"},
             {"kind": "particles", "sprite": "k_fx_lordaeron_aura_locket", "n": 4, "box": [20, 380, 170, 470], "vx": [-8, 8], "vy": [-30, -18], "life": [3.0, 4.0],
              "size": [64, 76], "spin": [-0.8, 0.8], "sway": 8, "at": "front"},
             {"kind": "particles", "sprite": "k_fx_lordaeron_aura_letter", "n": 3, "box": [342, 380, 492, 470], "vx": [-8, 8], "vy": [-28, -16], "life": [3.2, 4.2],
              "size": [60, 70], "spin": [-1, 1], "sway": 10, "at": "front"},
             {"kind": "particles", "sprite": "k_fx_lordaeron_aura_ash", "n": 6, "box": [20, -10, 492, 60], "vx": [-14, 6], "vy": [30, 50], "life": [4.0, 6.0],
              "size": [20, 28], "spin": [-2, 2], "sway": 12, "alpha": 0.7, "at": "front"},
             {"kind": "glint", "sprite": "a_spark", "n": 2, "spots": [[40, 300, 472, 460]], "size": [14, 22], "gap": [0.5, 1.4],
              "color": [1, 0.88, 0.5], "blend": "ADD", "at": "front"},
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
