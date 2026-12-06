-- TapCatForever: Deepdelve data (1.8.0). Data only: blocks, biomes, ores, gems, upgrades, Strata perks
-- and the dive's numbers. Deepdelve.lua holds the rules, UI_Deepdelve.lua the scene.
--
-- The world is 16 columns wide (column 0 is the lift shaft) and 405 rows deep. One row is one
-- yard. Row 0 is the Elwynn grass line; Ragnaros's chamber fills rows 395 to 404.
-- M1 filled the upper mines (biomes 1 to 4) with ore and gems; M3 added hazards, creatures, Uldaman
-- and the Cauldron; M7 the deep halls (Blackrock Depths, the Magma Halls and the Molten Core); M8
-- Ragnaros's chamber and its finale (DeepdelveRagnaros.lua lays the chamber's own map over these rows).
local ADDON, TCF = ...

local DD = TCF.DD or {}
TCF.DD = DD

---------------------------------------------------------------- the world
DD.W = 16            -- columns 0..15 (0 is the lift shaft)
DD.ROWS = 405        -- rows 0..404
DD.CHUNK = 8         -- rows generated at a time
DD.START_COL = 8     -- where the cat stands at the Fargodeep Mine mouth (row 0)
DD.MOUTH = { 6, 10 } -- open cells of row 0 (the mine mouth)
DD.CHAMBER_TOP = 395

---------------------------------------------------------------- the dive's numbers
DD.N = {
  STEP = 0.05,            -- the fixed logic tick (20 Hz)
  MAX_STEPS = 4,          -- at most this many ticks for one long frame
  WALK = 0.2,             -- seconds a cell (5 cells/s)
  CLIMB = 0.25,           -- seconds a cell on a ladder
  FALL = 0.125,           -- seconds a row (8 cells/s)
  INVULN = 1.5,           -- seconds of safety after losing a paw
  INTRO = 1.0,            -- the "lantern lit" moment on the surface
  RIDE = 1.5,             -- the lift cage ride to a stop
  PICK_BASE = 1.17,       -- P = 1.17 ^ pickLevel x miningBonus
  SWING = 0.40, SWING_MIN = 0.18, SWING_DECAY = 0.96,
  OIL = 100, OIL_STEP = 12,
  LIGHT = 2, LIGHT_STEP = 0.5, DIM = 1.5, LOW_OIL = 15,
  POUCH = 20, POUCH_STEP = 8, DEEP_POCKETS = 10,
  LADDERS = 2,
  PAWS = 3,
  FALL_HURT = 4,          -- a fall of this many rows costs a paw
  ROPE_FALL = 3,          -- Rope Ladders (Skinning): +3 rows of safe fall
  SOFT_PAWS = 2,          -- Thick Fur level 2 and up: +2 rows
  CLEAN_OIL = 10, CLEAN_MULT = 1.10,
  KO_FACTOR = 0.5, RECENT_HURT = 10,
  DEPTH_GLIM = 0.5,       -- Glimmer a row of the deepest row this dive
  LUCK = 1.10, STONE = 0.05,
  RATE_SECS = 90,         -- only dives this long set the best rate
  LIFT_BASE = 250, LIFT_GROWTH = 5,
  CART_STEP = 600,
  -- hazards (M3, design 2.4 and 2.5)
  CREAK = 0.9,            -- a loose block creaks this long after it loses support, then falls
  CHAIN = 0.2,            -- a loose block on top of a falling one follows it after this long
  ROCK_FALL = 0.125,      -- seconds a row for a falling block (8 rows/s)
  WATER_STEP = 0.2, WATER_LIFE = 8, WATER_SLOW = 1.5, WATER_N = { 8, 20 },
  LAVA_STEP = 0.35, LAVA_COOL = 20, LAVA_N = { 6, 14 },
  GAS_STEP = 0.5, GAS_LIFE = 12, GAS_N = { 3, 6 }, FUSE = 2.0, BLAST = 2,
  LIQ_MAX = 160,          -- liquid and gas cells a dive holds at most
  SIM_ROWS = 24,          -- liquids, gas and creatures move only this close to the cat
  HEAT = 25,              -- seconds outside cool cells in the Magma Halls and the Molten Core for a paw
  WARD_LAVA = 0.15, WARD_MAX = 0.75,
  -- creatures (design 2.6)
  AI = 0.1,               -- the creatures' 10 Hz step
  ARRIVE = 20,            -- at most one new arrival this often
  ARRIVE_CHANCE = 0.6,
  MOB_MAX = 6, MOB_MAX_MC = 8,
  BONK_RANGE = 2,         -- a creature within this many cells can be bonked
  BRAWL = 1.5,            -- Brawler's Paws: damage 1.5 ^ level
  CANDLE = 8,             -- a Kobold Candle's seconds of oil
  HAMMER_SPEED = 6,       -- cells a second
  FLEE = 3,
}

---------------------------------------------------------------- blocks
-- kind: "air", "rock", "ore", "gem", "bedrock". H: hardness (hits = ceil(H / P)). glim: Glimmer a
-- block. mat: the real material it is (into the Bag, M4). loose: can fall (cave-ins, M3).
-- tint: the colour of its rock chips.
-- (M8 balance, tools/deepdelve_sim.py) From the Flooded Deadmines down each rock is about one biome
-- harder than design table 1.6 had it (stone 10, granite 16, slate 26, basalt 42, blackrock 65, magma
-- 105; the Topsoil, the Fargodeep sandstone and the Molten Core's core rock stay), and its ores, gems and
-- rare nodes with it. With the design's numbers a new cat dug from the grass to the Cauldron on its
-- first day (about 7,500 Glimmer and 400 TapCoins of biome firsts), then stood two weeks at the Magma
-- Halls. Now day 1 ends in the Deadmines or the top of the Silver Stream Mine, Uldaman comes on day 3.
DD.BLOCKS = {}
DD.B = {}
local function block(def)
  local id = #DD.BLOCKS + 1
  def.id = id
  DD.BLOCKS[id] = def
  DD.B[def.key] = id
  return def
end
DD.Block = block   -- (M7) later files add their own blocks (DeepdelveSetPieces.lua)
DD.B.air = 0
DD.BLOCKS[0] = { id = 0, key = "air", name = "Open tunnel", kind = "air", H = 0 }

-- rock
block({ key = "grass",     name = "Elwynn grass",     kind = "rock", H = 1,   tint = { 0.36, 0.62, 0.22 } })
block({ key = "dirt",      name = "Dirt",             kind = "rock", H = 1,   tint = { 0.48, 0.33, 0.2 } })
block({ key = "roots",     name = "Tangled roots",    kind = "rock", H = 1,   tint = { 0.42, 0.3, 0.18 }, worm = true })
block({ key = "clay",      name = "Clay",             kind = "rock", H = 2,   tint = { 0.66, 0.42, 0.28 } })
block({ key = "gravel",    name = "Gravel",           kind = "rock", H = 2,   tint = { 0.6, 0.57, 0.52 }, loose = true })
block({ key = "sandstone", name = "Sandstone",        kind = "rock", H = 3,   tint = { 0.82, 0.66, 0.4 } })
block({ key = "stone",     name = "Stone",            kind = "rock", H = 10,  tint = { 0.55, 0.55, 0.57 } })
block({ key = "granite",   name = "Granite",          kind = "rock", H = 16,  tint = { 0.5, 0.55, 0.62 } })
block({ key = "slate",     name = "Badlands slate",   kind = "rock", H = 26,  tint = { 0.6, 0.35, 0.27 } })
block({ key = "basalt",    name = "Basalt",           kind = "rock", H = 42,  tint = { 0.25, 0.24, 0.26 } })
block({ key = "blackrock", name = "Blackrock",        kind = "rock", H = 65,  tint = { 0.18, 0.16, 0.17 } })
block({ key = "magma",     name = "Magma crust",      kind = "rock", H = 105, tint = { 0.55, 0.22, 0.1 } })
block({ key = "corerock",  name = "Core rock",        kind = "rock", H = 165, tint = { 0.45, 0.12, 0.08 } })
block({ key = "sulfuron",  name = "Sulfuron bedrock", kind = "rock", H = 300, tint = { 0.85, 0.5, 0.12 }, sealed = true,
        hint = "Only the Sulfuron Harvest's shards break it." })
block({ key = "bedrock",   name = "Bedrock",          kind = "bedrock", H = math.huge, tint = { 0.2, 0.2, 0.22 } })

-- hazard blocks (M3): each deeper rock comes cracked (loose: it falls when the cell under it opens),
-- dripping (a water pocket), with firedamp (a gas pocket) and as a hot crust (a lava pocket). They keep
-- their rock's hardness and tint; tell: what the status strip says about them in the light.
DD.HAZARD_ROCKS = {
  { "stone", "stone" }, { "granite", "granite" }, { "slate", "slate" }, { "basalt", "basalt" },
  { "blackrock", "blackrock" }, { "magma", "magma crust" }, { "corerock", "core rock" },
}
DD.HAZARD_KINDS = {
  { pre = "loose", name = "Cracked %s", loose = true },
  { pre = "water", name = "Dripping %s", hazard = "water",
    tell = "Water drips from it. Breaking it floods the tunnel for a few seconds" },
  { pre = "gas", name = "Firedamp %s", hazard = "gas",
    tell = "Green gas seeps out. Your candle lights it 2 seconds after your cat walks in" },
  { pre = "hot", name = "Hot %s", hazard = "lava",
    tell = "It glows orange. Lava waits behind the crust" },
}
for _, hr in ipairs(DD.HAZARD_ROCKS) do
  local rock = DD.BLOCKS[DD.B[hr[1]]]
  for _, hk in ipairs(DD.HAZARD_KINDS) do
    block({ key = hk.pre .. "_" .. hr[1], name = string.format(hk.name, hr[2]), kind = "rock", H = rock.H, tint = rock.tint,
            base = hr[1], loose = hk.loose, hazard = hk.hazard, tell = hk.tell })
  end
end

-- ores (design table 3.2). secs: seconds of the cat's income in Trade Gold at banking (M4).
DD.ORES = {}
local function ore(def)
  def.kind = "ore"
  block(def)
  DD.ORES[#DD.ORES + 1] = def
  return def
end
ore({ key = "o_copper",     ore = "copper",     name = "Copper Ore",     H = 3,   glim = 2,    mat = "copper",
      icon = "INV_Ore_Copper_01",   tint = { 0.85, 0.5, 0.25 } })
ore({ key = "o_tin",        ore = "tin",        name = "Tin Ore",        H = 10,  glim = 5,    mat = "tin",
      icon = "INV_Ore_Tin_01",      tint = { 0.72, 0.75, 0.7 } })
ore({ key = "o_silver",     ore = "silver",     name = "Silver Ore",     H = 12,  glim = 8,    secs = 10,
      icon = "INV_Stone_16",        tint = { 0.85, 0.88, 0.92 } })
ore({ key = "o_iron",       ore = "iron",       name = "Iron Ore",       H = 16,  glim = 12,   mat = "iron",
      icon = "INV_Ore_Iron_01",     tint = { 0.62, 0.45, 0.38 } })
ore({ key = "o_gold",       ore = "gold",       name = "Gold Ore",       H = 19,  glim = 20,   secs = 20,
      icon = "INV_Ore_Copper_01",   tint = { 1, 0.82, 0.25 } })
ore({ key = "o_mithril",    ore = "mithril",    name = "Mithril Ore",    H = 26,  glim = 28,   mat = "mithril",
      icon = "INV_Ore_Mithril_02",  tint = { 0.55, 0.8, 0.7 } })
ore({ key = "o_truesilver", ore = "truesilver", name = "Truesilver Ore", H = 32,  glim = 45,   secs = 40,
      icon = "INV_Ore_Truesilver_01", tint = { 0.8, 0.85, 1 } })
ore({ key = "o_thorium",    ore = "thorium",    name = "Thorium Ore",    H = 42,  glim = 65,   mat = "thorium",
      icon = "INV_Ore_Thorium_02",  tint = { 0.45, 0.75, 0.45 } })
ore({ key = "o_arcane",     ore = "arcane",     name = "Arcane Crystal", H = 52,  glim = 260,  mat = "arcane", rare = true,
      icon = "INV_Misc_Gem_Crystal_01", tint = { 0.75, 0.5, 1 } })
ore({ key = "o_darkiron",   ore = "darkiron",   name = "Dark Iron Ore",  H = 65,  glim = 150,  mat = "darkiron",
      icon = "INV_Ore_Mithril_01",  tint = { 0.5, 0.25, 0.25 } })
ore({ key = "o_obsidian",   ore = "obsidian",   name = "Obsidian",       H = 105, glim = 340,  mat = "obsidian",
      icon = "INV_Stone_15",        tint = { 0.3, 0.2, 0.4 } })
ore({ key = "o_elementium", ore = "elementium", name = "Elementium Ore", H = 165, glim = 760,  mat = "elementium",
      icon = "INV_Stone_SharpeningStone_01", tint = { 0.4, 0.8, 1 } })
-- trophy: a relic (DD.RELICS key) and the chance it comes out when the block breaks, dug or blasted (DeepdelveDeep.lua)
ore({ key = "o_sulfuron",   ore = "sulfuron",   name = "Sulfuron vein",  H = 200, glim = 1700, mat = "elementium", matN = 2,
      icon = "INV_Ore_Arcanite_02", tint = { 1, 0.6, 0.15 }, trophy = { "ingot", 0.02 } })

-- gem pockets: Glimmer only, carried in the Lockbox (never lost). H: the biome's ore hardness.
DD.GEMS = {}
local function gem(def)
  def.kind = "gem"
  block(def)
  DD.GEMS[#DD.GEMS + 1] = def
  return def
end
gem({ key = "g_malachite",  name = "Malachite",          H = 3,  glim = 6,   icon = "INV_Misc_Gem_Emerald_03",  tint = { 0.2, 0.75, 0.45 } })
gem({ key = "g_tigerseye",  name = "Tigerseye",          H = 3,  glim = 10,  icon = "INV_Misc_Gem_Opal_03",     tint = { 0.95, 0.65, 0.2 } })
gem({ key = "g_shadowgem",  name = "Shadowgem",          H = 10, glim = 20,  icon = "INV_Misc_Gem_Amethyst_01", tint = { 0.55, 0.3, 0.75 } })
gem({ key = "g_mossagate",  name = "Moss Agate",         H = 10, glim = 25,  icon = "INV_Misc_Gem_Emerald_02",  tint = { 0.45, 0.7, 0.4 } })
gem({ key = "g_moonstone",  name = "Lesser Moonstone",   H = 12, glim = 35,  icon = "INV_Misc_Gem_Pearl_03",    tint = { 0.8, 0.85, 1 } })
gem({ key = "g_jade",       name = "Jade",               H = 16, glim = 50,  icon = "INV_Misc_Gem_Emerald_01",  tint = { 0.3, 0.8, 0.5 } })
gem({ key = "g_citrine",    name = "Citrine",            H = 16, glim = 80,  icon = "INV_Misc_Gem_Opal_01",     tint = { 1, 0.85, 0.3 } })
gem({ key = "g_aquamarine", name = "Aquamarine",         H = 26, glim = 120, icon = "INV_Misc_Gem_Crystal_02",  tint = { 0.4, 0.85, 0.95 } })
gem({ key = "g_opal",       name = "Large Opal",         H = 42, glim = 220, icon = "INV_Misc_Gem_Opal_02",     tint = { 1, 0.7, 0.45 } })
gem({ key = "g_emerald",    name = "Huge Emerald",       H = 42, glim = 300, icon = "INV_Misc_Gem_Emerald_01",  tint = { 0.2, 0.9, 0.4 } })
gem({ key = "g_sapphire",   name = "Blue Sapphire",      H = 42, glim = 300, icon = "INV_Misc_Gem_Sapphire_02", tint = { 0.25, 0.45, 1 } })
gem({ key = "g_diamond",    name = "Azerothian Diamond", H = 42, glim = 450, icon = "INV_Misc_Gem_Diamond_01",  tint = { 0.9, 0.95, 1 } })

-- rare nodes (M4): a gem pocket holding one of the Prospector's rare finds. At most one a dive, placed
-- by DeepdelveKit.lua (never by the biome's gem list). find: the rare find (TCF.RARE_FINDS.mining) it
-- banks as; from: the first biome it can lie in; w: its weight among those the depth allows (60/30/10,
-- as the main game's rare finds). It counts as a gem: it goes into the Lockbox and is never lost.
DD.RARE_NODES = {}
local function rareNode(def)
  def.kind = "gem"
  block(def)
  DD.RARE_NODES[#DD.RARE_NODES + 1] = def
  return def
end
rareNode({ key = "r_blackdiamond",  name = "Black Diamond node",         H = 12, glim = 60,   find = "blackdiamond",  from = 3, w = 60,
           icon = "INV_Misc_Gem_06",            tint = { 0.35, 0.35, 0.45 } })
rareNode({ key = "r_starruby",      name = "Star Ruby node",             H = 29, glim = 250,  find = "starruby",      from = 5, w = 30,
           icon = "INV_Misc_Gem_Ruby_02",       tint = { 1, 0.25, 0.35 } })
rareNode({ key = "r_bloodmountain", name = "Blood of the Mountain node", H = 68, glim = 1200, find = "bloodmountain", from = 7, w = 10,
           icon = "INV_Misc_Gem_Bloodstone_01", tint = { 0.75, 0.08, 0.12 } })
-- a rare find's tier rolled among those biome b allows, with the node weights (60 / 30 / 10, as the main
-- game's rollFind). One rng:Next() call. nil above the Flooded Deadmines.
function DD.RollFind(rng, b)
  local total = 0
  for _, nd in ipairs(DD.RARE_NODES) do if b >= nd.from then total = total + nd.w end end
  if total <= 0 then return nil end
  local x, pick = rng:Next() * total, nil
  for _, nd in ipairs(DD.RARE_NODES) do
    if b >= nd.from then
      pick = nd
      x = x - nd.w
      if x < 0 then break end
    end
  end
  return pick and pick.find
end

---------------------------------------------------------------- biomes
-- rock: weighted rock list. v: the biome's ore Glimmer value (record bonus, geodes, caches).
-- ores: { block key, share of cells }. gems: weighted gem list, gemRate: share of cells.
-- pockets: open cave pockets a chunk (min, max). floor: the rock under lift stops and stations.
-- rescue: who drags a knocked-out cat home.
DD.BIOMES = {
  { key = "topsoil", name = "Elwynn Topsoil", place = "Fargodeep Mine, Elwynn Forest", top = 0, bottom = 11, v = 2,
    rock = { { "dirt", 60 }, { "clay", 22 }, { "gravel", 10 }, { "roots", 8 } }, floor = "clay",
    ores = { { "o_copper", 0.06 } }, gems = { { "g_malachite", 1 } }, gemRate = 0.004, pockets = { 0, 1 },
    mobs = { { "kobold", 1 } }, mobChunk = 0.25,
    rescue = "The kobolds of Fargodeep",
    lore = "Grass, worms and roots above the old Fargodeep Mine. The kobolds dig here too.",
    color = { 0.42, 0.68, 0.26 } },
  { key = "copper", name = "Fargodeep Copper Seams", place = "Fargodeep and Jasperlode Mines, Elwynn Forest", top = 12, bottom = 49, v = 2,
    rock = { { "sandstone", 84 }, { "clay", 9 }, { "gravel", 7 } }, floor = "sandstone",
    ores = { { "o_copper", 0.10 }, { "o_tin", 0.01 } }, gems = { { "g_malachite", 3 }, { "g_tigerseye", 2 } }, gemRate = 0.006,
    pockets = { 1, 2 },
    mobs = { { "kobold", 1 } }, mobChunk = 0.45,
    rescue = "The kobolds of Fargodeep",
    lore = "Candlelit copper seams where the kobolds of Elwynn shout about their candles.",
    color = { 0.85, 0.66, 0.36 } },
  { key = "deadmines", name = "The Flooded Deadmines", place = "Moonbrook, Westfall", top = 50, bottom = 94, v = 5,
    rock = { { "stone", 94 }, { "loose_stone", 6 } }, floor = "stone",
    ores = { { "o_tin", 0.09 }, { "o_silver", 0.02 }, { "o_copper", 0.02 } },
    gems = { { "g_shadowgem", 3 }, { "g_mossagate", 2 }, { "g_moonstone", 1 } }, gemRate = 0.006, pockets = { 1, 2 },
    hazards = { { "water_stone", 0.006 } },
    mobs = { { "kobold", 2 }, { "bat", 1 } }, mobChunk = 0.45,
    rescue = "The kobolds of Fargodeep",
    lore = "The Defias Brotherhood's old tunnels under Moonbrook, half full of sea water and ship timbers.",
    color = { 0.52, 0.56, 0.62 } },
  { key = "silverstream", name = "Silver Stream Mine", place = "Loch Modan", top = 95, bottom = 144, v = 12,
    rock = { { "granite", 95 }, { "loose_granite", 5 } }, floor = "granite",
    ores = { { "o_iron", 0.09 }, { "o_gold", 0.02 }, { "o_tin", 0.01 } },
    gems = { { "g_jade", 2 }, { "g_citrine", 1 }, { "g_moonstone", 2 } }, gemRate = 0.006, pockets = { 1, 2 },
    hazards = { { "gas_granite", 0.005 }, { "water_granite", 0.004 } },
    mobs = { { "geomancer", 2 }, { "bat", 1 } }, mobChunk = 0.45,
    rescue = "The kobolds of Fargodeep",
    lore = "The dwarves of Thelsamar lost this mine to the Tunnel Rats. The iron is still here.",
    color = { 0.45, 0.55, 0.68 } },
  { key = "uldaman", name = "Uldaman Excavation", place = "the Badlands", top = 145, bottom = 194, v = 28,
    rock = { { "slate", 85 }, { "loose_slate", 15 } }, floor = "slate",
    ores = { { "o_mithril", 0.08 }, { "o_truesilver", 0.015 }, { "o_gold", 0.01 } },
    gems = { { "g_aquamarine", 3 }, { "g_citrine", 2 } }, gemRate = 0.006, pockets = { 1, 2 },
    hazards = { { "gas_slate", 0.004 }, { "water_slate", 0.003 } },
    mobs = { { "ambusher", 2 }, { "bat", 2 } }, mobChunk = 0.5,
    rescue = "The Thorium Brotherhood",
    lore = "Titan halls under the Badlands, dug open by the Explorers' League and the Shadowforge dwarves.",
    color = { 0.66, 0.36, 0.26 } },
  { key = "cauldron", name = "The Cauldron", place = "Searing Gorge", top = 195, bottom = 244, v = 65,
    rock = { { "basalt", 94 }, { "loose_basalt", 6 } }, floor = "basalt",
    ores = { { "o_thorium", 0.08 }, { "o_truesilver", 0.01 }, { "o_arcane", 0.003 } },
    gems = { { "g_opal", 3 }, { "g_emerald", 2 }, { "g_sapphire", 2 }, { "g_diamond", 1 } }, gemRate = 0.006, pockets = { 1, 2 },
    hazards = { { "gas_basalt", 0.005 }, { "hot_basalt", 0.0025 } },
    mobs = { { "taskmaster", 2 }, { "bat", 1 } }, mobChunk = 0.5, lavaMob = "lavaspawn",
    rescue = "The Thorium Brotherhood",
    lore = "Slag, soot and Dark Iron slave pits around the great pit of Searing Gorge.",
    color = { 0.3, 0.26, 0.24 } },
  -- (M7) the deep halls: lava, heat and the Dark Iron and fire creatures. A biome's lavaMob climbs out
  -- of new lava there (half the pockets); the Magma Halls hold no other creatures, only their fire.
  { key = "brd", name = "Blackrock Depths", place = "Shadowforge City", top = 245, bottom = 299, v = 150,
    rock = { { "blackrock", 92 }, { "loose_blackrock", 8 } }, floor = "blackrock",
    ores = { { "o_darkiron", 0.08 }, { "o_thorium", 0.03 } },
    gems = { { "g_diamond", 1 }, { "g_emerald", 1 }, { "g_sapphire", 1 } }, gemRate = 0.004, pockets = { 1, 2 },
    hazards = { { "hot_blackrock", 0.006 }, { "gas_blackrock", 0.004 } },
    mobs = { { "anvilrage", 2 }, { "demolitionist", 1 } }, mobChunk = 0.5, lavaMob = "fireguard",
    rescue = "The Thorium Brotherhood",
    lore = "The Dark Iron capital, ruled by Emperor Dagran Thaurissan under Blackrock Mountain.",
    color = { 0.3, 0.12, 0.1 } },
  { key = "magma", name = "The Magma Halls", place = "Blackrock Mountain", top = 300, bottom = 344, v = 340,
    rock = { { "magma", 95 }, { "loose_magma", 5 } }, floor = "magma",
    ores = { { "o_obsidian", 0.06 }, { "o_darkiron", 0.03 } }, gems = {}, gemRate = 0, pockets = { 1, 2 },
    hazards = { { "hot_magma", 0.012 }, { "water_magma", 0.002 } },
    lavaMob = "lavaelem", lavaMobChance = 0.6, heat = true,
    rescue = "The Thorium Brotherhood",
    lore = "The burning way down to the Molten Core, past Lothos Riftwaker.",
    color = { 0.85, 0.4, 0.12 } },
  { key = "mc", name = "The Molten Core", place = "Blackrock Mountain", top = 345, bottom = 394, v = 760,
    rock = { { "corerock", 92 }, { "loose_corerock", 8 } }, floor = "corerock",
    ores = { { "o_elementium", 0.05 }, { "o_sulfuron", 0.01 }, { "o_obsidian", 0.02 } }, gems = {}, gemRate = 0, pockets = { 1, 2 },
    hazards = { { "hot_corerock", 0.008 }, { "water_corerock", 0.002 } },
    mobs = { { "surger", 2 }, { "firesworn", 2 }, { "giant", 1 } }, mobChunk = 0.55, heat = true,
    rescue = "The Thorium Brotherhood",
    lore = "Ragnaros's realm, where Majordomo Executus keeps watch over the Firelord's servants.",
    color = { 0.7, 0.15, 0.08 } },
  -- (M8) the bottom: the finale's arena (DeepdelveRagnaros.lua). A biome a milestone still holds back would
  -- carry later = "M<n>" (see DD.BiomeOpen)
  { key = "chamber", name = "Ragnaros's Chamber", place = "the Molten Core", top = 395, bottom = 404, v = 1700, chamber = true,
    rock = { { "corerock", 100 } }, floor = "sulfuron", ores = {}, gems = {}, gemRate = 0, pockets = { 0, 0 },
    rescue = "The Thorium Brotherhood",
    lore = "A lake of fire under Sulfuron, and the Firelord sleeping in it.",
    color = { 1, 0.45, 0.1 } },
}

-- row -> biome index, made once
DD.BIOME_AT = {}
for i, b in ipairs(DD.BIOMES) do
  b.index = i
  for r = b.top, b.bottom do DD.BIOME_AT[r] = i end
end
function DD.BiomeIndex(r)
  if r < 0 then return 1 end
  if r >= DD.ROWS then return #DD.BIOMES end
  return DD.BIOME_AT[r] or 1
end
function DD.BiomeAt(r) return DD.BIOMES[DD.BiomeIndex(r)] end
-- a biome's name inside a sentence: "reach the Molten Core" (the names start with "The")
function DD.BiomeInText(b)
  local name = type(b) == "table" and b.name or ""
  return (name:gsub("^The ", "the "))
end
DD.BIOME_BY_KEY = {}
for _, b in ipairs(DD.BIOMES) do DD.BIOME_BY_KEY[b.key] = b end

-- a biome is open once its milestone has filled it. A held-back biome (later) is plain rock: no lift
-- stop for sale, no first-reach TapCoins, no rare nodes, and its rows pay the record bonus of the
-- deepest open biome, so empty rock never pays the deep rewards.
function DD.BiomeOpen(b)
  local bio = DD.BIOMES[b]
  return bio ~= nil and not bio.later
end
DD.LAST_OPEN = 1
for i, b in ipairs(DD.BIOMES) do if not b.later and i == DD.LAST_OPEN + 1 then DD.LAST_OPEN = i end end
-- the Glimmer a row pays as the record bonus (and the Fishing Hook's scale) in biome b
function DD.BiomeValue(b)
  local bio = DD.BIOMES[b] or DD.BIOMES[1]
  if bio.later then return DD.BIOMES[DD.LAST_OPEN].v end
  return bio.v
end

---------------------------------------------------------------- geodes, relics and the Cabinet (design 4.1, 4.3, 6.4, M5)
-- the nine geode tiers, shallow to deep: seams to crack, the shell's tint and the crystals' tint
DD.GEODE_TIERS = {
  { key = "rough",    name = "Rough Geode",     seams = 3, shell = { 0.84, 0.72, 0.56 }, glow = { 1, 0.74, 0.86 } },
  { key = "coarse",   name = "Coarse Geode",    seams = 3, shell = { 0.72, 0.74, 0.77 }, glow = { 0.55, 0.86, 1 } },
  { key = "heavy",    name = "Heavy Geode",     seams = 3, shell = { 0.62, 0.68, 0.8 },  glow = { 0.78, 0.58, 1 } },
  { key = "solid",    name = "Solid Geode",     seams = 4, shell = { 0.82, 0.52, 0.42 }, glow = { 1, 0.82, 0.36 } },
  { key = "dense",    name = "Dense Geode",     seams = 4, shell = { 0.5, 0.48, 0.52 },  glow = { 1, 0.48, 0.32 } },
  { key = "darkiron", name = "Dark Iron Geode", seams = 4, shell = { 0.48, 0.32, 0.32 }, glow = { 0.95, 0.25, 0.3 } },
  { key = "obsidian", name = "Obsidian Geode",  seams = 5, shell = { 0.36, 0.3, 0.44 },  glow = { 0.72, 0.62, 1 } },
  { key = "molten",   name = "Molten Geode",    seams = 5, shell = { 0.66, 0.32, 0.18 }, glow = { 1, 0.62, 0.22 } },
  { key = "egg",      name = "Obsidian Egg",    seams = 5, shell = { 0.26, 0.22, 0.3 },  glow = { 1, 0.86, 0.42 } },
}
DD.GEODE_TIER_BY_KEY = {}
for i, t in ipairs(DD.GEODE_TIERS) do t.index = i; DD.GEODE_TIER_BY_KEY[t.key] = t end
-- the grades, best first (stats.geodes keeps them in this order). glim and crystal are in v, the biome's
-- ore Glimmer value; ore: blocks of the biome's ore; secs: Trade Gold seconds of the cat's own income;
-- rare: the chance of a rare find for the cat's Bag. A grade with no crystal value (Rough, Shattered) has no crystals
-- to click: design 4.1 pays Rough a flat 5v
DD.GEODE_GRADES = {
  { key = "perfect",   name = "Perfect",   glim = 14, crystal = 2, ore = 8, secs = 240, rare = 0.12, color = { 1, 0.84, 0.3 } },
  { key = "clean",     name = "Clean",     glim = 9,  crystal = 2, ore = 5, secs = 160, rare = 0.05, color = { 0.55, 1, 0.6 } },
  { key = "rough",     name = "Rough",     glim = 5,  crystal = 0, ore = 3, secs = 90,  rare = 0,    color = { 0.9, 0.78, 0.6 } },
  { key = "shattered", name = "Shattered", glim = 1,  crystal = 0, ore = 0, secs = 40,  rare = 0,    color = { 0.72, 0.72, 0.78 } },
}
-- a geode block in each biome's rock (the rock's hardness, so it breaks with the biome's hits); the
-- Magma Halls hold Obsidian geodes up top and Molten ones in their lower half (from row 322)
DD.GEODE_BLOCKS = {}
local GEODE_AT = { { 1, 1 }, { 2, 1 }, { 3, 2 }, { 4, 3 }, { 5, 4 }, { 6, 5 }, { 7, 6 }, { 8, 7 }, { 8, 8, 322 }, { 9, 9 } }
for _, g in ipairs(GEODE_AT) do
  local bio = DD.BIOMES[g[1]]
  local rock = DD.BLOCKS[DD.B[bio.rock[1][1]]]
  local tier = DD.GEODE_TIERS[g[2]]
  local def = block({ key = "geode_" .. bio.key .. (g[3] and "_low" or ""), name = tier.name, kind = "geode", H = rock.H,
                      tint = tier.glow, tier = g[2], biome = g[1], from = g[3], glint = "geode" })
  DD.GEODE_BLOCKS[#DD.GEODE_BLOCKS + 1] = def
end
-- the geode block for row r (nil in the chamber)
function DD.GeodeBlockAt(r)
  local b = DD.BiomeIndex(r)
  local pick
  for _, def in ipairs(DD.GEODE_BLOCKS) do
    if def.biome == b and (not def.from or r >= def.from) then pick = def end
  end
  return pick
end

-- the Cabinet's 18 crystals, 2 a geode tier; a Perfect geode may hold one its cat hasn't found (1 in 8)
DD.CRYSTALS = {
  { key = "c_rosequartz",  tier = 1, name = "Elwynn Rose Quartz",      icon = "INV_Misc_Gem_Pearl_03",      tint = { 1, 0.75, 0.85 },
    lore = "Pink as the Elwynn dawn. The kobolds of Fargodeep think it tastes of candle wax." },
  { key = "c_candlequartz", tier = 1, name = "Fargodeep Candle Quartz", icon = "INV_Misc_Gem_Opal_03",       tint = { 1, 0.82, 0.5 },
    lore = "It holds a tiny flame of light inside, like a kobold candle that never goes out." },
  { key = "c_seaglass",    tier = 2, name = "Moonbrook Sea Glass",      icon = "INV_Misc_Gem_Crystal_02",    tint = { 0.55, 0.9, 1 },
    lore = "Smoothed by the sea water that flooded the Deadmines under Moonbrook." },
  { key = "c_sunstone",    tier = 2, name = "Westfall Sunstone",        icon = "INV_Misc_Gem_Opal_01",       tint = { 1, 0.85, 0.35 },
    lore = "Golden as the Westfall wheat the Defias left to rot." },
  { key = "c_bluestone",   tier = 3, name = "Loch Modan Bluestone",     icon = "INV_Misc_Gem_Sapphire_02",   tint = { 0.45, 0.6, 1 },
    lore = "The blue of the Loch on a still morning, found deep under the Silver Stream Mine." },
  { key = "c_amethyst",    tier = 3, name = "Thelsamar Amethyst",       icon = "INV_Misc_Gem_Amethyst_01",   tint = { 0.78, 0.55, 1 },
    lore = "The dwarves of Thelsamar set these in their mugs. The Tunnel Rats eat off them." },
  { key = "c_topaz",       tier = 4, name = "Stonevault Topaz",         icon = "INV_Misc_Gem_Opal_02",       tint = { 1, 0.72, 0.3 },
    lore = "Warm as Badlands sand. The Stonevault troggs fight over every one." },
  { key = "c_prism",       tier = 4, name = "Norgannon Prism",          icon = "INV_Misc_Gem_Diamond_01",    tint = { 0.85, 0.95, 1 },
    lore = "Cut in straight Titan lines, like the Discs of Norgannon deep in Uldaman." },
  { key = "c_fireopal",    tier = 5, name = "Searing Gorge Fire Opal",  icon = "INV_Misc_Gem_Ruby_02",       tint = { 1, 0.45, 0.3 },
    lore = "It glows like the slag pits of the Cauldron long after you take it out." },
  { key = "c_citrine",     tier = 5, name = "Thorium Point Citrine",    icon = "INV_Misc_Gem_Opal_01",       tint = { 1, 0.9, 0.4 },
    lore = "The Thorium Brotherhood pays well for these, and asks no questions." },
  { key = "c_garnet",      tier = 6, name = "Shadowforge Garnet",       icon = "INV_Misc_Gem_Bloodstone_01", tint = { 0.95, 0.22, 0.3 },
    lore = "Dark red, like the forges of Shadowforge City." },
  { key = "c_onyx",        tier = 6, name = "Anvilrage Onyx",           icon = "INV_Misc_Gem_06",            tint = { 0.45, 0.42, 0.5 },
    lore = "The Anvilrage guards polish these for their emperor, Dagran Thaurissan." },
  { key = "c_smokyquartz", tier = 7, name = "Lothos Smoky Quartz",      icon = "INV_Misc_Gem_Crystal_01",    tint = { 0.7, 0.62, 0.85 },
    lore = "Found near Lothos Riftwaker's ledge, where the smoke of the Molten Core comes up." },
  { key = "c_obsidianshard", tier = 7, name = "Blackrock Obsidian Shard", icon = "INV_Stone_15",           tint = { 0.6, 0.5, 0.85 },
    lore = "Glass made where lava met water under Blackrock Mountain." },
  { key = "c_fireagate",   tier = 8, name = "Magmadar Fire Agate",      icon = "INV_Misc_Gem_Bloodstone_02", tint = { 1, 0.55, 0.2 },
    lore = "Banded like the hide of Magmadar, the great core hound." },
  { key = "c_embercrystal", tier = 8, name = "Garr Ember Crystal",      icon = "INV_Misc_Gem_Ruby_02",       tint = { 1, 0.65, 0.3 },
    lore = "It hums like the firesworn that circle Garr." },
  { key = "c_heartstone",  tier = 9, name = "Golemagg Heartstone",      icon = "INV_Misc_Gem_Bloodstone_01", tint = { 1, 0.35, 0.2 },
    lore = "As heavy as Golemagg the Incinerator's heart, and nearly as hot." },
  { key = "c_sulfsunstone", tier = 9, name = "Sulfuron Sunstone",       icon = "INV_Misc_Gem_Opal_01",       tint = { 1, 0.88, 0.45 },
    lore = "A spark of the Firelord's own hammer, caught in stone." },
}
DD.CRYSTAL_BY_KEY = {}
for i, c in ipairs(DD.CRYSTALS) do c.index = i; DD.CRYSTAL_BY_KEY[c.key] = c end

-- the 12 relics (design 4.3): a glinting block in its biome, about 1 dive in 25, each found once. The
-- relics of the deeper halls wait for their milestone with their biome (DD.BiomeOpen).
DD.RELICS = {
  { key = "candle",  biome = 2, name = "Fargodeep Kobold Candle",  icon = "INV_Misc_Candle_02",
    lore = "A stub of wax a Fargodeep kobold would not let go of. You no take candle." },
  { key = "lamp",    biome = 3, name = "Defias Miner's Lamp",      icon = "INV_Misc_Lantern_01",
    lore = "Left behind in the Deadmines when Edwin VanCleef's miners ran from the flood." },
  { key = "compass", biome = 4, name = "Ironband's Compass",       icon = "INV_Misc_PocketWatch_02",
    lore = "Prospector Ironband lost it in Loch Modan. The needle still swings toward iron." },
  { key = "idol",    biome = 5, name = "Stonevault Trogg Idol",    icon = "INV_Misc_Idol_03",
    lore = "A lumpy stone idol the troggs of Uldaman carved for their chieftain." },
  { key = "seal",    biome = 6, name = "Thorium Brotherhood Seal", icon = "INV_Misc_Rune_06",
    lore = "The seal of the dwarves of Thorium Point, pressed in red wax." },
  { key = "key",     biome = 7, name = "Shadowforge Key",          icon = "INV_Misc_Key_14",
    lore = "It opens the gates of Shadowforge City. The Anvilrage Guardsmen carry them too." },
  { key = "mug",     biome = 7, name = "Dark Iron Ale Mug",        icon = "INV_Drink_05",
    lore = "From the Grim Guzzler. Plugger Spazzring swears it was never his." },
  { key = "fiery",   biome = 8, name = "Fiery Core",               icon = "INV_Misc_Gem_Bloodstone_02",
    lore = "Still warm and still glowing. Best not held for long." },
  { key = "lavacore", biome = 9, name = "Lava Core",               icon = "INV_Misc_Gem_Bloodstone_01",
    lore = "The cooled heart of a lava elemental from the Molten Core." },
  { key = "ingot",   biome = 9, name = "Sulfuron Ingot",           icon = "INV_Ingot_Eternium",
    lore = "Pure Sulfuron, the metal of the Firelord's own hammer." },
  { key = "rune",    biome = 9, name = "Rune of the Firelord",     icon = "INV_Misc_Rune_02",
    lore = "One of the runes the Flamewakers keep burning across the Molten Core." },
  { key = "ember",   biome = 10, name = "Executus's Ember",        icon = "Spell_Fire_Fire",
    lore = "An ember from Majordomo Executus's own fire, the one he summons the Firelord with." },
}
DD.RELIC_BY_KEY = {}
for i, rl in ipairs(DD.RELICS) do
  rl.index = i
  DD.RELIC_BY_KEY[rl.key] = rl
  local bio = DD.BIOMES[rl.biome]
  local rock = DD.BLOCKS[DD.B[bio.rock[1][1]]]
  rl.block = block({ key = "relic_" .. rl.key, name = "Glinting " .. rock.name:lower(), kind = "relic", H = rock.H,
                     tint = { 1, 0.85, 0.4 }, relic = rl.key, biome = rl.biome, glint = "relic" }).id
end

-- (M7) the set pieces of the deep halls: a Rune of the Firelord (the Molten Core, 2 a dive) burns for 20 s
-- once your light finds it, and erupts as lava unless water or the Aqual Quintessence douses it first
-- (digging it lets the lava out too); a Grim Guzzler keg (Blackrock Depths, 3 dives in 10 lay one) is
-- tapped with one swing for 20 s of faster swings
block({ key = "rune", name = "Rune of the Firelord", kind = "rune", H = 165, hazard = "lava", glint = "rune",
        tint = { 1, 0.55, 0.15 }, biome = 9,
        tell = "Douse it with water or the Aqual Quintessence in 20 s, or it erupts" })
block({ key = "keg", name = "Grim Guzzler keg", kind = "keg", H = 1, glint = "relic", tint = { 0.72, 0.45, 0.22 }, biome = 7,
        tell = "Dark Iron Ale. One swing taps it: 30% faster swings for 20 s" })

-- what the Cabinet gives: a cosmetic for each full row of 6 crystals, and every 4 relics (design 6.4);
-- the title for all 18 crystals. id: the cosmetic's item (granted once the item is in the game)
DD.CABINET_ROWS = {
  { row = 1, key = "lantern", id = "set_ddreg_lantern", name = "Geode Lantern",  slot = "off hand" },
  { row = 2, key = "satchel", id = "set_ddreg_satchel", name = "Crystal Satchel", slot = "back" },
  { row = 3, key = "chips",   id = "set_ddreg_chips",   name = "Crystal Chips",  slot = "tap effect" },
}
DD.RELIC_REWARDS = {
  { n = 4, key = "cartpack", id = "set_ddreg_cart", name = "Ore Cart Pack", slot = "back" },
  { n = 8, key = "sulfpick", id = "set_ddreg_pick", name = "Sulfuron Pick", slot = "main hand" },
}
DD.GEODE_TITLE = "the Geode Whisperer"

---------------------------------------------------------------- creatures (design 2.6, M3)
-- kind: walker (walks floors, turns at walls), caster (stands, casts), flyer (flies through open
-- cells), thrower (patrols a ledge, throws hammers along its row), chaser (crawls after the cat).
-- hits: bonks to knock it out at Brawler's Paws 0. step: seconds a cell. glim: Glimmer it drops
-- (part of the pouch's Glimmer, so a knockout halves it). candle: the chance of a Kobold Candle
-- (+8 s of oil). ore: { block key, count, chance } dropped on the floor. rare: the chance a knocked-out
-- one (not a fizzled or burned one) leaves a rare find for the Bag, tier rolled for its depth, only while
-- the day has finds left (the Lava Spawn's 3%, design 2.6). names: by biome.
-- frame: its first cell in creatures.tga (two frames side by side). tip: one short clause for the
-- one-line status strip (the whole hover line stays under 110 characters; the paws tooltip says how to bonk).
DD.MOBS = {
  kobold = { key = "kobold", kind = "walker", hits = 2, step = 0.45, glim = 2, candle = 0.5, steal = true,
    name = "Kobold Tunneler", names = { [1] = "Kobold Vermin" }, frame = 0,
    shout = "You no take candle.",
    tip = "Steals your top ore and runs. Bonk it to get the ore back." },
  geomancer = { key = "geomancer", kind = "caster", hits = 3, glim = 6, candle = 1, ore = { "o_iron", 3, 0.1 },
    name = "Tunnel Rat Geomancer", frame = 2, every = 6, glow = 1, range = 6,
    tip = "When it can see your cat it glows, then walls your cat in with gravel." },
  bat = { key = "bat", kind = "flyer", hits = 1, step = 0.3, glim = 1, bite = true, fly = true,
    name = "Cave Bat", names = { [5] = "Vampire Bat", [6] = "Vampire Bat" }, frame = 4, chase = 4,
    tip = "Drawn to your light, it bites for a paw. One bonk shoos it away." },
  ambusher = { key = "ambusher", kind = "thrower", hits = 4, step = 0.6, glim = 15, ore = { "o_mithril", 2, 1 },
    name = "Shadowforge Ambusher", frame = 6, windup = 0.8, range = 5, cool = 2.5,
    tip = "Patrols a ledge and throws its hammer when your cat is in its row." },
  taskmaster = { key = "taskmaster", kind = "thrower", hits = 4, step = 0.6, glim = 15, ore = { "o_thorium", 2, 1 },
    name = "Dark Iron Taskmaster", frame = 8, windup = 0.8, range = 5, cool = 2.5,
    tip = "Patrols a ledge and throws its hammer when your cat is in its row." },
  lavaspawn = { key = "lavaspawn", kind = "chaser", hits = 6, step = 0.5, glim = 30, fire = true, knock = true,
    name = "Lava Spawn", frame = 10, fizzle = 15, rare = 0.03,
    tip = "Chases your cat out of lava. Water stops it. Fizzles in 15 s, may drop a rare find." },
  -- (M7, DeepdelveDeep.lua) the deep halls. burst: hammers thrown in a row; relic: { relic, chance } a
  -- knocked-out one leaves that relic when the cat hasn't found it; find: the rare find it leaves
  -- (instead of one rolled for the depth); trail: seconds its fire trail burns; explode: the radius it
  -- blows up with when it goes down; tough: falling rock and blasts only hurt it; noArrive: never one
  -- of the later arrivals (it is made with the mine)
  anvilrage = { key = "anvilrage", kind = "thrower", hits = 6, step = 0.6, glim = 40, ore = { "o_darkiron", 3, 1 },
    name = "Anvilrage Guardsman", frame = 16, windup = 0.8, range = 5, cool = 3, burst = 2, relic = { "key", 0.02 },
    tip = "Throws two hammers along its row after a wind up. May carry a Shadowforge Key." },
  demolitionist = { key = "demolitionist", kind = "sapper", hits = 3, step = 0.5, glim = 0, bomb = 1,
    name = "Dark Iron Demolitionist", frame = 18, fuse = 3, radius = 2, cool = 9, range = 6,
    tip = "Plants a 3 s charge by your cat. Drops Dense Blasting Powder." },
  fireguard = { key = "fireguard", kind = "chaser", hits = 6, step = 0.5, glim = 30, fire = true, knock = true,
    name = "Fireguard", frame = 20, fizzle = 15, rare = 0.03, find = "bloodmountain",
    tip = "Chases your cat out of lava. Water stops it. Fizzles in 15 s, 3% Blood of the Mountain." },
  lavaelem = { key = "lavaelem", kind = "chaser", hits = 8, step = 0.55, glim = 60, fire = true, knock = true,
    name = "Lava Elemental", frame = 22, fizzle = 15, trail = 3,
    tip = "Chases your cat and leaves burning rock behind it for 3 s. Water stops it." },
  surger = { key = "surger", kind = "charger", hits = 8, step = 0.6, glim = 120, fire = true,
    name = "Lava Surger", frame = 24, glow = 1, range = 8, cool = 3, dash = 0.12, relic = { "fiery", 0.03 },
    tip = "Glows for 1 s, then charges along its row to the first rock. Step out of its row." },
  firesworn = { key = "firesworn", kind = "chaser", hits = 5, step = 0.8, glim = 100, fire = true, explode = 1,
    name = "Firesworn", frame = 26, boom = 0.5,
    tip = "A slow chaser that explodes when it goes down. Bonk it from 2 cells away." },
  giant = { key = "giant", kind = "giant", hits = 20, glim = 0, tough = true, noArrive = true, rubble = { "o_elementium", 2, 4 },
    name = "Molten Giant", frame = 28, wake = 1, sleep = 3, stomp = 3, span = 2,
    tip = "Asleep. Each bonk wakes it, and its stomp drops loose rock within 3 columns." },
}
-- creatures.tga: 8 x 4 cells of 64 px (each creature two frames, then the hammer, the candle, the
-- knockout stars and the Geomancer's spell swirl; from cell 16 the creatures of the deep halls, then
-- the Demolitionist's charge and the Lava Elemental's fire)
DD.MOB_ART = { hammer = 12, candle = 13, stars = 14, swirl = 15, charge = 30, flame = 31 }
function DD.MobName(key, biome)
  local m = DD.MOBS[key]
  if not m then return "" end
  return (m.names and m.names[biome]) or m.name
end

---------------------------------------------------------------- upgrades (design 5.2)
-- cost of the next level = base x growth ^ L, two significant figures. gate: the biome this run's
-- record must have reached ("geode": the cat's first geode). tiers: the name at a level. later: the
-- milestone that brings it (hidden from the Upgrades tab and not for sale until then).
-- Upgrade 13, the Mine Lift, is the lift list below (one buy a stop).
DD.UPGRADES = {
  -- (M8 balance) 40 x 1.45 ^ L, not the design's 12 x 1.62 ^ L: the first levels cost more (so a day of
  -- dives can't buy the Iron Pickaxe), the late ones less (so the Molten Core is a climb, not a two-week
  -- wall). tools/deepdelve_sim.py, skill 0.8, 12 then 8 dives a day, over 4 seeds: Uldaman day 3 to 4, the
  -- Cauldron 5 to 6, Blackrock Depths 9 to 10, the Magma Halls 13 to 14, Deep Strata 14 to 15, the Molten
  -- Core 28 to 30 and Ragnaros's chamber day 34 to 35
  { key = "pick",   name = "Pickaxe",               base = 40,   growth = 1.45, max = 60,
    tiers = { { 0, "Copper Pickaxe" }, { 4, "Bronze Pickaxe" }, { 10, "Iron Pickaxe" }, { 16, "Mithril Pickaxe" },
              { 22, "Thorium Pickaxe" }, { 30, "Arcanite Pickaxe" }, { 40, "Dark Iron Pickaxe" }, { 50, "Elementium Pickaxe" } } },
  { key = "paws",   name = "Strong Paws",           base = 25,   growth = 1.9,  max = 20 },
  { key = "oil",    name = "Lantern Oil",           base = 15,   growth = 1.75, max = 15 },
  { key = "wick",   name = "Brighter Wick",         base = 40,   growth = 2.4,  max = 8 },
  { key = "pouch",  name = "Ore Pouch",             base = 20,   growth = 1.6,  max = 25,
    tiers = { { 0, "Linen Sack" }, { 5, "Wool Sack" }, { 10, "Silk Sack" }, { 15, "Mageweave Sack" }, { 20, "Runecloth Sack" } } },
  { key = "cart",   name = "Mine Cart",             base = 600,  growth = 12,   max = 3,  gate = 2 },
  { key = "ladder", name = "Ladders",               base = 30,   growth = 1.8,  max = 8 },
  { key = "powder", name = "Blasting Powder",       base = 150,  growth = 2.0,  max = 8,  gate = 3,
    tiers = { { 1, "Rough Blasting Powder" }, { 2, "Coarse Blasting Powder" }, { 3, "Heavy Blasting Powder" },
              { 4, "Solid Blasting Powder" }, { 5, "Dense Blasting Powder" } } },
  { key = "sense",  name = "Prospector's Instinct", base = 200,  growth = 2.6,  max = 6,  gate = 2 },
  { key = "fur",    name = "Thick Fur",             base = 300,  growth = 10,   max = 3,  gate = 3 },
  { key = "luck",   name = "Lucky Paw",             base = 150,  growth = 2.3,  max = 20, gate = 4 },
  { key = "ear",    name = "Geologist's Ear",       base = 250,  growth = 2.6,  max = 6,  gate = "geode" },
  { key = "brawl",  name = "Brawler's Paws",        base = 80,   growth = 2,    max = 6,  gate = 2 },
  { key = "ward",   name = "Fire Ward Charm",       base = 5000, growth = 4,    max = 5,  gate = 7 },
  { key = "gauge",  name = "Gnomish Depth Gauge",   base = 1000, growth = 3,    max = 3,  gate = 4 },
  { key = "drill",  name = "Venture Co. Drill Rig", base = 400,  growth = 2.1,  max = 12, gate = 4 },
  { key = "track",  name = "Mine Cart Track",       base = 20000, growth = 8,   max = 3,  gate = 5 },
}
DD.UPGRADE_BY_KEY = {}
for _, u in ipairs(DD.UPGRADES) do DD.UPGRADE_BY_KEY[u.key] = u end

-- the Mine Lift: one stop at the top of each biome 2 to 9; LIFT_OPEN: the deepest stop on sale now
-- (the stops of held-back biomes come with their milestone)
DD.LIFT_FIRST, DD.LIFT_LAST = 2, 9
DD.LIFT_OPEN = DD.LIFT_FIRST - 1
for b = DD.LIFT_FIRST, DD.LIFT_LAST do if DD.BiomeOpen(b) and b == DD.LIFT_OPEN + 1 then DD.LIFT_OPEN = b end end

---------------------------------------------------------------- Deep Strata perks (design 5.7)
DD.PERKS = {
  { key = "lift",    name = "Lift Pass",        costs = { 1, 2, 3, 5, 8, 13 } },
  { key = "head",    name = "Head Start",       costs = { 2, 4, 8, 16 } },
  { key = "deep",    name = "Deep Pockets",     costs = { 1, 2, 4, 8, 16 } },
  { key = "luck",    name = "Old Miner's Luck", costs = { 3, 6, 12 } },
  { key = "steady",  name = "Steady Drill",     costs = { 4, 8, 16 } },
  { key = "satchel", name = "Bigger Satchel",   costs = { 10 } },
  { key = "ninth",   name = "Ninth Life",       costs = { 15 } },
  { key = "ember",   name = "Ember Heart",      costs = { 5, 10, 20 } },
}
DD.PERK_BY_KEY = {}
for _, p in ipairs(DD.PERKS) do DD.PERK_BY_KEY[p.key] = p end

---------------------------------------------------------------- how a dive ends (the Dive Report's first line)
DD.ENDINGS = {
  headup = "Your cat climbs the rope and banks the haul.",
  clean  = "Your cat climbs the rope with oil to spare: +10% Glimmer for a clean dive.",
  out    = "Your lantern gutters out. Your cat feels its way back along the rope.",
  ko     = "%s drag your cat out by the tail. Half the pouch is lost, the Lockbox is safe.",
  logout = "Your cat heads up while you are away.",
  logoutHurt = "Your cat was hurt when you left, so it heads up with half the pouch. The Lockbox is safe.",
}
