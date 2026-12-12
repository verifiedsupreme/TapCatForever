"""The Fargodeep Claim's art (1.9.0, UI_Mine.lua): the block atlases of the seven layers, their back
walls, the props atlas, the crack stages, the candle helmet and the pick, the liquids, the sky over the
mouth, the camp picture, and the glow, ring and particle sheets of the screen's effects.

Most of it is the old Deepdelve art (tag pre-removal-180, Art/deepdelve and Art/profgames), which the
developer kept for the mine: the rock, ore, gem, rare-node and chest tiles are copied cell by cell
into the new layout, and the walls, cracks, helmet, pick, liquids, sky, glow, ring and particles are
copied as they are. New here, drawn in the same flat sticker style (SVG rendered by tools/render_svg.js
with headless Chromium, written as .tga by PIL): the coal, rock salt and brimstone seams in each
layer's rock, the packed dirt of a filled cell, and the props the old mine never had (a Kobold Candle
and an Iron Lantern standing in a tunnel, the camp's tent and the claim's signpost).

usage: python3 tools/make_mine_art.py [work_dir] -> Art/mine/<name>.tga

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
from make_casino_art import P, L, C, E, R, shine, star, INK, GOLD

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
}
# props.tga (256 x 256, 4 x 4 cells of 64 px); UM.PROPS lists the same names
PROPS = ["ladder", "bedrock", "hover", "dot", "glint", "candle", "lantern", "tent",
         "signpost", "dash", "lampglow", "pin"]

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
}
OLD_PROPS = ["ladder", "cart", "cage", "shaft", "bedrock", "rock", "ore", "gem",
             "sulfuron", "rail", "hover", "dot", "glint", "dash", "warn", "loot"]
# copied as they are: (old file, new name)
COPY = [("Art/deepdelve/wall_%d.tga" % i, "wall_%d" % i) for i in range(1, 8)] + [
    ("Art/deepdelve/cracks.tga", "cracks"), ("Art/deepdelve/cat_helm.tga", "cat_helm"),
    ("Art/deepdelve/pick_handle.tga", "pick_handle"), ("Art/deepdelve/pick_head.tga", "pick_head"),
    ("Art/deepdelve/liquid.tga", "liquid"), ("Art/deepdelve/sky.tga", "sky"),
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
}
LAYER_ROCK = {1: "dirt", 2: "sandstone", 3: "stone", 4: "granite", 5: "slate", 6: "basalt", 7: "blackrock"}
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


NEW_PROPS = {"candle": p_candle, "lantern": p_lantern, "tent": p_tent, "signpost": p_signpost,
             "lampglow": p_lampglow, "pin": p_pin}


# ---------------------------------------------------------------- the old art, from the tag
def old_image(path):
    data = subprocess.check_output(["git", "-C", ROOT, "show", "%s:%s" % (TAG, path)])
    return Image.open(io.BytesIO(data)).convert("RGBA")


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


def main():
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
                    src = cell_of(OLD_ATLAS[layer], key, v)
                    assert src is not None, "no old cell for %s in layer %d" % (key, layer)
                    x, y = (src % 8) * 64, (src // 8) * 64
                    tile = old.crop((x, y, x + 64, y + 64))
                im.paste(tile, ((i % 8) * 64, (i // 8) * 64))
                i += 1
        assert i <= 64, "layer %d atlas overflows" % layer
        write_tga(im, os.path.join(out, "tiles_%d.tga" % layer))
        n += 1
    # props
    oldp = old_image("Art/deepdelve/props.tga")
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    for i, name in enumerate(PROPS):
        if name in NEW_PROPS:
            tile = drawn["prop_" + name]
        else:
            src = OLD_PROPS.index(name)
            x, y = (src % 4) * 64, (src // 4) * 64
            tile = oldp.crop((x, y, x + 64, y + 64))
        im.paste(tile, ((i % 4) * 64, (i // 4) * 64))
    write_tga(im, os.path.join(out, "props.tga"))
    n += 1
    # the camp picture (until the camp is built): the mine mouth from the old Hub's surface
    surf = old_image("Art/deepdelve/surface.tga")
    camp = surf.crop((40, 176, 720, 516)).resize((256, 128), Image.LANCZOS)
    write_tga(camp, os.path.join(out, "camp.tga"))
    n += 1
    for path, name in COPY:
        write_tga(old_image(path), os.path.join(out, name + ".tga"))
        n += 1
    print("mine art:", n, "files in", out)


if __name__ == "__main__":
    main()
