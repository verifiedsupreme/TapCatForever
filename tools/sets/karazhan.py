"""Medivh's Haunt (2.0): the Karazhan raid set, given whole to each cat on its first clear of Karazhan in Adventure
(CosmeticSets.lua TCF:GrantRaidSet). Five pieces, cosmetic only:
  crown     Crown of the King's Gambit: a checkered ebony and ivory band with five little chess pieces standing
            on it (rooks, a knight, a bishop, and the king in the middle with a violet gem in his cross); the
            gems breathe arcane light and sparkles pop on the pieces
  shoulders Rook Tower Pauldrons: two ivory castle towers, crenellated, a violet window glowing in each
  cape     Opera Hall Curtains: red velvet stage curtains on both sides, gold fringe and tassels that sway
  staff    Staff of the Last Guardian: Medivh's staff, a raven's head cradling a violet orb; arcane wisps
            curl round the orb
  aura     Medivh's Floating Library (the showpiece): four spellbooks flap round the cat, in front of it on the
            near side and behind it on the far side, and two of the tower's friendly ghosts drift round the other
            way; ghostly wisps rise and a violet glow breathes behind the cat
  python3 tools/sets/karazhan.py                -> Art/v/k_kara_*.tga, Art/kara_*.tga, Sets/Karazhan.lua
  python3 tools/set_preview.py tools/sets/karazhan.py <out>
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *
from raidsetlib import *

ids = Ids("kz")
EBON, EBON2, EBON3 = "#211a2e", "#3a2f52", "#55487a"
IVORY, IVORY2, IVORYD = "#fbf4e2", "#e9dcbc", "#b7a47e"
GOLD, GOLD2 = "#e2a93a", "#ffd977"
VIO, VIO2, VIO3 = "#7a3ee0", "#b07bff", "#efe2ff"
VELVET, VELVET2, VELVETD = "#a3182e", "#d33a4c", "#5e0a1a"
GHOST, GHOST2 = "#c9f1ff", "#8fd8f2"
def A(p): return "kara_" + p

# ================================================================ crown (body space, on top of the head)
BAND_Y0, BAND_Y1 = 30, 46
def checker_band():
    d = "M 70 %d Q 128 %d 186 %d L 184 %d Q 128 %d 72 %d Z" % (BAND_Y1, BAND_Y1 + 8, BAND_Y1, BAND_Y0, BAND_Y0 + 6, BAND_Y0)
    s = P(d, IVORY, 0)
    sq = ""
    for i in range(10):
        x0 = 72 + i * 11.4
        for row in (0, 1):
            if (i + row) % 2 == 0:
                y0 = BAND_Y0 + 2 + row * 8 + 4 * (1 - ((x0 + 5.7 - 128) / 58.0) ** 2)
                sq += '<rect x="%.1f" y="%.1f" width="11.4" height="8" fill="%s"/>' % (x0, y0 - 2, EBON)
    s += clip(ids, d, sq)
    s += P(d, "none", 4)
    s += LN("M 72 %d Q 128 %d 184 %d" % (BAND_Y0 + 2, BAND_Y0 + 8, BAND_Y0 + 2), GOLD2, 1.6, .9)
    return s

def rook(x, y, h, col, trim):
    """a rook standing on (x, y), h tall"""
    w = h * 0.36
    d = ("M %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f "
         "L %.1f %.1f L %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Z") % (
        x - w, y, x - w * 0.72, y - h * 0.62, x - w * 0.9, y - h * 0.7, x - w, y - h * 0.74, x - w, y - h,
        x - w * 0.4, y - h, x - w * 0.4, y - h * 0.88, x - w * 0.1 + 0.1, y - h * 0.88, x + 0.1, y - h, x + w * 0.4, y - h,
        x + w * 0.4, y - h * 0.88, x + w * 0.4 + 0.1, y - h * 0.88, x + w, y - h, x + w, y - h * 0.74, x + w * 0.9, y - h * 0.7,
        x + w * 0.72, y - h * 0.62, x + w, y)
    s = P(d, col, 3)
    s += LN("M %.1f %.1f L %.1f %.1f" % (x - w * 0.85, y - h * 0.72, x + w * 0.85, y - h * 0.72), trim, 1.6, .9)
    return s

def knight(x, y, h, col, trim):
    """a knight's horse head in profile, facing right (in towards the king)"""
    k = h / 37.0
    def q(px, py): return "%.1f %.1f" % (x + px * k, y + py * k)
    d = ("M " + q(-10, 0) + " L " + q(10, 0) + " C " + q(9, -6) + " " + q(5, -10) + " " + q(6, -14) + " L " + q(13, -17)
         + " Q " + q(17, -19) + " " + q(15, -23) + " L " + q(9, -30) + " L " + q(5, -37) + " L " + q(1, -31)
         + " C " + q(-6, -30) + " " + q(-11, -24) + " " + q(-11, -16) + " C " + q(-11, -10) + " " + q(-8, -5) + " " + q(-10, 0) + " Z")
    out = P(d, col, 3) + CI(x + 7 * k, y - 25 * k, 1.6 * k, trim, 0)
    out += LN("M " + q(-2, -30) + " C " + q(-8, -26) + " " + q(-9, -16) + " " + q(-7, -8), trim, 1.6, .8)
    out += LN("M " + q(13, -19) + " L " + q(10, -19), INK, 1.4)
    return out

def bishop(x, y, h, col, trim):
    w = h * 0.3
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
        x - w, y, x - w * 0.4, y - h * 0.4, x - w * 0.8, y - h * 0.7, x - w * 0.6, y - h * 1.02, x, y - h,
        x + w * 0.6, y - h * 1.02, x + w * 0.8, y - h * 0.7, x + w * 0.4, y - h * 0.4, x + w, y)
    s = P(d, col, 3) + LN("M %.1f %.1f L %.1f %.1f" % (x + w * 0.1, y - h * 0.95, x + w * 0.5, y - h * 0.72), trim, 1.8)
    s += CI(x, y - h - 3, 3, col, 2.4)
    return s

KING = (128, 36, 62)   # x, base y, height
def king():
    x, y, h = KING
    w = h * 0.3
    d = ("M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f "
         "L %.1f %.1f L %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f Z") % (
        x - w, y, x - w * 0.35, y - h * 0.45, x - w * 0.5, y - h * 0.55, x - w * 0.8, y - h * 0.58, x - w * 0.95, y - h * 0.72,
        x - w * 0.55, y - h * 0.74, x - w * 0.9, y - h * 0.86, x, y - h * 0.86, x + w * 0.55, y - h * 0.74, x + w * 0.95, y - h * 0.72,
        x + w * 0.8, y - h * 0.58, x + w * 0.5, y - h * 0.55, x + w * 0.35, y - h * 0.45, x + w, y)
    s = P(d, EBON2, 3.4)
    s += LN("M %.1f %.1f L %.1f %.1f" % (x - w * 0.6, y - h * 0.57, x + w * 0.6, y - h * 0.57), GOLD2, 2, .9)
    # the cross on top with its violet gem
    cy = y - h * 0.86
    s += P("M %.1f %.1f h 5 v -7 h 6 v -6 h -6 v -7 h -5 v 7 h -6 v 6 h 6 Z" % (x - 2.5, cy), GOLD, 2.6)
    s += gem_cut(x, cy - 10, 3.6, 3.6, VIO, VIO2, 2)
    return s

PIECES = (("rook", 81, 37, 30, IVORY), ("knight", 102, 36, 36, EBON2), ("bishop", 154, 36, 38, IVORY), ("rook", 175, 37, 30, EBON2))
def crown_pieces():
    s = ""
    for kind, x, y, h, col in PIECES:
        trim = GOLD2 if col != IVORY else IVORYD
        if kind == "rook": s += rook(x, y, h, col, trim)
        elif kind == "knight": s += knight(x, y, h, col, trim)
        else: s += bishop(x, y, h, col, trim)
    return s

def crown():
    s = crown_pieces() + king() + checker_band()
    for x in (90, 166): s += gem_cut(x, 41, 3.2, 3.2, VIO, VIO2, 2)
    return s

def crown_glow():
    x, y, h = KING
    s = blur(ids, CI(x, y - h * 0.86 - 10, 9, VIO2), 3) + blur(ids, CI(90, 41, 7, VIO2) + CI(166, 41, 7, VIO2), 2.5)
    s += gem_cut(x, y - h * 0.86 - 10, 3.6, 3.6, VIO2, VIO3, 0)
    return s

# ================================================================ shoulders: rook towers (body space, both sides)
def tower():
    cx, cy = SH_C
    s = ""
    body = "M %d %d L %d %d L %d %d L %d %d Z" % (cx - 28, cy + 16, cx - 22, cy - 14, cx + 20, cy - 14, cx + 26, cy + 16)
    s += P(body, IVORY2, 4)
    # stone courses
    for yy in (cy - 4, cy + 6):
        s += LN("M %d %d L %d %d" % (cx - 26, yy, cx + 24, yy), IVORYD, 1.6, .8)
    for xx, yy in ((cx - 10, cy - 14), (cx + 6, cy - 4), (cx - 16, cy + 6), (cx + 12, cy + 6)):
        s += LN("M %d %d L %d %d" % (xx, yy, xx, yy + 10), IVORYD, 1.4, .7)
    # crenellations
    top = "M %d %d" % (cx - 28, cy - 12)
    for i in range(4):
        x0 = cx - 28 + i * 14
        top += " L %d %d L %d %d L %d %d L %d %d" % (x0, cy - 26, x0 + 9, cy - 26, x0 + 9, cy - 18, x0 + 14, cy - 18)
    top += " L %d %d Z" % (cx + 28, cy - 12)
    s += P(top, IVORY, 4)
    # the violet window, a gold rim at the foot
    s += P("M %d %d L %d %d Q %d %d %d %d L %d %d Z" % (cx - 6, cy + 8, cx - 6, cy - 4, cx, cy - 12, cx + 6, cy - 4, cx + 6, cy + 8), VIO, 3)
    s += LN("M %d %d L %d %d" % (cx, cy - 10, cx, cy + 8), EBON, 1.4)
    s += RC(cx - 31, cy + 13, 62, 8, GOLD, 3, 3.2)
    return BOTH(s)

def tower_glow():
    cx, cy = SH_C
    s = blur(ids, P("M %d %d L %d %d Q %d %d %d %d L %d %d Z" % (cx - 9, cy + 10, cx - 9, cy - 4, cx, cy - 15, cx + 9, cy - 4, cx + 9, cy + 10), VIO2, 0), 3)
    s += P("M %d %d L %d %d Q %d %d %d %d L %d %d Z" % (cx - 4, cy + 6, cx - 4, cy - 3, cx, cy - 8, cx + 4, cy - 3, cx + 4, cy + 6), VIO3, 0)
    return BOTH(s)

# ================================================================ cape: opera curtains (side drapes)
GVEL = lgrad("kzvel", [(0, VELVET2), (0.6, VELVET), (1, VELVETD)], x1=0, y1=0, x2=1, y2=0)
def folds():
    s = ""
    for k in range(3):
        f = 0.25 + 0.22 * k
        s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (74 - 40 * f, 112 + 30 * f, 50 - 18 * f, 160, 44 + 6 * k, 204 - 4 * k), VELVETD, 2.4, .7)
    return s

def tassel(x, y, ang):
    t = '<g transform="rotate(%.1f %.1f %.1f)">' % (ang, x, y)
    t += LN("M %.1f %.1f L %.1f %.1f" % (x, y, x, y + 8), GOLD, 2.4)
    t += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x - 2, y + 8, x - 5, y + 14, x - 4, y + 20, x + 4, y + 20, x + 5, y + 14, x + 2, y + 8), GOLD2, 2.2)
    t += CI(x, y + 8, 2.6, GOLD, 1.8)
    return t + "</g>"

TASSELS = qpts((74, 108), (30, 150), (30, 196), 6)[1:]
def curtains(tassels=True):
    s = GVEL
    side = "".join(P(p, url("kzvel"), 4.5) for p in DRAPE_OUT[:1]) + P(DRAPE_IN[0], VELVETD, 3)
    side += folds()
    # the gold fringe along the outer edge
    pts = qpts(*DRAPE_EDGE[0], n=10)
    d = "M " + " L ".join("%.1f %.1f" % (x + 4, y) for x, y in pts)
    side += LN(d, INK, 8) + LN(d, GOLD, 5) + LN(d, GOLD2, 1.6, .9)
    if tassels:
        for x, y in TASSELS: side += tassel(x + 2, y, 8)
    return side + mirror(side, 128)

def tassel_frame(rnd, k):
    s = ""
    ang = (-10, 6, 18)[k]
    for i, (x, y) in enumerate(TASSELS):
        s += tassel(x + 2, y, ang + rnd.uniform(-3, 3) + i * 1.5)
    return s + mirror(s, 128)

# ================================================================ staff of the last guardian (right paw)
SL = 150
def staff():
    s = ""
    # the shaft, dark wood wound with gold
    s += P("M -5 30 L -4.5 %d L 4.5 %d L 5 30 Z" % (-SL, -SL), "#4a2f2a", 3.5)
    for y in (-40, -80, -120): s += RC(-7, y, 14, 7, GOLD, 2, 2.6)
    s += CI(0, 32, 6, GOLD, 3)
    # the raven's head and wings cradling the orb
    y = -SL - 18
    wing = "M 0 %d C -14 %d -30 %d -34 %d C -28 %d -18 %d -10 %d C -16 %d -22 %d -24 %d C -16 %d -8 %d 0 %d Z" % (
        y + 18, y + 16, y + 6, y - 14, y - 6, y - 2, y + 2, y - 6, y - 14, y - 26, y - 18, y - 6, y + 4)
    s += P(wing, EBON3, 3.2) + mirror(P(wing, EBON3, 3.2), 0)
    s += LN("M -6 %d C -14 %d -22 %d -28 %d" % (y + 10, y + 8, y, y - 10), EBON3, 1.6, .9)
    s += CI(0, y - 4, 13, VIO, 3.4)
    s += '<circle cx="-4" cy="%d" r="4" fill="#ffffff" opacity=".8"/>' % (y - 9)
    s += P("M -7 %d Q 0 %d 7 %d L 0 %d Z" % (y + 10, y + 4, y + 10, y + 22), EBON2, 3)
    s += P("M -3 %d L 0 %d L 3 %d Z" % (y + 20, y + 30, y + 20), GOLD, 2)
    return RHAND(s)

def staff_glow():
    y = -SL - 22
    return RHAND(blur(ids, CI(0, y, 20, VIO2), 5) + CI(0, y, 9, VIO3, 0))

def staff_wisps(rnd, k):
    y = -SL - 22
    s = ""
    for i in range(3):
        a = k * 40 + i * 120
        r = 20
        x0, y0 = r * math.cos(math.radians(a)), y + r * 0.7 * math.sin(math.radians(a))
        x1, y1 = r * math.cos(math.radians(a + 70)), y + r * 0.7 * math.sin(math.radians(a + 70))
        d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x0, y0, (x0 + x1) * 0.8, (y0 + y1) / 2 - 8, x1, y1)
        s += blur(ids, LN(d, VIO2, 4), 1.4) + LN(d, VIO3, 1.4)
        s += star4(x1, y1, 3.2, VIO3, 0)
    return RHAND(s)

# ================================================================ aura: the floating library (orbit fliers)
FC, FS = (128, 112), 3.0       # fliers are drawn round body (128, 112) = canvas (256, 256), FS times their size
COVERS = (("#5b2aa8", "#8a5ae0"), ("#2a6a5a", "#4aa58a"), ("#8a2a3a", "#c24a5a"), ("#2a3f8a", "#4a6ad0"))
def book(pose, cover=COVERS[0]):
    """a little spellbook flapping its covers like wings, flying right; pose 0 up, 1 open flat, 2 down"""
    dy, wsq = (( -7, 0.82), (0, 1.0), (6, 0.88))[pose]
    s = ""
    for sx in (-1, 1):
        ox = 15 * wsq * sx
        cov = "M 0 -7 L %.1f %.1f L %.1f %.1f L 0 7 Z" % (ox, -9 + dy, ox, 5 + dy)
        pg = "M %.1f -6 L %.1f %.1f L %.1f %.1f L %.1f 6 Z" % (sx * 0.8, ox * 0.88, -7.5 + dy * 0.9, ox * 0.88, 3.5 + dy * 0.9, sx * 0.8)
        s += P(cov, cover[0], 1.6)
        s += P(pg, IVORY, 1.0)
        for f in (0.35, 0.6, 0.85):
            s += LN("M %.1f %.1f L %.1f %.1f" % (ox * 0.15, -3 + dy * 0.15, ox * f * 0.95, -5 + dy * f + 1), IVORYD, 0.7, .8)
        s += LN("M %.1f %.1f L %.1f %.1f" % (ox * 0.2, -8 + dy * 0.2, ox * 0.95, -9 + dy * 0.95), cover[1], 1.0, .9)
    # the spine, gold, and a ribbon bookmark trailing behind (left)
    s += RC(-1.6, -8, 3.2, 16, GOLD, 1, 1.2)
    s += P("M -0.5 6 C -6 9 -11 8 -16 12 L -15 9 C -10 6 -6 6 -1 5 Z", VIO2, 0.9)
    s += star4(0, -12 + dy * 0.2, 2.2, VIO3, 0.6)
    return s

def ghost(pose):
    """a small friendly ghost of the tower, drifting right; its tail waves"""
    w = (0, 2.5, -2.5)[pose]
    d = ("M 9 -4 C 9 -12 2 -15 -3 -13 C -9 -11 -11 -5 -11 0 C -13 3 -17 %.1f -22 %.1f C -18 %.1f -14 %.1f -9 7 "
         "C -4 10 4 9 8 4 C 10 1 10 -1 9 -4 Z") % (2 + w, 4 + w * 1.4, 7 + w, 8 + w * 0.6)
    s = blur(ids, P(d, GHOST2, 0), 1.6, 0.8)
    s += P(d, GHOST, 1.5, ' fill-opacity=".92"')
    s += P("M 2 -1 C 0 4 -6 5 -9 3", "none", 0) + LN("M -2 2 C -4 5 -8 5 -10 3", GHOST2, 1.1, .8)
    s += EL(1, -5, 1.4, 2.0, INK, 0) + EL(6, -5, 1.4, 2.0, INK, 0)
    s += '<circle cx="1.5" cy="-5.6" r=".5" fill="#fff"/><circle cx="6.5" cy="-5.6" r=".5" fill="#fff"/>'
    s += EL(3.6, -0.6, 1.4, 1.1, "#5a3a6a", 0)
    s += P("M 7 0 C 10 1 12 -1 13 -3", "none", 0) + LN("M 7 1 C 10 2 12 0 13 -2", GHOST, 2.0) + LN("M 7 1 C 10 2 12 0 13 -2", INK, 0.6, .6)
    return s

def at_fc(body): return at(body, FC[0], FC[1], FS)

BOOK_ORBIT = dict(center=[256, 330], radius=[200, 46], period=9.0, dip=-10, depth=[0.62, 1.0], dim=0.55)
GHOST_ORBIT = dict(center=[256, 236], radius=[196, 30], period=-12.0, dip=24, depth=[0.7, 1.0], dim=0.7)

# ================================================================ data
SPARK = {"kind": "glint", "sprite": "a_spark", "blend": "ADD", "life": 0.7, "gap": [0.5, 1.6]}
SET = {
    "key": "kara", "name": "Medivh's Haunt", "advRaid": "kara", 
    "raidBosses": ['Attumen the Huntsman', 'Moroes', 'Maiden of Virtue', 'Opera Hall', 'The Curator', 'Shade of Aran', 'Terestian Illhoof', 'Netherspite', 'Chess Event', 'Prince Malchezaar'], "raidName": "Karazhan", "short": "Kara",
    "lua": "Karazhan", "file": "karazhan",
    "about": "Medivh's Haunt: the Karazhan raid set, given whole on each cat's first clear of Karazhan in Adventure.",
    "preview_fur": "fur_cream",
    "pieces": [
        {"id": "set_kara_crown", "slot": "head", "kind": "head", "art": A("crown"), "name": "Crown of the King's Gambit", "rarity": 5,
         "icon": "INV_Crown_01", "boss": "Prince Malchezaar", "word": "crown",
         "svg": crown(), "layers": {"glow": crown_glow()},
         "anim": [
             {"kind": "pulse", "key": K(A("crown"), "glow"), "a": [0.2, 1.0], "speed": 1.6, "blend": "ADD"},
             dict(SPARK, n=2, spots=[cbox(70, 0, 186, 34)], size=[12, 20], color=[0.85, 0.7, 1.0]),
         ]},
        {"id": "set_kara_shoulders", "slot": "shoulder", "kind": "shoulder", "art": A("shoulders"), "name": "Rook Tower Pauldrons", "rarity": 4,
         "icon": "INV_Shoulder_22", "boss": "Chess Event", "word": "shoulders",
         "svg": tower(), "layers": {"glow": tower_glow()},
         "anim": [{"kind": "pulse", "key": K(A("shoulders"), "glow"), "a": [0.25, 1.0], "speed": 1.3, "blend": "ADD"}]},
        {"id": "set_kara_cape", "slot": "back", "kind": "back", "art": A("cape"), "name": "Opera Hall Curtains", "rarity": 4,
         "icon": "INV_Misc_Cape_20", "boss": "Opera Hall", "word": "curtains",
         "svg": curtains(), "layers": dict(core=curtains(tassels=False), **frames(3, tassel_frame, seed=2101, name="ts")),
         "anim": [
             {"kind": "swap", "key": K(A("cape"), "core")},
             {"kind": "flip", "keys": [K(A("cape"), "ts1"), K(A("cape"), "ts2"), K(A("cape"), "ts3"), K(A("cape"), "ts2")], "fps": 4},
             dict(SPARK, n=2, spots=[cbox(30, 110, 74, 200), cbox(182, 110, 226, 200)], size=[10, 16], color=[1.0, 0.85, 0.45]),
         ]},
        {"id": "set_kara_staff", "slot": "main", "kind": "weapon", "art": A("staff"), "name": "Staff of the Last Guardian", "rarity": 5,
         "icon": "INV_Staff_13", "boss": "Shade of Aran", "word": "staff",
         "svg": staff(), "layers": dict(glow=staff_glow(), **frames(3, staff_wisps, seed=2111, name="ws")),
         "anim": [
             {"kind": "pulse", "key": K(A("staff"), "glow"), "a": [0.3, 1.0], "speed": 1.9, "blend": "ADD"},
             {"kind": "flip", "keys": [K(A("staff"), "ws%d" % i) for i in (1, 2, 3)], "fps": 6, "blend": "ADD"},
         ]},
        {"id": "set_kara_aura", "slot": "effect", "kind": "effect", "art": A("aura"), "name": "Medivh's Floating Library", "rarity": 5,
         "icon": "INV_Misc_Book_09", "boss": "The Curator", "word": "aura", "glow": (0.6, 0.4, 1.0),
         "fx": {"layer": "back", "anim": "pulse"},
         "layers": dict(**{"bk%d" % (i + 1): at_fc(book(i)) for i in range(3)}, **{"gh%d" % (i + 1): at_fc(ghost(i)) for i in range(3)}),
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [0.55, 0.35, 1.0], "a": [0.35, 0.75], "speed": 0.9,
              "blend": "ADD", "at": "behind"},
             dict({"kind": "orbit", "keys": [K(A("aura"), "bk1"), K(A("aura"), "bk2"), K(A("aura"), "bk3"), K(A("aura"), "bk2")], "fps": 7, "n": 4,
                   "anchor": [256, 256], "scale": 0.7, "smallScale": 1.2, "bob": 6, "front": "front", "back": "behind",
                   "trail": {"sprite": "a_spark", "n": 3, "size": 16, "gap": 0.11, "lead": 1.5, "scatter": 4, "color": [0.75, 0.55, 1.0], "alpha": 0.9}},
                  **BOOK_ORBIT),
             dict({"kind": "orbit", "keys": [K(A("aura"), "gh1"), K(A("aura"), "gh2"), K(A("aura"), "gh3"), K(A("aura"), "gh2")], "fps": 4, "n": 2,
                   "anchor": [256, 256], "scale": 0.55, "smallScale": 1.2, "bob": 10, "front": "front", "back": "behind"}, **GHOST_ORBIT),
             {"kind": "particles", "sprite": "a_wisp", "n": 5, "box": cbox(40, 150, 216, 214), "vx": [-8, 8], "vy": [-55, -30],
              "life": [1.6, 2.6], "size": [26, 40], "color": [0.75, 0.9, 1.0], "color2": [0.65, 0.5, 1.0], "alpha": 0.6, "sway": 10, "at": "behind"},
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
