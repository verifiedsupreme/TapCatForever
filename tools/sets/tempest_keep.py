"""Sun King's Phoenix (2.0): the Tempest Keep (The Eye) raid set, given whole to each cat on its first clear of Tempest
Keep in Adventure (CosmeticSets.lua TCF:GrantRaidSet). Five pieces, cosmetic only:
  crown     Crown of the Sun King: a sun-gold circlet of rays with a crimson gem, and Kael'thas' three green
            verdant spheres circling the cat's head (in front, then behind the crown)
  shoulders Mantle of the Sunstrider: crimson and gold pauldrons with phoenix feather plumes that glow
  wings     Wings of Al'ar: two wings of phoenix fire rising from the cat's back, beating
  blade     Blade of the Sun King: a gold sword with a phoenix-head guard and a burning crimson edge
  aura      Al'ar's Flight (the showpiece): Al'ar, the phoenix, circles the cat trailing embers and now and then
            bursting into flame, over a halo of sun-gold light and rising sparks
  python3 tools/sets/tempest_keep.py             -> Art/v/k_tk_*.tga, Art/tk_*.tga, Sets/TempestKeep.lua
  python3 tools/set_preview.py tools/sets/tempest_keep.py <out>
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *
from raidsetlib import *

ids = Ids("tk")
GOLD, GOLD2, GOLD3, GOLDD = "#e8a62a", "#ffd24a", "#fff0a8", "#9a6414"
CRIM, CRIM2, CRIMD = "#b0182a", "#e2384a", "#5e0a14"
GRN, GRN2, GRN3 = "#2aa83a", "#6af06a", "#d4ffc8"
F1, F2, F3, F4 = SUN
def A(p): return "tk_" + p

def feather(x, y, L, w, ang, cols=(CRIM, GOLD2), ink=2.4):
    """a long feather from (x, y) pointing at angle ang (degrees, 0 = up)"""
    d = "M 0 0 Q %.1f %.1f 0 %.1f Q %.1f %.1f 0 0 Z" % (-w, -L * 0.5, -L, w, -L * 0.5)
    s = P(d, cols[0], ink) + LN("M 0 -2 L 0 %.1f" % (-L * 0.85), cols[1], 1.4, .9)
    s += P("M 0 %.1f Q %.1f %.1f 0 %.1f Q %.1f %.1f 0 %.1f Z" % (-L * 0.62, -w * 0.7, -L * 0.8, -L, w * 0.7, -L * 0.8, -L * 0.62), cols[1], 0)
    return '<g transform="translate(%.1f %.1f) rotate(%.1f)">%s</g>' % (x, y, ang, s)

# ================================================================ crown (body space)
def crown():
    s = ""
    # rays: long and short in turn, fanning up from the band
    for i in range(9):
        a = -64 + i * 16
        L = 34 if i % 2 == 0 else 22
        if i == 4: L = 44
        x0, y0 = 128 + 52 * math.sin(math.radians(a)), 42 - 6 * math.cos(math.radians(a))
        tip = (128 + (52 + L) * math.sin(math.radians(a)), 42 - (L + 6) * math.cos(math.radians(a)) - 4)
        bx, by = 8 * math.cos(math.radians(a)), 8 * math.sin(math.radians(a))
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x0 - bx, y0 - by, tip[0], tip[1], x0 + bx, y0 + by), GOLD2 if i % 2 == 0 else GOLD, 2.6)
    band = "M 70 52 Q 128 62 186 52 L 184 38 Q 128 48 72 38 Z"
    s += P(band, GOLD, 4)
    s += LN("M 74 41 Q 128 51 182 41", GOLD3, 1.6, .9)
    for x in (92, 164): s += gem_cut(x, 47, 3.4, 3.4, GRN, GRN2, 2)
    # the phoenix-wing setting and its crimson gem
    for sx in (-1, 1):
        s += P("M 128 48 Q %.1f %.1f %.1f %.1f Q %.1f %.1f 128 56 Z" % (128 + sx * 12, 30, 128 + sx * 24, 34, 128 + sx * 16, 50), GOLD2, 2.4)
    s += gem_cut(128, 44, 7, 9, CRIM, CRIM2, 2.8)
    return s

def crown_glow():
    return blur(ids, CI(128, 44, 14, F2), 3.5) + gem_cut(128, 44, 6, 8, CRIM2, "#ffb0b0", 0)

def sphere(k):
    """one of Kael'thas' verdant spheres, glowing green, its swirl turned by k"""
    s = blur(ids, CI(0, 0, 9, GRN2), 2.2, 0.8)
    s += CI(0, 0, 6.2, GRN, 1.6)
    a = k * 120
    s += '<g transform="rotate(%d)">%s</g>' % (a, LN("M -4 1 Q -1 -4 3 -2 Q 5 1 2 3", GRN3, 1.3))
    s += '<circle cx="-2" cy="-2.4" r="1.4" fill="#ffffff" opacity=".9"/>'
    return at(s, 128, 112, 3.0)

# ================================================================ shoulders (body space)
def mantle():
    cx, cy = SH_C
    s = ""
    for i, (a, L) in enumerate(((-58, 34), (-36, 40), (-14, 34))):
        s += feather(cx - 6 + i * 8, cy - 10, L, 6.5, a)
    dome = "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 30, cy + 10, cx + 26, cy - 22, cx - 4, cy - 22,
                                                                   cx - 36, cy - 20, cx - 38, cy + 12, cx - 4, cy + 22, cx + 30, cy + 10)
    s += P(dome, CRIM, 4.4)
    s += LN("M %d %d Q %d %d %d %d" % (cx - 26, cy - 10, cx - 10, cy - 18, cx + 10, cy - 15), CRIM2, 3, .9)
    s += LN("M %d %d Q %d %d %d %d" % (cx - 38, cy + 10, cx - 4, cy + 22, cx + 30, cy + 8), INK, 8) + LN("M %d %d Q %d %d %d %d" % (cx - 38, cy + 10, cx - 4, cy + 22, cx + 30, cy + 8), GOLD, 5)
    s += gem_cut(cx - 4, cy + 2, 5, 5, GRN, GRN2, 2.2)
    return BOTH(s)

def mantle_glow():
    cx, cy = SH_C
    s = ""
    for i, (a, L) in enumerate(((-58, 34), (-36, 40), (-14, 34))):
        s += feather(cx - 6 + i * 8, cy - 10, L, 6.5, a, cols=(F2, F3), ink=0)
    return BOTH(blur(ids, s, 2.4) + blur(ids, CI(cx - 4, cy + 2, 8, GRN2), 2))

# ================================================================ wings of al'ar (back)
ROOT = (92, 112)
def wing(lift, rnd=None):
    """the left wing of fire feathers, lift 0 (down) .. 1 (up)"""
    s = ""
    base = -128 + 44 * lift          # the angle the wing reaches out at (a V rising from the back)
    n = 7
    pts = []
    for i in range(n):
        a = base + (i - 3) * (12 - 4 * lift) - 20
        L = 100 - abs(i - 2) * 9 + (rnd.uniform(-4, 4) if rnd else 0)
        pts.append((a, L))
    for i, (a, L) in enumerate(reversed(pts)):
        ang = a + 90
        s += feather(ROOT[0], ROOT[1], L, 11, ang, cols=(F1, F2), ink=2.6)
    for i, (a, L) in enumerate(reversed(pts)):
        ang = a + 90
        s += feather(ROOT[0], ROOT[1], L * 0.62, 6.5, ang, cols=(F2, F3), ink=0)
    s += CI(ROOT[0], ROOT[1], 7, GOLD, 2.6)
    return s

def wings(lift, rnd=None):
    w = wing(lift, rnd)
    return blur(ids, w, 4, 0.55) + w + mirror(blur(ids, w, 4, 0.55) + w, 128)

def wing_frame(rnd, k):
    return wings((0.15, 0.55, 0.95)[k], rnd)

# ================================================================ blade (right paw)
BL = 140
def blade():
    s = RC(-5, -6, 10, 34, CRIMD, 3, 3) + CI(0, 30, 6, GOLD, 3)
    # the phoenix-head guard: two gold wings
    for sx in (-1, 1):
        s += P("M 0 -6 Q %.1f %.1f %.1f %.1f Q %.1f %.1f 0 -16 Z" % (sx * 14, -2, sx * 26, -18, sx * 12, -14), GOLD2, 2.8)
    blade_d = "M -9 -16 L -8 %d L 0 %d L 8 %d L 9 -16 Z" % (-BL, -BL - 22, -BL)
    s += P(blade_d, "#f4e6c8", 3.6)
    s += P("M 0 -18 L 0 %d L 8 %d L 9 -16 Z" % (-BL - 20, -BL), "#d8c39a", 0)
    s += LN("M -6 -20 L -5 %d" % (-BL + 4), CRIM2, 2.4, .9)
    s += P(blade_d, "none", 3.6)
    s += gem_cut(0, -10, 4, 4, CRIM, CRIM2, 2)
    return RHAND(s)

def blade_fire(rnd, k):
    s = ""
    for i in range(5):
        y = -26 - i * 26
        s += flame(-9, y, 14 * (0.7 + rnd.random() * 0.6), 4.2, lean=-6 - rnd.random() * 4, ink=1.8, cols=SUN)
    s += flame(0, -BL - 16, 22 * (0.8 + rnd.random() * 0.4), 6, lean=rnd.uniform(-4, 4), ink=2, cols=SUN)
    return RHAND(s)

# ================================================================ aura: al'ar's flight
PW = {0: (-70, 34), 1: (-150, 30), 2: (140, 26)}   # the wing's reach angle and length for each beat
def phoenix(beat):
    """Al'ar flying right: gold body, crest, long burning tail; wings up / level / down"""
    s = ""
    # the long tail of flame feathers trailing left
    for a, L, c in ((-102, 30, (F1, F2)), (-90, 34, (F2, F3)), (-78, 28, (F1, F2))):
        s += feather(-6, 2, L, 4.5, a, cols=c, ink=1.4)
    # the far wing
    a, L = PW[beat]
    for j in range(3):
        s += feather(2, -2, L * (1 - j * 0.15), 4.5, a + 90 + (j - 1) * 14 + 6, cols=(F1, F2), ink=1.2)
    body = "M -8 2 C -8 -5 0 -8 7 -7 C 12 -6 15 -2 13 3 C 10 8 -2 9 -8 2 Z"
    s += blur(ids, P(body, F1, 0) + CI(14, -9, 7, F1), 3.0, 0.9)
    s += P(body, F2, 1.6)
    s += P("M -4 5 C 2 8 9 7 12 3 C 8 4 2 5 -4 5 Z", F3, 0)
    # head, crest and beak
    s += CI(14, -9, 5.4, F2, 1.6) + CI(13, -10.5, 2.6, F3, 0)
    for k, (dx, dy) in enumerate(((-3, -10), (0, -12), (3, -11))):
        s += feather(12 + k * 1.5, -12, 7, 1.8, -40 + k * 14, cols=(F1, F2), ink=0.9)
    s += P("M 18.5 -10 L 25 -8 L 18.5 -6.5 Z", "#ff8a1a", 1.1)
    s += CI(15.5, -10, 1.3, INK, 0) + '<circle cx="15.1" cy="-10.5" r=".45" fill="#fff"/>'
    # the near wing
    for j in range(4):
        s += feather(1, -3, L * 1.1 * (1 - j * 0.12), 6, a + 90 + (j - 1.5) * 15, cols=(F1 if j % 2 else F2, F3), ink=1.4)
    return at(s, 128, 112, 3.0)

def burst():
    s = blur(ids, CI(0, 0, 18, F2), 4, 0.8)
    for i in range(8):
        s += feather(0, 0, 20, 4, i * 45, cols=(F1, F3), ink=1.2)
    s += CI(0, 0, 6, F4, 0)
    return at(s, 128, 112, 3.0)

# (review) Al'ar flies low round the cat, in front of its feet and behind its body, never across its face or belly
PHX_ORBIT = dict(center=[256, 380], radius=[164, 34], period=7.0, dip=6, depth=[0.6, 1.0], dim=0.55)
SPHERE_ORBIT = dict(center=[256, 70], radius=[150, 22], period=4.5, depth=[0.65, 1.0], dim=0.6)

# ================================================================ data
EMB = {"kind": "particles", "sprite": "a_ember", "blend": "ADD", "color": [1.0, 0.8, 0.35], "color2": [1.0, 0.3, 0.08]}
SET = {
    "key": "tk", "name": "Sun King's Phoenix", "advRaid": "tk", 
    "raidBosses": ["Al'ar", 'Void Reaver', 'High Astromancer Solarian', "Kael'thas Sunstrider"], "raidName": "Tempest Keep", "short": "Eye",
    "lua": "TempestKeep", "file": "tempest_keep",
    "about": "Sun King's Phoenix: the Tempest Keep (The Eye) raid set, given whole on each cat's first clear of Tempest Keep in Adventure.",
    "preview_fur": "fur_midnight",
    "pieces": [
        {"id": "set_tk_crown", "slot": "head", "kind": "head", "art": A("crown"), "name": "Crown of the Sun King", "rarity": 5, "cel": False,
         "icon": "INV_Crown_02", "boss": "Kael'thas Sunstrider", "word": "crown",
         "svg": crown(), "layers": dict(glow=crown_glow(), **{"vs%d" % (i + 1): sphere(i) for i in range(3)}),
         "anim": [
             {"kind": "pulse", "key": K(A("crown"), "glow"), "a": [0.25, 1.0], "speed": 1.4, "blend": "ADD"},
             dict({"kind": "orbit", "keys": [K(A("crown"), "vs%d" % i) for i in (1, 2, 3)], "fps": 6, "n": 3, "anchor": [256, 256],
                   "scale": 0.5, "smallScale": 1.3, "bob": 3, "front": "front", "back": "hat_back",
                   "trail": {"sprite": "a_ember", "n": 3, "size": 14, "gap": 0.14, "lead": 1.0, "scatter": 2, "color": [0.45, 1.0, 0.35], "alpha": 0.9}},
                  **SPHERE_ORBIT),
         ]},
        {"id": "set_tk_shoulders", "slot": "shoulder", "kind": "shoulder", "art": A("shoulders"), "name": "Mantle of the Sunstrider", "rarity": 4,
         "icon": "INV_Shoulder_22", "boss": "High Astromancer Solarian", "word": "shoulders",
         "svg": mantle(), "layers": {"glow": mantle_glow()},
         "anim": [{"kind": "pulse", "key": K(A("shoulders"), "glow"), "a": [0.15, 0.85], "speed": 1.6, "blend": "ADD"}]},
        {"id": "set_tk_wings", "slot": "back", "kind": "back", "art": A("wings"), "name": "Wings of Al'ar", "rarity": 5,
         "icon": "Spell_Fire_Burnout", "boss": "Al'ar", "word": "wings",
         "svg": wings(0.55), "layers": frames(3, wing_frame, seed=2501, name="wb"),
         "anim": [
             {"kind": "swap", "key": K(A("wings"), "wb2")},
             {"kind": "flip", "keys": [K(A("wings"), "wb1"), K(A("wings"), "wb2"), K(A("wings"), "wb3"), K(A("wings"), "wb2")], "fps": 5},
             dict(EMB, n=5, box=cbox(10, 40, 246, 150), vx=[-10, 10], vy=[-60, -30], life=[0.9, 1.5], size=[8, 14], sway=6, at="behind"),
         ]},
        {"id": "set_tk_blade", "slot": "main", "kind": "weapon", "art": A("blade"), "name": "Blade of the Sun King", "rarity": 5,
         "icon": "INV_Sword_62", "boss": "Void Reaver", "word": "sword",
         "svg": blade(), "layers": frames(3, blade_fire, seed=2511),
         "anim": [{"kind": "flip", "keys": [K(A("blade"), "fl%d" % i) for i in (1, 2, 3)], "fps": 9}]},
        {"id": "set_tk_aura", "slot": "effect", "kind": "effect", "art": A("aura"), "name": "Al'ar's Flight", "rarity": 5,
         "icon": "Ability_Mount_Drake_Red", "boss": "Al'ar", "word": "aura", "glow": (1.0, 0.7, 0.2),
         "fx": {"layer": "back", "anim": "pulse"},
         "layers": dict(burst=burst(), **{"px%d" % (i + 1): phoenix(i) for i in range(3)}),
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [1.0, 0.72, 0.2], "a": [0.4, 0.8], "speed": 1.2,
              "blend": "ADD", "at": "behind"},
             dict({"kind": "orbit", "keys": [K(A("aura"), "px1"), K(A("aura"), "px2"), K(A("aura"), "px3"), K(A("aura"), "px2")], "fps": 8, "n": 1,
                   "anchor": [256, 256], "scale": 0.62, "smallScale": 1.0, "bob": 8, "front": "front", "back": "behind",
                   "puff": K(A("aura"), "burst"), "puffGap": [2.5, 5.0],
                   "trail": {"sprite": "a_ember", "n": 7, "size": 26, "gap": 0.07, "lead": 2.5, "scatter": 6, "color": [1.0, 0.65, 0.2], "alpha": 1}},
                  **PHX_ORBIT),
             dict(EMB, n=6, box=cbox(30, 120, 226, 214), vx=[-10, 10], vy=[-90, -50], life=[1.0, 1.8], size=[10, 18], sway=8, at="front"),
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
