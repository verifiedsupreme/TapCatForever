-- TapCatForever: the Artisan's Forge window (1.7.17). Three pages: Enchant (one enchant per gear slot),
-- Reforge (the guild's forge reworks a found item once) and Disenchant (spare gear into enchanting
-- materials). The rules and prices are in Enchanting.lua; this is the window, its button on the Gear
-- page, the paperdoll slots' tooltip line and Ctrl-click, and the test boosts.
local ADDON, TCF = ...
local floor, max, min = math.floor, math.max, math.min

local W, H = 560, 556
local ROWS = 6
local CONFIRM_SECONDS = 4
local PAGES = { { key = "enchant", label = "Enchant" }, { key = "reforge", label = "Reforge" }, { key = "disenchant", label = "Disenchant" } }

local function slotName(slot)
  local s = TCF.GEAR_SLOT_BY_KEY[slot]
  return s and s.name or slot
end
local function wornItem(slot)
  local id = TCF:GearEquipped()[slot]
  return id and TCF.GEAR[id]
end

-- the enchant's tooltip: its name, what it gives, what it's for, how ranks work, its price
local function enchantTooltip(tt, slot, line, r)
  local d = r and line.ranks[r]
  if not d then d, r = TCF.EnchantRankData(line, line.top) end
  tt:AddLine(d.full, 0.12, 1, 0)
  tt:AddLine(string.format("Rank %d: %s", r, TCF.EnchantStatText(d.stats)), 1, 1, 1, true)
  tt:AddLine(line.role .. ".", 0.8, 0.8, 0.8, true)
  local ranks = {}
  for i = 1, line.top do
    local x = line.ranks[i]
    if x then ranks[#ranks + 1] = string.format("%d %s (%s)", i, x.name, TCF.EnchantStatText(x.stats)) end
  end
  tt:AddLine("Ranks: " .. table.concat(ranks, ", "), 0.6, 0.8, 1, true)
  tt:AddLine(string.format("An enchant stays on the %s slot when you change gear, and works while something is in the slot. Rank N needs the rank N formulas and a cat of level 10 x N.", slotName(slot):lower()), 0.7, 0.7, 0.7, true)
  tt:AddLine("Costs: " .. TCF:EnchantCostText(TCF:EnchantCost(slot, r)), 1, 0.82, 0, true)
  local why = TCF:EnchantProblem(slot, line.key, r)
  if why then tt:AddLine(why, 1, 0.4, 0.3, true) end
end

-- "Sure?" on the first click of something that costs TapCoins or can't be undone
local function armed(b) return b.armedAt and GetTime() - b.armedAt < CONFIRM_SECONDS end
local function arm(b, f, text)
  local at = GetTime()
  b.armedAt = at
  b:SetText("Sure?")
  if C_Timer and C_Timer.After then
    C_Timer.After(CONFIRM_SECONDS, function()
      if b.armedAt == at then b.armedAt = nil end
      if f:IsShown() then f:Refresh() end
    end)
  end
  if text then TCF:Print(text, true) end
end

function TCF:CreateForge()
  local U = TCF.UI
  local Text, Button, Panel, Tip = U.Text, U.Button, U.Panel, U.Tip
  local f = CreateFrame("Frame", "TapCatForeverForge", UIParent, U.BT)
  f:SetSize(W, H); f:SetPoint("CENTER", 0, 20)
  f:SetFrameStrata("DIALOG"); f:SetToplevel(true)
  f:EnableMouse(true); f:SetMovable(true); f:RegisterForDrag("LeftButton")
  f:SetScript("OnDragStart", f.StartMoving); f:SetScript("OnDragStop", f.StopMovingOrSizing)
  if f.SetBackdrop then f:SetBackdrop(U.BACKDROP_DIALOG) end
  f:Hide()
  if UISpecialFrames then tinsert(UISpecialFrames, "TapCatForeverForge") end
  f.title = Text(f, "GameFontNormalLarge", "The Artisan's Forge"); f.title:SetPoint("TOP", 0, -16)
  local close = CreateFrame("Button", nil, f, "UIPanelCloseButton"); close:SetPoint("TOPRIGHT", -6, -6)
  f.page, f.slot, f.list = "enchant", "MAINHAND", 1

  f.tabs = {}
  for i, p in ipairs(PAGES) do
    local b = Button(f, p.label, 100, 22, function() f.page = p.key; f.list = 1; TCF:PlaySound("click"); f:Refresh() end)
    b:SetPoint("TOPLEFT", 18 + (i - 1) * 104, -40)
    b.key = p.key
    f.tabs[i] = b
  end
  f.sub = Text(f, "GameFontHighlightSmall", nil, "LEFT"); f.sub:SetPoint("TOPLEFT", 18, -70); f.sub:SetWidth(W - 36)
  if f.sub.SetWordWrap then f.sub:SetWordWrap(true) end
  f.foot = Text(f, "GameFontDisableSmall", nil, "CENTER"); f.foot:SetPoint("BOTTOM", 0, 16); f.foot:SetWidth(W - 40)

  ---------------------------------------------------------------- Enchant page
  local ev = CreateFrame("Frame", nil, f); ev:SetPoint("TOPLEFT", 0, -96); ev:SetSize(W, H - 130)
  f.enchantView = ev
  ev.slots = {}
  for i, slot in ipairs(TCF.ENCHANT_SLOTS) do
    local r = Panel(ev, 232, 40, 0.85); r:SetPoint("TOPLEFT", 16, -(i - 1) * 43)
    r:EnableMouse(true)
    r.slot = slot
    r.btn = U.GearButton(r, 32); r.btn:SetPoint("LEFT", 4, 0)
    r.name = Text(r, "GameFontNormalSmall", nil, "LEFT"); r.name:SetPoint("TOPLEFT", r.btn, "TOPRIGHT", 6, -1); r.name:SetWidth(184)
    r.ench = Text(r, "GameFontHighlightSmall", nil, "LEFT"); r.ench:SetPoint("BOTTOMLEFT", r.btn, "BOTTOMRIGHT", 6, 1); r.ench:SetWidth(184)
    if r.name.SetWordWrap then r.name:SetWordWrap(false); r.ench:SetWordWrap(false) end
    r.sel = r:CreateTexture(nil, "OVERLAY"); r.sel:SetAllPoints(); r.sel:SetColorTexture(1, 0.82, 0, 0.12)
    local function pick() f.slot = slot; TCF:PlaySound("click"); f:Refresh() end
    r:SetScript("OnMouseUp", pick)
    r.btn:SetScript("OnClick", pick)
    local function tip(tt)
      tt:AddLine(slotName(slot), 1, 0.82, 0)
      TCF:EnchantSlotLines(tt, slot)
      tt:AddLine("Click to see the enchants for this slot.", 0, 1, 0)
    end
    Tip(r, tip); Tip(r.btn, tip)
    ev.slots[i] = r
  end
  -- the chosen slot: what's on it now, and every enchant it can take
  ev.head = Text(ev, "GameFontNormal", nil, "LEFT"); ev.head:SetPoint("TOPLEFT", 260, -2); ev.head:SetWidth(200)
  ev.cur = Text(ev, "GameFontHighlightSmall", nil, "LEFT"); ev.cur:SetPoint("TOPLEFT", 260, -24); ev.cur:SetWidth(284)
  if ev.cur.SetWordWrap then ev.cur:SetWordWrap(true) end
  ev.remove = Button(ev, "Remove", 74, 20, function()
    local b = ev.remove
    if not armed(b) then arm(b, f, "Removing an enchant is free, but nothing comes back. Click Remove again to take it off."); return end
    b.armedAt = nil
    TCF:RemoveEnchant(f.slot)
    f:Refresh()
  end)
  ev.remove:SetPoint("TOPRIGHT", -16, -2)
  Tip(ev.remove, function(tt)
    tt:AddLine("Remove", 1, 0.82, 0)
    tt:AddLine("Takes the enchant off this slot, for free. Its materials don't come back. You only need this to clear a slot: a new enchant replaces the old one on its own.", 1, 1, 1, true)
  end)
  -- three option panels below the "Now:" line (room for 3 lines), each with room for a 3 line price
  -- above its button; the last ends clear of the footer
  ev.opts = {}
  for k = 1, 3 do
    local o = Panel(ev, 284, 112, 0.9); o:SetPoint("TOPRIGHT", -16, -66 - (k - 1) * 116)
    o:EnableMouse(true)
    o.icon = o:CreateTexture(nil, "ARTWORK"); o.icon:SetSize(30, 30); o.icon:SetPoint("TOPLEFT", 6, -6)
    o.name = Text(o, "GameFontNormal", nil, "LEFT"); o.name:SetPoint("TOPLEFT", o.icon, "TOPRIGHT", 6, -1); o.name:SetWidth(236)
    o.stats = Text(o, "GameFontHighlightSmall", nil, "LEFT"); o.stats:SetPoint("TOPLEFT", o.icon, "TOPRIGHT", 6, -17); o.stats:SetWidth(236)
    o.cost = Text(o, "GameFontHighlightSmall", nil, "LEFT"); o.cost:SetPoint("TOPLEFT", 8, -42); o.cost:SetWidth(268)
    if o.cost.SetWordWrap then o.cost:SetWordWrap(true) end
    if o.name.SetWordWrap then o.name:SetWordWrap(false); o.stats:SetWordWrap(false) end
    o.go = Button(o, "Enchant", 84, 20, function()
      if not o.line then return end
      local ok, why = TCF:ApplyEnchant(f.slot, o.line.key, o.rank)
      if not ok and why then TCF:Notice(why, "why") end
      f:Refresh()
    end)
    o.go:SetPoint("BOTTOMRIGHT", -6, 6)
    o.why = Text(o, "GameFontHighlightSmall", nil, "LEFT"); o.why:SetPoint("BOTTOMLEFT", 8, 9); o.why:SetWidth(180)
    if o.why.SetWordWrap then o.why:SetWordWrap(false) end
    local function tip(tt) if o.line then enchantTooltip(tt, f.slot, o.line, o.rank) end end
    Tip(o, tip); Tip(o.go, tip)
    ev.opts[k] = o
  end

  ---------------------------------------------------------------- the list pages (Reforge, Disenchant)
  -- the list starts below the subtitle (room for 4 lines: the Disenchant page's materials are on their own lines)
  local lv = CreateFrame("Frame", nil, f); lv:SetPoint("TOPLEFT", 0, -136); lv:SetSize(W, H - 174)
  f.listView = lv
  lv.rows = {}
  for i = 1, ROWS do
    local r = Panel(lv, W - 32, 48, 0.85); r:SetPoint("TOP", 0, -(i - 1) * 52)
    r:EnableMouse(true)
    r.btn = U.GearButton(r, 36); r.btn:SetPoint("LEFT", 5, 0)
    r.name = Text(r, "GameFontNormal", nil, "LEFT"); r.name:SetPoint("TOPLEFT", r.btn, "TOPRIGHT", 8, -1); r.name:SetWidth(W - 160)
    r.info = Text(r, "GameFontHighlightSmall", nil, "LEFT"); r.info:SetPoint("BOTTOMLEFT", r.btn, "BOTTOMRIGHT", 8, 1); r.info:SetWidth(W - 160)
    if r.name.SetWordWrap then r.name:SetWordWrap(false); r.info:SetWordWrap(false) end
    r.go = Button(r, "", 84, 22, function()
      local it = r.item
      if not it then return end
      if f.page == "reforge" then
        if not armed(r.go) then
          local def = TCF.REFORGE[it.q]
          arm(r.go, f, string.format("Reforging %s costs %s. Click Reforge again to go ahead.", TCF.GearLink(it), TCF:ReforgeCostText(it)))
          return
        end
        r.go.armedAt = nil
        local ok, why = TCF:Reforge(it.id)
        if not ok and why then TCF:Notice(why, "why") end
      else
        if (it.q or 0) >= 3 and not armed(r.go) then
          arm(r.go, f, string.format("Disenchanting destroys %s. Click Disenchant again to go ahead.", TCF.GearLink(it)))
          return
        end
        r.go.armedAt = nil
        local ok, why = TCF:Disenchant(it.id)
        if not ok and why then TCF:Notice(why, "why") end
      end
      f:Refresh()
    end)
    r.go:SetPoint("RIGHT", -8, 0)
    local function tip(tt)
      local it = r.item
      if not it then return end
      TCF:GearTooltip(tt, it)
      tt:AddLine(" ")
      if f.page == "reforge" then
        local rf = TCF.ReforgedGear(it.id)
        if rf then
          tt:AddLine("After reforging: " .. rf.name, 0.4, 1, 0.8)
          tt:AddLine(TCF.GearSummary and TCF.GearSummary(rf) or "", 1, 1, 1, true)
          tt:AddLine(string.format("Item level %d. The worn copy is reforged first, so your cat wears it right away.", rf.ilvl), 0.8, 0.8, 0.8, true)
        end
        tt:AddLine("Costs: " .. TCF:ReforgeCostText(it), 1, 0.82, 0, true)
        local why = TCF:ReforgeProblem(it.id)
        if why then tt:AddLine(why, 1, 0.4, 0.3, true) end
      else
        tt:AddLine("Disenchanting gives: " .. TCF.DisenchantPreview(it), 1, 0.82, 0, true)
        tt:AddLine("The item is gone for good. Only spare copies (not the ones your cat wears) can be disenchanted.", 0.8, 0.8, 0.8, true)
      end
    end
    Tip(r, tip); Tip(r.btn, tip); Tip(r.go, tip)
    lv.rows[i] = r
  end
  lv.empty = Text(lv, "GameFontHighlight", nil, "CENTER"); lv.empty:SetPoint("TOP", 0, -120); lv.empty:SetWidth(W - 80)
  if lv.empty.SetWordWrap then lv.empty:SetWordWrap(true) end
  lv.pageText = Text(f, "GameFontHighlightSmall"); lv.pageText:SetPoint("BOTTOM", 0, 40)
  lv.prev = Button(f, "<", 24, 22, function() f.list = f.list - 1; f:Refresh() end); lv.prev:SetPoint("RIGHT", lv.pageText, "LEFT", -6, 0)
  lv.next = Button(f, ">", 24, 22, function() f.list = f.list + 1; f:Refresh() end); lv.next:SetPoint("LEFT", lv.pageText, "RIGHT", 6, 0)
  lv.junk = Button(f, "Disenchant junk", 130, 22, function()
    local list, n, info = TCF:DisenchantableJunk()
    if n == 0 then TCF:Print("No junk to disenchant right now.", true); return end
    if not armed(lv.junk) then
      -- (1.9.3) the second click disenchants what this first click said, nothing more
      lv.junk.armedList, lv.junk.armedInfo = list, info
      local what = TCF.Commas(n) .. (n == 1 and " item" or " items")
      if info.all then
        arm(lv.junk, f, string.format("This disenchants %s your cat isn't wearing%s. Click Disenchant junk again to go ahead.", what,
          info.later > 0 and string.format(", including %s for later levels", TCF.Commas(info.later) .. (info.later == 1 and " item" or " items")) or ""))
      else
        arm(lv.junk, f, string.format("This disenchants %s of junk. Click Disenchant junk again to go ahead.", what))
      end
      return
    end
    lv.junk.armedAt = nil
    TCF:DisenchantJunk(lv.junk.armedList, lv.junk.armedInfo)
    lv.junk.armedList, lv.junk.armedInfo = nil, nil
    f:Refresh()
  end)
  lv.junk:SetPoint("BOTTOMLEFT", 16, 36)
  Tip(lv.junk, function(tt)
    local _, n, info = TCF:DisenchantableJunk()
    tt:AddLine("Disenchant junk", 1, 0.82, 0)
    if info.all then
      tt:AddLine("Disenchants every Uncommon, Rare and Epic item that Sell junk on the Gear page would sell. Your cat is wearing its best gear, so that is everything in your bag it isn't wearing, gear for later levels included. Worn gear is kept, and crafted and reforged gear can't be disenchanted.", 1, 1, 1, true)
    else
      tt:AddLine("Disenchants every Uncommon, Rare and Epic item that Sell junk on the Gear page would sell: gear that would lower your cat's Power, extra copies and gear your class can't use. Worn gear and upgrades are kept, and crafted and reforged gear can't be disenchanted.", 1, 1, 1, true)
      tt:AddLine("Equip best first to disenchant everything your cat isn't wearing.", 0.25, 1, 0.25, true)
    end
    tt:AddLine(string.format("Right now: %s.", TCF.Commas(n) .. (n == 1 and " item" or " items")), 0.7, 0.7, 0.7)
  end)
  if f.EnableMouseWheel then f:EnableMouseWheel(true) end
  f:SetScript("OnMouseWheel", function(s, d) if s.page ~= "enchant" then s.list = s.list - (d > 0 and 1 or -1); s:Refresh() end end)

  ---------------------------------------------------------------- refresh
  local function refreshEnchant()
    local cap, known, lrank = TCF:EnchantRankCap(), TCF:EnchantFormulaRank(), TCF:EnchantLevelRank()
    f.sub:SetText(string.format("Formulas known: rank |cffffd100%d|r of %d. Your cat's level allows rank |cffffd100%d|r. Enchants add |cff20ff20+%d Power|r now.",
      known, TCF.ENCHANT_MAX_RANK, lrank, TCF:EnchantPower()))
    for _, r in ipairs(ev.slots) do
      local it = wornItem(r.slot)
      local s = TCF.GEAR_SLOT_BY_KEY[r.slot]
      r.btn:SetGear(it, s and s.icon)
      r.name:SetText(slotName(r.slot) .. (it and ("  |c" .. TCF.RARITY[it.q].hex .. it.name .. "|r") or "  |cff888888empty|r"))
      local line, d, rr, saved = TCF:SlotEnchant(r.slot)
      if d then
        local off = not it and "  |cff888888(no item: not working)|r" or ""
        r.ench:SetText("|cff1eff00" .. d.name .. "|r " .. rr .. (saved > rr and string.format(" |cff888888(rank %d at level %d)|r", saved, saved * 10) or "") .. off)
      else
        r.ench:SetText("|cff888888No enchant|r")
      end
      r.sel:SetShown(r.slot == f.slot)
    end
    local slot = f.slot
    ev.head:SetText(slotName(slot))
    local _, d, rr = TCF:SlotEnchant(slot)
    ev.cur:SetText(d and ("Now: |cff1eff00" .. d.full .. "|r (" .. TCF.EnchantStatText(d.stats) .. ")") or "|cff888888No enchant on this slot yet.|r")
    ev.remove:SetShown(d ~= nil)
    if not armed(ev.remove) then ev.remove:SetText("Remove") end
    local lines = TCF.ENCHANTS_FOR_SLOT[slot] or {}
    for k, o in ipairs(ev.opts) do
      local line = lines[k]
      o.line = line
      if line then
        local best = TCF:EnchantBestRank(line.key)
        local _, first = nil, nil
        for i = 1, line.top do if line.ranks[i] then first = i; break end end
        local r = best or first
        o.rank = r
        local data = line.ranks[r]
        o.icon:SetTexture(TCF.Icon(line.icon, "Trade_Engraving"))
        o.name:SetText(data.full .. "  |cff999999rank " .. r .. "|r")
        o.stats:SetText("|cff20ff20" .. TCF.EnchantStatText(data.stats) .. "|r  |cff999999" .. line.role .. "|r")
        o.cost:SetText(TCF:EnchantCostText(TCF:EnchantCost(slot, r), true))
        local why = TCF:EnchantProblem(slot, line.key, r)
        local cur = TCF:EnchantState()[slot]
        local upgrade = cur and cur.key == line.key
        o.go:SetText(upgrade and "Upgrade" or "Enchant")
        o.go:SetEnabled(why == nil)
        o.why:SetText(why and ("|cffff5050" .. (upgrade and cur.rank >= r and "On this slot now" or "Not yet: hover for why") .. "|r") or "")
        o:Show()
      else
        o:Hide()
      end
    end
    f.foot:SetText("Enchants stay on their slot when you change gear. Learn formulas at your guild's Quartermaster. Disenchant spare gear for the materials.")
  end

  local function refreshList()
    local list
    if f.page == "reforge" then
      list = TCF:ReforgeCandidates()
      local craft = TCF:CraftProf()
      local guild = TCF.GUILDS[craft]
      local _, rname = TCF:GuildRank(craft)
      f.sub:SetText(string.format("%s, %s rank: |cffffd100%s|r Guild Marks, |cffffd100%s|r TapCoins. Uncommon items need Expert, Rare need Master, Epic need Grand Master. Each item can be reforged once.",
        guild and guild.name or "Your guild", rname, TCF.Commas(TCF:GuildMarks(craft)), TCF.Commas(TCF.db.coins or 0)))
      f.foot:SetText(string.format("Reforged: about 10%% more stats and 2 more item levels. It sells for the same as the plain item. Reforged items on your account: %d.", TCF:ReforgedCount()))
      lv.empty:SetText("|cff888888No Uncommon, Rare or Epic finds here. Items with a random bonus (\"of the Monkey\") and crafted gear can't be reforged.|r")
    else
      list = {}
      local bag, eq = TCF:Bag(), TCF:GearEquipped()
      for id, n in pairs(bag) do
        local it = TCF.GEAR[id]
        if it and n > 0 and not TCF:DisenchantProblem(id) then list[#list + 1] = it end
      end
      table.sort(list, function(a, b)
        if a.q ~= b.q then return a.q > b.q end
        if a.ilvl ~= b.ilvl then return a.ilvl > b.ilvl end
        return a.name < b.name
      end)
      f.sub:SetText("Turn spare Uncommon, Rare and Epic finds into enchanting materials. Better finds give better materials.\nYou have: " .. TCF:EnchantMatsText())
      f.foot:SetText("Crafted gear and gear your cat wears can't be disenchanted.")
      lv.empty:SetText("|cff888888No spare Uncommon, Rare or Epic finds to disenchant. Adventure, chests and expeditions drop them.|r")
    end
    local pages = max(1, math.ceil(#list / ROWS))
    f.list = max(1, min(pages, f.list or 1))
    for i, r in ipairs(lv.rows) do
      local it = list[(f.list - 1) * ROWS + i]
      if it ~= r.item then r.go.armedAt = nil end
      r.item = it
      if it then
        r.btn:SetGear(it)
        local have = TCF:Bag()[it.id] or 0
        r.btn.count:SetText(have > 1 and have or "")
        r.name:SetText("|c" .. TCF.RARITY[it.q].hex .. it.name .. "|r")
        if f.page == "reforge" then
          local why = TCF:ReforgeProblem(it.id)
          r.info:SetText(TCF:ReforgeCostText(it, true))
          if not armed(r.go) then r.go:SetText("Reforge") end
          r.go:SetEnabled(why == nil)
        else
          r.info:SetText(string.format("|cffffd100%d|r  Gives %s", it.ilvl, TCF.DisenchantPreview(it)))
          if not armed(r.go) then r.go:SetText("Disenchant") end
          r.go:SetEnabled(true)
        end
        r:Show()
      else
        r:Hide()
      end
    end
    lv.empty:SetShown(#list == 0)
    local paged = pages > 1
    lv.prev:SetShown(paged); lv.next:SetShown(paged); lv.pageText:SetShown(paged)
    lv.prev:SetEnabled(f.list > 1); lv.next:SetEnabled(f.list < pages)
    lv.pageText:SetText(f.list .. "/" .. pages)
    lv.junk:SetShown(f.page == "disenchant")
    if not armed(lv.junk) then lv.junk:SetText("Disenchant junk") end
  end

  function f:Refresh()
    for _, b in ipairs(self.tabs) do b:SetEnabled(b.key ~= self.page) end
    ev:SetShown(self.page == "enchant")
    lv:SetShown(self.page ~= "enchant")
    if self.page == "enchant" then
      lv.prev:Hide(); lv.next:Hide(); lv.pageText:Hide(); lv.junk:Hide()
      refreshEnchant()
    else
      refreshList()
    end
  end
  f:SetScript("OnShow", function(s) s:Refresh() end)
  self.forge = f
  return f
end

-- opens the Forge (on a page, and for the enchant page, on a slot); toggles when nothing is given
function TCF:ToggleForge(page, slot)
  local f = self.forge or self:CreateForge()
  if page or slot then
    f.page = page or "enchant"
    if slot and TCF.ENCHANT_GROUP[slot] then f.slot = slot end
    f.list = 1
    f:Show(); f:Refresh()
    return true
  end
  if f:IsShown() then f:Hide() else f:Show() end
  return f:IsShown()
end
function TCF:RefreshForge()
  local f = self.forge
  if f and f:IsShown() then f:Refresh() end
end

---------------------------------------------------------------- text helpers
-- what disenchanting an item gives, in words ("1-2 Strange Dust, sometimes Greater Magic Essence...")
function TCF.DisenchantPreview(it)
  local t = TCF.DisenchantTier(it.ilvl)
  local function name(k) local m = TCF.MAT_BY_KEY[k]; return m and m.name or k end
  if (it.q or 0) >= 4 then
    if (it.ilvl or 0) >= TCF.NEXUS_ILVL then return "1 or 2 Nexus Crystals" end
    return "2 to 4 " .. TCF.MatPluralName(t.shard, 2)
  elseif (it.q or 0) == 3 then
    if (it.ilvl or 0) >= TCF.NEXUS_ILVL then return "1 " .. name(t.shard) .. " (now and then a Nexus Crystal)" end
    return "1 " .. name(t.shard)
  end
  return name(t.dust) .. " mostly, sometimes " .. name(t.ess) .. " or a " .. name(t.shard)
end
-- the enchanting materials this cat has, as icons and counts ("none yet" when it has none)
function TCF:EnchantMatsText()
  local s = self:ProfState()
  local parts = {}
  for _, m in ipairs(TCF.ENCHANT_MATS) do
    local n = floor(s.mats[m.key] or 0)
    if n > 0 then parts[#parts + 1] = string.format("|T%s:14:14|t%s", TCF.Icon(m.icon, "Trade_Engraving"), TCF.Commas(n)) end
  end
  return #parts > 0 and table.concat(parts, " ") or "|cff888888none yet|r"
end

-- the enchant lines a slot's tooltip shows (paperdoll and the Forge)
function TCF:EnchantSlotLines(tt, slot)
  if not TCF.ENCHANT_GROUP[slot] then return end
  local line, d, r, saved = self:SlotEnchant(slot)
  if d then
    tt:AddLine(string.format("Enchanted: %s (%s)", d.full, TCF.EnchantStatText(d.stats)), 0.12, 1, 0, true)
    if saved > r then tt:AddLine(string.format("Rank %d works from level %d. Until then it works as rank %d.", saved, saved * 10, r), 0.7, 0.7, 0.7, true) end
    if not TCF:GearEquipped()[slot] then tt:AddLine("The slot is empty, so the enchant isn't working. Put an item in it.", 1, 0.5, 0.25, true) end
  else
    tt:AddLine("No enchant. The Forge (Gear page) can put one on this slot.", 0.6, 0.6, 0.6, true)
  end
end

---------------------------------------------------------------- hooks: Gear page button, paperdoll slots
-- the Forge button in the Gear page's header (UI_Gear.lua calls this once)
function TCF.UI.ForgeGearButton(page, win)
  local U = TCF.UI
  local b = U.Button(page, "Forge", 64, 22, function() TCF:ToggleForge(); TCF:PlaySound("click") end)
  b:SetPoint("TOPRIGHT", -232, -12)
  U.Tip(b, function(tt)
    tt:AddLine("The Artisan's Forge", 1, 0.82, 0)
    tt:AddLine("Enchant your gear slots, have your guild reforge a found item, and disenchant spare gear into enchanting materials.", 1, 1, 1, true)
    tt:AddLine("Enchants stay on the slot when you change gear. Ctrl-click a slot around your cat to enchant it.", 0.7, 0.7, 0.7, true)
  end)
  page.forgeBtn = b
  return b
end

-- a paperdoll slot's tooltip (UI.lua): its enchant, and how to change it
function TCF:ForgeSlotTooltip(tt, slot)
  if not TCF.ENCHANT_GROUP[slot] then return end
  tt:AddLine(" ")
  self:EnchantSlotLines(tt, slot)
  tt:AddLine("Ctrl-click: enchant this slot", 0, 1, 0)
end
-- a paperdoll slot's click (UI.lua): Ctrl-click opens the Forge on that slot (true: handled)
function TCF:ForgeSlotClick(slot, button)
  if button == "RightButton" or not (IsControlKeyDown and IsControlKeyDown()) then return false end
  if not TCF.ENCHANT_GROUP[slot] then return false end
  self:ToggleForge("enchant", slot)
  return true
end

-- the Forge follows the cat (class change, new gear, new materials)
do
  local refresh = TCF.RefreshAll
  if refresh then
    function TCF:RefreshAll(...)
      local a, b = refresh(self, ...)
      if self.forge and self.forge:IsShown() then pcall(self.forge.Refresh, self.forge) end
      return a, b
    end
  end
end

---------------------------------------------------------------- test boosts
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  R("Enchanting", "ench_formulas", "Learn every formula", function(self)
    local d = self:DepthState()
    d.qm = type(d.qm) == "table" and d.qm or {}
    d.qm[TCF.FORMULA_KEY] = TCF.ENCHANT_MAX_RANK
  end, { all = true })
  R("Enchanting", "ench_mats", "+100 enchanting materials", function(self)
    local s = self:ProfState()
    for _, m in ipairs(TCF.ENCHANT_MATS) do s.mats[m.key] = (s.mats[m.key] or 0) + 100 end
  end, { all = true })
  R("Enchanting", "ench_marks", "+20,000 Guild Marks", function(self)
    return self:AddGuildMarks(self:CraftProf(), 20000) > 0
  end, { all = true })
  R("Enchanting", "ench_kit", "Reforge catalysts", function(self)
    local s = self:ProfState()
    for _, r in ipairs(TCF.RARE_FINDS[self:MainProf()] or {}) do s.mats[r.key] = (s.mats[r.key] or 0) + 5 end
    for _, k in ipairs(self:ReforgeDailyMats()) do s.mats[k] = (s.mats[k] or 0) + 20 end
  end, { all = true })
  R("Enchanting", "ench_items", "Finds to reforge", function(self)
    local class, level = self.db.class, self:CD().level or 1
    local bag, got = self:Bag(), {}
    for _, it in ipairs(TCF.GEAR_LIST) do
      local q = it.q or 0
      if not got[q] and TCF.REFORGE[q] and not it.crafted and not it.suffix and not it.retired and not it.custom
        and not (TCF.GearFromHiddenTier and TCF.GearFromHiddenTier(it))
        and (it.req or 1) <= level and self:GearUsable(it, class) and TCF.ReforgedGear(it.id) then
        got[q] = true
        bag[it.id] = (bag[it.id] or 0) + 1
      end
    end
    return next(got) ~= nil
  end)
  R("Enchanting", "ench_best", "Best enchant on every slot", function(self)
    local state = self:EnchantState()
    for _, slot in ipairs(TCF.ENCHANT_SLOTS) do
      local line = TCF.ENCHANTS_FOR_SLOT[slot][1]
      state[slot] = { key = line.key, rank = line.top }
    end
  end)
  R("Enchanting", "ench_clear", "Remove every enchant", function(self)
    local cd = self:CD()
    cd.gearEnchant = {}
  end)
end
