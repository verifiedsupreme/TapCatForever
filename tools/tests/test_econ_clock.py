# 1.9.0 economy: weeks and days by the server's clock.
# - The quest week, the Weekly Commissions and the Faire Week punch card follow the realm's weekly reset on the
#   server's clock and only move forward: moving the computer's clock forward or back, or changing its time
#   zone, never gives a new weekly, board or card. Without a server clock (never in game) a clock moved back
#   gives nothing either.
# - Dailies (the bounty list, Silas's Purse, the free reroll, the login treat) follow the server's day: a moved
#   computer clock gives nothing, and switching time zones back and forth gives no extra days.
# - At the patch the saved week key ("YYYYMMDD", the computer's Tuesday) carries over: the first login keeps
#   this week's weekly, Commissions and punch card, and an unclaimed weekly of this week made under the old
#   rules is raised to 50,000 (a claimed one keeps what it paid; one from an older week is paid as it was).
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

# the server's clock and the realm's weekly reset (Tuesday 15:00 UTC), and the computer's clock and time zone
CLOCKS = r'''
  local W, D = 7 * 86400, 86400
  local RESET = 5 * D + 15 * 3600
  _econ = _econ or { realTime = time, realDate = date, realGST = GetServerTime, realC = C_DateAndTime }
  local E = _econ
  E.srv = E.srv or 2000000000
  E.clock, E.tz = E.srv, 0
  GetServerTime = function() return E.srv end
  C_DateAndTime = { GetSecondsUntilWeeklyReset = function()
    local start = math.floor((E.srv - RESET) / W) * W + RESET
    return start + W - E.srv
  end }
  time = function(t) if t then return E.realTime(t) end return E.clock end
  date = function(f, t) return E.realDate(f, (t or E.clock) + E.tz) end
  function _econRestore() time, date, GetServerTime, C_DateAndTime = E.realTime, E.realDate, E.realGST, E.realC end
'''

HEAD = r'''
  local T = TapCatForever
  local F = T.FAIRE
  local db = T.db
  local E = _econ
  local W, D = 7 * 86400, 86400
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local function finishAll() for _, x in ipairs(db.quests.daily) do x.base = T.QUEST_COUNTERS[x.counter](db) - x.goal; x.char, x.others = nil, nil end end
  local function claimAll() for _, x in ipairs(db.quests.daily) do T:ClaimQuest(x) end end
'''
TAIL = r'''
  return table.concat(fails, "\n")'''


def check(seed, load_addon):
    fails = []

    def run(lua, code):
        r = lua.execute(HEAD + code + TAIL)
        if r:
            fails.extend(r.split("\n"))

    lua = load_addon(login=False)
    lua.execute("math.randomseed(%d)" % (seed % 2147483647))
    # a Wednesday, 18:00 UTC
    lua.execute("_econ = { realTime = time, realDate = date, realGST = GetServerTime, realC = C_DateAndTime, srv = 2000000000 + 0 }")
    lua.execute(r'''
      local wed = _econ.realTime({ year = 2033, month = 6, day = 8, hour = 18 })
      _econ.srv = wed
    ''')
    lua.execute(CLOCKS)
    lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    lua.execute("TapCatForever:SetClass('MAGE')")

    # ---------------------------------------------------------------- the week: the realm's reset, only forward
    run(lua, r'''
      local wk = T.QuestWeekKey()
      ck(E.realDate("!%w %H", wk) == "2 15", "the week starts at the realm's reset (Tuesday 15:00 UTC): " .. E.realDate("!%a %H:%M", wk))
      ck(wk <= E.srv and E.srv < wk + W, "this week")
      ck(T.QuestWeekKey() == T.ExchangeWeekKey(), "the same week as the Goldsmith's Exchange")
      db.quests.week = ""; T:EnsureQuests()
      local q = db.quests
      ck(q.week == wk, "a new week saves the realm's week start")
      ck(T:PickWeekly("Tireless Tapper"), "picked")
      local w = q.weekly[1]
      local c = T:CommissionState()
      local marker = { tpl = 1, tier = 1, parts = {} }
      T:CommissionBoard(true)
      c.list = { marker }
      local p = T:FairePunch(); p.n = 3
      local list = q.daily
      local function same(what, day)
        T:EnsureQuests(); T:CommissionBoard(true)
        ck(q.weekly[1] == w and q.week == wk, what .. ": the same weekly")
        ck(c.list[1] == marker and c.week == wk, what .. ": the same Commissions")
        ck(T:FairePunch().n == 3 and T:FaireState().punch.week == wk, what .. ": the same punch card")
        if day then ck(q.daily == list, what .. ": the same bounties") end
      end
      -- the computer's clock and time zone don't count
      for _, s in ipairs({ W, -W, 3 * W, -3 * W, 30 * D, -400 * D, 0 }) do
        E.clock = E.srv + s
        same("computer clock " .. (s / D) .. " days", true)
      end
      for _, tz in ipairs({ 14 * 3600, -12 * 3600, 14 * 3600, -12 * 3600, 0 }) do
        E.tz = tz
        same("time zone " .. (tz / 3600))
      end
      E.clock, E.tz = E.srv, 0
      -- the server's clock: a few days on is the same week, the next reset is a new one
      E.srv = wk + W - 60
      same("a minute before the reset")
      local c0 = db.coins
      E.srv = wk + W + 60
      T:EnsureQuests(); T:CommissionBoard(true)
      ck(q.week == wk + W and q.weekly[1] == nil, "the realm's reset: a new week with the picker")
      ck(c.week == wk + W and c.list[1] ~= marker, "a new Commissions board")
      ck(T:FairePunch().n == 0 and T:FaireState().punch.last.n == 3, "a new punch card, the old one kept")
      -- and the server's clock never goes back, but a saved week never moves back either
      E.srv = wk + 3 * D
      T:EnsureQuests(); T:CommissionBoard(true)
      ck(q.week == wk + W and c.week == wk + W and T:FaireState().punch.week == wk + W, "a week never moves back")
      E.srv = wk + W + 2 * D
    ''')

    # ---------------------------------------------------------------- no server clock: a clock moved back gives nothing
    run(lua, r'''
      local q = db.quests
      if not q.weekly[1] then T:PickWeekly("Tireless Tapper") end
      local w, wk = q.weekly[1], q.week
      local c = T:CommissionState()
      local cl = c.list
      GetServerTime, C_DateAndTime = nil, nil
      for _, s in ipairs({ -W, -3 * W, -D }) do
        E.clock = E.srv + s
        T:EnsureQuests(); T:CommissionBoard(true)
        ck(q.weekly[1] == w and q.week == wk and c.list == cl and T:FaireState().punch.week == wk, "no server clock, a clock moved back " .. (s / D) .. " days: nothing new")
      end
      GetServerTime = function() return E.srv end
      C_DateAndTime = { GetSecondsUntilWeeklyReset = function()
        local R = 5 * D + 15 * 3600
        local start = math.floor((E.srv - R) / W) * W + R
        return start + W - E.srv
      end }
      E.clock = E.srv
    ''')

    # ---------------------------------------------------------------- dailies by the server's day
    run(lua, r'''
      local q = db.quests
      local b = T:FaireBountyState()
      -- noon UTC on a new server day
      E.srv = math.floor(E.srv / D) * D + D + 12 * 3600
      E.clock = E.srv
      T:EnsureQuests()
      local list = q.daily
      finishAll(); claimAll()
      ck(T:FairePurseGiven(), "today's Purse")
      T:CheckDaily()
      local purses, treat, coins = b.purses, db.daily.last, db.coins
      -- the computer's clock moved forward and back a day, a week: no new list, Purse, reroll or treat
      b.freeDay = T.FaireServerDay()
      for _, s in ipairs({ D, -D, W, -W, 2 * D, -2 * D, 0 }) do
        E.clock = E.srv + s
        T:EnsureQuests(); T:CheckDaily(); finishAll(); claimAll()
        ck(q.daily == list and b.purses == purses, "computer clock " .. (s / D) .. " days: no new bounties or Purse")
        ck(T:BountyRerollCost() > 0, "computer clock " .. (s / D) .. " days: no free reroll")
        ck(db.daily.last == treat and db.coins == coins, "computer clock " .. (s / D) .. " days: no login treat")
      end
      E.clock = E.srv
      -- switching time zones back and forth (at 11:00 UTC, UTC+14 is two days ahead of UTC-12): at most the
      -- one day a far-east zone is already in, never more
      E.srv = math.floor(E.srv / D) * D + 11 * 3600; E.clock = E.srv
      local lists, seen, done0 = 0, { [q.daily] = true }, db.stats.questsDone or 0
      for k = 1, 10 do
        E.tz = (k % 2 == 1) and 14 * 3600 or -12 * 3600
        T:EnsureQuests(); finishAll(); claimAll(); T:CheckDaily()
        if not seen[q.daily] then seen[q.daily] = true; lists = lists + 1 end
      end
      E.tz = 0
      ck(lists <= 1, "ten time zone switches give at most one bounty list ahead: " .. lists)
      ck((db.stats.questsDone or 0) - done0 <= 3, "and at most its three bounties: " .. ((db.stats.questsDone or 0) - done0))
      ck(b.purses <= purses + 1, "ten time zone switches give at most one Purse ahead: " .. (b.purses - purses))
      -- that day ahead is not extra: the next server day gives nothing more
      local after = b.purses
      E.srv = E.srv + D; E.clock = E.srv
      T:EnsureQuests(); finishAll(); claimAll()
      local two = b.purses - purses
      E.srv = E.srv + D; E.clock = E.srv
      T:EnsureQuests(); finishAll(); claimAll()
      ck(b.purses - purses == 2, "over two server days: two Purses in all, whatever the time zone did: " .. (b.purses - purses))
      -- the server's next day: a new list, its Purse and the login treat
      local t0 = db.daily.last
      E.srv = E.srv + D; E.clock = E.srv
      T:CheckDaily()
      ck(db.daily.last ~= t0 and db.daily.last == T.FaireServerDay(), "the server's next day gives the login treat")
    ''')

    if fails:
        raise AssertionError("econ clock:\n  " + "\n  ".join(fails))

    # ---------------------------------------------------------------- the patch: the old week key carries over
    def patch(save_lua, check_lua):
        old = load_addon(login=False)
        old.execute("_econ = { realTime = time, realDate = date, realGST = GetServerTime, realC = C_DateAndTime }")
        old.execute(r'''
          _econ.srv = _econ.realTime({ year = 2033, month = 6, day = 9, hour = 18 })   -- a Thursday
        ''')
        old.execute(CLOCKS)
        old.execute(save_lua)
        old.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
        r = old.execute(HEAD + check_lua + TAIL)
        if r:
            fails.extend(r.split("\n"))
        old.execute("_econRestore()")

    # this week's key, the old way: the Tuesday by the computer's calendar ("20330607")
    SAVE = r'''
      local E = _econ
      local tue = E.realDate("%%Y%%m%%d", E.srv - 2 * 86400)
      local lastTue = E.realDate("%%Y%%m%%d", E.srv - 9 * 86400)
      local wk = %s
      TapCatForeverDB = {
        quests = { day = "", week = wk, v = 2, daily = {},
          weekly = { { name = "Dungeon Delver", desc = "Defeat 100 Adventure bosses this week.", counter = "bosses", goal = 100,
            reward = 800, icon = "x", base = 0, claimed = %s, key = "strong", kind = "weekly", tickets = 50 } } },
        commissions = { week = wk, seals = 5, list = { { tpl = 1, tier = 1, parts = {} } } },
        faire = { punch = { week = wk, n = 3 } },
      }
    '''
    patch(SAVE % ("tue", "false"), r'''
      local q = db.quests
      local w = q.weekly[1]
      ck(type(q.week) == "number" and T.QuestSameWeek(q.week, T.QuestWeekKey()), "the old key carries over as this week")
      ck(w and w.name == "Dungeon Delver" and not w.claimed, "this week's weekly is kept, not rolled again")
      ck(w and w.reward == 50000 and w.flat, "and raised to 50,000: " .. tostring(w and w.reward))
      ck(not T:PickWeekly("Tireless Tapper"), "it counts as this week's pick")
      local c = T:CommissionState()
      T:CommissionBoard(true)
      ck(#c.list >= 1 and c.list[1].tpl == 1 and type(c.week) == "number", "this week's Commissions are kept")
      ck(T:FairePunch().n == 3, "this week's punch card keeps its 3 stamps")
      -- finished, it pays the new amount once
      for _, cd in pairs(db.classData) do cd.adv.bossKills = (cd.adv.bossKills or 0) + 100 end
      local c0 = db.coins
      ck(T:ClaimQuest(w) and db.coins == c0 + 50000, "the raised weekly pays 50,000")
      ck(not T:ClaimQuest(w), "once")
      -- the next realm reset starts a new week
      E.srv = T.QuestWeekKey() + 7 * 86400 + 60
      T:EnsureQuests()
      ck(q.weekly[1] == nil, "the next reset brings the picker")
    ''')
    # already claimed this week under the old rules: it stays as it was, no pick until next week
    patch(SAVE % ("tue", "true"), r'''
      local w = db.quests.weekly[1]
      ck(w and w.claimed and w.reward == 800, "a claimed weekly keeps what it paid")
      ck(not T:PickWeekly("Tireless Tapper"), "and no second weekly this week")
    ''')
    # a Tuesday morning before the realm's reset: the computer's Tuesday is already the new key
    patch(r'''
      _econ.srv = _econ.realTime({ year = 2033, month = 6, day = 14, hour = 10 })   -- Tuesday 10:00, reset at 15:00
      _econ.clock = _econ.srv
    ''' + (SAVE % ("tue", "false")).replace("E.srv - 2 * 86400", "E.srv"), r'''
      local q = db.quests
      ck(q.weekly[1] and q.weekly[1].name == "Dungeon Delver" and q.weekly[1].reward == 50000, "Tuesday before the reset: the weekly is kept and raised")
      E.srv = E.srv + 6 * 3600                        -- the realm's reset passes: still the week it started
      T:EnsureQuests()
      ck(q.weekly[1] and q.weekly[1].name == "Dungeon Delver", "the same week after today's reset (it began at midnight)")
      E.srv = E.srv + 7 * 86400
      T:EnsureQuests()
      ck(q.weekly[1] == nil, "a week later: the picker")
    ''')
    # last week's key: a new week, the old weekly paid as it was if finished
    patch(SAVE % ("lastTue", "false"), r'''
      local q = db.quests
      ck(q.weekly[1] == nil and T.QuestSameWeek(q.week, T.QuestWeekKey()), "an older week: a new week with the picker")
      local c = T:CommissionState()
      T:CommissionBoard(true)
      ck(type(c.week) == "number" and T.QuestSameWeek(c.week, T.QuestWeekKey()), "and a new Commissions week")
      ck(T:FairePunch().n == 0, "and a new punch card")
    ''')

    if fails:
        raise AssertionError("econ clock:\n  " + "\n  ".join(fails))
    lua.execute("_econRestore()")
    print("econ clock section (the realm's week for the weekly, Commissions and punch card, only forward; computer clock and time zone "
          "never give a new week or day; bounties, Purse, reroll and login treat by the server's day; the old week key carries over "
          "at the patch, an unclaimed weekly raised to 50,000): all checks passed")
