"""Wailing Caverns set (1.8.0): the Druids of the Fang, gone wrong in Naralex's Nightmare. Serpent-scale
leathers with an oily Deviate shimmer (a rainbow shine drifting over the scales), bone fangs, jade
sigils, venom that turns from green to Nightmare violet as it drips, and violet Nightmare eyes that
slowly blink awake. The whole set comes from finishing the real Wailing Caverns (its last boss).
  python3 tools/sets/wailing_caverns.py            -> Art/v/k_wc_*.tga, Art/wc_*.tga, Sets/WailingCaverns.lua
  python3 tools/set_preview.py tools/sets/wailing_caverns.py <out>   -> animated preview
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: Fang greens, jade, pale scale, Nightmare violet, leather, bone, venom
FANG, FANG_DK, JADE, SCALE_LT = "#3d8a4e", "#22472e", "#63d98f", "#9fe6b6"
VIOLET, VIOLET_LT, LEATHER, BONE, VENOM = "#7b4fc0", "#b79cf0", "#6b4a2e", "#f2e8cc", "#c4ff4a"
FANG_MID, LEATHER_DK, SCLERA, MOUTH = "#4f9f5f", "#4a321e", "#efe6ff", "#3a1f4f"
OLIVE, OLIVE_LT, MOSS = "#7d8c3c", "#b9c770", "#86c25a"
SHELL = "#6f7a34"        # the turtle shell's olive plates (with FANG_DK ones), pale SCALE_LT rims
WHITE = "#ffffff"


def blur(s, op=1): return '<g filter="url(#blur)" opacity="%s">%s</g>' % (op, s)


def clipped(cid, d, inner):
    return '<defs><clipPath id="%s"><path d="%s"/></clipPath></defs><g clip-path="url(#%s)">%s</g>' % (cid, d, cid, inner)


def sprite(inner, S=32):
    """a small particle sprite: the drawing centred in an exact S x S box (faint corner dots fix the crop)"""
    dots = ('<rect x="2" y="2" width="1" height="1" fill="#fff" opacity=".03"/>'
            '<rect x="%d" y="%d" width="1" height="1" fill="#fff" opacity=".03"/>' % (1 + S, 1 + S))
    return '<g transform="translate(%.1f %.1f)">%s</g>%s' % (2 + S / 2.0, 2 + S / 2.0, inner, dots)


def venom_drop():
    """a white drop with an ink outline: the particles tint it from venom green to Nightmare violet"""
    d = "M 0 -13 Q 3 -6 8 1 A 8.4 8.4 0 1 1 -8 1 Q -3 -6 0 -13 Z"
    return sprite(P(d, WHITE, 2.6) + EL(-3, 2, 2.2, 3.4, "#ffffff", 0, 20) + LN("M 4 7 Q 6 4 5.5 1", "#d8d8d8", 1.6))


# ---------------------------------------------------------------- shared shapes
def almond(cx, cy, rx, ry):
    return "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (cx - rx, cy, cx, cy - 2 * ry, cx + rx, cy, cx, cy + 2 * ry, cx - rx, cy)


def nm_eye(cx, cy, rx, ry, state, cid, ink=3.2, lid=FANG, crease=VIOLET_LT):
    """a Nightmare eye: 0 closed, 1 half open, 2 open, 3 open and staring (a thinner pupil, a brighter ring)"""
    alm = almond(cx, cy, rx, ry)
    s = P(alm, SCLERA, 0)
    r = ry * 0.98
    iris = CI(cx, cy, r, VIOLET, 0) + '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="%.1f"/>' % (
        cx, cy, r * 0.68, VIOLET_LT, r * (0.22 if state == 3 else 0.16))
    iris += EL(cx, cy, r * (0.13 if state == 3 else 0.24), r * 0.82, INK, 0)
    iris += CI(cx - r * 0.38, cy - r * 0.36, max(1.4, r * 0.2), WHITE, 0)
    s += clipped(cid, alm, iris)
    if state == 1:
        d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (cx - rx, cy, cx, cy - 2 * ry, cx + rx, cy, cx, cy + ry * 0.25, cx - rx, cy)
        s += clipped(cid + "l", alm, P(d, lid, ink * 0.8) + LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (cx - rx * 0.6, cy - ry * 0.55, cx, cy - ry * 0.9, cx + rx * 0.6, cy - ry * 0.55), crease, 1.8, .9))
    elif state == 0:
        s += P(alm, lid, 0)
        s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (cx - rx * 0.6, cy - ry * 0.45, cx, cy - ry * 0.85, cx + rx * 0.6, cy - ry * 0.45), crease, 1.8, .9)
        s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (cx - rx, cy, cx, cy + ry * 1.1, cx + rx, cy), INK, ink * 0.9)
        for f in (-0.45, 0, 0.45):
            x = cx + rx * f
            y = cy + ry * 0.55 * (1 - f * f * 1.2)
            s += LN("M %.1f %.1f L %.1f %.1f" % (x, y, x + f * ry * 0.4, y + ry * 0.4), INK, ink * 0.6)
    s += P(alm, "none", ink)
    return s


def tube(d, w, col=FANG, band=FANG_DK, hi=SCALE_LT, ink=7, dash=None):
    """a serpent's body along the path: ink, scales banded across it, a pale shine on the upper side"""
    s = LN(d, INK, w + ink) + LN(d, col, w)
    s += '<path d="%s" fill="none" stroke="%s" stroke-width="%.1f" stroke-dasharray="%s" stroke-linecap="butt" opacity=".75"/>' % (
        d, band, w * 0.92, dash or "2.2 %.1f" % (w * 0.62))
    s += '<g transform="translate(%.1f %.1f)">%s</g>' % (-w * 0.2, -w * 0.2, LN(d, hi, max(1.5, w * 0.2), .85))
    return s


def tube_mask(d, w):
    return LN(d, WHITE, w)


def cobra_head(x, y, ang, sc=1.0, gape=24, tongue=None, eye=VENOM, hood=False, face=1, tlen=30):
    """a serpent's head in profile, snout along +x (face=-1 mirrors it), jaws open by gape degrees,
    two bone fangs. tongue: None, "in", "out" or "flick" """
    k = 1.0 / sc
    s = ""
    if hood:
        s += P("M -22 -12 Q -30 -26 -14 -22 Q -6 -20 -4 -12 L -6 10 Q -20 18 -30 8 Q -26 0 -22 -12 Z", FANG, 3.4 * k)
        s += LN("M -20 -14 Q -24 -2 -24 6", SCALE_LT, 1.6 * k, .8)
    # lower jaw, turned open about its hinge
    jaw = '<g transform="rotate(%d -10 2)">%s%s</g>' % (gape,
        P("M -12 0 L 16 2 Q 19 6 13 8 Q 0 9 -12 7 Z", FANG_MID, 3.2 * k),
        P("M 9 2 L 11 8.5 L 13 2.4 Z", BONE, 1.8 * k))
    g = math.radians(gape)
    jx, jy = -10 + 26 * math.cos(g) - 2 * math.sin(g), 2 + 26 * math.sin(g) + 2 * math.cos(g)
    mouth = P("M -10 1 L 17 0 L %.1f %.1f Z" % (jx, jy), MOUTH, 0)
    tg = ""
    if tongue in ("out", "flick"):
        a = 14 if tongue == "out" else 4
        tx, ty = tlen, 6 + math.sin(math.radians(a)) * 10
        fork = "M 4 4 Q 18 %.1f %.1f %.1f M %.1f %.1f L %.1f %.1f M %.1f %.1f L %.1f %.1f" % (
            4 + (ty - 4) * 0.4, tx, ty, tx, ty, tx + 6, ty - (5 if tongue == "flick" else 3), tx, ty, tx + 6, ty + (2 if tongue == "flick" else 4))
        tg = LN(fork, INK, 4.6 * k) + LN(fork, "#d2508c", 2.2 * k)
    elif tongue == "in":
        fork = "M 6 4 Q 14 5 19 4 M 19 4 L 22 2 M 19 4 L 22 6"
        tg = LN(fork, INK, 4.6 * k) + LN(fork, "#d2508c", 2.2 * k)
    up = P("M -16 2 Q -18 -12 -4 -14 Q 10 -16 19 -7 Q 23 -3 20 1 L -10 3 Z", FANG, 3.4 * k)
    up += LN("M -10 -10 Q 2 -14 12 -9", SCALE_LT, 1.8 * k, .8)
    up += EL(4, -6, 4.4, 3.4, eye, 2 * k, -10) + EL(4.6, -6, 1.1, 2.8, INK, 0, -10)
    up += P("M -3 -10 Q 4 -13 11 -9", "none", 2 * k)          # brow ridge
    up += CI(16, -5, 0.9, INK, 0)                              # nostril
    up += P("M 10 0.5 L 12.4 10 L 14.6 0.8 Z", BONE, 1.8 * k) + P("M 15 0.4 L 16.4 6.5 L 18 0.2 Z", BONE, 1.6 * k)
    body = mouth + jaw + tg + up
    return '<g transform="translate(%.1f %.1f) rotate(%.1f) scale(%.2f %.2f)">%s</g>' % (x, y, ang, sc * face, sc, s + body) if face == 1 else \
           '<g transform="translate(%.1f %.1f) scale(-1 1) rotate(%.1f) scale(%.2f)">%s</g>' % (x, y, ang, sc, s + body)


def head_fang_tip(x, y, ang, sc, face=1):
    """where the long fang's tip lands (in the drawing's space) for a cobra_head"""
    a = math.radians(ang)
    lx, ly = 12.4 * sc, 10 * sc
    dx, dy = lx * math.cos(a) - ly * math.sin(a), lx * math.sin(a) + ly * math.cos(a)
    return (x + dx * face, y + dy)


def scale_rows(x0, x1, y0, y1, w=12, h=10, chevron=0.0, cols=(FANG, FANG_MID), ink=1.6, cx=128, hi=True):
    """overlapping scales pointing down; rows drawn bottom first so each row lies over the one below"""
    s = ""
    rows = list(range(int(y0), int(y1) + h, int(h * 0.78)))
    for r, y in reversed(list(enumerate(rows))):
        off = (w / 2.0) if r % 2 else 0
        x = x0 - w + off
        i = 0
        while x < x1 + w:
            yy = y - abs(x - cx) * chevron
            d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x - w / 2.0, yy - 2, x - w / 2.0, yy + h * 0.85, x, yy + h,
                                                                       x + w / 2.0, yy + h * 0.85, x + w / 2.0, yy - 2)
            s += P(d, cols[(i + r) % len(cols)], ink)
            if hi: s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x - w * 0.28, yy + 1, x - w * 0.3, yy + h * 0.55, x, yy + h * 0.72), SCALE_LT, 1.4, .75)
            x += w; i += 1
    return s


# ================================================================ 1. crown (head space)
BAND = "M 46 102 Q 128 80 210 102 L 206 74 Q 128 54 50 74 Z"
EYE_C = (128, 48)
EYE_R = (28, 15)
LID = "#4b2f7a"          # the Nightmare eye's lid: violet, so a shut eye still reads against the jade
# a cobra rises from each temple close beside the ear, and its head looks in over the ear tip toward the eye
COBRA_L = "M 58 96 C 40 92 33 74 35 56 C 36 42 40 30 48 20"
COBRA_W = 14
HEAD_L = (62, 13, 4, 1.15)  # x, y, angle, scale


def crown_cobras(mask=False):
    if mask:
        return tube_mask(COBRA_L, COBRA_W) + mirror(tube_mask(COBRA_L, COBRA_W), 128)
    one = tube(COBRA_L, COBRA_W, ink=9)
    return one + mirror(one, 128)


def crown_heads():
    x, y, a, sc = HEAD_L
    one = cobra_head(x, y, a, sc, gape=24)
    return one + mirror(one, 128)


def crown_socket():
    cx, cy = EYE_C
    s = ""
    # a jade brow crest of three scale points over the socket
    for dx, h in ((-15, 11), (0, 17), (15, 11)):
        s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (cx + dx - 9, cy - 18, cx + dx - 4, cy - 18 - h, cx + dx, cy - 20 - h,
               cx + dx + 4, cy - 18 - h, cx + dx + 9, cy - 18), JADE, 3.4)
    s += P(almond(cx, cy, EYE_R[0] + 11, EYE_R[1] + 10), JADE, 4.5)
    s += P(almond(cx, cy, EYE_R[0] + 5, EYE_R[1] + 4.5), FANG_DK, 0)
    s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (cx - 26, cy - 15, cx, cy - 28, cx + 26, cy - 15), SCALE_LT, 2.4, .85)
    return s


def crown():
    s = crown_cobras()
    s += P(BAND, FANG, 5)
    s += clipped("wcband", BAND, scale_rows(40, 216, 50, 100, w=13, h=11, chevron=-0.18))
    s += P(BAND, "none", 5)
    # a crisp bone rim along the top, a leather rim along the bottom
    s += LN("M 46 100 Q 128 78 210 100", INK, 9) + LN("M 46 100 Q 128 78 210 100", LEATHER, 5)
    s += LN("M 50 75 Q 128 55 206 75", INK, 11) + LN("M 50 75 Q 128 55 206 75", BONE, 6)
    for x in (70, 186):
        y = 89 - (abs(x - 128) - 58) * 0.1
        s += P("M %d %d L %d %d L %d %d L %d %d Z" % (x, y - 8, x + 6, y, x, y + 8, x - 6, y), JADE, 2.6) + CI(x, y, 2, VIOLET, 0)
    s += crown_socket()
    s += nm_eye(EYE_C[0], EYE_C[1], EYE_R[0], EYE_R[1], 2, "wcceye", lid=LID)
    s += crown_heads()
    return HEAD(s)


def crown_eye(k):
    return HEAD(nm_eye(EYE_C[0], EYE_C[1], EYE_R[0], EYE_R[1], (0, 1, 2, 3)[k], "wcce%d" % k, lid=LID))


def crown_scales():
    return HEAD(P(BAND, WHITE, 0) + crown_cobras(mask=True))


# ================================================================ 2. shoulders (body space)
HOOD_VIOLET = "#5b3a96"   # the hood's underside: Nightmare violet, so the pauldrons are not one more wall of green


def sh_parts():
    """the coils on the shoulder, the neck rising at the outer edge, and the flared spade hood behind the head"""
    cx, cy = SH_C
    coils = [("M %d %d Q %d %d %d %d" % (cx - 38, cy + 8, cx - 4, cy + 26, cx + 30, cy + 6), 14),
             ("M %d %d Q %d %d %d %d" % (cx - 34, cy - 3, cx - 6, cy + 14, cx + 24, cy - 5), 13),
             ("M %d %d Q %d %d %d %d" % (cx - 26, cy - 14, cx - 6, cy + 0, cx + 14, cy - 15), 12)]
    hx, hy = cx - 38, cy - 15
    neck = "M %d %d Q %d %d %d %d" % (cx - 38, cy + 8, cx - 46, cy - 2, hx, hy + 14)
    # a wide spade: pointed crown, flaring sides, narrowing into the neck
    hood = ("M %d %d C %d %d %d %d %d %d C %d %d %d %d %d %d L %d %d C %d %d %d %d %d %d C %d %d %d %d %d %d Z" % (
        hx, hy - 28, hx + 10, hy - 26, hx + 24, hy - 14, hx + 23, hy + 2, hx + 22, hy + 14, hx + 10, hy + 18, hx + 6, hy + 24,
        hx - 6, hy + 24, hx - 10, hy + 18, hx - 22, hy + 14, hx - 23, hy + 2, hx - 24, hy - 14, hx - 10, hy - 26, hx, hy - 28))
    return coils, neck, hood, (hx, hy)


SH_HEAD = (-6, -24, 38, 0.95)   # head on top of the hood (relative to the hood centre), facing out


def pauldron():
    cx, cy = SH_C
    coils, neck, hood, (hx, hy) = sh_parts()
    dome = "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 32, cy + 8, cx + 26, cy - 26, cx - 6, cy - 24,
        cx - 38, cy - 20, cx - 42, cy + 12, cx - 4, cy + 24, cx + 32, cy + 8)
    s = P(dome, FANG_DK, 5)
    for d, w in coils: s += tube(d, w, ink=8)
    s += CI(cx - 6, cy - 14, 6.5, FANG, 3.5) + CI(cx - 6, cy - 14, 2.4, FANG_DK, 0)      # the coil's centre
    s += tube(neck, 13, ink=8)
    # the hood: green on its back (the rim), violet on the face with pale ribs and two eye-spots
    s += P(hood, FANG, 5)
    face = ("M %d %d C %d %d %d %d %d %d C %d %d %d %d %d %d L %d %d C %d %d %d %d %d %d C %d %d %d %d %d %d Z" % (
        hx, hy - 22, hx + 8, hy - 20, hx + 18, hy - 11, hx + 17, hy + 2, hx + 16, hy + 11, hx + 7, hy + 15, hx + 4, hy + 20,
        hx - 4, hy + 20, hx - 7, hy + 15, hx - 16, hy + 11, hx - 17, hy + 2, hx - 18, hy - 11, hx - 8, hy - 20, hx, hy - 22))
    ribs = ""
    for k in (-2, -1, 1, 2):
        ribs += LN("M %d %d Q %d %d %d %d" % (hx + k * 2, hy + 16, hx + k * 6, hy, hx + k * 8, hy - 16), VIOLET, 2, .9)
    s += P(face, HOOD_VIOLET, 2.4) + clipped("wcshood", face, ribs + LN("M %d %d L %d %d" % (hx, hy + 20, hx, hy - 20), VIOLET, 2.4, .9))
    for sx in (-1, 1):
        ex, ey = hx + sx * 9, hy + 1
        s += EL(ex, ey, 5.2, 5.8, BONE, 2.2) + EL(ex, ey, 3.4, 4, VIOLET_LT, 0) + CI(ex, ey, 1.6, INK, 0)
    return s


def sh_head(tongue):
    _, _, _, (hx, hy) = sh_parts()
    dx, dy, a, sc = SH_HEAD
    return cobra_head(hx + dx, hy + dy, a, sc, gape=28, tongue=tongue, face=-1, tlen=23)


def shoulders():
    return BOTH(pauldron() + sh_head(None))


def sh_tongue(k):
    return BOTH(sh_head(("in", "out", "flick")[k]))


def sh_hood_mask():
    coils, neck, hood, _ = sh_parts()
    return BOTH("".join(tube_mask(d, w) for d, w in coils) + tube_mask(neck, 13))


def sh_fang_tip():
    _, _, _, (hx, hy) = sh_parts()
    dx, dy, a, sc = SH_HEAD
    return head_fang_tip(hx + dx, hy + dy, a, sc, face=-1)


# ================================================================ 3. jerkin (body space)
PANEL = "M 90 120 Q 128 132 166 120 L 174 214 L 82 214 Z"
CORD = ((82, 128), (128, 156), (174, 128))   # the fang necklace: a cord arc the sigil hangs from
SIGIL_C = (128, 158)                          # at the sternum, above the paws
JERKIN, JERKIN_DK = "#4a3220", "#33221a"      # darker than chocolate fur, so the jerkin's outline shows


def sigil(cx, cy, eye_state=2):
    """the Fang sigil: a jade serpent's head seen from the front, broad brows, a wedge snout, two fangs"""
    head = ("M %d %d Q %d %d %d %d Q %d %d %d %d L %d %d Q %d %d %d %d L %d %d Q %d %d %d %d Q %d %d %d %d Z" % (
        cx, cy - 14, cx + 14, cy - 15, cx + 19, cy - 8, cx + 21, cy + 1, cx + 13, cy + 7, cx + 6, cy + 18,
        cx, cy + 22, cx - 6, cy + 18, cx - 13, cy + 7, cx - 21, cy + 1, cx - 19, cy - 8, cx - 14, cy - 15, cx, cy - 14))
    s = P(head, JADE, 4)
    s += P("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx - 13, cy - 9, cx, cy - 15, cx + 13, cy - 9, cx, cy - 6, cx - 13, cy - 9), SCALE_LT, 0)
    s += LN("M %d %d Q %d %d %d %d" % (cx - 9, cy + 9, cx, cy + 6, cx + 9, cy + 9), FANG_DK, 1.8, .8)     # the snout's ridge
    s += CI(cx - 3, cy + 14, 1.1, INK, 0) + CI(cx + 3, cy + 14, 1.1, INK, 0)                          # nostrils
    s += nm_eye(cx, cy - 1, 10, 5.2, eye_state, "wcsig", ink=2.4, lid=LID)
    for sx in (-1, 1):   # two fangs from the upper jaw, either side of the snout
        s += P("M %d %d Q %d %d %d %d L %d %d Z" % (cx + sx * 9, cy + 13, cx + sx * 9, cy + 22, cx + sx * 7, cy + 28, cx + sx * 5, cy + 16), BONE, 2.2)
    return s


def fang_pts():
    """six bone fangs on the cord, three each side of the sigil, the inner ones longest"""
    p0, p1, p2 = CORD
    out = []
    for i, t in enumerate((0.05, 0.13, 0.21, 0.79, 0.87, 0.95)):
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        out.append((x, y, 0.75 + 0.1 * (i if i < 3 else 5 - i)))
    return out


def jerkin():
    s = P(BODY_OUT, JERKIN, 5)
    # a bone-stitched edge just inside the outline
    edge = '<path d="%s" fill="none" stroke="%s" stroke-width="5"/>' % (BODY_OUT, FANG_DK)
    edge += '<path d="%s" fill="none" stroke="%s" stroke-width="1.6" stroke-dasharray="4 4" transform="translate(0 0)"/>' % (BODY_OUT, BONE)
    s += clipped("wcbody", BODY_OUT, LN("M 70 130 Q 64 170 66 214", JERKIN_DK, 6, .6) + LN("M 186 130 Q 192 170 190 214", JERKIN_DK, 6, .6)
                 + '<g transform="translate(128 165) scale(.95) translate(-128 -165)">%s</g>' % edge)
    s += P(PANEL, FANG, 4)
    s += clipped("wcpanel", PANEL, scale_rows(80, 176, 112, 214, w=13, h=11, chevron=0.32))
    s += P(PANEL, "none", 4)
    # sinew lacing up the seams between the scales and the leather sides
    for sx, (xa, xb) in ((-1, (90, 82)), (1, (166, 174))):
        for j in range(7):
            t = (j + 0.5) / 7.0
            y = 128 + t * 80
            x = xa + (xb - xa) * t
            d = "M %.1f %.1f L %.1f %.1f" % (x - 5, y - 3, x + 5, y + 3)
            e = "M %.1f %.1f L %.1f %.1f" % (x - 5, y + 3, x + 5, y - 3)
            s += LN(d, INK, 4) + LN(e, INK, 4) + LN(d, "#d9c9a0", 1.8) + LN(e, "#d9c9a0", 1.8)
    # belt
    s += clipped("wcbody2", BODY_OUT, RC(50, 204, 156, 12, JERKIN_DK, 3, 4))
    # necklace of bone fangs with the jade Fang sigil hanging at its middle
    (a, b), (c, d), (e, f) = CORD
    cord = "M %d %d Q %d %d %d %d" % (a, b, c, d, e, f)
    s += LN(cord, INK, 6) + LN(cord, "#d9c9a0", 3)
    for x, y, k in fang_pts():
        L = 16 * k
        s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (x - 4.5 * k, y, x - 3 * k, y + L * 0.6, x + 1.5 * k, y + L, x + 1 * k, y + L * 0.5, x + 4.5 * k, y), BONE, 2.4)
        s += CI(x, y, 2.2, JERKIN, 1.6)
    s += sigil(*SIGIL_C)
    return s


def jerkin_scales():
    """the scales the shimmer drifts over (not the belt)"""
    return ('<defs><clipPath id="wcabovebelt"><rect x="0" y="0" width="256" height="204"/></clipPath></defs><g clip-path="url(#wcabovebelt)">%s</g>' % P(PANEL, WHITE, 0))


def jerkin_sigil():
    """the glow round the sigil (a violet ring, so its jade face stays jade) and its eye"""
    cx, cy = SIGIL_C
    ring = EL(cx, cy + 3, 24, 24, "none", 0).replace('stroke-width="0"', 'stroke-width="7"').replace('stroke="%s"' % INK, 'stroke="#ffffff"')
    return blur(ring, .9) + blur(EL(cx, cy - 1, 7, 4, WHITE, 0), .9) + EL(cx, cy - 1, 3, 2, WHITE, 0)


# ================================================================ 4. cape (side drapes)
def hexes(x0, y0, x1, y1, r):
    """a field of shell plates: (cx, cy, points) for a flat-topped hex grid"""
    out = []
    dx, dy = r * 1.5, r * math.sqrt(3)
    i = 0
    x = x0
    while x < x1 + r:
        y = y0 + (dy / 2 if i % 2 else 0)
        while y < y1 + r:
            pts = [(x + r * math.cos(math.radians(60 * k)), y + r * math.sin(math.radians(60 * k))) for k in range(6)]
            out.append((x, y, pts))
            y += dy
        x += dx; i += 1
    return out


HEX_R = 12.5
HEX_FIELD = (18, 100, 112, 226)
SEAM = "#26321c"


def shell_plates():
    s = ""
    rnd = random.Random(11)
    for j, (x, y, pts) in enumerate(hexes(*HEX_FIELD, HEX_R)):
        inner = [(x + (px - x) * 0.84, y + (py - y) * 0.84) for px, py in pts]
        d = "M " + " L ".join("%.1f %.1f" % p for p in inner) + " Z"
        col = (SHELL, SHELL, FANG_DK)[rnd.randrange(3)]
        s += P(d, col, 0) + '<path d="%s" fill="none" stroke="%s" stroke-width="2" stroke-linejoin="round" opacity=".6"/>' % (d, SCALE_LT)
        core = [(x + (px - x) * 0.46, y + (py - y) * 0.46) for px, py in pts]
        s += P("M " + " L ".join("%.1f %.1f" % p for p in core) + " Z", darker(col, 0.8), 0)
        # moss tufts in some of the seams
        if rnd.random() < 0.35:
            vx, vy = pts[rnd.randrange(6)]
            s += CI(vx - 1.8, vy, 2.6, FANG, 0) + CI(vx + 1.8, vy - 1.2, 2.2, FANG_MID, 0) + CI(vx, vy + 1.8, 2, FANG, 0)
    return s


def drape_one(i):
    out, edge = DRAPE_OUT[i], DRAPE_EDGE[i]
    sg = -1 if i == 0 else 1
    s = ""
    # scalloped shell rim along the outer edge, behind the drape
    for x, y in qpts(*edge, n=10)[1:]:
        s += CI(x + sg * 3.5, y + 1, 6.5, OLIVE, 3)
    s += P(out, FANG_DK, 5)
    plates = shell_plates() if i == 0 else mirror(shell_plates(), 128)
    s += clipped("wcdr%d" % i, out, '<rect x="0" y="0" width="256" height="256" fill="%s"/>' % SEAM + plates)
    # the dark green lining showing along the inner edge and hem
    lin = "M 62 210 Q 58 170 92 124 L 96 120 Q 66 170 68 211 Z" if i == 0 else "M 194 210 Q 198 170 164 124 L 160 120 Q 190 170 188 211 Z"
    s += P(lin, FANG_DK, 0)
    s += P(out, "none", 5)
    # two vines hanging from the outer edge
    pts = qpts(*edge, n=20)
    for t, L in ((0.5, 30), (0.78, 36)):
        x, y = pts[int(t * 20)]
        x -= sg * 3
        d = "M %.1f %.1f c %.1f %.1f %.1f %.1f %.1f %.1f s %.1f %.1f %.1f %.1f" % (x, y, sg * 10, L * 0.15, sg * 2, L * 0.45, sg * 8, L * 0.6,
                                                                              sg * 8, L * 0.3, sg * 2, L * 0.4)
        s += LN(d, INK, 6) + LN(d, MOSS, 3)
        ex, ey = x + sg * 10, y + L
        curl = "M %.1f %.1f q %.1f 5 %.1f 0 q %.1f -3 %.1f -1" % (ex, ey, sg * 6, sg * 2, sg * -3, sg * -2)
        s += LN(curl, INK, 4.5) + LN(curl, MOSS, 2.2)
        lx, ly = x + sg * 8, y + L * 0.35
        s += '<g transform="translate(%.1f %.1f) scale(%d 1)">%s</g>' % (lx, ly, sg, P("M 0 0 Q 6 -5 10 -2 Q 6 3 0 0 Z", JADE, 2))
    return s


def cape():
    return drape_one(0) + drape_one(1)


def cape_seams():
    s = ""
    for x, y, pts in hexes(*HEX_FIELD, HEX_R):
        d = "M " + " L ".join("%.1f %.1f" % p for p in pts) + " Z"
        s += '<path d="%s" fill="none" stroke="#ffffff" stroke-width="1.8" stroke-linejoin="round"/>' % d
    one = clipped("wcseam", DRAPE_OUT[0], s)
    return blur(one, .3) + one + mirror(blur(one, .3) + one, 128)


# ================================================================ 5. fang-staff (right paw)
TOP_X = 6          # the shaft leans a little to the right as it rises, so the top clears the crown's cobra
POD = (TOP_X, -146)
POD_R = (18, 22)
POD_EYE = (12.5, 7.5)
# two serpent roots split from the shaft's top and rise either side of the pod, their jaws closing on its sides
# (each drawn for the left side and mirrored about the shaft; the outer one rises steeper, so it stays on the canvas)
ROOT_L = "M %d -100 C %d -102 %d -102 %d -116" % (TOP_X - 2, TOP_X - 16, TOP_X - 32, TOP_X - 36)
ROOT_HEAD = (TOP_X - 27, -134, -50, 1.3)
ROOT_R = "M %d -100 C %d -102 %d -102 %d -116" % (TOP_X - 2, TOP_X - 16, TOP_X - 32, TOP_X - 36)
ROOT_HEAD_R = (TOP_X - 25, -133, -62, 1.3)
SHAFT_W = 9.5


def staff_root(d):
    # living root: bark brown with a jade vein, turning into a Fang serpent's neck near the head
    s = LN(d, INK, 21) + LN(d, LEATHER_DK, 13)
    s += '<g transform="translate(-1.5 -1.5)">%s</g>' % LN(d, LEATHER, 6)
    s += '<g transform="translate(-2 -2)">%s</g>' % LN(d, JADE, 2.2, .9)
    return s


def staff_heads():
    x, y, a, sc = ROOT_HEAD
    xr, yr, ar, scr = ROOT_HEAD_R
    return cobra_head(x, y, a, sc, gape=26) + mirror(cobra_head(xr, yr, ar, scr, gape=26), TOP_X)


def staff():
    s = ""
    # two root strands twisting round each other, leaning right toward the top
    def strand(ph):
        pts = []
        for i in range(0, 39):
            y = 44 - i * 4.1
            pts.append((4.6 * math.sin(y / 11.0 + ph) + TOP_X * (44 - y) / 150.0, y))
        return "M " + " L ".join("%.1f %.1f" % p for p in pts)
    for ph, col in ((math.pi, LEATHER_DK), (0, LEATHER)):
        d = strand(ph)
        s += LN(d, INK, SHAFT_W + 7) + LN(d, col, SHAFT_W)
    s += LN(strand(0), "#9a7048", 2.4, .9)
    s += CI(0, 46, 8, LEATHER, 3.6)
    # little leaf sprouts
    for y, sg in ((-24, 1), (-60, -1), (-92, 1)):
        leaf = "M 0 0 Q %d -9 %d -18 Q %d -2 0 0 Z" % (sg * 6, sg * 21, sg * 18)
        s += '<g transform="translate(%.1f %d)">%s</g>' % (sg * 6 + TOP_X * (44 - y) / 150.0, y, P(leaf, JADE, 3) + LN("M 1 -1 L %d -13" % (sg * 15), FANG_DK, 1.6))
    s += staff_root(ROOT_L) + mirror(staff_root(ROOT_R), TOP_X)
    s += pod(2)
    s += staff_heads()
    return RHAND(s)


def pod(eye_state):
    cx, cy = POD
    rx, ry = POD_R
    shell = "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx, cy - ry, cx + rx * 1.25, cy - ry * 0.7, cx + rx, cy + ry * 0.4,
        cx + rx * 0.6, cy + ry, cx, cy + ry, cx - rx * 0.6, cy + ry, cx - rx, cy + ry * 0.4, cx - rx * 1.25, cy - ry * 0.7, cx, cy - ry)
    s = P(shell, FANG, 4)
    s += LN("M %d %d Q %d %d %d %d" % (cx - 11, cy - ry + 4, cx - 20, cy, cx - 9, cy + ry - 3), FANG_DK, 2.4)
    s += LN("M %d %d Q %d %d %d %d" % (cx + 11, cy - ry + 4, cx + 20, cy, cx + 9, cy + ry - 3), FANG_DK, 2.4)
    s += LN("M %d %d Q %d %d %d %d" % (cx - 13, cy - ry + 7, cx - 17, cy - 6, cx - 15, cy + 2), SCALE_LT, 2.2, .85)
    s += P(almond(cx, cy + 1, POD_EYE[0] + 5, POD_EYE[1] + 4.5), JADE, 3)
    s += P(almond(cx, cy + 1, POD_EYE[0] + 2, POD_EYE[1] + 2), FANG_DK, 0)
    s += nm_eye(cx, cy + 1, POD_EYE[0], POD_EYE[1], eye_state, "wcpod%d" % eye_state, ink=2.6, lid=VIOLET)
    return s


def staff_pod(k):
    cx, cy = POD
    return RHAND(nm_eye(cx, cy + 1, POD_EYE[0], POD_EYE[1], (0, 1, 2, 3)[k], "wcpe%d" % k, ink=2.6, lid=VIOLET))


def staff_glow():
    """a soft glow just round the pod (about 1.1 times its size), so the eye stays clear"""
    cx, cy = POD
    return RHAND(blur(EL(cx, cy, POD_R[0] - 2, POD_R[1] - 2, WHITE, 0), .7))


def staff_fang_tips():
    tip = head_fang_tip(*ROOT_HEAD)
    tr = head_fang_tip(*ROOT_HEAD_R)
    return tip, (2 * TOP_X - tr[0], tr[1])


# ================================================================ 6. aura: a Fang serpent coiled round the feet
RING_C = (128, 208)


def ring_pt(t, f):
    """a point on the coil: t the angle in degrees, f how far along the body (0 tail, 1 neck); the spiral
    tightens as it goes, so the body's second pass at the front lies just inside the first"""
    a = math.radians(t)
    return RING_C[0] + (100 - 20 * f) * math.cos(a), RING_C[1] + (19 - 8 * f) * math.sin(a)


def coil(k):
    """the serpent lies coiled round the feet: the thin tail tip at the front left, one and a bit turns
    (the body crossing over its own tail at the front), and it rears up at the front right, clear of the
    cape, its head swaying and its tongue flicking from frame to frame"""
    sway = (0, -3, 2)[k]
    ts = list(range(150, -324, -6))
    n = len(ts)
    pts = [ring_pt(t, i / (n - 1.0)) for i, t in enumerate(ts)]
    ws = [14 * min(1.0, 0.15 + i / (n * 0.25)) for i in range(n)]
    s = ""
    # segment by segment (ink then colour), so the later turn lies over the tail where they cross
    for i in range(n - 1):
        d = "M %.1f %.1f L %.1f %.1f" % (pts[i] + pts[i + 1])
        s += LN(d, INK, ws[i] + 7)
        if i: s += LN("M %.1f %.1f L %.1f %.1f" % (pts[i - 1] + pts[i]), FANG if ((i - 1) // 2) % 2 else FANG_MID, ws[i - 1])
        s += LN(d, FANG if (i // 2) % 2 else FANG_MID, ws[i])
    for i in range(3, n - 1, 4):
        x, y = pts[i]
        s += P("M %.1f %.1f l %.1f %.1f l %.1f %.1f l %.1f %.1f Z" % (x - ws[i] * 0.3, y, ws[i] * 0.3, -ws[i] * 0.22, ws[i] * 0.3, ws[i] * 0.22, -ws[i] * 0.3, ws[i] * 0.22),
               VIOLET_LT, 0)
    # the neck rising from the coil's front right, then the head looking out
    x0, y0 = pts[-1]
    hx, hy = HEAD_POS[0] + sway, HEAD_POS[1] + abs(sway) * 0.5
    neck = "M %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f" % (x0, y0, x0 + 8, y0 + 2, hx - 18, hy + 6, hx - 10, hy + 2)
    s += tube(neck, 12, ink=7)
    s += cobra_head(hx, hy, -12 + sway * 2, 1.0, gape=14 if k == 0 else 26, tongue=("in", "out", "flick")[k], tlen=24)
    return s


HEAD_POS = (204, 217)     # in front of the coil at the front right, below the cape's hem


# particles: the venom drop sprites (tinted green to violet), and the dreamy motes
def VENOM_DRIP(art, box, n=2, life=(0.9, 1.4)):
    return {"kind": "particles", "sprite": "k_%s_venom" % art, "n": n, "box": box, "vx": [-3, 3], "vy": [30, 60], "life": list(life),
            "size": [8, 12], "color": [0.55, 1.0, 0.45], "color2": [0.6, 0.4, 0.95], "at": "front"}


def SHIMMER(mask, vx, vy, alpha=0.35):
    """the oily Deviate shimmer: a wide soft wash of colour drifting over the scales (the engine tints a
    rainbow scroll one hue at a time, so a broad soft tile reads as an oil slick, a thin streak as scratches)"""
    return {"kind": "scroll", "sprite": "a_nebula", "mask": mask, "scale": 220, "vx": vx, "vy": vy, "rainbow": True, "blend": "ADD", "alpha": alpha}


def c512(pt, tf):
    """a point of a drawing (head space, right paw or body space) on the 512 canvas"""
    x, y = pt
    if tf == "head":
        x, y = 128 + (x - 128) * 0.8, 16 + (y - 28) * 0.8
    elif tf == "rhand":
        a = math.radians(14)
        x, y = 166 + x * math.cos(a) - y * math.sin(a), 200 + x * math.sin(a) + y * math.cos(a)
    return (x * 2, (y + 16) * 2)


def drip_box(pt, tf, w=8, h=6):
    x, y = c512(pt, tf)
    return [int(x - w), int(y - h / 2), int(x + w), int(y + h / 2)]


_hl = head_fang_tip(*HEAD_L)
CROWN_DRIP_L = drip_box(_hl, "head")
CROWN_DRIP_R = drip_box((256 - _hl[0], _hl[1]), "head")
_sh = sh_fang_tip()
SH_DRIP_L = drip_box(_sh, "body")
SH_DRIP_R = drip_box((256 - _sh[0], _sh[1]), "body")
_st = staff_fang_tips()
# (one particle layer: the outer serpent, away from the cat's face, is the one that drips)
STAFF_DRIP = drip_box(_st[1], "rhand", w=6, h=6)
FANGS_BOX = (lambda p: [int(c512((p[0][0] - 4, p[0][1]), "body")[0]), int(c512((0, min(q[1] for q in p)), "body")[1]),
                        int(c512((p[-1][0] + 4, 0), "body")[0]), int(c512((0, max(q[1] for q in p) + 12), "body")[1])])(fang_pts())

SET = {
    "key": "wc", "name": "Wailing Caverns", "zone": "wc", "lua": "WailingCaverns", "file": "wailing_caverns",
    "about": "Wailing Caverns set: Druid of the Fang serpent leathers with an oily Deviate shimmer, and Nightmare eyes that slowly blink awake. The whole set comes from finishing Wailing Caverns.",
    "preview_fur": "fur_chocolate",
    "pieces": [
        {"id": "set_wc_crown", "slot": "head", "kind": "head", "art": "wc_crown", "name": "Mutanus' Nightmare Crown", "rarity": 5,
         "icon": "INV_Helmet_46", "boss": "Mutanus the Devourer", "word": "crown",
         "svg": crown(), "layers": dict({"eye%d" % (k + 1): crown_eye(k) for k in range(4)}, scales=crown_scales(), venom=venom_drop()),
         "anim": [
             {"kind": "flip", "keys": [K("wc_crown", "eye%d" % i) for i in range(1, 5)], "fps": 2},
             SHIMMER(K("wc_crown", "scales"), 20, -10),
             dict(VENOM_DRIP("wc_crown", CROWN_DRIP_L, 2)),
             dict(VENOM_DRIP("wc_crown", CROWN_DRIP_R, 2)),
         ]},
        {"id": "set_wc_shoulders", "slot": "shoulder", "kind": "shoulder", "art": "wc_shoulders", "name": "Cobrahn's Hooded Spaulders", "rarity": 4,
         "icon": "INV_Shoulder_08", "boss": "Lord Cobrahn", "word": "shoulders",
         "svg": shoulders(), "layers": dict({"tongue%d" % (k + 1): sh_tongue(k) for k in range(3)}, hood=sh_hood_mask(), venom=venom_drop()),
         "anim": [
             {"kind": "flip", "keys": [K("wc_shoulders", "tongue%d" % i) for i in (1, 1, 2, 3)], "fps": 5},
             SHIMMER(K("wc_shoulders", "hood"), 18, -12),
             VENOM_DRIP("wc_shoulders", SH_DRIP_L),
             VENOM_DRIP("wc_shoulders", SH_DRIP_R),
         ]},
        {"id": "set_wc_chest", "slot": "chest", "kind": "chest", "art": "wc_chest", "name": "Serpentis' Fangscale Jerkin", "rarity": 4,
         "icon": "INV_Chest_Leather_05", "boss": "Lord Serpentis", "word": "jerkin",
         "svg": jerkin(), "layers": {"scales": jerkin_scales(), "sigil": jerkin_sigil()},
         "anim": [
             SHIMMER(K("wc_chest", "scales"), 14, 18, 0.3),
             {"kind": "pulse", "key": K("wc_chest", "sigil"), "a": [0.15, 0.65], "speed": 1.4, "color": [0.62, 0.42, 1.0], "blend": "ADD"},
             {"kind": "glint", "sprite": "t_sparkle", "n": 2, "spots": [FANGS_BOX], "size": [12, 18], "gap": [0.5, 1.4],
              "color": [0.85, 1.0, 0.9], "at": "front"},
         ]},
        {"id": "set_wc_cape", "slot": "back", "kind": "back", "art": "wc_cape", "name": "Kresh's Mossback Shell Drape", "rarity": 4,
         "icon": "INV_Misc_Cape_02", "boss": "Kresh", "word": "cape",
         "svg": cape(), "layers": {"seams": cape_seams()},
         "anim": [
             {"kind": "pulse", "key": K("wc_cape", "seams"), "a": [0.05, 0.35], "speed": 1.2, "color": [0.39, 0.85, 0.56], "blend": "ADD"},
             {"kind": "glint", "sprite": "t_sparkle", "n": 2, "spots": [[44, 250, 110, 420], [402, 250, 468, 420]], "size": [18, 26], "gap": [0.6, 1.5],
              "color": [0.75, 1.0, 0.9], "at": "front"},
             {"kind": "particles", "sprite": "a_glow", "n": 2, "box": [30, 280, 100, 420], "vx": [-6, 2], "vy": [-20, -8], "life": [1.8, 2.6],
              "size": [22, 30], "color": [0.7, 0.55, 1.0], "blend": "ADD", "alpha": 0.8, "sway": 6, "at": "front"},
             {"kind": "particles", "sprite": "a_glow", "n": 2, "box": [412, 280, 482, 420], "vx": [-2, 6], "vy": [-20, -8], "life": [1.8, 2.6],
              "size": [22, 30], "color": [0.7, 0.55, 1.0], "blend": "ADD", "alpha": 0.8, "sway": 6, "at": "front"},
         ]},
        {"id": "set_wc_staff", "slot": "main", "kind": "weapon", "art": "wc_staff", "name": "Verdan's Everliving Fang-Staff", "rarity": 5,
         "icon": "INV_Staff_06", "boss": "Verdan the Everliving", "word": "staff",
         "svg": staff(), "layers": dict({"pod%d" % (k + 1): staff_pod(k) for k in range(4)}, podglow=staff_glow(), venom=venom_drop()),
         "anim": [
             {"kind": "pulse", "key": K("wc_staff", "podglow"), "a": [0.15, 0.7], "speed": 2, "color": [0.39, 0.85, 0.56], "blend": "ADD", "at": "behind"},
             {"kind": "flip", "keys": [K("wc_staff", "pod%d" % i) for i in range(1, 5)], "fps": 2},
             VENOM_DRIP("wc_staff", STAFF_DRIP, 2, (0.7, 1.0)),
         ]},
        {"id": "set_wc_aura", "slot": "effect", "kind": "effect", "art": "fx_wc_dream", "name": "Deviate Faerie Dragon's Dreamshimmer", "rarity": 4,
         "icon": "Spell_Nature_Sleep", "boss": "Deviate Faerie Dragon", "word": "aura", "glow": (0.6, 0.45, 1.0),
         "fx": {"layer": "back", "anim": "float"},
         "layers": {"coil%d" % (k + 1): coil(k) for k in range(3)},
         "anim": [
             # lavender and jade take turns (the same speed, half a cycle apart), so the glow drifts between them
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [0.55, 0.4, 1.0], "a": [0.1, 0.6], "speed": 1.1, "blend": "ADD", "at": "behind"},
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [0.3, 1.0, 0.55], "a": [0.1, 0.65], "speed": 1.1, "phase": 3.1416, "blend": "ADD", "at": "behind"},
             {"kind": "flip", "keys": [K("fx_wc_dream", "coil%d" % i) for i in (1, 2, 3, 2)], "fps": 3, "at": "behind"},
             {"kind": "glint", "sprite": "t_sparkle", "n": 5, "spots": [[40, 40, 472, 440]], "size": [18, 30], "gap": [0.2, 0.9], "rainbow": True, "at": "front"},
             {"kind": "particles", "sprite": "a_glow", "n": 4, "box": [60, 200, 452, 440], "vx": [-6, 6], "vy": [-18, -8], "life": [2.0, 3.0],
              "size": [22, 32], "sway": 10, "color": [0.75, 0.6, 1.0], "blend": "ADD", "alpha": 0.7, "at": "front"},
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
