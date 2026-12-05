# Deepdelve's scene (1.8.0), milestone M2, smoke tests in the frame mock (design 8.4, test_deepdelve_ui):
# - the Deepdelve button on the Professions header (every profession) and the Mining Veins card open
#   the takeover on its Hub, with no errors in the full, narrow and compact windows; /tcf delve opens it
# - the cell pool is exactly 16 x 12 x 4 textures on one grid frame and is never made again: not when
#   the camera scrolls 200 rows, not for a new dive. Scrolling by part of a row moves the grid frame
#   only (one SetPoint a frame, none on the cells), and a new top row re-skins at most 192 slots;
#   standing still re-skins nothing (fog is worked out only on a change)
# - the full layout's playfield, status strip and side panel fit the 870 x 456 area; the Hub's parts
#   fit under its tab row; the compact view fits the compact window's page area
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
UI_FILES = ("UI_Deepdelve.lua", "UI_DeepdelvePanel.lua", "UI_DeepdelveHub.lua")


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
  -- count the textures every frame makes (the cell pool must be made once)
  local made, total = {}, 0
  local realCF = CreateFrame
  CreateFrame = function(...)
    local f = realCF(...)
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
  ck(U.SURF_H + 10 + 4 * 30 + 18 <= U.HUB_H and U.SIDE_X >= U.SURF_W and U.HUB_W <= 870, "the Hub's Dive tab fits")
  ck(#U.HUB_TABS * 112 <= 870, "the Hub's tab row fits the top strip")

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
  for _ = 1, 20 do frame(0.05) end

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
  ck(v.compact and v.hudBar:IsShown() and not v.panel:IsShown(), "compact: the HUD rows")
  ck((60 + U.COMPACT_VIEW_H) * k <= 494 * C.S + 1, "compact fits the page area: " .. (60 + U.COMPACT_VIEW_H) * k)
  ck(near(U.COMPACT_SCALE * 640, 870) and 40 * U.COMPACT_SCALE * k >= 26, "cells about 27 px in compact: " .. 40 * U.COMPACT_SCALE * k)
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
