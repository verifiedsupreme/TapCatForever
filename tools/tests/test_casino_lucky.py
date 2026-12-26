# 1.7.12 Lucky odds: games against the house lean toward the player. (1.9.0) Lucky play is capped a day for
# real (1,000 in 1.9.0, 2,500 since 1.9.1): only the part of a bet that fits under what is left today plays at
# lucky odds, the rest at house odds; the day is the server's.
#   Death roll: about 55% of games won (a lucky roll is the higher of two), a win pays 2.1x (1.94x on house odds).
#   Rock paper scissors: ties a third of the time, 55% of the rest won, a win pays 2.1x.
#   Slots: a spin that pays nothing spins again 15% of the time, and wins pay 10% more.
#   Blackjack: a tie goes to the player, and a blackjack pays 2 to 1.
# Duels with friends are untouched (no house).
def check(seed, load_addon):
    lua = load_addon()
    lua.execute("_realCap = TapCatForever.CASINO_LUCKY_CAP; TapCatForever.CASINO_LUCKY_CAP = 1e18; T = TapCatForever; C = T:CasinoData()")
    fails = []
    def ck(c, m):
        if not c: fails.append(m)
    ev, ex = lua.eval, lua.execute
    ex('''
      function _dr(n, bet)
        local wins, paid = 0, 0
        for i = 1, n do
          T.db.coins = 1e9
          assert(T:DeathRollSoloStart(bet, 1000))
          local guard = 0
          while true do
            local cur, running = T:DeathRollSolo()
            if not running then if cur.loser == "house" then wins = wins + 1; paid = paid + cur.paid end; break end
            if cur.turn == "me" then assert(T:DeathRollSoloRoll()) else _clock = _clock + 2; T.DR.Tick() end
            guard = guard + 1; assert(guard < 5000)
          end
        end
        return wins, paid
      end
      function _slots(n, bet)
        local w0, p0 = C.slots.wagered, C.slots.won
        local hits = 0
        for i = 1, n do
          T.db.coins = 1e9
          local r = assert(T:SlotsSpin(bet))
          if r.win > 0 then hits = hits + 1 end
          T:CasinoCollect("slots")
        end
        return (C.slots.won - p0) / (C.slots.wagered - w0), hits / n
      end
    ''')
    # death roll
    N = 20000
    wins, paid = ev("{_dr(%d, 100)}" % N).values()
    sd = (0.25 / N) ** 0.5
    ck(abs(wins / N - 0.55) < 4 * sd, "death roll: you win about 55%% (%.4f)" % (wins / N))
    ck(paid == wins * 210, "death roll: a win pays 2.1x")
    # rock paper scissors: play through RPSSoloPlay, counting from the stats
    ex("C.rps.played, C.rps.wagered, C.rps.won = 0, 0, 0")
    ex('''
      local signs = { "rock", "paper", "scissors" }
      _rw, _rn = 0, 0
      for i = 1, 20000 do
        T.db.coins = 1e9
        local bet = 100
        while true do
          assert(T:RPSSoloPlay(signs[(i % 3) + 1], bet, 1))
          bet = nil
          local g = T:RPSSolo()
          if g and g.over then _rn = _rn + 1; if g.result == "win" then _rw = _rw + 1 end; break end
        end
        T:CasinoCollect("rps")
      end
    ''')
    rw, rn = ev("_rw"), ev("_rn")
    ck(rn == 20000 and abs(rw / rn - 0.55) < 4 * (0.25 / rn) ** 0.5, "rock paper scissors: you win about 55%% (%s of %s)" % (rw, rn))
    ck(ev("C.rps.won") == rw * 210, "rock paper scissors: a win pays 2.1x (%s)" % ev("C.rps.won"))
    # slots: lucky odds pay 10% more; Lucky Respin (bought) spins a losing spin again 15% of the time
    rtp0, hit0 = ev("{_slots(40000, 10)}").values()
    # (1.9.2) 108.35% back exactly, a line on 38.0% of spins (was 106.7% and 29.1%)
    ck(1.0 < rtp0 < 1.16 and 0.37 < hit0 < 0.39, "slots on lucky odds without the upgrade: wins pay 10%% more (%.4f, hits %.4f)" % (rtp0, hit0))
    ex("T.db.coins = 99999")
    ck(not ev("(T:BuySlotsRespin())") and not ev("T:HasSlotsRespin()"), "Lucky Respin needs 100,000 TapCoins")
    ex("T.db.coins = 100000")
    ck(ev("(T:BuySlotsRespin())") and ev("T:HasSlotsRespin()") and ev("T.db.coins") == 0, "Lucky Respin bought for 100,000")
    ck(not ev("(T:BuySlotsRespin())"), "bought once")
    rtp, hit = ev("{_slots(40000, 10)}").values()
    ck(1.08 < rtp < 1.25, "slots with Lucky Respin: about 118%% back (%.4f)" % rtp)
    # (1.9.2) 38.0% + 62.0% x 15% x 38.0% = 41.5% of spins pay
    ck(0.405 < hit < 0.425, "slots with Lucky Respin: a line pays more often (%.4f, 38%% without)" % hit)
    # blackjack: cards are (suit - 1) * 13 + rank; deal order: player, dealer, player, dealer
    def deal(cards, bet=100):
        ex("T:CasinoCollect(); T.db.coins = 10000; C.bj = nil; C.shoe = nil")
        return ev("T:BJDeal(%d, { %s })" % (bet, ", ".join(map(str, cards))))
    st = deal([1, 9, 13, 7])
    ck(st.natural == "player" and st.pay == 300, "blackjack pays 2 to 1 (300 back on 100): %s" % st.pay)
    st = deal([10, 10 + 13, 8, 8 + 13])
    ex("T:BJStand()")
    ck(st.hands[1].result == "win" and st.pay == 200 and "tie goes to you" in st.text, "18 against 18: the tie goes to you: " + st.text)
    st = deal([1, 1 + 13, 13, 12])
    ck(st.natural == "both" and st.pay == 200, "both blackjack: yours (%s)" % st.pay)
    # (1.9.0) the cap: lucky play a day, for real (1.9.1: 2,500, was 1,000). Only the part of a bet that fits
    # under what is left plays at lucky odds, and the lucky parts staked in a day add up to at most the cap, win or lose
    ck(ev("_realCap") == 2500, "lucky play is 2,500 a day (1.9.1): %s" % ev("_realCap"))
    ex("T.CASINO_LUCKY_CAP = _realCap; C.luck = nil")
    ck(ev("T:CasinoLucky()") and ev("T:CasinoLuckyLeft()") == 2500, "a new day: 2,500 of lucky play")
    ck("Lucky play left today: " + ev("T.Commas(2500)") in ev("T:CasinoStatsLine()"), "the stats line says how much lucky play is left: " + ev("T:CasinoStatsLine()"))
    ck(ev("T:CasinoLuckyPart(250000)") == 2500 and ev("T:CasinoLuckyPart(400)") == 400, "the lucky part of a bet: what fits under what is left")
    # a 250,000 death roll: 2,500 of it on lucky odds, the rest on house odds
    ex("T.db.coins = 1e7; assert(T:DeathRollSoloStart(250000, 1000))")
    ck(ev("T:DeathRollSolo().luck") == 2500 and ev("T:DeathRollSolo().lucky"), "a 250,000 death roll plays 2,500 at lucky odds")
    ck(ev("T:CasinoLuckyLeft()") == 0 and ev("T:CasinoLuckyPart(500)") == 0, "while it plays, its lucky part is used")
    ex("while true do local cur, running = T:DeathRollSolo(); if not running then break end; if cur.turn == 'me' then T:DeathRollSoloRoll() else _clock = _clock + 2; T.DR.Tick() end end")
    won = ev("T:DeathRollSolo().loser") == "house"
    if won:
        ck(ev("T:DeathRollSolo().paid") == 5250 + 480150, "a win pays 2.1x on the lucky 2,500 and 1.94x on the rest: %s" % ev("T:DeathRollSolo().paid"))
    else:
        ck(ev("T:DeathRollSolo().paid") == 0, "a loss pays nothing")
    ck(ev("T:CasinoLuckyLeft()") == 0 and ev("T:CasinoLuckyPart(250000)") == 0, "won or lost, the lucky 2,500 is used up (%s)" % ev("T:CasinoLuckyLeft()"))
    ck("back tomorrow" in ev("T:CasinoStatsLine()"), "the stats line says lucky play is back tomorrow")
    ck("used up" in ev("T:CasinoLuckyText()") and "used up" in ev("T:CasinoLuckyShortText()"), "the lines say it is used up: " + ev("T:CasinoLuckyText()"))
    # a day that is behind gets no more lucky play: 300 death rolls of 100 a day, losses and all, stake only
    # 2,500 on lucky odds in all, and 300 days of big bets never win much more than that on lucky odds
    ex("C.luck = nil")
    ex("""
      _lucky, _games = 0, 0
      for i = 1, 300 do
        T.db.coins = 1e9
        assert(T:DeathRollSoloStart(100, 1000))
        _lucky = _lucky + (T:DeathRollSolo().luck or 0)
        while true do local cur, running = T:DeathRollSolo(); if not running then break end; if cur.turn == 'me' then T:DeathRollSoloRoll() else _clock = _clock + 2; T.DR.Tick() end end
      end
    """)
    ck(ev("_lucky") == 2500, "300 death rolls of 100 in a day: 2,500 of them on lucky odds in all, however many were lost (%s)" % ev("_lucky"))
    ex("""
      _maxNet, _bonus = -1e18, 0
      for d = 1, 300 do
        C.luck = nil
        for i = 1, 5 do
          T.db.coins = 1e9
          assert(T:DeathRollSoloStart(100000, 1000))
          while true do local cur, running = T:DeathRollSolo(); if not running then break end; if cur.turn == 'me' then T:DeathRollSoloRoll() else _clock = _clock + 2; T.DR.Tick() end end
        end
        if C.luck.net > _maxNet then _maxNet = C.luck.net end
        _bonus = _bonus + C.luck.net
      end
    """)
    ck(ev("_maxNet") <= 2750, "a day of big death rolls: lucky odds never win more than 2,750 (%s)" % ev("_maxNet"))
    # a 100,000 bet's lucky 2,500 is 2.5% of it, so its lucky roll is rare and it wins about half the time:
    # worth about 2,500 x (0.5 x 2.1 - 1) = +130 a day on average (4 standard deviations: about 600)
    ck(-500 < ev("_bonus") / 300 < 800, "lucky play is worth a few hundred a day on average (%.0f)" % (ev("_bonus") / 300))

    # blackjack: a 1,000 bet with 300 of lucky play left
    def deal_left(left, cards, bet=1000):
        ex("T:CasinoCollect(); T.db.coins = 100000; C.bj = nil; C.shoe = nil; C.luck = nil; T:CasinoLuck().used = %d" % (2500 - left))
        return ev("T:BJDeal(%d, { %s })" % (bet, ", ".join(map(str, cards))))
    st = deal_left(300, [1, 9, 13, 7])
    ck(st.natural == "player" and st.pay == 300 * 3 + 700 + 1050, "blackjack: 2 to 1 on the lucky 300, 3 to 2 on the other 700 (%s)" % st.pay)
    ck(ev("T:CasinoLuckyLeft()") == 0, "and the lucky part is used up")
    st = deal_left(300, [10, 10 + 13, 8, 8 + 13])
    ex("T:BJStand()")
    ck(st.pay == 1300 and "tie goes to you" in st.text, "18 against 18: the tie goes to you on the lucky 300, a push on the rest (%s): %s" % (st.pay, st.text))
    st = deal_left(0, [1, 9, 13, 7])
    ck(st.pay == 2500, "no lucky play left: blackjack pays 3 to 2 (%s)" % st.pay)
    # a double's stake has its own lucky part (what is left of lucky play then)
    st = deal_left(1000, [6, 10, 5, 9], 400)
    ck(ev("C.bj.hands[1].luck") == 400 and ev("T:CasinoLuckyLeft()") == 600, "dealt 400 on lucky odds")
    ex("T:BJDouble()")
    ck(ev("C.bj.hands[1].luck") == 800 and ev("C.bj.hands[1].bet") == 800, "doubled: 800, all of it lucky")

    # slots: a 1,000 spin with 500 left: two cats pay 6x on the house half and 6.6x on the lucky half (1.9.2: 6x, was 5x)
    ex("T:CasinoCollect(); T.db.coins = 100000; C.luck = nil; T:CasinoLuck().used = T.CASINO_LUCKY_CAP - 500")
    r = ev("T:SlotsSpin(1000, { 13, 10, 2 })")
    ck(r.mult == 6 and r.kind == "twocats" and r.win == 3000 + 3300 and r.luckyPart == 500, "slots: 6x on the house 500 and 6.6x on the lucky 500 (%s)" % r.win)
    ex("T:CasinoCollect()")
    ck(ev("T:CasinoLuckyLeft()") == 0, "the lucky 500 is used up")
    # Lucky Respin only within lucky play: none on house odds, about half the chance on a half-lucky bet
    ex("""
      _resp, _loss = 0, 0
      for i = 1, 20000 do
        T.db.coins = 1e6
        T:CasinoLuck().used = T.CASINO_LUCKY_CAP - 5   -- 5 of lucky play left: a bet of 10 is half lucky
        local r = T:SlotsSpin(10)
        if r.respun then _resp = _resp + 1 end
        if r.respun or r.mult == 0 then _loss = _loss + 1 end
        T:CasinoCollect("slots")
      end
      _hresp = 0
      for i = 1, 5000 do
        T.db.coins = 1e6
        T:CasinoLuck().used = 1e9
        if T:SlotsSpin(10).respun then _hresp = _hresp + 1 end
        T:CasinoCollect("slots")
      end
    """)
    rate = ev("_resp") / max(1, ev("_loss"))
    ck(0.055 < rate < 0.095, "a half-lucky spin respins about 7.5%% of its losing spins (%.4f)" % rate)
    ck(ev("_hresp") == 0, "house odds: Lucky Respin never spins")

    # rock paper scissors: the same rule
    ex("C.luck = nil; T.db.coins = 1e7; assert(T:RPSSoloPlay('rock', 250000, 1))")
    g_luck = ev("(function() local g = T:RPSSolo(); return g.luck end)()")
    ck(g_luck == 2500, "rock paper scissors: 2,500 of a 250,000 bet on lucky odds (%s)" % g_luck)
    ex("while true do local g = T:RPSSolo(); if not g or g.over then break end; T:RPSSoloPlay('rock') end; T:CasinoCollect('rps')")

    # the day is the server's: the computer's clock doesn't bring lucky odds back, the server's next day does
    ex("""
      _realGST, _realTime = GetServerTime, time
      _srv = 2000000000
      GetServerTime = function() return _srv end
      C.luck = nil
      T:CasinoLuck().used = T.CASINO_LUCKY_CAP
    """)
    ck(ev("T:CasinoLuckyLeft()") == 0, "used up today")
    for s in (86400, -86400, 7 * 86400, 0):
        ex("time = function(t) if t then return _realTime(t) end return _srv + %d end" % s)
        ck(ev("T:CasinoLuckyLeft()") == 0, "a computer clock moved %d days doesn't bring lucky odds back" % (s // 86400))
    ex("_srv = _srv + 86400; time = _realTime")
    ck(ev("T:CasinoLuckyLeft()") == 2500, "the server's next day does")
    ex("C.luck.day = '2026-12-12'")
    ck(ev("T:CasinoLuckyLeft()") == 2500, "a day saved before 1.9.0 reads as an earlier day")
    ex("GetServerTime = _realGST")
    # a saved game whose luck is junk (a table, a word) still plays on, at house odds
    ok = ev("""(function()
      C.luck = nil; T.db.coins = 1e7
      assert(T:DeathRollSoloStart(1000, 1000)); T:DeathRollSolo().luck = {}
      local ok = pcall(function()
        while true do local cur, running = T:DeathRollSolo(); if not running then break end; if cur.turn == 'me' then T:DeathRollSoloRoll() else _clock = _clock + 2; T.DR.Tick() end end
      end)
      if not ok then return false end
      assert(T:RPSSoloPlay('rock', 1000, 5)); local g = T:RPSSolo(); if g and not g.over then g.luck = "lots" end
      return pcall(function()
        while true do local g = T:RPSSolo(); if not g or g.over then break end; T:RPSSoloPlay('rock') end
        T:CasinoCollect('rps')
      end)
    end)()""")
    ck(ok, "a saved death roll or rock paper scissors game with junk luck plays on")
    # duels with friends are not house games: they don't count
    ex("C.luck = nil; T.db.coins = 1000; T:CasinoSettleDuel(500, 'Friend', 500, 'deathroll')")
    ck(ev("T:CasinoLuckyLeft()") == 2500, "a duel win doesn't count toward the cap")
    # every text that says how lucky odds work
    for e in ("T:CasinoLuckyText()", "T:CasinoLuckyShortText()", "T:CasinoStatsLine()", "T:CasinoLuckyPayClause()"):
        t = ev(e)
        ck("!" not in t and "—" not in t and "test mode" not in t.lower(), "plain text: " + t)
    ex("C.luck = nil")
    ck(ev("T.Commas(2500)") in ev("T:CasinoLuckyText()"), "the lucky odds line names the 2,500 a day: " + ev("T:CasinoLuckyText()"))
    # (1.9.1) the pays the death roll and rock paper scissors state, worked out from the pays themselves
    ck(ev("T:CasinoHousePayText()") == "1.94" and ev("T:CasinoLuckyPayClause()") == " (2.1 times on the part of it that plays at lucky odds)",
       "1.94 times, 2.1 on the lucky part: %r %r" % (ev("T:CasinoHousePayText()"), ev("T:CasinoLuckyPayClause()")))
    ck(len(ev("T:CasinoLuckyShortText()")) <= 110, "the scenes' line is short: " + ev("T:CasinoLuckyShortText()"))
    # the day's lucky play in slots: 2,500 of spins, then house odds, also after a run of losses
    ex("""
      C.luck = nil; _sl = 0
      for i = 1, 400 do T.db.coins = 1e9; local r = T:SlotsSpin(100); _sl = _sl + r.luckyPart; T:CasinoCollect("slots") end
    """)
    ck(ev("_sl") == 2500, "400 spins of 100 in a day: 2,500 of them on lucky odds in all (%s)" % ev("_sl"))
    if fails:
        raise AssertionError("lucky odds: " + "; ".join(fails))
    print("lucky odds section (death roll and rock paper scissors 55%% won at 2.1x, slots with Lucky Respin %.1f%% back (bought for 100,000, lucky odds only), "
          "blackjack ties go to you and pays 2 to 1; 2,500 of lucky play a day, win or lose: only the part of a bet that fits, in death roll, rock paper scissors, "
          "slots and blackjack, respins only within it, the server's day; duels don't count): all checks passed" % (rtp * 100))
