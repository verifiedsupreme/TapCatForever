-- TapCatForever: the Fargodeep Claim (1.9.0), data only. One mine per account that stays dug: the
-- layers, the blocks and how hard they are, what every block drops, the picks and the upgrade lines,
-- the landmarks and the mine goods (Bag materials with prof = "mine"). (v2, step 4) Nine layers: the 1.9.0 seven,
-- then the Magma Halls (rows 306-355) and the Molten Core (356-405), endless to the sides (MineGen.lua).
-- MineGen.lua makes the world from a seed, MineSave.lua keeps what was dug, Mine.lua holds the rules.
-- There is no timer, energy, oil, stamina, hazard, creature, banking, geode or mini-game anywhere in
-- the mine: only how hard the rock is slows a cat down (notes/1.9.0/mine_design.md).
--
-- Coordinates: (r, c) = (row, column). Row 0 is the Elwynn grass line, rows grow downwards, row -1 is
-- the surface the camp stands on. The mine mouth is column 0. The 1.9.0 world (the box generator version 1
-- makes) is columns -512 to 511 and rows 0 to 305; nothing else in the rules stops there (1.9.0 v2, the endless
-- mine: the save keys and the path search allow about a million columns each way and millions of rows, and
-- generator 2 makes every chunk outside the box: the same layers out to the sides, and the layers below).
local ADDON, TCF = ...
local floor, ceil, max, min, huge = math.floor, math.ceil, math.max, math.min, math.huge

local MN = TCF.MINE or {}
TCF.MINE = MN

---------------------------------------------------------------- the world's size
-- (v2, step 4) the generator version. Version 1 makes the chunks of the 1.9.0 box (chunk rows 0..19, columns
-- -512..511: its recipe as it was, with the Magma Halls in the layer list since the one re-freeze, so its
-- chunk row 19 holds the Halls' first rows); version 2 makes every other chunk, sideways at any depth and
-- below, with the same recipe and its own dice. Frozen from here: neither may ever change what it makes.
MN.GEN = 2
MN.SAVE = 2             -- the save format (MineSave.lua; 1: the first 1.9.0 keys, converted on load)
MN.CHUNK = 16           -- the world is made 16 x 16 cells at a time
-- the 1.9.0 world: the box generator version 1 makes (its chunks reach row 319, into the Magma Halls)
MN.COL_MIN, MN.COL_MAX = -512, 511
MN.ROW_MAX = 305        -- the last row of the 1.9.0 world (its 7 layers)
-- (v2, step 4) the nine named layers end at row 405 (MN.MADE_ROW_MAX keeps that name: the named rows). (v2, step 5)
-- Under them the Deeps go on without end, 40 rows each from row 406 (MN.DEEP_TOP); every cell under the sky, at any
-- column and depth, is made for good (MN.Made)
MN.MADE_ROW_MAX = 405
MN.NAMED = 9            -- the named layers (the Topsoil to the Molten Core); layer 9 + k is Deep k
MN.DEEP_TOP, MN.DEEP_ROWS = 406, 40
MN.DEEP_MAX = 2000      -- the rock's hardness and the picks stop growing at Deep 2,000 (1.3 ^ 2000 is still a number)
MN.SURFACE = -1         -- the row the cat walks on above the grass
MN.MOUTH_COL = 0        -- the mine mouth: a new cat starts on the grass above it
MN.CAMP_COL = -3        -- the camp beside the mouth (Go to camp ends here, on the grass)
-- (1.9.1) Gilly, the Claim Trader: her stall just east of the mouth, and the cell your cat stands on to trade with her
-- (Go up ends here). The decor slots start east of her stall (UI_MineCamp.lua's UM.SlotCol).
MN.GILLY_COL, MN.GILLY_STAND = 4, 3
MN.CX_MIN, MN.CX_MAX = MN.COL_MIN / MN.CHUNK, (MN.COL_MAX + 1) / MN.CHUNK - 1   -- -32 .. 31
MN.CY_MAX = floor(MN.ROW_MAX / MN.CHUNK)                                        -- 0 .. 19
MN.MADE_CY_MAX = floor(MN.MADE_ROW_MAX / MN.CHUNK)                              -- 0 .. 25
-- (v2) the keys: a chunk is cy * 131072 + (cx + 65536), a cell r * 2097152 + (c + 1048576), both exact in Lua 5.1
-- doubles. They hold columns -1,048,576 to 1,048,575 (about 44 hours of walking each way) and rows up to
-- KEY_ROW_MAX; the save keeps the cat inside that, and nothing else bounds the mine but the sky.
MN.KEY_COL_MIN, MN.KEY_COL_MAX = -1048576, 1048575
MN.KEY_ROW_MAX = 4194303
function MN.ChunkKey(cx, cy) return cy * 131072 + (cx + 65536) end
function MN.KeyChunk(k) local cy = floor(k / 131072); return k - cy * 131072 - 65536, cy end
function MN.CellKey(r, c) return r * 2097152 + (c + 1048576) end
function MN.KeyCell(k) local r = floor(k / 2097152); return r, k - r * 2097152 - 1048576 end
-- a cell the save can hold (rows from the grass line down)
function MN.Inside(r, c) return r >= 0 and r <= MN.KEY_ROW_MAX and c >= MN.KEY_COL_MIN and c <= MN.KEY_COL_MAX end
-- a cell of the 1.9.0 world (what generator version 1 makes)
function MN.InBox(r, c) return r >= 0 and r <= MN.ROW_MAX and c >= MN.COL_MIN and c <= MN.COL_MAX end
-- (v2, step 4) the generator version that makes chunk (cx, cy): 1 for the 1.9.0 box's chunks, 2 for every other
function MN.ChunkGen(cx, cy)
  if cy >= 0 and cy <= MN.CY_MAX and cx >= MN.CX_MIN and cx <= MN.CX_MAX then return 1 end
  return 2
end
-- (v2, step 4) a cell the generators make for good, at any column (the save counts its undiggable cells as dug);
-- (v2, step 5) with the Deeps, every row from the grass line down
function MN.Made(r, c) return r >= 0 end

---------------------------------------------------------------- the numbers
MN.N = {
  SWING = 0.40,                     -- seconds a swing
  HAFT = { 0.40, 0.373, 0.347, 0.32 },  -- swing time by Strong Haft rank (0..3)
  FAMILY = 0.9,                     -- Mining-family cats (Warrior, Paladin) swing 10% faster
  HOLD_MAX = 12,                    -- one press digs at most this many blocks in a row
  WHET = 0.05, WHET_MAX = 5,        -- Whetstone: +5% pick power a rank, 5 ranks a pick
  ORE_H = 1.25,                     -- ore is this much harder than the rock around it (5-6 hits at home down
                                    -- to Silver Stream, 7-9 in the harder deep layers)
  DEEP = 0.25,                      -- rock gets 25% harder from the top of a layer to its bottom
  LIGHT = { 3, 4, 5, 6 },           -- the helmet lamp's light radius by rank (0..3)
  PLACE = 2,                        -- right-click places or picks up this many cells from the cat
  RING = 12,                        -- (v2) a block of more swings than this gets a ring and a count while it is dug
  WEAR = 16,                        -- (v2) the blocks whose cracks the session remembers (the last one is saved)
  WALK = 0.15, CLIMB = 0.2, FALL = 0.07,   -- seconds a cell
  TRAVEL = 2.0,                     -- (1.9.0) Go to camp / Back to the face took at most this long (1.9.1: instant)
  PATH_MAX = 12000,                 -- cells a path search takes in, at most (about 35 ms at the cap in the
                                    -- test Lua; a block deep in the rock is turned down before any search)
}

---------------------------------------------------------------- mine goods (Bag materials, prof = "mine")
-- group: the Bag's Mine section (earth, stone, ore, bars, gems). secs: what one sells for, in seconds of
-- the selling cat's income (design 7.3; bars and goods are priced from what went into them, MineCamp).
-- The ores are their own items ("dug"), never the ore a Mining cat's veins bring in.
MN.MATS = {}
MN.MAT = {}
local function mat(key, name, icon, group, secs, extra)
  local m = { key = key, name = name, icon = icon, group = group, secs = secs }
  for k, v in pairs(extra or {}) do m[k] = v end
  MN.MATS[#MN.MATS + 1] = m
  MN.MAT[key] = m
  return m
end
-- earth
mat("mn_dirt",    "Dirt",          "INV_Misc_Dust_01",    "earth", 0.1)
mat("mn_worm",    "Earthworm",     "INV_Misc_MonsterTail_03", "earth", 0.2)
mat("mn_fibre",   "Root Fibre",    "INV_Misc_Root_01",    "earth", 0.2)
mat("mn_clay",    "Clay",          "INV_Misc_Dust_03",    "earth", 0.1)
mat("mn_gravel",  "Gravel",        "INV_Stone_05",        "earth", 0.1)
mat("mn_flint",   "Flint",         "INV_Stone_14",        "earth", 0.2)
mat("mn_sand",    "Sand",          "INV_Misc_Dust_04",    "earth", 0.1)
-- stone (real Classic names; Blackrock Chunk follows them)
mat("mn_rough",   "Rough Stone",     "INV_Stone_04", "stone", 0.15)
mat("mn_coarse",  "Coarse Stone",    "INV_Stone_02", "stone", 0.15)
mat("mn_heavy",   "Heavy Stone",     "INV_Stone_07", "stone", 0.15)
mat("mn_solid",   "Solid Stone",     "INV_Stone_10", "stone", 0.2)
mat("mn_dense",   "Dense Stone",     "INV_Stone_09", "stone", 0.25)
mat("mn_blackrock", "Blackrock Chunk", "INV_Stone_15", "stone", 0.25)
-- (v2, step 4) the Magma Halls and the Molten Core: the same seconds as Blackrock Depths (proposal 5.2)
mat("mn_scorched",  "Scorched Stone",  "INV_Stone_01", "stone", 0.25)
mat("mn_corestone", "Core Stone",      "INV_Stone_03", "stone", 0.25)
-- seams and ore
mat("mn_coal",      "Coal",           "INV_Misc_Orb_01",  "ore", 0.3)
mat("mn_salt",      "Rock Salt",      "INV_Misc_Dust_06", "ore", 0.6)
mat("mn_brimstone", "Brimstone",      "INV_Misc_Dust_05", "ore", 0.45)
mat("mn_copper",    "Copper Ore (dug)",     "INV_Ore_Copper_01",       "ore", 0.5, { dug = "copper" })
mat("mn_tin",       "Tin Ore (dug)",        "INV_Ore_Tin_01",          "ore", 0.5,   { dug = "tin" })
mat("mn_silver",    "Silver Ore (dug)",     "INV_Stone_16",            "ore", 0.65,   { dug = "silver" })
mat("mn_iron",      "Iron Ore (dug)",       "INV_Ore_Iron_01",         "ore", 0.5,   { dug = "iron" })
mat("mn_gold",      "Gold Ore (dug)",       "INV_Ore_Copper_01",       "ore", 0.65,   { dug = "gold" })
mat("mn_mithril",   "Mithril Ore (dug)",    "INV_Ore_Mithril_02",      "ore", 0.65,   { dug = "mithril" })
mat("mn_truesilver", "Truesilver Ore (dug)", "INV_Ore_Truesilver_01",  "ore", 0.9,   { dug = "truesilver" })
-- (the developer's selling choice) Thorium is dug in Blackrock Depths and two Deep kinds too, at the Cauldron's price:
-- 1.8 seconds (was 0.8) keeps it worth more than the stone around it there, now that the deeper layers sell for more
mat("mn_thorium",   "Thorium Ore (dug)",    "INV_Ore_Thorium_02",      "ore", 1.8,   { dug = "thorium" })
mat("mn_darkiron",  "Dark Iron Ore (dug)",  "INV_Ore_Mithril_01",      "ore", 0.8,  { dug = "darkiron" })
mat("mn_arcane",    "Arcane Crystal (dug)", "INV_Misc_Gem_Crystal_01", "ore", 6,  { dug = "arcane" })
mat("mn_sulfuron",  "Sulfuron Ore (dug)",   "INV_Ore_Arcanite_02",     "ore", 0.8,  { dug = "sulfuron" })
mat("mn_elementium", "Elementium Ore (dug)", "INV_Stone_SharpeningStone_01", "ore", 0.8, { dug = "elementium" })
-- gems
mat("mn_malachite",  "Malachite",          "INV_Misc_Gem_Emerald_03",  "gems", 2)
mat("mn_tigerseye",  "Tigerseye",          "INV_Misc_Gem_Opal_03",     "gems", 3)
mat("mn_shadowgem",  "Shadowgem",          "INV_Misc_Gem_Amethyst_01", "gems", 3)
mat("mn_mossagate",  "Moss Agate",         "INV_Misc_Gem_Emerald_02",  "gems", 3)
mat("mn_moonstone",  "Lesser Moonstone",   "INV_Misc_Gem_Pearl_03",    "gems", 4)
mat("mn_jade",       "Jade",               "INV_Misc_Gem_Emerald_01",  "gems", 4)
mat("mn_citrine",    "Citrine",            "INV_Misc_Gem_Opal_01",     "gems", 5)
mat("mn_aquamarine", "Aquamarine",         "INV_Misc_Gem_Crystal_02",  "gems", 5)
mat("mn_opal",       "Large Opal",         "INV_Misc_Gem_Opal_02",     "gems", 6)
mat("mn_emerald",    "Huge Emerald",       "INV_Misc_Gem_Emerald_01",  "gems", 7)
mat("mn_sapphire",   "Blue Sapphire",      "INV_Misc_Gem_Sapphire_02", "gems", 7)
mat("mn_diamond",    "Azerothian Diamond", "INV_Misc_Gem_Diamond_01",  "gems", 8)
mat("mn_fierycore",  "Fiery Core",         "INV_Misc_Gem_Ruby_02",     "gems", 8)
mat("mn_lavacore",   "Lava Core",          "INV_Misc_Gem_Bloodstone_01", "gems", 8)
-- (v2, step 5) the Deeps' gems, one for each of the five themes (the same gem every time a theme comes round)
mat("mn_nightglass",   "Night Glass",   "INV_Misc_Gem_Amethyst_02",  "gems", 8)
mat("mn_powercrystal", "Power Crystal", "INV_Misc_Gem_Crystal_02",   "gems", 8)
mat("mn_titanshard",   "Titan Shard",   "INV_Misc_Gem_Diamond_02",   "gems", 8)
mat("mn_jadeheart",    "Jade Heart",    "INV_Misc_Gem_Emerald_02",   "gems", 8)
mat("mn_stormpearl",   "Storm Pearl",   "INV_Misc_Gem_Pearl_04",     "gems", 8)
-- bars and goods (made at the camp from mine goods only, MineCamp.lua; their price comes from what went in)
mat("mn_bar_copper",     "Copper Bar",     "INV_Ingot_02",          "bars")
mat("mn_bar_tin",        "Tin Bar",        "INV_Ingot_05",          "bars")
mat("mn_bar_bronze",     "Bronze Bar",     "INV_Ingot_Bronze",      "bars")
mat("mn_bar_silver",     "Silver Bar",     "INV_Ingot_01",          "bars")
mat("mn_bar_iron",       "Iron Bar",       "INV_Ingot_Iron",        "bars")
mat("mn_bar_steel",      "Steel Bar",      "INV_Ingot_Steel",       "bars")
mat("mn_bar_gold",       "Gold Bar",       "INV_Ingot_03",          "bars")
mat("mn_bar_mithril",    "Mithril Bar",    "INV_Ingot_06",          "bars")
mat("mn_bar_truesilver", "Truesilver Bar", "INV_Ingot_08",          "bars")
mat("mn_bar_thorium",    "Thorium Bar",    "INV_Ingot_07",          "bars")
mat("mn_bar_sulfuron",   "Sulfuron Bar",   "INV_Ingot_Eternium",    "bars")
mat("mn_bar_elementium", "Elementium Bar", "INV_Ingot_Steel",       "bars")
mat("mn_brick",          "Brick",          "INV_Misc_StoneTablet_04", "bars")
mat("mn_glass",          "Glass",          "INV_Misc_Gem_Crystal_01", "bars")
mat("mn_candle",         "Kobold Candle",  "INV_Misc_Candle_02",    "bars", nil, { lamp = "candle" })
mat("mn_cutstone",       "Cut Stone",      "INV_Misc_StoneTablet_05", "bars")
mat("mn_mortar",         "Mortar",         "INV_Misc_Dust_02",      "bars")
mat("mn_soil",           "Potting Soil",   "INV_Misc_Dust_01",      "bars")
mat("mn_lantern",        "Iron Lantern",   "INV_Misc_Lantern_01",   "bars", nil, { lamp = "lantern" })
mat("mn_tile",           "Glazed Tile",    "INV_Misc_StoneTablet_02", "bars")
-- (v2, step 7) a curio the Claim Journal has already (MineJournal.lua): the Mason's Bench makes display cases of them
mat("mn_oldcurio",       "Old Curio",      (TCF.ART_PATH or "") .. "mine\\old_curio", "bars", 1, { found = true })

-- the plural of a good after a number above 1 ("4 Bricks", "Bronze Bars 4 / 10"); the stones, ores, earth
-- and most gems read the same either way ("30 Rough Stone", "12 Jade"). Dug ore keeps its "(dug)": a
-- Mining cat's Bag holds vein ore of the same name.
MN.PLURAL = {
  mn_worm = "Earthworms", mn_fibre = "Root Fibres", mn_blackrock = "Blackrock Chunks", mn_arcane = "Arcane Crystals (dug)",
  mn_shadowgem = "Shadowgems", mn_mossagate = "Moss Agates", mn_moonstone = "Lesser Moonstones", mn_opal = "Large Opals",
  mn_emerald = "Huge Emeralds", mn_sapphire = "Blue Sapphires", mn_diamond = "Azerothian Diamonds",
  mn_brick = "Bricks", mn_candle = "Kobold Candles", mn_oldcurio = "Old Curios", mn_lantern = "Iron Lanterns", mn_tile = "Glazed Tiles",
  mn_fierycore = "Fiery Cores", mn_lavacore = "Lava Cores",
  mn_powercrystal = "Power Crystals", mn_titanshard = "Titan Shards", mn_jadeheart = "Jade Hearts", mn_stormpearl = "Storm Pearls",
}
for _, m in ipairs(MN.MATS) do
  if m.key:find("^mn_bar_") then MN.PLURAL[m.key] = m.name .. "s" end
end
-- a good's name for n of it (n nil: the plural, for a label such as a cost bar's); goods from outside the
-- mine keep their own name
function MN.MatName(key, n)
  if n ~= 1 and MN.PLURAL[key] then return MN.PLURAL[key] end
  local m = MN.MAT[key] or (TCF.MAT_BY_KEY and TCF.MAT_BY_KEY[key])
  if n ~= 1 and m and m.plural then return m.plural end
  return m and m.name or tostring(key)
end
-- "a", "a and b", "a, b and c" (for the camp's player text)
function MN.JoinAnd(parts, n)
  n = n or #parts
  if n <= 1 then return parts[1] or "" end
  return table.concat(parts, ", ", 1, n - 1) .. " and " .. parts[n]
end

MN.MAT_GROUPS = {
  { key = "earth", name = "Earth" },
  { key = "stone", name = "Stone" },
  { key = "ore",   name = "Ore" },
  { key = "bars",  name = "Bars and goods" },
  { key = "gems",  name = "Gems" },
}

-- into the Bag: ordinary s.mats entries, so the Bag, crafting and selling code already works with them.
-- value 0: mine goods are priced in seconds of the selling cat's income (secs, design 7.3), not a flat
-- price, so the Bag's plain selling and stack trim leave them alone (TCF.MatSellable) until the mine's
-- own selling is there.
local function addMatRow(m)
  if not TCF.AddMat then return end
  TCF.AddMat(m.key, m.name, m.icon, 0, "mine")
  local row = rawget(TCF.MAT_BY_KEY, m.key)
  row.group, row.secs, row.dug, row.lamp, row.deep, row.plural = m.group, m.secs, m.dug, m.lamp, m.deep, m.plural
  if m.found then
    row.source, row.sourceShort = "Dug in the Fargodeep Claim: a curio your Claim Journal has already", "Mine"
  elseif m.group == "bars" then
    row.source, row.sourceShort = "Made at the camp by the mine (the Fargodeep Claim)", "Mine camp"
  else
    row.source, row.sourceShort = "Dug in the Fargodeep Claim (the mine)", "Mine"
  end
end
for _, m in ipairs(MN.MATS) do addMatRow(m) end

---------------------------------------------------------------- (v2, step 5) the Deeps' themes and their goods
-- Under the Molten Core the Deeps go on without end, 40 rows each, every one 30% harder and richer than the one
-- above (proposal 2.1). Five themes come round in turn; from the second time round each gets a numeral and a
-- deeper tint (Deep 6 is the Obsidian Deeps II). art: the theme's tiles (tiles_d1..d5, recoloured from the 1.9.0
-- layers' tiles by tools/make_mine_art.py); carry: the old ore that carries over (1.5% of cells); lava: the share
-- of caves with still lava in their floor. lm: the theme's landmark room (one in every Deep, with a chest).
MN.DEEP_THEMES = {
  { key = "obsidian", name = "Obsidian Deeps", rock = "Obsidian rock", stone = "Obsidian Rubble", ore = "Obsidian Ore", bar = "Obsidian Bar",
    gem = "mn_nightglass", pick = "Obsidian Pick", carry = "o_darkiron", lava = 0.4, water = 0, from = 6,
    icons = { ore = "INV_Ore_Mithril_01", bar = "INV_Ingot_Thorium", stone = "INV_Stone_15" },
    color = { 0.22, 0.17, 0.28 }, tint = { 0.86, 0.8, 0.96 }, lm = { "Obsidian shrine", "in the obsidian shrine" } },
  { key = "crystal", name = "Crystal Hollows", rock = "Crystal rock", stone = "Hollow Stone", ore = "Crystalline Ore", bar = "Crystalline Bar",
    gem = "mn_powercrystal", pick = "Crystal Pick", carry = "o_thorium", lava = 0, water = 0.3, from = 5,
    icons = { ore = "INV_Misc_Gem_Crystal_01", bar = "INV_Ingot_08", stone = "INV_Stone_10" },
    color = { 0.38, 0.5, 0.72 }, tint = { 0.85, 0.95, 1 }, lm = { "Crystal grotto", "in the crystal grotto" } },
  { key = "titan", name = "Titan Vaults", rock = "Vault rock", stone = "Vault Stone", ore = "Runed Ore", bar = "Runed Bar",
    gem = "mn_titanshard", pick = "Vault Pick", carry = "o_darkiron", lava = 0, water = 0.1, from = 4,
    icons = { ore = "INV_Ore_Truesilver_01", bar = "INV_Ingot_Eternium", stone = "INV_Stone_07" },
    color = { 0.5, 0.52, 0.42 }, tint = { 1, 0.96, 0.82 }, lm = { "Sealed vault", "in the sealed vault" } },
  { key = "earthen", name = "Earthen Halls", rock = "Earthen rock", stone = "Earthen Stone", ore = "Earthen Iron", bar = "Earthen Bar",
    gem = "mn_jadeheart", pick = "Earthen Pick", carry = "o_thorium", lava = 0, water = 0.25, from = 3,
    icons = { ore = "INV_Ore_Iron_01", bar = "INV_Ingot_Iron", stone = "INV_Stone_02" },
    color = { 0.42, 0.5, 0.3 }, tint = { 0.9, 1, 0.86 }, lm = { "Earthen hearth", "by the earthen hearth" } },
  { key = "rift", name = "Elemental Rift", rock = "Rift rock", stone = "Riftstone", ore = "Elemental Ore", bar = "Elemental Bar",
    gem = "mn_stormpearl", pick = "Rift Pick", carry = "o_darkiron", lava = 0.3, water = 0.15, from = 7,
    icons = { ore = "INV_Ore_Arcanite_01", bar = "INV_Ingot_Steel", stone = "INV_Stone_09" },
    color = { 0.45, 0.25, 0.55 }, tint = { 1, 0.86, 1 }, lm = { "Rift altar", "by the rift altar" } },
}
MN.DEEP_KINDS = { "ore", "bar", "stone" }
-- the Deeps a key can name (the save's rows reach about this far)
MN.DEEP_LAST = floor((MN.KEY_ROW_MAX - MN.DEEP_TOP) / MN.DEEP_ROWS) + 1
-- Deep k's theme (1..5) and the time round (1 the first)
function MN.DeepTheme(k) return (k - 1) % 5 + 1, floor((k - 1) / 5) + 1 end
-- " II", " III", ... (nothing the first time round)
local ROMAN = { { 1000, "M" }, { 900, "CM" }, { 500, "D" }, { 400, "CD" }, { 100, "C" }, { 90, "XC" }, { 50, "L" }, { 40, "XL" },
  { 10, "X" }, { 9, "IX" }, { 5, "V" }, { 4, "IV" }, { 1, "I" } }
function MN.Numeral(n)
  n = floor(n)
  if n <= 1 then return "" end
  if n > 3999 then return " " .. n end
  local out = ""
  for _, p in ipairs(ROMAN) do while n >= p[1] do out = out .. p[2]; n = n - p[1] end end
  return " " .. out
end
-- the key of Deep k's good of a kind ("mn_d6_ore", "mn_d6_bar", "mn_d6_stone")
function MN.DeepMatKey(k, kind) return "mn_d" .. floor(k) .. "_" .. kind end
-- (key) -> Deep, kind; nil for any other good
function MN.DeepOf(key)
  if type(key) ~= "string" then return nil end
  local k, kind = key:match("^mn_d(%d+)_(%a+)$")
  k = tonumber(k)
  if not k or k < 1 or k > MN.DEEP_LAST or (kind ~= "ore" and kind ~= "bar" and kind ~= "stone") then return nil end
  return k, kind
end
-- (v2, step 5) Deep k's goods are their own items (proposal 2.1: if Deep 6 shared goods with Deep 1, its pick could
-- be paid from rock that breaks in one swing), made and registered (TCF.AddMat) the first time anything asks for
-- one: the first drop, a save that holds one, a cost or a price. MN.MAT[key] builds them; MN.MATS keeps the fixed list.
local function deepMat(key)
  local k, kind = MN.DeepOf(key)
  if not k then return nil end
  local th, round = MN.DeepTheme(k)
  local T = MN.DEEP_THEMES[th]
  local num = MN.Numeral(round)
  local m = { key = key, deep = k, kind = kind, icon = T.icons[kind] }
  if kind == "ore" then
    m.name, m.group, m.secs, m.dug = T.ore .. num .. " (dug)", "ore", 0.8, "deep"
  elseif kind == "bar" then
    m.name, m.group, m.plural = T.bar .. num, "bars", T.bar .. "s" .. num
  else
    m.name, m.group, m.secs = T.stone .. num, "stone", 0.25
  end
  rawset(MN.MAT, key, m)
  addMatRow(m)
  return m
end
setmetatable(MN.MAT, { __index = function(_, key) return deepMat(key) end })
if TCF.MAT_BY_KEY and not getmetatable(TCF.MAT_BY_KEY) then
  setmetatable(TCF.MAT_BY_KEY, { __index = function(t, key) if deepMat(key) then return rawget(t, key) end end })
end

---------------------------------------------------------------- blocks
-- kind: air, rock, seam, ore, gem, rare, chest, fill (a cell filled with Dirt), water, lava, bedrock.
-- H: a fixed hardness; without it the block is as hard as its layer's rock at its row (ore: ORE_H times
-- that). layer: the home layer of a rock (its hardness band). drop: { mat, n } every time; extra:
-- { mat, chance } rolled from the seed per cell, so reloading never rerolls a block.
MN.BLOCKS = {}
MN.B = {}
local function block(def)
  local id = #MN.BLOCKS + 1
  def.id = id
  MN.BLOCKS[id] = def
  MN.B[def.key] = id
  return def
end
MN.BLOCKS[0] = { id = 0, key = "air", name = "Open tunnel", kind = "air" }
MN.B.air = 0

block({ key = "grass",     name = "Elwynn grass", kind = "rock", H = 1, layer = 1, drop = { "mn_dirt", 1 }, worm = true, tint = { 0.36, 0.62, 0.22 } })
block({ key = "dirt",      name = "Dirt",         kind = "rock", H = 1, layer = 1, drop = { "mn_dirt", 1 }, worm = true, tint = { 0.48, 0.33, 0.2 } })
block({ key = "roots",     name = "Tangled roots", kind = "rock", H = 1, layer = 1, drop = { "mn_dirt", 1 }, drop2 = { "mn_fibre", 1 }, tint = { 0.42, 0.3, 0.18 } })
block({ key = "clay",      name = "Clay",         kind = "rock", H = 2, layer = 1, drop = { "mn_clay", 1 }, tint = { 0.66, 0.42, 0.28 } })
block({ key = "gravel",    name = "Gravel",       kind = "rock", H = 2, layer = 1, drop = { "mn_gravel", 1 }, extra = { "mn_flint", 0.15 }, tint = { 0.6, 0.57, 0.52 } })
block({ key = "sandstone", name = "Sandstone",    kind = "rock", layer = 2, drop = { "mn_sand", 1 }, extra = { "mn_rough", 0.35 }, tint = { 0.82, 0.66, 0.4 } })
block({ key = "stone",     name = "Stone",        kind = "rock", layer = 3, drop = { "mn_coarse", 1 }, tint = { 0.55, 0.55, 0.57 } })
block({ key = "granite",   name = "Granite",      kind = "rock", layer = 4, drop = { "mn_heavy", 1 }, tint = { 0.5, 0.55, 0.62 } })
block({ key = "slate",     name = "Badlands slate", kind = "rock", layer = 5, drop = { "mn_solid", 1 }, tint = { 0.6, 0.35, 0.27 } })
block({ key = "basalt",    name = "Basalt",       kind = "rock", layer = 6, drop = { "mn_dense", 1 }, tint = { 0.25, 0.24, 0.26 } })
block({ key = "blackrock", name = "Blackrock",    kind = "rock", layer = 7, drop = { "mn_blackrock", 1 }, tint = { 0.18, 0.16, 0.17 } })
-- seams: as hard as their rock, 1-2 of their goods
block({ key = "s_coal",      name = "Coal seam",      kind = "seam", drop = { "mn_coal", 1 },      extra = { "mn_coal", 0.5 },      tint = { 0.12, 0.12, 0.13 } })
block({ key = "s_salt",      name = "Rock Salt seam", kind = "seam", drop = { "mn_salt", 1 },      extra = { "mn_salt", 0.5 },      tint = { 0.92, 0.88, 0.86 } })
block({ key = "s_brimstone", name = "Brimstone seam", kind = "seam", drop = { "mn_brimstone", 1 }, extra = { "mn_brimstone", 0.5 }, tint = { 0.95, 0.82, 0.2 } })
-- ore veins: 1 ore (30% two, 50% in the middle of a vein) and 25% the layer's stone
MN.ORE_BLOCKS = {}
local function ore(key, name, matKey, tint)
  local d = block({ key = key, name = name, kind = "ore", drop = { matKey, 1 }, tint = tint })
  MN.ORE_BLOCKS[#MN.ORE_BLOCKS + 1] = d
end
ore("o_copper",     "Copper vein",     "mn_copper",     { 0.85, 0.5, 0.25 })
ore("o_tin",        "Tin vein",        "mn_tin",        { 0.72, 0.75, 0.7 })
ore("o_silver",     "Silver vein",     "mn_silver",     { 0.85, 0.88, 0.92 })
ore("o_iron",       "Iron vein",       "mn_iron",       { 0.62, 0.45, 0.38 })
ore("o_gold",       "Gold vein",       "mn_gold",       { 1, 0.82, 0.25 })
ore("o_mithril",    "Mithril vein",    "mn_mithril",    { 0.55, 0.8, 0.7 })
ore("o_truesilver", "Truesilver vein", "mn_truesilver", { 0.8, 0.85, 1 })
ore("o_thorium",    "Thorium vein",    "mn_thorium",    { 0.45, 0.75, 0.45 })
ore("o_darkiron",   "Dark Iron vein",  "mn_darkiron",   { 0.5, 0.25, 0.25 })
ore("o_arcane",     "Arcane Crystal",  "mn_arcane",     { 0.75, 0.5, 1 })
MN.ORE_DOUBLE, MN.ORE_DOUBLE_RICH, MN.ORE_STONE = 0.30, 0.50, 0.25
-- gem pockets: as hard as their rock, one gem
local GEMS = {
  { "malachite", "Malachite", { 0.2, 0.75, 0.45 } }, { "tigerseye", "Tigerseye", { 0.95, 0.65, 0.2 } },
  { "shadowgem", "Shadowgem", { 0.55, 0.3, 0.75 } }, { "mossagate", "Moss Agate", { 0.45, 0.7, 0.4 } },
  { "moonstone", "Lesser Moonstone", { 0.8, 0.85, 1 } }, { "jade", "Jade", { 0.3, 0.8, 0.5 } },
  { "citrine", "Citrine", { 1, 0.85, 0.3 } }, { "aquamarine", "Aquamarine", { 0.4, 0.85, 0.95 } },
  { "opal", "Large Opal", { 1, 0.7, 0.45 } }, { "emerald", "Huge Emerald", { 0.2, 0.9, 0.4 } },
  { "sapphire", "Blue Sapphire", { 0.25, 0.45, 1 } }, { "diamond", "Azerothian Diamond", { 0.9, 0.95, 1 } },
}
for _, g in ipairs(GEMS) do
  block({ key = "g_" .. g[1], name = g[2] .. " pocket", kind = "gem", drop = { "mn_" .. g[1], 1 }, tint = g[3] })
end
-- rare nodes: one rare find of the digging cat's profession family (Workshop.lua's TCF.RARE_FINDS), the
-- find of that spot tier. A fixed part of the world: dug once, never back. from: the first layer it lies
-- in; w: its weight among those the layer allows; w7: its weight in Blackrock Depths (where Blood of the
-- Mountain lies, weighted so that every mine holds several: with 10 of 100 some seeds had none at all).
MN.RARE_NODES = {}
local function rareNode(key, name, spot, from, w, w7, tint)
  local d = block({ key = key, name = name, kind = "rare", spot = spot, from = from, w = w, w7 = w7, tint = tint })
  MN.RARE_NODES[#MN.RARE_NODES + 1] = d
end
rareNode("r_blackdiamond",  "Black Diamond node",         2, 4, 60, 45, { 0.35, 0.35, 0.45 })
rareNode("r_starruby",      "Star Ruby node",             4, 5, 30, 30, { 1, 0.25, 0.35 })
rareNode("r_bloodmountain", "Blood of the Mountain node", 7, 7, 10, 25, { 0.75, 0.08, 0.12 })
-- a node's weight in layer L
function MN.RareWeight(nd, L) return (L >= 7 and nd.w7) or nd.w end
MN.RARE_CHUNK = 1 / 6        -- about one node every 6 chunks of layers 4 to 7
-- landmark chests, a filled cell and the scenery nobody can dig
block({ key = "chest",   name = "Old chest",        kind = "chest", H = 1, tint = { 0.75, 0.55, 0.25 } })
block({ key = "fill",    name = "Packed dirt",      kind = "fill",  H = 1, drop = { "mn_dirt", 1 }, placed = true, tint = { 0.48, 0.33, 0.2 } })
block({ key = "water",   name = "Still water",      kind = "water", tint = { 0.25, 0.45, 0.75 } })
block({ key = "lava",    name = "Still lava",       kind = "lava",  tint = { 1, 0.45, 0.1 } })
block({ key = "bedrock", name = "Bedrock",          kind = "bedrock", tint = { 0.2, 0.2, 0.22 } })
-- (v2, step 4) the Magma Halls' and the Molten Core's blocks, after all the others so no block id moves (a
-- format 1 test save keeps ids; the save itself keeps none)
block({ key = "magmarock", name = "Magma rock",   kind = "rock", layer = 8, drop = { "mn_scorched", 1 }, tint = { 0.43, 0.18, 0.11 } })
block({ key = "corerock",  name = "Core rock",    kind = "rock", layer = 9, drop = { "mn_corestone", 1 }, tint = { 0.49, 0.17, 0.12 } })
ore("o_sulfuron",   "Sulfuron vein",   "mn_sulfuron",   { 1, 0.6, 0.15 })
ore("o_elementium", "Elementium vein", "mn_elementium", { 0.45, 0.7, 1 })
block({ key = "g_fierycore", name = "Fiery Core pocket", kind = "gem", drop = { "mn_fierycore", 1 }, tint = { 1, 0.5, 0.12 } })
block({ key = "g_lavacore",  name = "Lava Core pocket",  kind = "gem", drop = { "mn_lavacore", 1 }, tint = { 0.85, 0.15, 0.08 } })
-- (v2, step 5) the Deeps' blocks, one rock, one ore and one gem pocket for each theme. A Deep rock and ore drop the
-- goods of the Deep they lie in (deepDrop: MN.DropKey), so their drop below is Deep 1's, for what only reads the name;
-- deep: the theme. A theme rock's hardness is its own Deep's (MN.BlockLayer), like the rock of a named layer.
local DEEP_GEM_TINT = { { 0.45, 0.3, 0.7 }, { 0.55, 0.85, 1 }, { 0.95, 0.9, 0.6 }, { 0.3, 0.85, 0.5 }, { 0.8, 0.9, 1 } }
local DEEP_ROCK_TINT = { { 0.16, 0.13, 0.2 }, { 0.45, 0.55, 0.72 }, { 0.52, 0.5, 0.42 }, { 0.42, 0.45, 0.3 }, { 0.4, 0.24, 0.48 } }
for t, T in ipairs(MN.DEEP_THEMES) do
  local k1 = t   -- the theme's first Deep
  block({ key = "d_" .. T.key, name = T.rock, kind = "rock", deep = t, deepDrop = "stone", drop = { MN.DeepMatKey(k1, "stone"), 1 }, tint = DEEP_ROCK_TINT[t] })
  block({ key = "o_" .. T.key, name = T.ore .. " vein", kind = "ore", deep = t, deepDrop = "ore", drop = { MN.DeepMatKey(k1, "ore"), 1 }, tint = DEEP_GEM_TINT[t] })
  block({ key = "g_" .. T.key, name = MN.MAT[T.gem].name .. " pocket", kind = "gem", deep = t, drop = { T.gem, 1 }, tint = DEEP_GEM_TINT[t] })
  T.rockId, T.oreId, T.gemId = MN.B["d_" .. T.key], MN.B["o_" .. T.key], MN.B["g_" .. T.key]
end

local DIG_KINDS = { rock = true, seam = true, ore = true, gem = true, rare = true, chest = true, fill = true }
-- breakable with a pick
function MN.Diggable(id) local d = MN.BLOCKS[id]; return d ~= nil and DIG_KINDS[d.kind] == true end
-- a cell the cat can stand in or move through (open tunnel or still water)
function MN.Passable(id) return id == 0 or id == MN.B.water end
-- holds the cat up from below (everything but open tunnel and water)
function MN.Solid(id) return id ~= 0 and id ~= MN.B.water end

---------------------------------------------------------------- layers (design section 1)
-- H: the hardness of the layer's rock at its top and bottom row (25% harder at the bottom; the Topsoil
-- stays flat: its own rocks are 1 and 2, H is what its ore and gems are made from). rock: weighted.
-- ores / seams: { block key, share of the layer's cells }. gems: weighted, gemRate: share of cells.
-- caves: small caves a chunk (min, max). water / lava: the share of caves with still water or lava
-- in their floor. stone: the layer's stone (ore's 25% extra, the Whetstone's cost).
-- (1.9.1) wet: the only layer whose water stays (the Flooded Deadmines). The water shares stay in the frozen recipe
-- (MineGen.lua: the lava's share is counted after the water's), and MN.Dry turns the water of every other layer and
-- every Deep into open air (a pool across a border dries whole).
-- (v2, step 6) Uldaman, the Cauldron and Blackrock Depths are 1.665, 1.89 and 1.76 times the design's rock (the long-game
-- retune had 1.5, 1.75 and 1.6): Layer Mastery makes the pick stronger in every layer, and this keeps the Shadowforge Pick at
-- about 31 active hours for a typical player (tools/mine_sim.py, notes/1.9.0/mine.md).
MN.LAYERS = {
  { key = "topsoil", name = "Elwynn Topsoil", short = "Topsoil", the = true, top = 0, bottom = 15, H = { 1.6, 1.6 }, stone = "mn_dirt",
    rock = { { "dirt", 60 }, { "clay", 18 }, { "gravel", 12 }, { "roots", 10 } },
    ores = { { "o_copper", 0.05 } }, seams = {}, gems = { { "g_malachite", 1 } }, gemRate = 0.006,
    caves = { 0, 1 }, water = 0, lava = 0, tiles = 1, color = { 0.42, 0.68, 0.26 } },
  { key = "copper", name = "Fargodeep Copper Seams", short = "Copper Seams", the = true, top = 16, bottom = 55, H = { 3, 3.75 }, stone = "mn_rough",
    rock = { { "sandstone", 80 }, { "clay", 11 }, { "gravel", 9 } },
    ores = { { "o_copper", 0.08 }, { "o_tin", 0.02 } }, seams = { { "s_coal", 0.025 } },
    gems = { { "g_malachite", 3 }, { "g_tigerseye", 2 } }, gemRate = 0.008,
    caves = { 0, 2 }, water = 0.15, lava = 0, tiles = 2, color = { 0.85, 0.66, 0.36 } },
  { key = "deadmines", name = "The Flooded Deadmines", short = "Deadmines", top = 56, bottom = 105, H = { 6, 7.5 }, stone = "mn_coarse",
    rock = { { "stone", 100 } },
    ores = { { "o_tin", 0.06 }, { "o_silver", 0.015 }, { "o_copper", 0.02 } }, seams = { { "s_coal", 0.02 }, { "s_salt", 0.015 } },
    gems = { { "g_shadowgem", 3 }, { "g_mossagate", 2 }, { "g_moonstone", 1 } }, gemRate = 0.008,
    caves = { 0, 2 }, water = 0.5, lava = 0, tiles = 3, color = { 0.52, 0.56, 0.62 }, wet = true },
  { key = "silverstream", name = "Silver Stream Mine", short = "Silver Stream", the = true, top = 106, bottom = 155, H = { 11, 14 }, stone = "mn_heavy",
    rock = { { "granite", 100 } },
    ores = { { "o_iron", 0.07 }, { "o_gold", 0.012 }, { "o_tin", 0.015 } }, seams = { { "s_coal", 0.025 } },
    gems = { { "g_jade", 2 }, { "g_citrine", 1 }, { "g_moonstone", 2 } }, gemRate = 0.008,
    caves = { 0, 2 }, water = 0.2, lava = 0, tiles = 4, color = { 0.45, 0.55, 0.68 } },
  { key = "uldaman", name = "Uldaman Excavation", short = "Uldaman", the = true, top = 156, bottom = 205, H = { 33.3, 41.625 }, stone = "mn_solid",
    rock = { { "slate", 100 } },
    ores = { { "o_mithril", 0.065 }, { "o_truesilver", 0.012 }, { "o_gold", 0.012 } }, seams = { { "s_coal", 0.02 } },
    gems = { { "g_aquamarine", 3 }, { "g_citrine", 2 } }, gemRate = 0.008,
    caves = { 0, 2 }, water = 0.1, lava = 0, tiles = 5, color = { 0.66, 0.36, 0.26 } },
  { key = "cauldron", name = "The Cauldron", short = "Cauldron", top = 206, bottom = 255, H = { 68, 85 }, stone = "mn_dense",
    rock = { { "basalt", 100 } },
    ores = { { "o_thorium", 0.065 }, { "o_truesilver", 0.01 }, { "o_arcane", 0.002 } }, seams = { { "s_brimstone", 0.02 } },
    gems = { { "g_opal", 3 }, { "g_emerald", 2 }, { "g_sapphire", 2 }, { "g_diamond", 1 } }, gemRate = 0.008,
    caves = { 0, 2 }, water = 0, lava = 0.35, tiles = 6, color = { 0.3, 0.26, 0.24 } },
  { key = "brd", name = "Blackrock Depths", short = "Blackrock Depths", top = 256, bottom = 305, H = { 114.4, 143 }, stone = "mn_blackrock",
    rock = { { "blackrock", 100 } },
    ores = { { "o_darkiron", 0.06 }, { "o_thorium", 0.025 } }, seams = { { "s_brimstone", 0.02 } },
    gems = { { "g_diamond", 1 }, { "g_emerald", 1 }, { "g_sapphire", 1 } }, gemRate = 0.006,
    caves = { 0, 2 }, water = 0, lava = 0.4, tiles = 7, color = { 0.3, 0.12, 0.1 } },
  -- (v2, step 4) under Blackrock Depths (proposal 2.1). waveDown: the Halls' wavy top only ever dips below row 306
  -- (0 to 4 rows), never up into rows 304 and 305, so the rows above it stay as generator version 1 made them
  { key = "magma", name = "Magma Halls", short = "Magma Halls", the = true, top = 306, bottom = 355, H = { 182, 228 }, stone = "mn_scorched",
    rock = { { "magmarock", 100 } },
    ores = { { "o_sulfuron", 0.065 }, { "o_darkiron", 0.015 } }, seams = { { "s_brimstone", 0.02 } },
    gems = { { "g_fierycore", 1 } }, gemRate = 0.006, waveDown = true,
    caves = { 0, 2 }, water = 0, lava = 0.45, tiles = 8, color = { 0.55, 0.2, 0.1 } },
  { key = "moltencore", name = "Molten Core", short = "Molten Core", the = true, top = 356, bottom = 405, H = { 319, 399 }, stone = "mn_corestone",
    rock = { { "corerock", 100 } },
    ores = { { "o_elementium", 0.065 }, { "o_sulfuron", 0.015 } }, seams = { { "s_coal", 0.02 } },
    gems = { { "g_lavacore", 1 } }, gemRate = 0.006,
    caves = { 0, 2 }, water = 0, lava = 0.5, tiles = 9, color = { 0.66, 0.22, 0.08 } },
}
MN.LAYER_BY_KEY = {}
for i, L in ipairs(MN.LAYERS) do L.index = i; MN.LAYER_BY_KEY[L.key] = L end
-- (v2, step 4) the layer of each row down to the Molten Core's bottom, without the wavy borders (a lookup, no loop)
local ROW_LAYER = {}
for i, L in ipairs(MN.LAYERS) do for r = L.top, L.bottom do ROW_LAYER[r] = i end end
MN.ROW_LAYER = ROW_LAYER
local NAMED, DEEP_TOP, DEEP_ROWS = MN.NAMED, MN.DEEP_TOP, MN.DEEP_ROWS

---------------------------------------------------------------- (v2, step 5) the Deeps (proposal 2.1)
-- Deep k is layer 9 + k: rows 406 + 40 (k - 1) to 40 rows on, its rock 415 x 1.3 ^ (k - 1) at its top and 25% harder
-- at its bottom (so the step from one Deep to the next is a smooth 4%), clamped at Deep 2,000 (MN.DEEP_MAX). The
-- same mix in every Deep: its own ore 6.5% of cells, Thorium or Dark Iron carried over 1.5%, a Coal seam 2% (so
-- Coal never runs out deep), its theme's gem 0.8%, 0 to 2 caves a chunk, and one landmark room with a chest
-- (MN.DeepLandmark). MN.Layer(i) builds a Deep's table the first time it is asked for and remembers it (up to
-- MN.DEEP_CACHE_MAX, then it starts again). Deep 1's wavy top only dips below row 406 (waveDown, like the Magma
-- Halls'), so the named rows stay as generator 2 made them.
MN.DEEP_H, MN.DEEP_STEP = 415, 1.3
MN.DEEP_RATES = { ore = 0.065, carry = 0.015, coal = 0.02, gems = 0.008 }
-- (hook, build step 7 / V5) a Deep's big buried Wonder: MN.DEEP_WONDER(k) -> its description, or nil (none yet)
MN.DEEP_WONDER = nil
MN.DEEP_CACHE_MAX = 512
local deepCache, deepN = {}, 0
local function buildDeep(k)
  local th, round = MN.DeepTheme(k)
  local T = MN.DEEP_THEMES[th]
  local num = MN.Numeral(round)
  local top = DEEP_TOP + DEEP_ROWS * (k - 1)
  local h = MN.DEEP_H * MN.DEEP_STEP ^ (min(k, MN.DEEP_MAX) - 1)
  local stone, ore, bar = MN.DeepMatKey(k, "stone"), MN.DeepMatKey(k, "ore"), MN.DeepMatKey(k, "bar")
  -- the tint deepens each time a theme comes round (the art's own colours the first time)
  local dk = round <= 1 and 1 or max(0.45, 0.86 ^ (round - 1))
  local tint = round <= 1 and { 1, 1, 1 } or { T.tint[1] * dk, T.tint[2] * dk, T.tint[3] * dk }
  local L = {
    key = "deep" .. k, deep = k, theme = th, round = round, index = NAMED + k,
    name = T.name .. num, short = "Deep " .. k, the = true,
    top = top, bottom = top + DEEP_ROWS - 1, H = { h, h * (1 + MN.N.DEEP) }, stone = stone, oreMat = ore, barMat = bar, gemMat = T.gem,
    rock = { { "d_" .. T.key, 100 } },
    ores = { { "o_" .. T.key, MN.DEEP_RATES.ore }, { T.carry, MN.DEEP_RATES.carry } }, seams = { { "s_coal", MN.DEEP_RATES.coal } },
    gems = { { "g_" .. T.key, 1 } }, gemRate = MN.DEEP_RATES.gems, waveDown = k == 1,
    caves = { 0, 2 }, water = T.water, lava = T.lava, tiles = 9 + th, color = { T.color[1] * dk, T.color[2] * dk, T.color[3] * dk },
    tint = tint, wonder = MN.DEEP_WONDER and MN.DEEP_WONDER(k) or nil,
  }
  if MN.LayerIds then MN.LayerIds(L) end
  return L
end
-- layer i, any i: the nine named layers (fixed), then Deep i - 9 (built once and remembered)
function MN.Layer(i)
  local L = MN.LAYERS[i]
  if L then return L end
  if type(i) ~= "number" or i ~= i or i <= NAMED then return nil end
  i = floor(i)
  local k = i - NAMED
  if k > MN.DEEP_LAST then return nil end
  L = deepCache[k]
  if L then return L end
  if deepN >= MN.DEEP_CACHE_MAX then deepCache, deepN = {}, 0 end
  L = buildDeep(k)
  deepCache[k] = L
  deepN = deepN + 1
  return L
end
-- Deep k's layer table (MN.Layer(9 + k))
function MN.Deep(k) return MN.Layer(NAMED + k) end
-- the Deep layer i is (0 for a named layer)
function MN.DeepNum(i) return max(0, (tonumber(i) or 0) - NAMED) end
-- the layer a row is in, without the wavy borders (MineGen's LayerAt has them): a named layer, then the Deeps
function MN.LayerOfRow(r)
  if r < 0 then return 1 end
  r = floor(r)
  local L = ROW_LAYER[r]
  if L then return L end
  return NAMED + min(MN.DEEP_LAST, floor((r - DEEP_TOP) / DEEP_ROWS) + 1)
end
-- a layer's name inside a sentence ("the Flooded Deadmines", "the Silver Stream Mine", "Blackrock Depths",
-- (v2, step 5) "Deep 6 (the Obsidian Deeps II)": (final review) brackets, so it reads in the middle of a sentence too)
function MN.LayerInText(i)
  local L = MN.Layer(i)
  if not L then return "" end
  if L.deep then return "Deep " .. L.deep .. " (the " .. L.name .. ")" end
  if L.the then return "the " .. L.name end
  return (L.name:gsub("^The ", "the "))
end
-- a layer's heading ("Deep 6: Obsidian Deeps II", or the named layer's name)
function MN.LayerTitle(i)
  local L = MN.Layer(i)
  if not L then return "" end
  if L.deep then return "Deep " .. L.deep .. ": " .. L.name end
  return L.name
end
-- TapCoins the first time the account reaches a layer (design 8: 50k once ever, layers 2 to 7; v2 step 4: the
-- Magma Halls 20,000 and the Molten Core 24,000, proposal 5.1, each waiting for its pick like the rest; v2 step 5:
-- 1,000 for each Deep, MN.LayerCoins)
MN.LAYER_COINS = { [2] = 2000, [3] = 4000, [4] = 6000, [5] = 8000, [6] = 12000, [7] = 18000, [8] = 20000, [9] = 24000 }
MN.DEEP_COINS = 1000
function MN.LayerCoins(L)
  L = tonumber(L)
  if not L then return 0 end
  if L > NAMED then return MN.Layer(L) and MN.DEEP_COINS or 0 end
  return MN.LAYER_COINS[L] or 0
end

-- how hard layer i's rock is at row r (clamped to the layer's rows)
function MN.LayerH(i, r)
  local L = MN.Layer(i) or MN.LAYERS[1]
  local span = L.bottom - L.top
  local t = span > 0 and (r - L.top) / span or 0
  if t < 0 then t = 0 elseif t > 1 then t = 1 end
  return L.H[1] + (L.H[2] - L.H[1]) * t
end
-- (v2, step 5) the layer whose hardness and goods a block has: a named rock its own layer, a theme's rock or ore the
-- Deep of that theme nearest the cell's layer i (a border's mixed rows hold the next Deep's rock), else i
function MN.BlockLayer(d, i)
  if d.layer then return d.layer end
  local t = d.deep
  if not t then return i end
  local k = (i or 0) - NAMED
  if k < 1 then return NAMED + 1 end
  if (k - 1) % 5 + 1 == t then return NAMED + k end
  if k > 1 and (k - 2) % 5 + 1 == t then return NAMED + k - 1 end
  if k % 5 + 1 == t then return NAMED + k + 1 end
  return NAMED + k
end
-- the good a block drops in layer i (a Deep's rock and ore drop that Deep's own)
function MN.DropKey(d, i)
  if d.deepDrop then
    local L = MN.Layer(MN.BlockLayer(d, i))
    if L and L.deep then return MN.DeepMatKey(L.deep, d.deepDrop) end
  end
  return d.drop and d.drop[1]
end
-- how hard block id is at row r in layer i (the layer the cell lies in)
function MN.BlockH(id, r, i)
  local d = MN.BLOCKS[id]
  if not d or not DIG_KINDS[d.kind] then return huge end
  if d.H then return d.H end
  if d.kind == "rock" then return MN.LayerH(d.layer or (d.deep and MN.BlockLayer(d, i)) or i, r) end
  if d.kind == "ore" then return MN.N.ORE_H * MN.LayerH(i, r) end
  return MN.LayerH(i, r)
end
-- hits a block takes: ceil(H / power)
function MN.Hits(H, power)
  if H == huge then return huge end
  return max(1, ceil(H / max(1e-6, power) - 1e-9))
end

---------------------------------------------------------------- picks and the upgrade lines (design 5)
-- Not called "Pickaxe": Professions.lua already has the Copper to Titanium Pickaxe hand tools. home: the
-- layer the pick is made for; stone: its home stone. whet: the stone its Whetstone takes, the stone of the
-- layer under its home, where the pick digs for the next pick's ore (the Old Kobold Pick's is its own Rough
-- Stone, which a new cat has; v2 step 4: the Shadowforge Pick's is now the Magma Halls' Scorched Stone, and the
-- Core Splitter takes its own Core Stone until the Deeps come). So the ranks come one by one through each
-- pick's stretch. cost: made at the camp's Smelter, only from mine goods.
MN.PICKS = {
  { key = "kobold",  name = "Old Kobold Pick",   power = 1,   home = 2, stone = "mn_rough", whet = "mn_rough" },
  { key = "miner",   name = "Miner's Pick",      power = 1.8, home = 3, stone = "mn_coarse", whet = "mn_heavy", smelter = 1,
    cost = { mn_bar_bronze = 160, mn_rough = 120 } },
  { key = "tunnel",  name = "Tunneler's Pick",   power = 3.2, home = 4, stone = "mn_heavy", whet = "mn_solid", smelter = 2,
    cost = { mn_bar_iron = 1200, mn_bar_steel = 215, mn_coarse = 540 } },
  { key = "dwarven", name = "Dwarven Pick",      power = 6,   home = 5, stone = "mn_solid", whet = "mn_dense", smelter = 2,
    cost = { mn_bar_mithril = 1550, mn_bar_steel = 300, mn_bar_gold = 140, mn_heavy = 2000 } },
  { key = "titan",   name = "Titan-Forged Pick", power = 11,  home = 6, stone = "mn_dense", whet = "mn_blackrock", smelter = 3,
    cost = { mn_bar_thorium = 1350, mn_bar_truesilver = 120, mn_solid = 2650 } },
  { key = "shadow",  name = "Shadowforge Pick",  power = 20,  home = 7, stone = "mn_blackrock", whet = "mn_scorched", smelter = 3,
    cost = { mn_arcane = 26, mn_darkiron = 780, mn_bar_thorium = 700, mn_dense = 6000 } },
  -- (v2, step 4) proposal 2.1 and 3.3: 5 to 7 swings at home, about 12 hours each
  { key = "magma",   name = "Magmaforged Pick",  power = 36,  home = 8, stone = "mn_scorched", whet = "mn_corestone", smelter = 3,
    cost = { mn_bar_sulfuron = 1670, mn_blackrock = 3340, mn_fierycore = 12 } },
  { key = "core",    name = "Core Splitter",     power = 65,  home = 9, stone = "mn_corestone", whet = "mn_d1_stone", smelter = 3,
    cost = { mn_bar_elementium = 2620, mn_scorched = 4040, mn_lavacore = 12 } },
}
-- (smelter: the Smelter level a pick is made at, the one that makes its bars)
-- the other lines, on the camp's Upgrades card. station: the camp building that makes them (the Whetstone at
-- the Mason's Bench, the Helmet Lamp at the Kiln, the Strong Haft at the Smelter)
MN.UPGRADES = {
  { key = "whet", name = "Whetstone", ranks = 5, perPick = true, station = "mason",
    cost = function(rank, pick) return MN.WHET_COSTS[pick.key][rank] end },
  { key = "lamp", name = "Helmet Lamp", ranks = 3, station = "kiln",
    costs = { { mn_glass = 30, mn_coal = 60, mn_moonstone = 1 }, { mn_glass = 75, mn_coal = 120, mn_citrine = 1 },
              { mn_glass = 150, mn_coal = 240, mn_diamond = 1 } } },
  { key = "haft", name = "Strong Haft", ranks = 3, station = "smelter",
    costs = { { mn_bar_bronze = 120 }, { mn_bar_steel = 160 }, { mn_bar_thorium = 240 } } },
}
MN.NAMED_PICKS = #MN.PICKS   -- 8; pick 8 + k is Deep k's
-- (v2, step 5) the Deep picks, made from data (proposal 3.3): Deep k's pick has 65 x 1.3 ^ k power (5 to 7 swings at
-- home, like every pick before it), costs 1,400 x 1.03 ^ (k + 1) of Deep k's bars (the 3% stops growing at Deep 20,
-- (V7 review: 1,500 x 1.025 ^ (k + 1))
-- MN.DEEP_PICK_GROW), twice that of the stone of the layer above (the home of the pick you have then) and 8 of the
-- theme's gem, and is made at the Dwarven Forge. Its Whetstone takes the next Deep's stone (100 x the rank; V7: 140), where it
-- digs for the next pick. Names follow the theme: the Obsidian Pick, the Crystal Pick, ... then the Obsidian Pick II.
-- MN.Pick(i) builds one when it is first asked for and remembers it; MN.PICK_MAX is the last (Deep 2,000's).
MN.DEEP_PICK_POWER, MN.DEEP_PICK_BARS, MN.DEEP_PICK_GROW, MN.DEEP_PICK_GEMS = 65, 1500, 20, 8
-- (V7 balance, tools/mine_sim.py) the Obsidian Pick takes 1.25 times the bars: the Core Splitter's stretch digs the Molten
-- Core so long that the Core Stone half of the Obsidian Pick is mostly in the Bag already, and its stretch came in at
-- about 4.5 hours against the proposal's 6 (1.4 gave 7)
MN.DEEP_PICK_FIRST = 1.25
-- (V7 review, tools/mine_sim.py to Deep 12 to 14) the bars grow 2.5% a Deep (MN.DEEP_PICK_RATE; the proposal's 3%): the
-- stretches grow about 0.7 to 1% a Deep more than the cost (a little more walking each Deep), so with 3% they came to
-- 7.9 hours at Deep 10 and about 10.9 at Deep 20 (the proposal: 7.6 and 9.5), with 2% to 7.1 and about 8.2. And the
-- Whetstone rank n of the Shadowforge Pick and every pick after it takes 140 x n of its stone (MN.DEEP_WHET; the
-- proposal's 100 x n): the five ranks came in the first half of a stretch, leaving its last hours to Mastery ranks
-- alone (waits up to 75 minutes)
MN.DEEP_PICK_RATE, MN.DEEP_WHET = 1.025, 140
MN.PICK_MAX = MN.NAMED_PICKS + MN.DEEP_MAX
local pickCache, pickN = {}, 0
local function tidyCost(n) if n < 100 then return floor(n + 0.5) end return floor(n / 10 + 0.5) * 10 end
local function buildDeepPick(i)
  local k = i - MN.NAMED_PICKS
  local th, round = MN.DeepTheme(k)
  local T = MN.DEEP_THEMES[th]
  local bars = tidyCost(MN.DEEP_PICK_BARS * MN.DEEP_PICK_RATE ^ (min(k, MN.DEEP_PICK_GROW) + 1) * (k == 1 and MN.DEEP_PICK_FIRST or 1))
  local above = k == 1 and "mn_corestone" or MN.DeepMatKey(k - 1, "stone")
  local p = {
    key = "deep" .. k, deep = k, name = T.pick .. MN.Numeral(round), power = MN.DEEP_PICK_POWER * MN.DEEP_STEP ^ k,
    home = NAMED + k, stone = MN.DeepMatKey(k, "stone"), whet = MN.DeepMatKey(k + 1, "stone"), smelter = 3,
    cost = { [MN.DeepMatKey(k, "bar")] = bars, [above] = 2 * bars, [T.gem] = MN.DEEP_PICK_GEMS },
    pkey = "p:" .. i,
  }
  return p
end
-- pick i, any i from 1 to MN.PICK_MAX (the eight named picks, then the Deep picks)
function MN.Pick(i)
  i = tonumber(i)
  if not i or i ~= i then return nil end
  i = floor(i)
  local p = MN.PICKS[i]
  if p then return p end
  if i <= MN.NAMED_PICKS or i > MN.PICK_MAX then return nil end
  p = pickCache[i]
  if p then return p end
  if pickN >= 256 then pickCache, pickN = {}, 0 end
  p = buildDeepPick(i)
  pickCache[i] = p
  pickN = pickN + 1
  return p
end
-- the pick a save has (the Old Kobold Pick when it holds none)
function MN.PickOf(sv)
  local i = type(sv) == "table" and type(sv.up) == "table" and tonumber(sv.up.pick) or 1
  return MN.Pick(i) or MN.PICKS[1], MN.Pick(i) and floor(i) or 1
end
-- the pick made for layer i (index, pick)
function MN.PickFor(i)
  i = floor(tonumber(i) or 1)
  if i <= NAMED then
    for j, p in ipairs(MN.PICKS) do if p.home >= i then return j, p end end
  end
  local j = MN.NAMED_PICKS + min(MN.DEEP_MAX, i - NAMED)
  return j, MN.Pick(j)
end
-- the Whetstone's cost tables, made once (100/200/300/400/500 of the pick's whet stone; a Deep pick's when asked).
-- (V7 review) The Shadowforge Pick and every pick after it take MN.DEEP_WHET x the rank, so their ranks come all through
-- their long stretches (a pick's Whetstone ranks are made only once it is made, so the pace to it does not move)
MN.WHET_COSTS = {}
for i, p in ipairs(MN.PICKS) do
  local t = {}
  local per = i >= 6 and MN.DEEP_WHET or 100
  for r = 1, MN.N.WHET_MAX do t[r] = { [p.whet] = per * r } end
  MN.WHET_COSTS[p.key] = t
end
local whetDeep, whetN = {}, 0
function MN.WhetCost(pick, rank)
  local t = MN.WHET_COSTS[pick.key]
  if not t then
    t = whetDeep[pick.key]
    if not t then
      if whetN >= 64 then whetDeep, whetN = {}, 0 end
      t = {}
      for r = 1, MN.N.WHET_MAX do t[r] = { [pick.whet] = MN.DEEP_WHET * r } end
      whetDeep[pick.key] = t
      whetN = whetN + 1
    end
  end
  return t[rank]
end
MN.UPGRADES[1].cost = function(rank, pick) return MN.WhetCost(pick, rank) end
MN.UPGRADE_BY_KEY = {}
for _, u in ipairs(MN.UPGRADES) do MN.UPGRADE_BY_KEY[u.key] = u end
function MN.UpgradeCost(key, rank, pickIndex)
  local u = MN.UPGRADE_BY_KEY[key]
  if not u or rank < 1 or rank > u.ranks then return nil end
  if u.cost then return u.cost(rank, MN.Pick(pickIndex or 1) or MN.PICKS[1]) end
  return u.costs[rank]
end
-- pick power with the Whetstone
function MN.Power(pickIndex, whet)
  local p = MN.Pick(pickIndex or 1) or MN.PICKS[1]
  return p.power * (1 + MN.N.WHET * min(MN.N.WHET_MAX, max(0, whet or 0)))
end
-- the pick made for layer L (the Old Kobold Pick for the Topsoil and the Copper Seams)
function MN.HomePick(L)
  local _, p = MN.PickFor(L or 1)
  return p
end
-- (v2) there is no "too hard": a block takes its ceil(H / power) swings, however many.
-- the pick a layer's first-reach TapCoins wait for: a pick at most one layer behind it (its home layer L - 1
-- or deeper). The Old Kobold Pick pays the Copper Seams and the Deadmines; Silver Stream waits for the
-- Miner's Pick, Blackrock Depths for the Titan-Forged Pick, the Magma Halls for the Shadowforge Pick and the
-- Molten Core for the Magmaforged Pick; (v2, step 5) Deep 1 for the Core Splitter, Deep k for Deep k - 1's pick.
function MN.LayerCoinsPick(L)
  L = floor(tonumber(L) or 1)
  if L - 1 <= NAMED then
    for i, p in ipairs(MN.PICKS) do if p.home >= L - 1 then return i, p end end
  end
  return MN.PickFor(L - 1)
end

---------------------------------------------------------------- things a cat places (right-click)
-- ladder: the cat's own, made by its crafting profession (1.9.1, M7, MineClimb.lua). Lamps cost one of their goods and give it back when picked up. fill: one
-- Dirt makes the cell packed dirt again (undoes a careless dig); picked up or dug, it gives the Dirt back.
MN.PLACE = {
  { key = "ladder",  name = "Ladder" },
  { key = "candle",  name = "Kobold Candle", mat = "mn_candle",  lamp = 4, code = "c" },   -- (1.9.1) 3 in 1.9.0
  { key = "lantern", name = "Iron Lantern",  mat = "mn_lantern", lamp = 5, code = "n" },
  { key = "fill",    name = "Fill with Dirt", mat = "mn_dirt",   code = "d" },
  -- (v2, step 8) a Cart Stop (MineStops.lua): opens with the Deep Anvil, up to MN.STOP_MAX, costs its goods and gives
  -- them all back when picked up; Go to camp rides to it
  { key = "stop",    name = "Cart Stop", code = "s", stop = true, cost = { mn_cutstone = 60, mn_bar_thorium = 30 } },
}
MN.STOP_MAX = 12
MN.PLACE_BY_KEY, MN.PLACE_BY_CODE = {}, {}
for _, p in ipairs(MN.PLACE) do
  MN.PLACE_BY_KEY[p.key] = p
  if p.code then MN.PLACE_BY_CODE[p.code] = p end
end

---------------------------------------------------------------- landmarks (the same on every account)
-- r, c: the top-left cell of the open room; w, h: its size. chest: the chest's cell inside the room
-- (row and column offsets). water / lava / wall: scenery cells inside or beside it ({ dr, dc } offsets,
-- wall cells are bedrock). loot: { mat, n } into the opening cat's Bag. blueprint: the camp decor it
-- teaches. lit: the room glows (the Firelord's lavafalls). candles: { dr, dc } cells inside where the kobolds left candles
-- burning (lit like a Kobold Candle; 1.9.0 lit the whole burrow with no light to be seen). at: where it is, inside a
-- sentence.
MN.LANDMARKS = {
  { layer = 1, key = "burrow", name = "Kobold burrow", at = "in the kobold burrow", r = 5, c = 2, w = 9, h = 2, chest = { 1, 7 }, candles = { { 1, 1 }, { 1, 5 } },
    loot = { { "mn_candle", 10 } }, blueprint = "kobold_statue" },
  { layer = 2, key = "cartstop", name = "Jasperlode cart stop", at = "at the Jasperlode cart stop", r = 33, c = -46, w = 12, h = 3, chest = { 2, 10 },
    loot = { { "mn_copper", 20 }, { "mn_tin", 10 }, { "mn_rough", 30 }, { "mn_tigerseye", 1 } }, blueprint = "cart_planter" },
  { layer = 3, key = "hull", name = "Sunken Defias hull", at = "in the sunken Defias hull", r = 79, c = 58, w = 14, h = 4, chest = { 2, 2 },
    water = { { 3, 5 }, { 3, 6 }, { 3, 7 }, { 3, 8 }, { 3, 9 }, { 3, 10 } },
    loot = { { "mn_tin", 20 }, { "mn_silver", 8 }, { "mn_coarse", 40 }, { "mn_salt", 15 }, { "mn_shadowgem", 2 } }, blueprint = "fish_pond" },
  { layer = 4, key = "gallery", name = "Dwarven gallery", at = "in the dwarven gallery", r = 129, c = -96, w = 16, h = 3, chest = { 2, 14 },
    loot = { { "mn_iron", 25 }, { "mn_gold", 5 }, { "mn_heavy", 40 }, { "mn_jade", 2 } }, blueprint = "anvil" },
  { layer = 5, key = "titanwall", name = "Titan wall", at = "by the Titan wall", r = 178, c = 118, w = 10, h = 5, chest = { 4, 8 },
    wall = { { 0, -1 }, { 1, -1 }, { 2, -1 }, { 3, -1 }, { 4, -1 }, { 0, 10 }, { 1, 10 }, { 2, 10 } },
    loot = { { "mn_mithril", 25 }, { "mn_truesilver", 5 }, { "mn_solid", 40 }, { "mn_aquamarine", 2 } }, blueprint = "titan_pillar" },
  { layer = 6, key = "slagpits", name = "Slag pits", at = "in the slag pits", r = 229, c = -152, w = 14, h = 4, chest = { 3, 1 },
    lava = { { 3, 4 }, { 3, 5 }, { 3, 9 }, { 3, 10 } },
    loot = { { "mn_thorium", 20 }, { "mn_brimstone", 15 }, { "mn_dense", 40 }, { "mn_opal", 1 } }, blueprint = "flagstone_path" },
  { layer = 7, key = "guzzler", name = "Grim Guzzler cellar", at = "in the Grim Guzzler cellar", r = 279, c = 176, w = 12, h = 4, chest = { 3, 10 },
    loot = { { "mn_darkiron", 15 }, { "mn_thorium", 10 }, { "mn_blackrock", 40 }, { "mn_diamond", 1 } }, blueprint = "brick_path" },
  -- (v2, step 4) the Magma Halls and the Molten Core. The Firelord's Seal (seal = true) is a place to visit: the
  -- old ragnaros.tga (tag pre-removal-180) asleep over a still lava pool (UI_Mine.lua draws him), never a fight
  { layer = 8, key = "smeltery", name = "Abandoned smeltery", at = "in the abandoned smeltery", r = 328, c = -64, w = 14, h = 4, chest = { 3, 12 },
    lava = { { 3, 3 }, { 3, 4 }, { 3, 5 } },
    loot = { { "mn_sulfuron", 20 }, { "mn_darkiron", 10 }, { "mn_scorched", 40 }, { "mn_fierycore", 1 } }, blueprint = "ember_brazier" },
  { layer = 9, key = "firelord", name = "Firelord's Seal", at = "by the Firelord's Seal", r = 377, c = 88, w = 16, h = 6, chest = { 5, 1 }, seal = true, lit = true,
    lava = { { 5, 5 }, { 5, 6 }, { 5, 7 }, { 5, 8 }, { 5, 9 }, { 5, 10 } },
    loot = { { "mn_elementium", 20 }, { "mn_sulfuron", 10 }, { "mn_corestone", 40 }, { "mn_lavacore", 1 } }, blueprint = "firelord_sigil" },
}
MN.LANDMARK_BY_KEY = {}
for _, lm in ipairs(MN.LANDMARKS) do MN.LANDMARK_BY_KEY[lm.key] = lm end
-- (v2, step 4) sideways landmarks (proposal 4.1): out past the 1.9.0 box, every layer has one more room with a
-- chest in each band of MN.SIDE_BAND columns (band k: columns 512k .. 512k + 511; bands -1 and 0 are the box,
-- with the fixed landmarks above). The same on every account, made by MN.SideLandmark (MineGen.lua) from
-- the layer and the band. MN.SIDE_CONTENT[layer key] is the hook for their own content (proposal 4.1: the
-- Deadmines' other wreck, a goblin workshop, a smugglers' cove; build step 7): a list of { key, name, at, loot,
-- blueprint, w, h } picked by band. Until then each is an old miners' camp with the layer's own goods.
MN.SIDE_BAND = 512
MN.SIDE_CONTENT = {}
-- the guaranteed copper streak 3 to 5 rows under the mouth: { r, c, rich }
MN.STREAK = {
  { 3, -1 }, { 3, 0 }, { 3, 1 },
  { 4, -4 }, { 4, -3 }, { 4, -2 }, { 4, -1, true }, { 4, 0, true }, { 4, 1, true }, { 4, 2 }, { 4, 3 },
  { 5, -1 }, { 5, 0 }, { 5, 1 },
}

---------------------------------------------------------------- what each mine good is for (the screen's first-time cards)
-- one short "Used for" line per good, from the design's camp stations, recipes, picks and builds (design
-- 5, 7.1, 7.2, 7.5). The Bag's Mine section (UI_MineBag.lua) lists the same lines.
MN.USES = {
  mn_dirt = "Fill with Dirt, Potting Soil", mn_worm = "Earthworm Bait for fishing, the fish pond", mn_fibre = "Potting Soil, the ore-cart planter",
  mn_clay = "Bricks, candles, Mortar, the Clay Furnace and the Kiln, the fish pond, Clay Ochre dye", mn_gravel = "Mortar, Clay Ochre dye",
  mn_flint = "the flagstone path, Hide and Hunt Lodge work orders",
  mn_sand = "Glass, Mortar", mn_rough = "Cut Stone, the camp's first buildings, the Miner's Pick, the first Whetstone",
  mn_coarse = "Cut Stone, the Tunneler's Pick, the Brick Furnace, the Kiln", mn_heavy = "Cut Stone, Heavy Sharpening Stones, the Dwarven Pick, the Whetstone",
  mn_solid = "Cut Stone, Solid Sharpening Stones, the Titan-Forged Pick, the Titan Pillar, the Whetstone", mn_dense = "Cut Stone, the Shadowforge Pick, the Whetstone",
  mn_blackrock = "Cut Stone, the Magmaforged Pick, the Whetstone of the Titan-Forged Pick",
  mn_scorched = "Cut Stone, the Core Splitter, the Ember Brazier, the Whetstone of the Shadowforge Pick",
  mn_corestone = "Cut Stone, the Firelord's Sigil, the Whetstone of the Magmaforged Pick and the Core Splitter",
  mn_coal = "Steel Bars, Bricks, Glass, candles, Coal Black dye", mn_salt = "Salted Armor Kits, salted dishes, spices, work orders",
  mn_brimstone = "the Dwarven Forge, Thorium Brotherhood work orders",
  mn_copper = "Copper and Bronze Bars", mn_tin = "Tin and Bronze Bars", mn_silver = "Silver Bars", mn_iron = "Iron and Steel Bars",
  mn_gold = "Gold Bars", mn_mithril = "Mithril Bars", mn_truesilver = "Truesilver Bars", mn_thorium = "Thorium Bars",
  mn_darkiron = "the Shadowforge Pick, Thorium Brotherhood work orders, Dark Iron Red dye", mn_arcane = "the Shadowforge Pick, work orders, Arcane Lilac dye",
  mn_sulfuron = "Sulfuron Bars, Thorium Brotherhood work orders", mn_elementium = "Elementium Bars, Thorium Brotherhood work orders",
  mn_fierycore = "the Magmaforged Pick, the Ember Brazier, work orders, the claim foreman's crates",
  mn_lavacore = "the Core Splitter, the Firelord's Sigil, work orders, the claim foreman's crates",
  mn_malachite = "Malachite Green dye, Shiny Baubles, work orders", mn_tigerseye = "the Gem-Studded Hat, the claim foreman's crates",
  mn_shadowgem = "work orders, the claim foreman's crates", mn_mossagate = "the Gem-Studded Hat, work orders",
  mn_moonstone = "Moonstone Spellthread, Moonstone Silver dye, the Helmet Lamp", mn_jade = "the Gem-Studded Hat, work orders, crates",
  mn_citrine = "the Miner's Lamp Helm, Citrine Lemon dye, the Helmet Lamp", mn_aquamarine = "work orders, the claim foreman's crates",
  mn_opal = "work orders, the claim foreman's crates", mn_emerald = "work orders, the claim foreman's crates",
  mn_sapphire = "Sapphire Blue dye, Silken Thread work orders", mn_diamond = "the Miner's Statue, Diamond Ice dye, the Helmet Lamp",
  mn_bar_copper = "Bronze Bars, the Mason's Bench", mn_bar_tin = "Bronze Bars, Shiny Baubles",
  mn_bar_bronze = "the Miner's Pick, the Brick Furnace, the Strong Haft",
  mn_bar_iron = "Steel Bars, Iron Lanterns, the Tunneler's Pick, the Stone Lodge, Heavy Sharpening Stones, lamp posts, the anvil",
  mn_bar_steel = "the Tunneler's and Dwarven Picks, the Strong Haft, the Mason's Bench, the Miner's Lamp Helm, the anvil",
  mn_bar_gold = "the Dwarven Pick, the Miner's Statue, Gold Leaf dye",
  mn_bar_mithril = "the Dwarven Pick, the Dwarven Forge, the Titan Pillar, Solid Sharpening Stones",
  mn_bar_truesilver = "the Titan-Forged Pick", mn_bar_thorium = "the Titan-Forged and Shadowforge Picks, the Strong Haft",
  mn_bar_sulfuron = "the Magmaforged Pick, the Ember Brazier, work orders, the claim foreman's crates",
  mn_bar_elementium = "the Core Splitter, the Firelord's Sigil, work orders, the claim foreman's crates",
  mn_brick = "the camp's buildings, Glazed Tiles", mn_glass = "the Helmet Lamp, Iron Lanterns, Glazed Tiles, Crystal Vials, the Stone Lodge",
  mn_cutstone = "the Stone Lodge, the Mason's Bench, statues and paths", mn_soil = "herb plots, flower beds, the ore-cart planter",
  mn_tile = "the brick path and the fish pond", mn_mortar = "the brick and flagstone paths",
  mn_bar_silver = "lamp posts",
  mn_candle = "lighting tunnels, the Kobold Statue, Kiln Day", mn_lantern = "lighting tunnels, lamp posts, Thorium Brotherhood work orders",
  mn_oldcurio = "the Display Case and the Grand Display Case, decor made at the Mason's Bench",
}
-- shorter lines for the Bag's Mine rows, which show two lines at most (the tooltip and the cards give the
-- whole line above)
MN.USES_SHORT = {
  mn_rough = "Cut Stone, builds, a pick, the Whetstone",
  mn_coarse = "Cut Stone, a pick, builds",
  mn_heavy = "Cut Stone, Sharpening Stones, a pick, the Whetstone",
  mn_solid = "Cut Stone, a pick, a pillar, the Whetstone",
  mn_dense = "Cut Stone, a pick, the Whetstone",
  mn_blackrock = "Cut Stone, a pick, the Whetstone",
  mn_scorched = "Cut Stone, a pick, decor, the Whetstone",
  mn_corestone = "Cut Stone, decor, the Whetstone",
  mn_fierycore = "a pick, decor, work orders, crates",
  mn_lavacore = "a pick, decor, work orders, crates",
  mn_bar_sulfuron = "a pick, decor, work orders, crates",
  mn_bar_elementium = "a pick, decor, work orders, crates",
  mn_sulfuron = "Sulfuron Bars, work orders",
  mn_elementium = "Elementium Bars, work orders",
  mn_bar_iron = "Steel, Lanterns, a pick, a build, decor",
  mn_bar_steel = "two picks, the Strong Haft, a build, decor",
  mn_bar_mithril = "a pick, the Dwarven Forge, a pillar",
  mn_bar_thorium = "two picks, the Strong Haft",
  mn_glass = "the Helmet Lamp, Lanterns, Tiles, Vials",
  mn_cutstone = "the Stone Lodge, statues, paths",
  mn_flint = "the flagstone path, work orders",
  mn_worm = "Earthworm Bait, the fish pond",
  mn_brimstone = "the Dwarven Forge, work orders",
  mn_darkiron = "the Shadowforge Pick, work orders, a dye",
  mn_arcane = "the Shadowforge Pick, work orders, a dye",
  mn_moonstone = "Spellthread, a dye, the Helmet Lamp",
  mn_citrine = "the Lamp Helm, a dye, the Helmet Lamp",
  mn_diamond = "the Miner's Statue, a dye, the Helmet Lamp",
  mn_candle = "lighting tunnels, the Kobold Statue, Kiln Day",
  mn_clay = "Bricks, candles, Mortar, builds, Ochre dye",
  mn_salt = "Armor Kits, salted dishes, spices, orders",
  mn_lantern = "lighting tunnels, lamp posts, work orders",
  mn_oldcurio = "display cases for the camp",
}
-- goods better told in a sentence of their own: the first-time card and the tooltips use it (two lines on the
-- card, so it stays short); the Bag's Mine tab gives their uses from MN.USES
MN.ABOUT = {
  mn_candle = "Lights your tunnels and shows ore. Right-click near your cat to place one.",
  mn_lantern = "Lights more than a candle. Right-click near your cat to place one.",
}
-- (v2, step 5) the Deeps' goods: what each is for (worked out from the Deep, MN.USES and MN.USES_SHORT ask here)
for _, T in ipairs(MN.DEEP_THEMES) do
  MN.USES[T.gem] = "the " .. T.pick .. " every time the " .. T.name .. " come round, the claim foreman's crates"
  MN.USES_SHORT[T.gem] = "Deep picks, crates"
end
local function deepUse(key, short)
  local k, kind = MN.DeepOf(key)
  if not k then return nil end
  local pick = MN.Pick(MN.NAMED_PICKS + k)
  local next = MN.Pick(MN.NAMED_PICKS + k + 1)
  local prev = MN.Pick(MN.NAMED_PICKS + k - 1)
  if kind == "ore" then return MN.MAT[MN.DeepMatKey(k, "bar")].plural .. (short and "" or " at the Dwarven Forge") end
  if kind == "bar" then
    return (pick and ("the " .. pick.name) or "a Deep pick") .. (short and ", crates" or ", the claim foreman's crates and Commissions")
  end
  if short then return "Cut Stone, a pick, the Whetstone" end
  return "Cut Stone, " .. (next and ("the " .. next.name) or "the next pick") .. ", the Whetstone of " .. (prev and ("the " .. prev.name) or "the Core Splitter")
end
setmetatable(MN.USES, { __index = function(_, key) return deepUse(key, false) end })
setmetatable(MN.USES_SHORT, { __index = function(_, key) return deepUse(key, true) end })
function MN.UseLine(key)
  local a = MN.ABOUT[key]
  if a then return a end
  local u = MN.USES[key]
  if u then return "Used for: " .. u .. "." end
  return nil
end

---------------------------------------------------------------- the camp's buildings and the NEXT card (design 7.5, 9)
-- level 0 means not built (the Home starts as a Tent, level 1). MineCamp.lua builds them: the whole account
-- shares the camp, and any cat hands in toward a build from its own Bag, in parts. about: what the level
-- gives; slots: the Home's decor slots; art: the building's picture at that level (UM.CAMP_ART).
MN.CAMP = {
  { key = "home", name = "Home", start = 1, levels = {
    { name = "Tent", slots = 4, art = "tent", about = "4 decor slots." },
    { name = "Timber Cabin", slots = 10, art = "cabin", about = "10 decor slots.", cost = { mn_rough = 160, mn_brick = 80 } },
    { name = "Stone Lodge", slots = 16, art = "lodge", about = "16 decor slots.",
      cost = { mn_brick = 600, mn_cutstone = 300, mn_glass = 100, mn_bar_iron = 100 } } } },
  { key = "smelter", name = "Furnace", start = 0, levels = {   -- (1.9.1, M5) "Smelter" before: the player sees the furnace's own name
    { name = "Clay Furnace", art = "furnace_clay", about = "Smelts Copper, Tin and Bronze Bars.",
      cost = { mn_rough = 60, mn_clay = 40 } },
    { name = "Brick Furnace", art = "furnace_brick", about = "Smelts Silver, Iron, Steel, Gold, Mithril and Truesilver Bars.",
      cost = { mn_brick = 300, mn_coarse = 150, mn_bar_bronze = 20 } },
    { name = "Dwarven Forge", art = "forge", about = "Smelts Thorium, Sulfuron, Elementium and the Deeps' bars.",
      cost = { mn_brick = 500, mn_solid = 300, mn_bar_mithril = 100, mn_brimstone = 20 } } } },
  { key = "kiln", name = "Kiln", start = 0, levels = {
    { name = "Kiln", art = "kiln", about = "Fires Bricks, Glass and Kobold Candles.", cost = { mn_clay = 80, mn_rough = 40 } },
    { name = "Kiln, level 2", art = "kiln2", about = "Fires Glazed Tiles, for the brick path and the fish pond.",
      cost = { mn_brick = 200, mn_coarse = 100 } } } },
  { key = "mason", name = "Mason's Bench", start = 0, levels = {
    { name = "Mason's Bench", art = "bench", about = "Cuts stone. Makes Mortar, Potting Soil and Iron Lanterns.",
      cost = { mn_rough = 40, mn_bar_copper = 10 } },
    { name = "Mason's Bench, level 2", art = "bench2", about = "Carves the Kobold Statue, Titan Pillar and Miner's Statue.",
      cost = { mn_cutstone = 300, mn_bar_steel = 60 } } } },
  -- (v2, step 6) the Pick Ladder (proposal 3.1): the Deep Anvil reforges your old picks into Forge Stars (MineLadder.lua),
  -- built with Magma Halls goods; the Assay Office's three levels are the three ranks of ore sight (ore glints 1, 2,
  -- then 3 cells past your lamp's light), paid in Magma Halls and Molten Core goods
  { key = "anvil", name = "Deep Anvil", start = 0, late = true, levels = {
    { name = "Deep Anvil", art = "deep_anvil", about = "Reforges your old picks into Forge Stars.",
      cost = { mn_scorched = 300, mn_bar_sulfuron = 60, mn_fierycore = 1 } } } },
  { key = "assay", name = "Assay Office", start = 0, late = true, levels = {
    { name = "Assay Office", art = "assay", about = "Ore sight: ore glints 1 cell past your lamp's light.",
      cost = { mn_scorched = 400, mn_bar_sulfuron = 80, mn_fierycore = 1 } },
    { name = "Assay Office, level 2", art = "assay2", about = "Ore sight: ore glints 2 cells past your lamp's light.",
      cost = { mn_corestone = 600, mn_bar_sulfuron = 160, mn_bar_elementium = 80, mn_fierycore = 2 } },
    { name = "Assay Office, level 3", art = "assay3", about = "Ore sight: ore glints 3 cells past your lamp's light.",
      cost = { mn_corestone = 1200, mn_bar_elementium = 240, mn_lavacore = 3 } } } },
}
MN.CAMP_BY_KEY = {}
for _, b in ipairs(MN.CAMP) do MN.CAMP_BY_KEY[b.key] = b end
-- the order the NEXT card walks through: { "build", key, level } or { "pick", index }. Design 9.6: the Clay
-- Furnace, then the Miner's Pick in the first session (it needs no Kiln); (v2, step 6) the Deep Anvil after the Shadowforge
-- Pick (proposal 6: "The NEXT card asks for the Deep Anvil"), before the Magmaforged Pick
MN.GOALS = {
  { "build", "smelter", 1 }, { "pick", 2 }, { "build", "kiln", 1 }, { "build", "mason", 1 }, { "build", "home", 2 },
  { "build", "smelter", 2 }, { "pick", 3 }, { "build", "kiln", 2 }, { "build", "mason", 2 }, { "pick", 4 },
  { "build", "smelter", 3 }, { "build", "home", 3 }, { "pick", 5 }, { "pick", 6 }, { "build", "anvil", 1 }, { "pick", 7 }, { "pick", 8 },
}
-- the level a camp building has in a save (sv.camp comes with the camp; until then nothing is built)
function MN.CampLevel(sv, key)
  local b = MN.CAMP_BY_KEY[key]
  local lv = type(sv) == "table" and type(sv.camp) == "table" and tonumber(sv.camp[key]) or nil
  if not lv then return (b and b.start) or 0 end
  -- a level the camp doesn't have (junk, or a save from a version with more levels) reads as the nearest one
  return b and max(0, min(#b.levels, floor(lv))) or 0
end
-- (step 6 review) a late building (the Deep Anvil, the Assay Office) shows on the surface and in the Build tab only
-- once the account has the Shadowforge Pick (MN.LATE_PICK) or has reached the Magma Halls (MN.LATE_LAYER), or once it
-- stands: a new player's camp shows neither a plot nor a row of deep goods
MN.LATE_PICK, MN.LATE_LAYER = 6, 8
function MN.CampOpen(sv, key)
  local b = MN.CAMP_BY_KEY[key]
  if not b then return false end
  if not b.late or MN.CampLevel(sv, key) > 0 then return true end
  if type(sv) ~= "table" then return false end
  local i = type(sv.up) == "table" and tonumber(sv.up.pick) or 1
  return (i and i >= MN.LATE_PICK) or (type(sv.reached) == "table" and sv.reached[MN.LATE_LAYER] == true) or false
end
-- the next goal: name, cost (mat -> n), kind, the goal row and its project key (MineCamp.lua); nil when
-- everything is done
local DEEP_GOAL = { "pick", 0 }
function MN.NextGoal(sv)
  for _, g in ipairs(MN.GOALS) do
    if g[1] == "pick" then
      local pick = MN.PICKS[g[2]]
      local have = type(sv) == "table" and type(sv.up) == "table" and tonumber(sv.up.pick) or 1
      if pick and have < g[2] then return pick.name, pick.cost, "pick", g, pick.pkey end
    else
      local b = MN.CAMP_BY_KEY[g[2]]
      local lv = b and b.levels[g[3]]
      if lv and MN.CampLevel(sv, g[2]) < g[3] then return lv.name, lv.cost, "build", g, lv.pkey end
    end
  end
  -- (v2, step 5) then the Deep picks, one after another without end
  local have = type(sv) == "table" and type(sv.up) == "table" and tonumber(sv.up.pick) or 1
  local pick = MN.Pick(max(MN.NAMED_PICKS, floor(have)) + 1)
  if pick then return pick.name, pick.cost, "pick", DEEP_GOAL, pick.pkey end
  return nil
end
-- a cost table's rows in a fixed order (by MN.MATS order, then the goods from outside the mine a decor
-- piece takes, by name): fills list with { key, n } rows, returns the count
local OTHER = {}
local KIND_ORDER = { ore = 1, bar = 2, stone = 3 }
local function deepOrder(key) local k, kind = MN.DeepOf(key); return k * 4 + KIND_ORDER[kind] end
function MN.CostRows(cost, list)
  local k = 0
  if type(cost) == "table" then
    for _, m in ipairs(MN.MATS) do
      local n = cost[m.key]
      if n then
        k = k + 1
        local row = list[k]
        if not row then row = {}; list[k] = row end
        row[1], row[2] = m.key, n
      end
    end
    -- (v2, step 5) a Deep's goods: by Deep, then ore, bar, stone
    local nd = 0
    for key in pairs(cost) do if MN.DeepOf(key) then nd = nd + 1; OTHER[nd] = key end end
    if nd > 0 then
      for i = 2, nd do
        local x, j = OTHER[i], i - 1
        while j >= 1 and deepOrder(OTHER[j]) > deepOrder(x) do OTHER[j + 1] = OTHER[j]; j = j - 1 end
        OTHER[j + 1] = x
      end
      for i = 1, nd do
        k = k + 1
        local row = list[k]
        if not row then row = {}; list[k] = row end
        row[1], row[2] = OTHER[i], cost[OTHER[i]]
        OTHER[i] = nil
      end
    end
    local no = 0
    for key in pairs(cost) do if not MN.MAT[key] then no = no + 1; OTHER[no] = key end end
    if no > 0 then
      for i = 2, no do
        local x, j = OTHER[i], i - 1
        while j >= 1 and OTHER[j] > x do OTHER[j + 1] = OTHER[j]; j = j - 1 end
        OTHER[j + 1] = x
      end
      for i = 1, no do
        k = k + 1
        local row = list[k]
        if not row then row = {}; list[k] = row end
        row[1], row[2] = OTHER[i], cost[OTHER[i]]
        OTHER[i] = nil
      end
    end
  end
  for i = k + 1, #list do list[i] = nil end
  return k
end
