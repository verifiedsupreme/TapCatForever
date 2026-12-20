# 1.9.1 the mine redesign, M6: the town bonus and the mine's ties with the professions.
#   - the bonus by stage (Camp 0, Hamlet +1%, Claim Town +2%, Boomtown +3%, Deep City +5%), read from the account's mine as
#     it is (a missing, broken or junk stage is a plain camp, a stage past the last is Deep City)
#   - TCF:EarnGold pays it on every cat's Trade Gold (spots, plain sales, with Renown and the Monument), for another cat on
#     the account too; the mine's own sales at Gilly's leave it out (and the next EarnGold has it again); the Exchange's
#     income counts it; Renown at a sale stays sane (+2.47% below the knee, +1.23% past it, at +5%)
#   - the town growing says it (the chat line, the float), the boosts move it, a 1.9.0 save loads with everything kept and
#     its bonus from the stage its camp has met
#   - on screen: What the mine gives (the bonus and the next stage, every tie, each section measured, every stage), How it
#     works (the camp's line by stage, measured), the camp sign's +N% and tooltip, the Trade Gold tooltip, a mine work order's
#     pick badge and tooltip, the pick's tooltip for a Warrior and a Mage
#   - plain player text
import os, re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")


def est_width(text):
    w = 0.0
    for ch in text:
        if ch in "il.,'|": w += 3.5
        elif ch in "fjrt ": w += 4.5
        elif ch in "mw": w += 10
        elif ch in "MW": w += 11.5
        elif ch.isupper(): w += 8.5
        elif ch.isdigit(): w += 7
        else: w += 6.8
    return w


def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local MN, U = T.MINE, T.UI.MINE
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local _out = {}
      local function say(kind, t) if t and t ~= "" then _out[#_out + 1] = kind .. "\t" .. t end end
      local function near(a, b) return math.abs(a - b) <= 1e-9 * math.max(1, math.abs(a), math.abs(b)) end
      local printed = {}
      local print0 = T.Print
      T.Print = function(self, m, ...) printed[#printed + 1] = tostring(m); return print0(self, m, ...) end
      local function tipText(f)
        local lines = {}
        GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
        GameTooltip.AddDoubleLine = function(_, a, b) lines[#lines + 1] = tostring(a) .. " " .. tostring(b) end
        f.scripts.OnEnter(f)
        GameTooltip.AddLine, GameTooltip.AddDoubleLine = nil, nil
        return table.concat(lines, "\n")
      end
      T.db.ui.testMode = true
      T:SetClass("MAGE")
      T.db.mine = MN.SaveDefaults(SEEDVAL); T:MineForget()
      local sv = T:MineState()

      ------------------------------------------------ 1. the bonus by stage, read as it is
      local want = { 0, 1, 2, 3, 5 }
      for i, t in ipairs(MN.TOWN) do ck(t.bonus == want[i], t.name .. ": +" .. tostring(t.bonus)) end
      for st = 1, 5 do
        sv.town = st
        ck(T:MineTownBonus() == want[st] and near(T:MineTownMult(), 1 + want[st] / 100), "stage " .. st .. ": " .. T:MineTownBonus())
      end
      for _, junk in ipairs({ "x", -3, 0, 0 / 0, 1.7, 2.9 }) do
        sv.town = junk
        local b = T:MineTownBonus()
        ck(b == 0 or (junk == 2.9 and b == 1), "a junk stage " .. tostring(junk) .. ": " .. tostring(b))
      end
      sv.town = 99; ck(T:MineTownBonus() == 5, "past the last: Deep City")
      local saved = T.db.mine
      T.db.mine = nil; ck(T:MineTownBonus() == 0, "no mine yet: none")
      T.db.mine = "junk"; ck(T:MineTownBonus() == 0, "a junk mine: none")
      T.db.mine = saved; sv.town = 1

      ------------------------------------------------ 2. EarnGold pays it, the mine's own sales leave it out
      local s = T:ProfState()
      s.renown = 0
      if T.db.monument then T.db.monument.tier = 0 end
      local function earn(n, plain) local g0 = s.gold; T:EarnGold(n, plain); return s.gold - g0 end
      ck(near(earn(1000), 1000), "a plain camp: 1,000 is 1,000")
      sv.town = 5
      ck(near(earn(1000), 1050), "Deep City: 1,000 is 1,050")
      ck(near(earn(1000, true), 1050), "a plain sale too (as the Monument)")
      s.renown = 10
      ck(near(earn(1000), 1000 * 1.2 * 1.05), "with Renown: " .. earn(1000))
      s.renown = 0
      sv.town = 4
      ck(near(earn(1000), 1030), "Boomtown: +3%")
      -- every cat of the account: a Warrior earns it too
      T:SetClass("WARRIOR")
      local s2 = T:ProfState(); s2.renown = 0
      local g0 = s2.gold; T:EarnGold(500); ck(near(s2.gold - g0, 515), "another cat earns it too: " .. (s2.gold - g0))
      T:SetClass("MAGE"); s = T:ProfState()
      -- the mine's own sale at Gilly's: Renown, Monument and Hall as before, never the town
      s.mats.mn_copper = 40
      local value = T:MineSellValue("mn_copper", 40) * T:MineSellMult()
      local gold, sold = T:MineSellGood("mn_copper", 0)
      ck(sold == 40 and near(gold, value), string.format("a mine sale leaves the town out: %.4f against %.4f", gold, value))
      ck(T.mineSale == nil and near(earn(1000), 1030), "and the next Trade Gold has it again")
      -- Sell all leftovers too
      s.mats.mn_dirt = 500
      local g1 = s.gold
      if T.MineSellLeftovers then T:MineSellLeftovers() end
      if T.MineSellLeftovers then ck(T.mineSale == nil, "Sell all leftovers clears its mark") end
      -- the Exchange's income counts it (as EarnGold pays it)
      local ok, inc = pcall(T.GatherIncome, T)
      inc = ok and inc or 0
      ck(near(T:ExchangeIncome(), inc * 1.03), "the Exchange's income: " .. T:ExchangeIncome() .. " against " .. inc)
      -- Renown at a sale: the same run's Trade Gold with Deep City gives sqrt(1.05) the Renown below the knee
      local r0 = T.RenownForLifetime(4e14)
      local r5 = T.RenownForLifetime(4e14 * 1.05)
      local k0 = T.RenownForLifetime(4e18)
      local k5 = T.RenownForLifetime(4e18 * 1.05)
      say("renown", string.format("%d %d %.4f %d %d %.4f", r0, r5, r5 / r0, k0, k5, k5 / k0))
      ck(r5 / r0 > 1.023 and r5 / r0 < 1.026, "Renown below the knee: " .. r5 / r0)
      ck(k5 / k0 > 1.011 and k5 / k0 < 1.014, "Renown past the knee: " .. k5 / k0)
      ck(sv.town == 4, "the bonus never moved the stage")

      ------------------------------------------------ 3. the town growing says it; the boosts
      T.db.mine = MN.SaveDefaults(SEEDVAL); T:MineForget(); sv = T:MineState()
      local m = T:Miner()
      sv.camp.smelter, sv.camp.kiln, sv.camp.mason, sv.camp.home = 1, 1, 1, 2
      printed = {}
      ck(MN.TownCheck(T, sv, m) == 2 and T:MineTownBonus() == 1, "a Hamlet: +1%")
      local told = false
      for _, p in ipairs(printed) do if p:find("Every cat's professions now earn 1% more Trade Gold.", 1, true) then told = true end say("chat", p) end
      ck(told, "the chat line says the bonus")
      ck(T:TestBoost("minetownnext") and T:MineTownBonus() == 2, "boost: the next stage, +2%")
      ck(T:TestBoost("minetownall") and T:MineTownBonus() == 5, "boost: Deep City, +5%")
      ck(T:TestBoost("minetownreset") ~= false and T:MineTownBonus() == 0, "boost: a plain camp again")
      MN.SaveRepair(sv)
      ck(MN.TownStage(sv) == 2 and T:MineTownBonus() == 1, "a reload: the stage its camp has met, +1%")
      -- the float when it grows on screen
      sv.town = 1
      T:OpenMine()
      local v = U.v
      local floats = {}
      local add0 = v.F.Add
      v.F.Add = function(self, text, ...) floats[#floats + 1] = text; return add0(self, text, ...) end
      MN.TownCheck(T, sv, m)
      v.scripts.OnUpdate(v, 0.05)
      local fl = table.concat(floats, "|")
      ck(fl:find("Your camp is a Hamlet now: +1% Trade Gold", 1, true), "the float: " .. fl)
      v.F.Add = add0

      ------------------------------------------------ 4. What the mine gives and How it works, every stage
      local function gives()
        local list, n = MN.GivesLines(T, sv)
        local t = {}
        for i = 1, n do t[i] = list[i][1] .. "@" .. list[i][2]; say("gives", list[i][1]); say("givestext", list[i][2]) end
        return table.concat(t, "\n"), list, n
      end
      for _, cls in ipairs({ "MAGE", "WARRIOR" }) do
        T:SetClass(cls)
        for st = 1, 5 do
          sv.town = st
          if st == 1 then sv.camp.smelter, sv.camp.kiln, sv.camp.mason, sv.camp.home = 0, 0, 0, 1 else sv.camp.smelter, sv.camp.kiln, sv.camp.mason, sv.camp.home = 1, 1, 1, 2 end
          local all, list, n = gives()
          ck(n == 7 and list[1][1] == "Better picks" and list[7][1] == "For looks", "seven sections")
          local town = list[2][2]
          if st == 1 then
            ck(list[2][1] == "Town bonus" and town:find("Hamlet +1%, Claim Town +2%, Boomtown +3%, Deep City +5%.", 1, true)
              and town:find("Next, Hamlet: the Clay Furnace", 1, true), "a plain camp's town bonus: " .. town)
          else
            local t = MN.TOWN[st]
            ck(list[2][1] == string.format("Town bonus: +%d%% Trade Gold", t.bonus) and town:find(string.format("Your %s gives every cat's professions %d%% more Trade Gold", t.name, t.bonus), 1, true),
              st .. ": " .. list[2][1] .. " / " .. town)
            if st < 5 then ck(town:find(string.format("Next, %s, +%d%%:", MN.TOWN[st + 1].name, MN.TOWN[st + 1].bonus), 1, true), "the next stage: " .. town)
            else ck(town:find("It has grown as far as it goes.", 1, true), "Deep City: " .. town) end
          end
          local prof = list[3][2]
          ck(prof:find("pick badge", 1, true) and prof:find("cooking pot", 1, true) and prof:find("Rock Salt counts as Mild Spices", 1, true), "the professions' ties: " .. prof)
          if cls == "WARRIOR" then ck(prof:find("Your Warrior swings 10% faster here.", 1, true), "a Warrior's swing: " .. prof)
          else ck(prof:find("Warriors and Paladins swing 10% faster here.", 1, true), "a Mage reads who swings faster: " .. prof) end
          local q = list[4][2]
          ck(q:find("Daily quests", 1, true) and q:find("Claim Foreman", 1, true) and q:find("Commissions' Building materials", 1, true) and q:find("work orders", 1, true), "quests and orders: " .. q)
          -- How it works
          if U.v and U.v.m then
            local how7 = U.HowText(7)
            say("how", how7); say("how", U.HowText(6))
            if st == 1 then ck(how7:find("from +1% for a Hamlet to +5% for a Deep City.", 1, true), "How it works, a plain camp: " .. how7)
            else ck(how7:find(string.format("Your %s gives +%d%% now.", MN.TOWN[st].name, MN.TOWN[st].bonus), 1, true), "How it works: " .. how7) end
          end
          ck(U.HowText(6):find("makes your ladders", 1, true) and U.HowText(6):find("work orders", 1, true) and U.HowText(6):find("Warriors and Paladins dig 10% faster.", 1, true), "How it works, the professions: " .. U.HowText(6))
        end
      end
      T:SetClass("MAGE")
      -- on Gilly's card: the seventh section shows
      sv.town = 3
      m = T:Miner()
      m:GoUp(); U.OpenGilly("gives")
      for _ = 1, 20 do v.scripts.OnUpdate(v, 0.05) end
      local g = v.gilly
      ck(#g.gives == 7 and g.gives[2].title:GetText() == "Town bonus: +2% Trade Gold" and g.gives[7].title:IsShown(), "her page: " .. tostring(g.gives[2].title:GetText()))
      U.CloseGilly()

      ------------------------------------------------ 5. the pick's tooltip: a Warrior's swing
      T:SetClass("WARRIOR")
      local tw = {}
      GameTooltip.AddLine = function(_, t) tw[#tw + 1] = tostring(t) end
      U.PickTip(GameTooltip)
      GameTooltip.AddLine = nil
      ck(table.concat(tw, "\n"):find("Your Warrior swings 10% faster here, as Warriors and Paladins do", 1, true), "a Warrior's pick tooltip: " .. table.concat(tw, " / "))
      T:SetClass("MAGE")
      tw = {}
      GameTooltip.AddLine = function(_, t) tw[#tw + 1] = tostring(t) end
      U.PickTip(GameTooltip)
      GameTooltip.AddLine = nil
      ck(not table.concat(tw, "\n"):find("10% faster", 1, true), "a Mage's says nothing of it")
      v:Close()

      ------------------------------------------------ 6. the Professions page: the sign, the tooltips, a mine work order
      T:ToggleWindow()
      local win = T.window
      win:SelectTab(win.TAB_PROFESSIONS)
      local page = win.parts.pages[win.TAB_PROFESSIONS]
      sv.town = 1; win:Refresh()
      ck(not page.mineBonus:IsShown(), "a plain camp: no +N% on the sign")
      local st1 = tipText(page.mineBtn)
      say("signtip", st1)
      ck(st1:find("Town bonus: as your camp grows into a town, every cat's professions earn more Trade Gold, from +1% for a Hamlet up to +5% for a Deep City.", 1, true), "the sign's tooltip, a plain camp")
      ck(st1:find("pick badge", 1, true) and st1:find("Claim Foreman", 1, true) and st1:find("work orders", 1, true) and st1:find("Warriors and Paladins", 1, true), "and the ties")
      ck(not tipText(page.goldHover):find("Your mine's", 1, true), "no town line in the Trade Gold tooltip")
      sv.town = 3; win:Refresh()
      ck(page.mineBonus:IsShown() and page.mineBonus:GetText() == "+2%" and page.mineBonusBg:IsShown(), "Claim Town: +2% on the sign")
      local st3 = tipText(page.mineBtn)
      say("signtip", st3)
      ck(st3:find("Town bonus: your Claim Town gives every cat's professions +2% Trade Gold. Next, Boomtown: +3%.", 1, true), "the sign's tooltip: " .. st3)
      local gt = tipText(page.goldHover)
      ck(gt:find("Your mine's Claim Town adds +2% to every cat's Trade Gold.", 1, true), "the Trade Gold tooltip: " .. gt)
      sv.town = 5; win:Refresh()
      ck(page.mineBonus:GetText() == "+5%" and tipText(page.mineBtn):find("Deep City gives every cat's professions +5% Trade Gold.", 1, true), "Deep City: +5%")
      -- a mine work order wears the pick badge
      sv.camp.kiln = 1
      local orders = T:WorkOrders("tailoring")
      local mo = T:MineWorkOrder("tailoring", "a tailor", 1)
      ck(mo and mo.mine, "a mine work order")
      if mo then
        mo.expires, mo.id = time() + 3600, 9999
        orders[1] = mo
        for k = 2, #orders do orders[k].mine = nil end
        win.profView = "guild"; win:Refresh()
        local r1 = page.orderRows[1]
        ck(r1:IsShown() and r1.order == mo and r1.pick:IsShown(), "its row wears the pick badge")
        ck(not page.orderRows[2].pick:IsShown(), "another order does not")
        local ot = tipText(r1.iconTip)
        say("ordertip", ot)
        ck(ot:find("The pick badge: a good from your mine", 1, true) and ot:find("Used in:", 1, true), "its icon's tooltip: " .. ot)
        win.profView = "main"
      end
      T:ToggleWindow()

      if #fails > 0 then return table.concat(fails, "\n") end
      return "ok\n" .. table.concat(_out, "\n")
    '''.replace("SEEDVAL", str(seed)))
    assert r.startswith("ok\n"), "mine town bonus:\n" + str(r)
    if os.environ.get("MINE_TOWN_SHOW"): print(r)
    rows = [ln.split("\t", 1) for ln in r.split("\n")[1:] if "\t" in ln]
    seen = set()
    for kind, t in rows:
        seen.add(kind)
        if kind == "givestext":
            # Gilly's page: 504 px in the small font, three lines at most (the page has room for seven sections of two, and
            # a plain camp's town bonus of three), with room for where the wrap falls
            assert est_width(t) * 10 / 12 <= 3 * 504 - 60, "a What the mine gives section fits three lines: %r is about %.0f" % (t, est_width(t) * 10 / 12)
            if not t.startswith("As your camp grows"):
                assert est_width(t) * 10 / 12 <= 2 * 504 - 30, "a What the mine gives section fits two lines: %r is about %.0f" % (t, est_width(t) * 10 / 12)
        elif kind == "gives":
            assert est_width(t) * 12 / 12 <= 504, "a section's title fits: %r" % t
        elif kind == "how":
            assert est_width(t) * 10 / 12 <= 4 * 266 - 40, "a How it works part fits four lines: %r is about %.0f" % (t, est_width(t) * 10 / 12)
        elif kind == "chat":
            assert "  " not in t, t
    for k in ("givestext", "gives", "how", "signtip", "ordertip", "chat"):
        assert k in seen, "measured: " + k
    # plain player text in what M6 touched: no exclamation marks or em dashes, test mode never named
    for name in ("MineStops.lua", "MineGilly.lua", "UI_MinePanel.lua", "UI_MineGoals.lua", "UI_MineTown.lua"):
        text = open(os.path.join(ROOT, name), encoding="utf-8").read()
        assert "\u2014" not in text, name + " has an em dash"
        for line in text.split("\n"):
            code = line.split("--", 1)[0]
            for s in re.findall(r'"((?:[^"\\]|\\.)*)"', code):
                assert "!" not in s, name + ": exclamation mark in " + s
                assert "test mode" not in s.lower(), name + ": names test mode: " + s
    stops = open(os.path.join(ROOT, "MineStops.lua"), encoding="utf-8").read()
    camp = open(os.path.join(ROOT, "MineCamp.lua"), encoding="utf-8").read()
    assert "looks only" not in stops.lower() and "gives no power: it unlocks" not in camp, "the camp's notes no longer say it gives no power"

    # a mine saved by the released 1.9.0 code loads with everything kept: its camp (a plain camp, no bonus), and once the
    # Mason's Bench and the Timber Cabin stand it is a Hamlet with +1%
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
      ck(sv.camp.smelter == 1 and sv.camp.kiln == 1 and sv.camp.home == 1 and MN.TownStage(sv) == 1 and T:MineTownBonus() == 0, "a 1.9.0 mine: its camp kept, a plain camp, no bonus")
      ck(MN.Paid(sv, "b:mason:1", "mn_rough") == 40, "what it handed in is kept")
      sv.camp.mason, sv.camp.home = 1, 2
      ck(MN.TownCheck(T, sv, T:Miner()) == 2 and T:MineTownBonus() == 1, "then a Hamlet, +1%")
      -- a 1.9.0 save whose camp had grown into a Claim Town gets its +2% at once
      sv.town = 3
      MN.SaveRepair(sv)
      local s = T:ProfState(); s.renown = 0
      local g0 = s.gold; T:EarnGold(100)
      ck(math.abs(s.gold - g0 - 102) < 1e-9, "a Claim Town from 1.9.0: +2% " .. (s.gold - g0))
      if #fails > 0 then return table.concat(fails, "\n") end
      return "ok"
    ''')
    assert r2 == "ok", "mine town bonus, a 1.9.0 save:\n" + str(r2)
    print("mine town bonus (the bonus by stage, read as it is; EarnGold for every cat, not the mine's own sales; the Exchange; "
          "Renown at a sale; the chat line, the float, the boosts; What the mine gives and How it works by stage, measured; "
          "the camp sign, the Trade Gold tooltip, a mine work order's pick badge, the pick's tooltip; a 1.9.0 save): all checks passed")
