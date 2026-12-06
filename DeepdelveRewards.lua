-- TapCatForever: what a dive pays into the main game (1.8.0, milestone M4, design section 6). Every
-- payout runs inside TCF:DeepdelveBank (Deepdelve.lua, through DD.BANK_HOOKS), once a dive, in the
-- dive's own cat, through the mini-game kit (ProfGames.lua) and its caps:
--   real ore: into the cat's Bag (s.mats), 1 a block (a Mining cat: a quarter of a cycle of its own
--     vein), at most 600 blocks a day per cat; past that the ore is smelted into Glimmer at half its
--     value. Silver, Gold and Truesilver pay Trade Gold seconds instead. A non-Mining cat can have the
--     ore it can't craft with sold at once (the setting is on by default), but never ore one of the
--     account's Mining cats can use or that an open Weekly Commission asks for.
--   Trade Gold: seconds of the cat's own income (pre-Renown), ONE EarnGold through TCF:PGPay, so Renown
--     applies once; the kit's daily cap (7,200 s in full, then 25% to 10,800 s)
--   rare finds: a rare node dug in the dive, traded for the cat's own family's find of the same tier
--     (TCF:PGRareGive), 2 a day per cat; a dive that reached a rare-bearing biome without one adds pity
--   TapCoins: the first dive of the day (5) and record dives (2, 5 a day), inside the account's 40 a
--     day; the first cat on the account to reach a biome gets that biome's one-time coins
--   first reaches: each cat's own date per biome (the Records tab)
-- Nothing here pays from the drills (M7: PG.inIdle makes the kit refuse gold, finds and coins).
local ADDON, TCF = ...
local floor, min, max = math.floor, math.min, math.max

local DD, PG = TCF.DD, TCF.PG
local N = DD.N
local function num(v, d) v = tonumber(v); if not v or v ~= v or v == math.huge or v == -math.huge then return d end return v end

---------------------------------------------------------------- numbers
N.ORE_DAY = 600                                -- ore blocks into the Bag a day per cat (M8: 400 in the design; the
                                               -- sim's 30-minute day brings home about 650, so 400 smelted a third of it)
N.SMELT = 0.5                                  -- Glimmer for a block past the limit: half its value
N.GOLD_BASE, N.GOLD_BIOME, N.GOLD_BIOME_MAX = 20, 15, 135
N.GOLD_ORE, N.GOLD_ORE_MAX = 2, 120
N.GOLD_MIN_SECS = 30                           -- a dive this long pays the base and depth seconds
N.GOLD_DIG_ROWS = 20                           -- the depth seconds in full need this many rows dug below the start
N.GOLD_FULL_SECS = 90                          -- and a dive this long (less is paid in step), so waiting at a deep
                                               -- lift stop and heading up again pays less than real diving
N.COIN_FIRST, N.COIN_RECORD, N.COIN_RECORDS = 5, 2, 5
-- one-time TapCoins for the first cat on the account to reach each biome (design 6.3)
DD.BIOME_COINS = { [2] = 25, [3] = 50, [4] = 75, [5] = 100, [6] = 150, [7] = 200, [8] = 300, [9] = 400, [10] = 500 }
-- the coins biome b pays now: none for a held-back biome (DD.BiomeOpen), whose coins wait for its milestone
function DD.BiomeCoins(b)
  if not DD.BiomeOpen(b) then return nil end
  return DD.BIOME_COINS[b]
end

DD.ORE_BY_KEY = {}
for _, o in ipairs(DD.ORES) do DD.ORE_BY_KEY[o.ore] = o end
local SPOT = {}
for i, op in ipairs(TCF.FAMILIES.mining.ops) do SPOT[op[2]] = i end
DD.ORE_SPOT = SPOT

---------------------------------------------------------------- ore
-- what one banked block of material mat gives this cat
function TCF:DeepdelveOreYield(mat)
  if self:MainProf() ~= "mining" then return 1 end
  local i = SPOT[mat]
  if not i or not self.OpMatsPerCycle then return 1 end
  return max(1, floor(0.25 * (tonumber(self:OpMatsPerCycle("mining", i)) or 0)))
end

-- the "Sell ore my cat can't craft with" setting: on by default, never for a Mining cat
function TCF:DeepdelveSellsOre()
  if self:MainProf() == "mining" then return false end
  return self:DeepdelveState().sellOre ~= false
end
function TCF:DeepdelveSetSellOre(on)
  self:DeepdelveState().sellOre = on and true or false
end

-- why ore mat is kept rather than sold: "cat" (a Mining cat on the account can craft with it) or
-- "commission" (an open Weekly Commission asks for it); nil: it may be sold
function TCF:DeepdelveOreWanted(mat)
  local me = self.tradeClass or (self.db and self.db.class)
  for _, cl in ipairs(TCF.TradeClasses(self)) do
    if cl ~= me and self:MainProf(cl) == "mining" then return "cat", cl end
  end
  if self.CommissionBoard then
    local ok, list = pcall(self.CommissionBoard, self, true)
    if ok and type(list) == "table" then
      local ops = TCF.FAMILIES.mining.ops
      for _, cm in ipairs(list) do
        local part = type(cm) == "table" and not cm.claimed and type(cm.parts) == "table" and cm.parts.mining
        if type(part) == "table" and not part.done and type(part.mats) == "table" then
          for _, m in ipairs(part.mats) do
            local op = type(m) == "table" and ops[m[1]]
            if op and op[2] == mat then return "commission" end
          end
        end
      end
    end
  end
  return nil
end

-- banks a dive's ore: returns the Bag lines, the Trade Gold seconds of Silver, Gold and Truesilver, and
-- the Glimmer smelted from blocks past the day's limit
local function bankOre(self, res)
  local s = self:ProfState()
  local keys = {}
  for key, n in pairs(type(res.ore) == "table" and res.ore or {}) do
    if DD.ORE_BY_KEY[key] and num(n, 0) > 0 then keys[#keys + 1] = key end
  end
  -- the most valuable first: the day's limit keeps the best ore
  table.sort(keys, function(a, b)
    local ga, gb = DD.ORE_BY_KEY[a].glim, DD.ORE_BY_KEY[b].glim
    if ga ~= gb then return ga > gb end
    return a < b
  end)
  local bag, secs, smelt, smeltN = {}, 0, 0, 0
  for _, key in ipairs(keys) do
    local def, n = DD.ORE_BY_KEY[key], floor(num(res.ore[key], 0))
    if def.secs then
      secs = secs + def.secs * n
      bag[#bag + 1] = { key = key, ore = def, blocks = n, secs = def.secs * n }
    elseif def.mat then
      local got = floor(self:PGTake("dd", "ore", n, N.ORE_DAY, "day"))
      if got < n then
        smelt = smelt + (n - got) * (def.glim or 0) * N.SMELT
        smeltN = smeltN + (n - got)
      end
      if got > 0 then
        local amount = got * self:DeepdelveOreYield(def.mat) * (def.matN or 1)
        s.mats[def.mat] = (s.mats[def.mat] or 0) + amount
        bag[#bag + 1] = { key = key, ore = def, mat = def.mat, blocks = got, n = amount }
      end
    end
  end
  -- ore the cat can't craft with, sold at once (the Bag's plain sale)
  if self:DeepdelveSellsOre() then
    for _, e in ipairs(bag) do
      if e.mat then
        local why = self:DeepdelveOreWanted(e.mat)
        if why then e.kept = why
        else
          e.gold = self:SellMat(e.mat, e.n) or 0
          e.sold = e.n
        end
      end
    end
  end
  if self.MarkDirty then self:MarkDirty() end
  return bag, secs, floor(smelt), smeltN
end

---------------------------------------------------------------- Trade Gold
-- the seconds of income a dive earns (before the daily cap): design 6.5
-- the rows the cat dug down this dive, below where it started (a lift stop's own rows are free)
function DD.DugRows(res)
  if res.startRow == nil then return math.huge end   -- (an older result without a start: all of it)
  return max(0, num(res.deep, 0) - num(res.startRow, 0))
end
function DD.GoldSeconds(res, valuable)
  local secs = 0
  local runSecs = num(res.runSecs, 0)
  if runSecs >= N.GOLD_MIN_SECS then
    -- the depth part follows the rows dug and the time spent: full from N.GOLD_DIG_ROWS rows and N.GOLD_FULL_SECS
    local share = min(1, DD.DugRows(res) / N.GOLD_DIG_ROWS) * min(1, runSecs / N.GOLD_FULL_SECS)
    local depth = min(N.GOLD_BIOME_MAX, N.GOLD_BIOME * floor(num(res.biome, 1))) * share
    secs = (N.GOLD_BASE + depth) * num(res.koFactor, 1)
  end
  return secs + min(N.GOLD_ORE_MAX, N.GOLD_ORE * floor(num(res.oreBlocks, 0))) + num(valuable, 0)
end

---------------------------------------------------------------- the bank hook
-- the Fishing Hook's fish, inside the account's day (N.HOOK_FISH_DAY); a fish past it (the day was
-- used up while the cat dived) pays its cast's Glimmer instead. Returns the fish banked and that Glimmer
local fishBiome = {}
for b, key in ipairs(DD.HOOK_FISH) do if not fishBiome[key] then fishBiome[key] = b end end
local function bankFish(self, st, s, res)
  local got, glim = {}, 0
  local keys = {}
  for key, n in pairs(type(res.fish) == "table" and res.fish or {}) do
    if type(key) == "string" and TCF.MAT_BY_KEY[key] and num(n, 0) >= 1 then keys[#keys + 1] = key end
  end
  table.sort(keys)
  for _, key in ipairs(keys) do
    local n = floor(num(res.fish[key], 0))
    local take = self:PGTake("dd", "hookFish", n, N.HOOK_FISH_DAY, "day", "account")
    if take > 0 then
      s.mats[key] = (s.mats[key] or 0) + take
      got[key] = take
    end
    if n > take then glim = glim + (n - take) * N.HOOK_GLIM * DD.BiomeValue(fishBiome[key] or 1) end
  end
  if glim > 0 then st.glim, st.runGlim, st.lifeGlim = st.glim + glim, st.runGlim + glim, st.lifeGlim + glim end
  return got, glim
end

local function coinLine(self, b, coins)
  if self.tradeQuiet or not self.Print then return end
  local bio = DD.BIOMES[b]
  if coins and coins > 0 then
    self:Print(string.format("Deepdelve: your cat reached %s, the first cat on your account to get this deep. +%d TapCoins.", DD.BiomeInText(bio), coins), true)
  else
    self:Print(string.format("Deepdelve: your cat reached %s for the first time.", DD.BiomeInText(bio)), true)
  end
end

table.insert(DD.BANK_HOOKS, function(self, st, res, report, recBefore)
  local runSecs = num(res.runSecs, 0)
  local s = self:ProfState()
  -- real ore, and the smelter past the day's limit
  local bag, valuable, smelt, smeltN = bankOre(self, res)
  report.bag, report.smelt, report.smeltN = bag, smelt, smeltN
  if smelt > 0 then st.glim, st.runGlim, st.lifeGlim = st.glim + smelt, st.runGlim + smelt, st.lifeGlim + smelt end
  -- fish from the Fishing Hook
  report.fish, report.fishGlim = bankFish(self, st, s, res)
  -- Trade Gold in seconds of the cat's own income (Renown once, inside EarnGold)
  local secs = DD.GoldSeconds(res, valuable)
  report.goldSecs = secs
  report.gold, report.paidSecs = self:PGPay("dd", secs)
  report.payLeft = select(2, self:PGPayLeft("dd"))
  -- rare finds: the cat's own family's find of each node's tier, inside the day's 2
  report.finds, report.findsLost = {}, 0
  local found = type(res.finds) == "table" and res.finds or {}
  for _, key in ipairs(found) do
    local r = self:PGRareGive("dd", key)
    if r then report.finds[#report.finds + 1] = r else report.findsLost = report.findsLost + 1 end
  end
  -- pity needs a real dive: as long as the one that pays Trade Gold, and (from a lift stop) at least one row dug,
  -- so a start, Head Up, start loop at a lift stop adds none
  local dugDown = DD.DugRows(res) > 0
  if #found == 0 and floor(num(res.biome, 1)) >= N.RARE_BIOME and runSecs >= N.GOLD_MIN_SECS and dugDown
    and not PG.inIdle and self:PGRareLeft("dd") > 0 then
    st.pg.pity = st.pg.pity + 1
  end
  report.pity, report.pityAt = self:PGPity("dd")
  -- TapCoins: the day's first dive, record dives (all-time record, so a Deep Strata climb pays none)
  local coins = 0
  if runSecs >= N.GOLD_MIN_SECS and not PG.inIdle and self:PGTake("dd", "firstBank", 1, 1, "day", "account") >= 1 then
    coins = coins + self:PGCoins("dd", N.COIN_FIRST)
    report.firstBank = true
  end
  if num(res.deep, 0) > num(recBefore, 0) and not PG.inIdle
    and self:PGTake("dd", "recCoins", 1, N.COIN_RECORDS, "day", "account") >= 1 then
    coins = coins + self:PGCoins("dd", N.COIN_RECORD)
  end
  report.coins = coins
  -- first reaches: the cat's own card, and the account's one-time coins
  local a = self:DeepdelveAccount()
  report.firsts, report.firstCoins = {}, 0
  for b = 1, min(#DD.BIOMES, floor(num(res.biome, 1))) do
    local newCat = not st.firsts[b]
    if newCat then
      st.firsts[b] = PG.Day()
      report.firsts[#report.firsts + 1] = b
    end
    local c = DD.BiomeCoins(b)
    local paid = 0
    if c and not a.biomeFirst[b] and not PG.inIdle then
      a.biomeFirst[b] = true
      if self.AddCoins then self:AddCoins(c) end
      paid = c
      report.firstCoins = report.firstCoins + c
    end
    if b > 1 and (newCat or paid > 0) then coinLine(self, b, paid) end
  end
  -- the speed-run line: the fastest dive from the surface to Uldaman (Dive.uldT, DeepdelveKit.lua)
  local uld = num(res.uldT, 0)
  if uld > 0 and not PG.inIdle then
    local best = num(st.uldBest, 0)
    if best <= 0 or uld < best then
      st.uldBest = uld
      report.uldBest = uld
    end
  end
  report.used = res.used
  self:DeepdelveNewTools()
end)

---------------------------------------------------------------- chests (per account, a week)
-- a chest from Deepdelve (the caches of M6 and the like): 2 bigger chests a week per account, then
-- a Pouch instead; 5 Pouches a week (paid as Darkmoon Faire Prize Tickets once the Faire is in, through
-- the kit), then a little Trade Gold instead, outside the day's cap as cache gold is.
-- -> "chest" | "pouch" | "gold", the gold paid, and for a Pouch paid as Prize Tickets the tickets that
-- went into the Ticket Jar and the TapCoins a full Jar paid instead
N.POUCH_GOLD = 150                             -- seconds of the cat's own income for a Pouch past the week's 5
function TCF:DeepdelveChest(chestKey, source)
  if PG.inIdle then return nil, 0 end
  local got, tickets, jarCoins = self:PGChestDrop("dd", chestKey or "pouch", source or "Deepdelve")
  if got then return got, 0, tickets, jarCoins end
  local gold = self:PGPay("dd", N.POUCH_GOLD, { uncapped = true })
  return "gold", gold
end

---------------------------------------------------------------- today's limits (the Records tab)
function TCF:DeepdelveToday()
  local full, hard = self:PGPayLeft("dd")
  local pity, target = self:PGPity("dd")
  return {
    goldUsed = self:PGUsed("dd", "sec", "day"), goldFullLeft = full, goldLeft = hard,
    ore = self:PGUsed("dd", "ore", "day"), oreCap = N.ORE_DAY,
    rareLeft = self:PGRareLeft("dd"), pity = pity, pityAt = target,
    coinsLeft = self:PGCoinsLeft("dd"), coinsCap = (DD.GAME.coins or {}).day or 0,
    recCoins = self:PGUsed("dd", "recCoins", "day", "account"), recCoinsCap = N.COIN_RECORDS,
    firstBank = self:PGUsed("dd", "firstBank", "day", "account") >= 1,
    fish = self:PGUsed("dd", "hookFish", "day", "account"), fishCap = N.HOOK_FISH_DAY,
    resetIn = PG.DayResetIn(),
  }
end

---------------------------------------------------------------- test boosts
local function running() local d = TCF.ddDive; return (d and not d.done) and d or nil end
DD.REWARD_BOOSTS = {
  { "dd_kit_fill", "Dive Kit: 20 of every supply in the Bag", function(self)
      local s = self:ProfState()
      local function add(k, n) if TCF.MAT_BY_KEY[k] then s.mats[k] = (s.mats[k] or 0) + n end end
      add("ghostshroom", 20); add("blackmouth", 20); add("b_heavyrunecloth", 20); add("b_linen", 20)
      add("d_cod", 20); add("d_stew", 20); add("p_fort", 20); add("p_titans", 5)
    end, true },
  { "dd_rewards_day", "Deepdelve: reset today's limits (gold, ore, finds, fish, TapCoins)", function(self)
      local st, a = self:DeepdelveState(), self:DeepdelveAccount()
      st.pg.day, st.pg.d, a.pg.day, a.pg.d = nil, {}, nil, {}
      -- (and the kit's counters every game shares: the TapCoin cap, the reputation cap)
      if PG.SharedPG then local k = PG.SharedPG(self); k.day, k.d = nil, {} end
      if PG.CatSharedPG then local k = PG.CatSharedPG(self); k.day, k.d = nil, {} end
    end, true },
  { "dd_pity", "Deepdelve: rare node due on the next dive", function(self)
      local st = self:DeepdelveState()
      local _, target = self:PGPity("dd")
      st.pg.pity = max(0, target - 1)
    end, true },
  { "dd_biomes_fresh", "Deepdelve: forget the account's first reaches", function(self)
      local a, st = self:DeepdelveAccount(), self:DeepdelveState()
      a.biomeFirst, st.firsts = {}, {}
    end },
  { "dd_rare_node", "Dive: a rare node next to the cat", function(self)
      local d = running()
      if not d then return false end
      local nd = DD.RARE_NODES[1]
      for _, x in ipairs(DD.RARE_NODES) do if d:Biome() >= x.from then nd = x end end
      local r, c = d.cat.r + 1, d.cat.c
      if c < 1 then c = 1 end
      d:SetCell(r, c, nd.id)
      d.wver = d.wver + 1
    end },
  { "dd_bombs", "Dive: 5 more bombs", function(self)
      local d = running()
      if not d then return false end
      d.bombs = d.bombs + 5
    end, true },
}
if TCF.RegisterTestBoost then
  for _, b in ipairs(DD.REWARD_BOOSTS) do TCF.RegisterTestBoost("Deepdelve", b[1], b[2], b[3], b[4] and { all = true } or nil) end
end
