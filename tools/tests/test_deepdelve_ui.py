# Deepdelve's scene (1.8.0), milestone M2, smoke tests in the frame mock (design 8.4, test_deepdelve_ui):
# - the Deepdelve button on the Professions header (every profession) and the Mining Veins card open
#   the takeover on its Hub, with no errors in the full, narrow and compact windows; /tcf delve opens it
# - the cell pool is exactly 16 x 12 x 4 textures on one grid frame and is never made again: not when
#   the camera scrolls 200 rows, not for a new dive. Scrolling by part of a row moves the grid frame
#   only (one SetPoint a frame, none on the cells), and a new top row re-skins at most 192 slots;
#   standing still re-skins nothing (fog is worked out only on a change)
# - the full layout's playfield, status strip and side panel fit the 870 x 456 area; the Hub's frames,
#   measured from their recorded sizes, scales and anchors, fit its page under the tab row; the compact
#   view fits the compact window's page area
# - compact, measured: the Hub at the playfield's scale in one column that fills the view (Dive in sight,
#   the rest a mouse wheel away), the "Head up?" box and the Dive Report card at the playfield's scale
#   with their dim over the whole dive root
# - the pickaxe winds up from where it is on every swing; a hurt flashes red twice; the Hub's cat
#   follows any change of look; the 10 Hz refresh makes no colour calls and works the haul out only
#   when it changed; no event list is made on a frame without events; the report shows the upgrades
#   on a clean dive
# - a click through the cursor helper digs the right cell, with the camera anywhere
# - Back to Professions during a dive asks first; Pause and leave pauses it, opening again resumes it;
#   another tab pauses it too; Head Up from the question banks it once
# - the Hub refreshes (Glimmer, the start list with bought lift stops), the Dive Report shows the haul
#   and counts the Glimmer up, Dive again starts a new mine
# - held digging sends at most 9 click sounds a second
# - fog and light: lit cells are clear, remembered cells dim, unseen cells dark; ore is hidden out of
#   the light; the flying ore pool never grows
# - art: UD.ATLAS matches tools/make_deepdelve_art.py, every texture the scene uses exists as a
#   power-of-two TGA; the test boosts run; player-facing text is plain (no "!" or em dashes)
import os, re, struct, sys, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
UI_FILES = ("UI_Deepdelve.lua", "UI_DeepdelvePanel.lua", "UI_DeepdelveHub.lua", "UI_DeepdelveWorld.lua")


def check(seed, load_addon):
    _scene(seed, load_addon)
    _art(load_addon)
    _text()
    print("deepdelve ui section (takeover in full, narrow and compact, ways in, cell pool and scrolling cost, fit, "
          "cursor digging, pause and resume, Hub, Dive Report, sound throttle, fog, art, boosts, plain text): all checks passed")


PRELUDE = r'''
  local T = TapCatForever
  local DD, N = T.DD, T.DD.N
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local function near(a, b, eps) return math.abs((a or 0) - (b or 0)) <= (eps or 1e-6) end
'''


def _run(lua, body, what):
    r = lua.execute(PRELUDE + body + "\n  return table.concat(fails, '; ')")
    if r:
        raise AssertionError("deepdelve ui %s: %s" % (what, r))


def _scene(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  -- geometry: every frame made from here on records its size, scale and points, so the fit and
  -- compact checks measure the frames that were built (the mock itself keeps none of it)
  local geo = {}
  local function record(f, parent)
    local g = { parent = parent, pts = {}, s = 1 }
    geo[f] = g
    f.SetSize = function(self, w, h) g.w, g.h = w, h end
    f.SetWidth = function(self, w) g.w = w end
    f.SetHeight = function(self, h) g.h = h end
    f.SetScale = function(self, sc) g.s = sc end
    f.GetScale = function(self) return g.s end
    f.ClearAllPoints = function(self) g.pts = {}; g.all = nil end
    f.SetAllPoints = function(self, rel) g.pts = {}; g.all = rel or g.parent end
    f.SetPoint = function(self, pt, rel, rp, x, y)
      if rel == nil or type(rel) == "number" then rel, rp, x, y = g.parent, pt, rel, rp
      elseif type(rp) == "number" then rp, x, y = pt, rp, x end
      g.all = nil
      g.pts[pt] = { rel = rel, rp = rp or pt, x = x or 0, y = y or 0 }
    end
  end
  local POS = { TOPLEFT = { 0, 0 }, TOP = { 0.5, 0 }, TOPRIGHT = { 1, 0 }, LEFT = { 0, 0.5 }, CENTER = { 0.5, 0.5 },
                RIGHT = { 1, 0.5 }, BOTTOMLEFT = { 0, 1 }, BOTTOM = { 0.5, 1 }, BOTTOMRIGHT = { 1, 1 } }
  local root, rootRect
  local function scaleOf(f)   -- relative to the view (the takeover); the screen adds the window's k
    if f == root then return 1 end
    local g = geo[f]
    if not g then return nil end
    local ps = scaleOf(g.parent)
    return ps and ps * (g.s or 1)
  end
  local rectOf
  local function at(f, pt)
    local r = rectOf(f)
    if not r then return nil end
    local q = POS[pt]
    return r[1] + (r[3] - r[1]) * q[1], r[2] + (r[4] - r[2]) * q[2]
  end
  -- { left, top, right, bottom } in view units, y down
  rectOf = function(f)
    if f == root then return rootRect end
    local g = geo[f]
    if not g then return nil end
    local sc = scaleOf(f)
    if not sc then return nil end
    if g.all then return rectOf(g.all) end
    local tl, br = g.pts.TOPLEFT, g.pts.BOTTOMRIGHT
    if tl and br then
      local x1, y1 = at(tl.rel, tl.rp)
      local x2, y2 = at(br.rel, br.rp)
      if not (x1 and x2) then return nil end
      return { x1 + tl.x * sc, y1 - tl.y * sc, x2 + br.x * sc, y2 - br.y * sc }
    end
    local pt, a = next(g.pts)
    local w, h = (g.w or 0) * sc, (g.h or 0) * sc
    if not pt then   -- no points: a scroll child, at its scroll frame's top left
      local pr = rectOf(g.parent)
      return pr and { pr[1], pr[2], pr[1] + w, pr[2] + h }
    end
    local ax, ay = at(a.rel, a.rp)
    if not ax then return nil end
    ax, ay = ax + a.x * sc, ay - a.y * sc
    local q = POS[pt]
    local l, t = ax - w * q[1], ay - h * q[2]
    return { l, t, l + w, t + h }
  end
  local function inside(a, b, eps)
    eps = eps or 0.5
    return a and b and a[1] >= b[1] - eps and a[2] >= b[2] - eps and a[3] <= b[3] + eps and a[4] <= b[4] + eps
  end
  local function under(f, anc)
    local g = geo[f]
    while g do
      if g.parent == anc then return true end
      g = geo[g.parent]
    end
    return false
  end
  local function rs(r) return r and string.format("%.0f,%.0f,%.0f,%.0f", r[1], r[2], r[3], r[4]) or "nil" end
  -- every frame on a page, measured, lies inside the page (the cat's own drawing aside)
  local function pageFits(page, skip, what)
    local pr = rectOf(page)
    local n, bad, lost = 0, {}, 0
    for f in pairs(geo) do
      if under(f, page) and not (skip and (f == skip or under(f, skip))) then
        local r = rectOf(f)
        if r then
          n = n + 1
          if not inside(r, pr) then bad[#bad + 1] = rs(r) end
        else lost = lost + 1 end
      end
    end
    ck(pr and n >= 15 and lost == 0 and #bad == 0, what .. ": " .. n .. " frames measured (" .. lost .. " not) in " .. rs(pr) .. ", outside: " .. table.concat(bad, " "))
    return n
  end

  -- count the textures every frame makes (the cell pool must be made once)
  local made, total = {}, 0
  local realCF = CreateFrame
  CreateFrame = function(kind, name, parent, ...)
    local f = realCF(kind, name, parent, ...)
    record(f, parent)
    local ct = f.CreateTexture
    f.CreateTexture = function(self, ...) made[self] = (made[self] or 0) + 1; total = total + 1; return ct(self, ...) end
    return f
  end
  local sounds = {}
  local realPS = T.PlaySound
  T.PlaySound = function(self, kind, ...) sounds[#sounds + 1] = { kind, _clock } ; return realPS(self, kind, ...) end
  T.db.class = "WARRIOR"

  T:CreateWindow()
  local win = T.window
  win:Show()
  win:SelectTab(win.TAB_PROFESSIONS)
  local page = win.parts.pages[win.TAB_PROFESSIONS]
  local btn = page.deepdelveBtn
  ck(btn and btn.scripts.OnClick, "a Deepdelve button on the Professions header")
  ck(T.UI.DD.v == nil, "the scene is built on first open")
  btn.scripts.OnClick(btn)
  local U = T.UI.DD
  local v = U.v
  ck(v and v:IsShown() and v:IsOpen() and win:Takeover() == v, "the button opens the takeover")
  ck(v.mode == "hub" and v.hub:IsShown() and not v.diveRoot:IsShown(), "the Hub shows first")
  ck(win:LayoutMode() == "full", "full width")
  ck(T.deepdelveView == v, "registered as TCF.deepdelveView")
  ck(v.signPlate and v.sign.icon and not v.sign.icon:IsShown(), "the Deepdelve plate's lantern stands in for the icon")
  -- the Veins card: only for a Mining cat
  local spotView
  for _, f in ipairs(_frames) do if f.deepdelveCard then spotView = f end end
  ck(spotView and spotView.deepdelveCard.scripts.OnClick, "a card in the Veins")
  if spotView then
    local card = spotView.deepdelveCard
    card.scripts.OnUpdate(card, 1)
    ck(card.mining == true, "a Warrior's (Mining) Veins show the card")
    T.db.class = "HUNTER"
    card.scripts.OnUpdate(card, 1)
    ck(card.mining == false, "a Hunter's Hunting Grounds don't")
    T.db.class = "WARRIOR"
    card.scripts.OnUpdate(card, 1)
  end

  -- the cell pool: 16 x 12 x 4 textures on the grid frame
  ck(#v.slots == 192, "192 cell slots: " .. #v.slots)
  ck(made[v.grid] == 768, "768 cell textures on the grid: " .. tostring(made[v.grid]))
  local seenTex = {}
  local distinct = 0
  for _, s in ipairs(v.slots) do
    for _, k in ipairs({ "base", "crack", "glint", "fog" }) do
      if s[k] and not seenTex[s[k]] then seenTex[s[k]] = true; distinct = distinct + 1 end
    end
  end
  ck(distinct == 768, "4 layers a slot: " .. distinct)

  -- the fit (design 1.2): playfield and strip 640 x 456, panel 214 x 440 at 656, all in 870 x 456
  ck(U.FIELD.w + 16 + U.PANEL.w == 870 and U.PANEL.x + U.PANEL.w <= 870, "widths fit 870")
  ck(U.FIELD.h + U.STATUS.h == 456 and U.PANEL.h <= 456 and U.STATUS.y == U.FIELD.h, "heights fit 456")
  -- the Hub, measured: every frame on the Dive tab inside its 870 x 456 page, the page inside the
  -- area, the picture and "How a dive works" left of the side panel, the tab row in the top strip
  root = v
  rootRect = { 0, 0, 888, 494 }
  local hp = v.hubPages.dive
  local hubCat = hp.cat.frame
  local area = rectOf(v.area)
  ck(area and near(area[1], 9) and near(area[2], 32) and near(area[3], 879) and near(area[4], 488), "the area: " .. rs(area))
  local pr = rectOf(hp)
  ck(pr and near(pr[3] - pr[1], 870) and near(pr[4] - pr[2], 456) and inside(pr, area), "the Dive tab fills the area: " .. rs(pr))
  pageFits(hp, hubCat, "full Hub")
  local picR, howR, sideR = rectOf(hp.pic), rectOf(hp.how), rectOf(hp.side)
  ck(picR[3] <= sideR[1] and howR[3] <= sideR[1] and howR[2] >= picR[4] and howR[4] <= pr[4] + 0.5, "the picture, how and the side panel apart: "
    .. rs(picR) .. " " .. rs(howR) .. " " .. rs(sideR))
  ck(inside(rectOf(hp.go), sideR) and inside(rectOf(hp.starts[#hp.starts]), sideR), "Dive and the last lift stop in the side panel")
  ck(near(scaleOf(hp), 1) and near(scaleOf(v.hubTabBtns.dive), 1), "the full Hub at 1:1")
  -- "How a dive works" gives the oil the cat really starts with, again after an Oil upgrade
  do
    local ust = T:DeepdelveState()
    local oilWas = ust.up.oil
    local function says(n) return hp.oilLine and (hp.oilLine:GetText() or ""):find("starts with " .. n .. " seconds", 1, true) ~= nil end
    ck(says(math.floor(T:DeepdelveStartOil())) and math.floor(T:DeepdelveStartOil()) == N.OIL + N.OIL_STEP * oilWas, "the lantern line: " .. tostring(hp.oilLine and hp.oilLine:GetText()))
    ust.up.oil = oilWas + 3
    U.RefreshHub()
    ck(says(N.OIL + N.OIL_STEP * (oilWas + 3)), "the lantern line after Oil upgrades: " .. tostring(hp.oilLine:GetText()))
    ust.up.oil = oilWas
    U.RefreshHub()
  end
  for _, b in pairs(v.hubTabBtns) do ck(inside(rectOf(b), rectOf(v.top)), "a tab button in the top strip: " .. rs(rectOf(b))) end

  -- a dive from the Hub's Dive button
  local glimBefore = T:DeepdelveState().glim
  U.HubDive()
  local d = v.d
  ck(d and d == T.ddDive and v.mode == "dive" and v.diveRoot:IsShown() and not v.hub:IsShown(), "Dive starts a dive")
  local function frame(e) _clock = _clock + e; v.scripts.OnUpdate(v, e) end
  for _ = 1, 30 do frame(0.05) end
  ck(d.intro <= 0, "the lantern-lit second passed")
  ck(v.camY == U.CAM_MIN and v.baseRow == U.CAM_MIN, "at the surface the camera shows the sky: " .. tostring(v.camY))

  -- clicking through the cursor helper digs the cell under the cursor
  v.field.GetLeft = function() return 100 end
  v.field.GetTop = function() return 600 end
  v.field.GetWidth = function() return 640 end
  v.field.GetHeight = function() return 440 end
  v.field.GetEffectiveScale = function() return 1 end
  local function cursorAt(r, c)
    GetCursorPosition = function() return 100 + c * 40 + 20, 600 - ((r - v.camY) * 40 + 20) end
  end
  local held = true
  IsMouseButtonDown = function() return held end
  cursorAt(d.cat.r + 1, d.cat.c)
  ck(U.Press() and d.dig and d.dig.r == d.cat.r + 1 and d.dig.c == d.cat.c, "a press digs the block under the cursor")
  -- 1 s of held digging: the cat digs down; at most 9 click sounds
  d.lo.swing = 0.05
  local from = #sounds
  for _ = 1, 20 do frame(0.05) end
  local clicks = 0
  for i = from + 1, #sounds do if sounds[i][1] == "click" then clicks = clicks + 1 end end
  ck(d.blocks >= 3, "held digging went on: " .. d.blocks .. " blocks")
  ck(clicks >= 3 and clicks <= 9, "click sounds throttled: " .. clicks)
  -- a release missed outside the playfield: the next tick stops the swing
  held = false
  frame(0.05)
  ck(not d.holding, "IsMouseButtonDown stops a missed release")
  U.Lift()
  d.lo.swing = N.SWING
  -- held digging at the real swing: every new swing winds up from where the pick is (the end of the
  -- last strike), never from a snap back to rest
  held = true
  cursorAt(d.cat.r + 1, d.cat.c)
  U.Press()
  local swings, jumps, prevA, prevP = 0, {}, v.pickA, nil
  for _ = 1, 90 do
    frame(1 / 30)
    if v.pickP and prevP and v.pickP < prevP - 0.5 then
      swings = swings + 1
      if not near(v.pickFrom, prevA, 1e-6) then jumps[#jumps + 1] = string.format("%.0f->%.0f", prevA, v.pickFrom or -999) end
    end
    prevA, prevP = v.pickA, v.pickP
  end
  ck(swings >= 2 and #jumps == 0, "the pick winds up from where it is: " .. swings .. " swings, jumps " .. table.concat(jumps, " "))
  held = false
  U.Lift()
  for _ = 1, 20 do frame(0.05) end
  -- hurt: two red flashes of 0.15 s
  local flashes, lit, litT = 0, false, 0
  local realHA = v.hurtGlow.SetAlpha
  v.hurtGlow.SetAlpha = function(self, a) local on = a > 0.5; if on and not lit then flashes = flashes + 1 end; lit = on; return realHA(self, a) end
  U.ON.hurt(v, d, { kind = "hurt" })
  for _ = 1, 40 do frame(1 / 60); if lit then litT = litT + 1 / 60 end end
  v.hurtGlow.SetAlpha = realHA
  ck(flashes == 2 and litT > 0.25 and litT < 0.35, "two red flashes: " .. flashes .. ", lit " .. litT .. " s")
  ck(U.HurtFlash(0.05) and not U.HurtFlash(0.2) and U.HurtFlash(0.35) and not U.HurtFlash(0.5), "the flash windows")
  for _ = 1, 20 do frame(0.05) end

  -- the path preview follows the cat: hover a block 4 cells away, click once and keep the mouse still.
  -- The dots go while the cat walks, and never come back from its old cell
  do
    local pr0 = 60
    if d.mobs then for k = #d.mobs, 1, -1 do d.mobs[k] = nil end end
    for c2 = 2, 11 do
      d:SetCell(pr0 - 1, c2, DD.B.stone); d:SetCell(pr0 + 1, c2, DD.B.stone)
      d:SetCell(pr0, c2, (c2 >= 5 and c2 <= 9) and 0 or DD.B.stone)
      if d.liq then d.liq[pr0 * 16 + c2] = nil end
    end
    d:SetCell(pr0, 4, DD.B.dirt)
    d:Teleport(pr0, 8)
    d.invuln = 99
    for _ = 1, 40 do frame(0.05) end
    cursorAt(pr0, 4)
    frame(1 / 60)
    local p0 = v.path
    ck(p0 and #p0 >= 3 and p0[1].r == pr0 and p0[1].c == 7 and p0[#p0].c == 5, "the preview walks from the cat to the block: " .. tostring(p0 and #p0))
    held = true
    U.Press()
    held = false
    U.Lift()
    local stale, moving, frames = 0, 0, 0
    while frames < 400 and (d.act or d.cat.c ~= 5) do
      frame(1 / 60); frames = frames + 1
      if d.act then moving = moving + 1; if v.path then stale = stale + 1 end end
      if v.path and v.path[1] and math.abs(v.path[1].r - d.cat.r) + math.abs(v.path[1].c - d.cat.c) ~= 1 then stale = stale + 1 end
    end
    frame(1 / 60)
    ck(d.cat.c == 5 and moving > 0 and stale == 0, "no dots while the cat walks, none from its old cell: " .. stale .. " stale frames, at col " .. d.cat.c)
    ck(v.path == nil, "the cat next to the block: no path left on screen")
    U.HoverOff()
  end

  -- the camera follows the cat: scrolling 200 rows makes nothing new
  local before, gridBefore = total, made[v.grid]
  local beforeP = v.P.made
  local reskins = v.reskins
  d:Teleport(200, 8)
  for _ = 1, 40 do frame(0.05) end
  ck(v.baseRow == 196 and near(v.camY, 196, 0.01), "the camera keeps the cat on view row 4: " .. tostring(v.camY))
  ck(made[v.grid] == gridBefore, "no new cell textures after 200 rows")
  ck(total - before == v.P.made - beforeP, "nothing new but warming particles: " .. (total - before))
  ck(v.reskins > reskins, "the slots were re-skinned for the new rows")
  -- standing still: nothing re-skinned, no SetPoint on the cells or the grid
  local sp = {}
  local function spy(obj)
    local real = obj.SetPoint
    obj.SetPoint = function(self, ...) sp[self] = (sp[self] or 0) + 1; return real(self, ...) end
  end
  spy(v.grid)
  for _, s in ipairs(v.slots) do spy(s.base); spy(s.crack); spy(s.glint); spy(s.fog) end
  local function cellCalls()
    local n = 0
    for _, s in ipairs(v.slots) do for _, k in ipairs({ "base", "crack", "glint", "fog" }) do n = n + (sp[s[k]] or 0) end end
    return n
  end
  reskins = v.reskins
  for _ = 1, 10 do frame(1 / 60) end
  ck(v.reskins == reskins and (sp[v.grid] or 0) == 0 and cellCalls() == 0, "standing still costs nothing: " ..
    (v.reskins - reskins) .. " re-skins, " .. tostring(sp[v.grid]) .. " grid moves")
  -- a fall in progress: the camera moves by part of a row, one SetPoint a frame on the grid only
  d:SetCell(201, 8, 0); d:SetCell(202, 8, 0)
  d.act = { kind = "fall", fr = 200, fc = 8, r = 201, c = 8, t = 0, dur = 0.5 }
  local fr0 = v.frac
  sp = {}
  frame(1 / 60)
  ck(v.frac ~= fr0 and v.baseRow == 196, "a part of a row")
  ck(sp[v.grid] == 1 and cellCalls() == 0, "one SetPoint for the cells: " .. tostring(sp[v.grid]) .. " grid, " .. cellCalls() .. " cells")
  d.act = nil
  -- a whole-row step re-skins at most 192 slots, and only the textures that changed
  local tc = 0
  for _, s in ipairs(v.slots) do
    local real = s.base.SetTexCoord
    s.base.SetTexCoord = function(self, ...) tc = tc + 1; return real(self, ...) end
  end
  d:SetCell(201, 8, DD.B.granite); d:SetCell(202, 8, DD.B.granite)
  d:Teleport(201, 8)
  for _ = 1, 40 do frame(0.05) end
  ck(d.cat.r == 201 and v.baseRow == 197 and v.lastReskin <= 192 and tc <= 192, "one row down: " .. tostring(v.baseRow) .. ", " .. tostring(v.lastReskin) .. " slots, " .. tc .. " tiles")
  ck(tc < 192, "rows already on screen keep their tiles: " .. tc)
  -- fog: lit cells clear, the cat's remembered path dim, unseen rock dark; ore hidden out of the light
  local lr = d:LightRadius()
  ck(U.FogAt(d, d.cat.r, d.cat.c, lr) == 0, "the cat's cell is lit")
  ck(U.FogAt(d, 200, 8, lr) <= 0.65, "a cell seen this dive stays remembered")
  ck(U.FogAt(d, d.cat.r + 6, 15, lr) == 1, "far rock is dark")
  local oreId = DD.B.o_iron
  d:SetCell(d.cat.r + 5, 2, oreId)
  local key, file = U.BaseLook(d, d.cat.r + 5, 2, oreId, "dim")
  local keyLit = U.BaseLook(d, d.cat.r + 5, 2, oreId, "lit")
  ck(key ~= keyLit, "ore shows only in the light")

  -- the panel and HUD read the dive
  U.RefreshPanel()
  local p = v.panel
  ck(p.depth.cache == "201 yd" and p.biome.cache == DD.BiomeAt(201).name, "depth and biome: " .. tostring(p.depth.cache))
  ck(p.pouchN.cache == string.format("%d / %d", #d.pouch, d.lo.pouch), "the pouch count")
  -- the 10 Hz refresh: the bars keep their colour without a SetColorTexture, the haul estimate and
  -- the pouch grid are worked out again only when the pouch changes, and no table is made
  local colourCalls = 0
  for _, b in ipairs({ p.oil, p.pouchBar, v.hudBar.oil }) do
    local fill = b.fill
    local real = fill.SetColorTexture
    fill.SetColorTexture = function(self, ...) colourCalls = colourCalls + 1; return real(self, ...) end
  end
  local estCalls, kindBuilds, info = U.EST.calls, U.KINDS.builds, v.info
  for _ = 1, 10 do U.RefreshPanel() end
  ck(colourCalls == 0, "no colour calls while nothing changes: " .. colourCalls)
  ck(U.EST.calls == estCalls and U.KINDS.builds == kindBuilds and v.info == info, "the estimate and pouch grid are kept: "
    .. tostring(U.EST.calls - estCalls) .. " estimates, " .. tostring(U.KINDS.builds - kindBuilds) .. " pouch grids")
  local estBefore = v.info.glim
  d.pouch[#d.pouch + 1] = DD.B.o_iron
  U.RefreshPanel()
  ck(U.EST.calls == estCalls + 1 and U.KINDS.builds == kindBuilds + 1 and v.info.glim > estBefore, "a new ore: worked out once: " .. v.info.glim)
  ck(v.info.glim == d:Result().glim, "the estimate is the dive's own count")
  d.pouch[#d.pouch] = DD.B.o_copper
  U.RefreshPanel()
  ck(U.EST.calls == estCalls + 2 and v.info.glim == d:Result().glim, "a swap (same count, other ore) counts again")
  d.pouch[#d.pouch] = nil
  U.RefreshPanel()
  -- no event list is made on a frame without events
  local pops, emptyPops = 0, 0
  local realPop = d.PopEvents
  d.PopEvents = function(self) pops = pops + 1; if #self.events == 0 then emptyPops = emptyPops + 1 end; return realPop(self) end
  for _ = 1, 10 do frame(1 / 60) end
  d.events[#d.events + 1] = { kind = "worm", r = d.cat.r, c = d.cat.c }
  frame(1 / 60)
  d.PopEvents = nil
  ck(emptyPops == 0 and pops >= 1, "PopEvents only when there are events: " .. pops .. " calls, " .. emptyPops .. " empty")

  -- Back to Professions asks first; Pause and leave pauses, opening again resumes
  ck(not v:Close() and v:IsOpen() and v.confirm:IsShown() and v.blocked and d.paused, "Back asks while a dive runs")
  frame(0.5)
  local oil = d.oil
  frame(0.5)
  ck(d.oil == oil, "nothing burns while it asks")
  U.ConfirmChoice("pause")
  ck(not v:IsOpen() and d.paused and not d.done, "Pause and leave: closed, the dive paused")
  ck(page:IsShown(), "the Professions page is back")
  U.Open()
  ck(v:IsOpen() and v.mode == "dive" and not d.paused and v.d == d, "opening again resumes the dive")
  -- another tab pauses (the view hides), coming back resumes
  win:SelectTab(win.TAB_GEAR)
  if v.scripts.OnHide then v.scripts.OnHide(v) end   -- (the mock's Hide fires no OnHide)
  ck(d.paused, "another tab pauses the dive")
  win:SelectTab(win.TAB_PROFESSIONS)
  ck(v:IsShown() and not d.paused, "back on the tab: resumed")
  -- the header button glows while a dive waits
  btn.scripts.OnUpdate(btn, 1)
  ck(btn.run == true, "the header button knows a dive waits")

  -- Head Up from the panel: the rope, then the report counts the Glimmer up
  local st = T:DeepdelveState()
  local divesBefore = st.stats.dives
  ck(U.HeadUp(), "Head Up")
  ck(not U.HeadUp(), "only once")
  for _ = 1, 40 do frame(0.05) end
  local rep = v.report
  ck(rep:IsShown() and T.ddReport and T.ddReport.result == d.result, "the Dive Report shows after the rope")
  for _ = 1, 40 do frame(0.05) end
  ck(rep.count == rep.goal and rep.total.cache == T.Commas(T.ddReport.glim), "the Glimmer counted up: " .. tostring(rep.total.cache))
  ck(st.stats.dives == divesBefore + 1 and st.glim == glimBefore + T.ddReport.glim, "banked once")
  ck(rep.depth.cache:find(tostring(d.deep), 1, true), "the depth on the report")
  ck(near(scaleOf(rep.card), 1) and inside(rectOf(rep.card), rectOf(v.diveRoot)), "the report card at 1:1 in the full window: " .. rs(rectOf(rep.card)))
  -- a clean dive with upgrades: both lines show, and they multiply to the total's factor
  local fake = {}
  for kk, x in pairs(T.ddReport.result) do fake[kk] = x end
  fake.clean, fake.mult = true, 1.25 * N.CLEAN_MULT
  U.ShowReport({ result = fake, glim = 10, total = 10, bestRate = 0 })
  local lines = {}
  for _, r in ipairs(rep.rows) do if r.l.cache and r.l.cache ~= "" then lines[#lines + 1] = r.l.cache .. "=" .. r.r.cache end end
  local all = table.concat(lines, "; ")
  ck(all:find("Upgrades=x1.25", 1, true) and all:find("Clean dive=+10%", 1, true), "upgrades and clean dive both shown: " .. all)
  fake.clean, fake.mult = false, 1
  U.ShowReport({ result = fake, glim = 10, total = 10, bestRate = 0 })
  lines = {}
  for _, r in ipairs(rep.rows) do if r.l.cache and r.l.cache ~= "" then lines[#lines + 1] = r.l.cache end end
  all = table.concat(lines, "; ")
  ck(not all:find("Upgrades", 1, true) and not all:find("Clean", 1, true), "no upgrades, not clean: neither line: " .. all)
  U.ShowReport(T.ddReport)
  for _ = 1, 40 do frame(0.05) end
  -- reopening keeps the report up; Dive again starts a new mine; the Hub shows the last dive
  v:Close(); U.Open()
  ck(v.mode == "dive" and rep:IsShown(), "the report stays until you leave it")
  U.DiveAgain()
  local d2 = v.d
  ck(d2 ~= d and d2 == T.ddDive and not d2.done and not rep:IsShown() and v.mode == "dive", "Dive again")
  ck(made[v.grid] == 768, "a new dive reuses the pool")
  for _ = 1, 30 do frame(0.05) end
  -- Head Up from the question: banked, and the Hub next time
  ck(not v:Close() and v.confirm:IsShown(), "asks again")
  U.ConfirmChoice("up")
  ck(d2.done and d2.result and d2.result.banked and not v:IsOpen(), "Head Up from the question banks and leaves")
  U.Open()
  ck(v.mode == "hub" and v.hub:IsShown(), "then the Hub")
  local hp = v.hubPages.dive
  U.RefreshHub()
  ck(hp.glim.cache == T.Commas(st.glim) .. " Glimmer", "the Hub's Glimmer: " .. tostring(hp.glim.cache))
  ck(hp.last.cache and hp.last.cache:find("Last dive", 1, true), "the last dive on the Hub")
  ck(hp.go:GetText() == "Dive", "Dive, no paused dive")
  -- the Hub's cat changes with any worn piece (not only class, fur or skin)
  local applied = 0
  local realApply = hp.cat.ApplyAppearance
  hp.cat.ApplyAppearance = function(self, l) applied = applied + 1; return realApply(self, l) end
  local realGA = T.GetAppearance
  T.GetAppearance = function(self, ...) local out = realGA(self, ...); out.ddTestGlasses = { id = "dd_test_glasses" }; return out end
  U.RefreshHub()
  ck(applied == 1, "a new cosmetic refreshes the Hub's cat: " .. applied)
  U.RefreshHub()
  ck(applied == 1, "the same look is not applied again: " .. applied)
  T.GetAppearance = realGA
  U.RefreshHub()
  ck(applied == 2, "taking it off refreshes it too: " .. applied)
  hp.cat.ApplyAppearance = realApply
  -- lift stops: bought ones are listed and start the dive there
  local shown = 0
  for _, b in ipairs(hp.starts) do if b:IsShown() then shown = shown + 1 end end
  ck(shown == 1, "only the surface before any lift: " .. shown)
  st.lifts[2], st.lifts[3] = true, true
  st.runRec = math.max(st.runRec, DD.BIOMES[3].top)
  U.RefreshHub()
  shown = 0
  for _, b in ipairs(hp.starts) do if b:IsShown() then shown = shown + 1 end end
  ck(shown == 3, "the surface and two lift stops: " .. shown)
  hp.starts[3].scripts.OnClick(hp.starts[3])
  ck(v.hubStart == 3, "a stop chosen")
  U.HubDive()
  ck(v.d.lo.start == 3 and v.d.ride == 3, "the dive starts at the stop with a cage ride")
  for _ = 1, 10 do frame(0.05) end
  ck(v.camY > 0, "the camera rides down with the cage")
  v.d:HeadUp()
  for _ = 1, 60 do frame(0.05) end
  U.ToHub()
  ck(v.mode == "hub", "Mine entrance")

  -- compact: the view fits the page area, the HUD replaces the side panel
  win:SetCompact(true)
  local C = T.WIN_COMPACT
  local k = C.CW / 888
  local fs = U.COMPACT_SCALE
  ck(v.compact and v.hudBar:IsShown() and not v.panel:IsShown(), "compact: the HUD rows")
  ck((60 + U.COMPACT_VIEW_H) * k <= 494 * C.S + 1, "compact fits the page area: " .. (60 + U.COMPACT_VIEW_H) * k)
  ck(near(U.COMPACT_SCALE * 640, 870) and 40 * U.COMPACT_SCALE * k >= 26, "cells about 27 px in compact: " .. 40 * U.COMPACT_SCALE * k)
  -- the compact Hub, measured: at the playfield's scale (10 px fonts at about 7 px, not 5), one column
  -- that fills the view under the tab row, Dive in sight without scrolling, the rest a wheel away
  ck(v.mode == "hub" and v.hubCompact, "the Hub in compact")
  rootRect = { 0, 0, 888, U.COMPACT_VIEW_H }
  local px = scaleOf(hp) * k
  ck(near(scaleOf(hp), fs) and near(scaleOf(v.hubTabBtns.dive), fs) and px >= 0.66, "the compact Hub at the playfield's scale: " .. px)
  local sfR = rectOf(v.hubScroll)
  ck(inside(sfR, { 9, 32, 879, U.COMPACT_VIEW_H - 8 }) and sfR[4] >= U.COMPACT_VIEW_H - 9, "the Hub's column fills the view: " .. rs(sfR))
  ck(rectOf(v.hubTabBtns.dive)[4] <= sfR[2] + 0.5, "the scaled tab row stays above the Hub: " .. rs(rectOf(v.hubTabBtns.dive)))
  -- every tab button fits across the compact view, none over the next
  local prevR
  for _, tab in ipairs(U.HUB_TABS) do
    local r = rectOf(v.hubTabBtns[tab.key])
    ck(r and inside(r, { 9, 0, 879, sfR[2] }), "compact tab " .. tab.key .. " inside the view: " .. rs(r))
    ck(not prevR or (r and r[1] >= prevR[3]), "compact tab " .. tab.key .. " after the one before: " .. rs(r))
    prevR = r
  end
  pageFits(hp, hubCat, "compact Hub")
  ck(inside(rectOf(hp), { sfR[1], sfR[2], sfR[3], math.huge }), "the column is as wide as the view: " .. rs(rectOf(hp)))
  sideR, picR, howR = rectOf(hp.side), rectOf(hp.pic), rectOf(hp.how)
  ck(sideR[4] <= picR[2] and picR[4] <= howR[2], "side panel, picture, how: one column: " .. rs(sideR) .. " " .. rs(picR) .. " " .. rs(howR))
  ck(v.hubY == 0 and rectOf(hp.go)[4] <= sfR[4], "Dive shows without scrolling: " .. rs(rectOf(hp.go)))
  local lastStart
  for _, b in ipairs(hp.starts) do if b:IsShown() then lastStart = rectOf(b) end end
  ck(inside(lastStart, sideR) and lastStart[1] >= rectOf(hp.go)[3], "the start list on the side panel's right half: " .. rs(lastStart))
  ck(v.hubRange > 0 and v.hubThumb:IsShown(), "the column scrolls: " .. tostring(v.hubRange))
  v.hubScroll.scripts.OnMouseWheel(v.hubScroll, -1)
  ck(v.hubY == U.HUB_WHEEL, "a wheel notch down: " .. v.hubY)
  U.ScrollHub(100000)
  ck(v.hubY == v.hubRange and howR[4] - v.hubY * fs <= sfR[4] + 0.5, "scrolled to the end, how a dive works shows: " .. (howR[4] - v.hubY * fs))
  v.hubScroll.scripts.OnMouseWheel(v.hubScroll, 100)
  ck(v.hubY == 0, "and back to the top")
  v.hubStart = 1
  U.HubDive()
  for _ = 1, 30 do frame(0.05) end
  U.RefreshPanel()
  ck(v.hudBar.depth.cache and v.hudBar.depth.cache:find("yd", 1, true), "the HUD shows the depth")
  -- the cursor still finds the right cell with the playfield scaled
  v.field.GetEffectiveScale = function() return U.COMPACT_SCALE * k end
  v.field.GetLeft = function() return 50 / (U.COMPACT_SCALE * k) end
  v.field.GetTop = function() return 500 / (U.COMPACT_SCALE * k) end
  local s = U.COMPACT_SCALE * k
  local cd = v.d
  GetCursorPosition = function() return 50 + (cd.cat.c * 40 + 20) * s, 500 - ((cd.cat.r + 1 - v.camY) * 40 + 20) * s end
  held = true
  ck(U.Press() and cd.dig and cd.dig.r == cd.cat.r + 1 and cd.dig.c == cd.cat.c, "a compact press digs the right cell")
  U.Lift()
  held = false
  -- the compact dive root fills the view; the HUD and playfield at their scale
  local rootR = rectOf(v.diveRoot)
  ck(near(rootR[4] - rootR[2], U.COMPACT_ROOT_H) and inside(rootR, { 9, 32, 879, U.COMPACT_VIEW_H - 8 }), "the compact dive root: " .. rs(rootR))
  ck(near(scaleOf(v.hudBar), fs) and near(scaleOf(v.field), fs), "the HUD and playfield at the compact scale")
  -- the "Head up?" box at the playfield's scale, its dim over the whole dive root
  ck(not v:Close() and v.confirm:IsShown(), "compact: Back asks")
  v.confirm.scripts.OnUpdate(v.confirm, 0.5)
  ck(near(scaleOf(v.confirm.box), fs) and scaleOf(v.confirm.box) * k >= 0.66, "the box at the playfield's scale: " .. scaleOf(v.confirm.box) * k)
  local cR = rectOf(v.confirm)
  ck(near(cR[2], rootR[2]) and near(cR[4], rootR[4]) and inside(rectOf(v.confirm.box), rootR), "the dim covers the dive root, the box inside: "
    .. rs(cR) .. " " .. rs(rectOf(v.confirm.box)))
  U.ConfirmChoice("stay")
  v.confirm.scripts.OnUpdate(v.confirm, 0.5)
  ck(not v.confirm:IsShown() and not cd.paused, "Keep digging")
  -- the Dive Report at the playfield's scale, inside the dive root
  ck(U.HeadUp(), "compact Head Up")
  for _ = 1, 80 do frame(0.05) end
  ck(rep:IsShown(), "the compact report")
  local cardR = rectOf(rep.card)
  ck(near(scaleOf(rep.card), fs) and scaleOf(rep.card) * k >= 0.66, "the report card at the playfield's scale: " .. scaleOf(rep.card) * k)
  ck(inside(cardR, rootR) and near(rectOf(rep)[4], rootR[4]), "the report card inside, its dim over the dive root: " .. rs(cardR))
  win:SetCompact(false)
  ck(not v.compact and v.panel:IsShown() and not v.hudBar:IsShown(), "back to full")
  -- narrow window: the takeover is still full width
  win:SetPaneShown(false)
  ck(win:LayoutMode() == "full" and v:IsShown(), "narrow: full width over the folded pane")
  win:SetPaneShown(true)

  -- the flying ore pool never grows (the oldest lands to make room)
  local flyMade = made[v.flyLayer]
  for i = 1, 25 do U.Fly(T.Icon("INV_Ore_Copper_01"), 10, 10, 700, 200) end
  for _ = 1, 20 do frame(0.05) end
  local on = 0
  for _, f in ipairs(v.fly) do if f.on then on = on + 1 end end
  ck(made[v.flyLayer] == flyMade and #v.fly == 10 and on == 0, "the fly pool: " .. tostring(made[v.flyLayer]))

  -- /tcf delve opens it; ddseed still works
  v:Close(true)
  T.ddDive.onEnd = nil
  T.ddDive:HeadUp()
  local wrap = T.DD.WrapSlash
  if wrap then wrap() end
  SlashCmdList.TAPCATFOREVER("delve")
  ck(v:IsOpen(), "/tcf delve opens Deepdelve")
  v:Close(true)

  -- the test boosts run with and without a dive
  T.db.ui.testMode = true
  local keys = { "dd_ui_open", "dd_ui_lowoil", "dd_ui_fullpouch", "dd_ui_gems" }
  for _, key in ipairs(keys) do ck(T:TestBoost(key) ~= nil, "boost runs with no dive: " .. key) end
  U.StartDive(1)
  for _ = 1, 30 do frame(0.05) end
  for _, key in ipairs(keys) do ck(T:TestBoost(key), "boost with a dive: " .. key) end
  ck(#v.d.pouch == v.d.lo.pouch and v.d.oil <= N.LOW_OIL + 1, "the boosts filled the pouch and lowered the oil")
  for _ = 1, 10 do frame(0.05) end
  U.RefreshPanel()
  ck(v.panel.slots[1].key ~= nil, "the pouch grid shows the ore")
  T.db.ui.testMode = nil
  CreateFrame = realCF
  T.PlaySound = realPS
''', "scene")


def _tga_size(path):
    with open(path, "rb") as f:
        h = f.read(18)
    return struct.unpack("<HH", h[12:16])


def _art(load_addon):
    lua = load_addon()
    atlas = lua.eval("TapCatForever.UI.DD.ATLAS")
    props = list(lua.eval("TapCatForever.UI.DD.PROPS").values())
    hud = list(lua.eval("TapCatForever.UI.DD.HUD").values())
    textures = list(lua.eval("TapCatForever.UI.DD.TEXTURES").values())
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    spec = importlib.util.spec_from_file_location("make_deepdelve_art", os.path.join(ROOT, "tools", "make_deepdelve_art.py"))
    art = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(art)
    bad = []
    for b, cells in art.ATLAS.items():
        lua_cells = [(e[1], e[2]) for e in atlas[b].values()]
        if lua_cells != list(cells):
            bad.append("atlas %d differs" % b)
        if sum(n for _, n in cells) > 64:
            bad.append("atlas %d over 64 cells" % b)
    if props != art.PROPS:
        bad.append("props differ")
    if hud != art.HUD:
        bad.append("hud differs")
    # every block key in the atlas is a real block
    keys = set(lua.eval("TapCatForever.DD.B").keys())
    for cells in art.ATLAS.values():
        for k, _ in cells:
            if k not in keys:
                bad.append("unknown block " + k)
    for name in textures:
        path = os.path.join(ROOT, "Art", "deepdelve", name + ".tga")
        if not os.path.exists(path):
            bad.append("missing " + name)
            continue
        w, h = _tga_size(path)
        if w & (w - 1) or h & (h - 1):
            bad.append("%s is %dx%d, not a power of two" % (name, w, h))
    if bad:
        raise AssertionError("deepdelve ui art: " + "; ".join(bad))


def _text():
    bad = []
    for fn in UI_FILES:
        src = open(os.path.join(ROOT, fn), encoding="utf-8").read()
        for m in re.finditer(r'"((?:[^"\\]|\\.)*)"', src):
            s = m.group(1)
            if "—" in s or ("!" in s and " " in s and not s.startswith("^")):
                bad.append("%s: %s" % (fn, s))
        if "—" in src:
            bad.append(fn + ": an em dash")
    if bad:
        raise AssertionError("deepdelve ui text: " + "; ".join(bad))
