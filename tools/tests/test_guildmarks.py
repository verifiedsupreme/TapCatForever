# 1.7.17 Guild Marks and the Guild Quartermasters (GuildMarks.lua, UI_Quartermaster.lua): every point of
# guild reputation is also a Guild Mark, past Grand Master too; older saves start with a quarter of their
# reputation; goods open by rank (supply crate, weekly Heroic Cache for the whole account, a Standing
# Order slot, tabard, banner, pet and tap effects for every cat, a guild companion at Grand Master);
# the API other features use (GuildMarks, SpendGuildMarks, RegisterQuartermasterGood); the window and
# the Guild view's button; a save from before loads.

def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local function clean(s, what)
        ck(type(s) == "string" and not s:find("!") and not s:find("\226\128\148"), what .. ": plain wording: " .. tostring(s))
        -- a guild name that starts with "The" never comes after another article ("the The Silken Thread")
        ck(type(s) == "string" and not s:find("%f[%a][Tt]he The ") and not s:find("%f[%a][Aa]n? The "), what .. ": one article: " .. tostring(s))
        -- "family" is the code's word for a gathering family, not the player's
        ck(type(s) == "string" and not s:lower():find("family", 1, true), what .. ": no internal words: " .. tostring(s))
      end
      local db = T.db
      T:SetClass("MAGE")
      local craft = T:CraftProf()
      ck(craft == "tailoring", "a Mage's guild is The Silken Thread")
      local d = T:DepthState()

      -- 1. marks from reputation, seeded once from an older save's reputation
      d.rep[craft] = 4000; d.marks = nil; d.marksEver = nil
      ck(T:GuildMarks() == 1000, "an older save starts with a quarter of its reputation: " .. T:GuildMarks())
      ck(T:GuildMarks() == 1000, "seeded only once")
      T:AddGuildRep(craft, 250)
      ck(d.rep[craft] == 4250 and T:GuildMarks() == 1250, "250 reputation is 250 marks: " .. T:GuildMarks())
      -- past Grand Master reputation still pays marks
      d.rep[craft] = 40000
      local m0 = T:GuildMarks()
      T:AddGuildRep(craft, 300)
      ck(T:GuildMarks() == m0 + 300 and T:GuildRank(craft) == 7, "marks past Grand Master")
      ck(T:GuildMarksEver(craft) >= T:GuildMarks(), "marks ever counts every mark")
      -- a work order's reward gives marks too
      local list = T:WorkOrders(craft)
      local o = list[1]
      local s = T:ProfState()
      if o.kind == "gear" then T:Bag()[o.key] = (T:Bag()[o.key] or 0) + o.n else s.mats[o.key] = (s.mats[o.key] or 0) + o.n end
      local before = T:GuildMarks()
      ck(T:FillOrder(o.id), "an order is filled")
      ck(T:GuildMarks() == before + o.rep, "an order pays its reputation in marks too: " .. (T:GuildMarks() - before) .. " vs " .. o.rep)
      -- the API: spend
      local have = T:GuildMarks()
      local ok, why = T:SpendGuildMarks(craft, have + 1)
      ck(not ok and why and why:find("Guild Marks"), "can't spend more than you have")
      clean(why, "spend refusal")
      ck(T:SpendGuildMarks(craft, 100) and T:GuildMarks() == have - 100, "spend 100")
      ck(T:GuildMarks("herbalism") == 0 and not T:SpendGuildMarks("herbalism", 1), "no guild, no marks")
      -- another cat has its own marks
      local wd = T:ProfState("WARRIOR")
      ck(not (type(wd.depth) == "table" and type(wd.depth.marks) == "table" and (wd.depth.marks.tailoring or 0) > 0), "the Warrior has no Silken Thread marks")

      -- 2. goods: every guild sells its own, in rank order, with plain text
      local function keys(c)
        local out = {}
        for _, g in ipairs(T:QuartermasterGoods(c)) do out[#out + 1] = g.key end
        return table.concat(out, " ")
      end
      local goods = T:QuartermasterGoods(craft)
      -- the guild's own goods (other features add theirs, like the Enchanting Formulas and Boss Prep's recipes)
      local own = 0
      for _, g in ipairs(goods) do if g.key:find("^gm_") and g.key ~= "gm_deckbox" then own = own + 1 end end
      ck(own == 8, "eight goods of the guild's own: " .. keys(craft))
      -- (1.8.0) and the Darkmoon Faire's weekly Deck Box (FaireTies.lua)
      ck(keys(craft):find("gm_deckbox", 1, true), "the Deck Box for a guild: " .. keys(craft))
      for i = 2, #goods do ck(goods[i].rank >= goods[i - 1].rank, "rank order: " .. keys(craft)) end
      ck(keys("blacksmithing"):find("gm_tabard_bs") and not keys("blacksmithing"):find("gm_tabard_tl"), "each guild sells its own tabard")
      for _, g in ipairs(T.QM_GOODS) do
        clean(g.desc, g.key); clean(g.name, g.key)
        -- a guild's name is never used as an adjective ("in The Silken Thread colours")
        for _, gd in pairs(T.GUILDS) do
          ck(not g.desc:find(gd.name .. " colours", 1, true) and not g.desc:find(gd.name .. " banners", 1, true), g.key .. ": " .. g.desc)
        end
      end
      for _, gc in ipairs(T.GUILD_ORDER) do
        local text = T.CompanionGuildText(T.COMPANION_BY_KEY[T.GUILD_COMPANIONS[gc]])
        clean(text, "companion text " .. gc)
        ck(text:find("Quartermaster sells it", 1, true), "companion text says who sells it: " .. text)
      end
      -- prices as designed (marks never come cheaper than designed; TapCoins only on the tabard and companion)
      local G = T.QM_GOOD_BY_KEY
      ck(G.gm_crate.marks == 2500 and G.gm_crate.rank == 1 and G.gm_crate.limit == "repeat", "crate 2,500 (1.9.2; was 2,000), any rank, repeatable")
      ck(G.gm_heroic.marks == 600 and G.gm_heroic.limit == "weekly", "Heroic Cache 600 a week")
      ck(G.gm_tabard_tl.marks == 3000 and G.gm_tabard_tl.coins == 2500 and G.gm_tabard_tl.rank == 2, "tabard 3,000 + 2,500 at Apprentice")
      ck(G.gm_banner_tl.marks == 8000 and G.gm_banner_tl.rank == 4, "banner 8,000 at Expert")
      ck(G.gm_pet_tl.marks == 12000 and G.gm_tap_tl.marks == 12000 and G.gm_pet_tl.rank == 5, "effects 12,000 at Artisan")
      ck(G.gm_comp_tl.marks == 40000 and G.gm_comp_tl.coins == 150000 and G.gm_comp_tl.rank == 7, "companion 40,000 + 150,000 at Grand Master")
      for _, g in ipairs(T.QM_GOODS) do
        ck(g.coins == 0 or g.key:find("tabard") or g.key:find("comp"), "TapCoins only co-pay the tabard and companion: " .. g.key)
      end

      -- 3. rank gates
      d.rep[craft] = 1000   -- Journeyman
      d.marks[craft] = 100000
      db.coins = 1000000
      why = T:QuartermasterProblem("gm_banner_tl")
      ck(why and why:find("Expert"), "the banner needs Expert: " .. tostring(why))
      clean(why, "rank refusal")
      ck(not T:BuyQuartermasterGood("gm_banner_tl"), "can't buy above your rank")
      ck(T:QuartermasterProblem("gm_tabard_bs") and T:QuartermasterProblem("gm_tabard_bs"):find("Thorium"), "another guild's tabard isn't sold here")

      -- 4. the tabard: paid, given to every cat on the account
      local m1, c1 = T:GuildMarks(), db.coins
      ck(T:BuyQuartermasterGood("gm_tabard_tl"), "bought the tabard")
      ck(T:GuildMarks() == m1 - 3000 and db.coins == c1 - 2500, "paid 3,000 marks and 2,500 TapCoins")
      ck(T:Owned("MAGE").gm_tabard_tl and T:Owned("WARRIOR").gm_tabard_tl, "every cat has the tabard")
      ck(T.ITEMS.gm_tabard_tl.slot == "chest" and T.ITEMS.gm_tabard_tl.art == "chest_tabard", "a chest cosmetic drawn as a tabard")
      ck(not T:BuyQuartermasterGood("gm_tabard_tl"), "bought once")
      ck(T:QuartermasterHave("gm_tabard_tl") == "Owned", "shown as owned")
      -- a cat that comes later gets it too
      T:Owned("ROGUE").gm_tabard_tl = nil
      ck(T:GuildCosmeticSync() >= 1 and T:Owned("ROGUE").gm_tabard_tl, "synced to a cat without it")
      -- where it comes from
      local how = table.concat(T:HowToGet(T.ITEMS.gm_tabard_tl), " / ")
      ck(how:find("Silken Thread") and how:find("Apprentice") and how:find(T.Commas(3000), 1, true), "how to get it: " .. how)
      clean(how, "how to get it")
      -- wearable
      ck(T:Equip(T.ITEMS.gm_tabard_tl) ~= false and T:GetLoadout().chest == "gm_tabard_tl", "the tabard can be worn")

      -- 5. the Standing Order: one more order slot for this cat
      local slots = T:OrderSlots()
      ck(T:BuyQuartermasterGood("gm_orderslot") and T:OrderSlots() == slots + 1, "one more order slot")
      ck(not T:BuyQuartermasterGood("gm_orderslot"), "once per cat")
      ck(T:QuartermasterBought("gm_orderslot") == 1 and T:QuartermasterBought("gm_orderslot", "WARRIOR") == 0, "the Warrior's board is its own")

      -- 6. the supply crate: the family's materials, repeatable, no TapCoins
      local coins0 = db.coins
      local before = {}
      for k, v in pairs(s.mats) do before[k] = v end
      ck(T:BuyQuartermasterGood("gm_crate") and T:BuyQuartermasterGood("gm_crate"), "two crates")
      local gained = 0
      for k, v in pairs(s.mats) do if v > (before[k] or 0) then gained = gained + 1 end end
      ck(gained >= 1, "the crate gives materials")
      ck(db.coins == coins0, "a crate pays no TapCoins")
      for _ = 1, 200 do
        for _, e in ipairs(T:GuildCrateRoll(craft)) do
          local fam = T.MAT_BY_KEY[e[1]]
          ck(fam and e[2] > 0, "a real material: " .. tostring(e[1]))
          ck(e[2] < 1e15, "a sane amount")
        end
      end

      -- 7. the weekly Heroic Cache: once a week for the whole account
      d.rep[craft] = 30000
      local heroic0 = T:ChestsOf("heroic")
      ck(T:BuyQuartermasterGood("gm_heroic") and T:ChestsOf("heroic") == heroic0 + 1, "a Heroic Cache in the Treasure Bag")
      why = T:QuartermasterProblem("gm_heroic")
      ck(why and why:find("Tuesday"), "one a week: " .. tostring(why))
      clean(why, "weekly refusal")
      -- another cat on the account can't buy a second one this week
      T:SetClass("WARRIOR")
      local bcraft = T:CraftProf()
      T:DepthState().rep[bcraft] = 30000
      T:AddGuildMarks(bcraft, 50000)
      ck(not T:BuyQuartermasterGood("gm_heroic"), "the account's weekly limit covers alts")
      -- next week it's on sale again
      db.guildQM.weekly.gm_heroic = "19990101"
      ck(T:QuartermasterProblem("gm_heroic") == nil, "next week again")
      -- the Warrior buys the Thorium Brotherhood companion at Grand Master
      db.coins = 200000
      ck(T.COMPANION_BY_KEY.forgecoat and T.COMPANION_BY_KEY.forgecoat.guild == "blacksmithing", "the Forgecoat Prowler is a guild companion")
      ck(T:CompanionBuyProblem("forgecoat"):find("Quartermaster"), "not sold for TapCoins in the companion window")
      clean(T:CompanionBuyProblem("forgecoat"), "companion text")
      -- a companion whose model this game can't load isn't sold
      T.companionMissing.forgecoat = true
      why = T:QuartermasterProblem("gm_comp_bs")
      ck(why and why:find("model", 1, true), "no model, no sale: " .. tostring(why))
      ck(not T:BuyQuartermasterGood("gm_comp_bs") and not T:CompanionOwned("forgecoat") and db.coins == 200000, "nothing taken for a missing model")
      T.companionMissing.forgecoat = nil
      ck(T:BuyQuartermasterGood("gm_comp_bs") and T:CompanionOwned("forgecoat") and db.coins == 50000, "the companion: 150,000 TapCoins and owned")
      ck(not T:BuyQuartermasterGood("gm_comp_bs"), "once")
      T:SetClass("MAGE")
      ck(T:CompanionOwned("forgecoat"), "the whole account owns it")
      -- the guild displays are free of other companions and real Forever cats
      local used = {}
      for _, c in ipairs(T.COMPANIONS) do
        ck(not used[c.display], "display used once: " .. c.display); used[c.display] = true
      end
      ck(used[145260] and used[145261] and used[8571], "the three guild cats are listed")

      -- 8. banner, pet and tap effects
      T:AddGuildMarks(craft, 40000)
      for _, k in ipairs({ "gm_banner_tl", "gm_pet_tl", "gm_tap_tl" }) do
        ck(T:BuyQuartermasterGood(k), "bought " .. k)
        ck(T:Owned("MAGE")[k] and T:Owned("PRIEST")[k], k .. " for every cat")
      end
      ck(T.ITEMS.gm_banner_tl.slot == "effect" and T.ITEMS.gm_banner_tl.fxLayer == "back", "the banner is a back effect")
      ck(T.ITEMS.gm_pet_tl.slot == "pet" and T.ITEMS.gm_tap_tl.slot == "tap", "pet and tap effects")
      ck(T:Equip(T.ITEMS.gm_banner_tl) ~= false, "the banner can be shown")

      -- 9. the API for other features: an Enchanting formula registered later
      local learned = 0
      T.RegisterQuartermasterGood({ key = "test_formula", name = "Formula: Test", icon = "INV_Scroll_03", rank = 4, marks = 1500,
        craft = "tailoring", kind = "recipe", desc = "A test formula.", onBuy = function() learned = learned + 1 end })
      ck(keys(craft):find("test_formula"), "registered goods show for their guild")
      ck(not keys("blacksmithing"):find("test_formula"), "only for that guild")
      local m2 = T:GuildMarks()
      ck(T:BuyQuartermasterGood("test_formula") and learned == 1 and T:GuildMarks() == m2 - 1500, "a registered good is bought")
      ck(T:QuartermasterBought("test_formula") == 1 and not T:BuyQuartermasterGood("test_formula"), "learned once per cat")
      -- registering again replaces it
      T.RegisterQuartermasterGood({ key = "test_formula", name = "Formula: Test", rank = 4, marks = 1600, onBuy = function() end })
      local n = 0
      for _, g in ipairs(T.QM_GOODS) do if g.key == "test_formula" then n = n + 1 end end
      ck(n == 1 and T.QM_GOOD_BY_KEY.test_formula.marks == 1600, "registered once")
      ck(not pcall(T.RegisterQuartermasterGood, { key = "bad" }), "a good without a name or onBuy is refused")

      -- 10. the window and the Guild view
      T:CreateWindow(); T.window:Show()
      local win = T.window
      win:SelectTab(win.TAB_PROFESSIONS)
      win.profView = "guild"; win:Refresh()
      _update(0.6)
      ck(T:ToggleQuartermaster() and TapCatForeverQuartermaster:IsShown(), "the window opens")
      local f = T.quartermaster
      ck(f.title:GetText() == "The Silken Thread Quartermaster", "titled: " .. tostring(f.title:GetText()))
      ck(f.sub:GetText():find(T.Commas(T:GuildMarks()), 1, true), "shows the marks: " .. tostring(f.sub:GetText()))
      local rows, names = 0, {}
      local pages = math.ceil(#T:QuartermasterGoods(craft) / #f.rows)
      ck(pages >= 2, "more than one page (Enchanting and Boss Prep add goods): " .. pages)
      for page = 1, pages do
        f.page = page; f:Refresh()
        for _, row in ipairs(f.rows) do
          if row:IsShown() and row.good then
            rows = rows + 1; names[#names + 1] = row.good.key
            clean(row.desc:GetText(), "row " .. row.good.key)
            local lines = {}
            GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
            row:GetScript("OnEnter")(row)
            GameTooltip.AddLine = nil
            local tip = table.concat(lines, " / ")
            ck(tip:find("rank", 1, true), row.good.key .. ": the tooltip says the rank: " .. tip)
            clean(tip, "tooltip " .. row.good.key)
          end
        end
      end
      ck(rows == #T:QuartermasterGoods(craft), "every good on a row: " .. rows .. " " .. table.concat(names, " "))
      -- a good with TapCoins asks twice
      d.rep[craft] = 30000
      T:AddGuildMarks(craft, 40000); db.coins = 200000
      f.page = 1; f:Refresh()
      local comp
      for page = 1, pages do
        f.page = page; f:Refresh()
        for _, row in ipairs(f.rows) do if row:IsShown() and row.good and row.good.key == "gm_comp_tl" then comp = row end end
        if comp then break end
      end
      ck(comp, "the companion row")
      local timers = {}
      local oldTimer = C_Timer
      C_Timer = { After = function(sec, fn) timers[#timers + 1] = { sec, fn } end }
      if comp then
        comp.buy:GetScript("OnClick")(comp.buy)
        ck(not T:CompanionOwned("moonweave") and comp.buy:GetText() == "Sure?", "first click asks")
        -- the time to confirm runs out: the label goes back to Buy
        ck(#timers == 1, "a timer resets the label")
        _clock = _clock + 5
        if timers[1] then timers[1][2]() end
        ck(comp.buy:GetText() == "Buy", "back to Buy after the time runs out: " .. tostring(comp.buy:GetText()))
        comp.buy:GetScript("OnClick")(comp.buy)
        ck(not T:CompanionOwned("moonweave") and comp.buy:GetText() == "Sure?", "a late click asks again")
        comp.buy:GetScript("OnClick")(comp.buy)
        ck(T:CompanionOwned("moonweave") and db.coins == 50000, "second click buys")
      end
      C_Timer = oldTimer
      T:ToggleQuartermaster()
      ck(not TapCatForeverQuartermaster:IsShown(), "and closes")
      -- six orders fit: the Standing Order with two Guild Ties ranks
      d.perks.orders = 2
      d.orderAt = {}
      local orders = T:WorkOrders(craft)
      ck(#orders == 6, "six orders on the board: " .. #orders)
      local chat0 = #_chat
      -- where the order rows sit: the sixth one ends above the rare finds line (y -380)
      local oldRefresh, seen = T.UI.QuartermasterGuildRefresh, nil
      T.UI.QuartermasterGuildRefresh = function(gHead, rows, n)
        if rows and not seen then
          seen = rows; rows.qmTight = nil
          for _, row in ipairs(rows) do
            row.SetPoint = function(s, a, rel, x, y) s._y = type(rel) == "number" and x or y end
            row.SetHeight = function(s, h) s._h = h end
          end
        end
        return oldRefresh(gHead, rows, n)
      end
      win:Refresh(); _update(0.6)
      T.UI.QuartermasterGuildRefresh = oldRefresh
      ck(seen and #seen >= 6, "six order rows")
      if seen then
        for k = 1, 6 do
          local row = seen[k]
          ck(row and row._y and row._h and row._y - row._h >= -380, "order row " .. k .. " ends above the rare finds line: " .. tostring(row and row._y) .. " " .. tostring(row and row._h))
          if k > 1 and row and row._y and seen[k - 1]._y then ck(seen[k - 1]._y - seen[k - 1]._h >= row._y, "order rows don't overlap") end
        end
      end
      for i = chat0 + 1, #_chat do ck(not tostring(_chat[i]):find("hit a problem", 1, true), "the Guild view draws: " .. tostring(_chat[i])) end
      return table.concat(fails, "\n")
    ''')
    assert not r, "guild marks:\n" + r

    # the Quartermaster's row texts fit their width at every rank, for every guild
    texts = lua.execute(r'''
      local T = TapCatForever
      local out, done = {}, {}
      local function plain(s) return (tostring(s or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")) end
      for _, class in ipairs({ "WARRIOR", "MAGE", "ROGUE", "HUNTER", "PRIEST", "DRUID", "PALADIN", "SHAMAN", "WARLOCK" }) do
        T:SetClass(class)
        local craft = T:CraftProf()
        if T.GUILDS[craft] and not done[craft] then
          done[craft] = true
          local d = T:DepthState()
          local f = T.quartermaster or T:CreateQuartermaster()
          for _, rk in ipairs(T.GUILD_RANKS) do
            d.rep[craft] = rk.rep
            for page = 1, 2 do
              f.page = page; f:Refresh()
              for _, row in ipairs(f.rows) do
                if row:IsShown() and row.good then
                  out[#out + 1] = "desc\t" .. plain(row.desc:GetText())
                  out[#out + 1] = "name\t" .. plain(row.name:GetText())
                end
              end
            end
          end
        end
      end
      return T.QM_ROW_TEXT_W .. "\n" .. table.concat(out, "\n")
    ''')
    import importlib, os, sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    est_width = importlib.import_module("test_harness").est_width
    lines = texts.split("\n")
    width = int(lines[0])
    assert len(lines) > 40, "row texts gathered: %d" % len(lines)
    for ln in lines[1:]:
        kind, t = ln.split("\t", 1)
        # est_width is for GameFontNormal; the price line is GameFontHighlightSmall (about 10/12 of it)
        w = est_width(t) * (10.0 / 12 if kind == "desc" else 1.0)
        assert w <= width - 4, "Quartermaster row text fits (%s): %r is about %.0f of %d px" % (kind, t, w, width)

    # an older save (1.7.16) with guild reputation and no marks loads and is seeded
    L = load_addon(login=False)
    L.execute('TapCatForeverDB = { cats = { classData = { MAGE = { level = 30, trade = { depth = { rep = { tailoring = 10000 }, spec = {}, cds = {}, orders = {}, perks = {} } } } } } }')
    L.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    r = L.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      T:SetClass("MAGE")
      -- (1.9.2: 10,000 reputation, so its quarter is one 2,500 mark crate; was 8,000 and 2,000)
      ck(T:GuildRep("tailoring") == 10000, "reputation kept: " .. T:GuildRep("tailoring"))
      ck(T:GuildMarks("tailoring") == 2500, "a quarter of it as marks: " .. T:GuildMarks("tailoring"))
      ck(T:QuartermasterBought("gm_crate") == 0 and T:QuartermasterProblem("gm_crate") == nil, "can buy a crate right away")
      ck(T:BuyQuartermasterGood("gm_crate") and T:GuildMarks("tailoring") == 0, "bought one")
      return table.concat(fails, "\n")
    ''')
    assert not r, "guild marks (older save):\n" + r
    print("guild marks section (marks from reputation and past Grand Master, older saves seeded, rank gates, tabard/banner/effects for every cat, Standing Order, supply crate, weekly Heroic Cache per account, guild companions, registered goods, the window and six orders): all checks passed")
