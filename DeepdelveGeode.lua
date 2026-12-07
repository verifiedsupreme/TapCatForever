-- TapCatForever: Geode Seams, relics and the Cabinet in Deepdelve (1.8.0, milestone M5, design 4.1, 4.3,
-- 5.2 upgrade 12 and 6.4). Frame-free like Deepdelve.lua; UI_DeepdelveGeode.lua draws the game and
-- UI_DeepdelveCabinet.lua the Cabinet tab.
--
-- Geodes: round speckled stones, about 1 a 70 blocks of plain rock (Mining cats x 1.5), with the
--   biome's hardness. Breaking one starts Geode Seams and the dive waits (no oil, no creatures, no
--   liquids). The geode is an object of its own, so the harness can play one without a dive:
--     local G = TCF.DD.NewGeode(seed, tier, { ear = 0, v = 2, ore = "copper", biome = 1, ... })
--     G:Step(dt)  G:Listen(x, y) -> 0..1, on  G:Strike(x, y) -> what  G:Collect(x, y)  G:Abort()
--     G:Done()  G:Hold(on) (the help card keeps it in its intro)  G:Reveal(x, y, why)  G:Following()  G:SeamsOpen()
--     G.phase: "intro" "play" "open" "crystals" "result" "gone"
--   Geode space is 200 x 200 with the centre at (100, 100); the shell's radius is 92.
--   Seams (3, 4 or 5 by tier) are hidden lines of 3 to 5 parts. The first seam shows its first part
--   from the start (two in a geode of 5 seams, so at most 3 stay hidden): the first strike is never a
--   guess. Hover to listen: the glow under the cursor brightens near a hidden seam and turns gold (a
--   tink) right on one. A strike (0.5 s apart) within 10 units of a part cracks it and shows a hairline
--   toward its neighbours. A miss adds 1 Stress and shows a hairline on the nearest hidden seam, so
--   every miss teaches something; a red fault point adds 2. With no crack to follow for 5 s, the
--   nearest hidden seam shows by itself (for the grade it counts like a miss, without the Stress, so
--   waiting is never better than looking). 3 Stress (4 with Geologist's Ear 3) or the lantern (25 s
--   down to 22 s) running out shatters it. The first geode on an account shows a help card first.
--   Twists by tier: Y-seams from Solid geodes, a two-strike seam from Dense ones, red fault points from
--   Dark Iron ones. Opened, the shell slides apart and, for a Perfect or Clean geode, crystal clusters
--   glow for 4 s (+1 s an Ear level): click them for more.
--   Grades: Perfect (no Stress, open in under 12 s, plus 0.4 s a strike past 12 for a long geode: the
--   overlay shows each geode's own time), Clean (1 Stress or less), Rough, Shattered. A seam the stone
--   showed by itself counts as 1 there (Perfect needs none, Clean 1 with the Stress).
--   Loot goes into the Lockbox, never lost: Glimmer, the biome's ore, Trade Gold seconds (counted in
--   the dive's pay, inside the day's cap), a rare find roll and, for a Perfect geode, 1 in 8 for a
--   crystal of its tier the cat has not found.
-- Relics: about 1 dive in 25 lays one glinting block of a relic this cat has not found, in an open
--   biome the cat can reach (its start to one past its deepest biome ever). Dug, it is in the Lockbox.
-- The Cabinet (per cat): 18 crystals in 3 rows of 6 (a cosmetic a row, "the Geode Whisperer" for all
--   18), the Relic shelf (a cosmetic at 4 and at 8 relics), Perfect streaks and the best time a tier.
-- A blast (a bomb or firedamp) cracks a geode for good (Shattered, no game) and digs a relic out whole.
local ADDON, TCF = ...
local floor, min, max, abs, sqrt, pi, cos, sin = math.floor, math.min, math.max, math.abs, math.sqrt, math.pi, math.cos, math.sin

local DD, PG = TCF.DD, TCF.PG
local N = DD.N
local Dive = DD.Dive
local W, ROWS = DD.W, DD.ROWS
local B, BLOCKS = DD.B, DD.BLOCKS
local AIR = 0
local function idx(r, c) return r * W + c end
-- the kit's generator, stirred a few steps first: its first numbers follow the seed too closely
local function newRNG(seed)
  local r = PG.NewRNG(seed)
  for _ = 1, 4 do r:Next() end
  return r
end
DD.GeoRNG = newRNG
local function num(v, d) v = tonumber(v); if not v or v ~= v or v == math.huge or v == -math.huge then return d end return v end

---------------------------------------------------------------- numbers
N.GEO_EVERY, N.GEO_MINING = 70, 1.5          -- 1 geode a 70 plain rock cells; Mining cats x 1.5
N.GEO_SIZE, N.GEO_R, N.GEO_SEAM_R = 200, 92, 74
N.GEO_STRIKE, N.GEO_LISTEN, N.GEO_EAR = 10, 44, 0.15  -- strike and listen radius; Geologist's Ear: listening +15% a level
N.GEO_LOUD_POW = 2                            -- listening falls off as (1 - d / radius) ^ 2: faint away from a seam, loud on one
N.GEO_START, N.GEO_HIDDEN = 1, 3              -- seams that show their first part from the start (the first strike is never
                                              -- blind), more in a big geode so at most 3 stay hidden
N.GEO_QUIET = 5                               -- seconds with no crack to follow before the nearest hidden seam shows its start
N.GEO_CD = 0.5                                -- seconds between strikes
N.GEO_STRESS, N.GEO_EAR_PIP = 3, 3            -- Stress that shatters; the Ear level of the 4th pip
N.GEO_FAULT_R, N.GEO_FAULT_STRESS = 7, 2
N.GEO_PERFECT_T, N.GEO_PERFECT_EXTRA = 12, 0.4
N.GEO_TIME_TOP, N.GEO_TIME_BOTTOM = 25, 22    -- the lantern: 25 s for a Rough geode down to 22 s for an Obsidian Egg
N.GEO_INTRO, N.GEO_OPEN, N.GEO_CRYSTAL, N.GEO_RESULT = 0.6, 0.6, 4, 6
N.GEO_CRYSTAL_R = 14
N.GEO_CAB = 1 / 8                             -- a Perfect geode's chance of an unfound crystal of its tier
N.RELIC_CHANCE, N.RELIC_V = 1 / 25, 30        -- a relic in 1 dive of 25; its Glimmer: 30 x the biome's value
N.COIN_PERFECT = 5                            -- TapCoins for the account's first Perfect geode of the day

-- the lantern of a tier, in seconds
function DD.GeodeTime(tier)
  tier = max(1, min(#DD.GEODE_TIERS, floor(num(tier, 1))))
  return N.GEO_TIME_TOP - (N.GEO_TIME_TOP - N.GEO_TIME_BOTTOM) * (tier - 1) / (#DD.GEODE_TIERS - 1)
end
-- what Geologist's Ear does at level L (design 5.2 #12: it widens the chime, never the strike)
function DD.EarStrike(L) return N.GEO_STRIKE end
function DD.EarListen(L) return N.GEO_LISTEN * (1 + N.GEO_EAR * max(0, num(L, 0))) end
function DD.EarStress(L) return N.GEO_STRESS + ((num(L, 0) >= N.GEO_EAR_PIP) and 1 or 0) end
function DD.EarCrystal(L) return N.GEO_CRYSTAL + max(0, floor(num(L, 0))) end
-- the parts a seam has, by tier. Design 4.1 says 3 to 5 for every tier; deeper seams are kept to 3 or 4
-- (and 3) on purpose: with 4 or 5 seams, a Y branch and a two-strike seam, 3 to 5 parts would mean up to
-- 30 strikes at 0.5 s apart against a 15 to 18 s lantern, leaving no time to listen. Recorded in the
-- design's 4.1 notes.
local function segRange(tier)
  if tier <= 3 then return 3, 5 elseif tier <= 6 then return 3, 4 end
  return 3, 3
end
DD.GeodeSegRange = segRange

---------------------------------------------------------------- the geode game
local Geode = {}
Geode.__index = Geode
DD.Geode = Geode
local CX, CY = N.GEO_SIZE / 2, N.GEO_SIZE / 2
local huge = math.huge

-- distance from (x, y) to the segment s
local function segDist(s, x, y)
  local dx, dy = s.x2 - s.x1, s.y2 - s.y1
  local l2 = dx * dx + dy * dy
  local t = 0
  if l2 > 0 then t = max(0, min(1, ((x - s.x1) * dx + (y - s.y1) * dy) / l2)) end
  local px, py = s.x1 + t * dx - x, s.y1 + t * dy - y
  return sqrt(px * px + py * py)
end
DD.SegDist = segDist
local function segSegDist(a, b)
  return min(segDist(a, b.x1, b.y1), segDist(a, b.x2, b.y2), segDist(b, a.x1, a.y1), segDist(b, a.x2, a.y2))
end
local function inside(x, y, R) local dx, dy = x - CX, y - CY; return dx * dx + dy * dy <= R * R end

-- seams that never cross: each starts near the rim and wanders inward, keeping 14 units from the others
local CLEAR = 14
local function fits(seg, segs, seam)
  if not inside(seg.x2, seg.y2, N.GEO_SEAM_R) then return false end
  for _, o in ipairs(segs) do
    if o.seam ~= seam and segSegDist(seg, o) < CLEAR then return false end
  end
  return true
end
local function grow(rng, segs, seam, x, y, dir, n, from, Lmin, Lmax)
  local made, prev = {}, from
  for _ = 1, n do
    local placed
    for _ = 1, 12 do
      local d = dir + rng:Range(-0.75, 0.75)
      local L = rng:Range(Lmin or 20, Lmax or 28)
      local s = { x1 = x, y1 = y, x2 = x + cos(d) * L, y2 = y + sin(d) * L, seam = seam }
      if fits(s, segs, seam) then placed, dir = s, d; break end
    end
    if not placed then break end
    placed.prev = prev
    if prev then prev.next = prev.next or placed end
    segs[#segs + 1] = placed
    made[#made + 1] = placed
    x, y, prev = placed.x2, placed.y2, placed
  end
  return made
end

local function genSeams(rng, tier)
  local T = DD.GEODE_TIERS[tier]
  local lo, hi = segRange(tier)
  local segs, seams = {}, {}
  -- more seams in the same stone: each part is a little shorter
  local Lmin, Lmax = 20, 28
  if T.seams >= 5 then Lmin, Lmax = 16, 22 elseif T.seams >= 4 then Lmin, Lmax = 18, 25 end
  local base = rng:Next() * 2 * pi
  for s = 1, T.seams do
    local list
    for try = 1, 16 do
      local a = base + 2 * pi * (s - 1) / T.seams + rng:Range(-0.35, 0.35) + (try - 1) * 0.4
      local r0 = rng:Range(58, 70)
      local x, y = CX + cos(a) * r0, CY + sin(a) * r0
      local dir = a + pi + rng:Range(-0.6, 0.6)
      list = grow(rng, segs, s, x, y, dir, rng:Int(lo, hi), nil, Lmin, Lmax)
      if #list >= 3 then break end
      for _, sg in ipairs(list) do for k = #segs, 1, -1 do if segs[k] == sg then table.remove(segs, k) end end end
      list = nil
    end
    if list then seams[#seams + 1] = list end
  end
  -- Y-seams (Solid geodes and deeper): a branch of 1 or 2 parts off the middle of one seam
  if tier >= 4 and #seams > 0 then
    local seam = seams[rng:Int(1, #seams)]
    local mid = seam[max(1, floor(#seam / 2))]
    local d0 = math.atan2(mid.y2 - mid.y1, mid.x2 - mid.x1)
    local side = rng:Chance(0.5) and 1 or -1
    local br = grow(rng, segs, mid.seam, mid.x2, mid.y2, d0 + side * 1.1, (tier >= 7) and 1 or rng:Int(1, 2), mid, Lmin, Lmax)
    if br[1] then mid.branch = br[1]; br[1].branchOf = mid end
    for _, sg in ipairs(br) do seam[#seam + 1] = sg end
    if not br[1] then return nil end
  end
  if #seams < T.seams then return nil end
  -- a two-strike seam (Dense geodes and deeper): each part of the shortest seam needs 2 strikes
  for _, sg in ipairs(segs) do sg.need, sg.hits = 1, 0 end
  if tier >= 5 then
    local short = seams[1]
    for _, sm in ipairs(seams) do if #sm < #short then short = sm end end
    for _, sg in ipairs(short) do sg.need = 2; sg.tough = true end
  end
  for i, sg in ipairs(segs) do sg.i = i end
  return segs, seams
end

-- red fault points (Dark Iron geodes and deeper): near a seam but never on one
local function genFaults(rng, tier, segs, strikeR)
  local faults = {}
  if tier < 6 or #segs == 0 then return faults end
  local n = 2 + floor((tier - 6) / 2)
  for _ = 1, n * 12 do
    if #faults >= n then break end
    local s = segs[rng:Int(1, #segs)]
    local t = rng:Next()
    local a = rng:Next() * 2 * pi
    local d = rng:Range(strikeR + 6, strikeR + 14)
    local x = s.x1 + (s.x2 - s.x1) * t + cos(a) * d
    local y = s.y1 + (s.y2 - s.y1) * t + sin(a) * d
    local ok = inside(x, y, N.GEO_SEAM_R)
    for _, o in ipairs(segs) do if segDist(o, x, y) < strikeR + N.GEO_FAULT_R then ok = false; break end end
    for _, f in ipairs(faults) do if (f.x - x) ^ 2 + (f.y - y) ^ 2 < 400 then ok = false; break end end
    if ok then faults[#faults + 1] = { x = x, y = y } end
  end
  return faults
end

-- opts: ear (Geologist's Ear level), v (the biome's ore Glimmer value), ore (the biome's ore key),
-- biome, rare (a rare find may still come today), finds (rare node list to roll from), cab (set of
-- crystals the cat has), emit (fn(kind, args)) for the dive's events
function DD.NewGeode(seed, tier, opts)
  opts = opts or {}
  tier = max(1, min(#DD.GEODE_TIERS, floor(num(tier, 1))))
  local rng = newRNG(seed)
  local ear = max(0, floor(num(opts.ear, 0)))
  local g = setmetatable({
    seed = seed, tier = tier, def = DD.GEODE_TIERS[tier], ear = ear,
    strikeR = DD.EarStrike(ear), listenR = DD.EarListen(ear), stressMax = DD.EarStress(ear),
    timeMax = DD.GeodeTime(tier), crystalT = DD.EarCrystal(ear),
    v = max(0, num(opts.v, 1)), ore = opts.ore, biome = floor(num(opts.biome, 1)), rareOk = opts.rare and true or false,
    cab = type(opts.cab) == "table" and opts.cab or {}, emitFn = opts.emit,
    phase = "intro", pt = 0, t = 0, stress = 0, lastStrike = -99, cracked = 0, crystals = {}, got = 0,
  }, Geode)
  -- (a layout that will not fit is drawn again; the 20th try keeps what it has)
  for try = 1, 20 do
    local segs, seams = genSeams(rng, tier)
    if segs or try == 20 then
      if not segs then
        local r2 = newRNG(PG.Hash(seed, "plain"))
        segs, seams = {}, {}
        for k = 1, DD.GEODE_TIERS[1].seams do
          local list = grow(r2, segs, k, CX + cos(k * 2.1) * 64, CY + sin(k * 2.1) * 64, k * 2.1 + pi, 3, nil, 18, 22)
          seams[#seams + 1] = list
        end
        for i, sg in ipairs(segs) do sg.i, sg.need, sg.hits = i, 1, 0 end
      end
      g.segs, g.seams = segs, seams
      break
    end
  end
  g.strikes = 0
  for _, sg in ipairs(g.segs) do g.strikes = g.strikes + sg.need end
  -- Perfect: no Stress and open in under 12 s (a little longer for a geode that needs more than 12 strikes)
  g.perfectT = N.GEO_PERFECT_T + N.GEO_PERFECT_EXTRA * max(0, g.strikes - 12)
  g.faults = genFaults(rng, tier, g.segs, g.strikeR)
  g.rng = newRNG(PG.Hash(seed, "loot"))
  -- the first seam (or seams) shows its first part, so the first strike is never a guess
  for k = 1, min(#g.seams, max(N.GEO_START, #g.seams - N.GEO_HIDDEN)) do
    local sg = g.seams[k][1]
    if sg then sg.hint, sg.start = true, true end
  end
  g.quiet = 0
  return g
end

function Geode:Emit(kind, a)
  a = a or {}
  a.geode = self
  if self.emitFn then return self.emitFn(kind, a) end
  return a
end

function Geode:Go(phase)
  self.phase, self.pt = phase, 0
  self:Emit("geoPhase", { phase = phase })
end

-- the time left on the lantern (play), or on the crystals' glow (crystals)
function Geode:Left()
  if self.phase == "play" then return max(0, self.timeMax - self.t) end
  if self.phase == "crystals" then return max(0, self.crystalT - self.pt) end
  if self.phase == "intro" then return self.timeMax end
  return 0
end

-- the seconds left to open it Perfect (this geode's own limit), or nil once Perfect is out of reach
function Geode:PerfectLeft()
  if self.phase ~= "intro" and self.phase ~= "play" then return nil end
  if self.stress > 0 or self.t >= self.perfectT then return nil end
  return self.perfectT - self.t
end

function Geode:Step(dt)
  dt = max(0, num(dt, 0))
  local ph = self.phase
  self.pt = self.pt + dt
  if ph == "intro" then
    if self.hold then self.pt = 0 elseif self.pt >= N.GEO_INTRO then self:Go("play") end
  elseif ph == "play" then
    self.t = self.t + dt
    if self.t >= self.timeMax then self.t = self.timeMax; self:Shatter("time"); return end
    -- nothing left to follow for a while: the nearest hidden seam shows its start
    if self:Following() then self.quiet = 0
    else
      self.quiet = (self.quiet or 0) + dt
      if N.GEO_QUIET > 0 and self.quiet >= N.GEO_QUIET then self.quiet = 0; self:Reveal(self.lx, self.ly, "quiet") end
    end
  elseif ph == "open" then
    if self.pt >= N.GEO_OPEN then
      if #self.crystals > 0 then self:Go("crystals") else self:Finalize() end
    end
  elseif ph == "crystals" then
    if self.pt >= self.crystalT then self:Finalize() end
  elseif ph == "result" then
    if self.pt >= N.GEO_RESULT then self:Done() end
  end
end

-- the first-time help card holds the geode in its intro (the lantern waits) until the player is ready
function Geode:Hold(on)
  if on and self.phase ~= "intro" then return false end
  self.hold = on and true or nil
  return true
end

-- a part the player can see and still has to crack: a hairline or a chipped part
local function showing(s) return not s.cracked and (s.hint or (s.hits or 0) > 0) end
-- true while some crack is there to follow
function Geode:Following()
  for _, s in ipairs(self.segs) do if showing(s) then return true end end
  return false
end
-- seams with every part cracked (the overlay's "Seams open 1 of 3")
function Geode:SeamsOpen()
  local n = 0
  for _, seam in ipairs(self.seams) do
    local open = #seam > 0
    for _, s in ipairs(seam) do if not s.cracked then open = false; break end end
    if open then n = n + 1 end
  end
  return n
end
-- a seam with nothing on show yet (no hairline, chip or crack)
local function hidden(g, seam)
  for _, s in ipairs(g.segs) do
    if s.seam == seam and (s.cracked or s.hint or (s.hits or 0) > 0) then return false end
  end
  return true
end
-- a hairline on the part nearest (x, y) of a seam with nothing on show (no point: the first part of the
-- first such seam). why: "miss" or "quiet". The part, or nil when every seam already shows.
function Geode:Reveal(x, y, why)
  if self.phase ~= "play" then return nil end
  local best, bd = nil, huge
  x, y = num(x, nil), num(y, nil)
  for _, seam in ipairs(self.seams) do
    local s1 = seam[1]
    if s1 and hidden(self, s1.seam) then
      if not x then
        if not best then best = s1 end
      else
        for _, s in ipairs(seam) do
          local d = segDist(s, x, y)
          if d < bd then best, bd = s, d end
        end
      end
    end
  end
  if not best then return nil end
  best.hint = true
  self.quiet = 0
  if why == "quiet" then self.shown = (self.shown or 0) + 1 end
  self:Emit("geoReveal", { seg = best, why = why })
  return best
end

-- how loud the rock sings at (x, y): 0 to 1 by the nearest seam part still to crack (falling off as
-- (1 - d / radius) ^ N.GEO_LOUD_POW), and whether a strike there would land on it (the tink)
function Geode:Listen(x, y)
  if self.phase ~= "play" then return 0, false end
  x, y = num(x, -999), num(y, -999)
  local best = huge
  for _, s in ipairs(self.segs) do
    if not s.cracked then
      local d = segDist(s, x, y)
      if d < best then best = d end
    end
  end
  if best == huge then return 0, false end
  return max(0, 1 - best / self.listenR) ^ N.GEO_LOUD_POW, best <= self.strikeR
end

-- the parts next to s along its seam (and a branch) get a hairline
local function hint(s)
  for _, k in ipairs({ "prev", "next", "branch", "branchOf" }) do
    local o = s[k]
    if o and not o.cracked then o.hint = true end
  end
  if s.prev and s.prev.branch and s.prev.branch ~= s and not s.prev.branch.cracked then s.prev.branch.hint = true end
end

-- a strike at (x, y): "crack", "chip" (a two-strike part, first strike), "miss", "fault", "cracked"
-- (on a seam already open: nothing happens), "wait" (too soon), "outside" or nil (not playing)
function Geode:Strike(x, y)
  if self.phase ~= "play" then return nil end
  x, y = num(x, -999), num(y, -999)
  if not inside(x, y, N.GEO_R) then return "outside" end
  if self.t - self.lastStrike < N.GEO_CD - 1e-9 then return "wait" end
  local fault
  for k, f in ipairs(self.faults) do
    if (f.x - x) ^ 2 + (f.y - y) ^ 2 <= N.GEO_FAULT_R * N.GEO_FAULT_R then fault = k; break end
  end
  local best, bd = nil, huge
  if not fault then
    for _, s in ipairs(self.segs) do
      if not s.cracked then
        local d = segDist(s, x, y)
        if d <= self.strikeR and d < bd then best, bd = s, d end
      end
    end
    -- (on a seam already open nothing happens, and the pick stays ready)
    if not best then
      for _, s in ipairs(self.segs) do
        if s.cracked and segDist(s, x, y) <= self.strikeR then return "cracked" end
      end
    end
  end
  self.lastStrike = self.t
  self.lx, self.ly = x, y
  if fault then
    self.stress = self.stress + N.GEO_FAULT_STRESS
    self:Emit("geoFault", { x = x, y = y, fault = fault, stress = self.stress })
    if self.stress >= self.stressMax then self:Shatter("stress") end
    return "fault"
  end
  if best then
    best.hits = best.hits + 1
    if best.hits < best.need then
      self:Emit("geoChip", { x = x, y = y, seg = best })
      return "chip"
    end
    best.cracked, best.hint = true, false
    self.cracked = self.cracked + 1
    hint(best)
    self:Emit("geoCrack", { x = x, y = y, seg = best, left = #self.segs - self.cracked })
    if self.cracked >= #self.segs then self:Open() end
    return "crack"
  end
  self.stress = self.stress + 1
  self:Emit("geoMiss", { x = x, y = y, stress = self.stress })
  if self.stress >= self.stressMax then self:Shatter("stress")
  else self:Reveal(x, y, "miss") end   -- the miss sends a hairline to the nearest hidden seam
  return "miss"
end

local GRADE = {}
for i, gr in ipairs(DD.GEODE_GRADES) do GRADE[gr.key] = i end
DD.GEODE_GRADE_INDEX = GRADE

-- every seam cracked: the shell slides open and the crystals glow
function Geode:Open()
  self.openT = self.t
  -- (a crack the stone showed after a wait counts like a miss here, without the Stress: waiting is
  -- never better than looking)
  local marks = self.stress + (self.shown or 0)
  if marks == 0 and self.t < self.perfectT then self.grade = GRADE.perfect
  elseif marks <= 1 then self.grade = GRADE.clean
  else self.grade = GRADE.rough end
  -- crystal clusters, 3 to 6 by tier, inside the cavity (none in a Rough geode: they pay nothing)
  local rng = newRNG(PG.Hash(self.seed, "crystals"))
  local n = (DD.GEODE_GRADES[self.grade].crystal > 0) and (3 + floor(self.tier / 3)) or 0
  for _ = 1, n * 10 do
    if #self.crystals >= n then break end
    local a, d = rng:Next() * 2 * pi, rng:Range(10, 54)
    local x, y = CX + cos(a) * d, CY + sin(a) * d
    local ok = true
    for _, c in ipairs(self.crystals) do if (c.x - x) ^ 2 + (c.y - y) ^ 2 < 26 * 26 then ok = false; break end end
    if ok then self.crystals[#self.crystals + 1] = { x = x, y = y, size = rng:Range(0.8, 1.2) } end
  end
  self:Emit("geoOpen", { grade = self.grade, t = self.t })
  self:Go("open")
end

-- a crystal clicked while they glow: true when one was there
function Geode:Collect(x, y)
  if self.phase ~= "crystals" and self.phase ~= "open" then return false end
  x, y = num(x, -999), num(y, -999)
  for k, c in ipairs(self.crystals) do
    if not c.got and (c.x - x) ^ 2 + (c.y - y) ^ 2 <= N.GEO_CRYSTAL_R * N.GEO_CRYSTAL_R then
      c.got = true
      self.got = self.got + 1
      local gr = DD.GEODE_GRADES[self.grade or GRADE.rough]
      self:Emit("geoCrystal", { x = c.x, y = c.y, crystal = k, glim = floor(gr.crystal * self.v + 0.5) })
      if self.got >= #self.crystals then self:Finalize() end
      return true
    end
  end
  return false
end

function Geode:Shatter(why)
  if self.phase == "result" or self.phase == "gone" then return end
  self.grade = GRADE.shattered
  self.why = why
  self:Emit("geoShatter", { why = why })
  self:Finalize()
end

-- the grade's loot (once): Glimmer, ore, Trade Gold seconds, a rare find roll, a Cabinet crystal roll
function Geode:Finalize()
  if self.result then return self.result end
  local gr = DD.GEODE_GRADES[self.grade or GRADE.shattered]
  local res = { grade = self.grade or GRADE.shattered, tier = self.tier, crystals = self.got, time = self.openT,
                why = self.why, ore = self.ore, oreN = (self.ore and gr.ore) or 0, secs = gr.secs,
                shown = self.shown or 0 }
  res.glim = floor(gr.glim * self.v + gr.crystal * self.v * self.got + 0.5)
  -- a rare find for the cat's Bag (from the Flooded Deadmines down, while the day has finds left)
  local rng = self.rng
  local rollRare, rollCab = rng:Next(), rng:Next()
  if gr.rare > 0 and self.rareOk and self.biome >= N.RARE_BIOME and rollRare < gr.rare then
    res.find = DD.RollFind(rng, self.biome)
  end
  -- a crystal of its tier the cat has not found (Perfect only)
  if res.grade == GRADE.perfect and rollCab < N.GEO_CAB then
    local open = {}
    for _, c in ipairs(DD.CRYSTALS) do if c.tier == self.tier and not self.cab[c.key] then open[#open + 1] = c end end
    if #open > 0 then res.crystal = open[rng:Int(1, #open)].key end
  end
  self.result = res
  self:Emit("geoGrade", { result = res })
  self.phase, self.pt = "result", 0
  self:Emit("geoPhase", { phase = "result" })
  return res
end

-- back to digging (the result's button, or by itself after a few seconds)
function Geode:Done()
  if self.phase == "gone" then return end
  if not self.result then self:Finalize() end
  self.phase = "gone"
  self:Emit("geoDone", { result = self.result })
end

-- the dive ends while the geode is open (logout, a test): an unopened geode shatters
function Geode:Abort()
  if self.phase == "gone" then return self.result end
  if not self.result then
    if self.grade then self:Finalize() else self:Shatter("away") end
  end
  self:Done()
  return self.result
end

-- the first-time help card: true until the account has seen it (with the other first-time hints, under
-- db.dd tutorial). It counts as seen only once the player clicks "Got it" (TCF:DeepdelveGeodeHelpSeen), so
-- a reload or a closed overlay with the card up shows it again on the next geode.
DD.GEODE_HELP = "geode"
function TCF:DeepdelveGeodeHelp()
  if not self.db or (self.db.ui and self.db.ui.ddHints == false) or not self.DeepdelveAccount then return false end
  local a = self:DeepdelveAccount()
  if type(a.tutorial) ~= "table" then a.tutorial = {} end
  return not a.tutorial[DD.GEODE_HELP]
end
function TCF:DeepdelveGeodeHelpSeen()
  if not self.db or not self.DeepdelveAccount then return end
  local a = self:DeepdelveAccount()
  if type(a.tutorial) ~= "table" then a.tutorial = {} end
  a.tutorial[DD.GEODE_HELP] = true
end

---------------------------------------------------------------- the dive: placing geodes and the relic
-- plain rock a geode or relic may replace (not loose, sealed, a hazard, roots, grass or a fixed cell)
local function plainRock(d, i)
  local def = BLOCKS[d.cell[i]]
  return not (d.fixed and d.fixed[i]) and def ~= nil and def.kind == "rock" and not def.loose and not def.sealed
    and not def.hazard and not def.worm and def.key ~= "grass"
end

local function placeGeodes(d, k, r0, r1)
  local mult = d.lo.geoMult or 1
  if mult <= 0 then return end
  local rng = newRNG(PG.Hash(d.seed, "geodes", k))
  local r = max(r0, 3)
  while r <= r1 do
    local bi = DD.BiomeIndex(r)
    local rows = {}
    while r <= r1 and DD.BiomeIndex(r) == bi do rows[#rows + 1] = r; r = r + 1 end
    local bio = DD.BIOMES[bi]
    if bio and DD.BiomeOpen(bi) and not bio.chamber then
      local cells = 0
      for _, rr in ipairs(rows) do
        for c = 1, W - 1 do if plainRock(d, idx(rr, c)) then cells = cells + 1 end end
      end
      local n = floor(cells / N.GEO_EVERY * mult + rng:Next())
      for _ = 1, n do
        for _ = 1, 20 do
          local rr, c = rows[rng:Int(1, #rows)], rng:Int(1, W - 1)
          local i = idx(rr, c)
          local gdef = DD.GeodeBlockAt(rr)
          if gdef and plainRock(d, i) then d.cell[i] = gdef.id; break end
        end
      end
    end
  end
end

-- the dive's relic: one this cat hasn't found, in an open biome from the start to one past its deepest
-- (not the chamber's Ember: Dive:ChamberRelic gives that one)
local function planRelic(d)
  local lo = d.lo
  local have = lo.relics or {}
  local sb = (lo.start >= DD.LIFT_FIRST and lo.start <= DD.LIFT_LAST) and lo.start or 1
  local reach = max(sb, DD.BiomeIndex(lo.rec) + 1)
  local list = {}
  for _, rl in ipairs(DD.RELICS) do
    local bio = DD.BIOMES[rl.biome]
    if not have[rl.key] and rl.biome >= sb and rl.biome <= reach and DD.BiomeOpen(rl.biome) and bio and not bio.chamber then
      list[#list + 1] = rl
    end
  end
  if #list == 0 then return end
  local rng = newRNG(PG.Hash(d.seed, "relic"))
  if not lo.relicSure and rng:Next() >= N.RELIC_CHANCE then return end
  local rl = list[rng:Int(1, #list)]
  local bio = DD.BIOMES[rl.biome]
  local top = max(3, bio.top + ((rl.biome == sb and sb > 1) and 4 or 2))
  local bot = min(bio.bottom - 1, top + 24)
  d.relicPlan = { r = rng:Int(top, bot), c = rng:Int(2, W - 2), id = rl.block, key = rl.key, biome = rl.biome }
end

table.insert(DD.GEN_HOOKS, function(d, k, r0, r1)
  -- the relic first (on plain rock, the nearest to its planned column), then the geodes
  local p = d.relicPlan
  if p and not p.placed and p.r >= r0 and p.r <= r1 then
    for off = 0, W do
      if p.placed then break end
      for side = 1, (off == 0) and 1 or 2 do
        local c = (side == 1) and p.c + off or p.c - off
        if c >= 1 and c < W and plainRock(d, idx(p.r, c)) then
          d.cell[idx(p.r, c)] = p.id
          p.c, p.placed = c, true
          break
        end
      end
    end
  end
  placeGeodes(d, k, r0, r1)
end)

table.insert(DD.INIT_HOOKS, function(d)
  d.geoN, d.geodes, d.geoOre, d.geoSecs, d.geoGlim = 0, {}, {}, 0, 0
  d.relicsFound, d.crystalsFound, d.relicGlim = {}, {}, 0
  planRelic(d)
end)

---------------------------------------------------------------- the loadout: the Ear, the Mining bonus, the Cabinet
local fill = DD.FillLoadout
function DD.FillLoadout(lo)
  local out = fill(lo)
  lo = type(lo) == "table" and lo or {}
  out.ear = max(0, min(6, floor(num(lo.ear, 0))))
  out.geoMult = max(0, num(lo.geoMult, 1))
  out.geoRare = lo.geoRare and true or false
  local function set(t)
    local s = {}
    if type(t) == "table" then for k, v in pairs(t) do if v == true and type(k) == "string" then s[k] = true end end end
    return s
  end
  out.cab, out.relics = set(lo.cab), set(lo.relics)
  out.relicSure = lo.relicSure and true or false
  return out
end

table.insert(DD.LOADOUT_HOOKS, function(self, st, lo, kit)
  lo.ear = st.up.ear or 0
  lo.geoMult = (self:MainProf() == "mining") and N.GEO_MINING or 1
  lo.geoRare = self:PGRareLeft("dd") > 0
  lo.cab, lo.relics = st.cab, st.relics
  if TCF.ddRelicSure then lo.relicSure = true; TCF.ddRelicSure = nil end
end)

---------------------------------------------------------------- the dive: breaking a geode or a relic
-- the biome's ore key (its first ore), for a geode's ore
local function biomeOre(b)
  local bio = DD.BIOMES[b]
  local o = bio and bio.ores and bio.ores[1]
  local def = o and BLOCKS[B[o[1]]]
  return def and def.ore or nil
end
DD.BiomeOre = biomeOre

function Dive:StartGeode(id, r, c)
  local def = BLOCKS[id]
  self.geoN = self.geoN + 1
  local cab = {}
  for k in pairs(self.lo.cab or {}) do cab[k] = true end
  for _, k in ipairs(self.crystalsFound) do cab[k] = true end
  local g = DD.NewGeode(PG.Hash(self.seed, "geode", self.geoN), def.tier, {
    ear = self.lo.ear, v = DD.BiomeValue(def.biome), ore = biomeOre(def.biome), biome = def.biome,
    rare = self.lo.geoRare, cab = cab,
    emit = function(kind, a) return self:Emit(kind, a) end,
  })
  g.r, g.c, g.block = r, c, id
  self.geo = g
  self:Release()
  self.dig, self.holdDir, self.holdStep, self.queued = nil, nil, nil, nil
  self:Emit("geode", { r = r, c = c, block = id, tier = def.tier })
  return g
end

-- the geode's loot goes into the Lockbox the moment it is graded (so a logout keeps it)
function Dive:BankGeode(g)
  local res = g.result
  if not res or g.banked then return end
  g.banked = true
  self.box.events = (self.box.events or 0) + res.glim
  self.geoGlim = self.geoGlim + res.glim
  if res.ore and res.oreN > 0 then self.geoOre[res.ore] = (self.geoOre[res.ore] or 0) + res.oreN end
  self.geoSecs = self.geoSecs + res.secs
  if res.find then
    self.finds = self.finds or {}
    self.finds[#self.finds + 1] = res.find
    self.geoFinds = (self.geoFinds or 0) + 1
  end
  if res.crystal then self.crystalsFound[#self.crystalsFound + 1] = res.crystal end
  self.geodes[#self.geodes + 1] = { tier = res.tier, grade = res.grade, time = res.time }
end

local emit = Dive.Emit
function Dive:Emit(kind, a)
  local ev = emit(self, kind, a)
  if kind == "geoGrade" and self.geo then self:BankGeode(self.geo) end
  return ev
end

function Dive:FoundRelic(def, r, c)
  for _, k in ipairs(self.relicsFound) do if k == def.relic then return end end
  self.relicsFound[#self.relicsFound + 1] = def.relic
  local g = floor(N.RELIC_V * DD.BiomeValue(def.biome))
  self.box.events = (self.box.events or 0) + g
  self.relicGlim = self.relicGlim + g
  self:Emit("relic", { r = r, c = c, block = def.id, key = def.relic, glim = g })
end

-- Executus's Ember, the chamber's relic: planRelic never lays a block in Ragnaros's chamber, so the
-- chamber finale (M8) gives it with d:ChamberRelic(). True when the Ember is new to this cat.
DD.CHAMBER_RELIC = "ember"
function Dive:ChamberRelic()
  local rl = DD.RELIC_BY_KEY[DD.CHAMBER_RELIC]
  if self.done or not rl or (self.lo.relics or {})[rl.key] then return false end
  for _, k in ipairs(self.relicsFound) do if k == rl.key then return false end end
  self:FoundRelic(BLOCKS[rl.block], self.cat.r, self.cat.c)
  return true
end

-- a geode cracked by a blast never opens: it counts as Shattered
function Dive:BlastGeode(def, r, c)
  self.geoN = self.geoN + 1
  local v = DD.BiomeValue(def.biome)
  local gr = DD.GEODE_GRADES[#DD.GEODE_GRADES]
  local g = { banked = false, result = { grade = #DD.GEODE_GRADES, tier = def.tier, crystals = 0, why = "blast",
              ore = biomeOre(def.biome), oreN = 0, secs = gr.secs, glim = floor(gr.glim * v + 0.5) } }
  self:BankGeode(g)
  self:Emit("geoBlast", { r = r, c = c, block = def.id, glim = g.result.glim })
end

local brk = Dive.Break
function Dive:Break(r, c, id)
  local def = BLOCKS[id]
  brk(self, r, c, id)
  if not def or self.done then return end
  if def.kind == "relic" then self:FoundRelic(def, r, c)
  elseif def.kind == "geode" and not self.geo then self:StartGeode(id, r, c) end
end

-- a bomb or firedamp: geodes in reach crack for good, a relic comes out whole
if Dive.Blast then
  local blast = Dive.Blast
  function Dive:Blast(r, c, radius, why)
    local R = radius or N.BLAST
    local R2 = R * R + 1
    local found = {}
    for dr = -R, R do
      for dc = -R, R do
        local rr, cc = r + dr, c + dc
        if dr * dr + dc * dc <= R2 and rr >= 0 and rr < ROWS and cc >= 0 and cc < W then
          local def = BLOCKS[self:Cell(rr, cc)]
          if def and (def.kind == "geode" or def.kind == "relic") then found[#found + 1] = { rr, cc, def } end
        end
      end
    end
    -- credited before the blast itself: it can hurt the cat to 0 paws and bank the dive, and what it
    -- digs out must be in that result (the base blast clears every diggable cell in the same circle)
    if not self.done then
      for _, f in ipairs(found) do
        if DD.Diggable(f[3].id) then
          if f[3].kind == "relic" then self:FoundRelic(f[3], f[1], f[2]) else self:BlastGeode(f[3], f[1], f[2]) end
        end
      end
    end
    return blast(self, r, c, radius, why)
  end
end

---------------------------------------------------------------- the dive waits while a geode is open
local step = Dive.Step
function Dive:Step(dt)
  if self.done or self.paused then return false end
  local g = self.geo
  if g then
    -- (the intro of a lift ride never overlaps a geode: geodes are only dug)
    g:Step(max(0, num(dt, N.STEP)))
    if g.phase == "gone" then self.geo = nil end
    return true
  end
  return step(self, dt)
end

-- the UI's clicks on the geode, in geode space
function Dive:GeodeStrike(x, y) local g = self.geo; if not g or self.done or self.paused then return nil end return g:Strike(x, y) end
function Dive:GeodeCollect(x, y) local g = self.geo; if not g or self.done or self.paused then return false end return g:Collect(x, y) end
-- (nothing to hear while the dive is paused: the lantern's clock is stopped then)
function Dive:GeodeListen(x, y) local g = self.geo; if not g or self.done or self.paused then return 0, false end return g:Listen(x, y) end
function Dive:GeodeDone()
  local g = self.geo
  if not g or g.phase ~= "result" then return false end
  g:Done()
  self.geo = nil
  return true
end

local click = Dive.Click
function Dive:Click(c, r, held, queued)
  if self.geo then return false end
  return click(self, c, r, held, queued)
end
local useKit = Dive.UseKit
if useKit then
  function Dive:UseKit(kind, r, c)
    if self.geo then return false end
    return useKit(self, kind, r, c)
  end
end
-- no Head Up in the middle of a geode (the panel's button waits); a logout still banks it
local headUp = Dive.HeadUp
function Dive:HeadUp()
  if self.geo and not self.done then return nil end
  return headUp(self)
end
local finish = Dive.Finish
function Dive:Finish(kind)
  if not self.done and self.geo then
    self.geo:Abort()
    self.geo = nil
  end
  return finish(self, kind)
end

---------------------------------------------------------------- what the dive says about a cell
local describe = Dive.Describe
function Dive:Describe(r, c)
  if r >= 0 and r < ROWS and c >= 0 and c < W then
    local id = self:Cell(r, c)
    local def = BLOCKS[id]
    if def and (def.kind == "geode" or def.kind == "relic") and not (self.MobIn and self:MobIn(r, c)) then
      local light = self:LightAt(r, c)
      if light == "dark" then return "Darkness" end
      local rock = BLOCKS[B[DD.BiomeAt(r).rock[1][1]]]
      if light ~= "lit" then return rock.name end
      local left = self:HitsLeft(r, c)
      local hits = string.format("%d %s", left, left == 1 and "hit" or "hits")
      if def.kind == "relic" then
        return string.format("Something old glints in the %s: %s. Dig it out for the Relic shelf.", rock.name:lower(), hits)
      end
      return string.format("%s: %s. Break it to play Geode Seams.", def.name, hits)
    end
  end
  return describe(self, r, c)
end

-- a crystal's or relic's name after "the" in a sentence: "the Elwynn Rose Quartz", but "Executus's Ember"
function DD.TheName(name)
  name = tostring(name or "")
  if name:match("^[^ ]+'s ") or name:match("^[Tt]he ") then return (name:gsub("^The ", "the ")) end
  return "the " .. name
end

---------------------------------------------------------------- what a dive brings home
local result = Dive.Result
function Dive:Result()
  local res = result(self)
  -- geode ore rides in the Lockbox: it is never halved and adds to the ore brought home
  local n = 0
  for k, v in pairs(self.geoOre or {}) do res.ore[k] = (res.ore[k] or 0) + v; n = n + v end
  res.geoOreN = n
  res.geoSecs = self.geoSecs or 0
  res.geoGlim, res.relicGlim = self.geoGlim or 0, self.relicGlim or 0
  local geodes, relics, crystals = {}, {}, {}
  for i, g in ipairs(self.geodes or {}) do geodes[i] = { tier = g.tier, grade = g.grade, time = g.time } end
  for i, k in ipairs(self.relicsFound or {}) do relics[i] = k end
  for i, k in ipairs(self.crystalsFound or {}) do crystals[i] = k end
  res.geodes, res.relics, res.crystals = geodes, relics, crystals
  return res
end

-- Trade Gold: the geodes' seconds join the dive's, in the same one payment (inside the day's cap)
local goldSeconds = DD.GoldSeconds
if goldSeconds then
  function DD.GoldSeconds(res, valuable)
    return goldSeconds(res, valuable) + max(0, num(res.geoSecs, 0))
  end
end

---------------------------------------------------------------- the Cabinet (per cat)
-- the crystals of row k (1 to 3): tiers 3k-2 to 3k
function DD.CabinetRow(k)
  local out = {}
  for _, c in ipairs(DD.CRYSTALS) do if c.tier >= 3 * k - 2 and c.tier <= 3 * k then out[#out + 1] = c end end
  return out
end
function TCF:DeepdelveCabinet()
  local st = self:DeepdelveState()
  local crystals, relics = 0, 0
  for _, c in ipairs(DD.CRYSTALS) do if st.cab[c.key] then crystals = crystals + 1 end end
  for _, rl in ipairs(DD.RELICS) do if st.relics[rl.key] then relics = relics + 1 end end
  local rows = {}
  for k = 1, #DD.CABINET_ROWS do
    local have, list = 0, DD.CabinetRow(k)
    for _, c in ipairs(list) do if st.cab[c.key] then have = have + 1 end end
    rows[k] = { have = have, total = #list, done = have >= #list and #list > 0 }
  end
  return { crystals = crystals, crystalsAll = #DD.CRYSTALS, relics = relics, relicsAll = #DD.RELICS, rows = rows }
end

-- the Cabinet's cosmetics: { key, name, slot, id, how, earned, owned, ready (the item is in the game) }
function TCF:DeepdelveCabinetRewards(class)
  local cab = self:DeepdelveCabinet()
  local owned = self.Owned and self:Owned(class or self.tradeClass or self.db.class) or {}
  local out = {}
  for _, r in ipairs(DD.CABINET_ROWS) do
    out[#out + 1] = { key = r.key, name = r.name, slot = r.slot, id = r.id, how = string.format("crystal row %d", r.row),
                      earned = cab.rows[r.row] and cab.rows[r.row].done or false, owned = owned[r.id] and true or false,
                      ready = TCF.ITEMS and TCF.ITEMS[r.id] ~= nil }
  end
  for _, r in ipairs(DD.RELIC_REWARDS) do
    out[#out + 1] = { key = r.key, name = r.name, slot = r.slot, id = r.id, how = string.format("%d relics", r.n),
                      earned = cab.relics >= r.n, owned = owned[r.id] and true or false,
                      ready = TCF.ITEMS and TCF.ITEMS[r.id] ~= nil }
  end
  return out
end

-- gives the cat every Cabinet cosmetic it has earned and doesn't own yet (an item still to come to the
-- game stays earned and is given when it arrives), and the title for all 18 crystals. -> list given
function TCF:DeepdelveCabinetGrant()
  local class = self.tradeClass or self.db.class
  local given = {}
  for _, r in ipairs(self:DeepdelveCabinetRewards(class)) do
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
  local cab = self:DeepdelveCabinet()
  if cab.crystals >= cab.crystalsAll and self.EarnTitle then self:EarnTitle(DD.GEODE_TITLE, self.tradeQuiet) end
  return given
end

---------------------------------------------------------------- banking: stats, streaks, the Cabinet, TapCoins
table.insert(DD.BANK_HOOKS, function(self, st, res, report, recBefore)
  local s, geo = st.stats, st.geo
  local perfect = 0
  report.geodes = {}
  for _, g in ipairs(type(res.geodes) == "table" and res.geodes or {}) do
    local gi = floor(num(g.grade, 4))
    if gi >= 1 and gi <= 4 then
      s.geodes[gi] = s.geodes[gi] + 1
      report.geodes[gi] = (report.geodes[gi] or 0) + 1
      if gi == 1 then
        perfect = perfect + 1
        geo.perfect = geo.perfect + 1
        geo.streak = geo.streak + 1
        geo.bestStreak = max(geo.bestStreak, geo.streak)
      else
        geo.streak = 0
      end
      local tier = DD.GEODE_TIERS[floor(num(g.tier, 0))]
      local t = num(g.time, 0)
      if tier and gi <= 3 and t > 0 then
        local best = geo.best[tier.key]
        if not best or t < best then geo.best[tier.key] = t; report.geoBest = report.geoBest or tier.key end
      end
    end
  end
  -- the Cabinet: new crystals and relics, the cosmetics they earn
  report.newCrystals, report.newRelics = {}, {}
  for _, k in ipairs(type(res.crystals) == "table" and res.crystals or {}) do
    local c = DD.CRYSTAL_BY_KEY[k]
    if c and not st.cab[k] then
      st.cab[k] = true
      report.newCrystals[#report.newCrystals + 1] = k
      if not self.tradeQuiet and self.Print then
        self:Print(string.format("Deepdelve: new in the Cabinet, %s, from a Perfect %s.", DD.TheName(c.name), DD.GEODE_TIERS[c.tier].name), true)
      end
    end
  end
  for _, k in ipairs(type(res.relics) == "table" and res.relics or {}) do
    local rl = DD.RELIC_BY_KEY[k]
    if rl and not st.relics[k] then
      st.relics[k] = true
      report.newRelics[#report.newRelics + 1] = k
      if not self.tradeQuiet and self.Print then
        self:Print(string.format("Deepdelve: your cat found %s. It goes on the Relic shelf in the Cabinet.", DD.TheName(rl.name)), true)
      end
    end
  end
  report.cosmetics = self:DeepdelveCabinetGrant()
  -- TapCoins: the account's first Perfect geode of the day
  if perfect > 0 and not PG.inIdle and self:PGTake("dd", "firstPerfect", 1, 1, "day", "account") >= 1 then
    local got = self:PGCoins("dd", N.COIN_PERFECT)
    report.coins = (report.coins or 0) + got
    report.perfectCoins = got
  end
  if (res.geoGlim or 0) > 0 or (res.relicGlim or 0) > 0 then report.lockboxEvents = (res.geoGlim or 0) + (res.relicGlim or 0) end
end)

---------------------------------------------------------------- test boosts
local function running() local d = TCF.ddDive; return (d and not d.done) and d or nil end
local function besideCat(d)
  local r, c = d.cat.r + 1, d.cat.c
  if c < 1 then c = 1 end
  return r, c
end
DD.GEODE_BOOSTS = {
  { "dd_geode_here", "Dive: a geode under the cat", function(self)
      local d = running()
      if not d or d.geo then return false end
      local r, c = besideCat(d)
      local def = DD.GeodeBlockAt(r) or DD.GEODE_BLOCKS[1]
      if not DD.BiomeOpen(def.biome) then def = DD.GEODE_BLOCKS[1] end
      d:SetCell(r, c, def.id)
      d.wver = d.wver + 1
    end },
  { "dd_geode_play", "Dive: open a geode now", function(self)
      local d = running()
      if not d or d.geo then return false end
      local def = DD.GeodeBlockAt(d.cat.r) or DD.GEODE_BLOCKS[1]
      if not DD.BiomeOpen(def.biome) then def = DD.GEODE_BLOCKS[1] end
      d:StartGeode(def.id, d.cat.r, d.cat.c)
    end },
  { "dd_geode_show", "Geode: show the seams", function(self)
      local d = running()
      if not (d and d.geo) then return false end
      for _, s in ipairs(d.geo.segs) do s.hint = true end
    end },
  { "dd_relic_here", "Dive: a relic under the cat", function(self)
      local d = running()
      if not d then return false end
      local st = self:DeepdelveState()
      local pick
      for _, rl in ipairs(DD.RELICS) do if not st.relics[rl.key] and DD.BiomeOpen(rl.biome) then pick = rl; break end end
      if not pick then return false end
      local r, c = besideCat(d)
      d:SetCell(r, c, pick.block)
      d.wver = d.wver + 1
    end },
  { "dd_relic_next", "Deepdelve: a relic in the next dive", function(self) TCF.ddRelicSure = true end },
  { "dd_cabinet_fill", "Deepdelve: fill the Cabinet (crystals and relics)", function(self)
      local st = self:DeepdelveState()
      for _, c in ipairs(DD.CRYSTALS) do st.cab[c.key] = true end
      for _, rl in ipairs(DD.RELICS) do st.relics[rl.key] = true end
      self:DeepdelveCabinetGrant()
    end },
  { "dd_cabinet_row", "Deepdelve: the first row of crystals and 4 relics", function(self)
      local st = self:DeepdelveState()
      for _, c in ipairs(DD.CabinetRow(1)) do st.cab[c.key] = true end
      for i = 1, 4 do st.relics[DD.RELICS[i].key] = true end
      self:DeepdelveCabinetGrant()
    end },
  { "dd_cabinet_empty", "Deepdelve: empty the Cabinet and the geode stats", function(self)
      local st = self:DeepdelveState()
      st.cab, st.relics = {}, {}
      st.geo = { perfect = 0, streak = 0, bestStreak = 0, best = {} }
      st.stats.geodes = { 0, 0, 0, 0 }
    end },
  { "dd_ear_max", "Deepdelve: Geologist's Ear to level 6", function(self)
      local st = self:DeepdelveState()
      st.up.ear = DD.UPGRADE_BY_KEY.ear.max
    end, true },
}
if TCF.RegisterTestBoost then
  for _, b in ipairs(DD.GEODE_BOOSTS) do TCF.RegisterTestBoost("Deepdelve", b[1], b[2], b[3], b[4] and { all = true } or nil) end
end
-- (the first Perfect geode's TapCoins sit in the account's day counters, which the "deepdelve" day reset clears)
