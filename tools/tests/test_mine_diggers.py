# 1.9.1 the mine redesign, M4 (notes/1.9.1/mine_redesign.md): Trade Gold costs and the hired diggers.
#   - Trade Gold costs: the camp's buildings and levels and the pick upgrades take Trade Gold sized in seconds of the paying
#     cat's income (MN.GOLD_SECS, MN.WhetGoldSecs, TCF:MineIncomeNow with Renown); picks, stars and decor none; the Clay
#     Furnace none; paid when the last goods are in, by the cat that finishes it; short of it, the goods stay handed in and
#     nothing is lost; the camp card, Gilly's upgrade rows and the NEXT card show it, red when the cat is short
#   - the diggers' rules: hired at Gilly's once the Clay Furnace stands; what they dig (each layer's mix, the Deeps too), at a
#     quarter of the pick's power, how fast (the swings and the trip to the cart), their cart's hours, the upgrades and their
#     costs, Deeper never past the deepest layer reached, the layer the player picks, Take the haul into the Bag, the tally,
#     a clock that goes back, 24 hours at most, one cartload a day however often the haul is taken (and the test New day),
#     the selling ceiling (what a minute of their haul sells for, and with the cat's own worst minute under by-hand gathering)
#   - away: their work at login goes on the welcome back card (WelcomeBack.lua, the "minediggers" row), a notice only
#     when the window is open; nothing when no time passed
#   - the save: junk repaired, a 1.9.0 save loads clean (no diggers, everything kept, the Mason's Bench finished with its gold)
#   - on screen: the cart by Gilly's stall (the heap while it holds goods), its readout and click; her Your diggers page
#     (crew, rate, cart, Take the haul, the layer, the four upgrades with their Trade Gold, the tally), before the Clay Furnace
#     a line that says when; every line fits; the boosts; plain player text
import os, re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")


def check(seed, load_addon):
    from PIL import Image
    camp = Image.open(os.path.join(ROOT, "Art", "mine", "camp_build.tga")).convert("RGBA")
    for i, name in ((28, "digcart"), (29, "dighaul")):
        cell = camp.crop(((i % 4) * 128, (i // 4) * 128, (i % 4) * 128 + 128, (i // 4) * 128 + 128))
        bb = cell.getbbox()
        assert bb and cell.split()[3].getextrema()[1] > 200, "camp_build.tga's %s cell is drawn" % name
        assert bb[1] >= 2 and bb[0] >= 1 and bb[2] <= 127, "the %s cell keeps inside its cell: %r" % (name, bb)
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local MN, U = T.MINE, T.UI.MINE
      local D = MN.DIG
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local _out = {}
      local function say(kind, t) if t and t ~= "" then _out[#_out + 1] = kind .. "\t" .. t end end
      T.db.ui.testMode = true
      T:SetClass("MAGE")
      T.db.mine = MN.SaveDefaults(SEEDVAL)
      T:MineForget()
      local sv = T:MineState()
      local m = T:Miner()
      local function st() return T:ProfState() end
      local function mats() return st().mats end
      local function clear() for k in pairs(mats()) do if MN.MAT[k] or MN.DeepOf(k) then mats()[k] = nil end end end
      local now = 1800000000
      T.ProfNow = function() return now end
      local printed = {}
      local print0 = T.Print
      T.Print = function(self, msg, ...) printed[#printed + 1] = tostring(msg); return print0(self, msg, ...) end
      clear()

      ------------------------------------------------ 1. Trade Gold costs: sized in seconds of the cat's income
      local inc = T:MineIncomeNow()
      ck(inc >= MN.SELL_FLOOR and math.abs(inc - T:MineSellIncome() * T:MineSellMult()) < 1e-9, "income now: the spots' with Renown: " .. inc)
      st().renown = 50
      ck(math.abs(T:MineIncomeNow() - 2 * T:MineSellIncome()) < 1e-9, "Renown 50 doubles it: " .. T:MineIncomeNow())
      st().renown = 0
      ck(MN.ProjectGoldSecs(sv, MN.PROJECTS["b:smelter:1"]) == 0, "the Clay Furnace takes no Trade Gold")
      for pk, secs in pairs(MN.GOLD_SECS) do
        local def = MN.PROJECTS[pk]
        ck(def and (def.kind == "build" or def.kind == "upgrade"), "a gold cost on a build or upgrade: " .. pk)
        ck(secs > 0 and secs <= 7200, "between a second and two hours of income: " .. pk)
        local g = T:MineProjectGold(sv, def)
        ck(g == math.ceil(secs * T:MineIncomeNow()), "its Trade Gold is its seconds times the income: " .. pk)
      end
      for _, b in ipairs(MN.CAMP) do
        for lvl, lv in ipairs(b.levels) do
          if lv.pkey and lv.pkey ~= "b:smelter:1" then ck((MN.GOLD_SECS[lv.pkey] or 0) > 0, "every other build takes Trade Gold: " .. lv.pkey) end
        end
      end
      for _, u in ipairs(MN.UPGRADES) do
        for rank = 1, u.ranks do ck(MN.ProjectGoldSecs(sv, MN.PROJECTS[u.pkeys[rank]]) > 0, "every upgrade rank takes Trade Gold: " .. u.pkeys[rank]) end
      end
      ck(MN.ProjectGoldSecs(sv, MN.PROJECTS["p:2"]) == 0 and MN.ProjectGoldSecs(sv, MN.PROJECTS["p:12"]) == 0, "picks take goods only")
      ck(MN.ProjectGoldSecs(sv, MN.PROJECTS["d:lamp_post"]) == 0, "decor takes goods only")
      ck(MN.WhetGoldSecs(1, 1) == 20 and MN.WhetGoldSecs(6, 5) > MN.WhetGoldSecs(6, 1) and MN.WhetGoldSecs(40, 5) == MN.WHET_GOLD_MAX,
        "the Whetstone's grows with the pick and the rank, two hours at most: " .. MN.WhetGoldSecs(6, 5))
      ck(MN.DurText(45) == "45 seconds" and MN.DurText(600) == "10 minutes" and MN.DurText(3600) == "1 hour" and MN.DurText(9000) == "2.5 hours",
        "durations said plainly: " .. MN.DurText(3600))

      ------------------------------------------------ 2. paid with the last goods; short of it, the goods stay handed in
      sv.camp.smelter = 1
      local K = MN.PROJECTS["b:kiln:1"]
      local kg = T:MineProjectGold(sv, K)
      st().gold = kg - 1
      mats().mn_clay, mats().mn_rough = 80, 40
      local h, done, why = T:MineHandIn("b:kiln:1")
      ck(h == 120 and not done and why == "gold" and MN.Paid(sv, "b:kiln:1", "mn_clay") == 80 and st().gold == kg - 1 and MN.CampLevel(sv, "kiln") == 0,
        "short of Trade Gold: the goods handed in, nothing paid, not built: " .. tostring(why))
      ck(T:MineGoldWhy(sv, K):find("Everything is in but the Trade Gold", 1, true), "it says what is missing: " .. T:MineGoldWhy(sv, K))
      say("status", T:MineGoldWhy(sv, K))
      -- (M8) a cat whose spots earn nothing yet (a new cat that has only dug) hears where Trade Gold comes from, not "about 2
      -- minutes of this cat's income" (its costs are priced at the floor); a cat with income hears how long
      local gi0 = T.GatherIncome
      T.GatherIncome = function() return 0 end
      local w0 = T:MineGoldWhy(sv, K)
      ck(not T:MineEarnsGold() and w0:find(MN.GOLD_FROM_SHORT, 1, true) and not w0:find("income", 1, true)
        and T:MineGoldSource(600) == "from your professions' gathering spots", "a cat with no income: where the gold comes from: " .. w0)
      say("status", w0)
      -- (M8 review) one first spot earns 0.2 a second: under the floor (2) its costs are still priced at the floor, so it
      -- hears where the gold comes from too; at the floor it hears how long
      T.GatherIncome = function() return 0.2 end
      local w1 = T:MineGoldWhy(sv, K)
      ck(not T:MineEarnsGold() and w1 == w0 and T:MineGoldSource(600) == "from your professions' gathering spots",
        "a cat with one first spot (0.2 a second): where the gold comes from: " .. w1)
      -- and Gilly's sell tooltip says no seconds of its income then (it is paid at the floor)
      local tip = {}
      local fake = { AddLine = function(_, t) tip[#tip + 1] = tostring(t) end, AddDoubleLine = function(_, a, b) tip[#tip + 1] = tostring(a) .. " " .. tostring(b) end }
      T.UI.MINE.GillyRowTip(fake, { key = "mn_copper" })
      local tipS = table.concat(tip, "|")
      ck(not tipS:find("of this cat's income", 1, true) and tipS:find("gathering spots earn more", 1, true), "Gilly's sell tooltip under the floor: " .. tipS)
      T.GatherIncome = function() return MN.SELL_FLOOR end
      ck(T:MineEarnsGold(), "a cat whose spots earn the floor: how long")
      tip = {}
      T.UI.MINE.GillyRowTip(fake, { key = "mn_copper" })
      tipS = table.concat(tip, "|")
      ck(tipS:find("seconds of this cat's income", 1, true), "Gilly's sell tooltip at the floor: " .. tipS)
      T.GatherIncome = function() return 5 end
      ck(T:MineEarnsGold() and T:MineGoldWhy(sv, K):find("of this cat's income", 1, true)
        and T:MineGoldSource(600) == "about 10 minutes of this cat's income", "a cat with income: how long: " .. T:MineGoldWhy(sv, K))
      T.GatherIncome = gi0
      -- another cat finishes it with its own Trade Gold
      T:SetClass("WARRIOR")
      st().gold = kg + 500
      local h2, done2 = T:MineHandIn("b:kiln:1")
      ck(done2 and h2 == 0 and MN.CampLevel(sv, "kiln") == 1 and math.abs(st().gold - 500) < 1e-6 and (sv.stats.goldPaid or 0) >= kg,
        "the Warrior pays and it is built: " .. tostring(st().gold))
      T:SetClass("MAGE")
      ck(st().gold == kg - 1, "the Mage's Trade Gold untouched")
      -- an upgrade the same way, through Smelt and make
      clear()
      mats().mn_copper, mats().mn_tin = 60, 60
      st().gold = 0
      local _, _, d4, w4 = T:MineSmeltAndMake(MN.UPGRADE_BY_KEY.haft.pkeys[1])
      ck(not d4 and w4 == "gold" and sv.up.haft == 0 and MN.Paid(sv, MN.UPGRADE_BY_KEY.haft.pkeys[1], "mn_bar_bronze") == 120, "the Strong Haft waits for its Trade Gold")
      st().gold = 1e9
      local _, _, d5 = T:MineSmeltAndMake(MN.UPGRADE_BY_KEY.haft.pkeys[1])
      ck(d5 and sv.up.haft == 1, "and is made once it is paid")
      sv.up.haft = 0

      ------------------------------------------------ 3. the diggers: closed until the Clay Furnace
      T.db.mine = MN.SaveDefaults(SEEDVAL)
      T:MineForget()
      sv = T:MineState()
      m = T:Miner()
      clear()
      st().gold = 1e9
      ck(not MN.DigOpen(sv) and select(3, T:MineDigCost("hire", sv)) == "closed" and not T:MineDigBuy("hire") and sv.dig == nil,
        "no diggers before the Clay Furnace, and no save table for them")
      sv.camp.smelter = 1
      ck(MN.DigOpen(sv), "open with the Clay Furnace")
      local g1, s1 = T:MineDigCost("hire", sv)
      ck(s1 == D.HIRE_SECS and g1 == math.ceil(D.HIRE_SECS * T:MineIncomeNow()), "the first digger's cost in seconds of income: " .. g1)
      -- (M8 review) the numbers tools/mine_sim.py tuned the pace with (notes/1.9.1/mine_redesign.md, M8: the 1 to 4 hour cart
      -- and Faster to 1.5 had the 40-minutes-a-day player's Magmaforged Pick 54% sooner): a change here needs a new sim run
      local function same(a, b) if #a ~= #b then return false end for i = 1, #a do if a[i] ~= b[i] then return false end end return true end
      ck(same(D.CART_HOURS, { 0.5, 1, 1.5, 2 }) and same(D.SPEED, { 1, 1.1, 1.2, 1.3 }) and D.CARRY == 90 and D.SWING == 2.5
        and D.SHARE == 0.25 and D.MAX == 8 and D.HIRE_SECS == 900 and D.HIRE_GROW == 2 and same(D.SPEED_SECS, { 7200, 28800, 86400 })
        and same(D.CART_SECS, { 3600, 21600, 64800 }) and D.DEEP_SECS == 900 and D.DEEP_GROW == 1.5 and D.DEEP_SECS_MAX == 43200,
        "the diggers' numbers are the ones the sim measured (a change needs a new tools/mine_sim.py run)")
      ck(MN.DigUpgradeSecs("hire", 8) == D.HIRE_SECS * D.HIRE_GROW ^ 7 and MN.DigUpgradeSecs("deep", 40) == D.DEEP_SECS_MAX, "the costs grow, Deeper's stops growing")
      local gold0 = st().gold
      ck(T:MineDigBuy("hire") and sv.dig.n == 1 and math.abs(gold0 - g1 - st().gold) < 1e-6 and sv.dig.last == now, "a digger hired, paid for")
      st().gold = 0
      local okP, whyP = T:MineDigBuy("hire")
      ck(not okP and whyP == "gold" and sv.dig.n == 1, "no Trade Gold, no second digger")
      st().gold = 1e9

      ------------------------------------------------ 4. where and how fast
      ck(MN.DigMaxLayer(sv) == 1 and MN.DigLayer(sv) == 1, "only the Topsoil while the account has reached nothing deeper")
      sv.reached[2], sv.reached[3], sv.reached[4] = true, true, true
      ck(MN.DigMaxLayer(sv) == D.BASE_LAYER and MN.DigLayer(sv) == 2, "down to the Copper Seams to start")
      local gd, _, wd = T:MineDigCost("deep", sv)
      ck(wd == nil and T:MineDigBuy("deep") and MN.DigMaxLayer(sv) == 3, "Deeper: the Deadmines")
      T:MineDigBuy("deep")
      local _, _, wd2 = T:MineDigCost("deep", sv)
      ck(MN.DigMaxLayer(sv) == 4 and wd2 == "deep" and not T:MineDigBuy("deep"), "never deeper than the account has been: " .. tostring(wd2))
      ck(T:MineDigSetLayer(2) and MN.DigLayer(sv) == 2 and not T:MineDigSetLayer(5) and not T:MineDigSetLayer(0) and T:MineDigSetLayer(4) and sv.dig.layer == nil,
        "a layer the player picks, the deepest is the default again")
      -- a block's time: the swings at a quarter of the pick's power, then the trip to the cart
      local y = MN.DigYield(2)
      local p = MN.DigPower(sv)
      ck(math.abs(p - D.SHARE * MN.Power(1, 0)) < 1e-9, "a quarter of the pick's power")
      local hits = (1 - y.oreShare) * MN.Hits(y.rockH, p) + y.oreShare * MN.Hits(y.oreH, p)
      ck(math.abs(MN.DigBlockSecs(sv, 2) - (D.CARRY + hits * D.SWING)) < 1e-9, "a block's seconds: " .. MN.DigBlockSecs(sv, 2))
      local per = 0
      for _, gd2 in ipairs(y.list) do per = per + gd2[2] end
      ck(per > 1 and per < 1.5 and y.list[1] and MN.MAT[y.list[1][1]], "a Copper Seams block gives about one good: " .. per)
      local function has(L, key) for _, gd2 in ipairs(MN.DigYield(L).list) do if gd2[1] == key and gd2[2] > 0 then return gd2[2] end end end
      ck(has(2, "mn_copper") and has(2, "mn_sand") and has(2, "mn_rough") and has(4, "mn_iron") and has(4, "mn_heavy") and has(4, "mn_coal"),
        "each layer's own goods: Copper and Rough Stone up top, Iron and Heavy Stone in the Silver Stream")
      ck(has(12, MN.DeepMatKey(3, "ore")) and has(12, MN.DeepMatKey(3, "stone")) and has(12, "mn_coal"), "a Deep's own goods")
      -- the work, by the clock
      sv.dig.layer = 2
      local rate = MN.DigRate(sv)
      now = now + 600
      local b1, g2 = MN.DigAdvance(sv, now)
      ck(math.abs(b1 - 600 * rate) < 1e-6 and g2 > 0 and math.abs(sv.dig.load - 600) < 1e-6, "ten minutes of work: " .. b1 .. " blocks, " .. g2 .. " goods")
      local n0 = MN.DigHaulCount(sv)
      ck(n0 == g2 and sv.dig.goods == g2, "the goods are in the cart and the tally")
      -- the cart fills, then they wait
      now = now + 10 * 3600
      MN.DigAdvance(sv, now)
      ck(MN.DigCartFull(sv) and math.abs(sv.dig.load - MN.DigCartSecs(sv)) < 1e-6, "a full cart after its hour")
      local b3 = MN.DigAdvance(sv, now + 3600)
      now = now + 3600
      ck(b3 == 0, "nothing while it is full")
      -- the clock goes back: nothing until it passes the time counted
      local last = sv.dig.last
      ck(MN.DigAdvance(sv, now - 5000) == 0 and sv.dig.last == last, "a clock that went back counts nothing")
      -- Take the haul
      local haul = {}
      for k, v in pairs(sv.dig.haul) do haul[k] = v end
      local took = T:MineDigTake()
      local okT = took > 0 and sv.dig.load == 0 and MN.DigHaulCount(sv) == 0 and sv.dig.taken == took
      for k, v in pairs(haul) do if (mats()[k] or 0) ~= v then okT = false end end
      ck(okT, "Take the haul: everything into the Bag, an empty cart: " .. took)
      -- (M4 review) one cartload a day: an empty cart does not give them another hour today
      local dl, rest = MN.DigDayLeft(sv, now)
      ck(dl == 0 and rest > 0 and rest < D.DAY, "today's cartload is dug: " .. dl .. ", " .. rest)
      now = now + 3600
      ck(MN.DigAdvance(sv, now) == 0 and sv.dig.load == 0, "an empty cart, but they rest until their next day")
      now = sv.dig.dayT + D.DAY + 600
      local b4 = MN.DigAdvance(sv, now)
      ck(b4 > 0 and math.abs(sv.dig.load - 600) < 1e-6 and math.abs(sv.dig.dayW - 600) < 1e-6, "a new day, a new cartload: " .. b4)
      sv.dig.cart = 2
      T:MineDigTake()
      now = now + 1800; MN.DigAdvance(sv, now); T:MineDigTake()
      now = now + 6 * 3600; MN.DigAdvance(sv, now)
      ck(math.abs(sv.dig.dayW - MN.DigCartSecs(sv)) < 1e-6 and math.abs(sv.dig.load - (MN.DigCartSecs(sv) - 2400)) < 1e-6,
        "taking the haul often still makes one cartload a day: " .. sv.dig.load)
      -- a stretch away that runs into the next day: the rest of today's cartload, then the next day's (one cart at most)
      T:MineDigTake()
      local dayEnd = sv.dig.dayT + D.DAY
      now = dayEnd + 1800
      MN.DigAdvance(sv, now)
      ck(math.abs(sv.dig.dayT - dayEnd) < 1e-6 and math.abs(sv.dig.dayW - 1800) < 1e-6 and math.abs(sv.dig.load - 1800) < 1e-6,
        "past the end of their day a new one begins: " .. sv.dig.dayW)
      -- the test New day: a fresh cartload now
      T.TEST_DAY_RESETS.minediggers(T)
      ck(sv.dig.dayT == nil and sv.dig.dayW == 0 and math.abs(sv.dig.load - 1800) < 1e-6, "New day: their day starts again, the cart kept")
      T:MineDigTake()
      -- at most a day at once
      sv.dig.cart = #D.CART_HOURS - 1
      now = now + 3 * 24 * 3600
      MN.DigAdvance(sv, now)
      ck(sv.dig.load <= D.AWAY_MAX and sv.dig.load == MN.DigCartSecs(sv), "a bigger cart, and never more than it holds")
      T:MineDigTake()
      -- the upgrades: Faster and the bigger cart
      local s0 = MN.DigBlockSecs(sv, 2)
      sv.dig.speed = 3
      ck(math.abs(MN.DigBlockSecs(sv, 2) * D.SPEED[4] - s0) < 1e-9, "Faster divides a block's time")
      sv.dig.speed = 0
      ck(select(3, T:MineDigCost("cart", sv)) == "max", "the cart at its biggest")

      ------------------------------------------------ 5. the selling ceiling and the pace: what a crew does at most
      -- every digger and upgrade, every layer from the Topsoil down to one under each pick's home: a minute of their haul sells
      -- for well under by-hand gathering (about 8.4 x income); smelted it is 1.25 x. (M4 review) Added to the cat's own worst
      -- minute (8.14 x: a Warrior with everything in a one-swing Deep, notes/1.9.0/mine.md), a minute stays under 8.4 x
      local d = sv.dig
      d.n, d.speed = D.MAX, #D.SPEED - 1
      local worst, wAt, most = 0, "", 0
      for _, pick in ipairs({ 1, 2, 4, 6, 7, 8, 9, 12, 16, 20, 30 }) do
        sv.up.pick, sv.up.whet = pick, 5
        local home = MN.Pick(pick).home
        for L = 1, home + 1 do
          local yy = MN.DigYield(L)
          local secs = 0
          for _, gd3 in ipairs(yy.list) do secs = secs + gd3[2] * MN.SellSecs(gd3[1], pick) end
          local bpm = 60 * MN.DigRate(sv, L)
          local x = bpm * secs * 1.25 / 60
          if x > worst then worst, wAt = x, pick .. "@" .. L end
          if bpm > most then most = bpm end
        end
      end
      ck(worst < 0.25, "a crew's minute sells for at most a quarter of income: " .. string.format("%.3f at %s", worst, wAt))
      ck(8.14 + worst < 8.4, "with the cat's own worst minute, under by-hand gathering: " .. string.format("%.3f", 8.14 + worst))
      ck(most <= 60 * D.MAX * D.SPEED[#D.SPEED] / (D.CARRY + D.SWING) + 1e-6 and most < 8, "never more than about 8 blocks a minute: " .. most)
      sv.up.pick, sv.up.whet = 1, 0
      d.n, d.speed = 1, 0

      ------------------------------------------------ 6. away: on the welcome back card at login (1.9.1 merge)
      for i = #printed, 1, -1 do printed[i] = nil end
      local winWas = T.window and T.window:IsShown()
      if T.window then T.window:Hide() end
      T.db.away = nil
      sv.dig.layer, sv.dig.cart = 2, 0
      sv.dig.last, sv.dig.dayT, sv.dig.dayW = now - 5 * 3600, nil, 0
      local had = MN.DigHaulCount(sv)
      T:ProfessionsTick(true)
      local hauled = MN.DigHaulCount(sv) - had
      local row = T.db.away and T.db.away.rows and T.db.away.rows.minediggers
      local text = row and T.AwayRowText(row)
      ck(row and row.title == "Your diggers" and row.open == "mine" and row.icon == "Trade_Mining", "the card's row: its title, icon and button")
      ck(text and text:find("^Your diggers brought up [%d,]+ ") and text:find("They dug [%d,]+ blocks in the Copper Seams, and their cart is full%.$")
        and T.AwayDetailLines(text) <= 3, "the card's row, three lines at most: " .. tostring(text))
      local sum = 0
      for _, p2 in ipairs(row and row.parts or {}) do sum = sum + p2.n end
      ck(hauled > 0 and sum == hauled and #(row and row.parts or {}) <= T.DIG_AWAY_PARTS + 1, "its goods add up to the haul: " .. sum .. " of " .. hauled)
      for _, p2 in ipairs(printed) do ck(not p2:lower():find("your diggers", 1, true), "nothing in chat or on screen at login: " .. p2) end
      ck(not (_shown and #_shown > 0 and tostring(_shown[#_shown]):find("diggers", 1, true)), "no notice at login")
      say("card", text)
      -- no time passed: the row stays as it was
      T:ProfessionsTick(true)
      ck(T.AwayRowText(T.db.away.rows.minediggers) == text, "nothing more when no time passed")
      -- a second stretch adds up: the blocks and the goods
      local b1 = row.digBlocks
      T:MineDigTake()
      sv.dig.last, sv.dig.dayT, sv.dig.dayW = now - 2 * 3600, nil, 0
      T:ProfessionsTick(true)
      ck(row.digBlocks > b1 and T.AwayRowText(row):find("They dug [%d,]+ blocks", 1) and #row.lines == 1, "a second login adds to the row: " .. T.AwayRowText(row))
      -- the day's cartload dug: when they dig again
      T:MineDigTake()
      sv.dig.last, sv.dig.dayT, sv.dig.dayW, sv.dig.load = now - 3600, now - 3 * 3600, MN.DigCartSecs(sv) - 600, 0
      T:ProfessionsTick(true)
      ck(T.AwayRowText(row):find("and now rest for about 21 hours%.$"), "the day's cartload on the card: " .. T.AwayRowText(row))
      say("card", T.AwayRowText(row))
      -- the window open: one notice instead
      T.db.away = nil
      T:MineDigTake()
      if not T.window then T:CreateWindow() end
      T.window:Show()
      for i = #printed, 1, -1 do printed[i] = nil end
      sv.dig.last, sv.dig.dayT, sv.dig.dayW = now - 5 * 3600, nil, 0
      T:ProfessionsTick(true)
      local line
      for _, p2 in ipairs(printed) do if p2:find("While you were away your diggers", 1, true) then line = p2 end end
      ck(line and line:find("Copper Seams", 1, true) and line:find("Their cart is full", 1, true), "the window open: one notice: " .. tostring(line))
      ck(not (T.db.away and T.db.away.rows and T.db.away.rows.minediggers), "and no row on the card")
      say("notice", line)
      for i = #printed, 1, -1 do printed[i] = nil end
      T:ProfessionsTick(true)
      for _, p2 in ipairs(printed) do ck(not p2:find("While you were away your diggers", 1, true), "no line when no time passed") end
      -- (1.9.1 review) three hours of play with the window closed: their work since it closed is on the card too
      T.window:Hide()
      T.db.away = nil
      T:MineDigTake()
      sv.dig.last, sv.dig.dayT, sv.dig.dayW, sv.dig.load = now, nil, 0, 0
      T:AwayWindowClosed()
      ck(T.awaySnap and T.awaySnap.dig and T.awaySnap.dig.blocks == sv.dig.blocks, "the window closed: the snapshot keeps their tally")
      T.db.away.from = time() - 3 * 3600
      now = now + 3 * 3600
      if T.welcome then T.welcome:Hide() end   -- (a new account's tour comes before any card)
      local shown = T:AwayWindowOpened()
      local dr
      for _, r in ipairs(T.welcomeBack and T.welcomeBack.shownRows or {}) do if r.key == "minediggers" then dr = r end end
      local dt = dr and T.AwayRowText(dr) or ""
      ck(shown and dr and dt:find("^Your diggers brought up [%d,]+ ") and dt:find("They dug [%d,]+ blocks in the Copper Seams", 1) and not dt:find("(dug)", 1, true),
        "a long stretch in play: the diggers' row: " .. dt)
      say("card", dt)
      if T.welcomeBack then T.welcomeBack:Hide() end
      -- (1.9.1 review) a short logout makes no card: what they dug goes in the log
      T:MineDigTake()
      T.db.away, T.awaySnap = nil, nil
      T.db.awaySeen = time() - 60
      sv.dig.dayT, sv.dig.dayW, sv.dig.load = nil, 0, 0
      sv.dig.last = now - 2 * 3600
      for i = #printed, 1, -1 do printed[i] = nil end
      T:AwayLoginBegin()
      T:ProfessionsTick(true)
      T:AwayLoginEnd()
      local logged
      for _, p2 in ipairs(printed) do if p2:find("^Your diggers brought up ") then logged = p2 end end
      ck(not T:AwayDue() and logged and logged:find("They dug", 1, true), "a short logout: no card, the diggers' work in the log: " .. tostring(logged))
      T.db.away, T.awaySnap = nil, nil
      if not winWas then T.window:Hide() end
      say("chat", MN.DigAwayText(sv, 1, 1))
      -- the day's cartload dug but the cart not full: the line says when they dig again
      sv.dig.dayT, sv.dig.dayW, sv.dig.load = now - 3600, MN.DigCartSecs(sv), 0
      local t6 = MN.DigAwayText(sv, 10, 12)
      ck(t6:find("That is today's cartload: they dig again in about 23 hours.", 1, true) and not t6:find("cart is full", 1, true), "the login line after the day's cartload: " .. t6)
      say("chat", t6)
      sv.dig.dayT, sv.dig.dayW = nil, 0
      T:MineDigTake()

      ------------------------------------------------ 7. the save: junk repaired
      sv.dig = { n = "x", speed = 99, cart = -4, deep = 1e9, layer = 1e9, last = "now", load = -5, haul = { mn_dirt = "12.7", [5] = 3 }, frac = 5, blocks = 0 / 0 }
      MN.SaveRepair(sv)
      local dd = sv.dig
      ck(dd.n == 0 and dd.speed == #D.SPEED - 1 and dd.cart == 0 and dd.layer == nil and dd.last == nil and dd.load == 0 and dd.haul.mn_dirt == 12
        and dd.haul[5] == nil and type(dd.frac) == "table" and dd.blocks == 0, "a junk digger save repaired")
      sv.dig = "junk"
      MN.SaveRepair(sv)
      ck(sv.dig == nil, "a junk value is dropped")
      MN.DigState(sv).n = 2
      sv.dig.last = now

      ------------------------------------------------ 7b. (final review) the save keeps only the parts of this layer's goods
      do
        local d = MN.DigState(sv)
        local k0 = { d.layer, d.deep, d.load, d.dayT, d.dayW, d.last }
        local r2 = sv.reached[2]
        d.deep = 1
        sv.reached[2] = true
        d.layer, d.load, d.dayT, d.dayW, d.last = 1, 0, nil, 0, now
        MN.DigAdvance(sv, now + 600)
        local y1 = MN.DigYield(1)
        local n1 = 0
        for k, x in pairs(d.frac) do n1 = n1 + 1; ck(y1.idx[k] and x > 0 and x < 1, "a part of a Topsoil good: " .. k) end
        d.layer, d.load = 2, 0
        MN.DigAdvance(sv, now + 1200)
        local y2 = MN.DigYield(2)
        local stray = 0
        for k, x in pairs(d.frac) do if not y2.idx[k] or x <= 0 then stray = stray + 1 end end
        ck(n1 > 0 and stray == 0, "digging in the Copper Seams, the Topsoil's parts are gone from the save: " .. stray)
        d.layer, d.deep, d.load, d.dayT, d.dayW, d.last = k0[1], k0[2], k0[3], k0[4], k0[5], k0[6]
        sv.reached[2] = r2
        for k in pairs(d.haul) do d.haul[k] = nil end
      end

      ------------------------------------------------ 8. on screen: the cart by her stall, her page
      T:OpenMine()
      local v = U.v
      local function run(sec) for _ = 1, math.floor(sec / 0.05 + 0.5) do _clock = _clock + 0.05; v.scripts.OnUpdate(v, 0.05) end end
      local function watchEn(b)
        b.en = true
        b.SetEnabled = function(self, e) self.en = e and true or false end
        b.IsEnabled = function(self) return self.en end
      end
      m:Teleport(MN.SURFACE, 0)
      v.snap = true
      run(1.2)
      local s = v.campSurf
      ck(U.SlotCol(1) > MN.DIG_CART_COL and MN.DIG_CART_COL > MN.GILLY_COL + 1, "the cart east of her stall, the decor slots past it")
      ck(s.digCart:IsShown() and not s.digHeap:IsShown(), "the cart stands, empty")
      now = now + 1800
      run(1.2)
      ck(s.digHeap:IsShown(), "the heap once it holds goods")
      local rd = U.CampReadout(MN.SURFACE, MN.DIG_CART_COL)
      ck(rd and rd:find("diggers' cart", 1, true), "its readout: " .. tostring(rd))
      say("readout", rd)
      U.CampClick(MN.SURFACE, MN.DIG_CART_COL, "LeftButton")
      run(0.8)
      local g = v.gilly
      ck(v.gillyShown and g.tab == "diggers" and g.digPage:IsShown() and not g.sellPage:IsShown() and not g.picksPage:IsShown(), "a click opens her diggers page")
      local P = g.dig
      for _, rr in ipairs(P.rows) do watchEn(rr.btn) end
      watchEn(P.take)
      U.RefreshGilly()
      ck(P.title:GetText():find("2 diggers in the Copper Seams", 1, true), "the crew and where: " .. P.title:GetText())
      ck(P.bar.text:GetText():find("Cart: ", 1, true) and P.take:IsEnabled(), "the cart's bar and Take the haul")
      local goodsN = MN.DigHaulCount(sv)
      P.take.scripts.OnClick(P.take)
      ck(MN.DigHaulCount(sv) == 0 and g.status:GetText():find("Took the haul: " .. goodsN, 1, true), "Take the haul from the page: " .. g.status:GetText())
      say("status", g.status:GetText())
      local hire = P.rows[1]
      ck(hire.kind == "hire" and hire.btn:IsEnabled() and hire.cost:GetText():find("Trade Gold", 1, true), "Hire, with its Trade Gold: " .. hire.cost:GetText())
      hire.btn.scripts.OnClick(hire.btn)
      ck(sv.dig.n == 3 and g.status:GetText():find("Gilly hired you a digger", 1, true), "Hire from the page")
      say("status", g.status:GetText())
      st().gold = 0
      U.RefreshGilly()
      ck(not hire.btn:IsEnabled() and hire.cost:GetText():find("|cffff7a5a", 1, true), "short of Trade Gold: the button off, the cost in red")
      st().gold = 1e9
      U.DigLayerStep(-1)
      ck(MN.DigLayer(sv) == 1 and P.where:GetText():find("Topsoil", 1, true), "the layer arrows: " .. P.where:GetText())
      U.DigLayerStep(1)
      -- (final review) the page open: it looks once a second but rebuilds its lines only when something on it changed (it
      -- rebuilt them every second, 4 KB of garbage in 200 frames). While they dig, a rebuild now and then; with nothing
      -- moving (the cart full, the Trade Gold the same), none, and little garbage (its costs looked at every 10 seconds)
      do
        local rebuilt = 0
        local rd0 = U.RefreshDiggers
        U.RefreshDiggers = function(...) rebuilt = rebuilt + 1; return rd0(...) end
        local function frames(n, dig) for _ = 1, n do if dig then now = now + 0.033 end; _clock = _clock + 0.033; v.scripts.OnUpdate(v, 0.033) end end
        frames(60, true)
        rebuilt = 0
        frames(200, true)
        ck(rebuilt <= 2, "digging, the page rebuilds only when a number on it changes: " .. rebuilt .. " times in 200 frames")
        local dk0 = { sv.dig.load, sv.dig.dayT, sv.dig.dayW }
        sv.dig.load = MN.DigCartSecs(sv)
        frames(60, false)
        rebuilt = 0
        collectgarbage("collect"); collectgarbage("stop")
        local kb0 = collectgarbage("count")
        frames(200, false)
        local used = collectgarbage("count") - kb0
        collectgarbage("restart")
        ck(rebuilt == 0 and used < 0.5, string.format("nothing moving, the open page makes no garbage: %.2f KB, %d rebuilds", used, rebuilt))
        U.RefreshDiggers = rd0
        sv.dig.load, sv.dig.dayT, sv.dig.dayW = dk0[1], dk0[2], dk0[3]
        U.RefreshGilly()
      end
      for _, rr in ipairs(P.rows) do say("uname", rr.name:GetText()); say("uline", rr.line:GetText()); say("cost", rr.cost:GetText()) end
      for _, fs in ipairs({ P.title }) do say("ptitle", fs:GetText()) end
      for _, fs in ipairs({ P.rate, P.cartLine, P.where }) do say("line", fs:GetText()) end
      -- (M4 review) the cart's line through their day: working, resting with an empty cart, full and resting
      local dk = { sv.dig.dayT, sv.dig.dayW, sv.dig.load, sv.dig.cart }
      sv.dig.cart = 1   -- (M8) a cart of an hour: the first holds 30 minutes
      sv.dig.dayT, sv.dig.dayW, sv.dig.load = now - 3600, MN.DigCartSecs(sv) - 1800, 0
      U.RefreshGilly()
      ck(P.cartLine:GetText():find("they dig about 30 minutes more today", 1, true), "the day's cartload nearly dug: " .. P.cartLine:GetText())
      say("line", P.cartLine:GetText())
      sv.dig.dayW = MN.DigCartSecs(sv)
      U.RefreshGilly()
      ck(P.cartLine:GetText():find("They dug today's cartload and dig again in about 23 hours", 1, true), "resting: " .. P.cartLine:GetText())
      say("line", P.cartLine:GetText())
      local rd2 = U.CampReadout(MN.SURFACE, MN.DIG_CART_COL)
      ck(rd2:find("dig again in about", 1, true), "the cart's readout while they rest: " .. rd2)
      say("readout", rd2)
      sv.dig.load = MN.DigCartSecs(sv)
      U.RefreshGilly()
      ck(P.cartLine:GetText():find("Full: take the haul, and they dig again in about", 1, true), "full and resting: " .. P.cartLine:GetText())
      say("line", P.cartLine:GetText())
      sv.dig.dayT, sv.dig.dayW, sv.dig.load, sv.dig.cart = dk[1], dk[2], dk[3], dk[4]
      U.RefreshGilly()
      say("bar", P.bar.text:GetText()); say("tally", P.tally:GetText()); say("about", P.about:GetText())
      say("sub", g.sub:GetText()); say("title", g.title:GetText())
      for _, b in ipairs(g.tabs) do say("tab", b:GetText()) end
      -- every upgrade bought, then Deeper as far as reached
      T:TestBoost("minediggersall")
      U.RefreshGilly()
      ck(sv.dig.n == D.MAX and not P.rows[1].btn:IsShown() and P.rows[1].line:GetText():find("Every digger is hired", 1, true), "every digger hired")
      for _, rr in ipairs(P.rows) do say("uline", rr.line:GetText()) end
      -- before the Clay Furnace: the line that says when
      sv.camp.smelter = 0
      local keep = sv.dig
      sv.dig = nil
      U.RefreshGilly()
      ck(P.closed:IsShown() and P.closed:GetText():find("Clay Furnace", 1, true) and not P.rows[1]:IsShown() and not P.box:IsShown(), "closed: when she has diggers")
      say("closed", P.closed:GetText())
      sv.dig, sv.camp.smelter = keep, 1
      U.CloseGilly()

      ------------------------------------------------ 9. the camp card and NEXT show the Trade Gold
      sv.camp.kiln = 0
      st().gold = 10
      U.OpenCamp("build")
      local c = v.camp
      local row
      for _, rr in ipairs(c.rows) do if rr:IsShown() and rr.def and rr.def.pkey == "b:kiln:1" then row = rr end end
      ck(row and row.gold:IsShown() and row.gold:GetText():find("UI-GoldIcon", 1, true) and row.gold:GetText():find("|cffff7a5a", 1, true),
        "the Kiln's row shows its Trade Gold, red when short: " .. tostring(row and row.gold:GetText()))
      if row then say("gold", row.gold:GetText()) end
      -- (M4 review) every good in the Bag but not the gold: the button hands in, it does not say Build
      clear()
      for key, need in pairs(MN.ProjectCost(sv, MN.PROJECTS["b:kiln:1"])) do mats()[key] = need end
      U.RefreshCamp()
      ck(row and row.btnA:GetText() == "Hand in", "short of the gold the Kiln's button says Hand in: " .. tostring(row and row.btnA:GetText()))
      -- (1.9.1, M5) the goal card: the Kiln's Trade Gold is a step of its own, and its button hands in while short of it
      local pick0 = sv.up.pick
      sv.up.pick = math.max(2, pick0)
      MN.FirstState(sv).done = true
      U.RefreshPanel()
      local G = v.goal
      local goldStep
      for _, gr in ipairs(G.rows) do if gr:IsShown() and gr.step and gr.step.kind == "gold" then goldStep = gr.step end end
      ck(G.title:GetText() == "Kiln" and goldStep and not goldStep.done and G.act:GetText() == "Hand in",
        "and so does the goal card's: " .. tostring(G.title:GetText()) .. " " .. tostring(G.act:GetText()))
      st().gold = 1e9
      U.RefreshCamp()
      ck(row and row.btnA:GetText() == "Build", "with the gold it says Build: " .. tostring(row and row.btnA:GetText()))
      U.RefreshPanel()
      ck(G.act:GetText() == "Build" and goldStep.done, "and so does the goal card's: " .. tostring(G.act:GetText()))
      sv.up.pick = pick0
      U.CloseCamp()
      sv.camp.kiln = 1
      clear()
      -- Gilly's upgrade rows: the Trade Gold on the name line, Hand in when short of it
      sv.camp.mason, sv.camp.smelter = math.max(sv.camp.mason or 0, 1), math.max(sv.camp.smelter or 0, 1)
      sv.up.whet = 0
      local wdef = MN.PROJECTS[MN.UPGRADE_BY_KEY.whet.pkeys[1]]
      for key, need in pairs(MN.ProjectCost(sv, wdef)) do mats()[key] = need end
      st().gold = 0
      U.OpenGilly("picks")
      U.GillyTab("picks")
      local wrow
      for _, rr in ipairs(v.gilly.ups) do watchEn(rr.btn); if rr.u.key == "whet" then wrow = rr end end
      U.RefreshGilly()
      ck(wrow.gold:GetText():find("|cffff7a5a", 1, true) and wrow.gold:GetText():find("UI-GoldIcon", 1, true) and not wrow.line:GetText():find("Trade Gold", 1, true)
        and wrow.btn:GetText() == "Hand in" and wrow.btn:IsEnabled(), "Gilly's Whetstone row: its gold in red on the name line, Hand in: " .. wrow.gold:GetText())
      for _, rr in ipairs(v.gilly.ups) do say("upname", rr.name:GetText()); say("gold", rr.gold:GetText()); say("upline", rr.line:GetText()) end
      -- Your pick: the Whetstone row the same way, and it can be finished there once the cat has the gold
      U.GillyTab("pick")
      local L = v.gilly.ladder
      watchEn(L.whetHand)
      U.RefreshGilly()
      ck(L.whetHand:GetText() == "Hand in" and L.whetHand:IsEnabled() and L.whetGold:IsShown() and L.whetGold:GetText():find("|cffff7a5a", 1, true),
        "Your pick's Whetstone: its gold in red, Hand in: " .. L.whetGold:GetText())
      say("gold", L.whetGold:GetText())
      L.whetHand.scripts.OnClick(L.whetHand)
      ck(sv.up.whet == 0 and v.gilly.status:GetText():find("Everything is in but the Trade Gold", 1, true), "short of it: the goods in, it says the gold: " .. v.gilly.status:GetText())
      say("status", v.gilly.status:GetText())
      ck(not L.whetHand:IsEnabled(), "nothing more to hand in and no gold: the button is off")
      st().gold = 1e9
      U.RefreshGilly()
      ck(L.whetHand:IsEnabled() and L.whetHand:GetText() == "Make" and L.whetGold:GetText():find("|cffffffff", 1, true), "with the gold: Make, in white")
      L.whetHand.scripts.OnClick(L.whetHand)
      ck(sv.up.whet == 1 and v.gilly.status:GetText():find("done", 1, true), "the rank made from Your pick: " .. v.gilly.status:GetText())
      U.CloseGilly()

      ------------------------------------------------ 10. the boosts
      ck(T:TestBoost("minediggerstime") and sv.dig.goods > 0, "boost: eight hours of their work")
      ck(T:TestBoost("minediggersopen") and v.gillyShown and v.gilly.tab == "diggers", "boost: their page")
      U.CloseGilly()
      ck(T:TestBoost("minediggersreset") and sv.dig == nil, "boost: no diggers")
      v:Close()

      if #fails > 0 then return table.concat(fails, "\n") end
      return "ok\n" .. table.concat(_out, "\n")
    '''.replace("SEEDVAL", str(seed)))
    assert r.startswith("ok\n"), "mine diggers:\n" + str(r)
    import importlib, sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    est = importlib.import_module("test_harness").est_width
    room = {"uname": (10, 250), "uline": (9, 370), "cost": (10, 120), "ptitle": (16, 382), "line": (10, 382), "bar": (10, 286), "tally": (10, 504),
            "about": (10, 504 * 3 * 0.92), "sub": (10, 504), "title": (16, 420), "tab": (10, 108), "readout": (10, 628),
            "status": (10, 504), "closed": (12, 420 * 3), "gold": (10, 104), "chat": (12, 1e9), "upname": (10, 276), "upline": (9, 380)}
    rows = [ln.split("\t", 1) for ln in r.split("\n")[1:] if "\t" in ln]
    seen = set()
    for kind, t in rows:
        seen.add(kind)
        for bad in ("!", "\u2014", "test mode"):
            assert bad not in t, "plain text on the diggers' page: %r" % t
        if kind in room:
            size, w = room[kind]
            got = est(re.sub(r"\|c[0-9a-fA-F]{8}|\|r", "", re.sub(r"\|T[^|]*\|t", "WW", t))) * size / 12
            assert got <= w, "the diggers' %s fits its %d px: %r is about %d" % (kind, w, t, got)
    assert {"uname", "uline", "ptitle", "line", "bar", "tally", "chat", "status", "closed", "gold", "upname", "upline", "readout"} <= seen, seen
    for name in ("MineDiggers.lua", "UI_MineDiggers.lua"):
        text = open(os.path.join(ROOT, name), encoding="utf-8").read()
        assert "\u2014" not in text, name + " has an em dash"
        for s in re.findall(r'"((?:[^"\\]|\\.)*)"', text):
            assert "!" not in s, name + ": exclamation mark in " + s
            assert "test mode" not in s.lower(), name + ": " + s

    # 11. a mine saved by the released 1.9.0 code loads clean: no diggers, everything kept, the Mason's Bench (40 Rough Stone
    # handed in under 1.9.0) finished with its Copper Bars and its Trade Gold
    fx = open(os.path.join(ROOT, "tools", "tests", "fixtures", "mine_190_save.lua"), encoding="utf-8").read()
    C = load_addon(login=False)
    C.execute("math.randomseed(%d)" % seed)
    C.execute("_fx = assert(loadstring(%r))()" % fx)
    C.execute("TapCatForeverDB = { mine = _fx.mine }")
    C.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    r2 = C.execute(r'''
      local T = TapCatForever
      local MN = T.MINE
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local sv = T:MineState()
      ck(sv.dig == nil and MN.DigOpen(sv) and sv.camp.smelter == 1 and sv.camp.kiln == 1 and sv.up.whet == 1, "a 1.9.0 mine: no diggers yet, open to hire, its camp kept")
      ck(MN.Paid(sv, "b:mason:1", "mn_rough") == 40 and MN.Paid(sv, MN.PICKS[2].pkey, "mn_bar_bronze") == 37, "what it handed in is kept")
      local mats = T:ProfState().mats
      mats.mn_bar_copper = 10
      T:ProfState().gold = 0
      local h, done, why = T:MineHandIn("b:mason:1")
      ck(h == 10 and not done and why == "gold", "the Mason's Bench's last goods in, its Trade Gold to come")
      T:ProfState().gold = 1e6
      local _, done2 = T:MineHandIn("b:mason:1")
      ck(done2 and sv.camp.mason == 1, "and built once paid")
      ck(T:MineDigBuy("hire") and sv.dig.n == 1, "a digger hired on a 1.9.0 mine")
      if #fails > 0 then return table.concat(fails, "\n") end
      return "ok"
    ''')
    assert r2 == "ok", "mine diggers, a 1.9.0 save:\n" + str(r2)
