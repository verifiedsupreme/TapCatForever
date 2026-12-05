# 1.7.12 Lucky odds: games against the house lean toward the player until they are 50,000 TapCoins
# ahead of the house that day, then the usual house odds until the next day.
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
    # the cap: 50,000 ahead of the house today, then house odds until tomorrow
    ex("T.CASINO_LUCKY_CAP = 50000; C.luck = nil")
    ck(ev("T:CasinoLucky()") and ev("T:CasinoLuckyLeft()") == 50000, "a new day: lucky odds")
    ck("Lucky odds: " in ev("T:CasinoStatsLine()") and "left today" in ev("T:CasinoStatsLine()"), "the stats line says so")
    ex("T.db.coins = 1e6; T:CasinoBet(100, 'slots'); T:CasinoPay(50200, 'slots', 100)")
    ck(not ev("T:CasinoLucky()") and ev("T:CasinoLuckyLeft()") == 0, "50,000 ahead: house odds")
    ck("back tomorrow" in ev("T:CasinoStatsLine()"), "the stats line says lucky odds are back tomorrow")
    st = deal([1, 9, 13, 7])
    ck(st.pay == 250, "house odds: blackjack pays 3 to 2 again (%s)" % st.pay)
    # keep the day's net far past the cap while measuring: losing back under it brings lucky odds back,
    # and a run that dipped under it mixed lucky spins into the house-odds rate (a flaky 0.303 hit rate)
    ex("C.slots.wagered, C.slots.won = 0, 0; C.luck.net = 1e12")
    rtpH, hitH = ev("{_slots(30000, 10)}").values()
    ck(0.28 < hitH < 0.302 and ev("(T:SlotsExactRTP())") < 1, "house odds: Lucky Respin is off, lines pay as often as without it (%.4f, hits %.4f)" % (rtpH, hitH))
    ex("C.luck.net = 50000")
    ex("T.db.coins = 1e6; assert(T:DeathRollSoloStart(100, 1000))")
    ck(not ev("T:DeathRollSolo().lucky"), "house odds: the death roll isn't lucky")
    ex("while true do local cur, running = T:DeathRollSolo(); if not running then break end; if cur.turn == 'me' then T:DeathRollSoloRoll() else _clock = _clock + 2; T.DR.Tick() end end")
    ex("C.luck.day = 'yesterday'")
    ck(ev("T:CasinoLucky()") and ev("T:CasinoLuckyLeft()") == 50000, "the next day: lucky odds again")
    # duels with friends are not house games: they don't count
    ex("C.luck = nil; T.db.coins = 1000; T:CasinoSettleDuel(500, 'Friend', 500, 'deathroll')")
    ck(ev("T:CasinoLuckyLeft()") == 50000, "a duel win doesn't count toward the cap")
    if fails:
        raise AssertionError("lucky odds: " + "; ".join(fails))
    print("lucky odds section (death roll and rock paper scissors 55%% won at 2.1x, slots with Lucky Respin %.1f%% back (bought for 100,000, lucky odds only), "
          "blackjack ties go to you and pays 2 to 1, 50,000 a day then house odds, a new day, duels don't count): all checks passed" % (rtp * 100))
