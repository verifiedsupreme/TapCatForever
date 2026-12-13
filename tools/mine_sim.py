#!/usr/bin/env python3
"""The Fargodeep Claim's pace (1.9.0, design section 6), measured on the real addon code (mocked WoW API,
see test_harness.py): a bot plays the mine the way a player does and the clock counts its active time.

  python3 tools/mine_sim.py [--seeds 1,2,3] [--class MAGE] [--hours 40] [--overhead 25] [--click 3] [--player 1] [--trace] [--nocurios]
      The progression run, one per seed. The bot:
        - digs with single clicks (one click is one swing, as holding is), walks, climbs and falls with the
          real Miner (Mine.lua), so walking, climbing, ladders and falls cost the real time;
        - strip-mines the layer it chose: tunnels a light diameter apart (2 x the helmet lamp's radius + 1),
          back and forth, so every cell is seen once, and stays above the next layer's wavy top: it goes to
          a new layer only when its goal needs that layer's goods (so a layer's day is when a goal takes the
          bot there; a player who digs down for a look reaches it sooner);
        - sees what a player sees: cells in the helmet lamp's light (and the lit kobold burrow), and digs
          over to every ore, seam, gem, rare node and chest in the light that it does not find too slow
          (its own rule, kept from the 1.9.0 "Too hard for your pick" the game no longer has: a block that
          takes 2.5 times the swings, or more, of the pick made for its layer, two layers too deep), and
          to the Clay and Gravel blocks while a goal still needs them, then on along each vein; it never
          picks a layer to dig in whose rock is that slow for its pick (so the measured pace did not move
          when the game dropped the label: a block now just takes its real swings);
        - (v2, step 7) digs over to every Claim Journal curio whose sparkle its light shows (--nocurios: it leaves them),
          and counts the curios it digs up (a new one for the Journal, or an Old Curio);
        - works toward the goal the NEXT card shows (MN.NextGoal): it digs in the layer that gives the
          goal's slowest good fastest, goes to camp (Go to camp, 2 s) once the Bag can finish it,
          refines what it needs ("Make all" a recipe), hands it in and goes Back to the face (2 s);
        - makes the Whetstone, Helmet Lamp and Strong Haft ranks when its Bag can pay for them on top of
          the next goal (on a camp visit, or a visit of their own at most every 5 minutes);
        - pays --overhead seconds of player time a camp visit (opening the card, reading) and --click
          seconds a click there (Make all, Hand in);
        - with --player p below 1, plays like a player who is not a perfect strip-miner: it notices only a
          share p of the ore, seams and gems its light shows (fixed per cell), and spends (1 - p) more time
          on top of all it does (stopping, looking around). The notes quote p = 1 (the careful bot) and
          p = 0.85 (a typical player).
      Prints the active time (and days at 40 minutes a day) of each goal, pick, upgrade and new layer,
      and the Trade Gold the dug goods sell for, in seconds of the cat's income per active second
      (design 7.3 had about a third; since the selling cap, about 0.04 to 0.05 at the start).

  python3 tools/mine_sim.py --sell [--seeds 1,2] [--minutes 20]
      For each pick: a bot with that pick (no upgrades) strip-mines its home layer for --minutes and
      digs over to all ore and gems in the light. Prints blocks a minute, ore a minute and what the
      goods sell for per active second, raw and with everything that can be smelted, fired or cut
      sold as bars and goods (1.25 x what went in).

  python3 tools/mine_sim.py --layers [--seeds 1,2] [--minutes 15]
      (v2, deeper layers sell for more) For each pick, with no upgrades and with every upgrade (a full
      Whetstone, Helmet Lamp and Strong Haft): the bot strip-mines each layer from the Topsoil down to the
      pick's home for --minutes. Prints blocks a minute and what the dug goods sell for (x the cat's income
      per active second) in each, and how much more the home layer pays than the best easier layer (the
      Topsoil is the Old Kobold Pick's home too, so its line has no comparison). (v2, step 4) Every pick,
      the Magma Halls and the Molten Core too, and each pick one layer past its home. MN.SELL_LAYER is set
      from this (the developer's final call, "deeper pays more, capped"): home at least as much as any layer
      above that takes two swings or more for all eight picks, and nothing over about 3 times income at any
      depth (the Core Splitter at home with every upgrade is the top).

The first two modes take about a minute a seed, --layers about 30 s a seed.
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_harness as H

BOT = r'''
local T = TapCatForever
local MN = T.MINE
local O = ...
local floor, ceil, min, max, abs, huge, sqrt = math.floor, math.ceil, math.min, math.max, math.abs, math.huge, math.sqrt
local BLOCKS = MN.BLOCKS
local S = { clock = 0, dig = 0, walk = 0, camp = 0, visits = 0, clicks = 0, blocks = 0, secs = 0, ore = 0, gems = 0, dugN = {},
  log = {}, ignore = {}, misses = {}, bands = {}, lastUp = -1e9, made = {} }
_G.MINE_SIM = S
T.Print = function() end
T.PlaySound = function() end
T:SetClass(O.class or "MAGE")
T.db.mine = MN.SaveDefaults(O.seed)
T:MineForget()
local m = T:Miner()
local cl, sv = m.claim, m.sv
local function bag() return T:ProfState().mats end
for k in pairs(bag()) do if MN.MAT[k] then bag()[k] = nil end end

-- every drop, counted (what it all sells for, in seconds of income)
local give = MN.Miner.Give
MN.Miner.Give = function(self, key, n, r, c)
  if n and n > 0 and MN.MAT[key] then
    S.dugN[key] = (S.dugN[key] or 0) + n
    S.secs = S.secs + MN.SellSecs(key, sv.up.pick) * n   -- (v2 review) what it sells for with the pick it was dug with
    local g = MN.MAT[key].group
    if g == "ore" then S.ore = S.ore + n elseif g == "gems" then S.gems = S.gems + n end
  end
  return give(self, key, n, r, c)
end
-- (v2, step 6) each Layer Mastery rank, timed (the waits between things finishing count them)
S.mastery = {}
local mastered = MN.Miner.Mastered
MN.Miner.Mastered = function(self, L, r, c)
  local before = MN.MasteryRankOf(MN.MasteryBlocks(sv, L))
  mastered(self, L, r, c)
  if MN.MasteryRankOf(MN.MasteryBlocks(sv, L)) > before then S.mastery[#S.mastery + 1] = S.clock end
end
-- (v2, step 7) each curio dug, timed: a new one for the Claim Journal, or an Old Curio
S.curios, S.newCurios = {}, 0
local curioFound = MN.Miner.CurioFound
if curioFound then
  MN.Miner.CurioFound = function(self, r, c, s, n)
    local before = MN.JournalCount(sv)
    curioFound(self, r, c, s, n)
    S.curios[#S.curios + 1] = S.clock
    if MN.JournalCount(sv) > before then S.newCurios = S.newCurios + 1 end
  end
end
local function note(what)
  S.log[#S.log + 1] = { t = S.clock, what = what, blocks = sv.stats.blocks, secs = S.secs, pick = sv.up.pick, ore = S.ore, gems = S.gems,
    walk = S.walk, dig = S.dig, camp = S.camp }
  if O.trace then print(string.format("%7.1f min  %s", S.clock / 60, what)) end
end

---------------------------------------------------------------- the clock: the real Miner, stepped to the end of each swing or step
local function run()
  local guard = 0
  while m:Busy() do
    local swing = m.swinging and not m.moving
    local dt = (m.moving and (m.stepDur - m.stepT) or (m.swingDur - m.swingT))
    dt = max(0, dt) + 1e-6
    m:Step(dt)
    S.clock = S.clock + dt
    if swing then S.dig = S.dig + dt else S.walk = S.walk + dt end
    guard = guard + 1
    if guard > 200000 then error("the cat is stuck at " .. m.r .. "," .. m.c) end
  end
  m:PopEvents()
end
local function reachLog()
  for L = 2, #MN.LAYERS do
    if sv.reached[L] and not S.made["layer" .. L] then S.made["layer" .. L] = true; note("reached layer " .. L .. " " .. MN.LAYERS[L].name) end
  end
end
-- one click a swing until the block next to the cat is open
local function dig(r, c)
  local n = 0
  while MN.Diggable(cl:Cell(r, c)) do
    if abs(r - m.r) + abs(c - m.c) ~= 1 then return false end
    m:Press(r, c, "left"); m:Release()
    if not m:Busy() then return false end
    run()
    n = n + 1
    if n > 400 then return false end
  end
  S.blocks = S.blocks + 1
  return true
end
-- into an open cell next to the cat (a ladder first where the cat climbs, or where nothing would hold it)
local function stepTo(r, c)
  if r < m.r then
    if not cl:Ladder(m.r, m.c) and not cl:Ladder(r, c) then
      -- in water (no ladder goes there) the ladder goes into the cell above
      if cl:Cell(m.r, m.c) == 0 and m.r >= 0 then m:Place("ladder", m.r, m.c) elseif r >= 0 then m:Place("ladder", r, c) end
    end
  elseif r == m.r and r >= 0 then
    if not MN.Solid(cl:Cell(r + 1, c)) and not cl:Ladder(r, c) and not cl:Ladder(r + 1, c) and cl:Cell(r, c) == 0 then m:Place("ladder", r, c) end
  end
  m:Press(r, c, "left"); m:Release()
  run()
end

---------------------------------------------------------------- planning a way through the rock (a small window around the cat and the target)
local hk, hv, hn = {}, {}, 0
local function hpush(k, v)
  hn = hn + 1
  local i = hn
  while i > 1 do
    local p = floor(i / 2)
    if hk[p] <= k then break end
    hk[i], hv[i] = hk[p], hv[p]
    i = p
  end
  hk[i], hv[i] = k, v
end
local function hpop()
  local k, v = hk[1], hv[1]
  local lk, lv = hk[hn], hv[hn]
  hn = hn - 1
  local i = 1
  while true do
    local c = i * 2
    if c > hn then break end
    if c < hn and hk[c + 1] < hk[c] then c = c + 1 end
    if lk <= hk[c] then break end
    hk[i], hv[i] = hk[c], hv[c]
    i = c
  end
  if hn > 0 then hk[i], hv[i] = lk, lv end
  return k, v
end
local dist, prev, done, path = {}, {}, {}, {}
local DIRS = { { 1, 0 }, { 0, -1 }, { 0, 1 }, { -1, 0 } }
local function enterCost(r, c, dr, swing)
  local id = cl:Cell(r, c)
  if r >= 0 and MN.Passable(id) then return dr ~= 0 and 0.2 or 0.15 end
  if r == -1 then return 0.15 end
  if MN.Diggable(id) then return m:HitsAt(r, c) * swing + 0.15 end
  return nil
end
-- the cheapest way to (tr, tc): path[1..2n] (row, column of each cell after the cat's), n; nil when there is none
local function plan(tr, tc, margin)
  local r0, c0 = m.r, m.c
  local rlo, rhi = max(-1, min(r0, tr) - margin), min(MN.KEY_ROW_MAX, max(r0, tr) + margin)
  local clo, chi = max(MN.COL_MIN, min(c0, tc) - margin), min(MN.COL_MAX, max(c0, tc) + margin)
  local nc = chi - clo + 1
  local size = (rhi - rlo + 1) * nc
  for i = 1, size do dist[i], prev[i], done[i] = huge, nil, nil end
  local swing = m:SwingTime()
  local s = (r0 - rlo) * nc + (c0 - clo) + 1
  local t = (tr - rlo) * nc + (tc - clo) + 1
  dist[s] = 0
  hn = 0
  hpush(0, s)
  while hn > 0 do
    local d, u = hpop()
    if not done[u] then
      done[u] = true
      if u == t then break end
      local ur = rlo + floor((u - 1) / nc)
      local uc = clo + (u - 1) % nc
      for j = 1, 4 do
        local dr, dc = DIRS[j][1], DIRS[j][2]
        local vr, vc = ur + dr, uc + dc
        if vr >= rlo and vr <= rhi and vc >= clo and vc <= chi then
          local v = (vr - rlo) * nc + (vc - clo) + 1
          if not done[v] then
            local cost = enterCost(vr, vc, dr, swing)
            if cost and d + cost < dist[v] then dist[v], prev[v] = d + cost, u; hpush(d + cost, v) end
          end
        end
      end
    end
  end
  if dist[t] == huge then return nil end
  local n, u = 0, t
  while u ~= s do n = n + 1; u = prev[u] end
  u = t
  for i = n, 1, -1 do
    path[2 * i - 1], path[2 * i] = rlo + floor((u - 1) / nc), clo + (u - 1) % nc
    u = prev[u]
  end
  return n, dist[t]
end

---------------------------------------------------------------- what the bot wants and sees
S.want = {}     -- goods a goal is short of (from the expansion below)
-- (v2) the bot's own skip rule: the game has no "too hard" any more (a block takes its real swings), but the
-- bot still walks past a block that takes 2.5 times the swings (or more) of the pick made for its layer
-- without a Whetstone (two layers too deep), as 1.9.0's label had it, so the measured pace stays put
local SKIP = O.skip or 2.5   -- (O.skip: a different rule for a measurement, math.huge for none)
local function tooSlow(id, r, L, hits)
  local d = BLOCKS[id]
  local H = MN.BlockH(id, r, L)
  if not d or H == huge or not hits then return false end
  local home = MN.HomePick(d.kind == "rock" and d.layer or L)
  return hits >= SKIP * MN.Hits(H, home.power)
end
local function diggable(r, c)
  local _, hits = m:Describe(r, c)
  return hits ~= nil and not tooSlow(cl:Cell(r, c), r, cl:LayerAt(r, c), hits)
end
local NOTICE = O.player or 1
local function wanted(r, c)
  local id = cl:Cell(r, c)
  local d = BLOCKS[id]
  if not d or id == 0 then return false end
  -- it digs for its goal's layer: what lies in a deeper layer waits until a goal takes it there
  if S.layer and cl:LayerAt(r, c) > S.layer then return false end
  -- a player who isn't a perfect strip-miner walks past some of what the light shows (fixed per cell)
  if NOTICE < 1 and MN.Hash(O.seed, "notice", r, c) % 1000 >= NOTICE * 1000 then return false end
  -- (v2, step 7) a curio's sparkle in the light: a player digs over to it (--nocurios: the bot leaves them alone)
  -- (only in the progression run: the --sell and --layers bots measure a layer's goods, as before)
  if S.chaseCurios and MN.CurioAt and not cl:Dug(r, c) and MN.CurioAt(cl.world, r, c) then return diggable(r, c) end
  local k = d.kind
  if k == "ore" or k == "seam" or k == "gem" or k == "rare" or k == "chest" then
    return diggable(r, c)
  end
  if k == "rock" and d.drop and (d.key == "clay" or d.key == "gravel") and S.want[d.drop[1]] then return diggable(r, c) end
  return false
end
local function key(r, c) return r * 2000 + c end
-- the nearest wanted cell in the light, or nil
local function spot()
  local lr = m:LightRadius()
  local best, br, bc = huge, nil, nil
  local R = ceil(lr)
  for dr = -R, R do
    for dc = -R, R do
      local r, c = m.r + dr, m.c + dc
      if r >= 0 and dr * dr + dc * dc <= lr * lr and not S.ignore[key(r, c)] and wanted(r, c) then
        local d = abs(dr) + abs(dc)
        if d < best then best, br, bc = d, r, c end
      end
    end
  end
  -- the lit kobold burrow: its chest can be seen from further away
  if not br then
    for _, lm in ipairs(MN.LANDMARKS) do
      if lm.lit then
        local r, c = lm.r + lm.chest[1], lm.c + lm.chest[2]
        if abs(r - m.r) + abs(c - m.c) <= 12 and cl:Cell(r, c) == MN.B.chest and not S.ignore[key(r, c)] then br, bc = r, c end
      end
    end
  end
  return br, bc
end
-- walks or digs along a planned way; false when the cat ended up somewhere else (a fall) or got stuck
local function follow(n, watch)
  for i = 1, n do
    local r, c = path[2 * i - 1], path[2 * i]
    if abs(r - m.r) + abs(c - m.c) ~= 1 then return false end
    if MN.Diggable(cl:Cell(r, c)) then
      if not dig(r, c) then return false end
    end
    if m.r ~= r or m.c ~= c then
      if not MN.Passable(cl:Cell(r, c)) then return false end
      stepTo(r, c)
    end
    if m.r ~= r or m.c ~= c then return false end
    if watch and i < n and i % 2 == 0 then
      -- something worth digging came into the light on the way
      local sr = spot()
      if sr then return false, "spot" end
    end
  end
  return true
end
-- to (tr, tc), through the rock where needed; long ways go through the camp (Go to camp is free)
local function goTo(tr, tc)
  for _ = 1, 30 do
    if m.r == tr and m.c == tc then return true end
    local far = abs(tr - m.r) + abs(tc - m.c)
    if far > 60 and tr < m.r - 10 then
      m:GoCamp(); run()
    end
    local wr, wc = tr, tc
    if abs(wr - m.r) > 40 then wr = m.r + (wr > m.r and 40 or -40) end
    if abs(wc - m.c) > 50 then wc = m.c + (wc > m.c and 50 or -50) end
    local n = plan(wr, wc, 3)
    if not n then n = plan(wr, wc, 10) end
    if not n then return false end
    local r0, c0 = m.r, m.c
    if O.debugFrom and S.clock > O.debugFrom then print(string.format("  %.1f h goTo %d,%d from %d,%d via %d,%d: %d steps", S.clock / 3600, tr, tc, m.r, m.c, wr, wc, n)) end
    local ok, why = follow(n, true)
    reachLog()
    if why == "spot" then return false, why end
    if m.r == r0 and m.c == c0 then
      -- no step was possible from here: Go to camp (free) and on from there
      S.unstuck = (S.unstuck or 0) + 1
      if m.r < 0 then return false end
      m:GoCamp(); run()
    end
  end
  return m.r == tr and m.c == tc
end

---------------------------------------------------------------- the goal's needs: the Bag expanded through the camp's recipes
local MADE = {}
for _, r in ipairs(MN.REFINE) do MADE[r.out] = MADE[r.out] or {}; table.insert(MADE[r.out], r) end
local function copyBag()
  local t = {}
  for k, v in pairs(bag()) do t[k] = v end
  return t
end
local function take(vb, short, mat, n)
  local have = vb[mat] or 0
  if have >= n then vb[mat] = have - n else vb[mat] = 0; short[mat] = (short[mat] or 0) + n - have end
end
local produce
produce = function(vb, short, steps, mat, n, depth)
  local have = vb[mat] or 0
  if have >= n then vb[mat] = have - n; return end
  vb[mat] = 0
  local need = n - have
  local list = MADE[mat]
  if not list or depth > 6 then short[mat] = (short[mat] or 0) + need; return end
  for _ = 1, 8 do
    if need <= 0 then break end
    -- the recipe the Bag can make most of now (Cut Stone: deeper stone makes more), else the last one open
    local best, bestN, last
    for _, r in ipairs(list) do
      if not MN.RefineReady(sv, r) then
        last = r
        local can = MN.RefineMax(vb, r)
        if can > 0 and (not bestN or can * r.n >= bestN) then best, bestN = r, can * r.n end
      end
    end
    if not last then short[mat] = (short[mat] or 0) + need; S.locked = mat; return end
    local r, batches
    if best then
      r = best
      batches = min(MN.RefineMax(vb, r), ceil(need / r.n))
    else
      r = last
      if mat == "mn_cutstone" and S.stoneRecipe then r = S.stoneRecipe end
      batches = ceil(need / r.n)
    end
    for inp, k in pairs(r.ins) do
      if MADE[inp] then produce(vb, short, steps, inp, k * batches, depth + 1) else take(vb, short, inp, k * batches) end
    end
    steps[#steps + 1] = { r.key, batches }
    local out = r.n * batches
    if out >= need then vb[mat] = (vb[mat] or 0) + out - need; need = 0 else need = need - out end
  end
end
-- what a cost (mat -> n, after what was handed in) still needs: short (raw goods missing), steps (recipes to make)
local function expand(cost, vb, pkey)
  local short, steps = {}, {}
  for _, mm in ipairs(MN.MATS) do
    local n = cost[mm.key]
    if n then
      n = n - (pkey and MN.Paid(sv, pkey, mm.key) or 0)
      if n > 0 and not MADE[mm.key] then take(vb, short, mm.key, n) end
    end
  end
  for _, mm in ipairs(MN.MATS) do
    local n = cost[mm.key]
    if n then
      n = n - (pkey and MN.Paid(sv, pkey, mm.key) or 0)
      if n > 0 and MADE[mm.key] then produce(vb, short, steps, mm.key, n, 0) end
    end
  end
  for k, n in pairs(cost) do if not MN.MAT[k] then take(vb, short, k, n) end end
  return short, steps
end
local function empty(t) return next(t) == nil end

---------------------------------------------------------------- where to dig: the layer that gives the slowest good fastest
local function layerRates(L)
  local lay = MN.Layer(L)
  -- (v2, step 6) the power in that layer, with its Mastery
  local power, swing, lr = m:Power(L), m:SwingTime(), m:LightRadius()
  local mid = floor((lay.top + lay.bottom) / 2)
  local rateOf, tR = {}, 0
  local rockY = {}
  local wsum = 0
  for _, rw in ipairs(lay.rock) do wsum = wsum + rw[2] end
  for _, rw in ipairs(lay.rock) do
    local d = BLOCKS[MN.B[rw[1]]]
    local f = rw[2] / wsum
    tR = tR + f * (MN.Hits(MN.BlockH(d.id, mid, L), power) * swing + 0.15)
    rockY[d.drop[1]] = (rockY[d.drop[1]] or 0) + f * d.drop[2]
    if d.drop2 then rockY[d.drop2[1]] = (rockY[d.drop2[1]] or 0) + f * d.drop2[2] end
    if d.extra then rockY[d.extra[1]] = (rockY[d.extra[1]] or 0) + f * d.extra[2] end
  end
  local band = 2 * lr + 1
  local tsum, ysum = tR, {}
  for k, v in pairs(rockY) do ysum[k] = v end
  local function feature(id, share, y)
    local n = share * band
    local d = BLOCKS[id]
    tsum = tsum + n * (MN.Hits(MN.BlockH(id, mid, L), power) * swing + 0.15 + 0.5 * tR)
    for k, v in pairs(rockY) do ysum[k] = ysum[k] + n * 0.5 * v end
    for k, v in pairs(y) do ysum[k] = (ysum[k] or 0) + n * v end
  end
  for _, o in ipairs(lay.ores) do
    local d = BLOCKS[MN.B[o[1]]]
    feature(d.id, o[2], { [d.drop[1]] = 1.38, [lay.stone] = MN.ORE_STONE })
  end
  for _, o in ipairs(lay.seams) do
    local d = BLOCKS[MN.B[o[1]]]
    feature(d.id, o[2], { [d.drop[1]] = 1.5 })
  end
  local gsum = 0
  for _, g in ipairs(lay.gems) do gsum = gsum + g[2] end
  for _, g in ipairs(lay.gems) do
    local d = BLOCKS[MN.B[g[1]]]
    feature(d.id, lay.gemRate * g[2] / gsum, { [d.drop[1]] = 1 })
  end
  for k, v in pairs(ysum) do rateOf[k] = v / tsum end
  return rateOf, tR
end
local function chooseLayer(short)
  local rates, tRs = {}, {}
  -- a layer whose rock is too slow for the pick (the bot's own rule, at its middle row) is not a place to dig
  local hardAt = {}
  for L = 1, #MN.LAYERS do
    local power = m:Power(L)
    rates[L], tRs[L] = layerRates(L)
    local lay = MN.LAYERS[L]
    local id, mid = MN.B[lay.rock[1][1]], math.floor((lay.top + lay.bottom) / 2)
    hardAt[L] = tooSlow(id, mid, L, MN.Hits(MN.BlockH(id, mid, L), power))
  end
  local worst, wL, wGood = -1, nil, nil
  for g, n in pairs(short) do
    local bL, bR = nil, 0
    for L = 1, #MN.LAYERS do
      local rr = rates[L][g] or 0
      if rr > bR * 1.05 and not hardAt[L] then bL, bR = L, rr end
    end
    if bL then
      local t = n / bR
      if t > worst then worst, wL, wGood = t, bL, g end
    end
  end
  return wL or S.layer or 2, wGood
end

---------------------------------------------------------------- the strip mine: tunnels a light diameter apart, back and forth
local function bandFor(L)
  local b = S.bands[L]
  if b then return b end
  local lay = MN.Layer(L)
  local sp = 2 * m:LightRadius() + 1
  local rows = {}
  local r = lay.top + m:LightRadius() + 1
  if L == 1 then r = 4 end
  -- (the next layer's wavy top can come up to its top - 2: the tunnels stay above it)
  while r <= lay.bottom - 2 do rows[#rows + 1] = r; r = r + sp end
  if #rows == 0 then rows[1] = floor((lay.top + lay.bottom) / 2) end
  b = { rows = rows, i = 1, k = 0, lo = -60, hi = 60, dir = 1, x = 0, sp = sp }
  S.bands[L] = b
  return b
end
local function nextBand(b)
  -- the next stretch of columns: east of what was dug, then west of it; past both ends of the mine, the
  -- tunnels go between the old ones
  b.k = b.k + 1
  local w = 120
  if 60 + (b.k - 1) / 2 * w > MN.COL_MAX then b.k, b.shift = 0, ((b.shift or 0) + 1) % 2 end
  if b.k % 2 == 1 then b.lo, b.hi = 61 + (b.k - 1) / 2 * w, 60 + (b.k + 1) / 2 * w
  else b.lo, b.hi = -60 - b.k / 2 * w, -61 - (b.k / 2 - 1) * w end
  b.lo, b.hi = max(MN.COL_MIN + 2, min(b.lo, b.hi)), min(MN.COL_MAX - 2, max(b.lo, b.hi))
  b.i, b.dir = 1, 1
  b.x = b.lo
  -- a light that grew digs its tunnels further apart from here
  local lay = MN.Layer(S.layer)
  local sp = 2 * m:LightRadius() + 1
  if sp ~= b.sp or (b.shift or 0) ~= (b.rowShift or 0) then
    b.sp, b.rowShift = sp, b.shift or 0
    b.rows = {}
    local r = lay.top + m:LightRadius() + 1 + (b.shift or 0) * floor(sp / 2)
    if S.layer == 1 then r = 4 end
    while r <= lay.bottom - 2 do b.rows[#b.rows + 1] = r; r = r + sp end
    if #b.rows == 0 then b.rows[1] = floor((lay.top + lay.bottom) / 2) end
  end
end
-- one step on the tunnel: the cell the head goes to next
local function tunnelStep()
  local b = bandFor(S.layer)
  local row = b.rows[b.i]
  if b.x < b.lo or b.x > b.hi then
    -- the end of a tunnel: down to the next one, the other way
    b.i = b.i + 1
    b.dir = -b.dir
    b.x = b.dir > 0 and b.lo or b.hi
    if b.i > #b.rows then nextBand(b) end
    return
  end
  local ok, why = goTo(row, b.x)
  if why == "spot" then return end
  -- stuck (lava, bedrock): skip the cell
  if not ok then S.stuck = (S.stuck or 0) + 1 end
  b.x = b.x + b.dir
end

---------------------------------------------------------------- the camp: refine, hand in, upgrades
local function campVisit(pkey, steps)
  m:GoCamp(); run()
  S.visits = S.visits + 1
  local t = O.overhead
  for _, st in ipairs(steps) do
    local n = T:MineRefine(st[1], st[2])
    if n > 0 then t = t + O.click end
  end
  local done
  if pkey then
    local _, d = T:MineHandIn(pkey)
    done = d
    t = t + O.click
  end
  S.clock, S.camp = S.clock + t, S.camp + t
  return done
end
local function upgradeNext()
  -- the next rank of each upgrade line that the Bag pays for on top of the next goal
  local name, cost, _, _, gkey = MN.NextGoal(sv)
  for _, u in ipairs(MN.UPGRADES) do
    local rank = MN.RankOf(sv, u.key) + 1
    local pkey = u.pkeys[rank]
    if pkey then
      local def, why = MN.Project(sv, pkey)
      if def and not why then
        local vb = copyBag()
        if cost then expand(cost, vb, gkey) end
        local short = expand(MN.ProjectCost(sv, def), vb, pkey)
        if empty(short) then
          local _, steps = expand(MN.ProjectCost(sv, def), copyBag(), pkey)
          return pkey, steps
        end
      end
    end
  end
end
local function doUpgrades(visiting)
  for _ = 1, 6 do
    local pkey, steps = upgradeNext()
    if not pkey then return end
    if not visiting then m:GoCamp(); run(); S.visits = S.visits + 1; S.clock = S.clock + O.overhead; S.camp = S.camp + O.overhead; visiting = true end
    for _, st in ipairs(steps) do if T:MineRefine(st[1], st[2]) > 0 then S.clock = S.clock + O.click; S.camp = S.camp + O.click end end
    local _, d = T:MineHandIn(pkey)
    S.clock = S.clock + O.click; S.camp = S.camp + O.click
    if d then note("upgrade " .. pkey) else return end
  end
  return visiting
end

---------------------------------------------------------------- the progression run
local function stoneRecipe(L)
  local st = MN.LAYERS[max(2, L)].stone
  for _, r in ipairs(MN.REFINE) do if r.out == "mn_cutstone" and r.ins[st] then return r end end
end
local function think()
  local name, cost, _, _, pkey = MN.NextGoal(sv)
  if not name then return nil end
  S.stoneRecipe = stoneRecipe(S.layer or 2)
  local short, steps = expand(cost, copyBag(), pkey)
  S.want = short
  return name, pkey, short, steps
end
function SIM_RUN()
  S.chaseCurios = not O.nocurios
  local limit = O.hours * 3600
  note("start")
  local lastThink, lastLayerPick = -1e9, -1e9
  local name, pkey, short, steps = think()
  S.layer = 1
  local iter = 0
  -- a player who isn't perfect also stops, looks around and thinks: (1 - player) more time on top
  local idleF = 1 - (O.player or 1)
  local lastC = S.clock
  S.idle = 0
  while S.clock < limit do
    iter = iter + 1
    if idleF > 0 then
      local d = S.clock - lastC
      S.clock, S.idle = S.clock + d * idleF, S.idle + d * idleF
      lastC = S.clock
    end
    if iter % 8 == 0 or S.clock - lastThink > 30 then
      name, pkey, short, steps = think()
      lastThink = S.clock
      if not name then note("everything built"); break end
      if empty(short) then
        local from = { m.r, m.c }
        local done = campVisit(pkey, steps)
        if done then note("built " .. name) end
        doUpgrades(true)
        S.lastUp = S.clock
        m:BackToFace(); run()
        name, pkey, short, steps = think()
        if not name then note("everything built"); break end
        lastLayerPick = -1e9
      elseif S.clock - S.lastUp > 300 then
        S.lastUp = S.clock
        if doUpgrades(false) then m:BackToFace(); run() end
      end
      if S.clock - lastLayerPick > 120 then
        local L, g = chooseLayer(short)
        if L ~= S.layer then
          S.layer = L
          if O.trace then print(string.format("%7.1f min  digging in layer %d for %s", S.clock / 60, L, tostring(g))) end
        end
        lastLayerPick = S.clock
      end
    end
    if O.trace and S.clock >= (S.nextHour or 3600) then
      S.nextHour = (S.nextHour or 3600) + 3600
      print(string.format("  [hour %d] cat %d,%d in layer %d, %d blocks; this hour: digging %.0f%%, walking %.0f%%", S.clock / 3600 + 0.5,
        m.r, m.c, S.layer, sv.stats.blocks, 100 * (S.dig - (S.hDig or 0)) / 3600, 100 * (S.walk - (S.hWalk or 0)) / 3600))
      S.hDig, S.hWalk = S.dig, S.walk
    end
    -- a watchdog: five minutes without a block dug (a bot that lost its way) starts a fresh stretch of tunnels
    if sv.stats.blocks ~= S.wdBlocks then S.wdBlocks, S.wdT = sv.stats.blocks, S.clock
    elseif S.clock - (S.wdT or 0) > 300 then
      S.watchdog = (S.watchdog or 0) + 1
      S.wdT = S.clock
      nextBand(bandFor(S.layer))
      m:GoCamp(); run()
    end
    local r, c = spot()
    if r then
      local n = plan(r, c, 2)
      local ok, why
      if n then ok, why = follow(n) end
      if O.debugFrom and S.clock > O.debugFrom then print(string.format("  %.3f h spot %d,%d (%s) from %d,%d: %s %s %s", S.clock / 3600, r, c, BLOCKS[cl:Cell(r, c)].key, m.r, m.c, tostring(n), tostring(ok), tostring(why))) end
      if not n then S.noPath = (S.noPath or 0) + 1 elseif why == "spot" then S.spotInt = (S.spotInt or 0) + 1 elseif not ok then S.fail = (S.fail or 0) + 1 end
      if not ok and why ~= "spot" then
        S.miss = (S.miss or 0) + 1
        local k = key(r, c)
        S.misses[k] = (S.misses[k] or 0) + 1
        if not n or S.misses[k] >= 3 then S.ignore[k] = true end
        if O.trace and S.misses[k] >= 3 then print(string.format("  missed %d,%d from %d,%d: %s", r, c, m.r, m.c, BLOCKS[cl:Cell(r, c)].key)) end
      end
    else
      tunnelStep()
    end
    reachLog()
  end
  S.blocksDug = sv.stats.blocks
  return S
end

---------------------------------------------------------------- the sale run: one pick, its home layer
function SIM_SELL(pick, minutes, L, whet, lamp, haft)
  sv.up.pick, sv.up.whet, sv.up.lamp, sv.up.haft = pick, whet or 0, lamp or 0, haft or 0
  L = L or MN.Pick(pick).home
  S.layer = L
  local b = bandFor(L)
  for r = 0, b.rows[1] do cl:SetDug(r, b.x, true); cl:SetLadder(r, b.x, true) end
  m:Teleport(b.rows[1], b.x)
  local t0, s0, b0 = S.clock, S.secs, sv.stats.blocks
  local d0 = {}
  for k, v in pairs(S.dugN) do d0[k] = v end
  while S.clock - t0 < minutes * 60 do
    local r, c = spot()
    if r then
      local n = plan(r, c, 2)
      if not (n and follow(n)) then S.ignore[key(r, c)] = 9 end
    else
      tunnelStep()
    end
  end
  local got = {}
  for k, v in pairs(S.dugN) do if v - (d0[k] or 0) > 0 then got[k] = v - (d0[k] or 0) end end
  return S.clock - t0, S.secs - s0, sv.stats.blocks - b0, got
end
'''


def lua_table_to_dict(t):
    if t is None or isinstance(t, (int, float, str, bool)):
        return t
    try:
        keys = list(t.keys())
    except Exception:
        return t
    return {k: lua_table_to_dict(t[k]) for k in keys}


def new_bot(seed, cls, overhead=25, click=3, hours=40, trace=False, lua=None, player=1.0, skip=None, nocurios=False):
    """A fresh addon (or the given one) with the bot loaded: lua.globals().SIM_RUN() / SIM_SELL(...).
    skip: the bot's skip rule (times the swings of the layer's own pick; 1e9 digs whatever it sees)."""
    lua = lua or H.load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    o = {"seed": seed, "class": cls, "overhead": overhead, "click": click, "hours": hours, "player": player, "nocurios": nocurios,
         "trace": trace, "debugFrom": float(os.environ.get("MINE_SIM_DEBUG", 0)) * 3600 or None}
    if skip is not None:
        o["skip"] = skip
    opts = lua.table_from(o)
    if os.environ.get("MINE_SIM_PRE"):
        lua.execute(os.environ["MINE_SIM_PRE"])
    lua.execute("return function(src, o) return assert(loadstring(src, '@mine_sim'))(o) end")(BOT, opts)
    return lua


PICKS = ["Old Kobold Pick", "Miner's Pick", "Tunneler's Pick", "Dwarven Pick", "Titan-Forged Pick", "Shadowforge Pick"]


def progression(seed, cls, args):
    lua = new_bot(seed, cls, args["overhead"], args["click"], args["hours"], args["trace"], player=args["player"], nocurios=args.get("nocurios", False))
    t0 = time.time()
    S = lua.globals().SIM_RUN()
    log = [lua_table_to_dict(S.log[i]) for i in range(1, len(S.log) + 1)]
    res = {"seed": seed, "clock": S.clock, "dig": S.dig, "walk": S.walk, "camp": S.camp, "idle": S.idle or 0, "visits": S.visits,
           "blocks": S.blocksDug, "secs": S.secs, "log": log, "wall": time.time() - t0,
           "mastery": [S.mastery[i] for i in range(1, len(S.mastery) + 1)],
           "curios": [S.curios[i] for i in range(1, len(S.curios) + 1)], "newCurios": S.newCurios,
           "stuck": S.stuck or 0, "watchdog": S.watchdog or 0, "miss": S.miss or 0, "nopath": S.noPath or 0, "spotint": S.spotInt or 0, "fail": S.fail or 0}
    return res


def fmt_t(sec):
    m = sec / 60
    if m < 120:
        return "%5.0f min" % m
    return "%5.1f h  " % (m / 60)


def main():
    argv = sys.argv[1:]
    args = {"seeds": [1, 2, 3], "class": "MAGE", "hours": 40.0, "overhead": 25.0, "click": 3.0, "trace": False,
            "sell": False, "minutes": 20.0, "player": 1.0}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--seeds": args["seeds"] = [int(x) for x in argv[i + 1].split(",")]; i += 1
        elif a == "--class": args["class"] = argv[i + 1].upper(); i += 1
        elif a == "--hours": args["hours"] = float(argv[i + 1]); i += 1
        elif a == "--overhead": args["overhead"] = float(argv[i + 1]); i += 1
        elif a == "--click": args["click"] = float(argv[i + 1]); i += 1
        elif a == "--minutes": args["minutes"] = float(argv[i + 1]); i += 1
        elif a == "--player": args["player"] = float(argv[i + 1]); i += 1
        elif a == "--trace": args["trace"] = True
        elif a == "--nocurios": args["nocurios"] = True
        elif a == "--sell": args["sell"] = True
        elif a == "--layers": args["layers"] = True; args["minutes"] = 15.0 if "--minutes" not in argv else args["minutes"]
        else:
            print(__doc__); return 2
        i += 1
    if args.get("layers"):
        return layers_mode(args)
    if args["sell"]:
        return sell_mode(args)
    day = 40 * 60
    results = []
    for seed in args["seeds"]:
        r = progression(seed, args["class"], args)
        results.append(r)
        print("== seed %d (%s, player %.2f): %.1f active hours, %d blocks, %d camp visits, %.0f s wall" % (
            seed, args["class"], args["player"], r["clock"] / 3600, r["blocks"], r["visits"], r["wall"]))
        print("   time: digging %.0f%%, walking and climbing %.0f%%, at the camp %.0f%%, looking around %.0f%%; %d tunnel cells skipped, %d targets missed (%d no way, %d fell), %d restarts" % (
            100 * r["dig"] / r["clock"], 100 * r["walk"] / r["clock"], 100 * r["camp"] / r["clock"], 100 * r["idle"] / r["clock"], r["stuck"], r["miss"], r["nopath"], r["fail"], r["watchdog"]))
        prev = None
        for e in r["log"]:
            t = e["t"]
            seg = ""
            if prev is not None and t > prev["t"]:
                seg = "  (since last: %.0f blocks/min, sells for %.2f x income)" % (
                    (e["blocks"] - prev["blocks"]) / ((t - prev["t"]) / 60), (e["secs"] - prev["secs"]) / (t - prev["t"]))
            print("   %s  day %3d  %-40s%s" % (fmt_t(t), int(t // day) + 1, e["what"], seg))
            prev = e
        print("   the dug goods sell for %.2f x the cat's income per active second, on average" % (r["secs"] / max(1, r["clock"])))
    # the summary the notes quote
    keys = ["built Clay Furnace", "built Miner's Pick", "reached layer 3 The Flooded Deadmines", "built Tunneler's Pick",
            "reached layer 4 Silver Stream Mine", "built Dwarven Pick", "reached layer 5 Uldaman Excavation",
            "built Titan-Forged Pick", "reached layer 6 The Cauldron", "reached layer 7 Blackrock Depths",
            "built Shadowforge Pick"]
    print("\n== summary (active time; days at 40 minutes a day)")
    for k in keys:
        ts = []
        for r in results:
            for e in r["log"]:
                if e["what"] == k:
                    ts.append(e["t"]); break
        if ts:
            avg = sum(ts) / len(ts)
            print("   %-40s %s   day %3d   (seeds: %s)" % (k, fmt_t(avg), int(avg // day) + 1,
                                                        ", ".join(fmt_t(t).strip() for t in ts)))
        else:
            print("   %-40s not reached" % k)
    print("\n== each pick's stretch (from making it to making the next): blocks, ore and gems a minute, and what the dug goods sell for")
    for k in range(1, 7):
        rows = []
        for r in results:
            log = r["log"]
            a = log[0] if k == 1 else next((e for e in log if e["what"] == "built " + PICKS[k - 1]), None)
            b = next((e for e in log if e["what"] == "built " + PICKS[k]), None) if k < 6 else log[-1]
            if a and b and b["t"] > a["t"]:
                m = (b["t"] - a["t"]) / 60
                rows.append(((b["blocks"] - a["blocks"]) / m, (b["ore"] - a["ore"]) / m, (b["gems"] - a["gems"]) / m,
                             (b["secs"] - a["secs"]) / (m * 60), m))
        if rows:
            avg = [sum(x[i] for x in rows) / len(rows) for i in range(5)]
            print("   %-18s %5.0f min  %4.1f blocks/min  %4.1f ore/min  %4.2f gems/min  sells for %.2f x income" % (
                PICKS[k - 1], avg[4], avg[0], avg[1], avg[2], avg[3]))
    # (v2, step 6) Layer Mastery ranks to the Shadowforge Pick, and the waits between things finishing (a build, a pick,
    # an upgrade rank, a new layer or a Mastery rank)
    print("\n== Layer Mastery and the waits to the Shadowforge Pick")
    for r in results:
        end = next((e["t"] for e in r["log"] if e["what"] == "built Shadowforge Pick"), r["clock"])
        ranks = [t for t in r["mastery"] if t <= end]
        times = sorted([e["t"] for e in r["log"] if e["t"] <= end] + ranks)
        gaps = sorted(b - a for a, b in zip(times, times[1:]))
        old = sorted([e["t"] for e in r["log"] if e["t"] <= end])
        oldGaps = sorted(b - a for a, b in zip(old, old[1:]))
        if gaps:
            print("   seed %d: %d Mastery ranks; waits median %.0f min, 9 in 10 under %.0f min, longest %.0f min (without Mastery: longest %.1f h)" % (
                r["seed"], len(ranks), gaps[len(gaps) // 2] / 60, gaps[int(len(gaps) * 0.9)] / 60, gaps[-1] / 60, oldGaps[-1] / 3600))
    sells = [r["secs"] / max(1, r["clock"]) for r in results]
    print("   sells for (x income per active second)       %.2f" % (sum(sells) / len(sells)))
    # (v2, step 7) the Claim Journal's curios: how often one is dug (the bot digs over to every sparkle its light shows)
    print("\n== the Claim Journal's curios")
    for r in results:
        cs = r["curios"]
        hours = r["clock"] / 3600
        if cs:
            gaps = sorted(b - a for a, b in zip([0] + cs, cs))
            first = next((t for t in cs if t > 0), None)
            print("   seed %d: %d curios in %.1f h (%d new for the Journal), one every %.1f min; the first at %.1f min, the median wait %.1f min" % (
                r["seed"], len(cs), hours, r["newCurios"], 60 * hours / len(cs), first / 60, gaps[len(gaps) // 2] / 60))
    return 0


def layers_mode(args):
    print("== each pick in each layer down to its home, %d minutes each: blocks a minute, sells for (x income)" % args["minutes"])
    rows = {}
    for seed in args["seeds"]:
        for pick in range(1, 9):
            for L in range(1, min(9, pick + 2) + 1):
                for cfg, up in (("bare", (0, 0, 0)), ("full", (5, 3, 3))):
                    lua = new_bot(seed, args["class"])
                    t, secs, blocks, _ = lua.globals().SIM_SELL(pick, args["minutes"], L, *up)
                    rows.setdefault((pick, cfg, L), []).append((blocks / (t / 60), secs / t))
    names = {}
    lua = H.load_addon()
    for pick in range(1, 9):
        names[pick] = lua.eval("TapCatForever.MINE.PICKS")[pick].name
    for pick in range(1, 9):
        home = pick + 1
        for cfg in ("bare", "full"):
            parts = []
            for L in range(1, min(9, home + 1) + 1):
                r = rows[(pick, cfg, L)]
                parts.append("L%d %3.0f/min %5.2fx" % (L, sum(x[0] for x in r) / len(r), sum(x[1] for x in r) / len(r)))
            ratios = []
            if pick > 1:
                for i in range(len(args["seeds"])):
                    h = rows[(pick, cfg, home)][i][1]
                    ratios.append(h / max(rows[(pick, cfg, L)][i][1] for L in range(1, home)))
            tail = ("  home pays x%.2f the best easier layer (lowest seed x%.2f)" % (sum(ratios) / len(ratios), min(ratios))) if ratios else ""
            print("   %-18s %-4s %s%s" % (names[pick], cfg, "  ".join(parts), tail))
    return 0


def sell_mode(args):
    print("== selling: each pick in its home layer, %d minutes, no upgrades" % args["minutes"])
    for seed in args["seeds"]:
        for pick in range(1, 7):
            lua = new_bot(seed, args["class"])
            t, secs, blocks, got = lua.globals().SIM_SELL(pick, args["minutes"])
            got = lua_table_to_dict(got)
            ore = sum(n for k, n in got.items() if lua.eval("TapCatForever.MINE.MAT")[k].group == "ore")
            refined = lua.eval("""function(got)
              local MN = TapCatForever.MINE
              local s = 0
              for k, n in pairs(got) do
                local best = MN.SellSecs(k)
                for _, r in ipairs(MN.REFINE) do
                  local ins = 0
                  for _ in pairs(r.ins) do ins = ins + 1 end
                  if ins == 1 and r.ins[k] then best = math.max(best, MN.SellSecs(r.out) * r.n / r.ins[k]) end
                end
                s = s + best * n
              end
              return s end""")(lua.table_from(got))
            name = lua.eval("TapCatForever.MINE.PICKS")[pick].name
            print("   seed %d  %-18s %4.1f blocks/min  %4.1f ore/min  sells for %.2f x income raw, %.2f refined" % (
                seed, name, blocks / (t / 60), ore / (t / 60), secs / t, refined / t))
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
