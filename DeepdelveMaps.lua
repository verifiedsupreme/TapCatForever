-- TapCatForever: treasure maps, Bloodsail caches and buried miners' chests in Deepdelve (1.8.0,
-- milestone M6, design 4.2, 5.4, 6.4 and 8.1). Frame-free like Deepdelve.lua; UI_DeepdelveMaps.lua
-- draws the Maps tab, the notice board, the map tools in a dive and the cache's coin burst.
--
-- Map pieces (per cat, st.maps, 5 maps at most; 3 pieces make a map):
--   a hand-cast Message in a Bottle (Fishing.lua TCF:CatchFish: never the fishing buddy's, never one
--   caught up offline into a bag), a finished work order (ProfDepth.lua TCF:FillOrder, 15%), a Treasure
--   Bag chest opened (Core.lua TCF:OpenChest: Pouch 5%, Strongbox and Dungeon Chest 10%, Heroic Cache
--   and Raider's Hoard 20%; never a chest that came out of a cache), the Hub's notice board (1 free
--   Tattered piece a day per account), a buried miner's chest in a dive (25%) and a bottle on the
--   Fishing Hook (1 cast in 40). At most 4 pieces a day per account from every source together. All
--   three hooks wrap the shared functions from here, so those files stay as they were.
-- A piece joins an unfinished map of its tier, else starts a new map (5 at most), else joins the
--   unfinished map of the same or a lower tier with the most pieces (a piece never finishes a better
--   map). A map's cache spot is fixed by the map's own seed (the Maps tab shows the hint so far):
--     1 piece: the biome only; 2 pieces: 12 rows and the side; 3 pieces: an X on the exact row, within
--     a column of the cache. Tiers: Tattered (Fargodeep Copper Seams or the Flooded Deadmines), Old (Silver
--     Stream Mine or Uldaman), Ancient (the Cauldron or Blackrock Depths), Pirate King (the Magma Halls or
--     the Molten Core). A held-back biome (DD.BiomeOpen) holds no caches until its milestone.
-- In a dive: up to 2 pinned maps place their caches. Only a whole map (3 pieces) can be pinned, so the
--   day's 4 pieces make about 1.3 caches a day, never more. The depth gauge shows each map's X, a
--   dowsing meter (in the side panel, under the stamina paws) reads hot or cold near the X, a Herbalism
--   cat brings a Dowsing Sprig (3 uses: for 12 seconds it twitches over the cache's row or column), and
--   Flash Powder is a Dive Kit tool (a slot, 1 of the cat's cheapest potions a puff, 2 puffs: the heat of
--   a 3 x 3 area). A Bloodsail Cache takes 6 hits to break the lock. Its loot goes into the Lockbox.
-- A cache pays (once, in the dive's cat, when the dive banks): Trade Gold in seconds of the cat's own
--   income outside the day's cap, a Treasure Bag chest (the account's weekly chest caps), rare finds of
--   the cat's own family on top of the day's cap, Map Fragments (+1 with 30% of the oil left), TapCoins
--   inside the account's 40 a day, and 40v Glimmer. Fragments earn the Treasure Hunter set (10, 25, 45
--   and 70); five Pirate King caches tell the Pirate King's story and earn the Bloodsail Parrot and the
--   title "the Treasure Hunter".
-- Buried miners' chests: about one a biome in two, no map needed: 20v Glimmer, a candle (+8 s of oil)
--   and 1 in 4 for a map piece of the chest's biome's tier.
local ADDON, TCF = ...
local floor, min, max, abs, sqrt = math.floor, math.min, math.max, math.abs, math.sqrt

local DD, PG = TCF.DD, TCF.PG
local N = DD.N
local Dive = DD.Dive
local W, ROWS = DD.W, DD.ROWS
local B, BLOCKS = DD.B, DD.BLOCKS
local AIR = 0
local function idx(r, c) return r * W + c end
local function num(v, d) v = tonumber(v); if not v or v ~= v or v == math.huge or v == -math.huge then return d end return v end
local newRNG = DD.GeoRNG or PG.NewRNG

---------------------------------------------------------------- numbers
N.MAPS_MAX, N.MAP_PIECES, N.MAP_PINS = 5, 3, 2
N.PIECES_DAY = 4                              -- map pieces a day per account, every source together
N.CACHE_HITS, N.CACHE_GLIM, N.CACHE_OIL = 6, 40, 0.30
N.CHEST_CHANCE, N.CHEST_HITS, N.CHEST_GLIM, N.CHEST_PIECE = 0.5, 3, 20, 0.25
N.BOTTLE = 1 / 40                             -- a Fishing Hook cast that also lands a Message in a Bottle
N.ORDER_PIECE = 0.15                          -- a finished work order
N.MAP_BAND = 12                               -- rows of a two-piece map's band
N.DOWSE_R = 14                                -- cells from the cache where the dowsing meter reads cold
N.DOWSE_SLACK = 3                             -- rows past the band's edges where the meter still reads
N.SPRIG_USES, N.SPRIG_T, N.FLASH_USES = 3, 12, 2
N.PIRATE_STEPS = 5
-- a Treasure Bag chest's chance of a map piece when it is opened
DD.CHEST_PIECE = { pouch = 0.05, strong = 0.10, dungeon = 0.10, heroic = 0.20, raid = 0.20 }

---------------------------------------------------------------- the map tiers (design 4.2)
-- biomes: where its caches lie; gold: Trade Gold seconds of the cat's income (outside the day's cap);
-- chest: the Treasure Bag chest; rare: rare finds; frags: Map Fragments; coins: TapCoins; w: its weight
-- when a piece's tier is rolled
DD.MAP_TIERS = {
  { key = "tattered", name = "Tattered Map", biomes = { 2, 3 }, gold = 300, chest = "pouch", rare = 1, frags = 1, coins = 10, w = 4,
    icon = "INV_Misc_Map_01", color = { 0.86, 0.74, 0.52 } },
  { key = "old", name = "Old Map", biomes = { 4, 5 }, gold = 600, chest = "pouch", rare = 1, frags = 2, coins = 15, w = 3,
    icon = "INV_Misc_Map02", color = { 0.78, 0.66, 0.44 } },
  { key = "ancient", name = "Ancient Map", biomes = { 6, 7 }, gold = 1200, chest = "strong", rare = 2, frags = 3, coins = 25, w = 2,
    icon = "INV_Scroll_03", color = { 0.95, 0.78, 0.4 } },
  { key = "pirate", name = "Pirate King's Map", biomes = { 8, 9 }, gold = 1800, chest = "heroic", rare = 3, frags = 5, coins = 40, w = 1,
    icon = "INV_Misc_Map_01", color = { 1, 0.6, 0.35 } },
}
DD.MAP_TIER_BY_KEY = {}
for i, t in ipairs(DD.MAP_TIERS) do t.index = i; DD.MAP_TIER_BY_KEY[t.key] = t end
DD.CACHE_NAME = "Bloodsail Cache"
DD.CHEST_NAME = "Buried Miner's Chest"

-- a tier holds caches once one of its biomes is open
function DD.MapTierOpen(t)
  t = type(t) == "table" and t or DD.MAP_TIER_BY_KEY[t]
  if not t then return false end
  for _, b in ipairs(t.biomes) do if DD.BiomeOpen(b) then return true end end
  return false
end
-- the tier of biome b's own pieces (a buried chest, a hooked bottle): the deepest open tier at or above it
function DD.MapTierFor(b)
  local pick = DD.MAP_TIERS[1]
  for _, t in ipairs(DD.MAP_TIERS) do
    if DD.MapTierOpen(t) and t.biomes[1] <= max(2, b) then pick = t end
  end
  return pick
end

-- the Treasure Hunter set (Map Fragments) and the Pirate King chain (tools/sets/treasure_hunter.py
-- draws the pieces into Sets/TreasureHunter.lua)
DD.TREASURE_SET = {
  { n = 10, key = "eyepatch",  id = "set_thunt_eyepatch",  name = "Pirate King's Eyepatch", slot = "accessory" },
  { n = 25, key = "bandolier", id = "set_thunt_bandolier", name = "Bloodsail Bandolier",    slot = "accessory" },
  { n = 45, key = "sack",      id = "set_thunt_sack",      name = "Smuggler's Loot Sack",   slot = "back" },
  { n = 70, key = "shovel",    id = "set_thunt_shovel",    name = "Golden Shovel",          slot = "main hand" },
}
DD.PIRATE_PARROT = { key = "parrot", id = "set_thunt_parrot", name = "Bloodsail Parrot", slot = "accessory" }
DD.PIRATE_TITLE = "the Treasure Hunter"
-- the Pirate King's story, a step a Pirate King cache: { title, two lines }
DD.PIRATE_STORY = {
  { "Captain Greenskin's ledger", "Under the last plank of the Deadmines' ship lies Captain Greenskin's ledger, wet but readable.",
    "It tells of a hoard the Bloodsail smugglers carried deeper than any Defias miner ever dug." },
  { "The Bloodsail admiral", "A sealed letter from Fleet Master Firallon, admiral of the Bloodsail Buccaneers.",
    "The hoard was split up and hidden under Blackrock Mountain, far from the eyes of Booty Bay." },
  { "A Grim Guzzler tab", "A bar tab from the Grim Guzzler, signed by Plugger Spazzring himself.",
    "The smugglers paid for their Dark Iron Ale in gold, and the tab says where they kept the rest." },
  { "A Dark Iron double-cross", "A Dark Iron contract, torn in two.",
    "The dwarves swore to guard the hoard, then moved it next to the Molten Core to keep it for themselves." },
  { "The hoard", "The Pirate King's hoard at last, glittering beside the lava.",
    "On top of it sits a scruffy parrot. It squawks about pieces of eight and climbs onto your cat's shoulder." },
}
-- where each piece comes from, for the chat line
DD.PIECE_FROM = {
  bottle = "a Message in a Bottle", order = "a finished work order", chest = "a Treasure Bag chest",
  board = "the notice board", dive = "a buried miner's chest", hook = "a bottle on your Fishing Hook", test = "a test boost",
}

---------------------------------------------------------------- blocks
local function block(def)
  local id = #BLOCKS + 1
  def.id = id
  BLOCKS[id] = def
  B[def.key] = id
  return def
end
DD.CACHE_BLOCKS = {}
for _, t in ipairs(DD.MAP_TIERS) do
  local def = block({ key = "cache_" .. t.key, name = DD.CACHE_NAME, kind = "cache", H = 1, hits = N.CACHE_HITS, tier = t.key,
                      tint = { 1, 0.78, 0.35 }, glint = "cache", icon = "INV_Box_02" })
  DD.CACHE_BLOCKS[t.key] = def
end
DD.CHEST_BLOCK = block({ key = "chest", name = DD.CHEST_NAME, kind = "chest", H = 1, hits = N.CHEST_HITS,
                         tint = { 0.72, 0.5, 0.28 }, glint = "chest", icon = "INV_Box_01" })

-- a lock or a lid takes the same hits whatever the pickaxe
local hitsFor = Dive.HitsFor
function Dive:HitsFor(id)
  local def = BLOCKS[id]
  if def and def.hits then return def.hits end
  return hitsFor(self, id)
end

---------------------------------------------------------------- where a map's cache lies
-- the cache's cell and the hints, fixed by the map's own seed: { b, r, c, lo, hi (the two-piece band),
-- xc (the X's column, within 1 of c), side ("left" or "right") }
function DD.MapSpot(m)
  local b = floor(num(m.b, 2))
  local bio = DD.BIOMES[b] or DD.BIOMES[2]
  local rng = newRNG(PG.Hash(floor(num(m.seed, 1)), "spot"))
  local r = rng:Int(bio.top + 3, bio.bottom - 2)
  local c = rng:Int(2, W - 2)
  local off = rng:Int(0, N.MAP_BAND)
  local lo = max(bio.top, min(r - off, bio.bottom - N.MAP_BAND))
  local xc = max(1, min(W - 1, c + rng:Int(-1, 1)))
  return { b = bio.index, r = r, c = c, lo = lo, hi = lo + N.MAP_BAND, xc = xc, side = (c <= 7) and "left" or "right" }
end
-- the rows a map's hint covers: the biome (1 piece), the band (2), the row (3)
function DD.MapBand(m, sp)
  sp = sp or DD.MapSpot(m)
  local p = floor(num(m.pieces, 1))
  if p <= 1 then local bio = DD.BIOMES[sp.b]; return bio.top, bio.bottom end
  if p == 2 then return sp.lo, sp.hi end
  return sp.r, sp.r
end
-- the rows the dowsing meter works in: the biome with 1 piece, the band with 2 or 3, each with a few rows
-- to spare above and below (a cat digs down to a cache from the rows above it)
function DD.DowseBand(m, sp)
  sp = sp or DD.MapSpot(m)
  local lo, hi = sp.lo, sp.hi
  if floor(num(m.pieces, 1)) <= 1 then local bio = DD.BIOMES[sp.b]; lo, hi = bio.top, bio.bottom end
  return lo - N.DOWSE_SLACK, hi + N.DOWSE_SLACK
end
-- a biome's name inside a sentence ("the Flooded Deadmines")
function DD.BiomeIn(b)
  local bio = DD.BIOMES[b]
  return bio and (bio.name:gsub("^The ", "the ")) or "the mine"
end
-- the hint a map gives, in words
function DD.MapHint(m)
  local sp = DD.MapSpot(m)
  local bio = DD.BIOMES[sp.b]
  local name = DD.BiomeIn(sp.b)
  local p = floor(num(m.pieces, 1))
  if p <= 1 then return string.format("Somewhere in %s, %d to %d yards down.", name, bio.top, bio.bottom) end
  if p == 2 then return string.format("In %s, %d to %d yards down, on the %s side.", name, sp.lo, sp.hi, sp.side) end
  return string.format("X marks the spot: %d yards down in %s, on the %s side.", sp.r, name, sp.side)
end
-- the dowsing meter's word for a heat (0 cold to 1 right on it)
function DD.HeatWord(h)
  h = num(h, 0)
  if h >= 0.9 then return "Burning hot" elseif h >= 0.7 then return "Hot" elseif h >= 0.45 then return "Warm"
  elseif h >= 0.2 then return "Cool" end
  return "Cold"
end

---------------------------------------------------------------- the cat's maps
function TCF:DeepdelveMaps() return self:DeepdelveState().maps end
function TCF:DeepdelveMapBySeed(seed)
  for i, m in ipairs(self:DeepdelveState().maps) do if m.seed == seed then return m, i end end
  return nil
end
-- a map with all its pieces (only a whole map can be pinned to a dive)
function DD.MapWhole(m) return type(m) == "table" and floor(num(m.pieces, 0)) >= N.MAP_PIECES end
function TCF:DeepdelvePinned()
  local out = {}
  for _, m in ipairs(self:DeepdelveState().maps) do
    if m.pin and DD.MapWhole(m) and #out < N.MAP_PINS then out[#out + 1] = m end
  end
  return out
end
-- pins a whole map to the next dive (or unpins it). false and why: "none" (no such map), "partial"
-- (the map still lacks pieces), "max" (2 pinned already)
function TCF:DeepdelvePin(seed)
  local m = self:DeepdelveMapBySeed(seed)
  if not m then return false, "none" end
  if m.pin then m.pin = nil; return true end
  if not DD.MapWhole(m) then return false, "partial" end
  if #self:DeepdelvePinned() >= N.MAP_PINS then return false, "max" end
  m.pin = true
  return true
end

-- the pinned maps whose cache lies above the cage of lift stop `start` (a dive from that stop begins
-- below it, so the cat would have to dig back up); none for the surface
function TCF:DeepdelveMapsAbove(start)
  local out = {}
  start = floor(num(start, 1))
  local bio = DD.BIOMES[start]
  if not bio or start < DD.LIFT_FIRST or start > DD.LIFT_LAST then return out end
  for _, m in ipairs(self:DeepdelvePinned()) do
    if DD.MapSpot(m).r < bio.top then out[#out + 1] = m end
  end
  return out
end

-- a piece's tier from a source outside the mine: Tattered always, a deeper tier once the cat has reached
-- the biome just above it (and the tier's biomes are open), weighted 4 / 3 / 2 / 1
function TCF:DeepdelveRollMapTier(rng)
  local st = self:DeepdelveState()
  local list, total = {}, 0
  for i, t in ipairs(DD.MAP_TIERS) do
    local above = DD.BIOMES[t.biomes[1] - 1]
    if DD.MapTierOpen(t) and (i == 1 or (above and st.rec >= above.top)) then list[#list + 1] = t; total = total + t.w end
  end
  if #list == 0 then return DD.MAP_TIERS[1] end
  local x = (rng and rng:Next() or math.random()) * total
  for _, t in ipairs(list) do
    x = x - t.w
    if x < 0 then return t end
  end
  return list[#list]
end

local function say(self, line)
  if self.tradeQuiet or not self.Print then return end
  self:Print("Deepdelve: " .. line, true)
end

-- a new map of tier t for this cat: its seed (the cat, a counter), its biome among the tier's open ones
local function newMap(self, st, t)
  st.mapN = st.mapN + 1
  local seed = PG.Hash(self.tradeClass or (self.db and self.db.class) or "cat", "map", st.mapN, st.dives)
  local open = {}
  for _, b in ipairs(t.biomes) do if DD.BiomeOpen(b) then open[#open + 1] = b end end
  if #open == 0 then open[1] = t.biomes[1] end
  return { tier = t.key, pieces = 0, seed = seed, b = open[1 + seed % #open] }
end

-- the map pieces the account may still get today
function TCF:DeepdelvePiecesLeft()
  return max(0, N.PIECES_DAY - self:PGUsed("dd", "pieces", "day", "account"))
end

-- one map piece for the cat (tierKey nil: rolled). -> the map it joined, or nil and why ("cap": the
-- account's 4 today, "full": no map of its tier or lower to join and no room for a new one, "idle": the
-- drills never find maps)
function TCF:DeepdelveAddMapPiece(tierKey, source)
  if PG.inIdle then return nil, "idle" end
  if self:DeepdelvePiecesLeft() < 1 then
    say(self, "Your map case is full for today.")
    return nil, "cap"
  end
  local st = self:DeepdelveState()
  local t = DD.MAP_TIER_BY_KEY[tierKey] or self:DeepdelveRollMapTier()
  if not DD.MapTierOpen(t) then t = DD.MapTierFor(t.biomes[1]) end
  local m
  for _, x in ipairs(st.maps) do if x.tier == t.key and x.pieces < N.MAP_PIECES then m = x; break end end
  if not m and #st.maps < N.MAPS_MAX then
    m = newMap(self, st, t)
    st.maps[#st.maps + 1] = m
  end
  if not m then
    -- a full case: the fullest unfinished map of the same or a lower tier (a piece never upgrades a map)
    for _, x in ipairs(st.maps) do
      local xt = DD.MAP_TIER_BY_KEY[x.tier]
      if x.pieces < N.MAP_PIECES and xt and xt.index <= t.index and (not m or x.pieces > m.pieces) then m = x end
    end
  end
  if not m then
    local whole = true
    for _, x in ipairs(st.maps) do if x.pieces < N.MAP_PIECES then whole = false end end
    if whole then
      say(self, string.format("Your cat's map case holds %d whole maps. Dig up a cache to make room for more pieces.", N.MAPS_MAX))
    else
      say(self, string.format("Your cat's map case is full, and none of its unfinished maps takes a %s piece. Dig up a cache to make room.", t.name))
    end
    return nil, "full"
  end
  m.pieces = m.pieces + 1
  self:PGAddCount("dd", "pieces", 1, "day", "account")
  local mt = DD.MAP_TIER_BY_KEY[m.tier]
  local from = DD.PIECE_FROM[source] or "Deepdelve"
  if m.pieces >= N.MAP_PIECES then
    say(self, string.format("a map piece from %s. Your %s is whole: X marks the spot. Pin it on the Maps tab for your next dive.", from, mt.name))
  else
    say(self, string.format("a map piece from %s. Your %s has %d of %d pieces. A whole map can be pinned to a dive.", from, mt.name, m.pieces, N.MAP_PIECES))
  end
  if self.MarkDirty then self:MarkDirty() end
  return m
end

---------------------------------------------------------------- the notice board (1 free piece a day per account)
-- -> true, or false and why ("taken" by a cat on the account today, "cap": no pieces left today)
function TCF:DeepdelveBoardReady()
  if self:PGUsed("dd", "board", "day", "account") >= 1 then return false, "taken" end
  if self:DeepdelvePiecesLeft() < 1 then return false, "cap" end
  return true
end
function TCF:DeepdelveBoardPiece()
  local ok, why = self:DeepdelveBoardReady()
  if not ok then return nil, why end
  local m, why2 = self:DeepdelveAddMapPiece("tattered", "board")
  if m then self:PGAddCount("dd", "board", 1, "day", "account") end
  return m, why2
end

---------------------------------------------------------------- the hooks into the main game
-- Fishing: a Message in a Bottle you reel in yourself (not the buddy's, not one caught up into a bag)
local catchFish = TCF.CatchFish
if catchFish then
  function TCF:CatchFish(byBuddy, bag)
    local name, kind = catchFish(self, byBuddy, bag)
    if kind == "treasure" and not byBuddy and bag == nil and self.db then pcall(self.DeepdelveAddMapPiece, self, nil, "bottle") end
    return name, kind
  end
end
-- a work order filled in full: 15%
local fillOrder = TCF.FillOrder
if fillOrder then
  function TCF:FillOrder(id, craft)
    local ok, how = fillOrder(self, id, craft)
    if ok == true and how == nil and math.random() < N.ORDER_PIECE then pcall(self.DeepdelveAddMapPiece, self, nil, "order") end
    return ok, how
  end
end
-- a Treasure Bag chest opened: its kind's chance, never for a chest a cache gave (counted per account)
local openChest = TCF.OpenChest
if openChest then
  function TCF:OpenChest(key, useKey, level)
    local stats = self.db and self.db.stats
    local before = stats and stats.chests or 0
    local a, b, c = openChest(self, key, useKey, level)
    if stats and (stats.chests or 0) > before then
      local acc = self:DeepdelveAccount()
      local cc = acc.cacheChests
      if (cc[key] or 0) > 0 then
        cc[key] = cc[key] - 1
        if cc[key] <= 0 then cc[key] = nil end
      elseif DD.CHEST_PIECE[key] and math.random() < DD.CHEST_PIECE[key] then
        pcall(self.DeepdelveAddMapPiece, self, nil, "chest")
      end
    end
    return a, b, c
  end
end

---------------------------------------------------------------- saved state: maps, fragments, the chain
local function cleanMaps(st)
  st.mapN = floor(max(0, num(st.mapN, 0)))
  local maps = type(st.maps) == "table" and st.maps or {}
  st.maps = maps
  local seen, pins = {}, 0
  for i = #maps, 1, -1 do
    local m = maps[i]
    local t = type(m) == "table" and DD.MAP_TIER_BY_KEY[m.tier]
    local seed = type(m) == "table" and num(m.seed)
    if not t or not seed or seen[floor(seed)] then table.remove(maps, i)
    else
      m.seed = floor(seed)
      seen[m.seed] = true
      m.pieces = max(1, min(N.MAP_PIECES, floor(num(m.pieces, 1))))
      local b = floor(num(m.b, 0))
      local ok = false
      for _, x in ipairs(t.biomes) do if x == b then ok = true end end
      m.b = ok and b or t.biomes[1]
      if m.pin ~= nil and m.pin ~= true then m.pin = nil end
      if m.pin and m.pieces < N.MAP_PIECES then m.pin = nil end
    end
  end
  while #maps > N.MAPS_MAX do table.remove(maps) end
  for _, m in ipairs(maps) do
    if m.pin then pins = pins + 1; if pins > N.MAP_PINS then m.pin = nil end end
  end
  st.frags = floor(max(0, num(st.frags, 0)))
  st.pirate = floor(max(0, min(N.PIRATE_STEPS, num(st.pirate, 0))))
  local s = type(st.stats) == "table" and st.stats or {}
  st.stats = s
  s.caches = floor(max(0, num(s.caches, 0)))
  s.chests = floor(max(0, num(s.chests, 0)))
end
DD.CleanMaps = cleanMaps

local G = DD.GAME
local repair = G.repair
G.repair = function(st) repair(st); cleanMaps(st) end
DD.Repair = G.repair
local merge = G.merge
G.merge = function(a, b)
  cleanMaps(a); cleanMaps(b)
  local am, bm = {}, {}
  for i, m in ipairs(a.maps) do am[i] = m end
  for i, m in ipairs(b.maps) do bm[i] = m end
  merge(a, b)
  -- both cats' maps, each once (by seed), 5 at most
  local seen, maps = {}, {}
  for _, list in ipairs({ bm, am }) do
    for _, m in ipairs(list) do
      if not seen[m.seed] and #maps < N.MAPS_MAX then seen[m.seed] = true; maps[#maps + 1] = m end
    end
  end
  b.maps = maps
  cleanMaps(a); cleanMaps(b)
  b.mapN = max(a.mapN, b.mapN)
  b.stats.caches = a.stats.caches + b.stats.caches
  b.stats.chests = a.stats.chests + b.stats.chests
  cleanMaps(b)
end
DD.Merge = G.merge
local accDefaults, accRepair = G.accountDefaults, G.accountRepair
G.accountDefaults = function()
  local a = accDefaults and accDefaults() or {}
  a.cacheChests = {}
  return a
end
G.accountRepair = function(a)
  if accRepair then accRepair(a) end
  if type(a.cacheChests) ~= "table" then a.cacheChests = {} end
  for k, v in pairs(a.cacheChests) do
    if type(k) ~= "string" or not num(v) or num(v) < 1 then a.cacheChests[k] = nil else a.cacheChests[k] = floor(num(v)) end
  end
end

---------------------------------------------------------------- the dive: pinned maps, caches, chests
local fill = DD.FillLoadout
function DD.FillLoadout(lo)
  local out = fill(lo)
  lo = type(lo) == "table" and lo or {}
  local maps = {}
  for _, m in ipairs(type(lo.maps) == "table" and lo.maps or {}) do
    if type(m) == "table" and DD.MAP_TIER_BY_KEY[m.tier] and num(m.seed) and DD.MapWhole(m) and #maps < N.MAP_PINS then
      local t = DD.MAP_TIER_BY_KEY[m.tier]
      local b = floor(num(m.b, t.biomes[1]))
      if DD.BIOMES[b] then
        maps[#maps + 1] = { tier = m.tier, seed = floor(num(m.seed)), b = b, pieces = N.MAP_PIECES }
      end
    end
  end
  out.maps = maps
  out.sprig = max(0, floor(num(lo.sprig, 0)))
  out.flash = max(0, min(N.FLASH_USES, floor(num(lo.flash, 0))))
  return out
end

table.insert(DD.LOADOUT_HOOKS, function(self, st, lo, kit)
  local maps = {}
  for _, m in ipairs(self:DeepdelvePinned()) do maps[#maps + 1] = { tier = m.tier, seed = m.seed, b = m.b, pieces = m.pieces } end
  lo.maps = maps
  -- the Dowsing Sprig is Herbalism's own tool (no slot); Flash Powder is the packed kit's (its potions)
  local herb = #maps > 0 and self.ProfUnlocked and self:ProfUnlocked("herbalism")
  lo.sprig = herb and N.SPRIG_USES or 0
  local fl = type(kit) == "table" and kit.flash
  lo.flash = (#maps > 0 and type(fl) == "table") and min(N.FLASH_USES, #fl) or 0
end)

---------------------------------------------------------------- Flash Powder: a Dive Kit tool (design 5.4, Alchemy)
-- a slot in the kit like the other consumables: each puff grinds 1 of the cat's cheapest potions (never
-- a fortitude elixir, which the Fortitude Elixir tool keeps), 2 puffs a dive, taken only when thrown
DD.FLASH_KIT = { key = "flash", name = "Flash Powder", prof = "herbalism", icon = "INV_Misc_Dust_02",
  tip = "Click the powder, then a cell in the mine: a puff shows how hot a treasure map's cache is in the 3 x 3 cells around it, for the rest of the dive. Each puff grinds 1 of your cheapest potions (never a fortitude elixir), 2 puffs a dive. It only works with a pinned map." }
if not DD.KIT_BY_KEY.flash then
  DD.KIT_TOOLS[#DD.KIT_TOOLS + 1] = DD.FLASH_KIT
  DD.FLASH_KIT.index = #DD.KIT_TOOLS
  DD.KIT_BY_KEY.flash = DD.FLASH_KIT
end
-- the potions Flash Powder may use, cheapest (lowest skill) first
function DD.FlashPotions()
  local skip, out = {}, {}
  for _, k in ipairs(DD.KIT_ELIXIRS or {}) do skip[k] = true end
  for _, p in ipairs(TCF.POTIONS or {}) do if not skip[p[1]] then out[#out + 1] = p end end
  table.sort(out, function(a, b) if a[7] ~= b[7] then return a[7] < b[7] end return a[1] < b[1] end)
  return out
end
local kitTool = TCF.DeepdelveKitTool
function TCF:DeepdelveKitTool(key)
  if key ~= "flash" then return kitTool(self, key) end
  local info = { tool = DD.FLASH_KIT, learned = self.ProfUnlocked and self:ProfUnlocked("herbalism") and true or false, uses = 0 }
  if not info.learned then return info end
  local s = self.ProfState and self:ProfState()
  local m = (s and s.mats) or {}
  local list = {}
  for _, p in ipairs(DD.FlashPotions()) do
    for _ = 1, min(floor(num(m[p[1]], 0)), N.FLASH_USES - #list) do list[#list + 1] = p[1] end
    if #list >= N.FLASH_USES then break end
  end
  info.max, info.n, info.list, info.uses = N.FLASH_USES, 1, list, #list
  local p = list[1] and TCF.POTION_BY_KEY and TCF.POTION_BY_KEY[list[1]]
  if p then info.key, info.name = p.id, p.name end
  return info
end
local packKit = TCF.DeepdelvePackKit
function TCF:DeepdelvePackKit()
  local kit = packKit(self)
  for _, key in ipairs((self:DeepdelvePacked())) do
    if key == "flash" then
      local info = self:DeepdelveKitTool("flash")
      if info.uses > 0 then kit.flash = info.list end
    end
  end
  return kit
end
-- the potion the next puff uses
function Dive:FlashKey()
  local list = self.lo.kit and self.lo.kit.flash
  if type(list) ~= "table" then return nil end
  return list[#list - (self.flashN or 0) + 1]
end

-- a buried miner's chest in about one open biome of two, from the start down (fixed by the dive's seed)
local function planChests(d)
  local lo = d.lo
  local sb = (lo.start >= DD.LIFT_FIRST and lo.start <= DD.LIFT_LAST) and lo.start or 1
  d.chestPlans = {}
  for b = sb, DD.LAST_OPEN do
    local bio = DD.BIOMES[b]
    if bio and not bio.chamber then
      local rng = newRNG(PG.Hash(d.seed, "chest", b))
      if rng:Next() < N.CHEST_CHANCE then
        local top = max(3, bio.top + ((b == sb and sb > 1) and 4 or 2))
        d.chestPlans[#d.chestPlans + 1] = { r = rng:Int(top, bio.bottom - 1), c = rng:Int(2, W - 2), b = b }
      end
    end
  end
end

table.insert(DD.INIT_HOOKS, function(d)
  d.maps, d.cachesFound, d.pieces = {}, {}, {}
  d.cacheGlim, d.chestGlim, d.chestN = 0, 0, 0
  d.sprigN, d.flashN, d.sprigT, d.flashes = d.lo.sprig or 0, d.lo.flash or 0, 0, {}
  for _, m in ipairs(d.lo.maps or {}) do
    local sp = DD.MapSpot(m)
    sp.tier, sp.seed, sp.pieces = m.tier, m.seed, m.pieces
    sp.pc = sp.c
    d.maps[#d.maps + 1] = sp
  end
  planChests(d)
end)

local function plainRock(d, i)
  local def = BLOCKS[d.cell[i]]
  return not (d.fixed and d.fixed[i]) and def ~= nil and def.kind == "rock" and not def.loose and not def.sealed
    and not def.hazard and not def.worm and def.key ~= "grass"
end
-- (r, c) or the nearest cell along the row that ok(i) allows; -> the column, or nil
local function nearCol(r, c, ok)
  for off = 0, W do
    for side = 1, (off == 0) and 1 or 2 do
      local cc = (side == 1) and c + off or c - off
      if cc >= 1 and cc < W and ok(idx(r, cc)) then return cc end
    end
  end
  return nil
end

-- a cell a cache may take: any rock, ore, gem or open cell, but not a lift stop or cart station, a relic,
-- a geode, a rare node or a creature's cell
local function cacheCell(d, i)
  if d.fixed and d.fixed[i] then return false end
  local def = BLOCKS[d.cell[i]]
  if not def or def.kind == "relic" or def.kind == "geode" or def.kind == "bedrock" or def.find or def.sealed then return false end
  if d.MobIn and d.mobs and d:MobIn(floor(i / W), i % W) then return false end
  return true
end

table.insert(DD.GEN_HOOKS, function(d, k, r0, r1)
  -- a pinned map's cache goes in its own cell whatever the rock (a lift stop, a cart station, a relic or a
  -- rare node there shifts it along the row)
  for _, m in ipairs(d.maps or {}) do
    if not m.placed and m.r >= r0 and m.r <= r1 and DD.BiomeOpen(m.b) then
      local cc = nearCol(m.r, m.c, function(i) return cacheCell(d, i) end)
      if cc then
        d.cell[idx(m.r, cc)] = DD.CACHE_BLOCKS[m.tier].id
        m.pc, m.placed = cc, true
      end
    end
  end
  for _, p in ipairs(d.chestPlans or {}) do
    if not p.placed and p.r >= r0 and p.r <= r1 then
      local cc = nearCol(p.r, p.c, function(i) return plainRock(d, i) end)
      if cc then
        d.cell[idx(p.r, cc)] = DD.CHEST_BLOCK.id
        p.c, p.placed = cc, true
      end
    end
  end
end)

-- a cache's lock breaks: the loot goes into the Lockbox (the bank pays the rest from the map)
function Dive:FoundCache(def, r, c)
  local m
  for _, x in ipairs(self.maps or {}) do if not x.found and x.placed and x.r == r and x.pc == c then m = x end end
  if not m then for _, x in ipairs(self.maps or {}) do if not x.found and x.tier == def.tier then m = x; break end end end
  local b = DD.BiomeIndex(r)
  local g = floor(N.CACHE_GLIM * DD.BiomeValue(b))
  self.box.events = (self.box.events or 0) + g
  self.cacheGlim = (self.cacheGlim or 0) + g
  local e = { seed = m and m.seed or nil, tier = def.tier, b = b, oil = self.oil / max(1, self.oilMax), glim = g }
  if m then m.found = true end
  self.cachesFound[#self.cachesFound + 1] = e
  self:Emit("cache", { r = r, c = c, block = def.id, tier = def.tier, glim = g, map = e.seed, oil = e.oil })
  return e
end

-- a buried miner's chest: Glimmer for the Lockbox, a candle for the lantern, maybe a map piece
function Dive:FoundChest(def, r, c)
  local b = DD.BiomeIndex(r)
  self.chestN = (self.chestN or 0) + 1
  local rng = newRNG(PG.Hash(self.seed, "chestLoot", r, c))
  local g = floor(N.CHEST_GLIM * DD.BiomeValue(b))
  self.box.events = (self.box.events or 0) + g
  self.chestGlim = (self.chestGlim or 0) + g
  self.oil = self.oil + N.CANDLE
  self.oilMax = max(self.oilMax, self.oil)
  local piece
  if rng:Next() < N.CHEST_PIECE then
    piece = DD.MapTierFor(b).key
    self.pieces[#self.pieces + 1] = { tier = piece, source = "dive" }
  end
  self:Emit("chest", { r = r, c = c, block = def.id, glim = g, candle = N.CANDLE, piece = piece })
end

local brk = Dive.Break
function Dive:Break(r, c, id)
  local def = BLOCKS[id]
  brk(self, r, c, id)
  if not def or self.done then return end
  if def.kind == "cache" then self:FoundCache(def, r, c)
  elseif def.kind == "chest" then self:FoundChest(def, r, c) end
end

-- a bomb or firedamp breaks a cache's lock and a chest's lid: both open whole (credited before the blast,
-- which can end the dive)
if Dive.Blast then
  local blast = Dive.Blast
  function Dive:Blast(r, c, radius, why)
    local R = radius or N.BLAST
    local R2 = R * R + 1
    if not self.done then
      for dr = -R, R do
        for dc = -R, R do
          local rr, cc = r + dr, c + dc
          if dr * dr + dc * dc <= R2 and rr >= 0 and rr < ROWS and cc >= 1 and cc < W then
            local def = BLOCKS[self:Cell(rr, cc)]
            if def and def.kind == "cache" then self:FoundCache(def, rr, cc)
            elseif def and def.kind == "chest" then self:FoundChest(def, rr, cc) end
          end
        end
      end
    end
    return blast(self, r, c, radius, why)
  end
end

---------------------------------------------------------------- the map tools: dowsing, the Sprig, Flash Powder
-- how hot the nearest cache is from (r, c): 0 cold to 1 right on it; and that map
function Dive:HeatAt(r, c)
  local best, bm = nil, nil
  for _, m in ipairs(self.maps or {}) do
    if not m.found and DD.BiomeOpen(m.b) then
      local dr, dc = m.r - r, (m.pc or m.c) - c
      local h = max(0, min(1, 1 - sqrt(dr * dr + dc * dc) / N.DOWSE_R))
      if not best or h > best then best, bm = h, m end
    end
  end
  return best or 0, bm
end
-- the dowsing meter: the heat at the cat while it is inside a pinned map's band (nil outside every band)
function Dive:Dowse()
  local cat = self.cat
  local best, bm
  for _, m in ipairs(self.maps or {}) do
    if not m.found and DD.BiomeOpen(m.b) then
      local lo, hi = DD.DowseBand(m, m)
      if cat.r >= lo and cat.r <= hi then
        local dr, dc = m.r - cat.r, (m.pc or m.c) - cat.c
        local h = max(0, min(1, 1 - sqrt(dr * dr + dc * dc) / N.DOWSE_R))
        if not best or h > best then best, bm = h, m end
      end
    end
  end
  return best, bm
end
-- the maps still to dig up this dive
function Dive:MapsLeft()
  local n = 0
  for _, m in ipairs(self.maps or {}) do if not m.found and DD.BiomeOpen(m.b) then n = n + 1 end end
  return n
end

-- the Dowsing Sprig: raised for 12 s, it twitches over a cache's row or column
function Dive:RaiseSprig()
  if self.done or self.paused or self.intro > 0 then return false end
  if (self.sprigN or 0) <= 0 or self:MapsLeft() == 0 then self:Emit("kitEmpty", { tool = "sprig" }); return false end
  self.sprigN = self.sprigN - 1
  self.sprigT = N.SPRIG_T
  self:Emit("sprig", { left = self.sprigN, t = N.SPRIG_T })
  return true
end
-- -> "both", "row", "col" or nil while the sprig is up
function Dive:SprigAt(r, c)
  if (self.sprigT or 0) <= 0 then return nil end
  local row, col = false, false
  for _, m in ipairs(self.maps or {}) do
    if not m.found and DD.BiomeOpen(m.b) then
      if m.r == r then row = true end
      if (m.pc or m.c) == c then col = true end
    end
  end
  if row and col then return "both" elseif row then return "row" elseif col then return "col" end
  return nil
end
-- Flash Powder: the heat of the 3 x 3 cells around (r, c) shows for the rest of the dive
function Dive:Flash(r, c)
  local key = self:FlashKey()
  if (self.flashN or 0) > 0 and key and self.Stocked and not self:Stocked(key, 1) then self.flashN = 0 end
  if (self.flashN or 0) <= 0 then return false, "none" end
  if r < 1 or r >= ROWS or c < 1 or c >= W then return false, "far" end
  self.flashN = self.flashN - 1
  if key and self.Spend then self:Spend(key, 1) end
  local cells = {}
  for dr = -1, 1 do
    for dc = -1, 1 do
      local rr, cc = r + dr, c + dc
      if rr >= 1 and rr < ROWS and cc >= 1 and cc < W then
        local h = self:HeatAt(rr, cc)
        local e = { r = rr, c = cc, heat = h }
        cells[#cells + 1] = e
        self.flashes[#self.flashes + 1] = e
      end
    end
  end
  while #self.flashes > 18 do table.remove(self.flashes, 1) end
  self:Emit("flash", { r = r, c = c, cells = cells, left = self.flashN })
  return true
end

local arm = Dive.Arm
function Dive:Arm(tool)
  if tool == "flash" then
    if self.done then return nil end
    if self.tool == "flash" then self.tool = nil
    elseif (self.flashN or 0) > 0 and self:MapsLeft() > 0 then self.tool = "flash"
    else self:Emit("kitEmpty", { tool = "flash" }); return nil end
    self:Emit("arm", { tool = self.tool })
    return self.tool
  end
  return arm(self, tool)
end
local useKit = Dive.UseKit
function Dive:UseKit(kind, r, c)
  if kind == "sprig" or kind == "flash" then
    if self.done or self.paused or self.intro > 0 or self.geo then return false end
    if kind == "sprig" then return self:RaiseSprig() end
    local ok, why = self:Flash(floor(num(r, -1)), floor(num(c, -1)))
    if why == "none" then self.tool = nil; self:Emit("kitEmpty", { tool = "flash" })
    elseif not ok then self:Emit("noFlash", { why = why }) end
    return ok
  end
  return useKit(self, kind, r, c)
end

-- the Fishing Hook: 1 cast in 40 also brings up a Message in a Bottle (a piece of the water's tier)
local cast = Dive.Cast
if cast then
  function Dive:Cast(r, c)
    local ok, why = cast(self, r, c)
    if ok then
      local rng = newRNG(PG.Hash(self.seed, "bottle", self.hookN or 0))
      if rng:Next() < N.BOTTLE then
        local t = DD.MapTierFor(DD.BiomeIndex(r))
        self.pieces[#self.pieces + 1] = { tier = t.key, source = "hook" }
        self:Emit("bottle", { r = r, c = c, tier = t.key })
      end
    end
    return ok, why
  end
end

local world = Dive.World
function Dive:World(dt)
  if world then world(self, dt) end
  if self.done then return end
  if (self.sprigT or 0) > 0 then self.sprigT = max(0, self.sprigT - dt) end
end

---------------------------------------------------------------- what the dive says about a cell
local describe = Dive.Describe
local SPRIG_LINE = {
  both = "The Dowsing Sprig jerks hard: a cache lies in this row and this column.",
  row = "The Dowsing Sprig twitches: a cache lies somewhere in this row.",
  col = "The Dowsing Sprig twitches: a cache lies somewhere in this column.",
}
function Dive:Describe(r, c)
  if r >= 0 and r < ROWS and c >= 0 and c < W then
    local twitch = (self.sprigT or 0) > 0 and self:SprigAt(r, c)
    if twitch then return SPRIG_LINE[twitch] end
    local def = BLOCKS[self:Cell(r, c)]
    if def and (def.kind == "cache" or def.kind == "chest") and not (self.MobIn and self:MobIn(r, c)) then
      local light = self:LightAt(r, c)
      if light == "dark" then return "Darkness" end
      local rock = BLOCKS[B[DD.BiomeAt(r).rock[1][1]]]
      if light ~= "lit" then return rock.name end
      local left = self:HitsLeft(r, c)
      local hits = string.format("%d %s", left, left == 1 and "hit" or "hits")
      if def.kind == "cache" then
        local t = DD.MAP_TIER_BY_KEY[def.tier]
        return string.format("%s, the treasure of your %s: %s to break the lock.", def.name, t and t.name or "map", hits)
      end
      return string.format("%s: %s to open the lid. Old miners hid candles and Glimmer in these.", def.name, hits)
    end
  end
  return describe(self, r, c)
end

---------------------------------------------------------------- what a dive brings home
local result = Dive.Result
function Dive:Result()
  local res = result(self)
  local caches, pieces = {}, {}
  for i, e in ipairs(self.cachesFound or {}) do caches[i] = { seed = e.seed, tier = e.tier, b = e.b, oil = e.oil, glim = e.glim } end
  for i, p in ipairs(self.pieces or {}) do pieces[i] = { tier = p.tier, source = p.source } end
  res.caches, res.pieces = caches, pieces
  res.cacheGlim, res.chestGlim, res.chests = self.cacheGlim or 0, self.chestGlim or 0, self.chestN or 0
  return res
end

---------------------------------------------------------------- a cache's rewards (design 4.2)
-- a cache's Pouch or what came instead, in words (nil for a chest, which the Treasure Bag shows):
-- "3 Prize Tickets for your Ticket Jar", "10 TapCoins (your Ticket Jar is full for today)", or the
-- Trade Gold paid in place of a Pouch past the account's 5 a week. c: what TCF:DeepdelveOpenCache paid.
function DD.CacheChestText(c)
  if type(c) ~= "table" then return nil end
  if c.chest == "gold" then
    local g = num(c.chestGold, 0)
    if g <= 0 then return nil end
    return string.format("%s Trade Gold in place of a Pouch", TCF.GoldStr and TCF.GoldStr(g) or tostring(floor(g)))
  end
  if c.chest ~= "pouch" then return nil end
  local tickets, coins = floor(num(c.tickets, 0)), floor(num(c.jarCoins, 0))
  if c.tickets == nil and c.jarCoins == nil then return nil end   -- (a Pouch into the Treasure Bag)
  local word = function(n) return string.format("%d Prize %s", n, n == 1 and "Ticket" or "Tickets") end
  if tickets > 0 and coins > 0 then
    return string.format("%s for your Ticket Jar and %d TapCoins (the Jar is now full for today)", word(tickets), coins)
  elseif coins > 0 then
    return string.format("%d TapCoins (your Ticket Jar is full for today)", coins)
  end
  return word(tickets) .. " for your Ticket Jar"
end

-- pays the cache of the cat's map with this seed, once, and takes the map out of the case. e: { seed,
-- oil (the share of the lantern left when the lock broke) }. -> what it paid, or nil (no such map)
function TCF:DeepdelveOpenCache(e)
  if PG.inIdle or type(e) ~= "table" then return nil end
  local st = self:DeepdelveState()
  local m, at = self:DeepdelveMapBySeed(e.seed)
  if not m then return nil end
  table.remove(st.maps, at)
  local t = DD.MAP_TIER_BY_KEY[m.tier]
  local out = { tier = t.key, name = t.name, finds = {} }
  -- Trade Gold in seconds of the cat's own income, outside the day's cap (Renown once, in EarnGold)
  out.gold, out.secs = self:PGPay("dd", t.gold, { uncapped = true })
  -- a Treasure Bag chest, inside the account's weekly chest caps; a chest from a cache never rolls a piece
  out.chest, out.chestGold, out.tickets, out.jarCoins = self:DeepdelveChest(t.chest, DD.CACHE_NAME)
  local cc = self:DeepdelveAccount().cacheChests
  if out.chest == "chest" then cc[t.chest] = (cc[t.chest] or 0) + 1
  elseif out.chest == "pouch" and not self.AddTickets then cc.pouch = (cc.pouch or 0) + 1 end
  -- rare finds of the cat's own family, on top of the day's cap
  local rng = newRNG(PG.Hash(m.seed, "loot"))
  for _ = 1, t.rare do
    local key = DD.RollFind(rng, max(3, m.b))
    local r = self:PGRareGive("dd", key or 2, { uncapped = true, rng = rng })
    if r then out.finds[#out.finds + 1] = r end
  end
  -- Map Fragments (+1 with 30% of the lantern left), TapCoins inside the account's day
  out.frags = t.frags + ((num(e.oil, 0) >= N.CACHE_OIL) and 1 or 0)
  st.frags = st.frags + out.frags
  out.coins = self:PGCoins("dd", t.coins)
  st.stats.caches = st.stats.caches + 1
  if t.key == "pirate" and st.pirate < N.PIRATE_STEPS then
    st.pirate = st.pirate + 1
    out.story = st.pirate
  end
  local bits = {}
  local function goldText(n) return TCF.GoldStr and TCF.GoldStr(n) or tostring(floor(n)) end
  if (out.gold or 0) > 0 then bits[1] = string.format("%s Trade Gold", goldText(out.gold)) end
  bits[#bits + 1] = string.format("%d Map %s", out.frags, out.frags == 1 and "Fragment" or "Fragments")
  if (out.coins or 0) > 0 then bits[#bits + 1] = string.format("%d TapCoins", out.coins) end
  -- what took the chest's place: a Pouch's Prize Tickets (or TapCoins from a full Ticket Jar), or the
  -- Trade Gold paid once the account's Pouches for the week are found
  local chestText = DD.CacheChestText(out)
  if chestText then bits[#bits + 1] = chestText end
  say(self, string.format("your cat broke open a %s with its %s: %s.", DD.CACHE_NAME, t.name, DD.ListText(bits)))
  if out.story then
    local s = DD.PIRATE_STORY[out.story]
    say(self, string.format("the Pirate King's trail, %d of %d: %s. %s %s", out.story, N.PIRATE_STEPS, s[1], s[2], s[3]))
  end
  if self.MarkDirty then self:MarkDirty() end
  return out
end

---------------------------------------------------------------- the Treasure Hunter set and the Pirate King
-- every reward: { key, id, name, slot, how, n (fragments), earned, owned, ready (the item is in the game) }
function TCF:DeepdelveTreasureRewards(class)
  local st = self:DeepdelveState()
  local owned = self.Owned and self:Owned(class or self.tradeClass or (self.db and self.db.class)) or {}
  local out = {}
  for _, r in ipairs(DD.TREASURE_SET) do
    out[#out + 1] = { key = r.key, id = r.id, name = r.name, slot = r.slot, n = r.n, how = string.format("%d Map Fragments", r.n),
                      earned = st.frags >= r.n, owned = owned[r.id] and true or false, ready = TCF.ITEMS and TCF.ITEMS[r.id] ~= nil }
  end
  local p = DD.PIRATE_PARROT
  out[#out + 1] = { key = p.key, id = p.id, name = p.name, slot = p.slot, how = "the Pirate King's trail",
                    earned = st.pirate >= N.PIRATE_STEPS, owned = owned[p.id] and true or false, ready = TCF.ITEMS and TCF.ITEMS[p.id] ~= nil }
  return out
end
-- gives the cat every Treasure Hunter piece it has earned and doesn't own, and the title for the whole
-- Pirate King chain. -> list given
function TCF:DeepdelveTreasureGrant()
  local class = self.tradeClass or self.db.class
  local given = {}
  for _, r in ipairs(self:DeepdelveTreasureRewards(class)) do
    if r.earned and r.ready and not r.owned then
      local it = TCF.ITEMS[r.id]
      if class == self.db.class and not self.tradeQuiet and self.GrantItem then
        self:WithOwner(class, self.GrantItem, it, "Deepdelve")
      else
        self:Owned(class)[r.id] = 1
        if self.NoteItemSource then self:NoteItemSource(r.id, "Deepdelve", nil, nil, class) end
      end
      given[#given + 1] = r
    end
  end
  if self:DeepdelveState().pirate >= N.PIRATE_STEPS and self.EarnTitle then self:EarnTitle(DD.PIRATE_TITLE, self.tradeQuiet) end
  return given
end
-- where a Treasure Hunter piece comes from (CosmeticSets.lua TCF:CosmeticSetLines)
function TCF:DeepdelveSetLines(it)
  if not it then return {} end
  if it.id == DD.PIRATE_PARROT.id then
    return { string.format("Deepdelve: the end of the Pirate King's trail. Dig up %d Bloodsail Caches with Pirate King's Maps, in the Magma Halls or the Molten Core. It also gives the title \"%s\"", N.PIRATE_STEPS, DD.PIRATE_TITLE) }
  end
  for _, r in ipairs(DD.TREASURE_SET) do
    if r.id == it.id then
      local dd = self.db and self:DeepdelvePeek()
      local have = floor(num(dd and dd.frags, 0))
      return { string.format("Deepdelve: %d Map Fragments from Bloodsail Caches (your cat has %d). Treasure maps lead to the caches", r.n, have) }
    end
  end
  return {}
end
-- the cat's treasure so far, for the Maps tab: "Your cat has dug up 3 Bloodsail Caches and opened 7
-- buried miners' chests."
function DD.TreasureStatsLine(st)
  local s = type(st) == "table" and type(st.stats) == "table" and st.stats or {}
  local caches, chests = floor(max(0, num(s.caches, 0))), floor(max(0, num(s.chests, 0)))
  if caches == 0 and chests == 0 then return "Your cat has not dug up a Bloodsail Cache or a buried miner's chest yet." end
  return string.format("Your cat has dug up %s %s and opened %s %s.",
    caches == 0 and "no" or tostring(caches), caches == 1 and "Bloodsail Cache" or "Bloodsail Caches",
    chests == 0 and "no" or tostring(chests), chests == 1 and "buried miner's chest" or "buried miners' chests")
end
-- the next set piece and the fragments it needs (nil once all four are earned)
function TCF:DeepdelveNextTreasure()
  local st = self:DeepdelveState()
  for _, r in ipairs(DD.TREASURE_SET) do if st.frags < r.n then return r, r.n - st.frags end end
  return nil
end

---------------------------------------------------------------- banking: caches, pieces, the set
table.insert(DD.BANK_HOOKS, function(self, st, res, report, recBefore)
  report.caches, report.pieces, report.piecesLost = {}, {}, 0
  -- caches first: a map dug up makes room in the case for a piece found on the same dive
  -- (a cache's Trade Gold and TapCoins join the dive's own on the report's first line; each was paid once)
  for _, e in ipairs(type(res.caches) == "table" and res.caches or {}) do
    local got = self:DeepdelveOpenCache(e)
    if got then
      report.caches[#report.caches + 1] = got
      -- (the Trade Gold paid in place of a Pouch and a full Ticket Jar's TapCoins count too)
      local gold = (got.gold or 0) + (got.chestGold or 0)
      report.cacheGold = (report.cacheGold or 0) + gold
      report.gold = (report.gold or 0) + gold
      report.coins = (report.coins or 0) + (got.coins or 0) + (got.jarCoins or 0)
    end
  end
  for _, p in ipairs(type(res.pieces) == "table" and res.pieces or {}) do
    local m = self:DeepdelveAddMapPiece(p.tier, p.source)
    if m then report.pieces[#report.pieces + 1] = { tier = m.tier, pieces = m.pieces } else report.piecesLost = report.piecesLost + 1 end
  end
  st.stats.chests = st.stats.chests + floor(num(res.chests, 0))
  report.treasure = self:DeepdelveTreasureGrant()
end)

---------------------------------------------------------------- test boosts
local function running() local d = TCF.ddDive; return (d and not d.done) and d or nil end
-- a map of tier t (whole unless pieces says otherwise), pinned when it is whole and a pin is free (no
-- daily limit: a test boost)
local function giveMap(self, t, pieces)
  local st = self:DeepdelveState()
  if #st.maps >= N.MAPS_MAX then return nil end
  local m = newMap(self, st, t)
  m.pieces = pieces or N.MAP_PIECES
  st.maps[#st.maps + 1] = m
  if DD.MapWhole(m) and #self:DeepdelvePinned() < N.MAP_PINS then m.pin = true end
  return m
end
DD.MAP_BOOSTS = {
  { "dd_maps_full", "Maps: a whole map of each open tier, pinned", function(self)
      for _, t in ipairs(DD.MAP_TIERS) do if DD.MapTierOpen(t) then giveMap(self, t) end end
    end, true },
  { "dd_maps_piece", "Maps: one more map piece (today's limit counts)", function(self)
      return self:DeepdelveAddMapPiece(nil, "test") ~= nil
    end },
  { "dd_maps_frags", "Maps: +10 Map Fragments", function(self)
      local st = self:DeepdelveState()
      st.frags = st.frags + 10
      self:DeepdelveTreasureGrant()
    end, true },
  { "dd_maps_pirate", "Maps: the Pirate King's trail one step from the end", function(self)
      local st = self:DeepdelveState()
      st.pirate = max(st.pirate, N.PIRATE_STEPS - 1)
    end },
  { "dd_maps_clear", "Maps: empty the map case, fragments and the trail", function(self)
      local st = self:DeepdelveState()
      st.maps, st.frags, st.pirate = {}, 0, 0
    end },
  { "dd_maps_cache_here", "Dive: a pinned map's cache next to the cat", function(self)
      local d = running()
      if not d then return false end
      local t = DD.MapTierFor(d:Biome())
      local m = giveMap(self, t)
      if not m then return false end
      local r, c = d.cat.r + 1, max(1, d.cat.c)
      d:SetCell(r, c, DD.CACHE_BLOCKS[t.key].id)
      d.maps[#d.maps + 1] = { tier = t.key, seed = m.seed, pieces = m.pieces, b = DD.BiomeIndex(r), r = r, c = c, pc = c,
                              lo = r - 3, hi = r + 3, xc = c, side = (c <= 7) and "left" or "right", placed = true }
      d.wver = d.wver + 1
    end },
  { "dd_maps_chest_here", "Dive: a buried miner's chest next to the cat", function(self)
      local d = running()
      if not d then return false end
      d:SetCell(d.cat.r + 1, max(1, d.cat.c), DD.CHEST_BLOCK.id)
      d.wver = d.wver + 1
    end },
  { "dd_maps_tools", "Maps: 10 potions for Flash Powder, and refill the Sprig and the powder in a dive", function(self)
      local s = self:ProfState()
      local p = DD.FlashPotions()[1]
      if p then s.mats[p[1]] = (s.mats[p[1]] or 0) + 10 end
      local d = running()
      if d then d.sprigN, d.flashN = N.SPRIG_USES, N.FLASH_USES end
    end, true },
}
if TCF.RegisterTestBoost then
  for _, b in ipairs(DD.MAP_BOOSTS) do TCF.RegisterTestBoost("Deepdelve", b[1], b[2], b[3], b[4] and { all = true } or nil) end
end
-- (today's map pieces and the notice board's piece sit in the account's day counters, which the
-- "deepdelve" day reset clears; the cache chests in the weekly chest caps, which its week reset clears)
