#!/usr/bin/env python3
"""Pictures beside the features on the CurseForge page (media/art_*.png, 420x260): small
illustrations made from the addon's own art (the cartoon cat in different looks, the zone
backgrounds, the casino symbols, tap effects) and WoW icons, so they don't repeat the gallery
screenshots (media/promo_*.png, tools/make_promo.py).

The 1.9 page has a card for each main thing you do in the game, every one drawn here from the game's own art
(the casino, Faire, mine and set art, the zone backgrounds, the cat in real gear and sets) and real WoW icons.
A card whose picture changes gets a new file name (art2_*), since CurseForge keeps showing a cached picture under
an old name; art_cat, art_adventure and the older art_*.png files the live page still uses are left as they are.
usage: make_cards.py <font dir with Cinzel.ttf and Lato-Bold.ttf>   (ONLY=<part of a name> for one card)"""
import math, os, random, sys, urllib.request, io
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
FONTS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "fonts")
ICONS = os.path.join(os.environ.get("TMPDIR", "/tmp"), "tcf_icons")
W, H, S = 420, 260, 2          # drawn at twice the size, then scaled down
CW, CH = W * S, H * S
random.seed(7)


def font(size, title=False):
    if title:
        f = ImageFont.truetype(os.path.join(FONTS, "Cinzel.ttf"), size)
        try: f.set_variation_by_name("Bold")
        except Exception: pass
        return f
    return ImageFont.truetype(os.path.join(FONTS, "Lato-Bold.ttf"), size)


def tga(name):
    return Image.open(os.path.join(ROOT, "Art", name + ".tga")).convert("RGBA")


def icon(name, size):
    """a WoW icon (cached), with its border trimmed and rounded corners"""
    os.makedirs(ICONS, exist_ok=True)
    p = os.path.join(ICONS, name.lower() + ".jpg")
    if not os.path.exists(p):
        data = urllib.request.urlopen("https://wow.zamimg.com/images/wow/icons/large/%s.jpg" % name.lower(), timeout=20).read()
        open(p, "wb").write(data)
    im = Image.open(p).convert("RGBA")
    w, h = im.size
    im = im.crop((int(w * 0.07), int(h * 0.07), int(w * 0.93), int(h * 0.93))).resize((size, size), Image.LANCZOS)
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size - 1, size - 1], size // 6, fill=255)
    im.putalpha(m)
    return im


_render = None
def cat_image(look, height, t=0.0):
    """the cartoon cat drawn by the addon's own code, transparent, cropped, scaled to height
    (t: seconds of animation played first, to catch an animated set mid-motion)"""
    global _render
    from catrender import CatRender
    import numpy as np
    if _render is None: _render = CatRender()
    r = _render
    c = r.cat(size=420)
    r.apply(c, look)
    while t > 1e-6:
        r.step(c, min(0.1, t)); t -= 0.1
    a = r.paint(c, bg=(0, 0, 0)); b = r.paint(c, bg=(1, 1, 1))
    A = np.asarray(a).astype(np.float32) / 255; B = np.asarray(b).astype(np.float32) / 255
    alpha = np.clip(1 - (B - A).mean(axis=2), 0, 1)
    rgb = np.where(alpha[..., None] > 1e-3, A / np.maximum(alpha[..., None], 1e-3), 0)
    out = Image.fromarray((np.concatenate([np.clip(rgb, 0, 1), alpha[..., None]], axis=2) * 255).astype("uint8"), "RGBA")
    out = out.crop(out.getbbox())
    return out.resize((round(out.width * height / out.height), height), Image.LANCZOS)


def set_look(key, fur="fur_ginger"):
    """every piece of a dungeon set, worn"""
    global _render
    if _render is None: cat_image({}, 10)
    T = _render.TCF
    look = {"fur": fur}
    for it in T.ITEM_LIST.values():
        if it.id and str(it.id).startswith("set_" + key + "_"):
            look[it.slot] = it.id
    return look


def bg_gradient(top, bottom):
    im = Image.new("RGB", (CW, CH))
    d = ImageDraw.Draw(im)
    for y in range(CH):
        t = y / (CH - 1)
        d.line([(0, y), (CW, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bottom)))
    return im.convert("RGBA")


def glow(im, box, color, blur=60, strength=0.8):
    g = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse(box, fill=color + (int(255 * strength),))
    g = g.filter(ImageFilter.GaussianBlur(blur))
    im.alpha_composite(g)


def zone(key):
    im = tga("v/bg_" + key).convert("RGB")
    w, h = im.size
    s = max(CW / w, CH / h)
    im = im.resize((round(w * s), round(h * s)), Image.LANCZOS)
    x = (im.width - CW) // 2; y = im.height - CH
    return im.crop((x, y, x + CW, y + CH)).convert("RGBA")


def paste(im, sprite, cx, bottom):
    im.alpha_composite(sprite, (int(cx - sprite.width / 2), int(bottom - sprite.height)))


def shadow(im, cx, y, w):
    s = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(s).ellipse([cx - w / 2, y - w * 0.09, cx + w / 2, y + w * 0.09], fill=(0, 0, 0, 120))
    im.alpha_composite(s.filter(ImageFilter.GaussianBlur(8)))


def sprite(name, size, color=None, angle=0):
    sp = tga("v/t_" + name)
    if color:
        r, g, b, a = sp.split()
        sp = Image.merge("RGBA", (r.point(lambda v: v * color[0] // 255), g.point(lambda v: v * color[1] // 255),
                                  b.point(lambda v: v * color[2] // 255), a))
    sp = sp.resize((size, size), Image.LANCZOS)
    return sp.rotate(angle, resample=Image.BICUBIC, expand=True) if angle else sp


def label(im, text, xy, size=40, fill=(255, 226, 150)):
    d = ImageDraw.Draw(im)
    f = font(size, title=True)
    for dx, dy in ((3, 3), (0, 3), (3, 0)):
        d.text((xy[0] + dx, xy[1] + dy), text, font=f, fill=(20, 12, 8))
    d.text(xy, text, font=f, fill=fill)


def keycap(im, x, y, ch, pressed=False):
    d = ImageDraw.Draw(im)
    s = 92
    off = 8 if pressed else 0
    d.rounded_rectangle([x, y + 10, x + s, y + s + 10], 16, fill=(30, 26, 40))
    d.rounded_rectangle([x, y + off, x + s, y + s + off - 4], 16, fill=(236, 232, 246) if not pressed else (255, 214, 120),
                        outline=(60, 50, 80), width=4)
    d.text((x + s / 2, y + off + s / 2 - 4), ch, font=font(52), fill=(50, 40, 70), anchor="mm")


def frame_border(im):
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 2, CW - 3, CH - 3], 26, outline=(210, 165, 90), width=5)
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, CW - 1, CH - 1], 28, fill=255)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.paste(im, (0, 0), m)
    return out


# ------------------------------------------------------------------------------ the cards
def card_cat():
    im = bg_gradient((54, 40, 92), (22, 18, 40))
    glow(im, (CW * 0.25, CH * 0.05, CW * 0.75, CH * 1.1), (150, 110, 220), 70, 0.7)
    shadow(im, CW / 2, CH - 34, 300)
    paste(im, cat_image({"fur": "fur_ginger"}, 400), CW / 2, CH - 30)
    keycap(im, 60, CH - 170, "A", pressed=True)
    keycap(im, CW - 152, CH - 170, "D")
    for name, col, x, y, s, a in (("heart", (255, 110, 150), 250, 70, 64, -15), ("star", (255, 220, 90), 560, 40, 58, 10),
                                  ("heart", (255, 130, 170), 620, 150, 46, 20), ("sparkle", (180, 220, 255), 200, 190, 48, 0),
                                  ("note", (200, 170, 255), 660, 260, 44, -10), ("star", (255, 230, 120), 150, 40, 40, 0)):
        im.alpha_composite(sprite(name, s, col, a), (x, y))
    return im


def card_adventure():
    im = zone("mc")
    glow(im, (CW * 0.45, -100, CW * 1.2, CH * 0.8), (255, 120, 40), 80, 0.35)
    shadow(im, 230, CH - 34, 260)
    paste(im, cat_image(set_look("mc", "fur_ember"), 380), 230, CH - 28)
    label(im, "Molten Core", (CW - 380, 34), 46)
    d = ImageDraw.Draw(im)
    f = font(30)
    for i, (t, c) in enumerate((("Level 1 to 60", (255, 255, 255)), ("28 zones", (255, 220, 120)), ("Real bosses and loot", (255, 180, 90)))):
        y = 120 + i * 56
        tw = d.textlength(t, font=f)
        d.rounded_rectangle([CW - 380, y, CW - 380 + tw + 36, y + 44], 22, fill=(30, 14, 10, 220), outline=(200, 110, 50), width=3)
        d.text((CW - 362, y + 22), t, font=f, fill=c, anchor="lm")
    return im


def icon_tile(im, name, x, y, size, ring=(230, 190, 110)):
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([x - 6, y - 6, x + size + 6, y + size + 6], size // 5, fill=(16, 12, 10), outline=ring, width=4)
    im.alpha_composite(icon(name, size), (x, y))


# ------------------------------------------------------------------------------ 1.9 page: helpers
# item quality colours, as WoW shows them (1 white .. 5 legendary)
QUALITY = {1: (235, 235, 235), 2: (40, 230, 20), 3: (40, 130, 240), 4: (175, 80, 245), 5: (255, 140, 20)}


def item_tile(im, name, x, y, size, q, shine=False):
    """a WoW icon with its item quality ring, and a soft glow of that colour behind it"""
    c = QUALITY[q]
    glow(im, (x - size * 0.35, y - size * 0.35, x + size * 1.35, y + size * 1.35), c, size // 4, 0.55 if q >= 4 else 0.3)
    icon_tile(im, name, x, y, size, ring=c)
    if shine:
        im.alpha_composite(sprite("sparkle", size // 2, (255, 250, 220)), (int(x + size * 0.62), int(y - size * 0.3)))


def gear_icon(item_id):
    if _render is None: cat_image({}, 10)
    return _render.TCF.GEAR[item_id].icon


def gear_look(cls, ids, fur):
    """a class cat wearing real gear: {gear slot: item id} put on through the addon's own GearAppearance"""
    if _render is None: cat_image({}, 10)
    T = _render.TCF
    eq = T.GearEquipped(T, cls)
    for k in list(eq.keys()): eq[k] = None
    for slot, i in ids.items(): eq[slot] = i
    look = {k: v for k, v in T.GearAppearance(T, cls).items()}
    look["fur"] = fur
    return look


def chip(im, text, x, y, size=30, fill=(30, 14, 10, 225), edge=(200, 110, 50), color=(255, 255, 255), anchor="l"):
    """a rounded label; anchor l: (x, y) is its left middle, m: its middle"""
    d = ImageDraw.Draw(im)
    f = font(size)
    tw = d.textlength(text, font=f)
    h = size * 1.5
    x0 = x if anchor == "l" else x - (tw + size * 1.2) / 2
    d.rounded_rectangle([x0, y - h / 2, x0 + tw + size * 1.2, y + h / 2], h / 2, fill=fill, outline=edge, width=3)
    d.text((x0 + size * 0.6, y), text, font=f, fill=color, anchor="lm")
    return x0 + tw + size * 1.2


def dark(im, alpha):
    im.alpha_composite(Image.new("RGBA", im.size, (8, 6, 14, int(255 * alpha))))


def art(path, size=None):
    im = tga(path)
    if size: im = im.resize(size, Image.LANCZOS)
    return im


def tint(im, col):
    ch = im.split()
    return Image.merge("RGBA", [ch[k].point(lambda p, k=k: int(min(255, p * col[k] / 255))) for k in range(3)] + [ch[3]])


def wide(path, w, h):
    """a wide piece of art (a 2:1 or 4:1 scene) scaled to cover w x h, bottom kept"""
    im = tga(path).convert("RGB")
    s = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x = (im.width - w) // 2; y = im.height - h
    return im.crop((x, y, x + w, y + h)).convert("RGBA")


# ------------------------------------------------------------------------------ 1.9 page: the cards
def card_gear():
    """a Warrior cat in real Tier 2 (Wrath) with Thunderfury, the items' real icons and real class abilities"""
    im = zone("bwl")
    dark(im, 0.25)
    glow(im, (40, 20, 430, 560), (255, 150, 60), 70, 0.45)
    ids = {"HEAD": 16963, "SHOULDER": 16961, "CHEST": 16966, "MAINHAND": 19019, "OFFHAND": 19349}
    shadow(im, 235, CH - 34, 290)
    paste(im, cat_image(gear_look("WARRIOR", ids, "fur_ginger"), 400), 235, CH - 28)
    label(im, "Real WoW gear", (CW - 395, 26), 42)
    # the items it wears, by their real icons and quality
    items = [(16963, 4), (16961, 4), (16966, 4), (19349, 4), (19019, 5)]
    for i, (iid, q) in enumerate(items):
        x = 470 + i * 72
        item_tile(im, gear_icon(iid), x, 100, 58, q, shine=q == 5)
    chip(im, "Thunderfury", CW - 240, 196, 24, fill=(40, 20, 6, 230), edge=QUALITY[5], color=(255, 190, 110))
    # its class abilities, learned with TapCoins and used in fights
    label(im, "Class abilities", (CW - 395, 250), 34, fill=(255, 236, 200))
    abil = ["Ability_Rogue_Ambush", "Spell_Nature_ThunderClap", "Ability_Whirlwind", "Ability_Warrior_SavageBlow", "Ability_Warrior_ShieldWall"]
    for i, n in enumerate(abil):
        icon_tile(im, n, 470 + i * 72, 316, 58, ring=(240, 200, 120))
    d = ImageDraw.Draw(im)
    d.text((CW - 210, 430), "Level 1 to 60", font=font(30), fill=(255, 230, 170), anchor="mm")
    for x, y in ((400, 170), (790, 460)):
        im.alpha_composite(sprite("sparkle", 36, (255, 240, 200)), (x, y))
    return im


def card_sets():
    """five animated sets side by side: Gnomeregan, Shadowfang Keep, Onyxia's Brood (1.9), Dalaran and the Hall of Thanes"""
    im = bg_gradient((64, 34, 74), (18, 10, 26))
    d = ImageDraw.Draw(im)
    d.ellipse([-200, CH - 190, CW + 200, CH + 260], fill=(44, 26, 52))
    # outside in, with Onyxia's Brood (1.9) in the middle
    row = [(108, "gnomer", "fur_silver", 205, CH - 24, (120, 255, 120)), (732, "dalaran", "fur_lilac", 205, CH - 24, (220, 140, 255)),
           (246, "sfk", "fur_midnight", 255, CH - 24, (190, 140, 255)), (594, "thanes", "fur_cream", 255, CH - 24, (140, 220, 255)),
           (CW / 2, "onyxia", "fur_ember", 330, CH - 24, (255, 130, 50))]
    for cx, key, fur, h, bottom, col in row:
        glow(im, (cx - h * 0.48, bottom - h * 1.05, cx + h * 0.48, bottom + 30), col, 50, 0.45)
    for cx, key, fur, h, bottom, col in row:
        shadow(im, cx, bottom - 4, h * 0.62)
        paste(im, cat_image(set_look(key, fur), h, t=1.2), cx, bottom)
    for x, y, s in ((60, 40, 40), (180, 120, 30), (640, 110, 32), (780, 60, 44), (40, 230, 30), (790, 250, 30)):
        im.alpha_composite(sprite("sparkle", s, (255, 240, 200)), (x, y))
    f = font(40, title=True)
    t = "Dungeon sets"
    label(im, t, (CW / 2 - ImageDraw.Draw(im).textlength(t, font=f) / 2, 18), 40)
    return im


def arrow(im, x, y, w=36, col=(255, 214, 120)):
    d = ImageDraw.Draw(im)
    d.polygon([(x, y - 9), (x + w - 16, y - 9), (x + w - 16, y - 20), (x + w, y), (x + w - 16, y + 20), (x + w - 16, y + 9), (x, y + 9)],
              fill=col, outline=(60, 34, 14))


def plus(im, cx, cy, r=15, col=(255, 214, 120)):
    d = ImageDraw.Draw(im)
    for box in ([cx - r, cy - 6, cx + r, cy + 6], [cx - 6, cy - r, cx + 6, cy + r]):
        d.rectangle(box, fill=col, outline=(60, 34, 14), width=2)
    d.rectangle([cx - 4, cy - 4, cx + 4, cy + 4], fill=col)


def card_professions():
    """gathering into crafting: two gathered materials made into real gear, as CraftData.lua's recipes do it
    (Lionheart Helm: Thorium and Arcane Crystal; Devilsaur Gauntlets: Rugged and Devilsaur Leather; Robe of the
    Archmage: Runecloth and Felcloth), a Dark Iron smith cat, Trade Gold"""
    im = bg_gradient((70, 46, 28), (24, 16, 12))
    glow(im, (CW * 0.5, -40, CW * 1.1, CH), (255, 170, 70), 80, 0.45)
    label(im, "Gather, craft, sell", (40, 32), 36)
    rows = [("INV_Ore_Thorium_02", "INV_Misc_Gem_Crystal_01", 12640), ("INV_Misc_LeatherScrap_02", "INV_Misc_Pelt_03", 15063),
            ("INV_Fabric_PurpleFire_01", "INV_Fabric_Felrag", 14152)]
    for i, (a, b, made) in enumerate(rows):
        y = 112 + i * 124
        icon_tile(im, a, 46, y, 84, ring=(200, 170, 120))
        plus(im, 166, y + 42)
        icon_tile(im, b, 194, y, 84, ring=(200, 170, 120))
        arrow(im, 292, y + 42)
        item_tile(im, gear_icon(made), 342, y, 84, 4)
    # Trade Gold
    d = ImageDraw.Draw(im)
    for i in range(16):
        x = 470 + random.randint(0, 130); y = CH - 74 - random.randint(0, 46)
        d.ellipse([x, y, x + 64, y + 28], fill=(250, 200, 60), outline=(150, 100, 20), width=3)
    shadow(im, 690, CH - 30, 250)
    paste(im, cat_image(set_look("darkiron", "fur_golden"), 330, t=1.0), 690, CH - 26)
    x = chip(im, "Trade Gold", 470, 56, 24, fill=(60, 40, 8, 235), edge=(255, 210, 90), color=(255, 225, 120))
    chip(im, "Work orders", x + 14, 54, 24, fill=(30, 40, 60, 235), edge=(140, 180, 255), color=(210, 225, 255))
    return im


# --- the mine: blocks from its own atlases (tools/make_mine_art.py ATLAS: 8 x 8 cells of 64 px)
def mine_cell(layer, key, v=0):
    import make_mine_art as MA
    i = MA.cell_of(MA.ATLAS[layer], key, v)
    sheet = tga("mine/tiles_%d" % layer)
    return sheet.crop(((i % 8) * 64, (i // 8) * 64, (i % 8) * 64 + 64, (i // 8) * 64 + 64))


def mine_camp(name):
    import make_mine_art as MA
    i = MA.CAMP_ART.index(name)
    return tga("mine/camp_build").crop(((i % 4) * 128, (i // 4) * 128, (i % 4) * 128 + 128, (i // 4) * 128 + 128))


def mine_prop(name):
    import make_mine_art as MA
    i = MA.PROPS.index(name)
    return tga("mine/props").crop(((i % 4) * 64, (i // 4) * 64, (i % 4) * 64 + 64, (i // 4) * 64 + 64))


def mine_cat(height, look=None, rot=0.5):
    """the cat as the mine draws it: the candle helmet over its head and the pick in its paw (make_mine_showcase.draw_cat)"""
    import numpy as np
    if _render is None: cat_image({}, 10)
    r = _render
    size = 320
    c = r.cat(size=size)
    r.apply(c, look or {"fur": "fur_ginger"})
    margin = 0.3
    a = r.paint(c, bg=(0, 0, 0), margin=margin); b = r.paint(c, bg=(1, 1, 1), margin=margin)
    A = np.asarray(a).astype(np.float32) / 255; B = np.asarray(b).astype(np.float32) / 255
    alpha = np.clip(1 - (B - A).mean(axis=2), 0, 1)
    rgb = np.where(alpha[..., None] > 1e-3, A / np.maximum(alpha[..., None], 1e-3), 0)
    im = Image.fromarray((np.concatenate([np.clip(rgb, 0, 1), alpha[..., None]], axis=2) * 255).astype("uint8"), "RGBA")
    m = int(size * margin)
    S = size / 48
    ps = int(34 * S)
    pick = Image.alpha_composite(tga("mine/pick_handle").resize((ps, ps), Image.LANCZOS), tga("mine/pick_head").resize((ps, ps), Image.LANCZOS))
    pick = pick.rotate(math.degrees(rot), resample=Image.BICUBIC, expand=True)
    pcx, pcy = m + 32 * S, m + 37 * S
    im.alpha_composite(pick, (int(pcx - pick.width / 2), int(pcy - pick.height / 2)))
    im.alpha_composite(tga("mine/cat_helm").resize((size, size), Image.LANCZOS), (m, m))
    fl = tint(tga("mine/glow").resize((int(20 * S), int(20 * S)), Image.LANCZOS), (255, 190, 80))
    g = Image.new("RGBA", im.size, (0, 0, 0, 0))
    g.alpha_composite(fl, (int(m + size / 2 - 10 * S), int(m - S - 10 * S)))
    im = Image.alpha_composite(im, Image.merge("RGBA", (*g.split()[:3], g.split()[3].point(lambda v: v * 0.8))))
    im = im.crop(im.getbbox())
    return im.resize((round(im.width * height / im.height), height), Image.LANCZOS)


def card_mine():
    """the Fargodeep Claim from the grass down, from the mine's own art: the camp grown into a town on the surface,
    the layers getting deeper and hotter, a ladder shaft and a lit tunnel, the Firelord asleep in the Molten Core"""
    rng = random.Random(19)
    im = Image.new("RGBA", (CW, CH), (20, 14, 12, 255))
    SKY = 150
    im.alpha_composite(tga("mine/sky").resize((CW, int(CW / 4)), Image.LANCZOS).crop((0, int(CW / 4) - SKY, CW, int(CW / 4))), (0, 0))
    C = 60
    layers = [1, 2, 3, 4, 6, 8, 9]
    rocks = {1: "dirt", 2: "sandstone", 3: "stone", 4: "granite", 5: "slate", 6: "basalt", 7: "blackrock", 8: "magmarock", 9: "corerock"}
    extras = {1: ["o_copper", "clay", "roots"], 2: ["o_copper", "o_tin", "g_tigerseye", "s_coal"], 3: ["o_silver", "o_tin", "g_moonstone", "s_salt"],
              4: ["o_iron", "o_gold", "g_jade", "r_blackdiamond"], 6: ["o_thorium", "o_arcane", "g_emerald", "g_diamond"],
              8: ["o_sulfuron", "o_darkiron", "g_fierycore"], 9: ["o_elementium", "o_sulfuron", "g_lavacore"]}
    cols = CW // C + 1
    dug = set()
    shaft = 5
    for r in range(0, 4): dug.add((r, shaft))
    for c in range(1, 11): dug.add((3, c)); dug.add((2, c))
    for r in range(4, 7):
        for c in range(0, 5): dug.add((r, c))
    for r, layer in enumerate(layers):
        y = SKY + r * C
        for c in range(cols):
            x = c * C
            if (r, c) in dug: continue
            key = rocks[layer] if rng.random() > 0.22 or r == 0 and c % 3 else rng.choice(extras[layer])
            if r == 0: key = "grass"
            im.alpha_composite(mine_cell(layer, key, rng.randint(0, 3)).resize((C, C), Image.LANCZOS), (x, y))
    # back walls where it is dug
    for (r, c) in sorted(dug):
        wall = tga("mine/wall_%d" % ({0: 1, 1: 2, 2: 3, 3: 4, 4: 8, 5: 10, 6: 10}[r])).resize((C * 2, C * 2), Image.LANCZOS)
        wall = wall.crop(((c % 2) * C, (r % 2) * C, (c % 2) * C + C, (r % 2) * C + C))
        im.alpha_composite(tint(wall, (150, 140, 140)), (c * C, SKY + r * C))
    for r in range(0, 3):
        im.alpha_composite(mine_prop("ladder").resize((C, C), Image.LANCZOS), (shaft * C, SKY + r * C))
    for c in (2, 8):
        im.alpha_composite(mine_prop("lantern").resize((C, C), Image.LANCZOS), (c * C, SKY + 2 * C))
        glow(im, (c * C - 40, SKY + 2 * C - 40, c * C + C + 40, SKY + 3 * C + 40), (255, 190, 90), 30, 0.5)
    # the Molten Core chamber: lava and the Firelord asleep beside his Seal
    liq = tga("mine/liquid")
    lava = liq.crop((256, 0, 512, 32)).resize((5 * C, 40), Image.LANCZOS)
    glow(im, (-60, SKY + 4 * C - 20, 5 * C + 60, CH + 60), (255, 110, 30), 40, 0.7)
    fl = tga("mine/firelord").resize((210, 210), Image.LANCZOS)
    im.alpha_composite(fl, (40, CH - 210 - 22))
    im.alpha_composite(lava, (0, CH - 40))
    # the surface: the camp grown into a town
    town = [("mouth", 90, 120), ("forge", 220, 120), ("saloon", 360, 130), ("chapel", 505, 130), ("halls", 640, 130), ("banner", 770, 110)]
    for name, cx, s in town:
        b = mine_camp(name).resize((s, s), Image.LANCZOS)
        im.alpha_composite(b, (int(cx - s / 2), SKY + 6 - s))
    # the miner cat, big, in the tunnel mouth
    glow(im, (520, 170, 900, 560), (255, 200, 120), 60, 0.5)
    shadow(im, 720, CH - 26, 240)
    paste(im, mine_cat(320), 715, CH - 20)
    label(im, "Fargodeep Claim", (262, CH - 66), 38)
    for x, y in ((560, 300), (600, 420)):
        im.alpha_composite(sprite("sparkle", 30, (255, 240, 200)), (x, y))
    return im


def card_garden():
    """herbs, potions, fishing and cooking: the gentler professions by the lake"""
    im = wide("v/bg_dock", CW, CH)
    d = ImageDraw.Draw(im)
    # a garden bed of real Classic herbs
    herbs = ["INV_Misc_Flower_02", "INV_Misc_Herb_10", "INV_Misc_Herb_07", "INV_Misc_Herb_DreamFoil", "INV_Misc_Herb_IceCap",
             "INV_Misc_Herb_MountainSilverSage", "INV_Misc_Herb_BlackLotus", "INV_Misc_Herb_19"]
    d.rounded_rectangle([18, CH - 96, 392, CH - 22], 30, fill=(112, 74, 44), outline=(70, 44, 24), width=4)
    for k in range(4):
        n = herbs[k + 3]
        icon_tile(im, n, 40 + k * 90, CH - 142, 70, ring=(120, 200, 90) if "Lotus" not in n else (190, 120, 255))
    # potions and dishes on a shelf
    d.rounded_rectangle([18, 150, 400, 172], 8, fill=(110, 70, 40), outline=(60, 36, 20), width=3)
    shelf = [("INV_Potion_15", 3), ("INV_Potion_43", 3), ("INV_Potion_97", 4), ("INV_Misc_Food_15", 2), ("INV_Misc_Fish_21", 3)]
    for i, (n, q) in enumerate(shelf):
        x = 34 + i * 74
        icon_tile(im, n, x, 86, 58, ring=QUALITY[q])
    label(im, "Grow, brew, fish, cook", (30, 22), 36, fill=(255, 255, 240))
    # the fishing cat on the dock, Mr. Pinchy's set on
    paste(im, cat_image(set_look("lotus", "fur_ginger"), 220, t=0.8), 500, CH - 30)
    shadow(im, 690, CH - 40, 250)
    paste(im, cat_image(set_look("pinchy", "fur_cream"), 320, t=0.8), 690, CH - 34)
    for name, col, x, y, s in (("fish", (120, 200, 255), 760, 60, 52), ("leaf", (140, 220, 110), 420, 60, 44), ("sparkle", (255, 250, 220), 560, 120, 36)):
        im.alpha_composite(sprite(name, s, col), (x, y))
    return im


def card_casino():
    """Lucky Paws slots and blackjack under the casino curtain"""
    im = wide("casino/room", CW, CH)
    dark(im, 0.15)
    glow(im, (20, 0, 420, CH), (255, 190, 90), 70, 0.45)
    # the slot machine as UI_Casino.lua builds it (machine art in a 420 box, the reel window at 60,118 300x216,
    # rows of 72, the marquee at 210,69), with three cats on the pay line and the real reel neighbours around them
    MX, MY, MS = 20, 46, 420
    k = MS / 420
    def at(x, y): return MX + x * k, MY + y * k
    im.alpha_composite(art("casino/machine", (MS, MS)), (MX, MY))
    reels = [("gem", "cat", "paw"), ("fish", "cat", "coin"), ("paw", "cat", "fish")]   # TCF.SLOT_REELS around each cat
    sym = int(64 * k * 1.12)
    for r, col in enumerate(reels):
        for j, n in enumerate(col):
            cx, cy = at(60 + 50 + r * 100, 118 + 36 + j * 72)
            im.alpha_composite(art("casino/sym_" + n, (sym, sym)), (int(cx - sym / 2), int(cy - sym / 2)))
    d = ImageDraw.Draw(im)
    for j in (0, 2):   # the off-line rows shaded, as the reels' clip shades them
        x0, y0 = at(60, 118 + j * 72); x1, y1 = at(360, 118 + j * 72 + 72)
        im.alpha_composite(Image.new("RGBA", (int(x1 - x0), int(y1 - y0)), (60, 38, 30, 46)), (int(x0), int(y0)))
    for i in (1, 2):
        dv = art("casino/reel_divider", (int(12 * k), int(216 * k)))
        x, y = at(60 + i * 100, 118)
        im.alpha_composite(dv, (int(x - dv.width / 2), int(y)))
    lx0, ly = at(64, 118 + 108); lx1, _ = at(356, 0)
    d.line([(lx0, ly), (lx1, ly)], fill=(232, 80, 92), width=4)
    pl = art("casino/payline", (int(30 * k), int(30 * k)))
    for sx, p in ((-1, pl), (1, pl.transpose(Image.FLIP_LEFT_RIGHT))):
        cx, cy = at(210 + sx * 152, 118 + 108)
        im.alpha_composite(p, (int(cx - p.width / 2), int(cy - p.height / 2)))
    glow(im, (lx0 - 10, ly - 50, lx1 + 10, ly + 50), (255, 205, 70), 26, 0.35)
    for i in range(6):
        b = art("casino/bulb", (int(16 * k), int(16 * k)))
        cx, cy = at(120 + i * 36, 36)
        im.alpha_composite(b, (int(cx - b.width / 2), int(cy - b.height / 2)))
    mx, my = at(210, 69)
    d = ImageDraw.Draw(im)
    d.text((mx, my), "Lucky Paws", font=font(34, title=True), fill=(255, 216, 77), anchor="mm", stroke_width=2, stroke_fill=(30, 16, 40))
    # the blackjack table
    felt = art("casino/felt", (520, 260))
    im.alpha_composite(felt, (436, CH - 210))
    def playing_card(face, suit, x, y, a):
        c = art("casino/card_face", (110, 220)).crop((0, 0, 110, 165))
        dd = ImageDraw.Draw(c)
        if face in ("court_k", "court_q", "court_j"):
            c.alpha_composite(art("casino/" + face, (80, 80)), (15, 44))
        else:
            dd.text((55, 82), face, font=font(64, title=True), fill=(40, 30, 40), anchor="mm")
        c.alpha_composite(art("casino/" + suit, (30, 30)), (8, 8))
        c.alpha_composite(art("casino/" + suit, (30, 30)), (72, 127))
        c = c.rotate(a, resample=Image.BICUBIC, expand=True)
        sh = Image.new("RGBA", c.size, (0, 0, 0, 0)); sh.putalpha(c.split()[3].point(lambda v: v // 2))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)), (x + 6, y + 8))
        im.alpha_composite(c, (x, y))
    playing_card("A", "suit_spades", 498, CH - 190, 10)
    playing_card("court_k", "suit_hearts", 588, CH - 196, -6)
    chip(im, "21", 740, CH - 120, 40, fill=(20, 60, 30, 235), edge=(255, 220, 120), color=(255, 240, 180), anchor="m")
    # the house cat deals
    paste(im, cat_image({"fur": "fur_snow", "pattern": "pat_tuxedo"}, 200), 720, CH - 196)
    for n, x, y, a in (("suit_diamonds", 470, 60, 10), ("suit_clubs", 780, 40, -10), ("sym_coin", 520, 200, 0)):
        im.alpha_composite(art("casino/" + n, (56, 56)).rotate(a, expand=True, resample=Image.BICUBIC), (x, y))
    return im


def _items():
    if _render is None: cat_image({}, 10)
    return _render.TCF.ITEMS


def rps_hand(kind, fur_rgb, size):
    """a rock, paper or scissors paw the way the game draws it: a fur layer tinted to the cat's fur under the ink lines"""
    f = tint(art("casino/rps_%s_fur" % kind, (size, size)), fur_rgb)
    return Image.alpha_composite(f, art("casino/rps_%s_line" % kind, (size, size)))


def card_duels():
    """a death roll in the cosy tavern, rock paper scissors on the snowy mountaintop"""
    left = wide("casino/tavern", CW, CH)
    right = wide("casino/mountain", CW, CH)
    m = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(m).polygon([(CW * 0.56, 0), (CW, 0), (CW, CH), (CW * 0.44, CH)], fill=255)
    im = left.copy()
    im.paste(right, (0, 0), m)
    d = ImageDraw.Draw(im)
    d.line([(CW * 0.56, 0), (CW * 0.44, CH)], fill=(255, 214, 120), width=8)
    # death roll: a cat and its roll
    glow(im, (40, 120, 380, CH + 40), (255, 170, 80), 60, 0.45)
    shadow(im, 200, CH - 30, 220)
    paste(im, cat_image({"fur": "fur_ginger"}, 260), 200, CH - 26)
    plate = art("casino/dr_plate", (250, 125))
    im.alpha_composite(plate, (80, 66))
    d = ImageDraw.Draw(im)
    d.text((205, 106), "Roll 1 - 100", font=font(26), fill=(255, 230, 170), anchor="mm")
    d.text((205, 146), "37", font=font(44, title=True), fill=(255, 255, 255), anchor="mm")
    label(im, "Death roll", (40, 12), 40)
    # rock paper scissors: a cat throwing rock against scissors
    shadow(im, 640, CH - 30, 220)
    paste(im, cat_image({"fur": "fur_silver"}, 260), 640, CH - 26)
    im.alpha_composite(rps_hand("rock", (170, 175, 190), 150), (470, 130))
    im.alpha_composite(rps_hand("scissors", (170, 175, 190), 150), (680, 110))
    label(im, "Rock Paper Scissors", (CW - 350, 16), 28)
    d.text((CW * 0.5, CH * 0.52), "VS", font=font(58, title=True), fill=(255, 226, 150), anchor="mm", stroke_width=5, stroke_fill=(40, 20, 10))
    return im


def faire_card(icon_name, numeral, col, w=128, name=""):
    """one of Sayge's cards face up, drawn like FaireReveal.lua: the face, the real Darkmoon card emblem in its
    window, the frame in the deck's colour and the numerals"""
    h = w * 192 // 128
    face = art("faire/card_face", (w, w * 2)).crop((0, 0, w, h))
    c = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    c.alpha_composite(face)
    ic = icon(icon_name, int(w * 72 / 128))
    c.alpha_composite(ic, (int(w * 28 / 128), int(h * 32 / 192)))
    c.alpha_composite(tint(art("faire/card_frame", (w, w * 2)).crop((0, 0, w, h)), col))
    d = ImageDraw.Draw(c)
    for x in (w * 0.19, w * 0.81):
        d.text((x, h * 0.085), numeral, font=font(int(w * 0.16), title=True), fill=(70, 40, 20), anchor="mm")
    if name:
        f = font(int(w * 0.12))
        while d.textlength(name, font=f) > w * 0.7 and f.size > 10: f = font(f.size - 1)
        d.text((w / 2, h * 0.771), name, font=f, fill=(255, 255, 255), anchor="mm", stroke_width=2, stroke_fill=(40, 20, 30))
    return c


def card_faire():
    """Sayge's Darkmoon Deck: the real Darkmoon cards of the four decks, a Legendary Ace, the Faire's tents"""
    im = bg_gradient((40, 22, 70), (24, 14, 40))
    banner = wide("faire/banner_goldshire", CW, 230)
    im.alpha_composite(banner, (0, CH - 230))
    glow(im, (330, 40, 860, 480), (200, 120, 255), 70, 0.4)
    for i in range(40):
        x, y = random.randint(0, CW), random.randint(0, 260)
        ImageDraw.Draw(im).ellipse([x, y, x + 4, y + 4], fill=(255, 250, 220, 200))
    # the Ringmaster cat in the Darkmoon Carnival set
    shadow(im, 190, CH - 30, 250)
    paste(im, cat_image(set_look("dmf", "fur_ginger"), 360, t=1.0), 190, CH - 26)
    # a fan of cards, one from each deck, the Ace in front
    decks = [("inv_misc_ticket_tarot_bluedragon_01", "4", (77, 148, 255), "Four of Beasts"),
             ("inv_misc_ticket_tarot_maelstrom_01", "7", (64, 217, 191), "Seven of Elementals"),
             ("inv_misc_ticket_tarot_twistingnether_01", "8", (184, 97, 255), "Eight of Portals"),
             ("inv_misc_ticket_tarot_heroism_01", "A", (255, 184, 56), "Ace of Warlords")]
    cx, cy = 566, 318
    for i, (n, num, col, nm) in enumerate(decks):
        a = 18 - i * 12
        c = faire_card(n, num, col, 184, nm) if num == "A" else faire_card(n, num, col, 150)
        if num == "A":
            glow(im, (cx + 40, cy - 170, cx + 250, cy + 130), (255, 150, 30), 40, 0.7)
        r = c.rotate(a, resample=Image.BICUBIC, expand=True)
        ox = int(cx + (i - 1.5) * 92 - r.width / 2)
        oy = int(cy - r.height / 2 + abs(i - 1.5) * 18)
        im.alpha_composite(r, (ox, oy))
    label(im, "Sayge's Darkmoon Deck", (340, 22), 36)
    im.alpha_composite(art("faire/deckbox", (96, 96)), (360, CH - 120))
    im.alpha_composite(art("faire/purse", (80, 80)), (458, CH - 100))
    for x, y in ((470, 90), (780, 150), (350, 260)):
        im.alpha_composite(sprite("sparkle", 34, (255, 240, 200)), (x, y))
    return im


def card_expeditions():
    """a cloth, a mail and a plate cat in real Tier 2 off to Stratholme, the trip's timer and what it brings back"""
    im = zone("strat")
    glow(im, (0, 200, 600, CH + 80), (255, 170, 90), 60, 0.35)
    party = [(110, "MAGE", {"HEAD": 16914, "SHOULDER": 16917, "CHEST": 16916}, "fur_lilac", 240),
             (450, "HUNTER", {"HEAD": 16939, "SHOULDER": 16937, "CHEST": 16942}, "fur_midnight", 240),
             (280, "WARRIOR", {"HEAD": 16963, "SHOULDER": 16961, "CHEST": 16966, "MAINHAND": 19019, "OFFHAND": 19349}, "fur_ginger", 300)]
    for cx, cls, ids, fur, h in party:
        shadow(im, cx, CH - 30, h * 0.7)
        paste(im, cat_image(gear_look(cls, ids, fur), h), cx, CH - 26)
    # the expedition card
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = 540, 40, 812, 470
    d.rounded_rectangle([x0, y0, x1, y1], 22, fill=(28, 18, 14, 235), outline=(220, 170, 90), width=4)
    d.text(((x0 + x1) / 2, y0 + 40), "Purge", font=font(28, title=True), fill=(255, 220, 140), anchor="mm")
    d.text(((x0 + x1) / 2, y0 + 74), "Stratholme", font=font(28, title=True), fill=(255, 220, 140), anchor="mm")
    icon_tile(im, "Spell_Shadow_RaiseDead", (x0 + x1) // 2 - 40, y0 + 104, 80)
    d.text(((x0 + x1) / 2, y0 + 228), "6h 00m", font=font(40), fill=(255, 255, 255), anchor="mm")
    d.rounded_rectangle([x0 + 24, y0 + 258, x1 - 24, y0 + 276], 9, fill=(60, 40, 30))
    d.rounded_rectangle([x0 + 24, y0 + 258, x0 + 24 + (x1 - x0 - 48) * 0.62, y0 + 276], 9, fill=(120, 210, 90))
    for i, (n, q) in enumerate((("INV_Box_01", 3), ("INV_Box_02", 3), ("INV_Misc_Coin_01", 1))):
        icon_tile(im, n, x0 + 30 + i * 80, y0 + 300, 60, ring=QUALITY[q] if q > 1 else (240, 200, 110))
    d.text(((x0 + x1) / 2, y0 + 400), "Party of 3", font=font(28), fill=(255, 226, 170), anchor="mm")
    return im


def card_friends():
    """party cats beside yours with their tap bonus, and the realm leaderboard"""
    im = zone("elwynn")
    glow(im, (0, CH * 0.5, CW, CH * 1.4), (255, 230, 180), 60, 0.35)
    looks = [(90, {"fur": "fur_silver"}, 200), (380, {"fur": "fur_lilac"}, 200), (235, {"fur": "fur_ginger"}, 250)]
    for x, lk, h in looks:
        shadow(im, x, CH - 30, h * 0.7)
        paste(im, cat_image(lk, h), x, CH - 26)
    for x, y, s in ((120, 120, 52), (300, 90, 44), (400, 150, 40)):
        im.alpha_composite(sprite("heart", s, (255, 110, 150)), (x, y))
    chip(im, "+50% taps", 40, 54, 34, fill=(20, 60, 20, 235), edge=(120, 230, 120), color=(200, 255, 200))
    # the leaderboard
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = 470, 30, 815, 490
    d.rounded_rectangle([x0, y0, x1, y1], 22, fill=(24, 18, 30, 235), outline=(220, 180, 100), width=4)
    d.text(((x0 + x1) / 2, y0 + 38), "Leaderboard", font=font(32, title=True), fill=(255, 220, 140), anchor="mm")
    rows = [("Mittens", "2,481,330"), ("Biscuit", "1,904,112"), ("Pumpkin", "1,566,050"), ("Pepper", "1,203,874"), ("Nibbles", "998,410"), ("Clover", "870,226")]
    medal = [(255, 200, 60), (210, 215, 225), (205, 130, 70)]
    for i, (n, v) in enumerate(rows):
        y = y0 + 84 + i * 64
        d.rounded_rectangle([x0 + 16, y, x1 - 16, y + 52], 12, fill=(44, 34, 56) if i % 2 == 0 else (36, 28, 46))
        if i < 3:
            d.ellipse([x0 + 26, y + 8, x0 + 62, y + 44], fill=medal[i], outline=(60, 40, 20), width=3)
        d.text((x0 + 44, y + 26), str(i + 1), font=font(24), fill=(40, 26, 14) if i < 3 else (220, 220, 230), anchor="mm")
        d.text((x0 + 76, y + 26), n, font=font(24), fill=(255, 255, 255), anchor="lm")
        d.text((x1 - 30, y + 26), v, font=font(22), fill=(255, 214, 120), anchor="rm")
    return im


def card_chests():
    """the chest opening reel landing on a Legendary, and the Treasure Bag's chests"""
    im = bg_gradient((26, 40, 60), (12, 14, 26))
    glow(im, (CW * 0.25, -60, CW * 0.75, 260), (255, 170, 60), 60, 0.55)
    d = ImageDraw.Draw(im)
    # the reel: real loot scrolling by, braking on Thunderfury
    picks = [(16955, 4), (14152, 4), (12640, 4), (19019, 5), (16900, 4), (15063, 4), (18832, 4)]
    d.rounded_rectangle([20, 40, CW - 20, 200], 20, fill=(10, 8, 16, 220), outline=(200, 160, 90), width=4)
    S = 96
    for i, (iid, q) in enumerate(picks):
        x = 46 + i * 112
        if q == 5:
            glow(im, (x - 40, 30, x + S + 40, 220), (255, 140, 20), 30, 0.9)
        item_tile(im, gear_icon(iid), x, 72, S, q)
    d = ImageDraw.Draw(im)
    mx = 46 + 3 * 112 + S / 2
    d.polygon([(mx - 18, 26), (mx + 18, 26), (mx, 54)], fill=(255, 214, 90), outline=(80, 50, 10))
    d.polygon([(mx - 18, 214), (mx + 18, 214), (mx, 186)], fill=(255, 214, 90), outline=(80, 50, 10))
    # the Treasure Bag
    x0, y0 = 30, 250
    d.rounded_rectangle([x0, y0, x0 + 500, CH - 26], 20, fill=(30, 22, 18, 235), outline=(200, 160, 90), width=4)
    d.text((x0 + 24, y0 + 34), "Treasure Bag", font=font(30, title=True), fill=(255, 220, 140), anchor="lm")
    chests = [("INV_Box_02", "x3"), ("INV_Box_04", "x1"), ("INV_Box_01", "x2"), ("INV_Box_03", "x1")]
    for i, (n, cnt) in enumerate(chests):
        x = x0 + 28 + i * 118
        icon_tile(im, n, x, y0 + 80, 88)
        d.text((x + 82, y0 + 160), cnt, font=font(26), fill=(255, 255, 255), anchor="rm", stroke_width=3, stroke_fill=(0, 0, 0))
    x = chip(im, "Open", x0 + 150, CH - 62, 26, fill=(140, 40, 30, 240), edge=(255, 200, 110), color=(255, 240, 210))
    chip(im, "All", x + 14, CH - 62, 26, fill=(140, 40, 30, 240), edge=(255, 200, 110), color=(255, 240, 210))
    shadow(im, 690, CH - 30, 230)
    paste(im, cat_image({"fur": "fur_ginger", "head": "ach_crown"}, 280), 690, CH - 26)
    for x, y in ((560, 260), (800, 250), (590, 420)):
        im.alpha_composite(sprite("sparkle", 38, (255, 240, 200)), (x, y))
    return im


def round_icon(im, name, cx, cy, r):
    d = ImageDraw.Draw(im)
    d.ellipse([cx - r - 5, cy - r - 5, cx + r + 5, cy + r + 5], fill=(180, 50, 40), outline=(255, 200, 120), width=4)
    ic = icon(name, int(r * 1.5))
    m = Image.new("L", ic.size, 0)
    ImageDraw.Draw(m).ellipse([0, 0, ic.width - 1, ic.height - 1], fill=255)
    ic.putalpha(m)
    im.alpha_composite(ic, (int(cx - ic.width / 2), int(cy - ic.height / 2)))


def card_window():
    """the main window (its tabs, the cat in its gear, the gear list) and the phone-sized compact view"""
    im = bg_gradient((40, 46, 70), (16, 18, 30))
    glow(im, (CW * 0.1, 0, CW * 0.9, CH), (110, 130, 220), 80, 0.4)
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = 30, 34, 580, 486
    d.rounded_rectangle([x0, y0, x1, y1], 18, fill=(20, 16, 30), outline=(150, 130, 110), width=5)
    d.rounded_rectangle([x0 + 10, y0 + 10, x1 - 10, y0 + 46], 10, fill=(60, 30, 30))
    d.text((x0 + 24, y0 + 28), "TapCatForever", font=font(22), fill=(255, 200, 90), anchor="lm")
    tabs = ["Gear", "Adventure", "Professions", "Casino"]   # four of the window's tabs (UI.lua tabNames)
    bw = (x1 - x0 - 28 - 3 * 6) / 4
    for i, t in enumerate(tabs):
        bx = x0 + 14 + i * (bw + 6); by = y0 + 56
        d.rounded_rectangle([bx, by, bx + bw, by + 40], 9, fill=(210, 80, 40) if i == 0 else (150, 40, 30))
        d.text((bx + bw / 2, by + 20), t, font=font(22), fill=(255, 235, 200), anchor="mm")
    ids = {"HEAD": 16955, "SHOULDER": 16953, "CHEST": 16958, "MAINHAND": 17182}
    glow(im, (x0 + 10, y0 + 140, x0 + 260, y1), (255, 210, 120), 40, 0.35)
    paste(im, cat_image(gear_look("PALADIN", ids, "fur_snow"), 260), x0 + 128, y1 - 16)
    rows = [(17182, 5, "Sulfuras"), (16955, 4, "Judgement Crown"), (16958, 4, "Judgement Breastplate")]
    for i, (iid, q, name) in enumerate(rows):
        ry = y0 + 116 + i * 84
        d.rounded_rectangle([x0 + 246, ry, x1 - 12, ry + 72], 12, fill=(40, 34, 56), outline=(90, 80, 120), width=2)
        im.alpha_composite(icon(gear_icon(iid), 56), (x0 + 256, ry + 8))
        d.rounded_rectangle([x0 + 253, ry + 5, x0 + 315, ry + 67], 9, outline=QUALITY[q], width=3)
        f = font(23)
        while d.textlength(name, font=f) > x1 - x0 - 340 and f.size > 18: f = font(f.size - 1)
        d.text((x0 + 324, ry + 36), name, font=f, fill=QUALITY[q], anchor="lm")
    chip(im, "Equip best", x0 + 400, y1 - 40, 26, fill=(150, 40, 30, 240), edge=(255, 200, 110), color=(255, 240, 210), anchor="m")
    # the phone-sized view
    px0, py0, px1, py1 = 618, 84, 806, 486
    d.rounded_rectangle([px0, py0, px1, py1], 30, fill=(10, 10, 14), outline=(180, 180, 200), width=5)
    d.rounded_rectangle([px0 + 12, py0 + 30, px1 - 12, py1 - 30], 14, fill=(26, 20, 36))
    paste(im, cat_image({"fur": "fur_ginger"}, 150), (px0 + px1) / 2, py0 + 196)
    for k, n in enumerate(("INV_Misc_Bag_10", "INV_Sword_04", "INV_Pick_02", "INV_Misc_Coin_01")):
        i, j = divmod(k, 2)
        round_icon(im, n, px0 + 56 + j * 76, py0 + 256 + i * 78, 28)
    return im


CARDS = [("art_cat", card_cat), ("art_adventure", card_adventure), ("art2_gear", card_gear), ("art2_sets", card_sets),
         ("art2_professions", card_professions), ("art2_mine", card_mine), ("art2_garden", card_garden),
         ("art2_casino", card_casino), ("art2_duels", card_duels), ("art2_faire", card_faire),
         ("art2_expeditions", card_expeditions), ("art2_friends", card_friends), ("art2_chests", card_chests),
         ("art2_window", card_window)]

if __name__ == "__main__":
    only = os.environ.get("ONLY")
    for name, fn in CARDS:
        if only and only not in name: continue
        im = frame_border(fn())
        im.resize((W, H), Image.LANCZOS).save(os.path.join(ROOT, "media", name + ".png"), optimize=True)
        print("wrote media/%s.png" % name)
