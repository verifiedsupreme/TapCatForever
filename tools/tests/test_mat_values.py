# 1.7.11 Material sell prices by tier: each gathering spot's ore, leather and cloth sells for about
# 2 seconds of what one of those spots earns (it was 1 gold for every material). The same tier sells the
# same in every family, higher tiers sell for more, cloth stays far below the cloth merchant's price,
# bandages are worth the cloth they took, and clicking a spot by hand never finds materials worth more
# than the click itself pays.
def check(seed, load_addon):
    lua = load_addon()
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local want = { 1, 10, 45, 180, 1080, 3240, 4870, 6510, 8070 }
      local prev = 0
      for i, o in ipairs(T.FAMILIES.mining.ops) do
        local v = T.MAT_BY_KEY[o[2]].value
        ck(v == want[i], o[3] .. " sells for " .. v .. " (want " .. tostring(want[i]) .. ")")
        ck(v > prev or i == 1, o[3] .. " sells for more than the tier below")
        prev = v
        for _, f in ipairs({ "skinning", "cloth" }) do
          local m = T.MAT_BY_KEY[T.FAMILIES[f].ops[i][2]]
          ck(m and m.value == v, f .. " tier " .. i .. " sells like ore (" .. tostring(m and m.value) .. ")")
        end
        -- a hand click finds 0.25 materials a roll: never worth more than the click's own gold on a spot you own one of
        local op = T.PROF_OPS[i]
        local clickGold = op.rev * math.min(1, T.PICK_SECONDS / op.time)
        ck(T.PICK_ORE_CHANCE * v <= clickGold * 1.05 + 0.3, o[3] .. ": click materials " .. T.PICK_ORE_CHANCE * v .. " vs click gold " .. clickGold)
        -- and a spot's own cycle: its materials are a small extra on top of what it earns
        ck(v <= op.rev or i == 1, o[3] .. ": a material is worth less than one cycle of one spot")
      end
      for _, c in ipairs(T.CLOTH) do
        ck(T.MAT_BY_KEY[c[1]].value * 10 < c[4], c[2] .. " sells far below the merchant's price")
      end
      for _, b in ipairs(T.BANDAGES) do
        ck(T.MAT_BY_KEY[b[1]].value == b[5] * T.MAT_BY_KEY[b[4]].value, b[2] .. " is worth the cloth it took")
      end
      -- selling really pays it, with no Renown bonus on top (Renown already gave more goods)
      local s = T:ProfState()
      s.renown = 5000
      s.mats.thorium = 10
      local g0 = s.gold
      T:SellMat("thorium", 10)
      ck(math.abs((s.gold - g0) - 10800) < 1, "10 Thorium Ore sell for 10,800 even with Renown (" .. (s.gold - g0) .. ")")
      s.mats.heavyleather = 30; g0 = s.gold
      T:SellMatStack("heavyleather")
      ck(math.abs((s.gold - g0) - 30 * 45) < 1, "a stack sells at its price (" .. (s.gold - g0) .. ")")
      -- at high Renown a spot's materials stay a small extra on top of its own gold
      for _, f in ipairs(T.FAMILY_KEYS) do
        for i, o in ipairs(T.FAMILIES[f].ops) do
          local st = s.ops[f][i]
          local was = st.n
          st.n = 1
          local matsGold = T:OpMatsPerCycle(f, i) * T.MAT_BY_KEY[o[2]].value
          local spotGold = T:OpRevenue(f, i) * (1 + 0.02 * s.renown)
          ck(matsGold <= spotGold * 0.25 or i == 1, f .. " spot " .. i .. " at Renown 5000: materials " .. matsGold .. " vs spot " .. spotGold)
          st.n = was
        end
      end
      s.renown = 0
      -- Masterwork crafted gear sells like the plain copy (it took the same materials)
      local list = T.CRAFT_RECIPES and (T.CRAFT_RECIPES.tailoring or select(2, next(T.CRAFT_RECIPES)))
      local r1 = list and list[#list]
      local base = r1 and T.GEAR[r1.gear]
      local mw = base and T.MasterworkGear(base.id)
      ck(mw and T:GearSellValue(mw) == T:GearSellValue(base) and T:GearSellValue(base) > 1,
        "Masterwork sells like the plain copy (" .. tostring(mw and T:GearSellValue(mw)) .. " vs " .. tostring(base and T:GearSellValue(base)) .. ")")
      return table.concat(fails, "; ")
    ''')
    if r:
        raise AssertionError("material values: " + r)
    print("material prices section (by tier, the same for ore, leather and cloth, higher tiers more, below the cloth merchant, bandages worth their cloth, no Renown counted twice, Masterwork like the plain copy, "
          "hand clicks never find more than they pay): all checks passed")
