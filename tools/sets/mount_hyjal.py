"""Nordrassil's Vigil (2.0): the Battle for Mount Hyjal raid set, given whole to each cat on its first clear of Mount
Hyjal in Adventure (CosmeticSets.lua TCF:GrantRaidSet). Five pieces, cosmetic only:
  crown     Crown of Nordrassil: two branches of the World Tree growing up like antlers, green leaves and white
            blossoms on them, little wisp lights that glow and fade
  shoulders Ancient Bark Pauldrons: knotted bark with moss and a sprig of leaves, the moss sparkling now and then
  cloak     Cloak of the World Tree: drapes of overlapping leaves on both sides, a few leaves always drifting down
  staff     Doomfire Brand: Archimonde's black staff of jagged demon iron, green doomfire burning at its head
  aura      Embrace of the World Tree (the showpiece): golden-green leaves of Nordrassil whirl round the cat,
            tumbling as they fly, wisps of light rise, and Archimonde's green doomfire flickers at its feet
  python3 tools/sets/mount_hyjal.py              -> Art/v/k_hyjal_*.tga, Art/hyjal_*.tga, Sets/MountHyjal.lua
  python3 tools/set_preview.py tools/sets/mount_hyjal.py <out>
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *
from raidsetlib import *

ids = Ids("hj")
BARK, BARK2, BARK3, BARKD = "#6a4a2e", "#8a6440", "#b08a5e", "#3e2a18"
LEAF, LEAF2, LEAF3, LEAFD = "#3f9a32", "#6cc44a", "#b8ec7a", "#1f5a1c"
GLEAF, GLEAF2 = "#d8b23a", "#ffe07a"
BLOSSOM, BLOSSOM2 = "#fff6fb", "#ffc4dc"
WISP, WISP2 = "#e8fff0", "#a8ffd0"
MOSS = "#5a9a3a"
F1, F2, F3, F4 = FEL
IRON, IRON2 = "#2a2433", "#4a4058"
def A(p): return "hyjal_" + p

def leaf(x, y, L, w, ang, cols=(LEAF, LEAF2), ink=2.2, vein=LEAFD):
    """a leaf from its stem at (x, y), pointing at angle ang (0 = up)"""
    d = "M 0 0 C %.1f %.1f %.1f %.1f 0 %.1f C %.1f %.1f %.1f %.1f 0 0 Z" % (-w, -L * 0.25, -w * 0.8, -L * 0.75, -L, w * 0.8, -L * 0.75, w, -L * 0.25)
    s = P(d, cols[0], ink)
    s += P("M 0 0 C %.1f %.1f %.1f %.1f 0 %.1f Z" % (w * 0.8, -L * 0.25, w * 0.6, -L * 0.75, -L), cols[1], 0)
    s += LN("M 0 -1 L 0 %.1f" % (-L * 0.85), vein, 1.1, .8)
    return '<g transform="translate(%.1f %.1f) rotate(%.1f)">%s</g>' % (x, y, ang, s)

def blossom(x, y, r):
    s = ""
    for i in range(5):
        a = math.radians(i * 72 - 90)
        s += CI(x + r * 0.6 * math.cos(a), y + r * 0.6 * math.sin(a), r * 0.55, BLOSSOM, 1.4)
    s += CI(x, y, r * 0.35, "#ffd84a", 1.0)
    return s

def branch(pts, w=7):
    d = "M " + " ".join("%.1f %.1f" % p if i == 0 else "L %.1f %.1f" % p for i, p in enumerate(pts))
    return LN(d, INK, w + 3.5) + LN(d, BARK, w) + LN(d, BARK3, 1.6, .7)

# ================================================================ crown (body space)
ANTLER = [(84, 44), (70, 24), (60, 2), (50, -14)]
TINES = [((70, 24), (88, 6), (92, -8)), ((62, 6), (44, -4), (34, -2))]
WISPS = ((48, -20), (96, -12), (32, -6))
def crown_side():
    s = branch(ANTLER, 7.5)
    for t in TINES: s += branch(list(t), 5)
    for (x, y, a, L) in ((50, -14, -20, 16), (92, -8, 20, 14), (34, -2, -60, 14), (78, 14, 50, 13), (58, 0, -40, 12), (66, 30, -70, 12)):
        s += leaf(x, y, L, 6, a)
    s += blossom(58, -6, 6) + blossom(84, 2, 5) + blossom(40, -2, 4.5)
    return s

def crown():
    s = crown_side()
    s = s + mirror(s, 128)
    band = "M 68 52 Q 128 62 188 52 L 186 38 Q 128 48 70 38 Z"
    s += P(band, BARK2, 4)
    s += LN("M 72 42 Q 128 52 184 42", BARK3, 1.6, .8)
    # a woven ring of leaves round the band
    for i in range(8):
        x = 76 + i * 15
        y = 46 + 3.5 * (1 - ((x - 128) / 60.0) ** 2)
        s += leaf(x, y + 3, 12, 5, 70 if i % 2 else -70)
    s += blossom(128, 46, 7.5)
    return s

def crown_wisps():
    s = ""
    for x, y in WISPS:
        for xx in (x, 256 - x):
            s += blur(ids, CI(xx, y, 7, WISP2), 2.4) + CI(xx, y, 2.6, "#ffffff", 0)
    return s + blur(ids, CI(128, 46, 10, "#ffe8f4"), 3)

# ================================================================ shoulders (body space)
def bark_pauldron():
    cx, cy = SH_C
    s = ""
    for a, L in ((-50, 18), (-25, 22), (-2, 16)):
        s += leaf(cx - 8 + a * 0.3, cy - 14, L, 7, a)
    dome = "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 30, cy + 10, cx + 26, cy - 22, cx - 4, cy - 22,
                                                                   cx - 36, cy - 20, cx - 38, cy + 12, cx - 4, cy + 22, cx + 30, cy + 10)
    s += P(dome, BARK, 4.4)
    for k in range(5):
        x = cx - 30 + k * 13
        s += LN("M %d %d Q %d %d %d %d" % (x, cy - 16, x + 4, cy, x - 2, cy + 16), BARKD, 2, .8)
    s += P("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx - 34, cy - 4, cx - 18, cy - 22, cx + 6, cy - 20, cx - 4, cy - 10, cx - 34, cy - 4), MOSS, 2.4)
    s += EL(cx + 12, cy + 2, 5, 4, BARKD, 2.2) + EL(cx + 12, cy + 2, 2, 1.6, BARK3, 0)
    s += LN("M %d %d Q %d %d %d %d" % (cx - 38, cy + 10, cx - 4, cy + 22, cx + 30, cy + 8), INK, 7) + LN("M %d %d Q %d %d %d %d" % (cx - 38, cy + 10, cx - 4, cy + 22, cx + 30, cy + 8), BARK2, 4)
    return BOTH(s)

# ================================================================ cloak (side drapes)
def cloak():
    side = P(DRAPE_OUT[0], LEAFD, 4.4) + P(DRAPE_IN[0], "#2a4a1e", 3)
    pts = qpts((80, 112), (40, 150), (40, 200), 9)
    rnd = random.Random(2600)
    for i, (x, y) in enumerate(pts):
        for dx in (-10, 2):
            a = -150 + rnd.uniform(-20, 20) if dx < 0 else -175 + rnd.uniform(-15, 15)
            cols = (GLEAF, GLEAF2) if (i + dx) % 5 == 0 else (LEAF, LEAF2)
            side += leaf(x + dx + 6, y - 6, 18, 7, a, cols=cols)
    return side + mirror(side, 128)

# ================================================================ doomfire brand (right paw)
SL = 150
def staff():
    s = P("M -5 30 L -5 %d L 5 %d L 5 30 Z" % (-SL, -SL), IRON, 3.4)
    for y in (-40, -90): s += P("M -7 %d L 7 %d L 10 %d L 0 %d L -10 %d Z" % (y, y, y - 6, y - 12, y - 6), IRON2, 2.6)
    s += P("M -6 30 L 0 40 L 6 30 Z", IRON2, 2.6)
    y = -SL
    # jagged demon-iron prongs cradling the fire
    for sx in (-1, 1):
        s += P("M %d %d Q %d %d %d %d L %d %d Q %d %d %d %d Z" % (sx * 4, y + 6, sx * 22, y - 4, sx * 18, y - 30, sx * 12, y - 22, sx * 12, y - 6, sx * 2, y - 2), IRON2, 3)
    s += P("M -4 %d L 0 %d L 4 %d Z" % (y, y - 26, y), IRON2, 2.6)
    s += CI(0, y - 4, 5, F2, 2)
    return RHAND(s)

def doomfire(rnd, k):
    y = -SL - 8
    s = ""
    for x, h in ((-12, 26), (0, 38), (12, 26)):
        s += flame(x, y, h * (0.75 + rnd.random() * 0.45), 8, lean=rnd.uniform(-6, 6), ink=2.4, cols=FEL)
    return RHAND(s)

# ================================================================ aura: embrace of the world tree
def tumbling_leaf(k, gold):
    """a big leaf turning over as it flies (three turns), drawn round (128, 112) at 3 times its size"""
    sq = (1.0, 0.45, -0.7)[k]
    cols = (GLEAF, GLEAF2) if gold else (LEAF, LEAF2)
    s = blur(ids, CI(0, 0, 9, GLEAF2 if gold else LEAF3), 2.4, 0.6)
    s += '<g transform="scale(1 %.2f)">%s</g>' % (sq if sq != 0 else 0.1, leaf(0, 12, 24, 10, 0, cols=cols, ink=1.8))
    return at('<g transform="rotate(-60)">%s</g>' % s, 128, 112, 3.0)

def fire_ring(rnd, k):
    s = ""
    for i in range(9):
        a = math.pi * (0.06 + 0.88 * i / 8.0)
        x = 128 - 96 * math.cos(a)
        y = 214 + 9 * math.sin(a)
        h = (16 + 6 * math.sin(a)) * (0.6 + rnd.random() * 0.6)
        s += flame(x, y, h, 5.5, lean=rnd.uniform(-4, 4), ink=2.0, cols=FEL)
    return s

LEAF_ORBIT = dict(center=[256, 286], radius=[196, 60], period=8.0, dip=0, depth=[0.6, 1.0], dim=0.6)

# ================================================================ data
SET = {
    "key": "hyjal", "name": "Nordrassil's Vigil", "advRaid": "hyjal", 
    "raidBosses": ['Rage Winterchill', 'Anetheron', "Kaz'rogal", 'Azgalor', 'Archimonde'], "raidName": "Mount Hyjal", "short": "Hyjal",
    "lua": "MountHyjal", "file": "mount_hyjal",
    "about": "Nordrassil's Vigil: the Battle for Mount Hyjal raid set, given whole on each cat's first clear of Mount Hyjal in Adventure.",
    "preview_fur": "fur_chocolate",
    "pieces": [
        {"id": "set_hyjal_crown", "slot": "head", "kind": "head", "art": A("crown"), "name": "Crown of Nordrassil", "rarity": 5,
         "icon": "INV_Misc_Branch_01", "boss": "Archimonde", "word": "crown",
         "svg": crown(), "layers": {"wisp": crown_wisps()},
         "anim": [
             {"kind": "pulse", "key": K(A("crown"), "wisp"), "a": [0.1, 1.0], "speed": 1.1, "blend": "ADD"},
             {"kind": "glint", "sprite": "a_spark", "blend": "ADD", "n": 2, "spots": [cbox(30, -24, 226, 20)], "size": [10, 16],
              "life": 0.8, "gap": [0.6, 1.6], "color": [0.85, 1.0, 0.85]},
         ]},
        {"id": "set_hyjal_shoulders", "slot": "shoulder", "kind": "shoulder", "art": A("shoulders"), "name": "Ancient Bark Pauldrons", "rarity": 4,
         "icon": "INV_Shoulder_23", "boss": "Rage Winterchill", "word": "shoulders",
         "svg": bark_pauldron(),
         "anim": [{"kind": "glint", "sprite": "a_spark", "blend": "ADD", "n": 2, "spots": [cbox(26, 108, 80, 126), cbox(176, 108, 230, 126)],
                   "size": [10, 16], "life": 0.7, "gap": [0.8, 2.0], "color": [0.8, 1.0, 0.6]}]},
        {"id": "set_hyjal_cloak", "slot": "back", "kind": "back", "art": A("cloak"), "name": "Cloak of the World Tree", "rarity": 4,
         "icon": "INV_Misc_Cape_11", "boss": "Azgalor", "word": "cloak",
         "svg": cloak(),
         "anim": [{"kind": "particles", "sprite": "t_leaf", "n": 4, "box": cbox(24, 120, 232, 170), "vx": [-10, 10], "vy": [28, 46],
                   "life": [2.0, 2.8], "size": [12, 18], "spin": [-2, 2], "sway": 14, "at": "front"}]},
        {"id": "set_hyjal_staff", "slot": "main", "kind": "weapon", "art": A("staff"), "name": "Doomfire Brand", "rarity": 5,
         "icon": "INV_Staff_53", "boss": "Kaz'rogal", "word": "staff",
         "svg": staff(), "layers": frames(3, doomfire, seed=2611),
         "anim": [{"kind": "flip", "keys": [K(A("staff"), "fl%d" % i) for i in (1, 2, 3)], "fps": 9}]},
        {"id": "set_hyjal_aura", "slot": "effect", "kind": "effect", "art": A("aura"), "name": "Embrace of the World Tree", "rarity": 5,
         "icon": "Spell_Nature_Tranquility", "boss": "Archimonde", "word": "aura", "glow": (0.5, 1.0, 0.4),
         "fx": {"layer": "back", "anim": "pulse"},
         "layers": dict(**{"lf%d" % (i + 1): tumbling_leaf(i, i == 0) for i in range(3)}, **frames(3, fire_ring, seed=2621, name="df")),
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [0.55, 1.0, 0.45], "a": [0.3, 0.65], "speed": 0.8,
              "blend": "ADD", "at": "behind"},
             {"kind": "flip", "keys": [K(A("aura"), "df%d" % i) for i in (1, 2, 3)], "fps": 8, "at": "behind"},
             dict({"kind": "orbit", "keys": [K(A("aura"), "lf1"), K(A("aura"), "lf2"), K(A("aura"), "lf3"), K(A("aura"), "lf2")], "fps": 5, "n": 6,
                   "anchor": [256, 256], "scale": 0.75, "smallScale": 1.2, "bob": 18, "front": "front", "back": "behind",
                   "trail": {"sprite": "a_spark", "n": 2, "size": 14, "gap": 0.1, "lead": 1.0, "scatter": 4, "color": [0.8, 1.0, 0.6], "alpha": 0.8}},
                  **LEAF_ORBIT),
             {"kind": "particles", "sprite": "a_wisp", "n": 5, "box": cbox(30, 140, 226, 214), "vx": [-8, 8], "vy": [-60, -35],
              "life": [1.6, 2.4], "size": [22, 34], "color": [0.85, 1.0, 0.9], "color2": [0.5, 1.0, 0.6], "alpha": 0.7, "sway": 10, "at": "front"},
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
