# 1.8.0 test boosts (TestTools.lua): every system registers its own boosts; each one runs without an error
# on a fresh cat, "Boost everything" and "New day" work, the window lists every group, and none of it
# works outside test mode.

def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local db = T.db
      db.ui.testMode = nil
      ck(not T:TestBoost("coins10m") and T:TestBoostAll() == 0 and not T:ToggleTestBoosts(), "test mode only")
      db.ui.testMode = true
      ck(#T.TEST_BOOSTS >= 10, "boosts registered: " .. #T.TEST_BOOSTS)
      -- every boost runs without an error (an error prints "failed")
      local printed = {}
      local realPrint = T.Print
      T.Print = function(self, m, ...) printed[#printed + 1] = tostring(m); return realPrint(self, m, ...) end
      for _, b in ipairs(T.TEST_BOOSTS) do
        if not b.key:find("^hour") then T:TestBoost(b.key) end
      end
      for _, m in ipairs(printed) do ck(not m:find("failed", 1, true), m) end
      local c0 = db.coins
      ck(T:TestBoost("coins10m") and db.coins == c0 + 1e7, "+10M TapCoins")
      ck(T:TestBoostAll("Cat") >= 3, "the Cat group's All")
      ck(T:TestBoostAll() >= 8, "boost everything")
      T.Print = realPrint
      -- New day: the casino's lucky odds start over
      T:CasinoLuck().net = 99999; T:CasinoLuck().used = T.CASINO_LUCKY_CAP
      ck(T:TestNewDay() >= 2 and T:CasinoLuck().net == 0 and T:CasinoLuckyLeft() == T.CASINO_LUCKY_CAP, "new day resets the lucky odds")
      -- the window: every group heading shows somewhere as you scroll
      ck(T:ToggleTestBoosts(), "opens")
      local f = T.testBoosts
      local seen = {}
      for s = 0, f.maxScroll do
        f.scroll = s; f:Refresh()
        for _, h in ipairs(f.heads) do if h:IsShown() then seen[h.text] = true end end
      end
      for _, g in ipairs(T.TEST_BOOST_GROUPS) do ck(seen[g], "group listed: " .. g) end
      f.scroll = 0; f:Refresh()
      local b = f.btns[2][1]   -- line 1 is the first heading
      ck(b.key and b.text ~= "", "buttons have boosts")
      T:ToggleTestBoosts()
      return table.concat(fails, "; ")
    ''')
    if r:
        raise AssertionError("test boosts: " + r)
    print("test boosts section (each boost runs, group All, everything, new day, window lists every group, test mode only): all checks passed")
    check_features(seed, load_addon)


# 1.7.17: the boosts of the eight 1.7.17 systems (each registered in its own file), New week and its
# resets (Commissions board, Goldsmith's Exchange cap, Quartermaster weekly goods, weekly quests), the
# companion presents' day reset, and what each group's boosts really do.
def check_features(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local db = T.db
      db.ui.testMode = nil
      ck(T:TestNewWeek() == 0, "New week: test mode only")
      db.ui.testMode = true
      local printed = {}
      local realPrint = T.Print
      T.Print = function(self, m, ...) printed[#printed + 1] = tostring(m); return realPrint(self, m, ...) end

      -- every group is there, each with a few boosts, and no key twice
      local count, keys = {}, {}
      for _, b in ipairs(T.TEST_BOOSTS) do
        count[b.group] = (count[b.group] or 0) + 1
        ck(not keys[b.key], "boost key twice: " .. b.key); keys[b.key] = true
      end
      for _, g in ipairs({ "Trade Quests", "Commissions", "Satchel", "Guild Marks", "Hall of Renown", "Monument",
          "Companion Treats", "Dyes", "Provisions", "Expeditions" }) do
        ck((count[g] or 0) >= 2, "group with boosts: " .. g .. " (" .. tostring(count[g]) .. ")")
      end
      ck(keys.newday and keys.newweek, "New day and New week in the Time group")
      ck(T.TEST_BOOST_GROUPS[1] == "Time", "the Time group comes first: " .. tostring(T.TEST_BOOST_GROUPS[1]))
      ck(T.TEST_DAY_RESETS.companiongifts and T.TEST_WEEK_RESETS.commissions and T.TEST_WEEK_RESETS.monument
        and T.TEST_WEEK_RESETS.guildmarks and T.TEST_WEEK_RESETS.quests, "the day and week resets are registered")

      -- a cat with a trade and every companion to work with
      T:TestBoost("comps"); T:TestBoost("profsopen")
      local s = T:ProfState()

      -- Boost everything: every "all" boost of every group
      local n = T:TestBoostAll()
      ck(n >= 30, "boost everything ran " .. n)

      -- Trade Quests: the board holds trade quests, and they finish
      ck(T:TestBoost("tqboard"), "trade quests on the board")
      local q = db.quests
      for _, quest in ipairs(q.daily) do ck(T.TRADE_QUEST_COUNTERS[quest.counter], "a trade daily: " .. tostring(quest.counter)) end
      ck(q.weekly[1] and q.weekly[1].name == "Master Artisan", "the weekly is Master Artisan")
      ck(T:TestBoost("tqdone"), "finish trade quests")
      for _, quest in ipairs(q.daily) do ck(T:QuestProgress(quest) >= quest.goal, "trade quest done: " .. quest.name) end
      ck(T:QuestProgress(q.weekly[1]) >= q.weekly[1].goal, "Master Artisan done")

      -- Commissions: every tier posted, completed, and New week posts a new board
      ck(T:TestBoost("commreach"), "every tier posted")
      local list = T:CommissionBoard()
      ck(#list == #T.COMMISSION_TIERS, "three commissions: " .. #list)
      local seals0 = T:CommissionState().seals
      ck(T:TestBoost("commclaim"), "complete the board")
      for i, cm in ipairs(T:CommissionBoard()) do ck(cm.claimed, "commission claimed: " .. i) end
      ck(T:CommissionState().seals > seals0, "Seals from the board")
      T:TestBoost("commshop")
      local shopNeed = 0
      for _, e in ipairs(T.COMMISSION_SHOP) do if not T:CommissionShopOwned(e.key) then shopNeed = shopNeed + e.seals end end
      ck(T:CommissionState().seals >= shopNeed, "Seals for the whole shop")
      local oldList = T:CommissionState().list

      -- Monument: up a tier, and the Exchange cap used
      local t0 = T:MonumentTier()
      ck(T:TestBoost("montier") and T:MonumentTier() == t0 + 1, "Monument +1 tier: " .. t0 .. " -> " .. T:MonumentTier())
      ck(T:TestBoost("montier5") and T:MonumentTier() == t0 + 6, "Monument +5 tiers: " .. T:MonumentTier())
      s.gold = 1e18
      local ok, msg = T:ExchangeBuy(5)
      ck(ok and T:ExchangeLeft() == T.EXCHANGE_WEEKLY - 5, "the Exchange sells 5: " .. tostring(msg))
      ck(T:TestBoost("monexcap") and T:ExchangeLeft() == T.EXCHANGE_WEEKLY, "Exchange cap reset")
      T:ExchangeBuy(7)
      ck(T:ExchangeLeft() == T.EXCHANGE_WEEKLY - 7, "7 more bought")

      -- Guild Marks: Grand Master in every guild, every good affordable; the Heroic Cache bought this week
      ck(T:TestBoost("gmafford"), "every good affordable")
      for _, craft in ipairs(T.GUILD_ORDER) do
        ck(T:GuildRank(craft) == #T.GUILD_RANKS, "Grand Master: " .. craft)
        local need = 0
        for _, g in ipairs(T:QuartermasterGoods(craft)) do
          if not T:QuartermasterHave(g.key, craft) then need = need + g.marks end
        end
        ck(T:GuildMarks(craft) >= need, "marks for every good: " .. craft)
      end
      local craft = T:CraftProf()
      ck(T:BuyQuartermasterGood("gm_heroic", craft) and T:QuartermasterThisWeek("gm_heroic"), "the Heroic Cache bought")
      local cosmetic = "gm_tabard_" .. T.GUILD_STYLE[craft].key
      ck(T:QuartermasterHave(cosmetic, craft) or T:BuyQuartermasterGood(cosmetic, craft), "the tabard is affordable")

      -- weekly quests: remember this week's
      local weekly0 = q.weekly[1]

      -- New week: the Exchange cap, the Commissions board, the weekly goods and the weekly quests start over
      ck(T:TestBoost("newweek"), "New week runs")
      ck(T:ExchangeLeft() == T.EXCHANGE_WEEKLY, "New week resets the Exchange cap: " .. T:ExchangeLeft())
      local newList = T:CommissionBoard()
      ck(T:CommissionState().list ~= oldList and #newList == #T.COMMISSION_TIERS, "New week posts a new board")
      for i, cm in ipairs(newList) do ck(not cm.claimed, "a new commission open: " .. i) end
      ck(not T:QuartermasterThisWeek("gm_heroic") and not T:QuartermasterProblem("gm_heroic", craft), "the Heroic Cache is for sale again")
      ck(db.quests.weekly[1] ~= weekly0 and db.quests.week == T.QuestWeekKey(), "New week rolls the weekly quest")

      -- Satchel: pockets, stock and charges
      ck(T:TestBoost("satempty") and T:SatchelPocketsOpen() == 0, "an empty satchel")
      ck(T:TestBoost("satpockets") and T:SatchelPocketsOpen() == #T.SATCHEL_POCKETS, "every pocket open")
      ck(T:TestBoost("satstock"), "satchel stock")
      local b = T:SatchelState()
      ck(b.dish and b.potion and b.supply, "every pocket packed")
      for _, sp in ipairs(T.SUPPLIES) do ck((s.mats[sp.key] or 0) >= 20, "supplies: " .. sp.key) end
      ck(T:TestBoost("satcharges"), "charges full")
      for _, sp in ipairs(T.SUPPLIES) do ck(T:SatchelState().charges[sp.key] == T.SATCHEL_CHARGES, "charges: " .. sp.key) end

      -- Hall of Renown: the Legacy perks open, the milestones, the regalia
      ck(T:TestBoost("hallperks") and T:HallLegacyOpen(), "the Legacy perks open")
      ck(T:HallRenownEver() >= 20000 and db.titles.Tradesman and db.titles["Merchant Baron"], "every milestone reached")
      ck(T:CompanionOwned("skyledger"), "the Skyborne Ledger Cat")
      ck(T:HallCrestRank() == #T.HALL_CREST_COSTS and T:HallOwnsPaws() and T:HallOwnsTool(), "every Regalia")
      local rp = T:RenownPoints()
      ck(T:TestBoost("hallrp") and T:RenownPoints() == rp + 10000, "+10,000 Renown points")
      ck(T:BuyHallLegacy("prosperity") and T:HallLegacyRank("prosperity") >= 1, "a Legacy perk bought")

      -- Companion Treats: fondness, treats, Catnip, presents and their day reset
      local owned = {}
      for _, c in ipairs(T.COMPANIONS) do if T:CompanionOwned(c.key) then owned[#owned + 1] = c.key end end
      ck(#owned > T.COMPANION_GIFTS_PER_DAY, "companions owned: " .. #owned)
      for _, k in ipairs(owned) do ck(T:CompanionHearts(k) == 10, "10 hearts: " .. k) end
      ck((s.mats.p_catnip or 0) >= 5 and (s.mats.smallfish or 0) >= 20, "Catnip Elixir and treats")
      ck(T:CompanionBedOwned("anvil"), "every bed")
      local opened = 0
      for _, k in ipairs(owned) do if T:ClaimCompanionGift(k) then opened = opened + 1 end end
      ck(opened == T.COMPANION_GIFTS_PER_DAY and T:CompanionGiftsLeft() == 0, "presents up to the day's cap: " .. opened)
      ck(T:TestNewDay() >= 3 and T:CompanionGiftsLeft() == T.COMPANION_GIFTS_PER_DAY, "New day: presents again")
      ck(T:ClaimCompanionGift(owned[1]), "the same companion brings another present")
      ck(T:TestBoost("ctfond0") and T:CompanionHearts(owned[1]) == 0, "fondness to 0")
      ck(T:TestBoost("ctfond8") and T:CompanionHearts(owned[1]) == 8, "fondness 8 hearts")
      ck(T:TestBoost("ctgifts") and T:CompanionGiftsLeft() == T.COMPANION_GIFTS_PER_DAY, "presents reset")

      -- Dyes: every vat, a stack of every dye, and a two-tone special dye job
      ck(T:DyeVat() == #T.DYE_VATS, "every Dye Vat")
      for _, d in ipairs(T.DYES) do ck((s.mats[d.key] or 0) >= 20, "dye: " .. d.key) end
      local dyeOk, dyeWhy = T:ApplyDye("effect", "dye_prism", "dye_ghost")
      ck(dyeOk, "a two-tone special dye on the effect (the crest): " .. tostring(dyeWhy))
      ck(T:TestBoost("dyewash") and not T:SlotDyes("effect"), "washed out")
      ck(T:TestBoost("dyenovat") and T:DyeVat() == 0 and T:TestBoost("dyevats") and T:DyeVat() == #T.DYE_VATS, "the vats off and on")

      -- Provisions: goods for every crate on the longest trip, and the picks
      for _, p in ipairs(T.PROVISIONS) do
        ck(T:ProvisionPlan(p.key, { db.class }, 24 * 3600, 9000), "goods for a " .. p.name)
        ck(T:TestBoost("provpick" .. p.key) and T:ProvisionPick("solo") == p.key and T:ProvisionPick("party") == p.key, "pick: " .. p.key)
      end
      ck(T:TestBoost("provnone") and not T:ProvisionPick("solo"), "no crate")
      ck(not T:TestBoost("provrelease"), "nothing held: the boost says it didn't apply")

      -- each group's All button, then everything again: nothing fails
      for _, g in ipairs({ "Trade Quests", "Commissions", "Satchel", "Guild Marks", "Hall of Renown", "Monument",
          "Companion Treats", "Dyes", "Provisions" }) do
        T:TestBoostAll(g)
      end
      ck(T:TestBoostAll() >= 20, "boost everything again")
      T:TestNewWeek(); T:TestNewDay()
      T.Print = realPrint
      for _, m in ipairs(printed) do ck(not m:find("failed", 1, true), m) end

      -- a day or week reset that breaks says so, and the rest still run
      printed = {}
      T.Print = function(self, m, ...) printed[#printed + 1] = tostring(m); return realPrint(self, m, ...) end
      local days, weeks = 0, 0
      for _ in pairs(T.TEST_DAY_RESETS) do days = days + 1 end
      for _ in pairs(T.TEST_WEEK_RESETS) do weeks = weeks + 1 end
      T.RegisterTestDayReset("zzbroken", function() error("broken day") end)
      T.RegisterTestWeekReset("zzbroken", function() error("broken week") end)
      ck(T:TestNewDay() == days and T:TestNewWeek() == weeks, "a broken reset doesn't stop the others")
      T.TEST_DAY_RESETS.zzbroken = nil; T.TEST_WEEK_RESETS.zzbroken = nil
      T.Print = realPrint
      local saidDay, saidWeek = false, false
      for _, m in ipairs(printed) do
        if m:find("day reset zzbroken failed", 1, true) then saidDay = true end
        if m:find("week reset zzbroken failed", 1, true) then saidWeek = true end
      end
      ck(saidDay and saidWeek, "a broken day or week reset prints that it failed")

      -- the window lists every group as it scrolls, and says where the list is
      ck(T:ToggleTestBoosts(), "opens")
      local f = T.testBoosts
      local seen = {}
      for sc = 0, f.maxScroll do
        f.scroll = sc; f:Refresh()
        for _, h in ipairs(f.heads) do if h:IsShown() then seen[h.text] = true end end
      end
      for _, g in ipairs(T.TEST_BOOST_GROUPS) do ck(seen[g], "group listed: " .. g) end
      ck(f.maxScroll > 0 and f.pos.text and f.pos.text:find("of " .. #T.TEST_BOOST_GROUPS, 1, true), "the list scrolls: " .. tostring(f.pos.text))
      T:ToggleTestBoosts()
      return table.concat(fails, "; ")
    ''')
    if r:
        raise AssertionError("test boosts (1.7.17 systems): " + r)
    print("test boosts, 1.7.17 systems (every group, each boost, everything, New week resets the Exchange cap, the Commissions board, weekly goods and quests, presents' New day, window scrolls): all checks passed")
