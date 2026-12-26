"""Pit Lord's Shackles (2.0): the Magtheridon's Lair raid set, given whole to each cat on its first clear of
Magtheridon's Lair in Adventure (CosmeticSets.lua TCF:GrantRaidSet). Five pieces, cosmetic only:
  horns     Horns of the Pit Lord: Magtheridon's great ridged horns on a fel-iron circlet, a green fel gem and
            runes that burn brighter and dimmer
  shoulders Shackled Pauldrons: dark fel-iron with broken shackles, a chain end hanging from each, green rivets
  chains    Chains of Hellfire: heavy chains hanging down both sides from the shoulders, green fel fire licking
            up their links
  cube      Manticron Cube: the cat holds up one of the cubes that bound him, its runes glowing, fel lightning
            crackling over it
  aura      Manticron Circle (the showpiece): four Manticron cubes circle the cat, turning over as they fly and
            trailing fel sparks, in front of it on the near side and behind it on the far side, over a ring of
            green fel fire and rising embers
  python3 tools/sets/magtheridons_lair.py        -> Art/v/k_mag_*.tga, Art/mag_*.tga, Sets/MagtheridonsLair.lua
  python3 tools/set_preview.py tools/sets/magtheridons_lair.py <out>
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *
from raidsetlib import *

ids = Ids("mg")
IRON, IRON2, IRON3, IROND = "#3b3a46", "#56556a", "#7c7b92", "#24232c"
HORN, HORN2, HORND = "#5a2018", "#86352a", "#2e0e0a"
F1, F2, F3, F4 = FEL
GOLD = "#c79a3a"
def A(p): return "mag_" + p

def fel_flame(x, y, h, w, lean=0.0, ink=2.6): return flame(x, y, h, w, lean, ink, cols=FEL)

def rune(x, y, r, col, w=1.6):
    """a small demonic rune: a ring cut by a spike"""
    return (LN("M %.1f %.1f L %.1f %.1f L %.1f %.1f" % (x - r * 0.6, y + r * 0.7, x, y - r, x + r * 0.6, y + r * 0.7), col, w)
            + LN("M %.1f %.1f L %.1f %.1f" % (x - r * 0.7, y, x + r * 0.7, y), col, w))

# ================================================================ horns (body space)
HORN_L = ((80, 50), (92, 32), (0, 50), (44, 18), (20, -22))   # base_a, base_b, c1 (outer), c2 (inner), tip: out, then up
def big_horn(base_a, base_b, c1, c2, tip, ink=4.0):
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (base_a + c1 + tip + c2 + base_b)
    s = P(d, HORN, ink)
    # ridges across the horn, darkening to a black tip
    for k in range(1, 6):
        t = 0.12 + 0.14 * k
        a, b = qb(base_a, c1, tip, t), qb(tip, c2, base_b, 1 - t)
        s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (a + ((a[0] + b[0]) / 2 + 1, (a[1] + b[1]) / 2 + 3) + b), HORND, 2.2, .85)
    tipz = [qb(base_a, c1, tip, 0.8 + 0.2 * i / 5.0) for i in range(6)] + [qb(tip, c2, base_b, 0.2 * i / 5.0) for i in range(1, 6)]
    s += P(pts_d(tipz, True), "#1a0806", 0)
    g = [qb(base_a, c1, tip, t) for t in (0.1, 0.3, 0.5, 0.65)]
    s += LN(pts_d([(x + 3, y + 2) for x, y in g]), HORN2, 2.6, .9)
    return s + P(d, "none", ink)

def circlet():
    band = "M 64 50 Q 128 60 192 50 L 190 36 Q 128 46 66 36 Z"
    s = P(band, IRON, 4)
    s += LN("M 68 39 Q 128 49 188 39", IRON3, 1.6, .9)
    for x in (82, 104, 152, 174):
        y = 44 + 4 * (1 - ((x - 128) / 64.0) ** 2)
        s += rune(x, y, 4, F2, 1.6)
    # the fel gem in a spiked setting
    s += P("M 116 52 L 128 22 L 140 52 Z", IRON2, 3.2)
    s += gem_cut(128, 42, 7, 9, F2, F3, 2.6)
    return s

def horns():
    h = big_horn(*HORN_L)
    s = h + mirror(h, 128)
    s += circlet()
    return s

def horns_glow():
    s = blur(ids, CI(128, 42, 12, F2), 3) + gem_cut(128, 42, 7, 9, F3, F4, 0)
    for x in (82, 104, 152, 174):
        y = 44 + 4 * (1 - ((x - 128) / 64.0) ** 2)
        s += blur(ids, rune(x, y, 4, F3, 3), 1.2) + rune(x, y, 4, F4, 1.2)
    return s

# ================================================================ shoulders (body space)
def pauldron(glow=False):
    cx, cy = SH_C
    s = ""
    dome = "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 30, cy + 10, cx + 26, cy - 22, cx - 4, cy - 22,
                                                                   cx - 36, cy - 20, cx - 38, cy + 12, cx - 4, cy + 22, cx + 30, cy + 10)
    # a curved spike
    s += P("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx - 22, cy - 14, cx - 34, cy - 30, cx - 44, cy - 36, cx - 28, cy - 30, cx - 10, cy - 18), IRON2, 3)
    s += P(dome, IRON, 4.4)
    s += LN("M %d %d Q %d %d %d %d" % (cx - 26, cy - 10, cx - 10, cy - 18, cx + 10, cy - 15), IRON3, 3, .9)
    # the shackle round it and a broken chain end hanging down
    s += LN("M %d %d Q %d %d %d %d" % (cx - 38, cy + 8, cx - 4, cy + 20, cx + 30, cy + 6), INK, 10) + LN("M %d %d Q %d %d %d %d" % (cx - 38, cy + 8, cx - 4, cy + 20, cx + 30, cy + 6), IRON2, 7)
    s += chain(ids, (cx - 22, cy + 16), (cx - 30, cy + 44), 4, IRON2, IRON3, 4.2, 2)
    for x, y in ((cx - 24, cy + 12), (cx - 4, cy + 16), (cx + 16, cy + 12)): s += CI(x, y, 2.8, F2, 2)
    return BOTH(s)

def pauldron_glow():
    cx, cy = SH_C
    s = ""
    for x, y in ((cx - 24, cy + 12), (cx - 4, cy + 16), (cx + 16, cy + 12)): s += blur(ids, CI(x, y, 6, F2), 1.8) + CI(x, y, 1.8, F4, 0)
    return BOTH(s)

# ================================================================ cape: chains of hellfire (behind, both sides)
CHAIN_A, CHAIN_B = (78, 112), (40, 206)
def chains(fire=False):
    side = chain(ids, CHAIN_A, CHAIN_B, 9, IRON2, IRON3, 6, 2.4)
    side += chain(ids, (88, 118), (60, 210), 8, IRON, IRON2, 5, 2.2)
    # a fel-iron weight at the end
    side += P("M %d %d L %d %d L %d %d L %d %d Z" % (CHAIN_B[0] - 8, CHAIN_B[1], CHAIN_B[0] + 8, CHAIN_B[1], CHAIN_B[0] + 6, CHAIN_B[1] + 12, CHAIN_B[0] - 6, CHAIN_B[1] + 12), IRON, 3)
    side += rune(CHAIN_B[0], CHAIN_B[1] + 6, 3, F2, 1.4)
    return side + mirror(side, 128)

def chain_fire(rnd, k):
    side = ""
    for i in range(5):
        t = (i + 0.5) / 5.0
        x = CHAIN_A[0] + (CHAIN_B[0] - CHAIN_A[0]) * t
        y = CHAIN_A[1] + (CHAIN_B[1] - CHAIN_A[1]) * t
        side += fel_flame(x - 2, y + 4, (12 + 6 * t) * (0.75 + rnd.random() * 0.5), 4.5, lean=-4 - rnd.random() * 5, ink=2)
    return side + mirror(side, 128)

# ================================================================ manticron cube (right paw)
def cube(size, turn, glow=False, pal=None):
    """a Manticron cube seen from above and in front, turned by turn (0..1 of a quarter turn), drawn round (0, 0)
    (pal: its three iron shades, darkest first; the flying cubes use lighter, fel-lit ones)"""
    i1, i2, i3 = pal or (IRON, IRON2, IRON3)
    a = math.radians(turn * 90)
    r = size * 0.72
    top = []
    for k in range(4):
        th = a + k * math.pi / 2 + math.pi / 4
        top.append((r * math.cos(th), -size * 0.55 + r * 0.42 * math.sin(th)))
    bot = [(x, y + size) for x, y in top]
    s = ""
    # the two front faces (the lowest top corners)
    order = sorted(range(4), key=lambda k: -top[k][1])
    front = order[0]
    for nb in ((front + 1) % 4, (front + 3) % 4):
        face = [top[front], top[nb], bot[nb], bot[front]]
        light = top[nb][0] < top[front][0]
        s += P(pts_d(face, True), i2 if light else i1, 2.6)
        cxf = sum(p[0] for p in face) / 4; cyf = sum(p[1] for p in face) / 4
        s += rune(cxf, cyf, size * 0.18, F2, max(1.0, size * 0.05))
    s += P(pts_d(top, True), i3, 2.6)
    s += CI(sum(p[0] for p in top) / 4, sum(p[1] for p in top) / 4, size * 0.12, F3, 1.4)
    return s

CUBE_Y = -36
def held_cube():
    s = blur(ids, CI(0, CUBE_Y, 26, F2), 6, 0.6)
    s += RC(-6, -8, 12, 18, IROND, 3, 3)
    s += at(cube(30, 0.25), 0, CUBE_Y + 4)
    return RHAND(s)

def cube_glow():
    return RHAND(blur(ids, CI(0, CUBE_Y, 22, F2), 5) + CI(0, CUBE_Y - 12, 5, F4, 0))

def lightning(rnd, k):
    s = ""
    for i in range(2):
        pts = [(rnd.uniform(-18, 18), CUBE_Y - 30)]
        for j in range(4):
            pts.append((pts[-1][0] + rnd.uniform(-9, 9), pts[-1][1] + 8))
        d = pts_d(pts)
        s += blur(ids, LN(d, F2, 4), 1.2) + LN(d, F4, 1.4)
    return RHAND(s)

# ================================================================ aura: the manticron circle
FC, FS = (128, 112), 3.0
def flier(k):
    """an orbiting cube, turned to pose k of three, with its fel glow"""
    s = blur(ids, CI(0, 0, 19, F2), 3.0, 0.95) + cube(21, k / 3.0, pal=("#5e6b52", "#7f8f6c", "#a8bc8a"))
    return at(s, FC[0], FC[1], FS)

def fire_ring(rnd, k):
    s = ""
    for i in range(11):
        a = math.pi * (0.05 + 0.9 * i / 10.0)
        x = 128 - 100 * math.cos(a)
        y = 212 + 10 * math.sin(a) - (6 if i in (0, 10) else 0)
        h = (18 + 8 * math.sin(a)) * (0.7 + rnd.random() * 0.55)
        s += fel_flame(x, y, h, 6, lean=rnd.uniform(-4, 4), ink=2.2)
    return s

# (review) four bigger, fel-lit cubes circle low round the cat (in front of its feet, behind its body)
CUBE_ORBIT = dict(center=[256, 372], radius=[190, 36], period=10.0, dip=4, depth=[0.6, 1.0], dim=0.5)

# ================================================================ data
EMB = {"kind": "particles", "sprite": "a_ember", "blend": "ADD", "color": [0.6, 1.0, 0.3], "color2": [0.15, 0.6, 0.05]}
SET = {
    "key": "mag", "name": "Pit Lord's Shackles", "advRaid": "mag", 
    "raidBosses": ['Magtheridon'], "raidName": "Magtheridon's Lair", "short": "Mag",
    "lua": "MagtheridonsLair", "file": "magtheridons_lair",
    "about": "Pit Lord's Shackles: the Magtheridon's Lair raid set, given whole on each cat's first clear of Magtheridon's Lair in Adventure.",
    "preview_fur": "fur_snow",
    "pieces": [
        {"id": "set_mag_horns", "slot": "head", "kind": "head", "art": A("horns"), "name": "Horns of the Pit Lord", "rarity": 5,
         "icon": "Spell_Shadow_Metamorphosis", "boss": "Magtheridon", "word": "horns",
         "svg": horns(), "layers": {"glow": horns_glow()},
         "anim": [{"kind": "pulse", "key": K(A("horns"), "glow"), "a": [0.2, 1.0], "speed": 1.5, "blend": "ADD"}]},
        {"id": "set_mag_shoulders", "slot": "shoulder", "kind": "shoulder", "art": A("shoulders"), "name": "Shackled Pauldrons", "rarity": 4,
         "icon": "INV_Shoulder_23", "boss": "Magtheridon", "word": "shoulders",
         "svg": pauldron(), "layers": {"glow": pauldron_glow()},
         "anim": [{"kind": "pulse", "key": K(A("shoulders"), "glow"), "a": [0.25, 1.0], "speed": 2.1, "blend": "ADD"}]},
        {"id": "set_mag_chains", "slot": "back", "kind": "back", "art": A("chains"), "name": "Chains of Hellfire", "rarity": 4,
         "icon": "Spell_Fire_FelFire", "boss": "Magtheridon", "word": "chains",
         "svg": chains(), "layers": frames(3, chain_fire, seed=2301),
         "anim": [{"kind": "flip", "keys": [K(A("chains"), "fl%d" % i) for i in (1, 2, 3)], "fps": 8}]},
        {"id": "set_mag_cube", "slot": "main", "kind": "weapon", "art": A("cube"), "name": "Manticron Cube", "rarity": 5,
         "icon": "INV_Misc_Orb_05", "boss": "Magtheridon", "word": "cube",
         "svg": held_cube(), "layers": dict(glow=cube_glow(), **frames(3, lightning, seed=2311, name="lt")),
         "anim": [
             {"kind": "pulse", "key": K(A("cube"), "glow"), "a": [0.1, 0.55], "speed": 2.3, "blend": "ADD"},
             {"kind": "flip", "keys": [K(A("cube"), "lt%d" % i) for i in (1, 2, 3)], "fps": 9, "blend": "ADD"},
         ]},
        {"id": "set_mag_aura", "slot": "effect", "kind": "effect", "art": A("aura"), "name": "Manticron Circle", "rarity": 5,
         "icon": "Spell_Shadow_SealOfKings", "boss": "Magtheridon", "word": "aura", "glow": (0.35, 1.0, 0.2), "glow_shape": "ground",
         "fx": {"layer": "back", "anim": "flicker"},
         "layers": dict(**{"cb%d" % (i + 1): flier(i) for i in range(3)}, **frames(3, fire_ring, seed=2321, name="fr")),
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [0.3, 1.0, 0.2], "a": [0.25, 0.6], "speed": 1.4,
              "blend": "ADD", "flicker": True, "at": "behind"},
             {"kind": "flip", "keys": [K(A("aura"), "fr%d" % i) for i in (1, 2, 3)], "fps": 8, "at": "behind"},
             dict({"kind": "orbit", "keys": [K(A("aura"), "cb1"), K(A("aura"), "cb2"), K(A("aura"), "cb3")], "fps": 6, "n": 4,
                   "anchor": [256, 256], "scale": 0.62, "smallScale": 1.2, "bob": 5, "front": "front", "back": "behind",
                   "trail": {"sprite": "a_ember", "n": 3, "size": 18, "gap": 0.1, "lead": 1.6, "scatter": 4, "color": [0.45, 1.0, 0.25], "alpha": 1}},
                  **CUBE_ORBIT),
             dict(EMB, n=6, box=cbox(36, 180, 220, 214), vx=[-10, 10], vy=[-80, -45], life=[1.0, 1.8], size=[10, 16], sway=8, at="front"),
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
