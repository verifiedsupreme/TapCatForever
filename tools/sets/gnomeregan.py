"""Gnomeregan set (1.8.0): a mekgineer's kit after the meltdown. Brass, copper and riveted steel with
yellow-black hazard stripes, cogs that really turn (4 flip frames, each a quarter tooth further, so the
loop is seamless), blinking indicator lights and a sickly lime radiation glow: a riveted dome helm with
goggles and a temple cog, piston pauldrons, a lead-lined vest with a radiation gauge, a fallout drape,
an arc wrench and a big clockwork ring turning behind the cat. The whole set comes from finishing
Gnomeregan (its last boss, Mekgineer Thermaplugg).
  python3 tools/sets/gnomeregan.py            -> Art/v/k_gnomer_*.tga, Art/gnomer_*.tga, Sets/Gnomeregan.lua
  python3 tools/set_preview.py tools/sets/gnomeregan.py <out>   -> animated preview
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: brass, copper, riveted steel, hazard stripes, radiation, indicator lights, glass
BRASS, BRASS_L, BRASS_D = "#d7a23f", "#f3cf7c", "#a8762a"
COPPER, COPPER_L = "#c06c37", "#e59a64"
STEEL, STEEL_L, STEEL_DK = "#8f9aa6", "#c3ccd6", "#4b535e"
LEAD, LEAD_D = "#6f7883", "#58606b"
HAZ_Y, HAZ_K = "#ffd23a", "#2a2a2e"
RAD, RAD_DK, RAD_L = "#b8ff2e", "#4fbf22", "#eaffb0"
LED_R, LED_G = "#ff3b3b", "#3bff6b"
GLASS = "#bff3ff"
HIDE, HIDE_D, TARP, CANVAS_C = "#8a6646", "#6b4c33", "#5f86a8", "#b9a679"

C_RAD = [0.72, 1.0, 0.18]
C_RAD_DK = [0.31, 0.75, 0.13]
C_LED_R = [1.0, 0.23, 0.23]
C_LED_G = [0.23, 1.0, 0.42]

# a blur whose region is the whole canvas, so a small glow is never cut off into a box
WIDEBLUR = ('<defs><filter id="wblur" filterUnits="userSpaceOnUse" x="-400" y="-400" width="1100" height="1100">'
            '<feGaussianBlur stdDeviation="5"/></filter></defs>')
def blur(s): return WIDEBLUR + '<g filter="url(#wblur)">%s</g>' % s

def sprite(inner, S=32):
    """a small glint sprite: the drawing centred in an exact S x S box (faint corner dots fix the crop)"""
    dots = '<rect x="2" y="2" width="1" height="1" fill="#fff" opacity=".03"/><rect x="%d" y="%d" width="1" height="1" fill="#fff" opacity=".03"/>' % (1 + S, 1 + S)
    return '<g transform="translate(%.1f %.1f)">%s</g>%s' % (2 + S / 2.0, 2 + S / 2.0, inner, dots)

def led_sprite():
    """an indicator light coming on: a hard bright core in a tight halo (tinted red or green by the glint)"""
    g = ('<defs><radialGradient id="gnled"><stop offset="0" stop-color="#fff" stop-opacity="1"/><stop offset=".35" stop-color="#fff" stop-opacity="1"/>'
         '<stop offset=".6" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient></defs>')
    return sprite(g + '<circle cx="0" cy="0" r="15" fill="url(#gnled)"/><circle cx="0" cy="0" r="6" fill="#fff"/>')
LED = "k_gnomer_helm_led"           # the indicator-light glint sprite (the helm's layer; the shoulders and aura use it too)

def rivet(x, y, r=2.6, col=None):
    return CI(x, y, r, col or STEEL_L, 1.6)

def hazard(clip, path, box, w=7, ink=4):
    """a shape filled with yellow-black hazard stripes (diagonal), outlined"""
    x0, y0, x1, y1 = box
    st = ""
    x = x0 - (y1 - y0) - w
    while x < x1 + w:
        st += '<path d="M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" fill="%s"/>' % (x, y1, x + w, y1, x + w + (y1 - y0), y0, x + (y1 - y0), y0, HAZ_K)
        x += 2 * w
    return (P(path, HAZ_Y, 0) + '<clipPath id="%s"><path d="%s"/></clipPath><g clip-path="url(#%s)">%s</g>' % (clip, path, clip, st)
            + P(path, "none", ink))

# ---------------------------------------------------------------- the turning cog
def cog_outline(cx, cy, r, n, rot, td):
    """a cog's outline: n teeth on a circle of radius r, teeth td long, turned rot degrees"""
    step = 360.0 / n
    pts = []
    for i in range(n):
        a = rot + i * step
        for da, rr in ((-0.5, r), (-0.27, r), (-0.17, r + td), (0.17, r + td), (0.27, r)):
            ang = math.radians(a + da * step)
            pts.append((cx + math.sin(ang) * rr, cy - math.cos(ang) * rr))
    return "M " + " L ".join("%.1f %.1f" % p for p in pts) + " Z"

def cog(cx, cy, r, n, k, fill=BRASS, td=None, w=4, hole=None):
    """frame k (0-3) of a turning cog: each frame a quarter tooth further, so 4 frames loop seamlessly.
    Everything that turns has the cog's own n-fold symmetry (teeth, n rivets); the shine does not turn."""
    td = td or r * 0.3
    rot = k * (360.0 / n) / 4.0
    s = P(cog_outline(cx, cy, r, n, rot, td), fill, w)
    if hole:
        # a ring cog: the middle is open
        s += CI(cx, cy, hole, "none", w)
        return s
    s += CI(cx, cy, r * 0.66, darker(fill, 0.82), w * 0.6)
    for i in range(n):
        ang = math.radians(rot + (i + 0.5) * 360.0 / n)
        s += CI(cx + math.sin(ang) * r * 0.83, cy - math.cos(ang) * r * 0.83, max(1.2, r * 0.07), light(fill, 0.5), 0)
    s += CI(cx, cy, r * 0.32, light(fill, 0.25), w * 0.6) + CI(cx, cy, r * 0.12, INK, 0)
    s += '<path d="M %.1f %.1f A %.1f %.1f 0 0 1 %.1f %.1f" fill="none" stroke="#ffffff" stroke-width="%.1f" stroke-linecap="round" opacity=".55"/>' % (
        cx - r * 0.72, cy - r * 0.32, r * 0.78, r * 0.78, cx - r * 0.2, cy - r * 0.76, max(1.5, r * 0.09))
    return s

def frames(prefix, n, fn):
    return {"%s%d" % (prefix, k + 1): fn(k) for k in range(n)}

# ---------------------------------------------------------------- helm (head space)
DOME = "M 42 102 C 32 40 64 12 128 12 C 192 12 224 40 214 102 Z"
COG_H = (40, 76, 24, 10)            # x, y, radius, teeth: the cog at the left temple
GOGGLES = ((98, 66), (158, 66))
ANT = (184, -1)                     # the antenna's bulb
GAUGE_H = (84, 34)                  # the little pressure gauge on the dome's left shoulder (clear of a wrench in the right paw)
LED_H = (98, 23)                    # its green indicator light

def head_canvas(x, y):
    """a head-space point on the 512 canvas (HEAD_TF, then body space x2 with the canvas' 32 offset)"""
    bx, by = 128 + 0.8 * (x - 128), 16 + 0.8 * (y - 28)
    return (round(2 * bx, 1), round(2 * by + 32, 1))
LEDC_H = head_canvas(*LED_H)

def helm():
    s = ""
    # the antenna behind the dome: a steel rod with a coil and a glass bulb
    rod = "M 166 22 L %d %d" % (ANT[0], ANT[1] + 6)
    s += LN(rod, INK, 8) + LN(rod, STEEL_L, 4)
    for t in (0.3, 0.55):
        x, y = 166 + (ANT[0] - 166) * t, 22 + (ANT[1] + 6 - 22) * t
        s += EL(x, y, 5, 2.6, COPPER, 2, -40)
    s += CI(ANT[0], ANT[1], 7.5, "#5a1414", 3.5) + CI(ANT[0] - 2.5, ANT[1] - 2.5, 1.8, "#c06060", 0)
    # the riveted brass dome
    s += P(DOME, BRASS, 5)
    s += '<clipPath id="gnhdome"><path d="%s"/></clipPath>' % DOME
    inner = LN("M 60 96 C 52 50 76 22 118 18", BRASS_L, 5)
    inner += P("M 117 10 L 139 10 L 141 104 L 115 104 Z", STEEL, 3.5)          # the steel crest band
    inner += LN("M 121 14 L 120 100", STEEL_L, 2.5)
    for y in (22, 38, 54):
        inner += rivet(128, y, 2.8)
    for sx in (-1, 1):
        seam = "M %d 16 Q %d 50 %d 104" % (128 + sx * 44, 128 + sx * 66, 128 + sx * 70)
        inner += LN(seam, BRASS_D, 3)
        for t in (0.18, 0.42, 0.66):
            x = (1 - t) ** 2 * (128 + sx * 44) + 2 * (1 - t) * t * (128 + sx * 66) + t * t * (128 + sx * 70)
            y = (1 - t) ** 2 * 16 + 2 * (1 - t) * t * 50 + t * t * 104
            inner += rivet(x + sx * 5, y, 2.4, BRASS_L)
    s += '<g clip-path="url(#gnhdome)">%s</g>' % inner + P(DOME, "none", 5)
    # the steel brim with a row of rivets
    brim = "M 30 108 Q 128 84 226 108 L 226 94 Q 128 70 30 94 Z"
    s += P(brim, STEEL, 4.5) + LN("M 40 99 Q 128 78 216 99", STEEL_L, 2.2)
    for i in range(9):
        x = 46 + i * 20.5
        y = 101 - 15 * (1 - ((x - 128) / 98.0) ** 2) + 0.5
        s += rivet(x, y, 2.2, STEEL_DK)
    # goggles pushed up on the brow: a leather strap, copper rims, lime lenses
    s += LN("M 44 72 Q 128 58 212 72", INK, 12) + LN("M 44 72 Q 128 58 212 72", "#5a3b26", 7.5)
    s += RC(118, 60, 20, 10, COPPER, 3, 3.5)
    for x, y in GOGGLES:
        s += CI(x, y, 23, COPPER, 5) + CI(x, y, 23, "none", 0)
        s += '<circle cx="%d" cy="%d" r="19.5" fill="none" stroke="%s" stroke-width="3"/>' % (x, y, COPPER_L)
        s += CI(x, y, 16, RAD_DK, 3.5) + CI(x, y, 11, RAD, 0)
        s += EL(x - 6, y - 6, 5, 3, "#ffffff", 0, -40) + CI(x + 6, y + 6, 1.8, "#ffffff", 0)
        for a in (40, 140, 220, 320):
            s += CI(x + math.sin(math.radians(a)) * 21, y - math.cos(math.radians(a)) * 21, 1.8, COPPER_L, 0)
    # the pressure gauge on the dome's left shoulder, fed by a little copper pipe from the crest band
    gx, gy = GAUGE_H
    pipe = "M %d %d Q %d %d 118 37" % (gx + 12, gy + 3, gx + 22, gy + 6)
    s += LN(pipe, INK, 8) + LN(pipe, COPPER, 4) + LN(pipe, COPPER_L, 1.3)
    s += CI(gx, gy, 14, STEEL, 4) + CI(gx, gy, 9.5, "#fff6dc", 2)
    for a in (-120, -60, 0, 60, 120):
        r0, r1 = 6.5, 9
        s += LN("M %.1f %.1f L %.1f %.1f" % (gx + math.sin(math.radians(a)) * r0, gy - math.cos(math.radians(a)) * r0,
                                             gx + math.sin(math.radians(a)) * r1, gy - math.cos(math.radians(a)) * r1), INK, 1.4)
    s += LN("M %d %d L %.1f %.1f" % (gx, gy, gx + 6, gy - 4), LED_R, 2.2) + CI(gx, gy, 1.8, INK, 0)
    s += CI(LED_H[0], LED_H[1], 5, HAZ_K, 2.5) + CI(LED_H[0], LED_H[1], 3, "#0f3a1a", 0)     # its green indicator light
    # the cog's axle boss at the temple (the cog itself turns in the flip frames)
    s += CI(COG_H[0], COG_H[1], 9, STEEL_DK, 3.5)
    return HEAD(s)

def helm_cog(k):
    x, y, r, n = COG_H
    return (HEAD(cog(x, y, r, n, k, BRASS, td=8, w=5)), True)

def helm_lenses():
    s = ""
    for x, y in GOGGLES:
        s += blur(CI(x, y, 22, RAD, 0)) + CI(x, y, 11, RAD_L, 0) + CI(x, y, 6, "#ffffff", 0)
    return HEAD(s)

# ---------------------------------------------------------------- shoulders (body space, left one; BOTH mirrors it)
LED_S = (SH_C[0] - 22, SH_C[1] + 1)
PISTON_X = SH_C[0] - 22             # the piston stands on the outer half, clear of the head
def pauldron():
    cx, cy = SH_C
    dome = "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 32, cy + 8, cx + 30, cy - 26, cx - 4, cy - 26,
        cx - 40, cy - 24, cx - 42, cy + 10, cx - 4, cy + 22, cx + 32, cy + 8)
    s = P(dome, light(STEEL, 0.25), 5)
    s += '<clipPath id="gnsdome"><path d="%s"/></clipPath>' % dome
    inner = LN("M %d %d Q %d %d %d %d" % (cx - 30, cy - 2, cx - 26, cy - 20, cx - 2, cy - 22), "#e6ecf2", 5)
    inner += LN("M %d %d Q %d %d %d %d" % (cx - 40, cy - 6, cx - 4, cy + 6, cx + 32, cy - 6), STEEL_DK, 3)   # a plate seam
    s += '<g clip-path="url(#gnsdome)">%s</g>' % inner + P(dome, "none", 5)
    for x, y in ((cx - 30, cy - 14), (cx - 14, cy - 21), (cx + 2, cy - 22), (cx + 18, cy - 16), (cx - 34, cy + 2)):
        s += rivet(x, y, 2.6)
    # the hazard-striped rim
    rim = "M %d %d Q %d %d %d %d L %d %d Q %d %d %d %d Z" % (cx - 44, cy + 6, cx - 4, cy + 22, cx + 34, cy + 4,
        cx + 34, cy + 16, cx - 4, cy + 36, cx - 44, cy + 18)
    s += hazard("gnsrim", rim, (cx - 46, cy, cx + 36, cy + 38), w=6, ink=4)
    # the indicator light (it blinks red)
    s += CI(LED_S[0], LED_S[1], 5.5, HAZ_K, 3) + CI(LED_S[0], LED_S[1], 3.2, "#4a1010", 0) + CI(LED_S[0] - 1, LED_S[1] - 1, 1, "#b06060", 0)
    # the brass collar the piston stands in, with a copper pipe running into the dome
    px = PISTON_X
    pipe = "M %d %d Q %d %d %d %d" % (px + 12, cy - 28, px + 24, cy - 28, px + 26, cy - 18)
    s += LN(pipe, INK, 8) + LN(pipe, COPPER, 4.5) + LN(pipe, COPPER_L, 1.4)
    s += EL(px, cy - 22, 15, 6, BRASS_D, 3.5) + RC(px - 13, cy - 36, 26, 14, BRASS, 3, 4) + LN("M %d %d L %d %d" % (px - 9, cy - 32, px - 9, cy - 25), BRASS_L, 2.5)
    s += rivet(px - 6, cy - 29, 1.8, BRASS_L) + rivet(px + 6, cy - 29, 1.8, BRASS_L)
    return BOTH(s)

def pauldron_piston(k):
    """the piston rod: up, mid, down"""
    cx, cy = SH_C
    x = PISTON_X
    base = cy - 36
    top = base - (26, 16, 6)[k]
    s = RC(x - 6, top, 12, base - top + 3, "#dfe6ee", 2, 4) + LN("M %d %d L %d %d" % (x - 2.5, top + 3, x - 2.5, base), "#ffffff", 2)
    s += RC(x - 11, top - 9, 22, 10, BRASS, 4, 4) + LN("M %d %d L %d %d" % (x - 7, top - 6, x + 3, top - 6), BRASS_L, 2) + rivet(x + 6, top - 4, 1.6, BRASS_D)
    s += EL(x, base, 13, 4.5, BRASS_L, 3.5)      # the collar's lip in front of the rod
    return (BOTH(s), True)

# ---------------------------------------------------------------- chest (body space)
GAUGE_C = (128, 158)
def chest():
    s = P(BODY_OUT, LEAD, 5)
    quilt = ""
    for i in range(-8, 9):
        quilt += LN("M %d 100 L %d 230" % (128 + i * 18 - 65, 128 + i * 18 + 65), LEAD_D, 2.2)
        quilt += LN("M %d 100 L %d 230" % (128 + i * 18 + 65, 128 + i * 18 - 65), LEAD_D, 2.2)
    for i in range(-4, 5):
        for j in range(8):
            x, y = 128 + i * 18, 118 + j * 13 + (0 if j % 2 == 0 else 0)
            if (i + j) % 2 == 0:
                quilt += CI(x + (9 if j % 2 else 0), y, 2, BRASS, 1.2)
    # the Dark Iron soot smudge
    quilt += blur(EL(160, 178, 16, 10, "#141012", 0, -15) + EL(170, 140, 8, 6, "#141012", 0, 20) + EL(84, 160, 7, 10, "#141012", 0, 10))
    s += '<clipPath id="gncbody"><path d="%s"/></clipPath><g clip-path="url(#gncbody)" opacity="1">%s</g>' % (BODY_OUT, quilt)
    s += P(BODY_OUT, "none", 5)
    # steel collar with a small cog
    s += LN("M 74 118 Q 128 132 182 118", INK, 12) + LN("M 74 118 Q 128 132 182 118", STEEL, 8) + LN("M 80 117 Q 128 129 176 117", STEEL_L, 2)
    for x in (88, 108, 148, 168):
        s += rivet(x, 120 + 7 * (1 - ((x - 128) / 54.0) ** 2), 1.8, STEEL_DK)
    s += cog(96, 132, 10, 8, 0, COPPER, td=3.5, w=3)
    # a hazard-striped belt at the hem
    belt = "M 58 198 L 198 198 L 197 213 L 59 213 Z"
    s += hazard("gncbelt", belt, (58, 198, 198, 213), w=6, ink=4)
    # the radiation gauge in the middle: brass bezel, lime glass face, a red zone and ticks
    gx, gy = GAUGE_C
    s += CI(gx, gy, 27, BRASS, 5) + '<circle cx="%d" cy="%d" r="23" fill="none" stroke="%s" stroke-width="2.5"/>' % (gx, gy, BRASS_L)
    for a in range(0, 360, 45):
        s += CI(gx + math.sin(math.radians(a)) * 25, gy - math.cos(math.radians(a)) * 25, 1.4, BRASS_D, 0)
    s += CI(gx, gy, 20, "#d9ff8c", 3)
    def arc(a0, a1, r, col, w):
        p0 = (gx + math.sin(math.radians(a0)) * r, gy - math.cos(math.radians(a0)) * r)
        p1 = (gx + math.sin(math.radians(a1)) * r, gy - math.cos(math.radians(a1)) * r)
        return '<path d="M %.1f %.1f A %.1f %.1f 0 0 1 %.1f %.1f" fill="none" stroke="%s" stroke-width="%s"/>' % (p0 + (r, r) + p1 + (col, w))
    s += arc(-100, 40, 15, RAD_DK, 4) + arc(40, 100, 15, LED_R, 4)
    for a in range(-100, 101, 25):
        s += LN("M %.1f %.1f L %.1f %.1f" % (gx + math.sin(math.radians(a)) * 11, gy - math.cos(math.radians(a)) * 11,
                                             gx + math.sin(math.radians(a)) * 17, gy - math.cos(math.radians(a)) * 17), INK, 1.6)
    # a little trefoil below the pivot
    for a in (0, 120, 240):
        a0, a1 = math.radians(a - 28), math.radians(a + 28)
        s += '<path d="M %d %d L %.1f %.1f A 9 9 0 0 1 %.1f %.1f Z" fill="%s" opacity=".7"/>' % (
            gx, gy + 9, gx + math.sin(a0) * 9, gy + 9 - math.cos(a0) * 9, gx + math.sin(a1) * 9, gy + 9 - math.cos(a1) * 9, HAZ_K)
    s += EL(gx - 8, gy - 10, 6, 3, "#ffffff", 0, -35)
    return s

def chest_needle(k):
    """the needle wobbling up into the red"""
    gx, gy = GAUGE_C
    a = math.radians((18, 52, 78)[k])
    tx, ty = gx + math.sin(a) * 17, gy - math.cos(a) * 17
    d = "M %d %d L %.1f %.1f" % (gx, gy, tx, ty)
    # no cel shading: on a stroke this thin its highlight band washes the red out to pink
    return LN(d, INK, 5.5) + LN(d, LED_R, 3) + CI(gx, gy, 3.8, BRASS, 2)

def chest_dial():
    """the glow round the gauge: a blurred ring on the bezel (r 20 to 30) and only a faint tint on the
    glass, so the green-to-red scale, the ticks and the red needle stay readable while it pulses"""
    gx, gy = GAUGE_C
    ring = '<circle cx="%d" cy="%d" r="25" fill="none" stroke="%s" stroke-width="10"/>' % (gx, gy, RAD)
    return blur(ring) + '<circle cx="%d" cy="%d" r="14" fill="%s" opacity=".2"/>' % (gx, gy, RAD_L)

# ---------------------------------------------------------------- cape (side drapes)
# Only the outer strip of each drape shows beside the body (about x 30 to 58, left side; mirrored), and in
# the full set the pauldrons cover it above y 160, so the patchwork, the seam and the fallout sit there.
# 2 drippy fallout splotches per side: (x, y, rx, ry, turn, drip lengths), inside the hem, not on it
SPLOTCH = [(52, 143, 7, 5.5, -20, (6, 3)), (49, 192, 7, 5.5, 10, (5,))]
def splotch_path(x, y, rx, ry, rot, seed):
    rnd = random.Random(seed)
    pts = []
    for i in range(9):
        a = math.radians(i * 40 + rot)
        f = 0.7 + rnd.random() * 0.5
        pts.append((x + math.cos(a) * rx * f, y + math.sin(a) * ry * f))
    d = "M %.1f %.1f " % pts[0]
    for i in range(1, 10):
        p0, p1 = pts[i - 1], pts[i % 9]
        d += "Q %.1f %.1f %.1f %.1f " % (p0[0], p0[1], (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
    return d + "Z"

def drips(x, y, ry, lens, k=1.0):
    """the runs hanging off a splotch: a narrow tongue ending in a round drop"""
    out = []
    for j, L in enumerate(lens):
        dx = x + (-2.5 + 4.5 * j) * k
        top, end = y + ry * 0.4, y + ry * 0.4 + L * k
        w = 1.7 * k
        out.append(("M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (dx - w, top, dx - w * 0.7, end, dx + w * 0.7, end, dx + w, top), (dx, end, 2.3 * k)))
    return out

def splotch(X, i, x, y, rx, ry, rot, lens, side, outline=True):
    blob = splotch_path(X, y, rx, ry, rot, 40 + i + side * 7)
    runs = drips(X, y, ry, lens)
    s = ""
    if outline:     # the outline of the whole shape first, then the fill over it, so blob and runs read as one
        s += P(blob, RAD_DK, 3) + "".join(P(d, RAD_DK, 3) + CI(cx, cy, r, RAD_DK, 3) for d, (cx, cy, r) in runs)
    s += P(blob, RAD_DK, 0) + "".join(P(d, RAD_DK, 0) + CI(cx, cy, r, RAD_DK, 0) for d, (cx, cy, r) in runs)
    s += P(splotch_path(X, y - 0.5, rx * 0.6, ry * 0.6, rot, 50 + i), RAD, 0)
    s += "".join(CI(cx, cy - 0.4, r * 0.55, RAD, 0) for d, (cx, cy, r) in runs)
    return s

def cape():
    s = "".join(P(p, HIDE, 5) for p in DRAPE_OUT) + "".join(P(p, HIDE_D, 3) for p in DRAPE_IN)
    clip = '<clipPath id="gndrape"><path d="%s"/><path d="%s"/></clipPath>' % DRAPE_OUT
    pat = ""
    for side in (0, 1):
        X = lambda x: x if side == 0 else 256 - x
        quad = lambda pts: "M " + " L ".join("%.1f %.1f" % (X(x), y) for x, y in pts) + " Z"
        # a big scavenged gnome tarp patch (blue) and a canvas patch (sand) below it, overlapping a little
        tarp = [(28, 160), (54, 155), (57, 184), (30, 188)]
        canv = [(40, 182), (60, 180), (60, 203), (41, 205)]
        pat += P(quad(tarp), TARP, 3.5)
        pat += LN("M %.1f 166 L %.1f 181" % (X(37), X(39)), darker(TARP, 0.8), 2.2)            # a fold in the tarp
        pat += LN("M %.1f 163 L %.1f 162" % (X(33), X(48)), light(TARP, 0.35), 2)               # its shine
        pat += P(quad(canv), CANVAS_C, 3.5)
        pat += LN("M %.1f 188 L %.1f 187" % (X(45), X(56)), darker(CANVAS_C, 0.82), 1.8)
        # one bold wire seam stitching the tarp on: a steel wire along its top and inner edge, with cross stitches
        seam = [(29, 158.5), (54.5, 153.5), (57.5, 183)]
        d = "M " + " L ".join("%.1f %.1f" % (X(x), y) for x, y in seam)
        pat += LN(d, INK, 4.5) + LN(d, STEEL_L, 2.2)
        for (x0, y0), (x1, y1) in zip(seam, seam[1:]):
            L = math.hypot(x1 - x0, y1 - y0)
            nx, ny = -(y1 - y0) / L, (x1 - x0) / L
            ux, uy = (x1 - x0) / L, (y1 - y0) / L
            for t in (0.2, 0.5, 0.8):
                # slanted cross stitches, so it reads as wire stitching, not a ladder
                cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                ax, ay = nx * 4 + ux * 2, ny * 4 + uy * 2
                st = "M %.1f %.1f L %.1f %.1f" % (X(cx - ax), cy - ay, X(cx + ax), cy + ay)
                pat += LN(st, INK, 3.4) + LN(st, STEEL_L, 1.5)
        # the hazard-striped hem along the bottom edge only (the hide shows above it)
        hem = qpts((29, 191), (39, 208), (62, 204), 10)
        dh = "M " + " L ".join("%.1f %.1f" % (X(x), y) for x, y in hem)
        pat += LN(dh, INK, 9) + LN(dh, HAZ_Y, 6)
        pat += '<path d="%s" fill="none" stroke="%s" stroke-width="6" stroke-dasharray="4 4"/>' % (dh, HAZ_K)
        # the lime fallout splotches, dripping
        for i, (x, y, rx, ry, rot, lens) in enumerate(SPLOTCH):
            pat += splotch(X(x), i, x, y, rx, ry, rot, lens, side)
    s += clip + '<g clip-path="url(#gndrape)">%s</g>' % pat
    for p in DRAPE_OUT: s += P(p, "none", 5)
    return s

def cape_splotches():
    s = ""
    for side in (0, 1):
        for i, (x, y, rx, ry, rot, lens) in enumerate(SPLOTCH):
            X = x if side == 0 else 256 - x
            s += blur(EL(X, y + 2, rx + 2, ry + 4, RAD, 0))
            s += P(splotch_path(X, y - 0.5, rx * 0.6, ry * 0.6, rot, 50 + i), RAD_L, 0)
            s += "".join(CI(cx, cy - 0.4, r * 0.55, RAD_L, 0) for d, (cx, cy, r) in drips(X, y, ry, lens))
    return s

# ---------------------------------------------------------------- arc wrench (right paw)
JAW_L, JAW_R = (-13, -170), (13, -162)      # the electrodes on the inner faces of the jaw tips
def wrench():
    s = ""
    # the handle, rounded at the end with a hanging hole
    s += P("M -8 -98 L 8 -98 L 9 30 Q 0 42 -9 30 Z", BRASS, 4.5)
    s += LN("M -3 -92 L -3 26", BRASS_L, 2.5)
    s += CI(0, 26, 4, INK, 0)
    # the copper coil wrapped round the handle
    for y in range(-80, -26, 7):
        s += P("M -11 %d Q 0 %d 11 %d L 11 %d Q 0 %d -11 %d Z" % (y + 2, y - 3, y - 2, y + 3, y + 2, y + 7), COPPER, 2.2)
        s += LN("M -8 %d Q -2 %d 4 %d" % (y + 2, y - 1, y - 1), COPPER_L, 1.3)
    # the head: a fixed jaw on the left, an adjustable jaw on the right, open at the top
    head = ("M -9 -96 Q -32 -102 -32 -130 L -30 -176 Q -22 -188 -13 -178 L -13 -150 L 13 -150 L 13 -168 "
            "Q 22 -178 30 -168 L 30 -130 Q 30 -102 9 -96 Z")
    s += P(head, BRASS, 5)
    s += LN("M -24 -122 L -23 -172", BRASS_L, 3.5)
    s += LN("M 13 -140 L 30 -140", INK, 3)                       # the movable jaw's seam
    # the worm screw that opens the jaw
    s += RC(2, -136, 24, 11, STEEL_L, 4, 3.5)
    for x in (7, 12, 17, 22):
        s += LN("M %d -135 L %d -126" % (x, x - 2), STEEL_DK, 2)
    s += rivet(-20, -110, 2.8, BRASS_L) + rivet(18, -110, 2.8, BRASS_L)
    # copper electrodes on the inner faces of the jaw tips
    for (x, y), sx in ((JAW_L, 1), (JAW_R, -1)):
        s += EL(x + sx * 2, y, 4.5, 5.5, COPPER, 2.5) + CI(x + sx * 3, y - 1, 1.6, COPPER_L, 0)
    return RHAND(s)

def zig(rnd, p0, p1, n=4, jag=4, alt=False):
    """a jagged line from p0 to p1; alt=True swings it to alternate sides (sharp lightning teeth)"""
    pts = [p0]
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    sg = rnd.choice((-1, 1))
    for i in range(1, n):
        t = (i + (rnd.uniform(-0.3, 0.3) if alt else 0)) / float(n)
        o = sg * rnd.uniform(0.3, 1.0) * jag if alt else rnd.uniform(-jag, jag)
        sg = -sg
        pts.append((p0[0] + dx * t + nx * o, p0[1] + dy * t + ny * o))
    pts.append(p1)
    return "M " + " L ".join("%.1f %.1f" % p for p in pts)

def wrench_arc(k):
    """frame k of the arc: 2 or 3 short, very jagged strands straight across the gap (different every
    frame), white-hot blobs on the electrodes and a few tiny spark ticks flicking out of the jaw. The
    ticks are in the frames so they follow the paw with the wrench."""
    rnd = random.Random(910 + 7 * k)
    a, b = (JAW_L[0] + 4, JAW_L[1]), (JAW_R[0] - 4, JAW_R[1])
    s = blur(EL((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0 - 4, 15, 15, RAD, 0))
    strands = []
    for j in range((3, 2, 3, 2)[k % 4]):
        p0 = (a[0], a[1] + rnd.uniform(-3, 3))
        p1 = (b[0], b[1] + rnd.uniform(-3, 3))
        strands.append((zig(rnd, p0, p1, n=5, jag=7.5, alt=True), 2.2 if j == 0 else 1.5))
    # a tiny stray branch flicking outward over a jaw tip (left or right, never up out of the gap)
    side = (-1, 1, 1, -1)[k % 4]
    e = a if side < 0 else b
    t0 = (e[0] + side * 1, e[1] - 3)
    t1 = (e[0] + side * 5, e[1] - 9)
    tip = (e[0] + side * 11, e[1] - 6 + rnd.uniform(-2, 2))
    stray = "M %.1f %.1f L %.1f %.1f L %.1f %.1f" % (t0 + t1 + tip)
    for d, w in strands + [(stray, 1.3)]:
        s += LN(d, RAD_DK, w + 2.6) + LN(d, RAD, w + 1) + LN(d, RAD_L, w)
    # white-hot blobs on the electrodes
    for (x, y) in (a, b):
        s += CI(x, y, 5, RAD_L, 0) + CI(x, y, 3.4, "#ffffff", 0)
    # spark ticks: short white-lime dashes popping off round the jaw tips, different every frame
    for sx in (-1, 1):
        cx, cy = sx * rnd.uniform(15, 24), -172 - rnd.uniform(0, 8)
        ang = math.atan2(cy + 166, cx) + rnd.uniform(-0.4, 0.4)
        L = rnd.uniform(4, 6.5)
        d = "M %.1f %.1f L %.1f %.1f" % (cx, cy, cx + math.cos(ang) * L, cy + math.sin(ang) * L)
        s += LN(d, RAD, 3.2) + LN(d, "#ffffff", 1.6)
    return RHAND(s)

# ---------------------------------------------------------------- aura: the clockwork heart of Gnomeregan
RING = (128, 128, 98, 18)       # centre, radius, teeth: a big cog ring behind the cat
# warning lamps fixed on the ring's teeth (the ring turns under them): two at the sides, below the
# pauldrons and outside the cape, and one at the bottom, below the paws. Body space; the blink glints sit
# on their canvas points exactly, so a light only ever comes on in a lamp.
LAMPS = []
for _deg in (-108, 108, 180):
    LAMPS.append((round(128 + 106 * math.sin(math.radians(_deg)), 1), round(128 - 106 * math.cos(math.radians(_deg)), 1)))
LAMPS_C = [(2 * x, 2 * y + 32) for x, y in LAMPS]

def lamp(x, y):
    """a warning lamp: a dark socket with a brass bezel and dark red glass (the glint lights it)"""
    return (CI(x, y, 8, BRASS_D, 3) + CI(x, y, 5.6, HAZ_K, 0) + CI(x, y, 4.2, "#7a1515", 0)
            + CI(x - 1.4, y - 1.6, 1.3, "#d07070", 0))
def aura_ring(k):
    cx, cy, r, n = RING
    rot = k * (360.0 / n) / 4.0
    outer = cog_outline(cx, cy, r, n, rot, 12)
    hole = r - 16
    # the ring as one even-odd shape: teeth outside, open in the middle
    ring = '<path d="%s M %.1f %.1f A %.1f %.1f 0 1 0 %.1f %.1f A %.1f %.1f 0 1 0 %.1f %.1f Z" fill="%s" fill-rule="evenodd" stroke="%s" stroke-width="4.5" stroke-linejoin="round"/>' % (
        outer, cx - hole, cy, hole, hole, cx + hole, cy, hole, hole, cx - hole, cy, BRASS, INK)
    s = ring
    s += '<circle cx="%d" cy="%d" r="%.1f" fill="none" stroke="%s" stroke-width="5"/>' % (cx, cy, r - 8, BRASS_D)
    s += '<circle cx="%d" cy="%d" r="%.1f" fill="none" stroke="%s" stroke-width="2"/>' % (cx, cy, r - 3, BRASS_L)
    for i in range(n):
        ang = math.radians(rot + (i + 0.5) * 360.0 / n)
        s += CI(cx + math.sin(ang) * (r - 8), cy - math.cos(ang) * (r - 8), 2.6, STEEL_L, 1.6)
    s += "".join(lamp(x, y) for x, y in LAMPS)
    # a soft lime haze on the inner edge (radiation leaking from the core)
    s = blur('<circle cx="%d" cy="%d" r="%.1f" fill="none" stroke="%s" stroke-width="10" opacity=".6"/>' % (cx, cy, hole + 2, RAD)) + s
    return (s, True)

SET = {
    "key": "gnomer", "name": "Gnomeregan", "zone": "gnomer", "lua": "Gnomeregan", "file": "gnomeregan",
    "about": "Gnomeregan set: gnome engineering in brass and riveted steel, with gears that really turn, blinking warning lights and leaked radiation. The whole set comes from finishing Gnomeregan.",
    "preview_fur": "fur_bluesmoke",
    "pieces": [
        {"id": "set_gnomer_helm", "slot": "head", "kind": "head", "art": "gnomer_helm", "name": "Thermaplugg's Mekgineer Helm", "rarity": 5,
         "icon": "INV_Misc_Head_Gnome_01", "boss": "Mekgineer Thermaplugg", "word": "helm",
         "svg": helm(), "layers": dict(frames("cog", 4, helm_cog), lenses=helm_lenses(), led=led_sprite()),
         "anim": [
             {"kind": "flip", "keys": [K("gnomer_helm", "cog%d" % i) for i in range(1, 5)], "fps": 8},
             {"kind": "pulse", "key": K("gnomer_helm", "lenses"), "a": [0.3, 1.0], "speed": 2.4, "color": C_RAD, "blend": "ADD"},
             {"kind": "glint", "sprite": LED, "n": 1, "spots": [[344, 15, 348, 20]], "size": [56, 66], "life": 0.3, "gap": [0.4, 0.6],
              "color": C_LED_R, "blend": "ADD", "at": "front"},
             {"kind": "glint", "sprite": LED, "n": 1, "spots": [[LEDC_H[0] - 2, LEDC_H[1] - 2, LEDC_H[0] + 2, LEDC_H[1] + 2]], "size": [42, 52], "life": 0.3, "gap": [0.7, 1.1],
              "color": C_LED_G, "blend": "BLEND", "at": "front"},
         ]},
        {"id": "set_gnomer_shoulders", "slot": "shoulder", "kind": "shoulder", "art": "gnomer_shoulders", "name": "Pummeler's Piston Pauldrons", "rarity": 4,
         "icon": "INV_Shoulder_22", "boss": "Crowd Pummeler 9-60", "word": "shoulders",
         "svg": pauldron(), "layers": frames("piston", 3, pauldron_piston),
         "anim": [
             {"kind": "flip", "keys": [K("gnomer_shoulders", "piston%d" % i) for i in range(1, 4)], "fps": 6},
             {"kind": "glint", "sprite": LED, "n": 2, "spots": [[82, 294, 86, 298], [426, 294, 430, 298]], "size": [44, 54], "life": 0.28,
              "gap": [0.5, 1.0], "color": C_LED_R, "blend": "BLEND", "at": "front"},
         ]},
        {"id": "set_gnomer_chest", "slot": "chest", "kind": "chest", "art": "gnomer_chest", "name": "Ambassador's Lead-Lined Rad Vest", "rarity": 4,
         "icon": "INV_Chest_Chain_13", "boss": "Dark Iron Ambassador", "word": "vest",
         "svg": chest(), "layers": dict(frames("needle", 3, chest_needle), dial=chest_dial()),
         "anim": [
             {"kind": "pulse", "key": K("gnomer_chest", "dial"), "a": [0.25, 0.9], "speed": 2, "color": C_RAD, "blend": "ADD", "flicker": True},
             # the needle on its own level just above the vest's layers (the belt's), so the glow never covers it
             {"kind": "flip", "keys": [K("gnomer_chest", "needle%d" % i) for i in range(1, 4)], "fps": 5, "at": "belt"},
         ]},
        {"id": "set_gnomer_cape", "slot": "back", "kind": "back", "art": "gnomer_cape", "name": "Grubbis' Fallout Drape", "rarity": 4,
         "icon": "INV_Misc_Cape_07", "boss": "Grubbis", "word": "cape",
         "svg": cape(), "layers": {"splotches": cape_splotches()},
         "anim": [
             {"kind": "pulse", "key": K("gnomer_cape", "splotches"), "a": [0.2, 0.8], "speed": 1.6, "color": C_RAD, "blend": "ADD", "flicker": True},
             {"kind": "particles", "sprite": "a_glow", "n": 2, "box": [30, 300, 100, 420], "vx": [-6, 6], "vy": [-24, -10], "life": [1.2, 1.8],
              "size": [14, 22], "color": C_RAD, "color2": C_RAD_DK, "alpha": 0.8, "grow": 0.5, "blend": "ADD", "at": "behind"},
             {"kind": "particles", "sprite": "a_glow", "n": 2, "box": [412, 300, 482, 420], "vx": [-6, 6], "vy": [-24, -10], "life": [1.2, 1.8],
              "size": [14, 22], "color": C_RAD, "color2": C_RAD_DK, "alpha": 0.8, "grow": 0.5, "blend": "ADD", "at": "behind"},
         ]},
        {"id": "set_gnomer_wrench", "slot": "main", "kind": "weapon", "art": "gnomer_wrench", "name": "Electrocutioner's Arc Wrench", "rarity": 5,
         "icon": "INV_Misc_Wrench_01", "boss": "Electrocutioner 6000", "word": "wrench",
         "svg": wrench(), "layers": frames("arc", 4, wrench_arc),
         "anim": [
             {"kind": "flip", "keys": [K("gnomer_wrench", "arc%d" % i) for i in range(1, 5)], "fps": 10},
         ]},
        {"id": "set_gnomer_aura", "slot": "effect", "kind": "effect", "art": "fx_gnomer_fallout", "name": "Viscous Fallout's Radiance", "rarity": 4,
         "icon": "INV_Misc_Gear_01", "boss": "Viscous Fallout", "word": "aura", "glow": (0.7, 1.0, 0.2),
         "fx": {"layer": "back", "anim": "spinslow"},
         "layers": frames("ring", 4, aura_ring),
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": C_RAD, "a": [0.2, 0.55], "speed": 2.2, "blend": "ADD", "flicker": True, "at": "behind"},
             {"kind": "flip", "keys": [K("fx_gnomer_fallout", "ring%d" % i) for i in range(1, 5)], "fps": 6, "at": "behind"},
             {"kind": "particles", "sprite": "a_spark", "n": 6, "box": [60, 300, 452, 460], "vx": [-20, 20], "vy": [-90, -45], "life": [0.6, 1.1],
              "size": [8, 13], "color": [0.85, 1, 0.35], "color2": [0.4, 0.9, 0.15], "blend": "ADD", "at": "front"},
             {"kind": "particles", "sprite": "a_glow", "n": 4, "box": [60, 200, 452, 440], "vx": [-6, 6], "vy": [-24, -10], "life": [1.4, 2.2],
              "size": [16, 26], "grow": 0.6, "color": C_RAD, "alpha": 0.6, "blend": "ADD", "at": "behind"},
             {"kind": "glint", "sprite": LED, "n": 3, "spots": [[x - 2, y - 2, x + 2, y + 2] for x, y in LAMPS_C], "size": [34, 42], "life": 0.25, "gap": [0.3, 0.9],
              "color": C_LED_R, "blend": "ADD", "at": "front"},
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
