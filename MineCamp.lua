-- TapCatForever: the Fargodeep Claim's camp (1.9.0, milestone M3). Frame-free, like Mine.lua: the screen
-- (UI_MineCamp.lua) draws what this file decides.
--   The camp stands on the surface by the mine mouth and belongs to the whole account (db.mine), like the
--   mine. Its four buildings go up level by level (design 7.5): the Home (Tent, Timber Cabin, Stone Lodge:
--   4, 10 and 16 decor slots), the Smelter (Clay Furnace, Brick Furnace, Dwarven Forge), the Kiln and the
--   Mason's Bench. The camp unlocks stations, and (1.9.1, M6) as it grows into a town every cat's professions earn
--   more Trade Gold, up to +5% (the town bonus, MineStops.lua; 1.9.0 said the camp gives no power).
--   Projects: the builds, the picks (made at the Smelter, design 5), the upgrade lines (Whetstone at the
--   Mason's Bench, Helmet Lamp at the Kiln, Strong Haft at the Smelter) and the decor. Any cat hands in
--   toward a project from its own Bag, in parts, the way Weekly Commissions work: what was handed in
--   stays with the project (db.mine.paid) until the rest comes, from this cat or another.
--   Refining (design 7.1): one click makes one batch, "Make all" as many as the Bag allows but what the NEXT
--   build or pick still needs (M5 review: MN.RefineAll). Any cat, no
--   skill, no cooldown, no timer.
--   Decor: ten pieces for looks only, placed in the Home's slots. Some need a blueprint from a landmark
--   chest, some a station's level 2 (Glazed Tiles at the Kiln, statues at the Mason's Bench).
--   Send to cat: mine goods (only those) move to another of the account's cats for free.
--
--   TCF:MineHandIn(pkey) -> handed, done, why    TCF:MineRefine(rkey, "all" | n) -> batches, why
--   (Make all keeps what the NEXT build or pick needs: MN.RefineAll)
--   TCF:MinePlaceDecor(key, slot) -> slot, why    TCF:MineTakeDown(slot)
--   TCF:MineSendToCat(class, key, n) -> moved, why
--   MN.Project(sv, pkey) -> def, why ("done", "locked" text or nil when it can be worked on)
--   MN.ProjectCost(sv, def) -> cost    MN.Paid(sv, pkey, mat)    MN.CampSlots(sv)    MN.RefineReady(sv, r)
local ADDON, TCF = ...
local MN = TCF.MINE
local floor, min, max, ceil = math.floor, math.min, math.max, math.ceil

---------------------------------------------------------------- refining (design 7.1)
-- station and lvl: the building and the level that makes it. ins: what one batch takes; out, n: what it
-- makes. Ore smelts one for one, as in Classic; Bronze is Copper and Tin making 2.
MN.REFINE = {}
MN.REFINE_BY_KEY = {}
local function refine(key, station, lvl, ins, out, n, name)
  local r = { key = key, station = station, lvl = lvl, ins = ins, out = out, n = n, name = name }
  MN.REFINE[#MN.REFINE + 1] = r
  MN.REFINE_BY_KEY[key] = r
  return r
end
-- the Smelter: the Clay Furnace (copper, tin, bronze), the Brick Furnace (up to truesilver), the Dwarven
-- Forge (thorium). No Arcanite, so the Blacksmithing daily material stays as scarce as it is.
refine("bar_copper",     "smelter", 1, { mn_copper = 1 },                  "mn_bar_copper", 1)
refine("bar_tin",        "smelter", 1, { mn_tin = 1 },                     "mn_bar_tin", 1)
refine("bar_bronze",     "smelter", 1, { mn_bar_copper = 1, mn_bar_tin = 1 }, "mn_bar_bronze", 2)
refine("bar_silver",     "smelter", 2, { mn_silver = 1 },                  "mn_bar_silver", 1)
refine("bar_iron",       "smelter", 2, { mn_iron = 1 },                    "mn_bar_iron", 1)
refine("bar_steel",      "smelter", 2, { mn_bar_iron = 1, mn_coal = 1 },   "mn_bar_steel", 1)
refine("bar_gold",       "smelter", 2, { mn_gold = 1 },                    "mn_bar_gold", 1)
refine("bar_mithril",    "smelter", 2, { mn_mithril = 1 },                 "mn_bar_mithril", 1)
refine("bar_truesilver", "smelter", 2, { mn_truesilver = 1 },              "mn_bar_truesilver", 1)
refine("bar_thorium",    "smelter", 3, { mn_thorium = 1 },                 "mn_bar_thorium", 1)
-- (v2, step 4) the Magma Halls' and the Molten Core's ore, at the Dwarven Forge too
refine("bar_sulfuron",   "smelter", 3, { mn_sulfuron = 1 },                "mn_bar_sulfuron", 1)
refine("bar_elementium", "smelter", 3, { mn_elementium = 1 },              "mn_bar_elementium", 1)
-- the Kiln
refine("brick",  "kiln", 1, { mn_clay = 2, mn_coal = 1 },     "mn_brick", 4)
refine("glass",  "kiln", 1, { mn_sand = 3, mn_coal = 1 },     "mn_glass", 2)
refine("candle", "kiln", 1, { mn_clay = 1, mn_coal = 1 },     "mn_candle", 2)
refine("tile",   "kiln", 2, { mn_brick = 2, mn_glass = 1 },   "mn_tile", 2)
-- the Mason's Bench: Cut Stone from 3 Rough, 2 Coarse or 1 of any deeper stone
refine("cut_rough",     "mason", 1, { mn_rough = 3 },     "mn_cutstone", 1, "Cut Stone from Rough Stone")
refine("cut_coarse",    "mason", 1, { mn_coarse = 2 },    "mn_cutstone", 1, "Cut Stone from Coarse Stone")
refine("cut_heavy",     "mason", 1, { mn_heavy = 1 },     "mn_cutstone", 1, "Cut Stone from Heavy Stone")
refine("cut_solid",     "mason", 1, { mn_solid = 1 },     "mn_cutstone", 1, "Cut Stone from Solid Stone")
refine("cut_dense",     "mason", 1, { mn_dense = 1 },     "mn_cutstone", 1, "Cut Stone from Dense Stone")
refine("cut_blackrock", "mason", 1, { mn_blackrock = 1 }, "mn_cutstone", 1, "Cut Stone from Blackrock")
refine("cut_scorched",  "mason", 1, { mn_scorched = 1 },  "mn_cutstone", 1, "Cut Stone from Scorched Stone")
refine("cut_corestone", "mason", 1, { mn_corestone = 1 }, "mn_cutstone", 1, "Cut Stone from Core Stone")
refine("mortar",  "mason", 1, { mn_sand = 1, mn_gravel = 1, mn_clay = 1 },       "mn_mortar", 1)
refine("soil",    "mason", 1, { mn_dirt = 6, mn_clay = 2, mn_fibre = 2 },         "mn_soil", 1)
refine("lantern", "mason", 1, { mn_bar_iron = 1, mn_glass = 1, mn_coal = 1 },     "mn_lantern", 1)
for _, r in ipairs(MN.REFINE) do
  if not r.name then local m = MN.MAT[r.out]; r.name = m and m.name or r.out end
end
-- (v2, step 5) each Deep's bars (one ore a bar, at the Dwarven Forge) and its stone cut into Cut Stone (one for one,
-- at the Mason's Bench), made when first asked for: MN.REFINE_BY_KEY["bar_d6"], ["cut_d6"]. MN.REFINE keeps the
-- fixed list; MN.DeepRefines(k) gives a Deep's two.
local deepRefine, deepRefineN = {}, 0
local function buildDeepRefine(key)
  local kind, k = key:match("^(%a+)_d(%d+)$")
  k = tonumber(k)
  if not k or k < 1 or k > MN.DEEP_LAST or (kind ~= "bar" and kind ~= "cut") then return nil end
  local r
  if kind == "bar" then
    local out = MN.DeepMatKey(k, "bar")
    r = { key = key, station = "smelter", lvl = 3, ins = { [MN.DeepMatKey(k, "ore")] = 1 }, out = out, n = 1, deep = k }
    r.name = MN.MAT[out].name
  else
    local st = MN.DeepMatKey(k, "stone")
    r = { key = key, station = "mason", lvl = 1, ins = { [st] = 1 }, out = "mn_cutstone", n = 1, deep = k }
    r.name = "Cut Stone from " .. MN.MAT[st].name
  end
  return r
end
setmetatable(MN.REFINE_BY_KEY, { __index = function(t, key)
  if type(key) ~= "string" then return nil end
  local r = deepRefine[key]
  if r then return r end
  r = buildDeepRefine(key)
  if r then
    if deepRefineN >= 512 then deepRefine, deepRefineN = {}, 0 end
    deepRefine[key] = r
    deepRefineN = deepRefineN + 1
  end
  return r
end })
function MN.DeepRefines(k) return MN.REFINE_BY_KEY["bar_d" .. k], MN.REFINE_BY_KEY["cut_d" .. k] end
-- the first recipe that makes a good (a Deep's bar: its own)
local FIRST_BY_OUT
function MN.RefineFor(out)
  if not FIRST_BY_OUT then
    FIRST_BY_OUT = {}
    for _, r in ipairs(MN.REFINE) do if not FIRST_BY_OUT[r.out] then FIRST_BY_OUT[r.out] = r end end
  end
  local r = FIRST_BY_OUT[out]
  if r then return r end
  local k, kind = MN.DeepOf(out)
  if k and kind == "bar" then return MN.REFINE_BY_KEY["bar_d" .. k] end
  return nil
end

---------------------------------------------------------------- decor (design 7.5: ten pieces, looks only)
-- bp: the blueprint a landmark chest gives (MN.LANDMARKS); station, lvl: where it is made. max: how many
-- the camp can have (the Miner's Statue is one of a kind). The Miner's Statue copies the look of the cat
-- that is shown (UI_MineCamp.lua gilds the vector cat).
MN.DECOR = {
  { key = "lamp_post",      name = "Lamp Post",        station = "mason", lvl = 1, cost = { mn_bar_iron = 6, mn_bar_silver = 2, mn_lantern = 1 } },
  { key = "brick_path",     name = "Brick Path",       station = "kiln",  lvl = 2, bp = "brick_path",
    cost = { mn_brick = 30, mn_tile = 6, mn_mortar = 4 } },
  { key = "flagstone_path", name = "Flagstone Path",   station = "mason", lvl = 1, bp = "flagstone_path", cost = { mn_cutstone = 20, mn_mortar = 6, mn_flint = 10 } },
  { key = "cart_planter",   name = "Ore-Cart Planter", station = "mason", lvl = 1, bp = "cart_planter",
    cost = { mn_bar_iron = 10, mn_soil = 4, mn_fibre = 10 } },
  { key = "anvil",          name = "Anvil",            station = "smelter", lvl = 2, bp = "anvil", cost = { mn_bar_iron = 30, mn_bar_steel = 6 } },
  { key = "kobold_statue",  name = "Kobold Statue",    station = "mason", lvl = 2, bp = "kobold_statue", cost = { mn_cutstone = 30, mn_candle = 4 } },
  { key = "titan_pillar",   name = "Titan Pillar",     station = "mason", lvl = 2, bp = "titan_pillar",
    cost = { mn_cutstone = 60, mn_solid = 40, mn_bar_mithril = 6 } },
  { key = "flower_bed",     name = "Flower Bed",       station = "mason", lvl = 1,
    cost = { mn_soil = 4, mn_brick = 10, peacebloom = 10, silverleaf = 10 } },
  { key = "fish_pond",      name = "Fish Pond",        station = "kiln",  lvl = 2, bp = "fish_pond",
    cost = { mn_clay = 40, mn_glass = 10, mn_tile = 10, mn_worm = 10, smallfish = 5 } },
  { key = "miner_statue",   name = "Miner's Statue",   station = "mason", lvl = 2, max = 1, art = "plinth",
    cost = { mn_bar_gold = 20, mn_diamond = 1, mn_cutstone = 40 } },
  -- (v2, step 4) the blueprints of the abandoned smeltery (the Magma Halls) and the Firelord's Seal (the Molten Core)
  { key = "ember_brazier",  name = "Ember Brazier",    station = "smelter", lvl = 3, bp = "ember_brazier",
    cost = { mn_scorched = 40, mn_bar_sulfuron = 10, mn_fierycore = 1 } },
  { key = "firelord_sigil", name = "Firelord's Sigil", station = "mason", lvl = 2, bp = "firelord_sigil",
    cost = { mn_corestone = 40, mn_bar_elementium = 10, mn_lavacore = 1 } },
  -- (v2, step 7) the Claim Journal's duplicates: Old Curios behind glass (proposal 4.1)
  { key = "display_case",   name = "Display Case",     station = "mason", lvl = 1, cost = { mn_oldcurio = 5, mn_glass = 6, mn_cutstone = 8 } },
  { key = "grand_case",     name = "Grand Display Case", station = "mason", lvl = 2,
    cost = { mn_oldcurio = 15, mn_glass = 12, mn_cutstone = 20, mn_bar_gold = 4 } },
}
MN.DECOR_BY_KEY = {}
for _, d in ipairs(MN.DECOR) do d.art = d.art or d.key; MN.DECOR_BY_KEY[d.key] = d end
MN.SLOTS_MAX = 16

---------------------------------------------------------------- projects: builds, picks, upgrades, decor
-- every project has a key of its own (made once here, so nothing makes a string while the screen runs):
-- "b:smelter:2" a build, "p:3" a pick, "u:lamp:2" an upgrade rank (the Whetstone's ranks are for the pick
-- the camp has now), "d:anvil" a decor piece (made again and again, up to its max).
MN.PROJECTS = {}
local function project(def) MN.PROJECTS[def.pkey] = def; return def end
for _, b in ipairs(MN.CAMP) do
  for lvl, lv in ipairs(b.levels) do
    if lv.cost then
      lv.pkey = "b:" .. b.key .. ":" .. lvl
      project({ pkey = lv.pkey, kind = "build", b = b, lvl = lvl, name = lv.name, cost = lv.cost })
    end
  end
end
for i, p in ipairs(MN.PICKS) do
  if p.cost then
    p.pkey = "p:" .. i
    project({ pkey = p.pkey, kind = "pick", pick = i, name = p.name, cost = p.cost })
  end
end
-- (v2, step 5) a Deep pick's project ("p:9" is Deep 1's pick) is made when first asked for (MN.PROJECTS keeps the
-- fixed ones, so a loop over it never meets a Deep pick: TCF:MineAsked asks for the next one on its own)
local deepProj, deepProjN = {}, 0
setmetatable(MN.PROJECTS, { __index = function(_, pkey)
  if type(pkey) ~= "string" then return nil end
  -- (v2, step 6) a Forge Star, "s:3:2" (star 2 of pick 3): MineLadder.lua's MN.StarDef
  local si, sj = pkey:match("^s:(%d+):(%d)$")
  if si then return MN.StarDef and MN.StarDef(tonumber(si), tonumber(sj)) or nil end
  local i = tonumber(pkey:match("^p:(%d+)$"))
  if not i or i <= MN.NAMED_PICKS then return nil end
  local p = MN.Pick(i)
  if not p then return nil end
  local def = deepProj[i]
  if def and def.name == p.name then return def end
  if deepProjN >= 256 then deepProj, deepProjN = {}, 0 end
  def = { pkey = pkey, kind = "pick", pick = i, name = p.name, cost = p.cost, deep = p.deep }
  deepProj[i] = def
  deepProjN = deepProjN + 1
  return def
end })
for _, u in ipairs(MN.UPGRADES) do
  u.pkeys = {}
  for rank = 1, u.ranks do
    u.pkeys[rank] = "u:" .. u.key .. ":" .. rank
    project({ pkey = u.pkeys[rank], kind = "upgrade", up = u, rank = rank, name = u.name .. ", rank " .. rank, cost = u.costs and u.costs[rank] })
  end
end
for _, d in ipairs(MN.DECOR) do
  d.pkey = "d:" .. d.key
  project({ pkey = d.pkey, kind = "decor", decor = d, name = d.name, cost = d.cost })
end

local STATION_NAME = {}
for _, b in ipairs(MN.CAMP) do STATION_NAME[b.key] = b end
-- "the Brick Furnace", "the Kiln, level 2"
function MN.LevelName(bkey, lvl)
  local b = STATION_NAME[bkey]
  local lv = b and b.levels[lvl]
  return lv and ("the " .. lv.name) or ""
end
-- the cost of a project as it stands (the Whetstone's follows the pick)
function MN.ProjectCost(sv, def)
  if def.kind == "upgrade" and def.up.key == "whet" then
    return MN.WhetCost((MN.PickOf(sv)), def.rank)
  end
  return def.cost
end
-- what the account has of an upgrade line now
local function rankOf(sv, key) return tonumber(sv.up and sv.up[key]) or 0 end
MN.RankOf = rankOf

---------------------------------------------------------------- (1.9.1, M4) Trade Gold costs
-- The camp's buildings and levels and the pick upgrades (the Whetstone, the Helmet Lamp, the Strong Haft) take Trade Gold
-- on top of their dug goods. Picks, Forge Stars and decor take goods only. Every gold cost is a number of seconds of the
-- paying cat's own income (TCF:MineIncomeNow: its spots' Trade Gold a second with Renown and the Monument, never under
-- MN.SELL_FLOOR), like Gilly's prices and the by-hand clicks: so it is in reach at every stage (an hour of income is about
-- seven minutes of clicking by hand) and a late cat's savings never stand in for the goods, which still have to be dug.
-- The gold is paid when the last goods are in, by the cat that finishes it. The Clay Furnace, the first thing a new cat
-- builds, takes none, so the first minutes never wait on Trade Gold.
MN.GOLD_SECS = {
  ["b:home:2"] = 300, ["b:home:3"] = 2400,
  ["b:smelter:2"] = 600, ["b:smelter:3"] = 1800,
  ["b:kiln:1"] = 120, ["b:kiln:2"] = 900,
  ["b:mason:1"] = 120, ["b:mason:2"] = 1200,
  ["b:anvil:1"] = 3600,
  ["b:assay:1"] = 3600, ["b:assay:2"] = 5400, ["b:assay:3"] = 7200,
  ["u:lamp:1"] = 300, ["u:lamp:2"] = 900, ["u:lamp:3"] = 2400,
  ["u:haft:1"] = 300, ["u:haft:2"] = 1200, ["u:haft:3"] = 3000,
}
-- a Whetstone rank: 20 x the rank x the pick's number to the 1.5 (tidied to 10 seconds), at most two hours: the Old Kobold
-- Pick's first rank 20 seconds, the Shadowforge Pick's fifth about 25 minutes, a Deep pick's two hours at the most
MN.WHET_GOLD, MN.WHET_GOLD_MAX = 20, 7200
function MN.WhetGoldSecs(pickIndex, rank)
  local s = MN.WHET_GOLD * rank * max(1, tonumber(pickIndex) or 1) ^ 1.5
  return min(MN.WHET_GOLD_MAX, max(10, floor(s / 10 + 0.5) * 10))
end
-- the seconds of income a project takes (0: goods only)
function MN.ProjectGoldSecs(sv, def)
  if not def then return 0 end
  if def.kind == "upgrade" and def.up.key == "whet" then
    local _, i = MN.PickOf(sv)
    return MN.WhetGoldSecs(i, def.rank)
  end
  return MN.GOLD_SECS[def.pkey] or 0
end
-- this cat's real Trade Gold a second (what its spots earn with Renown and the Monument; MN.SELL_FLOOR at the least)
function TCF:MineIncomeNow()
  local g = self:MineSellIncome() * self:MineSellMult()
  if g ~= g or g < MN.SELL_FLOOR then g = MN.SELL_FLOOR end
  return g
end
-- the Trade Gold a project takes from this cat now (whole Trade Gold), and its seconds
function TCF:MineProjectGold(sv, def)
  local secs = MN.ProjectGoldSecs(sv, def)
  if secs <= 0 then return 0, 0 end
  local g = secs * self:MineIncomeNow()
  if g < 1e15 then g = ceil(g) end
  return g, secs
end
-- how long a stretch of time is, said plainly: "45 seconds", "10 minutes", "1 hour", "2.5 hours"
function MN.DurText(s)
  s = max(0, tonumber(s) or 0)
  if s < 90 then local n = floor(s + 0.5); return n == 1 and "1 second" or (n .. " seconds") end
  if s < 3570 then local n = floor(s / 60 + 0.5); return n == 1 and "1 minute" or (n .. " minutes") end
  local h = floor(s / 360 + 0.5) / 10
  if h == floor(h) then return h == 1 and "1 hour" or (string.format("%d hours", h)) end
  return string.format("%.1f hours", h)
end
-- (the screen) a project's Trade Gold now: gold, seconds, whether this cat has it
function TCF:MineGoldNow(sv, def)
  local g, secs = self:MineProjectGold(sv, def)
  return g, secs, (tonumber(self:ProfState().gold) or 0) >= g
end
-- (1.9.1, M8) whether this cat's spots earn at least MN.SELL_FLOOR a second: below it (a new cat that has only dug, or
-- one with a few first spots: one earns 0.2) its gold costs are priced at the floor, so "about 2 minutes of this cat's
-- income" would not be true
function TCF:MineEarnsGold()
  local g = tonumber(self:GatherIncome()) or 0
  return g == g and g >= MN.SELL_FLOOR
end
MN.GOLD_FROM = "Your professions' gathering spots earn it, and Gilly buys your goods."
MN.GOLD_FROM_SHORT = "Your professions' spots earn it."   -- (the status line has one line)
-- "about 10 minutes of this cat's income", or "from your professions' gathering spots" for a cat under the floor
function TCF:MineGoldSource(secs)
  if self:MineEarnsGold() then return "about " .. MN.DurText(secs) .. " of this cat's income" end
  return "from your professions' gathering spots"
end
-- "Everything is in but the Trade Gold: 1.2K (about 10 minutes of this cat's income). This cat has 800."
function TCF:MineGoldWhy(sv, def)
  local g, secs = self:MineProjectGold(sv, def)
  local have = tonumber(self:ProfState().gold) or 0
  if not self:MineEarnsGold() then
    return string.format("Everything is in but the Trade Gold: %s. This cat has %s. %s", TCF.FormatBig(g), TCF.FormatBig(floor(have)), MN.GOLD_FROM_SHORT)
  end
  return string.format("Everything is in but the Trade Gold: %s (about %s of this cat's income). This cat has %s.",
    TCF.FormatBig(g), MN.DurText(secs), TCF.FormatBig(floor(have)))
end
-- the decor slots the Home has
function MN.CampSlots(sv)
  local b = STATION_NAME.home
  local lv = b.levels[MN.CampLevel(sv, "home")] or b.levels[1]
  return lv.slots or 4
end
-- how many of a decor piece the camp has, and how many of them are placed
function MN.DecorOwned(sv, key) return tonumber(type(sv.decor) == "table" and sv.decor[key]) or 0 end
function MN.DecorPlaced(sv, key)
  local n = 0
  if type(sv.slots) == "table" then for i = 1, MN.SLOTS_MAX do if sv.slots[i] == key then n = n + 1 end end end
  return n
end

-- a project and whether it can be worked on now: def, why. why: nil (it can), "done" (built, made, at its
-- max) or a sentence saying what comes first
function MN.Project(sv, pkey)
  local def = MN.PROJECTS[pkey]
  if not def then return nil, "unknown" end
  local k = def.kind
  if k == "build" then
    local have = MN.CampLevel(sv, def.b.key)
    if have >= def.lvl then return def, "done" end
    if have < def.lvl - 1 then return def, "Build " .. MN.LevelName(def.b.key, def.lvl - 1) .. " first." end
  elseif k == "pick" then
    local have = tonumber(sv.up and sv.up.pick) or 1
    if have >= def.pick then return def, "done" end
    if have < def.pick - 1 then return def, "Make the " .. MN.Pick(def.pick - 1).name .. " first." end
    local need = MN.Pick(def.pick).smelter or 1
    if MN.CampLevel(sv, "smelter") < need then return def, "Made at " .. MN.LevelName("smelter", need) .. "." end
  elseif k == "upgrade" then
    local u = def.up
    local have = rankOf(sv, u.key)
    if have >= def.rank then return def, "done" end
    if have < def.rank - 1 then return def, "Rank " .. (def.rank - 1) .. " first." end
    if MN.CampLevel(sv, u.station) < 1 then return def, "Made at " .. MN.LevelName(u.station, 1) .. "." end
  elseif k == "star" then
    return def, MN.StarWhy(sv, def)
  elseif k == "decor" then
    local d = def.decor
    if d.max and MN.DecorOwned(sv, d.key) >= d.max then return def, "done" end
    if d.bp and not (type(sv.bp) == "table" and sv.bp[d.bp]) then return def, "Its blueprint lies in an old chest in the mine." end
    if MN.CampLevel(sv, d.station) < d.lvl then return def, "Made at " .. MN.LevelName(d.station, d.lvl) .. "." end
  end
  return def, nil
end

-- what was handed in toward a project
function MN.Paid(sv, pkey, mat)
  local p = type(sv.paid) == "table" and sv.paid[pkey]
  return (p and tonumber(p[mat])) or 0
end

---------------------------------------------------------------- handing in, finishing
local function bag(T) return T:ProfState().mats end
local function matName(key) local m = TCF.MAT_BY_KEY[key]; return m and m.name or tostring(key) end

-- whatever was handed in toward the Whetstone of a pick that is put away goes back to the Bag of the
-- cat that makes the new pick (nothing handed in is ever lost)
local function refundWhet(T, sv)
  local u = MN.UPGRADE_BY_KEY.whet
  local mats = bag(T)
  for rank = 1, u.ranks do
    local p = sv.paid[u.pkeys[rank]]
    if p then
      for mat, n in pairs(p) do mats[mat] = (mats[mat] or 0) + n end
      sv.paid[u.pkeys[rank]] = nil
    end
  end
end

local function finish(T, sv, def)
  local k = def.kind
  local say
  if k == "build" then
    sv.camp[def.b.key] = def.lvl
    say = string.format("Your camp: %s is built.", MN.LevelName(def.b.key, def.lvl))
    if def.b.levels[def.lvl].about then say = say .. " " .. def.b.levels[def.lvl].about end
  elseif k == "pick" then
    refundWhet(T, sv)
    sv.up.pick, sv.up.whet = def.pick, 0
    say = string.format("Gilly had your %s made. Its rock breaks in fewer swings now.", def.name)
  elseif k == "upgrade" then
    sv.up[def.up.key] = def.rank
    say = string.format("Your camp made the %s.", def.name)
  elseif k == "star" then
    say = MN.StarMade(T, sv, def)
  elseif k == "decor" then
    local d = def.decor
    sv.decor[d.key] = MN.DecorOwned(sv, d.key) + 1
    local slot = T:MinePlaceDecor(d.key)
    say = string.format("Your camp made a %s%s.", d.name, slot and " and set it out" or ". Place it from the Decor tab when a slot is free")
  end
  TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  if T.Print and say then T:Print(say, true) end
  -- (v2, step 7) a pick made goes in the Claim Log (MineJournal.lua)
  if MN.OnProjectDone then MN.OnProjectDone(T, sv, def) end
  -- (v2) the layers whose TapCoins were waiting for this pick pay now
  if k == "pick" and T.MinePayWaitingLayers then T:MinePayWaitingLayers() end
  if T.PlaySound then T:PlaySound("buy") end
  if T.MarkDirty then T:MarkDirty() end
end

-- hands in what this cat's Bag has toward a project, in parts; finishes it once everything is in.
-- -> handed (goods given now), done (finished now), why (nil, or why nothing could be handed in)
function TCF:MineHandIn(pkey)
  local sv = self:MineState()
  local def, why = MN.Project(sv, pkey)
  if not def then return 0, false, "unknown" end
  if why then return 0, false, why end
  local cost = MN.ProjectCost(sv, def)
  local mats = bag(self)
  local paid = sv.paid[pkey]
  local handed, missing = 0, 0
  for mat, need in pairs(cost) do
    local have = (paid and paid[mat]) or 0
    local give = min(floor(mats[mat] or 0), need - have)
    if give > 0 then
      if not paid then paid = {}; sv.paid[pkey] = paid end
      paid[mat] = have + give
      mats[mat] = mats[mat] - give
      handed = handed + give
    end
    if have + max(0, give) < need then missing = missing + 1 end
  end
  if missing == 0 then
    -- (1.9.1, M4) the Trade Gold last: the goods stay handed in until this cat (or another) can pay it
    local gold = self:MineProjectGold(sv, def)
    if gold > 0 and not self:SpendGold(gold) then
      if handed > 0 then
        TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
        if self.MarkDirty then self:MarkDirty() end
      end
      return handed, false, "gold"
    end
    if gold > 0 then sv.stats.goldPaid = (tonumber(sv.stats.goldPaid) or 0) + gold end
    sv.paid[pkey] = nil
    finish(self, sv, def)
    return handed, true, nil
  end
  if handed > 0 then
    TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
    if self.MarkDirty then self:MarkDirty() end
    return handed, false, nil
  end
  return 0, false, "none"
end
-- how much of a project's cost is still to come, and how much of that this cat's Bag could give now
function MN.ProjectLeft(T, sv, def)
  local cost = MN.ProjectCost(sv, def)
  local mats = bag(T)
  local left, could = 0, 0
  for mat, need in pairs(cost) do
    local l = need - MN.Paid(sv, def.pkey, mat)
    if l > 0 then left = left + l; could = could + min(l, floor(mats[mat] or 0)) end
  end
  return left, could
end

---------------------------------------------------------------- refining
-- why a recipe can't be made yet (nil when it can): its station or level
function MN.RefineReady(sv, r)
  if MN.CampLevel(sv, r.station) < r.lvl then return "Made at " .. MN.LevelName(r.station, r.lvl) .. "." end
  return nil
end
-- how many batches the Bag can make
function MN.RefineMax(mats, r)
  local n = math.huge
  for mat, k in pairs(r.ins) do n = min(n, floor((mats[mat] or 0) / k)) end
  return n == math.huge and 0 or n
end
-- (M5 review) what the NEXT build or pick still needs (key -> n): what is still to hand in, and the inputs
-- of the goods it is short of (each from its first recipe, the last-made goods first, so Steel adds its Iron
-- Bars before the Iron Bars add their ore). skip: a good whose own inputs are left out (the one being made).
local NEED, FIRST, DEEPBARS = {}, nil, {}
-- (1.9.1) the same for any project (def): what it still needs and the inputs of the goods it is short of
local function needsOf(sv, mats, def, skip)
  for k in pairs(NEED) do NEED[k] = nil end
  if not def then return NEED end
  local cost = MN.ProjectCost(sv, def)
  if not cost then return NEED end
  local pkey = def.pkey
  for mat, n in pairs(cost) do
    local left = n - MN.Paid(sv, pkey, mat)
    if left > 0 then NEED[mat] = left end
  end
  if not FIRST then
    FIRST = {}
    for _, r in ipairs(MN.REFINE) do if not FIRST[r.out] then FIRST[r.out] = r end end
  end
  -- (v2, step 5) a Deep's bars, from their own ore (nothing else is made from them)
  local nb = 0
  for k2 in pairs(NEED) do
    local dk, kind = MN.DeepOf(k2)
    if dk and kind == "bar" and k2 ~= skip then nb = nb + 1; DEEPBARS[nb] = k2 end
  end
  for j = 1, nb do
    local k2 = DEEPBARS[j]
    DEEPBARS[j] = nil
    local short = NEED[k2] - floor(mats[k2] or 0)
    if short > 0 then local ok = MN.DeepMatKey((MN.DeepOf(k2)), "ore"); NEED[ok] = (NEED[ok] or 0) + short end
  end
  for i = #MN.REFINE, 1, -1 do
    local r = MN.REFINE[i]
    if FIRST[r.out] == r and r.out ~= skip then
      local short = (NEED[r.out] or 0) - floor(mats[r.out] or 0)
      if short > 0 then
        local b = ceil(short / r.n)
        for k, n in pairs(r.ins) do NEED[k] = (NEED[k] or 0) + n * b end
      end
    end
  end
  return NEED
end
-- (M5 review) the NEXT goal's
local function nextNeeds(sv, mats, skip)
  local _, cost, _, _, pkey = MN.NextGoal(sv)
  if not cost then
    for k in pairs(NEED) do NEED[k] = nil end
    return NEED
  end
  return needsOf(sv, mats, MN.PROJECTS[pkey], skip)
end
-- (1.9.1) a project's needs (a reused table: copy what you keep)
function MN.ProjectNeeds(sv, mats, pkey, skip) return needsOf(sv, mats, MN.PROJECTS[pkey], skip) end
MN.NextNeeds = nextNeeds
-- how many batches Make all makes: what NEXT is short of this good, and past that only from inputs NEXT
-- doesn't need (Make all Steel Bars never eats the Iron Bars the Tunneler's Pick takes as they are, and
-- Make all Bricks leaves the Coal its Steel needs)
function MN.RefineAll(sv, mats, r)
  local can = MN.RefineMax(mats, r)
  if can <= 0 then return 0 end
  local need = nextNeeds(sv, mats, r.out)
  local short = (need[r.out] or 0) - floor(mats[r.out] or 0)
  local forGoal = short > 0 and min(can, ceil(short / r.n)) or 0
  local spare = can
  for k, n in pairs(r.ins) do spare = min(spare, floor((floor(mats[k] or 0) - (need[k] or 0)) / n)) end
  return max(0, min(can, max(forGoal, spare)))
end
-- one click: one batch ("Make") or Make all ("all": MN.RefineAll). -> batches made, why ("kept": Make all
-- made nothing, NEXT needs every input it would use)
function TCF:MineRefine(rkey, times)
  local r = MN.REFINE_BY_KEY[rkey]
  if not r then return 0, "unknown" end
  local sv = self:MineState()
  local why = MN.RefineReady(sv, r)
  if why then return 0, why end
  local mats = bag(self)
  local can = MN.RefineMax(mats, r)
  local n = times == "all" and MN.RefineAll(sv, mats, r) or min(can, max(1, floor(tonumber(times) or 1)))
  if n <= 0 then return 0, (times == "all" and can > 0) and "kept" or "none" end
  for mat, k in pairs(r.ins) do mats[mat] = mats[mat] - k * n end
  mats[r.out] = (mats[r.out] or 0) + r.n * n
  sv.stats.made = (tonumber(sv.stats.made) or 0) + r.n * n
  TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  if self.MarkDirty then self:MarkDirty() end
  return n, nil
end

---------------------------------------------------------------- (1.9.1) Smelt and make (Gilly's card)
-- Smelts, fires and cuts what a project still needs from the goods this cat holds (a Deep's bars first, then the camp's
-- recipes in their order, so Iron Bars are made before the Steel that takes them), as far as the camp's buildings and the
-- Bag allow, then hands everything in. apply false: only counts on a copy of the Bag. -> goods made, the Bag used
local WANT, SIM, SIMKEYS = {}, {}, {}
local function smelt(T, sv, def, apply)
  local mats = bag(T)
  local use = mats
  if not apply then
    for k in pairs(SIM) do SIM[k] = nil end
    for k, n in pairs(mats) do SIM[k] = n end
    use = SIM
  end
  for k in pairs(WANT) do WANT[k] = nil end
  for k, n in pairs(needsOf(sv, use, def)) do WANT[k] = n end
  local made = 0
  local function run(r)
    if not r or MN.RefineReady(sv, r) then return end
    local short = (WANT[r.out] or 0) - floor(use[r.out] or 0)
    if short <= 0 then return end
    local b = min(MN.RefineMax(use, r), ceil(short / r.n))
    if b <= 0 then return end
    if apply then b = T:MineRefine(r.key, b)
    else
      for mat, k in pairs(r.ins) do use[mat] = (use[mat] or 0) - k * b end
      use[r.out] = (use[r.out] or 0) + r.n * b
    end
    made = made + r.n * b
  end
  local nk = 0
  for k in pairs(WANT) do
    local dk, kind = MN.DeepOf(k)
    if dk and kind == "bar" then nk = nk + 1; SIMKEYS[nk] = k end
  end
  for i = 1, nk do run(MN.RefineFor(SIMKEYS[i])); SIMKEYS[i] = nil end
  for _, r in ipairs(MN.REFINE) do
    if FIRST[r.out] == r then run(r) end
  end
  return made, use
end
-- what Smelt and make would do now: goods it would make, and how much of what is still to come the Bag could then give
-- (left: all of it still to come)
function MN.SmeltPreview(T, sv, pkey)
  local def, why = MN.Project(sv, pkey)
  if not def or why then return 0, 0, 0, why end
  local made, use = smelt(T, sv, def, false)
  local left, could = 0, 0
  for mat, need in pairs(MN.ProjectCost(sv, def)) do
    local l = need - MN.Paid(sv, pkey, mat)
    if l > 0 then left = left + l; could = could + min(l, floor(use[mat] or 0)) end
  end
  return made, could, left, nil
end
-- Smelt and make: the bars and the rest first, then the hand-in. -> goods made, handed, done, why
function TCF:MineSmeltAndMake(pkey)
  local sv = self:MineState()
  local def, why = MN.Project(sv, pkey)
  if not def then return 0, 0, false, "unknown" end
  if why then return 0, 0, false, why end
  local made = smelt(self, sv, def, true)
  local handed, done, why2 = self:MineHandIn(pkey)
  return made, handed, done, why2
end

---------------------------------------------------------------- decor in the camp's slots (looks only)
-- puts one of a decor piece the camp has into a slot (the first free one when slot is nil) -> slot, why
function TCF:MinePlaceDecor(key, slot)
  local sv = self:MineState()
  local d = MN.DECOR_BY_KEY[key]
  if not d then return nil, "unknown" end
  if MN.DecorPlaced(sv, key) >= MN.DecorOwned(sv, key) then return nil, "none" end
  local open = MN.CampSlots(sv)
  if slot then
    slot = floor(tonumber(slot) or 0)
    if slot < 1 or slot > open then return nil, "locked" end
    if sv.slots[slot] then return nil, "taken" end
  else
    for i = 1, open do if not sv.slots[i] then slot = i; break end end
    if not slot then return nil, "full" end
  end
  sv.slots[slot] = key
  TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  if self.MarkDirty then self:MarkDirty() end
  return slot, nil
end
-- takes a piece down again (it stays the camp's, ready to place)
function TCF:MineTakeDown(slot)
  local sv = self:MineState()
  slot = floor(tonumber(slot) or 0)
  if not sv.slots[slot] then return false end
  sv.slots[slot] = nil
  TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  if self.MarkDirty then self:MarkDirty() end
  return true
end

---------------------------------------------------------------- Send to cat (design 4)
-- moves n of a mine good (only those) from this cat's Bag to another cat of the account, for free
function TCF:MineSendToCat(class, key, n)
  local m = TCF.MAT_BY_KEY[key]
  if not (m and m.prof == "mine") then return 0, "notmine" end
  if not class or class == self.db.class then return 0, "self" end
  local cd = self.db.classData and self.db.classData[class]
  if type(cd) ~= "table" then return 0, "nocat" end
  local from = bag(self)
  local have = floor(from[key] or 0)
  n = min(have, floor(tonumber(n) or have))
  if n <= 0 then return 0, "none" end
  local to = self:ProfState(class).mats
  from[key] = from[key] - n
  to[key] = (to[key] or 0) + n
  TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  local cl = TCF.CLASS_BY_KEY and TCF.CLASS_BY_KEY[class]
  if self.Print then self:Print(string.format("Sent %s %s to your %s cat.", TCF.Commas(n), matName(key), cl and cl.name or class), true) end
  if self.MarkDirty then self:MarkDirty() end
  return n, nil
end

---------------------------------------------------------------- the save (MineSave.lua calls these)
function MN.CampDefaults(sv)
  sv.camp = { home = 1, smelter = 0, kiln = 0, mason = 0 }
  sv.paid, sv.decor, sv.slots = {}, {}, {}
end
function MN.CampRepair(sv)
  local camp = type(sv.camp) == "table" and sv.camp or {}
  sv.camp = camp
  for k in pairs(camp) do if not STATION_NAME[k] then camp[k] = nil end end
  for _, b in ipairs(MN.CAMP) do
    local lv = floor(tonumber(camp[b.key]) or b.start)
    camp[b.key] = max(b.start, min(#b.levels, lv))
  end
  local paid = type(sv.paid) == "table" and sv.paid or {}
  sv.paid = paid
  for pkey, p in pairs(paid) do
    if not MN.PROJECTS[pkey] or type(p) ~= "table" then paid[pkey] = nil
    else
      for mat, n in pairs(p) do
        n = tonumber(n)
        if type(mat) ~= "string" or not n or n ~= n or n <= 0 then p[mat] = nil else p[mat] = floor(n) end
      end
      if next(p) == nil then paid[pkey] = nil end
    end
  end
  local decor = type(sv.decor) == "table" and sv.decor or {}
  sv.decor = decor
  for k, n in pairs(decor) do
    n = tonumber(n)
    local d = MN.DECOR_BY_KEY[k]
    if not d or not n or n ~= n or n < 1 then decor[k] = nil else decor[k] = min(floor(n), d.max or 999) end
  end
  local slots = type(sv.slots) == "table" and sv.slots or {}
  sv.slots = slots
  for i in pairs(slots) do
    if type(i) ~= "number" or i < 1 or i > MN.SLOTS_MAX or i ~= floor(i) then slots[i] = nil end
  end
  local used = {}
  for i = 1, MN.SLOTS_MAX do
    local key = slots[i]
    if key ~= nil then
      if not MN.DECOR_BY_KEY[key] or (used[key] or 0) >= MN.DecorOwned(sv, key) then slots[i] = nil
      else used[key] = (used[key] or 0) + 1 end
    end
  end
  if type(sv.stats) == "table" then sv.stats.made = max(0, floor(tonumber(sv.stats.made) or 0)) end
end

---------------------------------------------------------------- test mode boosts (TestTools.lua)
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  R("Mine", "minecampall", "Mine: build the whole camp", function(self)
    local sv = self:MineState()
    for _, b in ipairs(MN.CAMP) do sv.camp[b.key] = #b.levels end
    for _, lm in ipairs(MN.LANDMARKS) do if lm.blueprint then sv.bp[lm.blueprint] = true end end
    TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  end, { all = true })
  R("Mine", "minecampnext", "Mine: finish the next build or pick", function(self)
    local sv = self:MineState()
    local _, _, _, _, pkey = MN.NextGoal(sv)
    local def = pkey and MN.Project(sv, pkey)
    if not def then return false end
    sv.paid[pkey] = nil
    finish(self, sv, def)
  end)
  -- (M5) what the next build or pick still needs, into this cat's Bag
  R("Mine", "minenextgoods", "Mine: the goods for the next build or pick", function(self)
    local sv = self:MineState()
    local _, cost, _, _, pkey = MN.NextGoal(sv)
    if not cost then return false end
    local mats = bag(self)
    for mat, need in pairs(cost) do
      local left = need - MN.Paid(sv, pkey, mat)
      if left > 0 and (mats[mat] or 0) < left then mats[mat] = left end
    end
  end)
  R("Mine", "minedecor", "Mine: every decor piece and blueprint", function(self)
    local sv = self:MineState()
    for _, lm in ipairs(MN.LANDMARKS) do if lm.blueprint then sv.bp[lm.blueprint] = true end end
    for _, d in ipairs(MN.DECOR) do if MN.DecorOwned(sv, d.key) < 1 then sv.decor[d.key] = 1 end end
    for _, d in ipairs(MN.DECOR) do self:MinePlaceDecor(d.key) end
    TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  end)
  R("Mine", "minecampreset", "Mine: reset the camp (a tent again, nothing handed in)", function(self)
    local sv = self:MineState()
    MN.CampDefaults(sv)
    TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  end)
  -- (v2, step 5) back to the Core Splitter: every Deep pick to make again (their goods stay in the Bag)
  R("Mine", "minedeepreset", "Mine: back to the Core Splitter (the Deep picks again)", function(self)
    local up = self:MineState().up
    if up.pick <= MN.NAMED_PICKS then return false end
    up.pick, up.whet = MN.NAMED_PICKS, 0
    TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  end)
  R("Mine", "minepickreset", "Mine: back to the Old Kobold Pick, no upgrades", function(self)
    local up = self:MineState().up
    up.pick, up.whet, up.lamp, up.haft = 1, 0, 0, 0
    TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  end)
end
