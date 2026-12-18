# 1.7.17 Battle Satchel (Satchel.lua, UI_Satchel.lua): pockets for a dish, a potion and a crafted supply.
# Pockets open once for the account (free, 2,500, 10,000 TapCoins). While the cat fights it eats its dish
# and drinks its potion whenever the old buff has run out (never stacking, never replacing a buff early).
# Supplies are crafted in each craft's Crafting list, give 25 charges each, use one charge per pack, work
# at most at the tier the zone and the cat's level allow, fall back to the best other supply, and the
# Quartermaster refill re-crafts them for 200 TapCoins (1.9.0) (nothing paid when it can't make any). Old saves load.
# Supplies sell plain (no Renown bonus, like the ore, leather and cloth they are made from), teach no
# crafting skill, cost a real share of a gear craft, and a pocket only ever holds its own kind.
# Run on its own:  python3 tools/tests/test_satchel.py [seed]
import os, sys

def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % (seed % 2147483647))
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local function near(a, b) return math.abs((a or 0) - (b or 0)) < 1e-9 end
      T:SetClass("WARRIOR")
      local s = T:ProfState()
      local cd = T:CD()

      -- an old save: no satchel, garbage in it, no pockets
      s.satchel = { dish = 5, charges = { s_stone1 = "x", nothing = 4, s_stone2 = 3 } }
      T.db.satchelPockets = nil
      local b = T:SatchelState()
      ck(b.dish == nil and b.charges.s_stone1 == nil and b.charges.nothing == nil and b.charges.s_stone2 == 3, "an old or broken satchel is tidied")
      -- a hand-edited save with the wrong kind in a pocket: emptied, the right kind stays
      s.satchel = { dish = "p_ogre", potion = "s_stone1", supply = "d_wolf" }
      b = T:SatchelState()
      ck(b.dish == nil and b.potion == nil and b.supply == nil, "a pocket holding the wrong kind is emptied")
      s.satchel = { dish = "d_wolf", potion = "p_ogre", supply = "s_stone1" }
      b = T:SatchelState()
      ck(b.dish == "d_wolf" and b.potion == "p_ogre" and b.supply == "s_stone1", "the right kinds stay")
      s.satchel = nil
      b = T:SatchelState()
      ck(T:SatchelPocketsOpen() == 0 and T:SatchelNextPocketCost() == 0, "no pockets yet, the first is free")
      b.charges = {}

      -- the supplies and their recipes
      ck(#T.SUPPLIES == 10, "ten supplies")
      local bsCount, lwCount, tlCount = 0, 0, 0
      -- (1.9.0) the mine's versions of the same supplies (MineUses.lua) are counted in test_mine_uses.py
      local function plain(r) return r.supply and not (T.RecipeUsesMine and T.RecipeUsesMine(r)) end
      for _, r in ipairs(T.RECIPES.blacksmithing) do if plain(r) then bsCount = bsCount + 1 end end
      for _, r in ipairs(T.RECIPES.leatherworking) do if plain(r) then lwCount = lwCount + 1 end end
      for _, r in ipairs(T.RECIPES.tailoring) do if plain(r) then tlCount = tlCount + 1 end end
      ck(bsCount == 4 and lwCount == 4 and tlCount == 5, "supply recipes in each craft: " .. bsCount .. ", " .. lwCount .. ", " .. tlCount)
      for _, sp in ipairs(T.SUPPLIES) do
        ck(T.MAT_BY_KEY[sp.key] and T.MAT_BY_KEY[sp.key].name == sp.name, sp.key .. " is a material")
        ck(T.MatTab(sp.key) == "bandages", sp.key .. " sits in the Combat Kit tab")
        ck(T:MatSource(sp.key) and T:MatSource(sp.key):find("Crafted with", 1, true), sp.key .. " says where it comes from")
        ck(not sp.name:find("!", 1, true), "plain name " .. sp.name)
        local uses = T:MatUses(sp.key)
        ck(uses[1] and uses[1]:find("satchel", 1, true), sp.key .. " is used by the satchel, not 'unused'")
        ck(T.MatSellsPlain(T.MAT_BY_KEY[sp.key]), sp.key .. " sells without the Renown bonus")
      end
      -- tiers 1 and 2 cost a real share of a gear craft at the same skill (not a free buff)
      for _, r in ipairs(T.SUPPLY_RECIPES) do
        if T.SUPPLY_BY_KEY[r.supply].tier < 3 then
          local tot = 0
          for _, n in pairs(r.mats) do tot = tot + n end
          ck(tot >= 750, r.supply .. " costs a real share of a gear craft: " .. tot)
        end
      end
      -- selling one never pays more than what it took
      for _, r in ipairs(T.SUPPLY_RECIPES) do
        local worth = 0
        for k, n in pairs(r.mats) do worth = worth + (T.MAT_BY_KEY[k].value or 0) * n end
        ck(T.MAT_BY_KEY[r.supply].value * r.n <= math.max(1, worth) * 1.0001 + r.n, r.supply .. " sells for no more than its materials")
      end
      ck(T.SupplyEffectText("s_stone3") == "+10% damage" and T.SupplyEffectText("s_kit2") == "-8% damage taken"
        and T.SupplyEffectText("s_thread2") == "+3.5% damage and -4% damage taken", "effect texts: " .. T.SupplyEffectText("s_thread2"))

      -- crafting: skill, family, makes a batch
      local stone1, stone3
      for _, r in ipairs(T.SUPPLY_RECIPES) do
        if r.supply == "s_stone1" then stone1 = r elseif r.supply == "s_stone3" then stone3 = r end
      end
      s.skill.blacksmithing = 100
      s.mats.copper, s.mats.tin, s.mats.iron = 3000, 3000, 2000
      ck(T:CraftBlocked(stone1) and T:CraftBlocked(stone1):find("125", 1, true), "needs Blacksmithing 125")
      s.skill.blacksmithing = 300
      ck(T:RecipeItem(stone1) == T.SUPPLY_BY_KEY.s_stone1, "the recipe's item is the supply")
      ck(T:Craft(stone1) and s.mats.s_stone1 == 1 and s.mats.copper == 2700, "one craft makes one stone")
      local chat0 = #_notes
      ck(T:CraftAll(stone1) == 9 and s.mats.s_stone1 == 10 and _notes[#_notes]:find("Crafted 9 x Heavy Sharpening Stone", 1, true), "Craft all: " .. tostring(_notes[#_notes]))
      s.mats.thorium, s.mats.arcane, s.mats.arcanite = 300, 30, 2
      ck(T:Craft(stone3) and s.mats.s_stone3 == 20 and s.mats.arcanite == 1, "a daily-material stone makes 20")
      T:SetClass("MAGE")
      ck(T:CraftBlocked(stone1) and T:CraftBlocked(stone1):find("Warrior", 1, true), "a Mage cat can't make stones: " .. tostring(T:CraftBlocked(stone1)))
      T:SetClass("WARRIOR")

      -- supplies teach no skill: at skill 125 a skill 125 recipe would always give a point
      s.skill.blacksmithing = 125
      s.mats.copper, s.mats.tin, s.mats.iron = 30000, 30000, 20000
      local made0 = s.mats.s_stone1
      for i = 1, 20 do T:Craft(stone1) end
      ck(s.mats.s_stone1 == made0 + 20 and s.skill.blacksmithing == 125, "supplies never raise the skill: " .. s.skill.blacksmithing)
      s.skill.blacksmithing = 300

      -- selling at high Renown pays what the raw materials would: Renown never counts twice
      local function sellGold(fn)
        local g0 = s.gold
        fn()
        return s.gold - g0
      end
      local oldRenown = s.renown
      s.renown = 100
      s.mats.copper, s.mats.tin, s.mats.iron = 300, 300, 200
      local rawGold = sellGold(function() T:SellMat("copper", 300); T:SellMat("tin", 300); T:SellMat("iron", 200) end)
      s.mats.copper, s.mats.tin, s.mats.iron = 300, 300, 200
      local had = s.mats.s_stone1
      T:Craft(stone1)
      ck(s.mats.s_stone1 == had + 1, "crafted one stone to sell")
      local stoneGold = sellGold(function() T:SellMat("s_stone1", 1) end)
      ck(rawGold > 0 and stoneGold <= rawGold * 1.0001 + 1, string.format("a stone sells for no more than its ore at Renown 100 (%.0f vs %.0f)", stoneGold, rawGold))
      s.mats.thorium, s.mats.arcane, s.mats.arcanite = 30, 3, 1
      local rawDense = 30 * T.MAT_BY_KEY.thorium.value + 3 * T.MAT_BY_KEY.arcane.value
      local before = s.mats.s_stone3 or 0
      T:Craft(stone3)
      s.mats.s_stone3 = s.mats.s_stone3 - before
      local denseGold = sellGold(function() T:SellMatStack("s_stone3") end)
      s.mats.s_stone3 = before
      ck(denseGold <= rawDense * 1.0001 + 20, string.format("a batch of Dense stones sells for no more than its materials (%.0f vs %.0f)", denseGold, rawDense))
      s.renown = oldRenown

      -- pockets: free, then 2,500 and 10,000 TapCoins, for the whole account
      T.db.coins = 3000
      ck(T:OpenSatchelPocket("supply") and T.db.coins == 3000, "the first pocket is free")
      ck(not T:OpenSatchelPocket("supply"), "an open pocket can't be bought again")
      ck(T:SatchelNextPocketCost() == 2500 and T:OpenSatchelPocket("dish") and T.db.coins == 500, "the second costs 2,500")
      local ok, why = T:OpenSatchelPocket("potion")
      ck(not ok and why:find("10.?000") and T.db.coins == 500, "the third costs 10,000: " .. tostring(why))
      T.db.coins = 10200
      ck(T:OpenSatchelPocket("potion") and T.db.coins == 200 and T:SatchelNextPocketCost() == nil, "all three open")
      T:SetClass("MAGE")
      ck(T:SatchelPocketOpen("potion") and T:SatchelState().supply == nil, "pockets are for every cat, what's in them is each cat's own")
      T:SetClass("WARRIOR")

      -- supplies in a fight: 25 charges each, one per pack, capped by zone and level
      ck(T:SatchelSet("supply", "s_stone3"), "pack the Dense Sharpening Stone")
      ck(not T:SatchelSet("supply", "d_wolf") and not T:SatchelSet("dish", "s_stone1"), "only the right kind goes in a pocket")
      local function tierOf(k) for i, t in ipairs(T.TIERS) do if t.key == k then return i end end end
      cd.level = 60
      cd.adv.tier, cd.adv.stage = tierOf("elwynn"), 1
      T:AdvReset()
      local run = T.advRun
      T:AdvSpawn()
      ck(run.supply and run.supply.key == "s_stone3" and run.supply.tier == 1 and near(run.supplyDmg, 0.04) and run.supplyTaken == nil,
        "in Elwynn Forest the best stone works as a tier 1 stone")
      ck(s.mats.s_stone3 == 19 and T:SatchelState().charges.s_stone3 == 24, "loading one gives 25 charges and the pack used one")
      local lastZone = #T.TIERS
      cd.adv.tier = lastZone
      T:AdvSpawn()
      ck(run.supply.tier == 3 and near(run.supplyDmg, 0.10), "in a raid at level 60: full strength")
      cd.level = 30
      T:AdvSpawn()
      ck(run.supply.tier == 2 and near(run.supplyDmg, 0.07), "a level 30 cat gets tier 2 at most")
      ck(T:SupplyCap(tierOf("elwynn"), 60) == 1 and T:SupplyCap(lastZone, 10) == 1 and T:SupplyCap(lastZone, 60) == 3, "the cap is the lower of zone and level")
      -- the damage really changes: a tap strike with and without the stone
      cd.level = 60
      cd.adv.active = true
      T:AdvSpawn()
      local m = run.pack[1]
      m.level, m.zoneMin, m.zoneLow = 1, nil, nil
      m.max, m.hp = 1e9, 1e9
      run.respawn = 0
      run.target = 1
      local dmgWith = run.supplyDmg
      T:AdvTapStrike(); local hitWith = 1e9 - m.hp
      m.hp = 1e9; run.supplyDmg = nil
      T:AdvTapStrike(); local hitWithout = 1e9 - m.hp
      ck(hitWithout > 0 and math.abs(hitWith / hitWithout - (1 + dmgWith) / 1) < 0.2 and hitWith > hitWithout, string.format("the stone adds damage (%.2f vs %.2f)", hitWith, hitWithout))
      cd.adv.active = false
      -- charges run down; then a new one is loaded
      T:SatchelState().charges.s_stone3 = 1
      local stock = s.mats.s_stone3
      T:AdvSpawn()
      ck(T:SatchelState().charges.s_stone3 == nil and s.mats.s_stone3 == stock, "the last charge used")
      T:AdvSpawn()
      ck(T:SatchelState().charges.s_stone3 == 24 and s.mats.s_stone3 == stock - 1, "then the next stone is loaded")
      -- out of the chosen one: the best other supply, then nothing
      s.mats.s_stone3 = 0; T:SatchelState().charges.s_stone3 = nil
      T:AdvSpawn()
      ck(run.supply and run.supply.key == "s_stone1", "out of Dense stones: the Heavy ones")
      s.mats.s_stone1 = 0; T:SatchelState().charges.s_stone1 = nil
      T.advLog = {}
      T:AdvSpawn(); T:AdvSpawn()
      ck(run.supply == nil and run.supplyDmg == nil, "no supply left: nothing")
      local outLines = 0
      for _, l in ipairs(T.advLog) do if l:find("out of Dense Sharpening Stone", 1, true) then outLines = outLines + 1 end end
      ck(outLines == 1, "the empty satchel is said once: " .. outLines)

      -- Quartermaster refill: 200 TapCoins (1.9.0), crafted from the cat's own materials
      T:SatchelSetRefill(true)
      T:SatchelSet("supply", "s_stone1")
      s.mats.copper, s.mats.tin, s.mats.iron = 0, 0, 0
      T.db.coins = 250
      T:AdvSpawn()
      ck(T.db.coins == 250 and run.supply == nil, "no materials: nothing made, nothing paid")
      s.mats.copper, s.mats.tin, s.mats.iron = 10000, 10000, 10000
      T:AdvSpawn()
      ck(T.db.coins == 50 and run.supply and run.supply.key == "s_stone1" and s.mats.s_stone1 == 9 and s.mats.copper == 7000,
        "a refill: 200 TapCoins, 10 stones crafted, one loaded (" .. tostring(s.mats.s_stone1) .. ", " .. tostring(s.mats.copper) .. ")")
      T.db.coins = 10
      local n, why2 = T:SatchelRefill("s_stone1")
      ck(n == 0 and why2:find("200", 1, true) and s.mats.copper == 7000, "not enough TapCoins: no refill")
      T:SatchelSetRefill(false)

      -- an armor kit cuts damage taken; spellthread does a bit of both
      T:SetClass("ROGUE")
      local s2 = T:ProfState()
      s2.mats.s_kit2 = 2
      T:SatchelSet("supply", "s_kit2")
      local cd2 = T:CD()
      cd2.level = 60; cd2.adv.tier = lastZone
      T:AdvReset(); T:AdvSpawn()
      ck(T.advRun.supply.key == "s_kit2" and near(T.advRun.supplyTaken, 0.08) and T.advRun.supplyDmg == nil, "the Thick Armor Kit: -8% damage taken")
      T:SetClass("WARRIOR")
      run = T.advRun
      if not run or run.class ~= "WARRIOR" then T:AdvReset(); run = T.advRun end

      -- the dish and potion pockets: eaten and drunk when the buff has run out, never early
      s.mats.d_raptor, s.mats.p_ogre = 3, 2
      ck(T:SatchelSet("dish", "d_raptor") and T:SatchelSet("potion", "p_ogre"), "pack a dish and a potion")
      local cook = T.CookState(T)
      cook.buff = nil
      local alch = T.AlchemyState(T); alch.buff = nil
      run.t = 100; run.satchelNext = nil
      T:SatchelTick(run)
      ck(s.mats.d_raptor == 2 and cook.buff and cook.buff.key == "d_raptor", "no Well Fed: the cat eats its dish")
      ck(s.mats.p_ogre == 1 and T:PotionActive() and T:PotionActive().key == "p_ogre", "no potion buff: it drinks its potion")
      run.t = 102
      T:SatchelTick(run)
      ck(s.mats.d_raptor == 2 and s.mats.p_ogre == 1, "while the buffs last nothing more is used")
      -- a dish the player ate is never replaced early
      s.mats.d_stew = 1
      T:EatDish("d_stew")
      run.t = 104
      T:SatchelTick(run)
      ck(cook.buff.key == "d_stew" and s.mats.d_raptor == 2, "the player's own dish stays")
      cook.buff["until"] = time() - 1
      alch.buff["until"] = time() - 1
      run.t = 106
      T:SatchelTick(run)
      ck(cook.buff.key == "d_raptor" and s.mats.d_raptor == 1 and s.mats.p_ogre == 0, "after it runs out the satchel's dish and potion")
      ck(T:FoodBuff("dmg") > 1, "the buff counts as usual")
      -- the satchel only works in a fight: AdvTick calls it after the pack check
      cook.buff["until"] = time() - 1
      cd.adv.active = false
      T:AdvTick(5)
      ck(s.mats.d_raptor == 1, "resting at home: nothing eaten")

      -- choices cycle through what the cat has
      s.mats.d_wolf = 1
      T:SatchelSet("dish", nil)
      T:SatchelCycle("dish", 1)
      local first = T:SatchelState().dish
      ck(first == "d_wolf", "the first dish choice: " .. tostring(first))
      local seen = 1
      for i = 1, 5 do T:SatchelCycle("dish", 1); if T:SatchelState().dish == nil then break end; seen = seen + 1 end
      ck(T:SatchelState().dish == nil and seen == 2, "cycling ends on an empty pocket (" .. seen .. " dishes)")

      -- the Adventure page: three pockets and the refill toggle; the Crafting page shows supply rows
      T:ToggleWindow()
      local win = T.window
      win:SelectTab(2); win:Refresh()
      local page
      for _, f in ipairs(_frames) do if f.advSatchelPockets then page = f end end
      ck(page and #page.advSatchelPockets == 3 and page.advSatchelRefill, "the satchel strip")
      if page then
        local pk = page.advSatchelPockets[1]
        pk.scripts.OnClick(pk, "LeftButton")
        ck(T:SatchelState().dish == "d_wolf", "clicking the dish pocket packs a dish")
        pk.scripts.OnClick(pk, "RightButton")
        ck(T:SatchelState().dish == nil, "right-click empties it")
        GameTooltip:ClearLines()
        pk.scripts.OnEnter(pk)
        local refl = page.advSatchelRefill
        refl.scripts.OnEnter(refl)
        page.advSatchelPockets[3].scripts.OnEnter(page.advSatchelPockets[3])
      end
      T.db.satchelPockets = {}
      win:Refresh()
      if page then
        local pk = page.advSatchelPockets[2]
        pk.scripts.OnEnter(pk)
        T.db.coins = 0
        pk.scripts.OnClick(pk, "LeftButton")
        ck(T:SatchelPocketOpen("potion"), "the first pocket opens with a click, for free")
        pk = page.advSatchelPockets[1]
        pk.scripts.OnClick(pk, "LeftButton")
        ck(not T:SatchelPocketOpen("dish"), "a paid pocket needs a shift-click")
      end
      win:SelectTab(win.TAB_PROFESSIONS)
      s.mats.s_stone1, s.mats.s_stone3 = 4, 20
      win.profSel = "mining"; win.profView = "craft"; win.craftSearch = "stone"; win:Refresh()
      win:Refresh()
      local rows, shownPot = 0, 0
      for _, f in ipairs(_frames) do
        if f.pot and f.recipe and f.recipe.supply and f:IsShown() then
          rows = rows + 1
          if f.pot:IsShown() and (f.info:GetText() or ""):find("Satchel supply", 1, true) then shownPot = shownPot + 1 end
          GameTooltip:ClearLines(); f.scripts.OnEnter(f)
        end
      end
      ck(rows >= 3 and shownPot == rows, "the Crafting list shows the stones as supplies: " .. rows .. ", " .. shownPot)
      return table.concat(fails, "; ")
    ''')
    if r:
        raise AssertionError("satchel: " + r)
    print("satchel section (pockets free, 2,500 and 10,000 for the account, supplies crafted in batches, 25 charges a pack each, "
          "capped by zone and level, fallback and Quartermaster refill, dish and potion only when the buff ran out, old saves, the page, "
          "plain sales at Renown 100, no skill-ups, pocket kinds): all checks passed")

if __name__ == "__main__":
    HERE = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(HERE, ".."))
    import test_harness
    check(int(sys.argv[1]) if len(sys.argv) > 1 else 1, test_harness.load_addon)
