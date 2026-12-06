-- TapCatForever: Cross-Pollination (1.8.0), the Herbalism mini-game, and the Grove, its incremental
-- layer. Frame-free rules on the shared kit (ProfGames.lua). The data is GroveData.lua, the flower
-- bed GroveBed.lua, the drawing UI_Grove.lua (the bed) and UI_GroveHub.lua (Grove, Journal, Swarm).
--
-- Who plays: every cat whose Herbalism is open (it opens with the business, like the garden). Any
-- other cat gets one free practice round from the game's screen.
--
-- Rewards (balance rules of the 1.8.0 plan):
--   * Every round played by hand (Fresh or practice): Nectar, the Grove's own currency. It only buys
--     Grove upgrades; nothing in the main game multiplies it, and it never turns into anything else.
--   * Fresh rounds only (4 stored, 1 back every 3 h by the realm clock, never back-dated):
--     - Trade Gold of 60 / 120 / 220 / 320 seconds (C / B / A / S) plus the bed's 0-80, at most 400,
--       of the cat's own pre-Renown income (spots plus a Bramble-tended garden), through ONE EarnGold
--       (Renown applies there, once). 3,600 seconds a day per cat.
--     - 1 to 3 Blessed Seeds (12 a day; the pouch holds one per garden plot, 12 at most): a blessed
--       garden plot's next harvest gets +1 herb and +5 points of Swiftthistle or Wildvine chance (30%
--       at most). Never Black Lotus.
--     - Hybrid rare herbs: Swiftthistle (5 a day), Wildvine (2 a day), Black Lotus (4% on an A or S,
--       sure after 25 tries, 1 a day per cat and 3 a day per account). Nothing changes these chances.
--     - Herbalism skill-up rolls (3), TapCoins on A and S (15 a day per account), craft-guild
--       reputation on A and S (TCF:PGRep, the mini-games' shared 250 a day per cat).
--   * Practice rounds: Nectar at x1 and up to 3 Herbalism skill-up rolls from a pool of 30 a day per cat.
--   * The Bee Hive: a helper bee in your rounds, Nectar while you're away (2.5% to 3.5% of your hand
--     rate, full for 6 h after a whole hand round, then 15%, up to 8-24 h after your last visit), and a weak auto
--     round with a Fresh charge that would go to waste (grade C, 60 seconds, 50% for a Blessed Seed;
--     at most a day's worth after time away, as the kit counts overflow).
--   * Swarm (prestige): Felwood's Herbalism 250 and 1M Nectar this run, +10 Royal Jelly or more (10 x sqrt(Nectar ever / 1M)).
--     +2% Nectar a Royal Jelly, Grove Mastery ranks 1-20 with perks, never a cap refilled.
-- Save data: per cat in the trade table, s.grove (TCF:PGState("grove")); per account TCF.db.groveAcct.
--
-- API (TCF.GV namespace, TCF:Grove* methods on the cat you play)
--   TCF:GroveState() -> st      TCF:GroveOpen() -> bool (Herbalism is open)
--   TCF:GroveLevel(key) -> n    TCF:GroveCost(key) -> Nectar or nil    TCF:GroveBuy(key) -> ok, why
--   TCF:GroveMastery() -> rank  TCF:GroveBedOpen(i) -> ok, why          TCF:GroveBestBed() -> i
--   TCF:GroveSpecies(i) -> { seed keys } the species the bed will grow (the player's pick, filled in)
--   TCF:GroveSetSpecies(i, slot, key)    TCF:GroveGrowable(i) -> { seed keys this cat can grow }
--   TCF:GroveNewRound(opts) -> round     opts.bed, opts.seed; round.bedObj is a GV.NewBed
--   TCF:GroveBegin(round) -> fresh       TCF:GroveFinish(round) -> res (res.lines: the rewards in words)
--   TCF:GroveIncome() -> pre-Renown income/s   GV.GardenIncomeBase(self)
--   TCF:GroveHiveRate() -> Nectar/s      TCF:GroveCollect() -> n      TCF:GroveTouch()
--   TCF:GroveSwarm() -> gain or false, why    TCF:GroveSwarmGain() -> n
--   TCF:GroveBless(plot) -> ok, why       TCF:GroveBlessed(plot) -> bool
--   TCF:GroveJournal() -> found, total    GV.Growth(self) -> garden speed multiplier (1 to 1.10)
local ADDON, TCF = ...
local floor, min, max, sqrt, random = math.floor, math.min, math.max, math.sqrt, math.random
local GV, PG = TCF.GV, TCF.PG
local KEY = GV.KEY

local function num(v, d) v = tonumber(v); if not v or v ~= v or v == math.huge or v == -math.huge then return d end return v end
local fin = function(v) return TCF.FiniteNumber and TCF.FiniteNumber(v) or max(0, num(v, 0)) end

---------------------------------------------------------------- state
local function defaults()
  return { nectar = 0, run = 0, ever = 0, rj = 0, up = {}, rates = {}, idleT = 0, honey = 0, journal = {}, lore = {},
    pity = 0, pouch = 0, blessed = {}, bed = 1, pick = {}, rounds = 0, pols = 0, sGrades = 0, swarms = 0, tierBest = 1,
    autoRounds = 0, honeyLife = 0, useFresh = true }
end
local NUM_KEYS = { "nectar", "run", "ever", "rj", "idleT", "honey", "pity", "pouch", "rounds", "pols", "sGrades",
                   "swarms", "autoRounds", "honeyLife", "blessUsed", "autoGold" }
local TBL_KEYS = { "up", "rates", "journal", "lore", "blessed", "pick" }
local bedHerbs = {}   -- bed key -> { herb = true } (made once)
local function herbSet(b)
  local ok = bedHerbs[b.key]
  if not ok then ok = {}; for _, h in ipairs(b.herbs) do ok[h] = true end; bedHerbs[b.key] = ok end
  return ok
end
local function repair(st)
  for _, k in ipairs(NUM_KEYS) do st[k] = fin(st[k]) end
  st.rj, st.pity, st.pouch, st.swarms = floor(st.rj), floor(st.pity), min(GV.SEEDS_HOLD, floor(st.pouch)), floor(st.swarms)
  st.ever = max(st.ever, st.run)
  for _, k in ipairs(TBL_KEYS) do if type(st[k]) ~= "table" then st[k] = {} end end
  for k, v in pairs(st.up) do
    local u = GV.UPGRADE_BY_KEY[k]
    if not u or not num(v) then st.up[k] = nil else st.up[k] = max(0, floor(num(v, 0))); if u.max then st.up[k] = min(u.max, st.up[k]) end end
  end
  for i = #st.rates, 1, -1 do local v = num(st.rates[i]); if not v or v < 0 then table.remove(st.rates, i) else st.rates[i] = v end end
  while #st.rates > 10 do table.remove(st.rates, 1) end
  for k, v in pairs(st.journal) do if not GV.HYBRID_BY_KEY[k] or not v then st.journal[k] = nil else st.journal[k] = true end end
  for k, v in pairs(st.lore) do
    local h = GV.HYBRID_BY_KEY[k]
    if not h or h.known or not TCF.SEED_BY_KEY[tostring(v)] then st.lore[k] = nil end
  end
  for k, v in pairs(st.blessed) do
    local i = num(k)
    if not i or i < 1 or i > (TCF.GARDEN_MAX_PLOTS or 12) or i ~= floor(i) or not v then st.blessed[k] = nil else st.blessed[k] = true end
  end
  for k, list in pairs(st.pick) do
    local b = GV.BED_BY_KEY[k]
    if not b or type(list) ~= "table" then st.pick[k] = nil
    else
      local ok = herbSet(b)
      for i = #list, 1, -1 do if not ok[list[i]] then table.remove(list, i) end end
      while #list > 3 do table.remove(list) end
    end
  end
  st.bed = min(#GV.BEDS, max(1, floor(num(st.bed, 1))))
  st.tierBest = min(#GV.BEDS, max(1, floor(num(st.tierBest, 1))))
  if st.lastHand ~= nil and not num(st.lastHand) then st.lastHand = nil end
  st.useFresh = st.useFresh ~= false
  st.hiveSeen = st.hiveSeen and true or nil
  st.freeTry = st.freeTry and true or nil
end
GV.Defaults, GV.Repair = defaults, repair

local function accountDefaults() return { rankPaid = 0 } end
local function accountRepair(a)
  a.rankPaid = min(GV.MASTERY_MAX, max(0, floor(num(a.rankPaid, 0))))
  a.helped = a.helped and true or nil
end

function TCF:GroveState() return self:PGState(KEY) end
function TCF:GroveOpen() return self.ProfUnlocked and self:ProfUnlocked("herbalism") and true or false end
function TCF:GroveLevel(key, st) st = st or self:GroveState(); return st.up[key] or 0 end
local function skill(self) return self.ProfSkill and self:ProfSkill("herbalism") or 1 end
function TCF:GroveMastery(st) st = st or self:GroveState(); return GV.MasteryRank(st.rj) end
-- a read that never makes a save table (the garden asks every cat, every tick)
local function peek(self)
  local s = self.ProfState and self:ProfState()
  local st = s and s.grove
  return type(st) == "table" and st or nil
end
GV.Peek = peek

---------------------------------------------------------------- beds and species
-- why: nil for a plain yes/no (no string is made; the hive asks every tick)
local function bedOpen(self, i, st, sk, rank, why)
  local b = GV.BEDS[i]
  if not b then return false, why and "No such bed." end
  if sk < b.skill then return false, why and string.format("Needs Herbalism %d.", b.skill) end
  if (b.mastery or 0) > rank then return false, why and string.format("Needs Grove Mastery %d.", b.mastery) end
  if st.run >= b.run then return true end
  if b.keep and b.keep > 0 and rank >= b.keep then return true end
  return false, why and string.format("Needs %s Nectar this run.", TCF.FormatBig(b.run))
end
-- a Swarm comes with Felwood: it needs that bed's Herbalism (and 1M Nectar this run, which opens it)
function GV.SwarmSkillWhy(self)
  local b = GV.BEDS[GV.SWARM_BED]
  if b and skill(self) < b.skill then
    return string.format("A Swarm opens with %s, at Herbalism %d.", b.name, b.skill)
  end
end
function TCF:GroveBedOpen(i, st)
  st = st or self:GroveState()
  return bedOpen(self, i, st, skill(self), self:GroveMastery(st), true)
end
function TCF:GroveBestBed(st)
  st = st or self:GroveState()
  local sk, rank = skill(self), self:GroveMastery(st)
  local best = 1
  for i = 1, #GV.BEDS do if bedOpen(self, i, st, sk, rank) then best = i end end
  return best
end
function TCF:GroveGrowable(i)
  local b = GV.BEDS[i] or GV.BEDS[1]
  local sk, out = skill(self), {}
  for _, k in ipairs(b.herbs) do
    local sd = TCF.SEED_BY_KEY[k]
    if sd and sk >= sd[7] then out[#out + 1] = k end
  end
  return out
end
function TCF:GroveSpeciesCount(st) st = st or self:GroveState(); return 2 + ((st.up.meadow or 0) >= 1 and 1 or 0) end
-- the species a bed will grow: the player's pick where it is still growable, the rest filled in order
function TCF:GroveSpecies(i, st)
  st = st or self:GroveState()
  local b = GV.BEDS[i] or GV.BEDS[1]
  local can = self:GroveGrowable(i)
  local okSet = {}
  for _, k in ipairs(can) do okSet[k] = true end
  local want, out, used = st.pick[b.key] or {}, {}, {}
  local n = min(self:GroveSpeciesCount(st), #can)
  for _, k in ipairs(want) do
    if #out < n and okSet[k] and not used[k] then out[#out + 1] = k; used[k] = true end
  end
  for _, k in ipairs(can) do
    if #out >= n then break end
    if not used[k] then out[#out + 1] = k; used[k] = true end
  end
  return out
end
-- picks species `key` for slot `slot` of bed i (a species already in another slot swaps places)
function TCF:GroveSetSpecies(i, slot, key)
  local st = self:GroveState()
  local b = GV.BEDS[i]
  if not b then return false end
  local cur = self:GroveSpecies(i, st)
  if not cur[slot] then return false end
  local ok = false
  for _, k in ipairs(self:GroveGrowable(i)) do if k == key then ok = true end end
  if not ok then return false, "Your Herbalism skill is too low for that herb." end
  for j, k in ipairs(cur) do if k == key and j ~= slot then cur[j] = cur[slot] end end
  cur[slot] = key
  st.pick[b.key] = cur
  if self.MarkDirty then self:MarkDirty() end
  return true
end
function TCF:GroveShuffle(i)
  local st = self:GroveState()
  local b = GV.BEDS[i]
  if not b then return false end
  local can = self:GroveGrowable(i)
  local out = {}
  for _ = 1, min(#can, self:GroveSpeciesCount(st)) do
    local k = table.remove(can, random(1, #can))
    out[#out + 1] = k
  end
  st.pick[b.key] = out
  return true
end

---------------------------------------------------------------- upgrades
function TCF:GroveCost(key, st)
  st = st or self:GroveState()
  return GV.Cost(key, st.up[key] or 0)
end
function TCF:GroveUpgradeShown(key, st)
  st = st or self:GroveState()
  local u = GV.UPGRADE_BY_KEY[key]
  if not u then return false end
  if u.key == "hive" then return st.hiveSeen or (st.up.hive or 0) > 0 end
  if u.needHive then return (st.up.hive or 0) > 0 end
  return true
end
function TCF:GroveBuy(key)
  local st = self:GroveState()
  local u = GV.UPGRADE_BY_KEY[key]
  if not u then return false, "No such upgrade." end
  if not self:GroveOpen() then return false, "Cross-Pollination opens with Herbalism." end
  if not self:GroveUpgradeShown(key, st) then return false, u.needHive and "Build the Bee Hive first." or "Earn 100 Nectar first." end
  if GV.active and (key == "bigger" or key == "sweet" or key == "magnet" or key == "meadow") then return false, "Finish your round first." end
  local cost = self:GroveCost(key, st)
  if not cost then return false, "Already at the top level." end
  if key == "lore" and not GV.LoreNext(st) then return false, "Every secret pairing is already found or shown." end
  if st.nectar < cost then return false, string.format("You need %s Nectar.", TCF.FormatBig(cost)) end
  if key == "hive" and (st.up.hive or 0) < 1 then
    -- Fresh rounds that went past the most before there was a hive are not owed to it
    self:PGCharges(KEY)
    st.pg.ch.over = nil
  end
  st.nectar = st.nectar - cost
  st.up[key] = (st.up[key] or 0) + 1
  local shown
  if key == "lore" then
    shown = GV.LoreNext(st)
    if shown then st.lore[shown.key] = GV.LoreHerb(st, shown) end
  end
  if self.MarkDirty then self:MarkDirty() end
  return true, shown
end

-- the flower of a secret pairing that Hybrid Lore shows: one no other shown pairing already names
-- (Moonpetal Lily and Grave Moss both have Silverleaf, so the second shows Earthroot)
function GV.LoreHerb(st, h)
  local used = {}
  for _, herb in pairs(st.lore or {}) do used[herb] = true end
  for _, herb in ipairs(h.herbs) do if not used[herb] then return herb end end
  return h.herbs[1]
end
-- Hybrid Lore: the next secret pairing to show one flower of (not found, not shown yet; the
-- lowest bed first, pairs before triples)
function GV.LoreNext(st)
  local best
  for _, h in ipairs(GV.HYBRIDS) do
    if not h.known and not st.journal[h.key] and not st.lore[h.key] then
      local k = (h.triple and 10 or 0) + (h.bed or 1)
      if not best or k < best[1] then best = { k, h } end
    end
  end
  return best and best[2] or nil
end

---------------------------------------------------------------- income (Trade Gold is paid in seconds of it)
-- the garden's own income a second, before Renown, only while Bramble tends it (an untended garden
-- doesn't regrow), at the garden's base speed (no food or potion buff)
function GV.GardenIncomeBase(self)
  if not self.GardenState then return 0 end
  local g = self:GardenState()
  local gl = g.gl or 0
  if gl < 1 then return 0 end
  local speed = self:GardenSpeed() / max(1e-9, self.FoodBuff and self:FoodBuff("garden") or 1)
  local n = 1 + floor(skill(self) / 100) + (gl >= 4 and 1 or 0)
  if g.up and g.up.greenhouse then n = n * 2 end
  local seedShare = gl >= 3 and (2 / 3) or 1
  local total = 0
  for i = 1, g.n or 0 do
    local p = g.plots[i]
    local sd = p and p.seed and TCF.SEED_BY_KEY[p.seed]
    if sd then total = total + max(0, sd[6] * n - sd[5] * seedShare) * speed / sd[4] end
  end
  return max(0, total)
end
-- the gathering spots' income at its base (no food or potion buff: a Nightfin Soup or a Swiftness Potion
-- drunk just before a round doesn't raise its Trade Gold, as for the garden above)
function GV.GatherIncomeBase(self)
  local g = self.GatherIncome and self:GatherIncome() or 0
  local buff = self.FoodBuff and self:FoodBuff("mining") or 1
  return num(g, 0) / max(1e-9, num(buff, 1))
end
function TCF:GroveIncome()
  local inc = GV.GatherIncomeBase(self) + GV.GardenIncomeBase(self)
  return max(0, num(inc, 0))
end

---------------------------------------------------------------- the hive (rates and idle Nectar)
-- the median of the last 10 full rounds (cached: the hive asks every tick, the list rarely changes)
local rateCache = setmetatable({}, { __mode = "k" })
function GV.HandRate(st)
  local rates = st.rates or {}
  local m = #rates
  if m == 0 then return 0 end
  local sum = 0
  for i = 1, m do sum = sum + (rates[i] or 0) end
  local c = rateCache[rates]
  if c and c.n == m and c.sum == sum and c.last == rates[m] then return c.v end
  local list = {}
  for i = 1, m do list[i] = rates[i] end
  table.sort(list)
  local v
  if m % 2 == 1 then v = list[(m + 1) / 2] else v = (list[m / 2] + list[m / 2 + 1]) / 2 end
  rateCache[rates] = { n = m, sum = sum, last = rates[m], v = v }
  return v
end
local COMBO = { 1, 1.2, 1.35, 1.5 }
-- the build's expected Nectar a second on its best bed at grade B (the hive never works past it)
function TCF:GroveCurrentRate(st)
  st = st or self:GroveState()
  local L = st.up
  local b = GV.BEDS[self:GroveBestBed(st)]
  local p = 14 * (1 + 0.06 * (L.sweet or 0) + 0.12 * (L.bigger or 0) + 0.08 * (L.magnet or 0) + 0.05 * (L.smoke or 0))
  local wings = 1.10 ^ (L.wings or 0)
  local cross = (2 + (L.meadow or 0)) * 5 * 1.2 ^ (L.comb or 0) * ((L.meadow or 0) >= 2 and 1.5 or 1)
  local gold = 25 * (L.golden or 0) * wings * (b.golden2x and 2 or 1)
  -- (Waggle Dance's chain bonus only lifts pollinations, so its expected lift goes on that term alone)
  local combo = COMBO[min(3, L.waggle or 0) + 1]
  return (p * wings * combo + cross + gold) * b.mult * GV.GRADE_MULT.B * (1 + GV.RJ_BONUS * st.rj) / GV.ROUND_SECS
end
function TCF:GroveHiveEff(st)
  st = st or self:GroveState()
  if (st.up.hive or 0) < 1 then return 0 end
  local cap = 0.025 + 0.0005 * self:GroveMastery(st)
  return min(cap, (0.005 + 0.001 * (st.up.workers or 0)) * 1.04 ^ (st.up.queen or 0))
end
function TCF:GroveHiveRate(st)
  st = st or self:GroveState()
  local eff = self:GroveHiveEff(st)
  if eff <= 0 then return 0 end
  return eff * min(GV.HandRate(st), self:GroveCurrentRate(st))
end
function TCF:GroveCellar(st)
  st = st or self:GroveState()
  return min(TCF.PROF_OFFLINE_CAP or 86400, (8 + 4 * (st.up.cellar or 0)) * 3600)
end
-- the hive fills with dt seconds of work (ProfAdvance / ProfCatchUp give dt, already capped at 24 h
-- and counted on the realm clock). Warm (x1) while the realm time is within 6 h of your last hand
-- round, x0.15 after; it stops once 8-24 h (the Cellar) have passed since your last visit.
function GV.HiveAdvance(self, st, dt)
  dt = max(0, num(dt, 0))
  if dt <= 0 then return 0 end
  local cellar = self:GroveCellar(st)
  local useT = max(0, min(dt, cellar - st.idleT))
  st.idleT = min(cellar, st.idleT + dt)
  if useT <= 0 or (st.up.hive or 0) < 1 then return 0 end
  local rate = self:GroveHiveRate(st)
  if rate <= 0 then return 0 end
  local now = PG.Now()
  local last = st.lastHand and min(st.lastHand, now) or nil
  local t0 = now - dt
  local t1 = t0 + useT
  local warm = 0
  if last then warm = max(0, min(t1, last + GV.WARM_SECS) - max(t0, last)) end
  warm = min(useT, warm)
  local add = rate * (warm + GV.COLD * (useT - warm))
  st.honey = st.honey + add
  return add
end
function TCF:GroveTouch()
  local st = peek(self)
  if st then st.idleT = 0 end
end
function TCF:GroveCollect()
  local st = self:GroveState()
  local n = floor(st.honey)
  if n <= 0 then return 0 end
  st.honey = st.honey - n
  st.nectar, st.run, st.ever = st.nectar + n, st.run + n, st.ever + n
  st.honeyLife = st.honeyLife + n
  self:PGCheckMilestones(KEY)
  return n
end

-- the hive's auto rounds: each Fresh charge that would come past the most (the kit's overflow)
-- is a grade C round of 60 income seconds with a 50% chance of a Blessed Seed. They count toward
-- every daily cap and stop when the gold cap is reached; no Nectar, herbs, coins, reputation or skill.
function GV.AutoRounds(self, st)
  -- (the tick asks four times a second: nothing to count until a charge's time has come)
  local pch = type(st.pg) == "table" and type(st.pg.ch) == "table" and st.pg.ch
  if pch and num(pch.n) and num(pch.t) and num(pch.over, 0) <= 0 and PG.Now() - pch.t < GV.ChargeEveryFor(self, st) then return 0 end
  self:PGCharges(KEY)
  local ch = st.pg.ch
  local over = floor(num(ch.over, 0))
  ch.over = nil
  if over <= 0 or (st.up.hive or 0) < 1 then return 0 end
  local done = 0
  for _ = 1, over do
    GV.payIncome = self:GroveIncome()
    local gold, paid = self:PGPay(KEY, GV.AUTO_SECS)
    GV.payIncome = nil
    if (paid or 0) <= 0 then break end
    done = done + 1
    st.autoRounds = st.autoRounds + 1
    st.autoGold = st.autoGold + (gold or 0)
    if random() < 0.5 and st.pouch < GV.SeedHold(self) and self:PGTake(KEY, "seeds", 1, GV.SEEDS_DAY, "day") >= 1 then
      st.pouch = st.pouch + 1
    end
  end
  return done
end

---------------------------------------------------------------- the garden: Blessed Seeds and the journal's growth
-- the pouch holds one seed per garden plot the cat owns, 12 at most
function GV.SeedHold(self)
  local g = self.GardenState and self:GardenState()
  local n = floor(num(g and g.n, 3))
  return max(1, min(GV.SEEDS_HOLD, n))
end
function TCF:GroveSeedHold() return GV.SeedHold(self) end
function TCF:GroveJournal(st)
  st = st or peek(self)
  local n = 0
  if st then for k in pairs(st.journal or {}) do if GV.HYBRID_BY_KEY[k] then n = n + 1 end end end
  return n, #GV.HYBRIDS
end
-- garden growth from the Hybrid Journal: +2.5% for every 3 entries (+10% at 12), per cat, for good
function GV.Growth(self)
  local st = peek(self)
  if not st then return 1 end
  local n = self:GroveJournal(st)
  return 1 + GV.GROWTH_STEP * floor(min(12, n) / 3)
end
TCF.GARDEN_SPEED_HOOKS = TCF.GARDEN_SPEED_HOOKS or {}
do
  local have = false
  for _, f in ipairs(TCF.GARDEN_SPEED_HOOKS) do if f == GV.Growth then have = true end end
  if not have then table.insert(TCF.GARDEN_SPEED_HOOKS, GV.Growth) end
end

function TCF:GroveBlessed(i)
  local st = peek(self)
  return st and st.blessed and st.blessed[i] and true or false
end
function TCF:GroveBless(i)
  local st = self:GroveState()
  local g = self.GardenState and self:GardenState()
  i = floor(num(i, 0))
  if not g or i < 1 or i > (g.n or 0) then return false, "Bless a plot you own." end
  if st.blessed[i] then return false, "That plot is already blessed." end
  if st.pouch < 1 then return false, "No Blessed Seeds in your pouch. Fresh rounds of Cross-Pollination give them." end
  st.pouch = st.pouch - 1
  st.blessed[i] = true
  if self.MarkDirty then self:MarkDirty() end
  return true
end
-- Herbalism.lua asks this at every harvest of plot i: +1 herb and the rare chance to add (a blessing
-- is used up). Black Lotus is never touched.
function GV.HarvestHook(self, i, sd)
  local st = peek(self)
  if not (st and st.blessed and st.blessed[i]) then return 0, 0 end
  st.blessed[i] = nil
  st.blessUsed = (st.blessUsed or 0) + 1
  local rb = (sd and sd.rare and sd.rare[1] ~= "lotus") and GV.BLESS_RARE or 0
  return 1, rb, GV.BLESS_RARE_CAP
end
TCF.GARDEN_HARVEST_HOOKS = TCF.GARDEN_HARVEST_HOOKS or {}
do
  local have = false
  for _, f in ipairs(TCF.GARDEN_HARVEST_HOOKS) do if f == GV.HarvestHook then have = true end end
  if not have then table.insert(TCF.GARDEN_HARVEST_HOOKS, GV.HarvestHook) end
end

---------------------------------------------------------------- Fresh charges
local function chargeMax(self, st)
  local m = GV.FRESH_MAX + (self.RenownPerk and self:RenownPerk("apiarist") or 0)
  if GV.MasteryRank(st and st.rj or 0) >= 12 then m = m + 1 end
  return m
end
local function chargeEvery(self, st)
  local r = GV.MasteryRank(st and st.rj or 0)
  if r >= 18 then return 9000 elseif r >= 10 then return 9900 end
  return GV.FRESH_EVERY
end
GV.ChargeMax, GV.ChargeEveryFor = chargeMax, chargeEvery

---------------------------------------------------------------- registration
local MILESTONES = {}
GV.BOOSTS = {
  { key = "grove_nectar", label = "+1M Nectar", all = true, fn = function(self)
      local st = self:GroveState()
      st.nectar, st.run, st.ever = st.nectar + 1e6, st.run + 1e6, st.ever + 1e6
      self:PGCheckMilestones(KEY)
    end },
  { key = "grove_unlock", label = "Open every bed", all = true, fn = function(self)
      if self.TestCheat and not self:GroveOpen() then pcall(self.TestCheat, self, "renown") end
      local s = self:ProfState()
      s.skill.herbalism = 300
      local st = self:GroveState()
      st.run = max(st.run, GV.BEDS[#GV.BEDS].run)
      st.ever = max(st.ever, st.run)
      st.rj = max(st.rj, GV.MasteryNeed(GV.BEDS[#GV.BEDS].mastery or 3))
      st.hiveSeen = true
      st.tierBest = #GV.BEDS
    end },
  { key = "grove_maxup", label = "Max every Grove upgrade", all = true, fn = function(self)
      local st = self:GroveState()
      st.hiveSeen = true
      for _, u in ipairs(GV.UPGRADES) do st.up[u.key] = u.max or max(st.up[u.key] or 0, 40) end
    end },
  { key = "grove_journal", label = "Fill the Hybrid Journal", all = true, fn = function(self)
      local st = self:GroveState()
      for _, h in ipairs(GV.HYBRIDS) do st.journal[h.key] = true end
      self:PGCheckMilestones(KEY)
    end },
  { key = "grove_seeds", label = "Fill the Blessed Seed pouch", all = true, fn = function(self)
      local st = self:GroveState(); st.pouch = max(st.pouch, GV.SeedHold(self))
    end },
  { key = "grove_rj", label = "+100 Royal Jelly", all = true, fn = function(self)
      local st = self:GroveState()
      st.rj = st.rj + 100
      st.ever = max(st.ever, (st.rj / 10) ^ 2 * 1e6)
      GV.MasteryRewards(self, st)
      self:PGCheckMilestones(KEY)
    end },
  { key = "grove_honey", label = "Fill the hive (a full Cellar)", all = true, fn = function(self)
      local st = self:GroveState()
      if (st.up.hive or 0) < 1 then st.up.hive = 1; st.hiveSeen = true end
      if #st.rates == 0 then st.rates[1] = self:GroveCurrentRate(st) end
      st.honey = st.honey + self:GroveHiveRate(st) * self:GroveCellar(st)
    end },
  { key = "grove_pity", label = "Black Lotus pity at 24", fn = function(self)
      local st = self:GroveState(); st.pity = GV.LOTUS_PITY - 1
    end },
  { key = "grove_free", label = "Give back the free practice round", all = true, fn = function(self)
      local st = self:GroveState(); st.freeTry = nil
    end },
  { key = "grove_swarm", label = "Ready to Swarm", fn = function(self)
      local s = self:ProfState()
      local need = GV.BEDS[GV.SWARM_BED].skill
      if type(s.skill) == "table" and (tonumber(s.skill.herbalism) or 0) < need then s.skill.herbalism = need end
      local st = self:GroveState()
      st.run = max(st.run, GV.SWARM_RUN)
      local need = ((st.rj + GV.SWARM_MIN) / 10) ^ 2 * 1e6
      st.ever = max(st.ever, need + 1, st.run)
    end },
}

GV.def = PG.Register({
  key = KEY, name = "Cross-Pollination", field = "grove", account = "groveAcct",
  prof = "herbalism",
  family = function(self) return GV.payIncome or self:GroveIncome() end,
  defaults = defaults, repair = repair, accountDefaults = accountDefaults, accountRepair = accountRepair,
  charges = { max = chargeMax, every = chargeEvery, overflow = true },
  grades = GV.GRADES,
  pay = { full = GV.GOLD_DAY, hard = GV.GOLD_DAY, taper = 0, floor = 1e4 },
  coins = { day = GV.COINS_DAY },
  prestige = {
    div = GV.SWARM_DIV, exp = 0.5, min = GV.SWARM_MIN,
    life = function(st) return st.ever or 0 end, held = function(st) return st.rj or 0 end,
    can = function(self, st)
      if GV.active then return false, "Finish your round first." end
      local why = GV.SwarmSkillWhy(self)
      if why then return false, why end
      if (st.run or 0) < GV.SWARM_RUN then return false, string.format("A Swarm needs %s Nectar this run.", TCF.FormatBig(GV.SWARM_RUN)) end
      return true
    end,
    apply = function(self, st, gain) GV.ApplySwarm(self, st, gain) end,
  },
  milestones = MILESTONES,
  boosts = GV.BOOSTS,
  -- two cats of one class merged (an old save): the higher of everything, the journal and hints of both
  merge = function(a, b)
    for _, k in ipairs({ "nectar", "run", "ever", "rj", "pity", "pouch", "rounds", "pols", "sGrades", "swarms", "tierBest", "honeyLife", "autoRounds" }) do
      b[k] = max(num(b[k], 0), num(a[k], 0))
    end
    for _, t in ipairs({ "journal", "lore", "up" }) do
      if type(a[t]) == "table" then
        b[t] = type(b[t]) == "table" and b[t] or {}
        for k, v in pairs(a[t]) do
          if t == "up" then if num(v) then b[t][k] = max(num(b[t][k], 0), num(v, 0)) end
          elseif b[t][k] == nil then b[t][k] = v end
        end
      end
    end
    b.hiveSeen = (a.hiveSeen or b.hiveSeen) and true or nil
  end,
})

---------------------------------------------------------------- milestones and Grove Mastery
local function giveItem(self, id)
  local it = TCF.ITEMS and TCF.ITEMS[id]
  if it and self.Owned and not self:Owned()[id] and self.GrantItem then self:GrantItem(it, "Cross-Pollination") end
end
GV.GiveItem = giveItem
local function title(self, t) if self.EarnTitle then self:EarnTitle(t) end end
local function say(self, text) if self.Print and not self.tradeQuiet then self:Print(text, true) end end
-- card: the line the round's result card shows when the milestone is reached in it
local function addMS(key, name, test, reward, text, card)
  MILESTONES[#MILESTONES + 1] = { key = key, name = name, test = test, reward = reward, text = text, card = card }
end
GV.SWARM_NOTE = "You can Swarm now in the Swarm tab for Royal Jelly."
addMS("hive", "First 100 Nectar", function(self, st) return st.ever >= 100 end,
  function(self, st) st.hiveSeen = true; say(self, "The Bee Hive blueprint is in your Grove. A helper bee and Nectar while you're away.") end,
  "The Bee Hive blueprint appears in the Grove.", "The Bee Hive blueprint is in your Grove tab.")
for i = 2, #GV.BEDS do
  local b = GV.BEDS[i]
  addMS("bed" .. i, b.name, function(self, st) return st.tierBest >= i end,
    function(self, st) say(self, string.format("Cross-Pollination: %s is open. %s", b.name, b.about) .. (b.key == "felwood" and (" " .. GV.SWARM_NOTE) or "")) end,
    string.format("Open %s (x%d Nectar).", b.name, b.mult),
    string.format("%s is open: x%d Nectar. Pick it on the right.", b.name, b.mult) .. (b.key == "felwood" and (" " .. GV.SWARM_NOTE) or ""))
end
for _, step in ipairs(GV.JOURNAL_STEPS) do
  addMS("j" .. step.n, string.format("Hybrid Journal %d of 12", step.n), function(self, st) return self:GroveJournal(st) >= step.n end,
    function(self, st)
      if step.item then giveItem(self, step.item) end
      if step.title then title(self, step.title) end
      say(self, string.format("Hybrid Journal %d of 12: %s.", step.n, step.text))
    end, step.text, string.format("Hybrid Journal %d of 12: %s", step.n, step.text))
end
-- the account's first S pays 5 TapCoins once. They count toward the day's TapCoin cap, so when the cap
-- has no room for all 5 they wait (the account flag stays unset) and are paid on a later hand round.
function GV.PayFirstS(self)
  if not self:PGHasOnce(KEY, "ms_firstS", "account") or self:PGHasOnce(KEY, "firstS", "account") then return 0 end
  if self:PGCoinsLeft(KEY) < GV.FIRST_S_COINS then return 0 end
  local got = self:PGCoins(KEY, GV.FIRST_S_COINS)
  if got > 0 then self:PGOnce(KEY, "firstS", "account") end
  return got
end
-- paid by GroveFinish right after the milestones, so the coins show in that round's results
addMS("firstS", "First S grade", function(self, st) return st.sGrades >= 1 end, nil, "5 TapCoins once per account.")
addMS("pol10k", "10,000 pollinations", function(self, st) return st.pols >= 10000 end,
  function(self, st) giveItem(self, "acc_grove_bee") end, "A tiny bumblebee that perches on your cat's ear.",
  "10,000 pollinations: a Tiny Bumblebee now perches on your cat's ear.")
addMS("swarm1", "First Swarm", function(self, st) return st.swarms >= 1 end, nil, "Royal Jelly and Grove Mastery.")

-- titles, cosmetics and the one-time TapCoins of 10 x rank when the ACCOUNT's highest rank rises
function GV.MasteryRewards(self, st)
  local r = GV.MasteryRank(st.rj)
  if r >= 10 then title(self, "the Beekeeper") end
  if r >= 15 then giveItem(self, "fx_grove_swarm") end
  if r >= 20 then title(self, "the Royal Apiarist"); giveItem(self, "fx_grove_gold") end
  local a = self:PGAccount(KEY)
  local paid = a.rankPaid or 0
  if r > paid then
    local coins = 0
    for k = paid + 1, r do coins = coins + 10 * k end
    a.rankPaid = r
    if coins > 0 and self.AddCoins then
      self:AddCoins(coins)
      say(self, string.format("Grove Mastery %d: %d TapCoins (once per account).", r, coins))
    end
    if TCF.MonumentAddDecor then
      for _, d in ipairs(GV.MONUMENT_DECOR) do
        if paid < d.rank and r >= d.rank then say(self, d.got) end
      end
    end
  end
  return r
end

-- the Tycoon's Monument (Monument.lua): a beehive at its foot at the account's best Grove Mastery 10,
-- a flower wreath on its plinth at 20. Cosmetic only; the Monument is the account's, so is the rank.
local function acctRank(self)
  local a = self.db and self.db.groveAcct
  return type(a) == "table" and floor(num(a.rankPaid, 0)) or 0
end
GV.MONUMENT_DECOR = {
  { key = "grove_hive", rank = 10, name = "Beehive", art = TCF.ART_PATH .. "grove\\mon_hive", w = 40, h = 40, x = -50, y = -42,
    how = "reach Grove Mastery 10 in Cross-Pollination.",
    got = "A little beehive now hums at the foot of your Tycoon's Monument." },
  { key = "grove_wreath", rank = 20, name = "Flower wreath", art = TCF.ART_PATH .. "grove\\mon_wreath", w = 90, h = 45, x = 0, y = -44,
    how = "reach Grove Mastery 20 in Cross-Pollination.",
    got = "A wreath of Peacebloom and Mageroyal now hangs on your Tycoon's Monument." },
}
if TCF.MonumentAddDecor then
  for _, d in ipairs(GV.MONUMENT_DECOR) do
    local rank = d.rank
    d.test = function(self) return acctRank(self) >= rank end
    TCF.MonumentAddDecor(d)
  end
end

---------------------------------------------------------------- Swarm (prestige)
function GV.ApplySwarm(self, st, gain)
  -- the Fresh clock first counts what it already has at the old interval (never back-dated)
  self:PGCharges(KEY)
  local oldEvery = chargeEvery(self, st)
  local oldRank = GV.MasteryRank(st.rj)
  st.rj = st.rj + gain
  st.swarms = st.swarms + 1
  local r = GV.MasteryRank(st.rj)
  local old = st.up
  local up = { lore = old.lore }
  if r >= 1 then up.hive = 1 end
  if r >= 5 then up.bigger = 1 end
  if r >= 8 and old.cellar then up.cellar = old.cellar end
  st.up = up
  st.nectar, st.run, st.idleT, st.honey = 0, 0, 0, 0
  st.rates = {}
  st.tierBest = 1
  -- the bed you had picked may be closed again: the best open one is picked for you
  if not self:GroveBedOpen(st.bed, st) then st.bed = self:GroveBestBed(st) end
  -- a shorter interval starts from the next charge: the charge in progress still comes at the old
  -- interval (its clock is moved so that it is due at the same moment as before)
  local newEvery = chargeEvery(self, st)
  local ch = st.pg.ch
  if newEvery ~= oldEvery and num(ch.t) then ch.t = ch.t + oldEvery - newEvery end
  if r > oldRank then GV.MasteryRewards(self, st) end
end
function TCF:GroveSwarmGain() return self:PGPrestigeGain(KEY) end
function TCF:GroveSwarm()
  if not self:GroveOpen() then return false, "Cross-Pollination opens with Herbalism." end
  self:GroveCollect()
  local gain, why = self:PGPrestige(KEY)
  if not gain then
    if why == "gain" then
      why = string.format("A Swarm gives at least %d Royal Jelly. Your next %d come at %s Nectar ever.",
        GV.SWARM_MIN, GV.SWARM_MIN, TCF.FormatBig(self:GroveSwarmNext()))
    elseif why == "none" or why == "locked" or not why then why = "You can't Swarm right now." end
    return false, why
  end
  self:PGCheckMilestones(KEY)
  if self.MarkDirty then self:MarkDirty() end
  return gain
end
-- Nectar ever needed for the next +10 Royal Jelly
function TCF:GroveSwarmNext(st)
  st = st or self:GroveState()
  local target = max(st.rj + GV.SWARM_MIN, floor(sqrt(st.ever / GV.SWARM_DIV)) + 1)
  return target * target * GV.SWARM_DIV
end

---------------------------------------------------------------- a round
-- the cat the trade calls act on now (a WithTradeClass call, or the cat you are playing)
local function curCls(self) return self.tradeClass or (self.db and self.db.class) end
-- round = { bedIdx, bed, species, bedObj, free, fresh (set by GroveBegin), begun, done, res }
function TCF:GroveNewRound(opts)
  opts = opts or {}
  local st = self:GroveState()
  local open = self:GroveOpen()
  local free = false
  local bi = opts.bed or st.bed
  if not open then
    if st.freeTry then return nil, "Your free practice round is used. Cross-Pollination opens with Herbalism." end
    free, bi = true, 1
  elseif not self:GroveBedOpen(bi, st) then
    bi = self:GroveBestBed(st)
    if not opts.bed or opts.bed == st.bed then st.bed = bi end
  end
  local b = GV.BEDS[bi]
  local species = self:GroveSpecies(bi, st)
  if #species < 2 then species = { b.herbs[1], b.herbs[2] } end
  local up = {}
  if open then for k, v in pairs(st.up) do up[k] = v end end
  local seed = opts.seed or PG.Hash(PG.Now(), st.rounds, bi, random(1, 1e6))
  local bedObj = GV.NewBed({ bed = b, species = species, seed = seed, up = up })
  -- a round belongs to the cat it was made for: its bed, its upgrades, its Fresh charge and its rewards
  return { bedIdx = bi, bed = b, species = species, bedObj = bedObj, free = free, seed = seed, cls = curCls(self) }
end

-- the round starts (the bee reached the start ring): a Fresh charge is used now when there is one
-- and the player wants it; the income it pays in is taken now, once
function TCF:GroveBegin(round)
  if not round or round.begun then return round and round.fresh end
  -- another cat's round is never begun (it would spend this cat's charge on that cat's bed)
  if round.cls and round.cls ~= curCls(self) then return false end
  round.begun = true
  GV.active = round
  round.bedObj:Begin()
  local st = self:GroveState()
  round.cls = curCls(self)
  if round.free or not self:GroveOpen() or not st.useFresh then round.fresh = false
  else round.fresh = self:PGStartRound(KEY) and true or false end
  if round.fresh then round.income = self:GroveIncome() end
  return round.fresh
end

local function line(t, text, col) t[#t + 1] = { text = text, color = col } end
local GOLDC, GREEN, GREY, PURPLE, BLUE, PINK = { 1, 0.82, 0.2 }, { 0.4, 1, 0.4 }, { 0.75, 0.75, 0.75 }, { 0.75, 0.5, 1 }, { 0.5, 0.75, 1 }, { 1, 0.6, 0.8 }
GV.COLORS = { gold = GOLDC, green = GREEN, grey = GREY, purple = PURPLE, blue = BLUE, pink = PINK }

-- the Nectar of a finished bed, before the Fresh x2
function GV.NectarOf(self, st, b, r, grade)
  local L = st.up
  local wings = 1.10 ^ (L.wings or 0)
  local pol = (r.polVal or 0) * wings
  local cross = 0
  for _, c in ipairs(r.crosses or {}) do cross = cross + 5 * 1.2 ^ (L.comb or 0) * (c.c and 1.5 or 1) end
  local gold = (r.golden or 0) * 25 * wings * (b.golden2x and 2 or 1)
  return (pol + cross + gold) * b.mult * (grade.mult or 1) * (1 + GV.RJ_BONUS * st.rj), pol, cross, gold
end

-- Herbalism skill-up rolls at the round's herbs' teach level (the normal curve applies)
local function skillRolls(self, species, n)
  if not (self.ProfSkillUp and self:GroveOpen()) then return 0 end
  local diff = 1
  for _, k in ipairs(species) do local sd = TCF.SEED_BY_KEY[k]; if sd then diff = max(diff, sd.teach or sd[7]) end end
  local ups = 0
  for _ = 1, n do if self:ProfSkillUp("herbalism", diff) then ups = ups + 1 end end
  return ups
end

function TCF:GroveFinish(round)
  if not round or round.done then return round and round.res end
  -- a round begun by another cat (the player switched cats mid-round) is finished for that cat:
  -- its Nectar, Trade Gold, seeds and herbs go to the cat whose charge and bed it was
  if round.cls and round.cls ~= curCls(self) and self.WithTradeClass then
    return self:WithTradeClass(round.cls, function(me) return me:GroveFinish(round) end)
  end
  round.done = true
  if GV.active == round then GV.active = nil end
  local r = round.bedObj:Result()
  local grade = PG.Grade(KEY, r.score)
  local b = round.bed
  local res = { bed = r, grade = grade, lines = {}, nectar = 0, gold = 0, fresh = round.fresh, free = round.free, found = {}, herbs = {} }
  round.res = res
  local L = res.lines
  local st = self:GroveState()
  if round.free then
    st.freeTry = true
    line(L, "A free practice round. Nothing is paid for it.", GREY)
    line(L, "Cross-Pollination opens with Herbalism, which your cat learns as the business grows.", GREY)
    return res
  end
  if not self:GroveOpen() then return res end
  local now = PG.Now()
  -- Nectar
  local base = GV.NectarOf(self, st, b, r, grade)
  local total = floor(base * (round.fresh and 2 or 1) + 0.5)
  st.nectar, st.run, st.ever = st.nectar + total, st.run + total, st.ever + total
  res.nectar = total
  line(L, string.format("+%s Nectar%s", TCF.FormatBig(total), round.fresh and " (Fresh round, x2)" or ""), GOLDC)
  if r.full then
    local rates = st.rates
    rates[#rates + 1] = base / GV.ROUND_SECS
    while #rates > 10 do table.remove(rates, 1) end
  end
  -- the hive warms up only for a whole round by hand (a round begun and closed at once does not count)
  if r.full then st.lastHand = now end
  st.idleT = 0
  st.rounds = st.rounds + 1
  st.pols = st.pols + r.pol
  if grade.key == "S" then st.sGrades = st.sGrades + 1 end
  if self.db and type(self.db.stats) == "table" then
    self.db.stats.grovePollinations = (tonumber(self.db.stats.grovePollinations) or 0) + r.pol
  end
  -- the Hybrid Journal: a pairing found for the first time (any hand round)
  local crossed = {}
  for _, c in ipairs(r.crosses) do
    local h = GV.HybridFor(c.a, c.b, c.c)
    if h then
      crossed[h.key] = (crossed[h.key] or 0) + 1
      if not st.journal[h.key] then
        st.journal[h.key] = true
        st.lore[h.key] = nil
        res.found[#res.found + 1] = h
        line(L, string.format("New in your Hybrid Journal: %s", h.name), PURPLE)
      end
    end
  end
  if round.fresh then
    -- the rarest rewards first, so the result card never loses them
    local s = self:ProfState()
    local function herb(key, n)
      s.mats[key] = (s.mats[key] or 0) + n
      res.herbs[key] = (res.herbs[key] or 0) + n
      local rh = TCF.RARE_BY_KEY and TCF.RARE_BY_KEY[key]
      line(L, string.format("+%d %s", n, rh and rh.name or key), PURPLE)
    end
    if crossed.lotus and (grade.key == "A" or grade.key == "S") then
      local acctLeft = GV.LOTUS_ACCOUNT - self:PGUsed(KEY, "lotus", "day", "account")
      local catLeft = GV.LOTUS_DAY - self:PGUsed(KEY, "lotus", "day")
      if acctLeft > 0 and catLeft > 0 then
        if random() < GV.LOTUS_CHANCE or st.pity + 1 >= GV.LOTUS_PITY then
          self:PGAddCount(KEY, "lotus", 1, "day"); self:PGAddCount(KEY, "lotus", 1, "day", "account")
          st.pity = 0
          herb("lotus", 1)
          res.lotus = true
        else
          st.pity = st.pity + 1
          line(L, string.format("No Black Lotus this time (%d of %d tries before a sure one).", st.pity, GV.LOTUS_PITY), GREY)
        end
      end
    end
    if crossed.vine then
      if self:PGUsed(KEY, "vine", "day") < GV.VINE_DAY and random() < GV.VINE_CHANCE then
        self:PGAddCount(KEY, "vine", 1, "day")
        herb("wildvine", 1)
      end
    end
    if crossed.swift then
      local got = self:PGTake(KEY, "swift", crossed.swift, GV.SWIFT_DAY, "day")
      if got > 0 then herb("swiftthistle", got) end
    end
    -- Trade Gold: seconds of the cat's own income (taken when the round started), one EarnGold
    local secs = min(GV.SECS_MAX, (GV.GRADE_SECS[grade.key] or 60) + (b.gold or 0))
    GV.payIncome = round.income or self:GroveIncome()
    local gold, paid = self:PGPay(KEY, secs)
    GV.payIncome = nil
    res.gold, res.secs = gold or 0, paid or 0
    if res.gold > 0 then line(L, string.format("+%s Trade Gold (%d seconds of your income)", TCF.GoldStr(res.gold), floor(res.secs + 0.5)), GOLDC)
    else line(L, "Fresh round: today's Trade Gold from the Grove is all paid.", GREY) end
    -- Blessed Seeds
    local hold = GV.SeedHold(self)
    local want = min(GV.SEEDS[grade.key] or 1, hold - st.pouch)
    local seeds = want > 0 and self:PGTake(KEY, "seeds", want, GV.SEEDS_DAY, "day") or 0
    if seeds > 0 then
      st.pouch = st.pouch + seeds
      res.seeds = seeds
      line(L, string.format("+%d Blessed Seed%s (bless a garden plot)", seeds, seeds == 1 and "" or "s"), GREEN)
    elseif st.pouch >= hold then line(L, string.format("Your Blessed Seed pouch is full (%d, one for each garden plot).", hold), GREY) end
    -- reputation and TapCoins on A and S
    local rep = GV.REP[grade.key]
    if rep and self.AddGuildRep then
      local got = self.PGRep and self:PGRep(rep) or self:PGTake(KEY, "rep", rep, GV.REP_DAY, "day")
      if got > 0 then
        local craft = self.CraftProf and self:CraftProf()
        self:AddGuildRep(craft, got)
        local gd = TCF.GUILDS and craft and TCF.GUILDS[craft]
        line(L, string.format("+%d %s reputation", got, gd and gd.name or "guild"), BLUE)
      end
    end
    -- 1 TapCoin on an A or S, and 5 more for the account's first S of the day
    local coins = (grade.key == "A" or grade.key == "S") and 1 or 0
    if grade.key == "S" and self:PGTake(KEY, "firstS", 1, 1, "day", "account") >= 1 then coins = coins + GV.FIRST_S_COINS end
    if coins > 0 then
      local got = self:PGCoins(KEY, coins)
      if got > 0 then res.coins = got; line(L, string.format("+%d TapCoins", got), GOLDC) end
    end
    local ups = skillRolls(self, round.species, GV.SKILL_ROLLS)
    if ups > 0 then line(L, string.format("Herbalism skill +%d (now %d)", ups, skill(self)), BLUE) end
  else
    -- practice: Nectar and up to 3 skill-up rolls from 30 a day
    local rolls = self:PGTake(KEY, "practiceRolls", GV.SKILL_ROLLS, GV.PRACTICE_ROLLS_DAY, "day")
    local ups = skillRolls(self, round.species, rolls)
    if ups > 0 then line(L, string.format("Herbalism skill +%d (now %d)", ups, skill(self)), BLUE) end
    line(L, "Practice round: Nectar and a little skill. Fresh rounds also pay Trade Gold, Blessed Seeds and rare herbs.", GREY)
  end
  -- beds and milestones, then the account's first-S TapCoins (on a day whose TapCoin limit is full
  -- they wait for a later round)
  local best = self:GroveBestBed(st)
  if best > st.tierBest then st.tierBest = best end
  res.milestones = self:PGCheckMilestones(KEY)
  -- (a new bed, a Journal reward or the hive go right under the Nectar, so the card never cuts them)
  local at = 2
  for _, m in ipairs(res.milestones) do
    if m.card then table.insert(L, min(at, #L + 1), { text = m.card, color = PINK }); at = at + 1 end
  end
  local gotS = GV.PayFirstS(self)
  if gotS > 0 then
    res.coins = (res.coins or 0) + gotS
    line(L, string.format("+%d TapCoins for your account's first S grade", gotS), GOLDC)
  end
  if self.MarkDirty then self:MarkDirty() end
  return res
end

-- the round the window shows: a begun round is finished as it stands when the window closes
function GV.Abandon(self, round)
  if round and round.begun and not round.done then return self:GroveFinish(round) end
  if GV.active == round then GV.active = nil end
end

---------------------------------------------------------------- the module: the hive and its auto rounds
-- ProfAdvance / ProfCatchUp call this for every cat whose Herbalism is open. No Nectar for a cat that
-- never played (no save table is made). `reset` only gives back the blessings of plots that selling
-- the business takes away (the Grove itself is never reset by a sale).
GV.MODULE = GV.MODULE or { key = "herbalism" }
-- The tick reads the save as it is: it is repaired once a session (per table), not four times a second.
local repaired = setmetatable({}, { __mode = "k" })
GV.MODULE.advance = function(self, dt, offline)
  local st = peek(self)
  if not st then return end
  if not repaired[st] or type(st.up) ~= "table" or type(st.pg) ~= "table" then
    st = self:GroveState()
    repaired[st] = true
  end
  -- a round in play is a visit only while its window shows (a hidden one is finished, see UI_Grove.lua)
  if GV.active and GV.active.cls == (self.db and self.db.class) and not self.tradeClass
    and (not GV.Watching or GV.Watching()) then st.idleT = 0 end
  if (st.up.hive or 0) >= 1 then pcall(GV.AutoRounds, self, st)
  elseif type(st.pg.ch) == "table" and st.pg.ch.over ~= nil then st.pg.ch.over = nil end   -- no hive: an overflow is lost
  GV.HiveAdvance(self, st, dt)
end
GV.MODULE.reset = function(self, s)
  local st = type(s) == "table" and type(s.grove) == "table" and s.grove
  if not st or type(st.blessed) ~= "table" then return end
  local n = (type(s.garden) == "table" and s.garden.n) or 3
  for k in pairs(st.blessed) do
    local i = tonumber(k)
    if i and i > n then
      st.blessed[k] = nil
      st.pouch = min(GV.SEEDS_HOLD, (tonumber(st.pouch) or 0) + 1)
    end
  end
end
do
  TCF.PROF_MODULES = TCF.PROF_MODULES or {}
  local have = false
  for _, m in ipairs(TCF.PROF_MODULES) do if m == GV.MODULE then have = true end end
  if not have then table.insert(TCF.PROF_MODULES, GV.MODULE) end
end

---------------------------------------------------------------- the Apiarist (Renown shop)
-- side = true: a mini-game perk, so the Hall of Renown's Legacy perks don't wait for it
if TCF.RENOWN_PERKS and TCF.RENOWN_PERK_BY_KEY and not TCF.RENOWN_PERK_BY_KEY.apiarist then
  local p = { key = "apiarist", name = "Apiarist", icon = "INV_Misc_Food_09", costs = { 150, 400, 1000 }, side = true,
    text = "Cross-Pollination: store one more Fresh round per rank. They still come back at the same pace." }
  TCF.RENOWN_PERKS[#TCF.RENOWN_PERKS + 1] = p
  TCF.RENOWN_PERK_BY_KEY.apiarist = p
end

---------------------------------------------------------------- cosmetics
local function addItem(it)
  if not TCF.ITEMS then return nil end
  if TCF.AddExtraItem then return TCF.AddExtraItem(it) end
  if TCF.ITEMS[it.id] then return TCF.ITEMS[it.id] end
  it.price = TCF.RARITY[it.rarity].price
  TCF.ITEMS[it.id] = it
  TCF.ITEM_LIST[#TCF.ITEM_LIST + 1] = it
  return it
end
addItem({ id = "head_grove_crown", slot = "head", art = "grove_crown", name = "Peacebloom Flower Crown", rarity = 3, c1 = { 1, 1, 1 }, c2 = { 1, 1, 1 },
  icon = "INV_Misc_Flower_02", source = "grove", groveHow = "Find 3 crosses in Cross-Pollination's Hybrid Journal with this cat." })
addItem({ id = "head_grove_moon", slot = "head", art = "grove_moon", name = "Moonpetal Flower Crown", rarity = 4, c1 = { 1, 1, 1 }, c2 = { 1, 1, 1 },
  icon = "INV_Misc_Flower_04", source = "grove", groveHow = "Find 6 crosses in Cross-Pollination's Hybrid Journal with this cat." })
addItem({ id = "fx_grove_pollen", slot = "effect", art = "fx_grove_pollen", name = "Pollen Dust", rarity = 4, c1 = { 1, 0.95, 0.6 },
  fxLayer = "front", fxAnim = "float", icon = "INV_Misc_Dust_02", source = "grove", groveHow = "Find 9 crosses in Cross-Pollination's Hybrid Journal with this cat." })
addItem({ id = "fx_grove_gold", slot = "effect", art = "fx_grove_pollen", name = "Golden Pollen Dust", rarity = 5, c1 = { 1, 0.78, 0.2 },
  fxLayer = "front", fxAnim = "twinkle", icon = "INV_Misc_Dust_02", source = "grove", groveHow = "Reach Grove Mastery 20 in Cross-Pollination with this cat." })
addItem({ id = "fx_grove_swarm", slot = "effect", art = "fx_grove_swarm", name = "Bee Swarm", rarity = 4, c1 = { 1, 1, 1 },
  fxLayer = "back", fxAnim = "spinslow", icon = "Spell_Nature_InsectSwarm", source = "grove", groveHow = "Reach Grove Mastery 15 in Cross-Pollination with this cat." })
addItem({ id = "acc_grove_bee", slot = "acc", art = "grove_bee", name = "Tiny Bumblebee", rarity = 3, c1 = { 1, 1, 1 }, c2 = { 1, 1, 1 },
  icon = "INV_Misc_Food_09", source = "grove", groveHow = "Pollinate 10,000 flowers by hand in Cross-Pollination with this cat." })
TCF.ITEM_SOURCE_LINES = TCF.ITEM_SOURCE_LINES or {}
TCF.ITEM_SOURCE_LINES.grove = function(self, it) return { it.groveHow or "Earned in Cross-Pollination (Herbalism)." } end

---------------------------------------------------------------- the Leaderboard (Leaderboard.lua loads later and reads this)
-- "gm": the best Grove Mastery any of the player's cats has reached (the account's, as its rank coins are)
TCF.LB_GAME_STATS = TCF.LB_GAME_STATS or {}
do
  local have = false
  for _, d in ipairs(TCF.LB_GAME_STATS) do if d.key == "gm" then have = true end end
  if not have then
    table.insert(TCF.LB_GAME_STATS, { key = "gm", fn = function(self) return acctRank(self) end,
      name = "Grove Mastery", heading = "Best Grove Mastery of one cat", icon = "Spell_Nature_InsectSwarm", col = "Grove Mastery",
      tip = "The highest Grove Mastery any one of a player's cats has reached in Cross-Pollination, the Herbalism mini-game. Swarm the hive for Royal Jelly to raise it.",
      empty = "No other players have reached Grove Mastery yet.",
      note = " Grove Mastery is the best of any of a player's cats. Players before 1.8.0 don't show here.",
      fmt = function(v) return "Rank " .. tostring(v) end })
  end
end

---------------------------------------------------------------- Trade Quests
if TCF.QUEST_COUNTERS then
  TCF.QUEST_COUNTERS.grovePollinations = function(db) return tonumber(db.stats and db.stats.grovePollinations) or 0 end
end
if TCF.QUEST_COUNTER_OPEN then
  -- offered when one of the account's cats has Herbalism
  TCF.QUEST_COUNTER_OPEN.grovePollinations = function(self)
    if not (self.db and TCF.TradeClasses and self.WithTradeClass) then return false end
    for _, cl in ipairs(TCF.TradeClasses(self)) do
      local ok, yes = pcall(self.WithTradeClass, self, cl, function(me) return me:GroveOpen() end)
      if ok and yes then return true end
    end
    return false
  end
end
if TCF.QUEST_TEMPLATES and TCF.QUEST_TEMPLATES.daily then
  local have = false
  for _, t in ipairs(TCF.QUEST_TEMPLATES.daily) do if t[3] == "grovePollinations" then have = true end end
  if not have then
    table.insert(TCF.QUEST_TEMPLATES.daily, { "Busy Bee", "Pollinate %s flower(s) in Cross-Pollination.", "grovePollinations", { 20, 40 }, { 25, 45 }, "Trade_Herbalism" })
  end
end

-- New day (test tools): the kit's own counters are reset by the kit; nothing of the Grove's own
-- is daily, so this only makes sure the hive's clock is fresh. Registered from UI_Grove.lua (after
-- TestTools.lua has loaded).
function GV.TestDayReset(self)
  for _, cl in ipairs(TCF.TradeClasses and self.db and TCF.TradeClasses(self) or {}) do
    pcall(self.WithTradeClass, self, cl, function(me)
      local s = me:ProfState()
      if type(s.grove) == "table" and type(s.grove.pg) == "table" then s.grove.pg.day, s.grove.pg.d = nil, {} end
    end)
  end
end
