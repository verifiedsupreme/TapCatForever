# 1.9.1 the mine redesign, M5 (clarity): the goal card, First steps, Show me, All goals, How it works, the Make list and
# the Camp board, the tool row's labels, Below in the block readout, the Pick Ladder's extras only once they apply, and
# every good's tooltip (notes/1.9.1/mine_redesign.md).
#   - First steps: six checks ticked by what the cat does (the miner's events), the Clay Furnace by the camp; 1,000 TapCoins
#     once per account when all six are done (db.mineFirstPaid, outside the mine's save); a mine from before 1.9.1 with its
#     Clay Furnace is past them (no TapCoins), one without it starts them; the save is repaired
#   - the goal as steps down to the ore: what is dug, then what is made, the Trade Gold, where to finish it; the goods that
#     make another good stay on All goals; where each good is found
#   - the goal card: its rows, counts and where lines (measured), the lit step, a click lights another, the "more" row
#   - Show me marks the way and never moves the cat: the grass, the nearest Copper Ore the cat has seen, the burrow's chest,
#     the candle and Go up buttons, the top of the layer a good is found in (and the mark goes once the cat is there), a
#     made good opens the Make list on For my goal; dots placed, no garbage a frame
#   - All goals: the steps, the road (done, now, ahead), the wheel, the compact HUD's goal line opens it
#   - How it works: once by itself on the first visit, after the card that says Gilly is new for an older mine; eight parts,
#     the cat's own crafting profession named, Simple drops on it; the texts fit
#   - the tool row's names, in both layouts; Below in a rock block's readout; the Pick Ladder hides Mastery, the Forge
#     Stars and the Claim Journal until they apply, and the sections under them move up
#   - every mine good's tooltip says where it is found, which professions use it and its price
#   - the boosts, no "Smelter" or "Workshop" shown, plain player text
import os, re, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")


def check(seed, load_addon):
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from test_harness import est_width
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local MN, U = T.MINE, T.UI.MINE
      local fails, _out = {}, {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local function say(k, t) _out[#_out + 1] = k .. "\t" .. tostring(t) end
      T.db.ui.testMode = true
      T:SetClass("MAGE")
      T:ProfState().gold = 1e9
      T.db.mine = MN.SaveDefaults(SEEDVAL)
      T:MineForget()
      local sv = T:MineState()
      local function mats() return T:ProfState().mats end
      local function clear() for k in pairs(mats()) do if MN.MAT[k] or MN.DeepOf(k) then mats()[k] = nil end end end
      clear()

      ------------------------------------------------ 1. First steps in the rules
      local f = MN.FirstState(sv)
      ck(f and not f.done and MN.FirstActive(sv) and MN.FirstDone(T, sv) == 0, "a new mine starts First steps")
      ck(#MN.FIRST == 6 and MN.FIRST_COINS == 1000, "six checks and 1,000 TapCoins")
      local m = T:Miner()
      m:Emit("break", 0, 0, 1)
      ck(f.dig, "a block broken ticks the grass")
      m:Emit("drop", 1, 0, "mn_copper", 2); m:Emit("drop", 1, 0, "mn_dirt", 3)
      ck(f.copper == 2, "Copper Ore dug counts: " .. tostring(f.copper))
      m:Emit("drop", 1, 0, "mn_copper", 9)
      ck(f.copper == 5, "up to five: " .. tostring(f.copper))
      m:Emit("chest", 1, 0, "lm_other"); ck(not f.chest, "another chest is not the burrow's")
      m:Emit("chest", 1, 0, "burrow"); ck(f.chest, "the burrow's chest")
      m:Emit("place", 1, 0, "ladder"); ck(not f.candle, "a ladder is not a candle")
      m:Emit("place", 1, 0, "candle"); ck(f.candle, "a candle placed")
      ck(MN.FirstDone(T, sv) == 4 and not f.done, "four of six")
      local coins0 = T.db.coins or 0
      m:Teleport(8, MN.MOUTH_COL); m:GoUp()
      ck(f.gilly and not f.done and (T.db.coins or 0) == coins0, "Go up meets Gilly; the Clay Furnace is still to come")
      -- the Clay Furnace's check counts its goods in the Bag and handed in
      local lv = MN.CAMP_BY_KEY.smelter.levels[1]
      mats().mn_clay = 15
      local ok, have, need = MN.FirstCheck(T, sv, 6)
      ck(not ok and have == 15 and need == lv.cost.mn_clay + lv.cost.mn_rough, "the furnace's check counts the goods: " .. have .. " / " .. need)
      for k, n in pairs(lv.cost) do mats()[k] = n end
      local handed, done = T:MineHandIn(lv.pkey)
      ck(done and f.done and T.db.mineFirstPaid and (T.db.coins or 0) == coins0 + 1000, "the Clay Furnace built ends them: 1,000 TapCoins: " .. ((T.db.coins or 0) - coins0))
      ck(not MN.FirstActive(sv), "and the goal card moves on")
      -- once per account: a new mine's First steps pay nothing the second time
      local coins1 = T.db.coins
      sv.first = { dig = true, copper = 5, chest = true, candle = true, gilly = true }
      ck(T:MineFirstUpdate() == 0 and sv.first.done and T.db.coins == coins1, "a second time pays nothing")
      -- the boosts: First steps again (with their TapCoins), and finish them
      ck(T:TestBoost("minefirstagain") and MN.FirstActive(sv) and T.db.mineFirstPaid == nil, "boost: First steps again")
      sv.camp.smelter = 0
      ck(T:TestBoost("minefirstdone") and sv.first.done and sv.camp.smelter == 1 and T.db.coins == coins1 + 1000, "boost: finish them")
      -- an older mine: past the Clay Furnace it is past First steps, before it it starts them
      do
        local old = MN.SaveDefaults(SEEDVAL + 1)
        old.first = nil; old.camp.smelter = 1
        MN.SaveRepair(old)
        ck(old.first.done and old.first.old and not MN.FirstActive(old), "a 1.9.0 mine with its Clay Furnace is past them")
        local young = MN.SaveDefaults(SEEDVAL + 2)
        young.first = nil
        MN.SaveRepair(young)
        ck(MN.FirstActive(young) and not young.first.old, "one without it starts them")
        local bad = MN.SaveDefaults(SEEDVAL + 3)
        bad.first = { dig = "yes", copper = 99, chest = true, [3] = true, done = 1 }
        MN.SaveRepair(bad)
        ck(bad.first.dig == nil and bad.first.copper == 5 and bad.first.chest == true and bad.first[3] == nil and bad.first.done == nil, "a broken First steps is repaired")
        local junk = MN.SaveDefaults(SEEDVAL + 4); junk.first = "x"
        MN.SaveRepair(junk)
        ck(type(junk.first) == "table", "and a junk one made again")
      end

      ------------------------------------------------ 2. the goal as steps
      clear()
      sv.up.pick = 1
      local name, sub, kind, pkey, steps, n = MN.GoalSteps(T, sv)
      ck(name == "Miner's Pick" and kind == "pick" and sub:find("^Power 1%.8, for the Deadmines"), "the Miner's Pick: " .. tostring(name) .. " / " .. tostring(sub))
      local order = {}
      for i = 1, n do order[i] = steps[i].kind .. ":" .. (steps[i].key or "") .. (steps[i].inter and "*" or "") end
      ck(table.concat(order, ",") == "dig:mn_rough,dig:mn_copper,dig:mn_tin,make:mn_bar_copper*,make:mn_bar_tin*,make:mn_bar_bronze,gilly:",
        "dug first, then made, the goods that make goods marked, then Gilly: " .. table.concat(order, ","))
      ck(steps[2].text == "Dig Copper Ore" and steps[2].need == 80 and steps[6].text == "Smelt Bronze Bars" and steps[6].need == 160, "the steps' lines and counts")
      ck(steps[6].where == "At the Clay Furnace, from Copper Bars and Tin Bars" and steps[2].where:find("^In the Copper Seams"), "where each is found: " .. steps[2].where)
      -- the Kiln: its Trade Gold is a step, and it is built from anywhere
      sv.up.pick = 2
      name, sub, kind, pkey, steps, n = MN.GoalSteps(T, sv)
      ck(name == "Kiln" and steps[n].kind == "build" and steps[n - 1].kind == "gold" and steps[n - 1].done, "the Kiln: its Trade Gold, then Build it")
      T:ProfState().gold = 1
      name, sub, kind, pkey, steps, n = MN.GoalSteps(T, sv)
      ck(not steps[n - 1].done and steps[n - 1].have == 1, "short of the gold, its step waits")
      T:ProfState().gold = 1e9
      -- the road: First steps done, the Clay Furnace and the pick done, the Kiln now, the rest ahead, then Deep picks
      local road, nr = MN.GoalRoad(T, sv)
      ck(road[1].name == "First steps" and road[1].state == "done" and road[3].name == "Miner's Pick" and road[3].state == "done"
        and road[4].name == "Kiln" and road[4].state == "now" and road[5].state == "ahead", "the road: " .. road[4].name .. " " .. road[4].state)
      ck(road[nr].name == MN.Pick(MN.NAMED_PICKS + MN.ROAD_DEEP).name and nr == 1 + #MN.GOALS + MN.ROAD_DEEP, "and a few Deep picks at its end: " .. nr)
      for i = 1, nr do say("road", road[i].name); say("roadnote", road[i].note) end
      -- (M5 review) every note the road can show: each building's line and each pick's
      for _, b in ipairs(MN.CAMP) do for _, lv in ipairs(b.levels) do if lv.about then say("roadnote", lv.about) end end end
      for i = 2, MN.NAMED_PICKS + 5 do
        local p = MN.Pick(i)
        if p then say("roadnote", string.format("Power %s, made for %s.", MN.PowerShort(p.power), MN.WhereName(p.home))) end
      end
      -- (final review) the builds that make a town stage say so on the road: the Timber Cabin a Hamlet, the Stone Lodge a
      -- Claim Town (with 6 decor), the Deep Anvil a Boomtown (with 3 Cart Stops and 12 decor); every note they can show
      local towns = {}
      for i = 1, nr do if road[i].town then towns[#towns + 1] = road[i].name .. "=" .. MN.TOWN[road[i].town].name end end
      ck(table.concat(towns, ",") == "Timber Cabin=Hamlet,Stone Lodge=Claim Town,Deep Anvil=Boomtown", "the town stages on the road: " .. table.concat(towns, ","))
      for i = 1, nr do
        if road[i].name == "Timber Cabin" then
          ck(road[i].note == "Your camp becomes a Hamlet: +1% Trade Gold." and road[i].about == "10 decor slots.", "the Timber Cabin's note: " .. road[i].note)
        elseif road[i].name == "Stone Lodge" then
          ck(road[i].note == "With 6 decor, a Claim Town: +2% Trade Gold.", "the Stone Lodge's note: " .. road[i].note)
        end
      end
      for i = 2, #MN.TOWN do say("roadnote", MN.TownRoadNote(i, false)); say("roadnote", MN.TownRoadNote(i, true)) end
      ck(MN.TownRoadNote(4, false) == "With 3 stops and 12 decor, a Boomtown: +3% Trade Gold." and MN.TownRoadNote(2, true) == "Done. A Hamlet: +1% Trade Gold.",
        "the town notes: " .. MN.TownRoadNote(4, false))
      -- its tooltip: the build's own line, then the stage and its bonus
      do
        local lines = {}
        local tt = { AddLine = function(_, t) lines[#lines + 1] = t end }
        for i = 1, nr do if road[i].name == "Deep Anvil" then U.RoadTip(tt, { e = road[i] }) end end
        local all = table.concat(lines, "\n")
        ck(all:find("Reforges your old picks into Forge Stars.", 1, true) and all:find("With it, 3 Cart Stops and 12 decor, your camp grows into a Boomtown: every cat's professions earn 3% more Trade Gold.", 1, true)
          and all:find("Then Deep City, +5%: 20 decor and Deep 5.", 1, true), "the Deep Anvil's tooltip: " .. all)
      end
      -- every good's short where line and the professions that use it
      ck(MN.GoodProfs("mn_salt"):find("Cooking", 1, true) and MN.GoodProfs("mn_moonstone"):find("Tailoring", 1, true) and MN.GoodProfs("mn_rough") == nil,
        "the professions that use a good")
      for _, mt in ipairs(MN.MATS) do
        ck(MN.GoodWhereShort(mt.key) ~= "" and MN.GoodWhere(mt.key) ~= "", "every good says where it is found: " .. mt.key)
        say("where", U.FitWhere(MN.GoodWhereShort(mt.key), U.GOAL_WHERE_W, 8 / 12))
      end
      -- every goal's steps' lines, measured below
      local up0, camp0 = sv.up.pick, {}
      for k, x in pairs(sv.camp) do camp0[k] = x end
      for gi, g in ipairs(MN.GOALS) do
        for k in pairs(sv.camp) do sv.camp[k] = 0 end
        sv.camp.home = 1; sv.up.pick = 1
        for j = 1, gi - 1 do
          local h = MN.GOALS[j]
          if h[1] == "pick" then sv.up.pick = h[2] else sv.camp[h[2]] = h[3] end
        end
        local nm, sb, kd, pk, st, ns = MN.GoalSteps(T, sv)
        ck(nm, "goal " .. gi .. " has a name")
        say("title", nm); say("sub", U.GoalSub(sb, kd, 306, 10 / 12)); say("subcard", U.GoalSub(sb, kd, U.GOAL_SUB_W, 9 / 12))
        for i = 1, ns do say("step", st[i].text); say("where", U.FitWhere(st[i].where, U.GOAL_WHERE_W, 8 / 12)); say("hud", U.HudGoalLine(nm, st[i])) end
      end
      for k in pairs(sv.camp) do sv.camp[k] = camp0[k] end
      sv.up.pick = up0

      ------------------------------------------------ 3. the screen: How it works on the first visit, the goal card
      T.db.mine = MN.SaveDefaults(SEEDVAL)
      T:MineForget()
      sv = T:MineState()
      T.db.mineFirstPaid = nil
      clear()
      T:ToggleWindow()
      T:OpenMine()
      local v = U.v
      m = T:Miner()
      local function frame(e) _clock = _clock + e; v.scripts.OnUpdate(v, e) end
      local function run(sec) for _ = 1, math.floor(sec / 0.05 + 0.5) do frame(0.05) end end
      run(0.5)
      ck(v.howShown and sv.tips.how, "How it works opens by itself on the first visit")
      ck(not v.wherePlate:IsShown() and U.HintNow(v, m) == "", "the plate and the hint step aside under it")
      local H = v.how
      ck(#H.parts == 8, "eight parts")
      local titles = {}
      for i, p in ipairs(H.parts) do titles[i] = p.title:GetText(); say("how", p.text:GetText()) end
      ck(table.concat(titles, ",") == "Dig,Collect,Make,Gilly,Light,Your other professions,Your camp,Diggers", "its parts: " .. table.concat(titles, ","))
      ck(H.parts[6].text:GetText():find("Your Tailoring", 1, true), "a Mage reads about its Tailoring: " .. H.parts[6].text:GetText())
      v.simpleCheck:SetChecked(true); v.simpleCheck.scripts.OnClick(v.simpleCheck)
      ck(T.db.ui.mineSimpleDrops == true, "Simple drops is on How it works")
      v.simpleCheck:SetChecked(false); v.simpleCheck.scripts.OnClick(v.simpleCheck)
      ck(T.db.ui.mineSimpleDrops == nil, "and off again")
      local b0 = sv.stats.blocks
      U.CursorCell = function() return 0, MN.MOUTH_COL, true end
      v.hit.scripts.OnMouseDown(v.hit, "LeftButton")
      ck(not m.swinging and sv.stats.blocks == b0, "no clicks dig through it")
      H.close.scripts.OnClick(H.close)
      ck(not v.howShown and v.wherePlate:IsShown(), "Got it closes it")
      v:Close(); T:OpenMine(); run(0.3)
      ck(not v.howShown, "once only")
      ck(T:TestBoost("minehowagain") and not sv.tips.how, "boost: How it works again")
      v:Close(); T:OpenMine(); run(0.3)
      ck(v.howShown, "and it opens again")
      U.CloseHow()
      -- a Warrior reads about its Blacksmithing
      T:SetClass("WARRIOR"); run(0.1)
      ck(U.HowText(6):find("Your Blacksmithing", 1, true), "a Warrior: " .. U.HowText(6))
      T:SetClass("MAGE"); run(0.1)
      -- an older mine sees the card that says Gilly is new first, How it works the next time
      do
        sv.tips.gilly, sv.tips.how = nil, nil
        sv.stats.blocks = 5
        v:Close(); T:OpenMine(); run(0.3)
        ck(v.movedShown and not v.howShown, "the moved card first")
        U.HideMoved()
        v:Close(); T:OpenMine(); run(0.3)
        ck(v.howShown and not v.movedShown, "How it works the next time")
        U.CloseHow()
        -- back after a week away: the welcome back card first, How it works the time after
        sv.tips.how = nil
        MN.WelcomeDue(sv)
        sv.journal.seen = MN.ServerDay() - MN.WELCOME_DAYS
        v:Close(); T:OpenMine(); run(0.3)
        ck(v.welcomeShown and not v.howShown, "the welcome back card first")
        U.HideWelcome()
        v:Close(); T:OpenMine(); run(0.3)
        ck(v.howShown and not v.welcomeShown, "How it works the next time")
        U.CloseHow()
        sv.stats.blocks = 0
      end

      -- the goal card: First steps
      local G = v.goal
      local function watchEn(b)
        b.en = true
        b.SetEnabled = function(self, e) self.en = e and true or false end
        b.IsEnabled = function(self) return self.en end
      end
      watchEn(G.act); watchEn(G.show)
      sv.first = {}
      m:Teleport(MN.SURFACE, MN.MOUTH_COL)
      v.panelDirty = true; run(0.1)
      ck(G.title:GetText() == "First steps (0 of 6)" and G.label:GetText() == "A NEW MINE", "the goal card: First steps: " .. tostring(G.title:GetText()))
      ck(G.cur and G.cur.key == "dig" and G.rows[1].hl:IsShown() and not G.rows[2].hl:IsShown(), "the first step is lit")
      -- (M5 review) each step's line has room to spare beside its count
      for i = 1, 6 do
        local gr = G.rows[i]
        local tw = gr.textW or 0
        local need = U.EstW(gr.text:GetText() or "", U.SMALL) + 12
        local ct = gr.count:GetText() or ""
        local right = ct == "" and 194 or (194 - U.EstW(ct, U.SMALL) - 8)
        ck(tw >= need and 14 + tw <= right, "step " .. i .. " has room beside its count: " .. tostring(gr.text:GetText()) .. " " .. tw .. " / " .. need .. ", count " .. ct)
      end
      ck(not G.act:IsShown(), "no button until the Clay Furnace's goods are in hand")
      -- a click lights another step
      G.rows[3].scripts.OnClick(G.rows[3])
      ck(G.cur and G.cur.key == "chest" and G.rows[3].hl:IsShown() and not G.rows[1].hl:IsShown(), "a click lights the burrow's chest")
      -- Show me: the burrow's chest, never moving the cat
      local r0, c0 = m.r, m.c
      U.ShowMe()
      local lm = MN.LANDMARK_BY_KEY.burrow
      ck(v.mark and v.mark.kind == "cell" and v.mark.r == lm.r + lm.chest[1] and v.mark.c == lm.c + lm.chest[2], "Show me marks the burrow's chest")
      run(0.2)
      ck(m.r == r0 and m.c == c0 and not m.moving, "and never moves the cat")
      ck(v.markUI.n > 0 and v.markUI.lab:IsShown(), "dots and a label: " .. tostring(v.markUI.n))
      ck(v.hintText:find("^Showing the way to the kobold burrow's chest"), "the hint line says so: " .. tostring(v.hintText))
      -- no garbage a frame while it shows the way
      do
        for _ = 1, 20 do frame(0.033) end
        collectgarbage("collect")
        local kb0 = collectgarbage("count")
        for _ = 1, 60 do frame(0.033) end
        local kb1 = collectgarbage("count")
        ck(kb1 - kb0 < 0.5, string.format("Show me makes no garbage: %.2f KB", kb1 - kb0))
        say("garbage", string.format("%.2f", kb1 - kb0))
      end
      U.ShowMe()
      ck(v.mark == nil and not v.markUI.lab:IsShown(), "a second press takes the mark away")
      -- the grass
      G.selKind, G.selKey = "first", "dig"; U.RefreshGoal()
      U.ShowMe()
      ck(v.mark and v.mark.r == 0 and v.mark.c == m.c, "the grass under the cat")
      U.ClearMark()
      -- the candle: with candles in the Bag, the candle button glows and is chosen
      mats().mn_candle = 3
      G.selKind, G.selKey = "first", "candle"; U.RefreshGoal()
      U.ShowMe(); run(0.1)
      ck(v.mark and v.mark.kind == "glow" and m.selected == "candle" and v.markUI.glow:IsShown(), "the candle button glows")
      U.ClearMark()
      -- Gilly from below: Go up glows
      m:Teleport(20, 0); run(0.2)
      G.selKind, G.selKey = "first", "gilly"; U.RefreshGoal()
      U.ShowMe(); run(0.1)
      ck(v.mark and v.mark.kind == "glow" and v.mark.btn == v.btnCamp, "Go up glows for Gilly")
      ck(m.r == 20 and m.c == 0, "still not moved")
      U.ClearMark()
      -- the nearest Copper Ore the cat has seen (a streak in packed rock beside it)
      do
        local cl = m.claim
        m:Teleport(30, 10)
        for rr = 26, 34 do for cc = 6, 16 do cl:SetDug(rr, cc, false) end end
        cl:SetDug(30, 10, true); m:Teleport(30, 10)
        -- a copper block two cells to the right, in the lamp's light (a test stamp)
        local w = cl.world
        local gr, gc = 30, 12
        local cx, cy = math.floor(gc / 16), math.floor(gr / 16)
        local ch = w:Chunk(cx, cy)
        local i = (gr - cy * 16) * 16 + (gc - cx * 16)
        local was = ch.cells[i]
        ch.cells[i] = MN.B.o_copper
        v.dirty = true; run(0.3)
        local fr, fc = U.FindSeenOre("mn_copper")
        say("copperseen", tostring(fr) .. "," .. tostring(fc))
        -- (that one, or a nearer one the seed put right beside the cat)
        ck(fr and (fr - 30) ^ 2 + (fc - 10) ^ 2 <= 4, "the nearest Copper Ore the cat has seen: " .. tostring(fr) .. "," .. tostring(fc))
        G.selKind, G.selKey = "first", "copper"; U.RefreshGoal()
        U.ShowMe(); run(0.1)
        ck(v.mark and v.mark.kind == "cell" and v.mark.r == fr and v.mark.c == fc and v.markUI.ring:IsShown(), "Show me marks it, with a ring")
        ck(m.r == 30 and m.c == 10, "and the cat stays put")
        -- ore the cat has not seen is never pointed at: far out of the light
        ch.cells[i] = was
        local cx2 = math.floor(40 / 16)
        local ch2 = w:Chunk(cx2, cy)
        local i2 = (gr - cy * 16) * 16 + (40 - cx2 * 16)
        local was2 = ch2.cells[i2]
        ch2.cells[i2] = MN.B.o_copper
        v.dirty = true; run(0.3)
        local fr2, fc2 = U.FindSeenOre("mn_copper")
        ck(not (fr2 == 30 and fc2 == 40), "unseen ore is never shown: " .. tostring(fr2) .. "," .. tostring(fc2))
        ch2.cells[i2] = was2
        U.ClearMark()
      end
      -- the Clay Furnace's goods in hand: Build on the goal card, then meeting Gilly ends First steps
      for k, x in pairs(MN.CAMP_BY_KEY.smelter.levels[1].cost) do mats()[k] = x end
      v.panelDirty = true; run(0.1)
      ck(G.act:IsShown() and G.act:GetText() == "Build" and G.act:IsEnabled(), "Build when the goods are in: " .. tostring(G.act:GetText()))
      T:TestBoost("minefirstdone")
      v.panelDirty = true; run(0.1)

      ------------------------------------------------ 4. the Miner's Pick: rows, Show me for a layer, a made good, All goals
      clear()
      sv.up.pick = 1
      m:Teleport(5, MN.MOUTH_COL); run(0.3)
      v.panelDirty = true; run(0.1)
      ck(G.title:GetText() == "Miner's Pick" and G.label:GetText() == "YOUR GOAL", "the goal card: the Miner's Pick")
      local shown = 0
      for _, gr in ipairs(G.rows) do if gr:IsShown() then shown = shown + 1; ck(not gr.step.inter, "the goods that make goods stay on All goals") end end
      ck(shown == 5 and G.rows[5].step.kind == "gilly", "five steps, Gilly last: " .. shown)
      ck(G.act:GetText() == "Go up" and G.act:IsEnabled(), "its button: Go up")
      -- Tin Ore is found below the Topsoil: Show me points down to the top of the nearest layer it is found in
      G.selKind, G.selKey = "dig", "mn_tin"; U.RefreshGoal()
      U.ShowMe(); run(0.1)
      local tinL = v.mark and v.mark.layer
      -- (the first row of that layer in the cat's column: the borders are wavy)
      ck(tinL and tinL > 1 and v.mark.c == m.c and m.claim:LayerAt(v.mark.r, m.c) == tinL and m.claim:LayerAt(v.mark.r - 1, m.c) ~= tinL
        and math.abs(v.mark.r - MN.Layer(tinL).top) <= 12, "Show me points down to the layer: " .. tostring(tinL) .. " row " .. tostring(v.mark and v.mark.r))
      ck(v.markUI.lab1:GetText():find("starts at row " .. T.Commas(v.mark.r), 1, true) and v.markUI.lab2:GetText():find("rows down", 1, true),
        "its label names the row the ring is on (" .. tostring(v.mark.r) .. "): " .. tostring(v.markUI.lab1:GetText()))
      local tr = v.mark.r
      m.claim:SetDug(tr, m.c, true); m:Teleport(tr, m.c); run(0.2)
      ck(v.mark == nil, "and the mark goes once the cat is there: " .. tostring(m.claim:LayerAt(m.r, m.c)))
      -- a made good opens the Make list on For my goal
      G.selKind, G.selKey = "make", "mn_bar_bronze"; U.RefreshGoal()
      U.ShowMe()
      ck(v.campShown and v.camp.mode == "make" and v.camp.filter == "goal", "a made good: the Make list on For my goal")
      U.CloseCamp()
      -- the Brick Furnace: more steps than rows
      sv.up.pick = 2; sv.camp.kiln = 1; sv.camp.mason = 1; sv.camp.home = 2
      v.panelDirty = true; run(0.1)
      ck(G.title:GetText() == "Brick Furnace" and G.rows[6].more and G.rows[6].text:GetText():find("more step", 1, true), "a long goal's last row: " .. tostring(G.rows[6].text:GetText()))
      G.rows[6].scripts.OnClick(G.rows[6])
      ck(v.goalsShown, "it opens All goals")
      local A = v.goals
      ck(A.goal:GetText() == "Now: Brick Furnace" and A.steps[1]:IsShown(), "All goals: the goal's steps")
      local inter = false
      for _, rw in ipairs(A.steps) do if rw.step and rw.step.inter then inter = true end end
      ck(inter, "with the goods that make its goods")
      local nowRow
      for _, rw in ipairs(A.road) do if rw:IsShown() and rw.e.state == "now" then nowRow = rw end end
      ck(nowRow and nowRow.e.name == "Brick Furnace", "the road lights the goal now")
      local off0 = A.off
      U.Wheel(-1)
      ck(A.off == off0 + 1, "the wheel scrolls the road: " .. off0 .. " " .. A.off)
      U.Wheel(1)
      ck(A.off == off0, "and back")
      ck(not v.wherePlate:IsShown(), "the plate steps aside")
      U.CloseGoals()
      ck(not v.goalsShown and v.wherePlate:IsShown(), "and closes")
      ck(T:TestBoost("minegoalsopen") and v.goalsShown, "boost: All goals")
      U.CloseGoals()
      -- compact: the HUD's goal line, and it opens All goals
      T.window:SetCompact(true); run(0.2)
      ck((v.hudNext:GetText() or ""):find("^Goal: Brick Furnace%. "), "the compact goal line: " .. tostring(v.hudNext:GetText()))
      v.hudNextBtn.scripts.OnClick(v.hudNextBtn)
      ck(v.goalsShown and A.show:IsShown(), "it opens All goals with Show me")
      U.CloseGoals()
      local hl = 0
      for _, b in ipairs(v.hudItems) do if b:IsShown() and b.label:IsShown() then hl = hl + 1 end end
      ck(hl == 4 and v.hudItems[1].label:GetText() == "Ladders", "the compact tool row has its names too")
      T.window:SetCompact(false); run(0.2)
      local names = {}
      for _, b in ipairs(v.items) do if b:IsShown() then names[#names + 1] = b.label:GetText() end end
      ck(table.concat(names, ",") == "Ladders,Candles,Lanterns,Fill hole", "the tool row's names: " .. table.concat(names, ","))

      ------------------------------------------------ 5. Below in the readout, the haul slot's tooltip, every good's tooltip
      do
        local cl = m.claim
        m:Teleport(20, 0)
        local L = cl:LayerAt(20, 1)
        cl:SetDug(20, 1, false)
        local id = cl:Cell(20, 1)
        local out = U.Readout(m, 20, 1, true)
        if MN.BLOCKS[id].kind == "rock" then
          ck(out:find("Below, ", 1, true), "a rock block's readout says Below: " .. out)
        end
        say("readout", out)
        local tt = { lines = {} }
        function tt:AddLine(t) self.lines[#self.lines + 1] = t end
        for _, mt in ipairs(MN.MATS) do
          tt.lines = {}
          U.GoodTip(tt, mt.key)
          local all = table.concat(tt.lines, " | ")
          ck(all:find("Used in: ", 1, true) or all:find("No profession uses it.", 1, true), "who uses it: " .. mt.key)
          ck(#tt.lines >= 4, "a good's tooltip has its lines: " .. all)
          if MN.SellSecs(mt.key) > 0 then ck(all:find("Gilly pays ", 1, true), "and its price: " .. all) end
          for _, l in ipairs(tt.lines) do ck(not l:find("!", 1, true) and not l:find("\226\128\148", 1, true), "plain: " .. l) end
        end
        U.Landed("mn_coal", 2); frame(0.05)
        local s = v.haulSlots[1]
        tt.lines = {}
        s.scripts.OnEnter(s)
        ck(GameTooltip ~= nil, "the haul slot has a tooltip")
      end

      ------------------------------------------------ 6. the Pick Ladder: the extras once they apply
      do
        sv.up.pick = 1; sv.camp.anvil = 0
        sv.mastery = {}
        m:Teleport(MN.SURFACE, MN.GILLY_STAND); run(0.2)
        U.OpenGilly("pick"); run(0.1)
        local L = v.gilly.ladder
        ck(not L.mastery.title:IsShown() and not L.stars.title:IsShown() and not L.finBtn:IsShown(), "a new pick: no Mastery, Forge Stars or finish")
        local ny
        local sp = L.next.title.SetPoint
        L.next.title.SetPoint = function(self, a, x, y) ny = y; return sp(self, a, x, y) end
        U.RefreshGilly()
        ck(ny and ny > -250, "the milestones move up into their room: " .. tostring(ny))
        sv.up.pick = 2
        U.RefreshGilly()
        ck(L.mastery.title:IsShown() and L.mBar:IsShown() and not L.stars.title:IsShown(), "with the Miner's Pick: Mastery")
        sv.camp.anvil = 1
        U.RefreshGilly()
        ck(L.stars.title:IsShown() and L.finBtn:IsShown() and ny == -250 + (L.open.journal and 0 or 36), "with the Deep Anvil: the Forge Stars, and the sections where they were: " .. tostring(ny))
        L.next.title.SetPoint = sp
        sv.camp.anvil = 0; sv.up.pick = 1
        U.CloseGilly()
      end

      ------------------------------------------------ 7. no frames once built, no garbage standing, no Smelter or Workshop shown
      do
        U.OpenGoals(); U.CloseGoals(); U.OpenHow(); U.CloseHow(); U.OpenMake("all"); U.CloseCamp()
        for _ = 1, 5 do frame(0.05) end
        local n0 = #_frames
        U.OpenGoals(); U.CloseGoals(); U.OpenHow(); U.CloseHow(); U.OpenMake("goal"); U.OpenCamp("build"); U.CloseCamp()
        v.panelDirty = true; for _ = 1, 10 do frame(0.05) end
        ck(#_frames == n0, "the goal card, All goals, How it works and the Make list make no frames once built: " .. (#_frames - n0))
        m:Teleport(MN.SURFACE, 1)
        for _ = 1, 20 do frame(0.05) end
        collectgarbage("collect")
        local kb0 = collectgarbage("count")
        for _ = 1, 100 do frame(0.033) end
        local kb1 = collectgarbage("count")
        ck(kb1 - kb0 < 0.5, string.format("a standing cat with the goal card makes no garbage: %.2f KB", kb1 - kb0))
        U.OpenMake("all")
        for _, b in ipairs(v.camp.tabs) do ck(not (b:GetText() or ""):find("Smelter", 1, true), "no Smelter on the Make list") end
        for _, rw in ipairs(v.camp.rows) do
          if rw:IsShown() then
            for _, fs in ipairs({ rw.name, rw.sub, rw.line, rw.station }) do ck(not (fs:GetText() or ""):find("Smelter", 1, true), "no Smelter in a row: " .. tostring(fs:GetText())) end
          end
        end
        ck(T:TestBoost("minemakeopen") and v.campShown and v.camp.mode == "make", "boost: the Make list")
        U.CloseCamp()
      end
      -- (M5 review) every goal on the road, a Deep's long names and four-figure counts too: each row's line and count
      -- fit side by side (a long line drops its verb, then both go a size smaller)
      do
        local up0, camp0, first0 = sv.up.pick, {}, sv.first
        for k, n in pairs(sv.camp) do camp0[k] = n end
        sv.first = { done = true }
        sv.up.pick = 1
        for k in pairs(sv.camp) do sv.camp[k] = (k == "home") and 1 or 0 end
        local seen, small9 = 0, 0
        -- (the game's numbers have commas: "2,070 / 2,070")
        local bul0 = BreakUpLargeNumbers
        BreakUpLargeNumbers = function(x)
          local t, k = tostring(x)
          repeat t, k = t:gsub("^(-?%d+)(%d%d%d)", "%1,%2") until k == 0
          return t
        end
        for _ = 1, 32 do
          local name, _, kind, pkey, steps, n = MN.GoalSteps(T, sv)
          if not kind then break end
          for i = 1, n do if steps[i].need then mats()[steps[i].key or "x"] = steps[i].need end end
          T:ProfState().gold = 1e9
          v.panelDirty = true; U.RefreshGoal()
          for i, gr in ipairs(G.rows) do
            if gr:IsShown() and not gr.more and gr.step then
              seen = seen + 1
              local sc = (gr.size or 10) / 12
              if gr.size == 9 then small9 = small9 + 1 end
              local ct = gr.count:GetText() or ""
              local cw = U.EstW(ct, sc)
              local tw = gr.textW or 0
              local right = ct == "" and 194 or (194 - cw - 8)
              ck(U.EstW(gr.text:GetText() or "", sc) <= tw - 6 and 14 + tw <= right,
                name .. ": a row's line and count fit: " .. tostring(gr.text:GetText()) .. " | " .. ct .. " (" .. string.format("%.0f / %.0f", U.EstW(gr.text:GetText() or "", sc), tw) .. ")")
            end
          end
          local def = MN.PROJECTS[pkey]
          if kind == "pick" then sv.up.pick = def.pick else sv.camp[def.b.key] = def.lvl end
        end
        BreakUpLargeNumbers = bul0
        say("fitrows", seen .. " rows, " .. small9 .. " a size smaller")
        ck(seen > 60, "the rows of every goal were measured: " .. seen)
        clear()
        sv.up.pick, sv.first = up0, first0
        for k in pairs(sv.camp) do sv.camp[k] = camp0[k] or 0 end
        v.panelDirty = true; U.RefreshGoal()
      end
      v:Close()
      if #fails > 0 then return table.concat(fails, "\n") end
      return "ok\n" .. table.concat(_out, "\n")
    '''.replace("SEEDVAL", str(seed)))
    assert r.startswith("ok\n"), "mine goals:\n" + str(r)
    if os.environ.get("MINE_GOALS_SHOW"): print("\n".join(l for l in r.split("\n") if l.split("\t")[0] in ("readout", "garbage", "copperseen", "fitrows")))
    rows = [ln.split("\t", 1) for ln in r.split("\n")[1:]]
    seen = set()
    for kind, t in rows:
        seen.add(kind)
        if kind == "title":
            assert est_width(t) <= 166, "a goal's name fits the card's 166 px: %r is about %.0f" % (t, est_width(t))
        elif kind == "sub":
            # (a building's line too long for the card gives way to a shorter one; All goals has 306 px)
            assert est_width(t) * 10 / 12 <= 306, "a goal's line fits All goals: %r" % t
        elif kind == "subcard":
            assert est_width(t) * 9 / 12 <= 160, "a goal's line fits the card's 160 px: %r" % t
        elif kind == "step":
            assert est_width(t) * 10 / 12 <= 120, "a step's line fits 120 px: %r is about %.0f" % (t, est_width(t) * 10 / 12)
        elif kind == "where":
            assert est_width(t) * 8 / 12 <= 182, "a where line fits 182 px at 8 pt: %r is about %.0f" % (t, est_width(t) * 8 / 12)
        elif kind == "hud":
            assert est_width(t) * 10 / 12 <= 440, "the compact goal line fits 440 px: %r" % t
        elif kind == "roadnote":
            # one line of 272 px at 9 pt, with a little room for the estimate
            assert est_width(t) * 9 / 12 <= 266, "a road row's note fits 272 px at 9 pt: %r is about %.0f" % (t, est_width(t) * 9 / 12)
        elif kind == "road":
            assert est_width(t) * 10 / 12 <= 270, "a road row's name fits: %r" % t
        elif kind == "how":
            # four lines of 266 px in the small font (a part has 88 px: its name and 71 px under it), with room for where
            # the wrap falls
            assert est_width(t) * 10 / 12 <= 4 * 266 - 40, "a How it works part fits four lines: %r is about %.0f" % (t, est_width(t) * 10 / 12)
    for k in ("title", "sub", "step", "where", "hud", "road", "roadnote", "how", "readout"):
        assert k in seen, "measured: " + k
    # plain player text: no exclamation marks or em dashes, test mode never named, no "Workshop" or "Smelter" shown
    for name in ("MineGoals.lua", "UI_MineGoals.lua", "UI_MineCamp.lua", "UI_MinePanel.lua"):
        text = open(os.path.join(ROOT, name), encoding="utf-8").read()
        assert "\u2014" not in text, name + " has an em dash"
        for line in text.split("\n"):
            code = line.split("--", 1)[0]
            for s in re.findall(r'"((?:[^"\\]|\\.)*)"', code):
                assert "!" not in s, name + ": exclamation mark in " + s
                assert "test mode" not in s.lower(), name + ": names test mode: " + s
                assert "Workshop" not in s, name + ": Workshop is Workshop.lua's name: " + s
                if name != "MineGoals.lua":
                    assert "Smelter" not in s, name + ": the player never sees Smelter: " + s
    # a mine saved by the released 1.9.0 code that opened the burrow's chest and has no Clay Furnace
    # (tools/tests/make_mine_190_chest_save.py): First steps start with the chest ticked (it never comes back), and finish
    fx = open(os.path.join(ROOT, "tools", "tests", "fixtures", "mine_190_chest_save.lua"), encoding="utf-8").read()
    C = load_addon(login=False)
    C.execute("math.randomseed(%d)" % seed)
    C.execute("_fx = assert(loadstring(%r))()" % fx)
    C.execute("TapCatForeverDB = { mine = _fx.mine }")
    C.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    r3 = C.execute(r'''
      local T = TapCatForever
      local MN = T.MINE
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      T.db.ui.testMode = true
      local mats = T:ProfState().mats
      for k, n in pairs(_fx.mats) do mats[k] = n end
      local sv = T:MineState()
      local m = T:Miner()
      local f = MN.FirstState(sv)
      ck(sv.stats.chests == 1 and sv.camp.smelter == 0, "the 1.9.0 save: the chest opened, no Clay Furnace")
      ck(MN.FirstActive(sv) and not f.old, "First steps start")
      ck(f.chest and MN.FirstCheck(T, sv, 3), "the burrow's chest, opened in 1.9.0, is ticked")
      ck(MN.FirstDone(T, sv) == 2, "two of six done (it dug, and opened the chest): " .. MN.FirstDone(T, sv))
      -- the rest, and they end
      m:Emit("drop", m.r, m.c, "mn_copper", 5)
      m:Emit("place", m.r, m.c, "candle")
      local coins0 = T.db.coins or 0
      m:Teleport(8, MN.MOUTH_COL); m:GoUp()
      local lv = MN.CAMP_BY_KEY.smelter.levels[1]
      for k, n in pairs(lv.cost) do mats[k] = n end
      local _, done = T:MineHandIn(lv.pkey)
      ck(done and f.done and (T.db.coins or 0) == coins0 + 1000, "First steps end with the Clay Furnace: " .. ((T.db.coins or 0) - coins0))
      local _, _, kind = MN.GoalSteps(T, sv)
      ck(kind == "pick", "and the goal card moves on to the Miner's Pick: " .. tostring(kind))
      -- First steps again: the chest that never comes back is ticked again
      ck(T:TestBoost("minefirstagain") and MN.FirstState(sv).chest == true and MN.FirstCheck(T, sv, 3), "First steps again keep the opened chest ticked")
      if #fails > 0 then return table.concat(fails, "\n") end
      return "ok"
    ''')
    assert r3 == "ok", "mine goals, a 1.9.0 mine with the burrow's chest opened:\n" + str(r3)
    print("mine goals (First steps and their TapCoins once, older mines, the save; the goal as steps; the goal card; Show me never moving the cat; "
          "All goals and the compact goal line; How it works once; the tool row's names; Below in the readout; every good's tooltip; "
          "the Pick Ladder's extras; no frames, no garbage; plain text): all checks passed")
