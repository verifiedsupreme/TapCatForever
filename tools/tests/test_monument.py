# 1.7.17: the Tycoon's Monument (an account-wide Trade Gold sink: +1% Trade Gold for every cat per
# tier, TapCoins once per tier, statue looks, titles) and the Goldsmith's Exchange (Trade Gold for
# TapCoins, at most 5,000 a week for the whole account; 1.8.0, was 300). Also the leaderboard's Tycoon numbers (an
# optional sixth L2 field older clients skip), the party message's q=<tier> and the Professions page
# panel. Monument.lua, UI_Monument.lua.
import sys


def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % (seed % 2147483647))
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local function near(a, b) return math.abs(a - b) <= math.abs(b) * 1e-9 + 1e-9 end
      T:SetClass("MAGE")
      local s = T:ProfState()

      -- an older save has no Monument; a broken one is repaired
      ck(T.db.monument == nil and T:MonumentTier() == 0 and T:MonumentMult() == 1, "no Monument in an older save: tier 0, no bonus")
      T.db.monument = "broken"
      local m = T:MonumentState()
      ck(type(m) == "table" and m.tier == 0 and m.progress == 0 and m.ex.bought == 0, "a broken Monument loads as a new one")
      T.db.monument = { tier = 0 / 0, progress = -5, ex = { bought = "x" } }
      m = T:MonumentState()
      ck(m.tier == 0 and m.progress == 0 and m.ex.bought == 0, "odd numbers in a save are repaired")
      ck(not T:ExchangeOpen(), "the exchange waits for tier 1")
      ck(T:ExchangeBuy(1) == false, "nothing to buy before tier 1")

      -- costs
      -- (1.8.0 retune) tier n costs 1.2e5 * n^12 up to tier 20, then cost(20) * (n / 20)^2; TapCoins 50 * n, at most 1,000
      ck(T.MONUMENT_BASE == 1.2e5 and T.MONUMENT_POWER == 12 and T.MONUMENT_KNEE == 20 and T.MONUMENT_TAIL == 2, "the constants")
      ck(near(T.MonumentCost(1), 1.2e5) and near(T.MonumentCost(10), 1.2e17) and near(T.MonumentCost(20), 1.2e5 * 20 ^ 12), "tier n costs 1.2e5 * n^12")
      ck(near(T.MonumentCost(21), 1.2e5 * 20 ^ 12 * 1.05 ^ 2) and near(T.MonumentCost(30), 1.2e5 * 20 ^ 12 * 2.25), "past tier 20 the cost grows as (n / 20)^2")
      local s20, s30 = 0, 0
      for n = 1, 30 do local c = T.MonumentCost(n); s30 = s30 + c; if n <= 20 then s20 = s20 + c end end
      ck(s30 < 10 * s20, "tiers 1-30 cost less than 10 times tiers 1-20 (diamond within reach): " .. s30 / s20)
      local up = true
      for n = 2, 300 do
        local r = T.MonumentCost(n) / T.MonumentCost(n - 1)
        if not (r > 1 and r <= T.MonumentCost(n - 1) / math.max(1, T.MonumentCost(n - 2)) + 1e-9) then up = false end
        if T.MonumentCost(n) ~= T.MonumentCost(n) or T.MonumentCost(n) == math.huge then up = false end
      end
      ck(up, "every tier costs more than the last, by a factor that shrinks, and fits a number up to tier 300")
      ck(T.MonumentTierCoins(3) == 150 and T.MonumentTierCoins(20) == 1000 and T.MonumentTierCoins(40) == 1000, "TapCoins: 50 * n, at most 1000")

      -- pouring: partial, then exactly the rest
      s.gold = 5e4
      local ok = T:MonumentPour("all")
      ck(ok and m.tier == 0 and near(m.progress, 5e4) and s.gold == 0, "50K poured: no tier yet, kept as progress")
      ck(T:MonumentPour("all") == false, "nothing to pour with no gold")
      ck(T:MonumentPour(0 / 0) == false and T:MonumentPour(-5) == false, "a broken amount pours nothing")
      s.gold = 2e4
      ck(T:MonumentPour("tier") == false and s.gold == 2e4, "Finish tier needs the whole rest")
      s.gold = 9e4
      local coins0 = T.db.coins
      ok = T:MonumentPour("tier")
      ck(ok and m.tier == 1 and m.progress < 1 and near(s.gold, 2e4), "Finish tier pours exactly what tier 1 needs")
      ck(T.db.coins == coins0 + 50, "tier 1 pays 50 TapCoins: " .. (T.db.coins - coins0))
      ck(near(T:MonumentMult(), 1.01) and T:ExchangeOpen(), "tier 1: +1% Trade Gold, the exchange opens")
      ck(T.MonumentLook(1).key == "stone" and T.MonumentLook(0).key == "plinth", "tier 1 is a stone statue")

      -- many tiers at once: titles, looks, TapCoins, chat without exclamation marks
      local need = 0
      for t = 2, 10 do need = need + T.MonumentCost(t) end
      s.gold = need * 1.0000001
      coins0 = T.db.coins
      _notes = {}
      ok = T:MonumentPour("all")
      ck(ok and m.tier == 10, "enough for tiers 2 to 10 raises it to 10: " .. m.tier)
      ck(T.db.coins - coins0 == 2700, "tiers 2 to 10 pay 100 + ... + 500 TapCoins: " .. (T.db.coins - coins0))
      ck(T.db.titles and T.db.titles["Tycoon"], "tier 10 gives the Tycoon title")
      ck(T.MonumentLook(10).key == "silver", "tier 10 is silver")
      for _, line in ipairs(_notes) do ck(not line:find("!", 1, true), "no exclamation marks: " .. line) end
      local said = table.concat(_notes, "\n")
      ck(said:find("silver statue", 1, true) and not said:find("bronze statue", 1, true) and said:find("9 tiers at once", 1, true), "one line for many tiers, and the newest look: " .. said)
      ck(m.paid == 10, "TapCoins paid up to tier 10")

      -- the bonus: every cat, on top of Renown, and selling a business never takes it down
      s.renown = 10
      local got = T:EarnGold(1000)
      ck(near(got, 1000 * 1.2 * 1.1), "EarnGold: Renown and the Monument: " .. got)
      local w = T:WithTradeClass("WARRIOR", function(self) return self:EarnGold(100, true) end)
      ck(near(w, 110), "another cat earns the Monument bonus too (plain sales included): " .. tostring(w))
      s.lifetime = math.max(s.lifetime, 1e15)
      T:PrestigeTrade()
      ck(m.tier == 10 and near(T:MonumentMult(), 1.1), "selling the business keeps the Monument")
      ck(m.byClass.MAGE and m.byClass.MAGE > 0 and near(m.poured, m.byClass.MAGE), "who poured what is kept")

      -- the Goldsmith's Exchange
      s = T:ProfState()
      -- a brand new cat (no spots, no Trade Gold ever) pays the floor price
      ck(T:WithTradeClass("PRIEST", function(self) return self:ExchangeBase() end) == T.EXCHANGE_FLOOR, "a new cat pays the floor price")
      -- a cat that just sold its business still pays for all it ever earned (1e15 lifetime)
      ck(near(T:ExchangeBase(), math.max(T.EXCHANGE_FLOOR, T.EXCHANGE_LIFE * s.lifetime)) and T:ExchangeBase() > T.EXCHANGE_FLOOR,
        "a sold cat pays at least its share of lifetime Trade Gold: " .. T:ExchangeBase())
      local fam = T:MainProf()
      s.ops[fam][3].n = 50
      s.lifetime = 0   -- (just the income now)
      local inc = T:GatherIncome() * (1 + 0.02 * s.renown) * T:MonumentMult()
      ck(inc > 0 and near(T:ExchangeBase(), math.max(T.EXCHANGE_FLOOR, 120 * inc)), "a coin costs 2 minutes of income, with Renown and the Monument")
      local base = T:ExchangeBase()
      -- (1.8.0) 5,000 a week, each coin 0.06% dearer: the week's last coin about 20 times the first, as the 300th was at 1%
      local R = 1 + T.EXCHANGE_RISE
      ck(T.EXCHANGE_WEEKLY == 5000 and T.EXCHANGE_RISE == 0.0006, "5,000 a week, 0.06% a coin")
      ck(R ^ (T.EXCHANGE_WEEKLY - 1) > 19 and R ^ (T.EXCHANGE_WEEKLY - 1) < 21 and math.abs(R ^ 4999 - 1.01 ^ 299) < 1.5,
        "the last coin costs about 20 times the first, as before: " .. R ^ 4999 .. " vs " .. 1.01 ^ 299)
      ck(near(T:ExchangeCost(1), base) and near(T:ExchangeCost(2), base * (2 + T.EXCHANGE_RISE)), "each coin 0.06% dearer")
      ck(near(T:ExchangeCost(5000), base * (R ^ 5000 - 1) / T.EXCHANGE_RISE) and T:ExchangeCost(5000) < base * 5000 * 21,
        "a whole week's coins: " .. T:ExchangeCost(5000) / base .. " first coins")
      s.gold = T:ExchangeCost(10) * 1.0000001
      coins0 = T.db.coins
      ok = T:ExchangeBuy(10)
      ck(ok and T.db.coins == coins0 + 10 and s.gold < base and T:ExchangeState().bought == 10, "bought 10 coins")
      ck(near(T:ExchangeCost(1), base * R ^ 10), "the 11th coin costs 1.0006^10 of the first")
      ck(T:ExchangeBuy(1) == false and T.db.coins == coins0 + 10, "no gold, no coin")
      -- buy max: exactly as many as the gold pays for, never one more or one less
      for _, k in ipairs({ 1, 2, 3, 99, 100, 777, 1000, 2500, 4321, 4989, 4990 }) do
        s.gold = T:ExchangeCost(k)
        ck(T:ExchangeMaxBuy() == k, "max with exactly the gold for " .. k .. ": " .. T:ExchangeMaxBuy())
        s.gold = T:ExchangeCost(k) * (1 - 1e-9)
        ck(T:ExchangeMaxBuy() == k - 1, "max with a hair less than the gold for " .. k .. ": " .. T:ExchangeMaxBuy())
        if k < 4990 then
          s.gold = (T:ExchangeCost(k) + T:ExchangeCost(k + 1)) / 2
          ck(T:ExchangeMaxBuy() == k, "max between " .. k .. " and " .. (k + 1) .. ": " .. T:ExchangeMaxBuy())
        end
      end
      s.gold = T:ExchangeCost(4990) * 1000
      ck(T:ExchangeMaxBuy() == 4990, "max stops at what is left this week")
      -- the coins in two buys cost what they cost in one: real buys, the Trade Gold they take
      ck(near(T:ExchangeCost(1000) + T:ExchangeCost(2000) * R ^ 1000, T:ExchangeCost(3000)), "1,000 then 2,000 cost the same as 3,000 (the formula)")
      do
        local ex0, m1 = T:ExchangeState(), T:MonumentState()
        local b0, c0, t0 = ex0.bought, T.db.coins, m1.exTotal
        local one, two, three = T:ExchangeCost(1000), nil, T:ExchangeCost(3000)
        s.gold = three * 1.5
        local g0 = s.gold
        ck(T:ExchangeBuy(1000) and near(g0 - s.gold, one), "buying 1,000 takes what 1,000 cost: " .. (g0 - s.gold) .. " vs " .. one)
        two = T:ExchangeCost(2000)
        local g1 = s.gold
        ck(T:ExchangeBuy(2000) and near(g1 - s.gold, two), "then buying 2,000 takes what 2,000 cost: " .. (g1 - s.gold) .. " vs " .. two)
        ck(near(g0 - s.gold, three) and T.db.coins == c0 + 3000 and T:ExchangeState().bought == b0 + 3000,
          "1,000 then 2,000 took the Trade Gold one buy of 3,000 costs: " .. (g0 - s.gold) .. " vs " .. three)
        T:ExchangeState().bought, T.db.coins, m1.exTotal = b0, c0, t0
      end
      -- big numbers: a huge income still gives finite, exact prices and the right max
      local m0 = T:MonumentState()
      local best0 = m0.best.MAGE
      m0.best.MAGE = 1e30
      local big = T:ExchangeBase()
      ck(near(big, 120 * 1e30) and near(T:ExchangeCost(4990), big * R ^ 10 * (R ^ 4990 - 1) / T.EXCHANGE_RISE) and T:ExchangeCost(4990) < math.huge,
        "a huge income: " .. tostring(T:ExchangeCost(4990)))
      s.gold = T:ExchangeCost(1234)
      ck(T:ExchangeMaxBuy() == 1234, "a huge income: max still exact: " .. T:ExchangeMaxBuy())
      s.gold = 1e300
      ck(T:ExchangeMaxBuy() == 4990, "all the gold there is: max is what is left")
      m0.best.MAGE = best0
      ck(near(T:ExchangeBase(), base), "the price is back")
      -- a broken save can't push the count past the week
      local saved = m0.ex.bought
      m0.ex.bought = 1e12
      ck(T:MonumentState().ex.bought == T.EXCHANGE_WEEKLY and T:ExchangeLeft() == 0 and T:ExchangeMaxBuy() == 0, "a count past the week is cut to it")
      m0.ex.bought = saved
      s.gold = 1e300
      ok = T:ExchangeBuy("max")
      ck(ok and T:ExchangeState().bought == 5000 and T.db.coins == coins0 + 5000, "max stops at 5,000 a week: " .. T:ExchangeState().bought)
      ck(T:ExchangeBuy(1) == false and T:ExchangeLeft() == 0, "nothing more this week")
      -- another cat on the account: the same weekly limit
      T:SetClass("WARRIOR")
      local ws = T:ProfState()
      ws.gold = 1e300
      ck(T:ExchangeBuy(5) == false and T.db.coins == coins0 + 5000, "an alt can't buy more this week")
      -- a new week (the fallback reset: Tuesday 15:00 UTC, by the realm's clock)
      local oldServerTime = GetServerTime
      _srv = time()
      GetServerTime = function() return _srv end
      local wk = T.ExchangeWeekKey()
      local srv0 = _srv
      ck(wk <= _srv and _srv - wk < 7 * 86400 and (wk - 15 * 3600) % 86400 == 0 and math.floor(wk / 86400 + 4) % 7 == 2,
        "the week starts on Tuesday 15:00 UTC: " .. wk)
      _srv = wk + 7 * 86400 - 1
      ck(T.ExchangeWeekKey() == wk and T:ExchangeLeft() == 0, "the same week until the last second")
      _srv = wk + 7 * 86400
      ck(T.ExchangeWeekKey() == wk + 7 * 86400 and T:ExchangeLeft() == 5000 and T:ExchangeBuy(5) and T.db.coins == coins0 + 5005, "a new week at the reset: 5,000 more")
      -- the clock going back (or a different week start) never gives another 5,000
      _srv = wk + 3 * 86400
      ck(T:ExchangeLeft() == 4995, "the clock moved back: the same week, no new coins")
      _srv = wk + 7 * 86400 + 3600
      ck(T:ExchangeLeft() == 4995, "and forward again: still the same week")
      -- the realm's own weekly reset, read a moment apart and a few hours off the fallback
      local nextReset = wk + 7 * 86400 + 4 * 3600   -- a realm that resets 4 hours later
      C_DateAndTime = { GetSecondsUntilWeeklyReset = function() return nextReset - _srv + 1 end }
      ck(T.ExchangeWeekKey() == nextReset - 7 * 86400 and T:ExchangeLeft() == 4995, "a week start a few hours away is the same week")
      _srv = nextReset + 2
      C_DateAndTime.GetSecondsUntilWeeklyReset = function() return nextReset + 7 * 86400 - _srv end
      ck(T.ExchangeWeekKey() == nextReset and T:ExchangeLeft() == 4995, "a reset only hours after the stored week start gives nothing")
      nextReset = nextReset + 7 * 86400
      _srv = nextReset + 2
      C_DateAndTime.GetSecondsUntilWeeklyReset = function() return nextReset + 7 * 86400 - _srv end
      ck(T.ExchangeWeekKey() == nextReset and T:ExchangeLeft() == 5000, "the realm's next reset starts a new week")
      T:ExchangeBuy(5)
      for i = 1, 20 do
        _srv = _srv + 3600
        ck(T:ExchangeLeft() == 4995, "the same week, hour after hour: " .. i)
      end
      C_DateAndTime = nil
      ck(T:ExchangeLeft() == 4995, "the realm clock gone again: still no reset")
      _srv = srv0
      ck(T:ExchangeLeft() == 4995, "a clock moved a week back: no reset")
      GetServerTime = oldServerTime
      -- an older save (a text week) is a number now
      T.db.monument.ex = { week = "20261201", bought = 7 }
      ck(type(T:MonumentState().ex.week) == "number", "a text week from a test build is repaired")
      T:SetClass("MAGE")

      -- selling a business never makes coins cheaper
      s = T:ProfState()
      for _, f in pairs(s.ops) do for i = 1, #f do f[i].n = 300 end end
      s.lifetime = T.LifetimeForRenown(s.renown + 10)   -- (enough for a sale, small next to the income)
      local before = T:ExchangeBase()
      ck(near(before, 120 * T:ExchangeIncome()) and before > T.EXCHANGE_FLOOR * 10 and before > T.EXCHANGE_LIFE * s.lifetime * 10,
        "a cat with many spots pays for its income: " .. before)
      ck(T:PrestigeTrade(), "the business sells")
      s = T:ProfState()
      ck(T:GatherIncome() == 0 and near(T:ExchangeBase(), before), "after a sale the price stays: " .. T:ExchangeBase() .. " vs " .. before)
      ck(T:WithTradeClass("PRIEST", function(self) return self:ExchangeBase() end) == T.EXCHANGE_FLOOR, "another cat's best income is its own")

      -- the last tier
      m.tier = T.MONUMENT_MAX_TIER
      ck(T:MonumentNeed() == nil and T:MonumentPour("all") == false, "a finished Monument takes no more gold")
      m.tier = 10

      -- the leaderboard's Tycoon numbers
      local d = T:DepthState()
      d.masterworks = 7
      d.rep.tailoring = 7600   -- Artisan (5)
      local tm, rn, mw, gr, st = T:TycoonStats()
      ck(tm == 10 and rn >= 15 and mw >= 7 and gr == 5 and st == 0, string.format("tycoon stats %s %s %s %s %s", tm, rn, mw, gr, st))
      local x = T:LeaderboardOwnExtra()
      ck(x.y and x.y[1] == 10 and x.y[4] == 5, "own extra carries the Tycoon numbers")
      ck(T.LeaderboardValidExtra(x), "valid extra")
      local e = { n = "Ziggu-Forever", xts = 1800000000, x = x }
      local text = T.LeaderboardExtraText(e)
      ck(text and text:match(";10%.%d+%.%d+%.5%.0$"), "the L2 ends with the Tycoon field: " .. tostring(text))
      local n, ts, px = T.LeaderboardParseExtra(text)
      ck(px and px.y and px.y[1] == 10 and px.y[3] == x.y[3], "the Tycoon field reads back")
      local old = "L2;Zed-Forever;1800000000;1.2.3.4.5.6.7.8.9;12345;1.2.3.4.5.6.7"
      local _, _, ox = T.LeaderboardParseExtra(old)
      ck(ox and ox.y == nil, "an older L2 has none")
      local _, _, gx = T.LeaderboardParseExtra(old .. ";and more")
      ck(gx and gx.y == nil, "a sixth field from someone else is skipped")
      local _, _, lx = T.LeaderboardParseExtra(old .. ";3.4.5.6.7.8.9")
      ck(lx and lx.y and lx.y[1] == 3 and lx.y[5] == 7, "more Tycoon numbers from a later version are skipped")
      ck(T.LeaderboardParseExtra(old .. ";3.4") and select(3, T.LeaderboardParseExtra(old .. ";3.4")).y == nil, "too few numbers: no Tycoon field, the rest still counts")
      ck(not T.LeaderboardValidExtra({ lv = x.lv, sk = x.sk, g = 1, y = { 1, 2 } }), "a broken Tycoon list is refused")
      local long = T.LeaderboardExtraText({ n = string.rep("A", 40) .. "-" .. string.rep("B", 39), xts = 99999999999,
        x = { lv = { 200, 200, 200, 200, 200, 200, 200, 200, 200 }, g = 9.9e99, sk = { 999, 999, 999, 999, 999, 999, 999 },
              y = { 999999999, 999999999, 999999999, 99, 999 } } })
      ck(long and #long <= 250 and T.LeaderboardParseExtra(long), "the longest L2 with the Tycoon field fits: " .. tostring(long and #long))
      local found = false
      for _, pb in ipairs(T.LB_PROF_BOARDS) do if pb[1] == "tycoon" then found = true end end
      ck(found, "a Tycoons board in the Professions section")

      -- the party message
      local payload = T:PartyPayload()
      ck(payload:find(",q=10,", 1, true), "the party message carries the tier: " .. payload)
      local _, _, _, _, _, stats = T.PartyParse("U1;" .. payload)
      ck(stats and stats.monument == 10, "a friend reads the tier")
      ck(T.MonumentProfileLine(10) == "Monument: Silver statue (tier 10)" and T.MonumentProfileLine(0) == nil, "the profile line")
      return table.concat(fails, "; ")
    ''')
    if r:
        raise AssertionError("monument: " + r)
    _board(seed, load_addon)
    _window(seed, load_addon)
    print("monument section (account-wide tiers, +1% Trade Gold per tier for every cat, TapCoins once per tier, looks and titles, "
          "kept through a sale; goldsmith's exchange at 2 minutes of the best income (never cheaper after a sale), 0.06% more a coin, 5,000 a week per account, buy max exact by the realm's weekly reset; Tycoon "
          "leaderboard field and board; party tier; Professions panel): all checks passed")


def _board(seed, load_addon):
    LB_CLIENT = sys.modules["__main__"].LB_CLIENT
    lua = load_addon(login=False)
    lua.execute(LB_CLIENT)
    lua.execute('_charName = "Ziggu"; _fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    lua.execute("_optIn(true)")
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      T.db.monument = { tier = 4 }
      -- two players on the board: one Tycoon at tier 9, one on an older version (no Tycoon numbers)
      local b = T.LeaderboardBoard(true)
      b.e["alpha-forever"] = { n = "Alpha-Forever", c = "MAGE", l = 20, t = 10, a = 1, z = 1, v = "1.7.17", ts = _srv, d = true,
        x = { lv = { 1, 1, 1, 1, 1, 1, 20, 1, 1 }, g = 1e12, sk = { 1, 1, 1, 1, 1, 1, 1 }, y = { 9, 50, 3, 4, 1 } }, xts = _srv }
      b.e["bravo-forever"] = { n = "Bravo-Forever", c = "MAGE", l = 20, t = 99, a = 1, z = 1, v = "1.7.16", ts = _srv, d = true,
        x = { lv = { 1, 1, 1, 1, 1, 1, 20, 1, 1 }, g = 1e13, sk = { 1, 1, 1, 1, 1, 1, 1 } }, xts = _srv }
      b.e["charlie-forever"] = { n = "Charlie-Forever", c = "MAGE", l = 20, t = 1, a = 1, z = 1, v = "1.7.17", ts = _srv, d = true,
        x = { lv = { 1, 1, 1, 1, 1, 1, 20, 1, 1 }, g = 1e13, sk = { 1, 1, 1, 1, 1, 1, 1 }, y = { 4, 900, 3, 4, 1 } }, xts = _srv }
      local list = T:LeaderboardSection("prof", "tycoon")
      local names = {}
      for _, row in ipairs(list) do names[#names + 1] = row.n .. "=" .. row.val end
      local got = table.concat(names, ",")
      ck(#list == 3 and list[1].n == "Alpha-Forever" and list[2].n == "Charlie-Forever" and list[3].self, "Tycoons: by tier, ties by Renown, older versions left out: " .. got)
      -- the gold board still works the same
      ck(#T:LeaderboardSection("prof", "gold") == 4, "the Trade Gold board still has everyone")
      return table.concat(fails, "; ")
    ''')
    if r:
        raise AssertionError("monument board: " + r)


def _window(seed, load_addon):
    lua = load_addon()
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      T:SetClass("MAGE")
      _notes = {}
      T:ToggleWindow(); local win = T.window
      win:SelectTab(win.TAB_PROFESSIONS); win:Refresh()
      local f = win.profMonument
      ck(f and not f:IsShown(), "the Monument panel is built and closed")
      local page
      for _, fr in ipairs(_frames) do if fr.monumentBtn then page = fr end end
      ck(page and page.monumentBtn, "the header button")
      ck(page.monumentBtn.tex.tex == T.MONUMENT_LOOKS[1].icon, "the header shows the empty plinth")
      -- open it (the bag closes)
      win.profBag:Show()
      page.monumentBtn.scripts.OnClick(page.monumentBtn)
      ck(f:IsShown() and not win.profBag:IsShown(), "the button opens the panel and closes the bag")
      win:Refresh()
      local s = T:ProfState()
      s.gold = T.MonumentCost(1) * 3
      -- Pour all asks first
      local pourAll
      for _, fr in ipairs(_frames) do if fr.label == "Pour all" then pourAll = fr end end
      ck(pourAll, "Pour all button")
      pourAll.scripts.OnClick(pourAll)
      ck(T:MonumentTier() == 0 and pourAll:GetText() == "Sure?", "the first click asks: " .. tostring(pourAll:GetText()))
      pourAll.scripts.OnClick(pourAll)
      ck(T:MonumentTier() == 1 and s.gold == 0, "the second click pours: tier " .. T:MonumentTier())
      win:Refresh()
      ck(page.monumentBtn.tex.tex == T.MonumentLook(1).icon, "the header shows the stone statue")
      -- (1.8.0) the exchange buttons: 5,000 a week takes a few clicks, not hundreds
      local buyBtn = {}
      for _, fr in ipairs(_frames) do if type(fr.label) == "string" and fr.label:find("^Buy ") then buyBtn[fr.label] = fr end end
      ck(buyBtn["Buy 1"] and buyBtn["Buy 10"] and buyBtn["Buy 100"] and buyBtn["Buy 1,000"] and buyBtn["Buy max"], "Buy 1, 10, 100, 1,000 and max")
      if buyBtn["Buy 1,000"] and buyBtn["Buy max"] then
        local c0 = T.db.coins
        local function near(a, b) return math.abs(a - b) <= math.abs(b) * 1e-9 + 1e-9 end
        -- the Trade Gold the buttons take: Buy 1,000 then Buy max cost what the whole week costs in one buy
        local week, first = T:ExchangeCost(T:ExchangeLeft()), T:ExchangeCost(1000)
        s.gold = week * 1.5
        local g0 = s.gold
        buyBtn["Buy 1,000"].scripts.OnClick(buyBtn["Buy 1,000"])
        ck(T:ExchangeState().bought == 1000 and T.db.coins == c0 + 1000, "Buy 1,000 buys 1,000: " .. T:ExchangeState().bought)
        ck(near(g0 - s.gold, first), "Buy 1,000 takes what 1,000 cost: " .. (g0 - s.gold) .. " vs " .. first)
        win:Refresh()
        ck(buyBtn["Buy max"]:GetText() == "Buy " .. T.Commas(4000), "Buy max shows how many: " .. tostring(buyBtn["Buy max"]:GetText()))
        buyBtn["Buy max"].scripts.OnClick(buyBtn["Buy max"])
        ck(T:ExchangeState().bought == 5000 and T.db.coins == c0 + 5000, "Buy max buys the rest of the week: " .. T:ExchangeState().bought)
        ck(near(g0 - s.gold, week), "the two clicks took what the whole week costs: " .. (g0 - s.gold) .. " vs " .. week)
        win:Refresh()
        ck(buyBtn["Buy max"]:GetText() == "Buy max", "nothing left: Buy max")
        local said = false
        local want = string.format("%s TapCoins (%s of %s this week)", T.Commas(1000), T.Commas(1000), T.Commas(5000))
        for _, line in ipairs(_notes) do if line:find(want, 1, true) then said = true end end
        ck(said, "the chat line says 1,000 of 5,000")
        s.gold = 0
      end
      -- the bag closes the Monument
      win.profBag:Show()
      ck(not f:IsShown(), "opening the bag closes the Monument")
      for _, line in ipairs(_notes) do
        ck(not line:find("error", 1, true), "no errors: " .. line)
        ck(not line:find("!", 1, true), "no exclamation marks: " .. line)
      end
      -- the art exists for every look
      for _, l in ipairs(T.MONUMENT_LOOKS) do _textures[l.icon] = true; _textures[l.art] = true end
      return table.concat(fails, "; ")
    ''')
    if r:
        raise AssertionError("monument window: " + r)
    import os
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    for key in ("plinth", "stone", "bronze", "silver", "gold", "mithril", "diamond"):
        for name in ("ic_mon_" + key, "mon_" + key):
            p = os.path.join(root, "Art", "v", name + ".tga")
            if not os.path.exists(p):
                raise AssertionError("monument art missing: " + p)
