-- TapCatForever: the raids past Naxxramas (2.0), the rules. RaidData.lua (tools/make_raid_gear.py) has the
-- data: the ladder (TCF.RAID_LADDER, Tier 4 to Tier 6.5), its zones (TCF.TIERS rows after Naxxramas, with
-- .step, .raidKey, .wing), each boss's real loot, tier tokens and tier sets. notes/2.0/raids.md has the design.
--
--  * The gate: a tier's first zone opens when the tier before is cleared (Naxxramas for Tier 4), the same
--    path rule as every Adventure zone. The item level of a tier is shown as a guide only.
--  * Enemies: each tier's zones fight at its difficulty (Tier 4 80, +2 and +3 in turn); TCF.AdvMobBase grows
--    raid enemies by 1.085 health and 1.065 damage a level past 60, so a tier is about x1.23 and x1.17. From Tier 5
--    on they also hit harder (RAID.STEP_DMG, Adventure.lua TCF:AdvPack), so each tier needs the tier before's gear:
--    with Naxxramas gear Tier 5 doesn't clear for most classes (tools/raid_walls.py --behind 1).
--  * First kills (every raid, Classic's too, from 2.0 on): only a raid's last boss gives a piece of gear, and
--    clearing the raid gives a Raider's Hoard. Every other boss: a 20% chance of a Raider's Hoard, else 5
--    Prize Tickets. (AdventureRewards.lua TCF.ADV_FIRST.raid.)
--  * Weekly loot (every raid): each boss's first kill each realm week (TCF.QuestWeekKey) rolls 25%, plus 15%
--    for each miss in a row, for a piece of its real loot. Smart loot: only pieces the cat's class wears (its
--    own armour type) and doesn't have yet; a tier token gives the class's own tier set piece (half of a token
--    boss's loot); a piece made for another class doesn't end the misses in a row.
--  * Raider's Hoard clock past Naxxramas: 8 hours of raid fighting, then a growing chance over 2 more (Classic
--    raids keep 3 + 1). A Hoard holds an epic of the tier it came from (TCF:AwardRaidHoard); every other Hoard
--    one of the Classic raids the cat has reached.
--  * Repeat kills in the new tiers: a piece 1 kill in 5,000 (shared by the boss's pieces).
--  * Heroic Caches and Strongboxes at 60 give epics from the tier before the cat's current one.
--  * New raid gear sells as if it were item level 92 at most (Gear.lua), so TapCoins stay in budget.
local ADDON, TCF = ...
local floor, min, max, random = math.floor, math.min, math.max, math.random

TCF.RAID = {
  WEEKLY_BASE = 0.25, WEEKLY_STEP = 0.15,       -- the weekly roll: 25%, +15% for each miss in a row
  HOARD_MIN = 8 * 3600, HOARD_RAMP = 2 * 3600,  -- the Raider's Hoard clock in the new tiers
  REPEAT = 1 / 5000,                            -- a repeat kill's chance of a piece in the new tiers (all of them)
  FIRST_HOARD = 0.20,                           -- a raid boss's first kill (not the last boss): Hoard chance
  ARMOR_THROUGH = 0.30,                         -- raid enemies hit through this much of a cat's armour (class pass)
  -- (2.0) enemy damage by ladder step on top of the levels (Tier 4, 5, 6, 6.5): the cat's gear grows faster than
  -- the levels' x1.17 a tier. Set so a cat with half the tier before's gear still clears (tools/raid_walls.py
  -- --frac 0.5, seeds 1 to 12) while Tier 5 doesn't clear with Naxxramas gear for most classes; more than this at
  -- Tier 6 and Sunwell stops the unlucky cats first (notes/2.0/raids.md section 6)
  STEP_DMG = { 1, 1.10, 1.25, 1.25 },
  CLEAR_COINS = 1000, CLEAR_COINS_REPEAT = 250, -- a new raid zone's first clear (another class: 250)
}
local RAID = TCF.RAID
local ARMOR_RANK = { cloth = 1, leather = 2, mail = 3, plate = 4 }

---------------------------------------------------------------- the ladder
-- a tier's ladder step: 0 for Classic zones (and nil tiers), 1 for Tier 4, ...
function TCF.TierStep(t)
  if type(t) == "number" then t = TCF.TIERS and TCF.TIERS[t] end
  return type(t) == "table" and tonumber(t.step) or 0
end

-- the zones (tier numbers) of a ladder step, in order
local stepZones
function TCF.RaidStepZones(step)
  if not stepZones then
    stepZones = {}
    for ti, t in ipairs(TCF.TIERS or {}) do
      if t.step then stepZones[t.step] = stepZones[t.step] or {}; table.insert(stepZones[t.step], ti) end
    end
  end
  return stepZones[step] or {}
end

-- a zone is its raid's last one (a raid cut into wings: the last wing)
function TCF.IsRaidLastZone(t)
  if type(t) == "number" then t = TCF.TIERS and TCF.TIERS[t] end
  return type(t) == "table" and t.raid and (not t.wings or (t.wing or 1) >= t.wings) or false
end

-- the ladder step a class's cat has opened: 0 before Tier 4 (Naxxramas not cleared yet), else the highest
-- step whose first zone it may enter (the zone before it on the path is cleared)
function TCF:RaidStepOpen(class)
  local cd = self.db and self.db.classData and self.db.classData[class or self.db.class]
  local best = cd and cd.adv and tonumber(cd.adv.best) or 0
  for step = #(TCF.RAID_LADDER or {}), 1, -1 do
    local first = TCF.RaidStepZones(step)[1]
    local prev = first and TCF.AdvPrevTier(first)
    if prev and best >= TCF.AdvStageCode(prev, #TCF.TIERS[prev].bosses * 2) then return step end
  end
  return 0
end

-- the ladder row of a step
function TCF.RaidLadderRow(step) return TCF.RAID_LADDER and TCF.RAID_LADDER[step] end

---------------------------------------------------------------- smart loot
-- A piece a raid can give this class: usable, Rare or Epic, not crafted or retired, armour of the class's own
-- type (a cloak counts as no armour type), and not one the cat already has.
function TCF:RaidLootEligible(it, class)
  class = class or self.db.class
  if type(it) ~= "table" or it.retired or it.crafted or it.placeholder or (it.q or 0) > 4 or (it.q or 0) < 3 then return false end
  if not self:GearUsable(it, class) then return false end
  local rule = TCF.CLASS_RULES[class]
  if ARMOR_RANK[it.sub] and it.slot ~= "BACK" and ARMOR_RANK[it.sub] ~= rule.armor then return false end
  if self:GearOwned(it.id, class) then return false end
  return true
end

-- the tier set piece a token gives this class: of its class's sets (RaidData.lua keeps each class's fighting
-- set, and both of a hybrid's), the one that gives the cat the most Power in that slot, the way it fights now.
-- nil when the token isn't for this class or the cat already has that piece (a hybrid that has its caster piece
-- isn't handed the melee one it wouldn't wear: the roll goes to the boss's other loot instead).
function TCF:RaidTokenPiece(tokenId, class)
  class = class or self.db.class
  local tok = TCF.RAID_TOKENS and TCF.RAID_TOKENS[tokenId]
  if not tok then return nil end
  local slot, group, step = tok[2], tok[3], tok[5]
  local groups = TCF.RAID_TOKEN_GROUPS and TCF.RAID_TOKEN_GROUPS[group]
  if not groups or not ("," .. groups .. ","):find("," .. class .. ",", 1, true) then return nil end
  local bySlot = TCF.RAID_TOKEN_PIECES and TCF.RAID_TOKEN_PIECES[step] and TCF.RAID_TOKEN_PIECES[step][slot]
  local ids = bySlot and bySlot[group] and bySlot[group][class]
  local best, bestP
  for _, id in ipairs(ids or {}) do
    local it = TCF.GEAR[id]
    if it and self:GearUsable(it, class) then
      local p = self:CombatStats(class, it, self:GearTargetSlots(it, class)[1]).power
      if not bestP or p > bestP then best, bestP = it, p end
    end
  end
  if best and self:GearOwned(best.id, class) then return nil end
  return best
end

-- the pieces a raid boss can give this class now: { { item, weight }, ... } (smart loot, tokens resolved to
-- the class's set piece). Weight: 4 for gear made for the class (TCF:GearSuits), else 1; a boss's tier tokens
-- together weigh as much as all its other pieces (at least 4 each), so its set piece is half of its loot for
-- the class (in the Burning Crusade a token boss dropped two or three tokens a kill).
function TCF:RaidBossLoot(tier, boss, class)
  class = class or self.db.class
  local out, seen = {}, {}
  for _, it in ipairs(TCF.BOSS_LOOT[tier] and TCF.BOSS_LOOT[tier][boss] or {}) do
    if not seen[it.id] and self:RaidLootEligible(it, class) then
      seen[it.id] = true
      out[#out + 1] = { it, self:GearSuits(it, class) and 4 or 1 }
    end
  end
  local others, toks = 0, {}
  for _, e in ipairs(out) do others = others + e[2] end
  for _, tid in ipairs(TCF.RAID_BOSS_TOKENS and TCF.RAID_BOSS_TOKENS[tier] and TCF.RAID_BOSS_TOKENS[tier][boss] or {}) do
    local it = self:RaidTokenPiece(tid, class)
    if it and not seen[it.id] then seen[it.id] = true; toks[#toks + 1] = { it, 4, tid } end
  end
  for _, e in ipairs(toks) do e[2] = max(4, others / #toks); out[#out + 1] = e end
  return out
end

local function weighted(list)
  local total = 0
  for _, e in ipairs(list) do total = total + e[2] end
  if total <= 0 then return nil end
  local r = random() * total
  for _, e in ipairs(list) do
    r = r - e[2]
    if r <= 0 then return e[1], e[3] end
  end
  return list[#list][1], list[#list][3]
end

-- a piece for a first kill or the weekly roll: from the boss's smart loot (nil when nothing is left for the
-- class). Returns the item and, when it came from a token, the token id.
function TCF:RaidRollPiece(tier, boss, class)
  return weighted(self:RaidBossLoot(tier, boss, class))
end

---------------------------------------------------------------- weekly loot
-- this class's weekly loot state: { week = realm week key, rolled = { [stage code] = true }, misses = n,
-- got = { [stage code] = item id } } (new in 2.0, empty on old saves; the misses in a row carry over the reset;
-- got: the piece a roll gave this week, for the Raids view, UI_Raids.lua)
function TCF:RaidWeek(class)
  local cd = self:CD(class)
  if type(cd.raidWeek) ~= "table" then cd.raidWeek = {} end
  local rw = cd.raidWeek
  local wk = TCF.QuestWeekKey and TCF.QuestWeekKey() or 0
  if rw.week ~= wk or type(rw.rolled) ~= "table" then rw.week, rw.rolled, rw.got = wk, {}, {} end
  if type(rw.got) ~= "table" then rw.got = {} end
  rw.misses = max(0, floor(tonumber(rw.misses) or 0))
  return rw
end

-- the chance of the next weekly roll for this class
function TCF:RaidWeeklyChance(class)
  local rw = self:RaidWeek(class)
  return min(1, RAID.WEEKLY_BASE + RAID.WEEKLY_STEP * rw.misses)
end

-- has this boss had its weekly roll this week?
function TCF:RaidWeeklyRolled(tier, boss, class)
  return self:RaidWeek(class).rolled[TCF.AdvStageCode(tier, boss * 2)] == true
end

-- Called on every raid boss kill (Adventure.lua TCF:AdvMobKilled). The boss's first kill this week rolls for a
-- piece of its loot; a boss with nothing left for the class doesn't roll (and counts as no miss).
-- Returns the item given, or nil.
function TCF:RaidWeeklyRoll(tier, m)
  local t = TCF.TIERS[tier]
  if not (t and t.raid and m and m.boss) or t.advHidden then return nil end
  local class = self.db.class
  local rw = self:RaidWeek(class)
  local key = TCF.AdvStageCode(tier, m.boss * 2)
  if rw.rolled[key] then return nil end
  local loot = self:RaidBossLoot(tier, m.boss, class)
  if #loot == 0 then return nil end   -- (not marked rolled: the Raids view says it has nothing for the cat)
  rw.rolled[key] = true
  local chance = min(1, RAID.WEEKLY_BASE + RAID.WEEKLY_STEP * rw.misses)
  if random() < chance then
    local it, tid = weighted(loot)
    -- a piece made for another class (still one the cat can wear) doesn't end the run of misses
    if tid or self:GearSuits(it, class) then rw.misses = 0 end
    rw.got[key] = it.id
    local tok = tid and TCF.RAID_TOKENS[tid]
    self:GrantGear(it, m.name .. " (weekly loot" .. (tok and (", " .. tok[1]) or "") .. ")")
    self:AdvLog(string.format("|cff20ff20Weekly loot:|r %s from %s.", TCF.GearLink(it), m.name))
    return it
  end
  rw.misses = rw.misses + 1
  self:AdvLog(string.format("|cffaaaaaaNo weekly loot from %s this week. Next roll: %s.|r", m.name, TCF.AdvPct(min(1, RAID.WEEKLY_BASE + RAID.WEEKLY_STEP * rw.misses))))
  return nil
end

---------------------------------------------------------------- Raider's Hoard and chests
-- the chest clock for a raid zone: { minimum seconds, ramp seconds }
function TCF.RaidHoardClock(t)
  if TCF.TierStep(t) > 0 then return RAID.HOARD_MIN, RAID.HOARD_RAMP end
  return TCF.ADV.RAID_CHEST_MIN, TCF.ADV.RAID_CHEST_RAMP
end

-- A Raider's Hoard remembers the tier it came from. A Hoard from a zone past Naxxramas (its clear, a boss's first
-- kill, the Hoard clock) counts in classData[class].raidHoards = { [ladder step] = n } (new in 2.0, empty on old
-- saves); every other Hoard (Classic raids, achievements, commissions, expeditions, real WoW raids, and every
-- Hoard already in a bag before 2.0) is a Classic one. Opening a Hoard takes one recorded step if there is one
-- (TCF:RaidHoardTake), so a Hoard from Molten Core never holds Tier 5 gear and Magtheridon's Hoard holds Tier 4's.
function TCF:AwardRaidHoard(tier, source, force)
  local step = TCF.TierStep(tier)
  if step > 0 then
    local cd = self.db.classData[self:ChestOwner()]
    if cd then
      if type(cd.raidHoards) ~= "table" then cd.raidHoards = {} end
      cd.raidHoards[step] = (tonumber(cd.raidHoards[step]) or 0) + 1
    end
  end
  self:AwardChest("raid", source, force)
end

-- the recorded Hoards of a class, never more than the Hoards in its bag (plus extra, the one being opened)
local function hoardSteps(self, class, extra)
  local cd = self.db.classData[class or self.db.class]
  local rh = cd and cd.raidHoards
  if type(rh) ~= "table" then return nil end
  local total, left = 0, (self:ChestsOf("raid", class) or 0) + (extra or 0)
  for step, n in pairs(rh) do
    n = max(0, floor(tonumber(n) or 0)); rh[step] = n > 0 and n or nil; total = total + n
  end
  for step = 1, #(TCF.RAID_LADDER or {}) do   -- (a Hoard gone some other way: forget the lowest first)
    while total > left and (rh[step] or 0) > 0 do rh[step] = rh[step] - 1; total = total - 1; if rh[step] == 0 then rh[step] = nil end end
  end
  return rh
end

-- the ladder step of the next Hoard this class opens (0: a Classic one); take = use it up (TCF:OpenChest)
function TCF:RaidHoardTake(class, take)
  local rh = hoardSteps(self, class, take and 1 or 0)
  if not rh then return 0 end
  for step = #(TCF.RAID_LADDER or {}), 1, -1 do
    if (rh[step] or 0) > 0 then
      if take then rh[step] = rh[step] - 1; if rh[step] == 0 then rh[step] = nil end end
      return step
    end
  end
  return 0
end

-- the raids (tier numbers) a Raider's Hoard rolls from for a class: a Hoard from a tier past Naxxramas gives that
-- tier's gear; any other Hoard the Classic raids the cat has reached (Core.lua TCF:RaidTiers). While a Hoard is
-- being opened (TCF.openHoardStep) its own step; just after (the chest reel) the last one opened's.
function TCF:RaidHoardTiers(class)
  local step = self.openHoardStep or self.lastHoardStep or self:RaidHoardTake(class)
  if step >= 1 then return TCF.RaidStepZones(step) end
  return nil
end

-- the raids a Heroic Cache or Strongbox epic (and a Legendary roll's raid epic) may come from at 60: the tier
-- before the cat's current one; Classic raids while the cat is in Tier 4 or before it. A set: { [tier] = true }
-- for the new tiers allowed (Classic raids are always allowed when allowClassic is true).
function TCF:ChestRaidTierRule(class)
  local step = self:RaidStepOpen(class)
  if step <= 1 then return {}, true end
  local ok = {}
  for _, ti in ipairs(TCF.RaidStepZones(step - 1)) do ok[ti] = true end
  return ok, false
end
-- may a chest at 60 give loot from this tier?
function TCF:ChestTierAllowed(ti, class)
  local t = TCF.TIERS[ti]
  if not t then return false end
  local ok, classic = self:ChestRaidTierRule(class)
  if t.step then return ok[ti] == true end
  if t.raid then return classic end
  return true
end

---------------------------------------------------------------- zone clear coins
-- a new raid zone's first clear: 1,000 TapCoins for the account's first, 250 for another class (flat, not the
-- growing zone bonus); db.raidsCleared (new in 2.0) records the zones the account has cleared
function TCF:RaidClearCoins(tier)
  local t = TCF.TIERS[tier]
  local done = t and type(self.db.raidsCleared) == "table" and self.db.raidsCleared[t.key]
  return done and RAID.CLEAR_COINS_REPEAT or RAID.CLEAR_COINS
end
function TCF:RaidMarkCleared(tier)
  local t = TCF.TIERS[tier]
  if not t then return end
  if type(self.db.raidsCleared) ~= "table" then self.db.raidsCleared = {} end
  self.db.raidsCleared[t.key] = true
end

---------------------------------------------------------------- repeat kills
-- the farm table of a boss in the new tiers: a kill drops one piece of its smart loot 1 time in 5,000 (tokens as
-- the class's set piece; each piece's share by its loot weight, made for the class 4 to 1), sorted by name. Classic
-- bosses keep AdventureRewards.lua's table.
do
  local base = TCF.AdvFarmTable
  function TCF:AdvFarmTable(tier, boss, class)
    if TCF.TierStep(tier) == 0 then return base(self, tier, boss, class) end
    class = class or self.db.class
    local out, total, weight = {}, 0, 0
    local loot = self:RaidBossLoot(tier, boss, class)
    for _, e in ipairs(loot) do weight = weight + e[2] end
    for _, e in ipairs(loot) do
      local c = RAID.REPEAT * e[2] / weight
      out[#out + 1] = { e[1], c }
      total = total + c
    end
    table.sort(out, function(a, b) return a[1].name < b[1].name end)
    return out, total
  end
end

---------------------------------------------------------------- old saves
-- (2.0) nothing to move: the new tiers come after Naxxramas, so stage codes keep their meaning; cd.raidWeek and
-- db.raidsCleared start empty (TCF:RaidWeek, TCF:RaidClearCoins make them on first use)

---------------------------------------------------------------- "how to get it" for tier set pieces
-- the source lines of a tier set piece (AdventureSources.lua adds them to TCF:HowToGet): the bosses whose
-- token becomes it
function TCF:RaidSetPieceLines(it)
  local out = {}
  if type(it) ~= "table" or not it.setPiece then return out end
  for tid, tok in pairs(TCF.RAID_TOKENS or {}) do
    local bySlot = TCF.RAID_TOKEN_PIECES[tok[5]] and TCF.RAID_TOKEN_PIECES[tok[5]][tok[2]]
    local found = false
    for _, ids in pairs(bySlot and bySlot[tok[3]] or {}) do for _, id in ipairs(ids) do if id == it.id then found = true end end end
    if found then
      for ti, bosses in pairs(TCF.RAID_BOSS_TOKENS or {}) do
        for bi, toks in pairs(bosses) do
          for _, x in ipairs(toks) do
            if x == tid then
              local t = TCF.TIERS[ti]
              out[#out + 1] = string.format("Adventure: %s in %s drops %s, which becomes this piece for your cat's class",
                t.bosses[bi][1], t.name, tok[1])
            end
          end
        end
      end
    end
  end
  table.sort(out)
  return out
end

-- the Compendium's lists of a zone's tier set pieces: one for each boss that drops tokens, every piece its tokens
-- can become (every class's), { { label, list }, ... }
function TCF:RaidTokenSections(zone)
  local out = {}
  local t = TCF.TIERS[zone]
  local bosses = TCF.RAID_BOSS_TOKENS and TCF.RAID_BOSS_TOKENS[zone]
  if not (t and bosses) then return out end
  for bi = 1, #t.bosses do
    local list, seen = {}, {}
    for _, tid in ipairs(bosses[bi] or {}) do
      local tok = TCF.RAID_TOKENS[tid]
      local bySlot = TCF.RAID_TOKEN_PIECES[tok[5]] and TCF.RAID_TOKEN_PIECES[tok[5]][tok[2]]
      for _, ids in pairs(bySlot and bySlot[tok[3]] or {}) do
        for _, id in ipairs(ids) do
          if TCF.GEAR[id] and not seen[id] then seen[id] = true; list[#list + 1] = TCF.GEAR[id] end
        end
      end
    end
    if #list > 0 then
      table.sort(list, function(a, b) return a.name < b.name end)
      out[#out + 1] = { label = t.bosses[bi][1] .. " tokens", list = list }
    end
  end
  return out
end

-- (2.0) the raid wands' damage schools (RaidData.lua TCF.RAID_WAND_SCHOOL), for the wand bolt's colour
-- (SpellKitData.lua makes TCF.WAND_SCHOOL after RaidData.lua loads)
TCF.WAND_SCHOOL = TCF.WAND_SCHOOL or {}
for id, school in pairs(TCF.RAID_WAND_SCHOOL or {}) do TCF.WAND_SCHOOL[id] = TCF.WAND_SCHOOL[id] or school end

---------------------------------------------------------------- test tools
local R = TCF.RegisterTestBoost
if R then
  -- the cat has cleared every zone before a step's first zone (step 1: Naxxramas), and stands at its start
  local function openStep(self, step)
    local first = TCF.RaidStepZones(step)[1]
    local prev = first and TCF.AdvPrevTier(first)
    if not prev then return false end
    local adv = self:CD().adv
    local code = TCF.AdvStageCode(prev, #TCF.TIERS[prev].bosses * 2)
    if (adv.best or 0) < code then adv.best = code end
    adv.tier, adv.stage = first, 1
    if self.CD and self:CD().level < 60 then self:CD().level = 60 end
    self.advRun = nil
    return true
  end
  R("Raids", "raidst4", "Raids: open Tier 4", function(self) return openStep(self, 1) end)
  R("Raids", "raidst5", "Raids: open Tier 5", function(self) return openStep(self, 2) end)
  R("Raids", "raidst6", "Raids: open Tier 6", function(self) return openStep(self, 3) end)
  R("Raids", "raidst65", "Raids: open Tier 6.5", function(self) return openStep(self, 4) end)
  -- the best of the tier before the cat's current one, in the bag, then Equip best (to try a tier's wall)
  R("Raids", "raidsgear", "Raids: gear of the tier before", function(self)
    local class, step = self.db.class, self:RaidStepOpen()
    local tiers = step >= 2 and TCF.RaidStepZones(step - 1) or {}
    if step <= 1 then for ti, t in ipairs(TCF.TIERS) do if t.key == "naxx" then tiers = { ti } end end end
    local bag = self:Bag(class)
    for _, ti in ipairs(tiers) do
      for _, list in pairs(TCF.BOSS_LOOT[ti] or {}) do
        for _, it in ipairs(list) do if self:GearUsable(it, class) and it.q == 4 then bag[it.id] = max(bag[it.id] or 0, 2) end end
      end
    end
    self:EquipBestGear(class)
  end)
  R("Raids", "raidsweek", "Raids: weekly rolls again", function(self) local rw = self:RaidWeek(); rw.rolled, rw.got = {}, {} end)
  R("Raids", "raidsluck", "Raids: next weekly roll 100%", function(self) self:RaidWeek().misses = 5 end)
  R("Raids", "raidshoard", "Raids: Raider's Hoard clock full", function(self)
    self:CD().adv.chestClock = RAID.HOARD_MIN + RAID.HOARD_RAMP
  end)
  -- the weekly reset: every class's weekly rolls start over (their misses in a row stay)
  TCF.RegisterTestWeekReset("raids", function(self)
    for _, cd in pairs(self.db.classData or {}) do
      if type(cd.raidWeek) == "table" then cd.raidWeek.rolled = {}; cd.raidWeek.got = {}; cd.raidWeek.week = nil end
    end
  end)
end
