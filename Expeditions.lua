-- TapCatForever: Expeditions. Send a party of 3 of your class cats away for
-- real time (it keeps going while you're offline); they come back with
-- TapCoins, XP and sometimes chests. Stronger parties succeed more often.
-- Short trips are mostly for XP and TapCoins; chests come from the long ones.
local ADDON, TCF = ...

local floor, min, max, random = math.floor, math.min, math.max, math.random

-- rec: recommended total party power; tier: which Adventure tier's loot they find
-- chest: { chest key, chance on success }; rolls: bonus chest rolls (see ExpeditionBonusChance).
-- The trips under 2 hours can be re-sent all day, so they give no bonus rolls and only a
-- small chance (about 0.3 Pouches per slot-hour before 1.8.0; now 3 Prize Tickets for the Ticket Jar
-- each), well below the long trips.
-- hoard: the raid trips' chance of a Raider's Hoard on success, on top of their other chests
-- (about one Hoard every 2 days with both slots always on raids).
-- dchest: the dungeon trips' chance of a Dungeon Chest on success, on top of their other chests
-- (about 2.5% per hour away: about one a day with both slots always on dungeon trips).
TCF.EXPEDITIONS = {
  { key = "elwynn", name = "Scout Elwynn Forest",       dur = 15 * 60,    rec = 700,   coins = 12,  tier = 1,  rolls = 0, chest = { "pouch", 0.08 },  icon = "INV_Misc_Map_01" },
  { key = "westfall", name = "Westfall Bounty Hunt",    dur = 30 * 60,    rec = 1000,  coins = 25,  tier = 2,  rolls = 0, chest = { "pouch", 0.15 },  icon = "INV_Misc_Bandana_03" },
  { key = "dm", name = "Raid the Deadmines",             dur = 60 * 60,    rec = 1600,  coins = 45,  tier = 5,  rolls = 0, chest = { "pouch", 0.3 },   dchest = 0.02, icon = "INV_Misc_Bandana_03" },
  { key = "sm", name = "Storm Scarlet Monastery",        dur = 2 * 3600,   rec = 3400,  coins = 90,  tier = 11, rolls = 2, chest = { "strong", 0.25 }, dchest = 0.05, icon = "INV_Shield_03" },
  { key = "brd", name = "Delve Blackrock Depths",        dur = 4 * 3600,   rec = 5800,  coins = 160, tier = 17, rolls = 2, chest = { "strong", 0.5 },  dchest = 0.1, icon = "INV_Hammer_09" },
  { key = "strat", name = "Purge Stratholme",            dur = 6 * 3600,   rec = 6600,  coins = 230, tier = 21, rolls = 2, chest = { "strong", 0.7 },  dchest = 0.15, icon = "Spell_Shadow_RaiseDead" },
  { key = "mc", name = "Assault Molten Core",            dur = 8 * 3600,   rec = 7600,  coins = 320, tier = 23, rolls = 3, chest = { "heroic", 0.25 }, hoard = 0.1,  icon = "Spell_Fire_Elemental_Totem" },
  { key = "bwl", name = "Siege Blackwing Lair",          dur = 12 * 3600,  rec = 9400,  coins = 480, tier = 26, rolls = 3, chest = { "heroic", 0.4 },  hoard = 0.15, icon = "INV_Misc_Head_Dragon_Black" },
  { key = "naxx", name = "Storm Naxxramas",              dur = 24 * 3600,  rec = 12500, coins = 900, tier = 28, rolls = 3, chest = { "heroic", 0.6 },  hoard = 0.25, icon = "Spell_Shadow_AbominationExplosion" },
}
TCF.EXPEDITION_BY_KEY = {}
for _, e in ipairs(TCF.EXPEDITIONS) do TCF.EXPEDITION_BY_KEY[e.key] = e end
TCF.MAX_EXPEDITIONS = 2

-- (1.9.0) what a trip pays of its TapCoins (coins above): 75% on a success (give or take a fifth), 15% on a
-- failure (was 50% and 10%)
TCF.EXPEDITION_WIN_SHARE, TCF.EXPEDITION_FAIL_SHARE = 0.75, 0.15

-- Chance for each bonus chest roll. It grows with time away (full 50% from 4 hours),
-- so chests per hour don't reward re-sending short trips over and over.
function TCF.ExpeditionBonusChance(e)
  return 0.5 * min(1, e.dur / (4 * 3600))
end

local function state(self)
  self.db.expeditions = self.db.expeditions or { active = {} }
  return self.db.expeditions
end

-- a cat on a solo expedition (its expedition), or nil
function TCF:SoloExpeditionOf(class)
  for _, ex in ipairs(state(self).active) do
    for _, m in ipairs(ex.members) do if m == class then return ex end end
  end
end

-- away on a solo expedition or a party expedition (PartyExpeditions.lua), or about to go on one
function TCF:IsOnExpedition(class)
  return self:SoloExpeditionOf(class) or (self.GroupExpBusy and self:GroupExpBusy(class)) or nil
end

function TCF:PartyPower(members)
  local p = 0
  for _, c in ipairs(members) do p = p + self:CombatStats(c).power end
  return p
end

function TCF:ExpeditionChance(power, rec)
  local r = power / rec
  return max(0.05, min(0.97, 0.2 + 0.77 * r * r))
end

-- (1.9.1) why an expedition can't be picked now (a tier WoW: Forever hasn't added yet, Adventure.lua), or nil
function TCF:ExpeditionLocked(key)
  local e = TCF.EXPEDITION_BY_KEY[key]
  if not e then return "That expedition is gone." end
  if e.hidden or (TCF.TierHidden and TCF.TierHidden(e.tier)) then return string.format("%s isn't open right now.", e.name) end
  return nil
end

-- crate: an optional supply crate packed from the cats' own goods (Provisions.lua): "kit", "picnic" or "sack";
-- picked = true: it is the crate picked for every trip, so it stays home when it can't help on this one
-- again = true: sent again (Send again, Repeat): the line says so
function TCF:StartExpedition(key, members, crate, picked, again)
  local e = TCF.EXPEDITION_BY_KEY[key]
  local st = state(self)
  if not e or #members ~= 3 then return false, "Choose 3 cats." end
  local locked = self:ExpeditionLocked(key)
  if locked then return false, locked end
  if #st.active >= TCF.MAX_EXPEDITIONS then return false, "You can only run " .. TCF.MAX_EXPEDITIONS .. " expeditions at once." end
  local seen = {}
  for _, c in ipairs(members) do
    if seen[c] then return false, "Each cat can only go once." end
    if self:IsOnExpedition(c) then return false, TCF.CLASS_BY_KEY[c].name .. " is already away." end
    seen[c] = true
  end
  local power = self:PartyPower(members)
  local chance = self:ExpeditionChance(power, e.rec)
  local askedCrate = crate
  if crate and self.ProvisionsForSolo then
    local ok, why
    ok, why, crate, chance = self:ProvisionsForSolo(e, members, chance, crate, picked)
    if not ok then return false, why end
  end
  local now = time()
  -- pick: the crate asked for, so Send again asks for the same one (crate is what was really packed)
  table.insert(st.active, { key = key, members = { members[1], members[2], members[3] }, start = now,
    finish = now + e.dur, power = power, chance = chance, crate = crate, pick = askedCrate })
  self.db.stats.expeditionsSent = (self.db.stats.expeditionsSent or 0) + 1
  if again then
    self:Print(string.format("Sent again: |cffffd100%s|r (back in %s).", e.name, TCF.FormatDuration(e.dur)), true)
  else
    self:Print(string.format("Your party set out: |cffffd100%s|r (back in %s).", e.name, TCF.FormatDuration(e.dur)), true)
  end
  self:MarkDirty(); self:RefreshAll()
  return true
end

function TCF.FormatDuration(s)
  s = max(0, floor(s))
  if s >= 3600 then return string.format("%dh %02dm", floor(s / 3600), floor(s % 3600 / 60)) end
  if s >= 60 then return string.format("%dm %02ds", floor(s / 60), s % 60) end
  return s .. "s"
end

-- Collect a finished expedition: roll success and hand out rewards.
function TCF:ClaimExpedition(index)
  local st = state(self)
  local ex = st.active[index]
  if not ex or time() < ex.finish then return end
  table.remove(st.active, index)
  -- (1.9.1) remembered for Send again: the newest first, one per trip and party
  self:RememberExpedition(ex)
  local e = TCF.EXPEDITION_BY_KEY[ex.key]
  st.done = (st.done or 0) + 1
  self.db.stats.expeditions = (self.db.stats.expeditions or 0) + 1
  -- class achievements: expeditions finished by each class's cat (ClassAchievements.lua)
  if self.ClassCount then for _, c in ipairs(ex.members) do self:ClassCount(c, "exp", 1) end end
  -- every cat that went earns a little XP (5 per minute away; half if it failed)
  local won = random() <= ex.chance
  local xp = floor(e.dur / 60 * 5 * (won and 1 or 0.5))
  -- (a cat at the highest level gains no more XP; the line leaves XP out when none of them can)
  local canLevel = false
  for _, c in ipairs(ex.members) do
    if not (self.IsMaxLevel and self:IsMaxLevel(c)) then canLevel = true end
    self:AddClassXP(c, xp)
  end
  local xpText = canLevel and string.format(" and %d XP each", xp) or ""
  if not won then
    local coins = floor(e.coins * TCF.EXPEDITION_FAIL_SHARE)
    self:AddCoins(coins)
    self:Print(string.format("|cffff6060%s failed.|r Your cats limped home with %d TapCoins%s. Stronger gear raises the odds.", e.name, coins, xpText), true)
    if self.ProvisionsClaimSolo then self:ProvisionsClaimSolo(ex, e, false, xp) end
    self:MarkDirty(); self:RefreshAll()
    return false
  end
  self.db.stats.expeditionWins = (self.db.stats.expeditionWins or 0) + 1
  local coins = floor(e.coins * TCF.EXPEDITION_WIN_SHARE * (0.8 + random() * 0.4))
  self:AddCoins(coins)
  self:Print(string.format("|cff20ff20%s succeeded.|r +%d TapCoins%s.", e.name, coins, canLevel and string.format(", +%d XP for each cat", xp) or ""), true)
  -- (1.8.0) a "pouch" is 3 Prize Tickets for the Ticket Jar now (FairePouches.lua)
  if random() < e.chest[2] then self:AwardChestOrTickets(e.chest[1], e.name, "expedition") end
  if e.dchest and random() < e.dchest then self:AwardChest("dungeon", e.name) end
  if e.hoard and random() < e.hoard then self:AwardChest("raid", e.name) end
  -- extra chests instead of loose gear
  local bonus = TCF.ExpeditionBonusChance(e)
  for i = 1, e.rolls do
    if random() < bonus then self:AwardChestOrTickets(e.chest[1] == "heroic" and "strong" or "pouch", e.name, "expedition") end
  end
  -- a few skins are only brought home by expeditions (some by one expedition, some by any)
  self:RollSkinSource("expedition", function(g) return g.expedition == ex.key or g.expedition == "any" end,
    "Your party brought it home from " .. e.name, true)
  -- (1.7.17) supplies and the field haul (Provisions.lua)
  if self.ProvisionsClaimSolo then self:ProvisionsClaimSolo(ex, e, true, xp) end
  self:MarkDirty(); self:RefreshAll()
  return true
end

-- (1.7.11) Call a party back before it's home: the cats come home now with half the XP for the
-- time they were away (like a failed trip), and no TapCoins, chests or skins. A trip that is already
-- back is claimed instead. ex: the expedition itself (rows move as trips are claimed), or its index.
TCF.RECALL_XP = 0.5
function TCF.RecallXP(seconds)
  return floor(max(0, seconds) / 60 * 5 * TCF.RECALL_XP)
end
-- any of these cats below the highest level (so XP means something)
function TCF:AnyCanLevel(cats)
  for _, c in ipairs(cats or {}) do
    if TCF.CLASS_BY_KEY[c] and not (self.IsMaxLevel and self:IsMaxLevel(c)) then return true end
  end
  return false
end
function TCF:RecallExpedition(ex)
  local st = state(self)
  local index
  for i, a in ipairs(st.active) do if a == ex or i == ex then index = i; break end end
  ex = index and st.active[index]
  if not ex then return false end
  local now = time()
  if now >= ex.finish then return false, "They're already home. Claim your rewards instead." end
  table.remove(st.active, index)
  local e = TCF.EXPEDITION_BY_KEY[ex.key]
  local name = e and e.name or "the expedition"
  local xp = TCF.RecallXP(now - (ex.start or now))
  local canLevel = false
  for _, c in ipairs(ex.members) do
    if not (self.IsMaxLevel and self:IsMaxLevel(c)) then canLevel = true end
    if xp > 0 then self:AddClassXP(c, xp) end
  end
  self.db.stats.expeditionsRecalled = (self.db.stats.expeditionsRecalled or 0) + 1
  if xp > 0 and canLevel then
    self:Print(string.format("You called your party back from |cffffd100%s|r. Your cats came home with %d XP each.", name, xp), true)
  else
    self:Print(string.format("You called your party back from |cffffd100%s|r. Your cats are home.", name), true)
  end
  self:MarkDirty(); self:RefreshAll()
  return true
end

function TCF:ExpeditionsReady()
  local n, now = 0, time()
  for _, ex in ipairs(state(self).active) do if now >= ex.finish then n = n + 1 end end
  return n
end

-- (1.9.2) the Expeditions count on the Adventure tab and its Expeditions button: solo trips home to claim,
-- and the party slot when its trip is home or an invite waits for an answer (the Party button's (1)).
-- Returns the count, the solo trips home, and the party's 1 or 0.
function TCF:ExpeditionsWaiting()
  if not self.db then return 0, 0, 0 end
  local solo = self:ExpeditionsReady()
  local inv = self.GX and self.GX.inv
  local party = ((inv and inv.state == "invited") or (self.GroupExpReady and self:GroupExpReady())) and 1 or 0
  return solo + party, solo, party
end
-- what that count is, in a line each (tooltips)
function TCF:ExpeditionsWaitingLines()
  local _, solo, party = self:ExpeditionsWaiting()
  local out = {}
  if solo > 0 then out[#out + 1] = solo == 1 and "Expeditions: 1 trip is home to claim." or string.format("Expeditions: %d trips are home to claim.", solo) end
  if party > 0 then
    local inv = self.GX and self.GX.inv
    out[#out + 1] = (inv and inv.state == "invited") and "Expeditions: a party invite is waiting." or "Expeditions: your party trip is home to claim."
  end
  return out
end
-- (1.9.2) Expeditions is a view inside the Adventure tab: every way in opens the window there. view:
-- "solo" or "party" (the Solo / Party switch), or nil for the one shown last
function TCF:OpenExpeditions(view)
  if not self.window and self.CreateWindow then self:CreateWindow() end
  local win = self.window
  if not win then return end
  if not win:IsShown() then win:Show() end
  win.menuOpen = nil
  if win.compactChar then win.compactChar = nil end
  if view == "solo" or view == "party" then win.expView = view end
  win:SelectTab(win.TAB_EXPEDITIONS or 4)
  return win
end

---------------------------------------------------------------- send again (1.9.1)
-- After a trip is claimed its cats can go again with one click (the free row's Send again, or Again on a
-- row that is home: claim and send in one). Repeat (a box on a row under way) does that by itself when the
-- party is home: while you play, and at login for a party that came home while you were away (its result
-- goes on the welcome back card). Solo trips only: a party expedition waits for other players' answers.
TCF.EXPEDITION_AGAIN_KEEP = 2

local function sameTrip(a, b)
  if a.key ~= b.key then return false end
  for i = 1, 3 do if a.members[i] ~= b.members[i] then return false end end
  return true
end

-- a claimed trip, to send again: { key, members, crate (the one asked for), rep }
function TCF:RememberExpedition(ex)
  local st = state(self)
  if type(st.again) ~= "table" then st.again = {} end
  local trip = { key = ex.key, members = { ex.members[1], ex.members[2], ex.members[3] }, crate = ex.pick, at = time() }
  for i = #st.again, 1, -1 do if sameTrip(st.again[i], trip) then table.remove(st.again, i) end end
  table.insert(st.again, 1, trip)
  while #st.again > TCF.EXPEDITION_AGAIN_KEEP do table.remove(st.again) end
  return trip
end

-- the claimed trips that could go again, newest first
function TCF:ExpeditionAgainList()
  local st = state(self)
  return type(st.again) == "table" and st.again or {}
end

-- why a trip can't go again now, or nil
function TCF:ExpeditionAgainProblem(trip)
  if type(trip) ~= "table" or type(trip.members) ~= "table" or #trip.members ~= 3 then return "Choose 3 cats." end
  local locked = self:ExpeditionLocked(trip.key)
  if locked then return locked end
  if #state(self).active >= TCF.MAX_EXPEDITIONS then return "Both expedition slots are in use." end
  for _, c in ipairs(trip.members) do
    local cl = TCF.CLASS_BY_KEY[c]
    if not cl then return "Choose 3 cats." end
    if self:IsOnExpedition(c) then return string.format("Your %s cat is away on another expedition.", cl.name) end
  end
  return nil
end

-- sends a trip again: the same cats, the same place, the same crate when it can be packed (else none)
function TCF:SendExpeditionAgain(trip, rep)
  local why = self:ExpeditionAgainProblem(trip)
  if why then return false, why end
  local ok, err = self:StartExpedition(trip.key, trip.members, trip.crate, true, true)
  if not ok and trip.crate then ok, err = self:StartExpedition(trip.key, trip.members, nil, true, true) end
  if not ok then return false, err end
  local st = state(self)
  local ex = st.active[#st.active]
  if rep then ex.rep = true end
  -- it is under way again, so it no longer waits on a free row
  for i = #(st.again or {}), 1, -1 do if sameTrip(st.again[i], trip) then table.remove(st.again, i) end end
  return true
end

-- Again on a row that is home: claim it, then send the same cats
function TCF:ClaimAndSendAgain(index)
  local st = state(self)
  local ex = st.active[index]
  if not ex or time() < ex.finish then return false end
  local rep = ex.rep
  local won = self:ClaimExpedition(index)
  local trip = st.again and st.again[1]
  if not trip then return false, nil, won end
  local ok, why = self:SendExpeditionAgain(trip, rep)
  return ok, why, won
end

-- the Repeat box of a trip under way
function TCF:SetExpeditionRepeat(ex, on)
  if type(ex) ~= "table" then return false end
  ex.rep = on and true or nil
  self:MarkDirty()
  return true
end

-- a line for the welcome back card (WelcomeBack.lua): false when it can't take it (the window is open)
-- (1.9.2) what: "home", "again" or "stuck" (claimed, couldn't go again), counted for the card's merged line
local function card(self, row, line, what)
  local ok = self.AwayAdd and self:AwayAdd("expeditions", row, line) or false
  if ok and what and self.AwayCount then self:AwayCount("expeditions", what) end
  return ok
end

-- Tell the player once when a party is back (also for parties that came home while they were offline),
-- and keep the window's countdown and Claim button current. A party home with Repeat on is claimed and
-- sent again. atLogin: called from the login catch-up (WelcomeBack.lua): parties that came home while you
-- were away go on the welcome back card, quietly.
function TCF:ExpeditionsTick(atLogin)
  local db = self.db
  if not db or not db.expeditions then return end
  -- (the timer waits for the login catch-up, which hands this its own atLogin call: WelcomeBack.lua)
  if not atLogin and self.AwayLoginEnd and not self.awayReady then return end
  local now = time()
  local active = db.expeditions.active
  local i = 1
  while i <= #active do
    local ex = active[i]
    local nextI = i + 1
    if now >= ex.finish and not ex.notified then
      ex.notified = true
      local e = TCF.EXPEDITION_BY_KEY[ex.key]
      local name = e and e.name or "an expedition"
      local row = { title = "Expeditions", icon = "INV_Misc_Map_01", open = "expeditions", button = "Claim" }
      if ex.rep then
        -- Repeat: claim and go again (at login quietly: the card says what happened)
        local quiet = self.awaySilent
        if atLogin then self.awaySilent = true end
        local ok, sent, why, won = pcall(self.ClaimAndSendAgain, self, i)
        self.awaySilent = quiet
        if not ok then error(sent, 0) end
        local result = won and "a success" or "it failed"
        -- on the card (at login, or after a long while with the window closed); a notice while you play
        if sent then
          -- (nothing to claim: no Claim, so Collect and the card's grey line leave it alone)
          card(self, { title = row.title, icon = row.icon, open = row.open, button = "Open" },
            string.format("%s came home (%s) and set out again.", name, result), "again")
        else
          local line = string.format("%s came home (%s). It couldn't go again: %s", name, result, why or "")
          local carded = card(self, row, line, "stuck")
          if not (atLogin and carded) then self:Print(line, true) end
        end
        nextI = i   -- the row was claimed (and maybe sent again at the end of the list)
      else
        if atLogin then
          card(self, row, string.format("%s is home.", name), "home")
        else
          -- while you play: a notice now, and a line on the card if the window stays closed a long while
          card(self, row, string.format("%s is home.", name), "home")
          self:Print(string.format("Your party is back from |cffffd100%s|r. Open Expeditions on the Adventure tab to claim the rewards.", name), true)
        end
      end
      self:MarkDirty()
    end
    i = nextI
  end
end

local notifier = CreateFrame("Frame")
local notifyAcc = 0
notifier:SetScript("OnUpdate", function(_, elapsed)
  notifyAcc = notifyAcc + elapsed
  if notifyAcc < 1 then return end
  notifyAcc = 0
  TCF:ExpeditionsTick(false)
end)

---------------------------------------------------------------- test mode boosts (TestTools.lua)
if TCF.RegisterTestBoost then
  -- every solo trip under way comes home now (Claim, Again and Repeat can be tried at once)
  TCF.RegisterTestBoost("Expeditions", "expdone", "Expeditions: every trip home now", function(self)
    local st = state(self)
    if #st.active == 0 then return false end
    for _, ex in ipairs(st.active) do ex.finish = time() - 1; ex.start = math.min(ex.start, ex.finish - 60) end
    return true
  end)
end
