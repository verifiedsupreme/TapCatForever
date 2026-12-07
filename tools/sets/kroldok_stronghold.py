"""Krol'dok Stronghold set (1.8.x, WoW: Forever's own dungeon): big dumb ogre boss gear with a sinister
Twilight undertone. A dented iron pot-helm with one huge eye-hole and dizzy stars circling over it,
spiked pauldrons with broken shackles swinging on their chains, a crude leather belly-plate with a
giant tooth for a buckle, a tattered dusk-violet Twilight's Hammer banner, a flail whose head is a
snapping worg jaw, and a ring of Twilight runes chanting at the cat's feet between two camp torches.
The whole set is given at once for finishing Krol'dok Stronghold in WoW (Overlord Mugg).
  python3 tools/sets/kroldok_stronghold.py            -> Art/v/k_kroldok_*.tga, Art/kroldok_*.tga, Sets/KroldokStronghold.lua
  python3 tools/set_preview.py tools/sets/kroldok_stronghold.py <out>   -> animated preview
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setlib import *

# palette: ogre blue-grey iron, rust, crude tan leather, bone, torch orange, Twilight's Hammer dusk violet
IRON, IRON2, IROND, IRONL = "#6d7d93", "#98a9be", "#48546a", "#c3d0de"
DARKI, DARKI2 = "#3f3b46", "#5f5a68"
RUST, RUST2 = "#a5562c", "#c97b43"
TAN, TAN2, TAND = "#c49a62", "#e2bf86", "#8d6739"
BONE, BONE2, BONED = "#eee1bf", "#fff8e2", "#bfa97f"
TORCH, TORCH2, TORCHL = "#ff8a24", "#ffc04a", "#fff0b8"
VIO, VIO2, VIOD, VIOL = "#5e3d9e", "#8461c9", "#3b2668", "#c9aaff"
FUR, FUR2, FURD = "#6f625c", "#978a82", "#4a3f3b"
WOOD, WOODD = "#7a4c2a", "#55321b"
MOUTH = "#5a1a22"
STARY, STARY2 = "#ffd34a", "#fff2a8"
TORCHC, VIOC, VIOLC = [1.0, 0.62, 0.2], [0.62, 0.42, 1.0], [0.8, 0.66, 1.0]


def A(part): return "kroldok_" + part
def H(x, y): return 2 * (128 + 0.8 * (x - 128)), 2 * (32 + 0.8 * (y - 28))       # head space -> 512 canvas
def B(x, y): return 2 * x, 2 * (y + 16)                                            # body space -> 512 canvas
def HAND(x, y):                                                                    # right-paw space -> 512 canvas
    a = math.radians(14)
    return B(166 + x * math.cos(a) - y * math.sin(a), 200 + x * math.sin(a) + y * math.cos(a))
def box(c, w, h): return [round(c[0] - w), round(c[1] - h), round(c[0] + w), round(c[1] + h)]
def frames(n, fn, name="fl"): return {"%s%d" % (name, k + 1): fn(k) for k in range(n)}
def clip(cid, d, inner): return '<defs><clipPath id="%s"><path d="%s"/></clipPath></defs><g clip-path="url(#%s)">%s</g>' % (cid, d, cid, inner)

# a blur whose region is the whole canvas, so the glow of a small shape is never cut off into a box
WIDEBLUR = ('<defs><filter id="%s" filterUnits="userSpaceOnUse" x="-400" y="-400" width="1100" height="1100">'
            '<feGaussianBlur stdDeviation="%s"/></filter></defs>')
def blur(s, sd=5):
    fid = "kwblur%d" % int(sd * 10)
    return WIDEBLUR % (fid, sd) + '<g filter="url(#%s)">%s</g>' % (fid, s)

def sprite(inner, S=64):
    """a small particle sprite: the drawing centred in an exact S x S box (faint corner dots fix the crop)"""
    dots = '<rect x="2" y="2" width="1" height="1" fill="#fff" opacity=".03"/><rect x="%d" y="%d" width="1" height="1" fill="#fff" opacity=".03"/>' % (1 + S, 1 + S)
    return '<g transform="translate(%.1f %.1f)">%s</g>%s' % (2 + S / 2.0, 2 + S / 2.0, inner, dots)

def star_path(x, y, r, rot=0, inner=0.48):
    pts = []
    for i in range(10):
        a = math.radians(rot - 90 + 36 * i)
        rr = r if i % 2 == 0 else r * inner
        pts.append("%.1f %.1f" % (x + rr * math.cos(a), y + rr * math.sin(a)))
    return "M " + " L ".join(pts) + " Z"

def cartoon_star(x, y, r, rot=0, ink=2.6):
    s = P(star_path(x, y, r, rot), STARY, ink)
    s += P(star_path(x - r * 0.12, y - r * 0.12, r * 0.45, rot), STARY2, 0)
    return s

def rot(px, py, cx, cy, deg):
    a = math.radians(deg)
    dx, dy = px - cx, py - cy
    return cx + dx * math.cos(a) - dy * math.sin(a), cy + dx * math.sin(a) + dy * math.cos(a)


# ---------------------------------------------------------------- Overlord Mugg's helm (head space)
DOME = "M 40 96 Q 30 10 128 4 Q 226 10 216 96 Z"
BRIM = "M 30 104 Q 128 82 226 104 L 220 80 Q 128 60 36 80 Z"
EYE = (128, 46)
DENTS = [(78, 34, 30), (176, 26, -20), (196, 62, -60), (60, 66, 50)]
SPIKES = [(36, 88, -165), (220, 88, -15)]
STAR_ORBIT = (128, 4, 96, 14)          # centre x, y, radius x, y (head space)

def dome_spikes():
    """(x, y, angle) of the crude spikes ringing the top of the dome, pointing outward"""
    out = []
    for t in (0.5, 0.78):
        for sg in (-1, 1):
            p0, p1, p2 = (40, 96), (30, 10), (128, 4)
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
            tx = 2 * (1 - t) * (p1[0] - p0[0]) + 2 * t * (p2[0] - p1[0])
            ty = 2 * (1 - t) * (p1[1] - p0[1]) + 2 * t * (p2[1] - p1[1])
            a = math.degrees(math.atan2(-tx, ty))           # the outward normal
            if sg > 0: x, a = 256 - x, 180 - a
            out.append((x, y + 3, a))
    out.append((128, 7, -90))
    return out

def spike(x, y, a, ln=20, hw=7):
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    tx, ty = x + ln * ca, y + ln * sa
    px, py = -sa * hw, ca * hw
    s = P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - px, y - py, tx, ty, x + px, y + py), IRON2, 3.5)
    s += LN("M %.1f %.1f L %.1f %.1f" % (x - px * 0.45, y - py * 0.45, tx - px * 0.05, ty - py * 0.05), IRONL, 1.8)
    s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x + ln * 0.62 * ca - px * 0.38, y + ln * 0.62 * sa - py * 0.38, tx, ty,
           x + ln * 0.62 * ca + px * 0.38, y + ln * 0.62 * sa + py * 0.38), RUST, 0)
    return s          # centre x, y, radius x, y (head space)

def horn(sg):
    """a curling bone horn on one side of the helm (sg -1 left, 1 right)"""
    x0 = 128 + sg * 80
    d = "M %.1f 46 Q %.1f 40 %.1f 22 Q %.1f 6 %.1f -6 Q %.1f 14 %.1f 30 Q %.1f 50 %.1f 62 Z" % (
        x0, x0 + sg * 26, x0 + sg * 34, x0 + sg * 38, x0 + sg * 32, x0 + sg * 50, x0 + sg * 50, x0 + sg * 40, x0 + sg * 2)
    s = P(d, BONE, 4.5)
    for k, t in enumerate((0.25, 0.45, 0.65)):
        y = 52 - t * 52
        s += LN("M %.1f %.1f q %.1f -4 %.1f -10" % (x0 + sg * (12 + 30 * t), y + 4, sg * 6, sg * 12), BONED, 2.2)
    s += LN("M %.1f 40 Q %.1f 22 %.1f 2" % (x0 + sg * 16, x0 + sg * 30, x0 + sg * 34), BONE2, 3)
    return s

def dent(x, y, a):
    """a hammered-in dent: a dark crescent with a bright lip"""
    return ('<g transform="rotate(%s %.1f %.1f)">' % (a, x, y) +
            LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x - 9, y - 2, x, y + 7, x + 9, y - 2), IROND, 3.2) +
            LN("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x - 7, y - 5, x, y + 1, x + 7, y - 5), IRONL, 2) + "</g>")

def helm():
    s = horn(-1) + horn(1)
    for x, y, a in dome_spikes(): s += spike(x, y, a, 21 if a == -90 else 18)
    s += P(DOME, IRON, 5)
    inner = LN("M 52 84 Q 46 26 112 14", IRON2, 7) + LN("M 204 90 Q 214 40 170 16", IROND, 9)
    inner += EL(170, 70, 14, 7, RUST, 0, -20) + EL(176, 66, 6, 3, RUST2, 0, -20) + EL(70, 42, 9, 5, RUST, 0, 30)
    inner += LN("M 128 6 L 128 26", IROND, 3) + LN("M 128 66 L 128 80", IROND, 3)       # the crude weld seam
    s += clip("kdome", DOME, inner)
    for x, y, a in DENTS: s += dent(x, y, a)
    for x, y in ((128, 12), (128, 20), (128, 70), (128, 77)): s += CI(x, y, 2.2, IRON2, 1.5)
    # the one huge eye-hole: a riveted iron ring around a dark hole, the Eye of Mugg glaring inside
    ex, ey = EYE
    s += CI(ex, ey, 25, DARKI2, 5)
    for i in range(8):
        a = math.radians(i * 45 + 22)
        s += CI(ex + 21 * math.cos(a), ey + 21 * math.sin(a), 2.4, IRONL, 1.4)
    s += CI(ex, ey, 16, "#1b1420", 3.5)
    s += EL(ex, ey + 1, 12, 9, TORCH, 2.5) + EL(ex, ey + 1, 7, 6, TORCH2, 0)
    s += EL(ex, ey + 1, 2.4, 8, INK, 0) + CI(ex - 4, ey - 3, 2, "#fff", 0)
    # the brim with its ring of crude spikes
    for x, y, a in SPIKES: s += spike(x, y, a, 16, 6)
    s += P(BRIM, DARKI, 5)
    s += clip("kbrim", BRIM, LN("M 30 86 Q 128 66 226 86", DARKI2, 6))
    for i in range(9):
        t = (i + 0.5) / 9.0
        x = 36 + t * 184
        y = 92 - 22 * math.sin(math.pi * t) + 1
        s += CI(x, y, 3, IRON2, 1.8)
    s += LN("M 70 98 l 4 -14 M 176 96 l -3 -14", RUST, 2.4)                              # rust streaks
    return HEAD(s)

def helm_eye():
    ex, ey = EYE
    s = blur(CI(ex, ey, 22, TORCH, 0), 5) + blur(EL(ex, ey + 1, 10, 8, TORCH2, 0), 2)
    s += EL(ex, ey + 1, 5, 4.5, TORCHL, 0) + EL(ex, ey + 1, 1.8, 6, "#3a1a10", 0)
    return HEAD(s)

def orbit_point(theta):
    cx, cy, rx, ry = STAR_ORBIT
    return cx + rx * math.cos(theta), cy + ry * math.sin(theta)

def helm_stars(k, front):
    """three cartoon stars circling over the helm, frame k of 4 (a third of a turn per loop: seamless)"""
    s = ""
    for j in range(3):
        th = 2 * math.pi * (j / 3.0 + k / 12.0)
        x, y = orbit_point(th)
        depth = math.sin(th)                     # > 0: the near side of the orbit
        if (depth > 0) != front: continue
        r = 13 + 4 * depth
        s += cartoon_star(x, y, r, rot=k * 18 + j * 40, ink=2.8)
    if not s:
        s = '<rect x="0" y="0" width="1" height="1" fill="#fff" opacity="0.01"/>'
    return HEAD(s)


# ---------------------------------------------------------------- Slavecrusher's shackle pauldrons (body space)
def plate_path():
    cx, cy = SH_C
    return "M %d %d Q %d %d %d %d Q %d %d %d %d Q %d %d %d %d Z" % (cx + 32, cy + 14, cx + 30, cy - 26, cx - 6, cy - 26,
        cx - 44, cy - 24, cx - 44, cy + 16, cx - 8, cy + 28, cx + 32, cy + 14)

PIVOT = (SH_C[0] - 22, SH_C[1] + 22)
def pauldron():
    cx, cy = SH_C
    s = ""
    # crude iron spikes along the top
    for bx, by, a, ln in ((cx - 34, cy - 14, -140, 22), (cx - 18, cy - 22, -112, 26), (cx + 2, cy - 23, -84, 22)):
        tx, ty = bx + ln * math.cos(math.radians(a)), by + ln * math.sin(math.radians(a))
        px, py = -math.sin(math.radians(a)) * 7, math.cos(math.radians(a)) * 7
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (bx - px, by - py, tx, ty, bx + px, by + py), DARKI2, 3.5)
        s += LN("M %.1f %.1f L %.1f %.1f" % (bx - px * 0.4, by - py * 0.4, tx, ty), IRON2, 1.6)
    plate = plate_path()
    s += P(plate, IRON, 5)
    inner = LN("M %d %d Q %d %d %d %d" % (cx - 36, cy - 2, cx - 32, cy - 20, cx - 10, cy - 20), IRON2, 5)
    inner += LN("M %d %d Q %d %d %d %d" % (cx + 26, cy + 10, cx + 28, cy - 10, cx + 14, cy - 20), IROND, 6)
    inner += EL(cx + 10, cy + 6, 9, 5, RUST, 0, 15) + EL(cx + 12, cy + 4, 4, 2.4, RUST2, 0, 15)
    s += clip("kpaul", plate, inner)
    s += dent(cx - 20, cy - 6, 20) + dent(cx + 12, cy - 14, -30)
    # a heavy rim with rivets
    rim = "M %d %d Q %d %d %d %d" % (cx - 44, cy + 16, cx - 8, cy + 32, cx + 32, cy + 14)
    s += LN(rim, INK, 12) + LN(rim, DARKI, 8) + LN(rim, DARKI2, 2.4)
    for t in (0.12, 0.38, 0.62, 0.88):
        x = (1 - t) ** 2 * (cx - 44) + 2 * (1 - t) * t * (cx - 8) + t * t * (cx + 32)
        y = (1 - t) ** 2 * (cy + 16) + 2 * (1 - t) * t * (cy + 32) + t * t * (cy + 14)
        s += CI(x, y, 2.6, IRON2, 1.6)
    # the iron eye bolt the chain hangs from
    px, py = PIVOT
    s += CI(px, py, 5, DARKI2, 3) + CI(px, py, 1.8, INK, 0)
    return BOTH(s)

def chain_one(ang):
    """the broken shackle on its chain, hanging from PIVOT and swung by ang degrees"""
    px, py = PIVOT
    s = ""
    y = py + 4
    for i in range(3):
        if i % 2 == 0:
            s += EL(px, y + 5, 4, 6.5, "none", 5) + EL(px, y + 5, 4, 6.5, "none", 0)
            s += '<ellipse cx="%.1f" cy="%.1f" rx="4" ry="6.5" fill="none" stroke="%s" stroke-width="2.4"/>' % (px, y + 5, IRON2)
        else:
            s += RC(px - 1.8, y - 1, 3.6, 13, IRON, 1.5, 2.4)
        y += 10
    # the manacle: an open iron cuff, its hinge snapped
    my = y + 9
    s += '<path d="M %.1f %.1f A 10 10 0 1 1 %.1f %.1f" fill="none" stroke="%s" stroke-width="9" stroke-linecap="round"/>' % (px + 7, my + 7, px + 9.5, my - 3, INK)
    s += '<path d="M %.1f %.1f A 10 10 0 1 1 %.1f %.1f" fill="none" stroke="%s" stroke-width="5" stroke-linecap="round"/>' % (px + 7, my + 7, px + 9.5, my - 3, DARKI2)
    s += '<path d="M %.1f %.1f A 10 10 0 0 1 %.1f %.1f" fill="none" stroke="%s" stroke-width="1.6" stroke-linecap="round"/>' % (px - 9, my + 2, px - 2, my - 9.5, IRONL)
    s += RC(px - 4, my - 13, 8, 6, IRON, 1.5, 2.4)                                         # the hinge block
    s += P("M %.1f %.1f l 4 -3 l 1 5 Z" % (px + 7.5, my + 6), IRONL, 1.4)                  # the snapped edge
    return '<g transform="rotate(%.1f %.1f %.1f)">%s</g>' % (ang, px, py, s)

SWING = [-16, 0, 16, 0]
def shackles(k):
    return chain_one(SWING[k]) + mirror(chain_one(SWING[(k + 2) % 4] * 0.8), 128)

def shackle_spots():
    px, py = PIVOT
    l = B(px, py + 44)
    r = B(256 - px, py + 44)
    return [box(l, 18, 12), box(r, 18, 12)]


# ---------------------------------------------------------------- Bossman Toof's big-belly harness (body space)
PLATE = (128, 170, 48, 32)
def plate_d():
    cx, cy, rx, ry = PLATE
    return "M %d %d A %d %d 0 1 0 %d %d A %d %d 0 1 0 %d %d Z" % (cx - rx, cy, rx, ry, cx + rx, cy, rx, ry, cx - rx, cy)
TOOTH = "M 113 146 Q 128 140 143 146 Q 147 162 139 172 L 137 190 Q 133 195 130 185 L 128 177 L 126 185 Q 123 195 119 190 L 117 172 Q 109 162 113 146 Z"

def rivets():
    cx, cy, rx, ry = PLATE
    out = []
    for i in range(12):
        a = math.radians(i * 30 + 15)
        out.append((cx + (rx - 5) * math.cos(a), cy + (ry - 5) * math.sin(a)))
    return out

def harness():
    s = ""
    # shoulder straps running down to the belly-plate, with crude iron buckles
    for sg in (-1, 1):
        d = "M %d 117 L %d 115 L %d 142 L %d 148 Z" % (128 + sg * 54, 128 + sg * 36, 128 + sg * 12, 128 + sg * 26)
        s += P(d, TAN, 4)
        s += '<path d="M %d 120 L %d 143" fill="none" stroke="%s" stroke-width="1.5" stroke-dasharray="3 2.5"/>' % (128 + sg * 45, 128 + sg * 19, TAND)
        s += RC(128 + sg * 38 - 7, 126, 14, 10, DARKI2, 2, 3) + RC(128 + sg * 38 - 3, 129, 6, 4, "#1b1420", 1, 0)
    # the round belly-plate: patched leather in a riveted iron rim
    cx, cy, rx, ry = PLATE
    d = plate_d()
    s += P(d, TAN, 5)
    inner = EL(cx + 26, cy + 18, 30, 20, TAND, 0) + EL(cx - 20, cy - 16, 22, 12, TAN2, 0)
    inner += RC(cx - 42, cy + 2, 20, 16, "#a87e4c", 2, 2.4)
    inner += LN("M %d %d l 3 -3 M %d %d l 3 -3 M %d %d l 3 -3 M %d %d l 3 -3" % (cx - 40, cy + 6, cx - 34, cy + 6, cx - 28, cy + 6, cx - 40, cy + 14), INK, 1.4)
    s += clip("kplate", d, inner)
    s += EL(cx, cy, rx - 1, ry - 1, "none", 9) + EL(cx, cy, rx - 1, ry - 1, "none", 0)
    s += '<ellipse cx="%d" cy="%d" rx="%d" ry="%d" fill="none" stroke="%s" stroke-width="5.5"/>' % (cx, cy, rx - 1, ry - 1, IRON)
    s += '<ellipse cx="%d" cy="%d" rx="%d" ry="%d" fill="none" stroke="%s" stroke-width="1.6"/>' % (cx, cy, rx - 3, ry - 3, IRON2)
    for x, y in rivets(): s += CI(x, y, 3.2, IRON2, 1.8)
    # stitched seams
    s += LN("M %d %d Q %d %d %d %d" % (cx - 30, cy - 22, cx - 6, cy - 6, cx - 34, cy + 18), TAND, 2.2)
    s += '<path d="M %d %d Q %d %d %d %d" fill="none" stroke="%s" stroke-width="1.6" stroke-dasharray="3 3"/>' % (cx + 18, cy - 24, cx + 40, cy, cx + 24, cy + 24, BONE)
    # Toofbreaker: a giant ogre tooth on an iron buckle ring
    s += RC(107, 142, 42, 42, DARKI, 8, 4.5) + RC(112, 147, 32, 32, "#1b1420", 6, 0)
    s += RC(102, 154, 7, 18, IRON, 2, 2.6) + RC(147, 154, 7, 18, IRON, 2, 2.6)          # the buckle's prongs
    s += P(TOOTH, BONE, 4)
    s += LN("M 119 150 Q 117 162 121 170", BONE2, 3.2) + LN("M 137 152 l -3 6 l 3 4 l -2 6", BONED, 1.8)
    # a crude belt under the tummy
    s += P("M 62 204 Q 128 212 194 204 L 196 214 L 60 214 Z", TAND, 3.5)
    for x in (70, 92, 164, 186): s += CI(x, 209, 2.6, IRON2, 1.5)
    return s

def harness_metal():
    """white mask of the iron parts (rim, rivets, buckle) for the shine"""
    cx, cy, rx, ry = PLATE
    s = '<ellipse cx="%d" cy="%d" rx="%d" ry="%d" fill="none" stroke="#fff" stroke-width="7"/>' % (cx, cy, rx - 1, ry - 1)
    s += "".join(CI(x, y, 3.6, "#fff", 0) for x, y in rivets())
    s += '<rect x="107" y="142" width="42" height="42" rx="8" fill="none" stroke="#fff" stroke-width="6"/>'
    for sg in (-1, 1): s += RC(128 + sg * 38 - 7, 126, 14, 10, "#fff", 2, 0)
    return s

def harness_tooth():
    return blur('<path d="%s" fill="none" stroke="%s" stroke-width="9"/>' % (TOOTH, TORCH), 4) + LN("M 119 150 Q 117 162 121 170", TORCHL, 3)


# ---------------------------------------------------------------- Zarmok's Twilight banner (side drapes)
BANNER = ("M 74 108 Q 22 150 22 198 L 28 214 L 35 202 L 42 220 L 49 205 L 56 218 L 62 208 Q 60 170 96 120 Z",
          "M 182 108 Q 234 150 234 198 L 228 214 L 221 202 L 214 220 L 207 205 L 200 218 L 194 208 Q 196 170 160 120 Z")
SIGILS = [(40, 170), (216, 170)]

def sigil(x, y, col, w, moon=True):
    """the Twilight's Hammer sign: a slanted hammer under a thin crescent moon"""
    d = '<g transform="rotate(-35 %.1f %.1f)">' % (x, y)
    d += LN("M %.1f %.1f L %.1f %.1f" % (x, y - 3, x, y + 10), col, w)
    d += '<rect x="%.1f" y="%.1f" width="16" height="8" rx="1.5" fill="%s"/>' % (x - 8, y - 9, col)
    d += "</g>"
    if moon:
        d += '<path d="M %.1f %.1f A 11 11 0 0 1 %.1f %.1f A 8 8 0 0 0 %.1f %.1f Z" fill="%s"/>' % (x + 4, y - 11, x + 11, y + 5, x + 4, y - 11, col)
    return d

def banner():
    s = ""
    for i, p in enumerate(BANNER):
        s += P(p, VIO, 5)
        inner = P(DRAPE_IN[i], VIOD, 0)
        sg = 1 if i == 0 else -1
        x0 = 22 if i == 0 else 234
        inner += LN("M %d 148 Q %d 176 %d 214" % (x0 + sg * 6, x0 + sg * 4, x0 + sg * 6), VIO2, 4)
        # rents and singes
        inner += EL(x0 + sg * 26, 200, 3.5, 5, "#1d1233", 0, 15 * sg) + EL(x0 + sg * 16, 140, 2.6, 4, "#1d1233", 0, -20 * sg)
        s += clip("kban%d" % i, p, inner)
    for i, side in enumerate(DRAPE_EDGE):
        pts = qpts((side[0][0], side[0][1]), (side[1][0] + (-8 if i == 0 else 8), side[1][1]), (side[2][0] + (-8 if i == 0 else 8), side[2][1]), n=8)
        sg = 1 if i == 0 else -1
        d = "M " + " L ".join("%.1f %.1f" % (x + sg * 4, y) for x, y in pts[1:8])
        s += '<path d="%s" fill="none" stroke="%s" stroke-width="2.4" stroke-dasharray="5 3"/>' % (d, TAN2)
    for x, y in SIGILS:
        s += CI(x, y + 1, 14, VIOD, 3)
        s += sigil(x, y, "#b896ff", 2.8)
        s += '<circle cx="%.1f" cy="%.1f" r="11" fill="none" stroke="%s" stroke-width="1.2" stroke-dasharray="2 2.6"/>' % (x, y + 1, VIO2)
    # iron shoulder clasps where the banner is pinned
    for x in (70, 186): s += CI(x, 114, 6, DARKI2, 3) + CI(x, 114, 2, IRON2, 0)
    return s

def banner_sigils():
    s = blur("".join(CI(x, y + 1, 16, "#3c2276", 0) for x, y in SIGILS), 5)
    s += blur("".join(sigil(x, y, "#6a3fd0", 4) for x, y in SIGILS), 2)
    s += "".join(sigil(x, y, "#8a5cf0", 2.4) for x, y in SIGILS)
    return s


# ---------------------------------------------------------------- Ashka's worgfang flail (right paw)
HEAD_AT, HEAD_ROT, HEAD_SC = (2, -134), -62, 1.15
CHAIN = [(0, -60), (-1, -70), (-1, -80), (0, -90), (1, -100), (3, -110)]

def flail():
    s = ""
    # the chain from the haft up to the worg's collar
    for i, (x, y) in enumerate(CHAIN):
        if i % 2 == 0:
            s += EL(x, y, 4, 6.5, "none", 5)
            s += '<ellipse cx="%.1f" cy="%.1f" rx="4" ry="6.5" fill="none" stroke="%s" stroke-width="2.4"/>' % (x, y, IRON2)
        else:
            s += RC(x - 2, y - 6.5, 4, 13, IRON, 1.5, 2.4)
    # the haft: dark wood, a leather grip and an iron cap with a ring
    s += RC(-6, -54, 12, 90, WOOD, 4, 4) + LN("M -2.5 -48 L -2.5 28", "#9a6640", 2)
    for y in (-8, 2, 12, 22): s += LN("M -6 %d L 6 %d" % (y, y + 6), TAND, 3)
    s += RC(-7, -10, 14, 38, "none", 3, 0)
    s += RC(-8, -60, 16, 12, DARKI2, 3, 3.5) + CI(0, 40, 8, DARKI2, 3.5) + CI(-2, 38, 2.4, IRON2, 0)
    for sg in (-1, 1): s += P("M %d 44 l %d 8 l %d -2 Z" % (sg * 4, sg * 4, -sg * 6), DARKI2, 2.4)
    return RHAND(s)

WORG, WORG2, WORGD, MUZ = "#6a5e6c", "#958898", "#41364a", "#b3a39c"
def jaw(k):
    """the worg's head, snapping: frame 0 wide open, 1 half, 2 shut"""
    open_ = [38, 18, 0][k]
    s = ""
    # a shaggy ruff behind the head
    ruff = "M -10 -30 L -24 -34 L -18 -22 L -32 -18 L -20 -10 L -32 -2 L -18 2 L -26 12 L -10 10 Z"
    s += P(ruff, WORGD, 3.5)
    # the throat inside the open mouth
    if open_ > 0:
        a = math.radians(open_ * 0.5)
        tip = 42
        s += P("M -4 0 L %.1f %.1f Q %.1f 0 %.1f %.1f Z" % (tip * math.cos(a), -tip * math.sin(a), tip * 0.75, tip * math.cos(a), tip * math.sin(a)), MOUTH, 3)
        s += EL(16, 1, 10, 2.5 + open_ * 0.12, "#c4505a", 0, open_ * 0.25)              # tongue
    # lower jaw, swung down by half the gape
    low = P("M -6 2 L 42 2 Q 46 9 38 13 Q 16 18 -6 13 Z", WORG, 3.5)
    low += LN("M 0 12 Q 18 15 36 11", MUZ, 2.4)
    for x, h in ((14, 7), (25, 7), (37, 11)):
        low += P("M %.1f 3 L %.1f %.1f L %.1f 3 Z" % (x - 3.2, x, 3 - h, x + 3.2), BONE, 1.8)
    s += '<g transform="rotate(%.1f 0 0)">%s</g>' % (open_ * 0.5, low)
    # upper jaw and skull, swung up by the other half
    up = P("M -14 -30 L -20 -50 L -2 -36 Z", WORGD, 3.5)                                 # the far ear
    up += P("M -16 -14 Q -18 -40 4 -36 Q 18 -32 24 -22 Q 36 -18 46 -10 Q 52 -2 45 1 L -8 1 Q -18 -2 -16 -14 Z", WORG, 4)
    up += P("M -4 -34 L 2 -54 L 12 -32 Z", WORG, 3.5) + P("M 0 -36 L 2.5 -47 L 8 -35 Z", "#a0606a", 0)   # ear
    up += P("M 22 -20 Q 36 -16 44 -9 L 48 -5 Q 38 -7 20 -12 Z", MUZ, 0)                 # the lighter muzzle
    up += LN("M -8 -30 Q 6 -34 18 -26", WORG2, 3)
    for x, h in ((13, 7), (24, 7), (37, 13)):
        up += P("M %.1f -1 L %.1f %.1f L %.1f -1 Z" % (x - 3.2, x, -1 + h, x + 3.2), BONE, 1.8)
    up += EL(46, -6, 4.5, 3.6, INK, 0) + CI(45, -7.5, 1.2, "#fff", 0)                     # nose
    up += P("M 6 -22 L 20 -19 L 8 -15 Z", TORCH, 1.8) + CI(12, -18.5, 1.5, INK, 0)       # a mean eye
    up += LN("M 2 -26 L 22 -21", INK, 3)                                                  # brow
    s += '<g transform="rotate(%.1f 0 0)">%s</g>' % (-open_ * 0.5, up)
    # a spiked iron collar where the chain bites
    s += P("M -22 -20 L -12 -24 L -6 14 L -16 18 Z", DARKI2, 3.5)
    for y in (-16, -4, 8): s += P("M -18 %d l -10 -2 l 9 6 Z" % y, IRON2, 2)
    return RHAND('<g transform="translate(%d %d) rotate(%d) scale(%.2f)">%s</g>' % (HEAD_AT[0], HEAD_AT[1], HEAD_ROT, HEAD_SC, s))

def jaw_tip():
    x, y = rot(HEAD_AT[0] + 46 * HEAD_SC, HEAD_AT[1], HEAD_AT[0], HEAD_AT[1], HEAD_ROT)
    return HAND(x, y)

def fang_spot():
    x, y = rot(HEAD_AT[0] + 30 * HEAD_SC, HEAD_AT[1] + 2, HEAD_AT[0], HEAD_AT[1], HEAD_ROT)
    return HAND(x, y)


# ---------------------------------------------------------------- aura: Nar'gurk's Twilight chant
RING = (128, 222, 112, 15)
TORCHES = [(14, 238), (242, 238)]

def tw_rune(x, y, s, k):
    """an angular Twilight rune, kind k, centred on (x, y), s its half height"""
    shapes = ["M %.1f %.1f L %.1f %.1f M %.1f %.1f L %.1f %.1f" % (x, y - s, x, y + s, x - s * 0.7, y - s * 0.6, x + s * 0.7, y - s * 0.6),
              "M %.1f %.1f L %.1f %.1f L %.1f %.1f M %.1f %.1f L %.1f %.1f" % (x - s * 0.6, y + s, x, y - s, x + s * 0.6, y + s, x - s * 0.3, y + s * 0.2, x + s * 0.3, y + s * 0.2),
              "M %.1f %.1f Q %.1f %.1f %.1f %.1f M %.1f %.1f L %.1f %.1f" % (x - s * 0.6, y - s, x + s * 0.8, y, x - s * 0.6, y + s, x, y - s * 0.4, x, y + s * 0.4),
              "M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x, y - s, x + s * 0.6, y, x, y + s, x - s * 0.6, y)]
    return shapes[k % len(shapes)]

def aura_ring():
    cx, cy, rx, ry = RING
    s = blur('<ellipse cx="%d" cy="%d" rx="%d" ry="%d" fill="none" stroke="%s" stroke-width="14"/>' % (cx, cy, rx, ry, VIO2), 5)
    s += '<ellipse cx="%d" cy="%d" rx="%d" ry="%d" fill="none" stroke="%s" stroke-width="2.4"/>' % (cx, cy, rx + 6, ry + 3, VIOL)
    s += '<ellipse cx="%d" cy="%d" rx="%d" ry="%d" fill="none" stroke="%s" stroke-width="2"/>' % (cx, cy, rx - 6, ry - 3, VIOL)
    for i in range(16):
        a = 2 * math.pi * i / 16.0
        x, y = cx + rx * math.cos(a), cy + ry * math.sin(a)
        s += LN(tw_rune(x, y, 4.5, i), "#efe4ff", 2.2)
    return s

def aura_torches():
    s = ""
    for x, y in TORCHES:
        s += EL(x, y, 9, 2.6, "#2a1d16", 0)
        s += P("M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" % (x - 3, y, x - 4.5, y - 36, x + 4.5, y - 36, x + 3, y), WOOD, 3)
        s += LN("M %.1f %.1f L %.1f %.1f" % (x - 1, y - 4, x - 2, y - 32), "#9a6640", 1.6)
        s += RC(x - 6.5, y - 46, 13, 12, TAN, 3, 3) + LN("M %.1f %.1f L %.1f %.1f M %.1f %.1f L %.1f %.1f" % (
            x - 6, y - 41, x + 6, y - 44, x - 6, y - 37, x + 6, y - 40), TAND, 1.6)
        s += EL(x, y - 46, 6, 2.6, "#2a1410", 2)
    return s

def torch_tips(): return [B(x, y - 49) for x, y in TORCHES]

def rune_sprite():
    """a glowing Twilight rune (64-unit particle sprite)"""
    g = "M 0 -18 L 0 18 M -11 -10 L 11 -10 M -10 6 Q 0 16 10 6"
    s = blur(LN(g, "#7a4fe0", 10) + CI(0, 0, 16, "#5a36b0", 0), 4)
    s += LN(g, VIOL, 5.5) + LN(g, "#ffffff", 2)
    return sprite(s)


SET = {
    "key": "kroldok", "name": "Krol'dok Stronghold", "foreverDungeon": "kroldok", "lua": "KroldokStronghold", "file": "kroldok_stronghold",
    "about": "Krol'dok Stronghold set: big ogre boss gear in dented iron, chains and worg fur with a sinister Twilight glow, given whole for finishing Krol'dok Stronghold in WoW.",
    "preview_fur": "fur_cream",
    "pieces": [
        {"id": "set_kroldok_helm", "slot": "head", "kind": "head", "art": A("helm"), "name": "Overlord Mugg's Big Boss Helm", "rarity": 5,
         "icon": "INV_Helmet_24", "boss": "Overlord Mugg", "word": "helm",
         "svg": helm(),
         "layers": dict(frames(4, lambda k: helm_stars(k, False), "sb"), **frames(4, lambda k: helm_stars(k, True), "sf"), eye=helm_eye()),
         "anim": [
             {"kind": "flip", "keys": [K(A("helm"), "sb%d" % i) for i in range(1, 5)], "fps": 6, "at": "behind"},
             {"kind": "flip", "keys": [K(A("helm"), "sf%d" % i) for i in range(1, 5)], "fps": 6, "at": "front"},
             {"kind": "pulse", "key": K(A("helm"), "eye"), "a": [0.25, 1.0], "speed": 2.4, "blend": "ADD"},
             {"kind": "glint", "sprite": "a_spark", "n": 2, "spots": [box(H(x, y), 6, 4) for x, y, a in DENTS], "size": [16, 24],
              "gap": [0.5, 1.4], "color": [0.85, 0.92, 1.0], "blend": "ADD", "at": "front"},
             {"kind": "particles", "sprite": "t_star", "n": 3, "box": [150, 24, 362, 56], "vx": [-30, 30], "vy": [-34, -14], "life": [0.9, 1.4],
              "size": [16, 22], "spin": [-3, 3], "color": [1.0, 0.92, 0.5], "at": "front"},
         ]},
        {"id": "set_kroldok_shoulders", "slot": "shoulder", "kind": "shoulder", "art": A("shoulders"), "name": "Slavecrusher's Shackle Pauldrons", "rarity": 4,
         "icon": "INV_Shoulder_02", "boss": "Slavecrusher Grox", "word": "shoulders",
         "svg": pauldron(), "layers": frames(4, lambda k: (shackles(k), True)),
         "anim": [
             {"kind": "flip", "keys": [K(A("shoulders"), "fl%d" % i) for i in range(1, 5)], "fps": 5},
             {"kind": "glint", "sprite": "a_spark", "n": 2, "spots": shackle_spots(), "size": [16, 24], "gap": [0.4, 1.2],
              "color": [0.9, 0.95, 1.0], "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_kroldok_harness", "slot": "chest", "kind": "chest", "art": A("harness"), "name": "Bossman Toof's Big-Belly Harness", "rarity": 4,
         "icon": "INV_Chest_Leather_03", "boss": "Bossman Toof", "word": "harness",
         "svg": harness(), "layers": {"metal": harness_metal(), "tooth": harness_tooth()},
         "anim": [
             {"kind": "scroll", "sprite": "a_shine", "mask": K(A("harness"), "metal"), "scale": 90, "vx": 44, "vy": 0, "color": [0.85, 0.92, 1.0],
              "blend": "ADD", "alpha": 0.85},
             {"kind": "pulse", "key": K(A("harness"), "tooth"), "a": [0.05, 0.85], "speed": 2.0, "blend": "ADD"},
         ]},
        {"id": "set_kroldok_cape", "slot": "back", "kind": "back", "art": A("cape"), "name": "Zarmok's Twilight Banner", "rarity": 4,
         "icon": "INV_Misc_Cape_06", "boss": "Twilight Commander Zarmok", "word": "cape",
         "svg": banner(), "layers": {"sigils": banner_sigils()},
         "anim": [
             {"kind": "pulse", "key": K(A("cape"), "sigils"), "a": [0.1, 1.0], "speed": 1.8, "blend": "ADD"},
             {"kind": "particles", "sprite": "a_wisp", "n": 3, "box": [44, 300, 104, 430], "vx": [-10, 2], "vy": [-36, -20], "life": [1.4, 2.2],
              "size": [18, 26], "color": VIOC, "blend": "ADD", "sway": 6, "at": "behind"},
             {"kind": "particles", "sprite": "a_wisp", "n": 3, "box": [408, 300, 468, 430], "vx": [-2, 10], "vy": [-36, -20], "life": [1.4, 2.2],
              "size": [18, 26], "color": VIOC, "blend": "ADD", "sway": 6, "at": "behind"},
         ]},
        {"id": "set_kroldok_flail", "slot": "main", "kind": "weapon", "art": A("flail"), "name": "Ashka's Worgfang Flail", "rarity": 5,
         "icon": "INV_Mace_09", "boss": "War Handler Ashka", "word": "flail",
         "svg": flail(), "layers": frames(3, lambda k: (jaw(k), True)),
         "anim": [
             {"kind": "flip", "keys": [K(A("flail"), "fl%d" % i) for i in range(1, 4)], "fps": 5},
             {"kind": "glint", "sprite": "a_spark", "n": 2, "spots": [box(fang_spot(), 14, 10)], "size": [16, 24], "gap": [0.3, 0.9],
              "color": [1.0, 0.97, 0.85], "blend": "ADD", "at": "front"},
             {"kind": "particles", "sprite": "a_spark", "n": 3, "box": box(jaw_tip(), 10, 10), "vx": [-30, 40], "vy": [-60, -20], "life": [0.4, 0.7],
              "size": [12, 18], "color": TORCHC, "blend": "ADD", "at": "front"},
         ]},
        {"id": "set_kroldok_aura", "slot": "effect", "kind": "effect", "art": "fx_kroldok_aura", "name": "Nar'gurk's Twilight Chant", "rarity": 4,
         "icon": "Spell_Shadow_Charm", "boss": "Nar'gurk", "word": "aura", "glow": (0.6, 0.45, 1.0),
         "fx": {"layer": "back", "anim": "pulse"},
         "layers": {"ring": aura_ring(), "torches": aura_torches(), "rune": rune_sprite()},
         "anim": [
             {"kind": "pulse", "sprite": "a_catglow", "rect": [0, 0, 512, 512], "color": [0.55, 0.38, 1.0], "a": [0.2, 0.5], "speed": 1.4, "blend": "ADD", "at": "behind"},
             {"kind": "pulse", "key": K("fx_kroldok_aura", "ring"), "a": [0.35, 1.0], "speed": 2.0, "blend": "ADD", "at": "behind"},
             {"kind": "particles", "sprite": "k_fx_kroldok_aura_rune", "n": 5, "box": [40, 380, 472, 450], "vx": [-6, 6], "vy": [-42, -24], "life": [1.6, 2.4],
              "size": [34, 44], "sway": 6, "at": "front"},
             {"kind": "pulse", "key": K("fx_kroldok_aura", "torches"), "a": [1.0, 1.0], "speed": 1.0, "at": "front"},
             {"kind": "glint", "sprite": "t_flame", "n": 4, "spots": [box(w, 2, 2) for w in torch_tips()], "life": 1.3, "size": [40, 52],
              "gap": [0.05, 0.25], "color": [1.0, 0.7, 0.3], "at": "front"},
             {"kind": "particles", "sprite": "a_ember", "n": 4, "box": [10, 360, 502, 380], "vx": [-8, 8], "vy": [-60, -34], "life": [0.8, 1.3],
              "size": [8, 12], "color": TORCHC, "blend": "ADD", "sway": 6, "at": "front"},
         ]},
    ],
}

if __name__ == "__main__":
    main(SET)
