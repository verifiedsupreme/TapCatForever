# 1.8.0 mini-game kit (ProfGames.lua, UI_ProfGames.lua, the takeover placer in UI_Window.lua).
# Rules: per-cat and per-account state made and repaired lazily; realm days and weeks (Tuesday);
# daily and weekly counters that a clock moved back never refills; Fresh charges that come back
# with time (also offline); grades; Trade Gold in seconds of the cat's own income through ONE
# EarnGold (Renown once), the daily cap (full, then 25%, then nothing), Fresh payout caps, gold
# outside the cap, named pools with their own caps, an idle pool, default caps for a game without
# `pay`; rare finds (2 a day per cat, an optional account cap, cache finds on top, pity, the cat's
# own family's find of the tier);
# TapCoins and chests capped per account (alts share them); the idle helper at a share of the
# average of the best runs, 24 h offline cap, a cart that holds 24 h of output, no gold, finds or
# coins while it works, a bank fn, merged carts cut to the cap; prestige keeps caps and charges and resets the best runs; selling the
# business never touches a game; milestones once per cat with an account-first flag; merges;
# the seeded RNG, the fixed-step clock and the round state machine; test boosts and New day.
# Scene kit: the takeover covers the whole window like the Casino (full, narrow and compact),
# hides with its tab and comes back with it, hides the page under it (no WorkshopTick), the Back
# button on the sign; the cursor helper; pooled particles and floats that
# never make new textures once warm; overlay, pips, stamp, banner; the kit preview (test mode).
# Plain text: no exclamation marks or em dashes in the new player-facing strings.
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")


def check(seed, load_addon):
    _rules(seed, load_addon)
    _idle(seed, load_addon)
    _scene(seed, load_addon)
    _text()
    print("mini-game kit section (state and repair, realm days and Tuesday weeks, counters and clock rollback, "
          "Fresh charges, grades, gold in income seconds with Renown once and the daily cap, payout caps, rare finds "
          "with cap, pity and family swap, account TapCoins and weekly chests, best runs and the idle helper with "
          "24 h caps, prestige, business sale, milestones, merge, RNG, stepper, rounds, boosts and New day; takeover "
          "in full, narrow and compact, cursor, particle and float pools, overlay, pips, stamp, preview; plain text): "
          "all checks passed")


PRELUDE = r'''
  local T = TapCatForever
  local PG = T.PG
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local function near(a, b, eps) return math.abs((a or 0) - (b or 0)) <= (eps or 1e-6) * math.max(1, math.abs(b or 0)) end
  _now = 1900000000 - 1900000000 % 86400 + 3600   -- 01:00 realm time on some day
  time = function() return _now end
  GetServerTime = function() return _now end
  for _, cl in ipairs(T.CLASSES) do T:CD(cl.key).level = 40 end
  -- a test game with every part of the kit switched on
  local def = PG.Register({
    key = "kt", name = "Kit Test", field = "kt", account = "ktAcct",
    defaults = function() return { coin = 0, life = 0, held = 0, up = {} } end,
    repair = function(st) if type(st.up) ~= "table" then st.up = {} end st.coin = tonumber(st.coin) or 0 end,
    charges = { max = 4, every = 3 * 3600 },
    pay = { full = 7200, taper = 0.25, hard = 10800, floor = 1e4, payouts = 12,
            pools = { pack = { full = 160 }, crew = { full = 180, idle = true }, bolt = { full = 1800, payouts = 2 } } },
    coins = { day = 40 }, rare = { day = 2, pity = 12 }, chests = { big = 2, pouches = 5 },
    idle = { best = 3, minSecs = 90, share = function(self, st) return 0.01 end, bank = 86400,
             collect = function(self, st, whole) st.coin = st.coin + whole end },
    prestige = { div = 100, exp = 0.5, min = 1, life = function(st) return st.life end, held = function(st) return st.held end,
                 apply = function(self, st, gain) st.held = st.held + gain; st.coin = 0 end },
    milestones = { { key = "c100", name = "100 coins", test = function(self, st) return st.coin >= 100 end,
                     reward = function(self, st, first) st.firstFlag = first end } },
  })
'''


def _run(lua, body):
    r = lua.execute(PRELUDE + body + "\n  return table.concat(fails, '; ')")
    if r:
        raise AssertionError("mini-game kit: " + r)


def _rules(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  -- state: made lazily, repaired, old string day keys start over
  local st = T:PGState("kt")
  ck(st.coin == 0 and type(st.pg) == "table" and type(st.pg.best) == "table", "fresh state")
  local s = T:ProfState()
  s.kt = { coin = "junk", up = 5, pg = { day = "2026-12-01", d = { sec = "x", gold = 5 }, best = { "a", 3, -1, "5" }, idle = { amt = "q", extra = 7 }, ch = { n = "z" } } }
  st = T:PGState("kt")
  ck(st.coin == 0 and type(st.up) == "table", "game repair runs")
  ck(st.pg.day == nil and st.pg.d.sec == nil and #st.pg.best == 2 and st.pg.best[2] == 5 and st.pg.idle.amt == 0 and type(st.pg.idle.extra) == "table" and st.pg.ch.n == nil, "kit repair")
  T.db.ktAcct = "broken"
  ck(type(T:PGAccount("kt").pg) == "table", "account table repaired")
  ck(T:PGOpen("kt"), "open to every cat without a profession")

  -- realm days and weeks: weeks start on Tuesday
  ck(PG.Day(86400 * 10 + 5) == 10, "day number")
  local tue = 86400 * 5            -- 1970-01-06 was a Tuesday
  ck(PG.Week(tue) == 0 and PG.Week(tue - 1) == -1 and PG.Week(tue + 6 * 86400 + 86399) == 0 and PG.Week(tue + 7 * 86400) == 1, "weeks start on Tuesday")
  ck(PG.DayResetIn(86400 * 3 + 3600) == 82800, "day reset in")
  ck(PG.WeekResetIn(tue + 86400) == 6 * 86400, "week reset in")
  ck(PG.Clock(30) == "30 s" and PG.Clock(150) == "2 min" and PG.Clock(7500) == "2 h 05 min", "clock text")

  -- counters, per cat and per account; a later day starts over, an earlier one does not
  ck(T:PGTake("kt", "x", 5, 8, "day") == 5 and T:PGTake("kt", "x", 5, 8, "day") == 3 and T:PGTake("kt", "x", 1, 8, "day") == 0, "take to the cap")
  _now = _now - 2 * 86400
  ck(T:PGUsed("kt", "x", "day") == 8 and T:PGTake("kt", "x", 1, 8, "day") == 0, "a clock moved back refills nothing")
  _now = _now + 3 * 86400
  ck(T:PGUsed("kt", "x", "day") == 0, "a new day starts over")
  ck(T:PGOnce("kt", "hello", "account") and not T:PGOnce("kt", "hello", "account") and T:PGHasOnce("kt", "hello", "account"), "once")

  -- Fresh charges: 4 stored, one back every 3 hours (offline too), timer waits while full
  local n, mx, nextIn = T:PGCharges("kt")
  ck(n == 4 and mx == 4 and nextIn == 0, "starts full: " .. n)
  for i = 1, 4 do ck(T:PGStartRound("kt"), "fresh " .. i) end
  ck(not T:PGStartRound("kt"), "fifth is practice")
  n, mx, nextIn = T:PGCharges("kt")
  ck(n == 0 and nextIn == 3 * 3600, "next in 3 h: " .. tostring(nextIn))
  _now = _now + 3 * 3600 * 2 + 60
  n, mx, nextIn = T:PGCharges("kt")
  ck(n == 2 and nextIn == 3 * 3600 - 60, "two back after 6 h: " .. n .. " " .. nextIn)
  _now = _now - 86400
  ck(T:PGCharges("kt") == 2, "clock back: no charges")
  _now = _now + 86400 + 30 * 3600
  ck(T:PGCharges("kt") == 4, "full after a long time away")
  _now = _now + 50 * 3600
  T:PGUseCharge("kt")
  n, mx, nextIn = T:PGCharges("kt")
  ck(n == 3 and nextIn == 3 * 3600, "a full timer waits: " .. nextIn)
  T:PGRefill("kt"); ck(T:PGCharges("kt") == 4, "refill")

  -- grades
  ck(PG.Grade("kt", 0.95).key == "S" and PG.Grade("kt", 0.8).key == "A" and PG.Grade("kt", 0.6).key == "B" and PG.Grade("kt", 0).key == "C", "grades")
  ck(PG.GradeByKey("kt", "A").secs == 220, "grade by key")

  -- Trade Gold: seconds of the cat's own income through ONE EarnGold (Renown once)
  T:PGAccount("kt"); T:PGState("kt").pg.d = {}
  local s = T:ProfState()
  s.renown = 10
  T.GatherIncome = function(self, fam) return 1000 end
  local hall = T.HallGoldMult and T:HallGoldMult() or 1
  local mon = T.MonumentMult and T:MonumentMult() or 1
  local l0 = s.lifetime
  local gold, paid = T:PGPay("kt", 100)
  ck(paid == 100 and near(s.lifetime - l0, 100 * 1000 * 1.2 * hall * mon) and near(gold, s.lifetime - l0), "Renown once: " .. tostring(s.lifetime - l0))
  -- the floor
  T.GatherIncome = function() return 1 end
  l0 = s.lifetime
  T:PGPay("kt", 10)
  ck(near(s.lifetime - l0, 1e4 * 1.2 * hall * mon), "floor of 10,000 before Renown")
  T.GatherIncome = function() return 1000 end
  -- the daily cap: full to 7,200 earned seconds, 25% to 10,800, then nothing (8,100 at most)
  ck(PG.CapSeconds(0, 7200, def.pay) == 7200 and PG.CapSeconds(7200, 3600, def.pay) == 900 and PG.CapSeconds(10800, 500, def.pay) == 0, "cap math")
  ck(PG.CapSeconds(7000, 400, def.pay) == 250, "cap straddles full")
  local total = 110
  for i = 1, 40 do local _, p = T:PGPay("kt", 400); total = total + p end
  ck(near(total, 8100), "a day pays 8,100 s at most: " .. total)
  local full, all = T:PGPayLeft("kt")
  ck(full == 0 and all == 0, "nothing left today")
  local g2, p2 = T:PGPay("kt", 300, { uncapped = true })
  ck(p2 == 300 and g2 > 0, "cache gold is outside the cap")
  _now = _now + 86400
  ck(T:PGPayable("kt", 100) == 100, "a new day pays again")
  -- Fresh payouts: 12 a day
  local payouts = 0
  for i = 1, 14 do local r = T:PGFinishRound("kt", 0.95, true); if r.gold > 0 then payouts = payouts + 1 end end
  ck(payouts == 12, "12 Fresh payouts a day: " .. payouts)
  local pr = T:PGFinishRound("kt", 0.95, false)
  ck(pr.gold == 0 and not pr.fresh and pr.grade.key == "S", "practice pays nothing")
  -- the helper never pays
  PG.inIdle = true
  ck(T:PGPay("kt", 100, { uncapped = true }) == 0 and T:PGCoins("kt", 5) == 0 and T:PGRareGive("kt", 2) == nil, "idle pays no gold, coins or finds")
  ck(T:PGPay("kt", 100) == 0 and T:PGPay("kt", 100, { pool = "pack" }) == 0, "idle pays nothing into the main pool or a pool without idle")
  ck(T:PGPay("kt", 100, { pool = "crew", uncapped = true }) == 0, "idle never pays uncapped, even into an idle pool")
  local crew = 0
  for i = 1, 20 do local _, p = T:PGPay("kt", 15, { pool = "crew" }); crew = crew + p end
  ck(crew == 180, "an idle pool pays the helper up to its own cap: " .. crew)
  PG.inIdle = false
  ck(select(2, T:PGPay("kt", 15, { pool = "crew" })) == 0, "the idle pool's cap holds by hand too")

  -- named pools: their own day counters and caps, apart from the main pool
  _now = _now + 86400
  T:PGPay("kt", 7000)
  local pack = 0
  for i = 1, 5 do local _, p = T:PGPay("kt", 50, { pool = "pack" }); pack = pack + p end
  ck(pack == 160 and T:PGUsed("kt", "sec", "day") == 7000, "a pool has its own cap and counter: " .. pack)
  ck(select(1, T:PGPayLeft("kt", "pack")) == 0 and select(1, T:PGPayLeft("kt")) == 200, "pay left per pool")
  ck(T:PGPayable("kt", 100, "pack") == 0 and T:PGPayable("kt", 100) == 100, "payable per pool")
  local bolts = 0
  for i = 1, 3 do if T:PGPay("kt", 900, { pool = "bolt", payout = true }) > 0 then bolts = bolts + 1 end end
  ck(bolts == 2, "a pool's own payout cap: " .. bolts)
  ck(T:PGPay("kt", 10, { pool = "nope" }) == 0, "an unknown pool pays nothing")

  -- a game without `pay` gets the default daily cap; only `uncapped` turns it off
  local d0 = PG.Register({ key = "kt0", name = "No Pay", field = "kt0" })
  ck(d0.pay.full == 7200 and d0.pay.taper == 0.25 and d0.pay.hard == 10800, "default pay")
  local d1 = PG.Register({ key = "kt1", name = "Floor Only", field = "kt1", pay = { floor = 5 } })
  ck(d1.pay.full == 7200 and d1.pay.floor == 5, "default caps keep the game's own fields")
  local tot0 = 0
  for i = 1, 30 do local _, p = T:PGPay("kt0", 1000); tot0 = tot0 + p end
  ck(near(tot0, 8100), "a game without pay is capped: " .. tot0)
  PG.Register({ key = "ktu", name = "Uncapped", field = "ktu", pay = { uncapped = true } })
  local totu = 0
  for i = 1, 30 do local _, p = T:PGPay("ktu", 1000); totu = totu + p end
  ck(totu == 30000 and T:PGPayLeft("ktu") == math.huge, "uncapped only when asked: " .. totu)
  ck(PG.CapSeconds(0, 20000, nil) == 8100 and PG.CapSeconds(0, 20000, {}) == 8100, "cap math defaults")

  -- rare finds: 2 a day per cat, pity at 12, the cat's own family's find of the tier
  T.db.class = "MAGE"   -- cloth
  local s2 = T:ProfState()
  local before = s2.mats.essundeath or 0
  local r1 = T:PGRareGive("kt", "blackdiamond")
  ck(r1 and r1.key == "essundeath" and (s2.mats.essundeath or 0) == before + 1, "a cloth cat gets its own tier-2 find: " .. tostring(r1 and r1.key))
  local r2 = T:PGRareGive("kt", 7)
  ck(r2 and r2.spot <= 7 and r2.fam == "cloth", "by spot")
  ck(T:PGRareGive("kt", 2) == nil and T:PGRareLeft("kt") == 0, "2 a day")
  _now = _now + 86400
  local rng = PG.NewRNG(42)
  local got, tries = nil, 0
  while not got and tries < 20 do tries = tries + 1; got = T:PGRareRoll("kt", 2, 0, { rng = rng }) end
  ck(got and tries == 12, "pity at 12 tries: " .. tries)
  ck(select(1, T:PGPity("kt")) == 0, "pity starts over")

  -- a per-account daily cap as well (the Rare Hunt: 2 a cat, 3 an account), and finds on top of
  -- the caps for caches (opts.uncapped)
  PG.Register({ key = "kr", name = "Rare Test", field = "kr", rare = { day = 2, account = 3, pity = 5 } })
  T.db.class = "MAGE"
  ck(T:PGRareGive("kr", 2) and T:PGRareGive("kr", 2) and not T:PGRareGive("kr", 2), "2 a day per cat")
  T.db.class = "WARRIOR"
  ck(T:PGRareLeft("kr") == 1 and T:PGRareGive("kr", 2) and T:PGRareLeft("kr") == 0 and not T:PGRareGive("kr", 2), "3 a day per account")
  ck(T:PGRareRoll("kr", 2, 1) == nil, "a roll respects the account cap")
  T:PGState("kr").pg.pity = 3
  local cache = T:PGRareGive("kr", 4, { uncapped = true })
  ck(cache and cache.spot <= 4 and T:PGRareLeft("kr") == 0 and T:PGState("kr").pg.pity == 3, "a cache find is on top of the caps and leaves pity alone")
  PG.inIdle = true
  ck(T:PGRareGive("kr", 4, { uncapped = true }) == nil, "the helper never gets an uncapped find")
  PG.inIdle = false
  T.db.class = "ROGUE"
  ck(T:PGRareLeft("kr") == 0, "a third cat finds the account cap used")
  _now = _now + 86400
  ck(T:PGRareLeft("kr") == 2, "a new day")

  -- TapCoins: 40 a day for the whole account, two cats share it
  local c0 = T.db.coins
  ck(T:PGCoins("kt", 30) == 30, "first cat")
  T.db.class = "WARRIOR"
  ck(T:PGCoins("kt", 30) == 10 and T:PGCoinsLeft("kt") == 0 and T.db.coins == c0 + 40, "second cat shares the cap")
  -- chests: 2 big a week, then pouches, 5 pouches a week, then nothing
  local awarded = {}
  local realAward = T.AwardChest
  T.AwardChest = function(self, k) awarded[#awarded + 1] = k end
  local realTickets = T.AddTickets
  T.AddTickets = nil
  local out = {}
  for i = 1, 8 do out[#out + 1] = tostring(T:PGChestDrop("kt", "strong", "Kit Test")) end
  ck(table.concat(out, ",") == "chest,chest,pouch,pouch,pouch,pouch,pouch,nil", "weekly chest caps: " .. table.concat(out, ","))
  ck(#awarded == 7 and awarded[3] == "pouch", "chests awarded")
  local tk = 0
  T.AddTickets = function(self, n, src, jar) tk = tk + n end
  _now = _now + 7 * 86400
  ck(T:PGChestDrop("kt", "pouch") == "pouch" and tk == PG.POUCH_TICKETS, "pouches pay Prize Tickets when the Faire is there")
  T.AwardChest, T.AddTickets = realAward, realTickets

  -- milestones: once per cat, the account flag tells the first
  T.db.class = "MAGE"
  T:PGState("kt").coin = 150
  local hit = T:PGCheckMilestones("kt")
  ck(#hit == 1 and T:PGState("kt").firstFlag == true and #T:PGCheckMilestones("kt") == 0, "milestone once")
  T.db.class = "ROGUE"
  T:PGState("kt").coin = 150
  T:PGCheckMilestones("kt")
  ck(T:PGState("kt").firstFlag == false, "second cat: not first on the account")

  -- RNG, hash, stepper, rounds
  local a, b = PG.NewRNG(PG.Hash("WARRIOR", 7)), PG.NewRNG(PG.Hash("WARRIOR", 7))
  local same, diff = true, false
  local c = PG.NewRNG(PG.Hash("WARRIOR", 8))
  for i = 1, 50 do local x, y, z = a:Next(), b:Next(), c:Next(); if x ~= y then same = false end if x ~= z then diff = true end
    ck(x >= 0 and x < 1, "rng range") end
  ck(same and diff, "seeded streams")
  local ints = {}
  for i = 1, 200 do local v = a:Int(1, 3); ints[v] = true; ck(v >= 1 and v <= 3, "int range") end
  ck(ints[1] and ints[2] and ints[3], "every int")
  ck(a:Weighted({ { w = 0 }, { w = 5, k = "x" } }).k == "x", "weighted")
  local randomCalls = 0
  local realRandom = math.random
  math.random = function(...) randomCalls = randomCalls + 1; return realRandom(...) end
  for i = 1, 20 do a:Next() end
  math.random = realRandom
  ck(randomCalls == 0, "the RNG never touches math.random")
  local stp = PG.NewStepper(0.05, 4)
  local steps = 0
  ck(stp:Advance(1.0, function() steps = steps + 1 end) == 4 and steps == 4 and stp.acc == 0, "a long frame runs 4 steps and drops the rest")
  ck(stp:Advance(0.12, function() steps = steps + 1 end) == 2 and near(stp.acc, 0.02, 1e-3), "fixed steps")
  local rd = PG.NewRound({ { key = "ready" }, { key = "play", secs = 2 }, { key = "result" } })
  ck(rd.phase == "ready" and rd:Step(5) == nil, "a phase without secs waits")
  rd:Go("play"); rd:Pause(true); ck(rd:Step(5) == nil, "paused")
  rd:Pause(false); ck(rd:Step(1) == nil and near(rd:Left(), 1) and rd:Step(1.5) == "result", "play runs out")

  -- the sound throttle: at most 9 a second
  local played = 0
  local realSound = T.PlaySound
  T.PlaySound = function() played = played + 1 end
  for i = 1, 30 do T:PGSound("click", 9); _clock = _clock + 1 / 30 end
  T.PlaySound = realSound
  ck(played >= 9 and played <= 10, "sound throttle: " .. played)

  -- merging two cats' trades (old saves)
  local D, W = PG.Day(), PG.Week()
  local src = { kt = { coin = 1, pg = { best = { 50, 10 }, idle = { amt = 5 }, once = { a = true }, ms = { c100 = true },
    day = D, d = { sec = 5000, rare = 2, payouts = "3" }, wk = W, w = { big = 2 }, ch = { n = 1, t = _now } } } }
  local dst = { kt = { coin = 2, pg = { best = { 40, 30, 20 }, idle = { amt = 7 }, once = {}, ms = {},
    day = D, d = { sec = 100, payouts = 5 }, wk = W - 1, w = { big = 1, pouches = 4 }, ch = { n = 4, t = _now } } } }
  for _, m in ipairs(T.TRADE_MERGERS) do m(src, dst) end
  local pb = dst.kt.pg
  ck(#pb.best == 3 and pb.best[1] == 50 and pb.best[3] == 30 and pb.idle.amt == 12 and pb.once.a and pb.ms.c100, "merge")
  ck(pb.idle.merged, "a merged cart is cut to the cap later")
  ck(pb.d.sec == 5000 and pb.d.rare == 2 and pb.d.payouts == 5, "merge keeps the higher count of the same day")
  ck(pb.wk == W and pb.w.big == 2 and pb.w.pouches == nil, "merge takes the newer week")
  ck(pb.ch.n == 1, "merge keeps the fewer charges")
  local src2 = { kt = { pg = { day = D - 1, d = { sec = 9000 } } } }
  for _, m in ipairs(T.TRADE_MERGERS) do m(src2, dst) end
  ck(dst.kt.pg.day == D and dst.kt.pg.d.sec == 5000, "an older day is left out")

  -- test boosts: registered, they run, New day resets the kit's counters
  T.db.ui.testMode = true
  local keys = {}
  for _, bo in ipairs(T.TEST_BOOSTS) do keys[bo.key] = true end
  ck(keys.pg_charges and keys.pg_daily and keys.pg_weekly and keys.pg_carts and keys.kt_charges and keys.kt_daily and keys.kt_cart and keys.pg_preview, "boosts registered")
  T:PGUseCharge("kt")
  ck(T:TestBoost("kt_charges") and T:PGCharges("kt") == 4, "refill boost")
  T:PGAddCount("kt", "sec", 9999, "day")
  T:PGAddCount("kt", "coins", 40, "day", "account")
  T:TestNewDay()
  ck(T:PGUsed("kt", "sec", "day") == 0 and T:PGCoinsLeft("kt") == 40, "New day resets the kit")
  T:PGAddCount("kt", "big", 2, "week", "account")
  ck(T:TestBoost("pg_weekly") and T:PGUsed("kt", "big", "week", "account") == 0, "new week boost")
  for _, bo in ipairs(T.TEST_BOOSTS) do
    if bo.key:find("^pg_") or bo.key:find("^kt_") then
      local ok, err = pcall(bo.fn, T)
      ck(ok, "boost " .. bo.key .. ": " .. tostring(err))
    end
  end
''')


def _idle(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  T.db.class = "WARRIOR"
  -- best runs: the average of the 3 best; short runs never count
  ck(T:PGRef("kt") == 0 and T:PGIdleRate("kt") == 0, "no runs, no helper")
  ck(not T:PGRecordRun("kt", 500, 60), "a run under 90 s never counts")
  T:PGRecordRun("kt", 100, 120); T:PGRecordRun("kt", 300, 120)
  ck(near(T:PGRef("kt"), 200), "average of the runs there are")
  T:PGRecordRun("kt", 200, 120); T:PGRecordRun("kt", 50, 120); T:PGRecordRun("kt", 400, 120)
  ck(near(T:PGRef("kt"), 300), "average of the 3 best: " .. T:PGRef("kt"))
  ck(near(T:PGIdleRate("kt"), 3), "rate is ref x share")
  -- strict averages (Pattern Stitch's refRound): missing runs count as 0
  def.idle.strict, def.idle.best = true, 5
  ck(near(T:PGRef("kt"), 900 / 5), "strict average")
  def.idle.strict, def.idle.best = nil, 3
  -- a ceiling
  def.idle.ceiling = function(self, st, ref) return ref * 0.004 end
  ck(near(T:PGIdleRate("kt"), 1.2), "ceiling")
  def.idle.ceiling = nil

  -- 30 hours away pays 24 (the professions' offline cap)
  local s = T:ProfState()
  local cart = T:PGIdleCart("kt")
  cart.amt = 0
  s.last = _now - 30 * 3600
  T:ProfessionsTick(true)
  ck(near(cart.amt, 3 * 86400, 1e-3), "30 h away pays 24 h: " .. cart.amt)
  ck(T:PGIdleCart("kt").full, "and the cart is full")
  -- the cart holds 24 h of output: more time adds nothing until it is collected
  T:ProfAdvance(3600, true)
  ck(near(cart.amt, 3 * 86400, 1e-3), "a full cart waits")
  local c0 = T:PGState("kt").coin
  local whole = T:PGIdleCollect("kt")
  ck(whole == 3 * 86400 and T:PGState("kt").coin == c0 + whole and T:PGIdleCart("kt").amt < 1, "collect")

  -- bank can be a function (the Rare Hunt's Camp Cache: 4 h, 8 h with Camp Larder 4), 24 h at most
  local hours = 4
  def.idle.bank = function(self, st) return hours * 3600 end
  ck(near(T:PGIdleCap("kt"), 3 * 4 * 3600), "bank fn: " .. T:PGIdleCap("kt"))
  T:ProfAdvance(10 * 3600, true)
  ck(near(T:PGIdleCart("kt").amt, 3 * 4 * 3600, 1e-3) and T:PGIdleCart("kt").full, "the cart stops at the bank fn")
  hours = 8
  ck(near(T:PGIdleCap("kt"), 3 * 8 * 3600) and not T:PGIdleCart("kt").full, "an upgrade makes it bigger")
  hours = 48
  ck(near(T:PGIdleCap("kt"), 3 * 86400), "never more than 24 h")
  def.idle.bank = 86400
  T:PGIdleCollect("kt")
  -- a merged cart (two cats' carts summed) is cut to 24 h of this cat's output
  local mc = T:PGState("kt").pg.idle
  mc.amt, mc.merged = 5 * 3 * 86400, true
  local cut = T:PGIdleCollect("kt")
  ck(cut == 3 * 86400 and not mc.merged, "a merged cart is cut to the cap: " .. cut)

  -- a cat you never play, caught up every 5 s for 3 days, stops at a full cart
  T:WithTradeClass("ROGUE", function(self) self:PGRecordRun("kt", 100, 200) end)
  local rogue = T:ProfState("ROGUE")
  rogue.last = _now
  local rate = T:WithTradeClass("ROGUE", function(self) return self:PGIdleRate("kt") end)
  for i = 1, 3 * 86400 / 300 do _now = _now + 300; T:ProfCatchUp() end   -- (every 5 min: the same as every 5 s)
  local ramt = rogue.kt.pg.idle.amt
  ck(near(ramt, rate * 86400, 1e-6), "an unplayed cat stops at 24 h of output: " .. ramt .. " vs " .. rate * 86400)
  -- a cat that never played this game gets no table from the helper
  ck(T:ProfState("PRIEST").kt == nil, "no save bloat for cats that never played")

  -- the helper never pays gold, finds or coins, even if a game's produce tries
  local l0 = s.lifetime
  local c0coins = T.db.coins
  def.idle.produce = function(self, st, added, c)
    self:PGPay("kt", 1000, { uncapped = true }); self:PGCoins("kt", 5); self:PGRareGive("kt", 2)
    c.extra.ore = (c.extra.ore or 0) + added
  end
  T:PGIdleCollect("kt")
  T:ProfAdvance(600, true)
  ck(s.lifetime == l0 and T.db.coins == c0coins and T:PGRareLeft("kt") == 2, "idle pays nothing outside the game")
  ck((T:PGIdleCart("kt").extra.ore or 0) > 0, "side goods go into the cart")
  def.idle.produce = nil

  -- prestige: resets the run's best (the helper waits), keeps the cart, charges and every cap
  local st = T:PGState("kt")
  st.life = 10000; st.held = 3
  ck(T:PGPrestigeGain("kt") == 7, "gain = floor(sqrt(life / div)) - held")
  T:PGUseCharge("kt")
  T:PGAddCount("kt", "sec", 5000, "day")
  local cartAmt = T:PGIdleCart("kt").amt
  local gain = T:PGPrestige("kt")
  ck(gain == 7 and st.held == 10 and T:PGRef("kt") == 0 and T:PGIdleRate("kt") == 0, "prestige resets the best runs")
  ck(T:PGIdleCart("kt").amt == cartAmt and T:PGCharges("kt") == 3 and T:PGUsed("kt", "sec", "day") == 5000, "prestige keeps the cart, charges and caps")
  ck(not T:PGPrestige("kt"), "no gain, no prestige")
  ck(near(PG.PrestigeTotal(1e6, 5e4), 4) and PG.PrestigeTotal(0, 5) == 0, "prestige total")

  -- selling the business never touches a game, and the kit's module has no reset
  T:PGRecordRun("kt", 500, 300)
  for _, m in ipairs(T.PROF_MODULES) do if m == PG.MODULE then ck(m.reset == nil and m.key == "mining", "module has no reset") end end
  s.lifetime = 1e14
  local before = st.held
  ck(T:PrestigeTrade(), "sold")
  ck(T:ProfState().kt == st and st.held == before and T:PGRef("kt") == 500, "the sale leaves the game alone")
''')


def _scene(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local U = T.UI.PG
  T:CreateWindow()
  local win = T.window
  win:Show()
  ck(win.Takeover and win.SyncTakeovers and win.IsWideView, "window knows takeovers")
  win:SelectTab(win.TAB_PROFESSIONS)
  -- narrow window: a takeover makes it full width, closing goes back
  win:SetPaneShown(false)
  ck(win:LayoutMode() == "narrow", "narrow first")
  local closed = 0
  local view = U.Takeover(win, { key = "test", title = "Fargodeep Mine", sub = "Elwynn Forest", icon = "Trade_Mining",
    onClose = function() closed = closed + 1 end, onLayout = function(v, mode, k) v.lastMode, v.lastK = mode, k end })
  ck(view.area and view.sign and view.top, "parts")
  ck(not view:IsShown(), "hidden until opened")
  view:Open()
  ck(view:IsShown() and win:Takeover() == view and win:LayoutMode() == "full" and win.layoutMode == "full", "open: full width")
  ck(view.lastMode == "full" and view.lastK == 1, "placed with the window")
  -- another tab hides it; coming back shows it again
  win:SelectTab(win.TAB_GEAR)
  ck(not view:IsShown() and win:LayoutMode() == "narrow", "another tab: hidden, narrow again")
  win:SelectTab(win.TAB_PROFESSIONS)
  ck(view:IsShown() and win:LayoutMode() == "full", "back: shown")
  -- the Casino still places as before
  win:SelectTab(win.TAB_CASINO)
  ck(win:IsWideView() and win:LayoutMode() == "full" and not view:IsShown(), "casino")
  -- opening from another tab goes to the home tab
  view:Open()
  ck(win.tab == win.TAB_PROFESSIONS and view:IsShown(), "open jumps to its tab")
  ck(view:Close() and not view:IsShown() and win:LayoutMode() == "narrow" and closed == 1, "close: narrow again")
  -- the page under a takeover is hidden and not refreshed (no glints or stash events under it)
  local page = win.parts.pages[win.TAB_PROFESSIONS]
  local ticks = 0
  local realTick = T.WorkshopTick
  T.WorkshopTick = function(self, ...) ticks = ticks + 1; return realTick(self, ...) end
  T.db.class = "WARRIOR"
  T:ProfState().unlocked = T:ProfState().unlocked or {}
  win.profView = "main"
  ck(page:IsShown(), "the page shows with no takeover")
  win:Refresh(); if page.scripts.OnUpdate then page.scripts.OnUpdate(page, 0.2) end
  local before = ticks
  ck(before > 0, "the spots view drives WorkshopTick with no takeover")
  view:Open()
  ck(not page:IsShown() and view:IsShown(), "a takeover hides its page")
  win:Refresh(); win:RefreshLight()
  ck(ticks == before, "nothing drives the spots under a takeover: " .. ticks .. " vs " .. before)
  win:SelectTab(win.TAB_GEAR); win:SelectTab(win.TAB_PROFESSIONS)
  ck(not page:IsShown() and view:IsShown() and ticks == before, "still hidden after a tab change")
  view:Close()
  ck(page:IsShown(), "closing shows the page again")
  T.WorkshopTick = realTick
  ck(view.sign.back == view.back and view.back:GetText() == "Back to Professions", "the Back button is on the sign")
  -- compact: scaled to the width
  view:Open()
  view.SetScale = function(v, sc) v._sc = sc end
  win:SetCompact(true)
  ck(view.lastMode == "compact" and view.lastK < 1 and near(view._sc, view.lastK), "compact scales it by k (a child of the window): " .. tostring(view._sc))
  win:SetCompact(false)
  view:Close(true)
  win:SetPaneShown(true)

  -- cursor: screen position / scale, minus the frame's left and top
  local field = CreateFrame("Frame")
  field.GetLeft = function() return 100 end; field.GetTop = function() return 500 end
  field.GetWidth = function() return 640 end; field.GetHeight = function() return 440 end
  field.GetEffectiveScale = function() return 0.5 end
  local realCursor = GetCursorPosition
  GetCursorPosition = function() return 0.5 * (100 + 85), 0.5 * (500 - 130) end
  local x, y, inside = U.CursorIn(field)
  ck(near(x, 85) and near(y, 130) and inside, "cursor in frame: " .. tostring(x) .. " " .. tostring(y))
  local c, r = U.CursorCell(field, 40, 40, 0, 10.5)
  ck(c == 2 and r == 13, "cursor cell with camera: " .. tostring(c) .. " " .. tostring(r))
  GetCursorPosition = function() return 0, 0 end
  ck(select(3, U.CursorIn(field)) == false, "outside")
  GetCursorPosition = realCursor
  ck(U.CursorIn(CreateFrame("Frame")) == nil, "no position yet: nil")

  -- particles: pooled, never more textures than max, nothing new once warm
  local host = CreateFrame("Frame")
  local made = 0
  host.CreateTexture = function() made = made + 1; return CreateFrame("Texture") end
  local realCF = CreateFrame
  local layerMade
  CreateFrame = function(kind, ...) local f = realCF(kind, ...); if not layerMade then layerMade = f; f.CreateTexture = host.CreateTexture end return f end
  local P = U.Particles(host, { max = 16 })
  CreateFrame = realCF
  for name in pairs(U.PRESETS) do P:Emit(10, 10, 3, name) end
  ck(P:Live() <= 16 and made == 16, "pool max: " .. P:Live() .. " live, " .. made .. " made")
  for i = 1, 40 do P:Update(0.1) end
  ck(P:Live() == 0, "all expire")
  P:Emit(10, 10, 12, "chips", { color = { 1, 0, 0 } })
  ck(made == 16, "nothing new once warm")
  P:Clear(); ck(P:Live() == 0, "clear")
  local l, rr, t, b = U.AtlasCoords("coin")
  ck(l > 0.875 and rr < 1 and t > 0.5 and b < 1, "atlas coords inset")

  -- floats: a fixed pool, the oldest reused
  local F = U.Floats(CreateFrame("Frame"), { max = 4 })
  for i = 1, 6 do F:Add("+" .. i, 10, 10) end
  local active = 0
  for _, f in ipairs(F.list) do if f.active then active = active + 1 end end
  ck(#F.list == 4 and active == 4, "floats pool")
  for i = 1, 20 do F:Update(0.1) end
  active = 0
  for _, f in ipairs(F.list) do if f.active then active = active + 1 end end
  ck(active == 0, "floats fade")

  -- banner, shaker, overlay, pips, stamp, driver
  local B = U.Banner(CreateFrame("Frame"))
  B:Play("New record", "212 yards deep")
  for i = 1, 40 do B:Update(0.1) end
  ck(not B:IsShown(), "banner ends")
  local S = U.Shaker(); S:Kick(5, 0.2)
  local dx = S:Update(0.05); ck(math.abs(dx) <= 5, "shake")
  S:Update(0.3); ck(select(1, S:Update(0.01)) == 0, "shake ends")
  local O = U.Overlay(CreateFrame("Frame"), { w = 300, h = 200, title = "Geode" })
  O:Open(); O.scripts.OnUpdate(O, 0.3)
  ck(O:IsShown() and O:IsOpen(), "overlay opens")
  O:Close(); O.scripts.OnUpdate(O, 0.3)
  ck(not O:IsShown(), "overlay closes")
  local pips = U.ChargePips(CreateFrame("Frame"), "kt")
  pips:Refresh()
  ck(#pips.pips == 4, "pips for the game")
  T:PGUseCharge("kt"); pips:Refresh()
  ck(pips.shown and pips.shown:find("Next in"), "pips timer: " .. tostring(pips.shown))
  local st = U.GradeStamp(CreateFrame("Frame"))
  st:Play(PG.GRADES[1]); st.scripts.OnUpdate(st, 0.3)
  ck(st.burst, "stamp lands")
  local fr = CreateFrame("Frame")
  local steps, renders = 0, 0
  U.Driver(fr, { onStep = function() steps = steps + 1 end, onRender = function() renders = renders + 1 end })
  fr.scripts.OnUpdate(fr, 1.0)
  ck(steps == 4 and renders == 1, "driver: 4 steps at most")

  -- the kit preview: test mode only
  T.db.ui.testMode = nil
  ck(not U.KitPreview(), "preview needs test mode")
  T.db.ui.testMode = true
  ck(U.KitPreview() and U.preview:IsShown() and win:LayoutMode() == "full", "preview opens")
  U.preview.scripts.OnUpdate(U.preview, 0.05)
  U.preview:Close()
  ck(not U.preview:IsShown(), "preview closes")
''')


def _text():
    bad = []
    for fn in ("ProfGames.lua", "UI_ProfGames.lua"):
        src = open(os.path.join(ROOT, fn), encoding="utf-8").read()
        for m in re.finditer(r'"((?:[^"\\]|\\.)*)"', src):
            s = m.group(1)
            if "—" in s or ("!" in s and " " in s and not s.startswith("^")):
                bad.append("%s: %s" % (fn, s))
        if "—" in src:
            bad.append(fn + ": an em dash")
    if bad:
        raise AssertionError("mini-game kit text: " + "; ".join(bad))
