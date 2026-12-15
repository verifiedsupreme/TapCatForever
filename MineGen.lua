-- TapCatForever: the Fargodeep Claim's world (1.9.0). Made from the account's seed in 16 x 16 chunks, the
-- first time a chunk is looked at. A chunk depends only on the seed, its own place and the generator
-- version, so chunks built in any order come out the same, and the same seed always makes the same mine.
-- The generator is frozen: nothing it makes may ever change (the save only keeps which cells were dug,
-- MineSave.lua). (v2, step 4) Version 1 makes the 1.9.0 box's chunks (re-frozen once, before the mine shipped,
-- with the Magma Halls in the layer list: rows 0 to 303 came out exactly as before), version 2 every other
-- chunk, at any column and down to the Molten Core's bottom (row 405), with the same recipe.
--   MN.Hash(...)  MN.NewRNG(seed)  MN.CellRoll(seed, r, c, salt)     deterministic dice, no math.random
--   MN.Top(seed, L, c)             layer L's wavy top row at column c (MN.Tops(seed)[L][c], the old table form)
--   MN.GenChunk(seed, cx, cy[, gen[, out[, raw]]]) -> { cells = { [0..255] = block id }, rich = { [i] = true } }
--   MN.NewWorld(seed[, gen[, raw]]) w:Base(r, c) -> id, rich   w:LayerAt(r, c)   w:Chunk(cx, cy)   w:Top(L, c)
-- (1.9.1) After the frozen recipe one last step dries the water outside the Flooded Deadmines (MN.Dry): open air
-- for open water, so no tunnel moves. raw leaves it out (the tests digest the recipe itself).
--   MN.SideLandmark(L, band)       a layer's room and chest in a band of 512 columns past the 1.9.0 box
-- The hash and the dice come from the old Deepdelve (tag pre-removal-180, ProfGames.lua's PG.Hash and
-- PG.NewRNG), with a stronger finish so that neighbouring chunks don't start alike.
local ADDON, TCF = ...
local MN = TCF.MINE
local floor, min, max = math.floor, math.min, math.max
local CH = MN.CHUNK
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
-- (v2, step 5) a Deep's table gets its lists when MN.Layer builds it
function MN.LayerIds(L) L.rockIds, L.oreIds, L.seamIds, L.gemIds = ids(L.rock), ids(L.ores), ids(L.seams), ids(L.gems) end
for _, L in ipairs(LAYERS) do MN.LayerIds(L) end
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
-- each border is a gentle wave of -2..+2 rows (a waveDown layer, the Magma Halls: 0..+4, so it never reaches up
-- into the 1.9.0 world's last rows), from points every 8 columns, interpolated. (v2, step 4) A pure function
-- of the seed, the layer and the column, worked out on demand for any column and cached 64 columns at a time
-- (MN.TOPS_BLOCK; the cache starts again past MN.TOPS_CACHE_MAX blocks). The same values as 1.9.0 inside the box.
local WAVE = 8
local TB = 64
MN.TOPS_BLOCK, MN.TOPS_CACHE_MAX = TB, 4096
local topsCache, topsN = {}, 0      -- [seed][layer][block] = { [0..63] = top row }
local function topsBlock(seed, L, b)
  local s = topsCache[seed]
  local t = s and s[L]
  local blk = t and t[b]
  if blk then return blk end
  if topsN >= MN.TOPS_CACHE_MAX then topsCache, topsN, s, t = {}, 0, nil, nil end
  if not s then s = {}; topsCache[seed] = s end
  if not t then t = {}; s[L] = t end
  blk = {}
  local lay = MN.Layer(L)
  local T, down = lay.top, lay.waveDown
  local c0 = b * TB
  local k0 = floor(c0 / WAVE)
  local a = MN.Hash(seed, "wave", L, k0) % 5
  for g = 0, TB / WAVE - 1 do
    local b2 = MN.Hash(seed, "wave", L, k0 + g + 1) % 5
    local wa, wb = a, b2
    if not down then wa, wb = a - 2, b2 - 2 end
    for u = 0, WAVE - 1 do blk[g * WAVE + u] = T + floor((wa * (WAVE - u) + wb * u) / WAVE + 0.5) end
    a = b2
  end
  t[b] = blk
  topsN = topsN + 1
  return blk
end
-- (the tests) how many blocks of 64 columns the borders' cache holds
function MN.TopsCached() return topsN end
-- layer L's top row at column c (L >= 2)
function MN.Top(seed, L, c)
  local b = floor(c / TB)
  return topsBlock(seed, L, b)[c - b * TB]
end
-- (1.9.0's table form, still read by the test boosts and the tests) tops[L][c]: each layer's table works the
-- row out on demand from MN.Top and keeps nothing, so it never grows
local topsProxy = {}
function MN.Tops(seed)
  local t = topsProxy[seed]
  if t then return t end
  t = {}
  for i = 2, NL do
    local L = i
    t[i] = setmetatable({}, { __index = function(_, c) if type(c) == "number" then return MN.Top(seed, L, c) end end })
  end
  -- (v2, step 5) a Deep's on demand (kept, like the named ones: a few small tables)
  setmetatable(t, { __index = function(tt, L)
    if type(L) ~= "number" or L < 2 or not MN.Layer(L) then return nil end
    local p = setmetatable({}, { __index = function(_, c) if type(c) == "number" then return MN.Top(seed, L, c) end end })
    rawset(tt, L, p)
    return p
  end })
  topsProxy[seed] = t
  return t
end
-- (v2, step 4) the layer of (r, c) with the wavy borders: the layer the row is in, then one up or down when
-- the cell lies on the other side of a border's wave. No column clamp; under the last layer, the last layer.
local ROW_LAYER = MN.ROW_LAYER
local DEEP_TOP = MN.DEEP_TOP
local function layerAt(seed, r, c)
  if r < 0 then return 1 end
  local L = ROW_LAYER[r]
  if not L then
    -- (v2, step 5) the Deeps: the same two checks, any depth (Deep 1's top only dips, so it never reaches row 405)
    L = MN.LayerOfRow(r)
    local lay = MN.Layer(L)
    if r - lay.top < 5 and r < MN.Top(seed, L, c) then return L - 1 end
    local nb = MN.Layer(L + 1)
    if nb and nb.top - r <= 2 and r >= MN.Top(seed, L + 1, c) then return L + 1 end
    return L
  end
  if L > 1 and r - LAYERS[L].top < 5 and r < MN.Top(seed, L, c) then return L - 1 end
  if L < NL and LAYERS[L + 1].top - r <= 2 and r >= MN.Top(seed, L + 1, c) then return L + 1 end
  return L
end
MN.LayerAtSeed = layerAt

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
  if r >= r0 and r < r0 + CH and c >= c0 and c < c0 + CH then cells[(r - r0) * CH + (c - c0)] = id end
end
local function stampRoom(cells, rich, r0, c0, lm)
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

-- (v2, step 4) the scratch tables one chunk is made in (reused: making a chunk leaves no garbage but the chunk)
local LAY, COUNT, TOPB, CAVE, FLOORC = {}, {}, {}, {}, {}
local MADE_ROW_MAX = MN.MADE_ROW_MAX
local SIDE_BAND = MN.SIDE_BAND

-- chunk (cx, cy) of the world of seed: { cells = { [0..255] = block id }, rich = { [i] = true } }. gen: the
-- generator version (nil: the one that makes this chunk, MN.ChunkGen). out: a chunk table to fill again (its
-- cells and rich are reused), or nil for a new one. Version 1 (the 1.9.0 box) and version 2 (everywhere else)
-- share this recipe; version 2 rolls its own dice (the version is in the chunk's hash) and leaves out what
-- belongs to the 1.9.0 world alone: the rare profession nodes (proposal 5.3; build step 7 puts a Journal curio
-- in such a spot). (v2, step 5) The rows under the named layers (the Deeps, from row 406) are made by a pass of
-- their own (genDeep, with its own dice), after the named rows of the same chunk, so the named rows came out
-- exactly as before the Deeps.
-- (1.9.1) raw: the frozen recipe as it is (the digest tests); otherwise the water dries (MN.Dry, below).
local genDeep
local dry
function MN.GenChunk(seed, cx, cy, gen, out, raw)
  gen = gen or MN.ChunkGen(cx, cy)
  local ch = out or { cells = {}, rich = {} }
  local cells, rich, lay = ch.cells, ch.rich, LAY
  for k in pairs(rich) do rich[k] = nil end
  local r0, c0 = cy * CH, cx * CH
  if r0 > MADE_ROW_MAX then
    genDeep(seed, cx, cy, gen, cells, rich)
    if not raw then dry(seed, r0, c0, cells) end
    return ch
  end
  local rng = MN.NewRNG(MN.Hash(seed, "chunk", gen, cx, cy))
  rng:Next()
  local count = COUNT
  for L = 1, NL do count[L] = 0 end
  -- the chunk's columns lie in one block of the wavy borders' cache (64 is a multiple of 16)
  local tb = floor(c0 / TB)
  local cb = c0 - tb * TB
  for L = 2, NL do TOPB[L] = topsBlock(seed, L, tb) end
  -- 1. rock, with the two layers' rocks mixed over the 3 rows around each wavy border
  for i = 0, CH * CH - 1 do
    local r, u = r0 + floor(i / CH), cb + i % CH
    local id, L = BEDROCK, NL
    if r <= MADE_ROW_MAX then
      L = ROW_LAYER[r]
      if L > 1 and r - LAYERS[L].top < 5 and r < TOPB[L][u] then L = L - 1
      elseif L < NL and LAYERS[L + 1].top - r <= 2 and r >= TOPB[L + 1][u] then L = L + 1 end
      if r == 0 then
        id = GRASS
      else
        local use = L
        local d = L > 1 and r - TOPB[L][u] or -1
        if d == 0 then
          if rng:Next() < 0.5 then use = L - 1 end
        elseif d == 1 then
          if rng:Next() < 0.25 then use = L - 1 end
        elseif L < NL and r == TOPB[L + 1][u] - 1 then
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
  local rlo, rhi = max(r0 + 1, 3), min(r0 + CH - 2, MADE_ROW_MAX - 1)
  for _ = 1, rng:Int(mid.caves[1], mid.caves[2]) do
    if rlo <= rhi then
      local r, c = rng:Int(rlo, rhi), rng:Int(c0 + 1, c0 + CH - 2)
      local cave, nc = CAVE, 0
      for _ = 1, rng:Int(4, 10) do
        local i = (r - r0) * CH + (c - c0)
        if cells[i] ~= AIR and cells[i] ~= BEDROCK then cells[i] = AIR; nc = nc + 1; cave[nc] = i end
        local dir = rng:Int(1, 4)
        if dir == 1 then r = r + 1 elseif dir == 2 then r = r - 1 elseif dir == 3 then c = c + 1 else c = c - 1 end
        r, c = max(rlo, min(rhi, r)), max(c0 + 1, min(c0 + CH - 2, c))
      end
      if nc > 0 then
        local L = LAYERS[lay[cave[1]]]
        if rng:Next() < 0.5 and #L.oreIds > 0 then
          local oreId = L.oreIds[1][1]
          for k = 1, nc do
            local i = cave[k]
            for d = 1, 4 do
              local j = (d == 1 and i - CH) or (d == 2 and i + CH) or (d == 3 and i - 1) or i + 1
              if j >= 0 and j < CH * CH and plain(cells[j]) and lay[j] == L.index and rng:Next() < 0.5 then cells[j] = oreId end
            end
          end
        end
        local x = rng:Next()
        local liquid = (x < L.water and WATER) or (x < L.water + L.lava and LAVA) or nil
        if liquid then
          -- (a cave across a wavy border: only the floor cells in a layer that has this liquid get it)
          local key = liquid == WATER and "water" or "lava"
          local nf = 0
          for k = 1, nc do
            local i = cave[k]
            local below = i + CH
            if below < CH * CH and cells[below] ~= AIR and LAYERS[lay[i]][key] > 0 then nf = nf + 1; FLOORC[nf] = i end
          end
          for k = 1, nf do cells[FLOORC[k]] = liquid end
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
  -- 4. a rare node in about one chunk in six of layers 4 to 7, in the 1.9.0 box only (proposal 5.3: the rare-find
  -- supply stays as tuned). Generator 2 leaves the spot as rock (build step 7: a Journal curio goes there)
  if gen == 1 and count[4] + count[5] + count[6] + count[7] > 0 and rng:Next() < MN.RARE_CHUNK then
    for _ = 1, 12 do
      local i = rng:Int(0, CH * CH - 1)
      if lay[i] >= 4 and lay[i] <= 7 and plain(cells[i]) then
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
  local deep = 0
  for L = 5, NL do deep = deep + count[L] end
  if deep > 0 and rng:Next() < 0.12 then
    local rr, cc = rng:Int(1, CH - 3), rng:Int(1, CH - 3)
    for dr = 0, 1 do
      for dc = 0, 1 do
        local i = (rr + dr) * CH + cc + dc
        if lay[i] >= 5 and plain(cells[i]) then cells[i] = BEDROCK end
      end
    end
  end
  -- 6. the fixed places: the copper streak under the mouth, the landmarks, then (v2, step 4) the sideways
  -- landmark of each layer this chunk's rows reach, in its band of MN.SIDE_BAND columns
  for _, s in ipairs(MN.STREAK) do
    stamp(cells, r0, c0, s[1], s[2], B.o_copper)
    if s[3] and s[1] >= r0 and s[1] < r0 + CH and s[2] >= c0 and s[2] < c0 + CH then rich[(s[1] - r0) * CH + (s[2] - c0)] = true end
  end
  for _, lm in ipairs(MN.LANDMARKS) do stampRoom(cells, rich, r0, c0, lm) end
  local band = floor(c0 / SIDE_BAND)
  if band ~= -1 and band ~= 0 then
    local La, Lb = MN.LayerOfRow(max(0, r0 - 1)), min(NL, MN.LayerOfRow(r0 + CH))
    for L = La, Lb do
      local lm = MN.SideLandmark(L, band)
      if lm then stampRoom(cells, rich, r0, c0, lm) end
    end
  end
  -- (v2, step 5) the chunk across the Molten Core's bottom (rows 400 to 415): its Deep rows
  if r0 + CH - 1 > MADE_ROW_MAX then genDeep(seed, cx, cy, gen, cells, rich) end
  if not raw then dry(seed, r0, c0, cells) end
  return ch
end
-- (1.9.1) Water only in the Flooded Deadmines (the developer: "it doesnt make sense to have water in the mine"). The
-- recipe above stays frozen (its dice, its tables, the layers' water shares that the lava's share is counted after),
-- and this last step turns the still water outside a layer with wet = true into open air. Water and open air
-- are both open, can't be dug and count as dug in a save (MineSave.lua), so no tunnel moves and a 1.9.0 save loads
-- the same: a cave floor that held water outside the Deadmines is a dry floor now (lamps, ladders and the rest may
-- go there, and the cat walks through it as before). The Deadmines keep their pools and the Defias hull its water.
-- A pool dries or stays whole: its water cells, touching (corners too), dry together when any of them is outside the
-- Deadmines, so a pool across a wavy border never ends in a block of water beside empty air (the recipe's caves never
-- reach a chunk's edge, so a chunk holds its pools whole).
local WET = {}
for i, L in ipairs(LAYERS) do WET[i] = L.wet == true end
local POOL, SEENW, seenMark = {}, {}, 0
dry = function(seed, r0, c0, cells)
  seenMark = seenMark + 1
  local mark = seenMark
  for i0 = 0, CH * CH - 1 do
    if cells[i0] == WATER and SEENW[i0] ~= mark then
      -- the pool: every water cell reached from this one (POOL is a stack that ends as the pool's list)
      SEENW[i0] = mark
      POOL[1] = i0
      local n, k, keep = 1, 1, true
      while k <= n do
        local i = POOL[k]
        k = k + 1
        if keep and not WET[layerAt(seed, r0 + floor(i / CH), c0 + i % CH)] then keep = false end
        local u = i % CH
        for dr = -CH, CH, CH do
          for du = -1, 1 do
            local j = i + dr + du
            if j >= 0 and j < CH * CH and u + du >= 0 and u + du < CH and cells[j] == WATER and SEENW[j] ~= mark then
              SEENW[j] = mark
              n = n + 1
              POOL[n] = j
            end
          end
        end
      end
      if not keep then
        for q = 1, n do cells[POOL[q]] = AIR end
      end
    end
  end
end
MN.Dry = dry

---------------------------------------------------------------- (v2, step 5) the Deeps' rows of a chunk
-- The same recipe as the named layers (rock with the borders' mixed rows, 0 to 2 caves, veins and seams, gem
-- pockets, a bedrock lump now and then, the landmarks), for the chunk's rows from row 406 down, with the layers
-- from MN.Layer (relative to the chunk's first, so the scratch tables never grow) and dice of its own.
local DLAY, DCOUNT, DTOPB, DLAYT = {}, {}, {}, {}
genDeep = function(seed, cx, cy, gen, cells, rich)
  local r0, c0 = cy * CH, cx * CH
  local i0 = max(0, DEEP_TOP - r0) * CH
  local rng = MN.NewRNG(MN.Hash(seed, "deep", gen, cx, cy))
  rng:Next()
  local tb = floor(c0 / TB)
  local cb = c0 - tb * TB
  -- the layers the pass can touch: the one over its first row's, down to the one under its last row's
  local first = MN.LayerOfRow(r0 + i0 / CH) - 1
  -- (the last Deep a key can name has no layer under it: a save's row clamped to MN.KEY_ROW_MAX lands there)
  local last = min(NL + MN.DEEP_LAST, MN.LayerOfRow(r0 + CH - 1) + 1)
  local base = first - 1
  local nL = last - base
  for j = 1, nL do
    local L = base + j
    DLAYT[j], DCOUNT[j], DTOPB[j] = MN.Layer(L), 0, topsBlock(seed, L, tb)
  end
  for i = 0, i0 - 1 do DLAY[i] = 0 end
  -- 1. rock, with the two layers' rocks mixed over the 3 rows around each wavy border
  for i = i0, CH * CH - 1 do
    local r, u = r0 + floor(i / CH), cb + i % CH
    local j = MN.LayerOfRow(r) - base
    if r - DLAYT[j].top < 5 and r < DTOPB[j][u] then j = j - 1
    elseif j < nL and DLAYT[j + 1].top - r <= 2 and r >= DTOPB[j + 1][u] then j = j + 1 end
    local use = j
    local d = r - DTOPB[j][u]
    if d == 0 then
      if rng:Next() < 0.5 then use = j - 1 end
    elseif d == 1 then
      if rng:Next() < 0.25 then use = j - 1 end
    elseif j < nL and r == DTOPB[j + 1][u] - 1 then
      if rng:Next() < 0.25 then use = j + 1 end
    end
    cells[i], DLAY[i] = weighted(rng, DLAYT[use].rockIds), j
    DCOUNT[j] = DCOUNT[j] + 1
  end
  -- 2. 0 to 2 small caves (inside the pass's rows, never across the chunk's edge)
  local mj = DLAY[8 * CH + 8]
  if mj == 0 then mj = DLAY[CH * CH - 1] end
  local mid = DLAYT[mj]
  local rlo, rhi = max(r0 + 1, DEEP_TOP), r0 + CH - 2
  for _ = 1, rng:Int(mid.caves[1], mid.caves[2]) do
    if rlo <= rhi then
      local r, c = rng:Int(rlo, rhi), rng:Int(c0 + 1, c0 + CH - 2)
      local cave, nc = CAVE, 0
      for _ = 1, rng:Int(4, 10) do
        local i = (r - r0) * CH + (c - c0)
        if cells[i] ~= AIR and cells[i] ~= BEDROCK then cells[i] = AIR; nc = nc + 1; cave[nc] = i end
        local dir = rng:Int(1, 4)
        if dir == 1 then r = r + 1 elseif dir == 2 then r = r - 1 elseif dir == 3 then c = c + 1 else c = c - 1 end
        r, c = max(rlo, min(rhi, r)), max(c0 + 1, min(c0 + CH - 2, c))
      end
      if nc > 0 then
        local cj = DLAY[cave[1]]
        local L = DLAYT[cj]
        if rng:Next() < 0.5 and #L.oreIds > 0 then
          local oreId = L.oreIds[1][1]
          for k = 1, nc do
            local i = cave[k]
            for d = 1, 4 do
              local j = (d == 1 and i - CH) or (d == 2 and i + CH) or (d == 3 and i - 1) or i + 1
              if j >= 0 and j < CH * CH and DLAY[j] == cj and plain(cells[j]) and rng:Next() < 0.5 then cells[j] = oreId end
            end
          end
        end
        local x = rng:Next()
        local liquid = (x < L.water and WATER) or (x < L.water + L.lava and LAVA) or nil
        if liquid then
          local key = liquid == WATER and "water" or "lava"
          local nf = 0
          for k = 1, nc do
            local i = cave[k]
            local below = i + CH
            if below < CH * CH and cells[below] ~= AIR and DLAYT[DLAY[i]][key] > 0 then nf = nf + 1; FLOORC[nf] = i end
          end
          for k = 1, nf do cells[FLOORC[k]] = liquid end
        end
      end
    end
  end
  -- 3. ore veins and seams, then gem pockets, layer by layer
  for j = 1, nL do
    if DCOUNT[j] > 0 then
      local def = DLAYT[j]
      for pass = 1, 2 do
        for _, o in ipairs(pass == 1 and def.oreIds or def.seamIds) do
          local sz = VEIN[o[1]] or VEIN_DEFAULT
          local avg = (sz[1] + sz[2]) / 2
          local n = floor(o[2] * DCOUNT[j] / avg + rng:Next())
          local tries = 0
          while n > 0 and tries < 30 do
            tries = tries + 1
            local i = rng:Int(i0, CH * CH - 1)
            local size = rng:Int(sz[1], sz[2])
            if DLAY[i] == j and plain(cells[i]) then
              vein(rng, cells, DLAY, rich, j, i, o[1], size, pass == 1)
              n = n - 1
            end
          end
        end
      end
      if def.gemRate > 0 and #def.gemIds > 0 then
        local n = floor(def.gemRate * DCOUNT[j] + rng:Next())
        local tries = 0
        while n > 0 and tries < 20 do
          tries = tries + 1
          local i = rng:Int(i0, CH * CH - 1)
          if DLAY[i] == j and plain(cells[i]) then cells[i] = weighted(rng, def.gemIds); n = n - 1 end
        end
      end
    end
  end
  -- 4. a lump of bedrock now and then (scenery, never dug)
  if rng:Next() < 0.12 then
    local rr, cc = rng:Int(max(1, i0 / CH), CH - 3), rng:Int(1, CH - 3)
    for dr = 0, 1 do
      for dc = 0, 1 do
        local i = (rr + dr) * CH + cc + dc
        if DLAY[i] ~= 0 and plain(cells[i]) then cells[i] = BEDROCK end
      end
    end
  end
  -- 5. each Deep's landmark room, and the sideways landmarks past the 1.9.0 box's columns
  local band = floor(c0 / SIDE_BAND)
  for j = 1, nL do
    local L = base + j
    if L > NL then
      local lm = MN.DeepLandmark(L)
      if lm then stampRoom(cells, rich, r0, c0, lm) end
      if band ~= -1 and band ~= 0 then
        lm = MN.SideLandmark(L, band)
        if lm and lm.r >= DEEP_TOP then stampRoom(cells, rich, r0, c0, lm) end
      end
    end
  end
end

---------------------------------------------------------------- (v2, step 4) sideways landmarks (proposal 4.1)
-- one room with a chest per layer in every band of MN.SIDE_BAND columns past the 1.9.0 box, the same on every
-- account (made from the layer and the band, not the seed). Its content comes from MN.SIDE_CONTENT[layer key]
-- when that hook has any (build step 7); until then it is an old miners' camp with the layer's own goods.
local sideCache, sideN = {}, 0
MN.SIDE_CACHE_MAX = 4096
function MN.SideLandmark(L, band)
  if band == -1 or band == 0 then return nil end
  local lay = MN.Layer(L)
  if not lay then return nil end
  local key = L * 8192 + band + 4096
  local lm = sideCache[key]
  if lm then return lm end
  if sideN >= MN.SIDE_CACHE_MAX then sideCache, sideN = {}, 0 end
  local h = MN.Hash("side", L, band)
  -- (v2, step 7) the Claim Journal's three kinds a place (MineJournal.lua): a Deep takes its theme's
  local list = MN.SIDE_CONTENT[lay.key] or (lay.theme and MN.SIDE_CONTENT["theme" .. lay.theme])
  local tpl = type(list) == "table" and #list > 0 and list[h % #list + 1] or nil
  local w = tpl and tpl.w or (10 + h % 5)
  local hh = tpl and tpl.h or 3
  -- inside its layer whatever the wavy borders do (a waveDown top dips up to 4 rows)
  local lo = lay.top + (lay.waveDown and 6 or 3)
  local hi = lay.bottom - 3 - hh
  local r = lo + floor(h / 7) % max(1, hi - lo + 1)
  local c = band * SIDE_BAND + 32 + floor(h / 101) % (SIDE_BAND - 64 - w)
  local gem = lay.gemMat or (lay.gems[1] and BLOCKS[B[lay.gems[1][1]]].drop[1])
  local ore = lay.oreMat or (lay.ores[1] and BLOCKS[B[lay.ores[1][1]]].drop[1])
  lm = {
    layer = L, band = band, side = true, key = "side:" .. L .. ":" .. band,
    name = tpl and tpl.name or "Old miners' camp", at = tpl and tpl.at or "in an old miners' camp",
    r = r, c = c, w = w, h = hh, chest = { hh - 1, w - 2 }, blueprint = tpl and tpl.blueprint, lore = tpl and tpl.lore,
    loot = tpl and tpl.loot or { { ore, 15 }, { lay.stone, 30 }, gem and { gem, 1 } or nil },
  }
  sideCache[key] = lm
  sideN = sideN + 1
  return lm
end
-- the sideways landmark a key names ("side:L:band"), or nil
function MN.SideLandmarkByKey(key)
  if type(key) ~= "string" then return nil end
  local L, band = key:match("^side:(%d+):(%-?%d+)$")
  if not L then return nil end
  return MN.SideLandmark(tonumber(L), tonumber(band))
end
-- any landmark by its key (the fixed ones, then the sideways ones, then (v2, step 5) a Deep's: "deep:k")
function MN.LandmarkByKey(key)
  local lm = MN.LANDMARK_BY_KEY[key] or MN.SideLandmarkByKey(key)
  if lm then return lm end
  local k = type(key) == "string" and tonumber(key:match("^deep:(%d+)$"))
  return k and MN.DeepLandmark(MN.NAMED + k) or nil
end
-- the sideways landmark that could hold row r of column c
local function sideAt(r, c)
  if r < 0 then return nil end
  return MN.SideLandmark(MN.LayerOfRow(r), floor(c / SIDE_BAND))
end

---------------------------------------------------------------- (v2, step 5) each Deep's landmark room
-- one room with a chest in every Deep (proposal 2.1), in its middle rows near the mouth's columns, the same on every
-- account (made from the Deep, not the seed): the theme's room (an obsidian shrine, a crystal grotto, a sealed
-- vault, an earthen hearth, a rift altar) with a handful of that Deep's own goods
local deepLm, deepLmN = {}, 0
function MN.DeepLandmark(L)
  -- (a remembered room first, without asking for the layer: the Map looks at many Deeps a frame)
  local lm = type(L) == "number" and deepLm[L - MN.NAMED]
  if lm then return lm end
  local lay = MN.Layer(L)
  if not (lay and lay.deep) then return nil end
  local k = lay.deep
  lm = deepLm[k]
  if lm then return lm end
  if deepLmN >= 1024 then deepLm, deepLmN = {}, 0 end
  local T = MN.DEEP_THEMES[lay.theme]
  local h = MN.Hash("deeplm", k)
  local w, hh = 12, 4
  lm = {
    layer = L, deep = k, key = "deep:" .. k, name = T.lm[1], at = T.lm[2],
    r = lay.top + 8 + h % (MN.DEEP_ROWS - 20), c = -160 + floor(h / 7) % 320, w = w, h = hh, chest = { hh - 1, w - 2 },
    loot = { { lay.oreMat, 25 }, { lay.stone, 50 }, { lay.gemMat, 1 } },
  }
  deepLm[k] = lm
  deepLmN = deepLmN + 1
  return lm
end
local function deepAt(r)
  if r < DEEP_TOP then return nil end
  return MN.DeepLandmark(MN.LayerOfRow(r))
end

-- the landmark whose chest is at (r, c), if any
function MN.ChestAt(r, c)
  for _, lm in ipairs(MN.LANDMARKS) do
    if lm.r + lm.chest[1] == r and lm.c + lm.chest[2] == c then return lm end
  end
  local lm = sideAt(r, c)
  if lm and lm.r + lm.chest[1] == r and lm.c + lm.chest[2] == c then return lm end
  lm = deepAt(r)
  if lm and lm.r + lm.chest[1] == r and lm.c + lm.chest[2] == c then return lm end
end
-- the landmark whose room holds (r, c), if any
function MN.LandmarkAt(r, c)
  for _, lm in ipairs(MN.LANDMARKS) do
    if r >= lm.r and r < lm.r + lm.h and c >= lm.c and c < lm.c + lm.w then return lm end
  end
  local lm = sideAt(r, c)
  if lm and r >= lm.r and r < lm.r + lm.h and c >= lm.c and c < lm.c + lm.w then return lm end
  lm = deepAt(r)
  if lm and r >= lm.r and r < lm.r + lm.h and c >= lm.c and c < lm.c + lm.w then return lm end
end

---------------------------------------------------------------- the world (generated cells, cached)
local World = {}
World.__index = World
MN.World = World
-- (v2, step 4) the chunks are cached in an LRU of MN.WORLD_CACHE_MAX chunks (a chunk builds in about 0.16 ms
-- and always comes out the same): the chunk used longest ago goes first, and its tables are filled again for
-- the new one, so a long walk sideways never holds every chunk it passed and makes no garbage. A chunk table
-- from w:Chunk is good until 511 other chunks have been asked for.
MN.WORLD_CACHE_MAX = 512
-- (1.9.1) raw: a world of the frozen recipe as it is, with its water everywhere (the digest tests)
function MN.NewWorld(seed, gen, raw)
  return setmetatable({ seed = seed, gen = MN.GEN, tops = MN.Tops(seed), chunks = {}, n = 0, raw = raw or nil }, World)
end
-- the LRU's links live on the chunk tables (_k its key, _p the newer neighbour, _n the older)
local function unlink(w, ch)
  local p, n = ch._p, ch._n
  if p then p._n = n else w.head = n end
  if n then n._p = p else w.tail = p end
  ch._p, ch._n = nil, nil
end
local function pushFront(w, ch)
  local h = w.head
  ch._p, ch._n = nil, h
  if h then h._p = ch else w.tail = ch end
  w.head = ch
end
function World:Chunk(cx, cy)
  local k = cy * 131072 + (cx + 65536)
  if k == self.lastK then return self.last end
  local ch = self.chunks[k]
  if ch then
    if self.head ~= ch then unlink(self, ch); pushFront(self, ch) end
  else
    local reuse
    if self.n >= MN.WORLD_CACHE_MAX and self.tail then
      reuse = self.tail
      unlink(self, reuse)
      self.chunks[reuse._k] = nil
      self.n = self.n - 1
    end
    ch = MN.GenChunk(self.seed, cx, cy, nil, reuse, self.raw)
    -- (v2, step 7) the chunk's curio (MineJournal.lua's MN.ChunkCurio) is worked out again for a table made again
    ch._k, ch.curio = k, nil
    self.chunks[k] = ch
    self.n = self.n + 1
    pushFront(self, ch)
  end
  self.lastK, self.last = k, ch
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
  return layerAt(self.seed, r, c)
end
-- layer L's wavy top row at column c
function World:Top(L, c) return MN.Top(self.seed, L, c) end
