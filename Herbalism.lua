-- TapCatForever: Herbalism, a garden. Plant seeds in plots; they grow in real time.
-- Click a growing plot (or just press keys while playing) to water it. Harvest for
-- herbs and Trade Gold. Bramble the gardener harvests and replants for you, also offline,
-- and learns more as you train it (Apprentice to Master).
-- (1.6.7) Each plot remembers the seed to grow there (g.want[i]): right-click a plot to grow the
-- seed you picked there from its next harvest on, shift-right-click to dig it up and plant it now,
-- or set every plot at once. Rare herbs turn up in some harvests: Swiftthistle, Wildvine and
-- Black Lotus. Herbs brew into potions in Crafting (Alchemy.lua).
-- (1.9.3) Plots, Bramble and the upgrades cost seconds of the cat's income and are kept through a sale; seeds
-- cost and herbs pay seconds of income (notes/1.9.3/garden_prices.md).
local ADDON, TCF = ...

local floor, min, max, random = math.floor, math.min, math.max, math.random

-- key, name, icon, grow seconds, seed cost, sell gold per herb, skill needed (sorted by skill)
-- rare = { herb, chance }: a harvest of this herb sometimes brings a rare one too
TCF.SEEDS = {
  { "peacebloom",  "Peacebloom",          "INV_Misc_Flower_02",       60,    3e3,   4e3,    1 },
  { "silverleaf",  "Silverleaf",          "INV_Misc_Herb_10",         120,   8e3,   1.1e4,  1 },
  { "earthroot",   "Earthroot",           "INV_Misc_Herb_07",         150,   1.3e4, 1.8e4,  15 },
  { "mageroyal",   "Mageroyal",           "INV_Jewelry_Talisman_03",  300,   4e4,   6e4,    50, rare = { "swiftthistle", 0.05 } },
  { "briarthorn",  "Briarthorn",          "INV_Misc_Root_01",         480,   9e4,   1.35e5, 70, rare = { "swiftthistle", 0.05 } },
  { "stranglekelp","Stranglekelp",        "INV_Misc_Herb_11",         600,   1.4e5, 2.1e5,  85 },
  { "bruiseweed",  "Bruiseweed",          "INV_Misc_Herb_01",         780,   2e5,   3.2e5,  100 },
  { "steelbloom",  "Wild Steelbloom",     "INV_Misc_Flower_01",       1020,  3e5,   4.9e5,  115 },
  { "kingsblood",  "Kingsblood",          "INV_Misc_Herb_03",         1200,  4e5,   6.5e5,  125 },
  { "liferoot",    "Liferoot",            "INV_Misc_Root_02",         1680,  8.5e5, 1.4e6,  145 },
  { "fadeleaf",    "Fadeleaf",            "INV_Misc_Herb_12",         2100,  1.5e6, 2.5e6,  160 },
  { "goldthorn",   "Goldthorn",           "INV_Misc_Herb_15",         2340,  2e6,   3.3e6,  170 },
  { "khadgar",     "Khadgar's Whisker",   "INV_Misc_Herb_08",         2760,  3e6,   5.1e6,  185 },
  { "wintersbite", "Wintersbite",         "INV_Misc_Flower_03",       3060,  4e6,   6.8e6,  195 },
  { "firebloom",   "Firebloom",           "INV_Misc_Herb_19",         3420,  5.2e6, 9.1e6,  205, rare = { "wildvine", 0.04 } },
  { "sungrass",    "Sungrass",            "INV_Misc_Herb_18",         3600,  6e6,   1.05e7, 210, rare = { "lotus", 0.01 } },
  { "purplelotus", "Purple Lotus",        "INV_Misc_Herb_17",         3900,  7.3e6, 1.3e7,  215, rare = { "wildvine", 0.04 } },
  { "arthastears", "Arthas' Tears",       "INV_Misc_Herb_13",         4680,  1.1e7, 2e7,    225 },
  { "blindweed",   "Blindweed",           "INV_Misc_Herb_14",         5580,  1.6e7, 3e7,    235 },
  { "ghostshroom", "Ghost Mushroom",      "INV_Mushroom_08",          6600,  2.5e7, 4.5e7,  245 },
  { "dreamfoil",   "Dreamfoil",           "INV_Misc_Herb_DreamFoil",  7200,  3e7,   5.5e7,  250, rare = { "lotus", 0.01 } },
  { "gromsblood",  "Gromsblood",          "INV_Misc_Herb_16",         7560,  3.4e7, 6.2e7,  255, rare = { "wildvine", 0.04 } },
  { "sansam",      "Golden Sansam",       "INV_Misc_Herb_SansamRoot", 7980,  3.8e7, 7.1e7,  260, rare = { "lotus", 0.01 } },
  { "silversage",  "Mountain Silversage", "INV_Misc_Herb_MountainSilverSage", 8880, 4.9e7, 9e7, 270, rare = { "lotus", 0.01 } },
  { "plaguebloom", "Plaguebloom",         "INV_Misc_Herb_PlagueBloom", 9840, 6.2e7, 1.2e8,  280, rare = { "lotus", 0.01 } },
  { "icecap",      "Icecap",              "INV_Misc_Herb_IceCap",     10920, 7.9e7, 1.5e8,  290, rare = { "lotus", 0.01 } },
}
TCF.SEED_BY_KEY = {}
for i, sd in ipairs(TCF.SEEDS) do
  TCF.SEED_BY_KEY[sd[1]] = sd
  sd.index = i
  TCF.AddMat(sd[1], sd[2], sd[3], sd[6] / 4, "herbalism")
end
-- 1.6: each seed teaches up to its teach level (Professions.lua TCF.SetTeachLevels), so no gap
-- between two seeds leaves you stuck
TCF.SetTeachLevels(TCF.SEEDS, function(sd) return sd[7] end, function(sd, t) sd.teach = t end)
-- rare herbs: they come with some harvests, never from a seed
TCF.RARE_HERBS = {
  { key = "swiftthistle", name = "Swiftthistle", icon = "INV_Misc_Herb_04",          value = 2e5 },
  { key = "wildvine",     name = "Wildvine",     icon = "INV_Misc_Herb_02",          value = 5e6 },
  { key = "lotus",        name = "Black Lotus",  icon = "INV_Misc_Herb_BlackLotus",  value = 5e7 },
}
TCF.RARE_BY_KEY = {}
for _, r in ipairs(TCF.RARE_HERBS) do
  TCF.RARE_BY_KEY[r.key] = r
  TCF.AddMat(r.key, r.name, r.icon, r.value, "herbalism")
end
-- which seeds bring each rare herb ("Mageroyal or Briarthorn")
function TCF.RareSources(key)
  local names = {}
  for _, sd in ipairs(TCF.SEEDS) do if sd.rare and sd.rare[1] == key then names[#names + 1] = sd[2] end end
  if #names <= 1 then return names[1] or "" end
  return table.concat(names, ", ", 1, #names - 1) .. " or " .. names[#names]
end

TCF.GARDEN_MAX_PLOTS = 12
-- one-time garden upgrades (Trade Gold)
TCF.GARDEN_UPGRADES = {
  { key = "rainbarrel", name = "Rain Barrel",     desc = "Watering (clicking a plot, or key presses while you play) helps three times as much.", cost = 1e5 },
  { key = "compost",    name = "Compost",         desc = "Plants grow 50% faster.",                                cost = 2e6 },
  { key = "alchemylab", name = "Alchemy Lab",     desc = "Potions you drink last twice as long.",                  cost = 1e7 },
  { key = "greenhouse", name = "Greenhouse",      desc = "Twice the herbs and gold from every harvest.",           cost = 2e7 },
  { key = "moonwell",   name = "Moonwell",        desc = "Rare herbs (Swiftthistle, Wildvine, Black Lotus) turn up twice as often.", cost = 2e8 },
  { key = "soil",       name = "Enchanted Soil",  desc = "Plants grow twice as fast again.",                       cost = 5e8 },
}
-- Bramble the gardener: hire it, then train it rank by rank (each rank keeps the earlier ones)
TCF.GARDENER_NAME = "Bramble"
TCF.GARDENER = {
  { rank = "Apprentice", cost = 5e5, perk = "Harvests ripe plots and replants each with its seed, even offline." },
  { rank = "Journeyman", cost = 5e6, perk = "Waters as it works: plants grow 25% faster." },
  { rank = "Expert",     cost = 5e7, perk = "Saves seeds: one replant in three costs nothing." },
  { rank = "Artisan",    cost = 5e8, perk = "Knows the herbs: one more herb from every harvest." },
  { rank = "Master",     cost = 5e9, perk = "Has a nose for rare herbs: they turn up twice as often." },
}

---------------------------------------------------------------- (1.9.3) prices and pay that follow the cat's income
-- Herbalism opens when a run has earned 1B Trade Gold, and a cat's income keeps growing far past that, so fixed
-- prices were pocket change a week later (notes/1.9.3/garden_prices.md). Like Pip and the mine (1.9.1) every price
-- is now a stretch of the cat's income, and never cheaper than the fixed price above (cost fields stay the floor):
--   price = max(fixed, seconds x price income)
-- The price income is the cat's full income (gathering spots x Renown, Monument, Hall and town, what Pip's prices
-- use), never under half the best since the part was bought from (t.bestInc), so a sale never makes it cheap.
-- The garden, Bramble and the upgrades are kept through a sale, like Pip (a sale only closes Herbalism until 1B is
-- earned again), so each one is bought once.
TCF.GARDEN_PLOT_SECS = { [4] = 60, [5] = 120, [6] = 240, [7] = 420, [8] = 600, [9] = 900, [10] = 1200, [11] = 1800, [12] = 2700 }
TCF.GARDENER_SECS = { 300, 1200, 3600, 7200, 14400 }
TCF.GARDEN_UP_SECS = { rainbarrel = 120, compost = 900, alchemylab = 1800, greenhouse = 3600, moonwell = 5400, soil = 7200 }
TCF.PRICE_BEST_SHARE = 0.5     -- prices never count the income as less than this share of the best (as Pip)
-- A herb pays seconds of the cat's gathering income (before Renown; EarnGold adds it). The top seed: this share of
-- the income for one plot at one herb a harvest and normal speed (a full garden, skill 300, Artisan, Greenhouse and
-- the speed upgrades: about 8% of gathering income). The first seed pays HERB_LOW of the top seed's rate.
TCF.HERB_TOP_SHARE = 0.08 / 450
TCF.HERB_LOW = 0.5
TCF.HERB_INCOME_FLOOR = 1000   -- a herb is counted at this income a second at least (a cat with few spots)
TCF.HERB_SALE_SHARE = 0.25     -- a harvested herb sells in the Bag for this share of its harvest pay (as sd[6] / 4)

local function num(v)
  v = tonumber(v)
  if not v or v ~= v or v == math.huge or v == -math.huge or v < 0 then return 0 end
  return v
end
-- seconds of income one herb of this seed pays
function TCF.HerbPaySecs(sd)
  local f = TCF.HERB_LOW + (1 - TCF.HERB_LOW) * (sd.index - 1) / (#TCF.SEEDS - 1)
  return TCF.HERB_TOP_SHARE * f * sd[4]
end
-- seconds of income a seed costs: its pay's share of today's fixed seed price, so a seed never costs more than one herb pays
function TCF.SeedSecs(sd) return TCF.HerbPaySecs(sd) * sd[5] / sd[6] end
-- what EarnGold multiplies Trade Gold by (Renown, Monument, Hall, town: Fishing.lua TCF:FishGoldMult)
function TCF:ProfGoldMult() return self.FishGoldMult and max(1, num(self:FishGoldMult())) or 1 end
-- Trade Gold a second from this cat's gathering spots, before Renown
function TCF:ProfRawIncome() return num(self:GatherIncome()) end
-- the cat's income as it really comes in (with Renown): what the prices are counted in
function TCF:ProfFullIncome() return self:ProfRawIncome() * self:ProfGoldMult() end
-- t (a kept state table: the garden, First Aid's, Cooking's) remembers the best full income since it was learned
function TCF:NoteBestIncome(t)
  if type(t) ~= "table" then return end
  local inc = self:ProfFullIncome()
  if inc > num(t.bestInc) then t.bestInc = inc end
end
-- what t's prices are counted in: the income now, never under half the best t has seen
function TCF:KeptPriceIncome(t)
  return max(self:ProfFullIncome(), TCF.PRICE_BEST_SHARE * num(type(t) == "table" and t.bestInc))
end
-- a price: max(fixed, secs x t's price income), in whole Trade Gold
function TCF:KeptPrice(t, fixed, secs)
  local p = max(fixed or 0, (secs or 0) * self:KeptPriceIncome(t))
  if p < 1e15 then p = math.ceil(p) end
  return p
end
-- "45 seconds", "20 minutes", "1 hour", "2.5 hours"
function TCF.IncomeDurText(s)
  s = num(s)
  if s < 90 then local n = floor(s + 0.5); return n == 1 and "1 second" or (n .. " seconds") end
  if s < 3570 then local n = floor(s / 60 + 0.5); return n == 1 and "1 minute" or (n .. " minutes") end
  local h = floor(s / 360 + 0.5) / 10
  if h >= 100 then return TCF.Commas(floor(h + 0.5)) .. " hours" end
  if h == floor(h) then return h == 1 and "1 hour" or string.format("%d hours", h) end
  return string.format("%.1f hours", h)
end
-- "about 20 minutes of your cat's income" for a price counted in t's price income, or nil for a cat that earns
-- next to nothing (a fixed price is then all it pays, and a time would mean nothing)
function TCF:IncomeCostText(t, cost)
  local inc = self:KeptPriceIncome(t)
  if inc < TCF.HERB_INCOME_FLOOR then return nil end
  return "about " .. TCF.IncomeDurText(num(cost) / inc) .. " of your cat's income"
end

local function G(self)
  local s = TCF:ProfState()
  s.garden = s.garden or { plots = {}, n = 3, up = {} }
  local g = s.garden
  if type(g.want) ~= "table" then g.want = {} end
  -- before 1.6.7 the gardener was one upgrade: that is rank 1
  if g.up.gardener and (g.gl or 0) < 1 then g.gl = 1 end
  return g, s
end
TCF.GardenState = G

-- the prices: the next plot, Bramble's rank k, a garden upgrade (an entry of TCF.GARDEN_UPGRADES), a seed
function TCF:PlotCost(n) return self:KeptPrice(G(self), 2e4 * 3 ^ (n - 3), TCF.GARDEN_PLOT_SECS[n]) end
function TCF:GardenerCost(k)
  local e = TCF.GARDENER[k]
  return e and self:KeptPrice(G(self), e.cost, TCF.GARDENER_SECS[k])
end
function TCF:GardenUpgradeCost(u) return self:KeptPrice(G(self), u.cost, TCF.GARDEN_UP_SECS[u.key]) end
-- a seed costs seconds of the cat's full income now (as it pays: TCF:HerbPay), at least the floor income
function TCF:SeedCost(sd)
  local c = TCF.SeedSecs(sd) * max(TCF.HERB_INCOME_FLOOR, self:ProfRawIncome()) * self:ProfGoldMult()
  if c < 1e15 then c = math.ceil(c) end   -- (whole Trade Gold, as the other prices: "4", not "3.97")
  return c
end
-- what one herb of a harvest pays now, before Renown (EarnGold adds it)
function TCF:HerbPay(sd) return TCF.HerbPaySecs(sd) * max(TCF.HERB_INCOME_FLOOR, self:ProfRawIncome()) end
-- what one herb harvested now sells for in the Bag, before Renown (its price is set at the harvest, like a fish)
function TCF:HerbSalePrice(sd) return TCF.HERB_SALE_SHARE * self:HerbPay(sd) end
-- what a rare herb found now sells for in the Bag, before Renown: its fixed value's share of the top seed's, times
-- what a herb of the top seed sells for now (Black Lotus is 1.33 Icecaps, as in 1.9.1). A fixed price here made a
-- Sungrass garden's Black Lotus worth about three times its harvests in the first days (notes/1.9.3/garden_prices.md).
function TCF:RareHerbSalePrice(key)
  local rh, top = TCF.RARE_BY_KEY[key], TCF.SEEDS[#TCF.SEEDS]
  local tm = TCF.MAT_BY_KEY[top[1]]
  if not (rh and tm and tm.value > 0) then return 0 end
  return rh.value / tm.value * self:HerbSalePrice(top)
end

function TCF:GardenerLevel()
  local g = G(self)
  return g.gl or 0
end

-- (1.9.1) garden plots with a crop ready to pick (the welcome back card says so; the gardener picks his own)
function TCF:GardenRipe()
  if not (self.ProfUnlocked and self:ProfUnlocked("herbalism")) then return 0 end
  local g = G(self)
  if (g.gl or 0) >= 1 then return 0 end
  local n = 0
  for i = 1, g.n or 0 do
    local p = g.plots[i]
    local sd = p and p.seed and TCF.SEED_BY_KEY[p.seed]
    if sd and (p.grown or 0) >= sd[4] then n = n + 1 end
  end
  return n
end

function TCF:GardenSpeed()
  local g = G(self)
  local m = 1
  if g.up.compost then m = m * 1.5 end
  if g.up.soil then m = m * 2 end
  if (g.gl or 0) >= 2 then m = m * 1.25 end
  return m * (self.FoodBuff and self:FoodBuff("garden") or 1)
end
-- how much more often rare herbs turn up
function TCF:RareMult()
  local g = G(self)
  local m = 1
  if g.up.moonwell then m = m * 2 end
  if (g.gl or 0) >= 5 then m = m * 2 end
  return m
end
local function waterMult(g) return g.up.rainbarrel and 3 or 1 end

function TCF:BuyPlot()
  local g = G(self)
  if g.n >= TCF.GARDEN_MAX_PLOTS then return false end
  if not self:SpendGold(self:PlotCost(g.n + 1)) then return false end
  g.n = g.n + 1
  self:MarkDirty()
  return true
end

-- hire or train the gardener: the next rank
function TCF:TrainGardener()
  local g = G(self)
  local nxt = TCF.GARDENER[(g.gl or 0) + 1]
  if not nxt then return false, "Bramble is already a Master Gardener." end
  local cost = self:GardenerCost((g.gl or 0) + 1)
  if not self:SpendGold(cost) then return false, "Not enough Trade Gold: " .. TCF.GoldStr(cost) .. "." end
  g.gl = (g.gl or 0) + 1
  g.up.gardener = true
  self:MarkDirty()
  return true
end

function TCF:BuyGardenUpgrade(key)
  local g = G(self)
  if key == "gardener" then
    if (g.gl or 0) >= 1 then return false end
    return self:TrainGardener()
  end
  for _, u in ipairs(TCF.GARDEN_UPGRADES) do
    if u.key == key and not g.up[key] and self:SpendGold(self:GardenUpgradeCost(u)) then g.up[key] = true; self:MarkDirty(); return true end
  end
  return false
end

local function canGrow(self, sd)
  return sd and self:ProfSkill("herbalism") >= sd[7]
end

function TCF:Plant(i, seedKey)
  local g = G(self)
  local sd = TCF.SEED_BY_KEY[seedKey]
  if not sd or i > g.n or (g.plots[i] and g.plots[i].seed) then return false end
  if not canGrow(self, sd) then return false, "Needs Herbalism skill " .. sd[7] .. " to plant " .. sd[2] .. "." end
  local cost = self:SeedCost(sd)
  if not self:SpendGold(cost) then return false, "Not enough Trade Gold: " .. sd[2] .. " seeds cost " .. TCF.GoldStr(cost) .. "." end
  g.plots[i] = { seed = seedKey, grown = 0 }
  g.want[i] = seedKey
  return true
end

-- the seed a plot grows from its next planting on (what it grows now, or what you picked for it)
function TCF:PlotWant(i)
  local g = G(self)
  local p = g.plots[i]
  return g.want[i] or (p and p.seed)
end

-- grow seedKey in plot i from its next harvest on (the gardener replants it with that)
function TCF:PlotSetNext(i, seedKey)
  local g = G(self)
  local sd = TCF.SEED_BY_KEY[seedKey]
  if not sd or i < 1 or i > g.n then return false end
  if not canGrow(self, sd) then return false, "Needs Herbalism skill " .. sd[7] .. " to grow " .. sd[2] .. "." end
  g.want[i] = seedKey
  self:MarkDirty()
  return true
end

-- dig up what grows in plot i (it is lost) and plant seedKey there now
function TCF:PlotDig(i, seedKey)
  local g = G(self)
  local sd = TCF.SEED_BY_KEY[seedKey]
  if not sd or i < 1 or i > g.n then return false end
  if not canGrow(self, sd) then return false, "Needs Herbalism skill " .. sd[7] .. " to plant " .. sd[2] .. "." end
  local cost = self:SeedCost(sd)
  if (self:ProfState().gold or 0) < cost then return false, "Not enough Trade Gold: " .. sd[2] .. " seeds cost " .. TCF.GoldStr(cost) .. "." end
  g.plots[i] = nil
  local ok, why = self:Plant(i, seedKey)
  self:MarkDirty()
  return ok, why
end

-- every plot grows seedKey from its next harvest on; empty plots are planted now (while affordable)
function TCF:GardenPlantAll(seedKey)
  local g = G(self)
  local sd = TCF.SEED_BY_KEY[seedKey]
  if not sd then return false end
  if not canGrow(self, sd) then return false, "Needs Herbalism skill " .. sd[7] .. " to grow " .. sd[2] .. "." end
  local planted = 0
  for i = 1, g.n do
    g.want[i] = seedKey
    if not (g.plots[i] and g.plots[i].seed) and self:Plant(i, seedKey) then planted = planted + 1 end
  end
  self:MarkDirty()
  return true, planted
end

local function harvest(self, g, s, i)
  local p = g.plots[i]
  local sd = TCF.SEED_BY_KEY[p.seed]
  local n = 1 + floor(self:ProfSkill("herbalism") / 100)
  if (g.gl or 0) >= 4 then n = n + 1 end
  if g.up.greenhouse then n = n * 2 end
  -- (1.9.0) Potting Soil from the mine (MineUses.lua): one more herb from each of the plot's next harvests
  local soil = type(g.soil) == "table" and tonumber(g.soil[i]) or 0
  if soil > 0 then
    n = n + 1
    g.soil[i] = soil > 1 and floor(soil) - 1 or nil
  end
  s.mats[sd[1]] = (s.mats[sd[1]] or 0) + n
  -- (1.9.3) the pay is seconds of the cat's income now, and the herbs' Bag price is set now too (Fishing.lua TCF:MatBankAdd)
  local pay = self:HerbPay(sd)
  if self.MatBankAdd then self:MatBankAdd(sd[1], TCF.HERB_SALE_SHARE * pay * n, n, s) end
  self:EarnGold(pay * n)
  local rare = sd.rare
  if rare then
    local chance = rare[2] * self:RareMult()
    if rare[1] == "lotus" then chance = (rare[2] + self:ProfSkill("herbalism") / 30000) * self:RareMult() end
    if random() < chance then
      s.mats[rare[1]] = (s.mats[rare[1]] or 0) + 1
      if self.MatBankAdd then self:MatBankAdd(rare[1], self:RareHerbSalePrice(rare[1]), 1, s) end   -- (1.9.3) priced now too
      g.rares = (g.rares or 0) + 1
      if rare[1] == "lotus" and not self.tradeQuiet then self.gardenMutation = true end
    end
  end
  g.harvests = (g.harvests or 0) + 1
  self:ProfSkillUp("herbalism", sd.teach or sd[7])
  local seed = p.seed
  g.plots[i] = nil
  return seed
end

-- Click a plot: plant the chosen seed, water it, or harvest it
function TCF:PlotClick(i, seedKey)
  local g, s = G(self)
  local p = g.plots[i]
  if not p or not p.seed then return self:Plant(i, seedKey or g.want[i]) end
  local sd = TCF.SEED_BY_KEY[p.seed]
  if p.grown >= sd[4] then
    harvest(self, g, s, i)
    self.db.stats.herbsHarvested = (self.db.stats.herbsHarvested or 0) + 1   -- (1.7.17) by hand, for the Green Paws quest
    self:MarkDirty(); return true
  end
  p.grown = min(sd[4], p.grown + self:WaterSeconds())  -- watering
  -- (1.9.3) Bramble now stays through a sale and picks a ripe crop at the next tick (a quarter of a second), so with
  -- Bramble hired the watering that ripens a crop picks it by hand: a plot can still be picked by hand (Green Paws)
  if (g.gl or 0) >= 1 and p.grown >= sd[4] then
    harvest(self, g, s, i)
    self.db.stats.herbsHarvested = (self.db.stats.herbsHarvested or 0) + 1
    self:MarkDirty()
  end
  return true
end
-- how many seconds of growing one watering click gives a plot (the Help guide says it)
function TCF:WaterSeconds()
  return 2 * waterMult(G(self)) * self:GardenSpeed()
end

-- Every key press in WoW waters the whole garden a little
function TCF:GardenTap()
  local g = G(self)
  local sp = self:GardenSpeed() * waterMult(g)
  for i = 1, g.n do
    local p = g.plots[i]
    if p and p.seed then p.grown = min(TCF.SEED_BY_KEY[p.seed][4], p.grown + 0.3 * sp) end
  end
end

-- the gardener pays for a seed (rank 3: one in three is free)
local function gardenerSeed(self, g, sd)
  if (g.gl or 0) >= 3 and random() < 1 / 3 then g.saved = (g.saved or 0) + 1; return true end
  return self:SpendGold(self:SeedCost(sd))
end

local function advance(self, dt, offline)
  local g, s = G(self)
  self:NoteBestIncome(g)   -- (1.9.3) prices never fall below half the best income since Herbalism opened
  local sp = self:GardenSpeed()
  local gardener = (g.gl or 0) >= 1
  for i = 1, g.n do
    local p = g.plots[i]
    if gardener and not (p and p.seed) then
      -- an empty plot with a seed to grow: the gardener plants it
      local sd = TCF.SEED_BY_KEY[g.want[i] or ""]
      if canGrow(self, sd) and gardenerSeed(self, g, sd) then
        g.plots[i] = { seed = sd[1], grown = 0 }
        p = g.plots[i]
      end
    end
    if p and p.seed then
      local sd = TCF.SEED_BY_KEY[p.seed]
      p.grown = p.grown + dt * sp
      if gardener then
        -- harvest every finished crop in this time and replant (with the plot's seed) while affordable
        local guard = 0
        while p and p.grown >= sd[4] and guard < 5000 do
          guard = guard + 1
          local over = p.grown - sd[4]
          local seed = harvest(self, g, s, i)
          local nextSd = TCF.SEED_BY_KEY[g.want[i] or seed]
          if not canGrow(self, nextSd) then nextSd = TCF.SEED_BY_KEY[seed] end
          g.want[i] = nextSd[1]
          if gardenerSeed(self, g, nextSd) then
            -- growth left over carries to the new crop
            g.plots[i] = { seed = nextSd[1], grown = over }
            p, sd = g.plots[i], nextSd
          else p = nil end
        end
      elseif p.grown > sd[4] then
        p.grown = sd[4]
      end
    end
  end
end

-- (1.9.3) Selling the business keeps the garden: plots, what grows in them, each plot's seed, the upgrades and
-- Bramble's ranks (they cost hours of income now). The sale closes Herbalism until 1B is earned again, and the
-- garden waits until then. Before 1.9.3 a sale took it all, and every run bought it again.
table.insert(TCF.PROF_MODULES, { key = "herbalism", advance = advance, reset = function(self, s) end })

---------------------------------------------------------------- test boosts
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  R("Garden", "gardenbramble", "Garden: Bramble to the next rank", function(self)
    local g = G(self)
    if (g.gl or 0) >= #TCF.GARDENER then return false end
    g.gl = (g.gl or 0) + 1; g.up.gardener = true
  end)
  R("Garden", "gardenall", "Garden: every plot and upgrade", function(self)
    local g = G(self)
    g.n = TCF.GARDEN_MAX_PLOTS
    for _, u in ipairs(TCF.GARDEN_UPGRADES) do g.up[u.key] = true end
  end, { all = true })
  R("Garden", "gardenprice1t", "Garden: prices at an income of 1T a second", function(self)
    -- the best income seen is set so the price income is at least 1T a second (garden, First Aid, Cooking)
    for _, t in ipairs({ G(self), self.AidState and (self:AidState()), self.CookState and (self:CookState()) }) do
      if type(t) == "table" then t.bestInc = max(num(t.bestInc), 1e12 / TCF.PRICE_BEST_SHARE) end
    end
  end)
  R("Garden", "gardenreset", "Garden: no plots past 3, no upgrades, no Bramble, best income cleared", function(self)
    local g = G(self)
    g.n, g.up, g.gl, g.bestInc = 3, {}, nil, nil
    for i = 4, TCF.GARDEN_MAX_PLOTS do g.plots[i] = nil; g.want[i] = nil end
  end)
end
