"""Gilly, the Claim Trader (1.9.1, the mine redesign M3; UI_MineGilly.lua): her stall by the mine mouth and the purse bubble
over it, two cells of camp_build.tga after the town's pieces (UM.CAMP_ART).

  gilly   the town's market stall (tools/mine_town_art.py b_stall) with Gilly in front of its right half: the cartoon cat
          as the addon draws it (tools/catrender.py, Silver fur) in a flat cap drawn in the camp's sticker style. She stands
          on the bottom of the cell like every building, and her cap stays well inside the cell (nothing is cut off at the top).
  purse   a speech bubble with a coin purse in it: shown over her stall while your cat carries goods she buys

usage: python3 tools/make_mine_art.py --gilly
"""
from make_casino_art import P, L, C, E, R, INK, GOLD

CAP, CAP2, CAP_BAND = "#7a5a3a", "#5e4329", "#3f2c1b"
PURSE, PURSE2, STRING = "#b9783f", "#8f5628", "#e9c46a"

# the cells, in order after the town's pieces (keep in step with UM.CAMP_ART and make_mine_art.CAMP_ART)
#   (M4) digcart  the diggers' cart beside her stall, with a digger kitten in a miner's helmet
#        dighaul  the heap of goods in the cart, drawn over digcart (same place) while the cart holds any
GILLY_ART = ["gilly", "purse", "digcart", "dighaul"]
CART, CART2, IRON, IRON2, WHEEL = "#8a5a34", "#6b4226", "#7d8694", "#5b6470", "#4a4f58"
HELMET, HELMET2, LAMP = "#f2b632", "#c98a12", "#fff3b0"
DIG_PX, DIG_X, DIG_Y = 58, 66, 66   # the kitten: its frame's size and top-left in the cell

# Gilly in the cell: the cat frame's size and where its top-left goes (px of the 128 px cell). The sprite's head fills about
# the top 70% of its frame, so the cap sits at about 0.06 to 0.3 of the frame.
CAT_PX, CAT_X, CAT_Y = 64, 58, 59
STALL_PX = 104   # the stall, drawn smaller at the left so she has room beside it


def cap(cx, top, w):
    """a flat cap: a soft crown, a band and a short peak to her left (she faces the stall and the mouth)"""
    h = w * 0.42
    o = P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
        cx - w / 2, top + h, cx - w * 0.42, top - h * 0.15, cx + w * 0.05, top, cx + w * 0.52, top + h * 0.1, cx + w / 2, top + h),
        CAP, 3)
    o += L("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (cx - w * 0.1, top + h * 0.15, cx + w * 0.05, top + h * 0.45, cx - w * 0.02, top + h * 0.95),
           CAP2, 2)
    o += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (
        cx - w / 2, top + h - 2, cx + w / 2, top + h - 2, cx + w / 2, top + h + 3, cx - w / 2, top + h + 3), CAP_BAND, 2.4)
    o += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Z" % (
        cx - w / 2 + 2, top + h + 1, cx - w * 0.85, top + h + 2, cx - w * 0.78, top + h + 7, cx - w * 0.3, top + h + 4), CAP2, 2.4)
    return o


def b_purse():
    """a white speech bubble (its tail down and to the left, toward the stall) with a coin purse and a gold coin in it"""
    o = P("M 24 14 L 104 14 Q 118 14 118 28 L 118 78 Q 118 92 104 92 L 58 92 L 34 116 L 40 92 L 24 92 Q 10 92 10 78 L 10 28 "
          "Q 10 14 24 14 Z", "#fffaf0", 5)
    o += P("M 44 50 Q 40 84 64 84 Q 88 84 84 50 Q 64 42 44 50 Z", PURSE, 4.5)
    o += L("M 50 58 Q 64 64 78 58", PURSE2, 3.4)
    o += P("M 50 48 Q 56 36 64 40 Q 72 36 78 48 Q 64 54 50 48 Z", PURSE2, 4)
    o += L("M 52 47 Q 64 52 76 47", STRING, 3.2)
    o += C(88, 40, 10, GOLD, 4) + L("M 88 34 L 88 46", "#c98a12", 3)
    return o


def gilly_cell(render, cat_sprite, stall_svg, work):
    """the stall with Gilly in front of its right half -> a 128 px RGBA image"""
    from PIL import Image
    big = render({"stall": stall_svg, "cap": cap(64, 10, 40)}, 128, 128, work)
    cell = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    st = big["stall"].resize((STALL_PX, STALL_PX), Image.LANCZOS)
    cell.alpha_composite(st, (0, 128 - STALL_PX))
    # the cat: rendered large and scaled down (crisper edges); its canvas is the frame plus a margin each side
    spr, margin = cat_sprite(320, {"fur": "fur_silver"})
    s = CAT_PX / 320.0
    spr = spr.resize((int(spr.size[0] * s), int(spr.size[1] * s)), Image.LANCZOS)
    m = int(round(margin * s))
    cell.alpha_composite(spr, (CAT_X - m, CAT_Y - m))
    # the cap over her head: drawn at 128 with its crown at (64, 10), moved to the head's top
    capim = big["cap"]
    bb = capim.getbbox()
    capim = capim.crop(bb)
    cw = int(CAT_PX * 0.66)
    capim = capim.resize((cw, int(capim.size[1] * cw / capim.size[0])), Image.LANCZOS)
    cx = CAT_X + int(CAT_PX * 0.5) - cw // 2 - 2
    cy = CAT_Y + int(CAT_PX * 0.02)
    cell.alpha_composite(capim, (cx, cy))
    assert cell.getbbox()[1] >= 2, "Gilly's cap must stay inside the cell"
    return cell


def b_cart():
    """a mine cart on two wheels, iron-banded wood, at the left of the cell, standing on its bottom"""
    o = P("M 8 66 L 84 66 L 76 108 L 16 108 Z", CART, 5)
    o += L("M 12 80 L 80 80", CART2, 3.5) + L("M 14 94 L 78 94", CART2, 3.5)
    o += P("M 6 62 L 86 62 L 86 70 L 6 70 Z", IRON, 4)
    o += P("M 30 66 L 36 66 L 32 108 L 26 108 Z", IRON2, 3) + P("M 56 66 L 62 66 L 66 108 L 60 108 Z", IRON2, 3)
    o += C(28, 112, 11, WHEEL, 4.5) + C(28, 112, 3.5, IRON, 2.5)
    o += C(66, 112, 11, WHEEL, 4.5) + C(66, 112, 3.5, IRON, 2.5)
    return o


def b_haul():
    """the heap: grey stone, copper and iron ore, a coal lump and a gem, mounded over the cart's rim"""
    o = E(46, 62, 38, 14, "#9a948c", 4.5)
    o += C(24, 54, 10, "#b8b2a8", 4) + C(44, 48, 12, "#8f8a84", 4) + C(66, 54, 10, "#a8a29a", 4)
    o += C(34, 42, 8, "#e08a43", 3.5) + C(58, 40, 8, "#7a5548", 3.5) + C(50, 32, 6, "#2e2a2a", 3)
    o += P("M 70 40 L 78 32 L 86 40 L 78 50 Z", "#58d3e8", 3.5)
    o += E(36, 40, 2.5, 1.6, "#ffffff", 0, 0.8, -30) + E(75, 37, 2, 1.4, "#ffffff", 0, 0.9, -30)
    return o


def helmet(cx, top, w):
    """a miner's helmet with its lamp, seen from the front"""
    h = w * 0.5
    o = P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (cx - w / 2, top + h, cx, top - h * 0.55, cx + w / 2, top + h), HELMET, 3)
    o += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (cx - w / 2 - 3, top + h - 2, cx + w / 2 + 3, top + h - 2,
                                                         cx + w / 2 + 3, top + h + 3, cx - w / 2 - 3, top + h + 3), HELMET2, 2.6)
    o += C(cx, top + h * 0.45, w * 0.16, LAMP, 2.6)
    return o


def digcart_cell(render, cat_sprite, work):
    """the cart (left) and a ginger kitten in a miner's helmet beside it -> a 128 px RGBA image"""
    from PIL import Image
    big = render({"cart": b_cart(), "helmet": helmet(64, 40, 60)}, 128, 128, work)
    cell = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    cell.alpha_composite(big["cart"], (0, 0))
    spr, margin = cat_sprite(320, {"fur": "fur_ginger"})
    s = DIG_PX / 320.0
    spr = spr.resize((int(spr.size[0] * s), int(spr.size[1] * s)), Image.LANCZOS)
    m = int(round(margin * s))
    cell.alpha_composite(spr, (DIG_X - m, DIG_Y - m))
    hm = big["helmet"]
    hm = hm.crop(hm.getbbox())
    hw = int(DIG_PX * 0.7)
    hm = hm.resize((hw, int(hm.size[1] * hw / hm.size[0])), Image.LANCZOS)
    cell.alpha_composite(hm, (DIG_X + int(DIG_PX * 0.5) - hw // 2 - 2, DIG_Y - int(DIG_PX * 0.06)))
    bb = cell.getbbox()
    assert bb[1] >= 2 and bb[2] <= 127, "the diggers' cart keeps inside its cell: %r" % (bb,)
    return cell
