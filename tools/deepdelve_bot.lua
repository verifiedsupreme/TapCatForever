-- Deepdelve's balance bot (tools/deepdelve_sim.py and tools/tests/test_deepdelve_pacing.py; not part of
-- the addon). It plays real dives through the frame-free rules, one fixed tick at a time, like a player
-- with a mouse: it clicks blocks and creatures, holds to dig, plays geodes and Ragnaros's chamber, and
-- heads up with 10 s of oil left for the clean bonus. Between dives it buys the cheapest upgrade or lift
-- stop it can afford, starts from its deepest lift stop and takes Deep Strata for 3 Stones or more.
--   (In the Molten Core it chases Ragnaros's chamber before it takes Deep Strata.)
--   skill (0 to 1): how quickly it reacts, how often it steps out from under a creaking block or a Lava
--   Burst, bonks a creature, heads up at its last paw, misses a geode seam, picks up crystals.
--   DDBot.Dive(T, opts) -> result, report      DDBot.Shop(T) -> buys      DDBot.Strata(T) -> stones or nil
local T = TapCatForever
local DD, PG, N = T.DD, T.PG, T.DD.N
local B, BLOCKS = DD.B, DD.BLOCKS
local W = DD.W
local floor, min, max, abs = math.floor, math.min, math.max, math.abs

DDBot = {}
local function idx(r, c) return r * W + c end

-- what is worth a detour: ore, gems, rare nodes, relics, geodes, caches, chests, Sulfuron veins
local function wanted(id)
  local def = BLOCKS[id]
  if not def or not DD.Diggable(id) then return false end
  return def.kind == "ore" or def.kind == "gem" or def.vein or def.find or def.relic or def.geode or def.cache
    or def.chest or def.rune or false
end

local function catBusy(d) return d.act or d.dig or d.bonk or d.path or d.goal or d.queued end

-- the nearest wanted block in the light, not above the cat by more than a row, that the cat can reach
local function target(b, d)
  local cat = d.cat
  local lr = floor(d:LightRadius() + 0.5)
  local best, bestD
  for r = cat.r - 1, cat.r + lr do
    for c = max(1, cat.c - lr), min(W - 1, cat.c + lr) do
      local dist = abs(r - cat.r) + abs(c - cat.c)
      if dist >= 1 and dist <= lr + 1 and not b.skip[idx(r, c)] then
        local id = d:Cell(r, c)
        if id ~= 0 and wanted(id) and d:LightAt(r, c) ~= "dark" and d:HitsFor(id) <= b.maxHits * 2 then
          if not bestD or dist < bestD then best, bestD = { r = r, c = c }, dist end
        end
      end
    end
  end
  return best
end

-- one geode: strike the seams in order, sometimes a miss; pick up the crystals; done at the result
local function geode(b, d)
  local g = d.geo
  if g.phase == "play" then
    -- a player listens for each seam part before it strikes: a second or two, less with skill
    if g.t - (g.lastStrike or -99) < N.GEO_CD + 0.4 + (1.2 - b.skill) * 1.5 then return end
    if b.rng:Next() < (1.15 - b.skill) * 0.4 then
      g:Strike(100 + 80 * (b.rng:Next() - 0.5), 100 + 80 * (b.rng:Next() - 0.5))
      return
    end
    for _, s in ipairs(g.segs) do
      if not s.cracked then g:Strike((s.x1 + s.x2) / 2, (s.y1 + s.y2) / 2); return end
    end
  elseif g.phase == "open" or g.phase == "crystals" then
    for _, cr in ipairs(g.crystals) do
      if not cr.got and b.rng:Next() < b.skill * 0.25 then g:Collect(cr.x, cr.y); return end
    end
  elseif g.phase == "result" then
    d:GeodeDone()
  end
end

-- steps sideways off the cat's cell (a creak above, a Lava Burst mark): an open, supported neighbour
local function sidestep(d)
  local cat = d.cat
  for _, dc in ipairs({ 1, -1 }) do
    local c = cat.c + dc
    if c >= 1 and c < W and d:Open(cat.r, c) and d:Supported(cat.r, c) and not (d.OnLake and d:OnLake(cat.r, c)) then
      d.dig, d.path, d.goal, d.queued, d.holdDir = nil, nil, nil, nil, nil
      return d:Click(c, cat.r, false)
    end
  end
  -- on a ladder: a rung up or down
  for _, dr in ipairs({ -1, 1 }) do
    local r = cat.r + dr
    if d:Open(r, cat.c) and (d:HasLadder(r, cat.c) or d:HasLadder(cat.r, cat.c)) then
      d.dig, d.path, d.goal, d.queued, d.holdDir = nil, nil, nil, nil, nil
      return d:Click(cat.c, r, false)
    end
  end
  return false
end

local function think(b, d, list)
  local cat = d.cat
  local rng = b.rng
  -- the events of the last tick: creaks over the cat and Lava Bursts under it
  for _, e in ipairs(list) do
    if (e.kind == "creak" and e.c == cat.c and e.r < cat.r and e.r >= cat.r - 4)
      or (e.kind == "burstMark" and e.r == cat.r and e.c == cat.c) then
      if rng:Next() < b.skill and sidestep(d) then b.freeze = 1.2; return end
    end
  end
  -- stepped off a Lava Burst mark: stay off it until it erupts (creatures still get bonked)
  b.freeze = (b.freeze or 0) - b.dt
  if d.pending then d:Choose("swap") end
  -- the last paw: a careful player banks what it has
  if d.paws <= 1 and not d.rag and rng:Next() < b.skill * 0.2 then d:HeadUp(); return end
  b.wait = b.wait - b.dt
  if b.wait > 0 then return end
  local gap = 0.15 + (1 - b.skill) * 0.6
  b.wait = gap
  -- a creature within reach: bonk it (held, so the cat keeps swinging)
  if not d.bonk then
    for _, m in ipairs(d.mobs or {}) do
      if m.alive ~= false and m.r and abs(m.r - cat.r) <= N.BONK_RANGE and abs(m.c - cat.c) <= N.BONK_RANGE then
        if rng:Next() < b.skill then
          if d:Click(floor(m.c + 0.5), floor(m.r + 0.5), true) then return end
        end
      end
    end
  end
  if catBusy(d) or b.freeze > 0 then return end
  -- stuck: nothing changes for a while
  local key = cat.r * 100 + cat.c + d.blocks * 1e5
  if key == b.lastKey then b.stuck = b.stuck + gap else b.stuck, b.lastKey = 0, key end
  if b.stuck > 20 then d:HeadUp(); return end
  -- the mine cart: send a full-ish pouch up from a cart station close by
  if (d.trips or 0) > 0 and #d.pouch >= d.lo.pouch * 0.7 then
    for i in pairs(d.carts or {}) do
      local r, c = floor(i / W), i % W
      if abs(r - cat.r) <= 3 and abs(c - cat.c) <= 6 and d:Open(r, c) then
        if d:Click(c, r, false) then return end
      end
    end
  end
  -- something worth a detour
  local tg = target(b, d)
  if tg then
    if d:Click(tg.c, tg.r, true) then b.goal = tg; return end
    b.skip[idx(tg.r, tg.c)] = true
  end
  if d.rag then return end
  -- down, while the rock gives way quickly enough; else along the row
  local below = d:Cell(cat.r + 1, cat.c)
  local def = BLOCKS[below]
  local lava = d.LiquidAt and d:LiquidAt(cat.r + 1, cat.c) == "lava"
  if not lava and below ~= 0 and DD.Diggable(below) and d:HitsFor(below) <= b.maxHits then
    if d:Click(cat.c, cat.r + 1, true) then return end
  end
  if b.stuck > 3 or not (below ~= 0 and DD.Diggable(below) and d:HitsFor(below) <= b.maxHits) then
    for _ = 1, 2 do
      local c = cat.c + b.dir
      if c < 1 or c >= W then b.dir = -b.dir
      else
        local id = d:Cell(cat.r, c)
        if id == 0 then if d:Click(c, cat.r, false) then return end
        elseif DD.Diggable(id) and d:HitsFor(id) <= b.maxHits * 1.5 then if d:Click(c, cat.r, true) then return end end
        b.dir = -b.dir
      end
    end
  end
end

-- plays one dive for the cat being played (T.db.class). opts: skill, start (lift stop), seed, maxHits
-- -> the result, the bank's report
function DDBot.Dive(opts)
  opts = opts or {}
  local start = opts.start or DDBot.BestStart(opts.maxHits)
  local d = T:DeepdelveStart({ start = start, seed = opts.seed })
  local b = { d = d, skill = opts.skill or 0.8, rng = PG.NewRNG(opts.seed or PG.Hash("bot", T:DeepdelveState().dives)),
              dt = N.STEP, wait = 0, stuck = 0, skip = {}, dir = 1, maxHits = opts.maxHits or 6 }
  local guard = 0
  while not d.done and guard < 40000 do
    guard = guard + 1
    if d.geo then
      geode(b, d)
      d:Step(N.STEP)
      d:PopEvents()
    else
      if d.oil <= N.CLEAN_OIL + 0.3 and (d.intro or 0) <= 0 and not (d.rag and d.rag.phase ~= "fight") then
        d:HeadUp()
        if d.done then break end
      end
      d:Step(N.STEP)
      local list = d:PopEvents()
      if not d.done and (d.intro or 0) <= 0 and not d.paused then think(b, d, list) end
      if d.paused then d:Pause(false) end
    end
  end
  if not d.done then d:ForceBank() end
  return d.result, T.ddReport, d
end

-- the deepest lift stop the cat owns whose rock its pick can dig (after Deep Strata a kept stop can be too
-- hard for the new Copper Pickaxe for a while: a player starts higher up then)
function DDBot.BestStart(maxHits)
  local st = T:DeepdelveState()
  local power = DD.Power(st.up.pick, 1)
  local best = 1
  for bb = DD.LIFT_FIRST, DD.LIFT_OPEN do
    local rock = BLOCKS[B[DD.BIOMES[bb].rock[1][1]]]
    if st.lifts[bb] and T:DeepdelveCanStartAt(bb) and DD.Hits(rock.H, power) <= (maxHits or 6) then best = bb end
  end
  return best
end

-- greedy: the cheapest thing it can buy, weighted (the pickaxe first, the Thick Fur and powder last), again
-- and again; the next lift stop counts at 80% of its price
DDBot.LIFT_WEIGHT = 0.8
DDBot.WEIGHT = { pick = 0.7, oil = 0.8, pouch = 0.9, paws = 1, fur = 1.6, powder = 1.6, gauge = 2, ear = 1.4, brawl = 1.4, ward = 0.8 }
function DDBot.Shop()
  local st = T:DeepdelveState()
  local n = 0
  for _ = 1, 400 do
    local best, bestW, kind
    for _, u in ipairs(DD.UPGRADES) do
      local c = T:DeepdelveUpgradeCost(u.key)
      if c and T:DeepdelveUpgradeOpen(u.key) and not u.later then
        local w = c * (DDBot.WEIGHT[u.key] or 1)
        if not bestW or w < bestW then best, bestW, kind = u.key, w, "up" end
      end
    end
    for bb = DD.LIFT_FIRST, DD.LIFT_OPEN do
      if not st.lifts[bb] and T:DeepdelveLiftOpen(bb) then
        local w = DD.LiftCost(bb) * DDBot.LIFT_WEIGHT
        if not bestW or w < bestW then best, bestW, kind = bb, w, "lift" end
        break
      end
    end
    if not best then break end
    local ok = (kind == "up") and T:DeepdelveBuy(best) or (kind == "lift" and T:DeepdelveBuyLift(best))
    if not ok then break end
    n = n + 1
  end
  return n
end

-- Deep Strata for 3 Stones or more, then the cheapest perks
DDBot.PERK_ORDER = { "lift", "deep", "head", "luck", "steady", "ninth", "ember", "satchel" }
function DDBot.Strata(minGain)
  local info = T:DeepdelveStrata()
  local st = T:DeepdelveState()
  local got
  -- (a player in the Molten Core chases Ragnaros's chamber before it starts the mine again)
  local chasing = st.runRec >= DD.BIOMES[DD.MC].top and (st.ragClears or 0) == 0
  if info.can and info.gain >= (minGain or 3) and not chasing then got = T:DeepdelveDescend() end
  for _ = 1, 40 do
    local any = false
    for _, k in ipairs(DDBot.PERK_ORDER) do if T:DeepdelveBuyPerk(k) then any = true end end
    if not any then break end
  end
  return got
end
