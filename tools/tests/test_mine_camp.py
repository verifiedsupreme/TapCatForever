# 1.9.0 the Fargodeep Claim, M3 (MineCamp.lua, UI_MineCamp.lua, UI_MineBag.lua): the camp and the upgrades.
#   - the costs are the design's goods (7.5, 5) at the amounts tools/mine_sim.py tuned them to in M5: camp
#     builds, picks, the Whetstone (100/200/300/400/500 of the stone of the layer under the pick's home:
#     the Old Kobold Pick's is Rough Stone, the Shadowforge Pick's Blackrock), the Helmet Lamp and the
#     Strong Haft; the Home's slots are 4, 10 and 16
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
      -- texts the Python side measures (kind TAB text)
      local _out = {}
      local printed = {}
      local print0 = T.Print
      T.Print = function(self, m, ...) printed[#printed + 1] = tostring(m); return print0(self, m, ...) end
      T.db.ui.testMode = true
      T:SetClass("MAGE")
      T:ProfState().gold = 1e12   -- (1.9.1, M4) builds and upgrades take Trade Gold too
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

      ------------------------------------------------ the costs (design 5 and 7.5, the amounts tuned by tools/mine_sim.py)
      local CAMP = {
        home = { nil, { mn_rough = 160, mn_brick = 80 }, { mn_brick = 600, mn_cutstone = 300, mn_glass = 100, mn_bar_iron = 100 } },
        smelter = { { mn_rough = 60, mn_clay = 40 }, { mn_brick = 300, mn_coarse = 150, mn_bar_bronze = 20 },
                    { mn_brick = 500, mn_solid = 300, mn_bar_mithril = 100, mn_brimstone = 20 } },
        kiln = { { mn_clay = 80, mn_rough = 40 }, { mn_brick = 200, mn_coarse = 100 } },
        mason = { { mn_rough = 40, mn_bar_copper = 10 }, { mn_cutstone = 300, mn_bar_steel = 60 } },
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
      local PICKS = { nil, { mn_bar_bronze = 160, mn_rough = 120 }, { mn_bar_iron = 1200, mn_bar_steel = 215, mn_coarse = 540 },
        { mn_bar_mithril = 1550, mn_bar_steel = 300, mn_bar_gold = 140, mn_heavy = 2000 }, { mn_bar_thorium = 1350, mn_bar_truesilver = 120, mn_solid = 2650 },
        { mn_arcane = 26, mn_darkiron = 780, mn_bar_thorium = 700, mn_dense = 6000 },
        -- (v2, step 4) proposal 3.3
        { mn_bar_sulfuron = 1670, mn_blackrock = 3340, mn_fierycore = 12 }, { mn_bar_elementium = 2620, mn_scorched = 4040, mn_lavacore = 12 } }
      local POWER = { 1, 1.8, 3.2, 6, 11, 20, 36, 65 }
      ck(#MN.PICKS == #POWER, "eight picks")
      for i, p in ipairs(MN.PICKS) do
        ck(p.power == POWER[i], "pick power " .. i)
        if PICKS[i] then ck(same(p.cost, PICKS[i]), "the cost of the " .. p.name) end
        ck(not p.name:find("Pickaxe", 1, true), "not a Pickaxe: " .. p.name)
      end
      -- (v2, step 4) the Shadowforge Pick's Whetstone takes the Magma Halls' stone now that a layer lies under its home;
      -- (v2, step 5) the Core Splitter's takes Deep 1's stone, now that the Deeps lie under its home
      local WHET = { "mn_rough", "mn_heavy", "mn_solid", "mn_dense", "mn_blackrock", "mn_scorched", "mn_corestone", "mn_d1_stone" }
      for i, p in ipairs(MN.PICKS) do
        ck(p.whet == WHET[i] and (i == 1 or p.whet == MN.Layer(p.home + 1).stone), "the Whetstone of the " .. p.name .. " takes " .. tostring(p.whet))
        for rank = 1, 5 do
          local c = MN.UpgradeCost("whet", rank, i)
          -- (V7 review) from the Shadowforge Pick on, 140 a rank (MN.DEEP_WHET), so the ranks spread over the long stretches
          ck(same(c, { [WHET[i]] = (i >= 6 and 140 or 100) * rank }), "the Whetstone of the " .. p.name .. " rank " .. rank)
        end
      end
      ck(MN.UpgradeCost("lamp", 3, 1).mn_diamond == 1 and MN.UpgradeCost("haft", 2, 1).mn_bar_steel == 160, "the Helmet Lamp and Strong Haft costs")

      ------------------------------------------------ hand-ins in parts, across cats
      clear("MAGE"); clear("WARRIOR")
      local pk = MN.CAMP_BY_KEY.smelter.levels[1].pkey
      local def, why = MN.Project(sv, pk)
      ck(def and why == nil, "the Clay Furnace can be built: " .. tostring(why))
      local _, w2 = MN.Project(sv, MN.CAMP_BY_KEY.smelter.levels[2].pkey)
      ck(w2 and w2:find("Clay Furnace", 1, true), "the Brick Furnace waits for the Clay Furnace: " .. tostring(w2))
      local h0, d0, why0 = T:MineHandIn(pk)
      ck(h0 == 0 and not d0 and why0 == "none", "nothing in the Bag: nothing handed in")
      mats("MAGE").mn_rough, mats("MAGE").mn_clay = 12, 70
      local h1, d1 = T:MineHandIn(pk)
      ck(h1 == 52 and not d1, "the Mage hands in a part: " .. h1)
      ck(MN.Paid(sv, pk, "mn_rough") == 12 and MN.Paid(sv, pk, "mn_clay") == 40, "what was handed in is kept with the build")
      ck(mats("MAGE").mn_rough == 0 and mats("MAGE").mn_clay == 30, "only what it needs leaves the Bag: " .. mats("MAGE").mn_clay)
      ck(MN.CampLevel(sv, "smelter") == 0, "not built yet")
      T:SetClass("WARRIOR")
      T:ProfState().gold = 1e12   -- (1.9.1, M4) builds and upgrades take Trade Gold too
      mats("WARRIOR").mn_rough = 70
      local h2, d2 = T:MineHandIn(pk)
      ck(h2 == 48 and d2 and MN.CampLevel(sv, "smelter") == 1, "the Warrior finishes it: " .. h2)
      ck(mats("WARRIOR").mn_rough == 22 and sv.paid[pk] == nil, "the rest stays in the Warrior's Bag, the hand-ins are cleared")
      ck(select(2, MN.Project(sv, pk)) == "done", "built is done")
      local saidBuilt = false
      for _, p in ipairs(printed) do if p:find("Clay Furnace is built", 1, true) then saidBuilt = true end end
      ck(saidBuilt, "a chat line says it is built")
      T:SetClass("MAGE")
      T:ProfState().gold = 1e12   -- (1.9.1, M4) builds and upgrades take Trade Gold too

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
        -- (v2, step 4) the Magma Halls and the Molten Core, at the Dwarven Forge
        bar_sulfuron = { { mn_sulfuron = 1 }, "mn_bar_sulfuron", 1, 3 }, bar_elementium = { { mn_elementium = 1 }, "mn_bar_elementium", 1, 3 },
        cut_scorched = { { mn_scorched = 1 }, "mn_cutstone", 1, 1 }, cut_corestone = { { mn_corestone = 1 }, "mn_cutstone", 1, 1 },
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
      -- (M5 review) Make all keeps what the NEXT pick needs: the Tunneler's Pick takes 1,200 Iron Bars and 215
      -- Steel Bars (Iron Bar + Coal), and 1,420 Iron Ore and 640 Coal are enough for it
      do
        local camp0, pick0 = {}, sv.up.pick
        for k, lv in pairs(sv.camp) do camp0[k] = lv end
        sv.camp.smelter, sv.camp.kiln, sv.camp.mason, sv.camp.home, sv.up.pick = 2, 1, 1, 2, 2
        ck(MN.NextGoal(sv) == "Tunneler's Pick", "NEXT is the Tunneler's Pick: " .. tostring(MN.NextGoal(sv)))
        clear("MAGE")
        local mt = mats("MAGE")
        mt.mn_iron, mt.mn_coal, mt.mn_clay = 1420, 640, 2000
        ck(T:MineRefine("bar_iron", "all") == 1420 and mt.mn_bar_iron == 1420, "Make all Iron Bars smelts all the ore: " .. tostring(mt.mn_bar_iron))
        local nb = T:MineRefine("brick", "all")
        ck(nb == 425 and mt.mn_coal == 215, "Make all Bricks leaves the Coal the Steel needs: " .. nb .. ", Coal " .. tostring(mt.mn_coal))
        local ns = T:MineRefine("bar_steel", "all")
        ck(ns == 215 and mt.mn_bar_steel == 215 and mt.mn_bar_iron == 1205, "Make all Steel makes the 215 the pick needs and leaves its Iron Bars: " .. ns .. ", Iron Bars " .. tostring(mt.mn_bar_iron))
        mt.mn_coal = 10
        local nk, wk = T:MineRefine("candle", "all")
        ck(nk == 10, "with the Steel made, the Coal is free again: " .. tostring(nk))
        mt.mn_bar_steel, mt.mn_coal = 0, 215
        local n0, w0 = T:MineRefine("candle", "all")
        ck(n0 == 0 and w0 == "kept", "nothing to spare: Make all makes nothing, and says why: " .. tostring(w0))
        ck(T:MineRefine("candle", 1) == 1, "Make still makes one batch")
        mt.mn_coal = 300
        ck(T:MineRefine("bar_steel", "all") == 215 and mt.mn_coal == 85, "Steel again: only the 215 the pick needs")
        mt.mn_bar_steel, mt.mn_bar_iron, mt.mn_coal = 0, 5000, 1000
        ck(T:MineRefine("bar_steel", "all") == 1000, "with plenty of everything, Make all uses everything that fits")
        for k in pairs(sv.camp) do sv.camp[k] = camp0[k] end
        sv.up.pick = pick0
        clear("MAGE")
      end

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
      mats("MAGE").mn_bar_bronze, mats("MAGE").mn_rough = 160, 120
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
      mats("MAGE").mn_heavy = 100
      local p0 = m:Power()
      local _, dw = T:MineHandIn(MN.UPGRADE_BY_KEY.whet.pkeys[1])
      ck(dw and sv.up.whet == 1 and math.abs(m:Power() - p0 * 1.05) < 1e-9, "the Miner's Pick's Whetstone rank 1: 100 Heavy Stone, +5% power")
      ck(select(2, MN.Project(sv, MN.UPGRADE_BY_KEY.whet.pkeys[3])) ~= nil, "ranks come in order")
      local r0 = m:LightRadius()
      sv.camp.kiln = 0
      ck(select(2, MN.Project(sv, MN.UPGRADE_BY_KEY.lamp.pkeys[1])):find("Kiln", 1, true), "the Helmet Lamp is made at the Kiln")
      sv.camp.kiln = 1
      mats("MAGE").mn_glass, mats("MAGE").mn_coal, mats("MAGE").mn_moonstone = 30, 60, 1
      local _, dl = T:MineHandIn(MN.UPGRADE_BY_KEY.lamp.pkeys[1])
      ck(dl and m:LightRadius() == r0 + 1, "the Helmet Lamp lights one cell further: " .. m:LightRadius())
      local s0 = m:SwingTime()
      mats("MAGE").mn_bar_bronze = 120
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
      ck(#MN.DECOR == 14, "fourteen decor pieces (v2, step 4: the Ember Brazier and the Firelord's Sigil; v2, step 7: the two display cases)")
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
      mats("MAGE").mn_bar_iron, mats("MAGE").mn_bar_silver, mats("MAGE").mn_lantern = 60, 20, 10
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
      ck(ironRow and ironRow.name:GetText() == "Iron Ore (dug)", "dug ore keeps its (dug) in the Bag, beside a Mining cat's vein ore: " .. tostring(ironRow and ironRow.name:GetText()))
      ck(ironRow and ironRow.use:GetText() == "Used for: Iron and Steel Bars.", "its Used for line: " .. tostring(ironRow and ironRow.use:GetText()))
      -- every mine good has a line, and the row's line fits its two lines (checked in Python below)
      for _, mt in ipairs(MN.MATS) do
        local line = T.UI.MineBagUseLine(mt.key, true)
        ck(line ~= "Not used by anything yet.", "a Used for line for " .. mt.key)
        _out[#_out + 1] = "use\t" .. line
      end
      _out[#_out + 1] = "usew\t" .. T.UI.MINE_BAG_USE_W
      ck(T.UI.MineBagUseLine("mn_bar_silver") == "Used for: lamp posts.", "Silver Bars are used for something: " .. T.UI.MineBagUseLine("mn_bar_silver"))
      ck(MN.DECOR_BY_KEY.lamp_post.cost.mn_bar_silver == 2, "lamp posts take Silver Bars")
      -- a save with camp levels it doesn't have: the Bag's Mine tab still draws, and reads the nearest level
      do
        local camp0 = { home = sv.camp.home, smelter = sv.camp.smelter, kiln = sv.camp.kiln, mason = sv.camp.mason }
        ck(MN.CampLevel({ camp = { home = 9 } }, "home") == 3 and MN.CampLevel({ camp = { smelter = "5" } }, "smelter") == 3
          and MN.CampLevel({ camp = { kiln = -2 } }, "kiln") == 0 and MN.CampLevel({ camp = { mason = 1.5 } }, "mason") == 1, "camp levels out of range read as the nearest one")
        sv.camp.home, sv.camp.smelter = 9, "5"
        T.mineRepaired = nil
        local okR, errR = pcall(win.Refresh, win)
        ck(okR, "the Bag's Mine tab with a junk camp level: " .. tostring(errR))
        ck((mb.camp:GetText() or ""):find("Home: Stone Lodge", 1, true) and (mb.camp:GetText() or ""):find("Furnace: Dwarven Forge", 1, true), "the junk levels read as the top ones: " .. tostring(mb.camp:GetText()))
        ck(sv.camp.home == 3 and sv.camp.smelter == 3, "and the save is repaired")
        for k, lv in pairs(camp0) do sv.camp[k] = lv end
        T.mineCampRev = (T.mineCampRev or 0) + 1
        win:Refresh()
      end
      ck(mb.pic and (mb.camp:GetText() or ""):find("Furnace: Clay Furnace", 1, true), "the camp beside the rows: " .. tostring(mb.camp:GetText()))
      -- (final review) the whole camp with the Deep Anvil and the Assay Office: the list and the Next line under it
      -- fit above Open the camp (measured below)
      do
        local camp0 = {}
        for k2, lv in pairs(sv.camp) do camp0[k2] = lv end
        for _, b in ipairs(MN.CAMP) do sv.camp[b.key] = #b.levels end
        T.mineCampRev = (T.mineCampRev or 0) + 1
        win:Refresh()
        local ct = mb.camp:GetText() or ""
        ck(ct:find("Mason's Bench: level 2", 1, true) and not ct:find("Mason's Bench: Mason's Bench", 1, true), "the level reads once: " .. ct)
        for ln in ct:gmatch("[^\n]+") do _out[#_out + 1] = "bagcamp\t" .. ln end
        _out[#_out + 1] = "bagnext\t" .. (mb.next:GetText() or "")
        for k2 in pairs(sv.camp) do sv.camp[k2] = camp0[k2] end
        T.mineCampRev = (T.mineCampRev or 0) + 1
        win:Refresh()
      end
      -- the small camp picture on the Professions page itself (the header's claim sign), drawn as the camp is
      do
        local hp = win.parts.pages[win.TAB_PROFESSIONS]
        ck(hp and hp.minePic and hp.mineBtn == hp.minePic.frame and hp.minePic.frame:IsShown(), "a small picture of the camp on the Professions page")
        if hp then
          local seen = {}
          for i, t in ipairs(hp.minePic.b) do
            local orig = t.SetTexCoord
            t.SetTexCoord = function(self, a, b2, c2, d2) seen[i] = a .. "," .. c2; if orig then return orig(self, a, b2, c2, d2) end end
          end
          local lv0 = sv.camp.smelter
          sv.camp.smelter = 2
          T.mineCampRev = (T.mineCampRev or 0) + 1
          win:Refresh()
          local tcB = U.CAMP_TC.furnace_brick
          ck(seen[3] == tcB[1] .. "," .. tcB[3], "the Professions page's picture shows the Brick Furnace once it is built: " .. tostring(seen[3]))
          sv.camp.smelter = lv0
          T.mineCampRev = T.mineCampRev + 1
          win:Refresh()
          -- (M5 review) the header row never runs the sign into the gold: measured with string widths of
          -- about 8.4 px a letter in the large fonts and 6.3 in the small ones (the harness has no fonts)
          do
            local name, gold, help = hp.profName, hp.goldText, hp.helpBtn
            local fonts = {}
            for _, fs in ipairs({ name, gold }) do
              fs.SetFontObject = function(self, f) fonts[self] = f end
              fs.GetStringWidth = function(self)
                local small = fonts[self] == "GameFontNormal" or fonts[self] == "GameFontHighlight"
                local t = (self.text or ""):gsub("|T.-|t", "")
                return #t * (small and 6.3 or 8.4) + (self == gold and 18 or 0)
              end
            end
            local hw = 54
            help.SetWidth = function(_, w) hw = w end
            local scale = 1
            hp.mineBtn.SetScale = function(_, sc) scale = sc end
            hp.GetWidth = function() return 560 end
            local function rowEnd()
              return 200 + name:GetStringWidth() + 8 + hw + 4 + 48 + (hp.monumentBtn and 30 or 0) + (6 + 52) * scale
            end
            for _, case in ipairs({ { "Mining", "123.45K", 0 }, { "Leatherworking", "123.45K" }, { "Blacksmithing", "987.65M" }, { "Leatherworking", "123.45Qa" } }) do
              name:SetText(case[1]); gold:SetText(case[2] .. " |TInterface\\Icons\\x:16|t")
              local step = U.HeaderFit(hp)
              ck(rowEnd() + 8 <= 560 - 14 - gold:GetStringWidth(), "the header row fits beside the gold: " .. case[1] .. ", " .. case[2] .. " (step " .. step .. ")")
              if case[3] then ck(step == case[3] and fonts[gold] == "GameFontHighlightLarge" and fonts[name] == "GameFontNormalLarge" and hw == 54, "a short name keeps the big fonts") end
            end
            hp.GetWidth, hp.mineBtn.SetScale, help.SetWidth = nil, nil, nil
            name.SetFontObject, name.GetStringWidth, gold.SetFontObject, gold.GetStringWidth = nil, nil, nil, nil
            win:Refresh()
          end
          hp.mineBtn.scripts.OnClick(hp.mineBtn)
          ck(U.v and U.v:IsOpen(), "a click on the picture opens the mine")
          U.v:Close()
          win:SelectTab(win.TAB_PROFESSIONS)
          bf:Show(); win.bagTab = "mine"; win:Refresh()
        end
      end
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
      -- (1.9.1, M5) past First steps and How it works (test_mine_goals.py has them): the goal card shows the Clay Furnace
      sv.first.done = true
      sv.tips.how = true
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
      ck((U.CampReadout(-1, -7) or ""):find("plot for the Clay Furnace", 1, true), "the readout over the plot: " .. tostring(U.CampReadout(-1, -7)))
      ck((U.CampReadout(-1, MN.CAMP_COL) or ""):find("Tent", 1, true), "the readout over the home")
      ck(U.CampClick(-2, -7, "left") and v.campShown and v.camp.tab == "build", "a click on the plot opens the camp on Build")
      U.CloseCamp()
      sv.camp.kiln = 1
      ck(U.CampClick(-2, -10, "left") and v.campShown and v.camp.mode == "make" and v.camp.filter == "kiln", "a click on the Kiln opens the Make list on the Kiln")
      U.CloseCamp()
      sv.camp.kiln = 0
      -- (1.9.1) Go up opens Gilly's card (the cat is on the grass: it walks over to her stall); (M5) the camp card opens from
      -- Camp on the bar below and the buildings
      v.btnCamp.scripts.OnClick(v.btnCamp)
      ck(v.gillyShown and not v.campShown, "Go up opens Gilly's card")
      local cb0 = m.sv.stats.blocks
      v.hit.scripts.OnMouseDown(v.hit, "LeftButton")
      ck(not m.swinging and m.sv.stats.blocks == cb0, "clicks don't dig through her card")
      v.btnCampBoard.scripts.OnClick(v.btnCampBoard)
      ck(v.campShown and v.camp.mode == "camp" and not v.gillyShown, "Camp opens the camp card, and hers makes way")
      v.hit.scripts.OnMouseDown(v.hit, "LeftButton")
      ck(not m.swinging and m.sv.stats.blocks == cb0, "clicks don't dig through the camp card")
      ck(#U.CAMP_TABS == 2 and #U.MAKE_FILTERS == 5, "(1.9.1, M5) the Camp board's tabs: Build and Decor; the Make list's filters: Everything, the three stations and For my goal")
      ck(v.camp.tabs[1]:IsShown() and v.camp.tabs[2]:IsShown() and not v.camp.tabs[3]:IsShown(), "the Camp board shows two tabs")
      -- the Build tab: the Clay Furnace row, Hand in in parts
      local c = v.camp
      U.CampTab("build")
      -- (step 6 review) a new player's camp shows no Deep Anvil or Assay Office: no plot on the surface, no Build row,
      -- until the Shadowforge Pick or the Magma Halls
      do
        local function lateRows()
          local n = 0
          for _, e in ipairs(c.entries.build) do if e.b.late then n = n + 1 end end
          return n
        end
        local anvilSpot, assaySpot
        for i, spot in ipairs(U.CAMP_SPOTS) do
          if spot.key == "anvil" then anvilSpot = i elseif spot.key == "assay" then assaySpot = i end
        end
        U.PlaceCamp()
        ck(not MN.CampOpen(sv, "anvil") and not MN.CampOpen(sv, "assay") and lateRows() == 0
          and not surf.b[anvilSpot]:IsShown() and not surf.b[assaySpot]:IsShown() and U.CampAt(-1, -16) == nil and U.CampAt(-1, -19) == nil,
          "a new camp: no Deep Anvil or Assay Office plot, no Build row")
        sv.reached[MN.LATE_LAYER] = true
        T.mineCampRev = (T.mineCampRev or 0) + 1
        U.RefreshCamp(); U.PlaceCamp()
        ck(lateRows() == 2 and U.CampAt(-1, -16) == "anvil" and U.CampAt(-1, -19) == "assay"
          and (U.CampReadout(-1, -16) or ""):find("plot for the Deep Anvil", 1, true), "the Magma Halls reached: both plots and rows")
        sv.reached[MN.LATE_LAYER] = nil
        sv.up.pick = MN.LATE_PICK
        U.RefreshCamp()
        ck(lateRows() == 2, "the Shadowforge Pick made: both rows")
        sv.up.pick = 1
        sv.camp.assay = 1
        U.RefreshCamp()
        ck(lateRows() == 1 and c.entries.build[#c.entries.build].b.key == "assay", "a late building that stands keeps its row")
        sv.camp.assay = 0
        T.mineCampRev = T.mineCampRev + 1
        U.RefreshCamp(); U.PlaceCamp()
        ck(lateRows() == 0, "and hides again with the save back as new")
      end
      -- the camp's text: plurals after numbers, "make" after more than one, Coal last, whose Bag
      do
        local RH = MN.REFINE_BY_KEY
        ck(RH.brick.how == "2 Clay and 1 Coal make 4 Bricks", "Bricks: " .. RH.brick.how)
        ck(RH.lantern.how == "1 Iron Bar, 1 Glass and 1 Coal make 1 Iron Lantern", "Iron Lantern: " .. RH.lantern.how)
        ck(RH.bar_steel.how == "1 Iron Bar and 1 Coal make 1 Steel Bar", "Steel: " .. RH.bar_steel.how)
        ck(RH.bar_bronze.how == "1 Copper Bar and 1 Tin Bar make 2 Bronze Bars", "Bronze: " .. RH.bar_bronze.how)
        ck(RH.cut_coarse.how == "2 Coarse Stone make 1 Cut Stone", "Cut Stone: " .. RH.cut_coarse.how)
        ck(RH.glass.how == "3 Sand and 1 Coal make 2 Glass", "Glass: " .. RH.glass.how)
        -- (final review) the Camp board's left column also says the camp is shared (its top line says the town bonus)
        local who = c.who:GetText() or ""
        ck(c.mode == "make" and who == "What you hand in or make comes from your Mage's Bag." or
          c.mode ~= "make" and who == "All your cats share the camp. Hand in a part now, the rest later from any cat. What you hand in or make comes from your Mage's Bag.",
          "whose Bag: " .. who)
        _out[#_out + 1] = "sub\t" .. (c.sub:GetText() or "")
        for _, g in ipairs(MN.GOALS) do
          local nm = g[1] == "pick" and MN.PICKS[g[2]].name or MN.CAMP_BY_KEY[g[2]].levels[g[3]].name
          _out[#_out + 1] = "next\t" .. nm
        end
        local cabin
        for _, rw in ipairs(c.rows) do if rw:IsShown() and rw.def and rw.def.pkey == MN.CAMP_BY_KEY.home.levels[2].pkey then cabin = rw end end
        local bt = cabin and ((cabin.bars[1].text:GetText() or "") .. " | " .. (cabin.bars[2].text:GetText() or "")) or ""
        ck(bt:find("Bricks 0/80", 1, true) and bt:find("Rough Stone 0/160", 1, true), "the Timber Cabin's bars name Bricks: " .. bt)
        ck(U.CampCountList({ { "mn_diamond", 1 }, { "mn_bar_gold", 20 }, { "mn_coal", 3 } }, 3) == "1 Azerothian Diamond, 20 Gold Bars and 3 Coal", "a list of goods")
      end
      local smRow
      for _, rw in ipairs(c.rows) do if rw:IsShown() and rw.def and rw.def.pkey == MN.CAMP_BY_KEY.smelter.levels[1].pkey then smRow = rw end end
      ck(smRow and smRow.name:GetText() == "Clay Furnace" and smRow.bars[1]:IsShown() and smRow.bars[2]:IsShown() and not smRow.bars[3]:IsShown(),
        "the Clay Furnace row with its two bars")
      mats("MAGE").mn_rough, mats("MAGE").mn_clay = 10, 40
      U.RefreshCamp()
      ck((smRow.bars[1].text:GetText() or ""):find("10/60", 1, true) or (smRow.bars[2].text:GetText() or ""):find("10/60", 1, true), "a bar counts the Bag: " .. tostring(smRow.bars[1].text:GetText()))
      smRow.btnA.scripts.OnClick(smRow.btnA)
      ck(MN.Paid(sv, smRow.def.pkey, "mn_rough") == 10 and c.status:GetText() == "Handed in 50 goods. Still to come: 50 Rough Stone.", "Hand in on the row: " .. tostring(c.status:GetText()))
      ck(smRow.bars[1].paid:IsShown() or smRow.bars[2].paid:IsShown(), "the handed-in part shows in gold")
      -- (1.9.1, M5) the goal card counts what was handed in, and its button builds the rest
      local G = v.goal
      G.act.en = true
      G.act.SetEnabled = function(self, e) self.en = e and true or false end
      G.act.IsEnabled = function(self) return self.en end
      U.RefreshPanel()
      local function stepRow(key)
        for _, gr in ipairs(G.rows) do if gr:IsShown() and gr.step and gr.step.key == key then return gr end end
      end
      local rr, cr = stepRow("mn_rough"), stepRow("mn_clay")
      ck(G.title:GetText() == "Clay Furnace" and rr and cr and rr.count:GetText() == "10 / 60" and cr.count:GetText() == "40 / 40" and cr.step.done,
        "the goal card counts the hand-ins: " .. tostring(G.title:GetText()) .. " " .. tostring(rr and rr.count:GetText()) .. " " .. tostring(cr and cr.count:GetText()))
      ck(G.act:IsShown() and G.act:GetText() == "Hand in" and not G.act:IsEnabled(), "its button waits for goods: " .. tostring(G.act:GetText()))
      mats("MAGE").mn_rough = 55
      U.RefreshPanel()
      ck(G.act:GetText() == "Build" and G.act:IsEnabled(), "with the goods in the Bag it says Build: " .. tostring(G.act:GetText()))
      G.act.scripts.OnClick(G.act)
      ck(MN.CampLevel(sv, "smelter") == 1, "the goal card's Build finishes the Clay Furnace")
      frame(0.05)
      U.RefreshPanel()
      ck(G.title:GetText() == "Miner's Pick", "then the Miner's Pick: " .. tostring(G.title:GetText()))
      -- (1.9.1, M5) the Make list on the furnace's filter (its button says Clay Furnace: no "Smelter"): Make and Make all
      U.OpenMake("smelter")
      ck(c.mode == "make" and c.title:GetText() == "Make" and c.tabs[2]:GetText() == "Clay Furnace" and c.tabs[5]:GetText() == "For my goal", "the Make list's filters")
      for _, b in ipairs(c.tabs) do ck(not (b:GetText() or ""):find("Smelter", 1, true), "no Smelter on a filter") end
      mats("MAGE").mn_copper = 5
      U.RefreshCamp()
      local cuRow
      for _, rw in ipairs(c.rows) do if rw:IsShown() and rw.recipe and rw.recipe.key == "bar_copper" then cuRow = rw end end
      ck(cuRow and (cuRow.sub:GetText() or "") == "1 Copper Ore (dug) makes 1 Copper Bar." and (cuRow.line:GetText() or "") == "For your goal: the Miner's Pick needs 80. In your Bag: 0."
        and cuRow.station:GetText() == "Clay Furnace",
        "the Copper Bar row: " .. tostring(cuRow and cuRow.sub:GetText()) .. " / " .. tostring(cuRow and cuRow.line:GetText()) .. " / " .. tostring(cuRow and cuRow.station:GetText()))
      ck(cuRow.btnA:GetText() == "Make 1" and cuRow.btnB:GetText() == "Make 5", "Make 1 and Make 5: " .. tostring(cuRow.btnA:GetText()) .. " " .. tostring(cuRow.btnB:GetText()))
      cuRow.btnA.scripts.OnClick(cuRow.btnA)
      ck(mats("MAGE").mn_bar_copper == 1 and mats("MAGE").mn_copper == 4, "Make: one bar")
      ck(c.status:GetText() == "Made 1 Copper Bar.", "one bar made: " .. tostring(c.status:GetText()))
      cuRow.btnB.scripts.OnClick(cuRow.btnB)
      ck(mats("MAGE").mn_bar_copper == 5 and (mats("MAGE").mn_copper or 0) == 0, "Make all: the rest")
      ck(c.status:GetText() == "Made 4 Copper Bars.", "bars made: " .. tostring(c.status:GetText()))
      local ironRow2
      for _, rw in ipairs(c.rows) do if rw:IsShown() and rw.recipe and rw.recipe.key == "bar_iron" then ironRow2 = rw end end
      ck(ironRow2 and (ironRow2.line:GetText() or ""):find("Build the Brick Furnace first: ", 1, true) and ironRow2.btnA:GetText() == "Build it",
        "a locked recipe names its building and what it takes: " .. tostring(ironRow2 and ironRow2.line:GetText()))
      ironRow2.btnA.scripts.OnClick(ironRow2.btnA)
      ck(c.mode == "camp" and c.tab == "build", "Build it opens the Camp board")
      -- For my goal: only what the Miner's Pick still needs you to make (the bars), and Everything with what can be made now first
      U.OpenMake("goal")
      local goalKeys = {}
      for _, rw in ipairs(c.rows) do if rw:IsShown() and rw.recipe then goalKeys[#goalKeys + 1] = rw.recipe.out end end
      table.sort(goalKeys)
      ck(table.concat(goalKeys, ",") == "mn_bar_bronze,mn_bar_copper,mn_bar_tin", "For my goal: the three bars: " .. table.concat(goalKeys, ","))
      mats("MAGE").mn_clay, mats("MAGE").mn_coal = 2, 1
      sv.camp.kiln = 1
      U.OpenMake("all")
      ck(c.rows[1].recipe and MN.RefineMax(mats("MAGE"), c.rows[1].recipe) > 0, "Everything: what this cat can make now comes first: " .. tostring(c.rows[1].recipe and c.rows[1].recipe.key))
      sv.camp.kiln = 0
      U.OpenMake("smelter")
      -- paging: the Mason's Bench has more rows than fit
      sv.camp.mason = 1
      U.CampTab("mason")
      ck(c.filter == "mason" and c.next:IsShown() and c.pageText:GetText() == "1 / 2", "the Mason's Bench has two pages")
      U.CampScroll(1)
      ck(c.pageText:GetText() == "2 / 2", "the wheel turns the page")
      -- (1.9.1) Picks: the Miner's Pick from Gilly's card; the pick card follows
      U.CloseCamp()
      m:Teleport(MN.SURFACE, MN.GILLY_STAND)
      mats("MAGE").mn_bar_bronze, mats("MAGE").mn_rough = 160, 120
      ck(U.OpenGilly("picks"), "her card opens up top")
      local P = v.gilly.pick
      ck(P.def and P.def.pkey == MN.PICKS[2].pkey and P.btn:GetText() == "Smelt and make", "the Miner's Pick on her card: " .. tostring(P.btn:GetText()))
      P.btn.scripts.OnClick(P.btn)
      ck(sv.up.pick == 2, "made from her card")
      frame(0.05); U.RefreshPanel()
      ck(v.pickName:GetText() == "Miner's Pick", "the pick card follows")
      U.GillyTab("pick")
      ck((v.gilly.ladder.pick.title:GetText() or ""):find("Your pick: Miner's Pick", 1, true), "Your pick's head line")
      -- (final review) the same power as the side panel's pick line (with this layer's Mastery). (M3 review) Up top her
      -- page gives the power in the layer of the face the cat went up from (its Mastery), the side panel the Topsoil's
      -- below the grass: with no face noted the two are one
      do
        local m0 = T:Miner()
        local face0 = sv.face
        sv.face = nil
        local L0 = math.max(1, m0.r >= 0 and m0.claim:LayerAt(m0.r, m0.c) or 0)
        local mast0 = sv.mastery and sv.mastery[L0]
        sv.mastery = sv.mastery or {}
        sv.mastery[L0] = MN.MASTERY_AT[5]
        U.RefreshGilly(); U.RefreshPanel()
        local ph = (v.gilly.ladder.pickLine1:GetText() or ""):match("Power ([%d%.,]+) in the Topsoil")
        local pp = (v.pickSub:GetText() or ""):match("power ([%d%.,]+),")
        ck(ph and ph == pp, "one power in both places: " .. tostring(ph) .. " / " .. tostring(pp))
        sv.mastery[L0] = mast0
        sv.face = face0
        U.RefreshGilly(); U.RefreshPanel()
      end
      U.CloseGilly()
      U.OpenCamp("decor")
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
      -- (watched: the look each statue cat is given, and the colour and grey of each of its textures)
      local function watch(st)
        local w = { looks = {} }
        local ap = st.ApplyAppearance
        st.ApplyAppearance = function(self, look, ...) w.looks[#w.looks + 1] = look; return ap(self, look, ...) end
        w.hookTex = function()
          for _, list in ipairs({ st.tex or {}, st.vt or {} }) do
            for _, t in pairs(list) do
              if type(t) == "table" and not t.watched then
                t.watched = true
                t.SetVertexColor = function(self, r, g, b) self.vc = r .. "," .. g .. "," .. b end
                t.SetDesaturated = function(self, d) self.desat = d end
              end
            end
          end
        end
        w.gilded = function()
          local n, bad = 0, 0
          for _, list in ipairs({ st.tex or {}, st.vt or {} }) do
            for _, t in pairs(list) do
              if type(t) == "table" and t.watched then
                if t.vc == "1,0.8,0.35" and t.desat == true then n = n + 1 else bad = bad + 1 end
              end
            end
          end
          return n, bad
        end
        w.hookTex()
        return w
      end
      local wS = watch(surf.statue)
      sv.decor.miner_statue = 1
      T:MinePlaceDecor("miner_statue", 1)
      v.dirty = true
      frame(0.05); frame(0.05)
      ck(surf.statue.frame:IsShown(), "the statue's cat stands on the surface")
      local furNow = T:GetAppearance().fur
      local lastS = wS.looks[#wS.looks]
      ck(lastS and lastS.fur == furNow, "the statue takes the cat's look: " .. tostring(lastS and lastS.fur and lastS.fur.id))
      local nG, nBad = wS.gilded()
      ck(nG >= 5 and nBad == 0, string.format("every texture of the statue cat is gold and grey: %d gilded, %d not", nG, nBad))
      -- a new look elsewhere reaches the statue, with nothing changed at camp, after the mine is closed and opened
      do
        local nS = #wS.looks
        local look = T:LookOf()
        local fur0 = look.fur
        look.fur = fur0 == "fur_snow" and "fur_ginger" or "fur_snow"
        v:Close()
        T:RefreshAll()
        T:OpenMine()
        U.CloseCamp()
        frame(0.05); frame(0.05)
        U.RefreshPanel()
        local want = T:GetAppearance().fur
        ck(#wS.looks > nS and wS.looks[#wS.looks].fur == want, "the statue on the surface takes the new look: " .. tostring(wS.looks[#wS.looks] and wS.looks[#wS.looks].fur.id))
        wS.hookTex()
        local n2, bad2 = wS.gilded()
        ck(n2 >= 5 and bad2 == 0, "still all gold: " .. n2 .. ", " .. bad2)
        -- a refresh with no new look doesn't dress the statue again
        local nS2 = #wS.looks
        v.dirty = true; frame(0.05); frame(0.05)
        ck(#wS.looks == nS2, "no new look, no new dressing: " .. (#wS.looks - nS2))
        look.fur = fur0
        T:RefreshAll()
      end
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

      ------------------------------------------------ (M5 review) every row's lines and the Hand in line, measured below
      do
        local camp0 = {}
        for k, lv in pairs(sv.camp) do camp0[k] = lv end
        local pick0, bp0, decor0, slots0, paid0 = sv.up.pick, sv.bp, sv.decor, sv.slots, sv.paid
        local function scan()
          local c = v.camp
          local cards = {}
          for _, tab in ipairs(U.CAMP_TABS) do cards[#cards + 1] = { tab.key, tab.key } end
          for _, f in ipairs(U.MAKE_FILTERS) do cards[#cards + 1] = { f.key, "make:" .. f.key } end
          for _, card in ipairs(cards) do
            U.OpenCamp(card[1])
            for page = 0, 6 do
              c.page[card[2]] = page
              U.RefreshCamp()
              for _, rw in ipairs(c.rows) do
                if rw:IsShown() then
                  if rw.sub:IsShown() then _out[#_out + 1] = "rowsub\t" .. (rw.sub:GetText() or "") end
                  if rw.line:IsShown() then _out[#_out + 1] = "rowline\t" .. (rw.line:GetText() or "") end
                  _out[#_out + 1] = (rw.station:IsShown() and "rowmake\t" or "rowname\t") .. (rw.name:GetText() or "")
                end
              end
            end
            c.page[card[2]] = 0
          end
          U.CloseCamp()
        end
        -- a new camp with an empty Bag (every "Takes ..." line), then a Bag of thousands (the refining
        -- lines' counts), then the whole camp built (the buildings' last lines)
        clear("MAGE")
        sv.camp.home, sv.camp.smelter, sv.camp.kiln, sv.camp.mason, sv.up.pick = 1, 0, 0, 0, 1
        sv.paid = {}
        scan()
        sv.camp.smelter, sv.camp.kiln, sv.camp.mason = 1, 1, 1
        scan()
        for _, x in ipairs(MN.MATS) do mats("MAGE")[x.key] = 123456 end
        T:TestBoost("minecampall")
        scan()
        clear("MAGE")
        scan()
        -- the Hand in line with everything still to come, for every project
        for _, def in pairs(MN.PROJECTS) do _out[#_out + 1] = "status\t" .. U.HandedText(1234, def, sv) end
        for k in pairs(sv.camp) do sv.camp[k] = camp0[k] end
        sv.up.pick, sv.bp, sv.decor, sv.slots, sv.paid = pick0, bp0, decor0, slots0, paid0
      end

      ------------------------------------------------ no frames made, no garbage, with the camp in view
      do
        U.OpenCamp("smelter"); U.CampTab("kiln"); U.CampTab("decor"); U.CampTab("build"); U.CloseCamp()
        for _ = 1, 10 do frame(0.05) end
        local n0 = #_frames
        for _, tab in ipairs(U.CAMP_TABS) do U.OpenCamp(tab.key) end
        for _, f in ipairs(U.MAKE_FILTERS) do U.OpenCamp(f.key) end
        U.CloseCamp()
        for _, tab in ipairs(U.GILLY_TABS) do U.OpenGilly(tab.key) end
        U.CloseGilly()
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
      return "ok\n" .. table.concat(_out, "\n")
    '''.replace("SEEDVAL", str(seed)))
    assert r.startswith("ok\n"), "mine camp:\n" + str(r)
    # the texts fit where they are shown (est_width is for GameFontNormal; the small fonts are about 10/12
    # of it and the Bag's 9 pt Used for lines about 9/12)
    import importlib, sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    est_width = importlib.import_module("test_harness").est_width
    rows = [ln.split("\t", 1) for ln in r.split("\n")[1:]]
    use_w = float([t for k, t in rows if k == "usew"][0])
    def lines_of(text, width, scale):
        out, cur = [], ""
        for w in text.split(" "):
            t = (cur + " " + w).strip()
            if cur and est_width(t) * scale > width: out.append(cur); cur = w
            else: cur = t
        return out + [cur]
    nuse = 0
    # (final review) the Bag's camp list (from y 64) and the Next line under it end above Open the camp (y 184), 12 px a
    # line of the small font in 124 px
    ncamp = sum(len(lines_of(t, 124, 10.0 / 12)) for k, t in rows if k == "bagcamp")
    nnext = sum(len(lines_of(t, 124, 10.0 / 12)) for k, t in rows if k == "bagnext")
    assert ncamp >= 5 and nnext >= 1, "the camp list was measured: %d %d" % (ncamp, nnext)
    assert 64 + 12 * ncamp + 4 + 12 * nnext <= 184, "the camp list and Next fit above the button: %d and %d lines" % (ncamp, nnext)
    for kind, t in rows:
        if kind == "use":
            nuse += 1
            n = len(lines_of(t, use_w - 4, 9.0 / 12))
            assert n <= 2, "a Bag row's Used for line fits two lines: %r takes %d" % (t, n)
        elif kind == "next":
            w = est_width(t)
            assert w <= 166, "(1.9.1, M5) a goal's name fits the goal card's 166 px: %r is about %.0f" % (t, w)
        elif kind == "sub":
            w = est_width(t) * 10.0 / 12
            assert w <= 420, "the camp card's subtitle fits its 430 px: %r is about %.0f" % (t, w)
        elif kind in ("rowsub", "rowline"):
            w = est_width(t) * 10.0 / 12
            assert w <= 346, "a camp row's line fits its 346 px: %r is about %.0f" % (t, w)
        elif kind == "rowname":
            w = est_width(t)
            assert w <= 300, "a camp row's name fits its 300 px: %r is about %.0f" % (t, w)
        elif kind == "rowmake":
            # (1.9.1, M5) a Make row's name ends before its building's name (right-aligned, 120 px wide, ending at 396)
            w = est_width(t)
            assert w <= 220, "a Make row's name fits before its building: %r is about %.0f" % (t, w)
        elif kind == "status":
            w = est_width(t) * 10.0 / 12
            assert w <= 504, "the Hand in line fits its 504 px: %r is about %.0f" % (t, w)
    assert nuse >= 56, "every mine good's Used for line was measured: %d" % nuse
    assert any(k == "next" for k, _ in rows) and any(k == "sub" for k, _ in rows), "the goals' names and the subtitle were measured"
    nrow = sum(1 for k, _ in rows if k == "rowline")
    assert nrow >= 100 and any(k == "status" for k, _ in rows), "the camp rows and the Hand in lines were measured: %d" % nrow
    assert any(t.startswith("Takes ") for k, t in rows if k == "rowline") and any(t.startswith("For your goal: ") for k, t in rows if k == "rowline") \
        and any(t.startswith("Build the ") for k, t in rows if k == "rowline"), "every kind of row line was seen"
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
