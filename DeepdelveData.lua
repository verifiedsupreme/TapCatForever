-- TapCatForever: Deepdelve data (1.8.0). Data only: blocks, biomes, ores, gems, upgrades, Strata perks
-- and the dive's numbers. Deepdelve.lua holds the rules, UI_Deepdelve.lua the scene.
--
-- The world is 16 columns wide (column 0 is the lift shaft) and 405 rows deep. One row is one
-- yard. Row 0 is the Elwynn grass line; Ragnaros's chamber fills rows 395 to 404.
-- M1 filled the upper mines (biomes 1 to 4) with ore and gems; M3 added hazards, creatures, Uldaman
-- and the Cauldron. The deeper bands exist with their rock, lift stops and cart stations so the
-- world is whole; their ores, gems, creatures and hazards come with M7.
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
DD.BLOCKS = {}
DD.B = {}
local function block(def)
  local id = #DD.BLOCKS + 1
  def.id = id
  DD.BLOCKS[id] = def
  DD.B[def.key] = id
  return def
end
DD.B.air = 0
DD.BLOCKS[0] = { id = 0, key = "air", name = "Open tunnel", kind = "air", H = 0 }

-- rock
block({ key = "grass",     name = "Elwynn grass",     kind = "rock", H = 1,   tint = { 0.36, 0.62, 0.22 } })
block({ key = "dirt",      name = "Dirt",             kind = "rock", H = 1,   tint = { 0.48, 0.33, 0.2 } })
block({ key = "roots",     name = "Tangled roots",    kind = "rock", H = 1,   tint = { 0.42, 0.3, 0.18 }, worm = true })
block({ key = "clay",      name = "Clay",             kind = "rock", H = 2,   tint = { 0.66, 0.42, 0.28 } })
block({ key = "gravel",    name = "Gravel",           kind = "rock", H = 2,   tint = { 0.6, 0.57, 0.52 }, loose = true })
block({ key = "sandstone", name = "Sandstone",        kind = "rock", H = 3,   tint = { 0.82, 0.66, 0.4 } })
block({ key = "stone",     name = "Stone",            kind = "rock", H = 5,   tint = { 0.55, 0.55, 0.57 } })
block({ key = "granite",   name = "Granite",          kind = "rock", H = 8,   tint = { 0.5, 0.55, 0.62 } })
block({ key = "slate",     name = "Badlands slate",   kind = "rock", H = 14,  tint = { 0.6, 0.35, 0.27 } })
block({ key = "basalt",    name = "Basalt",           kind = "rock", H = 26,  tint = { 0.25, 0.24, 0.26 } })
block({ key = "blackrock", name = "Blackrock",        kind = "rock", H = 48,  tint = { 0.18, 0.16, 0.17 } })
block({ key = "magma",     name = "Magma crust",      kind = "rock", H = 90,  tint = { 0.55, 0.22, 0.1 } })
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
ore({ key = "o_tin",        ore = "tin",        name = "Tin Ore",        H = 5,   glim = 5,    mat = "tin",
      icon = "INV_Ore_Tin_01",      tint = { 0.72, 0.75, 0.7 } })
ore({ key = "o_silver",     ore = "silver",     name = "Silver Ore",     H = 6,   glim = 8,    secs = 10,
      icon = "INV_Stone_16",        tint = { 0.85, 0.88, 0.92 } })
ore({ key = "o_iron",       ore = "iron",       name = "Iron Ore",       H = 8,   glim = 12,   mat = "iron",
      icon = "INV_Ore_Iron_01",     tint = { 0.62, 0.45, 0.38 } })
ore({ key = "o_gold",       ore = "gold",       name = "Gold Ore",       H = 10,  glim = 20,   secs = 20,
      icon = "INV_Ore_Copper_01",   tint = { 1, 0.82, 0.25 } })
ore({ key = "o_mithril",    ore = "mithril",    name = "Mithril Ore",    H = 14,  glim = 28,   mat = "mithril",
      icon = "INV_Ore_Mithril_02",  tint = { 0.55, 0.8, 0.7 } })
ore({ key = "o_truesilver", ore = "truesilver", name = "Truesilver Ore", H = 18,  glim = 45,   secs = 40,
      icon = "INV_Ore_Truesilver_01", tint = { 0.8, 0.85, 1 } })
ore({ key = "o_thorium",    ore = "thorium",    name = "Thorium Ore",    H = 26,  glim = 65,   mat = "thorium",
      icon = "INV_Ore_Thorium_02",  tint = { 0.45, 0.75, 0.45 } })
ore({ key = "o_arcane",     ore = "arcane",     name = "Arcane Crystal", H = 34,  glim = 260,  mat = "arcane", rare = true,
      icon = "INV_Misc_Gem_Crystal_01", tint = { 0.75, 0.5, 1 } })
ore({ key = "o_darkiron",   ore = "darkiron",   name = "Dark Iron Ore",  H = 48,  glim = 150,  mat = "darkiron",
      icon = "INV_Ore_Mithril_01",  tint = { 0.5, 0.25, 0.25 } })
ore({ key = "o_obsidian",   ore = "obsidian",   name = "Obsidian",       H = 90,  glim = 340,  mat = "obsidian",
      icon = "INV_Stone_15",        tint = { 0.3, 0.2, 0.4 } })
ore({ key = "o_elementium", ore = "elementium", name = "Elementium Ore", H = 165, glim = 760,  mat = "elementium",
      icon = "INV_Stone_SharpeningStone_01", tint = { 0.4, 0.8, 1 } })
ore({ key = "o_sulfuron",   ore = "sulfuron",   name = "Sulfuron vein",  H = 200, glim = 1700, mat = "elementium", matN = 2,
      icon = "INV_Ore_Arcanite_02", tint = { 1, 0.6, 0.15 } })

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
gem({ key = "g_shadowgem",  name = "Shadowgem",          H = 5,  glim = 20,  icon = "INV_Misc_Gem_Amethyst_01", tint = { 0.55, 0.3, 0.75 } })
gem({ key = "g_mossagate",  name = "Moss Agate",         H = 5,  glim = 25,  icon = "INV_Misc_Gem_Emerald_02",  tint = { 0.45, 0.7, 0.4 } })
gem({ key = "g_moonstone",  name = "Lesser Moonstone",   H = 6,  glim = 35,  icon = "INV_Misc_Gem_Pearl_03",    tint = { 0.8, 0.85, 1 } })
gem({ key = "g_jade",       name = "Jade",               H = 8,  glim = 50,  icon = "INV_Misc_Gem_Emerald_01",  tint = { 0.3, 0.8, 0.5 } })
gem({ key = "g_citrine",    name = "Citrine",            H = 8,  glim = 80,  icon = "INV_Misc_Gem_Opal_01",     tint = { 1, 0.85, 0.3 } })
gem({ key = "g_aquamarine", name = "Aquamarine",         H = 14, glim = 120, icon = "INV_Misc_Gem_Crystal_02",  tint = { 0.4, 0.85, 0.95 } })
gem({ key = "g_opal",       name = "Large Opal",         H = 26, glim = 220, icon = "INV_Misc_Gem_Opal_02",     tint = { 1, 0.7, 0.45 } })
gem({ key = "g_emerald",    name = "Huge Emerald",       H = 26, glim = 300, icon = "INV_Misc_Gem_Emerald_01",  tint = { 0.2, 0.9, 0.4 } })
gem({ key = "g_sapphire",   name = "Blue Sapphire",      H = 26, glim = 300, icon = "INV_Misc_Gem_Sapphire_02", tint = { 0.25, 0.45, 1 } })
gem({ key = "g_diamond",    name = "Azerothian Diamond", H = 26, glim = 450, icon = "INV_Misc_Gem_Diamond_01",  tint = { 0.9, 0.95, 1 } })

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
rareNode({ key = "r_blackdiamond",  name = "Black Diamond node",         H = 6,  glim = 60,   find = "blackdiamond",  from = 3, w = 60,
           icon = "INV_Misc_Gem_06",            tint = { 0.35, 0.35, 0.45 } })
rareNode({ key = "r_starruby",      name = "Star Ruby node",             H = 16, glim = 250,  find = "starruby",      from = 5, w = 30,
           icon = "INV_Misc_Gem_Ruby_02",       tint = { 1, 0.25, 0.35 } })
rareNode({ key = "r_bloodmountain", name = "Blood of the Mountain node", H = 50, glim = 1200, find = "bloodmountain", from = 7, w = 10,
           icon = "INV_Misc_Gem_Bloodstone_01", tint = { 0.75, 0.08, 0.12 } })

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
  -- below: rock and structure only until their milestone fills them (later: held back, see DD.BiomeOpen)
  { key = "brd", name = "Blackrock Depths", place = "Shadowforge City", top = 245, bottom = 299, v = 150, later = "M7",
    rock = { { "blackrock", 100 } }, floor = "blackrock", ores = {}, gems = {}, gemRate = 0, pockets = { 1, 2 },
    rescue = "The Thorium Brotherhood",
    lore = "The Dark Iron capital, ruled by Emperor Dagran Thaurissan under Blackrock Mountain.",
    color = { 0.3, 0.12, 0.1 } },
  { key = "magma", name = "The Magma Halls", place = "Blackrock Mountain", top = 300, bottom = 344, v = 340, later = "M7",
    rock = { { "magma", 100 } }, floor = "magma", ores = {}, gems = {}, gemRate = 0, pockets = { 1, 2 },
    rescue = "The Thorium Brotherhood",
    lore = "The burning way down to the Molten Core, past Lothos Riftwaker.",
    color = { 0.85, 0.4, 0.12 } },
  { key = "mc", name = "The Molten Core", place = "Blackrock Mountain", top = 345, bottom = 394, v = 760, later = "M7",
    rock = { { "corerock", 100 } }, floor = "corerock", ores = {}, gems = {}, gemRate = 0, pockets = { 1, 2 },
    rescue = "The Thorium Brotherhood",
    lore = "Ragnaros's realm, where Majordomo Executus keeps watch over the Firelord's servants.",
    color = { 0.7, 0.15, 0.08 } },
  { key = "chamber", name = "Ragnaros's Chamber", place = "the Molten Core", top = 395, bottom = 404, v = 1700, chamber = true, later = "M8",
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

---------------------------------------------------------------- creatures (design 2.6, M3)
-- kind: walker (walks floors, turns at walls), caster (stands, casts), flyer (flies through open
-- cells), thrower (patrols a ledge, throws hammers along its row), chaser (crawls after the cat).
-- hits: bonks to knock it out at Brawler's Paws 0. step: seconds a cell. glim: Glimmer it drops
-- (part of the pouch's Glimmer, so a knockout halves it). candle: the chance of a Kobold Candle
-- (+8 s of oil). ore: { block key, count, chance } dropped on the floor. names: by biome.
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
    name = "Lava Spawn", frame = 10, fizzle = 15,
    tip = "Chases your cat out of the lava. Water stops it, and it fizzles in 15 seconds." },
}
-- creatures.tga: 8 x 2 cells of 64 px (each creature two frames, then the hammer, the candle, the
-- knockout stars and the Geomancer's spell swirl)
DD.MOB_ART = { hammer = 12, candle = 13, stars = 14, swirl = 15 }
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
  { key = "pick",   name = "Pickaxe",               base = 12,   growth = 1.62, max = 60,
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
  { key = "ward",   name = "Fire Ward Charm",       base = 5000, growth = 4,    max = 5,  gate = 7, later = "M7" },
  { key = "gauge",  name = "Gnomish Depth Gauge",   base = 1000, growth = 3,    max = 3,  gate = 4 },
  { key = "drill",  name = "Venture Co. Drill Rig", base = 400,  growth = 2.1,  max = 12, gate = 4, later = "M7" },
  { key = "track",  name = "Mine Cart Track",       base = 20000, growth = 8,   max = 3,  gate = 5, later = "M7" },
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
