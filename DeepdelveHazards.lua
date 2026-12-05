-- TapCatForever: Deepdelve hazards (1.8.0, milestone M3). Frame-free rules, added to the dive object
-- of Deepdelve.lua: cave-ins (loose rock that creaks, falls and lands), water and lava pockets (a
-- small cell automaton: lava next to water turns into obsidian), firedamp gas (the candle lights a
-- fuse, then a blast), the blast itself (also for bombs and Demolitionists later), lava contact and
-- the heat of the Magma Halls and the Molten Core (design 2.4 and 2.5).
--
--   D:World(dt)              one tick of everything here and in DeepdelveCreatures.lua (Dive:Step calls it)
--   D:Opened(r, c, id)       a cell became open: the loose block above may fall, a pocket lets out
--   D:CheckLoose(r, c, chain)  starts the creak of a loose block that lost its support
--   D:Spill(kind, r, c, n)   a water, lava or gas pocket opens at (r, c)
--   D:Blast(r, c, radius, why)  breaks every block but bedrock, hurts the cat and creatures inside
--   D:LiquidAt(r, c) -> "water" | "lava" | nil      D:GasAt(r, c) -> true | nil
-- Liquids, gas and creatures move only within 24 rows of the cat, and a dive holds at most 160
-- liquid and gas cells (a pocket's extra cells are not let out past that).
local ADDON, TCF = ...

local DD = TCF.DD
local PG = TCF.PG
local N = DD.N
local Dive = DD.Dive
local floor, min, max, abs = math.floor, math.min, math.max, math.abs
local W, ROWS = DD.W, DD.ROWS
local B, BLOCKS = DD.B, DD.BLOCKS
local AIR = 0
local function idx(r, c) return r * W + c end

---------------------------------------------------------------- a new dive's hazard state
table.insert(DD.INIT_HOOKS, function(d)
  d.rng = PG.NewRNG(PG.Hash(d.seed, "live"))   -- the dive's own dice: never math.random
  d.creaks, d.creakAt = {}, {}                  -- loose blocks about to fall
  d.falls = {}                                  -- blocks falling: { id, y (top edge, rows), c }
  d.liq, d.gas = {}, {}                         -- [cell] = { k = "water" | "lava", p = pocket } / { p = pocket }
  d.liqN = 0                                    -- liquid and gas cells
  d.pockets = {}                                -- { k, r, c, left, age, n }
  d.wT, d.lT, d.gT = 0, 0, 0
  d.heatT = 0
end)

---------------------------------------------------------------- generation: hazard pockets and settled rock
-- a chunk's own dice for tag: the chunk number goes in before the seed and two draws are thrown away,
-- so neighbouring chunks never start on nearly the same number (a fresh generator's first draw
-- follows its seed closely)
function DD.ChunkRNG(d, tag, k)
  local rng = PG.NewRNG(PG.Hash(tag, k, d.seed))
  rng:Next(); rng:Next()
  return rng
end

local function plainRock(id)
  local def = BLOCKS[id]
  return def and def.kind == "rock" and not def.loose and not def.sealed and not def.hazard and id ~= B.grass
end

-- a loose block over an open cell is made solid when the mine is made: cave-ins only start when the
-- cat (or a blast, a flood or a creature) opens the cell under one. A chunk's last row can't see the
-- next chunk, so its loose blocks are always made solid (the mine is the same in any reading order).
local function settle(d, r, all)
  if r < 0 or r + 1 >= ROWS then return end
  local cell = d.cell
  for c = 1, W - 1 do
    local id = cell[idx(r, c)]
    local def = id and BLOCKS[id]
    if def and def.loose and (all or cell[idx(r + 1, c)] == AIR) then
      cell[idx(r, c)] = B[def.base or DD.BiomeAt(r).rock[1][1]] or B.stone
    end
  end
end

table.insert(DD.GEN_HOOKS, function(d, k, r0, r1)
  local cell = d.cell
  local rng = DD.ChunkRNG(d, "hazard", k)
  -- hazard pockets: single blocks of plain rock, one biome at a time
  local r = r0
  while r <= r1 do
    local bi = DD.BiomeIndex(r)
    local b = DD.BIOMES[bi]
    local rows = {}
    while r <= r1 and DD.BiomeIndex(r) == bi do rows[#rows + 1] = r; r = r + 1 end
    for _, h in ipairs(b.hazards or {}) do
      local id = B[h[1]]
      local n = floor(h[2] * (W - 1) * #rows + rng:Next())
      for _ = 1, n do
        for _ = 1, 8 do
          local rr, cc = rows[rng:Int(1, #rows)], rng:Int(1, W - 1)
          local i = idx(rr, cc)
          -- never at the very top of a biome's lift stop or in the first rows
          if rr > 3 and plainRock(cell[i]) and not d.fixed[i] then cell[i] = id; break end
        end
      end
    end
  end
  -- loose rock with nothing under it settles
  for rr = r0, r1 - 1 do settle(d, rr) end
  settle(d, r1, true)
end)

---------------------------------------------------------------- reading the world
function Dive:LiquidAt(r, c)
  local l = self.liq[idx(r, c)]
  return l and l.k or nil
end
function Dive:GasAt(r, c) return self.gas[idx(r, c)] and true or nil end
local function near(d, r) return abs(r - d.cat.r) <= N.SIM_ROWS end
DD.Near = near

-- a falling block over (r, c)
function Dive:FallAt(r, c)
  for _, f in ipairs(self.falls) do
    if f.c == c then
      local top = floor(f.y + 1e-9)
      if r == top or (r == top + 1 and f.y - top > 1e-6) then return f end
    end
  end
  return nil
end

---------------------------------------------------------------- cave-ins
function Dive:CheckLoose(r, c, chain)
  if r < 1 or c < 1 or c >= W then return false end
  local id = self:Cell(r, c)
  local def = BLOCKS[id]
  if not (def and def.loose) then return false end
  if not self:Open(r + 1, c) then return false end
  local i = idx(r, c)
  if self.creakAt[i] then return false end
  local cr = { i = i, r = r, c = c, id = id, t = chain and N.CHAIN or N.CREAK }
  self.creaks[#self.creaks + 1] = cr
  self.creakAt[i] = cr
  self:Emit("creak", { r = r, c = c, block = id, chain = chain and true or nil })
  return true
end

-- a cell became open: the loose block above may fall, and a hazard block lets out what it held
function Dive:Opened(r, c, id)
  self:CheckLoose(r - 1, c, false)
  local def = BLOCKS[id]
  if def and def.hazard then self:Spill(def.hazard, r, c) end
end

-- the cat is nudged aside by a falling block (to an open cell left or right), or stays
function Dive:Nudge()
  local cat = self.cat
  local first = cat.face or 1
  for _, dc in ipairs({ first, -first }) do
    local nc = cat.c + dc
    if nc >= 1 and nc < W and self:Open(cat.r, nc) and self:LiquidAt(cat.r, nc) ~= "lava" and not self:FallAt(cat.r, nc) then
      self.dig, self.path, self.goal, self.bonk, self.queued, self.holdDir = nil, nil, nil, nil, nil, nil
      self:StartMove("hop", cat.r, nc, 0.15)
      return true
    end
  end
  return false
end

local function stepFalls(d, dt)
  local falls = d.falls
  local k = 1
  while k <= #falls do
    local f = falls[k]
    local gone = false
    local adv = dt / N.ROCK_FALL
    while adv > 1e-9 and not gone do
      local top = floor(f.y + 1e-9)
      local frac = f.y - top
      if frac < 1e-6 then
        f.y = top
        local below = top + 1
        if below >= ROWS or not d:Open(below, f.c) then
          -- it lands: the block is back in the mine, one row or more lower
          local i = idx(top, f.c)
          d.cell[i] = f.id
          d.hp[i] = nil
          d.ladder[i] = nil
          if d.liq[i] then d.liq[i] = nil; d.liqN = d.liqN - 1 end
          if d.gas[i] then d.gas[i] = nil; d.liqN = d.liqN - 1 end
          local l = d.loot[i]
          if l then
            d.loot[i] = nil
            if top > 0 and d:Open(top - 1, f.c) then d.loot[idx(top - 1, f.c)] = l end
          end
          d.wver = d.wver + 1
          d:Emit("rockLand", { r = top, c = f.c, block = f.id, rows = top - f.from })
          gone = true
          break
        end
      end
      local step = min(adv, 1 - (f.y - floor(f.y + 1e-9)))
      if step <= 1e-9 then step = min(adv, 1) end
      f.y = f.y + step
      adv = adv - step
      -- what the block now covers: the cat (a paw, and a nudge aside), creatures (knocked out)
      local t2 = floor(f.y + 1e-9)
      local cover2 = (f.y - t2 > 1e-6) and t2 + 1 or t2
      if not f.hitCat and (d:CatIn(t2, f.c) or d:CatIn(cover2, f.c)) and not (d.act and d.act.kind == "hop") then
        f.hitCat = true
        d:Hurt("rock")
        if d.done then return end
        if not d:Nudge() then
          -- no room to step aside: the block bursts on the cat's helmet
          d:Emit("shatter", { r = cover2, c = f.c, block = f.id })
          gone = true
        end
      end
      if not gone and d.MobsAt then
        for _, m in ipairs(d:MobsAt(cover2, f.c)) do d:KnockOut(m, "rock") end
      end
    end
    if gone then table.remove(falls, k) else k = k + 1 end
  end
end

local function stepCreaks(d, dt)
  local list = d.creaks
  local k = 1
  while k <= #list do
    local cr = list[k]
    cr.t = cr.t - dt
    if cr.t <= 0 then
      table.remove(list, k)
      d.creakAt[cr.i] = nil
      -- still there, still loose and still over an open cell: it falls
      if d.cell[cr.i] == cr.id and d:Open(cr.r + 1, cr.c) then
        d.cell[cr.i] = AIR
        d.hp[cr.i] = nil
        if d.dig and d.dig.r == cr.r and d.dig.c == cr.c then d.dig = nil end
        d.falls[#d.falls + 1] = { id = cr.id, y = cr.r, c = cr.c, from = cr.r }
        d.wver = d.wver + 1
        d:Emit("rockFall", { r = cr.r, c = cr.c, block = cr.id })
        d:CheckLoose(cr.r - 1, cr.c, true)
      end
    else
      k = k + 1
    end
  end
end

---------------------------------------------------------------- pockets: water, lava and gas
function Dive:Spill(kind, r, c, n)
  local rng = self.rng
  local range = (kind == "water" and N.WATER_N) or (kind == "lava" and N.LAVA_N) or N.GAS_N
  n = floor(tonumber(n) or rng:Int(range[1], range[2]))
  local p = { k = kind, r = r, c = c, left = n, n = n, age = 0, cells = 0 }
  self.pockets[#self.pockets + 1] = p
  self:Emit("release", { k = kind, r = r, c = c, n = n })
  self:Pour(p)
  -- a Lava Spawn climbs out of new lava where the biome has them
  if kind == "lava" and self.SpawnMob then
    local bio = DD.BiomeAt(r)
    local mobKey = bio.lavaMob
    if mobKey and rng:Chance(bio.lavaMobChance or 0.5) then self:SpawnMob(mobKey, r, c, { arrive = true, inLava = true }) end
  end
  return p
end

-- a pocket lets out one more cell at its source, while the dive has room
function Dive:Pour(p)
  if p.left <= 0 then return false end
  if self.liqN >= N.LIQ_MAX then p.left = 0; return false end
  local i = idx(p.r, p.c)
  if not self:Open(p.r, p.c) or self.liq[i] then return false end
  if p.k == "gas" then
    if self.gas[i] then return false end
    self.gas[i] = { p = p }
  else
    if self.gas[i] then self.gas[i] = nil; self.liqN = self.liqN - 1 end
    self.liq[i] = { k = p.k, p = p }
  end
  self.liqN = self.liqN + 1
  p.left = p.left - 1
  p.cells = p.cells + 1
  self.wver = self.wver + 1
  return true
end

local function removeLiq(d, i)
  if d.liq[i] then d.liq[i] = nil; d.liqN = d.liqN - 1; d.wver = d.wver + 1 end
end
local function removeGas(d, i)
  if d.gas[i] then d.gas[i] = nil; d.liqN = d.liqN - 1; d.wver = d.wver + 1 end
end

-- the cells of one kind near the cat, bottom row first (a steady order, so a mine plays the same)
local function sortedCells(d, set, kind, up)
  local list = {}
  for i, l in pairs(set) do
    if (not kind or l.k == kind) and near(d, floor(i / W)) then list[#list + 1] = i end
  end
  if up then table.sort(list) else table.sort(list, function(a, b) return a > b end) end
  return list
end

-- lava that touches water turns into obsidian; the water steams away
local function quench(d)
  for _, i in ipairs(sortedCells(d, d.liq, "lava", false)) do
    local l = d.liq[i]
    if l and l.k == "lava" then
      local r, c = floor(i / W), i % W
      for _, o in ipairs({ { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } }) do
        local j = idx(r + o[1], c + o[2])
        local w = d.liq[j]
        if w and w.k == "water" and c + o[2] >= 0 and c + o[2] < W then
          removeLiq(d, j)
          removeLiq(d, i)
          -- where the cat stands (or steps): the lava just cools away
          if not d:CatIn(r, c) then
            d.cell[i] = B.o_obsidian
            d.hp[i] = nil
            if d.Entomb then d:Entomb(r, c) end
          end
          d:Emit("obsidian", { r = r, c = c })
          break
        end
      end
    end
  end
end

-- one flow step of water or lava: down when it can, else sideways
local function flow(d, kind)
  quench(d)
  for _, p in ipairs(d.pockets) do
    if p.k == kind and near(d, p.r) then d:Pour(p) end
  end
  local rng = d.rng
  local moved = false
  for _, i in ipairs(sortedCells(d, d.liq, kind, false)) do
    local l = d.liq[i]
    if l and l.k == kind then
      local r, c = floor(i / W), i % W
      local to
      if r + 1 < ROWS and d:Open(r + 1, c) and not d.liq[idx(r + 1, c)] then
        to = idx(r + 1, c)
      else
        local dir = rng:Chance(0.5) and 1 or -1
        for _, dc in ipairs({ dir, -dir }) do
          local nc = c + dc
          if nc >= 0 and nc < W and d:Open(r, nc) and not d.liq[idx(r, nc)] then
            -- sideways when the cell beside has a drop, or now and then to spread out
            if (r + 1 < ROWS and d:Open(r + 1, nc) and not d.liq[idx(r + 1, nc)]) or rng:Chance(0.5) then
              to = idx(r, nc)
              break
            end
          end
        end
      end
      if to then
        d.liq[i] = nil
        d.liq[to] = l
        if d.gas[to] then removeGas(d, to) end
        moved = true
      end
    end
  end
  if moved then d.wver = d.wver + 1 end
  quench(d)
end

-- gas spreads one cell a step from its pocket (upward first) and drifts up
local function gasStep(d)
  local rng = d.rng
  for _, p in ipairs(d.pockets) do
    if p.k == "gas" and p.left > 0 and near(d, p.r) then
      if not d:Pour(p) then
        -- the source is full: the next cell grows out of the cloud, up first, then sideways, then down
        local best
        for _, i in ipairs(sortedCells(d, d.gas, nil, true)) do
          if d.gas[i].p == p then
            local r, c = floor(i / W), i % W
            for _, o in ipairs({ { -1, 0 }, { 0, 1 }, { 0, -1 }, { 1, 0 } }) do
              local nr, nc = r + o[1], c + o[2]
              local j = idx(nr, nc)
              if nr >= 0 and nc >= 0 and nc < W and d:Open(nr, nc) and not d.gas[j] and not d.liq[j] then best = j; break end
            end
          end
          if best then break end
        end
        if best and d.liqN < N.LIQ_MAX then
          d.gas[best] = { p = p }
          d.liqN = d.liqN + 1
          p.left, p.cells = p.left - 1, p.cells + 1
          d.wver = d.wver + 1
        elseif d.liqN >= N.LIQ_MAX or not best then
          p.left = 0
        end
      end
    end
  end
  -- drifting up, the top of the cloud first
  for _, i in ipairs(sortedCells(d, d.gas, nil, true)) do
    local g = d.gas[i]
    local r, c = floor(i / W), i % W
    local j = idx(r - 1, c)
    if g and r > 0 and d:Open(r - 1, c) and not d.gas[j] and not d.liq[j] and rng:Chance(0.5) then
      d.gas[i] = nil
      d.gas[j] = g
      d.wver = d.wver + 1
    end
  end
end

-- pockets age near the cat: water drains after 8 s, gas fades after 12 s, lava cools after 20 s
local function agePockets(d, dt)
  local list = d.pockets
  local k = 1
  while k <= #list do
    local p = list[k]
    local keep = true
    if near(d, p.r) then
      p.age = p.age + dt
      if p.k == "water" and p.age >= N.WATER_LIFE then
        for i, l in pairs(d.liq) do if l.p == p then removeLiq(d, i) end end
        d:Emit("drain", { r = p.r, c = p.c })
        keep = false
      elseif p.k == "gas" and p.age >= N.GAS_LIFE then
        for i, g in pairs(d.gas) do if g.p == p then removeGas(d, i) end end
        d:Emit("gasFade", { r = p.r, c = p.c })
        keep = false
      elseif p.k == "lava" and p.age >= N.LAVA_COOL then
        p.left = 0
        local still = false
        for i, l in pairs(d.liq) do
          if l.p == p then
            local r, c = floor(i / W), i % W
            if d:CatIn(r, c) then
              still = true   -- the cat stands in it: it cools a moment later
            else
              removeLiq(d, i)
              d.cell[i] = B.magma
              d.hp[i] = nil
              -- a creature in it is pushed out (a Lava Spawn fizzles with its lava)
              if d.Entomb then d:Entomb(r, c) end
            end
          end
        end
        if not still then d:Emit("cool", { r = p.r, c = p.c }); keep = false end
      end
    end
    if keep then k = k + 1 else table.remove(list, k) end
  end
end

---------------------------------------------------------------- firedamp: the fuse and the blast
local function stepGas(d, dt)
  local cat = d.cat
  if not d.fuse then
    local g = d.gas[idx(cat.r, cat.c)]
    if g then
      d.fuse = { t = N.FUSE, r = cat.r, c = cat.c, p = g.p }
      d:Emit("fuse", { r = cat.r, c = cat.c })
    end
  else
    local f = d.fuse
    f.t = f.t - dt
    if f.t <= 0 then
      d.fuse = nil
      -- the whole cloud goes up with it
      for i, g in pairs(d.gas) do
        local r, c = floor(i / W), i % W
        if g.p == f.p or ((r - f.r) ^ 2 + (c - f.c) ^ 2 <= 9) then removeGas(d, i) end
      end
      d:Blast(f.r, f.c, N.BLAST, "gas")
    end
  end
end

-- every block within the radius breaks (not bedrock or sealed rock): ore drops as loot, gems go into
-- the Lockbox, pockets inside let out; the cat and creatures inside are hurt
function Dive:Blast(r, c, radius, why)
  radius = radius or N.BLAST
  self:Emit("blast", { r = r, c = c, radius = radius, why = why })
  local opened, hitMobs = {}, {}
  local R2 = radius * radius + 1
  for dr = -radius, radius do
    for dc = -radius, radius do
      local rr, cc = r + dr, c + dc
      if dr * dr + dc * dc <= R2 and rr >= 0 and rr < ROWS and cc >= 0 and cc < W then
        local id = self:Cell(rr, cc)
        local def = BLOCKS[id]
        local i = idx(rr, cc)
        if id ~= AIR and DD.Diggable(id) then
          self.cell[i] = AIR
          self.hp[i] = nil
          self.blocks = self.blocks + 1
          if self.creakAt[i] then self.creakAt[i].id = -1 end
          if def.kind == "ore" then
            self:Drop(rr, cc, id)
            self:Emit("oreDrop", { r = rr, c = cc, block = id })
          elseif def.kind == "gem" then
            self.box.glim = self.box.glim + (def.glim or 0)
            self.box.gems[def.key] = (self.box.gems[def.key] or 0) + 1
            self:Emit("gem", { r = rr, c = cc, block = id, glim = def.glim })
            if def.find and self.FoundRare then self:FoundRare(def, rr, cc) end   -- (M4) a rare node
          elseif def.worm then
            self.drops = self.drops + 1
          end
          opened[#opened + 1] = { rr, cc, id }
        end
        if self.gas[i] then removeGas(self, i) end
        if self.MobsAt then
          -- once per creature: a big one (a 2 x 2 Molten Giant) covers several cells of the blast
          for _, m in ipairs(self:MobsAt(rr, cc)) do
            if not hitMobs[m] then
              hitMobs[m] = true
              self:KnockOut(m, "blast")
            end
          end
        end
      end
    end
  end
  self.wver = self.wver + 1
  local cat = self.cat
  if (cat.r - r) ^ 2 + (cat.c - c) ^ 2 <= R2 then self:Hurt(why or "blast") end
  if self.done then return opened end
  -- bottom up, so a loose block over a hole checks the hole after it is open
  table.sort(opened, function(a, b) return a[1] > b[1] end)
  for _, o in ipairs(opened) do self:Opened(o[1], o[2], o[3]) end
  return opened
end

---------------------------------------------------------------- lava and heat on the cat
-- the nearest safe cell, upward first: open, no lava, something to stand on, and reached from the
-- cat's cell through open cells (up, down and sideways, lava allowed on the way) without leaving
-- the box 3 rows up, 2 rows down and 3 columns either side, so a hop never goes through rock.
-- The cat's own cell may be solid (a move blocked by rock or gravel): the search starts from it.
local SAFE_UP, SAFE_DOWN, SAFE_SIDE = 3, 2, 3
local SAFE_STEPS = { { -1, 0 }, { 0, -1 }, { 0, 1 }, { 1, 0 } }
function Dive:SafeCell()
  local cat = self.cat
  local cr, cc = cat.r, cat.c
  local best, bs
  local seen = { [idx(cr, cc)] = true }
  local queue, head = { cr, cc }, 1
  while head < #queue do
    local r0, c0 = queue[head], queue[head + 1]
    head = head + 2
    for _, o in ipairs(SAFE_STEPS) do
      local r, c = r0 + o[1], c0 + o[2]
      local dr, dc = r - cr, c - cc
      local i = idx(r, c)
      if not seen[i] and dr >= -SAFE_UP and dr <= SAFE_DOWN and abs(dc) <= SAFE_SIDE
        and r >= 0 and r < ROWS and c >= 0 and c < W and self:Open(r, c) then
        seen[i] = true
        queue[#queue + 1], queue[#queue + 2] = r, c
        if self:LiquidAt(r, c) ~= "lava" and self:Supported(r, c) then
          local score = abs(dr) + abs(dc) + (dr > 0 and 3 or 0) + (dr < 0 and -0.5 or 0)
          if not bs or score < bs then best, bs = { r, c }, score end
        end
      end
    end
  end
  return best
end

function Dive:TouchLava()
  local L = self.lo.ward or 0
  if L > 0 and self.rng:Chance(min(N.WARD_MAX, N.WARD_LAVA * L)) then
    if self.invuln <= 0 then self:Emit("warded", {}) end
    self.invuln = max(self.invuln, 0.5)
  else
    self:Hurt("lava")
    if self.done then return end
  end
  local to = self:SafeCell()
  if to then
    self.dig, self.path, self.goal, self.bonk, self.queued, self.holdDir = nil, nil, nil, nil, nil, nil
    self.falling = 0
    self:StartMove("hop", to[1], to[2], 0.25)
    self:Emit("hop", { r = to[1], c = to[2] })
  else
    -- nowhere to hop (the bottom of a shaft): the lava that caught the cat crusts over at once,
    -- so one pocket costs one paw
    self:CrustPocket(self.liq[idx(self.cat.r, self.cat.c)])
  end
end

-- a lava pocket cools into magma crust now (the cells the cat is in just cool away)
function Dive:CrustPocket(l)
  local p = l and l.p
  if not p then return false end
  p.left = 0
  for i, x in pairs(self.liq) do
    if x.p == p then
      local r, c = floor(i / W), i % W
      removeLiq(self, i)
      if not self:CatIn(r, c) then
        self.cell[i] = B.magma
        self.hp[i] = nil
        if self.Entomb then self:Entomb(r, c) end
      end
    end
  end
  for k, q in ipairs(self.pockets) do if q == p then table.remove(self.pockets, k); break end end
  self:Emit("cool", { r = self.cat.r, c = self.cat.c })
  return true
end

-- a cool cell: water in it or next to it, or obsidian next to it
function Dive:Cool(r, c)
  if self:LiquidAt(r, c) == "water" then return true end
  for _, o in ipairs({ { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } }) do
    local rr, cc = r + o[1], c + o[2]
    if self:LiquidAt(rr, cc) == "water" or self:Cell(rr, cc) == B.o_obsidian then return true end
  end
  return false
end
-- the Fire Ward Charm level that keeps the heat off here (nil: no heat here)
function DD.HeatWard(bi)
  if bi == 8 then return 1 elseif bi == 9 or bi == 10 then return 3 end
  return nil
end

local function stepCat(d, dt)
  local cat = d.cat
  local hopping = d.act and d.act.kind == "hop"
  if not hopping and d:LiquidAt(cat.r, cat.c) == "lava" then d:TouchLava() end
  if d.done then return end
  local need = DD.HeatWard(DD.BiomeIndex(cat.r))
  if need and (d.lo.ward or 0) < need and not d:Cool(cat.r, cat.c) then
    d.heatT = d.heatT + dt
    if d.heatT >= N.HEAT then
      d.heatT = 0
      d:Hurt("heat")
    end
  else
    d.heatT = 0
  end
end

---------------------------------------------------------------- one tick
function Dive:World(dt)
  stepCreaks(self, dt)
  stepFalls(self, dt)
  if self.done then return end
  self.wT = self.wT + dt
  if self.wT >= N.WATER_STEP - 1e-9 then self.wT = self.wT - N.WATER_STEP; flow(self, "water") end
  self.lT = self.lT + dt
  if self.lT >= N.LAVA_STEP - 1e-9 then self.lT = self.lT - N.LAVA_STEP; flow(self, "lava") end
  self.gT = self.gT + dt
  if self.gT >= N.GAS_STEP - 1e-9 then self.gT = self.gT - N.GAS_STEP; gasStep(self) end
  agePockets(self, dt)
  stepGas(self, dt)
  if self.done then return end
  if self.MobsTick then self:MobsTick(dt) end
  if self.done then return end
  stepCat(self, dt)
end

---------------------------------------------------------------- the status strip
function Dive:DescribeWorld(r, c, id, light)
  if light ~= "lit" then return nil end
  if self.MobsAt then
    local m = self:MobsAt(r, c)[1]
    if m then return self:DescribeMob(m) end
  end
  if self:FallAt(r, c) then return "Falling rock. Keep your cat out from under it." end
  if id == AIR then
    local liq = self:LiquidAt(r, c)
    if liq == "water" then return "Water. Your cat swings 1.5 times slower while it stands in water, and it drains in a few seconds." end
    if liq == "lava" then return "Lava. It costs a paw to touch and cools into magma crust after 20 seconds. Water turns it into obsidian." end
    if self:GasAt(r, c) then return "Firedamp. Your candle sets it off 2 seconds after your cat walks in. The blast reaches 2 cells." end
  end
  local cr = self.creakAt[idx(r, c)]
  if cr then return "It creaks. This rock is about to fall." end
  return nil
end
