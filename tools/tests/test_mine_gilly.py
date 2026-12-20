# 1.9.1 the mine redesign, M3 (notes/1.9.1/mine_redesign.md): Gilly, the Claim Trader, and the trip.
#   - the art: Gilly's stall and her purse bubble in camp_build.tga (her cap well inside its cell)
#   - the trip: Go up, Back to the face and a ride are instant (no path needed, so a walled-in cat is never stuck); Go up
#     notes the face and ends at her stall; on screen a fade to black (UM.FADE) and back, the cat moved at full black, no
#     clicks through it, her card after it; closing the mine mid-trip finishes it
#   - her stall: on the grass east of the mine mouth from the first minute, the decor slots east of it, the purse while the
#     cat carries goods she buys, the readout, a click opens her card
#   - her card: only up top; Sell (every good, price, Keep from the next pick and upgrades plus 20 Dirt, Sell, Sell all that
#     never sells a Keep), Picks and upgrades (the next pick down to the ore, where each good is found, Smelt and make, the
#     upgrades), Your pick (the Pick Ladder), What the mine gives; the camp card without picks, upgrades or the ladder
#   - Smelt and make: smelts the bars from the ore (chains too: Iron Bars before Steel), hands in, makes the pick; a missing
#     station stops it; the preview changes nothing
#   - the side panel: NEXT's pick takes the cat up from below; the panel's pick opens Your pick
#   - the one-time card for an account that dug before 1.9.1: once, Go up from it; never for a new mine
#   - a 1.9.0 save loads with everything kept (tools/tests/fixtures/mine_190_save.lua, made by the released 1.9.0 code with
#     tools/tests/make_mine_190_save.py): the camp, the parts handed in, the decor, the Keep, the face, tunnels and lamps; the
#     moved card once; her picks count what was handed in
#   - every line fits (measured), no frames made once built, no garbage standing by the stall with the purse up, the boosts,
#     plain player text
import os, re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")


def check(seed, load_addon):
    from PIL import Image
    camp = Image.open(os.path.join(ROOT, "Art", "mine", "camp_build.tga")).convert("RGBA")
    assert camp.size == (512, 1024)
    for i, name in ((26, "gilly"), (27, "purse")):
        cell = camp.crop(((i % 4) * 128, (i // 4) * 128, (i % 4) * 128 + 128, (i // 4) * 128 + 128))
        bb = cell.getbbox()
        assert bb and cell.split()[3].getextrema()[1] > 200, "camp_build.tga's %s cell is drawn" % name
        assert bb[1] >= 2 and bb[0] >= 1 and bb[2] <= 127, "the %s cell keeps inside its cell (nothing cut off): %r" % (name, bb)
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local MN, U = T.MINE, T.UI.MINE
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local _out = {}
      local function say(kind, t) if t and t ~= "" then _out[#_out + 1] = kind .. "\t" .. t end end
      T.db.ui.testMode = true
      T:SetClass("MAGE")
      T:ProfState().gold = 1e12   -- (1.9.1, M4) builds and upgrades take Trade Gold too
      T.db.mine = MN.SaveDefaults(SEEDVAL)
      T:MineForget()
      local sv = T:MineState()
      local m = T:Miner()
      local cl = m.claim
      local function mats() return T:ProfState().mats end
      local function clear() for k in pairs(mats()) do if MN.MAT[k] or MN.DeepOf(k) then mats()[k] = nil end end end
      local function dig(r, c) if MN.Diggable(cl:Cell(r, c)) then cl:SetDug(r, c, true); cl:SetItem(r, c, nil) end end
      -- the mock's buttons keep no enabled state: these do
      local function watchEn(b)
        b.en = true
        b.SetEnabled = function(self, e) self.en = e and true or false end
        b.IsEnabled = function(self) return self.en end
      end
      clear()

      ------------------------------------------------ 1. the trip in the rules: instant, the face noted, no path needed
      ck(MN.GILLY_STAND == MN.GILLY_COL - 1 and U.SlotCol(1) > MN.GILLY_COL + 1, "her stand beside her stall, the decor slots past it")
      ck(sv.tips and sv.tips.gilly and not MN.GillyMovedDue(sv), "a new mine never sees the moved card")
      for r = 0, 30 do dig(r, 0); cl:SetLadder(r, 0, true) end
      m:Teleport(30, 0)
      ck(m:GoUp() and m.r == MN.SURFACE and m.c == MN.GILLY_STAND and not m.moving and not m.travel, "Go up: at her stall at once")
      ck(sv.face and sv.face[1] == 30 and sv.face[2] == 0, "the face noted")
      ck(m:BackToFace() and m.r == 30 and m.c == 0 and not m.moving, "Back to the face: there at once")
      ck(m:Ride("up") and m.r == MN.SURFACE and m.c == MN.GILLY_STAND, "a ride up")
      ck(m:Ride("face") and m.r == 30, "and back")
      -- walled in, far from any tunnel: Go up needs no path
      local far = 3000
      m:Teleport(200, far)
      ck(m:GoUp() and m.r == MN.SURFACE and m.c == MN.GILLY_STAND, "a cat walled in deep down goes up all the same")
      ck(sv.face[1] == 200 and sv.face[2] == far, "and its face is where it was")
      m:Teleport(30, 0)

      ------------------------------------------------ 2. where goods are found, the Keep amounts
      ck(MN.GoodWhere("mn_bar_bronze") == "Made at the Clay Furnace: 1 Copper Bar and 1 Tin Bar make 2 Bronze Bars", "bars: " .. MN.GoodWhere("mn_bar_bronze"))
      ck(MN.GoodWhere("mn_rough"):find("^Dug in the Copper Seams") or MN.GoodWhere("mn_rough"):find("^Dug mostly in the Copper Seams"), "Rough Stone: " .. MN.GoodWhere("mn_rough"))
      ck(MN.GoodWhere("mn_tin"):find("Deadmines", 1, true) and MN.GoodWhere("mn_tin"):find("Copper Seams", 1, true), "Tin Ore: " .. MN.GoodWhere("mn_tin"))
      for _, mt in ipairs(MN.MATS) do
        local w = MN.GoodWhere(mt.key)
        ck(w ~= "", "every good says where it comes from: " .. mt.key)
        say("where", w)
      end
      for k = 1, 12 do say("where", MN.GoodWhere(MN.DeepMatKey(k, "ore"))); say("where", MN.GoodWhere(MN.DeepMatKey(k, "bar"))); say("where", MN.GoodWhere(MN.DeepMatKey(k, "stone"))) end
      clear()
      -- (1.9.1 review) the goal card's goal is kept too (here First steps' Clay Furnace), on top of the next pick and upgrades
      local gn = {}
      for k2, n2 in pairs(MN.GoalNeeds(T, sv)) do gn[k2] = n2 end
      local gname = MN.CAMP_BY_KEY.smelter.levels[1].name
      local keep, why = T:MineKeepNeeds()
      ck(next(gn) ~= nil, "First steps: the Clay Furnace's goods are the goal's")
      ck(keep.mn_rough == 120 + 100 + (gn.mn_rough or 0) and why.mn_rough == "Miner's Pick", "Rough Stone kept for the Miner's Pick, the Whetstone and the goal: " .. tostring(keep.mn_rough))
      ck(keep.mn_copper == 80 + 60 + (gn.mn_copper or 0) and keep.mn_tin == 80 + 60 + (gn.mn_tin or 0) and why.mn_copper == "Miner's Pick", "the ore for its Bronze Bars and the Strong Haft's: " .. tostring(keep.mn_copper))
      ck(keep.mn_dirt == math.max(20, gn.mn_dirt or 0), "Dirt to fill holes, or the goal's")
      ck(keep.mn_glass == 30 and why.mn_glass == "Helmet Lamp", "the next Helmet Lamp's Glass")
      for k2, n2 in pairs(gn) do
        if MN.MAT[k2] then ck((keep[k2] or 0) >= n2 and why[k2], "the goal's goods are kept: " .. k2 .. " " .. tostring(keep[k2]) .. " / " .. n2 .. " for " .. tostring(why[k2])) end
      end
      if gn.mn_clay then ck(why.mn_clay == gname, "a good only the goal needs is kept for it: " .. tostring(why.mn_clay)) end
      mats().mn_copper, mats().mn_rough, mats().mn_dirt, mats().mn_clay = 160, 50, 25, 30
      local function left(k2, have) return math.max(0, have - keep[k2]) end
      ck(T:MineSellCount("mn_copper") == left("mn_copper", 160) and T:MineSellCount("mn_rough") == 0 and T:MineSellCount("mn_dirt") == left("mn_dirt", 25)
        and T:MineSellCount("mn_clay") == math.max(0, 30 - (keep.mn_clay or 0)),
        "Sell sells all but the Keep: " .. T:MineSellCount("mn_copper") .. " " .. T:MineSellCount("mn_dirt"))
      mats().mn_dirt = 1025
      T:MineSetKeep("mn_copper", 95)
      ck(T:MineKeepNow("mn_copper") == 95 and select(3, T:MineKeepNow("mn_copper")), "a Keep the player sets wins")
      T:MineSellLeftovers()
      ck(mats().mn_copper >= 95 and mats().mn_rough == 50 and mats().mn_dirt >= 20 and mats().mn_dirt < 1025,
        "Sell all leftovers never sells a Keep: " .. tostring(mats().mn_copper) .. " " .. tostring(mats().mn_dirt))
      sv.keep = nil

      ------------------------------------------------ 3. Smelt and make
      clear()
      mats().mn_copper, mats().mn_tin, mats().mn_rough = 80, 80, 120
      local made, could, left, why0 = MN.SmeltPreview(T, sv, MN.PICKS[2].pkey)
      ck(why0 and why0:find("Clay Furnace", 1, true) and mats().mn_copper == 80, "no Clay Furnace: nothing made, the Bag as it was: " .. tostring(why0))
      local n0, h0, d0, w0 = T:MineSmeltAndMake(MN.PICKS[2].pkey)
      ck(n0 == 0 and not d0 and w0 and w0:find("Clay Furnace", 1, true), "Smelt and make says what comes first")
      sv.camp.smelter = 1
      made, could, left = MN.SmeltPreview(T, sv, MN.PICKS[2].pkey)
      ck(made == 80 + 80 + 160 and could == left and left == 280 and mats().mn_copper == 80 and not mats().mn_bar_bronze, "the preview: every bar from the ore, nothing changed: " .. made .. " " .. could .. "/" .. left)
      local n1, h1, d1 = T:MineSmeltAndMake(MN.PICKS[2].pkey)
      ck(d1 and sv.up.pick == 2 and (mats().mn_copper or 0) == 0 and (mats().mn_bar_bronze or 0) == 0 and (mats().mn_rough or 0) == 0, "one click: the bars smelted and the Miner's Pick made")
      -- in parts: half the ore, then the rest from another cat
      T:TestBoost("minecampall")
      clear()
      mats().mn_iron, mats().mn_coal, mats().mn_coarse = 700, 215, 540
      local n2, h2, d2 = T:MineSmeltAndMake(MN.PICKS[3].pkey)
      ck(not d2 and h2 > 0 and MN.Paid(sv, MN.PICKS[3].pkey, "mn_bar_steel") == 215 and MN.Paid(sv, MN.PICKS[3].pkey, "mn_bar_iron") == 700 - 215,
        "Iron Bars made before the Steel that takes them, and handed in: " .. MN.Paid(sv, MN.PICKS[3].pkey, "mn_bar_iron"))
      T:SetClass("WARRIOR")
      T:ProfState().gold = 1e12   -- (1.9.1, M4) builds and upgrades take Trade Gold too
      clear()
      mats().mn_iron = 1200
      local _, _, d3 = T:MineSmeltAndMake(MN.PICKS[3].pkey)
      ck(d3 and sv.up.pick == 3 and (mats().mn_iron or 0) == 485 and (mats().mn_bar_iron or 0) == 0, "another cat brings the rest: the Tunneler's Pick, only what it needs smelted: " .. tostring(mats().mn_iron))
      T:SetClass("MAGE")
      T:ProfState().gold = 1e12   -- (1.9.1, M4) builds and upgrades take Trade Gold too
      -- an upgrade the same way
      clear()
      mats().mn_copper, mats().mn_tin = 60, 60
      local _, _, d4 = T:MineSmeltAndMake(MN.UPGRADE_BY_KEY.haft.pkeys[1])
      ck(d4 and sv.up.haft == 1, "Make on an upgrade smelts its bars too")
      T:TestBoost("minecampreset")
      sv.up.pick, sv.up.haft = 1, 0
      clear()

      ------------------------------------------------ 4. on screen: her stall, the purse, the readout
      m:Teleport(MN.SURFACE, 0)
      T:OpenMine()
      local v = U.v
      local function frame(e) _clock = _clock + e; v.scripts.OnUpdate(v, e) end
      local function run(sec) for _ = 1, math.floor(sec / 0.05 + 0.5) do frame(0.05) end end
      run(0.3)
      local s = v.campSurf
      ck(s.gilly:IsShown() and not s.purse:IsShown(), "her stall on the grass, no purse with nothing to sell")
      mats().mn_dirt = 5000
      v.gillyBagDirty = true
      run(0.1)
      ck(s.purse:IsShown(), "the purse once the cat carries goods she buys")
      ck((U.CampReadout(-1, MN.GILLY_COL) or ""):find("^Gilly, the Claim Trader"), "her readout")
      say("readout", U.CampReadout(-1, MN.GILLY_COL))
      mats().mn_dirt = nil
      T.mineCampRev = (T.mineCampRev or 0) + 1
      run(0.1)
      ck(not s.purse:IsShown(), "and none once it sold them")
      say("readout", U.CampReadout(-1, MN.GILLY_COL))
      ck(U.CampClick(-2, MN.GILLY_COL, "left") and v.gillyShown, "a click on her stall opens her card")
      ck(not v.wherePlate:IsShown() and U.HintNow(v, m) == "", "the layer's plate and the hint step aside under her card")
      U.CloseGilly()
      ck(v.wherePlate:IsShown(), "and come back when it closes")
      U.OpenCamp()
      ck(not v.wherePlate:IsShown(), "under the camp card too")
      U.CloseCamp()
      ck(v.wherePlate:IsShown(), "and back")

      ------------------------------------------------ 5. the trip on screen
      m:Teleport(30, 0); run(0.2)
      ck(not U.OpenGilly("sell") and not v.gillyShown, "her card never opens from below")
      v.btnCamp.scripts.OnClick(v.btnCamp)
      ck(v.tripPhase == "out" and v.fade:IsShown() and m.r == 30, "Go up: the fade starts, the cat still below")
      local b0 = sv.stats.blocks
      U.CursorCell = function() return 31, 0, true end
      v.hit.scripts.OnMouseDown(v.hit, "LeftButton")
      ck(not m.swinging and sv.stats.blocks == b0, "no clicks through the fade")
      run(0.25)
      ck(v.tripPhase == "out" and m.r == 30 and v.tripT >= 0.2, "near black, still below: " .. tostring(v.tripT))
      run(0.1)
      ck(v.tripPhase == "in" and m.r == MN.SURFACE and m.c == MN.GILLY_STAND, "at full black the cat is up")
      ck(not v.gillyShown, "her card waits for the screen")
      run(0.35)
      ck(v.tripPhase == nil and not v.fade:IsShown() and v.gillyShown, "the screen is back and her card is open")
      ck(U.FADE >= 0.25 and U.FADE <= 0.35, "about 0.3 s each way")
      U.CloseGilly()
      v.btnFace.scripts.OnClick(v.btnFace)
      run(0.7)
      ck(m.r == 30 and m.c == 0 and v.tripPhase == nil, "Back to the face, the same way")
      -- the view closes mid-trip: the cat is where it was going
      U.GoUp()
      run(0.1)
      v:Close()
      ck(m.r == MN.SURFACE and v.tripPhase == nil and not v.fade:IsShown(), "closed mid-trip: the cat is up, the fade gone")
      T:OpenMine(); run(0.2)
      ck(not v.gillyShown, "and no card left over")
      m:BackToFace(); run(0.2)

      ------------------------------------------------ 6. her card
      local g = v.gilly
      local G = v.goal
      watchEn(G.act); watchEn(g.pick.btn); watchEn(g.ups[1].btn)
      for _, row in ipairs(g.rows) do watchEn(row.sell) end
      -- (1.9.1, M5) the goal card: the pick from below takes the cat up
      sv.camp.smelter = 1
      MN.FirstState(sv).done = true
      v.panelDirty = true; run(0.1)
      ck(G.title:GetText() == "Miner's Pick" and G.act:GetText() == "Go up" and G.act:IsEnabled(), "the goal card's pick from below: Go up")
      G.act.scripts.OnClick(G.act)
      run(0.7)
      ck(v.gillyShown and g.tab == "picks" and m.r == MN.SURFACE, "it takes the cat up to her picks")
      v.panelDirty = true; run(0.1)
      ck(G.act:GetText() == "See Gilly", "up top it opens her card: " .. tostring(G.act:GetText()))
      -- Picks and upgrades
      clear()
      mats().mn_copper, mats().mn_tin, mats().mn_rough = 64, 6, 45
      U.GillyTab("picks")
      local P = g.pick
      ck(P.title:GetText() == "Next: Miner's Pick", "the next pick: " .. tostring(P.title:GetText()))
      local rows = {}
      for _, row in ipairs(P.rows) do if row.bar:IsShown() then rows[#rows + 1] = row.bar.text:GetText() .. "|" .. row.bar.count:GetText() .. "|" .. row.where:GetText() end end
      local all = table.concat(rows, "\n")
      ck(all:find("120 Rough Stone|45 / 120|Dug", 1, true) and all:find("160 Bronze Bars|0 / 160|Made at the Clay Furnace", 1, true), "its cost with where each is found:\n" .. all)
      ck(all:find("Tin Ore (dug) to make them|6 / 80", 1, true) and all:find("Copper Ore (dug) to make them|64 / 80", 1, true), "down to the ore:\n" .. all)
      ck(P.btn:IsEnabled() and P.btn:GetText() == "Smelt and hand in", "Smelt and hand in while short: " .. tostring(P.btn:GetText()))
      -- (M3 review) every good still to dig, not the first one only (names alone when the counts would not fit)
      ck(P.short:GetText() == "Still to dig: 75 Rough Stone, 16 Copper Ore and 74 Tin Ore.", "every good still to dig: " .. tostring(P.short:GetText()))
      say("about", P.short:GetText())
      P.btn.scripts.OnClick(P.btn)
      ck(MN.Paid(sv, MN.PICKS[2].pkey, "mn_bar_bronze") == 12 and MN.Paid(sv, MN.PICKS[2].pkey, "mn_rough") == 45 and sv.up.pick == 1,
        "the bars it could make, handed in: " .. tostring(g.status:GetText()))
      ck((g.status:GetText() or ""):find("^Made 82 goods, handed in 57%. Still to come: 75 Rough Stone and 148 Bronze Bars%.$"), "it says so: " .. tostring(g.status:GetText()))
      say("status", g.status:GetText())
      ck(g.ups[1].name:GetText():find("^Whetstone 0 of 5") and g.ups[2].name:GetText():find("^Helmet Lamp 0 of 3") and g.ups[3].name:GetText():find("^Strong Haft 0 of 3"), "the three upgrades")
      ck(g.ups[1].line:GetText():find("^Needs the Mason's Bench") and not g.ups[1].btn:IsEnabled(), "an upgrade waits for its station")
      -- Sell
      clear()
      mats().mn_dirt, mats().mn_clay, mats().mn_copper, mats().mn_malachite = 140, 32, 64, 2
      U.GillyTab("sell")
      local byKey = {}
      for _, row in ipairs(g.rows) do if row:IsShown() then byKey[row.key] = row end end
      local dr = byKey.mn_dirt
      -- (M3 review) a build still asks for more Dirt than its Keep of 20: the row says Sell all keeps that
      ck(dr and dr.keepText:GetText() == "20" and (dr.sub:GetText() == "20 kept to fill holes" or (dr.sub:GetText() or ""):find("^[%d,]+ still needed later$"))
        and dr.sell:GetText() == "Sell 120", "Dirt: 20 kept to fill holes, Sell 120: " .. tostring(dr and dr.sub:GetText()))
      local cr = byKey.mn_copper
      local kn = T:MineKeepNeeds()
      ck(cr and cr.keepText:GetText() == tostring(kn.mn_copper) and kn.mn_copper > 64 and cr.sub:GetText() == "kept for the Miner's Pick" and not cr.sell:IsEnabled() and cr.sell:GetText() == "All kept",
        "Copper Ore kept for the Miner's Pick: " .. tostring(cr and cr.keepText:GetText()))
      ck(byKey.mn_clay.sell:GetText() == "Sell 32" and byKey.mn_clay.each:GetText() ~= "0", "Clay sells, with its price: " .. tostring(byKey.mn_clay.each:GetText()))
      byKey.mn_clay.more.scripts.OnClick(byKey.mn_clay.more)
      ck(T:MineKeep("mn_clay") == 5 and byKey.mn_clay.sell:GetText() == "Sell 27", "+ steps the Keep")
      byKey.mn_clay.less.scripts.OnClick(byKey.mn_clay.less)
      ck(T:MineKeep("mn_clay") == 0 and byKey.mn_clay.sell:GetText() == "Sell 32", "- steps it back")
      byKey.mn_copper.keep.scripts.OnClick(byKey.mn_copper.keep)
      ck(T:MineKeep("mn_copper") == nil, "a click on the Keep goes back to Gilly's")
      byKey.mn_clay.sell.scripts.OnClick(byKey.mn_clay.sell)
      ck((mats().mn_clay or 0) == 0 and (g.status:GetText() or ""):find("^Sold 32 Clay for "), "Sell: " .. tostring(g.status:GetText()))
      g.allBtn.scripts.OnClick(g.allBtn)
      ck(mats().mn_dirt >= 20 and mats().mn_dirt < 140 and mats().mn_copper == 64, "Sell all keeps every Keep: " .. tostring(mats().mn_dirt))
      say("status", g.status:GetText())
      -- What the mine gives, Your pick
      U.GillyTab("gives")
      ck(g.gives[1].title:GetText() == "Better picks" and g.gives[2].title:GetText():find("^Town bonus") and g.gives[7].title:GetText() == "For looks", "What the mine gives")
      U.GillyTab("pick")
      ck(g.ladder.frame:IsShown() and not g.sellPage:IsShown(), "Your pick: the Pick Ladder's page")
      -- (final review) the cat's Trade Gold under her tabs, on every page, following the income once a second
      do
        local ps = T:ProfState()
        local g0 = ps.gold
        ps.gold = 1234.6
        U.GillyTab("sell")
        ck(g.goldLabel:GetText() == "Your Trade Gold" and g.gold:GetText() == T.Commas(1234), "her card shows the cat's Trade Gold: " .. tostring(g.gold:GetText()))
        ps.gold = 45678
        run(1.2)
        ck(g.gold:GetText() == T.Commas(45678), "and follows it: " .. tostring(g.gold:GetText()))
        ck(U.GillyGoldText(2.5e9) == T.FormatBig(2.5e9) and U.GillyGoldText(0 / 0) == "0", "past a billion, short")
        say("gold", g.gold:GetText()); say("gold", U.GillyGoldText(999999999)); say("gold", U.GillyGoldText(1.234e300))
        ps.gold = g0
      end
      U.CloseGilly()

      ------------------------------------------------ 7. every line, measured in many states
      local function grab()
        for _, t in ipairs(U.GILLY_TABS) do
          U.OpenGilly(t.key)
          say("title", g.title:GetText()); say("sub", g.sub:GetText()); say("who", g.who:GetText())
          if t.key == "sell" then
            local list, n = U.SellList()
            for pg = 0, math.ceil(n / U.SELL_ROWS) - 1 do
              g.page = pg; U.RefreshGilly()
              for _, row in ipairs(g.rows) do
                if row:IsShown() then say("sname", row.name:GetText()); say("ssub", row.sub:GetText()); say("each", row.each:GetText()); say("btn", row.sell:GetText()); say("keep", row.keepText:GetText()) end
              end
            end
            say("all", g.allLine:GetText())
          elseif t.key == "picks" then
            say("ptitle", P.title:GetText()); say("pline", P.line:GetText()); say("about", P.about:GetText()); say(P.two and "about2" or "about", P.short:GetText())
            say("btn2", P.btn:GetText())
            for _, row in ipairs(P.rows) do if row.bar:IsShown() then say("bar", row.bar.text:GetText()); say("count", row.bar.count:GetText()); say("pwhere", row.where:GetText()) end end
            for _, r in ipairs(g.ups) do say("uname", r.name:GetText()); say("uline", r.line:GetText()) end
            say("after", g.after:GetText())
          elseif t.key == "gives" then
            for _, x in ipairs(g.gives) do if x.title:IsShown() then say("gtitle", x.title:GetText()); say("gtext", x.text:GetText()) end end
          end
        end
        U.CloseGilly()
      end
      grab()
      sv.camp.smelter = 1; grab()
      for _, x in ipairs(MN.MATS) do mats()[x.key] = 123456 end
      T:TestBoost("minecampall"); grab()
      for pick = 2, 9 do sv.up.pick = pick; sv.up.whet = 2; sv.up.lamp = math.min(3, pick - 1); sv.up.haft = math.min(3, pick - 2); grab() end
      clear()
      for _, k in ipairs({ 9 + 37, 9 + 300, 9 + 1999 }) do sv.up.pick = k; grab() end
      sv.up.pick, sv.up.whet, sv.up.lamp, sv.up.haft = 1, 0, 0, 0
      T:TestBoost("minecampreset")
      for _, t in ipairs(U.GILLY_TABS) do say("tab", t.name) end

      ------------------------------------------------ 8. the camp card keeps its own ((1.9.1, M5) the Camp board and the Make list)
      local ckeys = {}
      for _, t in ipairs(U.CAMP_TABS) do ckeys[#ckeys + 1] = t.key end
      for _, t in ipairs(U.MAKE_FILTERS) do ckeys[#ckeys + 1] = t.key end
      ck(table.concat(ckeys, ",") == "build,decor,all,smelter,kiln,mason,goal", "the camp card: " .. table.concat(ckeys, ","))

      ------------------------------------------------ 9. the moved card, once, for an account that dug before
      v:Close()
      sv.tips.gilly = nil
      sv.stats.blocks = 50
      ck(MN.GillyMovedDue(sv), "a mine that dug before Gilly came: the card is due")
      m:Teleport(30, 0)
      T:OpenMine(); run(0.1)
      ck(v.movedShown and v.moved.frame:IsShown() and sv.tips.gilly, "it shows when the mine opens, and is seen")
      say("moved", v.moved.title:GetText()); say("movedline", v.moved.line1:GetText()); say("movedline", v.moved.line2:GetText())
      v.hit.scripts.OnMouseDown(v.hit, "LeftButton")
      ck(not m.swinging, "no clicks through it")
      v.moved.up.scripts.OnClick(v.moved.up)
      run(0.7)
      ck(not v.movedShown and v.gillyShown and g.tab == "picks" and m.r == MN.SURFACE, "Go up on it: up to her picks")
      U.CloseGilly()
      v:Close(); T:OpenMine(); run(0.1)
      ck(not v.movedShown, "never again")
      v:Close()
      local fresh = MN.SaveDefaults(5)
      fresh.tips = nil
      ck(not MN.GillyMovedDue(fresh), "a mine that never dug has nothing to be told")

      ------------------------------------------------ 10. compact
      T:ToggleWindow(); if not T.window:IsShown() then T:ToggleWindow() end
      T.window:SetCompact(true)
      m:Teleport(MN.SURFACE, MN.GILLY_STAND)
      T:OpenMine(); run(0.1)
      ck(U.OpenGilly("sell") and v.compact and g.frame:IsShown(), "her card in the compact window, over the playfield")
      U.CloseGilly()
      T.window:SetCompact(false)

      ------------------------------------------------ 10b. the M3 review
      do
        -- a shaft dug under her stand: Go up lands on held-up grass beside it, and her card opens
        clear()
        for r = 0, 6 do dig(r, MN.GILLY_STAND) end
        m:Teleport(30, 0)
        U.GoUp("picks"); run(0.8)
        ck(m.r == MN.SURFACE and m:Supported(m.r, m.c) and math.abs(m.c - MN.GILLY_STAND) <= 1 and v.gillyShown,
          "a shaft under her stand: the cat stands beside it and her card opens: " .. m.r .. "," .. m.c)
        U.CloseGilly()
        m:Teleport(MN.SURFACE, 12); run(0.1)
        U.VisitGilly("sell"); run(3)
        ck(m.r == MN.SURFACE and v.gillyShown, "from the grass she is walked to, not the shaft: " .. m.r .. "," .. m.c)
        U.CloseGilly()
        for r = 0, 6 do cl:SetLadder(r, MN.GILLY_STAND, true) end
        -- Your pick, up top: the layer of the face the cat went up from
        dig(60, 0); m:Teleport(60, 0)
        local L = cl:LayerAt(m.r, m.c)
        U.GoUp("pick"); run(0.8)
        ck(L >= 2 and (g.ladder.mastery.title:GetText() or ""):find(MN.MasteryName(L), 1, true), "Your pick up top: the face's Mastery: " .. tostring(g.ladder.mastery.title:GetText()))
        ck((g.ladder.pickLine1:GetText() or ""):find("^Power [%d%.,]+ at the face"), "and the power at the face: " .. tostring(g.ladder.pickLine1:GetText()))
        say("readout", g.ladder.pickLine1:GetText())
        -- a Deep pick: its ore on the list and in Still to dig
        clear()
        sv.up.pick = MN.NAMED_PICKS + 1
        U.GillyTab("picks")
        local np = MN.Pick(sv.up.pick + 1)
        local ore = MN.DeepMatKey(np.home - MN.NAMED, "ore")
        local oreName = MN.MatName(ore, 2)
        local txt = {}
        for _, row in ipairs(P.rows) do if row.bar:IsShown() then txt[#txt + 1] = row.bar.text:GetText() end end
        ck(table.concat(txt, "\n"):find(oreName .. " to make them", 1, true), "a Deep pick lists its ore: " .. table.concat(txt, " / "))
        ck((P.short:GetText() or ""):find((oreName:gsub(" %(dug%)", "")), 1, true), "and Still to dig names it: " .. tostring(P.short:GetText()))
        say(P.two and "about2" or "about", P.short:GetText())
        -- the Dwarven Pick: more goods than rows; the last row names the rest, the list scrolls, a click shows them
        clear()
        sv.up.pick = 3
        U.GillyTab("picks")
        ck(P.rowsN and P.rowsN > U.PICK_ROWS and P.vis == U.PICK_ROWS - 1, "a longer list: " .. tostring(P.rowsN))
        local last = P.rows[U.PICK_ROWS]
        ck(last.more == 1 and (last.bar.text:GetText() or ""):find("^%d+ more below: "), "its last row names the rest: " .. tostring(last.bar.text:GetText()))
        say("bar", last.bar.text:GetText()); say("pwhere", last.where:GetText())
        local seen = {}
        for _ = 1, P.rowsN do
          for i = 1, P.vis do seen[P.rows[i].bar.text:GetText()] = true end
          U.GillyScroll(1)
        end
        ck(P.off == P.rowsN - P.vis and last.more == -1 and (last.bar.text:GetText() or ""):find("^%d+ more above: "), "scrolled to the end: " .. tostring(last.bar.text:GetText()))
        say("bar", last.bar.text:GetText())
        ck(seen["   " .. MN.MatName("mn_iron", 2) .. " to make them"] and seen["   " .. MN.MatName("mn_coal", 2) .. " to make them"]
          and seen["   " .. MN.MatName("mn_bar_iron", 2) .. " to make them"], "every good comes into view")
        last.bar.scripts.OnMouseUp(last.bar)
        ck(P.off == 0, "a click on it goes back to the top")
        last.bar.scripts.OnMouseUp(last.bar)
        ck(P.off == P.rowsN - P.vis, "and to the rest")
        local st = P.short:GetText() or ""
        ck(st:find("Mithril Ore", 1, true) and st:find("Gold Ore", 1, true) and st:find("Heavy Stone", 1, true), "Still to dig names every good: " .. st)
        ck(P.two and (P.about:GetText() or "") == "", "a long list takes both lines beside the button: " .. st)
        say(P.two and "about2" or "about", st)
        sv.up.pick = 1
        U.CloseGilly()
        -- Sell: a row whose Keep is under what Sell all keeps says so
        clear()
        mats().mn_clay = 32
        U.OpenGilly("sell")
        local clay
        for _, row in ipairs(g.rows) do if row:IsShown() and row.key == "mn_clay" then clay = row end end
        ck(clay and clay.keepText:GetText() == "0" and (clay.sub:GetText() or ""):find("^32 still needed later"), "Clay a build still needs: " .. tostring(clay and clay.sub:GetText()))
        say("ssub", clay and clay.sub:GetText())
        U.CloseGilly()
        -- the purse looks again after a Keep change
        clear()
        mats().mn_dirt = 100
        v.gillyBagDirty = true; run(0.2)
        ck(v.gillyGoods, "Dirt to sell: the purse is up")
        U.OpenGilly("sell")
        local dirt
        for _, row in ipairs(g.rows) do if row:IsShown() and row.key == "mn_dirt" then dirt = row end end
        for _ = 1, 3 do dirt.more.scripts.OnClick(dirt.more) end
        U.CloseGilly(); run(0.2)
        ck(T:MineKeep("mn_dirt") >= 100 and not v.gillyGoods, "a Keep over all the Dirt: the purse goes: " .. tostring(T:MineKeep("mn_dirt")))
        sv.keep = nil
        v.gillyBagDirty = true; run(0.2)
        -- (1.9.1, M5) compact: the goal line opens All goals, whose button takes a pick to Gilly; the moved card names Make and
        -- Camp on the bar below, in both layouts
        T.window:SetCompact(true)
        clear()
        sv.camp.smelter = 1
        ck(select(3, MN.NextGoal(sv)) == "pick", "the next goal is the Miner's Pick")
        m:Teleport(30, 0); run(0.1)
        v.hudNextBtn.scripts.OnClick(v.hudNextBtn); run(0.1)
        ck(v.goalsShown and v.goals.act:IsShown() and v.goals.act:GetText() == "Go up", "compact: the goal line opens All goals, with Go up")
        v.goals.act.scripts.OnClick(v.goals.act); run(0.8)
        ck(v.gillyShown and g.tab == "picks" and m.r == MN.SURFACE and not v.goalsShown, "compact goal for a pick: up to her picks")
        U.CloseGilly()
        U.ShowMoved()
        ck((v.moved.line2:GetText() or ""):find("press Make or Camp on the bar below", 1, true), "the moved card in compact: " .. tostring(v.moved.line2:GetText()))
        say("movedline", v.moved.line2:GetText())
        U.HideMoved()
        T.window:SetCompact(false)
        U.ShowMoved()
        ck((v.moved.line2:GetText() or ""):find("press Make or Camp on the bar below", 1, true), "and in the full layout")
        U.HideMoved()
        sv.camp.smelter = 0
      end

      ------------------------------------------------ 11. no frames once built, no garbage by the stall with the purse up
      do
        mats().mn_dirt = 100000
        m:Teleport(MN.SURFACE, MN.GILLY_STAND)
        v.gillyBagDirty = true
        run(0.2)
        for _, t in ipairs(U.GILLY_TABS) do U.OpenGilly(t.key) end
        U.CloseGilly(); U.ShowMoved(); U.HideMoved()
        U.GoUp(); run(0.1)
        local n0 = #_frames
        for _, t in ipairs(U.GILLY_TABS) do U.OpenGilly(t.key) end
        U.CloseGilly(); U.ShowMoved(); U.HideMoved()
        m:Teleport(20, 0); U.GoUp(); run(0.8); U.CloseGilly()
        ck(#_frames == n0, "her card, the moved card and the trip make no frames once built: " .. (#_frames - n0))
        ck(s.purse:IsShown(), "the purse is up")
        run(0.5)
        collectgarbage("collect")
        local kb0 = collectgarbage("count")
        for _ = 1, 100 do frame(0.033) end
        local kb1 = collectgarbage("count")
        ck(kb1 - kb0 < 0.5, string.format("a cat standing by her stall with the purse up makes no garbage: %.2f KB", kb1 - kb0))
      end
      v:Close()

      ------------------------------------------------ 12. the boosts
      ck(T:TestBoost("minegillyopen") and U.v.gillyShown, "boost: her card")
      U.CloseGilly()
      ck(T:TestBoost("minegillymoved") and U.v.movedShown, "boost: the moved card")
      U.HideMoved()
      ck(T:TestBoost("minegillymovedagain") and sv.tips.gilly == nil, "boost: the moved card again next time")
      U.v:Close()

      if #fails > 0 then return table.concat(fails, "\n") end
      return "ok\n" .. table.concat(_out, "\n")
    '''.replace("SEEDVAL", str(seed)))
    assert r.startswith("ok\n"), "mine Gilly:\n" + str(r)
    import importlib, sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    est = importlib.import_module("test_harness").est_width
    # widths in px of the font each text is drawn in (GameFontNormal 12 is est's own size)
    room = {
        "title": (16, 420), "sub": (10, 504), "sname": (12, 178), "ssub": (9, 178), "each": (10, 54), "btn": (12, 78), "keep": (10, 44),
        "all": (10, 400), "ptitle": (16, 450), "pline": (10, 450), "about": (10, 350), "about2": (10, 350 * 1.7), "btn2": (12, 130 - 12), "bar": (9, 388),
        "count": (9, 90), "pwhere": (9, 488), "uname": (10, 276), "uline": (9, 380), "after": (10, 504), "gtitle": (12, 504),
        "gtext": (10, 504 * 3 * 0.92), "readout": (10, 628), "status": (10, 504), "tab": (10, 108), "gold": (12, 110), "moved": (12, 346),
        "movedline": (12, 346 * 3 * 0.92), "who": (10, 110 * 4 * 0.9), "where": (9, 488),
    }
    rows = [ln.split("\t", 1) for ln in r.split("\n")[1:] if "\t" in ln]
    seen = set()
    for kind, t in rows:
        seen.add(kind)
        for bad in ("!", "\u2014", "test mode"):
            assert bad not in t, "plain text on Gilly's card: %r" % t
        if kind in room:
            size, w = room[kind]
            # (1.9.1, M4) a texture (the Trade Gold coin) is about two wide letters, colour codes take no room
            got = est(re.sub(r"\|c[0-9a-fA-F]{8}|\|r", "", re.sub(r"\|T[^|]*\|t", "WW", t))) * size / 12
            assert got <= w, "Gilly's %s fits its %d px: %r is about %.0f" % (kind, w, t, got)
    assert {"title", "sname", "ssub", "bar", "pwhere", "uline", "gtext", "tab", "gold", "moved", "where", "status"} <= seen, seen
    for name in ("MineGilly.lua", "UI_MineGilly.lua", "tools/mine_gilly_art.py"):
        text = open(os.path.join(ROOT, name), encoding="utf-8").read()
        assert "\u2014" not in text, name + " has an em dash"
        if name.endswith(".lua"):
            for s in re.findall(r'"((?:[^"\\]|\\.)*)"', text):
                assert "!" not in s, name + ": exclamation mark in " + s
                assert "test mode" not in s.lower(), name + ": " + s
    # 13. a mine saved by the released 1.9.0 code (tools/tests/make_mine_190_save.py) loads with everything kept
    fx = open(os.path.join(ROOT, "tools", "tests", "fixtures", "mine_190_save.lua"), encoding="utf-8").read()
    C = load_addon(login=False)
    C.execute("math.randomseed(%d)" % seed)
    C.execute("_fx = assert(loadstring(%r))()" % fx)
    C.execute("TapCatForeverDB = { mine = _fx.mine }")
    C.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    r2 = C.execute(r'''
      local T = TapCatForever
      local MN, U = T.MINE, T.UI.MINE
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      T.db.ui.testMode = true
      local mats = T:ProfState().mats
      for k, n in pairs(_fx.mats) do mats[k] = n end
      local sv = T:MineState()
      local m = T:Miner()
      local cl = m.claim
      -- the save as 1.9.0 left it
      ck(sv.seed == 90190 and sv.up.pick == 1 and sv.up.whet == 1 and sv.stats.blocks == 41 and sv.stats.deepest == 26, "the seed, pick, Whetstone and stats")
      ck(sv.camp.smelter == 1 and sv.camp.kiln == 1 and sv.camp.mason == 0 and sv.camp.home == 1, "the camp's buildings")
      ck(MN.Paid(sv, "b:mason:1", "mn_rough") == 40 and MN.Paid(sv, MN.PICKS[2].pkey, "mn_bar_bronze") == 37 and MN.Paid(sv, MN.PICKS[2].pkey, "mn_rough") == 120,
        "the parts handed in toward the Mason's Bench and the Miner's Pick")
      ck(sv.slots[1] == "lamp_post" and MN.DecorOwned(sv, "lamp_post") == 1, "the Lamp Post in its slot")
      ck(T:MineKeep("mn_clay") == 50, "the player's own Keep")
      ck(m.r == 26 and m.c == 14 and sv.face[1] == 26 and sv.face[2] == 14, "the cat at its face")
      ck(cl:Dug(26, 14) and cl:Dug(10, 0) and cl:Ladder(10, 0) and cl:Item(26, 5) == "c" and cl:Item(26, 11) == "n", "the tunnels, ladders, the candle and the lantern")
      ck(sv.tips.dig and sv.tips.climb and sv.tips.gilly == nil and MN.GillyMovedDue(sv), "its tips, and the moved card due")
      -- opening the mine: the moved card, once
      T:OpenMine()
      local v = U.v
      local function run(sec) for _ = 1, math.floor(sec / 0.05 + 0.5) do _clock = _clock + 0.05; v.scripts.OnUpdate(v, 0.05) end end
      run(0.2)
      ck(v.movedShown and sv.tips.gilly and sv.tips.dig, "the moved card shows when the mine opens, seen at once, the other tips kept")
      v.moved.up.scripts.OnClick(v.moved.up)
      run(0.7)
      ck(m.r == MN.SURFACE and m.c == MN.GILLY_STAND and v.gillyShown and v.gilly.tab == "picks", "Go up on it: at her stall, her picks")
      local P = v.gilly.pick
      local rows = {}
      for _, row in ipairs(P.rows) do if row.bar:IsShown() then rows[#rows + 1] = row.bar.text:GetText() .. "|" .. row.bar.count:GetText() end end
      local all = table.concat(rows, "\n")
      ck(all:find("120 Rough Stone|120 / 120", 1, true) and all:find("160 Bronze Bars|37 / 160", 1, true), "her picks count what 1.9.0 handed in:\n" .. all)
      U.GillyTab("sell")
      local clay
      for _, row in ipairs(v.gilly.rows) do if row:IsShown() and row.key == "mn_clay" then clay = row end end
      ck(clay and clay.keepText:GetText() == "50" and clay.sell:GetText() == "Sell 30", "her Sell page keeps the player's Keep: " .. tostring(clay and clay.sell:GetText()))
      U.CloseGilly()
      ck(U.SlotCol(1) > MN.GILLY_COL and sv.slots[1] == "lamp_post", "the Lamp Post stands past her stall")
      v.btnFace.scripts.OnClick(v.btnFace)
      run(0.7)
      ck(m.r == 26 and m.c == 14, "Back to the face: where 1.9.0 left the cat")
      v:Close(); T:OpenMine(); run(0.2)
      ck(not v.movedShown, "the moved card never again")
      v:Close()
      return table.concat(fails, "\n")
    ''')
    assert r2 == "", "mine Gilly (a 1.9.0 save):\n" + str(r2)
    print("mine Gilly section (her art; the trip instant, the face, no path needed; where goods are found; Keep from the next pick "
          "and upgrades plus 20 Dirt, Sell all never sells a Keep; Smelt and make with chains and in parts; her stall, the purse, "
          "the readout; the fade and her card after it; NEXT and Your pick; Sell, Picks and upgrades, What the mine gives; the "
          "camp card's tabs; the moved card once; compact; every line measured; no frames or garbage; the boosts; plain text): "
          "all checks passed")
