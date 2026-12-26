"""Light of the Sunwell (2.0): the Sunwell Plateau raid set, given whole to each cat on its first clear of Sunwell
Plateau in Adventure (CosmeticSets.lua TCF:GrantRaidSet). Five pieces, cosmetic only:
  crown     Crown of the Sunwell: a white-gold circlet of rays around a blue-white Sunwell crystal that shines
  shoulders Naaru Crystal Spaulders: white and gold plate with a cluster of golden naaru crystals, glowing
  halo      Halo of M'uru: a ring of floating naaru crystal shards behind the cat, catching the light
  bow       Thori'dal, the Stars' Fury: a slender golden bow with a string of light and an arrow of light nocked
  aura      Kalecgos' Flight (the showpiece): Kalecgos, a little blue dragon, circles the cat trailing arcane
            sparkles and now and then breathing a puff of frost, while the Sunwell's golden light rises round it
  python3 tools/sets/sunwell_plateau.py          -> Art/v/k_swp_*.tga, Art/swp_*.tga, Sets/SunwellPlateau.lua
  python3 tools/set_preview.py tools/sets/sunwell_plateau.py <out>
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *
from raidsetlib import *

ids = Ids("sw")
WHITE, WHITE2, WHITED = "#fbf8f0", "#e8e0cc", "#b8aa88"
GOLD, GOLD2, GOLD3, GOLDD = "#e6a832", "#ffd65a", "#fff2b8", "#9a6a18"
ICE, ICE2, ICE3 = "#3a8ae0", "#8ad0ff", "#e4f6ff"
DRG, DRG2, DRG3, DRGB = "#2a62c8", "#4a90f0", "#9ad4ff", "#d8f0ff"
H1, H2, H3, H4 = HOLY
def A(p): return "swp_" + p

def shard(x, y, h, w, ang=0, cols=(GOLD2, GOLD3), ink=2.4):
    """a naaru crystal shard centred on (x, y): a long diamond"""
    d = "M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x, y - h / 2, x + w, y - h * 0.1, x, y + h / 2, x - w, y - h * 0.1)
    s = P(d, cols[0], ink) + P("M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x, y - h / 2, x - w, y - h * 0.1, x, y + h / 2, x, y), cols[1], 0)
    s += LN("M %.1f %.1f L %.1f %.1f" % (x - w * 0.4, y - h * 0.2, x - w * 0.15, y - h * 0.38), "#ffffff", 1.4, .9)
    return '<g transform="rotate(%.1f %.1f %.1f)">%s</g>' % (ang, x, y, s)

# ================================================================ crown (body space)
def crown():
    s = ""
    for i in range(7):
        a = -54 + i * 18
        L = 30 if i % 2 == 0 else 20
        if i == 3: L = 40
        x0, y0 = 128 + 50 * math.sin(math.radians(a)), 44 - 6 * math.cos(math.radians(a))
        x1, y1 = 128 + (50 + L) * math.sin(math.radians(a)), 44 - (L + 6) * math.cos(math.radians(a)) - 4
        bx, by = 7 * math.cos(math.radians(a)), 7 * math.sin(math.radians(a))
        s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x0 - bx, y0 - by, (x0 + x1) / 2 - bx * 0.5, (y0 + y1) / 2 - by * 0.5, x1, y1,
                                                                             (x0 + x1) / 2 + bx * 0.5, (y0 + y1) / 2 + by * 0.5, x0 + bx, y0 + by), WHITE if i % 2 else GOLD2, 2.6)
    band = "M 70 54 Q 128 64 186 54 L 184 40 Q 128 50 72 40 Z"
    s += P(band, GOLD, 4)
    s += LN("M 74 43 Q 128 53 182 43", GOLD3, 1.6, .9)
    for x in (90, 166): s += shard(x, 48, 12, 4, 0, cols=(ICE2, ICE3), ink=2)
    # the Sunwell crystal: a tall faceted gem in white-gold wings
    for sx in (-1, 1):
        s += P("M 128 52 Q %.1f %.1f %.1f %.1f Q %.1f %.1f 128 58 Z" % (128 + sx * 14, 28, 128 + sx * 28, 30, 128 + sx * 20, 50), WHITE, 2.4)
    s += shard(128, 34, 34, 10, 0, cols=(ICE2, ICE3), ink=2.8)
    return s

def crown_glow():
    return blur(ids, EL(128, 34, 16, 22, ICE2, 0), 4) + shard(128, 34, 24, 6, 0, cols=(ICE3, "#ffffff"), ink=0)

# ================================================================ shoulders (body space)
def spaulder():
    cx, cy = SH_C
    s = ""
    for x, y, h, a in ((cx - 18, cy - 22, 26, -30), (cx - 4, cy - 26, 32, -8), (cx + 10, cy - 20, 22, 14)):
        s += shard(x, y, h, 6, a)
    dome = "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 30, cy + 10, cx + 26, cy - 22, cx - 4, cy - 22,
                                                                   cx - 36, cy - 20, cx - 38, cy + 12, cx - 4, cy + 22, cx + 30, cy + 10)
    s += P(dome, WHITE, 4.4)
    s += LN("M %d %d Q %d %d %d %d" % (cx - 26, cy - 10, cx - 10, cy - 18, cx + 10, cy - 15), "#ffffff", 3, .9)
    s += LN("M %d %d Q %d %d %d %d" % (cx - 38, cy + 10, cx - 4, cy + 22, cx + 30, cy + 8), INK, 8) + LN("M %d %d Q %d %d %d %d" % (cx - 38, cy + 10, cx - 4, cy + 22, cx + 30, cy + 8), GOLD, 5)
    s += shard(cx - 4, cy + 2, 12, 5, 0, cols=(ICE2, ICE3), ink=2)
    return BOTH(s)

def spaulder_glow():
    cx, cy = SH_C
    s = ""
    for x, y, h, a in ((cx - 18, cy - 22, 26, -30), (cx - 4, cy - 26, 32, -8), (cx + 10, cy - 20, 22, 14)):
        s += shard(x, y, h, 6, a, cols=(H2, H3), ink=0)
    return BOTH(blur(ids, s, 3))

# ================================================================ halo of m'uru (back)
HALO_C, HALO_R = (128, 92), (98, 86)
def halo_ring(phase=0.0, glow=False):
    s = ""
    n = 12
    for i in range(n):
        a = 2 * math.pi * (i + phase) / n
        x, y = HALO_C[0] + HALO_R[0] * math.cos(a), HALO_C[1] + HALO_R[1] * math.sin(a)
        h = 30 if i % 2 == 0 else 20
        if glow: s += shard(x, y, h + 8, 10, math.degrees(a) + 90, cols=(H2, H3), ink=0)
        else: s += shard(x, y, h, 8, math.degrees(a) + 90)
    return blur(ids, s, 3) if glow else s

# ================================================================ thori'dal (right paw)
def bow(string_glow=False):
    s = ""
    limb = "M 2 -2 C 18 -30 18 -80 2 -116 C 8 -84 8 -32 -4 -6 Z"
    low = "M 2 6 C 14 22 14 38 4 50 C 8 36 8 22 -4 10 Z"
    s += P(limb, GOLD2, 3) + P(low, GOLD2, 3)
    s += LN("M 6 -14 C 14 -40 14 -76 4 -106", GOLD3, 1.4, .9)
    for y, sx in ((-116, 1), (50, 1)):
        s += P("M %.1f %.1f l 6 -8 l 2 10 Z" % (2, y), WHITE, 2) if y < 0 else P("M %.1f %.1f l 6 8 l 2 -10 Z" % (4, y), WHITE, 2)
    s += RC(-6, -10, 12, 22, WHITE2, 3, 3) + shard(0, 1, 10, 4, 0, cols=(ICE2, ICE3), ink=1.8)
    # the string of light and the arrow
    s += LN("M 2 -116 L -16 -26 L 4 50", H3, 1.6)
    s += LN("M -16 -26 L 30 -34", H2, 2.4) + P("M 30 -38 L 40 -34.5 L 30 -30 Z", H3, 1.6)
    return RHAND(s)

def bow_glow():
    s = blur(ids, LN("M 2 -116 L -16 -26 L 4 50", H2, 5) + LN("M -16 -26 L 36 -35", H2, 6), 2.4)
    return RHAND(s + LN("M 2 -116 L -16 -26 L 4 50", "#ffffff", 1))

# ================================================================ aura: kalecgos' flight
W_UP = [(-104, 13), (-88, 26), (-116, 25), (-142, 20)]
W_MID = [(-158, 13), (-138, 25), (-162, 24), (176, 18)]
W_DOWN = [(150, 12), (122, 22), (148, 22), (172, 17)]
W_POSES = [W_UP, W_MID, W_DOWN]
def dragon_wing(pose, far=False):
    sh = (1.5 + (2.5 if far else 0), -3.5 - (1.5 if far else 0))
    sc = 0.82 if far else 1.0
    pts = [(sh[0] + r * sc * math.cos(math.radians(a)), sh[1] + r * sc * math.sin(math.radians(a))) for a, r in pose]
    W, tips = pts[0], pts[1:]
    back = (sh[0] - 7.5, sh[1] + 2.5)
    d = "M %.1f %.1f L %.1f %.1f L %.1f %.1f" % (sh + W + tips[0])
    prev = tips[0]
    for t in tips[1:] + [back]:
        mx, my = (prev[0] + t[0]) / 2.0, (prev[1] + t[1]) / 2.0
        c = (mx + (W[0] - mx) * 0.35, my + (W[1] - my) * 0.35)
        d += " Q %.1f %.1f %.1f %.1f" % (c + t)
        prev = t
    d += " Z"
    if far: return P(d, DRG, 1.5)
    s = P(d, DRG3, 1.6)
    for t in tips: s += LN("M %.1f %.1f L %.1f %.1f" % (W + t), DRG2, 0.9, .9)
    arm = "M %.1f %.1f L %.1f %.1f" % (sh + W)
    s += LN(arm, INK, 2.6) + LN(arm, DRG2, 1.2)
    return s

def dragon(beat):
    """Kalecgos as a little blue dragon flying right; wings up / level / down"""
    s = blur(ids, CI(0, 0, 14, ICE2), 3, 0.55)
    s += dragon_wing(W_POSES[beat], far=True)
    s += P("M -8 0 C -14 0 -19 -1 -23 -6 C -21.5 -2 -18.5 2.5 -13 4 C -11 4.5 -9 4.5 -7 4 Z", DRG, 1.5)
    s += P("M -23 -6 L -28.5 -7.5 L -25 -3 L -26.5 1 L -21.6 -3.2 Z", ICE3, 1.3)
    body = "M -9 2 C -9 -4 -2 -7 4 -6 C 9 -5 11 0 9 4.5 C 6.5 8.5 -4 9 -9 2 Z"
    s += P(body, DRG2, 1.7)
    s += P("M 13 -4.5 C 9 -2 6 1 3 5 C -1 7.5 -6 7 -9 3 C -5 6 0 6 4 3 C 7 0 10 -3 13 -4.5 Z", DRGB, 0)
    head = ("M 4 -6 C 4 -12 9 -16 14 -14.5 C 17 -13.5 18 -11.5 21.5 -10.5 C 23.5 -10 24 -7.5 22.5 -6.5 "
            "C 20.5 -5 17 -5 14.5 -3.5 C 11 -1.5 6 -1 4 -6 Z")
    for (bx, by), (tx, ty) in (((8.5, -13.5), (3.5, -20)), ((12, -14.8), (9.5, -21.5))):
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (bx - 1.6, by + 0.6, tx, ty, bx + 1.6, by - 0.2), ICE3, 1.1)
    s += P(head, DRG2, 1.7)
    s += CI(15, -10.2, 2.2, "#ffffff", 0.9) + CI(15.6, -10.2, 1.1, "#1a3a8a", 0)
    s += CI(21.2, -10.4, 0.6, INK, 0)
    s += dragon_wing(W_POSES[beat])
    return at(s, 128, 112, 3.0)

def frost_puff():
    s = blur(ids, EL(27, -8, 6, 3.5, ICE2, 0), 1.6)
    for i in range(5):
        a = math.radians(-20 + i * 10)
        s += star4(24 + 6 * math.cos(a), -8 + 6 * math.sin(a), 2.4, ICE3, 0.8)
    return at(s, 128, 112, 3.0)

def sunwell_pool():
    s = blur(ids, '<ellipse cx="128" cy="214" rx="100" ry="14" fill="%s"/>' % H2, 5, 0.8)
    s += '<ellipse cx="128" cy="214" rx="92" ry="11" fill="none" stroke="%s" stroke-width="2.4" opacity=".9"/>' % H3
    return s

# (review) Kalecgos flies low round the cat, in front of its feet and behind its body, never across its face or belly
DRG_ORBIT = dict(center=[256, 384], radius=[168, 34], period=7.5, dip=6, depth=[0.6, 1.0], dim=0.55)

# ================================================================ data
SET = {
    "key": "swp", "name": "Light of the Sunwell", "advRaid": "swp", 
    "raidBosses": ['Kalecgos', 'Brutallus', 'Felmyst', 'The Eredar Twins', "M'uru", "Kil'jaeden"], "raidName": "Sunwell Plateau", "short": "Sunwell",
    "lua": "SunwellPlateau", "file": "sunwell_plateau",
    "about": "Light of the Sunwell: the Sunwell Plateau raid set, given whole on each cat's first clear of Sunwell Plateau in Adventure.",
    "preview_fur": "fur_shadow",
    "pieces": [
        {"id": "set_swp_crown", "slot": "head", "kind": "head", "art": A("crown"), "name": "Crown of the Sunwell", "rarity": 5, "cel": False,
         "icon": "INV_Crown_01", "boss": "Kil'jaeden", "word": "crown",
         "svg": crown(), "layers": {"glow": crown_glow()},
         "anim": [
             {"kind": "pulse", "key": K(A("crown"), "glow"), "a": [0.3, 1.0], "speed": 1.3, "blend": "ADD"},
             {"kind": "glint", "sprite": "a_spark", "blend": "ADD", "n": 2, "spots": [cbox(80, -10, 176, 40)], "size": [12, 20],
              "life": 0.7, "gap": [0.4, 1.3], "color": [1.0, 0.95, 0.75]},
         ]},
        {"id": "set_swp_shoulders", "slot": "shoulder", "kind": "shoulder", "art": A("shoulders"), "name": "Naaru Crystal Spaulders", "rarity": 4,
         "icon": "INV_Shoulder_22", "boss": "M'uru", "word": "shoulders",
         "svg": spaulder(), "layers": {"glow": spaulder_glow()},
         "anim": [{"kind": "pulse", "key": K(A("shoulders"), "glow"), "a": [0.2, 0.9], "speed": 1.5, "blend": "ADD"}]},
        {"id": "set_swp_halo", "slot": "back", "kind": "back", "art": A("halo"), "name": "Halo of M'uru", "rarity": 5,
         "icon": "Spell_Holy_Divinespirit", "boss": "M'uru", "word": "halo",
         "svg": halo_ring(), "layers": {"glow": halo_ring(glow=True)},
         "anim": [
             {"kind": "pulse", "key": K(A("halo"), "glow"), "a": [0.15, 0.85], "speed": 0.9, "blend": "ADD"},
             {"kind": "glint", "sprite": "a_spark", "blend": "ADD", "n": 3, "spots": [cbox(26, -2, 230, 186)], "size": [12, 20],
              "life": 0.7, "gap": [0.3, 1.0], "color": [1.0, 0.95, 0.7]},
         ]},
        {"id": "set_swp_bow", "slot": "main", "kind": "weapon", "art": A("bow"), "name": "Thori'dal, the Stars' Fury", "rarity": 5,
         "icon": "INV_Weapon_Shortblade_25", "boss": "Brutallus", "word": "bow",
         "svg": bow(), "layers": {"glow": bow_glow()},
         "anim": [{"kind": "pulse", "key": K(A("bow"), "glow"), "a": [0.3, 1.0], "speed": 2.0, "blend": "ADD"}]},
        {"id": "set_swp_aura", "slot": "effect", "kind": "effect", "art": A("aura"), "name": "Kalecgos' Flight", "rarity": 5,
         "icon": "Ability_Mount_Drake_Blue", "boss": "Kalecgos", "word": "aura", "glow": (1.0, 0.9, 0.5),
         "fx": {"layer": "back", "anim": "pulse"},
         "layers": dict(pool=sunwell_pool(), puff=frost_puff(), **{"dr%d" % (i + 1): dragon(i) for i in range(3)}),
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [1.0, 0.88, 0.5], "a": [0.4, 0.8], "speed": 1.0,
              "blend": "ADD", "at": "behind"},
             {"kind": "pulse", "key": K(A("aura"), "pool"), "a": [0.5, 1.0], "speed": 1.3, "blend": "ADD", "at": "behind"},
             dict({"kind": "orbit", "keys": [K(A("aura"), "dr1"), K(A("aura"), "dr2"), K(A("aura"), "dr3"), K(A("aura"), "dr2")], "fps": 9, "n": 1,
                   "anchor": [256, 256], "scale": 0.85, "smallScale": 1.0, "bob": 6, "front": "front", "back": "behind",
                   "puff": K(A("aura"), "puff"), "puffGap": [2.5, 5.0],
                   "trail": {"sprite": "a_spark", "n": 6, "size": 20, "gap": 0.08, "lead": 2.5, "scatter": 6, "color": [0.6, 0.85, 1.0], "alpha": 1}},
                  **DRG_ORBIT),
             {"kind": "particles", "sprite": "a_glow", "n": 7, "box": cbox(30, 150, 226, 214), "vx": [-6, 6], "vy": [-90, -55],
              "life": [1.4, 2.2], "size": [10, 18], "color": [1.0, 0.92, 0.6], "color2": [1.0, 0.75, 0.3], "blend": "ADD", "sway": 6, "at": "front"},
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
