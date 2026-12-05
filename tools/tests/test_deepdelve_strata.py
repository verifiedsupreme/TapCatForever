# Deepdelve's automation and Deep Strata (1.8.0 flagship mini-game), milestone M7 (design 5.1, 5.5 to 5.7 and
# 6.6; test plan 8.4 rewards sections 4 and 5).
# Automation: idleRate == bestRate x share (Glimmer a minute), with no Lucky Paw or Strata Stone on top; the
#   share is 0.1% a Drill Rig level, Track level and Steady Drill rank, 0.03% a Mining cat's Foreman, and 0
#   without a Drill Rig (1.8% at most, about 2.1% for a Mining cat); bestRate is the average of the run's 3
#   best dives, and the record bonus and set pieces don't move it; 30 h away pays 24 h; an unplayed cat caught
#   up every 5 min for 3 days stops at a full cart (24 h of output); a clock moved back pays nothing; the ore
#   is the deepest lift stop's, and counts toward the 600 blocks a day (past it the drill's ore stays in the
#   rock, so a day of drilling with the limit used pays no more Glimmer than idleRate x 1440 minutes); the
#   helper pays no Trade Gold, rare finds or TapCoins and never sells its ore; the haul line (and it never
#   makes a Deepdelve save); Collect; the 24-hour boost runs only Deepdelve's helper.
# Deep Strata: the Stone formula (floor(sqrt(lifeGlim / 30,000))), the gate (this run's record at Uldaman,
#   1 Stone or more, no dive running), the reset list and the keep list (a waiting drill cart included), the
#   best rate zeroed until the run's first dive of 90 s, Stones' +5% Glimmer, Strata Points and every perk
#   (Lift Pass, Head Start, Deep Pockets, Old Miner's Luck, Steady Drill, Bigger Satchel, Ninth Life; Ember
#   Heart from M8), Guild Marks and titles for each Stratum once, never Renown, PrestigeTrade never
#   touches s.dd and the module has no reset, merging two cats, test boosts.
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")


def check(seed, load_addon):
    _drills(seed, load_addon)
    _offline(seed, load_addon)
    _strata(seed, load_addon)
    _perks(seed, load_addon)
    print("deepdelve automation and Deep Strata section (drill share, best rate, offline and catch-up, the cart's "
          "lid, drill ore and the day's limit, nothing but Glimmer and ore, Stones, the reset and keep lists, perks, "
          "Stratum rewards, never Renown, the sale, merging, boosts): all checks passed")


PRELUDE = r'''
  local T = TapCatForever
  local DD, PG, N = T.DD, T.PG, T.DD.N
  local B, BLOCKS = DD.B, DD.BLOCKS
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local function near(a, b, eps) return math.abs((a or 0) - (b or 0)) <= (eps or 1e-6) * math.max(1, math.abs(b or 0)) end
  local function steps(d, n) for _ = 1, n do d:Step(0.05) end end
  _now = 1900000000 - 1900000000 % 86400 + 3600
  time = function() return _now end
  GetServerTime = function() return _now end
  T.Print = function() end
  T.db.ui = T.db.ui or {}; T.db.ui.testMode = true
  table.insert(DD.INIT_HOOKS, function(d) d.SpawnMob = function() end; d.MobsTick = function() end end)
  local function cat(class) T.db.class = class; T.tradeClass = nil end
  -- a cat with a best rate (three dives of `rate` Glimmer a minute) and drill levels
  local function rig(rate, drill, track)
    local st = T:DeepdelveState()
    st.pg.best = { rate, rate, rate }
    st.bestRate = T:PGRef("dd")
    st.up.drill, st.up.track = drill or 0, track or 0
    return st
  end
'''


def _run(lua, body, what):
    r = lua.execute(PRELUDE + body + "\n  return table.concat(fails, '; ')")
    if r:
        raise AssertionError("deepdelve strata %s: %s" % (what, r))


def _drills(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  cat("MAGE")
  local st = rig(200, 0, 0)
  st.strata.perks.steady = 3
  -- no Drill Rig: no share, whatever the perks
  ck(T:DeepdelveDrillShare() == 0 and T:PGIdleRate("dd") == 0, "no rig, no drill")
  st.up.drill = 5
  local share = T:DeepdelveDrillShare()
  ck(near(share, 0.005 + 0.003), "rig 5 and Steady Drill 3: " .. share)
  ck(near(T:PGIdleRate("dd"), 200 * share / 60), "idleRate = bestRate x share (a second)")
  ck(near(T:DeepdelveDrillRate(), 200 * share), "Glimmer a minute")
  -- no Lucky Paw or Stones on top: they are in bestRate already
  st.up.luck, st.strata.stones = 20, 10
  ck(near(T:PGIdleRate("dd"), 200 * share / 60), "Lucky Paw and Stones are not applied twice")
  st.up.luck, st.strata.stones = 0, 0
  -- the most: 1.8%, about 2.1% for a Mining cat with every Foreman
  st.up.drill, st.up.track = 12, 3
  ck(near(T:DeepdelveDrillShare(), 0.018), "1.8% at most: " .. T:DeepdelveDrillShare())
  cat("WARRIOR")
  local wst = rig(200, 12, 3)
  wst.strata.perks.steady = 3
  local ops = T:ProfState().ops.mining
  for i = 1, 9 do ops[i].mgr = true end
  ck(T:DeepdelveForemen() == 9 and near(T:DeepdelveDrillShare(), 0.018 + 0.0027), "a Mining cat's Foremen: " .. T:DeepdelveDrillShare())
  wst.up.drill = 0
  ck(T:DeepdelveDrillShare() == 0, "Foremen need a rig too")
  for i = 1, 9 do ops[i].mgr = nil end
  cat("MAGE")
  st = T:DeepdelveState()

  -- bestRate: the average of the 3 best dives; the record bonus and set pieces never move it
  st.pg.best, st.bestRate = {}, 0
  local function res(rate, secs) return { kind = "headup", koFactor = 1, deep = 0, biome = 1, glim = 0, ore = {}, oreBlocks = 0,
    gems = {}, blocks = 0, runSecs = secs or 120, rate = rate, finds = {}, fish = {}, used = {} } end
  for _, r in ipairs({ 100, 400, 50, 300, 200 }) do T:DeepdelveBank(res(r)) end
  ck(near(st.bestRate, 300) and near(T:PGRef("dd"), 300), "the 3 best: " .. st.bestRate)
  T:DeepdelveBank(res(5000, 60))
  ck(near(st.bestRate, 300), "a dive under 90 s never counts")
  local a = DD.NewDive(901, { oil = 1e4 })
  local b = DD.NewDive(901, { oil = 1e4, rec = 0, runRec = 0 })
  for _, d in ipairs({ a, b }) do steps(d, 20); d.t = 240; d.pouch = { B.o_iron, B.o_iron }; d.deep = 60 end
  a.lo.runRec, a.lo.rec = 400, 400            -- a: no new record
  b.box.events = 5000                         -- b: a record and a set piece
  local ra, rb = a:HeadUp(), b:HeadUp()
  ck(rb.record > 0 and rb.glim > ra.glim and near(ra.rate, rb.rate), "record and set pieces leave the rate alone")

  -- the ore: the deepest lift stop's, Glimmer / value x 0.5 x (1 + Track)
  rig(300, 4, 1)
  st.lifts = { [2] = true, [7] = true }
  local o, ob = DD.DrillOre(st)
  ck(o.ore == "darkiron" and ob == 7, "Dark Iron from Blackrock Depths")
  st.lifts = {}
  ck(DD.DrillOre(st).ore == "copper", "Copper from the surface")
  st.lifts = { [7] = true }
  local cart = T:PGIdleCart("dd")
  cart.amt, cart.extra = 0, {}
  T:ProfAdvance(36000, true)
  local rate = T:PGIdleRate("dd")
  ck(near(cart.amt, rate * 36000, 1e-6), "10 hours of drilling: " .. cart.amt)
  ck(near(cart.extra.darkiron, cart.amt / 150 * 0.5 * 2, 1e-6), "its ore: " .. tostring(cart.extra.darkiron))
  -- collecting: Glimmer into the cat's three totals, ore into the Bag, nothing else
  local s = T:ProfState()
  local g0, r0, l0, life0, coins0, rare0 = st.glim, st.runGlim, st.lifeGlim, s.lifetime, T.db.coins, T:PGRareLeft("dd")
  local m0 = s.mats.darkiron or 0
  local whole = math.floor(cart.amt)
  local h = T:DeepdelveCollect()
  ck(h and h.glim == whole and st.glim == g0 + whole and st.runGlim == r0 + whole and st.lifeGlim == l0 + whole, "the haul's Glimmer")
  ck(st.stats.drill >= whole, "drill stats")
  local blocks = 0
  for _, e in ipairs(h.ore) do blocks = blocks + e.blocks end
  ck(blocks >= 1 and (s.mats.darkiron or 0) == m0 + blocks, "Dark Iron into the Bag: " .. blocks)
  ck(s.lifetime == life0 and T.db.coins == coins0 and T:PGRareLeft("dd") == rare0, "no Trade Gold, TapCoins or rare finds")
  ck(T:DeepdelveCollect() == nil, "an empty cart gives nothing")
  -- the 600 blocks a day: past them, the drill's ore stays in the rock (never smelted into Glimmer)
  T:PGAddCount("dd", "ore", N.ORE_DAY - 10 - T:PGUsed("dd", "ore", "day"), "day")
  local c2 = T:PGIdleCart("dd")
  c2.amt, c2.extra = 0, { darkiron = 25.5 }
  local g1, m1 = st.glim, s.mats.darkiron or 0
  local h2 = T:DeepdelveCollect()
  ck(h2 and h2.leftN == 15 and h2.glim == 0 and st.glim == g1, "15 blocks past the limit stay in the rock: " .. tostring(h2 and h2.leftN))
  ck(h2 and h2.smelt == nil, "no smelting")
  ck((s.mats.darkiron or 0) == m1 + 10 and T:PGUsed("dd", "ore", "day") == N.ORE_DAY, "10 into the Bag")
  ck(near(T:PGIdleCart("dd").extra.darkiron or 0, 0.5), "the part block waits in the cart")
  -- a whole day of drilling (Track 3, the limit already used by dives) pays no more than idleRate x 1440
  -- minutes: the Track never turns into extra Glimmer
  rig(900, 12, 3)
  st.lifts = { [9] = true }
  local c4 = T:PGIdleCart("dd")
  c4.amt, c4.extra = 0, {}
  local perMin = T:DeepdelveDrillRate()
  T:ProfAdvance(86400, true)
  local g4 = st.glim
  local h4 = T:DeepdelveCollect()
  ck(h4 and h4.leftN > 0 and #h4.ore == 0, "the day's limit was used: the ore stays in the rock")
  ck(st.glim - g4 <= perMin * 1440 + 1e-6 and st.glim - g4 >= perMin * 1440 - 1, "a day of drilling: " .. (st.glim - g4) .. " of " .. perMin * 1440)
  -- a non-Mining cat's drill ore is never sold at once (no Trade Gold from the drill)
  ck(T:DeepdelveSellsOre() and (s.mats.darkiron or 0) > 0, "the dive setting doesn't sell drill ore")
  -- the haul line on the Professions button: an hour's haul, or a full cart
  local c3 = T:PGIdleCart("dd")
  c3.amt = 1
  ck(T:DeepdelveHaulLine() == nil, "no line for a crumb")
  c3.amt = T:PGIdleCap("dd")
  ck(T:DeepdelveHaulLine():find("Drill haul ready", 1, true), "the line for a full cart")
  -- the drill boosts; the 24-hour one runs Deepdelve's helper only, never another game's
  local ran = 0
  local pAdv = T.PGIdleAdvance
  T.PGIdleAdvance = function(self, key, ...) ran = ran + 1; ck(key == "dd", "the boost advances only Deepdelve: " .. tostring(key)); return pAdv(self, key, ...) end
  for _, bt in ipairs(DD.DRILL_BOOSTS) do ck(T:TestBoost(bt[1]), "boost " .. bt[1]) end
  T.PGIdleAdvance = pAdv
  ck(ran == 1, "the 24-hour boost ran the helper once")
''', "drills")


def _offline(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  cat("MAGE")
  local st = rig(600, 6, 0)
  local s = T:ProfState()
  local cart = T:PGIdleCart("dd")
  cart.amt, cart.extra = 0, {}
  local rate = T:PGIdleRate("dd")
  -- 30 hours away pays 24
  s.last = _now - 30 * 3600
  T:ProfessionsTick(true)
  ck(near(cart.amt, rate * 86400, 1e-6) and T:PGIdleCart("dd").full, "30 h away pays 24 h: " .. cart.amt / rate / 3600)
  -- a full cart: the drill waits
  T:ProfAdvance(3600, true)
  ck(near(cart.amt, rate * 86400, 1e-6), "a full cart waits for you")
  T:DeepdelveCollect()
  -- a clock moved back pays nothing
  local a0 = T:PGIdleCart("dd").amt
  s.last = _now + 7200
  T:ProfessionsTick(true)
  ck(near(T:PGIdleCart("dd").amt, a0), "a clock moved back pays nothing")
  -- a cat you never play, caught up every 5 minutes for 3 days, stops at a full cart
  T:WithTradeClass("ROGUE", function(self)
    local rs = self:DeepdelveState()
    rs.pg.best, rs.up.drill = { 900, 900, 900 }, 8
  end)
  local rogue = T:ProfState("ROGUE")
  rogue.last = _now
  local rr = T:WithTradeClass("ROGUE", function(self) return self:PGIdleRate("dd") end)
  for _ = 1, 3 * 86400 / 300 do _now = _now + 300; T:ProfCatchUp() end
  ck(rr > 0 and near(rogue.dd.pg.idle.amt, rr * 86400, 1e-6), "an unplayed cat stops at 24 h of output")
  -- no save bloat for cats that never dived, even with the Professions header asking for the haul line
  ck(T:ProfState("PRIEST").dd == nil, "no save bloat for cats that never dived")
  cat("PRIEST")
  ck(T:DeepdelveHaulLine() == nil and T:ProfState().dd == nil, "the haul line never makes a Deepdelve save")
  cat("MAGE")
''', "offline")


def _strata(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  cat("MAGE")
  local st = T:DeepdelveState()
  local s = T:ProfState()
  -- the Stone formula
  local K = N.STONE_DIV
  ck(K == 30000, "a Stone at 30,000 Glimmer ever (the M8 balance)")
  st.lifeGlim = K - 1
  ck(T:DeepdelveStrata().ever == 0, "no Stone under " .. K)
  for _, e in ipairs({ { K, 1 }, { 4 * K, 2 }, { 16 * K, 4 }, { 961 * K + 5, 31 } }) do
    st.lifeGlim = e[1]
    ck(T:DeepdelveStrata().ever == e[2], "stones for " .. e[1] .. ": " .. T:DeepdelveStrata().ever)
  end
  -- the gate: the record at Uldaman this run, a Stone to gain, no dive running
  st.lifeGlim, st.runRec, st.rec = 16 * K, 100, 300
  local ok, why = T:DeepdelveDescend()
  ck(not ok and why == "record", "this run's record must reach Uldaman")
  st.runRec = 150
  local d = T:DeepdelveStart({ seed = 5 })
  ok, why = T:DeepdelveDescend()
  ck(not ok and why == "dive", "not during a dive")
  d:HeadUp()
  -- the state before
  st.glim, st.runGlim = 12345, 23456
  for _, u in ipairs(DD.UPGRADES) do st.up[u.key] = 2 end
  st.lifts = { [2] = true, [3] = true, [4] = true, [5] = true }
  st.pg.best, st.bestRate = { 500, 400, 300 }, 400
  st.heat, st.cab = 3, { c_rosequartz = true }
  st.relics, st.frags, st.aqual = { candle = true }, 7, true
  st.maps = { { tier = "tattered", pieces = 3, seed = 1 } }
  local cart = st.pg.idle
  cart.amt, cart.extra = 5000, { copper = 3 }
  local dives, life, rec = st.stats.dives, st.lifeGlim, st.rec
  local renown, rp = s.renown, T:DepthState().rp
  local gain = T:DeepdelveDescend()
  ck(gain == 4 and st.strata.stones == 4 and st.strata.pts == 4 and st.strata.n == 1, "4 Stones and Points, Stratum I")
  -- reset
  ck(st.glim == 0 and st.runGlim == 0 and st.runRec == 0 and st.bestRate == 0 and #st.pg.best == 0, "Glimmer, the record and the best rate reset")
  local anyUp = false
  for _, u in ipairs(DD.UPGRADES) do if st.up[u.key] ~= 0 then anyUp = true end end
  ck(not anyUp and next(st.lifts) == nil, "every upgrade and lift stop reset")
  ck(T:PGIdleRate("dd") == 0, "the drill waits for the new run")
  -- kept
  ck(st.lifeGlim == life and st.rec == rec and st.heat == 3 and st.cab.c_rosequartz and st.relics.candle and st.frags == 7
     and st.aqual == true and #st.maps == 1 and st.stats.dives == dives, "the keep list")
  ck(cart.amt == 5000 and cart.extra.copper == 3, "a waiting drill cart is kept")
  ck(s.renown == renown and T:DepthState().rp == rp, "never Renown")
  -- the run's first dive of 90 s sets the best rate again
  local function res(rate, secs) return { kind = "headup", koFactor = 1, deep = 0, biome = 1, glim = 0, ore = {}, oreBlocks = 0,
    gems = {}, blocks = 0, runSecs = secs, rate = rate, finds = {}, fish = {}, used = {} } end
  T:DeepdelveBank(res(80, 60))
  ck(st.bestRate == 0, "a short dive doesn't")
  T:DeepdelveBank(res(80, 120))
  ck(st.bestRate == 80, "the first 90 s dive does")
  -- Stones: +5% Glimmer each, in every dive
  ck(near(T:DeepdelveLoadout(1, {}).mult, 1.2), "4 Stones: x1.2 Glimmer")
  -- no gain, no Deep Strata
  st.runRec = 200
  ok, why = T:DeepdelveDescend()
  ck(not ok and why == "gain", "no new Stone")
  -- Stratum rewards: 50 x Stratum Guild Marks for the cat's own guild, once each
  local craft = T:CraftProf()
  local m0 = T:GuildMarks(craft)
  st.lifeGlim = 25 * K; st.runRec = 150
  T:DeepdelveDescend()
  ck(st.strata.n == 2 and T:GuildMarks(craft) == m0 + 100, "Stratum II: 100 Guild Marks")
  T:DeepdelveStratumRewards()
  ck(T:GuildMarks(craft) == m0 + 100, "never twice")
  -- titles at Stratum 5 and 10
  T.db.titles = {}
  st.strata.n, st.strata.paid = 4, 4
  st.lifeGlim, st.runRec = 36 * K, 150
  T:DeepdelveDescend()
  ck(st.strata.n == 5 and T.db.titles["the Stratum Delver"] and not T.db.titles["of the Deep Strata"], "the Stratum Delver")
  st.strata.n, st.strata.paid = 9, 9
  st.lifeGlim, st.runRec = 49 * K, 150
  T:DeepdelveDescend()
  ck(T.db.titles["of the Deep Strata"], "of the Deep Strata")
  ck(DD.Roman(4) == "IV" and DD.Roman(10) == "X" and DD.Roman(14) == "XIV", "Roman numerals")
  -- selling the business never touches Deepdelve, and the module has no reset
  local inList = false
  for _, m in ipairs(T.PROF_MODULES) do if m == PG.MODULE then inList = true end end
  ck(inList and PG.MODULE.reset == nil and PG.MODULE.key == "mining", "Deepdelve's module has no reset")
  local dd = s.dd
  local glim, stones = st.glim, st.strata.stones
  s.lifetime = 1e14
  ck(T:PrestigeTrade(), "sold")
  ck(T:ProfState().dd == dd and st.strata.stones == stones and st.glim == glim, "the sale leaves Deepdelve alone")
  -- boosts
  for _, bt in ipairs(DD.STRATA_BOOSTS) do ck(T:TestBoost(bt[1]), "boost " .. bt[1]) end
  T:TestBoost("dd_strata_ready")
  local info = T:DeepdelveStrata()
  ck(info.gain >= 3 and info.can, "the ready boost: " .. info.gain)
''', "strata")


def _perks(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  cat("MAGE")
  local st = T:DeepdelveState()
  local sa = st.strata
  sa.stones, sa.pts = 60, 60
  -- costs by rank, maximum ranks, Points
  ck(T:DeepdelveBuyPerk("lift") and sa.perks.lift == 1 and sa.pts == 59, "Lift Pass 1 for 1 Point")
  ck(T:DeepdelveBuyPerk("lift") and sa.pts == 57, "rank 2 for 2")
  ck(T:DeepdelveBuyPerk("ember") and sa.perks.ember == 1 and sa.pts == 52 and T:DeepdelveLoadout(1, {}).ember == 1, "Ember Heart (M8) for 5 Points")
  ck(T:DeepdelveBuyPerk("ninth") and not T:DeepdelveBuyPerk("ninth"), "Ninth Life has one rank")
  ck(T:DeepdelveLoadout(1, {}).ninth, "Ninth Life in the loadout")
  ck(T:DeepdelveBuyPerk("satchel") and T:DeepdelveKitSlots() == 3, "Bigger Satchel: a 3rd slot for a Mage")
  ck(T:DeepdelveBuyPerk("deep") and T:DeepdelveLoadout(1, {}).pouch == N.POUCH + N.DEEP_POCKETS, "Deep Pockets")
  ck(T:DeepdelveBuyPerk("luck") and select(2, T:PGPity("dd")) == 10, "Old Miner's Luck: pity at 10")
  st.up.drill = 2
  ck(T:DeepdelveBuyPerk("steady") and near(T:DeepdelveDrillShare(), 0.003), "Steady Drill: +0.1%")
  ck(T:DeepdelveBuyPerk("head") and st.up.pick == 4 and st.up.paws == 4, "Head Start lifts this run at once")
  sa.pts = 0
  ck(select(2, T:DeepdelveBuyPerk("head")) == "pts", "Points run out")
  -- Lift Pass 2 keeps the stops through biome 4, Head Start starts the run at 4
  st.lifts = { [2] = true, [3] = true, [4] = true, [5] = true, [7] = true }
  st.up.pick, st.up.paws = 30, 12
  st.lifeGlim, st.runRec = 1e9, 200
  T:DeepdelveDescend()
  ck(st.lifts[2] and st.lifts[3] and st.lifts[4] and not st.lifts[5] and not st.lifts[7], "Lift Pass 2 keeps stops through biome 4")
  ck(T:DeepdelveCanStartAt(4) and not T:DeepdelveCanStartAt(5), "and dives start there")
  ck(st.up.pick == 4 and st.up.paws == 4 and st.up.oil == 0, "Head Start: Pickaxe and Strong Paws at 4")
  -- perk text
  for _, p in ipairs(DD.PERKS) do
    for r = 0, #p.costs do
      local t = DD.PerkText(p.key, r)
      ck(t ~= "" and not t:find("!", 1, true), "perk text " .. p.key)
      ck(#t <= 44, "the perk card's one line fits: " .. t)
    end
    ck(DD.PerkHow(p.key) ~= "" and not DD.PerkHow(p.key):find("!", 1, true), "perk tooltip " .. p.key)
  end
  ck(DD.PerkText("satchel", 1) == "One more Dive Kit slot", "Bigger Satchel never names a slot number")
  -- merging two cats: the best Stratum, Stones, perks and payouts, Points recomputed
  local a = DD.Defaults(); local b = DD.Defaults()
  a.strata = { n = 4, stones = 9, pts = 2, perks = { lift = 3 }, paid = 4 }
  b.strata = { n = 2, stones = 5, pts = 5, perks = { deep = 1 }, paid = 2 }
  DD.GAME.merge(a, b)
  ck(b.strata.n == 4 and b.strata.stones == 9 and b.strata.paid == 4 and b.strata.perks.lift == 3 and b.strata.perks.deep == 1, "merged")
  ck(b.strata.pts == 9 - (1 + 2 + 3) - 1, "Points recomputed: " .. b.strata.pts)
  -- save repair
  sa.paid = "x"
  st = T:DeepdelveState()
  ck(st.strata.paid == 0, "paid repaired")
''', "perks")
