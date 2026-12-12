-- TapCatForever: the Fargodeep Claim's save (1.9.0). One mine per account, in TapCatForeverDB.mine. Only
-- what changed is saved: which cells were dug, the ladders, and the lamps and filled cells a cat placed.
-- The rock itself always comes back from the seed (MineGen.lua), so a save stays small: about 60 KB after
-- the whole 1.9.0 run (the bot's: 34,358 blocks in 617 chunks, 608 of them with ladders), under 100 KB with
-- the whole mine dug, and under 160 KB with every chunk dug in part (a partly dug chunk is the biggest form).
--   db.mine = {
--     v = save format, gen = generator version (frozen), seed = the world's seed,
--     dug = { [chunk index] = cells },  lad = { [chunk index] = cells }   (see the encoding below)
--     items = { [cell key] = "c" candle | "n" lantern | "d" filled with Dirt },
--     pos = { r, c } where the cat stands, face = { r, c } the spot "Back to the face" returns to,
--     up = { pick, whet, lamp, haft },  stats = { blocks, deepest, chests, rare },
--     reached = { [layer] = true },  bp = { [decor key] = true } (blueprints from the landmark chests),
--     camp = { home, smelter, kiln, mason } (levels), paid = { [project key] = { [mat] = n } } (handed in,
--     in parts), decor = { [key] = n } (made), slots = { [1..16] = decor key } (placed)   (MineCamp.lua)
--   }
-- A chunk's cells are written in the shortest of three forms: "*" (all of them), "~" + column runs or
-- "=" + row runs (3 letters a run: column or row, start, length - 1), or a 43-letter bitmask (6 cells a
-- letter). Cells that can't be dug (open caves, water, lava, bedrock) count as dug when written, so a fully
-- dug chunk is one "*".
--   MN.NewClaim(sv) -> claim: claim:Cell(r, c), claim:Dug(r, c), claim:SetDug(r, c), claim:Ladder(r, c),
--     claim:SetLadder(r, c, on), claim:Item(r, c), claim:SetItem(r, c, code), claim:LayerAt(r, c),
--     claim:Way(r, c) (the path search's quick look: 0 shut, 1 open, 2 open with a ladder)
--   MN.SaveSize(t) the size in bytes of a table written the way WoW writes saved variables
local ADDON, TCF = ...
local MN = TCF.MINE
local floor, max, min = math.floor, math.max, math.min
local concat = table.concat
local CH, ROW_MAX = MN.CHUNK, MN.ROW_MAX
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
    dug = {}, lad = {}, items = {},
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
  return t
end

-- fixes bad types in an old or broken save (never rerolls the seed of a mine that has one)
function MN.SaveRepair(sv)
  if type(sv) ~= "table" then return MN.SaveDefaults() end
  sv.v = MN.SAVE
  sv.gen = int(sv.gen, MN.GEN, 1, MN.GEN)
  local seed = num(sv.seed, nil)
  if not seed or seed < 1 then seed = MN.NewSeed() end
  sv.seed = floor(seed)
  for _, k in ipairs({ "dug", "lad" }) do
    local t = tbl(sv, k)
    for ck, s in pairs(t) do
      if type(ck) ~= "number" or type(s) ~= "string" or s == "" then t[ck] = nil end
    end
  end
  local items = tbl(sv, "items")
  for k, code in pairs(items) do
    if type(k) ~= "number" or not MN.PLACE_BY_CODE[code] then items[k] = nil end
  end
  local pos = tbl(sv, "pos")
  pos[1] = int(pos[1], MN.SURFACE, MN.SURFACE, ROW_MAX)
  pos[2] = int(pos[2], MN.MOUTH_COL, MN.COL_MIN, MN.COL_MAX)
  if type(sv.face) == "table" then
    sv.face[1] = int(sv.face[1], 0, MN.SURFACE, ROW_MAX)
    sv.face[2] = int(sv.face[2], 0, MN.COL_MIN, MN.COL_MAX)
  else
    sv.face = nil
  end
  local up = tbl(sv, "up")
  up.pick = int(up.pick, 1, 1, #MN.PICKS)
  up.whet = int(up.whet, 0, 0, MN.N.WHET_MAX)
  up.lamp = int(up.lamp, 0, 0, #MN.N.LIGHT - 1)
  up.haft = int(up.haft, 0, 0, #MN.N.HAFT - 1)
  local st = tbl(sv, "stats")
  st.blocks = int(st.blocks, 0, 0)
  st.deepest = int(st.deepest, -1, -1, ROW_MAX)
  st.chests = int(st.chests, 0, 0)
  st.rare = int(st.rare, 0, 0)
  local reached = tbl(sv, "reached")
  for k, v in pairs(reached) do if type(k) ~= "number" or not MN.LAYERS[k] or v ~= true then reached[k] = nil end end
  reached[1] = true
  local bp = tbl(sv, "bp")
  for k, v in pairs(bp) do if type(k) ~= "string" or v ~= true then bp[k] = nil end end
  -- (the screen) the first-five-minutes hints already done, and the goods whose first-time card was shown
  for _, k in ipairs({ "tips", "seenMats" }) do
    if sv[k] ~= nil then
      local t = tbl(sv, k)
      for key, v in pairs(t) do if type(key) ~= "string" or v ~= true then t[key] = nil end end
    end
  end
  -- (M3) the camp's buildings, what was handed in toward its projects, its decor and slots
  if MN.CampRepair then MN.CampRepair(sv) end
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

---------------------------------------------------------------- the claim: the world plus what was dug
local Claim = {}
Claim.__index = Claim
MN.Claim = Claim

function MN.NewClaim(sv)
  local c = setmetatable({ sv = sv, world = MN.NewWorld(sv.seed, sv.gen), dug = {}, lad = {}, enc = {} }, Claim)
  return c
end
-- a cell's key in db.mine.items (rows 0..305)
function MN.CellKey(r, c) return r * 1024 + (c - MN.COL_MIN) end
function MN.KeyCell(k) local r = floor(k / 1024); return r, k - r * 1024 + MN.COL_MIN end
local function where(r, c)
  local cx, cy = floor(c / CH), floor(r / CH)
  return MN.ChunkIndex(cx, cy), (r - cy * CH) * CH + (c - cx * CH), cx, cy
end
local function inside(r, c) return r >= 0 and r <= ROW_MAX and c >= MN.COL_MIN and c <= MN.COL_MAX end
MN.Inside = inside

-- a chunk's decoded dug or ladder cells (decoded once, then kept)
function Claim:Bits(kind, ck)
  local cache = self[kind]
  local bits = cache[ck]
  if not bits then
    bits = MN.DecodeCells(self.sv[kind][ck], {})
    cache[ck] = bits
  end
  return bits
end
function Claim:Dug(r, c)
  if not inside(r, c) then return false end
  local ck, i = where(r, c)
  return self:Bits("dug", ck)[i] == true
end
function Claim:Ladder(r, c)
  if not inside(r, c) then return false end
  local ck, i = where(r, c)
  return self:Bits("lad", ck)[i] == true
end
function Claim:Item(r, c)
  if not inside(r, c) then return nil end
  return self.sv.items[MN.CellKey(r, c)]
end

-- writes chunk ck back into the save. Dug cells: the cells nobody can dig count as dug (see above)
function Claim:Write(kind, ck)
  local bits = self:Bits(kind, ck)
  local s
  if kind == "dug" then
    local cy = floor(ck / 64)
    local cx = ck - cy * 64 + MN.CX_MIN
    local w = self.world
    local enc = self.enc
    for i = 0, N_CELLS - 1 do
      local r, c = cy * CH + floor(i / CH), cx * CH + i % CH
      enc[i] = bits[i] or (r <= ROW_MAX and not MN.Diggable((w:Base(r, c)))) or nil
    end
    s = MN.EncodeCells(enc)
    -- a chunk where nothing was dug yet keeps no entry
    local any = false
    for i = 0, N_CELLS - 1 do if bits[i] then any = true; break end end
    if not any then s = "" end
  else
    s = MN.EncodeCells(bits)
  end
  self.sv[kind][ck] = s ~= "" and s or nil
end
function Claim:SetDug(r, c, on)
  if not inside(r, c) then return end
  local ck, i = where(r, c)
  local bits = self:Bits("dug", ck)
  on = on ~= false or nil
  if bits[i] == on then return end
  bits[i] = on
  self:Write("dug", ck)
end
function Claim:SetLadder(r, c, on)
  if not inside(r, c) then return end
  local ck, i = where(r, c)
  local bits = self:Bits("lad", ck)
  on = on and true or nil
  if bits[i] == on then return end
  bits[i] = on
  self:Write("lad", ck)
end
function Claim:SetItem(r, c, code)
  if not inside(r, c) then return end
  self.sv.items[MN.CellKey(r, c)] = code
end

-- the block at (r, c) as it is now: a filled cell, an open dug cell, or what the seed made
function Claim:Cell(r, c)
  if r < 0 then
    if r == MN.SURFACE and c >= MN.COL_MIN and c <= MN.COL_MAX then return AIR end
    return r < MN.SURFACE and AIR or BEDROCK
  end
  if not inside(r, c) then return BEDROCK end
  local code = self.sv.items[MN.CellKey(r, c)]
  if code == "d" then return FILL end
  local id, rich = self.world:Base(r, c)
  if MN.Diggable(id) then
    local ck, i = where(r, c)
    if self:Bits("dug", ck)[i] then return AIR end
  end
  return id, rich
end
function Claim:LayerAt(r, c) return self.world:LayerAt(r, c) end
-- (the path search) what the cat finds at (r, c), in one look: 0 it can't go there, 1 open, 2 open with
-- a ladder. The same as MN.Passable(claim:Cell(r, c)) with claim:Ladder(r, c), only faster.
local WATER = MN.B.water
function Claim:Way(r, c)
  if r < 0 then return (r == MN.SURFACE and c >= MN.COL_MIN and c <= MN.COL_MAX) and 1 or 0 end
  if r > ROW_MAX or c < MN.COL_MIN or c > MN.COL_MAX then return 0 end
  if self.sv.items[r * 1024 + (c - MN.COL_MIN)] == "d" then return 0 end
  local cx, cy = floor(c / CH), floor(r / CH)
  local ck, i = cy * 64 + (cx - MN.CX_MIN), (r - cy * CH) * CH + (c - cx * CH)
  local id = self.world:Chunk(cx, cy).cells[i]
  if id ~= AIR and id ~= WATER then
    -- a block: open only once it was dug (cells nobody can dig stay what they are)
    if not (self.dug[ck] or self:Bits("dug", ck))[i] or not MN.Diggable(id) then return 0 end
  end
  return (self.lad[ck] or self:Bits("lad", ck))[i] and 2 or 1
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
