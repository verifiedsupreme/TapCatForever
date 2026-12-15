"""The mine's scrolling background (1.9.1, the mine redesign M1; tools/make_mine_art.py --backdrop writes it):

  wall_1..wall_9, wall_d1..wall_d5   512 x 512, the back wall of each named layer and Deep theme. Seamless both ways and
                                     locked 1:1 to the cells (UI_Mine.lua's UM.PlaceBackdrop), with openings (alpha 0)
                                     that show the far layer behind
  far_1..far_9, far_d1..far_d5       512 x 256, the far layer behind the wall at half the camera's speed: timbers and
                                     supports near the top, flooded beams in the Deadmines, dwarven arches, Uldaman's
                                     titan ruins, the Cauldron's chains and slag, the Dark Iron halls, lavafalls deep
                                     down, and one for each Deep (obsidian spires, crystal spires, vault arches, earthen
                                     statues, floating rift rocks). Seamless both ways
  sky_far, sky_near                  1024 x 128, the surface: the sky's gradient, clouds and far hills with Stormwind
                                     (a quarter of the camera's speed), then near hills with Elwynn trees and a fence
                                     (half). Seamless sideways; they sit on the grass line
  backdeco                           512 x 512, 8 x 8 cells of 64 px: the decor drawn in dug cells (BACKDECO below: four
                                     a theme, a ceiling pair and a floor pair, then the shared timbers, the
                                     Deadmines' barnacled beams and a cobweb)

Drawn with PIL in the mine's flat sticker style (flat fills, dark ink outlines) at twice the size and scaled down;
written by make_art.write_tga (32-bit RLE, 8-bit alpha, top-left origin, power-of-two sides).
"""
import math, random
from PIL import Image, ImageDraw, ImageFilter, ImageChops

SS = 2
INK = (24, 15, 11, 255)

# the theme order of the walls, the far layers and the decor: the nine named layers, then the five Deep themes
THEMES = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "d1", "d2", "d3", "d4", "d5"]
# backdeco.tga's cells: theme t (1..14) has cells 4 (t - 1) .. 4 (t - 1) + 3: two that hang from a ceiling, two that
# stand on a floor. Then the shared cells. UI_Mine.lua's UM.BACKDECO_SHARED lists the same names in the same order.
SHARED = ["timber_frame", "timber_posts", "wet_frame", "wet_posts", "web"]


def hexc(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def mixc(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3)) + (255,)


def lighter(c, k=22):
    return tuple(min(255, v + k) for v in c[:3]) + (255,)


def darker(c, k=22):
    return tuple(max(0, v - k) for v in c[:3]) + (255,)


def blobpts(cx, cy, r, rng, n=9, jag=0.25, sq=0.8):
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n + rng.uniform(-0.15, 0.15)
        rr = r * (1 + rng.uniform(-jag, jag))
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr * sq))
    for _ in range(3):
        q = []
        for i in range(len(pts)):
            p0, p1 = pts[i], pts[(i + 1) % len(pts)]
            q.append((p0[0] * .75 + p1[0] * .25, p0[1] * .75 + p1[1] * .25))
            q.append((p0[0] * .25 + p1[0] * .75, p0[1] * .25 + p1[1] * .75))
        pts = q
    return pts


def curve(x0, y0, x1, y1, bend, n=16):
    pts = []
    for k in range(n + 1):
        t = k / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        nx, ny = -(y1 - y0), (x1 - x0)
        L = math.hypot(nx, ny) or 1
        b = math.sin(t * math.pi) * bend
        pts.append((x + nx / L * b, y + ny / L * b))
    return pts


def wavy(x0, y, w, amp, per, phase, n=64):
    return [(x0 + k * w / n, y + amp * math.sin((x0 + k * w / n) / per * 2 * math.pi + phase)) for k in range(n + 1)]


class Tile:
    """a canvas that wraps: everything drawn near an edge comes in on the other side (wrapx / wrapy)"""
    def __init__(self, w, h, bg, wrapx=True, wrapy=True):
        self.W, self.H = w, h
        self.w, self.h = w * SS, h * SS
        self.wrapx, self.wrapy = wrapx, wrapy
        self.im = Image.new("RGBA", (self.w, self.h), bg)
        self.d = ImageDraw.Draw(self.im)

    def offs(self):
        for dx in ((-self.w, 0, self.w) if self.wrapx else (0,)):
            for dy in ((-self.h, 0, self.h) if self.wrapy else (0,)):
                yield dx, dy

    def _layer(self, *cols):
        if any(c and c[3] < 255 for c in cols):
            layer = Image.new("RGBA", self.im.size, (0, 0, 0, 0))
            return layer, ImageDraw.Draw(layer)
        return None, self.d

    def poly(self, pts, fill, outline=INK, width=2.0):
        layer, d = self._layer(fill, outline)
        for dx, dy in self.offs():
            p = [(x * SS + dx, y * SS + dy) for x, y in pts]
            if fill:
                d.polygon(p, fill=fill)
            if outline:
                d.line(p + [p[0]], fill=outline, width=max(1, int(width * SS)), joint="curve")
        if layer:
            self.im.alpha_composite(layer)

    def line(self, pts, fill, width):
        layer, d = self._layer(fill)
        for dx, dy in self.offs():
            d.line([(x * SS + dx, y * SS + dy) for x, y in pts], fill=fill, width=max(1, int(width * SS)), joint="curve")
        if layer:
            self.im.alpha_composite(layer)

    def ell(self, cx, cy, rx, ry, fill, outline=None, width=1.6):
        layer, d = self._layer(fill, outline)
        for dx, dy in self.offs():
            d.ellipse([(cx - rx) * SS + dx, (cy - ry) * SS + dy, (cx + rx) * SS + dx, (cy + ry) * SS + dy], fill=fill,
                      outline=outline, width=max(1, int(width * SS)) if outline else 0)
        if layer:
            self.im.alpha_composite(layer)

    def rect(self, x0, y0, x1, y1, fill, outline=INK, width=1.6):
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill, outline, width)

    def glow(self, spots, col, blur):
        """soft light: (x, y, rx, ry) ellipses (or ('rect', x0, y0, x1, y1)) in col, blurred, laid over"""
        g = Image.new("RGBA", self.im.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(g)
        for s in spots:
            for dx, dy in self.offs():
                if s[0] == "rect":
                    _, x0, y0, x1, y1 = s
                    gd.rectangle([x0 * SS + dx, y0 * SS + dy, x1 * SS + dx, y1 * SS + dy], fill=col)
                else:
                    x, y, rx, ry = s
                    gd.ellipse([(x - rx) * SS + dx, (y - ry) * SS + dy, (x + rx) * SS + dx, (y + ry) * SS + dy], fill=col)
        # blurred as the repeating picture it is (three copies each way it repeats, the middle one kept), so a glow over
        # an edge fades out on the other side too instead of ending in a straight line
        nx, ny = (3 if self.wrapx else 1), (3 if self.wrapy else 1)
        if nx > 1 or ny > 1:
            big = Image.new("RGBA", (self.w * nx, self.h * ny), (0, 0, 0, 0))
            for i in range(nx):
                for j in range(ny):
                    big.paste(g, (i * self.w, j * self.h))
            big = big.filter(ImageFilter.GaussianBlur(blur * SS))
            ox, oy = (self.w if nx > 1 else 0), (self.h if ny > 1 else 0)
            g = big.crop((ox, oy, ox + self.w, oy + self.h))
        else:
            g = g.filter(ImageFilter.GaussianBlur(blur * SS))
        self.im.alpha_composite(g)

    def done(self):
        return self.im.resize((self.W, self.H), Image.LANCZOS)


# ------------------------------------------------------------------ wall pieces
def stones(t, rng, n, rmin, rmax, cols, sq=0.78, ink=INK, hl=22):
    for _ in range(n):
        cx, cy, r = rng.uniform(0, t.W), rng.uniform(0, t.H), rng.uniform(rmin, rmax)
        col = rng.choice(cols)
        t.poly(blobpts(cx, cy, r, rng, n=8, jag=0.22, sq=sq), col, outline=ink, width=1.8)
        t.ell(cx - r * 0.3, cy - r * 0.3 * sq, r * 0.32, r * 0.15, lighter(col, hl))


def strata(t, rng, ys, cols, amp=8, line=(30, 20, 14, 200)):
    for k, y in enumerate(ys):
        top = wavy(0, y, t.W, amp, t.W / 2, k * 1.7)
        bot = wavy(0, y + rng.uniform(28, 52), t.W, amp * 0.7, t.W / 4, k * 2.3)
        t.poly(top + bot[::-1], cols[k % len(cols)], outline=None)
        t.line(top, line, 1.6)


def roots(t, rng, n, dark=(38, 24, 14, 255), light=(124, 88, 54, 255)):
    for _ in range(n):
        x0, y0 = rng.uniform(0, t.W), rng.uniform(0, t.H)
        pts = curve(x0, y0, x0 + rng.uniform(-90, 90), y0 + rng.uniform(80, 200), rng.uniform(-40, 40))
        t.line(pts, dark, 6)
        t.line(pts, light, 2.2)
        for _h in range(3):
            px, py = pts[rng.randrange(3, 14)]
            t.line(curve(px, py, px + rng.uniform(-30, 30), py + rng.uniform(15, 40), rng.uniform(-8, 8), 8), dark, 1.6)


def timber(t, xs, ys, wood, barnacles=False, rng=None):
    """posts at xs (full height) and beams at ys (full width); barnacles and weed for the Deadmines"""
    w2 = lighter(wood, 26)
    for x in xs:
        t.rect(x - 9, -4, x + 9, t.H + 4, wood, width=2)
        t.line([(x - 4, -4), (x - 4, t.H + 4)], w2, 1.6)
    for y in ys:
        t.rect(-4, y - 9, t.W + 4, y + 9, wood, width=2)
        t.line([(-4, y - 4), (t.W + 4, y - 4)], w2, 1.6)
        for x in xs:
            t.ell(x, y, 3, 3, (70, 70, 78, 255), outline=INK, width=1)
    if barnacles and rng:
        for _ in range(60):
            if xs and rng.random() < 0.5:
                x, y = rng.choice(xs) + rng.uniform(-8, 8), rng.uniform(0, t.H)
            else:
                x, y = rng.uniform(0, t.W), rng.choice(ys) + rng.uniform(-8, 8)
            t.ell(x, y, 2.6, 2.2, (190, 196, 186, 255), outline=INK, width=0.8)
        for _ in range(10):
            x, y = rng.uniform(0, t.W), rng.choice(ys) + 8
            t.line(curve(x, y, x + rng.uniform(-6, 6), y + rng.uniform(18, 34), rng.uniform(-6, 6), 8), (70, 120, 70, 255), 2.2)


def bricks(t, bw, bh, cols, mortar, rng, glow=None):
    """courses of bricks; the tile's sides must be a whole (and, down, an even) number of bricks so it repeats"""
    rows, across = int(round(t.H / bh)), int(round(t.W / bw))
    assert abs(rows * bh - t.H) < 1e-6 and abs(across * bw - t.W) < 1e-6 and rows % 2 == 0, "bricks that do not repeat"
    for j in range(rows):
        off = (bw / 2) if j % 2 else 0
        for i in range(across + 1):
            x0, y0 = i * bw + off + 2, j * bh + 2
            col = rng.choice(cols)
            t.rect(x0, y0, x0 + bw - 4, y0 + bh - 4, col, outline=mortar, width=2)
            t.line([(x0 + 4, y0 + 4), (x0 + bw * 0.45, y0 + 4)], lighter(col, 18), 1.4)
            if glow and rng.random() < 0.08:
                t.ell(x0 + rng.uniform(6, bw - 10), y0 + rng.uniform(6, bh - 10), 1.6, 1.6, glow)


def plates(t, size, col, edge, rune, rng):
    n = int(t.W // size)
    for j in range(n):
        off = size / 2 if j % 2 else 0
        for i in range(n + 1):
            x0, y0 = i * size + off + 6, j * size + 6
            c = mixc(col, (0, 0, 0), rng.uniform(0, 0.12))
            t.poly([(x0 + 8, y0), (x0 + size - 20, y0), (x0 + size - 12, y0 + 8), (x0 + size - 12, y0 + size - 20),
                    (x0 + size - 20, y0 + size - 12), (x0 + 8, y0 + size - 12), (x0, y0 + size - 20), (x0, y0 + 8)], c, outline=edge, width=2.4)
            cx, cy, r = x0 + (size - 12) / 2, y0 + (size - 12) / 2, size * 0.2
            if rng.random() < 0.6:
                t.ell(cx, cy, r, r, None, outline=rune, width=2)
                for k in range(3):
                    a = k * 2 * math.pi / 3 - math.pi / 2
                    t.line([(cx, cy), (cx + math.cos(a) * r, cy + math.sin(a) * r)], rune, 1.8)


def veins(t, rng, n, halo, core, hot, width=3):
    for _ in range(n):
        x0, y0 = rng.uniform(0, t.W), rng.uniform(0, t.H)
        pts = [(x0, y0)]
        for _s in range(rng.randrange(4, 8)):
            x0 += rng.uniform(14, 34); y0 += rng.uniform(-16, 16)
            pts.append((x0, y0))
        t.line(pts, halo, width + 4)
        t.line(pts, core, width)
        t.line(pts, hot, max(1, width * 0.4))


def crystals(t, rng, n, fill, hi, size=(16, 34)):
    for _ in range(n):
        cx, cy = rng.uniform(0, t.W), rng.uniform(0, t.H)
        base_a = rng.uniform(-math.pi, math.pi)
        for _k in range(rng.randrange(3, 6)):
            shard(t, cx, cy, base_a + rng.uniform(-0.7, 0.7), rng.uniform(*size), rng.uniform(5, 8), fill, hi)


def shard(t, cx, cy, a, L, w, fill, hi, ink=INK):
    ux, uy = math.cos(a), math.sin(a)
    px, py = -uy, ux
    tip = (cx + ux * L, cy + uy * L)
    pts = [(cx + px * w, cy + py * w), (cx + ux * L * 0.75 + px * w, cy + uy * L * 0.75 + py * w), tip,
           (cx + ux * L * 0.75 - px * w, cy + uy * L * 0.75 - py * w), (cx - px * w, cy - py * w)]
    t.poly(pts, fill, outline=ink, width=1.6)
    t.poly([pts[0], pts[1], tip, (cx + ux * L * 0.1, cy + uy * L * 0.1)], hi, outline=None)


def specks(t, rng, n, cols, r=(1.5, 3.5)):
    for _ in range(n):
        rr = rng.uniform(*r)
        t.ell(rng.uniform(0, t.W), rng.uniform(0, t.H), rr, rr * 0.8, rng.choice(cols))


def streaks(t, rng, n, col):
    for _ in range(n):
        x, y = rng.uniform(0, t.W), rng.uniform(0, t.H)
        t.line(curve(x, y, x + rng.uniform(-6, 6), y + rng.uniform(50, 120), rng.uniform(-4, 4), 8), col, rng.uniform(5, 10))


def rune_circles(t, rng, n, col, r=(16, 22)):
    for _ in range(n):
        cx, cy, rr = rng.uniform(0, t.W), rng.uniform(0, t.H), rng.uniform(*r)
        t.ell(cx, cy, rr, rr, None, outline=INK, width=4)
        t.ell(cx, cy, rr, rr, None, outline=col, width=2.2)
        t.poly([(cx, cy - rr * 0.6), (cx + rr * 0.52, cy + rr * 0.32), (cx - rr * 0.52, cy + rr * 0.32)], None, outline=col, width=2)
        t.ell(cx, cy + rr * 0.05, 2.4, 2.4, col)


def holes(t, rng, n, rmin, rmax):
    """openings to the far layer: cut out (alpha 0), with a thick dark rim and a shadow on the lip"""
    spots = []
    for _ in range(n):
        for _try in range(80):
            cx, cy, r = rng.uniform(0, t.W), rng.uniform(0, t.H), rng.uniform(rmin, rmax)
            ok = True
            for x, y, rr in spots:
                dx = min(abs(cx - x), t.W - abs(cx - x))
                dy = min(abs(cy - y), t.H - abs(cy - y))
                if math.hypot(dx, dy) < r + rr + 70:
                    ok = False
            if ok:
                spots.append((cx, cy, r))
                break
    mask = Image.new("L", t.im.size, 0)
    md = ImageDraw.Draw(mask)
    for cx, cy, r in spots:
        pts = blobpts(cx, cy, r, rng, n=10, jag=0.28, sq=0.66)
        t.poly(pts, None, outline=(14, 9, 7, 255), width=6)
        lip = [(x, y + 4) for x, y in pts]
        t.poly(lip, None, outline=(10, 6, 5, 150), width=6)
        for dx, dy in t.offs():
            md.polygon([(x * SS + dx, y * SS + dy) for x, y in pts], fill=255)
    t.im.putalpha(ImageChops.subtract(t.im.split()[3], mask))
    return spots


# ------------------------------------------------------------------ the walls (512 x 512)
def wall(key):
    rng = random.Random("wall-" + key)
    W = 512
    if key == "1":      # Elwynn Topsoil: earth in bands, pebbles, roots
        t = Tile(W, W, hexc("#4c3222"))
        strata(t, rng, [30, 140, 250, 360, 450], [hexc("#553824"), hexc("#46301f"), hexc("#5b3d27"), hexc("#4a3220")])
        stones(t, rng, 46, 6, 14, [hexc("#6f5238"), hexc("#7b6a5a"), hexc("#634631"), hexc("#80705f")])
        roots(t, rng, 9)
        specks(t, rng, 40, [(30, 19, 12, 255)], (2, 3.4))
        holes(t, rng, 3, 46, 68)
    elif key == "2":    # Fargodeep Copper Seams: sandstone in bands, old kobold timbers
        t = Tile(W, W, hexc("#72532e"))
        strata(t, rng, [20, 110, 200, 300, 400], [hexc("#7d5d33"), hexc("#6a4c2a"), hexc("#86663a"), hexc("#634727")], amp=5)
        stones(t, rng, 30, 8, 18, [hexc("#8a6a3e"), hexc("#7a5a34"), hexc("#94754a")], sq=0.6)
        specks(t, rng, 30, [hexc("#b07a3c"), hexc("#3a2814")], (1.5, 2.6))
        holes(t, rng, 3, 46, 68)
    elif key == "3":    # the Flooded Deadmines: damp stone, water stains, barnacled timbers
        t = Tile(W, W, hexc("#36404a"))
        stones(t, rng, 52, 10, 22, [hexc("#424e5a"), hexc("#3b4652"), hexc("#4a5763"), hexc("#34404b")])
        streaks(t, rng, 18, (28, 40, 48, 110))
        timber(t, [], [170], hexc("#4b3a28"), barnacles=True, rng=rng)
        specks(t, rng, 50, [(70, 118, 84, 255), (92, 140, 100, 255)], (1.6, 3.2))
        holes(t, rng, 3, 46, 66)
    elif key == "4":    # Silver Stream Mine: blue granite, silver veins, dwarven timbers
        t = Tile(W, W, hexc("#323c52"))
        stones(t, rng, 46, 10, 24, [hexc("#3c4862"), hexc("#45536e"), hexc("#37425a"), hexc("#4e5c78")])
        for _ in range(9):
            x0, y0 = rng.uniform(0, W), rng.uniform(0, W)
            pts = [(x0, y0)]
            for _s in range(6):
                x0 += rng.uniform(10, 26); y0 += rng.uniform(-12, 12); pts.append((x0, y0))
            t.line(pts, (30, 34, 44, 255), 4.4)
            t.line(pts, (206, 214, 226, 255), 2)
        timber(t, [], [64], hexc("#5a4632"))
        holes(t, rng, 3, 46, 68)
    elif key == "5":    # Uldaman: titan plates with their runes, red slate between
        t = Tile(W, W, hexc("#4e2c24"))
        stones(t, rng, 30, 8, 16, [hexc("#5a342a"), hexc("#64392e")])
        plates(t, 128, hexc("#6a3e30"), (30, 16, 12, 255), (196, 150, 90, 255), rng)
        holes(t, rng, 3, 44, 62)
    elif key == "6":    # the Cauldron: dark basalt, ember cracks
        t = Tile(W, W, hexc("#242226"))
        stones(t, rng, 44, 12, 26, [hexc("#2e2b31"), hexc("#34303a"), hexc("#28262b")], sq=0.68, hl=14)
        veins(t, rng, 8, (140, 50, 12, 110), (228, 112, 30, 255), (255, 200, 100, 255), 2.6)
        holes(t, rng, 3, 46, 68)
    elif key == "7":    # Blackrock Depths: Dark Iron brickwork, embers
        t = Tile(W, W, hexc("#140c0c"))
        bricks(t, 64, 32, [hexc("#2a1a1a"), hexc("#321e1c"), hexc("#241616"), hexc("#3a2420")], (84, 30, 24, 255), rng,
               glow=(255, 150, 60, 255))
        timber(t, [], [256], hexc("#3a3a42"))
        holes(t, rng, 3, 44, 64)
    elif key == "8":    # the Magma Halls: magma rock, lava veins
        t = Tile(W, W, hexc("#3a1a12"))
        stones(t, rng, 34, 16, 30, [hexc("#4a2219"), hexc("#3f1d16"), hexc("#55291d"), hexc("#331813")], sq=0.7)
        veins(t, rng, 12, (150, 50, 10, 120), (236, 120, 30, 255), (255, 214, 110, 255), 3)
        holes(t, rng, 3, 46, 68)
    elif key == "9":    # the Molten Core: core rock, runes, lava rivers
        t = Tile(W, W, hexc("#3e150c"))
        stones(t, rng, 36, 14, 28, [hexc("#4c1c10"), hexc("#561f12"), hexc("#441a0e")], sq=0.72)
        veins(t, rng, 9, (170, 60, 10, 130), (246, 136, 34, 255), (255, 226, 130, 255), 3.4)
        rune_circles(t, rng, 4, (240, 150, 60, 255))
        holes(t, rng, 3, 46, 66)
    elif key == "d1":   # the Obsidian Deeps: black glass shards on purple-black rock
        t = Tile(W, W, hexc("#18141f"))
        stones(t, rng, 36, 12, 24, [hexc("#211b2a"), hexc("#1c1824"), hexc("#272033")], sq=0.7, hl=12)
        for _ in range(14):
            cx, cy = rng.uniform(0, W), rng.uniform(0, W)
            for _k in range(rng.randrange(2, 4)):
                shard(t, cx, cy, rng.uniform(-math.pi, math.pi), rng.uniform(18, 34), rng.uniform(6, 9), hexc("#2a2238"), hexc("#6a5a8a"))
        holes(t, rng, 3, 46, 68)
    elif key == "d2":   # the Crystal Hollows: blue rock, crystal clusters
        t = Tile(W, W, hexc("#283350"))
        stones(t, rng, 40, 10, 22, [hexc("#334064"), hexc("#2d3858"), hexc("#3d4b74")])
        crystals(t, rng, 10, (92, 200, 230, 255), (175, 240, 255, 255))
        holes(t, rng, 3, 46, 68)
    elif key == "d3":   # the Titan Vaults: pale vault stone in plates
        t = Tile(W, W, hexc("#56564a"))
        plates(t, 128, hexc("#6a6a5a"), (34, 34, 28, 255), (226, 206, 140, 255), rng)
        holes(t, rng, 3, 44, 62)
    elif key == "d4":   # the Earthen Halls: mossy green stone
        t = Tile(W, W, hexc("#34422a"))
        stones(t, rng, 46, 10, 24, [hexc("#3e4e30"), hexc("#475a36"), hexc("#384830"), hexc("#52663e")])
        for _ in range(26):
            cx, cy = rng.uniform(0, W), rng.uniform(0, W)
            t.poly(blobpts(cx, cy, rng.uniform(6, 14), rng, 8, 0.4, 0.5), (90, 140, 70, 255), outline=None)
        roots(t, rng, 5, dark=(30, 40, 22, 255), light=(96, 128, 70, 255))
        holes(t, rng, 3, 46, 68)
    else:               # "d5", the Elemental Rift: violet stone, storm sparks
        t = Tile(W, W, hexc("#25182f"))
        bricks(t, 512 / 5, 512 / 10, [hexc("#2e1e3a"), hexc("#342244"), hexc("#281a32")], (70, 40, 96, 255), rng, glow=(220, 170, 255, 255))
        veins(t, rng, 6, (120, 60, 180, 90), (190, 130, 255, 255), (240, 220, 255, 255), 2)
        holes(t, rng, 3, 46, 68)
    return t.done()


# ------------------------------------------------------------------ the far layers (512 x 256)
def pillar(t, x, w, col, edge, cap=None):
    t.rect(x - w, -4, x + w, t.H + 4, col, outline=edge, width=1.6)
    t.line([(x - w * 0.5, -4), (x - w * 0.5, t.H + 4)], lighter(col, 10), 1.6)
    if cap:
        for y in cap:
            t.rect(x - w - 5, y - 5, x + w + 5, y + 5, lighter(col, 6), outline=edge, width=1.4)


def far(key):
    rng = random.Random("far-" + key)
    W, H = 512, 256
    edge = (8, 6, 5, 255)
    if key == "1":      # a timbered gallery receding into the dark, roots hanging between
        t = Tile(W, H, hexc("#1e140d"))
        t.glow([(64 + 128 * k + 64, 40, 10, 10) for k in range(4)], (255, 170, 70, 110), 10)
        for k in range(4):
            x = 64 + k * 128
            t.rect(x - 40, 28, x + 40, 38, hexc("#3e2a18"), outline=edge, width=1.2)
            for px in (x - 34, x + 34):
                t.rect(px - 4, 30, px + 4, 236, hexc("#38261a"), outline=edge, width=1.2)
            t.ell(x + 64, 46, 3, 4, (255, 196, 110, 255))
        t.poly(wavy(0, 236, W, 4, 128, 0.7) + wavy(0, 252, W, 3, 256, 1.1)[::-1], hexc("#160e09"), outline=None)
        for _ in range(18):
            x, y = rng.uniform(0, W), rng.uniform(38, 200)
            t.line(curve(x, y, x + rng.uniform(-10, 10), y + rng.uniform(24, 60), rng.uniform(-6, 6), 8), (44, 30, 19, 255), 2)
        specks(t, rng, 30, [(40, 28, 18, 255)], (3, 7))
    elif key == "2":    # sandstone strata, old timber props and kobold candles
        t = Tile(W, H, hexc("#33240f"))
        for k, y in enumerate((40, 120, 200)):
            t.poly(wavy(0, y, W, 6, 256, k) + wavy(0, y + 34, W, 5, 128, k + 1)[::-1], hexc("#3e2c14"), outline=None)
        for x in (70, 230, 390):
            t.rect(x - 5, -4, x + 5, H + 4, hexc("#4a3218"), outline=edge, width=1.2)
            t.line([(x - 50, 0), (x, 60)], hexc("#4a3218"), 6)
            t.line([(x + 50, 0), (x, 60)], hexc("#4a3218"), 6)
        cs = [(rng.uniform(0, W), rng.uniform(20, 240)) for _ in range(7)]
        t.glow([(x, y, 12, 12) for x, y in cs], (255, 180, 80, 100), 8)
        for x, y in cs:
            t.rect(x - 2, y, x + 2, y + 8, (220, 210, 180, 255), outline=None)
            t.ell(x, y - 2, 1.6, 2.6, (255, 210, 120, 255))
    elif key == "3":    # the flooded Deadmines: a ship's ribs, flooded beams, seaweed and drips in a teal gloom
        t = Tile(W, H, hexc("#0f1c22"))
        t.glow([(rng.uniform(0, W), rng.uniform(0, H), 50, 30) for _ in range(5)], (60, 120, 130, 60), 20)
        for x in (40, 120, 200, 280, 360, 440):
            t.line(curve(x, -10, x + 30, H + 10, 34, 20), (20, 30, 32, 255), 13)
            t.line(curve(x, -10, x + 30, H + 10, 34, 20), (50, 54, 46, 255), 8)
        for y in (60, 190):
            t.rect(-4, y - 6, W + 4, y + 6, hexc("#2e2a22"), outline=edge, width=1.2)
            for _ in range(14):
                x = rng.uniform(0, W)
                t.line(curve(x, y + 6, x + rng.uniform(-6, 6), y + rng.uniform(20, 46), rng.uniform(-5, 5), 8), (40, 84, 60, 255), 2.4)
        for _ in range(24):
            x, y = rng.uniform(0, W), rng.uniform(0, H)
            t.ell(x, y, 1.4, 2.4, (120, 180, 200, 200))
        for _ in range(8):
            x, y = rng.uniform(0, W), rng.uniform(0, H)
            t.line([(x - 10, y), (x + 10, y)], (90, 150, 170, 140), 1.2)
    elif key == "4":    # Silver Stream: dwarven arches, a rail on a ledge, lanterns
        t = Tile(W, H, hexc("#141a26"))
        t.glow([(64 + 128 * k, 110, 14, 14) for k in range(4)], (255, 200, 120, 90), 10)
        for k in range(4):
            x = 128 * k
            pillar(t, x, 12, hexc("#252e40"), edge, cap=(70,))
            t.line([(x + 12 + 104 * s / 20 , 70 - 40 * math.sin(math.pi * s / 20)) for s in range(21)], hexc("#2a3448"), 10)
            t.line([(x + 12 + 104 * s / 20, 70 - 40 * math.sin(math.pi * s / 20)) for s in range(21)], edge, 1.4)
            t.ell(x + 64, 110, 3, 4, (255, 214, 140, 255))
        t.rect(-4, 196, W + 4, 204, hexc("#2a3040"), outline=edge, width=1.2)
        for x in range(0, W, 24):
            t.rect(x, 204, x + 6, 210, hexc("#3a3024"), outline=None)
        specks(t, rng, 30, [(160, 170, 190, 255)], (1, 1.8))
    elif key == "5":    # Uldaman: titan ruins, pillars and a great arch, a statue's silhouette
        t = Tile(W, H, hexc("#1e100c"))
        t.glow([(256, 128, 80, 60)], (200, 120, 60, 50), 30)
        for x in (40, 200, 312, 472):
            pillar(t, x, 18, hexc("#3a2018"), edge, cap=(40, 210))
        t.line([(200 + 112 * s / 30, 110 - 70 * math.sin(math.pi * s / 30)) for s in range(31)], hexc("#3a2018"), 16)
        # a seated titan keeper far behind
        t.poly([(110, 256), (110, 150), (120, 120), (140, 108), (160, 120), (170, 150), (170, 256)], hexc("#2a1610"), outline=None)
        t.ell(140, 100, 14, 14, hexc("#2a1610"))
        t.ell(136, 98, 2, 2, (220, 160, 80, 255)); t.ell(146, 98, 2, 2, (220, 160, 80, 255))
        for _ in range(10):
            x, y = rng.uniform(0, W), rng.uniform(0, H)
            t.poly(blobpts(x, y, rng.uniform(5, 12), rng, 6, 0.3, 0.7), hexc("#2c1812"), outline=edge, width=1)
    elif key == "6":    # the Cauldron: chains from the dark, slag glowing, smoke
        t = Tile(W, H, hexc("#141214"))
        t.glow([(rng.uniform(0, W), rng.uniform(0, H), 40, 20) for _ in range(5)], (255, 110, 30, 70), 18)
        for x in (60, 170, 300, 420):
            for y in range(-8, H + 8, 16):
                t.ell(x, y, 4, 7, None, outline=(60, 56, 62, 255), width=2)
        for _ in range(6):
            x, y = rng.uniform(0, W), rng.uniform(0, H)
            t.poly(blobpts(x, y, rng.uniform(20, 34), rng, 8, 0.3, 0.4), (40, 36, 40, 200), outline=None)
        for _ in range(16):
            x, y = rng.uniform(0, W), rng.uniform(0, H)
            t.ell(x, y, 1.6, 1.6, (255, 160, 60, 255))
    elif key == "7":    # Blackrock Depths: the Dark Iron halls, great pipes, banners, a forge's glow
        t = Tile(W, H, hexc("#120a0a"))
        t.glow([(128, 200, 60, 40), (384, 70, 50, 30)], (255, 100, 30, 80), 22)
        for x in (90, 350):
            t.rect(x - 14, -4, x + 14, H + 4, hexc("#2a2a30"), outline=edge, width=1.6)
            for y in range(0, H, 64):
                t.rect(x - 17, y, x + 17, y + 8, hexc("#3a3a42"), outline=edge, width=1.2)
        t.rect(-4, 120, W + 4, 136, hexc("#26262c"), outline=edge, width=1.6)
        for x in (200, 470):
            t.poly([(x - 18, 20), (x + 18, 20), (x + 18, 92), (x, 104), (x - 18, 92)], (120, 30, 24, 255), outline=edge, width=1.4)
            t.poly([(x - 8, 50), (x + 8, 50), (x + 5, 58), (x - 5, 58)], (40, 30, 30, 255), outline=None)
            t.rect(x - 3, 58, x + 3, 70, (40, 30, 30, 255), outline=None)
    elif key == "8":    # the Magma Halls: lavafalls and pillars in a red glow
        t = Tile(W, H, hexc("#1c0806"))
        t.glow([("rect", x - 20, 0, x + 20, H) for x in (90, 300, 430)], (255, 110, 20, 120), 16)
        for x in (90, 300, 430):
            p = [(x, -8), (x + 3, 64), (x - 2, 128), (x + 2, 192), (x, H + 8)]
            t.line(p, (255, 140, 40, 255), 7)
            t.line(p, (255, 220, 120, 255), 2.4)
        for x in (30, 190, 245, 370, 480):
            w = rng.uniform(14, 22)
            t.rect(x - w, -4, x + w, H + 4, hexc("#140504"), outline=None)
    elif key == "9":    # the Molten Core: lava rivers and rune stones in a bright glow
        t = Tile(W, H, hexc("#260a04"))
        t.glow([("rect", 0, 100, W, 156), (128, 40, 50, 30), (400, 220, 50, 30)], (255, 120, 20, 110), 20)
        river = wavy(0, 128, W, 10, 256, 0.3)
        t.line(river, (255, 120, 30, 255), 14)
        t.line(river, (255, 214, 120, 255), 5)
        for x, y in ((80, 40), (230, 210), (360, 50), (470, 200)):
            t.poly([(x - 14, y + 20), (x - 10, y - 18), (x + 8, y - 22), (x + 14, y + 20)], hexc("#3a1206"), outline=edge, width=1.4)
            t.ell(x, y, 4, 4, (255, 170, 60, 255))
    elif key == "d1":   # obsidian spires
        t = Tile(W, H, hexc("#0e0b14"))
        t.glow([(rng.uniform(0, W), rng.uniform(0, H), 40, 40) for _ in range(4)], (130, 90, 190, 50), 20)
        for _ in range(12):
            x, y = rng.uniform(0, W), rng.uniform(0, H)
            shard(t, x, y + 40, -math.pi / 2 + rng.uniform(-0.25, 0.25), rng.uniform(40, 90), rng.uniform(8, 14), hexc("#1a1424"), hexc("#3a2e52"), edge)
    elif key == "d2":   # crystal spires with their blue glow
        t = Tile(W, H, hexc("#0c1426"))
        spots = [(rng.uniform(0, W), rng.uniform(0, H)) for _ in range(6)]
        t.glow([(x, y, 40, 40) for x, y in spots], (80, 190, 255, 70), 14)
        for x, y in spots:
            for _k in range(3):
                shard(t, x + rng.uniform(-20, 20), y + 30, -math.pi / 2 + rng.uniform(-0.3, 0.3), rng.uniform(50, 100),
                      rng.uniform(9, 15), (38, 76, 124, 255), (70, 130, 190, 255), (10, 18, 34, 255))
    elif key == "d3":   # vault arches
        t = Tile(W, H, hexc("#1a1a14"))
        t.glow([(128 * k + 64, 128, 30, 60) for k in range(4)], (240, 220, 150, 50), 18)
        for k in range(4):
            x = 128 * k
            pillar(t, x, 14, hexc("#34342a"), edge, cap=(50, 200))
            t.line([(x + 14 + 100 * s / 20, 50 - 30 * math.sin(math.pi * s / 20)) for s in range(21)], hexc("#34342a"), 12)
            t.line([(x + 14 + 100 * s / 20, 50 - 30 * math.sin(math.pi * s / 20)) for s in range(21)], edge, 1.4)
            t.ell(x + 64, 128, 8, 8, None, outline=(200, 180, 120, 255), width=1.6)
    elif key == "d4":   # earthen statues between mossy pillars
        t = Tile(W, H, hexc("#121a0e"))
        t.glow([(rng.uniform(0, W), rng.uniform(0, H), 40, 30) for _ in range(4)], (140, 200, 100, 40), 20)
        for x in (100, 356):
            t.poly([(x - 30, 256 + 4), (x - 26, 120), (x - 34, 100), (x - 20, 70), (x + 20, 70), (x + 34, 100), (x + 26, 120), (x + 30, 260)],
                   hexc("#202a18"), outline=edge, width=1.4)
            t.ell(x, 52, 20, 22, hexc("#202a18"), outline=edge, width=1.4)
            t.ell(x - 7, 50, 2.4, 2.4, (170, 230, 120, 255)); t.ell(x + 7, 50, 2.4, 2.4, (170, 230, 120, 255))
        for x in (228, 484):
            pillar(t, x, 14, hexc("#1c2616"), edge)
        for _ in range(20):
            x, y = rng.uniform(0, W), rng.uniform(0, H)
            t.poly(blobpts(x, y, rng.uniform(4, 9), rng, 7, 0.4, 0.5), (50, 76, 40, 255), outline=None)
    else:               # "d5": floating rocks and storm wisps in the rift
        t = Tile(W, H, hexc("#120a1a"))
        t.glow([(rng.uniform(0, W), rng.uniform(0, H), 50, 30) for _ in range(5)], (170, 100, 255, 70), 20)
        for _ in range(9):
            x, y, r = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(12, 24)
            pts = blobpts(x, y, r, rng, 7, 0.3, 0.55)
            t.poly(pts + [(x + r * 0.4, y + r * 0.9), (x - r * 0.3, y + r * 0.6)], hexc("#2a1c38"), outline=edge, width=1.4)
            t.ell(x - r * 0.2, y - r * 0.2, r * 0.4, r * 0.15, hexc("#3c2a50"))
        for _ in range(7):
            x, y = rng.uniform(0, W), rng.uniform(0, H)
            t.line(curve(x, y, x + rng.uniform(40, 80), y + rng.uniform(-20, 20), rng.uniform(-14, 14), 12), (190, 150, 255, 150), 1.6)
    # seen through the wall's openings, the far layers are lit a little more than they are drawn (the dark tones above
    # read as black holes in the game's dimmer light)
    from PIL import ImageEnhance
    return ImageEnhance.Brightness(t.done()).enhance(FAR_LIFT)


# ------------------------------------------------------------------ the surface (1024 x 128 each, on the grass line)
FAR_LIFT = 1.5                   # the far layers' brightness lift
SKY_TOP = (110, 168, 224)        # the sky's colour at the top of the far strip (UI_Mine.lua fills above it with this)


def sky_far():
    rng = random.Random("sky-far")
    t = Tile(1024, 128, SKY_TOP + (255,), wrapy=False)
    # the sky's gradient, light toward the horizon
    for y in range(128):
        col = mixc(SKY_TOP + (255,), (206, 230, 246, 255), min(1, y / 96))
        t.d.line([(0, y * SS), (t.w, y * SS)], fill=col, width=SS)
    for cx, cy, w in ((120, 26, 46), (470, 18, 34), (820, 30, 52), (660, 44, 26)):
        for ox, oy, r in ((-0.5, 0.15, 0.45), (0, 0, 0.6), (0.5, 0.15, 0.42)):
            t.ell(cx + ox * w, cy + oy * w, r * w, r * w * 0.55, (250, 252, 255, 255))
    # far hills in a blue haze, Stormwind on one of them
    t.poly(wavy(0, 84, 1024, 12, 512, 0.5) + [(1024, 130), (0, 130)], (150, 190, 176, 255), outline=None)
    bx = 640
    for dx, h, w in [(-60, 40, 14), (-36, 26, 22), (-6, 58, 12), (14, 30, 26), (44, 46, 12), (70, 22, 30)]:
        y0 = 84 + 12 * math.sin((bx + dx) / 512 * 2 * math.pi + 0.5)
        t.poly([(bx + dx, y0 + 4), (bx + dx, y0 - h), (bx + dx + w / 2, y0 - h - 10), (bx + dx + w, y0 - h), (bx + dx + w, y0 + 4)],
               (132, 168, 180, 255), outline=None)
        t.poly([(bx + dx + w / 2 - 3, y0 - h - 4), (bx + dx + w / 2 + 3, y0 - h - 4), (bx + dx + w / 2, y0 - h - 14)], (60, 90, 170, 255), outline=None)
    for _ in range(30):
        x = rng.uniform(0, 1024)
        y = 84 + 12 * math.sin(x / 512 * 2 * math.pi + 0.5)
        t.ell(x, y - 3, rng.uniform(6, 11), rng.uniform(5, 8), (126, 172, 146, 255))
    t.poly(wavy(0, 104, 1024, 8, 256, 2.1) + [(1024, 130), (0, 130)], (118, 170, 118, 255), outline=None)
    return t.done()


def sky_near():
    rng = random.Random("sky-near")
    t = Tile(1024, 128, (0, 0, 0, 0), wrapy=False)
    hill = wavy(0, 108, 1024, 10, 1024 / 3, 1.3)
    t.poly(hill + [(1024, 132), (0, 132)], hexc("#6fae52"), outline=None)
    t.line(hill, (46, 86, 34, 255), 2)

    def tree(x, y, s, pine=False):
        if pine:
            t.poly([(x - 3 * s, y + 3), (x - 3 * s, y - 10 * s), (x + 3 * s, y - 10 * s), (x + 3 * s, y + 3)], hexc("#6b4a2c"), outline=INK, width=1.4)
            for k, (w, h) in enumerate([(16, 16), (13, 14), (9, 12)]):
                yb = y - 8 * s - k * 10 * s
                t.poly([(x - w * s, yb), (x + w * s, yb), (x, yb - h * s * 1.4)], hexc("#2f6e3a"), outline=INK, width=1.6)
            return
        t.poly([(x - 3 * s, y + 3), (x - 3 * s, y - 24 * s), (x + 3 * s, y - 24 * s), (x + 3 * s, y + 3)], hexc("#6b4a2c"), outline=INK, width=1.6)
        for ox, oy, r in [(-11, -28, 12), (11, -28, 12), (0, -40, 15)]:
            t.ell(x + ox * s, y + oy * s, r * s, r * s, hexc("#3f8a3a"), outline=INK, width=1.8)
        t.ell(x - 4 * s, y - 45 * s, 5 * s, 3 * s, hexc("#5aa850"))
    xs = sorted(rng.uniform(0, 1024) for _ in range(12))
    for x in xs:
        y = 108 + 10 * math.sin(x / (1024 / 3) * 2 * math.pi + 1.3)
        tree(x, y, rng.uniform(0.75, 1.15), pine=rng.random() < 0.3)
    # a fence along the near hill, and a farm's haystack
    for k in range(560, 860, 16):
        y = 108 + 10 * math.sin(k / (1024 / 3) * 2 * math.pi + 1.3)
        t.line([(k, y + 2), (k, y - 12)], hexc("#8a6a45"), 2.4)
    t.line([(k, 108 + 10 * math.sin(k / (1024 / 3) * 2 * math.pi + 1.3) - 8) for k in range(560, 860, 4)], hexc("#8a6a45"), 1.8)
    x = 300
    y = 108 + 10 * math.sin(x / (1024 / 3) * 2 * math.pi + 1.3)
    t.d.pieslice([(x - 16) * SS, (y - 18) * SS, (x + 16) * SS, (y + 18) * SS], 180, 360, fill=hexc("#d8b45a"), outline=INK, width=int(1.6 * SS))
    return t.done()


# ------------------------------------------------------------------ the decor atlas (512 x 512, 64 px cells)
def _cell():
    t = Tile(64, 64, (0, 0, 0, 0), wrapx=False, wrapy=False)
    return t


def stalactites(t, rng, col, hi, n=3, hmax=26, tip=None):
    for k in range(n):
        x = 10 + k * (44 / max(1, n - 1)) + rng.uniform(-3, 3)
        h = rng.uniform(hmax * 0.5, hmax)
        w = rng.uniform(5, 8)
        t.poly([(x - w, 0), (x + w, 0), (x + 1.5, h * 0.75), (x, h), (x - 1.5, h * 0.75)], col, outline=INK, width=1.4)
        t.line([(x - w * 0.5, 2), (x - 0.5, h * 0.7)], hi, 1.2)
        if tip:
            t.ell(x, h - 1, 2.2, 2.6, tip)


def hang(t, rng, col, n=5, lmin=18, lmax=44, w=2.2, leaf=None):
    for _ in range(n):
        x = rng.uniform(6, 58)
        pts = curve(x, 0, x + rng.uniform(-8, 8), rng.uniform(lmin, lmax), rng.uniform(-6, 6), 10)
        t.line(pts, INK, w + 2.2)
        t.line(pts, col, w)
        if leaf:
            for i in (4, 7, 10):
                px, py = pts[i]
                t.ell(px + 2, py, 3, 1.6, leaf)


def pebbles(t, rng, cols, n=6, r=(3, 6)):
    for _ in range(n):
        x, rr = rng.uniform(6, 58), rng.uniform(*r)
        t.poly(blobpts(x, 64 - rr * 0.6, rr, rng, 7, 0.25, 0.6), rng.choice(cols), outline=INK, width=1.3)


def floor_shards(t, rng, fill, hi, n=3, h=(18, 40)):
    for k in range(n):
        x = 14 + k * (36 / max(1, n - 1)) + rng.uniform(-3, 3)
        shard(t, x, 64, -math.pi / 2 + rng.uniform(-0.35, 0.35), rng.uniform(*h), rng.uniform(5, 8), fill, hi)


def ceil_shards(t, rng, fill, hi, n=3, h=(14, 28)):
    for k in range(n):
        x = 14 + k * (36 / max(1, n - 1)) + rng.uniform(-3, 3)
        shard(t, x, 0, math.pi / 2 + rng.uniform(-0.3, 0.3), rng.uniform(*h), rng.uniform(5, 7), fill, hi)


def embers_floor(t, rng, rock=(50, 22, 16, 255), hot=(255, 150, 40, 255), n=6):
    for _ in range(n):
        x, s = rng.uniform(6, 58), rng.uniform(5, 9)
        t.poly(blobpts(x, 62 - s * 0.5, s, rng, 7, 0.25, 0.6), rock, outline=INK, width=1.4)
        t.ell(x, 62 - s * 0.6, s * 0.4, s * 0.22, hot)


def mushrooms(t, cols):
    for x, h, r, col in [(18, 12, 7, cols[0]), (34, 18, 9, cols[1]), (48, 9, 5, cols[0])]:
        t.rect(x - 2, 64 - h, x + 2, 64, (230, 220, 200, 255), width=1.2)
        t.d.pieslice([(x - r) * SS, (64 - h - r) * SS, (x + r) * SS, (64 - h + r) * SS], 180, 360, fill=col, outline=INK, width=int(1.4 * SS))
        t.ell(x - r * 0.3, 64 - h - r * 0.5, 1.6, 1.2, (255, 240, 220, 255))


def candles(t):
    for x, h in ((20, 12), (34, 18), (46, 9)):
        t.rect(x - 3, 64 - h, x + 3, 64, (232, 222, 196, 255), width=1.2)
        t.ell(x, 64 - h - 4, 2.4, 3.6, (255, 200, 90, 255))
        t.ell(x, 64 - h - 3.4, 1, 1.8, (255, 250, 220, 255))


def crate(t, col):
    t.rect(16, 36, 48, 63, col, width=1.6)
    t.line([(16, 36), (48, 63)], darker(col, 30), 2)
    t.line([(48, 36), (16, 63)], darker(col, 30), 2)
    t.rect(16, 36, 48, 63, None, width=1.6)


def chain(t, x, h, col=(80, 76, 84, 255)):
    for y in range(0, int(h), 8):
        t.ell(x, y + 4, 3, 5, None, outline=INK, width=2.4)
        t.ell(x, y + 4, 3, 5, None, outline=col, width=1.2)


def theme_decor(key, k):
    """the theme's cell k: 0 and 1 hang from a ceiling, 2 and 3 stand on a floor"""
    rng = random.Random("deco-%s-%d" % (key, k))
    t = _cell()
    stone = {"1": hexc("#6f5238"), "2": hexc("#8a6a3e"), "3": hexc("#4a5763"), "4": hexc("#45536e"), "5": hexc("#64392e"),
             "6": hexc("#34303a"), "7": hexc("#3a2420"), "8": hexc("#55291d"), "9": hexc("#561f12"), "d1": hexc("#272033"),
             "d2": hexc("#3d4b74"), "d3": hexc("#6a6a5a"), "d4": hexc("#475a36"), "d5": hexc("#342244")}[key]
    hi = lighter(stone, 26)
    if key == "1":
        [lambda: hang(t, rng, (124, 88, 54, 255)), lambda: hang(t, rng, (110, 80, 50, 255), n=3, lmin=26, lmax=50, w=3),
         lambda: mushrooms(t, [(200, 80, 60, 255), (220, 170, 90, 255)]), lambda: pebbles(t, rng, [stone, hexc("#80705f")])][k]()
    elif key == "2":
        [lambda: stalactites(t, rng, stone, hi), lambda: (chain(t, 32, 30), t.ell(32, 36, 5, 6, (255, 196, 90, 255), outline=INK)),
         lambda: candles(t), lambda: crate(t, hexc("#8a6038"))][k]()
    elif key == "3":
        [lambda: stalactites(t, rng, stone, hi, tip=(150, 200, 230, 255)), lambda: hang(t, rng, (60, 120, 80, 255), n=4, leaf=(90, 150, 100, 255)),
         lambda: (pebbles(t, rng, [stone, hexc("#5a6670")], n=4), t.ell(32, 62, 22, 3, (90, 140, 170, 200))),
         lambda: (t.poly([(18, 64), (22, 40), (42, 40), (46, 64)], hexc("#5a4632"), width=1.6), t.line([(20, 46), (44, 46)], INK, 1.6),
                  t.line([(19, 56), (45, 56)], INK, 1.6), t.ell(32, 62, 24, 3, (90, 140, 170, 200)))][k]()
    elif key == "4":
        [lambda: stalactites(t, rng, stone, hi, tip=(220, 226, 236, 255)), lambda: (chain(t, 32, 26), t.rect(26, 26, 38, 40, (60, 60, 66, 255)),
                                                                                   t.ell(32, 33, 4, 5, (255, 214, 120, 255))),
         lambda: (t.rect(10, 44, 54, 58, hexc("#5a5a64"), width=1.6), t.ell(18, 60, 4, 4, (40, 40, 44, 255), outline=INK),
                  t.ell(46, 60, 4, 4, (40, 40, 44, 255), outline=INK), pebbles(t, rng, [(200, 206, 220, 255)], n=3, r=(3, 5))),
         lambda: pebbles(t, rng, [stone, (200, 206, 220, 255), hi])][k]()
    elif key == "5":
        [lambda: stalactites(t, rng, stone, hi), lambda: (t.poly([(18, 0), (46, 0), (46, 40), (32, 48), (18, 40)], (160, 60, 40, 255), width=1.6),
                                                          t.ell(32, 22, 7, 7, None, outline=(230, 190, 110, 255), width=1.6)),
         lambda: (t.rect(20, 30, 44, 64, hexc("#6a3e30"), width=1.6), t.poly([(18, 30), (46, 30), (40, 22), (24, 26)], hexc("#7a4a3a"), width=1.4),
                  pebbles(t, rng, [stone], n=3)),
         lambda: (t.poly([(14, 64), (18, 40), (46, 38), (50, 64)], hexc("#6a3e30"), width=1.6), t.ell(32, 52, 6, 6, None, outline=(230, 190, 110, 255), width=1.6))][k]()
    elif key == "6":
        [lambda: (chain(t, 22, 40), chain(t, 42, 28)), lambda: stalactites(t, rng, stone, hi, tip=(255, 150, 60, 255)),
         lambda: embers_floor(t, rng), lambda: (t.poly([(16, 64), (20, 44), (44, 44), (48, 64)], (50, 46, 50, 255), width=1.6),
                                                t.ell(32, 44, 13, 4, (255, 140, 40, 255), outline=INK, width=1.2))][k]()
    elif key == "7":
        [lambda: (t.rect(-2, 6, 66, 18, (58, 58, 66, 255), width=1.6), t.rect(26, 2, 38, 22, (72, 72, 80, 255), width=1.4)),
         lambda: (t.poly([(18, 0), (46, 0), (46, 44), (32, 52), (18, 44)], (130, 30, 24, 255), width=1.6),
                  t.rect(26, 16, 38, 24, (40, 30, 30, 255), outline=None), t.rect(30, 24, 34, 32, (40, 30, 30, 255), outline=None)),
         lambda: (t.poly([(18, 64), (20, 38), (44, 38), (46, 64)], (90, 60, 36, 255), width=1.6), t.line([(19, 46), (45, 46)], INK, 1.6),
                  t.line([(19, 56), (45, 56)], INK, 1.6)),
         lambda: embers_floor(t, rng, rock=(40, 30, 30, 255))][k]()
    elif key in ("8", "9"):
        hot = (255, 170, 60, 255) if key == "8" else (255, 200, 90, 255)
        [lambda: stalactites(t, rng, stone, hi, tip=hot), lambda: stalactites(t, rng, darker(stone, 10), hi, n=2, hmax=34, tip=hot),
         lambda: embers_floor(t, rng, rock=darker(stone, 10), hot=hot),
         lambda: (t.poly([(10, 64), (24, 54), (40, 56), (54, 64)], darker(stone, 10), width=1.4), t.line([(18, 62), (30, 57), (44, 61)], hot, 2.6))][k]()
    elif key == "d1":
        [lambda: ceil_shards(t, rng, hexc("#2a2238"), hexc("#6a5a8a")), lambda: ceil_shards(t, rng, hexc("#221c2e"), hexc("#5a4c78"), n=2, h=(20, 34)),
         lambda: floor_shards(t, rng, hexc("#2a2238"), hexc("#6a5a8a")), lambda: floor_shards(t, rng, hexc("#221c2e"), hexc("#5a4c78"), n=2, h=(12, 22))][k]()
    elif key == "d2":
        c, h2 = (92, 200, 230, 255), (175, 240, 255, 255)
        [lambda: ceil_shards(t, rng, c, h2), lambda: ceil_shards(t, rng, c, h2, n=2, h=(18, 30)),
         lambda: floor_shards(t, rng, c, h2), lambda: floor_shards(t, rng, c, h2, n=2, h=(12, 24))][k]()
    elif key == "d3":
        [lambda: (chain(t, 32, 22), t.poly([(24, 22), (40, 22), (36, 34), (28, 34)], (120, 116, 90, 255), width=1.4), t.ell(32, 30, 4, 4, (250, 230, 160, 255))),
         lambda: stalactites(t, rng, stone, hi),
         lambda: (t.rect(20, 28, 44, 64, hexc("#7a7a66"), width=1.6), t.poly([(18, 28), (46, 28), (38, 18), (26, 22)], hexc("#8a8a74"), width=1.4)),
         lambda: (t.poly([(12, 64), (16, 50), (48, 50), (52, 64)], hexc("#7a7a66"), width=1.6), t.ell(32, 57, 5, 3, None, outline=(226, 206, 140, 255), width=1.4))][k]()
    elif key == "d4":
        [lambda: hang(t, rng, (80, 130, 60, 255), n=5, leaf=(120, 180, 90, 255)), lambda: hang(t, rng, (70, 90, 50, 255), n=3, lmin=26, lmax=50, w=3),
         lambda: mushrooms(t, [(120, 180, 90, 255), (200, 220, 120, 255)]),
         lambda: (t.ell(32, 52, 14, 13, hexc("#5a6a48"), outline=INK, width=1.6), t.ell(27, 50, 2, 2, (170, 230, 120, 255)), t.ell(37, 50, 2, 2, (170, 230, 120, 255)),
                  t.rect(18, 60, 46, 64, hexc("#4a5a38"), width=1.2))][k]()
    else:
        c, h2 = (150, 100, 220, 255), (220, 190, 255, 255)
        [lambda: (t.poly(blobpts(32, 16, 12, rng, 7, 0.3, 0.6), hexc("#3a2a50"), width=1.4), t.line(curve(14, 34, 50, 30, 6, 8), (200, 160, 255, 200), 1.4)),
         lambda: ceil_shards(t, rng, c, h2, n=2),
         lambda: (t.poly(blobpts(32, 40, 10, rng, 7, 0.3, 0.6), hexc("#3a2a50"), width=1.4), t.ell(32, 60, 10, 2, (200, 160, 255, 120))),
         lambda: floor_shards(t, rng, c, h2, n=2)][k]()
    return t.done()


def shared_decor(name):
    rng = random.Random("deco-" + name)
    t = _cell()
    wood, wet = hexc("#8a5e36"), hexc("#5a4632")

    def post(x, y0, y1, col):
        t.rect(x - 4, y0, x + 4, y1, col, width=1.6)
        t.line([(x - 1.5, y0 + 2), (x - 1.5, y1 - 2)], lighter(col, 26), 1.2)

    def beam(col):
        t.rect(-2, 0, 66, 9, col, width=1.6)
        t.line([(2, 3), (62, 3)], lighter(col, 26), 1.2)
        for x in (8, 56):
            t.ell(x, 4.5, 1.6, 1.6, (60, 60, 66, 255))

    def barn():
        for _ in range(9):
            x, y = rng.choice([rng.uniform(2, 62), rng.choice([8, 56]) + rng.uniform(-3, 3)]), rng.uniform(2, 62)
            t.ell(x, y, 2, 1.7, (190, 196, 186, 255), outline=INK, width=0.8)
        for x in (12, 52):
            t.line(curve(x, 9, x + rng.uniform(-4, 4), rng.uniform(22, 34), rng.uniform(-4, 4), 8), (70, 120, 70, 255), 2)

    if name == "timber_frame":
        beam(wood); post(8, 9, 64, wood); post(56, 9, 64, wood)
    elif name == "timber_posts":
        post(8, 0, 64, wood); post(56, 0, 64, wood)
    elif name == "wet_frame":
        beam(wet); post(8, 9, 64, wet); post(56, 9, 64, wet); barn()
    elif name == "wet_posts":
        post(8, 0, 64, wet); post(56, 0, 64, wet); barn()
    elif name == "web":
        for k in range(5):
            a = k * math.pi / 8
            t.line([(0, 0), (40 * math.cos(a), 40 * math.sin(a))], (210, 210, 220, 170), 1)
        for r in (12, 22, 32):
            t.line([(r * math.cos(k * math.pi / 8), r * math.sin(k * math.pi / 8)) for k in range(5)], (210, 210, 220, 150), 1)
    return t.done()


def backdeco():
    im = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    i = 0
    for key in THEMES:
        for k in range(4):
            im.paste(theme_decor(key, k), ((i % 8) * 64, (i // 8) * 64))
            i += 1
    for name in SHARED:
        im.paste(shared_decor(name), ((i % 8) * 64, (i // 8) * 64))
        i += 1
    return im


def all_art():
    """name -> image, every file of the backdrop"""
    out = {}
    for n, key in enumerate(THEMES):
        out["wall_" + key] = wall(key)
        out["far_" + key] = far(key)
    out["sky_far"] = sky_far()
    out["sky_near"] = sky_near()
    out["backdeco"] = backdeco()
    return out
