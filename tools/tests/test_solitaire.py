# Solitaire (1.9.2, Solitaire.lua, SolitaireDeals.lua, SolitaireBacks.lua, Leaderboard.lua field 9): the rules and
# the save, without the table. The Lua deal is tools/solitaire_deals.py's deal for 50 seeds and the Lua plain
# player plays the Python one's games move for move; stored Daily Deals re-solve; every list entry is a valid
# seed. Rules: legal and illegal moves, the waste and stock, draw 3, kings to empty columns, cards turning
# over, Undo by replay, a saved game that was edited (a move that isn't legal) is cut back and can't go on the
# realm board, a save repaired. The Daily Deal: day and weekday math around the first week and with an odd
# clock, the deal of a day, paid once per day (whatever the computer's clock does), the weekly 5, the board try
# only on the first try, a game won the next day still counts for its day. Levels and rewards: the XP curve
# (20,335 to level 50), every back, felt and title unlocks once (and prints once), achievements pay once, a
# test boost never posts. The realm board: field 9 round trip, older clients skip it, every bound rejected,
# a player's own record beats a relayed one, the first own record sticks, old days go, the fastest first.
# Run on its own:  python3 tools/tests/test_solitaire.py [seed]
import importlib.util, os, random, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")


def _py():
    spec = importlib.util.spec_from_file_location("solitaire_deals", os.path.join(ROOT, "tools", "solitaire_deals.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def ck(c, m):
    if not c:
        raise AssertionError("solitaire: " + m)


PRE = r'''
local T = TapCatForever
local S = T.Sol
local fails = {}
local function ck(c, m) if not c then fails[#fails + 1] = tostring(m) end end
'''


def run(lua, body):
    r = lua.execute(PRE + body + "\nreturn table.concat(fails, '\\n')")
    if r:
        raise AssertionError("solitaire:\n" + r)


def check(seed, load_addon):
    rnd = random.Random(seed)
    P = _py()
    _deals(load_addon, P, rnd)
    _rules(load_addon, rnd)
    _daily(load_addon)
    _progress(load_addon)
    _board(load_addon)
    _fairness(load_addon)
    print("solitaire section (the Lua deal and plain player match tools/solitaire_deals.py for 50 seeds, stored Daily Deals re-solve, "
          "moves, Undo by replay, an edited save cut back and kept off the board, save repair, the Daily Deal's day and weekday math, "
          "paid once a day whatever the computer's clock, the weekly 5, first try only on the board, XP curve 20,335 to level 50, "
          "every back, felt and title once, achievements pay once, boosts never post, field 9 of the realm board: round trip, older "
          "clients, bounds, own beats relayed, first sticks, old days go, fastest first): all checks passed")


# ---------------------------------------------------------------- the deal and the plain player
def _deals(load_addon, P, rnd):
    lua = load_addon()
    seeds = [1, 2, 3, 12345, 2147483646, 1073741824] + [rnd.randrange(1, 2147483646) for _ in range(44)]
    for s in seeds:
        down, up, stock = P.deal(s)
        got = lua.execute('''
          local st = TapCatForever.Sol.New(%d, 1)
          local out = {}
          for i = 1, 7 do out[#out + 1] = table.concat(st.tab[i].down, ",") .. "|" .. table.concat(st.tab[i].up, ",") end
          out[#out + 1] = table.concat(st.stock, ",")
          return table.concat(out, "/")''' % s)
        want = "/".join(",".join(map(str, down[i])) + "|" + ",".join(map(str, up[i])) for i in range(7)) + "/" + ",".join(map(str, stock))
        ck(got == want, "the Lua deal for seed %d is the Python deal:\n%s\n%s" % (s, got, want))
    # the plain player: the same games (won, cards home, moves) for Draw 1 and Draw 3
    for s in seeds[:12]:
        for draw in (1, 3):
            w, home, n = P.greedy(s, draw)
            got = lua.execute('local won, home, plan = TapCatForever.Sol.Greedy(%d, %d); return (won and 1 or 0) .. "," .. home .. "," .. #plan' % (s, draw))
            ck(got == "%d,%d,%d" % (1 if w else 0, home, n), "the plain player of seed %d draw %d: Lua %s, Python %s" % (s, draw, got, (w, home, n)))
    # every stored Daily Deal is a valid seed below 2^30 with a par, no seed twice; a few of them re-solve
    lists = {}
    for tier in ("easy", "medium", "tricky", "expert"):
        n = int(lua.eval("#TapCatForever.SOL_DEALS.%s" % tier))
        want = 53 if tier == "expert" else 105
        ck(n >= want, "a year of %s deals: %d" % (tier, n))
        lists[tier] = [(int(lua.eval("TapCatForever.SOL_DEALS.%s[%d][1]" % (tier, i))), int(lua.eval("TapCatForever.SOL_DEALS.%s[%d][2]" % (tier, i)))) for i in range(1, n + 1)]
        for sd, par in lists[tier]:
            ck(1 <= sd < 2 ** 30 and 40 <= par <= 400, "a %s deal: seed %d par %d" % (tier, sd, par))
    allseeds = [sd for t in lists for sd, _ in lists[t]]
    ck(len(set(allseeds)) == len(allseeds), "no Daily Deal twice")
    # (Easy: the plain player wins it, in Lua too; one of each other tier re-solves in Python)
    for sd, _ in rnd.sample(lists["easy"], 5):
        ck(lua.execute("return (TapCatForever.Sol.Greedy(%d, 1)) and true or false" % sd), "the plain player wins Easy deal %d" % sd)
    for tier, draw in (("medium", 1), ("tricky", 1), ("expert", 3)):
        sd, par = lists[tier][rnd.randrange(len(lists[tier]))]
        ok, p, steps = P.solve(sd, draw)
        ck(ok and p == par, "the %s deal %d re-solves (par %s, stored %d)" % (tier, sd, p, par))
        if tier == "expert":
            ck(not P.greedy(sd, 3)[0], "the plain player can't win Expert deal %d" % sd)
    # Easy games: practice seeds from 2^30 that the plain player wins
    run(lua, r'''
      for i = 1, 8 do
        local sd = S.EasySeed()
        ck(sd >= 2 ^ 30 and sd < 2147483647, "a practice seed from 2^30: " .. sd)
        ck(S.Greedy(sd, 1), "an Easy deal the plain player wins: " .. sd)
      end
    ''')


# ---------------------------------------------------------------- the rules, Undo, replay, the save
def _rules(load_addon, rnd):
    lua = load_addon()
    run(lua, r'''
      -- a hand-made board
      local st = S.New(7, 1)
      for i = 1, 7 do st.tab[i] = { down = {}, up = {} } end
      st.stock, st.waste, st.f = {}, {}, { 0, 0, 0, 0 }
      -- codes: spades 1-13, hearts 14-26, clubs 27-39, diamonds 40-52
      st.tab[1].up = { 1 }                       -- ace of spades
      st.tab[2].down = { 30 }; st.tab[2].up = { 13 }  -- king of spades on a face-down card
      st.tab[3].up = { 25 }                      -- queen of hearts
      st.tab[4].up = { 24 }                      -- jack of hearts
      st.waste = { 15, 2 }                       -- 2 of hearts under the 2 of spades
      st.stock = { 40, 41, 42 }
      ck(S.Check(st, "1Aa"), "an ace goes home")
      ck(not S.Check(st, "1Ba"), "an ace of spades doesn't go on the hearts")
      ck(not S.Check(st, "W1a"), "the 2 of spades doesn't go on its own ace in a column")
      ck(S.Check(st, "32a"), "the red queen goes on the black king")
      ck(not S.Check(st, "43a"), "a red jack doesn't go on a red queen")
      ck(not S.Check(st, "3Ca"), "a queen doesn't go home on nothing")
      ck(not S.Check(st, "SWb") and S.Check(st, "SWa"), "a draw is one code")
      ck(not S.Check(st, "WSa"), "the waste can't go back while the stock has cards")
      ck(not S.Check(st, "11a"), "a pile onto itself")
      ck(not S.Check(st, "2?a") and not S.Check(st, "zz") and not S.Check(st, "1Az"), "nonsense codes")
      ck(S.Play(st, "1Aa") and st.f[1] == 1 and #st.tab[1].up == 0, "the ace home")
      ck(S.Play(st, "WAa") and st.f[1] == 2, "the 2 of spades home from the waste")
      ck(S.Play(st, "32a") and #st.tab[2].up == 2, "the queen on the king")
      -- a king (with what is on it) into the empty column turns the card under it over
      ck(S.Check(st, "21b"), "the king and queen go to the empty column")
      ck(S.Play(st, "21b") and #st.tab[2].up == 1 and st.tab[2].up[1] == 30 and #st.tab[2].down == 0, "the face-down card turned over")
      ck(S.Check(st, "13b") and not S.Check(st, "14b"), "a king's run goes to an empty column, not onto a jack")
      -- draw, waste back
      ck(S.Play(st, "SWa") and S.Play(st, "SWa") and S.Play(st, "SWa") and #st.stock == 0, "three draws")
      ck(S.Check(st, "WSa") and S.Play(st, "WSa") and #st.stock == 4 and #st.waste == 0 and st.passes == 1, "the waste back into the stock")
      ck(st.stock[#st.stock] == 15, "the stock's top is the waste's oldest card again")
      -- draw 3
      local d3 = S.New(99, 3)
      local before = #d3.stock
      ck(S.Play(d3, "SWa") and #d3.stock == before - 3 and #d3.waste == 3, "draw 3 turns three")
      -- Undo by the move list: S.Do/S.UnDo round trips every move of a played game
      local g = S.New(4242, 1)
      local won, _, plan = S.GreedyFrom(S.Copy(g), 600)
      local keys = { S.Key(g) }
      for i, c in ipairs(plan) do
        local info = S.Do(g, c)
        keys[i + 1] = S.Key(g)
        S.UnDo(g, c, info)
        ck(S.Key(g) == keys[i], "Undo of move " .. i .. " (" .. c .. ") gives back the board")
        S.Do(g, c)
        if #fails > 3 then break end
      end
    ''')
    # the saved game: moves, Undo, an edited save, a repaired save, a reload
    run(lua, r'''
      local s = T:SolData()
      ck(T:SolMode() == "easy", "the first mode is Easy")
      local st, g = T:SolNewGame("classic")
      ck(g and g.seed >= 2 ^ 30 and g.mv == "" and s.mode == "classic", "a Classic deal")
      local _, _, plan = S.GreedyFrom(S.Copy(st), 30)
      for i = 1, #plan do ck(T:SolMove("classic", plan[i]), "move " .. i) end
      ck(#g.mv == #plan * 3, "the moves are written down: " .. #g.mv)
      ck(not T:SolMove("classic", "1Aa") or S.Check(st, "1Aa") == false, "an illegal move is refused")
      local k1 = S.Key(T:SolState("classic"))
      ck(T:SolUndo("classic"), "Undo")
      ck(#g.mv == (#plan - 1) * 3 and g.undo == 1 and s.stats.classic.undos == 1, "Undo takes one move off and counts")
      local st2 = T:SolState("classic")
      ck(S.Key(st2) ~= k1, "the board after Undo is the one before")
      -- the saved game is played again from its moves: the same board
      S.Recheck()
      local st3 = T:SolState("classic")
      ck(S.Key(st3) == S.Key(st2), "a reloaded game replays to the same board")
      -- an edited save: a move that isn't legal is cut off, and the game can't go on the board
      local _, gd = T:SolPlayDaily()
      ck(gd and gd.boardTry, "the day's first try can go on the board")
      local dst = T:SolState("daily")
      local _, _, dplan = S.GreedyFrom(S.Copy(dst), 10)
      for i = 1, #dplan do T:SolMove("daily", dplan[i]) end
      gd.mv = gd.mv .. "1Ab" .. "SWa"
      S.live.daily = nil
      local cut = T:SolState("daily")
      ck(#gd.mv == #dplan * 3 and gd.void and not gd.boardTry, "the edited save is cut back to its legal moves and off the board")
      -- a broken save is repaired
      s.games.hard = { seed = "x" }; s.games.zzz = { seed = 5 }; s.xp = "lots"; s.back = "nope"; s.felt = 7
      s.stats.classic.won = -5; s.daily.paidD = "?"; s.cnt = nil
      S.Recheck()
      local r = T:SolData()
      ck(r.games.hard == nil and r.games.zzz == nil, "bad games go")
      ck(r.xp == 0 and r.level == 1 and r.back == "luckypaw" and r.felt == "green", "bad numbers and keys are put right")
      ck(r.stats.classic.won == 0 and r.daily.paidD == 0 and r.cnt.wins == 0, "counters are put right")
      ck(r.backs.luckypaw and r.backs.baize and r.felts.green, "the starting backs and felt")
    ''')


# ---------------------------------------------------------------- the Daily Deal
def _daily(load_addon):
    lua = load_addon()
    run(lua, r'''
      ck(S.Weekday(S.EPOCH) == 0, "the first week starts on a Monday")
      ck(S.Weekday(20813) == 5, "26 December 2026 is a Saturday")
      ck(S.Day(20813 * 86400 + 86399) == 20813 and S.Day(20814 * 86400) == 20814, "days change at midnight UTC")
      ck(S.DailyTier(S.EPOCH) == "easy" and S.DailyTier(S.EPOCH + 2) == "medium" and S.DailyTier(S.EPOCH + 4) == "tricky" and S.DailyTier(S.EPOCH + 6) == "expert", "the weekday's tier")
      -- each day has a deal, and the 7 days of a week, and the 52 weeks of a year, never repeat within a tier's list
      local seen = {}
      for D = S.EPOCH, S.EPOCH + 364 do
        local sd, par, tier, draw, idx = S.DailyDeal(D)
        ck(sd and par and draw == (tier == "expert" and 3 or 1), "day " .. D .. " has a deal")
        local k = tier .. ":" .. idx
        ck(not seen[k], "a deal used twice in the first year: " .. k)
        seen[k] = true
      end
      -- before the first week (a clock in the past) and far ahead: still a deal (the lists start over)
      ck(S.DailyDeal(S.EPOCH - 3) and S.DailyDeal(S.EPOCH + 4000) and S.DailyDeal(0), "days outside the lists still deal")
      ck(S.SecondsToNewDay(20813 * 86400 + 86400 - 312) == 312, "the time to the next deal")
    ''')
    # paid once a day: the first win pays 25, a replay pays nothing, the computer's clock changes nothing
    run(lua, r'''
      local day = 20813
      GetServerTime = function() return day * 86400 + 3600 end
      local realTime, realDate = time, date
      local function winDaily(keep)
        local st, g
        if keep then st, g = T:SolSetMode("daily") else st, g = T:SolPlayDaily() end
        if not g then st, g = T:SolState("daily") end
        local won, _, plan = S.GreedyFrom(S.Copy(st), 4000)
        if not won then
          -- (not every deal falls to the plain player: the test makes it a won board)
          g.boost = nil
          for i = 1, 7 do st.tab[i] = { down = {}, up = {} } end
          st.stock, st.waste, st.f = {}, {}, { 13, 13, 13, 12 }
          st.tab[1].up = { 52 }
          g.mv = string.rep("SWa", 80)
          g.started = true; g.t = 200
          return T:SolMove("daily", "1Da")
        end
        g.started = true; g.t = 200
        local ok, res
        for i = 1, #plan do ok, res = T:SolMove("daily", plan[i]); if res then return ok, res end end
        return ok, res
      end
      local s = T:SolData()
      local c0 = T.db.coins
      local ok, res = winDaily()
      ck(res and res.daily and res.first and res.coins == 25, "the first Daily win pays 25: " .. tostring(res and res.coins))
      ck(T.db.coins >= c0 + 25, "the TapCoins are added")
      ck(res and res.xp == S.DAILY_XP + S.TIERS[S.DailyTier(day)].xp, "the Daily's XP replaces the mode's: " .. tostring(res and res.xp))
      local c1 = T.db.coins
      -- restart and win again: practice
      T:SolNewGame("daily")
      ok, res = winDaily()
      ck(res and not res.first and res.coins == 0 and res.xp == S.REPLAY_XP, "a replay of the day pays nothing more")
      ck(not T:SolState("daily").rec.boardTry, "a restart is not the board try")
      -- the computer's clock jumps back a day (time and date), the server's doesn't: nothing more
      time = function() return realTime() - 86400 end
      date = function(f, t) return realDate(f, t or (realTime() - 86400)) end
      T:SolData().games.daily = nil
      ok, res = winDaily()
      ck(res and res.coins == 0, "the computer's clock doesn't pay a day twice")
      time, date = realTime, realDate
      -- the server's day changes: the next day's deal pays
      day = day + 1
      ok, res = winDaily()
      ck(res and res.first and res.coins >= 25, "the next day pays again")
      ck(s.daily.streak == 2, "a streak of 2 days: " .. s.daily.streak)
      -- the weekly 5: the first time a week (Monday to Sunday) reaches 5 Daily wins, once
      day = S.EPOCH + 7 * 10      -- a Monday
      local week = 0
      for d = 0, 6 do
        day = S.EPOCH + 7 * 10 + d
        local _, r = winDaily()
        if r and r.week then week = week + 1; ck(d == 4, "the weekly bonus on the 5th win: day " .. d) end
        ck(r and r.coins == (d == 4 and 75 or 25), "day " .. d .. " pays " .. tostring(r and r.coins))
      end
      ck(week == 1, "the weekly bonus once a week")
      ck(s.daily.fullWeeks == 1, "a full week counted")
      -- a Daily started on one day and won the next still counts for its day (once), not for today
      day = S.EPOCH + 7 * 20
      local st, g = T:SolPlayDaily()
      local D0 = g.D
      day = day + 1
      ok, res = winDaily(true)
      ck(res and res.first and s.daily.won[D0] and not s.daily.won[day], "a game of yesterday's deal won today counts for yesterday")
      -- the day's first try only
      day = S.EPOCH + 7 * 30
      T:SolPlayDaily(); T:SolNewGame("daily")
      ck(not T:SolState("daily").rec.boardTry and s.daily.tries == 2, "the second try is not for the board")
      -- TestTools' day reset lets today pay again
      local reset = T.TEST_DAY_RESETS.solitaire_daily
      ck(reset, "the day reset is registered")
      day = S.EPOCH + 7 * 40
      winDaily()
      ck(s.daily.paidD == day, "paid today")
      reset(T)
      ck(s.daily.paidD < day and s.daily.tries == 0 and not s.daily.won[day], "the day reset lets today pay again")
      local _, r2 = winDaily()
      ck(r2 and r2.coins >= 25, "and it pays again after the reset")
    ''')


# ---------------------------------------------------------------- levels, unlocks, achievements, boosts
def _progress(load_addon):
    lua = load_addon()
    run(lua, r'''
      ck(S.XPFor(50) == 20335, "20,335 XP to level 50: " .. S.XPFor(50))
      ck(S.LevelCost(1) == 55 and S.LevelCost(49) == 775, "level costs 40 + 15 x L")
      local L, into, need = S.LevelFor(S.XPFor(12) + 140)
      ck(L == 12 and into == 140 and need == 220, "level 12 with 140 of 220")
      ck(S.LevelFor(10 ^ 9) == 50, "the top is 50")
      local s = T:SolData()
      _notes = {}
      T:SolAddXP(S.XPFor(14))
      ck(s.level == 14, "level 14")
      ck(s.backs.yarn and s.backs.calico and not s.backs.tuxedo, "level backs up to Calico")
      ck(s.felts.midnight and not s.felts.darkmoon, "level felts up to Midnight Blue")
      ck(T.db.titles and T.db.titles["Card Shark"], "the Card Shark title at 10")
      local printed = 0
      for _, n in ipairs(_notes) do if tostring(n):find("New card back: Calico") then printed = printed + 1 end end
      ck(printed == 1, "the unlock notice once: " .. printed)
      local again = T:SolCheckUnlocks()
      ck(#again == 0, "nothing unlocks twice")
      for _, n in ipairs(_notes) do ck(not tostring(n):find("!"), "plain text: " .. tostring(n)) end
      -- every back and felt by its goal
      local function setStat(e)
        if e.level then T:SolAddXP(S.XPFor(e.level) - s.xp)
        elseif e.stat == "dailyWins" then s.daily.wins = e.n
        elseif e.stat == "dailyDays" then s.daily.days = e.n
        elseif e.stat == "dailyBestStreak" then s.daily.bestStreak = e.n
        elseif e.stat == "expertWins" then s.daily.expertWins = e.n
        elseif e.stat == "trickyWins" then s.daily.trickyWins = e.n
        elseif e.stat == "fullWeeks" then s.daily.fullWeeks = e.n
        elseif e.stat == "achievements" then for _, a in ipairs(S.ACHIEVEMENTS) do T.db.achievements[a.id] = 1 end
        elseif e.stat then s.cnt[e.stat] = e.n end
      end
      for _, list in ipairs({ T.SOL_BACKS, T.SOL_FELTS }) do
        for _, e in ipairs(list) do
          if not e.start and not e.all then
            local owned = list == T.SOL_BACKS and s.backs or s.felts
            local was = owned[e.key]
            if not was then
              ck(not T:SolEarned(e), "not earned before its goal: " .. e.key)
              setStat(e); T:SolCheckUnlocks(true)
              ck(owned[e.key], "earned by its goal: " .. e.key)
            end
            ck(e.how and e.how ~= "" and not e.how:find("!"), "says how to get it: " .. e.key)
          end
        end
      end
      ck(#T.SOL_BACKS == 39, "39 card backs: " .. #T.SOL_BACKS)
      ck(s.backs.emerald, "Emerald Dream after every other back")
      ck(T:SolOwnedCount() == 39, "every back owned")
      for _, t in ipairs(T.SOL_TITLES) do ck(T.db.titles[t.title], "title " .. t.title) end
      -- choosing: only owned ones
      ck(T:SolChoose("back", "cosmic") and s.back == "cosmic", "choose an owned back")
      s.backs.wolf = nil
      ck(not T:SolChoose("back", "wolf") and s.back == "cosmic", "a back not owned can't be chosen")
      ck(T:SolBlackjackBack() == T.SolBackArt("cosmic"), "blackjack shows the chosen back")
      s.bjBack = false
      ck(T:SolBlackjackBack() == T.SolBackArt("luckypaw"), "unless that is turned off")
    ''')
    # achievements pay once; a boost never posts
    lua = load_addon()
    run(lua, r'''
      local s = T:SolData()
      T:CheckAchievements()   -- (anything else a new save has earned first)
      local c0 = T.db.coins
      local got = 0
      for _, a in ipairs(S.ACHIEVEMENTS) do
        ck(not T.db.achievements[a.id], "not earned yet: " .. a.id)
        got = got + a.coins
      end
      ck(got == 650, "650 TapCoins of achievements: " .. got)
      s.cnt.wins, s.cnt.gameWins, s.cnt.bestRun, s.cnt.under180, s.cnt.clean, s.cnt.hardWins, s.cnt.fewPasses = 1, 100, 9, 1, 1, 1, 1
      s.daily.wins, s.daily.expertWins = 30, 1
      T:CheckAchievements()
      ck(T.db.coins - c0 == 650, "each pays once: " .. (T.db.coins - c0))
      T:CheckAchievements()
      ck(T.db.coins - c0 == 650, "and never again")
      -- the boost: the game is won at once and never goes on the board
      local b
      for _, e in ipairs(T.TEST_BOOSTS) do if e.key == "solwin" then b = e end end
      ck(b, "the win boost is registered")
      for _, k in ipairs({ "sollevel", "solbacks", "solstreak" }) do
        local found
        for _, e in ipairs(T.TEST_BOOSTS) do if e.key == k then found = e end end
        ck(found and found.group == "Solitaire", "boost " .. k)
      end
      T.db.ui.testMode = true
      s.daily.board = nil
      local _, g = T:SolPlayDaily()
      g.t = 500
      local c0b = T.db.coins
      ck(T:TestBoost("solwin"), "the win boost runs")
      ck(g.won and g.boost, "the game is won by the boost")
      ck(not s.daily.board, "a boosted Daily never goes on the board")
      ck(T.db.coins == c0b, "and pays nothing")
    ''')


# ---------------------------------------------------------------- the realm board
def _board(load_addon):
    LB_CLIENT = sys.modules["__main__"].LB_CLIENT if hasattr(sys.modules["__main__"], "LB_CLIENT") else None
    if LB_CLIENT is None:
        h = importlib.util.spec_from_file_location("th", os.path.join(ROOT, "tools", "test_harness.py"))
        m = importlib.util.module_from_spec(h); h.loader.exec_module(m)
        LB_CLIENT = m.LB_CLIENT
    lua = load_addon(login=False)
    lua.execute(LB_CLIENT)
    lua.execute('_charName = "Ziggu"; _srv = 20813 * 86400 + 7200; _fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    lua.execute("_optIn(true)")
    run(lua, r'''
      local D = math.floor(_srv / 86400)
      ck(S.BoardOK(D, 134, 118), "a fair time")
      ck(not S.BoardOK(D, 29, 118), "under 30 seconds")
      ck(not S.BoardOK(D, 134, 75), "fewer than 76 moves on Draw 1")
      ck(not S.BoardOK(D - 2, 134, 118), "two days old")
      ck(not S.BoardOK(D + 1, 134, 118), "tomorrow")
      ck(not S.BoardOK(D, 31, 300), "faster than a quarter second a move past the 52 Finish can play")
      local sunday = D + 1   -- (27 December 2026 is a Sunday: Expert, Draw 3)
      ck(S.BoardOK(sunday, 60, 60, sunday) and not S.BoardOK(sunday, 60, 59, sunday), "60 moves on Draw 3")
      -- field 9 round trip, after field 8 (0 when there is no Collector Level)
      local e = { n = "Ziggu-Forever", xts = _srv, x = { lv = { 1, 1, 1, 1, 1, 1, 1, 1, 1 }, g = 1000, sk = { 1, 1, 1, 1, 1, 1, 1 }, sol = { 12, 87, D, 134, 118 } } }
      local text = T.LeaderboardExtraText(e)
      ck(text and text:match(";0;12%.87%." .. D .. "%.134%.118$") and #text <= 250, "field 9 after a placeholder field 8: " .. tostring(text))
      local n, ts, x = T.LeaderboardParseExtra(text)
      ck(n == "Ziggu-Forever" and x and x.sol and x.sol[1] == 12 and x.sol[3] == D and x.sol[5] == 118 and x.fc == nil, "read back, the placeholder dropped")
      -- an older client (8 fields) reads the rest and skips field 9: its parser stops after the eighth
      local cut = text:gsub(";[%d%.]+$", "")
      local _, _, x8 = T.LeaderboardParseExtra(cut)
      ck(x8 and x8.sol == nil, "without field 9 there is no Solitaire")
      ck(T.LeaderboardParseExtra(text .. ";5.5.5") ~= nil, "a later field 10 is skipped")
      local bad = text:gsub("12%.87%.", "99.87.")
      local _, _, xb = T.LeaderboardParseExtra(bad)
      ck(xb and xb.sol == nil, "a level past 50 is refused")
      -- the store: own beats relayed, the first own sticks, bounds, old days go
      local b = T.LeaderboardBoard(true)
      b.e["alpha-forever"] = { n = "Alpha-Forever", c = "MAGE", l = 20, t = 10, a = 1, z = 1, v = "2.0.0", ts = _srv, d = true }
      b.e["bravo-forever"] = { n = "Bravo-Forever", c = "MAGE", l = 20, t = 10, a = 1, z = 1, v = "2.0.0", ts = _srv, d = true }
      b.e["charlie-forever"] = { n = "Charlie-Forever", c = "MAGE", l = 20, t = 10, a = 1, z = 1, v = "2.0.0", ts = _srv, d = true }
      local R = T.LeaderboardSolRecord
      ck(R(b, "alpha-forever", "Alpha-Forever", { 5, 1, D, 200, 120 }, false, _srv) == "added", "a relayed time is kept")
      ck(R(b, "alpha-forever", "Alpha-Forever", { 5, 1, D, 150, 110 }, true, _srv) == "added", "the player's own replaces a relayed one")
      ck(R(b, "alpha-forever", "Alpha-Forever", { 5, 1, D, 90, 100 }, true, _srv) == nil and b.sol[D]["alpha-forever"].s == 150, "the first own time sticks")
      ck(R(b, "alpha-forever", "Alpha-Forever", { 5, 1, D, 80, 100 }, false, _srv) == nil, "a relay can't better it")
      ck(R(b, "bravo-forever", "Bravo-Forever", { 5, 1, D, 20, 100 }, true, _srv) == nil, "an impossible time is refused")
      ck(R(b, "bravo-forever", "Bravo-Forever", { 5, 1, D - 3, 200, 100 }, true, _srv) == nil, "an old day is refused")
      ck(R(b, "bravo-forever", "Bravo-Forever", { 5, 1, D, 140, 130 }, true, _srv) == "added", "Bravo")
      ck(R(b, "charlie-forever", "Charlie-Forever", { 5, 1, D, 140, 100 }, true, _srv + 5) == "added", "Charlie")
      -- by a real L2 message too
      _deliver(_prefix, "L2;Bravo-Forever;" .. _srv .. ";1.1.1.1.1.1.1.1.1;1000;1.1.1.1.1.1.1;0.0.0.0.0;0.0;0;7.20." .. D .. ".60.100", "Bravo-Forever")
      ck(b.sol[D]["bravo-forever"].s == 140, "a newer L2 doesn't better the first time")
      b.e["delta-forever"] = { n = "Delta-Forever", c = "MAGE", l = 20, t = 10, a = 1, z = 1, v = "2.0.0", ts = _srv, d = true }
      _deliver(_prefix, "L2;Delta-Forever;" .. _srv .. ";1.1.1.1.1.1.1.1.1;1000;1.1.1.1.1.1.1;0.0.0.0.0;0.0;0;7.20." .. D .. ".95.101", "Delta-Forever")
      ck(b.sol[D]["delta-forever"] and b.sol[D]["delta-forever"].s == 95 and b.sol[D]["delta-forever"].d, "a player's own L2 puts their time on the board")
      _deliver(_prefix, "L2;Delta-Forever;" .. (_srv + 1) .. ";1.1.1.1.1.1.1.1.1;1000;1.1.1.1.1.1.1;0.0.0.0.0;0.0;0;7.20." .. D .. ".25.101", "Delta-Forever")
      ck(b.sol[D]["delta-forever"].s == 95, "an impossible time in a later L2 changes nothing")
      b.sol[D]["delta-forever"] = nil
      -- the board: fastest first, then fewer moves, then whoever was first; mine in it
      local s = T:SolData()
      s.level = 3; s.daily.board = { D = D, s = 300, m = 150 }
      local list = T:LeaderboardSolDaily(D)
      local names = {}
      for _, r in ipairs(list) do names[#names + 1] = (r.self and "me" or r.n) .. "=" .. r.val end
      ck(#list == 4 and list[1].n == "Charlie-Forever" and list[2].n == "Bravo-Forever" and list[3].n == "Alpha-Forever" and list[4].self,
        "fastest first, then fewer moves: " .. table.concat(names, ","))
      local best = T:SolRealmBest(D)
      ck(best and best.s == 140 and best.short, "the realm best for the side board")
      -- the own field 9
      local own = T:LeaderboardOwnExtra()
      ck(own.sol and own.sol[1] == 3 and own.sol[3] == D and own.sol[4] == 300, "my own field 9")
      -- old days go at the next load
      T.LeaderboardTest.prune(b, _srv + 3 * 86400)
      ck(b.sol[D] == nil, "old days are pruned")
      -- the level board: ties go to more wins
      b.e["alpha-forever"].x = { lv = { 1, 1, 1, 1, 1, 1, 1, 1, 1 }, g = 1, sk = { 1, 1, 1, 1, 1, 1, 1 }, sol = { 9, 10, 0, 0, 0 } }
      b.e["bravo-forever"].x = { lv = { 1, 1, 1, 1, 1, 1, 1, 1, 1 }, g = 1, sk = { 1, 1, 1, 1, 1, 1, 1 }, sol = { 9, 40, 0, 0, 0 } }
      local lv = T:LeaderboardSection("prof", "sollevel")
      ck(lv[1] and lv[1].n == "Bravo-Forever" and lv[2].n == "Alpha-Forever", "Solitaire level: ties to more wins")
      -- the account's numbers are sent by one character: the one that last won a game (and the Daily time by the
      -- one that won it); the account's other characters leave the Solitaire boards, your own row shows on each
      s.who, s.daily.board.who = T.charKey, T.charKey
      own = T:LeaderboardOwnExtra()
      ck(own.sol and not own.solHome and own.sol[3] == D, "the character that won sends field 9")
      local realKey = T.charKey
      T.charKey = "Altcat-Forever"
      own = T:LeaderboardOwnExtra()
      ck(own.sol and own.solHome and own.sol[3] == 0 and own.sol[1] == 3, "another character keeps them on its own row only")
      local e2 = { n = "Altcat-Forever", xts = _srv, x = own }
      local t2 = T.LeaderboardExtraText(e2)
      ck(not (t2 or ""):find("3%.%d+%.0%.0%.0$"), "and sends no field 9: " .. tostring(t2))
      local myList = T:LeaderboardSolDaily(D)
      local mine = 0
      for _, r in ipairs(myList) do if r.self then mine = mine + 1 end end
      ck(mine == 1, "your own Daily time still shows on the other character")
      T.charKey = realKey
      T.db.ui.lbShared = { ["bravo-forever"] = true }
      local lv2 = T:LeaderboardSection("prof", "sollevel")
      local seenBravo = false
      for _, r in ipairs(lv2) do if r.n == "Bravo-Forever" then seenBravo = true end end
      ck(not seenBravo, "a character of this account is left off the Solitaire level board")
      b.sol[D] = { ["bravo-forever"] = { n = "Bravo-Forever", s = 140, m = 130, ts = _srv, d = true } }
      local dl = T:LeaderboardSolDaily(D)
      for _, r in ipairs(dl) do ck(r.n ~= "Bravo-Forever", "and off the Daily Deal board") end
      T.db.ui.lbShared = nil
    ''')


# ---------------------------------------------------------------- fair play (the 1.9.2 review)
# Undo back to no moves still leaves a loss; the Daily Deal's first try keeps time by the realm's clock from the
# first move (window closed or not), and Quick Paws needs the seconds since the first move to be short too; every
# redeal counts for Mrglglgl, Undo or not; a Daily Deal that isn't its day's deal can't go on the board; a card at
# home isn't sent back by a double click; the test day and week resets take today's win back.
def _fairness(load_addon):
    lua = load_addon()
    run(lua, r"""
      local now = 20813 * 86400 + 3600
      GetServerTime = function() return now end
      local s = T:SolData()
      -- 1. moves, then Undo back to none, then a new game: a loss all the same
      local st, g = T:SolNewGame("classic")
      s.cnt.run, s.stats.classic.streak = 4, 4
      local played = s.stats.classic.played
      local mv = S.Moves(st)
      ck(T:SolMove("classic", S.DRAW), "a draw")
      ck(T:SolMove("classic", S.DRAW), "another draw")
      T:SolUndo("classic"); T:SolUndo("classic")
      local _, g2 = T:SolState("classic")
      ck(g2.mv == "" and g2.moved, "back to no moves, but it was played")
      T:SolNewGame("classic")
      ck(s.stats.classic.played == played + 1 and s.cnt.run == 0 and s.stats.classic.streak == 0, "Undo to the start and a new game: a loss")
      -- a game never moved in is not a loss
      played = s.stats.classic.played
      T:SolNewGame("classic")
      ck(s.stats.classic.played == played, "a game never played is no loss")
      -- the flag survives a reload (the save repair)
      local _, g3 = T:SolNewGame("hard")
      T:SolMove("hard", S.DRAW); T:SolUndo("hard")
      S.Recheck()
      local _, g4 = T:SolState("hard")
      ck(g4.moved == true, "moved is kept in the save")

      -- 2. the Daily Deal's first try: the time keeps going with the window closed
      local st5, g5 = T:SolPlayDaily()
      ck(g5.boardTry, "the first try is the board's")
      T:SolStarted("daily")
      T:SolTick("daily", 1); T:SolTick("daily", 1)
      ck(T:SolMove("daily", S.DRAW), "a move on the Daily Deal")
      ck(g5.t0 == now - 2, "the clock counts from the first move, and the seconds before it: " .. tostring(g5.t0))
      ck(T:SolBoardClock("daily"), "its clock runs whatever the window does")
      now = now + 600   -- ten minutes with the window closed
      ck(math.floor(T:SolClockNow("daily")) >= 602, "the time caught up: " .. T:SolClockNow("daily"))
      T:SolHint("daily")
      ck(math.floor(T:SolClockNow("daily")) >= 617, "a Hint still adds 15 seconds")
      -- won: the board time is the real one
      local g6 = s.games.daily
      g6.mv = g6.mv .. string.rep("SWa", 79)
      S.live.daily = nil
      local st6 = T:SolState("daily")
      for i = 1, 7 do st6.tab[i] = { down = {}, up = {} } end
      st6.stock, st6.waste, st6.f = {}, {}, { 13, 13, 13, 12 }
      st6.tab[1].up = { 52 }
      local res = T:SolWin("daily")
      ck(res and res.secs >= 617 and (not s.daily.board or s.daily.board.s >= 617), "the board gets the real time: " .. tostring(res and res.secs))
      ck(not T:SolBoardClock("daily"), "a won game's clock stops")
      -- a practice game (not the first try) still stops with the window
      local st7, g7 = T:SolNewGame("daily")
      ck(not g7.boardTry, "a restart is practice")
      T:SolStarted("daily"); T:SolMove("daily", S.DRAW)
      now = now + 600
      ck(T:SolClockNow("daily") < 5, "a practice clock waits for you")

      -- 3. Quick Paws: the clock says 100 seconds, but the first move was 10 minutes ago
      local st8, g8 = T:SolNewGame("classic")
      T:SolStarted("classic"); T:SolMove("classic", S.DRAW)
      now = now + 600
      g8.t = 100
      local u180 = s.cnt.under180
      local st9 = T:SolState("classic")
      for i = 1, 7 do st9.tab[i] = { down = {}, up = {} } end
      st9.stock, st9.waste, st9.f = {}, {}, { 13, 13, 13, 13 }
      T:SolWin("classic")
      ck(s.cnt.under180 == u180, "no Quick Paws for a game spread over 10 minutes")
      local stA, gA = T:SolNewGame("classic")
      T:SolStarted("classic"); T:SolMove("classic", S.DRAW)
      now = now + 100
      gA.t = 100
      local stB = T:SolState("classic")
      for i = 1, 7 do stB.tab[i] = { down = {}, up = {} } end
      stB.stock, stB.waste, stB.f = {}, {}, { 13, 13, 13, 13 }
      T:SolWin("classic")
      ck(s.cnt.under180 == u180 + 1, "Quick Paws for a quick game")

      -- 4. Mrglglgl: a redeal taken back with Undo still counts
      local stC, gC = T:SolNewGame("hard")
      for _ = 1, 8 do T:SolMove("hard", S.DRAW) end
      ck(T:SolMove("hard", S.REDEAL), "a redeal")
      T:SolUndo("hard")
      local stD, gD = T:SolState("hard")
      ck(stD.passes == 0 and gD.rd == 1, "the redeal still counts: " .. tostring(gD.rd))
      S.Recheck()
      local _, gE = T:SolState("hard")
      ck(gE.rd == 1, "and is kept in the save")

      -- 5. a Daily Deal record with another seed: never on the board
      s.games.daily = { seed = 12345, D = 20813, draw = 1, mv = "", t = 0, undo = 0, hint = 0, fin = 0, boardTry = true }
      S.Recheck()
      local _, gF = T:SolState("daily")
      ck(gF.void and not gF.boardTry, "an edited Daily Deal seed is kept off the board")
      local seed, _, _, draw = S.DailyDeal(20813)
      s.games.daily = { seed = seed, D = 20813, draw = draw, mv = "", t = 0, undo = 0, hint = 0, fin = 0, boardTry = true }
      S.Recheck()
      local _, gG = T:SolState("daily")
      ck(gG.boardTry and not gG.void, "the right seed keeps its try")

      -- 6. a card at home stays there
      local stH = S.New(5, 1)
      stH.f[1] = 1
      ck(S.SendTo(stH, 11, 1) == nil, "a double click on a foundation does nothing")
    """)
    # the test resets: today's win is taken back from every count; the new week lets the weekly 5 pay again
    run(lua, r"""
      local now = 20813 * 86400 + 3600
      GetServerTime = function() return now end
      local s = T:SolData()
      local d = s.daily
      local today = S.Day()
      local wk = tostring(S.Week(today))
      d.won[today] = true; d.wins = 7; d.weekWins[wk] = 5; d.lastWonD = today; d.streak = 3; d.days = 9; d.lastPlayedD = today
      d.paidD = today; d.weekPaid = S.Week(today) + 100000
      s.cnt.lossD, s.cnt.lossN = today, 10
      for k, fn in pairs(T.TEST_DAY_RESETS) do if k == "solitaire_daily" then fn(T) end end
      ck(not d.won[today] and d.wins == 6 and d.weekWins[wk] == 4 and d.streak == 2 and d.lastWonD == today - 1 and d.days == 8,
        "the day reset takes today's win back")
      ck(s.cnt.lossN == 0 and d.paidD < today, "and the day's caps start over")
      ck(T.TEST_WEEK_RESETS.solitaire_week, "a week reset is registered")
      T.TEST_WEEK_RESETS.solitaire_week(T)
      ck(d.weekWins[wk] == nil and d.weekPaid < S.Week(today) + 100000, "the week reset lets the weekly 5 pay again")
    """)
