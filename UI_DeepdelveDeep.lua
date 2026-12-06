-- TapCatForever: Deepdelve's deep halls on screen (1.8.0, milestone M7). DeepdelveDeep.lua decides everything;
-- this file only draws it and reads its events:
--   the Demolitionists' charges (a powder keg with a fizzing fuse), the Lava Elementals' fire trail, the
--   burning Runes of the Firelord (a glow that beats faster as their 20 s run out, with the seconds left),
--   the heat haze at the playfield's edges in the Magma Halls and the Molten Core (it thickens toward the
--   next paw) with a flame and the seconds to the next paw on the stamina row (side panel and compact HUD),
--   the cat swaying on Dark Iron Ale, the Aqual
--   Quintessence button in the kit row, and the floats, particles and shakes of every new event.
-- Everything in the mine rides on v.gridFx from small pools made once with the playfield.
local ADDON, TCF = ...
local floor, min, max, sin, abs = math.floor, math.min, math.max, math.sin, math.abs

TCF.UI = TCF.UI or {}
local UD = TCF.UI.DD or {}
TCF.UI.DD = UD

local CELL, COLS, SROWS = 40, 16, 12
local CHARGES_N, FLAMES_N, RUNES_N = 4, 12, 3
local GOLDC, GREY, FIREC, WATERC = { 1, 0.85, 0.3 }, { 0.8, 0.8, 0.8 }, { 1, 0.6, 0.25 }, { 0.5, 0.8, 1 }
local function fmt(n) return TCF.Commas(floor((n or 0) + 0.5)) end
local function sound(kind) if UD.Sound then UD.Sound(kind) end end
local function shake(kind, secs) if UD.Kick then UD.Kick(UD.SHAKE[kind], secs) end end

UD.AQUAL_ICON = "INV_Potion_19"
UD.ALE_ICON = "INV_Drink_05"

---------------------------------------------------------------- the pools (made once, with the playfield)
function UD.BuildDeepWorld(v)
  local fx, ART = v.gridFx, UD.ART
  local tcCharge = UD.MobTC(TCF.DD.MOB_ART.charge)
  local tcFlame = UD.MobTC(TCF.DD.MOB_ART.flame)
  v.chargeTex = {}
  for i = 1, CHARGES_N do
    local t = fx:CreateTexture(nil, "ARTWORK", nil, 3); t:SetTexture(ART .. "creatures")
    t:SetTexCoord(tcCharge[1], tcCharge[2], tcCharge[3], tcCharge[4]); t:SetSize(34, 34); t:Hide()
    v.chargeTex[i] = t
  end
  v.flameTex = {}
  for i = 1, FLAMES_N do
    local t = fx:CreateTexture(nil, "ARTWORK", nil, 1); t:SetTexture(ART .. "creatures")
    t:SetTexCoord(tcFlame[1], tcFlame[2], tcFlame[3], tcFlame[4]); t:SetSize(CELL, CELL); t:Hide()
    if t.SetBlendMode then t:SetBlendMode("ADD") end
    v.flameTex[i] = t
  end
  v.runeGlow, v.runeText = {}, {}
  for i = 1, RUNES_N do
    local g = fx:CreateTexture(nil, "ARTWORK", nil, 5); g:SetTexture(TCF.UI.PG.ART .. "glow"); g:SetSize(70, 70); g:Hide()
    if g.SetBlendMode then g:SetBlendMode("ADD") end
    g:SetVertexColor(1, 0.55, 0.15)
    v.runeGlow[i] = g
    local fs = fx:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge"); fs:SetTextColor(1, 0.9, 0.5); fs:Hide()
    v.runeText[i] = fs
  end
  -- the heat haze: four soft red strips on the playfield's edges
  local field = v.field
  v.haze = {}
  for i = 1, 4 do
    local t = field:CreateTexture(nil, "OVERLAY", nil, 6); t:SetTexture(TCF.UI.PG.ART .. "glow")
    if t.SetBlendMode then t:SetBlendMode("ADD") end
    t:SetVertexColor(1, 0.3, 0.1); t:SetAlpha(0); t:Hide()
    v.haze[i] = t
  end
  local H = v.haze
  H[1]:SetPoint("TOPLEFT", field, "TOPLEFT", -60, 40); H[1]:SetPoint("BOTTOMLEFT", field, "BOTTOMLEFT", -60, -40); H[1]:SetWidth(120)
  H[2]:SetPoint("TOPRIGHT", field, "TOPRIGHT", 60, 40); H[2]:SetPoint("BOTTOMRIGHT", field, "BOTTOMRIGHT", 60, -40); H[2]:SetWidth(120)
  H[3]:SetPoint("TOPLEFT", field, "TOPLEFT", -40, 50); H[3]:SetPoint("TOPRIGHT", field, "TOPRIGHT", 40, 50); H[3]:SetHeight(100)
  H[4]:SetPoint("BOTTOMLEFT", field, "BOTTOMLEFT", -40, -50); H[4]:SetPoint("BOTTOMRIGHT", field, "BOTTOMRIGHT", 40, -50); H[4]:SetHeight(100)
end

function UD.ClearDeepWorld(v)
  if not v.chargeTex then return end
  for _, t in ipairs(v.chargeTex) do t:Hide() end
  for _, t in ipairs(v.flameTex) do t:Hide() end
  for i = 1, RUNES_N do v.runeGlow[i]:Hide(); v.runeText[i]:Hide() end
  for _, t in ipairs(v.haze) do t:Hide(); t.on = false end
  v.hazeA, v.chargeT = nil, 0
end

---------------------------------------------------------------- one rendered frame
local SHOW = { lit = 1, dim = 0.55, seen = 0.3 }
local O_FUSE = { power = 0.5 }
-- a row on screen (file scope: no new closure each frame)
local function onScreen(r, base) return r - base >= -1 and r - base <= SROWS end
function UD.RenderDeepWorld(d, e, base)
  local v = UD.v
  if not v.chargeTex or not d.charges then return end
  local grid, t = v.grid, v.t or 0
  -- charges, fizzing
  local k = 0
  v.chargeT = (v.chargeT or 0) - e
  local spark = v.chargeT <= 0
  if spark then v.chargeT = 0.09 end
  for _, ch in ipairs(d.charges) do
    if k < CHARGES_N and onScreen(ch.r, base) then
      local a = SHOW[d:LightAt(ch.r, ch.c)]
      if a then
        k = k + 1
        local tex = v.chargeTex[k]
        local x, y = ch.c * CELL + CELL / 2, (ch.r + 1 - base) * CELL
        local pulse = 1 + 0.12 * abs(sin(t * (6 + 12 * (1 - ch.t / max(0.1, ch.fuse)))))
        tex:SetSize(34 * pulse, 34 * pulse)
        tex:ClearAllPoints(); tex:SetPoint("BOTTOM", grid, "TOPLEFT", x, -y + 1)
        tex:SetAlpha(a); tex:Show()
        if spark and a >= 1 then v.P:Emit(x + 8, (ch.r - base) * CELL + 10, 1, "sparks", O_FUSE) end
      end
    end
  end
  for i = k + 1, CHARGES_N do v.chargeTex[i]:Hide() end
  -- the fire trail
  k = 0
  for i, until_ in pairs(d.trail or {}) do
    local r, c = floor(i / COLS), i % COLS
    if k < FLAMES_N and until_ > d.t and onScreen(r, base) then
      local a = SHOW[d:LightAt(r, c)]
      if a then
        k = k + 1
        local tex = v.flameTex[k]
        local left = min(1, (until_ - d.t) / 1)
        tex:ClearAllPoints(); tex:SetPoint("BOTTOM", grid, "TOPLEFT", c * CELL + CELL / 2, -(r + 1 - base) * CELL)
        tex:SetHeight(CELL * (0.75 + 0.15 * sin(t * 14 + i)))
        tex:SetAlpha(a * left * (0.75 + 0.25 * sin(t * 9 + i))); tex:Show()
      end
    end
  end
  for i = k + 1, FLAMES_N do v.flameTex[i]:Hide() end
  -- burning runes: the glow beats faster as their time runs out, and shows the seconds left
  k = 0
  local N = TCF.DD.N
  for _, p in ipairs(d.runes or {}) do
    if k < RUNES_N and p.found and not p.state and onScreen(p.r, base) then
      k = k + 1
      local left = max(0, N.RUNE_SECS - (d.t - p.found))
      local x, y = p.c * CELL + CELL / 2, -(p.r - base) * CELL - CELL / 2
      local g = v.runeGlow[k]
      local speed = 3 + 9 * (1 - left / N.RUNE_SECS)
      g:ClearAllPoints(); g:SetPoint("CENTER", grid, "TOPLEFT", x, y)
      g:SetAlpha(0.35 + 0.35 * (0.5 + 0.5 * sin(t * speed))); g:Show()
      local fs = v.runeText[k]
      local txt = tostring(math.ceil(left))
      if fs.cache ~= txt then fs.cache = txt; fs:SetText(txt) end
      if left < 6 then fs:SetTextColor(1, 0.4, 0.3) else fs:SetTextColor(1, 0.9, 0.5) end
      fs:ClearAllPoints(); fs:SetPoint("BOTTOM", grid, "TOPLEFT", x, y + CELL / 2 + 2); fs:Show()
    end
  end
  for i = k + 1, RUNES_N do v.runeGlow[i]:Hide(); v.runeText[i]:Hide() end
  -- the heat haze: on while the heat costs paws, thicker toward the next one
  local hot, secs = false, nil
  if d.HeatInfo and not d.done then hot, secs = d:HeatInfo() end
  local want = 0
  if hot then want = 0.25 + 0.45 * (1 - (secs or N.HEAT) / N.HEAT) + 0.08 * sin(t * 2.5) end
  v.hazeA = (v.hazeA or 0) + (want - (v.hazeA or 0)) * min(1, e * 4)
  local show = v.hazeA > 0.02
  for _, h in ipairs(v.haze) do
    if show then h:SetAlpha(v.hazeA) end
    if h.on ~= show then h.on = show; h:SetShown(show) end
  end
  -- the flame on the stamina row beats faster toward the next paw (its text is set by the panel refresh)
  local beat = hot and (2.5 + 7 * (1 - (secs or N.HEAT) / N.HEAT)) or 0
  for _, f in ipairs(v.heatRows or {}) do
    if f.hot and f:IsShown() then f.icon:SetAlpha(0.7 + 0.3 * sin(t * beat)) end
  end
end

---------------------------------------------------------------- hooks into the scene
local buildWorld = UD.BuildWorld
function UD.BuildWorld(v)
  if buildWorld then buildWorld(v) end
  UD.BuildDeepWorld(v)
end
local clearWorld = UD.ClearWorld
function UD.ClearWorld(v)
  if clearWorld then clearWorld(v) end
  UD.ClearDeepWorld(v)
end
local renderWorld = UD.RenderWorld
function UD.RenderWorld(d, e, base)
  if renderWorld then renderWorld(d, e, base) end
  UD.RenderDeepWorld(d, e, base)
end
-- Dark Iron Ale: the cat sways
local renderCat = UD.RenderCat
function UD.RenderCat(d, e, rowF, colF, base)
  renderCat(d, e, rowF, colF, base)
  if (d.aleT or 0) > 0 and not d.done then
    local v = UD.v
    local x = colF * CELL + CELL / 2 + sin((v.t or 0) * 3.2) * 3
    local yb = (rowF + 1 - base) * CELL + 4 - (v.liftY or 0)
    v.catHolder:ClearAllPoints(); v.catHolder:SetPoint("BOTTOM", v.grid, "TOPLEFT", x, -yb)
  end
end

---------------------------------------------------------------- heat on the stamina row
-- In the Magma Halls and the Molten Core without enough Fire Ward, a flame sits after the paws with the
-- seconds to the next paw (red in the last 5). On a cool cell it goes pale and shows no count: the count
-- starts again when the cat leaves it. The paws close up a little while it shows, so 6 paws still fit.
-- The rows are made once with the panel and the HUD; a refresh only moves and sets what changed.
UD.HEAT_ICON = "Spell_Fire_Fire"
local HEAT_ROW = {
  side = { y = -108, step = 25, hotStep = 20, size = 22, icon = 18 },
  hud = { x = 500, y = -2, step = 22, hotStep = 18, size = 18, hotSize = 16, icon = 16 },
}
HEAT_ROW.side.x = (UD.PANEL_CX or 42) - 2
UD.HEAT_ROW = HEAT_ROW

local function heatRow(v, parent, L)
  local f = CreateFrame("Frame", nil, parent)
  f:SetSize(L.icon + 22, L.icon + 2)
  f:EnableMouse(true)
  if UD.Level then UD.Level(f, parent, 3) end
  TCF.UI.Tip(f, function(tt) UD.HeatRowTip(tt) end)
  local ic = f:CreateTexture(nil, "ARTWORK"); ic:SetSize(L.icon, L.icon); ic:SetPoint("LEFT", f, "LEFT", 0, 0)
  ic:SetTexture(TCF.Icon(UD.HEAT_ICON)); ic:SetTexCoord(0.08, 0.92, 0.08, 0.92)
  local fs = f:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall"); fs:SetPoint("LEFT", ic, "RIGHT", 2, 0)
  f.icon, f.text, f.L = ic, fs, L
  f:Hide()
  v.heatRows = v.heatRows or {}
  v.heatRows[#v.heatRows + 1] = f
  return f
end

-- the paws and the flame for one row (the paw textures, how many show, the heat state)
local function layHeat(row, f, n, state, secs)
  local L = f.L
  local on = state ~= nil
  local step = on and L.hotStep or L.step
  local size = on and (L.hotSize or L.size) or L.size
  if f.step ~= step or f.size ~= size then
    f.step, f.size = step, size
    for i, tex in ipairs(row) do
      tex:ClearAllPoints(); tex:SetPoint("TOPLEFT", L.x + (i - 1) * step, L.y - (L.size - size) / 2)
      tex:SetSize(size, size)
    end
  end
  if not on then
    if f:IsShown() then f:Hide() end
    f.state, f.hot = nil, false
    return
  end
  if f.n ~= n or not f:IsShown() then
    f.n = n
    f:ClearAllPoints(); f:SetPoint("LEFT", f:GetParent(), "TOPLEFT", L.x + (n - 1) * step + size + 4, L.y - L.size / 2)
    f:Show()
  end
  if f.state ~= state then
    f.state, f.hot = state, state == "hot"
    if f.icon.SetDesaturated then f.icon:SetDesaturated(state ~= "hot") end
    if state == "hot" then f.icon:SetVertexColor(1, 1, 1) else f.icon:SetVertexColor(0.6, 0.85, 1); f.icon:SetAlpha(0.7) end
  end
  local txt = state == "hot" and tostring(math.ceil(secs or 0)) or ""
  if f.txt ~= txt then
    f.txt = txt
    f.text:SetText(txt)
    if state == "hot" and (secs or 0) <= 5 then f.text:SetTextColor(1, 0.4, 0.3) else f.text:SetTextColor(1, 0.85, 0.5) end
  end
end

-- "hot" (the count runs), "cool" (on a cool cell, the count waits) or nil (no heat, or the Fire Ward holds it off)
function UD.HeatRowState(d)
  if not (d and d.HeatInfo) or d.done then return nil end
  local hot, secs, need = d:HeatInfo()
  if hot then return "hot", secs end
  if need and (d.lo.ward or 0) < need then return "cool" end
  return nil
end

function UD.HeatRowTip(tt)
  local DD = TCF.DD
  local v = UD.v
  local d = v and v.d
  if not d then return end
  local bi = DD.BiomeIndex(d.cat.r)
  local need = DD.HeatWard(bi)
  tt:AddLine("Heat", 1, 0.82, 0)
  if not need then return end
  tt:AddLine(string.format("It is hot down here in %s. Every %d seconds your cat spends here costs a paw, unless its Fire Ward Charm is level %d or more.",
    (DD.BIOMES[bi].name:gsub("^The ", "the ")), DD.N.HEAT, need), 1, 1, 1, true)
  tt:AddLine("Standing in water, or next to water or Obsidian, cools your cat down: the count stops there and starts again from the top when it leaves.",
    0.8, 0.8, 0.8, true)
  local state, secs = UD.HeatRowState(d)
  if state == "hot" then
    tt:AddLine(string.format("%d s to the next paw.", math.ceil(secs or 0)), 1, 0.5, 0.35, true)
  elseif state == "cool" then
    tt:AddLine("Your cat is on a cool cell right now.", 0.6, 0.85, 1, true)
  end
  tt:AddLine("Buy Fire Ward Charm levels on the Upgrades tab.", 0.7, 0.9, 0.7, true)
end

local buildPanelH = UD.BuildPanel
function UD.BuildPanel(v)
  local p = buildPanelH(v)
  if p and p.paws then p.heat = heatRow(v, p, HEAT_ROW.side) end
  return p
end
local buildHUDH = UD.BuildHUD
function UD.BuildHUD(v)
  local h = buildHUDH(v)
  if h and h.paws then h.heat = heatRow(v, h, HEAT_ROW.hud) end
  return h
end
local function refreshHeat(holder, d, info)
  if not (holder and holder.heat) then return end
  local state, secs = UD.HeatRowState(d)
  layHeat(holder.paws, holder.heat, math.min(info.pawsMax or 0, #holder.paws), state, secs)
end
local refreshSideH = UD.RefreshSide
function UD.RefreshSide(v, d, info, t, bounce)
  refreshSideH(v, d, info, t, bounce)
  refreshHeat(v.panel, d, info)
end
local refreshHUDH = UD.RefreshHUD
function UD.RefreshHUD(v, d, info, t, bounce)
  refreshHUDH(v, d, info, t, bounce)
  refreshHeat(v.hudBar, d, info)
end

-- the kit row's Aqual Quintessence button (shown while the dive has a charge)
local more = UD.MoreDiveTools
function UD.MoreDiveTools(d, into)
  if more then more(d, into) end
  -- a Demolitionist's powder for a cat with no Blasting Powder of its own
  if (d.lo.bombs or 0) <= 0 and (d.bombs or 0) > 0 then table.insert(into, 1, "bomb") end
  if (d.aqual or 0) > 0 then into[#into + 1] = "aqual" end
end
local toolIcon, toolLeft, useTool, diveToolTip = UD.ToolIcon, UD.ToolLeft, UD.UseTool, UD.DiveToolTip
function UD.ToolIcon(d, key)
  if key == "aqual" then return UD.AQUAL_ICON end
  return toolIcon(d, key)
end
function UD.ToolLeft(d, key)
  if key == "aqual" then return d and d.aqual or 0 end
  return toolLeft(d, key)
end
function UD.UseTool(key)
  if key == "aqual" then
    local v = UD.v
    local d = v and v.d
    if not d or d.done or v.ending then return false end
    local ok = d:Arm("aqual") ~= nil
    if d.events and #d.events > 0 then UD.HandleEvents(d:PopEvents()) end
    if UD.RefreshKit then UD.RefreshKit(v) end
    return ok
  end
  return useTool(key)
end
function UD.DiveToolTip(tt, key)
  if key == "aqual" then
    tt:AddLine("Aqual Quintessence", 1, 0.82, 0)
    tt:AddLine(string.format("Duke Hydraxis's gift. Click it, then a burning Rune of the Firelord up to %d cells from your cat to douse it before it erupts. One a dive.",
      TCF.DD.N.AQUAL_REACH), 1, 1, 1, true)
    tt:AddLine("Water from a dripping pocket next to a rune douses it too.", 0.8, 0.8, 0.8, true)
    return
  end
  return diveToolTip(tt, key)
end
local hintLine = UD.HintLine
function UD.HintLine(d)
  if d and not d.done and d.tool == "aqual" then
    return string.format("Click a burning rune up to %d cells from your cat to douse it. Click the button again to put it away.", TCF.DD.N.AQUAL_REACH)
  end
  return hintLine(d)
end

---------------------------------------------------------------- the events
local ON = UD.ON or {}
UD.ON = ON
local arm = ON.arm
ON.arm = function(v, d, ev)
  if ev.tool == "aqual" then UD.Float("Click a burning rune to douse it", d.cat.r, d.cat.c, WATERC) end
  if arm then arm(v, d, ev) end
end
local kitEmpty = ON.kitEmpty
ON.kitEmpty = function(v, d, ev)
  if ev.tool == "aqual" then UD.Float("No Aqual Quintessence left", d.cat.r, d.cat.c, GREY); return end
  if kitEmpty then kitEmpty(v, d, ev) end
end
ON.noDouse = function(v, d, ev)
  UD.Float(ev.why == "far" and "Too far from your cat" or "Only a burning rune can be doused", d.cat.r, d.cat.c, GREY)
  if UD.RefreshKit then UD.RefreshKit(v) end
end
ON.runeFound = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 10, "embers", { power = 1.4 })
  UD.Float(string.format("A Rune of the Firelord. Douse it within %d s", ev.secs or 20), ev.r, ev.c, FIREC, true)
  v.cat:SetFaceFor("focus", 1.5)
end
ON.runeDoused = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 10, "steam", { power = 1.2 })
  v.P:Emit(x, y, 10, "sparkle", { color = { 0.6, 0.85, 1 } })
  v.P:Emit(x, y, 1, "ring", { color = { 0.5, 0.8, 1 } })
  UD.Float(string.format("Doused: +%s Glimmer", fmt(ev.glim)), ev.r, ev.c, GOLDC, true)
  v.cat:SetFaceFor("sparkle", 2.5)
  v.dirty = true
  v.panelT = 0
  sound("rare")
  if UD.RefreshKit then UD.RefreshKit(v) end
end
ON.runeErupt = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 14, "embers", { power = 2.2 })
  v.P:Emit(x, y, 6, "sparks")
  UD.Float("The rune erupts", ev.r, ev.c, FIREC, true)
  shake("medium", 0.35)
  v.dirty = true
end
ON.plant = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 6, "sparks")
  UD.Float("A charge. Stand clear", ev.r, ev.c, FIREC, true)
end
ON.surgeGlow = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 8, "embers", { power = 1 })
end
ON.surge = function(v, d, ev) shake("small", 0.2) end
ON.surgeStop = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x + (ev.mob and ev.mob.face or 1) * 16, y, 6, "dust", { color = { 0.6, 0.3, 0.2 } })
end
ON.giantWake = function(v, d, ev)
  UD.Float("The Molten Giant wakes", ev.r, ev.c, FIREC, true)
  v.cat:SetFaceFor("focus", 1.2)
end
ON.stomp = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y + 16, 12, "dust", { color = { 0.5, 0.3, 0.25 }, power = 1.6 })
  v.P:Emit(x, y + 16, 1, "ring", { color = { 1, 0.6, 0.3 } })
  shake("large", 0.45)
end
ON.powder = function(v, d, ev)
  UD.Float(string.format("Dense Blasting Powder: +%d %s", ev.n or 1, (ev.n or 1) == 1 and "charge" or "charges"), d.cat.r, d.cat.c, GOLDC, true)
  v.kitDive = false   -- the row is set up again: a cat with no powder of its own gets the button now
  if UD.RefreshKit then UD.RefreshKit(v) end
end
ON.rubble = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 10, "chips", { color = { 0.45, 0.15, 0.1 }, spread = 2 * math.pi })
  local def = TCF.DD.BLOCKS[ev.block] or {}
  UD.Float(string.format("%d %s in the rubble", ev.n or 0, def.name or "ore"), ev.r, ev.c, { 0.5, 0.85, 1 }, true)
  v.dirty = true
end
ON.swell = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 8, "embers", { power = 0.8 })
  UD.Float("It swells", ev.r, ev.c, FIREC)
end
ON.hydraxis = function(v, d, ev)
  v.B:Play("Aqual Quintessence", "Duke Hydraxis's messenger finds your cat: one charge a dive to douse the Firelord's runes.", WATERC)
  local x, y = UD.CellXY(d.cat.r, d.cat.c)
  v.P:Emit(x, y, 12, "drops", { color = WATERC })
  v.cat:SetFaceFor("sparkle", 2.5)
  sound("rare")
  v.kitDive = false   -- the row is set up again with the Aqual Quintessence's button
  if UD.RefreshKit then UD.RefreshKit(v) end
end
ON.ale = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 10, "steam", { color = { 1, 0.95, 0.8 } })
  UD.Float(string.format("Dark Iron Ale: faster swings for %d s", ev.secs or 20), d.cat.r, d.cat.c, GOLDC, true)
  v.cat:SetFaceFor("happy", 2)
  sound("loot")
end
