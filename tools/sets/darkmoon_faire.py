"""Darkmoon Carnival set (1.8.0, a Faire set, Epic): Silas Darkmoon's ringmaster look in Darkmoon purple,
carnival red and brass. A tilted ringmaster's top hat with a crescent-moon buckle and a tarot card and a
Prize Ticket in its band, a red carnival tailcoat with purple lapels and brass buttons, Silas's striped
tent-cloth cape with brass moons along its hem, a juggling pin in the paw with two more tumbling over it,
Sayge's crystal ball on a brass stand with mist turning inside, an aura of falling Prize Tickets and
confetti, and two tap effects: tarot cards in the four deck colours and Prize Tickets popping from the paw.
No zone, bosses, recipes or chests: Sayge's Darkmoon Deck features two pieces each fortnight
(FaireData.lua F.CARNIVAL, FaireContent.lua), and Lhara sells the ones you missed.
  python3 tools/sets/darkmoon_faire.py            -> Art/v/k_dmf_*.tga, Art/v/t_dmf_*.tga, Art/dmf_*.tga, Sets/DarkmoonFaire.lua
  python3 tools/set_preview.py tools/sets/darkmoon_faire.py <out>   -> animated preview
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: Darkmoon purple, carnival red, brass, cream, the four deck colours
PUR, PUR2, PUR3, PURD = "#5a2d8c", "#7b47b8", "#a77de0", "#3a1b5e"
RED, RED2, REDD = "#d23a3f", "#f0646a", "#9c2230"
BRASS, BRASS2, BRASS3, BRASSD = "#f2c14e", "#ffe08a", "#fff4c8", "#c48a2a"
NIGHT, NIGHT2 = "#2a2036", "#41344f"
CREAM = "#fff3dc"
DECKS = [("#4d94ff", "#bcd8ff"), ("#3fd6bf", "#c4f7ee"), ("#b462ff", "#e6cdff"), ("#ffb83a", "#ffe9b8")]
GLOWP = "#c98cff"
BRASSC = [1.0, 0.85, 0.42]
PURC = [0.78, 0.55, 1.0]

WIDEBLUR = ('<defs><filter id="wblur%s" filterUnits="userSpaceOnUse" x="-400" y="-400" width="1100" height="1100">'
            '<feGaussianBlur stdDeviation="%s"/></filter></defs>')
def blur(s, sd=5):
    tag = str(sd).replace(".", "_")
    return (WIDEBLUR % (tag, sd)) + '<g filter="url(#wblur%s)">%s</g>' % (tag, s)

def sprite(inner, S=32):
    """a small particle sprite: the drawing centred in an exact S x S box (faint corner dots fix the crop)"""
    dots = ('<rect x="2" y="2" width="1" height="1" fill="#fff" opacity=".03"/>'
            '<rect x="%d" y="%d" width="1" height="1" fill="#fff" opacity=".03"/>' % (1 + S, 1 + S))
    return '<g transform="translate(%.1f %.1f)">%s</g>%s' % (2 + S / 2.0, 2 + S / 2.0, inner, dots)

def rot(x, y, ang, s, sc=1.0):
    return '<g transform="translate(%.1f %.1f) rotate(%.1f) scale(%.3f)">%s</g>' % (x, y, ang, sc, s)

# canvas helpers: a point in head space / body space / the right paw -> the 512 canvas (for particle boxes)
def hc(x, y): return [round(2 * (128 + (x - 128) * 0.8)), round(2 * (16 + (y - 28) * 0.8 + 16))]
def bc(x, y): return [round(2 * x), round(2 * (y + 16))]
def rc(x, y):
    a = math.radians(14)
    return bc(166 + x * math.cos(a) - y * math.sin(a), 200 + x * math.sin(a) + y * math.cos(a))
def box(p, q): return [min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1])]

def star4(x, y, r, fill=BRASS3, ink=2.5, thin=0.3):
    t = r * thin
    d = "M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
        x, y - r, x + t, y - t, x + r, y, x + t, y + t, x, y + r, x - t, y + t, x - r, y, x - t, y - t, x, y - r)
    return P(d, fill, ink)

def star5(x, y, r, fill=BRASS, ink=2.5, rot_=0, inner=0.45):
    pts = []
    for i in range(10):
        a = math.radians(rot_ - 90 + i * 36)
        rr = r if i % 2 == 0 else r * inner
        pts.append("%.1f %.1f" % (x + rr * math.cos(a), y + rr * math.sin(a)))
    return P("M " + " L ".join(pts) + " Z", fill, ink)

def moon_d(x, y, r, phase=0.55):
    """a crescent moon facing right, centred on (x, y)"""
    return ("M %.1f %.1f A %.1f %.1f 0 1 0 %.1f %.1f A %.1f %.1f 0 1 1 %.1f %.1f Z" %
            (x + r * 0.2, y - r * 0.98, r, r, x + r * 0.2, y + r * 0.98, r * phase * 1.4, r * 0.98 * 1.02, x + r * 0.2, y - r * 0.98))

def ticket(w=26, h=14, col=RED, col2=RED2, ink=2.4, text=True):
    """a Darkmoon Prize Ticket centred on (0, 0): notched corners, a perforated stub and a little star"""
    x0, y0, x1, y1, n = -w / 2, -h / 2, w / 2, h / 2, h * 0.22
    d = ("M %.1f %.1f L %.1f %.1f A %.1f %.1f 0 0 0 %.1f %.1f L %.1f %.1f A %.1f %.1f 0 0 0 %.1f %.1f "
         "L %.1f %.1f A %.1f %.1f 0 0 0 %.1f %.1f L %.1f %.1f A %.1f %.1f 0 0 0 %.1f %.1f Z") % (
        x0 + n, y0, x1 - n, y0, n, n, x1, y0 + n, x1, y1 - n, n, n, x1 - n, y1, x0 + n, y1, n, n, x0, y1 - n, x0, y0 + n, n, n, x0 + n, y0)
    s = P(d, col, ink)
    s += '<path d="M %.1f %.1f L %.1f %.1f" stroke="%s" stroke-width="1.3" stroke-dasharray="1.6 1.8" opacity=".8"/>' % (x1 - w * 0.3, y0 + 1.5, x1 - w * 0.3, y1 - 1.5, INK)
    s += '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" opacity=".55"/>' % (x0 + w * 0.1, y0 + h * 0.22, w * 0.5, h * 0.56, col2)
    if text:
        s += star5(x1 - w * 0.15, 0, h * 0.24, BRASS2, 0.9)
    return s

def tarot(col, col2, w=20, h=30, ink=2.4, emblem=True):
    """a little tarot card centred on (0, 0): the deck's colour, a cream face and a star emblem"""
    s = RC(-w / 2, -h / 2, w, h, col, 3.5, ink)
    s += RC(-w / 2 + 3, -h / 2 + 3, w - 6, h - 6, col2, 2, 1.2)
    if emblem:
        s += star4(0, -1, w * 0.3, "#ffffff", 1.4, 0.32)
        s += CI(0, h * 0.3, w * 0.07, col, 0)
    return s

# ---------------------------------------------------------------- the ringmaster's top hat (head space)
TILT = 'transform="rotate(-7 128 70)"'
BRIM = (128, 70, 80, 15)
CROWN = "M 86 64 L 80 -6 Q 128 -18 176 -6 L 170 64 Q 128 74 86 64 Z"
BAND = "M 85 50 Q 128 60 171 50 L 170 64 Q 128 74 86 64 Z"
BUCKLE = (128, 59)

def hat():
    s = '<g %s>' % TILT
    cx, cy, rx, ry = BRIM
    # the brim behind, the crown, the brim's front lip
    s += EL(cx, cy, rx, ry, NIGHT, 5)
    s += P(CROWN, NIGHT, 5)
    s += '<clipPath id="dmfhat"><path d="%s"/></clipPath>' % CROWN
    # a soft purple sheen down the left of the crown and a darker right side
    s += '<g clip-path="url(#dmfhat)">%s%s%s</g>' % (
        P("M 80 -10 L 104 -14 L 104 70 L 80 70 Z", NIGHT2, 0),
        P("M 156 -14 L 180 -10 L 180 70 L 156 70 Z", "#1c1526", 0),
        LN("M 94 -4 L 98 46", "#6a5a80", 3.5, .7))
    s += P(CROWN, "none", 5)
    # the top of the crown: an oval lid
    s += EL(128, -9, 48, 8.5, "#352a44", 4)
    s += LN("M 92 -12 Q 128 -20 164 -12", "#5a4a70", 2, .8)
    # the band: Darkmoon purple with brass piping, a tarot card and a Prize Ticket tucked in
    s += P(BAND, PUR, 4)
    s += LN("M 86 52 Q 128 62 170 52", BRASS2, 2, .9) + LN("M 87 62 Q 128 72 169 62", BRASSD, 1.8, .8)
    s += rot(98, 42, -14, tarot(DECKS[2][0], DECKS[2][1], 18, 28, 2.6))
    s += rot(158, 40, 18, ticket(30, 15, RED, RED2, 2.6))
    # the brass crescent-moon buckle with a star
    bx, by = BUCKLE
    s += RC(bx - 13, by - 10, 26, 20, BRASS, 4, 3.5) + RC(bx - 8, by - 5.5, 16, 11, PUR, 2, 2)
    s += P(moon_d(bx - 1.5, by, 4.8), BRASS3, 1.4) + star4(bx + 4, by - 1.5, 2.6, BRASS3, 0, 0.3)
    # the brim's front edge over the crown's foot
    s += P("M %.1f %.1f Q %.1f %.1f %.1f %.1f Q %.1f %.1f %.1f %.1f Z" % (
        cx - rx, cy, cx, cy + ry * 2.1, cx + rx, cy, cx, cy + ry * 1.1, cx - rx, cy), "#1f1829", 4.5)
    s += LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (cx - rx + 8, cy + 4, cx, cy + ry * 1.75, cx + rx - 8, cy + 4), PUR3, 2, .65)
    # a little brass star pinned on the side of the crown
    s += star5(150, 14, 6, BRASS, 2)
    s += '</g>'
    return HEAD(s)

def hat_band():
    return HEAD('<g %s>%s</g>' % (TILT, P(BAND, "#ffffff", 0) + RC(BUCKLE[0] - 13, BUCKLE[1] - 10, 26, 20, "#ffffff", 4, 0)))

def hat_glow():
    bx, by = BUCKLE
    s = blur(CI(bx, by, 14, BRASS2, 0), 5) + blur(star5(150, 14, 7, BRASS2, 0), 3)
    s += P(moon_d(bx - 1.5, by, 4.2), "#ffffff", 0) + star4(150, 14, 4, "#ffffff", 0, 0.24)
    return HEAD('<g %s>%s</g>' % (TILT, s))

# ---------------------------------------------------------------- the carnival tailcoat (body space)
LAPEL_L = "M 104 118 L 128 160 L 118 196 Q 102 168 92 124 Z"
TRIM = "M 76 116 Q 60 160 62 212"
def coat():
    s = P(BODY_OUT, RED, 5)
    s += '<g clip-path="url(#chestclip)">%s%s</g>' % (
        P("M 54 214 Q 60 160 80 118 L 54 118 Z", REDD, 0), P("M 202 214 Q 196 160 176 118 L 202 118 Z", REDD, 0))
    # the shirt front, a black bow tie and a brass moon pin
    s += P("M 104 118 Q 128 126 152 118 L 140 180 L 128 196 L 116 180 Z", CREAM, 3.5)
    for y in (146, 164):
        s += CI(128, y, 2.4, NIGHT, 0)
    s += P("M 128 132 L 112 124 L 112 142 Z", NIGHT, 3) + P("M 128 132 L 144 124 L 144 142 Z", NIGHT, 3) + CI(128, 132, 4, PUR, 2.5)
    # the purple lapels with brass piping
    for side in (1, -1):
        lap = LAPEL_L if side == 1 else mirror(P(LAPEL_L, PUR, 4), 128)
        if side == 1: s += P(LAPEL_L, PUR, 4) + LN("M 106 124 L 126 160", PUR3, 1.8, .7)
        else: s += lap + mirror(LN("M 106 124 L 126 160", PUR3, 1.8, .7), 128)
    # double-breasted brass buttons and the hem's brass trim
    for x in (100, 156):
        for y in (176, 196):
            s += CI(x, y, 4.6, BRASS, 2.6) + CI(x - 1.4, y - 1.4, 1.4, BRASS3, 0)
    s += LN("M 62 206 Q 128 222 194 206", INK, 9) + LN("M 62 206 Q 128 222 194 206", BRASS, 5) + LN("M 64 205 Q 128 220 192 205", BRASS3, 1.4, .7)
    # tails of the coat peeking out at the hips, and a moon brooch on the chest
    for sx in (-1, 1):
        x = 128 + sx * 64
        s += P("M %d 200 Q %d 222 %d 232 Q %d 222 %d 204 Z" % (x, x + sx * 6, x + sx * 2, x - sx * 12, x - sx * 16), REDD, 3.5)
    s += CI(156, 140, 8, BRASS, 3) + P(moon_d(155, 140, 5), PUR, 1.4)
    return s

def coat_brass():
    s = LN("M 62 206 Q 128 222 194 206", "#ffffff", 6) + CI(156, 140, 8, "#ffffff", 0)
    for x in (100, 156):
        for y in (176, 196):
            s += CI(x, y, 5, "#ffffff", 0)
    return s

def coat_glow():
    s = blur(CI(156, 140, 11, BRASS2, 0), 4) + blur(CI(128, 132, 6, GLOWP, 0), 3)
    return s + P(moon_d(155, 140, 4.2), "#ffffff", 0)

# ---------------------------------------------------------------- Silas's cape: striped tent cloth (side drapes)
def edge_d(side, inset=4):
    pts = qpts(*side, n=10)
    return "M " + " L ".join("%.1f %.1f" % (x + (inset if x < 128 else -inset), y) for x, y in pts)

def cape():
    s = "".join(P(p, PUR, 5) for p in DRAPE_OUT)
    s += '<clipPath id="dmfdrape"><path d="%s"/><path d="%s"/></clipPath>' % DRAPE_OUT
    # the tent-cloth stripes: purple and night, fanning down the drape
    stripes = ""
    for sx in (-1, 1):
        for k in range(5):
            x0 = 128 + sx * (54 + k * 14)
            x1 = 128 + sx * (40 + k * 22)
            d = "M %d 100 L %d 100 L %d 230 L %d 230 Z" % (x0, x0 + sx * 7, x1 + sx * 11, x1)
            stripes += P(d, NIGHT, 0)
    s += '<g clip-path="url(#dmfdrape)">%s</g>' % stripes
    s += "".join(P(p, "#2b1645", 3) for p in DRAPE_IN)
    s += '<g clip-path="url(#dmfdrape)">%s</g>' % "".join(CI(x, y, r, CREAM, 0) for x, y, r in (
        (48, 150, 1.4), (60, 176, 1.1), (42, 186, 1.5), (208, 150, 1.4), (196, 176, 1.1), (214, 186, 1.5)))
    for p in DRAPE_OUT: s += P(p, "none", 5)
    # a brass edge with crescent moons and red tassels along the hem
    for side in DRAPE_EDGE:
        d = edge_d(side)
        s += LN(d, INK, 10) + LN(d, BRASS, 5.5) + LN(d, BRASS3, 1.4, .7)
        for i, (x, y) in enumerate(qpts(*side, n=5)[1:]):
            out = -1 if x < 128 else 1
            s += P(moon_d(x - out * 3, y, 5.2 if i % 2 == 0 else 4.2), BRASS2, 2)
    for sx in (-1, 1):
        for k, (x, y) in enumerate(((128 + sx * 96, 206), (128 + sx * 84, 211), (128 + sx * 72, 210))):
            s += LN("M %d %d L %d %d" % (x, y, x, y + 7), BRASSD, 2) + P("M %d %d L %d %d L %d %d Z" % (x - 4, y + 16, x, y + 6, x + 4, y + 16), RED, 2)
        # brass moon clasps at the shoulders
        x = 128 + sx * 52
        s += CI(x, 113, 9, BRASS, 3.2) + P(moon_d(x - 1, 113, 5.5), PUR, 1.4)
    return s

def cape_mask():
    return "".join(P(p, "#ffffff", 0) for p in DRAPE_OUT)

def cape_glow():
    s = ""
    for side in DRAPE_EDGE:
        s += blur(LN(edge_d(side), GLOWP, 8), 4)
    for sx in (-1, 1):
        s += blur(CI(128 + sx * 52, 113, 10, BRASS2, 0), 4)
    return s

# ---------------------------------------------------------------- the juggling pins (right paw)
def pin(stripe=RED, band=PUR, sc=1.0):
    """a juggling pin: grip at 0, bulb up (negative y)"""
    body = "M -4 6 L -4 -18 Q -14 -34 -12 -52 Q -10 -68 0 -70 Q 10 -68 12 -52 Q 14 -34 4 -18 L 4 6 Q 0 10 -4 6 Z"
    s = P(body, CREAM, 4)
    s += '<clipPath id="dmfpin%s"><path d="%s"/></clipPath>' % (stripe[1:], body)
    s += '<g clip-path="url(#dmfpin%s)">%s</g>' % (stripe[1:],
        P("M -16 -46 L 16 -54 L 16 -44 L -16 -36 Z", stripe, 0) + P("M -16 -30 L 16 -38 L 16 -32 L -16 -24 Z", band, 0)
        + LN("M -6 -62 Q -9 -50 -6 -38", "#ffffff", 3, .8))
    s += P(body, "none", 4)
    s += EL(0, 8, 6, 4, stripe, 3) + star4(0, -58, 4.5, BRASS2, 1.4, 0.3)
    return s if sc == 1.0 else '<g transform="scale(%.3f)">%s</g>' % (sc, s)

def pins():
    return RHAND(pin(RED, PUR, 1.25))

def pin_mask():
    return RHAND('<g transform="scale(1.25)">%s</g>' % P("M -4 6 L -4 -18 Q -14 -34 -12 -52 Q -10 -68 0 -70 Q 10 -68 12 -52 Q 14 -34 4 -18 L 4 6 Z", "#ffffff", 0))

def juggle(k):
    """two more pins tumbling round a loop beside the head, by the cat's right cheek: 4 frames,
    each pin a quarter of the way round and a quarter turn on (loops)"""
    s = ""
    for j, (col, band) in enumerate(((DECKS[0][0], RED), (BRASS, PUR))):
        t = (k / 4.0 + j * 0.5) % 1.0
        a = 2 * math.pi * t
        x = 18 + 20 * math.cos(a)
        y = -120 + 36 * math.sin(a)
        s += rot(x, y, t * 360 + j * 90, '<g transform="translate(0 32)">%s</g>' % pin(col, band), 0.72)
    return RHAND(s)

def pin_glow():
    return RHAND(blur(CI(0, -72, 9, BRASS2, 0), 4) + star4(0, -72, 3, "#ffffff", 0, 0.28))

# ---------------------------------------------------------------- Sayge's crystal ball (left paw)
BALL = (88, 146, 25)
def ball():
    x, y, r = BALL
    # a brass stand with three claws, the ball, its mist and shine
    s = P("M %d %d L %d %d Q %d %d %d %d Z" % (x - 22, y + 44, x + 22, y + 44, x + 18, y + 28, x - 18, y + 28), PUR, 4)
    s += P("M %d %d Q %d %d %d %d L %d %d Q %d %d %d %d Z" % (x - 18, y + 30, x - 14, y + 20, x - 4, y + 22, x + 4, y + 22, x + 14, y + 20, x + 18, y + 30), BRASS, 4)
    s += RC(x - 24, y + 40, 48, 9, BRASSD, 3, 3.5) + LN("M %d %d L %d %d" % (x - 20, y + 43, x + 20, y + 43), BRASS3, 1.4, .7)
    s += CI(x, y, r, "#8b5ad6", 4.5)
    s += '<clipPath id="dmfball"><circle cx="%d" cy="%d" r="%d"/></clipPath>' % (x, y, r)
    s += '<g clip-path="url(#dmfball)">%s</g>' % (
        CI(x + 8, y + 10, r * 0.9, "#5b2d9c", 0)
        + '<path d="M %d %d Q %d %d %d %d Q %d %d %d %d" fill="none" stroke="#e7c9ff" stroke-width="3" opacity=".7"/>' % (
            x - 18, y + 6, x - 6, y - 6, x + 4, y + 4, x + 12, y + 12, x + 20, y - 2)
        + star4(x - 4, y - 2, 4, "#ffffff", 0, 0.28))
    s += CI(x, y, r, "none", 4.5)
    s += EL(x - 9, y - 11, 7, 4.5, "#ffffff", 0, -35) + CI(x + 10, y - 14, 2, "#ffffff", 0)
    for dx in (-15, 0, 15):
        s += P("M %d %d L %d %d L %d %d Z" % (x + dx - 4, y + 24, x + dx, y + 14, x + dx + 4, y + 24), BRASS, 2.2)
    return s

def ball_mask():
    x, y, r = BALL
    return CI(x, y, r - 3, "#ffffff", 0)

def ball_glow():
    x, y, r = BALL
    return blur(CI(x, y, r + 6, GLOWP, 0), 7) + blur(CI(x + 2, y + 2, r * 0.45, "#f0dcff", 0), 4)

# ---------------------------------------------------------------- the aura: falling tickets and confetti
def ticket_sprite():
    return sprite(rot(0, 0, -12, ticket(26, 14, RED, RED2, 2.2)))

def confetti_sprite():
    """a little bunch of confetti: four colours in one sprite"""
    s = ""
    for (x, y, a, col) in ((-6, -5, 20, DECKS[0][0]), (6, -6, -30, BRASS), (-4, 6, -50, DECKS[1][0]), (7, 5, 40, RED)):
        s += rot(x, y, a, RC(-4, -2, 8, 4, col, 1, 1.2))
    return sprite(s, 24)

# ---------------------------------------------------------------- tap effects (64-unit sprites)
def tarot_sprite(col, col2):
    """a tarot card tilted as it flies, with a little sparkle"""
    s = rot(30, 33, -14, tarot(col, col2, 26, 38, 3))
    s += star4(50, 12, 6, "#ffffff", 1.6, 0.3)
    return s

def ticket_pop(col, col2, gold=False):
    s = rot(31, 32, -18, ticket(46, 24, col, col2, 3))
    s += star4(52, 13, 6, BRASS3 if gold else "#ffffff", 1.6, 0.3) + star4(10, 50, 4, BRASS3 if gold else "#ffffff", 1.2, 0.3)
    return s

GLINT = {"kind": "glint", "sprite": "a_spark", "blend": "ADD", "at": "front"}
def A(part): return "dmf_" + part

SET = {
    "key": "dmf", "name": "Darkmoon Carnival", "zone": None, "lua": "DarkmoonFaire", "file": "darkmoon_faire", "faire": True,
    "title": "of the Darkmoon",
    "about": "Darkmoon Carnival set: Silas Darkmoon's ringmaster look in Darkmoon purple, carnival red and brass, two pieces featured in Sayge's Darkmoon Deck each fortnight.",
    "preview_fur": "fur_snow",
    "pieces": [
        {"id": "set_dmf_tophat", "slot": "head", "kind": "head", "art": A("tophat"), "name": "Ringmaster's Top Hat", "rarity": 4,
         "icon": "INV_Misc_Bandana_03", "word": "top hat",
         "svg": hat(), "layers": {"band": hat_band(), "glow": hat_glow()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("tophat"), "band"), "scale": 70, "vx": 40, "vy": 4, "color": [1.0, 0.92, 0.7], "blend": "ADD", "alpha": 0.6},
             {"kind": "pulse", "key": K(A("tophat"), "glow"), "a": [0.3, 1.0], "speed": 2.0, "blend": "ADD"},
             dict(GLINT, n=2, spots=[box(hc(96, -14), hc(170, 70))], size=[14, 22], gap=[0.6, 1.6], color=BRASSC),
         ]},
        {"id": "set_dmf_coat", "slot": "chest", "kind": "chest", "art": A("coat"), "name": "Carnival Coat", "rarity": 4,
         "icon": "INV_Chest_Cloth_07", "word": "coat",
         "svg": coat(), "layers": {"brass": coat_brass(), "glow": coat_glow()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("coat"), "brass"), "scale": 80, "vx": 36, "vy": 8, "color": [1.0, 0.92, 0.7], "blend": "ADD", "alpha": 0.6},
             {"kind": "pulse", "key": K(A("coat"), "glow"), "a": [0.25, 0.9], "speed": 1.8, "blend": "ADD"},
             dict(GLINT, n=2, spots=[box(bc(94, 170), bc(162, 202)), box(bc(146, 130), bc(166, 150))], size=[12, 18], gap=[0.6, 1.6], color=BRASSC),
         ]},
        {"id": "set_dmf_cape", "slot": "back", "kind": "back", "art": A("cape"), "name": "Silas's Cape", "rarity": 4,
         "icon": "INV_Misc_Cape_18", "word": "cape",
         "svg": cape(), "layers": {"mask": cape_mask(), "glow": cape_glow()},
         "anim": [
             {"kind": "scroll", "sprite": "a_stars", "mask": K(A("cape"), "mask"), "scale": 120, "vx": 5, "vy": 12, "color": [1.0, 0.92, 0.78], "blend": "ADD", "alpha": 0.7},
             {"kind": "pulse", "key": K(A("cape"), "glow"), "a": [0.15, 0.7], "speed": 1.4, "blend": "ADD"},
         ]},
        {"id": "set_dmf_pins", "slot": "main", "kind": "weapon", "art": A("pins"), "name": "Juggler's Pins", "rarity": 4,
         "icon": "INV_Misc_Bone_04", "word": "juggling pins",
         "svg": pins(), "layers": {"fl1": juggle(0), "fl2": juggle(1), "fl3": juggle(2), "fl4": juggle(3), "mask": pin_mask(), "glow": pin_glow()},
         "anim": [
             {"kind": "flip", "keys": [K(A("pins"), "fl%d" % i) for i in range(1, 5)], "fps": 7},
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("pins"), "mask"), "scale": 70, "vx": 20, "vy": -50, "color": [1.0, 0.95, 0.85], "blend": "ADD", "alpha": 0.6},
             {"kind": "pulse", "key": K(A("pins"), "glow"), "a": [0.1, 0.6], "speed": 2.2, "blend": "ADD"},
         ]},
        {"id": "set_dmf_ball", "slot": "off", "kind": "held", "art": A("ball"), "name": "Sayge's Crystal Ball", "rarity": 4,
         "icon": "INV_Misc_Orb_02", "word": "crystal ball",
         "svg": ball(), "layers": {"mask": ball_mask(), "glow": ball_glow()},
         "anim": [
             {"kind": "scroll", "sprite": "a_nebula", "mask": K(A("ball"), "mask"), "scale": 90, "vx": -10, "vy": 6, "color": [0.9, 0.7, 1.0], "blend": "ADD", "alpha": 0.8},
             {"kind": "scroll", "sprite": "a_stars", "mask": K(A("ball"), "mask"), "scale": 70, "vx": 8, "vy": -4, "color": [1.0, 0.95, 1.0], "blend": "ADD"},
             {"kind": "pulse", "key": K(A("ball"), "glow"), "a": [0.2, 0.75], "speed": 1.6, "blend": "ADD", "at": "behind"},
             dict(GLINT, n=1, spots=[box(bc(70, 124), bc(106, 160))], size=[12, 18], gap=[0.8, 2.0], color=[0.95, 0.85, 1.0]),
         ]},
        {"id": "set_dmf_aura", "slot": "effect", "kind": "effect", "art": A("aura"), "name": "Ticket Confetti", "rarity": 4,
         "icon": "INV_Misc_Ticket_Darkmoon_01", "word": "confetti", "glow": (0.85, 0.45, 1.0),
         "fx": {"layer": "back", "anim": "pulse"},
         "layers": {"tk": ticket_sprite(), "cf": confetti_sprite()},
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [0.75, 0.4, 1.0], "a": [0.12, 0.32], "speed": 1.3, "blend": "ADD", "at": "behind"},
             {"kind": "particles", "sprite": "k_dmf_aura_tk", "n": 4, "box": [30, 10, 482, 90], "vx": [-14, 14], "vy": [40, 64], "life": [3.4, 4.6],
              "size": [22, 30], "sway": 18, "spin": [-1.6, 1.6], "at": "front"},
             {"kind": "particles", "sprite": "k_dmf_aura_cf", "n": 6, "box": [20, 10, 492, 120], "vx": [-12, 12], "vy": [36, 60], "life": [3.0, 4.2],
              "size": [14, 20], "sway": 14, "spin": [-2.4, 2.4], "at": "front"},
             {"kind": "particles", "sprite": "t_sparkle", "n": 4, "box": [60, 120, 452, 440], "vx": [-6, 6], "vy": [-16, -6], "life": [1.0, 1.6],
              "size": [10, 16], "color": [1.0, 0.88, 0.5], "at": "behind"},
             dict(GLINT, n=3, spots=[[30, 60, 482, 470]], size=[14, 22], gap=[0.4, 1.2], color=PURC),
         ]},
        {"id": "set_dmf_flurry", "slot": "tap", "kind": "tap", "art": A("flurry"), "name": "Tarot Flurry", "rarity": 4,
         "icon": "inv_misc_ticket_tarot_maelstrom_01", "word": "tarot flurry",
         "sprites": [tarot_sprite(*d) for d in DECKS]},
        {"id": "set_dmf_ticketpop", "slot": "tap", "kind": "tap", "art": A("ticketpop"), "name": "Prize Ticket Pop", "rarity": 4,
         "icon": "INV_Misc_Ticket_Darkmoon_01", "word": "ticket pop",
         "sprites": [ticket_pop(RED, RED2), ticket_pop(BRASS, BRASS3, True), ticket_pop(PUR2, PUR3)]},
    ],
}

if __name__ == "__main__":
    main(SET)
