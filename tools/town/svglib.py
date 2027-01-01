# Town Hub look: small SVG drawing kit for the homestead's cartoon art (thick ink outlines,
# warm rich colours, gold, wood, stone, glows). Every function returns SVG markup.
import itertools

INK = "#20140c"
SW = 3.2          # the ink outline's width (in the drawing's own units)
_ids = itertools.count(1)

def uid(p="g"): return "%s%d" % (p, next(_ids))

def svg(w, h, body, defs=""):
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %g %g">'
            '<defs>%s</defs>%s</svg>' % (w, h, defs + DEFS.flush(), body))

class _Defs:
    def __init__(self): self.items = []
    def add(self, s): self.items.append(s)
    def flush(self):
        s = "".join(self.items); self.items = []; return s
DEFS = _Defs()

def lin(stops, x1=0, y1=0, x2=0, y2=1):
    i = uid("l")
    st = "".join('<stop offset="%g" stop-color="%s" stop-opacity="%g"/>' % (o, c, a) for o, c, a in _stops(stops))
    DEFS.add('<linearGradient id="%s" x1="%g" y1="%g" x2="%g" y2="%g">%s</linearGradient>' % (i, x1, y1, x2, y2, st))
    return "url(#%s)" % i

def rad(stops, cx=0.5, cy=0.5, r=0.5, fx=None, fy=None):
    i = uid("r")
    st = "".join('<stop offset="%g" stop-color="%s" stop-opacity="%g"/>' % (o, c, a) for o, c, a in _stops(stops))
    f = ' fx="%g" fy="%g"' % (fx, fy) if fx is not None else ""
    DEFS.add('<radialGradient id="%s" cx="%g" cy="%g" r="%g"%s>%s</radialGradient>' % (i, cx, cy, r, f, st))
    return "url(#%s)" % i

def _stops(stops):
    out = []
    for s in stops:
        if len(s) == 2: out.append((s[0], s[1], 1))
        else: out.append(s)
    return out

def blur(sd):
    i = uid("f")
    DEFS.add('<filter id="%s" x="-50%%" y="-50%%" width="200%%" height="200%%"><feGaussianBlur stdDeviation="%g"/></filter>' % (i, sd))
    return "url(#%s)" % i

def P(d, fill="none", stroke=INK, sw=SW, extra=""):
    s = ' stroke="%s" stroke-width="%g" stroke-linejoin="round" stroke-linecap="round"' % (stroke, sw) if stroke else ""
    return '<path d="%s" fill="%s"%s %s/>' % (d, fill, s, extra)

def R(x, y, w, h, fill, rx=0, stroke=INK, sw=SW, extra=""):
    s = ' stroke="%s" stroke-width="%g" stroke-linejoin="round"' % (stroke, sw) if stroke else ""
    return '<rect x="%g" y="%g" width="%g" height="%g" rx="%g" fill="%s"%s %s/>' % (x, y, w, h, rx, fill, s, extra)

def C(cx, cy, r, fill, stroke=INK, sw=SW, extra=""):
    s = ' stroke="%s" stroke-width="%g"' % (stroke, sw) if stroke else ""
    return '<circle cx="%g" cy="%g" r="%g" fill="%s"%s %s/>' % (cx, cy, r, fill, s, extra)

def E(cx, cy, rx, ry, fill, stroke=INK, sw=SW, extra=""):
    s = ' stroke="%s" stroke-width="%g"' % (stroke, sw) if stroke else ""
    return '<ellipse cx="%g" cy="%g" rx="%g" ry="%g" fill="%s"%s %s/>' % (cx, cy, rx, ry, fill, s, extra)

def G(body, extra=""): return "<g %s>%s</g>" % (extra, body)

def shade(hexc, k):
    """k < 0 darker, k > 0 lighter"""
    hexc = hexc.lstrip("#")
    r, g, b = int(hexc[0:2], 16), int(hexc[2:4], 16), int(hexc[4:6], 16)
    if k >= 0: r, g, b = [int(c + (255 - c) * k) for c in (r, g, b)]
    else: r, g, b = [int(c * (1 + k)) for c in (r, g, b)]
    return "#%02x%02x%02x" % (r, g, b)

# ---------------------------------------------------------------- pieces
def shadow(cx, cy, rx, ry, a=0.35):
    return E(cx, cy, rx, ry, "#000", stroke=None, extra='opacity="%g" filter="%s"' % (a, blur(ry * 0.35)))

def glow(cx, cy, r, color="#ffcf6a", a=0.9):
    return C(cx, cy, r, rad([(0, color, a), (0.45, color, a * 0.35), (1, color, 0)]), stroke=None)

def stone_wall(x, y, w, h, base="#8d8a94", rows=None):
    """grey stone blocks"""
    out = [R(x, y, w, h, lin([(0, shade(base, 0.12)), (1, shade(base, -0.25))]), stroke=INK)]
    rows = rows or max(2, int(h / 11))
    rh = h / rows
    for r in range(rows):
        yy = y + r * rh
        if r: out.append(P("M%g %gH%g" % (x + 2, yy, x + w - 2), stroke=shade(base, -0.45), sw=1.4))
        off = (r % 2) * 9
        xx = x + 6 + off
        while xx < x + w - 6:
            out.append(P("M%g %gV%g" % (xx, yy + 1.5, yy + rh - 1.5), stroke=shade(base, -0.45), sw=1.4))
            xx += 18
        out.append(P("M%g %gH%g" % (x + 3, yy + 2.2, x + w - 3), stroke=shade(base, 0.35), sw=1, extra='opacity=".5"'))
    return "".join(out)

def plank_wall(x, y, w, h, base="#9a6434", vertical=True):
    out = [R(x, y, w, h, lin([(0, shade(base, 0.1)), (1, shade(base, -0.3))], 0, 0, 1, 0.3), stroke=INK)]
    if vertical:
        xx = x + 9
        while xx < x + w - 3:
            out.append(P("M%g %gV%g" % (xx, y + 2, y + h - 2), stroke=shade(base, -0.5), sw=1.5))
            xx += 9
    else:
        yy = y + 8
        while yy < y + h - 2:
            out.append(P("M%g %gH%g" % (x + 2, yy, x + w - 2), stroke=shade(base, -0.5), sw=1.5))
            yy += 8
    return "".join(out)

def plaster_wall(x, y, w, h, base="#efdcb4", beam="#6b3f1e"):
    out = [R(x, y, w, h, lin([(0, shade(base, 0.08)), (1, shade(base, -0.18))]), stroke=INK)]
    # timber frame: posts at the edges and a cross beam
    out.append(R(x, y, 7, h, beam, stroke=INK, sw=2))
    out.append(R(x + w - 7, y, 7, h, beam, stroke=INK, sw=2))
    out.append(R(x, y + h * 0.48, w, 6, beam, stroke=INK, sw=2))
    return "".join(out)

def gable_roof(cx, y, w, h, base="#b8402e", over=10):
    """a triangle roof seen from the front (peak at cx, y), shingles"""
    l, r, b = cx - w / 2 - over, cx + w / 2 + over, y + h
    d = "M%g %g L%g %g L%g %g Z" % (cx, y, r, b, l, b)
    out = [P(d, lin([(0, shade(base, 0.2)), (1, shade(base, -0.3))]))]
    for k in range(1, 5):
        t = k / 5.0
        yy = y + h * t
        hw = (w / 2 + over) * t
        out.append(P("M%g %gH%g" % (cx - hw + 3, yy, cx + hw - 3), stroke=shade(base, -0.45), sw=1.5))
    out.append(P("M%g %g L%g %g" % (cx - 2, y + 6, l + 10, b - 4), stroke=shade(base, 0.45), sw=2, extra='opacity=".55"'))
    out.append(P(d))
    return "".join(out)

def hip_roof(x, y, w, h, base="#3d5a8a", over=10, top=0.35):
    """a trapezoid roof (front view of a long roof)"""
    tw = w * top
    d = "M%g %g H%g L%g %g H%g Z" % (x + (w - tw) / 2, y, x + (w + tw) / 2, x + w + over, y + h, x - over)
    out = [P(d, lin([(0, shade(base, 0.2)), (1, shade(base, -0.3))]))]
    for k in range(1, 4):
        t = k / 4.0
        yy = y + h * t
        l = x + (w - tw) / 2 * (1 - t) - over * t
        r = x + w - (w - tw) / 2 * (1 - t) + over * t
        out.append(P("M%g %gH%g" % (l + 4, yy, r - 4), stroke=shade(base, -0.45), sw=1.5))
    out.append(P("M%g %gH%g" % (x + (w - tw) / 2 + 3, y + 3, x + (w + tw) / 2 - 3), stroke=shade(base, 0.5), sw=2, extra='opacity=".6"'))
    out.append(P(d))
    return "".join(out)

def window(x, y, w, h, lit=True, arch=True, frame="#5a3418"):
    out = []
    if lit: out.append(glow(x + w / 2, y + h / 2, max(w, h) * 1.2, "#ffc45a", 0.55))
    fill = lin([(0, "#fff2b0"), (0.6, "#ffc14d"), (1, "#f08a1c")]) if lit else lin([(0, "#3a4a66"), (1, "#1d2638")])
    if arch:
        d = "M%g %g V%g A%g %g 0 0 1 %g %g V%g Z" % (x, y + h, y + w / 2, w / 2, w / 2, x + w, y + w / 2, y + h)
        out.append(P(d, fill, sw=2.6))
    else:
        out.append(R(x, y, w, h, fill, rx=1.5, sw=2.6))
    out.append(P("M%g %gV%g M%g %gH%g" % (x + w / 2, y + 2, y + h - 1, x + 1, y + h * 0.55, x + w - 1), stroke=frame, sw=2))
    out.append(R(x - 2, y + h - 1, w + 4, 4, shade(frame, 0.1), rx=1, sw=1.8))
    return "".join(out)

def door(x, y, w, h, base="#7a4420"):
    d = "M%g %g V%g A%g %g 0 0 1 %g %g V%g Z" % (x, y + h, y + w / 2, w / 2, w / 2, x + w, y + w / 2, y + h)
    out = [P(d, lin([(0, shade(base, 0.15)), (1, shade(base, -0.35))]))]
    xx = x + w / 3
    out.append(P("M%g %gV%g M%g %gV%g" % (xx, y + w * 0.3, y + h - 1, x + 2 * w / 3, y + w * 0.3, y + h - 1), stroke=shade(base, -0.5), sw=1.5))
    out.append(C(x + w * 0.78, y + h * 0.6, 1.8, "#f3c34a", sw=1))
    return "".join(out)

def chimney(x, y, w, h, base="#8b5a44"):
    return R(x, y, w, h, lin([(0, shade(base, 0.1)), (1, shade(base, -0.3))], 0, 0, 1, 0), sw=2.6) + R(x - 3, y - 4, w + 6, 6, shade(base, -0.2), rx=1, sw=2.4)

def hanging_sign(x, y, w, h, icon="", board="#7a4a22"):
    out = [P("M%g %gH%g" % (x - 6, y - 8, x + w + 2), stroke=INK, sw=3.4),
           P("M%g %gV%g M%g %gV%g" % (x + 6, y - 8, y, x + w - 6, y - 8, y), stroke=INK, sw=1.8)]
    out.append(R(x, y, w, h, lin([(0, shade(board, 0.2)), (1, shade(board, -0.25))]), rx=3, sw=2.6))
    out.append(R(x + 2.5, y + 2.5, w - 5, h - 5, "none", rx=2, stroke="#e8b54a", sw=1.2))
    out.append(icon)
    return "".join(out)

def flag(x, y, h, color="#b0222a", emblem=True):
    out = [P("M%g %gV%g" % (x, y, y + h), stroke=INK, sw=3.2), C(x, y - 2, 3, "#f3c34a", sw=1.6)]
    d = "M%g %g Q%g %g %g %g Q%g %g %g %g L%g %g Z" % (x + 1, y + 2, x + 14, y - 1, x + 26, y + 5, x + 20, y + 11, x + 27, y + 18, x + 1, y + 16)
    out.append(P(d, lin([(0, shade(color, 0.2)), (1, shade(color, -0.25))], 0, 0, 1, 0), sw=2.2))
    if emblem: out.append(paw(x + 12, y + 9, 3.4, "#f3c34a"))
    return "".join(out)

def paw(cx, cy, s, color="#f3c34a"):
    out = [E(cx, cy + s * 0.5, s * 1.05, s * 0.85, color, stroke=None)]
    for dx, dy in ((-1.15, -0.55), (-0.4, -1.2), (0.4, -1.2), (1.15, -0.55)):
        out.append(C(cx + dx * s, cy + dy * s, s * 0.42, color, stroke=None))
    return "".join(out)

def lantern(x, y, lit=True):
    out = []
    if lit: out.append(glow(x, y, 16, "#ffcf6a", 0.8))
    out.append(R(x - 4, y - 6, 8, 11, "#ffd36a" if lit else "#556", rx=2, sw=1.8))
    out.append(P("M%g %gH%g" % (x - 5, y - 6, x + 5), stroke=INK, sw=2.4))
    return "".join(out)

def tree(cx, by, s=1.0, base="#3f7d33"):
    out = [shadow(cx, by, 26 * s, 6 * s, 0.3)]
    out.append(P("M%g %g L%g %g L%g %g L%g %g Z" % (cx - 4 * s, by, cx - 3 * s, by - 30 * s, cx + 3 * s, by - 30 * s, cx + 4 * s, by), "#6b4121", sw=2.4))
    for (dx, dy, r, k) in ((-14, -40, 18, -0.1), (14, -42, 17, -0.15), (0, -58, 22, 0.0), (-6, -46, 16, 0.1)):
        out.append(C(cx + dx * s, by + dy * s, r * s, rad([(0, shade(base, 0.35 + k)), (1, shade(base, -0.2 + k))], 0.4, 0.35, 0.7), sw=2.6))
    out.append(C(cx - 6 * s, by - 64 * s, 6 * s, shade(base, 0.55), stroke=None, extra='opacity=".6"'))
    return "".join(out)

def pine(cx, by, s=1.0, base="#2f6a3a"):
    out = [shadow(cx, by, 18 * s, 5 * s, 0.3), R(cx - 3 * s, by - 14 * s, 6 * s, 14 * s, "#5a3619", sw=2)]
    for k, (w, y0, y1) in enumerate(((26, -14, -46), (21, -34, -64), (15, -52, -82))):
        d = "M%g %g L%g %g L%g %g Z" % (cx - w * s, by + y0 * s, cx, by + y1 * s, cx + w * s, by + y0 * s)
        out.append(P(d, lin([(0, shade(base, 0.2 - k * 0.02)), (1, shade(base, -0.25))], 0, 0, 1, 0)))
    return "".join(out)

def icon_anvil(cx, cy, s=1.0):
    pts = [(-12, -5), (10, -5), (15, -1), (5, 2), (7, 6), (-7, 6), (-5, 2), (-5, -1), (-12, -1)]
    d = "M" + " L".join("%g %g" % (cx + x * s, cy + y * s) for x, y in pts) + " Z"
    return P(d, lin([(0, "#c9ced8"), (1, "#6d7482")]), sw=1.8)

def icon_coin(cx, cy, r):
    return C(cx, cy, r, lin([(0, "#ffe58a"), (1, "#d18a1a")]), sw=1.8) + C(cx, cy, r * 0.62, "none", stroke="#a0620e", sw=1.2)

def icon_cards(cx, cy, s=1.0):
    return (R(cx - 9 * s, cy - 8 * s, 11 * s, 15 * s, "#f8f0dc", rx=1.5, sw=1.6, extra='transform="rotate(-14 %g %g)"' % (cx, cy)) +
            R(cx - 2 * s, cy - 8 * s, 11 * s, 15 * s, "#f8f0dc", rx=1.5, sw=1.6, extra='transform="rotate(12 %g %g)"' % (cx, cy)) +
            P("M%g %g l2.4 3.2 -2.4 3.2 -2.4 -3.2z" % (cx + 3.5 * s, cy - 4 * s), "#c8202a", stroke=None))
