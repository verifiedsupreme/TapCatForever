-- TapCatForever: Deepdelve, the 1.8.0 dig-down mini-game. Frame-free rules (M1: the core dig loop).
-- UI_Deepdelve.lua draws it and never decides a rule; DeepdelveData.lua holds the numbers.
--
-- A dive: TCF:DeepdelveStart(opts) makes TCF.ddDive, a dive object the UI steps at a fixed 20 Hz.
--   local D = TCF.DD.NewDive(seed, loadout)        a dive with no saved state (tests, previews)
--   D:Click(c, r, held)   D:Release()   D:Step(0.05)   D:Advance(elapsed)   D:HeadUp()
--   D:Choose("swap" | "leave")   D:Pause(on)   D:PopEvents() -> list of { kind = ..., ... }
--   D:Cell(r, c)   D:Describe(r, c)   D:LightAt(r, c)   D:Supported(r, c)   D:HitsFor(blockId)
-- The mine is made from the seed in chunks of 8 rows when a row is first looked at, so the same
-- seed always gives the same mine, whatever order its rows are read in.
-- Banking (TCF:DeepdelveBank) runs once for every ending: Head Up, lantern out, knocked out, or the
-- logout force-bank. M1 banks Glimmer, records and stats only.
local ADDON, TCF = ...

local DD = TCF.DD
local PG = TCF.PG
local N = DD.N
local floor, ceil, min, max, abs, huge, sqrt = math.floor, math.ceil, math.min, math.max, math.abs, math.huge, math.sqrt
local W, ROWS, CH = DD.W, DD.ROWS, DD.CHUNK
local B, BLOCKS = DD.B, DD.BLOCKS
local AIR, BEDROCK = 0, DD.B.bedrock

local function num(v, d)
  v = tonumber(v)
  if not v or v ~= v or v == huge or v == -huge then return d end
  return v
end
local function idx(r, c) return r * W + c end
DD.Idx = idx

local function glimOf(id) local d = BLOCKS[id]; return d and d.glim or 0 end
local function diggable(def) return def and def.kind ~= "air" and def.kind ~= "bedrock" and not def.sealed end
DD.Diggable = function(id) return diggable(BLOCKS[id]) and true or false end

function DD.Hits(H, power)
  if H == huge then return huge end
  return max(1, ceil(H / max(1e-6, power) - 1e-9))
end
function DD.Swing(pawsLevel) return max(N.SWING_MIN, N.SWING * N.SWING_DECAY ^ (pawsLevel or 0)) end
function DD.Power(pickLevel, bonus) return N.PICK_BASE ^ (pickLevel or 0) * (bonus or 1) end

---------------------------------------------------------------- the mine
DD.GEN_HOOKS = DD.GEN_HOOKS or {}     -- fn(dive, chunk, firstRow, lastRow) after a chunk is made
DD.INIT_HOOKS = DD.INIT_HOOKS or {}   -- fn(dive) when a dive is made, before its first chunk
local function weighted(rng, list)
  local total = 0
  for _, e in ipairs(list) do total = total + e[2] end
  local x = rng:Next() * total
  for _, e in ipairs(list) do
    x = x - e[2]
    if x < 0 then return e[1] end
  end
  return list[#list][1]
end

-- the rock of row r; the two rocks mix over the 3 rows around each border
local function rockFor(rng, r)
  local bi = DD.BiomeIndex(r)
  local b = DD.BIOMES[bi]
  local use = b
  local nb = DD.BIOMES[bi + 1]
  if nb and not nb.chamber and r == nb.top - 1 then
    if rng:Chance(0.25) then use = nb end
  elseif bi > 1 and not b.chamber then
    local up = DD.BIOMES[bi - 1]
    if r == b.top then
      if rng:Chance(0.5) then use = up end
    elseif r == b.top + 1 then
      if rng:Chance(0.25) then use = up end
    end
  end
  return B[weighted(rng, use.rock)]
end

-- plain rock an ore or gem may replace (not grass, loose or sealed rock)
local function plain(id)
  local def = BLOCKS[id]
  return def and def.kind == "rock" and not def.loose and not def.sealed and id ~= B.grass
end

-- n blocks of id in the given rows of this chunk, in veins of 1 to 4 (single cells when not vein)
local function place(rng, cell, id, n, rows, vein)
  if n <= 0 or #rows == 0 then return end
  local rowOk = {}
  for _, r in ipairs(rows) do rowOk[r] = true end
  local tries = 0
  while n > 0 and tries < 60 do
    tries = tries + 1
    local r, c = rows[rng:Int(1, #rows)], rng:Int(1, W - 1)
    local size = vein and min(n, rng:Int(1, 4)) or 1
    for _ = 1, size * 3 do
      if size <= 0 or n <= 0 then break end
      local i = idx(r, c)
      if plain(cell[i]) then cell[i] = id; n = n - 1; size = size - 1 end
      local dir = rng:Int(1, 4)
      local nr, nc = r, c
      if dir == 1 then nr = r + 1 elseif dir == 2 then nr = r - 1 elseif dir == 3 then nc = c + 1 else nc = c - 1 end
      if rowOk[nr] and nc >= 1 and nc < W then r, c = nr, nc end
    end
  end
end

-- lift stops (biomes 2 to 9: a cage in the shaft, a ledge and a cart) and a cart station halfway
-- down each biome. Fixed for the dive, laid over the rock as each chunk is made.
local function planFixed(d)
  local fixed, carts, cages = {}, {}, {}
  local function put(r, c, id) if r >= 0 and r < ROWS then fixed[idx(r, c)] = id end end
  for bi, b in ipairs(DD.BIOMES) do
    if not b.chamber then
      local floorId = B[b.floor] or B.stone
      if bi >= DD.LIFT_FIRST and bi <= DD.LIFT_LAST then
        local T = b.top
        put(T, 0, AIR); cages[idx(T, 0)] = bi
        for c = 1, 3 do put(T, c, AIR); put(T + 1, c, floorId) end
        carts[idx(T, 2)] = bi
      end
      local mid = floor((b.top + b.bottom) / 2)
      local cc = PG.NewRNG(PG.Hash(d.seed, "station", bi)):Int(5, W - 4)
      for c = cc - 1, cc + 1 do put(mid, c, AIR); put(mid + 1, c, floorId) end
      carts[idx(mid, cc)] = bi
    end
  end
  d.fixed, d.carts, d.cages = fixed, carts, cages
end

local function genChunk(d, k)
  d.gen[k] = true
  local cell = d.cell
  local r0, r1 = k * CH, min(ROWS - 1, k * CH + CH - 1)
  local rng = PG.NewRNG(PG.Hash(d.seed, "chunk", k))
  -- rock, the grass line, the shaft wall and the chamber
  for r = r0, r1 do
    local b = DD.BiomeAt(r)
    for c = 0, W - 1 do
      local id
      if c == 0 then id = BEDROCK
      elseif r == 0 then id = (c >= DD.MOUTH[1] and c <= DD.MOUTH[2]) and AIR or B.grass
      elseif b.chamber then id = (r == ROWS - 1) and B.sulfuron or AIR
      else id = rockFor(rng, r) end
      cell[idx(r, c)] = id
    end
  end
  -- cave pockets (never in the top 3 rows or the chamber)
  local midB = DD.BiomeAt(floor((r0 + r1) / 2))
  if not midB.chamber then
    local top = max(r0, 3)
    for _ = 1, rng:Int(midB.pockets[1], midB.pockets[2]) do
      if top <= r1 then
        local r, c = rng:Int(top, r1), rng:Int(1, W - 1)
        for _ = 1, rng:Int(3, 8) do
          if not DD.BiomeAt(r).chamber then cell[idx(r, c)] = AIR end
          local dir = rng:Int(1, 4)
          if dir == 1 then r = r + 1 elseif dir == 2 then r = r - 1 elseif dir == 3 then c = c + 1 else c = c - 1 end
          r, c = max(top, min(r1, r)), max(1, min(W - 1, c))
        end
      end
    end
  end
  -- ore veins: each ore's share of the cells of its biome's rows in this chunk
  local mult = d.lo.oreMult
  local order, want = {}, {}
  for r = r0, r1 do
    local bi = DD.BiomeIndex(r)
    for _, o in ipairs(DD.BIOMES[bi].ores) do
      local k = bi .. o[1]
      local w = want[k]
      if not w then w = { id = B[o[1]], n = 0, rows = {} }; want[k] = w; order[#order + 1] = k end
      w.n = w.n + o[2] * (W - 1) * mult
      w.rows[#w.rows + 1] = r
    end
  end
  for _, k in ipairs(order) do
    local w = want[k]
    place(rng, cell, w.id, floor(w.n + rng:Next()), w.rows, true)
  end
  -- gem pockets, one biome at a time
  local r = r0
  while r <= r1 do
    local bi = DD.BiomeIndex(r)
    local b, rows = DD.BIOMES[bi], {}
    while r <= r1 and DD.BiomeIndex(r) == bi do rows[#rows + 1] = r; r = r + 1 end
    if b.gemRate > 0 and #b.gems > 0 then
      local n = floor(b.gemRate * (W - 1) * #rows + rng:Next())
      for _ = 1, n do place(rng, cell, B[weighted(rng, b.gems)], 1, rows, false) end
    end
  end
  -- lift stops and cart stations
  local fixed = d.fixed
  for rr = r0, r1 do
    for c = 0, W - 1 do
      local f = fixed[idx(rr, c)]
      if f then cell[idx(rr, c)] = f end
    end
  end
  -- (DeepdelveHazards.lua, DeepdelveCreatures.lua) hazard pockets, settled loose rock, creatures.
  -- Each uses its own generator, so the rock and ore above stay the same.
  for _, fn in ipairs(DD.GEN_HOOKS) do fn(d, k, r0, r1) end
end
DD.GenChunk = genChunk

---------------------------------------------------------------- the dive object
local Dive = {}
Dive.__index = Dive
DD.Dive = Dive

-- a loadout with every field set (the TCF side builds one from the cat's upgrades)
function DD.FillLoadout(lo)
  lo = type(lo) == "table" and lo or {}
  return {
    power = max(1e-3, num(lo.power, 1)),
    swing = max(0.05, num(lo.swing, N.SWING)),
    oil = max(1, num(lo.oil, N.OIL)),
    light = max(1, num(lo.light, N.LIGHT)),
    pouch = max(1, floor(num(lo.pouch, N.POUCH))),
    ladders = max(0, floor(num(lo.ladders, N.LADDERS))),
    cart = max(0, floor(num(lo.cart, 0))),
    paws = max(1, floor(num(lo.paws, N.PAWS))),
    -- Rope Ladders (Skinning, from the Dive Kit) add safe rows to a fall; fallBase keeps a filled
    -- loadout the same when it is filled again
    fallBase = max(2, floor(num(lo.fallBase, num(lo.fallAt, N.FALL_HURT)))),
    fallAt = max(2, floor(num(lo.fallBase, num(lo.fallAt, N.FALL_HURT)))) + (lo.rope and N.ROPE_FALL or 0),
    rope = lo.rope and true or false,
    ninth = lo.ninth and true or false,
    mult = max(0, num(lo.mult, 1)),
    rec = max(0, floor(num(lo.rec, 0))),
    runRec = max(0, floor(num(lo.runRec, 0))),
    start = floor(num(lo.start, 1)),
    oreMult = max(0, num(lo.oreMult, 1)),
    brawl = max(0.1, num(lo.brawl, 1)),          -- creature damage a bonk (Brawler's Paws)
    ward = max(0, floor(num(lo.ward, 0))),       -- Fire Ward Charm level
    -- (M4, DeepdelveKit.lua) Blasting Powder, Prospector's Instinct, the Gnomish Depth Gauge, the
    -- packed Dive Kit (consumables and passives) and the rare node roll
    bombs = max(0, floor(num(lo.bombs, 0))),
    bombR = max(1, floor(num(lo.bombR, 1))),
    sense = max(0, floor(num(lo.sense, 0))),
    senseBonus = max(0, floor(num(lo.senseBonus, 0))),
    gauge = max(0, floor(num(lo.gauge, 0))),
    kit = type(lo.kit) == "table" and lo.kit or {},
    rareChance = max(0, min(1, num(lo.rareChance, 0))),
    rareSure = lo.rareSure and true or false,
  }
end

function DD.NewDive(seed, lo)
  lo = DD.FillLoadout(lo)
  local d = setmetatable({
    seed = floor(num(seed, 1)), lo = lo,
    cell = {}, gen = {}, hp = {}, ladder = {}, loot = {}, seen = {}, events = {},
    pouch = {}, sent = {}, box = { glim = 0, gems = {}, events = 0 }, drops = 0, blocks = 0, swings = 0,
    oil = lo.oil, oilMax = lo.oil, paws = lo.paws, pawsMax = lo.paws, ladders = lo.ladders, trips = lo.cart,
    t = 0, invuln = 0, falling = 0, holding = false, paused = false, done = false,
    kobolds = 0, wver = 0,
  }, Dive)
  for _, fn in ipairs(DD.INIT_HOOKS) do fn(d) end
  planFixed(d)
  local s = lo.start
  if s >= DD.LIFT_FIRST and s <= DD.LIFT_LAST then
    d.cat = { r = DD.BIOMES[s].top, c = 0, face = 1 }
    d.intro, d.ride = N.RIDE, s
  else
    d.cat = { r = 0, c = DD.START_COL, face = 1 }
    d.intro = N.INTRO
  end
  d.startRow = d.cat.r
  d.deep = d.cat.r
  d.maxBiome = DD.BiomeIndex(d.cat.r)
  d:See()
  return d
end

function Dive:Emit(kind, a)
  a = a or {}
  a.kind, a.t = kind, self.t
  local ev = self.events
  ev[#ev + 1] = a
  if #ev > 256 then table.remove(ev, 1) end
  return a
end
function Dive:PopEvents()
  local ev = self.events
  self.events = {}
  return ev
end

---------------------------------------------------------------- cells
function Dive:Cell(r, c)
  if c < 0 or c >= W or r < 0 or r >= ROWS then return BEDROCK end
  local k = floor(r / CH)
  if not self.gen[k] then genChunk(self, k) end
  return self.cell[r * W + c]
end
-- (tests and set pieces) puts a block in a cell
function Dive:SetCell(r, c, id)
  if c < 0 or c >= W or r < 0 or r >= ROWS then return end
  self:Cell(r, c)
  self.cell[idx(r, c)] = id or AIR
  self.hp[idx(r, c)] = nil
end
function Dive:Open(r, c) return self:Cell(r, c) == AIR end
function Dive:Solid(r, c) return self:Cell(r, c) ~= AIR end
function Dive:HasLadder(r, c) return self.ladder[idx(r, c)] and true or false end
-- the cat can rest here: ground below, a ladder in the cell, or the top of a ladder below
function Dive:Supported(r, c)
  if self:Solid(r + 1, c) then return true end
  if self.ladder[idx(r, c)] or self.ladder[idx(r + 1, c)] then return true end
  return false
end
function Dive:HitsFor(id)
  local def = BLOCKS[id]
  if not def then return huge end
  return DD.Hits(def.H, self.lo.power)
end
function Dive:HitsLeft(r, c)
  local id = self:Cell(r, c)
  if id == AIR then return 0 end
  return self:HitsFor(id) - (self.hp[idx(r, c)] or 0)
end
-- a swing takes 1.5 x longer while the cat stands in water
function Dive:Swing()
  local liq = self.liq and self.liq[idx(self.cat.r, self.cat.c)]
  if liq and liq.k == "water" then return self.lo.swing * N.WATER_SLOW end
  return self.lo.swing
end
function Dive:Biome() return DD.BiomeIndex(self.cat.r) end

---------------------------------------------------------------- light
function Dive:LightRadius()
  local r = self.lo.light
  if self.oil < N.LOW_OIL then r = 1 + (r - 1) * max(0, self.oil) / N.LOW_OIL end
  return r
end
-- "lit", "dim" (rock type only), "seen" (remembered) or "dark"
function Dive:LightAt(r, c)
  local dr, dc = r - self.cat.r, c - self.cat.c
  local dist = sqrt(dr * dr + dc * dc)
  local lr = self:LightRadius()
  if dist <= lr then return "lit" end
  if dist <= lr + N.DIM then return "dim" end
  if self.seen[idx(r, c)] then return "seen" end
  return "dark"
end
function Dive:See()
  local lr = self:LightRadius()
  local R = ceil(lr)
  local cr, cc = self.cat.r, self.cat.c
  for r = max(0, cr - R), min(ROWS - 1, cr + R) do
    for c = max(0, cc - R), min(W - 1, cc + R) do
      local dr, dc = r - cr, c - cc
      if dr * dr + dc * dc <= lr * lr then self.seen[idx(r, c)] = true end
    end
  end
end

-- the status strip's line for a cell
function Dive:Describe(r, c)
  if r < 0 or r >= ROWS or c < 0 or c >= W then return "" end
  local light = self:LightAt(r, c)
  if light == "dark" then return "Darkness" end
  local id = self:Cell(r, c)
  local i = idx(r, c)
  -- creatures, falling rock, water, lava and gas (DeepdelveHazards.lua, DeepdelveCreatures.lua)
  if self.DescribeWorld then
    local line = self:DescribeWorld(r, c, id, light)
    if line then return line end
  end
  if id == AIR then
    if self.carts[i] then
      if (self.lo.cart or 0) <= 0 then return "Mine cart. Buy the Mine Cart upgrade to send ore up from here." end
      if self.trips <= 0 then return "Mine cart. Your cat has used all its cart trips this dive." end
      return "Mine cart: click it to send your pouch up (" .. self.trips .. (self.trips == 1 and " trip" or " trips") .. " left)."
    end
    if self.cages[i] then return "Lift cage: " .. DD.BIOMES[self.cages[i]].name end
    local l = self.loot[i]
    if l and #l > 0 and light == "lit" then return "Loose ore: " .. BLOCKS[l[#l]].name .. ". Walk over it to pick it up." end
    if self.ladder[i] then return "Ladder" end
    return "Open tunnel"
  end
  local def = BLOCKS[id]
  if def.kind == "bedrock" then return "Bedrock. Nothing breaks it." end
  if def.sealed then return def.name .. ". " .. (def.hint or "It can't be dug.") end
  if light ~= "lit" and (def.kind == "ore" or def.kind == "gem" or def.hazard or (def.loose and def.base)) then
    -- out of the light only the rock shows, not what is in it
    local rock = BLOCKS[B[def.base or DD.BiomeAt(r).rock[1][1]]]
    return rock.name
  end
  if light ~= "lit" then return def.name end
  local left = self:HitsLeft(r, c)
  local line = string.format("%s: %d %s", def.name, left, left == 1 and "hit" or "hits")
  if def.glim then line = line .. string.format(", %d Glimmer", def.glim) end
  if def.loose then line = line .. ". Loose, it falls when the cell under it opens." end
  if def.tell then line = line .. ". " .. def.tell .. "." end
  if def.worm then line = line .. ". Something wriggles in it." end
  return line
end

---------------------------------------------------------------- the cat moves
function Dive:StartMove(kind, r, c, dur)
  local cat = self.cat
  if c ~= cat.c then cat.face = (c > cat.c) and 1 or -1 end
  self.act = { kind = kind, fr = cat.r, fc = cat.c, r = r, c = c, t = 0, dur = dur }
end

-- the first row from r down where the cat would rest in column c (nil: too far or blocked)
function Dive:LandRow(r, c)
  for k = r, min(ROWS - 1, r + 30) do
    if not self:Open(k, c) then return nil end
    if self:Supported(k, c) then return k end
  end
  return nil
end

function Dive:Deeper(r)
  self.deep = r
  local bi = DD.BiomeIndex(r)
  if bi > self.maxBiome then
    self.maxBiome = bi
    self:Emit("biome", { biome = bi, first = bi > DD.BiomeIndex(self.lo.rec) })
  end
  if r > self.lo.rec and not self.recordSaid then
    self.recordSaid = true
    if self.lo.rec > 0 then self:Emit("record", { row = r }) end
  end
end

function Dive:Pickup()
  local i = idx(self.cat.r, self.cat.c)
  local list = self.loot[i]
  if not list then return end
  while #list > 0 and #self.pouch < self.lo.pouch do
    local id = table.remove(list)
    self.pouch[#self.pouch + 1] = id
    self:Emit("pickup", { block = id, r = self.cat.r, c = self.cat.c, n = #self.pouch })
  end
  if #list == 0 then self.loot[i] = nil end
end

-- the cat counts as being in its own cell and, while it moves, in the cell it moves into: a falling
-- rock, gravel or cooling lava never fills either
function Dive:CatIn(r, c)
  local cat = self.cat
  if cat.r == r and cat.c == c then return true end
  local a = self.act
  return a ~= nil and a.r == r and a.c == c
end

-- a move ended on a cell that filled up on the way: the cat stays where it was, or hops to the
-- nearest safe cell, and as a last resort the block in its own cell breaks
function Dive:MoveBlocked(a)
  local cat = self.cat
  self.path, self.goal, self.dig = nil, nil, nil
  self:Emit("blocked", { r = a.r, c = a.c })
  if self:Open(cat.r, cat.c) then return end
  local to = self.SafeCell and self:SafeCell()
  if to then
    self.falling = 0
    self:StartMove("hop", to[1], to[2], 0.15)
    self:Emit("hop", { r = to[1], c = to[2] })
    return
  end
  local id = self:Cell(cat.r, cat.c)
  self:SetCell(cat.r, cat.c, AIR)
  self.wver = (self.wver or 0) + 1
  self:Emit("shatter", { r = cat.r, c = cat.c, block = id })
end

function Dive:Enter(r, c)
  self.cat.r, self.cat.c = r, c
  if r > self.deep then self:Deeper(r) end
  self:See()
  self:Pickup()
end

-- (test boosts) puts the cat in a cell at once
function Dive:Teleport(r, c)
  self.act, self.dig, self.path, self.goal, self.queued, self.bonk = nil, nil, nil, nil, nil, nil
  self.falling = 0
  self:Cell(r, c)
  self:Enter(r, c)
end

-- breadth-first search over the cells where the cat can rest: walking along floors (and off a
-- ledge if the drop is safe), up and down ladders, and letting go of a ladder. goal(r, c) -> bool.
-- Returns the list of single-cell steps ({} when the cat is there already), or nil.
function Dive:FindPath(goal)
  local cat = self.cat
  local sr, sc = cat.r, cat.c
  if not self:Supported(sr, sc) then return nil end
  if goal(sr, sc) then return {} end
  local lo, hi = max(0, sr - 20), min(ROWS - 1, sr + 24)
  local fallAt = self.lo.fallAt
  local start = idx(sr, sc)
  local prev, via = { [start] = -1 }, {}
  local queue, head = { start }, 1
  local found
  local liq = self.liq
  local function add(r, c, step)
    local i = idx(r, c)
    if prev[i] ~= nil or r < lo or r > hi then return false end
    if liq and liq[i] and liq[i].k == "lava" then return false end
    prev[i] = step.from
    via[i] = step
    queue[#queue + 1] = i
    if goal(r, c) then found = i; return true end
    return false
  end
  while queue[head] and head <= 4000 and not found do
    local cur = queue[head]
    head = head + 1
    local r, c = floor(cur / W), cur % W
    for dc = -1, 1, 2 do
      local nc = c + dc
      if not found and nc >= 0 and nc < W and self:Open(r, nc) then
        local lr = self:LandRow(r, nc)
        if lr and lr - r < fallAt then add(lr, nc, { from = cur, kind = "walk", fr = r, fc = c, r = r, c = nc }) end
      end
    end
    if not found and r - 1 >= 0 and self:Open(r - 1, c) and self.ladder[idx(r - 1, c)] then
      add(r - 1, c, { from = cur, kind = "climb", fr = r, fc = c, r = r - 1, c = c })
    end
    if not found and self:Open(r + 1, c) then
      if self.ladder[idx(r + 1, c)] then
        add(r + 1, c, { from = cur, kind = "down", fr = r, fc = c, r = r + 1, c = c })
      else
        local lr = self:LandRow(r + 1, c)
        if lr and lr - r < fallAt then add(lr, c, { from = cur, kind = "drop", fr = r, fc = c, r = r + 1, c = c }) end
      end
    end
  end
  if not found then return nil end
  local steps, i = {}, found
  while i ~= start do
    local st = via[i]
    table.insert(steps, 1, st)
    i = st.from
  end
  return steps
end

---------------------------------------------------------------- digging
function Dive:BeginDig(r, c)
  local cat = self.cat
  local dr, dc = r - cat.r, c - cat.c
  if abs(dr) + abs(dc) ~= 1 then return false end   -- never diagonally
  local id = self:Cell(r, c)
  if id == AIR then return false end
  if not diggable(BLOCKS[id]) then self:Emit("hard", { r = r, c = c, block = id }); return false end
  -- no digging away the ground under a cat hanging on a ladder
  if dr == 1 and self.ladder[idx(cat.r, cat.c)] then self:Emit("onLadder", { r = r, c = c }); return false end
  if self.dig and self.dig.r == r and self.dig.c == c then return true end
  self.dig = { r = r, c = c, dr = dr, dc = dc, t = 0 }
  if dc ~= 0 then cat.face = dc end
  return true
end

function Dive:Drop(r, c, id)
  local i = idx(r, c)
  local l = self.loot[i] or {}
  l[#l + 1] = id
  self.loot[i] = l
end
-- the pouch slot of the least valuable ore
function Dive:LowestOre()
  local bi, bv
  for k, id in ipairs(self.pouch) do
    local v = glimOf(id)
    if not bv or v < bv then bi, bv = k, v end
  end
  return bi, bv or 0
end
-- the ore lying at (r, c) goes into the pouch, the pouch's cheapest ore lies there instead
function Dive:Swap(r, c, id)
  local l = self.loot[idx(r, c)]
  if not l then return false end
  local at
  for k = #l, 1, -1 do if l[k] == id then at = k; break end end
  local low = self:LowestOre()
  if not at or not low then return false end
  table.remove(l, at)
  local old = self.pouch[low]
  self.pouch[low] = id
  l[#l + 1] = old
  self:Emit("swap", { r = r, c = c, block = id, dropped = old })
  return true
end
function Dive:AddOre(id, r, c)
  if #self.pouch < self.lo.pouch then
    self.pouch[#self.pouch + 1] = id
    self:Emit("ore", { r = r, c = c, block = id, n = #self.pouch })
    return true
  end
  -- the pouch is full: the ore lies where it broke, and the cat asks once (Swap or Leave it)
  self:Drop(r, c, id)
  local _, lowV = self:LowestOre()
  local better = glimOf(id) > lowV
  if self.fullChoice == "swap" and better then return self:Swap(r, c, id) end
  if self.fullChoice then self:Emit("left", { r = r, c = c, block = id }); return false end
  self.pending = { r = r, c = c, block = id }
  self:Emit("full", { r = r, c = c, block = id, default = better and "swap" or "leave" })
  return false
end
-- the answer to "Pouch full": remembered for the rest of the dive
function Dive:Choose(choice)
  if choice ~= "swap" and choice ~= "leave" then return false end
  self.fullChoice = choice
  local p = self.pending
  self.pending = nil
  if p and choice == "swap" then return self:Swap(p.r, p.c, p.block) end
  return true
end

function Dive:Break(r, c, id)
  local def = BLOCKS[id]
  self.cell[idx(r, c)] = AIR
  self.hp[idx(r, c)] = nil
  self.blocks = self.blocks + 1
  self.wver = self.wver + 1
  self:Emit("break", { r = r, c = c, block = id })
  -- a loose block above loses its footing; a pocket lets out its water, gas or lava
  if self.Opened then self:Opened(r, c, id) end
  if def.kind == "ore" then
    self:AddOre(id, r, c)
  elseif def.kind == "gem" then
    self.box.glim = self.box.glim + (def.glim or 0)
    self.box.gems[def.key] = (self.box.gems[def.key] or 0) + 1
    self:Emit("gem", { r = r, c = c, block = id, glim = def.glim })
    if def.find and self.FoundRare then self:FoundRare(def, r, c) end   -- (M4) a rare node
  elseif def.worm then
    self.drops = self.drops + 1
    self:Emit("worm", { r = r, c = c, glim = 1 })
  end
end

function Dive:Hit()
  local dg = self.dig
  local id = self:Cell(dg.r, dg.c)
  local def = BLOCKS[id]
  if id == AIR or not diggable(def) then self.dig = nil; return end
  local i = idx(dg.r, dg.c)
  local hits = self:HitsFor(id)
  local done = (self.hp[i] or 0) + 1
  self.swings = self.swings + 1
  if done >= hits then
    self.dig = nil
    self:Break(dg.r, dg.c, id)
    -- holding on: down follows the cat into the hole, sideways steps in, up stops
    if self.holding and dg.dr >= 0 then
      self.holdDir = { dg.dr, dg.dc }
      self.holdStep = (dg.dr == 0) or nil
    else
      self.holdDir, self.holdStep = nil, nil
    end
  else
    self.hp[i] = done
    self:Emit("hit", { r = dg.r, c = dg.c, block = id, done = done, hits = hits, stage = ceil(3 * done / hits) })
    if not self.holding and not dg.again then self.dig = nil end
    dg.again = nil
  end
end

---------------------------------------------------------------- the mine cart, ladders, stamina
function Dive:SendCart(r, c)
  local cat = self.cat
  if abs(cat.r - r) + abs(cat.c - c) > 1 then self:Emit("far", { r = r, c = c }); return false end
  if self.trips <= 0 then self:Emit("noCart", { r = r, c = c }); return false end
  if #self.pouch == 0 then self:Emit("cartEmpty", { r = r, c = c }); return false end
  local n = #self.pouch
  for _, id in ipairs(self.pouch) do self.sent[#self.sent + 1] = id end
  self.pouch = {}
  self.trips = self.trips - 1
  self:Emit("cart", { r = r, c = c, n = n, left = self.trips })
  return true
end

function Dive:Climb(r, c)
  local cat = self.cat
  if not self:Supported(cat.r, cat.c) then return false end
  self.dig, self.path, self.goal = nil, nil, nil
  local i = idx(r, c)
  if not self.ladder[i] then
    if self.ladders <= 0 then self:Emit("noLadders", { r = r, c = c }); return false end
    self.ladders = self.ladders - 1
    self.ladder[i] = true
    self:Emit("ladder", { r = r, c = c, left = self.ladders })
  end
  self:StartMove("climb", r, c, N.CLIMB)
  return true
end

-- one paw lost (then 1.5 s of safety); at 0 paws the cat is knocked out, unless Ninth Life saves it
function Dive:Hurt(why)
  if self.done or self.invuln > 0 then return false end
  self.paws = self.paws - 1
  self.invuln = N.INVULN
  self.hurtAt = self.t
  self:Emit("hurt", { why = why, paws = self.paws })
  -- (M4, DeepdelveKit.lua) a Field Bandage set to "auto" fires before the knockout
  if self.paws <= 0 and self.SaveFromKO then self:SaveFromKO() end
  if self.paws <= 0 then
    if self.lo.ninth and not self.ninthUsed then
      self.ninthUsed = true
      self.paws = 1
      self:Emit("ninth", {})
    else
      self:Finish("ko")
    end
  end
  return true
end

---------------------------------------------------------------- input
-- a click (or a press, held = true) on cell (c, r)
function Dive:Click(c, r, held, queued)
  if self.done then return false end
  if not queued then self.holding = held and true or false end
  if self.paused or self.intro > 0 then return false end
  c, r = floor(num(c, -1)), floor(num(r, -1))
  if r < 0 or r >= ROWS or c < 0 or c >= W then return false end
  -- the cat is between cells: the click waits until it arrives
  if self.act then self.queued = { c = c, r = r }; return true end
  self.queued = nil
  self.holdDir, self.holdStep = nil, nil
  -- a creature within 2 cells: a bonk (DeepdelveCreatures.lua)
  if self.ClickMob then
    local ok = self:ClickMob(r, c)
    if ok ~= nil then return ok end
  end
  self.bonk = nil
  local cat = self.cat
  local i = idx(r, c)
  local dr, dc = r - cat.r, c - cat.c
  local id = self:Cell(r, c)
  if self.carts[i] and id == AIR then
    if abs(dr) + abs(dc) <= 1 then
      self.dig, self.path, self.goal = nil, nil, nil
      return self:SendCart(r, c)
    end
    return self:GoTo(r, c, { kind = "cart", r = r, c = c })
  end
  if id ~= AIR then
    if not diggable(BLOCKS[id]) then self:Emit("hard", { r = r, c = c, block = id }); return false end
    if abs(dr) + abs(dc) == 1 then
      self.path, self.goal = nil, nil
      if self.dig and self.dig.r == r and self.dig.c == c then self.dig.again = true; return true end
      return self:BeginDig(r, c)
    end
    -- further away: walk to a cell next to it (never diagonal), then dig
    local ladder = self.ladder
    local path = self:FindPath(function(nr, nc)
      if abs(nr - r) + abs(nc - c) ~= 1 then return false end
      return not (nr == r - 1 and ladder[idx(nr, nc)])
    end)
    if not path then self:Emit("noPath", { r = r, c = c }); return false end
    self.dig = nil
    self.path = (#path > 0) and path or nil
    self.goal = { kind = "dig", r = r, c = c }
    return true
  end
  if dr == -1 and dc == 0 then return self:Climb(r, c) end
  if dr == 0 and dc == 0 then self:Pickup(); return true end
  return self:GoTo(r, c)
end

function Dive:GoTo(r, c, goal)
  local tr = r
  while tr < ROWS - 1 and not self:Supported(tr, c) and self:Open(tr + 1, c) do tr = tr + 1 end
  local path = self:FindPath(function(nr, nc) return nr == tr and nc == c end)
  if not path and goal and goal.kind == "cart" then
    path = self:FindPath(function(nr, nc) return abs(nr - r) + abs(nc - c) <= 1 end)
  end
  if not path then self:Emit("noPath", { r = r, c = c }); return false end
  self.dig = nil
  self.path = (#path > 0) and path or nil
  self.goal = goal
  return true
end

function Dive:Release()
  self.holding = false
  self.holdDir, self.holdStep = nil, nil
end

function Dive:Pause(on)
  self.paused = on and true or false
  if self.paused then self:Release() end
end

---------------------------------------------------------------- the clock
-- starts the cat's next action; false when there is nothing to do
function Dive:Next()
  local cat = self.cat
  if not self:Supported(cat.r, cat.c) then
    self.dig, self.bonk = nil, nil
    self:StartMove("fall", cat.r + 1, cat.c, N.FALL)
    return true
  end
  if self.falling > 0 then
    local rows = self.falling
    self.falling = 0
    self:Emit("land", { rows = rows })
    if rows >= self.lo.fallAt then
      self:Hurt("fall")
      if self.done then return false end
    end
  end
  if self.queued then
    local q = self.queued
    self.queued = nil
    self:Click(q.c, q.r, self.holding, true)
    if self.act or self.dig then return true end
  end
  if self.path then
    local st = table.remove(self.path, 1)
    if #self.path == 0 then self.path = nil end
    if st then
      if st.fr ~= cat.r or st.fc ~= cat.c or not self:Open(st.r, st.c)
        or (st.kind == "climb" and not self.ladder[idx(st.r, st.c)]) then
        self.path, self.goal = nil, nil
        self:Emit("blocked", {})
        return false
      end
      if st.kind == "climb" or st.kind == "down" then self:StartMove("climb", st.r, st.c, N.CLIMB)
      elseif st.kind == "drop" then self:StartMove("fall", st.r, st.c, N.FALL)
      else self:StartMove("walk", st.r, st.c, N.WALK) end
      return true
    end
  end
  if self.goal then
    local g = self.goal
    self.goal = nil
    if g.kind == "dig" then return self:BeginDig(g.r, g.c) end
    if g.kind == "cart" then self:SendCart(g.r, g.c) end
    -- (M7) a goal another file knows (DeepdelveSetPieces.lua: the smuggler)
    if DD.GOALS and DD.GOALS[g.kind] then return DD.GOALS[g.kind](self, g) end
    return false
  end
  if self.holding and self.holdDir then
    local dr, dc = self.holdDir[1], self.holdDir[2]
    local nr, nc = cat.r + dr, cat.c + dc
    local id = self:Cell(nr, nc)
    if id == AIR then
      if self.holdStep and dr == 0 then
        self.holdStep = nil
        self:StartMove("walk", nr, nc, N.WALK)
        return true
      end
      self.holdDir = nil
      return false
    end
    self.holdStep = nil
    if diggable(BLOCKS[id]) and self:BeginDig(nr, nc) then return true end
    self.holdDir = nil
  end
  return false
end

-- spends dt seconds on moves and swings (time left over after a step carries into the next)
function Dive:Run(dt)
  local left, guard = dt, 0
  while left > 1e-9 and not self.done and guard < 64 do
    guard = guard + 1
    local a = self.act
    if a then
      local need = a.dur - a.t
      if left + 1e-9 >= need then
        left = left - max(0, need)
        self.act = nil
        if self:Open(a.r, a.c) then
          if a.kind == "fall" then self.falling = self.falling + 1 end
          self:Enter(a.r, a.c)
        else
          self:MoveBlocked(a)
        end
      else
        a.t = a.t + left
        left = 0
      end
    elseif self.dig then
      local dg = self.dig
      local need = self:Swing() - dg.t
      if left + 1e-9 >= need then
        left = left - max(0, need)
        dg.t = 0
        self:Hit()
      else
        dg.t = dg.t + left
        left = 0
      end
    elseif self.bonk and self.falling == 0 and self:Supported(self.cat.r, self.cat.c) then
      -- (with no floor under it the cat falls first: Next() starts the fall and drops the bonk)
      local bk = self.bonk
      local need = self:Swing() - bk.t
      if left + 1e-9 >= need then
        left = left - max(0, need)
        bk.t = 0
        self:BonkHit()
      else
        bk.t = bk.t + left
        left = 0
      end
    elseif not self:Next() then
      break
    end
  end
end

-- one fixed logic tick
function Dive:Step(dt)
  if self.done or self.paused then return false end
  dt = max(0, num(dt, N.STEP))
  -- a release missed outside the playfield never leaves the cat swinging
  if self.holding and self.holdCheck and not self.holdCheck() then self:Release() end
  if self.intro > 0 then
    self.intro = self.intro - dt
    if self.intro <= 0 then
      self.intro, self.ride = 0, nil
      self:Emit("go", {})
    end
    return true
  end
  self.t = self.t + dt
  if self.invuln > 0 then self.invuln = max(0, self.invuln - dt) end
  local before = self.oil
  self.oil = self.oil - dt
  if self.oil <= 0 then
    self.oil = 0
    self:Finish("out")
    return false
  end
  if self.oil < N.LOW_OIL and before >= N.LOW_OIL then self:Emit("lowOil", {}) end
  self:Run(dt)
  -- cave-ins, water, lava, gas and creatures (DeepdelveHazards.lua, DeepdelveCreatures.lua)
  if self.World and not self.done then self:World(dt) end
  return not self.done
end

-- a frame's elapsed time in fixed ticks, at most 4 a frame
function Dive:Advance(elapsed)
  if not self.stepper then
    self.stepper = PG.NewStepper(N.STEP, N.MAX_STEPS)
    self.stepFn = function(s) self:Step(s) end
  end
  return self.stepper:Advance(elapsed, self.stepFn)
end

---------------------------------------------------------------- endings
function Dive:HeadUp()
  if self.done then return nil end
  -- leaving during the cage ride or the first second: nothing was dug, so no clean bonus either
  self.clean = self.intro <= 0 and self.oil >= N.CLEAN_OIL
  self:Finish("headup")
  return self.result
end
-- /reload, logout or a disconnect
function Dive:ForceBank()
  if self.done then return nil end
  self:Finish("logout")
  return self.result
end

function Dive:Finish(kind)
  if self.done then return end
  self.done, self.ending = true, kind
  self.holding = false
  self.dig, self.act, self.path, self.goal, self.queued, self.bonk = nil, nil, nil, nil, nil, nil
  local res = self:Result()
  self.result = res
  self:Emit("end", { result = res })
  if self.onEnd then self.onEnd(self, res) end
end

-- what the dive is worth (design 5.1); M1 counts ore, gems, worms, depth and the record
function Dive:Result()
  local kind, lo = self.ending or "headup", self.lo
  local ko = kind == "ko"
    or (kind == "logout" and (self.paws <= 1 or (self.hurtAt ~= nil and self.t - self.hurtAt < N.RECENT_HURT)))
  local koFactor = ko and N.KO_FACTOR or 1
  local pouchGlim = 0
  for _, id in ipairs(self.pouch) do pouchGlim = pouchGlim + glimOf(id) end
  -- depth pays only for rows the cat went down this dive: a lift stop's own rows are free
  local pouchPart = pouchGlim + self.drops + N.DEPTH_GLIM * max(0, self.deep - self.startRow)
  local sentGlim = 0
  for _, id in ipairs(self.sent) do sentGlim = sentGlim + glimOf(id) end
  local safePart = sentGlim + self.box.glim
  -- the record pays only for rows the cat went down this dive: a lift ride past old ground is free
  local record = 0
  for row = max(lo.runRec, self.startRow) + 1, self.deep do record = record + DD.BiomeValue(DD.BiomeIndex(row)) end
  local events = self.box.events or 0
  local clean = (kind == "headup" and self.clean) and true or false
  local mult = lo.mult * (clean and N.CLEAN_MULT or 1) * (self.chamber and 1.25 or 1)
  local glim = floor((pouchPart * koFactor + safePart + record + events) * mult + 1e-6)
  -- the ore brought home: every block sent up, and the pouch (after a knockout, every other block in the
  -- order it was picked up, so half the pouch's ore and about half its worth, as its Glimmer)
  local kept = {}
  for i, id in ipairs(self.pouch) do
    if not ko or floor(i * koFactor + 1e-9) > floor((i - 1) * koFactor + 1e-9) then kept[#kept + 1] = id end
  end
  local ore, n = {}, 0
  local function add(id)
    local def = BLOCKS[id]
    local key = def.ore or def.key
    ore[key] = (ore[key] or 0) + 1
    n = n + 1
  end
  for _, id in ipairs(kept) do add(id) end
  for _, id in ipairs(self.sent) do add(id) end
  local gems = {}
  for k, v in pairs(self.box.gems) do gems[k] = v end
  -- the rate the drills follow: the haul only (no record, no set pieces), per running minute
  local haulBase = pouchPart * koFactor + safePart
  local rate = haulBase * lo.mult / max(2, self.t / 60)
  local line
  if kind == "ko" then line = string.format(DD.ENDINGS.ko, DD.BiomeAt(self.deep).rescue)
  elseif kind == "headup" then line = clean and DD.ENDINGS.clean or DD.ENDINGS.headup
  elseif kind == "logout" and ko then line = DD.ENDINGS.logoutHurt
  else line = DD.ENDINGS[kind] or DD.ENDINGS.headup end
  return {
    kind = kind, ko = ko, koFactor = koFactor, clean = clean, line = line,
    deep = self.deep, biome = DD.BiomeIndex(self.deep), startRow = self.startRow,
    pouchPart = pouchPart, safePart = safePart, record = record, events = events, mult = mult, glim = glim,
    ore = ore, oreBlocks = n, gems = gems, blocks = self.blocks, runSecs = self.t,
    haulBase = haulBase, rate = rate, newRecord = self.deep > lo.rec, seed = self.seed,
    kobolds = self.kobolds or 0,
  }
end

---------------------------------------------------------------- saved state
local function cnt(v) v = tonumber(v); if not v or v ~= v or v == huge or v < 0 then return 0 end return v end
local function int(v) return floor(cnt(v)) end
local function tbl(t, k) if type(t[k]) ~= "table" then t[k] = {} end return t[k] end

local function defaults()
  local up = {}
  for _, u in ipairs(DD.UPGRADES) do up[u.key] = 0 end
  return {
    v = 1,
    glim = 0, runGlim = 0, lifeGlim = 0,           -- Glimmer now / this run / ever
    up = up,
    lifts = {},                                    -- [biomeIndex] = true, bought this run
    rec = 0, runRec = 0,                           -- deepest row ever / this run
    bestRate = 0,                                  -- Glimmer a minute (the kit keeps the 3 best in pg.best)
    dives = 0,                                     -- seeds the mine
    strata = { n = 0, stones = 0, pts = 0, perks = {} },
    heat = 0, ragClears = 0,
    kit = { "lunch", "bandage", "lamp" }, kitAuto = { bandage = true },
    cab = {}, relics = {}, geo = { perfect = 0, streak = 0, bestStreak = 0, best = {} },
    maps = {}, frags = 0, pirate = 0,
    firsts = {},                                   -- [biomeIndex] = the realm day this cat first reached it (M4)
    uldBest = 0,                                   -- the fastest dive from the surface to Uldaman, in seconds (0: none)
    seen = {},                                     -- [Dive Kit tool] = true once its chat line was shown (M4)
    stats = { dives = 0, blocks = 0, ore = 0, kobolds = 0, ko = 0, secs = 0, geodes = { 0, 0, 0, 0 } },
  }
end
DD.Defaults = defaults

local function perkSpent(perks)
  local n = 0
  for _, p in ipairs(DD.PERKS) do
    for r = 1, min(#p.costs, perks[p.key] or 0) do n = n + p.costs[r] end
  end
  return n
end
DD.PerkSpent = perkSpent

local function trueSet(t, keyOk)
  for k, v in pairs(t) do if v ~= true or not keyOk(k) then t[k] = nil end end
end

local function repair(st)
  st.v = 1
  for _, k in ipairs({ "glim", "runGlim", "lifeGlim", "bestRate", "uldBest" }) do st[k] = cnt(st[k]) end
  for _, k in ipairs({ "rec", "runRec", "dives", "heat", "ragClears", "frags", "pirate" }) do st[k] = int(st[k]) end
  st.rec, st.runRec = min(st.rec, ROWS - 1), min(st.runRec, ROWS - 1)
  st.rec = max(st.rec, st.runRec)
  st.heat, st.pirate = min(st.heat, 10), min(st.pirate, 5)
  local up = tbl(st, "up")
  for k in pairs(up) do if not DD.UPGRADE_BY_KEY[k] then up[k] = nil end end
  for _, u in ipairs(DD.UPGRADES) do up[u.key] = min(u.max, int(up[u.key])) end
  trueSet(tbl(st, "lifts"), function(k) return type(k) == "number" and k >= DD.LIFT_FIRST and k <= DD.LIFT_LAST and k % 1 == 0 end)
  local sa = tbl(st, "strata")
  sa.n, sa.stones, sa.pts = int(sa.n), int(sa.stones), int(sa.pts)
  local perks = tbl(sa, "perks")
  for k, v in pairs(perks) do
    local p = DD.PERK_BY_KEY[k]
    if not p then perks[k] = nil else perks[k] = min(#p.costs, int(v)) end
  end
  sa.pts = min(sa.pts, max(0, sa.stones - perkSpent(perks)))
  local kit = tbl(st, "kit")
  for i = #kit, 1, -1 do if type(kit[i]) ~= "string" then table.remove(kit, i) end end
  while #kit > 4 do table.remove(kit) end
  local auto = tbl(st, "kitAuto")
  for k, v in pairs(auto) do if type(k) ~= "string" or type(v) ~= "boolean" then auto[k] = nil end end
  if st.sellOre ~= nil and type(st.sellOre) ~= "boolean" then st.sellOre = nil end
  trueSet(tbl(st, "cab"), function(k) return type(k) == "string" and (not DD.CRYSTAL_BY_KEY or DD.CRYSTAL_BY_KEY[k] ~= nil) end)
  trueSet(tbl(st, "relics"), function(k) return type(k) == "string" and (not DD.RELIC_BY_KEY or DD.RELIC_BY_KEY[k] ~= nil) end)
  trueSet(tbl(st, "seen"), function(k) return type(k) == "string" end)
  local firsts = tbl(st, "firsts")
  for k, v in pairs(firsts) do
    if type(k) ~= "number" or not DD.BIOMES[k] or not tonumber(v) or tonumber(v) < 0 then firsts[k] = nil else firsts[k] = floor(tonumber(v)) end
  end
  local geo = tbl(st, "geo")
  geo.perfect, geo.streak, geo.bestStreak = int(geo.perfect), int(geo.streak), int(geo.bestStreak)
  local best = tbl(geo, "best")
  for k, v in pairs(best) do
    local n = tonumber(v)
    if not n or n ~= n or n <= 0 or n == math.huge or (DD.GEODE_TIER_BY_KEY and not DD.GEODE_TIER_BY_KEY[k]) then best[k] = nil else best[k] = n end
  end
  geo.bestStreak = max(geo.bestStreak, geo.streak)
  local maps = tbl(st, "maps")
  for i = #maps, 1, -1 do if type(maps[i]) ~= "table" then table.remove(maps, i) end end
  while #maps > 5 do table.remove(maps) end
  local s = tbl(st, "stats")
  for _, k in ipairs({ "dives", "blocks", "ore", "kobolds", "ko", "secs" }) do s[k] = cnt(s[k]) end
  local g = tbl(s, "geodes")
  for i = 1, 4 do g[i] = int(g[i]) end
  for k in pairs(g) do if type(k) ~= "number" or k < 1 or k > 4 or k % 1 ~= 0 then g[k] = nil end end
end
DD.Repair = repair

local function accountDefaults() return { biomeFirst = {}, tutorial = {} } end
local function accountRepair(a)
  trueSet(tbl(a, "biomeFirst"), function(k) return type(k) == "number" and DD.BIOMES[k] ~= nil end)
  trueSet(tbl(a, "tutorial"), function(k) return type(k) == "string" end)
end

-- two cats' Deepdelve (an old split save): the best of records and upgrades, Glimmer added
local function merge(a, b)
  repair(a); repair(b)
  for _, k in ipairs({ "rec", "runRec", "heat", "ragClears", "pirate", "dives", "bestRate" }) do b[k] = max(a[k], b[k]) end
  for _, k in ipairs({ "glim", "runGlim", "lifeGlim", "frags" }) do b[k] = a[k] + b[k] end
  if a.uldBest > 0 and (b.uldBest <= 0 or a.uldBest < b.uldBest) then b.uldBest = a.uldBest end
  for k, v in pairs(a.up) do b.up[k] = max(b.up[k] or 0, v) end
  for _, t in ipairs({ "lifts", "cab", "relics", "seen" }) do for k, v in pairs(a[t]) do if v then b[t][k] = true end end end
  for k, v in pairs(a.firsts) do b.firsts[k] = b.firsts[k] and min(b.firsts[k], v) or v end
  local sa, sb = a.strata, b.strata
  sb.n, sb.stones = max(sa.n, sb.n), max(sa.stones, sb.stones)
  for k, v in pairs(sa.perks) do sb.perks[k] = max(sb.perks[k] or 0, v) end
  sb.pts = max(0, sb.stones - perkSpent(sb.perks))
  b.geo.perfect = max(a.geo.perfect, b.geo.perfect)
  b.geo.bestStreak = max(a.geo.bestStreak, b.geo.bestStreak)
  for k, v in pairs(a.geo.best) do b.geo.best[k] = b.geo.best[k] and min(b.geo.best[k], v) or v end
  for _, m in ipairs(a.maps) do if #b.maps < 5 then b.maps[#b.maps + 1] = m end end
  for _, k in ipairs({ "dives", "blocks", "ore", "kobolds", "ko", "secs" }) do b.stats[k] = a.stats[k] + b.stats[k] end
  for i = 1, 4 do b.stats.geodes[i] = a.stats.geodes[i] + b.stats.geodes[i] end
end
DD.Merge = merge

DD.GAME = PG.Register({
  key = "dd", name = "Deepdelve", field = "dd", account = "dd",
  defaults = defaults, repair = repair, accountDefaults = accountDefaults, accountRepair = accountRepair,
  merge = merge,
  -- (M4 on) Trade Gold, TapCoins, rare finds and chests go through the kit with these caps
  pay = { full = 7200, taper = 0.25, hard = 10800 },
  coins = { day = 40 },
  rare = { day = 2, pity = function(self, st) return 12 - 2 * ((st.strata and st.strata.perks.luck) or 0) end },
  chests = { big = 2, pouches = 5 },
})

function TCF:DeepdelveState(class) return self:PGState("dd", class) end
-- the cat's Deepdelve save if it has one, read raw (nil for a cat that never dived). For tooltips
-- and lines that must not make a save (a Compendium hover)
function TCF:DeepdelvePeek()
  local s = self.db and self.ProfState and self:ProfState()
  local dd = type(s) == "table" and s.dd
  if type(dd) == "table" then return dd end
end
function TCF:DeepdelveAccount() return self:PGAccount("dd") end

---------------------------------------------------------------- upgrades and lifts
-- two significant figures, as TCF:SpeedCost
function DD.Round2(c)
  if c < 10 then return floor(c + 0.5) end
  local p = 10 ^ floor(math.log10(c) - 1)
  return floor(c / p + 0.5) * p
end
function DD.UpgradeCost(key, L)
  local u = DD.UPGRADE_BY_KEY[key]
  if not u or L >= u.max then return nil end
  return DD.Round2(u.base * u.growth ^ L)
end
-- the tier name of a level ("Bronze Pickaxe"), or the upgrade's name
function DD.UpgradeName(key, L)
  local u = DD.UPGRADE_BY_KEY[key]
  if not u then return "" end
  local name = u.name
  for _, t in ipairs(u.tiers or {}) do if (L or 0) >= t[1] then name = t[2] end end
  return name
end

function TCF:DeepdelveUpgradeLevel(key) return self:DeepdelveState().up[key] or 0 end
function TCF:DeepdelveUpgradeCost(key) return DD.UpgradeCost(key, self:DeepdelveUpgradeLevel(key)) end
-- the record gate: this run's record has reached the gate biome (or the cat has found a geode)
function TCF:DeepdelveUpgradeOpen(key)
  local u = DD.UPGRADE_BY_KEY[key]
  if not u then return false end
  local st = self:DeepdelveState()
  if u.gate == nil then return true end
  if u.gate == "geode" then
    local g = st.stats.geodes
    return (g[1] + g[2] + g[3] + g[4]) > 0
  end
  local b = DD.BIOMES[u.gate]
  return b ~= nil and st.runRec >= b.top
end
function TCF:DeepdelveBuy(key)
  local cost = self:DeepdelveUpgradeCost(key)
  if not cost or not self:DeepdelveUpgradeOpen(key) or DD.UPGRADE_BY_KEY[key].later then return false end
  local st = self:DeepdelveState()
  if st.glim < cost then return false end
  st.glim = st.glim - cost
  st.up[key] = st.up[key] + 1
  return true
end

function DD.LiftCost(b) return N.LIFT_BASE * N.LIFT_GROWTH ^ (b - 1) end
function TCF:DeepdelveLiftOpen(b)
  local bio = DD.BIOMES[b]
  return b >= DD.LIFT_FIRST and b <= DD.LIFT_OPEN and bio ~= nil and self:DeepdelveState().runRec >= bio.top
end
function TCF:DeepdelveBuyLift(b)
  local st = self:DeepdelveState()
  if st.lifts[b] or not self:DeepdelveLiftOpen(b) then return false end
  local cost = DD.LiftCost(b)
  if st.glim < cost then return false end
  st.glim = st.glim - cost
  st.lifts[b] = true
  return true
end
function TCF:DeepdelveCanStartAt(b)
  if b == 1 then return true end
  return b <= DD.LIFT_OPEN and self:DeepdelveState().lifts[b] == true
end

---------------------------------------------------------------- a dive for the cat you play
-- kit: what the cat packed for this dive (M4's Dive Kit); kit.rope = Rope Ladders from Skinning
DD.LOADOUT_HOOKS = DD.LOADOUT_HOOKS or {}   -- fn(self, st, lo, kit) on the raw loadout, before it is filled
-- the lantern's seconds from the Oil upgrade alone (the kit's wicks and oil multiply it, DeepdelveKit.lua)
function DD.BaseOil(up)
  return N.OIL + N.OIL_STEP * max(0, floor(num(type(up) == "table" and up.oil, 0)))
end
-- the seconds of oil the cat you play would start a dive with now (the Hub's "How a dive works")
function TCF:DeepdelveStartOil()
  local oil = DD.BaseOil(self:DeepdelveState().up)
  if DD.KitOilMult and self.DeepdelvePackKit then oil = oil * DD.KitOilMult(self:DeepdelvePackKit()) end
  return max(1, oil)
end
function TCF:DeepdelveLoadout(start, kit)
  local st = self:DeepdelveState()
  local up, perks = st.up, st.strata.perks
  local lo = {
    power = DD.Power(up.pick, 1),
    swing = DD.Swing(up.paws),
    oil = DD.BaseOil(up),
    light = N.LIGHT + N.LIGHT_STEP * up.wick,
    pouch = N.POUCH + N.POUCH_STEP * up.pouch + N.DEEP_POCKETS * (perks.deep or 0),
    ladders = N.LADDERS + up.ladder,
    cart = up.cart,
    paws = N.PAWS + up.fur,
    fallAt = N.FALL_HURT + ((up.fur >= 2) and N.SOFT_PAWS or 0),
    rope = type(kit) == "table" and kit.rope and true or false,
    ninth = (perks.ninth or 0) >= 1,
    brawl = N.BRAWL ^ up.brawl,
    ward = up.ward,
    mult = N.LUCK ^ up.luck * (1 + N.STONE * st.strata.stones),
    rec = st.rec, runRec = st.runRec,
    start = start or 1,
  }
  for _, fn in ipairs(DD.LOADOUT_HOOKS) do fn(self, st, lo, kit) end
  return DD.FillLoadout(lo)
end

DD.START_HOOKS = DD.START_HOOKS or {}       -- fn(self, dive, st, class) when a cat's dive starts
-- starts a dive (or gives back the one running). opts.start: a lift stop's biome; opts.seed (tests and
-- /tcf ddseed); opts.kit: the packed Dive Kit (M4 spends it from the trade's stock before passing it)
function TCF:DeepdelveStart(opts)
  opts = opts or {}
  local cur = TCF.ddDive
  if cur and not cur.done then return cur end
  local class = self.tradeClass or self.db.class
  local st = self:DeepdelveState()
  local start = floor(num(opts.start, 1))
  if not self:DeepdelveCanStartAt(start) then start = 1 end
  st.dives = st.dives + 1
  -- (M4) the cat packs its Dive Kit from its own stock (DeepdelveKit.lua) unless one is given
  local kit = opts.kit
  if kit == nil and self.DeepdelvePackKit then kit = self:DeepdelvePackKit() end
  local d = DD.NewDive(opts.seed or PG.Hash(class, st.dives), self:DeepdelveLoadout(start, kit))
  d.class = class
  d.onEnd = function(dive, res) TCF:DeepdelveBank(res, dive.class) end
  for _, fn in ipairs(DD.START_HOOKS) do fn(self, d, st, class) end
  TCF.ddDive = d
  return d
end

DD.BANK_HOOKS = DD.BANK_HOOKS or {}         -- fn(self, st, res, report, recBefore) inside the cat's bank
-- banks a finished dive's result into its cat, once. M1: Glimmer, records and stats.
function TCF:DeepdelveBank(res, class)
  if type(res) ~= "table" or res.banked then return nil end
  res.banked = true
  local function bank(self)
    local st = self:DeepdelveState()
    local g = max(0, floor(num(res.glim, 0)))
    st.glim, st.runGlim, st.lifeGlim = st.glim + g, st.runGlim + g, st.lifeGlim + g
    local deep = max(0, floor(num(res.deep, 0)))
    local before = st.rec
    st.rec, st.runRec = max(st.rec, deep), max(st.runRec, deep)
    local s = st.stats
    s.dives = s.dives + 1
    s.blocks = s.blocks + max(0, num(res.blocks, 0))
    s.ore = s.ore + max(0, num(res.oreBlocks, 0))
    s.secs = s.secs + max(0, num(res.runSecs, 0))
    s.kobolds = s.kobolds + max(0, floor(num(res.kobolds, 0)))
    if res.ko then s.ko = s.ko + 1 end
    if num(res.runSecs, 0) >= N.RATE_SECS and num(res.rate, 0) > 0 then
      self:PGRecordRun("dd", res.rate, res.runSecs)
      st.bestRate = self:PGRef("dd")
    end
    local report = { result = res, glim = g, total = st.glim, rec = st.rec, newRecord = deep > before,
                     bestRate = st.bestRate, class = self.tradeClass or self.db.class }
    -- (M4, DeepdelveRewards.lua) real ore, Trade Gold, rare finds, TapCoins and first reaches
    for _, fn in ipairs(DD.BANK_HOOKS) do fn(self, st, res, report, before) end
    report.total = st.glim
    TCF.ddReport = report
    return report
  end
  if class and class ~= (self.tradeClass or self.db.class) then return self:WithTradeClass(class, bank) end
  return bank(self)
end

-- logout, /reload or a disconnect banks the running dive before the save is written
function TCF:DeepdelveForceBank()
  local d = TCF.ddDive
  if not d or d.done then return nil end
  return d:ForceBank()
end

---------------------------------------------------------------- replaying a mine (test mode)
-- drops a running dive without banking it and starts the mine with this seed (a reported mine can
-- be played again). start: a lift stop's biome, kept only when the cat owns that lift.
function TCF:DeepdelveReplay(seed, start)
  if not self:TestModeOn() then return nil end
  seed = tonumber(seed)
  if not seed or seed ~= seed or seed == huge or seed == -huge then return nil end
  local cur = TCF.ddDive
  if cur and not cur.done then cur.onEnd, cur.done, cur.ending = nil, true, "dropped" end
  TCF.ddDive, TCF.ddReport = nil, nil
  return self:DeepdelveStart({ seed = floor(seed), start = start })
end

-- /tcf ddseed: the seed of this dive (or the last one), to send with a report of a strange mine.
-- In test mode, /tcf ddseed <seed> [lift biome] plays that mine; anywhere else a number is ignored and
-- the command just shows the seed (test mode stays unmentioned, as everywhere outside it).
function TCF:DeepdelveSeedCommand(arg)
  local n, b = tostring(arg or ""):match("^%s*(%-?%d+)%s*(%d*)")
  if n and not self:TestModeOn() then n = nil end
  if not n then
    local d = TCF.ddDive
    if not d then self:Print("Deepdelve: no dive yet this session.", true); return nil end
    self:Print(string.format("Deepdelve: this mine's seed is %d (started at %s).", d.seed,
      DD.BIOMES[d.lo.start] and DD.BIOMES[d.lo.start].name or "the surface"), true)
    return d.seed
  end
  local d = self:DeepdelveReplay(tonumber(n), tonumber(b))
  if d then self:Print(string.format("Test: a dive in mine %d has started.", d.seed), true) end
  return d
end

local slashWrapped = false
local function wrapSlash()
  -- wrapped at login, after every file has added its own commands (like Leaderboard.lua's /tcf top)
  if slashWrapped or not (SlashCmdList and SlashCmdList.TAPCATFOREVER) then return end
  slashWrapped = true
  local inner = SlashCmdList.TAPCATFOREVER
  SlashCmdList.TAPCATFOREVER = function(msg, ...)
    local cmd, arg = (type(msg) == "string" and msg or ""):match("^%s*(%S*)%s*(.-)$")
    if cmd and cmd:lower() == "ddseed" and TCF.db then TCF:DeepdelveSeedCommand(arg); return end
    -- /tcf delve opens Deepdelve (UI_Deepdelve.lua)
    if cmd and cmd:lower() == "delve" and TCF.db and TCF.UI and TCF.UI.DeepdelveOpen then TCF.UI.DeepdelveOpen(); return end
    return inner(msg, ...)
  end
end
DD.WrapSlash = wrapSlash

do
  local f = CreateFrame and CreateFrame("Frame")
  if f then
    pcall(f.RegisterEvent, f, "PLAYER_LOGOUT")   -- pcall: the test mock doesn't list this event
    pcall(f.RegisterEvent, f, "PLAYER_LOGIN")
    f:SetScript("OnEvent", function(_, event)
      if event == "PLAYER_LOGOUT" then pcall(TCF.DeepdelveForceBank, TCF)
      elseif event == "PLAYER_LOGIN" then wrapSlash() end
    end)
  end
  DD.logoutFrame = f
end

---------------------------------------------------------------- test boosts
local function running() local d = TCF.ddDive; return (d and not d.done) and d or nil end
DD.BOOSTS = {
  { "dd_glim", "+1M Glimmer", function(self)
      local st = self:DeepdelveState()
      st.glim, st.runGlim, st.lifeGlim = st.glim + 1e6, st.runGlim + 1e6, st.lifeGlim + 1e6
    end, true },
  { "dd_upmax", "Max every upgrade", function(self)
      local st = self:DeepdelveState()
      for _, u in ipairs(DD.UPGRADES) do st.up[u.key] = u.max end
    end, true },
  { "dd_silver", "Record to Silver Stream Mine", function(self)
      local st = self:DeepdelveState()
      local row = DD.BIOMES[4].bottom
      st.rec, st.runRec = max(st.rec, row), max(st.runRec, row)
      for b = DD.LIFT_FIRST, 4 do st.lifts[b] = true end
    end, true },
  { "dd_lifts", "Every lift stop", function(self)
      local st = self:DeepdelveState()
      local row = DD.BIOMES[DD.LIFT_OPEN].top
      st.rec, st.runRec = max(st.rec, row), max(st.runRec, row)
      for b = DD.LIFT_FIRST, DD.LIFT_OPEN do st.lifts[b] = true end
    end },
  { "dd_replay", "Dive: start this mine again (same seed)", function(self)
      local d = TCF.ddDive
      if not d then return false end
      return self:DeepdelveReplay(d.seed, d.lo.start) ~= nil
    end },
  { "dd_oil", "Dive: refill the lantern", function(self)
      local d = running()
      if not d then return false end
      d.oil = d.oilMax
    end, true },
  { "dd_paws", "Dive: full paws, ladders and cart trips", function(self)
      local d = running()
      if not d then return false end
      d.paws, d.ladders, d.trips = d.pawsMax, d.ladders + 10, max(d.trips, 3)
    end, true },
  { "dd_next", "Dive: drop to the next biome", function(self)
      local d = running()
      if not d then return false end
      local nb = DD.BIOMES[d:Biome() + 1]
      if not nb or nb.chamber then return false end
      if nb.index <= DD.LIFT_LAST then d:Teleport(nb.top, 0) else d:Teleport(nb.top, DD.START_COL) end
    end },
  { "dd_fresh", "Deepdelve: fresh start", function(self)
      local s = self:ProfState()
      s.dd = nil
      TCF.ddDive, TCF.ddReport = nil, nil
      self:DeepdelveState()
    end },
}
if TCF.RegisterTestBoost then
  for _, b in ipairs(DD.BOOSTS) do TCF.RegisterTestBoost("Deepdelve", b[1], b[2], b[3], b[4] and { all = true } or nil) end
end
if TCF.RegisterTestDayReset then
  TCF.RegisterTestDayReset("deepdelve", function(self)
    local st, a = self:DeepdelveState(), self:DeepdelveAccount()
    st.pg.day, st.pg.d, a.pg.day, a.pg.d = nil, {}, nil, {}
  end)
end
if TCF.RegisterTestWeekReset then
  TCF.RegisterTestWeekReset("deepdelve", function(self)
    local st, a = self:DeepdelveState(), self:DeepdelveAccount()
    st.pg.wk, st.pg.w, a.pg.wk, a.pg.w = nil, {}, nil, {}
  end)
end
