# 1.9.0 the Fargodeep Claim, M3 (MineCamp.lua, UI_MineCamp.lua, UI_MineBag.lua): the camp and the upgrades.
#   - the costs are the design's: camp builds (7.5), picks (5), the Whetstone (40/80/120/160/200 of the
#     pick's home stone), the Helmet Lamp and the Strong Haft; the Home's slots are 4, 10 and 16
#   - builds, picks, upgrades and decor belong to the whole account: any cat hands in from its own Bag, in
#     parts, and another cat finishes it; a build waits for the level before it, a pick for its Smelter
#   - refining: one click makes one batch, Make all as many as the Bag allows, at the ratios of design 7.1
#     (ore one for one, Bronze 1 + 1 makes 2, Steel, Bricks 2 + 1 make 4, Glass 3 + 1 make 2, candles, Cut
#     Stone from 3 / 2 / 1, Mortar, Potting Soil, Iron Lantern, Glazed Tiles at the Kiln's level 2); a
#     station's recipes wait for its level; there is no Arcanite
#   - a new pick changes the hits at once and starts the Whetstone again (what was handed in toward it comes
#     back); the Helmet Lamp lights further, the Strong Haft swings faster, the Whetstone adds power
#   - decor: blueprints and station levels, made again and again up to its max, placed in the Home's slots,
#     taken down; the Miner's Statue is one of a kind and is the cat's own look, gilded
#   - Send to cat moves mine goods (only those) to another cat for free
#   - the Bag's Mine section: mine goods in their own tab, grouped Earth, Stone, Ore, Bars and goods, Gems,
#     each with a "Used for" line and Send; the picker sends all or half; the camp's small picture beside them
#   - the screen: the camp on the surface (buildings by level, decor, the statue), a click on a building
#     opens the camp card on it, Go to camp opens it, tabs, Hand in, Make, Make all, Place; the NEXT card
#     counts what was handed in and has its own Hand in; a cat idle by the fire naps
#   - save repair, the camp's test boosts and resets, no frame made or garbage left by the camp
import os, re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")


def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local MN, U = T.MINE, T.UI.MINE
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local printed = {}
      local print0 = T.Print
      T.Print = function(self, m, ...) printed[#printed + 1] = tostring(m); return print0(self, m, ...) end
      T.db.ui.testMode = true
      T:SetClass("MAGE")
      T.db.mine = MN.SaveDefaults(SEEDVAL)
      T:MineForget()
      local sv = T:MineState()
      local function mats(cls) return T:ProfState(cls).mats end
      local function clear(cls) local mt = mats(cls); for _, x in ipairs(MN.MATS) do mt[x.key] = nil end end
      local function same(a, b)
        for k, v in pairs(a) do if b[k] ~= v then return false end end
        for k, v in pairs(b) do if a[k] ~= v then return false end end
        return true
      end

      ------------------------------------------------ the costs (design 5 and 7.5)
      local CAMP = {
        home = { nil, { mn_rough = 120, mn_brick = 40 }, { mn_brick = 300, mn_cutstone = 150, mn_glass = 40, mn_bar_iron = 30 } },
        smelter = { { mn_rough = 30, mn_clay = 20 }, { mn_brick = 120, mn_coarse = 60, mn_bar_bronze = 10 },
                    { mn_brick = 250, mn_solid = 120, mn_bar_mithril = 40 } },
        kiln = { { mn_clay = 40, mn_rough = 20 }, { mn_brick = 80, mn_coarse = 40 } },
        mason = { { mn_rough = 20, mn_bar_copper = 4 }, { mn_cutstone = 120, mn_bar_steel = 20 } },
      }
      local NAMES = { home = { "Tent", "Timber Cabin", "Stone Lodge" }, smelter = { "Clay Furnace", "Brick Furnace", "Dwarven Forge" } }
      for key, levels in pairs(CAMP) do
        local b = MN.CAMP_BY_KEY[key]
        ck(#b.levels == (key == "home" or key == "smelter") and 3 or 2, "levels of " .. key)
        for lv = 1, #b.levels do
          local want = levels[lv]
          if want then ck(same(b.levels[lv].cost, want), "the cost of " .. key .. " " .. lv)
          else ck(b.levels[lv].cost == nil, "the Tent is free") end
          if NAMES[key] then ck(b.levels[lv].name == NAMES[key][lv], "a level's name: " .. b.levels[lv].name) end
        end
      end
      ck(MN.CampSlots({ camp = { home = 1 } }) == 4 and MN.CampSlots({ camp = { home = 2 } }) == 10 and MN.CampSlots({ camp = { home = 3 } }) == 16,
        "the Home's slots: 4, 10, 16")
      local PICKS = { nil, { mn_bar_bronze = 40, mn_rough = 30 }, { mn_bar_iron = 120, mn_bar_steel = 20, mn_coarse = 80 },
        { mn_bar_mithril = 240, mn_bar_steel = 40, mn_bar_gold = 10, mn_heavy = 120 }, { mn_bar_thorium = 320, mn_bar_truesilver = 20, mn_solid = 160 },
        { mn_arcane = 12, mn_bar_thorium = 200, mn_dense = 200 } }
      local POWER = { 1, 1.8, 3.2, 6, 11, 20 }
      for i, p in ipairs(MN.PICKS) do
        ck(p.power == POWER[i], "pick power " .. i)
        if PICKS[i] then ck(same(p.cost, PICKS[i]), "the cost of the " .. p.name) end
        ck(not p.name:find("Pickaxe", 1, true), "not a Pickaxe: " .. p.name)
      end
      for i, p in ipairs(MN.PICKS) do
        for rank = 1, 5 do
          local c = MN.UpgradeCost("whet", rank, i)
          ck(same(c, { [p.stone] = 40 * rank }), "the Whetstone of the " .. p.name .. " rank " .. rank)
        end
      end
      ck(MN.UpgradeCost("lamp", 3, 1).mn_diamond == 1 and MN.UpgradeCost("haft", 2, 1).mn_bar_steel == 40, "the Helmet Lamp and Strong Haft costs")

      ------------------------------------------------ hand-ins in parts, across cats
      clear("MAGE"); clear("WARRIOR")
      local pk = MN.CAMP_BY_KEY.smelter.levels[1].pkey
      local def, why = MN.Project(sv, pk)
      ck(def and why == nil, "the Clay Furnace can be built: " .. tostring(why))
      local _, w2 = MN.Project(sv, MN.CAMP_BY_KEY.smelter.levels[2].pkey)
      ck(w2 and w2:find("Clay Furnace", 1, true), "the Brick Furnace waits for the Clay Furnace: " .. tostring(w2))
      local h0, d0, why0 = T:MineHandIn(pk)
      ck(h0 == 0 and not d0 and why0 == "none", "nothing in the Bag: nothing handed in")
      mats("MAGE").mn_rough, mats("MAGE").mn_clay = 12, 50
      local h1, d1 = T:MineHandIn(pk)
      ck(h1 == 32 and not d1, "the Mage hands in a part: " .. h1)
      ck(MN.Paid(sv, pk, "mn_rough") == 12 and MN.Paid(sv, pk, "mn_clay") == 20, "what was handed in is kept with the build")
      ck(mats("MAGE").mn_rough == 0 and mats("MAGE").mn_clay == 30, "only what it needs leaves the Bag: " .. mats("MAGE").mn_clay)
      ck(MN.CampLevel(sv, "smelter") == 0, "not built yet")
      T:SetClass("WARRIOR")
      mats("WARRIOR").mn_rough = 40
      local h2, d2 = T:MineHandIn(pk)
      ck(h2 == 18 and d2 and MN.CampLevel(sv, "smelter") == 1, "the Warrior finishes it: " .. h2)
      ck(mats("WARRIOR").mn_rough == 22 and sv.paid[pk] == nil, "the rest stays in the Warrior's Bag, the hand-ins are cleared")
      ck(select(2, MN.Project(sv, pk)) == "done", "built is done")
      local saidBuilt = false
      for _, p in ipairs(printed) do if p:find("Clay Furnace is built", 1, true) then saidBuilt = true end end
      ck(saidBuilt, "a chat line says it is built")
      T:SetClass("MAGE")

      ------------------------------------------------ refining (design 7.1)
      ck(MN.REFINE_BY_KEY.bar_arcanite == nil, "no Arcanite")
      for _, r in ipairs(MN.REFINE) do ck(r.out ~= "arcanite" and not r.name:find("Arcanite", 1, true), "no Arcanite: " .. r.key) end
      local RATIO = {
        bar_copper = { { mn_copper = 1 }, "mn_bar_copper", 1, 1 }, bar_tin = { { mn_tin = 1 }, "mn_bar_tin", 1, 1 },
        bar_bronze = { { mn_bar_copper = 1, mn_bar_tin = 1 }, "mn_bar_bronze", 2, 1 },
        bar_silver = { { mn_silver = 1 }, "mn_bar_silver", 1, 2 }, bar_iron = { { mn_iron = 1 }, "mn_bar_iron", 1, 2 },
        bar_steel = { { mn_bar_iron = 1, mn_coal = 1 }, "mn_bar_steel", 1, 2 }, bar_gold = { { mn_gold = 1 }, "mn_bar_gold", 1, 2 },
        bar_mithril = { { mn_mithril = 1 }, "mn_bar_mithril", 1, 2 }, bar_truesilver = { { mn_truesilver = 1 }, "mn_bar_truesilver", 1, 2 },
        bar_thorium = { { mn_thorium = 1 }, "mn_bar_thorium", 1, 3 },
        brick = { { mn_clay = 2, mn_coal = 1 }, "mn_brick", 4, 1 }, glass = { { mn_sand = 3, mn_coal = 1 }, "mn_glass", 2, 1 },
        candle = { { mn_clay = 1, mn_coal = 1 }, "mn_candle", 2, 1 }, tile = { { mn_brick = 2, mn_glass = 1 }, "mn_tile", 2, 2 },
        cut_rough = { { mn_rough = 3 }, "mn_cutstone", 1, 1 }, cut_coarse = { { mn_coarse = 2 }, "mn_cutstone", 1, 1 },
        cut_heavy = { { mn_heavy = 1 }, "mn_cutstone", 1, 1 }, cut_solid = { { mn_solid = 1 }, "mn_cutstone", 1, 1 },
        cut_dense = { { mn_dense = 1 }, "mn_cutstone", 1, 1 }, cut_blackrock = { { mn_blackrock = 1 }, "mn_cutstone", 1, 1 },
        mortar = { { mn_sand = 1, mn_gravel = 1, mn_clay = 1 }, "mn_mortar", 1, 1 },
        soil = { { mn_dirt = 6, mn_clay = 2, mn_fibre = 2 }, "mn_soil", 1, 1 },
        lantern = { { mn_bar_iron = 1, mn_glass = 1, mn_coal = 1 }, "mn_lantern", 1, 1 },
      }
      local nR = 0
      for key, want in pairs(RATIO) do
        nR = nR + 1
        local r = MN.REFINE_BY_KEY[key]
        ck(r and same(r.ins, want[1]) and r.out == want[2] and r.n == want[3] and r.lvl == want[4], "the recipe " .. key)
      end
      ck(nR == #MN.REFINE, "every recipe is checked: " .. nR .. " of " .. #MN.REFINE)
      -- a station's recipes wait for it, then one click makes one batch and Make all the rest
      clear("MAGE")
      sv.camp.kiln = 0
      mats("MAGE").mn_clay, mats("MAGE").mn_coal = 9, 3
      local n0, wk = T:MineRefine("brick", 1)
      ck(n0 == 0 and wk and wk:find("Kiln", 1, true), "no Kiln, no Bricks: " .. tostring(wk))
      sv.camp.kiln = 1
      local n1 = T:MineRefine("brick", 1)
      ck(n1 == 1 and mats("MAGE").mn_brick == 4 and mats("MAGE").mn_clay == 7 and mats("MAGE").mn_coal == 2, "Make: one batch, 2 Clay and 1 Coal make 4 Bricks")
      local n2 = T:MineRefine("brick", "all")
      ck(n2 == 2 and mats("MAGE").mn_brick == 12 and mats("MAGE").mn_clay == 3 and mats("MAGE").mn_coal == 0, "Make all: as many as the Bag allows: " .. n2)
      ck(select(2, T:MineRefine("brick", 1)) == "none", "out of Coal: nothing made")
      ck(select(2, T:MineRefine("tile", 1)):find("level 2", 1, true), "Glazed Tiles wait for the Kiln's level 2")
      ck(select(2, T:MineRefine("bar_iron", 1)):find("Brick Furnace", 1, true), "Iron Bars wait for the Brick Furnace")
      mats("MAGE").mn_bar_copper, mats("MAGE").mn_bar_tin = 5, 3
      ck(T:MineRefine("bar_bronze", "all") == 3 and mats("MAGE").mn_bar_bronze == 6 and mats("MAGE").mn_bar_copper == 2 and mats("MAGE").mn_bar_tin == 0,
        "Bronze: Copper and Tin make 2")

      ------------------------------------------------ picks change the hits; the Whetstone starts again
      local m = T:Miner()
      local H = MN.LayerH(3, 60)
      local hitsOld = MN.Hits(H, m:Power())
      sv.up.whet = 0
      clear("MAGE")
      -- a part handed in toward the Whetstone of the Old Kobold Pick (the Mason's Bench makes it)
      sv.camp.mason = 1
      mats("MAGE").mn_rough = 15
      local wkey = MN.UPGRADE_BY_KEY.whet.pkeys[1]
      ck(T:MineHandIn(wkey) == 15 and MN.Paid(sv, wkey, "mn_rough") == 15, "a part of the Whetstone handed in")
      mats("MAGE").mn_bar_bronze, mats("MAGE").mn_rough = 40, 30
      local _, dp = T:MineHandIn(MN.PICKS[2].pkey)
      ck(dp and sv.up.pick == 2 and sv.up.whet == 0, "the Miner's Pick is made at the Clay Furnace")
      ck(MN.Paid(sv, wkey, "mn_rough") == 0 and mats("MAGE").mn_rough == 15, "the Whetstone's hand-in comes back with the new pick: " .. tostring(mats("MAGE").mn_rough))
      local hitsNew = MN.Hits(H, m:Power())
      ck(hitsOld >= 6 and hitsNew <= 5 and hitsNew < hitsOld, "the Deadmines take fewer hits with the Miner's Pick: " .. hitsOld .. " -> " .. hitsNew)
      ck(m:HitsAt(80, 0) == MN.Hits(MN.BlockH(m.claim:Cell(80, 0), 80, m.claim:LayerAt(80, 0)), m:Power()), "the miner's hits follow the pick")
      local _, wp = MN.Project(sv, MN.PICKS[3].pkey)
      ck(wp and wp:find("Brick Furnace", 1, true), "the Tunneler's Pick is made at the Brick Furnace: " .. tostring(wp))
      local _, wp2 = MN.Project(sv, MN.PICKS[4].pkey)
      ck(wp2 and wp2:find("Tunneler", 1, true), "picks come in order: " .. tostring(wp2))

      ------------------------------------------------ upgrades
      clear("MAGE")
      mats("MAGE").mn_coarse = 40
      local p0 = m:Power()
      local _, dw = T:MineHandIn(MN.UPGRADE_BY_KEY.whet.pkeys[1])
      ck(dw and sv.up.whet == 1 and math.abs(m:Power() - p0 * 1.05) < 1e-9, "Whetstone rank 1: 40 Coarse Stone, +5% power")
      ck(select(2, MN.Project(sv, MN.UPGRADE_BY_KEY.whet.pkeys[3])) ~= nil, "ranks come in order")
      local r0 = m:LightRadius()
      sv.camp.kiln = 0
      ck(select(2, MN.Project(sv, MN.UPGRADE_BY_KEY.lamp.pkeys[1])):find("Kiln", 1, true), "the Helmet Lamp is made at the Kiln")
      sv.camp.kiln = 1
      mats("MAGE").mn_glass, mats("MAGE").mn_coal, mats("MAGE").mn_moonstone = 10, 20, 1
      local _, dl = T:MineHandIn(MN.UPGRADE_BY_KEY.lamp.pkeys[1])
      ck(dl and m:LightRadius() == r0 + 1, "the Helmet Lamp lights one cell further: " .. m:LightRadius())
      local s0 = m:SwingTime()
      mats("MAGE").mn_bar_bronze = 30
      local _, dh = T:MineHandIn(MN.UPGRADE_BY_KEY.haft.pkeys[1])
      ck(dh and m:SwingTime() < s0 and math.abs(m:SwingTime() - 0.373) < 1e-9, "the Strong Haft swings faster: " .. m:SwingTime())

      ------------------------------------------------ decor
      clear("MAGE")
      local an = MN.DECOR_BY_KEY.anvil
      local _, wb = MN.Project(sv, an.pkey)
      ck(wb and wb:find("blueprint", 1, true), "the anvil needs its blueprint: " .. tostring(wb))
      sv.bp.anvil = true
      local _, wl = MN.Project(sv, an.pkey)
      ck(wl and wl:find("Brick Furnace", 1, true), "then the Brick Furnace: " .. tostring(wl))
      ck(#MN.DECOR == 10, "ten decor pieces")
      local hasStatue = MN.DECOR_BY_KEY.miner_statue
      ck(hasStatue and same(hasStatue.cost, { mn_bar_gold = 20, mn_diamond = 1, mn_cutstone = 40 }) and hasStatue.max == 1, "the Miner's Statue: Gold Bars and a Diamond, one of a kind")
      ck(MN.DECOR_BY_KEY.flower_bed.cost.mn_soil and MN.DECOR_BY_KEY.flower_bed.cost.peacebloom, "the flower bed: Potting Soil and herbs")
      ck(MN.DECOR_BY_KEY.fish_pond.cost.mn_clay and MN.DECOR_BY_KEY.fish_pond.cost.mn_glass and MN.DECOR_BY_KEY.fish_pond.cost.smallfish, "the fish pond: Clay, Glass and fish")
      for _, d in ipairs(MN.DECOR) do
        for k in pairs(d.cost) do ck(T.MAT_BY_KEY[k], "a decor good that exists: " .. k) end
        if d.bp then
          local found = false
          for _, lm in ipairs(MN.LANDMARKS) do if lm.blueprint == d.bp then found = true end end
          ck(found, "a landmark chest gives the blueprint of " .. d.key)
        end
      end
      -- lamp posts: made, set out in the first free slot, again and again, up to the Home's 4 slots
      sv.camp.mason = 1
      mats("MAGE").mn_bar_iron, mats("MAGE").mn_lantern = 60, 10
      local lp = MN.DECOR_BY_KEY.lamp_post
      for i = 1, 5 do T:MineHandIn(lp.pkey) end
      ck(MN.DecorOwned(sv, "lamp_post") == 5 and MN.DecorPlaced(sv, "lamp_post") == 4, "5 lamp posts made, 4 set out (4 slots)")
      ck(sv.slots[1] == "lamp_post" and sv.slots[4] == "lamp_post" and sv.slots[5] == nil, "in the first slots")
      local s5, w5 = T:MinePlaceDecor("lamp_post")
      ck(s5 == nil and w5 == "full", "no fifth slot in a tent")
      ck(T:MineTakeDown(2) and sv.slots[2] == nil and MN.DecorPlaced(sv, "lamp_post") == 3, "taken down")
      ck(T:MinePlaceDecor("lamp_post", 2) == 2, "and placed again")
      sv.camp.home = 3
      ck(T:MinePlaceDecor("lamp_post") == 5, "a Stone Lodge has more slots")
      ck(select(2, T:MinePlaceDecor("lamp_post")) == "none", "only as many as were made")
      -- the statue: one of a kind
      sv.camp.mason = 2
      mats("MAGE").mn_bar_gold, mats("MAGE").mn_diamond, mats("MAGE").mn_cutstone = 40, 2, 80
      local _, ds = T:MineHandIn(hasStatue.pkey)
      ck(ds and MN.DecorOwned(sv, "miner_statue") == 1 and MN.DecorPlaced(sv, "miner_statue") == 1, "the Miner's Statue is made and set out")
      ck(select(2, MN.Project(sv, hasStatue.pkey)) == "done" and select(3, T:MineHandIn(hasStatue.pkey)) == "done", "only one Miner's Statue")
      ck(mats("MAGE").mn_diamond == 1, "a second Diamond stays in the Bag")

      ------------------------------------------------ Send to cat
      clear("MAGE"); clear("PRIEST")
      mats("MAGE").mn_heavy = 50
      ck(T:MineSendToCat("PRIEST", "mn_heavy", 20) == 20 and mats("MAGE").mn_heavy == 30 and mats("PRIEST").mn_heavy == 20, "20 Heavy Stone to the Priest, free")
      ck(T:MineSendToCat("PRIEST", "mn_heavy", 999) == 30 and mats("MAGE").mn_heavy == 0 and mats("PRIEST").mn_heavy == 50, "no more than the Bag has")
      ck(select(2, T:MineSendToCat("MAGE", "mn_heavy", 1)) == "self", "not to itself")
      mats("MAGE").copper = 10
      ck(select(2, T:MineSendToCat("PRIEST", "copper", 5)) == "notmine" and mats("MAGE").copper == 10, "only mine goods")

      ------------------------------------------------ the Bag's Mine section
      ck(T.MatTab("mn_heavy") == "mine" and T.MatTab("mn_bar_iron") == "mine" and T.MatTab("copper") ~= "mine", "mine goods have their own tab")
      local hasTab = false
      for _, tb in ipairs(T.BAG_TABS) do if tb.key == "mine" and tb.name == "Mine" then hasTab = true end end
      ck(hasTab, "the Mine tab")
      clear("MAGE")
      for _, k in ipairs({ "mn_dirt", "mn_clay", "mn_rough", "mn_heavy", "mn_coal", "mn_iron", "mn_bar_iron", "mn_brick", "mn_jade" }) do mats("MAGE")[k] = 7 end
      local list = T.UI.MineBagList(mats("MAGE"))
      local seq = {}
      for _, e in ipairs(list) do seq[#seq + 1] = e[2] end
      ck(table.concat(seq, ",") == "Earth,mn_dirt,mn_clay,Stone,mn_rough,mn_heavy,Ore,mn_coal,mn_iron,Bars and goods,mn_bar_iron,mn_brick,Gems,mn_jade",
        "grouped Earth, Stone, Ore, Bars and goods, Gems: " .. table.concat(seq, ","))
      T:ToggleWindow()
      local win = T.window
      win:SelectTab(win.TAB_PROFESSIONS)
      local bf = win.profBag
      bf:Show()
      win.bagTab = "mine"
      win:Refresh()
      local mb = bf.mineBag
      ck(mb and mb:IsShown(), "the Mine section shows")
      local headRow, matRow
      for _, rw in ipairs(mb.rows) do
        if rw:IsShown() and rw.head:IsShown() and not headRow then headRow = rw end
        if rw:IsShown() and rw.key == "mn_heavy" then matRow = rw end
      end
      ck(headRow and headRow.head:GetText() == "Earth", "the first heading is Earth")
      ck(matRow and matRow.name:GetText() == "Heavy Stone" and matRow.count:GetText() == "7", "a row: name and count")
      ck(matRow and (matRow.use:GetText() or ""):find("^Used for: Cut Stone"), "a Used for line: " .. tostring(matRow and matRow.use:GetText()))
      ck(matRow and matRow.send:IsShown(), "a Send button on each row")
      local ironRow
      for _, rw in ipairs(mb.rows) do if rw.key == "mn_iron" then ironRow = rw end end
      ck(ironRow and ironRow.name:GetText() == "Iron Ore", "dug ore reads plainly in its own section: " .. tostring(ironRow and ironRow.name:GetText()))
      ck(mb.pic and (mb.camp:GetText() or ""):find("Smelter: Clay Furnace", 1, true), "the camp beside the rows: " .. tostring(mb.camp:GetText()))
      -- the other tabs still show their grid
      win.bagTab = "gathered"; win:Refresh()
      ck(not mb:IsShown(), "another tab hides the Mine section")
      win.bagTab = "mine"; win:Refresh()
      -- Send through the picker: half, then all, to the first other cat
      clear("PRIEST"); clear("WARRIOR"); clear("DRUID")
      matRow.send.scripts.OnClick(matRow.send)
      local pkf = bf.minePick
      ck(pkf:IsShown() and (pkf.title:GetText() or ""):find("Send Heavy Stone to", 1, true), "the picker opens")
      local first = T.UI.mineSendCats[1]
      ck(first and first.key ~= "MAGE" and #T.UI.mineSendCats == 8, "the other 8 cats to choose from")
      pkf.amount.scripts.OnClick(pkf.amount)
      pkf.cats[1].scripts.OnClick(pkf.cats[1])
      ck(mats("MAGE").mn_heavy == 4 and mats(first.key).mn_heavy == 3, "half (3 of 7) sent: " .. tostring(mats(first.key).mn_heavy))
      ck(not pkf:IsShown(), "the picker closes")
      matRow.send.scripts.OnClick(matRow.send)
      pkf.cats[1].scripts.OnClick(pkf.cats[1])
      ck((mats("MAGE").mn_heavy or 0) == 0 and mats(first.key).mn_heavy == 7, "then all")
      -- no word of the old mine's names in the Bag (the removal review checks the page for "Fargodeep")
      for _, rw in ipairs(mb.rows) do
        for _, fs in ipairs({ rw.name, rw.use, rw.head }) do ck(not (fs:GetText() or ""):find("Fargodeep", 1, true), "a Bag text names the claim") end
      end
      ck(not (mb.camp:GetText() or ""):find("Fargodeep", 1, true) and not (mb.next:GetText() or ""):find("Fargodeep", 1, true), "the camp lines too")
      bf:Hide()

      ------------------------------------------------ the screen: the camp on the surface, its card
      T.db.mine = MN.SaveDefaults(SEEDVAL)
      T:MineForget()
      sv = T:MineState()
      m = T:Miner()
      clear("MAGE")
      T:OpenMine()
      local v = U.v
      local function frame(e) _clock = _clock + e; v.scripts.OnUpdate(v, e) end
      for _ = 1, 5 do frame(0.05) end
      local surf = v.campSurf
      ck(surf and surf.b[1]:IsShown() and surf.fire:IsShown(), "the home and the campfire stand on the surface")
      local function coords(t) return t.tcoords end
      -- what each building shows follows its level (watched through SetTexCoord)
      local looks = {}
      for i, t in ipairs(surf.b) do
        local orig = t.SetTexCoord
        t.SetTexCoord = function(self, a, b, c, d) self.look = a .. "," .. c; if orig then return orig(self, a, b, c, d) end end
      end
      v.dirty = true; frame(0.05)
      local tentLook, plotLook = surf.b[1].look, surf.b[2].look
      local tcT, tcP = U.CAMP_TC.tent, U.CAMP_TC.plot
      ck(tentLook == tcT[1] .. "," .. tcT[3] and plotLook == tcP[1] .. "," .. tcP[3], "a tent, and a plot where the Smelter will stand")
      sv.camp.smelter = 2
      T.mineCampRev = (T.mineCampRev or 0) + 1
      frame(0.05); frame(0.05)
      local tcB = U.CAMP_TC.furnace_brick
      ck(surf.b[2].look == tcB[1] .. "," .. tcB[3], "the Smelter looks like a Brick Furnace at level 2")
      sv.camp.smelter = 0
      T.mineCampRev = T.mineCampRev + 1
      frame(0.05)
      -- the readout and a click on a building
      ck((U.CampReadout(-1, -7) or ""):find("plot for the Smelter", 1, true), "the readout over the plot: " .. tostring(U.CampReadout(-1, -7)))
      ck((U.CampReadout(-1, MN.CAMP_COL) or ""):find("Tent", 1, true), "the readout over the home")
      ck(U.CampClick(-2, -7, "left") and v.campShown and v.camp.tab == "build", "a click on the plot opens the camp on Build")
      U.CloseCamp()
      sv.camp.kiln = 1
      ck(U.CampClick(-2, -10, "left") and v.campShown and v.camp.tab == "kiln", "a click on the Kiln opens the Kiln")
      U.CloseCamp()
      sv.camp.kiln = 0
      -- Go to camp opens the camp
      v.btnCamp.scripts.OnClick(v.btnCamp)
      ck(v.campShown, "Go to camp opens the camp")
      local cb0 = m.sv.stats.blocks
      v.hit.scripts.OnMouseDown(v.hit, "LeftButton")
      ck(not m.swinging and m.sv.stats.blocks == cb0, "clicks don't dig through the camp card")
      -- the Build tab: the Clay Furnace row, Hand in in parts
      local c = v.camp
      U.CampTab("build")
      local smRow
      for _, rw in ipairs(c.rows) do if rw:IsShown() and rw.def and rw.def.pkey == MN.CAMP_BY_KEY.smelter.levels[1].pkey then smRow = rw end end
      ck(smRow and smRow.name:GetText() == "Clay Furnace" and smRow.bars[1]:IsShown() and smRow.bars[2]:IsShown() and not smRow.bars[3]:IsShown(),
        "the Clay Furnace row with its two bars")
      mats("MAGE").mn_rough, mats("MAGE").mn_clay = 10, 20
      U.RefreshCamp()
      ck((smRow.bars[1].text:GetText() or ""):find("10/30", 1, true) or (smRow.bars[2].text:GetText() or ""):find("10/30", 1, true), "a bar counts the Bag: " .. tostring(smRow.bars[1].text:GetText()))
      smRow.btnA.scripts.OnClick(smRow.btnA)
      ck(MN.Paid(sv, smRow.def.pkey, "mn_rough") == 10 and (c.status:GetText() or ""):find("Handed in 30", 1, true), "Hand in on the row: " .. tostring(c.status:GetText()))
      ck(smRow.bars[1].paid:IsShown() or smRow.bars[2].paid:IsShown(), "the handed-in part shows in gold")
      -- the NEXT card counts what was handed in and hands in the rest
      U.RefreshPanel()
      local nb = (v.nextBars[1].text:GetText() or "") .. " | " .. (v.nextBars[2].text:GetText() or "")
      ck(v.nextTitle:GetText() == "NEXT: Clay Furnace" and nb:find("Rough Stone 10 / 30", 1, true) and nb:find("Clay 20 / 20", 1, true),
        "NEXT counts the hand-ins: " .. nb)
      ck(v.nextHand:IsShown(), "NEXT has a Hand in button")
      mats("MAGE").mn_rough = 25
      v.nextHand.scripts.OnClick(v.nextHand)
      ck(MN.CampLevel(sv, "smelter") == 1, "NEXT's Hand in finishes the Clay Furnace")
      frame(0.05)
      U.RefreshPanel()
      ck(v.nextTitle:GetText() == "NEXT: Miner's Pick", "then the Miner's Pick: " .. tostring(v.nextTitle:GetText()))
      -- the Smelter tab: Make and Make all
      U.CampTab("smelter")
      mats("MAGE").mn_copper = 5
      U.RefreshCamp()
      local cuRow
      for _, rw in ipairs(c.rows) do if rw:IsShown() and rw.recipe and rw.recipe.key == "bar_copper" then cuRow = rw end end
      ck(cuRow and (cuRow.sub:GetText() or "") == "1 Copper Ore makes 1 Copper Bar." and (cuRow.line:GetText() or ""):find("enough for 5", 1, true),
        "the Copper Bar row: " .. tostring(cuRow and cuRow.sub:GetText()) .. " / " .. tostring(cuRow and cuRow.line:GetText()))
      cuRow.btnA.scripts.OnClick(cuRow.btnA)
      ck(mats("MAGE").mn_bar_copper == 1 and mats("MAGE").mn_copper == 4, "Make: one bar")
      cuRow.btnB.scripts.OnClick(cuRow.btnB)
      ck(mats("MAGE").mn_bar_copper == 5 and (mats("MAGE").mn_copper or 0) == 0, "Make all: the rest")
      local ironRow2
      for _, rw in ipairs(c.rows) do if rw:IsShown() and rw.recipe and rw.recipe.key == "bar_iron" then ironRow2 = rw end end
      ck(ironRow2 and (ironRow2.line:GetText() or ""):find("Brick Furnace", 1, true), "a locked recipe says where it is made")
      -- paging: the Mason's Bench has more rows than fit
      sv.camp.mason = 1
      U.CampTab("mason")
      ck(c.next:IsShown() and c.pageText:GetText() == "1 / 2", "the Mason's Bench has two pages")
      U.CampScroll(1)
      ck(c.pageText:GetText() == "2 / 2", "the wheel turns the page")
      -- Picks: the Miner's Pick from the row; the pick card follows
      U.CampTab("picks")
      mats("MAGE").mn_bar_bronze, mats("MAGE").mn_rough = 40, 30
      U.RefreshCamp()
      local pRow = c.rows[1]
      ck(pRow.def and pRow.def.pkey == MN.PICKS[2].pkey and pRow.btnA:GetText() == "Make it", "the Miner's Pick row: " .. tostring(pRow.btnA:GetText()))
      pRow.btnA.scripts.OnClick(pRow.btnA)
      ck(sv.up.pick == 2, "made from the row")
      frame(0.05); U.RefreshPanel()
      ck(v.pickName:GetText() == "Miner's Pick", "the pick card follows")
      ck((c.head:GetText() or ""):find("Your pick: Miner's Pick", 1, true), "the Picks tab's head line")
      -- Decor: the slots and Place
      U.CampTab("decor")
      ck(c.slots[1]:IsShown() and c.slots[5].lock:IsShown() and not c.slots[4].lock:IsShown(), "16 slots, 4 open in a tent")
      sv.decor.lamp_post = 1
      U.RefreshCamp()
      local lpRow
      for _, rw in ipairs(c.rows) do if rw:IsShown() and rw.def and rw.def.decor and rw.def.decor.key == "lamp_post" then lpRow = rw end end
      ck(lpRow and lpRow.btnB:IsShown() and lpRow.btnB:GetText() == "Place", "a made piece can be placed")
      lpRow.btnB.scripts.OnClick(lpRow.btnB)
      ck(sv.slots[1] == "lamp_post", "Place sets it out")
      frame(0.05); frame(0.05)
      ck(surf.d[1]:IsShown(), "and it stands on the surface")
      c.slots[1].scripts.OnClick(c.slots[1])
      ck(sv.slots[1] == nil, "a click on its slot takes it down")
      -- the Miner's Statue: the cat's look, gilded, on the surface and in the picture
      sv.decor.miner_statue = 1
      T:MinePlaceDecor("miner_statue", 1)
      v.dirty = true
      frame(0.05); frame(0.05)
      ck(surf.statue.frame:IsShown(), "the statue's cat stands on the surface")
      local gold = false
      for _, t in pairs(surf.statue.vt or surf.statue.tex) do if type(t) == "table" and t.SetVertexColor then gold = true end end
      ck(gold, "the statue cat is gilded")
      U.RefreshPanel()
      ck(v.campPic.statue.frame:IsShown(), "and in the panel's picture")
      U.CloseCamp()

      ------------------------------------------------ a cat idle by the fire naps
      m:Teleport(MN.SURFACE, MN.CAMP_COL)
      local floats0 = 0
      local addF = v.F.Add
      local zs = 0
      v.F.Add = function(self, text, ...) if text == "z" then zs = zs + 1 end; return addF(self, text, ...) end
      for _ = 1, 200 do frame(0.05) end
      ck(zs >= 1, "a cat left by the fire naps: " .. zs)
      v.F.Add = addF

      ------------------------------------------------ no frames made, no garbage, with the camp in view
      do
        U.OpenCamp("smelter"); U.CampTab("kiln"); U.CampTab("decor"); U.CampTab("build"); U.CloseCamp()
        for _ = 1, 10 do frame(0.05) end
        local n0 = #_frames
        for _, tab in ipairs({ "build", "smelter", "kiln", "mason", "picks", "upgrades", "decor" }) do U.OpenCamp(tab) end
        U.CloseCamp()
        T.mineCampRev = T.mineCampRev + 1
        for _ = 1, 20 do frame(0.05) end
        ck(#_frames == n0, "the camp card and surface make no frames once built: " .. (#_frames - n0))
        m:Teleport(MN.SURFACE, 3)
        for _ = 1, 20 do frame(0.05) end
        collectgarbage("collect")
        local kb0 = collectgarbage("count")
        for _ = 1, 100 do frame(0.033) end
        local kb1 = collectgarbage("count")
        ck(kb1 - kb0 < 0.5, string.format("a standing cat by the camp makes no garbage: %.2f KB", kb1 - kb0))
      end

      ------------------------------------------------ save repair, test boosts and resets
      local bad = MN.SaveDefaults(7)
      bad.camp = { home = 9, smelter = -2, kiln = "x", bogus = 3 }
      bad.paid = { ["b:smelter:1"] = { mn_rough = 5, mn_clay = -1 }, ["nope"] = { mn_rough = 1 }, ["p:2"] = "x" }
      bad.decor = { lamp_post = 2, nothing = 1, miner_statue = 4 }
      bad.slots = { [1] = "lamp_post", [2] = "lamp_post", [3] = "lamp_post", [20] = "anvil", [4] = "nothing" }
      MN.SaveRepair(bad)
      ck(bad.camp.home == 3 and bad.camp.smelter == 0 and bad.camp.kiln == 0 and bad.camp.bogus == nil, "the camp's levels repaired")
      ck(bad.paid["b:smelter:1"].mn_rough == 5 and bad.paid["b:smelter:1"].mn_clay == nil and bad.paid.nope == nil and bad.paid["p:2"] == nil, "the hand-ins repaired")
      ck(bad.decor.lamp_post == 2 and bad.decor.nothing == nil and bad.decor.miner_statue == 1, "the decor repaired")
      ck(bad.slots[1] == "lamp_post" and bad.slots[2] == "lamp_post" and bad.slots[3] == nil and bad.slots[20] == nil and bad.slots[4] == nil, "the slots repaired")
      local old = MN.SaveDefaults(8)
      old.camp, old.paid, old.decor, old.slots = nil, nil, nil, nil
      MN.SaveRepair(old)
      ck(old.camp.home == 1 and old.camp.smelter == 0 and type(old.paid) == "table" and type(old.slots) == "table", "an M2 save gets a camp")
      ck(T:TestBoost("minecampall") and sv.camp.home == 3 and sv.camp.smelter == 3 and sv.camp.kiln == 2 and sv.camp.mason == 2 and sv.bp.anvil, "boost: the whole camp")
      ck(T:TestBoost("minedecor") and MN.DecorOwned(sv, "fish_pond") >= 1 and MN.DecorPlaced(sv, "fish_pond") >= 1, "boost: every decor piece")
      ck(T:TestBoost("minepickreset") and sv.up.pick == 1 and sv.up.lamp == 0, "boost: back to the first pick")
      ck(T:TestBoost("minecampnext") and sv.up.pick == 2, "boost: the next goal")
      ck(T:TestBoost("minecampreset") and sv.camp.home == 1 and sv.camp.smelter == 0 and next(sv.slots) == nil and next(sv.paid) == nil, "boost: the camp reset")
      ck(T:TestBoost("minecampopen") and v.campShown, "boost: open the camp")
      U.CloseCamp()
      T:TestBoost("minereset")
      ck(T:MineState().camp.home == 1, "the mine reset makes a fresh camp too")
      v:Close()

      if #fails > 0 then return table.concat(fails, "\n") end
      return "ok"
    '''.replace("SEEDVAL", str(seed)))
    assert r == "ok", "mine camp:\n" + str(r)
    # player text: no exclamation marks, no em dashes, and test mode never named
    for name in ("MineCamp.lua", "UI_MineCamp.lua", "UI_MineBag.lua"):
        text = open(os.path.join(ROOT, name), encoding="utf-8").read()
        assert "—" not in text, name + " has an em dash"
        for s in re.findall(r'"((?:[^"\\]|\\.)*)"', text):
            assert "!" not in s, name + ": exclamation mark in " + s
    for name in ("UI_MineCamp.lua", "UI_MineBag.lua"):
        text = open(os.path.join(ROOT, name), encoding="utf-8").read()
        for s in re.findall(r'"((?:[^"\\]|\\.)*)"', text):
            assert "test mode" not in s.lower(), name + ": names test mode: " + s
    # no removed feature comes back with the camp
    for name in ("MineCamp.lua", "UI_MineCamp.lua", "UI_MineBag.lua"):
        text = open(os.path.join(ROOT, name), encoding="utf-8").read().lower()
        for w in ("geode", "stamina", "energy", "oil ", "banking", "mini-game", "cooldown left", "timer"):
            for s in re.findall(r'"((?:[^"\\]|\\.)*)"', text):
                assert w not in s, name + ": " + w + " in " + s
    print("mine camp section (costs, hand-ins in parts across cats, refining ratios and Make all, picks change hits, upgrades, decor and slots, the Miner's Statue, Send to cat, the Bag's Mine section, the camp on screen, NEXT's Hand in, napping, save repair, boosts): all checks passed")
