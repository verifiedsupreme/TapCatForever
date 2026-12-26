# 1.9.2 hotfix: on the Professions tab's Hunting Grounds the creatures sat outside their boxes (the
# Barrens strider's head cut off at the top, a raptor running off the left edge, the devilsaur filling the
# whole box and cut on every side, a tiny panther). Each was a PlayerModel with one fixed camera that the
# game resets when the model loads. Now one shared fitter (UI_ModelFit.lua, TCF.ModelFit.NewBox) puts each
# creature in a clipping frame the size of the box (less its 3 px border) and fits it there with a small
# margin, feet on the floor, at every turn it makes. The Darkmoon Faire's big card uses it for a companion
# prize, fitted for its sway of 0.5 +- 0.6 radians.
#
# This runs the real fitter against a mock ModelScene with a level perspective camera (the one in
# tools/tests/test_adv_fit.py) and checks:
#   - every display ID shown in a box has a size row (ModelBoundsData.lua), and fits its box with the
#     margin at several UI scales, whichever way the game turns out to measure and draw it (the
#     display-scale switch, three measuring modes: without the display scale, with it, not at all), and
#     fills it (not a tiny creature), feet on the floor
#   - the box's frame clips its children, and the material chip, count and glow stay above the model
#   - a display with no model shows the material's picture (at once, or when found out while loading), and
#     a client with no 3D scene shows the pictures as before
#   - a slow-loading model is fitted from its size row after 6 s, shown, and fitted again once when it
#     arrives
#   - after the fit there are no bounding-box queries and no per-frame work (the Faire's sway: one SetYaw)
#   - a row that keeps its creature is not loaded again on a refresh, nor when it is hidden and shown
# Run on its own:  python3 <scratch runner> <repo> <seed> model_fit
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def ck(c, m):
    if not c:
        raise AssertionError("model fit: " + m)


MOCK = r'''
  local T = TapCatForever
  _mf = { es = 1, drawRaw = true, measure = "raw", loadAfter = 0, noModel = {}, noFile = {}, bb = 0, yaw = 0, sets = 0, scenes = {} }
  local D = T.ModelFit.CAM_DIST
  local FOV = T.ModelFit.FOV
  local realCreate = CreateFrame
  local function noop() end
  local function obj(t) return setmetatable(t, { __index = function(_, k) if type(k) == "string" and k:match("^%u") then return noop end end }) end
  -- frame levels as the game sets them (one over the parent) and the clipping flag
  local function dress(f, parent)
    f._parent = parent
    f._lvl = ((type(parent) == "table" and parent._lvl) or 0) + 1
    f.SetFrameLevel = function(self, l) self._lvl = l end
    f.GetFrameLevel = function(self) return self._lvl end
    f.SetClipsChildren = function(self, v) self._clips = v end
    f.SetSize = function(self, w, h) self._w, self._h = w, h end
    f._pts = {}
    f.SetPoint = function(self, ...) self._pts[#self._pts + 1] = { ... } end
    f.ClearAllPoints = function(self) self._pts = {} end
  end
  CreateFrame = function(kind, name, parent, ...)
    if kind ~= "ModelScene" or _mf.noScene then
      local f = realCreate(kind == "ModelScene" and "Frame" or kind, name, parent, ...)
      dress(f, parent)
      if kind == "ModelScene" then f.CreateActor = nil end
      return f
    end
    local sc = realCreate("Frame", name, parent); dress(sc, parent)
    sc.W, sc.H, sc.cam = 0, 0, { -D, 0, 0 }
    function sc:GetWidth() return self.W end
    function sc:GetHeight() return self.H end
    function sc:SetSize(w, h) self.W, self.H = w, h end
    function sc:GetEffectiveScale() return _mf.es end
    function sc:SetCameraPosition(x, y, z) self.cam = { x, y, z } end
    function sc:SetCameraOrientationByYawPitchRoll() end
    -- the camera looks along +X, Z up, screen-right is -Y; the field of view spans the height; physical pixels
    function sc:Project3DPointTo2D(x, y, z)
      local d = x - self.cam[1]
      if d <= 0 then return nil end
      local f = (self.H / 2) / math.tan(FOV / 2)
      return (self.W / 2 - (y - self.cam[2]) * f / d) * _mf.es, (self.H / 2 + (z - self.cam[3]) * f / d) * _mf.es, d
    end
    function sc:CreateActor()
      local a = obj({ s = 1, yaw = 0, alpha = 1, scene = sc })
      function a:SetModelByCreatureDisplayID(id)
        _mf.sets = _mf.sets + 1
        if _mf.noModel[id] then return false end
        self.id, self.t0 = id, _clock
        return true
      end
      function a:ClearModel() self.id = nil end
      function a:IsLoaded() return self.id ~= nil and not _mf.noFile[self.id] and _clock - self.t0 >= _mf.loadAfter end
      function a:GetModelFileID() if not self.id or _mf.noFile[self.id] then return nil end return 100000 + self.id end
      function a:SetScale(v) self.s = v end
      function a:GetScale() return self.s end
      function a:SetYaw(y) self.yaw = y; _mf.yaw = _mf.yaw + 1 end
      function a:SetAlpha(v) self.alpha = v end
      -- the game's measured box at scale 1, in one of three ways
      function a:GetActiveBoundingBox()
        _mf.bb = _mf.bb + 1
        if not self.id or _mf.measure == "none" or (type(self.IsLoaded) == "function" and not self:IsLoaded()) then return nil end
        local d = T.MODEL_BOUNDS[self.id]
        local m = _mf.measure == "raw" and 1 / d[5] or 1
        -- (_mf.bbScaled: a game whose measured box follows the actor's scale, so it must be measured at scale 1)
        if _mf.bbScaled then m = m * self.s end
        return -d[2] / 2 * m, -d[3] / 2 * m, d[4] * m, d[2] / 2 * m, d[3] / 2 * m, (d[4] + d[1]) * m
      end
      sc.actor = a
      return a
    end
    _mf.scenes[#_mf.scenes + 1] = sc
    return sc
  end
  -- where the drawn model lands in its scene at a yaw (UI units from the scene's bottom-left): the game draws
  -- the size row without the display scale when _mf.drawRaw
  function _mfDrawn(sc, a, yaw)
    local d = T.MODEL_BOUNDS[a.id]
    local m = _mf.drawRaw and 1 / d[5] or 1
    local c, s_ = math.cos(yaw), math.sin(yaw)
    local u1, u2, v1, v2 = math.huge, -math.huge, math.huge, -math.huge
    for _, x in ipairs({ -d[2] / 2 * m, d[2] / 2 * m }) do
      for _, y in ipairs({ -d[3] / 2 * m, d[3] / 2 * m }) do
        for _, z in ipairs({ d[4] * m, (d[4] + d[1]) * m }) do
          local rx, ry = x * c - y * s_, x * s_ + y * c
          local u, v = sc:Project3DPointTo2D(rx * a.s, ry * a.s, z * a.s)
          u, v = u / _mf.es, v / _mf.es
          u1, u2, v1, v2 = math.min(u1, u), math.max(u2, u), math.min(v1, v), math.max(v2, v)
        end
      end
    end
    return u1, u2, v1, v2
  end
'''

PRELUDE = r'''
  local T = TapCatForever
  local M = T.ModelFit
  local fails = {}
  local function ck(c, m) if not c and #fails < 15 then fails[#fails + 1] = m end end
  T.Chat = function() end
  local function cat(class) T.db.class = class; T.tradeClass = nil end
  local function settle(b, n)
    for _ = 1, n or 400 do
      if not (b.loading or b.watch) then return end
      _clock = _clock + 0.05
      b:Step(0.05)
    end
  end
'''


def _load(load_addon, seed, scene=True):
    lua = load_addon(login=False)
    lua.execute("math.randomseed(%d)" % seed)
    lua.execute(MOCK)
    if not scene:
        lua.execute("_mf.noScene = true")
    lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    return lua


def _run(lua, body, what):
    r = lua.execute(PRELUDE + body + "\n  return table.concat(fails, '; ')")
    if r:
        raise AssertionError("model fit, %s: %s" % (what, r))


def _fits(seed, load_addon):
    """Every display shown in a box fits it, at several UI scales, in both drawing worlds and all three
    measuring modes."""
    lua = _load(load_addon, seed)
    _run(lua, r'''
  -- the boxes: a Hunting Grounds / Cloth Spots row (92x54, 3 px border: 86x48) and the Faire's big card's
  -- emblem window (72x72, turning 0.5 +- 0.6)
  local prof, comps, seen = {}, {}, {}
  for _, fam in ipairs({ "skinning", "cloth", "mining" }) do
    for _, o in ipairs(T.FAMILIES[fam].ops) do
      if o[5] and not seen[o[5]] then seen[o[5]] = true; prof[#prof + 1] = o[5] end
    end
  end
  ck(#prof == 17, "17 creatures in the Hunting Grounds and Cloth Spots: " .. #prof)
  for _, id in ipairs(prof) do ck(T.MODEL_BOUNDS[id], "a size row for display " .. id) end
  local cseen = {}
  for _, c in ipairs(T.COMPANIONS) do if c.display and not cseen[c.display] then cseen[c.display] = true; comps[#comps + 1] = c.display end end
  for _, p in pairs(T.FAIRE.PRIZE_BY_ID) do
    local c = p.kind == "companion" and T.COMPANION_BY_KEY[p.companion]
    if c and c.display and not cseen[c.display] then cseen[c.display] = true; comps[#comps + 1] = c.display end
  end
  local compsWithRow = {}
  for _, id in ipairs(comps) do if T.MODEL_BOUNDS[id] then compsWithRow[#compsWithRow + 1] = id end end
  ck(#compsWithRow == #comps, "every companion has a size row: " .. #compsWithRow .. " of " .. #comps)
  local kinds = {
    { name = "row", ids = prof, w = 86, h = 48, facing = -0.6, sway = 0 },
    { name = "Faire card", ids = compsWithRow, w = 72, h = 72, facing = 0.5, sway = 0.6 },
  }
  local parent = CreateFrame("Frame", nil, UIParent)
  local boxes = {}
  for _, k in ipairs(kinds) do boxes[k.name] = M.NewBox(parent, { w = k.w, h = k.h, margin = 2, facing = k.facing, sway = k.sway }) end
  ck(boxes.row and boxes.row.clip._clips == true, "the box's frame clips its children")
  local n, worstFill, worstEdge, worstWhy = 0, 9, 9, ""
  -- the two ways the game may draw: without the display scale (the switch off, the default) or with it
  for _, world in ipairs({ { raw = true, switch = false }, { raw = false, switch = true } }) do
    _mf.drawRaw, M.DRAWN_WITH_DISPLAY_SCALE = world.raw, world.switch
    for _, measure in ipairs({ "raw", "with", "none" }) do
      _mf.measure = measure
      -- full window, compact (pages at 0.69), the smallest and the biggest window sizes
      for _, es in ipairs({ 1, 388 / 560, 0.6 * 388 / 560, 1.4 }) do
        _mf.es = es
        M.lab.clear()
        for _, k in ipairs(kinds) do
          local b = boxes[k.name]
          for _, id in ipairs(k.ids) do
            ck(b:SetDisplay(id, true), k.name .. ": display " .. id .. " set")
            settle(b)
            local where = string.format("%s display %d (drawn %s, measured %s, scale %.2f)", k.name, id,
              world.raw and "raw" or "with display scale", measure, es)
            if not b.placed then ck(false, where .. ": not placed (" .. tostring(b.info) .. ")")
            else
              n = n + 1
              local sc, a = b.scene, b.actor
              local W, H = sc.W, sc.H
              local lo, hiW, hiH = math.huge, 0, 0
              local floor = math.huge
              local yaws = M.lab.swayYaws(k.facing, k.sway, b.side)
              for _, yaw in ipairs(yaws) do
                local u1, u2, v1, v2 = _mfDrawn(sc, a, yaw)
                local edge = math.min(u1, W - u2, v1, H - v2)
                lo = math.min(lo, edge)
                hiW, hiH = math.max(hiW, u2 - u1), math.max(hiH, v2 - v1)
                floor = math.min(floor, v1)
              end
              if lo < worstEdge then worstEdge, worstWhy = lo, where end
              ck(lo >= 2 - 0.5, string.format("%s: %.2f px from the box's edge (margin 2)", where, lo))
              -- it fills the box one way (height or width), not a tiny creature
              local fill = math.max(hiW / (W - 4), hiH / (H - 4))
              worstFill = math.min(worstFill, fill)
              ck(fill >= 0.9, string.format("%s: fills only %.0f%% of the box (%s)", where, fill * 100, tostring(b.info)))
              -- feet on the floor (2 px up)
              ck(math.abs(floor - 2) <= 1, string.format("%s: lowest point %.1f px up, not on the floor", where, floor))
            end
          end
        end
      end
    end
  end
  M.DRAWN_WITH_DISPLAY_SCALE = false
  ck(n == 2 * 3 * 4 * (#prof + #compsWithRow), "every fit placed: " .. n)
  _out = string.format("%d fits (%d creatures, %d companions), closest to an edge %.2f px, least fill %.0f%%", n, #prof,
    #compsWithRow, worstEdge, worstFill * 100)
''', "every display in its box")
    return lua.eval("_out")


def _rows(seed, load_addon):
    """The real Hunting Grounds, Cloth Spots and Veins rows."""
    lua = _load(load_addon, seed)
    _run(lua, r'''
  T:ProfState().runEarned = 1e17
  cat("DRUID")
  T:CreateWindow()
  local win = T.window
  win:Show(); win:SelectTab(win.TAB_PROFESSIONS)
  win.profSel, win.profView, win.spotScroll = nil, "main", 0
  win:Refresh()
  local rows = win.profSpotRows
  ck(rows and #rows == 6, "six spot rows")
  local function run(sec) for _ = 1, math.floor(sec / 0.05) do _update(0.05) end end
  run(2)
  local ops = T.FAMILIES.skinning.ops
  for i, r in ipairs(rows) do
    local b = r.fit
    ck(b, "row " .. i .. ": a model box")
    if b then
      ck(b.id == ops[i][5] and b.placed, "row " .. i .. ": " .. ops[i][1] .. " fitted: " .. tostring(b.id) .. " " .. tostring(b.info))
      ck(b.clip._clips == true and b.w == 86 and b.h == 48 and b.scene.W == 86 and b.scene.H == 48,
        "row " .. i .. ": a clipping frame the size of the box less its 3 px border")
      ck(b.clip._parent == r.box and b.clip._pts[1] and b.clip._pts[1][1] == "CENTER", "row " .. i .. ": centred in its box")
      -- the material chip, count and glow over the model
      ck(r.cover._lvl > b.scene._lvl and b.scene._lvl > b.clip._lvl and b.clip._lvl > r.box._lvl,
        string.format("row %d: chip over the model: cover %s, scene %s, clip %s, box %s", i, tostring(r.cover._lvl),
          tostring(b.scene._lvl), tostring(b.clip._lvl), tostring(r.box._lvl)))
      ck(r.mat:IsShown() and r.mat.tex == T.Icon(ops[i][4]) and not r.icon:IsShown(), "row " .. i .. ": the material chip, no big picture")
      ck(not b.clip.scripts.OnUpdate, "row " .. i .. ": nothing runs every frame once it's fitted")
      local st = T:ProfState().ops.skinning[i]
      ck(b.actor.alpha == ((st.n or 0) == 0 and 0.5 or 1), "row " .. i .. ": half see-through until you own one: " .. tostring(b.actor.alpha))
    end
  end
  -- no bounding-box queries and no loading again after the fit, through refreshes and a hide and show
  local bb, sets = _mf.bb, _mf.sets
  for _ = 1, 20 do win:Refresh(); run(0.25) end
  rows[1].fit.clip:Hide(); rows[1].fit.clip:Show(); run(1)
  ck(_mf.bb == bb and _mf.sets == sets, string.format("no measuring or loading after the fit: %d queries, %d loads", _mf.bb - bb, _mf.sets - sets))
  -- a model that came back empty while hidden is set again when shown
  rows[2].fit.actor.id = nil
  rows[2].fit.clip:Hide(); rows[2].fit.clip:Show(); run(2)
  ck(rows[2].fit.actor.id == ops[2][5] and rows[2].fit.placed, "an emptied model is set again when shown")
  -- ... and one the game still calls loaded but whose model file is gone
  do
    local a3, sets3 = rows[3].fit.actor, _mf.sets
    local own = a3.GetModelFileID
    a3.GetModelFileID = function() return 0 end
    rows[3].fit.clip:Hide(); rows[3].fit.clip:Show()
    a3.GetModelFileID = own
    run(2)
    ck(_mf.sets > sets3 and rows[3].fit.placed and rows[3].fit.id == ops[3][5], "a model whose file is gone is set again when shown")
  end
  -- the developer's display-scale switch: shown boxes are fitted again at once (the size follows the
  -- display scale), a hidden one when it is next shown, and back
  do
    local r2, r4 = rows[2].fit, rows[4].fit
    local s2 = r2.actor.s
    r4.clip:Hide()
    T:ModelFitDisplayScale(true)
    run(2)
    local ds = T.MODEL_BOUNDS[ops[2][5]][5]
    ck(r2.placed and math.abs(r2.actor.s * ds / s2 - 1) < 0.03, string.format("the switch refits a shown box: %.3f -> %.3f (display scale %.2f)", s2, r2.actor.s, ds))
    ck(not r4.placed and not r4.clip.scripts.OnUpdate, "a hidden box waits until it is shown")
    r4.clip:Show(); run(2)
    ck(r4.placed and r4.id == ops[4][5] and r4.info and r4.info:find("projected", 1, true), "and is fitted when shown: " .. tostring(r4.info))
    T:ModelFitDisplayScale(false)
    run(2)
    ck(r2.placed and math.abs(r2.actor.s / s2 - 1) < 0.01, "and back: " .. r2.actor.s)
  end
  -- the second page: spots 7-9 (bats, hounds, silithid)
  win.spotScroll = 6; win:Refresh(); run(2)
  for k = 1, 3 do
    ck(rows[k].fit.id == ops[6 + k][5] and rows[k].fit.placed, "page 2 row " .. k .. ": " .. ops[6 + k][1])
  end
  ck(not rows[4]:IsShown(), "rows past the last spot are hidden")
  -- Tailoring: the Moonwell has no creature, its material shows
  cat("MAGE"); win:Refresh(); win.spotScroll = 6; win:Refresh(); run(2)
  local cl = T.FAMILIES.cloth.ops
  ck(not cl[7][5] and rows[1].icon:IsShown() and rows[1].icon.tex == T.Icon(cl[7][4]) and not rows[1].fit:IsShown()
    and not rows[1].mat:IsShown(), "the Moonwell shows its Mooncloth")
  ck(rows[2].fit.id == cl[8][5] and rows[2].fit.placed and not rows[2].icon:IsShown(), "the Ironweb Spiders in their box")
  -- Mining: every vein is its ore, no model
  cat("WARRIOR"); win.spotScroll = 0; win:Refresh(); run(1)
  for i, r in ipairs(rows) do
    ck(r.icon:IsShown() and r.icon.tex == T.Icon(T.FAMILIES.mining.ops[i][4]) and not r.fit:IsShown(), "vein " .. i .. ": the ore")
  end
  -- a display with no model: the material at once ...
  M.lab.clear()
  _mf.noModel[ops[1][5]] = true
  cat("DRUID"); win.spotScroll = 0; win:Refresh(); run(1)
  ck(rows[1].icon:IsShown() and rows[1].icon.tex == T.Icon(ops[1][4]) and not rows[1].mat:IsShown() and not rows[1].fit:IsShown(),
    "no model for the plainstrider: its Light Leather shows")
  -- ... or found out while loading (no model file, set again, still none)
  _mf.noFile[ops[2][5]] = true
  cat("MAGE"); win:Refresh(); cat("DRUID"); win:Refresh()
  run(0.3)
  ck(not rows[2].icon:IsShown(), "still loading: no picture swap yet")
  run(4)
  ck(rows[2].icon:IsShown() and rows[2].icon.tex == T.Icon(ops[2][4]) and not rows[2].mat:IsShown() and not rows[2].fit:IsShown(),
    "a raptor with no model file: its Medium Leather shows")
  ck(rows[3].fit.placed and rows[3].fit.id == ops[3][5], "the rows beside it keep their creatures")
  _mf.noModel, _mf.noFile = {}, {}
''', "the Professions rows")


def _slow(seed, load_addon):
    """A model that takes 8 s to load."""
    lua = _load(load_addon, seed)
    _run(lua, r'''
  M.lab.clear()
  _mf.loadAfter, _mf.measure, _mf.drawRaw, _mf.bbScaled = 8, "raw", true, true
  local parent = CreateFrame("Frame", nil, UIParent)
  local b = M.NewBox(parent, { w = 86, h = 48, margin = 2, facing = -0.6 })
  local id = 5239   -- the devilsaur
  b:SetDisplay(id)
  local function run(sec) for _ = 1, math.floor(sec / 0.05 + 0.5) do _update(0.05) end end
  run(5.5)
  ck(not b.placed and b.actor.alpha == 0, "hidden while it loads")
  run(1)
  ck(b.placed and b.info and b.info:find("before it loaded", 1, true) and b.actor.alpha == 1 and b.clip:IsShown(),
    "fitted from its size row after 6 s and shown (it appears when it arrives): " .. tostring(b.info))
  ck(b.info and b.info:find("projected camera", 1, true), "the camera was measured while it loaded (the estimate can halve it in a wide box): " .. tostring(b.info))
  local s1 = b.actor.s
  local bb = _mf.bb
  run(1)
  ck(_mf.bb == bb, "no bounding-box queries while it waits")
  run(1.5)
  ck(b.placed and b.info:find("measured", 1, true) and not b.watch and not b.clip.scripts.OnUpdate,
    "fitted again once when it arrives: " .. tostring(b.info))
  ck(not b.info:find("off", 1, true) and b.info:find("projected camera", 1, true), "measured at scale 1 with the measured camera when it arrives: " .. b.info)
  ck(math.abs(b.actor.s - s1) / s1 < 0.02, "the size row's fit was the same size: " .. s1 .. " " .. b.actor.s)
  local u1, u2, v1, v2 = _mfDrawn(b.scene, b.actor, b.actor.yaw)
  ck(u1 >= 1.5 and v1 >= 1.5 and u2 <= 86 - 1.5 and v2 <= 48 - 1.5, string.format("inside: %.1f..%.1f x %.1f..%.1f", u1, u2, v1, v2))
  bb = _mf.bb
  run(3)
  ck(_mf.bb == bb, "and none after")
  _mf.loadAfter, _mf.bbScaled = 0, nil
  -- a client with no IsLoaded: measured after the model-file check
  M.lab.clear()
  b.actor.IsLoaded = false   -- (not a function: the client can't say)
  b:SetDisplay(9953, true)
  run(1.5)
  ck(b.placed and b.id == 9953, "fitted without IsLoaded: " .. tostring(b.info))
  -- ... and a display with no model file there: not fitted as an empty box while it looks again, then gone
  local told
  b.onMissing = function(_, id) told = id end
  _mf.noFile[960] = true
  b:SetDisplay(960, true)
  run(1.5)
  ck(not b.placed and b.actor.alpha == 0, "no IsLoaded, no model file: not fitted while it looks again: " .. tostring(b.info))
  run(2)
  ck(told == 960 and not b.id and not b.clip:IsShown(), "no IsLoaded, no model file: the caller is told: " .. tostring(told))
  _mf.noFile = {}
''', "a slow model")


def _faire(seed, load_addon):
    """The Faire's big card: a companion prize fitted for its sway."""
    lua = _load(load_addon, seed)
    _run(lua, r'''
  M.lab.clear()
  _mf.measure, _mf.drawRaw = "raw", true
  T:SetClass("MAGE")
  T.db.ui.testMode = true
  for _, pid in ipairs({ "faire_prowler", "faire_saber" }) do
    local p = T.FAIRE.PRIZE_BY_ID[pid]
    local comp = p and T.COMPANION_BY_KEY[p.companion]
    ck(comp and comp.display, pid .. ": a companion")
    local f = T:PlayFaireReveal({ { k = "prize", id = pid, r = 4 } })
    ck(f and f.modelBox, "the big card has a model box")
    if f and f.modelBox and comp then
      f:SkipToEnd()
      for _ = 1, 40 do _update(0.05) end
      local b, h = f.modelBox, f.hero
      ck(b.id == comp.display and b.placed and b:IsShown() and not h.icon:IsShown(), pid .. ": the companion on the big card: " .. tostring(b.info))
      ck(b.w == 72 and b.h == 72 and b.clip._clips == true, pid .. ": in the 72x72 emblem window: " .. tostring(b.w) .. "x" .. tostring(b.h))
      ck(not f.model:IsShown(), pid .. ": the old model frame stays hidden")
      -- its sway: one SetYaw a frame, no measuring, always inside
      local bb, y0 = _mf.bb, _mf.yaw
      local worst = 9
      for i = 1, 120 do
        f.scripts.OnUpdate(f, 0.05)
        local u1, u2, v1, v2 = _mfDrawn(b.scene, b.actor, b.actor.yaw)
        worst = math.min(worst, u1, 72 - u2, v1, 72 - v2)
      end
      ck(_mf.bb == bb, pid .. ": no bounding-box queries while it turns")
      ck(_mf.yaw - y0 <= 120, pid .. ": at most one SetYaw a frame: " .. (_mf.yaw - y0))
      ck(_mf.yaw - y0 >= 60, pid .. ": it turns: " .. (_mf.yaw - y0))
      ck(worst >= 1.5, string.format("%s: inside its window as it turns (%.2f px from the edge)", pid, worst))
      f:Hide(); f.scripts.OnHide(f)   -- (the mock's Hide doesn't run OnHide)
      ck(not b:IsShown(), pid .. ": hidden with the reveal")
    end
  end
''', "the Faire's big card")


def _noScene(seed, load_addon):
    """A client with no 3D scene: the pictures as before, no errors."""
    lua = _load(load_addon, seed, scene=False)
    _run(lua, r'''
  T:ProfState().runEarned = 1e17
  cat("DRUID")
  T:CreateWindow()
  local win = T.window
  win:Show(); win:SelectTab(win.TAB_PROFESSIONS)
  win.profSel, win.profView, win.spotScroll = nil, "main", 0
  win:Refresh()
  for _ = 1, 40 do _update(0.05) end
  for i, r in ipairs(win.profSpotRows) do
    ck(not r.fit and r.icon:IsShown() and r.icon.tex == T.Icon(T.FAMILIES.skinning.ops[i][4]), "row " .. i .. ": the material without a 3D scene")
  end
''', "no 3D scene")


def check(seed, load_addon):
    fits = _fits(seed, load_addon)
    _rows(seed, load_addon)
    _slow(seed, load_addon)
    _faire(seed, load_addon)
    _noScene(seed, load_addon)
    print("model fit section (%s; the Hunting Grounds, Cloth Spots and Veins rows: clipped, chip on top, material "
          "fallbacks, no 3D scene, no measuring after the fit; a slow model; the Faire's big card as it turns): "
          "all checks passed" % fits)


if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import test_harness
    check(int(sys.argv[1]) if len(sys.argv) > 1 else 1, test_harness.load_addon)
