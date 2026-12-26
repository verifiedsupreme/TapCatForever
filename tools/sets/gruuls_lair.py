"""Dragonkiller's Might (2.0): the Gruul's Lair raid set, given whole to each cat on its first clear of Gruul's Lair in
Adventure (CosmeticSets.lua TCF:GrantRaidSet). Five pieces, cosmetic only:
  crown     Crown of the Dragonkiller: an ogre's crown of bone and leather, two great tusks curving up from it and
            a dragon's skull at the front (Gruul killed dragons for sport), its eye sockets glowing ember red
  shoulders Maulgar's Spiked Spaulders: rough stone plates bound with leather, bone spikes, a teal gronn crystal
            in each that pulses
  cape      Gronn-Hide Mantle: a shaggy hide on both sides with bone toggles and a red war-paint stripe
  fist      Fist of the Dragonkiller (the showpiece): a huge stone gronn fist on a bone haft, swinging back and
            forth over the cat's paw with speed lines on the big swings
  aura      Ground Slam: the floor cracks round the cat's feet with an ember glow, stone spikes burst up in turn,
            pebbles fall from the cave roof (Cave In) and dust drifts
  python3 tools/sets/gruuls_lair.py              -> Art/v/k_gruul_*.tga, Art/gruul_*.tga, Sets/GruulsLair.lua
  python3 tools/set_preview.py tools/sets/gruuls_lair.py <out>
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *
from raidsetlib import *

ids = Ids("gr")
STONE, STONE2, STONE3, STONED = "#6b625c", "#8a8078", "#aaa096", "#433c38"
BONE, BONE2, BONED = "#f4ead2", "#ddcca4", "#a8946c"
HIDE, HIDE2, HIDED = "#7a5034", "#9c6a46", "#4e3020"
LEATH = "#5a3a26"
RED, RED2 = "#c2321e", "#ff6a3a"
EMB, EMB2, EMB3 = "#ff4a14", "#ff9a2a", "#ffe08a"
CRY, CRY2, CRY3 = "#1d9a9a", "#4fe0d8", "#c8fff8"
def A(p): return "gruul_" + p

def rough(cx, cy, rx, ry, n=11, seed=1, jit=0.12):
    """a lumpy stone outline"""
    rnd = random.Random(seed)
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 1 + rnd.uniform(-jit, jit)
        pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    d = "M %.1f %.1f" % ((pts[0][0] + pts[-1][0]) / 2, (pts[0][1] + pts[-1][1]) / 2)
    for i in range(n):
        p, q = pts[i], pts[(i + 1) % n]
        d += " Q %.1f %.1f %.1f %.1f" % (p[0], p[1], (p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    return d + " Z"

def crystal(x, y, h, w, ang=0, ink=2.4):
    """a teal gronn crystal standing on (x, y)"""
    d = "M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - w, y, x - w * 0.9, y - h * 0.7, x, y - h, x + w * 0.9, y - h * 0.7, x + w, y)
    s = P(d, CRY, ink) + P("M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - w * 0.9, y - h * 0.7, x, y - h, x, y, x - w, y), CRY2, 0)
    s += LN("M %.1f %.1f L %.1f %.1f" % (x - w * 0.3, y - h * 0.75, x - w * 0.35, y - h * 0.2), CRY3, 1.4, .9)
    return '<g transform="rotate(%.1f %.1f %.1f)">%s</g>' % (ang, x, y, s)

# ================================================================ crown (body space)
def tusk(base_a, base_b, c1, c2, tip, ink=3.6):
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (base_a + c1 + tip + c2 + base_b)
    s = P(d, BONE, ink)
    for t in (0.25, 0.5):
        a, b = qb(base_a, c1, tip, t), qb(tip, c2, base_b, 1 - t)
        s += LN("M %.1f %.1f L %.1f %.1f" % (a + b), BONED, 1.5, .8)
    g = [qb(base_a, c1, tip, t) for t in (0.1, 0.4, 0.7)]
    s += LN(pts_d([(x + 2.5, y + 1) for x, y in g]), "#ffffff", 1.8, .8)
    return s

SKULL_C = (128, 30)
def dragon_skull(glow=True):
    x, y = SKULL_C
    s = ""
    # horns sweeping back from the skull
    for sx in (-1, 1):
        s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x + sx * 8, y - 10, x + sx * 22, y - 26, x + sx * 34, y - 24,
                                                                             x + sx * 20, y - 18, x + sx * 14, y - 4), BONE2, 2.6)
    # the skull: brow, long snout down to the front teeth
    d = ("M %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f "
         "C %.1f %.1f %.1f %.1f %.1f %.1f Z") % (x - 15, y - 4, x - 16, y - 16, x - 6, y - 20, x, y - 20, x + 6, y - 20, x + 16, y - 16, x + 15, y - 4,
                                                x + 9, y + 14, x, y + 20, x - 9, y + 14, x - 15, y - 4, x - 15, y - 4, x - 15, y - 4, x - 15, y - 4)
    s += P(d, BONE, 3.2)
    s += LN("M %.1f %.1f L %.1f %.1f" % (x - 12, y - 12, x - 8, y - 17), "#ffffff", 1.6, .8)
    for sx in (-1, 1):
        sock = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x + sx * 3, y - 6, x + sx * 10, y - 16, x + sx * 13, y - 5, x + sx * 8, y, x + sx * 3, y - 6)
        if glow: s += blur(ids, P(sock, EMB, 0), 2.2)
        s += P(sock, "#2a0a06", 2.2) + CI(x + sx * 8, y - 6, 2.0, EMB2, 0)
        s += EL(x + sx * 3.5, y + 11, 1.6, 2.4, "#4a3020", 0)
    for sx in (-1, 1):
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x + sx * 2, y + 17, x + sx * 3, y + 25, x + sx * 6, y + 15), BONE, 1.8)
    return s

def crown():
    s = ""
    # tusks curving up and in from the sides of the band
    for sx in (-1, 1):
        t = tusk((128 + sx * 38, 46), (128 + sx * 64, 40), (128 + sx * 82, 8), (128 + sx * 52, 8), (128 + sx * 48, -22))
        s += t
    # the band: bone plates lashed with leather
    band = "M 66 52 Q 128 62 190 52 L 188 34 Q 128 42 68 34 Z"
    s += P(band, LEATH, 4.2)
    for i in range(7):
        x = 76 + i * 17
        yt = 37 + 3.2 * (1 - ((x - 128) / 62.0) ** 2)
        s += P(rough(x, yt + 7, 7, 6.5, 7, seed=i + 3, jit=0.1), BONE2 if i % 2 else BONE, 2.2)
    for x in (84, 172):
        s += LN("M %d 36 L %d 54" % (x, x + 2), HIDED, 3.2) + LN("M %d 37 L %d 53" % (x, x + 2), HIDE2, 1.4, .9)
    s += '<g transform="translate(%d %d) scale(1.35) translate(%d %d)">%s</g>' % (SKULL_C[0], SKULL_C[1] + 6, -SKULL_C[0], -SKULL_C[1], dragon_skull())
    return s

def crown_eyes():
    x, y = SKULL_C
    s = ""
    for sx in (-1, 1):
        s += blur(ids, CI(x + sx * 8, y - 6, 7, EMB), 2.5) + CI(x + sx * 8, y - 6, 2.6, EMB3, 0)
    return '<g transform="translate(%d %d) scale(1.35) translate(%d %d)">%s</g>' % (x, y + 6, -x, -y, s)

# ================================================================ shoulders (body space, both sides)
def spaulder():
    cx, cy = SH_C
    s = ""
    for x, y, a, ln in ((cx - 22, cy - 12, -40, 20), (cx - 2, cy - 18, -10, 24)):
        tip = (x + math.sin(math.radians(a)) * ln, y - math.cos(math.radians(a)) * ln)
        s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Z" % (x - 6, y + 6, x - 4, y - ln * 0.4, tip[0], tip[1], x + 6, y + 6), BONE, 3.2)
    plate = rough(cx - 2, cy + 2, 34, 20, 12, seed=5, jit=0.1)
    s += P(plate, STONE, 4.4)
    s += P(rough(cx - 8, cy - 4, 18, 9, 9, seed=8, jit=0.12), STONE2, 0)
    s += LN("M %d %d Q %d %d %d %d" % (cx - 26, cy + 4, cx - 14, cy + 9, cx - 6, cy + 4), STONED, 1.8, .8)
    # leather straps
    s += LN("M %d %d Q %d %d %d %d" % (cx - 34, cy + 10, cx, cy + 22, cx + 30, cy + 8), INK, 8) + LN("M %d %d Q %d %d %d %d" % (cx - 34, cy + 10, cx, cy + 22, cx + 30, cy + 8), LEATH, 5)
    s += crystal(cx + 14, cy - 2, 20, 7, 12)
    return BOTH(s)

def spaulder_glow():
    cx, cy = SH_C
    return BOTH(blur(ids, P("M %d %d L %d %d L %d %d Z" % (cx + 6, cy, cx + 18, cy - 24, cx + 26, cy), CRY2, 0), 3.4)
                + '<g transform="rotate(12 %d %d)">%s</g>' % (cx + 14, cy - 2, LN("M %d %d L %d %d" % (cx + 13, cy - 16, cx + 12, cy - 5), CRY3, 2.2)))

# ================================================================ cape: gronn hide (side drapes)
def shag(pts, out):
    s = ""
    for i, (x, y) in enumerate(pts):
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x, y - 6, x + out * (9 + (i % 2) * 4), y + 2, x, y + 6), HIDE, 2.4)
    return s

def mantle(toggles=True):
    side = ""
    pts = qpts(*DRAPE_EDGE[0], n=9)
    side += shag(pts[1:], -1)
    side += P(DRAPE_OUT[0], HIDE, 4.4) + P(DRAPE_IN[0], HIDED, 3)
    for k in range(4):
        side += LN("M %.1f %.1f q -6 8 -2 16" % (60 - k * 6, 128 + k * 18), HIDE2, 2.2, .8)
    side += LN("M 70 116 Q 44 152 42 196", RED, 4.5, .85)
    if toggles:
        for (x, y) in ((70, 122), (60, 150)):
            side += P("M %.1f %.1f L %.1f %.1f" % (x - 6, y, x + 6, y), "none", 0) + RC(x - 7, y - 2.5, 14, 5, BONE, 2.5, 2.2)
    return side + mirror(side, 128)

def mantle_glow():
    s = blur(ids, LN("M 70 116 Q 44 152 42 196", RED2, 6), 2.4) + LN("M 70 116 Q 44 152 42 196", "#ffb08a", 1.6, .9)
    return s + mirror(s, 128)

# ================================================================ fist of the dragonkiller (right paw, swinging)
HL = 104
def fist_body():
    """the haft and the stone fist, grip at (0, 0), pointing up"""
    s = P("M -5.5 26 L -6 %d L 6 %d L 5.5 26 Z" % (-HL, -HL), BONE2, 3.6)
    for y in (-30, -64): s += RC(-8, y, 16, 9, LEATH, 2, 3)
    s += CI(0, 28, 7, BONE, 3)
    y = -HL - 26
    # the fist: knuckles forward, thumb wrapped over, a crystal grown through the back of the hand
    s += crystal(18, y - 22, 26, 8, 28, ink=2.6)
    fist = ("M -30 %d C -34 %d -30 %d -20 %d L 22 %d C 32 %d 36 %d 30 %d C 34 %d 30 %d 20 %d L -18 %d C -28 %d -32 %d -30 %d Z" % (
        y + 16, y + 4, y - 18, y - 24, y - 26, y - 24, y - 12, y - 2, y + 8, y + 22, y + 26, y + 28, y + 28, y + 24, y + 16))
    s += P(fist, STONE, 4.6)
    for i, x in enumerate((-18, -6, 6, 18)):
        s += P(rough(x, y - 14, 7.5, 9, 8, seed=20 + i, jit=0.08), STONE2, 2.8)
        s += LN("M %.1f %.1f q 3 -2 5 1" % (x - 4, y - 18), STONE3, 1.6, .9)
    s += P("M -28 %d C -20 %d -6 %d 8 %d C 2 %d -16 %d -28 %d Z" % (y + 4, y - 2, y, y + 6, y + 14, y + 16, y + 12), STONE2, 3.2)
    s += LN("M -14 %d L -8 %d L -12 %d" % (y + 16, y + 22, y + 26), STONED, 1.6, .9)
    s += RC(-22, y + 22, 44, 10, LEATH, 3, 3.2)
    s += RC(-22, y + 22, 44, 10, "none", 3, 0) + LN("M -18 %d L 18 %d" % (y + 25, y + 25), HIDE2, 1.4, .8)
    return s

SWING = (-4, 5, 17, 5)
def fist_still(): return RHAND(fist_body())
def fist_grip():
    return RHAND(RC(-8, -12, 16, 22, LEATH, 3, 3) + LN("M -6 -6 L 6 -6 M -6 2 L 6 2", HIDE2, 1.4, .8))
def fist_frame(rnd, k):
    a = SWING[k]
    s = '<g transform="rotate(%d)">%s</g>' % (a, fist_body())
    if k == 2:
        # speed lines trailing the fist on the big swings
        sg = 1 if k == 2 else -1
        for i, r in enumerate((150, 136, 122)):
            a0, a1 = a - sg * 30, a - sg * (8 + i * 3)
            p0 = (r * math.sin(math.radians(a0)), -r * math.cos(math.radians(a0)))
            p1 = (r * math.sin(math.radians(a1)), -r * math.cos(math.radians(a1)))
            s = LN("M %.1f %.1f A %d %d 0 0 %d %.1f %.1f" % (p0 + (r, r, 1 if sg > 0 else 0) + p1), "#ffffff", 3 - i * 0.6, .7) + s
    return RHAND(s)

# ================================================================ aura: ground slam
FLOOR_Y = 214
def cracks_d():
    d = ""
    for sx in (-1, 1):
        d += "M %d %d L %d %d L %d %d L %d %d " % (128, FLOOR_Y + 2, 128 + sx * 30, FLOOR_Y + 6, 128 + sx * 52, FLOOR_Y + 3, 128 + sx * 84, FLOOR_Y + 9)
        d += "M %d %d L %d %d L %d %d " % (128 + sx * 52, FLOOR_Y + 3, 128 + sx * 64, FLOOR_Y - 3, 128 + sx * 92, FLOOR_Y - 1)
        d += "M %d %d L %d %d " % (128 + sx * 30, FLOOR_Y + 6, 128 + sx * 40, FLOOR_Y + 14)
    return d

def ground(glow=True):
    s = '<ellipse cx="128" cy="%d" rx="104" ry="16" fill="%s" stroke="%s" stroke-width="3.5"/>' % (FLOOR_Y + 4, STONED, INK)
    s += '<ellipse cx="120" cy="%d" rx="80" ry="9" fill="%s"/>' % (FLOOR_Y + 1, STONE)
    for x, y, r in ((40, FLOOR_Y + 8, 6), (214, FLOOR_Y + 6, 7), (76, FLOOR_Y + 14, 4.5), (186, FLOOR_Y + 14, 5)):
        s += P(rough(x, y, r * 1.3, r, 7, seed=x), STONE2, 2.2)
    if glow: s += blur(ids, LN(cracks_d(), EMB, 6), 2.4)
    s += LN(cracks_d(), "#2a0a06", 4.2) + LN(cracks_d(), EMB2, 2.0) + LN(cracks_d(), EMB3, 0.8, .9)
    return s

def ground_glow():
    return blur(ids, LN(cracks_d(), EMB2, 8), 3) + LN(cracks_d(), EMB3, 2.0)

SPIKES = ((30, 0), (226, 0), (52, 1), (204, 1), (18, 2), (238, 2))
def spike_frame(rnd, k):
    """stone and crystal spikes bursting from the floor in turn round the cat"""
    s = ""
    for x, ph in SPIKES:
        h = (34, 20, 8)[(ph + k) % 3]
        if h < 10: continue
        y = FLOOR_Y + 6 + rnd.uniform(-2, 2)
        lean = (x - 128) * 0.08
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - 9, y, x + lean, y - h, x + 9, y), STONE2, 3)
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - 9, y, x + lean, y - h, x - 1, y), STONE3, 0)
        if h > 25: s += crystal(x + 7, y, h * 0.55, 4, lean * 4, ink=2)
        for j in range(3):
            px, py = x + rnd.uniform(-14, 14), y - rnd.uniform(4, 16)
            s += P(rough(px, py, 2.6, 2.2, 5, seed=k * 10 + j), STONE3, 1.6)
    return s

def pebble_sprite():
    return P(rough(32, 32, 20, 17, 8, seed=77, jit=0.15), STONE2, 4) + P(rough(27, 27, 9, 6, 6, seed=78), STONE3, 0)

# ================================================================ data
SET = {
    "key": "gruul", "name": "Dragonkiller's Might", "advRaid": "gruul", 
    "raidBosses": ['High King Maulgar', 'Gruul the Dragonkiller'], "raidName": "Gruul's Lair", "short": "Gruul",
    "lua": "GruulsLair", "file": "gruuls_lair",
    "about": "Dragonkiller's Might: the Gruul's Lair raid set, given whole on each cat's first clear of Gruul's Lair in Adventure.",
    "preview_fur": "fur_ginger",
    "pieces": [
        {"id": "set_gruul_crown", "slot": "head", "kind": "head", "art": A("crown"), "name": "Crown of the Dragonkiller", "rarity": 5,
         "icon": "INV_Helmet_58", "boss": "Gruul the Dragonkiller", "word": "crown",
         "svg": crown(), "layers": {"eyes": crown_eyes()},
         "anim": [{"kind": "pulse", "key": K(A("crown"), "eyes"), "a": [0.15, 1.0], "speed": 1.4, "blend": "ADD"}]},
        {"id": "set_gruul_shoulders", "slot": "shoulder", "kind": "shoulder", "art": A("shoulders"), "name": "Maulgar's Spiked Spaulders", "rarity": 4,
         "icon": "INV_Shoulder_29", "boss": "High King Maulgar", "word": "shoulders",
         "svg": spaulder(), "layers": {"glow": spaulder_glow()},
         "anim": [{"kind": "pulse", "key": K(A("shoulders"), "glow"), "a": [0.2, 1.0], "speed": 1.7, "blend": "ADD"}]},
        {"id": "set_gruul_cape", "slot": "back", "kind": "back", "art": A("cape"), "name": "Gronn-Hide Mantle", "rarity": 4,
         "icon": "INV_Misc_Cape_18", "boss": "High King Maulgar", "word": "mantle",
         "svg": mantle(), "layers": {"glow": mantle_glow()},
         "anim": [{"kind": "pulse", "key": K(A("cape"), "glow"), "a": [0.1, 0.7], "speed": 1.1, "blend": "ADD"}]},
        {"id": "set_gruul_fist", "slot": "main", "kind": "weapon", "art": A("fist"), "name": "Fist of the Dragonkiller", "rarity": 5,
         "icon": "INV_Gauntlets_29", "boss": "Gruul the Dragonkiller", "word": "fist",
         "svg": fist_still(), "layers": dict(grip=fist_grip(), **frames(4, fist_frame, seed=2201, name="sw")),
         "anim": [
             # animated, the paw holds only the grip and the fist swings in four poses round it
             {"kind": "swap", "key": K(A("fist"), "grip")},
             {"kind": "flip", "keys": [K(A("fist"), "sw%d" % i) for i in (1, 2, 3, 4)], "fps": 4},
         ]},
        {"id": "set_gruul_aura", "slot": "effect", "kind": "effect", "art": A("aura"), "name": "Ground Slam", "rarity": 5,
         "icon": "Ability_Warrior_Shockwave", "boss": "Gruul the Dragonkiller", "word": "aura", "glow": (1.0, 0.45, 0.15), "glow_shape": "ground",
         "fx": {"layer": "back", "anim": "pulse"},
         "sprites": [pebble_sprite()],
         "layers": dict(ground=ground(), hot=ground_glow(), **frames(3, spike_frame, seed=2211, name="sp")),
         "anim": [
             {"kind": "pulse", "key": K(A("aura"), "ground"), "a": [1.0, 1.0], "speed": 1, "at": "behind"},
             {"kind": "pulse", "key": K(A("aura"), "hot"), "a": [0.1, 0.9], "speed": 1.8, "blend": "ADD", "at": "behind"},
             {"kind": "flip", "keys": [K(A("aura"), "sp%d" % i) for i in (1, 2, 3)], "fps": 5, "at": "front"},
             {"kind": "particles", "sprite": "t_" + A("aura"), "n": 5, "box": cbox(20, -10, 236, 0), "vx": [-6, 6], "vy": [250, 300],
              "life": [1.2, 1.5], "size": [10, 18], "spin": [-3, 3], "fade": [0.05, 0.85], "at": "front"},
             {"kind": "particles", "sprite": "a_glow", "n": 4, "box": cbox(20, 200, 236, 216), "vx": [-12, 12], "vy": [-26, -14],
              "life": [1.4, 2.2], "size": [30, 50], "color": [0.55, 0.47, 0.4], "alpha": 0.45, "blend": "BLEND", "grow": 1.6, "at": "behind"},
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
