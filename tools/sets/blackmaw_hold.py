"""Blackmaw Hold set (WoW: Forever dungeon): a furbolg hold swallowed by the Nightmare. Shaggy ebony and
chestnut fur, bone and red-ochre totems, tusks, violet-teal Nightmare corruption and a parade of imps.
Nightmare wisps sink down instead of rising. The whole set is given at once the first time a cat
finishes Blackmaw Hold in WoW (its last boss, Varrox Bleakhoof); each piece names one of its bosses.
  python3 tools/sets/blackmaw_hold.py            -> Art/v/k_blackmaw_*.tga, Art/blackmaw_*.tga, Sets/BlackmawHold.lua
  python3 tools/set_preview.py tools/sets/blackmaw_hold.py <out>   -> animated preview
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: furbolg ebony and chestnut fur, bone, red ochre, Nightmare violet and teal, crimson Mark of
# Xavius, fel green imps
EBONY, EBONY2, EBONYL = "#3a2b30", "#2a1f24", "#5e4850"
CHEST, CHEST2, CHESTL = "#8c5434", "#6a3c24", "#b77a4e"
BONE, BONE2, BONED = "#f1e5c6", "#d2bf95", "#a8936a"
OCHRE, OCHRE2, OCHREL = "#c8452c", "#93301e", "#ee7a52"
WOOD, WOOD2, WOODL = "#8a5a32", "#64401f", "#b07a46"
HORN0, HORN1, HORN2 = "#86685c", "#6e4f80", "#a873f2"
NMV, NMVL, NMVD = "#9a5cf0", "#d6b6ff", "#5b2fa6"
TEAL, TEALL = "#2fd8c6", "#b4fff2"
CRIM, CRIML, CRIMD = "#e3243e", "#ff9aa6", "#8e0f24"
FEL, FELL, FELD = "#7fe030", "#dcff92", "#3c8a14"
WOLF, WOLF2, WOLFL = "#8e8996", "#66616e", "#bdb8c4"
SPIRIT, SPIRITL = "#5fb6ff", "#d4f0ff"
FIRE, FIREY, FIREL = "#ff8a1e", "#ffd23c", "#fff3b0"
WHITE = "#ffffff"
HONEY, HONEY2, HONEYL = "#d09048", "#a86a30", "#f2c88a"

def frames(n, fn):
    return {"fl%d" % (k + 1): fn(k) for k in range(n)}

def blur(s): return '<g filter="url(#blur)">%s</g>' % s

def sprite(inner, S=64):
    """a particle sprite: the drawing centred in an exact S x S box (faint corner dots fix the crop)"""
    dots = '<rect x="2" y="2" width="1" height="1" fill="#fff" opacity=".03"/><rect x="%d" y="%d" width="1" height="1" fill="#fff" opacity=".03"/>' % (1 + S, 1 + S)
    return '<g transform="translate(%.1f %.1f)">%s</g>%s' % (2 + S / 2.0, 2 + S / 2.0, inner, dots)

def mix(c1, c2, t):
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(a[j] + (b[j] - a[j]) * t) for j in range(3))

def ramp(cols, t):
    t = max(0.0, min(1.0, t)) * (len(cols) - 1)
    i = min(int(t), len(cols) - 2)
    return mix(cols[i], cols[i + 1], t - i)

def pts_path(pts, close=True):
    return "M " + " L ".join("%.1f %.1f" % p for p in pts) + (" Z" if close else "")

def ribbon(pts, w0, w1, pw=0.9):
    """the left and right edges of a band along pts, w0 wide at the start and w1 at the end"""
    n = len(pts); L, R = [], []
    for i, (x, y) in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(n - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dy) or 1
        nx, ny = -dy / d, dx / d
        w = (w0 + (w1 - w0) * (i / (n - 1.0)) ** pw) / 2.0
        L.append((x + nx * w, y + ny * w)); R.append((x - nx * w, y - ny * w))
    return L, R

def ribbon_d(L, R):
    return pts_path(L + [((L[-1][0] + R[-1][0]) / 2, (L[-1][1] + R[-1][1]) / 2)] + R[::-1])

# ---------------------------------------------------------------- helm: Varrox's horns (head space)
def horn_line(n=44):
    """the left horn's centreline: up from the circlet, over the ear and curling down outside it"""
    cx, cy = 42, 44
    bx, by = 88, 74
    r0, a0 = math.hypot(bx - cx, by - cy), math.atan2(by - cy, bx - cx)
    sweep, r1 = math.radians(318), 7
    pts = []
    for i in range(n):
        t = i / (n - 1.0)
        a = a0 - sweep * t
        r = r0 + (r1 - r0) * t ** 1.25
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts

HORN_PTS = horn_line()
HORN_L, HORN_R = ribbon(HORN_PTS, 26, 4)

def horn():
    L, R, n = HORN_L, HORN_R, len(HORN_PTS)
    s = ""
    for i in range(n - 1):
        col = ramp([HORN0, HORN0, HORN1, HORN2], i / (n - 2.0))
        q = pts_path([L[i], L[i + 1], R[i + 1], R[i]])
        s += '<path d="%s" fill="%s" stroke="%s" stroke-width="1.2" stroke-linejoin="round"/>' % (q, col, col)
    # ridges across the horn
    for i in range(3, n - 4, 3):
        t = i / (n - 1.0)
        (lx, ly), (rx, ry), (mx, my) = L[i], R[i], HORN_PTS[max(0, i - 1)]
        s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (lx, ly, mx, my, rx, ry), mix("#4a3040", NMVD, t), 2.2)
    # a highlight along the outer edge
    hl = [(L[i][0] * 0.7 + HORN_PTS[i][0] * 0.3, L[i][1] * 0.7 + HORN_PTS[i][1] * 0.3) for i in range(2, int(n * 0.8))]
    s += LN(pts_path(hl, False), "#ffffff", 2.2, 0.35)
    s += P(ribbon_d(L, R), "none", 4.5)
    return s

def horn_veins():
    """Nightmare corruption crawling up the horn: a jagged teal-violet crack along its outer half"""
    n = len(HORN_PTS)
    rnd = random.Random(7)
    pts = []
    for i in range(int(n * 0.42), n - 2):
        (lx, ly), (rx, ry) = HORN_L[i], HORN_R[i]
        u = 0.5 + (rnd.random() - 0.5) * 0.55
        pts.append((lx + (rx - lx) * u, ly + (ry - ly) * u))
    d = pts_path(pts, False)
    s = blur(LN(d, NMV, 9)) + LN(d, TEAL, 3.2) + LN(d, TEALL, 1.4)
    return s

def skull_bear(cx, cy, sc=1.0):
    """a furbolg (bear) skull seen from the front: wide brow, deep angry sockets, a short muzzle and fangs"""
    def T(x, y): return cx + x * sc, cy + y * sc
    s = ""
    for side in (-1, 1):   # little round ears of bone
        x, y = T(side * 19, -17)
        s += CI(x, y, 7.5 * sc, BONE2, 3.5) + CI(x, y, 3.2 * sc, BONED, 0)
    head = ("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f "
            "Q %.1f %.1f %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f Z") % (
        T(-25, 2) + T(-27, -24) + T(0, -25) + T(27, -24) + T(25, 2) + T(25, 9) + T(13, 14) + T(13, 25)
        + T(0, 30) + T(-13, 25) + T(-13, 14) + T(-25, 9) + T(-25, 2))
    s += P(head, BONE, 4.2)
    # cheekbone shading and a brow ridge
    s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Z" % (T(-25, 4) + T(-21, 12) + T(-13, 14) + T(-14, 6)), BONE2, 0)
    s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Z" % (T(25, 4) + T(21, 12) + T(13, 14) + T(14, 6)), BONE2, 0)
    # angry eye sockets with Nightmare light
    for side in (-1, 1):
        d = "M %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
            T(side * 3, -7) + T(side * 18, -11) + T(side * 19, 0) + T(side * 10, 1) + T(side * 3, 0) + T(side * 3, -7))
        s += P(d, EBONY2, 2.6)
        x, y = T(side * 11, -4)
        s += CI(x, y, 2.8 * sc, NMVL, 0) + CI(x, y, 1.2 * sc, WHITE, 0)
    # nose cavity: an upside-down heart
    s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
        T(0, 6) + T(-3, 3) + T(-5, 6) + T(-5, 10) + T(0, 14) + T(5, 10) + T(5, 6) + T(3, 3) + T(0, 6)), EBONY2, 0)
    # upper teeth and two long fangs
    s += LN("M %.1f %.1f L %.1f %.1f" % (T(-10, 20) + T(10, 20)), BONED, 1.8)
    for dx in (-8, 8):
        x, y = T(dx, 22)
        s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Z" % (x - 3 * sc, y - 2, x - 1 * sc, y + 6 * sc, x + dx * 0.05, y + 11 * sc, x + 3 * sc, y - 2), WHITE, 2.2)
    # a crack in the brow
    s += LN("M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f" % (T(-17, -22) + T(-13, -16) + T(-17, -13) + T(-14, -9)), BONED, 1.8)
    return s

MARK = (128, 56)   # the Mark of Xavius on the skull's brow
def mark_of_xavius(x, y, r):
    """a crimson gem cut like an eye with a slit pupil"""
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x - r * 1.5, y, x, y - r * 1.8, x + r * 1.5, y, x, y + r * 1.8, x - r * 1.5, y)
    s = P(d, CRIM, 3.2)
    s += EL(x, y, r * 0.35, r * 0.95, CRIMD, 0)
    s += EL(x - r * 0.6, y - r * 0.35, r * 0.35, r * 0.2, CRIML, 0, -20)
    return s

def helm():
    s = horn() + mirror(horn(), 128)
    # circlet of chestnut leather painted with red-ochre zigzags, with bone fangs
    band = "M 58 104 Q 128 82 198 104 L 196 87 Q 128 65 60 87 Z"
    s += P(band, CHEST, 4.5)
    zz = []
    for i in range(15):
        x = 66 + i * 9
        u = (x - 128) / 70.0
        ymid = 95 - 14 * (1 - u * u)
        zz.append((x, ymid + (-3.5 if i % 2 else 3.5)))
    s += LN(pts_path(zz, False), OCHRE, 3.2)
    for x in (72, 90, 166, 184):
        u = (x - 128) / 70.0
        y = 103 - 20 * (1 - u * u) + 1
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - 4, y - 2, x, y + 11, x + 4, y - 2), BONE, 2.5)
    for x in (80, 176):
        u = (x - 128) / 70.0
        s += CI(x, 95 - 14 * (1 - u * u), 3.6, NMV, 2.2)
    s += skull_bear(128, 72, 1.05)
    s += mark_of_xavius(MARK[0], MARK[1], 6)
    return HEAD(s)

def helm_mask():
    return HEAD(P(ribbon_d(HORN_L, HORN_R), WHITE, 0) + mirror(P(ribbon_d(HORN_L, HORN_R), WHITE, 0), 128))

def helm_veins():
    return HEAD(horn_veins() + mirror(horn_veins(), 128))

def helm_gem():
    x, y = MARK
    return HEAD(blur(CI(x, y, 15, CRIM, 0)) + blur(CI(x, y, 8, CRIML, 0)) + CI(x, y, 2.6, WHITE, 0))

def head512(x, y):
    """head space -> the 512 canvas"""
    return 2 * (128 + (x - 128) * 0.8), 2 * (16 + (y - 28) * 0.8 + 16)

def tip_spots():
    x, y = HORN_PTS[-6]
    x0, y0 = head512(x, y)
    x1, y1 = head512(256 - x, y)
    tx, ty = head512(*HORN_PTS[int(len(HORN_PTS) * 0.45)])
    ux, uy = head512(256 - HORN_PTS[int(len(HORN_PTS) * 0.45)][0], HORN_PTS[int(len(HORN_PTS) * 0.45)][1])
    sp = lambda a, b: [round(a - 10), round(b - 10), round(a + 10), round(b + 10)]
    return [sp(x0, y0), sp(x1, y1), sp(tx, ty), sp(ux, uy)]

# ---------------------------------------------------------------- shoulders: Bonesnout's tusked pauldrons
def pad_d():
    cx, cy = SH_C
    return "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 30, cy + 10, cx + 26, cy - 22, cx - 4, cy - 22,
        cx - 38, cy - 20, cx - 40, cy + 14, cx - 4, cy + 26, cx + 30, cy + 10)

RUNES = [(42, 146), (70, 150)]   # the left pauldron's two runes (mirrored for the right)
def rune_glyph(x, y, col, w=2.2):
    return LN("M %.1f %.1f L %.1f %.1f L %.1f %.1f M %.1f %.1f L %.1f %.1f" % (x - 3, y - 4.5, x + 2, y - 0.5, x - 2.5, y + 4.5, x + 3, y - 4, x + 1, y - 1), col, w)

def tusk(x0, y0, x1, y1, bend, w):
    """a tapering ivory tusk from (x0, y0) to its tip (x1, y1)"""
    mx, my = (x0 + x1) / 2 + bend[0], (y0 + y1) / 2 + bend[1]
    pts = qpts((x0, y0), (mx, my), (x1, y1), 16)
    L, R = ribbon(pts, w, 1.5, 1.8)
    s = P(ribbon_d(L, R), BONE, 3.8)
    s += P(pts_path(L[:12] + [(a[0] * 0.45 + b[0] * 0.55, a[1] * 0.45 + b[1] * 0.55) for a, b in zip(L[:12], R[:12])][::-1]), BONE2, 0)
    s += LN(pts_path([(a[0] * 0.3 + b[0] * 0.7, a[1] * 0.3 + b[1] * 0.7) for a, b in zip(L[2:12], R[2:12])], False), "#ffffff", 2, 0.8)
    for i in (3, 6):   # growth rings near the root
        s += LN("M %.1f %.1f L %.1f %.1f" % (L[i] + R[i]), BONED, 1.6)
    return s

TUSK_TIP = (36, 76)
def boar_skull():
    """a boar skull in profile on top of the pauldron, snout to the outside, with two huge tusks"""
    s = tusk(52, 128, 54, 84, (-22, 4), 11)          # the far tusk, behind the skull
    skull = ("M 86 116 Q 86 98 68 96 Q 52 95 44 106 L 30 112 Q 22 115 23 123 Q 25 131 33 130 "
             "L 50 130 Q 70 133 84 126 Z")
    s += P(skull, BONE, 4.5)
    s += P("M 44 124 L 50 130 Q 70 133 84 126 L 84 120 Q 66 126 44 124 Z", BONE2, 0)          # jaw shade
    s += EL(24.5, 122, 4, 7, BONE2, 3)                                                       # snout plate
    s += EL(24, 119.5, 1.4, 2, EBONY2, 0) + EL(24, 124.5, 1.4, 2, EBONY2, 0)
    s += P("M 56 105 Q 63 100 71 104 Q 69 111 63 112 Q 57 111 56 105 Z", EBONY2, 2.6)         # eye socket
    s += CI(63.5, 106.5, 2.4, NMVL, 0) + CI(63.5, 106.5, 1, WHITE, 0)
    s += LN("M 30 112 Q 40 106 50 104", BONED, 2)                                           # nose ridge
    s += LN("M 50 101 Q 60 95 74 99", INK, 2.6)                                              # brow
    s += LN("M 78 102 L 76 110 L 81 114", BONED, 1.8)                                        # crack
    s += LN("M 34 130 L 36 126 L 39 130 L 42 126 L 45 130", INK, 1.6)                        # teeth
    s += tusk(36, 130, TUSK_TIP[0], TUSK_TIP[1], (-34, 2), 16)                               # the near tusk, curling up
    return s

def pauldron():
    cx, cy = SH_C
    s = ""
    # shaggy ebony fur hanging below the rim
    rnd = random.Random(11)
    rim_pts = qpts((cx - 40, cy + 10), (cx - 6, cy + 26), (cx + 30, cy + 10), 11)
    for i, (bx, by) in enumerate(rim_pts):
        L = 13 + rnd.random() * 9
        lean = (bx - cx) * 0.12
        s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (bx - 6, by - 4, bx - 4 + lean * 0.5, by + L * 0.6, bx + lean, by + L,
                                                                              bx + 4 + lean * 0.5, by + L * 0.5, bx + 6, by - 4),
               EBONY if i % 2 else EBONYL, 3)
    s += P(pad_d(), CHEST, 5)
    for x, y in ((38, 136), (52, 142), (70, 142), (84, 134), (30, 126)):
        s += LN("M %d %d q 4 -6 8 0" % (x, y), CHEST2, 2.2)
    # red-ochre rim with the profane runes
    rim = "M %d %d Q %d %d %d %d" % (cx - 40, cy + 10, cx - 6, cy + 26, cx + 30, cy + 10)
    s += LN(rim, INK, 13) + LN(rim, OCHRE, 9) + LN(rim, OCHREL, 2)
    for x, y in RUNES:
        s += CI(x, y, 7.5, EBONY, 3) + rune_glyph(x, y, NMVD, 2)
    s += boar_skull()
    return BOTH(s)

def pauldron_rune(i):
    side, j = divmod(i, 2)
    if side == 1: j = 1 - j            # left outer, left inner, right inner, right outer
    x, y = RUNES[j]
    s = blur(CI(x, y, 11, NMV, 0)) + CI(x, y, 5.5, NMVD, 0) + rune_glyph(x, y, TEALL, 2.4)
    return mirror(s, 128) if side == 1 else s

# ---------------------------------------------------------------- chest: the Behemoth's totem harness
TOTEM_C = (128, 156)
def strap(x0, y0, x1, y1, w=12):
    d = "M %.1f %.1f L %.1f %.1f" % (x0, y0, x1, y1)
    s = LN(d, INK, w + 4) + LN(d, "#4e3022", w) + LN(d, "#6b4630", 2.5)
    for k in range(1, 6):
        u = k / 6.0
        s += CI(x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, 2.6, BONE, 1.6)
    return s

def bear_face(cx, cy, r):
    """the carved bear totem: a wooden disc with a bear face painted in red ochre"""
    s = CI(cx, cy, r + 4, BONE, 4)
    for i in range(10):   # bone teeth around the rim
        a = math.radians(i * 36 + 18)
        x, y = cx + math.cos(a) * (r + 6), cy + math.sin(a) * (r + 6)
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - math.sin(a) * 3, y + math.cos(a) * 3, cx + math.cos(a) * (r + 12), cy + math.sin(a) * (r + 12),
                                                          x + math.sin(a) * 3, y - math.cos(a) * 3), WHITE, 2)
    s += CI(cx, cy, r, WOOD, 4)
    for side in (-1, 1):
        s += CI(cx + side * r * 0.62, cy - r * 0.62, r * 0.28, WOOD2, 3) + CI(cx + side * r * 0.62, cy - r * 0.62, r * 0.13, OCHRE, 0)
    s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (cx - r * 0.7, cy - r * 0.15, cx, cy - r * 0.55, cx + r * 0.7, cy - r * 0.15), OCHRE, 3)
    for side in (-1, 1):
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (cx + side * r * 0.5, cy - r * 0.18, cx + side * r * 0.18, cy - r * 0.05, cx + side * r * 0.5, cy + r * 0.06), "#2a1a12", 1.5)
    s += EL(cx, cy + r * 0.32, r * 0.42, r * 0.32, WOODL, 3)
    s += EL(cx, cy + r * 0.2, r * 0.16, r * 0.1, "#2a1a12", 0)
    s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (cx - r * 0.2, cy + r * 0.45, cx, cy + r * 0.55, cx + r * 0.2, cy + r * 0.45), "#2a1a12", 1.8)
    for side in (-1, 1):   # ochre war paint stripes on the cheeks
        s += LN("M %.1f %.1f L %.1f %.1f" % (cx + side * r * 0.62, cy + r * 0.05, cx + side * r * 0.85, cy + r * 0.25), OCHRE, 2.6)
        s += LN("M %.1f %.1f L %.1f %.1f" % (cx + side * r * 0.55, cy + r * 0.28, cx + side * r * 0.76, cy + r * 0.48), OCHRE, 2.6)
    return s

def clawbert(x, y, ax, ay):
    """tiny Clawbert, a furbolg cub tied to the strap at (ax, ay), a little dizzy from being swung around"""
    s = LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (ax, ay, (ax + x) / 2, ay + 2, x, y - 10), BONED, 2.2) + CI(ax, ay, 2.6, OCHRE, 1.6)
    s += EL(x, y + 5, 7, 7.5, HONEY, 2.6)                      # body
    s += CI(x - 6, y + 11, 2.8, HONEY2, 2) + CI(x + 6, y + 11, 2.8, HONEY2, 2)
    s += CI(x - 7, y - 9, 3, HONEY, 2.4) + CI(x + 7, y - 9, 3, HONEY, 2.4)  # ears
    s += CI(x, y - 4, 8, HONEY, 2.8)                             # head
    s += EL(x, y - 1, 4, 3, HONEYL, 0)
    s += CI(x, y - 2.5, 1.3, INK, 0)
    for side in (-1, 1):                                         # dizzy swirly eyes
        s += LN("M %.1f %.1f a 1.6 1.6 0 1 1 1.6 1.6" % (x + side * 3.4 - 0.8, y - 6.2), INK, 1.2)
    s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - 3, y + 2, x, y + 6, x + 3, y + 2), OCHRE, 1.2)
    return '<g transform="translate(%.1f %.1f) scale(1.3) translate(%.1f %.1f)">%s</g>' % (x, y, -x, -y, s)

def chest():
    s = P(BODY_OUT, CHEST, 5)
    s += '<defs><clipPath id="bmbody"><path d="%s"/></clipPath></defs>' % BODY_OUT
    inner = ""
    rnd = random.Random(21)
    for i in range(38):   # shaggy chestnut fur strokes
        x, y = 62 + rnd.random() * 132, 132 + rnd.random() * 78
        inner += LN("M %.1f %.1f q %.1f 5 %.1f 9" % (x, y, rnd.choice((-3, 3)), rnd.choice((-1, 1))), CHEST2, 2)
    # a shaggy ebony ruff across the neckline
    for i in range(14):
        x = 66 + i * 9.4
        y = 120 + abs(x - 128) * -0.08 + 6
        L = 16 + (i % 3) * 4
        inner += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x - 7, y - 14, x - 5, y + L * 0.5, x, y + L, x + 5, y + L * 0.5, x + 7, y - 14),
                   EBONY if i % 2 else EBONYL, 2.6)
    s += '<g clip-path="url(#bmbody)">%s</g>' % inner
    s += strap(84, 124, 178, 214) + strap(172, 124, 78, 214)
    # a bone-buckled belt
    s += RC(60, 198, 136, 13, "#4e3022", 3, 4)
    for x in (72, 96, 160, 184): s += CI(x, 204.5, 2.6, BONE, 1.6)
    s += RC(118, 195, 20, 19, BONE, 4, 3.5) + RC(124, 200, 8, 9, "#4e3022", 2, 0)
    s += bear_face(TOTEM_C[0], TOTEM_C[1], 20)
    s += clawbert(80, 156, 94, 134)
    return s

def chest_totem_mask():
    return CI(TOTEM_C[0], TOTEM_C[1], 21, WHITE, 0)

def lightning(x0, y0, x1, y1, seed, n=6, jit=8):
    rnd = random.Random(seed)
    pts = [(x0, y0)]
    for i in range(1, n):
        u = i / float(n)
        pts.append((x0 + (x1 - x0) * u + (rnd.random() - 0.5) * jit * 2, y0 + (y1 - y0) * u + (rnd.random() - 0.5) * jit * 0.6))
    pts.append((x1, y1))
    return pts_path(pts, False)

def chest_veins():
    """Thunder Roar: blue lightning crawling through the fur"""
    bolts = [lightning(76, 136, 70, 194, 1), lightning(180, 136, 186, 194, 3), lightning(90, 186, 76, 160, 2, 3, 5),
             lightning(166, 186, 180, 160, 4, 3, 5)]
    s = ""
    for d in bolts: s += blur(LN(d, "#3a8cff", 6))
    for d in bolts: s += LN(d, "#8fd2ff", 2.6) + LN(d, WHITE, 1)
    return '<defs><clipPath id="bmveins"><path d="%s"/></clipPath></defs><g clip-path="url(#bmveins)">%s</g>' % (BODY_OUT, s)

# ---------------------------------------------------------------- cape: Bloodmane's spirit-wolf cloak
def wolf_head(x, y, sg, sc=1.35):
    """a wolf head worn as the pelt's top, looking outward (sg -1 left, 1 right)"""
    def T(dx, dy): return x + dx * sg * sc, y + dy * sc
    s = P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (T(2, -8) + T(6, -22) + T(12, -6)), WOLF2, 3)       # ear
    s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
        T(16, -6) + T(10, -16) + T(-2, -10) + T(-20, -4) + T(-24, 0) + T(-20, 4) + T(-4, 8) + T(14, 12) + T(16, -6)), WOLF, 3.5)
    s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (T(-2, -10) + T(-20, -4) + T(-6, -3)), WOLFL, 0)
    s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Z" % (T(-20, 4) + T(-8, 9) + T(10, 10) + T(-4, 6)), "#d8d4dc", 0)
    s += CI(*T(-23, -1), r=2.8, fill=INK, w=0)
    s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (T(-6, -7) + T(0, -9) + T(-2, -5)), SPIRITL, 1.6)   # eye
    s += LN("M %.1f %.1f L %.1f %.1f L %.1f %.1f" % (T(-20, 4) + T(-17, 7) + T(-14, 4)), WHITE, 1.6)          # fang
    return s

WOLF_HEADS = [(44, 150, -1), (212, 150, 1)]
def cape():
    s = "".join(P(p, WOLF, 5) for p in DRAPE_OUT) + "".join(P(p, WOLF2, 3) for p in DRAPE_IN)
    rnd = random.Random(31)
    for side in DRAPE_EDGE:
        pts = qpts(*side, n=10)
        sg = -1 if pts[0][0] < 128 else 1
        # a darker stripe down the pelt's back
        s += LN("M " + " L ".join("%.1f %.1f" % (x - sg * 9, y) for x, y in pts[2:]), WOLF2, 4)
        # shaggy fur tufts along the outer edge
        for i, (x, y) in enumerate(pts[1:]):
            L = 9 + rnd.random() * 5
            s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x, y - 6, x + sg * L * 0.6, y - 2, x + sg * L, y + 4, x + sg * L * 0.3, y + 4, x, y + 6),
                   WOLFL if i % 2 else WOLF, 2.6)
        # red-ochre bead strings
        bx, by = pts[6]
        s += LN("M %.1f %.1f L %.1f %.1f" % (bx - sg * 10, by - 4, bx - sg * 10, by + 14), BONED, 1.6)
        s += CI(bx - sg * 10, by + 6, 2.8, OCHRE, 1.6) + CI(bx - sg * 10, by + 13, 2.4, BONE, 1.6)
    for x, y, sg in WOLF_HEADS: s += wolf_head(x, y, sg)
    return s

WOLF_BODY = [(-16, -4), "Q", (-4, -9), (10, -7), "Q", (16, -9), (19, -14), "L", (21, -17), "L", (22, -25), "L", (26, -18),
             "Q", (30, -17), (34, -13), "L", (38, -11), "Q", (36, -7), (28, -7), "Q", (24, -4), (21, 0), "Q", (18, 6), (12, 6),
             "Q", (0, 3), (-8, 6), "Q", (-17, 6), (-18, 0)]
# gallop: (front leg angles, back leg angles), degrees from straight down, positive = forward
GAIT = [((55, 38), (-50, -35)), ((-12, 6), (18, 30)), ((24, 8), (-18, -4))]

def spirit_wolf(x, y, k, sg, sc=1.0):
    """a ghostly blue wolf galloping along the hem, frame k of 3 (sg -1 runs left, 1 right)"""
    y += (0, -2.5, -1)[k] * sc
    def T(dx, dy): return x + dx * sg * sc, y + dy * sc
    d, first = "", True
    for p in WOLF_BODY:
        if isinstance(p, str): d += " " + p; continue
        d += (" M" if first else "") + " %.1f %.1f" % T(*p); first = False
    body = d + " Z"
    tail = "M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (T(-15, -3) + T(-24, -10 + 2 * k) + T(-31, -6 + 3 * k))
    (f1, f2), (b1, b2) = GAIT[k]
    legs = ""
    for (ax, ay), ang, knee in (((13, 4), f1, 1), ((9, 4), f2, 1), ((-11, 3), b1, -1), ((-7, 4), b2, -1)):
        a = math.radians(ang)
        kx, ky = ax + math.sin(a) * 7, ay + math.cos(a) * 7
        a2 = a - knee * math.radians(35)
        fx, fy = kx + math.sin(a2) * 7, ky + math.cos(a2) * 7
        legs += "M %.1f %.1f L %.1f %.1f L %.1f %.1f " % (T(ax, ay) + T(kx, ky) + T(fx, fy))
    glow = "#1f6fe0"
    s = blur('<path d="%s %s %s" fill="%s" stroke="%s" stroke-width="%.1f" stroke-linejoin="round" stroke-linecap="round"/>' % (body, tail, legs, glow, glow, 6 * sc))
    s += '<path d="%s" fill="none" stroke="%s" stroke-width="%.1f" stroke-linecap="round" stroke-linejoin="round" opacity=".9"/>' % (legs, SPIRIT, 3.6 * sc)
    s += '<path d="%s" fill="none" stroke="%s" stroke-width="%.1f" stroke-linecap="round" opacity=".9"/>' % (tail, SPIRIT, 5 * sc)
    s += '<path d="%s" fill="%s" opacity=".75"/>' % (body, SPIRIT)
    s += '<path d="%s %s" fill="none" stroke="%s" stroke-width="%.1f" stroke-linejoin="round" stroke-linecap="round"/>' % (body, legs, SPIRITL, 1.8 * sc)
    s += CI(*T(27, -13), r=1.5 * sc, fill=WHITE, w=0)
    return s

def cape_wolves(k):
    s = ""
    # one wolf on each side, running down the hem, and a smaller one chasing it
    s += spirit_wolf(44, 200, k, -1, 1.05) + spirit_wolf(212, 200, k, 1, 1.05)
    s += spirit_wolf(36, 172, (k + 1) % 3, -1, 0.75) + spirit_wolf(220, 172, (k + 1) % 3, 1, 0.75)
    return s

def cape_eyes():
    s = ""
    for x, y, sg in WOLF_HEADS:
        ex, ey = x - 2.7 * sg, y - 9.5
        s += blur(CI(ex, ey, 7, SPIRIT, 0)) + CI(ex, ey, 2.4, WHITE, 0)
    return s

# ---------------------------------------------------------------- staff: the Unbound Spirit's profane totem
TOTEMS = [(-62, "bear"), (-88, "owl"), (-114, "boar")]   # (y, face) of the three carved heads
FLAME = (0, -150)
def totem_head(y, face):
    s = RC(-13, y - 12, 26, 24, WOOD if face != "owl" else WOODL, 5, 3.5)
    s += RC(-13, y + 6, 26, 6, OCHRE, 2, 2.6)
    if face == "bear":
        s += CI(-10, y - 12, 4, WOOD, 2.6) + CI(10, y - 12, 4, WOOD, 2.6)
        s += EL(0, y + 2, 6, 4, WOODL, 2.2)
    elif face == "owl":
        s += P("M -13 %.1f L -16 %.1f L -8 %.1f Z" % (y - 9, y - 19, y - 12), WOOD2, 2.4) + P("M 13 %.1f L 16 %.1f L 8 %.1f Z" % (y - 9, y - 19, y - 12), WOOD2, 2.4)
        s += P("M -3 %.1f L 0 %.1f L 3 %.1f Z" % (y - 1, y + 5, y - 1), "#e0a23a", 1.8)
    else:
        s += P("M -8 %.1f Q -14 %.1f -12 %.1f Z" % (y + 4, y - 2, y - 8), BONE, 2) + P("M 8 %.1f Q 14 %.1f 12 %.1f Z" % (y + 4, y - 2, y - 8), BONE, 2)
        s += EL(0, y + 1, 5, 3.5, OCHREL, 2.2)
    for x in (-6, 6): s += CI(x, y - 4, 3.2, EBONY2, 1.6)
    return s

def staff():
    s = RC(-5, -136, 10, 178, WOOD2, 4, 4)
    s += LN("M -2 -128 L -2 36", WOODL, 2)
    for y in (-30, -8, 14): s += RC(-7, y, 14, 7, "#4e3022", 2, 2.6)
    s += LN("M 5 -22 Q 14 -18 12 -6", BONED, 1.8) + CI(12, -4, 3, OCHRE, 1.6) + CI(11, 3, 2.6, BONE, 1.4)
    s += CI(0, 44, 6, BONE, 3)
    for y, face in TOTEMS: s += totem_head(y, face)
    # three bone claws cradling the spirit
    for dx in (-1, 1):
        s += P("M %d -130 Q %d -152 %d -176 Q %d -158 %d -128 Z" % (dx * 4, dx * 30, dx * 20, dx * 16, dx * 14), BONE, 3.5)
        s += CI(dx * 20, -176, 2.6, OCHRE, 1.8)
    s += EL(0, -129, 15, 6.5, BONE2, 3.5)
    return RHAND(s)

def flame_d(cx, cy, sc, k):
    """the spirit's flame body: a round base and three tongues licking up, swaying with frame k"""
    sway = (-2.5, 1.5, 3)[k]
    tl, tm, tr = (-13 + sway, -24 - (0, 3, 1)[k]), (1 + sway, -38 + (0, 4, -3)[k]), (13 + sway, -25 - (2, 0, 4)[k])
    pts = [(-15, 2), "Q", (-19, -10), (-12, -16), "Q", (tl[0] - 2, tl[1] + 4), tl, "Q", (-4, -16), (-5, -20), "Q", (tm[0] - 4, tm[1] + 10), tm,
           "Q", (tm[0] + 6, tm[1] + 14), (5, -20), "Q", (7, -17), tr, "Q", (tr[0] + 4, tr[1] + 10), (15, -6), "Q", (18, 2), (13, 10),
           "Q", (0, 18), (-13, 10), "Q", (-17, 6), (-15, 2)]
    d, first = "", True
    for p in pts:
        if p == "Q": d += " Q"; continue
        d += (" M" if first else "") + " %.1f %.1f" % (cx + p[0] * sc, cy + p[1] * sc); first = False
    return d + " Z"

def spirit_face(k):
    """the trapped fire spirit at the top: frame k of 3, flames licking and the face changing"""
    x, y = FLAME
    s = P(flame_d(x, y, 1.25, k), FEL, 3.5)
    s += P(flame_d(x, y + 3, 0.98, (k + 1) % 3), FIRE, 0)
    s += EL(x, y + 4, 12, 11, FIREY, 0)
    # the face: angry slanted eyes and a grin, a little different each frame
    eye_h = (3.6, 2.2, 4.2)[k]
    for sg in (-1, 1):
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x + sg * 1.5, y + 1, x + sg * 9, y + 0.5 - eye_h, x + sg * 8, y + 4), "#6a1800", 0)
        s += CI(x + sg * 6.5, y + 2, 1.2, FIREL, 0)
    mouth = ("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x - 6, y + 9, x, y + 14, x + 6, y + 9),
             "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x - 5, y + 8, x, y + 17, x + 5, y + 8, x, y + 10, x - 5, y + 8),
             "M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f" % (x - 6, y + 10, x - 2, y + 13, x + 2, y + 10, x + 6, y + 13))[k]
    s += ('<path d="%s" fill="#6a1800" stroke="#6a1800" stroke-width="2" stroke-linejoin="round"/>' % mouth) if k == 1 else LN(mouth, "#6a1800", 2.4)
    return RHAND(s)

def staff_glow():
    x, y = FLAME
    return RHAND(blur(CI(x, y - 4, 30, FIRE, 0)) + blur(CI(x, y - 2, 16, FIREY, 0)))

def staff_totem_eyes(i):
    y, face = TOTEMS[i]
    s = ""
    for x in (-6, 6):
        s += blur(CI(x, y - 4, 6, FEL, 0)) + CI(x, y - 4, 2.6, FELL, 0)
    return RHAND(s)

def hand512(x, y):
    a = math.radians(14)
    bx, by = 166 + x * math.cos(a) - y * math.sin(a), 200 + x * math.sin(a) + y * math.cos(a)
    return 2 * bx, 2 * (by + 16)

def flame_box():
    x, y = hand512(FLAME[0], FLAME[1] - 14)
    return [round(x - 18), round(y - 14), round(x + 18), round(y + 10)]

# ---------------------------------------------------------------- aura: Impaan's imp parade
def imp():
    """a cartoon fel imp, hopping with a little fireball"""
    s = ""
    s += P("M 6 10 Q 18 14 20 4 Q 22 0 26 2 Q 22 4 23 8 Q 20 20 6 16 Z", FELD, 2.4)                 # tail
    s += P("M -10 -2 Q -26 -14 -28 -2 Q -22 -4 -22 2 Q -16 0 -12 6 Z", "#6a2a6a", 2.4)             # wing
    s += P("M 10 -2 Q 26 -14 28 -2 Q 22 -4 22 2 Q 16 0 12 6 Z", "#6a2a6a", 2.4)
    s += EL(0, 10, 11, 12, FEL, 3)                                                                 # body
    s += EL(0, 13, 6, 6, FELL, 0)
    s += P("M -7 20 L -9 28 L -3 27 Z", FELD, 2.2) + P("M 7 20 L 9 28 L 3 27 Z", FELD, 2.2)       # feet
    s += P("M -11 -12 Q -16 -26 -8 -28 Q -10 -22 -6 -16 Z", BONE, 2.2)                             # horns
    s += P("M 11 -12 Q 16 -26 8 -28 Q 10 -22 6 -16 Z", BONE, 2.2)
    s += P("M -12 -10 L -24 -16 L -14 -2 Z", FEL, 2.4) + P("M 12 -10 L 24 -16 L 14 -2 Z", FEL, 2.4)  # ears
    s += EL(0, -6, 14, 12, FEL, 3)                                                                 # head
    s += EL(-5, -8, 4, 4.5, "#fff35a", 1.8) + EL(5, -8, 4, 4.5, "#fff35a", 1.8)
    s += EL(-4.5, -7.5, 1.6, 2.6, INK, 0) + EL(5.5, -7.5, 1.6, 2.6, INK, 0)
    s += LN("M -9 -14 L -2 -11 M 9 -14 L 2 -11", INK, 2)
    s += P("M -7 0 Q 0 7 7 0 Q 0 3 -7 0 Z", "#7a1d10", 1.8)
    s += P("M -4 1 L -3 4 L -2 1.6 Z M 4 1 L 3 4 L 2 1.6 Z", WHITE, 0)
    # a fireball held up in one claw
    s += LN("M 8 6 L 16 0", FELD, 4)
    s += CI(19, -5, 6.5, FEL, 2.4) + CI(19, -5, 3.5, FELL, 0)
    return '<g transform="scale(1.05)">%s</g>' % s

def imp_sprite():
    return sprite(imp(), 64)

FELC = [0.5, 1.0, 0.3]
SET = {
    "key": "blackmaw", "name": "Blackmaw Hold", "foreverDungeon": "blackmaw", "lua": "BlackmawHold", "file": "blackmaw_hold",
    "about": "Blackmaw Hold set: a furbolg hold swallowed by the Nightmare, given whole for finishing Blackmaw Hold in WoW: Forever.",
    "preview_fur": "fur_cream",
    "pieces": [
        {"id": "set_blackmaw_horns", "slot": "head", "kind": "head", "art": "blackmaw_horns", "name": "Varrox's Nightmare Horns", "rarity": 5,
         "icon": "INV_Helmet_62", "boss": "Varrox Bleakhoof", "word": "horns",
         "svg": helm(), "layers": {"gem": helm_gem(), "veins": helm_veins(), "mask": helm_mask()},
         "anim": [
             {"kind": "pulse", "key": K("blackmaw_horns", "gem"), "a": [0.25, 1.0], "speed": 2.6, "blend": "ADD"},
             {"kind": "pulse", "key": K("blackmaw_horns", "veins"), "a": [0.3, 1.0], "speed": 1.7, "blend": "ADD", "flicker": True},
             {"kind": "scroll", "sprite": "a_nebula", "mask": K("blackmaw_horns", "mask"), "scale": 120, "vx": 0, "vy": 22, "color": [0.75, 0.5, 1.0], "blend": "ADD", "alpha": 0.45},
             {"kind": "particles", "sprite": "a_wisp", "n": 4, "box": [60, 0, 452, 80], "vx": [-8, 8], "vy": [20, 40], "life": [1.6, 2.2],
              "size": [40, 56], "color": [0.7, 0.45, 1.0], "color2": [0.25, 1.0, 0.85], "sway": 6, "blend": "ADD"},
             {"kind": "glint", "sprite": "a_spark", "n": 2, "spots": tip_spots(), "size": [18, 26], "gap": [0.4, 1.2],
              "color": [0.8, 0.7, 1.0], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_blackmaw_shoulders", "slot": "shoulder", "kind": "shoulder", "art": "blackmaw_shoulders", "name": "Bonesnout's Tusked Pauldrons", "rarity": 4,
         "icon": "INV_Shoulder_12", "boss": "Bonesnout the Unbroken", "word": "shoulders",
         "svg": pauldron(), "layers": {"rune%d" % (i + 1): pauldron_rune(i) for i in range(4)},
         "anim": [
             {"kind": "pulse", "key": K("blackmaw_shoulders", "rune%d" % (i + 1)), "a": [0.05, 1.0], "speed": 2.0, "phase": -i * 0.9, "blend": "ADD"}
             for i in range(4)
         ] + [
             {"kind": "glint", "sprite": "a_spark", "n": 2, "spots": [[24, 176, 64, 216], [448, 176, 488, 216]], "size": [16, 24],
              "gap": [0.5, 1.4], "color": [1, 0.96, 0.85], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_blackmaw_chest", "slot": "chest", "kind": "chest", "art": "blackmaw_chest", "name": "Behemoth's Totem Harness", "rarity": 4,
         "icon": "INV_Chest_Leather_06", "boss": "Blackmaw Behemoth", "word": "chest",
         "svg": chest(), "layers": {"veins": chest_veins(), "mask": chest_totem_mask()},
         "anim": [
             {"kind": "pulse", "key": K("blackmaw_chest", "veins"), "a": [0.0, 1.0], "speed": 3.2, "blend": "ADD", "flicker": True},
             {"kind": "scroll", "sprite": "a_shine", "mask": K("blackmaw_chest", "mask"), "scale": 80, "vx": 45, "vy": 0, "color": [1, 0.9, 0.7], "blend": "ADD", "alpha": 0.8},
         ]},
        {"id": "set_blackmaw_cape", "slot": "back", "kind": "back", "art": "blackmaw_cape", "name": "Bloodmane's Spirit-Wolf Cloak", "rarity": 4,
         "icon": "INV_Misc_Cape_19", "boss": "Elder Shaman Bloodmane", "word": "cape",
         "svg": cape(), "layers": dict(frames(3, cape_wolves), eyes=cape_eyes()),
         "anim": [
             {"kind": "flip", "keys": [K("blackmaw_cape", "fl%d" % i) for i in range(1, 4)], "fps": 9, "blend": "ADD"},
             {"kind": "pulse", "key": K("blackmaw_cape", "eyes"), "a": [0.3, 1.0], "speed": 2.4, "blend": "ADD"},
             {"kind": "particles", "sprite": "a_spark", "n": 3, "box": [30, 300, 80, 420], "vx": [-130, -80], "vy": [-30, 30], "life": [0.35, 0.6],
              "size": [10, 16], "color": [0.6, 0.85, 1.0], "blend": "ADD", "at": "behind"},
             {"kind": "particles", "sprite": "a_spark", "n": 3, "box": [432, 300, 482, 420], "vx": [80, 130], "vy": [-30, 30], "life": [0.35, 0.6],
              "size": [10, 16], "color": [0.6, 0.85, 1.0], "blend": "ADD", "at": "behind"},
         ]},
        {"id": "set_blackmaw_staff", "slot": "main", "kind": "weapon", "art": "blackmaw_staff", "name": "Unbound Spirit's Profane Totem", "rarity": 5,
         "icon": "INV_Staff_06", "boss": "Unbound Spirit", "word": "staff",
         "svg": staff(), "layers": dict(frames(3, spirit_face), glow=staff_glow(), **{"totem%d" % (i + 1): staff_totem_eyes(i) for i in range(3)}),
         "anim": [
             {"kind": "pulse", "key": K("blackmaw_staff", "glow"), "a": [0.3, 0.9], "speed": 2.4, "blend": "ADD", "flicker": True, "at": "behind"},
             {"kind": "flip", "keys": [K("blackmaw_staff", "fl%d" % i) for i in range(1, 4)], "fps": 6},
         ] + [
             {"kind": "pulse", "key": K("blackmaw_staff", "totem%d" % (i + 1)), "a": [0.05, 1.0], "speed": 2.2, "phase": -i * 1.2, "blend": "ADD"}
             for i in range(3)
         ] + [
             {"kind": "particles", "sprite": "a_flame", "n": 4, "box": flame_box(), "vx": [-12, 12], "vy": [-60, -35], "life": [0.6, 1.0],
              "size": [14, 22], "color": [1.0, 0.6, 0.15], "color2": [0.45, 1.0, 0.2], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_blackmaw_aura", "slot": "effect", "kind": "effect", "art": "fx_blackmaw_aura", "name": "Impaan's Imp Parade", "rarity": 4,
         "icon": "Spell_Shadow_SummonImp", "boss": "Impaan the Imprisoner", "word": "aura", "glow": (0.55, 1.0, 0.35),
         "fx": {"layer": "back", "anim": "flicker"},
         "layers": {"imp": imp_sprite()},
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [0.45, 1.0, 0.25], "a": [0.2, 0.5], "speed": 1.8, "blend": "ADD", "at": "behind"},
             {"kind": "particles", "sprite": "a_flame", "n": 5, "box": [0, 260, 512, 470], "vx": [-8, 8], "vy": [-90, -50], "life": [0.8, 1.3],
              "size": [34, 50], "color": [0.55, 1.0, 0.25], "color2": [0.2, 0.6, 0.1], "blend": "ADD", "at": "behind"},
             {"kind": "particles", "sprite": "k_fx_blackmaw_aura_imp", "n": 2, "box": [40, 330, 200, 470], "vx": [30, 60], "vy": [-80, -50], "life": [0.9, 1.3],
              "size": [70, 88], "spin": [-0.4, 0.4], "sway": 12, "at": "front"},
             {"kind": "particles", "sprite": "k_fx_blackmaw_aura_imp", "n": 2, "box": [312, 330, 472, 470], "vx": [-60, -30], "vy": [-80, -50], "life": [0.9, 1.3],
              "size": [70, 88], "spin": [-0.4, 0.4], "sway": 12, "at": "behind"},
             {"kind": "glint", "sprite": "a_glow", "n": 2, "spots": [[40, 160, 140, 420], [372, 160, 472, 420]], "size": [50, 80], "gap": [0.4, 1.0],
              "color": FELC, "blend": "ADD", "at": "behind"},
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
