# 1.7.17 Trade Quests (TradeQuests.lua): profession counters on the quest board (work orders, crafts, glints,
# herbs, fish, dishes, bandages), daily templates and the weekly Master Artisan, only offered for a trade one of
# the cats has. The Weekly Commissions (Commissions.lua, UI_Commissions.lua): tiers by reach (kept after a sale,
# every commission within reach), parts from cats of each family (their own bags, a shipping fee, rep and Renown
# points on the spot), couriers for a missing family (TapCoins and three times the goods, rep but no Renown
# points), amounts within the bag share, optional provisions, the account's reward (TapCoins, a chest, Seals), the Seal shop
# (the Grand Artisan title and three companions), the weekly change, old saves, and the board and Quests panel.
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")


def check(seed, load_addon):
    # plain, friendly player text: no exclamation marks, no em dashes
    for fn in ("TradeQuests.lua", "Commissions.lua", "UI_Commissions.lua", os.path.join("notes", "1.7.17", "tradequests.md")):
        src = open(os.path.join(ROOT, fn), encoding="utf-8").read()
        assert "—" not in src, "trade quests: an em dash in " + fn
        assert "!" not in src.replace("~=", ""), "trade quests: an exclamation mark in " + fn

    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local db = T.db
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end

      ------------------------------------------------ phase 1: counters and templates
      local C = T.QUEST_COUNTERS
      for _, k in ipairs({ "ordersFilled", "crafted", "fishCaught", "herbsHarvested", "glints", "dishesCooked", "bandagesUsed" }) do
        ck(type(C[k]) == "function" and type(C[k](db)) == "number", "a counter: " .. k)
      end
      local names = {}
      for _, t in ipairs(T.QUEST_TEMPLATES.daily) do names[t[1]] = t end
      for _, n in ipairs({ "Rush Order", "Busy Paws", "Glint Hunter", "Green Paws", "Catch of the Day", "Kitchen Duty", "Field Medic" }) do
        local t = names[n]
        ck(t and C[t[3]] and #t[4] == #t[5] and t[5][#t[5]] <= 90, "daily template, paid like the others: " .. n)
      end
      local wk = false
      -- (1.9.1) Master Artisan counts the same orders on ordersWeek, at most 12 a server day
      for _, t in ipairs(T.QUEST_TEMPLATES.weekly) do if t[1] == "Master Artisan" and t[3] == "ordersWeek" then wk = true end end
      ck(wk and type(C.ordersWeek) == "function", "the weekly Master Artisan")

      -- three cats, one per family
      T:SetClass("WARRIOR")
      local sw = T:ProfState("WARRIOR")
      local sr = T:ProfState("ROGUE")
      local sm = T:ProfState("MAGE")
      ck(T:MainProf("WARRIOR") == "mining" and T:MainProf("ROGUE") == "skinning" and T:MainProf("MAGE") == "cloth", "families")

      -- a profession quest only for a trade one of the cats has
      ck(not T:QuestCounterOpen("fishCaught") and not T:QuestCounterOpen("dishesCooked"), "no fishing or cooking quests before they are learned")
      ck(T:QuestCounterOpen("crafted") and T:QuestCounterOpen("ordersFilled") and T:QuestCounterOpen("taps"), "crafting, orders and the old ones are always open")
      for _ = 1, 40 do
        db.quests.day = ""; db.quests.week = ""
        T:EnsureQuests()
        for _, q in ipairs(db.quests.daily) do
          ck(q.counter ~= "fishCaught" and q.counter ~= "dishesCooked" and q.counter ~= "herbsHarvested" and q.counter ~= "bandagesUsed",
            "a quest for a trade nobody has: " .. q.name)
        end
      end
      sm.runEarned = 1e17     -- the Mage's business opens every profession
      ck(T:QuestCounterOpen("fishCaught") and T:QuestCounterOpen("dishesCooked") and T:QuestCounterOpen("bandagesUsed") and T:QuestCounterOpen("herbsHarvested"),
        "open once one cat (the Mage, not the one you play) has them")
      local seen = {}
      for _ = 1, 80 do
        db.quests.day = ""
        T:EnsureQuests()
        for _, q in ipairs(db.quests.daily) do seen[q.counter] = true end
      end
      ck(seen.fishCaught and seen.ordersFilled and seen.crafted, "profession quests turn up on the board")

      -- the counters count what is done by hand
      local st = db.stats
      local g0 = C.glints(db)
      sw.ops.mining[2].n = 1
      T.WorkshopTest.reset()
      T.WorkshopTest.setGlint({ fam = "mining", i = 2, ends = GetTime() + 5 })
      T.toolNext = {}
      T:GatherClick("mining", 2)
      ck(C.glints(db) == g0 + 1, "a glint clicked counts")
      T:SetClass("MAGE")
      local h0 = C.herbsHarvested(db)
      sm.gold = 1e9
      local okP, whyP = T:Plant(1, "peacebloom")
      ck(okP, "planted: " .. tostring(whyP))
      local g = sm.garden
      ck(g and g.plots[1] and g.plots[1].seed == "peacebloom", "a seed in the first plot")
      if g and g.plots[1] then g.plots[1].grown = 1e9 end
      T:PlotClick(1)
      ck(C.herbsHarvested(db) == h0 + 1, "a plot harvested by hand counts")
      -- the gardener's harvests don't
      g.gl = 1
      g.want[1] = "peacebloom"
      local herbs0, h1 = sm.mats.peacebloom or 0, C.herbsHarvested(db)
      T:ProfAdvance(600)
      ck((sm.mats.peacebloom or 0) > herbs0, "the gardener harvested: " .. tostring(sm.mats.peacebloom))
      ck(C.herbsHarvested(db) == h1, "the gardener's harvests don't count")
      -- nor do the fishing buddy's catches
      sm.fish = { spot = 1, buddy = 1, bp = 0 }
      local fish0, caught0 = 0, C.fishCaught(db)
      for _, n in pairs(sm.mats) do fish0 = fish0 + n end
      T:ProfAdvance(3600)
      local fish1 = 0
      for _, n in pairs(sm.mats) do fish1 = fish1 + n end
      ck(fish1 > fish0, "the fishing buddy caught something")
      ck(C.fishCaught(db) == caught0, "the fishing buddy's catches don't count")
      sm.fish.buddy = 0
      -- cooking: by hand counts, the sous-chef doesn't
      local d0 = C.dishesCooked(db)
      local c = sm.cook or {}
      sm.cook = c; c.known = c.known or {}; c.known.d_wolf = true
      sm.mats.mildspice, sm.mats.wolfmeat = 10, 10
      ck(T:CookKnown("d_wolf"), "cooked by hand")
      ck(C.dishesCooked(db) == d0 + 1, "a dish cooked by hand counts")
      ck(T:CookKnown("d_wolf", true) and C.dishesCooked(db) == d0 + 1, "the sous-chef's dish doesn't")
      -- bandages used in Adventure
      local b0 = C.bandagesUsed(db)
      sm.mats.b_linen = 3
      local run = { t = 100, bandageReady = 0, catHP = 1, catMax = 100 }
      T.AdvEvent = T.AdvEvent or function() end
      ck(T:UseBandage(run) and C.bandagesUsed(db) == b0 + 1, "a bandage used counts")
      T:SetClass("WARRIOR")
      -- a work order filled: the Rush Order quest moves and pays
      local quest = { name = "Rush Order", desc = "", counter = "ordersFilled", goal = 1, reward = 30, icon = "INV_Scroll_03",
        base = C.ordersFilled(db), claimed = false, kind = "daily" }
      db.quests.daily[1] = quest
      ck(T:QuestProgress(quest) == 0, "no order yet")
      local orders = T:WorkOrders("blacksmithing")
      local o = orders[1]
      o.kind, o.key, o.n, o.got = "mat", "copper", 5, 0
      sw.mats.copper = 10
      local w0 = C.ordersWeek(db)
      ck(T:FillOrder(o.id, "blacksmithing") == true, "order filled")
      ck(T:QuestProgress(quest) == 1, "the order counts for the quest")
      ck(C.ordersWeek(db) == w0 + 1, "and for Master Artisan's count")
      local coins0 = db.coins
      T:ClaimQuest(quest)
      ck(quest.claimed and db.coins == coins0 + 30, "claimed: 30 TapCoins")

      ------------------------------------------------ phase 2: the Weekly Commissions
      -- old saves: nothing, or junk, loads
      db.commissions = nil
      local list, cs = T:CommissionBoard()
      ck(type(list) == "table" and cs.seals == 0 and cs.done == 0, "a save without commissions")
      db.commissions = { seals = "x", list = { { tpl = 999 }, "junk" }, week = cs.week, bought = 5 }
      list, cs = T:CommissionBoard()
      local junk = false
      for _, cm in ipairs(list) do if type(cm) ~= "table" or cm.tpl == 999 then junk = true end end
      ck(not junk and cs.seals == 0 and type(cs.bought) == "table", "junk in a save is cleaned up")
      db.commissions = nil
      -- a brand-new account (no spots owned): no commission it couldn't do yet
      for _, s in ipairs({ sw, sr, sm }) do
        for _, f in ipairs(T.FAMILY_KEYS) do for i = 1, #s.ops[f] do s.ops[f][i].n = 0 end end
        s.commReach, s.spotsOpen = nil, nil
      end
      list = T:CommissionBoard()
      ck(#list == 0 and T:CommissionReach() == 1, "a brand-new account: nothing posted yet: " .. #list)
      -- the Warrior owns its second spot, so its third opens: a Journeyman commission joins this week's board
      sw.ops.mining[1].n, sw.ops.mining[2].n = 1, 1
      ck(T:CommissionReach() == 3, "reach: the third spot")
      list = T:CommissionBoard()
      ck(#list == 1 and T:CommissionTier(list[1]).key == "journeyman", "the Journeyman commission, the same week: " .. #list)
      ck(T:CommissionTemplate(list[1]).top <= 3, "a Journeyman commission within reach: " .. T:CommissionTemplate(list[1]).name)
      ck(#T:CommissionBoard() == 1, "and only once")
      for _ = 1, 30 do
        for _, cm in ipairs(T:RollCommissions()) do
          ck(T:CommissionTemplate(cm).top <= 3, "every roll within reach: " .. T:CommissionTemplate(cm).name)
        end
      end
      -- the Warrior reaches the Renown spots: all three tiers next week
      for i = 1, 6 do sw.ops.mining[i].n = 30 end
      sw.renown, sw.renownEver = 120, 120
      ck(T:CommissionReach() >= 7, "reach: the seventh spot")
      T.QuestWeekKey = function() return "29990101" end
      list, cs = T:CommissionBoard()
      ck(#list == 3, "three commissions once the Renown spots are open: " .. #list)
      local tiers = {}
      for i, cm in ipairs(list) do tiers[i] = T:CommissionTier(cm).key end
      ck(tiers[1] == "journeyman" and tiers[2] == "master" and tiers[3] == "grand", "one per tier")
      local grand = list[3]
      local tpl = T:CommissionTemplate(grand)
      ck(tpl.top <= T:CommissionReach(), "a grand commission within reach: " .. tpl.name)
      ck(grand.prov and grand.prov.dish and grand.prov.dish.n > 0 and not list[1].prov, "provisions on Master and Grand only")
      -- amounts grow with the family's best Renown: the Warrior's ore asks more than the base
      local base = tpl.parts.mining.mats[1][2]
      ck(grand.parts.mining.mats[1][2] >= base * 2, "the mining part scales with Renown 120: " .. grand.parts.mining.mats[1][2] .. " vs " .. base)
      ck(grand.parts.cloth.mats[1][2] < grand.parts.mining.mats[1][2] or tpl.parts.cloth.mats[1][2] > base, "the cloth part goes by the cloth cats' Renown")
      -- no amount is more than three quarters of the bag's stack, however far the cats have come
      local share = math.max(10, math.floor(T:MatStackCap() * 0.75 / 10) * 10)
      local function underShare(l, what)
        for _, cm in ipairs(l) do
          for _, f in ipairs(T.FAMILY_KEYS) do
            for _, m in ipairs(cm.parts[f].mats) do ck(m[2] <= share, what .. ": " .. m[2] .. " > " .. share) end
          end
        end
      end
      underShare(list, "at most the bag share")
      local ops0, ren0 = {}, sw.renown
      for i = 1, 6 do ops0[i] = sw.ops.mining[i].n; sw.ops.mining[i].n = 5000 end
      sw.renown = 1e6
      underShare(T:RollCommissions(), "at most the bag share, late in the game")
      for i = 1, 6 do sw.ops.mining[i].n = ops0[i] end
      sw.renown = ren0
      -- selling the business doesn't lower the reach: what a cat opened stays reached
      local ops1 = {}
      for i = 1, 6 do ops1[i] = sw.ops.mining[i].n; sw.ops.mining[i].n = 0 end
      ck(T:CommissionReach() >= 7, "reach after the Warrior's spots are gone: " .. T:CommissionReach())
      for i = 1, 6 do sw.ops.mining[i].n = ops1[i] end

      -- the Journeyman commission, part by part
      local J = list[1]
      local id = 1
      local need = T:CommissionNeed(J, "mining", "WARRIOR")
      ck(#need >= 2 and need[1].key == T.FAMILIES.mining.ops[J.parts.mining.mats[1][1]][2], "the Warrior brings its ore")
      ck(T:CommissionPartProblem(id, "mining", "WARRIOR"):find("You need", 1, true), "not without the ore")
      for _, e in ipairs(need) do sw.mats[e.key] = e.n + 5 end
      sw.gold = 0
      local fee = T:CommissionShipFee("WARRIOR")
      ck(fee >= T.COMMISSION_SHIP_MIN, "a shipping fee: " .. fee)
      ck(T:CommissionPartProblem(id, "mining", "WARRIOR"):find("shipping fee", 1, true), "not without the shipping fee")
      sw.gold = fee + 100
      local rep0, rp0 = T:WithTradeClass("WARRIOR", function(me) return me:GuildRep("blacksmithing"), me:RenownPoints() end)
      local ok, why = T:CommissionTurnIn(id, "mining", "WARRIOR")
      ck(ok, "the ore is in: " .. tostring(why))
      for _, e in ipairs(need) do ck(sw.mats[e.key] == 5, "the ore came from the Warrior's bags: " .. e.key) end
      ck(math.abs(sw.gold - 100) < 1, "the fee paid in the Warrior's Trade Gold")
      local rep1, rp1 = T:WithTradeClass("WARRIOR", function(me) return me:GuildRep("blacksmithing"), me:RenownPoints() end)
      ck(rep1 == rep0 + T.COMMISSION_TIERS[1].rep and rp1 == rp0 + T.COMMISSION_TIERS[1].rp, "rep and Renown points on the spot")
      ck(J.parts.mining.done and J.parts.mining.by == "WARRIOR", "the part is done")
      ck(not T:CommissionTurnIn(id, "mining", "WARRIOR"), "not twice")
      ck(not T:CommissionClaim(id), "no reward with one part")
      -- the Rogue brings leather (from its own bags; the Warrior's leather doesn't count)
      local nr = T:CommissionNeed(J, "skinning", "ROGUE")
      for _, e in ipairs(nr) do sw.mats[e.key] = e.n * 5 end
      ck(T:CommissionPartProblem(id, "skinning", "ROGUE"), "another cat's goods don't count")
      for _, e in ipairs(nr) do sr.mats[e.key] = e.n end
      sr.gold = 1e9
      ck(T:CommissionTurnIn(id, "skinning", "ROGUE"), "the leather is in")
      for _, e in ipairs(nr) do ck((sr.mats[e.key] or 0) == 0, "from the Rogue's bags") end
      -- no cloth cat with cloth: the Warrior hires a courier (three times its own ore of the same tiers, and TapCoins)
      local nc, courier = T:CommissionNeed(J, "cloth", "WARRIOR")
      ck(courier, "a Warrior brings cloth by courier")
      for k, e in ipairs(nc) do
        local m = J.parts.cloth.mats[k]
        ck(e.key == T.FAMILIES.mining.ops[m[1]][2] and e.n == m[2] * 3, "three times the same tiers of ore: " .. tostring(e.key) .. " " .. e.n)
        sw.mats[e.key] = e.n
      end
      sw.gold = 1e9
      db.coins = 10
      ck(T:CommissionPartProblem(id, "cloth", "WARRIOR"):find("courier costs", 1, true), "a courier needs TapCoins")
      db.coins = 5000
      local crep0, crp0 = T:WithTradeClass("WARRIOR", function(me) return me:GuildRep("blacksmithing"), me:RenownPoints() end)
      ck(T:CommissionTurnIn(id, "cloth", "WARRIOR"), "the courier brings the cloth part")
      local crep1, crp1 = T:WithTradeClass("WARRIOR", function(me) return me:GuildRep("blacksmithing"), me:RenownPoints() end)
      ck(crep1 == crep0 + T.COMMISSION_TIERS[1].rep and crp1 == crp0, "a courier earns the reputation but no Renown points: " .. crp0 .. " -> " .. crp1)
      ck(db.coins == 5000 - T.COMMISSION_TIERS[1].courier and J.parts.cloth.courier, "the courier's TapCoins")
      ck(T:CommissionReady(id), "ready to claim")
      -- the reward: TapCoins, a chest, Seals for the account
      local coins1, chests1 = db.coins, T:ChestCount()
      ok, why = T:CommissionClaim(id)
      ck(ok, "claimed: " .. tostring(why))
      ck(db.coins == coins1 + T.COMMISSION_TIERS[1].coins, "TapCoins")
      ck(T:ChestCount() == chests1 + 1, "a chest")
      cs = T:CommissionState()
      ck(cs.seals == 1 and cs.done == 1 and db.stats.commissions == 1, "a Seal: " .. cs.seals)
      ck(not T:CommissionClaim(id), "claimed once")
      ck(not T:CommissionTurnIn(id, "cloth", "WARRIOR"), "nothing more after the claim")

      -- provisions: one more Seal and a quarter more TapCoins
      local M = list[2]
      for _, f in ipairs(T.FAMILY_KEYS) do M.parts[f].done = true; M.parts[f].by = "WARRIOR" end
      local c0, _, s0 = T:CommissionReward(M)
      sm.mats.d_wolf, sm.mats.b_linen, sm.mats.p_lion = 0, 0, 0
      sr.mats.d_wolf = M.prov.dish.n - 1
      ck(not T:CommissionProvide(2, "dish"), "not enough dishes on one cat")
      sr.mats.d_wolf, sr.mats.d_smallfish = M.prov.dish.n - 1, 1
      ck(T:CommissionProvide(2, "dish") and (sr.mats.d_wolf or 0) + (sr.mats.d_smallfish or 0) == 0, "dishes of any kind")
      sm.mats.b_linen, sm.mats.p_lion = M.prov.bandage.n, M.prov.potion.n
      ck(T:CommissionProvide(2, "bandage") and T:CommissionProvide(2, "potion"), "bandages and potions from the Mage")
      local c1, _, s1 = T:CommissionReward(M)
      ck(s1 == s0 + 1 and c1 == math.floor(c0 * 1.25 + 0.5), "provisions: +1 Seal, +25% TapCoins")
      ck(T:CommissionClaim(2) and T:CommissionState().seals == 1 + s1, "the Master commission claimed")

      -- the Seal shop
      cs = T:CommissionState()
      cs.seals = 5
      ck(not T:CommissionBuy("title"), "the title needs 10 Seals")
      cs.seals = 100
      ck(T:CommissionBuy("title") and db.titles["Grand Artisan"] and cs.seals == 90, "Grand Artisan bought")
      ck(not T:CommissionBuy("title"), "once")
      local why2 = T:CompanionBuyProblem("commforge")
      ck(why2 and why2:find("Commission Seals", 1, true), "a commission companion isn't sold for TapCoins: " .. tostring(why2))
      ck(not T:BuyCompanion("commforge"), "BuyCompanion refuses it")
      ck(T:CommissionBuy("commforge") and T:CompanionOwned("commforge") and cs.seals == 70, "Forge-Tempered Saber for 20 Seals")
      for _, e in ipairs(T.COMMISSION_SHOP) do
        if e.kind == "companion" then
          local cc = T.COMPANION_BY_KEY[e.key]
          ck(cc and cc.price == 0 and cc.seals == e.seals and not cc.tier, "a Seal companion: " .. e.key)
        end
      end

      -- a new week: a new board, the Seals stay
      T.QuestWeekKey = function() return "29990108" end
      list, cs = T:CommissionBoard()
      ck(#list == 3 and not list[1].claimed and cs.seals == 70 and cs.done == 2, "a new week: new commissions, Seals kept")

      -- a sale: the Rogue owned six spots and sells its business; the spots are gone, its reach stays
      sr.commReach, sr.spotsOpen = nil, nil
      for i = 1, 6 do sr.ops.skinning[i].n = 10 end
      sr.lifetime, sr.renown, sr.renownEver = 1e12, 0, 0
      sw.renown, sw.renownEver, sw.commReach, sw.spotsOpen = 0, 0, nil, nil
      for i = 1, #sw.ops.mining do sw.ops.mining[i].n = 0 end
      ck(T:WithTradeClass("ROGUE", function(me) return me:PrestigeTrade() end) ~= false, "the Rogue sells its business")
      ck(sr.ops.skinning[6].n == 0 and (sr.commReach or 0) >= 6, "the reach is remembered at the sale: " .. tostring(sr.commReach))
      ck(T:CommissionReach() >= 6, "reach after the sale: " .. T:CommissionReach())
      T.QuestWeekKey = function() return "29990115" end
      list = T:CommissionBoard()
      ck(#list >= 2 and T:CommissionTier(list[2]).key == "master", "the Master commission is still posted after a sale: " .. #list)

      -- the test boosts (registered on the test tools' Boosts page where it has one)
      local boosts = {}
      for _, b in ipairs(T.COMMISSION_TEST_BOOSTS) do boosts[b[1]] = b[3] end
      local seals0 = T:CommissionState().seals
      boosts.commseals(T)
      ck(T:CommissionState().seals == seals0 + 10, "boost: +10 Seals")
      ck(boosts.commparts(T) ~= false and T:CommissionReady(1), "boost: every part in")
      ck(boosts.commweek(T) ~= false and not T:CommissionReady(1), "boost: a new board")

      -- the board window and the Quests page panel draw without errors
      T:ToggleCommissions()
      local f = T.commissionWin
      ck(f and f:IsShown(), "the board opens")
      for i = 1, 4 do f.tabs[i].scripts.OnClick(f.tabs[i]); f:Refresh() end
      ck(f.shopView:IsShown() and not f.commView:IsShown(), "the Seal shop tab")
      f.tabs[1].scripts.OnClick(f.tabs[1])
      ck(f.commView:IsShown() and f.parts[1].go:IsShown(), "a commission tab")
      local who0 = f.parts[1].giver
      f.parts[1].who.scripts.OnClick(f.parts[1].who); f:Refresh()
      ck(f.parts[1].giver ~= who0, "another cat chosen: " .. tostring(who0) .. " -> " .. tostring(f.parts[1].giver))
      T:ToggleCommissions()
      ck(not f:IsShown(), "and closes")
      T:ToggleWindow()
      local win = T.window
      for i, n in ipairs(win.tabNames or {}) do if n == "Quests" then win:SelectTab(i) end end
      win:RefreshQuests()
      win:Hide()
      return table.concat(fails, "; ")
    ''')
    if r:
        raise AssertionError("trade quests: " + r)
    print("trade quests section (profession counters by hand only, daily and weekly trade quests only for trades a cat has, "
          "the Weekly Commissions: tiers by reach (kept after a sale), Renown scaling, amounts within the bag share, parts from each family's own bags with a shipping fee, "
          "rep and Renown points, couriers (no Renown points), provisions, the account's reward, the Seal shop, a new week, old saves, the board): all checks passed")
