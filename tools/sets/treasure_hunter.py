"""Treasure Hunter (1.8.0, Deepdelve M6): the set a cat earns with Map Fragments from the Bloodsail Caches it
digs up in Deepdelve, and the Pirate King's parrot. The Pirate King's eyepatch (black silk, gold-stitched
skull, a gold strap), the Bloodsail bandolier (crimson leather, gold buckles, doubloons and a spyglass),
the smuggler's loot sack on the back (a bulging sack tied with rope, gold coins and a pearl necklace
spilling out), the golden shovel and a scruffy Bloodsail parrot on the shoulder. No zone, bosses or
recipes: Deepdelve gives the pieces (DeepdelveMaps.lua, 10 / 25 / 45 / 70 fragments and the Pirate
King's trail).
  python3 tools/sets/treasure_hunter.py            -> Art/v/k_thunt_*.tga, Art/thunt_*.tga, Sets/TreasureHunter.lua
  python3 tools/set_preview.py tools/sets/treasure_hunter.py <out>   -> animated preview
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: black silk, pirate gold, Bloodsail crimson, sack burlap, rope, wood, parrot feathers
SILK, SILK2 = "#26222c", "#3e3848"
GOLD, GOLD2, GOLDD = "#f2c14e", "#ffe48a", "#b8862a"
CRIM, CRIM2, CRIMD = "#b8283a", "#e0505e", "#7a1a26"
BURL, BURL2, BURLD = "#c9a46a", "#e2c28c", "#957240"
ROPE, ROPE2, ROPED = "#bf9056", "#ddb276", "#7e5a32"
WOOD, WOOD2, WOODD = "#a0683a", "#c58a52", "#6e4422"
STEEL, STEEL2 = "#cdd6e0", "#f2f6fa"
PEARL = "#f6f0fa"
RED, RED2, REDD = "#e2383c", "#ff7a64", "#a51e26"
GREENF, GREENF2 = "#2fae5a", "#6ee08a"
BLUEF, YELB = "#2f6fe0", "#ffd23a"
GOLDC = [1.0, 0.9, 0.5]


def A(part): return "thunt_" + part
def H(x, y): return 2 * (128 + 0.8 * (x - 128)), 2 * (32 + 0.8 * (y - 28))
def B(x, y): return 2 * x, 2 * (y + 16)
def box(c, w, h): return [round(c[0] - w), round(c[1] - h), round(c[0] + w), round(c[1] + h)]


def coin(x, y, r=6, ink=2.4):
    return CI(x, y, r, GOLD, ink) + CI(x, y, r * 0.62, GOLD2, 0) + LN("M %.1f %.1f L %.1f %.1f" % (x - r * 0.3, y - r * 0.25, x + r * 0.3, y - r * 0.25), GOLDD, 1.2)


def skull(x, y, s, fill=GOLD):
    """a tiny stitched skull (s: its half width)"""
    o = CI(x, y - s * 0.2, s, fill, 0) + RC(x - s * 0.55, y + s * 0.55, s * 1.1, s * 0.6, fill, s * 0.15, 0)
    o += CI(x - s * 0.4, y - s * 0.25, s * 0.28, SILK, 0) + CI(x + s * 0.4, y - s * 0.25, s * 0.28, SILK, 0)
    return o


# ---------------------------------------------------------------- the Pirate King's eyepatch (head space)
PATCH = "M 76 100 Q 98 94 120 100 Q 122 122 98 132 Q 74 122 76 100 Z"
def eyepatch():
    s = LN("M 40 92 Q 128 68 216 92", INK, 7) + LN("M 40 92 Q 128 68 216 92", GOLD, 4) + LN("M 44 91 Q 128 70 212 91", GOLD2, 1.3)
    s += P(PATCH, SILK, 4.5)
    s += P("M 82 103 Q 98 99 114 103 Q 115 119 98 126 Q 81 119 82 103 Z", SILK2, 0)
    s += LN("M 80 102 Q 98 97 116 102", GOLD, 2.2)
    s += skull(98, 112, 6)
    s += EL(88, 106, 5, 2.2, "#ffffff", 0, -15)
    return HEAD(s)


def eyepatch_gold():
    return HEAD(skull(98, 112, 6, "#ffffff") + LN("M 40 92 Q 128 68 216 92", "#ffffff", 4))


# ---------------------------------------------------------------- the Bloodsail bandolier (body space)
STRAP = "M 66 118 L 84 112 L 196 204 L 180 214 Z"
def bandolier():
    s = '<g clip-path="url(#bodyclip)">%s%s</g>' % (P(STRAP, CRIM, 4), LN("M 76 116 L 188 208", CRIM2, 2, .8))
    for k in range(5):                                         # doubloons in little loops
        x, y = 96 + k * 18, 132 + k * 15
        s += RC(x - 5, y - 7, 10, 14, CRIMD, 2, 2.4) + coin(x, y - 1, 5, 2)
    s += RC(118, 150, 18, 16, GOLD, 3, 3.2) + RC(123, 155, 8, 6, CRIMD, 1, 1.6)    # the buckle
    # a brass spyglass tucked in at the hip
    s += '<g transform="rotate(-38 176 192)">%s%s%s</g>' % (RC(152, 186, 48, 11, GOLD, 4, 3.2), RC(146, 184, 12, 15, GOLDD, 3, 3),
                                                            LN("M 160 189 L 196 189", GOLD2, 1.6))
    return s


def bandolier_gold():
    s = ""
    for k in range(5): s += CI(96 + k * 18, 131 + k * 15, 5, "#ffffff", 0)
    return s + RC(118, 150, 18, 16, "#ffffff", 3, 0)


# ---------------------------------------------------------------- the smuggler's loot sack (back)
SACK = "M 154 96 Q 214 84 226 140 Q 236 194 196 206 Q 160 212 150 178 Q 140 140 154 96 Z"
SACK_TF = "translate(18 -8)"
def sack():
    return '<g transform="%s">%s</g>' % (SACK_TF, sack_body())


def sack_body():
    s = P(SACK, BURL, 5)
    s += P("M 160 104 Q 206 96 216 138 Q 222 176 196 192 Q 178 160 160 104 Z", BURL2, 0, ' opacity=".7"')
    for x, y in ((170, 150), (196, 168), (204, 128), (180, 186)):             # patches and stitches
        s += LN("M %d %d L %d %d M %d %d L %d %d" % (x - 4, y - 4, x + 4, y + 4, x - 4, y + 4, x + 4, y - 4), BURLD, 1.6, .8)
    s += RC(186, 150, 22, 18, "#a8844f", 3, 2.4) + LN("M 189 154 L 204 154 M 189 160 L 204 160", BURLD, 1.4)
    # the tied neck, rope, gold spilling out at the top
    s += P("M 150 96 Q 164 76 158 64 Q 172 72 176 62 Q 182 76 196 70 Q 190 84 196 92 Q 172 102 150 96 Z", BURL, 4)
    s += LN("M 152 96 Q 174 104 196 92", INK, 8) + LN("M 152 96 Q 174 104 196 92", ROPE, 5)
    s += '<path d="M 152 96 Q 174 104 196 92" fill="none" stroke="%s" stroke-width="5" stroke-dasharray="1.6 4"/>' % ROPED
    for x, y in ((160, 66), (172, 58), (186, 64), (166, 76)): s += coin(x, y, 6)
    s += LN("M 176 70 Q 198 66 204 82", INK, 5) + LN("M 176 70 Q 198 66 204 82", PEARL, 3)   # a pearl necklace
    for k in range(5): s += CI(178 + k * 6.5, 68 + k * 3.2, 2.2, PEARL, 1.2)
    # the shoulder strap over the cat's shoulder
    s += LN("M 150 112 Q 110 108 86 132", INK, 10) + LN("M 150 112 Q 110 108 86 132", ROPE, 6)
    return s


def sack_gold():
    s = ""
    for x, y in ((160, 66), (172, 58), (186, 64), (166, 76)): s += CI(x, y, 6, "#ffffff", 0)
    return '<g transform="%s">%s</g>' % (SACK_TF, s)


# ---------------------------------------------------------------- the golden shovel (right paw)
BLADE = "M -26 -150 L -26 -182 Q -24 -196 0 -206 Q 24 -196 26 -182 L 26 -150 Q 12 -140 0 -140 Q -12 -140 -26 -150 Z"
def shovel():
    s = RC(-5.5, -146, 11, 176, WOOD, 4, 4) + LN("M -1.5 -140 L -1.5 24", WOOD2, 2.2)
    for y in (-100, -60): s += LN("M -4 %d L 4 %d" % (y, y + 3), WOODD, 1.5)
    s += P("M -14 22 L 14 22 Q 18 40 0 44 Q -18 40 -14 22 Z", GOLD, 3.6) + P("M -8 28 L 8 28 Q 9 36 0 38 Q -9 36 -8 28 Z", WOOD, 2.4)   # D grip
    s += RC(-8, -154, 16, 20, GOLDD, 3, 3.4)                     # the socket
    s += P(BLADE, GOLD, 4.5)
    s += P("M -18 -152 L -18 -182 Q -14 -192 0 -198 Q -6 -180 -8 -150 Z", GOLD2, 0, ' opacity=".9"')
    s += LN("M 0 -198 L 0 -148", GOLDD, 1.8, .8)
    s += P(BLADE, "none", 4.5)
    s += CI(0, -170, 3.5, CRIM, 1.8) + CI(-1, -171, 1, "#ffffff", 0)
    return RHAND(s)


def shovel_mask():
    return RHAND(P(BLADE, "#ffffff", 0))


# ---------------------------------------------------------------- the Bloodsail parrot (on the shoulder)
PX, PY = 206, 108
def parrot_wing(k):
    """the wing alone, flicking (4 frames)"""
    x, y = PX, PY
    w = (0, -5, -10, -5)[k]
    s = P("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (x - 10, y, x - 24, y + 10 + w, x - 16, y + 30 + w * 0.5, x - 6, y + 20, x - 10, y), GREENF, 3.5)
    s += LN("M %d %d Q %d %d %d %d" % (x - 14, y + 8, x - 18, y + 18 + w * 0.6, x - 13, y + 26 + w * 0.4), BLUEF, 3)
    s += LN("M %d %d Q %d %d %d %d" % (x - 11, y + 4, x - 16, y + 12 + w * 0.6, x - 10, y + 18), GREENF2, 1.6, .8)
    return s


def parrot():
    """the parrot without its wing (the wing is the flipbook)"""
    x, y = PX, PY
    s = P("M %d %d L %d %d L %d %d L %d %d Z" % (x - 4, y + 22, x - 12, y + 46, x + 2, y + 42, x + 6, y + 22), BLUEF, 3)   # tail
    s += P("M %d %d L %d %d L %d %d Z" % (x - 2, y + 26, x - 6, y + 44, x + 2, y + 30), YELB, 0)
    s += EL(x, y + 8, 13, 17, RED, 4)                                     # the body
    s += EL(x + 3, y + 12, 7, 10, RED2, 0, -10)
    s += CI(x + 2, y - 12, 11, RED, 4)                                    # the head
    s += P("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (x + 10, y - 16, x + 22, y - 12, x + 16, y - 2, x + 12, y - 6, x + 10, y - 16), "#f6e6c8", 3)  # beak
    s += LN("M %d %d Q %d %d %d %d" % (x + 11, y - 9, x + 16, y - 7, x + 15, y - 3), "#3a3a3a", 1.8)
    s += CI(x + 5, y - 14, 4.5, "#ffffff", 2) + CI(x + 6, y - 14, 2.2, INK, 0) + CI(x + 6.8, y - 15, 0.8, "#ffffff", 0)
    s += P("M %d %d L %d %d L %d %d Z" % (x - 2, y - 22, x - 6, y - 32, x + 4, y - 23), RED, 2.4)   # a tuft
    s += P("M %d %d L %d %d L %d %d Z" % (x + 2, y - 23, x + 2, y - 33, x + 8, y - 22), YELB, 2.2)
    s += LN("M %d %d L %d %d M %d %d L %d %d" % (x - 4, y + 24, x - 6, y + 30, x + 4, y + 24, x + 4, y + 30), "#7a6a5a", 2.6)   # feet
    return s


PARROT_TF = "translate(%d %d) scale(1.3) translate(%d %d)" % (PX, PY, -PX, -PY)
def wing_frames():
    return {"fl%d" % (k + 1): ('<g transform="%s">%s</g>' % (PARROT_TF, parrot_wing(k)), True) for k in range(4)}


SET = {
    "key": "thunt", "name": "Treasure Hunter", "zone": None, "lua": "TreasureHunter", "file": "treasure_hunter",
    "deepdelve": "maps",
    "about": "Treasure Hunter: the Deepdelve treasure maps' set (the Pirate King's eyepatch, a Bloodsail bandolier, a smuggler's loot sack, a golden shovel and the Bloodsail parrot), earned with Map Fragments and the Pirate King's trail.",
    "preview_fur": "fur_ginger",
    "pieces": [
        {"id": "set_thunt_eyepatch", "slot": "acc", "kind": "acc", "art": A("eyepatch"), "name": "Pirate King's Eyepatch", "rarity": 3,
         "icon": "INV_Misc_Bandana_01", "word": "eyepatch",
         "svg": eyepatch(), "layers": {"gold": eyepatch_gold()},
         "anim": [
             {"kind": "pulse", "key": K(A("eyepatch"), "gold"), "a": [0.0, 0.35], "speed": 2.2, "blend": "ADD"},
             {"kind": "glint", "sprite": "t_sparkle", "n": 1, "spots": [box(H(98, 112), 18, 14)], "life": 0.8, "size": [12, 18], "gap": [1.2, 2.6],
              "color": GOLDC, "at": "front"},
         ]},
        {"id": "set_thunt_bandolier", "slot": "acc", "kind": "acc", "art": A("bandolier"), "name": "Bloodsail Bandolier", "rarity": 3,
         "icon": "INV_Ammo_Bullet_01", "word": "bandolier",
         "svg": bandolier(), "layers": {"gold": bandolier_gold()},
         "anim": [
             {"kind": "pulse", "key": K(A("bandolier"), "gold"), "a": [0.0, 0.5], "speed": 1.8, "blend": "ADD"},
             {"kind": "glint", "sprite": "t_sparkle", "n": 2, "spots": [box(B(128, 160), 40, 30)], "life": 0.8, "size": [10, 16], "gap": [0.8, 2.0],
              "color": GOLDC, "at": "front"},
         ]},
        {"id": "set_thunt_sack", "slot": "back", "kind": "back", "art": A("sack"), "name": "Smuggler's Loot Sack", "rarity": 4,
         "icon": "INV_Misc_Bag_10", "word": "loot sack",
         "svg": sack(), "layers": {"gold": sack_gold()},
         "anim": [
             {"kind": "pulse", "key": K(A("sack"), "gold"), "a": [0.0, 0.35], "speed": 2.0, "blend": "ADD"},
             {"kind": "glint", "sprite": "t_sparkle", "n": 2, "spots": [box(B(192, 58), 24, 14)], "life": 0.8, "size": [12, 20], "gap": [0.6, 1.6],
              "color": GOLDC, "at": "front"},
             {"kind": "particles", "sprite": "t_coin", "n": 2, "box": box(B(194, 52), 18, 6), "vx": [-10, 10], "vy": [-40, -24], "life": [0.8, 1.2],
              "size": [12, 16], "alpha": 0.95, "at": "front"},
         ]},
        {"id": "set_thunt_shovel", "slot": "main", "kind": "weapon", "art": A("shovel"), "name": "Golden Shovel", "rarity": 4,
         "icon": "INV_Misc_Shovel_01", "word": "shovel",
         "svg": shovel(), "layers": {"mask": shovel_mask()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("shovel"), "mask"), "scale": 110, "vx": 0, "vy": -60, "color": [1.0, 0.95, 0.7],
              "blend": "ADD", "alpha": 0.8},
             {"kind": "glint", "sprite": "t_sparkle", "n": 1, "spots": "pieceSides", "life": 0.8, "size": [12, 20], "gap": [0.8, 2.0],
              "color": GOLDC, "at": "front"},
         ]},
        {"id": "set_thunt_parrot", "slot": "acc", "kind": "acc", "art": A("parrot"), "name": "Bloodsail Parrot", "rarity": 5,
         "icon": "INV_Feather_04", "word": "parrot",
         "svg": '<g transform="%s">%s</g>' % (PARROT_TF, parrot()), "layers": wing_frames(),
         "anim": [
             {"kind": "flip", "keys": [K(A("parrot"), "fl%d" % k) for k in range(1, 5)], "fps": 5},
             {"kind": "glint", "sprite": "t_sparkle", "n": 1, "spots": [box(B(PX, PY), 20, 24)], "life": 0.8, "size": [10, 16], "gap": [1.6, 3.2],
              "color": [1.0, 0.95, 0.8], "at": "front"},
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
