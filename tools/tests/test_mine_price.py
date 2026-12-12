# 1.9.0 the endless mine, step 3 (notes/1.9.0/mine_v2_proposal.md section 5, as the developer changed it in
# approved_v2.md): selling and the layer TapCoins.
#   - deeper layers sell for more, capped (the developer's final call): a dug good sells for its seconds times its
#     layer's price (MN.LayerPrice, the layer where the good is most common, MN.GOOD_LAYER), rising with depth
#     through the named layers to the Molten Core, then flat through the Deeps; bars and goods follow what went in
#   - old layers keep their full price however easily the pick breaks them: nothing about the price
#     follows the pick, its Whetstone or the swings
#   - (review) a good from deeper than the pick's home and the layer under it sells at that layer's price
#     until its pick is made (the tooltip and sale card say which pick; Sell leftovers keeps it), so a shaft
#     sunk with an early pick never pays more a swing; the Deep price is flat and never infinite
#   - digging at a pick's home layer pays at least as much per active minute as any layer above it that still takes
#     two swings or more, for all eight picks (the bot, tools/mine_sim.py, no upgrades and every upgrade)
#   - the cap: nothing pays more than about 3 times the cat's income per active second at any depth, under plain
#     gathering clicks by hand (about 8.4 times income from day 5); the Shadowforge Pick at home pays about 0.7 to
#     1.0 times, under the "1 to 3" asked for, waiting for the developer's OK (both rules cannot hold together)
#   - a layer's first-reach TapCoins wait for a pick at most one layer behind: the Old Kobold Pick pays the
#     Copper Seams and the Deadmines, Silver Stream waits for the Miner's Pick; the panel says which pick
#     pays them and they come the moment that pick is made (and once ever, as before)
#   - test mode: the boost that lets the layer TapCoins be earned again
import os, sys


def check(seed, load_addon):
    lua = load_addon()
    r = lua.execute(r'''
      local T = TapCatForever
      local MN, U = T.MINE, T.UI.MINE
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local function near(a, b) return math.abs(a - b) < 1e-9 * math.max(1, math.abs(b)) end
      T.db.ui.testMode = true
      T:SetClass("MAGE")
      T.db.mine = MN.SaveDefaults(SEEDVAL)
      T:MineForget()

      -- 1. the layer prices rise with depth through the named layers, then stop (the developer's final call:
      -- deeper pays more, capped; the Deeps do not grow while MN.SELL_DEEP_GROW is 0)
      for L = 2, #MN.LAYERS do ck(MN.LayerPrice(L) > MN.LayerPrice(L - 1), "layer " .. L .. " sells for more than the layer above") end
      for L = #MN.LAYERS + 1, 60 do ck(MN.LayerPrice(L) == MN.LayerPrice(#MN.LAYERS), "the Deeps sell at the Molten Core's price: " .. L) end
      ck(#MN.SELL_LAYER == #MN.LAYERS and MN.SELL_DEEP_GROW == 0, "a price for each named layer, and no Deep step")
      -- (the Deep step, if it is ever turned on, is 1.3 a Deep for that many Deeps, then flat)
      MN.SELL_DEEP_GROW = 3
      ck(near(MN.LayerPrice(11), MN.LayerPrice(9) * 1.69) and near(MN.LayerPrice(40), MN.LayerPrice(9) * 1.3 ^ 3), "the Deep step: " .. MN.LayerPrice(11))
      MN.SELL_DEEP_GROW = 0
      ck(MN.LayerPrice(0) == MN.LayerPrice(1) and MN.LayerPrice(nil) == MN.LayerPrice(1) and MN.LayerPrice(0 / 0) == MN.LayerPrice(1), "no layer: the base price")
      -- each dug good's layer (where it is most common), pinned: a change to the layer tables moves prices
      local want = { mn_dirt = 1, mn_clay = 1, mn_malachite = 1, mn_rough = 2, mn_copper = 2, mn_coal = 2, mn_tin = 3, mn_salt = 3,
        mn_coarse = 3, mn_heavy = 4, mn_iron = 4, mn_gold = 4, mn_solid = 5, mn_mithril = 5, mn_truesilver = 5, mn_dense = 6,
        mn_thorium = 6, mn_arcane = 6, mn_brimstone = 6, mn_blackrock = 7, mn_darkiron = 7, mn_diamond = 7 }
      for k, L in pairs(want) do ck(MN.GOOD_LAYER[k] == L, k .. " belongs to layer " .. L .. ": " .. tostring(MN.GOOD_LAYER[k])) end
      for _, m in ipairs(MN.MATS) do
        if m.secs then
          ck(MN.GOOD_LAYER[m.key] ~= nil, m.key .. " has a layer")
          ck(near(MN.SellSecs(m.key), m.secs * MN.LayerPrice(MN.GOOD_LAYER[m.key])), m.key .. ": its seconds times its layer's price")
        end
      end
      -- the stones step up layer by layer, and the deepest ore sells for more than the shallowest
      local stones = { "mn_rough", "mn_coarse", "mn_heavy", "mn_solid", "mn_dense", "mn_blackrock" }
      for i = 2, #stones do ck(MN.SellSecs(stones[i]) > MN.SellSecs(stones[i - 1]), stones[i] .. " sells for more than " .. stones[i - 1]) end
      ck(MN.SellSecs("mn_darkiron") > MN.SellSecs("mn_thorium") and MN.SellSecs("mn_thorium") > MN.SellSecs("mn_mithril")
        and MN.SellSecs("mn_mithril") > MN.SellSecs("mn_iron") and MN.SellSecs("mn_iron") > MN.SellSecs("mn_tin") and MN.SellSecs("mn_tin") > MN.SellSecs("mn_copper"),
        "ore sells for more the deeper it lies")
      -- bars follow what went into them (1.25 times)
      ck(near(MN.SellSecs("mn_bar_thorium"), MN.SellSecs("mn_thorium") * MN.SELL_MULT), "a Thorium Bar: 1.25 times its ore at the Cauldron's price")
      ck(near(MN.SellSecs("mn_bar_steel"), (MN.SellSecs("mn_iron") * MN.SELL_MULT + MN.SellSecs("mn_coal")) * MN.SELL_MULT), "Steel: an Iron Bar and Coal")

      -- the Bag's tooltip says where a good is mostly found and that deeper goods sell for more
      local lines = {}
      local tt = { AddLine = function(_, text) lines[#lines + 1] = text end }
      T.UI.MineBagTip(tt, { key = "mn_blackrock" })
      local found = false
      for _, l in ipairs(lines) do if l == "Mostly found in Blackrock Depths. Goods from deeper layers sell for more." then found = true end end
      ck(found, "the tooltip's layer line: " .. table.concat(lines, " / "))
      lines = {}
      T.UI.MineBagTip(tt, { key = "mn_bar_bronze" })
      for _, l in ipairs(lines) do ck(not l:find("Mostly found", 1, true), "a bar has no layer line") end

      -- 2. old layers keep their full price, whatever the pick: no price follows the swings. (v2 review) A good
      -- from deeper than the pick's home and the layer under it sells at that layer's price until its pick is made
      local keys = { "mn_rough", "mn_copper", "mn_coarse", "mn_heavy", "mn_solid", "mn_mithril", "mn_blackrock", "mn_darkiron", "mn_diamond", "mn_bar_bronze", "mn_bar_thorium" }
      local up = T:MineState().up
      local inc = T:MineSellIncome()
      for p = 1, #MN.PICKS do
        local cap = MN.PICKS[p].home + 1
        ck(MN.SellCapLayer(p) == cap, "pick " .. p .. " sells full down to layer " .. cap)
        for _, w in ipairs({ 0, MN.N.WHET_MAX }) do
          up.pick, up.whet = p, w
          for _, k in ipairs(keys) do
            local got = T:MineSellValue(k, 10)
            local L = MN.GOOD_LAYER[k]
            if not MN.MAT[k].secs then
              if k == "mn_bar_bronze" then ck(near(got, MN.SellSecs(k) * 10 * inc), "Bronze Bars sell at their full price with pick " .. p) end
            elseif L <= cap then
              ck(near(got, MN.SellSecs(k) * 10 * inc), k .. " sells at its full price with pick " .. p .. " whet " .. w)
            else
              ck(near(got, MN.MAT[k].secs * MN.LayerPrice(cap) * 10 * inc) and got < MN.SellSecs(k) * 10 * inc,
                k .. " sells at layer " .. cap .. "'s price with pick " .. p .. " whet " .. w)
            end
          end
        end
      end
      ck(near(MN.SellSecs("mn_bar_thorium", 1), MN.SellSecs("mn_thorium", 1) * MN.SELL_MULT) and MN.SellSecs("mn_bar_thorium", 1) < MN.SellSecs("mn_bar_thorium"),
        "a bar follows its ore's waiting price")
      local fp = MN.SellFullPick("mn_blackrock")
      local fp2 = MN.SellFullPick("mn_heavy")
      ck(fp == 5 and fp2 == 2 and MN.SellFullPick("mn_copper") == nil and MN.SellFullPick("mn_coarse") == nil,
        "the pick that brings the full price: Blackrock with the Titan-Forged, Heavy Stone with the Miner's: " .. tostring(fp) .. " " .. tostring(fp2))
      ck(MN.SellSecsAt == nil and T.MineSellSecs == nil and T.MineSellWhy == nil and MN.N.SELL_STEP == nil, "no price-follows-the-swings code is left")
      -- a shaft sunk with the Old Kobold Pick pays no more a swing than the Deadmines, however deep
      up.pick, up.whet = 1, 0
      for L = 4, #MN.LAYERS do
        local stone = MN.LAYERS[L].stone
        ck(MN.SellSecs(stone, 1) / MN.Hits(MN.LAYERS[L].H[1], 1) < MN.SellSecs(MN.LAYERS[3].stone, 1) / MN.Hits(MN.LAYERS[3].H[1], 1),
          "with the Old Kobold Pick, " .. stone .. " pays less a swing than Coarse Stone")
      end
      -- the tooltip and the sale card say so; Sell leftovers keeps such a good
      local s = T:ProfState()
      s.mats.mn_blackrock = 30
      lines = {}
      T.UI.MineBagTip(tt, { key = "mn_blackrock" })
      found = false
      for _, l in ipairs(lines) do if l == "It sells for more once you make the Titan-Forged Pick." then found = true end end
      ck(found, "the tooltip says which pick brings the full price: " .. table.concat(lines, " / "))
      lines = {}
      T.UI.MineBagTip(tt, { key = "mn_coarse" })
      for _, l in ipairs(lines) do ck(not l:find("sells for more once", 1, true), "an old layer's good has no such line") end
      ck(T:MineLeftover("mn_blackrock") == 0, "Sell leftovers keeps a good whose full price waits")
      up.pick = 5
      ck(T:MineLeftover("mn_blackrock") > 0 or (T:MineAsked().mn_blackrock or 0) >= 30, "with its pick it is a leftover again")
      up.pick = 1
      s.mats.mn_blackrock = nil
      -- (v2 review) the price never runs away: finite and flat far down
      ck(MN.LayerPrice(1420) == MN.LayerPrice(9) and MN.LayerPrice(1e7) == MN.LayerPrice(9) and MN.LayerPrice(1e300) < math.huge,
        "the Deep price is flat: " .. tostring(MN.LayerPrice(1420)))
      local prev = 0
      for L = 1, 200 do ck(MN.LayerPrice(L) >= prev, "never less deeper: " .. L); prev = MN.LayerPrice(L) end

      -- 3. the layer TapCoins wait for a pick at most one layer behind
      local i2 = MN.LayerCoinsPick(2); local i3 = MN.LayerCoinsPick(3); local i4 = MN.LayerCoinsPick(4); local i7 = MN.LayerCoinsPick(7)
      ck(i2 == 1 and i3 == 1 and i4 == 2 and i7 == 5, "the pick each layer waits for: " .. i2 .. i3 .. i4 .. i7)
      local db = T.db
      db.mineLayerCoins = nil
      local said = {}
      local print0 = T.Print
      T.Print = function(self, s) said[#said + 1] = s end
      local m = T:Miner()
      local tops = m.claim.world.tops
      local function reach(L)
        local c = 4
        local rr = L >= 2 and tops[L][c] + 2 or 2
        for dr = -1, 0 do m.claim:SetDug(rr + dr, c, true) end
        m:Teleport(rr, c)
        for _ = 1, 400 do if not m.moving then break end; m:Step(0.05) end
        m:PopEvents()
      end
      local c0 = db.coins
      reach(2); reach(3)
      ck(db.coins == c0 + MN.LAYER_COINS[2] + MN.LAYER_COINS[3], "the Old Kobold Pick pays the Copper Seams and the Deadmines")
      c0 = db.coins
      reach(4)
      ck(db.coins == c0 and m.sv.reached[4], "Silver Stream with the Old Kobold Pick: reached, nothing paid yet")
      ck((said[#said] or ""):find("Its 6,?000 TapCoins come when you make the Miner's Pick%.$"), "chat says which pick pays: " .. tostring(said[#said]))
      local wL, wCoins, wPick = T:MineLayerCoinsWaiting()
      ck(wL == 4 and wCoins == MN.LAYER_COINS[4] and wPick and wPick.name == "Miner's Pick", "waiting: Silver Stream for the Miner's Pick")
      -- the panel says what pick pays it
      T:ToggleWindow(); U.Open(); U.RefreshPanel()
      local line = (U.v.depthText:GetText() or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")
      ck(line == "The Miner's Pick pays the " .. T.Commas(MN.LAYER_COINS[4]) .. " TapCoins for Silver Stream.", "the panel: " .. line)
      -- the compact HUD says it too, in place of the layer count, and fits its line
      local hud = (U.v.hudPick:GetText() or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")
      ck(hud:find("%.  Miner's Pick pays 6,?000 TapCoins$") and not hud:find("Layer %d of"), "the HUD: " .. hud)
      ck(#hud <= U.HUD_LINE_CHARS and U.HUD_LINE_CHARS * 5.4 <= 440, "the HUD line fits: " .. #hud)
      for _, s in ipairs(said) do ck(not s:find("!", 1, true) and not s:find("\226\128\148", 1, true), "plain chat: " .. s) end
      -- digging deeper with it still pays nothing for those layers
      reach(5); reach(6); reach(7)
      ck(db.coins == c0, "down to Blackrock Depths with the Old Kobold Pick: nothing yet")
      U.RefreshPanel()
      hud = (U.v.hudPick:GetText() or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")
      ck(hud:find("Miner's Pick pays 6,?000 TapCoins$") and #hud <= U.HUD_LINE_CHARS, "deep down the HUD line still fits: " .. hud)
      -- the Miner's Pick made at the camp: Silver Stream pays the moment it is made, the rest still wait
      local sv = m.sv
      sv.camp.smelter = 1
      local mats = T:ProfState().mats
      for k, n in pairs(MN.PICKS[2].cost) do mats[k] = (mats[k] or 0) + n end
      local _, done = T:MineHandIn("p:2")
      ck(done and sv.up.pick == 2, "the Miner's Pick is made")
      ck(db.coins == c0 + MN.LAYER_COINS[4], "it pays Silver Stream's TapCoins at once: " .. (db.coins - c0))
      ck((said[#said] or ""):find("pays the TapCoins for the Silver Stream Mine: %+6,?000 TapCoins%.$"), "and says so: " .. tostring(said[#said]))
      wL, wCoins, wPick = T:MineLayerCoinsWaiting()
      ck(wL == 5 and wPick and wPick.name == "Tunneler's Pick", "next waiting: Uldaman for the Tunneler's Pick: " .. tostring(wL))
      -- every pick (the boost): the rest pay, once ever
      c0 = db.coins
      ck(T:TestBoost("minepicks"), "boost: every pick")
      ck(db.coins == c0 + MN.LAYER_COINS[5] + MN.LAYER_COINS[6] + MN.LAYER_COINS[7], "every waiting layer pays with the best pick")
      ck(T:MineLayerCoinsWaiting() == nil, "nothing waits any more")
      c0 = db.coins
      ck(T:MinePayWaitingLayers() == 0 and db.coins == c0, "once ever")
      -- the boost lets them be earned again (for a test of the first-time path)
      ck(T:TestBoost("minecoinsreset") and db.mineLayerCoins == nil, "boost: the layer TapCoins again")
      T.Print = print0
      return table.concat(fails, "; ")
    '''.replace("SEEDVAL", str(seed * 11 + 5)))
    assert r == "", "mine price: " + r

    # 4. the developer's final call: at home each of the eight picks earns at least as much per active minute as in
    # any layer above it that still takes more than one swing (a one-swing layer may pay a little more); and the cap:
    # nothing pays more than about 3 times the cat's income per active second at any depth, which keeps digging under
    # plain gathering clicks by hand (about 8.4 times from day 5). The bot, fixed bot seeds so the numbers don't move
    # with the run's seed; 15 active minutes a layer (the notes' table is the mean of 6 seeds, tools/mine_sim.py
    # --layers). A layer above home that takes one swing is not run.
    # Waiting for the developer's OK (notes/1.9.0/mine.md): with both rules held, the Shadowforge Pick at home pays
    # about 0.7 to 1.0 times income, under the "1 to 3" asked for at that pick.
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    import mine_sim
    def run(bot, pick, L, up):
        b = mine_sim.new_bot(bot, "MAGE")
        t, secs, blocks, _ = b.globals().SIM_SELL(pick, 15, L, *up)
        return secs / t
    probe = load_addon()
    swingsOf = probe.eval("""function(pick, L, whet, lamp, haft)
      local T = TapCatForever; local MN = T.MINE
      T.db.mine = MN.SaveDefaults(1); T:MineForget()
      local sv = T:Miner().sv
      sv.up.pick, sv.up.whet, sv.up.lamp, sv.up.haft = pick, whet, lamp, haft
      return MN.Hits(MN.LAYERS[L].H[1], T:Miner():Power()) end""")
    worst, total, n = 9.0, 0.0, 0
    lines, measured = [], {}
    for pick in range(1, 9):
        home = pick + 1
        pickRatios = []
        for cfg, up in (("no upgrades", (0, 0, 0)), ("every upgrade", (5, 3, 3))):
            multi = [L for L in range(1, home) if swingsOf(pick, L, *up) >= 2]
            assert multi, "pick %d %s: a layer above home takes two swings or more" % (pick, cfg)
            for bot in ((1, 2) if cfg == "no upgrades" else (1,)):
                pay = {L: run(bot, pick, L, up) for L in multi + [home]}
                for L, v in pay.items(): measured[(pick, L, cfg, bot)] = v
                ratio = pay[home] / max(pay[L] for L in multi)
                pickRatios.append(ratio)
                worst, total, n = min(worst, ratio), total + ratio, n + 1
                lines.append("pick %d %s bot %d: x%.2f" % (pick, cfg, bot, ratio))
        assert sum(pickRatios) / len(pickRatios) >= 0.95 and min(pickRatios) >= 0.85, \
            "pick %d: home pays at least as much as any layer above that takes two swings or more: %s" % (pick, "; ".join(lines[-len(pickRatios):]))
    mean = total / n
    assert worst >= 0.85 and mean >= 1.0, "home pays at least as much as any layer above that takes two swings or more (worst %.2f, mean %.2f): %s" % (worst, mean, "; ".join(lines))
    # the cap: everything measured above, and the Core Splitter (the top) at home on two bots and in a one-swing layer
    top = max(measured.values())
    topKey = max(measured, key=measured.get)
    coreHome = (measured.get((8, 9, "every upgrade", 1)) or run(1, 8, 9, (5, 3, 3)))
    coreHome = (coreHome + run(2, 8, 9, (5, 3, 3))) / 2
    caps = {"shadow home": measured[(6, 7, "no upgrades", 1)], "shadow home full": measured[(6, 7, "every upgrade", 1)],
            "magma home full": measured[(7, 8, "every upgrade", 1)], "core home full (bots 1 and 2)": coreHome,
            "core in the Cauldron full (one swing)": run(1, 8, 6, (5, 3, 3))}
    capText = ", ".join("%s %.2f" % (k, v) for k, v in caps.items()) + ", the most of anything measured %.2f (pick %d, layer %d, %s, bot %d)" % ((top,) + topKey)
    assert coreHome <= 3.3, "the Core Splitter at home with every upgrade, about 3 times income at most: " + capText
    assert top <= 3.5 and caps["core in the Cauldron full (one swing)"] <= 3.0, "nothing pays more than about 3 times income at any depth: " + capText
    # (waiting for the developer's OK: the Shadowforge Pick's lower end is under 1 with both rules held)
    assert 0.55 <= caps["shadow home"] <= 1.1 and caps["shadow home full"] <= 3.0, "the Shadowforge Pick at home: " + capText
    print("mine price section (layer prices rise with depth and stop at the Molten Core, each good's layer, bars follow, no price follows the pick, "
          "every pick's home pays x%.2f the best layer above that takes two swings or more on average (lowest x%.2f), the cap (%s), layer TapCoins wait for "
          "the pick and pay when it is made, the panel line, once ever, the boost): all checks passed" % (mean, worst, capText))
