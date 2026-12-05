-- TapCatForever: Cross-Pollination's flower bed (1.8.0), frame-free so the lupa harness can play a
-- whole round without a frame. UI_Grove.lua draws it; Grove.lua turns a finished bed into rewards.
--
-- Play: a fuzzy bumblebee follows the cursor on a spring (a little lag, so it has weight). There is
-- no clicking. Glowing flowers have pollen: hover over one to collect a load, then hover over a
-- glowing flower of the same colour to pollinate it. Loads fade (6 s, slower with Sweet Nectar).
-- Carrying one species' pollen to another species is a cross (2 a round, +1 with the Wildflower
-- Meadow); the Hybrid Journal's pairs make rare herbs. Wasps knock a load off, gusts push the bee,
-- Felwood Hornets chase it and rotting Plaguebloom spoils pollen. A round lasts 45 seconds.
--
-- API (TCF.GV)
--   GV.BW, GV.BH                    the bed's size in its own units (pixels of the drawn field)
--   GV.NewBed(opts) -> bed           opts: bed (a GV.BEDS row), species = { seed keys } (2 or 3),
--                                    seed (number: the same seed always gives the same bed), up =
--                                    { sweet, bigger, magnet, waggle, smoke, meadow, golden, hive }
--   bed:SetCursor(x, y)              where the bee flies to (bed units; nil keeps the last target)
--   bed:Begin()                      starts the clock (the round runs GV.ROUND_SECS)
--   bed:Step(dt)                     moves everything on by dt seconds (call at 30-60 Hz)
--   bed:Done() -> bool               bed:Left() -> seconds left
--   bed:Result() -> r                { pol, helper, polVal, golden, crossN, tripleN, crosses = { {a, b, c} },
--                                      lost, faded, chainBest, comboCap, secs, full, score }
--   bed:Action(f) -> kind, secs      what hovering flower f would do now ("collect", "pol", "cross",
--                                    "triple", "gold", "collect_gold", "collect_hybrid") and how long it takes
--   bed.events                       a list the UI empties: { kind, x, y, ... } (collect, pol, cross,
--                                    triple, gold, knock, dodge, spoil, fade, gust, gustwarn, calm,
--                                    golden, helper, start, done)
--   bed.bee { x, y, vx, vy }  bed.flowers[i] { x, y, sp, state "glow" | "rest" | "bloom", golden,
--   hybrid }  bed.loads[i] { sp, age, life, golden, hybrid }  bed.wasps[i] { x, y, hornet }
--   bed.plague[i] { x, y, r }  bed.smoke { x, y, used }  bed.gust { dir, warn, on }  bed.helper
--   bed.hover (flower index or "smoke" or "start"), bed.hoverFrac (0-1)
local ADDON, TCF = ...
local floor, min, max, sqrt, abs = math.floor, math.min, math.max, math.sqrt, math.abs
local sin, cos, pi = math.sin, math.cos, math.pi

local GV = TCF.GV
GV.BW, GV.BH = 620, 400
GV.FLOWER_R, GV.BEE_R, GV.WASP_R = 24, 13, 13
GV.TOP = 34                       -- the HUD strip at the top of the bed: no flowers there
GV.START_X, GV.START_Y = 310, 215 -- the hover-to-start ring
-- the daisy and the line of text under it, which flowers are kept clear of
GV.START_CLEAR = { { x = 310, y = 215 }, { x = 255, y = 268 }, { x = 365, y = 268 } }
GV.START_SECS = 0.6

local Bed = {}
Bed.__index = Bed

local function d2(ax, ay, bx, by) local dx, dy = ax - bx, ay - by; return dx * dx + dy * dy end
local function ev(self, kind, x, y, a, b)
  local e = self.events
  if #e < 64 then e[#e + 1] = { kind = kind, x = x, y = y, a = a, b = b } end
end

---------------------------------------------------------------- the layout
-- n points at least minDist apart and at least avoidR from every point of `avoid` (default
-- minDist * 0.7); a crowded bed relaxes both a little (`hard`: avoidR never relaxes)
local function place(self, n, minDist, avoid, avoidR, hard)
  local rng = self.rng
  local pts = {}
  local W, H, M = GV.BW, GV.BH, 46
  local dist, far = minDist, avoidR or minDist * 0.7
  local tries = 0
  while #pts < n and tries < 4000 do
    tries = tries + 1
    if tries % 300 == 0 then dist, far = dist * 0.9, hard and far or far * 0.9 end
    local x, y = rng:Range(M, W - M), rng:Range(GV.TOP + M - 8, H - M)
    local ok = true
    for _, p in ipairs(pts) do if d2(x, y, p.x, p.y) < dist * dist then ok = false; break end end
    if ok and avoid then for _, p in ipairs(avoid) do if d2(x, y, p.x, p.y) < far * far then ok = false; break end end end
    if ok then pts[#pts + 1] = { x = x, y = y } end
  end
  return pts
end

function GV.NewBed(opts)
  opts = opts or {}
  local bed = opts.bed or GV.BEDS[1]
  local up = opts.up or {}
  local self = setmetatable({}, Bed)
  self.def, self.up = bed, up
  self.rng = TCF.PG.NewRNG(opts.seed or 1)
  local rng = self.rng
  self.species = {}
  for i, k in ipairs(opts.species or { bed.herbs[1], bed.herbs[2] }) do self.species[i] = k end
  local nsp = #self.species
  self.t, self.started, self.over = 0, false, false
  self.events = {}
  self.cap = 3 + (up.bigger or 0)
  self.life = 6 * 1.15 ^ (up.sweet or 0)
  self.collectSecs = ({ 0.4, 0.3, 0.2 })[min(2, up.magnet or 0) + 1]
  self.deliverSecs = 0.25
  self.reach = GV.FLOWER_R + 6 + ((up.magnet or 0) >= 1 and 20 or 0)
  self.crossLeft = 2 + min(2, up.meadow or 0)
  self.triple = (up.meadow or 0) >= 2 and nsp >= 3
  self.comboCap = ({ 0, 0.20, 0.35, 0.50 })[min(3, up.waggle or 0) + 1]
  -- the flowers: 6 or 7 for two species, 8 for three (every species at least twice)
  local n = nsp >= 3 and 8 or (rng:Chance(0.5) and 7 or 6)
  -- (clear of the start daisy and its prompt, so no flower ever hides where the round begins)
  local pts = place(self, n, 124 * (bed.spread or 1), GV.START_CLEAR, 66, true)
  self.flowers = {}
  for i, p in ipairs(pts) do
    local f = { x = p.x, y = p.y, bx = p.x, by = p.y, sp = ((i - 1) % nsp) + 1, phase = rng:Range(0, 2 * pi),
                state = rng:Chance(0.6) and "glow" or "rest", t = rng:Range(0.2, 2.5) }
    self.flowers[i] = f
  end
  -- every species starts with two glowing flowers when it can
  for s = 1, nsp do
    local lit = 0
    for _, f in ipairs(self.flowers) do if f.sp == s and f.state == "glow" then lit = lit + 1 end end
    for _, f in ipairs(self.flowers) do
      if lit >= 2 then break end
      if f.sp == s and f.state ~= "glow" then f.state = "glow"; lit = lit + 1 end
    end
  end
  -- hazards
  -- (rotting Plaguebloom spoils pollen within 40 of it: never on a flower's reach, nor the smoke pot's)
  self.plague = {}
  local plagueR = 40 + self.reach
  for i = 1, bed.plague or 0 do
    local q = place(self, 1, 0, self.flowers, plagueR)[1] or { x = 80 + 400 * (i - 1), y = 300 }
    self.plague[i] = { x = q.x, y = q.y, r = 40, phase = rng:Range(0, 6) }
  end
  self.wasps = {}
  local function spawn(hornet)
    local side = rng:Int(1, 4)
    local x = side == 1 and 20 or side == 2 and GV.BW - 20 or rng:Range(40, GV.BW - 40)
    local y = side == 3 and GV.TOP + 20 or side == 4 and GV.BH - 20 or rng:Range(GV.TOP + 40, GV.BH - 40)
    local a = rng:Range(0, 2 * pi)
    local sp = hornet and 0 or rng:Range(55, 80)
    self.wasps[#self.wasps + 1] = { x = x, y = y, vx = cos(a) * sp, vy = sin(a) * sp, phase = rng:Range(0, 6), hornet = hornet,
                                    amp = rng:Range(30, 55), freq = rng:Range(1.2, 2.0), back = 0 }
  end
  for _ = 1, bed.wasps or 0 do spawn(false) end
  for _ = 1, bed.hornets or 0 do spawn(true) end
  self.gust = bed.gusts and { next = rng:Range(5, 8), dir = 1, t = 0 } or nil
  if (up.smoke or 0) >= 2 then
    -- (a glowing flower in reach wins the hover, so the pot stands clear of every flower's reach)
    local avoid = {}
    for _, f in ipairs(self.flowers) do avoid[#avoid + 1] = f end
    for _, q in ipairs(self.plague) do avoid[#avoid + 1] = q end
    local q = place(self, 1, 0, avoid, self.reach + 34)[1] or { x = 60, y = GV.BH - 50 }
    self.smoke = { x = q.x, y = q.y, used = false, calm = 0 }
  end
  self.calm = 0
  -- golden flowers: one a round (two at level 2), each for 9 seconds
  self.goldAt = {}
  if (up.golden or 0) >= 1 then self.goldAt[1] = rng:Range(6, 18) end
  if (up.golden or 0) >= 2 then self.goldAt[2] = rng:Range(24, 34) end
  self.helper = (up.hive or 0) >= 1 and { next = GV.HELPER_EVERY, x = GV.BW - 34, y = GV.BH - 30, state = "home", t = 0 } or nil
  self.bee = { x = GV.START_X, y = GV.START_Y + 40, vx = 0, vy = 0, tx = GV.START_X, ty = GV.START_Y + 40, inv = 0, face = 1 }
  self.loads = {}
  self.crosses = {}
  self.stats = { pol = 0, helper = 0, polVal = 0, golden = 0, crossN = 0, tripleN = 0, lost = 0, faded = 0, chain = 0, chainBest = 0, lastPol = -9 }
  self.hover, self.hoverT, self.hoverFrac = nil, 0, 0
  return self
end

function Bed:SetCursor(x, y)
  if not (x and y) then return end
  self.bee.tx = min(GV.BW - 8, max(8, x))
  self.bee.ty = min(GV.BH - 8, max(GV.TOP - 10, y))
end
function Bed:Begin()
  if self.started then return false end
  self.started = true
  self.t = 0
  ev(self, "start", self.bee.x, self.bee.y)
  return true
end
function Bed:Done() return self.over end
function Bed:Left() return max(0, GV.ROUND_SECS - self.t) end

---------------------------------------------------------------- what a hover does
-- (the tests are made once and take the flower: Action runs for every flower on every frame)
local function firstLoad(self, test, f)
  for i, l in ipairs(self.loads) do if test(l, f) then return i, l end end
end
local function isGolden(l) return l.golden end
local function notGolden(l) return not l.golden end
local function samePollen(l, f) return not l.golden and not l.hybrid and l.sp == f.sp and l.from ~= f end
local function hybridFor(l, f) return l.hybrid and l.hybrid[1] ~= f.sp and l.hybrid[2] ~= f.sp end
local function otherPollen(l, f) return not l.golden and not l.hybrid and l.sp ~= f.sp end
function Bed:Action(f)
  if not f or f.state ~= "glow" then return nil end
  local sp = self.species
  if f.golden then
    if #self.loads < self.cap then return "collect_gold", self.collectSecs end
    return nil
  end
  -- deliveries first: golden pollen, the same species, a hybrid's pollen to a third species, a cross
  if firstLoad(self, isGolden) then return "gold", self.deliverSecs end
  if firstLoad(self, samePollen, f) then return "pol", self.deliverSecs end
  if self.crossLeft > 0 then
    if self.triple and firstLoad(self, hybridFor, f) then return "triple", self.deliverSecs end
    if firstLoad(self, otherPollen, f) then return "cross", self.deliverSecs end
  end
  if #self.loads < self.cap then
    if f.hybrid and self.triple then return "collect_hybrid", self.collectSecs end
    return "collect", self.collectSecs
  end
  return nil
end

local function rest(self, f, lo, hi, state)
  f.state, f.t = state or "rest", self.rng:Range(lo, hi)
  f.golden = nil
end

local function chainOn(self)
  local s = self.stats
  if self.t - s.lastPol <= 1.5 then s.chain = s.chain + 1 else s.chain = 1 end
  s.lastPol = self.t
  if s.chain > s.chainBest then s.chainBest = s.chain end
  return min(self.comboCap, 0.05 * (s.chain - 1))
end

local function fresh(l) return l.golden and 1 or (1 - 0.5 * min(1, l.age / l.life)) end

function Bed:Do(fi, kind)
  local f = self.flowers[fi]
  local st, sp = self.stats, self.species
  if kind == "collect" or kind == "collect_hybrid" or kind == "collect_gold" then
    local l = { sp = f.sp, age = 0, life = self.life, from = f }
    if kind == "collect_gold" then l.golden = true end
    if kind == "collect_hybrid" then l.hybrid = f.hybrid end
    self.loads[#self.loads + 1] = l
    ev(self, kind, f.x, f.y, f.sp)
    f.hybrid = nil
    rest(self, f, 2.5, 4)
    return
  end
  local idx
  if kind == "gold" then idx = firstLoad(self, isGolden)
  elseif kind == "pol" then idx = firstLoad(self, samePollen, f)
  elseif kind == "triple" then idx = firstLoad(self, hybridFor, f)
  elseif kind == "cross" then idx = firstLoad(self, otherPollen, f) end
  if not idx then return end
  local l = table.remove(self.loads, idx)
  if kind == "gold" then
    st.golden = st.golden + 1
    chainOn(self)
    ev(self, "gold", f.x, f.y, f.sp)
    rest(self, f, 3.5, 5, "bloom")
  elseif kind == "pol" then
    local bonus = chainOn(self)
    local v = fresh(l) * (1 + bonus)
    st.pol, st.polVal = st.pol + 1, st.polVal + v
    ev(self, "pol", f.x, f.y, f.sp, v)
    rest(self, f, 3.5, 5, "bloom")
  elseif kind == "cross" then
    self.crossLeft = self.crossLeft - 1
    st.crossN = st.crossN + 1
    chainOn(self)
    local a, b = sp[l.sp], sp[f.sp]
    self.crosses[#self.crosses + 1] = { a = a, b = b }
    local h = GV.HybridFor(a, b)
    ev(self, "cross", f.x, f.y, f.sp, h and h.key or nil)
    rest(self, f, 2.5, 3.5, "bloom")
    if self.triple then f.hybrid = { l.sp, f.sp } end   -- it glows purple next: a hybrid's pollen
  elseif kind == "triple" then
    self.crossLeft = self.crossLeft - 1
    st.crossN, st.tripleN = st.crossN + 1, st.tripleN + 1
    chainOn(self)
    local a, b, c = sp[l.hybrid[1]], sp[l.hybrid[2]], sp[f.sp]
    self.crosses[#self.crosses + 1] = { a = a, b = b, c = c }
    local h = GV.HybridFor(a, b, c)
    ev(self, "triple", f.x, f.y, f.sp, h and h.key or nil)
    rest(self, f, 3.5, 5, "bloom")
  end
end

---------------------------------------------------------------- the clock
local K, DAMP, VMAX = 90, 13, 560

function Bed:Step(dt)
  dt = max(0, min(0.1, tonumber(dt) or 0))
  if dt <= 0 or self.over then return end
  local bee, rng, st = self.bee, self.rng, self.stats
  local playing = self.started
  if playing then
    self.t = self.t + dt
    if self.t >= GV.ROUND_SECS then
      self.t = GV.ROUND_SECS
      self.over = true
      ev(self, "done", bee.x, bee.y)
      return
    end
  end
  -- the bee: a spring towards the cursor, a gust on top
  local ax = K * (bee.tx - bee.x) - DAMP * bee.vx
  local ay = K * (bee.ty - bee.y) - DAMP * bee.vy
  local g = self.gust
  if g and playing then
    if g.on then
      ax = ax + 900 * g.dir
      g.t = g.t - dt
      if g.t <= 0 then g.on = false; g.next = rng:Range(5, 8) end
    else
      g.next = g.next - dt
      if g.next <= 0.9 and not g.warn then g.warn = true; g.dir = rng:Chance(0.5) and 1 or -1; ev(self, "gustwarn", g.dir > 0 and 20 or GV.BW - 20, GV.BH / 2, g.dir) end
      if g.next <= 0 then g.warn = false; g.on = true; g.t = 1.3; ev(self, "gust", bee.x, bee.y, g.dir) end
    end
  end
  bee.vx, bee.vy = bee.vx + ax * dt, bee.vy + ay * dt
  local sp = sqrt(bee.vx * bee.vx + bee.vy * bee.vy)
  if sp > VMAX then bee.vx, bee.vy = bee.vx / sp * VMAX, bee.vy / sp * VMAX end
  bee.x, bee.y = bee.x + bee.vx * dt, bee.y + bee.vy * dt
  if bee.x < 8 then bee.x, bee.vx = 8, abs(bee.vx) * 0.3 elseif bee.x > GV.BW - 8 then bee.x, bee.vx = GV.BW - 8, -abs(bee.vx) * 0.3 end
  if bee.y < GV.TOP - 10 then bee.y, bee.vy = GV.TOP - 10, abs(bee.vy) * 0.3 elseif bee.y > GV.BH - 8 then bee.y, bee.vy = GV.BH - 8, -abs(bee.vy) * 0.3 end
  if abs(bee.vx) > 30 then bee.face = bee.vx > 0 and 1 or -1 end
  if bee.inv > 0 then bee.inv = bee.inv - dt end
  -- before the round: hover the start ring
  if not playing then
    if d2(bee.x, bee.y, GV.START_X, GV.START_Y) <= 34 * 34 then
      self.hover = "start"
      self.hoverT = self.hoverT + dt
      self.hoverFrac = min(1, self.hoverT / GV.START_SECS)
    else self.hover, self.hoverT, self.hoverFrac = nil, 0, 0 end
    return
  end
  -- flowers: drift (Moonglade), regrow, golden blooms
  local t = self.t
  for _, f in ipairs(self.flowers) do
    if self.def.drift then
      f.x = f.bx + 22 * sin(t * 0.5 + f.phase)
      f.y = f.by + 14 * cos(t * 0.4 + f.phase)
    end
    if f.state ~= "glow" then
      f.t = f.t - dt
      if f.t <= 0 then f.state = "glow"; f.golden = nil end
    elseif f.golden then
      f.goldT = (f.goldT or 0) - dt
      if f.goldT <= 0 then f.golden = nil; rest(self, f, 1.5, 3) end
    end
  end
  for i = #self.goldAt, 1, -1 do
    if t >= self.goldAt[i] then
      table.remove(self.goldAt, i)
      -- a flower that isn't glowing (or any flower) turns golden for 9 seconds
      local pick
      for _, f in ipairs(self.flowers) do if f.state ~= "glow" and not f.golden then pick = f; break end end
      pick = pick or self.flowers[rng:Int(1, #self.flowers)]
      if pick then
        pick.state, pick.golden, pick.goldT, pick.hybrid = "glow", true, 9, nil
        ev(self, "golden", pick.x, pick.y)
      end
    end
  end
  -- loads fade
  for i = #self.loads, 1, -1 do
    local l = self.loads[i]
    l.age = l.age + dt
    if not l.golden and l.age >= l.life then
      table.remove(self.loads, i)
      st.faded = st.faded + 1
      ev(self, "fade", bee.x, bee.y, l.sp)
    end
  end
  -- hover: the nearest glowing flower in reach (or the smoke pot)
  local best, bestD
  local reach2 = self.reach * self.reach
  for i, f in ipairs(self.flowers) do
    if f.state == "glow" then
      local dd = d2(bee.x, bee.y, f.x, f.y)
      if dd <= reach2 and (not bestD or dd < bestD) then best, bestD = i, dd end
    end
  end
  local sm = self.smoke
  if not best and sm and not sm.used and d2(bee.x, bee.y, sm.x, sm.y) <= 30 * 30 then best = "smoke" end
  if best ~= self.hover then self.hover, self.hoverT, self.hoverFrac = best, 0, 0 end
  if best == "smoke" then
    self.hoverT = self.hoverT + dt
    self.hoverFrac = min(1, self.hoverT / 0.4)
    if self.hoverT >= 0.4 then
      sm.used = true
      self.calm = 5
      ev(self, "calm", sm.x, sm.y)
      self.hover, self.hoverT, self.hoverFrac = nil, 0, 0
    end
  elseif best then
    local f = self.flowers[best]
    local kind, secs = self:Action(f)
    if kind then
      self.hoverT = self.hoverT + dt
      self.hoverFrac = min(1, self.hoverT / secs)
      if self.hoverT >= secs then
        self:Do(best, kind)
        self.hover, self.hoverT, self.hoverFrac = nil, 0, 0
      end
    else self.hoverT, self.hoverFrac = 0, 0 end
  end
  -- wasps and hornets
  if self.calm > 0 then self.calm = self.calm - dt end
  local calm = self.calm > 0
  for _, w in ipairs(self.wasps) do
    if w.hornet then
      -- a Felwood Hornet chases the bee (slower than it), and backs off for 3 seconds after a sting
      local dx, dy = bee.x - w.x, bee.y - w.y
      local dd = sqrt(dx * dx + dy * dy) + 1e-6
      local speed = calm and 25 or 85
      if w.back > 0 then w.back = w.back - dt; dx, dy = -dx, -dy; speed = 120 end
      w.vx = w.vx + ((dx / dd) * speed - w.vx) * min(1, 2.5 * dt)
      w.vy = w.vy + ((dy / dd) * speed - w.vy) * min(1, 2.5 * dt)
      w.x, w.y = w.x + w.vx * dt, w.y + w.vy * dt
    else
      -- a wasp drifts on a wavy path and bounces off the edges
      local k = calm and 0.3 or 1
      local sp2 = sqrt(w.vx * w.vx + w.vy * w.vy) + 1e-6
      local px, py = -w.vy / sp2, w.vx / sp2
      local wob = cos(t * w.freq + w.phase) * w.amp * w.freq
      w.x = w.x + (w.vx + px * wob) * dt * k
      w.y = w.y + (w.vy + py * wob) * dt * k
      if w.x < 16 then w.x, w.vx = 16, abs(w.vx) elseif w.x > GV.BW - 16 then w.x, w.vx = GV.BW - 16, -abs(w.vx) end
      if w.y < GV.TOP then w.y, w.vy = GV.TOP, abs(w.vy) elseif w.y > GV.BH - 16 then w.y, w.vy = GV.BH - 16, -abs(w.vy) end
    end
    w.x = min(GV.BW - 10, max(10, w.x)); w.y = min(GV.BH - 10, max(GV.TOP - 10, w.y))
    local r = GV.BEE_R + GV.WASP_R
    if not calm and bee.inv <= 0 and d2(bee.x, bee.y, w.x, w.y) <= r * r then
      bee.inv = 1.0
      local dx, dy = bee.x - w.x, bee.y - w.y
      local dd = sqrt(dx * dx + dy * dy) + 1e-6
      bee.vx, bee.vy = bee.vx + dx / dd * 340, bee.vy + dy / dd * 340
      if w.hornet then w.back = 3 end
      if #self.loads > 0 then
        if (self.up.smoke or 0) >= 1 and rng:Chance(0.5) then
          ev(self, "dodge", bee.x, bee.y)
        else
          local l = table.remove(self.loads)
          st.lost = st.lost + 1
          ev(self, "knock", bee.x, bee.y, l.sp, w.hornet)
        end
      else ev(self, "bump", bee.x, bee.y, nil, w.hornet) end
    end
  end
  -- rotting Plaguebloom spoils your oldest load
  for _, q in ipairs(self.plague) do
    q.cd = (q.cd or 0) - dt
    if q.cd <= 0 and #self.loads > 0 and d2(bee.x, bee.y, q.x, q.y) <= q.r * q.r then
      local i = firstLoad(self, notGolden)
      if i then
        local l = table.remove(self.loads, i)
        st.lost = st.lost + 1
        q.cd = 1.2
        ev(self, "spoil", q.x, q.y, l.sp)
      end
    end
  end
  -- the helper bee (Bee Hive): one glowing pair every 8 seconds
  local h = self.helper
  if h then
    if h.state == "home" then
      h.next = h.next - dt
      h.x = GV.BW - 34 + 6 * sin(t * 3); h.y = GV.BH - 30 + 4 * cos(t * 4)
      if h.next <= 0 then
        h.next = GV.HELPER_EVERY
        local a, b
        for i, f in ipairs(self.flowers) do
          if f.state == "glow" and not f.golden and i ~= self.hover then
            for j = i + 1, #self.flowers do
              local q = self.flowers[j]
              if q.state == "glow" and not q.golden and q.sp == f.sp and j ~= self.hover then a, b = f, q; break end
            end
          end
          if a then break end
        end
        if a then h.state, h.a, h.b, h.t, h.sx, h.sy = "fly", a, b, 0, h.x, h.y end
      end
    else
      h.t = h.t + dt
      local p = min(1, h.t / 1.6)
      -- home to a (first half), a to b (second half)
      if p < 0.5 then
        local q = p * 2
        h.x, h.y = h.sx + (h.a.x - h.sx) * q, h.sy + (h.a.y - h.sy) * q - 30 * sin(q * pi)
      else
        local q = (p - 0.5) * 2
        h.x, h.y = h.a.x + (h.b.x - h.a.x) * q, h.a.y + (h.b.y - h.a.y) * q - 40 * sin(q * pi)
      end
      if p >= 1 then
        if h.b.state == "glow" and not h.b.golden then
          st.helper = st.helper + 1
          st.polVal = st.polVal + 1
          ev(self, "helper", h.b.x, h.b.y, h.b.sp)
          rest(self, h.b, 3.5, 5, "bloom")
          if h.a.state == "glow" and not h.a.golden then rest(self, h.a, 2.5, 4) end
        end
        h.state, h.a, h.b = "home", nil, nil
      end
    end
  end
end

---------------------------------------------------------------- the result
function GV.Score(bed, st)
  local par = bed and bed.par or 26
  local s = (st.pol + st.helper + 1.5 * st.crossN + 2 * st.golden) / par - 0.03 * st.lost
  return max(0, min(1.2, s))
end

function Bed:Result()
  local st = self.stats
  local list = {}
  for i, c in ipairs(self.crosses) do list[i] = { a = c.a, b = c.b, c = c.c } end
  return { pol = st.pol, helper = st.helper, polVal = st.polVal, golden = st.golden, crossN = st.crossN, tripleN = st.tripleN,
    crosses = list, lost = st.lost, faded = st.faded, chainBest = st.chainBest, comboCap = self.comboCap or 0, secs = self.t,
    full = self.over and self.t >= GV.ROUND_SECS - 1e-6, score = GV.Score(self.def, st), bed = self.def.key }
end
