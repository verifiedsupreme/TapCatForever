"""Renders the Fargodeep Claim's surface as the mine screen would draw it, from the addon itself (1.9.0, the endless mine,
steps 8 and 10): it loads the addon in the test harness's Lua 5.1 with the mocked WoW API, records where the screen puts
every texture of the playfield (the sky, the cells, the camp, the town, the glows) and paints them with PIL from
Art/mine/*.tga. The cat is left out (it is the vector cat). Used to look at the camp growing into a town.

usage: python3 tools/mine_render.py <out_dir> [stage ...]   -> <out_dir>/town_<stage>_<col>.png and town_sheet.png
       python3 tools/mine_render.py --picture <out_dir>    -> <out_dir>/picture_sheet.png (the side panel's camp picture)
"""
import os, sys
from PIL import Image, ImageChops
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

RECORD = r'''
  local methods = select(2, debug.getupvalue(getmetatable(UIParent).__index, 1))
  local i = 1
  while true do
    local name, val = debug.getupvalue(getmetatable(UIParent).__index, i)
    if not name then break end
    if name == "methods" then methods = val end
    i = i + 1
  end
  _rec = {}
  local create0 = methods.CreateTexture
  function methods:CreateTexture(name, layer, tmpl, sub)
    local t = create0(self)
    t.parent, t.layer, t.sub = self, layer or "ARTWORK", sub or 0
    t.w, t.h, t.alpha, t.vc, t.tcs = 0, 0, 1, nil, nil
    _rec[#_rec + 1] = t
    return t
  end
  function methods:SetPoint(a, rel, b, x, y)
    if type(rel) == "number" then x, y, rel, b = rel, b, nil, nil end
    self.pa, self.prel, self.pb, self.px, self.py = a, rel, b, x or 0, y or 0
  end
  function methods:ClearAllPoints() self.pa = nil end
  function methods:SetSize(w, h) self.w, self.h = w, h end
  function methods:SetWidth(w) self.w = w end
  function methods:SetHeight(h) self.h = h end
  function methods:SetTexCoord(a, b, c, d) self.tcs = { a, b, c, d } end
  function methods:SetAlpha(a) self.alpha = a end
  function methods:SetVertexColor(r, g, b) self.vc = { r, g, b } end
  function methods:SetColorTexture(r, g, b, a) self.col = { r, g, b, a or 1 }; self.tex = nil end
  function methods:SetBlendMode(m) self.blend = m end
'''

SCENE = r'''
  local T = TapCatForever
  local MN, U = T.MINE, T.UI.MINE
  T.db.ui.testMode = true
  T:SetClass("MAGE")
  T.db.mine = MN.SaveDefaults(4242); T:MineForget()
  local sv = T:MineState()
  T:TestBoost("minecampall"); T:TestBoost("minedecor")
  sv.town = STAGE
  local m = T:Miner()
  m:Teleport(-1, COL)
  T:OpenMine()
  local v = U.v
  for _ = 1, 4 do _clock = (_clock or 0) + 0.05; v.scripts.OnUpdate(v, 0.05) end
  v.dirty = true
  for _ = 1, 4 do _clock = _clock + 0.05; v.scripts.OnUpdate(v, 0.05) end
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
  return table.concat(out, "\n")
'''

# (1.9.1) the whole playfield as the screen draws it: the far layer, the back wall and the sky on the field, the next
# layer's far layer and wall behind the grid, the cells and their decor, the lamps' light, the particles, the cat
# (tools/make_mine_showcase.py draws it). FIELD_RECORD records SetAllPoints too; FIELD_DUMP (Lua, after a scene)
# returns the lines paint_field reads.
FIELD_RECORD = RECORD + r'''
  function methods:SetAllPoints(rel) self.pa, self.prel, self.pb, self.px, self.py = "ALL", rel or false, nil, 0, 0 end
  function methods:SetRotation(r) self.rot = r end
'''
FIELD_DUMP = r'''
  local v = U.v
  local tag = { [v.field] = "field", [v.backLayer] = "back", [v.grid] = "grid", [v.gridFx] = "fx", [v.P.layer] = "fx", [v.F.layer or false] = "fx" }
  local order = { field = 0, back = 1, grid = 2, fx = 3 }
  local out = {}
  for _, t in ipairs(_rec) do
    local where = tag[t.parent]
    if t.parent == v.P.layer then where = "px" end
    if where and t.shown and t.pa and (t.tex or t.col) then
      local rel = t.prel
      local relTag = (rel == false or rel == nil) and where or (tag[rel] or (rel == v.P.layer and "fx") or "?")
      if relTag ~= "?" then
        local tc = t.tcs or { 0, 1, 0, 1 }
        local vc = t.vc or { 1, 1, 1 }
        out[#out + 1] = table.concat({ where, t.layer, t.sub, tostring(t.tex or "COLOR"), t.pa, t.px, t.py, t.w, t.h,
          tc[1], tc[2], tc[3], tc[4], t.alpha or 1, vc[1], vc[2], vc[3], t.blend or "BLEND",
          t.col and t.col[1] or 0, t.col and t.col[2] or 0, t.col and t.col[3] or 0, t.col and t.col[4] or 0, relTag }, "|")
      end
    end
  end
  local h = v.catHolder
  local hd = v.pick[2].vc or { 1, 1, 1 }
  local cat = table.concat({ "CAT", h.px, h.py, v.fC or 0, v.fR or 0, v.face or 1, v.pick[1].rot or 0, hd[1], hd[2], hd[3],
    U.FIELD_W, U.FIELD_H, U.CELL }, "|")
  return cat .. "\n" .. table.concat(out, "\n")
'''
FIELD_ORDER = {"field": 0, "back": 1, "grid": 2, "fx": 3, "px": 9}


def _piece(tex, tcs, pw, ph, vc, rgba):
    if tex == "COLOR":
        return Image.new("RGBA", (pw, ph), tuple(int(c * 255) for c in rgba))
    src = art(tex)
    sw, sh = src.size
    l, r, t, b = tcs
    if min(l, t) < 0 or max(r, b) > 1:
        import math
        nx, ny = int(math.floor(l)), int(math.floor(t))
        tx, ty = max(1, int(math.ceil(r)) - nx), max(1, int(math.ceil(b)) - ny)
        big = Image.new("RGBA", (sw * tx, sh * ty))
        for i in range(tx):
            for j in range(ty):
                big.paste(src, (i * sw, j * sh))
        src, l, r, t, b = big, (l - nx) / tx, (r - nx) / tx, (t - ny) / ty, (b - ny) / ty
        sw, sh = src.size
    flip = l > r
    l2, r2 = min(l, r), max(l, r)
    crop = src.crop((int(round(l2 * sw)), int(round(t * sh)), max(int(round(l2 * sw)) + 1, int(round(r2 * sw))),
                     max(int(round(t * sh)) + 1, int(round(b * sh)))))
    if flip:
        crop = crop.transpose(Image.FLIP_LEFT_RIGHT)
    piece = crop.resize((pw, ph), Image.LANCZOS)
    if vc != [1, 1, 1]:
        ch = piece.split()
        piece = Image.merge("RGBA", [ch[k].point(lambda p, k=k: int(min(255, p * vc[k]))) for k in range(3)] + [ch[3]])
    return piece


def paint_field(lines, S=2, cat=True, look=None):
    """the playfield (FIELD_W x FIELD_H) from FIELD_DUMP's lines, S times as big, with the cat (tools/make_mine_showcase.py)"""
    f = lines[0].split("|")
    hx, hy, fC, fR, face, rot = float(f[1]), float(f[2]), float(f[3]), float(f[4]), int(float(f[5])), float(f[6])
    tint = tuple(float(x) for x in f[7:10])
    FW, FH, CELL = int(float(f[10])), int(float(f[11])), int(float(f[12]))
    # everything is painted on a canvas whose origin is the grid's top left (the field sits at (fC, fR) cells in it)
    gx, gy = fC * CELL, fR * CELL
    W, H = (FW + 2 * CELL) * S, (FH + 2 * CELL) * S
    im = Image.new("RGBA", (W, H), (13, 9, 8, 255))
    items = []
    for n, ln in enumerate(lines[1:]):
        if not ln:
            continue
        q = ln.split("|")
        items.append(((FIELD_ORDER[q[0]], LAYERS.get(q[1], 2), int(q[2]), n), q))
    items.sort(key=lambda t: t[0])
    done_cat = False
    for key, q in items:
        if cat and not done_cat and key[0] > 3:
            im = _cat(im, hx, hy, face, rot, tint, S, look)
            done_cat = True
        where, layer, sub, tex, pa = q[0], q[1], int(q[2]), q[3], q[4]
        px, py, w, h = float(q[5]), float(q[6]), float(q[7]), float(q[8])
        tcs = [float(x) for x in q[9:13]]
        alpha, vc, blend = float(q[13]), [float(x) for x in q[14:17]], q[17]
        rgba = [float(x) for x in q[18:22]]
        rel = q[22]
        if tex != "COLOR" and "mine" not in tex.replace("\\", "/").split("/")[-2:-1]:
            continue
        ox, oy = (gx, gy) if rel == "field" else (0, 0)
        if pa == "ALL":
            if rel != "field":
                continue
            x0, y0, w, h = ox, oy, FW, FH
        else:
            if w <= 0 or h <= 0:
                continue
            x, y = px + ox, -py + oy
            if pa == "TOPLEFT": x0, y0 = x, y
            elif pa == "BOTTOM": x0, y0 = x - w / 2, y - h
            elif pa == "BOTTOMLEFT": x0, y0 = x, y - h
            elif pa == "CENTER": x0, y0 = x - w / 2, y - h / 2
            elif pa == "TOP": x0, y0 = x - w / 2, y
            else: continue
        X0, Y0 = int(round(x0 * S)), int(round(y0 * S))
        pw, ph = max(1, int(round((x0 + w) * S)) - X0), max(1, int(round((y0 + h) * S)) - Y0)
        piece = _piece(tex, tcs, pw, ph, vc, rgba)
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
    if cat and not done_cat:
        im = _cat(im, hx, hy, face, rot, tint, S, look)
    return im.crop((int(gx * S), int(gy * S), int((gx + FW) * S), int((gy + FH) * S)))


def _cat(im, hx, hy, face, rot, tint, S, look):
    import make_mine_showcase as SH
    return SH.draw_cat(im, dict(x=hx, y=hy, face=face, rot=rot, tint=tint), S, look)


LAYERS = {"BACKGROUND": 0, "BORDER": 1, "ARTWORK": 2, "OVERLAY": 3}
FRAMES = {"back": 0, "grid": 1, "fx": 2}
_cache = {}


def art(path):
    name = path.replace("\\", "/").split("/")[-1]
    if name not in _cache:
        _cache[name] = Image.open(os.path.join(ROOT, "Art", "mine", name + ".tga")).convert("RGBA")
    return _cache[name]


def render(stage, col, out):
    import test_harness as th
    lua = th.load_addon()
    lua.execute(RECORD)
    rows = lua.execute(SCENE.replace("STAGE", str(stage)).replace("COL", str(col))).split("\n")
    W, H = 17 * 40, 11 * 40
    im = Image.new("RGBA", (W, H), (13, 9, 8, 255))
    items = []
    for n, ln in enumerate(rows):
        f = ln.split("|")
        where, layer, sub, tex, pa = f[0], f[1], int(f[2]), f[3], f[4]
        px, py, w, h = float(f[5]), float(f[6]), float(f[7]), float(f[8])
        tcs = [float(x) for x in f[9:13]]
        alpha, vc, blend = float(f[13]), [float(x) for x in f[14:17]], f[17]
        rgba = [float(x) for x in f[18:22]]
        items.append(((FRAMES[where], LAYERS.get(layer, 2), sub, n), tex, pa, px, py, w, h, tcs, alpha, vc, blend, rgba))
    items.sort(key=lambda t: t[0])
    for _, tex, pa, px, py, w, h, tcs, alpha, vc, blend, rgba in items:
        if w <= 0 or h <= 0:
            continue
        # the anchor: the texture's point pa sits at (px, -py) from the grid's top left
        x, y = px, -py
        if pa == "TOPLEFT": x0, y0 = x, y
        elif pa == "BOTTOM": x0, y0 = x - w / 2, y - h
        elif pa == "BOTTOMLEFT": x0, y0 = x, y - h
        elif pa == "CENTER": x0, y0 = x - w / 2, y - h / 2
        elif pa == "TOP": x0, y0 = x - w / 2, y
        else: continue
        if tex != "COLOR" and "mine" not in tex.replace("\\", "/").split("/")[-2:-1]:
            continue
        if tex == "COLOR":
            piece = Image.new("RGBA", (max(1, int(w)), max(1, int(h))), tuple(int(c * 255) for c in rgba))
        else:
            src = art(tex)
            sw, sh = src.size
            l, r, t, b = tcs
            crop = src.crop((int(round(l * sw)), int(round(t * sh)), max(int(round(l * sw)) + 1, int(round(r * sw))),
                             max(int(round(t * sh)) + 1, int(round(b * sh)))))
            piece = crop.resize((max(1, int(round(w))), max(1, int(round(h)))), Image.LANCZOS)
            if vc != [1, 1, 1]:
                rr, gg, bb, aa = piece.split()
                rr = rr.point(lambda p: int(p * vc[0])); gg = gg.point(lambda p: int(p * vc[1])); bb = bb.point(lambda p: int(p * vc[2]))
                piece = Image.merge("RGBA", (rr, gg, bb, aa))
        if alpha < 1:
            a = piece.split()[3].point(lambda p: int(p * alpha))
            piece.putalpha(a)
        X, Y = int(round(x0)), int(round(y0))
        if blend == "ADD":
            layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
            layer.paste(piece, (X, Y), piece)
            a = layer.split()[3]
            rgb = Image.merge("RGB", [ImageChops.multiply(ch, a) for ch in layer.split()[:3]])
            base = im.convert("RGB")
            im = Image.merge("RGBA", (*ImageChops.add(base, rgb).split(), im.split()[3]))
        else:
            layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
            layer.paste(piece, (X, Y))
            im.alpha_composite(layer)
    path = os.path.join(out, "town_%d_%d.png" % (stage, col))
    im.save(path)
    return im


PICTURE = r'''
  local T = TapCatForever
  local MN, U = T.MINE, T.UI.MINE
  T.db.ui.testMode = true
  T:SetClass("MAGE")
  T.db.mine = MN.SaveDefaults(4242); T:MineForget()
  local sv = T:MineState()
  T:TestBoost("minecampall"); T:TestBoost("minedecor")
  sv.town = STAGE
  T:OpenMine()
  local v = U.v
  v.campPic:Refresh(sv, true)
  local out = {}
  for _, t in ipairs(_rec) do
    if t.parent == v.campPic.frame and t.shown and t.pa and t.tex and t.prel == v.campPic.frame then
      local tc = t.tcs or { 0, 1, 0, 1 }
      local vc = t.vc or { 1, 1, 1 }
      out[#out + 1] = table.concat({ t.layer, t.sub, t.tex, t.pa, t.px, t.py, t.w, t.h, tc[1], tc[2], tc[3], tc[4], vc[1], vc[2], vc[3] }, "|")
    end
  end
  return v.campPic.w .. "|" .. v.campPic.h .. "\n" .. table.concat(out, "\n")
'''


def picture(stage, out, scale=3):
    """the side panel's camp picture (204 x 88) at a stage, drawn scale times as big"""
    import test_harness as th
    lua = th.load_addon()
    lua.execute(RECORD)
    rows = lua.execute(PICTURE.replace("STAGE", str(stage))).split("\n")
    W, H = [int(float(x)) for x in rows[0].split("|")]
    S = scale
    im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 255))
    sky = art("sky")
    im.alpha_composite(sky.crop((0, 0, sky.size[0] // 2, sky.size[1])).resize((W * S, H * S), Image.LANCZOS))
    g = int(H * 0.18)
    im.alpha_composite(Image.new("RGBA", (W * S, g * S), (97, 163, 61, 255)), (0, (H - g) * S))
    items = []
    for n, ln in enumerate(rows[1:]):
        if not ln:
            continue
        f = ln.split("|")
        if "mine" not in f[2].replace("\\", "/"):
            continue
        items.append(((LAYERS.get(f[0], 2), int(f[1]), n), f[2], f[3], float(f[4]), float(f[5]), float(f[6]), float(f[7]),
                      [float(x) for x in f[8:12]], [float(x) for x in f[12:15]]))
    items.sort(key=lambda t: t[0])
    for _, tex, pa, px, py, w, h, tcs, vc in items:
        src = art(tex)
        sw, sh = src.size
        l, r, t, b = tcs
        piece = src.crop((int(l * sw), int(t * sh), int(r * sw), int(b * sh))).resize((max(1, int(w * S)), max(1, int(h * S))), Image.LANCZOS)
        if vc != [1, 1, 1]:
            ch = piece.split()
            piece = Image.merge("RGBA", [ch[k].point(lambda p, k=k: int(p * vc[k])) for k in range(3)] + [ch[3]])
        x, y = px, -py
        if pa == "BOTTOM": x0, y0 = x - w / 2, y - h
        elif pa == "TOPLEFT": x0, y0 = x, y
        else: continue
        layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
        layer.paste(piece, (int(x0 * S), int(y0 * S)))
        im.alpha_composite(layer)
    return im


def main():
    if "--picture" in sys.argv:
        args = [a for a in sys.argv[1:] if a != "--picture"]
        out = args[0] if args else "."
        sheet = Image.new("RGBA", (204 * 3, 88 * 3 * 5), (0, 0, 0, 255))
        for i in range(5):
            sheet.paste(picture(i + 1, out), (0, i * 88 * 3))
        sheet.save(os.path.join(out, "picture_sheet.png"))
        print("rendered the camp picture at 5 stages into", out)
        return
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    stages = [int(s) for s in sys.argv[2:]] or [1, 2, 3, 4, 5]
    cols = [-3, -20, -36]
    sheet = Image.new("RGBA", (17 * 40 * len(cols), 11 * 40 * len(stages)), (0, 0, 0, 255))
    for i, st in enumerate(stages):
        for j, c in enumerate(cols):
            sheet.paste(render(st, c, out), (j * 17 * 40, i * 11 * 40))
    sheet.save(os.path.join(out, "town_sheet.png"))
    print("rendered", len(stages) * len(cols), "views into", out)


if __name__ == "__main__":
    main()
