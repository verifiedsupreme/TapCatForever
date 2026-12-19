# 1.9.1 nothing the cat wears is cut off, anywhere it is shown.
#
# The art: every cat drawing is SVG in a 256-unit square and used to be rendered inside that square only,
# so anything past it (a wizard hat's tip, a party hat's pompom, long axe blades, crown flames) shipped cut
# flat. Every art tool renders through tools/catcanvas.py now, with room around the square, and the build
# stops on a drawing that reaches the edge of that room; the drawings that were cut reach past the square.
#
# The places that show a cat: each one keeps room for what the look draws (Cat:DrawnBox, CatVector.lua) and
# says how much it has (Cat:SetRoom). For every piece, the box must hold everything the cat really draws as
# it animates, paws resting and tapping (measured with tools/catrender.py's recorder); and in every view
# (the HUD with its text above or below, the party cats, the window's stage, the try-on box, Dyes,
# Adventure, the Casino's slots, blackjack and death roll, the fishing dock, the mine, the welcome box, a
# friend's profile and the dungeon reward box), at the size that view draws the cat, the box must fit the
# room: up to text and buttons for the drawings, up to a hard edge for glows too. And, since a view could say
# it has room it hasn't, the box is checked against where everything around the cat really is (GEOM below):
# no drawing under a button, bar, text or other cat of its view, nothing past a frame that cuts. The HUD is
# checked at other cat and text sizes too, and Adventure's spell effects must move with its cat.
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools"))

SLOTS = ("head", "shoulder", "back", "chest", "main", "off", "effect", "skin", "acc", "race", "pattern", "neck", "belt")


# drawings that end exactly on the edge of the old 256 square, each looked at with tools/edge_audit.py (rendered
# with far more room and their clip paths and masks widened): they are drawn to end there (a cape's side drape,
# a snake's head at the very edge, a fade at the bottom), not cut
EDGE_OK = {
    "cos:alcaz_mask:horns", "cos:back_batwings:b", "cos:back_batwings:f", "cos:bfd_rod:f",
    "cos:blackmaw_cape:f", "cos:blackmaw_horns:veins", "cos:blackmaw_shoulders:f", "cos:blackscale_cape:f",
    "cos:brd_crown:f", "cos:brs_helm:fl3", "cos:devilsaur_cape:fl1", "cos:devilsaur_cape:fl3",
    "cos:drowned_harpoon:fl2", "cos:fx_bfd_drift:tent1", "cos:fx_bfd_drift:tent2", "cos:fx_bfd_drift:tent3",
    "cos:fx_brs_storm:fl1", "cos:fx_brs_storm:fl3", "cos:fx_excav_mist:fl1", "cos:fx_excav_mist:mist",
    "cos:fx_scholo_ghosts:fl1", "cos:fx_sm_vigil:fl1", "cos:fx_sm_vigil:fl3", "cos:fx_thanes_vigil:fl1",
    "cos:fx_thanes_vigil:fl2", "cos:fx_thanes_vigil:fl3", "cos:fx_uld_stones:fl1", "cos:fx_uld_stones:fl2",
    "cos:fx_uld_stones:fl3", "cos:lotus_cape:glow", "cos:mara_crown:fl1", "cos:mara_crown:fl3",
    "cos:mara_crown:fl4", "cos:medic_aura:halo", "cos:moonreg_weapon:glow", "cos:pinchy_head:f",
    "cos:rfk_spear:f", "cos:scholo_scythe:mask", "cos:shapers_hammer:fl3", "cos:shapers_shoulders:f",
    "cos:st_shoulders:glow", "cos:strat_helm:f", "cos:sulfuron_head:f", "cos:thhoard_head:f",
    "cos:thvault_aura:fl3", "cos:uld_crown:mask", "cos:wc_shoulders:f", "cos:wc_shoulders:tongue1",
    "cos:zf_helm:fl1", "cos:zf_helm:fl2", "cos:zf_helm:fl3", "cos:zf_helm:fl4", "inv_shield_11"
}


def check_art():
    """every place that turns cat drawings into textures renders them with room around the 256 square
    (tools/catcanvas.py), and the drawings that reach past it are whole"""
    import re
    src = {f: open(os.path.join(ROOT, "tools", f), encoding="utf-8").read()
           for f in ("build_vector_art.py", "setlib.py", "make_custom_legendaries.py", "make_faces.py", "make_renown_art.py")}
    for f, text in src.items():
        assert "catcanvas.render(" in text and "catcanvas.emit(" in text, "cat clip: %s renders cat drawings without catcanvas" % f
        # a direct Chromium render of a 256 square would cut them again
        assert not re.search(r'render_svg\.js"\),\s*\w+,\s*"(256|512)"', text), "cat clip: %s renders the bare 256 square" % f
    import catcanvas
    assert catcanvas.PAD >= 64, "cat clip: catcanvas.PAD shrank to %d" % catcanvas.PAD
    # the build stops on a drawing that reaches the padded edge
    from PIL import Image
    edge = Image.new("RGBA", (catcanvas.SIDE, catcanvas.SIDE), (0, 0, 0, 0)); edge.putpixel((0, 40), (255, 255, 255, 255))
    try:
        catcanvas.crop(edge, 1); raise AssertionError("cat clip: catcanvas.crop let a drawing at the padded edge through")
    except catcanvas.CropError: pass
    # drawings that were cut flat before 1.9.1 reach past the square now (canvas units: the 512 canvas)
    files = ["VectorData.lua"] + ["Sets/" + f for f in sorted(os.listdir(os.path.join(ROOT, "Sets"))) if f.endswith(".lua")]
    vec = {}
    rx = re.compile(r'"([^"]+)"\]\s*=\s*\{\s*"([^"]+)",\s*(-?\d+),\s*(-?\d+),\s*(\d+),\s*(\d+),')
    for f in files:
        for m in rx.finditer(open(os.path.join(ROOT, f), encoding="utf-8").read()):
            k, t, x, y, w, h = m.groups(); vec[k] = (int(x), int(y), int(w), int(h))
    past = {  # drawing: (side, at least this far past it)
        "cos:head_wizard:f": ("top", 12), "cos:head_partyhat:f": ("top", 20), "cos:head_headdress:f": ("top", 20),
        "achievement_profession_chefhat": ("top", 10), "inv_axe_24": ("right", 28), "inv_staff_31": ("top", 10),
        "inv_shield_27": ("bottom", 12), "cos:wpn_scythe:f": ("right", 8), "cat:face_pet10": ("top", 2),
        "cos:mc_crown:fl1": ("top", 60), "cos:shapers_hammer:fl1": ("right", 60), "cos:kroldok_helm:sb2": ("top", 10),
        "cos:fx_bfd_drift:tent1": ("left", 10), "cos:fx_bfd_drift:tent3": ("right", 30),
    }
    # a drawing that ends exactly on the old square's edge may be cut by a clip path or mask inside its SVG,
    # which the build can't see (Blackfathom Deeps' fade mask did that): each must have been looked at
    edge = sorted(k for k, (x, y, w, h) in vec.items() if x == 0 or y == 0 or x + w == 512 or y + h == 512)
    new = [k for k in edge if k not in EDGE_OK]
    assert not new, ("cat clip: drawings end exactly on the old 256 square's edge, maybe cut inside their SVG: %s. Run "
                     "python3 tools/edge_audit.py %s and add the whole ones to EDGE_OK" % (", ".join(new), " ".join(new)))
    for k, (side, d) in past.items():
        assert k in vec, "cat clip: no drawing " + k
        x, y, w, h = vec[k]
        got = {"top": -y, "left": -x, "right": x + w - 512, "bottom": y + h - 512}[side]
        assert got >= d, "cat clip: %s ends %d units past the %s of the square, was cut there before 1.9.1 (want %d)" % (k, got, side, d)
    return len(vec)


TRUTH = r'''
local AX = { TOPLEFT = 0, TOP = .5, TOPRIGHT = 1, LEFT = 0, CENTER = .5, RIGHT = 1, BOTTOMLEFT = 0, BOTTOM = .5, BOTTOMRIGHT = 1 }
local AY = { TOPLEFT = 0, TOP = 0, TOPRIGHT = 0, LEFT = .5, CENTER = .5, RIGHT = .5, BOTTOMLEFT = 1, BOTTOM = 1, BOTTOMRIGHT = 1 }
local function vis(t)
  if not t.shown then return false end
  local f = t.parent
  while f do if f.shown == false then return false end; f = f.parent end
  return true
end
-- what a cat really draws now, on the 512 canvas (the cat is 512 px): drawings (Art\v\ c_, i_, k_ textures)
-- in solid, and those plus the effect's base texture (Art\<name>, not Art\v) in glow
function _rec.truth(cat, solid, glow)
  local size = cat.size
  for _, t in ipairs(_rec.texOf(cat.frame)) do
    local p = t.path
    if p and not t.isMask and not t.aFleeting and vis(t) and ((t.alpha or 1) * (t.va or 1)) > 0.03 and t.pt and t.w and t.w > 1 and t.h and t.h > 1 then
      local drawing = p:find("\\v\\[cik]_") ~= nil
      local base = p:find("\\Art\\[^\\]+$") ~= nil and not p:find("\\Art\\cat_") and not p:find("\\Art\\face_")
        and not p:find("\\Art\\paw_")
      if drawing or base then
        local pt, rp = t.pt[1], t.pt[3]
        local rx, ry = AX[rp] * size + t.pt[4], AY[rp] * size - t.pt[5]
        local x0, y0 = rx - AX[pt] * t.w, ry - AY[pt] * t.h
        for _, b in ipairs(drawing and { solid, glow } or { glow }) do
          b[1] = math.min(b[1], x0); b[2] = math.min(b[2], y0)
          b[3] = math.max(b[3], x0 + t.w); b[4] = math.max(b[4], y0 + t.h)
          if drawing then b[5] = p end
        end
      end
    end
  end
end
'''


def check_envelope():
    """Cat:DrawnBox holds everything each piece really draws as it animates, paws resting and tapping"""
    from catrender import CatRender
    r = CatRender()
    lua = r.lua
    lua.execute(TRUTH)
    T = r.TCF
    truth = lua.eval("_rec.truth")
    cat = r.cat(512)
    items = sorted((k, it) for k, it in T.ITEMS.items() if it.slot in SLOTS)
    # real gear drawings: weapons in either paw (mirrored in the left), shields and held items
    gear = []
    for k, e in T.VEC.items():
        if ":" in k: continue
        kind = e[8]
        if kind == "weapon": gear += [("main", k), ("off", k)]
        elif kind in ("shield", "held"): gear.append(("off", k))
    bad, n = [], 0
    def measure(look, secs):
        r.apply(cat, look)
        solid = lua.table_from([1e9, 1e9, -1e9, -1e9, ""]); glow = lua.table_from([1e9, 1e9, -1e9, -1e9])
        steps = max(1, int(secs * 10))
        for down in (False, True):
            r.paws(cat, down, down)
            for _ in range(steps):
                r.step(cat, 0.1)
                truth(cat, solid, glow)
        return solid, glow
    def compare(name, solid, glow):
        for want, got, what in ((solid, cat.DrawnBox(cat, False), "drawing"), (glow, cat.DrawnBox(cat, True), "glow")):
            if want[1] > 1e8: continue
            x0, y0, x1, y1 = got
            if want[1] < x0 - 1 or want[2] < y0 - 1 or want[3] > x1 + 1 or want[4] > y1 + 1:
                bad.append("%s: its %s reaches %.0f %.0f %.0f %.0f, past Cat:DrawnBox %.0f %.0f %.0f %.0f (%s)"
                           % (name, what, want[1], want[2], want[3], want[4], x0, y0, x1, y1, want[5] if what == "drawing" else ""))
    for k, it in items:
        animated = T.AnimOf(it) is not None or it.slot == "effect"
        solid, glow = measure({it.slot: k}, 3.0 if animated else 0.1)
        compare(k, solid, glow); n += 1
    for slot, key in gear:
        g = lua.table_from({"id": "gear:1", "gear": True, "icon": key, "slot": "MAINHAND" if slot == "main" else "OFFHAND",
                            "name": key, "rarity": 3, "c1": lua.table_from([1, 1, 1])})
        solid, glow = measure({slot: g}, 0.1)
        compare("gear %s in the %s hand" % (key, slot), solid, glow); n += 1
    assert not bad, "cat clip: Cat:DrawnBox misses what the cat draws:\n  " + "\n  ".join(bad[:20])
    return n


# The mock frames keep no layout, so each view would only be checked against the room it says it has. This
# records where everything is put (points, sizes, scales, parents, the frames that cut their children) before
# the addon builds its frames, and works out each frame's and text's place on the screen, as the game does.
# Then every look is checked against what really lies around the cat: its drawings may not lie under a
# button, a bar, a slider, a text or another cat of its view, nor cross a frame that cuts (SetClipsChildren);
# its soft glows may not cross such a frame either, unless the view lets them fade out there (Cat:SetRoom
# glowFades: Adventure's scene). The room each view says it has is checked as before.
GEOM = r'''
local SW, SH = 1920, 1080
local AX = { TOPLEFT = 0, TOP = .5, TOPRIGHT = 1, LEFT = 0, CENTER = .5, RIGHT = 1, BOTTOMLEFT = 0, BOTTOM = .5, BOTTOMRIGHT = 1 }
local AY = { TOPLEFT = 1, TOP = 1, TOPRIGHT = 1, LEFT = .5, CENTER = .5, RIGHT = .5, BOTTOMLEFT = 0, BOTTOM = 0, BOTTOMRIGHT = 0 }
local FONT = { GameFontNormalHuge = 20, GameFontNormalLarge = 16, GameFontHighlightLarge = 16, GameFontNormalSmall = 10,
  GameFontHighlightSmall = 10, GameFontDisableSmall = 10, GameFontNormal = 12, GameFontHighlight = 12, GameFontDisable = 12 }
_geom = { all = {} }
local G = _geom
local function install(o, parent, kind, font)
  o.gParent, o.gKind, o.gPts, o.gFont = parent, kind, {}, font
  G.all[#G.all + 1] = o
  o.SetPoint = function(s, p, a, b, c, d)
    local rel, rp, x, y
    if type(a) == "number" or a == nil and type(b) == "number" then rel, rp, x, y = nil, p, a, b
    else
      rel = a
      if type(b) == "string" then rp, x, y = b, c, d else rp, x, y = p, b, c end
    end
    if type(rel) == "string" then rel = _G[rel] end
    for i, q in ipairs(s.gPts) do if q[1] == p then table.remove(s.gPts, i); break end end
    s.gPts[#s.gPts + 1] = { p, rel, rp or p, x or 0, y or 0 }
  end
  o.ClearAllPoints = function(s) s.gPts = {} end
  o.SetAllPoints = function(s, rel)
    rel = rel or s.gParent
    s.gPts = { { "TOPLEFT", rel, "TOPLEFT", 0, 0 }, { "BOTTOMRIGHT", rel, "BOTTOMRIGHT", 0, 0 } }
  end
  o.SetSize = function(s, w, h) s.gW, s.gH = w, h end
  o.SetWidth = function(s, w) s.gW = w end
  o.SetHeight = function(s, h) s.gH = h end
  o.GetWidth = function(s) return s.gW or 140 end
  o.GetHeight = function(s) return s.gH or 140 end
  o.SetScale = function(s, k) s.gScale = k end
  o.GetScale = function(s) return s.gScale or 1 end
  o.SetParent = function(s, p) s.gParent = p end
  o.GetParent = function(s) return s.gParent end
  o.SetClipsChildren = function(s, v) s.gClip = v and true or nil end
  o.SetJustifyH = function(s, j) s.gJustify = j end
  o.SetFontObject = function(s, f) s.gFont = type(f) == "string" and f or s.gFont end
  if kind ~= "FontString" then
    local cfs, ctx = o.CreateFontString, o.CreateTexture
    o.CreateFontString = function(s, name, layer, font)
      local fs = cfs(s, name, layer, font); install(fs, s, "FontString", font); return fs
    end
    -- (a button with no text and no picture is a click area, not something drawn next to the cat)
    -- (a frame whose texture dims all of it, like the fight's start panel, is a modal panel over the view)
    o.CreateTexture = function(s, ...)
      s.gArt = true
      local t = ctx(s, ...)
      local all, col = t.SetAllPoints, t.SetColorTexture
      t.SetAllPoints = function(x, rel, ...) x.gAll = (rel == nil or rel == s); if x.gAll and x.gA then s.gDim = true end; return all(x, rel, ...) end
      t.SetColorTexture = function(x, r, g, b, a, ...)
        x.gA = (a or 1) >= 0.3 and (r or 0) + (g or 0) + (b or 0) < 0.5 or nil
        if x.gAll and x.gA then s.gDim = true end
        return col(x, r, g, b, a, ...)
      end
      return t
    end
    for _, m in ipairs({ "SetNormalTexture", "SetStatusBarTexture", "SetBackdrop" }) do
      local f = o[m]
      o[m] = function(s, ...) s.gArt = true; return f(s, ...) end
    end
  end
end
local origCF = CreateFrame
CreateFrame = function(kind, name, parent, tmpl)
  local f = origCF(kind, name, parent, tmpl)
  install(f, parent, kind)
  return f
end
install(UIParent, nil, "Frame"); UIParent.gW, UIParent.gH = SW, SH; UIParent.gRoot = true

local function scaleOf(o)
  local k, f = 1, o
  while f do k = k * (f.gScale or 1); f = f.gParent end
  return k
end
-- a text's size on screen: its width if set (a wrapped text), else from its length; its lines
local function textSize(o)
  local t = o.text
  if type(t) ~= "string" or t == "" then return nil end
  t = t:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):gsub("|T.-|t", "WW")
  local size = FONT[o.gFont or ""] or 12
  local cw, lines, long = size * 0.55, 0, 0
  for line in (t .. "\n"):gmatch("(.-)\n") do
    local w = #line * cw
    if o.gW and o.gW > 0 and w > o.gW then lines = lines + math.ceil(w / o.gW); long = math.max(long, o.gW)
    else lines = lines + 1; long = math.max(long, w) end
  end
  return long, lines * size * 1.15
end
G.textSize = textSize
-- where o is on the screen: left, bottom, right, top (screen px, y up), or nil when it isn't placed
local function rect(o, memo, depth)
  if o == UIParent then return 0, 0, SW, SH end
  memo = memo or {}
  local m = memo[o]
  if m then if m == false then return nil end; return m[1], m[2], m[3], m[4] end
  memo[o] = false
  if (depth or 0) > 40 or not o.gPts or #o.gPts == 0 then return nil end
  local k = scaleOf(o)
  local L, R, CX, B, T, CY
  for _, q in ipairs(o.gPts) do
    local rel = q[2] or o.gParent
    if not rel then return nil end
    local l, b, r, t = rect(rel, memo, (depth or 0) + 1)
    if not l then return nil end
    local x = l + AX[q[3]] * (r - l) + q[4] * k
    local y = b + AY[q[3]] * (t - b) + q[5] * k
    local ax, ay = AX[q[1]], AY[q[1]]
    if ax == 0 then L = x elseif ax == 1 then R = x else CX = x end
    if ay == 0 then B = y elseif ay == 1 then T = y else CY = y end
  end
  local w, h
  if o.gKind == "FontString" then
    local tw, th = textSize(o)
    if not tw then return nil end
    w, h = tw * k, th * k
    -- a text box wider than its text: the text sits where it is justified
    if L and R then
      local j = o.gJustify or "CENTER"
      if j == "LEFT" then R = L + w elseif j == "RIGHT" then L = R - w else CX = (L + R) / 2; L, R = nil, nil end
    elseif o.gW and o.gW * k > w then
      local box, j = o.gW * k, o.gJustify or "CENTER"
      if L then L = L + (j == "RIGHT" and box - w or j == "CENTER" and (box - w) / 2 or 0)
      elseif R then R = R - (j == "LEFT" and box - w or j == "CENTER" and (box - w) / 2 or 0) end
    end
  else
    w, h = o.gW and o.gW * k, o.gH and o.gH * k
  end
  if L and R then w = R - L end
  if B and T then h = T - B end
  if not w or not h then return nil end
  local l = L or (R and R - w) or (CX and CX - w / 2)
  local b = B or (T and T - h) or (CY and CY - h / 2)
  if not l or not b then return nil end
  local r, t = l + w, b + h
  -- (a text in a box of its own size stays in it: its box is made to fit it, and this only guesses its lines)
  if o.gKind == "FontString" and o.gParent and o.gParent.gW and o.gParent.gH then
    local pl, pb, pr, pt = rect(o.gParent, memo, (depth or 0) + 1)
    if pl then l, b, r, t = math.max(l, pl), math.max(b, pb), math.min(r, pr), math.min(t, pt) end
    if r <= l or t <= b then return nil end
  end
  memo[o] = { l, b, r, t }
  return l, b, r, t
end
G.rect = rect

local function under(o, root) local f = o; while f do if f == root then return true end; f = f.gParent end; return false end
local function rootOf(o) local f = o; while f.gParent and f.gParent ~= UIParent do f = f.gParent end; return f end
-- shown, up to the first frame that also holds the cat (a cat on a page that isn't open still has its page)
local function shownBeside(o, cat)
  local f = o
  while f and not under(cat, f) do if f.shown == false then return false end; f = f.gParent end
  return true
end
local NEIGHBOUR = { Button = true, CheckButton = true, StatusBar = true, EditBox = true, Slider = true }
local function drawnThing(o, cats)
  if o.gKind == "FontString" then return type(o.text) == "string" and o.text ~= "" end
  for _, d in ipairs(cats) do if d.frame and under(d.frame, o) then return false end end   -- (a cat's holder: the cat counts)
  if not NEIGHBOUR[o.gKind] then return false end
  if o.gKind ~= "Button" then return true end
  if o.gArt or (type(o.text) == "string" and o.text ~= "") then return true end
  for _, f in ipairs(G.all) do
    if f.gParent == o and (f.gArt or f.gKind == "FontString" and type(f.text) == "string" and f.text ~= "") then return true end
  end
  return false
end
-- the cat's drawings (glow: and its soft glows) on the screen
local function drawn(c, glow, memo)
  local l, b, r, t = rect(c.frame, memo)
  if not l then return nil end
  local x0, y0, x1, y1 = c:DrawnBox(glow)
  local k = (r - l) / 512
  return l + x0 * k, t - y1 * k, l + x1 * k, t - y0 * k
end
G.drawn = drawn

-- what lies around a view's cat (its frame placed): buttons, bars, sliders, texts and other cats of its
-- view, shown, and not holding the cat nor held by it
function G.neighbours(c, cats)
  local out, root, memo = {}, c.viewFrame or rootOf(c.frame), {}
  local cl, cb, cr, ct = rect(c.frame, memo)
  if not cl then return nil, "the cat's frame is not placed" end
  local vl, vb, vr, vt = rect(root, memo)
  -- (what's on a panel that dims the whole view, like the fight's start panel, is meant to lie over the cat)
  local function overlay(o)
    local f = o
    while f and f ~= root do
      if f.gDim and not under(c.frame, f) then
        local l, b, r, t = rect(f, memo)
        if vl and l and l <= vl + 1 and b <= vb + 1 and r >= vr - 1 and t >= vt - 1 then return true end
      end
      f = f.gParent
    end
    return false
  end
  for _, o in ipairs(G.all) do
    if drawnThing(o, cats) and not under(c.frame, o) and not under(o, c.frame) and under(o, root) and shownBeside(o, c.frame) and not overlay(o) then
      local l, b, r, t = rect(o, memo)
      -- (a click area or box laid over the whole cat is its background, not a neighbour)
      if l and r - l > 1 and t - b > 1 and not (l <= cl and b <= cb and r >= cr and t >= ct) and l < cr + 120 and r > cl - 120
        and b < ct + 120 and t > cb - 120 then
        out[#out + 1] = o
      end
    end
  end
  for _, d in ipairs(cats) do
    if d ~= c and d.frame and under(d.frame, root) and shownBeside(d.frame, c.frame) and not under(c.frame, d.frame) then out[#out + 1] = d end
  end
  return out, ""
end

local function label(o)
  if o.frame then return "the " .. ((o.room and o.room.name) or "other") .. " cat" end
  local t = o.text
  if type(t) == "table" then t = t.text end
  if type(t) ~= "string" then
    for _, f in pairs(o) do if type(f) == "table" and type(f.text) == "string" and f.gParent == o then t = f.text; break end end
  end
  return string.format("%s %q", o.gKind, tostring(t or ""):sub(1, 30))
end
-- what's wrong with c's place: drawings under a neighbour, or drawings or glows past a frame that cuts
function G.check(c, near)
  local memo = {}
  local out = {}
  local sl, sb, sr, st = drawn(c, false, memo)
  local gl, gb, gr, gt = drawn(c, true, memo)
  if not sl then return "the cat's frame is not placed" end
  for _, o in ipairs(near) do
    local l, b, r, t
    if o.frame then l, b, r, t = drawn(o, false, memo) else l, b, r, t = rect(o, memo) end
    if l and sl < r - 1 and sr > l + 1 and sb < t - 1 and st > b + 1 then
      out[#out + 1] = string.format("its drawing (%.0f,%.0f to %.0f,%.0f) lies under %s (%.0f,%.0f to %.0f,%.0f)", sl, sb, sr, st, label(o), l, b, r, t)
    end
  end
  local f = c.frame.gParent
  while f and f ~= UIParent do
    if f.gClip and f.shown ~= false then
      local l, b, r, t = rect(f, memo)
      if l then
        local function past(x0, y0, x1, y1) return x0 < l - 1 or y0 < b - 1 or x1 > r + 1 or y1 > t + 1 end
        if past(sl, sb, sr, st) then
          out[#out + 1] = string.format("its drawing (%.0f,%.0f to %.0f,%.0f) is cut by its view's edge (%.0f,%.0f to %.0f,%.0f)", sl, sb, sr, st, l, b, r, t)
        elseif past(gl, gb, gr, gt) and not (c.room and c.room.glowFades) then
          out[#out + 1] = string.format("its glow (%.0f,%.0f to %.0f,%.0f) is cut by its view's edge (%.0f,%.0f to %.0f,%.0f)", gl, gb, gr, gt, l, b, r, t)
        end
      end
    end
    f = f.gParent
  end
  return #out > 0 and table.concat(out, "; ") or nil
end
'''


VIEWS = r'''
local T = TapCatForever
local db = T.db
db.ui.testMode = true
local cats = {}
local make = T.CreateCat
T.CreateCat = function(...) local c = make(...); cats[#cats + 1] = c; return c end
local fails = {}
local function ck(c, m) if not c and #fails < 25 then fails[#fails + 1] = m end end
-- every place that shows a cat
db.ui.textAbove, db.ui.textGap, db.ui.catOnly, db.ui.showLevel = true, nil, false, true
T.hud:ApplySettings()
T:PartyTestInject(4)
T:ToggleWindow()
local win = T.window
for i = 1, 12 do pcall(win.SelectTab, win, i) end
T:ToggleDyeVat()
T:ShowWelcome()
T:ShowPartyProfile({ name = "Friend", class = "MAGE", level = 30, look = T:GetAppearance(), eq = {} })
local tier
for _, t in pairs(T.TIERS or {}) do if t.name and t.key then tier = t; break end end
if tier then T:ShowDungeonReward(tier, nil, {}, {}) end
pcall(T.OpenMine, T)
-- (the mine places its cat as it draws a frame)
if T.UI.MINE and T.UI.MINE.v and T.UI.MINE.v.m then pcall(T.UI.MINE.Render, 0.05) end
-- the try-on box shows when the window's character column is folded away
local left = win.parts.left
left:Hide()
win:MirrorPreview({ fur = T.ITEMS.fur_snow })
left:Show()
-- (the note over the window's picture the first time it opens fades by itself after 7 s)
if win.purrHint then win.purrHint:Hide() end
_viewCats = {}
for _, c in ipairs(cats) do
  if c.onLook or c.room then _viewCats[#_viewCats + 1] = c end
end
if T.welcome and T.welcome.cat then _viewCats[#_viewCats + 1] = T.welcome.cat end
table.insert(_viewCats, 1, T.cat)
local seen = {}
for _, c in ipairs(_viewCats) do
  if c ~= T.cat and not (c.room and c.room.name == "Mine") then c:ApplyAppearance({ fur = T.ITEMS.fur_ginger }) end
  local nm = c.room and c.room.name or (c.onLook and "?" or "-")
  seen[#seen + 1] = nm .. "@" .. c.size
end
return table.concat(seen, ", ")
'''

CHECK = r'''
local T = TapCatForever
local CANVAS = 512
-- signed reach past each side of the cat's frame, in screen px (negative: inside the frame)
local function reach(c, glow)
  local x0, y0, x1, y1 = c:DrawnBox(glow)
  local k = c.size / CANVAS
  return -y0 * k, -x0 * k, (x1 - CANVAS) * k, (y1 - CANVAS) * k
end
-- (the same as Cat:Reach, worked out again here from the box)
local SIDES = { "top", "left", "right", "bottom" }
local function fits(c, name, glowOnly)
  local room = c.room
  if not room then return "no room set" end
  local out = {}
  for _, which in ipairs({ { room.solid, false }, { room.clip, true } }) do
    local r, glow = which[1], which[2]
    if r then
      local d = { reach(c, glow) }
      for i, s in ipairs(SIDES) do
        if r[s] and d[i] > r[s] + 1 then
          out[#out + 1] = string.format("%s %s reaches %.1f px past the %s, room %.1f", glow and "glow" or "drawing", room.name, d[i], s, r[s])
        end
      end
    end
  end
  return #out > 0 and table.concat(out, "; ") or nil
end
_fits = fits
-- Adventure: the cat stands higher or further in only for a drawing the scene's edge would cut, never for a
-- soft glow (that kept it off the enemies' ground), and its spell effects and numbers move with it
function _advSync(c)
  local h = c.frame.gParent
  local p = h and h.gPts and h.gPts[1]
  local fx = T.advFx
  if not (p and fx) then return "the Adventure cat's holder or the fight effects are missing" end
  local _, sL, _, sB = c:Overflow(false, true)
  local x, y = math.max(30, 4 + math.ceil(sL)), math.max(10, 4 + math.ceil(sB))
  if p[4] ~= x or p[5] ~= y then return string.format("the Adventure cat stands at %s,%s, its drawings need %d,%d", tostring(p[4]), tostring(p[5]), x, y) end
  if fx.dx ~= x - 30 or fx.dy ~= y - 10 then
    return string.format("the cat stands %d,%d from its spot but its spell effects %s,%s", x - 30, y - 10, tostring(fx.dx), tostring(fx.dy))
  end
end
'''


HUD_FEET = r'''
local T = TapCatForever
local ui, hud, cat = T.db.ui, T.hud, T.cat
local height, infoY
local setH, setP = hud.SetHeight, hud.info.SetPoint
hud.SetHeight = function(s, h) height = h; return setH(s, h) end
hud.info.SetPoint = function(s, p, rel, rp, x, y) infoY = y; return setP(s, p, rel, rp, x, y) end
local bare = { fur = T.ITEMS.fur_ginger }
local tall = { fur = T.ITEMS.fur_ginger, head = T.ITEMS.set_mc_crown or T.ITEMS.head_wizard }
local out = "ok"
for _, anchor in ipairs({ "BOTTOM", "TOPLEFT", "CENTER" }) do
  for _, above in ipairs({ true, false }) do
    ui.point = { anchor, anchor, 10, 200 }; ui.textAbove = above; ui.textGap = 4; ui.catOnly = false
    cat:ApplyAppearance(bare); hud:ApplySettings()
    local function feet()
      local p = ui.point
      local fb = p[1]:find("BOTTOM") and 0 or p[1]:find("TOP") and -height or -height / 2
      return p[4] + fb + (above and 0 or height - 120)
    end
    local f0, h0 = feet(), height
    local look = above and tall or { fur = T.ITEMS.fur_ginger, main = T.ITEMS.set_lotus_weapon }
    cat:ApplyAppearance(look)
    local oT, _, _, oB = cat:Overflow(false, true)
    local head = math.ceil(above and oT or oB)
    if head < 1 then out = "the test look reaches no further than the cat's square (" .. anchor .. ")" end
    if height ~= h0 + head then out = string.format("HUD frame %s after a %d px reach, was %s", tostring(height), head, tostring(h0)) end
    if math.abs(infoY) ~= 4 + head then out = "HUD text at " .. tostring(infoY) .. ", want " .. (4 + head) end
    if math.abs(feet() - f0) > 1e-6 then out = anchor .. ": the cat's feet moved for a tall look (" .. (above and "text above" or "text below") .. ")" end
    cat:ApplyAppearance(bare)
    if height ~= h0 or math.abs(feet() - f0) > 1e-6 then out = anchor .. ": back to the bare look, the HUD did not come back" end
  end
end
hud.SetHeight, hud.info.SetPoint = setH, setP
ui.point = { "BOTTOM", "BOTTOM", 0, 160 }; ui.textAbove = true
hud:ApplySettings()
-- the companion walks beside your cat's drawing, past a wide cape too
T.db.coins = 2000000
T:BuyCompanion("orange"); T:SetCompanion("orange"); T:BuyCompanionWalk()
local wide, best = nil, -1e9   -- the cape or shoulders reaching furthest past both sides of the cat
for _, it in pairs(T.ITEMS) do
  if it.slot == "back" or it.slot == "shoulder" then
    cat:ApplyAppearance({ fur = T.ITEMS.fur_ginger, [it.slot] = it })
    local _, l, r = cat:Reach(false, true)
    if math.min(l, r) > best then wide, best = it, math.min(l, r) end
  end
end
for _, back in ipairs({ false, true }) do
  local look = { fur = T.ITEMS.fur_ginger }
  if back then look[wide.slot] = wide end
  cat:ApplyAppearance(look)
  T:CompanionRefresh()
  local w = T.CompanionWalkerFrame and T.CompanionWalkerFrame()
  if not (w and w:IsShown()) then out = "no companion walking"; break end
  w.placed = false
  _update(1.1)
  local _, rL, rR = cat:Reach(false, true)
  local reach = w.right and rR or rL
  if back and reach < 3 then out = wide.id .. " reaches only " .. reach .. " px past the HUD cat" end
  if w.edge < math.ceil(reach) - 1 then out = string.format("the companion walks %d px from your cat's frame, over a drawing reaching %.1f px", w.edge, reach) end
end
cat:ApplyAppearance(T:GetAppearance())
return out
'''


def check_views(seed, load_addon):
    lua = load_addon(login=False)
    lua.execute(GEOM)
    lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    lua.execute("math.randomseed(%d)" % seed)
    listing = lua.execute(VIEWS)
    lua.execute(CHECK)
    T = lua.eval("TapCatForever")
    cats = lua.eval("_viewCats")
    fits = lua.eval("_fits")
    G = lua.eval("_geom")
    names = set()
    looks = []
    base = T.ITEMS["fur_ginger"]
    for k, it in sorted(T.ITEMS.items()):
        if it.slot in SLOTS: looks.append((k, {it.slot: it}))
    for k, e in sorted(T.VEC.items()):
        if ":" in k: continue
        if e[8] in ("weapon", "shield", "held"):
            for slot in (("main", "off") if e[8] == "weapon" else ("off",)):
                g = lua.table_from({"id": "gear:1", "gear": True, "icon": k, "slot": "MAINHAND" if slot == "main" else "OFFHAND",
                                    "name": k, "rarity": 3, "c1": lua.table_from([1, 1, 1])})
                looks.append(("gear %s (%s)" % (k, slot), {slot: g}))
    # the worst of every slot at once: for each side, the piece of each slot that reaches furthest past it,
    # all worn together
    probe = lua.eval("TapCatForever.CreateCat(UIParent, 512, { preview = true })")
    worst = {}
    for name, look in looks:
        l = dict(look); l.setdefault("fur", base)
        probe.ApplyAppearance(probe, lua.table_from(l))
        for glow in (False, True):
            reach = probe.Reach(probe, glow)
            for i, side in enumerate(("top", "left", "right", "bottom")):
                for slot, it in look.items():
                    key = (side, glow, slot)
                    if key not in worst or reach[i] > worst[key][0]: worst[key] = (reach[i], it)
    for side in ("top", "left", "right", "bottom"):
        for glow in (False, True):
            l = {slot: v[1] for (sd, g, slot), v in worst.items() if sd == side and g == glow}
            looks.append(("every slot's furthest %s piece%s" % (side, " (with glows)" if glow else ""), l))
    bad = []
    n_near = {}
    runs = [(i, None) for i in range(1, len(cats) + 1)]
    # the HUD with its text below the cat too, and its party cats on the left
    runs.append((1, {"textAbove": False, "partySide": "left"}))
    # and bigger or smaller than its text, which keeps its own size (Settings: Cat size, Text size)
    runs.append((1, {"textAbove": True, "partySide": "right", "scale": 1.75}))
    runs.append((1, {"textAbove": False, "scale": 3.0, "textScale": 1.0}))
    runs.append((1, {"textAbove": True, "scale": 0.5, "textScale": 1.5}))
    ui = lua.eval("TapCatForever.db.ui")
    for i, settings in runs:
        c = cats[i]
        if settings:
            for k, v in settings.items(): ui[k] = v
            lua.eval("TapCatForever.hud").ApplySettings(lua.eval("TapCatForever.hud"))
        c.ApplyAppearance(c, lua.table_from({"fur": base}))   # lays the view out once, so it says which it is
        room = c.room
        vname = room.name if room else "?"
        names.add(vname)
        near, why = G.neighbours(c, cats)
        assert near is not None, "cat clip: %s: %s" % (vname, why)
        n_near[vname + ("" if not settings else " %s" % sorted(settings.items()))] = len(near)
        for name, look in looks:
            l = dict(look)
            if "fur" not in l and "skin" not in l: l["fur"] = base
            if vname == "Mine":
                for s in ("head", "main", "off"): l.pop(s, None)
            if vname == "Fishing dock":
                if not (l.get("main") and not l["main"].gear and l["main"].art == "wpn_fishpole"): l["main"] = T.ITEMS["wpn_fishpole"]
                l.pop("off", None)
            if vname == "Fishing buddy":
                continue
            c.ApplyAppearance(c, lua.table_from(l))
            why = fits(c, name)
            if why: bad.append("%s on a %d px cat: %s" % (name, c.size, why))
            why = G.check(c, near) or (vname == "Adventure" and lua.eval("_advSync")(c))
            if why: bad.append("%s in the %s view%s, on a %d px cat: %s" % (name, vname, " " + str(sorted(settings.items())) if settings else "", c.size, why))
        if vname == "Fishing buddy":
            for lv in (1, 2, 4):
                l = {"fur": T.ITEMS["fur_snow"], "main": T.ITEMS["wpn_fishpole_a" if lv >= 4 else "wpn_fishpole"] or T.ITEMS["wpn_fishpole"]}
                if lv >= 2: l["head"] = T.ITEMS["craft_fishing_hat"]
                c.ApplyAppearance(c, lua.table_from(l))
                why = fits(c, "buddy %d" % lv) or G.check(c, near)
                if why: bad.append("fishing buddy level %d: %s" % (lv, why))
        # (back to a bare look: it is a neighbour of the next view's cat)
        c.ApplyAppearance(c, lua.table_from({"fur": base}))
    if bad and os.environ.get("CLIP_SUMMARY"):   # (CLIP_SUMMARY=1: a few failures of each view, to see what broke)
        import collections, re as _re
        per = collections.defaultdict(list)
        for b in bad:
            m = _re.search(r" in the (.*?) view, ", b)
            per[m.group(1) if m else "room"].append(b)
        for k, v in per.items():
            print("==", k, len(v))
            for x in v[:4]: print("   ", x[:600])
    assert not bad, "cat clip: looks cut off or covered in their views (%d):\n  " % len(bad) + "\n  ".join(bad[:25])
    # (back to the HUD's own sizes)
    for k, v in (("scale", 1.0), ("textScale", 1.0), ("textAbove", True), ("partySide", "right")): ui[k] = v
    # the HUD makes room for a tall hat without moving the cat: its feet stay where they were
    r = lua.execute(HUD_FEET)
    assert r == "ok", "cat clip: " + str(r)
    return listing + "; " + ", ".join("%s %d" % (k, v) for k, v in sorted(n_near.items()) if v) + " things around them", len(looks)


def check(seed, load_addon):
    n_tex = check_art()
    listing, n_looks = check_views(seed, load_addon)
    n_env = check_envelope()
    print("cat clip section (%d drawings rendered with room round the square; Cat:DrawnBox holds what %d pieces draw as they animate; "
          "%d looks fit every view: %s): all checks passed" % (n_tex, n_env, n_looks, listing))
