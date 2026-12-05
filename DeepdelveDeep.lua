-- TapCatForever: Deepdelve's deep halls (1.8.0, milestone M7, design 2.4 to 2.6, 3.1 and 4.3). Frame-free
-- rules added to the dive object, like DeepdelveHazards.lua and DeepdelveCreatures.lua:
--   Blackrock Depths: Anvilrage Guardsmen (two hammers in a row, a Shadowforge Key now and then), Dark Iron
--     Demolitionists (a 3 s charge on the rock near the cat, Dense Blasting Powder when bonked), Fireguards
--     out of new lava (3% Blood of the Mountain), and the Grim Guzzler keg (3 dives in 10): one swing taps
--     it, and the cat swings 30% faster for 20 s
--   the Magma Halls: Lava Elementals out of the lava, with a fire trail that burns for 3 s, and the heat
--   the Molten Core: Lava Surgers (a 1 s glow, then a charge along the row), Firesworn (they blow up when
--     they go down), Molten Giants (a sleeping rock; each bonk wakes it and its stomp drops the loose rock
--     within 3 columns), and 2 Runes of the Firelord a dive: once the light finds one it burns for 20 s,
--     and water (a pocket) or the Aqual Quintessence douses it for 150 x the biome's Glimmer into the
--     Lockbox; left alone, or dug, it erupts as a lava pocket
--   the Aqual Quintessence: Duke Hydraxis's messenger brings one the first time a cat reaches the Molten
--     Core; from then on every dive carries one charge (no kit slot, no material)
--   the heat (DeepdelveHazards.lua) and the Fire Ward Charm (on sale from this milestone)
--   D:Douse(rune, how)  D:Charge(r, c, fuse, radius)  D:Stomp(m)  D:TrailAt(r, c)  D:RuneAt(r, c)
--   D:HeatInfo() -> needWard, seconds left to the next paw (nil: no heat here)
local ADDON, TCF = ...
local floor, min, max, abs = math.floor, math.min, math.max, math.abs

local DD, PG = TCF.DD, TCF.PG
local N = DD.N
local Dive = DD.Dive
local W, ROWS = DD.W, DD.ROWS
local B, BLOCKS = DD.B, DD.BLOCKS
local AIR = 0
local function idx(r, c) return r * W + c end
local function sign(x) if x > 0 then return 1 elseif x < 0 then return -1 end return 0 end
local function num(v, d) v = tonumber(v); if not v or v ~= v or v == math.huge or v == -math.huge then return d end return v end

---------------------------------------------------------------- numbers
N.RUNES, N.RUNE_SECS, N.RUNE_V, N.AQUAL_REACH = 2, 20, 150, 3
N.KEG_CHANCE, N.KEG_SECS, N.KEG_SWING = 0.3, 20, 1.3
N.TOUGH_HIT = 5          -- a falling block or a blast takes this much off a Molten Giant
N.STOMP_UP, N.STOMP_DOWN = 8, 2
DD.MC = 9                -- the Molten Core's biome
DD.BRD = 7
DD.DEEP_TITLE = "the Deep Delver"

---------------------------------------------------------------- a new dive: the set pieces it plans
-- plain rock a set piece may replace (as the rare nodes': not loose, sealed, a hazard, a fixed cell)
local function plainAt(d, i)
  local def = BLOCKS[d.cell[i]]
  return not (d.fixed and d.fixed[i]) and def and def.kind == "rock" and not def.loose and not def.sealed
    and not def.hazard and not def.worm
end
-- lays plan p's block on plain rock in its row, the nearest to its planned column
local function lay(d, p)
  for off = 0, W do
    for side = 1, (off == 0) and 1 or 2 do
      local c = (side == 1) and p.c + off or p.c - off
      if c >= 1 and c < W and plainAt(d, idx(p.r, c)) then
        d.cell[idx(p.r, c)] = p.id
        p.c, p.placed = c, true
        return true
      end
    end
  end
  return false
end
DD.LayPiece = lay   -- (DeepdelveSetPieces.lua)

table.insert(DD.INIT_HOOKS, function(d)
  d.charges, d.booms, d.trail = {}, {}, {}
  d.aleT, d.kegs = 0, 0
  d.runeGlim, d.runesDoused = 0, 0
  d.aqual = d.lo.aqual and 1 or 0
  -- 2 runes in the Molten Core, one in each half
  local mc = DD.BIOMES[DD.MC]
  local rng = PG.NewRNG(PG.Hash(d.seed, "runes"))
  d.runes = {}
  local half = floor((mc.bottom - mc.top) / N.RUNES)
  for k = 1, N.RUNES do
    local top = mc.top + 3 + (k - 1) * half
    d.runes[k] = { r = rng:Int(top, top + half - 6), c = rng:Int(2, W - 2), id = B.rune }
  end
  -- the Grim Guzzler keg in 3 dives of 10
  local krng = PG.NewRNG(PG.Hash(d.seed, "keg"))
  if krng:Next() < N.KEG_CHANCE then
    local brd = DD.BIOMES[DD.BRD]
    d.keg = { r = krng:Int(brd.top + 4, brd.bottom - 4), c = krng:Int(2, W - 2), id = B.keg }
  end
end)

table.insert(DD.GEN_HOOKS, function(d, k, r0, r1)
  for _, p in ipairs(d.runes or {}) do
    if not p.placed and p.r >= r0 and p.r <= r1 then lay(d, p) end
  end
  local kg = d.keg
  if kg and not kg.placed and kg.r >= r0 and kg.r <= r1 then lay(d, kg) end
end)

-- the loadout's Aqual Quintessence (a cat that has reached the Molten Core carries one a dive)
local fillLoadout = DD.FillLoadout
function DD.FillLoadout(lo)
  local out = fillLoadout(lo)
  out.aqual = type(lo) == "table" and lo.aqual and true or false
  return out
end
table.insert(DD.LOADOUT_HOOKS, function(self, st, lo, kit)
  lo.aqual = st.aqual == true
end)

---------------------------------------------------------------- reading
function Dive:RuneAt(r, c)
  for _, p in ipairs(self.runes or {}) do
    if p.placed and p.r == r and p.c == c and not p.state and self.cell[idx(r, c)] == p.id then return p end
  end
  return nil
end
function Dive:TrailAt(r, c)
  local t = self.trail and self.trail[idx(r, c)]
  return t and t > self.t and true or false
end
function Dive:ChargeAt(r, c)
  for _, ch in ipairs(self.charges or {}) do if ch.r == r and ch.c == c then return ch end end
  return nil
end
-- the heat here: true when it costs paws (no Fire Ward strong enough, not in a cool cell), and the
-- seconds to the next paw; nil when this depth has no heat
function Dive:HeatInfo()
  local need = DD.HeatWard(DD.BiomeIndex(self.cat.r))
  if not need then return nil end
  if (self.lo.ward or 0) >= need then return false, nil, need end
  if self:Cool(self.cat.r, self.cat.c) then return false, nil, need end
  return true, max(0, N.HEAT - (self.heatT or 0)), need
end

---------------------------------------------------------------- the runes and the Aqual Quintessence
function Dive:Douse(p, how)
  if not p or p.state then return false end
  p.state = "doused"
  local i = idx(p.r, p.c)
  self.cell[i] = B.corerock
  self.hp[i] = nil
  self.wver = self.wver + 1
  local g = floor(N.RUNE_V * DD.BiomeValue(DD.MC))
  self.box.events = (self.box.events or 0) + g
  self.runeGlim = self.runeGlim + g
  self.runesDoused = self.runesDoused + 1
  self:Emit("runeDoused", { r = p.r, c = p.c, glim = g, how = how })
  return true
end

local function erupt(d, p)
  p.state = "erupted"
  local i = idx(p.r, p.c)
  if d.cell[i] == p.id then
    d.cell[i] = AIR
    d.hp[i] = nil
    d.wver = d.wver + 1
    d:Emit("runeErupt", { r = p.r, c = p.c })
    d:Opened(p.r, p.c, p.id)
  end
end

local function stepRunes(d)
  for _, p in ipairs(d.runes) do
    if p.placed and not p.state then
      if d.cell[idx(p.r, p.c)] ~= p.id then
        p.state = "erupted"      -- dug out: its lava came out with it (Dive:Opened)
      elseif not p.found then
        if DD.Near(d, p.r) and d:LightAt(p.r, p.c) == "lit" then
          p.found = d.t
          d:Emit("runeFound", { r = p.r, c = p.c, secs = N.RUNE_SECS })
        end
      else
        local wet = d:LiquidAt(p.r, p.c) == "water"
        for _, o in ipairs({ { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } }) do
          if d:LiquidAt(p.r + o[1], p.c + o[2]) == "water" then wet = true end
        end
        if wet then d:Douse(p, "water")
        elseif d.t - p.found >= N.RUNE_SECS then erupt(d, p) end
      end
    end
  end
end

local arm = Dive.Arm
function Dive:Arm(tool)
  if tool == "aqual" then
    if self.done then return nil end
    if self.tool == "aqual" then self.tool = nil
    elseif (self.aqual or 0) > 0 then self.tool = "aqual"
    else self:Emit("kitEmpty", { tool = "aqual" }); return nil end
    self:Emit("arm", { tool = self.tool })
    return self.tool
  end
  return arm(self, tool)
end
local useKit = Dive.UseKit
function Dive:UseKit(kind, r, c)
  if kind == "aqual" then
    if self.done or self.paused or self.intro > 0 or self.geo then return false end
    if (self.aqual or 0) <= 0 then self:Emit("kitEmpty", { tool = "aqual" }); return false end
    r, c = floor(num(r, -1)), floor(num(c, -1))
    local p = self:RuneAt(r, c)
    local why
    if not p or not p.found then why = "rune"
    elseif max(abs(r - self.cat.r), abs(c - self.cat.c)) > N.AQUAL_REACH then why = "far" end
    if why then self:Emit("noDouse", { why = why }); return false end
    self.aqual = self.aqual - 1
    return self:Douse(p, "aqual")
  end
  return useKit(self, kind, r, c)
end

---------------------------------------------------------------- vein trophies
-- a block with def.trophy = { relic key, chance } (the Sulfuron vein: 2% of a Sulfuron Ingot) rolls for
-- that relic when it breaks, dug or blasted, if this cat has not found it yet. The rolls come from the
-- dive's own trophy stream (seeded by the dive), so they never move the mine's other rolls.
function DD.TrophyRoll(d)
  local g = d.trophyRng
  if not (type(g) == "table" and g.Next) then
    g = PG.NewRNG(PG.Hash(d.seed, "trophy"))
    d.trophyRng = g
  end
  return g:Next()
end
local function trophy(d, def, r, c)
  local t = def and def.trophy
  if not t or d.done or not (d.FoundRelic and d.relicsFound) then return false end
  local rl = DD.RELIC_BY_KEY[t[1]]
  if not rl or (d.lo.relics or {})[rl.key] then return false end
  for _, k in ipairs(d.relicsFound) do if k == rl.key then return false end end
  if DD.TrophyRoll(d) >= (tonumber(t[2]) or 0) then return false end
  d:FoundRelic(BLOCKS[rl.block], r, c)
  return true
end
DD.VeinTrophy = trophy

if Dive.Blast then
  local blast = Dive.Blast
  function Dive:Blast(r, c, radius, why)
    -- credited before the blast, like a relic block (the blast can end the dive and bank it)
    if not self.done then
      local R = radius or N.BLAST
      local R2 = R * R + 1
      for dr = -R, R do
        for dc = -R, R do
          local rr, cc = r + dr, c + dc
          if dr * dr + dc * dc <= R2 and rr >= 0 and rr < ROWS and cc >= 0 and cc < W then
            local id = self:Cell(rr, cc)
            local def = BLOCKS[id]
            if def and def.trophy and DD.Diggable(id) then trophy(self, def, rr, cc) end
          end
        end
      end
    end
    return blast(self, r, c, radius, why)
  end
end

---------------------------------------------------------------- the keg
local brk = Dive.Break
function Dive:Break(r, c, id)
  local def = BLOCKS[id]
  brk(self, r, c, id)
  if def and def.trophy then trophy(self, def, r, c) end
  if def and def.kind == "keg" and not self.done then
    self.aleT = N.KEG_SECS
    self.kegs = self.kegs + 1
    self:Emit("ale", { r = r, c = c, secs = N.KEG_SECS })
  end
end
local swing = Dive.Swing
function Dive:Swing()
  local s = swing(self)
  if (self.aleT or 0) > 0 then s = s / N.KEG_SWING end
  return s
end

---------------------------------------------------------------- the creatures of the deep halls
local AI = DD.MOB_AI
local move, free, standing = DD.MobMove, DD.MobFree, DD.MobStanding

function Dive:Charge(r, c, fuse, radius, from)
  local ch = { r = r, c = c, t = fuse or 3, fuse = fuse or 3, radius = radius or 2, from = from }
  self.charges[#self.charges + 1] = ch
  self:Emit("plant", { r = r, c = c, mob = from, fuse = ch.t })
  return ch
end

-- a Demolitionist walks its floor; at a wall with the cat close by it plants a charge and runs
function AI.sapper(d, m, step)
  local def, cat = m.def, d.cat
  if m.flee <= 0 and m.cd <= 0 and max(abs(cat.r - m.r), abs(cat.c - m.c)) <= def.range then
    local nc = m.c + m.face
    if nc >= 1 and nc < W and not d:Open(m.r, nc) and DD.Diggable(d:Cell(m.r, nc)) and not d:ChargeAt(m.r, m.c) then
      d:Charge(m.r, m.c, def.fuse, def.radius, m)
      m.cd, m.flee = def.cool, 2.5
      return
    end
  end
  AI.walker(d, m)
end

-- a Lava Surger patrols its ledge; with the cat in its row in sight it glows, then charges to the first rock
function AI.charger(d, m, step)
  local def, cat = m.def, d.cat
  if m.state == "glow" then
    m.t = m.t + step
    if m.t >= def.glow then m.state, m.t = "charge", 0; d:Emit("surge", { mob = m, r = m.r, c = m.c, dir = m.face }) end
    return
  end
  if m.state == "charge" then
    local nc = m.c + m.face
    if free(d, m.r, nc, m) then move(m, m.r, nc, def.dash)
    else
      m.state, m.cd = "idle", def.cool
      d:Emit("surgeStop", { mob = m, r = m.r, c = m.c })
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
      m.state, m.t, m.face = "glow", 0, sign(dc)
      d:Emit("surgeGlow", { mob = m, r = m.r, c = m.c })
      return
    end
  end
  local nc = m.c + m.face
  if free(d, m.r, nc, m) and standing(d, m.r, nc) then move(m, m.r, nc, def.step) else m.face = -m.face end
end

-- the stomp: every loose block within 3 columns (8 rows up, 2 down) over an open cell falls at once
function Dive:Stomp(m)
  local n = 0
  local R = m.def.stomp or 3
  for r = max(1, m.r - N.STOMP_UP), min(ROWS - 2, m.r + N.STOMP_DOWN) do
    for c = max(1, m.c - R), min(W - 1, m.c + R) do
      local def = BLOCKS[self:Cell(r, c)]
      if def and def.loose and self:CheckLoose(r, c, true) then n = n + 1 end
    end
  end
  self:Emit("stomp", { mob = m, r = m.r, c = m.c, n = n })
  return n
end

-- a Molten Giant sleeps; a bonk wakes it, it stomps a second later, then dozes off again
function AI.giant(d, m, step)
  local def = m.def
  m.lastHp = m.lastHp or m.hp
  if m.state == "wake" then
    m.t = m.t + step
    if m.t >= def.wake then m.state, m.t = "stomp", 0; d:Stomp(m) end
    return
  end
  if m.state == "stomp" then
    m.t = m.t + step
    if m.t >= def.sleep then m.state, m.t, m.lastHp = "idle", 0, m.hp end
    return
  end
  if m.hp < m.lastHp - 1e-9 then
    m.state, m.t, m.lastHp = "wake", 0, m.hp
    m.face = (d.cat.c >= m.c) and 1 or -1
    d:Emit("giantWake", { mob = m, r = m.r, c = m.c })
  end
end

local knockOut = Dive.KnockOut
function Dive:KnockOut(m, why)
  if not m.alive then return end
  local def = m.def
  -- a Molten Giant shrugs off lava and water, and a falling block or a blast only hurts it
  if def.tough then
    if why == "lava" or why == "water" or why == "fizzle" then return end
    if why == "rock" or why == "blast" then
      m.hp = m.hp - N.TOUGH_HIT
      self:Emit("bonk", { mob = m, r = m.r, c = m.c, hp = m.hp })
      if m.hp > 1e-9 then return end
    end
  end
  local drops = why ~= "lava" and why ~= "fizzle"
  local r, c = m.r, m.c
  knockOut(self, m, why)
  if not drops then return end
  if def.bomb then
    self.bombs = (self.bombs or 0) + def.bomb
    self:Emit("powder", { r = r, c = c, n = def.bomb })
  end
  if def.rubble then
    local n = self.rng:Int(def.rubble[2], def.rubble[3])
    local id = B[def.rubble[1]]
    for _ = 1, n do self:Drop(r, c, id) end
    self:Emit("rubble", { r = r, c = c, block = id, n = n })
    self.wver = self.wver + 1
  end
  if def.relic and self.FoundRelic and self.relicsFound then
    local rl = DD.RELIC_BY_KEY[def.relic[1]]
    if rl and not (self.lo.relics or {})[rl.key] and self.rng:Chance(def.relic[2]) then
      self:FoundRelic(BLOCKS[rl.block], r, c)
    end
  end
  if def.explode and why ~= "water" then
    self.booms[#self.booms + 1] = { r = r, c = c, t = def.boom or 0.5, radius = def.explode }
    self:Emit("swell", { r = r, c = c, secs = def.boom or 0.5 })
  end
end

---------------------------------------------------------------- one tick (after the mine's own)
local function stepFuses(d, list, dt, why)
  local k = 1
  while k <= #list do
    local f = list[k]
    f.t = f.t - dt
    if f.t <= 0 then
      table.remove(list, k)
      d:Blast(f.r, f.c, f.radius, why)
      if d.done then return end
    else k = k + 1 end
  end
end

local function stepTrail(d)
  local tr = d.trail
  for i, t in pairs(tr) do
    if t <= d.t or (d.liq[i] and d.liq[i].k == "water") or d.cell[i] ~= AIR then tr[i] = nil end
  end
  for _, m in ipairs(d.mobs) do
    if m.alive and m.def.trail and DD.Near(d, m.r) then
      local i = idx(m.r, m.c)
      if d.cell[i] == AIR and not (d.liq[i] and d.liq[i].k == "water") then tr[i] = d.t + m.def.trail end
    end
  end
  local cat = d.cat
  if tr[idx(cat.r, cat.c)] and not (d.act and d.act.kind == "hop") then d:Hurt("fire") end
end

local world = Dive.World
function Dive:World(dt)
  world(self, dt)
  if self.done then return end
  if self.aleT > 0 then self.aleT = max(0, self.aleT - dt) end
  stepFuses(self, self.charges, dt, "charge")
  if self.done then return end
  stepFuses(self, self.booms, dt, "firesworn")
  if self.done then return end
  stepTrail(self)
  if self.done then return end
  stepRunes(self)
  -- Duke Hydraxis's messenger meets a cat the first time it reaches the Molten Core
  if not self.mcSeen and self.cat.r >= DD.BIOMES[DD.MC].top then
    self.mcSeen = true
    if not self.lo.aqual then
      self.aqual = max(self.aqual or 0, 1)
      self.aqualGift = true
      self:Emit("hydraxis", {})
    end
  end
end

---------------------------------------------------------------- the status strip
local describeWorld = Dive.DescribeWorld
function Dive:DescribeWorld(r, c, id, light)
  if light == "lit" then
    local ch = self:ChargeAt(r, c)
    if ch then return string.format("A Dark Iron charge: it goes off in %.1f s and breaks the rock within %d cells. Stand clear.", max(0, ch.t), ch.radius) end
    if id == AIR and self:TrailAt(r, c) and not (self.MobsAt and self:MobsAt(r, c)[1]) then
      return "Burning rock from a Lava Elemental. It costs a paw to touch until it goes out."
    end
    local p = self:RuneAt(r, c)
    if p and p.found then
      return string.format("Rune of the Firelord: douse it with water or the Aqual Quintessence in %d s for %s Glimmer.",
        max(0, math.ceil(N.RUNE_SECS - (self.t - p.found))), TCF.Commas and TCF.Commas(floor(N.RUNE_V * DD.BiomeValue(DD.MC))) or "")
    end
  end
  return describeWorld(self, r, c, id, light)
end

---------------------------------------------------------------- what a dive brings home
local result = Dive.Result
function Dive:Result()
  local res = result(self)
  res.runes, res.runeGlim, res.kegs = self.runesDoused or 0, self.runeGlim or 0, self.kegs or 0
  res.aqualGift = self.aqualGift and true or nil
  return res
end

table.insert(DD.BANK_HOOKS, function(self, st, res, report, recBefore)
  local b = floor(num(res.biome, 1))
  if b >= DD.MC or res.aqualGift then st.aqual = true end
  st.stats.runes = (st.stats.runes or 0) + floor(num(res.runes, 0))
  report.runes, report.runeGlim = floor(num(res.runes, 0)), floor(num(res.runeGlim, 0))
  -- the title for reaching the Molten Core (account-wide, once)
  if b >= DD.MC and self.EarnTitle and not PG.inIdle then self:EarnTitle(DD.DEEP_TITLE, self.tradeQuiet) end
end)

---------------------------------------------------------------- save data: st.aqual, stats.runes
local repair = DD.GAME.repair
DD.GAME.repair = function(st)
  repair(st)
  if st.aqual ~= nil and st.aqual ~= true then st.aqual = nil end
  local s = st.stats
  local n = tonumber(s.runes)
  s.runes = (n and n == n and n >= 0 and n ~= math.huge) and floor(n) or 0
end
local merge = DD.GAME.merge
DD.GAME.merge = function(a, b)
  merge(a, b)
  if a.aqual then b.aqual = true end
  b.stats.runes = (a.stats.runes or 0) + (b.stats.runes or 0)
end

---------------------------------------------------------------- test boosts
local function running() local d = TCF.ddDive; return (d and not d.done) and d or nil end
local function jump(bi)
  local d = running()
  if not d then return false end
  d:Teleport(DD.BIOMES[bi].top, 0)
  return true
end
-- an open cell in the cat's row, 2 cells off (dug out when there is none), with ground under it
local function spot(d)
  local cat = d.cat
  local floorId = B[DD.BiomeAt(cat.r).floor] or B.stone
  local c = (cat.c <= W - 3) and cat.c + 2 or cat.c - 2
  local mid = cat.c + sign(c - cat.c)
  for _, cc in ipairs({ mid, c }) do
    if not d:Open(cat.r, cc) then d:SetCell(cat.r, cc, AIR) end
    if cat.r + 1 < ROWS and d:Open(cat.r + 1, cc) then d:SetCell(cat.r + 1, cc, floorId) end
  end
  d.wver = d.wver + 1
  return cat.r, c
end
DD.DEEP_MOBS = { "anvilrage", "demolitionist", "fireguard", "lavaelem", "surger", "firesworn", "giant" }
DD.DEEP_BOOSTS = {
  { "dd_deeprec", "Record to the Molten Core, every lift stop", function(self)
      local st = self:DeepdelveState()
      local row = DD.BIOMES[DD.MC].bottom
      st.rec, st.runRec = max(st.rec, row), max(st.runRec, row)
      for b = DD.LIFT_FIRST, DD.LIFT_OPEN do st.lifts[b] = true end
    end, true },
  { "dd_ward3", "Fire Ward Charm to level 3", function(self)
      local st = self:DeepdelveState()
      st.up.ward = max(st.up.ward or 0, 3)
    end, true },
  { "dd_jump_brd", "Dive: jump to Blackrock Depths", function(self) return jump(DD.BRD) end },
  { "dd_jump_magma", "Dive: jump to the Magma Halls", function(self) return jump(8) end },
  { "dd_jump_mc", "Dive: jump to the Molten Core", function(self) return jump(DD.MC) end },
  { "dd_deepmob", "Dive: a creature of the deep halls next to your cat (the next one each time)", function(self)
      local d = running()
      if not d then return false end
      TCF.ddDeepMob = (TCF.ddDeepMob or 0) % #DD.DEEP_MOBS + 1
      local key = DD.DEEP_MOBS[TCF.ddDeepMob]
      local r, c = spot(d)
      -- a 2 x 2 Molten Giant: open its other three cells, with ground under them
      if (DD.MOBS[key].span or 1) >= 2 then
        c = min(c, W - 3)
        local floorId = B[DD.BiomeAt(r).floor] or B.stone
        for _, rc in ipairs({ { r, c }, { r, c + 1 }, { r - 1, c }, { r - 1, c + 1 } }) do
          if not d:Open(rc[1], rc[2]) and not d:CatIn(rc[1], rc[2]) then d:SetCell(rc[1], rc[2], AIR) end
        end
        if r + 1 < ROWS and d:Open(r + 1, c + 1) then d:SetCell(r + 1, c + 1, floorId) end
        d.wver = d.wver + 1
      end
      return d:SpawnMob(key, r, c, { arrive = true }) ~= nil
    end },
  { "dd_rune", "Dive: a Rune of the Firelord next to your cat", function(self)
      local d = running()
      if not d then return false end
      local cat = d.cat
      local c = (cat.c <= W - 2) and cat.c + 1 or cat.c - 1
      d:SetCell(cat.r, c, B.rune)
      d.runes[#d.runes + 1] = { r = cat.r, c = c, id = B.rune, placed = true }
      d.wver = d.wver + 1
    end },
  { "dd_aqual", "Dive: an Aqual Quintessence charge", function(self)
      local d = running()
      if not d then return false end
      d.aqual = (d.aqual or 0) + 1
    end, true },
  { "dd_keg", "Dive: a Grim Guzzler keg next to your cat", function(self)
      local d = running()
      if not d then return false end
      local cat = d.cat
      local c = (cat.c <= W - 2) and cat.c + 1 or cat.c - 1
      d:SetCell(cat.r, c, B.keg)
      d.wver = d.wver + 1
    end },
}
if TCF.RegisterTestBoost then
  for _, b in ipairs(DD.DEEP_BOOSTS) do TCF.RegisterTestBoost("Deepdelve", b[1], b[2], b[3], b[4] and { all = true } or nil) end
end
