-- TapCatForever: rewards for real dungeon and raid runs in WoW.
--
-- A run starts when you enter a dungeon/raid instance. Every boss kill
-- (ENCOUNTER_END with success) pays a few TapCoins. The run counts as finished
-- when its last boss dies (1.7.17 hotfix: RealDungeons.lua TCF.DUNGEON_FINAL_BOSSES; a place with
-- wings that WoW runs as separate instances, like Scarlet Monastery, has one per wing; 1.8.x: WoW:
-- Forever's own dungeons too, TCF.FOREVER_DUNGEONS, each with its own set), or when the
-- group finder reports completion (LFG_COMPLETION_REWARD). Until 1.7.17 leaving after 2 boss kills
-- (3 in a raid) and 5 minutes also counted, so a group that wiped early and left still got the set.
-- (1.7.12) Finishing gives looks, not gear (gear is farmed in Adventure): the dungeon's cosmetic set
-- and companion cat, in a reward box (RealDungeons.lua), the first time each cat finishes it. Each
-- dungeon also rolls the rare run skins once a day and each raid once a week (per character), and
-- at most DUNGEON_CHESTS_PER_DAY dungeons a day roll them, so repeat runs can't farm skins.
-- (1.9.1) Every real raid boss gives a Raider's Hoard, once per boss each week per character (TCF:RaidHoardKill).
local ADDON, TCF = ...

local BOSS_COINS = { party = 15, raid = 30 }   -- (1.9.0, was 5 / 10)
local RESUME_SECONDS = 30 * 60    -- coming back within this keeps the run (bosses and time) going
local DUNGEON_REPEAT = 18 * 3600  -- the same dungeon pays its chest again after this
local WEEK = 7 * 86400
local DUNGEON_CHESTS_PER_DAY = 2  -- account-wide; raids are limited by their weekly lockout instead

local function safeEq(a, b)
  if TCF.IsSecret(a) then return false end
  local ok, eq = pcall(function() return a == b end)
  return ok and eq
end

local function currentInstance()
  if not IsInInstance then return nil end
  local inInstance, itype = IsInInstance()
  if not inInstance or (itype ~= "party" and itype ~= "raid") then return nil end
  local name, _, _, _, _, _, _, instanceID = GetInstanceInfo()
  if TCF.IsSecret(name) then name = itype == "raid" and "a raid" or "a dungeon" end
  -- the id is used as a table key below, so it must never be a secret value
  if TCF.IsSecret(instanceID) or type(instanceID) ~= "number" then instanceID = -1 end
  return { id = instanceID, name = name, type = itype }
end

-- (1.5.3-1.7.11) Finishing a real dungeon gave a Dungeon Chest and a raid a Raider's Hoard. (1.7.12)
-- Real runs give looks now (RealDungeons.lua); Dungeon Chests come from Adventure and expeditions.
-- (1.9.1) Every real raid boss gives a Raider's Hoard again, once per boss each week (TCF:RaidHoardKill below).
-- How often a real dungeon run rolls the Heroic Cache's skins (below level 50 / from level 50).
TCF.DUNGEON_HEROIC_SKIN_LOW, TCF.DUNGEON_HEROIC_SKIN_HIGH = 0.10, 0.25
TCF.DUNGEON_CHEST_TEXT = "Defeat the last boss of a real dungeon in WoW with TapCatForever on for its cosmetic set and companion cat, the first time with each cat. Each dungeon also has a chance at rare skins once a day, up to " .. DUNGEON_CHESTS_PER_DAY .. " dungeons a day across all your characters. Every boss you defeat in a real raid gives a Raider's Hoard, once a week for each boss on each character."

-- When the current weekly reset started (raids pay once per reset).
local function lastWeeklyReset(now)
  if C_DateAndTime and C_DateAndTime.GetSecondsUntilWeeklyReset then
    local ok, left = pcall(C_DateAndTime.GetSecondsUntilWeeklyReset)
    if ok and type(left) == "number" and not TCF.IsSecret(left) then return now + left - WEEK end
  end
  return now - WEEK
end

-- Per-character record of which instances already rolled their rare skins today. Lockouts are per
-- character, so this lives in the character's own saved table (Core.lua bindCharacter).
local function paidLog(db)
  local holder = TCF.charData or db
  holder.dungeonPaid = holder.dungeonPaid or {}
  local log = holder.dungeonPaid
  local now = time()
  for k, t in pairs(log) do if now - t > WEEK + 86400 then log[k] = nil end end
  return log
end

-- Why this run can't roll its rare skins right now, or nil if it can.
local function chestBlocked(db, run)
  local now = time()
  if run.id ~= -1 then
    local paidAt = paidLog(db)[run.type .. ":" .. run.id]
    if paidAt then
      if run.type == "raid" and paidAt >= lastWeeklyReset(now) then return "You already finished " .. (run.name or "this raid") .. " this week: its rare skins can drop again after the weekly reset." end
      if run.type ~= "raid" and now - paidAt < DUNGEON_REPEAT then return "You already finished " .. (run.name or "this dungeon") .. " today: its rare skins can drop again tomorrow." end
    end
  end
  if run.type == "party" then
    local day = db.dungeonDay
    if day and day.day == date("%Y%m%d") and day.n >= DUNGEON_CHESTS_PER_DAY then
      return "Your characters already finished " .. DUNGEON_CHESTS_PER_DAY .. " dungeons today: rare skins can drop again tomorrow."
    end
  end
end

-- for the in-dungeon banner (UI_DungeonBanner.lua): where you are, why no chest, the limits
TCF.CurrentInstance = currentInstance
TCF.DUNGEON_BOSS_COINS, TCF.DUNGEON_CHESTS_PER_DAY = BOSS_COINS, DUNGEON_CHESTS_PER_DAY
function TCF:DungeonChestBlockedReason(run) return chestBlocked(self.db, run) end

function TCF:DungeonComplete(run, how)
  if run.rewarded then return end
  run.rewarded = true
  local db = self.db
  -- (1.7.12) the dungeon's set and companion, the first time each cat finishes it (no daily limit)
  local gave = self.GrantRealDungeonReward and self:GrantRealDungeonReward(run, how)
  local blocked = chestBlocked(db, run)
  if blocked then
    -- boss TapCoins were already paid; repeats don't count as new runs
    if not gave then self:Print(blocked .. " Bosses still give TapCoins.", true) end
    return
  end
  if run.id ~= -1 then paidLog(db)[run.type .. ":" .. run.id] = time() end
  if run.type == "party" then
    local today = date("%Y%m%d")
    if not db.dungeonDay or db.dungeonDay.day ~= today then db.dungeonDay = { day = today, n = 0 } end
    db.dungeonDay.n = db.dungeonDay.n + 1
  end
  local stat = run.type == "raid" and "raids" or "dungeons"
  db.stats[stat] = (db.stats[stat] or 0) + 1
  if self.cat then self.cat:Celebrate((run.name or "Dungeon"), 0.2, 1, 0.2, (run.type == "raid" and "Raid" or "Dungeon") .. " complete") end
  -- a few skins are only found in real dungeon or raid runs (once a day per dungeon)
  local won = self:RollSkinSource("realdungeon", function(g) return g.run == run.type or g.run == "any" end,
    "Found after " .. (run.name or (run.type == "raid" and "a raid" or "a dungeon")))
  -- Dungeons used to give a Heroic Cache now and then (10% of runs from level 20, 25% from 50).
  -- They don't any more, so the Heroic Cache's own skins (the Golden Treasure Cat; the
  -- Diamond Cat left it in 1.6.0) roll here at those old odds instead, without the extra chest.
  -- At most one skin a run.
  if not won and run.type == "party" then
    local lvl = UnitLevel and UnitLevel("player") or 60
    if TCF.IsSecret(lvl) or type(lvl) ~= "number" then lvl = 60 end
    if lvl >= 20 and math.random() < (lvl >= 50 and TCF.DUNGEON_HEROIC_SKIN_HIGH or TCF.DUNGEON_HEROIC_SKIN_LOW) then
      self:RollSkinSource("chest", function(g) return g.chest == "heroic" end,
        "Found after " .. (run.name or "a dungeon"))
    end
  end
end

function TCF:DungeonCheck()
  local db = self.db
  local here = currentInstance()
  local run = db.dungeonRun
  local now = time()
  -- a run saved by an older version carries on as it is (same fields); anything unreadable is dropped
  if run ~= nil and (type(run) ~= "table" or (run.leftAt ~= nil and type(run.leftAt) ~= "number")) then db.dungeonRun, run = nil, nil end
  if run and not run.leftAt and (not here or here.id ~= run.id) then
    -- left the instance. (1.7.17 hotfix) Leaving never finishes a run any more: only its last boss does.
    if run.rewarded then
      db.dungeonRun = nil
      run = nil
    else
      -- not finished yet (stepped out, or released after a wipe): keep it so coming
      -- back in carries on with the bosses already killed instead of starting over
      run.leftAt = now
    end
  end
  if run and run.leftAt then
    if here and here.id == run.id and now - run.leftAt <= RESUME_SECONDS then
      run.leftAt = nil
    elseif here or now - run.leftAt > RESUME_SECONDS then
      db.dungeonRun = nil
      run = nil
    end
  end
  if here and not run then
    db.dungeonRun = { id = here.id, name = here.name, type = here.type, bosses = 0, start = now, rewarded = false }
  end
end

-- A boss died in this run: its TapCoins, and the run is finished when it was the run's last boss
-- (matched by encounter ID, the boss units' NPC IDs or the English name: RealDungeons.lua).
function TCF:DungeonBossKilled(run, encounterID, encounterName)
  run.bosses = (tonumber(run.bosses) or 0) + 1
  local coins = BOSS_COINS[run.type] or BOSS_COINS.party
  self:AddCoins(coins)
  -- the boss units once more (a boss that appears late), then the last boss check
  if self.RealBossScanBossUnits then self:RealBossScanBossUnits() end
  -- (1.8.x) a WoW: Forever dungeon is a place too (RealDungeons.lua TCF.FOREVER_DUNGEONS), with its own last boss
  local tier = TCF.RealDungeonTier and TCF.RealDungeonTier(run)
  local last = self.DungeonFinalBossKill and self:DungeonFinalBossKill(tier and tier.key, encounterID, encounterName,
    TCF.EncounterNpcsSeen and TCF.EncounterNpcsSeen(), TCF.EncountersActive and TCF.EncountersActive())
  if last and not run.rewarded then
    -- a place that couldn't be told (a hidden map ID and name) is the one this last boss belongs to
    if not tier then run.tierKey = last.tier end
    -- (1.8.0) an unreleased place's last boss is only a guess (Half-Pint Tavern): chat doesn't name it as one
    local place = TCF.RealDungeonPlace and TCF.RealDungeonPlace(last.tier)
    if place and place.unreleased then
      self:Print(string.format("Boss defeated: +%d TapCoins. This run is finished.", coins))
    else
      self:Print(string.format("%s defeated: +%d TapCoins. That was the last boss, so this run is finished.", last.name, coins))
    end
    self:DungeonComplete(run, "boss")
    return true
  end
  local short = not run.rewarded and tier and TCF.DungeonFinishShort and TCF.DungeonFinishShort(tier.key)
  self:Print(string.format("Boss defeated: +%d TapCoins (%d boss%s this run).%s", coins, run.bosses, run.bosses == 1 and "" or "es",
    short and (" Defeat " .. short .. " to finish the run.") or ""))
  return false
end

---------------------------------------------------------------- (1.9.1) Raider's Hoards from real raid bosses
-- Every raid boss killed in real WoW gives the character a Raider's Hoard (AwardChest("raid")), once per
-- boss each week: ENCOUNTER_END with success, inside a raid instance (a boss killed in a dungeon gives
-- none). Any boss counts, not only a raid's last one, and so does a raid this list doesn't know yet
-- (WoW: Forever's own raids, when they come). The boss is told, in this order, by its encounter ID, by
-- the NPC ID of its boss unit (works in every language), by its English name (all three find the same
-- boss in TCF.RAID_HOARD_BOSSES), then a boss not listed by its own encounter ID, its name, any NPC ID
-- seen in the fight, and last by the raid itself (everything hidden). The week is the realm's
-- weekly reset (lastWeeklyReset, as for the raids' rare skins), on the realm's clock.
-- Saved per character (TCF.charData.raidHoards): { [boss key] = when the Hoard was paid }, so a second
-- ENCOUNTER_END, a /reload after the kill or the same boss again that week pays nothing. A wipe
-- (success 0) is no kill. The group finder's completion (LFG_COMPLETION_REWARD) is no boss kill either.
-- Classic raid bosses by encounter ID (the game's DungeonEncounter table, as Deadly Boss Mods' Classic
-- modules list them): { id, English name, raid (Adventure tier key) }. Onyxia is the one WoW: Forever has now.
TCF.RAID_HOARD_BOSSES = {
  { 1084, "Onyxia", "ony", { 10184 } },
  { 663, "Lucifron", "mc", { 12118 } }, { 664, "Magmadar", "mc", { 11982 } }, { 665, "Gehennas", "mc", { 12259 } },
  { 666, "Garr", "mc", { 12057 } }, { 667, "Shazzrah", "mc", { 12264 } }, { 668, "Baron Geddon", "mc", { 12056 } },
  { 669, "Sulfuron Harbinger", "mc", { 12098 } }, { 670, "Golemagg the Incinerator", "mc", { 11988 } },
  { 671, "Majordomo Executus", "mc", { 12018 } }, { 672, "Ragnaros", "mc", { 11502 } },
  { 610, "Razorgore the Untamed", "bwl", { 12435 } }, { 611, "Vaelastrasz the Corrupt", "bwl", { 13020 } },
  { 612, "Broodlord Lashlayer", "bwl", { 12017 } }, { 613, "Firemaw", "bwl", { 11983 } }, { 614, "Ebonroc", "bwl", { 14601 } },
  { 615, "Flamegor", "bwl", { 11981 } }, { 616, "Chromaggus", "bwl", { 14020 } }, { 617, "Nefarian", "bwl", { 11583, 10162 } },
  { 784, "High Priest Venoxis", "zg", { 14507 } }, { 785, "High Priestess Jeklik", "zg", { 14517 } },
  { 786, "High Priestess Mar'li", "zg", { 14510 } }, { 787, "Bloodlord Mandokir", "zg", { 11382 } },
  { 788, "Edge of Madness", "zg", { 15082, 15083, 15084, 15085 } }, { 789, "High Priest Thekal", "zg", { 14509 } },
  { 790, "Gahz'ranka", "zg", { 15114 } }, { 791, "High Priestess Arlokk", "zg", { 14515 } },
  { 792, "Jin'do the Hexxer", "zg", { 11380 } }, { 793, "Hakkar", "zg", { 14834 } },
  { 718, "Kurinnaxx", "aq20", { 15348 } }, { 719, "General Rajaxx", "aq20", { 15341 } }, { 720, "Moam", "aq20", { 15340 } },
  { 721, "Buru the Gorger", "aq20", { 15370 } }, { 722, "Ayamiss the Hunter", "aq20", { 15369 } },
  { 723, "Ossirian the Unscarred", "aq20", { 15339 } },
  { 709, "The Prophet Skeram", "aq40", { 15263 } }, { 710, "Silithid Royalty", "aq40", { 15511, 15543, 15544 } },
  { 711, "Battleguard Sartura", "aq40", { 15516 } }, { 712, "Fankriss the Unyielding", "aq40", { 15510 } },
  { 713, "Viscidus", "aq40", { 15299 } }, { 714, "Princess Huhuran", "aq40", { 15509 } },
  { 715, "Twin Emperors", "aq40", { 15275, 15276 } }, { 716, "Ouro", "aq40", { 15517 } }, { 717, "C'Thun", "aq40", { 15589, 15727 } },
  { 1107, "Anub'Rekhan", "naxx", { 15956 } }, { 1110, "Grand Widow Faerlina", "naxx", { 15953 } }, { 1116, "Maexxna", "naxx", { 15952 } },
  { 1117, "Noth the Plaguebringer", "naxx", { 15954 } }, { 1112, "Heigan the Unclean", "naxx", { 15936 } },
  { 1115, "Loatheb", "naxx", { 16011 } }, { 1113, "Instructor Razuvious", "naxx", { 16061 } },
  { 1109, "Gothik the Harvester", "naxx", { 16060 } }, { 1121, "The Four Horsemen", "naxx", { 16062, 16063, 16064, 16065 } },
  { 1118, "Patchwerk", "naxx", { 16028 } }, { 1111, "Grobbulus", "naxx", { 15931 } }, { 1108, "Gluth", "naxx", { 15932 } },
  { 1120, "Thaddius", "naxx", { 15928, 15929, 15930 } }, { 1119, "Sapphiron", "naxx", { 15989 } }, { 1114, "Kel'Thuzad", "naxx", { 15990 } },
}
local HOARD_BY_ID, HOARD_BY_NAME = {}, {}
local function normName(s) return (tostring(s):lower():gsub("[^%w]", "")) end
-- a boss name as a lockout key: like normName for English, but a name in another alphabet keeps its own
-- letters (UTF-8 bytes) so two such bosses never share one key; nil when nothing is left
local function nameKey(s)
  local k = tostring(s):lower():gsub("[%s%p%c]", "")
  if k ~= "" then return "n:" .. k end
end
for _, b in ipairs(TCF.RAID_HOARD_BOSSES) do
  HOARD_BY_ID[b[1]] = b
  HOARD_BY_NAME[normName(b[2])] = b
end
TCF.RAID_HOARD_BY_ID = HOARD_BY_ID
-- raid bosses by the NPC IDs of their boss units (the list above, plus RealDungeons.lua's
-- TCF.DUNGEON_FINAL_BOSSES for the raids' last bosses: Onyxia is 10184), built on first use
local hoardByNpc
local function bossByNpc(npc)
  if not hoardByNpc then
    hoardByNpc = {}
    for _, b in ipairs(TCF.RAID_HOARD_BOSSES) do
      for _, n in ipairs(b[4] or {}) do hoardByNpc[n] = b end
    end
    for _, list in pairs(TCF.DUNGEON_FINAL_BOSSES or {}) do
      for _, fb in ipairs(list) do
        local b
        for _, id in ipairs(fb.enc or {}) do b = b or HOARD_BY_ID[id] end
        if b then for _, n in ipairs(fb.npc or {}) do hoardByNpc[n] = hoardByNpc[n] or b end end
      end
    end
  end
  return hoardByNpc[npc]
end

local HOARD_REPEAT_QUIET = 120   -- the same boss again this soon is the same kill (a second ENCOUNTER_END): nothing said
local function hoardNow() return (TCF.ProfNow and TCF.ProfNow()) or time() end

-- this character's Hoards paid this week, { [boss key] = when } (entries from before last week are dropped,
-- and so is one dated more than a day ahead, left by a clock that was wrong: it would block that boss for weeks)
local function hoardLog()
  local holder = TCF.charData or TCF.db
  if not holder then return {} end
  if type(holder.raidHoards) ~= "table" then holder.raidHoards = {} end
  local log, now = holder.raidHoards, hoardNow()
  for k, t in pairs(log) do
    if type(k) ~= "string" or type(t) ~= "number" or now - t > WEEK + 86400 or t - now > 86400 then log[k] = nil end
  end
  return log
end
TCF.RaidHoardLog = hoardLog

local function plainNum(v) if type(v) == "number" and not TCF.IsSecret(v) then return v end end
local function plainStr(v) if type(v) == "string" and not TCF.IsSecret(v) and v ~= "" then return v end end

-- The boss behind a won raid encounter: its lockout key, the name the notice shows, and every key it is saved
-- under (a boss not listed is saved under its encounter ID and its name too, so a kill seen with only one
-- of them is the same boss). npcs: { [npcID] = true } seen in the fight; here: the raid ({ id, name, type }).
function TCF.RaidHoardBoss(encounterID, encounterName, npcs, here)
  local id, name = plainNum(encounterID), plainStr(encounterName)
  local b = id and HOARD_BY_ID[id]
  if b then return "e" .. b[1], b[2] end
  local seen = {}
  for npc in pairs(npcs or {}) do if plainNum(npc) then seen[#seen + 1] = npc end end
  table.sort(seen)
  -- (a boss whose own encounter is still going on was pulled together with this one: not it)
  local active = TCF.EncountersActive and TCF.EncountersActive() or {}
  for _, npc in ipairs(seen) do
    b = bossByNpc(npc)
    if b and not (active[b[1]] and b[1] ~= id) then return "e" .. b[1], b[2] end
  end
  b = name and HOARD_BY_NAME[normName(name)]
  if b then return "e" .. b[1], b[2] end
  -- a boss this list doesn't know: its own encounter ID, else its name (a name with no letters left: as hidden)
  local nk = name and nameKey(name)
  if id then
    local key = "e" .. id
    return key, name or "a raid boss", nk and { key, nk } or { key }
  end
  if nk then return nk, name end
  if seen[1] then return "npc:" .. seen[1], name or "a raid boss" end
  return "raid:" .. tostring(here and plainNum(here.id) or -1), name or "a raid boss"
end

-- Has this character had this week's Hoard from that boss? (key from TCF.RaidHoardBoss)
function TCF:RaidHoardPaidThisWeek(key)
  local t = hoardLog()[key]
  return t ~= nil and t >= lastWeeklyReset(hoardNow())
end

-- A real raid boss died (Dungeons.lua's ENCOUNTER_END). Pays its Raider's Hoard when this character
-- hasn't had one from that boss since the weekly reset. here: the instance (TCF.CurrentInstance);
-- npcs: the NPC IDs of the boss units seen in the fight. Returns true when a Hoard was paid.
function TCF:RaidHoardKill(encounterID, encounterName, success, here, npcs)
  if not self.db or not safeEq(success, 1) then return false end
  if type(here) ~= "table" or not safeEq(here.type, "raid") then return false end
  local key, name, keys = TCF.RaidHoardBoss(encounterID, encounterName, npcs, here)
  keys = keys or { key }
  local log, now = hoardLog(), hoardNow()
  local paidAt
  for _, k in ipairs(keys) do if log[k] and (not paidAt or log[k] > paidAt) then paidAt = log[k] end end
  -- the same kill seen twice (a second ENCOUNTER_END, a /reload replay) says nothing, even across the reset
  if paidAt and now - paidAt >= 0 and now - paidAt <= HOARD_REPEAT_QUIET then return false end
  if paidAt and paidAt >= lastWeeklyReset(now) then
    -- a real second kill this week says why there's no Hoard (1.9.1: in /tcf log, and in chat with "Notices in
    -- chat" on, as it was only with chat messages on before; notes/1.9.1/qol.md)
    self:Notice(string.format("You already got a Raider's Hoard from %s this week on this character. The next one comes after the weekly reset.", name), "quiet")
    return false
  end
  -- everything hidden (no ID, name or NPC): a Hoard was just paid, so this is the same kill seen again;
  -- otherwise it's another boss there, saved under its own numbered key so each one pays
  if key:find("^raid:") then
    for _, t in pairs(log) do if now - t >= 0 and now - t <= HOARD_REPEAT_QUIET then return false end end
    local n = 1
    while log[key .. "#" .. n] and log[key .. "#" .. n] >= lastWeeklyReset(now) do n = n + 1 end
    key = key .. "#" .. n
    keys = { key }
  end
  for _, k in ipairs(keys) do log[k] = now end
  -- the notice and the Treasure Bag, like every other chest (TCF:AwardChest always shows its notice)
  self:AwardChest("raid", (name:gsub("^%l", string.upper)), true)
  return true
end

-- the Hoards this raid still has for this character this week: { left = { names }, got = { names } }, or nil
-- for a raid whose bosses aren't listed (any boss there still gives one)
function TCF:RaidHoardsHere(here)
  local t = TCF.RealDungeonTier and TCF.RealDungeonTier(here)
  if not t then return nil end
  local out = { left = {}, got = {} }
  for _, b in ipairs(TCF.RAID_HOARD_BOSSES) do
    if b[3] == t.key then
      local list = self:RaidHoardPaidThisWeek("e" .. b[1]) and out.got or out.left
      list[#list + 1] = b[2]
    end
  end
  if #out.left + #out.got == 0 then return nil end
  return out
end

-- test mode (TestTools.lua): this week's raid boss Hoards can be had again; "New week" does the same
if TCF.RegisterTestBoost then
  local function clearHoards(self)
    local holder = TCF.charData or self.db
    if holder then holder.raidHoards = {} end
  end
  TCF.RegisterTestBoost("Real dungeons", "raidhoardreset", "Raider's Hoards: every raid boss gives one again this week", clearHoards)
  TCF.RegisterTestWeekReset("raidhoards", clearHoards)
end

local ev = CreateFrame("Frame")
for _, e in ipairs({ "PLAYER_ENTERING_WORLD", "ZONE_CHANGED_NEW_AREA", "ENCOUNTER_END", "LFG_COMPLETION_REWARD" }) do
  pcall(ev.RegisterEvent, ev, e)
end
ev:SetScript("OnEvent", function(_, event, ...)
  if not TCF.db then return end
  if event == "ENCOUNTER_END" then
    local encounterID, encounterName, _, _, success = ...
    -- rewards for killing specific real bosses (RealBosses.lua)
    if TCF.RealBossEncounter then TCF:RealBossEncounter(encounterID, encounterName, success) end
    local run = TCF.db.dungeonRun
    if type(run) == "table" and not run.leftAt and safeEq(success, 1) then TCF:DungeonBossKilled(run, encounterID, encounterName) end
    -- (1.9.1) a raid boss: this week's Raider's Hoard from it (before the boss units seen are forgotten)
    if safeEq(success, 1) then
      TCF:RaidHoardKill(encounterID, encounterName, success, currentInstance(), TCF.EncounterNpcsSeen and TCF.EncounterNpcsSeen())
    end
    -- this encounter is over, won or lost (the ones still going on: RealBosses.lua)
    if TCF.EncounterEnded then TCF.EncounterEnded(encounterID) end
    -- the next encounter starts with no boss units seen
    if TCF.EncounterNpcsReset then TCF.EncounterNpcsReset() end
  elseif event == "LFG_COMPLETION_REWARD" then
    local run = TCF.db.dungeonRun
    if run and not run.leftAt then TCF:DungeonComplete(run, "lfg") end
  else
    TCF:DungeonCheck()
  end
  if TCF.RefreshDungeonBanner then TCF:RefreshDungeonBanner() end
end)
