-- TapCatForever: the Fargodeep Claim's world (1.9.0). Made from the account's seed in 16 x 16 chunks, the
-- first time a chunk is looked at. A chunk depends only on the seed, its own place and the generator
-- version, so chunks built in any order come out the same, and the same seed always makes the same mine.
-- The generator is frozen: version 1 makes rows 0..305 and nothing it makes may ever change (the save
-- only keeps which cells were dug, MineSave.lua). New layers below row 305 (1.9.1) come as a new chunk
-- version for those rows only, so no tunnel that already exists ever moves.
--   MN.Hash(...)  MN.NewRNG(seed)  MN.CellRoll(seed, r, c, salt)     deterministic dice, no math.random
--   MN.Tops(seed)                  each layer's wavy top row, per column
--   MN.GenChunk(seed, cx, cy, gen) -> { cells = { [0..255] = block id }, rich = { [i] = true } }
--   MN.NewWorld(seed)              w:Base(r, c) -> id, rich   w:LayerAt(r, c)   w:Chunk(cx, cy)
-- The hash and the dice come from the old Deepdelve (tag pre-removal-180, ProfGames.lua's PG.Hash and
-- PG.NewRNG), with a stronger finish so that neighbouring chunks don't start alike.
local ADDON, TCF = ...
local MN = TCF.MINE
local floor, min, max = math.floor, math.min, math.max
local CH = MN.CHUNK
local COL_MIN, COL_MAX, ROW_MAX = MN.COL_MIN, MN.COL_MAX, MN.ROW_MAX
local B, BLOCKS, LAYERS = MN.B, MN.BLOCKS, MN.LAYERS
local AIR, GRASS, BEDROCK, WATER, LAVA, CHEST = 0, B.grass, B.bedrock, B.water, B.lava, B.chest
local NL = #LAYERS

---------------------------------------------------------------- deterministic dice
-- Park-Miller "minimal standard" generator: exact in doubles, no bit library needed
local M31 = 2147483647
local function mix(h)
  h = (h * 16807) % M31
  h = (h + floor(h / 32768) * 7919) % M31
  h = (h * 48271) % M31
  h = (h + floor(h / 65536) * 104729) % M31
  h = (h * 69621) % M31
  return h
end
function MN.Hash(...)
  local h = 5381
  for i = 1, select("#", ...) do
    local v = select(i, ...)
    if type(v) == "number" then
      h = (h * 33 + floor(v) % M31) % M31
    else
      local s = tostring(v)
      for k = 1, #s do h = (h * 33 + s:byte(k)) % M31 end
    end
    h = mix((h * 31 + 17) % M31)
  end
  if h == 0 then h = 1 end
  return h
end
local RNG = {}
RNG.__index = RNG
function MN.NewRNG(seed)
  local s = floor(tonumber(seed) or 1) % M31
  if s <= 0 then s = s + M31 - 1 end
  return setmetatable({ s = s }, RNG)
end
function RNG:Next()
  self.s = (self.s * 16807) % M31
  return (self.s - 1) / (M31 - 1)
end
function RNG:Int(a, b) return a + floor(self:Next() * (b - a + 1)) end
function RNG:Chance(p) return self:Next() < p end
-- one roll in [0, 1) for a cell, fixed by the seed (a block's extra drops: reloading never rerolls)
function MN.CellRoll(seed, r, c, salt)
  return (MN.Hash(seed, r, c, salt) - 1) / (M31 - 1)
end

---------------------------------------------------------------- the layers' lists as block ids
local function ids(list)
  local out = {}
  for _, e in ipairs(list or {}) do out[#out + 1] = { B[e[1]], e[2] } end
  return out
end
for _, L in ipairs(LAYERS) do
  L.rockIds, L.oreIds, L.seamIds, L.gemIds = ids(L.rock), ids(L.ores), ids(L.seams), ids(L.gems)
end
local function weighted(rng, list)
  local total = 0
  for i = 1, #list do total = total + list[i][2] end
  local x = rng:Next() * total
  for i = 1, #list do
    x = x - list[i][2]
    if x < 0 then return list[i][1] end
  end
  return list[#list][1]
end
-- vein sizes: arcane crystal comes in small clusters, seams in short bands, the rest in veins of 3 to 12
local VEIN = { [B.o_arcane] = { 1, 3 }, [B.s_coal] = { 3, 8 }, [B.s_salt] = { 3, 8 }, [B.s_brimstone] = { 3, 8 } }
local VEIN_DEFAULT = { 3, 12 }

---------------------------------------------------------------- wavy layer borders
-- each border is a gentle wave of -2..+2 rows, from points every 8 columns, interpolated
local WAVE = 8
local topsCache = {}
function MN.Tops(seed)
  local t = topsCache[seed]
  if t then return t end
  t = {}
  for i = 2, NL do
    local col, T = {}, LAYERS[i].top
    for c = COL_MIN, COL_MAX do
      local k = floor(c / WAVE)
      local a = MN.Hash(seed, "wave", i, k) % 5 - 2
      local b = MN.Hash(seed, "wave", i, k + 1) % 5 - 2
      local u = c - k * WAVE
      col[c] = T + floor((a * (WAVE - u) + b * u) / WAVE + 0.5)
    end
    t[i] = col
  end
  topsCache[seed] = t
  return t
end
local function layerAt(tops, r, c)
  if c < COL_MIN then c = COL_MIN elseif c > COL_MAX then c = COL_MAX end
  for i = NL, 2, -1 do if r >= tops[i][c] then return i end end
  return 1
end
MN.LayerAtTops = layerAt

---------------------------------------------------------------- one chunk
local function plain(id) local d = BLOCKS[id]; return d and d.kind == "rock" and id ~= GRASS end

-- a vein of id from cell i (a random walk inside the chunk and the layer); the middle cells are rich
local function vein(rng, cells, lay, rich, L, i, id, size, mark)
  local placed, steps = 0, 0
  local lo, hi = floor(size / 4), size - floor(size / 4)
  while placed < size and steps < size * 3 do
    steps = steps + 1
    if lay[i] == L and plain(cells[i]) then
      cells[i] = id
      placed = placed + 1
      if mark and size >= 4 and placed > lo and placed <= hi then rich[i] = true end
    end
    local dir, rr, cc = rng:Int(1, 4), floor(i / CH), i % CH
    if dir == 1 then rr = rr + 1 elseif dir == 2 then rr = rr - 1 elseif dir == 3 then cc = cc + 1 else cc = cc - 1 end
    if rr >= 0 and rr < CH and cc >= 0 and cc < CH then i = rr * CH + cc end
  end
  return placed
end

-- a stamp: the fixed cells (the copper streak, the landmarks) that lie in this chunk
local function stamp(cells, r0, c0, r, c, id)
  if r >= r0 and r < r0 + CH and c >= c0 and c < c0 + CH and r <= ROW_MAX then cells[(r - r0) * CH + (c - c0)] = id end
end

function MN.GenChunk(seed, cx, cy, gen)
  local cells, rich, lay = {}, {}, {}
  local r0, c0 = cy * CH, cx * CH
  local tops = MN.Tops(seed)
  local rng = MN.NewRNG(MN.Hash(seed, "chunk", gen or MN.GEN, cx, cy))
  rng:Next()
  local count = {}
  for L = 1, NL do count[L] = 0 end
  -- 1. rock, with the two layers' rocks mixed over the 3 rows around each wavy border
  for i = 0, CH * CH - 1 do
    local r, c = r0 + floor(i / CH), c0 + i % CH
    local id, L = BEDROCK, NL
    if r <= ROW_MAX and c >= COL_MIN and c <= COL_MAX then
      L = layerAt(tops, r, c)
      if r == 0 then
        id = GRASS
      else
        local use = L
        local d = L > 1 and r - tops[L][c] or -1
        if d == 0 then
          if rng:Next() < 0.5 then use = L - 1 end
        elseif d == 1 then
          if rng:Next() < 0.25 then use = L - 1 end
        elseif L < NL and r == tops[L + 1][c] - 1 then
          if rng:Next() < 0.25 then use = L + 1 end
        end
        id = weighted(rng, LAYERS[use].rockIds)
      end
      count[L] = count[L] + 1
    end
    cells[i], lay[i] = id, L
  end
  -- 2. 0 to 2 small caves (never in the top rows or across the chunk's edge); half are rimmed with
  -- ore, some hold still water or lava in their floor
  local mid = LAYERS[lay[8 * CH + 8]]
  local rlo, rhi = max(r0 + 1, 3), min(r0 + CH - 2, ROW_MAX - 1)
  for _ = 1, rng:Int(mid.caves[1], mid.caves[2]) do
    if rlo <= rhi then
      local r, c = rng:Int(rlo, rhi), rng:Int(c0 + 1, c0 + CH - 2)
      local cave = {}
      for _ = 1, rng:Int(4, 10) do
        local i = (r - r0) * CH + (c - c0)
        if cells[i] ~= AIR and cells[i] ~= BEDROCK then cells[i] = AIR; cave[#cave + 1] = i end
        local dir = rng:Int(1, 4)
        if dir == 1 then r = r + 1 elseif dir == 2 then r = r - 1 elseif dir == 3 then c = c + 1 else c = c - 1 end
        r, c = max(rlo, min(rhi, r)), max(c0 + 1, min(c0 + CH - 2, c))
      end
      if #cave > 0 then
        local L = LAYERS[lay[cave[1]]]
        if rng:Next() < 0.5 and #L.oreIds > 0 then
          local oreId = L.oreIds[1][1]
          for _, i in ipairs(cave) do
            for _, j in ipairs({ i - CH, i + CH, i - 1, i + 1 }) do
              if j >= 0 and j < CH * CH and plain(cells[j]) and lay[j] == L.index and rng:Next() < 0.5 then cells[j] = oreId end
            end
          end
        end
        local x = rng:Next()
        local liquid = (x < L.water and WATER) or (x < L.water + L.lava and LAVA) or nil
        if liquid then
          local floorCells = {}
          -- (a cave across a wavy border: only the floor cells in a layer that has this liquid get it)
          local key = liquid == WATER and "water" or "lava"
          for _, i in ipairs(cave) do
            local below = i + CH
            if below < CH * CH and cells[below] ~= AIR and LAYERS[lay[i]][key] > 0 then floorCells[#floorCells + 1] = i end
          end
          for _, i in ipairs(floorCells) do cells[i] = liquid end
        end
      end
    end
  end
  -- 3. ore veins and seams, then gem pockets, layer by layer (a share of the layer's cells here)
  for L = 1, NL do
    if count[L] > 0 then
      local def = LAYERS[L]
      for pass = 1, 2 do
        for _, o in ipairs(pass == 1 and def.oreIds or def.seamIds) do
          local sz = VEIN[o[1]] or VEIN_DEFAULT
          local avg = (sz[1] + sz[2]) / 2
          local n = floor(o[2] * count[L] / avg + rng:Next())
          local tries = 0
          while n > 0 and tries < 30 do
            tries = tries + 1
            local i = rng:Int(0, CH * CH - 1)
            local size = rng:Int(sz[1], sz[2])
            if lay[i] == L and plain(cells[i]) then
              vein(rng, cells, lay, rich, L, i, o[1], size, pass == 1)
              n = n - 1
            end
          end
        end
      end
      if def.gemRate > 0 and #def.gemIds > 0 then
        local n = floor(def.gemRate * count[L] + rng:Next())
        local tries = 0
        while n > 0 and tries < 20 do
          tries = tries + 1
          local i = rng:Int(0, CH * CH - 1)
          if lay[i] == L and plain(cells[i]) then cells[i] = weighted(rng, def.gemIds); n = n - 1 end
        end
      end
    end
  end
  -- 4. a rare node in about one chunk in six of layers 4 to 7
  if count[4] + count[5] + count[6] + count[7] > 0 and rng:Next() < MN.RARE_CHUNK then
    for _ = 1, 12 do
      local i = rng:Int(0, CH * CH - 1)
      if lay[i] >= 4 and plain(cells[i]) then
        local total = 0
        for _, nd in ipairs(MN.RARE_NODES) do if lay[i] >= nd.from then total = total + MN.RareWeight(nd, lay[i]) end end
        local x, pick = rng:Next() * total, nil
        for _, nd in ipairs(MN.RARE_NODES) do
          if lay[i] >= nd.from then
            pick = nd
            x = x - MN.RareWeight(nd, lay[i])
            if x < 0 then break end
          end
        end
        cells[i] = pick.id
        break
      end
    end
  end
  -- 5. a lump of bedrock now and then in the deep layers (scenery, never dug)
  if count[5] + count[6] + count[7] > 0 and rng:Next() < 0.12 then
    local rr, cc = rng:Int(1, CH - 3), rng:Int(1, CH - 3)
    for dr = 0, 1 do
      for dc = 0, 1 do
        local i = (rr + dr) * CH + cc + dc
        if lay[i] >= 5 and plain(cells[i]) then cells[i] = BEDROCK end
      end
    end
  end
  -- 6. the fixed places: the copper streak under the mouth, then the landmarks
  for _, s in ipairs(MN.STREAK) do
    stamp(cells, r0, c0, s[1], s[2], B.o_copper)
    if s[3] and s[1] >= r0 and s[1] < r0 + CH and s[2] >= c0 and s[2] < c0 + CH then rich[(s[1] - r0) * CH + (s[2] - c0)] = true end
  end
  for _, lm in ipairs(MN.LANDMARKS) do
    if lm.r + lm.h + 1 >= r0 and lm.r - 1 < r0 + CH and lm.c + lm.w + 1 >= c0 and lm.c - 1 < c0 + CH then
      for dr = 0, lm.h - 1 do
        for dc = 0, lm.w - 1 do
          stamp(cells, r0, c0, lm.r + dr, lm.c + dc, AIR)
          if lm.r + dr >= r0 and lm.r + dr < r0 + CH and lm.c + dc >= c0 and lm.c + dc < c0 + CH then
            rich[(lm.r + dr - r0) * CH + (lm.c + dc - c0)] = nil
          end
        end
      end
      for _, w in ipairs(lm.water or {}) do stamp(cells, r0, c0, lm.r + w[1], lm.c + w[2], WATER) end
      for _, w in ipairs(lm.lava or {}) do stamp(cells, r0, c0, lm.r + w[1], lm.c + w[2], LAVA) end
      for _, w in ipairs(lm.wall or {}) do stamp(cells, r0, c0, lm.r + w[1], lm.c + w[2], BEDROCK) end
      stamp(cells, r0, c0, lm.r + lm.chest[1], lm.c + lm.chest[2], CHEST)
    end
  end
  return { cells = cells, rich = rich }
end

-- the landmark whose chest is at (r, c), if any
function MN.ChestAt(r, c)
  for _, lm in ipairs(MN.LANDMARKS) do
    if lm.r + lm.chest[1] == r and lm.c + lm.chest[2] == c then return lm end
  end
end
-- the landmark whose room holds (r, c), if any
function MN.LandmarkAt(r, c)
  for _, lm in ipairs(MN.LANDMARKS) do
    if r >= lm.r and r < lm.r + lm.h and c >= lm.c and c < lm.c + lm.w then return lm end
  end
end

---------------------------------------------------------------- the world (generated cells, cached)
local World = {}
World.__index = World
MN.World = World
function MN.NewWorld(seed, gen)
  return setmetatable({ seed = seed, gen = gen or MN.GEN, tops = MN.Tops(seed), chunks = {}, n = 0 }, World)
end
-- (v2) the chunks are cached by MN.ChunkKey, any chunk at all: outside the 1.9.0 box generator version 1
-- makes bedrock (and never touches its dice there, so the box comes out as it always did). Past
-- MN.WORLD_CACHE_MAX chunks the cache starts again (a chunk builds in about 0.16 ms and comes out the same
-- every time), so a long walk sideways never holds every chunk it passed
MN.WORLD_CACHE_MAX = 512
function World:Chunk(cx, cy)
  local k = cy * 131072 + (cx + 65536)
  local ch = self.chunks[k]
  if not ch then
    if self.n >= MN.WORLD_CACHE_MAX then self.chunks, self.n = {}, 0 end
    ch = MN.GenChunk(self.seed, cx, cy, self.gen)
    self.chunks[k] = ch
    self.n = self.n + 1
  end
  return ch
end
-- the generated block at (r, c) (nothing dug), and whether it is the rich middle of a vein. No column or
-- row bound: the generator decides what lies anywhere under the sky.
function World:Base(r, c)
  if r < 0 then return AIR, false end
  local cx, cy = floor(c / CH), floor(r / CH)
  local ch = self:Chunk(cx, cy)
  local i = (r - cy * CH) * CH + (c - cx * CH)
  return ch.cells[i], ch.rich[i] == true
end
-- the layer (r, c) lies in, with the wavy borders
function World:LayerAt(r, c)
  if r < 0 then return 1 end
  return layerAt(self.tops, r, c)
end
