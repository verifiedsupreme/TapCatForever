# 1.8.0 step 7: the Darkmoon Faire's ties to the 1.7.17 features (FaireTies.lua) and its test boosts.
#   Weekly Commissions pay 20 / 40 / 60 Prize Tickets (Journeyman, Master, Grand) in full on top of their
#     reward, once per commission (the board is the account's), and the board says so
#   the Guild Marks Quartermasters sell a Darkmoon Deck Box once a week for the whole account, for marks only
#   Trade Quests' Master Artisan weekly (1.9.0: picked) pays 50,000 TapCoins and 50 tickets with its Strongbox
#   the Faire's looks and companions work with Dye Vats and Companion Treats
#   an idle source's AddTickets(n, source, true) fills the Jar; the idle bounty set is open to other features
#   every test boost the design lists is registered (All only where it should be) and "New day" resets the
#     Jar, Sayge's Reading, the free reroll, the bottle cap and the Purse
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
  end
  local function tickets() return T:FaireState().tickets end
  local function earned(k) return T:FaireState().earnedBy[k] or 0 end
  local printed = {}
  local realPrint = T.Print
  T.Print = function(self, msg, ...) printed[#printed + 1] = tostring(msg); return realPrint(self, msg, ...) end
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

    lua = load_addon()
    lua.execute("math.randomseed(%d)" % (seed % 2147483647))
    lua.execute("TapCatForever:SetClass('MAGE'); TapCatForever.db.ui.chat = true; TapCatForever.db.ui.testMode = true")

    # ---------------------------------------------------------------- Weekly Commissions
    run(lua, r'''
      ck(F.COMMISSION_TICKETS[1] == 20 and F.COMMISSION_TICKETS[2] == 40 and F.COMMISSION_TICKETS[3] == 60, "20 / 40 / 60 tickets by tier")
      ck(T.FaireCommissionTickets({ tier = 2 }) == 40 and T.FaireCommissionTickets({ tier = 3 }) == 60
        and T.FaireCommissionTickets({ tier = "x" }) == 20 and T.FaireCommissionTickets(nil) == 20, "a broken tier is read safely")
      -- a damaged tier pays the same tier of tickets as of coins and Seals (TCF:CommissionTier)
      for _, bad in ipairs({ "2", 9, 0, 2.5, -1, {} }) do
        local cm = { tier = bad }
        ck(T:CommissionTier(cm) == T.COMMISSION_TIERS[1] and T.FaireCommissionTickets(cm) == F.COMMISSION_TICKETS[1],
          "a damaged tier " .. tostring(bad) .. " pays Journeyman tickets like its coins")
      end
      local st = T:CommissionState()
      st.week = T.QuestWeekKey()
      st.list = {}
      for tier = 1, 3 do
        for i, c in ipairs(T.COMMISSIONS) do
          if c.tier == tier and #st.list < tier then
            st.list[#st.list + 1] = { tpl = i, tier = tier, claimed = false,
              parts = { mining = { done = true, by = "MAGE" }, skinning = { done = true, by = "MAGE" }, cloth = { done = true, by = "MAGE" } } }
          end
        end
      end
      ck(#st.list == 3, "one commission of each tier")
      -- the Jar is full: commission tickets are direct, so they still pay in full
      T:FaireJar(); T:FaireState().jar.n = F.JAR_CAP
      for i = 1, 3 do
        local coins, chest, seals, tk = T:CommissionReward(st.list[i])
        ck(tk == F.COMMISSION_TICKETS[i], "the reward names its tickets: " .. tostring(tk))
        local t0, e0, c0, jar0 = tickets(), earned("commission"), db.coins, T:FaireJar()
        printed = {}
        ck(T:CommissionClaim(i), "commission " .. i .. " claimed")
        ck(tickets() == t0 + tk and earned("commission") == e0 + tk, "commission " .. i .. " pays " .. tk .. " tickets: " .. (tickets() - t0))
        ck(db.coins == c0 + coins and T:FaireJar() == jar0, "its TapCoins as before, nothing through the Jar")
        local said = table.concat(printed, " / ")
        ck(said:find(tk .. " Prize Tickets", 1, true), "a chat line names the tickets: " .. said)
        clean(said, "commission chat")
        local t1 = tickets()
        ck(not T:CommissionClaim(i) and tickets() == t1, "once per commission")
      end
      -- the board shows the tickets in the reward and its tooltip
      st.list[1].claimed = false
      T:ToggleCommissions()
      local f = T.commissionWin
      ck(f and f:IsShown(), "the board opens")
      if f then
        f.tabs[1].scripts.OnClick(f.tabs[1]); f:Refresh()
        local head = f.commHead
        local txt = head and head.reward:GetText() or ""
        ck(txt:find("Darkmoon_01", 1, true) and txt:find("20", 1, true), "the reward shows the ticket and its count: " .. txt)
        local lines = {}
        local realAdd = GameTooltip.AddLine
        GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
        if head then head.claim:GetScript("OnEnter")(head.claim) end
        GameTooltip.AddLine = realAdd
        local tip = table.concat(lines, " / ")
        ck(tip:find("20 Prize Tickets", 1, true), "the Claim tooltip names the tickets: " .. tip)
        clean(tip, "Claim tooltip")
        T:ToggleCommissions()
      end
      st.list[1].claimed = true
    ''')

    # ---------------------------------------------------------------- the Guild Marks Quartermaster's Deck Box
    run(lua, r'''
      local G = T.QM_GOOD_BY_KEY.gm_deckbox
      ck(G and G.limit == "weekly" and G.kind == "chest" and G.rank == 2 and G.marks == F.QM_DECKBOX_MARKS and G.coins == 0,
        "a weekly Deck Box for marks only, at Apprentice")
      clean(G and G.desc, "Deck Box good"); clean(G and G.name, "Deck Box name")
      ck(G and G.desc:find("Epic or better", 1, true) and G.desc:find("whole account", 1, true), "the tooltip says how it works")
      local craft = "tailoring"
      local ps = T:ProfState()
      local realCraft = T.CraftProf
      T.CraftProf = function() return craft end
      local d = T.DepthState(T)
      d.rep[craft] = 300
      T:GuildMarks(craft)
      d.marks[craft] = 5000
      local boxes0, t0 = T:FaireState().deckBoxes, tickets()
      local ok, why = T:BuyQuartermasterGood("gm_deckbox", craft)
      ck(ok, "bought: " .. tostring(why))
      ck(T:FaireState().deckBoxes == boxes0 + 1 and d.marks[craft] == 5000 - F.QM_DECKBOX_MARKS and tickets() == t0, "a Deck Box for 800 marks, no tickets")
      ok, why = T:BuyQuartermasterGood("gm_deckbox", craft)
      ck(not ok and tostring(why):find("this week", 1, true), "once a week: " .. tostring(why))
      clean(why, "weekly refusal")
      -- the whole account: another cat can't buy a second one this week
      T:SetClass("WARRIOR")
      local dw = T.DepthState(T)
      dw.rep[craft] = 300; T:GuildMarks(craft); dw.marks[craft] = 5000
      ck(not T:BuyQuartermasterGood("gm_deckbox", craft), "one a week for the whole account")
      T:SetClass("MAGE")
      -- next week it is on sale again (and the test boost puts it back on sale now)
      db.guildQM.weekly.gm_deckbox = "19990105"
      ck(T:BuyQuartermasterGood("gm_deckbox", craft), "on sale again next week")
      ck(T:TestBoost("fairedeckqm") and T:BuyQuartermasterGood("gm_deckbox", craft), "the test boost puts it on sale again")
      -- below Apprentice it waits
      db.guildQM.weekly.gm_deckbox = "19990105"
      d.rep[craft] = 0
      why = T:QuartermasterProblem("gm_deckbox", craft)
      ck(why and why:find("Apprentice", 1, true), "Apprentice and up: " .. tostring(why))
      T.CraftProf = realCraft
      -- a Deck Box always holds Epic or better
      for _ = 1, 20 do
        T:FaireAddDeckBox(1)
        local r = T:FaireOpenDeckBox()
        ck(r and r[1] and r[1].r >= 4, "a Deck Box card is Epic or better: " .. tostring(r and r[1] and r[1].r))
      end
    ''')

    # ---------------------------------------------------------------- Trade Quests' Master Artisan weekly
    run(lua, r'''
      local realOpen = T.QuestCounterOpen
      T.QuestCounterOpen = function() return true end
      db.quests.week = ""
      T:EnsureQuests()
      local found = false
      for _, tpl in ipairs(T:WeeklyChoices()) do if tpl[1] == "Master Artisan" then found = true end end
      ck(found, "Master Artisan is one of the weekly choices while a cat has a trade")
      ck(T:PickWeekly("Master Artisan"), "and can be picked")
      local w = db.quests.weekly[1]
      T.QuestCounterOpen = realOpen
      ck(w and w.name == "Master Artisan", "Master Artisan is the weekly")
      if w and w.name == "Master Artisan" then
        -- (1.9.1) its tier 1: 20 orders (1.9.0: 15), 40,000 TapCoins, 25 tickets and a Strongbox
        ck(w.reward == 40000 and w.goal == 20 and w.tickets == 25 and w.key == "strong" and w.kind == "weekly", "Master Artisan: 20 orders, 40,000 TapCoins, 25 tickets and a Strongbox")
        ck(w.goals and w.goals[2] == 40 and w.goals[3] == 75, "Master Artisan's tiers: 20 / 40 / 75 orders")
        w.base = T.QUEST_COUNTERS[w.counter](db) - w.goal; w.char, w.others = nil, nil
        local t0, c0, s0 = tickets(), db.coins, T:ChestsOf("strong")
        T:ClaimQuest(w)
        ck(tickets() == t0 + 25 and db.coins == c0 + 40000 and T:ChestsOf("strong") == s0 + 1, "and pays them")
      end
    ''')

    # ---------------------------------------------------------------- Dye Vats and Companion Treats
    run(lua, r'''
      T:TestBoost("faireprizes")
      local coat = T.ITEMS.set_dmf_coat
      ck(coat and T:Owned()[coat.id], "the Carnival Coat is owned")
      if coat then
        T:Equip(coat)
        db.dyeVat = 1
        local ps = T:ProfState()
        ps.mats.dye_red = 5
        ck(T:ApplyDye("chest", "dye_red"), "the Carnival Coat takes a dye")
        local a = T:GetAppearance().chest
        ck(a and a.dyed and a ~= coat, "and shows dyed")
        ck(T:WashDye("chest") and T:GetAppearance().chest == coat, "and washes out")
      end
      -- the Faire's companion cats can be fed like every other
      local cs = T:CompanionState()
      ck(T.COMPANION_BY_KEY.dmprowler and T:CompanionOwned("dmprowler"), "the Darkmoon Prowler is a companion you own")
      ck(T.CompanionFavourite("dmprowler") and T.CompanionFavourite("silassaber"), "each has a favourite treat")
      local ps = T:ProfState()
      ps.mats.longjaw = 3
      local ok, why = T:FeedCompanion("longjaw", 1, "dmprowler")
      ck(ok and T:CompanionFondness("dmprowler") > 0, "the Prowler eats a treat: " .. tostring(why))
    ''')

    # ---------------------------------------------------------------- idle sources and later features
    run(lua, r'''
      local f = T:FaireState()
      f.jar.day, f.jar.n = "", 0
      local g, c = T:AddTickets(10, "idle", true)
      ck(g == 10 and c == 0 and T:FaireJar() == 10 and earned("idle") == 10, "an idle source's tickets fill the Jar")
      f.jar.n = F.JAR_CAP
      g, c = T:AddTickets(10, "idle", true)
      ck(g == 0 and c == F.JAR_OVERFLOW_COINS, "and pays TapCoins once the Jar is full")
      ck(type(T.QUEST_IDLE) == "table" and type(T.QUEST_COUNTERS) == "table", "later features can add idle bounties")
    ''')

    # ---------------------------------------------------------------- the design's test boosts
    run(lua, r'''
      local keys = {}
      for _, b in ipairs(T.TEST_BOOSTS) do if b.group == "Faire" then keys[b.key] = b end end
      -- { key, part of All }
      local want = {
        { "faire100", true }, { "faire1000", true }, { "fairetokens", true },
        { "fairecoffer", true }, { "fairebox", true },
        { "fairelegpity", true }, { "faireepicpity", true }, { "fairefeat", false },
        { "fairecards", true }, { "faireshort", true }, { "fairegilded", true }, { "fairespares", false },
        { "fairebounties", true }, { "fairepunch5", true }, { "faireweek", false },
        { "fairebanner", false }, { "fairepouches", false }, { "fairehaul", false }, { "fairedeckqm", false },
      }
      for _, w in ipairs(want) do
        local b = keys[w[1]]
        ck(b, "boost " .. w[1])
        if b then
          ck((b.all and true or false) == w[2], "boost " .. w[1] .. (w[2] and " is in All" or " is not in All"))
          clean(b.label, "boost label " .. w[1])
        end
      end
      for k, b in pairs(keys) do clean(b.label, "boost label " .. k) end
      -- "New day": the Jar, Sayge's Reading, the free reroll, the hand-bottle cap and the Purse
      for _, k in ipairs({ "faire", "fairebounties", "fairepouches", "quests" }) do ck(T.TEST_DAY_RESETS[k], "day reset " .. k) end
      local f = T:FaireState()
      T:FaireJar(); f.jar.n = 20
      f.readingDay = date("%Y%m%d")
      f.bottles.day, f.bottles.n = date("%Y%m%d"), 2
      local b = T:FaireBountyState()
      b.freeDay, b.purseDay = "x", "y"
      ck(T:TestNewDay() > 0, "a new day")
      ck(T:FaireJar() == 0 and T:FaireReadingReady() and f.bottles.n == 0 and b.freeDay == "" and b.purseDay == "", "New day resets the Faire's daily limits")
      -- every Faire boost runs without an error
      for k, bb in pairs(keys) do
        local ok, err = pcall(bb.fn, T)
        ck(ok, "boost " .. k .. " runs: " .. tostring(err))
      end
      ck(T:TestBoostAll("Faire") >= 12, "All Faire boosts")
    ''')

    if fails:
        raise AssertionError("faire ties: " + "; ".join(fails))
    print("faire ties section (Weekly Commissions pay 20/40/60 tickets in full and the board says so, the Quartermasters' weekly Deck Box for marks, "
          "Master Artisan picked for 40,000 with 25 tickets at tier 1, Carnival looks take dyes, Faire companions eat treats, idle tickets into the Jar, every design test boost and the New day reset): all checks passed")
