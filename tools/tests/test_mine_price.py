# 1.9.0 the endless mine, step 3 (notes/1.9.0/mine_v2_proposal.md section 5, as the developer changed it in
# approved_v2.md): selling and the layer TapCoins.
#   - deeper layers sell for more (the developer's selling choice, "Deeper pays more", option (b) in mine.md): a dug
#     good sells for its seconds times its layer's price (MN.LayerPrice, the layer where the good is most common,
#     MN.GOOD_LAYER), rising with depth through the named layers, then every Deep a little more than the one above,
#     closing a quarter of what is left to MN.SELL_DEEP_MAX each Deep (never past it); bars and goods follow what went in
#   - old layers keep their full price however easily the pick breaks them: nothing about the price
#     follows the pick, its Whetstone or the swings
#   - (review) a good from deeper than the pick's home and the layer under it sells at that layer's price
#     until its pick is made (the tooltip and sale card say which pick; Sell leftovers keeps it), so a shaft
#     sunk with an early pick never pays more a swing; the Deep price is never infinite
#   - digging at a pick's home layer pays at least as much per active minute as any layer above it that still takes
#     two swings or more, for the first seven picks, to the Magmaforged Pick (the bot, tools/mine_sim.py, no upgrades
#     and every upgrade); from the Core Splitter on no price can keep that under the ceiling (notes/1.9.0/mine.md)
#   - the Shadowforge Pick at home pays about 1 x the cat's income per active second (with ore smelted)
#   - the ceiling: nothing pays more than by-hand gathering clicks from about day 5 (about 8.4 x income) at any depth,
#     a layer the pick breaks in one swing included (a Deep pick in Blackrock Depths, the Magma Halls, the Molten Core
#     or a Deep), counted with ore smelted into bars, at its worst: a Warrior (a Mining-family class, 10% faster swings,
#     as a Paladin), every upgrade, full Mastery, 20 Forge Stars and the Assay Office's ore sight (ore glints 3 cells
#     past the lamp's light, and the bot digs over to it)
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

      -- 1. the layer prices rise with depth through the named layers; (the developer's selling choice) every Deep a little
      -- more than the one above, closing MN.SELL_DEEP_CLOSE of what is left to MN.SELL_DEEP_MAX, the ceiling
      for L = 2, #MN.LAYERS do ck(MN.LayerPrice(L) > MN.LayerPrice(L - 1), "layer " .. L .. " sells for more than the layer above") end
      ck(#MN.SELL_LAYER == #MN.LAYERS and MN.SELL_DEEP_CLOSE > 0 and MN.SELL_DEEP_CLOSE < 1, "a price for each named layer, and the Deeps' step")
      local n9 = #MN.LAYERS
      ck(MN.LayerPrice(n9 + 1) > MN.LayerPrice(n9), "Deep 1 sells for more than the Molten Core")
      for L = n9 + 2, n9 + 60 do ck(MN.LayerPrice(L) > MN.LayerPrice(L - 1) and MN.LayerPrice(L) < MN.SELL_DEEP_MAX, "Deep " .. (L - n9) .. " sells for more than the one above, under the ceiling") end
      for _, k in ipairs({ 1, 2, 5, 20 }) do
        local want = MN.SELL_DEEP_MAX - (MN.SELL_DEEP_MAX - MN.LayerPrice(n9)) * (1 - MN.SELL_DEEP_CLOSE) ^ k
        ck(near(MN.LayerPrice(n9 + k), want), "Deep " .. k .. "'s price: " .. MN.LayerPrice(n9 + k))
      end
      ck(MN.SELL_DEEP_MAX - MN.LayerPrice(n9 + 20) < 0.005, "about the ceiling by Deep 20: " .. MN.LayerPrice(n9 + 20))
      -- the Shadowforge Pick's home is where "about 1 x income" is set; the ladder from there to the ceiling is short
      ck(MN.LayerPrice(7) > 4 * MN.LayerPrice(6) and MN.SELL_DEEP_MAX < 1.25 * MN.LayerPrice(7), "Blackrock Depths and the ceiling: " .. MN.LayerPrice(7))
      ck(MN.LayerPrice(n9 + 2000) <= MN.SELL_DEEP_MAX and MN.LayerPrice(n9 + 99999) == MN.LayerPrice(n9 + 2000) and MN.LayerPrice(1e300) < math.huge, "clamped, never infinite")
      ck(MN.LayerPrice(0) == MN.LayerPrice(1) and MN.LayerPrice(nil) == MN.LayerPrice(1) and MN.LayerPrice(0 / 0) == MN.LayerPrice(1), "no layer: the base price")
      -- each dug good's layer (where it is most common), pinned: a change to the layer tables moves prices
      local want = { mn_dirt = 1, mn_clay = 1, mn_malachite = 1, mn_rough = 2, mn_copper = 2, mn_coal = 2, mn_tin = 3, mn_salt = 3,
        mn_coarse = 3, mn_heavy = 4, mn_iron = 4, mn_gold = 4, mn_solid = 5, mn_mithril = 5, mn_truesilver = 5, mn_dense = 6,
        mn_thorium = 6, mn_arcane = 6, mn_brimstone = 6, mn_blackrock = 7, mn_darkiron = 7, mn_diamond = 7 }
      for k, L in pairs(want) do ck(MN.GOOD_LAYER[k] == L, k .. " belongs to layer " .. L .. ": " .. tostring(MN.GOOD_LAYER[k])) end
      -- (v2, step 5) a Deep's own goods belong to their Deep, a theme's gem to its first Deep
      ck(MN.GoodLayer("mn_d6_ore") == 15 and MN.GoodLayer("mn_d6_stone") == 15 and MN.GoodLayer("mn_d6_bar") == nil and MN.GoodLayer("mn_nightglass") == 10
        and MN.GoodLayer("mn_stormpearl") == 14, "the Deeps' goods' layers")
      ck(near(MN.SellSecs("mn_d6_ore"), 0.8 * MN.LayerPrice(15)) and near(MN.SellSecs("mn_d6_bar"), MN.SellSecs("mn_d6_ore") * MN.SELL_MULT)
        and near(MN.SellSecs("mn_d40_stone"), 0.25 * MN.LayerPrice(49)), "a Deep's ore, bar and stone sell at their Deep's price")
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

      -- the Bag's tooltip says where a good is found and that deeper goods sell for more ((1.9.1, M5) every good's tooltip)
      local lines = {}
      local tt = { AddLine = function(_, text) lines[#lines + 1] = text end }
      T.UI.MineBagTip(tt, { key = "mn_blackrock" })
      local found, deeper = false, false
      for _, l in ipairs(lines) do
        if l == "Dug in Blackrock Depths." then found = true end
        if l:find("Goods from deeper layers sell for more.", 1, true) then deeper = true end
      end
      ck(found and deeper, "the tooltip's layer line: " .. table.concat(lines, " / "))
      lines = {}
      T.UI.MineBagTip(tt, { key = "mn_bar_bronze" })
      for _, l in ipairs(lines) do ck(not l:find("^Dug ") and not l:find("deeper layers", 1, true), "a bar has no layer line: " .. l) end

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
      ck(MN.LayerPrice(1420) <= MN.SELL_DEEP_MAX and MN.LayerPrice(1e7) <= MN.SELL_DEEP_MAX and MN.LayerPrice(1e300) < math.huge,
        "the Deep price levels off under the ceiling: " .. tostring(MN.LayerPrice(1420)))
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

    # 4. the developer's selling choice ("Deeper pays more"): at home each of the first seven picks (to the Magmaforged
    # Pick) earns at least as much per active minute as in any layer above it that still takes more than one swing (a
    # one-swing layer may pay more); the Shadowforge Pick's home pays about 1 x income; and the ceiling: nothing pays
    # more than by-hand gathering clicks from about day 5 (about 8.4 x income) at any depth, a layer the pick breaks in
    # one swing included (at its worst: a Warrior with every upgrade, full Mastery, stars and ore sight). The bot, fixed bot seeds so the numbers don't move with the run's
    # seed; 15 active minutes a layer (the notes' table is the mean of 3 seeds, tools/mine_sim.py --layers). A layer
    # above home that takes one swing is not run for the home rule. From the Core Splitter on no price can keep home
    # first under the ceiling (notes/1.9.0/mine.md, "The developer's selling and waits choices").
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    import mine_sim
    def run(bot, pick, L, up, minutes=15, refined=False, cls="MAGE", maxed=False):
        b = mine_sim.new_bot(bot, cls)
        if maxed:
            b.globals().SIM_MAXED()
        # every upgrade takes the Assay Office's ore sight the account can have with that pick (mine_sim.assay_for)
        assay = mine_sim.assay_for(pick) if up != (0, 0, 0) else 0
        t, secs, blocks, _, ref = b.globals().SIM_SELL(pick, minutes, L, *(tuple(up) + (assay,)))
        return (ref if refined else secs) / t
    probe = load_addon()
    MN_HOME = {i: int(probe.eval("TapCatForever.MINE.Pick(%d).home" % i)) for i in range(1, 9)}
    swingsOf = probe.eval("""function(pick, L, whet, lamp, haft)
      local T = TapCatForever; local MN = T.MINE
      T.db.mine = MN.SaveDefaults(1); T:MineForget()
      local sv = T:Miner().sv
      sv.up.pick, sv.up.whet, sv.up.lamp, sv.up.haft = pick, whet, lamp, haft
      return MN.Hits(MN.Layer(L).H[1], T:Miner():Power()) end""")
    worst, total, n = 9.0, 0.0, 0
    lines, measured = [], {}
    for pick in range(1, 8):
        home = MN_HOME[pick]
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
        assert sum(pickRatios) / len(pickRatios) >= 0.95 and min(pickRatios) >= 0.8, \
            "pick %d: home pays at least as much as any layer above that takes two swings or more: %s" % (pick, "; ".join(lines[-len(pickRatios):]))
    mean = total / n
    assert worst >= 0.8 and mean >= 1.0, "home pays at least as much as any layer above that takes two swings or more (worst %.2f, mean %.2f): %s" % (worst, mean, "; ".join(lines))
    # the ceiling, in the layers that pay the most when a later pick breaks them in one swing, at their worst: a Warrior
    # (a Mining-family class, 10% faster swings, as a Paladin) with every upgrade, full Mastery, 20 Forge Stars and the
    # Assay Office's ore sight (3 cells past the lamp), the Deep 23 pick in Blackrock Depths, the Magma Halls, the Molten
    # Core and the richest Deeps the bot measured (Deeps 6, 8, 12 and 15; tools/mine_sim.py, 12 bot seeds, the most 8.14);
    # and the Core Splitter and Deep picks at home. Counted at what the goods sell for at their best, ore smelted into bars
    # first (1.25 times, "Make all" is one click: tools/mine_sim.py SIM_REFINED), on three bot seeds: the deep layers' luck
    # differs a lot from seed to seed (a run in ore-rich rock pays about twice one in bare rock)
    full = (5, 3, 3)
    caps = {
        "shadow home": run(1, 6, 7, (0, 0, 0), refined=True), "shadow home full": run(1, 6, 7, full, refined=True),
        "core home full": run(1, 8, 9, full, refined=True), "Deep 4 pick home full": run(1, 12, 13, full, refined=True),
        "Deep 14 pick home full": run(1, 22, 23, full, refined=True),
    }
    for bot in (1, 2, 3):
        for name, L in (("Blackrock Depths", 7), ("the Magma Halls", 8), ("the Molten Core", 9), ("Deep 6", 15),
                        ("Deep 8", 17), ("Deep 12", 21), ("Deep 15", 24)):
            caps["Deep 23 pick in %s (one swing), Warrior max, bot %d" % (name, bot)] = run(bot, 31, L, full, refined=True, cls="WARRIOR", maxed=True)
    top = max(list(measured.values()) + list(caps.values()))
    capText = ", ".join("%s %.2f" % (k, v) for k, v in caps.items()) + ", the most of anything measured %.2f" % top
    # by-hand gathering clicks pay about 8.4 x income from about day 5 (tools/trade_sim.py)
    assert top <= 8.4, "nothing pays more than gathering by hand at any depth, smelted: " + capText
    # deeper pays more: a one-swing old layer pays well over 3 x, and the deep layers more than Blackrock Depths
    ones = [v for k, v in caps.items() if "one swing" in k]
    assert max(ones) > 5.0, "a layer broken in one swing pays well over 3 x income: " + capText
    # the Shadowforge Pick at home: about 1 x income a minute (no upgrades about 0.7, every upgrade about 1)
    assert 0.5 <= caps["shadow home"] <= 1.0 and 0.8 <= caps["shadow home full"] <= 1.4, "the Shadowforge Pick at home: " + capText
    assert caps["Deep 4 pick home full"] > caps["shadow home full"] and caps["Deep 14 pick home full"] > caps["shadow home full"], \
        "a Deep pick at home earns more than the Shadowforge Pick at home: " + capText
    print("mine price section (layer prices rise with depth, every Deep a little more up to the ceiling, each good's layer, bars follow, no price "
          "follows the pick, the first seven picks' home pays x%.2f the best layer above that takes two swings or more on average (lowest x%.2f), "
          "the Shadowforge Pick's home about 1 x, the ceiling (%s), layer TapCoins wait for the pick and pay when it is made, the panel line, "
          "once ever, the boost): all checks passed" % (mean, worst, capText))
