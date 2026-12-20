# 1.9.0 the Fargodeep Claim, M4 (MineUses.lua and the hooks in Professions.lua, Herbalism.lua, Fishing.lua,
# Cooking.lua, Dyes.lua, Data.lua): mine goods in the other professions (design 7.2).
#   - about fifteen recipes, each skill-gated, in its own profession's Crafting list, with the pick badge
#   - Blacksmithing: Heavy and Solid Sharpening Stones from mine stone (the same Satchel supplies), the Miner's
#     Lamp Helm (a head cosmetic with a glowing lamp)
#   - Leatherworking: the Salted Armor Kit (25 Rock Salt in place of a third of the Heavy Armor Kit's leather)
#   - Tailoring: Moonstone Spellthread (2 Lesser Moonstones in place of 100 silk), the Gem-Studded Hat
#   - Alchemy: Crystal Vials (the next 10 brews make one more potion each), Transmute: Iron to Gold
#   - Herbalism: Potting Soil on a plot (its next 5 harvests give one more herb each)
#   - Dye Vats: ten mineral dyes; Fishing: Earthworm Bait and the Shiny Bauble (a chance of the spot's best
#     fish on casts reeled in by hand); Cooking: Rock Salt counts as Mild Spices, two salted dishes
#   - the Crafting list draws the badge and the use rows; the cook book marks the salted dishes
#   - the test boosts and resets; plain player text
import os, re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")


def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local MN = T.MINE
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      T.db.ui.chat = false
      T.db.ui.testMode = true
      T.ProfUnlocked = function() return true end

      local function find(list, f) for _, r in ipairs(list or {}) do if f(r) then return r end end end
      ------------------------------------------------ the recipes and the badge
      local badged, perProf = 0, {}
      for prof, list in pairs(T.RECIPES) do
        for _, rec in ipairs(list) do
          if T.RecipeUsesMine(rec) then
            badged = badged + 1
            perProf[prof] = (perProf[prof] or 0) + 1
            ck(rec.skill and rec.skill >= 1, "every mine recipe is skill-gated: " .. tostring(rec.supply or rec.item or rec.mineUse or rec.dye))
            ck(T:RecipeItem(rec) ~= nil or rec.dye, "a mine recipe shows an item: " .. tostring(rec.supply or rec.item or rec.mineUse))
          end
        end
      end
      ck(badged >= 15, "about fifteen recipes use mine goods: " .. badged)
      for _, p in ipairs({ "blacksmithing", "leatherworking", "tailoring", "herbalism", "fishing" }) do
        ck((perProf[p] or 0) >= 1, "mine recipes in " .. p)
      end
      ck(not T.RecipeUsesMine(T.RECIPES.blacksmithing[1]), "an old recipe has no badge")
      local salted, saltDishes = nil, 0
      for _, d in ipairs(T.COOK_RECIPES) do if T.DishUsesMine(d) then saltDishes = saltDishes + 1 end end
      ck(saltDishes == 2, "two salted dishes: " .. saltDishes)

      ------------------------------------------------ Blacksmithing (a Mining cat)
      T:SetClass("WARRIOR")
      local s = T:ProfState()
      local heavy = find(T.RECIPES.blacksmithing, function(x) return x.supply == "s_stone1" and T.RecipeUsesMine(x) end)
      local solid = find(T.RECIPES.blacksmithing, function(x) return x.supply == "s_stone2" and T.RecipeUsesMine(x) end)
      ck(heavy and heavy.mats.mn_heavy == 300 and heavy.mats.mn_bar_iron == 40, "Heavy Sharpening Stone from 300 Heavy Stone and 40 Iron Bars")
      ck(solid and solid.mats.mn_solid == 300 and solid.mats.mn_bar_mithril == 40, "Solid Sharpening Stone from 300 Solid Stone and 40 Mithril Bars")
      s.skill.blacksmithing = 100
      ck(T:CraftBlocked(heavy) == "Needs Blacksmithing 125.", "skill-gated: " .. tostring(T:CraftBlocked(heavy)))
      s.skill.blacksmithing = 200
      s.mats.mn_heavy, s.mats.mn_bar_iron, s.mats.s_stone1 = 600, 80, 0
      local sk0 = s.skill.blacksmithing
      ck(T:Craft(heavy) and s.mats.s_stone1 == 1 and s.mats.mn_heavy == 300 and s.mats.mn_bar_iron == 40, "the same supply, from mine goods")
      ck(s.skill.blacksmithing == sk0, "supplies teach nothing")
      -- a supply made from mine goods never sells at the plain supply's flat price (the ore it never took)
      ck(T:MineMadeHeld("s_stone1") == 1 and T:MatSellCount("s_stone1") == 0, "the mine-made stone is counted")
      local gold0 = s.gold
      ck(T:SellMat("s_stone1", 1) == 0 and s.mats.s_stone1 == 1 and s.gold == gold0, "the plain sale leaves a mine-made supply alone")
      ck(T:SellMatStack("s_stone1") == 0 and s.mats.s_stone1 == 1 and s.gold == gold0, "and so does selling the stack")
      s.mats.s_stone1 = 3   -- two more from ore
      ck(T:MatSellCount("s_stone1") == 2, "supplies made the plain way still sell")
      ck(T:SellMatStack("s_stone1") > 0 and s.mats.s_stone1 == 1 and T:MineMadeHeld("s_stone1") == 1, "selling the stack sells only those")
      s.mats.s_stone1 = 3
      local trimCap = T.MatStackCap
      T.MatStackCap = function() return 0 end
      s.bagKeep = {}
      T:MatBagTrim()
      T.MatStackCap = trimCap
      ck(s.mats.s_stone1 == 1, "the stack trim keeps the mine-made ones: " .. tostring(s.mats.s_stone1))
      s.bagKeep = nil
      do
        local b = T:SatchelState()
        T.db.satchelPockets = T.db.satchelPockets or {}
        T.db.satchelPockets.supply = true
        b.supply, b.charges.s_stone1 = "s_stone1", nil
        s.mats.s_stone1 = 2   -- one mine-made, one from ore
        local run = {}
        T:SatchelSpawn(run)
        ck(s.mats.s_stone1 == 1 and T:MineMadeHeld("s_stone1") == 0 and T:MatSellCount("s_stone1") == 1, "the satchel loads the mine-made one first")
        b.supply, b.charges.s_stone1 = nil, nil
      end
      s.mats.s_stone1 = 1
      s.mineMade = { s_stone1 = 1 }
      ck(T:TestBoost("minemadereset") and s.mineMade == nil and T:MatSellCount("s_stone1") == 1, "boost: forget which supplies were made from mine goods")
      s.mineMade = { s_stone1 = "junk", s_kit1 = 50 }
      ck(T:MineMadeHeld("s_stone1") == 0 and T:MineMadeHeld("s_kit1") == 0, "a junk count is repaired")
      s.mats.s_stone1 = 0
      ck(heavy.title and heavy.title:find("Heavy Sharpening Stone", 1, true), "its own name in the list")
      local helm = find(T.RECIPES.blacksmithing, function(x) return x.item == "craft_mn_lamphelm" end)
      ck(helm and helm.cosmetic and helm.mats.mn_bar_steel == 20 and helm.mats.mn_glass == 4 and helm.mats.mn_citrine == 1,
        "the Miner's Lamp Helm: 20 Steel Bars, 4 Glass, 1 Citrine (not scaled like the other cosmetics)")
      ck(T.ITEMS.craft_mn_lamphelm and T.ITEMS.craft_mn_lamphelm.slot == "head", "the helm is a head cosmetic")
      ck(T.ITEM_ANIM.craft_mn_lamphelm and T.ITEM_ANIM.craft_mn_lamphelm[1].kind == "pulse", "its lamp glows")
      s.mats.mn_bar_steel, s.mats.mn_glass, s.mats.mn_citrine = 20, 4, 1
      ck(T:Craft(helm) and T.db.owned.craft_mn_lamphelm, "crafted into the collection")
      ck(T:CraftBlocked(helm) ~= nil, "made once")

      ------------------------------------------------ Leatherworking (a Skinning cat)
      T:SetClass("ROGUE")
      s = T:ProfState()
      local kit = find(T.RECIPES.leatherworking, function(x) return x.supply == "s_kit1" and T.RecipeUsesMine(x) end)
      local plainKit = find(T.SUPPLY_RECIPES, function(x) return x.supply == "s_kit1" end)
      local function sum(m, skip) local n = 0; for k, v in pairs(m) do if k ~= skip then n = n + v end end; return n end
      ck(kit and kit.title == "Salted Armor Kit" and kit.mats.mn_salt == 25, "the Salted Armor Kit takes 25 Rock Salt")
      -- (M5 review) its need line names the Rock Salt first (a long line loses its end)
      do
        local keys = {}
        for k in pairs(kit and kit.mats or {}) do keys[#keys + 1] = k end
        table.sort(keys, T.MatOrderMineFirst)
        ck(keys[1] == "mn_salt" and keys[2] == "heavyleather", "the mine good first, then the rest by name: " .. table.concat(keys, ","))
      end
      ck(kit and math.abs(sum(kit.mats, "mn_salt") - sum(plainKit.mats) * 2 / 3) <= 5, "in place of a third of the leather: " .. sum(kit.mats, "mn_salt") .. " of " .. sum(plainKit.mats))
      s.skill.leatherworking = 125
      for k, n in pairs(kit.mats) do s.mats[k] = n end
      ck(T:Craft(kit) and s.mats.s_kit1 == 1 and s.mats.mn_salt == 0, "a Salted Armor Kit is a Heavy Armor Kit")

      ------------------------------------------------ Tailoring (a Cloth cat)
      T:SetClass("MAGE")
      s = T:ProfState()
      local thread = find(T.RECIPES.tailoring, function(x) return x.supply == "s_thread1" and T.RecipeUsesMine(x) end)
      local plainThread = find(T.SUPPLY_RECIPES, function(x) return x.supply == "s_thread1" end)
      ck(thread and thread.title == "Moonstone Spellthread" and thread.mats.mn_moonstone == 2 and thread.mats.silk == plainThread.mats.silk - 100,
        "Moonstone Spellthread: 2 Lesser Moonstones in place of 100 silk")
      local hat = find(T.RECIPES.tailoring, function(x) return x.item == "craft_mn_gemhat" end)
      local gems = 0
      for k, n in pairs(hat and hat.mats or {}) do if T.MAT_BY_KEY[k].group == "gems" then gems = gems + n end end
      ck(hat and hat.mats.silk and gems == 6, "the Gem-Studded Hat: silk and 6 gems")
      s.skill.tailoring = 150
      for k, n in pairs(hat.mats) do s.mats[k] = n end
      ck(T:Craft(hat) and T.db.owned.craft_mn_gemhat, "the hat is made")

      ------------------------------------------------ Alchemy: vials and the transmute
      local vials = find(T.RECIPES.herbalism, function(x) return x.mineUse == "mu_vials" end)
      local trans = find(T.RECIPES.herbalism, function(x) return x.mineUse == "mu_transmute" end)
      local soilR = find(T.RECIPES.herbalism, function(x) return x.mineUse == "mu_soil" end)
      ck(vials and vials.mats.mn_glass == 2 and T.RecipeUsesMine(vials), "Crystal Vials from 2 Glass")
      ck(trans and trans.mats.mn_bar_iron == 1 and trans.skill and T.RecipeUsesMine(trans), "Transmute: Iron to Gold")
      s.skill.herbalism = 1
      ck(T:CraftBlocked(vials) == "Needs Herbalism 50.", "vials are skill-gated: " .. tostring(T:CraftBlocked(vials)))
      s.skill.herbalism = 200
      s.mats.mn_glass = 4
      ck(T:Craft(vials) and T:MineVialsLeft() == 10 and s.mats.mn_glass == 2, "vials: the next 10 brews")
      local pot = find(T.RECIPES.herbalism, function(x) return x.potion end)
      for k, n in pairs(pot.mats) do s.mats[k] = n * 3 end
      local p0 = s.mats[pot.potion] or 0
      ck(T:Craft(pot) and s.mats[pot.potion] == p0 + 2 and T:MineVialsLeft() == 9, "a brew with a vial makes one more potion")
      -- (M5 review) the vial's potion doesn't sell (it would turn the herbs into twice their Trade Gold)
      ck(T:MineMadeHeld(pot.potion, s) == 1 and T:MatSellCount(pot.potion, s) == p0 + 1, "the vial's potion is kept out of the sale: " .. T:MatSellCount(pot.potion, s))
      do
        local held = s.mats[pot.potion]
        local sold = 0
        for _ = 1, held + 2 do sold = sold + (T:SellMat(pot.potion, 1) > 0 and 1 or 0) end
        ck(sold == held - 1 and s.mats[pot.potion] == 1, "selling them all leaves the vial's potion: " .. sold .. " sold, " .. s.mats[pot.potion] .. " left")
        local said = false
        for _, line in ipairs(_notes) do if line:find("came from Crystal Vials", 1, true) then said = true end end
        ck(said, "and says why")
        ck(T:DrinkPotion(pot.potion) and s.mats[pot.potion] == 0 and T:MineMadeHeld(pot.potion, s) == 0, "a vial's potion still drinks")
        s.mats[pot.potion] = p0 + 2
      end
      T:AlchemyState().vials = 1
      T:Craft(pot)
      ck(T:MineVialsLeft() == 0 and s.mats[pot.potion] == p0 + 4, "the last vial")
      T:Craft(pot)
      ck(s.mats[pot.potion] == p0 + 5, "no vials: one potion again")
      ck(T:CraftAll(vials) == 1 and T:MineVialsLeft() == 10, "Make all with vials")
      s.mats.mn_bar_iron, s.mats.goldthorn, s.mats.mn_bar_gold = 2, 4, 0
      ck(trans.mats.goldthorn == 1, "the transmute takes a herb, as the design says")
      ck(T:Craft(trans) and s.mats.mn_bar_gold == 1 and s.mats.mn_bar_iron == 1 and s.mats.goldthorn == 3, "an Iron Bar becomes a Gold Bar")

      ------------------------------------------------ Herbalism: Potting Soil on a plot
      ck(soilR and soilR.mats.mn_soil == 1, "Potting Soil on a plot takes 1 Potting Soil")
      local g = T:GardenState()
      g.plots, g.soil = {}, nil
      s.mats.mn_soil = 2
      ck(T:Craft(soilR) and g.soil[1] == 5, "the first plot gets 5 soiled harvests")
      ck(T:Craft(soilR) and g.soil[2] == 5, "the next goes on the plot with the least soil")
      local sd = T.SEEDS[1]
      local function harvestOnce(i)
        g.plots[i] = { seed = sd[1], grown = sd[4] }
        local h0 = s.mats[sd[1]] or 0
        T:PlotClick(i)
        return (s.mats[sd[1]] or 0) - h0
      end
      local plain = harvestOnce(3)
      local soiled = harvestOnce(1)
      ck(soiled == plain + 1 and g.soil[1] == 4, "a soiled harvest gives one more herb: " .. plain .. " / " .. soiled)
      for _ = 1, 4 do harvestOnce(1) end
      ck(g.soil[1] == nil and harvestOnce(1) == plain, "after five, back to normal")

      ------------------------------------------------ the Dye Vats: ten mineral dyes
      local mineral = 0
      for _, d in ipairs(T.DYES) do
        if d.kind == "mineral" then
          mineral = mineral + 1
          ck(d.code >= 23 and T.DYE_BY_CODE[d.code] == d, "a new dye code: " .. d.key)
          local rd = find(T.RECIPES.herbalism, function(x) return x.dye == d.key end)
          ck(rd and T.RecipeUsesMine(rd) and rd.skill, d.key .. " is brewed from mine goods, skill-gated")
        end
      end
      ck(mineral == 10, "ten mineral dyes: " .. mineral)
      for _, k in ipairs({ "dye_ochre", "dye_coal", "dye_malachite", "dye_sapphire", "dye_goldleaf", "dye_moonstone", "dye_citrine", "dye_arcane", "dye_diamond", "dye_darkiron" }) do ck(T.DYE_BY_KEY[k], "the dye " .. k) end
      ck(T.DYE_BY_KEY.dye_goldleaf.mats.mn_bar_gold and T.DYE_BY_KEY.dye_coal.mats.mn_coal and T.DYE_BY_KEY.dye_sapphire.mats.mn_sapphire, "Gold Leaf, Coal Black, Sapphire Blue")
      local coal = find(T.RECIPES.herbalism, function(x) return x.dye == "dye_coal" end)
      s.mats.mn_coal = 20
      ck(T:Craft(coal) and s.mats.dye_coal == 10, "a brew of Coal Black")

      ------------------------------------------------ Fishing: bait
      local worms = find(T.RECIPES.fishing, function(x) return x.mineUse == "mu_worms" end)
      local bauble = find(T.RECIPES.fishing, function(x) return x.mineUse == "mu_bauble" end)
      ck(worms and worms.mats.mn_worm and bauble and bauble.mats.mn_bar_tin == 1 and bauble.mats.mn_malachite == 1, "Earthworm Bait and the Shiny Bauble (Tin Bar and Malachite)")
      s.skill.fishing = 100
      s.mats.mn_worm, s.mats.mn_bar_tin, s.mats.mn_malachite = 5, 1, 1
      ck(T:Craft(worms) and T:Craft(bauble), "bait is made")
      local f = T:FishState()
      ck(f.baits.worm == 20 and f.baits.bauble == 40, "20 casts of worms, 40 of the bauble")
      f.spot = 1
      local spot = T.FISHING_SPOTS[1]
      local best = spot.fish[#spot.fish]
      local ch1, ch2 = T.MINE_BAITS[1].chance, T.MINE_BAITS[2].chance
      T.MINE_BAITS[1].chance = 0
      local k = T:FishBaitCast(f, spot, spot.fish[1], "fish")
      ck(f.baits.bauble == 39 and f.baits.worm == 20 and k == spot.fish[1], "a cast reeled in uses the better bait first, and without luck the fish stays")
      T.MINE_BAITS[1].chance = 1
      ck(T:FishBaitCast(f, spot, spot.fish[1], "fish") == best and f.baits.bauble == 38, "with the bait's luck, the spot's best fish")
      ck(T:FishBaitCast(f, spot, "boot", "junk") == "boot" and f.baits.bauble == 37, "junk stays junk, and uses a cast")
      local n0 = 0
      for _, x in ipairs(spot.fish) do n0 = n0 + (s.mats[x] or 0) end
      -- (1.9.1) Riggle's Fishing Contest (Fishing.lua) makes a quarter of the fish reeled in by hand Speckled Tastyfish
      -- while its goal is unmet, and a contest fish never uses bait: with the contest open this check failed on about a
      -- quarter of the seeds. The contest is won for it, so the cast is a plain one.
      T:FishContestOpen()   -- (today's contest is set up first)
      local cdb = T.db.fishContest
      local won0 = cdb.won
      cdb.won = true
      ck(not T:FishContestOpen(), "the contest is closed for the bait checks")
      T:CatchFish(false)
      local n1 = 0
      for _, x in ipairs(spot.fish) do n1 = n1 + (s.mats[x] or 0) end
      ck(f.baits.bauble == 36, "reeling in by hand uses the bait")
      T:CatchFish(true)
      ck(f.baits.bauble == 36, "the fishing buddy never uses bait")
      cdb.won = won0
      T.MINE_BAITS[1].chance, T.MINE_BAITS[2].chance = ch1, ch2
      f.baits.bauble = 1
      T:FishBaitCast(f, spot, spot.fish[1], "fish")
      ck(f.baits.bauble == nil and f.baits.worm == 20, "the bauble runs out")
      T:FishBaitCast(f, spot, spot.fish[1], "fish")
      ck(f.baits.worm == 19, "then the worms")

      ------------------------------------------------ Cooking: Rock Salt counts as Mild Spices
      s.skill.cooking = 300
      local c = T:CookState()
      s.mats.mn_salt, s.mats.wolfmeat, s.mats.mildspice, s.mats.raptor, s.mats.longjaw = 10, 5, 0, 5, 5
      c.pot = { "mn_salt", "wolfmeat" }
      local txt, rec = T:CookPot()
      ck(rec and rec[1] == "d_wolf" and s.mats.mn_salt == 9, "Rock Salt and wolf meat cook Spiced Wolf Meat: " .. tostring(txt))
      c.pot = { "mn_salt", "raptor", "mn_salt" }
      txt, rec = T:CookPot()
      ck(rec and rec[1] == "d_saltjerky", "two salt and a raptor steak: Salted Raptor Jerky: " .. tostring(txt))
      c.pot = { "longjaw", "mn_salt", "mn_salt" }
      txt, rec = T:CookPot()
      ck(rec and rec[1] == "d_saltsnapper", "two salt and a snapper: Salt-Crusted Snapper: " .. tostring(txt))
      local salt0, spice0 = s.mats.mn_salt, s.mats.mildspice
      ck(T:CookKnown("d_wolf") and s.mats.mn_salt == salt0 - 1 and s.mats.mildspice == spice0, "a known dish uses Rock Salt when out of Mild Spices")
      s.mats.mildspice = 3
      ck(T:CookKnown("d_wolf") and s.mats.mildspice == 2 and s.mats.mn_salt == salt0 - 1, "Mild Spices first")
      -- the sous-chef (auto, also offline) never spends Rock Salt as Mild Spices
      s.mats.mildspice, s.mats.mn_salt, s.mats.wolfmeat = 0, 100, 5
      local cookUp = T:CookState().up.spices
      T:CookState().up.spices = nil
      ck(not T:CookKnown("d_wolf", true) and s.mats.mn_salt == 100, "the sous-chef leaves Rock Salt alone")
      T:CookState().up.spices = true
      local g0 = s.gold
      s.gold = math.max(s.gold, 1e9)
      ck(T:CookKnown("d_wolf", true) and s.mats.mn_salt == 100, "and buys its spices instead, with the spice upgrade")
      T:CookState().up.spices, s.gold = cookUp, g0
      s.mats.mildspice, s.mats.mn_salt = 0, 0
      ck(not T:CookKnown("d_wolf"), "nothing to season with: no dish")
      ck(T.MatUsedInRecipe("mn_salt") or #T:MatUses("mn_salt") > 0, "Rock Salt has uses")

      ------------------------------------------------ the screens: the badge, the use rows, the cook book
      T:SetClass("WARRIOR")
      s = T:ProfState()
      s.skill.blacksmithing = 300
      if not (T.window and T.window:IsShown()) then T:ToggleWindow() end
      T.window.profSel = "mining"; T.window.profView = "craft"; T.window.craftSearch = "sharpening"
      local okP, errP = pcall(function() T.window:SelectTab(5); _update(0.2); T.window:Refresh() end)
      ck(okP, "the Crafting page with mine recipes: " .. tostring(errP))
      local badgeRow, plainRow
      for _, fr in ipairs(_frames) do
        if fr.badge and fr.recipe and fr.shown then
          if T.RecipeUsesMine(fr.recipe) then
            if fr.badge.shown then badgeRow = fr end
          elseif not fr.badge.shown then plainRow = fr end
        end
      end
      ck(badgeRow and (badgeRow.name:GetText() or ""):find("from mine stone", 1, true), "a mine recipe shows the pick badge and its own name")
      ck(plainRow, "an old recipe shows no badge")
      -- a use row in Herbalism's list, and the cook book's badge
      T:SetClass("MAGE")
      s = T:ProfState()
      s.skill.herbalism = 300
      T.window.profSel = "herbalism"; T.window.profView = "craft"; T.window.craftSearch = "crystal"
      okP, errP = pcall(function() T.window:Refresh(); _update(0.2); T.window:Refresh() end)
      ck(okP, "the Herbalism list with a use row: " .. tostring(errP))
      local useRow
      for _, fr in ipairs(_frames) do
        if fr.badge and fr.recipe and fr.shown and fr.recipe.mineUse == "mu_vials" then useRow = fr end
      end
      ck(useRow and useRow.badge.shown and (useRow.info:GetText() or ""):find("10 brews", 1, true), "the Crystal Vials row: " .. tostring(useRow and useRow.info:GetText()))
      T.window.craftSearch = ""
      T.window.profSel = "cooking"; T.window.profView = "main"
      okP, errP = pcall(function() T.window:Refresh(); _update(0.2); T.window:Refresh() end)
      ck(okP, "the cook book: " .. tostring(errP))
      local saltBadge = 0
      for _, fr in ipairs(_frames) do
        if fr.r and type(fr.r) == "table" and fr.r[1] and T.COOK_BY_KEY[fr.r[1]] and fr.badge and fr.badge.shown then saltBadge = saltBadge + 1 end
      end
      ck(saltBadge == 2, "the two salted dishes wear the badge in the cook book: " .. saltBadge)

      ------------------------------------------------ test boosts
      T:SetClass("MAGE")
      s = T:ProfState()
      s.skill.herbalism = 1
      ck(T:TestBoost("mineuseskills") and s.skill.herbalism >= 170 and s.skill.tailoring >= 150, "boost: the skills for the mine recipes")
      ck(T:TestBoost("mineusereset") and T:MineVialsLeft() == 0 and T:GardenState().soil == nil, "boost: no vials, soil or bait")

      if #fails > 0 then return table.concat(fails, "\n") end
      return "ok"
    ''')
    assert r == "ok", "mine uses:\n" + str(r)
    for name in ("MineUses.lua",):
        text = open(os.path.join(ROOT, name), encoding="utf-8").read()
        assert "—" not in text, name + " has an em dash"
        for s in re.findall(r'"((?:[^"\\]|\\.)*)"', text):
            assert "!" not in s, name + ": exclamation mark in " + s
            assert "test mode" not in s.lower(), name + ": names test mode: " + s
    print("mine uses (the recipes with the badge, sharpening stones, the lamp helm, the salted kit, spellthread, the hat, vials, the transmute, soil, mineral dyes, bait, salt in cooking): all checks passed")
