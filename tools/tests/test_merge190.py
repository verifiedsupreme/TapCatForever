# 1.9.0 merge: the economy pass (server-clock weeks, the pick-one weekly, bigger payouts) and the Fargodeep
# Claim (MineTrade.lua) in one build.
# - Claim Foreman is the fifth choice of the weekly picker, offered once the account can pack its crate (a
#   Mason's Bench, a Smelter and the Copper Seams reached). Picking it packs this week's crate (Quests.lua
#   makeWeekly runs the delivery setup); it pays the flat 50,000 TapCoins, a Strongbox and 50 Prize Tickets
#   once per account; claiming takes the goods; the weekly reset never takes them (a finished crate nobody
#   claimed lapses, the goods stay); an old-style Claim Foreman rolled before the picker is raised to 50,000
#   with its goods and text in step; the picker names the crate's goods and how long it takes.
# - No old-style weekly: the template has no reward column, and the mine's test boost makes the weekly the way
#   the picker does (50,000, never 400), its dailies the way the board does (the Faire's x3).
# - The crate fits the finite world when it is picked every week (test_mine_balance.py counts it every week).
# - Mine dailies are Faire Bounties: rolled on the server's day (a moved computer clock rolls nothing).
# - The Commission's Building materials part comes with the server week's board, and pays a quarter of the
#   new Commission TapCoins.
# - Player text: no exclamation marks, no em dashes, never test mode.
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

CLOCKS = r'''
  local W, D = 7 * 86400, 86400
  local RESET = 5 * D + 15 * 3600
  local E = _econ
  E.clock, E.tz = E.srv, 0
  GetServerTime = function() return E.srv end
  C_DateAndTime = { GetSecondsUntilWeeklyReset = function()
    local start = math.floor((E.srv - RESET) / W) * W + RESET
    return start + W - E.srv
  end }
  time = function(t) if t then return E.realTime(t) end return E.clock end
  date = function(f, t) return E.realDate(f, (t or E.clock) + E.tz) end
'''

HEAD = r'''
  local T = TapCatForever
  local MN = T.MINE
  local db = T.db
  local E = _econ
  local W, D = 7 * 86400, 86400
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local function clean(s, what)
    s = tostring(s or "")
    ck(not s:find("!", 1, true), what .. ": no exclamation marks: " .. s)
    ck(not s:find("\226\128\148", 1, true), what .. ": no em dashes: " .. s)
    ck(not s:lower():find("test mode", 1, true), what .. ": never mentions test mode: " .. s)
  end
  local function names()
    local t = {}
    for _, w in ipairs(T:WeeklyChoices()) do t[w[1]] = w end
    return t
  end
  local function newWeek() E.srv = E.srv + W; E.clock = E.srv; T:EnsureQuests() end
  local printed = {}
  local realPrint = T.Print
  T.Print = function(self, msg, ...) printed[#printed + 1] = tostring(msg); return realPrint(self, msg, ...) end
  local sv = T:MineState()
  local s = T:ProfState()
  local function clear() for _, m in ipairs(MN.MATS) do s.mats[m.key] = nil end end
  local function give(quest) for _, line in ipairs(quest.deliver) do s.mats[line[1]] = line[2] end end
  local function tickets() return T:FaireState().tickets end
'''
TAIL = r'''
  T.Print = realPrint
  return table.concat(fails, "\n")'''


def check(seed, load_addon):
    fails = []

    def run(lua, code):
        r = lua.execute(HEAD + code + TAIL)
        if r:
            fails.extend(r.split("\n"))

    lua = load_addon(login=False)
    lua.execute("math.randomseed(%d)" % (seed % 2147483647))
    # a Wednesday, 18:00 UTC, on the server's clock
    lua.execute(r'''
      _econ = { realTime = time, realDate = date }
      _econ.srv = _econ.realTime({ year = 2033, month = 6, day = 8, hour = 18 })
    ''')
    lua.execute(CLOCKS)
    lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    lua.execute("TapCatForever:SetClass('MAGE'); TapCatForever.db.ui.chat = true; TapCatForever.ProfUnlocked = function() return true end")
    lua.execute("TapCatForever.db.mine = TapCatForever.MINE.SaveDefaults(%d); TapCatForever:MineForget()" % (seed % 1000 + 1))

    # ---------------------------------------------------------------- Claim Foreman in the picker
    run(lua, r'''
      local tpl
      for _, w in ipairs(T.QUEST_TEMPLATES.weekly) do if w[1] == "Claim Foreman" then tpl = w end end
      ck(tpl and tpl[3] == "mineCrate" and tpl[5] == nil, "Claim Foreman is a weekly template with no reward column (it pays the flat weekly)")
      ck(T.WEEKLY_EFFORT["Claim Foreman"], "the picker says about how long it takes")
      local n = 0
      for _, w in ipairs(T.QUEST_TEMPLATES.weekly) do if w[1] == "Claim Foreman" then n = n + 1 end end
      ck(n == 1, "one Claim Foreman in the pool: " .. n)
      newWeek()
      ck(not names()["Claim Foreman"], "not offered before the camp can pack a crate")
      ck(not T:PickWeekly("Claim Foreman"), "nor picked")
      ck(names()["Tireless Tapper"] and names()["Adventurer's Week"] and names()["Faire Regular"], "the other choices are there")
      sv.camp.mason, sv.camp.smelter = 1, 1
      sv.stats.blocks = 50
      ck(not names()["Claim Foreman"], "a Mason's Bench and a Smelter, not yet at the Copper Seams")
      sv.reached[2] = true
      ck(names()["Claim Foreman"], "the fifth choice once the account can pack the crate")
      sv.camp.mason = 0
      ck(not names()["Claim Foreman"], "the Mason's Bench is the gate")
      sv.camp.mason = 1

      -- picked: this week's crate; (1.9.1) three tiers, a crate each, once per account
      clear()
      local c0 = #printed
      local ok, w = T:PickWeekly("Claim Foreman")
      ck(ok and w == db.quests.weekly[1], "picked")
      ck(w.flat and w.picked and w.kind == "weekly" and w.reward == 40000 and w.key == "strong" and w.tickets == 25, "tier 1: 40,000, a Strongbox and 25 tickets")
      ck(w.goals and w.goals[1] == 1 and w.goals[2] == 2 and w.goals[3] == 3, "three tiers, a crate each")
      ck(type(w.deliver) == "table" and #w.deliver == 3 and w.goal == 3, "the crate is packed when it is picked: three lines")
      ck(w.desc:find("^Pack ") and w.desc:find("Cut Stone", 1, true) and not w.desc:find("%s", 1, true), "its text names the goods: " .. w.desc)
      local said = printed[c0 + 1] or ""
      ck(said:find("Cut Stone", 1, true) and said:find("tier 1 of 3", 1, true), "the pick's chat line names the crate and the tiers: " .. said)
      clean(said, "pick line")
      ck(T:QuestProgress(w) == 0 and T.QuestProgressText(w, 0) == "0 / 3 packed", "nothing packed yet")
      s.mats[w.deliver[1][1]] = w.deliver[1][2]
      s.mats[w.deliver[2][1]] = w.deliver[2][2]
      ck(T:QuestProgress(w) == 2 and not T:ClaimQuest(w), "two lines of three: not yet")
      give(w)
      ck(T:QuestProgress(w) == 3, "packed")
      local coins0, t0, sb0 = db.coins, tickets(), T:ChestsOf("strong")
      ck(not T:ClaimQuest(w, true) and not w.claimed and s.mats[w.deliver[1][1]] == w.deliver[1][2] and db.coins == coins0,
        "the payout at the reset never takes the goods")
      local crate1 = w.deliver
      ck(T:ClaimQuest(w) and w.tiersDone == 1 and not w.claimed, "tier 1 claimed")
      ck(db.coins == coins0 + 40000, "exactly 40,000 TapCoins: " .. (db.coins - coins0))
      ck(tickets() == t0 + 25 and T:ChestsOf("strong") == sb0 + 1, "25 Prize Tickets and a Strongbox")
      for _, line in ipairs(crate1) do ck((s.mats[line[1]] or 0) == 0, "claiming took the goods: " .. line[1]) end
      ck(w.deliver ~= crate1 and #w.deliver == 2 and w.goal == 2 and T:QuestProgress(w) == 0, "and the foreman asks for the next crate: half the Cut Stone, a quarter of the bars, no gem")
      ck(w.deliver[1][1] == "mn_cutstone" and w.deliver[1][2] < crate1[1][2] and w.deliver[2][2] < crate1[2][2] and w.desc:find("^Pack "), "the next crate's text: " .. w.desc)
      local c1 = db.coins
      ck(not T:ClaimQuest(w) and db.coins == c1, "nothing more until it is packed")
      give(w)
      ck(T:ClaimQuest(w) and w.tiersDone == 2 and db.coins == c1 + 10000, "the second crate: tier 2, 10,000")
      local hc = T:ChestsOf("heroic")
      give(w)
      ck(T:ClaimQuest(w) and w.tiersDone == 3 and w.claimed and db.coins == c1 + 30000 and T:ChestsOf("heroic") == hc + 1, "the third: tier 3, 20,000 and a Heroic Cache")
      c1 = db.coins
      give(w)
      ck(not T:ClaimQuest(w) and db.coins == c1, "once: no fourth claim")
      -- once per account: another character sees it claimed, and can't pick another this week
      T:SetClass("WARRIOR")
      ck(db.quests.weekly[1] == w and w.claimed, "the account's weekly, claimed")
      ck(not T:ClaimQuest(w) and not T:PickWeekly("Tireless Tapper") and db.coins == c1, "no second weekly that week on another cat")
      T:SetClass("MAGE")
      clear()
    ''')

    # ---------------------------------------------------------------- the weekly reset: a delivery lapses
    run(lua, r'''
      newWeek()
      ck(db.quests.weekly[1] == nil, "a new week: the picker again")
      ck(T:PickWeekly("Claim Foreman"), "Claim Foreman again")
      local w = db.quests.weekly[1]
      give(w)
      local coins0, n0 = db.coins, #printed
      newWeek()
      ck(not w.claimed and db.coins == coins0, "a packed crate nobody claimed is not paid at the reset")
      for _, line in ipairs(w.deliver) do ck(s.mats[line[1]] == line[2], "and the goods stay: " .. line[1]) end
      local lapsed = false
      for i = n0 + 1, #printed do if printed[i]:find("Claim Foreman", 1, true) and printed[i]:find("lapsed", 1, true) then lapsed = true; clean(printed[i], "lapse line") end end
      ck(lapsed, "the chat says it lapsed")
      ck(db.quests.weekly[1] == nil, "and the new week waits for a pick")
      clear()
    ''')

    # ---------------------------------------------------------------- a Claim Foreman from before the picker
    run(lua, r'''
      newWeek()
      local q = db.quests
      -- as the mine branch rolled it: one of the random weeklies at 400, its goods set when it was read
      local old = { name = "Claim Foreman", desc = "A crate of 360 Cut Stone, 45 Bronze Bars and 2 Tiger's Eyes.", counter = "mineCrate",
        goal = 3, reward = 400, icon = "INV_Crate_01", tier = 1, base = 0, claimed = false, kind = "weekly",
        deliver = { { "mn_cutstone", 360 }, { "mn_bar_bronze", 45 }, { "mn_tigerseye", 2 } } }
      q.weekly = { old }
      T:EnsureQuests()
      local w = q.weekly[1]
      ck(w == old and w.flat and w.reward == 50000, "raised to 50,000 at login: " .. tostring(w and w.reward))
      ck(type(w.deliver) == "table" and #w.deliver == 3 and w.goal == 3, "with a crate")
      local parts = {}
      for _, line in ipairs(w.deliver) do ck(w.desc:find(T.Commas(line[2]) .. " ", 1, true), "its text names what it asks: " .. line[1] .. " in " .. w.desc) end
      local claimed = { name = "Claim Foreman", desc = "x", counter = "mineCrate", goal = 3, reward = 400, base = 0, claimed = true, kind = "weekly",
        deliver = { { "mn_cutstone", 360 }, { "mn_bar_bronze", 45 }, { "mn_tigerseye", 2 } } }
      q.weekly = { claimed }
      T:EnsureQuests()
      ck(q.weekly[1] == claimed and claimed.reward == 400 and claimed.claimed, "a claimed one keeps what it paid")
      ck(not T:PickWeekly("Claim Foreman"), "and the week's pick is used")
    ''')

    # ---------------------------------------------------------------- the picker on the Quests page
    run(lua, r'''
      newWeek()
      T:ToggleWindow()
      local win = T.window
      win:SelectTab(win.TAB_QUESTS)
      win:RefreshQuests()
      local p = win.weeklyPicker
      ck(p, "the page has the picker")
      if p then
        p:Open()
        local opt
        for _, f in ipairs(_frames) do
          if f.tpl and f.tpl[1] == "Claim Foreman" and f.tiers and f.pick then opt = f end
        end
        ck(opt, "Claim Foreman is a row of the picker")
        if opt then
          -- (1.9.1) the row shows the three tiers (a crate, then half crates); its tooltip names the goods
          local text = opt.goalText or ""
          ck(text:find("Cut Stone", 1, true) and not text:find("%s", 1, true), "the choice names the crate's goods: " .. text)
          ck((opt.tiers[1].goal.text or ""):find("a crate", 1, true) and (opt.tiers[2].goal.text or ""):find("a half crate", 1, true), "its tiers: a crate, then half crates: " .. tostring(opt.tiers[1].goal.text))
          _goalLines = { text }
          ck(opt.effort == T.WEEKLY_EFFORT["Claim Foreman"] and opt.deliver, "the tooltip has how long and that it is a delivery")
          clean(text, "picker row")
          -- the tooltip
          local lines = {}
          local addLine = GameTooltip.AddLine
          GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
          if opt.scripts.OnEnter then opt.scripts.OnEnter(opt) end
          GameTooltip.AddLine = addLine
          local tt = table.concat(lines, "\n")
          ck(tt:find("hand the goods over", 1, true) and tt:find("not paid out at the weekly reset", 1, true), "the tooltip says the reset never pays a delivery: " .. tt)
          ck(tt:find("Cut Stone", 1, true) and tt:find("Tier 3: a half crate", 1, true), "and names the goods and every tier: " .. tt)
          clean(tt, "picker tooltip")
          -- (merge review) the unpicked weekly row says a crate counts the goods the cat already holds
          lines = {}
          local row0 = win.questRows[4]
          GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
          if row0.scripts.OnEnter then row0.scripts.OnEnter(row0) end
          GameTooltip.AddLine = addLine
          tt = table.concat(lines, "\n")
          ck(tt:find("from the moment you pick it (a crate also counts the goods your cat holds)", 1, true), "the unpicked row's tooltip names the crate's exception: " .. tt)
          clean(tt, "unpicked weekly row tooltip")
          opt.pick.scripts.OnClick(opt.pick)
          local w = db.quests.weekly[1]
          ck(w and w.name == "Claim Foreman" and w.deliver and #w.deliver == 3, "picked from the panel, with its crate")
          win:RefreshQuests()
          local row = win.questRows[4]
          ck(row.barText.text == "Tier 1 of 3: 0 / 3 packed", "the weekly row shows the crate's progress: " .. tostring(row.barText.text))
          lines = {}
          GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
          if row.scripts.OnEnter then row.scripts.OnEnter(row) end
          GameTooltip.AddLine = addLine
          tt = table.concat(lines, "\n")
          ck(tt:find("hand the goods over", 1, true), "the weekly row's tooltip says to claim it: " .. tt)
          clean(tt, "weekly row tooltip")
        end
      end
      if T.window and T.window:IsShown() then T:ToggleWindow() end
    ''')

    # ---------------------------------------------------------------- the test boosts
    run(lua, r'''
      db.ui.testMode = true
      newWeek()
      ck(T:PickWeekly("Claim Foreman"), "picked")
      clear()
      ck(T:TestBoost("weeklydone"), "Finish the weekly quest: a crate")
      local w = db.quests.weekly[1]
      ck(T:QuestProgress(w) == w.goal, "the cat holds the crate's goods")
      ck(T:ClaimQuest(w), "and it can be claimed")
      ck(T:TestBoost("weeklyrepick") and db.quests.weekly[1] == nil, "pick again")
      -- the mine's boost makes its quests the way the board and the picker make them
      ck(T:TestBoost("minequests"), "Mine quests up")
      w = db.quests.weekly[1]
      ck(w and w.name == "Claim Foreman" and w.flat and w.picked and w.reward == 40000 and w.tickets == 25 and w.deliver, "the weekly: the picker's Claim Foreman, tier 1 at 40,000: " .. tostring(w and w.reward))
      local mult = T.FAIRE.BOUNTY_COIN_MULT
      for _, d in ipairs(db.quests.daily) do
        local tpl
        for _, t in ipairs(T.MINE_QUEST_DAILY) do if t[1] == d.name then tpl = t end end
        ck(tpl and d.kind == "daily" and d.reward == tpl[5][d.tier] * mult and d.tickets and d.deliver, "a mine daily as the board makes it: " .. tostring(d.name) .. " " .. tostring(d.reward))
      end
      ck(T:TestBoost("minequestgoods"), "the goods for them")
      ck(T:QuestProgress(w) == 3, "the crate is packed")
      ck(T:ClaimQuest(w), "claimed")
      T:TestBoost("minequests")
      ck(db.quests.weekly[1] == w and w.tiersDone == 1, "a weekly with a claimed tier stays: no second weekly that week")
      T:TestNewWeek()
      ck(db.quests.weekly[1] == nil, "New week opens the picker")
      db.ui.testMode = false
      clear()
    ''')

    # ---------------------------------------------------------------- the crate's size
    run(lua, r'''
      local camp0, deep0, pick0 = sv.camp.smelter, sv.stats.deepest, sv.up.pick
      sv.camp.smelter = 3
      sv.up.pick = #MN.PICKS   -- (final review) the asks stop at the layer under the pick's home
      -- (v2, step 4) the 1.9.0 world's top tier, Blackrock Depths; under it the crate asks for the deepest bar and gem
      for L = 1, 7 do sv.reached[L] = true end
      sv.stats.deepest = MN.LAYERS[7].top + 1
      local c = T:MineCrate(7)
      ck(c[1][1] == "mn_cutstone" and c[1][2] == 810, "the top tier's crate: 810 Cut Stone: " .. c[1][2])
      -- (merge review: 30 and 2 make the world last a year on every world seed measured, see test_mine_balance)
      ck(c[2][1] == "mn_bar_thorium" and c[2][2] == 30, "30 Thorium Bars (it was 100, picked one week in four): " .. c[2][2])
      ck(c[3][1] == "mn_emerald" and c[3][2] == 2, "2 Emeralds: " .. c[3][2])
      for L = 8, #MN.LAYERS do sv.reached[L] = true end
      sv.stats.deepest = MN.LAYERS[#MN.LAYERS].top + 1
      local cm = T:MineCrate(#MN.LAYERS)
      ck(cm[1][2] == 990 and cm[2][1] == "mn_bar_elementium" and cm[2][2] == 35 and cm[3][1] == "mn_lavacore" and cm[3][2] == 3,
        "the Molten Core's crate: 990 Cut Stone, 35 Elementium Bars, 3 Lava Cores")
      -- the picker's goal line at every tier (measured below: 340 px, a small font)
      _goalLines = _goalLines or {}
      _dailyLines = {}
      for L = 2, #MN.LAYERS do
        for k = 1, #MN.LAYERS do sv.reached[k] = k <= L or nil end
        sv.stats.deepest = MN.LAYERS[L].top + 1
        sv.camp.smelter = L >= 6 and 3 or 2
        local w = T.QuestMakeWeekly(T.MINE_QUEST_WEEKLY[1], db)
        _goalLines[#_goalLines + 1] = w.desc
        -- (merge review) every mine daily's text at this tier, for the Faire Bounty row (measured below)
        for _, tpl in ipairs(T.MINE_QUEST_DAILY) do
          for tier = 1, #tpl[4] do
            for _ = 1, 12 do
              local d = { counter = tpl[3], tier = tier, goal = tpl[4][tier] }
              T.QUEST_DELIVERY[tpl[3]].setup(T, d)
              _dailyLines[#_dailyLines + 1] = d.desc
            end
          end
        end
      end
      sv.camp.smelter, sv.stats.deepest, sv.up.pick = camp0, deep0, pick0
      for L = 3, #MN.LAYERS do sv.reached[L] = nil end
    ''')
    import re, importlib, sys
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    est_width = importlib.import_module("test_harness").est_width
    goal = lua.globals()._goalLines
    texts = [goal[i] for i in range(1, len(goal) + 1)] if goal else []
    if len(texts) < 7:
        fails.append("the picker's goal lines were measured: %d" % len(texts))
    for t in texts:
        w = est_width(re.sub(r"\|c\w{8}|\|r", "", t)) * 10.0 / 12
        if w > 340:
            fails.append("the picker's goal line fits its 340 px: %r is about %.0f" % (t, w))
    # (merge review) a daily's text runs from x 60 to the Reroll button at x 328 on a Faire Bounty row
    dl = lua.globals()._dailyLines
    dtexts = [dl[i] for i in range(1, len(dl) + 1)] if dl else []
    if len(dtexts) < 6 * 4 * 3:
        fails.append("the mine dailies' texts were measured: %d" % len(dtexts))
    for t in set(dtexts):
        w = est_width(t) * 10.0 / 12
        if w > 268:
            fails.append("a mine daily's text ends before the Reroll button (268 px): %r is about %.0f" % (t, w))

    # ---------------------------------------------------------------- mine dailies: the server's day
    run(lua, r'''
      sv.camp.mason, sv.camp.kiln, sv.camp.smelter = 1, 1, 1
      local seen = false
      for _ = 1, 40 do
        E.srv = E.srv + D; E.clock = E.srv
        T:EnsureQuests()
        for _, d in ipairs(db.quests.daily) do if T.QUEST_DELIVERY[d.counter] then seen = true end end
        if seen then break end
      end
      ck(seen, "mine dailies are rolled among the Faire Bounties")
      local list, id = db.quests.daily, db.quests.id
      E.clock = E.srv + 3 * D
      T:EnsureQuests()
      ck(db.quests.daily == list and db.quests.id == id, "a computer clock three days ahead rolls no new bounties")
      E.clock = E.srv - 3 * D
      T:EnsureQuests()
      ck(db.quests.daily == list, "nor one three days back")
      E.clock = E.srv
      E.srv = E.srv + D; E.clock = E.srv
      T:EnsureQuests()
      ck(db.quests.daily ~= list, "the server's next day does")
    ''')

    # ---------------------------------------------------------------- the Commission part: the server week, the new coins
    run(lua, r'''
      sv.camp.mason, sv.camp.kiln, sv.camp.smelter = 1, 1, 1
      sv.reached[2] = true
      s.commReach = T:SpotCount()
      newWeek()
      local c = T:CommissionState()
      local list = T:CommissionBoard()
      ck(c.week == T.QuestWeekKey(), "the board's week is the realm's week: " .. tostring(c.week) .. " / " .. tostring(T.QuestWeekKey()))
      local cm = list[1]
      ck(cm and cm.build and cm.build.mats[1][1] == "mn_cutstone", "this week's Journeyman commission takes the Building materials")
      if cm and cm.build then
        local T1 = T:CommissionTier(cm)
        ck(T1.coins == 450, "the 1.9.0 Journeyman pay: " .. T1.coins)
        for _, line in ipairs(cm.build.mats) do s.mats[line[1]] = line[2] end
        ck(T:CommissionBuildGive(1), "given")
        local coins = T:CommissionReward(cm)
        ck(coins == math.floor(450 * 1.25 + 0.5), "a quarter more of the new pay: " .. coins)
      end
      -- moving the computer's clock a week ahead posts no new board
      local wk = c.week
      E.clock = E.srv + W
      T:CommissionBoard()
      ck(c.week == wk and T:CommissionBoard()[1] == cm, "a moved computer clock posts no new commissions")
      E.clock = E.srv
      clear()
    ''')

    # ---------------------------------------------------------------- what the player read
    run(lua, r'''
      for _, m in ipairs(printed) do clean(m, "chat") end
      for _, w in ipairs(T.QUEST_TEMPLATES.weekly) do clean(w[2], "weekly text"); clean(T.WEEKLY_EFFORT[w[1]], "effort") end
    ''')

    lua.execute("time, date = _econ.realTime, _econ.realDate")
    if fails:
        raise AssertionError("merge 1.9.0:\n  " + "\n  ".join(fails))
    print("merge 1.9.0 section (Claim Foreman in the picker: the gate, its crate, three tiers a crate each once per account, the goods taken, "
          "the reset never takes them, an old one raised, the picker's row and tooltips; the boosts; the crate's size; "
          "mine dailies on the server's day; the Commission part on the server week with the new pay; plain text): all checks passed")
