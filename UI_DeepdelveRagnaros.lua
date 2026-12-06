-- TapCatForever: Ragnaros's chamber on screen (1.8.0, milestone M8). DeepdelveRagnaros.lua decides
-- everything; this file only draws it and reads its events:
--   the chamber's own tiles (chamber.tga: the lava lake, Sulfuron bedrock, glowing veins, the chain ladders)
--   and back wall (wall_10.tga: lavafalls and the Firelord's runes)
--   Ragnaros himself: his real 3D model (creature display 11121) when the client loads it, else the
--   cartoon sprite (ragnaros.tga, two frames: Sulfuras at his side, Sulfuras raised for the Wrath). He
--   rises out of the lake in the opening scene, sways through the round, lifts Sulfuras while the Wrath
--   glows, and sinks back after "BY FIRE BE PURGED."
--   the Wrath ring (it grows from the lake to its reach), the Lava Burst marks (they burn brighter as
--   they are about to erupt), Ragnaros's and Executus's lines on a speech plate, the round's bar (seconds
--   left, shards, Heat), embers off the lake, and floats, shakes and sounds for every event
--   the Firelord's Heat on the Hub's Dive tab (a flame, the level and - / + to play it lower), the
--   Firelord's Heat line on the Records tab, the chamber's line in the Dive Report, and the Sulfuron
--   Pick (Deepdelver's Regalia) as the cat's pick in the mine
-- Everything is made once with the playfield (pools); nothing here makes a table a frame.
local ADDON, TCF = ...
local floor, min, max, sin = math.floor, math.min, math.max, math.sin

TCF.UI = TCF.UI or {}
local UD = TCF.UI.DD or {}
TCF.UI.DD = UD

local CELL, COLS = 40, 16
local BURSTS_N = 4
local RAG_SIZE = 240
local LAKE_ROW = 402
local GOLDC = { 1, 0.85, 0.3 }
-- the particle options, made once (the render loop and the pick's hits emit many times a second)
local O_LAKE, O_PICK = { power = 1.3 }, { power = 1.2 }
local O_RISE, O_WRATH, O_BURST, O_LAKEBURN, O_SHARD = { power = 2.4 }, { power = 3 }, { power = 2.6 }, { power = 1.8 }, { power = 1.5 }
local O_DUST_WAKE = { color = { 0.5, 0.2, 0.12 }, power = 1.6 }
local O_DUST_KNOCK = { color = { 0.6, 0.3, 0.2 } }
local O_STEAM = { color = { 1, 0.7, 0.5 } }
local O_VEIN = { color = { 1, 0.75, 0.3 } }
local O_RING = { color = { 1, 0.7, 0.25 } }
local O_GOLD, O_NONE = { color = GOLDC }, {}
local function fmt(n) return TCF.Commas(floor((n or 0) + 0.5)) end
local function sound(kind) if UD.Sound then UD.Sound(kind) end end
local function shake(kind, secs) if UD.Kick then UD.Kick(UD.SHAKE[kind], secs) end end
local function setText(fs, t) if fs.cache ~= t then fs.cache = t; fs:SetText(t) end end

UD.RAG_DISPLAY = 11121
UD.SHARD_ICON = "INV_Misc_Gem_Opal_01"
for _, f in ipairs({ "wall_10", "chamber", "ragnaros" }) do
  local have = false
  for _, x in ipairs(UD.TEXTURES or {}) do if x == f then have = true end end
  if not have and UD.TEXTURES then UD.TEXTURES[#UD.TEXTURES + 1] = f end
end

---------------------------------------------------------------- the chamber's tiles
-- chamber.tga: 4 x 4 cells of 64 px (tools/make_deepdelve_art.py CHAMBER)
UD.CHAMBER_ART = { lake = { 0, 1 }, vein = 2, rock = { 3, 4 }, burst = 5, shard = 6, chain = 7 }
local CH_TC = {}
for i = 0, 15 do CH_TC[i] = UD.CellCoords(i, 4, 4, 64) end
UD.CH_TC = CH_TC
UD.TELL.lake = { 1, 0.5, 0.12, 3 }
UD.TELL.vein = { 1, 0.78, 0.3, 6 }
UD.MOB_SIZE = UD.MOB_SIZE or {}
UD.MOB_SIZE.sonflame = 50

local baseLook = UD.BaseLook
function UD.BaseLook(d, r, c, id, light)
  local DD = TCF.DD
  if r >= DD.CHAMBER_TOP then
    local B = DD.B
    local k
    if id == 0 and d.ladder[r * COLS + c] then k = UD.CHAMBER_ART.chain
    elseif id == B.raglake then k = UD.CHAMBER_ART.lake[(r + c) % 2 + 1]
    elseif id == B.ragvein then k = UD.CHAMBER_ART.vein
    elseif id == B.sulfuron and c > 0 then k = UD.CHAMBER_ART.rock[(r * 3 + c) % 2 + 1] end
    if k then return 20000 + k, "chamber", CH_TC[k] end
  end
  return baseLook(d, r, c, id, light)
end
local wallFile = UD.WallFile
function UD.WallFile(b)
  if b >= 10 then return "wall_10" end
  return wallFile(b)
end
-- the lake lights the chamber: no fog there once the Firelord is awake
local fogAt = UD.FogAt
function UD.FogAt(d, r, c, lr)
  if d.rag and r >= TCF.DD.CHAMBER_TOP then return 0 end
  return fogAt(d, r, c, lr)
end

---------------------------------------------------------------- the pools (made once, with the playfield)
function UD.BuildRagnaros(v)
  local field, fx, ART = v.field, v.gridFx, UD.ART
  -- Ragnaros rides with the grid, behind the cells (the lake's tiles cover his waist)
  local back = CreateFrame("Frame", nil, field)
  back:SetAllPoints(v.grid); UD.Level(back, field, 1)
  v.ragBack = back
  local glow = back:CreateTexture(nil, "BACKGROUND", nil, 3); glow:SetTexture(TCF.UI.PG.ART .. "glow")
  if glow.SetBlendMode then glow:SetBlendMode("ADD") end
  glow:SetVertexColor(1, 0.45, 0.12); glow:SetSize(RAG_SIZE * 1.8, RAG_SIZE * 1.4); glow:Hide()
  v.ragGlow = glow
  local tex = back:CreateTexture(nil, "BACKGROUND", nil, 5); tex:SetTexture(ART .. "ragnaros"); tex:SetSize(RAG_SIZE, RAG_SIZE)
  tex:SetTexCoord(0, 0.5, 0, 1); tex:Hide()
  v.ragTex, v.ragFrame = tex, 0
  -- the Wrath ring and the Lava Burst marks, over the cells
  local ring = fx:CreateTexture(nil, "OVERLAY", nil, 2); ring:SetTexture(TCF.UI.PG.ART .. "ring")
  if ring.SetBlendMode then ring:SetBlendMode("ADD") end
  ring:SetVertexColor(1, 0.55, 0.15); ring:Hide()
  v.ragRing = ring
  v.burstTex = {}
  for i = 1, BURSTS_N do
    local t = fx:CreateTexture(nil, "ARTWORK", nil, 5); t:SetTexture(ART .. "chamber")
    local tc = CH_TC[UD.CHAMBER_ART.burst]; t:SetTexCoord(tc[1], tc[2], tc[3], tc[4])
    if t.SetBlendMode then t:SetBlendMode("ADD") end
    t:SetSize(CELL, CELL); t:Hide()
    v.burstTex[i] = t
  end
  -- the round's bar at the top of the playfield, and the plate Ragnaros and Executus speak on
  local bar = CreateFrame("Frame", nil, field)
  bar:SetSize(420, 40); bar:SetPoint("TOP", field, "TOP", 0, -6); UD.Level(bar, field, 20)
  local bg = bar:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0.12, 0.04, 0.02, 0.82)
  local edge = bar:CreateTexture(nil, "BORDER"); edge:SetPoint("BOTTOMLEFT", 0, 0); edge:SetPoint("BOTTOMRIGHT", 0, 0); edge:SetHeight(2)
  edge:SetColorTexture(1, 0.55, 0.15, 0.9)
  local fillBg = bar:CreateTexture(nil, "ARTWORK"); fillBg:SetPoint("BOTTOMLEFT", 8, 7); fillBg:SetSize(404, 7); fillBg:SetColorTexture(0.25, 0.08, 0.04, 1)
  local fill = bar:CreateTexture(nil, "ARTWORK", nil, 1); fill:SetPoint("BOTTOMLEFT", 8, 7); fill:SetSize(404, 7); fill:SetColorTexture(1, 0.6, 0.15, 1)
  bar.fill = fill
  bar.title = TCF.UI.Text(bar, "GameFontNormal", "", "LEFT"); bar.title:SetPoint("TOPLEFT", 10, -5); bar.title:SetTextColor(1, 0.78, 0.35)
  bar.right = TCF.UI.Text(bar, "GameFontHighlightSmall", "", "RIGHT"); bar.right:SetPoint("TOPRIGHT", -10, -7)
  local shard = bar:CreateTexture(nil, "ARTWORK"); shard:SetTexture(ART .. "chamber"); shard:SetSize(16, 16)
  local tc = CH_TC[UD.CHAMBER_ART.shard]; shard:SetTexCoord(tc[1], tc[2], tc[3], tc[4]); shard:SetPoint("RIGHT", bar.right, "LEFT", -3, 0)
  bar:EnableMouse(true)
  TCF.UI.Tip(bar, function(tt) UD.RagTip(tt) end)
  bar:Hide()
  v.ragBar = bar
  local say = CreateFrame("Frame", nil, field)
  say:SetSize(560, 46); say:SetPoint("TOP", field, "TOP", 0, -54); UD.Level(say, field, 21)
  local sbg = say:CreateTexture(nil, "BACKGROUND"); sbg:SetAllPoints(); sbg:SetColorTexture(0.05, 0.02, 0.01, 0.7)
  say.who = TCF.UI.Text(say, "GameFontNormalSmall", "", "LEFT"); say.who:SetPoint("TOPLEFT", 10, -5)
  say.text = TCF.UI.Text(say, "GameFontHighlight", "", "LEFT"); say.text:SetPoint("TOPLEFT", 10, -19); say.text:SetWidth(540)
  if say.text.SetWordWrap then say.text:SetWordWrap(false) end
  say:Hide()
  v.ragSay = say
end

function UD.ClearRagnaros(v)
  if not v.ragTex then return end
  v.ragTex:Hide(); v.ragGlow:Hide(); v.ragRing:Hide(); v.ragBar:Hide(); v.ragSay:Hide()
  for _, t in ipairs(v.burstTex) do t:Hide() end
  if v.ragModel then v.ragModel:Hide() end
  v.ringT, v.sayT, v.ragOn, v.emberT, v.ragModelOk, v.ragModelT, v.ragModelAnim = nil, nil, nil, 0, nil, 0, nil
end

-- his real model, once: creature display 11121 in a plain model frame; the sprite stays if it fails
local function ragModel(v)
  if v.ragModelTried then return v.ragModel end
  v.ragModelTried = true
  if TCF.db and TCF.db.ui and TCF.db.ui.ddRagModel == false then return nil end
  local ok, m = pcall(CreateFrame, "PlayerModel", nil, v.ragBack)
  if not ok or type(m) ~= "table" or type(m.SetDisplayInfo) ~= "function" then return nil end
  UD.Level(m, v.ragBack, 0)
  m:SetSize(RAG_SIZE * 1.3, RAG_SIZE * 1.3)
  if not pcall(m.SetDisplayInfo, m, UD.RAG_DISPLAY) then m:Hide(); return nil end
  pcall(m.SetFacing, m, 0)
  pcall(m.SetCamDistanceScale, m, 1.35)
  if m.EnableMouse then m:EnableMouse(false) end
  m:Hide()
  v.ragModel = m
  return m
end
-- the model really loaded (a client without the file shows nothing): checked once, after a moment
local function modelLoaded(m)
  if not m then return false end
  local ok, id = pcall(function() return m.GetModelFileID and m:GetModelFileID() end)
  if ok and type(id) == "number" and id > 0 then return true end
  local ok2, path = pcall(function() return m.GetModel and m:GetModel() end)
  return ok2 and type(path) == "string" and path ~= ""
end
UD.RagModelLoaded = modelLoaded

---------------------------------------------------------------- one rendered frame
local function ease(p) p = max(0, min(1, p)); return 1 - (1 - p) ^ 3 end
-- the 3D model ignores the playfield's clipping (the sprite doesn't): while he is still under the lake (rising
-- or sinking), his feet stay on the playfield's bottom edge and he fades in over the last MODEL_FADE px, so
-- he never shows over the status strip or below the window. -> the alpha it set
local MODEL_UP, MODEL_FADE = 30, 120
function UD.RagModelPlace(v, yb)
  -- the model's bottom, in px from the playfield's top (the grid rides frac cells above it)
  local bottom = yb + MODEL_UP - (v.frac or 0) * CELL
  local over = bottom - (UD.FIELD and UD.FIELD.h or 440)
  if over <= 0 then return yb + MODEL_UP, 1 end
  return yb + MODEL_UP - over, max(0, 1 - over / MODEL_FADE)
end
local function placeModel(v, m, x, yb)
  local y, a = UD.RagModelPlace(v, yb)
  m:ClearAllPoints(); m:SetPoint("BOTTOM", v.grid, "TOPLEFT", x, -y)
  m:SetAlpha(a)
  return a
end
function UD.RenderRagnaros(d, e, base)
  local v = UD.v
  if not v.ragTex then return end
  local rg = d.rag
  if not rg then
    if v.ragOn then UD.ClearRagnaros(v) end
    return
  end
  v.ragOn = true
  local DD = TCF.DD
  local t = v.t or 0
  local grid = v.grid
  -- where he stands: over the middle of the lake, his waist at the lake's top
  local ctr = DD.RAG_CENTER
  local x = (ctr.c + 0.5) * CELL
  local lakeY = (LAKE_ROW - base) * CELL
  -- rising in the scene, sinking after the purge, a slow sway while he fights
  local rise
  if rg.phase == "intro" then rise = ease((rg.t - rg.intro * 0.25) / (rg.intro * 0.45))
  elseif rg.phase == "outro" then rise = 1 - ease((rg.t - 1.2) / 1.6)
  else rise = 1 end
  local yb = lakeY + (1 - rise) * (RAG_SIZE * 0.95) - sin(t * 1.3) * 3
  local raised = rg.tell ~= nil or (v.ringT ~= nil and v.ringT < 0.35)
  local fr = raised and 1 or 0
  if fr ~= v.ragFrame then
    v.ragFrame = fr
    v.ragTex:SetTexCoord(fr * 0.5, fr * 0.5 + 0.5, 0, 1)
  end
  -- the 3D model, when it loads (checked 0.6 s after the scene starts)
  local m = ragModel(v)
  if m and v.ragModelOk == nil then
    placeModel(v, m, x, yb); m:Show()
    v.ragModelT = (v.ragModelT or 0) + e
    if v.ragModelT >= 0.6 then v.ragModelOk = modelLoaded(m); if not v.ragModelOk then m:Hide() end end
  end
  if m and v.ragModelOk then
    if placeModel(v, m, x, yb) > 0.01 then m:Show() else m:Hide() end
    if v.ragModelAnim ~= fr then v.ragModelAnim = fr; pcall(m.SetAnimation, m, raised and 51 or 0) end
    v.ragTex:Hide()
  else
    v.ragTex:ClearAllPoints(); v.ragTex:SetPoint("BOTTOM", grid, "TOPLEFT", x, -yb); v.ragTex:Show()
    local flash = rg.tell and (0.75 + 0.25 * sin(t * 30)) or 1
    v.ragTex:SetVertexColor(1, flash, flash)
  end
  -- the lake's light behind him, red hot while the Wrath glows
  local g = v.ragGlow
  g:ClearAllPoints(); g:SetPoint("CENTER", grid, "TOPLEFT", x, -(lakeY - RAG_SIZE * 0.35))
  local ga = 0.35 + 0.1 * sin(t * 2.2)
  if rg.tell then ga = 0.6 + 0.3 * sin(t * 18); g:SetVertexColor(1, 0.25, 0.08) else g:SetVertexColor(1, 0.45, 0.12) end
  g:SetAlpha(ga * max(0.2, rise)); g:Show()
  -- the Wrath ring: from the lake out to its reach in half a second
  if v.ringT then
    v.ringT = v.ringT + e
    local p = v.ringT / 0.5
    if p >= 1.4 then v.ringT = nil; v.ragRing:Hide()
    else
      local size = (0.2 + ease(min(1, p)) * 0.8) * DD.N.WRATH_R * 2 * CELL
      v.ragRing:ClearAllPoints(); v.ragRing:SetPoint("CENTER", grid, "TOPLEFT", x, -(ctr.r - base + 0.5) * CELL)
      v.ragRing:SetSize(size, size); v.ragRing:SetAlpha(max(0, 1 - max(0, p - 0.6) / 0.8)); v.ragRing:Show()
    end
  end
  -- Lava Burst marks: brighter and bigger as they are about to go
  local k = 0
  for _, b in ipairs(rg.bursts) do
    if k < BURSTS_N then
      k = k + 1
      local tx = v.burstTex[k]
      local q = 1 - max(0, b.t) / DD.N.BURST_TELL
      local s = CELL * (0.8 + 0.35 * q + 0.08 * sin(t * 20))
      tx:SetSize(s, s)
      tx:ClearAllPoints(); tx:SetPoint("CENTER", grid, "TOPLEFT", b.c * CELL + CELL / 2, -(b.r - base) * CELL - CELL * 0.75)
      tx:SetAlpha(0.45 + 0.55 * q); tx:Show()
    end
  end
  for i = k + 1, BURSTS_N do v.burstTex[i]:Hide() end
  -- embers off the lake
  v.emberT = (v.emberT or 0) - e
  if v.emberT <= 0 and rise > 0.2 then
    v.emberT = 0.12
    v.P:Emit((6 + math.random() * 4) * CELL, lakeY + 2, 1, "embers", O_LAKE)
  end
  -- the speech plate fades after a while
  if v.sayT then
    v.sayT = v.sayT - e
    v.ragSay:SetAlpha(min(1, max(0, v.sayT / 0.5)))
    if v.sayT <= 0 then v.sayT = nil; v.ragSay:Hide() end
  end
  -- the round's bar
  local bar = v.ragBar
  if rg.phase == "fight" or rg.phase == "outro" then
    v.ragBarT = (v.ragBarT or 0) - e
    if v.ragBarT <= 0 then
      v.ragBarT = 0.1
      -- (the round's own fields, read straight from d.rag: no table a tick)
      local left = rg.phase == "fight" and max(0, rg.dur - rg.ft) or 0
      local title = rg.phase == "outro" and "The Firelord's chamber" or string.format("Sulfuron Harvest: %d s", math.ceil(left))
      setText(bar.title, title)
      if bar.shards ~= rg.shards or bar.veins ~= rg.veins or bar.heat ~= rg.heat then
        bar.shards, bar.veins, bar.heat = rg.shards, rg.veins, rg.heat
        setText(bar.right, string.format("%d of %d shards%s", rg.shards, rg.veins, rg.heat > 0 and string.format(", Heat %d", rg.heat) or ""))
      end
      bar.fill:SetWidth(404 * max(0.001, (rg.phase == "outro") and 0.001 or left / max(1, rg.dur)))
      bar.low = rg.phase == "fight" and left < 6
    end
    if bar.low then bar.fill:SetColorTexture(1, 0.35 + 0.25 * sin(t * 12), 0.12, 1) else bar.fill:SetColorTexture(1, 0.6, 0.15, 1) end
    bar:Show()
  else
    bar:Hide()
  end
end

-- the bar's tooltip: how the round works
function UD.RagTip(tt)
  local N = TCF.DD.N
  local d = UD.v and UD.v.d
  local info = d and d.RagInfo and d:RagInfo()
  tt:AddLine("The Sulfuron Harvest", 1, 0.82, 0)
  tt:AddLine("Dig the glowing Sulfuron veins in the walls before the time runs out. Each one is a Sulfuron Shard for your Lockbox.", 1, 1, 1, true)
  tt:AddLine(string.format("Every %d s Ragnaros raises Sulfuras and his Wrath knocks your cat %d cells away from him. Stand where it lands on rock, not lava.",
    N.WRATH_EVERY, N.WRATH_KNOCK), 0.9, 0.75, 0.5, true)
  tt:AddLine("A glowing mark under your cat is a Lava Burst: step off it within a second.", 0.9, 0.75, 0.5, true)
  tt:AddLine(string.format("Sons of Flame climb out of the lake after %d seconds. Three bonks each.", N.SONS_AT[1] or 15), 0.9, 0.75, 0.5, true)
  tt:AddLine("The lantern's oil waits here: the lake lights the chamber. Last until the end and the whole haul pays 25% more.", 0.6, 1, 0.6, true)
  if info and info.heat > 0 then
    tt:AddLine(string.format("Firelord's Heat %d: Ragnaros is %d%% quicker, %d Sons of Flame come, and shards are worth %d%% more.", info.heat,
      floor(N.HEAT_SPEED * 100 * info.heat + 0.5), TCF.DD.SonsWave(info.heat), floor(N.HEAT_SHARD * 100 * info.heat + 0.5)), 1, 0.6, 0.35, true)
  end
end

---------------------------------------------------------------- hooks into the scene
local buildWorld = UD.BuildWorld
function UD.BuildWorld(v)
  if buildWorld then buildWorld(v) end
  UD.BuildRagnaros(v)
end
local clearWorld = UD.ClearWorld
function UD.ClearWorld(v)
  if clearWorld then clearWorld(v) end
  UD.ClearRagnaros(v)
end
local renderWorld = UD.RenderWorld
function UD.RenderWorld(d, e, base)
  if renderWorld then renderWorld(d, e, base) end
  UD.RenderRagnaros(d, e, base)
end
local hintLine = UD.HintLine
function UD.HintLine(d)
  local rg = d and not d.done and d.rag
  if rg and rg.phase == "fight" then
    return "Dig the glowing Sulfuron veins. Step off a glowing mark, keep off the lava, and mind the Wrath."
  elseif rg and rg.phase == "intro" then
    return "Ragnaros wakes. Get ready."
  end
  return hintLine(d)
end
-- the Sulfuron Pick (Deepdelver's Regalia) is the cat's pick in the mine once it owns one
local attach = UD.Attach
function UD.Attach(d)
  attach(d)
  local v = UD.v
  if d and v and v.pick then
    local owned = TCF.Owned and TCF:Owned()
    if owned and owned.set_ddreg_pick then
      v.pick[2]:SetVertexColor(1, 0.62, 0.16)
      v.pick[1]:SetVertexColor(0.55, 0.42, 0.38)
      v.sulfPick = true
    else
      v.pick[1]:SetVertexColor(1, 1, 1)
      v.sulfPick = nil
    end
  end
end
-- the Sulfuron Pick throws sparks with every hit
local onHit = UD.ON and UD.ON.hit
if onHit then
  UD.ON.hit = function(v, d, ev)
    onHit(v, d, ev)
    if v.sulfPick then
      local x, y = UD.CellXY(ev.r, ev.c)
      v.P:Emit(x, y, 2, "embers", O_PICK)
    end
  end
end

---------------------------------------------------------------- the events
local ON = UD.ON or {}
UD.ON = ON
local function speak(v, who, text)
  local say = v.ragSay
  if not say then return end
  setText(say.who, who == "executus" and "Majordomo Executus" or "Ragnaros")
  if who == "executus" then say.who:SetTextColor(1, 0.82, 0.45) else say.who:SetTextColor(1, 0.45, 0.2) end
  setText(say.text, text or "")
  say:SetAlpha(1); say:Show()
  v.sayT = 4
end
UD.RagSpeak = speak
ON.ragnaros = function(v, d, ev)
  v.B:Play("Ragnaros's Chamber", "The crust gives way over a lake of fire.", { 1, 0.55, 0.2 })
  shake("large", 0.6)
  local x, y = UD.CellXY(d.cat.r, d.cat.c)
  v.P:Emit(x, y, 14, "dust", O_DUST_WAKE)
  v.cat:SetFaceFor("focus", 3)
  v.ragModelT, v.ragModelOk = 0, nil
  sound("ach")
  v.dirty = true
end
ON.ragLine = function(v, d, ev) speak(v, ev.who, ev.text) end
ON.ragRise = function(v, d, ev)
  shake("large", 0.8)
  for c = 6, 9 do v.P:Emit(c * CELL + CELL / 2, (LAKE_ROW - (v.baseRow or 0)) * CELL, 6, "embers", O_RISE) end
  sound("rare")
end
ON.ragFight = function(v, d, ev)
  UD.Float(string.format("Dig the glowing veins: %d s", floor(ev.secs or 30)), d.cat.r, d.cat.c, GOLDC, true)
  v.cat:SetFaceFor("focus", 2)
end
ON.veinGlow = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 8, "sparkle", O_VEIN)
  v.dirty = true
end
ON.shard = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 10, "sparks", O_NONE); v.P:Emit(x, y, 6, "embers", O_SHARD); v.P:Emit(x, y, 1, "ring", O_RING)
  UD.Float(string.format("Sulfuron Shard: +%s", fmt(ev.glim)), ev.r, ev.c, GOLDC, true)
  if UD.Fly and UD.LockboxTarget then
    local fx, fy = UD.FieldToRoot(x, y)
    local tx, ty = UD.LockboxTarget()
    UD.Fly(TCF.Icon(UD.SHARD_ICON), fx, fy, tx, ty, function() if UD.Bounce then UD.Bounce("lockbox") end end)
  end
  v.cat:SetFaceFor("sparkle", 1.5)
  v.dirty = true
  v.panelT = 0
  sound("loot")
end
ON.wrathGlow = function(v, d, ev)
  local ctr = TCF.DD.RAG_CENTER
  UD.Float("Ragnaros raises Sulfuras", ctr.r - 4, 7, { 1, 0.45, 0.2 }, true)
  sound("click")
end
ON.wrath = function(v, d, ev)
  v.ringT = 0
  shake("large", 0.5)
  for c = 6, 9 do v.P:Emit(c * CELL + CELL / 2, (LAKE_ROW - (v.baseRow or 0)) * CELL, 3, "embers", O_WRATH) end
end
ON.knock = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y + 14, 8, "dust", O_DUST_KNOCK)
  UD.Float("Wrath of Ragnaros", ev.r, ev.c, { 1, 0.5, 0.25 })
end
ON.burstMark = function(v, d, ev) sound("click") end
ON.burst = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y + 10, 14, "embers", O_BURST); v.P:Emit(x, y + 10, 6, "sparks", O_NONE)
  if ev.hit then shake("medium", 0.3) end
end
ON.lakeBurn = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y + 12, 10, "embers", O_LAKEBURN); v.P:Emit(x, y, 6, "steam", O_STEAM)
end
ON.ragPurge = function(v, d, ev)
  v.B:Play("BY FIRE BE PURGED.", string.format("%d Sulfuron %s. The rope pulls your cat home.", ev.shards or 0, (ev.shards or 0) == 1 and "Shard" or "Shards"),
    { 1, 0.45, 0.15 })
  shake("large", 0.7)
  local x, y = UD.CellXY(d.cat.r, d.cat.c)
  v.P:Emit(x, y, 18, "sparkle", O_GOLD); v.P:Emit(x, y, 1, "ring", O_NONE)
  v.cat:SetFaceFor("sparkle", 3)
  sound("ach")
end

---------------------------------------------------------------- the Hub: Firelord's Heat on the Dive tab
local function heatTip(tt)
  local N = TCF.DD.N
  local h = TCF:DeepdelveHeat()
  tt:AddLine(string.format("Firelord's Heat %d", h.play), 1, 0.82, 0)
  tt:AddLine(string.format("Each time your cat finishes Ragnaros's chamber at its highest Heat, the Heat goes up by 1, to %d.", N.HEAT_MAX), 1, 1, 1, true)
  tt:AddLine(string.format("Each level makes Ragnaros %d%% quicker, adds one more vein and makes every Sulfuron Shard worth %d%% more.",
    floor(N.HEAT_SPEED * 100 + 0.5), floor(N.HEAT_SHARD * 100 + 0.5)), 0.9, 0.75, 0.5, true)
  tt:AddLine(UD.SonsLine(), 0.9, 0.75, 0.5, true)
  tt:AddLine(string.format("Your cat has reached Heat %d. Use - and + to play the chamber at a lower Heat.", h.heat), 0.8, 0.8, 0.8, true)
  tt:AddLine("Heat 5 earns the Ragnaros Ember Aura.", 1, 0.55, 0.2, true)
end
UD.HeatTip = heatTip
-- the Sons of Flame by Heat, from DD.SonsWave: "2 Sons of Flame at Heat 0, 3 from Heat 3 and 4 from Heat 8."
function UD.SonsLine()
  local DD, N = TCF.DD, TCF.DD.N
  local parts, last = {}, DD.SonsWave(0)
  for h = 1, N.HEAT_MAX do
    local n = DD.SonsWave(h)
    if n ~= last then parts[#parts + 1] = string.format("%d from Heat %d", n, h); last = n end
  end
  local line = string.format("%d Sons of Flame at Heat 0", DD.SonsWave(0))
  if #parts == 1 then line = line .. " and " .. parts[1]
  elseif #parts > 1 then line = line .. ", " .. table.concat(parts, ", ", 1, #parts - 1) .. " and " .. parts[#parts] end
  return line .. "."
end
local function buildHeat(v, page)
  local U = TCF.UI
  local side = page.side
  local f = CreateFrame("Frame", nil, side)
  -- on the "Start at" line, after its label (the title and the sign above it change length; full and
  -- compact both leave room there): placed by refreshHeat for the layout
  f:SetSize(112, 22); f:SetPoint("TOPLEFT", side, "TOPLEFT", 84, -107)
  local ic = f:CreateTexture(nil, "ARTWORK"); ic:SetSize(18, 18); ic:SetPoint("LEFT", 0, 0)
  ic:SetTexture(TCF.Icon("Spell_Fire_Incinerate")); ic:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  f.text = U.Text(f, "GameFontNormalSmall", "", "LEFT"); f.text:SetPoint("LEFT", ic, "RIGHT", 4, 0)
  f.text:SetTextColor(1, 0.55, 0.2)
  local function step(dn)
    local h = TCF:DeepdelveHeat()
    TCF:DeepdelveSetHeat(h.play + dn)
    TCF:PlaySound("click")
    UD.RefreshHub()
  end
  f.down = U.Button(f, "-", 20, 20, function() step(-1) end); f.down:SetPoint("RIGHT", f, "RIGHT", -22, 0)
  f.up = U.Button(f, "+", 20, 20, function() step(1) end); f.up:SetPoint("RIGHT", f, "RIGHT", 0, 0)
  f:EnableMouse(true)
  U.Tip(f, heatTip)
  U.Tip(f.down, heatTip); U.Tip(f.up, heatTip)
  f:Hide()
  page.heat = f
end
local function refreshHeat(v, page)
  local f = page.heat
  if not f then return end
  local h = TCF:DeepdelveHeat()
  if h.heat <= 0 then f:Hide(); return end
  f:ClearAllPoints()
  if v.hubCompact then f:SetPoint("TOPLEFT", page.side, "TOPLEFT", floor((UD.SURF_W or 600) / 2) + 84, -9)
  else f:SetPoint("TOPLEFT", page.side, "TOPLEFT", 84, -107) end
  setText(f.text, string.format("Heat %d", h.play))
  if f.down.SetEnabled then f.down:SetEnabled(h.play > 0); f.up:SetEnabled(h.play < h.heat) end
  f:Show()
end
for _, tab in ipairs(UD.HUB_TABS or {}) do
  if tab.key == "dive" and not tab.ragHeat then
    tab.ragHeat = true
    local build, refresh = tab.build, tab.refresh
    tab.build = function(v, page) build(v, page); buildHeat(v, page) end
    tab.refresh = function(v, page) refresh(v, page); refreshHeat(v, page) end
  end
end

---------------------------------------------------------------- the Records tab and the Dive Report
local recordLines = UD.RecordLines
function UD.RecordLines(box)
  local out = recordLines(box)
  if box == "records" then
    local st = TCF:DeepdelveState()
    if (st.ragClears or 0) > 0 or (st.heat or 0) > 0 then
      out[2] = { "Firelord's Heat", string.format("%d, %d %s", st.heat or 0, st.ragClears or 0, (st.ragClears or 0) == 1 and "finale" or "finales") }
    end
  end
  return out
end
-- the chamber's line in the Dive Report (first, it is the dive's big moment)
function UD.RagHomeLine(rep)
  local rg = rep and rep.rag
  if not rg then return nil end
  local n = rg.shards or 0
  local shards = string.format("%d Sulfuron %s", n, n == 1 and "Shard" or "Shards")
  if rg.cleared then
    local line = "Ragnaros's chamber: " .. shards .. " and +25% on the haul"
    if rg.heatUp then line = line .. string.format(". Firelord's Heat %d", rg.heatUp) end
    return line
  end
  return "Ragnaros's chamber: " .. shards .. ", no chamber bonus"
end
local homeLines = UD.HomeLines
if homeLines then
  function UD.HomeLines(rep)
    local out = homeLines(rep)
    local line = UD.RagHomeLine(rep)
    if not line then return out end
    if #out < (UD.REPORT_LINES or 3) then table.insert(out, 1, line); return out end
    -- every line is used: join one with room, else it takes the last line's place (the least of them)
    for i, l in ipairs(out) do
      if UD.TextLen(l) + 2 + UD.TextLen(line) <= (UD.REPORT_CHARS or 76) then out[i] = l .. ". " .. line; return out end
    end
    out[#out] = line
    return out
  end
end
