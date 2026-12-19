# 1.9.1: weekly quests have three tiers, and each pays when it is reached (Quests.lua TCF.WEEKLY_TIERS,
# UI_FaireBounties.lua's picker and the weekly row).
# - Goals: Tireless Tapper 50,000 / 100,000 / 160,000 taps, Adventurer's Week 7 / 14 / 36 hours (advWeek: at most 6
#   hours a server day count), Faire Regular 4 / 6 / 7 Purses, Master Artisan 20 / 40 / 75 orders (ordersWeek: at
#   most 12 a server day count), Claim Foreman a crate, then two half crates.
# - Pay: 40,000 TapCoins, 25 Prize Tickets and a Strongbox; then 10,000, 25 and a Strongbox; then 20,000, 50 and
#   a Heroic Cache (40,000 / 50,000 / 70,000 in all). Claim pays every tier reached at once; the reset pays the
#   reached tiers nobody claimed; the Quest-Giver Cat roll comes once, with the first tier.
# - A weekly picked under 1.9.0 keeps its progress and its deal as tier 1 (claimed if it was); tiers 2 and 3 open.
#   Adventurer's Week and Master Artisan move to their day-capped counters with the progress they had.
# - The picker shows the three tiers of every choice; the row shows "Tier 2 of 3: 61,240 / 100,000 taps" over a bar
#   marked at the tiers, Claim while a tier waits.
# - Boosts: Weekly: next tier, Weekly: fresh day for hours and orders, and New day resets the days' caps.
import os

HEAD = r'''
  local T = TapCatForever
  local db = T.db
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local function clean(s, what)
    s = tostring(s or "")
    ck(not s:find("!", 1, true), what .. ": no exclamation marks: " .. s)
    ck(not s:find("\226\128\148", 1, true), what .. ": no em dashes: " .. s)
    ck(not s:lower():find("test mode", 1, true), what .. ": never mentions test mode: " .. s)
    ck(not s:find("%d%d%d%d") or s:find("%d,%d%d%d") or s:find("|T") or s:find("^%d%d%d%d%d%d%d%d$"), what .. ": commas in numbers: " .. s)
  end
  local function tickets() return T:FaireState().tickets end
  local function newWeek() db.quests.week = ""; T:EnsureQuests() end
  local printed = {}
  local realPrint, realRoll = T.Print, T.RollSkinSource
  T.Print = function(self, msg, ...) printed[#printed + 1] = tostring(msg); return realPrint(self, msg, ...) end
  T.RollSkinSource = nil
  local realBreak = BreakUpLargeNumbers
  BreakUpLargeNumbers = nil   -- (the game's own puts in commas; the mock's doesn't)
  local function said(s) for i = #printed, 1, -1 do if printed[i]:find(s, 1, true) then return printed[i] end end return "" end
'''
TAIL = r'''
  BreakUpLargeNumbers = realBreak
  T.Print, T.RollSkinSource = realPrint, realRoll
  return table.concat(fails, "\n")'''


def check(seed, load_addon):
    fails = []

    def run(lua, code):
        r = lua.execute(HEAD + code + TAIL)
        if r:
            fails.extend(r.split("\n"))

    lua = load_addon()
    lua.execute("math.randomseed(%d)" % (seed % 2147483647))
    lua.execute("TapCatForever:SetClass('MAGE'); TapCatForever.db.ui.chat = true")

    # ---------------------------------------------------------------- the tiers and their pay
    run(lua, r'''
      local W = T.WEEKLY_TIERS
      ck(#W == 3, "three tiers")
      ck(W[1].coins == 40000 and W[1].tickets == 25 and W[1].chest == "strong", "tier 1: 40,000, 25 tickets, a Strongbox")
      ck(W[2].coins == 10000 and W[2].tickets == 25 and W[2].chest == "strong", "tier 2: 10,000 more, 25 tickets, a Strongbox")
      ck(W[3].coins == 20000 and W[3].tickets == 50 and W[3].chest == "heroic", "tier 3: 20,000 more, 50 tickets, a Heroic Cache")
      ck(W[1].coins < 50000 and W[1].coins + W[2].coins == 50000 and W[1].coins + W[2].coins + W[3].coins == 70000, "40,000 / 50,000 / 70,000 in all (1.9.0: 50,000)")
      local all = {}
      for _, w in ipairs(T.QUEST_TEMPLATES.weekly) do all[w[1]] = w end
      local function goals(n) local g = all[n] and all[n][4] or {}; return table.concat(g, "/") end
      ck(goals("Tireless Tapper") == "50000/100000/160000", "Tireless Tapper: " .. goals("Tireless Tapper"))
      ck(goals("Adventurer's Week") == (7 * 3600) .. "/" .. (14 * 3600) .. "/" .. (36 * 3600) and all["Adventurer's Week"][3] == "advWeek", "Adventurer's Week: 7 / 14 / 36 hours on advWeek")
      ck(goals("Faire Regular") == "4/6/7", "Faire Regular: 4 / 6 / 7 Purses")
      ck(goals("Master Artisan") == "20/40/75" and all["Master Artisan"][3] == "ordersWeek", "Master Artisan: 20 / 40 / 75 orders on ordersWeek")
      ck(goals("Claim Foreman") == "1/2/3", "Claim Foreman: three crates")
      for n, w in pairs(all) do
        ck(#w[4] == 3 and w[4][1] < w[4][2] and w[4][2] <= w[4][3], n .. ": three growing goals")
      end
      -- tier 1 is more than a heavy session (the developer taps 25,000 in one) and Adventure can't fill it in a day
      ck(all["Tireless Tapper"][4][1] >= 2 * 25000, "tier 1 taps: two heavy sessions or more")
      ck(all["Adventurer's Week"][4][1] > T.ADV_WEEK_DAY_CAP and T.ADV_WEEK_DAY_CAP == 6 * 3600, "tier 1 hours: more than a day's cap (6 hours)")
      ck(all["Adventurer's Week"][4][3] <= 7 * T.ADV_WEEK_DAY_CAP, "tier 3 hours fit in a week of capped days")
      -- (a heavy player taps a 25,000 session a day: tier 3 is one on 6 or 7 days)
      ck(all["Tireless Tapper"][4][3] > 6 * 25000 and all["Tireless Tapper"][4][3] <= 7 * 25000, "tier 3 taps: a heavy session on 6 or 7 days")
      -- work orders: every crafting cat has a board, so a day counts 12 at most; tier 1 takes two days or more
      ck(T.ORDERS_WEEK_DAY_CAP == 12 and all["Master Artisan"][4][1] > T.ORDERS_WEEK_DAY_CAP and all["Master Artisan"][4][3] <= 7 * T.ORDERS_WEEK_DAY_CAP, "orders: 12 a day at most, tier 1 more than a day's")
    ''')

    # ---------------------------------------------------------------- claiming tier by tier, and several at once
    run(lua, r'''
      newWeek()
      local ok, w = T:PickWeekly("Tireless Tapper")
      ck(ok and T.QuestTiered(w) and w.tiersDone == 0 and w.goal == 50000 and w.reward == 40000 and w.tickets == 25 and w.key == "strong", "picked on tier 1")
      ck(printed[#printed]:find("tier 1 of 3", 1, true), "the pick says it has tiers: " .. tostring(printed[#printed]))
      clean(printed[#printed], "pick line")
      db.taps = db.taps + 49999
      ck(not T:ClaimQuest(w), "one tap short of tier 1")
      local st = T:WeeklyTierState(w)
      ck(st.work == 1 and st.ready == 0 and st.prog == 49999 and st.goal == 50000 and st.bar > 0.99 and st.bar < 1, "tier 1 nearly full: " .. st.bar)
      db.taps = db.taps + 1
      ck(T:QuestsReady() >= 1, "a reached tier counts as ready")
      local c0, t0, sb, hc = db.coins, tickets(), T:ChestsOf("strong"), T:ChestsOf("heroic")
      ck(T:ClaimQuest(w), "tier 1 claimed")
      ck(db.coins == c0 + 40000 and tickets() == t0 + 25 and T:ChestsOf("strong") == sb + 1, "tier 1 pays 40,000, 25 tickets and a Strongbox")
      ck(not w.claimed and w.tiersDone == 1 and w.goal == 100000 and w.reward == 10000 and w.desc == "Tap 100,000 times this week.", "on to tier 2: " .. tostring(w.desc))
      local line = said("tier 1 of 3. +")
      ck(line:find("Tireless Tapper", 1, true) and line:find("40,000", 1, true), "the claim line: " .. line)
      clean(line, "claim line")
      ck(not T:ClaimQuest(w), "nothing more until tier 2")
      -- the example on the row: 61,240 of 100,000
      db.taps = db.taps + 11240
      st = T:WeeklyTierState(w)
      ck(st.work == 2 and st.prog == 61240 and st.goal == 100000 and math.abs(st.bar - (1 + 11240 / 50000)) < 1e-6, "tier 2: 61,240 / 100,000, the bar a third and a bit")
      -- past tier 3 at once: one claim pays tiers 2 and 3
      db.taps = db.taps + 300000
      st = T:WeeklyTierState(w)
      ck(st.ready == 2 and st.prog == 160000, "two tiers wait (progress stops at the last goal)")
      c0, t0, sb = db.coins, tickets(), T:ChestsOf("strong")
      ck(T:ClaimQuest(w), "tiers 2 and 3 claimed")
      ck(db.coins == c0 + 30000 and tickets() == t0 + 75 and T:ChestsOf("strong") == sb + 1 and T:ChestsOf("heroic") == hc + 1, "they pay 30,000, 75 tickets, a Strongbox and a Heroic Cache")
      ck(w.claimed and w.tiersDone == 3 and T:WeeklyTierState(w).done == 3, "the weekly is done")
      ck(said("tiers 2 to 3 of 3") ~= "", "the claim line names both")
      c0 = db.coins
      ck(not T:ClaimQuest(w) and db.coins == c0, "nothing after the last tier")
      ck(not T:PickWeekly("Faire Regular"), "and no second weekly that week")
    ''')

    # ---------------------------------------------------------------- the reset pays what was reached
    run(lua, r'''
      newWeek()
      T:PickWeekly("Tireless Tapper")
      local w = db.quests.weekly[1]
      db.taps = db.taps + 120000
      local c0, t0 = db.coins, tickets()
      newWeek()
      ck(w.tiersDone == 2 and not w.claimed and db.coins >= c0 + 50000 and tickets() == t0 + 50, "tiers 1 and 2 paid at the reset, not tier 3")
      ck(db.quests.weekly[1] == nil, "a new week waits for a pick")
      -- one tier claimed by hand, the next at the reset
      T:PickWeekly("Tireless Tapper")
      w = db.quests.weekly[1]
      db.taps = db.taps + 50000
      T:ClaimQuest(w)
      db.taps = db.taps + 50000
      c0 = db.coins
      newWeek()
      ck(w.tiersDone == 2 and db.coins >= c0 + 10000, "tier 2 at the reset after tier 1 by hand")
      -- the Quest-Giver Cat roll: once a week, with the first tier
      local rolls = 0
      T.RollSkinSource = function() rolls = rolls + 1 end
      T:PickWeekly("Tireless Tapper")
      w = db.quests.weekly[1]
      db.taps = db.taps + 50000; T:ClaimQuest(w)
      db.taps = db.taps + 200000; T:ClaimQuest(w)
      ck(rolls == 1, "one Quest-Giver Cat roll a week: " .. rolls)
      T.RollSkinSource = nil
    ''')

    # ---------------------------------------------------------------- Adventurer's Week: 6 hours a server day
    run(lua, r'''
      local realGST = GetServerTime
      local srv = 2000000000
      GetServerTime = function() return srv end
      local st = db.stats
      st.advWeekDay, st.advWeekToday = nil, nil
      local f0, w0 = tonumber(st.advFight) or 0, tonumber(st.advWeek) or 0
      newWeek()
      ck(T:PickWeekly("Adventurer's Week"), "picked")
      local w = db.quests.weekly[1]
      ck(w.counter == "advWeek" and w.desc == "Fight in Adventure for 7 hours this week.", "counts advWeek: " .. tostring(w.desc))
      for _ = 1, 10 * 60 do T:QuestAdvWeekTick(60) end   -- ten hours of fighting in one day
      ck(math.abs((st.advWeek - w0) - 6 * 3600) < 1, "only 6 hours count on one day: " .. (st.advWeek - w0) / 3600)
      ck(T:QuestProgress(w) == 6 * 3600, "the quest has 6 hours")
      -- the clock moved back a day doesn't open the day again
      srv = srv - 86400
      for _ = 1, 60 do T:QuestAdvWeekTick(60) end
      ck(math.abs((st.advWeek - w0) - 6 * 3600) < 1, "a clock moved back counts nothing more")
      srv = srv + 2 * 86400
      for _ = 1, 60 do T:QuestAdvWeekTick(60) end
      ck(math.abs((st.advWeek - w0) - 7 * 3600) < 1, "the next server day counts again: " .. (st.advWeek - w0) / 3600)
      ck(T:QuestProgress(w) >= w.goal and T:ClaimQuest(w), "7 hours: tier 1")
      ck(T.QuestProgressText(w, T:QuestProgress(w)) == "7 / 14 hours", "tier 2 in hours: " .. T.QuestProgressText(w, T:QuestProgress(w)))
      -- the Adventure tick feeds it (AdvTick calls QuestAdvWeekTick)
      ck(T.QUEST_COUNTERS.advWeek(db) == st.advWeek, "the counter reads advWeek")
      -- the day's cap is the test tools' too
      db.ui.testMode = true
      ck(T.TEST_DAY_RESETS and T.TEST_DAY_RESETS.advweek, "New day resets the day's cap")
      st.ordersWeekToday = 5
      ck(T:TestBoost("advweekday") and st.advWeekToday == 0 and st.ordersWeekToday == 0, "Weekly: fresh day boost (hours and orders)")
      st.advWeekToday, st.ordersWeekToday = 3600, 5
      T.TEST_DAY_RESETS.advweek(T)
      ck(st.advWeekToday == 0 and st.ordersWeekToday == 0, "New day starts both caps over")
      db.ui.testMode = false
      GetServerTime = realGST
    ''')

    # ---------------------------------------------------------------- Faire Regular and Master Artisan by their own counts
    run(lua, r'''
      local pickCheck = T.WEEKLY_PICK_CHECK; T.WEEKLY_PICK_CHECK = {}
      newWeek()
      ck(T:PickWeekly("Faire Regular"), "Faire Regular picked")
      local w = db.quests.weekly[1]
      local b = T:FaireBountyState()
      b.purses = b.purses + 6
      local st = T:WeeklyTierState(w)
      ck(st.ready == 2 and st.work == 3 and st.prog == 6 and st.goal == 7, "6 Purses: tiers 1 and 2 wait, the 7th for tier 3")
      local c0 = db.coins
      ck(T:ClaimQuest(w) and db.coins == c0 + 50000, "6 Purses: 50,000 (1.9.0's pay for 4)")
      b.purses = b.purses + 1
      ck(T:ClaimQuest(w) and w.claimed, "7 Purses: tier 3")
      T.QUEST_COUNTER_OPEN.ordersFilled = function() return true end
      newWeek()
      ck(T:PickWeekly("Master Artisan"), "Master Artisan picked")
      w = db.quests.weekly[1]
      ck(w.goals[1] == 20 and w.desc == "Fill 20 work orders this week." and w.counter == "ordersWeek", "20 orders first, on ordersWeek")
      -- at most 12 orders count on one server day, and the next day counts again
      local realGST = GetServerTime
      local srv = 2100000000
      GetServerTime = function() return srv end
      local s = db.stats
      s.ordersWeekDay, s.ordersWeekToday = nil, nil
      for _ = 1, 20 do T:QuestOrderTick() end
      ck(T:QuestProgress(w) == 12, "20 orders in one day count 12: " .. T:QuestProgress(w))
      srv = srv - 86400
      T:QuestOrderTick()
      ck(T:QuestProgress(w) == 12, "a clock moved back counts nothing more")
      srv = srv + 2 * 86400
      for _ = 1, 8 do T:QuestOrderTick() end
      ck(T:QuestProgress(w) == 20 and T:ClaimQuest(w), "the next day: 20, tier 1")
      GetServerTime = realGST
      T.QUEST_COUNTER_OPEN.ordersFilled = nil
      T.WEEKLY_PICK_CHECK = pickCheck
    ''')

    # ---------------------------------------------------------------- a 1.9.0 weekly carried over
    run(lua, r'''
      local function v190(t)
        newWeek()
        local base = { flat = true, picked = true, kind = "weekly", key = "strong", tickets = 50, reward = 50000, claimed = false, tier = 1, icon = "x" }
        for k, v in pairs(t) do base[k] = v end
        db.quests.weekly = { base }
        T:EnsureQuests()
        return db.quests.weekly[1]
      end
      -- unclaimed, part done: its progress and its deal stay as tier 1
      local w = v190({ name = "Tireless Tapper", desc = "Tap 25,000 times this week.", counter = "taps", goal = 25000, base = db.taps - 20000 })
      ck(T.QuestTiered(w) and w.v191 and w.tiersDone == 0 and w.goals[1] == 25000 and w.goals[2] == 100000 and w.goals[3] == 160000, "tiered: 25,000 / 100,000 / 160,000")
      ck(T:QuestProgress(w) == 20000 and w.reward == 50000 and w.tickets == 50, "its 20,000 taps and its 50,000 kept")
      db.taps = db.taps + 5000
      local c0, t0 = db.coins, tickets()
      ck(T:ClaimQuest(w) and db.coins == c0 + 50000 and tickets() == t0 + 50, "tier 1 pays 1.9.0's 50,000 and 50 tickets")
      ck(w.tiersDone == 1 and w.goal == 100000 and w.reward == 10000, "then tier 2: 100,000 for 10,000: " .. tostring(w.tiersDone) .. " " .. tostring(w.goal) .. " " .. tostring(w.reward))
      -- claimed under 1.9.0: tier 1 is claimed, tiers 2 and 3 open
      w = v190({ name = "Tireless Tapper", desc = "Tap 25,000 times this week.", counter = "taps", goal = 25000, base = db.taps - 30000, claimed = true })
      ck(w.tiersDone == 1 and not w.claimed and w.goal == 100000 and w.desc == "Tap 100,000 times this week.", "a claimed 1.9.0 weekly: tier 1 done, tier 2 open")
      c0 = db.coins
      ck(not T:ClaimQuest(w) and db.coins == c0, "nothing paid twice")
      db.taps = db.taps + 70000
      ck(T:ClaimQuest(w) and db.coins == c0 + 10000, "tier 2 pays 10,000")
      -- Adventurer's Week moves to advWeek (6 hours a day at most) with the hours it had on advFight
      local f = tonumber(db.stats.advFight) or 0
      w = v190({ name = "Adventurer's Week", desc = "Fight in Adventure for 6 hours this week.", counter = "advFight", goal = 21600, base = f - 3600, unit = 3600, unitName = "hours" })
      ck(w.counter == "advWeek" and w.goals[1] == 21600 and w.goals[2] == 14 * 3600 and T:QuestProgress(w) == 3600, "Adventurer's Week: 6 hours, then 14 and 36, on advWeek: " .. tostring(w.counter) .. " " .. T:QuestProgress(w))
      local realGST = GetServerTime
      local srv = 2200000000
      GetServerTime = function() return srv end
      db.stats.advWeekDay, db.stats.advWeekToday = nil, nil
      db.stats.advFight = f + 30 * 3600   -- (fight time on the old counter no longer counts)
      for _ = 1, 30 * 60 do T:QuestAdvWeekTick(60) end   -- thirty hours in one server day
      ck(T:WeeklyTierState(w).prog == 7 * 3600, "the old hour plus 6 capped hours: " .. T:WeeklyTierState(w).prog / 3600)
      local c1 = db.coins
      ck(T:ClaimQuest(w) and db.coins == c1 + 50000 and w.tiersDone == 1, "its tier 1 pays the 1.9.0 deal")
      srv = srv + 86400
      for _ = 1, 8 * 60 do T:QuestAdvWeekTick(60) end
      ck(T:QuestProgress(w) == 13 * 3600 and not T:ClaimQuest(w), "the next day 6 more, short of tier 2: " .. T:QuestProgress(w) / 3600)
      GetServerTime = realGST
      -- Master Artisan moves to ordersWeek the same way, a claimed one too
      local realOpen = T.QUEST_COUNTER_OPEN.ordersFilled
      T.QUEST_COUNTER_OPEN.ordersFilled = function() return true end
      local o = T.QUEST_COUNTERS.ordersFilled(db)
      w = v190({ name = "Master Artisan", desc = "Fill 15 work orders this week.", counter = "ordersFilled", goal = 15, base = o - 16, claimed = true })
      ck(w.counter == "ordersWeek" and w.tiersDone == 1 and w.goal == 40 and T:QuestProgress(w) == 16, "Master Artisan: its 16 orders kept on ordersWeek, tier 1 done: " .. tostring(w.counter) .. " " .. T:QuestProgress(w))
      T.QUEST_COUNTER_OPEN.ordersFilled = realOpen
      -- a weekly no longer offered stays as it was
      w = v190({ name = "Dungeon Delver", desc = "Defeat 100 Adventure bosses this week.", counter = "bosses", goal = 100, base = 0 })
      ck(w and not T.QuestTiered(w) and w.goal == 100, "a weekly with no tiers today stays one tier")
      -- the row reads all of them
      T:ToggleWindow()
      local win = T.window
      win:SelectTab(win.TAB_QUESTS)
      win:RefreshQuests()
      ck(win.questRows[4].barText.text and not win.questRows[4].tierMarks[1].shown, "a one-tier weekly: no tier marks")
      T:ToggleWindow()
    ''')

    # ---------------------------------------------------------------- the row and the picker
    run(lua, r'''
      newWeek()
      T:ToggleWindow()
      local win = T.window
      win:SelectTab(win.TAB_QUESTS)
      win:RefreshQuests()
      local p = win.weeklyPicker
      local row = win.questRows[4]
      ck(row.barText.text:find("3 tiers each", 1, true), "the unpicked row: " .. tostring(row.barText.text))
      ck(row.reward.text:find("up to 70,000", 1, true), "and what it pays in all: " .. tostring(row.reward.text))
      -- the picker: every choice with its three tiers and their pay
      p:Open()
      ck(p.panel:IsShown() and p.help and not p.help:IsShown(), "the picker opens over the help line")
      local opts = {}
      for _, f in ipairs(_frames) do if f.tpl and f.tiers and f.pick and f.shown then opts[f.tpl[1]] = f end end
      local o = opts["Tireless Tapper"]
      ck(o, "Tireless Tapper is a choice")
      if o then
        ck(o.tiers[1].goal.text:find("Tier 1:", 1, true) and o.tiers[1].goal.text:find("50,000 taps", 1, true), "tier 1's goal: " .. o.tiers[1].goal.text)
        ck(o.tiers[2].goal.text:find("100,000 taps", 1, true) and o.tiers[3].goal.text:find("160,000 taps", 1, true), "tiers 2 and 3")
        ck(o.tiers[1].pay.text:find("+40,000", 1, true) and o.tiers[2].pay.text:find("+10,000", 1, true) and o.tiers[3].pay.text:find("+20,000", 1, true) and o.tiers[3].pay.text:find("50", 1, true), "their pay: " .. o.tiers[1].pay.text .. " / " .. o.tiers[3].pay.text)
        ck(#o.tierLines == 3 and o.tierLines[3]:find("Heroic Cache", 1, true), "the tooltip's tier 3: " .. tostring(o.tierLines[3]))
        for _, l in ipairs(o.tierLines) do clean(l, "tier line") end
      end
      local a = opts["Adventurer's Week"]
      ck(a and a.tiers[1].goal.text:find("7 hours", 1, true) and a.tiers[3].goal.text:find("36 hours", 1, true), "Adventurer's Week in hours")
      local fr = opts["Faire Regular"]
      ck(fr and fr.tiers[2].goal.text:find("6 days", 1, true), "Faire Regular in days")
      for _, f in ipairs(_frames) do
        if f.kind == "FontString" and f.shown ~= false and type(f.text) == "string" and (f.text:find("Tier", 1, true) or f.text:find("tier", 1, true)) then clean(f.text, "picker text") end
      end
      p.panel:Hide()
      if p.panel.scripts.OnHide then p.panel.scripts.OnHide(p.panel) end   -- (the mock's Hide runs no OnHide)
      ck(p.help:IsShown(), "the help line comes back")
      -- picked: the row in tiers
      T:PickWeekly("Tireless Tapper")
      local w = db.quests.weekly[1]
      w.base = db.taps - 50000
      T:ClaimQuest(w)
      w.base = db.taps - 61240
      win:RefreshQuests()
      ck(row.barText.text == "Tier 2 of 3: 61,240 / 100,000 taps", "the row: " .. tostring(row.barText.text))
      local lo, hi = row.bar.min, row.bar.max
      ck(lo == 0 and hi == 3 and math.abs(row.bar:GetValue() - (1 + 11240 / 50000)) < 1e-6, "the bar in thirds")
      ck(row.tierMarks[1].shown and #row.tierMarks == 6, "marks at the tiers")
      ck(row.claim.on == false, "no Claim while no tier waits")
      ck(row.reward.text:find("10,000", 1, true), "the next tier's pay: " .. row.reward.text)
      w.base = db.taps - 170000
      win:RefreshQuests()
      ck(row.claim.on and row.claim.text == "Claim 2" and row.barText.text == "Tier 3 of 3 reached, claim it", "two tiers wait: " .. row.claim.text .. ", " .. row.barText.text)
      ck(row.reward.text:find("30,000", 1, true), "Claim 2 pays 30,000: " .. row.reward.text)
      -- the tooltip lists the tiers and where each stands
      local lines = {}
      local addLine = GameTooltip.AddLine
      GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
      if row.scripts.OnEnter then row.scripts.OnEnter(row) end
      GameTooltip.AddLine = addLine
      local tt = table.concat(lines, "\n")
      ck(tt:find("Tier 1: 50,000 taps", 1, true) and tt:find("claimed", 1, true) and tt:find("ready", 1, true), "the row's tooltip: " .. tt)
      clean(tt, "row tooltip")
      row.claim.scripts.OnClick(row.claim)
      win:RefreshQuests()
      ck(w.claimed and row.barText.text == "All 3 tiers done" and row.claim.text == "Done" and not row.claim.on, "all done: " .. row.barText.text)
      ck(row.reward.text:find("70,000", 1, true), "and what it paid in all: " .. row.reward.text)
      clean(row.barText.text, "row text")
      T:ToggleWindow()
    ''')

    # ---------------------------------------------------------------- Claim Foreman: a crate a tier
    run(lua, r'''
      local MN = T.MINE
      ck(MN, "the mine")
      local a = T:MineCrate(4, 1)
      local b = T:MineCrate(4, 2)
      ck(#a == 3 and #b == 2 and b[1][1] == "mn_cutstone" and b[1][2] < a[1][2] and b[2][2] < a[2][2], "the second crate: half the Cut Stone, a quarter of the bars, no gem")
    ''')

    # ---------------------------------------------------------------- boosts
    run(lua, r'''
      db.ui.testMode = true
      newWeek()
      ck(T:TestBoost("weeklytier"), "Weekly: next tier")
      local w = db.quests.weekly[1]
      ck(w and T:WeeklyTierState(w).ready == 1, "it reaches tier 1")
      T:ClaimQuest(w)
      ck(T:TestBoost("weeklytier") and T:WeeklyTierState(w).ready == 1 and T:WeeklyTierState(w).done == 1, "then tier 2")
      ck(T:TestBoost("weeklydone") and T:WeeklyTierState(w).ready == 2, "Finish the weekly quest: every tier")
      T:ClaimQuest(w)
      ck(w.claimed and not T:TestBoost("weeklytier"), "nothing past the last tier")
      ck(T.TEST_WEEK_RESETS.quests, "the week reset")
      db.ui.testMode = false
    ''')

    if fails:
        raise AssertionError("weekly tiers:\n  " + "\n  ".join(fails))
    print("weekly tiers section (three tiers each: taps 50,000 / 100,000 / 160,000, hours 7 / 14 / 36 at most 6 a server day, "
          "Purses 4 / 6 / 7, orders 20 / 40 / 75 at most 12 a server day, a crate and two half crates; 40,000 / 50,000 / 70,000 with 25 / 50 / 100 tickets; "
          "several tiers at once, the reset, one Quest-Giver roll; 1.9.0 weeklies keep their progress and deal; the row, the picker, boosts): all checks passed")
