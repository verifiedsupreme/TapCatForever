"""Deepdelver's Regalia (1.8.0, Deepdelve M8): the set a cat earns deep in Deepdelve. The Molten Miner's Helm
(a dark iron hard hat with molten cracks and a candle in a brass lamp holder), the Kobold Candle ("You no take
candle", a fat dripping wax stub stuck over one ear), the Ore Cart Pack (a tiny mine cart on the back with ore
bobbing in it), the Sulfuron Pick (a pickaxe of glowing Sulfuron), the Geode Lantern (a cracked-open geode in a
brass cage, glowing crystals inside), the Crystal Satchel (a leather satchel bursting with crystals), the
Ragnaros Ember Aura (Sulfuras orange embers and flames) and the Deep Strata Glow (a slow purple shimmer). No zone,
bosses or recipes: Deepdelve gives the pieces (DeepdelveRegalia.lua, DeepdelveGeode.lua, DeepdelveStrata.lua);
the Cabinet's Crystal Chips tap effect joins the set in DeepdelveRegalia.lua.
  python3 tools/sets/deepdelvers_regalia.py            -> Art/v/k_ddreg_*.tga, Art/ddreg_*.tga, Sets/DeepdelversRegalia.lua
  python3 tools/set_preview.py tools/sets/deepdelvers_regalia.py <out>   -> animated preview
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: dark iron, molten lava, brass, wax, mine cart wood, crystals, Sulfuron
IRON, IRON2, IRON3 = "#3a3436", "#565054", "#77706f"
LAVA, LAVA2, HOT, CORE = "#e2461a", "#ff8a1e", "#ffc93a", "#fff2b0"
BRASS, BRASS2, BRASSD = "#d9a441", "#f4cf72", "#94672a"
WAX, WAX2, WAXD = "#f4d36a", "#fff0b0", "#c99b3a"
WOOD, WOOD2, WOODD = "#9a6236", "#c08550", "#6a3f20"
LEATH, LEATH2, LEATHD = "#8a5a32", "#b37b4a", "#5e3a1e"
CRY, CRY2, CRYD = "#b48cff", "#e2d2ff", "#7a52c8"
AQUA, AQUA2 = "#5fd6ff", "#c8f4ff"
SULF, SULF2, SULFD = "#ffb02e", "#ffe08a", "#c4641a"
COPPER, THOR, DIRON = "#d9824a", "#5fbf76", "#7a4a4a"


def A(part): return "ddreg_" + part
def H(x, y): return 2 * (128 + 0.8 * (x - 128)), 2 * (32 + 0.8 * (y - 28))
def B(x, y): return 2 * x, 2 * (y + 16)
def box(c, w, h): return [round(c[0] - w), round(c[1] - h), round(c[0] + w), round(c[1] + h)]


def flame(x, y, h, w, lean=0.0, ink=3.2, cols=(LAVA, LAVA2, HOT, CORE)):
    """a sticker flame standing on (x, y): tip h above, base half-width w, tip pushed sideways by lean"""
    out = ""
    for k, (s, col) in enumerate(zip((1.0, 0.72, 0.46, 0.24), cols)):
        hh, ww, tx = h * s, w * s, x + lean * s
        by = y - h * (1 - s) * 0.18
        d = ("M %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z"
             % (x - ww, by, x - ww * 1.15, by - hh * 0.45, tx - ww * 0.45, by - hh * 0.72, tx, by - hh,
                tx + ww * 0.55, by - hh * 0.66, x + ww * 1.15, by - hh * 0.42, x + ww, by, x, by + ww * 0.95, x - ww, by))
        out += P(d, col, ink if k == 0 else 0)
    return out


def frames(n, fn, cel=False):
    """n flipbook frames: fn(rnd, k) draws frame k with its own random flicker"""
    return {"fl%d" % (k + 1): (fn(random.Random(300 + k), k), True) if cel else fn(random.Random(300 + k), k) for k in range(n)}


def lava_crack(pts, w=4):
    d = "M " + " L ".join("%.1f %.1f" % p for p in pts)
    return LN(d, INK, w + 3) + LN(d, LAVA2, w) + LN(d, HOT, max(1.5, w - 2.5))


def crystal(x, y, h, w, ang, fill=CRY, hi=CRY2, ink=3):
    """a pointed crystal standing on (x, y), leaning ang degrees"""
    s = P("M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - w, y, x - w, y - h * 0.62, x, y - h, x + w, y - h * 0.62, x + w, y), fill, ink)
    s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - w * 0.5, y - 2, x - w * 0.5, y - h * 0.6, x, y - h * 0.92), hi, 0, ' opacity=".8"')
    return '<g transform="rotate(%.1f %.1f %.1f)">%s</g>' % (ang, x, y, s)


# ---------------------------------------------------------------- the Molten Miner's Helm (head space)
DOME = "M 50 92 Q 50 26 128 20 Q 206 26 206 92 Z"
BRIM = "M 34 96 Q 128 72 222 96 L 220 108 Q 128 86 36 108 Z"
HELM_CRACKS = [[(70, 84), (78, 64), (72, 50), (84, 36)], [(186, 84), (178, 62), (186, 48), (174, 36)],
               [(96, 86), (104, 70), (98, 60)], [(160, 86), (152, 70), (158, 60)]]


def helm():
    s = P(DOME, IRON, 5)
    s += P("M 66 86 Q 64 40 118 30 Q 82 44 80 86 Z", IRON2, 0, ' opacity=".9"')        # a sheen on the dome
    s += LN("M 128 22 L 128 88", IRON3, 6) + LN("M 128 22 L 128 88", INK, 1.6, .5)      # the ridge
    for c in HELM_CRACKS: s += lava_crack(c, 3.6)
    for x in (62, 92, 164, 194): s += CI(x, 90, 3.2, IRON3, 1.8)                          # rivets
    s += P(BRIM, IRON2, 4.5) + LN("M 42 101 Q 128 80 214 101", IRON3, 2.2)
    # the brass lamp holder and its candle
    s += RC(106, 38, 44, 32, BRASS, 6, 4) + RC(112, 44, 32, 20, "#5a3a20", 4, 2.5)
    s += CI(128, 54, 8, HOT, 2.5) + CI(128, 54, 4, CORE, 0)
    s += RC(118, 8, 20, 34, WAX, 4, 3.6) + P("M 118 14 Q 122 24 120 30 Q 126 26 128 16 Z", WAX2, 0)
    s += LN("M 128 8 L 128 2", INK, 2.4)
    return HEAD(s)


def helm_cracks():
    s = "".join(LN("M " + " L ".join("%.1f %.1f" % p for p in c), CORE, 2) for c in HELM_CRACKS)
    s += '<g filter="url(#blur)">%s</g>' % CI(128, 54, 12, HOT, 0)
    return HEAD(s)


def helm_flame(rnd, k):
    return HEAD(flame(128, 4, 30 * (0.85 + rnd.random() * 0.3), 8, lean=(rnd.random() - 0.5) * 10))


# ---------------------------------------------------------------- the Kobold Candle (head space, over the right ear)
CX, CY = 190, 40


CANDLE_TF = "translate(%d %d) scale(1.35) rotate(16) translate(%d %d)" % (CX, CY + 20, -CX, -(CY + 20))


def candle():
    s = '<g transform="%s">' % CANDLE_TF
    s += P("M %d %d Q %d %d %d %d L %d %d Q %d %d %d %d Z" % (CX - 18, CY + 32, CX - 22, CY + 40, CX, CY + 42, CX + 18, CY + 36,
                                                             CX + 22, CY + 28, CX - 18, CY + 32), WAXD, 3.5)   # the puddle of wax
    s += RC(CX - 13, CY - 14, 26, 48, WAX, 6, 4)
    s += P("M %d %d L %d %d Q %d %d %d %d L %d %d Z" % (CX - 13, CY - 6, CX - 13, CY + 18, CX - 9, CY + 22, CX - 7, CY + 14, CX - 7, CY - 8), WAX2, 0)
    for x, ln in ((CX - 6, 18), (CX + 6, 12)):                                            # drips
        s += P("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (x - 4, CY - 13, x - 5, CY - 13 + ln, x, CY - 11 + ln, x + 5, CY - 13 + ln, x + 4, CY - 13), WAX, 2.5)
    s += LN("M %d %d L %d %d" % (CX, CY - 14, CX, CY - 22), INK, 2.6)
    s += "</g>"
    return HEAD(s)


def candle_flame(rnd, k):
    s = '<g transform="%s">%s</g>' % (CANDLE_TF, flame(CX, CY - 20, 26 * (0.85 + rnd.random() * 0.3), 7, lean=(rnd.random() - 0.5) * 9, ink=3))
    return HEAD(s)


# ---------------------------------------------------------------- the Ore Cart Pack (back, over the left shoulder)
CART_TF = "translate(14 -26)"
TUB = "M 150 96 L 232 96 L 222 142 L 160 142 Z"


def cart_body():
    s = LN("M 172 110 Q 140 120 116 136", INK, 9) + LN("M 172 110 Q 140 120 116 136", LEATH, 5)   # the strap
    s += P(TUB, WOOD, 5)
    for y in (110, 126): s += LN("M %d %d L %d %d" % (152 + (y - 96) * 0.2, y, 230 - (y - 96) * 0.2, y), WOODD, 2.2, .8)
    s += RC(146, 90, 90, 12, IRON2, 4, 4) + LN("M 150 96 L 232 96", IRON3, 2)
    for x in (156, 226): s += RC(x - 4, 94, 8, 48, IRON, 2, 3)
    for x in (168, 214): s += CI(x, 148, 11, IRON, 4.5) + CI(x, 148, 4, IRON3, 2)
    return s


def ore_lumps(dy):
    s = ""
    for x, y, r, col in ((166, 90, 11, COPPER), (186, 84, 13, THOR), (206, 88, 12, DIRON), (222, 92, 9, COPPER), (176, 94, 8, SULF)):
        s += CI(x, y + dy, r, col, 3.2) + ('<g opacity=".55">%s</g>' % CI(x - r * 0.3, y + dy - r * 0.35, r * 0.32, "#ffffff", 0))
    return s


def cart():
    return '<g transform="%s">%s%s%s</g>' % (CART_TF, ore_lumps(0), cart_body(), "")


def cart_ore(rnd, k):
    dy = (0, -3, -5, -2)[k]
    return '<g transform="%s">%s</g>' % (CART_TF, ore_lumps(dy) + P(TUB, WOOD, 5) + RC(146, 90, 90, 12, IRON2, 4, 4) + LN("M 150 96 L 232 96", IRON3, 2)
                                          + "".join(RC(x - 4, 94, 8, 48, IRON, 2, 3) for x in (156, 226)))


# ---------------------------------------------------------------- the Sulfuron Pick (right paw)
PICK_HEAD = "M -56 -150 Q -30 -194 0 -192 Q 30 -194 56 -150 Q 32 -170 0 -170 Q -32 -170 -56 -150 Z"


def pick():
    s = RC(-6, -170, 12, 196, "#3a2a24", 4, 4)
    for y in (-20, -50, -80, -110): s += RC(-9, y - 5, 18, 10, SULFD, 3, 3)
    s += CI(0, 24, 9, IRON2, 4) + CI(0, 24, 4.5, SULF, 0)
    s += P(PICK_HEAD, SULF, 5)
    s += P("M -48 -156 Q -28 -184 0 -184 Q -26 -176 -48 -156 Z", SULF2, 0, ' opacity=".9"')
    s += lava_crack([(-40, -166), (-28, -176), (-16, -176)], 3) + lava_crack([(16, -176), (28, -176), (40, -166)], 3)
    s += RC(-14, -198, 28, 34, IRON, 5, 4) + CI(0, -181, 7, HOT, 3) + CI(0, -181, 3.5, CORE, 0)
    return RHAND(s)


def pick_glow():
    s = LN("M -40 -166 L -28 -176 L -16 -176", CORE, 2) + LN("M 16 -176 L 28 -176 L 40 -166", CORE, 2)
    s += '<g filter="url(#blur)">%s</g>' % (CI(0, -181, 12, HOT, 0) + CI(-50, -152, 7, HOT, 0) + CI(50, -152, 7, HOT, 0))
    return RHAND(s)


def pick_mask():
    return RHAND(P(PICK_HEAD, "#ffffff", 0))


def pick_flames(rnd, k):
    s = ""
    for x, y, h, ln in ((-52, -152, 18, -8), (52, -152, 18, 8), (-22, -190, 16, -4), (22, -190, 16, 4)):
        s += flame(x, y, h * (0.75 + rnd.random() * 0.5), 5, lean=ln + (rnd.random() - 0.5) * 6, ink=2.6)
    return RHAND(s)


# ---------------------------------------------------------------- the Geode Lantern (left paw)
LX, LY = 88, 172


def lantern():
    x, y = LX, LY - 34
    s = LN("M %d %d Q %d %d %d %d" % (x - 12, y - 34, x, y - 52, x + 12, y - 34), INK, 6) + LN("M %d %d Q %d %d %d %d" % (x - 12, y - 34, x, y - 52, x + 12, y - 34), BRASS, 3)
    s += RC(x - 18, y - 36, 36, 10, BRASS, 4, 3.6)
    s += CI(x, y, 24, "#6b5f74", 4.5) + CI(x, y, 18, "#2a1f3a", 0)                     # the geode's shell, cracked open
    for dx, dy, h, a, col in ((-8, 10, 22, -20, CRY), (2, 12, 28, 4, AQUA), (10, 10, 20, 24, CRY), (-2, 12, 14, -40, AQUA)):
        s += crystal(x + dx, y + dy, h, 4.5, a, col, CRY2 if col == CRY else AQUA2, 2.2)
    for a in (-60, 0, 60, 180): s += LN("M %.1f %.1f L %.1f %.1f" % (x + math.sin(math.radians(a)) * 20, y - math.cos(math.radians(a)) * 20,
                                                                    x + math.sin(math.radians(a)) * 27, y - math.cos(math.radians(a)) * 27), BRASS, 4)
    s += RC(x - 16, y + 22, 32, 9, BRASS, 4, 3.6) + CI(x, y + 34, 4, BRASSD, 2.4)
    return s


def lantern_glow():
    x, y = LX, LY - 34
    return '<g filter="url(#blur)">%s</g>' % CI(x, y, 22, CRY, 0) + ('<g opacity=".7">%s</g>' % CI(x, y + 2, 9, CRY2, 0))


# ---------------------------------------------------------------- the Crystal Satchel (back, by the hip)
SAT_TF = "translate(14 22)"
BAG = "M 162 118 Q 160 104 176 102 L 226 102 Q 240 104 238 118 L 234 172 Q 232 184 218 184 L 180 184 Q 166 184 164 172 Z"


def satchel():
    s = LN("M 178 104 Q 140 96 104 126", INK, 9) + LN("M 178 104 Q 140 96 104 126", LEATH2, 5)
    for x, h, a, col in ((176, 34, -18, CRY), (192, 44, -4, AQUA), (208, 38, 10, CRY), (224, 28, 26, AQUA), (200, 24, -30, CRY)):
        s += crystal(x, 112, h, 7, a, col, CRY2 if col == CRY else AQUA2, 2.8)
    s += P(BAG, LEATH, 5)
    s += P("M 168 120 Q 170 108 180 108 L 196 108 L 194 176 L 182 176 Q 170 176 170 168 Z", LEATH2, 0, ' opacity=".6"')
    s += P("M 162 116 L 238 116 L 236 140 Q 200 152 164 140 Z", LEATHD, 4)               # the flap
    s += RC(192, 132, 16, 14, BRASS, 3, 3) + RC(197, 136, 6, 6, BRASSD, 1, 1.4)
    for x, y in ((172, 160), (226, 160)): s += LN("M %d %d l 4 4 M %d %d l 4 -4" % (x, y, x, y + 8), LEATHD, 1.6)
    return '<g transform="%s">%s</g>' % (SAT_TF, s)


def satchel_glow():
    s = ""
    for x, y in ((176, 92), (192, 84), (208, 88), (224, 96)): s += CI(x, y, 8, "#ffffff", 0)
    return '<g transform="%s"><g filter="url(#blur)">%s</g></g>' % (SAT_TF, s)


# ---------------------------------------------------------------- data
EMBERS = {"kind": "particles", "sprite": "a_ember", "blend": "ADD", "color": [1.0, 0.75, 0.3], "color2": [1.0, 0.3, 0.08]}
SULFURAS = [1.0, 0.55, 0.12]
STRATA = [0.66, 0.38, 1.0]

SET = {
    "key": "ddreg", "name": "Deepdelver's Regalia", "zone": None, "lua": "DeepdelversRegalia", "file": "deepdelvers_regalia",
    "deepdelve": "regalia",
    "about": "Deepdelver's Regalia: Deepdelve's own set (the Molten Miner's Helm, the Kobold Candle, the Ore Cart Pack, the Sulfuron Pick, the Geode Lantern, the Crystal Satchel, the Ragnaros Ember Aura and the Deep Strata Glow), earned deep in the mine.",
    "preview_fur": "fur_ginger",
    "pieces": [
        {"id": "dd_molten_helm", "slot": "head", "kind": "head", "art": A("helm"), "name": "Molten Miner's Helm", "rarity": 4,
         "icon": "INV_Helmet_25", "word": "helm",
         "svg": helm(), "layers": dict(frames(3, helm_flame), cracks=helm_cracks()),
         "anim": [
             {"kind": "flip", "keys": [K(A("helm"), "fl%d" % i) for i in range(1, 4)], "fps": 9},
             {"kind": "pulse", "key": K(A("helm"), "cracks"), "a": [0.2, 1.0], "speed": 2.4, "blend": "ADD"},
             dict(EMBERS, n=3, box=box(H(128, 0), 16, 10), vx=[-10, 10], vy=[-70, -40], life=[0.8, 1.3], size=[10, 16], sway=5, at="front"),
         ]},
        {"id": "dd_kobold_candle", "slot": "acc", "kind": "acc", "art": A("candle"), "name": "Kobold Candle", "rarity": 3,
         "icon": "INV_Misc_Candle_02", "word": "candle",
         "svg": candle(), "layers": frames(3, candle_flame),
         "anim": [
             {"kind": "flip", "keys": [K(A("candle"), "fl%d" % i) for i in range(1, 4)], "fps": 8},
             {"kind": "pulse", "sprite": "a_glow", "rect": box(H(200, 0), 34, 30), "color": [1.0, 0.8, 0.4], "a": [0.15, 0.4], "speed": 3.0,
              "blend": "ADD", "flicker": True, "at": "front"},
         ]},
        {"id": "dd_ore_cart_pack", "slot": "back", "kind": "back", "art": A("cart"), "name": "Ore Cart Pack", "rarity": 4,
         "icon": "INV_Misc_Bag_09", "word": "ore cart",
         "svg": cart(), "layers": frames(4, cart_ore, cel=True),
         "anim": [
             {"kind": "flip", "keys": [K(A("cart"), "fl%d" % i) for i in range(1, 5)], "fps": 5},
             {"kind": "glint", "sprite": "t_sparkle", "n": 1, "spots": [box(B(176, 84), 30, 12)], "life": 0.8, "size": [10, 16], "gap": [1.0, 2.4],
              "color": [1.0, 0.9, 0.6], "at": "front"},
         ]},
        {"id": "dd_sulfuron_pick", "slot": "main", "kind": "weapon", "art": A("pick"), "name": "Sulfuron Pick", "rarity": 5,
         "icon": "INV_Pick_02", "word": "pick",
         "svg": pick(), "layers": dict(frames(3, pick_flames), glow=pick_glow(), mask=pick_mask()),
         "anim": [
             {"kind": "scroll", "sprite": "a_lava", "mask": K(A("pick"), "mask"), "scale": 130, "vx": 10, "vy": -18, "alpha": 0.55},
             {"kind": "pulse", "key": K(A("pick"), "glow"), "a": [0.25, 1.0], "speed": 2.8, "blend": "ADD"},
             {"kind": "flip", "keys": [K(A("pick"), "fl%d" % i) for i in range(1, 4)], "fps": 9},
         ]},
        {"id": "dd_geode_lantern", "slot": "off", "kind": "held", "art": A("lantern"), "name": "Geode Lantern", "rarity": 4,
         "icon": "INV_Misc_Lantern_01", "word": "lantern",
         "svg": lantern(), "layers": {"glow": lantern_glow()},
         "anim": [
             {"kind": "pulse", "key": K(A("lantern"), "glow"), "a": [0.3, 0.9], "speed": 1.6, "blend": "ADD"},
             {"kind": "glint", "sprite": "t_sparkle", "n": 1, "spots": [box(B(LX, LY - 34), 20, 20)], "life": 0.8, "size": [10, 16], "gap": [0.8, 2.0],
              "color": [0.85, 0.75, 1.0], "at": "front"},
         ]},
        {"id": "dd_crystal_satchel", "slot": "back", "kind": "back", "art": A("satchel"), "name": "Crystal Satchel", "rarity": 4,
         "icon": "INV_Misc_Bag_17", "word": "satchel",
         "svg": satchel(), "layers": {"glow": satchel_glow()},
         "anim": [
             {"kind": "pulse", "key": K(A("satchel"), "glow"), "a": [0.0, 0.55], "speed": 1.8, "blend": "ADD"},
             {"kind": "glint", "sprite": "t_sparkle", "n": 2, "spots": [box(B(214, 108), 34, 18)], "life": 0.8, "size": [10, 18], "gap": [0.6, 1.8],
              "color": [0.85, 0.75, 1.0], "at": "front"},
         ]},
        {"id": "dd_ember_aura", "slot": "effect", "kind": "effect", "art": "fx_dd_ember", "name": "Ragnaros Ember Aura", "rarity": 5,
         "icon": "Spell_Fire_Incinerate", "word": "aura", "glow": tuple(SULFURAS),
         "fx": {"layer": "back", "anim": "flicker"},
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": SULFURAS, "a": [0.3, 0.7], "speed": 1.9, "blend": "ADD", "flicker": True, "at": "behind"},
             dict(EMBERS, n=8, box=[100, 230, 412, 470], vx=[-12, 12], vy=[-95, -55], life=[1.3, 2.3], size=[12, 22], sway=10, at="front"),
             dict(EMBERS, n=6, box=[80, 110, 432, 440], vx=[-10, 10], vy=[-75, -40], life=[1.6, 2.6], size=[11, 18], sway=8, at="behind"),
             {"kind": "particles", "sprite": "a_flame", "n": 4, "box": [120, 380, 392, 462], "vx": [-6, 6], "vy": [-70, -45], "life": [0.9, 1.4],
              "size": [20, 30], "alpha": 0.95, "color": [1.0, 0.7, 0.25], "at": "behind"},
         ]},
        {"id": "dd_strata_glow", "slot": "effect", "kind": "effect", "art": "fx_dd_strata", "name": "Deep Strata Glow", "rarity": 5,
         "icon": "Spell_Shadow_Twilight", "word": "glow", "glow": tuple(STRATA),
         "fx": {"layer": "back", "anim": "pulse"},
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": STRATA, "a": [0.15, 0.55], "speed": 0.7, "blend": "ADD", "at": "behind"},
             {"kind": "scroll", "sprite": "a_stars", "regions": ["body", "head", "paws"], "scale": 220, "vx": 4, "vy": -3, "color": [0.8, 0.65, 1.0], "alpha": 0.55, "blend": "ADD"},
             {"kind": "particles", "sprite": "a_wisp", "n": 4, "box": [110, 200, 402, 440], "vx": [-6, 6], "vy": [-35, -20], "life": [2.4, 3.4],
              "size": [30, 46], "sway": 10, "color": STRATA, "alpha": 0.6, "blend": "ADD", "at": "behind"},
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
