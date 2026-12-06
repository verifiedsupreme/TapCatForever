-- TapCatForever: Deepdelve's automation (1.8.0, milestone M7, design 5.6): the Venture Co. Drill Rig and the
-- Mine Cart Track. Frame-free; UI_DeepdelveDrills.lua draws the Drills tab.
--   the rate: idleRate = bestRate x share Glimmer a minute, where bestRate is the average of this run's
--     3 best dives (Glimmer a running minute of haulBase, dives of 90 s or more, set by TCF:DeepdelveBank)
--     and share = 0.1% a Drill Rig level + 0.1% a Track level + 0.1% a Steady Drill rank + 0.03% a
--     Foreman a Mining cat has hired (9 at most). No share at all without a Drill Rig: 1.8% at most,
--     about 2.1% for a Mining cat, so a whole day of drilling is worth less than a 30-minute day of diving.
--   the drill cart: the mini-game kit's helper cart (ProfGames.lua), through its PROF_MODULES entry, so it
--     runs offline (24 h a time at most, on the realm clock) and for the cats you aren't playing
--     (ProfCatchUp). It holds at most 24 hours of output; when it is full the drill waits for you.
--   what it gives: Glimmer (no Lucky Paw or Strata Stone on top: both are in bestRate already) and the
--     ore of the deepest biome with a lift stop (oreBlocks = Glimmer / ore value x 0.5 x (1 + Track)),
--     into the Bag inside the 600 blocks a day, with the Mining cat's rich ore. Drill ore past the limit
--     stays in the rock: never smelted, so the Track never turns into extra Glimmer (design 5.1). Never
--     Trade Gold, rare finds, TapCoins, geodes, maps or relics, and its ore is never sold at once (the
--     "Sell spare ore" setting is for dives).
--   TCF:DeepdelveDrillShare() -> share, parts    TCF:DeepdelveDrillRate() -> Glimmer a minute
--   TCF:DeepdelveDrillInfo() -> everything the Drills tab shows    TCF:DeepdelveCollect() -> the haul
local ADDON, TCF = ...
local floor, min, max = math.floor, math.min, math.max

local DD, PG = TCF.DD, TCF.PG
local N = DD.N
local function num(v, d) v = tonumber(v); if not v or v ~= v or v == math.huge or v == -math.huge then return d end return v end

---------------------------------------------------------------- numbers
N.DRILL_SHARE, N.TRACK_SHARE, N.STEADY_SHARE, N.FOREMAN_SHARE = 0.001, 0.001, 0.001, 0.0003
N.FOREMEN_MAX = 9
N.DRILL_ORE = 0.5                          -- ore blocks: the Glimmer's worth of the ore, halved
N.DRILL_BANK = 86400                       -- the cart holds 24 hours of output
N.DRILL_READY = 3600                       -- the Professions button glows with an hour's haul waiting

---------------------------------------------------------------- the share
-- the Foremen a Mining cat has hired on its veins (0 for every other cat)
function TCF:DeepdelveForemen()
  if self:MainProf() ~= "mining" then return 0 end
  local s = self.ProfState and self:ProfState()
  local ops = s and type(s.ops) == "table" and s.ops.mining
  if type(ops) ~= "table" then return 0 end
  local n = 0
  for i = 1, N.FOREMEN_MAX do
    if type(ops[i]) == "table" and ops[i].mgr then n = n + 1 end
  end
  return n
end

-- the share of the best rate the drill digs at, and its parts (each a fraction)
function TCF:DeepdelveDrillShare(st)
  st = st or self:DeepdelveState()
  local up, perks = st.up, st.strata.perks
  local parts = { drill = 0, track = 0, steady = 0, foremen = 0 }
  if (up.drill or 0) <= 0 then return 0, parts end
  parts.drill = N.DRILL_SHARE * up.drill
  parts.track = N.TRACK_SHARE * (up.track or 0)
  parts.steady = N.STEADY_SHARE * (perks.steady or 0)
  parts.foremen = N.FOREMAN_SHARE * min(N.FOREMEN_MAX, self:DeepdelveForemen())
  return parts.drill + parts.track + parts.steady + parts.foremen, parts
end

-- Glimmer a minute: the best rate times the share
function TCF:DeepdelveDrillRate()
  local st = self:DeepdelveState()
  return self:PGRef("dd") * self:DeepdelveDrillShare(st)
end

-- the ore the drill brings up: the deepest biome with a lift stop this cat owns (the surface: Copper)
function DD.DrillBiome(st)
  local b = 1
  for k = DD.LIFT_FIRST, DD.LIFT_OPEN do if st.lifts[k] then b = k end end
  return b
end
function DD.DrillOre(st)
  local b = DD.DrillBiome(st)
  for bb = b, 1, -1 do
    for _, o in ipairs(DD.BIOMES[bb].ores or {}) do
      local def = DD.BLOCKS[DD.B[o[1]]]
      if def and def.mat and not def.rare then return def, bb end
    end
  end
  return DD.ORE_BY_KEY.copper, 1
end

---------------------------------------------------------------- the helper (ProfGames.lua runs it)
local haul   -- the haul of the collect running now (TCF:DeepdelveCollect)
DD.GAME.idle = {
  best = 3, minSecs = N.RATE_SECS, unit = "Glimmer",
  bank = N.DRILL_BANK,
  -- the best rate is Glimmer a minute; the kit wants units a second
  rate = function(self, st, ref) return ref * self:DeepdelveDrillShare(st) / 60 end,
  -- ore follows the Glimmer: the ore's worth of what was dug, halved, more with the Track
  produce = function(self, st, added, cart)
    local o = DD.DrillOre(st)
    if not o or (o.glim or 0) <= 0 then return end
    local key = o.ore
    cart.extra[key] = (tonumber(cart.extra[key]) or 0) + added / o.glim * N.DRILL_ORE * (1 + (st.up.track or 0))
  end,
  collect = function(self, st, whole, extra)
    local h = haul or {}
    local s = self:ProfState()
    if whole > 0 then
      st.glim, st.runGlim, st.lifeGlim = st.glim + whole, st.runGlim + whole, st.lifeGlim + whole
      st.stats.drill = (st.stats.drill or 0) + whole
      h.glim = (h.glim or 0) + whole
    end
    h.ore, h.leftN = h.ore or {}, h.leftN or 0
    local keep = st.pg.idle.extra
    for key, amt in pairs(extra or {}) do
      amt = max(0, num(amt, 0))
      local n = floor(amt + 1e-9)
      if amt - n > 1e-9 then keep[key] = (keep[key] or 0) + (amt - n) end   -- the part block waits in the cart
      local def = DD.ORE_BY_KEY[key]
      if def and def.mat and n > 0 then
        local got = floor(self:PGTake("dd", "ore", n, N.ORE_DAY, "day"))
        -- past the day's limit the drill's ore stays in the rock (smelting it would pay the Track in Glimmer)
        if got < n then h.leftN = h.leftN + (n - got) end
        if got > 0 then
          local amount = got * self:DeepdelveOreYield(def.mat) * (def.matN or 1)
          s.mats[def.mat] = (s.mats[def.mat] or 0) + amount
          h.ore[#h.ore + 1] = { key = key, ore = def, mat = def.mat, blocks = got, n = amount }
        end
      end
    end
    if self.MarkDirty then self:MarkDirty() end
  end,
}

-- collects the drill cart: { glim, ore = { {key, ore, mat, blocks, n} }, leftN } or nil when empty
-- (leftN: blocks past the day's limit, left in the rock)
function TCF:DeepdelveCollect()
  if PG.inIdle then return nil end
  haul = {}
  local whole, extra = self:PGIdleCollect("dd")
  local h = haul
  haul = nil
  if (h.glim or 0) <= 0 and #(h.ore or {}) == 0 and (h.leftN or 0) <= 0 then return nil end
  h.glim = h.glim or 0
  return h
end

-- what the Drills tab shows
function TCF:DeepdelveDrillInfo()
  local st = self:DeepdelveState()
  local share, parts = self:DeepdelveDrillShare(st)
  local ref = self:PGRef("dd")
  local perMin = ref * share
  local cart = self:PGIdleCart("dd")
  local cap = self:PGIdleCap("dd")
  local o, ob = DD.DrillOre(st)
  local oreMin = (o and o.glim and o.glim > 0) and perMin / o.glim * N.DRILL_ORE * (1 + (st.up.track or 0)) or 0
  local cartOre = 0
  for _, v in pairs(cart.extra or {}) do cartOre = cartOre + (tonumber(v) or 0) end
  local fullIn = (perMin > 0 and cap > cart.amt) and (cap - cart.amt) / (perMin / 60) or nil
  return {
    share = share, parts = parts, ref = ref, best = { unpack(st.pg.best) }, perMin = perMin, perDay = perMin * 1440,
    oreMin = oreMin, oreDay = oreMin * 1440, ore = o, oreBiome = ob,
    cart = floor(cart.amt), cartOre = floor(cartOre + 1e-9), cartExtra = cart.extra, cap = cap, full = cart.full and true or false,
    fullIn = fullIn, drill = st.up.drill or 0, track = st.up.track or 0, steady = st.strata.perks.steady or 0,
    foremen = self:DeepdelveForemen(), mining = self:MainProf() == "mining",
    ready = cart.amt >= 1 and (cart.full or cart.amt >= perMin * N.DRILL_READY / 60),
  }
end

-- the Professions button's line: nil, or "Drill haul ready: 1,240 Glimmer". A cat that never dived has no
-- Deepdelve save, and this never makes one (the Professions header asks every few seconds)
function TCF:DeepdelveHaulLine()
  local s = self.ProfState and self:ProfState()
  if type(s) ~= "table" or type(s.dd) ~= "table" then return nil end
  local ok, info = pcall(self.DeepdelveDrillInfo, self)
  if not ok or type(info) ~= "table" or not info.ready then return nil end
  return string.format("Drill haul ready: %s Glimmer", TCF.Commas(info.cart))
end

---------------------------------------------------------------- save data: stats.drill
local repair = DD.GAME.repair
DD.GAME.repair = function(st)
  repair(st)
  local n = tonumber(st.stats.drill)
  st.stats.drill = (n and n == n and n >= 0 and n ~= math.huge) and floor(n) or 0
end
local merge = DD.GAME.merge
DD.GAME.merge = function(a, b)
  merge(a, b)
  b.stats.drill = (a.stats.drill or 0) + (b.stats.drill or 0)
end

---------------------------------------------------------------- test boosts
DD.DRILL_BOOSTS = {
  { "dd_drills", "Drills: Drill Rig 12, Track 3, a best rate of 300 Glimmer a minute", function(self)
      local st = self:DeepdelveState()
      st.up.drill, st.up.track = 12, 3
      st.pg.best = { 300, 300, 300 }
      st.bestRate = self:PGRef("dd")
    end, true },
  { "dd_drill_day", "Drills: run the drill for 24 hours", function(self)
      if not self.PGIdleAdvance then return false end
      return (self:PGIdleAdvance("dd", 86400, true))
    end, true },
}
if TCF.RegisterTestBoost then
  for _, b in ipairs(DD.DRILL_BOOSTS) do TCF.RegisterTestBoost("Deepdelve", b[1], b[2], b[3], b[4] and { all = true } or nil) end
end
