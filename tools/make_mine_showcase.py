#!/usr/bin/env python3
"""Pictures of the Fargodeep Claim for the 1.9.0 patch notes (patch-notes/media/1.9.0_*.png, 1200x675).

The mine's playfield is drawn the way tools/mine_render.py draws it: the addon is loaded in the test harness's
Lua 5.1 with the mocked WoW API, every texture the mine screen places is recorded and painted with PIL from
Art/mine/*.tga, here at twice the size. The cat is the addon's own cartoon cat (tools/catrender.py) with the
candle helmet, its flame and the pick laid over it where the screen puts them.

  1.9.0_endless_mine.png   the mine from the grass down: the Magma Halls, the Firelord's Seal in the Molten Core
                           and a Deep (the Crystal Hollows), under the camp grown into a Deep City
  1.9.0_mine_town.png      the camp growing from a Camp to a Deep City

usage: python3 tools/make_mine_showcase.py <font dir with Cinzel.ttf and Lato-Bold.ttf>   (SHOWCASE=endless or town for one)"""
import os, sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
FONTS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "fonts")
sys.argv = sys.argv[:1] + [FONTS]          # make_cards reads its font dir from argv[1]
import make_cards as mc
import mine_render as MR

W, H = 1200, 675
OUT = os.path.join(ROOT, "patch-notes", "media")
CELL = 40
SC = 2                                       # the playfield is painted at twice its size

# what the mine screen draws, and where the cat, its helmet and its pick are
RECORD = MR.RECORD + r'''
  function methods:SetRotation(r) self.rot = r end
'''

SETUP = r'''
  local T = TapCatForever
  local MN, U = T.MINE, T.UI.MINE
  T.db.ui.testMode = true
  T:SetClass("MAGE")
  T.db.mine = MN.SaveDefaults(SEED); T:MineForget()
  local sv = T:MineState()
  T:TestBoost("minecampall"); T:TestBoost("minedecor")
  local m = T:Miner()
  local cl = m.claim
  local function dig(r, c) if MN.Diggable(cl:Cell(r, c)) then cl:SetDug(r, c, true); cl:SetItem(r, c, nil) end end
  local function ladder(r, c) dig(r, c); cl:SetLadder(r, c, true) end
  local function lamp(r, c, code) cl:SetItem(r, c, code or "n") end
'''

FINISH = r'''
  if PICKS then T:TestBoost("minepicks") end
  T:OpenMine()
  local v = U.v
  v.face = FACE
  v.lookR, v.lookC = LOOKR, LOOKC
  sv.marks = {}
  for _ = 1, 6 do _clock = (_clock or 0) + 0.05; v.scripts.OnUpdate(v, 0.05) end
  v.dirty = true
  for _ = 1, 60 do _clock = _clock + 0.05; v.scripts.OnUpdate(v, 0.05) end
  local out = {}
  local want = { [v.grid] = "grid", [v.gridFx] = "fx", [v.backLayer] = "back" }
  for _, t in ipairs(_rec) do
    local where = want[t.parent]
    if where and t.shown and t.pa and (t.prel == v.grid or t.prel == nil) and (t.tex or t.col) then
      local tc = t.tcs or { 0, 1, 0, 1 }
      local vc = t.vc or { 1, 1, 1 }
      out[#out + 1] = table.concat({ where, t.layer, t.sub, tostring(t.tex or "COLOR"), t.pa, t.px, t.py, t.w, t.h,
        tc[1], tc[2], tc[3], tc[4], t.alpha or 1, vc[1], vc[2], vc[3], t.blend or "BLEND",
        t.col and t.col[1] or 0, t.col and t.col[2] or 0, t.col and t.col[3] or 0, t.col and t.col[4] or 0 }, "|")
    end
  end
  local h = v.catHolder
  local hd = v.pick[2].vc or { 1, 1, 1 }
  local cat = table.concat({ "CAT", h.px, h.py, v.grid.px or 0, v.grid.py or 0, v.face or 1, v.pick[1].rot or 0,
    hd[1], hd[2], hd[3] }, "|")
  local wv = v.wall.vc or { 1, 1, 1 }
  local wt = v.wall.tcs or { 0, 1, 0, 1 }
  local wall = table.concat({ "WALL", tostring(v.wall.tex), wt[1], wt[2], wt[3], wt[4], wv[1], wv[2], wv[3] }, "|")
  return cat .. "\n" .. wall .. "\n" .. table.concat(out, "\n")
'''

# the scenes: Lua that digs and places the cat (after SETUP), the side the cat faces
SCENES = {
    # the Molten Core: the Firelord's Seal, the Firelord asleep over his pool, the cat beside his chest
    "seal": (r'''
  m:Teleport(382, 91)
''', 1),
    # the Magma Halls: a tunnel through the Scorched Stone, Sulfuron round it
    "magma": (r'''
  T:TestBoost("minemagma")
  local r0, c0 = m.r + 3, m.c
  for r = m.r, r0 do ladder(r, c0) end
  for c = c0 - 5, c0 + 8 do dig(r0, c); dig(r0 - 1, c) end
  lamp(r0 - 1, c0 - 3); lamp(r0 - 1, c0 + 6)
  m:Teleport(r0, c0 + 3)
''', 1),
    # a Deep: the Crystal Hollows, a lit tunnel with its Power Crystals and ore round it
    "deep": (r'''
  T:TestBoost("minedeep1"); T:TestBoost("minedeepnext")
  local r0, c0 = m.r + 4, m.c
  for r = m.r, r0 do ladder(r, c0) end
  for c = c0 - 5, c0 + 8 do dig(r0, c); dig(r0 - 1, c) end
  lamp(r0 - 1, c0 - 3); lamp(r0 - 1, c0 + 6)
  m:Teleport(r0, c0 + 3)
''', 1),
}


def scene(name, seed=4242, town=None, look=(0, 0), picks=True):
    import test_harness as th
    lua = th.load_addon()
    lua.execute(RECORD)
    body, face = SCENES[name] if name in SCENES else (name, 1)
    if town:
        body = body + "\n  sv.town = %d\n" % town
    code = (SETUP + body + FINISH).replace("SEED", str(seed)).replace("FACE", str(face)).replace("LOOKR", str(look[0])).replace("LOOKC", str(look[1])).replace("PICKS", "true" if picks else "false")
    rows = lua.execute(code).split("\n")
    f = rows[0].split("|")
    catinfo = dict(x=float(f[1]), y=float(f[2]), gx=float(f[3]), gy=float(f[4]), face=int(float(f[5])),
                   rot=float(f[6]), tint=tuple(float(x) for x in f[7:10]))
    w = rows[1].split("|")
    catinfo["wall"] = (w[1], [float(x) for x in w[2:6]], [float(x) for x in w[6:9]])
    return rows[2:], catinfo


def paint(rows, S=SC):
    """the recorded playfield textures painted S times as big (the grid's 17 x 11 cells)"""
    Wd, Hd = 17 * CELL * S, 11 * CELL * S
    im = Image.new("RGBA", (Wd, Hd), (0, 0, 0, 0))
    items = []
    for n, ln in enumerate(rows):
        f = ln.split("|")
        where, layer, sub, tex, pa = f[0], f[1], int(f[2]), f[3], f[4]
        px, py, w, h = float(f[5]), float(f[6]), float(f[7]), float(f[8])
        tcs = [float(x) for x in f[9:13]]
        alpha, vc, blend = float(f[13]), [float(x) for x in f[14:17]], f[17]
        rgba = [float(x) for x in f[18:22]]
        items.append(((MR.FRAMES[where], MR.LAYERS.get(layer, 2), sub, n), tex, pa, px, py, w, h, tcs, alpha, vc, blend, rgba))
    items.sort(key=lambda t: t[0])
    for _, tex, pa, px, py, w, h, tcs, alpha, vc, blend, rgba in items:
        if w <= 0 or h <= 0:
            continue
        x, y = px, -py
        if pa == "TOPLEFT": x0, y0 = x, y
        elif pa == "BOTTOM": x0, y0 = x - w / 2, y - h
        elif pa == "BOTTOMLEFT": x0, y0 = x, y - h
        elif pa == "CENTER": x0, y0 = x - w / 2, y - h / 2
        elif pa == "TOP": x0, y0 = x - w / 2, y
        else: continue
        if tex != "COLOR" and "mine" not in tex.replace("\\", "/").split("/")[-2:-1]:
            continue
        # whole pixels at S: a cell's edges meet the next cell's
        X0, Y0 = int(round(x0 * S)), int(round(y0 * S))
        X1, Y1 = int(round((x0 + w) * S)), int(round((y0 + h) * S))
        pw, ph = max(1, X1 - X0), max(1, Y1 - Y0)
        if tex == "COLOR":
            piece = Image.new("RGBA", (pw, ph), tuple(int(c * 255) for c in rgba))
        else:
            piece = sample(MR.art(tex), tcs, pw, ph)
            if vc != [1, 1, 1]:
                ch = piece.split()
                piece = Image.merge("RGBA", [ch[k].point(lambda p, k=k: int(min(255, p * vc[k]))) for k in range(3)] + [ch[3]])
        if alpha < 1:
            piece.putalpha(piece.split()[3].point(lambda p: int(p * alpha)))
        layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
        if blend == "ADD":
            layer.paste(piece, (X0, Y0), piece)
            a = layer.split()[3]
            rgb = Image.merge("RGB", [ImageChops.multiply(ch, a) for ch in layer.split()[:3]])
            im = Image.merge("RGBA", (*ImageChops.add(im.convert("RGB"), rgb).split(), im.split()[3]))
        else:
            layer.paste(piece, (X0, Y0))
            im.alpha_composite(layer)
    return im


def sample(src, tcs, pw, ph):
    """the part tcs (left, right, top, bottom) of src at pw x ph; past 0..1 the texture repeats"""
    sw, sh = src.size
    l, r, t, b = tcs
    if min(l, t) < 0 or max(r, b) > 1:
        import math
        nx, ny = int(math.floor(l)), int(math.floor(t))
        tx, ty = int(math.ceil(r)) - nx, int(math.ceil(b)) - ny
        big = Image.new("RGBA", (sw * tx, sh * ty))
        for i in range(tx):
            for j in range(ty):
                big.paste(src, (i * sw, j * sh))
        src, l, r, t, b = big, (l - nx) / tx, (r - nx) / tx, (t - ny) / ty, (b - ny) / ty
        sw, sh = src.size
    crop = src.crop((int(round(l * sw)), int(round(t * sh)), max(int(round(l * sw)) + 1, int(round(r * sw))),
                     max(int(round(t * sh)) + 1, int(round(b * sh)))))
    return crop.resize((pw, ph), Image.LANCZOS)


_cat = {}
def cat_sprite(size, look=None):
    """the cartoon cat (no hat, no weapons) on a canvas of the cat frame plus a margin each side, and the margin"""
    import numpy as np
    from catrender import CatRender
    if "r" not in _cat:
        _cat["r"] = CatRender()
    r = _cat["r"]
    c = r.cat(size=size)
    r.apply(c, look or {"fur": "fur_ginger"})
    margin = 0.22
    a = r.paint(c, bg=(0, 0, 0), margin=margin); b = r.paint(c, bg=(1, 1, 1), margin=margin)
    A = np.asarray(a).astype(np.float32) / 255; B = np.asarray(b).astype(np.float32) / 255
    alpha = np.clip(1 - (B - A).mean(axis=2), 0, 1)
    rgb = np.where(alpha[..., None] > 1e-3, A / np.maximum(alpha[..., None], 1e-3), 0)
    im = Image.fromarray((np.concatenate([np.clip(rgb, 0, 1), alpha[..., None]], axis=2) * 255).astype("uint8"), "RGBA")
    return im, int(size * margin)


def tint(im, col):
    ch = im.split()
    return Image.merge("RGBA", [ch[k].point(lambda p, k=k: int(min(255, p * col[k]))) for k in range(3)] + [ch[3]])


def add_glow(im, piece, xy):
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    layer.paste(piece, xy, piece)
    a = layer.split()[3]
    rgb = Image.merge("RGB", [ImageChops.multiply(ch, a) for ch in layer.split()[:3]])
    return Image.merge("RGBA", (*ImageChops.add(im.convert("RGB"), rgb).split(), im.split()[3]))


def draw_cat(im, ci, S=SC, look=None):
    """the cat where the screen puts it: its 48 px holder's bottom at (x, -y) from the grid's top left"""
    size = 48 * S
    spr, m = cat_sprite(size, look)
    face = ci["face"]
    fx0 = int(round(ci["x"] * S - size / 2))          # the cat frame's top left
    fy0 = int(round(-ci["y"] * S - size))
    # the pick behind the helmet, in the cat's paw: handle and head 34 px, centred at (32, -37) of the frame (16 facing left)
    ps = 34 * S
    handle = MR.art("pick_handle").resize((ps, ps), Image.LANCZOS)
    head = tint(MR.art("pick_head").resize((ps, ps), Image.LANCZOS), ci["tint"])
    pick = Image.alpha_composite(handle, head)
    if face < 0:
        pick = pick.transpose(Image.FLIP_LEFT_RIGHT)
    import math
    pick = pick.rotate(math.degrees(ci["rot"]), resample=Image.BICUBIC, expand=True)
    pcx, pcy = fx0 + (32 if face > 0 else 16) * S, fy0 + 37 * S
    if face < 0:
        spr = spr.transpose(Image.FLIP_LEFT_RIGHT)
    im.alpha_composite(spr, (fx0 - m, fy0 - m))
    im.alpha_composite(pick, (pcx - pick.width // 2, pcy - pick.height // 2))
    helm = MR.art("cat_helm").resize((size, size), Image.LANCZOS)
    if face < 0:
        helm = helm.transpose(Image.FLIP_LEFT_RIGHT)
    im.alpha_composite(helm, (fx0, fy0))
    fl = tint(MR.art("glow").resize((20 * S, 20 * S), Image.LANCZOS), (1, 0.75, 0.3))
    return add_glow(im, fl, (fx0 + size // 2 - 10 * S, fy0 - S - 10 * S))


def field(name, crop=None, town=None, seed=4242, look=(0, 0)):
    """the scene's playfield: the 16 x 10 cells the screen shows (or crop: (x, y, w, h) in screen pixels at 1x)"""
    rows, ci = scene(name, seed=seed, town=town, look=look)
    return field_of(rows, ci, crop)


def field_of(rows, ci, crop=None, cat=True):
    grid = paint(rows)
    if cat:
        grid = draw_cat(grid, ci)
    # the field: its dark ground, the back wall (one repeating texture over the field) and the grid, which sits at
    # (-fC * CELL, fR * CELL) from the field's top left
    FW, FH = 16 * CELL * SC, 10 * CELL * SC
    im = Image.new("RGBA", (FW, FH), (13, 9, 8, 255))
    wtex, wtc, wvc = ci["wall"]
    if wtex and wtex != "nil":
        wall = tint(sample(MR.art(wtex), wtc, FW, FH), wvc)
        im.alpha_composite(wall)
    gx, gy = ci["gx"], ci["gy"]
    big = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
    big.paste(grid, (int(round(gx * SC)), int(round(-gy * SC))))
    im.alpha_composite(big)
    if crop:
        cx, cy, cw, ch = crop
        return im.crop((int(cx * SC), int(cy * SC), int((cx + cw) * SC), int((cy + ch) * SC)))
    return im


# ---------------------------------------------------------------- the pictures
GOLD = (210, 165, 90)


def gradient(top, bottom, w=W, h=H):
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / (h - 1)
        d.line([(0, y), (w, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bottom)))
    return im.convert("RGBA")


def text(d, xy, s, size, fill, title=False, maxw=None, anchor="mm"):
    f = mc.font(size, title=title)
    while maxw and size > 12 and d.textlength(s, font=f) > maxw:
        size -= 1; f = mc.font(size, title=title)
    off = 3 if size >= 30 else 2
    for dx, dy in ((off, off), (0, off), (off, 0)):
        d.text((xy[0] + dx, xy[1] + dy), s, font=f, fill=(10, 6, 4), anchor=anchor)
    d.text(xy, s, font=f, fill=fill, anchor=anchor)


def rounded(im, r):
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, im.width - 1, im.height - 1], r, fill=255)
    out = im.copy(); out.putalpha(m)
    return out


def panel(base, pic, box, label=None, sub=None, plate="bottom"):
    """pic fitted into box (x, y, w, h) with rounded corners, a soft shadow, a gold edge and a caption plate"""
    x, y, w, h = box
    pic = pic.resize((w, h), Image.LANCZOS)
    sh = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([x + 4, y + 6, x + w + 4, y + h + 6], 14, fill=(0, 0, 0, 160))
    base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    base.alpha_composite(rounded(pic, 14), (x, y))
    d = ImageDraw.Draw(base)
    d.rounded_rectangle([x, y, x + w - 1, y + h - 1], 14, outline=GOLD, width=3)
    if not label:
        return
    ph = 52 if sub else 34
    pw = w - 24
    if plate == "left":
        pw = min(w - 24, int(d.textlength(label, font=mc.font(19))) + 36)
    px0 = x + 12
    py0 = y + h - ph - 12
    pl = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(pl).rounded_rectangle([px0, py0, px0 + pw, py0 + ph], 10, fill=(12, 8, 6, 210))
    base.alpha_composite(pl)
    d = ImageDraw.Draw(base)
    cx = px0 + pw // 2
    if sub:
        text(d, (cx, py0 + 17), label, 19, (255, 222, 150), maxw=pw - 20)
        text(d, (cx, py0 + 38), sub, 14, (238, 228, 212), maxw=pw - 20)
    else:
        text(d, (cx, py0 + ph // 2), label, 19, (255, 222, 150), maxw=pw - 20)


def outline(im):
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 2, W - 3, H - 3], 20, outline=GOLD, width=4)


# what the camp has at each town stage (MineStops.lua MN.TOWN): its buildings' levels and how many decor pieces stand
STAGE_CAMP = {
    1: ("home = 1, smelter = 1, kiln = 0, mason = 0", 0),
    2: ("home = 2, smelter = 1, kiln = 1, mason = 1", 2),
    3: ("home = 3, smelter = 3, kiln = 2, mason = 2", 6),
    4: ("home = 3, smelter = 3, kiln = 2, mason = 2, anvil = 1, assay = 1", 12),
}
TOWN_CAMP = r'''
  MN.CampDefaults(sv)
  sv.camp = { @CAMP@ }
  local n = 0
  for _, d in ipairs(MN.DECOR) do
    if n < @DECOR@ then sv.decor[d.key] = 1; T:MinePlaceDecor(d.key); n = n + 1 end
  end
  T.mineCampRev = (T.mineCampRev or 0) + 1
'''


def surface_strip(stage, cols=(-51, -35, -19, -3), cat_col=None, span=(-47, 3)):
    """the grass and the camp at a town stage, len(cols) screens wide (each screen centred on its column)"""
    parts = []
    for c in cols:
        here = cat_col if cat_col is not None and cols[-1] == c else c
        body = "\n  m:Teleport(-1, %d)\n" % here
        if stage in STAGE_CAMP:
            camp, decor = STAGE_CAMP[stage]
            body = TOWN_CAMP.replace("@CAMP@", camp).replace("@DECOR@", str(decor)) + body
        rows, ci = scene(body, town=stage, picks=stage >= 4)
        parts.append(field_of(rows, ci, cat=(cat_col is not None and cols[-1] == c)))
    strip = Image.new("RGBA", (sum(p.width for p in parts), parts[0].height))
    x = 0
    for p in parts:
        strip.paste(p, (x, 0)); x += p.width
    # each screen shows 16 columns from its centre - 7.5; keep the columns span covers (the whole town, the mine mouth)
    left = cols[0] - 7.5
    return strip.crop((int((span[0] - left) * CELL * SC), 0, int((span[1] - left) * CELL * SC), strip.height))


def endless():
    im = gradient((30, 20, 15), (9, 6, 5))
    mc.glow(im, (250, 380, 950, 700), (255, 110, 30), blur=140, strength=0.30)
    d = ImageDraw.Draw(im)
    text(d, (W // 2, 46), "The Fargodeep Claim", 48, (255, 214, 140), title=True)
    text(d, (W // 2, 94), "A mine of your own under Elwynn Forest, endless sideways and down", 22, (245, 232, 210), maxw=W - 80)
    # the grass: the camp grown into a Deep City by the mine mouth (the cat in the last screen, by the mouth)
    top = surface_strip(5, cat_col=-3)
    sx = SC
    top = top.crop((0, int(8 * sx), top.width, int(294 * sx)))      # 2,000 x 286: the 1,120 x 160 box
    panel(im, top, (40, 122, 1120, 160), "Your camp grows into a town", plate="left")
    y, w, h = 300, 357, 272
    xs = [40, 421, 803]
    # each crop is (x, y, w, h) in the screen's own pixels, w / h = 357 / 272; the captions go under the pictures
    shots = [
        (field("magma", crop=(150, 34, 340, 259)), "The Magma Halls", "Any pick digs any block: hard rock just takes more swings"),
        (field("seal", crop=(166, 0, 440, 335), look=(-2, 1)), "The Molten Core", "The Firelord sleeps by his Seal"),
        (field("deep", crop=(196, 52, 340, 259)), "The Deeps", "A new Deep every 40 rows, on down without end"),
    ]
    for x, (pic, label, sub) in zip(xs, shots):
        panel(im, pic, (x, y, w, h))
        text(d, (x + w // 2, y + h + 24), label, 22, (255, 222, 150), maxw=w)
        text(d, (x + w // 2, y + h + 50), sub, 16, (238, 228, 212), maxw=w)
    outline(im)
    p = os.path.join(OUT, "1.9.0_endless_mine.png")
    im.convert("RGB").save(p, optimize=True)
    print("wrote", p)


def town():
    im = gradient((24, 44, 70), (10, 16, 26))
    d = ImageDraw.Draw(im)
    text(d, (W // 2, 46), "From a Camp to a Deep City", 46, (255, 214, 140), title=True)
    text(d, (W // 2, 92), "Your camp by the mine mouth grows as you build. Looks only, and it never shrinks.", 21,
         (236, 236, 244), maxw=W - 80)
    names = ["Camp", "Hamlet", "Claim Town", "Boomtown", "Deep City"]
    y0, h, gap = 120, 99, 8
    for i, name in enumerate(names):
        strip = surface_strip(i + 1)
        sx = SC
        # the sky above the roofs down to the grass line
        strip = strip.crop((0, int(14 * sx), strip.width, int(191 * sx)))      # 2,000 x 177: the 1,120 x 99 box
        panel(im, strip, (40, y0 + i * (h + gap), 1120, h), name, plate="left")
    outline(im)
    p = os.path.join(OUT, "1.9.0_mine_town.png")
    im.convert("RGB").save(p, optimize=True)
    print("wrote", p)


if __name__ == "__main__":
    which = os.environ.get("SHOWCASE")
    if which in (None, "", "endless"):
        endless()
    if which in (None, "", "town"):
        town()
