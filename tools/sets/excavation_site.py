"""Excavation Site: Wetlands set (WoW: Forever's own dungeon): frozen in time. A Titan dig site in the
Wetlands mountains, wrapped in mist and sudden flashes of light, where the Relic Guardian still keeps
watch. Titan steel with teal rune light and a turning dial, a grinning salt-crusted crocolisk, raptor
hide and quills from the thickets, a Dragonmaw staff lashed around a stolen floating titan shard, and a
timeless mist where motes of light hang still in the air. Given whole for finishing the dungeon in WoW.
  python3 tools/sets/excavation_site.py            -> Art/v/k_excav_*.tga, Art/excav_*.tga, Sets/ExcavationSite.lua
  python3 tools/set_preview.py tools/sets/excavation_site.py <out>   -> animated preview
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: titan silver-blue steel, teal rune light, peat and moss, salt white, frozen amber
STEEL, STEEL2, STEEL3, STEELD = "#a9bfd4", "#7790ab", "#dbe7f2", "#4f6580"
TEAL, TEAL2, TEALL = "#2fe3cb", "#139c8e", "#c4fff6"
MOSS, MOSS2, MOSSL = "#78a83c", "#4e7a26", "#b2d46a"
PEAT, PEAT2 = "#6b4a30", "#4a3220"
SALT, SALT2 = "#f7f4ea", "#d9d3c2"
AMBER, AMBER2, AMBERL = "#ffb63a", "#e07c18", "#ffe6a0"
CROC, CROC2, CROCL = "#5f8f5a", "#3f6a44", "#8dbb7a"
RAPT, RAPT2, RAPTL = "#d2924a", "#8a4e26", "#f0c286"
HIDE, HIDE2, HIDEL = "#8f8a4e", "#4a3220", "#b9b47c"  # olive-khaki raptor hide, no fur shares it
RUSSET = "#b4552e"
WOOD, WOOD2 = "#7a5232", "#a2734a"
DMAW = "#b83a2c"
TEALC = [0.45, 1.0, 0.92]

def A(p): return "excav_" + p

def frames(n, fn):
    return {"fl%d" % (k + 1): fn(k) for k in range(n)}

def blur(s): return '<g filter="url(#blur)">%s</g>' % s

def poly(pts):
    return "M " + " L ".join("%.1f %.1f" % p for p in pts) + " Z"

def rune(x, y, r, col=TEAL, w=2.2):
    """a small titan rune: a diamond crossed by a level bar, with a dot above and below"""
    d = r * 1.25
    return (LN("M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x, y - d, x + d, y, x, y + d, x - d, y), col, w)
            + LN("M %.1f %.1f L %.1f %.1f" % (x - d - 2.5, y, x + d + 2.5, y), col, w)
            + CI(x, y - d - 3.6, 1.5, col, 0) + CI(x, y + d + 3.6, 1.5, col, 0))

# ---------------------------------------------------------------- helm: Relic Guardian's Titan Visor (head space)
DOME = "M 40 108 Q 24 10 128 12 Q 232 10 216 108 L 208 146 Q 194 156 182 146 L 184 106 Q 128 92 72 106 L 74 146 Q 62 156 48 146 Z"
SLIT = "M 64 90 Q 128 72 192 90 L 188 101 Q 128 85 68 101 Z"
DIAL = (128, 42, 20)

def helm():
    clip = '<defs><clipPath id="exdome"><path d="%s"/></clipPath></defs>' % DOME
    s = clip + P(DOME, STEEL, 5)
    # plates: a lit crown, darker cheek guards, rivet lines
    inner = (P("M 0 0 L 256 0 L 256 30 Q 128 6 0 30 Z", STEEL3, 0)
             + P("M 0 88 Q 128 70 256 88 L 256 200 L 0 200 Z", STEEL2, 0)
             + LN("M 94 18 Q 78 44 76 86", STEELD, 3) + LN("M 162 18 Q 178 44 180 86", STEELD, 3))
    s += '<g clip-path="url(#exdome)">%s</g>' % inner + P(DOME, "none", 5)
    s += LN("M 54 56 Q 66 28 100 20", STEEL3, 5)
    for x, y in ((61, 128), (195, 128), (84, 30), (172, 30)): s += CI(x, y, 3.5, STEELD, 2)
    # side rune plates
    for x in (66, 190):
        s += RC(x - 11, 44, 22, 28, STEEL2, 4, 3.5) + rune(x, 59, 5.5, TEAL2, 2.4)
    # the wide eye-slit, glowing teal
    s += P(SLIT, TEAL2, 5) + P("M 76 90 Q 128 77 180 90 L 178 94 Q 128 82 78 95 Z", TEALL, 0)
    # the brow dial: bronze-amber rim, steel face, tick marks
    cx, cy, r = DIAL
    s += CI(cx, cy, r + 6, AMBER2, 4.5) + CI(cx, cy, r + 3, AMBER, 0) + CI(cx, cy, r - 2, STEELD, 3.5)
    for i in range(12):
        a = math.radians(i * 30)
        r0 = r - 7 if i % 3 == 0 else r - 5
        s += LN("M %.1f %.1f L %.1f %.1f" % (cx + math.sin(a) * r0, cy - math.cos(a) * r0, cx + math.sin(a) * (r - 3), cy - math.cos(a) * (r - 3)),
                TEALL if i % 3 == 0 else TEAL, 2.4 if i % 3 == 0 else 1.6)
    # little fins on the dome's crown
    fin = "M 121 20 L 128 4 L 135 20 Z"
    s += P(fin, STEEL2, 3.5)
    return HEAD(s)

def helm_hand(k):
    """the dial's hand, a quarter turn per frame"""
    cx, cy, r = DIAL
    a = math.radians(k * 90 + 30)
    tx, ty = cx + math.sin(a) * (r - 6), cy - math.cos(a) * (r - 6)
    bx, by = cx - math.sin(a) * 6, cy + math.cos(a) * 6
    px, py = math.cos(a) * 3.2, math.sin(a) * 3.2
    hand = P("M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (bx + px, by + py, tx, ty, bx - px, by - py, bx, by), TEALL, 2.5)
    return HEAD(hand + CI(cx, cy, 4.5, AMBER, 2.5))

def helm_eye():
    return HEAD(blur(P(SLIT, TEAL, 6)) + P("M 80 91 Q 128 79 176 91 L 174 95 Q 128 84 82 96 Z", "#ffffff", 0))

def helm_dialglow():
    cx, cy, r = DIAL
    return HEAD(blur(CI(cx, cy, r - 2, TEAL, 0)))

# ---------------------------------------------------------------- shoulders: Saltspine Crocscale Pauldrons (body space)
def croc_dome():
    cx, cy = SH_C
    return "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 30, cy + 10, cx + 30, cy - 22, cx, cy - 24,
        cx - 30, cy - 24, cx - 36, cy + 6, cx - 4, cy + 24, cx + 30, cy + 10)

def croc_spines():
    """salt-crusted dorsal spines along the top of the hide"""
    cx, cy = SH_C
    s = ""
    for i, (dx, h, lean) in enumerate(((-22, 18, -10), (-6, 24, -4), (12, 19, 4))):
        x, y = cx + dx, cy - 20 + abs(dx) * 0.12
        tip = (x + lean, y - h)
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - 9, y + 4, tip[0], tip[1], x + 9, y + 4), CROC2, 3.5)
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x - 4, y - h * 0.5, tip[0], tip[1], x + 4, y - h * 0.5,
               x, y - h * 0.38, x - 4, y - h * 0.5), SALT, 0)
    return s

def croc_head():
    """a grinning crocolisk head on the outer side, snout down and out"""
    cx, cy = SH_C
    s = ""
    upper = "M %d %d Q %d %d %d %d Q %d %d %d %d L %d %d Q %d %d %d %d Z" % (cx - 2, cy - 14, cx - 30, cy - 18, cx - 52, cy - 2,
        cx - 60, cy + 6, cx - 54, cy + 12, cx - 30, cy + 8, cx - 8, cy + 14, cx - 2, cy + 6)
    lower = "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx - 50, cy + 13, cx - 34, cy + 24, cx - 10, cy + 22,
        cx - 4, cy + 18, cx - 8, cy + 14, cx - 30, cy + 10, cx - 50, cy + 13)
    s += P(lower, CROC2, 4)
    # the grin: a red mouth line with salt-white teeth
    s += LN("M %d %d Q %d %d %d %d" % (cx - 52, cy + 12, cx - 30, cy + 12, cx - 8, cy + 15), "#8c2a24", 4)
    for i in range(6):
        x = cx - 48 + i * 7
        y = cy + 10 + i * 0.6
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - 2.8, y, x, y + 6, x + 2.8, y), SALT, 1.6)
    s += P(upper, CROC, 4.5)
    # nostrils, scales, brow and the amber eye
    s += CI(cx - 54, cy + 2, 2.2, INK, 0)
    for x, y in ((-40, 0), (-30, -4), (-20, -6)): s += EL(cx + x, cy + y, 4, 2.4, CROCL, 0)
    s += EL(cx - 14, cy - 10, 9, 7, CROC, 3.5)
    s += EL(cx - 14, cy - 10, 5.5, 4.5, AMBER, 2) + EL(cx - 14, cy - 10, 1.4, 3.6, INK, 0) + CI(cx - 16, cy - 12, 1.3, "#ffffff", 0)
    return s

def pauldron():
    cx, cy = SH_C
    dome = croc_dome()
    s = croc_spines() + P(dome, CROC, 5)
    sc = ""
    for r, (y, n, half) in enumerate([(cy - 14, 4, 26), (cy - 4, 5, 32), (cy + 6, 5, 34), (cy + 15, 4, 28)]):
        for i in range(n):
            x = cx + 4 - half + (2 * half) * (i + 0.5) / n + (4 if r % 2 else 0)
            sc += RC(x - 6, y - 4, 12, 9, CROC2 if (i + r) % 2 else CROC, 3, 2)
            sc += LN("M %.1f %.1f L %.1f %.1f" % (x - 3, y - 2, x + 2, y - 2), CROCL, 1.6)
    s += '<defs><clipPath id="excroc"><path d="%s"/></clipPath></defs><g clip-path="url(#excroc)">%s</g>' % (dome, sc)
    s += P(dome, "none", 5)
    # a salt-white crust along the rim, and a titan steel rivet strap
    rim = "M %d %d Q %d %d %d %d" % (cx - 34, cy + 8, cx - 4, cy + 26, cx + 30, cy + 10)
    s += LN(rim, INK, 10) + LN(rim, SALT2, 6) + LN(rim, SALT, 2.5)
    cx, cy = SH_C
    s += '<g transform="translate(%d %d) scale(1.2) translate(%d %d)">%s</g>' % (cx + 12, cy + 2, -cx, -cy, croc_head())
    return BOTH(s)

def pauldron_mask():
    return BOTH(P(croc_dome(), "#ffffff", 0))

# ---------------------------------------------------------------- chest: Shadetooth's Raptor-Hide Vest (body space)
CLAWS = [((142, 146), (154, 166), (158, 192), 0.0), ((154, 142), (166, 162), (171, 186), 2.1), ((166, 140), (176, 156), (181, 178), 4.2)]

def slash(i, w):
    """a claw mark: a curved sliver, thin at both ends"""
    a, m, b, _ = CLAWS[i]
    return "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (a + (m[0] + w, m[1] - w * 0.5) + b + (m[0] - w, m[1] + w * 0.5) + a)

NECK_Y = 132

def chest():
    s = P(BODY_OUT, HIDE, 5)
    stripes = ""
    for i, x in enumerate(range(64, 206, 22)):
        stripes += P("M %d 112 Q %d 150 %d 162 Q %d 190 %d 216 L %d 216 Q %d 186 %d 160 Q %d 146 %d 112 Z" % (
            x, x - 8, x + 2, x - 6, x + 2, x + 10, x + 4, x + 10, x + 2, x + 8), HIDE2, 0)
    stripes += P("M 60 170 Q 128 186 200 170 L 200 216 L 60 216 Z", HIDEL, 0)
    # a thick dark leather trim just inside the edge, so the vest reads as a garment on every fur
    stripes += LN(BODY_OUT, PEAT2, 16)
    s += '<defs><clipPath id="exbody"><path d="%s"/></clipPath></defs><g clip-path="url(#exbody)">%s</g>' % (BODY_OUT, stripes)
    s += P(BODY_OUT, "none", 5)
    # the front opening with leather lacing
    s += LN("M 128 140 L 128 214", PEAT2, 4)
    for y in range(150, 210, 12):
        s += LN("M 120 %d L 136 %d M 136 %d L 120 %d" % (y, y + 8, y, y + 8), RAPTL, 2.2)
    # claw marks raked across the hide (they glow red in turn)
    for i in range(3): s += P(slash(i, 4.5), "#7a2620", 2.6)
    # moss-green hem with a titan steel buckle
    s += RC(58, 202, 140, 12, MOSS2, 4, 4) + LN("M 64 206 L 192 206", MOSSL, 2)
    s += RC(118, 198, 20, 18, STEEL, 3, 3.5) + CI(128, 207, 3.5, TEAL, 0)
    # the raptor-tooth necklace
    s += LN("M 82 %d Q 128 %d 174 %d" % (NECK_Y - 4, NECK_Y + 26, NECK_Y - 4), INK, 5) + LN("M 82 %d Q 128 %d 174 %d" % (NECK_Y - 4, NECK_Y + 26, NECK_Y - 4), PEAT, 2.5)
    for i in range(7):
        t = (i + 0.5) / 7
        x = 82 + 92 * t
        y = (1 - t) ** 2 * (NECK_Y - 4) + 2 * t * (1 - t) * (NECK_Y + 26) + t * t * (NECK_Y - 4)
        L = 15 if i == 3 else 11
        s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x - 3.5, y, x - 3, y + L * 0.7, x + 1.5, y + L, x + 1, y + L * 0.5, x + 3.5, y),
               SALT if i != 3 else AMBERL, 2.2)
    return s

def claw_glow(i):
    return blur(P(slash(i, 7), "#ff3a26", 0)) + P(slash(i, 2.5), "#ffb09a", 0)

# ---------------------------------------------------------------- cape: Thicket Hunter's Quill Drape (side drapes)
def quill(x, y, ang, L, W, col, col2, ink=2.6):
    a = math.radians(ang)
    ux, uy = math.sin(a), math.cos(a)
    vx, vy = math.cos(a), -math.sin(a)
    tip = (x + ux * L, y + uy * L)
    m1 = (x + ux * L * 0.45 + vx * W, y + uy * L * 0.45 + vy * W)
    m2 = (x + ux * L * 0.45 - vx * W, y + uy * L * 0.45 - vy * W)
    s = P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x, y, m1[0], m1[1], tip[0], tip[1], m2[0], m2[1], x, y), col, ink)
    s += LN("M %.1f %.1f L %.1f %.1f" % (x, y, x + ux * L * 0.85, y + uy * L * 0.85), col2, 1.6)
    return s

def cape():
    s = "".join(P(p, MOSS2, 5) for p in DRAPE_OUT) + "".join(P(p, PEAT, 3) for p in DRAPE_IN)
    for side in DRAPE_EDGE:
        pts = qpts(*side, n=6)
        sg = -1 if pts[0][0] < 128 else 1
        # big quills shingled down the drape, russet and moss green in turn
        for i, (x, y) in enumerate(pts[1:]):
            for j, (off, col) in enumerate(((14, RUSSET), (2, MOSS))):
                c = col if i % 2 == 0 else (MOSS if col == RUSSET else RUSSET)
                s += quill(x - sg * off, y - 6, sg * (24 + j * 10), 24 + i * 2, 8, c, RAPTL if c == RUSSET else MOSSL)
        # moss tufts at the top
        x0, y0 = pts[0]
        for dx, dy in ((-4, 6), (6, 8), (14, 14)):
            s += CI(x0 - sg * dx, y0 + dy, 6, MOSS, 2.6) + CI(x0 - sg * dx - 1.5, y0 + dy - 2, 2.2, MOSSL, 0)
    return s

def cape_quills(k):
    """the long outer quills along the edge, ruffling"""
    rnd = random.Random(70 + k)
    s = ""
    for side in DRAPE_EDGE:
        pts = qpts(*side, n=8)
        sg = -1 if pts[0][0] < 128 else 1
        for i, (x, y) in enumerate(pts[2::2]):
            ang = sg * (55 + i * 4 + (rnd.random() - 0.5) * 16 + (k - 1) * 12)
            col = RUSSET if i % 2 else MOSS
            s += quill(x, y, ang, 22 + i * 1.5, 7, col, RAPTL if col == RUSSET else MOSSL, 2.6)
    return s

# ---------------------------------------------------------------- weapon: Dragonmaw Relic-Shard Staff (right paw)
SHARD = [(0, -196), (14, -170), (8, -146), (-2, -138), (-12, -152), (-14, -176)]
def staff():
    s = ""
    # a crooked dark wood haft
    s += P("M -6 34 Q -9 -40 -4 -120 L 6 -120 Q 2 -40 6 34 Z", WOOD, 4)
    s += LN("M -2 28 Q -4 -40 -1 -112", WOOD2, 2)
    # leather lashing and a Dragonmaw red rag
    for y in (-100, -60, 8):
        for j in range(3): s += LN("M -8 %d L 8 %d" % (y + j * 5, y + j * 5 - 3), PEAT2, 3.5)
    s += P("M 6 -96 Q 26 -88 30 -64 Q 20 -72 14 -70 Q 16 -80 6 -84 Z", DMAW, 3)
    s += P("M -6 -54 Q -20 -40 -18 -24 Q -12 -34 -6 -34 Z", DMAW, 3)
    # bone prongs gripping nothing: the shard floats above them
    prong = "M -4 -118 Q -26 -124 -24 -146 Q -16 -134 -4 -130 Z"
    s += P(prong, SALT2, 3.5) + mirror(P(prong, SALT2, 3.5), 0)
    s += CI(0, -122, 6, PEAT, 3)
    # the stolen titan shard
    s += P(poly(SHARD), TEAL2, 4)
    s += P(poly([(0, -196), (14, -170), (2, -166), (-14, -176)]), TEAL, 0)
    s += P(poly([(0, -192), (-10, -176), (-4, -172)]), TEALL, 0)
    s += LN("M 2 -184 L 2 -160 M -4 -168 L 8 -168", "#ffffff", 2)
    s += P(poly(SHARD), "none", 4)
    return RHAND(s)

def staff_mask():
    return RHAND(P(poly(SHARD), "#ffffff", 0))

def staff_glow():
    return RHAND(blur(CI(0, -166, 34, TEAL, 0)) + blur(CI(0, -168, 16, TEALL, 0)))

def staff_chips(k):
    """three titan chips circling the shard, held still between ticks"""
    s = ""
    for j in range(3):
        a = math.radians(j * 120 + k * 30)
        x, y = math.cos(a) * 26, -166 + math.sin(a) * 9
        chip = poly([(x, y - 8), (x + 5.2, y), (x, y + 8), (x - 5.2, y)])
        s += blur(CI(x, y, 9, TEAL, 0)) + LN(chip, TEAL2, 1) + '<path d="%s" fill="%s"/>' % (chip, TEALL if j else TEAL)
    return RHAND(s)

# ---------------------------------------------------------------- aura: Highland Horror's Timeless Mist
def mist_mask():
    return blur('<ellipse cx="128" cy="210" rx="118" ry="30" fill="#ffffff"/>') + '<ellipse cx="128" cy="212" rx="104" ry="20" fill="#ffffff"/>'

def roots(k):
    """Highland Horror's roots creeping up at the cat's sides, curling a little more each frame"""
    s = ""
    for sg in (-1, 1):
        for j, (x0, h, w) in enumerate(((40, 52, 7), (58, 34, 5.5), (24, 30, 5))):
            curl = 8 + k * 4 + j * 3
            bx = 128 + sg * (128 - x0)
            pts = [(bx, 228), (bx - sg * 6, 228 - h * 0.45), (bx + sg * curl * 0.4, 228 - h * 0.85), (bx + sg * curl, 228 - h)]
            d = "M %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f" % (pts[0] + pts[1] + pts[2] + pts[3])
            s += LN(d, INK, w + 4) + LN(d, MOSS2 if j else MOSS, w)
            tx, ty = pts[3]
            s += EL(tx + sg * 3, ty - 2, 6, 3.5, MOSSL, 2.2, -sg * 30)
    return s

MISTC = [0.85, 1.0, 0.95]
SET = {
    "key": "excav", "name": "Excavation Site", "foreverDungeon": "excav", "lua": "ExcavationSite", "file": "excavation_site",
    "about": "Excavation Site set: a Titan dig site in the Wetlands frozen in time, titan steel and teal rune light, crocolisk and raptor hide, given whole for finishing Excavation Site: Wetlands in WoW.",
    "preview_fur": "fur_ginger",
    "pieces": [
        {"id": "set_excav_visor", "slot": "head", "kind": "head", "art": A("visor"), "name": "Relic Guardian's Titan Visor", "rarity": 5,
         "icon": "INV_Helmet_47", "boss": "Relic Guardian", "word": "helm",
         "svg": helm(), "layers": dict(frames(4, helm_hand), eye=helm_eye(), dial=helm_dialglow()),
         "anim": [
             {"kind": "pulse", "key": K(A("visor"), "eye"), "a": [0.25, 1.0], "speed": 2.0, "blend": "ADD"},
             {"kind": "pulse", "key": K(A("visor"), "dial"), "a": [0.1, 0.6], "speed": 1.0, "blend": "ADD"},
             {"kind": "flip", "keys": [K(A("visor"), "fl%d" % i) for i in range(1, 5)], "fps": 1.5},
         ] + [
             {"kind": "particles", "sprite": "t_sparkle", "n": n, "box": box, "vx": [-4, 4], "vy": [-4, 4], "life": [2.5, 3.5],
              "size": [24, 34], "color": TEALC, "at": "front"}
             for n, box in ((2, [60, 0, 452, 80]), (1, [40, 60, 120, 240]), (1, [392, 60, 472, 240]))
         ]},
        {"id": "set_excav_shoulders", "slot": "shoulder", "kind": "shoulder", "art": A("shoulders"), "name": "Saltspine Crocscale Pauldrons", "rarity": 4,
         "icon": "INV_Shoulder_14", "boss": "Saltspine", "word": "shoulders",
         "svg": pauldron(), "layers": {"mask": pauldron_mask()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("shoulders"), "mask"), "scale": 80, "vx": 34, "vy": 6, "color": [0.8, 1.0, 0.92], "blend": "ADD", "alpha": 0.7},
             {"kind": "glint", "sprite": "a_spark", "n": 2, "spots": [[90, 160, 150, 200], [362, 160, 422, 200]], "size": [16, 24],
              "gap": [0.5, 1.4], "color": [1, 1, 0.94], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_excav_vest", "slot": "chest", "kind": "chest", "art": A("vest"), "name": "Shadetooth's Raptor-Hide Vest", "rarity": 4,
         "icon": "INV_Chest_Leather_08", "boss": "Shadetooth", "word": "vest",
         "svg": chest(), "layers": {"claw1": claw_glow(0), "claw2": claw_glow(1), "claw3": claw_glow(2)},
         "anim": [
             {"kind": "pulse", "key": K(A("vest"), "claw%d" % (i + 1)), "a": [0.0, 1.0], "speed": 2.4, "phase": -CLAWS[i][3], "blend": "ADD"}
             for i in range(3)
         ] + [
             {"kind": "glint", "sprite": "a_spark", "n": 2, "spots": [[170, 236, 342, 286]], "size": [14, 20], "gap": [0.4, 1.2],
              "color": [1, 0.98, 0.9], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_excav_cape", "slot": "back", "kind": "back", "art": A("cape"), "name": "Thicket Hunter's Quill Drape", "rarity": 4,
         "icon": "INV_Misc_Cape_16", "boss": "Shadetooth", "word": "cape",
         "svg": cape(), "layers": frames(3, cape_quills),
         "anim": [
             {"kind": "flip", "keys": [K(A("cape"), "fl%d" % i) for i in range(1, 4)], "fps": 4},
             {"kind": "particles", "sprite": "a_glow", "n": 3, "box": [40, 260, 110, 400], "vx": [-30, -14], "vy": [-8, 6], "life": [1.6, 2.4],
              "size": [20, 30], "color": [0.8, 1.0, 0.5], "sway": 6, "blend": "ADD", "at": "behind"},
             {"kind": "particles", "sprite": "a_glow", "n": 3, "box": [402, 260, 472, 400], "vx": [14, 30], "vy": [-8, 6], "life": [1.6, 2.4],
              "size": [20, 30], "color": [0.8, 1.0, 0.5], "sway": 6, "blend": "ADD", "at": "behind"},
         ]},
        {"id": "set_excav_staff", "slot": "main", "kind": "weapon", "art": A("staff"), "name": "Dragonmaw Relic-Shard Staff", "rarity": 5,
         "icon": "INV_Staff_13", "boss": "Relic Guardian", "word": "staff",
         "svg": staff(), "layers": dict(frames(4, staff_chips), mask=staff_mask(), glow=staff_glow()),
         "anim": [
             {"kind": "pulse", "key": K(A("staff"), "glow"), "a": [0.3, 0.9], "speed": 1.6, "blend": "ADD"},
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("staff"), "mask"), "scale": 60, "vx": 10, "vy": -14, "color": [0.85, 1.0, 1.0], "blend": "ADD", "alpha": 0.9},
             {"kind": "flip", "keys": [K(A("staff"), "fl%d" % i) for i in range(1, 5)], "fps": 2},
             {"kind": "glint", "sprite": "a_spark", "n": 1, "spots": "piece", "size": [40, 60], "life": 0.5, "gap": [2.0, 3.5],
              "color": [1, 1, 1], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_excav_aura", "slot": "effect", "kind": "effect", "art": "fx_excav_mist", "name": "Highland Horror's Timeless Mist", "rarity": 4,
         "icon": "Spell_Nature_StrangleVines", "boss": "Highland Horror", "word": "aura", "glow": (0.6, 0.95, 0.9),
         "fx": {"layer": "back", "anim": "pulse"},
         "layers": dict(frames(3, roots), mist=mist_mask()),
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [0.3, 0.95, 0.85], "a": [0.15, 0.4], "speed": 1.0, "blend": "ADD", "at": "behind"},
             {"kind": "glint", "sprite": "a_glow", "n": 2, "spots": [[0, 0, 140, 200], [372, 0, 512, 200]], "size": [240, 340], "life": 0.35, "gap": [1.5, 3.0],
              "color": [1, 1, 1], "blend": "ADD", "at": "behind"},
             {"kind": "glint", "sprite": "a_catglow", "n": 1, "spots": [[256, 256, 256, 256]], "size": [512, 512], "life": 0.25, "gap": [3.0, 5.0],
              "color": [1, 1, 1], "blend": "ADD", "at": "behind"},
             {"kind": "flip", "keys": [K("fx_excav_mist", "fl%d" % i) for i in range(1, 4)], "fps": 2, "at": "behind"},
             {"kind": "scroll", "sprite": "a_glow", "mask": K("fx_excav_mist", "mist"), "scale": 110, "vx": 12, "vy": 0, "color": MISTC, "alpha": 0.6, "at": "front"},
             # motes hang still in the mist behind the cat, around its outline, never on its face
             {"kind": "particles", "sprite": "t_sparkle", "n": 7, "box": [20, 40, 492, 450], "vx": [-3, 3], "vy": [-3, 3], "life": [3.0, 4.5],
              "size": [18, 28], "color": TEALC, "at": "behind"},
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
