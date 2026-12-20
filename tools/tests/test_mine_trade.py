# 1.9.0 the Fargodeep Claim, M4 (MineTrade.lua and its hooks in Quests.lua, Commissions.lua, ProfDepth.lua,
# Leaderboard.lua, Mine.lua, Core.lua; UI_MineBag.lua, UI_Commissions.lua, UI_Leaderboard.lua): the mine and the
# economy (design 7.3, 7.4 and 8).
#   - selling: seconds of the selling cat's income (before Renown) through one EarnGold, so Renown counts once;
#     a floor for a cat with no income; bars and goods at 1.25 times what went in; Keep N; Sell leftovers keeps
#     what the camp, quests, Commissions and work orders ask for (and what makes it), lamps and Keep amounts
#   - the daily delivery quests (Stonemason's Order, Kiln Day, Furnace Shift, Deep Haul): offered only once
#     the account has the station or layer; progress is what the cat holds; claiming takes the goods; the
#     payout at the reset never takes goods; the weekly Claim Foreman crate, in the weekly pool's shape
#   - Weekly Commissions: the optional Building materials part, +1 Seal and 25% more TapCoins (with the
#     provisions too: +2 and 50%)
#   - guild work orders with mine goods, filled from the Bag
#   - TapCoins for the first time the account reaches layers 2 to 7, once per account (a mine started over
#     pays nothing again), and nothing per block or sale; one achievement per layer, paying nothing more
#   - the Leaderboard's deepest row and blocks dug: sent after the Tycoon numbers, read by this version, and
#     older clients still read the rest; the two boards
#   - (1.9.1) the Bag's Sell at Gilly's (a row opens her Sell page), the Commission window's Building materials panel
#   - the test boosts and resets; plain player text
import os, re, subprocess

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")


def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    # the Leaderboard parser as 1.8.0 shipped it (up to TCF.LeaderboardParseExtra), to read our new message with:
    # tools/tests/fixtures/Leaderboard_1_8_0.lua (git show 9e90c2d:Leaderboard.lua, the same file as tag
    # mine-M4-start), so the test also runs from a copy without git history; git only if the fixture is missing
    fixture = os.path.join(ROOT, "tools", "tests", "fixtures", "Leaderboard_1_8_0.lua")
    if os.path.exists(fixture):
        old = open(fixture, encoding="utf-8").read()
    else:
        try:
            old = subprocess.run(["git", "show", "9e90c2d:Leaderboard.lua"], cwd=ROOT, capture_output=True, text=True, timeout=30).stdout
        except Exception:
            old = ""
    cut = old.find("TCF.LeaderboardParseExtra = parseExtra")
    lua.globals().OLD_LB = old[:cut + len("TCF.LeaderboardParseExtra = parseExtra")] if cut > 0 else None
    r = lua.execute(r'''
      local T = TapCatForever
      local MN = T.MINE
      local db = T.db
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local function near(a, b) return math.abs(a - b) <= 1e-6 * math.max(1, math.abs(b)) end
      db.ui.chat = false
      db.ui.testMode = true
      T.ProfUnlocked = function() return true end
      T:SetClass("MAGE")
      db.mine = MN.SaveDefaults(SEEDVAL)
      T:MineForget()
      local sv = T:MineState()
      local s = T:ProfState()
      local function clear() for _, m in ipairs(MN.MATS) do s.mats[m.key] = nil end end

      ------------------------------------------------ selling: the price
      -- (M5) the seconds tools/mine_sim.py tuned so that digging and selling earns about a third of the income
      -- (long-game retune) the deep layers' rock takes more hits at home, so fewer blocks a minute: their
      -- stone and ore sell for more seconds each (Solid 0.2, Dense and Blackrock 0.25, Thorium and Dark Iron 0.8)
      -- (v2) times the layer's price, which rises with depth (test_mine_price.py): Coarse Stone is the Deadmines'
      ck(MN.MAT.mn_dirt.secs == 0.1 and MN.MAT.mn_coarse.secs == 0.15 and MN.MAT.mn_solid.secs == 0.2 and MN.MAT.mn_blackrock.secs == 0.25
        and MN.MAT.mn_thorium.secs == 1.8 and MN.MAT.mn_diamond.secs == 8, "seconds each, as tuned")
      -- (the developer's selling choice: Thorium 1.8, so the Thorium dug in Blackrock Depths and the Deeps is worth more than
      -- the stone around it there, test_mine_balance.py) every Deep to Deep 60: the old ore it carries (Thorium in the
      -- Crystal Hollows and Earthen Halls, Dark Iron in the other three) sells for more than its stone
      local CARRY = { o_thorium = "mn_thorium", o_darkiron = "mn_darkiron" }
      local seen = {}
      for k = 1, 60 do
        local ore = CARRY[MN.DEEP_THEMES[(MN.DeepTheme(k))].carry]
        ck(ore and MN.SellSecs(ore) > MN.SellSecs(MN.DeepMatKey(k, "stone")), "Deep " .. k .. "'s old ore sells for more than its stone: " .. tostring(ore))
        if ore then seen[ore] = true end
      end
      ck(seen.mn_thorium and seen.mn_darkiron, "Thorium and Dark Iron are both carried into the Deeps")
      -- (the developer's final call: the whole ladder scaled so the cap holds; the Topsoil sells at 0.28 of 1.9.0's price)
      ck(near(MN.SellSecs("mn_dirt"), 0.1 * MN.LayerPrice(1)) and near(MN.SellSecs("mn_coarse"), 0.15 * MN.LayerPrice(3)) and near(MN.SellSecs("mn_blackrock"), 0.25 * MN.LayerPrice(7)),
        "times the layer's price: " .. MN.SellSecs("mn_coarse"))
      local function sec(k) return MN.SellSecs(k) end
      local COARSE = 0.15 * MN.LayerPrice(3)
      ck(near(MN.SellSecs("mn_bar_copper"), sec("mn_copper") * 1.25), "a Copper Bar is 1.25 times its ore: " .. MN.SellSecs("mn_bar_copper"))
      ck(near(MN.SellSecs("mn_bar_bronze"), (sec("mn_copper") * 1.25 + sec("mn_tin") * 1.25) * 1.25 / 2), "Bronze: 1.25 times its two bars, for two")
      ck(near(MN.SellSecs("mn_bar_steel"), (sec("mn_iron") * 1.25 + sec("mn_coal")) * 1.25), "Steel: an Iron Bar and Coal")
      ck(near(MN.SellSecs("mn_brick"), (2 * sec("mn_clay") + sec("mn_coal")) * 1.25 / 4) and near(MN.SellSecs("mn_glass"), (3 * sec("mn_sand") + sec("mn_coal")) * 1.25 / 2), "Bricks and Glass")
      ck(near(MN.SellSecs("mn_cutstone"), math.min(3 * sec("mn_rough"), 2 * sec("mn_coarse"), sec("mn_heavy"), sec("mn_solid"), sec("mn_dense"), sec("mn_blackrock")) * 1.25), "Cut Stone from its cheapest stone: " .. MN.SellSecs("mn_cutstone"))
      for _, m in ipairs(MN.MATS) do ck(MN.SellSecs(m.key) > 0, "every mine good sells for something: " .. m.key) end
      local gather = T.GatherIncome
      T.GatherIncome = function() return 100 end
      s.renown = 50
      local mon = T.MonumentMult and T:MonumentMult() or 1
      clear()
      s.mats.mn_coarse = 10
      local g0 = s.gold
      local coins0 = db.coins
      local gold, n = T:MineSellGood("mn_coarse")
      ck(n == 10 and (s.mats.mn_coarse or 0) == 0, "all ten sold")
      ck(near(s.gold - g0, 10 * COARSE * 100 * 2 * mon) and near(gold, s.gold - g0), "ten Coarse Stone: 10 x its seconds x 100 a second, Renown once (x2 at 50): " .. (s.gold - g0))
      ck(db.coins == coins0, "no TapCoins for a sale")
      -- Renown once: the same sale at Renown 0 is exactly half
      s.renown = 0
      s.mats.mn_coarse = 10
      g0 = s.gold
      T:MineSellGood("mn_coarse")
      ck(near(s.gold - g0, 10 * COARSE * 100 * mon), "at Renown 0: " .. (s.gold - g0))
      -- the floor: a cat with no income still gets something
      T.GatherIncome = function() return 0 end
      s.mats.mn_dirt = 100
      g0 = s.gold
      T:MineSellGood("mn_dirt")
      ck(near(s.gold - g0, 100 * 0.1 * MN.LayerPrice(1) * MN.SELL_FLOOR * mon) and s.gold > g0, "a cat with no income sells at the floor: " .. (s.gold - g0))
      T.GatherIncome = function() return 100 end
      -- Keep N
      ck(T:MineSetKeep("mn_heavy", 4) and T:MineKeep("mn_heavy") == 4, "Keep 4")
      s.mats.mn_heavy = 10
      gold, n = T:MineSellGood("mn_heavy")
      ck(n == 6 and s.mats.mn_heavy == 4, "Keep N sells everything but N")
      gold, n = T:MineSellGood("mn_heavy")
      ck(n == 0 and gold == 0, "nothing more to sell")
      T:MineSetKeep("mn_heavy", 0)
      ck(T:MineKeep("mn_heavy") == nil, "Keep 0 is no keep")
      ck(not T.MatSellable(T.MAT_BY_KEY.mn_heavy) and T:SellMat("mn_heavy", 4) == 0, "the plain sale still leaves mine goods alone")

      ------------------------------------------------ Sell leftovers
      clear()
      -- the next build is the Clay Furnace (30 Rough Stone, 20 Clay); 5 Rough Stone are handed in already
      sv.paid["b:smelter:1"] = { mn_rough = 5 }
      s.mats.mn_rough, s.mats.mn_clay, s.mats.mn_flint, s.mats.mn_dirt, s.mats.mn_candle = 100, 100, 50, 50, 8
      local asked = T:MineAsked()
      ck(asked.mn_rough and asked.mn_rough >= 25 and asked.mn_clay and asked.mn_clay >= 20, "the camp asks for the rest of its builds and picks")
      ck(T:MineLeftover("mn_flint") == 50, "nothing asks for Flint: all of it is a leftover")
      ck(T:MineLeftover("mn_candle") == 0, "lamps are never leftovers")
      ck(T:MineLeftover("mn_dirt") == 50 - math.max(20, asked.mn_dirt or 0), "a little Dirt stays for Fill with Dirt")
      ck(T:MineLeftover("mn_rough") == math.max(0, 100 - asked.mn_rough), "Rough Stone above what is asked: " .. T:MineLeftover("mn_rough"))
      -- the chain: the Miner's Pick asks Bronze Bars; with none, their Copper and Tin Bars, and that ore
      ck((asked.mn_bar_bronze or 0) >= 40 and (asked.mn_bar_copper or 0) >= 20 and (asked.mn_copper or 0) >= 20 and (asked.mn_tin or 0) >= 20,
        "what makes the asked goods is asked too")
      s.mats.mn_bar_bronze = 1000
      asked = T:MineAsked()
      ck((asked.mn_copper or 0) == 0 or (asked.mn_copper or 0) < 20, "holding the bars: their ore is free again")
      s.mats.mn_bar_bronze = nil
      local cnt, pre = T:MineLeftoverPreview()
      local keepRough = asked.mn_rough
      gold, n = T:MineSellLeftovers()
      ck(n == cnt and n > 0, "Sell leftovers sells what the preview said: " .. n .. " / " .. cnt)
      ck(s.mats.mn_flint == 0 and s.mats.mn_candle == 8 and s.mats.mn_rough == math.min(100, keepRough) and s.mats.mn_dirt == math.min(50, math.max(20, asked.mn_dirt or 0)),
        "it sells what nothing asks for: " .. tostring(s.mats.mn_flint) .. " " .. tostring(s.mats.mn_candle) .. " " .. tostring(s.mats.mn_rough) .. "/" .. keepRough .. " " .. tostring(s.mats.mn_dirt))
      ck(near(gold, pre * mon), "the preview was right")
      gold, n = T:MineSellLeftovers()
      ck(n == 0, "then nothing is left over")
      T:MineSetKeep("mn_flint", 30)
      s.mats.mn_flint = 50
      ck(T:MineLeftover("mn_flint") == 20, "a row's Keep counts for the leftovers")
      T:MineSetKeep("mn_flint", 0)
      -- decor and recipes: a camp with a Smelter and a Kiln at 2, a Mason's Bench at 1, layers 1 to 4, ten of each good
      do
        local camp0 = { sv.camp.smelter, sv.camp.kiln, sv.camp.mason }
        sv.camp.smelter, sv.camp.kiln, sv.camp.mason = 2, 2, 1
        -- (v2 review) the best pick, so no deep good's price waits for one (that keeps a good: test_mine_price.py)
        local pick0 = sv.up.pick
        sv.up.pick = #MN.PICKS
        for L = 1, 4 do sv.reached[L] = true end
        sv.stats.blocks = math.max(sv.stats.blocks, 10)
        local goods = { "mn_mortar", "mn_tile", "mn_soil", "mn_salt", "mn_worm", "mn_diamond", "mn_citrine", "mn_moonstone", "mn_sapphire" }
        clear()
        for _, k in ipairs(goods) do s.mats[k] = 10 end
        asked = T:MineAsked()
        local ra = MN.RecipeAsks()
        ck(T:MineLeftover("mn_mortar") == 0 and T:MineLeftover("mn_tile") == 0 and T:MineLeftover("mn_soil") == 0,
          "Mortar, Glazed Tile and Potting Soil are made on purpose: never leftovers")
        ck((asked.mn_diamond or 0) >= 1 and T:MineLeftover("mn_diamond") == 8, "a Miner's Statue not built yet keeps its Diamond (and Diamond Ice one): " .. T:MineLeftover("mn_diamond"))
        ck(ra.mn_citrine == 2 and T:MineLeftover("mn_citrine") == 8, "the Miner's Lamp Helm and Citrine Lemon keep a Citrine each")
        ck(ra.mn_salt >= 25 and T:MineLeftover("mn_salt") == 0, "the Salted Armor Kit and the salted dishes keep Rock Salt")
        ck(ra.mn_worm == 5 and T:MineLeftover("mn_worm") == 5, "Earthworm Bait keeps one bait's worth of Earthworms")
        ck(ra.mn_moonstone == 4 and (asked.mn_moonstone or 0) >= 2 and T:MineLeftover("mn_moonstone") == 10 - asked.mn_moonstone, "Moonstone Spellthread and Moonstone Silver keep two Lesser Moonstones each")
        ck(ra.mn_sapphire == 1 and T:MineLeftover("mn_sapphire") == 9, "Sapphire Blue keeps a Blue Sapphire")
        -- the decor's cost counts until the camp has one; a piece whose blueprint is still in a chest asks nothing
        ck(not (sv.bp and sv.bp.brick_path) and (asked.mn_brick or 0) >= 10, "the Flower Bed asks for its Bricks")
        sv.decor = sv.decor or {}
        sv.decor.miner_statue = 1
        asked = T:MineAsked()
        ck((asked.mn_diamond or 0) == 1 and T:MineLeftover("mn_diamond") == 9, "once the statue stands, its Diamond is free (Diamond Ice keeps one)")
        sv.decor.miner_statue = nil
        local bricks0 = asked.mn_brick or 0
        sv.bp = sv.bp or {}
        sv.bp.brick_path = true
        asked = T:MineAsked()
        ck((asked.mn_brick or 0) >= bricks0 + 30, "a blueprint found: the Brick Path asks for its Bricks too")
        sv.bp.brick_path = nil
        gold, n = T:MineSellLeftovers()
        ck(s.mats.mn_mortar == 10 and s.mats.mn_tile == 10 and s.mats.mn_soil == 10 and s.mats.mn_salt == 10 and s.mats.mn_diamond == 2
          and s.mats.mn_citrine == 2 and s.mats.mn_worm == 5, "Sell leftovers keeps them: " .. tostring(s.mats.mn_diamond) .. " " .. tostring(s.mats.mn_citrine))
        sv.camp.smelter, sv.camp.kiln, sv.camp.mason = camp0[1], camp0[2], camp0[3]
        sv.up.pick = pick0
        for L = 2, 4 do sv.reached[L] = nil end
        sv.stats.blocks = 0
        clear()
      end
      -- the sale card's figure has the Hall of Renown's Prosperity in it, as EarnGold does
      do
        local hall = T.HallGoldMult
        T.HallGoldMult = function() return 1.05 end
        s.renown = 10
        s.mats.mn_flint = 40
        local want = T.UI.MineSellPreview("mn_flint", 40)
        ck(near(want, T:MineSellValue("mn_flint", 40) * 1.2 * mon * 1.05), "the preview has Renown, the Monument and Prosperity: " .. want)
        g0 = s.gold
        T:MineSellGood("mn_flint")
        ck(near(s.gold - g0, want), "and the sale pays what it said: " .. (s.gold - g0) .. " / " .. want)
        T.HallGoldMult, s.renown = hall, 0
      end

      ------------------------------------------------ delivery quests
      local Q = T.QUEST_TEMPLATES
      local daily = {}
      for _, t in ipairs(Q.daily) do daily[t[1]] = t end
      for _, nm in ipairs({ "Stonemason's Order", "Kiln Day", "Furnace Shift", "Deep Haul" }) do
        ck(daily[nm] and T.QUEST_DELIVERY[daily[nm][3]], "the daily delivery quest " .. nm)
      end
      local fore
      for _, t in ipairs(Q.weekly) do if t[1] == "Claim Foreman" then fore = t end end
      ck(fore and T.QUEST_COUNTERS[fore[3]] and type(fore[4]) == "table" and tonumber(fore[4][1]), "Claim Foreman in the weekly pool: a template entry and a counter")
      -- offered only with the station or the layer
      for _, c in ipairs({ "mineCut", "mineKiln", "mineBars", "mineHaul", "mineCrate" }) do ck(not T:QuestCounterOpen(c), "not offered yet: " .. c) end
      for _ = 1, 30 do
        db.quests.day = ""; db.quests.week = ""
        T:EnsureQuests()
        for _, q in ipairs(db.quests.daily) do ck(not T.QUEST_DELIVERY[q.counter], "no mine quest before the camp: " .. q.name) end
      end
      sv.camp.mason, sv.camp.kiln, sv.camp.smelter = 1, 1, 1
      ck(not T:QuestCounterOpen("mineBars"), "Furnace Shift waits for ore that was dug")
      sv.stats.blocks = 5
      ck(T:QuestCounterOpen("mineCut") and T:QuestCounterOpen("mineKiln") and T:QuestCounterOpen("mineBars"), "the stations open their quests")
      ck(not T:QuestCounterOpen("mineHaul") and not T:QuestCounterOpen("mineCrate"), "Deep Haul and the crate wait for the Copper Seams")
      sv.stats.blocks = 50; sv.reached[2] = true; sv.reached[3] = true
      ck(T:QuestCounterOpen("mineHaul") and T:QuestCounterOpen("mineCrate"), "now they are offered")
      local seen = {}
      for _ = 1, 60 do
        db.quests.day = ""
        T:EnsureQuests()
        for _, q in ipairs(db.quests.daily) do seen[q.counter] = true end
      end
      ck(seen.mineCut and seen.mineKiln and seen.mineBars and seen.mineHaul, "the four are rolled among the dailies")
      -- one of each, made the way the board makes them
      local function mk(name) return T.QuestMakeDaily(daily[name], db, 2) end
      clear()
      local q = mk("Stonemason's Order")
      ck(T:QuestProgress(q) == 0 and q.deliver[1][1] == "mn_cutstone" and q.goal == q.deliver[1][2], "Stonemason's Order asks for Cut Stone")
      ck(q.desc:find("Cut Stone", 1, true) and not q.desc:find("%s", 1, true), "its text names the goods: " .. q.desc)
      s.mats.mn_cutstone = 7
      ck(T:QuestProgress(q) == 7 and T.QuestProgressText(q, 7):find("^7 / "), "progress shows what you hold: " .. T.QuestProgressText(q, 7))
      local c0 = db.coins
      ck(not T:ClaimQuest(q) and s.mats.mn_cutstone == 7 and db.coins == c0, "not enough: nothing taken")
      s.mats.mn_cutstone = q.goal + 3
      ck(T:QuestProgress(q) == q.goal, "full")
      ck(not T:ClaimQuest(q, true) and not q.claimed and s.mats.mn_cutstone == q.goal + 3, "the payout at the reset never takes goods")
      ck(T:ClaimQuest(q) and q.claimed and s.mats.mn_cutstone == 3 and db.coins == c0 + q.reward, "claiming takes the goods and pays")
      local k = mk("Kiln Day")
      ck(k.deliver and k.desc:find(T.Commas(k.deliver[1][2]) .. " ", 1, true) and k.goal == k.deliver[1][2] and k.goal >= 20,
        "Kiln Day is set up when it is made, with its real amount: " .. k.desc)
      T:QuestProgress(k)
      ck(k.deliver[1][1] == "mn_brick" or k.deliver[1][1] == "mn_glass" or k.deliver[1][1] == "mn_candle", "Kiln Day: Bricks, Glass or Kobold Candles")
      for _, t in ipairs({ daily["Kiln Day"], daily["Furnace Shift"] }) do
        ck(not t[2]:find("%s", 1, true), "a template whose goal is not the amount has no number: " .. t[2])
      end
      local b = mk("Furnace Shift")
      ck(b.deliver and b.desc:find(T.Commas(b.deliver[1][2]) .. " ", 1, true), "Furnace Shift names its real amount when it is made: " .. b.desc)
      T:QuestProgress(b)
      ck(b.deliver[1][1] == "mn_bar_copper" or b.deliver[1][1] == "mn_bar_tin" or b.deliver[1][1] == "mn_bar_bronze", "Furnace Shift: bars of a tier reached: " .. b.deliver[1][1])
      -- (1.9.1, M5) a saved Smelter's Shift from 1.9.0 is Furnace Shift after the update, with its progress
      do
        local old = mk("Furnace Shift")
        old.name = "Smelter's Shift"
        local keep = db.quests.daily[1]
        db.quests.daily[1] = old
        T:EnsureQuests()
        ck(db.quests.daily[1] == old and old.name == "Furnace Shift" and old.counter == "mineBars", "a saved Smelter's Shift is renamed Furnace Shift: " .. tostring(db.quests.daily[1].name))
        db.quests.daily[1] = keep
      end
      local h = mk("Deep Haul")
      T:QuestProgress(h)
      ck(h.deliver[1][1] == "mn_coarse", "Deep Haul: the deepest layer's stone (the Deadmines: Coarse Stone): " .. h.deliver[1][1])
      -- the weekly crate
      -- (made as the weekly picker makes it: the crate is packed when it is made)
      local w = T.QuestMakeWeekly(fore, db)
      ck(w.deliver and w.desc:find("Cut Stone", 1, true) and w.reward == T.WEEKLY_TIERS[1].coins and w.goals and w.goals[3] == 3, "the picker's Claim Foreman: its crate, tier 1's pay and three crates: " .. tostring(w.desc))
      T:QuestProgress(w)
      ck(#w.deliver == 3 and w.goal == 3, "the crate: cut stone, bars and gems")
      ck(w.deliver[1][1] == "mn_cutstone" and T.MAT_BY_KEY[w.deliver[2][1]].group == "bars" and T.MAT_BY_KEY[w.deliver[3][1]].group == "gems", "a crate of cut stone, bars and gems")
      -- (M5 review) the crate's bar is a common one, times its scale: never the scarce silver, gold or
      -- truesilver at full count, and never Steel (it burns Coal)
      do
        local camp0, reached0, deep0, pick0 = sv.camp.smelter, sv.reached, sv.stats.deepest, sv.up.pick
        sv.up.pick = #MN.PICKS   -- (final review) the asks stop at the layer under the pick's home
        local want = { [3] = "mn_bar_bronze", [4] = "mn_bar_iron", [5] = "mn_bar_mithril", [6] = "mn_bar_thorium", [7] = "mn_bar_thorium" }
        for L = 3, 7 do
          sv.camp.smelter = L >= 6 and 3 or 2
          sv.reached = {}
          for k = 1, L do sv.reached[k] = true end
          sv.stats.deepest = MN.LAYERS[L].top + 1
          local c = T:MineCrate(L)
          ck(c[2][1] == want[L] and c[2][2] <= 30 + 10 * L, "the crate of layer " .. L .. " asks for " .. c[2][2] .. " " .. c[2][1])
        end
        sv.camp.smelter = 2
        sv.reached = { true, true, true, true, true, true }
        ck(T:MineCrate(6)[2][1] == "mn_bar_mithril", "without the Dwarven Forge: Mithril, not Truesilver")
        -- (final review) a layer peeked at far below the pick is not asked for, named layers too: the Miner's Pick
        -- (home the Deadmines) held down into the Molten Core is asked for Silver Stream's goods
        sv.camp.smelter = 3
        sv.up.pick = 2
        sv.reached = {}
        for k = 1, 9 do sv.reached[k] = true end
        sv.stats.deepest = MN.LAYERS[9].top + 1
        ck(T:MineAskLayer() == 4, "the Miner's Pick is asked for Silver Stream at most: " .. T:MineAskLayer())
        local c = T:MineCrate()
        ck(c[2][1] == "mn_bar_iron" and c[3][1] == MN.LAYER_GEM[4] and c[1][2] == 180 + 90 * 4, "its crate is Silver Stream's: " .. c[1][2] .. " " .. c[2][1] .. ", " .. c[3][1])
        local bars = T:MineBarsReached()
        ck(bars[#bars] == "mn_bar_gold" or bars[#bars] == "mn_bar_steel" or bars[#bars] == "mn_bar_iron", "Furnace Shift asks no deeper bars: " .. tostring(bars[#bars]))
        for _, b in ipairs(bars) do ck(b ~= "mn_bar_thorium" and b ~= "mn_bar_sulfuron" and b ~= "mn_bar_elementium", "no " .. b .. " for the Miner's Pick") end
        local q = { counter = "mineHaul", tier = 1, goal = 60 }
        T.QUEST_DELIVERY.mineHaul.setup(T, q)
        ck(q.deliver[1][1] == MN.LAYERS[4].stone and q.desc:find("from Silver Stream", 1, true), "Deep Haul from Silver Stream: " .. tostring(q.desc))
        for _ = 1, 60 do
          local o = T:MineWorkOrder("blacksmithing", "a guard", 10)
          ck(o and o.key ~= "mn_sulfuron" and o.key ~= "mn_fierycore" and o.key ~= "mn_elementium" and o.key ~= "mn_lavacore" and o.key ~= "mn_darkiron" and o.key ~= "mn_brimstone",
            "no Molten Core work orders for the Miner's Pick: " .. tostring(o and o.key))
        end
        sv.up.pick = 7   -- the Magmaforged Pick: home the Magma Halls, asked for the Molten Core
        ck(T:MineAskLayer() == 9 and T:MineCrate()[2][1] == "mn_bar_elementium", "its pick near, the Molten Core is asked for")
        sv.camp.smelter, sv.reached, sv.stats.deepest, sv.up.pick = camp0, reached0, deep0, pick0
      end
      ck(T.QuestProgressText(w, 0) == "0 / 3 packed", "its progress")
      for _, line in ipairs(w.deliver) do s.mats[line[1]] = line[2] end
      ck(T:QuestProgress(w) == 3 and T:ClaimQuest(w) and (s.mats.mn_cutstone or 0) == 0, "the crate is packed and taken")
      -- a junk save: the goods are set up again
      local junk = mk("Stonemason's Order"); junk.deliver = { { "nothing", -3 } }
      T:QuestProgress(junk)
      ck(junk.deliver[1][1] == "mn_cutstone", "a broken delivery is set up again")
      -- an amount saved as a string is read as a number, and nothing breaks
      local junk2 = mk("Stonemason's Order"); junk2.deliver, junk2.goal = { { "mn_cutstone", "5" } }, 5
      s.mats.mn_cutstone = 9
      local okJ, pJ = pcall(T.QuestProgress, T, junk2)
      ck(okJ and pJ == 5 and junk2.deliver[1][2] == 5, "a string amount reads as a number: " .. tostring(pJ))
      local okC = pcall(T.ClaimQuest, T, junk2)
      ck(okC and junk2.claimed and s.mats.mn_cutstone == 4, "and the quest can be claimed")
      local junk3 = mk("Stonemason's Order"); junk3.deliver = { { "mn_cutstone", "7" } }
      local daily0 = db.quests.daily
      db.quests.daily = { junk3 }
      ck(pcall(T.QuestsReady, T), "the Quests page's count still reads a string amount")
      db.quests.daily = daily0
      local jcm = { tier = 1, build = { mats = { { "mn_cutstone", "40" }, { "mn_brick", 80 } } } }
      local okB, doneB = pcall(T.CommissionBuildDone, T, jcm)
      ck(okB and doneB == false and jcm.build.mats[1][2] == 40, "a Commission part with a string amount reads too")
      -- a delivery the cat holds the goods for lapses at the reset, and chat says why
      local lap = mk("Stonemason's Order")
      s.mats.mn_cutstone = lap.goal
      local said = {}
      local print0 = T.Print
      T.Print = function(_, msg) said[#said + 1] = tostring(msg) end
      local okP = pcall(T.FaireBountyPayout, T, { lap }, "20260101", 1, 1)
      T.Print = print0
      local lapLine
      for _, line in ipairs(said) do if line:find("lapsed", 1, true) then lapLine = line end end
      ck(okP and not lap.claimed and s.mats.mn_cutstone == lap.goal, "a delivery is not paid out at the reset")
      ck(lapLine and lapLine:find("Stonemason's Order", 1, true) and lapLine:find("goods stay in your Bag", 1, true), "chat says it lapsed: " .. tostring(lapLine))
      ck(lapLine and not lapLine:find("!", 1, true) and not lapLine:find("\226\128\148", 1, true), "plain text")
      -- the boosts put them on the board
      ck(T:TestBoost("minequests") and T.QUEST_DELIVERY[db.quests.daily[1].counter], "boost: mine quests up")
      ck(T:TestBoost("minequestgoods") and T:QuestProgress(db.quests.daily[1]) == db.quests.daily[1].goal, "boost: the goods for them")
      -- the bounty's tooltip on the Quests page: a delivery is never paid at the reset
      do
        if not (T.window and T.window:IsShown()) then T:ToggleWindow() end
        local qw = T.window
        qw:SelectTab(qw.TAB_QUESTS)
        qw:Refresh()
        local dRow
        for _, rw in ipairs(qw.questRows or {}) do
          if rw.quest and T.QUEST_DELIVERY[rw.quest.counter] then dRow = dRow or rw end
        end
        ck(dRow and dRow.scripts.OnEnter, "a delivery bounty on the Quests page")
        local function tip(rw)
          local lines = {}
          local a1 = GameTooltip.AddLine
          GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
          pcall(rw.scripts.OnEnter, rw)
          GameTooltip.AddLine = a1
          return table.concat(lines, "\n")
        end
        if dRow then
          local tt = tip(dRow)
          ck(tt:find("not paid out at the daily reset", 1, true) and not tt:find("It is paid out for you then", 1, true), "its tooltip says it is not paid at the reset: " .. tt)
        end
        -- a reroll into a delivery names its real amount in chat
        db.quests.daily = { T.QuestMakeDaily(daily["Deep Haul"], db, 1), T.QuestMakeDaily(daily["Deep Haul"], db, 2), T.QuestMakeDaily(daily["Deep Haul"], db, 3) }
        local rr = T.QuestDailyPool
        T.QuestDailyPool = function() local p = {}; for i, t in ipairs(Q.daily) do if t[1] == "Kiln Day" then p[1] = i end end; return p end
        local saidR = {}
        local print1 = T.Print
        T.Print = function(_, msg) saidR[#saidR + 1] = tostring(msg) end
        T:FaireBountyState().freeDay = nil
        clear()
        local okR, whyR = pcall(T.RerollBounty, T, 1)
        if not okR or not whyR then saidR[#saidR + 1] = "reroll: " .. tostring(whyR) .. " " .. tostring(select(2, T:CanRerollBounty(1))) end
        T.Print, T.QuestDailyPool = print1, rr
        local nq = db.quests.daily[1]
        ck(okR and nq.name == "Kiln Day", "rerolled into Kiln Day: " .. tostring(nq.name) .. " " .. tostring(saidR[#saidR]))
        local line = saidR[#saidR] or ""
        ck(nq.deliver and line:find(T.Commas(nq.deliver[1][2]) .. " ", 1, true) and nq.deliver[1][2] >= 10, "the reroll line names the real amount: " .. line)
      end

      ------------------------------------------------ Weekly Commissions: Building materials
      local st = T:CommissionState()
      st.week = nil
      s.commReach = T:SpotCount()
      sv.camp.smelter = 1
      local list = T:CommissionBoard()
      ck(#list >= 1, "commissions posted")
      local cm = list[1]
      ck(cm.build and cm.build.mats[1][1] == "mn_cutstone" and cm.build.mats[2][1] == "mn_brick" and cm.build.mats[3][1] == "mn_glass"
        and cm.build.mats[4][1] == "mn_bar_bronze", "a Journeyman commission takes Cut Stone, Bricks, Glass and Bronze Bars")
      ck(list[2] == nil or list[2].build == nil, "a Master one waits until the camp smelts iron")
      sv.camp.smelter = 2; sv.reached[4] = true; sv.up.pick = 2   -- (final review) with the Miner's Pick, asked to Silver Stream
      list = T:CommissionBoard()
      ck(list[2] == nil or (list[2].build and list[2].build.mats[4][1] == "mn_bar_iron"), "the Master part comes once iron can be smelted")
      local T1 = T:CommissionTier(cm)
      local coins, _, seals = T:CommissionReward(cm)
      ck(coins == T1.coins and seals == T1.seals, "no bonus without the part")
      ck(not T:CommissionBuildGive(1), "nothing given without the goods")
      for _, line in ipairs(cm.build.mats) do s.mats[line[1]] = line[2] end
      ck(T:CommissionBuildGive(1) and cm.build.done and (s.mats.mn_brick or 0) == 0, "the part is given from one cat's Bag")
      coins, _, seals = T:CommissionReward(cm)
      ck(coins == math.floor(T1.coins * 1.25 + 0.5) and seals == T1.seals + 1, "+1 Seal and 25% more TapCoins: " .. coins)
      if cm.prov then
        for _, e in pairs(cm.prov) do e.done = true end
        coins, _, seals = T:CommissionReward(cm)
        ck(coins == math.floor(T1.coins * 1.5 + 0.5) and seals == T1.seals + 2, "with the provisions too: +2 Seals, 50% more")
      end
      for _, c2 in ipairs(list) do if c2.build then c2.build.done = false end end
      ck(T:TestBoost("minecommbuild") and cm.build.done == true and cm.build.by == db.class, "boost: building materials in")

      ------------------------------------------------ guild work orders
      local seenO = {}
      for _ = 1, 40 do
        local o = T:MineWorkOrder("blacksmithing", "a guard", 10)
        if o then seenO[o.key] = true; ck(o.kind == "mat" and o.n > 0 and o.coins == 0 and o.gold == 6000, "an order pays as orders pay") end
      end
      ck(seenO.mn_cutstone and (seenO.mn_bar_bronze or seenO.mn_bar_iron or seenO.mn_bar_steel), "the Thorium Brotherhood wants bars and Cut Stone")
      local seenL = {}
      for _ = 1, 40 do local o = T:MineWorkOrder("leatherworking", "a hunter", 10); if o then seenL[o.key] = true end end
      ck(seenL.mn_salt and seenL.mn_flint, "the Hide and Hunt Lodge wants Flint and Rock Salt")
      local seenT = {}
      for _ = 1, 40 do local o = T:MineWorkOrder("tailoring", "a noble", 10); if o then seenT[T.MAT_BY_KEY[o.key].group] = true end end
      ck(seenT.bars and seenT.gems, "the Silken Thread wants Glass and gems")
      do
        local reached0, deep0, pick0 = sv.reached, sv.stats.deepest, sv.up.pick
        sv.up.pick = #MN.PICKS
        sv.reached = { true, true, true, true, true, true, true }
        sv.stats.deepest = MN.LAYERS[7].top + 1
        local sap = false
        for _ = 1, 200 do local o = T:MineWorkOrder("tailoring", "a noble", 10); if o and o.key == "mn_sapphire" then sap = true end end
        ck(sap, "deep down, the Silken Thread wants Blue Sapphire too")
        -- (v2 review) at every depth, every mine order pays more than selling its goods (V1: 20 Dark Iron Ore and 30
        -- Thorium Bars sold for more than the order paid)
        local camp0 = sv.camp.smelter
        sv.camp.smelter = 3
        for L = 1, #MN.LAYERS do
          sv.reached = {}
          for k = 1, L do sv.reached[k] = true end
          sv.stats.deepest = MN.LAYERS[L].top + 1
          for _, craft in ipairs({ "blacksmithing", "leatherworking", "tailoring" }) do
            for _ = 1, 60 do
              local o = T:MineWorkOrder(craft, "a guard", 10)
              if o then
                local sale = MN.SellSecs(o.key) * o.n * 10
                ck(o.gold >= 6000 and o.gold >= sale * MN.ORDER_OVER_SALE - 1e-6, string.format("layer %d: %d %s pays %.0f, they sell for %.0f", L, o.n, o.key, o.gold, sale))
              end
            end
          end
        end
        sv.camp.smelter = camp0
        sv.reached, sv.stats.deepest, sv.up.pick = reached0, deep0, pick0
      end
      T:SetClass("WARRIOR")
      local ws = T:ProfState()
      ck(T:TestBoost("mineorder"), "boost: a mine work order")
      local ord
      for _, o in ipairs(T:WorkOrders()) do if o.mine then ord = o end end
      ck(ord, "the order is on the board")
      if ord then
        ws.mats[ord.key] = ord.n
        local filled0 = T:DepthState().filled or 0
        ck(T:FillOrder(ord.id) and (T:DepthState().filled or 0) == filled0 + 1 and (ws.mats[ord.key] or 0) == 0, "filled from the Bag")
      end
      T:SetClass("MAGE")
      s = T:ProfState()

      ------------------------------------------------ TapCoins for new layers, once per account
      db.mine = MN.SaveDefaults(SEEDVAL)
      T:MineForget()
      db.mineLayerCoins = nil
      local m = T:Miner()
      -- (v2) with the best pick: each layer pays the moment it is reached (test_mine_price.py: they wait for the pick)
      m.sv.up.pick = #MN.PICKS
      local tops = m.claim.world.tops
      local function reach(L)
        local c = 4
        local rr = L >= 2 and tops[L][c] + 2 or 2
        for dr = -1, 0 do m.claim:SetDug(rr + dr, c, true) end
        m:Teleport(rr, c)
        -- (a cave under the cell: the cat lands first, and the layer pays then)
        for _ = 1, 400 do if not m.moving then break end; m:Step(0.05) end
      end
      c0 = db.coins
      local total = 0
      for L = 2, 7 do
        reach(L)
        total = total + MN.LAYER_COINS[L]
        ck(db.coins == c0 + total, "layer " .. L .. ": +" .. MN.LAYER_COINS[L])
      end
      ck(total == 50000, "50,000 once ever")
      reach(3)
      ck(db.coins == c0 + total, "no second time")
      T:TestBoost("minereset")
      m = T:Miner()
      m.sv.up.pick = #MN.PICKS
      reach(2); reach(5)
      ck(db.coins == c0 + total, "a mine started over pays nothing again")
      -- dig blocks: no TapCoins
      local d0 = db.coins
      m:Teleport(MN.SURFACE, 0)
      ck(db.coins == d0, "nothing per block")
      -- achievements: one per layer, no TapCoins of their own
      ck(#MN.ACHIEVEMENTS == 9, "nine layer achievements")
      for _, a in ipairs(MN.ACHIEVEMENTS) do ck(not a.desc:find("in the mine%.$"), "plain achievement text: " .. a.desc) end
      db.mine.stats.blocks = 10
      for L = 1, #MN.LAYERS do db.mine.reached[L] = true end
      d0 = db.coins
      local had = {}
      for _, a in ipairs(T.ACHIEVEMENTS) do had[a.id] = db.achievements[a.id] and true end
      T:CheckAchievements()
      local others = 0
      for _, a in ipairs(T.ACHIEVEMENTS) do if db.achievements[a.id] and not had[a.id] then others = others + (a.coins or 0) end end
      for _, a in ipairs(MN.ACHIEVEMENTS) do ck(db.achievements[a.id], "achievement " .. a.name) end
      for _, a in ipairs(T.ACHIEVEMENTS) do if a.stat == "mineLayer" then ck(a.coins == 0, "no TapCoins of its own: " .. a.id) end end
      ck(db.coins - d0 == others, "the layer achievements pay no TapCoins")
      ck(T:TestBoost("minecoinreset") and db.mineLayerCoins == nil and not db.achievements.mine_l7, "boost: the layer TapCoins and achievements again")

      ------------------------------------------------ the Leaderboard
      db.mine.stats.deepest, db.mine.stats.blocks = 212, 4321
      local d, bl = T:MineLeaderStats()
      ck(d == 212 and bl == 4321, "the two numbers")
      local x = T:LeaderboardOwnExtra()
      ck(x.dig and x.dig[1] == 212 and x.dig[2] == 4321 and T.LeaderboardValidExtra(x), "they go with our extra fields")
      x.fc = nil   -- (1.9.1) the Faire's Collector Level, an eighth field after these (test_faire_levels.py)
      local e = { n = "Mina-Forever", xts = 1700000000, x = x }
      local text = T.LeaderboardExtraText(e)
      ck(text and text:find(";212%.4321$"), "the seventh field: " .. tostring(text))
      local pn, pts, px = T.LeaderboardParseExtra(text)
      ck(pn == "Mina-Forever" and px and px.dig and px.dig[1] == 212 and px.dig[2] == 4321, "read back")
      -- no Tycoon numbers: the sixth field is all zeros, so a reader of six fields is never misled
      local x2 = { lv = x.lv, sk = x.sk, g = x.g, dig = { 5, 6 } }
      local t2 = T.LeaderboardExtraText({ n = "Mina-Forever", xts = 1700000000, x = x2 })
      ck(t2 and t2:find(";0%.0%.0%.0%.0;5%.6$"), "zeros before the mine: " .. tostring(t2))
      local _, _, px2 = T.LeaderboardParseExtra(t2)
      ck(px2 and px2.dig and px2.dig[1] == 5 and px2.y and px2.y[1] == 0, "read back with the zeros")
      -- an older message (no mine numbers, or not even the Tycoon ones) still reads
      local old6 = text:gsub(";212%.4321$", "")
      local _, _, px3 = T.LeaderboardParseExtra(old6)
      ck(px3 and px3.y and px3.dig == nil, "a 1.8.0 message: no mine numbers")
      local old5 = old6:gsub(";[%d%.]+$", "")
      local _, _, px4 = T.LeaderboardParseExtra(old5)
      ck(px4 and px4.y == nil and px4.dig == nil, "a 1.5.3 message")
      -- a later version's extra numbers in the seventh field are skipped
      local _, _, px5 = T.LeaderboardParseExtra(text .. ".77.88")
      ck(px5 and px5.dig and px5.dig[2] == 4321 and #px5.dig == 2, "more mine numbers from a later version are skipped")
      ck(T.LeaderboardParseExtra(text:gsub("4321$", "x")) == nil or select(3, T.LeaderboardParseExtra(text:gsub("4321$", "x"))).dig == nil, "a broken mine field is never read")
      -- how a 1.8.0 client reads it: its own parser (Leaderboard.lua as released, from git) on the new message
      ck(OLD_LB, "the 1.8.0 Leaderboard.lua (tools/tests/fixtures/Leaderboard_1_8_0.lua) to read the new message with")
      if OLD_LB then
        local chunk = assert(loadstring(OLD_LB, "Leaderboard.lua 1.8.0"))
        local old = setmetatable({}, { __index = T })
        chunk("TapCatForever", old)
        ck(old.LeaderboardParseExtra ~= T.LeaderboardParseExtra, "the old parser was loaded")
        local on, ots, ox = old.LeaderboardParseExtra(text)
        ck(on == "Mina-Forever" and ots == 1700000000 and ox and ox.y and #ox.y == 5 and ox.dig == nil, "a 1.8.0 client reads the new message, Tycoon numbers and all")
        for i = 1, 5 do ck(ox and ox.y and x.y and ox.y[i] == x.y[i] or not x.y, "the same Tycoon number " .. i) end
        local _, _, ox2 = old.LeaderboardParseExtra(t2)
        -- (the Trade Gold goes as a rounded number: compare with what this version reads, since the floor sale above
        -- leaves a fraction of a gold since the selling cap scaled the prices)
        ck(ox2 and ox2.y and ox2.y[1] == 0 and px2 and ox2.g == px2.g and math.abs(ox2.g - x2.g) < 1, "and the one with zeros for Tycoon numbers")
      else
        local rest = text:match("^L2;[^;]+;%d+;[%d%.]+;[%de]+;[%d%.]+(.*)$")
        local yt = rest:match("^;([%d%.]+)")
        ck(yt and not yt:find(";") and #yt <= 120 and select(2, yt:gsub("%.", "")) == 4, "an older client reads only the Tycoon numbers: " .. tostring(yt))
      end
      local boards = {}
      for _, pb in ipairs(T.LB_PROF_BOARDS) do boards[pb[1]] = pb end
      ck(boards.minedeep and boards.mineblocks, "two new boards")
      db.ui.shareDev = true
      local rows = T:LeaderboardSection("prof", "minedeep")
      local me
      for _, row in ipairs(rows) do if row.self then me = row end end
      ck(me and me.val == 212, "the board shows our deepest row")
      rows = T:LeaderboardSection("prof", "mineblocks")
      me = nil
      for _, row in ipairs(rows) do if row.self then me = row end end
      ck(me and me.val == 4321, "and our blocks dug")

      ------------------------------------------------ the screens
      clear()
      T.GatherIncome = function() return 100 end
      s.mats.mn_flint, s.mats.mn_heavy = 30, 12
      if not (T.window and T.window:IsShown()) then T:ToggleWindow() end
      local win = T.window
      win:SelectTab(win.TAB_PROFESSIONS)
      local bf = win.profBag
      bf:Show()
      win.bagTab = "mine"
      win:Refresh()
      local mb = bf.mineBag
      local row
      for _, rw in ipairs(mb.rows) do if rw:IsShown() and rw.key == "mn_heavy" then row = rw end end
      ck(row and row:GetScript("OnMouseUp"), "a row sells at Gilly's")
      ck((mb.left:GetText() or "") == "Sell at Gilly's", "the Bag's button: Sell at Gilly's")
      -- (1.9.1) a click on a row opens the mine with the cat at Gilly's stall, her Sell page showing that good
      local m0 = T:Miner()
      m0:Teleport(30, m0.c)
      if row then row:GetScript("OnMouseUp")(row, "LeftButton") end
      local U = T.UI.MINE
      local v = U.v
      ck(v and v:IsOpen() and v.gillyShown and v.gilly.tab == "sell" and v.gilly.focus == "mn_heavy", "the mine opens on Gilly's Sell page")
      ck(m0.r == MN.SURFACE and m0.sv.face and m0.sv.face[1] == 30, "the cat is up top, the face noted first")
      local grow
      for _, rw in ipairs(v.gilly.rows) do if rw:IsShown() and rw.key == "mn_heavy" then grow = rw end end
      ck(grow and grow.hl:IsShown(), "the good is marked")
      grow.more.scripts.OnClick(grow.more)
      ck(T:MineKeep("mn_heavy") == 5, "+ steps the Keep amount")
      ck((grow.sell:GetText() or "") == "Sell 7", "it sells all but the Keep: " .. tostring(grow.sell:GetText()))
      grow.sell.scripts.OnClick(grow.sell)
      ck(s.mats.mn_heavy == 5, "sold")
      v.gilly.allBtn.scripts.OnClick(v.gilly.allBtn)
      ck((s.mats.mn_flint or 0) == 0, "Sell all sells the leftovers")
      v:Close()
      win:SelectTab(win.TAB_PROFESSIONS)
      bf:Show()
      win.bagTab = "mine"
      win:Refresh()
      bf:Hide()
      -- the Commission window shows the Building materials
      T:ToggleCommissions()
      local cw = T.commissionWin
      cw.tab = 1; cw:Refresh()
      ck(cw.build and cw.build:IsShown(), "the Building materials panel")
      cw:Hide()
      T.GatherIncome = gather

      if #fails > 0 then return table.concat(fails, "\n") end
      return "ok"
    '''.replace("SEEDVAL", str(seed)))
    assert r == "ok", "mine trade:\n" + str(r)
    for name in ("MineTrade.lua",):
        text = open(os.path.join(ROOT, name), encoding="utf-8").read()
        assert "—" not in text, name + " has an em dash"
        for s in re.findall(r'"((?:[^"\\]|\\.)*)"', text):
            assert "!" not in s, name + ": exclamation mark in " + s
            assert "test mode" not in s.lower(), name + ": names test mode: " + s
        for w in ("geode", "stamina", "energy", "oil ", "banking", "mini-game", "timer"):
            for s in re.findall(r'"((?:[^"\\]|\\.)*)"', text.lower()):
                assert w not in s, name + ": " + w + " in " + s
    print("mine trade (sale math and Renown once, the floor, Keep N, Sell leftovers, the delivery quests and the crate, the Commission part, work orders, layer TapCoins once, achievements, the Leaderboard old and new, Sell at Gilly's and panels): all checks passed")
