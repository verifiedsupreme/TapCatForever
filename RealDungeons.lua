-- TapCatForever: what finishing a real dungeon in WoW gives (1.7.12).
-- Gear is earned inside TapCat (farm the bosses in Adventure); looks come from the real dungeons:
--  * the dungeon's cosmetic set (CosmeticSets.lua, a set whose zone is a dungeon), all six pieces at
--    once, the first time the cat you're playing finishes it
--  * the dungeon's companion cat (Companions.lua, a companion whose tier is the dungeon), once
--  * its real bosses' cosmetics (RealBosses.lua) and the rare run skins (Dungeons.lua), as before
-- A box pops up: "You completed Scarlet Monastery. Here's your reward", with the cat wearing the set.
-- A run is matched to its Adventure zone by the instance's map ID, then by its name.
local ADDON, TCF = ...

-- Classic map IDs (GetInstanceInfo's 8th value) -> Adventure tier key
TCF.INSTANCE_TIER = {
  [389] = "rfc", [43] = "wc", [36] = "dm", [33] = "sfk", [48] = "bfd", [34] = "stocks", [90] = "gnomer",
  [47] = "rfk", [189] = "sm", [129] = "rfd", [70] = "uld", [209] = "zf", [349] = "mara", [109] = "st",
  [230] = "brd", [229] = "brs", [429] = "dim", [289] = "scholo", [329] = "strat",
  [309] = "zg", [409] = "mc", [249] = "ony", [509] = "aq20", [469] = "bwl", [531] = "aq40", [533] = "naxx",
}
-- other names the game uses for a dungeon
local ALIASES = {
  ["the temple of atal'hakkar"] = "st", ["temple of atal'hakkar"] = "st", ["stormwind stockade"] = "stocks",
  ["deadmines"] = "dm", ["stockade"] = "stocks", ["gnomeregan"] = "gnomer",
}

local function tierByKey(key)
  for i, t in ipairs(TCF.TIERS or {}) do if t.key == key then return t, i end end
end
TCF.TierByKey = tierByKey

-- the Adventure tier of a real run ({ id, name, type } from Dungeons.lua), or nil
function TCF.RealDungeonTier(run)
  if not run then return nil end
  local key = type(run.id) == "number" and TCF.INSTANCE_TIER[run.id]
  if key then return tierByKey(key) end
  local name = type(run.name) == "string" and not TCF.IsSecret(run.name) and run.name:lower() or nil
  if not name then return nil end
  if ALIASES[name] then return tierByKey(ALIASES[name]) end
  for i, t in ipairs(TCF.TIERS or {}) do if t.name:lower() == name then return t, i end end
  -- "Scarlet Monastery Library", "Dire Maul - East"
  for i, t in ipairs(TCF.TIERS or {}) do
    local tn = t.name:lower()
    if #tn >= 6 and (name:find(tn, 1, true) or tn:find(name, 1, true)) then return t, i end
  end
end

-- everything a real dungeon gives: { tier, set (a COSMETIC_SETS def), companions = {}, bossItems = { { item, boss, chance } } }
function TCF:RealDungeonRewards(tierKey)
  local t = tierByKey(tierKey)
  if not t then return nil end
  local r = { tier = t, companions = {}, bossItems = {} }
  for _, def in ipairs(TCF.COSMETIC_SETS or {}) do
    if def.realDungeon == t.key then r.set = def end
  end
  if not t.raid then
    for _, c in ipairs(TCF.COMPANIONS or {}) do if c.tier == t.key then r.companions[#r.companions + 1] = c end end
  end
  for _, b in ipairs(TCF.REAL_BOSSES or {}) do
    if b.place == t.name then
      for _, w in ipairs(b.rewards) do
        local it = TCF.ITEMS[w.id]
        if it then r.bossItems[#r.bossItems + 1] = { item = it, boss = b.name, chance = w.chance } end
      end
    end
  end
  return r
end

-- every real dungeon (and Elwynn Forest's Hogger) with something to earn, in Adventure order
function TCF:RealDungeonList()
  local out = {}
  for _, t in ipairs(TCF.TIERS or {}) do
    local r = self:RealDungeonRewards(t.key)
    if r and (r.set or #r.companions > 0 or #r.bossItems > 0) then out[#out + 1] = r end
  end
  return out
end

-- is this cosmetic earned in real WoW content (a dungeon set, a real boss's drop, a run skin)?
local realItems
function TCF:ItemFromRealDungeon(it)
  if not it then return false end
  if not realItems then
    realItems = {}
    for _, b in ipairs(TCF.REAL_BOSSES or {}) do for _, w in ipairs(b.rewards) do realItems[w.id] = true end end
  end
  if it.realDungeon or realItems[it.id] then return true end
  if it.source == "realboss" then return true end
  local g = it.get
  if g then for _, x in ipairs(g[1] and g or { g }) do if x.kind == "realdungeon" then return true end end end
  return false
end

-- Gives the run's dungeon set and companion to the cat you're playing; shows the reward box.
-- Returns true when anything was given.
function TCF:GrantRealDungeonReward(run)
  local t = TCF.RealDungeonTier(run)
  if not (t and self.db) then return false end
  local r = self:RealDungeonRewards(t.key)
  if not r then return false end
  local got = {}
  local reason = t.name .. " complete"
  if r.set then
    for _, it in ipairs(r.set.items) do
      if not self.db.owned[it.id] then
        self.db.owned[it.id] = 1
        if self.NoteItemSource then self:NoteItemSource(it.id, reason) end
        got[#got + 1] = it
      end
    end
  end
  local comps = (self.CompanionEarnFromClear and not t.raid) and self:CompanionEarnFromClear(t.key, true, true) or {}
  if #got == 0 and #comps == 0 then
    if r.set then self:Print(string.format("You completed %s. This cat already has the whole %s set.", t.name, r.set.name), true) end
    return false
  end
  local names = {}
  for _, it in ipairs(got) do names[#names + 1] = TCF.ItemLink(it) end
  for _, c in ipairs(comps) do names[#names + 1] = "|cffffd100" .. c.name .. "|r (companion)" end
  self:Print(string.format("You completed %s: %s", t.name, table.concat(names, ", ")), true)
  if self.PlaySound then self:PlaySound("ach") end
  if self.cat and self.cat.SetFaceFor then self.cat:SetFaceFor("sparkle", 3) end
  self:MarkDirty()
  if self.RefreshAll then self:RefreshAll() end
  self:ShowDungeonReward(t, r.set, got, comps)
  return true
end

---------------------------------------------------------------- the reward box
local function wearAll(self, items)
  for _, it in ipairs(items or {}) do
    if self.db.owned[it.id] and self:CanEquip(it) then
      if TCF.SLOT_BY_KEY[it.slot] and TCF.SLOT_BY_KEY[it.slot].look then self:LookOf()[it.slot] = it.id
      else self:GetLoadout()[it.slot] = it.id end
    end
  end
  if self.RefreshAll then self:RefreshAll() end
end

function TCF:ShowDungeonReward(t, set, items, comps)
  local U = TCF.UI
  local f = self.dungeonRewardWin
  if not f then
    f = CreateFrame("Frame", "TapCatForeverDungeonReward", UIParent, U.BT)
    f:SetSize(520, 330); f:SetPoint("CENTER", 0, 80)
    f:SetFrameStrata("DIALOG"); f:SetToplevel(true)
    f:EnableMouse(true); f:SetMovable(true); f:RegisterForDrag("LeftButton")
    f:SetScript("OnDragStart", f.StartMoving); f:SetScript("OnDragStop", f.StopMovingOrSizing)
    if f.SetBackdrop then f:SetBackdrop(U.BACKDROP_DIALOG) end
    if UISpecialFrames then tinsert(UISpecialFrames, "TapCatForeverDungeonReward") end
    local close = CreateFrame("Button", nil, f, "UIPanelCloseButton"); close:SetPoint("TOPRIGHT", -6, -6)
    f.title = U.Text(f, "GameFontNormalLarge", "", "CENTER"); f.title:SetPoint("TOP", 0, -20); f.title:SetWidth(480)
    f.sub = U.Text(f, "GameFontHighlight", "Here's your reward", "CENTER"); f.sub:SetPoint("TOP", f.title, "BOTTOM", 0, -6)
    -- the cat, wearing the set
    f.cat = TCF.CreateCat(f, 150, { preview = true })
    f.cat.frame:SetPoint("TOPLEFT", 24, -70)
    f.rows = {}
    for i = 1, 8 do
      local row = CreateFrame("Frame", nil, f); row:SetSize(300, 24)
      row:SetPoint("TOPLEFT", 196, -72 - (i - 1) * 26)
      row.icon = row:CreateTexture(nil, "ARTWORK"); row.icon:SetSize(22, 22); row.icon:SetPoint("LEFT")
      row.name = U.Text(row, "GameFontHighlight", "", "LEFT"); row.name:SetPoint("LEFT", row.icon, "RIGHT", 8, 0); row.name:SetWidth(266)
      f.rows[i] = row
    end
    f.note = U.Text(f, "GameFontDisableSmall", "", "LEFT"); f.note:SetPoint("BOTTOMLEFT", 24, 52); f.note:SetWidth(470)
    f.wear = U.Button(f, "Wear the set", 150, 26, function()
      wearAll(TCF, f.items); TCF:PlaySound("click"); f:Hide()
    end)
    f.wear:SetPoint("BOTTOMLEFT", 24, 18)
    f.ok = U.Button(f, "Close", 110, 26, function() f:Hide() end)
    f.ok:SetPoint("BOTTOMRIGHT", -24, 18)
    self.dungeonRewardWin = f
  end
  -- wear and preview the whole set the cat owns now (not only the pieces just given)
  local wear = {}
  if set then for _, it in ipairs(set.items) do if self.db.owned[it.id] and self:CanEquip(it) then wear[#wear + 1] = it end end end
  f.items = wear
  f.title:SetText("You completed " .. t.name)
  local list = {}
  for _, it in ipairs(items or {}) do
    local col = TCF.RARITY[it.rarity] and TCF.RARITY[it.rarity].hex or "ffffffff"
    list[#list + 1] = { icon = TCF.Icon(it.icon), text = "|c" .. col .. it.name .. "|r" }
  end
  for _, c in ipairs(comps or {}) do
    list[#list + 1] = { icon = TCF.Icon("Ability_Mount_WhiteTiger"), text = "|cffffd100" .. c.name .. "|r  companion cat" }
  end
  for i, row in ipairs(f.rows) do
    local e = list[i]
    if e then row.icon:SetTexture(e.icon); row.name:SetText(e.text); row:Show() else row:Hide() end
  end
  -- the cat wearing what was just given
  local look = self:GetAppearance()
  for _, it in ipairs(wear) do look[it.slot] = it end
  f.cat:ApplyAppearance(look)
  f.wear:SetShown(#wear > 0)
  f.note:SetText(set and string.format("The %s set is cosmetic only. Finish %s with another cat to give that cat the set too.", set.name, t.name)
    or "Companion cats are shared by all your cats. Choose one in the Companion Cats window.")
  f:Show()
  return f
end

---------------------------------------------------------------- the Compendium's Real Dungeons page
-- One row per real dungeon: its name and progress, then an icon for everything it gives (the set's
-- pieces, its companion, its real bosses' drops). Last, the skins any real dungeon run can find.
local RD_ROWS, RD_H, RD_ICON = 16, 27, 22
function TCF:RefreshCompendiumReal(f, ctx)
  local view = f.realView
  if not view then
    local UI = TCF.UI
    view = CreateFrame("Frame", nil, f)
    view:SetPoint("TOPLEFT", 18, ctx.top); view:SetSize(ctx.width, RD_ROWS * RD_H)
    view.rows = {}
    for i = 1, RD_ROWS do
      local r = CreateFrame("Frame", nil, view); r:SetSize(ctx.width, RD_H - 2)
      r:SetPoint("TOPLEFT", 0, -(i - 1) * RD_H)
      r.bg = r:CreateTexture(nil, "BACKGROUND"); r.bg:SetAllPoints(); r.bg:SetColorTexture(0.25, 0.45, 0.8, i % 2 == 0 and 0.12 or 0.06)
      r.name = UI.Text(r, "GameFontNormal", nil, "LEFT"); r.name:SetPoint("LEFT", 6, 0); r.name:SetWidth(170)
      if r.name.SetWordWrap then r.name:SetWordWrap(false) end
      r.count = UI.Text(r, "GameFontHighlightSmall", nil, "RIGHT"); r.count:SetPoint("LEFT", 176, 0); r.count:SetWidth(34)
      r.icons = {}
      for k = 1, 20 do
        local b = CreateFrame("Button", nil, r); b:SetSize(RD_ICON, RD_ICON)
        b:SetPoint("LEFT", 218 + (k - 1) * (RD_ICON + 4), 0)
        b.icon = b:CreateTexture(nil, "ARTWORK"); b.icon:SetAllPoints()
        b.check = b:CreateTexture(nil, "OVERLAY"); b.check:SetSize(12, 12); b.check:SetPoint("BOTTOMRIGHT", 3, -3)
        b.check:SetTexture("Interface\\Buttons\\UI-CheckBox-Check")
        b:SetScript("OnEnter", function(s)
          GameTooltip:SetOwner(s, "ANCHOR_RIGHT")
          if s.comp then
            TCF:CompanionTooltip(GameTooltip, s.comp)
          elseif s.item then
            TCF:ItemTooltip(GameTooltip, s.item, true)
            GameTooltip:AddLine(" ")
            GameTooltip:AddLine("Earned in real WoW dungeons", 0.45, 0.75, 1)
            for _, l in ipairs(TCF:HowToGet(s.item)) do GameTooltip:AddLine("- " .. l, 1, 1, 1, true) end
          end
          GameTooltip:Show()
        end)
        b:SetScript("OnLeave", function() GameTooltip:Hide() end)
        b:SetScript("OnClick", function(s)
          local it = s.item
          if it and IsShiftKeyDown and IsShiftKeyDown() and TCF.CompendiumPreview then TCF:CompendiumPreview(it); return end
          if it and TCF.db.owned[it.id] and TCF:CanEquip(it) and not TCF:IsEquipped(it) then TCF:Equip(it); TCF:PlaySound("click"); f:Refresh() end
        end)
        r.icons[k] = b
      end
      r:Hide()
      view.rows[i] = r
    end
    f.realView = view
  end
  view:Show()
  -- the rows: each dungeon, then "Any real dungeon" (the run skins)
  local rows = {}
  for _, rw in ipairs(self:RealDungeonList()) do
    local list = {}
    if rw.set then for _, it in ipairs(rw.set.items) do list[#list + 1] = { item = it } end end
    for _, c in ipairs(rw.companions) do list[#list + 1] = { comp = c } end
    for _, b in ipairs(rw.bossItems) do list[#list + 1] = { item = b.item } end
    rows[#rows + 1] = { name = rw.tier.name, list = list }
  end
  local any = {}
  for _, it in ipairs(TCF.ITEM_LIST) do
    local g = it.get
    if g and g.kind == "realdungeon" then any[#any + 1] = { item = it } end
  end
  if #any > 0 then rows[#rows + 1] = { name = "Any real dungeon", list = any } end
  local have, total, shown = 0, 0, {}
  for _, row in ipairs(rows) do
    local h = 0
    for _, e in ipairs(row.list) do
      e.owned = e.comp and self:CompanionOwned(e.comp.key) or (e.item and self.db.owned[e.item.id]) or false
      if e.owned then h = h + 1 end
    end
    row.have = h
    have, total = have + h, total + #row.list
    if ctx.passes(h == #row.list) then shown[#shown + 1] = row end
  end
  ctx.collected(have, total)
  local first = ctx.setPages(#shown, RD_ROWS)
  for i, r in ipairs(view.rows) do
    local row = shown[first + i]
    if row then
      r:Show()
      r.name:SetText(row.name)
      r.count:SetText((row.have == #row.list and "|cff40ff40" or "") .. row.have .. "/" .. #row.list .. (row.have == #row.list and "|r" or ""))
      for k, b in ipairs(r.icons) do
        local e = row.list[k]
        if e then
          b.item, b.comp = e.item, e.comp
          b.icon:SetTexture(e.item and TCF.Icon(e.item.icon) or TCF.Icon("Ability_Mount_WhiteTiger"))
          b.icon:SetDesaturated(not e.owned); b.icon:SetAlpha(e.owned and 1 or 0.5)
          b.check:SetShown(e.owned and true or false)
          b:Show()
        else
          b.item, b.comp = nil, nil
          b:Hide()
        end
      end
    else
      r:Hide()
    end
  end
  return #shown
end
