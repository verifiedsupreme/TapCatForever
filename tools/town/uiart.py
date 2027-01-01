# Town Hub look: the window chrome (gilded frame, buttons, plates, rings, glows). name -> (w, h, svg)
from svglib import *

UI = {}
def ui(name, w, h):
    def deco(fn):
        UI[name] = (w, h, fn)
        return fn
    return deco

GOLD = [(0, "#fff0b0"), (0.35, "#f3c34a"), (0.7, "#c08420"), (1, "#7a4a10")]
GOLD_H = [(0, "#7a4a10"), (0.25, "#f3c34a"), (0.5, "#fff0b0"), (0.75, "#d89a2a"), (1, "#7a4a10")]
NAVY = [(0, "#1c2740"), (1, "#0e1424")]

@ui("white", 8, 8)
def white(): return R(0, 0, 8, 8, "#ffffff", stroke=None)

@ui("bg", 256, 256)
def bg():
    # deep navy with a faint diamond lattice
    o = [R(0, 0, 256, 256, "#141c30", stroke=None)]
    d = []
    for k in range(-256, 512, 32):
        d.append("M%g 0 L%g 256 M%g 0 L%g 256" % (k, k + 256, k + 256, k))
    o.append(P(" ".join(d), stroke="#1d2842", sw=1.2))
    return "".join(o)

@ui("panel_edge", 128, 16)
def panel_edge():
    # a backdrop edge file: left, right, top, bottom, corners (16 px each). Left = outer side at x 0.
    def strip(x0, mirror):
        o = []
        cols = [(0, 1.6, "#0a0705"), (1.6, 3.2, "#b8862a"), (3.2, 4.4, "#f6d27a"), (4.4, 6, "#6a4410")]
        for a, b, c in cols:
            xa, xb = (x0 + 16 - b, x0 + 16 - a) if mirror else (x0 + a, x0 + b)
            o.append(R(xa, 0, xb - xa, 16, c, stroke=None))
        return "".join(o)
    o = [strip(0, False), strip(16, True), strip(32, False), strip(48, True)]
    # corners: a quarter ring with a gold stud
    for i, (fx, fy) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))):
        x0 = 64 + i * 16
        def pt(x, y): return (x0 + (16 - x if fx else x), (16 - y if fy else y))
        for (a, b, c) in ((0, 1.6, "#0a0705"), (1.6, 3.2, "#b8862a"), (3.2, 4.4, "#f6d27a"), (4.4, 6, "#6a4410")):
            # an L-shaped band from a to b
            p = [pt(a, 16), pt(a, a), pt(16, a), pt(16, b), pt(b, b), pt(b, 16)]
            o.append(P("M" + " L".join("%g %g" % q for q in p) + "Z", c, stroke=None))
        cx, cy = pt(4, 4)
        o.append(C(cx, cy, 3, lin(GOLD), stroke="#3a2408", sw=0.8))
    return "".join(o)

@ui("slot_edge", 128, 16)
def slot_edge():
    # as panel_edge, but pale (a quality colour tints it true)
    def strip(x0, mirror):
        o = []
        for a, b, c in ((0, 1.6, "#0a0a0a"), (1.6, 3.6, "#d8d8d8"), (3.6, 4.6, "#ffffff"), (4.6, 6, "#707070")):
            xa, xb = (x0 + 16 - b, x0 + 16 - a) if mirror else (x0 + a, x0 + b)
            o.append(R(xa, 0, xb - xa, 16, c, stroke=None))
        return "".join(o)
    o = [strip(0, False), strip(16, True), strip(32, False), strip(48, True)]
    for i, (fx, fy) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))):
        x0 = 64 + i * 16
        def pt(x, y): return (x0 + (16 - x if fx else x), (16 - y if fy else y))
        for (a, b, c) in ((0, 1.6, "#0a0a0a"), (1.6, 3.6, "#d8d8d8"), (3.6, 4.6, "#ffffff"), (4.6, 6, "#707070")):
            p = [pt(a, 16), pt(a, a), pt(16, a), pt(16, b), pt(b, b), pt(b, 16)]
            o.append(P("M" + " L".join("%g %g" % q for q in p) + "Z", c, stroke=None))
    return "".join(o)

@ui("gild_h", 512, 32)
def gild_h():
    # the window's top edge, outer side up: dark rim, gold bar, gold fillet, rivets
    o = [R(0, 0, 512, 32, "none", stroke=None)]
    o.append(R(0, 2, 512, 6, "#120b05", stroke=None))
    o.append(R(0, 5, 512, 14, lin(GOLD, 0, 0, 0, 1), stroke=None))
    o.append(R(0, 7, 512, 1.5, "#fff6c8", stroke=None, extra='opacity=".8"'))
    o.append(R(0, 19, 512, 3, "#3a2408", stroke=None))
    o.append(R(0, 22, 512, 4, lin([(0, "#e8b448"), (1, "#8a5a14")]), stroke=None))
    o.append(R(0, 26, 512, 2, "#0a0604", stroke=None, extra='opacity=".8"'))
    return "".join(o)

@ui("gild_corner", 128, 128)
def gild_corner():
    # the top-left corner ornament: a gold bracket with a gem and scrolls
    o = []
    o.append(P("M4 4 H100 Q84 14 70 14 H22 Q14 14 14 22 V70 Q14 84 4 100 Z", lin(GOLD, 0, 0, 1, 1), stroke="#20140c", sw=2.4))
    o.append(P("M10 10 H80 M10 10 V80", stroke="#fff6c8", sw=2, extra='opacity=".75"'))
    o.append(P("M22 40 Q40 22 58 24 Q44 30 38 44 Q30 40 22 40 Z", lin(GOLD, 0, 0, 1, 1), stroke="#20140c", sw=1.8))
    o.append(P("M40 22 Q40 40 24 58 Q30 44 44 38 Q40 30 40 22 Z", lin(GOLD, 0, 0, 1, 1), stroke="#20140c", sw=1.8))
    o.append(C(26, 26, 13, lin(GOLD, 0, 0, 1, 1), stroke="#20140c", sw=2.2))
    o.append(C(26, 26, 8, rad([(0, "#ffb0b0"), (0.4, "#e0283a"), (1, "#6a0812")], 0.35, 0.35, 0.7), stroke="#3a0a0a", sw=1.4))
    o.append(C(23, 23, 2.4, "#ffffff", stroke=None, extra='opacity=".85"'))
    return "".join(o)

@ui("banner", 512, 96)
def banner():
    # the window's section title plaque: navy plate in a gold frame with ribbon tails
    o = []
    o.append(P("M30 30 L4 18 L18 48 L4 78 L46 66 Z", lin([(0, "#b0222a"), (1, "#5a0a10")]), sw=2.6))
    o.append(P("M482 30 L508 18 L494 48 L508 78 L466 66 Z", lin([(0, "#b0222a"), (1, "#5a0a10")]), sw=2.6))
    o.append(P("M44 14 H468 L492 48 L468 82 H44 L20 48 Z", lin(GOLD, 0, 0, 0, 1), sw=3))
    o.append(P("M54 22 H458 L476 48 L458 74 H54 L36 48 Z", lin([(0, "#24324f"), (1, "#0e1628")]), stroke="#3a2408", sw=2))
    o.append(P("M60 26 H452", stroke="#5a6a9a", sw=1.5, extra='opacity=".6"'))
    return "".join(o)

def _btn(y, body, rim, hi, lo, inner=None):
    o = [R(2, y + 2, 252, 28, lin(body), rx=6, stroke="#0a0604", sw=2.2)]
    o.append(R(4, y + 4, 248, 24, "none", rx=5, stroke=lin(rim), sw=2))
    o.append(R(8, y + 6, 240, 8, hi, rx=4, stroke=None, extra='opacity=".35"'))
    if inner: o.append(inner)
    return "".join(o)

@ui("btn", 256, 128)
def btn():
    # four looks stacked, 32 px each: normal, selected, disabled, pushed (3-sliced in the game)
    o = [_btn(0, [(0, "#2e3e62"), (0.5, "#1e2a46"), (1, "#121a2e")], GOLD, "#8aa0d8", None)]
    o.append(_btn(32, [(0, "#ffe27a"), (0.45, "#e6a82e"), (1, "#a0620e")], [(0, "#fff6c8"), (1, "#7a4a10")], "#ffffff", None))
    o.append(_btn(64, [(0, "#3a3a44"), (1, "#22222a")], [(0, "#8a8a90"), (1, "#4a4a50")], "#9a9aa6", None))
    o.append(_btn(96, [(0, "#121a2e"), (0.5, "#1a243c"), (1, "#24324f")], GOLD, "#000000", None))
    return "".join(o)

@ui("btn_glow", 256, 32)
def btn_glow():
    return R(4, 3, 248, 26, rad([(0, "#ffe9a0", 0.55), (1, "#ffb040", 0)], 0.5, 0.5, 0.6), rx=6, stroke=None)

@ui("topbar", 1024, 128)
def topbar():
    o = [R(0, 0, 1024, 104, lin([(0, "#0d1322", 0.96), (1, "#1a2540", 0.94)]), stroke=None)]
    o.append(R(0, 100, 1024, 8, "#0a0604", stroke=None))
    o.append(R(0, 102, 1024, 10, lin(GOLD), stroke=None))
    o.append(R(0, 104, 1024, 1.5, "#fff6c8", stroke=None, extra='opacity=".8"'))
    o.append(R(0, 112, 1024, 3, "#0a0604", stroke=None, extra='opacity=".7"'))
    o.append(R(0, 115, 1024, 10, lin([(0, "#000", 0.45), (1, "#000", 0)]), stroke=None))
    return "".join(o)

@ui("portrait", 256, 256)
def portrait():
    o = [C(128, 120, 104, "none", stroke="#0a0604", sw=10)]
    o.append(C(128, 120, 100, "none", stroke=lin(GOLD, 0, 0, 1, 1), sw=14))
    o.append(C(128, 120, 92, "none", stroke="#3a2408", sw=2))
    o.append(C(128, 120, 107, "none", stroke="#fff0b0", sw=1.5, extra='opacity=".7"'))
    # leaves around the ring
    for k in range(9):
        import math
        a = math.radians(200 + k * 17)
        x, y = 128 + math.cos(a) * 112, 120 + math.sin(a) * 112
        o.append(E(x, y, 9, 4.5, lin(GOLD), stroke="#3a2408", sw=1.4, extra='transform="rotate(%g %g %g)"' % (math.degrees(a) + 90, x, y)))
        a2 = math.radians(340 - k * 17)
        x, y = 128 + math.cos(a2) * 112, 120 + math.sin(a2) * 112
        o.append(E(x, y, 9, 4.5, lin(GOLD), stroke="#3a2408", sw=1.4, extra='transform="rotate(%g %g %g)"' % (math.degrees(a2) + 90, x, y)))
    # level plaque at the bottom
    o.append(P("M78 206 H178 L192 228 L178 250 H78 L64 228 Z", lin(GOLD), stroke="#0a0604", sw=3))
    o.append(P("M86 212 H170 L181 228 L170 244 H86 L75 228 Z", lin([(0, "#b0222a"), (1, "#5a0a10")]), stroke="#3a2408", sw=2))
    return "".join(o)

@ui("iconframe", 128, 128)
def iconframe():
    o = [R(6, 6, 116, 116, "none", rx=16, stroke="#0a0604", sw=8)]
    o.append(R(8, 8, 112, 112, "none", rx=14, stroke=lin(GOLD, 0, 0, 1, 1), sw=9))
    o.append(R(13, 13, 102, 102, "none", rx=10, stroke="#3a2408", sw=2))
    o.append(R(4, 4, 120, 120, "none", rx=18, stroke="#fff0b0", sw=1.2, extra='opacity=".6"'))
    for (x, y) in ((12, 12), (116, 12), (12, 116), (116, 116)):
        o.append(C(x, y, 6, lin(GOLD), stroke="#20140c", sw=1.6) + C(x - 1.5, y - 1.5, 1.6, "#fff", stroke=None))
    return "".join(o)

@ui("iconback", 128, 128)
def iconback():
    return R(10, 10, 108, 108, rad([(0, "#34466e"), (1, "#0e1424")], 0.5, 0.35, 0.8), rx=12, stroke=None)

@ui("glow", 256, 256)
def glowtex():
    return C(128, 128, 126, rad([(0, "#ffffff", 1), (0.25, "#ffffff", 0.55), (0.6, "#ffffff", 0.15), (1, "#ffffff", 0)]), stroke=None)

@ui("badge", 64, 64)
def badge():
    return (C(32, 32, 27, "#0a0604", stroke=None) + C(32, 32, 25, lin(GOLD), stroke=None) +
            C(32, 32, 20, rad([(0, "#ff7a6a"), (0.6, "#d0202a"), (1, "#7a0a10")], 0.4, 0.35, 0.7), stroke="#3a0808", sw=1.5) +
            E(28, 22, 9, 4, "#ffffff", stroke=None, extra='opacity=".35"'))

@ui("plate", 256, 64)
def plate():
    o = [R(4, 8, 248, 48, "#0a0604", rx=12, stroke=None, extra='opacity=".9"')]
    o.append(R(6, 10, 244, 44, lin([(0, "#2a3858"), (1, "#101828")]), rx=10, stroke=lin(GOLD), sw=3))
    o.append(R(12, 14, 232, 10, "#8aa0d8", rx=5, stroke=None, extra='opacity=".18"'))
    return "".join(o)

@ui("barframe", 256, 32)
def barframe():
    return (R(2, 4, 252, 24, "#05070c", rx=6, stroke="#0a0604", sw=2) + R(3, 5, 250, 22, "none", rx=5, stroke=lin(GOLD), sw=2))

@ui("barfill", 256, 32)
def barfill():
    return (R(0, 0, 256, 32, lin([(0, "#ffffff"), (0.45, "#e0e0e0"), (0.55, "#bdbdbd"), (1, "#8a8a8a")]), stroke=None) +
            R(0, 3, 256, 6, "#ffffff", stroke=None, extra='opacity=".45"'))

@ui("check", 64, 64)
def check():
    return (R(6, 6, 52, 52, lin([(0, "#121a2e"), (1, "#24324f")]), rx=9, stroke="#0a0604", sw=3) +
            R(8, 8, 48, 48, "none", rx=8, stroke=lin(GOLD, 0, 0, 1, 1), sw=3))

@ui("checkmark", 64, 64)
def checkmark():
    return P("M16 33 L28 45 L50 18", stroke="#0a0604", sw=11) + P("M16 33 L28 45 L50 18", stroke=lin([(0, "#fff6c8"), (1, "#f3c34a")]), sw=6.5)

@ui("close", 64, 64)
def close():
    return (C(32, 32, 27, "#0a0604", stroke=None) + C(32, 32, 25, lin(GOLD, 0, 0, 1, 1), stroke=None) +
            C(32, 32, 19, rad([(0, "#e84a4a"), (1, "#6a0a10")], 0.4, 0.35, 0.7), stroke="#3a0808", sw=1.5) +
            P("M24 24 L40 40 M40 24 L24 40", stroke="#0a0604", sw=7) + P("M24 24 L40 40 M40 24 L24 40", stroke="#fff0d0", sw=3.6))

@ui("rays", 512, 512)
def rays():
    import math
    i = uid("ray")
    DEFS.add('<radialGradient id="%s" gradientUnits="userSpaceOnUse" cx="256" cy="256" r="256"><stop offset="0" stop-color="#fff" stop-opacity="0.9"/><stop offset="0.3" stop-color="#fff" stop-opacity="0.45"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>' % i)
    d = []
    for k in range(16):
        a0 = math.radians(k * 22.5 - 4); a1 = math.radians(k * 22.5 + 4)
        d.append("M256 256 L%g %g L%g %g Z" % (256 + math.cos(a0) * 256, 256 + math.sin(a0) * 256, 256 + math.cos(a1) * 256, 256 + math.sin(a1) * 256))
    return P(" ".join(d), "url(#%s)" % i, stroke=None)

@ui("spark", 64, 64)
def spark():
    return (C(32, 32, 30, rad([(0, "#ffffff", 0.9), (0.3, "#ffffff", 0.3), (1, "#ffffff", 0)]), stroke=None) +
            P("M32 2 L36 28 L62 32 L36 36 L32 62 L28 36 L2 32 L28 28 Z", "#ffffff", stroke=None, extra='opacity=".9"'))

@ui("smoke", 64, 64)
def smoke():
    return C(32, 32, 28, rad([(0, "#ffffff", 0.8), (0.6, "#ffffff", 0.35), (1, "#ffffff", 0)]), stroke=None)

@ui("divider", 256, 16)
def divider():
    return (R(0, 7, 256, 2, lin([(0, "#f3c34a", 0), (0.2, "#f3c34a", 1), (0.8, "#f3c34a", 1), (1, "#f3c34a", 0)], 0, 0, 1, 0), stroke=None) +
            P("M128 2 l6 6 -6 6 -6 -6 z", lin(GOLD), stroke="#3a2408", sw=1))

@ui("stage", 256, 128)
def stage():
    # a glowing disc under a 3D model (the stage glow)
    return (E(128, 64, 124, 60, rad([(0, "#ffe9a0", 0.9), (0.5, "#ffb040", 0.35), (1, "#ff9020", 0)]), stroke=None))
