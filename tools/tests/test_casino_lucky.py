# 1.7.12 Lucky odds: games against the house lean toward the player. (1.9.0) Lucky play is 1,000 a day for
# real: only the part of a bet that fits under what is left today plays at lucky odds, the rest at house
# odds; the day is the server's.
#   Death roll: about 55% of games won (a lucky roll is the higher of two), a win pays 2.1x.
#   Rock paper scissors: ties a third of the time, 55% of the rest won, a win pays 2.1x.
#   Slots: a spin that pays nothing spins again 15% of the time, and wins pay 10% more.
#   Blackjack: a tie goes to the player, and a blackjack pays 2 to 1.
# Duels with friends are untouched (no house).
def check(seed, load_addon):
    lua = load_addon()
    lua.execute("TapCatForever.CASINO_LUCKY_CAP = 1e18; T = TapCatForever; C = T:CasinoData()")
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
    ck(1.0 < rtp0 < 1.16 and 0.28 < hit0 < 0.30, "slots on lucky odds without the upgrade: wins pay 10%% more (%.4f, hits %.4f)" % (rtp0, hit0))
    ex("T.db.coins = 99999")
    ck(not ev("(T:BuySlotsRespin())") and not ev("T:HasSlotsRespin()"), "Lucky Respin needs 100,000 TapCoins")
    ex("T.db.coins = 100000")
    ck(ev("(T:BuySlotsRespin())") and ev("T:HasSlotsRespin()") and ev("T.db.coins") == 0, "Lucky Respin bought for 100,000")
    ck(not ev("(T:BuySlotsRespin())"), "bought once")
    rtp, hit = ev("{_slots(40000, 10)}").values()
    ck(1.08 < rtp < 1.25, "slots with Lucky Respin: about 116%% back (%.4f)" % rtp)
    ck(0.31 < hit < 0.335, "slots with Lucky Respin: a line pays more often (%.4f, 29%% without)" % hit)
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
    # (1.9.0) the cap: 1,000 of lucky play a day, for real. Only the part of a bet that fits under what is left
    # plays at lucky odds; a lucky part in play counts in full until its game ends; a lucky part that loses gives
    # its stake back to lucky play (never above the 1,000), one that wins uses up what it won
    ex("T.CASINO_LUCKY_CAP = 1000; C.luck = nil")
    ck(ev("T:CasinoLucky()") and ev("T:CasinoLuckyLeft()") == 1000, "a new day: 1,000 of lucky play")
    ck("Lucky play left today: " + ev("T.Commas(1000)") in ev("T:CasinoStatsLine()"), "the stats line says how much lucky play is left: " + ev("T:CasinoStatsLine()"))
    ck(ev("T:CasinoLuckyPart(250000)") == 1000 and ev("T:CasinoLuckyPart(400)") == 400, "the lucky part of a bet: what fits under what is left")
    # a 250,000 death roll: 1,000 of it on lucky odds, the rest on house odds
    ex("T.db.coins = 1e7; assert(T:DeathRollSoloStart(250000, 1000))")
    ck(ev("T:DeathRollSolo().luck") == 1000 and ev("T:DeathRollSolo().lucky"), "a 250,000 death roll plays 1,000 at lucky odds")
    ck(ev("T:CasinoLuckyLeft()") == 0 and ev("T:CasinoLuckyPart(500)") == 0, "while it plays, its lucky part is used")
    ex("while true do local cur, running = T:DeathRollSolo(); if not running then break end; if cur.turn == 'me' then T:DeathRollSoloRoll() else _clock = _clock + 2; T.DR.Tick() end end")
    won = ev("T:DeathRollSolo().loser") == "house"
    if won:
        ck(ev("T:DeathRollSolo().paid") == 2100 + 473100, "a win pays 2.1x on the lucky 1,000 and 1.9x on the rest: %s" % ev("T:DeathRollSolo().paid"))
        ck(ev("T:CasinoLuckyLeft()") == 0, "the lucky part won 1,100: lucky odds are used up")
        ck("back tomorrow" in ev("T:CasinoStatsLine()"), "the stats line says lucky play is back tomorrow")
    else:
        ck(ev("T:DeathRollSolo().paid") == 0, "a loss pays nothing")
        ck(ev("T:CasinoLuckyLeft()") == 1000, "the lucky part lost 1,000: lucky play is back to 1,000, never more (%s)" % ev("T:CasinoLuckyLeft()"))
        ck(ev("T:CasinoLuckyPart(250000)") == 1000, "after a loss the lucky part of a big bet is still 1,000")
    # a day far behind on lucky play still has 1,000 of it, never more
    ex("C.luck = nil; T:CasinoLuck().net = -50000")
    ck(ev("T:CasinoLuckyLeft()") == 1000 and ev("T:CasinoLuckyPart(250000)") == 1000, "50,000 behind: still 1,000 of lucky play (%s)" % ev("T:CasinoLuckyLeft()"))
    # while all of it is in a game that is still going, the line says so
    ex("C.luck = nil; T:CasinoLuck().inplay = 1000")
    ck(ev("T:CasinoLuckyLeft()") == 0 and "still going" in ev("T:CasinoLuckyText()"), "all lucky play in a game: " + ev("T:CasinoLuckyText()"))
    # whatever happens, the lucky part never wins much more than the cap: 300 rounds of big bets, also after
    # a long run of losses (a day that is behind never gets more than 1,000 of lucky play)
    ex("C.luck = nil")
    ex("""
      _maxNet = 0
      for i = 1, 300 do
        T.db.coins = 1e9
        assert(T:DeathRollSoloStart(100000, 1000))
        while true do local cur, running = T:DeathRollSolo(); if not running then break end; if cur.turn == 'me' then T:DeathRollSoloRoll() else _clock = _clock + 2; T.DR.Tick() end end
        if C.luck.net > _maxNet then _maxNet = C.luck.net end
      end
    """)
    ck(ev("_maxNet") <= 1000 + 100, "300 death rolls of 100,000: lucky odds never won more than 1,100 in a day (%s)" % ev("_maxNet"))

    # blackjack: a 1,000 bet with 300 of lucky play left
    def deal_left(left, cards, bet=1000):
        ex("T:CasinoCollect(); T.db.coins = 100000; C.bj = nil; C.shoe = nil; C.luck = nil; T:CasinoLuck().net = %d" % (1000 - left))
        return ev("T:BJDeal(%d, { %s })" % (bet, ", ".join(map(str, cards))))
    st = deal_left(300, [1, 9, 13, 7])
    ck(st.natural == "player" and st.pay == 300 * 3 + 700 + 1050, "blackjack: 2 to 1 on the lucky 300, 3 to 2 on the other 700 (%s)" % st.pay)
    ck(ev("T:CasinoLuckyLeft()") == 0, "and the lucky part's win is used up")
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

    # slots: a 1,000 spin with 500 left: two cats pay 5x on the house half and 5.5x on the lucky half
    ex("T:CasinoCollect(); T.db.coins = 100000; C.luck = nil; T:CasinoLuck().net = 500")
    r = ev("T:SlotsSpin(1000, { 1, 5, 1 })")
    ck(r.mult == 5 and r.win == 2500 + 2750 and r.luckyPart == 500, "slots: 5x on the house 500 and 5.5x on the lucky 500 (%s)" % r.win)
    ex("T:CasinoCollect()")
    ck(ev("T:CasinoLuckyLeft()") == 0, "the lucky 500 won 2,250: used up")
    # Lucky Respin only within lucky play: none on house odds, about half the chance on a half-lucky bet
    ex("""
      _resp, _loss = 0, 0
      for i = 1, 20000 do
        T.db.coins = 1e6
        T:CasinoLuck().net = 1000 - 5          -- 5 of lucky play left: a bet of 10 is half lucky
        local r = T:SlotsSpin(10)
        if r.respun then _resp = _resp + 1 end
        if r.respun or r.mult == 0 then _loss = _loss + 1 end
        T:CasinoCollect("slots")
      end
      _hresp = 0
      for i = 1, 5000 do
        T.db.coins = 1e6
        T:CasinoLuck().net = 1e9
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
    ck(g_luck == 1000, "rock paper scissors: 1,000 of a 250,000 bet on lucky odds (%s)" % g_luck)
    ex("while true do local g = T:RPSSolo(); if not g or g.over then break end; T:RPSSoloPlay('rock') end; T:CasinoCollect('rps')")

    # the day is the server's: the computer's clock doesn't bring lucky odds back, the server's next day does
    ex("""
      _realGST, _realTime = GetServerTime, time
      _srv = 2000000000
      GetServerTime = function() return _srv end
      C.luck = nil
      T:CasinoLuck().net = 1000
    """)
    ck(ev("T:CasinoLuckyLeft()") == 0, "used up today")
    for s in (86400, -86400, 7 * 86400, 0):
        ex("time = function(t) if t then return _realTime(t) end return _srv + %d end" % s)
        ck(ev("T:CasinoLuckyLeft()") == 0, "a computer clock moved %d days doesn't bring lucky odds back" % (s // 86400))
    ex("_srv = _srv + 86400; time = _realTime")
    ck(ev("T:CasinoLuckyLeft()") == 1000, "the server's next day does")
    ex("C.luck.day = '2026-12-12'")
    ck(ev("T:CasinoLuckyLeft()") == 1000, "a day saved before 1.9.0 reads as an earlier day")
    ex("GetServerTime = _realGST")
    # duels with friends are not house games: they don't count
    ex("C.luck = nil; T.db.coins = 1000; T:CasinoSettleDuel(500, 'Friend', 500, 'deathroll')")
    ck(ev("T:CasinoLuckyLeft()") == 1000, "a duel win doesn't count toward the cap")
    # every text that says how lucky odds work
    for e in ("T:CasinoLuckyText()", "T:CasinoStatsLine()", "T:CasinoLuckyPayClause()"):
        t = ev(e)
        ck("!" not in t and "—" not in t and "test mode" not in t.lower(), "plain text: " + t)
    ex("C.luck = nil")
    ck(ev("T.Commas(1000)") in ev("T:CasinoLuckyText()"), "the lucky odds line names the 1,000 a day: " + ev("T:CasinoLuckyText()"))
    if fails:
        raise AssertionError("lucky odds: " + "; ".join(fails))
    print("lucky odds section (death roll and rock paper scissors 55%% won at 2.1x, slots with Lucky Respin %.1f%% back (bought for 100,000, lucky odds only), "
          "blackjack ties go to you and pays 2 to 1; 1,000 of lucky play a day: only the part of a bet that fits, in death roll, rock paper scissors, "
          "slots and blackjack, respins only within it, the server's day; duels don't count): all checks passed" % (rtp * 100))
