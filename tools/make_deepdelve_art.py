"""Deepdelve art, pass 1 (UI_Deepdelve.lua, UI_DeepdelvePanel.lua, UI_DeepdelveHub.lua): the block atlases of the upper mines
(Elwynn Topsoil, the Fargodeep Copper Seams, the Flooded Deadmines and Silver Stream Mine), their back
walls, the props atlas (ladder, mine cart, lift cage, shaft wall, bedrock, plain tinted blocks for the
deeper biomes until their own pass, the hover frame, path dots, the ore glint, the record dash), the
crack stages, the HUD icons, the candle helmet, the pickaxe (a wooden handle and a pale head the game
tints by tier), the side panel, the depth gauge, the sign, the sky over the mine and the Hub's surface
at the Fargodeep Mine. Pass 2 (milestone M3, UI_DeepdelveWorld.lua): Uldaman's slate and the Cauldron's basalt
(tiles_5, tiles_6, their Titan-carved and slag walls), the hazard blocks of each rock (cracked, dripping, firedamp,
hot crust), liquid.tga (water, lava, gas) and creatures.tga (kobolds, Geomancers, bats, Shadowforge and Dark Iron
dwarves, Lava Spawn, the hammer, the candle). Same flat sticker style with dark outlines (INK) as the Casino and the cat.
Drawn as SVG, rendered by tools/render_svg.js (headless Chromium) and written as .tga by PIL.
usage: python3 tools/make_deepdelve_art.py [work_dir] [names...] -> Art/deepdelve/<name>.tga
(pass names to draw only those, such as tiles_5 creatures)

ATLAS below is the block layout of each tiles_<biome>.tga (8 x 8 cells of 64 px, read left to right,
top to bottom). UI_Deepdelve.lua's UD.ATLAS lists the same; tools/tests/test_deepdelve_ui.py checks
that they match.
"""
import math, os, random, shutil, subprocess, sys, tempfile
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_art import write_tga
from make_casino_art import P, L, C, E, R, shine, star, INK, GOLD, GOLD2

# ---------------------------------------------------------------- the block layout (keep in step with UD.ATLAS)
# per biome: (block key, variants) in cell order
ATLAS = {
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
    # (M7) the deep halls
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
# liquid.tga (512 x 128, 8 x 2 cells of 64 px): two frames each of water, the water's top, lava, the
# lava's top, then gas; UD.LIQUID in UI_Deepdelve.lua names the first cell of each
LIQUID = ["water", "water", "waterTop", "waterTop", "lava", "lava", "lavaTop", "lavaTop", "gas", "gas"]
# creatures.tga (512 x 512 since M8, 8 x 8 cells of 64 px): two frames of each creature (DD.MOBS[key].frame),
# then the hammer, the Kobold Candle, the knockout stars and the Geomancer's swirl (DD.MOB_ART)
CREATURES = ["kobold", "kobold", "geomancer", "geomancer", "bat", "bat", "ambusher", "ambusher",
             "taskmaster", "taskmaster", "lavaspawn", "lavaspawn", "hammer", "candle", "stars", "swirl",
             # (M7, 512 x 256: rows 3 and 4) the deep halls, then the Demolitionist's charge and the Lava Elemental's fire
             "anvilrage", "anvilrage", "demolitionist", "demolitionist", "fireguard", "fireguard", "lavaelem", "lavaelem",
             "surger", "surger", "firesworn", "firesworn", "giant", "giant", "charge", "flame",
             # (M8, 512 x 512: row 5) Ragnaros's Sons of Flame
             "sonflame", "sonflame"]
# the props atlas (props.tga, 4 x 4 cells of 64 px); UD.PROPS lists the same names
PROPS = ["ladder", "cart", "cage", "shaft", "bedrock", "rock", "ore", "gem",
         "sulfuron", "rail", "hover", "dot", "glint", "dash", "warn", "loot"]
# the HUD icons (hud.tga, 8 x 2 cells of 32 px); UD.HUD lists the same names
HUD = ["paw", "pawEmpty", "lantern", "ladder", "cart", "lockbox", "glimmer", "pouch",
       "cat", "record", "rope", "clock", "skull", "star", "arrow", "lift"]

# rock colours: base, dark, light
ROCK = {
    "dirt": ("#8d5c35", "#6a4126", "#ab7a4c"),
    "roots": ("#8a5a34", "#664024", "#a7764a"),
    "clay": ("#b46a4a", "#8e4f36", "#d08766"),
    "gravel": ("#9a9389", "#77716a", "#bdb6ab"),
    "grass": ("#8d5c35", "#6a4126", "#ab7a4c"),
    "sandstone": ("#d5a35a", "#ad7d3c", "#ecc485"),
    "stone": ("#8a8d95", "#696c75", "#aaaeb6"),
    "granite": ("#6c7c93", "#52607a", "#8d9db4"),
    "slate": ("#9c5a44", "#784133", "#bb7a60"),
    "basalt": ("#45424a", "#2f2d33", "#5d5962"),
    "magma": ("#6e2e1c", "#4d1d12", "#8e4428"),
    "blackrock": ("#3d3236", "#282023", "#56474d"),
    "corerock": ("#7c2c1e", "#571b12", "#a03e28"),
}
BIOME_ROCK = {1: "dirt", 2: "sandstone", 3: "stone", 4: "granite", 5: "slate", 6: "basalt", 7: "blackrock", 8: "magma", 9: "corerock"}
# ore nuggets: fill, highlight
ORE = {
    "o_copper": ("#e07f37", "#ffb878"),
    "o_tin": ("#c3c8c2", "#f1f4ef"),
    "o_silver": ("#d9e2ee", "#ffffff"),
    "o_iron": ("#a0644f", "#d39b82"),
    "o_gold": ("#ffcc33", "#fff3a6"),
    "o_mithril": ("#7fd8cb", "#e0fff9"),
    "o_truesilver": ("#d4e2ff", "#ffffff"),
    "o_thorium": ("#5fc56a", "#c8f7b6"),
    "o_arcane": ("#b07cff", "#f0e0ff"),
    "o_obsidian": ("#2c2338", "#9c88c4"),
    "o_darkiron": ("#7a3a38", "#ff9a7a"),
    "o_elementium": ("#3ab4ff", "#e4f8ff"),
    "o_sulfuron": ("#ff9a1c", "#fff2a0"),
}
GEM = {
    "g_malachite": ("#25b86a", "#8af0b8"),
    "g_tigerseye": ("#ee9a26", "#ffd38a"),
    "g_shadowgem": ("#8445cf", "#c9a2ff"),
    "g_mossagate": ("#68a656", "#bfe6a8"),
    "g_moonstone": ("#cbd6ff", "#ffffff"),
    "g_jade": ("#33c788", "#a8f5d2"),
    "g_citrine": ("#ffcf30", "#fff4b0"),
    "g_aquamarine": ("#5fd8f0", "#d4fbff"),
    "g_opal": ("#ffb27a", "#fff1dc"),
    "g_emerald": ("#2fe070", "#b6ffd2"),
    "g_sapphire": ("#3c6cff", "#bccfff"),
    "g_diamond": ("#e6f2ff", "#ffffff"),
}
# rare nodes (M4): a find for the cat's Bag in a pocket with a gold rim, so it stands out in the light
RARE = {
    "r_blackdiamond": ("#3a3a4c", "#b8b8d8"),
    "r_starruby": ("#ff3355", "#ffc2cc"),
    "r_bloodmountain": ("#b0101c", "#ff8a8a"),
}
WOOD, WOOD2, WOOD3 = "#b97a45", "#d39558", "#8a5634"
IRON, IRON2 = "#7d8592", "#a9b1bd"


def grad(gid, stops, kind="radialGradient", extra=""):
    s = "".join('<stop offset="%s" stop-color="%s" stop-opacity="%s"/>' % st for st in stops)
    return '<defs><%s id="%s" %s>%s</%s></defs>' % (kind, gid, extra, s, kind)


def lin(gid, stops, x1=0, y1=0, x2=0, y2=1):
    return grad(gid, stops, "linearGradient", 'x1="%s" y1="%s" x2="%s" y2="%s"' % (x1, y1, x2, y2))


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


# ---------------------------------------------------------------- one 64 px block
def block_base(key, rng):
    """the rock body: a square chunk with a soft bevel and a thin dark seam all round"""
    base, dark, light = ROCK[key]
    o = R(0, 0, 64, 64, 0, base, 0)
    o += P("M 0 0 L 64 0 L 60 4 L 4 4 L 4 60 L 0 64 Z", light, 0, .55)
    o += P("M 64 64 L 0 64 L 4 60 L 60 60 L 60 4 L 64 0 Z", dark, 0, .6)
    o += R(1, 1, 62, 62, 7, "none", 2, .28)
    return o


def details(key, rng):
    base, dark, light = ROCK[key]
    o = ""
    if key in ("dirt", "roots", "grass"):
        for _ in range(7):
            x, y = rng.uniform(8, 56), rng.uniform(10, 56)
            o += E(x, y, rng.uniform(2, 4.5), rng.uniform(1.5, 3), rng.choice((dark, light)), 0, .8)
        for _ in range(2):
            x, y = rng.uniform(12, 52), rng.uniform(14, 52)
            o += P(blob(x, y, rng.uniform(4, 6), rng), "#9b8a78", 1.6)
        if key == "roots":
            for _ in range(2):
                x0, y0 = rng.uniform(4, 30), rng.uniform(8, 20)
                d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f T %.1f %.1f" % (x0, y0, x0 + 18, y0 + rng.uniform(4, 16), x0 + 24,
                                                                     y0 + 22, x0 + 30, rng.uniform(46, 60))
                o += L(d, INK, 5.2, .9) + L(d, "#d8b07a", 3)
            o += E(rng.uniform(40, 52), rng.uniform(44, 52), 5, 2.5, "#ff9fb2", 1.6)   # a worm
        if key == "grass":
            o += P("M 0 0 L 64 0 L 64 16 Q 56 22 48 17 Q 40 24 32 18 Q 24 24 16 17 Q 8 23 0 17 Z", "#5fb33a", 0)
            o += L("M 0 17 Q 8 23 16 17 Q 24 24 32 18 Q 40 24 48 17 Q 56 22 64 16", INK, 2.4, .7)
            o += P("M 0 0 L 64 0 L 64 6 L 0 6 Z", "#8ad65a", 0, .9)
            for x in range(4, 64, 9):
                h = rng.uniform(6, 11)
                o += L("M %.1f 12 L %.1f %.1f" % (x, x + rng.uniform(-3, 3), 12 - h), "#3f8f2a", 2.2)
            if rng.random() < 0.7:
                fx = rng.uniform(14, 50)
                o += C(fx, 7, 3, "#ffe36a", 1.4) + C(fx, 7, 1.2, "#ff9d3a", 0)
    elif key == "clay":
        for y in (16, 30, 44):
            yy = y + rng.uniform(-3, 3)
            o += L("M 4 %.1f Q 22 %.1f 34 %.1f T 60 %.1f" % (yy, yy - 4, yy, yy + 1), dark, 2.4, .65)
            o += L("M 6 %.1f Q 24 %.1f 36 %.1f T 58 %.1f" % (yy + 3, yy - 1, yy + 3, yy + 4), light, 1.6, .5)
    elif key == "gravel":
        stones = [(14, 16), (34, 12), (52, 18), (22, 32), (44, 34), (12, 50), (32, 50), (52, 50)]
        for x, y in stones:
            x, y = x + rng.uniform(-3, 3), y + rng.uniform(-3, 3)
            col = rng.choice(("#a9a297", "#8d877e", "#b8b1a6"))
            o += P(blob(x, y, rng.uniform(7, 9), rng), col, 1.8) + shine(x - 2, y - 3, 2.6, 1.4, -30, .55)
    elif key == "sandstone":
        for y in (14, 27, 40, 53):
            yy = y + rng.uniform(-2, 2)
            o += L("M 2 %.1f Q 20 %.1f 32 %.1f T 62 %.1f" % (yy, yy + 2.5, yy, yy - 1), dark, 2, .55)
            o += L("M 2 %.1f Q 20 %.1f 32 %.1f T 62 %.1f" % (yy + 2, yy + 4.5, yy + 2, yy + 1), light, 1.4, .55)
        for _ in range(3):
            o += C(rng.uniform(8, 56), rng.uniform(8, 56), rng.uniform(1, 2), dark, 0, .7)
    elif key == "stone":
        cx, cy = rng.uniform(26, 38), rng.uniform(26, 38)
        o += P(blob(cx, cy, rng.uniform(15, 19), rng, 8, .15), light, 2, .5)
        o += L("M %.1f %.1f L %.1f %.1f L %.1f %.1f" % (cx - 8, cy - 4, cx - 2, cy + 2, cx + 6, cy), dark, 1.8, .7)
        for _ in range(2):
            x, y = rng.uniform(8, 56), rng.uniform(8, 56)
            o += L("M %.1f %.1f l %.1f %.1f l %.1f %.1f" % (x, y, rng.uniform(-6, 6), 5, rng.uniform(-5, 5), 4), dark, 1.6, .6)
    elif key == "slate":
        # Badlands slate: flat layers with a lighter edge, tilted a little
        tilt = rng.uniform(-4, 4)
        for y in (12, 24, 36, 48):
            yy = y + rng.uniform(-2, 2)
            o += L("M 2 %.1f L 62 %.1f" % (yy, yy + tilt), dark, 2.6, .7)
            o += L("M 2 %.1f L 62 %.1f" % (yy + 2.5, yy + 2.5 + tilt), light, 1.4, .55)
        for _ in range(3):
            x, y = rng.uniform(8, 56), rng.uniform(8, 56)
            o += L("M %.1f %.1f l %.1f %.1f" % (x, y, rng.uniform(-4, 4), rng.uniform(5, 9)), dark, 1.4, .6)
    elif key == "basalt":
        # soot black basalt: rough columns with a cold grey edge and a few vent holes
        for x in (14, 32, 50):
            xx = x + rng.uniform(-2, 2)
            o += L("M %.1f 4 L %.1f 60" % (xx, xx + rng.uniform(-2, 2)), dark, 2.6, .8)
            o += L("M %.1f 4 L %.1f 60" % (xx + 2.5, xx + 2.5), light, 1.2, .45)
        for _ in range(4):
            o += C(rng.uniform(8, 56), rng.uniform(8, 56), rng.uniform(1.2, 2.4), "#1d1b20", 0, .9)
    elif key == "magma":
        # magma crust: dark cooled rock over glowing orange seams
        for _ in range(3):
            x0, y0 = rng.uniform(4, 24), rng.uniform(8, 56)
            d = "M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f" % (x0, y0, x0 + 12, y0 + rng.uniform(-8, 8), x0 + 24,
                                                                     y0 + rng.uniform(-8, 8), x0 + 38, y0 + rng.uniform(-8, 8))
            o += L(d, "#2a0d06", 5, .9) + L(d, "#ff8a2a", 2.4) + L(d, "#ffe08a", 1, .8)
    elif key == "blackrock":
        # Blackrock: hard black facets with a faint ember glint in the cracks
        for _ in range(3):
            x, y = rng.uniform(10, 54), rng.uniform(10, 54)
            d = "M %.1f %.1f L %.1f %.1f L %.1f %.1f" % (x - 10, y - 4, x, y + rng.uniform(-6, 6), x + 10, y + 3)
            o += L(d, dark, 3, .85) + L(d, "#ff6a3a", 1, .45)
        o += P(blob(rng.uniform(24, 40), rng.uniform(24, 40), rng.uniform(10, 14), rng, 6, .25), light, 1.6, .45)
        for _ in range(3):
            o += C(rng.uniform(8, 56), rng.uniform(8, 56), rng.uniform(0.8, 1.6), "#ff8a4a", 0, .7)
    elif key == "corerock":
        # core rock: deep red, veined with fire, flecks of glowing slag
        for _ in range(2):
            x0, y0 = rng.uniform(4, 20), rng.uniform(10, 54)
            d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f T %.1f %.1f" % (x0, y0, x0 + 12, y0 + rng.uniform(-10, 10), x0 + 22,
                                                                 y0 + rng.uniform(-6, 6), x0 + 42, y0 + rng.uniform(-8, 8))
            o += L(d, "#2a0805", 4.4, .9) + L(d, "#ff6a1a", 2.2) + L(d, "#ffd060", .9, .8)
        for _ in range(5):
            o += C(rng.uniform(8, 56), rng.uniform(8, 56), rng.uniform(1, 2.2), rng.choice((dark, "#ff9a3a")), 0, .8)
    elif key == "granite":
        for _ in range(18):
            o += C(rng.uniform(5, 59), rng.uniform(5, 59), rng.uniform(0.8, 2.2), rng.choice(("#2e3a4d", "#c9d4e3", "#ffffff", "#47546a")), 0, .75)
        x, y = rng.uniform(14, 40), rng.uniform(14, 40)
        o += L("M %.1f %.1f L %.1f %.1f L %.1f %.1f" % (x, y, x + 10, y + 6, x + 14, y + 18), dark, 1.8, .7)
    return o


def rock_tile(key, v):
    rng = random.Random(hash((key, v)) & 0xffffff)
    rng.seed("%s-%d" % (key, v))
    return block_base(key, rng) + details(key, rng)


def nugget(x, y, s, fill, hi, rng):
    d = blob(x, y, s, rng, 6, .28)
    return P(d, fill, 2.2) + shine(x - s * 0.3, y - s * 0.35, s * 0.35, s * 0.2, -30, .85) \
        + C(x + s * 0.35, y + s * 0.15, s * 0.12, hi, 0, .9)


def ore_tile(biome, key, v):
    rng = random.Random("%s-%s-%d" % (biome, key, v))
    rock = BIOME_ROCK[biome]
    o = block_base(rock, rng) + details(rock, rng)
    fill, hi = ORE[key]
    spots = [(20, 22, 9), (42, 18, 7), (34, 40, 10), (16, 46, 6), (50, 44, 7)] if v == 0 else \
            [(18, 18, 7), (40, 26, 10), (22, 44, 9), (48, 48, 6), (12, 32, 5)]
    for x, y, s in spots:
        o += nugget(x + rng.uniform(-2, 2), y + rng.uniform(-2, 2), s, fill, hi, rng)
    if key == "o_obsidian":
        o += L("M 14 16 L 50 50", "#ffffff", 1.4, .35)
    if key == "o_darkiron":
        o += C(32, 34, 20, "#ff5a2a", 0, .18)
    if key in ("o_elementium", "o_sulfuron"):
        o += C(32, 34, 22, ORE[key][1], 0, .2)
    if key in ("o_gold", "o_silver", "o_truesilver", "o_arcane", "o_elementium", "o_sulfuron"):
        o += P(star(4, 6, 1.6, 46 if v == 0 else 30, 12), "#ffffff", 0, .95)
    return o


def gem_tile(biome, key):
    rng = random.Random("%s-%s" % (biome, key))
    rock = BIOME_ROCK[biome]
    o = block_base(rock, rng) + details(rock, rng)
    fill, hi = GEM[key]
    o += E(32, 36, 22, 17, "#000000", 0, .28)   # the pocket
    for x, y, h, a in ((22, 44, 22, -18), (40, 44, 26, 16), (31, 46, 32, 0)):
        o += '<g transform="rotate(%s %s %s)">' % (a, x, y)
        o += P("M %s %s L %s %s L %s %s L %s %s L %s %s Z" % (x - 6, y, x - 6, y - h + 8, x, y - h, x + 6, y - h + 8, x + 6, y), fill, 2.2)
        o += P("M %s %s L %s %s L %s %s Z" % (x - 4, y - 2, x - 4, y - h + 9, x, y - h + 3), hi, 0, .8)
        o += '</g>'
    o += P(star(4, 7, 1.8, 48, 18), "#ffffff", 0, .95) + C(48, 18, 1.4, "#ffffff", 0)
    return o


def rare_tile(biome, key):
    rng = random.Random("%s-%s" % (biome, key))
    rock = BIOME_ROCK[biome]
    o = block_base(rock, rng) + details(rock, rng)
    fill, hi = RARE[key]
    o += C(32, 34, 25, "#ffd24a", 0, .22) + C(32, 34, 20, "#000000", 0, .35)   # a warm rim round the pocket
    o += R(10, 12, 44, 44, 20, "none", 3, .9, GOLD)
    # one big cut stone
    o += P("M 32 16 L 46 28 L 40 50 L 24 50 L 18 28 Z", fill, 2.4)
    o += P("M 18 28 L 46 28 L 32 16 Z", hi, 0, .55)
    o += P("M 24 50 L 32 28 L 40 50 Z", "#000000", 0, .18)
    o += L("M 18 28 L 32 50 L 46 28", hi, 1.2, .5)
    for x, y, sz in ((50, 14, 6), (12, 46, 4.5), (54, 50, 3.5)):
        o += P(star(4, sz, sz / 4, x, y), "#fff6c0", 0, .95)
    return o


# hazard blocks (M3): the biome's rock, cracked (loose), dripping (a water pocket), with firedamp (gas)
# or as a hot crust (a lava pocket). The tells are drawn in the tile; the game adds a coloured glint
# and particles in the light.
def hazard_tile(biome, key, v):
    kind, rock = key.split("_", 1)
    rng = random.Random("%s-%s-%d" % (biome, key, v))
    base, dark, light = ROCK[rock]
    o = block_base(rock, rng) + details(rock, rng)
    if kind == "loose":
        # broken into a few loose chunks with dark gaps between them, one already slipping
        cuts = ["M 4 %.1f L 30 %.1f L 60 %.1f" % (rng.uniform(20, 28), rng.uniform(26, 36), rng.uniform(18, 30)),
                "M %.1f 4 L %.1f 30 L %.1f 60" % (rng.uniform(22, 30), rng.uniform(26, 38), rng.uniform(30, 42)),
                "M 30 %.1f L 60 %.1f" % (rng.uniform(40, 48), rng.uniform(50, 58))]
        for d in cuts:
            o += L(d, "#140c07", 4.4, .85) + L(d, light, 1.2, .5)
        x, y = rng.uniform(40, 50), rng.uniform(40, 48)
        o += P(blob(x, y, 6, rng), dark, 1.8) + shine(x - 2, y - 2, 2, 1.2, -30, .5)
        o += C(rng.uniform(10, 20), 58, 2, light, 1.2) + C(rng.uniform(22, 30), 60, 1.6, light, 1.2)
    elif kind == "water":
        # a dark wet patch, blue streaks and drops at the bottom edge
        o += E(32, 40, 24, 18, "#1e3a5c", 0, .38)
        for x in (18, 32, 46):
            xx = x + rng.uniform(-3, 3)
            o += L("M %.1f 14 Q %.1f 30 %.1f 50" % (xx, xx + 3, xx - 1), "#7cc4ff", 2.6, .8)
        for x in (20, 40):
            o += P("M %d 54 Q %d 60 %d 62 Q %d 60 %d 54 Q %d 51 %d 54 Z" % (x - 3, x - 4, x, x + 4, x + 3, x, x - 3), "#8fd0ff", 1.6)
        o += shine(30, 30, 6, 2.4, -20, .45)
    elif kind == "gas":
        # a sickly green sheen and bubbles of firedamp seeping out of the cracks
        o += E(32, 32, 26, 22, "#6fe04a", 0, .28)
        for d in ("M 12 20 L 24 30 L 20 44", "M 44 12 L 40 28 L 52 40"):
            o += L(d, "#1a2a10", 3.6, .8) + L(d, "#b8ff7a", 1.4, .8)
        for x, y, r in ((22, 16, 3.4), (30, 10, 2.4), (48, 48, 3), (54, 40, 2)):
            o += C(x, y, r, "#a6ff78", 1.4, .9)
    else:
        # a hot crust: an orange glow round the edge and glowing seams
        o += R(3, 3, 58, 58, 8, "none", 5, .75, "#ff7a1a")
        o += R(6, 6, 52, 52, 6, "none", 2, .6, "#ffd060")
        for d in ("M 10 18 L 24 26 L 22 40 L 34 50", "M 54 12 L 42 26 L 50 38"):
            o += L(d, "#2a0d06", 5, .9) + L(d, "#ff8a2a", 2.6) + L(d, "#ffe08a", 1, .9)
    return o


# (M7) the Grim Guzzler keg: a fat banded barrel on its side, a brass tap and a foaming drip
def keg_tile(biome):
    rng = random.Random("%s-keg" % biome)
    rock = BIOME_ROCK[biome]
    o = block_base(rock, rng) + details(rock, rng)
    o += E(32, 54, 26, 6, "#000000", 0, .35)
    o += E(32, 36, 24, 18, "#a8703c", 2.6)
    for x in (18, 46):
        o += E(x, 36, 4, 17, "#6a6a74", 2)
    o += L("M 10 30 Q 32 24 54 30 M 10 42 Q 32 48 54 42", "#7a4e2a", 1.8, .8)
    o += C(32, 36, 7, "#c88a50", 2.2) + R(29, 40, 6, 9, 2, GOLD, 1.8) + C(32, 52, 2.4, "#fff6e0", 1.2)
    o += P(star(4, 5, 1.4, 50, 14), "#fff6c0", 0, .95)
    return o


# (M7) a Rune of the Firelord: a burning sigil carved in core rock
def rune_tile(biome):
    rng = random.Random("%s-rune" % biome)
    rock = BIOME_ROCK[biome]
    g = grad("rune%d" % biome, [("0", "#fff2a0", "1"), (".5", "#ff9a2a", ".9"), ("1", "#ff4a10", "0")])
    o = g + block_base(rock, rng) + details(rock, rng)
    o += C(32, 32, 24, "url(#rune%d)" % biome, 0, .7)
    o += C(32, 32, 17, "none", 3.4, .95).replace(INK, "#2a0805") + C(32, 32, 17, "none", 1.8).replace(INK, "#ffd060")
    sig = "M 32 18 L 32 46 M 22 26 L 42 38 M 42 26 L 22 38"
    o += L(sig, "#2a0805", 5, .9) + L(sig, "#ffb040", 2.6) + L(sig, "#fff6c0", 1, .9)
    return o


# (M7) a collapsed tunnel with an old mine cart (design 4.3): a dark hollow under a broken timber, the
# cart tipped on its side and the biome's ore spilling out of it (the ore DD.CartOre gives)
CART_ORE = {1: "o_copper", 2: "o_copper", 3: "o_tin", 4: "o_iron", 5: "o_mithril", 6: "o_thorium", 7: "o_darkiron",
            8: "o_obsidian", 9: "o_elementium"}


def oldcart_tile(biome):
    rng = random.Random("%s-oldcart" % biome)
    rock = BIOME_ROCK[biome]
    base, dark, light = ROCK[rock]
    ore, shiny = ORE[CART_ORE[biome]]
    o = block_base(rock, rng) + details(rock, rng)
    o += P("M 6 60 L 6 30 Q 8 12 32 12 Q 56 12 58 30 L 58 60 Z", "#120a06", 0, .72)       # the tunnel's hollow
    o += E(32, 56, 26, 5, "#000000", 0, .35)
    # the cart, tipped on its side, its mouth to the left
    o += '<g transform="rotate(-24 34 44)">'
    o += P("M 18 30 L 54 30 L 50 52 L 22 52 Z", "#7c5a3c", 2.6)
    o += R(16, 27, 40, 6, 2.5, IRON, 2.2) + L("M 19 29 L 53 29", IRON2, 1.4)
    o += L("M 30 33 L 31 51 M 42 33 L 41 51", "#5e422b", 2)
    o += C(27, 55, 5, "#4a4f58", 2.2) + C(45, 55, 5, "#4a4f58", 2.2) + C(27, 55, 1.6, IRON2, 0) + C(45, 55, 1.6, IRON2, 0)
    o += '</g>'
    # the ore spilled out of its mouth
    for x, y, r in ((12, 50, 5.5), (20, 54, 5), (9, 42, 4.5), (17, 44, 4), (27, 57, 4)):
        o += P(blob(x, y, r, rng), ore, 1.8) + shine(x - r * 0.35, y - r * 0.35, r * 0.35, r * 0.22, -30, .8).replace("#ffffff", shiny)
    # the broken timber that brought the roof down, and its rubble
    o += L("M 7 11 L 40 22", INK, 9) + L("M 7 11 L 40 22", WOOD3, 6) + L("M 8 10 L 38 20", WOOD2, 1.6, .8)
    o += L("M 40 22 L 44 18 L 41 26", INK, 2.2)
    for x, y, r in ((48, 18, 5), (56, 24, 4), (44, 26, 3.5)):
        o += P(blob(x, y, r, rng), light, 1.8)
    return o


# (M7) Lokhtos's runner, a Thorium Brotherhood smuggler (design 4.3): a friendly Dark Iron dwarf in a lit
# alcove of Blackrock, a crate of goods by his boots, one hand raised to wave the cat over
def smuggler_tile(biome):
    rng = random.Random("%s-smuggler" % biome)
    rock = BIOME_ROCK[biome]
    g = grad("smg%d" % biome, [("0", "#ffd890", ".85"), (".6", "#ff9a3a", ".25"), ("1", "#ff9a3a", "0")])
    o = g + block_base(rock, rng) + details(rock, rng)
    o += P("M 5 62 L 5 24 Q 6 5 32 5 Q 58 5 59 24 L 59 62 Z", "#1c120e", 2.4, .92)       # the alcove
    o += C(13, 20, 13, "url(#smg%d)" % biome, 0)                                          # his lantern's light
    o += R(10, 16, 6, 8, 1.5, "#ffd060", 1.4) + L("M 13 12 L 13 16", INK, 1.4)
    # the crate, with the Brotherhood's hammer burnt on it
    o += R(38, 44, 19, 16, 2, WOOD, 2.2) + L("M 38 52 L 57 52", WOOD3, 1.4, .9)
    o += L("M 44 48 L 50 56", INK, 2.2) + R(46, 45, 8, 4, 1, GOLD, 1.2)
    # the dwarf: stout, grey skin, a black beard, a leather cap, a cheerful wave
    o += E(26, 61, 14, 2.5, "#000000", 0, .35)
    o += R(18, 52, 7, 9, 2.5, "#3a2a24", 2) + R(28, 52, 7, 9, 2.5, "#3a2a24", 2)            # boots
    o += R(14, 36, 26, 19, 8, "#6a4630", 2.4)                                                # jerkin
    o += R(14, 46, 26, 4, 1.5, "#3a2418", 1.8) + R(24, 46, 6, 4, 1, GOLD, 1.2)               # belt
    o += L("M 38 40 L 44 28", INK, 6) + L("M 38 40 L 44 28", "#6a4630", 4)                   # the waving arm
    o += C(45, 26, 3.6, "#8a6e6a", 1.8)                                                      # his hand
    o += L("M 50 22 Q 53 26 50 30 M 53 20 Q 57 26 53 32", "#fff2c0", 1.4, .8)               # the wave
    o += C(26, 28, 9.5, "#8a6e6a", 2.4)                                                      # head
    o += P("M 17 30 Q 16 46 26 48 Q 36 46 35 30 Q 26 35 17 30 Z", "#262222", 2.2)           # beard
    o += P("M 17 24 Q 26 13 35 24 Z", "#7a5232", 2.2) + R(16, 22, 20, 3.5, 1.5, "#5a3a22", 1.6)   # cap
    o += C(22.5, 27, 1.5, INK, 0) + C(29.5, 27, 1.5, INK, 0)                                 # kind eyes
    o += L("M 22 33 Q 26 36 30 33", "#ffd6c8", 1.4)                                          # a smile in the beard
    o += P(star(4, 4, 1.2, 52, 10), "#fff6c0", 0, .9)
    return o


def tiles(biome):
    """the 512 x 512 atlas of one biome: 8 x 8 cells of 64 px in ATLAS order"""
    cells = []
    for key, n in ATLAS[biome]:
        for v in range(n):
            if key in ROCK: cells.append(rock_tile(key, v))
            elif key in ORE: cells.append(ore_tile(biome, key, v))
            elif key in GEM: cells.append(gem_tile(biome, key))
            elif key in RARE: cells.append(rare_tile(biome, key))
            elif key.startswith("geode_"): cells.append(geode_tile(biome, key))
            elif key.startswith("relic_"): cells.append(relic_tile(biome, key))
            elif key.startswith("cache_"): cells.append(cache_tile(biome, key))
            elif key == "chest": cells.append(chest_tile(biome))
            elif key == "keg": cells.append(keg_tile(biome))
            elif key == "rune": cells.append(rune_tile(biome))
            elif key == "oldcart": cells.append(oldcart_tile(biome))
            elif key == "smuggler": cells.append(smuggler_tile(biome))
            else: cells.append(hazard_tile(biome, key, v))
    o = ""
    for i, svg in enumerate(cells):
        o += '<g transform="translate(%d %d)">%s</g>' % ((i % 8) * 64, (i // 8) * 64, svg)
    return o



# ---------------------------------------------------------------- geodes and relics (M5)
# a geode block: a round speckled stone set in the biome's rock, a hint of crystal glow in a crack.
# shell and glow colours by tier (DD.GEODE_TIERS)
GEODE = {
    "geode_topsoil": ("#d6b88e", "#ffbcdb"), "geode_copper": ("#d6b88e", "#ffbcdb"),
    "geode_deadmines": ("#b8bcc4", "#8cdcff"), "geode_silverstream": ("#9eadcc", "#c794ff"),
    "geode_uldaman": ("#d0846b", "#ffd15c"), "geode_cauldron": ("#807a85", "#ff7a52"),
    "geode_brd": ("#8a5a58", "#ff4a5c"), "geode_magma": ("#6a5a7c", "#b8a0ff"), "geode_magma_low": ("#a8643c", "#ffa040"),
    "geode_mc": ("#4a4054", "#ffd66a"),
}


def geode_tile(biome, key):
    rng = random.Random("%s-%s" % (biome, key))
    rock = BIOME_ROCK[biome]
    o = block_base(rock, rng) + details(rock, rng)
    shell, glow = GEODE[key]
    o += E(33, 37, 22, 20, "#000000", 0, .3)                  # its hollow in the rock
    o += P(blob(32, 34, 21, rng, 9, .1), shell, 2.6)
    o += E(26, 26, 9, 5, "#ffffff", 0, .35, -30)
    for _ in range(14):                                       # the speckles
        a, d = rng.uniform(0, 6.28), rng.uniform(2, 17)
        o += C(32 + math.cos(a) * d, 34 + math.sin(a) * d, rng.uniform(.8, 1.8), "#5a4636", 0, .55)
    seam = "M 18 30 L 26 36 L 32 32 L 40 40 L 47 36"
    o += L(seam, "#1c120c", 3.6, .85) + L(seam, glow, 1.6, .95)
    o += C(32, 33, 3, glow, 0, .55) + P(star(4, 5, 1.4, 44, 22), "#ffffff", 0, .9)
    return o


# a relic block: the biome's rock with a gold glint round something old half buried in it
def relic_obj(key):
    if key == "relic_candle":     # a kobold candle stub
        return R(26, 30, 12, 20, 3, "#f4e6c4", 2.2) + P("M 32 18 Q 38 24 32 30 Q 26 24 32 18 Z", "#ffb02e", 2) \
            + E(32, 26, 2.4, 3.4, "#fff3a0", 0) + E(32, 50, 11, 3, "#e8d7b0", 2)
    if key == "relic_lamp":       # a miner's lamp
        return R(24, 24, 16, 22, 4, "#ffe08a", 2.4) + R(22, 20, 20, 6, 2, "#6f7882", 2.2) + R(22, 44, 20, 6, 2, "#6f7882", 2.2) \
            + L("M 26 20 Q 32 10 38 20", "#6f7882", 2.4) + E(32, 35, 3, 6, "#ff9d2a", 0)
    if key == "relic_compass":    # a brass compass
        return C(32, 34, 13, "#d9a441", 2.6) + C(32, 34, 9.5, "#f6efd8", 1.6) \
            + P("M 32 26 L 35 34 L 32 42 L 29 34 Z", "#e8505b", 1.2) + C(32, 34, 1.6, INK, 0) + C(32, 19, 3, "#d9a441", 2)
    if key == "relic_idol":       # a lumpy trogg idol
        return P("M 24 50 L 24 30 Q 24 18 32 18 Q 40 18 40 30 L 40 50 Z", "#a98d6a", 2.6) \
            + C(28.5, 29, 2.2, "#ffd24a", 0) + C(35.5, 29, 2.2, "#ffd24a", 0) + L("M 28 38 L 36 38", INK, 2) \
            + L("M 26 44 L 38 44", "#7d6448", 1.6)
    if key == "relic_key":        # the Shadowforge Key: a heavy black iron key with a red gem
        return C(22, 30, 9, "#4a4a54", 2.6) + C(22, 30, 4, "#2a2228", 0) + R(28, 27, 26, 6, 2, "#4a4a54", 2.4) \
            + R(44, 33, 4, 8, 1, "#4a4a54", 2) + R(50, 33, 4, 6, 1, "#4a4a54", 2) + C(22, 30, 2, "#ff3a4a", 0)
    if key == "relic_mug":        # a Dark Iron Ale mug, foam on top
        return R(20, 26, 22, 26, 4, "#8a6a44", 2.6) + P("M 42 32 Q 54 32 54 40 Q 54 48 42 46", "none", 3) \
            + L("M 26 30 L 26 48 M 36 30 L 36 48", "#5a4028", 1.8, .8) + P(blob(31, 24, 12, random.Random(7), 7, .2), "#fff6e0", 2.2)
    if key == "relic_fiery":      # the Fiery Core: a ball of fire with a bright heart
        return C(32, 34, 14, "#ff7a1a", 2.6) + C(32, 34, 9, "#ffc040", 0) + C(32, 34, 4, "#fff6c0", 0) \
            + P("M 26 22 Q 30 12 34 20 Q 38 12 40 22", "#ff9a2a", 2)
    if key == "relic_lavacore":   # the Lava Core: cooled black rock over a red heart
        return C(32, 34, 14, "#3a1c1a", 2.6) + L("M 22 30 L 30 36 L 28 44 M 36 24 L 38 34 L 44 38", "#ff4a1a", 2.4) \
            + C(33, 35, 3, "#ff6a2a", 0)
    if key == "relic_ingot":      # a Sulfuron Ingot
        return P("M 16 44 L 22 28 L 48 28 L 52 44 Z", "#ffa62a", 2.6) + P("M 22 28 L 48 28 L 46 32 L 24 32 Z", "#ffe090", 0, .9) \
            + shine(28, 36, 5, 1.6, -10, .6)
    if key == "relic_rune":       # a Rune of the Firelord carved in a stone tablet
        return R(20, 18, 24, 32, 6, "#5a3a30", 2.6) + C(32, 34, 8, "none", 2).replace(INK, "#ffb040") \
            + L("M 32 26 L 32 42 M 26 30 L 38 38 M 38 30 L 26 38", "#ffd060", 2)
    return C(32, 34, 13, "#b5302f", 2.6) + C(32, 34, 8, "#d8504a", 0, .8) \
        + P(star(6, 6, 3, 32, 34), "#ffd0a0", 1.2) + P("M 22 44 L 18 52 L 26 48 Z", "#b5302f", 1.6)   # a red wax seal


def relic_tile(biome, key):
    rng = random.Random("%s-%s" % (biome, key))
    rock = BIOME_ROCK[biome]
    o = block_base(rock, rng) + details(rock, rng)
    o += C(32, 34, 22, "#ffd24a", 0, .2) + C(32, 34, 18, "#000000", 0, .3)
    o += relic_obj(key)
    o += L("M 8 40 Q 20 36 30 44", ROCK[rock][1], 5, .9)      # rock still over a corner of it
    for x, y, sz in ((50, 14, 6), (12, 18, 4.5), (52, 50, 3.5)):
        o += P(star(4, sz, sz / 4, x, y), "#fff6c0", 0, .95)
    return o


# ---------------------------------------------------------------- maps and caches (M6)
# a Bloodsail Cache: a pirate chest with a little skull flag, set in the biome's rock; its wood and trim
# by map tier (DD.MAP_TIERS): wood, dark wood, trim, gem
CACHE = {
    "cache_tattered": ("#9a5a32", "#6e3c1e", "#b8b8c0", None),
    "cache_old": ("#6e4a32", "#4a2e1c", "#d9a441", None),
    "cache_ancient": ("#5a2f2a", "#3a1a18", "#f2c14e", "#e8304a"),
    "cache_pirate": ("#2e2630", "#1c161e", "#ffd45a", "#3ad07a"),
}


def cache_tile(biome, key):
    rng = random.Random("%s-%s" % (biome, key))
    rock = BIOME_ROCK[biome]
    wood, dark, trim, gem = CACHE[key]
    o = block_base(rock, rng) + details(rock, rng)
    o += E(33, 50, 24, 7, "#000000", 0, .35)                  # its hollow
    o += L("M 44 30 L 44 6", "#5a4030", 2.6)                   # the flag on its stick
    o += P("M 44 6 L 60 9 L 56 14 L 60 19 L 44 17 Z", "#1c1820", 2)
    o += C(51, 12, 2.6, "#f6eed8", 0) + L("M 49 15 L 53 15", "#f6eed8", 1.2)
    o += R(10, 30, 44, 22, 3, wood, 2.6)                        # the chest
    o += P("M 10 32 Q 10 18 32 18 Q 54 18 54 32 Z", dark, 2.6)  # the domed lid
    o += L("M 14 26 Q 32 20 50 26", wood, 2, .8)
    for x in (16, 48):                                          # the bands
        o += R(x - 2.5, 19, 5, 33, 1.5, trim, 1.6)
    o += R(10, 30, 44, 4, 1, trim, 1.6)
    o += R(27, 30, 10, 11, 2, trim, 2) + C(32, 36, 1.8, INK, 0)  # the lock
    if gem: o += C(32, 24, 3, gem, 1.4) + C(31, 23, 1, "#ffffff", 0)
    o += L("M 4 50 Q 14 44 22 50", ROCK[rock][1], 5, .9)       # rock over a corner
    for x, y, sz in ((8, 12, 5), (24, 10, 3.5)):
        o += P(star(4, sz, sz / 4, x, y), "#fff6c0", 0, .95)
    return o


# a buried miner's chest: a small plank box with iron corners and a candle stub on the lid
def chest_tile(biome):
    rng = random.Random("%s-chest" % biome)
    rock = BIOME_ROCK[biome]
    o = block_base(rock, rng) + details(rock, rng)
    o += E(32, 50, 24, 6, "#000000", 0, .3)
    o += R(11, 28, 42, 22, 2, WOOD, 2.6)
    o += L("M 11 36 L 53 36 M 11 43 L 53 43", WOOD3, 1.6, .9)
    o += R(9, 24, 46, 7, 2, WOOD2, 2.4)
    for x, y in ((11, 28), (49, 28), (11, 46), (49, 46)):
        o += R(x - 1, y - 1, 6, 6, 1, IRON, 1.4)
    o += R(29, 30, 6, 8, 1.5, IRON2, 1.6)
    o += R(38, 14, 7, 11, 2, "#f4e6c4", 1.8) + P("M 41.5 6 Q 45 10 41.5 14 Q 38 10 41.5 6 Z", "#ffb02e", 1.4)
    o += L("M 50 52 Q 56 46 62 52", ROCK[rock][1], 5, .9)
    return o


# the treasure map (256 x 256): torn parchment with burnt corners, rock bands across the middle for the
# hint the game draws on it, a compass rose and the Bloodsail skull. The X (xmark.tga) is drawn in game.
def treasure_map():
    rng = random.Random("map")
    pts = []
    for k in range(40):
        t = k / 40.0
        if t < .25: x, y = 12 + t * 4 * 232, 14
        elif t < .5: x, y = 244, 14 + (t - .25) * 4 * 228
        elif t < .75: x, y = 244 - (t - .5) * 4 * 232, 242
        else: x, y = 12, 242 - (t - .75) * 4 * 228
        pts.append((x + rng.uniform(-3.5, 3.5), y + rng.uniform(-3.5, 3.5)))
    edge = "M " + " L ".join("%.1f %.1f" % p for p in pts) + " Z"
    o = grad("parch", [("0", "#fbf0d2", "1"), (".7", "#efdcae", "1"), ("1", "#d9bd84", "1")], extra=' cx=".5" cy=".45" r=".7"')
    o += P(edge, "url(#parch)", 5)
    for cx, cy in ((18, 20), (238, 20), (238, 236), (18, 236)):
        o += C(cx, cy, 16, "#7a4a22", 0, .35) + C(cx, cy, 9, "#4a2a12", 0, .35)
    for y in (78, 112, 146, 180):                                 # the rock bands (faded)
        o += L("M 30 %d Q 128 %d 226 %d" % (y, y + rng.randint(-6, 6), y), "#b08a58", 2.4, .55)
    for _ in range(26):
        o += C(rng.uniform(34, 222), rng.uniform(70, 196), rng.uniform(1.2, 2.6), "#a8844f", 0, .4)
    o += L("M 40 60 Q 70 90 60 120 Q 50 150 90 170 Q 130 190 160 160", "#8a5a2a", 2.4, .7)   # a dotted trail
    o += '<path d="M 40 60 Q 70 90 60 120 Q 50 150 90 170 Q 130 190 160 160" fill="none" stroke="#fbf0d2" stroke-width="3" stroke-dasharray="4 6"/>'
    o += C(208, 208, 18, "#f6e6bc", 2.4) + P(star(4, 16, 4, 208, 208), "#c8302e", 1.6) + P(star(4, 9, 2.5, 208, 208, -45), "#5a4030", 1.2)
    o += L("M 208 186 L 208 182", INK, 2) + C(208, 208, 2, INK, 0)
    o += L("M 28 30 L 60 62 M 60 30 L 28 62", INK, 8) + L("M 28 30 L 60 62 M 60 30 L 28 62", "#f6eed8", 5)   # the Bloodsail skull
    o += R(37, 50, 14, 8, 2, "#f6eed8", 2.2) + C(44, 42, 13, "#f6eed8", 2.6)
    o += C(39.5, 41, 3.4, INK, 0) + C(48.5, 41, 3.4, INK, 0) + L("M 41 54 L 41 58 M 44 54 L 44 58 M 47 54 L 47 58", INK, 1.4)
    o += L("M 120 30 L 220 30 M 132 40 L 206 40", "#9a7448", 2, .55)                          # faded writing
    return o


def xmark():
    o = L("M 14 14 L 50 50 M 50 14 L 14 50", INK, 16) + L("M 14 14 L 50 50 M 50 14 L 14 50", "#d8302e", 10)
    o += L("M 17 15 L 30 28 M 47 16 L 40 23", "#ff8a7a", 3, .8)
    return o


# the Geode Seams overlay (512 x 512, drawn on 360 x 260 in the game): a stone table in a mine tunnel
# with a hanging lantern
def geode_table():
    o = lin("gtw", [("0", "#2b2018", "1"), ("1", "#120c08", "1")]) + '<rect width="512" height="512" fill="url(#gtw)"/>'
    rng = random.Random("table")
    for _ in range(40):                                        # the tunnel's rock wall
        x, y = rng.uniform(0, 512), rng.uniform(0, 330)
        o += P(blob(x, y, rng.uniform(16, 40), rng, 7, .2), rng.choice(("#3a2c22", "#33271e", "#40322a")), 3, .9)
    for x in (34, 478):                                        # the timbers
        o += R(x - 18, -10, 36, 400, 6, WOOD3, 6)
    o += R(-10, 18, 532, 34, 6, WOOD, 6) + L("M 0 34 L 512 34", WOOD2, 3, .7)
    o += grad("glow", [("0", "#ffd27a", ".55"), ("1", "#ffd27a", "0")]) + '<circle cx="256" cy="150" r="250" fill="url(#glow)"/>'
    o += L("M 256 52 L 256 84", INK, 4)                         # the lantern
    o += R(236, 84, 40, 50, 8, "#ffe08a", 5) + R(230, 78, 52, 12, 4, IRON, 4) + R(230, 130, 52, 12, 4, IRON, 4)
    o += E(256, 110, 6, 13, "#ff9d2a", 0)
    o += P("M 20 360 L 492 360 L 512 512 L 0 512 Z", "#7d746a", 6)   # the stone table
    o += P("M 20 360 L 492 360 L 498 390 L 14 390 Z", "#9a9187", 0, .9)
    o += L("M 40 420 L 160 430 M 300 450 L 470 440", "#5e564e", 3, .7)
    o += E(256, 384, 150, 22, "#000000", 0, .3)                 # the geode's shadow
    for x, y in ((80, 400), (420, 410), (150, 470)):           # chips of rock
        o += P(blob(x, y, 8, rng, 6, .3), "#8d8479", 3)
    return o


def geode_shell():
    """a round speckled stone in pale grey (the game tints it by tier); halves slide apart when it opens"""
    rng = random.Random("shell")
    o = grad("gs", [("0", "#ffffff", "1"), (".7", "#d8d8d8", "1"), ("1", "#a8a8a8", "1")], extra=' cx=".38" cy=".34" r=".75"')
    o += C(128, 128, 112, "url(#gs)", 7)
    for _ in range(90):
        a, d = rng.uniform(0, 6.28), rng.uniform(0, 96)
        o += C(128 + math.cos(a) * d, 128 + math.sin(a) * d, rng.uniform(1.5, 4.5), rng.choice(("#6f6a66", "#8a8580", "#5a5552")), 0, .55)
    for _ in range(9):
        a, d = rng.uniform(0, 6.28), rng.uniform(20, 84)
        o += P(blob(128 + math.cos(a) * d, 128 + math.sin(a) * d, rng.uniform(6, 12), rng, 6, .3), "#bdbdbd", 2.5, .8)
    o += E(92, 78, 36, 18, "#ffffff", 0, .45, -35)
    return o


def geode_inside():
    """the open cavity: a pale rind round a hollow of crystal points (the game tints it by tier)"""
    rng = random.Random("inside")
    o = C(128, 128, 112, "#d9d9d9", 7) + C(128, 128, 96, "#bcbcbc", 3)
    o += grad("gi", [("0", "#ffffff", "1"), (".6", "#e6e6e6", "1"), ("1", "#9a9a9a", "1")]) + C(128, 128, 88, "url(#gi)", 3)
    for k in range(34):                                         # crystal points round the wall, pointing in
        a = k * 6.283 / 34 + rng.uniform(-.05, .05)
        r0, r1 = 88, rng.uniform(56, 70)
        w = .1
        x0, y0 = 128 + math.cos(a - w) * r0, 128 + math.sin(a - w) * r0
        x1, y1 = 128 + math.cos(a) * r1, 128 + math.sin(a) * r1
        x2, y2 = 128 + math.cos(a + w) * r0, 128 + math.sin(a + w) * r0
        o += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x0, y0, x1, y1, x2, y2), rng.choice(("#ffffff", "#eeeeee", "#dcdcdc")), 2, .95)
    for _ in range(10):
        x, y = 128 + rng.uniform(-40, 40), 128 + rng.uniform(-40, 40)
        o += P(star(4, rng.uniform(4, 8), 1.4, x, y), "#ffffff", 0, .8)
    return o


def crystal():
    """one crystal cluster (64 px, pale, tinted in game)"""
    o = ""
    for x, y, h, a in ((22, 52, 30, -22), (42, 52, 34, 20), (32, 54, 44, 0)):
        o += '<g transform="rotate(%s %s %s)">' % (a, x, y)
        o += P("M %s %s L %s %s L %s %s L %s %s L %s %s Z" % (x - 7, y, x - 7, y - h + 9, x, y - h, x + 7, y - h + 9, x + 7, y), "#f2f2f2", 2.6)
        o += P("M %s %s L %s %s L %s %s Z" % (x - 5, y - 2, x - 5, y - h + 10, x, y - h + 3), "#ffffff", 0, .9)
        o += '</g>'
    return o + P(star(4, 7, 1.6, 50, 14), "#ffffff", 0, .95)


# ---------------------------------------------------------------- back walls (256, tileable, dark)
def wall(biome):
    rng = random.Random("wall%d" % biome)
    col = {1: ("#3b2617", "#2c1c11", "#4b3220"), 2: ("#5b4224", "#46321b", "#6d5130"),
           3: ("#34373d", "#272a2f", "#43464d"), 4: ("#2c3443", "#212835", "#39435a"),
           5: ("#4a2a20", "#3a2018", "#5a3428"), 6: ("#1f1c1f", "#171517", "#2a2629"),
           7: ("#221a1c", "#191214", "#2c2124"), 8: ("#2e140c", "#220e08", "#3a1a10"), 9: ("#33100a", "#240a06", "#401610"),
           10: ("#2a0c08", "#1e0805", "#381209")}[biome]
    o = R(0, 0, 256, 256, 0, col[0], 0)
    stones = []
    for _ in range(26):
        stones.append((rng.uniform(0, 256), rng.uniform(0, 256), rng.uniform(14, 30)))
    for x, y, r in stones:
        d = blob(0, 0, r, rng, 8, .2)
        for dx in (-256, 0, 256):
            for dy in (-256, 0, 256):
                if -40 < x + dx < 296 and -40 < y + dy < 296:
                    o += '<g transform="translate(%.1f %.1f)">' % (x + dx, y + dy)
                    o += '<path d="%s" fill="%s" stroke="%s" stroke-width="3" opacity=".9"/>' % (d, rng.choice(col[1:]), "#140c07")
                    o += '</g>'
    if biome in (3, 4):
        # mine timbers: two posts and a cross beam, the Deadmines' ship planks on the posts
        for px in (40, 168):
            o += R(px, -4, 30, 264, 4, "#5a3a22" if biome == 3 else "#4a3424", 3, 1, "#140c07")
            o += L("M %d 0 L %d 256" % (px + 10, px + 10), "#6d4a2c", 2, .7)
            for y in (30, 120, 210):
                o += C(px + 15, y, 2.6, "#8e8a82", 1.5)
        o += R(-4, 96, 264, 22, 3, "#5f3f25" if biome == 3 else "#4f3828", 3, 1, "#140c07")
        o += L("M 0 104 L 256 104", "#74502f", 2, .6)
    if biome == 2:
        for x, y in ((90, 60), (210, 190)):
            o += R(x - 10, y - 14, 20, 26, 6, "#1d140c", 2, .9)          # a candle niche
            o += R(x - 3, y - 2, 6, 12, 2, "#f3e2b8", 1.5) + E(x, y - 6, 3, 5, "#ffcf5a", 0, .95)
    if biome == 5:
        # Uldaman: carved Titan blocks with rune circles over the rubble
        for y in (0, 128):
            for x in (0, 128):
                ox = 64 if y == 128 else 0
                bx = (x + ox) % 256
                for dx in (0, -256):
                    o += R(bx + dx + 6, y + 6, 116, 116, 6, "#5e382a", 3, .95, "#140c07")
                    o += C(bx + dx + 64, y + 64, 30, "none", 3, .8).replace(INK, "#c79a5a")
                    o += C(bx + dx + 64, y + 64, 18, "none", 2, .7).replace(INK, "#c79a5a")
                    o += L("M %d %d l 0 -22 M %d %d l 16 10 M %d %d l -16 10" % (bx + dx + 64, y + 64, bx + dx + 64, y + 64,
                                                                                    bx + dx + 64, y + 64), "#c79a5a", 2.4, .75)
    if biome == 6:
        # the Cauldron: soot and cooled slag, with orange seams still glowing
        for _ in range(5):
            x0, y0 = rng.uniform(0, 256), rng.uniform(0, 256)
            d = "M %.1f %.1f q 30 %.1f 60 %.1f t 60 %.1f" % (x0, y0, rng.uniform(-20, 20), rng.uniform(-10, 10), rng.uniform(-10, 10))
            for dx in (-256, 0, 256):
                o += '<g transform="translate(%d 0)">' % dx + L(d, "#120a06", 7, .9) + L(d, "#ff7a1a", 3, .8) + L(d, "#ffd060", 1.2, .6) + '</g>'
    if biome == 7:
        # Shadowforge City: dark iron bricks with forge light in the mortar
        o = R(0, 0, 256, 256, 0, "#1a1214", 0)
        for row in range(8):
            y = row * 32
            off = 32 if row % 2 else 0
            for k in range(-1, 5):
                x = k * 64 + off
                o += R(x + 2, y + 2, 60, 28, 4, rng.choice(col), 3, 1, "#8a2e14")
                o += L("M %d %d L %d %d" % (x + 8, y + 8, x + 40, y + 8), "#4a3a3e", 2, .6)
        for _ in range(6):
            o += C(rng.uniform(0, 256), rng.uniform(0, 256), rng.uniform(1.5, 3), "#ffa040", 0, .7)
    if biome in (8, 9):
        # the Magma Halls and the Molten Core: glowing seams; the Core's Flamewaker runes burn on the stones
        for _ in range(6 if biome == 8 else 4):
            x0, y0 = rng.uniform(0, 256), rng.uniform(0, 256)
            d = "M %.1f %.1f q 30 %.1f 60 %.1f t 60 %.1f" % (x0, y0, rng.uniform(-24, 24), rng.uniform(-10, 10), rng.uniform(-12, 12))
            for dx in (-256, 0, 256):
                for dy in (-256, 0, 256):
                    o += '<g transform="translate(%d %d)">' % (dx, dy) + L(d, "#120604", 8, .9) + L(d, "#ff6a14", 3.4, .85) \
                        + L(d, "#ffd060", 1.2, .7) + '</g>'
        if biome == 9:
            for x, y in ((64, 64), (192, 192)):
                o += C(x, y, 28, "none", 3, .8).replace(INK, "#ff8a2a") + C(x, y, 20, "none", 1.6, .6).replace(INK, "#ffd060")
                tri = "M %d %d L %d %d L %d %d Z" % (x, y - 16, x + 14, y + 9, x - 14, y + 9)
                o += L(tri, "#ffb040", 2.6, .8) + C(x, y + 1, 3.4, "#ffb040", 0, .8)
    if biome == 10:
        # Ragnaros's chamber: lavafalls down the walls (they tile top to bottom) and the Firelord's
        # Sulfuras runes glowing on the stones
        for x0 in (44, 172):
            d = "M %d 0 Q %d 64 %d 128 T %d 256" % (x0, x0 + 14, x0 - 6, x0 + 4)
            o += L(d, "#120604", 20, .9) + L(d, "#ff5a10", 12, .9) + L(d, "#ffb030", 6, .9) + L(d, "#fff0a0", 2, .7)
        for x, y in ((108, 60), (236, 188), (108, 188)):
            o += C(x, y, 22, "none", 3, .75).replace(INK, "#ff9a2a")
            o += L("M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d" % (x, y + 12, x - 12, y + 4, x - 4, y - 6, x - 2, y + 2,
                   x, y - 14, x + 2, y + 2, x + 4, y - 6, x + 12, y + 4, x, y + 12), "#ffc040", 2.6, .8)
    if biome == 1:
        for _ in range(4):
            x0 = rng.uniform(0, 256)
            d = "M %.1f 0 Q %.1f 60 %.1f 120 T %.1f 256" % (x0, x0 + 30, x0 - 10, x0 + 20)
            o += L(d, "#5a3b22", 4, .8)
    return o


# ---------------------------------------------------------------- liquids (64 px cells, two frames each)
def liq_cell(kind, f, gid):
    rng = random.Random("liq-%s-%d" % (kind, f))
    o = ""
    if kind in ("water", "waterTop"):
        g = lin(gid, [("0", "#5fb4f0", ".85"), ("1", "#2a6ab8", ".95")])
        top = 12 if kind == "waterTop" else 0
        o += g + R(0, top, 64, 64 - top, 0, "url(#%s)" % gid, 0)
        if kind == "waterTop":
            ph = 8 * f
            o += P("M 0 %d Q %d 6 %d 12 T %d 12 T %d 12 L 64 18 L 0 18 Z" % (12, 8 + ph, 16 + ph, 32 + ph, 48 + ph), "#8fd0ff", 0, .9)
            o += L("M 0 12 Q %d 6 %d 12 T %d 12 T 64 12" % (8 + ph, 16 + ph, 32 + ph), "#e6f6ff", 2.4, .9)
        for _ in range(4):
            x, y = rng.uniform(6, 58), rng.uniform(top + 8, 58)
            o += L("M %.1f %.1f q 4 -3 8 0" % (x, y), "#cfeaff", 1.8, .6)
        o += C(rng.uniform(10, 54), rng.uniform(top + 10, 56), 2.2, "#ffffff", 0, .5)
    elif kind in ("lava", "lavaTop"):
        g = lin(gid, [("0", "#ffb030", "1"), ("1", "#d8400e", "1")])
        top = 10 if kind == "lavaTop" else 0
        o += g + R(0, top, 64, 64 - top, 0, "url(#%s)" % gid, 0)
        for _ in range(5):
            x, y = rng.uniform(4, 60), rng.uniform(top + 6, 60)
            o += E(x, y, rng.uniform(4, 8), rng.uniform(2, 4), "#8a1e08", 0, .55)
        for _ in range(3):
            x, y = rng.uniform(8, 56), rng.uniform(top + 8, 56)
            o += C(x, y, rng.uniform(2, 3.5), "#ffe890", 0, .9)
        if kind == "lavaTop":
            ph = 6 * f
            o += L("M 0 %d Q %d 4 %d 10 T %d 10 T 64 10" % (10, 8 + ph, 16 + ph, 32 + ph), "#ffe890", 3, 1)
            o += C(20 + ph * 3, 6, 3, "#ffb030", 0) + C(46 - ph * 2, 4, 2.2, "#ffd060", 0)
    else:
        # firedamp: a soft green cloud that breathes
        g = grad(gid, [("0", "#b8ff7a", ".75"), (".6", "#6fd84a", ".45"), ("1", "#4aa838", "0")])
        o += g
        for x, y, r in ((22, 26, 20), (42, 22, 18), (32, 42, 22)) if f == 0 else ((24, 22, 19), (40, 28, 20), (30, 44, 20)):
            o += C(x, y, r, "url(#%s)" % gid, 0)
        for x, y in ((18, 20), (44, 40)) if f == 0 else ((26, 16), (40, 46)):
            o += C(x, y, 2.4, "#e0ffc8", 0, .7)
    return o


def liquid():
    o = ""
    for i, kind in enumerate(LIQUID):
        f = 0 if i == 0 or LIQUID[i - 1] != kind else 1
        o += '<g transform="translate(%d %d)">%s</g>' % ((i % 8) * 64, (i // 8) * 64, liq_cell(kind, f, "lq%d" % i))
    return o


# ---------------------------------------------------------------- creatures (64 px cells, facing right)
def c_kobold(f):
    """Kobold Tunneler: a stubby rat-faced kobold with a candle on its head and a little pick"""
    o = E(32, 61, 16, 3, "#000000", 0, .25)
    step = 3 if f else -3
    o += R(22 + step, 48, 8, 12, 3, "#7a5634", 2.4) + R(34 - step, 48, 8, 12, 3, "#7a5634", 2.4)      # legs
    o += E(32, 42, 13, 12, "#a87a4a", 2.6)                                                           # body
    o += P("M 22 44 L 42 44 L 40 54 L 24 54 Z", "#5a6a8a", 2.2)                                      # ragged trousers
    o += C(36, 28, 11, "#b88a58", 2.6)                                                               # head
    o += P("M 42 26 Q 54 28 56 33 Q 50 36 42 34 Z", "#b88a58", 2.4) + C(56, 32, 2.2, "#3b2620", 0)  # snout
    o += P("M 28 20 L 20 10 L 32 18 Z", "#c89a6a", 2.2)                                              # ear
    o += C(40, 25, 2.4, "#ffffff", 0) + C(40.5, 25, 1.3, INK, 0)
    o += R(30, 8, 8, 10, 2, "#f3e2b8", 2) + E(34, 5, 2.4, 4, "#ffcf5a", 0)                           # the candle
    o += L("M 22 38 L 14 %d" % (30 if f else 34), INK, 4.4) + L("M 22 38 L 14 %d" % (30 if f else 34), "#8a5634", 2.6)
    o += P("M 8 %d Q 14 %d 20 %d" % (28 if f else 32, 22 if f else 26, 28 if f else 32), "#c8ccd4", 2.2)
    return o


def c_geomancer(f):
    """Tunnel Rat Geomancer: a kobold in a hooded brown robe with a glowing staff"""
    o = E(32, 61, 16, 3, "#000000", 0, .25)
    o += P("M 18 60 Q 20 34 32 30 Q 44 34 46 60 Z", "#7a4a2a", 2.6)                                 # robe
    o += L("M 24 58 L 26 40 M 40 58 L 38 40", "#5a3420", 1.8, .8)
    o += C(34, 26, 10, "#b88a58", 2.6)
    o += P("M 40 24 Q 52 26 53 30 Q 48 33 40 31 Z", "#b88a58", 2.2) + C(53, 29, 2, INK, 0)
    o += P("M 22 30 Q 22 12 36 12 Q 46 14 44 24 Q 36 18 26 30 Z", "#8a5634", 2.4)                   # hood
    o += C(38, 23, 2.2, "#ffffff", 0) + C(38.5, 23, 1.2, INK, 0)
    o += L("M 50 58 L 50 %d" % (18 if f else 22), INK, 4.4) + L("M 50 58 L 50 %d" % (18 if f else 22), "#8a5634", 2.6)
    glow = "#d8a8ff" if f else "#9a6ad8"
    if f:
        o += C(50, 14, 11, "#c890ff", 0, .45)
    o += C(50, 16 if f else 20, 5, glow, 2.2) + C(48.5, 14.5 if f else 18.5, 1.6, "#ffffff", 0, .9)
    o += E(46, 42, 4, 3.4, "#b88a58", 2)                                                              # paw on the staff
    return o


def c_bat(f):
    """a cave bat: round body, big ears, wings up or down"""
    o = ""
    if f:
        o += P("M 28 32 Q 14 10 2 18 Q 10 22 8 30 Q 16 26 20 34 Z", "#4a3a5a", 2.4)
        o += P("M 36 32 Q 50 10 62 18 Q 54 22 56 30 Q 48 26 44 34 Z", "#4a3a5a", 2.4)
    else:
        o += P("M 28 34 Q 14 46 2 40 Q 10 36 8 30 Q 16 36 20 30 Z", "#4a3a5a", 2.4)
        o += P("M 36 34 Q 50 46 62 40 Q 54 36 56 30 Q 48 36 44 30 Z", "#4a3a5a", 2.4)
    o += E(32, 34, 10, 9, "#5e4a70", 2.6)
    o += P("M 25 28 L 23 18 L 30 26 Z", "#5e4a70", 2) + P("M 39 28 L 41 18 L 34 26 Z", "#5e4a70", 2)
    o += C(29, 33, 2.2, "#ffde5a", 0) + C(35, 33, 2.2, "#ffde5a", 0) + C(29.4, 33, 1, INK, 0) + C(35.4, 33, 1, INK, 0)
    o += P("M 30 38 L 31 41 L 32 38 M 33 38 L 34 41 L 35 38", "#ffffff", 1)
    return o


def c_dwarf(f, beard, armour, trim):
    """a Dark Iron dwarf: stocky, a big beard, a helmet, a hammer held low or raised to throw"""
    o = E(32, 61, 18, 3, "#000000", 0, .25)
    o += R(20, 50, 10, 10, 3, "#3a2a24", 2.4) + R(34, 50, 10, 10, 3, "#3a2a24", 2.4)
    o += R(16, 32, 32, 22, 9, armour, 2.8)                                                            # body
    o += R(16, 44, 32, 6, 2, "#5a3a22", 2.2) + R(29, 44, 6, 6, 1.5, trim, 1.6)                       # belt
    o += C(32, 24, 11, "#8a6a6a" if armour == "#4a4a58" else "#9a7a6a", 2.6)                          # head (grey Dark Iron skin)
    o += P("M 21 26 Q 20 44 32 46 Q 44 44 43 26 Q 32 32 21 26 Z", beard, 2.4)                        # beard
    o += C(28, 22, 1.8, "#ff6a3a", 0) + C(37, 22, 1.8, "#ff6a3a", 0)                                  # glowing eyes
    o += P("M 20 20 Q 32 6 44 20 Z", armour, 2.6) + R(19, 18, 26, 4, 2, trim, 2)                      # helmet
    if f:
        # the hammer raised over the head
        o += L("M 40 30 L 50 8", INK, 5) + L("M 40 30 L 50 8", "#8a5634", 3)
        o += R(42, 0, 16, 10, 2, "#9aa0aa", 2.4)
    else:
        o += L("M 44 40 L 56 30", INK, 5) + L("M 44 40 L 56 30", "#8a5634", 3)
        o += R(51, 22, 12, 14, 2, "#9aa0aa", 2.4)
    return o


def c_lavaspawn(f):
    """a Lava Spawn: a hunched blob of molten rock with a bright core"""
    g = grad("ls%d" % f, [("0", "#ffe890", "1"), (".5", "#ff8a2a", "1"), ("1", "#c03a10", "1")])
    o = g + E(32, 61, 16, 3, "#000000", 0, .3)
    top = 18 if f else 22
    o += P("M 14 60 Q 10 %d 30 %d Q 52 %d 50 60 Z" % (top + 10, top, top + 6), "url(#ls%d)" % f, 2.8)
    for x, y in ((22, 40), (40, 36), (30, 50)):
        o += E(x, y, 5, 3, "#5a1a0a", 0, .6)
    o += C(36, top + 10, 2.6, "#fff6c8", 1.4) + C(42, top + 12, 2.2, "#fff6c8", 1.4)
    o += C(24 if f else 20, top + 2, 2.4, "#ffd060", 0, .9) + C(44 if f else 46, top - 2, 1.8, "#ffd060", 0, .9)
    return o


def c_hammer():
    o = L("M 18 46 L 40 24", INK, 7) + L("M 18 46 L 40 24", "#8a5634", 4.4)
    o += '<g transform="rotate(-45 42 22)">' + R(30, 12, 24, 18, 3, "#9aa0aa", 2.8) + L("M 34 15 L 50 15", "#d8dce4", 2, .8) + '</g>'
    return o


def c_candle():
    g = grad("cg", [("0", "#fff2b0", ".9"), ("1", "#ffb030", "0")])
    return g + C(32, 18, 16, "url(#cg)", 0) + R(24, 24, 16, 30, 4, "#f3e2b8", 2.6) + E(32, 18, 4, 7, "#ffcf5a", 2) \
        + P("M 24 30 Q 22 36 25 38", "#f3e2b8", 2)


def c_stars():
    o = ""
    for x, y, r in ((20, 30, 9), (44, 24, 7), (34, 44, 6)):
        o += P(star(5, r, r * 0.45, x, y), "#ffe36a", 2.2)
    return o


def c_swirl():
    o = ""
    for r, op in ((22, .5), (14, .75), (7, 1)):
        o += L("M %d 32 A %d %d 0 1 1 %d 32" % (32 - r, r, r, 32 + r), "#c890ff", 3, op)
    return o


def c_anvilrage(f):
    """an Anvilrage Guardsman: a Dark Iron dwarf in heavy plate with spiked pauldrons"""
    o = c_dwarf(f, "#1c1c1c", "#6a6a78", "#e8b040")
    o += P("M 12 34 L 8 26 L 18 30 Z", "#9aa0aa", 2) + P("M 52 34 L 56 26 L 46 30 Z", "#9aa0aa", 2)
    o += R(28, 34, 8, 8, 2, "#b02a2a", 1.6)                     # Anvilrage red on the chest
    return o


def c_demolitionist(f):
    """a Dark Iron Demolitionist: goggles, a powder keg on its back, a lit stick in its paw (frame 2)"""
    o = R(8, 30, 14, 18, 4, "#5a3a22", 2.4) + R(8, 30, 14, 4, 1, "#9aa0aa", 1.6)   # the keg on its back
    o += E(32, 61, 18, 3, "#000000", 0, .25)
    o += R(20, 50, 10, 10, 3, "#3a2a24", 2.4) + R(34, 50, 10, 10, 3, "#3a2a24", 2.4)
    o += R(16, 32, 32, 22, 9, "#7a5a3a", 2.8)
    o += R(16, 40, 32, 5, 2, "#3a2a22", 2) + R(20, 41, 4, 3, 1, "#c03a2a", 0) + R(28, 41, 4, 3, 1, "#c03a2a", 0)
    o += C(32, 24, 11, "#8a6a6a", 2.6)
    o += P("M 21 26 Q 20 42 32 44 Q 44 42 43 26 Q 32 32 21 26 Z", "#2a2a2a", 2.4)
    o += C(27, 21, 4, "#9adfff", 2) + C(37, 21, 4, "#9adfff", 2) + L("M 21 21 L 43 21", INK, 1.6)   # goggles
    o += P("M 21 17 Q 32 8 43 17 Z", "#5a4a3a", 2.4)
    if f:
        o += L("M 44 36 L 54 24", INK, 4) + R(50, 14, 8, 14, 2, "#c03a2a", 2) + P(star(5, 5, 2, 54, 10), "#ffe060", 1.2)
    else:
        o += E(46, 40, 5, 4, "#8a6a6a", 2)
    return o


def c_fireguard(f):
    """a Fireguard: a man of living fire in Dark Iron armour"""
    g = grad("fg%d" % f, [("0", "#fff2a0", "1"), (".5", "#ffa030", "1"), ("1", "#e04a10", "1")])
    o = g + E(32, 61, 14, 3, "#000000", 0, .3)
    top = 6 if f else 9
    o += P("M 18 60 Q 14 40 22 30 Q 18 %d 28 %d Q 30 %d 34 %d Q 40 %d 44 30 Q 50 40 46 60 Z" % (top + 12, top, top + 8, top + 2, top + 10),
           "url(#fg%d)" % f, 2.6)
    o += R(20, 34, 24, 16, 5, "#4a4a58", 2.4) + R(20, 40, 24, 3, 1, "#d8603a", 0)
    o += C(28, 26, 2.4, "#fff6c8", 1.2) + C(36, 26, 2.4, "#fff6c8", 1.2)
    o += L("M 46 44 L 56 %d" % (30 if f else 34), INK, 4) + L("M 46 44 L 56 %d" % (30 if f else 34), "#8a5634", 2.4)
    o += P("M 52 %d L 60 %d L 58 %d Z" % (24 if f else 28, 26 if f else 30, 34 if f else 38), "#c8ccd4", 1.8)
    return o


def c_lavaelem(f):
    """a Lava Elemental: a hulking lump of molten rock with heavy fists"""
    g = grad("le%d" % f, [("0", "#ffe890", "1"), (".45", "#ff7a20", "1"), ("1", "#a8300c", "1")])
    o = g + E(32, 62, 22, 3, "#000000", 0, .3)
    o += P("M 10 62 Q 6 %d 22 %d Q 32 %d 42 %d Q 58 %d 54 62 Z" % (34 if f else 38, 16 if f else 20, 8 if f else 12, 16 if f else 20, 34 if f else 38),
           "url(#le%d)" % f, 3)
    for x, y in ((20, 40), (40, 30), (34, 50), (24, 26)):
        o += P(blob(x, y, 5, random.Random(x * 7 + y + f)), "#4a1a10", 1.4, .85)
    o += C(4 + (2 if f else 0), 44, 7, "#c84a14", 2.4) + C(60 - (2 if f else 0), 44, 7, "#c84a14", 2.4)   # fists
    o += C(27, 24, 2.8, "#fff6c8", 1.4) + C(38, 24, 2.8, "#fff6c8", 1.4)
    return o


def c_surger(f):
    """a Lava Surger: a molten wave with a fiery crest; stretched forward as it charges (frame 2)"""
    g = grad("su%d" % f, [("0", "#fff6b0", "1"), (".5", "#ff8a1c", "1"), ("1", "#c8300a", "1")])
    o = g + E(32, 61, 20, 3, "#000000", 0, .3)
    if f:
        o += P("M 2 58 Q 6 40 22 34 Q 40 26 58 34 Q 64 44 60 58 Z", "url(#su1)", 2.6)
        o += P("M 30 34 L 36 18 L 42 30 L 50 20 L 52 34 Z", "#ffb030", 2)
        for y in (40, 48):
            o += L("M 0 %d L 10 %d" % (y, y), "#ffd060", 2, .8)
    else:
        o += P("M 10 60 Q 6 36 24 26 Q 44 18 52 34 Q 58 46 54 60 Z", "url(#su0)", 2.6)
        o += P("M 24 26 L 28 10 L 34 22 L 40 12 L 44 24 Z", "#ffb030", 2)
    o += C(44, 38, 2.6, "#fff6c8", 1.4) + C(51, 40, 2.2, "#fff6c8", 1.4)
    return o


def c_firesworn(f):
    """a Firesworn: a little fire spirit with a dark ember heart, flickering"""
    g = grad("fs%d" % f, [("0", "#fff6c0", "1"), (".55", "#ffa030", ".95"), ("1", "#ff5010", ".7")])
    o = g + E(32, 61, 10, 2.5, "#000000", 0, .25)
    tips = "M 18 50 Q 14 30 22 %d Q 26 30 30 %d Q 34 28 38 %d Q 44 30 46 50 Q 32 60 18 50 Z" % ((16, 8, 18) if f else (20, 12, 14))
    o += P(tips, "url(#fs%d)" % f, 2.4)
    o += C(32, 42, 6, "#3a120a", 1.6) + C(32, 42, 2.6, "#ff6a2a", 0)
    o += C(28, 34, 1.8, INK, 0) + C(36, 34, 1.8, INK, 0)
    return o


def c_giant(f):
    """a Molten Giant: asleep, a hunched boulder with glowing seams (frame 1); awake, fists up (frame 2)"""
    o = E(32, 62, 28, 3.5, "#000000", 0, .3)
    rock, dark = "#5a2c22", "#3a1a14"
    if not f:
        o += P(blob(32, 42, 24, random.Random(11), 9, .12), rock, 3)
        o += L("M 14 40 L 24 46 L 30 40 L 40 48 L 50 42", "#ff6a1a", 2.4, .9)
        o += L("M 24 30 Q 27 32 30 30 M 36 30 Q 39 32 42 30", INK, 2)            # sleeping eyes
        o += P("M 50 14 L 56 14 L 50 20 L 56 20", "none", 1.8).replace('fill="none"', 'fill="none"')
    else:
        o += R(16, 46, 12, 16, 4, dark, 2.6) + R(36, 46, 12, 16, 4, dark, 2.6)
        o += P(blob(32, 34, 18, random.Random(13), 8, .12), rock, 3)
        o += C(8, 14, 9, rock, 2.6) + C(56, 14, 9, rock, 2.6)
        o += L("M 14 30 L 10 20 M 50 30 L 54 20", rock, 7) + L("M 14 30 L 10 20 M 50 30 L 54 20", INK, 1.6, .5)
        o += L("M 20 36 L 28 42 L 36 34 L 44 40", "#ff6a1a", 2.6) + L("M 20 36 L 28 42 L 36 34 L 44 40", "#ffd060", 1, .8)
        o += C(26, 26, 3, "#ffd060", 1.4) + C(38, 26, 3, "#ffd060", 1.4)
    return o


def c_charge():
    """the Demolitionist's charge: a little powder keg with a fizzing fuse"""
    o = E(32, 58, 14, 3, "#000000", 0, .3)
    o += R(18, 30, 28, 26, 5, "#6a4024", 2.6) + R(18, 36, 28, 4, 1, "#9aa0aa", 1.4) + R(18, 48, 28, 4, 1, "#9aa0aa", 1.4)
    o += L("M 32 30 Q 36 22 42 18", INK, 2.4) + P(star(6, 7, 3, 44, 14), "#ffe060", 1.4) + C(44, 14, 2, "#ffffff", 0)
    return o


def c_flame():
    """a tongue of fire (the Lava Elemental's trail)"""
    g = grad("fl", [("0", "#fff2a0", "1"), (".5", "#ff9a2a", ".95"), ("1", "#ff4a10", ".5")])
    return g + P("M 16 62 Q 10 40 22 30 Q 22 42 28 40 Q 24 22 34 8 Q 36 28 44 30 Q 42 40 48 36 Q 54 50 46 62 Z", "url(#fl)", 2)


def c_sonflame(f):
    """a Son of Flame: Ragnaros's servant, a tall fire spirit with a dark molten core, arms up and burning"""
    g = grad("sf%d" % f, [("0", "#fff6c0", "1"), (".5", "#ffa030", "1"), ("1", "#e2400e", ".95")])
    o = g + E(32, 62, 16, 3, "#000000", 0, .3)
    k = 2 if f else 0
    body = ("M 20 62 Q 16 46 22 34 Q 14 %d 10 %d Q 20 %d 26 26 Q 24 %d 32 %d Q 40 %d 38 26 Q 44 %d 54 %d Q 50 %d 42 34 Q 48 46 44 62 Z"
            % (26 - k, 14 + k, 20, 14 + k, 4 - k, 14 - k, 20, 14 - k, 26 + k))
    o += P(body, "url(#sf%d)" % f, 2.6)
    o += P("M 26 60 Q 24 46 28 38 Q 32 34 36 38 Q 40 46 38 60 Z", "#3a120a", 1.8)          # the dark molten core
    o += L("M 28 52 L 32 46 L 36 52", "#ff8a2a", 2, .9)
    o += E(27.5, 24, 3, 2.2, "#fff6c8", 1.4) + E(36.5, 24, 3, 2.2, "#fff6c8", 1.4)        # eyes
    o += C(27.5, 24, 1.1, INK, 0) + C(36.5, 24, 1.1, INK, 0)
    o += L("M 26 19 L 30 21 M 38 19 L 34 21", INK, 1.6)                                   # an angry brow
    return o


CREATURE_FN = {"kobold": c_kobold, "geomancer": c_geomancer, "bat": c_bat,
               "ambusher": lambda f: c_dwarf(f, "#3a3a3a", "#6a4a3a", "#c9a14a"),
               "taskmaster": lambda f: c_dwarf(f, "#2a2a2a", "#4a4a58", "#d8603a"),
               "lavaspawn": c_lavaspawn, "anvilrage": c_anvilrage, "demolitionist": c_demolitionist, "fireguard": c_fireguard,
               "lavaelem": c_lavaelem, "surger": c_surger, "firesworn": c_firesworn, "giant": c_giant,
               "sonflame": c_sonflame}


def creatures():
    o = ""
    for i, name in enumerate(CREATURES):
        if name in CREATURE_FN:
            f = 0 if i == 0 or CREATURES[i - 1] != name else 1
            svg = CREATURE_FN[name](f)
        else:
            svg = {"hammer": c_hammer, "candle": c_candle, "stars": c_stars, "swirl": c_swirl, "charge": c_charge, "flame": c_flame}[name]()
        o += '<g transform="translate(%d %d)">%s</g>' % ((i % 8) * 64, (i // 8) * 64, svg)
    return o


# ---------------------------------------------------------------- props (64 px cells)
def p_ladder():
    o = ""
    for x in (14, 50):
        o += R(x - 4, -2, 8, 68, 3, WOOD, 2.4)
    for y in (8, 24, 40, 56):
        o += R(12, y - 3, 40, 6, 2.5, WOOD2, 2.2)
    o += C(14, 8, 1.6, "#d8d2c6", 0) + C(50, 8, 1.6, "#d8d2c6", 0) + C(14, 40, 1.6, "#d8d2c6", 0) + C(50, 40, 1.6, "#d8d2c6", 0)
    return o


def p_rail():
    o = R(0, 54, 64, 6, 2, IRON, 2.2) + L("M 2 55.5 L 62 55.5", IRON2, 1.4)
    for x in (8, 32, 56):
        o += R(x - 6, 58, 12, 6, 1.5, WOOD3, 1.8)
    return o


def p_cart():
    o = p_rail()
    o += P("M 6 26 L 58 26 L 52 50 L 12 50 Z", "#7c5a3c", 2.6)
    o += R(4, 22, 56, 8, 3, IRON, 2.4) + L("M 8 24 L 56 24", IRON2, 1.6)
    for x in (24, 40):
        o += L("M %d 30 L %d 49" % (x, x - (1 if x < 32 else -1)), "#5e422b", 2)
    o += C(18, 53, 5.5, "#4a4f58", 2.2) + C(46, 53, 5.5, "#4a4f58", 2.2) + C(18, 53, 1.8, IRON2, 0) + C(46, 53, 1.8, IRON2, 0)
    for x, y, c in ((18, 20, "#e07f37"), (30, 16, "#c3c8c2"), (42, 19, "#e07f37"), (25, 22, "#c3c8c2")):
        o += C(x, y, 5, c, 1.8)
    return o


def p_cage():
    o = R(4, 4, 56, 56, 4, "none", 4)
    o += R(4, 4, 56, 56, 4, "#000000", 0, .25)
    for x in (16, 28, 40, 52):
        o += L("M %d 6 L %d 58" % (x, x), INK, 3.5) + L("M %d 6 L %d 58" % (x, x), "#c9a14a", 2)
    o += R(2, 2, 60, 8, 3, "#c9a14a", 2.4) + R(2, 54, 60, 8, 3, "#c9a14a", 2.4)
    o += L("M 32 -2 L 32 2", INK, 3)
    return o


def p_shaft():
    o = R(0, 0, 64, 64, 0, "#2b2a30", 0)
    for y in (0, 32):
        for x in (0, 32):
            ox = 16 if y == 32 else 0
            o += R((x + ox) % 64 - (32 if (x + ox) >= 64 else 0) + 2, y + 2, 28, 28, 4, "#3d3b44", 2.2)
    o += R(26, 0, 12, 64, 0, "#4d4a3a", 0, .9) + L("M 32 0 L 32 64", "#7d7458", 2)
    return o


def p_bedrock():
    rng = random.Random("bedrock")
    o = R(0, 0, 64, 64, 0, "#2e2c33", 0)
    for _ in range(6):
        o += P(blob(rng.uniform(8, 56), rng.uniform(8, 56), rng.uniform(8, 12), rng), "#3b3941", 2)
    return o + R(1, 1, 62, 62, 6, "none", 2, .4)


def p_plain(kind):
    rng = random.Random("plain" + kind)
    o = R(0, 0, 64, 64, 0, "#d8d8d8", 0)
    o += P("M 0 0 L 64 0 L 60 4 L 4 4 L 4 60 L 0 64 Z", "#ffffff", 0, .6)
    o += P("M 64 64 L 0 64 L 4 60 L 60 60 L 60 4 L 64 0 Z", "#a8a8a8", 0, .7)
    o += R(1, 1, 62, 62, 7, "none", 2, .28)
    o += P(blob(30, 32, 16, rng, 8, .15), "#efefef", 2, .45)
    if kind == "ore":
        for x, y, s in ((20, 22, 9), (42, 18, 7), (34, 40, 10), (16, 46, 6), (50, 44, 7)):
            o += P(blob(x, y, s, rng, 6, .28), "#ffffff", 2.2) + shine(x - 2, y - 3, 3, 1.6, -30, .9)
    if kind == "gem":
        o += P("M 24 46 L 24 26 L 32 16 L 40 26 L 40 46 Z", "#ffffff", 2.2) + P(star(4, 7, 1.8, 48, 16), "#ffffff", 0)
    return o


def p_sulfuron():
    o = p_plain("rock").replace("#d8d8d8", "#a8641c")
    for x, y in ((14, 20), (40, 14), (30, 44), (52, 40)):
        o += L("M %d %d l 8 6 l -4 8" % (x, y), "#ffd060", 2.4)
    return o


def p_hover():
    o = R(3, 3, 58, 58, 8, "none", 0)
    o += '<rect x="3" y="3" width="58" height="58" rx="8" fill="none" stroke="#000000" stroke-width="6" opacity=".5"/>'
    o += '<rect x="3" y="3" width="58" height="58" rx="8" fill="none" stroke="#fff4c8" stroke-width="3"/>'
    for x, y, a in ((3, 3, 0), (61, 3, 90), (61, 61, 180), (3, 61, 270)):
        o += '<path d="M %d %d l 12 0 M %d %d l 0 12" stroke="#ffd25a" stroke-width="5" stroke-linecap="round" transform="rotate(%d %d %d)"/>' % (x, y, x, y, a, x, y)
    return o


def p_dot():
    return C(32, 32, 9, "#fff2b8", 3) + C(30, 30, 3, "#ffffff", 0)


def p_glint():
    g = grad("gl", [("0", "#ffffff", "1"), (".35", "#fff6c8", ".55"), ("1", "#ffd060", "0")])
    return g + C(32, 32, 30, "url(#gl)", 0) + P(star(4, 26, 3.5, 32, 32), "#ffffff", 0, .95)


def p_dash():
    return R(4, 28, 24, 8, 4, "#ffd24a", 2) + R(36, 28, 24, 8, 4, "#ffd24a", 2)


def p_warn():
    return C(32, 32, 20, "#e8505b", 3) + R(29, 18, 6, 18, 3, "#ffffff", 0) + C(32, 43, 3.4, "#ffffff", 0)


def p_loot():
    o = P("M 18 30 Q 14 54 32 56 Q 50 54 46 30 Z", "#c9a36a", 2.6)
    o += P("M 20 30 Q 32 22 44 30 L 40 24 Q 32 18 24 24 Z", "#a8834e", 2.4) + L("M 22 30 Q 32 34 42 30", "#6a4a26", 2.2)
    o += C(30, 44, 4, "#e07f37", 1.6) + C(37, 47, 3.4, "#c3c8c2", 1.6)
    return o


PROP_FN = {"ladder": p_ladder, "cart": p_cart, "cage": p_cage, "shaft": p_shaft, "bedrock": p_bedrock,
           "rock": lambda: p_plain("rock"), "ore": lambda: p_plain("ore"), "gem": lambda: p_plain("gem"),
           "sulfuron": p_sulfuron, "rail": p_rail, "hover": p_hover, "dot": p_dot, "glint": p_glint, "dash": p_dash,
           "warn": p_warn, "loot": p_loot}


def props():
    o = ""
    for i, name in enumerate(PROPS):
        o += '<g transform="translate(%d %d)">%s</g>' % ((i % 4) * 64, (i // 4) * 64, PROP_FN[name]())
    return o


# ---------------------------------------------------------------- cracks (256 x 64: stage 1, 2, 3, loose hairline)
def cracks():
    o = ""
    paths = [
        ["M 30 6 L 34 18 L 28 28"],
        ["M 30 6 L 34 18 L 28 28 L 36 40", "M 34 18 L 48 22 L 56 34", "M 28 28 L 14 30"],
        ["M 30 6 L 34 18 L 28 28 L 36 40 L 30 56", "M 34 18 L 48 22 L 56 34 L 60 46", "M 28 28 L 14 30 L 6 42",
         "M 36 40 L 48 50", "M 14 30 L 12 18 L 4 12", "M 48 22 L 54 10"],
    ]
    for i, ps in enumerate(paths):
        for d in ps:
            o += '<g transform="translate(%d 0)">' % (i * 64) + L(d, "#1b120c", 4.2, .85) + L(d, "#fff3dc", 1.2, .35) + '</g>'
    # the loose-rock hairline: fine diagonal cracks
    for d in ("M 8 14 L 22 28", "M 30 8 L 44 22 L 50 20", "M 14 40 L 28 54", "M 40 36 L 56 52"):
        o += '<g transform="translate(192 0)">' + L(d, "#1b120c", 2.4, .75) + '</g>'
    return o


# ---------------------------------------------------------------- HUD icons (32 px cells)
def h_paw(full):
    fill = "#ff9fb2" if full else "#4a3d46"
    o = E(16, 21, 8, 6.5, fill, 2.2)
    for dx, dy in ((-8, -5), (-3, -10), (3, -10), (8, -5)):
        o += E(16 + dx, 21 + dy, 3, 3.6, fill, 2)
    if full: o += shine(13, 19, 2.6, 1.5, -30, .8)
    return o


def h_lantern():
    g = grad("hl", [("0", "#fff7c8", "1"), ("1", "#ffb030", "0")])
    o = g + C(16, 18, 13, "url(#hl)", 0, .6)
    o += R(9, 9, 14, 17, 3, "#ffe08a", 2.2) + R(8, 6, 16, 4, 2, IRON, 2) + R(8, 25, 16, 4, 2, IRON, 2)
    o += E(16, 18, 3, 5, "#ff9d2a", 0) + L("M 12 6 Q 16 1 20 6", INK, 2)
    return o


def h_ladder():
    return R(8, 3, 4, 26, 2, WOOD, 1.8) + R(20, 3, 4, 26, 2, WOOD, 1.8) + R(8, 9, 16, 3, 1.5, WOOD2, 1.6) \
        + R(8, 16, 16, 3, 1.5, WOOD2, 1.6) + R(8, 23, 16, 3, 1.5, WOOD2, 1.6)


def h_cart():
    return P("M 4 10 L 28 10 L 25 23 L 7 23 Z", "#7c5a3c", 2.2) + R(3, 8, 26, 4, 2, IRON, 2) \
        + C(10, 25, 3.2, "#4a4f58", 1.8) + C(22, 25, 3.2, "#4a4f58", 1.8) + C(12, 7, 3, "#e07f37", 1.6) + C(19, 6, 3, "#c3c8c2", 1.6)


def h_lockbox():
    return R(5, 11, 22, 15, 3, "#8a5634", 2.2) + P("M 5 13 Q 16 3 27 13 Z", "#a86a3e", 2.2) + R(5, 15, 22, 3, 1, GOLD, 1.4) \
        + R(13, 15, 6, 7, 1.5, GOLD, 1.6) + C(16, 19, 1, INK, 0)


def h_glimmer():
    o = P("M 6 13 L 11 6 L 21 6 L 26 13 L 16 27 Z", "#ffe27a", 2.2)
    o += L("M 6 13 L 26 13", INK, 1.6) + L("M 11 6 L 14 13 L 16 27 L 18 13 L 21 6", INK, 1.2, .8)
    o += P("M 8 13 L 12 8 L 13 13 Z", "#ffffff", 0, .9) + P(star(4, 5, 1.2, 25, 6), "#ffffff", 0)
    return o


def h_pouch():
    return P("M 9 12 Q 4 28 16 28 Q 28 28 23 12 Z", "#c9a36a", 2.2) + P("M 10 12 Q 16 7 22 12 L 20 8 Q 16 5 12 8 Z", "#a8834e", 2) \
        + L("M 11 12 Q 16 15 21 12", "#6a4a26", 1.8)


def h_cat():
    o = P("M 7 14 L 8 4 L 14 9 Z", "#f5a04a", 1.8) + P("M 25 14 L 24 4 L 18 9 Z", "#f5a04a", 1.8)
    o += E(16, 17, 11, 9, "#f5a04a", 2) + C(12, 16, 1.6, INK, 0) + C(20, 16, 1.6, INK, 0)
    o += R(9, 4, 14, 5, 2, "#e0b23a", 1.6) + E(16, 2.5, 1.5, 2.5, "#ffcf5a", 0)
    return o


def h_record():
    return P(star(5, 12, 5.5, 16, 17), GOLD, 2.2) + shine(13, 13, 2.5, 1.4, -30, .8)


def h_rope():
    d = "M 16 2 Q 10 10 16 16 Q 22 22 16 30"
    return L(d, INK, 6) + L(d, "#d8b07a", 3.5) + L("M 14 7 L 18 9 M 14 15 L 18 17 M 14 23 L 18 25", "#8a6a3e", 1.4)


def h_clock():
    return C(16, 16, 12, "#fff3d0", 2.2) + L("M 16 16 L 16 9 M 16 16 L 21 18", INK, 2.2)


def h_skull():
    return C(16, 14, 10, "#f2ead8", 2.2) + R(11, 20, 10, 7, 2, "#f2ead8", 2) + C(12, 14, 2.8, INK, 0) + C(20, 14, 2.8, INK, 0)


def h_star():
    return P(star(4, 13, 3.5, 16, 16), "#fff3a0", 1.6)


def h_arrow():
    return P("M 6 10 L 26 10 L 16 26 Z", GOLD, 2.2)


def h_lift():
    return R(7, 4, 18, 24, 2, "none", 2.2) + L("M 12 5 L 12 27 M 16 5 L 16 27 M 20 5 L 20 27", "#c9a14a", 1.6) \
        + R(5, 3, 22, 4, 1.5, "#c9a14a", 1.6) + R(5, 25, 22, 4, 1.5, "#c9a14a", 1.6)


HUD_FN = {"paw": lambda: h_paw(True), "pawEmpty": lambda: h_paw(False), "lantern": h_lantern, "ladder": h_ladder,
          "cart": h_cart, "lockbox": h_lockbox, "glimmer": h_glimmer, "pouch": h_pouch, "cat": h_cat,
          "record": h_record, "rope": h_rope, "clock": h_clock, "skull": h_skull, "star": h_star, "arrow": h_arrow,
          "lift": h_lift}


def hud():
    o = ""
    for i, name in enumerate(HUD):
        o += '<g transform="translate(%d %d)">%s</g>' % ((i % 8) * 32, (i // 8) * 32, HUD_FN[name]())
    return o


# ---------------------------------------------------------------- the miner (drawn on the cat's own 256 canvas)
def helmet():
    """the candle helmet in the cat frame's coordinates (256 = the cat's size): a leather and brass
    miner's cap between the ears, a candle on its front with a small flame"""
    o = ""
    o += P("M 74 84 Q 76 40 128 36 Q 180 40 182 84 Z", "#8a5a34", 6)            # dome
    o += P("M 92 60 Q 104 46 124 44", "none", 0) + L("M 92 64 Q 102 48 122 45", "#b07a48", 7, .9)
    o += L("M 128 37 L 128 84", "#6d4426", 4, .8)
    o += R(64, 78, 128, 16, 8, "#c9a14a", 6)                                    # brass brim
    o += L("M 72 82 L 184 82", "#f3d27a", 3, .9)
    for x in (88, 168):
        o += C(x, 86, 3.4, "#fff2c0", 0)
    o += R(116, 14, 24, 34, 5, "#f6ecd2", 5)                                    # the candle
    o += R(108, 44, 40, 10, 4, "#c9a14a", 5)
    o += P("M 120 20 Q 128 26 136 20", "none", 0) + L("M 118 22 Q 124 26 128 22", "#e7d9b6", 3, .9)
    o += P("M 128 -4 Q 140 8 134 16 Q 128 22 122 16 Q 116 8 128 -4 Z", "#ffb52e", 4)   # flame
    o += P("M 128 4 Q 133 10 130 14 Q 128 16 126 14 Q 123 10 128 4 Z", "#fff3a8", 0)
    # a little smaller and higher than drawn, so the brim sits above the eyes
    return '<g transform="translate(0 -4) translate(128 84) scale(0.9) translate(-128 -84)">%s</g>' % o


def pick_handle():
    """the pickaxe's wooden handle; the grip is the texture's centre (the rotation pivot)"""
    return R(28, 6, 8, 34, 4, WOOD, 3) + L("M 31 9 L 31 36", WOOD2, 2, .9) + R(26, 30, 12, 8, 3, "#5e3f27", 2.6)


def pick_head():
    """the pickaxe's head, pale so the game tints it by tier"""
    o = P("M 6 16 Q 30 2 58 16 Q 50 12 40 13 L 38 17 L 26 17 L 24 13 Q 14 12 6 16 Z", "#e6e6e6", 3)
    o += L("M 12 13 Q 30 5 52 13", "#ffffff", 2.4, .9)
    o += R(26, 9, 12, 12, 3, "#c8c8c8", 2.6)
    return o


# ---------------------------------------------------------------- the side panel, gauge and sign
def panel():
    o = R(4, 4, 248, 504, 18, "#2a211c", 8)
    o += R(14, 14, 228, 484, 12, "#1d1714", 4)
    rng = random.Random("panel")
    for _ in range(40):
        x, y = rng.uniform(24, 232), rng.uniform(24, 488)
        o += P(blob(x, y, rng.uniform(5, 12), rng), "#262019", 0, .9)
    # timber frame
    for x in (4, 236):
        o += R(x, 4, 16, 504, 6, WOOD3, 4) + L("M %d 10 L %d 500" % (x + 8, x + 8), WOOD, 2, .7)
    for y in (4, 492):
        o += R(4, y, 248, 16, 6, WOOD, 4) + L("M 12 %d L 244 %d" % (y + 8, y + 8), WOOD2, 2, .7)
    for x, y in ((12, 12), (244, 12), (12, 500), (244, 500), (12, 256), (244, 256)):
        o += C(x, y, 4, "#c9c3b8", 2) + C(x - 1, y - 1, 1.3, "#ffffff", 0)
    return o


GAUGE_COLORS = ["#6bad42", "#d9a95c", "#848a94", "#73859e", "#a85a42", "#4b4442", "#5a2a24", "#d9692a", "#b3261a", "#ff8a1c"]
GAUGE_ROWS = [(0, 11), (12, 49), (50, 94), (95, 144), (145, 194), (195, 244), (245, 299), (300, 344), (345, 394), (395, 404)]


def gauge():
    """the depth gauge: the ten biomes as coloured bands, top to bottom, scaled to their rows (32 x 512)"""
    o = ""
    top, h = 6, 500
    for (a, b), col in zip(GAUGE_ROWS, GAUGE_COLORS):
        y0, y1 = top + h * a / 405, top + h * (b + 1) / 405
        o += '<rect x="6" y="%.2f" width="20" height="%.2f" fill="%s"/>' % (y0, y1 - y0, col)
        o += '<rect x="6" y="%.2f" width="20" height="1.2" fill="#000000" opacity=".45"/>' % y0
    o += R(6, top, 20, h, 6, "none", 3.5)
    o += L("M 10 %d L 10 %d" % (top + 4, top + h - 4), "#ffffff", 2, .35)
    return o


def sign():
    """the Deepdelve sign: a mine timber plank with a lantern (512 x 128, shown at 306 x 58)"""
    o = P("M 12 26 Q 8 18 18 16 L 494 12 Q 504 16 500 28 L 502 100 Q 506 112 494 114 L 20 118 Q 8 114 10 102 Z", "#7a4f2e", 6)
    o += L("M 26 40 Q 200 34 486 38", "#a06a3e", 4, .8) + L("M 30 70 Q 240 78 482 68", "#5e3c22", 3, .6)
    o += L("M 24 98 Q 260 92 490 98", "#a06a3e", 3, .6)
    o += R(36, 26, 440, 76, 16, "#3a2418", 4)
    # the lantern hangs on the left, where the game's icon would be (the Back button sits on the right)
    g = grad("sg", [("0", "#fff4c0", ".95"), (".5", "#ffb84a", ".35"), ("1", "#ff8a1c", "0")])
    o += g + C(60, 64, 40, "url(#sg)", 0)
    o += R(48, 46, 24, 34, 5, "#ffe08a", 4) + R(44, 40, 32, 8, 3, IRON, 3.5) + R(44, 78, 32, 8, 3, IRON, 3.5)
    o += E(60, 63, 5, 9, "#ff9d2a", 0) + L("M 52 40 Q 60 28 68 40", INK, 3.5)
    for x, y in ((24, 24), (490, 22), (24, 106), (492, 104)):
        o += C(x, y, 5, "#c9c3b8", 2.5) + C(x - 1.5, y - 1.5, 1.6, "#ffffff", 0)
    return o


# ---------------------------------------------------------------- the sky over the mine (512 x 128, over rows -4 to -1)
def tree(x, y, s, col, dark):
    o = R(x - 4 * s, y - 6 * s, 8 * s, 22 * s, 3 * s, "#6a4428", 2.4)
    o += C(x, y - 22 * s, 18 * s, col, 2.6) + C(x - 14 * s, y - 12 * s, 13 * s, col, 2.6) + C(x + 14 * s, y - 12 * s, 13 * s, col, 2.6)
    o += C(x - 4 * s, y - 28 * s, 7 * s, dark, 0, .35) + shine(x - 8 * s, y - 30 * s, 5 * s, 3 * s, -30, .35)
    return o


def sky():
    o = lin("sk", [("0", "#7fc4ef", "1"), ("1", "#cdeaf7", "1")]) + '<rect width="512" height="128" fill="url(#sk)"/>'
    o += E(120, 34, 34, 10, "#ffffff", 0, .8) + E(140, 28, 20, 10, "#ffffff", 0, .8) + E(410, 22, 30, 8, "#ffffff", 0, .75)
    o += P("M -10 128 Q 60 70 140 96 Q 220 60 300 92 Q 380 64 450 90 Q 500 74 530 96 L 530 128 Z", "#7bb85a", 0, .9)
    for x, s in ((30, .9), (70, 1.1), (120, .8), (420, 1.0), (470, 1.2), (505, .9)):
        o += tree(x, 116, s, "#3f8f3a", "#2a6a2a")
    # the Fargodeep Mine entrance over the mouth (columns 6 to 10 = x 192 to 352)
    o += P("M 150 128 Q 170 74 262 66 Q 354 74 374 128 Z", "#8d5c35", 4)
    o += P("M 160 128 Q 178 84 262 76 Q 346 84 364 128 Z", "#6a4126", 0, .5)
    o += R(198, 80, 128, 50, 0, "#24180f", 0)                                    # the dark way in
    o += R(186, 72, 152, 14, 4, WOOD, 4) + L("M 192 78 L 332 78", WOOD2, 2.5, .8)
    for x in (186, 324):
        o += R(x, 78, 14, 52, 3, WOOD3, 4)
    o += R(232, 52, 60, 22, 4, "#e8d6a8", 3.5)
    o += L("M 240 60 L 284 60 M 240 66 L 270 66", "#7a5a3a", 2.4, .8)          # the mine's sign
    o += L("M 196 86 L 196 110", "#3b2620", 2.4)
    g = grad("ml", [("0", "#fff2b0", ".9"), ("1", "#ffb030", "0")])
    o += g + C(196, 112, 12, "url(#ml)", 0) + R(191, 106, 10, 12, 2.5, "#ffe08a", 2.4)
    return o


# ---------------------------------------------------------------- the Hub: the surface at the Fargodeep Mine (1024 x 512)
def dwarf(x, y):
    """Prospector Ironband: a dwarf miner with a big beard and a lamp cap, by his crates"""
    o = ""
    o += E(x, y + 2, 40, 9, "#000000", 0, .25)
    o += R(x - 30, y - 70, 60, 64, 22, "#4a6aa8", 5)                   # coat
    o += R(x - 34, y - 26, 68, 14, 6, "#6b4426", 5)                    # belt
    o += R(x - 8, y - 26, 16, 14, 3, GOLD, 4)
    o += R(x - 26, y - 14, 20, 16, 5, "#5a3a22", 5) + R(x + 6, y - 14, 20, 16, 5, "#5a3a22", 5)   # boots
    o += C(x, y - 96, 30, "#f2c29a", 5)                                 # head
    o += P("M %s %s Q %s %s %s %s Q %s %s %s %s Q %s %s %s %s Z" % (x - 30, y - 96, x - 34, y - 54, x, y - 40, x + 34, y - 54,
                                                                    x + 30, y - 96, x, y - 80, x - 30, y - 96), "#c46a2e", 5)   # beard
    o += L("M %s %s Q %s %s %s %s" % (x - 16, y - 70, x, y - 60, x + 16, y - 70), "#9a4e1e", 3, .8)
    o += E(x - 10, y - 92, 6, 3, "#c46a2e", 3) + E(x + 10, y - 92, 6, 3, "#c46a2e", 3)    # moustache
    o += C(x - 11, y - 104, 3.6, INK, 0) + C(x + 11, y - 104, 3.6, INK, 0)
    o += E(x, y - 98, 6, 5, "#e8a07a", 3)                               # nose
    o += P("M %s %s Q %s %s %s %s Z" % (x - 32, y - 108, x, y - 150, x + 32, y - 108), "#8a5a34", 5)   # cap
    o += R(x - 36, y - 112, 72, 10, 5, "#c9a14a", 4)
    o += R(x - 6, y - 140, 12, 16, 3, "#f6ecd2", 3.5) + E(x, y - 146, 5, 7, "#ffb52e", 3)
    # a pickaxe over his shoulder
    o += L("M %s %s L %s %s" % (x + 26, y - 30, x + 58, y - 128), INK, 10) + L("M %s %s L %s %s" % (x + 26, y - 30, x + 58, y - 128), WOOD, 6)
    o += P("M %s %s Q %s %s %s %s L %s %s Q %s %s %s %s Z" % (x + 30, y - 128, x + 60, y - 150, x + 88, y - 120, x + 62, y - 124,
                                                               x + 58, y - 132, x + 30, y - 128), "#c8ccd4", 4)
    o += C(x + 34, y - 56, 9, "#f2c29a", 4) + C(x - 34, y - 56, 9, "#f2c29a", 4)   # hands
    return o


def crate(x, y, w, h, col="#b98048"):
    o = R(x, y, w, h, 4, col, 4) + L("M %s %s L %s %s M %s %s L %s %s" % (x + 4, y + 4, x + w - 4, y + h - 4, x + w - 4, y + 4, x + 4, y + h - 4), "#7a5230", 3, .8)
    return o + R(x, y, w, h, 4, "none", 4)


def surface():
    o = lin("sky", [("0", "#6fb9ec", "1"), (".7", "#bfe5f6", "1"), ("1", "#e6f5fb", "1")]) + '<rect width="1024" height="512" fill="url(#sky)"/>'
    o += C(860, 70, 34, "#fff1a8", 0, .9) + C(860, 70, 50, "#fff6cc", 0, .3)
    for x, y, s in ((140, 70, 1), (520, 50, .8), (720, 96, .7)):
        o += E(x, y, 60 * s, 16 * s, "#ffffff", 0, .85) + E(x + 26 * s, y - 10 * s, 36 * s, 16 * s, "#ffffff", 0, .85)
    o += P("M -20 330 Q 120 220 260 280 Q 400 200 560 270 Q 720 210 860 270 Q 960 240 1044 270 L 1044 512 L -20 512 Z", "#6aa84c", 0, .7)
    for x, s in ((40, 1.4), (110, 1.1), (900, 1.3), (970, 1.6), (1010, 1.0), (840, .9)):
        o += tree(x, 330, s * 1.6, "#3c8a37", "#286628")
    # the hill and the mine mouth
    o += P("M 120 420 Q 160 230 330 210 Q 500 230 540 420 Z", "#8d5c35", 6)
    o += P("M 150 420 Q 190 260 330 244 Q 470 260 510 420 Z", "#7a4c2a", 0, .6)
    o += P("M 130 300 Q 180 236 330 218 Q 480 236 530 300 Q 470 250 330 240 Q 190 250 130 300 Z", "#62b03c", 4)
    for x in range(150, 520, 22):
        o += L("M %d 290 l %d -14" % (x, random.Random(x).randint(-4, 4)), "#3f8f2a", 3)
    o += P("M 250 420 L 250 330 Q 250 290 330 288 Q 410 290 410 330 L 410 420 Z", "#1a120c", 6)
    o += P("M 262 420 L 262 336 Q 262 302 330 300 Q 398 302 398 336 L 398 420 Z", "#2a1d14", 0)
    o += R(236, 300, 188, 22, 6, WOOD, 6) + L("M 244 310 L 416 310", WOOD2, 3, .8)
    for x in (236, 400):
        o += R(x, 310, 24, 116, 5, WOOD3, 6)
    o += R(286, 260, 88, 34, 6, "#e8d6a8", 5) + L("M 298 272 L 362 272 M 298 282 L 344 282", "#7a5a3a", 3, .8)
    # ground and rails out of the mouth
    o += P("M -20 410 Q 300 396 520 404 Q 760 396 1044 406 L 1044 512 L -20 512 Z", "#78bd4f", 6)
    o += P("M -20 440 Q 300 430 520 436 Q 760 430 1044 438 L 1044 512 L -20 512 Z", "#69ad44", 0, .8)
    for i in range(18):
        rx = 300 + i * 30
        o += R(rx - 14, 420 + i * 1.2, 28, 8, 2, WOOD3, 3)
    o += L("M 300 418 Q 520 424 840 446", IRON, 6) + L("M 300 432 Q 520 438 840 462", IRON, 6)
    # the mine cart full of ore
    cx, cy = 430, 420
    o += P("M %d %d L %d %d L %d %d L %d %d Z" % (cx - 56, cy - 62, cx + 56, cy - 62, cx + 46, cy - 14, cx - 46, cy - 14), "#7c5a3c", 6)
    o += R(cx - 62, cy - 70, 124, 14, 5, IRON, 5) + L("M %d %d L %d %d" % (cx - 56, cy - 64, cx + 56, cy - 64), IRON2, 3)
    for x, y, c in ((-30, -76, "#e07f37"), (-8, -84, "#c3c8c2"), (16, -78, "#e07f37"), (34, -72, "#a0644f"), (0, -72, "#e07f37")):
        o += C(cx + x, cy + y, 11, c, 4) + shine(cx + x - 3, cy + y - 4, 4, 2, -30, .8)
    o += C(cx - 28, cy - 8, 12, "#4a4f58", 5) + C(cx + 28, cy - 8, 12, "#4a4f58", 5)
    # the lantern post
    o += R(616, 250, 12, 170, 4, WOOD3, 5) + R(600, 250, 44, 10, 4, WOOD, 4) + L("M 636 260 L 636 276", INK, 3)
    o += R(624, 276, 24, 30, 5, "#ffe08a", 4) + R(620, 272, 32, 8, 3, IRON, 3.5) + R(620, 302, 32, 8, 3, IRON, 3.5)
    o += E(636, 290, 4, 8, "#ff9d2a", 0)
    # Prospector Ironband's crate shop
    o += crate(652, 340, 70, 64) + crate(716, 364, 58, 44, "#a87040") + crate(672, 300, 50, 42, "#c48a50")
    o += R(644, 300, 140, 10, 4, "#a8282a", 4)
    o += dwarf(728, 410)
    # the notice board
    o += R(796, 300, 10, 120, 3, WOOD3, 4) + R(846, 300, 10, 120, 3, WOOD3, 4)
    o += R(784, 260, 84, 70, 6, WOOD, 5) + R(792, 268, 68, 54, 4, "#b98048", 0)
    o += R(798, 272, 26, 32, 2, "#f3ead2", 2.6) + R(830, 276, 24, 22, 2, "#f6e2b0", 2.6) + P(star(5, 5, 2.4, 811, 270), "#e8505b", 1.6)
    o += L("M 802 282 L 820 282 M 802 290 L 816 290", "#7a6a50", 1.8)
    # flowers and pebbles in the grass
    rng = random.Random("flowers")
    for _ in range(26):
        x, y = rng.uniform(0, 1024), rng.uniform(440, 500)
        o += C(x, y, 4.5, rng.choice(("#ffe36a", "#ff9fc4", "#ffffff")), 2) + C(x, y, 1.6, "#ff9d3a", 0)
    return o


# ---------------------------------------------------------------- (M7) the Venture Co. drill rig (256 x 128: two 128 px frames)
def drill_frame(f):
    """a Venture Co. drill rig: a red and yellow steam derrick with a spinning bit and a puff of smoke"""
    o = E(64, 122, 46, 5, "#000000", 0, .3)
    o += P("M 34 120 L 50 30 L 78 30 L 94 120 Z", "none", 0)
    o += L("M 36 120 L 52 32 M 92 120 L 76 32 M 44 80 L 84 80 M 40 100 L 88 100 M 48 56 L 80 56", INK, 7)
    o += L("M 36 120 L 52 32 M 92 120 L 76 32 M 44 80 L 84 80 M 40 100 L 88 100 M 48 56 L 80 56", "#c8402a", 4)
    o += R(46, 22, 36, 14, 4, "#ffcf3f", 4)                                   # the Venture Co. head
    o += R(54, 26, 20, 6, 2, "#c8402a", 0)
    o += R(26, 92, 30, 26, 5, "#6a6a74", 4) + C(41, 105, 7, "#3a3a44", 3)     # the boiler
    o += R(30, 74, 8, 20, 2, "#4a4a54", 3)                                    # its stack
    puff = (0, 0) if f == 0 else (4, -8)
    o += C(34 + puff[0], 62 + puff[1], 8, "#d8d8de", 3, .9) + C(42 + puff[0], 54 + puff[1], 6, "#e8e8ee", 3, .85)
    o += L("M 64 36 L 64 112", INK, 8) + L("M 64 36 L 64 112", "#9aa0aa", 5)  # the shaft
    a = 0 if f == 0 else 1
    for k in range(3):                                                          # the bit's spiral
        y = 106 + k * 5 + (2 if a else 0)
        o += L("M 56 %d L 72 %d" % (y, y + 3), INK, 3.4) + L("M 56 %d L 72 %d" % (y, y + 3), "#d8dce4", 1.6)
    o += P("M 56 120 L 72 120 L 64 128 Z", "#d8dce4", 3)
    for x, y in ((50, 124), (78, 122)) if f == 0 else ((46, 122), (82, 124)):
        o += C(x, y, 2.4, "#8a6a4a", 1.4)                                       # flying chips
    return o


def drill():
    return drill_frame(0) + '<g transform="translate(128 0)">' + drill_frame(1) + '</g>'


# ---------------------------------------------------------------- Ragnaros's chamber (M8)
# ragnaros.tga (512 x 256): two frames of 256 x 256: rising with Sulfuras at his side, and Sulfuras raised for
# the Wrath of Ragnaros. Drawn from the waist up: the lake hides the rest.
def rag_flames(rng, cx, cy, n, r, h, fill):
    o = ""
    for k in range(n):
        a = math.radians(-160 + 140 * k / max(1, n - 1))
        x, y = cx + math.cos(a) * r, cy + math.sin(a) * r
        hh = h * rng.uniform(0.75, 1.2)
        tip = (x + math.cos(a) * hh, y + math.sin(a) * hh - hh * 0.35)
        d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x - 9, y + 4, x - 12, y - hh * 0.4, tip[0], tip[1], x + 12, y - hh * 0.4, x + 9, y + 4)
        o += P(d, fill, 3)
    return o


def sulfuras(x, y, ang, s=1.0):
    """Sulfuras, Hand of Ragnaros: a long dark haft and a great molten hammer head, grip at (x, y)"""
    o = '<g transform="translate(%.1f %.1f) rotate(%.1f) scale(%.2f)">' % (x, y, ang, s)
    o += R(-5, -120, 10, 136, 4, "#2a1a16", 3)
    for yy in (-20, -60, -100): o += R(-7, yy - 5, 14, 9, 3, "#ffb030", 2.2)
    o += P("M -40 -150 L 36 -150 L 44 -134 L 36 -118 L -40 -118 L -48 -134 Z", "#3a2420", 4)
    o += P("M 36 -146 L 56 -158 L 46 -134 L 56 -110 L 36 -122 Z", "#5a3428", 3)
    o += R(-10, -156, 20, 44, 4, "#5a3428", 3)
    o += L("M -32 -142 L -22 -134 L -32 -126 M -14 -142 L -4 -134 L -14 -126", "#ff7a1a", 3)
    o += L("M -32 -142 L -22 -134 L -32 -126 M -14 -142 L -4 -134 L -14 -126", "#ffe890", 1.2)
    o += C(0, -134, 7, "#ffd060", 2.4) + C(0, -134, 3, "#fff6c8", 0)
    return o + "</g>"


def ragnaros_frame(f):
    rng = random.Random("rag%d" % f)
    fire, body, blur = "rgf%d" % f, "rgb%d" % f, "rbl%d" % f
    o = grad(fire, [("0", "#fff6c0", "1"), (".45", "#ffa030", "1"), ("1", "#e2400e", ".9")])
    o += grad(body, [("0", "#8a3a22", "1"), ("1", "#3a140c", "1")], "linearGradient", 'x1="0" y1="0" x2="0" y2="1"')
    o += '<defs><filter id="%s"><feGaussianBlur stdDeviation="6"/></filter></defs>' % blur
    o += '<g filter="url(#%s)">%s</g>' % (blur, E(128, 140, 110, 100, "#ff6a14", 0, .35))
    # the flaming mane behind the head
    o += rag_flames(rng, 128, 86, 9, 40, 44, "url(#%s)" % fire)
    # shoulders and chest, cut off at the lake
    o += P("M 30 256 Q 26 196 58 176 Q 92 160 128 162 Q 164 160 198 176 Q 230 196 226 256 Z", "url(#%s)" % body, 5)
    for pts in (((70, 200), (88, 214), (80, 236), (96, 254)), ((186, 200), (168, 214), (176, 236), (160, 254)),
                ((116, 182), (128, 200), (140, 184)), ((128, 210), (122, 230), (132, 252))):
        d = "M " + " L ".join("%d %d" % p for p in pts)
        o += L(d, INK, 8) + L(d, "#ff7a1a", 5) + L(d, "#ffe890", 2)
    # the left arm, a fist resting on the lake
    o += P("M 54 182 Q 26 196 20 236 Q 22 252 36 252 Q 48 236 66 206 Z", "#5a2216", 4)
    o += C(26, 240, 16, "#4a1a10", 4) + L("M 16 236 L 30 232 L 40 240", "#ff7a1a", 2.4)
    # the right arm and Sulfuras: at his side, or raised high for the Wrath
    if f == 0:
        o += P("M 200 182 Q 230 196 236 232 Q 232 248 218 246 Q 210 226 190 206 Z", "#5a2216", 4)
        o += sulfuras(226, 236, 8, 0.95) + C(226, 236, 15, "#4a1a10", 4)
    else:
        o += P("M 200 186 Q 236 178 234 150 Q 230 136 214 140 Q 208 162 186 170 Z", "#5a2216", 4)
        o += sulfuras(222, 148, -20, 0.68) + C(222, 148, 15, "#4a1a10", 4)
    # the head: dark rock, two great horns, a heavy brow, burning eyes, a beard of fire
    for side in (-1, 1):
        hx = 128 + side * 30
        d = "M %d 82 Q %d 40 %d 16 Q %d 44 %d 74 Z" % (hx, hx + side * 46, hx + side * 20, hx + side * 26, hx + side * 12)
        o += P(d, "#2e1a16", 4) + L("M %d 70 Q %d 44 %d 26" % (hx + side * 4, hx + side * 30, hx + side * 22), "#5a3a30", 3)
    o += P("M 92 96 Q 90 62 128 56 Q 166 62 164 96 Q 162 130 128 140 Q 94 130 92 96 Z", "#4a1e14", 5)
    o += P("M 96 88 Q 128 74 160 88 L 156 98 Q 128 88 100 98 Z", "#2e1410", 3)                   # the brow
    blink = 1.0 if f == 0 else 1.15
    for x in (112, 144):
        o += E(x, 102, 9 * blink, 5, "#ffe060", 2.6) + E(x, 102, 4, 2.4, "#fff6c8", 0)
    o += P("M 100 118 Q 128 112 156 118 Q 150 160 128 %d Q 106 160 100 118 Z" % (176 if f == 0 else 184), "url(#%s)" % fire, 3)   # the beard
    o += P("M 112 122 Q 128 %d 144 122 Q 128 128 112 122 Z" % (140 if f == 0 else 150), "#3a0a06", 2.4)                         # the mouth
    return o


def ragnaros():
    return "".join('<g transform="translate(%d 0)">%s</g>' % (f * 256, ragnaros_frame(f)) for f in (0, 1))


# chamber.tga (256 x 256, 4 x 4 cells of 64 px): the lake (2 frames), a glowing Sulfuron vein, Sulfuron
# bedrock (2 variants), a Lava Burst mark, a Sulfuron Shard, the chain ladder; UD.CHAMBER_ART lists them
CHAMBER = ["lake", "lake", "vein", "rock", "rock", "burst", "shard", "chain"]


def ch_rock(v):
    rng = random.Random("chrock%d" % v)
    o = R(0, 0, 64, 64, 0, "#5a2c14", 0)
    o += P("M 0 0 L 64 0 L 60 4 L 4 4 L 4 60 L 0 64 Z", "#8a4a20", 0, .55)
    o += P("M 64 64 L 0 64 L 4 60 L 60 60 L 60 4 L 64 0 Z", "#3a1a0c", 0, .6)
    o += R(1, 1, 62, 62, 7, "none", 2, .28)
    for _ in range(3):
        x, y = rng.uniform(10, 50), rng.uniform(10, 50)
        o += P(blob(x, y, rng.uniform(5, 9), rng), rng.choice(("#6a3418", "#4a220e")), 1.6, .9)
    x, y = rng.uniform(12, 30), rng.uniform(12, 30)
    o += L("M %.1f %.1f l 10 6 l -4 10 l 12 8" % (x, y), "#ff8a1a", 2.2, .7)
    return o


def ch_vein():
    o = ch_rock(0)
    for pts in (((6, 50), (20, 38), (30, 44), (44, 26), (58, 18)), ((14, 12), (26, 22), (22, 32))):
        d = "M " + " L ".join("%d %d" % p for p in pts)
        o += L(d, INK, 9) + L(d, "#ffb030", 6) + L(d, "#fff2a0", 2.4)
    for x, y, s in ((36, 40, 9), (46, 22, 7)):
        o += P("M %d %d L %d %d L %d %d L %d %d Z" % (x - s, y, x, y - s * 1.4, x + s, y, x, y + s * 0.8), "#ffc040", 2.4)
        o += P("M %d %d L %d %d L %d %d Z" % (x - s * 0.5, y, x, y - s, x, y), "#fff2a0", 0, .9)
    return o


def ch_lake(f):
    rng = random.Random("lake%d" % f)
    o = lin("lk%d" % f, [("0", "#ffd050", "1"), (".5", "#ff7a1a", "1"), ("1", "#c8300a", "1")])
    o += R(0, 0, 64, 64, 0, "url(#lk%d)" % f, 0)
    for _ in range(4):
        x, y = rng.uniform(4, 60), rng.uniform(14, 60)
        o += E(x, y, rng.uniform(5, 9), rng.uniform(2, 3.5), "#8a1e08", 0, .6)
    ph = 8 * f
    o += L("M 0 8 Q %d 2 %d 8 T %d 8 T 64 8" % (8 + ph, 16 + ph, 32 + ph), "#fff2a0", 3)
    for x, y, r in ((14 + ph, 24, 3.5), (44 - ph, 34, 2.6), (30, 50 - ph, 3)):
        o += C(x, y, r, "#ffe890", 1.2, .9)
    return o


def ch_burst():
    o = C(32, 32, 26, "none", 4, .9).replace(INK, "#ff6a14") + C(32, 32, 18, "none", 2.4, .8).replace(INK, "#ffd060")
    for a in range(0, 360, 60):
        x, y = 32 + math.cos(math.radians(a)) * 26, 32 + math.sin(math.radians(a)) * 26
        o += L("M %.1f %.1f L %.1f %.1f" % (x, y, 32 + (x - 32) * 0.55, 32 + (y - 32) * 0.55), "#ffb030", 3, .9)
    o += P("M 32 18 L 44 40 L 20 40 Z", "none", 2.6).replace(INK, "#fff2a0")
    return o


def ch_shard():
    o = P("M 32 4 L 48 24 L 40 60 L 24 60 L 16 24 Z", "#ffb030", 3)
    o += P("M 32 4 L 40 24 L 32 56 L 24 24 Z", "#ffe060", 0, .9) + P("M 26 22 L 32 8 L 30 30 Z", "#fff6c8", 0)
    return o


def ch_chain():
    o = ""
    for x in (14, 50):
        for y in range(-4, 68, 12):
            o += E(x, y, 4.5, 7, "none", 3.4).replace('stroke="%s"' % INK, 'stroke="#2a2428"')
            o += E(x, y, 4.5, 7, "none", 1.6).replace('stroke="%s"' % INK, 'stroke="#8a8288"')
    for y in (10, 30, 50):
        o += R(12, y - 3, 40, 6, 2.5, "#5a5258", 2.2)
    return o


def chamber():
    fns = {"lake": ch_lake, "vein": ch_vein, "rock": ch_rock, "burst": ch_burst, "shard": ch_shard, "chain": ch_chain}
    o = ""
    for i, name in enumerate(CHAMBER):
        f = 0 if i == 0 or CHAMBER[i - 1] != name else 1
        svg = fns[name](f) if name in ("lake", "rock") else fns[name]()
        o += '<g transform="translate(%d %d)">%s</g>' % ((i % 4) * 64, (i // 4) * 64, svg)
    return o


# ---------------------------------------------------------------- output
GROUPS = [
    (512, 512, {"tiles_1": lambda: tiles(1), "tiles_2": lambda: tiles(2), "tiles_3": lambda: tiles(3), "tiles_4": lambda: tiles(4),
                "tiles_5": lambda: tiles(5), "tiles_6": lambda: tiles(6), "tiles_7": lambda: tiles(7), "tiles_8": lambda: tiles(8),
                "tiles_9": lambda: tiles(9)}),
    (256, 256, {"wall_1": lambda: wall(1), "wall_2": lambda: wall(2), "wall_3": lambda: wall(3), "wall_4": lambda: wall(4),
                "wall_5": lambda: wall(5), "wall_6": lambda: wall(6), "wall_7": lambda: wall(7), "wall_8": lambda: wall(8),
                "wall_9": lambda: wall(9), "wall_10": lambda: wall(10), "props": props, "chamber": chamber}),
    (512, 128, {"liquid": liquid}),
    (512, 512, {"creatures": creatures}),
    (512, 256, {"ragnaros": ragnaros}),
    (256, 128, {"drill": drill}),
    (256, 64, {"cracks": cracks, "hud": hud}),
    (256, 256, {"cat_helm": helmet}),
    (64, 64, {"pick_handle": pick_handle, "pick_head": pick_head}),
    (256, 512, {"panel": panel}),
    (32, 512, {"gauge": gauge}),
    (512, 128, {"sign": sign, "sky": sky}),
    (1024, 512, {"surface": surface}),
    (512, 512, {"geode_table": geode_table}),
    (256, 256, {"geode_shell": geode_shell, "geode_inside": geode_inside}),
    (64, 64, {"crystal": crystal}),
    (256, 256, {"map": treasure_map}),
    (64, 64, {"xmark": xmark}),
]
# drawn larger than they are stored (resampled down for clean edges)
STORE = {"cat_helm": (128, 128)}


def main():
    work = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
    only = set(sys.argv[2:])   # optional: just these names
    out = os.path.join(os.path.dirname(HERE), "Art", "deepdelve")
    os.makedirs(out, exist_ok=True)
    n = 0
    for gi, (w, h, items) in enumerate(GROUPS):
        if only:
            items = {k: f for k, f in items.items() if k in only}
            if not items: continue
        d = os.path.join(work, "g%d" % gi)
        shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
        for name, fn in items.items():
            open(os.path.join(d, name + ".svg"), "w").write(
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d">%s</svg>' % (w, h, fn()))
        subprocess.check_call(["node", os.path.join(HERE, "render_svg.js"), d, str(w), str(h)])
        for name in items:
            im = Image.open(os.path.join(d, name + ".png")).convert("RGBA")
            if name in STORE: im = im.resize(STORE[name], Image.LANCZOS)
            write_tga(im, os.path.join(out, name + ".tga"))
            n += 1
    print("deepdelve art:", n, "files in", out)


if __name__ == "__main__":
    main()
