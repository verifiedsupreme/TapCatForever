# 1.7.17 The Artisan's Forge (Enchanting.lua, UI_Enchanting.lua, hooks in Gear.lua, UI.lua, UI_Gear.lua,
# ItemSets.lua and Compendium.lua): Enchanting (one lasting enchant per slot with Classic names, ranks
# learned from the guild Quartermasters with Guild Marks, capped by level, paid with Trade Gold, Classic
# enchanting materials and the cat's own ore, leather or cloth; it works while the slot has an item and
# stays when the gear changes; all of them together are about one blue item), Disenchanting (spare finds
# into dust, essences, shards and Nexus Crystals) and Guild Reforging (+10% stats and +2 item levels,
# once per found Uncommon, Rare or Epic item, gated by guild rank, sells for its plain item's price).
# Old saves load; the Forge window, Gear page button and paperdoll hooks; test boosts; plain text.

def ck(c, m):
    if not c: raise AssertionError("enchanting: " + m)


LUA_HEAD = r'''
  local T = TapCatForever
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local function clean(s, what)
    ck(type(s) == "string" and not s:find("!", 1, true) and not s:find("\226\128\148"), what .. ": plain wording: " .. tostring(s))
    ck(type(s) == "string" and not s:lower():find("family", 1, true), what .. ": no internal words: " .. tostring(s))
  end
  T.Print = function() end
  local function clearMats(c) local s = T:ProfState(c); for k in pairs(s.mats) do s.mats[k] = nil end end
'''


def check(seed, load_addon):
    _enchant(seed, load_addon)
    _balance(seed, load_addon)
    _disenchant(seed, load_addon)
    _reforge(seed, load_addon)
    _oldsave(seed, load_addon)
    _window(seed, load_addon)
    _boosts(seed, load_addon)
    print("enchanting section (Classic enchants per slot, formulas from the Quartermaster by rank, level cap, costs paid in full, "
          "stats only with an item in the slot and kept across gear swaps, about one blue item in all, the weapon's glow, "
          "disenchanting by item level, guild reforging with rank gates and base sell value, item sets and Compendium, "
          "old saves, the Forge window and paperdoll hooks, test boosts, plain text): all checks passed")


def _run(lua, body, what):
    r = lua.execute(LUA_HEAD + body + "\n return table.concat(fails, '; ')")
    if r:
        raise AssertionError("enchanting (%s): %s" % (what, r))


def _enchant(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
      -- the data: real Classic names, valid slots, stats the cat model uses
      local model = { str = 1, agi = 1, sta = 1, int = 1, spi = 1, arm = 1, ap = 1, rap = 1, sp = 1, heal = 1, hit = 1, mp5 = 1 }
      local lines = 0
      for _, e in ipairs(T.ENCHANTS) do
        lines = lines + 1
        ck(T.ENCHANT_GROUP[e.slot], e.key .. ": a slot that takes enchants")
        ck(e.top >= 2 and e.top <= T.ENCHANT_MAX_RANK, e.key .. ": ranks")
        clean(e.role, e.key .. " role")
        for r = 1, e.top do
          local d = e.ranks[r]
          if d then
            clean(d.full, e.key .. " name"); ck(d.rank == r, "rank number")
            for k, v in pairs(d.stats) do ck(model[k] and v > 0, e.key .. ": a modelled stat " .. k) end
          end
        end
      end
      ck(lines >= 10 and lines <= 14, "about 10-12 enchants: " .. lines)
      local names = {}
      for _, e in ipairs(T.ENCHANTS) do for r = 1, e.top do if e.ranks[r] then names[e.ranks[r].full] = true end end end
      ck(names["Enchant Weapon - Crusader"] and names["Enchant Chest - Lesser Stats"] and names["Enchant Weapon - Fiery Weapon"]
        and names["Enchant Chest - Major Health"] and names["Enchant Bracer - Superior Strength"], "Classic names")
      for _, m in ipairs(T.ENCHANT_MATS) do
        ck(T.MAT_BY_KEY[m.key] and T.MAT_BY_KEY[m.key].value == 0, m.key .. " is a material that sells for nothing")
        ck(T:MatSource(m.key):find("Disenchanting", 1, true), m.key .. ": where from")
        ck(T.MatTab(m.key) == "rare", m.key .. ": in the Rare tab")
        ck(table.concat(T:MatUses(m.key), ","):find("Enchanting", 1, true), m.key .. ": used for enchanting")
      end
      ck(T.MatUsedInRecipe("obsidian") and T.MatUsedInRecipe("primalbat") and T.MatUsedInRecipe("silithid")
        and T.MatUsedInRecipe("ironweb") and T.MatUsedInRecipe("wartorn"), "the raid materials have a use now")
      ck(table.concat(T:MatUses("blackdiamond"), ","):find("Guild Reforging", 1, true), "rare finds: reforging")

      -- a Warrior (Thorium Brotherhood, mining) at level 25
      T:SetClass("WARRIOR")
      local c = "WARRIOR"
      local cd = T:CD(c)
      cd.level = 25
      local craft = T:CraftProf()
      local d = T:DepthState()
      d.rep[craft] = 0
      d.qm = {}
      local s = T:ProfState()
      clearMats(c)
      s.gold = 0
      local why = T:EnchantProblem("CHEST", "health")
      ck(why and why:find("Quartermaster", 1, true), "no formulas yet: " .. tostring(why)); clean(why, "no formula")
      -- the formulas: one Quartermaster good for every guild, the next rank each time
      local g = T.QM_GOOD_BY_KEY[T.FORMULA_KEY]
      ck(g and g.limit == "repeat" and g.craft == nil, "every guild sells the formulas")
      for _, gc in ipairs(T.GUILD_ORDER) do
        local seen = false
        for _, x in ipairs(T:QuartermasterGoods(gc)) do if x.key == T.FORMULA_KEY then seen = true end end
        ck(seen, "on sale at " .. gc)
      end
      ck(g.name == "Enchanting Formulas: Rank 1" and g.marks == T.FORMULA_MARKS[1] and g.rank == 1, "rank 1: " .. g.name)
      clean(g.desc, "formula desc"); clean(g.name, "formula name")
      d.marks = nil; d.marksEver = nil
      T:AddGuildMarks(craft, 300)
      ck(T:BuyQuartermasterGood(T.FORMULA_KEY), "buy rank 1")
      ck(T:EnchantFormulaRank() == 1 and T:GuildMarks(craft) == 0, "rank 1 known, 300 marks spent")
      ck(g.name == "Enchanting Formulas: Rank 2" and g.marks == T.FORMULA_MARKS[2] and g.rank == 2, "the good moves to rank 2: " .. g.name)
      T:AddGuildMarks(craft, 100000)
      why = T:QuartermasterProblem(T.FORMULA_KEY)
      ck(why and why:find("Apprentice", 1, true), "rank 2 needs Apprentice: " .. tostring(why))
      d.rep[craft] = 300
      ck(T:BuyQuartermasterGood(T.FORMULA_KEY) and T:EnchantFormulaRank() == 2, "rank 2 at Apprentice")
      d.rep[craft] = 30000
      for _ = 3, 6 do ck(T:BuyQuartermasterGood(T.FORMULA_KEY), "buy the next rank") end
      ck(T:EnchantFormulaRank() == 6 and T:QuartermasterHave(T.FORMULA_KEY) == "Owned", "all six, then owned")
      ck(not T:BuyQuartermasterGood(T.FORMULA_KEY), "no seventh rank")
      -- formulas are per cat: the Mage knows none
      ck(T:EnchantFormulaRank("MAGE") == 0, "the Mage learns its own")

      -- the level caps the rank: level 25 is rank 2
      ck(T:EnchantLevelRank() == 2 and T:EnchantRankCap() == 2, "level 25: rank 2")
      ck(T:EnchantBestRank("health") == 2 and T:EnchantBestRank("stats") == 1, "best ranks (Stats has rank 1, 3, 5, 6)")
      why = T:EnchantProblem("CHEST", "health", 3)
      ck(why and why:find("level 30", 1, true), "rank 3 needs level 30: " .. tostring(why))
      why = T:EnchantProblem("HANDS", "glovestr")
      ck(why and why:find("rank 3", 1, true), "gloves start at rank 3: " .. tostring(why)); clean(why, "gloves")
      ck(T:EnchantProblem("CHEST", "striking") ~= nil, "a weapon enchant doesn't go on the chest")
      -- costs: Classic dust and essence, the cat's own ore, Trade Gold
      local cost = T:EnchantCost("CHEST", 2)
      local want = {}
      for _, m in ipairs(cost.mats) do want[m[1]] = m[2] end
      ck(want.souldust == 4 and want.astraless == 1 and want.thorium == 60, "rank 2 chest: 4 Soul Dust, 1 Greater Astral Essence, 60 Thorium Ore")
      ck(cost.gold >= T.ENCHANT_GOLD_FLOOR(2), "Trade Gold, at least the floor")
      local wcost = T:EnchantCost("MAINHAND", 2)
      for _, m in ipairs(wcost.mats) do if m[1] == "souldust" then ck(m[2] == 6, "weapons take more dust") end end
      -- higher ranks take the raid tiers by slot: weapons tier 9, chest tier 7, cloak tier 8
      local function has(cost, k) for _, m in ipairs(cost.mats) do if m[1] == k then return m[2] end end end
      ck(has(T:EnchantCost("MAINHAND", 4), "obsidian") and has(T:EnchantCost("CHEST", 4), "darkiron")
        and has(T:EnchantCost("BACK", 4), "elementium"), "raid materials by slot")
      ck(has(T:EnchantCost("MAINHAND", 6), "nexus") == 1, "rank 6 takes a Nexus Crystal")
      ck(has(T:EnchantCost("CHEST", 4, "MAGE"), "mooncloth") and has(T:EnchantCost("CHEST", 4, "ROGUE"), "primalbat"), "each cat pays with its own cloth or leather")
      -- not enough: refused, nothing taken
      why = T:EnchantProblem("CHEST", "health")
      ck(why and why:find("Soul Dust", 1, true), "short of dust: " .. tostring(why)); clean(why, "short")
      ck(not T:ApplyEnchant("CHEST", "health"), "refused")
      -- pay it
      for _, m in ipairs(cost.mats) do s.mats[m[1]] = m[2] + 1 end
      s.gold = cost.gold + 5
      local eq = T:GearEquipped()
      for k in pairs(eq) do eq[k] = nil end
      local p0 = T:CombatStats().power
      ck(T:ApplyEnchant("CHEST", "health") == true, "enchanted")
      for _, m in ipairs(cost.mats) do ck(s.mats[m[1]] == 1, "paid " .. m[1]) end
      ck(math.abs(s.gold - 5) < 1, "paid the Trade Gold")
      local e = T:EnchantState().CHEST
      ck(e and e.key == "health" and e.rank == 2, "saved as { key, rank }")
      -- no chest piece: the enchant waits
      ck(T:CombatStats().power == p0, "an empty slot gives nothing")
      local chest
      for _, it in ipairs(T.GEAR_LIST) do if it.slot == "CHEST" and it.req <= 25 and not it.retired and T:GearUsable(it, c) and not it.crafted then chest = it; break end end
      local bag = T:Bag()
      bag[chest.id] = 1
      local before = T:CombatStats(c, chest, "CHEST")
      cd.gearEnchant = {}
      local plain = T:CombatStats(c, chest, "CHEST")
      cd.gearEnchant = { CHEST = { key = "health", rank = 2 } }
      ck(before.sta == plain.sta + 3, "the comparison of a chest piece counts the enchant: " .. before.sta .. " " .. plain.sta)
      T:EquipGear(chest.id, "CHEST")
      local st1 = T:CombatStats()
      ck(st1.sta == plain.sta + 3 and st1.power > p0, "worn: +3 Stamina")
      -- it stays on the slot when the gear changes
      local chest2
      for _, it in ipairs(T.GEAR_LIST) do if it.slot == "CHEST" and it.id ~= chest.id and it.req <= 25 and not it.retired and T:GearUsable(it, c) and not it.crafted then chest2 = it; break end end
      bag[chest2.id] = 1
      T:EquipGear(chest2.id, "CHEST")
      ck(T:EnchantState().CHEST and T:EnchantState().CHEST.key == "health", "the enchant stays on the slot")
      cd.gearEnchant = {}
      local p2 = T:CombatStats().sta
      cd.gearEnchant = { CHEST = { key = "health", rank = 2 } }
      ck(T:CombatStats().sta == p2 + 3, "and works on the new piece")
      -- a two-hander empties the off hand: its enchant stops counting
      cd.gearEnchant.OFFHAND = { key = "shield", rank = 2 }
      local sh
      for _, it in ipairs(T.GEAR_LIST) do if it.sub == "shield" and it.req <= 25 and not it.retired and T:GearUsable(it, c) then sh = it; break end end
      local th
      for _, it in ipairs(T.GEAR_LIST) do if it.slot == "2H" and it.req <= 25 and not it.retired and T:GearUsable(it, c) then th = it; break end end
      bag[sh.id] = 1; bag[th.id] = 1
      T:EquipGear(sh.id, "OFFHAND")
      local withShield = T:CombatStats()
      local cmp = T:CombatStats(c, th, "MAINHAND")
      cd.gearEnchant.OFFHAND = nil
      local cmpPlain = T:CombatStats(c, th, "MAINHAND")
      ck(cmp.sta == cmpPlain.sta, "a two-hander's comparison leaves the off hand's enchant out")
      cd.gearEnchant.OFFHAND = { key = "shield", rank = 2 }
      -- an upgrade replaces the old one and costs the new one in full; the same rank again is refused
      why = T:EnchantProblem("CHEST", "health", 2)
      ck(why and why:find("already", 1, true), "the same enchant again: " .. tostring(why))
      -- the level caps a saved rank (a test cat brought down in level)
      cd.gearEnchant.CHEST = { key = "health", rank = 6 }
      local _, dd, rr, saved = T:SlotEnchant("CHEST")
      ck(rr == 2 and saved == 6 and dd.name == "Lesser Health", "rank 6 works as rank 2 at level 25")
      -- removing is free
      local g0 = s.gold
      ck(T:RemoveEnchant("CHEST") and not T:EnchantState().CHEST and s.gold == g0, "removed for free")
      ck(not T:RemoveEnchant("CHEST"), "nothing to remove")

      -- the weapon glows: Crusader shines with the holy tint
      cd.level = 60
      local sword
      for _, it in ipairs(T.GEAR_LIST) do if it.slot == "1H" and it.sub == "sword" and not it.retired and T:GearUsable(it, c) and not it.name:lower():find("fire") then sword = it; break end end
      bag[sword.id] = 1
      T:EquipGear(sword.id, "MAINHAND")
      cd.gearEnchant.MAINHAND = { key = "striking", rank = 6 }
      local look = T:GearAppearance(c)
      local holy = T.KeywordTint("holy")
      ck(look.main and look.main.c2 == holy and look.main.enchanted == "Crusader", "Crusader glows holy")
      -- a party friend's cat with the same weapon doesn't take this cat's glow (enchants aren't sent)
      local _, _, _, flook = T.PartyParse("U1;" .. T:PartyPayloadParts())
      ck(flook and flook.main and flook.main.id == look.main.id, "the party message has the weapon")
      ck(flook and flook.main and not flook.main.enchanted and flook.main.c2 ~= holy, "a party friend's weapon doesn't glow with this cat's enchant")
      ck(T:GearAppearance(c).main.enchanted == "Crusader", "and this cat still glows after")
      cd.gearEnchant.MAINHAND = { key = "striking", rank = 2 }
      look = T:GearAppearance(c)
      ck(look.main and look.main.c2 ~= holy and not look.main.enchanted, "Lesser Striking has no glow")
      -- a preview of another weapon doesn't take the worn one's glow
      cd.gearEnchant.MAINHAND = { key = "striking", rank = 6 }
      local other
      for _, it in ipairs(T.GEAR_LIST) do if it.slot == "1H" and it.id ~= sword.id and not it.retired and T:GearUsable(it, c) then other = it; break end end
      look = T:GearAppearance(c, other)
      ck(look.main and not look.main.enchanted, "the previewed weapon isn't marked enchanted")
    ''', "enchants")


def _balance(seed, load_addon):
    # all the best enchants together, on a cat in level 60 blues, are worth about one blue piece
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
      for _, cl in ipairs(T.CLASSES) do
        local c = cl.key
        T:SetClass(c)
        T:CD(c).level = 60
        local bag, eq = T:Bag(), T:GearEquipped()
        for k in pairs(eq) do eq[k] = nil end
        for _, it in ipairs(T.GEAR_LIST) do
          if it.q == 3 and it.req >= 55 and it.req <= 60 and not it.retired and not it.crafted and T:GearUsable(it, c) and T:GearSuits(it, c) then
            bag[it.id] = (bag[it.id] or 0) + 1
          end
        end
        T:EquipBestGear(c)
        local p0 = T:CombatStats(c).power
        local loss, n = 0, 0
        for k, id in pairs(eq) do
          eq[k] = nil; loss = loss + (p0 - T:CombatStats(c).power); eq[k] = id; n = n + 1
        end
        local blue = loss / math.max(1, n)
        local st = T:EnchantState(c)
        for _, slot in ipairs(T.ENCHANT_SLOTS) do
          local bestp, bestl = 0, nil
          for _, line in ipairs(T.ENCHANTS_FOR_SLOT[slot]) do
            st[slot] = { key = line.key, rank = line.top }
            local p = T:CombatStats(c).power - p0
            if p > bestp then bestp, bestl = p, line.key end
            st[slot] = nil
          end
          if bestl then st[slot] = { key = bestl, rank = T.ENCHANT_MAX_RANK } end
        end
        local gain = T:EnchantPower(c)
        ck(gain > 0.3 * blue and gain < 1.3 * blue, string.format("%s: every enchant together (+%d) is about one blue piece (%.0f)", c, gain, blue))
        ck(gain < 0.06 * p0, c .. ": a small share of the cat's Power")
        for k in pairs(st) do st[k] = nil end
      end
    ''', "balance")


def _disenchant(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
      T:SetClass("MAGE")
      local c = "MAGE"
      clearMats(c)
      local s = T:ProfState()
      local bag, eq = T:Bag(), T:GearEquipped()
      for k in pairs(bag) do bag[k] = nil end
      for k in pairs(eq) do eq[k] = nil end
      local coins0 = T.db.coins
      local function find(q, lo, hi, extra)
        for _, it in ipairs(T.GEAR_LIST) do
          if it.q == q and it.ilvl >= lo and it.ilvl <= hi and not it.crafted and not it.retired and (not extra or extra(it)) then return it end
        end
      end
      -- tiers by item level
      ck(T.DisenchantTier(15).dust == "strangedust" and T.DisenchantTier(28).dust == "souldust" and T.DisenchantTier(45).shard == "radiantshard"
        and T.DisenchantTier(70).ess == "eternaless", "Classic tiers by item level")
      local green = find(2, 10, 18)
      bag[green.id] = 2
      local counts = {}
      for _ = 1, 400 do
        for _, g in ipairs(T.DisenchantRoll(green)) do counts[g[1]] = (counts[g[1]] or 0) + 1 end
      end
      ck((counts.strangedust or 0) > 230 and (counts.magicess or 0) > 40 and (counts.glimmershard or 0) > 3, "a green: mostly dust, some essence, a few shards")
      local blue = find(3, 52, 55)
      ck(T.DisenchantRoll(blue)[1][1] == "brilliantshard", "a level 52 blue: a Large Brilliant Shard")
      local epic = find(4, 60, 80)
      ck(T.DisenchantRoll(epic)[1][1] == "nexus", "a high epic: a Nexus Crystal")
      -- spares only; not crafted, not reforged
      eq.FINGER1 = nil
      local ok, got = T:Disenchant(green.id)
      ck(ok and bag[green.id] == 1 and #got >= 1 and s.mats[got[1][1]] == got[1][2], "one copy into the bag's materials")
      ok = T:Disenchant(green.id)
      ck(ok and bag[green.id] == nil, "the second copy")
      ck(not T:Disenchant(green.id), "none left")
      local worn
      for _, it in ipairs(T.GEAR_LIST) do if it.q == 2 and it.slot == "HEAD" and not it.crafted and not it.retired and T:GearUsable(it, c) and it.req <= T:CD(c).level then worn = it; break end end
      if worn then
        bag[worn.id] = 1; T:EquipGear(worn.id, "HEAD")
        local why = T:DisenchantProblem(worn.id)
        ck(why and why:find("spare", 1, true), "a worn item stays: " .. tostring(why)); clean(why, "worn")
      end
      local crafted
      for _, it in ipairs(T.GEAR_LIST) do if it.crafted and it.q == 2 then crafted = it; break end end
      bag[crafted.id] = 1
      ck(T:DisenchantProblem(crafted.id):find("Crafted", 1, true), "crafted gear can't be disenchanted")
      -- junk: what Sell junk would sell, the found Uncommon to Epic part of it
      T:CD(c).level = 60
      local bad = find(2, 5, 12, function(it) return T:GearUsable(it, c) and it.slot == "WRIST" end)
      local good = find(3, 55, 63, function(it) return T:GearUsable(it, c) and it.slot == "WRIST" and it.req <= 60 end)
      if bad and good then
        bag[good.id] = 1; T:EquipGear(good.id, "WRIST")
        bag[bad.id] = 3
        local _, n = T:DisenchantableJunk()
        ck(n >= 3, "the worse bracers are junk: " .. n)
        local done = T:DisenchantJunk()
        ck(done == n and not bag[bad.id] and bag[good.id] == 1, "junk disenchanted, the worn piece kept")
      end
      ck(T.db.coins == coins0, "disenchanting pays no TapCoins: " .. tostring(T.db.coins) .. " vs " .. tostring(coins0))
    ''', "disenchant")


def _reforge(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
      T:SetClass("ROGUE")
      local c = "ROGUE"
      local cd = T:CD(c)
      cd.level = 60
      clearMats(c)
      local s = T:ProfState()
      local craft = T:CraftProf()
      local d = T:DepthState()
      local bag, eq = T:Bag(), T:GearEquipped()
      for k in pairs(eq) do eq[k] = nil end
      local function find(q, test)
        for _, it in ipairs(T.GEAR_LIST) do
          if it.q == q and not it.crafted and not it.retired and not it.suffix and it.id < T.CUSTOM_ID_BASE and T:GearUsable(it, c) and it.req <= 60 and (not test or test(it)) then return it end
        end
      end
      local blue = find(3, function(it) return it.slot == "CHEST" and (it.statStr or ""):find("agi") end)
      ck(blue, "a blue chest piece")
      local rf = T.ReforgedGear(blue.id)
      ck(rf and rf.id == T.SUFFIX_ID_BASE + blue.id * 100 + 98 and rf.base == blue.id and rf.reforged, "the id scheme, base and flag")
      ck(rf.ilvl == blue.ilvl + 2 and rf.q == blue.q and rf.req == blue.req and rf.slot == blue.slot, "+2 item levels, same quality, level and slot")
      local bs, rs = T.GearStats(blue), T.GearStats(rf)
      for k, v in pairs(bs) do
        if k ~= "spd" then ck(rs[k] > v and rs[k] <= math.max(v + 1, v * 1.12 + 0.5), "about 10% more " .. k .. ": " .. v .. " -> " .. rs[k]) end
      end
      ck(T.ReforgedGear(blue.id) == rf, "made once")
      ck(T.GEAR_LIST[#T.GEAR_LIST] ~= rf, "not in the gear list (no loot, no Compendium entry of its own)")
      for _, pool in pairs(T.WORLD_POOL) do for _, it in ipairs(pool) do ck(it ~= rf, "never loot") end end
      ck(T:GearSellValue(rf) == T:GearSellValue(blue), "sells for the plain item's price")
      ck(T.ReforgedGear(rf.id) == nil, "a reforged item can't be reforged again")
      -- refusals
      local suffixIt
      for id, it in pairs(T.GEAR) do if it.suffix and it.suffix ~= 98 and it.suffix ~= 99 then suffixIt = it; break end end
      bag[suffixIt.id] = 1
      ck(T:ReforgeProblem(suffixIt.id):find("random bonus", 1, true), "suffix items can't be reforged")
      local crafted
      for _, it in ipairs(T.GEAR_LIST) do if it.crafted and it.q >= 2 then crafted = it; break end end
      bag[crafted.id] = 1
      ck(T:ReforgeProblem(crafted.id):find("Masterwork", 1, true), "crafted gear: Masterwork instead")
      ck(T:ReforgeProblem(blue.id):find("have", 1, true), "not in the bag")
      bag[blue.id] = 1
      T:EquipGear(blue.id, "CHEST")
      d.rep[craft] = 3000   -- Expert
      local why = T:ReforgeProblem(blue.id)
      ck(why and why:find("Master rank", 1, true), "a Rare item needs Master: " .. tostring(why)); clean(why, "rank")
      d.rep[craft] = 15000
      why = T:ReforgeProblem(blue.id)
      ck(why and why:find("Black Dragonscale", 1, true), "a Rare item's catalyst for a skinner: Black Dragonscale: " .. tostring(why)); clean(why, "catalyst")
      s.mats.blackscale = 1
      why = T:ReforgeProblem(blue.id)
      ck(why and why:find("daily", 1, true), "daily materials: " .. tostring(why))
      s.mats.curedhide = 3; s.mats.enchleather = 2
      d.marks = nil; d.marksEver = nil
      d.rep[craft] = 15000
      local m0 = T:GuildMarks(craft)
      T:SpendGuildMarks(craft, m0)
      why = T:ReforgeProblem(blue.id)
      ck(why and why:find("Guild Marks", 1, true), "marks: " .. tostring(why))
      T:AddGuildMarks(craft, 4000)
      T.db.coins = 399
      why = T:ReforgeProblem(blue.id)
      ck(why and why:find("400 TapCoins", 1, true), "the forge fee: " .. tostring(why)); clean(why, "fee")
      T.db.coins = 1000
      local power0 = T:CombatStats().power
      local reforged0 = T.db.stats.reforged or 0
      local ok, out = T:Reforge(blue.id)
      ck(ok and out == rf, "reforged")
      ck(T.db.coins == 600 and T:GuildMarks(craft) == 0 and (s.mats.blackscale or 0) == 0
        and (s.mats.curedhide or 0) + (s.mats.enchleather or 0) == 1, "paid: fee, marks, catalyst, 4 daily materials")
      ck(not bag[blue.id] and bag[rf.id] == 1 and eq.CHEST == rf.id, "the worn copy swapped in place")
      ck(T:CombatStats().power > power0, "the cat is stronger")
      ck(T.db.stats.reforged == reforged0 + 1 and T:ReforgedCount() == 1 and d.reforged == 1, "counted")
      ck(T:ReforgeProblem(rf.id):find("once", 1, true), "once per item")
      -- Uncommon needs Expert, Epic Grand Master
      local green = find(2, function(it) return it.slot ~= "CHEST" end)
      bag[green.id] = 1
      d.rep[craft] = 2999
      ck(T:ReforgeProblem(green.id):find("Expert", 1, true), "Uncommon needs Expert")
      local epic = find(4)
      bag[epic.id] = 1
      d.rep[craft] = 15000
      ck(T:ReforgeProblem(epic.id):find("Grand Master", 1, true), "Epic needs Grand Master")
      ck(T.REFORGE[2].coins == 150 and T.REFORGE[3].coins == 400 and T.REFORGE[4].coins == 1200, "forge fees 150, 400, 1,200")
      -- item sets: a reforged set piece is its plain piece
      local setId, si
      for id, x in pairs(T.SET_OF) do
        local it = T.GEAR[id]
        if it and it.q >= 2 and it.q <= 4 and not it.crafted and not it.suffix and not it.retired and id < T.CUSTOM_ID_BASE then setId, si = id, x; break end
      end
      if setId then
        local rset = T.ReforgedGear(setId)
        ck(T.SET_OF[rset.id] == si, "the reforged piece is in its set")
        local n, seen = T:SetPiecesWorn(si, c, { CHEST = rset.id })
        ck(n == 1 and seen[setId], "worn: counts as the plain piece in the set's list")
      end
      local set = T.ReforgedBasesInto({ [rf.id] = true })
      ck(set[blue.id], "the Compendium counts the plain item as collected")
      -- a tooltip says it's reforged
      local lines = {}
      local tt = { AddLine = function(_, t) lines[#lines + 1] = tostring(t) end, AddDoubleLine = function(_, a) lines[#lines + 1] = tostring(a) end }
      T:GearTooltip(tt, rf)
      local text = table.concat(lines, " / ")
      ck(text:find("Reforged by your guild", 1, true), "the tooltip tag: " .. text)
      -- a save with a reforged item makes it again at load
      T.GEAR[rf.id] = nil
      ck(T:RestoreForgedGear() >= 1 and T.GEAR[rf.id] and T.GEAR[rf.id].reforged, "made again from the save")
    ''', "reforge")


def _oldsave(seed, load_addon):
    # a 1.7.16 save (no enchants, no forge) loads; broken enchant entries are cleaned
    lua = load_addon(login=False)
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      TapCatForeverDB = nil
      _fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")
      local T = TapCatForever
      local db = T.db
      local cd = db.classData.WARRIOR
      cd.gearEnchant = { CHEST = { key = "health", rank = 99 }, HEAD = { key = "health", rank = 1 }, MAINHAND = "junk",
        BACK = { key = "nonsense", rank = 2 }, FEET = { key = "bootsta", rank = 4 }, WRIST = { key = "strength", rank = -1 } }
      cd.bag = cd.bag or {}
      local mwBase
      for _, it in ipairs(T.GEAR_LIST) do if it.crafted and it.q == 2 then mwBase = it; break end end
      local mwId = T.SUFFIX_ID_BASE + mwBase.id * 100 + 99
      cd.bag[mwId] = 1
      TapCatForeverDB = db
      T.db = nil
      _fire("ADDON_LOADED", "TapCatForever")
      local fails = {}
      local st = T:EnchantState("WARRIOR")
      if not (st.CHEST and st.CHEST.rank == 6) then fails[#fails + 1] = "rank 99 becomes the top rank" end
      if st.HEAD or st.MAINHAND or st.BACK or st.WRIST then fails[#fails + 1] = "junk entries dropped" end
      if not (st.FEET and st.FEET.rank == 3) then fails[#fails + 1] = "a missing rank becomes the one below" end
      if not (T.GEAR[mwId] and T.GEAR[mwId].masterwork) then fails[#fails + 1] = "a saved Masterwork is made again" end
      local ok = pcall(T.CombatStats, T, "WARRIOR")
      if not ok then fails[#fails + 1] = "Power works" end
      return table.concat(fails, "; ")
    ''')
    ck(not r, "old save: " + str(r))


def _window(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
      T:SetClass("WARRIOR")
      local c = "WARRIOR"
      T:CD(c).level = 60
      local d = T:DepthState()
      d.qm = d.qm or {}; d.qm[T.FORMULA_KEY] = 6
      d.rep[T:CraftProf()] = 30000
      local bag = T:Bag()
      for _, it in ipairs(T.GEAR_LIST) do
        if it.q >= 2 and it.q <= 4 and not it.crafted and not it.retired and not it.suffix and T:GearUsable(it, c) and it.req <= 60 then
          bag[it.id] = 2
          if #T:ReforgeCandidates() >= 9 then break end
        end
      end
      local chat0 = #_chat
      ck(T:ToggleForge(), "the Forge opens")
      local f = T.forge
      local function tipText(frame)
        local lines = {}
        GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
        GameTooltip.AddDoubleLine = function(_, a, b) lines[#lines + 1] = tostring(a) .. " " .. tostring(b) end
        local fn = frame:GetScript("OnEnter")
        if fn then fn(frame) end
        GameTooltip.AddLine = nil; GameTooltip.AddDoubleLine = nil
        return table.concat(lines, " / ")
      end
      -- the enchant page: a row per slot, the options of the chosen slot
      ck(#f.enchantView.slots == #T.ENCHANT_SLOTS, "a row per slot")
      for _, slot in ipairs(T.ENCHANT_SLOTS) do
        f.slot = slot; f:Refresh()
        clean(f.sub:GetText(), "sub")
        local shown = 0
        for _, o in ipairs(f.enchantView.opts) do
          if o:IsShown() then
            shown = shown + 1
            clean(o.name:GetText(), "option name"); clean(o.cost:GetText(), "option cost")
            local tip = tipText(o)
            ck(tip:find("Ranks:", 1, true) and tip:find("Costs:", 1, true), slot .. ": the tooltip explains ranks and cost: " .. tip)
            clean(tip, "option tooltip")
          end
        end
        ck(shown == #T.ENCHANTS_FOR_SLOT[slot], slot .. ": every enchant shown")
      end
      for _, r in ipairs(f.enchantView.slots) do clean(tipText(r), "slot tooltip") end
      -- enchant from the window
      local s = T:ProfState()
      for key in pairs(T.MAT_BY_KEY) do s.mats[key] = 1000 end
      s.gold = 1e15
      f.slot = "CHEST"; f:Refresh()
      local o = f.enchantView.opts[1]
      ck(T:EnchantProblem("CHEST", o.line.key, o.rank) == nil, "the Enchant button works with everything paid")
      o.go:GetScript("OnClick")(o.go)
      ck(T:EnchantState().CHEST and T:EnchantState().CHEST.rank == 6, "enchanted from the window")
      ck(o.go:GetText() == "Upgrade", "now it is on")
      -- remove asks twice
      local rm = f.enchantView.remove
      rm:GetScript("OnClick")(rm)
      ck(T:EnchantState().CHEST and rm:GetText() == "Sure?", "remove asks first")
      rm:GetScript("OnClick")(rm)
      ck(not T:EnchantState().CHEST, "removed")
      -- reforge page: rows, paging, two clicks
      f.page = "reforge"; f.list = 1; f:Refresh()
      clean(f.sub:GetText(), "reforge sub"); clean(f.foot:GetText(), "reforge foot")
      local rows = 0
      for _, r in ipairs(f.listView.rows) do if r:IsShown() then rows = rows + 1; clean(tipText(r), "reforge tooltip"); clean(r.info:GetText(), "reforge cost") end end
      ck(rows == 6 and f.listView.next:IsShown(), "six rows and a next page")
      T:AddGuildMarks(T:CraftProf(), 100000); T.db.coins = 1e6
      for _, rr in ipairs(T.RARE_FINDS.mining) do s.mats[rr.key] = 10 end
      local r1 = f.listView.rows[1]
      local it = r1.item
      r1.go:GetScript("OnClick")(r1.go)
      ck(r1.go:GetText() == "Sure?" and (bag[it.id] or 0) == 2, "reforge asks first")
      r1.go:GetScript("OnClick")(r1.go)
      ck((bag[it.id] or 0) == 1 and bag[T.ReforgedGear(it.id).id] == 1, "reforged from the window")
      -- disenchant page
      f.page = "disenchant"; f.list = 1; f:Refresh()
      clean(f.sub:GetText(), "disenchant sub")
      ck(f.listView.junk:IsShown(), "the junk button")
      clean(tipText(f.listView.junk), "junk tooltip")
      local r2 = f.listView.rows[1]
      local de = r2.item
      local n0 = bag[de.id]
      r2.go:GetScript("OnClick")(r2.go)
      if de.q >= 3 then r2.go:GetScript("OnClick")(r2.go) end
      ck((bag[de.id] or 0) == n0 - 1, "disenchanted from the window")
      clean(tipText(f.listView.rows[1]), "disenchant tooltip")
      -- the Gear page's button and the paperdoll slot hooks
      T:ToggleForge()
      ck(not f:IsShown(), "closes")
      ck(T.UI.Builders.gear and T.UI.ForgeGearButton, "the Gear page builder calls the Forge button")
      local tip = {}
      local tt = { AddLine = function(_, t) tip[#tip + 1] = tostring(t) end }
      T:GearEquipped().CHEST = nil
      T:EnchantState().CHEST = { key = "health", rank = 3 }
      T:ForgeSlotTooltip(tt, "CHEST")
      local text = table.concat(tip, " / ")
      ck(text:find("Enchant Chest - Health", 1, true) and text:find("empty", 1, true) and text:find("Ctrl-click", 1, true), "the slot tooltip: " .. text)
      clean(text, "slot tooltip")
      _ctrl = true
      ck(T:ForgeSlotClick("BACK", "LeftButton") and f:IsShown() and f.page == "enchant" and f.slot == "BACK", "Ctrl-click opens the slot")
      _ctrl = false
      ck(not T:ForgeSlotClick("HEAD", "LeftButton"), "a plain click is left alone")
      for i = chat0 + 1, #_chat do ck(not tostring(_chat[i]):find("hit a problem", 1, true), "no errors: " .. tostring(_chat[i])) end
    ''', "window")


def _boosts(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
      T.db.ui.testMode = true
      local keys = {}
      for _, b in ipairs(T.TEST_BOOSTS) do if b.group == "Enchanting" then keys[b.key] = b end end
      ck(keys.ench_formulas and keys.ench_formulas.all and keys.ench_mats and keys.ench_marks and keys.ench_kit
        and keys.ench_items and keys.ench_best and keys.ench_clear, "the Enchanting boosts are registered")
      for k, b in pairs(keys) do ck(k:find("^ench_"), "prefixed key " .. k); clean(b.label, "boost label") end
      T:SetClass("PRIEST")
      T:CD("PRIEST").level = 60
      ck(T:TestBoost("ench_formulas") and T:EnchantFormulaRank() == 6, "every formula")
      ck(T:TestBoost("ench_mats") and T:ProfState().mats.nexus >= 100, "materials")
      local m0 = T:GuildMarks()
      ck(T:TestBoost("ench_marks") and T:GuildMarks() == m0 + 20000, "marks")
      ck(T:TestBoost("ench_kit") and T:ProfState().mats.righteousorb >= 5, "catalysts")
      ck(T:TestBoost("ench_items") and #T:ReforgeCandidates() >= 1, "finds to reforge")
      ck(T:TestBoost("ench_best") and T:EnchantState().CHEST, "best enchants")
      ck(T:TestBoost("ench_clear") and next(T:EnchantState()) == nil, "cleared")
      ck(T:TestBoostAll("Enchanting") >= 4, "the group's All")
    ''', "boosts")
