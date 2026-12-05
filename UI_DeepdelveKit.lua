-- TapCatForever: Deepdelve's Dive Kit and the other M4 dive extras on screen (1.8.0, milestone M4).
-- DeepdelveKit.lua and DeepdelveRewards.lua decide everything; this file only draws them:
--   the Hub's Dive Kit bar (the Dive tab, over the top of the surface picture): the tools to pack into
--     the kit's slots, the passives the cat already has, and, for a cat that isn't a miner, the
--     "Sell spare ore" setting
--   in a dive: the kit buttons (Blasting Powder, lamps, bandages, a packed lunch, the Fishing Hook) in the side panel and
--     in the compact HUD, the Ghost Mushroom Lamps, lit fuses and Ore Sense blips in the mine, the
--     Gnomish Depth Gauge's tells past the light, the rare node glint, and the floats of every new event
--   the Dive Report's rewards lines: Trade Gold, TapCoins, rare finds and the ore in the Bag
-- Everything in the mine rides on v.gridFx from small pools made once with the playfield.
local ADDON, TCF = ...
local floor, min, max, sin, abs, sqrt = math.floor, math.min, math.max, math.sin, math.abs, math.sqrt

TCF.UI = TCF.UI or {}
local UD = TCF.UI.DD or {}
TCF.UI.DD = UD

local CELL, COLS, SROWS = 40, 16, 12
local LAMPS_N, FUSES_N, BLIPS_N = 6, 6, 16
local GOLDC, GREY, GREEN, RED = { 1, 0.85, 0.3 }, { 0.8, 0.8, 0.8 }, { 0.55, 1, 0.55 }, { 1, 0.45, 0.4 }
local LAMPC, RAREC = { 0.65, 0.9, 1 }, { 1, 0.5, 1 }

local function fmt(n) return TCF.Commas(floor((n or 0) + 0.5)) end
local function setText(fs, t) if fs.cache ~= t then fs.cache = t; fs:SetText(t) end end
local function level(f, parent, plus) if UD.Level then UD.Level(f, parent, plus) end end
local function icon(name) return TCF.Icon(name or "INV_Misc_QuestionMark") end
local function sound(kind) if UD.Sound then UD.Sound(kind) elseif TCF.PlaySound then TCF:PlaySound(kind) end end

UD.BOMB_ICON = "INV_Misc_Bomb_08"
UD.HOOK_ICON = "INV_Fishingpole_02"
-- what the cat needs before a tool can go in the kit
UD.KIT_LOCK = {
  lamp = "Learn Herbalism to make Ghost Mushroom Lamps.",
  bandage = "Learn First Aid to pack Field Bandages.",
  lunch = "Learn Cooking to pack a lunch.",
  blackmouth = "Learn Fishing to bring Blackmouth Lantern Oil.",
  elixir = "Learn Herbalism to bring a Fortitude Elixir.",
}
UD.PASSIVE_NEEDS = { rope = "A Skinning cat's tool.", wick = "A Tailoring cat's tool.", hook = "Learn Fishing to use it.",
                     prospector = "A Mining cat's tool." }

---------------------------------------------------------------- the Hub: the Dive Kit bar
UD.KIT_BAR_H = 46
UD.KIT_TOOL_W = 36                -- a tool's button on the bar (2 px apart, the passives after them)
function UD.BuildKitBar(v, page)
  local U = TCF.UI
  local DD = TCF.DD
  local bar = CreateFrame("Frame", nil, page)
  bar:SetSize(UD.SURF_W, UD.KIT_BAR_H); bar:SetPoint("TOPLEFT", page.pic, "TOPLEFT", 0, 0)
  level(bar, page.pic, 14)
  page.kitBar = bar
  local bg = bar:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0.07, 0.05, 0.035, 0.82)
  local line = bar:CreateTexture(nil, "BORDER"); line:SetPoint("BOTTOMLEFT"); line:SetPoint("BOTTOMRIGHT"); line:SetHeight(2)
  line:SetColorTexture(0.42, 0.28, 0.16, 1)
  local title = U.Text(bar, "GameFontNormal", "Dive Kit", "LEFT"); title:SetPoint("TOPLEFT", 8, -6)
  bar.slotsT = U.Text(bar, "GameFontDisableSmall", "", "LEFT"); bar.slotsT:SetPoint("TOPLEFT", 8, -24); bar.slotsT:SetWidth(84)
  local tHover = CreateFrame("Frame", nil, bar); tHover:SetSize(86, 40); tHover:SetPoint("TOPLEFT", 4, -2); tHover:EnableMouse(true)
  U.Tip(tHover, function(tt) UD.KitTip(tt) end)
  -- the slot tools: click to pack or unpack, right-click the bandages for auto
  bar.tools = {}
  for i, t in ipairs(DD.KIT_TOOLS) do
    local b = CreateFrame("Button", nil, bar)
    b:SetSize(UD.KIT_TOOL_W, UD.KIT_TOOL_W); b:SetPoint("TOPLEFT", 94 + (i - 1) * (UD.KIT_TOOL_W + 2), -5)
    if b.RegisterForClicks then b:RegisterForClicks("LeftButtonUp", "RightButtonUp") end
    local edge = b:CreateTexture(nil, "BACKGROUND"); edge:SetAllPoints(); edge:SetColorTexture(1, 0.78, 0.3, 1); edge:Hide()
    local well = b:CreateTexture(nil, "BORDER"); well:SetPoint("TOPLEFT", 2, -2); well:SetPoint("BOTTOMRIGHT", -2, 2)
    well:SetColorTexture(0.12, 0.08, 0.05, 1)
    local ic = b:CreateTexture(nil, "ARTWORK"); ic:SetPoint("TOPLEFT", 3, -3); ic:SetPoint("BOTTOMRIGHT", -3, 3)
    ic:SetTexture(icon(t.icon)); ic:SetTexCoord(0.08, 0.92, 0.08, 0.92)
    local n = U.Text(b, "NumberFontNormalSmall", "", "RIGHT"); n:SetPoint("BOTTOMRIGHT", -2, 3)
    local auto = U.Text(b, "GameFontNormalSmall", "", "LEFT"); auto:SetPoint("TOPLEFT", 3, -2)
    b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    b.key, b.edge, b.icon, b.n, b.auto = t.key, edge, ic, n, auto
    b:SetScript("OnClick", function(self, button) UD.KitClick(self.key, button) end)
    U.Tip(b, function(tt) UD.KitToolTip(tt, t.key) end)
    bar.tools[i] = b
  end
  -- the passives the cat has (no slot)
  bar.passives = {}
  for i, p in ipairs(DD.KIT_PASSIVES) do
    local f = CreateFrame("Frame", nil, bar)
    f:SetSize(26, 26); f:SetPoint("TOPLEFT", 98 + #DD.KIT_TOOLS * (UD.KIT_TOOL_W + 2) + (i - 1) * 28, -10)
    local ic = f:CreateTexture(nil, "ARTWORK"); ic:SetAllPoints(); ic:SetTexture(icon(p.icon)); ic:SetTexCoord(0.08, 0.92, 0.08, 0.92)
    f.icon, f.key = ic, p.key
    f:EnableMouse(true)
    U.Tip(f, function(tt) UD.PassiveTip(tt, p.key) end)
    bar.passives[i] = f
  end
  -- "Sell spare ore" (a cat that isn't a miner)
  local sell = CreateFrame("Button", nil, bar)
  sell:SetSize(150, 36); sell:SetPoint("TOPLEFT", 440, -5)
  local box = sell:CreateTexture(nil, "ARTWORK"); box:SetSize(22, 22); box:SetPoint("LEFT", 0, 0)
  box:SetTexture("Interface\\Buttons\\UI-CheckBox-Up")
  local tick = sell:CreateTexture(nil, "OVERLAY"); tick:SetSize(22, 22); tick:SetPoint("LEFT", 0, 0)
  tick:SetTexture("Interface\\Buttons\\UI-CheckBox-Check")
  local st = U.Text(sell, "GameFontHighlightSmall", "Sell spare ore", "LEFT"); st:SetPoint("LEFT", box, "RIGHT", 4, 0); st:SetWidth(120)
  sell.tick = tick
  sell:SetScript("OnClick", function()
    TCF:DeepdelveSetSellOre(not TCF:DeepdelveSellsOre())
    TCF:PlaySound("click")
    UD.RefreshKitBar(UD.v, page)
  end)
  U.Tip(sell, function(tt) UD.SellTip(tt) end)
  bar.sell = sell
  return bar
end

function UD.KitClick(key, button)
  local v = UD.v
  if button == "RightButton" then
    if key == "bandage" then TCF:DeepdelveToggleAuto("bandage"); TCF:PlaySound("click") end
  elseif TCF:DeepdelveToggleKit(key) then
    TCF:PlaySound("click")
  end
  if v and v.hubPages and v.hubPages.dive then
    UD.RefreshKitBar(v, v.hubPages.dive)
    if UD.RefreshOilLine then UD.RefreshOilLine(v.hubPages.dive) end
  end
end

function UD.RefreshKitBar(v, page)
  local bar = page and page.kitBar
  if not bar then return end
  local packed, slots = TCF:DeepdelvePacked()
  local on = {}
  for _, k in ipairs(packed) do on[k] = true end
  setText(bar.slotsT, string.format("%d of %d slots", #packed, slots))
  local st = TCF:DeepdelveState()
  for _, b in ipairs(bar.tools) do
    local info = TCF:DeepdelveKitTool(b.key)
    local learned = info and info.learned
    local sig = tostring(learned) .. (on[b.key] and "p" or "-") .. (info and info.uses or 0) .. tostring(info and info.icon)
    if b.sig ~= sig then
      b.sig = sig
      b.edge:SetShown(on[b.key] and true or false)
      b.icon:SetDesaturated(not learned)
      b.icon:SetAlpha(learned and ((info.uses or 0) > 0 and 1 or 0.55) or 0.3)
      if info and info.icon then b.icon:SetTexture(icon(info.icon)) else b.icon:SetTexture(icon(info and info.tool.icon)) end
    end
    setText(b.n, (learned and (info.uses or 0) > 0) and tostring(info.uses) or "")
    setText(b.auto, (b.key == "bandage" and learned and st.kitAuto.bandage) and "A" or "")
  end
  for _, f in ipairs(bar.passives) do
    local has = TCF:DeepdelvePassive(f.key) and true or false
    if f.has ~= has then f.has = has; f.icon:SetDesaturated(not has); f.icon:SetAlpha(has and 1 or 0.3) end
  end
  local miner = TCF:MainProf() == "mining"
  bar.sell:SetShown(not miner)
  if not miner then bar.sell.tick:SetShown(TCF:DeepdelveSellsOre()) end
end

function UD.KitTip(tt)
  local packed, slots = TCF:DeepdelvePacked()
  tt:AddLine("Dive Kit", 1, 0.82, 0)
  tt:AddLine("Tools from your cat's other professions. Pack up to " .. slots .. " of them: they come from your cat's Bag and are used only when you use them. Passive tools need no slot.", 1, 1, 1, true)
  tt:AddLine("Every cat has 2 slots. A Mining cat has a third.", 0.8, 0.8, 0.8, true)
  if #packed == 0 then tt:AddLine("Nothing packed yet.", 0.7, 0.7, 0.7) end
end

function UD.KitToolTip(tt, key)
  local t = TCF.DD.KIT_BY_KEY[key]
  local info = TCF:DeepdelveKitTool(key)
  tt:AddLine(t.name, 1, 0.82, 0)
  tt:AddLine(t.tip, 1, 1, 1, true)
  if not info.learned then
    tt:AddLine(UD.KIT_LOCK[key] or "Your cat can't use this yet.", 1, 0.45, 0.4, true)
    return
  end
  local packed, slots = TCF:DeepdelvePacked()
  local on = false
  for _, k in ipairs(packed) do if k == key then on = true end end
  if (info.uses or 0) > 0 then
    local what = info.name or (info.key and TCF.MAT_BY_KEY and TCF.MAT_BY_KEY[info.key] and TCF.MAT_BY_KEY[info.key].name) or t.name
    tt:AddLine(string.format("Enough in your Bag for %d %s a dive (%s).", info.uses, info.uses == 1 and "use" or "uses", what), 0.6, 1, 0.6, true)
  else
    tt:AddLine("Nothing for it in your Bag right now. A packed tool with nothing to use stays empty.", 1, 0.6, 0.35, true)
  end
  if key == "bandage" then
    local auto = TCF:DeepdelveState().kitAuto.bandage
    tt:AddLine(auto and "Auto is on: a bandage fires on its own before a knockout. Right-click to turn it off."
      or "Auto is off. Right-click to turn it on.", 0.8, 0.8, 0.8, true)
  end
  if on then tt:AddLine("Packed. Click to take it out of the kit.", 0.6, 0.8, 1, true)
  elseif #packed >= slots then tt:AddLine("Every slot is full. Take a tool out first.", 1, 0.6, 0.35, true)
  else tt:AddLine(string.format("Click to pack it (%d of %d slots used).", #packed, slots), 0.6, 0.8, 1, true) end
end

function UD.PassiveTip(tt, key)
  local p
  for _, x in ipairs(TCF.DD.KIT_PASSIVES) do if x.key == key then p = x end end
  if not p then return end
  local has, extra = TCF:DeepdelvePassive(key)
  tt:AddLine(p.name, 1, 0.82, 0)
  tt:AddLine(p.tip, 1, 1, 1, true)
  tt:AddLine("Always on, no slot needed.", 0.8, 0.8, 0.8, true)
  if has then
    if key == "wick" and type(extra) == "number" then tt:AddLine(string.format("Your cat's wicks: %d%% more oil.", floor(extra * 100 + 0.5)), 0.6, 1, 0.6, true)
    elseif key == "rope" and extra then tt:AddLine("Skinning 150: 5 more ladders a dive.", 0.6, 1, 0.6, true)
    else tt:AddLine("Your cat has this.", 0.6, 1, 0.6, true) end
  else
    tt:AddLine(UD.PASSIVE_NEEDS[key] or "", 1, 0.45, 0.4, true)
  end
end

function UD.SellTip(tt)
  tt:AddLine("Sell spare ore", 1, 0.82, 0)
  tt:AddLine("Ore your cat brings home goes into its Bag. With this on, ore your cat can't craft with is sold at once for Trade Gold.", 1, 1, 1, true)
  tt:AddLine("Ore is always kept when a Mining cat on your account can use it, or when an open Weekly Commission asks for it.", 0.8, 0.8, 0.8, true)
  tt:AddLine(string.format("Up to %d ore blocks a day reach the Bag. Past that the ore is smelted into Glimmer at half its value.", TCF.DD.N.ORE_DAY), 0.8, 0.8, 0.8, true)
end

---------------------------------------------------------------- in a dive: the kit buttons
-- the buttons a dive shows, in order: Blasting Powder, then the packed lamp, bandage and lunch, then
-- the Fishing Hook (a passive, but cast from its own button so a click on water still walks)
local function diveTools(d, into)
  for k = #into, 1, -1 do into[k] = nil end
  if not d then return into end
  if (d.lo.bombs or 0) > 0 then into[#into + 1] = "bomb" end
  local kit = d.lo.kit or {}
  if (kit.lamp or 0) > 0 then into[#into + 1] = "lamp" end
  if kit.bandage then into[#into + 1] = "bandage" end
  if type(kit.lunch) == "table" and #kit.lunch > 0 then into[#into + 1] = "lunch" end
  if kit.hook then into[#into + 1] = "hook" end
  -- (other files' buttons: the treasure maps' Dowsing Sprig and Flash Powder)
  if UD.MoreDiveTools then UD.MoreDiveTools(d, into) end
  return into
end
UD.DiveTools = diveTools

function UD.ToolIcon(d, key)
  if key == "bomb" then return UD.BOMB_ICON end
  if key == "hook" then return UD.HOOK_ICON end
  local kit = d and d.lo.kit or {}
  if key == "bandage" and kit.bandage and kit.bandage.key then
    for _, b in ipairs(TCF.BANDAGES or {}) do if b[1] == kit.bandage.key then return b[3] end end
  elseif key == "lunch" and type(kit.lunch) == "table" and d then
    local left = d.kitLeft and d.kitLeft.lunch or 0
    local k = kit.lunch[#kit.lunch - left + 1] or kit.lunch[#kit.lunch]
    local r = k and TCF.COOK_BY_KEY and TCF.COOK_BY_KEY[k]
    if r then return r[3] end
  end
  local t = TCF.DD.KIT_BY_KEY[key]
  return t and t.icon or "INV_Misc_QuestionMark"
end

function UD.ToolLeft(d, key)
  if not d then return 0 end
  if key == "bomb" then return d.bombs or 0 end
  if key == "hook" then return max(0, TCF.DD.N.HOOK_PULLS - (d.hookN or 0)) end
  return d.kitLeft and d.kitLeft[key] or 0
end

-- a click on a kit button: the lamp, bombs and the hook arm (the next click on the mine places them or
-- casts), the bandage and lunch are used at once
function UD.UseTool(key)
  local v = UD.v
  local d = v and v.d
  if not d or d.done or v.ending then return false end
  local ok
  if key == "lamp" or key == "bomb" or key == "hook" then ok = d:Arm(key) ~= nil
  else ok = d:UseKit(key) end
  if v.d and v.d.events and #v.d.events > 0 then UD.HandleEvents(v.d:PopEvents()) end
  UD.RefreshKit(v)
  return ok
end

local function kitButton(parent, size, i)
  local U = TCF.UI
  local b = CreateFrame("Button", nil, parent)
  b:SetSize(size, size)
  local well = b:CreateTexture(nil, "BACKGROUND"); well:SetAllPoints(); well:SetColorTexture(0.1, 0.07, 0.05, 0.95)
  local ic = b:CreateTexture(nil, "ARTWORK"); ic:SetPoint("TOPLEFT", 1, -1); ic:SetPoint("BOTTOMRIGHT", -1, 1)
  ic:SetTexCoord(0.08, 0.92, 0.08, 0.92)
  local armed = b:CreateTexture(nil, "OVERLAY"); armed:SetAllPoints(); armed:SetColorTexture(1, 0.8, 0.3, 0.45); armed:Hide()
  local n = U.Text(b, "NumberFontNormalSmall", "", "RIGHT"); n:SetPoint("BOTTOMRIGHT", 0, 1)
  b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
  b.icon, b.armedT, b.n, b.i = ic, armed, n, i
  b:SetScript("OnClick", function(self) if self.key then UD.UseTool(self.key) end end)
  U.Tip(b, function(tt) if b.key then UD.DiveToolTip(tt, b.key) end end)
  b:Hide()
  return b
end

UD.KIT_ROW_Y = -358
UD.KIT_ROW_N = 7                  -- buttons a row can show (5 fit at the usual spacing, 7 closer together)
-- a row's button i: the side panel's (32 px apart, 23 with more than 5) and the compact HUD's (21 px apart,
-- starting further left with more than 5 so they end before Head Up)
local function placeRow(row, which, n)
  local v = UD.v
  for i, b in ipairs(row) do
    b:ClearAllPoints()
    if which == "panel" then
      b:SetPoint("TOPLEFT", v.panel, "TOPLEFT", 42 + (i - 1) * (n > 5 and 23 or 32), UD.KIT_ROW_Y)
    else
      b:SetPoint("TOPLEFT", v.hudBar, "TOPLEFT", 412 - max(0, n - 5) * 21 + (i - 1) * 21, -21)
    end
  end
end
function UD.BuildKitRow(v)
  -- the side panel: up to 7 buttons under the dive's Glimmer, above Head Up
  local p = v.panel
  -- (the clean-dive line above the row stays on one line)
  if p and p.clean and p.clean.SetWordWrap then p.clean:SetWordWrap(false) end
  if p and not p.kit then
    p.kit = {}
    for i = 1, UD.KIT_ROW_N do
      local b = kitButton(p, 22, i)
      b:SetPoint("TOPLEFT", p, "TOPLEFT", 42 + (i - 1) * 32, UD.KIT_ROW_Y)
      p.kit[i] = b
    end
  end
  -- the compact HUD: the same buttons on row 2, between the Glimmer and Head Up
  local h = v.hudBar
  if h and not h.kit then
    h.kit = {}
    for i = 1, UD.KIT_ROW_N do
      local b = kitButton(h, 18, i)
      b:SetPoint("TOPLEFT", h, "TOPLEFT", 412 + (i - 1) * 21, -21)
      h.kit[i] = b
    end
  end
end

-- which tools the dive's buttons show (on a new dive), then their counts and the armed tool (a row at a
-- time, the side panel's and the compact HUD's, with no table made: this runs 10 times a second)
local function setupRow(row, v, d)
  if not row then return end
  for i, b in ipairs(row) do
    local key = v.kitKeys[i]
    b.key, b.left, b.on = key, nil, nil
    if key then b.icon:SetTexture(icon(UD.ToolIcon(d, key))); b:Show() else b:Hide() end
  end
end
local function refreshRow(row, d)
  if not row then return end
  for _, b in ipairs(row) do
    if b.key then
      local left = UD.ToolLeft(d, b.key)
      if b.left ~= left then
        b.left = left
        setText(b.n, tostring(left))
        b.icon:SetDesaturated(left <= 0)
        if b.key == "lunch" then b.icon:SetTexture(icon(UD.ToolIcon(d, "lunch"))) end
      end
      local on = d.tool == b.key or (UD.ToolArmed and UD.ToolArmed(d, b.key)) or false
      if b.on ~= on then b.on = on; b.armedT:SetShown(on) end
    end
  end
end
function UD.RefreshKit(v)
  local d = v and v.d
  v.kitKeys = v.kitKeys or {}
  local pRow, hRow = v.panel and v.panel.kit, v.hudBar and v.hudBar.kit
  if v.kitDive ~= d then
    v.kitDive = d
    diveTools(d, v.kitKeys)
    if pRow then placeRow(pRow, "panel", #v.kitKeys) end
    if hRow then placeRow(hRow, "hud", #v.kitKeys) end
    setupRow(pRow, v, d)
    setupRow(hRow, v, d)
  end
  if not d then return end
  refreshRow(pRow, d)
  refreshRow(hRow, d)
end

function UD.DiveToolTip(tt, key)
  local v = UD.v
  local d = v and v.d
  local N = TCF.DD.N
  local left = UD.ToolLeft(d, key)
  if key == "bomb" then
    local st = TCF:DeepdelveState()
    tt:AddLine(TCF.DD.UpgradeName("powder", st.up.powder or 0), 1, 0.82, 0)
    tt:AddLine(string.format("Click here, then a cell up to %d cells from your cat: the charge goes off %.1f seconds later and breaks the rock around it. Ore and gems drop as loot. Stand clear.", N.BOMB_REACH, N.BOMB_FUSE), 1, 1, 1, true)
    tt:AddLine(string.format("%d left this dive.", left), 0.8, 0.8, 0.8)
    return
  end
  if key == "hook" then
    tt:AddLine("Fishing Hook", 1, 0.82, 0)
    tt:AddLine(string.format("Click here, then water up to %d cells from your cat to cast: a fish for your Bag or some Glimmer. Casts are %d seconds apart.",
      N.HOOK_REACH, N.HOOK_GAP), 1, 1, 1, true)
    local fishLeft = math.max(0, math.floor(tonumber(d and d.lo and d.lo.kit and d.lo.kit.hookFish) or 0) - (d and d.fishN or 0))
    tt:AddLine(string.format("Your account lands up to %d fish a day, then every cast brings Glimmer. %d fish left today.",
      N.HOOK_FISH_DAY, fishLeft), 0.8, 0.8, 0.8, true)
    tt:AddLine(string.format("%d %s left this dive.", left, left == 1 and "cast" or "casts"), 0.8, 0.8, 0.8)
    return
  end
  local t = TCF.DD.KIT_BY_KEY[key]
  tt:AddLine(t.name, 1, 0.82, 0)
  if key == "lamp" then
    tt:AddLine(string.format("Click here, then an open cell in your light: the lamp lights %d cells around it for the rest of the dive.", N.LAMP_R), 1, 1, 1, true)
  elseif key == "bandage" then
    local b = d and d.lo.kit.bandage
    tt:AddLine(string.format("Click to get back %s.", (b and (b.heal or 1) > 1) and "2 paws" or "a paw"), 1, 1, 1, true)
    if b and b.auto then tt:AddLine("Auto: one fires on its own before a knockout.", 0.6, 1, 0.6, true) end
  elseif key == "lunch" then
    tt:AddLine(string.format("Click to eat: %d more seconds of oil (%d for a fish dish) and %d%% faster swings for %d seconds.",
      N.LUNCH_OIL, N.LUNCH_FISH, floor((N.LUNCH_SWING - 1) * 100 + 0.5), N.LUNCH_T), 1, 1, 1, true)
  end
  tt:AddLine(string.format("%d left this dive.", left), 0.8, 0.8, 0.8)
end

---------------------------------------------------------------- the mine: lamps, fuses and Ore Sense blips
function UD.BuildKitWorld(v)
  local fx = v.gridFx
  if not fx or v.lampTex then return end
  local GLOW = TCF.UI.PG and TCF.UI.PG.ART and (TCF.UI.PG.ART .. "glow")
  v.lampTex = {}
  for i = 1, LAMPS_N do
    local g = fx:CreateTexture(nil, "ARTWORK", nil, 0); g:SetSize(CELL * 3, CELL * 3)
    if GLOW then g:SetTexture(GLOW) end
    if g.SetBlendMode then g:SetBlendMode("ADD") end
    g:SetVertexColor(LAMPC[1], LAMPC[2], LAMPC[3]); g:SetAlpha(0.35); g:Hide()
    local m = fx:CreateTexture(nil, "ARTWORK", nil, 3); m:SetSize(26, 26); m:SetTexture(icon("INV_Mushroom_08"))
    m:SetTexCoord(0.08, 0.92, 0.08, 0.92); m:Hide()
    v.lampTex[i] = { g = g, m = m }
  end
  v.fuseTex = {}
  for i = 1, FUSES_N do
    local t = fx:CreateTexture(nil, "ARTWORK", nil, 4); t:SetSize(26, 26); t:SetTexture(icon(UD.BOMB_ICON))
    t:SetTexCoord(0.08, 0.92, 0.08, 0.92); t:Hide()
    v.fuseTex[i] = t
  end
  v.blipTex = {}
  local tc = UD.PROP_TC and UD.PROP_TC.dot
  for i = 1, BLIPS_N do
    local t = fx:CreateTexture(nil, "ARTWORK", nil, 5); t:SetSize(16, 16); t:SetTexture(UD.ART .. "props")
    if tc then t:SetTexCoord(tc[1], tc[2], tc[3], tc[4]) end
    if t.SetBlendMode then t:SetBlendMode("ADD") end
    t:Hide()
    v.blipTex[i] = t
  end
  -- the Depth Gauge's "!" over a loose block under the cursor
  local w = fx:CreateTexture(nil, "OVERLAY", nil, 3); w:SetSize(20, 20); w:SetTexture(UD.ART .. "props")
  local wc = UD.PROP_TC and UD.PROP_TC.warn
  if wc then w:SetTexCoord(wc[1], wc[2], wc[3], wc[4]) end
  w:Hide()
  v.looseWarn = w
end

function UD.ClearKitWorld(v)
  for _, l in ipairs(v.lampTex or {}) do l.g:Hide(); l.m:Hide() end
  for _, t in ipairs(v.fuseTex or {}) do t:Hide() end
  for _, t in ipairs(v.blipTex or {}) do t:Hide() end
  if v.looseWarn then v.looseWarn:Hide(); v.looseWarn.on = false end
  v.kitDive = nil
  v.fuseFx = 0
end

local O_FIZZ = { power = 0.5 }
-- a row near the screen (base: the top row shown)
local function onScreen(r, base) return r - base >= -2 and r - base <= SROWS + 1 end
function UD.RenderKitWorld(d, e, base)
  local v = UD.v
  if not v.lampTex then return end
  local grid = v.grid
  local t = v.t or 0
  local k = 0
  for _, lp in ipairs(d.lamps or {}) do
    if k < LAMPS_N and onScreen(lp.r, base) then
      k = k + 1
      local s = v.lampTex[k]
      local x, y = lp.c * CELL + CELL / 2, -(lp.r - base) * CELL - CELL / 2
      s.g:ClearAllPoints(); s.g:SetPoint("CENTER", grid, "TOPLEFT", x, y); s.g:SetAlpha(0.3 + 0.06 * sin(t * 3 + lp.c)); s.g:Show()
      s.m:ClearAllPoints(); s.m:SetPoint("CENTER", grid, "TOPLEFT", x, y); s.m:Show()
    end
  end
  for i = k + 1, LAMPS_N do v.lampTex[i].g:Hide(); v.lampTex[i].m:Hide() end
  -- lit charges blink faster as the fuse burns down
  k = 0
  v.fuseFx = (v.fuseFx or 0) - e
  local fizz = v.fuseFx <= 0
  if fizz then v.fuseFx = 0.1 end
  for _, f in ipairs(d.fuses or {}) do
    if k < FUSES_N and onScreen(f.r, base) then
      k = k + 1
      local tex = v.fuseTex[k]
      local x, y = f.c * CELL + CELL / 2, -(f.r - base) * CELL - CELL / 2
      tex:ClearAllPoints(); tex:SetPoint("CENTER", grid, "TOPLEFT", x, y)
      local rate = 4 + 12 * (1 - max(0, f.t) / TCF.DD.N.BOMB_FUSE)
      tex:SetAlpha(0.65 + 0.35 * sin(t * rate))
      tex:Show()
      if fizz then v.P:Emit(f.c * CELL + CELL / 2 + 8, (f.r - base) * CELL + 6, 1, "sparks", O_FIZZ) end
    end
  end
  for i = k + 1, FUSES_N do v.fuseTex[i]:Hide() end
  -- Ore Sense: blips past the light, fading until the next pulse
  k = 0
  local age = d.t - (d.blipAt or -100)
  local a = max(0, 1 - age / TCF.DD.N.SENSE_EVERY)
  if a > 0 then
    for _, bp in ipairs(d.blips or {}) do
      if k < BLIPS_N and onScreen(bp.r, base) and d:Cell(bp.r, bp.c) == bp.id then
        k = k + 1
        local tex = v.blipTex[k]
        tex:ClearAllPoints(); tex:SetPoint("CENTER", grid, "TOPLEFT", bp.c * CELL + CELL / 2, -(bp.r - base) * CELL - CELL / 2)
        local col = bp.rare and RAREC or (TCF.DD.BLOCKS[bp.id] and TCF.DD.BLOCKS[bp.id].tint) or GREY
        tex:SetVertexColor(col[1], col[2], col[3])
        local size = (bp.rare and 24 or 16) * (1 + 0.15 * sin(t * 6 + bp.c))
        tex:SetSize(size, size)
        tex:SetAlpha(a)
        tex:Show()
      end
    end
  end
  for i = k + 1, BLIPS_N do v.blipTex[i]:Hide() end
  -- the Gnomish Depth Gauge: a red "!" on a loose block under the cursor
  local h, warn = v.hoverCell, v.looseWarn
  local show = false
  if warn and h and (d.lo.gauge or 0) > 0 and not d.done and h.r - base >= 0 and h.r - base < SROWS then
    local def = TCF.DD.BLOCKS[d:Cell(h.r, h.c)]
    if def and def.loose and (d:LightAt(h.r, h.c) == "lit" or (d.TellAt and d:TellAt(h.r, h.c))) then
      show = true
      warn:ClearAllPoints(); warn:SetPoint("CENTER", grid, "TOPLEFT", h.c * CELL + CELL - 9, -(h.r - base) * CELL - 9)
      local s = 20 * (1 + 0.12 * sin(t * 8))
      warn:SetSize(s, s)
    end
  end
  if warn and warn.on ~= show then warn.on = show; warn:SetShown(show) end
end

---------------------------------------------------------------- the light: lamps and the Depth Gauge
-- a lamp clears the fog round it; the Depth Gauge lets a hazard's tell show through past the light
local fogAt = UD.FogAt
function UD.FogAt(d, r, c, lr)
  local a = fogAt(d, r, c, lr)
  if a <= 0 then return a end
  if d.LampAt and d:LampAt(r, c) then return 0 end
  if d.TellAt and (d.lo.gauge or 0) > 0 and r > 0 and d:TellAt(r, c) then
    local def = TCF.DD.BLOCKS[d:Cell(r, c)]
    if def and (def.base or def.loose or def.hazard) then return min(a, 0.35) end
  end
  return a
end

local baseLook = UD.BaseLook
function UD.BaseLook(d, r, c, id, light)
  if light ~= "lit" and id ~= 0 and d.TellAt and (d.lo.gauge or 0) > 0 then
    local def = TCF.DD.BLOCKS[id]
    if def and def.base and d:TellAt(r, c) then return baseLook(d, r, c, id, "lit") end
  end
  return baseLook(d, r, c, id, light)
end

-- the status strip while a tool is armed
local hintLine = UD.HintLine
function UD.HintLine(d)
  if d and not d.done and d.tool == "lamp" then return "Click an open cell in your light to set the Ghost Mushroom Lamp there. Click the lamp button again to put it away." end
  if d and not d.done and d.tool == "bomb" then return string.format("Click a cell up to %d cells from your cat to set the charge. Click the button again to put it away.", TCF.DD.N.BOMB_REACH) end
  if d and not d.done and d.tool == "hook" then return string.format("Click water up to %d cells from your cat to cast. Click the hook button again to put it away.", TCF.DD.N.HOOK_REACH) end
  return hintLine(d)
end

---------------------------------------------------------------- hooks into the scene
local buildPanel = UD.BuildPanel
function UD.BuildPanel(v)
  local p = buildPanel(v)
  UD.BuildKitRow(v)
  return p
end
local buildHUD = UD.BuildHUD
function UD.BuildHUD(v)
  local h = buildHUD(v)
  UD.BuildKitRow(v)
  return h
end
local buildWorld = UD.BuildWorld
function UD.BuildWorld(v)
  if buildWorld then buildWorld(v) end
  UD.BuildKitWorld(v)
end
local clearWorld = UD.ClearWorld
function UD.ClearWorld(v)
  if clearWorld then clearWorld(v) end
  UD.ClearKitWorld(v)
end
local renderWorld = UD.RenderWorld
function UD.RenderWorld(d, e, base)
  if renderWorld then renderWorld(d, e, base) end
  UD.RenderKitWorld(d, e, base)
end
local refreshPanel = UD.RefreshPanel
function UD.RefreshPanel()
  refreshPanel()
  local v = UD.v
  if v and v.d then UD.RefreshKit(v) end
end

---------------------------------------------------------------- the events
local ON = UD.ON or {}
UD.ON = ON
local TOOL_NAME = { lamp = "No lamps left", bomb = "No charges left", bandage = "No bandages left", lunch = "No lunch left",
                    hook = "No casts left" }
local CAST_WHY = { wait = "Give the line a moment", dry = "Cast into water", far = "Too far to cast" }
-- the find a rare node gives the dive's cat: its own family's find of the node's tier
function UD.RareFindName(d, find)
  local PG = TCF.PG
  local fam = d and d.class and TCF.MainProf and TCF:MainProf(d.class) or nil
  local r = PG and PG.FindFor and find and PG.FindFor(TCF, find, fam)
  if r and r.name then return r.name end
  local m = find and TCF.RARE_FIND_BY_KEY and TCF.RARE_FIND_BY_KEY[find]
  return (m and m.name) or "A rare find"
end
ON.rare = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 1, "ring", { color = { 1, 0.6, 1 } })
  v.P:Emit(x, y, 16, "sparkle", { color = { 1, 0.75, 1 } })
  UD.Float(UD.RareFindName(d, ev.find) .. " for your Bag", ev.r, ev.c, RAREC, true)
  if v.cat and v.cat.SetFaceFor then v.cat:SetFaceFor("sparkle", 2) end
  UD.Kick(UD.SHAKE.small, 0.2)
  sound("rare")
  v.dirty = true
end
ON.arm = function(v, d, ev)
  if ev.tool == "lamp" then UD.Float("Click an open cell to set the lamp", d.cat.r, d.cat.c, LAMPC)
  elseif ev.tool == "bomb" then UD.Float("Click a cell to set the charge", d.cat.r, d.cat.c, GOLDC)
  elseif ev.tool == "hook" then UD.Float("Click water to cast", d.cat.r, d.cat.c, { 0.5, 0.78, 1 }) end
  UD.RefreshKit(v)
end
ON.kitEmpty = function(v, d, ev) UD.Float(TOOL_NAME[ev.tool] or "Nothing left", d.cat.r, d.cat.c, GREY) end
ON.noCast = function(v, d, ev) UD.Float(CAST_WHY[ev.why] or "No casts left", d.cat.r, d.cat.c, GREY); UD.RefreshKit(v) end
ON.uldaman = function(v, d, ev)
  local t = floor((ev.t or 0) + 0.5)
  UD.Float(string.format("Uldaman in %d:%02d", floor(t / 60), t % 60), d.cat.r, d.cat.c, GOLDC, true)
end
ON.kitFull = function(v, d, ev) UD.Float("Your paws are all fine", d.cat.r, d.cat.c, GREY) end
ON.noLamp = function(v, d, ev) UD.Float("A lamp needs an open cell in the light", d.cat.r, d.cat.c, GREY); UD.RefreshKit(v) end
ON.noBomb = function(v, d, ev) UD.Float("Too far from your cat", d.cat.r, d.cat.c, GREY); UD.RefreshKit(v) end
ON.lamp = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 10, "sparkle", { color = LAMPC })
  UD.Float("Ghost Mushroom Lamp", ev.r, ev.c, LAMPC)
  v.dirty = true
  UD.RefreshKit(v)
  sound("click")
end
ON.bomb = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 4, "sparks")
  UD.Float("The fuse is lit", ev.r, ev.c, GOLDC)
  UD.RefreshKit(v)
  sound("click")
end
ON.bandage = function(v, d, ev)
  UD.Float(ev.auto and "Auto bandage: back on your paws" or ((ev.heal or 1) > 1 and "+2 paws" or "+1 paw"), d.cat.r, d.cat.c, GREEN, ev.auto)
  local x, y = UD.CellXY(d.cat.r, d.cat.c)
  v.P:Emit(x, y, 8, "sparkle", { color = { 0.7, 1, 0.7 } })
  if UD.Bounce then UD.Bounce("paws") end
  UD.RefreshKit(v)
  sound("loot")
end
ON.lunch = function(v, d, ev)
  local r = TCF.COOK_BY_KEY and TCF.COOK_BY_KEY[ev.key]
  UD.Float(string.format("%s: +%d s oil", r and r[2] or "Lunch", ev.oil or 0), d.cat.r, d.cat.c, GOLDC, true)
  if UD.Bounce then UD.Bounce("oil") end
  if v.cat and v.cat.SetFaceFor then v.cat:SetFaceFor("happy", 1.5) end
  UD.RefreshKit(v)
  sound("loot")
end
ON.hook = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 8, "drops", { color = { 0.5, 0.78, 1 } })
  if ev.fish then
    local m = TCF.MAT_BY_KEY and TCF.MAT_BY_KEY[ev.fish]
    UD.Float((m and m.name or "A fish") .. " for your Bag", ev.r, ev.c, { 0.5, 0.78, 1 }, true)
  else
    UD.Float("+" .. fmt(ev.glim) .. " Glimmer", ev.r, ev.c, GOLDC, true)
  end
  UD.RefreshKit(v)
  sound("loot")
end
ON.sense = function(v, d, ev) end

---------------------------------------------------------------- the Dive Report: what came home
UD.REPORT_H = 404
UD.REPORT_LINES = 3
local buildReport = UD.BuildReport
function UD.BuildReport(v)
  local f = buildReport(v)
  local U = TCF.UI
  f.home = {}
  for i = 1, UD.REPORT_LINES do
    local l = U.Text(f.card, "GameFontHighlightSmall", "", "CENTER"); l:SetPoint("TOP", f.card, "TOP", 0, -316 - (i - 1) * 15)
    l:SetWidth(UD.REPORT_W - 40)
    if l.SetWordWrap then l:SetWordWrap(false) end
    f.home[i] = l
  end
  return f
end

-- a report line's length as it reads: an icon counts as 3 characters
UD.REPORT_CHARS = 76                  -- about what fits on a report line at 420 px
UD.REPORT_ICON_CHARS = 3
function UD.TextLen(l)
  local icons = 0
  local plain = tostring(l or ""):gsub("|T.-|t", function() icons = icons + 1; return "" end)
  return #plain + icons * UD.REPORT_ICON_CHARS
end
local function matIcon(key)
  local m = TCF.MAT_BY_KEY and TCF.MAT_BY_KEY[key]
  if not (m and m.icon and TCF.Icon) then return "" end
  return "|T" .. TCF.Icon(m.icon) .. ":14:14|t "
end
-- "Into your Bag:" and each { mat, n } with its icon: named while the line has room, then the icon and
-- count alone, then "and more"
function UD.BagLine(list)
  if not list or #list == 0 then return nil end
  local head, parts = "Into your Bag: ", {}
  local room = UD.REPORT_CHARS - #head - #" and more"
  local used = 0
  for i, e in ipairs(list) do
    local m = TCF.MAT_BY_KEY and TCF.MAT_BY_KEY[e[1]]
    local sep = (#parts > 0) and 2 or 0
    local named = matIcon(e[1]) .. string.format("%d %s", e[2], m and m.name or e[1])
    local short = matIcon(e[1]) .. tostring(e[2])
    local last = i == #list
    local budget = room + (last and #" and more" or 0)
    if used + sep + UD.TextLen(named) <= budget then parts[#parts + 1] = named; used = used + sep + UD.TextLen(named)
    elseif used + sep + UD.TextLen(short) <= budget then parts[#parts + 1] = short; used = used + sep + UD.TextLen(short)
    else return head .. table.concat(parts, ", ") .. " and more" end
  end
  return head .. table.concat(parts, ", ")
end

-- the report's lines for a banked dive (TCF.ddReport): Trade Gold and TapCoins, finds, the Bag, then
-- what was sold or smelted on a line of its own (with all four, the find joins the first line), so
-- each line stays inside the card
function UD.HomeLines(rep)
  local out = {}
  if not rep then return out end
  local head, findL, bagL, noteL
  local parts = {}
  if (rep.gold or 0) > 0 then
    parts[#parts + 1] = string.format("%s Trade Gold", TCF.GoldStr and TCF.GoldStr(rep.gold) or fmt(rep.gold))
  elseif (rep.goldSecs or 0) > 0 and (rep.paidSecs or 0) <= 0 then
    parts[#parts + 1] = "No Trade Gold: today's is all paid"
  end
  local coins = (rep.coins or 0) + (rep.firstCoins or 0)
  if coins > 0 then parts[#parts + 1] = string.format("%d TapCoins", coins) end
  if #parts > 0 then head = table.concat(parts, ", ") end
  local finds = {}
  for _, r in ipairs(rep.finds or {}) do finds[#finds + 1] = r.name or r.key end
  if #finds > 0 then findL = "Rare find: " .. table.concat(finds, ", ")
  elseif (rep.findsLost or 0) > 0 then findL = "No more rare finds today, so the node crumbled" end
  local bag, sold = {}, 0
  for _, e in ipairs(rep.bag or {}) do
    if e.mat and (e.n or 0) > 0 then
      if e.sold then sold = sold + (e.gold or 0)
      else bag[#bag + 1] = { e.mat, e.n } end
    end
  end
  -- the Fishing Hook's fish join the ore
  local fish = {}
  for k, n in pairs(type(rep.fish) == "table" and rep.fish or {}) do
    if type(k) == "string" and (tonumber(n) or 0) >= 1 then fish[#fish + 1] = k end
  end
  table.sort(fish)
  for _, k in ipairs(fish) do bag[#bag + 1] = { k, floor(rep.fish[k]) } end
  bagL = UD.BagLine(bag)
  local notes = {}
  if sold > 0 then notes[#notes + 1] = "Spare ore sold for Trade Gold" end
  if (rep.fishGlim or 0) > 0 then notes[#notes + 1] = "Fish past today's limit paid Glimmer" end
  if (rep.smelt or 0) > 0 then
    notes[#notes + 1] = string.format("%s ore past today's limit smelted into Glimmer", fmt(rep.smeltN or 0))
  end
  if #notes > 0 then noteL = table.concat(notes, ". ") end
  if head and findL and bagL and noteL then head, findL = head .. ". " .. findL, nil end
  for _, l in ipairs({ head or false, findL or false, bagL or false, noteL or false }) do
    if l then out[#out + 1] = l end
  end
  while #out > UD.REPORT_LINES do table.remove(out) end
  return out
end

local showReport = UD.ShowReport
function UD.ShowReport(rep)
  showReport(rep)
  local v = UD.v
  local f = v and v.report
  if not (f and f.home) then return end
  local lines = UD.HomeLines(rep)
  for i, l in ipairs(f.home) do setText(l, lines[i] or "") end
end

---------------------------------------------------------------- the dive: a new one sets up its buttons
local attach = UD.Attach
function UD.Attach(d)
  attach(d)
  local v = UD.v
  if v then v.kitDive = false; UD.RefreshKit(v) end
end
