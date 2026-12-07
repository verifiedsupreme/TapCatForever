-- TapCatForever: rewards for real dungeon and raid runs in WoW.
--
-- A run starts when you enter a dungeon/raid instance. Every boss kill
-- (ENCOUNTER_END with success) pays a few TapCoins. The run counts as finished
-- when its last boss dies (1.7.17 hotfix: RealDungeons.lua TCF.DUNGEON_FINAL_BOSSES; a place with
-- wings that WoW runs as separate instances, like Scarlet Monastery, has one per wing), or when the
-- group finder reports completion (LFG_COMPLETION_REWARD). Until 1.7.17 leaving after 2 boss kills
-- (3 in a raid) and 5 minutes also counted, so a group that wiped early and left still got the set.
-- (1.7.12) Finishing gives looks, not gear (gear is farmed in Adventure): the dungeon's cosmetic set
-- and companion cat, in a reward box (RealDungeons.lua), the first time each cat finishes it. Each
-- dungeon also rolls the rare run skins once a day and each raid once a week (per character), and
-- at most DUNGEON_CHESTS_PER_DAY dungeons a day roll them, so repeat runs can't farm skins.
local ADDON, TCF = ...

local BOSS_COINS = { party = 5, raid = 10 }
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
-- Real runs give looks now (RealDungeons.lua); those chests come from Adventure and expeditions.
-- How often a real dungeon run rolls the Heroic Cache's skins (below level 50 / from level 50).
TCF.DUNGEON_HEROIC_SKIN_LOW, TCF.DUNGEON_HEROIC_SKIN_HIGH = 0.10, 0.25
TCF.DUNGEON_CHEST_TEXT = "Defeat the last boss of a real dungeon in WoW with TapCatForever on for its cosmetic set and companion cat, the first time with each cat. Each dungeon also has a chance at rare skins once a day, up to " .. DUNGEON_CHESTS_PER_DAY .. " dungeons a day across all your characters."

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
  local gave = self.GrantRealDungeonReward and self:GrantRealDungeonReward(run)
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
  local tier = TCF.RealDungeonTier and TCF.RealDungeonTier(run)
  local last = self.DungeonFinalBossKill and self:DungeonFinalBossKill(tier and tier.key, encounterID, encounterName,
    TCF.EncounterNpcsSeen and TCF.EncounterNpcsSeen(), TCF.EncountersActive and TCF.EncountersActive())
  -- a WoW: Forever dungeon with no Adventure zone: the last boss of its own (RealDungeons.lua)
  local other = not last and not tier and TCF.DungeonOtherFinalKill and TCF.DungeonOtherFinalKill(run.id, encounterID)
  if other and not run.rewarded then
    self:Print(string.format("%s defeated: +%d TapCoins. That was the last boss, so this run is finished.", other.name, coins))
    self:DungeonComplete(run, "boss")
    return true
  end
  if last and not run.rewarded then
    -- a place that couldn't be told (a hidden map ID and name) is the one this last boss belongs to
    if not tier then run.tierKey = last.tier end
    self:Print(string.format("%s defeated: +%d TapCoins. That was the last boss, so this run is finished.", last.name, coins))
    self:DungeonComplete(run, "boss")
    return true
  end
  local short = not run.rewarded and tier and TCF.DungeonFinishShort and TCF.DungeonFinishShort(tier.key)
  if not short and not run.rewarded and not tier and type(run.id) == "number" and TCF.DUNGEON_OTHER_FINAL and TCF.DUNGEON_OTHER_FINAL[run.id] then
    short = TCF.DUNGEON_OTHER_FINAL[run.id][2]
  end
  self:Print(string.format("Boss defeated: +%d TapCoins (%d boss%s this run).%s", coins, run.bosses, run.bosses == 1 and "" or "es",
    short and (" Defeat " .. short .. " to finish the run.") or ""))
  return false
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
