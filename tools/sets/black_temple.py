"""The Betrayer's Wings (2.0): the Black Temple raid set, given whole to each cat on its first clear of Black Temple in
Adventure (CosmeticSets.lua TCF:GrantRaidSet). Six pieces, cosmetic only:
  horns     Horns of the Betrayer: Illidan's great horns sweeping back from a headband of fel-green cloth, worn
            high so the cat can still see, its glowing runes breathing
  shoulders Illidari Spiked Pauldrons: black and violet plate with long curved spikes and a fel-green eye
  wings     Wings of the Betrayer (the showpiece): Illidan's demon wings, black membrane with glowing fel-green
            veins and edges, beating slowly behind the cat
  glaive    Warglaive of Azzinoth, in the right paw, and Warglaive of Azzinoth (off hand) in the left: twin
            crescent glaives with green fel fire licking along their blades
  aura      Flames of Azzinoth: green fel fire round the cat's feet, embers and a fel glow behind it
  python3 tools/sets/black_temple.py             -> Art/v/k_bt_*.tga, Art/bt_*.tga, Sets/BlackTemple.lua
  python3 tools/set_preview.py tools/sets/black_temple.py <out>
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *
from raidsetlib import *

ids = Ids("bt")
K0, K1, K2, K3 = "#0c0a12", "#1a1424", "#2c2240", "#46386a"
VIO, VIO2 = "#5a3a8a", "#8a62c8"
HORN, HORN2, HORND = "#3a2e34", "#5e4c52", "#1c1418"
CLOTH, CLOTH2 = "#2f7a1c", "#58b034"
F1, F2, F3, F4 = FEL
STEEL, STEEL2, STEEL3 = "#9aa4b0", "#c8d0da", "#eef4fa"
def A(p): return "bt_" + p

def fel(x, y, h, w, lean=0.0, ink=2.4): return flame(x, y, h, w, lean, ink, cols=FEL)

# ================================================================ horns (body space)
HORN_L = ((86, 42), (98, 32), (52, 40), (74, 12), (44, -36))
def big_horn(base_a, base_b, c1, c2, tip, ink=4.0):
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (base_a + c1 + tip + c2 + base_b)
    s = P(d, HORN, ink)
    for k in range(1, 6):
        t = 0.1 + 0.14 * k
        a, b = qb(base_a, c1, tip, t), qb(tip, c2, base_b, 1 - t)
        s += LN("M %.1f %.1f L %.1f %.1f" % (a + b), HORND, 2.2, .8)
    g = [qb(base_a, c1, tip, t) for t in (0.1, 0.3, 0.5, 0.7)]
    s += LN(pts_d([(x + 2.5, y - 1) for x, y in g]), HORN2, 2.4, .9)
    return s + P(d, "none", ink)

def rune_marks(y0):
    s = ""
    for x in (88, 106, 150, 168):
        y = y0 + 3 * (1 - ((x - 128) / 60.0) ** 2)
        s += LN("M %.1f %.1f L %.1f %.1f L %.1f %.1f" % (x - 4, y - 3, x, y + 3, x + 4, y - 3), F3, 1.6)
    s += LN("M 124 %.1f L 128 %.1f L 132 %.1f M 128 %.1f L 128 %.1f" % (y0, y0 + 6, y0, y0 - 3, y0 + 7), F3, 1.6)
    return s

def horns():
    h = big_horn(*HORN_L)
    s = h + mirror(h, 128)
    band = "M 66 54 Q 128 64 190 54 L 188 40 Q 128 50 68 40 Z"
    s += P(band, CLOTH, 4)
    s += LN("M 70 44 Q 128 54 186 44", CLOTH2, 1.6, .9)
    # the tails of the blindfold, fluttering at the back left
    s += P("M 70 48 Q 52 56 44 74 L 52 72 Q 58 60 72 54 Z", CLOTH, 3)
    s += rune_marks(46)
    return s

def horns_glow():
    s = blur(ids, LN("M 70 47 Q 128 57 186 47", F2, 9), 3)
    return s + blur(ids, rune_marks(46), 1.4) + rune_marks(46)

# ================================================================ shoulders (body space)
def pauldron():
    cx, cy = SH_C
    s = ""
    for x, y, a, ln in ((cx - 26, cy - 10, -62, 30), (cx - 8, cy - 18, -30, 36), (cx + 12, cy - 18, -4, 24)):
        tip = (x + math.sin(math.radians(a)) * ln, y - math.cos(math.radians(a)) * ln)
        mid = (x + math.sin(math.radians(a + 25)) * ln * 0.55, y - math.cos(math.radians(a + 25)) * ln * 0.55)
        s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Z" % (x - 7, y + 6, mid[0], mid[1], tip[0], tip[1], x + 7, y + 6), K2, 3.2)
        s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x - 5, y + 2, mid[0] - 2, mid[1], tip[0], tip[1]), VIO2, 1.4, .8)
    dome = "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 30, cy + 10, cx + 26, cy - 22, cx - 4, cy - 22,
                                                                   cx - 36, cy - 20, cx - 38, cy + 12, cx - 4, cy + 22, cx + 30, cy + 10)
    s += P(dome, K1, 4.4)
    s += LN("M %d %d Q %d %d %d %d" % (cx - 28, cy - 12, cx - 10, cy - 20, cx + 14, cy - 16), VIO, 3, .9)
    s += LN("M %d %d Q %d %d %d %d" % (cx - 38, cy + 10, cx - 4, cy + 22, cx + 30, cy + 8), INK, 8) + LN("M %d %d Q %d %d %d %d" % (cx - 38, cy + 10, cx - 4, cy + 22, cx + 30, cy + 8), VIO, 5)
    # a fel eye set in the plate
    s += P("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx - 14, cy, cx - 4, cy - 9, cx + 6, cy, cx - 4, cy + 8, cx - 14, cy), F2, 2.4)
    s += EL(cx - 4, cy, 1.6, 4.4, K0, 0)
    return BOTH(s)

def pauldron_glow():
    cx, cy = SH_C
    return BOTH(blur(ids, EL(cx - 4, cy, 12, 8, F2, 0), 2.6) + EL(cx - 4, cy - 1, 4, 2, F4, 0))

# ================================================================ wings of the betrayer (back)
ROOT = (98, 112)
END = (66, 154)
WING_REST = [(-128, 100), (-130, 136), (-148, 128), (-166, 110), (-184, 84)]
WING_UP = [(-108, 112), (-112, 152), (-128, 146), (-148, 132), (-172, 110)]
def wing_pts(lift):
    out = []
    for (a0, r0), (a1, r1) in zip(WING_REST, WING_UP):
        a, r = math.radians(a0 + (a1 - a0) * lift), r0 + (r1 - r0) * lift
        out.append((ROOT[0] + r * math.cos(a), ROOT[1] + r * math.sin(a)))
    return out[0], out[1:]

GW = lgrad("btw", [(0, "#140c20"), (0.45, "#2c1a4a"), (1, "#53337f")], x1=1, y1=1, x2=0, y2=0)
def wing(lift):
    W, tips = wing_pts(lift)
    R = ROOT
    E = ((R[0] + W[0]) / 2 + 6, (R[1] + W[1]) / 2 - 6)
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f" % (R + E + W + tips[0])
    trail = "M %.1f %.1f" % tips[0]
    prev = tips[0]
    for t in tips[1:] + [END]:
        mx, my = (prev[0] + t[0]) / 2.0, (prev[1] + t[1]) / 2.0
        c = (mx + (W[0] - mx) * 0.22, my + (W[1] - my) * 0.22)
        d += " Q %.1f %.1f %.1f %.1f" % (c + t)
        trail += " Q %.1f %.1f %.1f %.1f" % (c + t)
        prev = t
    d += " L %.1f %.1f Z" % (R[0] - 4, R[1] + 30)
    s = GW + halo(ids, d, F2, 6, 3.5, 0.7)
    s += P(d, url("btw"), 4.2)
    veins = ""
    for t in tips:
        veins += "M %.1f %.1f L %.1f %.1f " % (W + t)
    # lighter violet panels between every other pair of fingers
    allt = tips + [END]
    panels = ""
    for i in range(0, len(allt) - 1, 2):
        panels += '<path d="M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" fill="#6a46a8" opacity=".55"/>' % (W + allt[i] + allt[i + 1])
    s += clip(ids, d, panels)
    s += clip(ids, d, blur(ids, LN(veins, F2, 4, .9), 1.6) + LN(veins, F3, 1.3, .95) + blur(ids, LN(trail, F2, 7, .8), 2.4))
    s += LN(trail, F3, 1.8, .95)
    # the arm bone and a claw at the wrist
    arm = "M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (R + E + W)
    s += LN(arm, INK, 7) + LN(arm, K2, 4) + LN(arm, VIO2, 1.2, .8)
    s += P("M %.1f %.1f l -4 -9 l 8 4 Z" % W, HORN2, 2)
    return s

def wings(lift):
    w = wing(lift)
    return w + mirror(w, 128)

# (review) a deeper beat (down past the rest pose, then fully up) so it reads at a glance
def wing_frame(rnd, k): return wings((-0.5, 0.35, 1.0)[k])

def wing_veins(lift=0.5):
    W, tips = wing_pts(lift)
    v = "".join("M %.1f %.1f L %.1f %.1f " % (W + t) for t in tips)
    s = blur(ids, LN(v, F2, 6), 2.5)
    return s + mirror(s, 128)

# ================================================================ warglaives
def glaive_body():
    """a warglaive with its grip at (0, 0): a long crescent blade sweeping up and out, a short spur below"""
    s = RC(-5, -14, 10, 30, K2, 3, 3) + LN("M -4 -8 L 4 -4 M -4 0 L 4 4 M -4 8 L 4 12", VIO2, 1.4, .8)
    blade = ("M -4 -14 C -10 -50 4 -96 34 -132 C 26 -100 22 -70 28 -44 C 20 -54 14 -46 16 -36 C 8 -36 4 -24 4 -14 Z")
    s += P(blade, STEEL, 3.6)
    s += P("M 2 -18 C 0 -50 12 -92 34 -132 C 22 -96 16 -64 20 -40 C 12 -40 8 -30 2 -18 Z", STEEL2, 0)
    s += LN("M -2 -20 C -6 -54 8 -96 30 -126", STEEL3, 1.6, .9)
    s += LN("M 6 -40 C 6 -64 14 -90 28 -114", F2, 2.2, .9)
    spur = "M -4 16 C -14 26 -16 38 -10 50 C -6 40 0 30 4 16 Z"
    s += P(spur, STEEL, 3)
    s += P(blade, "none", 3.6)
    s += gem_cut(0, -14, 4, 4, F2, F3, 2)
    return s

def glaive_fire_body(rnd):
    s = ""
    for i, t in enumerate((0.25, 0.45, 0.65, 0.85)):
        x = -6 + 40 * t ** 1.2
        y = -14 - 118 * t
        s += fel(x - 4, y + 6, 14 * (0.7 + rnd.random() * 0.6), 4.5, lean=-6 - rnd.random() * 4, ink=1.8)
    return s

LH = (LEFT_HAND[0], LEFT_HAND[1] - 4)
def at_left(s):
    # held up in the left paw, mirrored, leaning out to the left
    return '<g transform="translate(%d %d) rotate(-30) scale(-1 1)">%s</g>' % (LH[0], LH[1], s)

def glaive_main(): return RHAND(glaive_body())
def glaive_off(): return at_left(glaive_body())
def main_fire(rnd, k): return RHAND(glaive_fire_body(rnd))
def off_fire(rnd, k): return at_left(glaive_fire_body(rnd))

# ================================================================ aura: flames of azzinoth
def fire_ring(rnd, k):
    s = ""
    for i in range(11):
        a = math.pi * (0.04 + 0.92 * i / 10.0)
        x = 128 - 104 * math.cos(a)
        y = 214 + 10 * math.sin(a)
        h = (24 + 12 * abs(math.cos(a))) * (0.65 + rnd.random() * 0.55)
        s += fel(x, y, h, 7, lean=rnd.uniform(-5, 5), ink=2.4)
    return s

def floor_glow():
    return blur(ids, '<ellipse cx="128" cy="214" rx="104" ry="14" fill="%s"/>' % F2, 5, 0.8)

# ================================================================ data
EMB = {"kind": "particles", "sprite": "a_ember", "blend": "ADD", "color": [0.6, 1.0, 0.3], "color2": [0.1, 0.6, 0.05]}
SET = {
    "key": "bt", "name": "The Betrayer's Wings", "advRaid": "bt", 
    "raidBosses": ["High Warlord Naj'entus", 'Supremus', 'Shade of Akama', 'Teron Gorefiend', 'Gurtogg Bloodboil', 'Reliquary of Souls', 'Mother Shahraz', 'The Illidari Council', 'Illidan Stormrage'], "raidName": "Black Temple", "short": "BT",
    "lua": "BlackTemple", "file": "black_temple",
    "about": "The Betrayer's Wings: the Black Temple raid set, given whole on each cat's first clear of Black Temple in Adventure.",
    "preview_fur": "fur_silver",
    "pieces": [
        {"id": "set_bt_horns", "slot": "head", "kind": "head", "art": A("horns"), "name": "Horns of the Betrayer", "rarity": 5,
         "icon": "Ability_Rogue_ShadowDance", "boss": "Illidan Stormrage", "word": "horns",
         "svg": horns(), "layers": {"glow": horns_glow()},
         "anim": [{"kind": "pulse", "key": K(A("horns"), "glow"), "a": [0.2, 1.0], "speed": 1.3, "blend": "ADD"}]},
        {"id": "set_bt_shoulders", "slot": "shoulder", "kind": "shoulder", "art": A("shoulders"), "name": "Illidari Spiked Pauldrons", "rarity": 4,
         "icon": "INV_Shoulder_29", "boss": "The Illidari Council", "word": "shoulders",
         "svg": pauldron(), "layers": {"glow": pauldron_glow()},
         "anim": [{"kind": "pulse", "key": K(A("shoulders"), "glow"), "a": [0.25, 1.0], "speed": 1.9, "blend": "ADD"}]},
        {"id": "set_bt_wings", "slot": "back", "kind": "back", "art": A("wings"), "name": "Wings of the Betrayer", "rarity": 5,
         "icon": "Spell_Shadow_Metamorphosis", "boss": "Illidan Stormrage", "word": "wings", "cel": False,
         "svg": wings(0.5), "layers": dict(veins=wing_veins(), **frames(3, wing_frame, seed=2701, name="wb")),
         "anim": [
             {"kind": "swap", "key": K(A("wings"), "wb2")},
             {"kind": "flip", "keys": [K(A("wings"), "wb1"), K(A("wings"), "wb2"), K(A("wings"), "wb3"), K(A("wings"), "wb2")], "fps": 5},
             dict(EMB, n=5, box=cbox(8, 20, 248, 150), vx=[-10, 10], vy=[-50, -25], life=[1.0, 1.8], size=[8, 14], sway=6, at="behind"),
         ]},
        {"id": "set_bt_glaive", "slot": "main", "kind": "weapon", "art": A("glaive"), "name": "Warglaive of Azzinoth", "rarity": 5,
         "icon": "INV_Weapon_Glave_01", "boss": "Illidan Stormrage", "word": "warglaive",
         "svg": glaive_main(), "layers": frames(3, main_fire, seed=2711),
         "anim": [{"kind": "flip", "keys": [K(A("glaive"), "fl%d" % i) for i in (1, 2, 3)], "fps": 9}]},
        {"id": "set_bt_offglaive", "slot": "off", "kind": "held", "art": A("offglaive"), "name": "Warglaive of Azzinoth (off hand)", "rarity": 5,
         "icon": "INV_Weapon_Glave_01", "boss": "Illidan Stormrage", "word": "off-hand warglaive",
         "svg": glaive_off(), "layers": frames(3, off_fire, seed=2721),
         "anim": [{"kind": "flip", "keys": [K(A("offglaive"), "fl%d" % i) for i in (1, 2, 3)], "fps": 9}]},
        {"id": "set_bt_aura", "slot": "effect", "kind": "effect", "art": A("aura"), "name": "Flames of Azzinoth", "rarity": 5,
         "icon": "Spell_Fire_FelFire", "boss": "Teron Gorefiend", "word": "aura", "glow": (0.35, 1.0, 0.2), "glow_shape": "ground",
         "fx": {"layer": "back", "anim": "flicker"},
         "layers": dict(floor=floor_glow(), **frames(3, fire_ring, seed=2731, name="fr")),
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [0.3, 1.0, 0.2], "a": [0.3, 0.7], "speed": 1.5,
              "blend": "ADD", "flicker": True, "at": "behind"},
             {"kind": "pulse", "key": K(A("aura"), "floor"), "a": [0.5, 1.0], "speed": 1.2, "blend": "ADD", "at": "behind"},
             {"kind": "flip", "keys": [K(A("aura"), "fr%d" % i) for i in (1, 2, 3)], "fps": 9, "at": "front"},
             dict(EMB, n=7, box=cbox(24, 160, 232, 214), vx=[-12, 12], vy=[-90, -50], life=[1.0, 1.8], size=[10, 18], sway=8, at="front"),
             {"kind": "particles", "sprite": "t_felfire", "n": 3, "box": cbox(30, 196, 226, 214), "vx": [-6, 6], "vy": [-50, -30],
              "life": [0.8, 1.2], "size": [18, 26], "alpha": 0.9, "at": "behind"},
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
