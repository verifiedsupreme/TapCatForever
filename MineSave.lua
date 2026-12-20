-- TapCatForever: the Fargodeep Claim's save (1.9.0). One mine per account, in TapCatForeverDB.mine. Only
-- what changed is saved: which cells were dug, the ladders, and the lamps and filled cells a cat placed.
-- The rock itself always comes back from the seed (MineGen.lua), so a save stays small: about 60 KB after
-- the whole 1.9.0 run (the bot's: 34,358 blocks in 617 chunks, 608 of them with ladders), and about 21 new
-- chunks an active hour after that: a 1,000-hour save is about 1.4 MB in the chunk strings below, and
-- test_mine_keys.py loads and writes one of 30,000 such chunks (2 MB) in time.
--   db.mine = {
--     v = save format (2), gen = generator version (frozen), seed = the world's seed,
--     dug = { [chunk key] = cells and ladders },   (see the encoding below; MN.ChunkKey)
--     items = { [cell key] = "c" candle | "n" lantern | "d" filled with Dirt | "s" a Cart Stop },   (MN.CellKey)
--     pos = { r, c } where the cat stands, face = { r, c } the spot "Back to the face" returns to,
--     wear = { r, c, n } (v2) the block the cat was working on and the swings it has taken,
--     up = { pick, whet, lamp, haft },  stats = { blocks, deepest, chests, rare },
--     reached = { [layer] = true },  bp = { [decor key] = true } (blueprints from the landmark chests),
--     camp = { home, smelter, kiln, mason } (levels), paid = { [project key] = { [mat] = n } } (handed in,
--     in parts), decor = { [key] = n } (made), slots = { [1..16] = decor key } (placed)   (MineCamp.lua)
--   }
-- A chunk's string is its dug cells, then (when it has any) "|" and its ladders as a mask over those cells
-- (or "!" and the ladders as cells of their own, when that is shorter: a ladder all the way down).
-- The cells are written in the shortest of three forms: "*" (all of them), "~" + column runs or "=" + row
-- runs (3 letters a run: column or row, start, length - 1), or a 43-letter bitmask (6 cells a letter).
-- Cells the generators made for good (MN.Made: every row from the grass down at any column since the Deeps, v2
-- step 5; down to row 405 in step 4; the 1.9.0 world before)
-- that can't be dug (open caves, water, lava, bedrock) count as dug when written,
-- so a fully dug chunk is one "*". The ladder mask has one bit for each of those cells in order, 6 a letter,
-- with its trailing empty letters left off: a ladder only ever hangs in an open cell, so it is always one of
-- them (a ladder anywhere else is not written). Save format 1 (the first 1.9.0 builds: chunk ck = cy * 64 +
-- cx + 32, cell r * 1024 + c + 512, ladders in their own "lad" table) is converted when it loads.
--   MN.NewClaim(sv) -> claim: claim:Cell(r, c), claim:Dug(r, c), claim:SetDug(r, c), claim:Ladder(r, c),
--     claim:SetLadder(r, c, on), claim:Item(r, c), claim:SetItem(r, c, code), claim:LayerAt(r, c),
--     claim:Way(r, c) (the path search's quick look: 0 shut, 1 open, 2 open with a ladder)
--   MN.SaveSize(t) the size in bytes of a table written the way WoW writes saved variables
local ADDON, TCF = ...
local MN = TCF.MINE
local floor, max, min = math.floor, math.max, math.min
local concat = table.concat
local CH = MN.CHUNK
local KEY_ROW_MAX, KEY_COL_MIN, KEY_COL_MAX = MN.KEY_ROW_MAX, MN.KEY_COL_MIN, MN.KEY_COL_MAX
local N_CELLS = CH * CH
local AIR, FILL, BEDROCK = 0, MN.B.fill, MN.B.bedrock

---------------------------------------------------------------- defaults and repair
local function num(v, d)
  v = tonumber(v)
  if not v or v ~= v or v == math.huge or v == -math.huge then return d end
  return v
end
local function int(v, d, lo, hi)
  v = floor(num(v, d))
  if lo and v < lo then v = lo end
  if hi and v > hi then v = hi end
  return v
end
local function tbl(t, k) if type(t[k]) ~= "table" then t[k] = {} end return t[k] end

function MN.NewSeed()
  local t = (TCF.ProfNow and TCF.ProfNow()) or (time and time()) or 0
  return MN.Hash("claim", t, math.random(1, 2147483646))
end

function MN.SaveDefaults(seed)
  return {
    v = MN.SAVE, gen = MN.GEN, seed = seed or MN.NewSeed(),
    dug = {}, items = {},
    pos = { MN.SURFACE, MN.MOUTH_COL },
    up = { pick = 1, whet = 0, lamp = 0, haft = 0 },
    stats = { blocks = 0, deepest = -1, chests = 0, rare = 0 },
    reached = { [1] = true }, bp = {},
  }
end
local defaults = MN.SaveDefaults
function MN.SaveDefaults(seed)
  local t = defaults(seed)
  -- (M3) the camp: MineCamp.lua
  if MN.CampDefaults then MN.CampDefaults(t) end
  -- (v2, step 6) the Pick Ladder: Mastery, Forge Stars, depth markers (MineLadder.lua)
  if MN.LadderDefaults then MN.LadderDefaults(t) end
  -- (v2, step 7) the Claim Journal (MineJournal.lua)
  if MN.JournalDefaults then MN.JournalDefaults(t) end
  -- (v2, steps 8 and 10) the Cart Stops and the town's stage (MineStops.lua)
  if MN.StopsDefaults then MN.StopsDefaults(t) end
  return t
end

-- fixes bad types in an old or broken save (never rerolls the seed of a mine that has one)
function MN.SaveRepair(sv)
  if type(sv) ~= "table" then return MN.SaveDefaults() end
  local v = num(sv.v, 1)
  -- (v2, step 4) the world no longer depends on it (each chunk's version is fixed by its place, MN.ChunkGen):
  -- a save from before generator 2 just takes the new number
  sv.gen = MN.GEN
  local seed = num(sv.seed, nil)
  if not seed or seed < 1 then seed = MN.NewSeed() end
  sv.seed = floor(seed)
  -- (v2) a save from the first 1.9.0 builds: its keys and chunk strings in the new form. A save whose v is
  -- missing or not a number is told by its keys (MN.SaveLooksV1), so a format 2 save never loses its digging
  if num(sv.v, nil) == nil then v = MN.SaveLooksV1(sv) and 1 or MN.SAVE end
  if v < 2 then MN.SaveConvert1(sv) end
  sv.v = MN.SAVE
  sv.lad = nil
  local t = tbl(sv, "dug")
  for ck, s in pairs(t) do
    if type(ck) ~= "number" or ck ~= floor(ck) or type(s) ~= "string" or s == "" then t[ck] = nil end
  end
  local items = tbl(sv, "items")
  for k, code in pairs(items) do
    if type(k) ~= "number" or k ~= floor(k) or not MN.PLACE_BY_CODE[code] or not MN.Inside(MN.KeyCell(k)) then items[k] = nil end
  end
  -- (v2) only the keys' own range and the sky bound where the cat can be
  local pos = tbl(sv, "pos")
  pos[1] = int(pos[1], MN.SURFACE, MN.SURFACE, KEY_ROW_MAX)
  pos[2] = int(pos[2], MN.MOUTH_COL, KEY_COL_MIN, KEY_COL_MAX)
  if type(sv.face) == "table" then
    sv.face[1] = int(sv.face[1], 0, MN.SURFACE, KEY_ROW_MAX)
    sv.face[2] = int(sv.face[2], 0, KEY_COL_MIN, KEY_COL_MAX)
  else
    sv.face = nil
  end
  -- (v2) the block the cat was working on: its cell and the swings it took
  local w = sv.wear
  if type(w) == "table" and num(w[1], nil) and num(w[2], nil) and num(w[3], 0) >= 1 then
    w[1] = int(w[1], 0, 0, KEY_ROW_MAX)
    w[2] = int(w[2], 0, KEY_COL_MIN, KEY_COL_MAX)
    w[3] = int(w[3], 1, 1, 1e12)
  else
    sv.wear = nil
  end
  local up = tbl(sv, "up")
  up.pick = int(up.pick, 1, 1, MN.PICK_MAX)
  up.whet = int(up.whet, 0, 0, MN.N.WHET_MAX)
  up.lamp = int(up.lamp, 0, 0, #MN.N.LIGHT - 1)
  up.haft = int(up.haft, 0, 0, #MN.N.HAFT - 1)
  local st = tbl(sv, "stats")
  st.blocks = int(st.blocks, 0, 0)
  st.deepest = int(st.deepest, -1, -1, KEY_ROW_MAX)
  st.chests = int(st.chests, 0, 0)
  st.rare = int(st.rare, 0, 0)
  local reached = tbl(sv, "reached")
  for k, v2 in pairs(reached) do if type(k) ~= "number" or k ~= floor(k) or not MN.Layer(k) or v2 ~= true then reached[k] = nil end end
  reached[1] = true
  local bp = tbl(sv, "bp")
  for k, v2 in pairs(bp) do if type(k) ~= "string" or v2 ~= true then bp[k] = nil end end
  -- (the screen) the first-five-minutes hints already done, and the goods whose first-time card was shown
  for _, k in ipairs({ "tips", "seenMats" }) do
    if sv[k] ~= nil then
      local t2 = tbl(sv, k)
      for key, v2 in pairs(t2) do if type(key) ~= "string" or v2 ~= true then t2[key] = nil end end
    end
  end
  -- (M3) the camp's buildings, what was handed in toward its projects, its decor and slots
  if MN.CampRepair then MN.CampRepair(sv) end
  -- (v2, step 6) Mastery, Forge Stars, the finish worn and the depth markers
  if MN.LadderRepair then MN.LadderRepair(sv) end
  -- (v2, step 7) the Claim Journal: curios, Wonders, Lore pages, full sets, the Claim Log, the days
  if MN.JournalRepair then MN.JournalRepair(sv) end
  -- (v2, steps 8 and 10) the Cart Stops (each one's cell holds its "s") and the town's stage
  if MN.StopsRepair then MN.StopsRepair(sv) end
  return sv
end

---------------------------------------------------------------- the cell encoding
local ALPHA = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
local CHAR, VAL = {}, {}
for i = 1, 64 do
  local ch = ALPHA:sub(i, i)
  CHAR[i - 1] = ch
  VAL[ch:byte()] = i - 1
end
local POW = { [0] = 1, 2, 4, 8, 16, 32 }
local MASK_LEN = math.ceil(N_CELLS / 6)   -- 43
local buf, runC, runR = {}, {}, {}

-- the cells set in bits[0..255] (true or nil) as the shortest string ("" when none)
function MN.EncodeCells(bits)
  local n = 0
  for i = 0, N_CELLS - 1 do if bits[i] then n = n + 1 end end
  if n == 0 then return "" end
  if n == N_CELLS then return "*" end
  -- column runs and row runs, counted first (each run is 3 letters)
  local nc, nr = 0, 0
  for a = 0, CH - 1 do
    local inC, inR = false, false
    for b = 0, CH - 1 do
      local vc, vr = bits[b * CH + a], bits[a * CH + b]
      if vc and not inC then nc = nc + 1 end
      if vr and not inR then nr = nr + 1 end
      inC, inR = vc and true or false, vr and true or false
    end
  end
  local best = min(MASK_LEN, 1 + 3 * nc, 1 + 3 * nr)
  local k = 0
  if best == 1 + 3 * nc or best == 1 + 3 * nr then
    local cols = best == 1 + 3 * nc
    buf[1] = cols and "~" or "="
    k = 1
    for a = 0, CH - 1 do
      local start = nil
      for b = 0, CH do
        local v = b < CH and (cols and bits[b * CH + a] or (not cols and bits[a * CH + b]))
        if v and not start then start = b
        elseif not v and start then
          buf[k + 1], buf[k + 2], buf[k + 3] = CHAR[a], CHAR[start], CHAR[b - start - 1]
          k = k + 3
          start = nil
        end
      end
    end
  else
    local last = 0
    for g = 0, MASK_LEN - 1 do
      local v = 0
      for b = 0, 5 do
        local i = g * 6 + b
        if i < N_CELLS and bits[i] then v = v + POW[b] end
      end
      buf[g + 1] = CHAR[v]
      if v ~= 0 then last = g + 1 end
    end
    k = last
  end
  return concat(buf, "", 1, k)
end

-- a string from EncodeCells into bits (cleared first); returns bits
function MN.DecodeCells(s, bits)
  bits = bits or {}
  for i = 0, N_CELLS - 1 do bits[i] = nil end
  if type(s) ~= "string" or s == "" then return bits end
  local first = s:sub(1, 1)
  if s == "*" then
    for i = 0, N_CELLS - 1 do bits[i] = true end
  elseif first == "~" or first == "=" then
    local cols = first == "~"
    for p = 2, #s - 2, 3 do
      local a, start, len = VAL[s:byte(p)], VAL[s:byte(p + 1)], VAL[s:byte(p + 2)]
      if a and start and len then
        for b = start, min(CH - 1, start + len) do
          if cols then bits[b * CH + a] = true else bits[a * CH + b] = true end
        end
      end
    end
  else
    for g = 0, #s - 1 do
      local v = VAL[s:byte(g + 1)] or 0
      for b = 5, 0, -1 do
        if v >= POW[b] then
          v = v - POW[b]
          local i = g * 6 + b
          if i < N_CELLS then bits[i] = true end
        end
      end
    end
  end
  return bits
end

---------------------------------------------------------------- (v2) a chunk: its dug cells and its ladders
-- the ladders as a mask over the written cells (enc), in cell order, 6 a letter, trailing empty letters left off
local mbuf = {}
local function ladderMask(enc, lad)
  local pos, v, n, last = 0, 0, 0, 0
  for i = 0, N_CELLS - 1 do
    if enc[i] then
      if lad[i] then v = v + POW[pos % 6] end
      pos = pos + 1
      if pos % 6 == 0 then
        n = n + 1; mbuf[n] = CHAR[v]
        if v ~= 0 then last = n end
        v = 0
      end
    end
  end
  if pos % 6 ~= 0 then
    n = n + 1; mbuf[n] = CHAR[v]
    if v ~= 0 then last = n end
  end
  if last == 0 then return nil end
  return concat(mbuf, "", 1, last)
end
-- the chunk string for the written cells enc and the ladders lad ("" when nothing is written). The ladders
-- go as a mask over the written cells ("|"), or, when that is shorter (a long ladder down a dug-out chunk),
-- as cells of their own in the same three forms ("!")
local ladBits = {}
function MN.EncodeChunk(enc, lad)
  local s = MN.EncodeCells(enc)
  if s == "" then return "" end
  local mask = lad and ladderMask(enc, lad)
  if mask then
    -- (only the ladders on written cells: a ladder anywhere else is not kept)
    for i = 0, N_CELLS - 1 do ladBits[i] = (enc[i] and lad[i]) or nil end
    local own = MN.EncodeCells(ladBits)
    if #own < #mask then s = s .. "!" .. own else s = s .. "|" .. mask end
  end
  return s
end
-- a chunk string into dug (the written cells) and lad (the ladders), both cleared first
function MN.DecodeChunk(s, dug, lad)
  dug, lad = dug or {}, lad or {}
  for i = 0, N_CELLS - 1 do lad[i] = nil end
  if type(s) ~= "string" then MN.DecodeCells(nil, dug); return dug, lad end
  local bar = s:find("|", 1, true)
  local bang = not bar and s:find("!", 1, true)
  MN.DecodeCells((bar or bang) and s:sub(1, (bar or bang) - 1) or s, dug)
  if bang then
    MN.DecodeCells(s:sub(bang + 1), lad)
    for i = 0, N_CELLS - 1 do if lad[i] and not dug[i] then lad[i] = nil end end
  elseif bar then
    local pos, p, len = 0, bar + 1, #s
    for i = 0, N_CELLS - 1 do
      if dug[i] then
        if p > len then break end
        local v = VAL[s:byte(p)] or 0
        local b = pos % 6
        -- bit b of v
        if floor(v / POW[b]) % 2 == 1 then lad[i] = true end
        pos = pos + 1
        if b == 5 then p = p + 1 end
      end
    end
  end
  return dug, lad
end

---------------------------------------------------------------- (v2) save format 1 into format 2
-- format 1: dug[ck] and lad[ck] with ck = cy * 64 + (cx + 32), items[r * 1024 + (c + 512)], the 1.9.0 box only
-- (v2) whether a save with no version is format 1: it has the old ladder table, or every chunk key is a
-- format 1 key (cy * 64 + cx + 32: below (CY_MAX + 1) * 64; a format 2 chunk key is at least 65,504), or,
-- with no chunks, every lamp is at a format 1 cell key of the 1.9.0 world (below (ROW_MAX + 1) * 1024)
local V1_CHUNK_MAX = (MN.CY_MAX + 1) * 64
local V1_CELL_MAX = (MN.ROW_MAX + 1) * 1024
function MN.SaveLooksV1(sv)
  if type(sv.lad) == "table" and next(sv.lad) ~= nil then return true end
  local any = false
  if type(sv.dug) == "table" then
    for ck in pairs(sv.dug) do
      if type(ck) == "number" then
        if ck >= V1_CHUNK_MAX or ck < 0 then return false end
        any = true
      end
    end
  end
  if any then return true end
  if type(sv.items) ~= "table" then return false end
  for k in pairs(sv.items) do
    if type(k) == "number" then
      if k >= V1_CELL_MAX or k < 0 then return false end
      any = true
    end
  end
  return any
end
function MN.SaveConvert1(sv)
  local dug1 = type(sv.dug) == "table" and sv.dug or {}
  local lad1 = type(sv.lad) == "table" and sv.lad or {}
  local keys = {}
  for ck, s in pairs(dug1) do if type(ck) == "number" and type(s) == "string" then keys[ck] = true end end
  for ck, s in pairs(lad1) do if type(ck) == "number" and type(s) == "string" then keys[ck] = true end end
  local out, world = {}, nil
  for ck in pairs(keys) do
    local cy = floor(ck / 64)
    local cx = ck - cy * 64 - 32
    if ck == floor(ck) and cy >= 0 and cy <= MN.CY_MAX then
      local enc = MN.DecodeCells(dug1[ck], {})
      local lad = MN.DecodeCells(lad1[ck], {})
      -- a ladder in a cave of a chunk where nothing was dug yet: format 1 wrote no cells there, so the
      -- chunk's open cells are worked out from the world (as format 2 writes them)
      local stray = false
      for i = 0, N_CELLS - 1 do if lad[i] and not enc[i] then stray = true; break end end
      if stray then
        world = world or MN.NewWorld(sv.seed, sv.gen)
        for j = 0, N_CELLS - 1 do
          local rj, cj = cy * CH + floor(j / CH), cx * CH + j % CH
          if not enc[j] and MN.InBox(rj, cj) and not MN.Diggable((world:Base(rj, cj))) then enc[j] = true end
        end
        for i = 0, N_CELLS - 1 do if lad[i] and not enc[i] then lad[i] = nil end end
      end
      local s = MN.EncodeChunk(enc, lad)
      if s ~= "" then out[MN.ChunkKey(cx, cy)] = s end
    end
  end
  sv.dug, sv.lad = out, nil
  local items = {}
  if type(sv.items) == "table" then
    for k, code in pairs(sv.items) do
      if type(k) == "number" and k >= 0 and k == floor(k) then
        local r = floor(k / 1024)
        items[MN.CellKey(r, k - r * 1024 - 512)] = code
      end
    end
  end
  sv.items = items
  -- the block the cat was working on is new in format 2
  sv.wear = nil
end

---------------------------------------------------------------- the claim: the world plus what was dug
local Claim = {}
Claim.__index = Claim
MN.Claim = Claim

-- the decoded chunks are kept while they are used; past CACHE_MAX the cache starts again (a long walk
-- through thousands of chunks never holds them all)
local CACHE_MAX = 2048
function MN.NewClaim(sv)
  local c = setmetatable({ sv = sv, world = MN.NewWorld(sv.seed, sv.gen), dug = {}, lad = {}, enc = {}, nCached = 0 }, Claim)
  return c
end
local function where(r, c)
  local cx, cy = floor(c / CH), floor(r / CH)
  return cy * 131072 + (cx + 65536), (r - cy * CH) * CH + (c - cx * CH), cx, cy
end
local inside = MN.Inside

-- a chunk's decoded dug cells and ladders (decoded once, then kept)
function Claim:Load(ck)
  local d = self.dug[ck]
  if d then return d, self.lad[ck] end
  if self.nCached >= CACHE_MAX then self.dug, self.lad, self.nCached = {}, {}, 0 end
  local l
  d, l = MN.DecodeChunk(self.sv.dug[ck], {}, {})
  self.dug[ck], self.lad[ck] = d, l
  self.nCached = self.nCached + 1
  return d, l
end
-- kind "dug" or "lad"
function Claim:Bits(kind, ck)
  local d, l = self:Load(ck)
  if kind == "lad" then return l end
  return d
end
function Claim:Dug(r, c)
  if not inside(r, c) then return false end
  local ck, i = where(r, c)
  return self:Load(ck)[i] == true
end
-- (1.9.1) n cells of row r from column c0: out[k0 + x] = yes when cell (r, c0 + x) was dug, else no (the screen's light reads
-- the dug cells round the view this way, a chunk at a time). -> whether any was dug
function Claim:DugRun(r, c0, n, out, k0, yes, no)
  local any = false
  local x = 0
  while x < n do
    local c = c0 + x
    local cx = floor(c / CH)
    local stop = min(n, x + (cx + 1) * CH - c)
    if not (inside(r, c) and inside(r, c0 + stop - 1)) then
      -- (the world's far edge: cell by cell)
      for k = x, stop - 1 do
        if self:Dug(r, c0 + k) then out[k0 + k] = yes; any = true else out[k0 + k] = no end
      end
    else
      local cy = floor(r / CH)
      local bits = self:Load(cy * 131072 + (cx + 65536))
      local base = (r - cy * CH) * CH - cx * CH
      for k = x, stop - 1 do
        if bits[base + c0 + k] then out[k0 + k] = yes; any = true else out[k0 + k] = no end
      end
    end
    x = stop
  end
  return any
end
function Claim:Ladder(r, c)
  if not inside(r, c) then return false end
  local ck, i = where(r, c)
  local _, l = self:Load(ck)
  return l[i] == true
end
function Claim:Item(r, c)
  if not inside(r, c) then return nil end
  return self.sv.items[r * 2097152 + (c + 1048576)]
end

-- writes chunk ck back into the save (kind is not needed any more: the chunk is one string). The cells made for
-- good that nobody can dig count as dug (see above); a chunk with nothing dug and no ladder keeps no entry.
function Claim:Write(kind, ck)
  if ck == nil then ck = kind end
  local bits, lad = self:Load(ck)
  local cx, cy = MN.KeyChunk(ck)
  local w = self.world
  local enc = self.enc
  local any = false
  for i = 0, N_CELLS - 1 do
    if bits[i] or lad[i] then any = true; break end
  end
  local s = ""
  if any then
    for i = 0, N_CELLS - 1 do
      local r, c = cy * CH + floor(i / CH), cx * CH + i % CH
      enc[i] = bits[i] or (MN.Made(r, c) and not MN.Diggable((w:Base(r, c)))) or nil
    end
    s = MN.EncodeChunk(enc, lad)
    -- a chunk with only ladders and nothing dug that was written keeps no entry either
    local dugAny = false
    for i = 0, N_CELLS - 1 do if bits[i] then dugAny = true; break end end
    if not dugAny and not (s:find("|", 1, true) or s:find("!", 1, true)) then s = "" end
  end
  self.sv.dug[ck] = s ~= "" and s or nil
  -- (1.9.1) the screen's light works its memory out again when the claim changes (UI_Mine.lua)
  self.rev = (self.rev or 0) + 1
  -- (v2, step 5) the Map makes this chunk's piece again next time it opens
  local md = self.mapDirty
  if md and MN.MapPieceOf then md[MN.MapPieceOf(ck)] = true end
end
function Claim:SetDug(r, c, on)
  if not inside(r, c) then return end
  local ck, i = where(r, c)
  local bits = self:Load(ck)
  on = on ~= false or nil
  if bits[i] == on then return end
  bits[i] = on
  self:Write(ck)
end
function Claim:SetLadder(r, c, on)
  if not inside(r, c) then return end
  local ck, i = where(r, c)
  local _, lad = self:Load(ck)
  on = on and true or nil
  if lad[i] == on then return end
  lad[i] = on
  self:Write(ck)
end
function Claim:SetItem(r, c, code)
  if not inside(r, c) then return end
  self.sv.items[r * 2097152 + (c + 1048576)] = code
  self.rev = (self.rev or 0) + 1
end

-- the block at (r, c) as it is now: a filled cell, an open dug cell, or what the seed made. Above the grass
-- is open sky everywhere (the cat walks on row -1); there is no other edge.
function Claim:Cell(r, c)
  if r < 0 then return AIR end
  if not inside(r, c) then return BEDROCK end
  local code = self.sv.items[r * 2097152 + (c + 1048576)]
  if code == "d" then return FILL end
  local id, rich = self.world:Base(r, c)
  if MN.Diggable(id) then
    local ck, i = where(r, c)
    if self:Load(ck)[i] then return AIR end
  end
  return id, rich
end
function Claim:LayerAt(r, c) return self.world:LayerAt(r, c) end
-- (the path search) what the cat finds at (r, c), in one look: 0 it can't go there, 1 open, 2 open with
-- a ladder. The same as MN.Passable(claim:Cell(r, c)) with claim:Ladder(r, c), only faster.
local WATER = MN.B.water
function Claim:Way(r, c)
  if r < 0 then return r == MN.SURFACE and 1 or 0 end
  if r > KEY_ROW_MAX or c < KEY_COL_MIN or c > KEY_COL_MAX then return 0 end
  if self.sv.items[r * 2097152 + (c + 1048576)] == "d" then return 0 end
  local cx, cy = floor(c / CH), floor(r / CH)
  local ck, i = cy * 131072 + (cx + 65536), (r - cy * CH) * CH + (c - cx * CH)
  local id = self.world:Chunk(cx, cy).cells[i]
  local d, l = self.dug[ck], nil
  if d then l = self.lad[ck] else d, l = self:Load(ck) end
  if id ~= AIR and id ~= WATER then
    -- a block: open only once it was dug (cells nobody can dig stay what they are)
    if not d[i] or not MN.Diggable(id) then return 0 end
  end
  return l[i] and 2 or 1
end

---------------------------------------------------------------- the size of a save
-- written the way WoW writes SavedVariables: one ["key"] = value, line per entry, tabs for depth
local function size(v, depth)
  local t = type(v)
  if t == "string" then return #string.format("%q", v) end
  if t == "number" then return #tostring(v) end
  if t == "boolean" then return v and 4 or 5 end
  if t ~= "table" then return 3 end
  local n = 2   -- "{" and "}"
  for k, x in pairs(v) do
    local kl = type(k) == "string" and (#string.format("%q", k) + 2) or (#tostring(k) + 2)
    n = n + depth + 1 + kl + 3 + size(x, depth + 1) + 2   -- tabs, [key], " = ", value, ",\n"
  end
  return n + depth
end
function MN.SaveSize(t) return size(t, 1) end
