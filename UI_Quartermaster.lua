-- TapCatForever: the Guild Quartermaster window (1.7.17) and its button on the Professions page's Guild
-- view. The goods, prices and buying are in GuildMarks.lua; this is only the window: one row per good
-- of this cat's guild, in rank order, with its price, what it needs and a Buy button. Goods that cost
-- TapCoins ask for a second click to make sure.
local ADDON, TCF = ...
local floor, max, min = math.floor, math.max, math.min

local PER_PAGE, ROW_H, ROW_STEP, TOP = 6, 46, 50, -66
-- the row's text: from after the icon (x 49) to just before the Buy button (x 336)
local ROW_TEXT_W = 280
TCF.QM_ROW_TEXT_W = ROW_TEXT_W
local CONFIRM_SECONDS = 4

local LIMIT_TEXT = {
  cat = "Once for each cat.",
  account = "Once for your whole account.",
  weekly = "Once a week for your whole account. The week starts on Tuesday.",
  ["repeat"] = "Buy as many as you like.",
}

local function guildOf() return TCF:CraftProf() end

-- a short price for a locked row, where the rank comes first ("40,000 marks + 150,000 TapCoins")
local function shortPrice(g)
  local s = TCF.Commas(g.marks) .. " marks"
  if (g.coins or 0) > 0 then s = s .. " + " .. TCF.Commas(g.coins) .. " TapCoins" end
  return s
end

-- what to say on the row under the name: the price, or why it can't be had
local function rowStatus(g, craft)
  local have = TCF:QuartermasterHave(g.key, craft)
  if have then return "|cff66ff66" .. have .. "|r", have == "Owned" and "Owned" or "This week", false end
  local rank = TCF:GuildRank(craft)
  if rank < g.rank then
    return string.format("|cffff5050Needs %s:|r |cff999999%s|r", TCF.GUILD_RANKS[g.rank].name, shortPrice(g)), "Buy", false
  end
  local why = TCF:QuartermasterProblem(g.key, craft)
  local col = why and "|cffff5050" or "|cffffd100"
  return col .. TCF.QuartermasterPrice(g) .. "|r", "Buy", not why
end

local function goodTooltip(tt, g)
  local craft = guildOf()
  local it = g.item and TCF.ITEMS[g.item]
  local comp = g.companion and TCF.COMPANION_BY_KEY and TCF.COMPANION_BY_KEY[g.companion]
  if it then
    TCF:ItemTooltip(tt, it, true)
  elseif comp and TCF.CompanionTooltip then
    TCF:CompanionTooltip(tt, comp)
  else
    tt:AddLine("|T" .. TCF.Icon(g.icon) .. ":20:20|t " .. g.name, 1, 0.82, 0)
  end
  if g.desc then tt:AddLine(g.desc, 1, 1, 1, true) end
  tt:AddLine(string.format("Opens at %s rank. Costs %s.", TCF.GUILD_RANKS[g.rank].name, TCF.QuartermasterPrice(g)), 0.6, 0.8, 1, true)
  tt:AddLine(LIMIT_TEXT[g.limit] or "", 0.7, 0.7, 0.7, true)
  local why = TCF:QuartermasterProblem(g.key, craft)
  if why then tt:AddLine(why, 1, 0.4, 0.3, true) end
end

function TCF:CreateQuartermaster()
  local U = TCF.UI
  local Text, Button, Panel, Tip = U.Text, U.Button, U.Panel, U.Tip
  local f = CreateFrame("Frame", "TapCatForeverQuartermaster", UIParent, U.BT)
  f:SetSize(460, -TOP + PER_PAGE * ROW_STEP + 58); f:SetPoint("CENTER", 260, 0)
  f:SetFrameStrata("DIALOG"); f:SetToplevel(true)
  f:EnableMouse(true); f:SetMovable(true); f:RegisterForDrag("LeftButton")
  f:SetScript("OnDragStart", f.StartMoving); f:SetScript("OnDragStop", f.StopMovingOrSizing)
  if f.SetBackdrop then f:SetBackdrop(U.BACKDROP_DIALOG) end
  f:Hide()
  tinsert(UISpecialFrames, "TapCatForeverQuartermaster")
  f.title = Text(f, "GameFontNormalLarge", "Quartermaster"); f.title:SetPoint("TOP", 0, -18)
  local close = CreateFrame("Button", nil, f, "UIPanelCloseButton"); close:SetPoint("TOPRIGHT", -6, -6)
  f.sub = Text(f, "GameFontHighlightSmall", nil, "CENTER"); f.sub:SetPoint("TOP", 0, -42); f.sub:SetWidth(420)
  -- hover the marks line: how marks are earned
  local subHover = CreateFrame("Frame", nil, f); subHover:SetPoint("TOP", 0, -38); subHover:SetSize(420, 20)
  subHover:EnableMouse(true)
  Tip(subHover, function(tt)
    local craft = guildOf()
    tt:AddLine("Guild Marks", 1, 0.82, 0)
    tt:AddLine("Every point of reputation a work order gives is also one Guild Mark of that guild. Marks keep coming after Grand Master, so your orders always pay something to spend here.", 1, 1, 1, true)
    tt:AddLine(string.format("Earned in all: %s. Spent here: %s.", TCF.Commas(TCF:GuildMarksEver(craft)),
      TCF.Commas((TCF:DepthState().marksSpent or {})[craft] or 0)), 0.8, 0.8, 0.8, true)
    tt:AddLine("Each cat has its own marks, for its own guild.", 0.7, 0.7, 0.7, true)
  end)
  f.page = 1
  f.rows = {}
  for i = 1, PER_PAGE do
    local r = Panel(f, 420, ROW_H, 0.9); r:SetPoint("TOP", 0, TOP - (i - 1) * ROW_STEP)
    r:EnableMouse(true)
    r.icon = r:CreateTexture(nil, "ARTWORK"); r.icon:SetSize(34, 34); r.icon:SetPoint("LEFT", 7, 0)
    r.name = Text(r, "GameFontNormal", nil, "LEFT"); r.name:SetPoint("TOPLEFT", r.icon, "TOPRIGHT", 8, -1); r.name:SetWidth(ROW_TEXT_W)
    r.desc = Text(r, "GameFontHighlightSmall", nil, "LEFT"); r.desc:SetPoint("BOTTOMLEFT", r.icon, "BOTTOMRIGHT", 8, 1); r.desc:SetWidth(ROW_TEXT_W)
    if r.name.SetWordWrap then r.name:SetWordWrap(false); r.desc:SetWordWrap(false) end
    r.buy = Button(r, "Buy", 76, 22, function()
      local g = r.good
      if not g then return end
      -- TapCoins too: a second click to make sure
      if g.coins > 0 and not (r.armed and GetTime() - r.armed < CONFIRM_SECONDS) then
        local armed = GetTime()
        r.armed = armed
        r.buy:SetText("Sure?")
        -- the label goes back to Buy when the time to confirm runs out
        if C_Timer and C_Timer.After then
          C_Timer.After(CONFIRM_SECONDS, function()
            if r.armed == armed then r.armed = nil end
            if f:IsShown() then f:Refresh() end
          end)
        end
        TCF:Print(string.format("%s costs %s. Click Buy again to buy it.", g.name, TCF.QuartermasterPrice(g)), true)
        return
      end
      r.armed = nil
      local ok, why = TCF:BuyQuartermasterGood(g.key)
      if not ok and why then TCF:Notice(why, "why") end
      f:Refresh()
    end)
    r.buy:SetPoint("RIGHT", -8, 0)
    Tip(r, function(tt) if r.good then goodTooltip(tt, r.good) end end)
    Tip(r.buy, function(tt) if r.good then goodTooltip(tt, r.good) end end)
    f.rows[i] = r
  end
  f.hint = Text(f, "GameFontDisableSmall", nil, "CENTER"); f.hint:SetPoint("BOTTOM", 0, 40); f.hint:SetWidth(420)
  f.pageText = Text(f, "GameFontHighlightSmall"); f.pageText:SetPoint("BOTTOM", 0, 20)
  f.prev = Button(f, "<", 24, 22, function() f.page = f.page - 1; f:Refresh() end); f.prev:SetPoint("RIGHT", f.pageText, "LEFT", -6, 0)
  f.next = Button(f, ">", 24, 22, function() f.page = f.page + 1; f:Refresh() end); f.next:SetPoint("LEFT", f.pageText, "RIGHT", 6, 0)
  if f.EnableMouseWheel then f:EnableMouseWheel(true) end
  f:SetScript("OnMouseWheel", function(s, delta) s.page = s.page - (delta > 0 and 1 or -1); s:Refresh() end)

  function f:Refresh()
    local craft = guildOf()
    local guild = TCF.GUILDS[craft]
    if not guild then self:Hide(); return end
    local rank, rname = TCF:GuildRank(craft)
    self.title:SetText(guild.name .. " Quartermaster")
    self.sub:SetText(string.format("|T%s:14:14|t |cffffd100%s|r Guild Marks   |cff999999%s rank   %s TapCoins|r",
      TCF.Icon(guild.icon), TCF.Commas(TCF:GuildMarks(craft)), rname, TCF.Commas(TCF.db.coins or 0)))
    local list = TCF:QuartermasterGoods(craft)
    local pages = max(1, math.ceil(#list / PER_PAGE))
    self.page = max(1, min(pages, self.page or 1))
    local first = (self.page - 1) * PER_PAGE
    for i, r in ipairs(self.rows) do
      local g = list[first + i]
      if g ~= r.good then r.armed = nil end
      r.good = g
      if g then
        r.icon:SetTexture(TCF.Icon(g.icon))
        local it = g.item and TCF.ITEMS[g.item]
        local comp = g.companion and TCF.COMPANION_BY_KEY and TCF.COMPANION_BY_KEY[g.companion]
        local rar = (it and it.rarity) or (comp and comp.rarity)
        local col = rar and TCF.RARITY[rar] and TCF.RARITY[rar].hex or "ffffd100"
        r.name:SetText("|c" .. col .. g.name .. "|r")
        local status, btn, can = rowStatus(g, craft)
        r.desc:SetText(status)
        local armed = r.armed and GetTime() - r.armed < CONFIRM_SECONDS
        r.buy:SetText(armed and can and "Sure?" or btn)
        r.buy:SetEnabled(can)
        if r.icon.SetDesaturated then r.icon:SetDesaturated(rank < g.rank) end
        r:Show()
      else
        r:Hide()
      end
    end
    local paged = pages > 1
    self.prev:SetShown(paged); self.next:SetShown(paged); self.pageText:SetShown(paged)
    self.prev:SetEnabled(self.page > 1); self.next:SetEnabled(self.page < pages)
    self.pageText:SetText(self.page .. "/" .. pages)
    self.hint:SetText("Fill work orders to earn marks: one Guild Mark for every point of reputation.")
  end
  f:SetScript("OnShow", function(s)
    TCF:GuildCosmeticSync()
    s:Refresh()
  end)
  self.quartermaster = f
  return f
end

function TCF:ToggleQuartermaster()
  if not TCF.GUILDS[self:CraftProf()] then return false end
  local f = self.quartermaster or self:CreateQuartermaster()
  if f:IsShown() then f:Hide() else f:Show() end
  return f:IsShown()
end

---------------------------------------------------------------- the Guild view's button and marks
-- called once by UI_Professions.lua when it builds the Guild view's header panel
function TCF.UI.QuartermasterAttach(gHead, win)
  local U = TCF.UI
  gHead.bar:SetWidth(230)
  gHead.note:ClearAllPoints(); gHead.note:SetPoint("BOTTOMRIGHT", -124, 7); gHead.note:SetWidth(130)
  gHead.qmBtn = U.Button(gHead, "Quartermaster", 112, 22, function()
    TCF:ToggleQuartermaster()
    TCF:PlaySound("click")
  end)
  gHead.qmBtn:SetPoint("BOTTOMRIGHT", -8, 4)
  U.Tip(gHead.qmBtn, function(tt)
    local craft = TCF:CraftProf()
    local g = TCF.GUILDS[craft]
    tt:AddLine((g and g.name or "Guild") .. " Quartermaster", 1, 0.82, 0)
    tt:AddLine("Spend Guild Marks on supply crates, a weekly Heroic Cache and Darkmoon Deck Box, one more work order, your guild's tabard, banner and effects, and at Grand Master its own companion cat.", 1, 1, 1, true)
    tt:AddLine("Better goods open as your guild rank grows.", 0.7, 0.7, 0.7, true)
  end)
  local hover = CreateFrame("Frame", nil, gHead)
  hover:SetPoint("BOTTOMRIGHT", -124, 4); hover:SetSize(130, 18)
  hover:EnableMouse(true)
  U.Tip(hover, function(tt)
    local craft = TCF:CraftProf()
    tt:AddLine("Guild Marks", 1, 0.82, 0)
    tt:AddLine("Every point of reputation is also one Guild Mark, past Grand Master too. Spend them at the Quartermaster.", 1, 1, 1, true)
    tt:AddLine(string.format("Orders filled: %s. Marks earned in all: %s.", TCF.Commas(TCF:DepthState().filled or 0),
      TCF.Commas(TCF:GuildMarksEver(craft))), 0.8, 0.8, 0.8, true)
  end)
end

-- called on every refresh of the Guild view: the marks, and a tighter order list when a Standing
-- Order makes it six long
function TCF.UI.QuartermasterGuildRefresh(gHead, rows, n)
  local craft = TCF:CraftProf()
  gHead.note:SetText(string.format("|cffffd100%s|r Guild Marks", TCF.Commas(TCF:GuildMarks(craft))))
  local tight = (n or 0) > 5
  if rows and rows.qmTight ~= tight then
    rows.qmTight = tight
    for k, r in ipairs(rows) do
      r:ClearAllPoints()
      r:SetPoint("TOP", 0, -176 - (k - 1) * (tight and 34 or 40))
      r:SetHeight(tight and 32 or 38)
    end
  end
  local qm = TCF.quartermaster
  if qm and qm:IsShown() then qm:Refresh() end
end
