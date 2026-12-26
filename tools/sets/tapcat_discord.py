"""TapCat Discord Party set (2.0, a giveaway set, Epic): only for winners of a TapCat Discord giveaway
(giveaways/winners.json, tools/make_gifts.py, Gifts.lua). Discord blurple with party pink, sunny yellow and
mint: a tilted party hat with paw prints, a pink pom-pom and a frilly white band, a blurple party vest
with a pink bow tie and a round paw badge, a streamer cape sprinkled with confetti, a party popper that
keeps popping streamers and confetti, a kitty balloon bobbing on its string, and an aura of falling
confetti and little paw chat bubbles.
No zone, bosses, recipes, chests or shop: the next patch gives the whole set to a winner's cats when that
character logs in.
  python3 tools/sets/tapcat_discord.py            -> Art/v/k_dsc_*.tga, Art/dsc_*.tga, Sets/TapCatDiscord.lua
  python3 tools/set_preview.py tools/sets/tapcat_discord.py <out>   -> animated preview
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: Discord blurple, party pink, sunny yellow, mint, white
BLU, BLU2, BLU3, BLUD, BLUDD = "#5865f2", "#7f8bff", "#c2c8ff", "#3c45b8", "#272d82"
PINK, PINK2, PINKD = "#eb459e", "#ff9ad2", "#b52d78"
YEL, YEL2, YELD = "#fee75c", "#fff6b0", "#d9b520"
MINT, MINT2 = "#57f287", "#b8ffd2"
WHITE, CREAM = "#ffffff", "#f4f5ff"
CONF = [PINK, YEL, MINT, WHITE, BLU2]
BLUC = [0.55, 0.6, 1.0]
PINKC = [1.0, 0.6, 0.85]

WIDEBLUR = ('<defs><filter id="wblur%s" filterUnits="userSpaceOnUse" x="-400" y="-400" width="1100" height="1100">'
            '<feGaussianBlur stdDeviation="%s"/></filter></defs>')
def blur(s, sd=5):
    tag = str(sd).replace(".", "_")
    return (WIDEBLUR % (tag, sd)) + '<g filter="url(#wblur%s)">%s</g>' % (tag, s)

def sprite(inner, S=32):
    """a small particle sprite: the drawing centred in an exact S x S box (faint corner dots fix the crop)"""
    dots = ('<rect x="2" y="2" width="1" height="1" fill="#fff" opacity=".03"/>'
            '<rect x="%d" y="%d" width="1" height="1" fill="#fff" opacity=".03"/>' % (1 + S, 1 + S))
    return '<g transform="translate(%.1f %.1f)">%s</g>%s' % (2 + S / 2.0, 2 + S / 2.0, inner, dots)

def rot(x, y, ang, s, sc=1.0):
    return '<g transform="translate(%.1f %.1f) rotate(%.1f) scale(%.3f)">%s</g>' % (x, y, ang, sc, s)

# canvas helpers: a point in head space / body space / the right paw -> the 512 canvas (for particle boxes)
def hc(x, y): return [round(2 * (128 + (x - 128) * 0.8)), round(2 * (16 + (y - 28) * 0.8 + 16))]
def bc(x, y): return [round(2 * x), round(2 * (y + 16))]
def rc(x, y):
    a = math.radians(14)
    return bc(166 + x * math.cos(a) - y * math.sin(a), 200 + x * math.sin(a) + y * math.cos(a))
def box(p, q): return [min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1])]

def star4(x, y, r, fill=WHITE, ink=2.2, thin=0.3):
    t = r * thin
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
        x, y - r, x + t, y - t, x + r, y, x + t, y + t, x, y + r, x - t, y + t, x - r, y, x - t, y - t, x, y - r)
    return P(d, fill, ink)

def paw(x, y, s=1.0, fill=WHITE, ink=0):
    """a paw print centred on its big pad"""
    out = EL(x, y + 2 * s, 5.2 * s, 4.4 * s, fill, ink)
    for dx, dy, r in ((-6.2, -4.2, 2.3), (-2.2, -7.6, 2.4), (2.2, -7.6, 2.4), (6.2, -4.2, 2.3)):
        out += EL(x + dx * s, y + dy * s, r * s, r * 1.2 * s, fill, ink)
    return out

def confetti_bits(seed, n, x0, y0, x1, y1, size=3.2, ink=1.0):
    """little rectangles and dots scattered in a box (fixed, from a seed)"""
    import random
    rnd = random.Random(seed)
    s = ""
    for i in range(n):
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        col = CONF[i % len(CONF)]
        if i % 3 == 2:
            s += CI(x, y, size * 0.55, col, ink)
        else:
            s += rot(x, y, rnd.uniform(-70, 70), RC(-size, -size * 0.45, size * 2, size * 0.9, col, 0.6, ink))
    return s

# ---------------------------------------------------------------- the party hat (head space)
TILT = 'transform="rotate(12 128 66)"'
CONE = "M 89 66 L 130 -38 L 171 64 Q 130 77 89 66 Z"
APEX = (130, -38)
FOOT = "M 90 66 Q 130 80 170 64"

def frill():
    """a frilly white collar round the hat's foot: little scallops under a white band"""
    s = ""
    pts = qpts((90, 66), (130, 80), (170, 64), 9)
    for x, y in pts:
        s += CI(x, y + 6, 5.2, WHITE, 2.6)
    s += LN(FOOT, INK, 15) + LN(FOOT, WHITE, 10) + LN("M 96 66 Q 130 77 164 64", BLU3, 1.6, .8)
    return s

def hat():
    s = '<g %s>' % TILT
    s += P(CONE, BLU, 5)
    s += '<clipPath id="dschat"><path d="%s"/></clipPath>' % CONE
    stripes = ""
    # pink and white bands round the cone
    for k, col in enumerate((PINK, WHITE, PINK, WHITE)):
        y = 38 - k * 27
        stripes += P("M 70 %d L 190 %d L 190 %d L 70 %d Z" % (y + 14, y - 6, y + 3, y + 23), col, 0)
    stripes += P("M 142 -70 L 196 -70 L 196 84 L 156 84 Z", BLUD, 0)
    stripes += LN("M 108 50 L 128 -34", BLU3, 3.5, .7)
    s += '<g clip-path="url(#dschat)">%s</g>' % stripes
    # paw prints on the blurple bands
    s += paw(117, 55, 0.95, WHITE) + paw(143, 26, 0.78, YEL2) + paw(125, 0, 0.64, WHITE)
    s += P(CONE, "none", 5)
    # the frilly collar and a pink pom-pom with speckles
    s += frill()
    ax, ay = APEX
    s += CI(ax, ay - 6, 14, PINK, 4.5)
    s += CI(ax - 4, ay - 11, 5.5, PINK2, 0) + CI(ax + 6, ay - 2, 2.3, YEL, 0) + CI(ax - 7, ay + 1, 1.9, WHITE, 0) + CI(ax + 3, ay - 14, 1.6, YEL2, 0)
    s += star4(ax + 18, ay - 18, 5.5, YEL2, 1.8)
    s += '</g>'
    return HEAD(s)

def hat_mask():
    return HEAD('<g %s>%s</g>' % (TILT, P(CONE, "#ffffff", 0)))

def hat_glow():
    ax, ay = APEX
    s = blur(CI(ax, ay - 5, 12, PINK2, 0), 4) + CI(ax - 4, ay - 11, 3.5, "#ffffff", 0)
    s += star4(ax + 18, ay - 18, 4, "#ffffff", 0)
    return HEAD('<g %s>%s</g>' % (TILT, s))

# ---------------------------------------------------------------- the party vest (body space)
LAPEL_L = "M 104 118 L 126 168 L 114 196 Q 98 164 90 124 Z"
BADGE = (154, 150, 13)

def vest():
    s = P(BODY_OUT, BLU, 5)
    s += '<g clip-path="url(#chestclip)">%s%s%s</g>' % (
        P("M 54 214 Q 60 160 80 118 L 54 118 Z", BLUD, 0), P("M 202 214 Q 196 160 176 118 L 202 118 Z", BLUD, 0),
        confetti_bits(7, 16, 64, 128, 192, 210, 3.0, 0.9))
    # the white shirt front with yellow buttons
    s += P("M 104 118 Q 128 126 152 118 L 140 182 L 128 198 L 116 182 Z", CREAM, 3.5)
    for y in (150, 168):
        s += CI(128, y, 2.6, YEL, 1.4)
    # the light blurple lapels
    s += P(LAPEL_L, BLU2, 4) + LN("M 104 124 L 124 166", BLU3, 1.8, .7)
    s += mirror(P(LAPEL_L, BLU2, 4) + LN("M 104 124 L 124 166", BLU3, 1.8, .7), 128)
    # a pink bow tie
    s += P("M 128 133 L 110 123 Q 106 133 110 143 Z", PINK, 3) + P("M 128 133 L 146 123 Q 150 133 146 143 Z", PINK, 3)
    s += LN("M 114 128 L 116 138", PINK2, 1.6, .8) + LN("M 142 128 L 140 138", PINK2, 1.6, .8)
    s += CI(128, 133, 4.4, PINKD, 2.6)
    # the round paw badge on the chest
    bx, by, br = BADGE
    s += CI(bx, by, br, YEL, 3.5) + CI(bx, by, br - 3.5, BLU, 2.4) + paw(bx, by + 1, 0.92, WHITE)
    s += CI(bx - 5, by - 6, 1.6, "#ffffff", 0)
    # a yellow hem
    s += LN("M 62 206 Q 128 222 194 206", INK, 9) + LN("M 62 206 Q 128 222 194 206", YEL, 5) + LN("M 64 205 Q 128 220 192 205", YEL2, 1.4, .7)
    return s

def vest_badge():
    bx, by, br = BADGE
    return CI(bx, by, br - 2, "#ffffff", 0) + LN("M 62 206 Q 128 222 194 206", "#ffffff", 5)

def vest_glow():
    bx, by, br = BADGE
    return blur(CI(bx, by, br + 3, BLU2, 0), 4) + blur(CI(128, 133, 6, PINK2, 0), 3)

# ---------------------------------------------------------------- the streamer cape (side drapes)
def edge_d(side, inset=4):
    pts = qpts(*side, n=10)
    return "M " + " L ".join("%.1f %.1f" % (x + (inset if x < 128 else -inset), y) for x, y in pts)

def cape():
    s = "".join(P(p, BLU, 5) for p in DRAPE_OUT)
    s += '<clipPath id="dscdrape"><path d="%s"/><path d="%s"/></clipPath>' % DRAPE_OUT
    s += '<g clip-path="url(#dscdrape)">%s%s</g>' % (
        confetti_bits(3, 14, 28, 120, 92, 214, 3.2, 1.0), confetti_bits(5, 14, 164, 120, 228, 214, 3.2, 1.0))
    s += "".join(P(p, BLUDD, 3) for p in DRAPE_IN)
    for p in DRAPE_OUT: s += P(p, "none", 5)
    # a yellow edge, with curly streamers hanging off the hem
    for side in DRAPE_EDGE:
        d = edge_d(side)
        s += LN(d, INK, 10) + LN(d, YEL, 5.5) + LN(d, YEL2, 1.4, .7)
    for sx in (-1, 1):
        for k, (x, y, col) in enumerate(((128 + sx * 96, 204, PINK), (128 + sx * 82, 210, MINT), (128 + sx * 68, 210, YEL))):
            d = "M %d %d q %d 6 0 12 q %d 6 0 12" % (x, y, sx * 6, -sx * 6)
            s += LN(d, INK, 6) + LN(d, col, 3)
        # round paw clasps at the shoulders
        x = 128 + sx * 52
        s += CI(x, 113, 9, YEL, 3.2) + paw(x, 114, 0.55, BLU)
    return s

def cape_mask():
    return "".join(P(p, "#ffffff", 0) for p in DRAPE_OUT)

def cape_glow():
    s = ""
    for side in DRAPE_EDGE:
        s += blur(LN(edge_d(side), BLU3, 8), 4)
    for sx in (-1, 1):
        s += blur(CI(128 + sx * 52, 113, 10, YEL2, 0), 4)
    return s

# ---------------------------------------------------------------- the party popper (right paw)
POPPER = "M -7 8 L -18 -46 Q 0 -54 18 -46 L 7 8 Q 0 12 -7 8 Z"
def popper():
    s = P(POPPER, YEL, 4)
    s += '<clipPath id="dscpop"><path d="%s"/></clipPath>' % POPPER
    s += '<g clip-path="url(#dscpop)">%s</g>' % (
        P("M -30 -36 L 30 -22 L 30 -12 L -30 -26 Z", BLU, 0) + P("M -30 -14 L 30 0 L 30 8 L -30 -6 Z", PINK, 0)
        + LN("M -10 -40 L -4 4", "#ffffff", 3, .7))
    s += P(POPPER, "none", 4)
    s += EL(0, -47, 18, 5, BLUD, 3.5)
    s += EL(0, 9, 7, 3.5, PINK, 2.5)
    # a few streamers already out
    s += LN("M -4 -50 q -10 -10 -4 -20 q 6 -10 -2 -20", INK, 6) + LN("M -4 -50 q -10 -10 -4 -20 q 6 -10 -2 -20", PINK, 3)
    s += LN("M 5 -50 q 12 -8 8 -18", INK, 6) + LN("M 5 -50 q 12 -8 8 -18", MINT, 3)
    return RHAND(s)

def popper_mask():
    return RHAND(P(POPPER, "#ffffff", 0))

def pop(k):
    """streamers curling out of the popper: 3 frames, longer and curlier each time"""
    s = ""
    grow = (0.55, 0.8, 1.0)[k]
    for j, (col, ang) in enumerate(((PINK, -26), (YEL, -6), (MINT, 14), (BLU2, 32))):
        a = math.radians(ang - 90)
        L = (34 + 8 * j) * grow
        x1, y1 = L * math.cos(a), -50 + L * math.sin(a)
        wig = (6 + 3 * k) * (1 if j % 2 else -1)
        d = "M 0 -50 Q %.1f %.1f %.1f %.1f T %.1f %.1f" % (x1 * 0.4 + wig, -50 + (y1 + 50) * 0.4, x1 * 0.7, -50 + (y1 + 50) * 0.7,
                                                         x1, y1)
        s += LN(d, INK, 5.5) + LN(d, col, 3)
    for i, (x, y) in enumerate(((-18, -86), (14, -96), (-4, -104), (22, -78), (-24, -70))):
        if i <= k + 2:
            s += rot(x * grow, -50 + (y + 50) * grow, 30 * i + 20 * k, RC(-3, -1.5, 6, 3, CONF[i % len(CONF)], 0.6, 1))
    return RHAND(s)

def popper_glow():
    return RHAND(blur(EL(0, -50, 20, 9, YEL2, 0), 5) + star4(0, -54, 4, "#ffffff", 0))

# ---------------------------------------------------------------- the kitty balloon (left paw)
BALLOON = (30, 68, 23)
def balloon_body(dx=0.0, dy=0.0, sway=0.0):
    x, y, r = BALLOON
    x, y = x + dx, y + dy
    hx, hy = LEFT_HAND
    s = ""
    # the string from the knot to the paw, with a little curl
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f T %.1f %.1f" % (x, y + r + 5, x + 10 + sway, y + r + 30, (x + hx) / 2.0 + 4, (y + r + hy) / 2.0 + 8, hx - 4, hy - 8)
    s += LN(d, INK, 2.2)
    # ears, the round head, the knot
    s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - r * 0.85, y - r * 0.35, x - r * 0.75, y - r * 1.35, x - r * 0.15, y - r * 0.92), BLU, 3.5)
    s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x + r * 0.85, y - r * 0.35, x + r * 0.75, y - r * 1.35, x + r * 0.15, y - r * 0.92), BLU, 3.5)
    s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - r * 0.68, y - r * 0.55, x - r * 0.68, y - r * 1.05, x - r * 0.35, y - r * 0.82), PINK2, 0)
    s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x + r * 0.68, y - r * 0.55, x + r * 0.68, y - r * 1.05, x + r * 0.35, y - r * 0.82), PINK2, 0)
    s += EL(x, y, r, r * 0.94, BLU, 4)
    s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - 4, y + r + 6, x, y + r - 1, x + 4, y + r + 6), BLUD, 2.4)
    # a happy cat face and a shine
    s += CI(x - 7, y - 1, 2.6, WHITE, 0) + CI(x + 7, y - 1, 2.6, WHITE, 0)
    s += LN("M %.1f %.1f q 3 3 6 0 q 3 3 6 0" % (x - 6, y + 6), WHITE, 2)
    s += EL(x - 9, y - 10, 5, 3, "#ffffff", 0, -35)
    return s

def balloon():
    return balloon_body()

def balloon_core():
    """while it bobs (the flipbook), the piece itself shows only the end of the string in the paw"""
    hx, hy = LEFT_HAND
    return LN("M %d %d L %d %d" % (hx - 10, hy - 18, hx - 4, hy - 8), INK, 2.2)

def balloon_frame(k):
    t = 2 * math.pi * k / 4.0
    return balloon_body(1.5 * math.sin(t), -3 * math.sin(t), 4 * math.cos(t))

def balloon_glow():
    x, y, r = BALLOON
    return blur(CI(x, y, r + 6, BLU3, 0), 6)

# ---------------------------------------------------------------- the aura: confetti and paw chat bubbles
def confetti_sprite():
    s = ""
    for (x, y, a, col) in ((-6, -5, 20, PINK), (6, -6, -30, YEL), (-4, 6, -50, MINT), (7, 5, 40, BLU2)):
        s += rot(x, y, a, RC(-4, -2, 8, 4, col, 1, 1.2))
    return sprite(s, 24)

def bubble_sprite():
    """a little white chat bubble with a blurple paw in it"""
    s = P("M -11 -9 Q -11 -13 -7 -13 L 9 -13 Q 13 -13 13 -9 L 13 3 Q 13 7 9 7 L -1 7 L -7 12 L -6 7 L -7 7 Q -11 7 -11 3 Z", WHITE, 2.2)
    s += paw(1, -2, 0.62, BLU)
    return sprite(s, 30)

GLINT = {"kind": "glint", "sprite": "a_spark", "blend": "ADD", "at": "front"}
def A(part): return "dsc_" + part

SET = {
    "key": "discord", "name": "TapCat Discord Party", "zone": None, "lua": "TapCatDiscord", "file": "tapcat_discord", "gift": True,
    "about": "TapCat Discord Party set: Discord blurple with party pink, yellow and mint, only for winners of a TapCat Discord giveaway.",
    "preview_fur": "fur_snow",
    "pieces": [
        {"id": "set_discord_hat", "slot": "head", "kind": "head", "art": A("hat"), "name": "Paw Party Hat", "rarity": 4,
         "icon": "INV_Misc_Gift_02", "word": "party hat",
         "svg": hat(), "layers": {"mask": hat_mask(), "glow": hat_glow(), "cf": confetti_sprite()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("hat"), "mask"), "scale": 90, "vx": 34, "vy": -10, "color": [0.9, 0.92, 1.0], "blend": "ADD", "alpha": 0.5},
             {"kind": "pulse", "key": K(A("hat"), "glow"), "a": [0.15, 0.6], "speed": 2.0, "blend": "ADD"},
             {"kind": "particles", "sprite": "k_dsc_hat_cf", "n": 3, "box": box(hc(112, -66), hc(160, -38)), "vx": [-18, 18], "vy": [-34, -14],
              "life": [1.2, 1.8], "size": [10, 14], "spin": [-2.4, 2.4], "fade": [0.15, 0.7], "at": "front"},
             dict(GLINT, n=2, spots=[box(hc(100, -50), hc(170, 66))], size=[14, 22], gap=[0.6, 1.6], color=[0.85, 0.88, 1.0]),
         ]},
        {"id": "set_discord_vest", "slot": "chest", "kind": "chest", "art": A("vest"), "name": "Party Host's Vest", "rarity": 4,
         "icon": "INV_Chest_Cloth_07", "word": "vest",
         "svg": vest(), "layers": {"badge": vest_badge(), "glow": vest_glow()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("vest"), "badge"), "scale": 80, "vx": 36, "vy": 8, "color": [1.0, 0.95, 0.8], "blend": "ADD", "alpha": 0.6},
             {"kind": "pulse", "key": K(A("vest"), "glow"), "a": [0.15, 0.6], "speed": 1.8, "blend": "ADD"},
             dict(GLINT, n=2, spots=[box(bc(140, 136), bc(168, 164)), box(bc(116, 124), bc(140, 142))], size=[12, 18], gap=[0.6, 1.6], color=[1.0, 0.95, 0.7]),
         ]},
        {"id": "set_discord_cape", "slot": "back", "kind": "back", "art": A("cape"), "name": "Streamer Cape", "rarity": 4,
         "icon": "INV_Misc_Cape_17", "word": "cape",
         "svg": cape(), "layers": {"mask": cape_mask(), "glow": cape_glow()},
         "anim": [
             {"kind": "scroll", "sprite": "a_stars", "mask": K(A("cape"), "mask"), "scale": 110, "vx": 4, "vy": 14, "color": [0.92, 0.94, 1.0], "blend": "ADD", "alpha": 0.7},
             {"kind": "pulse", "key": K(A("cape"), "glow"), "a": [0.15, 0.7], "speed": 1.5, "blend": "ADD"},
         ]},
        {"id": "set_discord_popper", "slot": "main", "kind": "weapon", "art": A("popper"), "name": "Paw Party Popper", "rarity": 4,
         "icon": "INV_Misc_Bomb_04", "word": "party popper",
         "svg": popper(), "layers": {"fl1": pop(0), "fl2": pop(1), "fl3": pop(2), "mask": popper_mask(), "glow": popper_glow(), "cf": confetti_sprite()},
         "anim": [
             {"kind": "flip", "keys": [K(A("popper"), "fl%d" % i) for i in range(1, 4)], "fps": 4},
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("popper"), "mask"), "scale": 70, "vx": 20, "vy": -40, "color": [1.0, 0.96, 0.85], "blend": "ADD", "alpha": 0.5},
             {"kind": "pulse", "key": K(A("popper"), "glow"), "a": [0.1, 0.7], "speed": 2.4, "blend": "ADD"},
             {"kind": "particles", "sprite": "k_dsc_popper_cf", "n": 4, "box": box(rc(-22, -110), rc(22, -70)), "vx": [-24, 24], "vy": [-46, -20],
              "life": [1.0, 1.6], "size": [10, 15], "spin": [-2.4, 2.4], "fade": [0.15, 0.7], "at": "front"},
         ]},
        {"id": "set_discord_balloon", "slot": "off", "kind": "held", "art": A("balloon"), "name": "Kitty Balloon", "rarity": 4,
         "icon": "INV_Misc_Orb_03", "word": "balloon",
         "svg": balloon(), "layers": {"core": balloon_core(), "fl1": balloon_frame(0), "fl2": balloon_frame(1), "fl3": balloon_frame(2), "fl4": balloon_frame(3),
                                      "glow": balloon_glow()},
         "anim": [
             {"kind": "swap", "key": K(A("balloon"), "core")},
             {"kind": "flip", "keys": [K(A("balloon"), "fl%d" % i) for i in range(1, 5)], "fps": 3},
             {"kind": "pulse", "key": K(A("balloon"), "glow"), "a": [0.1, 0.5], "speed": 1.3, "blend": "ADD", "at": "behind"},
             dict(GLINT, n=1, spots=[box(bc(14, 52), bc(48, 86))], size=[12, 18], gap=[0.8, 2.0], color=[0.9, 0.92, 1.0]),
         ]},
        {"id": "set_discord_aura", "slot": "effect", "kind": "effect", "art": A("aura"), "name": "Discord Confetti", "rarity": 5,
         "icon": "Spell_Holy_HolyNova", "word": "confetti", "glow": (0.4, 0.45, 1.0),
         "fx": {"layer": "back", "anim": "pulse"},
         "layers": {"cf": confetti_sprite(), "bub": bubble_sprite()},
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [0.42, 0.48, 1.0], "a": [0.14, 0.36], "speed": 1.3, "blend": "ADD", "at": "behind"},
             {"kind": "particles", "sprite": "k_dsc_aura_cf", "n": 7, "box": [20, 10, 492, 120], "vx": [-12, 12], "vy": [36, 60], "life": [3.0, 4.2],
              "size": [14, 20], "sway": 14, "spin": [-2.4, 2.4], "at": "front"},
             {"kind": "particles", "sprite": "k_dsc_aura_bub", "n": 3, "box": [40, 200, 472, 440], "vx": [-8, 8], "vy": [-26, -12], "life": [2.6, 3.6],
              "size": [22, 28], "sway": 10, "at": "front"},
             {"kind": "particles", "sprite": "t_sparkle", "n": 4, "box": [60, 120, 452, 440], "vx": [-6, 6], "vy": [-16, -6], "life": [1.0, 1.6],
              "size": [10, 16], "color": [0.85, 0.88, 1.0], "at": "behind"},
             dict(GLINT, n=3, spots=[[30, 60, 482, 470]], size=[14, 22], gap=[0.4, 1.2], color=PINKC),
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
