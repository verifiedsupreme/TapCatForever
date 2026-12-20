#!/usr/bin/env python3
"""The Fargodeep Claim's pace (1.9.0, design section 6), measured on the real addon code (mocked WoW API,
see test_harness.py): a bot plays the mine the way a player does and the clock counts its active time.

  python3 tools/mine_sim.py [--seeds 1,2,3] [--class MAGE] [--hours 40] [--overhead 25] [--click 3] [--player 1] [--trace] [--nocurios]
                            [--nostars] [--nostops] [--stay 600] [--nodiggers] [--notown] [--away H --session S] [--income G]
                            [--json out.json]
      (MINE_SIM_PRE="lua" runs a line of Lua first, to try other numbers without editing the game)
  python3 tools/mine_sim.py --report a.json,b.json        (the summary of runs kept with --json)
      The progression run, one per seed. The bot:
        - digs with single clicks (one click is one swing, as holding is), walks, climbs and falls with the
          real Miner (Mine.lua), so walking, climbing, ladders and falls cost the real time; (1.9.1, M7) a ladder is one of the
          cat's own (MineClimb.lua), made 25 from 5 of its profession's material when it runs out, and the material comes in
          as its profession would gather it; the run prints the ladders hung, made and the material they took;
        - strip-mines the layer it chose: tunnels a light diameter apart (2 x the helmet lamp's radius + 1),
          back and forth, so every cell is seen once, and stays above the next layer's wavy top: it goes to
          a new layer only when its goal needs that layer's goods (so a layer's day is when a goal takes the
          bot there; a player who digs down for a look reaches it sooner);
        - sees what a player sees: cells in the helmet lamp's light (and the kobold burrow its candles light; with the Assay Office,
          ore glinting out to its ore sight, m:SightRadius()), and digs
          over to every ore, seam, gem, rare node and chest in the light that it does not find too slow
          (its own rule, kept from the 1.9.0 "Too hard for your pick" the game no longer has: a block that
          takes 2.5 times the swings, or more, of the pick made for its layer, two layers too deep), and
          to the Clay and Gravel blocks while a goal still needs them, then on along each vein; it never
          picks a layer to dig in whose rock is that slow for its pick (so the measured pace did not move
          when the game dropped the label: a block now just takes its real swings);
        - (v2, step 7) digs over to every Claim Journal curio whose sparkle its light shows (--nocurios: it leaves them),
          and counts the curios it digs up (a new one for the Journal, or an Old Curio);
        - (V7, the balance pass) plays on past the Shadowforge Pick: the Deep Anvil, the Magmaforged Pick, the Core
          Splitter and the Deep picks (NEXT has no end), digging in the Deeps down to two under its pick's home; reforges
          Forge Stars at the proposal's pace (9 with the Shadowforge Pick, then every retired pick's three in the stretch
          after it; --nostars: none); keeps a Cart Stop where each stretch of tunnels starts and rides to the one nearest
          a far target (--nostops: none); counts Layer Mastery ranks, the layer TapCoins and the save's size;
        - works toward the goal the NEXT card shows (MN.NextGoal): it digs in the layer that gives the
          goal's slowest good fastest, and stays there at least --stay seconds (10 minutes; 0: it chooses again every
          2 minutes, as before the waits review) while that good is still wanted, goes to camp (Go to camp, 2 s) once the Bag can finish it,
          refines what it needs ("Make all" a recipe), hands it in and goes Back to the face (2 s);
        - makes the Whetstone, Helmet Lamp and Strong Haft ranks when its Bag can pay for them on top of
          the next goal (on a camp visit, or a visit of their own at most every 5 minutes);
        - pays --overhead seconds of player time a camp visit (opening the card, reading) and --click
          seconds a click there (Make all, Hand in);
        - (1.9.1, M8) does First steps (a candle once it has one, Go up to Gilly), takes the diggers' haul and buys their
          upgrades on every visit to Gilly (the cheapest first, over the next goal's gold), and makes decor for the next town
          stage from what the Bag has over the next goal (mine goods only; --notown: none). With --away H --session S the
          cat is away H hours after every S active hours (its income and the diggers work on; --nodiggers: none hired);
          (M8 review) --income G: the cat's spots earn G Trade Gold a second before Renown (default: none, and the cat earns
          the floor, MN.SELL_FLOOR, as a cat with ten first spots does; its costs are priced at the floor below it), and
          while a goal waits on its Trade Gold the bot sells its leftovers to Gilly, at most every 5 minutes;
        - with --player p below 1, plays like a player who is not a perfect strip-miner: it notices only a
          share p of the ore, seams and gems its light shows (fixed per cell), and spends (1 - p) more time
          on top of all it does (stopping, looking around). The notes quote p = 1 (the careful bot) and
          p = 0.85 (a typical player).
      Prints the active time (and days at 40 minutes a day) of each goal, pick, upgrade, Forge Star, new layer, First step,
      town stage, decor piece and digger upgrade,
      and the Trade Gold the dug goods sell for, in seconds of the cat's income per active second
      (design 7.3 had about a third; since the developer's selling choice, about 0.03 at the start and 1.3 in the Deeps); then each
      pick's stretch, the waits between things finishing, the curios, the TapCoins, (M8) the first hour, the mine against
      by-hand gathering with the diggers' share, the town bonus (when each stage came, what it added to the spots' Trade Gold,
      Renown at a sale) and the waits on Trade Gold, a model of the Deep picks past
      the run (fitted to its Deeps from 3 on) and the save. A run of 150 active hours (to Deep 13 to 15)
      takes about 10 to 20 minutes of wall time.

  python3 tools/mine_sim.py --sell [--seeds 1,2] [--minutes 20]
      For each pick: a bot with that pick (no upgrades) strip-mines its home layer for --minutes and
      digs over to all ore and gems in the light. Prints blocks a minute, ore a minute and what the
      goods sell for per active second, raw and with everything that can be smelted, fired or cut
      sold as bars and goods (1.25 x what went in).

  python3 tools/mine_sim.py --layers [--seeds 1,2] [--minutes 15] [--picks 1-8]
      (v2, deeper layers sell for more) For each pick, with no upgrades, with every upgrade (a full Whetstone, Helmet
      Lamp and Strong Haft, and the Assay Office's ore sight the account can have with that pick: none before the
      Shadowforge Pick, level 1 with it, level 3 from the Magmaforged Pick on, assay_for) and with every upgrade, full
      Mastery in every layer and 20 Forge Stars ("max"): the bot
      strip-mines each layer from nine above the pick's home to one under it for --minutes. Prints blocks a minute and
      what the dug goods sell for (x the cat's income per active second) in each, how much more the home layer pays
      than the best layer above that still takes two swings or more (the swings with that run's power), the best
      one-swing layer above, and the most any seed got with ore smelted into bars first. MN.SELL_LAYER is set from this
      (the developer's selling choice, "Deeper pays more"): the Shadowforge Pick's home about 1 x income, home at least
      as much as any multi-swing layer above for the first seven picks, and nothing over by-hand gathering clicks (about
      8.4 x from day 5) at any depth with any pick; --class WARRIOR (a Mining-family class, 10% faster swings) is the
      worst case: about 8.1 at the most.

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
local S = { clock = 0, dig = 0, walk = 0, camp = 0, visits = 0, clicks = 0, blocks = 0, secs = 0, secsR = 0, ore = 0, gems = 0, dugN = {},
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

-- (V7 review) what a good sells for at its best, made into what pays most first ("Make all" costs a click): its
-- own price, or a one-good recipe's (an ore's bar, a Deep's bar, a stone's Cut Stone), whichever is more
local REFINED = {}
local function refinedSecs(key, pick)
  local c = REFINED[pick]
  if not c then c = {}; REFINED[pick] = c end
  local v = c[key]
  if v then return v end
  v = MN.SellSecs(key, pick)
  local function try(r)
    if r and r.ins[key] then
      local ins = 0
      for _ in pairs(r.ins) do ins = ins + 1 end
      if ins == 1 then v = math.max(v, MN.SellSecs(r.out, pick) * r.n / r.ins[key]) end
    end
  end
  for _, r in ipairs(MN.REFINE) do try(r) end
  local k, kind = MN.DeepOf(key)
  if k and kind == "ore" then try(MN.REFINE_BY_KEY["bar_d" .. k]) end
  if k and kind == "stone" then try(MN.REFINE_BY_KEY["cut_d" .. k]) end
  c[key] = v
  return v
end
SIM_REFINED = refinedSecs

-- every drop, counted (what it all sells for, in seconds of income)
local give = MN.Miner.Give
MN.Miner.Give = function(self, key, n, r, c)
  if n and n > 0 and MN.MAT[key] then
    S.dugN[key] = (S.dugN[key] or 0) + n
    S.secs = S.secs + MN.SellSecs(key, sv.up.pick) * n   -- (v2 review) what it sells for with the pick it was dug with
    S.secsR = S.secsR + refinedSecs(key, sv.up.pick) * n
    local g = MN.MAT[key].group
    if g == "ore" then S.ore = S.ore + n elseif g == "gems" then S.gems = S.gems + n end
  end
  return give(self, key, n, r, c)
end
-- (1.9.1, M4) Trade Gold and the diggers. The cat's spots earn its income (the floor, MN.SELL_FLOOR a second, for the bot's
-- new cat) while it plays and while it is away (O.away hours after every O.session active hours; none by default); the
-- builds and upgrades take their Trade Gold from it (paid when the last goods are in), and so do the diggers. The game's
-- clock (TCF.ProfNow, which the diggers count by) is the bot's: its active time plus the time away.
S.away, S.goldT, S.digTaken, S.digSecs, S.digSecsR, S.digSpent, S.digLog, S.digN = 0, 0, 0, 0, 0, 0, {}, {}
local EPOCH = 1700000000
T.ProfNow = function() return EPOCH + S.clock + S.away end
-- (M8 review) O.income: the cat's spots earn that a second (TCF:GatherIncome), and the gold costs follow the game's rule
-- (the floor below it); without it the cat earns the floor
if O.income then T.GatherIncome = function() return O.income end end
local function credit()
  local now = S.clock + S.away
  local dt = now - S.goldT
  if dt > 0 then
    local st = T:ProfState()
    -- (1.9.1, M6) the spots' Trade Gold comes through TCF:EarnGold, with the town bonus; the costs are sized without it
    local inc = dt * (O.income and O.income * T:MineSellMult() or T:MineIncomeNow())
    local mult = T.MineTownMult and T:MineTownMult() or 1
    st.gold = st.gold + inc * mult
    -- (1.9.1, M8) what the town bonus added to the spots' Trade Gold (S.townGold of S.baseGold)
    S.baseGold, S.townGold = (S.baseGold or 0) + inc, (S.townGold or 0) + inc * (mult - 1)
    S.goldT = now
  end
end
local handIn = T.MineHandIn
T.MineHandIn = function(self, pkey) credit(); return handIn(self, pkey) end
-- the cat has the Trade Gold a project takes now (the bot does not go up to hand in what it cannot finish)
local function goldReady(pkey)
  local def = pkey and MN.PROJECTS[pkey]
  if not def then return true end
  credit()
  return T:ProfState().gold >= T:MineProjectGold(sv, def)
end
local DIGON = O.diggers ~= false
-- the Trade Gold the next goal and every upgrade line's next rank take: the diggers get only what is over it
local function goldReserve()
  local r = 0
  local _, _, _, _, pkey = MN.NextGoal(sv)
  local def = pkey and MN.PROJECTS[pkey]
  if def then r = r + T:MineProjectGold(sv, def) end
  for _, u in ipairs(MN.UPGRADES) do
    local pk = u.pkeys[MN.RankOf(sv, u.key) + 1]
    if pk then r = r + T:MineProjectGold(sv, MN.PROJECTS[pk]) end
  end
  return r
end
-- their layer: the one where the crew digs the most of what the goal is short of (the deepest allowed when nothing is)
local function digLayerFor(want)
  local top = MN.DigMaxLayer(sv)
  local best, bL = 0, nil
  for L = 1, top do
    local y = MN.DigYield(L)
    if y then
      local v = 0
      for _, g in ipairs(y.list) do if want and (want[g[1]] or 0) > 0 then v = v + g[2] end end
      v = v * MN.DigRate(sv, L)
      if v > best then best, bL = v, L end
    end
  end
  return bL
end
-- at Gilly's (a camp visit): take the haul, buy what the Trade Gold over the reserve pays for (the cheapest first, as an
-- idle player does), and send them where the goal's goods are
local note   -- (below)
local function diggers()
  if not DIGON then return end
  credit()
  T:MineDiggersUpdate()
  local d = sv.dig
  if d then
    for key, n in pairs(d.haul) do
      S.digSecs = S.digSecs + MN.SellSecs(key, sv.up.pick) * n
      S.digSecsR = S.digSecsR + refinedSecs(key, sv.up.pick) * n
      S.digN[key] = (S.digN[key] or 0) + n
    end
  end
  S.digTaken = S.digTaken + T:MineDigTake()
  for _ = 1, 30 do
    local best, bk = math.huge, nil
    for _, k in ipairs(MN.DIG_KINDS) do
      local g, _, why = T:MineDigCost(k, sv)
      if not why and g < best then best, bk = g, k end
    end
    if not bk or T:ProfState().gold - best < goldReserve() then break end
    if not T:MineDigBuy(bk) then break end
    S.digSpent = S.digSpent + best
    S.digLog[#S.digLog + 1] = { S.clock, bk, MN.DigRank(sv, bk) }
    note("digger " .. bk .. " " .. MN.DigRank(sv, bk))   -- (1.9.1, M8) a purchase is something finished too
  end
  if MN.DigRank(sv, "hire") > 0 then T:MineDigSetLayer(digLayerFor(S.want)) end
end
-- (v2, step 6) each Layer Mastery rank, timed (the waits between things finishing count them)
S.mastery, S.masteryInfo = {}, {}
local mastered = MN.Miner.Mastered
MN.Miner.Mastered = function(self, L, r, c)
  local before = MN.MasteryRankOf(MN.MasteryBlocks(sv, L))
  mastered(self, L, r, c)
  local after = MN.MasteryRankOf(MN.MasteryBlocks(sv, L))
  if after > before then
    S.mastery[#S.mastery + 1] = S.clock
    S.masteryInfo[#S.masteryInfo + 1] = { S.clock, L, after }
  end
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
-- (V7) the layer TapCoins paid, timed (the endless part's TapCoins: the Magma Halls, the Molten Core and the Deeps)
S.coins = {}
local payLayer = T.MinePayLayer
if payLayer then
  T.MinePayLayer = function(TT, L)
    local paid = payLayer(TT, L)
    if paid and paid > 0 then S.coins[#S.coins + 1] = { S.clock, L, paid } end
    return paid
  end
end
note = function(what)
  S.log[#S.log + 1] = { t = S.clock, what = what, blocks = sv.stats.blocks, secs = S.secs, pick = sv.up.pick, ore = S.ore, gems = S.gems,
    walk = S.walk, dig = S.dig, camp = S.camp, stars = MN.StarTotal(sv), kb = MN.SaveSize(sv) / 1024, rides = S.rides,
    stops = MN.StopCount(sv), placed = S.stopsPlaced, noride = S.noRideWhy and S.noRideWhy.none or 0 }
  if O.trace then print(string.format("%7.1f min  %s", S.clock / 60, what)) end
end

-- (1.9.1, M8) First steps and the town: each First step's time (a "first step" line in the log), and each town stage
S.firstT, S.townT = {}, {}
local function firstLog()
  if S.firstDone then return end
  local f = MN.FirstState(sv)
  if not f then return end
  for i, c in ipairs(MN.FIRST) do
    if not S.firstT[c.key] and MN.FirstCheck(T, sv, i) then S.firstT[c.key] = S.clock; note("first step " .. c.key) end
  end
  if f.done then S.firstDone = S.clock; note("first steps done") end
end
local function townLog()
  local st = MN.TownStage(sv)
  if st > (S.townSt or 1) then
    for i = (S.townSt or 1) + 1, st do S.townT[#S.townT + 1] = { S.clock, i }; note("town " .. MN.TOWN[i].name) end
    S.townSt = st
  end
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
-- (V7) the layers the bot looks at: the named ones, and the Deeps down to two under its pick's home
local function lastL()
  local p = MN.Pick(sv.up.pick) or MN.PICKS[1]
  return max(#MN.LAYERS, p.home + 2)
end
local function reachLog()
  local deep = MN.LayerOfRow(max(0, tonumber(sv.stats.deepest) or 0)) + 1
  for L = 2, max(#MN.LAYERS, deep) do
    if sv.reached[L] and not S.made["layer" .. L] then
      S.made["layer" .. L] = true
      if L > MN.NAMED then note("reached Deep " .. (L - MN.NAMED)) else note("reached layer " .. L .. " " .. MN.LAYERS[L].name) end
    end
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
-- (1.9.1, M7) a ladder is one of the cat's own (MineClimb.lua): it makes 25 from 5 of its profession's material by itself when
-- out. The bot's profession gathers that material while it plays: when the cat has no ladders and nothing to make them from,
-- 5 more come in (S.ladMatIn counts them), as a player's cloth, leather or ore spot would have brought
local LK = MN.LadderKind(T)
local function hang(r, c)
  if T:MineLadders() < 1 and T:MineLadderMakeable() < 1 then
    bag()[LK.mat] = (bag()[LK.mat] or 0) + MN.LADDER_AUTO_MAT
    S.ladMatIn = (S.ladMatIn or 0) + MN.LADDER_AUTO_MAT
  end
  return m:Place("ladder", r, c)
end
-- into an open cell next to the cat (a ladder first where the cat climbs, or where nothing would hold it)
local function stepTo(r, c)
  if r < m.r then
    if not cl:Ladder(m.r, m.c) and not cl:Ladder(r, c) then
      -- in water (no ladder goes there) the ladder goes into the cell above
      if cl:Cell(m.r, m.c) == 0 and m.r >= 0 then hang(m.r, m.c) elseif r >= 0 then hang(r, c) end
    end
  elseif r == m.r and r >= 0 then
    if not MN.Solid(cl:Cell(r + 1, c)) and not cl:Ladder(r, c) and not cl:Ladder(r + 1, c) and cl:Cell(r, c) == 0 then hang(r, c) end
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
  -- (V7) the endless width: the window is clamped to what the keys hold (MN.COL_MIN / MAX are the 1.9.0 box, and a
  -- target past them folded onto the cat's own cell: an endless loop that never moved the clock)
  local clo, chi = max(MN.KEY_COL_MIN, min(c0, tc) - margin), min(MN.KEY_COL_MAX, max(c0, tc) + margin)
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
local function key(r, c) return MN.CellKey(r, c) end   -- (V7) the endless width: a cell key with no clash
-- the nearest wanted cell in the light, or nil. (the ceiling review) With the Assay Office ore glints past the light,
-- out to m:SightRadius() (UI_Mine.lua draws ore only, kind "ore"), and the bot digs over to it as a player does
local function spot()
  -- (final review) First steps: once its Copper Ore is in, the goal card's next step is the burrow's chest, and a player
  -- who follows Show me goes straight there (the bot found it only when it came within 12 cells, 26 to 49 minutes on
  -- some seeds)
  if S.chaseCurios and MN.FirstActive(sv) then
    local f = MN.FirstState(sv)
    local lm = MN.LANDMARK_BY_KEY and MN.LANDMARK_BY_KEY.burrow
    if f and not f.chest and lm and (tonumber(f.copper) or 0) >= MN.FIRST_BY_KEY.copper.need then
      local r, c = lm.r + lm.chest[1], lm.c + lm.chest[2]
      if cl:Cell(r, c) == MN.B.chest and not S.ignore[key(r, c)] then return r, c end
    end
  end
  local lr = m:LightRadius()
  local sr = m.SightRadius and m:SightRadius() or lr
  local best, br, bc = huge, nil, nil
  local R = ceil(sr)
  for dr = -R, R do
    for dc = -R, R do
      local r, c = m.r + dr, m.c + dc
      local d2 = dr * dr + dc * dc
      local seen = d2 <= lr * lr
      if not seen and d2 <= sr * sr then local d = BLOCKS[cl:Cell(r, c)]; seen = d ~= nil and d.kind == "ore" end
      if r >= 0 and seen and not S.ignore[key(r, c)] and wanted(r, c) then
        local d = abs(dr) + abs(dc)
        if d < best then best, br, bc = d, r, c end
      end
    end
  end
  -- the lit kobold burrow: its chest can be seen from further away ((1.9.1) its candles light it)
  if not br then
    for _, lm in ipairs(MN.LANDMARKS) do
      if lm.lit or lm.candles then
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
-- to (tr, tc), through the rock where needed; long ways go through the camp (Go to camp is free), or (V7) a ride to the
-- Cart Stop nearest the target
local rideNear
local function goTo(tr, tc)
  local rode = false
  for _ = 1, 30 do
    if m.r == tr and m.c == tc then return true end
    -- (V7) one ride a trip at most, and no Go to camp after it
    if not rode then rode = rideNear(tr, tc) end
    if m.r == tr and m.c == tc then return true end
    local far = abs(tr - m.r) + abs(tc - m.c)
    if far > 60 and tr < m.r - 10 and not rode then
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
local MADE0 = {}
for _, r in ipairs(MN.REFINE) do MADE0[r.out] = MADE0[r.out] or {}; table.insert(MADE0[r.out], r) end
-- (V7) the Deeps' recipes are made when first asked for: a Deep's bars from its ore, and Cut Stone from the stone of
-- every Deep down to the one under the pick's home
local MADE = setmetatable({}, { __index = function(_, mat)
  local l = MADE0[mat]
  local k, kind = MN.DeepOf(mat)
  if k and kind == "bar" then return { MN.REFINE_BY_KEY["bar_d" .. k] } end
  if mat == "mn_cutstone" then
    local deep = lastL() - MN.NAMED
    if deep < 1 then return l end
    S.cutCache = S.cutCache or {}
    local c = S.cutCache[deep]
    if not c then
      c = {}
      for _, r in ipairs(l) do c[#c + 1] = r end
      for d = 1, deep do c[#c + 1] = MN.REFINE_BY_KEY["cut_d" .. d] end
      S.cutCache[deep] = c
    end
    return c
  end
  return l
end })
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
-- (V7) the cost's goods in a fixed order (MN.MATS keeps only the fixed list: a Deep's goods are made when asked for)
local ORDER = {}
for i, mm in ipairs(MN.MATS) do ORDER[mm.key] = i end
local keys = {}
local function costKeys(cost)
  local n = 0
  for k in pairs(cost) do n = n + 1; keys[n] = k end
  for i = n + 1, #keys do keys[i] = nil end
  table.sort(keys, function(a, b)
    local x, y = ORDER[a] or 1e6, ORDER[b] or 1e6
    if x ~= y then return x < y end
    return a < b
  end)
  local out = {}
  for i = 1, n do out[i] = keys[i] end
  return out
end
local function expand(cost, vb, pkey)
  local short, steps = {}, {}
  local ks = costKeys(cost)
  for _, k in ipairs(ks) do
    local n = cost[k] - (pkey and MN.Paid(sv, pkey, k) or 0)
    if n > 0 and not (MN.MAT[k] and MADE[k]) then take(vb, short, k, n) end
  end
  for _, k in ipairs(ks) do
    local n = cost[k] - (pkey and MN.Paid(sv, pkey, k) or 0)
    if n > 0 and MN.MAT[k] and MADE[k] then produce(vb, short, steps, k, n, 0) end
  end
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
    local dk = MN.DropKey(d, L)   -- (V7) a Deep's rock drops that Deep's own stone
    rockY[dk] = (rockY[dk] or 0) + f * d.drop[2]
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
    feature(d.id, o[2], { [MN.DropKey(d, L)] = 1.38, [lay.stone] = MN.ORE_STONE })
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
  local top = lastL()
  for L = 1, top do
    local power = m:Power(L)
    rates[L], tRs[L] = layerRates(L)
    local lay = MN.Layer(L)
    local id, mid = MN.B[lay.rock[1][1]], math.floor((lay.top + lay.bottom) / 2)
    hardAt[L] = tooSlow(id, mid, L, MN.Hits(MN.BlockH(id, mid, L), power))
  end
  local worst, wL, wGood = -1, nil, nil
  for g, n in pairs(short) do
    local bL, bR = nil, 0
    for L = 1, top do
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
  -- (the developer's waits) once both passes of the 1,024 columns round the shaft are dug, the tunnels go on east into
  -- fresh rock (the mine has no edge): before, a layer the bot came back to for a Forge Star had every tunnel dug, and
  -- it walked the old tunnels at about 9 blocks a minute (one star took two hours)
  if b.free then
    b.lo = b.freeAt
    b.hi = b.lo + w - 1
    b.freeAt = b.hi + 1
    b.i, b.dir, b.x = 1, 1, b.lo
    return
  end
  if 60 + (b.k - 1) / 2 * w > MN.COL_MAX then
    if (b.shift or 0) == 1 then
      b.free, b.freeAt = true, MN.COL_MAX - 1
      b.k = b.k - 1
      return nextBand(b)
    end
    b.k, b.shift = 0, ((b.shift or 0) + 1) % 2
  end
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
local placeStop   -- (V7, below)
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
  if ok then placeStop() end
  -- stuck (lava, bedrock): skip the cell
  if not ok then S.stuck = (S.stuck or 0) + 1 end
  b.x = b.x + b.dir
end

---------------------------------------------------------------- (V7) Forge Stars: the goal is a star while the bot is behind its quota
-- The proposal's pace model: the first six retired picks' 18 stars come half in the Magmaforged Pick's stretch and half
-- in the Core Splitter's; from then on every retired pick's three stars are reforged in the stretch after it. So with
-- the Shadowforge Pick in hand the bot reforges 9 stars, and from the Magmaforged Pick on every star of its retired picks.
-- O.stars = false leaves the stars alone.
local function starQuota(cur)
  if cur <= 5 then return 0 end
  if cur == 6 then return 9 end
  return MN.STARS_PER_PICK * (cur - 1)
end
local function goal()
  if O.stars ~= false and MN.CampLevel(sv, "anvil") >= 1 then
    local _, cur = MN.PickOf(sv)
    if MN.StarTotal(sv) < starQuota(cur) then
      local i, j = MN.NextStar(sv)
      local def = i and MN.StarDef(i, j)
      if def then return def.name, def.cost, def.pkey end
    end
  end
  local name, cost, _, _, pkey = MN.NextGoal(sv)
  return name, cost, pkey
end

---------------------------------------------------------------- (V7) Cart Stops: once the Deep Anvil stands the bot keeps one where each stretch of
-- tunnels starts (up to MN.STOP_MAX; when all are out it picks up the one it used longest ago), pays for them from what the
-- Bag has left over the next goal, and rides to the stop nearest a far target first. O.stops = false leaves them alone.
S.stopUsed, S.stopsPlaced, S.rides = {}, 0, 0
local function stopsOn() return O.stops ~= false and MN.StopsOpen(sv) end
local function nearestStop(tr, tc)
  local best, bi = huge, nil
  for i = 1, MN.StopCount(sv) do
    local r, c = MN.StopAt(sv, i)
    if r and MN.StopHeld(m, i) then
      local d = abs(r - tr) + abs(c - tc)
      if d < best then best, bi = d, i end
    end
  end
  return bi, best
end
-- (V7 review) why a far trip took no ride, counted: S.noRideWhy = { far, none, camp, fail }
S.noRideWhy = { far = 0, none = 0, camp = 0, fail = 0 }
rideNear = function(tr, tc)
  if not stopsOn() or m.r < 0 then return false end
  local far = abs(tr - m.r) + abs(tc - m.c)
  if far <= 60 then return false end
  if S.noRide and S.clock < S.noRide then return false end
  local i, d = nearestStop(tr, tc)
  local W = S.noRideWhy
  -- only a stop near the target (each stretch of tunnels has one where it starts): from a stop far off the bot could
  -- find no way on through still lava and ride back there again and again
  if not i or d > 150 then W.none = W.none + 1; return false end
  if d + 30 >= far then W.far = W.far + 1; return false end
  -- (the camp is nearer the target: goTo's Go to camp does better)
  if tr < m.r - 10 and abs(tr + 1) + abs(tc - MN.CAMP_COL) <= d then W.camp = W.camp + 1; return false end
  local r, c = MN.StopAt(sv, i)
  S.stopUsed[MN.CellKey(r, c)] = S.clock
  if not m:Ride(i) then W.fail = W.fail + 1; return false end
  run()
  S.rides = S.rides + 1
  return true
end

-- a stop where the cat stands when none is within 80 cells (the oldest picked up first when all are out)
placeStop = function()
  if not stopsOn() or m.r < 0 or m:Busy() then return end
  local i, d = nearestStop(m.r, m.c)
  if i and d <= 80 then return end
  if not m:Supported(m.r, m.c) or cl:Item(m.r, m.c) or cl:Ladder(m.r, m.c) then return end
  local mats, cost = bag(), MN.STOP.cost
  -- (V7 review) with all 12 out, the one picked up pays for the new one: the Bag need not hold a stop's goods (the bot's
  -- Thorium Bars ran out past the Obsidian Pick, so it moved no stop from there on and walked ever further)
  if MN.StopCount(sv) < MN.STOP_MAX then
    for k, n in pairs(cost) do if (mats[k] or 0) < n then return end end
  end
  if MN.StopCount(sv) >= MN.STOP_MAX then
    local oi, ot = nil, huge
    for j = 1, MN.StopCount(sv) do
      local r, c = MN.StopAt(sv, j)
      local t = S.stopUsed[MN.CellKey(r, c)] or 0
      if t < ot and MN.StopHeld(m, j) then oi, ot = j, t end
    end
    if not oi then return end
    local r, c = MN.StopAt(sv, oi)
    local fr, fc = m.r, m.c
    if not m:Ride(oi) then return end
    run()
    m:PickUp(r, c)
    S.clock = S.clock + O.click
    m:BackToFace(); run()
    if m.r ~= fr or m.c ~= fc then return end
  end
  if m:Place("stop", m.r, m.c) then
    S.stopsPlaced = S.stopsPlaced + 1
    S.stopUsed[MN.CellKey(m.r, m.c)] = S.clock
    S.clock = S.clock + O.click
  end
end
-- at the camp: a stop's goods made from what the Bag has over the next goal, when the Bag can't pay for one
local function stopKit()
  if not stopsOn() then return 0 end
  local mats, c = bag(), MN.STOP.cost
  local ok = true
  for k, n in pairs(c) do if (mats[k] or 0) < n then ok = false end end
  if ok then return 0 end
  local vb = copyBag()
  local _, cost, gkey = goal()
  if cost then expand(cost, vb, gkey) end
  local short, steps = expand(c, vb)
  if not empty(short) then return 0 end
  local t = 0
  for _, st in ipairs(steps) do if T:MineRefine(st[1], st[2]) > 0 then t = t + O.click end end
  return t
end

-- (1.9.1, M8) the town: decor for the next stage that needs it (O.town = false: none), made at a camp visit from what the
-- Bag has over the next goal (the cheapest piece it pays for, by what its goods sell for; mine goods only, so no herbs or
-- fish), as a player who wants the next town bonus does. Builds, stops and the Deeps come on their own.
local function townDecor()
  if O.town == false then return 0 end
  local st = MN.TownStage(sv)
  local nx = MN.TOWN[st + 1]
  if not nx or not nx.decor then return 0 end
  local t = 0
  for _ = 1, 4 do
    if MN.DecorCount(sv) >= nx.decor then break end
    local _, gcost, gkey = goal()
    local best, bestV, bestSteps
    for _, d in ipairs(MN.DECOR) do
      local def, why = MN.Project(sv, d.pkey)
      local mineOnly = true
      for k in pairs(d.cost) do if not MN.MAT[k] then mineOnly = false end end
      if def and not why and mineOnly then
        local vb = copyBag()
        if gcost then expand(gcost, vb, gkey) end
        local short = expand(d.cost, vb, d.pkey)
        if empty(short) then
          local v = 0
          for k, n in pairs(d.cost) do v = v + refinedSecs(k, sv.up.pick) * n end
          if not bestV or v < bestV then
            local _, steps = expand(d.cost, copyBag(), d.pkey)
            best, bestV, bestSteps = d, v, steps
          end
        end
      end
    end
    if not best then break end
    for _, stp in ipairs(bestSteps) do if T:MineRefine(stp[1], stp[2]) > 0 then t = t + O.click end end
    local _, d = T:MineHandIn(best.pkey)
    t = t + O.click
    if not d then break end
    note("decor " .. best.name)
  end
  return t
end
---------------------------------------------------------------- the camp: refine, hand in, upgrades
local function campVisit(pkey, steps)
  m:GoUp(); run()   -- (1.9.1) Go up: to Gilly's stall, where the hand-ins, the diggers and the sales are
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
  t = t + stopKit()
  diggers()
  t = t + townDecor()
  S.clock, S.camp = S.clock + t, S.camp + t
  return done
end
local function upgradeNext()
  -- the next rank of each upgrade line that the Bag pays for on top of the next goal
  local name, cost, gkey = goal()
  for _, u in ipairs(MN.UPGRADES) do
    local rank = MN.RankOf(sv, u.key) + 1
    local pkey = u.pkeys[rank]
    if pkey then
      local def, why = MN.Project(sv, pkey)
      if def and not why then
        local vb = copyBag()
        if cost then expand(cost, vb, gkey) end
        local short = expand(MN.ProjectCost(sv, def), vb, pkey)
        if empty(short) and goldReady(pkey) then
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
    if not visiting then
      m:GoUp(); run(); S.visits = S.visits + 1; S.clock = S.clock + O.overhead; S.camp = S.camp + O.overhead; visiting = true
      diggers()   -- (1.9.1, M8) at Gilly's anyway: the haul and the diggers' page, as a player sees them on every visit
    end
    for _, st in ipairs(steps) do if T:MineRefine(st[1], st[2]) > 0 then S.clock = S.clock + O.click; S.camp = S.camp + O.click end end
    local _, d = T:MineHandIn(pkey)
    S.clock = S.clock + O.click; S.camp = S.camp + O.click
    if d then note("upgrade " .. pkey) else return visiting end
  end
  return visiting
end

-- (1.9.1, M8) a candle placed once the cat has one (First steps asks for it; the burrow's chest gives ten)
local function candle()
  if S.candled or (bag().mn_candle or 0) < 1 then return end
  if m:Busy() or m:PlacedAt(m.r, m.c) or m:CantPlace("candle", m.r, m.c) then return end
  S.candled = m:Place("candle", m.r, m.c)
end

---------------------------------------------------------------- the progression run
local function stoneRecipe(L)
  local lay = MN.Layer(max(2, L))
  if lay.deep then return MN.REFINE_BY_KEY["cut_d" .. lay.deep] end
  local st = lay.stone
  for _, r in ipairs(MN.REFINE) do if r.out == "mn_cutstone" and r.ins[st] then return r end end
end
local function think()
  local name, cost, pkey = goal()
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
    -- (1.9.1, M4) away: O.away hours after every O.session active hours (the cat's spots and the diggers work on)
    if (O.away or 0) > 0 and S.clock >= (S.nextAway or (O.session or 1) * 3600) then
      S.nextAway = (S.nextAway or (O.session or 1) * 3600) + (O.session or 1) * 3600
      T:MineDiggersUpdate()
      S.away = S.away + O.away * 3600
    end
    if idleF > 0 then
      local d = S.clock - lastC
      S.clock, S.idle = S.clock + d * idleF, S.idle + d * idleF
      lastC = S.clock
    end
    if iter % 8 == 0 or S.clock - lastThink > 30 then
      name, pkey, short, steps = think()
      lastThink = S.clock
      if not name then note("everything built"); break end
      -- (1.9.1, M8) the time the goods were ready but the Trade Gold was not (the bot digs on meanwhile)
      if empty(short) and not goldReady(pkey) then
        if not S.gwSince then S.gwSince = S.clock end
        -- (M8 review) a cat with little income sells its leftovers to Gilly meanwhile (Go up and back, a visit's overhead)
        if O.income and S.clock - (S.lastSell or -1e9) >= 300 then
          S.lastSell = S.clock
          local g, n = T:MineSellLeftovers()
          S.clock = S.clock + (O.overhead or 25)
          if n > 0 then S.sold, S.soldGold = (S.sold or 0) + n, (S.soldGold or 0) + g; note("sold leftovers " .. n) end
        end
      elseif S.gwSince then
        S.goldWait = (S.goldWait or 0) + S.clock - S.gwSince
        S.goldWaits = (S.goldWaits or 0) + 1
        S.gwLong = max(S.gwLong or 0, S.clock - S.gwSince)
        S.gwSince = nil
      end
      if empty(short) and goldReady(pkey) then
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
        -- (the waits review) a player stays in a layer a while (O.stay seconds, --stay, 10 minutes) while its good is
        -- still wanted: the bot chose again every 2 minutes, and with two goods about as slow as each other (a pick's
        -- home stone and the bars from the layer under it) it went back and forth about 8 times an active hour,
        -- walking between the two faces (up to 40% of an hour), which stretched the waits it measured
        if L ~= S.layer and (O.stay or 0) > 0 and S.layerGood and (short[S.layerGood] or 0) > 0 and S.clock - (S.layerSince or -1e9) < O.stay then
          L = S.layer
        end
        if L ~= S.layer then
          S.layerSince, S.layerGood = S.clock, g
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
    -- (V7) a watchdog for a loop that never moves the clock: the cell it was after is left alone, and a fresh stretch
    if S.clock ~= S.stillT then S.stillT, S.still = S.clock, 0 else S.still = (S.still or 0) + 1 end
    if S.still > 500 then
      S.stalls = (S.stalls or 0) + 1
      local sr, sc = spot()
      if sr then S.ignore[key(sr, sc)] = true end
      S.still = 0
      if S.stalls % 5 == 0 then nextBand(bandFor(S.layer)); m:GoCamp(); run() end
    end
    -- a watchdog: five minutes without a block dug (a bot that lost its way) starts a fresh stretch of tunnels
    if sv.stats.blocks ~= S.wdBlocks then S.wdBlocks, S.wdT = sv.stats.blocks, S.clock
    elseif S.clock - (S.wdT or 0) > 300 then
      S.watchdog = (S.watchdog or 0) + 1
      S.wdT = S.clock
      S.noRide = S.clock + 600   -- (V7) no rides for ten minutes: walk from the camp as before the stops
      nextBand(bandFor(S.layer))
      m:GoCamp(); run()
    end
    local r, c = spot()
    if r then
      local n = plan(r, c, 2)
      if n == 0 and (r ~= m.r or c ~= m.c) then n = nil end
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
    candle()
    firstLog()
    townLog()
  end
  -- (M8 review) a wait on Trade Gold still open at the end counts too
  if S.gwSince then
    S.goldWait = (S.goldWait or 0) + S.clock - S.gwSince
    S.goldWaits = (S.goldWaits or 0) + 1
    S.gwLong = max(S.gwLong or 0, S.clock - S.gwSince)
    S.gwSince = nil
  end
  note("end")
  S.blocksDug = sv.stats.blocks
  if DIGON then T:MineDiggersUpdate() end
  S.digBlocks = sv.dig and sv.dig.blocks or 0
  S.goldPaid = sv.stats.goldPaid or 0
  -- (1.9.1, M7) the ladders: hung in the mine at the end, made from the profession's material, left on hand
  S.ladHung = MN.LadderCountHung(sv)
  S.ladMade = sv.stats.ladMade or 0
  S.ladLeft = T:MineLadders()
  return S
end

---------------------------------------------------------------- (the developer's selling choice) full Mastery in every layer and 20 Forge Stars
function SIM_MAXED()
  if type(sv.mastery) ~= "table" then sv.mastery = {} end
  for l = 1, 80 do sv.mastery[l] = MN.MASTERY_AT[MN.MASTERY_RANKS] end
  sv.stars = {}
  for i = 1, 7 do sv.stars[i] = MN.STARS_PER_PICK end
  T.mineCampRev = (T.mineCampRev or 0) + 1
end

---------------------------------------------------------------- the sale run: one pick, its home layer
function SIM_SELL(pick, minutes, L, whet, lamp, haft, assay)
  sv.up.pick, sv.up.whet, sv.up.lamp, sv.up.haft = pick, whet or 0, lamp or 0, haft or 0
  -- (the ceiling review) the Assay Office's ore sight: 0 to 3 cells past the lamp's light
  sv.camp.assay = assay or 0
  T.mineCampRev = (T.mineCampRev or 0) + 1
  L = L or MN.Pick(pick).home
  S.layer = L
  local b = bandFor(L)
  for r = 0, b.rows[1] do cl:SetDug(r, b.x, true); cl:SetLadder(r, b.x, true) end
  m:Teleport(b.rows[1], b.x)
  local t0, s0, b0, r0 = S.clock, S.secs, sv.stats.blocks, S.secsR
  local d0 = {}
  for k, v in pairs(S.dugN) do d0[k] = v end
  while S.clock - t0 < minutes * 60 do
    local r, c = spot()
    if r then
      local n = plan(r, c, 2)
      if n == 0 and (r ~= m.r or c ~= m.c) then n = nil end
      if not (n and follow(n)) then S.ignore[key(r, c)] = 9 end
    else
      tunnelStep()
    end
  end
  local got = {}
  for k, v in pairs(S.dugN) do if v - (d0[k] or 0) > 0 then got[k] = v - (d0[k] or 0) end end
  return S.clock - t0, S.secs - s0, sv.stats.blocks - b0, got, S.secsR - r0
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


def new_bot(seed, cls, overhead=25, click=3, hours=40, trace=False, lua=None, player=1.0, skip=None, nocurios=False, stars=True, stops=True, stay=600,
            diggers=True, away=0, session=1, town=True, income=None):
    """A fresh addon (or the given one) with the bot loaded: lua.globals().SIM_RUN() / SIM_SELL(...).
    skip: the bot's skip rule (times the swings of the layer's own pick; 1e9 digs whatever it sees)."""
    lua = lua or H.load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    o = {"seed": seed, "class": cls, "overhead": overhead, "click": click, "hours": hours, "player": player, "nocurios": nocurios,
         "stars": stars, "stops": stops, "stay": stay, "diggers": diggers, "away": away, "session": session, "town": town,
         "income": income, "trace": trace, "debugFrom": float(os.environ.get("MINE_SIM_DEBUG", 0)) * 3600 or None}
    if skip is not None:
        o["skip"] = skip
    opts = lua.table_from(o)
    if os.environ.get("MINE_SIM_PRE"):
        lua.execute(os.environ["MINE_SIM_PRE"])
    lua.execute("return function(src, o) return assert(loadstring(src, '@mine_sim'))(o) end")(BOT, opts)
    return lua


TOWN_NAMES = {1: "Camp", 2: "Hamlet", 3: "Claim Town", 4: "Boomtown", 5: "Deep City"}
PICKS = ["Old Kobold Pick", "Miner's Pick", "Tunneler's Pick", "Dwarven Pick", "Titan-Forged Pick", "Shadowforge Pick"]


def progression(seed, cls, args):
    lua = new_bot(seed, cls, args["overhead"], args["click"], args["hours"], args["trace"], player=args["player"], nocurios=args.get("nocurios", False),
                  stars=not args.get("nostars"), stops=not args.get("nostops"), stay=args.get("stay", 600),
                  diggers=not args.get("nodiggers"), away=args.get("away", 0), session=args.get("session", 1), town=not args.get("notown"),
                  income=args.get("income"))
    t0 = time.time()
    S = lua.globals().SIM_RUN()
    log = [lua_table_to_dict(S.log[i]) for i in range(1, len(S.log) + 1)]
    res = {"seed": seed, "clock": S.clock, "dig": S.dig, "walk": S.walk, "camp": S.camp, "idle": S.idle or 0, "visits": S.visits,
           "blocks": S.blocksDug, "secs": S.secs, "log": log, "wall": time.time() - t0,
           "mastery": [S.mastery[i] for i in range(1, len(S.mastery) + 1)],
           "masteryInfo": [[S.masteryInfo[i][1], S.masteryInfo[i][2], S.masteryInfo[i][3]] for i in range(1, len(S.masteryInfo) + 1)],
           "coins": [(S.coins[i][1], S.coins[i][2], S.coins[i][3]) for i in range(1, len(S.coins) + 1)],
           "stopsPlaced": S.stopsPlaced or 0, "rides": S.rides or 0,
           "pickNames": {i: lua.eval("TapCatForever.MINE.Pick(%d).name" % i) for i in range(1, 40)},
           "curios": [S.curios[i] for i in range(1, len(S.curios) + 1)], "newCurios": S.newCurios,
           "away": S.away or 0, "digBlocks": S.digBlocks or 0, "digTaken": S.digTaken or 0, "digSecs": S.digSecs or 0, "digSecsR": S.digSecsR or 0,
           "digSpent": S.digSpent or 0, "goldPaid": S.goldPaid or 0,
           "ladHung": S.ladHung or 0, "ladMade": S.ladMade or 0, "ladLeft": S.ladLeft or 0, "ladMatIn": S.ladMatIn or 0,
           "ladKind": lua.eval("TapCatForever.MINE.LadderKind(TapCatForever).plural"), "ladMat": lua.eval("TapCatForever.MINE.LadderKind(TapCatForever).matName"),
           "digLog": [(S.digLog[i][1], S.digLog[i][2], S.digLog[i][3]) for i in range(1, len(S.digLog) + 1)],
           "goldWait": S.goldWait or 0, "goldWaits": S.goldWaits or 0, "gwLong": S.gwLong or 0, "sold": S.sold or 0, "soldGold": S.soldGold or 0,
           "baseGold": S.baseGold or 0, "townGold": S.townGold or 0, "firstDone": S.firstDone,
           "townT": [(S.townT[i][1], S.townT[i][2]) for i in range(1, len(S.townT) + 1)],
           "stuck": S.stuck or 0, "watchdog": S.watchdog or 0, "stalls": S.stalls or 0, "miss": S.miss or 0, "nopath": S.noPath or 0, "spotint": S.spotInt or 0, "fail": S.fail or 0}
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
        elif a == "--nostars": args["nostars"] = True
        elif a == "--nostops": args["nostops"] = True
        elif a == "--stay": args["stay"] = float(argv[i + 1]); i += 1
        elif a == "--nodiggers": args["nodiggers"] = True
        elif a == "--notown": args["notown"] = True
        elif a == "--away": args["away"] = float(argv[i + 1]); i += 1
        elif a == "--session": args["session"] = float(argv[i + 1]); i += 1
        elif a == "--income": args["income"] = float(argv[i + 1]); i += 1
        elif a == "--json": args["json"] = argv[i + 1]; i += 1
        elif a == "--report": args["report"] = argv[i + 1].split(","); i += 1
        elif a == "--picks": args["picks"] = tuple(int(x) for x in argv[i + 1].split("-")); i += 1
        elif a == "--sell": args["sell"] = True
        elif a == "--layers": args["layers"] = True; args["minutes"] = 15.0 if "--minutes" not in argv else args["minutes"]
        else:
            print(__doc__); return 2
        i += 1
    if args.get("layers"):
        return layers_mode(args)
    if args["sell"]:
        return sell_mode(args)
    if args.get("report"):
        import json
        results = []
        for f in args["report"]:
            for r in json.load(open(f)):
                r["pickNames"] = {int(k): v for k, v in r["pickNames"].items()}
                results.append(r)
        report(results, args)
        return 0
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
        # (1.9.1, M7) the cat's own ladders: 50 to start, made 5 from 1 of its profession's material
        print("   ladders: %d %s hung at the end, %d made from %d %s (%.1f an active hour), %d left" % (
            r["ladHung"], r["ladKind"], r["ladMade"], r["ladMade"] // 5, r["ladMat"], r["ladMade"] / 5 / max(1e-9, r["clock"] / 3600), r["ladLeft"]))
        if not args.get("nodiggers"):
            dl = r["digLog"]
            hires = [t for t, k, n in dl if k == "hire"]
            print("   diggers: %d upgrades bought (%s); hired: %s" % (len(dl), ", ".join("%s %d" % (k, sum(1 for x in dl if x[1] == k)) for k in ("hire", "speed", "cart", "deep")),
                  ", ".join(fmt_t(t).strip() for t in hires)))
            print("   diggers dug %.0f blocks (the cat %d, %.0f%% more), hauled %d goods; their haul sells for %.3f x income per active second (%.3f smelted);"
                  " %.1f hours away; Trade Gold paid: builds and upgrades %.0f, diggers %.0f" % (
                      r["digBlocks"], r["blocks"], 100 * r["digBlocks"] / max(1, r["blocks"]), r["digTaken"], r["digSecs"] / max(1, r["clock"]),
                      r["digSecsR"] / max(1, r["clock"]), r["away"] / 3600, r["goldPaid"] - r["digSpent"], r["digSpent"]))
        # (1.9.1, M8) First steps, the town bonus, the waits on Trade Gold
        print("   First steps done at %s; the town: %s; waited on Trade Gold %d times, %.0f min in all (the longest %.0f min)" % (
            fmt_t(r["firstDone"]).strip() if r.get("firstDone") is not None else "never",
            ", ".join("%s at %s" % (TOWN_NAMES[i], fmt_t(t).strip()) for t, i in r["townT"]) or "a camp",
            r["goldWaits"], r["goldWait"] / 60, r["gwLong"] / 60))
        if r.get("sold"):
            print("   sold %d leftover goods to Gilly for %.0f Trade Gold while waiting on it" % (r["sold"], r["soldGold"]))
    if args.get("json"):
        import json
        json.dump(results, open(args["json"], "w"))
    report(results, args)
    return 0


def pick_times(r):
    """{pick index: active seconds when it was made} (the Old Kobold Pick at 0)"""
    names = r["pickNames"]
    out = {1: 0.0}
    for e in r["log"]:
        if e["what"].startswith("built "):
            nm = e["what"][6:]
            for i, n in names.items():
                if n == nm and i not in out:
                    out[i] = e["t"]
    return out


def merged(times, within=60):
    """(M8 review) things that finish together (the Clay Furnace and its First steps, a burst of digger upgrades at one
    visit) are one moment, not zero-minute waits: times less than `within` seconds after the last kept one are merged"""
    out = []
    for t in sorted(times):
        if not out or t - out[-1] >= within:
            out.append(t)
    return out


def gaps_of(times):
    times = merged(times)
    g = sorted(b - a for a, b in zip(times, times[1:]))
    if not g:
        return None
    return g[len(g) // 2], g[int(len(g) * 0.9)], g[-1]


def report(results, args):
    day = 40 * 60
    # the summary the notes quote
    keys = ["first steps done", "built Clay Furnace", "built Miner's Pick", "town Hamlet", "town Claim Town", "town Boomtown", "town Deep City", "reached layer 3 The Flooded Deadmines", "built Tunneler's Pick",
            "reached layer 4 Silver Stream Mine", "built Dwarven Pick", "reached layer 5 Uldaman Excavation",
            "built Titan-Forged Pick", "reached layer 6 The Cauldron", "reached layer 7 Blackrock Depths",
            "built Shadowforge Pick", "reached layer 8 Magma Halls", "built Deep Anvil", "built Magmaforged Pick",
            "reached layer 9 Molten Core", "built Core Splitter"]
    names = results[0]["pickNames"]
    for i in range(9, 40):
        keys += ["reached Deep %d" % (i - 8), "built " + names[i]]
    print("\n== summary (active time; days at 40 minutes a day)")
    for k in keys:
        ts = []
        for r in results:
            for e in r["log"]:
                if e["what"] == k:
                    ts.append(e["t"]); break
        if len(ts) == len(results):
            avg = sum(ts) / len(ts)
            print("   %-40s %s   day %3d   (seeds: %s)" % (k, fmt_t(avg), int(avg // day) + 1,
                                                        ", ".join(fmt_t(t).strip() for t in ts)))
        elif ts:
            print("   %-40s reached by %d of %d runs (%s)" % (k, len(ts), len(results), ", ".join(fmt_t(t).strip() for t in ts)))
    # each pick's stretch: from making it to making the next (the last one to the end of the run)
    print("\n== each pick's stretch (from making it to making the next): hours, blocks a minute, stars reforged in it, and what the dug")
    print("   goods sell for (x income per active second; in brackets, seconds of income per active minute)")
    top = max(max(pick_times(r)) for r in results)
    for k in range(1, top + 1):
        rows = []
        for r in results:
            pt = pick_times(r)
            log = r["log"]
            if k not in pt:
                continue
            a = next((e for e in log if e["t"] >= pt[k]), log[0]) if k > 1 else log[0]
            nxt = pt.get(k + 1)
            b = next((e for e in log if e["t"] >= nxt and e["what"] == "built " + names[k + 1]), None) if nxt is not None else None
            full = b is not None
            if b is None:
                b = log[-1]
            if b["t"] > a["t"]:
                m = (b["t"] - a["t"]) / 60
                rows.append(((b["blocks"] - a["blocks"]) / m, (b["secs"] - a["secs"]) / (m * 60), m, b["stars"] - a["stars"], full))
        if rows:
            done = [x for x in rows if x[4]]
            use = done or rows
            avg = [sum(x[i] for x in use) / len(use) for i in range(4)]
            print("   %-22s %5.1f h%s  %5.1f blocks/min  %3d stars  sells for %.2f x income (%3.0f s a minute)%s" % (
                names[k], avg[2] / 60, " " if done else "+", avg[0], avg[3], avg[1], avg[1] * 60,
                "" if done else "  (not finished by the end of the run)"))
    # the waits between things finishing (a build, a pick, an upgrade rank, a new layer, a Forge Star or a Mastery rank)
    print("\n== the waits between things finishing (builds, picks, upgrade ranks, Forge Stars, new layers, Mastery ranks, decor,")
    print("   digger upgrades; things less than a minute apart are one)")
    for r in results:
        pt = pick_times(r)
        sf = pt.get(6)
        ev = [e["t"] for e in r["log"] if e["what"] != "start" and not e["what"].startswith("sold ")] + r["mastery"]
        pre = [t for t in ev if sf is None or t <= sf]
        g = gaps_of(pre)
        line = "   seed %d: to the Shadowforge Pick: median %.0f min, 9 in 10 under %.0f, longest %.0f" % ((r["seed"],) + tuple(x / 60 for x in g)) if g else "   seed %d" % r["seed"]
        if sf is not None:
            post = [sf] + [t for t in ev if t > sf]
            g2 = gaps_of(post)
            if g2:
                line += "; after it (%.1f h): median %.0f min, 9 in 10 under %.0f, longest %.0f" % (((r["clock"] - sf) / 3600,) + tuple(x / 60 for x in g2))
        print(line)
        stars = sum(1 for e in r["log"] if e["what"].startswith("built Forge Star"))
        whet = sum(1 for e in r["log"] if e["what"].startswith("upgrade u:whet"))
        print("      %d Mastery ranks, %d Forge Stars, %d Whetstone ranks; %d Cart Stops placed, %d rides; %d stalls" % (
            len(r["mastery"]), stars, whet, r["stopsPlaced"], r["rides"], r.get("stalls", 0)))
    sells = [r["secs"] / max(1, r["clock"]) for r in results]
    print("   sells for (x income per active second, the whole run)  %.2f" % (sum(sells) / len(sells)))
    # (v2, step 7) the Claim Journal's curios: how often one is dug (the bot digs over to every sparkle its light shows)
    print("\n== the Claim Journal's curios")
    for r in results:
        cs = r["curios"]
        hours = r["clock"] / 3600
        if cs:
            gaps = sorted(b - a for a, b in zip([0] + cs, cs))
            first = next((t for t in cs if t > 0), None)
            sf = pick_times(r).get(6)
            late = [t for t in cs if sf is not None and t > sf]
            tail = (", after the Shadowforge Pick one every %.1f min" % ((r["clock"] - sf) / 60 / len(late))) if late else ""
            print("   seed %d: %d curios in %.1f h (%d new for the Journal), one every %.1f min%s; the first at %.1f min, the median wait %.1f min" % (
                r["seed"], len(cs), hours, r["newCurios"], 60 * hours / len(cs), tail, first / 60, gaps[len(gaps) // 2] / 60))
    # (V7) TapCoins from the layers, the endless part (the Magma Halls, the Molten Core and the Deeps) apart
    print("\n== layer TapCoins (the endless part: the Magma Halls, the Molten Core, the Deeps)")
    for r in results:
        allc = sum(c[2] for c in r["coins"])
        deep = [c for c in r["coins"] if c[1] > 9]
        endless = sum(c[2] for c in r["coins"] if c[1] >= 8)
        pt = pick_times(r)
        line = "   seed %d: %d in all, %d from the endless part" % (r["seed"], allc, endless)
        if len(deep) >= 2:
            span = deep[-1][0] - deep[0][0]
            per_h = (len(deep) - 1) * 1000 / (span / 3600)
            line += "; the Deeps pay %.0f an active hour, %.0f a week at 40 minutes 5 days a week, %.0f at 2 hours a day" % (
                per_h, per_h * 40 * 5 / 60, per_h * 14)
        print(line)
    # (1.9.1, M8) the first hour, the mine against by-hand gathering, the diggers' share and the town bonus
    first_hour(results)
    model(results)
    # (V7) the save
    print("\n== the save (the mine's saved variables)")
    for r in results:
        pts = [(e["t"] / 3600, e["kb"]) for e in r["log"] if e["what"].startswith("built ") and "Pick" in e["what"] or e is r["log"][-1]]
        last = r["log"][-1]
        print("   seed %d: %s; %.1f KB an active hour over the run" % (r["seed"], ", ".join("%.0f KB at %.0f h" % (kb, h) for h, kb in pts[-6:]),
                                                                       last["kb"] / max(0.01, last["t"] / 3600)))


def first_hour(results):
    print("\n== the first hour (active minutes): what finished, and the Mastery ranks")
    for r in results:
        ev = [(e["t"], e["what"]) for e in r["log"] if 0 < e["t"] <= 3600 and e["what"] not in ("start", "end")]
        evf = [t for t, w in ev if not w.startswith("sold ")]
        mr = [t for t in r["mastery"] if t <= 3600]
        print("   seed %d: %s; %d Mastery ranks (%s)" % (r["seed"], "; ".join("%.0f %s" % (t / 60, w) for t, w in ev), len(mr),
                                                         ", ".join("%.0f" % (t / 60) for t in mr)))
        allt = merged(evf + mr)
        gaps = [b - a for a, b in zip([0] + allt, allt)]
        if gaps:
            print("      the waits in the first hour (things less than a minute apart are one): %d moments, median %.1f min, longest %.1f min" % (
                len(allt), sorted(gaps)[len(gaps) // 2] / 60, max(gaps) / 60))
    print("\n== the mine's Trade Gold against by-hand gathering (8.4 x income), and the diggers' share")
    for r in results:
        cat = r["secs"] / max(1, r["clock"])
        crew = r.get("digSecs", 0) / max(1, r["clock"])
        print("   seed %d: the cat's dug goods %.2f x income an active second (%.0f%% of by-hand), the diggers' haul %.3f x (%.1f%% of all the mine's goods)" % (
            r["seed"], cat, 100 * cat / 8.4, crew, 100 * crew / max(1e-9, cat + crew)))
    print("\n== the town bonus (the spots' Trade Gold the run earned, and Renown at a sale)")
    for r in results:
        sh = r.get("townGold", 0) / max(1, r.get("baseGold", 0))
        print("   seed %d: %s; +%.2f%% Trade Gold over the run; Renown at a sale +%.2f%% below the knee, +%.2f%% past it" % (
            r["seed"], ", ".join("%s at %s" % (TOWN_NAMES[i], fmt_t(t).strip()) for t, i in r.get("townT", [])) or "a camp",
            100 * sh, 100 * ((1 + sh) ** 0.5 - 1), 100 * ((1 + sh) ** 0.25 - 1)))


def model(results):
    """(V7) The pace past the bot's runs. A Deep pick's stretch is its three Forge Stars (the same minutes in every Deep) and
    the digging for the pick, in proportion to its cost (the game's own: MN.DEEP_PICK_RATE a Deep to Deep 20,
    MN.DEEP_PICK_GROW, flat after it). (V7 review) The digging's hours a bar are fitted to every Deep from 3 on that all
    the runs made, and the model carries on from the last of them; the free growth a Deep fitted to the same Deeps is
    printed too, to show how far the stretches follow the cost (a single run's stretches scatter by about 10%)."""
    import math
    stretch, star, base = {}, [], {}
    for r in results:
        pt = pick_times(r)
        for i in range(10, 400):
            if i in pt and i - 1 in pt:
                stretch.setdefault(i - 8, []).append((pt[i] - pt[i - 1]) / 3600)
            if i in pt:
                base.setdefault(i - 8, []).append(pt[i] / 3600)
        log = r["log"]
        st = [k for k, e in enumerate(log) if e["what"].startswith("built Forge Star")]
        bursts, cur = [], []
        for k in st:
            if cur and log[k]["t"] - log[cur[-1]]["t"] > 3 * 3600:
                bursts.append(cur); cur = []
            cur.append(k)
        if cur:
            bursts.append(cur)
        for b in bursts[2:]:
            star.append((log[b[-1]]["t"] - log[b[0] - 1]["t"]) / 3600)
    # only Deeps every run made, so a lucky seed alone does not set the mean
    ks = [k for k in sorted(stretch) if k >= 3 and len(stretch[k]) == len(results)]
    if len(ks) < 2 or not star:
        return
    S = sum(star) / len(star)
    probe = H.load_addon()
    costOf = probe.eval("function(i) local MN = TapCatForever.MINE; local p = MN.Pick(i); return p.cost[MN.DeepMatKey(p.deep, 'bar')] end")
    cost = {k: float(costOf(8 + k)) for k in range(1, 400)}
    meanSt = {k: sum(stretch[k]) / len(stretch[k]) for k in ks}
    c = sum((meanSt[k] - S) * cost[k] for k in ks) / sum(cost[k] ** 2 for k in ks)
    xs = ks
    ys = [math.log(max(0.1, sum(stretch[k]) / len(stretch[k]) - S)) for k in ks]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    g = math.exp(slope)
    def st(k): return S + c * cost[k]
    last = ks[-1]
    t = sum(base[last]) / len(base[last])
    at = {last: t}
    for k in range(last + 1, 400):
        t += st(k); at[k] = t
    for k in ks:
        at.setdefault(k, sum(base[k]) / len(base[k]))
    print("\n== past the runs: the Deep picks' pace, a model fitted to the bot (three Forge Stars %.2f h a stretch, the digging %.2f h a 1,000 bars fitted to Deeps %d to %d; the cost grows %.1f%% a Deep to Deep %d, then flat; the measured digging's own growth %+.1f%% a Deep)" % (
        S, 1000 * c, ks[0], last, 100 * (float(probe.eval("TapCatForever.MINE.DEEP_PICK_RATE")) - 1), int(probe.eval("TapCatForever.MINE.DEEP_PICK_GROW")), 100 * (g - 1)))
    print("   measured stretches: %s" % ", ".join("Deep %d %.1f h" % (k, sum(v) / len(v)) for k, v in sorted(stretch.items())))
    for k in (5, 10, 20, 30):
        if k in at:
            print("   the Deep %d pick: a %.1f h stretch%s, made at %.0f active hours (day %.0f at 40 minutes a day)" % (
                k, sum(stretch[k]) / len(stretch[k]) if k in stretch and k <= last else st(k), " (measured)" if k <= last else "", at[k], at[k] / (40 / 60)))
    for label, h in (("40 minutes, 5 days a week", 40 / 60 * 5 * 52), ("40 minutes a day", 40 / 60 * 365), ("2 hours a day", 2 * 365)):
        print("   a year at %s (%.0f h): the Deep %d pick" % (label, h, max([k for k in at if at[k] <= h], default=ks[0])))
    print("   from Deep 20 on the Deeps' TapCoins come to %.0f a week at 40 minutes 5 days a week" % (1000 * 40 / 60 * 5 / st(20)))


def assay_for(pick):
    """(the ceiling review) the Assay Office level an account can have with this pick, for the "every upgrade" and "max" runs:
    none before the Shadowforge Pick (it takes Magma Halls goods), level 1 with it (its stretch digs the Magma Halls), all
    three from the Magmaforged Pick on (its stretch digs the Molten Core, where levels 2 and 3 come from)"""
    return 0 if pick < 6 else (1 if pick == 6 else 3)


def layers_mode(args):
    """(V7) --picks a-b: any picks (the Deep picks too); each in the layers from nine above its home to one past it."""
    lo, hi = args.get("picks", (1, 8))
    print("== each pick in the layers above its home and one past it, %d minutes each: blocks a minute, sells for (x income)" % args["minutes"])
    rows = {}
    span = {}
    for pick in range(lo, hi + 1):
        lua = H.load_addon()
        home = int(lua.eval("TapCatForever.MINE.Pick(%d).home" % pick))
        span[pick] = (max(1, home - 9), home + 1)
    for seed in args["seeds"]:
        for pick in range(lo, hi + 1):
            for L in range(span[pick][0], span[pick][1] + 1):
                for cfg, up in (("bare", (0, 0, 0)), ("full", (5, 3, 3)), ("max", (5, 3, 3))):
                    lua = new_bot(seed, args["class"])
                    if cfg == "max":
                        lua.globals().SIM_MAXED()
                    t, secs, blocks, _, ref = lua.globals().SIM_SELL(pick, args["minutes"], L, *(up + (assay_for(pick) if cfg != "bare" else 0,)))
                    # the swings with this run's pick, upgrades, Mastery and stars (as the price test counts them)
                    hits = lua.eval("function(p, L) local T = TapCatForever; local MN = T.MINE; local lay = MN.Layer(L); "
                                    "return MN.Hits(MN.LayerH(L, math.floor((lay.top + lay.bottom) / 2)), T:Miner():Power(L)) end")(pick, L)
                    rows.setdefault((pick, cfg, L), []).append((blocks / (t / 60), secs / t, hits, ref / t))
    lua = H.load_addon()
    names = {p: lua.eval("TapCatForever.MINE.Pick(%d).name" % p) for p in range(lo, hi + 1)}
    for pick in range(lo, hi + 1):
        a, b = span[pick]
        home = b - 1
        for cfg in ("bare", "full", "max"):
            parts = []
            for L in range(a, b + 1):
                r = rows[(pick, cfg, L)]
                parts.append("L%d %3.0f/min %5.2fx" % (L, sum(x[0] for x in r) / len(r), sum(x[1] for x in r) / len(r)))
            ratios = []
            # home against the best layer above it that still takes two swings or more (the developer's rule)
            multi = [L for L in range(a, home) if rows[(pick, cfg, L)][0][2] >= 2]
            if multi:
                for i in range(len(args["seeds"])):
                    h = rows[(pick, cfg, home)][i][1]
                    ratios.append(h / max(rows[(pick, cfg, L)][i][1] for L in multi))
            one = [L for L in range(a, home) if rows[(pick, cfg, L)][0][2] < 2]
            top1 = max((sum(x[1] for x in rows[(pick, cfg, L)]) / len(args["seeds"]) for L in one), default=0)
            # (V7 review) the cap counts the goods at their best, ore smelted into bars first: the most any seed got
            topR = max(x[3] for L in range(a, b + 1) for x in rows[(pick, cfg, L)])
            tail = ("  home x%.2f the best multi-swing layer above (lowest seed x%.2f)" % (sum(ratios) / len(ratios), min(ratios))) if ratios else ""
            tail += ("; best one-swing layer %.2f" % top1) if one else ""
            tail += "; the most smelted on any seed %.2f" % topR
            print("   %-18s %-4s %s%s" % (names[pick], cfg, "  ".join(parts), tail))
    return 0


def sell_mode(args):
    print("== selling: each pick in its home layer, %d minutes, no upgrades" % args["minutes"])
    for seed in args["seeds"]:
        for pick in range(1, 7):
            lua = new_bot(seed, args["class"])
            t, secs, blocks, got, refined = lua.globals().SIM_SELL(pick, args["minutes"])
            got = lua_table_to_dict(got)
            ore = sum(n for k, n in got.items() if lua.eval("TapCatForever.MINE.MAT")[k].group == "ore")
            name = lua.eval("TapCatForever.MINE.PICKS")[pick].name
            print("   seed %d  %-18s %4.1f blocks/min  %4.1f ore/min  sells for %.2f x income raw, %.2f refined" % (
                seed, name, blocks / (t / 60), ore / (t / 60), secs / t, refined / t))
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
