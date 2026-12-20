-- TapCatForever: the Fargodeep Claim and the economy (1.9.0, milestone M4, design 7.3, 7.4 and 8). Frame-free.
--   Selling (the Bag's Mine section, UI_MineBag.lua): a good sells for seconds of the selling cat's own income
--     (TCF:GatherIncome, before Renown; MN.SELL_FLOOR for a cat with none yet), paid through one TCF:EarnGold,
--     so Renown counts once. (v2) Deeper layers' goods sell for more (MN.LayerPrice), however easily the pick
--     breaks them; a layer deeper than the account's pick is made for waits for its pick (MN.SellCapLayer). Bars and goods are worth 1.25 times what went into them. "Keep N" on a row sells
--     everything but N; "Sell leftovers" sells what nothing in the game asks for now (TCF:MineAsked: the camp,
--     decor not made yet, quests, Commissions, work orders and one craft of each recipe and dish).
--   Delivery quests (Quests.lua's TCF.QUEST_DELIVERY): daily Stonemason's Order, Kiln Day, Furnace Shift and
--     Deep Haul, and the weekly Claim Foreman. Progress is what the cat you play holds; claiming takes the
--     goods. Each is offered only once the account has the station or the layer (TCF.QUEST_COUNTER_OPEN).
--   Weekly Commissions (Commissions.lua): an optional Building materials part for one more Seal and a quarter
--     more TapCoins, like the provisions crate.
--   Guild work orders (ProfDepth.lua): mine goods for each guild.
--   TapCoins: only the first time the account reaches layers 2 to 9 (Mine.lua) and the quests and Commission
--     part above. Nothing per block, ore or sale.
--   The Leaderboard's two mine numbers (Leaderboard.lua) and one achievement per layer.
-- Nothing here creates db.mine: an account that never opened the mine reads as having no camp.
local ADDON, TCF = ...
local MN = TCF.MINE
local floor, min, max, ceil, random = math.floor, math.min, math.max, math.ceil, math.random

---------------------------------------------------------------- the account's mine, read only
local function mineSv(self)
  local sv = self.db and self.db.mine
  return type(sv) == "table" and sv or nil
end
local function campLv(self, key)
  local sv = mineSv(self)
  return sv and MN.CampLevel(sv, key) or 0
end
-- the deepest layer the account has reached (0: never dug)
local function deepest(self)
  local sv = mineSv(self)
  if not sv then return 0 end
  local st = type(sv.stats) == "table" and sv.stats or {}
  if (tonumber(st.blocks) or 0) <= 0 and (tonumber(st.deepest) or -1) < 0 then return 0 end
  local L = 1
  if type(sv.reached) == "table" then
    for k, v in pairs(sv.reached) do
      if v == true and type(k) == "number" and k > L and MN.Layer(k) then L = k end
    end
  end
  return L
end
TCF.MineDeepestLayer = function(self) return deepest(self or TCF) end
-- (v2, step 5) the deepest layer whose goods the claim foreman, the Commission part, Deep Haul, Furnace Shift and
-- the work orders ask for: the deepest reached, but no further than the layer under the pick's home (a layer peeked
-- at with an early pick is not asked for until its pick is near). (Final review) That holds for every layer, the
-- named ones too: a Miner's Pick held down into the Molten Core was asked for 60 Core Stone at about a minute a block.
local function askLayer(self)
  local L = deepest(self)
  if L <= 1 then return L end
  local home = (MN.PickOf(mineSv(self))).home
  return min(L, home + 1)
end
TCF.MineAskLayer = function(self) return askLayer(self or TCF) end
-- the bars by tier: the Smelter level that makes them and the layer whose ore they need
MN.BAR_TIERS = {
  { key = "mn_bar_copper", smelter = 1, layer = 1, scale = 1.5 },
  { key = "mn_bar_tin", smelter = 1, layer = 2, scale = 1.5 },
  { key = "mn_bar_bronze", smelter = 1, layer = 2, scale = 1 },
  { key = "mn_bar_silver", smelter = 2, layer = 3, scale = 0.5 },
  { key = "mn_bar_iron", smelter = 2, layer = 4, scale = 1 },
  { key = "mn_bar_steel", smelter = 2, layer = 4, scale = 1 },
  { key = "mn_bar_gold", smelter = 2, layer = 4, scale = 0.5 },
  { key = "mn_bar_mithril", smelter = 2, layer = 5, scale = 1 },
  { key = "mn_bar_truesilver", smelter = 2, layer = 5, scale = 0.5 },
  { key = "mn_bar_thorium", smelter = 3, layer = 6, scale = 1 },
  { key = "mn_bar_sulfuron", smelter = 3, layer = 8, scale = 1 },
  { key = "mn_bar_elementium", smelter = 3, layer = 9, scale = 1 },
}
-- the bars the account is asked for: those its Smelter makes from the layers asked for (askLayer), lowest tier
-- first (a reused list)
local BARS = {}
local function barsReached(self)
  local sm, L, n = campLv(self, "smelter"), askLayer(self), 0
  for _, b in ipairs(MN.BAR_TIERS) do
    if sm >= b.smelter and L >= b.layer then n = n + 1; BARS[n] = b end
  end
  for i = n + 1, #BARS do BARS[i] = nil end
  return BARS, n
end
TCF.MineBarsReached = function(self) local list, n = barsReached(self or TCF); local out = {}; for i = 1, n do out[i] = list[i].key end; return out end
local function tidy(n)
  if n < 20 then return max(1, floor(n + 0.5)) end
  return floor(n / 5 + 0.5) * 5
end
local function matName(key, n) return MN.MatName and MN.MatName(key, n) or key end
local function have(self, key) return floor(tonumber(self:ProfState().mats[key]) or 0) end

---------------------------------------------------------------- selling (design 7.3)
MN.SELL_FLOOR = 2       -- Trade Gold a second: a cat with no income yet still gets something for its goods
MN.SELL_MULT = 1.25     -- bars and goods: 1.25 times what went into them
MN.KEEP_DEFAULT = { mn_dirt = 20 }   -- Sell leftovers keeps a little Dirt for Fill with Dirt unless a row says otherwise
-- (v2, the developer's selling choice, notes/1.9.0/approved_v2.md: "Deeper pays more", option (b) in
-- notes/1.9.0/mine.md) a dug good sells for its secs (MineData.lua) times its layer's price (MN.GOOD_LAYER: the layer
-- where it is most common). However easily a pick breaks a layer, its goods keep this price: old layers never sell for
-- less. Every named layer sells for more than the one above. The rules, measured with tools/mine_sim.py --layers (15 active
-- minutes a layer, bot seeds 1 to 3, no upgrades, every upgrade (with the Assay Office's ore sight the account can have
-- then) and every upgrade with full Mastery and 20 Forge Stars, ore smelted into bars first):
--   - the Shadowforge Pick at home (Blackrock Depths) pays about 1 x the cat's income per active second: 0.66 with no
--     upgrades, 1.05 with every upgrade, 1.30 with full Mastery and stars (MN.SELL_LAYER[7], up from 1.6);
--   - nothing anywhere pays more than by-hand gathering clicks from about day 5 (about 8.4 x income): a layer a later
--     pick breaks in one swing digs about 110 to 125 blocks a minute, and with the Assay Office's ore sight the bot digs
--     over to the ore it shows, so the richest 15-minute runs pay about 2.1 times the layer's price. The most measured is
--     8.14 (a Warrior, the Mining family's 10% faster swings, every upgrade, full Mastery, stars and ore sight, in Deep 14
--     broken in one swing, 12 bot seeds; a Mage 7.82 on 6), which caps every price at MN.SELL_DEEP_MAX = 3.8;
--   - each pick's home pays at least as much as any layer above it that still takes two swings or more, for the first
--     seven picks (the Magmaforged Pick x1.05 to x1.14 the best layer above, mean of the seeds).
-- Why the Deeps cannot rise about 1.3 times a Deep (in line with the rock) for ever: every layer becomes a one-swing
-- layer for some later pick, where it pays up to about 2.1 times its price, so no price can pass about 3.9 without that
-- layer passing the ceiling. And a pick at home digs only about a quarter to a third of the blocks a minute it digs a
-- few layers up, so home first would need each layer's price about 1.3 to 1.6 times the one above for ever. So the price
-- rises with the rock where it can: Blackrock Depths 3.35 (the Shadowforge Pick's "about 1 x"), the Magma Halls 3.65 (so
-- the Magmaforged Pick's home stays first), the Molten Core 3.7, then each Deep closes a quarter of what is left to
-- MN.SELL_DEEP_MAX (3.725 at Deep 1, 3.776 at Deep 5, 3.794 at Deep 10, 3.80 to two places from Deep 11). A Deep never
-- sells for less than the one above and never past the ceiling; from the Core Splitter on, home pays less than a layer a
-- few swings up. Keeping the ceiling over home first is this build's pick, and the developer's OK on it is still open
-- (notes/1.9.0/mine.md, "The developer's selling and waits choices").
MN.SELL_LAYER = { 0.0403, 0.104, 0.188, 0.263, 0.541, 0.629, 3.35, 3.65, 3.7 }
MN.SELL_DEEP_MAX, MN.SELL_DEEP_CLOSE = 3.8, 0.25
function MN.LayerPrice(L)
  L = floor(tonumber(L) or 1)
  local n = #MN.SELL_LAYER
  if L ~= L or L < 1 then return MN.SELL_LAYER[1] end
  if L <= n then return MN.SELL_LAYER[L] end
  local k = min(L - n, MN.DEEP_MAX)
  return MN.SELL_DEEP_MAX - (MN.SELL_DEEP_MAX - MN.SELL_LAYER[n]) * (1 - MN.SELL_DEEP_CLOSE) ^ k
end
-- (v2 review) a good from a layer the account's pick is not yet made for sells at the price of the deepest
-- layer it is: the pick's home and MN.SELL_AHEAD layer below it (the layer it digs for the next pick, the
-- same reach as the layer TapCoins, MN.LayerCoinsPick). Its full price comes the moment that pick is made, so
-- a shaft sunk with an early pick pays no more per swing than the layers the pick was made for, however deep
-- it goes. Old layers keep their full price with every pick.
MN.SELL_AHEAD = 1
function MN.SellCapLayer(pickIndex)
  local p = MN.Pick(floor(tonumber(pickIndex) or 1)) or MN.PICKS[1]
  return p.home + MN.SELL_AHEAD
end
local SECS, SECS_N = {}, 0   -- [cap layer, 0 for none] -> { good -> seconds } (started again past 64 caps)
local secsOf
local function recipeSecs(r, depth, cap, cache)
  local s = 0
  for k, n in pairs(r.ins) do s = s + secsOf(k, depth + 1, cap, cache) * n end
  return s * MN.SELL_MULT / r.n
end
secsOf = function(key, depth, cap, cache)
  local v = cache[key]
  if v then return v end
  local m = MN.MAT[key]
  if not m then return 0 end
  if m.secs then
    local L = MN.GoodLayer(key) or 1
    if cap > 0 and L > cap then L = cap end
    cache[key] = m.secs * MN.LayerPrice(L)
    return cache[key]
  end
  if depth > 8 then return 0 end
  local best
  for _, r in ipairs(MN.REFINE or {}) do
    if r.out == key then
      local s = recipeSecs(r, depth, cap, cache)
      if not best or s < best then best = s end
    end
  end
  -- (v2, step 5) a Deep's bar: from its own ore
  if not best and MN.RefineFor then
    local r = MN.RefineFor(key)
    if r then best = recipeSecs(r, depth, cap, cache) end
  end
  cache[key] = best or 0
  return cache[key]
end
-- seconds of income one of a good sells for (dug goods at their layer's price, bars and goods from their
-- cheapest recipe). With pickIndex: what it sells for while the account digs with that pick (a layer
-- deeper than MN.SellCapLayer sells at that layer's price); without: its full price.
function MN.SellSecs(key, pickIndex)
  local cap = pickIndex and MN.SellCapLayer(pickIndex) or 0
  local cache = SECS[cap]
  if not cache then
    if SECS_N >= 64 then SECS, SECS_N = {}, 0 end
    cache = {}; SECS[cap] = cache; SECS_N = SECS_N + 1
  end
  return secsOf(key, 0, cap, cache)
end
-- (v2 review) the first pick that sells good key at its full price (nil: every pick does)
function MN.SellFullPick(key)
  local full = MN.SellSecs(key)
  if MN.SellSecs(key, 1) >= full then return nil end
  for i = 2, MN.NAMED_PICKS do
    if MN.SellSecs(key, i) >= full then return i, MN.PICKS[i] end
  end
  -- (v2, step 5) a Deep's good: the pick made for the layer above it (its home and the layer under it pay in full)
  local L = MN.GoodLayer(key)
  if not L then
    local k = MN.DeepOf(key)
    L = k and (MN.NAMED + k)
  end
  if L then
    local i = (MN.PickFor(max(1, L - MN.SELL_AHEAD)))
    for j = i, min(MN.PICK_MAX, i + 2) do
      if MN.SellSecs(key, j) >= full then return j, MN.Pick(j) end
    end
  end
  return nil
end

---------------------------------------------------------------- (v2) deeper layers sell for more
-- each dug good's layer: where it is most common (a rock's drop by its share of the layer's rock, ore, seams
-- and gems by their share of cells, the ore's stone, the extras by their chance; the shallower layer on a tie)
MN.GOOD_LAYER = {}
MN.GOOD_SCORE = {}
do
  local score = {}
  local function add(key, L, x)
    if not key or x <= 0 then return end
    local t = score[key]
    if not t then t = {}; score[key] = t end
    t[L] = (t[L] or 0) + x
  end
  for L, lay in ipairs(MN.LAYERS) do
    local total = 0
    for _, e in ipairs(lay.rock) do total = total + e[2] end
    for _, e in ipairs(lay.rock) do
      local d = MN.BLOCKS[MN.B[e[1]]]
      local share = e[2] / total
      if d.drop then add(d.drop[1], L, share * d.drop[2]) end
      if d.drop2 then add(d.drop2[1], L, share * d.drop2[2]) end
      if d.extra then add(d.extra[1], L, share * d.extra[2]) end
      if d.worm then add("mn_worm", L, share * 0.1) end
    end
    for _, e in ipairs(lay.ores) do
      local d = MN.BLOCKS[MN.B[e[1]]]
      add(d.drop[1], L, e[2])
      add(lay.stone, L, e[2] * MN.ORE_STONE)
    end
    for _, e in ipairs(lay.seams) do add(MN.BLOCKS[MN.B[e[1]]].drop[1], L, e[2]) end
    local gsum = 0
    for _, e in ipairs(lay.gems) do gsum = gsum + e[2] end
    for _, e in ipairs(lay.gems) do add(MN.BLOCKS[MN.B[e[1]]].drop[1], L, lay.gemRate * e[2] / gsum) end
  end
  for key, t in pairs(score) do
    local best, bL = -1, nil
    for L = 1, #MN.LAYERS do
      if t[L] and t[L] > best + 1e-12 then best, bL = t[L], L end
    end
    MN.GOOD_LAYER[key] = bL
    MN.GOOD_SCORE[key] = t   -- (1.9.1) each layer's share, for Gilly's "dug in" lines (MineGilly.lua)
  end
  -- (v2, step 5) each theme's gem: its first Deep
  for t, T in ipairs(MN.DEEP_THEMES) do MN.GOOD_LAYER[T.gem] = MN.NAMED + t end
  -- (v2, step 7) an Old Curio (a curio the Claim Journal has already) turns up in every layer alike: the Topsoil's price
  MN.GOOD_LAYER.mn_oldcurio = 1
end
-- a dug good's layer (a Deep's own goods: their Deep)
function MN.GoodLayer(key)
  local L = MN.GOOD_LAYER[key]
  if L then return L end
  local k, kind = MN.DeepOf(key)
  if k and kind ~= "bar" then return MN.NAMED + k end
  return nil
end
-- Trade Gold a second the cat you play earns, before Renown, never under the floor
function TCF:MineSellIncome()
  local g = tonumber(self:GatherIncome()) or 0
  if g ~= g then g = 0 end
  return max(MN.SELL_FLOOR, g)
end
-- what n of a good sells for before Renown (EarnGold adds Renown once)
function TCF:MineSellValue(key, n) return MN.SellSecs(key, self:MineSellPick()) * (n or 1) * self:MineSellIncome() end
-- (v2 review) the account's pick, for the sale price (the Old Kobold Pick with no mine yet)
function TCF:MineSellPick()
  local sv = mineSv(self)
  local p = sv and type(sv.up) == "table" and tonumber(sv.up.pick)
  if not p or p ~= p then return 1 end
  return max(1, min(MN.PICK_MAX, floor(p)))
end
-- what TCF:EarnGold multiplies a sale by for the cat you play: Renown, the Monument and the Hall of Renown's
-- Prosperity (for the sale card's "about X Trade Gold"). (1.9.1) Not the town bonus: the mine's own sales leave it out.
function TCF:MineSellMult()
  local s = self:ProfState()
  local m = 1 + 0.02 * (tonumber(s.renown) or 0)
  if self.MonumentMult then m = m * self:MonumentMult() end
  if self.HallGoldMult then m = m * self:HallGoldMult() end
  return m
end

-- the account's "Keep N" per good (db.mine.keep), repaired as it is read
function TCF:MineKeep(key)
  local sv = mineSv(self)
  local k = sv and type(sv.keep) == "table" and tonumber(sv.keep[key])
  if not k or k ~= k or k < 0 then return nil end
  return floor(min(k, 1e9))
end
function TCF:MineSetKeep(key, n)
  if not MN.MAT[key] then return false end
  -- (a Deep's good keeps its Keep like any other)
  local sv = self:MineState()
  if type(sv.keep) ~= "table" then sv.keep = {} end
  n = tonumber(n)
  sv.keep[key] = (n and n == n and n > 0) and floor(min(n, 1e9)) or nil
  return true
end

-- What the game asks for now, of each mine good (key -> n, a reused table): the rest of every camp build and
-- pick not done yet and of each upgrade line's next rank, each decor piece the camp has none of yet (or has
-- started), open delivery quests, this week's Building materials parts and this cat's work orders. Goods
-- that make what is asked are asked for too, as far as this cat doesn't hold the product (Bronze Bars
-- asked: their Copper and Tin Bars, then that ore). Last, one craft's worth for each profession recipe and
-- dish that takes mine goods (MN.RecipeAsks), without the goods that make them.
local ASKED, DEEPBARS = {}, {}
local function ask(key, n) if n > 0 and MN.MAT[key] then ASKED[key] = (ASKED[key] or 0) + n end end
-- (v2, step 5) a Deep is done once the account's pick is past the pick made for the Deep under it: nothing asks for
-- its goods any more, so Sell leftovers clears them (the Bag folds it as done). (v2, step 6) And the pick made for it
-- has its three Forge Stars: they take that Deep's stone and bars.
function MN.DeepFinished(sv, k)
  local _, cur = MN.PickOf(sv)
  if cur < MN.NAMED_PICKS + k + 1 then return false end
  return not MN.Stars or MN.Stars(sv, MN.NAMED_PICKS + k) >= MN.STARS_PER_PICK
end
local CHAIN
-- goods only ever made on purpose at the camp, for decor and Potting Soil: never sold as leftovers
MN.NEVER_LEFTOVER = { mn_soil = true, mn_mortar = true, mn_tile = true }
-- the mine goods one craft of each profession recipe (TCF.RECIPES) and dish (TCF.COOK_RECIPES) takes,
-- added up (key -> n; worked out once, the recipes never change while playing)
local RECIPE_ASKS
function MN.RecipeAsks()
  if RECIPE_ASKS then return RECIPE_ASKS end
  RECIPE_ASKS = {}
  local function add(key, n)
    if MN.MAT[key] and (tonumber(n) or 0) > 0 then RECIPE_ASKS[key] = (RECIPE_ASKS[key] or 0) + n end
  end
  for _, list in pairs(TCF.RECIPES or {}) do
    for _, r in ipairs(type(list) == "table" and list or {}) do
      for k, n in pairs(type(r) == "table" and type(r.mats) == "table" and r.mats or {}) do add(k, n) end
    end
  end
  for _, r in ipairs(TCF.COOK_RECIPES or {}) do
    for _, k in ipairs(type(r[4]) == "table" and r[4] or {}) do add(k, 1) end
  end
  return RECIPE_ASKS
end
local function paidAny(sv, pkey)
  local p = type(sv.paid) == "table" and sv.paid[pkey]
  if type(p) ~= "table" then return false end
  for _, n in pairs(p) do if (tonumber(n) or 0) > 0 then return true end end
  return false
end
function TCF:MineAsked()
  for k in pairs(ASKED) do ASKED[k] = nil end
  local sv = mineSv(self)
  if sv then
    for pkey, def in pairs(MN.PROJECTS or {}) do
      local k = def.kind
      local _, why = MN.Project(sv, pkey)
      local want
      if k == "build" or k == "pick" then want = true
      elseif k == "upgrade" then want = MN.RankOf(sv, def.up.key) + 1 == def.rank
      elseif k == "decor" then
        -- a piece the camp has none of yet, or one started: unless its blueprint is still in a chest
        local d = def.decor
        local bp = not d.bp or (type(sv.bp) == "table" and sv.bp[d.bp])
        want = (MN.DecorOwned(sv, d.key) <= 0 and bp) or paidAny(sv, pkey)
      end
      if want and why ~= "done" then
        for mat, n in pairs(MN.ProjectCost(sv, def) or {}) do ask(mat, n - MN.Paid(sv, pkey, mat)) end
      end
    end
    -- (v2, step 5) the next two Deep picks (MN.PROJECTS keeps only the fixed projects): the next one's bars and gems,
    -- and the stone the one after it takes, so the stone of the Deep you dig in now is kept for it
    local _, cur = MN.PickOf(sv)
    for i = max(cur + 1, MN.NAMED_PICKS + 1), cur + 2 do
      local def = MN.PROJECTS["p:" .. i]
      if def then
        for mat, n in pairs(def.cost) do ask(mat, n - MN.Paid(sv, def.pkey, mat)) end
      end
    end
    -- (v2, step 6) once the Deep Anvil stands, the next Forge Star of every retired pick (their home layer's stone and bars)
    if MN.StarDef and MN.CampLevel(sv, "anvil") >= 1 then
      for i = 1, cur - 1 do
        local j = MN.Stars(sv, i) + 1
        local def = j <= MN.STARS_PER_PICK and MN.StarDef(i, j)
        if def then
          for mat, n in pairs(def.cost) do ask(mat, n - MN.Paid(sv, def.pkey, mat)) end
        end
      end
    end
  end
  local q = self.db.quests
  for _, list in ipairs({ type(q) == "table" and q.daily or {}, type(q) == "table" and q.weekly or {} }) do
    for _, quest in ipairs(list) do
      if type(quest) == "table" and not quest.claimed and type(quest.deliver) == "table" then
        for _, line in ipairs(quest.deliver) do ask(line[1], tonumber(line[2]) or 0) end
      end
    end
  end
  local cs = type(self.db.commissions) == "table" and self.db.commissions
  for _, cm in ipairs(cs and type(cs.list) == "table" and cs.list or {}) do
    if type(cm) == "table" and not cm.claimed and type(cm.build) == "table" and not cm.build.done then
      for _, line in ipairs(cm.build.mats or {}) do ask(line[1], tonumber(line[2]) or 0) end
    end
  end
  local s = self:ProfState()
  local d = type(s.depth) == "table" and s.depth
  for _, list in pairs(d and type(d.orders) == "table" and d.orders or {}) do
    for _, o in ipairs(type(list) == "table" and list or {}) do
      if type(o) == "table" and o.kind == "mat" then ask(o.key, (tonumber(o.n) or 0) - (tonumber(o.got) or 0)) end
    end
  end
  -- what makes the products asked for: each product from its first recipe, the last-made ones first
  if not CHAIN then
    CHAIN = {}
    local first = {}
    for _, r in ipairs(MN.REFINE) do if not first[r.out] then first[r.out] = r end end
    for i = #MN.REFINE, 1, -1 do
      local r = MN.REFINE[i]
      if first[r.out] == r then CHAIN[#CHAIN + 1] = r end
    end
  end
  local mats = s.mats
  for _, r in ipairs(CHAIN) do
    local short = (ASKED[r.out] or 0) - floor(tonumber(mats[r.out]) or 0)
    if short > 0 then
      local batches = ceil(short / r.n)
      for k, n in pairs(r.ins) do ask(k, n * batches) end
    end
  end
  -- (v2, step 5) a Deep's bars asked for: their ore
  local nb = 0
  for k in pairs(ASKED) do
    local dk, kind = MN.DeepOf(k)
    if dk and kind == "bar" then nb = nb + 1; DEEPBARS[nb] = k end
  end
  for j = 1, nb do
    local k = DEEPBARS[j]
    DEEPBARS[j] = nil
    local short = ASKED[k] - floor(tonumber(mats[k]) or 0)
    if short > 0 then ask(MN.DeepMatKey((MN.DeepOf(k)), "ore"), short) end
  end
  for k, n in pairs(MN.RecipeAsks()) do ask(k, n) end
  return ASKED
end

-- how many of a good "Sell leftovers" sells from this cat's Bag now (lamps are never leftovers: they light
-- your tunnels; nor are the goods made only on purpose, MN.NEVER_LEFTOVER; (v2 review) nor a good whose full
-- price waits for a better pick: it stays until that pick is made)
function TCF:MineLeftover(key, asked)
  local m = MN.MAT[key]
  if not m or m.lamp or MN.NEVER_LEFTOVER[key] then return 0 end
  if MN.SellSecs(key, self:MineSellPick()) < MN.SellSecs(key) then return 0 end
  asked = asked or self:MineAsked()
  local keep = self:MineKeep(key) or MN.KEEP_DEFAULT[key] or 0
  return max(0, have(self, key) - max(keep, asked[key] or 0))
end

-- sells amounts (key -> n) from this cat's Bag through one EarnGold. -> Trade Gold earned, goods sold
local SELL = {}
local function sell(self, amounts)
  local s = self:ProfState()
  local total, count = 0, 0
  for key, n in pairs(amounts) do
    n = min(floor(tonumber(n) or 0), floor(tonumber(s.mats[key]) or 0))
    if n > 0 and MN.MAT[key] then
      total = total + self:MineSellValue(key, n)
      count = count + n
      s.mats[key] = s.mats[key] - n
    end
  end
  if count <= 0 then return 0, 0 end
  -- (1.9.1, M6) the town bonus is left out of the mine's own sales (TCF:EarnGold reads self.mineSale), so it never
  -- feeds itself: Renown, the Monument and the Hall of Renown count as before
  self.mineSale = true
  local ok, gold = pcall(self.EarnGold, self, total)
  self.mineSale = nil
  if not ok then error(gold) end
  self.db.stats.mineSold = (tonumber(self.db.stats.mineSold) or 0) + count
  TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  if self.MarkDirty then self:MarkDirty() end
  return gold, count
end
-- sells all of one good but keep (nil: the row's Keep N, else none). -> gold, sold
function TCF:MineSellGood(key, keep)
  if not MN.MAT[key] then return 0, 0 end
  keep = tonumber(keep) or self:MineKeep(key) or 0
  for k in pairs(SELL) do SELL[k] = nil end
  SELL[key] = max(0, have(self, key) - max(0, floor(keep)))
  local gold, n = sell(self, SELL)
  if n > 0 then
    self:Print(string.format("Sold %s %s for %s Trade Gold.", TCF.Commas(n), matName(key, n), TCF.GoldStr(gold)), true)
    self:PlaySound("loot")
  end
  return gold, n
end
-- what Sell leftovers would sell now: goods sold, Trade Gold before Renown
-- (v2, step 5) the Deep goods in this cat's Bag (a reused list, by Deep then ore, bar, stone)
local DEEPKEYS = {}
local KORD = { ore = 1, bar = 2, stone = 3 }
local function dord(key) local k, kind = MN.DeepOf(key); return k * 4 + KORD[kind] end
function TCF:MineDeepKeys(mats)
  mats = mats or self:ProfState().mats
  local n = 0
  for key, v in pairs(mats) do
    if (tonumber(v) or 0) >= 1 and MN.DeepOf(key) then n = n + 1; DEEPKEYS[n] = key end
  end
  for i = n + 1, #DEEPKEYS do DEEPKEYS[i] = nil end
  for i = 2, n do
    local x, j = DEEPKEYS[i], i - 1
    local ox = dord(x)
    while j >= 1 and dord(DEEPKEYS[j]) > ox do DEEPKEYS[j + 1] = DEEPKEYS[j]; j = j - 1 end
    DEEPKEYS[j + 1] = x
  end
  return DEEPKEYS, n
end
-- (asked: TCF:MineAsked's table when the caller has it already)
function TCF:MineLeftoverPreview(asked)
  asked = asked or self:MineAsked()
  local n, g = 0, 0
  for _, m in ipairs(MN.MATS) do
    local k = self:MineLeftover(m.key, asked)
    if k > 0 then n = n + k; g = g + self:MineSellValue(m.key, k) end
  end
  local list, nd = self:MineDeepKeys()
  for i = 1, nd do
    local key = list[i]
    local k = self:MineLeftover(key, asked)
    if k > 0 then n = n + k; g = g + self:MineSellValue(key, k) end
  end
  return n, g
end
function TCF:MineSellLeftovers()
  local asked = self:MineAsked()
  for k in pairs(SELL) do SELL[k] = nil end
  for _, m in ipairs(MN.MATS) do
    local k = self:MineLeftover(m.key, asked)
    if k > 0 then SELL[m.key] = k end
  end
  local list, nd = self:MineDeepKeys()
  for i = 1, nd do
    local k = self:MineLeftover(list[i], asked)
    if k > 0 then SELL[list[i]] = k end
  end
  local gold, n = sell(self, SELL)
  if n > 0 then
    self:Print(string.format("Sold %s leftover mine goods for %s Trade Gold.", TCF.Commas(n), TCF.GoldStr(gold)), true)
    self:PlaySound("loot")
  end
  return gold, n
end

---------------------------------------------------------------- delivery quests (design 7.4)
local COUNTERS = TCF.QUEST_COUNTERS
local function zero() return 0 end
for _, c in ipairs({ "mineCut", "mineKiln", "mineBars", "mineHaul", "mineCrate" }) do COUNTERS[c] = zero end

-- name, description (%s = goal; the real goods and amount are filled in when the quest is made, Quests.lua
-- makeQuest), counter, goals, coins, icon. Kiln Day's goals are tiers and Furnace Shift's are scaled by the
-- bar, so their texts carry no number.
local DAILY = {
  { "Stonemason's Order", "Bring %s Cut Stone to the stonemason.", "mineCut", { 15, 30, 45 }, { 30, 50, 70 }, "INV_Misc_StoneTablet_05" },
  { "Kiln Day", "Fire Bricks, Glass or Kobold Candles at your Kiln and bring them in.", "mineKiln", { 1, 2, 3 }, { 30, 50, 70 }, "INV_Misc_StoneTablet_04" },
  { "Furnace Shift", "Smelt bars at your camp's furnace and bring them in.", "mineBars", { 20, 30, 40 }, { 30, 50, 70 }, "INV_Ingot_Iron" },
  { "Deep Haul", "Haul %s stone up from your deepest layer.", "mineHaul", { 60, 100, 150 }, { 30, 50, 70 }, "INV_Stone_07" },
}
-- the weekly: one of the choices of the weekly picker (Quests.lua TCF:WeeklyChoices, a template entry and a
-- counter). Like every weekly it pays by its tiers (Quests.lua TCF.WEEKLY_TIERS, no reward column), once per account,
-- with chests and Prize Tickets. It is a delivery: picking it packs this week's crate (Quests.lua
-- makeWeekly runs the setup below), and claiming it hands the crate over. A crate nobody claimed is not paid
-- at the weekly reset (the reset never takes goods).
-- (1.9.1) three tiers, a crate each (its goals count crates): claiming a tier hands its crate over and the
-- foreman asks for the next, the same goods for the deepest layer reached then.
local WEEKLY = {
  { "Claim Foreman", "Pack a crate of cut stone, bars and gems for the claim foreman.", "mineCrate", { 1, 2, 3 }, nil, "INV_Crate_01" },
}
for _, t in ipairs(DAILY) do table.insert(TCF.QUEST_TEMPLATES.daily, t) end
for _, t in ipairs(WEEKLY) do table.insert(TCF.QUEST_TEMPLATES.weekly, t) end
TCF.MINE_QUEST_DAILY, TCF.MINE_QUEST_WEEKLY = DAILY, WEEKLY
-- (1.9.1, M5) Smelter's Shift is Furnace Shift now (the player sees the camp's furnace, never a "Smelter"); a
-- daily of the old name in a save is renamed on load (Quests.lua replaceGone)
TCF.QUEST_RENAMED = TCF.QUEST_RENAMED or {}
TCF.QUEST_RENAMED["Smelter's Shift"] = "Furnace Shift"
TCF.WEEKLY_EFFORT = TCF.WEEKLY_EFFORT or {}
TCF.WEEKLY_EFFORT["Claim Foreman"] = "a crate is about an hour in the mine"

-- offered only once the account has the station or the layer
TCF.QUEST_COUNTER_OPEN = TCF.QUEST_COUNTER_OPEN or {}
TCF.QUEST_COUNTER_OPEN.mineCut = function(self) return campLv(self, "mason") >= 1 end
TCF.QUEST_COUNTER_OPEN.mineKiln = function(self) return campLv(self, "kiln") >= 1 end
TCF.QUEST_COUNTER_OPEN.mineBars = function(self) local _, n = barsReached(self); return n > 0 end
TCF.QUEST_COUNTER_OPEN.mineHaul = function(self) return deepest(self) >= 2 end
TCF.QUEST_COUNTER_OPEN.mineCrate = function(self)
  local _, n = barsReached(self)
  return n > 0 and campLv(self, "mason") >= 1 and deepest(self) >= 2
end

-- the gem of a layer the claim foreman and the Silken Thread want (one each layer, never the rarest)
MN.LAYER_GEM = { "mn_malachite", "mn_tigerseye", "mn_shadowgem", "mn_jade", "mn_aquamarine", "mn_opal", "mn_emerald", "mn_fierycore", "mn_lavacore" }
local function layerGem(L)
  L = L or 1
  -- (v2, step 5) a Deep's gem: its theme's
  if L > MN.NAMED and MN.Layer(L) then return MN.Layer(L).gemMat end
  return MN.LAYER_GEM[max(1, min(#MN.LAYER_GEM, L))]
end
-- the crate for a tier (the deepest layer reached, 2..7): Cut Stone, the best plentiful bar the Smelter makes
-- from what was reached, and that layer's gem. (M5 review) The world never refills, so a weekly ask takes
-- what the deep layers hold plenty of: Cut Stone (any stone, a whole layer of it) rather than Bricks (Clay
-- and Coal, only in the upper layers), and a bar of a common ore (scale 1 or more, never Steel, which
-- burns Coal; not the rare silver, gold or truesilver), times its scale. test_mine_balance.py checks that
-- every weekly and daily ask at the top tier leaves the world's goods for a year or more.
-- (1.9.0 merge) The weekly is picked now, so a player can ask for the crate every week (it was one random
-- weekly in four): fewer bars (10 + 3 per layer, was 30 + 10) and gems (1 + layer / 4, was 1 + layer / 2),
-- more Cut Stone (180 + 90 per layer, was 120 + 60). Stone is what takes the digging at layers 2 to 6, so
-- there it is about half as much digging again as the M5 crate (layer 2: 1,080 Rough Stone, was 720), and a
-- little less at layer 7 (far fewer Thorium Bars); at the 30 blocks a minute tools/mine_sim.py measures that
-- is about 40 to 50 minutes with the camp at layer 2, less deeper, where any stone cuts one for one. At the
-- top tier the crate is 810 Cut Stone, 30 Thorium Bars and 2 Emeralds a week. Every account digs its own
-- random world (MN.NewSeed): over 124 world seeds the world holds that with every other ask for 56 weeks
-- or more (Thorium, the scarcest; Emeralds 74 or more). test_mine_balance.py checks the worst seeds.
local function crateBar(self)
  -- (v2, step 5) the crate follows you down: in the Deeps, the bar of the Deep asked for (MineAskLayer)
  local L = askLayer(self)
  if L > MN.NAMED and campLv(self, "smelter") >= 3 then
    local lay = MN.Layer(L)
    return { key = lay.barMat, smelter = 3, layer = L, scale = 1 }
  end
  local list, n = barsReached(self)
  for i = n, 1, -1 do
    local b = list[i]
    if b.scale >= 1 and b.key ~= "mn_bar_steel" then return b end
  end
  return MN.BAR_TIERS[1]
end
-- (v2, step 5) in the Deeps the crate asks for that Deep's bar and gem, as much as at the Molten Core (the amounts stop
-- growing there, so a deep crate is no bigger than the Molten Core's)
-- (1.9.1) k: the weekly's crate (its tier). The second and third crates are half the Cut Stone, a quarter of the
-- bars and no gems: three whole crates a week would take the world's gems and deep ores much further from the
-- mouth than test_mine_balance.py allows (Emeralds 3,700 columns), while stone is everywhere.
function TCF:MineCrate(L, k)
  L = max(2, L or askLayer(self))
  local b = crateBar(self)
  local n = min(MN.NAMED, L)
  if (tonumber(k) or 1) >= 2 then
    return { { "mn_cutstone", tidy((180 + 90 * n) / 2) }, { b.key, tidy((10 + 3 * n) * b.scale / 4) } }
  end
  return { { "mn_cutstone", tidy(180 + 90 * n) }, { b.key, tidy((10 + 3 * n) * b.scale) }, { layerGem(L), 1 + floor(n / 4) } }
end

-- a list of { good, n } lines, each amount made a whole number as it is read (a junk save could hold "5")
local function validLines(d)
  if type(d) ~= "table" or #d == 0 then return false end
  for _, line in ipairs(d) do
    local n = type(line) == "table" and tonumber(line[2])
    if not n or n ~= n or n < 1 or not MN.MAT[line[1]] then return false end
    line[2] = floor(min(n, 1e9))
  end
  return true
end
local function lineText(d)
  local parts = {}
  for i, line in ipairs(d) do parts[i] = TCF.Commas(line[2]) .. " " .. matName(line[1], line[2]) end
  return MN.JoinAnd(parts)
end
-- (1.9.0 merge review) a daily's text has 268 px before the Faire Bounty's Reroll button, so Deep Haul names
-- the layer short ("the Fargodeep Copper Seams" ran under it)
local HAUL_FROM = { "the Topsoil", "the Copper Seams", "the Deadmines", "Silver Stream", "Uldaman", "the Cauldron", "Blackrock Depths",
  "the Magma Halls", "the Molten Core" }
local function haulFrom(L) return HAUL_FROM[L] or (MN.Layer(L) and MN.Layer(L).short) or MN.LayerInText(L) end
-- sets a delivery quest's goods when it is made (Quests.lua makeQuest), or when it is read without valid ones:
-- quest.deliver = { { good, n }, ... }
local function setup(self, quest)
  if validLines(quest.deliver) then return end
  local c, tier = quest.counter, tonumber(quest.tier) or 1
  local d
  if c == "mineCut" then
    d = { { "mn_cutstone", tonumber(quest.goal) or 15 } }
    quest.desc = string.format("Bring %s to the stonemason.", lineText(d))
  elseif c == "mineKiln" then
    -- Bricks, Glass or Kobold Candles, all fired at the Kiln
    local x = random()
    -- (M5 review: half what they were, Clay and Coal are only in the upper layers and never come back)
    local good, goals = "mn_brick", { 20, 40, 60 }
    if x < 0.35 then good, goals = "mn_glass", { 10, 20, 30 } elseif x < 0.6 then good, goals = "mn_candle", { 10, 20, 30 } end
    d = { { good, goals[max(1, min(3, tier))] } }
    quest.desc = string.format("Fire %s at your Kiln and bring them in.", lineText(d))
  elseif c == "mineBars" then
    local list, n = barsReached(self)
    local pick = n > 0 and list[max(1, n - random(0, min(2, n - 1)))] or MN.BAR_TIERS[1]
    d = { { pick.key, tidy((tonumber(quest.goal) or 20) * pick.scale) } }
    quest.desc = string.format("Smelt %s and bring them in.", lineText(d))
  elseif c == "mineHaul" then
    local L = max(2, askLayer(self))
    d = { { MN.Layer(L).stone, tonumber(quest.goal) or 60 } }
    quest.desc = string.format("Haul %s from %s.", lineText(d), haulFrom(L))
  else
    d = self:MineCrate(nil, (tonumber(quest.tiersDone) or 0) + 1)
    quest.desc = string.format("Pack %s.", lineText(d))
  end
  quest.deliver = d
  if c == "mineCrate" then quest.goal = #d else quest.goal = d[1][2] end
  quest.unit, quest.unitName = nil, nil
end
local function progress(self, quest)
  local d = quest.deliver
  if quest.counter == "mineCrate" then
    local n = 0
    for _, line in ipairs(d) do if have(self, line[1]) >= line[2] then n = n + 1 end end
    return n
  end
  return min(d[1][2], have(self, d[1][1]))
end
local function take(self, quest)
  local d = quest.deliver
  for _, line in ipairs(d) do if have(self, line[1]) < line[2] then return false end end
  local mats = self:ProfState().mats
  for _, line in ipairs(d) do mats[line[1]] = mats[line[1]] - line[2] end
  TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  return true
end
local function text(quest, prog)
  if quest.counter == "mineCrate" then return string.format("%d / %d packed", prog, quest.goal) end
  return TCF.Commas(prog) .. " / " .. TCF.Commas(quest.goal) .. " held"
end
-- (test boosts only: Quests.lua's weeklydone, minequestgoods) the cat you play gets the goods it asks for
local function fill(self, quest)
  setup(self, quest)
  local mats = self:ProfState().mats
  for _, line in ipairs(quest.deliver) do mats[line[1]] = max(floor(tonumber(mats[line[1]]) or 0), line[2]) end
  TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
end
TCF.QUEST_DELIVERY = TCF.QUEST_DELIVERY or {}
for _, c in ipairs({ "mineCut", "mineKiln", "mineBars", "mineHaul", "mineCrate" }) do
  TCF.QUEST_DELIVERY[c] = { setup = setup, progress = progress, take = take, text = text, fill = fill }
end

---------------------------------------------------------------- Weekly Commissions: Building materials (design 7.4)
-- by commission tier: Cut Stone, Bricks, Glass and the tier's bars. Offered when the account's camp makes them
-- all (the Mason's Bench, the Kiln, and the Smelter and layer for the bars). (M5 review) Mostly Cut Stone,
-- with a few Bricks and Glass, and Iron Bars rather than Steel: three parts a week asked 680 Bricks and 170
-- Glass, which used up every Clay block in the mine in about seven weeks.
MN.COMMISSION_BUILD = {
  { bar = "mn_bar_bronze",  cut = 80,  brick = 20, glass = 10, bars = 30 },
  { bar = "mn_bar_iron",    cut = 200, brick = 30, glass = 15, bars = 40 },
  { bar = "mn_bar_thorium", cut = 400, brick = 40, glass = 20, bars = 20 },
}
TCF.COMMISSION_BUILD_BONUS = 0.25
function TCF:CommissionBuildFor(tier)
  local e = MN.COMMISSION_BUILD[tier]
  if not e or campLv(self, "mason") < 1 or campLv(self, "kiln") < 1 then return nil end
  local ok = false
  local list, n = barsReached(self)
  for i = 1, n do if list[i].key == e.bar then ok = true end end
  if not ok then return nil end
  -- (v2, step 5) the top tier's bars follow you down: in the Deeps, the bar of the Deep asked for (as the crate's)
  local bar = e.bar
  if tier == #MN.COMMISSION_BUILD and askLayer(self) > MN.NAMED then bar = crateBar(self).key end
  return { mats = { { "mn_cutstone", e.cut }, { "mn_brick", e.brick }, { "mn_glass", e.glass }, { bar, e.bars } }, done = false }
end
-- a commission posted before the camp could make the goods gets its part once it can (Commissions.lua)
function TCF:CommissionBuildAdd(cm)
  if type(cm) ~= "table" or cm.claimed or cm.build ~= nil then return end
  cm.build = self:CommissionBuildFor(tonumber(cm.tier) or 1)
end
local function buildOk(b) return type(b) == "table" and validLines(b.mats) end
function TCF:CommissionBuildDone(cm) return type(cm) == "table" and buildOk(cm.build) and cm.build.done == true end
-- how much of each good a cat holds: { { key, n, have, name }, ... }
function TCF:CommissionBuildNeed(cm, giver)
  local out = {}
  if not (type(cm) == "table" and buildOk(cm.build)) then return out end
  local mats = self:ProfState(giver or self.db.class).mats
  for i, line in ipairs(cm.build.mats) do
    out[i] = { key = line[1], n = line[2], have = floor(tonumber(mats[line[1]]) or 0), name = matName(line[1], line[2]) }
  end
  return out
end
-- the cat that brings it: one that holds all of it (the cat you play first), else the cat you play
function TCF:CommissionBuildGiver(cm)
  local function full(cl)
    for _, e in ipairs(self:CommissionBuildNeed(cm, cl)) do if e.have < e.n then return false end end
    return true
  end
  if full(self.db.class) then return self.db.class, true end
  for _, cl in ipairs(TCF.TradeClasses and TCF.TradeClasses(self) or {}) do if full(cl) then return cl, true end end
  return self.db.class, false
end
function TCF:CommissionBuildGive(id)
  local list = self:CommissionBoard(true)
  local cm = list[id]
  if not cm then return false, "That commission is gone." end
  if not buildOk(cm.build) then return false, "This commission takes no building materials." end
  if cm.build.done then return false, "The building materials are already in." end
  if cm.claimed then return false, "That commission is finished." end
  local who, ok = self:CommissionBuildGiver(cm)
  if not ok then return false, "One of your cats needs all of the building materials in its Bag. Send to cat moves mine goods for free." end
  local mats = self:ProfState(who).mats
  for _, line in ipairs(cm.build.mats) do mats[line[1]] = mats[line[1]] - line[2] end
  cm.build.done, cm.build.by = true, who
  TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  self:Print(string.format("%s: building materials delivered.", TCF.COMMISSIONS[cm.tpl] and TCF.COMMISSIONS[cm.tpl].name or "Commission"), true)
  self:PlaySound("loot")
  self:MarkDirty()
  if self.RefreshAll then self:RefreshAll() end
  return true
end

---------------------------------------------------------------- guild work orders (design 7.4)
-- Thorium Brotherhood (Blacksmithing): bars and Cut Stone (grinding stones), Iron Lanterns, Brimstone, Arcane
-- Crystals and dark iron once reached, then (v2, step 4) Sulfuron and Elementium Ore and the Fiery and Lava Cores. Hide and Hunt Lodge (Leatherworking): Flint (hide scrapers) and Rock Salt.
-- Silken Thread (Tailoring): Glass beads and gems (the deepest layer's, Moss Agate and, deep down, Blue Sapphire).
-- An order pays as orders pay now. Only goods the account can already get are asked for.
MN.ORDER_OVER_SALE = 1.5
local POOL = {}
function TCF:MineWorkOrder(craft, who, inc)
  local n = 0
  local L = askLayer(self)
  local function add(key, amount, rep) n = n + 1; POOL[n] = POOL[n] or {}; POOL[n][1], POOL[n][2], POOL[n][3] = key, amount, rep end
  if craft == "blacksmithing" then
    local list, nb = barsReached(self)
    for i = max(1, nb - 2), nb do add(list[i].key, tidy(30 * list[i].scale), 60) end
    if campLv(self, "mason") >= 1 then add("mn_cutstone", 30, 50) end
    if campLv(self, "mason") >= 1 and campLv(self, "smelter") >= 2 and L >= 4 then add("mn_lantern", 10, 60) end
    if L >= 6 then add("mn_brimstone", 20, 70); add("mn_arcane", 2, 90) end
    if L >= 7 then add("mn_darkiron", 20, 80) end
    -- (v2, step 4) the Magma Halls and the Molten Core: their ore, and a core for the forge fires
    if L >= 8 then add("mn_sulfuron", 20, 90); add("mn_fierycore", 1, 90) end
    if L >= 9 then add("mn_elementium", 20, 100); add("mn_lavacore", 1, 100) end
  elseif craft == "leatherworking" then
    -- (M5 review: Rock Salt is about 1,300 in the whole mine)
    if L >= 1 then add("mn_flint", 10, 50) end
    if L >= 3 then add("mn_salt", 10, 60) end
  elseif craft == "tailoring" then
    if campLv(self, "kiln") >= 1 then add("mn_glass", 20, 50) end
    if L >= 1 then add(layerGem(max(1, L)), L >= 5 and 1 or 2, 70) end
    if L >= 3 then add("mn_mossagate", 2, 70) end
    -- (M5 review) Blue Sapphire, from the two deepest layers, for beads too (its other use is a dye)
    if L >= 6 then add("mn_sapphire", 1, 80) end
  end
  if n == 0 then return nil end
  local e = POOL[random(n)]
  -- (v2 review) an order pays ten minutes of income, and never less than MN.ORDER_OVER_SALE times what its goods
  -- sell for at their full price (V1 found 20 Dark Iron Ore and 30 Thorium Bars selling for more than the order)
  local secs = max(600, MN.ORDER_OVER_SALE * MN.SellSecs(e[1]) * e[2])
  return { kind = "mat", key = e[1], n = e[2], who = who, rep = e[3], gold = (inc or 1) * secs, coins = 0, mine = true }
end

---------------------------------------------------------------- the Leaderboard (Leaderboard.lua) and achievements
-- the account's two mine numbers: the deepest row reached and the blocks dug, or nil before any digging
function TCF:MineLeaderStats()
  local sv = mineSv(self)
  local st = sv and type(sv.stats) == "table" and sv.stats
  if not st then return nil end
  local deep, blocks = tonumber(st.deepest) or -1, tonumber(st.blocks) or 0
  if deep ~= deep or blocks ~= blocks then return nil end
  if blocks <= 0 and deep < 0 then return nil end
  return max(0, floor(min(deep, 999999999))), max(0, floor(min(blocks, 999999999)))
end

-- one achievement per layer: reached by any of the account's cats. No TapCoins here: the first time the
-- account reaches a layer already pays them (Mine.lua), once.
MN.ACHIEVEMENTS = {
  { id = "mine_l1", layer = 1, name = "Breaking Ground", icon = "INV_Pick_02", desc = "Dig your first block in the Fargodeep Claim." },
  { id = "mine_l2", layer = 2, name = "Copper Country", icon = "INV_Ore_Copper_01", desc = "Dig down to the Fargodeep Copper Seams." },
  { id = "mine_l3", layer = 3, name = "Deeper and Damper", icon = "INV_Misc_Fish_09", desc = "Dig down to the Flooded Deadmines." },
  { id = "mine_l4", layer = 4, name = "Silver Lining", icon = "INV_Stone_16", desc = "Dig down to the Silver Stream Mine." },
  { id = "mine_l5", layer = 5, name = "Titan's Doorstep", icon = "INV_Ore_Mithril_02", desc = "Dig down to the Uldaman Excavation." },
  { id = "mine_l6", layer = 6, name = "Into the Cauldron", icon = "INV_Ore_Thorium_02", desc = "Dig down to the Cauldron." },
  { id = "mine_l7", layer = 7, name = "Dark Iron Depths", icon = "INV_Ore_Mithril_01", desc = "Dig down to Blackrock Depths." },
  { id = "mine_l8", layer = 8, name = "Feel the Heat", icon = "INV_Misc_Gem_Ruby_02", desc = "Dig down to the Magma Halls." },
  { id = "mine_l9", layer = 9, name = "Heart of the Mountain", icon = "INV_Misc_Gem_Bloodstone_01", desc = "Dig down to the Molten Core." },
}
do
  local function add(a)
    for _, x in ipairs(TCF.ACHIEVEMENTS or {}) do if x.id == a.id then return end end
    table.insert(TCF.ACHIEVEMENTS, a)
  end
  if TCF.ACHIEVEMENTS then
    for _, a in ipairs(MN.ACHIEVEMENTS) do
      add({ id = a.id, name = a.name, stat = "mineLayer", goal = a.layer, coins = 0, icon = a.icon, desc = a.desc })
    end
  end
  local getStat = TCF.GetStat
  if getStat then
    function TCF:GetStat(stat)
      if stat == "mineLayer" then return deepest(self) end
      return getStat(self, stat)
    end
  end
end

---------------------------------------------------------------- test boosts (TestTools.lua, test mode only)
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  -- the camp can make everything, so every mine quest, Commission part and work order is offered
  R("Mine trade", "minetradeopen", "Mine: camp and layers for every ask", function(self)
    local sv = self:MineState()
    sv.camp.smelter, sv.camp.kiln, sv.camp.mason = 3, 2, 2
    for L = 1, #MN.LAYERS do sv.reached[L] = true end
    sv.stats.blocks = max(sv.stats.blocks, 1)
    sv.stats.deepest = max(sv.stats.deepest, MN.LAYERS[#MN.LAYERS].top)
  end, { all = true })
  -- today's dailies become the four delivery quests (three of them, made as the board makes them) and, unless
  -- this week's weekly is already claimed (or, 1.9.1, any of its tiers), this week's pick becomes the Claim Foreman
  -- (made as the picker makes it)
  R("Mine trade", "minequests", "Mine quests up", function(self)
    if not (self.EnsureQuests and TCF.QuestMakeDaily and TCF.QuestMakeWeekly) then return false end
    self:EnsureQuests()
    local q = self.db.quests
    local pool = {}
    for _, t in ipairs(DAILY) do if self:QuestCounterOpen(t[3]) then pool[#pool + 1] = t end end
    if #pool == 0 then return false end
    q.daily = {}
    for i = 1, min(3, #pool) do
      local tpl = table.remove(pool, random(#pool))
      q.daily[i] = TCF.QuestMakeDaily(tpl, self.db, random(#tpl[4]))
    end
    local w = q.weekly[1]
    if self:QuestCounterOpen("mineCrate") and not (type(w) == "table" and (w.claimed or (tonumber(w.tiersDone) or 0) > 0)) then q.weekly = { TCF.QuestMakeWeekly(WEEKLY[1], self.db) } end
  end)
  -- the cat you play gets the goods every open delivery quest asks for
  R("Mine trade", "minequestgoods", "Mine quests: the goods for them", function(self)
    if not self.EnsureQuests then return false end
    self:EnsureQuests()
    local q, n = self.db.quests, 0
    for _, list in ipairs({ q.daily or {}, q.weekly or {} }) do
      for _, quest in ipairs(list) do
        if type(quest) == "table" and not quest.claimed and TCF.QUEST_DELIVERY[quest.counter] then
          fill(self, quest)
          n = n + #quest.deliver
        end
      end
    end
    return n > 0
  end)
  -- this week's commissions get their Building materials part, and it is in
  R("Mine trade", "minecommbuild", "Commissions: building materials in", function(self)
    if not self.CommissionBoard then return false end
    local n = 0
    for _, cm in ipairs((self:CommissionBoard())) do
      if not cm.claimed then
        cm.build = cm.build or self:CommissionBuildFor(tonumber(cm.tier) or 1) or false
        if buildOk(cm.build) and not cm.build.done then cm.build.done, cm.build.by = true, self.db.class; n = n + 1 end
      end
    end
    return n > 0
  end)
  -- a mine work order on this cat's board (its craft's guild)
  R("Mine trade", "mineorder", "A mine work order", function(self)
    if not (self.WorkOrders and self.CraftProf) then return false end
    local craft = self:CraftProf()
    local o = self:MineWorkOrder(craft, "the claim foreman", self:GatherIncome())
    if not o then return false end
    local list = self:WorkOrders(craft)
    local d = self:DepthState()
    o.expires = time() + TCF.ORDER_LIFE
    o.id = (d.orderSeq or 0) + 1; d.orderSeq = o.id
    if #list >= self:OrderSlots() then table.remove(list, 1) end
    list[#list + 1] = o
  end)
  -- the layer TapCoins can be paid again, and the layer achievements earned again
  R("Mine trade", "minecoinreset", "Mine: layer TapCoins and achievements again", function(self)
    self.db.mineLayerCoins = nil
    for _, a in ipairs(MN.ACHIEVEMENTS) do self.db.achievements[a.id] = nil end
    local sv = mineSv(self)
    if sv then sv.reached = { [1] = true } end
  end)
  -- every row's Keep N goes back to none
  R("Mine trade", "minekeepreset", "Mine: no Keep amounts", function(self)
    local sv = mineSv(self)
    if not sv or sv.keep == nil then return false end
    sv.keep = nil
  end)
end
