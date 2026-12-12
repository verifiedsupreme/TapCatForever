"""The Drowned City set (WoW: Forever's own dungeon): the storm over the risen city. I'lalai, a Gurubashi
troll city just risen from the sea off Stranglethorn, wet jade stone crusted with barnacles and kelp, naga
harpoons, a wrecked pirate ship, and a squall that builds into a full storm before Min'loth the Serpent.
Rain falls down on every piece and lightning catches the jade. Given whole for finishing the dungeon in WoW.
  python3 tools/sets/drowned_city.py            -> Art/v/k_drowned_*.tga, Art/drowned_*.tga, Sets/DrownedCity.lua
  python3 tools/set_preview.py tools/sets/drowned_city.py <out>   -> animated preview
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: storm slate, wet jade, barnacle cream, kelp green, Gurubashi gold, lightning white-yellow
SLATE, SLATE2, SLATEL = "#5d6b80", "#3d4859", "#93a3b8"
JADE, JADE2, JADEL = "#3fb08e", "#21775f", "#93e6c6"
CREAM, CREAM2 = "#f1e8cf", "#c8bb96"
KELP, KELP2, KELPL = "#62952e", "#3f6820", "#a2c95a"
GOLD, GOLD2, GOLDL = "#f4c232", "#c4861a", "#fff0a2"
BOLT, BOLTL = "#fff27a", "#ffffff"
BONE, BONE2 = "#eadfbf", "#bfae84"
SEA, SEA2, SEAL = "#3a93b4", "#22607c", "#9ad8ee"
CORAL, CORAL2, CORALL = "#f07a62", "#b94a3a", "#ffb7a2"
SAIL, SAIL2, SAILD = "#e3d3aa", "#b9a57a", "#8f7d58"
ROPE, ROPE2 = "#c99a58", "#8d6532"
WOOD, WOOD2 = "#6e4a2c", "#94683e"
STEEL, STEEL2, STEELL = "#a9b7c6", "#6f7f92", "#e2ebf4"
BLOOD, BLOODL = "#e3302a", "#ff9a86"
RAINC = [0.72, 0.86, 1.0]
BOLTC = [1.0, 0.97, 0.7]
STORMC = [0.45, 0.62, 0.95]

def A(p): return "drowned_" + p
FX = "fx_drowned_squall"

def frames(n, fn):
    return {"fl%d" % (k + 1): fn(k) for k in range(n)}

def blur(s): return '<g filter="url(#blur)">%s</g>' % s

def poly(pts):
    return "M " + " L ".join("%.1f %.1f" % p for p in pts) + " Z"

def sprite(inner, S=32):
    """a particle sprite: the drawing centred in an exact S x S box (faint corner dots fix the crop)"""
    dots = '<rect x="2" y="2" width="1" height="1" fill="#fff" opacity=".03"/><rect x="%d" y="%d" width="1" height="1" fill="#fff" opacity=".03"/>' % (1 + S, 1 + S)
    return '<g transform="translate(%.1f %.1f)">%s</g>%s' % (2 + S / 2.0, 2 + S / 2.0, inner, dots)

def hs(x, y):
    """head space -> the 512 canvas (for glint spots on the helm)"""
    return (2 * (128 + (x - 128) * 0.8), 2 * (16 + (y - 28) * 0.8))

def barnacle(x, y, r, ang=0):
    """a barnacle: a little cream cone with a dark slit on top"""
    s = '<g transform="translate(%.1f %.1f) rotate(%s)">' % (x, y, ang)
    s += P("M %.1f %.1f L %.1f %.1f Q 0 %.1f %.1f %.1f L %.1f %.1f Q 0 %.1f %.1f %.1f Z" % (
        -r, r * 0.5, -r * 0.55, -r * 0.55, -r * 0.8, r * 0.55, -r * 0.55, r, r * 0.5, r * 0.9, -r, r * 0.5), CREAM, max(1.6, r * 0.45))
    s += LN("M %.1f %.1f L %.1f %.1f" % (-r * 0.3, -r * 0.5, r * 0.3, -r * 0.5), SLATE2, max(1.2, r * 0.35))
    s += LN("M %.1f %.1f L %.1f %.1f" % (-r * 0.45, r * 0.05, -r * 0.6, r * 0.45), CREAM2, max(1, r * 0.2))
    return s + "</g>"

def kelp(d, w=5):
    """a strand of kelp: a wavy ink-outlined ribbon"""
    return LN(d, INK, w + 3.5) + LN(d, KELP, w) + LN(d, KELPL, max(1.2, w * 0.3))

def bolt_path(rnd, x0, y0, x1, y1, n=4, jag=6):
    pts = [(x0, y0)]
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    for i in range(1, n):
        t = i / float(n)
        o = rnd.uniform(-jag, jag)
        pts.append((x0 + dx * t + nx * o, y0 + dy * t + ny * o))
    pts.append((x1, y1))
    return "M " + " L ".join("%.1f %.1f" % p for p in pts)

def zap_crisp(d, w=3):
    """zap() with a faint unblurred halo, for crackles near the canvas top (a blur would be cut off flat)"""
    return LN(d, "#8fc8ff", w + 5, 0.45) + LN(d, INK, w + 1.8) + LN(d, BOLT, w) + LN(d, BOLTL, max(1, w - 1.4))

def zap(d, w=3):
    """a little crackle of lightning: a pale blue halo, a thin ink edge, white-yellow, white core"""
    return blur(LN(d, "#8fc8ff", w + 7)) + LN(d, INK, w + 1.8) + LN(d, BOLT, w) + LN(d, BOLTL, max(1, w - 1.4))

# ---------------------------------------------------------------- shared sprites (rain streak, splash, bolt)
def rain_sprite():
    """a falling rain streak, leaning a little left (the wind), with a round drop at its foot"""
    d = "M 2 -12 L -2 12"
    return sprite(LN(d, INK, 5) + LN(d, "#ffffff", 2.8))

def splash_sprite():
    """a splash crown where a drop lands"""
    s = EL(0, 9, 11, 3.5, "#ffffff", 1.8)
    for x, y, a in ((-8, -2, -30), (0, -9, 0), (8, -2, 30)):
        s += EL(x, y, 2.4, 4.2, "#ffffff", 1.6, a)
    s += P("M -6 8 Q -4 0 0 -2 Q 4 0 6 8 Z", "#ffffff", 1.6)
    return sprite(s)

# fixed bolts striking from the cloud's belly down past each side of the cat to about head height
# (aura space: the 256 canvas). Flipped in place with a blank frame between, so they flash, not spin.
BOLTS = [("M 38 44 L 27 66 L 37 69 L 21 93 L 32 95 L 16 124", "M 27 66 L 14 76 L 16 86", (36, 46)),
         ("M 218 44 L 230 63 L 220 67 L 237 90 L 226 93 L 240 120", "M 237 90 L 243 99", (220, 46))]

def bolt_layer(i):
    d, fork, (gx, gy) = BOLTS[i]
    # the cloud lit from inside where the bolt leaves it
    s = blur(EL(gx, gy - 2, 20, 9, BOLT, 0)) + blur(LN(d, BOLT, 9)) + zap(fork, 3) + zap(d, 5)
    return s

def blank_layer():
    """an empty flipbook frame (one faint pixel, so it still makes a texture)"""
    return '<rect x="128" y="40" width="1" height="1" fill="#fff" opacity=".03"/>'

# ---------------------------------------------------------------- helm: Min'loth's Serpent Mask (head space)
MASK = ("M 44 104 Q 34 54 70 34 Q 128 12 186 34 Q 222 54 212 104 Q 198 112 186 104 Q 160 96 142 104 L 128 114 "
        "L 114 104 Q 96 96 70 104 Q 58 112 44 104 Z")
# the sea serpent is drawn rising at the right, then mirrored so its head rears out at the cat's left
# (the harpoon is in the right paw)
SERP = "M 30 116 C 14 70 30 30 84 20 C 120 12 150 12 178 18 C 200 22 212 30 218 42"
SERP_TOP = "M 84 20 C 120 12 150 12 178 18 C 200 22 212 30 218 42"
HEADP, HEADR, HEADS = (218, 42), 30, 1.3

def head_pt(x, y):
    """a point of the serpent's head drawing -> head space (before the mirror)"""
    a = math.radians(HEADR)
    return (HEADP[0] + HEADS * (x * math.cos(a) - y * math.sin(a)), HEADP[1] + HEADS * (x * math.sin(a) + y * math.cos(a)))

EYE_L = (12, -6)

def serpent_head():
    """the sea serpent's head rearing out at the mask's side, jaws open, frill up"""
    s = '<g transform="translate(%d %d) rotate(%d) scale(%s)">' % (HEADP + (HEADR, HEADS))
    # the frill behind the head: three gold-tipped spines with jade webbing
    s += P("M -12 -6 L -28 -30 L -12 -22 L -10 -40 L 0 -20 L 8 -34 L 10 -12 Z", JADE, 3)
    s += LN("M -12 -10 L -24 -27 M -5 -12 L -9 -35 M 3 -12 L 7 -29", JADE2, 1.6)
    s += CI(-28, -30, 2.2, GOLD, 1.4) + CI(-10, -40, 2.2, GOLD, 1.4) + CI(8, -34, 2.2, GOLD, 1.4)
    # lower jaw, fangs, upper jaw
    s += P("M -6 8 Q 16 10 38 18 Q 30 26 8 22 Q -6 20 -8 12 Z", SEA2, 3)
    s += P("M 32 17 L 29 9 L 26 16 Z", CREAM, 1.4) + P("M 20 13 L 18 6 L 15 12 Z", CREAM, 1.4)
    s += P("M -14 -8 Q 2 -18 26 -12 Q 40 -8 46 2 Q 34 6 20 4 Q 4 6 -8 10 Q -16 4 -14 -8 Z", SEA, 3.2)
    s += P("M 40 2 L 37 11 L 34 3 Z", CREAM, 1.4) + P("M 28 4 L 25 12 L 22 4 Z", CREAM, 1.4)
    s += CI(41, -4, 1.4, INK, 0)
    s += LN("M -4 0 Q 4 -4 14 -2", SEAL, 1.6)
    s += P("M 2 -12 Q 12 -18 22 -12 Q 12 -10 2 -12 Z", SEA2, 2)
    # the glowing eye
    s += EL(EYE_L[0], EYE_L[1], 6, 4.4, GOLDL, 2.2, -10) + EL(EYE_L[0] + 0.5, EYE_L[1], 1.5, 3.4, INK, 0)
    return s + "</g>"

def serpent_back():
    return LN(SERP, INK, 24) + LN(SERP, SEA, 17) + LN("M 24 100 C 14 70 28 36 76 26", SEAL, 3)

def serpent_front():
    s = LN(SERP_TOP, INK, 24) + LN(SERP_TOP, SEA, 17)
    # the cream belly along its underside, scale chevrons, a jade dorsal fin
    s += LN("M 88 26 C 120 19 150 19 176 25 C 194 29 204 35 210 44", CREAM, 4)
    for i in range(7):
        x = 96 + i * 17
        y = 16.5 + (i * 1.4 if i > 4 else 0)
        s += LN("M %.1f %.1f L %.1f %.1f L %.1f %.1f" % (x - 4, y - 5, x + 1, y, x - 4, y + 5), SEA2, 2.2)
    fin = "M 100 14 L 110 4 L 116 13 L 128 3 L 134 12 L 148 4 L 152 13 Z"
    s += P(fin, JADE, 3)
    return s + serpent_head()

SERP_EYE = (256 - head_pt(*EYE_L)[0], head_pt(*EYE_L)[1])

def helm():
    clip = '<defs><clipPath id="drmask"><path d="%s"/></clipPath></defs>' % MASK
    s = clip
    s += mirror(serpent_back(), 128)
    s += P(MASK, JADE, 5)
    # carved stone: darker lower half, cracks, a lit upper rim
    inner = (P("M 0 74 Q 128 60 256 74 L 256 140 L 0 140 Z", JADE2, 0)
             + LN("M 60 48 L 72 60 L 66 72", JADE2, 2.4) + LN("M 196 56 L 186 66 L 192 78", JADE2, 2.4))
    s += '<g clip-path="url(#drmask)">%s</g>' % inner + P(MASK, "none", 5)
    s += LN("M 146 30 Q 176 34 196 50", JADEL, 4.5)
    # the tiki face: heavy brows, glaring gold-inlaid eyes, a broad nose
    for sg in (-1, 1):
        cx = 128 + sg * 38
        brow = "M %d 50 Q %d 40 %d 52 L %d 58 Q %d 48 %d 58 Z" % (cx - sg * 26, cx, cx + sg * 22, cx + sg * 20, cx, cx - sg * 24)
        s += P(brow, JADE2, 3.5)
        s += EL(cx, 66, 17, 9, INK, 0) + EL(cx, 66, 15, 7, GOLD, 2.4) + EL(cx, 66, 6, 6, INK, 0) + CI(cx - 2, 64, 1.8, GOLDL, 0)
    s += P("M 118 56 Q 128 52 138 56 L 144 86 Q 128 92 112 86 Z", JADE, 3.5)
    s += CI(120, 84, 3, JADE2, 0) + CI(136, 84, 3, JADE2, 0)
    # the grinning mouth: a Gurubashi gold band with cream teeth along the mask's lower edge
    band = "M 52 98 Q 90 86 114 96 L 128 106 L 142 96 Q 166 86 204 98 L 204 104 Q 166 92 142 102 L 128 112 L 114 102 Q 90 92 52 104 Z"
    s += P(band, GOLD, 3.5)
    for i in range(6):
        for sg in (-1, 1):
            x = 128 + sg * (24 + i * 13)
            y = 95 - i * 0.3 + (2.5 if i == 0 else 0)
            s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - 4, y, x, y + 7, x + 4, y), CREAM, 1.6)
    # tusks curling up at both cheeks
    tusk = "M 56 100 Q 30 104 26 78 Q 36 92 52 92 Z"
    s += P(tusk, CREAM, 3.5) + mirror(P(tusk, CREAM, 3.5), 128)
    # gold ear-studs, barnacles crusting the mask, a strand of kelp hanging off the right tusk
    for x in (52, 204): s += CI(x, 74, 5.5, GOLD, 3) + CI(x - 1.5, 72.5, 1.6, GOLDL, 0)
    for x, y, r, a in ((176, 36, 5.5, 20), (164, 32, 3.8, 10), (72, 42, 5, -25), (60, 52, 3.6, -30), (106, 28, 3.4, -5)):
        s += barnacle(x, y, r, a)
    s += kelp("M 224 84 Q 232 98 224 110 Q 216 122 226 134", 4.5)
    s += mirror(serpent_front(), 128)
    return HEAD(s)

def helm_flash():
    """lightning catching the mask: white-yellow light along its upper edges and the serpent's back"""
    return HEAD(blur(LN("M 50 90 Q 36 50 70 36 Q 128 14 186 36 Q 220 52 208 96", BOLT, 8))
                + LN("M 54 82 Q 44 52 72 40 Q 112 24 150 24", BOLTL, 3) + mirror(LN("M 96 12 C 130 6 160 7 190 15", BOLTL, 3), 128))

def helm_eye():
    x, y = SERP_EYE
    return HEAD(blur(CI(x, y, 11, GOLD, 0)) + CI(x, y, 3.5, BOLTL, 0))

# ---------------------------------------------------------------- shoulders: Deathless Coral Pauldrons (body space)
def skull_dome():
    cx, cy = SH_C
    return "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (
        cx + 24, cy + 6, cx + 26, cy - 28, cx - 6, cy - 28, cx - 38, cy - 26, cx - 36, cy + 8, cx - 6, cy + 18, cx + 24, cy + 6)

SOCKETS = [(-20, -4), (2, -4)]
# the skull is drawn a size smaller than the plate it sits on (shrunk toward its jaw), so more of the
# coral and barnacle crust shows round it: an overgrown wreck more than a plain skull pauldron
SKULL_S = 0.85

def skull_tf(s):
    px, py = SH_C[0] - 6, SH_C[1] + 14
    return '<g transform="translate(%d %d) scale(%s) translate(%d %d)">%s</g>' % (px, py, SKULL_S, -px, -py, s)

def pauldron():
    cx, cy = SH_C
    s = ""
    # coral branches growing out of the skull
    def branch(x, y, pts, col):
        d = "M %.1f %.1f " % (x, y) + " ".join("L %.1f %.1f" % (x + a, y + b) for a, b in pts)
        return LN(d, INK, 10) + LN(d, col, 6)
    s += branch(cx - 26, cy - 18, [(-10, -16), (-8, -30)], CORAL) + branch(cx - 34, cy - 30, [(-10, -6)], CORAL)
    s += branch(cx - 8, cy - 24, [(-2, -16), (6, -26)], CORAL) + branch(cx - 9, cy - 38, [(-8, -6)], CORAL)
    for x, y in ((cx - 34, cy - 49), (cx - 45, cy - 37), (cx - 2, cy - 51), (cx - 17, cy - 45)):
        s += CI(x, y, 4, CORALL, 2.4)
    # a jade-stone plate under the skull, gold trim
    plate = "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 30, cy + 4, cx + 26, cy + 26, cx - 6, cy + 28,
        cx - 40, cy + 26, cx - 44, cy + 2, cx - 6, cy + 14, cx + 30, cy + 4)
    s += P(plate, JADE2, 4.5)
    rim = "M %d %d Q %d %d %d %d" % (cx - 42, cy + 16, cx - 6, cy + 34, cx + 28, cy + 18)
    s += LN(rim, INK, 9) + LN(rim, GOLD, 5) + LN(rim, GOLDL, 1.8)
    # more crust on the plate's outer edge: a coral sprig and barnacles
    s += branch(cx - 40, cy + 2, [(-10, -10), (-12, -22)], CORAL) + CI(cx - 52, cy - 21, 3.6, CORALL, 2.2)
    for x, y, r, a in ((cx - 42, cy + 8, 4.6, -40), (cx - 16, cy + 24, 3.8, 0), (cx + 4, cy + 25, 3.4, 15), (cx + 26, cy + 12, 3.8, 30)):
        s += barnacle(x, y, r, a)
    # the skull
    dome = skull_dome()
    sk = P(dome, BONE, 4.5)
    sk += '<defs><clipPath id="drskull"><path d="%s"/></clipPath></defs>' % dome
    sk += '<g clip-path="url(#drskull)">%s</g>' % P("M %d %d Q %d %d %d %d L %d %d L %d %d Z" % (
        cx - 40, cy + 2, cx - 6, cy + 16, cx + 28, cy + 2, cx + 28, cy + 30, cx - 40, cy + 30), BONE2, 0)
    sk += P(dome, "none", 4.5)
    sk += LN("M %d %d Q %d %d %d %d" % (cx - 26, cy - 22, cx - 12, cy - 26, cx + 6, cy - 24), "#fff8e2", 3)
    # eye sockets, a nose hole and a crack
    for dx, dy in SOCKETS:
        sk += EL(cx + dx, cy + dy, 8, 7, INK, 0) + EL(cx + dx, cy + dy, 8, 7, "#2a1418", 2)
    sk += P("M %d %d L %d %d L %d %d Z" % (cx - 9, cy + 4, cx - 12, cy + 10, cx - 6, cy + 10), INK, 1.4)
    sk += LN("M %d %d L %d %d L %d %d" % (cx + 14, cy - 22, cx + 8, cy - 15, cx + 13, cy - 10), BONE2, 2)
    # teeth along the bottom of the skull
    for i in range(5):
        x = cx - 24 + i * 7
        sk += RC(x, cy + 11 - abs(i - 2) * 0.6, 6, 7, "#fffaea", 1.5, 1.6)
    # barnacles crusting the skull's crown
    for x, y, r, a in ((cx + 14, cy - 18, 5.5, 20), (cx + 20, cy - 8, 4.6, 30), (cx - 34, cy - 10, 4.8, -30), (cx - 22, cy - 22, 3.8, -15)):
        sk += barnacle(x, y, r, a)
    s += skull_tf(sk)
    # barnacles on the plate, kelp hanging off it
    for x, y, r, a in ((cx - 30, cy + 22, 4.4, -10), (cx + 18, cy + 22, 4, 10)):
        s += barnacle(x, y, r, a)
    s += kelp("M %d %d Q %d %d %d %d Q %d %d %d %d" % (cx - 40, cy + 14, cx - 48, cy + 26, cx - 42, cy + 34, cx - 36, cy + 42, cx - 44, cy + 50), 4)
    return BOTH(s)

def pauldron_eyes():
    cx, cy = SH_C
    s = ""
    for dx, dy in SOCKETS:
        s += blur(EL(cx + dx, cy + dy, 9, 8, BLOOD, 0)) + CI(cx + dx, cy + dy + 1, 2.8, BLOODL, 0)
    return BOTH(skull_tf(s))

# ---------------------------------------------------------------- chest: Zul'Alai's Barnacled Breastplate (body space)
RUNE = (128, 168)

def oath_rune(col, w):
    """the Undying Oath: a troll glyph, an eye in a ring with a hook through it"""
    x, y = RUNE
    return (LN("M %d %d Q %d %d %d %d Q %d %d %d %d" % (x - 12, y, x, y - 10, x + 12, y, x, y + 10, x - 12, y), col, w)
            + LN("M %d %d L %d %d Q %d %d %d %d" % (x, y - 16, x, y + 12, x, y + 18, x - 6, y + 16), col, w)
            + LN("M %d %d L %d %d M %d %d L %d %d" % (x - 16, y - 10, x - 10, y - 6, x + 16, y - 10, x + 10, y - 6), col, w * 0.8))

def chest():
    s = P(BODY_OUT, JADE, 5)
    plates = ""
    # gold plates over jade: a collar, side plates, the central medallion plate
    plates += P("M 60 112 Q 128 140 196 112 L 196 134 Q 128 158 60 134 Z", GOLD, 3.5)
    plates += LN("M 66 128 Q 128 152 190 128", GOLDL, 2)
    plates += P("M 52 160 L 92 168 L 90 216 L 52 216 Z", JADE2, 3)
    plates += P("M 204 160 L 164 168 L 166 216 L 204 216 Z", JADE2, 3)
    plates += LN("M 60 174 L 86 178 M 60 192 L 86 194 M 196 174 L 170 178 M 196 192 L 170 194", JADEL, 2)
    s += '<defs><clipPath id="drbody"><path d="%s"/></clipPath></defs><g clip-path="url(#drbody)">%s</g>' % (BODY_OUT, plates)
    s += P(BODY_OUT, "none", 5)
    # collar studs
    for i in range(7):
        t = (i + 0.5) / 7
        x = 64 + 128 * t
        y = 123 + math.sin(t * math.pi) * 12
        s += CI(x, y, 2.6, GOLD2, 1.4)
    # the medallion with the Undying Oath rune
    x, y = RUNE
    s += CI(x, y, 22, GOLD, 4) + CI(x, y, 16, SLATE2, 3)
    s += oath_rune("#8c2420", 3)
    # gold belt
    s += RC(58, 200, 140, 12, GOLD2, 4, 4) + LN("M 64 205 L 192 205", GOLDL, 1.8)
    # barnacles crusting the lower left and the right shoulder
    for bx, by, r, a in ((70, 150, 5.5, -10), (80, 160, 4.2, 10), (64, 168, 4.5, -25), (78, 186, 5, 5), (68, 196, 3.6, -10),
                         (178, 140, 4.4, 20), (186, 150, 3.6, 30), (150, 196, 3.8, 0)):
        s += barnacle(bx, by, r, a)
    # kelp hanging off the collar and the belt
    s += kelp("M 172 128 Q 182 146 174 162 Q 168 176 178 190", 4.5)
    s += kelp("M 102 206 Q 96 216 104 226", 4)
    s += kelp("M 150 206 Q 158 216 150 228", 4)
    return s

def chest_mask():
    return P(BODY_OUT, "#ffffff", 0)

def chest_rune():
    x, y = RUNE
    return blur(CI(x, y, 16, BLOOD, 0)) + oath_rune(BLOODL, 3.2)

def drip_sprite():
    """a water drop"""
    return sprite(P("M 0 -9 Q 7 2 6 5 Q 4 10 0 10 Q -4 10 -6 5 Q -7 2 0 -9 Z", "#ffffff", 2.2) + EL(-2, 3, 1.4, 2.4, "#ffffff", 0), 24)

# ---------------------------------------------------------------- cape: Dreadrise's Shipwreck Sail (side drapes)
LANTERN = (34, 220)

def cape():
    s = "".join(P(p, SAIL, 5) for p in DRAPE_OUT) + "".join(P(p, SAIL2, 3) for p in DRAPE_IN)
    for i, p in enumerate(DRAPE_OUT):
        sg = -1 if i == 0 else 1
        cid = "drsail%d" % i
        inner = ""
        # a faded red stripe, waterlogged darker hem, a stitched patch
        x0 = 128 + sg * 128
        inner += P("M %d 150 L %d 150 L %d 168 L %d 168 Z" % (x0, 128, 128, x0), "#b8564a", 0)
        inner += P("M 0 192 L 256 192 L 256 230 L 0 230 Z", SAIL2, 0)
        px = 128 + sg * 80
        inner += RC(px - 8, 172, 16, 14, SAILD, 1, 2) + LN("M %d 174 L %d 184 M %d 174 L %d 184" % (px - 5, px - 5, px + 5, px + 5), SAIL, 1.4)
        s += '<defs><clipPath id="%s"><path d="%s"/></clipPath></defs><g clip-path="url(#%s)">%s</g>' % (cid, p, cid, inner) + P(p, "none", 5)
        # a torn hole with the storm showing through
        hx, hy = 128 + sg * 76, 152
        s += P("M %d %d L %d %d L %d %d L %d %d L %d %d Z" % (hx - 5, hy - 6, hx + 4, hy - 8, hx + 7, hy + 1, hx + 1, hy + 9, hx - 6, hy + 4), SLATE2, 2.4)
        # rope lacing down the inner edge
        for k, (x, y) in enumerate(qpts((128 + sg * 52, 112), (128 + sg * 38, 150), (128 + sg * 66, 206), 6)[1:]):
            s += CI(x, y, 3, SAILD, 1.6)
            s += LN("M %.1f %.1f L %.1f %.1f" % (x, y, x + sg * 8, y + 6), ROPE2, 3.2) + LN("M %.1f %.1f L %.1f %.1f" % (x, y, x + sg * 8, y + 6), ROPE, 1.6)
        # a rope binding the drape at the shoulder
        rx, ry = 128 + sg * 50, 114
        s += LN("M %d %d L %d %d" % (rx - 10, ry - 2, rx + 10, ry + 4), INK, 7) + LN("M %d %d L %d %d" % (rx - 10, ry - 2, rx + 10, ry + 4), ROPE, 4)
    # the cracked lantern hanging off the left drape on a short rope
    x, y = LANTERN
    s += LN("M %d %d Q %d %d %d %d" % (x + 6, y - 26, x + 2, y - 20, x, y - 13), ROPE2, 3)
    s += P("M %d %d L %d %d L %d %d L %d %d Z" % (x - 6, y - 12, x + 6, y - 12, x + 9, y - 8, x - 9, y - 8), GOLD2, 2.4)
    s += RC(x - 8, y - 8, 16, 18, "#ffd36a", 2, 3)
    s += LN("M %d %d L %d %d M %d %d L %d %d" % (x - 3, y - 8, x - 3, y + 10, x + 3, y - 8, x + 3, y + 10), GOLD2, 2)
    s += LN("M %d %d L %d %d L %d %d" % (x - 7, y - 3, x - 2, y + 2, x - 5, y + 7), "#fffbe8", 1.4)
    s += P("M %d %d L %d %d L %d %d L %d %d Z" % (x - 9, y + 10, x + 9, y + 10, x + 6, y + 14, x - 6, y + 14), GOLD2, 2.4)
    s += CI(x, y - 15, 2.4, GOLD, 1.6)
    return s

def cape_flap(k):
    """the sail snapping in the wind: its outer edge billows out and back, torn strips stream off the hem"""
    rnd = random.Random(40 + k)
    b = (6, 13, 9)[k]
    s = ""
    for side in DRAPE_EDGE:
        pts = qpts(*side, n=8)
        sg = -1 if pts[0][0] < 128 else 1
        p0, p1 = pts[1], pts[7]
        mid = ((p0[0] + p1[0]) / 2 + sg * b * 2.2, (p0[1] + p1[1]) / 2 + 4)
        back = " ".join("L %.1f %.1f" % q for q in reversed(pts[1:7]))
        lobe = "M %.1f %.1f Q %.1f %.1f %.1f %.1f %s Z" % (p0 + mid + p1 + (back,))
        cid = "drlobe%d" % (0 if sg < 0 else 1)
        s += '<defs><clipPath id="%s"><path d="%s"/></clipPath></defs>' % (cid, lobe)
        s += P(lobe, SAIL, 0)
        s += '<g clip-path="url(#%s)">%s</g>' % (cid, P("M 0 150 L 256 150 L 256 168 L 0 168 Z", "#b8564a", 0)
                                                 + P("M 0 192 L 256 192 L 256 240 L 0 240 Z", SAIL2, 0))
        s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (p0 + mid + p1), INK, 4.5)
        # a fold line in the billowing cloth
        f0 = qpts(p0, mid, p1, 4)[2]
        s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (p0[0], p0[1] + 10, f0[0] - sg * 4, f0[1], p1[0], p1[1] - 8), SAILD, 1.8)
        # torn strips streaming off the hem
        for j, (x, y) in enumerate((pts[7], pts[8])):
            L = 26 - j * 6 + rnd.uniform(-2, 2)
            w = 4.5
            ang = math.radians(25 + k * 12 + j * 10)
            tx, ty = x + sg * math.cos(ang) * L, y + math.sin(ang) * L
            cx, cy = x + sg * L * 0.5, y + L * 0.5 + (k - 1) * 5
            strip = "M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
                x, y - w, cx, cy - w, tx, ty - w, tx - sg * 3, ty + 1, tx, ty + w, cx, cy + w, x, y + w)
            s += P(strip, SAIL2 if j else SAIL, 2.8)
    return s

def cape_lantern():
    x, y = LANTERN
    return blur(CI(x, y + 1, 14, "#ffb347", 0)) + RC(x - 5, y - 6, 10, 14, "#fff4c0", 2, 0)

# ---------------------------------------------------------------- weapon: Var'Taka's Storm Harpoon (right paw)
TIP = (0, -206)

def harpoon():
    s = ""
    # the shaft: dark driftwood with gold rings and a naga grip wrap
    s += P("M -5 36 L -5 -150 L 5 -150 L 5 36 Z", WOOD, 4)
    s += LN("M -1 30 L -1 -146", WOOD2, 2)
    for y in (24, -18, -128):
        s += RC(-8, y, 16, 7, GOLD, 2, 3)
    for j in range(4): s += LN("M -6 %d L 6 %d" % (6 - j * 5, 2 - j * 5), JADE2, 3.4)
    # the coiled rope wound round the shaft, with a loose loop hanging off it
    for j in range(5):
        y = -96 + j * 7
        s += EL(0, y, 11, 4.2, ROPE, 2.6)
    s += LN("M 10 -66 Q 34 -52 26 -28 Q 18 -10 30 6", INK, 6.5) + LN("M 10 -66 Q 34 -52 26 -28 Q 18 -10 30 6", ROPE, 3.5)
    s += CI(30, 8, 3.5, ROPE2, 2.4)
    # the barbed head: slate steel with two swept-back barbs and a gold collar
    head = "M 0 -212 L 11 -186 L 7 -184 L 9 -170 L 22 -160 L 8 -164 L 8 -152 L -8 -152 L -8 -164 L -22 -160 L -9 -170 L -7 -184 L -11 -186 Z"
    s += P(head, STEEL, 5)
    s += P("M 0 -208 L 6 -188 L 0 -184 Z", STEELL, 0)
    s += LN("M 0 -204 L 0 -156", STEEL2, 2)
    s += RC(-10, -156, 20, 10, GOLD, 2, 3.5) + CI(0, -151, 2.6, JADE, 1.6)
    # a naga fin-blade at the collar
    fin = "M -9 -150 Q -26 -146 -30 -128 Q -20 -136 -9 -136 Z"
    s += P(fin, JADE, 3) + mirror(P(fin, JADE, 3), 0)
    return RHAND(s)

def harpoon_glow():
    x, y = TIP
    # a small spark at the very point, so the barbed steel head still shows under it. A radial gradient,
    # not a blur: the point is at the top of the canvas and a blur would be cut off flat there
    g = ('<defs><radialGradient id="drtip"><stop offset="0" stop-color="#ffffff"/><stop offset=".35" stop-color="#e6f4ff"/>'
         '<stop offset=".6" stop-color="#9fd4ff" stop-opacity=".55"/><stop offset="1" stop-color="#9fd4ff" stop-opacity="0"/></radialGradient></defs>')
    return RHAND(g + '<circle cx="%d" cy="%d" r="11" fill="url(#drtip)"/>' % (x, y - 2))

def harpoon_zap(k):
    rnd = random.Random(90 + k)
    x, y = TIP
    s = ""
    # crackles forking out sideways from the very point (off the steel, so the barbed head still reads;
    # not straight up, the point is near the top of the canvas)
    for j in range(2):
        a = math.radians((-1 if (j + k) % 2 else 1) * rnd.uniform(70, 110))
        L = rnd.uniform(16, 22)
        ex, ey = x + math.sin(a) * L, y - 2 - math.cos(a) * L
        s += zap_crisp(bolt_path(rnd, x, y - 2, ex, ey, n=4, jag=5), 2.2)
    # sparks jumping off the barb tips, outward
    for sg in (-1, 1):
        if (k + (sg > 0)) % 3 == 2: continue
        L = rnd.uniform(10, 15)
        s += zap_crisp(bolt_path(rnd, sg * 23, -159, sg * (23 + L), -159 + rnd.uniform(-4, 8), n=3, jag=3), 1.8)
    return RHAND(s)

# ---------------------------------------------------------------- aura: Primeval Squall
# one continuous lumpy band: the centre puff joins the two inner ones (no lone round puffs: they read as bubbles)
CLOUD_PUFFS = [(18, 30, 20), (44, 22, 24), (74, 14, 22), (104, 10, 20), (128, 16, 24), (152, 10, 20), (182, 14, 22), (212, 22, 24), (238, 30, 20)]
CLOUD_LIT = [(44, 22, 24), (74, 14, 22), (182, 14, 22), (212, 22, 24)]   # the outer puffs catch a highlight

def cloud_shape(col, w):
    s = ""
    for x, y, r in CLOUD_PUFFS:
        s += CI(x, y, r, col, w)
    s += P("M 4 32 L 252 32 L 252 44 Q 128 50 4 44 Z", col, 0)
    return s

def cloud():
    """the storm cloud band behind the head: dark slate puffs with a darker belly"""
    s = cloud_shape(SLATE, 5) + cloud_shape(SLATE, 0)
    s += P("M 2 36 Q 128 52 254 36 L 254 46 Q 128 58 2 46 Z", SLATE2, 0)
    for x, y, r in CLOUD_LIT:
        s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x - r * 0.6, y - r * 0.2, x - r * 0.3, y - r * 0.75, x + r * 0.3, y - r * 0.8), SLATEL, 3)
    return s

def cloud_mask():
    return cloud_shape("#ffffff", 0)

SET = {
    "key": "drowned", "name": "The Drowned City", "foreverDungeon": "drowned", "lua": "DrownedCity", "file": "drowned_city",
    "about": "The Drowned City set: the storm over a Gurubashi city risen from the sea, wet jade, barnacles and kelp, a pirate wreck and a naga harpoon, given whole for finishing The Drowned City in WoW.",
    "preview_fur": "fur_silver",
    "pieces": [
        {"id": "set_drowned_mask", "slot": "head", "kind": "head", "art": A("mask"), "name": "Min'loth's Serpent Mask", "rarity": 5,
         "icon": "INV_Misc_Head_Troll_01", "boss": "Min'loth the Serpent", "word": "mask",
         "svg": helm(), "layers": {"flash": helm_flash(), "eye": helm_eye()},
         "anim": [
             {"kind": "pulse", "key": K(A("mask"), "flash"), "a": [0.0, 0.55], "speed": 2.6, "flicker": True, "blend": "ADD"},
             {"kind": "glint", "sprite": "a_glow", "n": 1, "spots": [[220, 60, 292, 110]], "size": [160, 200], "life": 0.22, "gap": [1.4, 3.0],
              "color": BOLTC, "blend": "ADD", "alpha": 0.8, "at": "front"},
             {"kind": "pulse", "key": K(A("mask"), "eye"), "a": [0.4, 1.0], "speed": 3.0, "blend": "ADD"},
             {"kind": "glint", "sprite": "a_spark", "n": 1, "spots": [list(hs(SERP_EYE[0] - 3, SERP_EYE[1] - 3) + hs(SERP_EYE[0] + 3, SERP_EYE[1] + 3))],
              "size": [26, 36], "gap": [0.8, 1.8], "color": BOLTC, "blend": "ADD", "at": "front"},
             {"kind": "particles", "sprite": "k_" + FX + "_rain", "n": 6, "box": [90, 0, 440, 200], "vx": [-36, -20], "vy": [240, 300], "life": [0.35, 0.5],
              "size": [44, 56], "color": RAINC, "at": "front"},
         ]},
        {"id": "set_drowned_shoulders", "slot": "shoulder", "kind": "shoulder", "art": A("shoulders"), "name": "Deathless Coral Pauldrons", "rarity": 4,
         "icon": "INV_Shoulder_23", "boss": "Deathless Marrow", "word": "shoulders",
         "svg": pauldron(), "layers": {"eyes": pauldron_eyes()},
         "anim": [
             {"kind": "pulse", "key": K(A("shoulders"), "eyes"), "a": [0.2, 1.0], "speed": 2.2, "blend": "ADD"},
             {"kind": "glint", "sprite": "a_spark", "n": 2, "spots": [[140, 210, 170, 240], [342, 210, 372, 240]], "size": [16, 22],
              "gap": [0.5, 1.4], "color": [1, 1, 0.94], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_drowned_chest", "slot": "chest", "kind": "chest", "art": A("chest"), "name": "Zul'Alai's Barnacled Breastplate", "rarity": 4,
         "icon": "INV_Chest_Plate02", "boss": "Zul'Alai", "word": "breastplate",
         "svg": chest(), "layers": {"mask": chest_mask(), "rune": chest_rune(), "drip": drip_sprite()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("chest"), "mask"), "scale": 90, "vx": 8, "vy": 40, "color": [0.8, 0.95, 1.0], "blend": "ADD", "alpha": 0.6},
             {"kind": "pulse", "key": K(A("chest"), "rune"), "a": [0.1, 1.0], "speed": 1.8, "blend": "ADD"},
             {"kind": "particles", "sprite": "k_" + A("chest") + "_drip", "n": 3, "box": [140, 420, 372, 432], "vx": [0, 0], "vy": [70, 110], "life": [0.4, 0.6],
              "size": [18, 24], "color": RAINC, "at": "front"},
         ]},
        {"id": "set_drowned_cape", "slot": "back", "kind": "back", "art": A("cape"), "name": "Dreadrise's Shipwreck Sail", "rarity": 4,
         "icon": "INV_Misc_Cape_02", "boss": "Captain Dreadrise", "word": "cape",
         "svg": cape(), "layers": dict(frames(3, cape_flap), lantern=cape_lantern()),
         "anim": [
             {"kind": "flip", "keys": [K(A("cape"), "fl%d" % i) for i in range(1, 4)], "fps": 7},
             {"kind": "pulse", "key": K(A("cape"), "lantern"), "a": [0.5, 1.0], "speed": 4.0, "flicker": True, "blend": "ADD"},
             {"kind": "particles", "sprite": "k_" + FX + "_rain", "n": 4, "box": [30, 210, 150, 360], "vx": [-36, -20], "vy": [240, 300], "life": [0.35, 0.5],
              "size": [40, 52], "color": RAINC, "at": "front"},
             {"kind": "particles", "sprite": "k_" + FX + "_rain", "n": 4, "box": [362, 210, 482, 360], "vx": [-36, -20], "vy": [240, 300], "life": [0.35, 0.5],
              "size": [40, 52], "color": RAINC, "at": "front"},
         ]},
        {"id": "set_drowned_harpoon", "slot": "main", "kind": "weapon", "art": A("harpoon"), "name": "Var'Taka's Storm Harpoon", "rarity": 5,
         "icon": "INV_Spear_04", "boss": "Var'Taka", "word": "harpoon",
         "svg": harpoon(), "layers": dict(frames(3, harpoon_zap), glow=harpoon_glow()),
         "anim": [
             {"kind": "pulse", "key": K(A("harpoon"), "glow"), "a": [0.0, 0.7], "speed": 3.2, "flicker": True, "blend": "ADD"},
             {"kind": "flip", "keys": [K(A("harpoon"), "fl%d" % i) for i in range(1, 4)], "fps": 10},
             {"kind": "glint", "sprite": "a_spark", "n": 1, "spots": "piece", "size": [24, 34], "gap": [0.6, 1.4], "color": BOLTC, "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_drowned_aura", "slot": "effect", "kind": "effect", "art": FX, "name": "Primeval Squall", "rarity": 4,
         "icon": "Spell_Nature_CallStorm", "boss": "Primeval Elemental", "word": "aura", "glow": (0.55, 0.75, 0.95),
         "fx": {"layer": "back", "anim": "flicker"},
         "layers": {"cloud": cloud(), "mask": cloud_mask(), "rain": rain_sprite(), "splash": splash_sprite(),
                    "bolt1": bolt_layer(0), "bolt2": bolt_layer(1), "nobolt": blank_layer()},
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": STORMC, "a": [0.15, 0.5], "speed": 2.0, "flicker": True, "blend": "ADD", "at": "behind"},
             {"kind": "pulse", "key": K(FX, "cloud"), "a": [0.9, 1.0], "speed": 1.0, "at": "behind"},
             {"kind": "scroll", "sprite": "a_nebula", "mask": K(FX, "mask"), "scale": 140, "vx": -18, "vy": 0, "color": [0.35, 0.42, 0.55], "alpha": 0.8, "at": "behind"},
             {"kind": "flip", "keys": [K(FX, "bolt1"), K(FX, "nobolt"), K(FX, "bolt2"), K(FX, "nobolt")], "fps": 3, "at": "behind"},
             {"kind": "particles", "sprite": "k_" + FX + "_rain", "n": 8, "box": [10, 40, 500, 380], "vx": [-40, -20], "vy": [240, 300], "life": [0.35, 0.55],
              "size": [56, 68], "color": RAINC, "at": "front"},
             {"kind": "particles", "sprite": "k_" + FX + "_splash", "n": 4, "box": [90, 440, 422, 460], "vx": [-6, 6], "vy": [-30, -12], "life": [0.3, 0.45],
              "size": [30, 40], "grow": 0.5, "color": RAINC, "at": "front"},
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
