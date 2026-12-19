-- TapCatForever: the Hall of Renown window (1.7.17, HallOfRenown.lua has the rules). It opens from the
-- Renown view of the Professions tab (the button next to "Sell the business") and shows the cat you
-- play: its Legacy perks, its regalia and its Renown milestones.
local ADDON, TCF = ...
local floor, min, max = math.floor, math.min, math.max

local W, H = 612, 486
local function commas(n) return TCF.Commas(floor(n or 0)) end
local function points() return TCF:RenownPoints() end
local function className()
  local cl = TCF.CLASS_BY_KEY[TCF.db.class]
  return cl and cl.name or "cat"
end

-- a cell: a panel with an icon, a name, a line or two and (optionally) a button
local function Cell(parent, w, h, withBtn, btnW)
  local U = TCF.UI
  local c = U.Panel(parent, w, h, 0.9)
  c.icon = c:CreateTexture(nil, "ARTWORK"); c.icon:SetSize(34, 34); c.icon:SetPoint("TOPLEFT", 8, -8)
  c.name = U.Text(c, "GameFontNormal", nil, "LEFT"); c.name:SetPoint("TOPLEFT", c.icon, "TOPRIGHT", 8, 0); c.name:SetWidth(w - 58)
  if c.name.SetWordWrap then c.name:SetWordWrap(false) end
  c.info = U.Text(c, "GameFontHighlightSmall", nil, "LEFT"); c.info:SetPoint("TOPLEFT", c.name, "BOTTOMLEFT", 0, -3); c.info:SetWidth(w - 58)
  if withBtn then
    c.btn = U.Button(c, "", btnW or 96, 20, function() if c.onClick then c.onClick() end end)
  end
  c.hover = CreateFrame("Frame", nil, c); c.hover:SetPoint("TOPLEFT", 4, -4); c.hover:SetPoint("BOTTOMRIGHT", c, "BOTTOMRIGHT", -4, 28)
  c.hover:EnableMouse(true)
  return c
end

local function setIcon(tex, icon, col, grey)
  tex:SetTexture(TCF.Icon(icon)); tex:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  if tex.SetDesaturated then tex:SetDesaturated(grey and true or false) end
  if col then tex:SetVertexColor(col[1], col[2], col[3]) else tex:SetVertexColor(1, 1, 1) end
end

local function header(f, text, y)
  local t = TCF.UI.Text(f, "GameFontNormal", text, "LEFT"); t:SetPoint("TOPLEFT", 22, y)
  return t
end

function TCF:CreateHallWindow()
  local U = TCF.UI
  local Text, Button, Tip = U.Text, U.Button, U.Tip
  local f = CreateFrame("Frame", "TapCatForeverHall", UIParent, U.BT)
  f:SetSize(W, H); f:SetPoint("CENTER", 0, 20)
  f:SetFrameStrata("DIALOG"); f:SetToplevel(true)
  f:EnableMouse(true); f:SetMovable(true); f:RegisterForDrag("LeftButton")
  f:SetScript("OnDragStart", f.StartMoving); f:SetScript("OnDragStop", f.StopMovingOrSizing)
  if f.SetBackdrop then f:SetBackdrop(U.BACKDROP_DIALOG) end
  f:Hide()
  if UISpecialFrames then tinsert(UISpecialFrames, "TapCatForeverHall") end
  f.title = Text(f, "GameFontNormalLarge", "Hall of Renown"); f.title:SetPoint("TOP", 0, -18)
  local close = CreateFrame("Button", nil, f, "UIPanelCloseButton"); close:SetPoint("TOPRIGHT", -6, -6)
  f.sub = Text(f, "GameFontHighlightSmall", nil, "CENTER"); f.sub:SetPoint("TOP", f.title, "BOTTOM", 0, -6); f.sub:SetWidth(W - 60)

  local function act(fn, ...)
    local ok, why = fn(TCF, ...)
    if not ok and why then TCF:Notice(why, "why") end
    f:Refresh()
    if TCF.window and TCF.window.Refresh and TCF.window:IsShown() then TCF.window:Refresh() end
  end

  -- Legacy perks: 2 x 2
  f.legacyHead = header(f, "Legacy perks", -66)
  f.legacy = {}
  for i, p in ipairs(TCF.HALL_LEGACY) do
    local c = Cell(f, 280, 58, true, 104)
    c:SetPoint("TOPLEFT", 18 + ((i - 1) % 2) * 288, -84 - floor((i - 1) / 2) * 62)
    c.btn:SetPoint("BOTTOMRIGHT", -6, 6)
    c.info:SetWidth(150)
    c.perk = p
    c.onClick = function() act(TCF.BuyHallLegacy, p.key) end
    setIcon(c.icon, p.icon)
    Tip(c.hover, function(tt)
      local rank = TCF:HallLegacyRank(p.key)
      tt:AddLine(string.format("%s (rank %d)", p.name, rank), 1, 0.82, 0)
      tt:AddLine(p.text, 1, 1, 1, true)
      tt:AddLine("Now: " .. TCF:HallLegacyEffect(p.key) .. ".", 0.4, 1, 0.4, true)
      local cost = TCF:HallLegacyCost(p.key)
      if cost then
        tt:AddLine(string.format("Next rank: %s, for %s Renown points.", TCF:HallLegacyEffect(p.key, rank + 1), commas(cost)), 0.4, 1, 0.4, true)
      else
        tt:AddLine("At its best: orders can't come any faster.", 0.7, 0.7, 0.7, true)
      end
      tt:AddLine("Legacy perks have no top rank. Each rank costs about 12% more than the last, and they stay when you sell the business.", 0.7, 0.7, 0.7, true)
      if not TCF:HallLegacyOpen() then tt:AddLine("They open once every perk in the Renown shop is at its top rank.", 1, 0.5, 0.3, true) end
    end)
    f.legacy[i] = c
  end

  -- Regalia: crest, Golden Paws, Gilded Tool
  f.regaliaHead = header(f, "Regalia  |cff999999(cosmetic only)|r", -220)
  local function regalia(i)
    local c = Cell(f, 186, 96, true, 170)
    c:SetPoint("TOPLEFT", 18 + (i - 1) * 192, -238)
    c.btn:SetPoint("BOTTOM", 0, 7)
    c.info:SetWidth(130)
    return c
  end
  f.crest = regalia(1)
  f.crest.onClick = function() act(TCF.BuyHallCrest) end
  Tip(f.crest.hover, function(tt)
    local rank = TCF:HallCrestRank()
    tt:AddLine("Tycoon's Crest", 1, 0.82, 0)
    tt:AddLine("An effect around your cat that grows grander with every rank: bronze, silver, gold, emerald and amethyst rays with a glow, sparkles, rising sparks and wisps, and at rank 12 a rainbow crest with falling coins.", 1, 1, 1, true)
    tt:AddLine(string.format("Rank %d of %d. Each rank is its own effect, so you can wear any rank you have from the Appearance tab.", rank, #TCF.HALL_CREST_COSTS), 0.4, 1, 0.4, true)
    local cost = TCF:HallCrestCost()
    if cost then tt:AddLine(string.format("Next rank: %s Renown points.", commas(cost)), 0.4, 1, 0.4) end
    tt:AddLine("Cosmetic only. Each cat buys its own ranks with its own points.", 0.7, 0.7, 0.7, true)
  end)
  f.paws = regalia(2)
  f.paws.onClick = function() act(TCF.BuyHallPaws) end
  setIcon(f.paws.icon, "INV_Misc_Coin_04")
  Tip(f.paws.hover, function(tt)
    TCF:ItemTooltip(tt, TCF.ITEMS.tap_goldenpaws, true)
    tt:AddLine(" ")
    tt:AddLine("Golden paw prints burst from every tap. Wear it from the Appearance tab (Tap Effect).", 1, 1, 1, true)
    tt:AddLine(string.format("%s Renown points, once for this cat.", commas(TCF.HALL_PAWS_COST)), 0.4, 1, 0.4)
  end)
  f.tool = regalia(3)
  f.tool.onClick = function()
    if TCF:HallOwnsTool() then TCF:SetHallTool(not TCF:HallToolOn()); TCF:PlaySound("click"); f:Refresh()
      if TCF.window and TCF.window.Refresh and TCF.window:IsShown() then TCF.window:Refresh() end
    else act(TCF.BuyHallTool) end
  end
  Tip(f.tool.hover, function(tt)
    tt:AddLine("Gilded Tool", 1, 0.82, 0)
    tt:AddLine("The hand tool on the spots page shines gold and its name becomes Gilded. It works exactly as before: this is a look, not a boost.", 1, 1, 1, true)
    if TCF:HallOwnsTool() then tt:AddLine("Click to turn the look off or on.", 0.4, 1, 0.4, true)
    else tt:AddLine(string.format("%s Renown points, once for this cat.", commas(TCF.HALL_TOOL_COST)), 0.4, 1, 0.4) end
  end)

  -- Milestones: 5 in a row
  f.milesHead = header(f, "Milestones", -346)
  f.miles = {}
  for i, m in ipairs(TCF.HALL_MILESTONES) do
    local c = U.Panel(f, 110, 92, 0.9)
    c:SetPoint("TOPLEFT", 18 + (i - 1) * 115, -364)
    c.icon = c:CreateTexture(nil, "ARTWORK"); c.icon:SetSize(30, 30); c.icon:SetPoint("TOP", 0, -8)
    c.goal = Text(c, "GameFontNormalSmall", commas(m.goal) .. " Renown", "CENTER"); c.goal:SetPoint("TOP", c.icon, "BOTTOM", 0, -3); c.goal:SetWidth(104)
    c.reward = Text(c, "GameFontHighlightSmall", nil, "CENTER"); c.reward:SetPoint("TOP", c.goal, "BOTTOM", 0, -2); c.reward:SetWidth(102)
    c.state = Text(c, "GameFontDisableSmall", nil, "CENTER"); c.state:SetPoint("BOTTOM", 0, 6); c.state:SetWidth(104)
    c.m = m
    c:EnableMouse(true)
    Tip(c, function(tt)
      tt:AddLine(string.format("%s Renown", commas(m.goal)), 1, 0.82, 0)
      tt:AddLine(string.format("When this cat's highest Renown ever reaches %s, it earns %s.", commas(m.goal), TCF.HallMilestoneReward(m)), 1, 1, 1, true)
      if m.title then tt:AddLine("Titles are your account's. Choose one with Change by your cat's title in the main window.", 0.7, 0.7, 0.7, true) end
      if m.companion then tt:AddLine("Companions are your account's: every one of your cats can choose it.", 0.7, 0.7, 0.7, true) end
      local extra = TCF.ChestRewardText and TCF.ChestRewardText(m.chest, "classach") or "a chest"
      tt:AddLine(string.format("It is also the %s class achievement \"%s\" (%d TapCoins and %s).", className(), m.achName, m.coins, extra), 0.7, 0.7, 0.7, true)
    end)
    f.miles[i] = c
  end

  f.foot = Text(f, "GameFontDisableSmall", "Renown points come from selling the business. Perks and regalia belong to the cat you play; titles and companions are your account's.", "CENTER")
  f.foot:SetPoint("BOTTOM", 0, 14); f.foot:SetWidth(W - 60)

  function f:Refresh()
    if not TCF.db then return end
    local pts = points()
    local h = TCF.HallState(TCF)
    self.sub:SetText(string.format("Your %s cat: |cffffd100%s Renown points|r to spend. Highest Renown ever: |cffffffff%s|r.",
      className(), commas(pts), commas(TCF:HallRenownEver())))
    local open = TCF:HallLegacyOpen()
    self.legacyHead:SetText("Legacy perks" .. (open and "  |cff999999(no top rank: each rank a little dearer)|r" or "  |cffff8040(open once every Renown shop perk is at its top rank)|r"))
    for _, c in ipairs(self.legacy) do
      local p = c.perk
      local rank = TCF:HallLegacyRank(p.key)
      local cost = TCF:HallLegacyCost(p.key)
      c.name:SetText(string.format("%s  |cffffffff%d|r", p.name, rank))
      c.info:SetText(rank > 0 and TCF:HallLegacyEffect(p.key) or "|cff999999Not bought yet|r")
      c.btn:SetText(cost and ("Buy  " .. commas(cost)) or "At its best")
      c.btn:SetEnabled(open and cost ~= nil and pts >= cost)
      if c.icon.SetDesaturated then c.icon:SetDesaturated(not open) end
    end
    -- crest
    local rank = TCF:HallCrestRank()
    local tint = TCF.HALL_CREST_TINTS[max(1, rank)]
    setIcon(self.crest.icon, rank >= 9 and "INV_Crown_02" or "INV_Crown_01", rank > 0 and tint[2] or nil, rank == 0)
    self.crest.name:SetText("Tycoon's Crest")
    local nextT = TCF.HALL_CREST_TINTS[rank + 1]
    self.crest.info:SetText(string.format("Rank %d of %d%s", rank, #TCF.HALL_CREST_COSTS, rank > 0 and ("\n" .. tint[1]) or "\nNot bought yet"))
    local cost = TCF:HallCrestCost()
    self.crest.btn:SetText(cost and string.format("Rank %d (%s)  %s", rank + 1, nextT[1], commas(cost)) or "Top rank")
    self.crest.btn:SetEnabled(cost ~= nil and pts >= cost)
    -- Golden Paws
    local paws = TCF:HallOwnsPaws()
    self.paws.name:SetText("Golden Paws")
    self.paws.info:SetText(paws and "Owned\nWear it from Appearance" or "A tap effect")
    self.paws.btn:SetText(paws and "Owned" or ("Buy  " .. commas(TCF.HALL_PAWS_COST)))
    self.paws.btn:SetEnabled(not paws and pts >= TCF.HALL_PAWS_COST)
    if self.paws.icon.SetDesaturated then self.paws.icon:SetDesaturated(not paws) end
    -- Gilded Tool
    local fam = TCF.MainProf and TCF:MainProf()
    local fdef = fam and TCF.FAMILIES and TCF.FAMILIES[fam]
    setIcon(self.tool.icon, (fdef and fdef.toolIcon) or "INV_Pick_02", TCF:HallOwnsTool() and { 1, 0.84, 0.36 } or nil, true)
    self.tool.name:SetText("Gilded Tool")
    if TCF:HallOwnsTool() then
      self.tool.info:SetText(TCF:HallToolOn() and "Owned, shining" or "Owned, turned off")
      self.tool.btn:SetText(TCF:HallToolOn() and "Turn off" or "Turn on"); self.tool.btn:SetEnabled(true)
    else
      self.tool.info:SetText("Your hand tool\nshines gold")
      self.tool.btn:SetText("Buy  " .. commas(TCF.HALL_TOOL_COST)); self.tool.btn:SetEnabled(pts >= TCF.HALL_TOOL_COST)
    end
    -- milestones
    local ever = TCF:HallRenownEver()
    for _, c in ipairs(self.miles) do
      local m = c.m
      local got = h.miles[m.goal] ~= nil
      setIcon(c.icon, m.icon, nil, not got)
      c.reward:SetText(m.title and ("Title: " .. m.title) or m.skin and "Gilded Tycoon Cat" or "Skyborne Ledger Cat")
      if got then c.state:SetText("|cff20ff20Reached|r")
      else c.state:SetText(string.format("%s to go", commas(max(0, m.goal - ever)))) end
    end
  end

  f:SetScript("OnShow", function(s) s:Refresh() end)
  local acc = 0
  f:SetScript("OnUpdate", function(s, e)
    acc = acc + e
    if acc < 1 then return end
    acc = 0
    s:Refresh()
  end)
  return f
end

function TCF:ToggleHall()
  local f = self.hallWin or self:CreateHallWindow()
  self.hallWin = f
  if f:IsShown() then f:Hide() else f:Show() end
  self:PlaySound("click")
end

-- the button next to "Sell the business" (UI_Professions.lua calls this once when it builds the view)
function TCF:HallAttach(view, anchor, win)
  local U = TCF.UI
  local b = U.Button(view, "Hall of Renown", 160, 26, function() TCF:ToggleHall() end)
  b:SetPoint("LEFT", anchor, "RIGHT", 8, 0)
  U.Tip(b, function(tt)
    tt:AddLine("Hall of Renown", 1, 0.82, 0)
    tt:AddLine("Where Renown points go once the Renown shop is full: Legacy perks with no top rank, a Tycoon's Crest that grows grander with every rank, Golden Paws and a Gilded Tool.", 1, 1, 1, true)
    tt:AddLine("Big Renown milestones bring titles, the Gilded Tycoon Cat skin and the Skyborne Ledger Cat companion.", 1, 1, 1, true)
    tt:AddLine(string.format("Your %s cat has %s Renown points.", className(), commas(points())), 0.4, 1, 0.4, true)
  end)
  self.hallBtn = b
  return b
end
function TCF:HallRefreshButton()
  if self.hallWin and self.hallWin:IsShown() then self.hallWin:Refresh() end
end
