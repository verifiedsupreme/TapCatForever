-- TapCatForever: Deepdelve's polish (1.8.0, milestone M8, design 5.8, 6.4 and 7). Frame-free:
--   the Deepdelver's Regalia (Sets/DeepdelversRegalia.lua, tools/sets/deepdelvers_regalia.py): the Molten
--     Miner's Helm (the first reach of the Molten Core), the Kobold Candle (100 kobolds bonked), the Ore Cart
--     Pack (4 relics), the Sulfuron Pick (8 relics or 5 Ragnaros finales), the Ragnaros Ember Aura (Firelord's
--     Heat 5), the Deep Strata Glow (Stratum 10), and the Cabinet's Geode Lantern, Crystal Satchel and Crystal
--     Chips (a tap effect, added here). Each is given to the cat that earns it, once (earned before an item
--     was in the game: given at the next dive or when the Hub opens).
--   titles (account-wide, TCF:EarnTitle): "the Deep Delver", "Waker of the Firelord", "the Geode Whisperer",
--     "the Treasure Hunter", "the Stratum Delver", "of the Deep Strata" (their own files give them)
--   Trade Quests (TradeQuests.lua): the counters ddDives, ddOre, ddGeodes and ddDepth, the dailies "Into the
--     Deep" and "Seam Reader" and the weekly "Delve Deeper", offered once one of the account's cats has dived
--   the Leaderboard (Leaderboard.lua): the deepest record of any cat (yards), the highest Stratum and Heat
--   the first-time tutorial: four hints, each shown once per account (db.dd.tutorial)
--   TCF:DeepdelveRegaliaRewards(class)  TCF:DeepdelveRegaliaGrant()  TCF:DeepdelveLeaderboard()
--   TCF:DeepdelveTutorial(d, ev) -> key, text (or nil)
local ADDON, TCF = ...
local floor, min, max = math.floor, math.min, math.max

local DD, PG = TCF.DD, TCF.PG
local N = DD.N
local function num(v, d) v = tonumber(v); if not v or v ~= v or v == math.huge or v == -math.huge then return d end return v end

---------------------------------------------------------------- the Regalia
DD.REGALIA_SET = "ddreg"
N.KOBOLD_CANDLE = 100
N.EMBER_HEAT = 5
N.PICK_CLEARS = 5
-- the pieces this file gives (the Cabinet's and the Strata's own files give theirs)
DD.REGALIA = {
  { key = "helm", id = "set_ddreg_helm", name = "Molten Miner's Helm", slot = "head", how = "Reach the Molten Core",
    earned = function(st) return st.firsts[DD.MC] ~= nil or st.rec >= DD.BIOMES[DD.MC].top end },
  { key = "candle", id = "set_ddreg_candle", name = "Kobold Candle", slot = "accessory",
    how = string.format("Bonk %d kobolds", N.KOBOLD_CANDLE),
    earned = function(st) return (st.stats.kobolds or 0) >= N.KOBOLD_CANDLE end,
    have = function(st) return floor(st.stats.kobolds or 0), N.KOBOLD_CANDLE end },
  { key = "aura", id = "set_ddreg_aura", name = "Ragnaros Ember Aura", slot = "effect",
    how = string.format("Firelord's Heat %d", N.EMBER_HEAT),
    earned = function(st) return (st.heat or 0) >= N.EMBER_HEAT end,
    have = function(st) return st.heat or 0, N.EMBER_HEAT end },
}
-- the Sulfuron Pick also comes from 5 finished finales
for _, r in ipairs(DD.RELIC_REWARDS) do if r.key == "sulfpick" then r.clears = N.PICK_CLEARS end end

-- Crystal Chips: the Cabinet's third row, a tap effect of crystal shards (the t_gem sprite, tinted)
local chips = TCF.ITEMS.set_ddreg_chips
if not chips then
  chips = { id = "set_ddreg_chips", slot = "tap", art = "gem", name = "Crystal Chips", rarity = 4, c1 = { 0.78, 0.62, 1 },
            icon = "INV_Misc_Gem_Crystal_02", source = "set", set = DD.REGALIA_SET, word = "tap effect", deepdelveSet = "regalia" }
  chips.price = TCF.RARITY[chips.rarity].price
  TCF.ITEMS[chips.id] = chips
  TCF.ITEM_LIST[#TCF.ITEM_LIST + 1] = chips
  local def = TCF.COSMETIC_SET_BY_KEY and TCF.COSMETIC_SET_BY_KEY[DD.REGALIA_SET]
  if def then def.items[#def.items + 1] = chips end
end

-- the Cabinet's rewards: the Sulfuron Pick counts finished finales too
local cabRewards = TCF.DeepdelveCabinetRewards
function TCF:DeepdelveCabinetRewards(class)
  local out = cabRewards(self, class)
  local st = self:DeepdelveState()
  for _, r in ipairs(out) do
    for _, rr in ipairs(DD.RELIC_REWARDS) do
      if rr.key == r.key and rr.clears then
        if (st.ragClears or 0) >= rr.clears then r.earned = true end
        r.how = string.format("%d relics or %d Ragnaros finales", rr.n, rr.clears)
      end
    end
  end
  return out
end

-- this file's pieces: { key, id, name, slot, how, earned, owned, ready, have, need }
function TCF:DeepdelveRegaliaRewards(class)
  local st = self:DeepdelveState()
  local owned = self.Owned and self:Owned(class or self.tradeClass or (self.db and self.db.class)) or {}
  local out = {}
  for _, r in ipairs(DD.REGALIA) do
    local have, need
    if r.have then have, need = r.have(st) end
    out[#out + 1] = { key = r.key, id = r.id, name = r.name, slot = r.slot, how = r.how, earned = r.earned(st) and true or false,
                      owned = owned[r.id] and true or false, ready = TCF.ITEMS[r.id] ~= nil, have = have, need = need }
  end
  return out
end

-- gives the cat every Regalia piece it has earned and doesn't own (the Cabinet's and the Deep Strata
-- Glow too) -> list given
function TCF:DeepdelveRegaliaGrant()
  if not self.db then return {} end
  local class = self.tradeClass or self.db.class
  local given = {}
  for _, r in ipairs(self:DeepdelveRegaliaRewards(class)) do
    if r.earned and r.ready and not r.owned then
      local it = TCF.ITEMS[r.id]
      if class == self.db.class and not self.tradeQuiet and self.GrantItem then
        self:WithOwner(class, self.GrantItem, it, "Deepdelve")
      else
        self:Owned(class)[r.id] = 1
        if self.NoteItemSource then self:NoteItemSource(r.id, "Deepdelve", nil, nil, class) end
      end
      given[#given + 1] = r
    end
  end
  if self.DeepdelveCabinetGrant then
    for _, r in ipairs(self:DeepdelveCabinetGrant()) do given[#given + 1] = r end
  end
  if self.DeepdelveStrataGrant and self:DeepdelveStrataGrant() then
    given[#given + 1] = { key = DD.STRATA_GLOW.key, id = DD.STRATA_GLOW.id, name = DD.STRATA_GLOW.name, slot = DD.STRATA_GLOW.slot }
  end
  return given
end

table.insert(DD.BANK_HOOKS, function(self, st, res, report, recBefore)
  if PG.inIdle then return end
  local got = self:DeepdelveRegaliaGrant()
  report.cosmetics = report.cosmetics or {}
  for _, r in ipairs(got) do
    local dup = false
    for _, x in ipairs(report.cosmetics) do if x.id == r.id then dup = true end end
    if not dup then report.cosmetics[#report.cosmetics + 1] = r end
  end
end)

-- where a Regalia piece comes from (CosmeticSets.lua TCF:CosmeticSetLines)
local REGALIA_HOW = {
  set_ddreg_helm = "Deepdelve: the first time your cat reaches the Molten Core",
  set_ddreg_candle = string.format("Deepdelve: bonk %d kobolds in the upper mines", N.KOBOLD_CANDLE),
  set_ddreg_aura = string.format("Deepdelve: reach Firelord's Heat %d by finishing Ragnaros's chamber again and again", N.EMBER_HEAT),
  set_ddreg_cart = "Deepdelve: dig up 4 relics for the Cabinet's Relic shelf",
  set_ddreg_pick = string.format("Deepdelve: dig up 8 relics, or finish Ragnaros's chamber %d times. It also shows as your cat's pick in the mine", N.PICK_CLEARS),
  set_ddreg_glow = "Deepdelve: reach Stratum 10 with Deep Strata",
  set_ddreg_lantern = "Deepdelve: fill the Cabinet's first row of 6 crystals (Perfect geodes)",
  set_ddreg_satchel = "Deepdelve: fill the Cabinet's second row of 6 crystals (Perfect geodes)",
  set_ddreg_chips = "Deepdelve: fill the Cabinet's third row of 6 crystals (Perfect geodes)",
}
local setLines = TCF.DeepdelveSetLines
function TCF:DeepdelveSetLines(it)
  if it and REGALIA_HOW[it.id] then
    local line = REGALIA_HOW[it.id]
    -- (read raw: a hover never makes a Deepdelve save for a cat that never dived)
    local dd = self.db and self:DeepdelvePeek()
    if self.db and it.id == "set_ddreg_candle" then
      local st = dd and type(dd.stats) == "table" and dd.stats
      line = line .. string.format(" (your cat has %d)", floor(num(st and st.kobolds, 0)))
    elseif self.db and it.id == "set_ddreg_aura" then
      line = line .. string.format(" (your cat is at Heat %d)", floor(num(dd and dd.heat, 0)))
    end
    return { line }
  end
  if setLines then return setLines(self, it) end
  return {}
end

---------------------------------------------------------------- Trade Quests (design 5.8)
-- every cat's Deepdelve save, read raw (a cat never opened has none)
local function eachDD(db, fn)
  for _, cd in pairs(type(db) == "table" and type(db.classData) == "table" and db.classData or {}) do
    local dd = type(cd) == "table" and type(cd.trade) == "table" and cd.trade.dd
    if type(dd) == "table" then fn(dd) end
  end
end
local function statSum(db, key)
  local n = 0
  eachDD(db, function(dd) n = n + num(type(dd.stats) == "table" and dd.stats[key], 0) end)
  return floor(n)
end
-- a quest's dive is one of 30 s or more (stats.qdives) that dug down at least a row, so a quick Head Up from
-- the surface, or waiting at a lift stop and heading up, doesn't count
N.QUEST_DIVE_SECS = 30
table.insert(DD.BANK_HOOKS, function(self, st, res, report, recBefore)
  if PG.inIdle then return end
  if num(res.runSecs, 0) >= N.QUEST_DIVE_SECS and DD.DugRows(res) > 0 then st.stats.qdives = (st.stats.qdives or 0) + 1 end
end)
local repair = DD.GAME.repair
DD.GAME.repair = function(st)
  repair(st)
  local n = tonumber(st.stats.qdives)
  st.stats.qdives = (n and n == n and n >= 0 and n ~= math.huge) and floor(n) or 0
end
local merge = DD.GAME.merge
DD.GAME.merge = function(a, b)
  merge(a, b)
  b.stats.qdives = (a.stats.qdives or 0) + (b.stats.qdives or 0)
end
local COUNTERS = TCF.QUEST_COUNTERS
if COUNTERS then
  COUNTERS.ddDives = function(db) return statSum(db, "qdives") end
  COUNTERS.ddOre = function(db) return statSum(db, "ore") end
  -- Clean or Perfect geodes (stats.geodes keeps the grades best first)
  COUNTERS.ddGeodes = function(db)
    local n = 0
    eachDD(db, function(dd)
      local g = type(dd.stats) == "table" and dd.stats.geodes
      if type(g) == "table" then n = n + num(g[1], 0) + num(g[2], 0) end
    end)
    return floor(n)
  end
  -- the account's deepest biome (its best record over every cat; the Topsoil is 0): "Delve Deeper" counts a
  -- record that goes past every biome the account had reached, so a new alt's first dives don't count
  COUNTERS.ddDepth = function(db) return TCF.DeepdelveAccountBiome(db) - 1 end
end
-- the biome of the account's deepest record (1 for none)
function TCF.DeepdelveAccountBiome(db)
  local deep = 0
  eachDD(db, function(dd) deep = max(deep, num(dd.rec, 0)) end)
  return DD.BiomeIndex(min(DD.ROWS - 1, floor(deep)))
end
DD.QUEST_DAILY = {
  { "Into the Deep", "Finish %s Deepdelve dive(s) of 30 seconds or more that dig down at least one row.", "ddDives", { 3, 5 }, { 35, 55 }, "INV_Pick_02" },
  { "Seam Reader", "Crack %s Clean or Perfect geode(s) in Deepdelve.", "ddGeodes", { 2 }, { 50 }, "INV_Misc_Gem_Crystal_02" },
}
DD.QUEST_WEEKLY = {
  { "Delve Deeper", "Push your account's deepest Deepdelve record into a new biome this week.", "ddDepth", { 1 }, { 300 }, "Spell_Fire_Volcano" },
}
if TCF.QUEST_TEMPLATES then
  for _, t in ipairs(DD.QUEST_DAILY) do table.insert(TCF.QUEST_TEMPLATES.daily, t) end
  for _, t in ipairs(DD.QUEST_WEEKLY) do table.insert(TCF.QUEST_TEMPLATES.weekly, t) end
end
-- a Deepdelve quest only once one of the account's cats has dived; "Delve Deeper" only while the account
-- still has a biome left to reach
local function dived(self) return statSum(self.db, "dives") > 0 end
if TCF.QUEST_COUNTER_OPEN then
  TCF.QUEST_COUNTER_OPEN.ddDives = dived
  TCF.QUEST_COUNTER_OPEN.ddOre = dived
  TCF.QUEST_COUNTER_OPEN.ddGeodes = function(self)
    local any = false
    eachDD(self.db, function(dd) if num(dd.rec, 0) >= DD.BIOMES[2].top then any = true end end)
    return any
  end
  TCF.QUEST_COUNTER_OPEN.ddDepth = function(self)
    return dived(self) and TCF.DeepdelveAccountBiome(self.db) < #DD.BIOMES
  end
end

---------------------------------------------------------------- the Leaderboard (design 5.8)
-- the account's deepest record (yards), highest Stratum and highest Firelord's Heat over every cat
function TCF:DeepdelveLeaderboard()
  local deep, stratum, heat = 0, 0, 0
  eachDD(self.db, function(dd)
    deep = max(deep, floor(num(dd.rec, 0)))
    stratum = max(stratum, floor(num(type(dd.strata) == "table" and dd.strata.n, 0)))
    heat = max(heat, floor(num(dd.heat, 0)))
  end)
  return { min(DD.ROWS - 1, max(0, deep)), min(999, max(0, stratum)), min(N.HEAT_MAX, max(0, heat)) }
end
local ownExtra = TCF.LeaderboardOwnExtra
if ownExtra then
  function TCF:LeaderboardOwnExtra()
    local x = ownExtra(self)
    if type(x) == "table" then
      local ok, dd = pcall(self.DeepdelveLeaderboard, self)
      if ok and dd and (dd[1] > 0 or dd[2] > 0 or dd[3] > 0) then x.dd = dd end
    end
    return x
  end
end

---------------------------------------------------------------- the first-time tutorial (design 7)
DD.TUTORIAL = {
  { key = "dig", text = "Click the block below your cat. Hold to keep digging." },
  { key = "ore", text = "Ore glints. Its icon flies into your pouch." },
  { key = "creak", text = "Cracked rock falls when you dig under it. Step aside when it creaks." },
  { key = "headup", text = "Head Up any time to bank. With 10 s of oil or more left you get +10%." },
}
DD.TUTORIAL_BY_KEY = {}
for _, h in ipairs(DD.TUTORIAL) do DD.TUTORIAL_BY_KEY[h.key] = h end
-- the hint a dive moment calls for (ev: an event, or nil for the dive's state), once per account.
-- -> key, text, or nil
local HINT_FOR = { go = "dig", ore = "ore", pickup = "ore", creak = "creak", lowOil = "headup", full = "headup" }
function TCF:DeepdelveTutorial(d, ev)
  if not self.db or self.db.ui and self.db.ui.ddHints == false then return nil end
  local key = ev and HINT_FOR[ev.kind]
  if not key and d and not d.done and (d.oilMax or 0) > 0 and d.oil <= d.oilMax * 0.5 and (d.t or 0) > 5 then key = "headup" end
  if not key then return nil end
  local a = self:DeepdelveAccount()
  if a.tutorial[key] then return nil end
  a.tutorial[key] = true
  return key, DD.TUTORIAL_BY_KEY[key].text
end
function TCF:DeepdelveTutorialReset() self:DeepdelveAccount().tutorial = {} end

---------------------------------------------------------------- test boosts
DD.REGALIA_BOOSTS = {
  { "dd_regalia_all", "Deepdelve: earn every Deepdelver's Regalia piece", function(self)
      local st = self:DeepdelveState()
      st.rec = max(st.rec, DD.BIOMES[DD.MC].top)
      st.firsts[DD.MC] = st.firsts[DD.MC] or PG.Day()
      st.stats.kobolds = max(st.stats.kobolds or 0, N.KOBOLD_CANDLE)
      st.heat, st.ragClears = max(st.heat or 0, N.EMBER_HEAT), max(st.ragClears or 0, N.PICK_CLEARS)
      st.strata.n = max(st.strata.n, DD.STRATA_GLOW.n)
      for _, c in ipairs(DD.CRYSTALS) do st.cab[c.key] = true end
      for _, rl in ipairs(DD.RELICS) do st.relics[rl.key] = true end
      self:DeepdelveRegaliaGrant()
    end, true },
  { "dd_regalia_kobolds", "Deepdelve: 99 kobolds bonked (one more gives the Kobold Candle)", function(self)
      local st = self:DeepdelveState()
      st.stats.kobolds = max(st.stats.kobolds or 0, N.KOBOLD_CANDLE - 1)
    end, true },
  { "dd_tutorial_again", "Deepdelve: show the first-time hints again", function(self) self:DeepdelveTutorialReset() end, true },
}
if TCF.RegisterTestBoost then
  for _, b in ipairs(DD.REGALIA_BOOSTS) do TCF.RegisterTestBoost("Deepdelve", b[1], b[2], b[3], b[4] and { all = true } or nil) end
end
