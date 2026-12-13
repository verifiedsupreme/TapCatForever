"""The camp growing into a town, and the Cart Stops (1.9.0, the endless mine, build steps 8 and 10; UI_MineTown.lua),
drawn in the camp's flat sticker style (thick ink outlines, flat fills, a soft shadow) with make_casino_art.py's SVG
helpers and rendered by tools/render_svg.js, like the rest of the camp (tools/make_mine_art.py).

  camp_build.tga  the town's pieces, each standing on the bottom of a 128 px cell after the Curio Cabinet
                  (UM.CAMP_ART): the well and the second cabin (Hamlet), the market stall and the chapel (Claim Town),
                  the lift tower over the mine mouth and the saloon (Boomtown), the stone halls and the banner (Deep City)
  props.tga       three cells: the cart track (the old Deepdelve rail, tag pre-removal-180, as it is), a Cart Stop (the
                  old Deepdelve ore cart on its rail with a new stop sign beside it) and the cobbled street of Claim Town

The lamp-lit street is the camp's own Lamp Post (decor.tga) with the screen's glow, and the big forge glow is glow.tga:
neither needs a new file.

usage: python3 tools/make_mine_art.py --town
"""
from make_casino_art import P, L, C, E, R, star, INK, GOLD

WOOD, WOOD2, WOOD3 = "#b97a45", "#d39558", "#8a5634"
STONE, STONE2, SLATE = "#a7a9b0", "#82858e", "#5f6f86"
GLOW, GLOW2 = "#ffb43a", "#fff0a0"
IRON = "#7d8592"
PLASTER, ROOF_G, ROOF_G2 = "#f1e6cf", "#5e9a54", "#47803f"
BANNER, BANNER2 = "#b8343c", "#8e2630"

# the pieces in camp_build.tga, in order after the cabinet (keep in step with UM.CAMP_ART and make_mine_art.CAMP_ART)
TOWN_ART = ["well", "cabin2", "stall", "chapel", "lift", "saloon", "halls", "banner"]
# the props.tga cells (keep in step with UM.PROPS and make_mine_art.PROPS)
TOWN_PROPS = ["rail", "cartstop", "street"]


def shadow(cx, w):
    return E(cx, 123, w, 4.5, "#000000", 0, .25)


def window(x, y, w, h):
    o = R(x, y, w, h, 2.5, GLOW2, 3)
    o += L("M %s %s L %s %s M %s %s L %s %s" % (x + w / 2, y, x + w / 2, y + h, x, y + h / 2, x + w, y + h / 2), "#6a4426", 2.4)
    return o


def b_well():
    """Hamlet: a round stone well with a little shingled roof, a crank and a bucket on the rim"""
    o = shadow(64, 44)
    o += L("M 34 92 L 34 34 M 94 92 L 94 34", WOOD3, 7) + L("M 34 92 L 34 34 M 94 92 L 94 34", WOOD, 4)
    o += P("M 20 40 L 64 12 L 108 40 Z", "#9a5b32", 3.4)
    o += L("M 32 34 L 64 18 L 96 34", "#b8733f", 2.6, .85)
    o += L("M 40 54 L 88 54", INK, 3) + C(64, 54, 5, IRON, 2.4) + L("M 88 54 L 98 62", INK, 3)
    o += L("M 64 59 L 64 78", "#6a4426", 2)
    o += P("M 56 78 L 72 78 L 70 90 L 58 90 Z", WOOD2, 2.4)
    o += E(64, 94, 40, 9, "#3a5a78", 3)
    o += P("M 24 94 L 24 116 Q 64 128 104 116 L 104 94 Q 64 106 24 94 Z", STONE, 3.6)
    for x, y in ((34, 106), (52, 112), (72, 112), (90, 106)):
        o += R(x - 7, y - 5, 14, 9, 2, STONE2, 1.6, .9)
    return o


def b_cabin2():
    """Hamlet: a second cabin, a white cottage with a timber frame, a green roof and a flower box (not the Timber Cabin)"""
    o = shadow(64, 54)
    o += R(26, 18, 12, 30, 2, "#8b8f98", 3) + C(32, 12, 5, "#e9e6ea", 0, .7)
    o += R(18, 60, 92, 61, 3, PLASTER, 3.6)
    o += L("M 18 74 L 110 74 M 40 60 L 40 121 M 88 60 L 88 121 M 18 60 L 40 74 M 110 60 L 88 74", WOOD3, 3)
    o += P("M 8 64 L 64 24 L 120 64 Z", ROOF_G, 3.6)
    o += L("M 22 56 L 64 32 L 106 56", ROOF_G2, 3, .9)
    o += window(56, 38, 16, 14)
    o += R(52, 88, 22, 33, 3, "#4f7aa8", 3) + C(68, 105, 1.8, GOLD, 0)
    o += window(22, 84, 20, 16) + window(90, 84, 16, 16)
    o += R(20, 101, 24, 7, 2, WOOD, 2.4)
    for x, col in ((25, "#e8505b"), (32, GOLD), (39, "#ff9fb2")):
        o += C(x, 99, 3.4, col, 1.6)
    return o


def b_stall():
    """Claim Town: a market stall with a striped awning, crates of ore and a tray of gems on the counter"""
    o = shadow(64, 54)
    o += R(18, 46, 7, 75, 2, WOOD, 2.6) + R(103, 46, 7, 75, 2, WOOD, 2.6)
    o += R(12, 80, 104, 14, 3, WOOD2, 3.4)
    o += R(18, 94, 92, 27, 3, WOOD, 3.4) + L("M 48 96 L 48 119 M 80 96 L 80 119", WOOD3, 2.4)
    # the awning: red and cream stripes with a scalloped edge
    stripes = ""
    for i in range(7):
        t0, t1 = 14 + i * 100 / 7, 14 + (i + 1) * 100 / 7
        b0, b1 = 10 + i * 108 / 7, 10 + (i + 1) * 108 / 7
        stripes += P("M %.1f 30 L %.1f 30 L %.1f 52 L %.1f 52 Z" % (t0, t1, b1, b0), "#e8505b" if i % 2 == 0 else "#fff1d6", 0)
    o += P("M 14 30 L 114 30 L 118 52 L 10 52 Z", "#fff1d6", 3.4) + stripes
    o += P("M 14 30 L 114 30 L 118 52 L 10 52 Z", "none", 3.4)
    sc = "M 10 52"
    for i in range(6):
        x0 = 10 + i * 18
        sc += " Q %.1f 62 %.1f 52" % (x0 + 9, x0 + 18)
    o += P(sc + " Z", "#e8505b", 3)
    # goods on the counter: an ore crate, a gem tray, bars
    o += R(20, 66, 26, 15, 2, WOOD3, 2.4) + C(27, 64, 4.5, "#c9824f", 2) + C(36, 63, 4.5, "#a9b1bd", 2) + C(42, 66, 3.6, "#d9b84a", 1.8)
    o += R(54, 72, 26, 9, 2, "#6a3a52", 2.4) + C(60, 72, 3, "#4cc3c9", 1.4) + C(67, 71, 3, "#e8505b", 1.4) + C(74, 72, 3, "#8e6bd8", 1.4)
    o += P("M 86 80 L 90 70 L 106 70 L 110 80 Z", "#c8ccd4", 2.4) + P("M 90 70 L 93 62 L 104 62 L 106 70 Z", GOLD, 2.2)
    return o


def b_chapel():
    """Claim Town: a small stone chapel, a bell tower with a pointed roof, a round lit window and an arched door"""
    o = shadow(64, 52)
    o += R(18, 64, 92, 57, 3, STONE, 3.6)
    for y in (76, 90, 104):
        o += L("M 20 %d L 108 %d" % (y, y), STONE2, 1.6, .7)
    o += P("M 10 68 L 46 40 L 82 68 Z", SLATE, 3.4)
    o += R(74, 30, 28, 91, 3, "#b8bac0", 3.6)
    o += P("M 70 34 L 88 2 L 106 34 Z", SLATE, 3.4)
    o += P("M 80 44 L 80 58 Q 88 50 96 58 L 96 44 Q 88 38 80 44 Z", "#3a2a22", 2.4)
    o += P("M 84 50 Q 88 44 92 50 L 92 56 L 84 56 Z", GOLD, 2)
    o += C(42, 58, 7, GLOW2, 2.6) + L("M 42 51 L 42 65 M 35 58 L 49 58", "#6a4426", 1.8)
    o += P("M 34 121 L 34 98 Q 44 84 54 98 L 54 121 Z", "#6a4426", 3) + C(50, 108, 1.8, GOLD, 0)
    o += P("M 82 121 L 82 80 Q 88 72 94 80 L 94 121 Z", "#6a4426", 2.6)
    o += L("M 88 2 L 88 -2", INK, 2)
    return o


def b_lift():
    """Boomtown: the lift tower over the mine mouth, a tall timber headframe with a big wheel, its cable running down"""
    o = ""
    # the legs and braces (the mouth stays open between them)
    o += L("M 14 124 L 46 22 M 114 124 L 82 22", WOOD3, 9) + L("M 14 124 L 46 22 M 114 124 L 82 22", WOOD, 5.4)
    for y, k in ((96, 1), (66, 1), (40, 1)):
        x0 = 14 + (124 - y) * 32 / 102
        x1 = 114 - (124 - y) * 32 / 102
        o += L("M %.1f %d L %.1f %d" % (x0, y, x1, y), WOOD3, 6) + L("M %.1f %d L %.1f %d" % (x0, y, x1, y), WOOD2, 3)
    o += L("M 24 96 L 104 66 M 104 96 L 24 66", WOOD3, 3.4, .9)
    o += R(38, 16, 52, 10, 3, WOOD, 3.4)
    # the wheel
    o += C(64, 14, 13, "#5a5f6a", 3.4) + C(64, 14, 8.5, "none", 2.4) + C(64, 14, 3, GOLD, 1.8)
    o += L("M 64 3 L 64 25 M 53 14 L 75 14 M 56 6 L 72 22 M 72 6 L 56 22", "#a9b1bd", 1.6, .9)
    # the cable and a little cage hanging over the mouth
    o += L("M 77 14 L 77 70", "#2a2a30", 2)
    o += R(68, 70, 18, 16, 2, "#7d8592", 2.6) + L("M 72 70 L 72 86 M 77 70 L 77 86 M 82 70 L 82 86", "#3a3e46", 1.4)
    # a lamp on the crossbeam
    o += L("M 30 66 L 30 58", INK, 2) + R(26, 50, 9, 9, 2, GLOW2, 2) + C(30.5, 54.5, 2.4, GLOW, 0)
    return o


def b_saloon():
    """Boomtown: a saloon with a tall false front, a sign with a frothy mug, a porch and swinging doors"""
    o = shadow(64, 56)
    o += P("M 14 121 L 14 30 L 34 30 L 40 22 L 88 22 L 94 30 L 114 30 L 114 121 Z", "#c98a52", 3.6)
    for x in range(22, 112, 10):
        o += L("M %d 34 L %d 70" % (x, x), "#a8683a", 1.6, .7)
    o += R(30, 30, 68, 20, 3, "#7c4a26", 3)
    o += R(56, 33, 14, 14, 2, GOLD, 2) + P("M 58 33 Q 63 28 68 33", "#ffffff", 1.8) + L("M 70 37 Q 75 40 70 45", INK, 2)
    o += L("M 36 40 L 50 40 M 76 40 L 92 40", "#e8c08a", 2.4)
    o += window(22, 56, 18, 14) + window(88, 56, 18, 14)
    o += P("M 6 80 L 122 80 L 116 70 L 12 70 Z", "#8a5634", 3)
    o += R(14, 80, 5, 41, 1.5, WOOD3, 2) + R(109, 80, 5, 41, 1.5, WOOD3, 2)
    o += R(48, 86, 32, 35, 2, "#3a2a22", 2.6)
    o += P("M 50 92 L 63 92 L 63 112 L 50 112 Z", WOOD2, 2.2) + P("M 65 92 L 78 92 L 78 112 L 65 112 Z", WOOD2, 2.2)
    o += window(24, 92, 16, 14) + window(88, 92, 16, 14)
    o += R(6, 116, 116, 6, 2, WOOD, 2.4)
    return o


def b_halls():
    """Deep City: stone halls in the dwarven style, columns, a pediment with a gold pick, a great glowing door and steps"""
    o = shadow(64, 62)
    o += R(10, 50, 108, 66, 3, "#9a9ca6", 3.6)
    for y in (62, 76, 90, 104):
        o += L("M 12 %d L 116 %d" % (y, y), "#7c7f8a", 1.6, .6)
    o += P("M 4 52 L 64 14 L 124 52 Z", "#6c6f7a", 3.6)
    o += P("M 22 46 L 64 22 L 106 46 Z", "#8a8d98", 2.4)
    # the gold pick on the pediment
    o += L("M 54 42 L 74 26", WOOD3, 3.4) + P("M 64 22 Q 76 24 84 34 Q 74 30 66 30 Z", GOLD, 2.2)
    for x in (16, 34, 88, 106):
        o += R(x - 5, 52, 10, 64, 2, "#c8cad2", 2.8) + R(x - 7, 50, 14, 5, 1.5, "#d8dae0", 2) + R(x - 7, 112, 14, 5, 1.5, "#d8dae0", 2)
    o += P("M 46 116 L 46 78 Q 64 60 82 78 L 82 116 Z", "#3a2418", 3.2)
    o += P("M 51 116 L 51 80 Q 64 67 77 80 L 77 116 Z", GLOW, 0, .9)
    o += P("M 57 116 L 57 86 Q 64 78 71 86 L 71 116 Z", GLOW2, 0, .9)
    o += R(40, 116, 48, 6, 2, "#b8bac2", 2.4) + R(34, 120, 60, 4, 2, "#a7a9b0", 2)
    return o


def b_banner():
    """Deep City: a tall banner pole, the claim's banner of deep red with a gold cat's paw, a gold finial"""
    o = E(64, 122, 14, 3, "#000000", 0, .22)
    o += R(60, 10, 8, 112, 2, WOOD3, 2.6)
    o += C(64, 8, 6, GOLD, 2.4)
    o += L("M 42 22 L 86 22", WOOD3, 4)
    o += P("M 44 22 L 84 22 L 84 92 L 64 80 L 44 92 Z", BANNER, 3.4)
    o += L("M 50 26 L 50 84", BANNER2, 2.4, .8) + L("M 78 26 L 78 84", BANNER2, 2.4, .8)
    # a gold cat's paw, the claim's mark
    o += E(64, 62, 10, 8.5, GOLD, 2.2)
    for x, y in ((51, 47), (59.5, 41.5), (68.5, 41.5), (77, 47)):
        o += E(x, y, 4.4, 5.2, GOLD, 2)
    return o


TOWN_FN = {"well": b_well, "cabin2": b_cabin2, "stall": b_stall, "chapel": b_chapel, "lift": b_lift,
           "saloon": b_saloon, "halls": b_halls, "banner": b_banner}


def p_stopsign():
    """(64 px) the Cart Stop's sign: a post with a round plate and a gold star, at the cell's left; the old ore cart is
    pasted beside it (tools/make_mine_art.py)"""
    W = 2.4
    o = R(9, 22, 4, 38, 1.5, WOOD3, W * .8)
    o += C(11, 18, 9, "#3c7fc0", W) + C(11, 18, 6, "#ffffff", 0, .25)
    o += P(star(5, 5.6, 2.4, 11, 18.5, -90), GOLD, 1.2)
    return o


def p_street():
    """(64 px) Claim Town's cobbled street: a strip of rounded cobbles along the bottom of the cell (tiled cell by cell)"""
    o = R(-4, 52, 72, 12, 3, "#8a7f72", 0)
    for i, x in enumerate(range(-2, 66, 9)):
        y = 56 if i % 2 == 0 else 59
        o += R(x, y - 3, 8, 6, 2.6, "#b5aa9a" if i % 3 else "#a89c8c", 1.4)
    o += L("M -4 52 L 68 52", "#6e655a", 2)
    return o
