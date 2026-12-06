# 1.7.17 the Hall of Renown (HallOfRenown.lua, UI_HallOfRenown.lua): Renown points above the Renown
# shop's 1,850 go to Legacy perks with no top rank (open only once the shop is full), to cosmetic
# regalia (a 12-rank Tycoon's Crest, Golden Paws, the Gilded Tool), and Renown milestones give titles,
# the Gilded Tycoon Cat skin and the Skyborne Ledger Cat companion, each also a class achievement.
# The realm leaderboard shares the best Renown of any cat (an optional last field of L2).
import os


def check(seed, load_addon):
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    src = open(os.path.join(root, "ProfDepth.lua"), encoding="utf-8").read()
    assert "self:OrderRefill()" in src, "filling an order waits TCF:OrderRefill (Swift Orders)"

    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local db = T.db
      local me = db.class
      local s = T:ProfState()
      local d = T.DepthState(T)
      local function chatHas(sub, from)
        for i = from or 1, #_chat do if _chat[i]:find(sub, 1, true) then return _chat[i] end end
      end

      -- an existing save: no Hall yet, or something odd in its place
      s.hall = nil
      ck(T:HallLegacyRank("prosperity") == 0 and T:HallCrestRank() == 0 and not T:HallOwnsTool(), "a save without a Hall loads clean")
      s.hall = "odd"
      ck(T:HallCrestRank() == 0 and type(s.hall) == "table", "an odd Hall value is replaced")

      -- Legacy perks: closed until every Renown shop perk is at its top rank
      d.rp = 100000
      local ok, why = T:BuyHallLegacy("prosperity")
      ck(not ok and why and why:find("top rank", 1, true), "Legacy perks closed at first: " .. tostring(why))
      ck(d.rp == 100000, "nothing spent while closed")
      local shop = 0
      for _, p in ipairs(T.RENOWN_PERKS) do if not p.side then d.perks[p.key] = #p.costs; for _, c in ipairs(p.costs) do shop = shop + c end end end
      ck(shop == 1850, "the Renown shop is 1,850 points in all: " .. shop)
      ck(T:HallLegacyOpen(), "open once the shop is full")
      -- costs: about 100 x 1.12^rank, rounded to 5
      ck(T.HallLegacyCostAt(0) == 100 and T.HallLegacyCostAt(1) == 110 and T.HallLegacyCostAt(10) == 310, "cost curve " .. T.HallLegacyCostAt(1) .. " " .. T.HallLegacyCostAt(10))
      ck(T:BuyHallLegacy("prosperity") and d.rp == 99900 and T:HallLegacyRank("prosperity") == 1, "Prosperity rank 1 for 100")
      ck(T:HallLegacyCost("prosperity") == 110, "the next rank costs a little more")

      -- Prosperity: +1% Trade Gold a rank (not on plain sales), on top of Renown
      s.renown = 0
      local l0 = s.lifetime
      T:EarnGold(1000)
      ck(math.abs(s.lifetime - l0 - 1010) < 1e-6, "Prosperity 1: 1,000 Trade Gold pays 1,010: " .. (s.lifetime - l0))
      l0 = s.lifetime
      T:EarnGold(1000, true)
      ck(math.abs(s.lifetime - l0 - 1000) < 1e-6, "a plain sale pays no Prosperity")
      s.renown = 10
      l0 = s.lifetime
      T:EarnGold(1000)
      ck(math.abs(s.lifetime - l0 - 1000 * 1.2 * 1.01) < 1e-6, "on top of Renown: " .. (s.lifetime - l0))
      s.renown = 0

      -- Deep Veins: +1% goods a rank
      local f = T:MainProf()
      s.ops[f][1].n = math.max(1, s.ops[f][1].n or 0)
      local g0 = T:OpMatsPerCycle(f, 1)
      ck(T:BuyHallLegacy("veins"), "Deep Veins")
      ck(math.abs(T:OpMatsPerCycle(f, 1) / g0 - 1.01) < 1e-9, "Deep Veins 1: goods x1.01")

      -- Lucky Paw: likelier rare finds with diminishing returns, never +50%
      local rc0 = T:RareFindChance(f, 2)
      ck(T:BuyHallLegacy("luckypaw"), "Lucky Paw")
      ck(rc0 > 0 and math.abs(T:RareFindChance(f, 2) / rc0 - 1.015) < 1e-9, "Lucky Paw 1: +1.5%")
      ck(T:HallLuckBonus(10) - T:HallLuckBonus(9) < T:HallLuckBonus(1) - T:HallLuckBonus(0), "each rank adds less")
      ck(T:HallLuckBonus(5000) <= 0.5, "never more than +50%")

      -- Swift Orders: 2% sooner a rank, never faster than 10 minutes; then it can't be bought
      ck(T:OrderRefill(0) == T.ORDER_REFILL and T:OrderRefill() == T.ORDER_REFILL, "15 minutes with no ranks")
      ck(T:BuyHallLegacy("swift") and T:OrderRefill() == math.floor(T.ORDER_REFILL * 0.98 + 0.5), "Swift Orders 1")
      ck(T:OrderRefill(T.HALL_SWIFT_MAX) == 600 and T:OrderRefill(T.HALL_SWIFT_MAX - 1) > 600, "the 10-minute floor: " .. T.HALL_SWIFT_MAX)
      s.hall.legacy.swift = T.HALL_SWIFT_MAX
      ok, why = T:BuyHallLegacy("swift")
      ck(not ok and T:HallLegacyCost("swift") == nil and why and why:find("as fast", 1, true), "no more Swift Orders at the floor")
      -- a filled order waits that long for the next one
      local craft = T:CraftProf()
      local orders = T:WorkOrders(craft)
      ck(#orders > 0, "the guild has orders"); if #orders > 0 then
        local o = orders[1]
        o.kind, o.key, o.n, o.got = "mat", "linen", 1, 0
        s.mats.linen = (s.mats.linen or 0) + 5
        local t0 = time()
        T:FillOrder(o.id, craft)
        local at = (d.orderAt or {})[craft] or 0
        ck(at >= t0 + 600 and at <= t0 + 601, "a filled order: the next in 10 minutes: " .. (at - t0))
      end
      -- every Legacy rank goes up forever: rank 40 Prosperity is +40%
      s.hall.legacy.prosperity = 40
      ck(math.abs(T:HallGoldMult() - 1.40) < 1e-9 and T:HallLegacyCost("prosperity") > 5000, "rank 40: +40% for " .. T:HallLegacyCost("prosperity"))
      s.hall.legacy.prosperity, s.hall.legacy.veins, s.hall.legacy.luckypaw, s.hall.legacy.swift = 0, 0, 0, 0

      -- not enough points: a clear line, nothing spent
      d.rp = 10
      ok, why = T:BuyHallCrest()
      ck(not ok and why and why:find("500", 1, true) and d.rp == 10, "the crest needs 500 points: " .. tostring(why))

      -- the Tycoon's Crest: 12 ranks, each its own effect, worn straight away
      local total = 0
      for _, c in ipairs(T.HALL_CREST_COSTS) do total = total + c end
      d.rp = total
      local owned = T:Owned()
      for rank = 1, 12 do
        ck(T:BuyHallCrest(), "crest rank " .. rank)
        local id = T.HallCrestId(rank)
        ck(owned[id], "owns " .. id)
        ck(T:GetLoadout().effect == id, "wears rank " .. rank .. ": " .. tostring(T:GetLoadout().effect))
        local it = T.ITEMS[id]
        ck(it.slot == "effect" and it.source == "renown" and T.ITEM_ANIM[id], id .. " is an effect with its own layers")
        ck(#T.ITEM_ANIM[id] <= 6, id .. ": at most 6 layers")
        for _, L in ipairs(T.ITEM_ANIM[id]) do ck((L.n or 0) <= 8, id .. ": at most 8 particles a layer") end
      end
      ck(d.rp == 0 and total == 68700, "the 12 ranks cost 68,700 in all: " .. total)
      ck(T.ITEMS[T.HallCrestId(12)].rainbow and not T.ITEMS[T.HallCrestId(11)].rainbow, "rank 12 is the rainbow crest")
      ck(#T.ITEM_ANIM[T.HallCrestId(12)] > #T.ITEM_ANIM[T.HallCrestId(2)], "grander with every rank")
      ok, why = T:BuyHallCrest()
      ck(not ok and why and why:find("top rank", 1, true), "no rank 13")
      -- Hall data lost (an old character's trade won a merge) while the crests stay owned:
      -- buying a rank again pays no duplicate salvage
      s.hall.crest = 8
      d.rp = T.HALL_CREST_COSTS[9]
      local coinsC, chatC = db.coins, #_chat
      ck(T:BuyHallCrest() and T:HallCrestRank() == 9, "rank 9 again")
      ck(db.coins == coinsC and not chatHas("salvaged", chatC + 1), "no duplicate salvage: " .. (db.coins - coinsC))
      s.hall.crest = 12
      ck(T.ITEMS[T.HallCrestId(1)].source ~= "loot", "never in chests or the Daily Wares")

      -- Golden Paws and the Gilded Tool: once each, cosmetic only
      d.rp = 8000
      ck(T:BuyHallPaws() and owned.tap_goldenpaws and d.rp == 5000, "Golden Paws 3,000")
      ck(not T:BuyHallPaws() and d.rp == 5000, "once")
      local name0 = T:ToolName(f)
      ck(T:BuyHallTool() and d.rp == 0 and T:HallToolOn(), "the Gilded Tool 5,000")
      ck(T:ToolName(f) == "Gilded " .. name0, "the tool's name: " .. T:ToolName(f))
      local tex = CreateFrame("Frame"):CreateTexture()
      function tex:SetDesaturated(v) self.desaturated = v end
      function tex:SetVertexColor(r, g, b) self.vc = { r, g, b } end
      T:HallToolLook(tex)
      ck(tex.desaturated and tex.vc and tex.vc[3] < 0.5, "a usable tool looks gold")
      T:HallToolLook(tex, true)
      ck(tex.desaturated and tex.vc and tex.vc[3] == 1, "a locked spot's tool stays grey, no gold")
      T:HallToolLook(tex)
      ck(tex.vc[3] == 1, "and keeps its locked look")
      T:HallToolLook(tex, false)
      ck(tex.desaturated and tex.vc[3] < 0.5, "gold again once it opens")
      T:SetHallTool(false)
      ck(not tex.desaturated and tex.vc[3] == 1, "the plain icon with the tool off")
      ck(not T:HallToolOn() and T:ToolName(f) == name0, "turned off")
      T:SetHallTool(true)
      ck(T:HallToolOn(), "and on")

      -- Compendium: how each Hall cosmetic is found
      local how = table.concat(T:HowToGet(T.ITEMS[T.HallCrestId(3)]), " | ")
      ck(how:find("Hall of Renown", 1, true) and how:find(T.Commas(1000) .. " Renown points", 1, true), "the crest's source: " .. how)
      how = table.concat(T:HowToGet(T.ITEMS.skin_tycoon), " | ")
      ck(how:find(T.Commas(10000) .. " Renown", 1, true), "the skin's source: " .. how)

      -- milestones: the cat's highest Renown, each once, titles, a skin, a companion and class achievements
      local coins0 = db.coins
      local chat0 = #_chat
      s.renownEver = 1000; s.renown = 1000
      T:CheckAchievements()
      ck(db.titles and db.titles.Tradesman, "1,000 Renown: the title Tradesman")
      ck(T:ClassAchEarned(me, "c_renown1"), "and the class achievement")
      ck(T.CLASS_ACH_BY_ID.c_renown1.coins == 20 and db.coins - coins0 >= 20, "which pays 20 TapCoins")
      ck(chatHas("Hall of Renown", chat0 + 1), "told in chat")
      ck(not (db.titles["Master Trader"] or owned.skin_tycoon), "nothing early")
      T:CheckAchievements()
      local n = 0
      for i = chat0 + 1, #_chat do if _chat[i]:find("reached |cffffd100" .. T.Commas(1000) .. " Renown", 1, true) then n = n + 1 end end
      ck(n == 1, "told once: " .. n)
      -- selling the business up to 20,000+ Renown hands out the rest at once
      s.lifetime = 4.1e16; s.runEarned = 4.1e16
      ck(T:PrestigeTrade(), "sold")
      ck(s.renownEver >= 20000, "Renown " .. s.renownEver)
      ck(db.titles["Master Trader"] and db.titles["Merchant Baron"], "Master Trader and Merchant Baron")
      ck(T:Owned(me).skin_tycoon, "the Gilded Tycoon Cat for this cat")
      ck(T:CompanionOwned("skyledger"), "the Skyborne Ledger Cat for the account")
      T:CheckAchievements()
      for _, id in ipairs({ "c_renown2", "c_renown3", "c_renown4", "c_renown5" }) do ck(T:ClassAchEarned(me, id), id) end
      local desc = T:ClassAchDesc(T.CLASS_ACH_BY_ID.c_renown4, me)
      ck(desc:find(T.Commas(10000), 1, true) and desc:find("Gilded Tycoon Cat", 1, true), "the achievement says what it gives: " .. desc)
      -- the companion can't be bought, says how it's earned
      local c = T.COMPANION_BY_KEY.skyledger
      ck(c.display == 144908 and c.price == 0 and T.MODEL_BOUNDS[144908], "a real Skyborne cat model with its size")
      T:CompanionState().owned.skyledger = nil
      ok, why = T:BuyCompanion("skyledger")
      ck(not ok and why and why:find("20,000 Renown", 1, true), "not for sale: " .. tostring(why))
      T:CompanionState().owned.skyledger = time()
      -- the skin's pattern is drawn
      ck(T.VEC["cat:pat_ledger_body"] and T.VEC["cat:pat_ledger_body2"] and T.VEC["cat:pat_ledger_head2"], "the ledger pattern's textures")
      local sk = T.ITEMS.skin_tycoon
      ck(sk.slot == "skin" and sk.overlay[1] == "pat_ledger" and sk.get.kind == "renown" and T.ITEM_ANIM.skin_tycoon, "the skin row")

      -- another cat that already passed a milestone gets it quietly at login, into its own collection
      local other = me == "MAGE" and "WARRIOR" or "MAGE"
      local os_ = T:ProfState(other)
      os_.renownEver = 12000
      chat0 = #_chat
      local got = T:HallCheckAll(true)
      ck(got == 4, "four milestones for the other cat: " .. got)
      ck(T:Owned(other).skin_tycoon, "its skin goes to that cat")
      ck(not chatHas("Hall of Renown: your", chat0 + 1), "quiet at login")
      ck(T:HallCheckAll(true) == 0, "never twice")
      -- titles and the companion are credited quietly too (the login prints one summary line)
      local third = (me ~= "ROGUE" and other ~= "ROGUE") and "ROGUE" or "PRIEST"
      T:ProfState(third).renownEver = 21000
      db.titles.Tradesman, db.titles["Master Trader"], db.titles["Merchant Baron"] = nil, nil, nil
      T:CompanionState().owned.skyledger = nil
      chat0 = #_chat
      ck(T:HallCheckAll(true) == 5, "five milestones for a third cat")
      ck(db.titles["Merchant Baron"] and T:CompanionOwned("skyledger"), "titles and the companion credited")
      ck(#_chat == chat0, "nothing in chat: " .. tostring(_chat[chat0 + 1]))

      -- leaderboard: the best Renown of any cat travels in the Tycoon numbers (x.y[2], the optional last L2 field)
      local x = T:LeaderboardOwnExtra()
      local rn = x.y and x.y[2]
      ck(rn == math.max(s.renownEver, 21000), "own extra: best Renown " .. tostring(rn))
      ck(T.LeaderboardValidExtra(x), "a valid extra")
      local e = { n = "Alpha-Forever", xts = 1700000000, x = x }
      local txt = T.LeaderboardExtraText(e)
      local _, _, px = T.LeaderboardParseExtra(txt)
      ck(px and px.y and px.y[2] == rn, "and reads back: " .. tostring(txt))
      local old = txt:gsub(";[%d%.]+$", "")
      _, _, px = T.LeaderboardParseExtra(old)
      ck(px and px.y == nil, "an older client's L2 has none")
      _, _, px = T.LeaderboardParseExtra(old .. ";and more;5")
      ck(px and px.y == nil, "a later field that isn't ours is skipped")
      local big = T.LeaderboardExtraText({ n = string.rep("A", 40) .. "-" .. string.rep("B", 39), xts = 99999999999,
        x = { lv = { 200, 200, 200, 200, 200, 200, 200, 200, 200 }, g = 9.9e99, sk = { 999, 999, 999, 999, 999, 999, 999 }, y = { 9999, 999999999, 999999999, 99, 999 } } })
      ck(big and #big <= 250, "the longest L2 still fits (the Tycoon numbers left out when they wouldn't)")
      -- the Renown board ranks by it
      local list = T:LeaderboardSection("prof", "renown")
      local me
      for _, r in ipairs(list) do if r.self then me = r end end
      ck(not T.LeaderboardOptedIn() or (me and me.val == rn), "the Renown board shows our best Renown")
      local boards = {}
      for _, pb in ipairs(T.LB_PROF_BOARDS) do boards[pb[1]] = pb end
      ck(boards.renown and boards.renown[5], "a Renown board with its own tooltip")

      return table.concat(fails, "; ")
    ''')
    if r:
        raise AssertionError("hall of renown: " + r)

    # the window: from the Renown view of the Professions page, every button works
    lua = load_addon()
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local page = CreateFrame("Frame")
      local first = #_frames + 1
      local pw = { profSel = T:MainProf(), profView = "renown", Refresh = function() end }
      local refreshPage = T.UI.Builders.professions(page, pw)
      refreshPage()
      local btn
      for i = first, #_frames do local f = _frames[i]; if f.text == "Hall of Renown" and f.scripts and f.scripts.OnClick then btn = f end end
      ck(btn, "the Hall of Renown button on the Renown view")
      if btn then btn.scripts.OnClick(btn) end
      local w = T.hallWin
      ck(w and w:IsShown(), "it opens the Hall")
      if w then
        local d = T.DepthState(T)
        d.rp = 50000
        for _, p in ipairs(T.RENOWN_PERKS) do d.perks[p.key] = #p.costs end
        w:Refresh()
        ck(w.sub.text and w.sub.text:find(T.Commas(50000) .. " Renown points", 1, true), "the points: " .. tostring(w.sub.text))
        w.legacy[1].onClick()
        ck(T:HallLegacyRank(w.legacy[1].perk.key) == 1, "buy a Legacy rank from the window")
        w.crest.onClick(); w.paws.onClick(); w.tool.onClick()
        ck(T:HallCrestRank() == 1 and T:HallOwnsPaws() and T:HallOwnsTool(), "crest, paws and tool from the window")
        w.tool.onClick()
        ck(not T:HallToolOn(), "the tool's button turns the look off")
        -- every tooltip
        for _, c in ipairs({ w.legacy[1], w.legacy[4], w.crest, w.paws, w.tool }) do
          if c.hover.scripts.OnEnter then c.hover.scripts.OnEnter(c.hover) end
        end
        for _, c in ipairs(w.miles) do if c.scripts.OnEnter then c.scripts.OnEnter(c) end end
        ck(w.miles[1].state.text and w.miles[1].state.text:find("to go", 1, true), "milestones show how far: " .. tostring(w.miles[1].state.text))
        T:ToggleHall()
        ck(not w:IsShown(), "and closes")
      end
      return table.concat(fails, "; ")
    ''')
    if r:
        raise AssertionError("hall of renown window: " + r)
    print("hall of renown section (Legacy perks open after the 1,850-point shop, Prosperity/Deep Veins/Lucky Paw/Swift Orders with their caps, 12-rank crest 68,700 points, Golden Paws, Gilded Tool, milestones once each with titles, skin, companion and class achievements, quiet login credit, leaderboard Renown field, the window): all checks passed")
