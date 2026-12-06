-- TapCatForever: Cross-Pollination (1.8.0), the Herbalism mini-game, and its incremental layer, the
-- Grove. This file is data only: the beds, the Hybrid Journal, the Grove upgrades, the Grove Mastery
-- perks and the reward numbers. The bed itself is GroveBed.lua (frame-free), the rules Grove.lua, the
-- drawing UI_Grove.lua and UI_GroveHub.lua.
--
-- API (TCF.GV namespace)
--   GV.BEDS[i]            { key, name, zone, run (Nectar this run), skill (Herbalism), mastery, mult
--                           (Nectar x), gold (extra income seconds on Fresh rounds), par (pollinations
--                           for an S-grade bed), herbs (seed keys), wasps, hornets, gusts, plague, drift,
--                           spread, golden2x, keep (the Grove Mastery rank that keeps it open) }
--   GV.HYBRIDS[i]         { key, name, icon, herbs = { a, b [, c] }, known, bed, triple, herb (a rare herb
--                           it can give), text }   GV.HYBRID_BY_KEY   GV.HybridFor(a, b [, c]) -> row
--   GV.UPGRADES[i]        { key, name, icon, base, growth, max, keep, needHive, text }   GV.UPGRADE_BY_KEY
--   GV.MASTERY[i]         { rank, text } the Grove Mastery perks
--   GV.Cost(key, level)   the Nectar price of the next level
local ADDON, TCF = ...
local floor, min, max = math.floor, math.min, math.max

local GV = TCF.GV or {}
TCF.GV = GV
GV.KEY = "grove"

---------------------------------------------------------------- numbers
GV.ROUND_SECS = 45
GV.FRESH_MAX, GV.FRESH_EVERY = 4, 3 * 3600
GV.GRADE_SECS = { S = 320, A = 220, B = 120, C = 60 }   -- Trade Gold: seconds of the cat's income
GV.SECS_MAX = 400                                       -- the most one round can pay
GV.AUTO_SECS = 60                                       -- a hive auto round
GV.GOLD_DAY = 3600                                      -- income seconds a day per cat
GV.SEEDS = { S = 3, A = 2, B = 1, C = 1 }               -- Blessed Seeds from a Fresh round
GV.SEEDS_DAY, GV.SEEDS_HOLD = 12, 12
GV.BLESS_RARE, GV.BLESS_RARE_CAP = 0.05, 0.30           -- a blessed harvest: +1 herb and +5 points of rare chance
GV.SWIFT_DAY, GV.VINE_DAY, GV.LOTUS_DAY, GV.LOTUS_ACCOUNT = 5, 2, 1, 3
GV.VINE_CHANCE, GV.LOTUS_CHANCE, GV.LOTUS_PITY = 0.25, 0.04, 25
GV.COINS_DAY = 15                                       -- TapCoins a day per account from the Grove
GV.FIRST_S_COINS = 5
GV.REP = { S = 20, A = 10 }
GV.REP_DAY = 250
GV.SKILL_ROLLS = 3                                      -- Herbalism skill-up rolls a round
GV.PRACTICE_ROLLS_DAY = 30                              -- practice rounds share 30 rolls a day per cat
GV.GROWTH_STEP = 0.025                                  -- garden growth per 3 journal entries
GV.SWARM_RUN, GV.SWARM_DIV, GV.SWARM_MIN = 1e6, 1e4, 10 -- RJ total = floor(sqrt(ever / 1e4)) = 10 x sqrt(ever / 1e6)
GV.SWARM_BED = 4                                        -- a Swarm needs Felwood's Herbalism (the bed where it opens)
GV.RJ_BONUS = 0.02                                      -- Nectar per Royal Jelly (additive)
GV.WARM_SECS, GV.COLD = 6 * 3600, 0.15                  -- the hive works fully for 6 h after a whole hand round, then at 15%
GV.HELPER_EVERY = 8                                     -- the helper bee pollinates a pair every 8 s
GV.GRADE_MULT = { S = 2, A = 1.6, B = 1.25, C = 1 }

-- the grades: score = (pollinations + 1.5 x crosses + 2 x golden) / the bed's par, less 0.03 a lost load
GV.GRADES = {
  { key = "S", name = "S", min = 0.90, secs = 320, mult = 2,    color = { 1, 0.82, 0.2 },   word = "Bountiful" },
  { key = "A", name = "A", min = 0.72, secs = 220, mult = 1.6,  color = { 0.74, 0.44, 1 },  word = "Blooming" },
  { key = "B", name = "B", min = 0.50, secs = 120, mult = 1.25, color = { 0.3, 0.65, 1 },   word = "Budding" },
  { key = "C", name = "C", min = 0,    secs = 60,  mult = 1,    color = { 0.55, 0.9, 0.55 }, word = "Sprouting" },
}

---------------------------------------------------------------- the beds (bed tiers)
GV.BEDS = {
  { key = "elwynn", name = "Elwynn Meadow", zone = "Elwynn Forest", run = 0, skill = 1, mult = 1, gold = 0, par = 28,
    herbs = { "peacebloom", "silverleaf", "earthroot", "mageroyal", "briarthorn" },
    wasps = 1, hornets = 0, gusts = false, plague = 0, drift = false, spread = 1, keep = 0,
    about = "A sunny meadow by Goldshire. One lazy wasp." },
  { key = "stv", name = "Stranglethorn Thicket", zone = "Stranglethorn Vale", run = 2500, skill = 125, mult = 3, gold = 20, par = 27,
    herbs = { "stranglekelp", "bruiseweed", "steelbloom", "kingsblood", "liferoot", "mageroyal", "briarthorn" },
    wasps = 3, hornets = 0, gusts = true, plague = 0, drift = false, spread = 1.05, keep = 2,
    about = "Jungle flowers, three wasps and dandelion gusts that push your bee aside." },
  { key = "ungoro", name = "Un'Goro Crater", zone = "Un'Goro Crater", run = 5e4, skill = 215, mult = 10, gold = 40, par = 25,
    herbs = { "fadeleaf", "goldthorn", "khadgar", "wintersbite", "firebloom", "purplelotus" },
    wasps = 3, hornets = 0, gusts = true, plague = 0, drift = false, spread = 1.3, keep = 4,
    about = "Flowers far apart in the crater's steam. Firebloom and Purple Lotus cross into Wildvine." },
  { key = "felwood", name = "Felwood", zone = "Felwood", run = 1e6, skill = 250, mult = 30, gold = 60, par = 20,
    herbs = { "sungrass", "arthastears", "blindweed", "ghostshroom", "dreamfoil", "gromsblood" },
    wasps = 1, hornets = 2, gusts = false, plague = 2, drift = false, spread = 1.3, keep = 6,
    about = "Felwood Hornets chase you and rotting Plaguebloom spoils your pollen. Sungrass and Dreamfoil can breed a Black Lotus." },
  { key = "moonglade", name = "Moonglade", zone = "Moonglade", run = 2.5e7, skill = 290, mastery = 3, mult = 100, gold = 80, par = 23,
    herbs = { "sansam", "silversage", "icecap", "sungrass", "dreamfoil" },
    wasps = 2, hornets = 1, gusts = false, plague = 0, drift = true, spread = 1.2, keep = nil, golden2x = true,
    about = "Moonlit flowers drift by Lake Elune'ara. Golden Pollen counts double here." },
}
GV.BED_BY_KEY = {}
for i, b in ipairs(GV.BEDS) do b.index = i; GV.BED_BY_KEY[b.key] = b end

-- the glow colour of a bed's first, second and third species (a pollen load shows it too)
GV.SPECIES_COLORS = { { 1, 0.80, 0.25 }, { 0.40, 0.78, 1 }, { 1, 0.48, 0.80 } }
GV.CROSS_COLOR, GV.GOLD_COLOR = { 0.78, 0.45, 1 }, { 1, 0.9, 0.35 }

---------------------------------------------------------------- the Hybrid Journal (12 crosses)
-- known = shown from the start; the other 9 are found by trying pairings. A triple needs the
-- Wildflower Meadow at level 2 (carry a hybrid flower's pollen to a third species).
GV.HYBRIDS = {
  { key = "swift", name = "Swiftthistle", icon = "INV_Misc_Herb_04", herbs = { "mageroyal", "briarthorn" }, known = true, bed = 1, herb = "swiftthistle",
    text = "Every Mageroyal and Briarthorn cross on a Fresh round brings a Swiftthistle (5 a day)." },
  { key = "vine", name = "Wildvine", icon = "INV_Misc_Herb_02", herbs = { "firebloom", "purplelotus" }, known = true, bed = 3, herb = "wildvine",
    text = "A Fresh round with a Firebloom and Purple Lotus cross has a 25% chance of a Wildvine (2 a day)." },
  { key = "lotus", name = "Black Lotus", icon = "INV_Misc_Herb_BlackLotus", herbs = { "sungrass", "dreamfoil" }, known = true, bed = 4, herb = "lotus",
    text = "An A or S Fresh round with a Sungrass and Dreamfoil cross has a 4% chance of a Black Lotus, and one is sure after 25 tries (1 a day, 3 a day for the account)." },
  { key = "moonpetal", name = "Moonpetal Lily", icon = "INV_Misc_Flower_04", herbs = { "silverleaf", "mageroyal" }, bed = 1,
    text = "A pale lily that only opens under the moon, sold by herbalists in Darnassus." },
  { key = "gravemoss", name = "Grave Moss", icon = "INV_Misc_Herb_09", herbs = { "silverleaf", "earthroot" }, bed = 1,
    text = "Damp moss of the kind that grows in Raven Hill Cemetery." },
  { key = "snapvine", name = "Snapvine", icon = "INV_Misc_Herb_05", herbs = { "kingsblood", "liferoot" }, bed = 2,
    text = "A jungle creeper from the ruins of Zul'Gurub. It snaps at your bee." },
  { key = "gloomweed", name = "Gloom Weed", icon = "INV_Misc_Herb_06", herbs = { "bruiseweed", "steelbloom" }, bed = 2,
    text = "A grey weed the Forsaken apothecaries collect in Silverpine Forest." },
  { key = "bloodpetal", name = "Bloodpetal", icon = "INV_Misc_Flower_03", herbs = { "goldthorn", "khadgar" }, bed = 3,
    text = "The red sprout of Un'Goro Crater that the Marshal's Refuge pays for." },
  { key = "dragonbreath", name = "Night Dragon's Breath", icon = "INV_Mushroom_01", herbs = { "gromsblood", "ghostshroom" }, bed = 4,
    text = "A Felwood fruit that heals the body and mind." },
  { key = "windblossom", name = "Windblossom Berries", icon = "INV_Misc_Food_19", herbs = { "peacebloom", "earthroot", "mageroyal" }, bed = 1, triple = true,
    text = "A triple cross. Sweet berries that grow wild in Felwood." },
  { key = "whipper", name = "Whipper Root Tuber", icon = "INV_Misc_Root_01", herbs = { "stranglekelp", "bruiseweed", "kingsblood" }, bed = 2, triple = true,
    text = "A triple cross. The Timbermaw furbolgs swear by it." },
  { key = "morrowgrain", name = "Morrowgrain", icon = "INV_Misc_Herb_14", herbs = { "sansam", "silversage", "icecap" }, bed = 5, triple = true,
    text = "A triple cross. The grain the Cenarion Circle grows in Moonglade." },
}
GV.HYBRID_BY_KEY = {}
local hybridIndex = {}
local function idKey(list)
  local t = {}
  for i, k in ipairs(list) do t[i] = k end
  table.sort(t)
  return table.concat(t, "+")
end
GV.PairKey = function(a, b, c) return idKey(c and { a, b, c } or { a, b }) end
for i, h in ipairs(GV.HYBRIDS) do
  h.index = i
  GV.HYBRID_BY_KEY[h.key] = h
  hybridIndex[idKey(h.herbs)] = h
end
function GV.HybridFor(a, b, c)
  if not (a and b) then return nil end
  return hybridIndex[GV.PairKey(a, b, c)]
end
GV.SECRETS = 0
for _, h in ipairs(GV.HYBRIDS) do if not h.known then GV.SECRETS = GV.SECRETS + 1 end end

---------------------------------------------------------------- the Grove upgrades (Nectar)
-- cost = base x growth ^ level. keep: kept through a Swarm. needHive: sold once the Bee Hive is built.
GV.UPGRADES = {
  { key = "wings", name = "Busy Wings", icon = "Spell_Nature_InsectSwarm", base = 15, growth = 1.6, max = nil,
    text = "x1.10 Nectar from every pollination and golden flower, compounding. It never stops." },
  { key = "sweet", name = "Sweet Nectar", icon = "INV_Drink_04", base = 25, growth = 2.2, max = 5,
    text = "Pollen fades 15% more slowly a level (6 seconds, about 12 at level 5)." },
  { key = "bigger", name = "Bigger Bumblebee", icon = "INV_Misc_Bag_10", base = 40, growth = 4, max = 3,
    text = "Carry one more pollen load a level (3, up to 6)." },
  { key = "magnet", name = "Pollen Magnet", icon = "Spell_Nature_Polymorph", base = 150, growth = 3, max = 2,
    text = "Collect pollen in 0.3 seconds, then 0.2, and reach flowers from a little further away." },
  { key = "comb", name = "Honeycomb", icon = "INV_Misc_Food_14", base = 60, growth = 1.8, max = 10,
    text = "x1.2 Nectar from every cross, compounding." },
  { key = "waggle", name = "Waggle Dance", icon = "Spell_Nature_Swiftness", base = 400, growth = 3, max = 3,
    text = "Pollinations within 1.5 seconds of each other chain: +5% Nectar a link, up to +20%, +35% or +50%." },
  { key = "hive", name = "Bee Hive", icon = "INV_Misc_Food_09", base = 500, growth = 1, max = 1, seen = true,
    text = "A helper bee joins your rounds and pollinates a pair every 8 seconds. The hive also makes Nectar while you're away, and uses a Fresh round that would go to waste." },
  { key = "workers", name = "Worker Bees", icon = "Spell_Nature_InsectSwarm", base = 300, growth = 1.7, max = 20, needHive = true,
    text = "The hive works a little harder: +0.1% of your hand rate a worker (the hive starts at 0.5%)." },
  { key = "queen", name = "Queen's Favor", icon = "INV_Crown_01", base = 1500, growth = 2, max = 10, needHive = true,
    text = "x1.04 hive output a level, compounding (the Grove Mastery cap still holds)." },
  { key = "cellar", name = "Nectar Cellar", icon = "INV_Drink_13", base = 1000, growth = 2.5, max = 4, needHive = true,
    text = "The hive keeps filling for 8 hours after you last visited, +4 hours a level (24 at most)." },
  { key = "smoke", name = "Smoke Pot", icon = "Spell_Fire_SelfDestruct", base = 800, growth = 4, max = 2,
    text = "Level 1: a wasp knocks off a load only half the time. Level 2: a smoke pot in the bed calms every wasp and hornet for 5 seconds, once a round." },
  { key = "meadow", name = "Wildflower Meadow", icon = "INV_Misc_Flower_02", base = 5000, growth = 10, max = 2,
    text = "Level 1: a third flower in every bed and one more cross a round. Level 2: Triple Cross, carry a hybrid's pollen to the third flower for x1.5 cross Nectar." },
  { key = "golden", name = "Golden Pollen", icon = "INV_Misc_Dust_02", base = 20000, growth = 8, max = 2,
    text = "A golden flower blooms once a round (twice at level 2). Its pollen never fades and is worth 25 pollinations." },
  { key = "lore", name = "Hybrid Lore", icon = "INV_Misc_Book_11", base = 1000, growth = 2.5, max = 9, keep = true,
    text = "Shows one flower of a secret pairing you haven't found. You still have to make the cross. Never lost to a Swarm." },
}
GV.UPGRADE_BY_KEY = {}
for i, u in ipairs(GV.UPGRADES) do u.index = i; GV.UPGRADE_BY_KEY[u.key] = u end
function GV.Cost(key, level)
  local u = GV.UPGRADE_BY_KEY[key]
  if not u then return nil end
  level = level or 0
  if u.max and level >= u.max then return nil end
  return floor(u.base * u.growth ^ level + 0.5)
end

---------------------------------------------------------------- Grove Mastery (ranks 1-20 from Royal Jelly)
GV.MASTERY = {
  { rank = 1,  text = "Start every run with the Bee Hive." },
  { rank = 2,  text = "Stranglethorn Thicket stays open." },
  { rank = 3,  text = "Moonglade can open." },
  { rank = 4,  text = "Un'Goro Crater stays open." },
  { rank = 5,  text = "Start every run with Bigger Bumblebee 1." },
  { rank = 6,  text = "Felwood stays open (a Swarm still needs 1M Nectar this run)." },
  { rank = 8,  text = "Keep your Nectar Cellar level." },
  { rank = 10, text = "Title: the Beekeeper. Fresh rounds every 2 h 45 min. A Monument beehive." },
  { rank = 12, text = "Store one more Fresh round." },
  { rank = 15, text = "The Bee Swarm back effect." },
  { rank = 18, text = "Fresh rounds come back every 2 h 30 min." },
  { rank = 20, text = "Title: the Royal Apiarist. Golden Pollen Dust. A Monument flower wreath." },
}
GV.MASTERY_MAX = 20
function GV.MasteryRank(rj) return min(GV.MASTERY_MAX, floor(math.sqrt(math.max(0, tonumber(rj) or 0) / 10) + 1e-9)) end
function GV.MasteryNeed(rank) return 10 * rank * rank end

---------------------------------------------------------------- journal rewards (every 3 entries)
GV.JOURNAL_STEPS = {
  { n = 3,  item = "head_grove_crown", text = "Peacebloom Flower Crown, +2.5% garden growth" },
  { n = 6,  item = "head_grove_moon",  text = "Moonpetal Flower Crown, +2.5% garden growth" },
  { n = 9,  item = "fx_grove_pollen",  text = "Pollen Dust effect, +2.5% garden growth" },
  { n = 12, title = "Keeper of the Grove", text = "Title: Keeper of the Grove, +2.5% garden growth" },
}
