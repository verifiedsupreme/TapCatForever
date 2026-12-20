-- TapCatForever: the Fargodeep Claim's screen, part two (1.9.0, milestone M2). UI_Mine.lua draws the mine;
-- this file adds what is around it:
--   the side panel   the camp's picture (UI_MineCamp.lua draws it; a click opens the camp), the NEXT card
--                    (the next camp build or pick, its materials counting what was handed in, and Hand in),
--                    the pick card (hits here and in the layer below), the
--                    layer depth bar and the things to place (ladder, candle, lantern, Fill with Dirt)
--   the haul bar     the Bag button every drop flies into, the last 6 kinds picked up with "+1" counts,
--                    Go up ((1.9.1) Go to camp before), Back to the face, Map, Bag: Mine goods and the Simple drops setting
--   the compact HUD  the side panel folded into one row over the playfield
--   flying drops     each drop's icon arcs from the broken block into the Bag (gems leave a gold trail)
--   first-time cards "New: Coal. Used for: ..." the first time a good drops
--   the hints        the first five minutes (design section 9), in the readout's right end
--   the Map          the whole mine scaled to fit, the wheel zooms
--   the header sign  "The Fargodeep Claim" on the Professions header, and /tcf mine
-- Like the playfield, everything here is made once and pooled; nothing makes a frame or a table while
-- the screen runs.
local ADDON, TCF = ...
local floor, ceil, min, max, abs, sin, pi, huge = math.floor, math.ceil, math.min, math.max, math.abs, math.sin, math.pi, math.huge

TCF.UI = TCF.UI or {}
local UM = TCF.UI.MINE
local MK = TCF.UI.MK
local MN = TCF.MINE
local ART = UM.ART

local HAUL_N = 6
UM.HAUL_N = HAUL_N
-- the haul slots: 36 px, 56 apart from x 188 (the last ends at 504, before the buttons at 520); a name
-- gets the slot's whole step and two lines of 9 px under it, inside the bar's 60 px
UM.HAUL_SLOT, UM.HAUL_X, UM.HAUL_STEP, UM.HAUL_STEP_COMPACT = 36, 188, 56, 46
UM.FLY_N, UM.FLY_DUR, UM.FLY_ARC = 12, 0.45, 70
UM.CARD_SECS = 2
UM.MAP_MAX = 6000   -- map pieces at most (a rectangle of dug cells each; past it the map is made coarser)
UM.MAP_TOTAL = 20000   -- (final review) rectangles on the whole Map at most: past it every piece is made coarser
UM.MAP_PER_CHUNK = 4   -- about this many rectangles a dug chunk at full detail (a 90-hour bot run: 9,595 for 2,305)

local function level(f, parent, plus) MK.Level(f, parent, plus) end
local function setText(fs, t)
  t = t or ""
  if fs.shown ~= t then fs.shown = t; fs:SetText(t) end
end
local function setShown(f, on)
  on = on and true or false
  if (f:IsShown() and true or false) ~= on then f:SetShown(on) end
end
local function short(n)
  n = floor(n or 0)
  if n < 1000 then return tostring(n) end
  if n < 1e6 then return floor(n / 1000) .. "K" end
  return string.format("%.1fM", n / 1e6)
end
UM.ShortCount = short
local function matOf(key) return TCF.MAT_BY_KEY[key] end
local function iconOf(key) local m = matOf(key); return TCF.Icon(m and m.icon or "INV_Misc_QuestionMark") end
local function nameOf(key) local m = matOf(key); return m and UM.Short(m.name) or tostring(key) end
local function isGem(key)
  local m = MN.MAT[key]
  if m then return m.group == "gems" end
  return not (matOf(key) and matOf(key).prof == "mine")   -- a rare find
end
local function bag() return TCF:ProfState().mats end

---------------------------------------------------------------- the things to place (side panel and HUD)
local function itemButton(parent, p, size)
  local b = CreateFrame("Button", nil, parent)
  b:SetSize(size, size)
  local bg = b:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0.1, 0.08, 0.07, 0.95)
  b.icon = b:CreateTexture(nil, "ARTWORK"); b.icon:SetPoint("TOPLEFT", 3, -3); b.icon:SetPoint("BOTTOMRIGHT", -3, 3)
  if p.key == "ladder" then
    -- (1.9.1, M7) the ladder this cat's profession makes (ladders.tga; refreshItems follows a change of cat)
    b.icon:SetTexture(ART .. "ladders"); UM.LadderIcon(b)
  elseif p.key == "stop" then
    -- (v2, step 8) a Cart Stop: its cart from props.tga
    b.icon:SetTexture(ART .. "props"); local tc = UM.PROP_TC.cartstop; b.icon:SetTexCoord(tc[1], tc[2], tc[3], tc[4])
  else
    b.icon:SetTexture(iconOf(p.mat)); b.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  end
  b.sel = b:CreateTexture(nil, "OVERLAY"); b.sel:SetPoint("TOPLEFT", -3, 3); b.sel:SetPoint("BOTTOMRIGHT", 3, -3)
  b.sel:SetTexture("Interface\\Buttons\\CheckButtonHilight"); if b.sel.SetBlendMode then b.sel:SetBlendMode("ADD") end
  b.sel:Hide()
  -- (v2, step 8 review) a Cart Stop's "12/12" in the smaller numbers, so it stays inside the 34 and 36 px buttons
  b.count = TCF.UI.Text(b, (p.stop or size < 30) and "NumberFontNormalSmall" or "NumberFontNormal", "", "RIGHT"); b.count:SetPoint("BOTTOMRIGHT", -2, 2)
  b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
  b.key = p.key
  b:SetScript("OnClick", function()
    local m = TCF:Miner()
    m:Select(p.key)
    TCF:PlaySound("click")
    UM.v.panelDirty = true
  end)
  TCF.UI.Tip(b, function(tt)
    if p.key ~= "ladder" then tt:AddLine(p.name, 1, 0.82, 0) end
    if p.key == "ladder" then UM.LadderTip(tt)
    elseif p.key == "fill" then tt:AddLine("Uses 1 Dirt and fills an open cell again, to undo a careless dig. Right-click it to get the Dirt back.", 1, 1, 1, true)
    elseif p.stop then
      local sv = TCF:MineState()
      tt:AddLine(string.format("Takes %s. Place one on a tunnel floor, up to %d. Go to... on the bar below lists your stops, and the ride to one is free and takes 2 seconds at most. Right-click a stop to pick it up and get everything back.",
        MN.StopCostText(), MN.STOP_MAX), 1, 1, 1, true)
      tt:AddLine(string.format("Placed: %d of %d", MN.StopCount(sv), MN.STOP_MAX), 0.8, 0.8, 0.8)
    else tt:AddLine(string.format("Lights %d cells around it forever and shows the ore near it. Right-click to pick it up again.", p.lamp), 1, 1, 1, true) end
    tt:AddLine("Click to choose it, then right-click near your cat to place it.", 0.6, 0.8, 1, true)
  end)
  return b
end
local function refreshItems(list, m)
  local mats = bag()
  for _, b in ipairs(list) do
    local p = MN.PLACE_BY_KEY[b.key]
    setShown(b.sel, m.selected == b.key)
    if p.mat then
      local n = mats[p.mat] or 0
      setText(b.count, short(n))
      b.icon:SetDesaturated(n < 1)
    elseif p.stop then
      -- (v2, step 8) the stops placed, out of 12; grey when this cat's Bag can't pay for one more
      local sv = m.sv
      setText(b.count, MN.StopCount(sv) .. "/" .. MN.STOP_MAX)
      local can = MN.StopCount(sv) < MN.STOP_MAX
      for k, n in pairs(p.cost) do if (mats[k] or 0) < n then can = false end end
      b.icon:SetDesaturated(not can)
    elseif p.key == "ladder" then
      -- (1.9.1, M7) this cat's ladders; grey when it has none and nothing to make them from
      local n = TCF:MineLadders()
      setText(b.count, short(n))
      UM.LadderIcon(b)
      b.icon:SetDesaturated(n < 1 and TCF:MineLadderMakeable() < 1)
    end
  end
end
-- (1.9.1, M7) the ladder button's picture: the ladder this cat makes (ladders.tga, MN.LADDER_KINDS' cell)
function UM.LadderIcon(b)
  local k = MN.LadderKind(TCF).cell
  if b.ladderCell == k then return end
  b.ladderCell = k
  local tc = UM.LADDER_TC[k]
  b.icon:SetTexCoord(tc[1], tc[2], tc[3], tc[4])
end
-- its tooltip: how many, who makes them and from what, running out, Gilly's trade
function UM.LadderTip(tt)
  local k = MN.LadderKind(TCF)
  local n = TCF:MineLadders()
  local _, have = TCF:MineLadderMakeable()
  tt:AddLine(string.format("%s: %s", k.plural, TCF.Commas(n)), 1, 0.82, 0)
  tt:AddLine(string.format("Made by your %s: 1 %s makes %d.", k.craft, k.matName, MN.LADDER_PER_MAT), 0.25, 1, 0.25, true)
  tt:AddLine(string.format("Your cat hangs one in each cell it climbs. Right-click a ladder to take it back. When you run out, your cat makes %d more from %d %s by itself.",
    MN.LADDER_AUTO_MAT * MN.LADDER_PER_MAT, MN.LADDER_AUTO_MAT, k.matName), 1, 1, 1, true)
  tt:AddLine(string.format("%s in your Bag: %s.", k.matName, TCF.Commas(have)), 0.8, 0.8, 0.8, true)
  tt:AddLine(string.format("Out of %s too? Gilly trades %d ladders for %d Dirt.", k.noun, MN.LADDER_TRADE_N, MN.LADDER_TRADE_DIRT), 0.8, 0.8, 0.8, true)
end

-- (1.9.1, M5) the side panel from the top: the goal card (UI_MineGoals.lua, 210 px), the pick, the layers, the things to
-- place with their names under them (the depth line above them can take two lines: 284 to 308)
UM.PICK_Y, UM.DEPTH_Y, UM.ITEMS_Y = 220, 262, 312
-- (1.9.1, M5) the haul bar's three columns of buttons, from x 520 (in compact from 248)
UM.HAUL_BTN_W = { 106, 124, 106 }
UM.HAUL_BX, UM.HAUL_BX_COMPACT = 520, 248
UM.ITEM_LABEL = { ladder = "Ladders", candle = "Candles", lantern = "Lanterns", fill = "Fill hole", stop = "Stops" }

---------------------------------------------------------------- building it all (once)
function UM.BuildPanel(v)
  local U = TCF.UI
  local Text = U.Text
  local root = v.root
  ------------------------------------------------ the side panel
  local panel = U.Panel(root, UM.PANEL.w, UM.PANEL.h, 0.95)
  panel:SetPoint("TOPLEFT", root, "TOPLEFT", UM.PANEL.x, -UM.PANEL.y)
  v.panel = panel
  -- (1.9.1, M5) the goal card (UI_MineGoals.lua) in place of the camp picture and NEXT
  if UM.BuildGoalCard then UM.BuildGoalCard(v) end
  -- the pick: name, power and Whetstone ((1.9.1, M5) the swings here and below are in its tooltip and the block readout)
  local pickIcon = panel:CreateTexture(nil, "ARTWORK"); pickIcon:SetSize(34, 34); pickIcon:SetPoint("TOPLEFT", 8, -UM.PICK_Y)
  pickIcon:SetTexture(TCF.Icon("INV_Pick_02")); pickIcon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  v.pickIcon = pickIcon
  -- (v2, step 6) the Forge Stars on the pick: a star and its count on the icon's corner
  local starT = panel:CreateTexture(nil, "OVERLAY", nil, 1); starT:SetTexture("Interface\\TargetingFrame\\UI-RaidTargetingIcon_1")
  starT:SetSize(15, 15); starT:SetPoint("BOTTOMRIGHT", pickIcon, "BOTTOMRIGHT", 5, -4); starT:Hide()
  local starN = Text(panel, "GameFontHighlightSmall", "", "CENTER"); starN:SetPoint("CENTER", starT, "CENTER", 0, 0)
  if starN.SetFont then starN:SetFont(STANDARD_TEXT_FONT or "Fonts\\FRIZQT__.TTF", 8, "OUTLINE") end
  if starN.SetDrawLayer then starN:SetDrawLayer("OVERLAY", 2) end
  starN:Hide()
  v.pickStar, v.pickStarN = starT, starN
  v.pickName = Text(panel, "GameFontNormal", "", "LEFT"); v.pickName:SetPoint("TOPLEFT", 48, -UM.PICK_Y); v.pickName:SetWidth(160)
  v.pickSub = Text(panel, "GameFontHighlightSmall", "", "LEFT"); v.pickSub:SetPoint("TOPLEFT", 48, -UM.PICK_Y - 18); v.pickSub:SetWidth(160)
  for _, fs in ipairs({ v.pickName, v.pickSub }) do if fs.SetWordWrap then fs:SetWordWrap(false) end end
  -- the layers, top to bottom, with a mark under the one the cat is in
  v.depthSegs = {}
  -- (v2, step 5) the nine named layers, then one for the Deeps (in the colour of the Deep the cat is in)
  local segW = floor(198 / (#MN.LAYERS + 1))
  for i = 1, #MN.LAYERS + 1 do
    local L = MN.LAYERS[i] or MN.Deep(1)
    local t = panel:CreateTexture(nil, "ARTWORK"); t:SetSize(segW - 2, 12); t:SetPoint("TOPLEFT", 8 + (i - 1) * segW, -UM.DEPTH_Y)
    t:SetColorTexture(L.color[1], L.color[2], L.color[3], 1)
    v.depthSegs[i] = t
  end
  local mark = panel:CreateTexture(nil, "OVERLAY"); mark:SetSize(10, 6); mark:SetColorTexture(1, 0.82, 0.3, 1)
  v.depthMark, v.depthSegW = mark, segW
  -- the depth, or (v2) the pick a layer's waiting TapCoins come with (two lines at most)
  v.depthText = Text(panel, "GameFontHighlightSmall", "", "LEFT"); v.depthText:SetPoint("TOPLEFT", 8, -UM.DEPTH_Y - 22); v.depthText:SetWidth(200)
  if v.depthText.SetJustifyV then v.depthText:SetJustifyV("TOP") end
  -- the things to place
  v.items = {}
  for i, p in ipairs(MN.PLACE) do
    local b = itemButton(panel, p, 42)
    b:SetPoint("TOPLEFT", 8 + (i - 1) * 50, -UM.ITEMS_Y)
    -- (1.9.1, M5) its name under it
    b.label = Text(panel, "GameFontHighlightSmall", UM.ITEM_LABEL[p.key] or p.name, "CENTER")
    b.label:SetPoint("TOP", b, "BOTTOM", 0, -2); b.label:SetWidth(48)
    if b.label.SetFont then b.label:SetFont(STANDARD_TEXT_FONT or "Fonts\\FRIZQT__.TTF", 9, "") end
    if b.label.SetWordWrap then b.label:SetWordWrap(false) end
    v.items[i] = b
  end
  local how = Text(panel, "GameFontDisableSmall", "Right-click near your cat to place. Right-click a placed thing to pick it up.", "LEFT")
  how:SetPoint("TOPLEFT", 8, -UM.ITEMS_Y - 62); how:SetWidth(200)
  ------------------------------------------------ the compact HUD (one row over the playfield)
  local hud = CreateFrame("Frame", nil, root)
  hud:SetSize(UM.FIELD_W, UM.HUD_H); hud:Hide()
  local hbg = hud:CreateTexture(nil, "BACKGROUND"); hbg:SetAllPoints(); hbg:SetColorTexture(0.08, 0.06, 0.05, 0.95)
  v.hud = hud
  v.hudNext = Text(hud, "GameFontNormalSmall", "", "LEFT"); v.hudNext:SetPoint("TOPLEFT", 6, -5); v.hudNext:SetWidth(440)
  v.hudPick = Text(hud, "GameFontHighlightSmall", "", "LEFT"); v.hudPick:SetPoint("TOPLEFT", 6, -22); v.hudPick:SetWidth(440)
  for _, fs in ipairs({ v.hudNext, v.hudPick }) do if fs.SetWordWrap then fs:SetWordWrap(false) end end
  v.hudItems = {}
  for i, p in ipairs(MN.PLACE) do
    local b = itemButton(hud, p, 26)
    b:SetPoint("TOPRIGHT", hud, "TOPRIGHT", -13 - (#MN.PLACE - i) * 44, -2)
    -- (1.9.1, M5) its name under it, as on the side panel
    b.label = Text(hud, "GameFontHighlightSmall", UM.ITEM_LABEL[p.key] or p.name, "CENTER")
    b.label:SetPoint("TOP", b, "BOTTOM", 0, -1); b.label:SetWidth(42)
    if b.label.SetFont then b.label:SetFont(STANDARD_TEXT_FONT or "Fonts\\FRIZQT__.TTF", 8, "") end
    if b.label.SetWordWrap then b.label:SetWordWrap(false) end
    v.hudItems[i] = b
  end
  ------------------------------------------------ the haul bar
  UM.BuildHaul(v)
  ------------------------------------------------ the drops in flight, over everything
  local fly = CreateFrame("Frame", nil, root)
  fly:SetAllPoints(root); level(fly, root, 60)
  v.flyLayer = fly
  v.fly = {}
  for i = 1, UM.FLY_N do
    local t = fly:CreateTexture(nil, "OVERLAY"); t:SetSize(26, 26); t:Hide()
    v.fly[i] = { tex = t, on = false, age = 0, delay = 0, x0 = 0, y0 = 0, x1 = 0, y1 = 0, key = nil, n = 0, gem = false, trailT = 0 }
  end
  v.P2 = MK.Particles(fly, { max = 48, level = 1 })
  ------------------------------------------------ the first-time card
  local card = CreateFrame("Frame", nil, v.field, U.BT)
  card:SetSize(340, 50); card:SetPoint("TOP", v.field, "TOP", 0, -34); level(card, v.field, 20)
  if card.SetBackdrop then card:SetBackdrop(U.BACKDROP_PANEL); card:SetBackdropColor(0.1, 0.07, 0.05, 0.95); card:SetBackdropBorderColor(0.9, 0.7, 0.3, 1) end
  card.icon = card:CreateTexture(nil, "ARTWORK"); card.icon:SetSize(34, 34); card.icon:SetPoint("LEFT", 8, 0); card.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  card.title = Text(card, "GameFontNormal", "", "LEFT"); card.title:SetPoint("TOPLEFT", 50, -7); card.title:SetWidth(282)
  card.line = Text(card, "GameFontHighlightSmall", "", "LEFT"); card.line:SetPoint("TOPLEFT", 50, -24); card.line:SetWidth(282)
  if card.line.SetMaxLines then card.line:SetMaxLines(2) end
  card:Hide()
  v.card, v.cardQ, v.cardN, v.cardT = card, {}, 0, 0
  ------------------------------------------------ the Map
  UM.BuildMap(v)
  ------------------------------------------------ the camp: on the surface, its card, NEXT's Hand in (UI_MineCamp.lua)
  UM.BuildCamp(v)
  ------------------------------------------------ (1.9.1) Gilly's card (UI_MineGilly.lua): the Pick Ladder's page goes on it
  if UM.BuildGilly then UM.BuildGilly(v) end
  ------------------------------------------------ (v2, step 6) the Pick Ladder: its page, the depth markers, a pick finish
  if UM.BuildLadder then UM.BuildLadder(v) end
  UM.ClearHaul()
end

function UM.BuildHaul(v)
  local U = TCF.UI
  local Text = U.Text
  local haul = U.Panel(v.root, UM.ROOT_W, UM.HAUL.h, 0.95)
  v.haulBar = haul
  local bagBtn = CreateFrame("Button", nil, haul)
  bagBtn:SetSize(48, 48); bagBtn:SetPoint("TOPLEFT", 6, -6)
  bagBtn.icon = bagBtn:CreateTexture(nil, "ARTWORK"); bagBtn.icon:SetPoint("CENTER"); bagBtn.icon:SetSize(44, 44)
  bagBtn.icon:SetTexture(TCF.Icon("INV_Misc_Bag_10")); bagBtn.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  bagBtn:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
  bagBtn:SetScript("OnClick", function() UM.OpenBag() end)
  U.Tip(bagBtn, function(tt)
    tt:AddLine("Bag", 1, 0.82, 0)
    tt:AddLine("Everything your cat digs goes into its own Bag. Click to see your mine goods.", 1, 1, 1, true)
  end)
  v.bagBtn = bagBtn
  v.bagLabel = Text(haul, "GameFontNormal", "Bag", "LEFT"); v.bagLabel:SetPoint("TOPLEFT", 60, -10)
  v.tripText = Text(haul, "GameFontHighlightSmall", "", "LEFT"); v.tripText:SetPoint("TOPLEFT", 60, -28); v.tripText:SetWidth(120)
  v.haulSlots = {}
  for i = 1, HAUL_N do
    local s = CreateFrame("Frame", nil, haul)
    s:SetSize(UM.HAUL_SLOT, UM.HAUL_SLOT)
    local bg = s:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0.12, 0.1, 0.12, 0.9)
    s.icon = s:CreateTexture(nil, "ARTWORK"); s.icon:SetPoint("TOPLEFT", 2, -2); s.icon:SetPoint("BOTTOMRIGHT", -2, 2); s.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    s.count = Text(s, "NumberFontNormal", "", "RIGHT"); s.count:SetPoint("BOTTOMRIGHT", -2, 2)
    -- the name under the slot: a smaller font, and two lines for the long ones ("Azerothian / Diamond")
    s.label = Text(s, "GameFontHighlightSmall", "", "CENTER"); s.label:SetPoint("TOP", s, "BOTTOM", 0, -1); s.label:SetWidth(UM.HAUL_STEP - 2)
    if s.label.SetFont then s.label:SetFont(STANDARD_TEXT_FONT or "Fonts\\FRIZQT__.TTF", 9, "") end
    if s.label.SetWordWrap then s.label:SetWordWrap(true) end
    if s.label.SetMaxLines then s.label:SetMaxLines(2) end
    s.badge = Text(s, "GameFontNormalSmall", "", "CENTER"); s.badge:SetPoint("TOPRIGHT", 6, 6); s.badge:SetTextColor(0.6, 1, 0.6)
    s.badge:Hide()
    s:EnableMouse(true)
    -- (1.9.1, M5) every good's tooltip: where it is found, the professions that use it, its price (UI_MineGoals.lua)
    U.Tip(s, function(tt) if s.key then UM.GoodTip(tt, s.key) end end)
    s:Hide()
    s.badgeT = 0
    v.haulSlots[i] = s
  end
  local m = function() return TCF:Miner() end
  v.btnCamp = U.Button(haul, "Go up", UM.HAUL_BTN_W[1], 22, function() UM.GoCampButton() end)
  v.btnFace = U.Button(haul, "Back to the face", UM.HAUL_BTN_W[2], 22, function()
    if not m():BackToFace() then UM.Float("Dig somewhere first.", m().r, m().c, UM.GREY) end
    TCF:PlaySound("click")
  end)
  v.btnMap = U.Button(haul, "Map", UM.HAUL_BTN_W[1], 22, function() UM.ToggleMap(); TCF:PlaySound("click") end)
  -- (1.9.1, M5) Make and Camp open the camp's two cards from anywhere; How it works the page that says it all. Bag: Mine
  -- goods went (the Bag button on the left opens it), and Simple drops is on How it works.
  v.btnMake = U.Button(haul, "Make", UM.HAUL_BTN_W[3], 22, function() UM.ToggleMake(); TCF:PlaySound("click") end)
  v.btnCampBoard = U.Button(haul, "Camp", UM.HAUL_BTN_W[2], 22, function() UM.ToggleCamp(); TCF:PlaySound("click") end)
  v.btnHow = U.Button(haul, "How it works", UM.HAUL_BTN_W[3], 22, function() UM.ToggleHow(); TCF:PlaySound("click") end)
  U.Tip(v.btnMap, function(tt)
    tt:AddLine("Map", 1, 0.82, 0)
    tt:AddLine("The whole mine at once, with every tunnel you dug.", 1, 1, 1, true)
  end)
  U.Tip(v.btnMake, function(tt)
    tt:AddLine("Make", 1, 0.82, 0)
    tt:AddLine("Your camp's furnace, kiln and bench in one list: bars, bricks, glass, cut stone and more, from the goods in this cat's Bag. It works from anywhere in the mine.", 1, 1, 1, true)
  end)
  U.Tip(v.btnCampBoard, function(tt)
    tt:AddLine("Your camp", 1, 0.82, 0)
    tt:AddLine("Build your camp's buildings, a level at a time, and set out decor. All your cats share it, and it works from anywhere in the mine.", 1, 1, 1, true)
  end)
  U.Tip(v.btnHow, function(tt)
    tt:AddLine("How it works", 1, 0.82, 0)
    tt:AddLine("One page on digging, your goods, making things, Gilly, the light, your other professions, your camp and diggers.", 1, 1, 1, true)
  end)
end

---------------------------------------------------------------- layouts
-- full: the side panel on the right and the haul bar along the bottom, at 1:1. Compact: the HUD row over
-- the playfield and a shorter haul bar under it, all three at the playfield's scale (640 wide).
function UM.LayoutPanel(compact)
  local v = UM.v
  local fs = v.fs or 1
  setShown(v.panel, not compact)
  setShown(v.hud, compact)
  v.hud:SetScale(fs)
  v.hud:ClearAllPoints(); v.hud:SetPoint("TOPLEFT", v.root, "TOPLEFT", 0, 0)
  local haul = v.haulBar
  haul:SetScale(fs)
  haul:ClearAllPoints()
  local w = compact and UM.FIELD_W or UM.ROOT_W
  haul:SetSize(w, UM.HAUL.h)
  local hy = compact and (UM.HUD_H + UM.FIELD_H + UM.STATUS_H + 4) or UM.HAUL.y
  haul:SetPoint("TOPLEFT", v.root, "TOPLEFT", 0, -hy)
  v.haulY = hy * fs
  -- the Bag button's centre in the root's units (where the drops fly to)
  v.bagX, v.bagY = 30 * fs, (hy + 30) * fs
  local shownSlots = compact and 4 or HAUL_N
  local sx = compact and 58 or UM.HAUL_X
  local step = compact and UM.HAUL_STEP_COMPACT or UM.HAUL_STEP
  for i, s in ipairs(v.haulSlots) do
    s:ClearAllPoints(); s:SetPoint("TOPLEFT", haul, "TOPLEFT", sx + (i - 1) * step, -3)
    s.label:SetWidth(step - 2)
    s.allowed = i <= shownSlots
  end
  setShown(v.bagLabel, not compact); setShown(v.tripText, not compact)
  -- (1.9.1, M5) three columns of two: Go up and Map, Back to the face and Camp, Make and How it works
  local bx = compact and UM.HAUL_BX_COMPACT or UM.HAUL_BX
  local W = UM.HAUL_BTN_W
  local x2, x3 = bx + W[1] + 4, bx + W[1] + W[2] + 8
  v.btnCamp:ClearAllPoints(); v.btnCamp:SetPoint("TOPLEFT", haul, "TOPLEFT", bx, -7)
  v.btnMap:ClearAllPoints(); v.btnMap:SetPoint("TOPLEFT", haul, "TOPLEFT", bx, -32)
  v.btnFace:ClearAllPoints(); v.btnFace:SetPoint("TOPLEFT", haul, "TOPLEFT", x2, -7)
  v.btnCampBoard:ClearAllPoints(); v.btnCampBoard:SetPoint("TOPLEFT", haul, "TOPLEFT", x2, -32)
  v.btnMake:ClearAllPoints(); v.btnMake:SetPoint("TOPLEFT", haul, "TOPLEFT", x3, -7)
  v.btnHow:ClearAllPoints(); v.btnHow:SetPoint("TOPLEFT", haul, "TOPLEFT", x3, -32)
  v.haulDirty = true
end

---------------------------------------------------------------- the haul: flying drops and the last 6 kinds
function UM.ClearHaul()
  local v = UM.v
  if not v or not v.haulSlots then return end
  v.haul = v.haul or {}
  for i = #v.haul, 1, -1 do v.haul[i] = nil end
  for _, f in ipairs(v.fly) do f.on, f.journal = false, nil; f.tex:Hide() end
  for _, s in ipairs(v.haulSlots) do s.badgeT = 0; s.badge:Hide() end
  v.P2:Clear()
  v.cardN, v.cardT = 0, 0
  v.card:Hide()
  v.bagBump = 0
  v.haulDirty = true
end

-- a drop landed in the Bag: its kind to the front of the haul bar, "+n" on its slot, the Bag bumps
function UM.Landed(key, n)
  local v = UM.v
  local h = v.haul
  local at
  for i = 1, #h do if h[i] == key then at = i end end
  if at then
    for i = at, 2, -1 do h[i] = h[i - 1] end
  else
    for i = min(#h + 1, HAUL_N), 2, -1 do h[i] = h[i - 1] end
  end
  h[1] = key
  local s = v.haulSlots[1]
  s.badgeN = (at == 1 and s.badgeT > 0 and (s.badgeN or 0) or 0) + n
  -- (the badges move with their kinds)
  if at and at > 1 then
    for i = at, 2, -1 do
      local a, b = v.haulSlots[i], v.haulSlots[i - 1]
      a.badgeT, a.badgeN = b.badgeT, b.badgeN
    end
    s.badgeN = n
  elseif not at then
    for i = HAUL_N, 2, -1 do
      local a, b = v.haulSlots[i], v.haulSlots[i - 1]
      a.badgeT, a.badgeN = b.badgeT, b.badgeN
    end
    s.badgeN = n
  end
  s.badgeT = 1.2
  v.bagBump = 0.25
  v.trip = (v.trip or 0) + n
  v.landed = (v.landed or 0) + n
  v.haulDirty = true
  UM.Sound("loot")
end

-- starts one drop's flight from cell (r, c) to the Bag (or lands it at once with Simple drops)
function UM.Fly(key, n, r, c, k)
  local v = UM.v
  if TCF.db.ui.mineSimpleDrops then UM.Landed(key, n); return nil end
  local f, oldest
  for _, it in ipairs(v.fly) do
    if not it.on then f = it; break end
    if not oldest or it.age > oldest.age then oldest = it end
  end
  if not f then
    f = oldest
    -- the oldest lands at once to make room ((v2, step 7) a curio in the Journal, UI_MineJournal.lua)
    if f.journal and UM.JournalLanded then UM.JournalLanded(f) else UM.Landed(f.key, f.n) end
  end
  local gx, gy = UM.CellXY(r, c)
  f.x0, f.y0 = UM.GridToRoot(gx, gy)
  f.x1, f.y1 = v.bagX or 30, v.bagY or 452
  f.on, f.age, f.delay, f.key, f.n, f.gem, f.trailT, f.journal = true, 0, (k or 0) * 0.07, key, n, isGem(key), 0, nil
  f.tex:SetTexture(iconOf(key)); f.tex:SetTexCoord(0.08, 0.92, 0.08, 0.92)
  f.tex.jfile = nil; f.tex:SetVertexColor(1, 1, 1); f.tex:SetAlpha(1)
  f.tex:ClearAllPoints(); f.tex:SetPoint("CENTER", v.flyLayer, "TOPLEFT", f.x0, -f.y0)
  f.tex:SetSize(24, 24)
  f.tex:Show()
  return f
end

local O_TRAIL = { color = { 1, 0.82, 0.3 } }
function UM.RenderHaul(e)
  local v = UM.v
  -- drops in flight: an arc into the Bag
  for _, f in ipairs(v.fly) do
    if f.on then
      if f.delay > 0 then f.delay = f.delay - e
      else
        f.age = f.age + e
        local p = min(1, f.age / UM.FLY_DUR)
        local q = MK.Ease.inOut(p)
        local x = f.x0 + (f.x1 - f.x0) * q
        local y = f.y0 + (f.y1 - f.y0) * q - sin(p * pi) * UM.FLY_ARC
        local tx = f.tex
        tx:ClearAllPoints(); tx:SetPoint("CENTER", v.flyLayer, "TOPLEFT", x, -y)
        local z = 24 + 10 * sin(p * pi)
        tx:SetSize(z, z)
        if f.gem then
          f.trailT = f.trailT - e
          if f.trailT <= 0 then f.trailT = 0.03; v.P2:Emit(x, y, 1, "trail", O_TRAIL) end
        end
        if p >= 1 then
          f.on = false; tx:Hide()
          if f.journal and UM.JournalLanded then UM.JournalLanded(f) else UM.Landed(f.key, f.n) end
        end
      end
    end
  end
  v.P2:Update(e)
  -- the Bag bumps when something lands
  if (v.bagBump or 0) > 0 then
    v.bagBump = max(0, v.bagBump - e)
    local z = 44 * (1 + 0.22 * sin((1 - v.bagBump / 0.25) * pi))
    v.bagBtn.icon:SetSize(z, z)
  end
  -- "+1" badges fade
  for _, s in ipairs(v.haulSlots) do
    if s.badgeT > 0 then
      s.badgeT = s.badgeT - e
      if s.badgeT <= 0 then s.badge:Hide() else s.badge:SetAlpha(min(1, s.badgeT / 0.3)) end
    end
  end
  if v.haulDirty then v.haulDirty = nil; UM.RefreshHaul() end
  -- the first-time card
  if v.cardT > 0 then
    v.cardT = v.cardT - e
    if v.cardT <= 0 then
      v.card:Hide()
      if v.cardN > 0 then UM.NextCard() end
    else
      v.card:SetAlpha(min(1, v.cardT / 0.3, (UM.CARD_SECS + 0.2 - v.cardT) / 0.2))
    end
  end
  -- the hint, a few times a second
  v.hintT = (v.hintT or 0) - e
  if v.hintT <= 0 then
    v.hintT = 0.25
    UM.SetHint(UM.HintNow(v, v.m))
  end
end

function UM.RefreshHaul()
  local v = UM.v
  local mats = bag()
  for i, s in ipairs(v.haulSlots) do
    local key = v.haul[i]
    if key and s.allowed ~= false then
      if s.key ~= key then
        s.key = key
        s.icon:SetTexture(iconOf(key))
        setText(s.label, nameOf(key))
      end
      setText(s.count, short(mats[key] or 0))
      if s.badgeT > 0 then setText(s.badge, "+" .. (s.badgeN or 1)); s.badge:SetAlpha(1); s.badge:Show() else s.badge:Hide() end
      setShown(s, true)
    else
      s.key = nil
      setShown(s, false)
    end
  end
  setText(v.tripText, "Last finds this trip: " .. TCF.Commas(v.trip or 0))
  if v.simpleCheck then v.simpleCheck:SetChecked(TCF.db.ui.mineSimpleDrops and true or false) end
end

---------------------------------------------------------------- the miner's events (hooks UI_Mine.lua calls)
UM.dropK = 0
function UM.OnDrop(v, m, ev)
  local key, n = ev.a, ev.b or 1
  -- drops from one block leave one after another
  if UM.dropAt ~= v.t then UM.dropAt, UM.dropK = v.t, 0 else UM.dropK = UM.dropK + 1 end
  local k = UM.dropK
  UM.Float("+" .. n .. " " .. nameOf(key), ev.r - k * 0.45, ev.c, isGem(key) and UM.GOLDC or nil)
  local mm = MN.MAT[key]
  if mm and mm.group == "gems" then v.cat:SetFaceFor("sparkle", 2.5)
  elseif mm and mm.group == "ore" then v.cat:SetFaceFor("happy", 1.2) end
  UM.Fly(key, n, ev.r, ev.c, k)
  -- the first time a good drops: a short card about what it is for
  local sv = m.sv
  if mm and not (sv.seenMats and sv.seenMats[key]) then
    sv.seenMats = sv.seenMats or {}
    sv.seenMats[key] = true
    UM.QueueCard(key)
  end
  if key == "mn_copper" then UM.Tip(m, "vein") end
  v.panelDirty = true
end
function UM.OnBreak(v, m, ev, d)
  UM.Tip(m, "dig")
  if (m.holdCount or 0) >= 2 or m.sv.stats.blocks >= 20 then UM.Tip(m, "hold") end
  if ev.r < m.r or m.claim:Ladder(ev.r, ev.c) or m.sv.stats.blocks >= UM.CLIMB_DONE then UM.Tip(m, "climb") end
end
-- a cat that comes back up with Go to camp knows its way: the climbing hint goes too
UM.CLIMB_DONE = 150   -- (and after this many blocks, however the cat got around)
function UM.OnTravel(v, m, ev) UM.Tip(m, "climb") end
function UM.OnChest(v, m, ev)
  if ev.a == "burrow" then
    UM.Tip(m, "chest")
    -- the kobolds' candles: chosen, ready to place
    m:Select("candle")
    v.panelDirty = true
  end
end
function UM.OnPlace(v, m, ev)
  if ev.a == "candle" or ev.a == "lantern" then UM.Tip(m, "lamp") end
end
function UM.OnAttach(v, m)
  v.haulDirty = true
  UM.TintPick()
end

---------------------------------------------------------------- the first-time cards
function UM.QueueCard(key)
  local v = UM.v
  if v.cardN >= 8 then return end
  v.cardN = v.cardN + 1
  v.cardQ[v.cardN] = key
  if v.cardT <= 0 then UM.NextCard() end
end
-- the first-time card's line (282 px, two lines at most; the tests measure it): the Bag row's shorter
-- Used for line where there is one (the tooltips give the whole line)
function UM.CardLine(key)
  local short = not MN.ABOUT[key] and MN.USES_SHORT[key]
  local line = short and ("Used for: " .. short .. ".") or MN.UseLine(key) or "A good from the mine."
  -- (every mine good sells in the Bag's Mine section, MineTrade.lua; TCF.MatSellable stays false for them,
  -- it is the plain flat-price sale)
  if MN.SellSecs and MN.SellSecs(key) > 0 then line = line .. " Sells for Trade Gold." end
  return line
end
function UM.NextCard()
  local v = UM.v
  if v.cardN <= 0 then return end
  local key = v.cardQ[1]
  for i = 1, v.cardN - 1 do v.cardQ[i] = v.cardQ[i + 1] end
  v.cardQ[v.cardN] = nil
  v.cardN = v.cardN - 1
  local m = matOf(key)
  v.card.icon:SetTexture(iconOf(key))
  v.card.title:SetText("New: " .. nameOf(key))
  v.card.line:SetText(UM.CardLine(key))
  v.card.key = key
  v.card:SetAlpha(0); v.card:Show()
  v.cardT = UM.CARD_SECS + 0.2
end

---------------------------------------------------------------- the first five minutes (design section 9)
UM.HINTS = {
  dig = "Click the grass under your cat.",
  hold = "Hold to keep digging.",
  vein = "Copper Ore comes in veins. Follow it.",
  climb = "Hold on the block above you. Your cat hangs a ladder.",
  lamp = "Right-click to place a candle. Lamps stay lit and show ore.",
  -- (M5, design 9.6) once the Miner's Pick is made, the card points outside the mine
  badge = "Your goods are in the Bag. Look for the pick badge on recipes.",
}
-- marks a hint done (it never comes back)
function UM.Tip(m, key)
  local sv = m.sv
  if sv.tips and sv.tips[key] then return end
  sv.tips = sv.tips or {}
  sv.tips[key] = true
end
local NO_TIPS = {}
-- (M5 review) the pick badge hint steps aside after this many more blocks, for a player who never opens the Bag
UM.BADGE_BLOCKS = 150
function UM.HintNow(v, m)
  if not m then return "" end
  -- (M5 review) nothing to point at while the Map or the camp card covers the playfield
  if v.mapShown or v.campShown or v.journalShown or v.welcomeShown then return "" end
  local sv = m.sv
  local tips = sv.tips or NO_TIPS
  local H = UM.HINTS
  if not tips.dig then return sv.stats.blocks == 0 and H.dig or "" end
  if not tips.hold then return H.hold end
  if tips.chest and not tips.lamp then return H.lamp end
  if not tips.vein then
    -- once the copper streak shows in the light
    local cu = MN.B.o_copper
    for i = 1, v.nGlints do
      local s = v.glints[i]
      if s.id == cu then return H.vein end
    end
  end
  if not tips.climb and m.r >= 3 then return H.climb end
  if not tips.bag and (tonumber(sv.up and sv.up.pick) or 1) >= 2 then
    -- from the first time it shows, for UM.BADGE_BLOCKS blocks or until the Bag's Mine tab opens
    local blocks = tonumber(sv.stats.blocks) or 0
    local at = tonumber(tips.badgeAt)
    if not at then sv.tips.badgeAt = blocks; at = blocks end
    if blocks - at < UM.BADGE_BLOCKS then return H.badge end
  end
  return ""
end

---------------------------------------------------------------- the side panel
-- what the panel reads, as one number (the cat's row, the deepest row, the pick and upgrades, the camp,
-- every mine good in the Bag)
function UM.PanelSig(m)
  local sv = m.sv
  local up = sv.up
  local s = m.r * 131 + m.c * 0.0137 + (sv.stats.deepest or 0) * 7 + (up.pick or 1) * 1009 + (up.whet or 0) * 10007 + (up.lamp or 0) * 3 + (up.haft or 0) * 5
  -- (v2, step 6) this layer's Mastery (its blocks: the power line follows each rank)
  if m.r >= 0 and MN.MasteryBlocks then s = s + MN.MasteryBlocks(sv, m.claim:LayerAt(m.r, m.c)) * 0.0991 end
  local camp = type(sv.camp) == "table" and sv.camp or nil
  if camp then for i, b in ipairs(MN.CAMP) do s = s + (tonumber(camp[b.key]) or 0) * (i * 100003) end end
  -- (M3) anything handed in, made or set out at the camp
  s = s + (TCF.mineCampRev or 0) * 7.77
  -- (1.9.1, M5) First steps, and whether this cat has the Trade Gold the goal takes (UI_MineGoals.lua keeps it)
  local f = sv.first
  if type(f) == "table" then
    s = s + (tonumber(f.copper) or 0) * 0.917 + (f.chest and 0.113 or 0) + (f.candle and 0.0571 or 0) + (f.gilly and 0.0313 or 0)
      + (f.done and 0.271 or 0) + (f.dig and 0.0191 or 0)
  end
  if (tonumber(sv.stats.blocks) or 0) > 0 then s = s + 0.0371 end
  local gn = UM.v and UM.v.goalGold
  if gn and gn > 0 and (tonumber(TCF:ProfState().gold) or 0) >= gn then s = s + 0.6173 end
  local mats = bag()
  for i, mt in ipairs(MN.MATS) do s = s + (mats[mt.key] or 0) * (i + 0.5) end
  -- (v2, step 5) a Deep pick's own goods (the NEXT bars)
  local _, cost = MN.NextGoal(sv)
  if cost then
    for k in pairs(cost) do
      local mt = rawget(MN.MAT, k)
      if mt and mt.deep then s = s + (mats[k] or 0) * 0.731 end
    end
  end
  return s
end
function UM.PanelChanged(v, m)
  return UM.PanelSig(m) ~= v.panelSig or m.selected ~= v.panelSel or bag() ~= v.panelMats
end
-- (v2) the swings layer L's own rock takes with power, at its top row and its bottom row
UM.HIT_LINE_CHARS = 36   -- a hit line's letters that fit in 200 px of the small font
UM.WHERE_TITLE_MAX = 30  -- (V3 review) the top-left line keeps a Deep's name up to this many letters
UM.SIGN_SUB_CHARS = 50   -- (final review) the sign's "where, Deepest" line: 270 px of the small font at about 5.4 px a letter
-- the sign's line: "Fargodeep Copper Seams, row 55. Deepest: row 305"; the layer's short name when that is too long
-- ("Deep 17, row 1,086. Deepest: row 1,091"), rows with commas as on the Ladder and the Map
function UM.SignLine(L, r, deepest)
  local Ld = L and MN.Layer(L)
  local at = r >= 0 and (", row " .. TCF.Commas(r)) or ""
  local deep = TCF.Commas(max(0, tonumber(deepest) or 0))
  local line = string.format("%s%s. Deepest: row %s", Ld and MN.LayerTitle(L) or "At the camp", at, deep)
  if Ld and #line > UM.SIGN_SUB_CHARS then line = string.format("%s%s. Deepest: row %s", Ld.short or Ld.name, at, deep) end
  return line
end
UM.HUD_LINE_CHARS = 80   -- (v2) the compact HUD's pick line: the letters that fit its 440 px
function UM.LayerSwings(L, power)
  local lay = MN.Layer(L)
  local id = MN.B[lay.rock[1][1]]
  return MN.Hits(MN.BlockH(id, lay.top, L), power), MN.Hits(MN.BlockH(id, lay.bottom, L), power)
end
-- "1 swing", "5-7 swings", "6,017-7,521 swings" (bare: no word, for the HUD)
function UM.SwingsRange(a, b, bare)
  local n = a == b and UM.Count(a) or (UM.Count(a) .. "-" .. UM.Count(b))
  if bare then return n end
  return n .. ((a == b and a == 1) and " swing" or " swings")
end
-- the panel's "Below" hit line, short enough for UM.HIT_LINE_CHARS: a long line takes the layer's first word
-- ("Below, Blackrock: 104-130 swings."), a Deep keeps its number ("Below, Deep 100: 12,345-15,432 swings."), and
-- past that the fewest swings only ("Deep 200: 25.5 septillion+ swings.")
function UM.BelowLine(below, a, b)
  local name = below.short or below.name
  local line = string.format("Below, %s: %s.", name, UM.SwingsRange(a, b))
  if #line <= UM.HIT_LINE_CHARS then return line end
  if not below.deep then name = name:match("^(%S+)") end
  line = string.format("Below, %s: %s.", name, UM.SwingsRange(a, b))
  if #line <= UM.HIT_LINE_CHARS then return line end
  line = string.format("Below, %s: %s+ swings.", name, UM.Count(a))
  if #line <= UM.HIT_LINE_CHARS then return line end
  return string.format("%s: %s+ swings.", name, UM.Count(a))
end
function UM.RefreshPanel()
  local v = UM.v
  local m = v.m
  if not m then return end
  local sv = m.sv
  local mats = bag()
  -- the sign: where the cat is
  local L = m.r >= 0 and m.claim:LayerAt(m.r, m.c) or 0
  local Ld = MN.Layer(L)
  v:SetSign(nil, UM.SignLine(Ld and L, m.r, sv.stats.deepest))
  -- (M5 review) at the camp (L 0) the layer below is the first one, the Elwynn Topsoil
  local nb = MN.Layer(L + 1)
  -- (V3 review) in the Deeps the mockup's shorter form, "Deep 2: Crystal Hollows, Deep 3 (row 486) below", and
  -- without the name once a numeral makes it long (UM.WHERE_TITLE_MAX letters fit the plate's 360 px)
  local wtext
  if Ld and Ld.deep then
    local t = MN.LayerTitle(L)
    if #t > UM.WHERE_TITLE_MAX then t = Ld.short end
    wtext = nb and string.format("%s, Deep %d (row %s) below", t, nb.deep, TCF.Commas(nb.top)) or (t .. ". Bedrock below.")
  else
    wtext = nb and string.format("%s. Below: %s (row %s)", Ld and MN.LayerTitle(L) or "The camp", MN.LayerTitle(L + 1), TCF.Commas(nb.top)) or (Ld and Ld.name .. ". Bedrock below." or "")
  end
  setText(v.where, wtext)
  -- the pick
  local up = sv.up
  local pick = MN.Pick(up.pick) or MN.PICKS[1]
  local Lh = max(1, L)
  -- (v2, step 6) the power here: the pick, its Whetstone, the Forge Stars and this layer's Mastery; the stars by its name
  local power = m:Power(Lh)
  local stars = MN.StarTotal and MN.StarTotal(sv) or 0
  setText(v.pickName, pick.name)
  setShown(v.pickStar, stars > 0); setShown(v.pickStarN, stars > 0)
  if stars > 0 then setText(v.pickStarN, tostring(stars)) end
  -- (1.9.1 review) "Whetstone 0/5", so a Deep pick's power and its Whetstone stay on one line
  setText(v.pickSub, string.format("power %s, Whetstone %d/%d", UM.PowerText(power), up.whet, MN.N.WHET_MAX))
  local here = MN.Layer(Lh)
  local rockId = MN.B[here.rock[1][1]]
  local rockName = MN.BLOCKS[rockId].name
  -- (v2) the swings the layer's rock takes, top to bottom: a block takes them however many
  local h1, h2 = UM.LayerSwings(Lh, power)
  local hudPick, hudBelow = string.format("%s: %s %s", pick.name, rockName, UM.SwingsRange(h1, h2)), ""
  local below = MN.Layer(Lh + 1)
  if below then
    local a, b = UM.LayerSwings(Lh + 1, m:Power(Lh + 1))
    hudBelow = string.format(", %s below %s", MN.BLOCKS[MN.B[below.rock[1][1]]].name, UM.SwingsRange(a, b, true))
  end
  -- (v2) a layer reached before its pick: the pick that pays its TapCoins (the panel's depth line, and in
  -- the compact HUD in place of the layer count; the rock below gives way when the line would not fit)
  local wL, wCoins, wPick = TCF:MineLayerCoinsWaiting()
  if wL then
    local pays = string.format("%s pays %s TapCoins", wPick.name, TCF.Commas(wCoins))
    if #hudPick + #hudBelow + 3 + #pays > UM.HUD_LINE_CHARS then hudBelow = "" end
    setText(v.hudPick, hudPick .. hudBelow .. ".  |cffffd24d" .. pays .. "|r")
  else
    local count = Lh > MN.NAMED and string.format(".  Deep %d", Lh - MN.NAMED) or string.format(".  Layer %d", Lh)
    if #hudPick + #hudBelow + #count > UM.HUD_LINE_CHARS then hudBelow = "" end
    setText(v.hudPick, hudPick .. hudBelow .. count)
  end
  -- the depth bar
  local nSeg = #v.depthSegs
  for i, t in ipairs(v.depthSegs) do t:SetAlpha(sv.reached[i] and 1 or 0.35) end
  -- (v2, step 5) the Deeps' segment: the colour of the Deep the cat is in (or the first)
  local dl = MN.Layer(max(MN.NAMED + 1, Lh))
  if v.depthDeepCol ~= dl.color then
    v.depthDeepCol = dl.color
    v.depthSegs[nSeg]:SetColorTexture(dl.color[1], dl.color[2], dl.color[3], 1)
  end
  v.depthMark:ClearAllPoints()
  v.depthMark:SetPoint("TOP", v.depthSegs[min(nSeg, Lh)], "BOTTOM", 0, -2)
  if wL then
    local wl = MN.Layer(wL)
    setText(v.depthText, string.format("|cffffd24dThe %s pays the %s TapCoins for %s.|r", wPick.name, TCF.Commas(wCoins), wl.short or wl.name))
  elseif Lh > MN.NAMED then
    setText(v.depthText, string.format("Depth: Deep %d, %s, row %s", Lh - MN.NAMED, Ld and Ld.name or "", TCF.Commas(m.r)))
  else
    setText(v.depthText, string.format("Depth: layer %d of %d, then the Deeps%s", Lh, #MN.LAYERS, m.r < 0 and " (at the camp)" or ""))
  end
  refreshItems(v.items, m)
  refreshItems(v.hudItems, m)
  v.haulDirty = true
  UM.TintPick()
  v.panelSig, v.panelSel, v.panelMats = UM.PanelSig(m), m.selected, mats
end

-- (1.9.1, M5) the swings here and in the layer below, for the pick's tooltip and the block readout: here, below (lines)
function UM.HitLines(m)
  local L = m.r >= 0 and m.claim:LayerAt(m.r, m.c) or 0
  local Lh = max(1, L)
  local h1, h2 = UM.LayerSwings(Lh, m:Power(Lh))
  local here = string.format("Here: %s.", UM.SwingsRange(h1, h2))
  local below = MN.Layer(Lh + 1)
  if not below then return here, "Bedrock below." end
  local a, b = UM.LayerSwings(Lh + 1, m:Power(Lh + 1))
  return here, UM.BelowLine(below, a, b)
end
function UM.PickTip(tt)
  local v = UM.v
  local m = v and v.m
  if not m then return end
  local sv = m.sv
  local pick = MN.Pick(sv.up.pick) or MN.PICKS[1]
  tt:AddLine(pick.name, 1, 0.82, 0)
  local here, below = UM.HitLines(m)
  tt:AddLine("The rock of this layer, top to bottom:", 1, 1, 1, true)
  tt:AddLine(here, 0.44, 0.88, 0.44)
  tt:AddLine(below, 0.75, 0.75, 0.75)
  -- (1.9.1, M6) the Mining family's tie with the mine (Miner:SwingTime)
  if TCF.MainProf and TCF:MainProf() == "mining" then
    local cl = TCF.CLASS_BY_KEY and TCF.CLASS_BY_KEY[TCF.db.class]
    tt:AddLine(string.format("Your %s swings 10%% faster here, as Warriors and Paladins do: a swing takes %.2f s.", cl and cl.name or "cat", m:SwingTime()), 0.45, 1, 0.45, true)
  end
  tt:AddLine("A better pick takes fewer swings. Click to see your pick at Gilly's stall up top: its Whetstone, this layer's Mastery and what comes next.", 0.6, 0.8, 1, true)
end

---------------------------------------------------------------- Bag: Mine goods
function UM.OpenBag()
  local v = UM.v
  local win = TCF.window
  if v and v:IsOpen() then v:Close() end
  if not win then return end
  win.bagTab = "mine"
  win.bagScroll = 0
  if win.profBag then win.profBag:Show() end
  if win.profMonument then win.profMonument:Hide() end
  if win.Refresh then win:Refresh() end
  -- the badge hint is done only once it could show (the Miner's Pick made); the Bag opened before that
  -- leaves it to come
  local m = TCF:Miner()
  if (tonumber(m.sv.up and m.sv.up.pick) or 1) >= 2 then UM.Tip(m, "bag") end
end

---------------------------------------------------------------- the Map: the box you have explored
-- (v2, step 5) the explored box (proposal 2.2): every chunk with something dug in it, with the cat, the camp and a
-- margin round them, from the sky down. Drag to pan, the mouse wheel zooms (from the whole box to about 6 px a
-- cell), and a depth ruler down the left side marks the rows, with the layers' and Deeps' names down the right.
-- The tunnels are drawn in pieces of 32 x 32 chunks (512 x 512 cells), each a frame of its own with its
-- rectangles; only the pieces something was dug in since the Map last looked are made again (MineSave's
-- Claim:Write marks them), and only the pieces, bands, pins and labels in view are shown.
local MAP_PAD, MAP_TOP, MAP_BOTTOM, MAP_RULER = 8, 26, 20, 38
local PIECE = 32                       -- chunks a side
local PIECE_CELLS = PIECE * MN.CHUNK   -- 512
UM.MAP_PIECE = PIECE
UM.MAP_MARGIN = 32                     -- cells of rock shown round the explored box
UM.MAP_MIN_W, UM.MAP_MIN_H = 160, 72   -- the box is never smaller than this (cells)
UM.MAP_CELL_PX = 6                     -- the closest zoom: about this many pixels a cell
UM.MAP_FOOT = "Drag to look around, the mouse wheel zooms. Click to close."
UM.MAP_LABELS, UM.MAP_TICKS, UM.MAP_BANDS, UM.MAP_PINS = 14, 16, 24, 12
UM.MAP_MARKS = 24   -- (v2, step 6) depth marker signs on the Map at once
-- (v2, step 6) the Mastery medals' colours: bronze, silver, gold, glowing (MN.MASTERY_MEDAL_AT)
UM.MEDAL_COLORS = { { 0.8, 0.5, 0.25 }, { 0.78, 0.8, 0.86 }, { 1, 0.8, 0.25 }, { 1, 0.95, 0.6 } }
function UM.BuildMap(v)
  local U = TCF.UI
  local f = CreateFrame("Frame", nil, v.field)
  f:SetAllPoints(v.field); level(f, v.field, 40)
  f:EnableMouse(true)
  if f.EnableMouseWheel then f:EnableMouseWheel(true) end
  f:Hide()
  local bg = f:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0.03, 0.025, 0.03, 0.97)
  local title = U.Text(f, "GameFontNormal", "Map of the Fargodeep Claim", "LEFT"); title:SetPoint("TOPLEFT", MAP_PAD, -7)
  local foot = U.Text(f, "GameFontDisableSmall", UM.MAP_FOOT, "LEFT")
  foot:SetPoint("BOTTOMLEFT", MAP_PAD, 5); foot:SetWidth(UM.FIELD_W - 2 * MAP_PAD)
  local clip = CreateFrame("Frame", nil, f)
  local cw, ch = UM.FIELD_W - 2 * MAP_PAD - MAP_RULER, UM.FIELD_H - MAP_TOP - MAP_BOTTOM
  clip:SetSize(cw, ch); clip:SetPoint("TOPLEFT", MAP_PAD + MAP_RULER, -MAP_TOP)
  MK.Clip(clip)
  local content = CreateFrame("Frame", nil, clip)
  content:SetSize(1, 1)
  local mapv = { frame = f, clip = clip, content = content, cw = cw, ch = ch, runs = {}, nRuns = 0, zoom = 1, foot = foot,
    pieces = {}, piecePool = {}, nPool = 0, bands = {}, labels = {}, ticks = {}, tickText = {}, pins = {}, grain = 1 }
  -- the sky over the grass (a strip as wide as the box) and the grass line
  local sky = content:CreateTexture(nil, "BACKGROUND", nil, 0); sky:SetColorTexture(0.42, 0.62, 0.85, 1)
  local grass = content:CreateTexture(nil, "BACKGROUND", nil, 2); grass:SetColorTexture(0.36, 0.62, 0.22, 1)
  mapv.sky, mapv.grass = sky, grass
  -- the layers' bands: a pool, given to the layers in view
  for i = 1, UM.MAP_BANDS do
    local t = content:CreateTexture(nil, "BACKGROUND", nil, 1); t:Hide()
    mapv.bands[i] = t
  end
  -- (v2, step 6) a layer's Mastery medal: a strip down the band's left edge, bronze, silver, gold or glowing (one a band)
  mapv.medals = {}
  for i = 1, UM.MAP_BANDS do
    local t = content:CreateTexture(nil, "BACKGROUND", nil, 3); t:SetColorTexture(1, 1, 1, 1); t:Hide()
    local g = content:CreateTexture(nil, "BACKGROUND", nil, 4); g:SetTexture(ART .. "glow")
    if g.SetBlendMode then g:SetBlendMode("ADD") end
    g:SetVertexColor(1, 0.9, 0.5); g:Hide()
    mapv.medals[i] = { strip = t, glow = g }
  end
  local function pin(color, size)
    local t = content:CreateTexture(nil, "OVERLAY"); t:SetTexture(ART .. "props")
    local tc = UM.PROP_TC.pin; t:SetTexCoord(tc[1], tc[2], tc[3], tc[4]); t:SetSize(size, size); t:SetVertexColor(color[1], color[2], color[3])
    return t
  end
  -- (v2, step 6) the depth markers: a small sign at each marker in view (every step-th one when there are many)
  mapv.marks = {}
  for i = 1, UM.MAP_MARKS do
    local t = content:CreateTexture(nil, "OVERLAY"); t:SetTexture(ART .. "props")
    local tc = UM.PROP_TC.marker; t:SetTexCoord(tc[1], tc[2], tc[3], tc[4]); t:Hide()
    mapv.marks[i] = t
  end
  mapv.catPin = pin({ 1, 0.85, 0.3 }, 18)
  mapv.campPin = pin({ 1, 1, 1 }, 14)
  for i = 1, UM.MAP_PINS do mapv.pins[i] = pin({ 0.75, 0.55, 1 }, 12); mapv.pins[i]:Hide() end
  -- the depth ruler down the left (ticks and row numbers), the layers' names down the right
  local ruler = f:CreateTexture(nil, "ARTWORK"); ruler:SetColorTexture(1, 0.82, 0.3, 0.35)
  ruler:SetPoint("TOPLEFT", MAP_PAD + MAP_RULER - 2, -MAP_TOP); ruler:SetSize(1, ch)
  for i = 1, UM.MAP_TICKS do
    local t = f:CreateTexture(nil, "ARTWORK"); t:SetColorTexture(1, 0.82, 0.3, 0.6); t:SetSize(6, 1); t:Hide()
    local fs = U.Text(f, "GameFontDisableSmall", "", "RIGHT"); fs:SetWidth(MAP_RULER - 4); fs:Hide()
    if fs.SetWordWrap then fs:SetWordWrap(false) end
    mapv.ticks[i], mapv.tickText[i] = t, fs
  end
  for i = 1, UM.MAP_LABELS do
    local fs = U.Text(f, "GameFontHighlightSmall", "", "RIGHT"); fs:Hide()
    if fs.SetWordWrap then fs:SetWordWrap(false) end
    mapv.labels[i] = fs
  end
  -- drag to pan; a click that did not drag closes
  f:SetScript("OnMouseDown", function() UM.MapDragStart() end)
  f:SetScript("OnMouseUp", function() UM.MapDragEnd() end)
  f:SetScript("OnUpdate", function() if mapv.drag then UM.MapDragMove() end end)
  f:SetScript("OnMouseWheel", function(_, delta) UM.MapWheel(delta) end)
  v.map = mapv
end

-- the dug cells of one piece as rectangles (in the piece's own cells): each row's runs go across the piece's
-- chunks, and a run with the same ends as the one in the row above makes that rectangle a row taller (a shaft is
-- one rectangle, a wide room one). Nothing is ever left out: when a piece would need more than UM.MAP_MAX
-- rectangles, it is made again from 2 x 2 cells (then 4 x 4 ...), each drawn when any of its cells was dug.
local PA, PB, PK, CA, CB, CK = {}, {}, {}, {}, {}, {}
local PRES, PBITS = {}, {}
local function pieceRects(pc, sv, cl, px, py, g)
  local CH = MN.CHUNK
  local n, np = 0, 0
  local RR, RC, RW, RH = pc.rr, pc.rc, pc.rw, pc.rh
  for jy = 0, PIECE - 1 do
    local cy = py * PIECE + jy
    local nPres = 0
    if cy >= 0 then
      for ix = 0, PIECE - 1 do
        local ck = MN.ChunkKey(px * PIECE + ix, cy)
        if sv.dug[ck] then nPres = nPres + 1; PRES[nPres] = ix; PBITS[nPres] = cl:Bits("dug", ck) end
      end
    end
    if nPres == 0 then np = 0 else
      for lr = 0, CH - 1, g do
        local nc, runA, runB = 0, nil, nil
        for p = 1, nPres do
          local ix, bits = PRES[p], PBITS[p]
          for lc = 0, CH - 1, g do
            local lit = false
            for dr = 0, g - 1 do
              local b = (lr + dr) * CH + lc
              for dc = 0, g - 1 do if bits[b + dc] then lit = true; break end end
              if lit then break end
            end
            if lit then
              local sc = (ix * CH + lc) / g
              if runB and runB == sc - 1 then runB = sc
              else
                if runA then nc = nc + 1; CA[nc], CB[nc] = runA, runB end
                runA, runB = sc, sc
              end
            end
          end
        end
        if runA then nc = nc + 1; CA[nc], CB[nc] = runA, runB end
        local q = 1
        for k = 1, nc do
          local a, b = CA[k], CB[k]
          while q <= np and PB[q] < a do q = q + 1 end
          if q <= np and PA[q] == a and PB[q] == b then
            local id = PK[q]
            RH[id] = RH[id] + 1
            CK[k] = id
          else
            n = n + 1
            RR[n], RC[n], RW[n], RH[n] = (jy * CH + lr) / g, a, b - a + 1, 1
            CK[k] = n
          end
        end
        for k = 1, nc do PA[k], PB[k], PK[k] = CA[k], CB[k], CK[k] end
        np = nc
      end
    end
  end
  return n
end
local function pieceKey(px, py) return py * 8192 + px + 4096 end
-- (MineSave's Claim:Write) the piece of a chunk key: something in it changed
function MN.MapPieceOf(ck)
  local cx, cy = MN.KeyChunk(ck)
  return pieceKey(floor(cx / PIECE), floor(cy / PIECE))
end
-- one piece's rectangles worked out again, from grain g0 up (no texture is touched: a Map past UM.MAP_TOTAL is made
-- coarser before any texture is made for it)
local function measurePiece(mp, sv, cl, pk, g0)
  local py = floor(pk / 8192)
  local px = pk - py * 8192 - 4096
  local pc = mp.pieces[pk]
  if not pc then
    pc = mp.piecePool[mp.nPool]
    if pc then mp.piecePool[mp.nPool] = nil; mp.nPool = mp.nPool - 1
    else
      local fr = CreateFrame("Frame", nil, mp.content)
      fr:SetSize(PIECE_CELLS, PIECE_CELLS)
      pc = { frame = fr, tex = {}, rr = {}, rc = {}, rw = {}, rh = {}, n = 0, made = 0 }
    end
    mp.pieces[pk] = pc
  end
  pc.px, pc.py = px, py
  local g, n = g0 or 1, 0
  while true do
    n = pieceRects(pc, sv, cl, px, py, g)
    if n <= UM.MAP_MAX or g >= MN.CHUNK then break end
    g = g * 2
  end
  pc.grain, pc.n, pc.stale = g, n, true
  return pc
end
-- one piece's textures placed for its rectangles (textures reused, more only when it grows)
local function placePiece(mp, pk)
  local pc = mp.pieces[pk]
  local n, g = pc.n, pc.grain
  pc.stale = false
  for k = 1, n do
    local t = pc.tex[k]
    if not t then
      t = pc.frame:CreateTexture(nil, "ARTWORK")
      t:SetColorTexture(1, 0.84, 0.45, 1)
      pc.tex[k] = t
    end
    t:ClearAllPoints()
    t:SetPoint("TOPLEFT", pc.frame, "TOPLEFT", pc.rc[k] * g - 0.2, -(pc.rr[k] * g) + 0.2)
    t:SetSize(pc.rw[k] * g + 0.4, pc.rh[k] * g + 0.4)
    t:Show()
  end
  for k = n + 1, pc.made do pc.tex[k]:Hide() end
  pc.made = n
  if n == 0 then
    -- nothing dug in it any more: back to the pool
    pc.frame:Hide()
    mp.pieces[pk] = nil
    mp.nPool = mp.nPool + 1
    mp.piecePool[mp.nPool] = pc
  end
end
-- the explored box (cells): the dug chunks, the cat and the camp, a margin round them, at least MAP_MIN_W x MAP_MIN_H
local function exploredBox(mp, sv, m)
  local cx0, cx1, cy1 = huge, -huge, 0
  for ck in pairs(sv.dug) do
    local cx, cy = MN.KeyChunk(ck)
    if cx < cx0 then cx0 = cx end
    if cx > cx1 then cx1 = cx end
    if cy > cy1 then cy1 = cy end
  end
  local CH = MN.CHUNK
  local c0, c1 = min(MN.CAMP_COL, m.c), max(MN.MOUTH_COL, m.c)
  local r1 = max(0, m.r)
  if cx0 <= cx1 then c0, c1, r1 = min(c0, cx0 * CH), max(c1, cx1 * CH + CH - 1), max(r1, cy1 * CH + CH - 1) end
  c0, c1, r1 = c0 - UM.MAP_MARGIN, c1 + UM.MAP_MARGIN, r1 + UM.MAP_MARGIN
  if c1 - c0 + 1 < UM.MAP_MIN_W then local mid = floor((c0 + c1) / 2); c0, c1 = mid - UM.MAP_MIN_W / 2, mid + UM.MAP_MIN_W / 2 - 1 end
  if r1 + 1 < UM.MAP_MIN_H then r1 = UM.MAP_MIN_H - 1 end
  mp.c0, mp.c1, mp.r0, mp.r1 = c0, c1, UM.CAM_MIN, r1
  mp.W, mp.H = c1 - c0 + 1, r1 - UM.CAM_MIN + 1
end
-- the k-th map rectangle in cells: row, column, width, height (for the tests; pieces in key order)
local KEYS = {}
local function pieceList(mp)
  local n = 0
  for pk in pairs(mp.pieces) do n = n + 1; KEYS[n] = pk end
  for i = n + 1, #KEYS do KEYS[i] = nil end
  table.sort(KEYS)
  return KEYS, n
end
function UM.MapRect(k)
  local mp = UM.v.map
  local keys, n = pieceList(mp)
  for i = 1, n do
    local pc = mp.pieces[keys[i]]
    if k <= pc.n then
      local g = pc.grain
      return pc.py * PIECE_CELLS + pc.rr[k] * g, pc.px * PIECE_CELLS + pc.rc[k] * g, pc.rw[k] * g, pc.rh[k] * g
    end
    k = k - pc.n
  end
end
-- the pieces that changed since the Map last looked (all of them the first time, or for another claim) are made
-- again. -> rectangles in all, the coarsest grain
function UM.BuildMapRuns(all)
  local v = UM.v
  local mp = v.map
  local cl, sv = v.m.claim, v.m.sv
  if mp.claim ~= cl or all then
    for pk in pairs(mp.pieces) do
      local pc = mp.pieces[pk]
      pc.frame:Hide()
      mp.pieces[pk] = nil
      mp.nPool = mp.nPool + 1
      mp.piecePool[mp.nPool] = pc
    end
    mp.claim = cl
    cl.mapDirty = {}
    local nck = 0
    for ck in pairs(sv.dug) do cl.mapDirty[MN.MapPieceOf(ck)] = true; nck = nck + 1 end
    -- the first grain to try: about UM.MAP_PER_CHUNK rectangles a dug chunk at full detail, about half as many each
    -- time the grain doubles, one step finer than that guess (the loop below makes it coarser if it has to)
    local g = 1
    while g < MN.CHUNK and UM.MAP_PER_CHUNK * nck / g > UM.MAP_TOTAL do g = g * 2 end
    mp.floorGrain = max(1, g / 2)
  end
  local dirty = cl.mapDirty or {}
  cl.mapDirty = dirty
  mp.rebuilt = 0
  local fg = mp.floorGrain or 1
  for pk in pairs(dirty) do
    measurePiece(mp, sv, cl, pk, fg)
    mp.rebuilt = mp.rebuilt + 1
  end
  for pk in pairs(dirty) do dirty[pk] = nil end
  -- (final review) the whole Map's rectangles at most UM.MAP_TOTAL: past it every piece is made coarser (2 x 2 cells,
  -- then 4 x 4 ...) before any texture is made, so a heavy save's first opening never makes 100,000 textures
  local sum = 0
  for _, pc in pairs(mp.pieces) do sum = sum + pc.n end
  while sum > UM.MAP_TOTAL and fg < MN.CHUNK do
    fg = fg * 2
    sum = 0
    for pk, pc in pairs(mp.pieces) do
      if pc.grain < fg then measurePiece(mp, sv, cl, pk, fg) end
      sum = sum + pc.n
    end
  end
  mp.floorGrain = fg
  for pk, pc in pairs(mp.pieces) do
    if pc.stale then placePiece(mp, pk) end
  end
  -- the flat list of rectangles (the tests read it), the grain
  local keys, n = pieceList(mp)
  local total, grain = 0, 1
  for i = 1, n do
    local pc = mp.pieces[keys[i]]
    for k = 1, pc.n do total = total + 1; mp.runs[total] = pc.tex[k] end
    if pc.grain > grain then grain = pc.grain end
  end
  for i = total + 1, #mp.runs do mp.runs[i] = nil end
  mp.nRuns, mp.grain = total, grain
  mp.blocks = sv.stats.blocks
  return total, grain
end

-- the zoom's scale (pixels a cell): the whole box fits at zoom 1
local function mapScale(mp) return mp.base * mp.zoom end
-- the zoom steps: 1, 2, 4, ... until a cell is about UM.MAP_CELL_PX pixels
function UM.MapZoomMax(mp)
  local z = 1
  while mp.base * z * 2 <= UM.MAP_CELL_PX * 1.5 do z = z * 2 end
  return z
end
-- the layers' names and the ruler's numbers, made once each and kept (a drag places the Map every frame: no
-- string is made while it does, past the first time a name or number shows; both caches start again past 512)
local TITLE, TICK, nTitle, nTick = {}, {}, 0, 0
local function titleOf(L)
  local t = TITLE[L]
  if not t then
    if nTitle >= 512 then TITLE, nTitle = {}, 0 end
    t = MN.LayerTitle(L); TITLE[L] = t; nTitle = nTitle + 1
  end
  return t
end
local function tickOf(r)
  local t = TICK[r]
  if not t then
    if nTick >= 512 then TICK, nTick = {}, 0 end
    t = UM.Count(r); TICK[r] = t; nTick = nTick + 1
  end
  return t
end
-- a ruler step that keeps its numbers apart
local RULER_STEPS = { 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000, 100000, 200000, 500000, 1000000 }
-- a found landmark's pin (its chest dug), when it is in view -> the pins used
local function mapPin(mp, m, lm, np, vr0, vr1, vc0, vc1, pz)
  local rr, cc = lm.r + lm.chest[1], lm.c + lm.chest[2]
  if np < UM.MAP_PINS and rr >= vr0 and rr <= vr1 and cc >= vc0 and cc <= vc1
    and m.sv.dug[MN.ChunkKey(floor(cc / 16), floor(rr / 16))] and m.claim:Dug(rr, cc) then
    np = np + 1
    local p = mp.pins[np]
    p:ClearAllPoints(); p:SetPoint("BOTTOM", mp.content, "TOPLEFT", (cc - mp.c0) + 0.5, -(rr + 1 - mp.r0)); p:SetSize(12 * pz, 12 * pz); p:Show()
  end
  return np
end
-- (V3 review) the layers' bands. Each named layer in view has its own band, and so does each Deep while they all
-- fit the pool (UM.MAP_BANDS); past that the Deeps share a band per group of g (g from MAP_GROUP_STEPS, the groups
-- on whole multiples of g so a pan keeps them), in the colour of the group's first Deep and named "Deeps 21 to 30"
-- where it is tall enough, and the cat's own Deep always has a band of its own. Only a band's first and last layer
-- are asked for, so a deep box builds no layer table for the Deeps inside a group (no cache churn, no garbage).
UM.MAP_GROUP_STEPS = { 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000, 100000, 200000 }
UM.MAP_PIN_SCAN = 256                  -- the Deeps whose chest pin is looked at in a frame (nearest the view's middle)
UM.MAP_DEEP_LM_C = { -160, 172 }       -- the columns a Deep's landmark room can lie in (MN.DeepLandmark)
local GROUPT, nGroupT = {}, 0
local function groupTitle(k0, k1)
  local key = k0 * 262144 + (k1 - k0)
  local t = GROUPT[key]
  if not t then
    if nGroupT >= 512 then GROUPT, nGroupT = {}, 0 end
    t = "Deeps " .. UM.Count(k0) .. " to " .. UM.Count(k1); GROUPT[key] = t; nGroupT = nGroupT + 1
  end
  return t
end
-- one band for layers i0 to i1 (one layer, or a group of Deeps) -> the bands and labels used
local function placeBand(mp, nb, nl, i0, i1, s, vr0, vr1, top, shade)
  if nb >= UM.MAP_BANDS then return nb, nl end
  local lay = MN.Layer(i0)
  if not lay then return nb, nl end
  local rtop = lay.top
  local rbot = i1 == i0 and lay.bottom or (MN.DEEP_TOP + MN.DEEP_ROWS * (i1 - MN.NAMED) - 1)
  nb = nb + 1
  local t = mp.bands[nb]
  local c = lay.color
  shade = shade or 0.45
  t:SetColorTexture(c[1] * shade, c[2] * shade, c[3] * shade, 1)
  t.i0, t.i1, t.rtop, t.rbot = i0, i1, rtop, rbot
  local r0 = mp.r0
  local br0 = max(rtop, 0)
  local br1 = min(rbot, mp.r1)
  -- (v2, step 6) a single layer's Mastery medal down the band's left edge (4 px on screen; the glow for rank 20)
  local md = mp.medals and mp.medals[nb]
  local medal = (md and i1 == i0 and mp.sv) and MN.MasteryMedal(MN.LayerMastery(mp.sv, i0)) or 0
  if br1 >= br0 then
    t:ClearAllPoints(); t:SetPoint("TOPLEFT", mp.content, "TOPLEFT", 0, -(br0 - r0)); t:SetSize(mp.W, br1 - br0 + 1); t:Show()
    if medal > 0 then
      local mc = UM.MEDAL_COLORS[medal]
      local x0 = mp.left - mp.c0
      md.strip:SetVertexColor(mc[1], mc[2], mc[3], 1)
      md.strip:ClearAllPoints(); md.strip:SetPoint("TOPLEFT", mp.content, "TOPLEFT", x0, -(br0 - r0)); md.strip:SetSize(4 / s, br1 - br0 + 1)
      md.strip:Show()
      if medal >= #UM.MEDAL_COLORS then
        md.glow:ClearAllPoints(); md.glow:SetPoint("TOPLEFT", mp.content, "TOPLEFT", x0 - 6 / s, -(br0 - r0)); md.glow:SetSize(16 / s, br1 - br0 + 1)
        md.glow:Show()
      else md.glow:Hide() end
    end
  else t:Hide() end
  if md and (medal == 0 or br1 < br0) then md.strip:Hide(); md.glow:Hide() end
  t.medal = medal
  -- its name at the middle of what shows of it
  local mid = (max(rtop, vr0) + min(rbot + 1, vr1)) / 2
  local y = MAP_TOP + (mid - top) * s
  if nl < UM.MAP_LABELS and (rbot - rtop + 1) * s >= 10 and y > MAP_TOP + 6 and y < UM.FIELD_H - MAP_BOTTOM - 6 then
    nl = nl + 1
    local fs = mp.labels[nl]
    setText(fs, i1 == i0 and titleOf(i0) or groupTitle(i0 - MN.NAMED, i1 - MN.NAMED))
    fs:ClearAllPoints(); fs:SetPoint("RIGHT", mp.frame, "TOPRIGHT", -MAP_PAD - 4, -y); fs:Show()
  end
  return nb, nl
end
local function placeBands(mp, m, L, Lend, s, vr0, vr1, top)
  local NAMED = MN.NAMED
  local nb, nl = 0, 0
  for i = L, min(Lend, NAMED) do nb, nl = placeBand(mp, nb, nl, i, i, s, vr0, vr1, top) end
  local k0, k1 = max(1, L - NAMED), Lend - NAMED
  if k1 < k0 then return nb, nl end
  local room = UM.MAP_BANDS - nb
  if k1 - k0 + 1 <= room then
    for k = k0, k1 do nb, nl = placeBand(mp, nb, nl, NAMED + k, NAMED + k, s, vr0, vr1, top) end
    return nb, nl
  end
  -- groups of g Deeps, two bands kept for the cat's own Deep splitting its group
  local g
  for _, st in ipairs(UM.MAP_GROUP_STEPS) do
    if floor((k1 - 1) / st) - floor((k0 - 1) / st) + 1 <= room - 2 then g = st; break end
  end
  g = g or ceil((k1 - k0 + 1) / max(1, room - 3))
  local kc = (m.r >= MN.DEEP_TOP) and (MN.LayerOfRow(m.r) - NAMED) or -1
  local a = floor((k0 - 1) / g) * g + 1
  while a <= k1 do
    local ga, gb = max(a, k0), min(a + g - 1, k1)
    -- (neighbouring groups a shade apart, since a group of 5 or more always starts on the same theme)
    local shade = floor((a - 1) / g) % 2 == 0 and 0.45 or 0.33
    if kc >= ga and kc <= gb then
      if kc > ga then nb, nl = placeBand(mp, nb, nl, NAMED + ga, NAMED + kc - 1, s, vr0, vr1, top, shade) end
      nb, nl = placeBand(mp, nb, nl, NAMED + kc, NAMED + kc, s, vr0, vr1, top)
      if kc < gb then nb, nl = placeBand(mp, nb, nl, NAMED + kc + 1, NAMED + gb, s, vr0, vr1, top, shade) end
    else
      nb, nl = placeBand(mp, nb, nl, NAMED + ga, NAMED + gb, s, vr0, vr1, top, shade)
    end
    a = a + g
  end
  return nb, nl
end
-- places the Map for its zoom and pan (the view's middle at mp.vc, mp.vr), showing only what is in view
function UM.PlaceMap()
  local v = UM.v
  local mp = v.map
  local m = v.m
  local s = mapScale(mp)
  mp.content:SetScale(s)
  local visW, visH = mp.cw / s, mp.ch / s
  -- the view's middle stays inside the box (where the whole box fits, it is centred; the asked-for middle is kept
  -- for when the view zooms in again)
  local hw, hh = visW / 2, visH / 2
  local vc, vr
  if visW >= mp.W then vc = mp.c0 + mp.W / 2 else vc = max(mp.c0 + hw, min(mp.c1 + 1 - hw, mp.vc)) end
  if visH >= mp.H then vr = mp.r0 + mp.H / 2 else vr = max(mp.r0 + hh, min(mp.r1 + 1 - hh, mp.vr)) end
  mp.dvc, mp.dvr = vc, vr                     -- the middle shown (a drag starts from it)
  local left, top = vc - hw, vr - hh          -- the cell at the view's top-left corner
  mp.left, mp.top, mp.visW, mp.visH = left, top, visW, visH
  -- the content's origin is the box's top-left cell
  mp.content:ClearAllPoints(); mp.content:SetPoint("TOPLEFT", mp.clip, "TOPLEFT", mp.c0 - left, -(mp.r0 - top))
  mp.content:SetSize(mp.W, mp.H)
  local c0, r0 = mp.c0, mp.r0
  mp.sky:ClearAllPoints(); mp.sky:SetPoint("TOPLEFT", mp.content, "TOPLEFT", 0, 0); mp.sky:SetSize(mp.W, -UM.CAM_MIN)
  mp.grass:ClearAllPoints(); mp.grass:SetPoint("TOPLEFT", mp.content, "TOPLEFT", 0, -(0 - r0)); mp.grass:SetSize(mp.W, 1)
  -- the pieces in view
  local vr0, vr1, vc0, vc1 = top, top + visH, left, left + visW
  for _, pc in pairs(mp.pieces) do
    local pr0, pc0 = pc.py * PIECE_CELLS, pc.px * PIECE_CELLS
    local on = pr0 < vr1 and pr0 + PIECE_CELLS > vr0 and pc0 < vc1 and pc0 + PIECE_CELLS > vc0
    if on then
      pc.frame:ClearAllPoints(); pc.frame:SetPoint("TOPLEFT", mp.content, "TOPLEFT", (pc0 - c0), -(pr0 - r0))
    end
    pc.frame:SetShown(on)
  end
  -- the layers' bands and names in view (a named layer's colour, a Deep's own): see placeBands
  local L = MN.LayerOfRow(max(0, floor(vr0)))
  local Lend = MN.LayerOfRow(max(0, floor(vr1)))
  mp.sv = m.sv
  local nb, nl = placeBands(mp, m, L, Lend, s, vr0, vr1, top)
  for i = nb + 1, UM.MAP_BANDS do mp.bands[i]:Hide(); mp.medals[i].strip:Hide(); mp.medals[i].glow:Hide() end
  for i = nl + 1, UM.MAP_LABELS do mp.labels[i]:Hide() end
  mp.nBands, mp.nLabels = nb, nl
  -- the depth ruler: a tick every step rows, the step keeping its numbers at least 22 px apart
  local step = RULER_STEPS[#RULER_STEPS]
  for _, st in ipairs(RULER_STEPS) do if st * s >= 22 then step = st; break end end
  local r = max(0, ceil(vr0 / step) * step)
  local nt = 0
  while r <= vr1 and nt < UM.MAP_TICKS do
    nt = nt + 1
    local y = MAP_TOP + (r - top) * s
    local t, fs = mp.ticks[nt], mp.tickText[nt]
    t:ClearAllPoints(); t:SetPoint("TOPLEFT", mp.frame, "TOPLEFT", MAP_PAD + MAP_RULER - 7, -y); t:Show()
    setText(fs, tickOf(r))
    fs:ClearAllPoints(); fs:SetPoint("RIGHT", mp.frame, "TOPLEFT", MAP_PAD + MAP_RULER - 9, -y); fs:Show()
    r = r + step
  end
  for i = nt + 1, UM.MAP_TICKS do mp.ticks[i]:Hide(); mp.tickText[i]:Hide() end
  mp.nTicks, mp.rulerStep = nt, step
  -- the pins: the cat, the camp, and the landmark chests found that are in view
  local pz = 1 / s
  mp.catPin:ClearAllPoints(); mp.catPin:SetPoint("BOTTOM", mp.content, "TOPLEFT", (m.c - c0) + 0.5, -(m.r + 1 - r0))
  mp.catPin:SetSize(18 * pz, 18 * pz)
  mp.campPin:ClearAllPoints(); mp.campPin:SetPoint("BOTTOM", mp.content, "TOPLEFT", (MN.CAMP_COL - c0) + 0.5, -(MN.SURFACE + 1 - r0))
  mp.campPin:SetSize(14 * pz, 14 * pz)
  local np = 0
  for _, lm in ipairs(MN.LANDMARKS) do np = mapPin(mp, m, lm, np, vr0, vr1, vc0, vc1, pz) end
  -- the Deeps' chests: their rooms lie in columns UM.MAP_DEEP_LM_C (MN.DeepLandmark); at most UM.MAP_PIN_SCAN
  -- Deeps, the ones nearest the view's middle, are looked at a frame
  if vc1 >= UM.MAP_DEEP_LM_C[1] and vc0 <= UM.MAP_DEEP_LM_C[2] then
    local a, b = max(MN.NAMED + 1, L), Lend
    if b - a + 1 > UM.MAP_PIN_SCAN then
      a = max(a, MN.LayerOfRow(max(0, floor((vr0 + vr1) / 2))) - floor(UM.MAP_PIN_SCAN / 2))
      b = min(b, a + UM.MAP_PIN_SCAN - 1)
    end
    for i = a, b do
      if np >= UM.MAP_PINS then break end
      local lm = MN.DeepLandmark(i); if lm then np = mapPin(mp, m, lm, np, vr0, vr1, vc0, vc1, pz) end
    end
  end
  for i = np + 1, UM.MAP_PINS do mp.pins[i]:Hide() end
  mp.nPins = np
  -- (v2, step 6) the depth markers in view: every step-th marker row (a whole multiple, so a drag keeps them), at most
  -- UM.MAP_MARKS of them
  local nm = 0
  local first = max(1, ceil(vr0 / MN.MARK_ROWS))
  local last = floor(min(vr1, m.sv.stats.deepest or -1) / MN.MARK_ROWS)
  if last >= first then
    local stride = 1
    while (floor(last / stride) - ceil(first / stride) + 1) > UM.MAP_MARKS do stride = stride * 2 end
    local n = ceil(first / stride) * stride
    while n <= last and nm < UM.MAP_MARKS do
      local c = MN.MarkerAt(m.sv, n * MN.MARK_ROWS)
      if c and c >= vc0 - 1 and c <= vc1 + 1 then
        nm = nm + 1
        local t = mp.marks[nm]
        t:ClearAllPoints(); t:SetPoint("BOTTOM", mp.content, "TOPLEFT", (c - c0) + 0.5, -(n * MN.MARK_ROWS + 1 - r0))
        t:SetSize(14 * pz, 14 * pz); t:Show()
      end
      n = n + stride
    end
  end
  for i = nm + 1, UM.MAP_MARKS do mp.marks[i]:Hide() end
  mp.nMarks = nm
end

function UM.OpenMap()
  local v = UM.v
  if not v or not v.m then return false end
  local mp = v.map
  UM.Lift()
  -- (v2, step 7 review) one card at a time: the camp, the Journal and the welcome back card make way
  if v.campShown and UM.CloseCamp then UM.CloseCamp() end
  if v.journalShown and UM.CloseJournal then UM.CloseJournal() end
  if v.welcomeShown and UM.HideWelcome then UM.HideWelcome() end
  UM.BuildMapRuns()
  local m = v.m
  exploredBox(mp, m.sv, m)
  mp.base = min(mp.cw / mp.W, mp.ch / mp.H)
  mp.zoom = 1
  mp.vc, mp.vr = m.c + 0.5, m.r + 0.5
  UM.PlaceMap()
  if mp.footText ~= UM.MAP_FOOT then mp.footText = UM.MAP_FOOT; mp.foot:SetText(UM.MAP_FOOT) end
  mp.frame:Show()
  v.mapShown = true
  v.hintT = 0   -- (the hint clears on the next frame)
  return true
end
function UM.CloseMap()
  local v = UM.v
  if not v or not v.map then return end
  v.map.frame:Hide()
  v.map.drag = nil
  v.mapShown = false
end
function UM.ToggleMap() if UM.v and UM.v.mapShown then UM.CloseMap() else UM.OpenMap() end end
-- the wheel: twice as close or as far, about the view's middle, from the whole box to about UM.MAP_CELL_PX a cell
function UM.MapWheel(delta)
  local v = UM.v
  local mp = v and v.map
  if not mp or not mp.base then return end
  local z = mp.zoom
  if (tonumber(delta) or 0) > 0 then z = min(UM.MapZoomMax(mp), z * 2) else z = max(1, z / 2) end
  mp.zoom = z
  UM.PlaceMap()
end
-- pans by dx, dy pixels (the tests, and the drag)
function UM.MapPan(dx, dy)
  local mp = UM.v and UM.v.map
  if not mp or not mp.base then return end
  local s = mapScale(mp)
  mp.vc, mp.vr = (mp.dvc or mp.vc) - dx / s, (mp.dvr or mp.vr) - dy / s
  UM.PlaceMap()
end
local function cursor(mp)
  local x, y = MK.CursorIn(mp.frame)
  return x, y
end
function UM.MapDragStart()
  local mp = UM.v.map
  local x, y = cursor(mp)
  mp.drag, mp.dragX, mp.dragY, mp.dragMoved = true, x or 0, y or 0, 0
end
function UM.MapDragMove()
  local mp = UM.v.map
  local x, y = cursor(mp)
  if not x then return end
  local dx, dy = x - mp.dragX, y - mp.dragY
  if dx ~= 0 or dy ~= 0 then
    mp.dragMoved = mp.dragMoved + math.abs(dx) + math.abs(dy)
    mp.dragX, mp.dragY = x, y
    UM.MapPan(dx, dy)
  end
end
function UM.MapDragEnd()
  local mp = UM.v.map
  if mp.drag then UM.MapDragMove() end
  local moved = mp.dragMoved or 0
  mp.drag = nil
  -- a click that did not drag closes the Map
  if moved < 4 then UM.CloseMap(); TCF:PlaySound("click") end
end

---------------------------------------------------------------- the Professions header sign
-- UI_Professions.lua calls TCF.UI.MineHeader(page, win, anchor) once while it builds the page; every
-- page refresh calls page.mineRefresh() (a long gold amount gets the smaller font where they would meet).
-- the sign is a small picture of the camp (design 7.5: "a small picture of it also shows on the Professions
-- page") with the claim's signpost and pick in its corner; page.mineRefresh redraws the picture only when
-- the camp or the cat's look changed (UM.NewCampPicture's Refresh)
local HEADER_W, HEADER_H = 52, 24
local NO_CAMP = {}
function TCF.UI.MineHeader(page, win, anchor)
  local U = TCF.UI
  local pic = UM.NewCampPicture(page, HEADER_W, HEADER_H, 0)
  local btn = pic.frame
  if anchor then btn:SetPoint("LEFT", anchor, "RIGHT", 6, 0) else btn:SetPoint("TOPLEFT", 480, -8) end
  if btn.SetFrameLevel and page.GetFrameLevel and page:GetFrameLevel() then btn:SetFrameLevel(page:GetFrameLevel() + 6) end
  local plank = btn:CreateTexture(nil, "OVERLAY", nil, 1); plank:SetSize(20, 13); plank:SetPoint("TOPLEFT", 1, -1); plank:SetTexture(ART .. "props")
  local tc = UM.PROP_TC.signpost; plank:SetTexCoord(tc[1] + 0.005, tc[2] - 0.005, tc[3] + 0.02, tc[3] + (tc[4] - tc[3]) * 0.5)
  local ic = btn:CreateTexture(nil, "OVERLAY", nil, 2); ic:SetSize(11, 11); ic:SetPoint("CENTER", plank, "CENTER", 0, 1)
  ic:SetTexture(TCF.Icon("INV_Pick_02")); ic:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  btn:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
  -- (1.9.1, M6) the town bonus on the picture's corner, once the camp is a Hamlet: "+2%"
  local bb = btn:CreateTexture(nil, "ARTWORK", nil, 7); bb:SetColorTexture(0, 0, 0, 0.72)
  bb:SetPoint("BOTTOMRIGHT", 0, 0); bb:SetSize(25, 11)
  local bt = U.Text(btn, "GameFontNormalSmall", "", "RIGHT"); bt:SetPoint("BOTTOMRIGHT", -1, 0)
  if bt.SetFont then bt:SetFont(STANDARD_TEXT_FONT or "Fonts\\FRIZQT__.TTF", 8, "OUTLINE") end
  bt:SetTextColor(0.45, 1, 0.45)
  bb:Hide(); bt:Hide()
  page.mineBonusBg, page.mineBonus = bb, bt
  btn:SetScript("OnClick", function() TCF:PlaySound("click"); UM.Open() end)
  U.Tip(btn, function(tt)
    tt:AddLine("The Fargodeep Claim", 1, 0.82, 0)
    tt:AddLine("Your account's own mine under Elwynn Forest. Click a block to dig it, hold to keep digging. Every cat can dig, whatever its profession, and every tunnel stays dug.", 1, 1, 1, true)
    tt:AddLine("The picture is your camp by the mine mouth, as you have built it.", 1, 1, 1, true)
    local sv = type(TCF.db.mine) == "table" and TCF.db.mine or nil
    -- (1.9.1, M6) the town bonus: what it gives now and next
    tt:AddLine(UM.TownBonusTip(sv), 0.45, 1, 0.45, true)
    tt:AddLine("Its goods go into recipes with the pick badge, daily quests, the weekly Claim Foreman, Weekly Commissions and guild work orders. Warriors and Paladins dig 10% faster there.", 1, 1, 1, true)
    if sv and sv.stats and (sv.stats.deepest or -1) >= 0 then
      tt:AddLine(string.format("Deepest so far: row %s. Blocks dug: %s.", TCF.Commas(max(0, sv.stats.deepest)), TCF.Commas(sv.stats.blocks or 0)), 0.8, 0.8, 0.8, true)
    end
    tt:AddLine("Click to go to the mine. You can also type /tcf mine.", 0.6, 0.8, 1, true)
  end)
  page.minePic = pic
  page.mineBtn = btn
  page.mineRefresh = function()
    -- the camp as it stands (a save from before the camp, or with a level it doesn't have, is repaired once)
    pic:Refresh(type(TCF.db.mine) == "table" and TCF:MineState() or NO_CAMP)
    local b = TCF:MineTownBonus()
    if b > 0 then
      if page.mineBonusN ~= b then page.mineBonusN = b; bt:SetText(string.format("+%d%%", b)) end
      bb:Show(); bt:Show()
    else bb:Hide(); bt:Hide() end
    UM.HeaderFit(page)
  end
  return btn
end
-- (1.9.1, M6) the town bonus for the camp sign's tooltip: "Town bonus: your Hamlet gives every cat's professions +1% Trade
-- Gold. Next, Claim Town: +2%." (sv: the account's db.mine, nil before any mine)
function UM.TownBonusTip(sv)
  local st = type(sv) == "table" and MN.TownStage(sv) or 1
  if st <= 1 then
    return string.format("Town bonus: as your camp grows into a town, every cat's professions earn more Trade Gold, from +%d%% for a %s up to +%d%% for a %s.",
      MN.TOWN[2].bonus, MN.TOWN[2].name, MN.TOWN[#MN.TOWN].bonus, MN.TOWN[#MN.TOWN].name)
  end
  return "Town bonus: " .. MN.TownBonusLine(sv):gsub("^Your", "your", 1)
end
-- (M5 review) the header row: the profession's name (from x 200), Help, Bag, the Monument and the sign run
-- left to right, and the gold amount is right-aligned at the page's right edge. With a long name
-- ("Leatherworking") the sign reached over the gold. Worked out from the strings' widths (a frame's own
-- position can be a frame late): where they would meet, the gold gets the smaller font, then the name, then
-- Help narrows, and last the sign is drawn at three quarters of its size. -> the step used (0: none)
UM.HEADER_GAP = 8
local function headerStep(page, step)
  local gold, name, help = page.goldText, page.profName, page.helpBtn
  if gold.SetFontObject then gold:SetFontObject(step >= 1 and "GameFontHighlight" or "GameFontHighlightLarge") end
  if name and name.SetFontObject then name:SetFontObject(step >= 2 and "GameFontNormal" or "GameFontNormalLarge") end
  if help and help.SetWidth then help:SetWidth(step >= 3 and 40 or 54) end
  if page.mineBtn and page.mineBtn.SetScale then page.mineBtn:SetScale(step >= 4 and 0.75 or 1) end
end
function UM.HeaderFit(page)
  local gold, name, btn = page.goldText, page.profName, page.mineBtn
  if not (gold and name and btn and gold.GetStringWidth and name.GetStringWidth) then return 0 end
  -- (the extra brackets: a method that returns nothing reads as nil)
  local pw = page.GetWidth and tonumber((page:GetWidth())) or nil
  local function crowded(step)
    local gw, nw = tonumber((gold:GetStringWidth())), tonumber((name:GetStringWidth()))
    if not (gw and nw and pw) then return false end
    local right = 200 + nw + 8 + (step >= 3 and 40 or 54) + 4 + 48 + (page.monumentBtn and 30 or 0) + (6 + HEADER_W) * (step >= 4 and 0.75 or 1)
    return right + UM.HEADER_GAP > pw - 14 - gw
  end
  local step = 0
  headerStep(page, 0)
  while step < 4 and crowded(step) do
    step = step + 1
    headerStep(page, step)
  end
  page.mineStep, page.mineCrowded = step, step > 0
  return step
end

---------------------------------------------------------------- test mode boosts (TestTools.lua)
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  R("Mine", "mineopen", "Mine: open the mine screen", function(self) return UM.Open() end)
  R("Mine", "minetips", "Mine: first-time hints and cards again", function(self)
    local sv = self:MineState()
    sv.tips, sv.seenMats = nil, nil
  end)
  R("Mine", "minesimple", "Mine: Simple drops on or off", function(self)
    local ui = self.db.ui
    if ui.mineSimpleDrops then ui.mineSimpleDrops = nil else ui.mineSimpleDrops = true end
  end)
end
