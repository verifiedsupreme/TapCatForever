"""The ladders a cat hangs in the mine (1.9.1, the mine redesign M7; MineClimb.lua, UI_Mine.lua): Art/mine/ladders.tga, 256 x 64,
four cells of 64 px in a row, each a ladder that fills its cell top to bottom and stacks without a seam (rungs every 16 px,
at 8, 24, 40 and 56, as the old props.tga ladder had them):

  0  rope      the Rope Ladder (Tailoring, from Linen Cloth): two twisted ropes, wooden slats tied on with a knot each side
  1  rawhide   the Rawhide Ladder (Leatherworking, from Light Leather): two dark knobby poles, pale stick rungs lashed with tan hide
  2  copper    the Copper-Rung Ladder (Blacksmithing, from Copper Ore): two dark timber rails, round copper rungs riveted on
  3  (empty)

Drawn with PIL at 4 x and scaled down, in the mine's flat sticker style (an ink outline, a flat fill, a light edge). The cells
are drawn on a taller canvas and cut from its middle, so the rails run off the top and bottom edges and a column of them stacks.

usage: python3 tools/make_mine_art.py --ladders
"""
from PIL import Image, ImageDraw

S = 4          # drawn at 4 x
CELL = 64
PAD = 16       # the canvas runs this far past the cell, top and bottom (a whole rung period)
INK = (38, 24, 14, 255)
RUNGS = (8, 24, 40, 56)


def hexc(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def canvas():
    im = Image.new("RGBA", (CELL * S, (CELL + 2 * PAD) * S), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def Y(y):
    """a cell y (0..64) on the canvas, in drawn pixels"""
    return (y + PAD) * S


def rung_rows():
    ys = sorted(set(y for y in range(-PAD, CELL + PAD + 1) if (y - 8) % 16 == 0))
    return ys


def box(d, x0, y0, x1, y1, fill, ink=4, r=0):
    """a rectangle in cell coordinates with an ink outline ink drawn px wide"""
    if r:
        d.rounded_rectangle((x0 * S - ink, Y(y0) - ink, x1 * S + ink, Y(y1) + ink), radius=r * S + ink, fill=INK)
        d.rounded_rectangle((x0 * S, Y(y0), x1 * S, Y(y1)), radius=r * S, fill=fill)
    else:
        d.rectangle((x0 * S - ink, Y(y0) - ink, x1 * S + ink, Y(y1) + ink), fill=INK)
        d.rectangle((x0 * S, Y(y0), x1 * S, Y(y1)), fill=fill)


def finish(im):
    """the cell from the canvas's middle, scaled down"""
    cut = im.crop((0, PAD * S, CELL * S, (CELL + PAD) * S))
    return cut.resize((CELL, CELL), Image.LANCZOS)


# ---------------------------------------------------------------- the Rope Ladder
ROPE, ROPE2, ROPE3 = hexc("#dcc08a"), hexc("#b08a52"), hexc("#f3e2b8")
SLAT, SLAT2, SLAT3 = hexc("#9a6a3e"), hexc("#74492a"), hexc("#c08a55")


def rope_side(d, cx):
    """a twisted rope down the canvas at x cx: a light core, a twist mark every 4 px, an ink edge"""
    w = 2.6
    d.rectangle(((cx - w) * S - 4, 0, (cx + w) * S + 4, (CELL + 2 * PAD) * S), fill=INK)
    d.rectangle(((cx - w) * S, 0, (cx + w) * S, (CELL + 2 * PAD) * S), fill=ROPE)
    for y in range(-PAD, CELL + PAD, 4):
        # a diagonal twist: dark from the left edge down to the right
        d.line(((cx - w) * S, Y(y), (cx + w) * S, Y(y + 2.6)), fill=ROPE2, width=5)
        d.line(((cx - w) * S + 2, Y(y) - 4, (cx + w) * S - 2, Y(y + 2.6) - 4), fill=ROPE3, width=2)


def rope_ladder():
    im, d = canvas()
    xl, xr = 13, 51
    # the slats first, so the ropes and knots go over their ends
    for y in rung_rows():
        box(d, xl - 4, y - 2.2, xr + 4, y + 2.2, SLAT, r=1)
        d.rectangle(((xl - 3) * S, Y(y - 2.2), (xr + 3) * S, Y(y - 1.2)), fill=SLAT3)
        d.rectangle(((xl - 3) * S, Y(y + 1.2), (xr + 3) * S, Y(y + 2.2)), fill=SLAT2)
        # the grain
        d.line(((xl + 8) * S, Y(y + 0.2), (xl + 18) * S, Y(y + 0.2)), fill=SLAT2, width=3)
        d.line(((xr - 14) * S, Y(y - 0.4), (xr - 6) * S, Y(y - 0.4)), fill=SLAT2, width=3)
    rope_side(d, xl)
    rope_side(d, xr)
    # a knot where each slat is tied on: a round lump over the rope
    for y in rung_rows():
        for cx in (xl, xr):
            d.ellipse(((cx - 4) * S - 4, Y(y - 3.4) - 4, (cx + 4) * S + 4, Y(y + 3.4) + 4), fill=INK)
            d.ellipse(((cx - 4) * S, Y(y - 3.4), (cx + 4) * S, Y(y + 3.4)), fill=ROPE)
            d.line(((cx - 3) * S, Y(y - 1.6), (cx + 3) * S, Y(y + 1.6)), fill=ROPE2, width=5)
            d.line(((cx - 3) * S, Y(y + 1.6), (cx + 3) * S, Y(y - 1.6)), fill=ROPE2, width=4)
            d.ellipse(((cx - 2.6) * S, Y(y - 2.8), (cx - 0.6) * S, Y(y - 1.4)), fill=ROPE3)
    return finish(im)


# ---------------------------------------------------------------- the Rawhide Ladder
# (M7 review) dark poles, pale stick rungs and tan hide: the Rope Ladder is the other way round (pale ropes, dark slats), so the
# two read apart at play size
POLE, POLE2, POLE3 = hexc("#5c3820"), hexc("#3f2615"), hexc("#7e5230")
STICK, STICK2, STICK3 = hexc("#cfa86e"), hexc("#9c7546"), hexc("#ecd09a")
HIDE, HIDE2 = hexc("#b9824a"), hexc("#7f532c")


def pole(d, cx):
    """a knobby branch pole: a little wider and narrower down its length, a knot every 32 px"""
    for y in range(-PAD, CELL + PAD, 2):
        w = 3.3 + 0.5 * (1 if ((y + 4) // 8) % 2 == 0 else 0)
        d.rectangle(((cx - w) * S - 4, Y(y), (cx + w) * S + 4, Y(y + 2)), fill=INK)
    for y in range(-PAD, CELL + PAD, 2):
        w = 3.3 + 0.5 * (1 if ((y + 4) // 8) % 2 == 0 else 0)
        d.rectangle(((cx - w) * S, Y(y), (cx + w) * S, Y(y + 2)), fill=POLE)
        d.rectangle(((cx - w) * S, Y(y), (cx - w + 1.3) * S, Y(y + 2)), fill=POLE3)
        d.rectangle(((cx + w - 1.3) * S, Y(y), (cx + w) * S, Y(y + 2)), fill=POLE2)
    for y in range(-PAD, CELL + PAD + 1, 32):
        # a knot in the bark, between the rungs
        d.ellipse(((cx - 1.6) * S, Y(y - 2.5), (cx + 1.6) * S, Y(y + 2.5)), fill=POLE2)
        d.ellipse(((cx - 0.8) * S, Y(y - 1.2), (cx + 0.8) * S, Y(y + 1.2)), fill=INK)


def rawhide_ladder():
    im, d = canvas()
    xl, xr = 13, 51
    for y in rung_rows():
        # a stick rung, a touch crooked
        d.line(((xl - 3) * S, Y(y + 0.5), (xr + 3) * S, Y(y - 0.5)), fill=INK, width=int(6.2 * S))
        d.line(((xl - 3) * S, Y(y + 0.5), (xr + 3) * S, Y(y - 0.5)), fill=STICK, width=int(4.2 * S))
        d.line(((xl - 2) * S, Y(y - 0.6), (xr + 2) * S, Y(y - 1.4)), fill=STICK3, width=4)
        d.line(((xl - 2) * S, Y(y + 1.4), (xr + 2) * S, Y(y + 0.6)), fill=STICK2, width=4)
    pole(d, xl)
    pole(d, xr)
    # the lashing: pale hide wrapped crosswise where each rung meets a pole
    for y in rung_rows():
        for cx in (xl, xr):
            yy = y + (0.5 if cx == xl else -0.5)
            for a, b in (((-4.6, -3.2), (4.6, 3.2)), ((-4.6, 3.2), (4.6, -3.2))):
                d.line(((cx + a[0]) * S, Y(yy + a[1]), (cx + b[0]) * S, Y(yy + b[1])), fill=INK, width=int(2.9 * S))
            for a, b in (((-4.6, -3.2), (4.6, 3.2)), ((-4.6, 3.2), (4.6, -3.2))):
                d.line(((cx + a[0]) * S, Y(yy + a[1]), (cx + b[0]) * S, Y(yy + b[1])), fill=HIDE, width=int(1.5 * S))
            d.line(((cx - 3) * S, Y(yy + 2.6), (cx + 3) * S, Y(yy + 2.6)), fill=HIDE2, width=3)
    return finish(im)


# ---------------------------------------------------------------- the Copper-Rung Ladder
RAIL, RAIL2, RAIL3 = hexc("#5e3d24"), hexc("#43291a"), hexc("#80573a")
CU, CU2, CU3 = hexc("#d9823f"), hexc("#9e5222"), hexc("#ffc28a")
RIVET, RIVET2 = hexc("#f1d27a"), hexc("#a8873a")


def rail(d, cx):
    w = 3.4
    d.rectangle(((cx - w) * S - 4, 0, (cx + w) * S + 4, (CELL + 2 * PAD) * S), fill=INK)
    d.rectangle(((cx - w) * S, 0, (cx + w) * S, (CELL + 2 * PAD) * S), fill=RAIL)
    d.rectangle(((cx - w) * S, 0, (cx - w + 1.2) * S, (CELL + 2 * PAD) * S), fill=RAIL3)
    d.rectangle(((cx + w - 1.2) * S, 0, (cx + w) * S, (CELL + 2 * PAD) * S), fill=RAIL2)
    # the grain, every 16 px between the rungs
    for y in range(-PAD, CELL + PAD + 1, 16):
        d.line(((cx - 0.6) * S, Y(y - 4.5), (cx - 0.6) * S, Y(y + 1)), fill=RAIL2, width=3)


def copper_ladder():
    im, d = canvas()
    xl, xr = 13, 51
    for y in rung_rows():
        # a round copper bar: dark under, bright over, a shine stripe
        box(d, xl, y - 2.4, xr, y + 2.4, CU, r=2)
        d.rectangle((xl * S, Y(y + 0.9), xr * S, Y(y + 2.4)), fill=CU2)
        d.rectangle(((xl + 1) * S, Y(y - 1.6), (xr - 1) * S, Y(y - 0.7)), fill=CU3)
    rail(d, xl)
    rail(d, xr)
    # a rivet where each rung goes through a rail
    for y in rung_rows():
        for cx in (xl, xr):
            d.ellipse(((cx - 2.4) * S - 3, Y(y - 2.4) - 3, (cx + 2.4) * S + 3, Y(y + 2.4) + 3), fill=INK)
            d.ellipse(((cx - 2.4) * S, Y(y - 2.4), (cx + 2.4) * S, Y(y + 2.4)), fill=RIVET2)
            d.ellipse(((cx - 1.9) * S, Y(y - 2.0), (cx + 1.2) * S, Y(y + 1.2)), fill=RIVET)
    return finish(im)


ORDER = ["rope", "rawhide", "copper"]   # keep in step with MN.LADDER_KINDS' cell (MineClimb.lua)


def ladders_sheet():
    sheet = Image.new("RGBA", (256, 64), (0, 0, 0, 0))
    for i, fn in enumerate((rope_ladder, rawhide_ladder, copper_ladder)):
        sheet.paste(fn(), (i * 64, 0))
    return sheet


def seam_check(sheet):
    """each ladder's top row and bottom row must match closely (a column of them stacks without a seam)"""
    for i in range(3):
        cell = sheet.crop((i * 64, 0, i * 64 + 64, 64))
        top = [cell.getpixel((x, 0)) for x in range(64)]
        bot = [cell.getpixel((x, 63)) for x in range(64)]
        nxt = [cell.getpixel((x, 1)) for x in range(64)]
        # the row under the bottom one is the top row: the jump bottom -> top is no bigger than top -> next
        jump = sum(abs(a[k] - b[k]) for a, b in zip(bot, top) for k in range(4))
        step = sum(abs(a[k] - b[k]) for a, b in zip(top, nxt) for k in range(4))
        assert jump <= step * 2 + 400, "ladder %d does not stack: %d vs %d" % (i, jump, step)
    return True
