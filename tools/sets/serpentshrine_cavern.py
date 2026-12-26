"""Vashj's Tide (2.0): the Serpentshrine Cavern raid set, given whole to each cat on its first clear of Serpentshrine
Cavern in Adventure (CosmeticSets.lua TCF:GrantRaidSet). Five pieces, cosmetic only:
  crown     Crown of the Naga Queen: a teal scale band with coral spikes and a great pearl, two little sea serpents
            rising from its sides; the pearl glows and the coral sparkles
  shoulders Coilfang Scale Spaulders: teal fish-scale pauldrons, each with a nautilus shell and a sprig of coral
  coils     Coils of the Serpent Queen: Lady Vashj's naga tail curling up both sides behind the cat, swaying
  trident   Trident of the Tidal Queen: a coral and gold trident with a twist of sea water spinning round its prongs
  aura      The Lurker Below (the showpiece): a little Lurker swims round the cat, tail swishing, now and then
            blowing a spout of water; rings of water ripple out round the cat's feet and bubbles rise
  python3 tools/sets/serpentshrine_cavern.py     -> Art/v/k_ssc_*.tga, Art/ssc_*.tga, Sets/SerpentshrineCavern.lua
  python3 tools/set_preview.py tools/sets/serpentshrine_cavern.py <out>
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *
from raidsetlib import *

ids = Ids("sc")
TEAL, TEAL2, TEAL3, TEALD = "#178a8a", "#2fc0b4", "#8af0e0", "#0c4e56"
SEA, SEA2, SEA3 = "#1d6fd0", "#4aa8ff", "#c6ecff"
CORAL, CORAL2 = "#ff6a7a", "#ffb0a6"
PEARL, PEARL2 = "#f6f0ff", "#c8b8ea"
GOLD, GOLD2 = "#d9a23a", "#ffd977"
LURK, LURK2, LURKB = "#4a5a8a", "#6a80b8", "#d8e2f2"
def A(p): return "ssc_" + p

def scales(cx, cy, w, h, r, col, line):
    """rows of overlapping fish scales filling a box"""
    s = ""
    rows = int(h / (r * 0.9)) + 1
    for j in range(rows):
        y = cy - h / 2 + j * r * 0.9
        off = (j % 2) * r
        x = cx - w / 2 - r + off
        while x < cx + w / 2 + r:
            s += '<path d="M %.1f %.1f A %.1f %.1f 0 0 0 %.1f %.1f" fill="none" stroke="%s" stroke-width="1.3" opacity=".8"/>' % (x - r, y, r, r, x + r, y, line)
            x += 2 * r
    return s

def coral_sprig(x, y, h, lean=0, col=CORAL):
    s = ""
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x, y, x + lean * 0.5, y - h * 0.5, x + lean, y - h)
    s += LN(d, INK, 7.5) + LN(d, col, 4.5)
    for t, sx in ((0.45, -1), (0.7, 1)):
        bx, by = x + lean * t * 0.8, y - h * t
        e = "M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (bx, by, bx + sx * 6, by - 2, bx + sx * 8, by - 9)
        s += LN(e, INK, 6.5) + LN(e, col, 3.5)
    s += CI(x + lean, y - h, 2.4, CORAL2, 0)
    return s

# ================================================================ crown (body space)
def serpent(x, y, sx, glow=False):
    """a little sea serpent rising from the band's side, curling up and out, its head facing out"""
    d = "M %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f" % (x, y, x + sx * 2, y - 22, x + sx * 22, y - 18, x + sx * 18, y - 36)
    s = LN(d, INK, 12) + LN(d, TEAL, 8.5) + LN(d, TEAL3, 2.2, .7)
    hx, hy = x + sx * 18, y - 36
    head = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (hx - sx * 6, hy + 3, hx + sx * 4, hy - 9, hx + sx * 14, hy - 2, hx + sx * 4, hy + 5, hx - sx * 6, hy + 3)
    # a little fin crest
    s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (hx - sx * 4, hy - 3, hx - sx * 6, hy - 13, hx + sx * 4, hy - 5), CORAL, 2)
    s += P(head, TEAL2, 2.6)
    s += CI(hx + sx * 4, hy - 2, 1.8, "#ffef7a", 1.2)
    s += LN("M %.1f %.1f L %.1f %.1f" % (hx + sx * 13, hy - 1, hx + sx * 18, hy + 1), CORAL, 1.4)
    return s

def crown():
    s = ""
    for x, h, lean in ((92, 22, -6), (108, 30, -2), (148, 30, 2), (164, 22, 6)):
        s += coral_sprig(x, 40, h, lean, CORAL if x % 2 == 0 else "#ff8a6a")
    s += serpent(72, 44, -1) + serpent(184, 44, 1)
    band = "M 66 54 Q 128 64 190 54 L 188 38 Q 128 48 68 38 Z"
    s += P(band, TEAL, 4.2)
    s += clip(ids, band, scales(128, 47, 124, 22, 5, TEAL3, TEAL3))
    s += P(band, "none", 4.2)
    # the great pearl in a gold shell setting
    s += P("M 112 52 Q 128 18 144 52 Q 128 58 112 52 Z", GOLD, 3)
    for k in range(-2, 3): s += LN("M 128 50 L %.1f %.1f" % (128 + k * 5.5, 30 + abs(k) * 4), "#a87420", 1.3, .8)
    s += CI(128, 40, 8, PEARL, 2.8) + '<circle cx="125" cy="37" r="2.6" fill="#ffffff"/>'
    return s

def crown_glow():
    return blur(ids, CI(128, 40, 15, SEA3), 4) + CI(128, 40, 6, "#ffffff", 0)

# ================================================================ shoulders (body space)
def spaulder():
    cx, cy = SH_C
    dome = "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 30, cy + 10, cx + 26, cy - 22, cx - 4, cy - 22,
                                                                   cx - 36, cy - 20, cx - 38, cy + 12, cx - 4, cy + 22, cx + 30, cy + 10)
    s = coral_sprig(cx + 12, cy - 12, 22, 6)
    s += P(dome, TEAL, 4.4)
    s += clip(ids, dome, scales(cx - 4, cy, 70, 44, 6, TEAL3, TEAL3))
    s += P(dome, "none", 4.4)
    # a nautilus shell
    sx, sy = cx - 14, cy - 2
    s += CI(sx, sy, 13, "#f2d6b0", 3)
    sp = "M %.1f %.1f" % (sx, sy)
    for i in range(1, 22):
        a = i * 0.55; r = 1.0 + i * 0.52
        sp += " L %.1f %.1f" % (sx + r * math.cos(a), sy + r * math.sin(a))
    s += LN(sp, "#b07a4a", 2.0)
    for a in range(0, 360, 45):
        s += LN("M %.1f %.1f L %.1f %.1f" % (sx + 6 * math.cos(math.radians(a)), sy + 6 * math.sin(math.radians(a)),
                                          sx + 12 * math.cos(math.radians(a)), sy + 12 * math.sin(math.radians(a))), "#d0a070", 1.2, .7)
    s += LN("M %d %d Q %d %d %d %d" % (cx - 38, cy + 10, cx - 4, cy + 22, cx + 30, cy + 8), INK, 7) + LN("M %d %d Q %d %d %d %d" % (cx - 38, cy + 10, cx - 4, cy + 22, cx + 30, cy + 8), GOLD, 4)
    return BOTH(s)

def spaulder_glow():
    cx, cy = SH_C
    return BOTH(blur(ids, CI(cx - 14, cy - 2, 16, SEA3), 4, 0.8))

# ================================================================ cape: naga coils (behind, both sides)
def coil_path(sway):
    """the left tail: up from the floor beside the cat, curling out and round to a fin tip"""
    return "M 70 210 C 30 214 20 180 30 160 C 40 140 62 146 58 128 C %.1f %.1f %.1f %.1f %.1f %.1f" % (54 + sway, 112, 36 + sway * 1.5, 104, 30 + sway * 2, 90)

def coils_side(sway):
    d = coil_path(sway)
    s = LN(d, INK, 22) + LN(d, TEAL, 17) + LN(d, TEAL2, 7, .8) + LN(d, TEAL3, 2, .7)
    # belly bands along the tail
    s += '<path d="%s" fill="none" stroke="%s" stroke-width="15" stroke-dasharray="2 9" opacity=".7"/>' % (d, TEALD)
    # the tail fin
    tx, ty = 30 + sway * 2, 90
    s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
        tx + 4, ty + 6, tx - 16, ty - 4, tx - 12, ty - 22, tx - 2, ty - 10, tx + 6, ty - 22, tx + 14, ty - 6, tx + 4, ty + 6), CORAL, 3)
    s += LN("M %.1f %.1f L %.1f %.1f M %.1f %.1f L %.1f %.1f" % (tx + 2, ty + 2, tx - 9, ty - 14, tx + 3, ty + 2, tx + 5, ty - 16), "#c2404a", 1.4, .8)
    return s

def coils(sway=0):
    s = coils_side(sway)
    return s + mirror(s, 128)

def coil_frame(rnd, k):
    return coils((-4, 0, 4)[k])

# ================================================================ trident (right paw)
TL = 150
def trident():
    s = P("M -4.5 30 L -4 %d L 4 %d L 4.5 30 Z" % (-TL, -TL), GOLD, 3.4)
    for y in (-50, -100): s += coral_sprig(0, y + 8, 10, 4) if False else RC(-6.5, y, 13, 7, TEAL2, 2, 2.6)
    s += CI(0, 32, 6, PEARL, 3)
    y = -TL
    head = ("M -26 %d L -26 %d L -20 %d L -18 %d L -6 %d L -6 %d L 0 %d L 6 %d L 6 %d L 18 %d L 20 %d L 26 %d L 26 %d "
            "Q 26 %d 0 %d Q -26 %d -26 %d Z") % (y - 8, y - 34, y - 46, y - 32, y - 18, y - 46, y - 64, y - 46, y - 18, y - 32, y - 46, y - 34,
                                                 y - 8, y + 4, y + 6, y + 4, y - 8)
    s += P(head, GOLD, 3.6)
    s += LN("M -20 %d L -20 %d M 0 %d L 0 %d M 20 %d L 20 %d" % (y - 12, y - 36, y - 14, y - 52, y - 12, y - 36), GOLD2, 1.6, .9)
    s += CI(0, y - 4, 6, PEARL, 2.6) + '<circle cx="-1.5" cy="%d" r="1.6" fill="#ffffff"/>' % (y - 6)
    return RHAND(s)

def water_twist(rnd, k):
    y = -TL - 30
    s = ""
    for i in range(2):
        ph = k * 1.2 + i * math.pi
        pts = []
        for j in range(26):
            t = j / 25.0
            a = ph + t * 4 * math.pi
            pts.append((30 * math.cos(a) * (1 - 0.3 * t), y + 26 - t * 56 + 7 * math.sin(a)))
        d = pts_d(pts)
        s += LN(d, SEA, 5, .7) + LN(d, SEA3, 1.6, .9)
    s += CI(rnd.uniform(-20, 20), y - 30, 2.6, SEA3, 1)
    return RHAND(s)

# ================================================================ aura: the lurker below
FC, FS = (128, 112), 3.0
def lurker(pose):
    """the Lurker Below as a chubby little sea beast swimming right: tail swishes with pose"""
    tw = (-6, 0, 6)[pose]
    s = ""
    s += P("M -16 0 C -22 %.1f -28 %.1f -32 %.1f L -27 %.1f L -33 %.1f C -26 %.1f -21 %.1f -16 4 Z" % (
        -2 + tw * 0.3, -6 + tw, -12 + tw, -2 + tw, 8 + tw, 6 + tw * 0.5, 4 + tw * 0.2), LURK, 1.8)
    body = "M -18 2 C -18 -10 -6 -15 6 -14 C 16 -13 24 -6 24 2 C 24 10 14 14 4 14 C -8 14 -18 10 -18 2 Z"
    # spiny dorsal fins
    for x in (-8, 0, 8):
        s += P("M %.1f -12 L %.1f -21 L %.1f -13 Z" % (x - 4, x + 1, x + 5), CORAL, 1.4)
    s += P(body, LURK2, 2.0)
    s += P("M -14 6 C -6 13 12 13 22 6 C 18 12 6 14 -2 13 C -8 12 -12 10 -14 6 Z", LURKB, 0)
    # glowing spots
    for x, y in ((-10, -4), (-4, -8), (2, -9), (-6, 1)):
        s += CI(x, y, 1.2, SEA3, 0)
    # a big grumpy mouth with little teeth, a small eye, whisker tentacles
    s += LN("M 24 3 C 18 5 13 5 9 3", INK, 1.6)
    for x in (12, 16, 20): s += P("M %.1f 3.6 L %.1f 6 L %.1f 3.8 Z" % (x - 1, x, x + 1), "#ffffff", 0.6)
    s += CI(14, -4, 2.6, "#ffffff", 1.2) + CI(14.8, -4, 1.3, INK, 0)
    s += LN("M 22 6 C 26 9 26 13 23 15", LURK, 1.6) + LN("M 18 8 C 20 12 18 15 15 16", LURK, 1.4)
    # a fin
    s += P("M 0 6 C -4 10 -8 11 -10 10 C -6 8 -3 6 0 4 Z", LURK, 1.2)
    return s

def spout():
    """a spout of water from the lurker's back, drawn round the same point"""
    s = ""
    for i, (dx, h) in enumerate(((-2, 18), (2, 22), (6, 16))):
        d = "M 2 -14 Q %.1f %.1f %.1f %.1f" % (dx, -14 - h * 0.6, dx * 3, -14 - h)
        s += LN(d, SEA, 4) + LN(d, SEA3, 1.6)
        s += CI(dx * 3, -14 - h, 2.2, SEA3, 0.8)
    return s

def at_fc(body): return at(body, FC[0], FC[1], FS)

def ripples(rnd, k):
    """rings of water rippling out round the cat's feet"""
    s = ""
    for j in range(3):
        f = (j + k / 3.0) / 3.0
        rx, ry = 56 + f * 64, 7 + f * 10
        op = 0.95 * (1 - f) + 0.1
        e = '<ellipse cx="128" cy="214" rx="%.1f" ry="%.1f" fill="none" stroke="%s" stroke-width="%.1f" opacity="%.2f"/>'
        s += e % (rx, ry, INK, 4.6, op * 0.6) + e % (rx, ry, SEA2, 3.0, op) + e % (rx, ry - 1, SEA3, 1.2, op)
    return s

def pool():
    return blur(ids, '<ellipse cx="128" cy="212" rx="102" ry="13" fill="%s"/>' % SEA, 3.5, 0.55)

# (review) the Lurker swims round the pool at the cat's feet: its near half passes in front of the feet, not the belly
LURK_ORBIT = dict(center=[256, 404], radius=[170, 34], period=8.0, dip=6, depth=[0.62, 1.0], dim=0.55)

# ================================================================ data
SET = {
    "key": "ssc", "name": "Vashj's Tide", "advRaid": "ssc", 
    "raidBosses": ['Hydross the Unstable', 'The Lurker Below', 'Leotheras the Blind', 'Fathom-Lord Karathress', 'Morogrim Tidewalker', 'Lady Vashj'], "raidName": "Serpentshrine Cavern", "short": "SSC",
    "lua": "SerpentshrineCavern", "file": "serpentshrine_cavern",
    "about": "Vashj's Tide: the Serpentshrine Cavern raid set, given whole on each cat's first clear of Serpentshrine Cavern in Adventure.",
    "preview_fur": "fur_peach",
    "pieces": [
        {"id": "set_ssc_crown", "slot": "head", "kind": "head", "art": A("crown"), "name": "Crown of the Naga Queen", "rarity": 5,
         "icon": "INV_Misc_Gem_Pearl_04", "boss": "Lady Vashj", "word": "crown",
         "svg": crown(), "layers": {"glow": crown_glow()},
         "anim": [
             {"kind": "pulse", "key": K(A("crown"), "glow"), "a": [0.2, 0.9], "speed": 1.2, "blend": "ADD"},
             {"kind": "glint", "sprite": "a_spark", "blend": "ADD", "n": 2, "spots": [cbox(86, 6, 170, 40)], "size": [10, 18],
              "life": 0.7, "gap": [0.5, 1.5], "color": [1.0, 0.8, 0.8]},
         ]},
        {"id": "set_ssc_shoulders", "slot": "shoulder", "kind": "shoulder", "art": A("shoulders"), "name": "Coilfang Scale Spaulders", "rarity": 4,
         "icon": "INV_Shoulder_29", "boss": "Fathom-Lord Karathress", "word": "shoulders",
         "svg": spaulder(), "layers": {"glow": spaulder_glow()},
         "anim": [{"kind": "pulse", "key": K(A("shoulders"), "glow"), "a": [0.1, 0.6], "speed": 1.0, "blend": "ADD"}]},
        {"id": "set_ssc_coils", "slot": "back", "kind": "back", "art": A("coils"), "name": "Coils of the Serpent Queen", "rarity": 4,
         "icon": "Ability_Hunter_Pet_Dragonhawk", "boss": "Lady Vashj", "word": "coils",
         "svg": coils(), "layers": dict(core=P("M 120 200 L 136 200 L 128 206 Z", TEALD, 0), **frames(3, coil_frame, seed=2401, name="cl")),
         "anim": [
             {"kind": "swap", "key": K(A("coils"), "core")},
             {"kind": "flip", "keys": [K(A("coils"), "cl1"), K(A("coils"), "cl2"), K(A("coils"), "cl3"), K(A("coils"), "cl2")], "fps": 3},
         ]},
        {"id": "set_ssc_trident", "slot": "main", "kind": "weapon", "art": A("trident"), "name": "Trident of the Tidal Queen", "rarity": 5,
         "icon": "INV_Spear_04", "boss": "Morogrim Tidewalker", "word": "trident",
         "svg": trident(), "layers": frames(3, water_twist, seed=2411, name="wt"),
         "anim": [{"kind": "flip", "keys": [K(A("trident"), "wt%d" % i) for i in (1, 2, 3)], "fps": 7}]},
        {"id": "set_ssc_aura", "slot": "effect", "kind": "effect", "art": A("aura"), "name": "The Lurker Below", "rarity": 5,
         "icon": "INV_Misc_Fish_35", "boss": "The Lurker Below", "word": "aura", "glow": (0.3, 0.7, 1.0), "glow_shape": "ground",
         "fx": {"layer": "back", "anim": "pulse"},
         "layers": dict(pool=pool(), spout=at_fc(spout()), **{"lk%d" % (i + 1): at_fc(lurker(i)) for i in range(3)},
                        **frames(3, ripples, seed=2421, name="rp")),
         "anim": [
             {"kind": "pulse", "key": K(A("aura"), "pool"), "a": [0.6, 1.0], "speed": 0.8, "at": "behind"},
             {"kind": "flip", "keys": [K(A("aura"), "rp%d" % i) for i in (1, 2, 3)], "fps": 3, "at": "behind"},
             dict({"kind": "orbit", "keys": [K(A("aura"), "lk1"), K(A("aura"), "lk2"), K(A("aura"), "lk3"), K(A("aura"), "lk2")], "fps": 5, "n": 1,
                   "anchor": [256, 256], "scale": 0.66, "smallScale": 1.05, "bob": 8, "front": "front", "back": "behind",
                   "puff": K(A("aura"), "spout"), "puffGap": [2.0, 4.0],
                   "trail": {"sprite": "a_glow", "n": 3, "size": 18, "gap": 0.12, "lead": 2.0, "scatter": 5, "color": [0.5, 0.8, 1.0], "alpha": 0.7}},
                  **LURK_ORBIT),
             {"kind": "particles", "sprite": "t_bubble", "n": 6, "box": cbox(40, 150, 216, 214), "vx": [-6, 6], "vy": [-70, -40],
              "life": [1.4, 2.2], "size": [10, 18], "sway": 8, "alpha": 0.9, "at": "front"},
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
