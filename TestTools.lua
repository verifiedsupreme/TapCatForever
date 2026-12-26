-- TapCatForever: test tools (1.7.4). Test mode only (Core.lua: only ever on the developer's character).
--  * saved states: copy the whole save into one of three slots, and put it back later (reloads the UI)
--  * open or close anything: professions and gathering spots forced open or closed, or left to the game
--  * quick setters: cat level, skills, guild rank, Renown points, bag, Adventure, companions, TapCoins
-- Opened with the "Test tools" button in Settings (test mode) or /tcf tools.
local ADDON, TCF = ...
local floor, max, min = math.floor, math.max, math.min

TCF.TEST_SNAP_SLOTS = 3

---------------------------------------------------------------- saved states
-- a plain copy (no metatables, no shared tables, no cycles)
local function copy(v, seen)
  if type(v) ~= "table" then return v end
  seen = seen or {}
  if seen[v] then return seen[v] end
  local out = {}
  seen[v] = out
  for k, x in next, v do out[copy(k, seen)] = copy(x, seen) end
  return out
end
TCF.TestCopy = copy

local function snaps()
  local sv = TapCatForeverDB
  local s = rawget(sv, "testSnaps")
  if type(s) ~= "table" then s = {}; rawset(sv, "testSnaps", s) end
  return s
end

function TCF:TestSnapInfo(slot)
  local s = rawget(TapCatForeverDB, "testSnaps")
  return type(s) == "table" and s[slot] or nil
end

function TCF:TestSnapSave(slot)
  if not self:TestModeOn() or not slot or slot < 1 or slot > TCF.TEST_SNAP_SLOTS then return false end
  local sv = TapCatForeverDB
  local data = {}
  for k, v in next, sv do if k ~= "testSnaps" then data[k] = copy(v) end end
  local cd = self:CD()
  local cl = TCF.CLASS_BY_KEY and TCF.CLASS_BY_KEY[self.db.class]
  snaps()[slot] = { when = time(), data = data,
    label = string.format("%s, level %d, %s coins", cl and cl.name or "?", cd and cd.level or 1, TCF.Commas(self.db.coins or 0)) }
  self:Print(string.format("Test: saved this state in slot %d.", slot), true)
  return true
end

-- puts a saved state back: everything but the saved slots themselves, then reloads the UI
function TCF:TestSnapLoad(slot, noReload)
  if not self:TestModeOn() then return false end
  local snap = self:TestSnapInfo(slot)
  if not snap or type(snap.data) ~= "table" then return false end
  local sv = TapCatForeverDB
  local keep = rawget(sv, "testSnaps")
  setmetatable(sv, nil)
  local keys = {}
  for k in next, sv do keys[#keys + 1] = k end
  for _, k in ipairs(keys) do sv[k] = nil end
  for k, v in next, snap.data do sv[k] = copy(v) end
  rawset(sv, "testSnaps", keep)
  -- test mode stays on (you're testing), whatever the saved state had
  if type(sv.ui) == "table" then sv.ui.testMode = true end
  self:Print(string.format("Test: restored slot %d. Reloading.", slot), true)
  if not noReload and ReloadUI then ReloadUI() end
  return true
end

function TCF:TestSnapDelete(slot)
  if not self:TestModeOn() then return false end
  local s = rawget(TapCatForeverDB, "testSnaps")
  if type(s) == "table" then s[slot] = nil end
  return true
end

---------------------------------------------------------------- open or close anything
-- forced state for a key: true (open), false (closed) or nil (the game decides). Test mode only.
function TCF:TestForced(key)
  if not (self.db and self.TestModeOn and self:TestModeOn()) then return nil end
  local f = self.db.testForce
  if type(f) ~= "table" then return nil end
  return f[key]
end

-- Auto -> Open -> Closed -> Auto
function TCF:TestCycleForce(key)
  if not self:TestModeOn() then return nil end
  local f = self.db.testForce
  if type(f) ~= "table" then f = {}; self.db.testForce = f end
  if f[key] == nil then f[key] = true elseif f[key] == true then f[key] = false else f[key] = nil end
  if self.CheckProfUnlocks then self:CheckProfUnlocks() end
  self:MarkDirty(); self:RefreshAll()
  return f[key]
end

function TCF:TestClearForces()
  if not self:TestModeOn() then return end
  self.db.testForce = nil
  self:MarkDirty(); self:RefreshAll()
end

TCF.TEST_FORCES = {
  { "prof:herbalism", "Herbalism" }, { "prof:firstaid", "First Aid" }, { "prof:fishing", "Fishing" },
  { "prof:cooking", "Cooking" }, { "spots", "Gathering spots" },
}

---------------------------------------------------------------- quick setters
TCF.TEST_SETTERS = {
  { "level1",     "Cat level 1" },
  { "level60",    "Cat level 60" },
  { "skillmax",   "Skills to 300" },
  { "skill1",     "Skills to 1" },
  { "rankup",     "Guild rank up" },
  { "rankdown",   "Guild rank down" },
  { "rp",         "+5 Renown points" },
  { "runearned",  "+1T Trade Gold" },
  { "bagup",      "Bigger bag" },
  { "bagdown",    "Smaller bag" },
  { "advall",     "Adventure: all" },
  { "advreset",   "Adventure: reset" },
  { "compall",    "All companions" },
  { "compnone",   "No companions" },
  { "coins1m",    "+1M TapCoins" },
  { "coins0",     "TapCoins to 0" },
}

function TCF:TestSet(kind)
  if not self:TestModeOn() then return false end
  local db, cd = self.db, self:CD()
  local s = self.ProfState and self:ProfState()
  if kind == "level1" or kind == "level60" then
    cd.level = kind == "level1" and 1 or TCF.MAX_LEVEL; cd.xp = 0
    if self.SettleXP then self:SettleXP() end
  elseif (kind == "skillmax" or kind == "skill1") and s then
    local v = kind == "skillmax" and 300 or 1
    s.skill = type(s.skill) == "table" and s.skill or {}
    for k in pairs(TCF.FAMILIES or {}) do
      s.skill[k] = v
      s.skill[TCF.FAMILIES[k].craft] = v
      if v == 300 then s.skillBest = type(s.skillBest) == "table" and s.skillBest or {}; s.skillBest[k] = 300 end
    end
    for _, p in ipairs(TCF.PROFESSIONS or {}) do if not p.family then s.skill[p.key] = v end end
  elseif (kind == "rankup" or kind == "rankdown") and self.GuildRank and self.DepthState then
    local craft = self:CraftProf()
    local d = self:DepthState()
    local r = self:GuildRank(craft)
    local nr = max(1, min(#TCF.GUILD_RANKS, r + (kind == "rankup" and 1 or -1)))
    d.rep[craft] = TCF.GUILD_RANKS[nr].rep
    if self.CheckGuildTitle then self:CheckGuildTitle(craft) end
  elseif kind == "rp" and self.DepthState then
    local d = self:DepthState(); d.rp = (d.rp or 0) + 5
  elseif kind == "runearned" and s then
    s.runEarned = (s.runEarned or 0) + 1e12; s.lifetime = max(s.lifetime or 0, s.runEarned)
    if self.CheckProfUnlocks then self:CheckProfUnlocks() end
  elseif kind == "bagup" or kind == "bagdown" then
    local lv = self.MatBagLevel and self:MatBagLevel() or 1
    db.matBag = max(1, min(#(TCF.MAT_BAGS or { 1 }), lv + (kind == "bagup" and 1 or -1)))
  elseif kind == "advall" and TCF.AdvStageCode then
    local n = #TCF.TIERS
    cd.adv.best = TCF.AdvStageCode(n, self:AdvStages(n))
    -- every dungeon and raid counts as cleared just now: their companion cats join (Companions.lua)
    -- (1.9.0) not a tier that isn't out yet (TCF.TierHidden): its companion isn't offered
    if self.CompanionEarnFromClear then
      for i = 1, n do if not (TCF.TierHidden and TCF.TierHidden(i)) then self:CompanionEarnFromClear(i, true, true) end end
    end
  elseif kind == "advreset" then
    cd.adv.best = 0; cd.adv.tier, cd.adv.stage = 1, 1
  elseif kind == "compall" then
    self:TestCheat("companions")
  elseif kind == "compnone" and self.CompanionState then
    local cs = self:CompanionState()
    cs.owned, cs.walk, cs.walkShown = {}, nil, nil
    for _, c in pairs(db.classData or {}) do if type(c) == "table" then c.companion = nil end end
  elseif kind == "coins1m" then
    db.coins = (db.coins or 0) + 1000000
  elseif kind == "coins0" then
    db.coins = 0
  else
    return false
  end
  self:Print("Test: " .. kind .. ".", false)
  self:MarkDirty(); self:RefreshAll()
  return true
end

---------------------------------------------------------------- the window
local function stateText(v)
  if v == true then return "|cff66ff66Open|r" elseif v == false then return "|cffff5555Closed|r" end
  return "|cffaaaaaaAuto|r"
end

function TCF:CreateTestTools()
  local U = TCF.UI
  local Text, Button, Panel = U.Text, U.Button, U.Panel
  local W, H = 560, 470
  local f = CreateFrame("Frame", "TapCatForeverTestTools", UIParent, U.BT)
  f:SetSize(W, H); f:SetPoint("CENTER", 0, 40)
  f:SetFrameStrata("DIALOG"); f:SetToplevel(true)
  f:EnableMouse(true); f:SetMovable(true); f:RegisterForDrag("LeftButton")
  f:SetScript("OnDragStart", f.StartMoving); f:SetScript("OnDragStop", f.StopMovingOrSizing)
  if f.SetBackdrop then f:SetBackdrop(U.BACKDROP_DIALOG) end
  f:Hide()
  if UISpecialFrames then tinsert(UISpecialFrames, "TapCatForeverTestTools") end
  local title = Text(f, "GameFontNormalLarge", "|cffff6060Test tools|r"); title:SetPoint("TOP", 0, -16)
  local close = CreateFrame("Button", nil, f, "UIPanelCloseButton"); close:SetPoint("TOPRIGHT", -6, -6)

  -- saved states
  local snapBox = Panel(f, W - 32, 112, 0.9); snapBox:SetPoint("TOP", 0, -44)
  local st = Text(snapBox, "GameFontNormal", "Saved states", "LEFT"); st:SetPoint("TOPLEFT", 10, -8)
  local sh = Text(snapBox, "GameFontDisableSmall", "Restore puts the whole save back and reloads.", "RIGHT"); sh:SetPoint("TOPRIGHT", -10, -10)
  f.snapRows = {}
  for i = 1, TCF.TEST_SNAP_SLOTS do
    local y = -28 - (i - 1) * 26
    local lab = Text(snapBox, "GameFontHighlightSmall", nil, "LEFT"); lab:SetPoint("TOPLEFT", 10, y - 4); lab:SetWidth(W - 32 - 230)
    if lab.SetWordWrap then lab:SetWordWrap(false) end
    local save = Button(snapBox, "Save", 64, 20, function() TCF:TestSnapSave(i); f:Refresh() end)
    save:SetPoint("TOPRIGHT", -150, y)
    local load = Button(snapBox, "Restore", 70, 20, function()
      StaticPopupDialogs.TAPCATFOREVER_TESTRESTORE = {
        text = "Restore test slot " .. i .. "? Everything goes back to that saved state, and your UI reloads.",
        button1 = "Restore", button2 = CANCEL or "Cancel",
        OnAccept = function() TCF:TestSnapLoad(i) end,
        timeout = 0, whileDead = true, hideOnEscape = true, preferredIndex = 3,
      }
      StaticPopup_Show("TAPCATFOREVER_TESTRESTORE")
    end)
    load:SetPoint("LEFT", save, "RIGHT", 4, 0)
    local del = Button(snapBox, "X", 26, 20, function() TCF:TestSnapDelete(i); f:Refresh() end)
    del:SetPoint("LEFT", load, "RIGHT", 4, 0)
    f.snapRows[i] = { label = lab, load = load, del = del }
  end

  -- open or close
  local forceBox = Panel(f, W - 32, 92, 0.9); forceBox:SetPoint("TOP", snapBox, "BOTTOM", 0, -8)
  local ft = Text(forceBox, "GameFontNormal", "Open or close (click: Auto, Open, Closed)", "LEFT"); ft:SetPoint("TOPLEFT", 10, -8)
  local reset = Button(forceBox, "All auto", 80, 20, function() TCF:TestClearForces(); f:Refresh() end)
  reset:SetPoint("TOPRIGHT", -10, -6)
  f.forceBtns = {}
  local BW = floor((W - 32 - 20 - 8) / 3)
  for i, e in ipairs(TCF.TEST_FORCES) do
    local col, row = (i - 1) % 3, floor((i - 1) / 3)
    local b = Button(forceBox, "", BW, 22, function() TCF:TestCycleForce(e[1]); f:Refresh() end)
    b:SetPoint("TOPLEFT", 10 + col * (BW + 4), -32 - row * 26)
    b.entry = e
    f.forceBtns[i] = b
  end

  -- quick setters: four to a row
  local setBox = Panel(f, W - 32, 148, 0.9); setBox:SetPoint("TOP", forceBox, "BOTTOM", 0, -8)
  local qt = Text(setBox, "GameFontNormal", "Quick setters (the cat you're playing)", "LEFT"); qt:SetPoint("TOPLEFT", 10, -8)
  local SW = floor((W - 32 - 20 - 12) / 4)
  for i, e in ipairs(TCF.TEST_SETTERS) do
    local col, row = (i - 1) % 4, floor((i - 1) / 4)
    local b = Button(setBox, e[2], SW, 22, function() TCF:TestSet(e[1]); f:Refresh() end)
    b:SetPoint("TOPLEFT", 10 + col * (SW + 4), -30 - row * 28)
  end

  f.note = Text(f, "GameFontDisableSmall", nil, "CENTER"); f.note:SetPoint("BOTTOM", 0, 16); f.note:SetWidth(W - 40)
  f.note:SetText("Test mode only. These change your real save: keep a saved state to come back to.")
  local boosts = Button(f, "Boosts...", 90, 22, function() TCF:ToggleTestBoosts() end)
  boosts:SetPoint("TOPLEFT", 16, -14)

  function f:Refresh()
    for i, r in ipairs(self.snapRows) do
      local snap = TCF:TestSnapInfo(i)
      if snap then
        r.label:SetText(string.format("%d. %s |cffaaaaaa%s|r", i, snap.label or "", date and date("%m/%d %H:%M", snap.when or 0) or ""))
        r.load:Enable(); r.del:Enable()
      else
        r.label:SetText(string.format("%d. |cff777777empty|r", i))
        r.load:Disable(); r.del:Disable()
      end
    end
    for _, b in ipairs(self.forceBtns) do
      b:SetText(b.entry[2] .. ": " .. stateText(TCF:TestForced(b.entry[1])))
    end
  end
  f:SetScript("OnShow", function(self) self:Refresh() end)
  return f
end

function TCF:ToggleTestTools()
  if not self:TestModeOn() then
    if self.testTools then self.testTools:Hide() end
    return false
  end
  local f = self.testTools or self:CreateTestTools()
  self.testTools = f
  if f:IsShown() then f:Hide() else f:Show() end
  return true
end

---------------------------------------------------------------- give yourself anything (1.7.4)
-- Ctrl-click in the Compendium (test mode): a cosmetic or skin is yours, a gear piece goes in the bag,
-- a set gives every piece. Quietly, without salvage or achievements.
function TCF:TestGive(it)
  if not self:TestModeOn() or type(it) ~= "table" then return false end
  if TCF.GEAR and TCF.GEAR[it.id] == it then
    local bag = self:Bag()
    bag[it.id] = (bag[it.id] or 0) + 1
    self:Print("Test: " .. (TCF.GearLink and TCF.GearLink(it) or it.name) .. " is in your bag.", true)
  elseif TCF.ITEMS and TCF.ITEMS[it.id] then
    if not self.db.owned[it.id] then self.db.owned[it.id] = 1 end
    if self.NoteItemSource then self:NoteItemSource(it.id, "Test mode") end
    self:Print("Test: " .. TCF.ItemLink(it) .. " is yours.", true)
  else
    return false
  end
  self:MarkDirty(); self:RefreshAll()
  return true
end

function TCF:TestGiveSet(set)
  if not self:TestModeOn() or type(set) ~= "table" then return false end
  local bag, n = self:Bag(), 0
  if type((set.items or {})[1]) == "table" then
    -- a cosmetic set
    for _, it in ipairs(set.items) do if not self.db.owned[it.id] then self.db.owned[it.id] = 1; n = n + 1 end end
    self:Print(string.format("Test: %s (%d pieces) is yours.", set.name or "the set", n), true)
    self:MarkDirty(); self:RefreshAll()
    return true
  end
  for _, id in ipairs(set.items or {}) do
    if TCF.GEAR[id] and (bag[id] or 0) == 0 then bag[id] = 1; n = n + 1 end
  end
  self:Print(string.format("Test: %s (%d pieces) is in your bag.", set.name or "the set", n), true)
  self:MarkDirty(); self:RefreshAll()
  return true
end

---------------------------------------------------------------- boosts (1.8.0)
-- Every system adds its own test boosts here, so the Boosts page always covers everything:
--   TCF.RegisterTestBoost(group, key, label, fn, opts)   opts.all: part of the group's "All" button
--   TCF.RegisterTestDayReset(key, fn)                    "New day" runs every one of these
--   TCF.RegisterTestWeekReset(key, fn)                   "New week" runs every one of these (1.7.17)
-- fn(self) runs on the cat you're playing; return false (or error) to say it didn't apply.
-- This file loads right after Core.lua (TapCatForever.toc), so every feature file can register its
-- own boosts at load time. Boost keys are global: start them with the feature's own key.
TCF.TEST_BOOSTS = TCF.TEST_BOOSTS or {}
TCF.TEST_BOOST_GROUPS = TCF.TEST_BOOST_GROUPS or {}
TCF.TEST_DAY_RESETS = TCF.TEST_DAY_RESETS or {}
TCF.TEST_WEEK_RESETS = TCF.TEST_WEEK_RESETS or {}

function TCF.RegisterTestBoost(group, key, label, fn, opts)
  if type(fn) ~= "function" then return end
  for _, b in ipairs(TCF.TEST_BOOSTS) do if b.key == key then return end end
  local known = false
  for _, g in ipairs(TCF.TEST_BOOST_GROUPS) do if g == group then known = true end end
  if not known then TCF.TEST_BOOST_GROUPS[#TCF.TEST_BOOST_GROUPS + 1] = group end
  TCF.TEST_BOOSTS[#TCF.TEST_BOOSTS + 1] = { group = group, key = key, label = label, fn = fn, all = opts and opts.all }
end

function TCF.RegisterTestDayReset(key, fn)
  if type(fn) == "function" then TCF.TEST_DAY_RESETS[key] = fn end
end

function TCF.RegisterTestWeekReset(key, fn)
  if type(fn) == "function" then TCF.TEST_WEEK_RESETS[key] = fn end
end

local function boostByKey(key)
  for _, b in ipairs(TCF.TEST_BOOSTS) do if b.key == key then return b end end
end

-- runs one boost quietly; true when it applied
local function runBoost(self, b)
  local ok, r = pcall(b.fn, self)
  if not ok and self.Print then self:Print("Test: " .. b.label .. " failed: " .. tostring(r), true) end
  return ok and r ~= false
end

function TCF:TestBoost(key)
  if not self:TestModeOn() then return false end
  local b = boostByKey(key)
  if not b then return false end
  local done = runBoost(self, b)
  if done then self:Print("Test: " .. b.label .. ".", false) end
  self:MarkDirty(); self:RefreshAll()
  return done
end

-- every "all" boost in a group, or in every group when group is nil
function TCF:TestBoostAll(group)
  if not self:TestModeOn() then return 0 end
  local n = 0
  for _, b in ipairs(TCF.TEST_BOOSTS) do
    if b.all and (group == nil or b.group == group) and runBoost(self, b) then n = n + 1 end
  end
  self:Print(string.format("Test: %d boosts%s.", n, group and (" in " .. group) or ""), true)
  self:MarkDirty(); self:RefreshAll()
  return n
end

-- daily limits start over, as if a new day had begun: one reset fails, the rest still run
function TCF:TestNewDay()
  if not self:TestModeOn() then return 0 end
  local n = 0
  for key, fn in pairs(TCF.TEST_DAY_RESETS) do
    local ok, err = pcall(fn, self)
    if ok then n = n + 1 else self:Print("Test: day reset " .. tostring(key) .. " failed: " .. tostring(err), true) end
  end
  self:Print("Test: a new day. Daily limits start over.", true)
  self:MarkDirty(); self:RefreshAll()
  return n
end

-- weekly limits start over, as if the weekly reset (Tuesday) had come: one reset fails, the rest still run
function TCF:TestNewWeek()
  if not self:TestModeOn() then return 0 end
  local n = 0
  for key, fn in pairs(TCF.TEST_WEEK_RESETS) do
    local ok, err = pcall(fn, self)
    if ok then n = n + 1 else self:Print("Test: week reset " .. tostring(key) .. " failed: " .. tostring(err), true) end
  end
  self:Print("Test: a new week. Weekly limits start over.", true)
  self:MarkDirty(); self:RefreshAll()
  return n
end

-- skips time for Adventure, professions and everything that ticks with them (the "hour" cheat, n times)
function TCF:TestSkipHours(h)
  if not self:TestModeOn() then return false end
  for _ = 1, h do self:TestCheat("hour") end
  return true
end

---------------------------------------------------------------- boosts for the systems already here
local R = TCF.RegisterTestBoost

R("Time", "newday", "New day", function(self) self:TestNewDay() end)
R("Time", "newweek", "New week", function(self) self:TestNewWeek() end)
R("Time", "hour1", "Skip 1 hour", function(self) return self:TestSkipHours(1) end)
R("Time", "hour8", "Skip 8 hours", function(self) return self:TestSkipHours(8) end)
R("Time", "hour24", "Skip 24 hours", function(self) return self:TestSkipHours(24) end)

R("Cat", "coins10m", "+10M TapCoins", function(self) self.db.coins = (self.db.coins or 0) + 1e7 end, { all = true })
R("Cat", "lvl60", "Cat level 60", function(self) return self:TestSet("level60") end, { all = true })
R("Cat", "chests10", "+10 of each chest", function(self)
  for _, ch in ipairs(TCF.CHESTS or {}) do self.db.keys[ch.key] = (self.db.keys[ch.key] or 0) + 10 end
end, { all = true })
-- (1.9.3) TapCoins one short of the Shop's Adventurer's Strongbox, and exactly one Heroic Cache's price, to see
-- the chest cards' Open buttons off and on at the prices (Data.lua TCF.CHESTS cost)
R("Cat", "chestshort", "TapCoins 1 short of a Strongbox", function(self)
  local ch = TCF.CHEST_BY_KEY and TCF.CHEST_BY_KEY.strong
  if not (ch and ch.cost) then return false end
  self.db.coins = ch.cost - 1
end)
R("Cat", "chestheroic", "TapCoins for 1 Heroic Cache", function(self)
  local ch = TCF.CHEST_BY_KEY and TCF.CHEST_BY_KEY.heroic
  if not (ch and ch.cost) then return false end
  self.db.coins = ch.cost
end)
R("Cat", "comps", "All companions", function(self) self:TestCheat("companions") end, { all = true })
R("Cat", "advall", "Adventure: all", function(self) return self:TestSet("advall") end)

R("Professions", "gold1t", "+1T Trade Gold", function(self)
  local s = self:ProfState(); s.gold = (s.gold or 0) + 1e12; s.lifetime = (s.lifetime or 0) + 1e12
  s.runEarned = (s.runEarned or 0) + 1e12
  if self.CheckProfUnlocks then self:CheckProfUnlocks() end
end, { all = true })
-- (1.8.0) the next sale gives 1,000 more Renown: the Trade Gold earned in total goes up by what the
-- Renown curve needs (TCF.LifetimeForRenown, past 25,000 too, renownShift counted). Sell to get it.
R("Professions", "renown1k", "+1,000 Renown on the next sale", function(self)
  if not (TCF.LifetimeForRenown and self.RenownLifetime) then return false end
  local s = self:ProfState()
  local want = (s.renown or 0) + self:RenownOnReset() + 1000
  local add = TCF.LifetimeForRenown(want) - self:RenownLifetime()
  if add > 0 then
    s.lifetime = (s.lifetime or 0) + add
    s.runEarned = (s.runEarned or 0) + add
  end
  if self.CheckProfUnlocks then self:CheckProfUnlocks() end
  return self:RenownOnReset() >= 1000
end)
R("Professions", "profsopen", "Unlock professions", function(self) self:TestCheat("renown") end, { all = true })
R("Professions", "skills300", "Skills to 300", function(self) return self:TestSet("skillmax") end, { all = true })
R("Professions", "mats1k", "+1k every material", function(self)
  local s = self:ProfState()
  for key in pairs(TCF.MAT_BY_KEY or {}) do s.mats[key] = (s.mats[key] or 0) + 1000 end
end, { all = true })
R("Professions", "rp50", "+50 Renown points", function(self)
  if not self.DepthState then return false end
  local d = self:DepthState(); d.rp = (d.rp or 0) + 50
end, { all = true })
R("Professions", "rankmax", "Guild rank max", function(self)
  if not (self.DepthState and TCF.GUILD_RANKS) then return false end
  local craft = self:CraftProf()
  self:DepthState().rep[craft] = TCF.GUILD_RANKS[#TCF.GUILD_RANKS].rep
  if self.CheckGuildTitle then self:CheckGuildTitle(craft) end
end, { all = true })

R("Casino", "luckreset", "Lucky odds: fresh", function(self)
  if not self.CasinoLuck then return false end
  local l = self:CasinoLuck()
  l.net, l.used = 0, 0
end)
R("Casino", "respin", "Own Lucky Respin", function(self)
  if not self.CasinoData then return false end
  self:CasinoData().respin = time()
end, { all = true })
R("Casino", "norespin", "No Lucky Respin", function(self)
  if not self.CasinoData then return false end
  self:CasinoData().respin = nil
end)
-- (1.9.3) the slots' longest result lines, to check they fit in the client's font (no TapCoins move): each
-- click shows the next one
local wideAt = 0
local WIDE = {
  { win = 201250, bet = 40000, mult = 5, kind = "three", symbols = { "yarn", "yarn", "yarn" } },
  { win = 4025000, bet = 40000, mult = 100, kind = "three", symbols = { "cat", "cat", "cat" } },
  { win = 20000, bet = 10000, mult = 2, kind = "pair", symbols = { "yarn", "paw", "yarn" } },
}
R("Casino", "slotswide", "Slots: widest result", function(self)
  local cv = TCF.casinoView
  if not (cv and cv.slots and cv.slots.ShowResult) then return false end
  wideAt = wideAt % #WIDE + 1
  cv:SetView("slots")
  cv.slots:ShowResult(WIDE[wideAt])
end)

TCF.RegisterTestDayReset("casino", function(self) if self.CasinoLuck then local l = self:CasinoLuck(); l.net, l.used = 0, 0 end end)
-- (1.9.0) the login treat comes again on New day, and the streak goes on
TCF.RegisterTestDayReset("dailytreat", function(self)
  local d = self.db.daily
  if type(d) ~= "table" or not TCF.DailyYesterday then return end
  d.last = TCF.DailyYesterday()
  self:CheckDaily()
end)
-- (1.9.0) the Daily Wares' day is the server's now: New day gives a fresh stock at the first New Stock price
TCF.RegisterTestDayReset("shop", function(self)
  local shop = self.db.shop
  if type(shop) ~= "table" then return end
  shop.day, shop.featuredDay = "", ""
  if self.BuildShop then self:BuildShop() end
end)
TCF.RegisterTestDayReset("quests", function(self)
  if self.db.quests then self.db.quests.day = "" end
  if self.EnsureQuests then self:EnsureQuests() end
end)
TCF.RegisterTestWeekReset("quests", function(self)
  if self.db.quests then self.db.quests.week = "" end
  if self.EnsureQuests then self:EnsureQuests() end
end)

---------------------------------------------------------------- the Boosts window
-- one line per group heading, then its buttons four to a row; the wheel scrolls
local LINES, BW_COLS = 13, 4
-- a label wider than its button switches to the small font (measured in the normal font each time)
local function fitLabel(btn)
  if not (btn.GetFontString and btn.SetNormalFontObject) then return end
  if btn.fitSmall then
    btn:SetNormalFontObject("GameFontNormal"); btn:SetHighlightFontObject("GameFontHighlight")
    btn.fitSmall = nil
  end
  local fs = btn:GetFontString()
  local w = fs and fs.GetUnboundedStringWidth and fs:GetUnboundedStringWidth()
  if type(w) ~= "number" then w = fs and fs.GetStringWidth and fs:GetStringWidth() end
  local room = btn.GetWidth and btn:GetWidth()
  if type(w) == "number" and type(room) == "number" and room > 0 and w > room - 14 then
    btn:SetNormalFontObject("GameFontNormalSmall"); btn:SetHighlightFontObject("GameFontHighlightSmall")
    btn.fitSmall = true
  end
end
function TCF:CreateTestBoosts()
  local U = TCF.UI
  local Text, Button = U.Text, U.Button
  local W, H = 560, 470
  local f = CreateFrame("Frame", "TapCatForeverTestBoosts", UIParent, U.BT)
  f:SetSize(W, H); f:SetPoint("CENTER", 0, 40)
  f:SetFrameStrata("DIALOG"); f:SetToplevel(true)
  f:EnableMouse(true); f:SetMovable(true); f:RegisterForDrag("LeftButton")
  f:SetScript("OnDragStart", f.StartMoving); f:SetScript("OnDragStop", f.StopMovingOrSizing)
  if f.SetBackdrop then f:SetBackdrop(U.BACKDROP_DIALOG) end
  f:Hide()
  if UISpecialFrames then tinsert(UISpecialFrames, "TapCatForeverTestBoosts") end
  local title = Text(f, "GameFontNormalLarge", "|cffff6060Test boosts|r"); title:SetPoint("TOP", 0, -16)
  local close = CreateFrame("Button", nil, f, "UIPanelCloseButton"); close:SetPoint("TOPRIGHT", -6, -6)
  local every = Button(f, "Boost everything", 140, 22, function() TCF:TestBoostAll(); f:Refresh() end)
  every:SetPoint("TOPLEFT", 16, -14)

  local SW = floor((W - 32 - 12) / BW_COLS)
  f.heads, f.btns, f.alls, f.scroll = {}, {}, {}, 0
  for i = 1, LINES do
    local y = -46 - (i - 1) * 28
    local h = Text(f, "GameFontNormal", nil, "LEFT"); h:SetPoint("TOPLEFT", 18, y - 6); f.heads[i] = h
    local a = Button(f, "All", 60, 20, function(s) if s.group then TCF:TestBoostAll(s.group); f:Refresh() end end)
    a:SetPoint("TOPRIGHT", -18, y - 2); f.alls[i] = a
    f.btns[i] = {}
    for c = 1, BW_COLS do
      local b = Button(f, "", SW, 22, function(s) if s.key then TCF:TestBoost(s.key); f:Refresh() end end)
      b:SetPoint("TOPLEFT", 16 + (c - 1) * (SW + 4), y)
      f.btns[i][c] = b
    end
  end
  f.note = Text(f, "GameFontDisableSmall", nil, "CENTER"); f.note:SetPoint("BOTTOM", 0, 14); f.note:SetWidth(W - 40)
  f.note:SetText("Test mode only. Scroll for more. These change your real save: keep a saved state in Test tools.")
  -- where the list is: the groups shown now, of how many (the wheel scrolls through every group)
  f.pos = Text(f, "GameFontDisableSmall", nil, "RIGHT"); f.pos:SetPoint("TOPRIGHT", -40, -20)
  f:EnableMouseWheel(true)
  f:SetScript("OnMouseWheel", function(s, d) s.scroll = max(0, min((s.maxScroll or 0), s.scroll - d)); s:Refresh() end)

  -- the lines: { head = group } or { row = { boosts } }
  function f:Lines()
    local out = {}
    for _, g in ipairs(TCF.TEST_BOOST_GROUPS) do
      out[#out + 1] = { head = g }
      local row
      for _, b in ipairs(TCF.TEST_BOOSTS) do
        if b.group == g then
          if not row or #row == BW_COLS then row = {}; out[#out + 1] = { row = row } end
          row[#row + 1] = b
        end
      end
    end
    return out
  end

  function f:Refresh()
    local lines = self:Lines()
    self.maxScroll = max(0, #lines - LINES)
    self.scroll = min(self.scroll, self.maxScroll)
    local first, last = nil, nil
    local gi = 0
    for i, l in ipairs(lines) do
      if l.head then gi = gi + 1 end
      if i > self.scroll and i <= self.scroll + LINES and gi > 0 then first = first or gi; last = gi end
    end
    self.pos:SetText(first and string.format("Groups %d-%d of %d", first, last, #TCF.TEST_BOOST_GROUPS) or "")
    for i = 1, LINES do
      local l = lines[i + self.scroll]
      local h, a = self.heads[i], self.alls[i]
      h:SetText(l and l.head or ""); h:SetShown(l and l.head and true or false)
      local hasAll = false
      if l and l.head then for _, b in ipairs(TCF.TEST_BOOSTS) do if b.group == l.head and b.all then hasAll = true end end end
      a.group = hasAll and l.head or nil; a:SetShown(hasAll)
      for c = 1, BW_COLS do
        local btn, b = self.btns[i][c], l and l.row and l.row[c]
        btn.key = b and b.key or nil
        btn:SetText(b and b.label or "")
        fitLabel(btn)
        btn:SetShown(b and true or false)
      end
    end
  end
  f:SetScript("OnShow", function(self) self:Refresh() end)
  return f
end

function TCF:ToggleTestBoosts()
  if not self:TestModeOn() then
    if self.testBoosts then self.testBoosts:Hide() end
    return false
  end
  local f = self.testBoosts or self:CreateTestBoosts()
  self.testBoosts = f
  if f:IsShown() then f:Hide() else f:Show() end
  return true
end
