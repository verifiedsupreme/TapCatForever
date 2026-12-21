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
    for name, stops in (("three cats", "{ 13, 10, 1 }"), ("no win", "{ 1, 2, 3 }")):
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
      _fresh(5000); C.bet = 100; _spinStops = { 13, 10, 1 }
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
      _fresh(5000); C.bet = 100; _spinStops = { 13, 10, 1 }
      cv:SetView("slots"); cv.slots:Spin(); _spinStops = nil
      _update(0.1)
      cv:SetView("blackjack")
      return { veiled = next(T.casinoVeils) ~= nil, shown = T:ShownCoins(), coins = T.db.coins }''')
    ck(not r.veiled and r.shown == r.coins, "slots: changing game mid-spin brings the page up to date")
    # a round played while the Casino isn't on screen is never veiled
    r = ex('''
      _fresh(5000); T.window:SelectTab(1)
      local res = T:SlotsSpin(100, { 13, 10, 1 })
      local out = { veiled = T:CasinoVeiled("slots") }
      T:CasinoCollect("slots")
      T.window:SelectTab(T.window.TAB_CASINO); cv:SetView("slots")
      return out''')
    ck(not r.veiled, "slots: no veil while the Casino is not on screen")

    # a /reload mid-spin: the win is paid once, at login
    r = ex('''
      _fresh(5000); C.bet = 100; cv:SetView("slots")
      _spinStops = { 13, 10, 1 }; cv.slots:Spin(); _spinStops = nil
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

    # ---------------------------------------------------------------- rock paper scissors: best of 3 and 5, and best of 1
    # while the paws shake, the top bar (the score, best of, the bet, the mode and game buttons) and the round
    # on the plate show the game as it was before the pick, whether the round was a tie, a round of a longer
    # game or the last one
    r = ex('''
      local v = T.DR.views[1]
      cv:SetView("deathroll")
      v:SetMode("house"); v:SetGame("rps")
      for i = 1, 12 do _update(0.25) end
      local on = {}
      for _, k in ipairs({ "modeHouse", "modeFriend", "gameDR", "gameRPS" }) do
        v[k].SetEnabled = function(self, x) on[k] = x and true or false end
      end
      local out = { bad = {}, picks = 0, ties = 0, points = 0, finals = 0, games = 0 }
      local function bad(m) if #out.bad < 12 then out.bad[#out.bad + 1] = m end end
      -- (the plan, then more best of 1 games until a tie has been seen: a tie is a one in three chance a round, so
      -- the plan alone can miss it on some seeds)
      local plan, gi = { 3, 5, 3, 1, 1, 1, 1 }, 0
      while true do
        gi = gi + 1
        if gi > #plan and (out.ties > 0 or gi > #plan + 40) then break end
        local bo = plan[gi] or 1
        v.bestOf = bo
        _fresh(5000); C.bet = 100; v.bet = 100
        local stats0 = _shown()
        out.games = out.games + 1
        local guard = 0
        repeat
          local g0, running0 = T:RPSSolo()
          local round = running0 and g0.round or 1
          local me, opp = running0 and g0.wins.me or 0, running0 and g0.wins.opp or 0
          v:Pick("rock")
          local g = T:RPSSolo()
          local final = not select(2, T:RPSSolo())
          if final then out.finals = out.finals + 1 elseif g.res == "tie" then out.ties = out.ties + 1 else out.points = out.points + 1 end
          out.picks = out.picks + 1
          local frames = 0
          _update(0.05)   -- (the shake's first frame draws the plate)
          while v.rps.shakeT and not v.rps.revealT do
            local s, h, c = _shown()
            local tag = string.format("bo%d round %d (%s%s): ", bo, round, g.res, final and ", last" or "")
            if s ~= stats0 then bad(tag .. "stats line " .. s) end
            if c ~= 4900 then bad(tag .. "TapCoins " .. c) end
            if v.bestBtn:IsShown() then bad(tag .. "the Best of button is back") end
            if not v.rpsInfo:IsShown() then bad(tag .. "the score box went") end
            local info2 = v.rpsInfo2:GetText() or ""
            if bo > 1 and not info2:find(string.format("You %d %%- %d ", me, opp)) then bad(tag .. "score " .. info2) end
            if bo == 1 and info2 ~= "A tie plays again" then bad(tag .. "best of 1 box " .. info2) end
            if not (v.chooser and v.chooser.locked) then bad(tag .. "the bet chooser unlocked") end
            for k, x in pairs(on) do if x then bad(tag .. k .. " enabled") end end
            if v.rangeCap:GetText() ~= "Round " .. round then bad(tag .. "plate " .. tostring(v.rangeCap:GetText())) end
            if v.status:GetText() ~= "Rock, paper, scissors..." then bad(tag .. "status " .. tostring(v.status:GetText())) end
            _update(0.05); frames = frames + 1; assert(frames < 200)
          end
          while v:RPSAnimating() do _update(0.05); guard = guard + 1; assert(guard < 4000) end
        until not select(2, T:RPSSolo())
        local g = T:RPSSolo()
        local s, h, c = _shown()
        if c ~= 4900 + (g.paid or 0) or s == stats0 then bad("after the game: " .. s .. " " .. c) end
      end
      for k in pairs(on) do v[k].SetEnabled = nil end
      v:SetGame("dr")
      return out''')
    bad = list(r.bad.values())
    ck(r.ties > 0 and r.points > 0 and r.finals == r.games, "rock paper scissors: ties, rounds and last rounds played (%d, %d, %d)" % (r.ties, r.points, r.finals))
    ck(not bad, "rock paper scissors: the top bar and the plate wait for the signs: %r" % bad[:4])

    # a best of 3 with a friend: the deciding round's score waits for the signs too
    r = ex('''
      local R, v = T.RPS, T.DR.views[1]
      cv:SetView("deathroll")
      v:SetGame("rps")
      R.duel = { id = "abc123", role = "out", opp = "Bob-Forever", oppBase = "bob", bet = 100, state = "done", round = 4, roundAt = _clock,
                 rounds = { { me = "rock", opp = "scissors", res = "win" } }, bo = 3, wins = { me = 2, opp = 1 }, loser = "opp",
                 me = "rock", opp_ = "scissors", res = "win" }
      v:SetMode("friend"); v:ResetAnims(); v:StartShake()
      v:OnReveal("rock", "scissors", "win", R.duel)
      v:Refresh(true)
      local out = { done = v.rpsInfo2:GetText(), doneShown = v.rpsInfo:IsShown() }
      R.duel.state, R.duel.result = "over", "win"
      v:Refresh(true)
      out.over, out.overShown, out.best = v.rpsInfo2:GetText(), v.rpsInfo:IsShown(), v.bestBtn:IsShown()
      out.locked = v:Locked()
      for i = 1, 60 do _update(0.05) end
      out.after = v.rpsInfo:IsShown()
      v:ResetAnims(); R.duel = nil; v:SetMode("house"); v:SetGame("dr")
      return out''')
    ck(r.doneShown and "You 1 - 1" in (r.done or ""), "rock paper scissors with a friend: the deciding round's score waits (%r)" % r.done)
    ck(r.overShown and not r.best and "You 1 - 1" in (r.over or "") and r.locked, "rock paper scissors with a friend: the game shows as running until the signs (%r)" % r.over)
    ck(not r.after, "rock paper scissors with a friend: then the game is over on screen")

    # switching away during the result hold: the win is paid then, not left until the window closes
    r = ex('''
      local v = T.DR.views[1]
      local out = { tried = 0 }
      for _, how in ipairs({ "game", "view", "reset" }) do
        for game = 1, 40 do
          cv:SetView("deathroll"); v:SetMode("house"); v:SetGame("rps"); v.bestOf = 1
          _fresh(5000); C.bet = 100; v.bet = 100
          v:Pick("rock")
          while v.rps.shakeT and not v.rps.revealT do _update(0.05) end
          local g, running = T:RPSSolo()
          if not running and g.result == "win" then
            _update(0.1)
            out.tried = out.tried + 1
            local paid = g.paid
            if how == "game" then
              v:SetGame("dr")
              out.gameKept = v.game == "rps"   -- no other game while the signs still show
              for i = 1, 20 do _update(0.05) end
            elseif how == "view" then
              cv:SetView("slots"); _update(0.05)
            else
              v:ResetAnims(); _update(0.05)
            end
            local s, h, c = _shown()
            -- (an achievement the win earns may add its own TapCoins on top)
            out[how] = { coins = T.db.coins, shown = c, want = 4900 + paid, pending = C.pending.rps ~= nil, veiled = next(T.casinoVeils) ~= nil }
            while v:RPSAnimating() do _update(0.05) end
            break
          end
          while v:RPSAnimating() do _update(0.05) end
        end
      end
      cv:SetView("deathroll"); v:SetGame("dr")
      return out''')
    ck(r.tried == 3 and r.gameKept, "rock paper scissors: the game can't change while the signs show")
    for how in ("game", "view", "reset"):
        x = r[how]
        ck(x is not None and x.coins >= x.want and x.shown == x.coins and not x.pending and not x.veiled,
           "rock paper scissors: a win cut short (%s) is paid and shown (%r)" % (how, x and dict(x)))

    # ---------------------------------------------------------------- blackjack: the buttons never tell first
    # a dealer blackjack, your blackjack and a hit that busts keep Hit and Stand (greyed out) and no Deal
    # until the result shows, like a hand that goes on
    r = ex('''
      local B = cv.bj
      cv:SetView("blackjack")
      local out = { bad = {} }
      local function bad(m) if #out.bad < 12 then out.bad[#out.bad + 1] = m end end
      local function watch(tag, n, stats0)
        local f = 0
        while B:Busy() and not B.resultShown do
          if not (B.btns.hit:IsShown() and B.btns.stand:IsShown()) then bad(tag .. ": Hit and Stand went before the result") end
          if B.deal:IsShown() then bad(tag .. ": Deal is back before the result") end
          local r = B.result:GetText() or ""
          if r ~= "" and r ~= "A fresh shoe." then bad(tag .. ": result line " .. r) end
          local s, h, c = _shown()
          if stats0 and s ~= stats0 then bad(tag .. ": stats line " .. s) end
          _update(0.05); f = f + 1; assert(f < 400)
        end
        return f
      end
      for _, case in ipairs({ { "dealer blackjack", { 10, 1, 9, 13 }, "lose" }, { "your blackjack", { 1, 9, 13, 7 }, "win" } }) do
        _fresh(5000); C.bj = nil; C.bet = 100
        for i = 1, 5 do _update(0.05) end
        local stats0 = _shown()
        T.bjTestStack = case[2]; B:Deal(); T.bjTestStack = nil
        if T:BJState().phase ~= "done" then bad(case[1] .. ": not settled on the deal") end
        local f = watch(case[1], 400, stats0)
        if f < 10 then bad(case[1] .. ": the cards took " .. f .. " frames") end
        for i = 1, 5 do _update(0.05) end
        if B.btns.hit:IsShown() or not B.deal:IsShown() then bad(case[1] .. ": the buttons after the result") end
      end
      _fresh(5000); C.bj = nil; C.bet = 100
      for i = 1, 5 do _update(0.05) end
      T.bjTestStack = { 10, 9, 6, 7 }; B:Deal(); T.bjTestStack = nil
      watch("deal 16")
      local stats0 = _shown()
      T.bjTestStack = { 13 }; B:Action("hit"); T.bjTestStack = nil
      if T:BJState().phase ~= "done" then bad("the hit didn't bust") end
      watch("hit that busts", 400, stats0)
      for i = 1, 5 do _update(0.05) end
      if B.btns.hit:IsShown() or not B.deal:IsShown() then bad("bust: the buttons after the result") end
      return out''')
    bad = list(r.bad.values())
    ck(not bad, "blackjack: the buttons wait for the result: %r" % bad[:4])

    # ---------------------------------------------------------------- a round still running when the page shows it again
    # changing game and back, closing and opening the window, and a /reload: a blackjack hand waiting for you,
    # a death roll and a best of 3 with the house cat keep their bet out of the stats line until they end
    r = ex('''
      local out = { bad = {} }
      local function bad(m) if #out.bad < 12 then out.bad[#out.bad + 1] = m end end
      local function again(tag, view, stats0)
        cv:SetView(view == "slots" and "blackjack" or "slots"); _update(0.05); cv:SetView(view); _update(0.05)
        local s = _shown()
        if s ~= stats0 then bad(tag .. " after changing game: " .. s) end
        T.window:Hide(); cv:GetScript("OnHide")(cv); _update(0.05)
        T.window:Show(); T.window:SelectTab(T.window.TAB_CASINO); _update(0.05)
        s = _shown()
        if s ~= stats0 then bad(tag .. " after opening the window again: " .. s) end
      end
      -- blackjack: 20 against the dealer's 16, waiting for you
      _fresh(5000); C.bj = nil; C.bet = 100
      cv:SetView("blackjack"); for i = 1, 5 do _update(0.05) end
      local stats0 = _shown()
      T.bjTestStack = { 10, 9, 13, 7 }; cv.bj:Deal(); T.bjTestStack = nil
      for i = 1, 40 do _update(0.05) end
      if not T:BJInPlay() then bad("blackjack: the hand isn't waiting") end
      again("blackjack", "blackjack", stats0)
      out.bjStats0 = stats0
      -- death roll with the house cat
      local v = T.DR.views[1]
      cv:SetView("deathroll"); v:SetGame("dr"); v:SetMode("house")
      for i = 1, 12 do _update(0.25) end
      _fresh(5000); C.bet = 100; v.bet = 100
      stats0 = _shown()
      v:Action()
      if not select(2, T:DeathRollSolo()) then bad("death roll: no game") end
      again("death roll", "deathroll", stats0)
      if not select(2, T:DeathRollSolo()) then bad("death roll: the game ended on its own") end
      local guard = 0
      while select(2, T:DeathRollSolo()) do
        local g = T:DeathRollSolo()
        if g.turn == "me" then v:Action() else _update(0.3) end
        guard = guard + 1; assert(guard < 4000)
      end
      for i = 1, 10 do _update(0.2) end
      if _shown() == stats0 then bad("death roll: the stats line never showed the game") end
      -- rock paper scissors, best of 3, after its first round
      v:SetGame("rps"); v.bestOf = 3
      for i = 1, 12 do _update(0.25) end
      local found = false
      for game = 1, 20 do
        _fresh(5000); C.bet = 100; v.bet = 100
        stats0 = _shown()
        v:Pick("rock")
        while v:RPSAnimating() do _update(0.05) end
        if select(2, T:RPSSolo()) then found = true; break end
      end
      if not found then bad("rock paper scissors: no game ran on")
      else
        again("rock paper scissors", "deathroll", stats0)
        if v.game ~= "rps" then bad("rock paper scissors: the scene left the game") end
        local guard2 = 0
        while select(2, T:RPSSolo()) do
          v:Pick("rock")
          while v:RPSAnimating() do _update(0.05); guard2 = guard2 + 1; assert(guard2 < 4000) end
        end
        if _shown() == stats0 then bad("rock paper scissors: the stats line never showed the game") end
      end
      v:SetGame("dr")
      -- a blackjack hand left waiting, for the /reload below
      _fresh(5000); C.bj = nil; C.bet = 100
      cv:SetView("blackjack"); for i = 1, 5 do _update(0.05) end
      out.reloadStats0 = _shown()
      T.bjTestStack = { 10, 9, 13, 7 }; cv.bj:Deal(); T.bjTestStack = nil
      for i = 1, 40 do _update(0.05) end
      out.inPlay = T:BJInPlay()
      return out''')
    bad = list(r.bad.values())
    ck(not bad, "a round still running keeps its bet out of the stats line: %r" % bad[:4])
    ck(r.inPlay, "blackjack: a hand waits for the /reload")
    stats0 = r.reloadStats0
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
    lua3 = load_addon(login=False)
    lua3.execute("TapCatForeverDB = " + ser)
    lua3.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    lua3.execute(HELPERS)
    r = lua3.execute('''
      cv:SetView("blackjack"); for i = 1, 20 do _update(0.05) end
      local out = { inPlay = T:BJInPlay(), stats = (_shown()) }
      T.bjTestStack = { 2 }; cv.bj:Action("stand"); T.bjTestStack = nil
      for i = 1, 120 do _update(0.05) end
      out.after = (_shown())
      return out''')
    ck(r.inPlay and r.stats == stats0, "blackjack: after a /reload the hand waiting for you keeps its bet out of the stats line (%r)" % r.stats)
    import re
    played0 = int(re.search(r"Played (\d+)", stats0).group(1))
    ck(r.after != stats0 and ("Played %d " % (played0 + 1)) in r.after, "blackjack: after a /reload the hand's result shows when it ends (%r)" % r.after)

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
