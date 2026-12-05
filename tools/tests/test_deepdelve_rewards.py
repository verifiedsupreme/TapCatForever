# Deepdelve economy and guardrails (1.8.0 flagship mini-game), milestone M4: rewards into the main game.
# 1 Gold: a dive pays seconds x income x (1 + 0.02 R) into lifetime (Renown once); the parts of the
#   seconds (base, depth, ore, Silver/Gold/Truesilver), a knockout halves the dive part, a short dive pays
#   only its ore; the daily cap (full to 7,200 s, then 25%, nothing past 10,800 s: 8,100 s a day).
#   (Cache gold outside the cap comes with the caches in M6.)
# 2 Rare finds: a rare node dug in a dive banks as a find, 2 a day per cat; pity grows on dives that
#   reach a rare-bearing biome and makes the next node sure at 12 (10 with Old Miner's Luck); a non-Mining
#   cat gets its own family's find of the same tier; automation never gives one. Rare nodes: placed the
#   same in any reading order, none above the Flooded Deadmines, only Black Diamond there, Blood of the
#   Mountain only from Blackrock Depths, about 1 dive in 3 (a Mining cat's chance x1.25), none once the
#   day's finds are in.
# 3 TapCoins: two cats on one account share the 40 a day cap, the day's first dive pays once per account,
#   record dives pay 2 (5 a day), biome-first coins are paid once per account (the second cat gets its
#   card and no coins); automation pays none. Chests a week per account: a third bigger chest becomes a
#   Pouch, a sixth Pouch Trade Gold (Prize Tickets with the Darkmoon Faire). (Map pieces come with M6.)
# 5 Upgrades: cost formulas, caps, record gates (M7: the Fire Ward, drills and track), the lift needs the record,
#   the loadout follows the levels (bombs, Ore Sense, the Depth Gauge); the Bigger Satchel and Old Miner's
#   Luck perks; PrestigeTrade leaves s.dd untouched and the Deepdelve module has no reset.
# 6 Mining bonus: a Warrior's ore per block follows OpMatsPerCycle / 4; the real tool level raises pick
#   power, capped at +50%; denser ore and a longer Ore Sense with Mining skill. (Foremen: M7.)
# 7 (M4 part) Real ore: 600 blocks a day per cat (M8's sim retune; 400 before), the rest smelted into Glimmer at half value; "Sell ore
#   my cat can't craft with" sells at once, but never ore a Mining cat on the account can use or an open
#   Weekly Commission asks for; Mining cats never sell.
# 8 Save: a fresh cat gets the defaults, broken types are repaired, merging two cats merges dd.
# Also: the Dive Kit (slots, packing from the Bag, lamps, bandages and auto, a packed lunch, Blackmouth
# oil, elixirs, rope ladders, wicks, the Fishing Hook, use spends from the Bag), bombs, Ore Sense, the
# Depth Gauge, test boosts and plain player-facing text. The Fishing Hook's fish: 3 a day per account
# however many dives and cats cast, then Glimmer that stays out of the haul's base and the drill rate.
import os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")


def check(seed, load_addon):
    _gold(seed, load_addon)
    _rare(seed, load_addon)
    _coins(seed, load_addon)
    _upgrades(seed, load_addon)
    _mining(seed, load_addon)
    _ore(seed, load_addon)
    _save(seed, load_addon)
    _kit(seed, load_addon)
    _hook(seed, load_addon)
    _text()
    print("deepdelve rewards section (gold in income seconds with Renown once and the daily cap, rare finds with "
          "caps, pity and family swap, rare nodes, TapCoins per account and biome firsts, upgrades and gates, "
          "the Mining bonus, real ore with the day's limit and the sell setting, save state, the Dive Kit, "
          "bombs, Ore Sense and the Depth Gauge, the Fishing Hook's daily fish, boosts, plain text): all checks passed")


PRELUDE = r'''
  local T = TapCatForever
  local DD, PG, N = T.DD, T.PG, T.DD.N
  local B, BLOCKS = DD.B, DD.BLOCKS
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local function near(a, b, eps) return math.abs((a or 0) - (b or 0)) <= (eps or 1e-6) * math.max(1, math.abs(b or 0)) end
  local function steps(d, n) for _ = 1, n do d:Step(0.05) end end
  _now = 1900000000 - 1900000000 % 86400 + 3600   -- 01:00 realm time on some day
  time = function() return _now end
  GetServerTime = function() return _now end
  T.Print = function() end
  T.db.ui = T.db.ui or {}; T.db.ui.testMode = true   -- the test boosts run only in test mode
  -- these rules are checked without creatures (test_deepdelve_hazards.py checks them)
  table.insert(DD.INIT_HOOKS, function(d) d.SpawnMob = function() end; d.MobsTick = function() end end)
  -- a banked result as a dive would give it
  local function fake(t)
    local r = { kind = "headup", ko = false, koFactor = 1, deep = 0, biome = 1, glim = 0, ore = {}, oreBlocks = 0,
                gems = {}, blocks = 0, runSecs = 120, rate = 0, kobolds = 0, finds = {}, fish = {}, used = {} }
    for k, v in pairs(t or {}) do r[k] = v end
    return r
  end
  local function bank(t, class) return T:DeepdelveBank(fake(t), class) end
  local function cat(class) T.db.class = class; T.tradeClass = nil end
'''


def _run(lua, body, what):
    r = lua.execute(PRELUDE + body + "\n  return table.concat(fails, '; ')")
    if r:
        raise AssertionError("deepdelve rewards %s: %s" % (what, r))


def _gold(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  cat("WARRIOR")
  local s = T:ProfState()
  s.renown = 10
  T.GatherIncome = function(self, fam) return 1000 end
  local hall = T.HallGoldMult and T:HallGoldMult() or 1
  local mon = T.MonumentMult and T:MonumentMult() or 1
  local K = 1000 * 1.2 * hall * mon
  -- Renown once: delta lifetime == seconds x income x (1 + 0.02 R)
  local l0 = s.lifetime
  local rep = bank({ biome = 3, oreBlocks = 10, ore = { copper = 10 }, deep = 60 })
  local secs = 20 + 15 * 3 + 2 * 10
  ck(rep.goldSecs == secs and rep.paidSecs == secs, "the seconds: " .. tostring(rep.goldSecs))
  ck(near(s.lifetime - l0, secs * K) and near(rep.gold, s.lifetime - l0), "Renown once: " .. (s.lifetime - l0) .. " vs " .. secs * K)
  ck(DD.GoldSeconds(fake({ biome = 10, oreBlocks = 500 })) == 20 + 135 + 120, "depth and ore seconds are capped")
  -- Silver, Gold and Truesilver pay seconds, not ore
  rep = bank({ biome = 4, oreBlocks = 4, ore = { silver = 2, gold = 1, truesilver = 1 } })
  ck(rep.goldSecs == 20 + 60 + 8 + 20 + 20 + 40, "valuable ore seconds: " .. rep.goldSecs)
  ck((s.mats.silver or 0) == 0 and (s.mats.gold or 0) == 0, "no Silver or Gold in the Bag")
  -- a knockout halves the dive part; a short dive pays only its ore
  ck(DD.GoldSeconds(fake({ biome = 3, koFactor = 0.5, oreBlocks = 5 })) == (20 + 45) * 0.5 + 10, "knockout halves the dive part")
  ck(DD.GoldSeconds(fake({ biome = 3, runSecs = 10, oreBlocks = 5 })) == 10, "a 10 s dive pays only its ore")
  -- the daily cap: full to 7,200 s, then 25% to 10,800 s, nothing past it (8,100 s a day)
  T:TestBoost("dd_rewards_day")
  local paid = 0
  for i = 1, 60 do local r = bank({ biome = 9, oreBlocks = 60 }); paid = paid + r.paidSecs end
  ck(near(paid, 8100), "a day pays 8,100 s at most: " .. paid)
  ck(bank({ biome = 9, oreBlocks = 60 }).gold == 0, "nothing more today")
  _now = _now + 86400
  ck(bank({ biome = 2 }).paidSecs == 50, "a new day pays again")
  -- automation pays no gold
  PG.inIdle = true
  l0 = s.lifetime
  rep = bank({ biome = 3, oreBlocks = 10 })
  ck(rep.gold == 0 and s.lifetime == l0, "the helper pays no Trade Gold")
  PG.inIdle = false
''', "gold")


def _rare(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  cat("WARRIOR")
  local s = T:ProfState()
  local st = T:DeepdelveState()
  -- two a day per cat
  local got = 0
  for i = 1, 3 do local r = bank({ biome = 3, finds = { "blackdiamond" } }); got = got + #r.finds end
  ck(got == 2 and s.mats.blackdiamond == 2, "two finds a day: " .. got)
  ck(T:DeepdelveLoadout(1).rareChance == 0, "no rare node once the day's finds are in")
  ck(T.ddReport.findsLost == 1, "the report says one was lost")
  _now = _now + 86400
  -- a non-Mining cat gets its own family's find of the same tier
  cat("HUNTER")
  bank({ biome = 3, finds = { "blackdiamond" } }); bank({ biome = 7, finds = { "bloodmountain" } })
  local hs = T:ProfState()
  ck(hs.mats.warbear == 1 and hs.mats.pristinehide == 1 and (hs.mats.blackdiamond or 0) == 0, "Skinning finds")
  cat("MAGE")
  bank({ biome = 5, finds = { "starruby" } })
  ck(T:ProfState().mats.demonicrune == 1, "Tailoring find")
  -- pity: a dive that reaches a rare-bearing biome without a find adds 1; at 12 the next node is sure
  cat("WARRIOR")
  st = T:DeepdelveState()
  st.pg.pity = 0
  bank({ biome = 2 })
  ck(st.pg.pity == 0, "no pity above the Deadmines")
  for i = 1, 10 do bank({ biome = 3 }) end
  ck(st.pg.pity == 10 and not T:DeepdelveLoadout(1).rareSure, "ten misses: " .. st.pg.pity)
  bank({ biome = 4 })
  ck(st.pg.pity == 11 and T:DeepdelveLoadout(1).rareSure, "the 12th dive is sure")
  bank({ biome = 3, finds = { "blackdiamond" } })
  ck(st.pg.pity == 0, "a find resets pity")
  st.strata.perks.luck = 1
  st.pg.pity = 9
  ck(T:DeepdelveLoadout(1).rareSure and select(2, T:PGPity("dd")) == 10, "Old Miner's Luck: pity at 10")
  st.strata.perks.luck = 0
  -- automation never gives one
  PG.inIdle = true
  local before = s.mats.blackdiamond
  bank({ biome = 3, finds = { "blackdiamond" } })
  ck(s.mats.blackdiamond == before, "the helper finds nothing rare")
  PG.inIdle = false

  -- rare nodes in the mine
  local function node(seed, start)
    local d = DD.NewDive(seed, { rareChance = 1, rareSure = true, start = start })
    local p = d.rarePlan
    if not p then return nil end
    d:Cell(p.r, p.c)
    return p, d
  end
  local counts, bad = { [B.r_blackdiamond] = 0, [B.r_starruby] = 0, [B.r_bloodmountain] = 0 }, {}
  for k = 1, 150 do
    local p, d = node(BASESEED + k, 1)
    if not p or not p.placed or d:Cell(p.r, p.c) ~= B.r_blackdiamond or DD.BiomeIndex(p.r) ~= 3 then bad[#bad + 1] = "surface " .. k end
  end
  for k = 1, 150 do
    local p, d = node(BASESEED + k, 5)
    if not p or DD.BiomeIndex(p.r) ~= 5 or p.id == B.r_bloodmountain then bad[#bad + 1] = "uldaman " .. k
    else counts[p.id] = counts[p.id] + 1 end
    if p and d:Cell(p.r, p.c) ~= p.id then bad[#bad + 1] = "not placed " .. k end
  end
  ck(#bad == 0, "nodes: " .. table.concat(bad, ", "))
  ck(counts[B.r_blackdiamond] > counts[B.r_starruby] and counts[B.r_starruby] > 20, "60/30 in Uldaman: " .. counts[B.r_blackdiamond] .. "/" .. counts[B.r_starruby])
  -- (M7) Blackrock Depths is open: Blood of the Mountain from there down, never in Ragnaros's chamber
  local blood = 0
  for k = 1, 150 do local p = node(BASESEED + k, 7); if p and p.id == B.r_bloodmountain then blood = blood + 1 end end
  ck(blood > 3 and blood < 40 and DD.BiomeOpen(7) and DD.LAST_OPEN == 10, "Blood of the Mountain in Blackrock Depths: " .. blood)
  -- a dive from the surface holds a node in each open rare-bearing biome, each rolled for its own depth,
  -- so digging down by hand can turn up a Star Ruby too
  local ruby, deadBad = 0, {}
  for k = 1, 150 do
    local d = DD.NewDive(BASESEED + k, { rareChance = 1, rareSure = true, start = 1 })
    local ps = d.rarePlans or {}
    if #ps ~= 7 or ps[1] ~= d.rarePlan then deadBad[#deadBad + 1] = "plans " .. k end
    for _, p in ipairs(ps) do
      if DD.BiomeIndex(p.r) ~= p.biome then deadBad[#deadBad + 1] = "row " .. k end
      if p.biome < 5 and p.id ~= B.r_blackdiamond then deadBad[#deadBad + 1] = "tier " .. k end
      if p.biome >= 5 and p.id == B.r_starruby then ruby = ruby + 1 end
    end
  end
  ck(#deadBad == 0, "a node a biome: " .. table.concat(deadBad, ", "))
  ck(ruby > 120 and ruby < 330, "Star Ruby nodes on dives from the surface: " .. ruby)
  -- the first node dug is the dive's find: the others crumble back into rock
  do
    local d = DD.NewDive(BASESEED + 5, { rareChance = 1, rareSure = true, start = 1 })
    for _, p in ipairs(d.rarePlans) do d:Cell(p.r, p.c) end
    local p1, p2 = d.rarePlans[1], d.rarePlans[2]
    ck(p1.placed and p2.placed and d:Cell(p2.r, p2.c) == p2.id, "every node laid")
    d:FoundRare(DD.BLOCKS[p1.id], p1.r, p1.c)
    ck(#d.finds == 1 and d:Cell(p2.r, p2.c) == p2.was and d:Cell(p2.r, p2.c) ~= p2.id, "the rest crumble")
    d:FoundRare(DD.BLOCKS[p2.id], p2.r, p2.c)
    ck(#d.finds == 1, "one find a dive")
  end
  -- the same in any reading order
  local p1, d1 = node(BASESEED, 1)
  local d2 = DD.NewDive(BASESEED, { rareChance = 1, rareSure = true, start = 1 })
  for r = 399, 0, -10 do d2:Cell(r, 3) end
  ck(d2:Cell(p1.r, p1.c) == B.r_blackdiamond, "the node is where it is in any reading order")
  -- about one dive in three
  local n = 0
  for k = 1, 600 do if DD.NewDive(BASESEED + k, { rareChance = 1 / 3 }).rarePlan then n = n + 1 end end
  ck(n > 160 and n < 240, "1 in 3 dives: " .. n)
  ck(near(T:DeepdelveLoadout(1).rareChance, 1 / 3 * 1.25), "a Mining cat's chance x1.25")
  cat("MAGE")
  T:DeepdelveState().pg.pity = 0
  ck(near(T:DeepdelveLoadout(1).rareChance, 1 / 3), "everyone else 1 in 3")
  -- digging a node: the Lockbox keeps it, the bank turns it into a find
  cat("WARRIOR")
  _now = _now + 86400
  local p, d = node(BASESEED + 3, 1)
  d.class = "WARRIOR"
  steps(d, 20)
  d:Teleport(p.r - 1, p.c)
  d:SetCell(p.r - 1, p.c, 0)
  local ko = d:Result()
  d:Break(p.r, p.c, p.id)
  local res = d:Result()
  ck(#res.finds == 1 and res.finds[1] == "blackdiamond" and res.gems.r_blackdiamond == 1, "the node in the Lockbox")
  d:Finish("ko")
  ck(d.result.finds[1] == "blackdiamond", "a knockout keeps it")
  local before2 = s.mats.blackdiamond
  T:DeepdelveBank(d.result, "WARRIOR")
  ck(s.mats.blackdiamond == before2 + 1, "banked as a find")
  -- Blasting Powder breaks a node into the Lockbox too
  local p3, d3 = node(BASESEED + 4, 1)
  steps(d3, 20)
  d3:Teleport(p3.r - 2, p3.c)
  d3:Blast(p3.r, p3.c, 1, "bomb")
  ck(#d3:Result().finds == 1, "a blast finds it")
'''.replace("BASESEED", str(seed % 10000 + 7)), "rare finds")


def _coins(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  T.GatherIncome = function() return 10 end
  cat("WARRIOR")
  local c0 = T.db.coins
  -- two cats share the account's 40 a day
  ck(T:PGCoins("dd", 30) == 30, "first cat 30")
  cat("MAGE")
  ck(T:PGCoins("dd", 30) == 10 and T:PGCoinsLeft("dd") == 0, "second cat only the rest")
  ck(T.db.coins == c0 + 40, "40 a day: " .. (T.db.coins - c0))
  _now = _now + 86400
  -- the day's first dive pays once per account; record dives 2, 5 a day per account
  cat("WARRIOR")
  local rep = bank({ biome = 1, deep = 5 })
  ck(rep.firstBank and rep.coins == 5 + 2, "first dive and a record: " .. rep.coins)
  ck(bank({ biome = 1, deep = 5 }).coins == 0, "no record, no coins")
  cat("MAGE")
  rep = bank({ biome = 1, deep = 3 })
  ck(not rep.firstBank and rep.coins == 2, "the second cat's first dive isn't the day's first: " .. rep.coins)
  ck(bank({ biome = 1, deep = 5, runSecs = 10 }).coins == 2, "a record dive")
  local recs = 0
  for i = 1, 6 do recs = recs + bank({ biome = 1, deep = 5 + i }).coins end
  ck(recs == 2 * 2, "5 record dives a day per account (3 already paid): " .. recs)
  -- biome-first coins: once per account; the second cat gets its card and no coins
  _now = _now + 86400
  T.db.coins = 0
  cat("WARRIOR")
  local a = T:DeepdelveAccount()
  rep = bank({ biome = 3, deep = 60, runSecs = 10 })
  ck(rep.firstCoins == 25 + 50 and a.biomeFirst[2] and a.biomeFirst[3] and not a.biomeFirst[4], "Copper and the Deadmines: " .. rep.firstCoins)
  ck(T.db.coins == 75 + 2, "outside the daily cap: " .. T.db.coins)
  local st = T:DeepdelveState()
  ck(st.firsts[1] == PG.Day() - 1 and st.firsts[3] == PG.Day() and #rep.firsts == 2, "the cat's own first reaches (Elwynn the day before)")
  ck(bank({ biome = 3, deep = 61, runSecs = 10 }).firstCoins == 0, "once")
  cat("MAGE")
  rep = bank({ biome = 3, deep = 70, runSecs = 10 })
  ck(rep.firstCoins == 0 and #rep.firsts == 2 and T:DeepdelveState().firsts[3], "the second cat: its card, no coins")
  local sum = 0
  for b = 2, 10 do sum = sum + DD.BIOME_COINS[b] end
  ck(sum == 1800 and DD.BIOME_COINS[10] == 500, "biome firsts add up to 1,800")
  -- automation pays none
  PG.inIdle = true
  local c1 = T.db.coins
  bank({ biome = 4, deep = 100 })
  ck(T.db.coins == c1 and not a.biomeFirst[4], "the helper pays no TapCoins")
  PG.inIdle = false
  -- nothing here touches the Casino: TapCoins are only paid, never taken
  ck(T.db.coins >= c1, "no TapCoins spent")
  -- (M7) the deep halls pay their first-reach coins, and (M8) Ragnaros's chamber its 500
  cat("WARRIOR")
  rep = bank({ biome = 10, deep = 400, runSecs = 10 })
  ck(a.biomeFirst[7] and a.biomeFirst[8] and a.biomeFirst[9] and a.biomeFirst[10] and DD.BiomeCoins(10) == 500 and DD.BiomeCoins(9) == 400,
    "TapCoins for the chamber, once: " .. rep.firstCoins)
  ck(T:DeepdelveState().firsts[10], "the cat's own card records the reach")
  -- and its rows pay their own record bonus
  ck(DD.BiomeValue(7) == DD.BIOMES[7].v and DD.BiomeValue(10) == DD.BIOMES[10].v and DD.BiomeValue(5) == DD.BIOMES[5].v, "record rows by biome")
  do
    local rd = DD.NewDive(BASESEED, { rec = 0, runRec = 0 })
    steps(rd, 25)
    rd.deep = DD.BIOMES[7].top + 9
    local r1 = rd:Result().record
    local want = 0
    for row = 1, rd.deep do want = want + DD.BiomeValue(DD.BiomeIndex(row)) end
    ck(near(r1, want) and r1 < want + 10 * (DD.BIOMES[7].v - DD.BIOMES[6].v), "the record bonus through Blackrock Depths: " .. r1)
  end
  cat("MAGE")
  -- chests, per account a week: a third bigger chest becomes a Pouch, a sixth Pouch becomes Trade Gold
  local awarded, tickets = {}, 0
  T.AwardChest = function(self, key) awarded[#awarded + 1] = key end
  T.AddTickets = nil
  local got = {}
  cat("WARRIOR")
  for i = 1, 3 do got[#got + 1] = (T:DeepdelveChest("strong")) end
  cat("MAGE")
  for i = 1, 4 do got[#got + 1] = (T:DeepdelveChest("pouch")) end
  local kind, gold = T:DeepdelveChest("pouch")
  ck(table.concat(got, ",") == "chest,chest,pouch,pouch,pouch,pouch,pouch", "the week's chests: " .. table.concat(got, ","))
  ck(table.concat(awarded, ",") == "strong,strong,pouch,pouch,pouch,pouch,pouch", "into the Treasure Bag: " .. table.concat(awarded, ","))
  ck(kind == "gold" and gold > 0 and #awarded == 7, "the sixth Pouch is Trade Gold: " .. tostring(kind) .. " " .. tostring(gold))
  -- with the Darkmoon Faire in, a Pouch pays Prize Tickets instead
  _now = _now + 7 * 86400
  T.AddTickets = function(self, n) tickets = tickets + n end
  ck(T:DeepdelveChest("pouch") == "pouch" and tickets == PG.POUCH_TICKETS and #awarded == 7, "a Pouch as Prize Tickets")
  ck(T:DeepdelveChest("strong") == "chest" and awarded[8] == "strong", "a new week, a bigger chest again")
  PG.inIdle = true
  ck(T:DeepdelveChest("strong") == nil and #awarded == 8, "the helper gives no chests")
  PG.inIdle = false
  T.AddTickets = nil
''', "coins")


def _upgrades(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  cat("MAGE")
  local st = T:DeepdelveState()
  -- cost formulas and caps
  for _, u in ipairs(DD.UPGRADES) do
    ck(DD.UpgradeCost(u.key, 0) == DD.Round2(u.base), "base cost " .. u.key)
    local L = math.min(3, u.max - 1)
    ck(DD.UpgradeCost(u.key, L) == DD.Round2(u.base * u.growth ^ L), "cost at " .. L .. " " .. u.key)
    ck(DD.UpgradeCost(u.key, u.max) == nil, "capped " .. u.key)
  end
  ck(DD.UpgradeCost("powder", 2) == 600 and DD.UpgradeCost("sense", 1) == 520 and DD.UpgradeCost("gauge", 2) == 9000, "design costs")
  -- record gates
  local function open(k) return T:DeepdelveUpgradeOpen(k) end
  ck(open("pick") and open("oil") and not open("cart") and not open("sense") and not open("brawl"), "start")
  st.runRec = 12
  ck(open("cart") and open("sense") and open("brawl") and not open("powder") and not open("fur"), "the Copper record")
  st.runRec = 50
  ck(open("powder") and open("fur") and not open("luck") and not open("gauge"), "the Tin record")
  st.runRec = 95
  ck(open("luck") and open("gauge") and not open("ear"), "the Iron record; the Ear waits for a geode")
  -- (M7) the Drill Rig at the Iron record, the Track at Mithril, the Fire Ward at Blackrock Depths
  st.glim = 1e9
  ck(open("drill") and not open("track") and not open("ward"), "the drill at the Iron record")
  st.runRec = 145
  ck(open("track") and not open("ward"), "the track at Uldaman")
  st.runRec = 399
  ck(T:DeepdelveBuy("ward") and T:DeepdelveBuy("drill") and T:DeepdelveBuy("track"), "M7 upgrades on sale")
  st.up.ward, st.up.drill, st.up.track = 0, 0, 0
  ck(T:DeepdelveBuy("powder") and st.up.powder == 1, "a buy")
  -- the lift needs the record
  st.runRec = 40
  ck(not T:DeepdelveBuyLift(3) and T:DeepdelveBuyLift(2), "a lift needs the record")
  -- the loadout follows the levels
  st.up.powder, st.up.sense, st.up.gauge = 4, 2, 1
  local lo = T:DeepdelveLoadout(1)
  ck(lo.bombs == 4 and lo.bombR == 1 and lo.sense == 2 and lo.gauge == 1, "bombs, sense, gauge")
  st.up.powder = 5
  ck(T:DeepdelveLoadout(1).bombR == 2, "Dense Blasting Powder: radius 2")
  -- perks: the Bigger Satchel adds a slot
  ck(T:DeepdelveKitSlots() == 2, "two slots")
  st.strata.perks.satchel = 1
  ck(T:DeepdelveKitSlots() == 3, "Bigger Satchel")
  cat("WARRIOR")
  local ws = T:DeepdelveState()
  ck(T:DeepdelveKitSlots() == 3, "a Mining cat's third slot")
  ws.strata.perks.satchel = 1
  ck(T:DeepdelveKitSlots() == 4, "4 at most")
  -- selling the business leaves Deepdelve alone; the module has no reset
  for _, m in ipairs(T.PROF_MODULES) do if m == PG.MODULE then ck(m.reset == nil, "the module has no reset") end end
  ws.glim, ws.rec, ws.up.pick = 1234, 77, 9
  local s = T:ProfState()
  s.lifetime = 1e14
  ck(T:PrestigeTrade(), "sold")
  local after = T:DeepdelveState()
  ck(after == ws and after.glim == 1234 and after.rec == 77 and after.up.pick == 9, "the sale leaves s.dd untouched")
''', "upgrades")


def _mining(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  cat("WARRIOR")
  local s = T:ProfState()
  T.OpMatsPerCycle = function(self, prof, i) return 10 * i end
  -- ore per block: max(1, floor(OpMatsPerCycle / 4)) of the matching vein
  local m0 = s.mats.iron or 0
  bank({ ore = { iron = 3, copper = 2 }, oreBlocks = 5 })
  ck(s.mats.iron - m0 == 3 * 7 and (s.mats.copper or 0) == 2 * 2, "rich ore: " .. (s.mats.iron - m0) .. " " .. tostring(s.mats.copper))
  T.OpMatsPerCycle = function() return 2 end
  ck(T:DeepdelveOreYield("copper") == 1, "at least 1 a block")
  -- every other cat: 1 a block
  cat("MAGE")
  T:DeepdelveSetSellOre(false)
  T.OpMatsPerCycle = function(self, prof, i) return 10 * i end
  bank({ ore = { iron = 3 }, oreBlocks = 3 })
  ck(T:ProfState().mats.iron == 3 and T:DeepdelveOreYield("iron") == 1, "1 a block")
  -- the real Pickaxe: +1% a level, +50% at most
  cat("WARRIOR")
  local st = T:DeepdelveState()
  st.up.pick = 4
  T.ToolLevel = function() return 20 end
  ck(near(T:DeepdelveLoadout(1).power, 1.17 ^ 4 * 1.2), "tool level 20: +20%")
  T.ToolLevel = function() return 200 end
  ck(near(T:DeepdelveLoadout(1).power, 1.17 ^ 4 * 1.5), "capped at +50%")
  cat("MAGE")
  ck(near(T:DeepdelveLoadout(1).power, 1.17 ^ T:DeepdelveState().up.pick), "no bonus for a Tailoring cat")
  -- denser ore, Ore Sense by Mining skill
  cat("WARRIOR")
  ck(near(T:DeepdelveLoadout(1).oreMult, 1.15), "ore density +15%")
  local real = T.ProfSkill
  T.ProfSkill = function(self, p) return p == "mining" and 150 or 1 end
  ck(T:DeepdelveLoadout(1).senseBonus == 1, "Mining 150: +1")
  T.ProfSkill = function(self, p) return p == "mining" and 300 or 1 end
  ck(T:DeepdelveLoadout(1).senseBonus == 2, "Mining 300: +2")
  T.ProfSkill = real
  -- more ore in the mine for the dense loadout
  local function count(lo)
    local n = 0
    for k = 1, 20 do
      local d = DD.NewDive(BASESEED + k, lo)
      for r = 12, 49 do for c = 1, 15 do if BLOCKS[d:Cell(r, c)].kind == "ore" then n = n + 1 end end end
    end
    return n
  end
  local a, b = count({}), count({ oreMult = 1.15 })
  ck(b > a * 1.05, "denser ore: " .. a .. " to " .. b)
'''.replace("BASESEED", str(seed % 10000 + 11)), "mining bonus")


def _ore(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  T.GatherIncome = function() return 10 end
  -- 600 blocks a day per cat; the rest is smelted into Glimmer at half value
  ck(N.ORE_DAY == 600, "the day's ore limit")
  cat("WARRIOR")
  T.OpMatsPerCycle = function() return 4 end
  local s, st = T:ProfState(), T:DeepdelveState()
  local g0 = st.glim
  local rep = bank({ ore = { copper = 550 }, oreBlocks = 550, glim = 0 })
  ck(rep.smelt == 0 and s.mats.copper == 550, "under the limit")
  rep = bank({ ore = { copper = 30, iron = 50 }, oreBlocks = 80 })
  -- the most valuable first: 50 iron fit, then 0 copper; 30 copper smelt at 1 Glimmer each
  ck(s.mats.iron == 50 and s.mats.copper == 550 and rep.smelt == 30 * 2 * 0.5 and rep.smeltN == 30, "past 600: " .. tostring(rep.smelt))
  ck(st.glim == g0 + 30 and T.ddReport.total == st.glim, "smelted into Glimmer")
  ck(T:DeepdelveToday().ore == 600, "today's ore")
  -- the other cat has its own 600
  cat("MAGE")
  T:DeepdelveSetSellOre(false)
  bank({ ore = { copper = 10 }, oreBlocks = 10 })
  ck(T:ProfState().mats.copper == 10, "per cat")
  _now = _now + 86400
  -- the sell setting: on by default for a non-Mining cat, never ore a Mining cat on the account can use
  cat("WARRIOR"); T:DeepdelveState()
  cat("MAGE")
  local ms = T:ProfState()
  T:DeepdelveState().sellOre = nil
  ck(T:DeepdelveSellsOre(), "on by default")
  ms.mats.tin = 0
  rep = bank({ ore = { tin = 4 }, oreBlocks = 4 })
  ck(ms.mats.tin == 4 and rep.bag[1].kept == "cat", "kept for the Warrior: " .. tostring(rep.bag[1].kept))
  -- with no Mining cat on the account it sells at once, plain (no Renown)
  T.db.classData.WARRIOR.trade = nil
  ms.renown = 50
  local l0 = ms.lifetime
  rep = bank({ ore = { tin = 4 }, oreBlocks = 4, runSecs = 10 })
  local tinV = T.MAT_BY_KEY.tin.value
  ck(ms.mats.tin == 4 and rep.bag[1].sold == 4 and near(rep.bag[1].gold, 4 * tinV * (T.MonumentMult and T:MonumentMult() or 1)), "sold plain: " .. tostring(rep.bag[1].gold))
  -- an open Weekly Commission keeps the ore it asks for
  T.CommissionBoard = function() return { { claimed = false, parts = { mining = { done = false, mats = { { 3, 100 } } } } } } end
  rep = bank({ ore = { iron = 2, tin = 1 }, oreBlocks = 3, runSecs = 10 })
  local kept, sold = {}, {}
  for _, e in ipairs(rep.bag) do kept[e.mat] = e.kept; sold[e.mat] = e.sold end
  ck(kept.iron == "commission" and sold.tin == 1, "the commission's iron is kept")
  T.CommissionBoard = function() return { { claimed = false, parts = { mining = { done = true, mats = { { 3, 100 } } } } } } end
  rep = bank({ ore = { iron = 2 }, oreBlocks = 2, runSecs = 10 })
  ck(rep.bag[1].sold == 2, "a part already in asks for nothing")
  -- the toggle turns it off; a Mining cat never sells
  T:DeepdelveSetSellOre(false)
  ck(not T:DeepdelveSellsOre(), "off")
  cat("WARRIOR")
  T:DeepdelveState().sellOre = true
  ck(not T:DeepdelveSellsOre(), "a Mining cat keeps its ore")
''', "real ore")


def _save(seed, load_addon):
    lua = load_addon()
    _run(lua, r'''
  cat("MAGE")
  local st = T:DeepdelveState()
  ck(type(st.firsts) == "table" and type(st.seen) == "table" and st.sellOre == nil and #st.kit == 3, "defaults")
  ck(st.kitAuto.bandage == true and type(st.pg.pity) == "number", "kit and pity defaults")
  local s = T:ProfState()
  s.dd = { glim = 5, firsts = { [3] = "20000", [99] = 2, x = 1, [4] = -1 }, seen = { lamp = true, rope = 5, [3] = true },
           sellOre = "yes", kit = { "lamp", 7 }, kitAuto = { bandage = "on" }, pg = { pity = "x" } }
  st = T:DeepdelveState()
  ck(st.firsts[3] == 20000 and st.firsts[99] == nil and st.firsts.x == nil and st.firsts[4] == nil, "firsts repaired")
  ck(st.seen.lamp and st.seen.rope == nil and st.seen[3] == nil and st.sellOre == nil, "seen and the sell setting")
  ck(#st.kit == 1 and st.kitAuto.bandage == nil and st.pg.pity == 0 and st.glim == 5, "kit, auto and pity")
  -- an older save (M3) with none of the new fields
  s.dd = { v = 1, glim = 7, up = { pick = 2 } }
  st = T:DeepdelveState()
  ck(st.glim == 7 and type(st.firsts) == "table" and type(st.seen) == "table", "an older save loads")
  local a = T:DeepdelveAccount()
  T.db.dd.biomeFirst = { [2] = true, [50] = true, x = true, [3] = 1 }
  a = T:DeepdelveAccount()
  ck(a.biomeFirst[2] and a.biomeFirst[50] == nil and a.biomeFirst.x == nil and a.biomeFirst[3] == nil, "account repaired")
  -- merging two cats: firsts keep the earliest day, seen is joined
  local x, y = DD.Defaults(), DD.Defaults()
  x.firsts[2], x.firsts[3], y.firsts[2] = 100, 120, 90
  x.seen.lamp, y.seen.rope = true, true
  PG.MergeGames({ dd = x }, { dd = y })
  ck(y.firsts[2] == 90 and y.firsts[3] == 120 and y.seen.lamp and y.seen.rope, "merge")
  -- dives in progress are never saved: no live dive in the trade table
  ck(s.dd.dive == nil and s.dd.ddDive == nil, "the live dive isn't saved")
''', "save")


def _hook(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local UNLOCK = { fishing = true }
  local realUnlocked = T.ProfUnlocked
  T.ProfUnlocked = function(self, p) if UNLOCK[p] ~= nil then return UNLOCK[p] end return realUnlocked(self, p) end
  local function fishIn(s)
    local n, seen = 0, {}
    for _, k in ipairs(DD.HOOK_FISH) do if not seen[k] then seen[k] = true; n = n + (s.mats[k] or 0) end end
    return n
  end
  -- three casts into water by the cat, as deep as biome b
  local function castDive(i, kit, b)
    local dv = DD.NewDive(BASESEED + i, { kit = kit })
    steps(dv, 25)
    local fr = DD.BIOMES[b].top + 2
    dv:Teleport(fr - 1, dv.cat.c)
    dv:SetCell(fr, dv.cat.c, 0)
    for _ = 1, N.HOOK_PULLS do
      dv.liq[fr * 16 + dv.cat.c] = { k = "water", p = 1 }
      dv.hookAt = -99
      dv:Cast(fr, dv.cat.c)
    end
    return dv
  end
  -- many dives, two cats: the account banks N.HOOK_FISH_DAY fish a day, the rest is Glimmer
  local before, casts, fishCaught, evGlim = 0, 0, 0, 0
  for i = 1, 40 do
    cat(i % 2 == 0 and "MAGE" or "WARRIOR")
    local s = T:ProfState()
    local kit = T:DeepdelvePackKit()
    ck(kit.hook and kit.hookFish == T:DeepdelveHookFishLeft(), "the kit carries the day's fish left")
    local dv = castDive(i, kit, 5)
    casts = casts + dv.hookN
    local n = 0
    for _, c in pairs(dv.fish) do n = n + c end
    ck(n <= kit.hookFish, "a dive lands no more fish than the day has left")
    fishCaught = fishCaught + n
    evGlim = evGlim + (dv.box.events or 0)
    local res = dv:Result()
    ck(res.safePart == 0 and (res.events or 0) >= (dv.box.events or 0) and res.hookGlim == (dv.box.events or 0),
      "the hook's Glimmer stays out of the haul's base: " .. tostring(res.safePart))
    bank({ fish = dv.fish })
  end
  T.db.class = "MAGE"; T.tradeClass = nil
  local m = fishIn(T:ProfState())
  T.db.class = "WARRIOR"; T.tradeClass = nil
  local w = fishIn(T:ProfState())
  ck(casts == 40 * N.HOOK_PULLS, "every cast cast: " .. casts)
  ck(m + w == N.HOOK_FISH_DAY and fishCaught == N.HOOK_FISH_DAY, "40 dives on two cats bank the account's 3 fish: " .. m .. " + " .. w)
  ck(evGlim > 0 and T:DeepdelveHookFishLeft() == 0, "then casts pay Glimmer")
  -- fish over the day's limit at the bank (the limit used up during the dive) pay Glimmer instead
  local st = T:DeepdelveState()
  local g0 = st.glim
  local s = T:ProfState()
  local r0 = s.mats.rockscale or 0
  bank({ fish = { rockscale = 2, junk = 4 } })
  ck((s.mats.rockscale or 0) == r0 and st.glim == g0 + 2 * N.HOOK_GLIM * DD.BiomeValue(5), "over the limit: Glimmer: " .. (st.glim - g0))
  -- a new day lands fish again
  _now = _now + 86400
  ck(T:DeepdelveHookFishLeft() == N.HOOK_FISH_DAY, "a new day")
  bank({ fish = { rockscale = 1 } })
  ck((s.mats.rockscale or 0) == r0 + 1, "a fish banks on a new day")
'''.replace("BASESEED", str(seed % 100000 + 1)), "hook")


def _kit(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local UNLOCK = {}
  local realUnlocked = T.ProfUnlocked
  T.ProfUnlocked = function(self, p) if UNLOCK[p] ~= nil then return UNLOCK[p] end return realUnlocked(self, p) end
  cat("MAGE")
  local s, st = T:ProfState(), T:DeepdelveState()
  -- locked tools: shown, not packed
  local info = T:DeepdelveKitTool("lamp")
  ck(info and not info.learned and info.uses == 0, "a locked lamp")
  ck(not T:DeepdelveToggleKit("lamp") and #T:DeepdelvePacked() == 0, "can't pack what isn't learned")
  -- learned, with stock in the Bag
  UNLOCK.herbalism, UNLOCK.firstaid, UNLOCK.cooking, UNLOCK.fishing = true, true, true, true
  s.mats.ghostshroom, s.mats.b_wool, s.mats.b_heavyrunecloth, s.mats.d_cod, s.mats.d_stew = 10, 9, 4, 1, 3
  s.mats.blackmouth, s.mats.p_fort2, s.mats.p_titans = 2, 1, 1
  local packed, slots = T:DeepdelvePacked()
  ck(slots == 2 and #packed == 2 and packed[1] == "lunch" and packed[2] == "bandage", "the first two of the list: " .. table.concat(packed, ","))
  info = T:DeepdelveKitTool("bandage")
  ck(info.key == "b_heavyrunecloth" and info.uses == 1 and info.heal == 2, "the best bandage with 3 in the Bag")
  info = T:DeepdelveKitTool("lunch")
  ck(info.uses == 2 and info.list[1] == "d_cod" and info.list[2] == "d_stew", "fish dishes first")
  s.mats.d_smallfish = 1
  info = T:DeepdelveKitTool("lunch")
  ck(info.list[1] == "d_smallfish" and info.list[2] == "d_cod", "the cheapest fish dish first (each gives the same): " .. table.concat(info.list, ","))
  s.mats.d_smallfish = nil
  info = T:DeepdelveKitTool("elixir")
  ck(info.key == "p_fort2", "the cheapest elixir first, the Flask of the Titans kept: " .. tostring(info.key))
  ck(not T:DeepdelveToggleKit("lamp"), "every slot full")
  ck(T:DeepdelveToggleKit("lunch") and T:DeepdelveToggleKit("lamp") and T:DeepdelvePacked()[2] == "lamp", "swap lunch for lamps")
  -- the kit a dive takes
  local kit = T:DeepdelvePackKit()
  ck(kit.lamp == 3 and kit.bandage and kit.bandage.n == 1 and kit.bandage.auto and kit.lunch == nil, "the packed kit")
  ck(kit.wick == N.WICK and kit.hook and not kit.rope, "a Tailoring cat's wicks, the Fishing Hook")
  local lo = T:DeepdelveLoadout(1, kit)
  ck(near(lo.oil, (N.OIL + N.OIL_STEP * st.up.oil) * 1.15), "wicks: +15% oil")
  ck(near(T:DeepdelveStartOil(), lo.oil), "the Hub's lantern line gives the same seconds as the dive: " .. T:DeepdelveStartOil())
  -- a dive: lamps light, bandages heal, using spends from the Bag
  T.ddDive = nil
  local d = T:DeepdelveStart({ seed = BASESEED })
  steps(d, 25)
  ck(not d:UseKit("lamp", d.cat.r + 5, d.cat.c), "a lamp needs an open cell in the light")
  local r, c = d.cat.r, d.cat.c
  d:SetCell(r + 1, c, 0)
  d:SetCell(r + 1, c + 1, 0)
  ck(d:Arm("lamp") == "lamp" and d:Click(c + 1, r + 1, false) and #d.lamps == 1, "armed, then a click places the lamp")
  ck(s.mats.ghostshroom == 9 and d.kitLeft.lamp == 2, "one Ghost Mushroom spent: " .. s.mats.ghostshroom)
  d:Teleport(r + 1, c)
  steps(d, 2)
  d.cat.r = d.cat.r + 30   -- far from the lamp
  ck(d:LightAt(r + 1, c + 1) == "lit" and d:LightAt(r + 4, c + 1) == "lit" and d:LightAt(r + 5, c + 1) ~= "lit", "a lamp lights radius 3")
  d.cat.r = d.cat.r - 30
  d.paws = 1
  ck(d:UseKit("bandage") and d.paws == 3 and s.mats.b_heavyrunecloth == 1, "Heavy Runecloth: 2 paws, 3 bandages")
  ck(not d:UseKit("bandage"), "no more bandages")
  d:HeadUp()
  -- auto bandage: fires instead of the knockout
  s.mats.b_wool = 9; s.mats.b_heavyrunecloth = 0
  T.ddDive = nil
  d = T:DeepdelveStart({ seed = BASESEED + 1 })
  steps(d, 25)
  d.paws = 1
  d:Hurt("test")
  ck(not d.done and d.paws == 1 and s.mats.b_wool == 6, "auto bandage saves the cat")
  d.invuln = 0
  d:Hurt("test")
  ck(not d.done and s.mats.b_wool == 3, "twice a dive")
  d.invuln = 0
  d:Hurt("test")
  ck(d.done and d.result.ko, "then the knockout")
  st.kitAuto.bandage = false
  ck(T:DeepdelvePackKit().bandage.auto == false, "auto off")
  -- a packed lunch: oil and faster swings for 30 s; fish +30 s
  ck(T:DeepdelveToggleKit("lamp") and T:DeepdelveToggleKit("lunch"), "pack lunch")
  T.ddDive = nil
  d = T:DeepdelveStart({ seed = BASESEED + 2 })
  steps(d, 25)
  local oil, sw = d.oil, d:Swing()
  ck(d:UseKit("lunch") and near(d.oil, oil + 30) and near(d:Swing(), sw / 1.15) and s.mats.d_cod == 0, "Rockscale Cod: +30 s")
  oil = d.oil
  ck(d:UseKit("lunch") and near(d.oil, oil + 20) and s.mats.d_stew == 2, "Westfall Stew: +20 s")
  steps(d, 20 * 31)
  ck(near(d:Swing(), sw), "the lunch wears off")
  d:HeadUp()
  -- what was sold from the Bag after packing is gone from the kit too: nothing is used for free
  s.mats.d_cod, s.mats.d_stew = 1, 2
  T.ddDive = nil
  d = T:DeepdelveStart({ seed = BASESEED + 12 })
  steps(d, 25)
  s.mats.d_cod = 0
  oil = d.oil
  ck(not d:UseKit("lunch") and d.kitLeft.lunch == 0 and near(d.oil, oil) and s.mats.d_cod == 0, "a sold dish can't be eaten")
  d:HeadUp()
  -- the speed-run line: the fastest dive from the surface to Uldaman
  local ULD = DD.BIOME_BY_KEY.uldaman.top
  local function uldDive(seed, secs, start)
    local sd = DD.NewDive(seed, { start = start or 1 })
    steps(sd, 25 + math.floor(secs * 20))
    sd:Teleport(ULD, 4)
    sd.deep = math.max(sd.deep, ULD)
    sd.oil = 99
    steps(sd, 2)
    sd:HeadUp()
    return sd
  end
  st.uldBest = 0
  local u1 = uldDive(BASESEED + 20, 40)
  ck(u1.uldT and u1.uldT > 30 and u1.result.uldT == u1.uldT, "timed on the way down: " .. tostring(u1.uldT))
  local ur = T:DeepdelveBank(u1.result)
  ck(near(st.uldBest, u1.uldT) and ur.uldBest, "the first time is the best")
  local u2 = uldDive(BASESEED + 21, 60)
  T:DeepdelveBank(u2.result)
  ck(near(st.uldBest, u1.uldT), "a slower dive keeps the best")
  local u3 = uldDive(BASESEED + 22, 5)
  T:DeepdelveBank(u3.result)
  ck(near(st.uldBest, u3.uldT) and u3.uldT < u1.uldT, "a faster one takes it")
  local u4 = uldDive(BASESEED + 23, 1, 3)
  ck(u4.uldT == nil, "a lift start never counts")
  st.uldBest = "junk"
  DD.Repair(st)
  ck(st.uldBest == 0, "a bad time is cleaned")
  -- Blackmouth oil and the elixir are used at the start
  st.kit = { "blackmouth", "elixir" }
  T.ddDive = nil
  local base = T:DeepdelveLoadout(1)
  d = T:DeepdelveStart({ seed = BASESEED + 3 })
  ck(near(d.oilMax, base.oil * (1 + N.BLACKMOUTH + N.WICK) / (1 + 0)) and d.pawsMax == base.paws + 1, "oil +10%, a paw")
  ck(s.mats.blackmouth == 1 and s.mats.p_fort2 == 0 and s.mats.p_titans == 1, "spent at the start, the Flask kept")
  d:HeadUp()
  -- Skinning: rope ladders (more ladders, 2 cells tall, safer falls)
  cat("HUNTER")
  local hk = T:DeepdelvePackKit()
  ck(hk.rope and not hk.wick, "a Skinning cat's rope")
  local hl = T:DeepdelveLoadout(1, hk)
  ck(hl.ladders == N.LADDERS + 3 and hl.fallAt == N.FALL_HURT + N.ROPE_FALL, "rope: ladders and falls")
  local rd = DD.NewDive(BASESEED, hl)
  steps(rd, 25)
  local rr, rc = 10, rd.cat.c
  rd:SetCell(rr, rc, 0); rd:SetCell(rr - 1, rc, 0); rd:SetCell(rr - 2, rc, 0)
  rd:SetCell(rr + 1, rc, B.stone)
  rd:Teleport(rr, rc)
  ck(rd:Climb(rr - 1, rc) and rd.ladder[(rr - 1) * 16 + rc] and rd.ladder[(rr - 2) * 16 + rc] and rd.ladders == hl.ladders - 1, "a rope ladder is 2 cells tall")
  -- the Fishing Hook: a cast into water near the cat
  local fd = DD.NewDive(BASESEED, { kit = { hook = true, hookFish = 3 } })
  steps(fd, 25)
  local fr, fc = fd.cat.r + 1, fd.cat.c
  fd:SetCell(fr, fc, 0)
  fd.liq[fr * 16 + fc] = { k = "water", p = 1 }
  local glim0 = fd.box.events or 0
  fd:Click(fc, fr, false)
  ck(fd.hookN == 0, "a plain click on water walks or digs, it never casts")
  for _ = 1, 30 do fd:Step(0.05) end
  fd.liq[fr * 16 + fc] = { k = "water", p = 1 }
  fd:Teleport(fr - 1, fc)
  ck(fd:Arm("hook") == "hook" and fd:Click(fc, fr, false) and fd.hookN == 1 and fd.tool == nil, "armed, a click casts")
  local n1 = 0
  for _, k in pairs(fd.fish) do n1 = n1 + k end
  ck(n1 == 1 or (fd.box.events or 0) > glim0, "a fish or Glimmer")
  ck(not fd:Cast(fr, fc), "5 seconds between casts")
  ck(fd:Arm("hook") == "hook" and not fd:Click(fc + 1, fr - 1, false) and fd.hookN == 1, "a cast into dry rock does nothing")
  local nf = DD.NewDive(BASESEED, {})
  ck(nf:Arm("hook") == nil, "no hook, nothing to arm")

  -- bombs: within 3 cells, a 1.5 s fuse, ore drops as loot, the cat hurt inside the blast
  local bd = DD.NewDive(BASESEED, { bombs = 2, bombR = 1 })
  steps(bd, 25)
  local br, bc = bd.cat.r, bd.cat.c
  ck(not bd:UseKit("bomb", br + 4, bc), "too far")
  bd:SetCell(br + 3, bc, B.o_copper)
  ck(bd:UseKit("bomb", br + 3, bc) and bd.bombs == 1, "a bomb placed")
  steps(bd, 29)
  ck(bd:Cell(br + 3, bc) == B.o_copper, "the fuse burns")
  steps(bd, 2)
  ck(bd:Cell(br + 3, bc) == 0 and bd.loot[(br + 3) * 16 + bc], "the ore drops as loot")
  ck(bd.paws == bd.pawsMax, "the cat was out of the blast")

  -- Ore Sense: blips past the light every 4 s; gems from level 3
  local sd = DD.NewDive(BASESEED, { sense = 1 })
  steps(sd, 25)
  local sr, sc = sd.cat.r, sd.cat.c
  local lr = sd:LightRadius()
  local far = math.floor(lr) + 2
  sd:SetCell(sr + far, sc, B.o_tin)
  sd:SetCell(sr, math.min(15, sc + 1), B.o_copper)   -- in the light: no blip
  sd:SetCell(sr + far, math.max(1, sc - 1), B.g_malachite)
  steps(sd, 80)
  local seenTin, seenNear, seenGem = false, false, false
  for _, bp in ipairs(sd.blips) do
    if bp.r == sr + far and bp.c == sc then seenTin = true end
    if bp.r == sr and bp.c == math.min(15, sc + 1) then seenNear = true end
    if bp.id == B.g_malachite then seenGem = true end
  end
  ck(seenTin and not seenNear and not seenGem and #sd.blips <= N.SENSE_MAX, "ore blips past the light")
  sd.lo.sense = 3
  sd:Sense()
  seenGem = false
  for _, bp in ipairs(sd.blips) do if bp.id == B.g_malachite then seenGem = true end end
  ck(seenGem, "gems at level 3")

  -- the Depth Gauge: a hazard tell past the light
  local gd = DD.NewDive(BASESEED, { gauge = 2 })
  steps(gd, 25)
  local gr = gd.cat.r + math.floor(gd:LightRadius()) + 2
  gd:SetCell(gr, gd.cat.c, B.loose_stone)
  ck(gd:TellAt(gr, gd.cat.c) and gd:Describe(gr, gd.cat.c):find("Loose", 1, true), "the gauge reads loose rock: " .. gd:Describe(gr, gd.cat.c))
  local ng = DD.NewDive(BASESEED, {})
  steps(ng, 25)
  ng:SetCell(gr, ng.cat.c, B.loose_stone)
  ck(not ng:TellAt(gr, ng.cat.c) and not ng:Describe(gr, ng.cat.c):find("Loose", 1, true), "no gauge, no tell")

  -- a new tool's chat line, once
  local lines = {}
  T.Print = function(self, m) lines[#lines + 1] = m end
  st.seen = {}
  T:DeepdelveNewTools()
  T:DeepdelveNewTools()
  ck(#lines == 2 and lines[1]:find("Ghost Mushroom Lamps, Field Bandages", 1, true) and lines[1]:find("Fortitude Elixir and Flash Powder in its Dive Kit", 1, true)
    and not lines[1]:find("Fishing Hook", 1, true) and lines[2]:find("Fishing Hook", 1, true), "a comma list, the passive on its own line: " .. table.concat(lines, " | "))

  -- test boosts run with and without a dive (on the Mage again)
  cat("MAGE")
  T.db.ui = T.db.ui or {}
  T.db.ui.testMode = true
  T.ddDive = nil
  for _, bt in ipairs(DD.REWARD_BOOSTS) do T:TestBoost(bt[1]) end
  T:DeepdelveStart({ seed = BASESEED + 9 })
  steps(T.ddDive, 25)
  for _, bt in ipairs(DD.REWARD_BOOSTS) do ck(T:TestBoost(bt[1]) ~= false, "boost " .. bt[1]) end
  ck(T.ddDive.bombs >= 5 and s.mats.ghostshroom >= 20, "boosts did their work")
  T.db.ui.testMode = nil
'''.replace("BASESEED", str(seed % 10000 + 21)), "kit")


def _text():
    bad = []
    for fn in ("DeepdelveKit.lua", "DeepdelveRewards.lua", "UI_DeepdelveKit.lua", "UI_DeepdelveUpgrades.lua",
               "UI_DeepdelveRecords.lua"):
        path = os.path.join(ROOT, fn)
        if not os.path.exists(path):
            bad.append("missing " + fn)
            continue
        src = open(path, encoding="utf-8").read()
        for m in re.finditer(r'"((?:[^"\\]|\\.)*)"', src):
            s = m.group(1)
            if "!" in s and " " in s and not s.startswith("^"):
                bad.append("%s: %s" % (fn, s))
        if "—" in src:
            bad.append(fn + ": an em dash")
    notes = open(os.path.join(ROOT, "notes", "1.7.17", "deepdelve.md"), encoding="utf-8").read()
    bullets = [l for l in notes.splitlines() if l.startswith("- ")]
    if not (2 <= len(bullets) <= 6) or "—" in notes or "!" in notes:
        bad.append("notes: %d bullets" % len(bullets))
    if bad:
        raise AssertionError("deepdelve rewards text: " + "; ".join(bad))
