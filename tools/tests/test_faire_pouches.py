# 1.8.0: Prize Tickets instead of the Cat Treat Pouch (FairePouches.lua, UI_FairePouches.lua). No source puts a
# new pouch in a bag: the Adventure clock (3 Jar tickets, every 5th drop a Strongbox), first kills (5), solo and
# party expeditions (3 to the Jar), class achievements (10), profession milestones (10), hand-reeled bottles
# (10, twice a day, then the Jar), the fishing buddy (the Jar, offline too), companion presents (the Jar), daily
# quests (6/8/10 by tier, 8 for a saved pouch quest) and TCF:AwardChest("pouch") from anything else (the Jar).
# The Jar's cap and overflow, the Shop no longer sells the pouch. Old pouches: the first login counts them,
# removes nothing and gives 100 welcome tickets once; Silas trades them (3 each, lowest levels first, up to
# 900 tickets for the account, ever), bundles 4 of a level into a Strongbox, or the player keeps them.
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

SER = r'''
  local function ser(v)
    local t = type(v)
    if t == "number" then return string.format("%.17g", v) elseif t == "boolean" then return tostring(v)
    elseif t == "string" then return string.format("%q", v) elseif t ~= "table" then return "nil" end
    local out = {}
    for k, x in pairs(v) do out[#out + 1] = "[" .. ser(k) .. "]=" .. ser(x) end
    return "{" .. table.concat(out, ",") .. "}"
  end
  local mt = getmetatable(TapCatForeverDB); setmetatable(TapCatForeverDB, nil)
  local s = ser(TapCatForeverDB)
  setmetatable(TapCatForeverDB, mt)
  return s'''

HEAD = r'''
  local T = TapCatForever
  local F = T.FAIRE
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local function pouches()
    local n = 0
    for _, cl in ipairs(T.CLASSES) do n = n + T:ChestsOf("pouch", cl.key) end
    return n
  end
  local function earned(k) return T:FaireState().earnedBy[k] or 0 end
'''


def check(seed, load_addon):
    fails = []

    def ck(c, m):
        if not c:
            fails.append(m)

    def run(lua, code):
        r = lua.execute(HEAD + code + "\n  return table.concat(fails, '\\n')")
        if r:
            fails.extend(r.split("\n"))

    # ---------------------------------------------------------------- every source pays tickets, never a pouch
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % (seed % 2147483647))
    lua.execute("TapCatForever:SetClass('WARRIOR'); TapCatForever.db.ui.chat = true; TapCatForever.db.ui.testMode = true")
    run(lua, r'''
      ck(T.CHEST_BY_KEY.pouch.cost == nil and T.CHEST_BY_KEY.pouch.legacy, "the pouch is no longer sold and is kept for old stacks")
      ck(not T:ChestSetSources(2):find("Pouch", 1, true), "chest sets no longer name the pouch: " .. T:ChestSetSources(2))
      local f = T:FaireState()
      ck(f.pouchMigrated and f.tickets == 100 and earned("welcome") == 100 and f.tradeLeft == 900, "a new account: 100 welcome tickets")
      local p0 = pouches()
      ck(p0 == 0, "a new account has no pouches")

      -- anything that still asks for a pouch: 3 tickets for the Jar
      T:AwardChest("pouch", "Something old")
      ck(pouches() == 0 and earned("other") == 3 and T:FaireJar() == 3, "AwardChest(pouch) pays the Jar")
      ck(_notes[#_notes]:find("Something old: +", 1, true) and _notes[#_notes]:find("for your Ticket Jar (3 of 30 today)", 1, true), "its line: " .. _notes[#_notes])

      -- the Adventure clock in a zone: 3 Jar tickets, every 5th drop a Strongbox at the cat's level
      local cd = T:CD()
      cd.adv.tier, cd.adv.stage = 2, 1
      cd.adv.cleared[T.AdvStageCode(2, 1)] = true
      local strong0 = T:ChestsOf("strong")
      local log = {}
      local origLog = T.AdvLog
      T.AdvLog = function(self, s) log[#log + 1] = s; return origLog(self, s) end
      for i = 1, 5 do
        cd.adv.chestClock = 1e6
        T:AdvMobKilled({ name = "Slark", boss = 1, level = 12 })
      end
      T.AdvLog = origLog
      ck(cd.adv.clockDrops == 5, "five clock drops counted: " .. tostring(cd.adv.clockDrops))
      ck(earned("clock") == 12 and T:ChestsOf("strong") == strong0 + 1 and pouches() == 0, "4 x 3 tickets and a Strongbox: " .. earned("clock"))
      ck(T:ChestStamps("strong")[1].level == cd.level, "the Strongbox has the cat's level")
      local logs = table.concat(log, "|")
      ck(logs:find("Prize Tickets|r for your Ticket Jar from Slark", 1, true) and logs:find("Loot: an Adventurer's Strongbox from Slark", 1, true), "Adventure log: " .. logs)
      ck(T:FaireClockNext() == 5, "five drops to the next Strongbox")
      local zone = table.concat(T:AdvZoneSummary(2), " ")
      ck(zone:find("3 Prize Tickets for your Ticket Jar from boss kills", 1, true) and zone:find("Every 5th drop is an Adventurer's Strongbox: 5 drops to the next one.", 1, true), "the zone tooltip: " .. zone)
      -- raids keep the Raider's Hoard
      local hoard0 = T:ChestsOf("raid")
      local raid
      for i, t in ipairs(T.TIERS) do if t.raid then raid = i; break end end
      cd.adv.tier, cd.adv.stage = raid, 1
      cd.adv.cleared[T.AdvStageCode(raid, 1)] = true
      cd.adv.chestClock = 1e6
      T:AdvMobKilled({ name = "High Priest Venoxis", boss = 1, level = 63 })
      ck(T:ChestsOf("raid") == hoard0 + 1 and cd.adv.clockDrops == 5, "raid bosses still drop a Raider's Hoard")
      -- with the window open, a slim line under it: "3 Prize Tickets from Hogger" and the Jar's count
      if not T.window then T:ToggleWindow() end
      T.window:Show()
      T:FaireClockDrop({ name = "Hogger" })
      local toast
      for _, fr in ipairs(_frames) do if fr.item and fr.item.info and fr.shown then toast = fr end end
      ck(toast and toast.name:GetText():find("3 Prize Tickets from Hogger", 1, true) and toast.sub:GetText():find("Jar", 1, true),
        "the slim line: " .. tostring(toast and toast.name:GetText()))
      if toast then
        toast.scripts.OnEnter(toast)
        toast.scripts.OnClick(toast, "LeftButton")
        ck(not toast.shown, "a click dismisses it")
      end

      -- first kills: 5 tickets, paid in full
      local W = T.ADV_FIRST.world
      local oc = W.orChance
      W.orChance = 1
      local got = T:AdvFirstKillReward(2, { name = "Hogger", boss = 1, level = 11 })
      W.orChance = oc
      ck(earned("firstkill") == 5 and pouches() == 0 and got:find("5 Prize Tickets", 1, true), "a first kill pays 5 tickets: " .. tostring(got))

      -- the Jar: 30 a day for the account, then 10 TapCoins each instead
      local jar = T:FaireJar()
      local coins0 = T.db.coins
      local paid, overflow = 0, 0
      for _ = 1, 20 do local g, c = T:FairePouch("buddy", nil, nil, true); paid = paid + g; overflow = overflow + c end
      ck(T:FaireJar() == 30 and paid == 30 - jar, "the Jar stops at 30: " .. T:FaireJar())
      ck(T.db.coins - coins0 == overflow and overflow >= 10 * 20, "past the cap: 20 TapCoins each (1.9.0): " .. overflow)
      local _, _, text = T:FairePouch("present", "Mittens's present", nil, true)
      ck(text:find("full for today (30 of 30), so 20 TapCoins instead", 1, true), "full Jar words: " .. text)
      -- direct sources still pay in full with a full Jar
      local t0 = f.tickets
      T:FairePouch("milestone", "Copper Vein x25")
      ck(f.tickets == t0 + 10, "a milestone pays 10 tickets past the Jar's cap")

      -- profession milestone 25: through the real purchase
      local prof = T:MainProf()
      T:ProfState().gold = 1e15
      local m0 = earned("milestone")
      local ok = T:BuyOp(prof, 1, 25)
      ck(ok and earned("milestone") == m0 + 10 and pouches() == 0, "the 25th of a spot pays 10 tickets: " .. tostring(ok) .. " " .. (earned("milestone") - m0))

      -- class achievements: 10 tickets each, for any cat
      local earnedAch = T.db.classAch
      local mageAch = earnedAch and earnedAch.MAGE
      if mageAch then mageAch.c_lvl10 = nil end
      T:CD("MAGE").level = math.max(10, T:CD("MAGE").level)
      local c0 = earned("classach")
      T:CheckClassAchievements()
      ck(earned("classach") >= c0 + 10 and pouches() == 0, "a class achievement pays 10 tickets: " .. (earned("classach") - c0))

      -- fishing: by hand 10 tickets twice a day, then the Jar; the buddy's bottles go to the Jar
      T:TestNewDay()
      local odds = T.FISH_ODDS
      local op, ot, obp, obt = odds.pinchy, odds.treasure, odds.buddyPinchy, odds.buddyTreasure
      odds.pinchy, odds.treasure, odds.buddyPinchy, odds.buddyTreasure = 0, 1, 0, 1
      local b0 = earned("bottle")
      T:CatchFish(false); T:CatchFish(false)
      ck(earned("bottle") == b0 + 20, "two hand-reeled bottles: 10 each")
      local bu0 = earned("buddy")
      T:CatchFish(false)
      ck(earned("bottle") == b0 + 20 and earned("buddy") == bu0 + 3, "the third goes to the Jar")
      local bag = {}
      T:CatchFish(true, bag); T:CatchFish(true, bag)
      ck(bag.tickets == 6 and not bag.pouch and pouches() == 0, "the buddy's bottles: 3 Jar tickets each, offline too")
      T:TestNewDay()
      T:CatchFish(false)
      ck(earned("bottle") == b0 + 30, "a new day: hand bottles pay in full again")
      odds.pinchy, odds.treasure, odds.buddyPinchy, odds.buddyTreasure = op, ot, obp, obt

      -- expeditions: the pouch roll and the bonus rolls pay the Jar
      T.RollSkinSource = function() end
      local e = T.EXPEDITION_BY_KEY.elwynn
      local realChest = e.chest
      e.chest = { "pouch", 1 }
      local realTime, _t = time, time()
      time = function() return _t end
      local ok2, why = T:StartExpedition("elwynn", { "WARRIOR", "MAGE", "ROGUE" })
      ck(ok2, "expedition sent: " .. tostring(why))
      _t = _t + 3600
      T.db.expeditions.active[1].chance = 1
      local ex0 = earned("expedition")
      T:ClaimExpedition(1)
      time = realTime
      e.chest = realChest
      ck(earned("expedition") == ex0 + 3 and pouches() == 0, "a solo expedition's pouch is 3 Jar tickets")
      -- party expeditions and the Lucky Charm Sack go through the same call
      local pa0 = earned("party")
      T:AwardChestOrTickets("pouch", "Party expedition: Deadmines", "party", true, "MAGE")
      ck(earned("party") == pa0 + 3 and pouches() == 0, "a party expedition's pouch is 3 Jar tickets")
      ck(T:AwardChestOrTickets("strong", "Test", "party") == "an Adventurer's Strongbox", "other chests still drop")

      -- daily quests: tickets by tier; a saved pouch quest pays 8
      T.db.quests.day = ""
      T:EnsureQuests()
      for _, q in ipairs(T.db.quests.daily) do
        ck(q.key == nil and (q.tickets == 6 or q.tickets == 8 or q.tickets == 10), "a daily quest pays tickets: " .. tostring(q.tickets))
      end
      local q = T.db.quests.daily[1]
      q.tickets, q.key = nil, "pouch"
      q.base = -1e9
      local qt0, qc0 = earned("quest"), T:ChestCount()
      T:ClaimQuest(q)
      ck(earned("quest") == qt0 + 8 and pouches() == 0 and T:ChestCount() == qc0, "an old pouch quest pays 8 tickets")

      ck(pouches() == 0, "no source put a pouch in a bag")
      ck(T.CHEST_BY_KEY.pouch and T:ChestsOf("pouch") == 0, "no pouches")
    ''')

    # the sources name tickets where players read them (the present and party claims also run above)
    for name, want in (("Expeditions.lua", 'AwardChestOrTickets(e.chest[1], e.name, "expedition")'),
                       ("PartyExpeditions.lua", 'AwardChestOrTickets(main, label, "party"'),
                       ("Provisions.lua", 'AwardChestOrTickets(main, "Party expedition: " .. name, "party"'),
                       ("CompanionTreats.lua", 'FairePouch("present"'),
                       ("Professions.lua", '"milestone")'),
                       ("Core.lua", 'self:FairePouch("other", source, force)')):
        src = open(os.path.join(ROOT, name), encoding="utf-8").read()
        ck(want in src, "%s pays tickets: %s" % (name, want))
    for name in ("FairePouches.lua", "UI_FairePouches.lua"):
        src = open(os.path.join(ROOT, name), encoding="utf-8").read()
        ck("!" not in src.replace("~=", "") and "—" not in src, "%s: no exclamation marks or em dashes" % name)
    toc = open(os.path.join(ROOT, "TapCatForever.toc")).read().split()
    ck(toc.index("Faire.lua") + 1 == toc.index("FairePouches.lua") and toc.index("FairePouches.lua") + 1 == toc.index("UI_FairePouches.lua"),
       "FairePouches.lua and UI_FairePouches.lua after Faire.lua")

    # ---------------------------------------------------------------- the first login on an older save with pouches
    old = load_addon()
    old.execute(r'''
      local T = TapCatForever
      T.db.faire = nil
      for _, cl in ipairs(T.CLASSES) do T:CD(cl.key).chests = {} end
      -- 1,240 pouches over four cats and many stamps, plus junk
      local spread = { WARRIOR = { [5] = 101, [12] = 99, [30] = 200 }, MAGE = { [5] = 40, [20] = 3, [40] = 397 },
        ROGUE = { [8] = 150, [60] = 50 }, PRIEST = { [15] = 200 } }
      for class, t in pairs(spread) do T:CD(class).chests.pouch = t end
      T:CD("PRIEST").chests.pouch[33] = "junk"
      T:CD("PRIEST").chests.pouch.x = 5
      T:CD("ROGUE").chests.strong = { [8] = 2 }
    ''')
    save = old.execute(SER)
    lua = load_addon(login=False)
    lua.execute("TapCatForeverDB = " + save)
    lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    run(lua, r'''
      local f = T:FaireState()
      ck(f.pouchMigrated and f.oldPouches == 1240 and pouches() == 1240, "counted, nothing removed: " .. tostring(f.oldPouches) .. " " .. pouches())
      ck(f.tickets == 100 and f.tradeLeft == 900, "100 welcome tickets and the full allowance")
      ck(T:CD("PRIEST").chests.pouch[33] == nil and T:CD("PRIEST").chests.pouch.x == nil, "junk stamps cleaned")
      local w = _G.TapCatForeverPouchTrade
      ck(w and w:IsShown() and f.pouchAsked, "Silas's window shows once at login")
      local want = "Your cats are holding " .. T.Commas(1240) .. " Cat Treat Pouches. I will trade them for Prize Tickets: 3 tickets each, up to 900 tickets for your account. You can also bundle 4 of them into an Adventurer's Strongbox, or keep them and open them as before."
      ck(w.body:GetText() == want, "the offer: " .. tostring(w.body:GetText()))
      ck(w.lines:GetText():find("300 pouches for", 1, true) and w.lines:GetText():find("940 stay", 1, true), "Trade's line: " .. w.lines:GetText())
      ck(w.trade:IsShown() and w.bundle:IsShown() and w.keep:GetText() == "Keep them", "three buttons")
      ck(not T:FairePouchMigrate() and f.tickets == 100, "the migration runs once")
      ck(not w.body:GetText():find("!", 1, true) and not w.lines:GetText():find("!", 1, true), "no exclamation marks")

      -- the Treasure Bag: old pouch rows say so and have Trade and Bundle
      T:SetClass("WARRIOR")
      local bag = T.bag or T:CreateBag()
      bag:Show(); bag:Refresh()
      local r1 = bag.rows[1]
      ck(r1.chest.key == "pouch" and r1.name:GetText() == "Cat Treat Pouch (old)" and r1.trade:IsShown() and r1.bundle:IsShown(), "an old pouch row")
      local other
      for _, r in ipairs(bag.rows) do if r:IsShown() and r.chest and r.chest.key ~= "pouch" then other = r end end
      ck(other == nil or (not other.trade:IsShown()), "other rows have no Trade")
      r1.trade:GetScript("OnClick")(r1.trade)
      ck(w:IsShown(), "Trade on the row opens Silas's offer")

      -- Trade: lowest levels first, from every cat, until 900 tickets
      w.trade:GetScript("OnClick")(w.trade)
      ck(f.tickets == 1000 and f.tradeLeft == 0 and f.traded == 300 and pouches() == 940, "300 pouches for 900 tickets: " .. f.tickets .. " " .. pouches())
      ck(T:CD("WARRIOR").chests.pouch[5] == nil and T:CD("MAGE").chests.pouch[5] == nil and T:CD("ROGUE").chests.pouch[8] == nil
        and T:CD("WARRIOR").chests.pouch[12] == 90 and T:CD("MAGE").chests.pouch[40] == 397 and T:CD("PRIEST").chests.pouch[15] == 200, "lowest stamps went first")
      ck(select(2, T:FaireOldPouches()) == 0 and w.body:GetText():find("already traded the 900 tickets", 1, true), "the allowance is used: " .. w.body:GetText())
      ck(T:FaireTradePouches() == 0 and f.tickets == 1000, "it never refills")
      -- Bundle: every 4 of a stamp in each cat's bag
      local strongR = T:ChestsOf("strong", "ROGUE")
      w.bundle:GetScript("OnClick")(w.bundle)
      -- left: WARRIOR 12:90 30:200, MAGE 20:3 40:397, ROGUE 60:50, PRIEST 15:200 -> boxes 22+50, 0+99, 12, 50
      ck(T:ChestsOf("strong", "WARRIOR") == 72 and T:ChestsOf("strong", "MAGE") == 99 and T:ChestsOf("strong", "ROGUE") == strongR + 12
        and T:ChestsOf("strong", "PRIEST") == 50, "Strongboxes by cat")
      ck(T:CD("WARRIOR").chests.pouch[12] == 2 and T:CD("MAGE").chests.pouch[20] == 3 and T:CD("MAGE").chests.pouch[40] == 1
        and T:CD("ROGUE").chests.pouch[60] == 2 and pouches() == 8, "leftovers under 4 stay: " .. pouches())
      ck(T:CD("WARRIOR").chests.strong[30] == 50 and T:CD("MAGE").chests.strong[40] == 99, "each Strongbox keeps its pouches' level")
      ck(T:FaireBundlePouches() == 0 and T:CD("ROGUE").chests.strong[8] == 2, "Strongboxes are never bundled further")
      w.keep:GetScript("OnClick")(w.keep)
      ck(not w:IsShown() and pouches() == 8, "Keep them closes and changes nothing")
      -- the kept pouches still open as before
      local before = T:ChestsOf("pouch", "WARRIOR")
      T:OpenChest("pouch", true, 12)
      ck(T:ChestsOf("pouch", "WARRIOR") == before - 1, "an old pouch still opens")
    ''')
    # a second login on the saved result: no second welcome, nothing asked again
    save2 = lua.execute(SER)
    again = load_addon(login=False)
    again.execute("TapCatForeverDB = " + save2)
    again.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    run(again, r'''
      local f = T:FaireState()
      ck(f.tickets == 1000 and f.tradeLeft == 0 and not (_G.TapCatForeverPouchTrade and _G.TapCatForeverPouchTrade:IsShown()), "a later login changes nothing")
    ''')

    # ---------------------------------------------------------------- the real claim paths with the ticket branch forced
    # ClaimCompanionGift, GroupExpClaim and the Lucky Charm Sack in ProvisionsClaimParty roll with their file's local
    # random; force that roll so the ticket branch runs on every seed, then put it back.
    real = load_addon()
    real.execute("math.randomseed(%d)" % (seed % 2147483647))
    run(real, r'''
      local function forceRandom(fn, v)
        for i = 1, 255 do
          local n, orig = debug.getupvalue(fn, i)
          if not n then break end
          if n == "random" then
            debug.setupvalue(fn, i, function(...) if select("#", ...) > 0 then return orig(...) end return v end)
            return function() debug.setupvalue(fn, i, orig) end
          end
        end
        error("no random upvalue")
      end
      T:SetClass("MAGE")
      -- a companion present: the 30% ticket branch, 3 Prize Tickets for the Jar
      T.db.coins = 1e7
      ck(T:BuyCompanion("silver"), "a companion")
      T.CompanionTreatState(T).fond.silver = 35000
      local pr0, jar0, chests0, coins0 = earned("present"), T:FaireJar(), T:ChestCount(), T.db.coins
      local undo = forceRandom(T.ClaimCompanionGift, 0.1)
      local ok, what = T:ClaimCompanionGift("silver")
      undo()
      ck(ok and earned("present") == pr0 + 3 and T:FaireJar() == jar0 + 3, "a present pays 3 Jar tickets: " .. tostring(what) .. " " .. (earned("present") - pr0))
      ck(T:ChestCount() == chests0 and pouches() == 0 and T.db.coins == coins0, "no pouch and no TapCoins from a present")
      ck(type(what) == "string" and what:find("Prize Tickets", 1, true), "the present names its tickets: " .. tostring(what))
      ck(_notes[#_notes]:find("Ticket Jar", 1, true), "its chat line: " .. tostring(_notes[#_notes]))

      -- a normal (not raid) party expedition, won, every chest roll hits, with the Lucky Charm Sack
      local realTime, _t = time, time()
      time = function() return _t end
      local st = T.db.expeditions or {}
      T.db.expeditions = st
      st.active = st.active or {}
      local p = T.GroupExpPlace("dm")
      ck(p and not p.raid, "the Deadmines is a dungeon")
      local _, _, rolls = T.GroupExpRewards("dm", 3, 1, 2)
      ck(T.GroupExpChests("dm", 1) == "pouch" and rolls == 1, "a 1 h Normal dungeon trip: one pouch roll")
      st.group = { id = "abcdef", place = "dm", len = 3, diff = 1, start = _t - 3600, finish = _t - 1, seed = 5, power = 2000, need = 1000,
        chance = 1000, crate = "sack", players = { { name = "Me", power = 1000, cats = { "MAGE" } }, { name = "Friend", power = 1000, cats = { "WARRIOR" } } },
        mine = { "MAGE" } }
      local pa0, jar1, chests1 = earned("party"), T:FaireJar(), T:ChestCount()
      local undoG = forceRandom(T.GroupExpClaim, 0)
      local undoP = forceRandom(T.ProvisionsClaimParty, 0)
      local won = T:GroupExpClaim()
      undoG(); undoP()
      time = realTime
      ck(won == true and st.group == nil, "the party expedition came home a success")
      ck(earned("party") == pa0 + 6 and T:FaireJar() == jar1 + 6, "the pouch roll and the sack's roll: 3 Jar tickets each: " .. (earned("party") - pa0))
      ck(T:ChestCount() == chests1 and pouches() == 0, "no pouch from a party expedition")
      local saw = 0
      for i = math.max(1, #_notes - 8), #_notes do
        if _notes[i]:find("Party expedition: ", 1, true) and _notes[i]:find("Ticket Jar", 1, true) then saw = saw + 1 end
      end
      ck(saw == 2, "two chat lines name the Jar tickets: " .. saw)

      -- where players read about rewards: the Hall's Tradesman milestone and the Compendium's chest list
      local w = T.hallWin or T:CreateHallWindow()
      T.hallWin = w
      local lines = {}
      GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
      for i, c in ipairs(w.miles) do
        lines = {}
        if c.scripts.OnEnter then c.scripts.OnEnter(c) end
        local tip = table.concat(lines, "\n")
        local want = T.HALL_MILESTONES[i].chest == "pouch" and "(20 TapCoins and 10 Prize Tickets)." or ("TapCoins and " .. T.ChestRewardText(T.HALL_MILESTONES[i].chest) .. ").")
        ck(tip:find(want, 1, true) and not tip:find("and a chest", 1, true), "milestone " .. i .. " tooltip: " .. tip)
      end
      GameTooltip.AddLine = nil
      local loot
      for _, it in ipairs(T.ITEM_LIST) do if it.source == "loot" and it.rarity == 2 then loot = it; break end end
      local how = table.concat(T:HowToGet(loot), "\n")
      ck(how:find("Chests that can hold Uncommon cosmetics: ", 1, true) and not how:find("Pouch", 1, true), "the Compendium skips the old pouch: " .. how)
    ''')

    # ---------------------------------------------------------------- the design's examples, and trading in parts
    ex = load_addon()
    run(ex, r'''
      local f = T:FaireState()
      local function reset(n)
        for _, cl in ipairs(T.CLASSES) do T:CD(cl.key).chests = {} end
        T:CD("MAGE").chests.pouch = { [20] = n }
        f.tickets, f.tradeLeft, f.traded = 100, F.TRADE_ALLOWANCE, 0
      end
      reset(40); T:FaireTradePouches()
      ck(f.tickets == 220 and pouches() == 0, "40 pouches: 120 + 100 = 220 tickets")
      reset(6000); T:FaireTradePouches()
      ck(f.tickets == 1000 and pouches() == 5700, "6,000 pouches: 1,000 tickets and 5,700 left")
      -- in parts: never more than 900
      reset(40); T:FaireTradePouches()
      T:CD("MAGE").chests.pouch = { [25] = 400 }
      T:FaireTradePouches()
      ck(f.tickets == 1000 and f.tradeLeft == 0 and pouches() == 140, "trading in parts pays the same 900: " .. f.tickets)
      -- older and broken saves
      f.tradeLeft, f.bottles, f.oldPouches = "x", "y", -3
      T.faireChecked = nil
      f = T:FaireState()
      ck(f.tradeLeft == 0 and type(f.bottles) == "table" and f.oldPouches == 0, "broken fields cleaned")
      T.db.faire = { tickets = 5 }
      T.faireChecked = nil
      f = T:FaireState()
      ck(f.tradeLeft == 900 and f.tickets == 5 and not f.pouchMigrated, "an older Faire gets the full allowance")

      -- test boosts
      T.db.ui.testMode = true
      local keys = {}
      for _, b in ipairs(T.TEST_BOOSTS) do if b.group == "Faire" then keys[b.key] = b end end
      ck(keys.fairepouches and not keys.fairepouches.all and keys.fairehaul and not keys.fairehaul.all and keys.fairejar27 and keys.fairejar27.all, "the pouch test boosts")
      for _, cl in ipairs(T.CLASSES) do T:CD(cl.key).chests = {} end
      ck(T:TestBoost("fairepouches") and pouches() == 1240 and _G.TapCatForeverPouchTrade:IsShown(), "1,240 old pouches and the offer: " .. pouches())
      ck(T:TestBoost("fairejar27") and T:FaireJar() == 27, "the Jar to 27")
      ck(T:TestBoost("fairehaul") and T:ChestsOf("heroic") >= 150, "the Haul test chests")
      f.bottles.n = 2
      T:TestNewDay()
      ck(f.bottles.n == 0 and T:FaireJar() == 0, "a new day: the Jar and the hand bottles start over")
    ''')

    assert not fails, "faire pouches section:\n  " + "\n  ".join(fails)
    print("faire pouches section (no source drops a pouch: Adventure clock with every 5th a Strongbox, first kills, expeditions,"
          " party, class achievements, milestones, bottles, buddy, presents, quests, AwardChest; the Jar cap; the first login's"
          " 100 tickets and count; Trade lowest first up to 900 ever, Bundle 4 into a Strongbox, Keep; bag rows; boosts): all checks passed")
