-- TapCatForever: Ragnaros's chamber, Deepdelve's finale (1.8.0, milestone M8, design 3.3). Frame-free rules
-- added to the dive object, like DeepdelveDeep.lua; UI_DeepdelveRagnaros.lua draws the scene.
--   The chamber (rows 395 to 404) is a fixed arena under a crust of core rock: two ledges up top with chain
--   ladders down to the floor, the Firelord's lava lake in the middle of the floor and two small pools at
--   its sides, and 12 vein slots in the walls, the ceiling and under the ledges.
--   Breaking into it starts the Sulfuron Harvest: the crust seals over, the cat lands on a ledge, and a short
--   scene plays (Majordomo Executus calls the Firelord, Ragnaros rises: "TOO SOON. YOU HAVE AWAKENED ME TOO
--   SOON, EXECUTUS."). The dive waits during the scene. Then a 30 s round (+5 s an Ember Heart rank), with
--   the lantern's oil held (the lake lights the chamber):
--     Sulfuron veins glow in 4 slots at a time, 8 in all (+1 a Heat level). Each takes 6 hits at H 300 with
--       the cat's pick, never fewer than 3, and gives a Sulfuron Shard into the Lockbox (1,700 Glimmer,
--       +15% a Heat level). A dug slot goes dark and another vein glows 1.5 s later.
--     Wrath of Ragnaros every 6 s: a 1 s glow, then a ring that knocks the cat 3 cells away from him (within
--       6 cells of the lake). No harm on solid ground; landing on lava costs a paw.
--     A Lava Burst every 4 s: the cell under the cat glows for 1 s, then erupts for a paw.
--     Sons of Flame climb out of the lake at 15 s (2, up to 4 at Heat 10), chase the cat and go down in 3 bonks.
--     Standing on the lake or a pool costs a paw (the Fire Ward Charm may spare it), and the cat hops off.
--   At the end Ragnaros shouts "BY FIRE BE PURGED." and the rope yanks the cat home: the dive banks in full,
--   +25% on everything (the chamber bonus), with Executus's Ember for the Relic shelf the first time.
--   Firelord's Heat: each finished finale raises the cat's Heat by 1 (to 10). A Heat level makes Ragnaros
--   10% quicker (the Wrath and the Bursts), adds 10% more Sons of Flame (2 become 4 at Heat 10) and a vein,
--   and gives shards +15%.
--   The Dive tab can set a lower Heat (st.heatSet). The Ember Aura needs Heat 5 (DeepdelveRegalia.lua).
--   A knockout, the lantern or Head Up end the dive as usual: shards dug stay in the Lockbox, but no bonus
--   and no Heat.
--   D:WakeRagnaros()  D:Wrath()  D:RagInfo()  TCF:DeepdelveHeat()  TCF:DeepdelveSetHeat(n)
local ADDON, TCF = ...
local floor, min, max, abs = math.floor, math.min, math.max, math.abs

local DD, PG = TCF.DD, TCF.PG
local N = DD.N
local Dive = DD.Dive
local W, ROWS = DD.W, DD.ROWS
local B, BLOCKS = DD.B, DD.BLOCKS
local AIR = 0
local function idx(r, c) return r * W + c end
local function num(v, d) v = tonumber(v); if not v or v ~= v or v == math.huge or v == -math.huge then return d end return v end

---------------------------------------------------------------- numbers
N.RAG_SECS, N.RAG_EMBER = 30, 5          -- the round, and the seconds an Ember Heart rank adds
N.RAG_INTRO, N.RAG_INTRO_AGAIN, N.RAG_OUTRO = 7, 3.5, 3
N.WRATH_EVERY, N.WRATH_TELL, N.WRATH_R, N.WRATH_KNOCK = 6, 1, 6, 3
N.BURST_EVERY, N.BURST_TELL = 4, 1
N.SONS_AT, N.SONS_N = { 15 }, 2         -- (the sim: a second wave at 22 s left a careful cat no way through)
N.VEINS, N.VEINS_LIVE, N.VEIN_REGROW, N.VEIN_MIN, N.VEIN_MAX = 8, 4, 1.5, 3, 6
N.SHARD_V, N.HEAT_SHARD, N.HEAT_SPEED, N.HEAT_SONS, N.HEAT_MAX = 1700, 0.15, 0.10, 0.10, 10
N.CHAMBER_BONUS = 1.25
N.LAKE_REST = 0.3                        -- seconds standing on lava before it burns (a landing burns at once)
DD.CHAMBER = 10
DD.RAG_TITLE = "Waker of the Firelord"
DD.RAG_CENTER = { r = 400, c = 7.5 }     -- where Ragnaros rises out of the lake
DD.RAG_LINES = {
  executus = "Behold Ragnaros, the Firelord. He who was ancient when this world was young.",
  wake = "TOO SOON. YOU HAVE AWAKENED ME TOO SOON, EXECUTUS.",
  sons = "COME FORTH, MY SERVANTS. DEFEND YOUR MASTER.",
  purge = "BY FIRE BE PURGED.",
}
DD.ENDINGS.chamber = "Ragnaros roars \"BY FIRE BE PURGED.\" and the rope yanks your cat home: +25% on the whole haul for the chamber."

---------------------------------------------------------------- the chamber's blocks and map
DD.Block({ key = "ragvein", name = "Glowing Sulfuron vein", kind = "vein", H = 300, vein = true, glint = "relic",
           tint = { 1, 0.62, 0.15 }, biome = DD.CHAMBER })
DD.Block({ key = "raglake", name = "The Firelord's lava lake", kind = "rock", H = 300, sealed = true, lake = true, tile = true,
           tint = { 1, 0.45, 0.1 }, hint = "Standing in it costs a paw, and your cat hops off." })
-- the Sons of Flame: chasers out of the lake (they never fizzle), 3 bonks at Brawler's Paws 0
DD.MOBS.sonflame = { key = "sonflame", kind = "chaser", hits = 3, step = 0.5, glim = 150, fire = true, knock = true, noArrive = true,
  name = "Son of Flame", frame = 32,
  tip = "Ragnaros's servant chases your cat and burns for a paw. Three bonks put it down." }
DD.MOB_ART.sonflame = 32

-- rows 395 to 404, columns 0 to 15 (column 0 stays the lift shaft's bedrock):
--   # Sulfuron bedrock   c the crust of core rock over the chamber (sealed once the finale starts)
--   . open   H open with a chain ladder   v a vein slot   ~ the lava lake   p a lava pool
DD.CHAMBER_MAP = {
  "cccccccccccccccc",   -- 395
  "##v.v......v.v.#",   -- 396
  "#v.............v",   -- 397: the ledges' row
  "#####H....H#####",   -- 398
  "#####H....H#####",   -- 399
  "##v.vH....H.v.v#",   -- 400
  "#v.............v",   -- 401: the floor's row
  "###p##~~~~##p###",   -- 402: the lake, a pool on each side
  "################",   -- 403
  "################",   -- 404
}
DD.CHAMBER_SLOTS = {}
for k, row in ipairs(DD.CHAMBER_MAP) do
  local r = DD.CHAMBER_TOP + k - 1
  for c = 1, W - 1 do
    if row:sub(c + 1, c + 1) == "v" then DD.CHAMBER_SLOTS[#DD.CHAMBER_SLOTS + 1] = { r = r, c = c } end
  end
end
local MAP_ID = { ["#"] = "sulfuron", c = "corerock", ["."] = "air", H = "air", v = "sulfuron", ["~"] = "raglake", p = "raglake" }

table.insert(DD.GEN_HOOKS, function(d, k, r0, r1)
  if r1 < DD.CHAMBER_TOP then return end
  for r = max(r0, DD.CHAMBER_TOP), r1 do
    local row = DD.CHAMBER_MAP[r - DD.CHAMBER_TOP + 1]
    if row then
      for c = 1, W - 1 do
        local ch = row:sub(c + 1, c + 1)
        local key = MAP_ID[ch] or "sulfuron"
        local i = idx(r, c)
        d.cell[i] = (key == "air") and AIR or B[key]
        d.hp[i] = nil
        if ch == "H" then d.ladder[i] = true end
      end
    end
  end
end)

-- is (r, c) a cell over the lake (the lava under it)?
function Dive:OnLake(r, c)
  if self.ladder[idx(r, c)] then return false end
  local def = BLOCKS[self:Cell(r + 1, c)]
  return def ~= nil and def.lake == true
end

---------------------------------------------------------------- the loadout: Heat, Ember Heart, first time
local fillLoadout = DD.FillLoadout
function DD.FillLoadout(lo)
  local out = fillLoadout(lo)
  local t = type(lo) == "table" and lo or {}
  out.heat = max(0, min(N.HEAT_MAX, floor(num(t.heat, 0))))
  out.ember = max(0, min(3, floor(num(t.ember, 0))))
  out.ragClears = max(0, floor(num(t.ragClears, 0)))
  return out
end
table.insert(DD.LOADOUT_HOOKS, function(self, st, lo, kit)
  lo.heat = self:DeepdelveHeat().play
  lo.ember = st.strata.perks.ember or 0
  lo.ragClears = st.ragClears
end)

---------------------------------------------------------------- waking the Firelord
local function speed(rg) return 1 + N.HEAT_SPEED * rg.heat end
function DD.ShardGlim(heat) return floor(N.SHARD_V * (1 + N.HEAT_SHARD * (heat or 0)) + 0.5) end
-- +10% a Heat level, to the nearest Son: 2 to Heat 2, 3 from Heat 3, 4 from Heat 8 (not a jump at Heat 1)
function DD.SonsWave(heat) return floor(N.SONS_N * (1 + N.HEAT_SONS * (heat or 0)) + 0.5 + 1e-9) end
function DD.RagSecs(ember) return N.RAG_SECS + N.RAG_EMBER * (ember or 0) end

function Dive:WakeRagnaros()
  if self.rag or self.done or not DD.BiomeOpen(DD.CHAMBER) then return false end
  local lo = self.lo
  local first = (lo.ragClears or 0) <= 0
  local rg = {
    phase = "intro", t = 0, ft = 0, heat = lo.heat or 0, first = first,
    intro = first and N.RAG_INTRO or N.RAG_INTRO_AGAIN, dur = DD.RagSecs(lo.ember),
    veins = N.VEINS + (lo.heat or 0), spawned = 0, live = {}, regrow = {}, shards = 0, glim = 0,
    bursts = {}, waves = 0, sons = 0, lakeT = 0, rng = PG.NewRNG(PG.Hash(self.seed, "ragnaros")),
  }
  rg.wrathT = N.WRATH_EVERY / speed(rg) - N.WRATH_TELL
  rg.burstT = N.BURST_EVERY / speed(rg) - N.BURST_TELL
  self.rag = rg
  -- the crust seals over, the creatures and the liquids of the halls above stay behind
  for c = 1, W - 1 do self:Cell(DD.CHAMBER_TOP, c); self.cell[idx(DD.CHAMBER_TOP, c)] = B.sulfuron end
  for r = DD.CHAMBER_TOP, ROWS - 1 do self:Cell(r, 1) end
  for i in pairs(self.liq or {}) do if floor(i / W) >= DD.CHAMBER_TOP - 1 then self.liq[i] = nil end end
  for i in pairs(self.gas or {}) do if floor(i / W) >= DD.CHAMBER_TOP - 1 then self.gas[i] = nil end end
  self.mobs, self.hammers, self.charges, self.booms = {}, {}, {}, {}
  self.dig, self.path, self.goal, self.queued, self.bonk, self.holdDir, self.holdStep = nil, nil, nil, nil, nil, nil, nil
  self.holding, self.act, self.falling, self.tool = false, nil, 0, nil
  local c = (self.cat.c <= 7) and 3 or 12
  self:Teleport(DD.CHAMBER_TOP + 2, c)
  self.cat.face = (c < 8) and 1 or -1
  self.wver = (self.wver or 0) + 1
  self:Emit("ragnaros", { heat = rg.heat, first = first, secs = rg.dur, intro = rg.intro })
  self:Emit("ragLine", { who = "executus", text = DD.RAG_LINES.executus })
  return true
end

local enter = Dive.Enter
function Dive:Enter(r, c)
  enter(self, r, c)
  if r >= DD.CHAMBER_TOP and not self.rag and not self.done then self:WakeRagnaros() end
end

-- the chamber is lit by the lake
local lightAt = Dive.LightAt
function Dive:LightAt(r, c)
  if self.rag and r >= DD.CHAMBER_TOP then return "lit" end
  return lightAt(self, r, c)
end

-- a vein: 6 hits with the cat's pick at most, 3 at least
local hitsFor = Dive.HitsFor
function Dive:HitsFor(id)
  local def = BLOCKS[id]
  if def and def.vein then return max(N.VEIN_MIN, min(N.VEIN_MAX, DD.Hits(def.H, self.lo.power))) end
  return hitsFor(self, id)
end

---------------------------------------------------------------- veins
local function freeSlots(d)
  local list = {}
  for k, s in ipairs(DD.CHAMBER_SLOTS) do
    if d.cell[idx(s.r, s.c)] == B.sulfuron and not d:CatIn(s.r, s.c) then list[#list + 1] = k end
  end
  return list
end
local function growVein(d)
  local rg = d.rag
  if rg.spawned >= rg.veins then return false end
  local list = freeSlots(d)
  if #list == 0 then return false end
  local s = DD.CHAMBER_SLOTS[list[rg.rng:Int(1, #list)]]
  d.cell[idx(s.r, s.c)] = B.ragvein
  d.hp[idx(s.r, s.c)] = nil
  rg.spawned = rg.spawned + 1
  d.wver = d.wver + 1
  d:Emit("veinGlow", { r = s.r, c = s.c, left = rg.veins - rg.spawned })
  return true
end

-- a vein dug: its shard into the Lockbox, the slot goes dark, another vein glows a moment later
local brk = Dive.Break
function Dive:Break(r, c, id)
  local def = BLOCKS[id]
  if not (def and def.vein) then return brk(self, r, c, id) end
  local rg = self.rag
  local i = idx(r, c)
  self.cell[i] = B.sulfuron
  self.hp[i] = nil
  self.blocks = self.blocks + 1
  self.wver = self.wver + 1
  local g = DD.ShardGlim(rg and rg.heat or 0)
  self.box.events = (self.box.events or 0) + g
  if rg then
    rg.shards, rg.glim = rg.shards + 1, rg.glim + g
    rg.regrow[#rg.regrow + 1] = N.VEIN_REGROW
  end
  self:Emit("shard", { r = r, c = c, glim = g, n = rg and rg.shards or 1 })
end

---------------------------------------------------------------- the Wrath, the Bursts, the lake
-- the ring: a cat within reach is knocked 3 cells away from Ragnaros (stopped by rock)
function Dive:Wrath()
  local cat, ctr = self.cat, DD.RAG_CENTER
  local dr, dc = cat.r - ctr.r, cat.c - ctr.c
  local hit = dr * dr + dc * dc <= N.WRATH_R * N.WRATH_R
  self:Emit("wrath", { hit = hit, r = ctr.r, c = ctr.c, radius = N.WRATH_R })
  if not hit then return false end
  local dir = (dc >= 0) and 1 or -1
  self.dig, self.path, self.goal, self.queued, self.bonk, self.holdDir, self.holdStep = nil, nil, nil, nil, nil, nil, nil
  local to = cat.c
  for k = 1, N.WRATH_KNOCK do
    local nc = cat.c + dir * k
    if nc < 1 or nc >= W or not self:Open(cat.r, nc) then break end
    to = nc
  end
  if self.rag then self.rag.knocked = true end
  self.act = nil
  if to ~= cat.c then self:StartMove("hop", cat.r, to, 0.2) end
  cat.face = -dir
  self:Emit("knock", { r = cat.r, c = to, from = cat.c })
  return true
end

local function burn(d)
  local L = d.lo.ward or 0
  if L > 0 and d.rng:Chance(min(N.WARD_MAX, N.WARD_LAVA * L)) then
    if d.invuln <= 0 then d:Emit("warded", {}) end
    d.invuln = max(d.invuln, 0.5)
  else
    d:Hurt("lava")
    if d.done then return end
  end
  d:Emit("lakeBurn", { r = d.cat.r, c = d.cat.c })
  -- step off the lava: the nearest cell in this row with solid ground that is not lava
  local cat = d.cat
  for k = 1, 6 do
    for s = -1, 1, 2 do
      local c = cat.c + s * k
      local ok = c >= 1 and c < W
      if ok then
        for cc = cat.c + s, c, s do if not d:Open(cat.r, cc) then ok = false; break end end
      end
      if ok and d:Supported(cat.r, c) and not d:OnLake(cat.r, c) then
        d.dig, d.path, d.goal, d.bonk, d.queued, d.holdDir = nil, nil, nil, nil, nil, nil
        d:StartMove("hop", cat.r, c, 0.25)
        d:Emit("hop", { r = cat.r, c = c })
        return
      end
    end
  end
end

local SON_SPOTS = { { 401, 6 }, { 401, 9 }, { 400, 7 }, { 400, 8 }, { 399, 6 }, { 399, 9 } }
local function sons(d, rg)
  rg.waves = rg.waves + 1
  if rg.waves == 1 then d:Emit("ragLine", { who = "ragnaros", text = DD.RAG_LINES.sons }) end
  local n = DD.SonsWave(rg.heat)
  local k = 0
  for i = 1, #SON_SPOTS do
    if k >= n then break end
    local s = SON_SPOTS[(rg.sons + i - 1) % #SON_SPOTS + 1]
    if d:Open(s[1], s[2]) and not d:CatIn(s[1], s[2]) then
      local m = d:SpawnMob("sonflame", s[1], s[2], { arrive = true })
      if m then k = k + 1; m.face = (d.cat.c >= s[2]) and 1 or -1 end
    end
  end
  rg.sons = rg.sons + k
end

local function fight(d, dt)
  local rg = d.rag
  rg.ft = rg.ft + dt
  d.heatT = 0                       -- the lake is the danger here, not the heat
  local sp = speed(rg)
  -- veins
  if not rg.started then
    rg.started = true
    for _ = 1, N.VEINS_LIVE do growVein(d) end
  end
  local k = 1
  while k <= #rg.regrow do
    rg.regrow[k] = rg.regrow[k] - dt
    if rg.regrow[k] <= 0 then table.remove(rg.regrow, k); growVein(d) else k = k + 1 end
  end
  -- the Wrath of Ragnaros: a 1 s glow, then the ring
  if rg.tell then
    rg.tell = rg.tell - dt
    if rg.tell <= 0 then
      rg.tell = nil
      rg.wrathT = N.WRATH_EVERY / sp - N.WRATH_TELL
      d:Wrath()
      if d.done then return end
    end
  else
    rg.wrathT = rg.wrathT - dt
    if rg.wrathT <= 0 then
      rg.tell = N.WRATH_TELL
      d:Emit("wrathGlow", { secs = N.WRATH_TELL, r = DD.RAG_CENTER.r, c = DD.RAG_CENTER.c })
    end
  end
  -- Lava Bursts: the cell under the cat glows, then erupts
  rg.burstT = rg.burstT - dt
  if rg.burstT <= 0 then
    rg.burstT = N.BURST_EVERY / sp
    local b = { r = d.cat.r, c = d.cat.c, t = N.BURST_TELL }
    rg.bursts[#rg.bursts + 1] = b
    d:Emit("burstMark", { r = b.r, c = b.c, secs = N.BURST_TELL })
  end
  k = 1
  while k <= #rg.bursts do
    local b = rg.bursts[k]
    b.t = b.t - dt
    if b.t <= 0 then
      table.remove(rg.bursts, k)
      local hit = d:CatIn(b.r, b.c)
      d:Emit("burst", { r = b.r, c = b.c, hit = hit })
      if hit then d:Hurt("burst"); if d.done then return end end
    else k = k + 1 end
  end
  -- the Sons of Flame
  local at = N.SONS_AT[rg.waves + 1]
  if at and rg.ft >= at then sons(d, rg) end
  -- the lake: a landing on lava burns at once, standing on it a moment later
  local cat = d.cat
  if not d.act and d:OnLake(cat.r, cat.c) and d:Supported(cat.r, cat.c) then
    rg.lakeT = rg.lakeT + dt
    if rg.knocked or rg.lakeT >= N.LAKE_REST then
      rg.lakeT, rg.knocked = 0, nil
      burn(d)
      if d.done then return end
    end
  else
    rg.lakeT = 0
    if not d.act then rg.knocked = nil end
  end
  -- the end of the round
  if rg.ft >= rg.dur then
    rg.phase, rg.t, rg.cleared = "outro", 0, true
    rg.bursts, rg.tell = {}, nil
    for _, m in ipairs(d.mobs) do m.alive = false end
    d.mobs = {}
    d.dig, d.path, d.goal, d.queued, d.bonk, d.holdDir, d.holding = nil, nil, nil, nil, nil, nil, false
    d.chamber = true
    if d.ChamberRelic then rg.relic = d:ChamberRelic() end
    d:Emit("ragLine", { who = "ragnaros", text = DD.RAG_LINES.purge })
    d:Emit("ragPurge", { shards = rg.shards, glim = rg.glim, heat = rg.heat })
  end
end

-- the scene before and after the round: the dive waits (no oil, no creatures, no clicks)
local step = Dive.Step
function Dive:Step(dt)
  local rg = self.rag
  if not rg or self.done or self.paused then return step(self, dt) end
  dt = max(0, num(dt, N.STEP))
  if rg.phase == "intro" then
    local before = rg.t
    rg.t = rg.t + dt
    if before < rg.intro * 0.45 and rg.t >= rg.intro * 0.45 then
      self:Emit("ragRise", {})
      self:Emit("ragLine", { who = "ragnaros", text = DD.RAG_LINES.wake })
    end
    if rg.t >= rg.intro then
      rg.phase, rg.t = "fight", 0
      self:Emit("ragFight", { secs = rg.dur, veins = rg.veins })
    end
    return true
  elseif rg.phase == "outro" then
    rg.t = rg.t + dt
    if rg.t >= N.RAG_OUTRO then self:Finish("chamber") end
    return not self.done
  end
  -- the round: the lake lights the chamber, so the lantern's oil waits
  self.oil = self.oil + dt
  local ok = step(self, dt)
  if not self.done and rg.phase == "fight" and not self.paused and (self.intro or 0) <= 0 then fight(self, dt) end
  return ok and not self.done
end

local click = Dive.Click
function Dive:Click(c, r, held, queued)
  local rg = self.rag
  if rg and rg.phase ~= "fight" and not self.done then
    if not queued then self.holding = false end
    return false
  end
  return click(self, c, r, held, queued)
end

---------------------------------------------------------------- what the UI and the status strip read
-- -> { phase, left (seconds of the round), heat, shards, veins (in all), live, tell (Wrath glow left),
--      bursts, cleared } or nil before the chamber
function Dive:RagInfo()
  local rg = self.rag
  if not rg then return nil end
  local live = 0
  for _, s in ipairs(DD.CHAMBER_SLOTS) do if self.cell[idx(s.r, s.c)] == B.ragvein then live = live + 1 end end
  return {
    phase = rg.phase, left = (rg.phase == "fight") and max(0, rg.dur - rg.ft) or (rg.phase == "intro" and rg.dur or 0),
    t = rg.t, ft = rg.ft, dur = rg.dur, intro = rg.intro, heat = rg.heat, shards = rg.shards, glim = rg.glim,
    veins = rg.veins, spawned = rg.spawned, live = live, tell = rg.tell, bursts = rg.bursts, cleared = rg.cleared,
    first = rg.first, shard = DD.ShardGlim(rg.heat),
  }
end

local describeWorld = Dive.DescribeWorld
function Dive:DescribeWorld(r, c, id, light)
  if self.rag and r >= DD.CHAMBER_TOP then
    for _, b in ipairs(self.rag.bursts) do
      if b.r == r and b.c == c then return "A Lava Burst. It erupts here in a moment: step away." end
    end
    local def = BLOCKS[id]
    if def and def.vein then
      local left = self:HitsLeft(r, c)
      return string.format("Glowing Sulfuron vein: %d %s for a Sulfuron Shard (%s Glimmer, into the Lockbox).",
        left, left == 1 and "hit" or "hits", TCF.Commas and TCF.Commas(DD.ShardGlim(self.rag.heat)) or "")
    end
    if def and def.lake then
      return "The Firelord's lava lake. Standing in it costs a paw, and your cat hops off."
    end
  end
  return describeWorld(self, r, c, id, light)
end

---------------------------------------------------------------- what a dive brings home
local result = Dive.Result
function Dive:Result()
  local res = result(self)
  local rg = self.rag
  if rg then
    res.rag = { cleared = rg.cleared and true or false, heat = rg.heat, shards = rg.shards, glim = rg.glim,
                sons = rg.sons, relic = rg.relic and true or nil }
    if res.kind == "chamber" then res.line = DD.ENDINGS.chamber end
  end
  return res
end

-- the cat's Heat: heat = the highest it has unlocked, set = the level chosen on the Dive tab (nil: the
-- highest), play = what the next finale is played at
function TCF:DeepdelveHeat()
  local st = self:DeepdelveState()
  local heat = st.heat or 0
  local set = st.heatSet
  local play = (set ~= nil) and min(set, heat) or heat
  return { heat = heat, set = set, play = play, max = N.HEAT_MAX, clears = st.ragClears or 0 }
end
-- chooses the Heat of the next finale (0 to the cat's own Heat); nil or the top: always the highest
function TCF:DeepdelveSetHeat(n)
  local st = self:DeepdelveState()
  n = tonumber(n)
  if not n or n ~= n then st.heatSet = nil; return self:DeepdelveHeat() end
  n = max(0, min(st.heat or 0, floor(n)))
  st.heatSet = (n >= (st.heat or 0)) and nil or n
  return self:DeepdelveHeat()
end

table.insert(DD.BANK_HOOKS, function(self, st, res, report, recBefore)
  local rg = type(res.rag) == "table" and res.rag or nil
  if not rg or PG.inIdle then return end
  local s = st.stats
  s.shards = (s.shards or 0) + max(0, floor(num(rg.shards, 0)))
  report.rag = { cleared = rg.cleared, heat = floor(num(rg.heat, 0)), shards = floor(num(rg.shards, 0)), glim = floor(num(rg.glim, 0)) }
  if not rg.cleared then return end
  local first = (st.ragClears or 0) <= 0
  st.ragClears = (st.ragClears or 0) + 1
  local played = max(0, min(N.HEAT_MAX, floor(num(rg.heat, 0))))
  local before = st.heat or 0
  st.heat = min(N.HEAT_MAX, max(before, played + 1))
  report.rag.first, report.rag.heatUp = first, st.heat > before and st.heat or nil
  if self.EarnTitle then self:EarnTitle(DD.RAG_TITLE, self.tradeQuiet) end
  if self.Print and not self.tradeQuiet then
    if first then
      self:Print("Deepdelve: your cat woke the Firelord and lived. Ragnaros's chamber is done, and Firelord's Heat begins.", true)
    elseif report.rag.heatUp then
      self:Print(string.format("Deepdelve: Firelord's Heat %d. Ragnaros burns hotter in his chamber now.", st.heat), true)
    end
  end
end)

---------------------------------------------------------------- save data: heatSet, stats.shards
local repair = DD.GAME.repair
DD.GAME.repair = function(st)
  repair(st)
  local h = tonumber(st.heatSet)
  if h == nil or h ~= h then st.heatSet = nil
  else st.heatSet = max(0, min(st.heat, floor(h))); if st.heatSet >= st.heat then st.heatSet = nil end end
  local s = st.stats
  local n = tonumber(s.shards)
  s.shards = (n and n == n and n >= 0 and n ~= math.huge) and floor(n) or 0
end
-- DD.Repair always runs the whole chain (every file's repair, this one's and any added later)
DD.Repair = function(st) return DD.GAME.repair(st) end
local merge = DD.GAME.merge
DD.GAME.merge = function(a, b)
  merge(a, b)
  b.stats.shards = (a.stats.shards or 0) + (b.stats.shards or 0)
  if b.heatSet and b.heatSet >= b.heat then b.heatSet = nil end
end

---------------------------------------------------------------- test boosts
local function running() local d = TCF.ddDive; return (d and not d.done) and d or nil end
DD.RAG_BOOSTS = {
  { "dd_rag_floor", "Dive: jump to the Molten Core's floor, over Ragnaros's chamber", function(self)
      local d = running()
      if not d or d.rag then return false end
      local r = DD.CHAMBER_TOP - 1
      for c = 1, W - 1 do d:Cell(r, c) end
      local c = 7
      d:SetCell(r, c, AIR)
      d:SetCell(r - 1, c, AIR)
      d.wver = d.wver + 1
      d:Teleport(r, c)
    end },
  { "dd_rag_wake", "Dive: wake Ragnaros now", function(self)
      local d = running()
      if not d or d.rag then return false end
      return d:WakeRagnaros()
    end },
  { "dd_rag_end", "Ragnaros: skip to the round's last 3 seconds", function(self)
      local d = running()
      local rg = d and d.rag
      if not rg then return false end
      if rg.phase == "intro" then rg.phase, rg.t = "fight", 0 end
      rg.ft = max(rg.ft, rg.dur - 3)
    end },
  { "dd_rag_heat", "Firelord's Heat +1", function(self)
      local st = self:DeepdelveState()
      st.heat = min(N.HEAT_MAX, (st.heat or 0) + 1)
      st.ragClears = max(st.ragClears or 0, 1)
      if self.DeepdelveRegaliaGrant then self:DeepdelveRegaliaGrant() end
    end, true },
  { "dd_rag_heatmax", "Firelord's Heat 10 and 5 finales (the Ember Aura and the Sulfuron Pick)", function(self)
      local st = self:DeepdelveState()
      st.heat, st.ragClears = N.HEAT_MAX, max(st.ragClears or 0, 5)
      if self.EarnTitle then self:EarnTitle(DD.RAG_TITLE, true) end
      if self.DeepdelveRegaliaGrant then self:DeepdelveRegaliaGrant() end
      if self.DeepdelveCabinetGrant then self:DeepdelveCabinetGrant() end
    end, true },
  { "dd_rag_cool", "Firelord's Heat back to 0, no finales", function(self)
      local st = self:DeepdelveState()
      st.heat, st.heatSet, st.ragClears = 0, nil, 0
    end },
}
if TCF.RegisterTestBoost then
  for _, b in ipairs(DD.RAG_BOOSTS) do TCF.RegisterTestBoost("Deepdelve", b[1], b[2], b[3], b[4] and { all = true } or nil) end
end
