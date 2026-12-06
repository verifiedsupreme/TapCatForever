-- TapCatForever: Deepdelve creatures (1.8.0, milestone M3). Frame-free rules added to the dive object
-- of Deepdelve.lua (design 2.6): Kobold Vermin and Tunnelers that steal ore, Tunnel Rat Geomancers
-- that turn the cells around the cat into loose gravel, cave and vampire bats drawn to the light, the
-- Shadowforge Ambushers and Dark Iron Taskmasters who throw hammers along their row, and the Lava
-- Spawn that climbs out of new lava in the Cauldron.
--
--   D:SpawnMob(key, r, c, opts) -> mob          D:MobsAt(r, c) -> list      D:KnockOut(mob, why)
--   D:ClickMob(r, c)   a click on a creature within 2 cells starts a bonk (nil: no creature there)
--   D:BonkHit()        the swing lands (Dive:Run calls it when the swing time is up)
--   D:MobsTick(dt)     moves, the 10 Hz AI, touches, hammers and new arrivals (Dive:World calls it)
--   D:Entomb(r, c)     a cell turned solid under a creature: it steps out, or is knocked out
--   DD.Reach(d, r, c)  the cat can reach (r, c) for a bonk: within 2 cells, open ground between
--   DD.ClearLine(d, r0, c0, r1, c1)  every cell between two cells is open (a Geomancer's sight)
-- Creatures are made with the mine (one per chunk at most, in its open pockets) and a few arrive
-- later near the cat: at most one every 20 s, and never with 6 or more about (8 in the Molten Core).
-- Only creatures within 24 rows of the cat move.
-- A creature with def.span = 2 (the Molten Giant) fills 2 x 2 cells: its own cell (bottom left), the cell
-- to its right and the two above. MobsAt, MobIn and bonks count all four; it is only made where all four
-- are open with ground under both bottom cells. Like every creature it does not block the cat's way.
local ADDON, TCF = ...

local DD = TCF.DD
local N = DD.N
local Dive = DD.Dive
local floor, min, max, abs = math.floor, math.min, math.max, math.abs
local W, ROWS = DD.W, DD.ROWS
local B, BLOCKS = DD.B, DD.BLOCKS
local AIR = 0
local function idx(r, c) return r * W + c end
local function sign(x) if x > 0 then return 1 elseif x < 0 then return -1 end return 0 end

table.insert(DD.INIT_HOOKS, function(d)
  d.mobs, d.mobId = {}, 0
  d.hammers = {}
  d.aiT, d.arriveT = 0, 0
end)

---------------------------------------------------------------- making creatures
function Dive:SpawnMob(key, r, c, opts)
  local def = DD.MOBS[key]
  if not def then return nil end
  opts = opts or {}
  self.mobId = self.mobId + 1
  local m = {
    id = self.mobId, key = key, def = def, r = r, c = c, fr = r, fc = c, mt = 0, md = 0,
    hp = def.hits, face = (c < W / 2) and 1 or -1, alive = true, t = 0, cd = 0, flee = 0, out = 0,
    state = "idle", biome = DD.BiomeIndex(r), born = self.t,
  }
  m.name = DD.MobName(key, m.biome)
  self.mobs[#self.mobs + 1] = m
  if opts.arrive then self:Emit("mobArrive", { mob = m, r = r, c = c }) end
  return m
end

-- a cell a creature could stand in when the mine is made (read from the chunk's own cells only)
local function spotOne(d, i, needFloor)
  local cell = d.cell
  if cell[i] ~= AIR or d.carts[i] or d.cages[i] then return false end
  if needFloor then
    local below = cell[i + W]
    if below == nil or below == AIR then return false end
  end
  return true
end
-- a 2 x 2 creature: its cell, the one to its right (both on ground) and the two above, all open
local function spotOk(d, i, needFloor, span)
  if (span or 1) < 2 then return spotOne(d, i, needFloor) end
  if i % W >= W - 2 or floor(i / W) < 1 then return false end
  return spotOne(d, i, needFloor) and spotOne(d, i + 1, needFloor) and spotOne(d, i - W, false) and spotOne(d, i - W + 1, false)
end

table.insert(DD.GEN_HOOKS, function(d, k, r0, r1)
  local b = DD.BiomeAt(floor((r0 + r1) / 2))
  if not b.mobs or b.chamber then return end
  local rng = DD.ChunkRNG(d, "mobs", k)
  if not rng:Chance(b.mobChunk or 0) then return end
  local total = 0
  for _, e in ipairs(b.mobs) do total = total + e[2] end
  local x, key = rng:Next() * total, b.mobs[1][1]
  for _, e in ipairs(b.mobs) do x = x - e[2]; if x < 0 then key = e[1]; break end end
  local def = DD.MOBS[key]
  local spots = {}
  for r = max(r0, 5), r1 - 1 do
    for c = 1, (DD.BiomeAt(r) == b) and W - 1 or 0 do
      if spotOk(d, idx(r, c), not def.fly, def.span) then spots[#spots + 1] = idx(r, c) end
    end
  end
  if #spots == 0 then return end
  local i = spots[rng:Int(1, #spots)]
  d:SpawnMob(key, floor(i / W), i % W)
end)

---------------------------------------------------------------- reading
-- the cell a creature counts as being in (the one it is moving into, past half way)
local function cellOf(m)
  if m.md > 0 and m.mt < m.md * 0.5 then return m.fr, m.fc end
  return m.r, m.c
end
DD.MobCell = cellOf
-- (r, c) is one of the cells creature m fills, counted from (mr, mc) (a 2 x 2 Molten Giant fills 4)
local function covers(m, mr, mc, r, c)
  local s = m.def.span or 1
  if s < 2 then return mr == r and mc == c end
  return r <= mr and r > mr - s and c >= mc and c < mc + s
end
DD.MobCovers = covers

function Dive:MobsAt(r, c)
  local out = {}
  for _, m in ipairs(self.mobs) do
    if m.alive then
      local mr, mc = cellOf(m)
      if covers(m, mr, mc, r, c) then out[#out + 1] = m end
    end
  end
  return out
end

-- the cell of creature m the cat can bonk (nil: none in reach): its own, or the nearest of a big one's
local function reachMob(d, m)
  local mr, mc = cellOf(m)
  local s = m.def.span or 1
  if s < 2 then
    if DD.Reach(d, mr, mc) then return mr, mc end
    return nil
  end
  local cat, br, bc, bd = d.cat, nil, nil, nil
  for r = mr, mr - s + 1, -1 do   -- its feet first on a tie
    for c = mc, mc + s - 1 do
      local dist = max(abs(r - cat.r), abs(c - cat.c))
      if (not bd or dist < bd) and DD.Reach(d, r, c) then br, bc, bd = r, c, dist end
    end
  end
  return br, bc
end
DD.ReachMob = reachMob

-- the cat can bonk a creature in (r, c): at most 2 cells away, and a straight run of open cells
-- (each step one cell closer) leads there from the cat's cell, so never through rock
function DD.Reach(d, r, c)
  local cat = d.cat
  local cr, cc = cat.r, cat.c
  local dr, dc = r - cr, c - cc
  if max(abs(dr), abs(dc)) > N.BONK_RANGE then return false end
  local sr, sc = sign(dr), sign(dc)
  -- ok[a][b]: the cell a rows and b columns toward the creature is reached through open cells
  local ok = { [0] = { [0] = true } }
  for a = 0, abs(dr) do
    ok[a] = ok[a] or {}
    for b = 0, abs(dc) do
      if a > 0 or b > 0 then
        local from = (a > 0 and ok[a - 1][b]) or (b > 0 and ok[a][b - 1])
        ok[a][b] = (from and d:Open(cr + a * sr, cc + b * sc)) and true or false
      end
    end
  end
  return ok[abs(dr)][abs(dc)]
end

-- every cell on the line between two cells (not the ends) is open
function DD.ClearLine(d, r0, c0, r1, c1)
  local n = max(abs(r1 - r0), abs(c1 - c0))
  for k = 1, n - 1 do
    local r = floor(r0 + (r1 - r0) * k / n + 0.5)
    local c = floor(c0 + (c1 - c0) * k / n + 0.5)
    if not d:Open(r, c) then return false end
  end
  return true
end

-- a creature is in (r, c), or on its way into it
function Dive:MobIn(r, c)
  for _, m in ipairs(self.mobs) do
    if m.alive then
      local mr, mc = cellOf(m)
      if covers(m, mr, mc, r, c) or covers(m, m.r, m.c, r, c) then return true end
    end
  end
  return false
end

function Dive:DescribeMob(m)
  local def = m.def
  local left = max(1, math.ceil(m.hp / max(0.1, self.lo.brawl) - 1e-9))
  -- one line in the status strip (about 110 characters at most); how to bonk is in the paws tooltip
  return string.format("%s (%d %s): %s", m.name, left, left == 1 and "bonk" or "bonks", def.tip)
end

---------------------------------------------------------------- moving
local function move(m, r, c, dur)
  m.fr, m.fc = m.r, m.c
  if c ~= m.c then m.face = c > m.c and 1 or -1 end
  m.r, m.c, m.mt, m.md = r, c, 0, dur
end
local function free(d, r, c, m)
  if r < 0 or r >= ROWS or c < 1 or c >= W then return false end
  if not d:Open(r, c) then return false end
  local l = d.liq[idx(r, c)]
  if l and (l.k == "lava") and not (m and m.def.fire) then return false end
  if l and l.k == "water" and m and m.def.fire then return false end
  return true
end
local function standing(d, r, c) return r + 1 >= ROWS or not d:Open(r + 1, c) end

-- one step toward (tr, tc) that brings the creature closer, through open cells
local function toward(d, m, tr, tc, dur, climb)
  local best, bd
  local cur = abs(tr - m.r) + abs(tc - m.c)
  for _, o in ipairs({ { 0, sign(tc - m.c) }, { sign(tr - m.r), 0 }, { 0, -sign(tc - m.c) }, { -sign(tr - m.r), 0 } }) do
    local nr, nc = m.r + o[1], m.c + o[2]
    if (o[1] ~= 0 or o[2] ~= 0) and (climb or o[1] >= 0) and free(d, nr, nc, m) then
      local dist = abs(tr - nr) + abs(tc - nc)
      if dist < cur and (not bd or dist < bd) then best, bd = { nr, nc }, dist end
    end
  end
  if best then move(m, best[1], best[2], dur); return true end
  return false
end

local AI = {}
-- walks the floor and turns at walls; after stealing it runs from the cat
function AI.walker(d, m)
  local dir = m.face
  if m.flee > 0 then dir = (m.c >= d.cat.c) and 1 or -1 end
  local nc = m.c + dir
  local step = m.def.step * (m.flee > 0 and 0.6 or 1)
  if free(d, m.r, nc, m) and (standing(d, m.r, nc) or (free(d, m.r + 1, nc, m) and standing(d, m.r + 1, nc))) then
    move(m, m.r, nc, step)
  else
    m.face = -dir
  end
end
-- the Geomancer sees the cat: within its range, and nothing but open cells between them
local function sees(d, m)
  local cat = d.cat
  return max(abs(cat.r - m.r), abs(cat.c - m.c)) <= m.def.range and DD.ClearLine(d, m.r, m.c, cat.r, cat.c)
end
-- stands still; every 6 s while it sees the cat it glows for 1 s, then turns an open cell beside the
-- cat into gravel: a wall that hems the cat in, never a rock on its head (the cell under the gravel is
-- solid, so it only falls when that cell is dug out later)
function AI.caster(d, m, step)
  local cat = d.cat
  local def = m.def
  if m.state == "glow" then
    m.t = m.t + step
    if m.t >= def.glow then
      m.state, m.t = "idle", 0
      if not sees(d, m) then return end
      local face = cat.face or 1
      for _, dc in ipairs({ face, -face }) do
        local r, c = cat.r, cat.c + dc
        local i = idx(r, c)
        if r >= 1 and c >= 1 and c < W and d:Open(r, c) and not d:Open(r + 1, c) and not d:CatIn(r, c)
          and not d.liq[i] and not d.carts[i] and not d.cages[i] and not d.ladder[i]
          and not d:MobIn(r, c) and not d:FallAt(r, c) then
          d.cell[i] = B.gravel
          d.hp[i] = nil
          if d.gas[i] then d.gas[i] = nil; d.liqN = d.liqN - 1 end
          d.wver = d.wver + 1
          d:Emit("gravel", { r = r, c = c, from = m })
          break
        end
      end
    end
    return
  end
  if sees(d, m) then
    m.t = m.t + step
    if m.t >= def.every then
      m.state, m.t = "glow", 0
      m.face = cat.c >= m.c and 1 or -1
      d:Emit("cast", { mob = m, r = m.r, c = m.c })
    end
  end
end
-- flies through open cells, closes in on a cat within 4 cells, flees after a bite
function AI.flyer(d, m)
  local cat = d.cat
  local def = m.def
  if m.flee > 0 then
    local tr, tc = m.r - 3 * sign(cat.r - m.r + 0.1), m.c - 3 * sign(cat.c - m.c + 0.1)
    if toward(d, m, tr, tc, def.step, true) then return end
  elseif abs(cat.r - m.r) + abs(cat.c - m.c) <= def.chase then
    if toward(d, m, cat.r, cat.c, def.step, true) then return end
  end
  local o = ({ { 0, 1 }, { 0, -1 }, { 1, 0 }, { -1, 0 } })[d.rng:Int(1, 4)]
  if free(d, m.r + o[1], m.c + o[2], m) then move(m, m.r + o[1], m.c + o[2], def.step) end
end
-- patrols its ledge (never steps off it); when the cat is in its row in sight, winds up and throws
function AI.thrower(d, m, step)
  local cat = d.cat
  local def = m.def
  -- (M7) an Anvilrage Guardsman throws def.burst hammers in a row, 0.4 s apart, after one wind up
  if m.state == "windup" or m.state == "again" then
    m.t = m.t + step
    if m.t >= (m.state == "again" and 0.4 or def.windup) then
      m.shots = (m.shots or 0) + 1
      if def.burst and m.shots < def.burst then m.state, m.t = "again", 0
      else m.state, m.t, m.cd = "idle", 0, def.cool end
      local h = { x = m.c, r = m.r, dir = m.face, from = m }
      d.hammers[#d.hammers + 1] = h
      d:Emit("throw", { mob = m, r = m.r, c = m.c, dir = m.face })
    end
    return
  end
  local dc = cat.c - m.c
  if m.cd <= 0 and cat.r == m.r and dc ~= 0 and abs(dc) <= def.range then
    local clear = true
    for c = m.c + sign(dc), cat.c - sign(dc), sign(dc) do
      if not d:Open(m.r, c) then clear = false; break end
    end
    if clear then
      m.state, m.t, m.face, m.shots = "windup", 0, sign(dc), 0
      d:Emit("windup", { mob = m, r = m.r, c = m.c })
      return
    end
  end
  local nc = m.c + m.face
  if free(d, m.r, nc, m) and standing(d, m.r, nc) then move(m, m.r, nc, def.step) else m.face = -m.face end
end
-- crawls after the cat (it can climb), never through water; after a burn it backs off a moment
function AI.chaser(d, m)
  local cat = d.cat
  if m.flee > 0 then
    toward(d, m, m.r - 3 * sign(cat.r - m.r + 0.1), m.c - 3 * sign(cat.c - m.c + 0.1), m.def.step, true)
    return
  end
  toward(d, m, cat.r, cat.c, m.def.step, true)
end

-- (M7, DeepdelveDeep.lua) the deep halls' creatures add their own kinds and use the same moves
DD.MOB_AI = AI
DD.MobMove, DD.MobFree, DD.MobStanding, DD.MobToward = move, free, standing, toward

---------------------------------------------------------------- knocked out
function Dive:KnockOut(m, why)
  if not m.alive then return end
  m.alive = false
  for k, x in ipairs(self.mobs) do if x == m then table.remove(self.mobs, k); break end end
  local def = m.def
  local ev = { mob = m, why = why, r = m.r, c = m.c, glim = 0 }
  -- burned in lava or fizzled out: nothing left to drop
  if why ~= "lava" and why ~= "fizzle" then
    local r, c = m.r, m.c
    ev.glim = def.glim or 0
    self.drops = self.drops + ev.glim
    if def.candle and self.rng:Chance(def.candle) then
      self.oil = self.oil + N.CANDLE
      self.oilMax = max(self.oilMax, self.oil)
      ev.candle = N.CANDLE
    end
    if m.stolen then
      if #self.pouch < self.lo.pouch then
        self.pouch[#self.pouch + 1] = m.stolen
        ev.back = m.stolen
      else
        self:Drop(r, c, m.stolen)
        ev.dropped = m.stolen
      end
      m.stolen = nil
    end
    if def.ore and self.rng:Chance(def.ore[3]) then
      local id = B[def.ore[1]]
      for _ = 1, def.ore[2] do self:Drop(r, c, id) end
      ev.ore, ev.oreN = id, def.ore[2]
    end
    if m.key == "kobold" then self.kobolds = self.kobolds + 1 end
    -- a rare find for the cat's Bag: only while the day still has finds left (lo.geoRare), its tier
    -- rolled for the depth it fell at, and capped again at banking like every other find
    if def.rare and self.lo.geoRare and self.rng:Chance(def.rare) then
      ev.find = def.find or DD.RollFind(self.rng, DD.BiomeIndex(r))
      if ev.find then
        self.finds = self.finds or {}
        self.finds[#self.finds + 1] = ev.find
      end
    end
    self.wver = self.wver + 1
  end
  self:Emit("mobKO", ev)
  if ev.find then self:Emit("rare", { r = ev.r, c = ev.c, find = ev.find }) end
end

-- a cell turned solid (lava cooled into crust or obsidian): a creature in it steps out to an open
-- cell beside it, and one that can't is knocked out with nothing to drop (a Lava Spawn fizzles)
function Dive:Entomb(r, c)
  local list = {}
  for _, m in ipairs(self.mobs) do
    if m.alive and m.r == r and m.c == c then list[#list + 1] = m end
  end
  for _, m in ipairs(list) do
    local out
    if not m.def.fire then
      for _, o in ipairs({ { -1, 0 }, { 0, 1 }, { 0, -1 }, { 1, 0 } }) do
        if free(self, r + o[1], c + o[2], m) then out = o; break end
      end
    end
    if out then move(m, r + out[1], c + out[2], 0.15)
    else self:KnockOut(m, m.def.fire and "fizzle" or "lava") end
  end
end

---------------------------------------------------------------- bonks
function Dive:ClickMob(r, c)
  local m = self:MobsAt(r, c)[1]
  if not m then return nil end
  local cat = self.cat
  local mr, mc = reachMob(self, m)
  if not mr then return nil end
  self.dig, self.path, self.goal = nil, nil, nil
  if self.bonk and self.bonk.m == m then return true end
  self.bonk = { m = m, t = 0, dr = sign(mr - cat.r), dc = sign(mc - cat.c) }
  if mc ~= cat.c then cat.face = sign(mc - cat.c) end
  return true
end

function Dive:BonkHit()
  local bk = self.bonk
  local m = bk and bk.m
  local cat = self.cat
  self.swings = self.swings + 1
  if not (m and m.alive) or not reachMob(self, m) then
    self.bonk = nil
    self:Emit("miss", { r = m and m.r or cat.r, c = m and m.c or cat.c })
    return
  end
  m.hp = m.hp - self.lo.brawl
  self:Emit("bonk", { mob = m, r = m.r, c = m.c, hp = m.hp })
  if m.hp <= 1e-9 then
    self.bonk = nil
    self:KnockOut(m, "bonk")
    return
  end
  -- a knock back for the Lava Spawn, a fright for a bat
  if m.def.knock then
    local nr, nc = m.r + sign(m.r - cat.r), m.c + sign(m.c - cat.c)
    if (nr ~= m.r or nc ~= m.c) and free(self, nr, nc, m) then move(m, nr, nc, 0.15) end
  end
  if not self.holding then self.bonk = nil end
  local tr, tc = reachMob(self, m)
  bk.dr, bk.dc = sign((tr or m.r) - cat.r), sign((tc or m.c) - cat.c)
end

---------------------------------------------------------------- touching the cat
local function touch(d, m)
  local cat = d.cat
  local mr, mc = cellOf(m)
  if mr ~= cat.r or mc ~= cat.c then return end
  local def = m.def
  if def.steal then
    if not m.stolen and m.flee <= 0 and #d.pouch > 0 then
      m.stolen = table.remove(d.pouch)
      m.flee = N.FLEE * 2
      d:Emit("steal", { mob = m, r = mr, c = mc, block = m.stolen, shout = def.shout })
    end
  elseif def.bite then
    if m.flee <= 0 then
      d:Hurt("bat")
      m.flee = N.FLEE
    end
  elseif def.fire then
    if m.flee <= 0 then
      d:Hurt("fire")
      m.flee = N.FLEE
    end
  end
end

---------------------------------------------------------------- hammers
local function stepHammers(d, dt)
  local cat = d.cat
  local list = d.hammers
  local k = 1
  while k <= #list do
    local h = list[k]
    local gone = false
    local before = floor(h.x + 0.5)
    h.x = h.x + h.dir * N.HAMMER_SPEED * dt
    local now = floor(h.x + 0.5)
    for c = before, now, h.dir do
      if c ~= before or c == now then
        if c < 0 or c >= W or not d:Open(h.r, c) then
          d:Emit("clang", { r = h.r, c = c - h.dir })
          gone = true
          break
        end
        if cat.r == h.r and cat.c == c and not (d.act and d.act.kind == "hop") then
          d:Hurt("hammer")
          d:Emit("hammerHit", { r = h.r, c = c })
          gone = true
          break
        end
      end
    end
    if gone then table.remove(list, k) else k = k + 1 end
    if d.done then return end
  end
end

---------------------------------------------------------------- new arrivals
local function alive(d)
  local n = 0
  for _, m in ipairs(d.mobs) do if DD.Near(d, m.r) then n = n + 1 end end
  return n
end
-- who may arrive in biome b, weighted: bats come to the light, so a brighter lantern brings more of them
function DD.ArrivalWeights(d, b)
  local list, total = {}, 0
  for _, e in ipairs(b.mobs or {}) do
    if not (DD.MOBS[e[1]] or {}).noArrive then
      local w = e[2] * ((e[1] == "bat") and d:LightRadius() / 2 or 1)
      list[#list + 1] = { e[1], w }
      total = total + w
    end
  end
  return list, total
end
local function arrive(d)
  local cat = d.cat
  local b = DD.BiomeAt(cat.r)
  if not b.mobs or cat.r < 5 then return end
  local cap = (DD.BiomeIndex(cat.r) >= 9) and N.MOB_MAX_MC or N.MOB_MAX
  if alive(d) >= cap then return end
  local rng = d.rng
  if not rng:Chance(N.ARRIVE_CHANCE) then return end
  local list, total = DD.ArrivalWeights(d, b)
  if #list == 0 then return end
  local x, key = rng:Next() * total, list[1][1]
  for _, e in ipairs(list) do x = x - e[2]; if x < 0 then key = e[1]; break end end
  local def = DD.MOBS[key]
  local spots = {}
  for r = max(5, cat.r - 3), min(ROWS - 2, cat.r + 8) do
    for c = 1, W - 1 do
      if abs(r - cat.r) + abs(c - cat.c) >= 4 and d:Open(r, c) and not d.liq[idx(r, c)] and not d.gas[idx(r, c)]
        and not d.carts[idx(r, c)] and not d.cages[idx(r, c)] and (def.fly or standing(d, r, c)) then
        spots[#spots + 1] = idx(r, c)
      end
    end
  end
  if #spots == 0 then return end
  local i = spots[rng:Int(1, #spots)]
  d:SpawnMob(key, floor(i / W), i % W, { arrive = true })
end

---------------------------------------------------------------- one tick
function Dive:MobsTick(dt)
  self.aiT = self.aiT + dt
  local ai = false
  if self.aiT >= N.AI - 1e-9 then self.aiT = self.aiT - N.AI; ai = true end
  local list = self.mobs
  local k = 1
  while k <= #list do
    local m = list[k]
    if DD.Near(self, m.r) then
      local def = m.def
      if m.md > 0 then
        m.mt = m.mt + dt
        if m.mt >= m.md then m.mt, m.md, m.fr, m.fc = 0, 0, m.r, m.c end
      end
      if m.flee > 0 then m.flee = max(0, m.flee - dt) end
      if m.cd > 0 then m.cd = max(0, m.cd - dt) end
      -- water and lava
      local l = self.liq[idx(m.r, m.c)]
      if def.fire then
        if l and l.k == "lava" then m.out = 0 else m.out = m.out + dt end
      end
      if l and l.k == "water" and not def.fly then
        self:KnockOut(m, "water")
      elseif l and l.k == "lava" and not def.fire and not def.fly then
        self:KnockOut(m, "lava")
      elseif def.fizzle and m.out >= def.fizzle then
        self:KnockOut(m, "fizzle")
      else
        if ai and m.md == 0 then
          if not def.fly and def.kind ~= "chaser" and not standing(self, m.r, m.c) then
            move(m, m.r + 1, m.c, N.FALL)
          else
            AI[def.kind](self, m, N.AI)
          end
        end
        if m.alive then touch(self, m) end
      end
      if self.done then return end
    end
    if list[k] == m then k = k + 1 end
  end
  stepHammers(self, dt)
  if self.done then return end
  self.arriveT = self.arriveT + dt
  if self.arriveT >= N.ARRIVE then
    self.arriveT = 0
    arrive(self)
  end
end

---------------------------------------------------------------- test boosts (M3)
local function running() local d = TCF.ddDive; return (d and not d.done) and d or nil end
-- the biome's own rock for a hazard block (the upper mines borrow stone's)
local function hazardRock(r)
  local key = DD.BiomeAt(r).rock[1][1]
  if B["water_" .. key] then return key end
  return "stone"
end
local function jump(self, bi)
  local d = running()
  if not d then return false end
  local b = DD.BIOMES[bi]
  d:Teleport(b.top, 0)
  return true
end
DD.HAZARD_BOOSTS = {
  { "dd_cauldronrec", "Record to the Cauldron, lifts to it", function(self)
      local st = self:DeepdelveState()
      local row = DD.BIOMES[6].bottom
      st.rec, st.runRec = max(st.rec, row), max(st.runRec, row)
      for b = DD.LIFT_FIRST, 6 do st.lifts[b] = true end
    end, true },
  { "dd_uldaman", "Dive: jump to Uldaman", function(self) return jump(self, 5) end },
  { "dd_cauldron", "Dive: jump to the Cauldron", function(self) return jump(self, 6) end },
  { "dd_kobold", "Dive: a creature of this depth next to your cat", function(self)
      local d = running()
      if not d then return false end
      local cat = d.cat
      local b = DD.BiomeAt(cat.r)
      local key = (b.mobs and b.mobs[1] and b.mobs[1][1]) or "kobold"
      local floorId = B[DD.BiomeAt(cat.r).floor] or B.stone
      -- a walker gets ground under its cell (a bat flies)
      local function ground(c)
        if key ~= "bat" and cat.r + 1 < ROWS and d:Open(cat.r + 1, c) then d:SetCell(cat.r + 1, c, floorId) end
      end
      -- an open cell in the cat's row it can bonk (within reach, open ground between them)
      for _, dc in ipairs({ 2, -2, 1, -1 }) do
        local c = cat.c + dc
        if c >= 1 and c < W and d:Open(cat.r, c) and DD.Reach(d, cat.r, c) then
          ground(c)
          d.wver = d.wver + 1
          return d:SpawnMob(key, cat.r, c, { arrive = true }) ~= nil
        end
      end
      -- none (a one-wide shaft): dig out a cell 2 away and the cell between it and the cat
      local c = (cat.c < W - 2) and cat.c + 2 or cat.c - 2
      local mid = cat.c + sign(c - cat.c)
      d:SetCell(cat.r, c, AIR)
      if not d:Open(cat.r, mid) then d:SetCell(cat.r, mid, AIR) end
      ground(c)
      ground(mid)
      d.wver = d.wver + 1
      return d:SpawnMob(key, cat.r, c, { arrive = true }) ~= nil
    end },
  { "dd_hazards", "Dive: hazard blocks around your cat", function(self)
      local d = running()
      if not d then return false end
      local cat = d.cat
      local rock = hazardRock(cat.r)
      local put = 0
      local function set(r, c, key)
        -- rock or an open cell (never the cat's own, or a creature's), so there is always room
        if c >= 1 and c < W and r >= 1 and r < ROWS - 1 and not d:CatIn(r, c) and not d:MobIn(r, c)
          and (d:Open(r, c) or DD.Diggable(d:Cell(r, c))) then
          d:SetCell(r, c, B[key .. "_" .. rock]); put = put + 1
        end
      end
      set(cat.r, cat.c - 1, "water")
      set(cat.r, cat.c + 1, "gas")
      set(cat.r + 1, cat.c - 1, "hot")
      set(cat.r - 1, cat.c + 1, "loose")
      set(cat.r - 1, cat.c - 1, "loose")
      d.wver = d.wver + 1
      return put > 0
    end },
  { "dd_lastpaw", "Dive: down to the last paw", function(self)
      local d = running()
      if not d then return false end
      d.paws, d.invuln = 1, 0
    end },
  { "dd_calm", "Dive: send the creatures away", function(self)
      local d = running()
      if not d then return false end
      d.mobs, d.hammers, d.arriveT = {}, {}, 0
    end },
}
if TCF.RegisterTestBoost then
  for _, b in ipairs(DD.HAZARD_BOOSTS) do TCF.RegisterTestBoost("Deepdelve", b[1], b[2], b[3], b[4] and { all = true } or nil) end
end
