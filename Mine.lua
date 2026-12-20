-- TapCatForever: the Fargodeep Claim's rules (1.9.0). Frame-free: the mine screen (UI_Mine.lua, later)
-- draws what this file decides and never decides a rule itself.
--   TCF:MineState()    the account's mine (db.mine, made the first time it is needed; old saves are fine)
--   TCF:MineClaim()    the world with what was dug (MineSave.lua's claim)
--   TCF:Miner()        the cat in the mine: M:Press(r, c, "left" | "right")  M:Release()  M:Step(dt)
--                      M:GoCamp()  M:GoUp()  M:BackToFace()  M:Place(key, r, c)  M:PickUp(r, c)  M:Select(key)
--                      M:CatPos() -> r, c (fractional while it moves)  M:PopEvents() -> list, n
--                      M:Power(L)  M:SwingTime()  M:HitsAt(r, c)  M:Describe(r, c)  M:LightRadius()  M:SightRadius()
--                      M:DamageAt(r, c)  M:Wear(i)  M:ForgetWear()
-- The rules (design section 2): a left-click on a block next to the cat is one swing; holding keeps
-- swinging, and when the block breaks the cat steps in and keeps going the same way (down sinks a shaft,
-- sideways drives a tunnel, up hangs a ladder in every cell), at most 12 blocks a press. A click further
-- away walks there along the tunnels first. Right-click within 2 cells places the selected thing (a
-- ladder; a lamp; Fill with Dirt; (v2) a Cart Stop) or picks a placed one up again with a full refund. (1.9.1, M7) A ladder
-- is one of the cat's own, made by its crafting profession (MineClimb.lua): hanging one takes it, picking it up gives it back.
-- Falls are free and do no harm. Swings = ceil(H / power), however many (v2: there is no "too hard", a
-- block far below the pick just takes a lot of swings); one swing takes 0.40 s (Strong Haft: down to
-- 0.32 s), Mining-family cats swing 10% faster. The cracks are remembered: the last N.WEAR blocks the cat
-- hit this session keep their swings, and the one it was working on is saved (sv.wear). Every block drops
-- something into the digging cat's own Bag (s.mats), with extras fixed per cell by the seed; rare nodes give
-- that cat's family a rare find.
-- There is no timer, energy, hazard, creature or daily cap.
local ADDON, TCF = ...
local MN = TCF.MINE
local N = MN.N
local floor, min, max, abs, huge = math.floor, math.min, math.max, math.abs, math.huge
local BLOCKS, B = MN.BLOCKS, MN.B
local SURFACE = MN.SURFACE

---------------------------------------------------------------- the account's mine
function TCF:MineState()
  local db = self.db
  if type(db.mine) ~= "table" then db.mine = MN.SaveDefaults() end
  local sv = db.mine
  if self.mineRepaired ~= sv then
    MN.SaveRepair(sv)
    self.mineRepaired = sv
  end
  return sv
end
function TCF:MineClaim()
  local sv = self:MineState()
  local cl = self.mineClaim
  if not cl or cl.sv ~= sv or cl.world.seed ~= sv.seed then
    cl = MN.NewClaim(sv)
    self.mineClaim, self.miner = cl, nil
  end
  return cl
end
function TCF:Miner()
  local cl = self:MineClaim()
  if not self.miner or self.miner.claim ~= cl then self.miner = MN.NewMiner(self, cl) end
  return self.miner
end
-- forgets the cached world and cat (a reset, a test that swaps db.mine)
function TCF:MineForget() self.mineClaim, self.miner, self.mineRepaired = nil, nil, nil end

---------------------------------------------------------------- the miner
local Miner = {}
Miner.__index = Miner
MN.Miner = Miner

function MN.NewMiner(T, claim)
  local sv = claim.sv
  local m = setmetatable({
    T = T, claim = claim, sv = sv,
    r = sv.pos[1], c = sv.pos[2],
    pathR = {}, pathC = {}, pathN = 0, pathI = 0, stepT = 0, stepDur = 0, fromR = 0, fromC = 0, moving = false, travel = false,
    swinging = false, sr = 0, sc = 0, swingT = 0, swingDur = 0,
    dmgR = nil, dmgC = nil, dmg = 0,
    -- (v2) the cracks of the last N.WEAR blocks hit this session: a ring of { r, c, n } rows, reused
    wearR = {}, wearC = {}, wearN = {}, wearT = {}, nWear = 0, wearAt = 0,
    held = false, fresh = false, holdCount = 0, dirR = 0, dirC = 0, replans = 0,
    iKind = nil, iR = 0, iC = 0,
    selected = "ladder",
    ev = {}, evN = 0,
  }, Miner)
  -- a cat saved inside rock (a broken save) goes back to the camp
  if not m:Passable(m.r, m.c) then m.r, m.c = SURFACE, m:SurfaceSpot(MN.CAMP_COL) end
  -- the block it was working on when the game last saved keeps its cracks
  local w = sv.wear
  if type(w) == "table" and MN.Diggable(claim:Cell(w[1], w[2])) then
    m:AddWear(w[1], w[2], w[3])
    m.dmgR, m.dmgC, m.dmg = w[1], w[2], w[3]
  end
  return m
end

---------------------------------------------------------------- events for the screen (a pool, no garbage)
local EV_MAX = 64
function Miner:Emit(kind, r, c, a, b, x)
  local n = min(EV_MAX, self.evN + 1)
  self.evN = n
  local e = self.ev[n]
  if not e then e = {}; self.ev[n] = e end
  e.kind, e.r, e.c, e.a, e.b, e.x = kind, r, c, a, b, x
end
function Miner:PopEvents()
  local n = self.evN
  self.evN = 0
  return self.ev, n
end

---------------------------------------------------------------- the world around the cat
function Miner:Cell(r, c) return self.claim:Cell(r, c) end
function Miner:Passable(r, c)
  if r < SURFACE then return false end
  return MN.Passable(self.claim:Cell(r, c))
end
-- the cat stands here: on something solid, on a ladder, or on top of one
function Miner:Supported(r, c)
  local cl = self.claim
  return MN.Solid(cl:Cell(r + 1, c)) or cl:Ladder(r, c) or cl:Ladder(r + 1, c)
end
function Miner:Up() return self.sv.up end
function Miner:Pick() return MN.Pick(self.sv.up.pick) or MN.PICKS[1] end
-- (v2, step 6) the pick's power: the pick and its Whetstone, times the Forge Stars (+1% each, up to +20%, everywhere) and,
-- given a layer L, that layer's Mastery (+0.75% a rank there). MineLadder.lua holds both.
function Miner:Power(L)
  local sv = self.sv
  local up = sv.up
  local p = MN.Power(up.pick, up.whet)
  if MN.StarMult then p = p * MN.StarMult(sv) end
  if L and MN.MasteryMult then p = p * MN.MasteryMult(sv, L) end
  return p
end
-- seconds a swing: the Strong Haft, and 10% faster for a Mining-family cat (Warrior, Paladin)
function Miner:SwingTime()
  local t = N.HAFT[(self.sv.up.haft or 0) + 1] or N.SWING
  local T = self.T
  if T.MainProf and T:MainProf() == "mining" then t = t * N.FAMILY end
  return t
end
function Miner:LightRadius() return N.LIGHT[(self.sv.up.lamp or 0) + 1] or N.LIGHT[1] end
function Miner:HitsAt(r, c)
  local id = self.claim:Cell(r, c)
  local L = self.claim:LayerAt(r, c)
  return MN.Hits(MN.BlockH(id, r, L), self:Power(L))
end
-- what the panel says about a cell: name, swings (nil when it can't be dug)
function Miner:Describe(r, c)
  local id = self.claim:Cell(r, c)
  local d = BLOCKS[id]
  local placed = self.claim:Item(r, c)
  if not MN.Diggable(id) then
    local name = d and d.name or "?"
    if self.claim:Ladder(r, c) then name = MN.LadderKind and MN.LadderKind(self.T).name or "Ladder" end
    if placed and MN.PLACE_BY_CODE[placed] then name = MN.PLACE_BY_CODE[placed].name end
    return name, nil
  end
  return d.name, self:HitsAt(r, c)
end

---------------------------------------------------------------- (v2) the cracks the cat leaves
-- the swings block (r, c) has taken (0: none remembered)
function Miner:DamageAt(r, c)
  local R, C = self.wearR, self.wearC
  for i = 1, self.nWear do
    if R[i] == r and C[i] == c then return self.wearN[i] end
  end
  return 0
end
-- the i-th remembered block: r, c, swings (for the screen)
function Miner:Wear(i) return self.wearR[i], self.wearC[i], self.wearN[i] end
-- sets the swings block (r, c) has taken (0 forgets it); when N.WEAR are remembered, the block hit longest
-- ago goes for a new one (wearAt counts the hits: each row keeps the count of its last hit in wearT)
function Miner:AddWear(r, c, n)
  local R, C, W, T = self.wearR, self.wearC, self.wearN, self.wearT
  local k = self.nWear
  for i = 1, k do
    if R[i] == r and C[i] == c then
      if n > 0 then
        W[i] = n
        self.wearAt = self.wearAt + 1
        T[i] = self.wearAt
        return
      end
      -- forgotten: the last row fills its place
      R[i], C[i], W[i], T[i] = R[k], C[k], W[k], T[k]
      R[k], C[k], W[k], T[k] = nil, nil, nil, nil
      self.nWear = k - 1
      return
    end
  end
  if n <= 0 then return end
  local i
  if k < N.WEAR then
    i = k + 1
    self.nWear = i
  else
    i = 1
    for j = 2, k do if T[j] < T[i] then i = j end end
  end
  self.wearAt = self.wearAt + 1
  R[i], C[i], W[i], T[i] = r, c, n, self.wearAt
end
function Miner:ForgetWear()
  for i = 1, self.nWear do self.wearR[i], self.wearC[i], self.wearN[i], self.wearT[i] = nil, nil, nil, nil end
  self.nWear, self.wearAt = 0, 0
  self.dmgR, self.dmgC, self.dmg = nil, nil, 0
  self.sv.wear = nil
end
-- the cat's place on screen: fractional while a step is under way
function Miner:CatPos()
  if not self.moving then return self.r, self.c end
  local t = self.stepDur > 0 and min(1, self.stepT / self.stepDur) or 1
  local tr, tc = self.pathR[self.pathI], self.pathC[self.pathI]
  return self.fromR + (tr - self.fromR) * t, self.fromC + (tc - self.fromC) * t
end
function Miner:Busy() return self.moving or self.swinging end

---------------------------------------------------------------- paths along the tunnels
-- a breadth-first search over the cells the cat can reach: walking, climbing ladders, hopping up one
-- cell or across a hole one cell wide, and falling (an unsupported cell can only be fallen through).
-- The tables are reused and emptied after every search, so they never hold more than one search's
-- cells (at most N.PATH_MAX), and a search that looked at many cells drops them for new ones (garbage
-- once a click, never a frame). cell: each cell the search looked at, looked up once (claim:Way): 0 the
-- cat can't go there, 1 open, 2 open with a ladder.
local qR, qC, par, seen, cell, probed, nProbed = {}, {}, {}, {}, {}, {}, 0
local tmpR, tmpC = {}, {}
local BIG = 4096
-- (v2) keys relative to where the search starts, so it works anywhere in an endless mine: (dr + 16384) *
-- 32768 + (dc + 16384), the cell below is k + 32768. N.PATH_MAX (12,000 cells) keeps a search well inside
-- the 16,384 cells each way the key allows.
local SPAN, HALF = 32768, 16384
local LIM = HALF - 4   -- (a search never queues a cell this far from its start: hops across holes go 2 a step)
local R0, C0 = 0, 0
local function nkey(r, c) return (r - R0 + HALF) * SPAN + (c - C0 + HALF) end
local NB = { { 0, -1 }, { 0, 1 }, { -1, 0 }, { 1, 0 }, { -1, -1 }, { -1, 1 }, { 0, -2 }, { 0, 2 } }
local function info(m, r, c)
  local k = (r - R0 + HALF) * SPAN + (c - C0 + HALF)
  local v = cell[k]
  if not v then
    v = m.claim:Way(r, c)
    cell[k] = v
    nProbed = nProbed + 1
    probed[nProbed] = k
  end
  return v
end
-- Miner:Supported through the cache: something solid below, a ladder here or below
local function holds(m, r, c)
  local k = (r - R0 + HALF) * SPAN + (c - C0 + HALF)
  local b = cell[k + SPAN] or info(m, r + 1, c)
  return b ~= 1 or (cell[k] or info(m, r, c)) == 2
end
local function forget(tail)
  if tail > BIG or nProbed > BIG then
    qR, qC, par, seen, cell, probed = {}, {}, {}, {}, {}, {}
  else
    for i = 1, tail do
      local k = nkey(qR[i], qC[i])
      seen[k], par[k] = nil, nil
    end
    for i = 1, nProbed do cell[probed[i]] = nil end
  end
  nProbed = 0
end
MN.PathKey = function(r, c, r0, c0) return (r - r0 + HALF) * SPAN + (c - c0 + HALF) end

-- mode "at": reach (tr, tc); "dig": stand next to (tr, tc) on something; nearest: settle for the cell
-- closest to the target when it can't be reached. Returns the path's length (0: already there) or nil.
function Miner:Search(r0, c0, tr, tc, mode, nearest)
  if mode == "dig" then
    -- a block with nowhere to stand beside it (deep in the rock) can't be reached: no search at all
    local any = false
    for j = 1, 4 do
      local nr, nc = tr + NB[j][1], tc + NB[j][2]
      if self:Passable(nr, nc) and self:Supported(nr, nc) then any = true; break end
    end
    if not any then return nil end
  end
  R0, C0 = r0, c0
  local head, tail = 1, 1
  qR[1], qC[1] = r0, c0
  local k0 = nkey(r0, c0)
  seen[k0], par[k0] = true, false
  local found, bestK, bestD = nil, nil, huge
  local cap = N.PATH_MAX
  while head <= tail do
    local r, c = qR[head], qC[head]
    head = head + 1
    local k = nkey(r, c)
    local sup = holds(self, r, c)
    local d = abs(r - tr) + abs(c - tc)
    if mode == "dig" then
      if d == 1 and sup then found = k; break end
    elseif d == 0 then
      found = k; break
    end
    if nearest and sup and d < bestD then bestD, bestK = d, k end
    if tail < cap then
      for j = 1, sup and #NB or 0 do
        local dr, dc = NB[j][1], NB[j][2]
        local nr, nc = r + dr, c + dc
        local nk = nkey(nr, nc)
        local nv = not seen[nk] and abs(nc - C0) < LIM and abs(nr - R0) < LIM and (cell[nk] or info(self, nr, nc)) or 0
        if nv ~= 0 then
          local ok = true
          if dr == -1 and dc == 0 then
            ok = nv == 2 or info(self, r, c) == 2
          elseif dr == -1 then
            -- a hop up one cell: room above the cat, and somewhere to stand
            ok = info(self, r - 1, c) ~= 0 and holds(self, nr, nc)
          elseif dc == 2 or dc == -2 then
            -- a hop across a hole one cell wide
            local mc = c + dc / 2
            ok = info(self, r, mc) ~= 0 and not holds(self, r, mc) and holds(self, nr, nc)
          end
          if ok then
            seen[nk], par[nk] = true, k
            tail = tail + 1
            qR[tail], qC[tail] = nr, nc
          end
        end
      end
      if not sup then
        local nr = r + 1
        local nk = nkey(nr, c)
        if not seen[nk] and nr - R0 < LIM and info(self, nr, c) ~= 0 then
          seen[nk], par[nk] = true, k
          tail = tail + 1
          qR[tail], qC[tail] = nr, c
        end
      end
    end
  end
  local k = found or (nearest and bestK) or nil
  local n
  if k then
    -- walk back to the start
    n = 0
    while par[k] do
      n = n + 1
      local dr = floor(k / SPAN)
      tmpR[n], tmpC[n] = dr - HALF + R0, k - dr * SPAN - HALF + C0
      k = par[k]
    end
  end
  forget(tail)
  return n
end

-- seconds the step from (r, c) to (nr, nc) takes
function Miner:StepDur(r, c, nr, nc)
  local t
  if nr > r and not self.claim:Ladder(nr, nc) then t = N.FALL
  elseif nr ~= r then t = N.CLIMB
  else t = N.WALK end
  if self.travel then t = min(t, self.travelStep or t) end
  return t
end
-- the found path (tmpR/tmpC, n cells, last first) after the cell the cat is at or stepping into
function Miner:FollowFound(n)
  local base
  if self.moving then base = self.pathI else base = 0 end
  for i = 1, n do
    self.pathR[base + i], self.pathC[base + i] = tmpR[n - i + 1], tmpC[n - i + 1]
  end
  self.pathN = base + n
  if not self.moving and n > 0 then self:BeginStep(1) end
end
function Miner:BeginStep(i)
  local fr, fc
  if i == 1 then fr, fc = self.r, self.c else fr, fc = self.pathR[i - 1], self.pathC[i - 1] end
  self.pathI, self.fromR, self.fromC = i, fr, fc
  self.stepT = 0
  self.stepDur = self:StepDur(fr, fc, self.pathR[i], self.pathC[i])
  self.moving = true
end
-- plans a path from where the cat is (or is stepping into) and follows it
function Miner:PathTo(tr, tc, mode, nearest)
  local r0, c0 = self.r, self.c
  if self.moving then r0, c0 = self.pathR[self.pathI], self.pathC[self.pathI] end
  local n = self:Search(r0, c0, tr, tc, mode, nearest)
  if not n then return false end
  if self.moving then self.pathN = self.pathI end
  self:FollowFound(n)
  return true
end
-- one step straight to a neighbouring cell (stepping into a broken block)
function Miner:Walk1(r, c)
  tmpR[1], tmpC[1] = r, c
  self:FollowFound(1)
end
-- falls straight down to the first cell that holds it (free, no harm)
function Miner:Settle()
  if self.moving or self:Supported(self.r, self.c) then return end
  local r, n = self.r, 0
  while not self:Supported(r, self.c) and self:Passable(r + 1, self.c) and n < 400 do
    r = r + 1
    n = n + 1
    tmpR[n], tmpC[n] = r, self.c
  end
  if n == 0 then return end
  -- tmp holds the cells first to last; FollowFound wants last first
  for i = 1, floor(n / 2) do
    tmpR[i], tmpR[n - i + 1] = tmpR[n - i + 1], tmpR[i]
  end
  self:FollowFound(n)
  self:Emit("fall", self.r, self.c, n)
end

---------------------------------------------------------------- the clock (the screen calls Step every frame)
function Miner:Step(dt)
  local budget = tonumber(dt) or 0
  if budget ~= budget or budget < 0 then budget = 0 end
  for _ = 1, 400 do
    if self.moving then
      local need = self.stepDur - self.stepT
      if budget < need then self.stepT = self.stepT + budget; return end
      budget = budget - need
      self:EndStep()
    elseif self.swinging then
      local need = self.swingDur - self.swingT
      if budget < need then self.swingT = self.swingT + budget; return end
      budget = budget - need
      self:LandSwing()
    else
      return
    end
  end
end
function Miner:EndStep()
  local i = self.pathI
  self.r, self.c = self.pathR[i], self.pathC[i]
  if i < self.pathN and self:Passable(self.pathR[i + 1], self.pathC[i + 1]) then
    self:BeginStep(i + 1)
    return
  end
  self.moving, self.travel, self.pathN, self.pathI = false, false, 0, 0
  self:Arrive()
end
-- the cat stands somewhere new: it falls if nothing holds it, the save learns where it is, then it does
-- what it was asked to do next
function Miner:Arrive()
  self:Settle()
  if self.moving then return end
  local sv = self.sv
  sv.pos[1], sv.pos[2] = self.r, self.c
  if self.r > sv.stats.deepest then
    local old = sv.stats.deepest
    sv.stats.deepest = self.r
    -- (v2, step 6) a depth marker every 10 new rows (MineLadder.lua)
    if self.Deeper then self:Deeper(old, self.r) end
  end
  if self.r >= 0 then
    local L = self.claim:LayerAt(self.r, self.c)
    if not sv.reached[L] then self:Reach(L) end
  end
  self:Act()
end
-- the first time the account reaches a layer: TapCoins once ever (design 8). (M4) Which layers have paid is
-- kept on the account (db.mineLayerCoins), outside the mine's own save, so a mine started over never pays again.
-- (v2) They wait for a pick at most one layer behind (MN.LayerCoinsPick): a cat that sinks a shaft with the
-- Old Kobold Pick sees every layer, and each layer's TapCoins come the moment its pick is made.
function Miner:Reach(L)
  self.sv.reached[L] = true
  local T = self.T
  local coins = TCF.MineLayerCoinsDue(T, L)
  local paid = coins > 0 and MN.LayerCoinsReady(self.sv, L) and TCF.MinePayLayer(T, L) or 0
  self:Emit("layer", self.r, self.c, L, paid, coins > 0 and paid == 0 and coins or nil)
  if T.Print then
    if coins > 0 and paid == 0 then
      local _, pick = MN.LayerCoinsPick(L)
      T:Print(string.format("Your cat reached %s for the first time. Its %s TapCoins come when you make the %s.",
        MN.LayerInText(L), TCF.Commas(coins), pick.name), true)
    else
      T:Print(string.format("Your cat reached %s for the first time%s.", MN.LayerInText(L),
        paid > 0 and (": +" .. TCF.Commas(paid) .. " TapCoins") or ""), true)
    end
  end
end
-- (v2) the TapCoins layer L still has to pay this account (0: none, or paid already)
function TCF.MineLayerCoinsDue(T, L)
  local coins = MN.LayerCoins(L)
  local db = T and T.db
  if coins > 0 and type(db) == "table" and type(db.mineLayerCoins) == "table" and db.mineLayerCoins[L] then return 0 end
  return coins
end
-- (v2, step 5) the deepest layer a save has reached (the Deeps go on, so the loops over reached layers stop here)
function MN.ReachedMax(sv)
  local top = 1
  if type(sv) == "table" and type(sv.reached) == "table" then
    for k, v in pairs(sv.reached) do if v == true and type(k) == "number" and k > top then top = k end end
  end
  return top
end
-- the mine's pick is good enough for layer L's TapCoins
function MN.LayerCoinsReady(sv, L)
  local need = MN.LayerCoinsPick(L)
  local have = type(sv) == "table" and type(sv.up) == "table" and tonumber(sv.up.pick) or 1
  return have >= need
end
-- pays layer L's TapCoins once ever; -> what it paid
function TCF.MinePayLayer(T, L)
  local coins = TCF.MineLayerCoinsDue(T, L)
  if coins <= 0 then return 0 end
  local db = T.db
  if type(db) == "table" then
    if type(db.mineLayerCoins) ~= "table" then db.mineLayerCoins = {} end
    db.mineLayerCoins[L] = true
  end
  if T.AddCoins then T:AddCoins(coins, true) end
  return coins
end
-- the first layer this mine reached whose TapCoins still wait for a better pick: L, coins, the pick (nil: none)
function TCF:MineLayerCoinsWaiting()
  local sv = type(self.db) == "table" and type(self.db.mine) == "table" and self.db.mine or nil
  if not sv or type(sv.reached) ~= "table" then return nil end
  for L = 2, MN.ReachedMax(sv) do
    if sv.reached[L] == true then
      local coins = TCF.MineLayerCoinsDue(self, L)
      if coins > 0 and not MN.LayerCoinsReady(sv, L) then
        local _, pick = MN.LayerCoinsPick(L)
        return L, coins, pick
      end
    end
  end
  return nil
end
-- pays every layer this mine reached whose TapCoins were waiting for the pick it has now (the camp calls it
-- when a pick is made). -> TapCoins paid
function TCF:MinePayWaitingLayers()
  local sv = type(self.db) == "table" and type(self.db.mine) == "table" and self.db.mine or nil
  if not sv or type(sv.reached) ~= "table" then return 0 end
  local total = 0
  for L = 2, MN.ReachedMax(sv) do
    if sv.reached[L] == true and MN.LayerCoinsReady(sv, L) then
      local paid = TCF.MinePayLayer(self, L)
      if paid > 0 then
        total = total + paid
        if self.Print then
          self:Print(string.format("Your %s pays the TapCoins for %s: +%s TapCoins.", (MN.PickOf(sv)).name,
            MN.LayerInText(L), TCF.Commas(paid)), true)
        end
        local m = self.miner
        if m and m.sv == sv then m:Emit("layercoins", m.r, m.c, L, paid) end
      end
    end
  end
  return total
end

---------------------------------------------------------------- input
-- what the cat was asked to do: "dig" (a block), "dir" (keep digging the held way), "walk" (to a cell)
function Miner:Press(r, c, button)
  r, c = floor(tonumber(r) or 0), floor(tonumber(c) or 0)
  if button == "right" then return self:RightClick(r, c) end
  self.held, self.fresh, self.holdCount, self.replans = true, true, 0, 0
  local id = self.claim:Cell(r, c)
  if MN.Diggable(id) then
    self.iKind, self.iR, self.iC = "dig", r, c
  elseif self:Passable(r, c) then
    self.iKind, self.iR, self.iC = "walk", r, c
  else
    self.iKind = nil
    self:Emit("cant", r, c)
    return false
  end
  if self.moving and self.iKind then
    -- re-plan from the step under way (a click ends Go to camp's quick travel too)
    self.travel = false
    if self.iKind == "walk" then
      self.iKind = nil
      if not self:PathTo(r, c, "at", true) then self:Emit("nopath", r, c) end
    elseif abs(r - self.pathR[self.pathI]) + abs(c - self.pathC[self.pathI]) == 1 then
      self.pathN = self.pathI   -- it digs once this step ends
    elseif not self:PathTo(r, c, "dig") then
      self.iKind = nil
      self:Emit("nopath", r, c)
    end
    return true
  end
  self:Act()
  return true
end
function Miner:Release() self.held = false end

-- starts on what the cat was asked to do, when it is free to
function Miner:Act()
  local k = self.iKind
  if not k or self.moving or self.swinging then return end
  if not self:Supported(self.r, self.c) then self:Settle(); return end
  local r, c = self.iR, self.iC
  if k == "dir" then r, c = self.r + self.dirR, self.c + self.dirC end
  if k == "dig" or k == "dir" then
    if not MN.Diggable(self.claim:Cell(r, c)) then self.iKind = nil; return end
    if abs(r - self.r) + abs(c - self.c) == 1 then
      if k == "dig" then self.dirR, self.dirC = r - self.r, c - self.c end
      self:StartSwing(r, c)
    elseif k == "dig" and self.replans < 3 then
      self.replans = self.replans + 1
      local ok = self:PathTo(r, c, "dig")
      -- (1.9.1, M7 review) a block higher up the same column, over an open cell with no ladder (a climb that stopped when
      -- the ladders ran out): the cat hangs its ladders, climbs in and digs on (MineClimb.lua)
      if not ok and c == self.c and r < self.r - 1 and self.ClimbOpen and self:ClimbOpen() then
        if self.moving then self.replans = self.replans - 1 else self.iKind = nil end
      elseif not ok then
        self.iKind = nil
        self:Emit("nopath", r, c)
      end
    else
      self.iKind = nil
    end
  elseif k == "walk" then
    self.iKind = nil
    if self.r ~= r or self.c ~= c then
      -- (1.9.1, M7 review) the open cell straight above with no ladder up into it: the cat hangs its ladders and climbs in
      if r == self.r - 1 and c == self.c and self.ClimbOpen and self:ClimbOpen() then return end
      if not self:PathTo(r, c, "at", true) then self:Emit("nopath", r, c) end
    end
  end
end

---------------------------------------------------------------- swinging and breaking
function Miner:StartSwing(r, c)
  self.swinging, self.sr, self.sc, self.swingT = true, r, c, 0
  self.swingDur = self:SwingTime()
  self.fresh = false
  self:Emit("swing", r, c)
end
function Miner:LandSwing()
  self.swinging = false
  local r, c = self.sr, self.sc
  local id = self.claim:Cell(r, c)
  local same = (self.iKind == "dig" and self.iR == r and self.iC == c)
    or (self.iKind == "dir" and self.r + self.dirR == r and self.c + self.dirC == c)
  if not MN.Diggable(id) or abs(r - self.r) + abs(c - self.c) ~= 1 then
    if same then self.iKind = nil end
    self:Act()
    return
  end
  -- (v2) the swings this block already took, remembered for the session (and saved for the last one)
  if self.dmgR ~= r or self.dmgC ~= c then self.dmgR, self.dmgC, self.dmg = r, c, self:DamageAt(r, c) end
  self.dmg = self.dmg + 1
  local L = self.claim:LayerAt(r, c)
  local hits = MN.Hits(MN.BlockH(id, r, L), self:Power(L))
  self:Emit("hit", r, c, self.dmg, hits)
  if self.dmg < hits then
    self:AddWear(r, c, self.dmg)
    local w = self.sv.wear
    if not w then
      w = self.wearRow or {}
      self.wearRow, self.sv.wear = w, w
    end
    w[1], w[2], w[3] = r, c, self.dmg
    -- held, or clicked again during the swing: another swing (at whatever was clicked last)
    if not (self.held or self.fresh) and same then self.iKind = nil end
    self:Act()
    return
  end
  self.dmgR, self.dmgC, self.dmg = nil, nil, 0
  self:AddWear(r, c, 0)
  local w = self.sv.wear
  if w and w[1] == r and w[2] == c then self.sv.wear = nil end
  self:Break(r, c, id)
  if same and self.held then
    self.holdCount = self.holdCount + 1
    if self.holdCount < N.HOLD_MAX then
      -- the cat steps in and keeps going the same way
      self.iKind = "dir"
      if self.dirR == -1 then
        -- (1.9.1, M7) a ladder of the cat's own in this cell and the next (MineClimb.lua); with none left and nothing
        -- to make them from, it stops here (Go up still takes it to the top)
        if self:HangClimb(r, c) then
          self:Walk1(r, c)
        else
          self.iKind = nil
          self:Settle()
        end
      elseif self.dirR == 0 or self:Supported(self.r, self.c) then
        -- sideways, or down from a ladder that still holds the cat: it steps into the hole
        self:Walk1(r, c)
      else
        self:Settle()
      end
      if not self.moving then self:Act() end
      return
    end
    self:Emit("holdmax", r, c, N.HOLD_MAX)
  end
  if same then self.iKind = nil end
  self:Settle()
  if not self.moving then self:Act() end
end

-- what a block drops into the digging cat's own Bag. The extras roll from the seed per cell, so a
-- reload never rerolls them.
function Miner:Give(key, n, r, c)
  if not key or n <= 0 then return end
  -- (v2, step 5) a Deep's good is made a Bag material the first time it drops (MN.MAT builds it once)
  local _ = MN.MAT[key]
  local s = self.T:ProfState()
  s.mats[key] = (s.mats[key] or 0) + n
  self:Emit("drop", r, c, key, n)
end
function Miner:Break(r, c, id)
  local d = BLOCKS[id]
  local cl, sv = self.claim, self.sv
  local seed = sv.seed
  if d.kind == "fill" then
    cl:SetItem(r, c, nil)
  else
    cl:SetDug(r, c, true)
  end
  -- a filled cell only gives its Dirt back: it never counts as a block dug (fill and dig is no farm)
  if d.kind ~= "fill" then sv.stats.blocks = sv.stats.blocks + 1 end
  self:Emit("break", r, c, id)
  local L = cl:LayerAt(r, c)
  -- (v2, step 6) the layer's Mastery counts the block (MineLadder.lua)
  if d.kind ~= "fill" and self.Mastered then self:Mastered(L, r, c) end
  if d.kind == "chest" then
    self:OpenChest(r, c)
  elseif d.kind == "rare" then
    self:RareFind(d, r, c)
  elseif d.kind == "ore" then
    local _, rich = cl.world:Base(r, c)
    local double = rich and MN.ORE_DOUBLE_RICH or MN.ORE_DOUBLE
    self:Give(MN.DropKey(d, L), MN.CellRoll(seed, r, c, 1) < double and 2 or 1, r, c)
    if MN.CellRoll(seed, r, c, 2) < MN.ORE_STONE then self:Give(MN.Layer(L).stone, 1, r, c) end
  else
    -- (v2, step 5) a Deep's rock drops that Deep's own stone (MN.DropKey)
    if d.drop then self:Give(MN.DropKey(d, L), d.drop[2], r, c) end
    if d.drop2 then self:Give(d.drop2[1], d.drop2[2], r, c) end
    if d.kind ~= "fill" then
      if d.extra and MN.CellRoll(seed, r, c, 3) < d.extra[2] then self:Give(d.extra[1], 1, r, c) end
      if d.worm then
        local chance = 0.08 + 0.07 * min(1, max(0, r / 15))
        if MN.CellRoll(seed, r, c, 4) < chance then self:Give("mn_worm", 1, r, c) end
      end
    end
  end
  if self.T.MarkDirty then self.T:MarkDirty() end
end

-- a landmark chest: a handful of the layer's goods and a decor blueprint for the camp
function Miner:OpenChest(r, c)
  local lm = MN.ChestAt(r, c)
  if not lm then return end
  for _, l in ipairs(lm.loot) do self:Give(l[1], l[2], r, c) end
  local sv = self.sv
  sv.stats.chests = sv.stats.chests + 1
  if lm.blueprint then sv.bp[lm.blueprint] = true end
  self:Emit("chest", r, c, lm.key)
  local T = self.T
  if T.Print then T:Print(string.format("Your cat opens the old chest %s.", lm.at or ("in the " .. lm.name)), true) end
end

-- a rare node: the rare find of that tier for the digging cat's own profession family. The node is part
-- of the world and never comes back, so there is no daily cap.
function Miner:RareFind(d, r, c)
  local T = self.T
  local fam = (T.MainProf and T:MainProf()) or "mining"
  local find
  for _, x in ipairs(TCF.RARE_FINDS and TCF.RARE_FINDS[fam] or {}) do if x.spot == d.spot then find = x end end
  if not find then return end
  self:Give(find.key, 1, r, c)
  self.sv.stats.rare = self.sv.stats.rare + 1
  if T.WorkshopState then
    local ws = T:WorkshopState()
    ws.found = (ws.found or 0) + 1
  end
  T.lastRareFind = { key = find.key, at = GetTime and GetTime() or 0 }
  self:Emit("rare", r, c, find.key)
  if T.Print then
    T:Print(string.format("Rare find in the mine: |cffa335ee%s|r. It goes into your profession's best recipes and work orders.", find.name), true)
  end
  if T.PlaySound then T:PlaySound("rare") end
end

---------------------------------------------------------------- placing and picking up (right-click)
function Miner:Select(key) if MN.PLACE_BY_KEY[key] then self.selected = key; return true end return false end
local function near(self, r, c) return max(abs(r - self.r), abs(c - self.c)) <= N.PLACE end
-- something a cat placed: "ladder", or the place row of a lamp or filled cell
function Miner:PlacedAt(r, c)
  local code = self.claim:Item(r, c)
  if code then return MN.PLACE_BY_CODE[code] end
  if self.claim:Ladder(r, c) then return MN.PLACE_BY_KEY.ladder end
end
function Miner:RightClick(r, c)
  if not near(self, r, c) then self:Emit("far", r, c); return false end
  if self:PlacedAt(r, c) then return self:PickUp(r, c) end
  return self:Place(self.selected, r, c)
end
-- why something can't go here (nil when it can)
function Miner:CantPlace(key, r, c)
  local p = MN.PLACE_BY_KEY[key]
  if not p then return "nothing" end
  if not MN.Inside(r, c) then return "outside" end
  if not near(self, r, c) then return "far" end
  if self.claim:Cell(r, c) ~= 0 then return "blocked" end
  if self:PlacedAt(r, c) then return "taken" end
  if key == "fill" then
    if (r == self.r and c == self.c) or (self.moving and r == self.pathR[self.pathI] and c == self.pathC[self.pathI]) then return "cat" end
  end
  if p.mat then
    local s = self.T:ProfState()
    if (s.mats[p.mat] or 0) < 1 then return "none" end
  end
  -- (1.9.1, M7) a ladder: one of the cat's own, or the material to make some (MineClimb.lua)
  if key == "ladder" and self.T:MineLadders() < 1 and self.T:MineLadderMakeable() < 1 then return "noladders" end
  -- (v2, step 8) a Cart Stop (MineStops.lua): with the Deep Anvil, up to MN.STOP_MAX, on a floor, for its goods
  if p.stop then
    if not MN.StopsOpen(self.sv) then return "locked" end
    if MN.StopCount(self.sv) >= MN.STOP_MAX then return "max" end
    if not self:Supported(r, c) then return "floor" end
  end
  if p.cost then
    local mats = self.T:ProfState().mats
    for k, n in pairs(p.cost) do if (mats[k] or 0) < n then return "cost" end end
  end
  return nil
end
function Miner:Place(key, r, c)
  local why = self:CantPlace(key, r, c)
  if why then self:Emit("cantplace", r, c, why, key); return false end
  local p = MN.PLACE_BY_KEY[key]
  if key == "ladder" and not self:TakeLadders(1, r, c) then return false end
  if p.mat then
    local s = self.T:ProfState()
    s.mats[p.mat] = s.mats[p.mat] - 1
  end
  if p.cost then
    local mats = self.T:ProfState().mats
    for k, n in pairs(p.cost) do mats[k] = mats[k] - n end
  end
  if key == "ladder" then self.claim:SetLadder(r, c, true) else self.claim:SetItem(r, c, p.code) end
  if p.stop then MN.StopAdd(self, r, c) end
  self:Emit("place", r, c, key)
  if self.T.MarkDirty then self.T:MarkDirty() end
  return true
end
-- picks a placed thing up again and gives back everything it cost
function Miner:PickUp(r, c)
  if not near(self, r, c) then self:Emit("far", r, c); return false end
  local p = self:PlacedAt(r, c)
  if not p then return false end
  if p.key == "ladder" then
    self.claim:SetLadder(r, c, false)
    -- (1.9.1, M7) back to the cat in the mine
    self.T:MineLadderAdd(1)
  else
    self.claim:SetItem(r, c, nil)
  end
  if p.mat then
    local s = self.T:ProfState()
    s.mats[p.mat] = (s.mats[p.mat] or 0) + 1
  end
  if p.cost then
    local mats = self.T:ProfState().mats
    for k, n in pairs(p.cost) do mats[k] = (mats[k] or 0) + n end
  end
  if p.stop then MN.StopRemove(self, r, c) end
  self:Emit("pickup", r, c, p.key)
  if self.T.MarkDirty then self.T:MarkDirty() end
  self:Settle()
  return true
end

---------------------------------------------------------------- Go up / Back to the face
-- free and (1.9.1) instant: the cat is simply there (the screen fades to black and back over it, UI_MineGilly.lua). It
-- needs no path, so a cat walled in or far from its tunnels is never stuck. 1.9.0 hurried the cat along its tunnels in
-- 2 seconds at most.
function Miner:Travel(tr, tc)
  self.swinging, self.iKind, self.held = false, nil, false
  self.moving, self.travel, self.pathN, self.pathI = false, false, 0, 0
  self.r, self.c = tr, tc
  self:Emit("travel", tr, tc, 0)
  self:Arrive()
  return true
end
-- notes where the cat is as the face, so Back to the face comes back here: only from inside the mine, and (v2, step 8
-- review) never from a Cart Stop or partway through a ride, so a trip round the stops still comes back to where it dug
function Miner:NoteFace()
  if self.r < 0 or self.travel or self.claim:Item(self.r, self.c) == "s" then return false end
  local f = self.sv.face or {}
  f[1], f[2] = self.r, self.c
  self.sv.face = f
  return true
end
-- (1.9.1 review) the grass cell nearest column c that holds the cat up: a shaft dug under the spot (Gilly's stand is two
-- cells from the mouth, so a 1.9.0 save may well have one) would drop the cat down it straight after the trip. The
-- nearest held-up cell either side, c itself when nothing within 60 columns holds it
function Miner:SurfaceSpot(c)
  for d = 0, 60 do
    for s = 1, -1, -2 do
      local cc = c + d * s
      if self:Passable(SURFACE, cc) and self:Supported(SURFACE, cc) then return cc end
      if d == 0 then break end
    end
  end
  return c
end
function Miner:GoCamp()
  self:NoteFace()
  return self:Travel(SURFACE, self:SurfaceSpot(MN.CAMP_COL))
end
-- (1.9.1) Go up: to Gilly's stall by the mine mouth (MineGilly.lua), noting the face first
function Miner:GoUp()
  self:NoteFace()
  return self:Travel(SURFACE, self:SurfaceSpot(MN.GILLY_STAND))
end
function Miner:BackToFace()
  local f = self.sv.face
  if not f then return false end
  if not self:Passable(f[1], f[2]) then return false end
  return self:Travel(f[1], f[2])
end
-- (tests and test boosts) puts the cat straight on a cell
function Miner:Teleport(r, c)
  self.swinging, self.moving, self.travel, self.iKind, self.held = false, false, false, nil, false
  self.pathN, self.pathI = 0, 0
  self.r, self.c = r, c
  self:Arrive()
end

---------------------------------------------------------------- test mode boosts (TestTools.lua)
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  -- (M5 review) the boosts that dig never take a chest, a rare node or a landmark's room: those are once per
  -- world, and the first-time experience needs the kobold burrow as it was
  local function kept(claim, r, c)
    local d = BLOCKS[claim:Cell(r, c)]
    if d and (d.kind == "chest" or d.kind == "rare") then return true end
    for _, lm in ipairs(MN.LANDMARKS) do
      if r >= lm.r - 1 and r <= lm.r + lm.h and c >= lm.c - 1 and c <= lm.c + lm.w then return true end
    end
    return false
  end
  -- (v2, step 4) a sideways landmark's room is kept too
  local keptAt = kept
  kept = function(claim, r, c)
    if keptAt(claim, r, c) then return true end
    -- (v2 review) nor a cell no pick can open (the still lava of the deep caves): a shaft through it would
    -- leave the cat standing in lava, and a reload would send it back to the camp
    local id = claim:Cell(r, c)
    if not MN.Passable(id) and not MN.Diggable(id) then return true end
    for dr = -1, 1 do for dc = -1, 1 do if MN.LandmarkAt(r + dr, c + dc) then return true end end end
    return false
  end
  -- the nearest column to c whose rows r0..r1 hold nothing kept (v2, step 4: any column, the mine is endless)
  -- (final review) rows: the rows to look at in each column, worked out for that column (a layer's top is wavy, so the
  -- rows under the cat's column say nothing of the next one's; on one seed a shaft ended in the still lava under a column
  -- checked only to its neighbour's depth)
  local function clearColumn(claim, c, r0, r1, rows)
    for d = 0, 60 do
      for s = -1, 1, 2 do
        local cc = c + d * s
        local ok = true
        local a, b = r0, r1
        if rows then a, b = rows(cc) end
        for r = max(0, a), b do if kept(claim, r, cc) then ok = false; break end end
        if ok then return cc end
        if d == 0 then break end
      end
    end
    return c
  end
  -- a dug and laddered shaft from the grass down to layer L's top in the nearest clear column to the cat; the cat
  -- stands on its floor
  local function shaftTo(m, L)
    local c0 = m.c
    local c = clearColumn(m.claim, c0, nil, nil, function(cc) return 0, m.claim.world:Top(L, cc) + 3 end)
    local r = m.claim.world:Top(L, c) + 1
    for dr = 0, r do m.claim:SetDug(dr, c, true); m.claim:SetItem(dr, c, nil); m.claim:SetLadder(dr, c, true) end
    m:Teleport(r, c)
  end
  R("Mine", "minegoods", "+5,000 of every mine good", function(self)
    local s = self:ProfState()
    for _, m in ipairs(MN.MATS) do s.mats[m.key] = (s.mats[m.key] or 0) + 5000 end
  end, { all = true })
  -- (v2, step 5) every pick up to the one made for the deepest layer reached (the Core Splitter at least)
  R("Mine", "minepicks", "Mine: every pick and upgrade", function(self)
    local sv = self:MineState()
    local up = sv.up
    up.pick = max(up.pick, MN.NAMED_PICKS, (MN.PickFor(MN.ReachedMax(sv))))
    up.whet, up.lamp, up.haft = N.WHET_MAX, #N.LIGHT - 1, #N.HAFT - 1
    self:MinePayWaitingLayers()
  end, { all = true })
  R("Mine", "minepicknext", "Mine: next pick", function(self)
    local up = self:MineState().up
    if up.pick >= MN.PICK_MAX then return false end
    up.pick, up.whet = up.pick + 1, 0
    self:MinePayWaitingLayers()
  end)
  -- (v2) the cracks: every remembered block whole again
  R("Mine", "minewearreset", "Mine: forget the cracks in the rock", function(self)
    self:Miner():ForgetWear()
  end)
  -- (v2) the layers' first-reach TapCoins can be paid again (they wait for the pick, as for a new player)
  R("Mine", "minecoinsreset", "Mine: the layer TapCoins can be earned again", function(self)
    self.db.mineLayerCoins = nil
  end)
  -- the cat goes down to the top of the next layer (from the deepest, back to the camp); (v2, step 4) in its
  -- own column, wherever it is: the layers go on to the sides
  R("Mine", "minedeeper", "Mine: next layer down", function(self)
    local m = self:Miner()
    local c = m.c
    local L = m.r >= 0 and m.claim:LayerAt(m.r, c) or 0
    if not MN.Layer(L + 1) then m:Teleport(SURFACE, MN.CAMP_COL); return end
    local tops = m.claim.world.tops
    local r = L + 1 >= 2 and tops[L + 1][c] + 1 or 1
    if L + 1 >= 2 then c = clearColumn(m.claim, c, nil, nil, function(cc) local t = tops[L + 1][cc]; return t, t + 1 end)
    else c = clearColumn(m.claim, c, r - 1, r) end
    r = L + 1 >= 2 and tops[L + 1][c] + 1 or 1
    for dr = -1, 0 do m.claim:SetDug(r + dr, c, true); m.claim:SetItem(r + dr, c, nil) end
    m:Teleport(r, c)
  end)
  R("Mine", "mineroom", "Mine: dig a room around the cat", function(self)
    local m = self:Miner()
    for r = max(0, m.r - 4), max(0, m.r + 4) do
      for c = m.c - 7, m.c + 7 do
        if MN.Diggable(m.claim:Cell(r, c)) and not kept(m.claim, r, c) then m.claim:SetDug(r, c, true); m.claim:SetItem(r, c, nil) end
      end
    end
    m:Settle()
  end)
  R("Mine", "minereset", "Mine: reset the mine", function(self)
    local old = self.db.mine
    self.db.mine = MN.SaveDefaults(type(old) == "table" and tonumber(old.seed) or nil)
    self:MineForget()
  end)
  -- (M5) the cat goes straight to the top of Blackrock Depths, on a dug and laddered shaft (in the nearest
  -- column with no chest, rare node or landmark in its way)
  R("Mine", "minebottom", "Mine: down to Blackrock Depths", function(self) shaftTo(self:Miner(), 7) end)
  -- (v2, step 4) the two layers under Blackrock Depths, the same way
  R("Mine", "minemagma", "Mine: down to the Magma Halls", function(self) shaftTo(self:Miner(), 8) end)
  R("Mine", "minecore", "Mine: down to the Molten Core", function(self) shaftTo(self:Miner(), 9) end)
  -- (v2, step 5) the Deeps: straight to Deep 1, or to the next Deep under the cat (a laddered shaft from the grass, as
  -- above; past a few Deeps a short shaft from the Deep's own top, since a shaft hundreds of rows long is no use)
  local function deepShaft(m, L)
    local top = m.claim.world:Top(L, m.c)
    if top < 600 then shaftTo(m, L); return end
    local c = clearColumn(m.claim, m.c, nil, nil, function(cc) local t = m.claim.world:Top(L, cc); return t - 4, t + 3 end)
    local r = m.claim.world:Top(L, c) + 1
    for dr = r - 4, r do m.claim:SetDug(dr, c, true); m.claim:SetItem(dr, c, nil); m.claim:SetLadder(dr, c, true) end
    m:Teleport(r, c)
  end
  R("Mine", "minedeep1", "Mine: down to Deep 1", function(self) deepShaft(self:Miner(), MN.NAMED + 1) end)
  R("Mine", "minedeepnext", "Mine: next Deep down", function(self)
    local m = self:Miner()
    local L = m.r >= 0 and m.claim:LayerAt(m.r, m.c) or 0
    deepShaft(m, max(MN.NAMED + 1, L + 1))
  end)
  R("Mine", "minedeep10", "Mine: ten Deeps down", function(self)
    local m = self:Miner()
    local L = m.r >= 0 and m.claim:LayerAt(m.r, m.c) or 0
    deepShaft(m, max(MN.NAMED + 1, L + 10))
  end)
  -- (v2, step 5) 5,000 of each good of the Deep the cat is in (or Deep 1 above it)
  R("Mine", "minedeepgoods", "Mine: +5,000 of this Deep's goods", function(self)
    local m = self:Miner()
    local L = m.r >= 0 and m.claim:LayerAt(m.r, m.c) or 0
    local lay = MN.Layer(max(MN.NAMED + 1, L))
    local s = self:ProfState()
    for _, key in ipairs({ lay.oreMat, lay.barMat, lay.stone, lay.gemMat }) do s.mats[key] = (s.mats[key] or 0) + 5000 end
    TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  end)
  -- (v2, step 4) the endless width: the cat stands in the next sideways landmark's room east of it, in its layer
  -- (on the grass: the Topsoil's), its chest beside it
  R("Mine", "mineside", "Mine: to the next sideways landmark east", function(self)
    local m = self:Miner()
    local L = m.r >= 0 and m.claim:LayerAt(m.r, m.c) or 1
    local band = math.floor(m.c / MN.SIDE_BAND) + 1
    if band == -1 or band == 0 then band = 1 end
    local lm = MN.SideLandmark(L, band)
    if not lm then return false end
    m:Teleport(lm.r + lm.h - 1, lm.c + lm.w - 3)
  end)
  -- (M5) the whole first-time experience again, as a new player sees it: a mine nobody dug (the same world),
  -- a tent and the Old Kobold Pick, every hint and first-time card, the layer TapCoins and achievements, and no
  -- mine goods in any cat's Bag
  R("Mine", "minefresh", "Mine: start over as a new player", function(self)
    local db = self.db
    local old = db.mine
    db.mine = MN.SaveDefaults(type(old) == "table" and tonumber(old.seed) or nil)
    db.mineLayerCoins = nil
    db.mineFirstPaid = nil   -- (1.9.1, M5) First steps and their TapCoins again (MineGoals.lua)
    for _, a in ipairs(MN.ACHIEVEMENTS or {}) do if type(db.achievements) == "table" then db.achievements[a.id] = nil end end
    local classes = { db.class }
    for cls in pairs(type(db.classData) == "table" and db.classData or {}) do classes[#classes + 1] = cls end
    for _, cls in ipairs(classes) do
      local mats = self:ProfState(cls).mats
      for k in pairs(mats) do if rawget(MN.MAT, k) or MN.DeepOf(k) then mats[k] = nil end end
    end
    self:MineForget()
    TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  end)
end
