# 1.8.0 step 3: Faire Bounties (Quests.lua, FaireBounties.lua, UI_FaireBounties.lua). Daily bounties pay their
# template's TapCoins x3 (1.9.0, was x2) and 6 / 8 / 10 Prize Tickets by goal tier; Battle Hardened (fight seconds of the cat
# you play) replaces Treasure Seeker, whose old quests still finish; one of the three is always idle-friendly;
# one free reroll a day keeps the tier, then 100 TapCoins; finished bounties are paid at the reset, Purse
# included; Silas's Purse (150 TapCoins since 1.9.0, 20 tickets, a Time-Lock Coffer, a punch stamp) once a day; the coffer
# ripens on the clock (1.9.0: Unripe 75, Ripe at 4 h 100 + 5, Golden at 8 h 100 + 10) and a new one opens the old one
# first; the Faire Week punch card (2: 25 tickets, 4: Strongbox + 25, 6: Deck Box, 7: 40) starts over on
# Tuesday; the weekly quest (1.9.0: picked) pays a flat 50,000 with 50 tickets and keeps its Strongbox. Older saves load and junk is
# cleaned, the test boosts work, and the quest page shows it all and animates without errors (1.9.1: the Purse line
# on the Quests side, the Purse, coffer and punch card on the Faire side's Ticket Booth; players see the bounties
# as Daily Quests again).
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

HEAD = r'''
  local T = TapCatForever
  local F = T.FAIRE
  local db = T.db
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local function tickets() return T:FaireState().tickets end
  local function earned(k) return T:FaireState().earnedBy[k] or 0 end
  local function tplOf(name)
    for _, t in ipairs(T.QUEST_TEMPLATES.daily) do if t[1] == name then return t end end
  end
  local function finish(q) q.base = T.QUEST_COUNTERS[q.counter](db) - q.goal; q.char, q.others = nil, nil end
  local function newDay() db.quests.day = ""; T:EnsureQuests() end
  local realTime = time
  local clock = 2000000000
  local function setClock(t) clock = t; time = function() return clock end end
'''


def check(seed, load_addon):
    fails = []

    def run(lua, code):
        r = lua.execute(HEAD + code + "\n  time = realTime\n  return table.concat(fails, '\\n')")
        if r:
            fails.extend(r.split("\n"))

    lua = load_addon()
    lua.execute("math.randomseed(%d)" % (seed % 2147483647))
    lua.execute("TapCatForever:SetClass('WARRIOR'); TapCatForever.db.ui.chat = true; TapCatForever.db.ui.testMode = true")

    # ---------------------------------------------------------------- templates and the daily roll
    run(lua, r'''
      ck(not tplOf("Treasure Seeker"), "Treasure Seeker is retired")
      local bh = tplOf("Battle Hardened")
      ck(bh and bh[3] == "advFight" and bh[4][1] == 1800 and bh[4][2] == 3600 and bh[5][1] == 60 and bh[5][2] == 110 and bh[7] == 60,
        "Battle Hardened: 30 / 60 minutes of fighting for 60 / 110 TapCoins before x3")
      ck(T.QUEST_COUNTERS.chests and T.QUEST_COUNTERS.advFight, "the old chests counter stays for Treasure Seekers in flight")
      for _, k in ipairs({ "kills", "bosses", "stages", "advFight" }) do ck(T.QUEST_IDLE[k], "idle set: " .. k) end
      ck(not T.QUEST_IDLE.taps and not T.QUEST_IDLE.pets, "tapping and petting are not idle")
      ck(not T.QUEST_IDLE.expeditions, "expeditions count only the ones you send, so they are not idle")
      -- "Into the Unknown" only while a cat has an Adventure stage left to clear
      local last = T.AdvStageCode(#T.TIERS, T:AdvStages(#T.TIERS))
      local saved = {}
      for k, cd in pairs(db.classData) do saved[k] = cd.adv.best; cd.adv.best = last end
      local stagesSeen = false
      for _ = 1, 40 do
        for _, i in ipairs(T.QuestDailyPool(T, db)) do if T.QUEST_TEMPLATES.daily[i][3] == "stages" then stagesSeen = true end end
      end
      ck(not stagesSeen, "no Into the Unknown when every cat has cleared every stage")
      for k, cd in pairs(db.classData) do cd.adv.best = saved[k] end
      local poolHas = false
      for _, i in ipairs(T.QuestDailyPool(T, db)) do if T.QUEST_TEMPLATES.daily[i][3] == "stages" then poolHas = true end end
      ck(poolHas, "Into the Unknown while a stage is left")
      local idleDays, sawBH = 0, false
      for day = 1, 150 do
        newDay()
        local q = db.quests
        local idle, names = 0, {}
        ck(#q.daily == 3, "three bounties a day")
        for _, b in ipairs(q.daily) do
          if T.QUEST_IDLE[b.counter] then idle = idle + 1 end
          ck(not names[b.name], "three different bounties: " .. b.name)
          names[b.name] = true
          local tpl = tplOf(b.name)
          ck(tpl and b.reward == tpl[5][b.tier] * 3 and F.BOUNTY_COIN_MULT == 3, "TapCoins x3: " .. b.name .. " " .. tostring(b.reward))
          ck(b.tickets == F.QUEST_TICKETS[b.tier] and b.kind == "daily" and b.key == nil, "tickets by tier: " .. tostring(b.tickets))
          ck(b.goal == tpl[4][b.tier], "goal of its tier")
          if b.name == "Battle Hardened" then
            sawBH = true
            ck(b.desc == "Fight in Adventure for " .. (b.goal / 60) .. " minutes.", "minutes in the text: " .. b.desc)
            ck(T.QuestProgressText(b, 600) == "10 / " .. (b.goal / 60) .. " min", "progress in minutes: " .. T.QuestProgressText(b, 600))
          end
        end
        if idle >= 1 then idleDays = idleDays + 1 end
      end
      ck(idleDays == 150, "every day has an idle-friendly bounty: " .. idleDays)
      ck(sawBH, "Battle Hardened turns up")
      ck(T.QuestProgressText({ goal = 70 }, 40) == "40 / 70", "plain progress text")
      -- the row text the design shows: "Monster Hunter ... 140 TapCoins, 10 Prize Tickets"
      local mh = T.QuestMakeDaily(tplOf("Monster Hunter"), db, 3)
      ck(mh.reward == 210 and mh.tickets == 10 and mh.goal == 70, "Monster Hunter tier 3: 210 TapCoins and 10 tickets")

      -- Battle Hardened counts the playing cat's fight seconds (AdvTick)
      local f0 = db.stats.advFight or 0
      T:AdvStart()
      for _ = 1, 400 do T:AdvTick(0.25) end
      local fought = (db.stats.advFight or 0) - f0
      ck(fought > 10 and fought <= 100, "fight seconds counted: " .. fought)
      local q = T.QuestMakeDaily(tplOf("Battle Hardened"), db, 1)
      ck(T:QuestProgress(q) == 0, "a new Battle Hardened starts at 0")
      db.stats.advFight = db.stats.advFight + 1800
      ck(T:QuestProgress(q) == 1800, "and finishes after 30 minutes of fighting")
      T:AdvRetreat()

      -- a Treasure Seeker rolled before 1.8.0 still finishes on the chests counter and pays
      local ts = { name = "Treasure Seeker", desc = "Open 1 chest(s).", counter = "chests", goal = 1, reward = 30, icon = "INV_Box_02",
        base = db.stats.chests, claimed = false, key = "pouch", kind = "daily" }
      db.quests.daily[1] = ts
      db.stats.chests = db.stats.chests + 1
      local c0, t0 = db.coins, tickets()
      T:ClaimQuest(ts)
      ck(ts.claimed and db.coins == c0 + 30 and tickets() == t0 + 8, "an old Treasure Seeker finishes and pays 30 TapCoins and 8 tickets")
    ''')

    # ---------------------------------------------------------------- claims, the Purse, the weekly
    run(lua, r'''
      setClock(2000000000)
      T:FaireState().coffer = nil
      newDay()
      local q = db.quests
      local b = T:FaireBountyState()
      local p0 = T:FairePunch().n
      for i = 1, 2 do
        local x = q.daily[i]
        finish(x)
        local c0, t0 = db.coins, tickets()
        T:ClaimQuest(x)
        ck(x.claimed and db.coins == c0 + x.reward and tickets() == t0 + x.tickets, "a bounty pays its TapCoins and tickets")
      end
      ck(not T:FairePurseGiven() and not T:FaireCoffer(), "no Purse after two")
      local x = q.daily[3]
      finish(x)
      local c0, t0, purses = db.coins, tickets(), b.purses
      T:ClaimQuest(x)
      ck(F.PURSE_COINS == 150 and db.coins == c0 + x.reward + F.PURSE_COINS, "the Purse: +150 TapCoins")
      ck(tickets() == t0 + x.tickets + F.PURSE_TICKETS + (F.PUNCH[p0 + 1] and F.PUNCH[p0 + 1].tickets or 0), "the Purse: +20 tickets")
      ck(T:FaireCoffer() and T:FairePunch().n == p0 + 1 and b.purses == purses + 1, "the Purse: a coffer and a stamp")
      ck(T:FairePurseGiven(), "given today")
      ck(not T:FairePurseCheck(), "the Purse comes once a day")
      ck(T:FaireBountyState().purseFor == "#" .. q.id, "kept for this day")
      -- the reset never gives a day's Purse twice
      local c9, t9, pu9, n9 = db.coins, tickets(), b.purses, T:FairePunch().n
      newDay()
      ck(b.purses == pu9 and db.coins == c9 and tickets() == t9 and T:FairePunch().n == n9, "no second Purse for a day at its reset")
      q.day = ""; q.id = q.id - 1   -- the same day again (as after a reset of the quests): no second Purse either
      for _, x in ipairs(q.daily) do finish(x); T:ClaimQuest(x) end
      ck(b.purses == pu9, "a day's Purse once, even when its quests are rolled again")

      -- (1.9.0) the weekly quest: picked, (1.9.1) its tier 1 pays 30,000 (no x2), a Strongbox and 25 tickets (on
      -- any weekday: the days left for Faire Regular are test_econ_clock's; the tiers are test_weekly_tiers')
      local pickCheck = T.WEEKLY_PICK_CHECK; T.WEEKLY_PICK_CHECK = {}
      for _, tpl in ipairs(T:WeeklyChoices()) do
        q.week = ""
        T:EnsureQuests()
        ck(q.weekly[1] == nil, "a new week has no weekly until one is picked")
        ck(T:PickWeekly(tpl[1]), "pick " .. tpl[1])
        local w = q.weekly[1]
        ck(w.reward == 30000 and w.key == "strong" and w.tickets == 25 and w.kind == "weekly", "weekly tier 1: 30,000, Strongbox and 25 tickets: " .. w.reward)
      end
      T.WEEKLY_PICK_CHECK = pickCheck
      local w = q.weekly[1]
      finish(w)
      local c1, t1, sb = db.coins, tickets(), T:ChestsOf("strong")
      T:ClaimQuest(w)
      ck(db.coins == c1 + 30000 and tickets() == t1 + 25 and T:ChestsOf("strong") == sb + 1, "the weekly's tier 1 pays 30,000, 25 tickets and a Strongbox")
      ck(earned("weekly") >= 25, "weekly tickets are counted as their own source")
    ''')

    # ---------------------------------------------------------------- rerolls
    run(lua, r'''
      db.coins = 1000
      newDay()
      local q = db.quests
      T:FaireBountyState().freeDay = ""
      ck(T:BountyRerollCost() == 0, "the first reroll is free")
      local old = q.daily[2]
      local others = { [q.daily[1].name] = true, [q.daily[3].name] = true, [old.name] = true }
      local c0 = db.coins
      local ok, nq = T:RerollBounty(2)
      ck(ok and q.daily[2] == nq and db.coins == c0, "a free reroll")
      ck(nq and not others[nq.name], "a different bounty, not one already on the board")
      ck(nq and nq.tier == old.tier and nq.tickets == old.tickets, "the tier and its tickets are kept")
      ck(nq and nq.goal == tplOf(nq.name)[4][math.min(old.tier, #tplOf(nq.name)[4])], "the goal of that tier, or the template's biggest")
      ck(T:BountyRerollCost() == F.REROLL_COST, "then 100 TapCoins")
      ok = T:RerollBounty(2)
      ck(ok and db.coins == c0 - 100, "a paid reroll costs 100 TapCoins")
      db.coins = 99
      local ok2, why = T:RerollBounty(2)
      ck(not ok2 and why == "coins" and db.coins == 99, "not without the coins")
      db.coins = 1000
      -- every tier is kept, many times over
      for _ = 1, 60 do
        local i = math.random(3)
        local b = q.daily[i]
        local tier = b.tier
        local okR = T:RerollBounty(i)
        ck(okR and q.daily[i].tier == tier and q.daily[i].tickets == F.QUEST_TICKETS[tier], "tier kept on reroll: " .. tostring(okR) .. " " .. tier .. " " .. tostring(q.daily[i].tier))
        db.coins = 1000
        local idle = 0
        for _, x in ipairs(q.daily) do if T.QUEST_IDLE[x.counter] then idle = idle + 1 end end
        ck(idle >= 1, "rerolls keep an idle-friendly bounty on the board")
      end
      -- the only idle bounty rerolls into another idle one
      newDay()
      local function nonIdle(i, name)
        local t = tplOf(name); q.daily[i] = T.QuestMakeDaily(t, db, 1)
      end
      nonIdle(2, "Good Kitty"); nonIdle(3, "Paws of Fury")
      q.daily[1] = T.QuestMakeDaily(tplOf("Monster Hunter"), db, 2)
      for _ = 1, 20 do
        T:RerollBounty(1); db.coins = 1000
        ck(T.QUEST_IDLE[q.daily[1].counter], "the only idle bounty stays idle: " .. q.daily[1].name)
      end
      -- claimed or finished bounties can't be rerolled
      finish(q.daily[2])
      local okD, whyD = T:RerollBounty(2)
      ck(not okD and whyD == "done", "a finished bounty is claimed, not rerolled")
      T:ClaimQuest(q.daily[2])
      local okC, whyC = T:RerollBounty(2)
      ck(not okC and whyC == "claimed", "a claimed bounty can't be rerolled")
      -- the test tools' new day gives the free reroll back
      T:TestNewDay()
      ck(T:BountyRerollCost() == 0, "a new day, a free reroll")
      -- an old bounty without a saved tier keeps the tier of its goal
      local mh = { name = "Monster Hunter", desc = "Defeat 70 enemies in Adventure.", counter = "kills", goal = 70, reward = 70, icon = "x",
        base = T.QUEST_COUNTERS.kills(db), claimed = false, key = "pouch", kind = "daily" }
      q.daily[1] = mh
      ck(T.FaireBountyTier(mh) == 3, "tier from an old bounty's goal")
      local okO, nq2 = T:RerollBounty(1)
      ck(okO and nq2.tier == 3 and nq2.tickets == 10, "an old bounty rerolls at its tier")
      -- an old Treasure Seeker (no template now) paid a pouch, so 8 tickets: it rerolls at tier 2
      q.daily[1] = { name = "Treasure Seeker", desc = "Open 2 chest(s).", counter = "chests", goal = 2, reward = 55, icon = "INV_Box_02",
        base = db.stats.chests, claimed = false, key = "pouch", kind = "daily" }
      ck(T.FaireBountyTier(q.daily[1]) == 2, "an old Treasure Seeker is tier 2")
      db.coins = 1000
      local okT, nq3 = T:RerollBounty(1)
      ck(okT and nq3.tier == 2 and nq3.tickets == 8 and nq3.name ~= "Treasure Seeker", "and rerolls into a current bounty at 8 tickets")
    ''')

    # ---------------------------------------------------------------- the payout at the reset
    run(lua, r'''
      setClock(2000000000)
      newDay()
      local q = db.quests
      local a, b, c = q.daily[1], q.daily[2], q.daily[3]
      finish(a); finish(b)
      local c0, t0, n0 = db.coins, tickets(), T:FaireBountyState().paidOut
      local id0 = q.id
      newDay()
      ck(a.claimed and b.claimed and not c.claimed, "finished bounties are paid at the reset, unfinished ones lapse")
      ck(db.coins == c0 + a.reward + b.reward and tickets() == t0 + a.tickets + b.tickets, "with their full rewards, and no Purse for two")
      ck(T:FaireBountyState().paidOut == n0 + 2 and q.id == id0 + 1, "counted")
      for _, x in ipairs(q.daily) do ck(not x.claimed, "the new day's bounties are not touched") end
      -- all three finished, none claimed: the Purse too
      for _, x in ipairs(q.daily) do finish(x) end
      local list = q.daily
      T:FaireState().coffer = nil
      local p0 = T:FairePunch().n
      local c1, t1 = db.coins, tickets()
      local pays = 0
      for _, x in ipairs(list) do pays = pays + x.reward end
      newDay()
      for _, x in ipairs(list) do ck(x.claimed, "paid: " .. x.name) end
      ck(db.coins == c1 + pays + F.PURSE_COINS, "the Purse at the reset: " .. (db.coins - c1 - pays))
      ck(T:FaireCoffer() and T:FairePunch().n == math.min(F.PUNCH_SLOTS, p0 + 1), "a coffer and a stamp at the reset")
      ck(not T:FairePurseGiven(), "and today's Purse is still to come")
      ck(tickets() > t1, "tickets paid at the reset")
      -- a junk quest in an old list doesn't stop the payout
      newDay()
      local list2 = q.daily
      finish(list2[1])
      list2[2] = "junk"
      list2[3] = { name = "Gone", counter = "nosuchcounter", goal = 1, base = 0 }
      newDay()
      ck(list2[1].claimed, "paid past junk")
      -- the weekly at the week's reset
      q.week = ""; T:EnsureQuests(); T:PickWeekly(T:WeeklyChoices()[1][1])
      local w = q.weekly[1]
      finish(w)
      local sb, t2 = T:ChestsOf("strong"), tickets()
      q.week = ""
      T:EnsureQuests()
      ck(w.tiersDone == 1 and T:ChestsOf("strong") == sb + 1 and tickets() == t2 + 25 and q.weekly[1] == nil, "a weekly's reached tier is paid at the week's reset")
      -- a session that runs past midnight: the ticker pays without the window
      newDay()
      local list3 = q.daily
      for _, x in ipairs(list3) do finish(x) end
      db.quests.day, db.quests.rday = "19990101", "19990101"
      _update(31)
      ck(list3[1].claimed and list3[2].claimed and list3[3].claimed and db.quests.day == date("%Y%m%d"), "paid when midnight passes in game")
      ck(db.quests.rday == T.FaireServerDay(), "the new list knows the server's day")
      -- the ticker only rolls on a later server day
      local list4 = q.daily
      _update(31)
      ck(q.daily == list4, "no new list on the same server day")
    ''')

    # ---------------------------------------------------------------- the Time-Lock Coffer
    run(lua, r'''
      setClock(2000000000)
      local f = T:FaireState()
      f.coffer = nil
      ck(T:FaireOpenCoffer() == nil, "nothing to open")
      T:FaireAddCoffer()
      local _, g = T:FaireCoffer()
      ck(g == 1, "a new coffer is Unripe")
      local c0, t0 = db.coins, tickets()
      ck(T:FaireOpenCoffer() == 1 and db.coins == c0 + 75 and tickets() == t0, "Unripe: 75 TapCoins")
      ck(not T:FaireCoffer(), "opened")
      T:FaireAddCoffer()
      setClock(2000000000 + 4 * 3600 - 1)
      ck(select(2, T:FaireCoffer()) == 1 and T:FaireCofferNext() == 1, "a second short of Ripe")
      setClock(2000000000 + 4 * 3600)
      c0, t0 = db.coins, tickets()
      ck(T:FaireOpenCoffer() == 2 and db.coins == c0 + 100 and tickets() == t0 + 5, "Ripe at 4 hours: 100 TapCoins and 5 tickets")
      T:FaireAddCoffer()
      setClock(clock + 8 * 3600)
      local _, g3 = T:FaireCoffer()
      ck(g3 == 3 and T:FaireCofferNext() == nil, "Golden at 8 hours")
      c0, t0 = db.coins, tickets()
      ck(T:FaireOpenCoffer() == 3 and db.coins == c0 + 100 and tickets() == t0 + 10, "Golden: 100 TapCoins and 10 tickets")
      -- a new coffer while one waits: the old one opens itself at its grade first
      T:FaireAddCoffer()
      local t5 = clock
      setClock(clock + 5 * 3600)
      c0, t0 = db.coins, tickets()
      T:FaireAddCoffer()
      ck(db.coins == c0 + 100 and tickets() == t0 + 5, "the waiting Ripe coffer opened itself")
      local cf, g4, el = T:FaireCoffer()
      ck(cf and g4 == 1 and el == 0 and cf.t == clock, "the new coffer starts now")
      -- the clock went back: it counts from now, never ahead
      cf.t = clock + 99999
      local _, g5, el5 = T:FaireCoffer()
      ck(g5 == 1 and el5 == 0, "a coffer from the future counts from now")
      -- the server clock when there is one (offline time counts)
      GetServerTime = function() return clock + 9 * 3600 end
      ck(select(2, T:FaireCoffer()) == 3, "GetServerTime: ripens offline too")
      GetServerTime = nil
    ''')

    # ---------------------------------------------------------------- a Purse paid at the Tuesday reset
    # Monday's bounties all finished, none claimed, the card at 5: the reset on Tuesday pays the Purse and
    # stamps Monday's week (the 6th stamp: a Deck Box), whether or not the page read the new card first.
    for i, ui_first in enumerate(("false", "true")):
        run(lua, "local uiFirst, sunDay = %s, %d" % (ui_first, 22 + 14 * i) + r'''
          local realDate = date
          date = function(f, t) return realDate(f, t or clock) end
          GetServerTime = nil
          local f, b = T:FaireState(), T:FaireBountyState()
          local sun = realTime({ year = 2033, month = 5, day = sunDay, hour = 12 })
          ck(realDate("%w", sun) == "0", "the test's Sunday")
          setClock(sun); newDay()
          setClock(sun + 86400); T:EnsureQuests()                    -- Monday's list, by the clock
          local q = db.quests
          ck(q.sday == realDate("%Y%m%d", clock), "the list knows its server day")
          local oldWk = T.QuestWeekKey()
          local p = T:FairePunch(); p.n = 5
          f.coffer = nil
          for _, x in ipairs(q.daily) do finish(x) end
          local boxes, purses = f.deckBoxes, b.purses
          -- (1.9.0) the week turns at the realm's weekly reset on the server's clock (here: Tuesday 15:00 UTC)
          ck(T.QuestWeekKey() == oldWk and oldWk + 7 * 86400 > clock, "Monday is still the old week")
          setClock(oldWk + 7 * 86400 + 3600)                            -- Tuesday, an hour after the reset
          local newWk = T.QuestWeekKey()
          ck(newWk > oldWk, "a new quest week")
          if uiFirst then T:FairePunch() end                          -- the quest page drew the new card first
          T:EnsureQuests()
          ck(b.purses == purses + 1 and T:FaireCoffer(), "the Purse is paid at the Tuesday reset")
          ck(f.deckBoxes == boxes + 1, "the old week's 6th stamp gives its Deck Box (ui first: " .. tostring(uiFirst) .. ")")
          local cur = T:FairePunch()
          ck(cur.week == newWk and cur.n == 0, "the new week starts a fresh card")
          ck(f.punch.last and f.punch.last.week == oldWk and f.punch.last.n == 6, "the old card has its 6 stamps")
          ck(T:FairePunch(oldWk).n == 6, "and is still found by its week")
          date = realDate
        ''')

    # ---------------------------------------------------------------- moving the clock
    run(lua, r'''
      local realDate = date
      date = function(f, t) return realDate(f, t or clock) end
      GetServerTime = nil
      local f, b = T:FaireState(), T:FaireBountyState()
      -- (1.9.0: in the evening, after the realm's weekly reset, here Tuesday 15:00 UTC, as the card's week)
      local tue = realTime({ year = 2033, month = 6, day = 7, hour = 20 })
      ck(realDate("%w", tue) == "2", "the test's Tuesday")
      setClock(tue - 86400); newDay()
      setClock(tue); T:EnsureQuests()
      local q = db.quests
      for _, x in ipairs(q.daily) do finish(x); T:ClaimQuest(x) end
      ck(T:FairePurseGiven() and b.purseDay == realDate("%Y%m%d", tue), "Tuesday's Purse")
      local purses, n0, wk = b.purses, T:FairePunch().n, T.QuestWeekKey()
      -- back to Monday: no new list (only a later day rolls one), no Purse, and the card is kept
      local list = q.daily
      setClock(tue - 86400); T:EnsureQuests()
      ck(q.daily == list, "a clock moved back doesn't roll a new list")
      T:FairePunch()
      ck(f.punch.n == n0 and f.punch.week == wk, "a clock moved back doesn't clear the card")
      ck(T:FairePurseGiven(), "and the page says the Purse was given")
      ck(b.purses == purses, "no Purse for a day that was already paid")
      -- forward to Tuesday again: the same day, the same list
      setClock(tue + 3600); T:EnsureQuests()
      ck(q.daily == list and b.purses == purses and T:FairePunch().n == n0, "no new list or Purse when the clock comes back to a paid day")
      -- with the server's clock the computer's doesn't count at all
      local srv = tue + 2 * 3600
      GetServerTime = function() return srv end
      setClock(tue + 3 * 86400); T:EnsureQuests()                   -- the computer says Friday
      ck(q.daily == list, "a computer clock moved ahead doesn't roll a new list")
      q.daily[1] = T.QuestMakeDaily(tplOf("Good Kitty"), db, 1)     -- one open bounty to reroll
      b.freeDay = ""
      db.coins = 1000
      ck(T:BountyRerollCost() == 0 and T:RerollBounty(1), "the free reroll")
      setClock(tue + 4 * 86400); T:EnsureQuests()                   -- and then Saturday
      ck(T:BountyRerollCost() == F.REROLL_COST and q.daily == list, "a moved clock doesn't free another reroll or roll a list")
      for _, x in ipairs(q.daily) do finish(x); T:ClaimQuest(x) end
      ck(b.purses == purses, "nor give another Purse")
      srv = tue + 86400                                             -- the server's Wednesday
      ck(T:BountyRerollCost() == 0, "the next real day frees it")
      setClock(tue + 5 * 86400); T:EnsureQuests()
      ck(q.daily ~= list and q.rday == realDate("%Y%m%d", srv), "the server's next day rolls a new list")
      for _, x in ipairs(q.daily) do finish(x); T:ClaimQuest(x) end
      ck(b.purses == purses + 1, "and gives the next Purse")
      -- a computer clock a minute ahead of the server: the new list waits for the server's midnight (the
      -- ticker), then knows the server's new day, so its Purse is given
      local thu = realTime({ year = 2033, month = 6, day = 9, hour = 0 })
      srv = thu - 30; setClock(thu + 30)
      local l5 = q.daily
      _update(31)
      ck(q.daily == l5, "a clock a minute ahead: the list waits for the server's midnight")
      srv = thu + 5; setClock(thu + 65)
      _update(31)
      ck(q.daily ~= l5 and q.rday == realDate("%Y%m%d", thu), "then rolls on the server's new day")
      srv = thu + 15 * 3600; setClock(srv + 60)
      for _, x in ipairs(q.daily) do finish(x); T:ClaimQuest(x) end
      ck(b.purses == purses + 2 and T:FairePurseGiven(), "and its Purse is given")
      GetServerTime = nil
      date = realDate
    ''')

    # ---------------------------------------------------------------- the punch card
    run(lua, r'''
      local f = T:FaireState()
      f.punch.week = ""
      local p = T:FairePunch()
      ck(p.n == 0 and p.week == T.QuestWeekKey(), "a new week's card")
      local want = { [2] = { t = 25 }, [4] = { t = 25, sb = 1 }, [6] = { box = 1 }, [7] = { t = 40 } }
      for k = 1, 8 do
        local t0, sb0, box0 = tickets(), T:ChestsOf("strong", T:FaireDealFor()), f.deckBoxes
        local n = T:FaireStamp()
        local w = want[k] or {}
        ck(n == math.min(k, 7), "stamp " .. k)
        ck(tickets() == t0 + (k <= 7 and w.t or 0), "stamp " .. k .. " tickets")
        ck(T:ChestsOf("strong", T:FaireDealFor()) == sb0 + (k <= 7 and w.sb or 0), "stamp " .. k .. " Strongbox")
        ck(f.deckBoxes == box0 + (k <= 7 and w.box or 0), "stamp " .. k .. " Deck Box")
      end
      ck(T.FairePunchText(4):find("Strongbox", 1, true) and T.FairePunchText(6):find("Deck Box", 1, true) and not T.FairePunchText(3), "stamp texts")
      -- Tuesday: it starts over (the days need not be in a row)
      f.punch.week = "20000101"
      ck(T:FairePunch().n == 0, "a new week starts a new card")
      -- the Deck Box opens: Epic or better, counts toward pity
      local boxes = f.deckBoxes
      local res = T:FaireOpenDeckBox()
      ck(res and f.deckBoxes == boxes - 1, "a Deck Box opens")
    ''')

    # ---------------------------------------------------------------- test boosts
    run(lua, r'''
      local keys = {}
      for _, b in ipairs(T.TEST_BOOSTS) do if b.group == "Faire" then keys[b.key] = b end end
      for _, k in ipairs({ "fairecoffer", "fairebounties", "fairepunch5", "faireweek" }) do ck(keys[k], "boost " .. k) end
      ck(keys.fairecoffer.all and keys.fairebounties.all and keys.fairepunch5.all and not keys.faireweek.all, "which boosts are in All")
      ck(T.TEST_DAY_RESETS.fairebounties, "the day reset")
      newDay()
      ck(T:TestBoost("fairebounties"), "finish today's bounties")
      for _, x in ipairs(db.quests.daily) do ck(T:QuestProgress(x) >= x.goal, "finished: " .. x.name) end
      T:FaireState().coffer = nil
      ck(T:TestBoost("fairecoffer") and select(2, T:FaireCoffer()) == 3, "coffer to Golden")
      ck(T:TestBoost("fairepunch5") and T:FairePunch().n >= 5, "punch card to 5")
      if not db.quests.weekly[1] then T:PickWeekly(T:WeeklyChoices()[1][1]) end
      local wk = db.quests.weekly[1]
      ck(wk and T:TestBoost("faireweek") and T:FairePunch().n == 0 and db.quests.weekly[1] == nil, "a new week")
      T:FaireBountyState().freeDay = date("%Y%m%d")
      T:TestNewDay()
      ck(T:BountyRerollCost() == 0, "the day reset frees the reroll")
    ''')

    # ---------------------------------------------------------------- the quest page
    run(lua, r'''
      setClock(2000000000)
      T:ToggleWindow()
      local win = T.window
      win:SelectTab(7)
      newDay()
      T:FaireState().coffer = nil
      win:RefreshQuests()
      local s = win.purseLine
      ck(s and s.Update and not win.bountyStrip, "the Purse line (the strip is gone)")
      local r = nil
      for _, f in ipairs(_frames) do if f.BountyUpdate and f.rowIndex == 1 then r = f end end
      ck(r and r.reroll and r.reroll:IsShown(), "a reroll button on a daily row")
      ck(r and (r.reroll:GetText() == "Free reroll" or r.reroll:GetText() == "Reroll"), "its label")
      local rowText = r and r.reward:GetText() or ""
      ck(rowText:find(tostring(db.quests.daily[1].reward), 1, true) and rowText:find(tostring(db.quests.daily[1].tickets), 1, true), "row reward: " .. rowText)
      -- the whole evening: three claims, the Purse, the coffer, a stamp, every pop played
      for _, x in ipairs(db.quests.daily) do finish(x); T:ClaimQuest(x) end
      T:RerollBounty(1)
      win:RefreshQuests()
      for _ = 1, 40 do _update(0.05) end
      setClock(clock + 8 * 3600)
      for _ = 1, 30 do _update(0.05) end
      T:FaireOpenCoffer()
      win:RefreshQuests()
      for _ = 1, 60 do _update(0.05) end
      ck(not T.fairePurseFx and not T.faireRerollFx, "the Purse line played the Purse")
      ck(T.faireCofferFx and T.fairePunchFx, "the coffer and the stamp wait for the Ticket Booth")
      T:ShowFaire("booth")
      for _ = 1, 60 do _update(0.05) end
      ck(not T.faireCofferFx and not T.fairePurseFx and not T.fairePunchFx, "the pops were played")
      T:HideFaire()
      T:FaireAddDeckBox(2)
      win:RefreshQuests()
      -- tooltips run without errors and read plainly
      local lines = {}
      GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
      for _, f in ipairs(_frames) do
        if f.scripts and f.scripts.OnEnter then pcall(f.scripts.OnEnter, f) end
      end
      local all = table.concat(lines, "\n")
      ck(all:find("Silas's Purse", 1, true) and all:find("Time-Lock Coffer", 1, true) and all:find("punch card", 1, true) and all:find("Reroll this quest", 1, true), "tooltips")
      ck(all:find("From 8 hours: Golden, 100 TapCoins", 1, true), "the coffer's grades are explained")
      ck(not all:find("!", 1, true), "no exclamation marks in the tooltips")
      GameTooltip.AddLine = nil
    ''')

    # ---------------------------------------------------------------- an older save
    old = load_addon(login=False)
    old.execute(r'''
      TapCatForeverDB = { quests = { day = "20261123", week = "20261117", v = 2,
        daily = { { name = "Treasure Seeker", desc = "Open 2 chest(s).", counter = "chests", goal = 2, reward = 55, icon = "INV_Box_02", base = 0, claimed = false, key = "pouch", kind = "daily" } },
        weekly = { { name = "Seasoned Adventurer", desc = "", counter = "kills", goal = 300, reward = 350, icon = "x", base = 0, claimed = true, key = "strong", kind = "weekly" } } },
        faire = { bounty = "junk", coffer = { t = "soon" }, punch = { n = 99, week = 5, last = { week = 7, n = "x" } }, coffers = -3 } }
      _fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")
    ''')
    r = old.execute(HEAD + r'''
      local f = T:FaireState()
      ck(type(f.bounty) == "table" and f.bounty.purseFor == "" and f.bounty.purses == 0, "junk bounty state cleaned")
      ck(f.coffer and type(f.coffer.t) == "number" and f.coffer.t <= time(), "a junk coffer time counts from now")
      ck(f.punch.n == 7 and f.punch.week == "" and f.punch.last == nil, "punch card clamped, a junk old card dropped")
      ck(f.bounty.purseDay == "", "no Purse day on an older save")
      ck(f.coffers == 0, "coffer count cleaned")
      T:EnsureQuests()
      ck(db.quests.id == 1 and #db.quests.daily == 3, "a new day on an old save")
      ck(T:FairePunch().n == 0, "the old week's card starts over")
      return table.concat(fails, "\n")
    ''')
    if r:
        fails.extend(r.split("\n"))

    # ---------------------------------------------------------------- plain text, load order
    for name in ("FaireBounties.lua", "UI_FaireBounties.lua"):
        src = open(os.path.join(ROOT, name), encoding="utf-8").read()
        if "!" in src.replace("~=", "") or "—" in src:
            fails.append("%s: no exclamation marks or em dashes" % name)
    toc = open(os.path.join(ROOT, "TapCatForever.toc")).read().split()
    if not (toc.index("UI_FairePouches.lua") + 1 == toc.index("FaireBounties.lua") and toc.index("FaireBounties.lua") + 1 == toc.index("UI_FaireBounties.lua")):
        fails.append("FaireBounties.lua and UI_FaireBounties.lua after the pouch files")
    for name in ("purse", "coffer", "coffer_gold", "gauge", "needle", "punchcard", "punch_hole", "punch_stamp", "deckbox"):
        p = os.path.join(ROOT, "Art", "faire", name + ".tga")
        if not os.path.exists(p):
            fails.append("missing art " + name)
        else:
            from PIL import Image
            w, h = Image.open(p).size
            if w & (w - 1) or h & (h - 1):
                fails.append("power of two art: " + name)

    assert not fails, "faire bounties:\n  " + "\n  ".join(fails[:40])
    print("faire bounties section (x3 TapCoins and 6/8/10 tickets, Battle Hardened, the idle bounty, rerolls, the reset payout, Silas's Purse, the Time-Lock Coffer, the punch card, the weekly, boosts, the quest page, older saves): all checks passed")
