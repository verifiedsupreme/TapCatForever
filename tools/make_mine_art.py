"""The Fargodeep Claim's art (1.9.0, UI_Mine.lua): the block atlases of the nine layers, their back
walls, the props atlas, the crack stages, the candle helmet and the pick, the liquids, the sky over the
camp (without the mine mouth the old one had painted in it), the camp's buildings and decor, and the glow, ring and particle sheets of the screen's effects.

Most of it is the old Deepdelve art (tag pre-removal-180, Art/deepdelve and Art/profgames), which the
developer kept for the mine: the rock, ore, gem, rare-node and chest tiles are copied cell by cell
into the new layout, and the walls, cracks, helmet, pick, liquids, glow, ring and particles are
copied as they are (the sky too, less its painted mouth). New here, drawn in the same flat sticker style (SVG rendered by tools/render_svg.js
with headless Chromium, written as .tga by PIL): the coal, rock salt and brimstone seams in each
layer's rock, the packed dirt of a filled cell, and the props the old mine never had (a Kobold Candle
and an Iron Lantern standing in a tunnel, the camp's tent and the claim's signpost), and the camp (M3):
every building at every level (Tent, Timber Cabin, Stone Lodge; Clay Furnace, Brick Furnace, Dwarven
Forge; the Kiln and its glazed level 2; the Mason's Bench and its statue crane), the plot an unbuilt one
stands on, the campfire, the mine mouth and the ten decor pieces.

(v2, step 4) The Magma Halls and the Molten Core: tiles_8 and tiles_9 are the old Deepdelve tiles_8 and tiles_9
cell by cell (the Halls' Sulfuron vein from the old tiles_9, the Fiery Core and Lava Core pockets from the old
relic_fiery and relic_lavacore cells), with new brimstone and coal seams in their rock; wall_8 to wall_10 are
copied as they are (wall_10, the old Ragnaros chamber's lavafalls, is the Firelord's Seal's room); firelord.tga
is the old ragnaros.tga's first frame with his eyes shut and his hammer resting, asleep (a place to visit, never
a fight); two decor pieces (the Ember Brazier and the Firelord's Sigil) are drawn new.

(1.9.1) The scrolling background (the mine redesign M1): the layers' and the Deeps' walls (wall_1 to wall_9, wall_d1 to wall_d5,
now 512 x 512 with openings), their far layers, the surface's two strips and the decor atlas are drawn by
tools/mine_backdrop_art.py (--backdrop); the old Deepdelve walls are kept only for the Firelord's Seal (wall_10).

(v2, step 5) The Deeps' five themes: tiles_d1 to tiles_d5 (and, until 1.9.1, wall_d1 to wall_d5) are recoloured from the mine's own
tiles and walls (proposal 2.1): the Obsidian Deeps from tiles_6 (the old Deepdelve obsidian vein for its ore), darkened
to a purple black; the Crystal Hollows from tiles_5 in blue, with the old Deepdelve crystal.tga as its Power Crystal;
the Titan Vaults from tiles_4 in pale vault stone; the Earthen Halls from tiles_3 in moss green; the Elemental Rift
from tiles_7 in violet. Each pixel near the source rock's colours is moved onto the theme's rock colours by its
lightness; the theme's ore and gem are turned to the theme's colour; the carried-over ore (Thorium or Dark Iron),
the chest and the Coal seam keep theirs. The tint that deepens each time a theme comes round is the screen's
(UI_Mine.lua, the layer's tint), not a file.

usage: python3 tools/make_mine_art.py [work_dir] -> Art/mine/<name>.tga
       python3 tools/make_mine_art.py --ring -> Art/mine/dig_ring.tga only
       python3 tools/make_mine_art.py --deeps -> Art/mine/tiles_d1..d5.tga only
       python3 tools/make_mine_art.py --backdrop -> (1.9.1) the scrolling background (tools/mine_backdrop_art.py): wall_1..9 and
           wall_d1..d5 (512 x 512, with openings), far_1..9 and far_d1..d5 (512 x 256), sky_far and sky_near (1024 x 128), backdeco
       python3 tools/make_mine_art.py --ladder -> (v2, step 6) the marker sign into props.tga, the Deep Anvil and the
           Assay Office into camp_build.tga, and pick_edge.tga, pick_runes.tga, pick_stars.tga
       python3 tools/make_mine_art.py --journal -> (v2, step 7) curios.tga, wonders.tga, old_curio.tga (tools/mine_journal_art.py),
           the Curio Cabinet into camp_build.tga, the display cases and the curio stand into decor.tga
       python3 tools/make_mine_art.py --town -> (v2, steps 8 and 10) the town's pieces into camp_build.tga, and the cart track,
           the Cart Stop and the cobbled street into props.tga (tools/mine_town_art.py)
       python3 tools/make_mine_art.py --gilly -> (1.9.1) Gilly's stall and her purse bubble into camp_build.tga
           (tools/mine_gilly_art.py)
       python3 tools/make_mine_art.py --ladders -> (1.9.1, M7) ladders.tga: the Rope, Rawhide and Copper-Rung Ladders
           (tools/mine_ladder_art.py)

(v2) dig_ring.tga: the ring round a block of many swings (UI_Mine.lua's UM.PlaceRing), 4 x 4 frames of 64 px,
frame k filled k / 15 of the way round from the top, clockwise: a dark track, a gold arc with a light edge,
an ink outline. Drawn with PIL at 4 x and scaled down.

ATLAS below is the block layout of each tiles_<layer>.tga (8 x 8 cells of 64 px, read left to right,
top to bottom). UI_Mine.lua's UM.ATLAS lists the same; tools/tests/test_mine_screen.py checks that
they match.
"""
import io, math, os, random, shutil, subprocess, sys, tempfile
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from make_art import write_tga
from make_casino_art import P, L, C, E, R, shine, star, INK, GOLD, GOLD2
import mine_journal_art as J
import mine_town_art as TW
import mine_gilly_art as GL

TAG = "pre-removal-180"

# ---------------------------------------------------------------- the new layout (keep in step with UM.ATLAS)
ATLAS = {
    1: [("dirt", 4), ("clay", 2), ("gravel", 2), ("roots", 2), ("grass", 2), ("o_copper", 2), ("g_malachite", 1),
        ("chest", 1), ("fill", 2)],
    2: [("sandstone", 4), ("clay", 2), ("gravel", 2), ("o_copper", 2), ("o_tin", 2), ("g_malachite", 1), ("g_tigerseye", 1),
        ("chest", 1), ("s_coal", 2)],
    3: [("stone", 4), ("o_tin", 2), ("o_silver", 2), ("o_copper", 2), ("g_shadowgem", 1), ("g_mossagate", 1), ("g_moonstone", 1),
        ("chest", 1), ("s_coal", 2), ("s_salt", 2)],
    4: [("granite", 4), ("o_iron", 2), ("o_gold", 2), ("o_tin", 2), ("g_jade", 1), ("g_citrine", 1), ("g_moonstone", 1),
        ("r_blackdiamond", 1), ("chest", 1), ("s_coal", 2)],
    5: [("slate", 4), ("o_mithril", 2), ("o_truesilver", 2), ("o_gold", 2), ("g_aquamarine", 1), ("g_citrine", 1),
        ("r_blackdiamond", 1), ("r_starruby", 1), ("chest", 1), ("s_coal", 2)],
    6: [("basalt", 4), ("o_thorium", 2), ("o_truesilver", 2), ("o_arcane", 2), ("g_opal", 1), ("g_emerald", 1),
        ("g_sapphire", 1), ("g_diamond", 1), ("r_blackdiamond", 1), ("r_starruby", 1), ("chest", 1), ("s_brimstone", 2)],
    7: [("blackrock", 4), ("o_darkiron", 2), ("o_thorium", 2), ("g_diamond", 1), ("g_emerald", 1), ("g_sapphire", 1),
        ("r_blackdiamond", 1), ("r_starruby", 1), ("r_bloodmountain", 1), ("chest", 1), ("s_brimstone", 2)],
    8: [("magmarock", 4), ("o_sulfuron", 2), ("o_darkiron", 2), ("g_fierycore", 1), ("chest", 1), ("s_brimstone", 2)],
    9: [("corerock", 4), ("o_elementium", 2), ("o_sulfuron", 2), ("g_lavacore", 1), ("chest", 1), ("s_coal", 2)],
}
# (v2, step 4) cells taken from another old atlas or under another old name: (layer, key) -> (old layer, old key)
OLD_FROM = {
    (8, "magmarock"): (8, "magma"), (8, "o_sulfuron"): (9, "o_sulfuron"), (8, "g_fierycore"): (8, "relic_fiery"),
    (9, "g_lavacore"): (9, "relic_lavacore"),
}
# props.tga (256 x 256, 4 x 4 cells of 64 px); UM.PROPS lists the same names
PROPS = ["ladder", "bedrock", "hover", "dot", "glint", "candle", "lantern", "tent",
         "signpost", "dash", "lampglow", "pin", "marker",
         # (v2, steps 8 and 10) the cart track (the old rail as it is), a Cart Stop, Claim Town's cobbled street
         "rail", "cartstop", "street"]

# the old Deepdelve layouts the cells are copied from (tools/make_deepdelve_art.py at the tag)
OLD_ATLAS = {
    1: [("dirt", 4), ("clay", 2), ("gravel", 2), ("roots", 2), ("grass", 2), ("o_copper", 2), ("g_malachite", 1),
        ("geode_topsoil", 1), ("chest", 1), ("oldcart", 1)],
    2: [("sandstone", 4), ("clay", 2), ("gravel", 2), ("o_copper", 2), ("o_tin", 2), ("g_malachite", 1), ("g_tigerseye", 1),
        ("geode_copper", 1), ("relic_candle", 1), ("cache_tattered", 1), ("chest", 1), ("oldcart", 1)],
    3: [("stone", 4), ("o_tin", 2), ("o_silver", 2), ("o_copper", 2), ("g_shadowgem", 1), ("g_mossagate", 1), ("g_moonstone", 1),
        ("loose_stone", 2), ("water_stone", 1), ("gas_stone", 1), ("hot_stone", 1), ("r_blackdiamond", 1),
        ("geode_deadmines", 1), ("relic_lamp", 1), ("cache_tattered", 1), ("chest", 1), ("oldcart", 1)],
    4: [("granite", 4), ("o_iron", 2), ("o_gold", 2), ("o_tin", 2), ("g_jade", 1), ("g_citrine", 1), ("g_moonstone", 1),
        ("loose_granite", 2), ("water_granite", 1), ("gas_granite", 1), ("hot_granite", 1), ("r_blackdiamond", 1),
        ("geode_silverstream", 1), ("relic_compass", 1), ("cache_old", 1), ("chest", 1), ("oldcart", 1)],
    5: [("slate", 4), ("o_mithril", 2), ("o_truesilver", 2), ("o_gold", 2), ("g_aquamarine", 1), ("g_citrine", 1),
        ("loose_slate", 2), ("water_slate", 1), ("gas_slate", 1), ("hot_slate", 1), ("r_blackdiamond", 1), ("r_starruby", 1),
        ("geode_uldaman", 1), ("relic_idol", 1), ("cache_old", 1), ("chest", 1), ("oldcart", 1)],
    6: [("basalt", 4), ("o_thorium", 2), ("o_truesilver", 2), ("o_arcane", 2), ("g_opal", 1), ("g_emerald", 1),
        ("g_sapphire", 1), ("g_diamond", 1), ("loose_basalt", 2), ("water_basalt", 1), ("gas_basalt", 1),
        ("hot_basalt", 1), ("magma", 2), ("o_obsidian", 2), ("r_blackdiamond", 1), ("r_starruby", 1),
        ("geode_cauldron", 1), ("relic_seal", 1), ("cache_ancient", 1), ("chest", 1), ("oldcart", 1)],
    7: [("blackrock", 4), ("o_darkiron", 2), ("o_thorium", 2), ("g_diamond", 1), ("g_emerald", 1), ("g_sapphire", 1),
        ("loose_blackrock", 2), ("water_blackrock", 1), ("gas_blackrock", 1), ("hot_blackrock", 1), ("magma", 2), ("o_obsidian", 2),
        ("r_blackdiamond", 1), ("r_starruby", 1), ("r_bloodmountain", 1), ("geode_brd", 1), ("relic_key", 1), ("relic_mug", 1),
        ("keg", 1), ("cache_ancient", 1), ("cache_pirate", 1), ("chest", 1), ("oldcart", 1), ("smuggler", 1)],
    8: [("magma", 4), ("o_obsidian", 2), ("o_darkiron", 2), ("loose_magma", 2), ("water_magma", 1), ("gas_magma", 1),
        ("hot_magma", 1), ("r_blackdiamond", 1), ("r_starruby", 1), ("r_bloodmountain", 1), ("geode_magma", 1),
        ("geode_magma_low", 1), ("relic_fiery", 1), ("cache_pirate", 1), ("chest", 1), ("oldcart", 1)],
    9: [("corerock", 4), ("o_elementium", 2), ("o_sulfuron", 2), ("o_obsidian", 2), ("loose_corerock", 2), ("water_corerock", 1),
        ("gas_corerock", 1), ("hot_corerock", 1), ("magma", 2), ("r_blackdiamond", 1), ("r_starruby", 1), ("r_bloodmountain", 1),
        ("geode_mc", 1), ("relic_lavacore", 1), ("relic_ingot", 1), ("relic_rune", 1), ("rune", 1), ("cache_pirate", 1), ("chest", 1), ("oldcart", 1)],
}
OLD_PROPS = ["ladder", "cart", "cage", "shaft", "bedrock", "rock", "ore", "gem",
             "sulfuron", "rail", "hover", "dot", "glint", "dash", "warn", "loot"]
# copied as they are: (old file, new name)
# (1.9.1) only the Firelord's Seal's wall (wall_10) is the old one now: the layers' walls are tools/mine_backdrop_art.py's
COPY = [("Art/deepdelve/wall_10.tga", "wall_10")] + [
    ("Art/deepdelve/cracks.tga", "cracks"), ("Art/deepdelve/cat_helm.tga", "cat_helm"),
    ("Art/deepdelve/pick_handle.tga", "pick_handle"), ("Art/deepdelve/pick_head.tga", "pick_head"),
    ("Art/deepdelve/liquid.tga", "liquid"),
    ("Art/profgames/glow.tga", "glow"), ("Art/profgames/ring.tga", "ring"), ("Art/profgames/particles.tga", "particles"),
]

# rock colours: base, dark, light (the old Deepdelve's)
ROCK = {
    "dirt": ("#8d5c35", "#6a4126", "#ab7a4c"),
    "sandstone": ("#d5a35a", "#ad7d3c", "#ecc485"),
    "stone": ("#8a8d95", "#696c75", "#aaaeb6"),
    "granite": ("#6c7c93", "#52607a", "#8d9db4"),
    "slate": ("#9c5a44", "#784133", "#bb7a60"),
    "basalt": ("#45424a", "#2f2d33", "#5d5962"),
    "blackrock": ("#3d3236", "#282023", "#56474d"),
    "magmarock": ("#6e2e1c", "#4d1d12", "#8e4428"),
    "corerock": ("#7c2c1e", "#571b12", "#a03e28"),
}
LAYER_ROCK = {1: "dirt", 2: "sandstone", 3: "stone", 4: "granite", 5: "slate", 6: "basalt", 7: "blackrock", 8: "magmarock", 9: "corerock"}
# seam lumps: fill, highlight, outline weight
SEAM = {
    "s_coal": ("#24232a", "#9a98aa"),
    "s_salt": ("#f4ecea", "#ffffff"),
    "s_brimstone": ("#f2cf2a", "#fff6a6"),
}
WOOD, WOOD2, WOOD3 = "#b97a45", "#d39558", "#8a5634"
IRON, IRON2 = "#7d8592", "#a9b1bd"


def blob(cx, cy, r, rng, n=7, jag=0.22):
    """a rounded stone outline as a closed smooth path"""
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n + rng.uniform(-0.2, 0.2)
        rr = r * (1 + rng.uniform(-jag, jag))
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr * 0.82))
    d = "M %.1f %.1f " % ((pts[0][0] + pts[-1][0]) / 2, (pts[0][1] + pts[-1][1]) / 2)
    for i in range(n):
        p, q = pts[i], pts[(i + 1) % n]
        d += "Q %.1f %.1f %.1f %.1f " % (p[0], p[1], (p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    return d + "Z"


def block_base(key):
    """the rock body: a square chunk with a soft bevel and a thin dark seam all round"""
    base, dark, light = ROCK[key]
    o = R(0, 0, 64, 64, 0, base, 0)
    o += P("M 0 0 L 64 0 L 60 4 L 4 4 L 4 60 L 0 64 Z", light, 0, .55)
    o += P("M 64 64 L 0 64 L 4 60 L 60 60 L 60 4 L 64 0 Z", dark, 0, .6)
    o += R(1, 1, 62, 62, 7, "none", 2, .28)
    return o


def specks(key, rng):
    """a few of the rock's own marks, so a seam tile sits in its layer"""
    base, dark, light = ROCK[key]
    o = ""
    for _ in range(6):
        o += C(rng.uniform(6, 58), rng.uniform(6, 58), rng.uniform(0.8, 1.8), rng.choice((dark, light)), 0, .7)
    return o


def lump(x, y, s, fill, hi, rng, w=2.2):
    d = blob(x, y, s, rng, 6, .3)
    return P(d, fill, w) + shine(x - s * 0.3, y - s * 0.35, s * 0.35, s * 0.2, -30, .8) \
        + C(x + s * 0.35, y + s * 0.15, s * 0.12, hi, 0, .9)


def crystal(x, y, s, fill, hi, a):
    """a small cubic salt crystal"""
    o = '<g transform="rotate(%s %s %s)">' % (a, x, y)
    o += R(x - s, y - s, 2 * s, 2 * s, 1.5, fill, 2)
    o += P("M %s %s L %s %s L %s %s Z" % (x - s + 1.5, y - s + 1.5, x + s - 2, y - s + 1.5, x - s + 1.5, y + s - 2), hi, 0, .8)
    return o + "</g>"


def seam_tile(layer, key, v):
    rng = random.Random("mine-%d-%s-%d" % (layer, key, v))
    rock = LAYER_ROCK[layer]
    o = block_base(rock) + specks(rock, rng)
    fill, hi = SEAM[key]
    if key == "s_salt":
        spots = [(18, 20, 6, -10), (36, 16, 5, 14), (46, 34, 7, 6), (24, 40, 6, -18), (44, 52, 4, 20), (12, 50, 4, 8)] if v == 0 else \
                [(16, 16, 5, 12), (38, 22, 7, -8), (22, 36, 6, 16), (48, 44, 5, -14), (30, 52, 5, 4)]
        for x, y, s, a in spots:
            o += crystal(x + rng.uniform(-1.5, 1.5), y + rng.uniform(-1.5, 1.5), s, fill, hi, a)
        o += L("M 10 30 Q 30 26 54 30", "#e8b9b9", 1.6, .55)
        return o
    # coal and brimstone: a band of lumps across the block, like a seam in the rock
    spots = [(12, 26, 8), (28, 22, 10), (46, 28, 9), (20, 42, 8), (40, 44, 10), (56, 40, 6)] if v == 0 else \
            [(10, 34, 7), (26, 30, 10), (44, 24, 8), (34, 46, 9), (54, 42, 8), (16, 48, 6)]
    for x, y, s in spots:
        o += lump(x + rng.uniform(-2, 2), y + rng.uniform(-2, 2), s, fill, hi, rng)
    if key == "s_coal":
        o += P(star(4, 4, 1.2, 48 if v == 0 else 22, 14), "#ffffff", 0, .8)
    else:
        o += C(32, 34, 22, "#fff3a0", 0, .15)
    return o


def fill_tile(v):
    """packed dirt (a cell filled with Dirt): darker, tamped flat, with spade marks"""
    rng = random.Random("fill-%d" % v)
    o = R(0, 0, 64, 64, 0, "#7a4e2c", 0)
    o += P("M 0 0 L 64 0 L 60 4 L 4 4 L 4 60 L 0 64 Z", "#9a6a42", 0, .55)
    o += P("M 64 64 L 0 64 L 4 60 L 60 60 L 60 4 L 64 0 Z", "#57361d", 0, .6)
    o += R(1, 1, 62, 62, 7, "none", 2, .28)
    for y in (18, 34, 50):
        yy = y + rng.uniform(-2, 2)
        o += L("M 8 %.1f Q 32 %.1f 56 %.1f" % (yy, yy - 3, yy), "#5a381e", 2.2, .6)
    for _ in range(5):
        o += E(rng.uniform(10, 54), rng.uniform(10, 54), rng.uniform(2, 3.5), rng.uniform(1.2, 2.2), "#a8794e", 0, .7)
    return o


# ---------------------------------------------------------------- new props
def p_candle():
    """a Kobold Candle standing in a tunnel: a fat wax candle on a clay dish, lit"""
    o = E(32, 58, 16, 4, "#000000", 0, .3)
    o += E(32, 55, 15, 4.5, "#a8603a", 2.4)
    o += R(25, 34, 14, 21, 4, "#f4e2b8", 2.6)
    o += L("M 28 38 L 28 50", "#ffffff", 2, .7)
    o += P("M 36 34 Q 38 40 36 44", "none", 0) + L("M 35 34 Q 37 39 35 43", "#e0c68e", 2, .9)
    o += L("M 32 34 L 32 30", INK, 2)
    o += P("M 32 16 Q 40 24 36 29 Q 32 33 28 29 Q 24 24 32 16 Z", "#ffb52e", 2.4)
    o += P("M 32 22 Q 35 26 33.5 28.5 Q 32 30 30.5 28.5 Q 29 26 32 22 Z", "#fff3a8", 0)
    return o


def p_lantern():
    """an Iron Lantern standing in a tunnel: iron frame, glowing glass, a ring on top"""
    o = E(32, 59, 14, 3.5, "#000000", 0, .3)
    o += C(32, 10, 4.5, "none", 2.6)
    o += R(20, 14, 24, 6, 2.5, IRON, 2.4)
    o += R(22, 20, 20, 28, 3, "#ffd36a", 2.6)
    o += R(26, 24, 12, 20, 3, "#fff2b0", 0, .9)
    o += P("M 32 27 Q 37 33 34.5 37 Q 32 40 29.5 37 Q 27 33 32 27 Z", "#ff9a2a", 0)
    o += L("M 32 20 L 32 48", IRON, 2.2)
    o += R(18, 48, 28, 8, 2.5, IRON, 2.4) + L("M 21 50 L 43 50", IRON2, 1.6)
    return o


def p_tent():
    """the camp's canvas tent by the mine mouth"""
    o = E(32, 60, 28, 3.5, "#000000", 0, .25)
    o += P("M 4 60 L 32 10 L 60 60 Z", "#e8d4a6", 2.8)
    o += P("M 32 10 L 60 60 L 44 60 Z", "#cdb484", 0, .9)
    o += P("M 26 60 L 32 34 L 38 60 Z", "#5a3a22", 2.4)
    o += L("M 32 10 L 32 4", WOOD3, 3) + P("M 32 4 L 42 7 L 32 10 Z", "#e8505b", 1.8)
    o += L("M 4 60 L 0 63 M 60 60 L 64 63", WOOD3, 2.4)
    return o


def p_signpost():
    """the claim's signpost at the mine mouth"""
    o = R(29, 24, 6, 38, 2, WOOD3, 2.4)
    o += R(6, 8, 52, 22, 4, WOOD, 2.8)
    o += L("M 12 15 L 52 15 M 12 22 L 44 22", "#6a4426", 2.4, .9)
    o += C(10, 12, 1.4, "#d8d2c6", 0) + C(54, 12, 1.4, "#d8d2c6", 0)
    return o


def p_lampglow():
    """a soft warm round glow (a lamp's light, drawn additive)"""
    return ('<defs><radialGradient id="lg"><stop offset="0" stop-color="#ffffff" stop-opacity="1"/>'
            '<stop offset=".45" stop-color="#ffffff" stop-opacity=".45"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/>'
            '</radialGradient></defs>' + C(32, 32, 32, "url(#lg)", 0))


def p_pin():
    """a map pin (the cat, the camp and landmarks on the Map)"""
    return C(32, 26, 14, "#ffd24a", 3) + P("M 22 34 L 32 58 L 42 34 Z", "#ffd24a", 3) + C(32, 26, 5, "#ffffff", 0)


def p_marker():
    """(v2, step 6) a depth marker: a small dark plank on a post, nailed to the tunnel wall (the screen writes its row on
    the plank, in light letters), with a little brass plate under it"""
    o = R(29, 30, 6, 32, 2, WOOD3, 2.4)
    o += R(4, 6, 56, 28, 5, "#5a3a22", 2.8)
    o += L("M 9 11 L 55 11", "#8a5c36", 2, .8)
    o += C(9, 29, 1.6, "#d8d2c6", 0) + C(55, 29, 1.6, "#d8d2c6", 0)
    o += R(24, 38, 16, 7, 2, GOLD, 2)
    o += P("M 28 41 L 32 44 L 36 41", "none", 0) + L("M 28 40.5 L 32 43.5 L 36 40.5", "#8a6a3a", 1.6)
    return o



# ---------------------------------------------------------------- the camp (M3): buildings by level, decor
# camp_build.tga (512 x 1024, 4 x 8 cells of 128 px since v2 step 6; UM.CAMP_ART lists the same names): every building at
# every level, the empty plot an unbuilt one stands on, the campfire and the mine mouth (for the camp
# picture). Each stands on the bottom of its cell. decor.tga (256 x 256, 4 x 4 cells of 64 px; UM.DECOR_ART):
# the ten decor pieces, the Miner's Statue's plinth (the statue itself is the vector cat, gilded) and an
# empty slot.
CAMP_ART = ["tent", "cabin", "lodge", "furnace_clay", "furnace_brick", "forge", "kiln", "kiln2",
            "bench", "bench2", "plot", "campfire", "mouth", "deep_anvil", "assay", "assay2", "assay3", "cabinet"] + TW.TOWN_ART + GL.GILLY_ART
# (v2, step 10) the town's pieces follow the cabinet (tools/mine_town_art.py); (1.9.1) then Gilly's stall and her purse
# bubble (tools/mine_gilly_art.py)
# (v2, step 6) camp_build.tga grew to 512 x 1024 (4 x 8 cells) for the Deep Anvil and the Assay Office's three levels
CAMP_ROWS = 8
DECOR_ART = ["lamp_post", "brick_path", "flagstone_path", "cart_planter", "anvil", "kobold_statue", "titan_pillar",
             "flower_bed", "fish_pond", "plinth", "slot", "ember_brazier", "firelord_sigil",
             # (v2, step 7) the Claim Journal's: display cases of Old Curios, the stand a Curio Stand's curio sits on
             "display_case", "grand_case", "curio_stand"]
CLAY, CLAY2, BRICK, BRICK2, STONE, STONE2, SLATE = "#c9824f", "#a9663a", "#c0583f", "#9c4430", "#a7a9b0", "#82858e", "#5f6f86"
GLOW, GLOW2 = "#ffb43a", "#fff0a0"


def shadow(cx, w):
    return E(cx, 123, w, 4.5, "#000000", 0, .25)


def smoke(x, y):
    return C(x, y, 5, "#e9e6ea", 0, .8) + C(x + 5, y - 9, 6.5, "#e9e6ea", 0, .65) + C(x + 1, y - 20, 7.5, "#e9e6ea", 0, .45)


def fire_mouth(x, y, w, h):
    """a glowing arched opening with flames in it"""
    o = P("M %s %s L %s %s Q %s %s %s %s L %s %s Z" % (x, y + h, x, y + h * .45, x + w / 2, y - h * .25, x + w, y + h * .45, x + w, y + h),
          "#3a1c12", 3)
    o += P("M %s %s Q %s %s %s %s Q %s %s %s %s Q %s %s %s %s Z" % (
        x + w * .2, y + h - 2, x + w * .25, y + h * .45, x + w * .42, y + h * .5, x + w * .5, y + h * .1, x + w * .62, y + h * .5,
        x + w * .8, y + h * .45, x + w * .8, y + h - 2), GLOW, 0)
    o += P("M %s %s Q %s %s %s %s Q %s %s %s %s Z" % (x + w * .35, y + h - 2, x + w * .42, y + h * .6, x + w * .5, y + h * .45,
                                                    x + w * .58, y + h * .6, x + w * .65, y + h - 2), GLOW2, 0)
    return o


def window(x, y, w, h):
    o = R(x, y, w, h, 2.5, GLOW2, 3)
    o += L("M %s %s L %s %s M %s %s L %s %s" % (x + w / 2, y, x + w / 2, y + h, x, y + h / 2, x + w, y + h / 2), "#6a4426", 2.4)
    return o


def b_tent():
    o = shadow(64, 54)
    o += P("M 12 121 L 64 26 L 116 121 Z", "#e8d4a6", 3.6)
    o += P("M 64 26 L 116 121 L 90 121 Z", "#cdb484", 0, .9)
    o += P("M 52 121 L 64 72 L 76 121 Z", "#5a3a22", 3)
    o += R(86, 92, 12, 11, 2, "#b9c98a", 2.2) + L("M 88 94 L 96 101 M 96 94 L 88 101", "#7d8f55", 1.4)
    o += L("M 64 26 L 64 12", WOOD3, 3.6) + P("M 64 12 L 80 17 L 64 22 Z", "#e8505b", 2.4)
    o += L("M 12 121 L 4 126 M 116 121 L 124 126", WOOD3, 3)
    return o


def b_cabin():
    o = shadow(64, 56)
    o += R(86, 18, 12, 30, 2, "#8b8f98", 3) + smoke(92, 12)
    o += R(16, 60, 96, 61, 3, WOOD, 3.6)
    for y in (72, 84, 96, 108):
        o += L("M 18 %d L 110 %d" % (y, y), WOOD3, 2.4, .8)
    for x, y in ((20, 66), (106, 78), (20, 90), (106, 102)):
        o += C(x, y, 3, WOOD2, 1.8)
    o += P("M 6 64 L 64 22 L 122 64 Z", "#9a5b32", 3.6)
    o += L("M 20 54 L 64 30 L 108 54", "#b8733f", 3, .8)
    o += R(54, 86, 20, 35, 3, "#6a4426", 3) + C(69, 104, 1.8, GOLD, 0)
    o += window(24, 76, 20, 18) + window(84, 76, 20, 18)
    return o


def b_lodge():
    o = shadow(64, 60)
    o += R(92, 8, 14, 34, 2, STONE2, 3) + smoke(99, 4)
    o += R(8, 54, 112, 67, 3, STONE, 3.6)
    rng = random.Random("lodge")
    for row, y in enumerate(range(58, 118, 10)):
        x0 = 10 if row % 2 == 0 else 18
        for x in range(x0, 116, 18):
            o += R(x, y, 15, 8, 2, rng.choice((STONE, "#b8bac0", "#9a9ca4")), 1.4, .95)
    o += P("M 0 58 L 64 16 L 128 58 Z", SLATE, 3.6)
    for y in (32, 42, 50):
        o += L("M %d %d L %d %d" % (64 - (y - 16) * 1.5, y, 64 + (y - 16) * 1.5, y), "#495a70", 2.2, .9)
    o += P("M 52 121 L 52 94 Q 64 80 76 94 L 76 121 Z", "#6a4426", 3) + C(71, 106, 2, GOLD, 0)
    o += window(16, 70, 22, 20) + window(90, 70, 22, 20)
    o += window(56, 28, 16, 14)
    o += L("M 44 84 L 44 92", INK, 2) + R(40, 92, 8, 9, 2, GLOW2, 2)
    return o


def b_furnace_clay():
    o = shadow(64, 44)
    o += R(70, 18, 10, 26, 3, CLAY2, 3) + smoke(75, 12)
    o += P("M 24 121 L 24 90 Q 26 44 64 42 Q 102 44 104 90 L 104 121 Z", CLAY, 3.6)
    o += P("M 30 70 Q 40 50 60 47", "none", 0) + L("M 32 72 Q 40 52 58 48", "#e2a172", 3, .8)
    o += fire_mouth(46, 88, 36, 33)
    for x, y in ((34, 100), (92, 76), (88, 104)):
        o += E(x, y, 4, 2.5, CLAY2, 0, .8)
    return o


def b_furnace_brick():
    o = shadow(64, 48)
    o += R(72, 6, 16, 36, 2, BRICK2, 3) + smoke(80, 2)
    o += R(22, 38, 84, 83, 4, BRICK, 3.6)
    for row, y in enumerate(range(46, 118, 9)):
        o += L("M 24 %d L 104 %d" % (y, y), BRICK2, 1.6, .8)
        for x in range(30 if row % 2 else 38, 104, 16):
            o += L("M %d %d L %d %d" % (x, y - 9, x, y), BRICK2, 1.4, .7)
    o += R(18, 34, 92, 9, 3, "#8a8d95", 3)
    o += fire_mouth(42, 80, 44, 41)
    o += P("M 106 96 L 122 88 L 122 112 L 106 106 Z", "#7a4e2c", 3) + L("M 108 100 L 120 98", WOOD2, 2)
    return o


def b_forge():
    o = shadow(64, 58)
    o += R(80, 2, 20, 40, 3, "#6c6f78", 3) + R(77, 6, 26, 6, 2, GOLD, 2.4) + smoke(90, 0)
    o += R(8, 44, 112, 77, 6, "#6c6f78", 3.6)
    o += R(8, 44, 112, 12, 5, "#8a8d95", 3) + R(14, 58, 100, 5, 2, GOLD, 2)
    o += fire_mouth(34, 70, 60, 51)
    o += C(20, 86, 7, "#4cc3c9", 2.4, .9) + C(108, 86, 7, "#4cc3c9", 2.4, .9)
    o += P(star(4, 5, 2, 20, 86, 45), "#ffffff", 0, .9) + P(star(4, 5, 2, 108, 86, 45), "#ffffff", 0, .9)
    o += R(14, 104, 18, 8, 2, "#4a4c52", 2.4) + R(96, 104, 18, 8, 2, "#4a4c52", 2.4)
    return o


def kiln_body():
    o = P("M 28 121 L 28 86 Q 30 32 64 30 Q 98 32 100 86 L 100 121 Z", BRICK, 3.6)
    for y in (48, 60, 72, 84, 96, 108):
        half = 34 if y > 70 else 34 - (70 - y) * 0.75
        o += L("M %d %d L %d %d" % (64 - half, y, 64 + half, y), BRICK2, 1.6, .8)
    o += L("M 40 46 Q 50 36 62 34", "#e08a6e", 3, .8)
    o += fire_mouth(48, 92, 32, 29)
    return o


def b_kiln():
    o = shadow(64, 42)
    o += R(58, 14, 12, 18, 2, BRICK2, 3) + smoke(64, 8)
    return o + kiln_body()


def b_kiln2():
    o = shadow(64, 56)
    o += R(56, 6, 16, 26, 2, BRICK2, 3) + R(54, 10, 20, 5, 2, "#4c8fd0", 2) + smoke(64, 2)
    o += kiln_body()
    o += P("M 30 80 Q 64 74 98 80 L 99 88 Q 64 82 29 88 Z", "#4c8fd0", 2.6)
    for x in (38, 50, 62, 74, 86):
        o += L("M %d 78 L %d 86" % (x, x), "#2f6aa6", 1.6)
    o += R(104, 92, 22, 29, 2, WOOD, 3) + L("M 104 106 L 126 106", WOOD3, 2.4)
    o += R(107, 96, 7, 7, 1.5, "#4c8fd0", 1.6) + R(116, 96, 7, 7, 1.5, "#3fb8a6", 1.6)
    o += R(107, 110, 7, 7, 1.5, "#3fb8a6", 1.6) + R(116, 110, 7, 7, 1.5, "#4c8fd0", 1.6)
    return o


def bench_body():
    o = R(14, 80, 100, 12, 3, WOOD, 3.4)
    o += L("M 18 84 L 110 84", WOOD2, 2.4, .8)
    o += R(20, 92, 9, 29, 2, WOOD3, 3) + R(99, 92, 9, 29, 2, WOOD3, 3)
    o += L("M 24 108 L 104 108", WOOD3, 3)
    o += R(26, 56, 34, 24, 3, STONE, 3.2) + L("M 30 62 L 52 62", "#ffffff", 2, .6)
    o += P("M 66 72 L 90 60 L 94 66 L 70 78 Z", "#8a8d95", 2.6)
    o += R(88, 64, 18, 8, 2, WOOD2, 2.4, 1) + L("M 92 72 L 98 80", WOOD3, 3)
    o += R(24, 108, 16, 13, 2, STONE2, 2.4) + R(40, 112, 14, 9, 2, STONE, 2.4)
    return o


def b_bench():
    return shadow(64, 52) + bench_body()


def b_bench2():
    o = shadow(64, 58)
    o += L("M 70 121 L 92 8 L 114 121", WOOD3, 4) + L("M 80 64 L 104 64", WOOD3, 3)
    o += L("M 92 10 L 92 40", "#d8d2c6", 2) + C(92, 10, 4, "#8a8d95", 2.4)
    o += bench_body()
    o += R(60, 100, 30, 21, 3, STONE2, 3)
    o += P("M 64 100 L 64 78 Q 64 64 75 64 Q 86 64 86 78 L 86 100 Z", STONE, 3)
    o += P("M 66 68 L 68 56 L 74 64 Z", STONE, 2.4) + P("M 84 68 L 82 56 L 76 64 Z", STONE, 2.4)
    o += C(71, 74, 1.8, INK, 0) + C(79, 74, 1.8, INK, 0)
    return o


def b_plot():
    o = E(64, 118, 50, 8, "#8d5c35", 0, .9) + E(64, 117, 44, 5, "#a7744a", 0, .7)
    for x in (18, 110):
        o += R(x - 3, 92, 6, 28, 2, WOOD, 2.6)
    o += L("M 18 98 Q 64 106 110 98", "#d8c9a6", 2.4)
    o += R(54, 74, 6, 46, 2, WOOD3, 2.6) + R(36, 62, 42, 22, 4, WOOD, 3)
    o += P("M 50 79 L 60 69 L 63 72 L 53 82 Z", "#8a8d95", 1.6) + R(58, 64, 10, 6, 1.5, WOOD3, 1.6)
    return o


def b_campfire():
    o = E(64, 120, 30, 5, "#000000", 0, .25)
    for x, y in ((40, 116), (52, 120), (64, 121), (76, 120), (88, 116)):
        o += E(x, y, 7, 5, STONE, 2.4)
    o += L("M 44 114 L 84 104 M 44 104 L 84 114", WOOD3, 7) + L("M 44 114 L 84 104 M 44 104 L 84 114", WOOD, 4)
    o += P("M 64 66 Q 82 86 76 102 Q 64 110 52 102 Q 46 86 64 66 Z", GLOW, 3)
    o += P("M 64 82 Q 72 92 69 101 Q 64 104 59 101 Q 56 92 64 82 Z", GLOW2, 0)
    return o


def b_mouth():
    o = P("M 8 122 Q 8 40 64 36 Q 120 40 120 122 Z", "#6f5a3a", 3.6)
    o += P("M 24 122 Q 24 58 64 56 Q 104 58 104 122 Z", "#1c1410", 3)
    o += R(18, 52, 92, 12, 3, WOOD, 3.4) + R(20, 60, 10, 62, 2, WOOD, 3) + R(98, 60, 10, 62, 2, WOOD, 3)
    o += R(46, 38, 36, 14, 3, "#e8d4a6", 2.6) + L("M 52 45 L 76 45", "#8a6a3a", 2)
    return o


def b_deep_anvil():
    """(v2, step 6) the Deep Anvil: a great black anvil on a block of Core Stone, magma glowing in its cracks, a star of
    reforged light over its horn and a quench trough beside it"""
    o = shadow(64, 58)
    o += R(30, 88, 68, 33, 5, "#7c2c1e", 3.6)
    o += L("M 40 96 L 48 104 L 46 114 M 78 94 L 86 102 L 84 112", GLOW, 3, .95)
    o += L("M 40 96 L 48 104 L 46 114 M 78 94 L 86 102 L 84 112", GLOW2, 1.2)
    o += P("M 6 50 L 104 50 Q 118 50 122 58 L 98 62 L 90 72 L 88 88 L 40 88 L 38 72 L 30 62 L 14 60 Q 6 58 6 50 Z", "#3a3640", 3.6)
    o += L("M 16 55 L 100 55", "#8a8696", 3, .9)
    o += L("M 44 70 L 84 70", "#2a2730", 2.4, .9)
    o += P(star(5, 12, 5, 30, 30, -90), GOLD, 2.6) + P(star(4, 5, 1.6, 30, 30, 45), "#ffffff", 0, .9)
    o += L("M 16 18 L 12 12 M 44 18 L 48 12 M 30 12 L 30 6", GOLD2, 2.4, .9)
    o += R(100, 96, 24, 25, 3, "#6c6f78", 3) + R(103, 100, 18, 8, 2, "#4c8fd0", 0, .85)
    o += L("M 105 102 L 119 102", "#bfe6ff", 1.6, .9)
    return o


def assay_hut(extra_floor=False):
    """the Assay Office's stone hut: a slate roof, a round window, a bench of ore samples by the door"""
    o = ""
    if extra_floor:
        o += R(28, 24, 64, 30, 3, "#8a8d95", 3.4)
        o += window(52, 30, 16, 16)
    o += R(16, 52, 88, 69, 4, STONE, 3.6)
    for y in (66, 80, 94, 108):
        o += L("M 20 %d L 100 %d" % (y, y), STONE2, 1.6, .7)
    if extra_floor:
        o += P("M 22 26 L 60 6 L 98 26 Z", SLATE, 3.4) + R(10, 50, 100, 7, 2, SLATE, 3)
    else:
        o += P("M 8 56 L 60 20 L 112 56 Z", SLATE, 3.4)
    o += R(48, 86, 24, 35, 3, "#5a3a22", 3) + C(66, 104, 1.8, GOLD, 0)
    o += C(34, 76, 9, GLOW2, 3) + L("M 34 67 L 34 85 M 25 76 L 43 76", "#6a4426", 2)
    o += R(84, 100, 30, 6, 2, WOOD, 2.6) + R(87, 106, 4, 15, 1, WOOD3, 2) + R(107, 106, 4, 15, 1, WOOD3, 2)
    o += E(92, 96, 5, 4, "#c0583f", 2) + E(104, 96, 5, 4, "#8aa0b8", 2)
    return o


def b_assay():
    """(v2, step 6) the Assay Office, level 1: a stone hut with a sign of a magnifying glass over an ore"""
    o = shadow(64, 56)
    o += assay_hut()
    o += R(70, 60, 30, 20, 3, WOOD, 2.6)
    o += C(82, 69, 6, "#bfe6ff", 2.4) + L("M 86 73 L 94 78", INK, 3)
    return o


def b_assay2():
    """level 2: an upper floor with a lit window, and brass scales on the bench"""
    o = shadow(64, 58)
    o += assay_hut(extra_floor=True)
    o += L("M 98 84 L 98 70 M 90 74 L 106 74", GOLD2, 2.6) + E(90, 80, 5, 2, GOLD, 2) + E(106, 80, 5, 2, GOLD, 2)
    o += R(70, 60, 22, 16, 3, WOOD, 2.6) + C(79, 67, 4.5, "#bfe6ff", 2) + L("M 82 70 L 88 74", INK, 2.6)
    return o


def b_assay3():
    """level 3: a glowing assay crystal on the roof that lights the ore far around"""
    o = b_assay2()
    o += P("M 60 2 L 68 13 L 60 24 L 52 13 Z", "#7fe0ff", 2.6) + P("M 60 6 L 64 13 L 60 20 Z", "#e8fbff", 0, .9)
    o += L("M 46 12 L 39 8 M 74 12 L 81 8", "#7fe0ff", 2.4, .9)
    return o


def pick_finish_art(out):
    """(v2, step 6) a pick finish's overlays, made from the pick head (Art/mine/pick_head.tga, 64 x 64): pick_edge.tga, a
    white line along the head's outer edge; pick_runes.tga, little rune marks inside it; pick_stars.tga, small four-point
    sparkles inside it. All white on clear, so the screen tints them to the finish's colours (drawn additive)."""
    from PIL import ImageChops, ImageDraw, ImageFilter
    head = Image.open(os.path.join(out, "pick_head.tga")).convert("RGBA")
    W, H = head.size
    a = head.split()[3].point(lambda x: 255 if x > 90 else 0)
    inner = a.filter(ImageFilter.MinFilter(5))
    edge = ImageChops.subtract(a, inner).filter(ImageFilter.GaussianBlur(0.6))
    im = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    im.putalpha(edge)
    write_tga(im, os.path.join(out, "pick_edge.tga"))
    core = a.filter(ImageFilter.MinFilter(3))
    S = 4
    for name in ("runes", "stars"):
        big = Image.new("L", (W * S, H * S), 0)
        d = ImageDraw.Draw(big)
        rng = random.Random(name)
        pts = [(x, y) for y in range(2, H - 2) for x in range(2, W - 2) if core.getpixel((x, y)) > 0]
        rng.shuffle(pts)
        placed = []
        for (x, y) in pts:
            if len(placed) >= (8 if name == "runes" else 7):
                break
            if any(abs(x - px) + abs(y - py) < 6 for px, py in placed):
                continue
            placed.append((x, y))
            cx, cy = x * S, y * S
            if name == "runes":
                k = rng.randrange(3)
                w = int(1.1 * S)
                if k == 0:
                    d.line([(cx, cy - 2 * S), (cx, cy + 2 * S)], fill=255, width=w)
                    d.line([(cx, cy - 2 * S), (cx + 1.5 * S, cy - .5 * S)], fill=255, width=w)
                elif k == 1:
                    d.line([(cx - 1.5 * S, cy - 2 * S), (cx + 1.5 * S, cy + 2 * S)], fill=255, width=w)
                    d.line([(cx + 1.5 * S, cy - 2 * S), (cx - 1.5 * S, cy + 2 * S)], fill=255, width=w)
                else:
                    d.line([(cx - 1.5 * S, cy + 2 * S), (cx, cy - 2 * S), (cx + 1.5 * S, cy + 2 * S)], fill=255, width=w)
            else:
                r = rng.choice((1.8, 2.3, 2.8)) * S
                d.polygon([(cx, cy - r), (cx + r * .3, cy - r * .3), (cx + r, cy), (cx + r * .3, cy + r * .3), (cx, cy + r),
                           (cx - r * .3, cy + r * .3), (cx - r, cy), (cx - r * .3, cy - r * .3)], fill=255)
        mask = big.resize((W, H), Image.LANCZOS)
        mask = ImageChops.multiply(mask, a)
        im = Image.new("RGBA", (W, H), (255, 255, 255, 0))
        im.putalpha(mask)
        write_tga(im, os.path.join(out, "pick_%s.tga" % name))
    return 3


def ladder_art(work, out):
    """(v2, step 6) only the Pick Ladder's art, onto the files as they are: the marker sign into props.tga, the Deep Anvil
    and the Assay Office into camp_build.tga (grown to 4 x 8 cells), and the pick finish overlays"""
    drawn = render({"prop_marker": p_marker()}, 64, 64, work)
    props = Image.open(os.path.join(out, "props.tga")).convert("RGBA")
    i = PROPS.index("marker")
    props.paste(drawn["prop_marker"], ((i % 4) * 64, (i // 4) * 64))
    write_tga(props, os.path.join(out, "props.tga"))
    old = Image.open(os.path.join(out, "camp_build.tga")).convert("RGBA")
    new = ["deep_anvil", "assay", "assay2", "assay3"]
    big = render({"camp_" + k: CAMP_FN[k]() for k in new}, 128, 128, work)
    im = Image.new("RGBA", (512, 128 * CAMP_ROWS), (0, 0, 0, 0))
    im.paste(old.crop((0, 0, 512, 512)), (0, 0))
    for k in new:
        j = CAMP_ART.index(k)
        im.paste(big["camp_" + k], ((j % 4) * 128, (j // 4) * 128))
    write_tga(im, os.path.join(out, "camp_build.tga"))
    return 2 + pick_finish_art(out)


def d_lamp_post():
    o = E(32, 60, 10, 2.5, "#000000", 0, .25)
    o += R(29, 22, 6, 38, 2, "#4a4c52", 2.4) + R(24, 56, 16, 5, 2, "#4a4c52", 2)
    o += R(23, 6, 18, 18, 3, GLOW2, 2.6) + R(21, 3, 22, 5, 2, "#4a4c52", 2.2)
    o += P("M 32 9 Q 37 14 35 18 Q 32 21 29 18 Q 27 14 32 9 Z", GLOW, 0)
    return o


def d_brick_path():
    o = ""
    for row, y in enumerate((44, 52)):
        for x in range(2 if row else 8, 60, 12):
            o += R(x, y, 11, 7, 1.5, BRICK, 1.8)
    o += R(4, 59, 56, 3, 1, "#4c8fd0", 1.4, .9)
    return o


def d_flagstone_path():
    rng = random.Random("flag")
    o = ""
    for x, y, s in ((12, 52, 8), (28, 55, 9), (44, 51, 8), (56, 56, 5)):
        o += P(blob(x, y, s, rng, 6, .25), rng.choice((STONE, "#b8bac0", "#9a9ca4")), 2)
    return o


def d_cart_planter():
    o = E(32, 60, 22, 3, "#000000", 0, .25)
    for x, col in ((20, "#e8505b"), (30, "#ffcf3f"), (40, "#ff9fb2"), (26, "#ffffff"), (36, "#8e6bd8")):
        o += L("M %d 34 L %d 22" % (x, x + 1), "#3f8a3a", 2)
        o += C(x + 1, 20, 4, col, 1.8)
    o += P("M 10 30 L 54 30 L 50 52 L 14 52 Z", "#7d8592", 2.6) + L("M 13 36 L 51 36", "#a9b1bd", 2)
    o += E(32, 30, 21, 3, "#6a4126", 0)
    o += C(20, 55, 5, "#4a4c52", 2.2) + C(44, 55, 5, "#4a4c52", 2.2)
    return o


def d_anvil():
    o = E(32, 60, 20, 3, "#000000", 0, .25)
    o += R(18, 44, 28, 16, 3, WOOD3, 2.6)
    o += P("M 8 28 L 52 28 L 56 34 L 44 36 L 40 44 L 24 44 L 20 36 L 12 34 Z", "#5d6068", 2.6)
    o += L("M 14 31 L 48 31", "#a9b1bd", 2, .9)
    return o


def d_kobold_statue():
    o = E(32, 60, 16, 3, "#000000", 0, .25)
    o += R(18, 48, 28, 12, 2, STONE2, 2.4)
    o += P("M 22 48 L 22 30 Q 22 20 32 20 Q 42 20 42 30 L 42 48 Z", STONE, 2.4)
    o += P("M 24 26 L 18 18 L 28 22 Z", STONE, 2) + P("M 40 26 L 46 18 L 36 22 Z", STONE, 2)
    o += C(28, 30, 1.6, INK, 0) + C(36, 30, 1.6, INK, 0) + L("M 29 36 Q 32 38 35 36", INK, 1.4)
    o += R(28, 10, 8, 10, 2, "#f4e2b8", 1.8) + P("M 32 1 Q 36 5 34 8 Q 32 10 30 8 Q 28 5 32 1 Z", GLOW, 1.4)
    return o


def d_titan_pillar():
    o = E(32, 61, 16, 3, "#000000", 0, .25)
    o += R(16, 54, 32, 7, 2, STONE2, 2.4) + R(16, 4, 32, 7, 2, STONE2, 2.4)
    o += R(20, 10, 24, 44, 2, "#c9c3b4", 2.4)
    for x in (26, 32, 38):
        o += L("M %d 13 L %d 51" % (x, x), "#a39d8e", 1.4)
    o += C(32, 30, 6, "#4cc3c9", 1.8, .9) + P(star(4, 4, 1.6, 32, 30, 45), "#ffffff", 0)
    return o


def d_flower_bed():
    o = R(6, 46, 52, 14, 4, "#7a4e2c", 2.4) + E(32, 47, 24, 3, "#5a381e", 0)
    for x, col in ((12, "#e8505b"), (22, "#ffcf3f"), (32, "#ff9fb2"), (42, "#ffffff"), (52, "#8e6bd8")):
        o += L("M %d 46 L %d 34" % (x, x), "#3f8a3a", 2) + E(x - 3, 40, 3, 1.5, "#5fb04a", 0, 1, -30)
        o += C(x, 31, 4, col, 1.8) + C(x, 31, 1.4, "#ffcf3f", 0)
    return o


def d_fish_pond():
    o = E(32, 52, 28, 9, "#4c8fd0", 2.6) + E(32, 52, 22, 6, "#6fb8f0", 0)
    o += E(26, 52, 5, 2.2, "#f5a04a", 1.4) + P("M 31 52 L 35 49 L 35 55 Z", "#f5a04a", 1.4)
    o += E(30, 48, 3, 1, "#ffffff", 0, .7)
    return o


def d_plinth():
    o = E(32, 61, 18, 3, "#000000", 0, .25)
    o += R(14, 50, 36, 11, 2, GOLD2, 2.4) + R(18, 44, 28, 7, 2, GOLD, 2.2)
    o += L("M 20 54 L 44 54", "#fff3a0", 1.6, .9)
    return o


def d_ember_brazier():
    """(v2, step 4) a dark iron brazier on three legs, a Fiery Core burning in its bowl"""
    o = E(32, 61, 16, 3, "#000000", 0, .25)
    o += L("M 22 58 L 27 40 M 42 58 L 37 40 M 32 60 L 32 42", "#3a2a2a", 3.2)
    o += P("M 14 30 L 50 30 L 44 42 L 20 42 Z", "#4a3434", 2.6) + L("M 17 33 L 47 33", "#8a2e14", 1.8, .9)
    o += P("M 22 30 Q 18 18 26 12 Q 26 20 32 8 Q 36 18 40 14 Q 46 22 42 30 Z", "#ff7a1a", 2)
    o += P("M 27 30 Q 26 22 31 18 Q 33 24 36 21 Q 38 26 37 30 Z", GLOW2, 0)
    o += C(32, 28, 4, "#ffd060", 1.6)
    return o


def d_firelord_sigil():
    """(v2, step 4) the Firelord's sigil carved in Core Stone, its runes glowing (a keepsake of the Seal)"""
    o = E(32, 61, 18, 3, "#000000", 0, .25)
    o += R(14, 52, 36, 8, 2, "#5a2a20", 2.4)
    o += P("M 18 52 L 18 20 Q 32 8 46 20 L 46 52 Z", "#7c2c1e", 2.6)
    o += C(32, 30, 10, "none", 2.4, .9).replace(INK, "#ff8a2a")
    o += L("M 32 22 L 32 38 M 25 26 L 39 34 M 39 26 L 25 34", "#ffc040", 2.2, .9)
    o += C(32, 30, 2.4, GLOW2, 0)
    return o


def d_slot():
    return ('<rect x="10" y="44" width="44" height="16" rx="4" fill="#ffffff" fill-opacity=".12" stroke="#ffffff" '
            'stroke-opacity=".55" stroke-width="2" stroke-dasharray="5 4"/>')


CAMP_FN = {"tent": b_tent, "cabin": b_cabin, "lodge": b_lodge, "furnace_clay": b_furnace_clay,
           "furnace_brick": b_furnace_brick, "forge": b_forge, "kiln": b_kiln, "kiln2": b_kiln2, "bench": b_bench,
           "bench2": b_bench2, "plot": b_plot, "campfire": b_campfire, "mouth": b_mouth,
           "deep_anvil": b_deep_anvil, "assay": b_assay, "assay2": b_assay2, "assay3": b_assay3, "cabinet": J.b_cabinet}
CAMP_FN.update(TW.TOWN_FN)
DECOR_FN = {"lamp_post": d_lamp_post, "brick_path": d_brick_path, "flagstone_path": d_flagstone_path,
            "cart_planter": d_cart_planter, "anvil": d_anvil, "kobold_statue": d_kobold_statue,
            "titan_pillar": d_titan_pillar, "flower_bed": d_flower_bed, "fish_pond": d_fish_pond,
            "plinth": d_plinth, "slot": d_slot, "ember_brazier": d_ember_brazier, "firelord_sigil": d_firelord_sigil,
            "display_case": J.d_display_case, "grand_case": J.d_grand_case, "curio_stand": J.d_curio_stand}


def camp_art(work, out):
    big = render({"camp_" + k: CAMP_FN[k]() for k in CAMP_ART if k in CAMP_FN}, 128, 128, work)
    big.update(gilly_cells(work))
    im = Image.new("RGBA", (512, 128 * CAMP_ROWS), (0, 0, 0, 0))
    for i, k in enumerate(CAMP_ART):
        im.paste(big["camp_" + k], ((i % 4) * 128, (i // 4) * 128))
    write_tga(im, os.path.join(out, "camp_build.tga"))
    small = render({"decor_" + k: DECOR_FN[k]() for k in DECOR_ART}, 64, 64, work)
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    for i, k in enumerate(DECOR_ART):
        im.paste(small["decor_" + k], ((i % 4) * 64, (i // 4) * 64))
    write_tga(im, os.path.join(out, "decor.tga"))
    return 2


NEW_PROPS = {"candle": p_candle, "lantern": p_lantern, "tent": p_tent, "signpost": p_signpost,
             "lampglow": p_lampglow, "pin": p_pin, "marker": p_marker, "street": TW.p_street}


# ---------------------------------------------------------------- the old art, from the tag
def old_image(path):
    data = subprocess.check_output(["git", "-C", ROOT, "show", "%s:%s" % (TAG, path)])
    return Image.open(io.BytesIO(data)).convert("RGBA")


def sky_without_mouth():
    """(v2, steps 8 and 10 review) the old Deepdelve sky without the mine mouth painted in its middle. The playfield stretches
    the sky across the screen without scrolling it, so a painted mouth stood at the screen's centre wherever the camera went
    (the town west of the camp stood inside it). The mouth is drawn once at the mouth's column instead (camp_build's
    "mouth", UI_Mine.lua). Where the arch was: the sky's own colour for each row, and the green hill behind it carried on
    from the valley at its left up to the hilltop at its right (a smooth curve from the hill's own edge)."""
    im = old_image("Art/deepdelve/sky.tga")
    px = im.load()
    x0, x1, y0 = 146, 386, 46
    # the hill's edge: from (156, 90) on the left, rising as steeply as it does there, easing to the hilltop's 79 on the right
    xa, ya, yb, k = 156.0, 90.0, 79.0, 0.42 / 11.0

    def top(x):
        if x <= xa:
            return ya - (x - xa) * 0.42
        return yb + (ya - yb) * math.exp(-(x - xa) * k)
    for y in range(y0, im.size[1]):
        sky = px[0, min(y, 108)]
        hill = px[384, max(y, 80)]
        for x in range(x0, x1):
            # how much of the pixel is under the hill's edge (4 x 4 samples)
            n = 0
            for i in range(4):
                yt = top(x + (i + 0.5) / 4)
                for j in range(4):
                    if y + (j + 0.5) / 4 >= yt:
                        n += 1
            a = n / 16.0
            px[x, y] = tuple(int(round(sky[k] * (1 - a) + hill[k] * a)) for k in range(3)) + (255,)
    return im


def firelord():
    """(v2, step 4) the Firelord's Seal: the old ragnaros.tga's first frame (256 x 256), asleep. His burning eyes are
    covered with the rock of his face and drawn shut as two soft arcs, the glow behind him dimmed a little."""
    from PIL import ImageDraw
    S = 4
    im = old_image("Art/deepdelve/ragnaros.tga").crop((0, 0, 256, 256))
    big = im.resize((256 * S, 256 * S), Image.LANCZOS)
    d = ImageDraw.Draw(big)
    face, ink, ember = (74, 30, 20, 255), (24, 10, 8, 255), (255, 176, 64, 255)
    for x in (112, 144):
        d.ellipse(((x - 12) * S, (102 - 8) * S, (x + 12) * S, (102 + 8) * S), fill=face)
        # a closed eye: a lid line curving down, with a warm glow under it
        d.arc(((x - 9) * S, (96) * S, (x + 9) * S, (106) * S), 20, 160, fill=ink, width=int(3.2 * S))
        d.arc(((x - 8) * S, (97) * S, (x + 8) * S, (105) * S), 30, 150, fill=ember, width=int(1.4 * S))
    return big.resize((256, 256), Image.LANCZOS)


def cell_of(layout, key, v):
    i = 0
    for k, n in layout:
        if k == key:
            return i + min(v, n - 1)
        i += n
    return None


def render(svgs, w, h, work):
    """renders {name: svg body} at w x h; returns {name: Image}"""
    d = os.path.join(work, "r%dx%d" % (w, h))
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    for name, body in svgs.items():
        open(os.path.join(d, name + ".svg"), "w").write(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d">%s</svg>' % (w, h, body))
    env = dict(os.environ)
    env.setdefault("NODE_PATH", "/opt/node22/lib/node_modules")
    subprocess.check_call(["node", os.path.join(HERE, "render_svg.js"), d, str(w), str(h)], env=env)
    return {name: Image.open(os.path.join(d, name + ".png")).convert("RGBA") for name in svgs}


def ring_sheet():
    """the 16 frames of the dig ring (256 x 256)"""
    from PIL import ImageDraw
    S = 4
    sheet = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    for k in range(16):
        im = Image.new("RGBA", (64 * S, 64 * S), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        c = 32 * S
        ro, ri = 29 * S, 23 * S
        box_o = (c - ro, c - ro, c + ro, c + ro)
        box_i = (c - ri, c - ri, c + ri, c + ri)
        # ink outline, then the dark track
        d.ellipse((c - ro - S, c - ro - S, c + ro + S, c + ro + S), fill=(24, 16, 12, 235))
        d.ellipse(box_o, fill=(58, 44, 34, 225))
        if k > 0:
            end = -90 + 360 * k / 15
            d.pieslice(box_o, -90, end, fill=(236, 178, 62, 255))
            # a lighter inner edge on the filled part
            mid = (c - (ro - 2 * S), c - (ro - 2 * S), c + (ro - 2 * S), c + (ro - 2 * S))
            d.pieslice(mid, -90, end, fill=(255, 216, 112, 255))
            d.pieslice((c - ri - 2 * S, c - ri - 2 * S, c + ri + 2 * S, c + ri + 2 * S), -90, end, fill=(236, 178, 62, 255))
        # the hole, with its own ink edge
        d.ellipse((c - ri - S, c - ri - S, c + ri + S, c + ri + S), fill=(24, 16, 12, 235))
        d.ellipse(box_i, fill=(0, 0, 0, 0))
        tile = im.resize((64, 64), Image.LANCZOS)
        sheet.paste(tile, ((k % 4) * 64, (k // 4) * 64))
    return sheet


# ---------------------------------------------------------------- (v2, step 5) the Deeps' themes, recoloured
# theme: (source layer, theme ore cell from (atlas, key), carry ore, gem source (atlas, key) or "crystal", rock palette
# base/dark/light, ore and gem colour). Keep in step with MN.DEEP_THEMES and UM.ATLAS[10..14].
DEEP_THEMES = [
    ("obsidian", 6, ("old6", "o_obsidian"), "o_darkiron", (6, "g_sapphire"), ("#2c2337", "#17121d", "#4a3d5a"), "#9a6cff"),
    ("crystal", 5, (5, "o_truesilver"), "o_thorium", "crystal", ("#566c94", "#3b4a6c", "#8299c4"), "#8fe4ff"),
    ("titan", 4, (4, "o_gold"), "o_darkiron", (7, "g_diamond"), ("#8b8467", "#655f49", "#b0aa8a"), "#ffe28a"),
    ("earthen", 3, (3, "o_silver"), "o_thorium", (4, "g_jade"), ("#66703f", "#495229", "#8c975d"), "#59e08c"),
    ("rift", 7, (7, "o_thorium"), "o_darkiron", (3, "g_moonstone"), ("#5b2d70", "#3b1b4b", "#8048a0"), "#dfe6ff"),
]
CARRY_FROM = {"o_darkiron": 7, "o_thorium": 6}


def deep_layout(key, carry):
    return [("d_" + key, 4), ("o_" + key, 2), (carry, 2), ("g_" + key, 1), ("chest", 1), ("s_coal", 2)]


def hexrgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def recolour(tile, src_pal, dst_pal, accent=None, near=70):
    """pixels near the source rock's colours go onto the theme's rock colours by their lightness; with accent, the
    other pixels (ore, gem) turn to the accent's hue, keeping their own lightness"""
    import numpy as np
    a = np.asarray(tile.convert("RGBA")).astype(np.float32)
    rgb, al = a[..., :3], a[..., 3:]
    src = np.array([hexrgb(c) for c in src_pal], np.float32)
    dst = np.array([hexrgb(c) for c in dst_pal], np.float32)
    d = np.min(np.stack([np.linalg.norm(rgb - c, axis=-1) for c in src]), axis=0)
    lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    sl = src @ np.array([0.299, 0.587, 0.114], np.float32)
    lo, mid, hi = sl[1], sl[0], sl[2]
    # lightness -> the theme's dark, base, light (piecewise, past the ends straight on)
    t1 = np.clip((lum - lo) / max(1e-3, mid - lo), -0.5, 1.0)
    t2 = np.clip((lum - mid) / max(1e-3, hi - mid), 0.0, 1.6)
    under = lum < mid
    rock = np.where(under[..., None], dst[1] + (dst[0] - dst[1]) * t1[..., None], dst[0] + (dst[2] - dst[0]) * t2[..., None])
    w = np.clip(1.0 - (d - near * 0.6) / (near * 0.4), 0.0, 1.0)[..., None]
    out = rgb * (1 - w) + rock * w
    if accent is not None:
        ac = np.array(hexrgb(accent), np.float32)
        al_ = (ac @ np.array([0.299, 0.587, 0.114], np.float32))
        tinted = np.clip(ac * (lum[..., None] / max(1.0, al_)) * 1.05, 0, 255)
        out = out * w + tinted * (1 - w)
    out = np.concatenate([np.clip(out, 0, 255), al], axis=-1).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def wall_recolour(im, dst_pal):
    """a back wall in the theme's rock colours, by its lightness (darker than the rock, as the walls are)"""
    import numpy as np
    a = np.asarray(im.convert("RGBA")).astype(np.float32)
    lum = a[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32)
    dst = np.array([hexrgb(c) for c in dst_pal], np.float32)
    t = np.clip(lum / 255.0, 0, 1)[..., None]
    col = np.where(t < 0.5, dst[1] * 0.55 + (dst[0] - dst[1] * 0.55) * (t / 0.5), dst[0] + (dst[2] - dst[0]) * ((t - 0.5) / 0.5))
    out = np.concatenate([np.clip(col, 0, 255), a[..., 3:]], axis=-1).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def deeps_art(out):
    mine = lambda name: Image.open(os.path.join(out, name + ".tga")).convert("RGBA")
    n = 0
    for t, (key, srcL, ore_from, carry, gem_from, pal, accent) in enumerate(DEEP_THEMES, 1):
        src = mine("tiles_%d" % srcL)
        src_pal = ROCK[LAYER_ROCK[srcL]]

        def cell(atlas, k, v):
            if atlas == "old6":
                im, lay = old_image("Art/deepdelve/tiles_6.tga"), OLD_ATLAS[6]
            else:
                im, lay = mine("tiles_%d" % atlas), ATLAS[atlas]
            i = cell_of(lay, k, v)
            assert i is not None, (atlas, k)
            x, y = (i % 8) * 64, (i // 8) * 64
            return im.crop((x, y, x + 64, y + 64)), ROCK[LAYER_ROCK[6 if atlas == "old6" else atlas]]

        sheet = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
        i = 0
        for k, count in deep_layout(key, carry):
            for v in range(count):
                if k == "d_" + key:
                    tile, sp = cell(srcL, LAYER_ROCK[srcL], v)
                    tile = recolour(tile, sp, pal)
                elif k == "o_" + key:
                    tile, sp = cell(ore_from[0], ore_from[1], v)
                    tile = recolour(tile, sp, pal, accent)
                elif k == carry:
                    tile, sp = cell(CARRY_FROM[carry], carry, v)
                    tile = recolour(tile, sp, pal, near=95)
                elif k == "g_" + key:
                    if gem_from == "crystal":
                        rock, sp = cell(srcL, LAYER_ROCK[srcL], 0)
                        tile = recolour(rock, sp, pal)
                        gem = old_image("Art/deepdelve/crystal.tga")
                        tile.alpha_composite(gem)
                    else:
                        tile, sp = cell(gem_from[0], gem_from[1], 0)
                        tile = recolour(tile, sp, pal, accent)
                elif k == "chest":
                    tile, sp = cell(srcL, "chest", 0)
                    tile = recolour(tile, sp, pal)
                else:   # the Coal seam
                    lay = srcL if cell_of(ATLAS[srcL], "s_coal", 0) is not None else 9
                    tile, sp = cell(lay, "s_coal", v)
                    tile = recolour(tile, sp, pal)
                sheet.paste(tile, ((i % 8) * 64, (i // 8) * 64))
                i += 1
        write_tga(sheet, os.path.join(out, "tiles_d%d.tga" % t))
        n += 1
    # (1.9.1) the Deeps' walls are drawn with the backdrop now (tools/mine_backdrop_art.py, --backdrop)
    return n


def journal_art(work, out):
    """(v2, step 7) the Claim Journal's art (tools/mine_journal_art.py), and its pieces pasted into camp_build.tga and
    decor.tga as they are"""
    curios, wonders = J.journal_data()
    svgs = {"c%03d" % i: J.curio_svg(shape, a, b, mark) for i, (_, shape, a, b, mark) in enumerate(curios)}
    extra = {"c168": J.journal_book(), "c169": J.lore_page(), "c170": J.old_curio(), "c171": J.stand()}
    svgs.update(extra)
    drawn = render(svgs, 64, 64, work)
    sheet = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    for name, im in drawn.items():
        i = int(name[1:])
        sheet.paste(im, ((i % 16) * 64, (i // 16) * 64))
    # the Wonders: big (32 px a cell) into wonders.tga, and a square picture of each into curios.tga
    big = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    for p, (_, w, h) in enumerate(wonders):
        im = render({"w%02d" % p: J.wonder_svg(p, w, h)}, 32 * w, 32 * h, work)["w%02d" % p]
        big.paste(im, ((p % 3) * 160, (p // 3) * 96))
        k = 60 / max(im.size)
        th = im.resize((max(1, int(im.size[0] * k)), max(1, int(im.size[1] * k))), Image.LANCZOS)
        i = 172 + p
        sheet.paste(th, ((i % 16) * 64 + (64 - th.size[0]) // 2, (i // 16) * 64 + (64 - th.size[1]) // 2), th)
    write_tga(sheet, os.path.join(out, "curios.tga"))
    write_tga(big, os.path.join(out, "wonders.tga"))
    write_tga(drawn["c170"], os.path.join(out, "old_curio.tga"))
    # the cabinet into camp_build.tga, the cases and the stand into decor.tga
    camp = Image.open(os.path.join(out, "camp_build.tga")).convert("RGBA")
    i = CAMP_ART.index("cabinet")
    camp.paste(render({"camp_cabinet": J.b_cabinet()}, 128, 128, work)["camp_cabinet"], ((i % 4) * 128, (i // 4) * 128))
    write_tga(camp, os.path.join(out, "camp_build.tga"))
    decor = Image.open(os.path.join(out, "decor.tga")).convert("RGBA")
    new = {k: DECOR_FN[k]() for k in ("display_case", "grand_case", "curio_stand")}
    small = render({"decor_" + k: v for k, v in new.items()}, 64, 64, work)
    for k in new:
        i = DECOR_ART.index(k)
        decor.paste(small["decor_" + k], ((i % 4) * 64, (i // 4) * 64))
    write_tga(decor, os.path.join(out, "decor.tga"))
    return 5


def cartstop_tile(work):
    """(v2, step 8) a Cart Stop: the old Deepdelve ore cart on its rail (tag pre-removal-180, props.tga), with a new stop
    sign beside it"""
    oldp = old_image("Art/deepdelve/props.tga")
    src = OLD_PROPS.index("cart")
    cart = oldp.crop(((src % 4) * 64, (src // 4) * 64, (src % 4) * 64 + 64, (src // 4) * 64 + 64))
    sign = render({"stopsign": TW.p_stopsign()}, 64, 64, work)["stopsign"]
    tile = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    tile.alpha_composite(sign)
    small = cart.resize((54, 54), Image.LANCZOS)
    tile.alpha_composite(small, (10, 10))
    return tile


def town_art(work, out):
    """(v2, steps 8 and 10) only the town's art, onto the files as they are: its eight pieces into camp_build.tga after the
    cabinet, and the cart track, the Cart Stop and the cobbled street into props.tga"""
    camp = Image.open(os.path.join(out, "camp_build.tga")).convert("RGBA")
    big = render({"camp_" + k: CAMP_FN[k]() for k in TW.TOWN_ART}, 128, 128, work)
    for k in TW.TOWN_ART:
        j = CAMP_ART.index(k)
        camp.paste(big["camp_" + k], ((j % 4) * 128, (j // 4) * 128))
    write_tga(camp, os.path.join(out, "camp_build.tga"))
    props = Image.open(os.path.join(out, "props.tga")).convert("RGBA")
    oldp = old_image("Art/deepdelve/props.tga")
    src = OLD_PROPS.index("rail")
    tiles = {"rail": oldp.crop(((src % 4) * 64, (src // 4) * 64, (src % 4) * 64 + 64, (src // 4) * 64 + 64)),
             "cartstop": cartstop_tile(work), "street": render({"street": TW.p_street()}, 64, 64, work)["street"]}
    for k, tile in tiles.items():
        i = PROPS.index(k)
        props.paste(tile, ((i % 4) * 64, (i // 4) * 64))
    write_tga(props, os.path.join(out, "props.tga"))
    return 2


def gilly_cells(work):
    """(1.9.1) Gilly's stall (the cartoon cat drawn by tools/catrender.py) and the purse bubble: {"camp_gilly", "camp_purse"}"""
    from make_mine_showcase import cat_sprite
    cells = {"camp_gilly": GL.gilly_cell(render, cat_sprite, TW.b_stall(), work)}
    cells["camp_purse"] = render({"camp_purse": GL.b_purse()}, 128, 128, work)["camp_purse"]
    # (M4) the diggers' cart beside her stall, and the heap of their haul over it
    cells["camp_digcart"] = GL.digcart_cell(render, cat_sprite, work)
    cells["camp_dighaul"] = render({"camp_dighaul": GL.b_haul()}, 128, 128, work)["camp_dighaul"]
    return cells


def gilly_art(work, out):
    """(1.9.1) only Gilly's cells (her stall, the purse, (M4) the diggers' cart and its heap), onto camp_build.tga as it is"""
    camp = Image.open(os.path.join(out, "camp_build.tga")).convert("RGBA")
    for k, im in gilly_cells(work).items():
        j = CAMP_ART.index(k[len("camp_"):])
        camp.paste(im, ((j % 4) * 128, (j // 4) * 128))
    write_tga(camp, os.path.join(out, "camp_build.tga"))
    return 1


def backdrop_art(out):
    """(1.9.1) the scrolling background: the walls, the far layers, the surface strips and the decor (tools/mine_backdrop_art.py)"""
    import mine_backdrop_art as BD
    n = 0
    for name, im in BD.all_art().items():
        w, h = im.size
        assert w & (w - 1) == 0 and h & (h - 1) == 0, name + " is not a power of two"
        write_tga(im, os.path.join(out, name + ".tga"))
        n += 1
    return n


def ladders_art(out):
    """(1.9.1, M7) ladders.tga: the ladder each crafting profession makes (tools/mine_ladder_art.py)"""
    import mine_ladder_art as LA
    sheet = LA.ladders_sheet()
    LA.seam_check(sheet)
    write_tga(sheet, os.path.join(out, "ladders.tga"))
    return 1


def main():
    if "--ladders" in sys.argv:
        print("mine art:", ladders_art(os.path.join(ROOT, "Art", "mine")), "ladders file")
        return
    if "--gilly" in sys.argv:
        out = os.path.join(ROOT, "Art", "mine")
        print("mine art:", gilly_art(tempfile.mkdtemp(), out), "Gilly file")
        return
    if "--town" in sys.argv:
        out = os.path.join(ROOT, "Art", "mine")
        print("mine art:", town_art(tempfile.mkdtemp(), out), "town files")
        return
    if "--journal" in sys.argv:
        out = os.path.join(ROOT, "Art", "mine")
        print("mine art:", journal_art(tempfile.mkdtemp(), out), "Claim Journal files")
        return
    if "--deeps" in sys.argv:
        out = os.path.join(ROOT, "Art", "mine")
        print("mine art:", deeps_art(out), "Deep files")
        return
    if "--ladder" in sys.argv:
        out = os.path.join(ROOT, "Art", "mine")
        print("mine art:", ladder_art(tempfile.mkdtemp(), out), "Pick Ladder files")
        return
    if "--sky" in sys.argv:
        write_tga(sky_without_mouth(), os.path.join(ROOT, "Art", "mine", "sky.tga"))
        print("mine art: sky.tga")
        return
    if "--backdrop" in sys.argv:
        print("mine art:", backdrop_art(os.path.join(ROOT, "Art", "mine")), "backdrop files")
        return
    if "--ring" in sys.argv:
        out = os.path.join(ROOT, "Art", "mine")
        write_tga(ring_sheet(), os.path.join(out, "dig_ring.tga"))
        print("mine art: dig_ring.tga")
        return
    work = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
    out = os.path.join(ROOT, "Art", "mine")
    os.makedirs(out, exist_ok=True)
    n = 0
    # the new cells, drawn once
    fresh = {}
    for layer, cells in ATLAS.items():
        for key, count in cells:
            for v in range(count):
                if key in SEAM:
                    fresh["%d_%s_%d" % (layer, key, v)] = seam_tile(layer, key, v)
                elif key == "fill":
                    fresh["%d_%s_%d" % (layer, key, v)] = fill_tile(v)
    for name, fn in NEW_PROPS.items():
        fresh["prop_" + name] = fn()
    drawn = render(fresh, 64, 64, work)
    # the atlases: old cells copied, new ones pasted
    olds = {}
    for layer, cells in ATLAS.items():
        old = old_image("Art/deepdelve/tiles_%d.tga" % layer)
        im = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
        i = 0
        for key, count in cells:
            for v in range(count):
                name = "%d_%s_%d" % (layer, key, v)
                if name in drawn:
                    tile = drawn[name]
                else:
                    ol, ok = OLD_FROM.get((layer, key), (layer, key))
                    src = cell_of(OLD_ATLAS[ol], ok, v)
                    assert src is not None, "no old cell for %s in layer %d" % (key, layer)
                    x, y = (src % 8) * 64, (src // 8) * 64
                    tile = (olds.setdefault(ol, old_image("Art/deepdelve/tiles_%d.tga" % ol)) if ol != layer else old).crop((x, y, x + 64, y + 64))
                im.paste(tile, ((i % 8) * 64, (i // 8) * 64))
                i += 1
        assert i <= 64, "layer %d atlas overflows" % layer
        write_tga(im, os.path.join(out, "tiles_%d.tga" % layer))
        n += 1
    # props
    oldp = old_image("Art/deepdelve/props.tga")
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    for i, name in enumerate(PROPS):
        if name == "cartstop":
            tile = cartstop_tile(work)
        elif name in NEW_PROPS:
            tile = drawn["prop_" + name]
        else:
            src = OLD_PROPS.index(name)
            x, y = (src % 4) * 64, (src // 4) * 64
            tile = oldp.crop((x, y, x + 64, y + 64))
        im.paste(tile, ((i % 4) * 64, (i // 4) * 64))
    write_tga(im, os.path.join(out, "props.tga"))
    n += 1
    # the camp (M3): its buildings by level and its decor; the camp picture is drawn from them over the sky
    n += camp_art(work, out)
    # (1.9.1, M7) the ladders each crafting profession makes
    n += ladders_art(out)
    for path, name in COPY:
        write_tga(old_image(path), os.path.join(out, name + ".tga"))
        n += 1
    write_tga(sky_without_mouth(), os.path.join(out, "sky.tga"))
    n += 1
    write_tga(ring_sheet(), os.path.join(out, "dig_ring.tga"))
    n += 1
    write_tga(firelord(), os.path.join(out, "firelord.tga"))
    n += 1
    n += pick_finish_art(out)
    n += deeps_art(out)
    n += journal_art(work, out)
    n += backdrop_art(out)
    print("mine art:", n, "files in", out)


if __name__ == "__main__":
    main()
