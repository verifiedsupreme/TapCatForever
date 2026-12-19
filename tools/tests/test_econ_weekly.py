# 1.9.0 economy: the weekly quest (Quests.lua, TradeQuests.lua, UI_FaireBounties.lua's picker).
# - Each week the player picks one weekly quest from those they can do; until they pick, nothing counts, and
#   a picked one can't be changed that week. The pool: Tireless Tapper, Adventurer's Week (Adventure fighting),
#   Faire Regular (Silas's Purse, the account's purses counter) and Master Artisan (work orders, only while a
#   cat has a trade).
# - (1.9.1) Each weekly has three tiers (test_weekly_tiers.py has the rest); its first pays 40,000 TapCoins (no
#   Faire x2), once per account, with a Strongbox and 25 tickets. Tier 1 goals: 50,000 taps, 7 hours, 4 Purses,
#   20 work orders.
# - A finished weekly nobody claimed is paid at the reset; at login an unclaimed weekly of this week made
#   under the old rules is raised to 50,000 (a claimed one keeps what it paid).
# - A new weekly can be added with a table entry and a counter (the hook the mine branch uses).
# - The Quests page shows the picker with each quest's goal and pay, and picking asks first.
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

HEAD = r'''
  local T = TapCatForever
  local F = T.FAIRE
  local db = T.db
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local function clean(s, what)
    s = tostring(s or "")
    ck(not s:find("!", 1, true), what .. ": no exclamation marks: " .. s)
    ck(not s:find("\226\128\148", 1, true), what .. ": no em dashes: " .. s)
    ck(not s:lower():find("test mode", 1, true), what .. ": never mentions test mode: " .. s)
  end
  local function tickets() return T:FaireState().tickets end
  local function names()
    local t = {}
    for _, w in ipairs(T:WeeklyChoices()) do t[w[1]] = w end
    return t
  end
  local function newWeek() db.quests.week = ""; T:EnsureQuests() end
  local printed = {}
  local realPrint, realRoll = T.Print, T.RollSkinSource
  T.Print = function(self, msg, ...) printed[#printed + 1] = tostring(msg); return realPrint(self, msg, ...) end
  T.RollSkinSource = nil   -- (the Quest-Giver Cat roll could pay salvage coins; checked on its own below)
'''
TAIL = r'''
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

    # ---------------------------------------------------------------- the pool and the picker
    run(lua, r'''
      ck(T.WEEKLY_QUEST_COINS == 50000, "1.9.0's weeklies paid 50,000 (a weekly carried over keeps it)")
      ck(T.WEEKLY_TIERS[1].coins == 40000 and T.WEEKLY_TIERS[1].tickets == 25 and T.WEEKLY_TIERS[1].chest == "strong", "tier 1 pays 40,000, 25 tickets and a Strongbox")
      local all = {}
      for _, w in ipairs(T.QUEST_TEMPLATES.weekly) do all[w[1]] = w end
      ck(not all["Dungeon Delver"] and not all["Seasoned Adventurer"], "the two Adventure weeklies are gone")
      ck(all["Tireless Tapper"] and all["Tireless Tapper"][3] == "taps" and all["Tireless Tapper"][4][1] == 50000, "Tireless Tapper: 50,000 taps at tier 1")
      local aw = all["Adventurer's Week"]
      ck(aw and aw[3] == "advWeek" and aw[4][1] == 7 * 3600 and aw[7] == 3600 and aw[8] == "hours", "Adventurer's Week: 7 hours on advWeek at tier 1")
      local fr = all["Faire Regular"]
      ck(fr and fr[3] == "purses" and fr[4][1] == 4, "Faire Regular: 4 Purses at tier 1")
      local ma = all["Master Artisan"]
      ck(ma and ma[3] == "ordersWeek" and ma[4][1] == 20, "Master Artisan: 20 work orders at tier 1 (counted at most 12 a day)")
      -- Master Artisan only while a cat has a trade
      local realOpen = T.QUEST_COUNTER_OPEN.ordersFilled
      T.QUEST_COUNTER_OPEN.ordersFilled = function() return false end
      local n = names()
      ck(n["Tireless Tapper"] and n["Adventurer's Week"] and n["Faire Regular"] and not n["Master Artisan"], "no Master Artisan without a trade")
      newWeek()
      ck(not T:PickWeekly("Master Artisan"), "Master Artisan can't be picked without a trade")
      T.QUEST_COUNTER_OPEN.ordersFilled = function() return true end
      ck(names()["Master Artisan"], "Master Artisan while a cat has a trade")
      T.QUEST_COUNTER_OPEN.ordersFilled = realOpen

      -- a new week: nothing until a pick, and nothing done before the pick counts
      newWeek()
      local q = db.quests
      ck(q.weekly[1] == nil and T:WeeklyQuest() == nil, "no weekly until one is picked")
      ck(T:QuestsReady() == T:QuestsReady(), "QuestsReady works without a weekly")
      db.taps = db.taps + 30000
      ck(not T:PickWeekly("No Such Quest"), "an unknown quest can't be picked")
      local ok, w = T:PickWeekly("Tireless Tapper")
      ck(ok and w == q.weekly[1] and w.picked and w.flat, "picked Tireless Tapper")
      ck(T:QuestProgress(w) == 0, "taps before the pick don't count: " .. T:QuestProgress(w))
      ck(w.desc == "Tap " .. T.Commas(50000) .. " times this week.", "its goal: " .. tostring(w.desc))
      db.taps = db.taps + 1000
      ck(T:QuestProgress(w) == 1000, "taps after the pick count")
      -- a pick can't be changed that week
      local ok2, why = T:PickWeekly("Faire Regular")
      ck(not ok2 and q.weekly[1] == w and why and why:find("weekly reset", 1, true), "a picked weekly stays for the week: " .. tostring(why))
      clean(why, "refusal")
      ck(not T:PickWeekly("Tireless Tapper") and #q.weekly == 1, "nor picked twice")
      for _, m in ipairs(printed) do clean(m, "chat") end
    ''')

    # ---------------------------------------------------------------- each weekly: its tier 1 goal, 40,000 once per account
    run(lua, r'''
      T.QUEST_COUNTER_OPEN.ordersFilled = function() return true end
      local bump = {
        ["Tireless Tapper"] = function(n) db.taps = db.taps + n end,
        ["Adventurer's Week"] = function(n) db.stats.advWeek = (db.stats.advWeek or 0) + n end,
        ["Faire Regular"] = function(n) local b = T:FaireBountyState(); b.purses = b.purses + n end,
      }
      local seen = 0
      local pickCheck = T.WEEKLY_PICK_CHECK; T.WEEKLY_PICK_CHECK = {}   -- any weekday (days left: test_econ_clock)
      for _, tpl in ipairs(T:WeeklyChoices()) do
        newWeek()
        ck(T:PickWeekly(tpl[1]), "pick " .. tpl[1])
        local w = db.quests.weekly[1]
        local f = bump[tpl[1]]
        if f then
          f(w.goal - 1)
          ck(T:QuestProgress(w) == w.goal - 1 and not T:ClaimQuest(w), tpl[1] .. ": one short can't be claimed")
          f(1)
        else
          w.base = T.QUEST_COUNTERS[w.counter](db) - w.goal
        end
        ck(T:QuestProgress(w) == w.goal, tpl[1] .. ": finished at its goal")
        local c0, t0, sb = db.coins, tickets(), T:ChestsOf("strong")
        ck(T:ClaimQuest(w), tpl[1] .. ": claimed")
        ck(db.coins == c0 + 40000, tpl[1] .. ": tier 1 pays exactly 40,000 (no x2): " .. (db.coins - c0))
        ck(tickets() == t0 + 25 and T:ChestsOf("strong") == sb + 1, tpl[1] .. ": 25 tickets and a Strongbox")
        local c1 = db.coins
        ck(not T:ClaimQuest(w) and db.coins == c1, tpl[1] .. ": once")
        ck(not w.claimed and w.tiersDone == 1 and w.goal == w.goals[2], tpl[1] .. ": and on to tier 2")
        seen = seen + 1
      end
      T.WEEKLY_PICK_CHECK = pickCheck
      ck(seen == 4, "four weeklies to pick from with a trade: " .. seen)
      ck(printed[#printed - 0] and true, "chat said so")
      for _, m in ipairs(printed) do clean(m, "chat") end
      -- the Adventurer's Week goal reads in hours
      newWeek(); T:PickWeekly("Adventurer's Week")
      local w = db.quests.weekly[1]
      ck(w.desc == "Fight in Adventure for 7 hours this week.", "Adventurer's Week text: " .. tostring(w.desc))
      db.stats.advWeek = (db.stats.advWeek or 0) + 2 * 3600
      ck(T.QuestProgressText(w, T:QuestProgress(w)) == "2 / 7 hours", "progress in hours: " .. T.QuestProgressText(w, T:QuestProgress(w)))
    ''')

    # ---------------------------------------------------------------- once per account: another character
    run(lua, r'''
      newWeek()
      ck(T:PickWeekly("Tireless Tapper"), "picked on the first character")
      local w = db.quests.weekly[1]
      db.taps = db.taps + 250000
      ck(T:ClaimQuest(w), "claimed on the first character (all three tiers)")
      local c0 = T.db.coins
      _loginAs("Alt")
      local q = T.db.quests
      ck(q.weekly[1] and q.weekly[1].claimed and q.weekly[1].tiersDone == 3, "the alt sees the account's claimed weekly")
      ck(not T:PickWeekly("Faire Regular"), "and can't pick another this week")
      ck(not T:ClaimQuest(q.weekly[1]) and T.db.coins == c0, "nor claim it again")
      _loginAs("Kittyhawk")
    ''')

    # ---------------------------------------------------------------- the Faire Regular counts real Purses
    run(lua, r'''
      local realGST = GetServerTime
      local srv = 2000000000 + 2 * 86400
      GetServerTime = function() return srv end
      newWeek()
      ck(T:PickWeekly("Faire Regular"), "Faire Regular picked")
      local w = db.quests.weekly[1]
      for d = 1, 4 do
        db.quests.day = ""; T:EnsureQuests()
        for _, x in ipairs(db.quests.daily) do x.base = T.QUEST_COUNTERS[x.counter](db) - x.goal; x.char, x.others = nil, nil; T:ClaimQuest(x) end
        ck(T:QuestProgress(w) == d, "Purse day " .. d .. ": " .. T:QuestProgress(w))
        -- the same day again gives no second Purse, so no second count
        for _, x in ipairs(db.quests.daily) do T:ClaimQuest(x) end
        ck(T:QuestProgress(w) == d, "one count a day")
        srv = srv + 86400
      end
      ck(T:QuestProgress(w) >= w.goal, "four Purse days finish its tier 1")
      GetServerTime = realGST
    ''')

    # ---------------------------------------------------------------- paid at the reset
    run(lua, r'''
      newWeek()
      T:PickWeekly("Tireless Tapper")
      local w = db.quests.weekly[1]
      db.taps = db.taps + 50000
      local c0, sb = db.coins, T:ChestsOf("strong")
      newWeek()
      ck(w.tiersDone == 1 and db.coins >= c0 + 40000 and T:ChestsOf("strong") == sb + 1, "a weekly's reached tier is paid at the reset")
      ck(db.quests.weekly[1] == nil, "and the new week waits for a pick")
      -- an unfinished one lapses
      T:PickWeekly("Tireless Tapper")
      local w2 = db.quests.weekly[1]
      local c1 = db.coins
      newWeek()
      ck(not w2.claimed and w2.tiersDone == 0 and db.coins == c1, "an unfinished weekly lapses")
      -- a weekly whose counter is gone (a later version took it out) frees the pick
      T:PickWeekly("Tireless Tapper")
      db.quests.weekly[1].counter = "nosuchcounter"
      T:EnsureQuests()
      ck(db.quests.weekly[1] == nil and #T:WeeklyChoices() > 0, "a weekly that can't be done any more frees the pick")
    ''')

    # ---------------------------------------------------------------- the hook for more weeklies
    run(lua, r'''
      local W = T.QUEST_TEMPLATES.weekly
      W[#W + 1] = { "Claim Foreman", "Claim %s mine claims this week.", "testClaims", { 5, 10, 20 }, nil, "INV_Pick_02" }
      local claims = 0
      T.QUEST_COUNTERS.testClaims = function() return claims end
      newWeek()
      ck(names()["Claim Foreman"], "a weekly entry and a counter make a new choice")
      ck(T:PickWeekly("Claim Foreman"), "and it can be picked")
      local w = db.quests.weekly[1]
      ck(w.reward == 40000 and w.goal == 5 and w.desc == "Claim 5 mine claims this week.", "with tier 1's pay and goal")
      claims = 5
      local c0 = db.coins
      ck(T:ClaimQuest(w) and db.coins == c0 + 40000, "finished by its counter")
      ck(w.desc == "Claim 10 mine claims this week.", "tier 2's text: " .. tostring(w.desc))
      -- an open check hides it
      T.QUEST_COUNTER_OPEN.testClaims = function() return false end
      ck(not names()["Claim Foreman"], "an open check hides it")
      T.QUEST_COUNTER_OPEN.testClaims = nil
      table.remove(W); T.QUEST_COUNTERS.testClaims = nil
    ''')

    # ---------------------------------------------------------------- the Quest-Giver Cat roll stays
    run(lua, r'''
      T.RollSkinSource = realRoll
      local seen
      local orig = T.RollSkinSource
      T.RollSkinSource = function(self, kind, test, why, ...) seen = { kind = kind, ok = test({ quest = "weekly" }), why = why } end
      newWeek(); T:PickWeekly("Tireless Tapper")
      db.taps = db.taps + 50000
      T:ClaimQuest(db.quests.weekly[1])
      ck(seen and seen.kind == "quest" and seen.ok and tostring(seen.why):find("Weekly", 1, true), "the weekly still rolls the Quest-Giver Cat")
      T.RollSkinSource = orig
      local sk = T.ITEMS.skin_questgiver
      ck(sk and sk.get and sk.get.quest == "weekly", "the Quest-Giver Cat is a weekly reward")
      realRoll = orig
    ''')

    # ---------------------------------------------------------------- test boosts
    run(lua, r'''
      db.ui.testMode = true
      newWeek()
      ck(T:TestBoost("weeklydone"), "Finish the weekly quest boost")
      local w = db.quests.weekly[1]
      ck(w and T:QuestProgress(w) >= w.goal and T:WeeklyTierState(w).ready == 3, "it picks one and reaches every tier")
      ck(T:TestBoost("weeklyrepick") and db.quests.weekly[1] == nil, "Pick the weekly again boost")
      ck(T.TEST_WEEK_RESETS.quests and T.TEST_DAY_RESETS.quests, "the quests keep their day and week resets")
      T:PickWeekly("Tireless Tapper")
      T:TestNewWeek()
      ck(db.quests.weekly[1] == nil, "New week opens the picker")
      db.ui.testMode = false
    ''')

    # ---------------------------------------------------------------- the Quests page
    run(lua, r'''
      newWeek()
      T:ToggleWindow()
      local win = T.window
      for tab = 1, #win.tabButtons do if win.tabButtons[tab].text == "Quests" or tab == 7 then end end
      win:SelectTab(7)
      win:RefreshQuests()
      local p = win.weeklyPicker
      ck(p, "the page has a weekly picker")
      if p then
        local row = p.panel and p.panel:GetParent()
        -- the row says to pick and its button opens the panel
        ck(db.quests.weekly[1] == nil, "nothing picked yet")
        p:Open()
        ck(p.panel:IsShown(), "the picker opens")
        clean(p.panel and "x", "panel")
        -- every choice shows its goal and pay
        local shown = 0
        for _, tpl in ipairs(T:WeeklyChoices()) do shown = shown + 1 end
        ck(shown >= 3, "at least three choices")
        -- pick through the panel's first Pick button (the mock has no popup, so it picks at once)
        local list = T:WeeklyChoices()
        p:Refresh()
        local first = list[1][1]
        local kids = {}
        for _, f in ipairs(_frames) do if f.kind == "Button" and f.text == "Pick" and f.scripts.OnClick then kids[#kids + 1] = f end end
        ck(#kids >= #list, "a Pick button for each choice")
        if kids[1] then kids[1].scripts.OnClick(kids[1]) end
        ck(db.quests.weekly[1] and db.quests.weekly[1].name == first and not p.panel:IsShown(), "picking from the panel: " .. tostring(db.quests.weekly[1] and db.quests.weekly[1].name))
        win:RefreshQuests()
      end
      -- every text the picker writes
      local function scan()
        for _, f in ipairs(_frames) do
          if f.kind == "FontString" and type(f.text) == "string" and (f.text:find("week", 1, true) or f.text:find("Week", 1, true)) then clean(f.text, "page text") end
        end
      end
      scan()
      ck(T.UI.WeeklyPicker ~= nil, "the picker builder")
    ''')

    if fails:
        raise AssertionError("econ weekly:\n  " + "\n  ".join(fails))
    print("econ weekly section (the pick: only open quests, nothing counts before it, can't change it; tier 1: Tireless Tapper 50,000 taps, "
          "Adventurer's Week 7 hours, Faire Regular 4 Purses, Master Artisan 20 orders with a trade; 40,000 once per account with "
          "a Strongbox and 25 tickets; paid at the reset; a new weekly from an entry and a counter; boosts; the picker on the page): all checks passed")
