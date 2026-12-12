# The Casino keeps a round's result to itself until the game shows it (Casino.lua TCF:CasinoVeil): while the
# reels spin, the dealer's cards come out or the last roll lands, the stats line under the game tabs
# (Played, Total bet, Paid back, Net, Biggest win, lucky play left) and the TapCoins in the header show what
# they showed before the round (the bet taken off the TapCoins is fine), and both show the result together
# with the game. Closing the window or changing game mid-round brings the page up to date, and a /reload
# mid-spin neither loses nor doubles a TapCoin.
# Run on its own:  python3 tools/tests/test_casino_reveal.py [seed]
import os, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")

HELPERS = r'''
T = TapCatForever; C = T:CasinoData()
if not T.window then T:CreateWindow() end
T.window:Show(); T.window:SelectTab(T.window.TAB_CASINO)
cv = T.casinoView
-- what the page shows right now: the stats line and the header's TapCoins (both refreshed first, as
-- the window's own refresh would at any moment)
function _shown()
  cv:Refresh(true); T.window:RefreshLight()
  return cv.stats:GetText(), T.window.parts.coins:GetText(), T:ShownCoins()
end
function _hdr(n) return (n < 1e6 and T.UI.coinStr(n, 18)) or ("|T" .. T.ART_PATH .. "ui_coin:18:18|t " .. T.FormatBig(n)) end
-- slots: the next spin from the lever lands on these stops
_spinStops = nil
local spin = T.SlotsSpin
function T:SlotsSpin(bet, stops) return spin(self, bet, stops or _spinStops) end
-- let what came before settle (an achievement earned pays its TapCoins on the next refresh), then set
-- the TapCoins for a round
function _fresh(coins) for i = 1, 12 do _update(0.25) end; T.db.coins = coins; T:CasinoCollect() end
'''


def check(seed, load_addon):
    fails = []

    def ck(c, m):
        if not c:
            fails.append(m)

    lua = load_addon()
    ex, ev = lua.execute, lua.eval
    ex("math.randomseed(%d)" % seed)
    ex(HELPERS)
    ex("_fresh(5000)")
    ck(ev("cv ~= nil") and ev("T.CasinoWatching ~= nil"), "the Casino page is built")

    # ---------------------------------------------------------------- slots: a win and a loss
    for name, stops in (("three cats", "{ 1, 5, 4 }"), ("no win", "{ 2, 2, 1 }")):
        r = ex('''
          _fresh(5000); C.bet = 100
          cv:SetView("slots"); for i = 1, 3 do _update(0.05) end
          local stats0, hdr0 = _shown()
          _spinStops = %s
          cv.slots:Spin()
          local res = C.slotsLast
          local out = { stats0 = stats0, win = res.win, frames = 0, bad = {} }
          while cv.slots.spinning do
            local s, h, c = _shown()
            if s ~= stats0 then out.bad[#out.bad + 1] = "stats line moved: " .. s end
            if h ~= _hdr(4900) or c ~= 4900 then out.bad[#out.bad + 1] = "header: " .. tostring(h) end
            _update(0.05); out.frames = out.frames + 1
            assert(out.frames < 200)
          end
          local s, h, c = _shown()
          out.after, out.hdr, out.coins, out.real = s, h, c, T.db.coins
          out.hdrWant = _hdr(4900 + res.win)
          out.veiled = next(T.casinoVeils) ~= nil
          out.result = cv.slots.result:GetText()
          _spinStops = nil
          return out''' % stops)
        win = r.win
        bad = list(r.bad.values())
        ck(r.frames >= 10, "slots %s: the reels spin a while (%d frames)" % (name, r.frames))
        ck(not bad, "slots %s: the stats line and the header wait for the reels: %r" % (name, bad[:3]))
        ck(r.after != r.stats0 and not r.veiled, "slots %s: the stats line shows the spin once the reels stop: %r" % (name, r.after))
        ck(r.coins == 4900 + win and r.real == 4900 + win and r.hdr == r.hdrWant, "slots %s: the header shows %d after the spin (%r)" % (name, 4900 + win, r.hdr))
        if win > 0:
            ck("Three cats" in (r.result or ""), "slots: the result line")
            ck("Biggest win" in r.after and ev("T.Commas(%d)" % (win - 100)) in r.after, "slots: the win shows in the stats line: %r" % r.after)
        else:
            ck("No win" in (r.result or ""), "slots: the no-win line")

    # closing the window mid-spin: up to date at once, nothing veiled
    r = ex('''
      _fresh(5000); C.bet = 100; _spinStops = { 1, 5, 4 }
      cv.slots:Spin(); _spinStops = nil
      local w = C.slotsLast.win
      _update(0.1)
      local veiled = T:CasinoVeiled("slots")
      T.window:Hide(); cv:GetScript("OnHide")(cv)
      local out = { veiledBefore = veiled, veiled = next(T.casinoVeils) ~= nil, coins = T.db.coins, shown = T:ShownCoins(), want = 4900 + w }
      T.window:Show(); T.window:SelectTab(T.window.TAB_CASINO); cv:SetView("slots")
      out.stats = (_shown())
      return out''')
    ck(r.veiledBefore, "slots: a spin on screen is veiled")
    ck(not r.veiled and r.coins == r.want and r.shown == r.want, "slots: closing mid-spin pays and shows it (%r)" % dict(r))
    # changing game mid-spin: the spin lands and the page is up to date
    r = ex('''
      _fresh(5000); C.bet = 100; _spinStops = { 1, 5, 4 }
      cv:SetView("slots"); cv.slots:Spin(); _spinStops = nil
      _update(0.1)
      cv:SetView("blackjack")
      return { veiled = next(T.casinoVeils) ~= nil, shown = T:ShownCoins(), coins = T.db.coins }''')
    ck(not r.veiled and r.shown == r.coins, "slots: changing game mid-spin brings the page up to date")
    # a round played while the Casino isn't on screen is never veiled
    r = ex('''
      _fresh(5000); T.window:SelectTab(1)
      local res = T:SlotsSpin(100, { 1, 5, 4 })
      local out = { veiled = T:CasinoVeiled("slots") }
      T:CasinoCollect("slots")
      T.window:SelectTab(T.window.TAB_CASINO); cv:SetView("slots")
      return out''')
    ck(not r.veiled, "slots: no veil while the Casino is not on screen")

    # a /reload mid-spin: the win is paid once, at login
    r = ex('''
      _fresh(5000); C.bet = 100; cv:SetView("slots")
      _spinStops = { 1, 5, 4 }; cv.slots:Spin(); _spinStops = nil
      _update(0.2)
      return { win = C.slotsLast.win, coins = T.db.coins, won = C.slots.won }''')
    win, won0 = r.win, r.won
    lua2 = load_addon(login=False)
    ser = ex(r'''
      local function ser(v)
        local t = type(v)
        if t == "number" then return string.format("%.17g", v) elseif t == "boolean" then return tostring(v)
        elseif t == "string" then return string.format("%q", v) elseif t ~= "table" then return "nil" end
        local out = {}
        for k, x in pairs(v) do if type(x) ~= "function" then out[#out + 1] = "[" .. ser(k) .. "]=" .. ser(x) end end
        return "{" .. table.concat(out, ",") .. "}"
      end
      local mt = getmetatable(TapCatForeverDB); setmetatable(TapCatForeverDB, nil)
      local s = ser(TapCatForeverDB)
      setmetatable(TapCatForeverDB, mt)
      return s''')
    lua2.execute("TapCatForeverDB = " + ser)
    lua2.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    lua2.execute(HELPERS)
    lua2.execute("for i = 1, 40 do _update(0.05) end; cv:SetView('slots'); for i = 1, 40 do _update(0.05) end")
    ck(lua2.eval("T.db.coins") == 4900 + win and lua2.eval("T:ShownCoins()") == 4900 + win,
       "slots: a /reload mid-spin pays the win once (%s, want %s)" % (lua2.eval("T.db.coins"), 4900 + win))
    ck(lua2.eval("C.slots.won") == won0 + win and lua2.eval("next(C.pending)") is None, "slots: the reload's stats count the win once")
    # and the game that kept running lands without paying it again
    ex("for i = 1, 80 do _update(0.05) end")
    ck(ev("T.db.coins") == 4900 + win, "slots: the spin itself pays once")

    # ---------------------------------------------------------------- blackjack: one hand, the dealer draws
    # you 10 and king (20), the dealer 9 and 7 (16) draws a 2 (18): you win 100
    r = ex('''
      _fresh(5000); C.bj = nil; C.bet = 100
      cv:SetView("blackjack"); for i = 1, 3 do _update(0.05) end
      local B = cv.bj
      local stats0 = _shown()
      local out = { bad = {}, frames = 0, stats0 = stats0 }
      local function watch(n)
        for i = 1, n do
          local s, h, c = _shown()
          if B.resultShown then return true end
          if s ~= stats0 then out.bad[#out.bad + 1] = "stats line moved: " .. s end
          if h ~= _hdr(4900) or c ~= 4900 then out.bad[#out.bad + 1] = "header: " .. tostring(h) end
          _update(0.05); out.frames = out.frames + 1
        end
      end
      T.bjTestStack = { 10, 9, 13, 7 }
      B:Deal(); T.bjTestStack = nil
      watch(40)                         -- the deal, then the hand waits for you
      out.inPlay = T:BJInPlay()
      T.bjTestStack = { 2 }
      B:Action("stand"); T.bjTestStack = nil
      out.dealer = #T:BJState().dealer
      out.paidEarly = T.db.coins ~= 4900
      watch(120)
      local s, h, c = _shown()
      out.after, out.hdr, out.coins = s, h, c
      out.hdrWant = _hdr(5100)
      out.text, out.result = T:BJState().text, B.result:GetText()
      out.veiled = next(T.casinoVeils) ~= nil
      return out''')
    bad = list(r.bad.values())
    ck(r.inPlay and r.dealer == 3, "blackjack: the stacked hand (dealer draws one card)")
    ck(not r.paidEarly, "blackjack: the win waits for the cards (TCF:CasinoHold)")
    ck(r.frames > 20 and not bad, "blackjack: the stats line and the header wait for the last card: %r" % bad[:3])
    ck(r.result == r.text and "You win 100" in (r.text or ""), "blackjack: the result line (%r)" % r.text)
    ck(r.after != r.stats0 and not r.veiled and "Paid back 200" in r.after, "blackjack: the stats line shows the hand with the result: %r" % r.after)
    ck(r.coins == 5100 and r.hdr == r.hdrWant, "blackjack: the header shows the win with the result (%r)" % r.hdr)

    # ---------------------------------------------------------------- death roll against the house cat
    # games until one is won and one is lost, each watched roll by roll
    r = ex('''
      cv:SetView("deathroll")
      local DR = T.DR
      local v = DR.views[1]
      v:SetGame("dr"); v:SetMode("house")
      local seen = { win = 0, lose = 0, bad = {}, games = 0 }
      for game = 1, 30 do
        if seen.win > 0 and seen.lose > 0 then break end
        _fresh(5000); C.bet = 100; v.bet = 100
        local stats0 = _shown()
        v:Action()                            -- start: the bet is taken
        assert(select(2, T:DeathRollSolo()), "a game is running")
        seen.games = seen.games + 1
        local guard = 0
        while select(2, T:DeathRollSolo()) do
          local s, h, c = _shown()
          if s ~= stats0 then seen.bad[#seen.bad + 1] = "stats line moved mid-game: " .. s end
          if c ~= 4900 then seen.bad[#seen.bad + 1] = "header mid-game: " .. c end
          local g = T:DeathRollSolo()
          if g.turn == "me" then v:Action() else _update(0.3) end
          guard = guard + 1; assert(guard < 4000)
        end
        local g = T:DeathRollSolo()
        local won = g.loser == "house"
        -- the 1 is out: the TapCoins are paid (saved) but the page waits for the roll to land
        local s, h, c = _shown()
        if s ~= stats0 then seen.bad[#seen.bad + 1] = "stats line at the last roll: " .. s end
        if c ~= 4900 or h ~= _hdr(4900) then seen.bad[#seen.bad + 1] = "header at the last roll: " .. tostring(h) end
        if T.db.coins ~= 4900 + (g.paid or 0) then seen.bad[#seen.bad + 1] = "not paid at once: " .. T.db.coins end
        if v.status:GetText() ~= "" then seen.bad[#seen.bad + 1] = "result line before the roll lands: " .. tostring(v.status:GetText()) end
        _update(0.3)
        s, h, c = _shown()
        if s ~= stats0 or c ~= 4900 then seen.bad[#seen.bad + 1] = "page moved while the roll lands: " .. s end
        _update(0.25); _update(0.25)
        s, h, c = _shown()
        local want = 4900 + (g.paid or 0)
        if s == stats0 then seen.bad[#seen.bad + 1] = "stats line never moved" end
        if c ~= want or h ~= _hdr(want) then seen.bad[#seen.bad + 1] = "header after: " .. tostring(h) .. " want " .. want end
        if next(T.casinoVeils) then seen.bad[#seen.bad + 1] = "still veiled" end
        local st = v.status:GetText() or ""
        if won and not st:find("You win") then seen.bad[#seen.bad + 1] = "win line: " .. st end
        if not won and not st:find("wins this time") then seen.bad[#seen.bad + 1] = "lose line: " .. st end
        if won then seen.win = seen.win + 1 else seen.lose = seen.lose + 1 end
      end
      return seen''')
    bad = list(r.bad.values())
    ck(r.win > 0 and r.lose > 0, "death roll: a win and a loss played (%d games)" % r.games)
    ck(not bad, "death roll: the page waits for the last roll to land: %r" % bad[:4])

    # ---------------------------------------------------------------- a death roll with a friend: the 1 settles it
    r = ex('''
      local DR = T.DR
      local v = DR.views[1]
      for i = 1, 12 do _update(0.25) end
      T.db.coins = 5000; T:CasinoCollect()
      local stats0 = _shown()
      assert(DR.Hold("abcdef", 100))
      DR.duel = { id = "abcdef", role = "out", opp = "Bob-Forever", oppBase = "bob", bet = 100, range = 1000, cur = 2,
                  rolls = {}, n = 3, state = "rolling", turn = "opp", turnAt = _clock, expires = _clock + 60 }
      v:SetMode("friend"); v:Refresh(true)
      local mid = _shown()
      DR.OnSystem("Bob-Forever rolls 1 (1-2)")
      local out = { state = DR.duel.state, result = DR.duel.result, real = T.db.coins, mid = mid, stats0 = stats0 }
      out.s1, out.h1, out.c1 = _shown()
      out.status1 = v.status:GetText()
      _update(0.8)
      out.s2, out.h2, out.c2 = _shown()
      out.status2 = v.status:GetText()
      out.veiled = next(T.casinoVeils) ~= nil
      DR.duel = nil; v:SetMode("house")
      return out''')
    ck(r.state == "over" and r.result == "win" and r.real == 5100, "duel: Bob rolls the 1 and you win 100 (%r, %r, %r)" % (r.state, r.result, r.real))
    ck(r.s1 == r.stats0 and r.c1 == 4900 and r.status1 == "", "duel: the page waits for the roll to land (%r, %r, %r)" % (r.s1, r.c1, r.status1))
    ck(r.s2 != r.stats0 and r.c2 == 5100 and "You win" in (r.status2 or "") and not r.veiled, "duel: then shows it all (%r, %r)" % (r.s2, r.c2))

    # ---------------------------------------------------------------- rock paper scissors against the house cat
    r = ex('''
      local R = T.RPS
      local v = T.DR.views[1]
      v:SetMode("house"); v:SetGame("rps"); v.bestOf = 1
      for i = 1, 12 do _update(0.25) end
      local out = { bad = {}, games = 0, win = 0 }
      for game = 1, 12 do
        _fresh(5000); C.bet = 100; v.bet = 100
        local stats0 = _shown()
        repeat
          v:Pick("rock")
          local guard = 0
          while v:RPSAnimating() do
            local s, h, c = _shown()
            if s ~= stats0 then out.bad[#out.bad + 1] = "stats line moved: " .. s end
            if c ~= 4900 then out.bad[#out.bad + 1] = "header: " .. c end
            _update(0.05); guard = guard + 1; assert(guard < 200)
          end
        until not select(2, T:RPSSolo())
        out.games = out.games + 1
        local g = T:RPSSolo()
        local s, h, c = _shown()
        local want = 4900 + (g.paid or 0)
        if s == stats0 or c ~= want or h ~= _hdr(want) then out.bad[#out.bad + 1] = "after: " .. s .. " " .. c end
        if g.result == "win" then out.win = out.win + 1 end
        if out.win > 0 and out.games >= 2 then break end
      end
      v:SetGame("dr")
      return out''')
    bad = list(r.bad.values())
    ck(r.games >= 2 and not bad, "rock paper scissors: the page waits for the signs (%d games, %d won): %r" % (r.games, r.win, bad[:3]))

    # the new texts stay plain
    for fn in ("UI_Casino.lua", "UI_DeathRoll.lua", "UI_RPS.lua", "Casino.lua"):
        src = open(os.path.join(ROOT, fn), encoding="utf-8").read()
        ck("—" not in src, "no em dash in " + fn)

    if fails:
        raise AssertionError("casino reveal: " + "; ".join(fails))
    print("casino reveal section (the stats line and the header's TapCoins wait for the reels, the dealer's last card, "
          "the last roll and the signs, then show the result with the game; closing or changing game mid-spin, "
          "a /reload mid-spin pays once, a duel's 1): all checks passed")


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import test_harness
    check(int(sys.argv[1]) if len(sys.argv) > 1 else 1, test_harness.load_addon)
