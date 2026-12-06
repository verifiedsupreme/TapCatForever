-- TapCatForever: Deep Strata, Deepdelve's prestige (1.8.0, milestone M7, design 5.7). Frame-free;
-- UI_DeepdelveStrata.lua draws the Deep Strata tab.
--   Strata Stones: stonesEver = floor(sqrt(lifeGlim / 30,000)), the same shape as Renown. Deep Strata is
--     open once this run's record reaches Uldaman (145 yd) and would give at least 1 new Stone.
--   each Stone: +5% Glimmer for good (in the loadout's multiplier, so in the best rate too) and 1 Strata
--     Point for the perks below
--   the reset: Glimmer, upgrades 1 to 18, lift stops (Lift Pass keeps some), this run's record and the
--     best rate (zeroed: the drills wait for the new run's first dive of 90 s or more). A drill cart
--     waiting at the reset is kept, and so are the all-time record, the Cabinet, relics, maps, fragments,
--     cosmetics, titles, Heat, Stones, perks and stats. It never touches Renown, nor Renown Glimmer.
--   each Stratum reached once: 50 x Stratum Guild Marks for the cat's own crafting guild, the titles "the
--     Stratum Delver" (5) and "of the Deep Strata" (10, with the Deep Strata Glow once the Deepdelver's
--     Regalia is in the game)
--   perks: Lift Pass, Head Start, Deep Pockets, Old Miner's Luck, Steady Drill, Bigger Satchel, Ninth Life
--     and Ember Heart (Ragnaros's chamber, M8: +5 s of the finale a rank)
--   TCF:DeepdelveStrata() -> info    TCF:DeepdelveDescend() -> gain or false, why
--   TCF:DeepdelveBuyPerk(key) -> true or false, why    DD.PerkText(key, rank)    DD.PerkHow(key)    DD.Roman(n)
local ADDON, TCF = ...
local floor, min, max, sqrt = math.floor, math.min, math.max, math.sqrt

local DD, PG = TCF.DD, TCF.PG
local N = DD.N

---------------------------------------------------------------- numbers
-- (M8 balance) 30,000, not the design's 50,000: the sim's cat earns less Glimmer by week 2 than design 9's
-- first guess, and at 50,000 its first Deep Strata came near day 22 instead of day 13 to 14
N.STONE_DIV = 30000
N.STRATA_REC = DD.BIOME_BY_KEY.uldaman.top      -- 145 yd
N.STRATUM_MARKS = 50
N.HEAD_START = 4
DD.STRATA_TITLES = { [5] = "the Stratum Delver", [10] = "of the Deep Strata" }
DD.STRATA_GLOW = { n = 10, key = "glow", id = "set_ddreg_glow", name = "Deep Strata Glow", slot = "effect" }

function DD.Roman(n)
  n = floor(tonumber(n) or 0)
  if n <= 0 then return "0" end
  local out = ""
  for _, p in ipairs({ { 1000, "M" }, { 900, "CM" }, { 500, "D" }, { 400, "CD" }, { 100, "C" }, { 90, "XC" }, { 50, "L" },
                       { 40, "XL" }, { 10, "X" }, { 9, "IX" }, { 5, "V" }, { 4, "IV" }, { 1, "I" } }) do
    while n >= p[1] do out = out .. p[2]; n = n - p[1] end
  end
  return out
end

-- what a perk does at a rank (0: what it is for). Short: the card shows it on one line of about 44 letters
function DD.PerkText(key, rank)
  rank = rank or 0
  if key == "lift" then
    if rank <= 0 then return "Keep lift stops through a Deep Strata" end
    return string.format("Keep lift stops to %s", DD.BiomeInText(DD.BIOMES[min(DD.LIFT_LAST, 2 + rank)]))
  elseif key == "head" then
    if rank <= 0 then return "A better Pickaxe and Strong Paws to start" end
    return string.format("Start at Pickaxe and Strong Paws %d", N.HEAD_START * rank)
  elseif key == "deep" then return string.format("Ore pouch +%d", N.DEEP_POCKETS * rank)
  elseif key == "luck" then
    if rank <= 0 then return "A sure rare node after a dry spell" end
    return string.format("A sure rare node after %d dives with none", 12 - 2 * rank)
  elseif key == "steady" then return string.format("Drill share +%.1f%% (with a Drill Rig)", 0.1 * rank)
  elseif key == "satchel" then return "One more Dive Kit slot"
  elseif key == "ninth" then return "Once a dive, a knockout spares your cat"
  elseif key == "ember" then return string.format("Ragnaros's chamber lasts %d s longer", 5 * max(1, rank))
  end
  return ""
end

-- how a perk works, for its tooltip
DD.PERK_HOW = {
  lift = "The lift stops you bought stay yours through a Deep Strata, down to a deeper mine with each rank.",
  head = "Each new run starts with Pickaxe and Strong Paws levels already bought, more with each rank.",
  deep = "Your Ore Pouch holds more blocks on every dive, so a long dive carries more home.",
  luck = "After a run of dives with no rare node, the next dive is sure to have one. Each rank makes the wait shorter.",
  steady = "Adds to the drill's share of your best diving. It only digs once you own a Venture Co. Drill Rig.",
  satchel = "Your Dive Kit gets one more slot for a lamp, a bandage, lunch or an elixir.",
  ninth = "Once a dive, a knockout leaves your cat on 1 paw instead, so it keeps its pouch and digs on.",
  ember = "More time in Ragnaros's chamber at the bottom of the Molten Core.",
}
function DD.PerkHow(key) return DD.PERK_HOW[key] or DD.PerkText(key, 0) .. "." end

---------------------------------------------------------------- the prestige (the kit's PGPrestige runs it)
local function stonesEver(st) return PG.PrestigeTotal(st.lifeGlim, N.STONE_DIV, 0.5) end

-- the Stratum's one-time rewards, for every Stratum not paid yet -> { marks, titles = {} }
function TCF:DeepdelveStratumRewards(st)
  st = st or self:DeepdelveState()
  local sa = st.strata
  local got = { marks = 0, titles = {} }
  local paid = floor(tonumber(sa.paid) or 0)
  for k = paid + 1, sa.n do
    if self.AddGuildMarks and not PG.inIdle then
      local ok, n = pcall(self.AddGuildMarks, self, nil, N.STRATUM_MARKS * k)
      if ok and tonumber(n) then got.marks = got.marks + n end
    end
    local t = DD.STRATA_TITLES[k]
    if t and self.EarnTitle then self:EarnTitle(t, self.tradeQuiet); got.titles[#got.titles + 1] = t end
  end
  sa.paid = max(paid, sa.n)
  self:DeepdelveStrataGrant()
  return got
end

-- the Deep Strata Glow at Stratum 10, once the Regalia brings the item (earned before: given then)
function TCF:DeepdelveStrataGrant()
  local st = self:DeepdelveState()
  local r = DD.STRATA_GLOW
  if st.strata.n < r.n or not (TCF.ITEMS and TCF.ITEMS[r.id]) then return false end
  local class = self.tradeClass or self.db.class
  local owned = self.Owned and self:Owned(class)
  if not owned or owned[r.id] then return false end
  if class == self.db.class and not self.tradeQuiet and self.GrantItem then
    self:WithOwner(class, self.GrantItem, TCF.ITEMS[r.id], "Deepdelve")
  else
    owned[r.id] = 1
  end
  return true
end

local function apply(self, st, gain)
  local sa = st.strata
  sa.stones = sa.stones + gain
  sa.pts = sa.pts + gain
  sa.n = sa.n + 1
  local perks = sa.perks
  st.glim, st.runGlim = 0, 0
  for _, u in ipairs(DD.UPGRADES) do st.up[u.key] = 0 end
  local hs = N.HEAD_START * (perks.head or 0)
  st.up.pick = min(DD.UPGRADE_BY_KEY.pick.max, hs)
  st.up.paws = min(DD.UPGRADE_BY_KEY.paws.max, hs)
  local keepTo = ((perks.lift or 0) >= 1) and (2 + perks.lift) or 0
  for b in pairs(st.lifts) do if b > keepTo then st.lifts[b] = nil end end
  st.runRec = 0
  st.bestRate = 0
  TCF.ddStrataGot = self:DeepdelveStratumRewards(st)
end

DD.GAME.prestige = {
  div = N.STONE_DIV, exp = 0.5, min = 1,
  life = function(st) return st.lifeGlim end,
  held = function(st) return st.strata.stones end,
  can = function(self, st)
    if st.runRec < N.STRATA_REC then return false, "record" end
    local d = TCF.ddDive
    if d and not d.done then return false, "dive" end
    return true
  end,
  apply = apply,
}

-- everything the Deep Strata tab shows
function TCF:DeepdelveStrata()
  local st = self:DeepdelveState()
  local sa = st.strata
  local ever = stonesEver(st)
  local gain = max(0, ever - sa.stones)
  local why
  if st.runRec < N.STRATA_REC then why = "record"
  elseif gain < 1 then why = "gain"
  else
    local d = TCF.ddDive
    if d and not d.done then why = "dive" end
  end
  return {
    n = sa.n, stones = sa.stones, pts = sa.pts, spent = DD.PerkSpent(sa.perks), gain = gain, ever = ever,
    nextAt = N.STONE_DIV * (ever + 1) ^ 2, life = st.lifeGlim, mult = 1 + N.STONE * sa.stones,
    can = why == nil, why = why, runRec = st.runRec, needRec = N.STRATA_REC, perks = sa.perks,
    nextMarks = N.STRATUM_MARKS * (sa.n + 1), cart = floor(st.pg.idle.amt or 0),
  }
end

-- Deep Strata now: the Stones gained, or false and why ("record", "gain", "dive")
function TCF:DeepdelveDescend()
  local info = self:DeepdelveStrata()
  if not info.can then return false, info.why end
  local gain, why = self:PGPrestige("dd")
  if not gain then return false, why end
  local got = TCF.ddStrataGot or { marks = 0, titles = {} }
  TCF.ddStrataGot = nil
  if self.Print and not self.tradeQuiet then
    local st = self:DeepdelveState()
    self:Print(string.format("Deepdelve: your cat reaches Stratum %s. +%d Strata %s (+%d%% Glimmer for good)%s.",
      DD.Roman(st.strata.n), gain, gain == 1 and "Stone" or "Stones", floor(N.STONE * 100 * st.strata.stones + 0.5),
      got.marks > 0 and string.format(", +%d Guild Marks", got.marks) or ""), true)
  end
  if self.MarkDirty then self:MarkDirty() end
  return gain, got
end

-- buys the next rank of a perk with Strata Points -> true, or false and why ("max", "later", "pts")
function TCF:DeepdelveBuyPerk(key)
  local p = DD.PERK_BY_KEY[key]
  if not p then return false, "none" end
  local st = self:DeepdelveState()
  local sa = st.strata
  local rank = sa.perks[key] or 0
  local cost = p.costs[rank + 1]
  if not cost then return false, "max" end
  if p.later then return false, "later" end
  if sa.pts < cost then return false, "pts" end
  sa.pts = sa.pts - cost
  sa.perks[key] = rank + 1
  -- Head Start lifts this run's Pickaxe and Strong Paws at once too
  if key == "head" then
    local hs = N.HEAD_START * sa.perks.head
    st.up.pick = max(st.up.pick, min(DD.UPGRADE_BY_KEY.pick.max, hs))
    st.up.paws = max(st.up.paws, min(DD.UPGRADE_BY_KEY.paws.max, hs))
  end
  if self.MarkDirty then self:MarkDirty() end
  return true
end
function DD.PerkCost(key, rank)
  local p = DD.PERK_BY_KEY[key]
  return p and p.costs[(rank or 0) + 1] or nil
end

---------------------------------------------------------------- save data: strata.paid
local repair = DD.GAME.repair
DD.GAME.repair = function(st)
  repair(st)
  local sa = st.strata
  local n = tonumber(sa.paid)
  sa.paid = (n and n == n and n >= 0 and n ~= math.huge) and min(floor(n), sa.n) or 0
end
local merge = DD.GAME.merge
DD.GAME.merge = function(a, b)
  merge(a, b)
  b.strata.paid = max(a.strata.paid or 0, b.strata.paid or 0)
end

---------------------------------------------------------------- test boosts
DD.STRATA_BOOSTS = {
  { "dd_strata_ready", "Deep Strata: ready to go 3 Stones deeper", function(self)
      local st = self:DeepdelveState()
      local want = (st.strata.stones + 3) ^ 2 * N.STONE_DIV
      st.lifeGlim = max(st.lifeGlim, want)
      st.runRec = max(st.runRec, N.STRATA_REC)
      st.rec = max(st.rec, st.runRec)
    end, true },
  { "dd_strata_pts", "Deep Strata: +20 Strata Stones and Points", function(self)
      local sa = self:DeepdelveState().strata
      sa.stones, sa.pts = sa.stones + 20, sa.pts + 20
    end, true },
}
if TCF.RegisterTestBoost then
  for _, b in ipairs(DD.STRATA_BOOSTS) do TCF.RegisterTestBoost("Deepdelve", b[1], b[2], b[3], b[4] and { all = true } or nil) end
end
