# 1.9.0 the Fargodeep Claim, M5: the first-time experience, end to end (design section 9), and the test boosts
# for the whole mine.
#   - "Mine: start over as a new player" gives a new player's mine: nothing dug, a tent, the Old Kobold Pick,
#     every hint and first-time card, the layer TapCoins and achievements again, no mine goods in any Bag
#   - the sign on the Professions header opens the mine; the cat stands at the mouth; the hints follow the
#     design's first five minutes: the grass, holding, the copper streak, climbing, the burrow's candles
#   - (1.9.1, M5) How it works opens by itself on the first visit, once; the goal card starts with First steps (six checks
#     ticked as they happen, 1,000 TapCoins once when all are done), then the Miner's Pick with the costs MineData.lua has;
#     its button builds the Clay Furnace, and her card makes the pick
#   - once the Miner's Pick is made the card points outside the mine ("look for the pick badge on recipes"),
#     until the Bag's Mine tab is opened; the hint fits its line
#   - the first layer reached pays its TapCoins once; the first-time cards come once per good
#   - every Mine test boost runs, and the new ones do what they say (the goods for the next goal, down to
#     Blackrock Depths, +5,000 of every good)
#   - the player text this milestone added has no exclamation marks or em dashes and never mentions test mode
import os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")


def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local MN, U = T.MINE, T.UI.MINE
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      T.db.ui.testMode = true
      T:SetClass("MAGE")
      T:ProfState().gold = 1e12   -- (1.9.1, M4) builds and upgrades take Trade Gold too
      T.db.mine = MN.SaveDefaults(%d)
      T:MineForget()

      ------------------------------------------------ an account that played before, then starts over
      T:TestBoost("minegoods")
      T:SetClass("WARRIOR"); T:TestBoost("minegoods"); T:SetClass("MAGE")
      T:ProfState().gold = 1e12   -- (1.9.1, M4) builds and upgrades take Trade Gold too
      T:TestBoost("minecampall"); T:TestBoost("minepicks")
      T:TestBoost("minedeeper"); T:TestBoost("minedeeper")
      T.db.mine.tips = { dig = true, hold = true, vein = true, climb = true, chest = true, lamp = true, bag = true }
      T.db.mine.seenMats = { mn_dirt = true }
      local seed0 = T.db.mine.seed
      ck(T.db.mineLayerCoins and T.db.mineLayerCoins[2], "the layer TapCoins were paid")
      ck(T:TestBoost("minefresh"), "boost: start over as a new player")
      local sv = T:MineState()
      ck(sv.seed == seed0 and next(sv.dug) == nil and sv.up.pick == 1 and sv.up.whet == 0 and sv.up.lamp == 0, "the same world, nothing dug, the Old Kobold Pick")
      ck(MN.CampLevel(sv, "home") == 1 and MN.CampLevel(sv, "smelter") == 0, "a tent and nothing else")
      -- (1.9.1) a new mine starts with Gilly's moved card seen (only an account that dug before her sees it)
      local tipsLeft = 0
      for k in pairs(sv.tips or {}) do if k ~= "gilly" then tipsLeft = tipsLeft + 1 end end
      ck(tipsLeft == 0 and sv.tips.gilly and sv.seenMats == nil and sv.stats.blocks == 0, "every hint and card again")
      ck(T.db.mineLayerCoins == nil and not T.db.achievements.mine_l2, "the layer TapCoins and achievements again")
      local left = 0
      for _, cls in ipairs({ "MAGE", "WARRIOR" }) do
        for k, n in pairs(T:ProfState(cls).mats) do if MN.MAT[k] and n > 0 then left = left + 1 end end
      end
      ck(left == 0, "no mine goods in any cat's Bag: " .. left)

      ------------------------------------------------ the sign opens the mine
      T:ToggleWindow()
      local win = T.window
      win:SelectTab(win.TAB_PROFESSIONS)
      local page = win.parts.pages[win.TAB_PROFESSIONS]
      ck(page.mineBtn ~= nil, "the Fargodeep Claim sign on the Professions header")
      page.mineBtn.scripts.OnClick(page.mineBtn)
      local v = U.v
      ck(v and v:IsOpen(), "the sign opens the mine")
      local m = T:Miner()
      local function frame(e) _clock = _clock + e; v.scripts.OnUpdate(v, e) end
      local function run(sec) for _ = 1, math.floor(sec / 0.05 + 0.5) do frame(0.05) end end
      run(0.5)
      ck(m.r == MN.SURFACE and m.c == MN.MOUTH_COL, "the cat stands at the mine mouth: " .. m.r .. "," .. m.c)
      -- (1.9.1, M5) How it works opens by itself on the first visit, and the hint waits under it
      ck(v.howShown and v.how.frame:IsShown() and v.hintText == "", "How it works opens on the first visit: " .. tostring(v.howShown))
      v.how.close.scripts.OnClick(v.how.close)
      run(0.3)
      ck(not v.howShown and sv.tips.how, "Got it closes it, and it is seen")
      v:Close(); T:OpenMine(); run(0.3)
      ck(not v.howShown, "it does not open again by itself")
      v.btnHow.scripts.OnClick(v.btnHow)
      ck(v.howShown, "How it works on the bar below opens it")
      v.btnHow.scripts.OnClick(v.btnHow)
      ck(not v.howShown, "and closes it")
      local G = v.goal
      ck((v.where:GetText() or ""):find("Below: " .. MN.LAYERS[1].name .. " (row 0)", 1, true), "at the camp, the layer below is the Topsoil: " .. tostring(v.where:GetText()))
      ck(v.hintText == U.HINTS.dig and v.hintText == "Click the grass under your cat.", "hint 1: " .. tostring(v.hintText))
      -- the goal card: First steps, nothing done, the Clay Furnace last with all its goods to come
      local cf = MN.CAMP_BY_KEY.smelter.levels[1].cost
      ck((G.title:GetText() or "") == "First steps (0 of 6)" and G.rows[6].step.key == "furnace" and G.rows[6].count:GetText() == "0 / " .. (cf.mn_rough + cf.mn_clay),
        "the goal card: First steps: " .. tostring(G.title:GetText()) .. " " .. tostring(G.rows[6].count:GetText()))
      ck(G.cur and G.cur.key == "dig" and G.rows[1].hl:IsShown(), "the first step is lit")
      local function stepDone(key) for _, gr in ipairs(G.rows) do if gr.step and gr.step.key == key then return gr.step.done end end end

      ------------------------------------------------ the grass, holding, the streak
      local coins0 = T.db.coins or 0
      m:Press(0, 0, "left"); m:Release()
      run(1)
      ck(m.claim:Cell(0, 0) == 0 and (T:ProfState().mats.mn_dirt or 0) >= 1, "the grass breaks in one hit and its Dirt is in the Bag")
      ck(v.card:IsShown() and (v.card.title:GetText() or "") == "New: Dirt", "the first-time card says what Dirt is for")
      ck(v.hintText == U.HINTS.hold, "hint 2: " .. tostring(v.hintText))
      ck(stepDone("dig") and (G.title:GetText() or ""):find("^First steps %%(1 of 6%%)"), "First steps: the grass is ticked: " .. tostring(G.title:GetText()))
      -- hold down: the cat sinks a shaft through the copper streak
      local sawVein = false
      m:Press(m.r + 1, m.c, "left")
      for _ = 1, 400 do
        frame(0.05)
        if v.hintText == U.HINTS.vein then sawVein = true end
        if m.r >= 6 then break end
      end
      m:Release(); run(2)
      ck(m.r >= 6, "holding down sinks a shaft: row " .. m.r)
      ck(sv.tips and sv.tips.hold, "holding is learned")
      ck(sawVein or (sv.tips and sv.tips.vein), "the copper streak's hint showed, or its copper was dug already")
      ck((T:ProfState().mats.mn_copper or 0) >= 1, "copper from the streak under the mouth")
      ck(sv.reached[1] and not sv.reached[2], "still in the Topsoil")
      ck(sv.first.copper and sv.first.copper >= 1, "First steps count the Copper Ore dug: " .. tostring(sv.first.copper))
      -- (the shaft's streak gives a few; the rest as if dug beside it, so every seed reaches five)
      if sv.first.copper < 5 then m:Emit("drop", m.r, m.c, "mn_copper", 5 - sv.first.copper) end
      ck(sv.first.copper == 5, "five Copper Ore: the step is ticked")

      ------------------------------------------------ the kobold burrow: its chest, then the candles
      local lm = MN.LANDMARK_BY_KEY.burrow
      local cr, cc = lm.r + lm.chest[1], lm.c + lm.chest[2]
      -- in the burrow (the shaft passes beside it): a click on the chest walks over and opens it
      m:Teleport(lm.r + 1, lm.c + 1)
      run(0.5)
      m:Press(cr, cc, "left")
      run(12)
      m:Release(); run(1)
      if m.claim:Cell(cr, cc) ~= 0 then
        -- (a seed whose burrow floor has holes the walk falls into: the cat starts beside the chest, on a ladder)
        m.claim:SetDug(cr, cc - 1, true); m.claim:SetLadder(cr, cc - 1, true); m:Teleport(cr, cc - 1); run(0.5)
        m:Press(cr, cc, "left"); run(12); m:Release(); run(1)
      end
      ck(m.claim:Cell(cr, cc) == 0 and (T:ProfState().mats.mn_candle or 0) >= 10, "the burrow's chest holds Kobold Candles: " .. tostring(T:ProfState().mats.mn_candle))
      ck(sv.bp.kobold_statue, "and the Kobold Statue's blueprint")
      ck(sv.first.chest and stepDone("chest"), "First steps: the burrow's chest is ticked")
      ck(v.hintText == U.HINTS.lamp and m.selected == "candle", "hint: place a candle, and the candle is chosen: " .. tostring(v.hintText))
      local placed = false
      for dc = -2, 2 do
        if not placed and m.claim:Cell(m.r, m.c + dc) == 0 and dc ~= 0 then placed = m:Press(m.r, m.c + dc, "right") end
      end
      run(0.5)
      ck(placed and v.hintText ~= U.HINTS.lamp, "a candle placed: the hint is done")
      ck(sv.first.candle, "First steps: the candle is ticked")
      ck(v.hintText == U.HINTS.climb or (sv.tips and sv.tips.climb), "then the climbing hint: " .. tostring(v.hintText))
      m:GoCamp(); run(3)
      ck(m.r == MN.SURFACE and sv.tips.climb, "Go to camp: back on the grass, and the climbing hint is done")
      ck(v.hintText == "", "no hint now: " .. tostring(v.hintText))

      ------------------------------------------------ the Clay Furnace from the goal card, then Gilly: First steps done, then the Miner's Pick
      ck(T:TestBoost("minenextgoods"), "boost: the goods for the next goal")
      run(1.2)
      ck(G.act:IsShown() and (G.act:GetText() or "") == "Build", "the goal card's button says Build: " .. tostring(G.act:GetText()))
      G.act.scripts.OnClick(G.act)
      run(1.2)
      ck(MN.CampLevel(sv, "smelter") == 1, "the Clay Furnace is built")
      ck((G.title:GetText() or "") == "First steps (5 of 6)" and G.cur and G.cur.key == "gilly" and not sv.first.done, "one step left, meeting Gilly: " .. tostring(G.title:GetText()))
      local coinsF = T.db.coins or 0
      U.VisitGilly(); run(0.3)
      ck(sv.first.done and T.db.mineFirstPaid and (T.db.coins or 0) == coinsF + MN.FIRST_COINS, "meeting Gilly finishes First steps: 1,000 TapCoins: " .. ((T.db.coins or 0) - coinsF))
      U.CloseGilly(); run(1.2)
      ck((G.title:GetText() or "") == "Miner's Pick", "then the goal card shows the Miner's Pick: " .. tostring(G.title:GetText()))
      local mp = MN.PICKS[2].cost
      local roughRow
      for _, gr in ipairs(G.rows) do if gr.step and gr.step.key == "mn_rough" then roughRow = gr end end
      ck(roughRow and (roughRow.count:GetText() or ""):find("/ " .. mp.mn_rough, 1, true), "the Miner's Pick's real cost on its steps")
      local hud = v.hudNext:GetText() or ""
      ck(hud:find("^Goal: Miner's Pick%%. ") and #hud <= U.HUD_GOAL_CHARS, "the compact goal line names the pick and its step: " .. hud)
      ck(v.hintText == "", "no badge hint before the pick")
      -- the Bag's Mine tab opened before the pick doesn't count: the hint still comes after it
      v.bagBtn.scripts.OnClick(v.bagBtn)
      ck(win.bagTab == "mine" and not (sv.tips and sv.tips.bag), "the Bag opened before the pick leaves the badge hint to come: "
        .. tostring(win.bagTab) .. " " .. tostring(sv.tips and sv.tips.bag) .. " pick " .. tostring(sv.up.pick))
      SlashCmdList.TAPCATFOREVER("mine")
      run(0.5)
      T:TestBoost("minenextgoods")
      run(1.2)
      ck(G.act:GetText() == "See Gilly", "up top the goal card's button opens her card: " .. tostring(G.act:GetText()))
      G.act.scripts.OnClick(G.act)
      run(1.2)
      ck(v.gillyShown and v.gilly.tab == "picks", "her Picks page")
      v.gilly.pick.btn.scripts.OnClick(v.gilly.pick.btn)
      U.CloseGilly()
      run(1.2)
      ck(sv.up.pick == 2, "the Miner's Pick is made")
      ck(v.hintText == U.HINTS.badge, "then the card points outside the mine: " .. tostring(v.hintText))
      ck(v.hintW >= #U.HINTS.badge * 5.4 and v.statusW + v.hintW + 14 <= U.FIELD_W - 12, "the badge hint fits its line: " .. v.hintW)
      -- (M5 review) for a player who never opens the Bag, it steps aside after U.BADGE_BLOCKS more blocks
      do
        local b0 = sv.stats.blocks
        sv.stats.blocks = b0 + U.BADGE_BLOCKS
        run(0.3)
        ck(v.hintText == "", "the badge hint ends after " .. U.BADGE_BLOCKS .. " blocks: " .. tostring(v.hintText))
        sv.stats.blocks = b0
        run(0.3)
        ck(v.hintText == U.HINTS.badge, "and counts from when it first showed")
      end
      local badged = 0
      for _, list in pairs(T.RECIPES) do for _, rr in ipairs(list) do if T.RecipeUsesMine(rr) then badged = badged + 1 end end end
      ck(badged >= 15, "there are recipes with the pick badge to find: " .. badged)
      v.bagBtn.scripts.OnClick(v.bagBtn)
      ck(not v:IsOpen() and win.bagTab == "mine", "the Bag button opens the Bag's Mine tab")
      ck(sv.tips.bag, "the badge hint is done")
      SlashCmdList.TAPCATFOREVER("mine")
      run(0.5)
      ck(v.hintText == "", "and stays done: " .. tostring(v.hintText))
      ck((G.title:GetText() or "") == "Kiln", "the goal card goes on to the Kiln: " .. tostring(G.title:GetText()))

      ------------------------------------------------ the first layer reached pays once; the boosts for the whole mine
      local m2 = T:Miner()
      T:TestBoost("minedeeper")
      ck(T:TestBoost("minedeeper") and m2.r >= 0 and m2.claim:LayerAt(m2.r, m2.c) == 2, "boost: next layer down, twice from the camp: " .. m2.r)
      -- (a cave under the shaft: the cat falls first, and the layer pays when it lands)
      for _ = 1, 100 do if not m2.moving then break end; run(0.1) end
      ck(not m2.moving and m2.claim:LayerAt(m2.r, m2.c) == 2, "the cat stands in the Copper Seams: " .. m2.r)
      ck((T.db.coins or 0) == coins0 + MN.LAYER_COINS[2] + MN.FIRST_COINS, "the Copper Seams pay their TapCoins (and First steps theirs): " .. ((T.db.coins or 0) - coins0))
      ck(T:TestBoost("minebottom") and m2.claim:LayerAt(m2.r, m2.c) == 7 and m2:Supported(m2.r, m2.c), "boost: down to Blackrock Depths")
      local before = T:ProfState().mats.mn_dirt or 0
      ck(T:TestBoost("minegoods") and (T:ProfState().mats.mn_dirt or 0) == before + 5000, "boost: +5,000 of every mine good")
      local ran, failed = 0, {}
      for _, b in ipairs(T.TEST_BOOSTS) do
        if b.group == "Mine" or b.group == "Mine trade" then
          local ok, err = pcall(b.fn, T)
          ran = ran + 1
          if not ok then failed[#failed + 1] = b.key .. ": " .. tostring(err) end
          run(0.1)
        end
      end
      ck(ran >= 25 and #failed == 0, "every mine boost runs (" .. ran .. "): " .. table.concat(failed, "; "))
      ck(T:TestBoost("minefresh") and next(T:MineState().dug) == nil, "and start over once more")
      ck(T:MineState().first and not T:MineState().first.done and T.db.mineFirstPaid == nil, "First steps again, their TapCoins too")
      -- from right over the kobold burrow's chest: the shaft goes down beside the burrow and leaves its chest,
      -- and a room dug by the boost leaves it too
      local m3 = T:Miner()
      local lm = MN.LANDMARKS[1]
      local chR, chC = lm.r + lm.chest[1], lm.c + lm.chest[2]
      ck(m3.claim:Cell(chR, chC) == MN.B.chest, "the burrow's chest is there again")
      m3:Teleport(-1, chC)
      ck(T:TestBoost("minebottom") and m3.claim:LayerAt(m3.r, m3.c) == 7 and m3:Supported(m3.r, m3.c), "boost: down to Blackrock Depths from over the burrow")
      ck(m3.claim:Cell(chR, chC) == MN.B.chest and (m3.c < lm.c - 1 or m3.c > lm.c + lm.w), "the shaft goes past the burrow and leaves its chest: column " .. m3.c)
      m3:Teleport(chR, chC - 1)
      ck(T:TestBoost("mineroom") and m3.claim:Cell(chR, chC) == MN.B.chest, "a room dug by the boost leaves a chest")
      ck(T:TestBoost("minefresh"), "and start over")
      v:Close()

      ------------------------------------------------ the player text this milestone added
      local texts = { U.HINTS.badge, MN.USES.mn_flint, MN.USES.mn_worm, MN.USES.mn_brimstone, MN.USES.mn_darkiron, MN.USES.mn_arcane,
        MN.USES.mn_mossagate, MN.ABOUT.mn_candle, MN.ABOUT.mn_lantern, MN.USES_SHORT.mn_candle, MN.USES_SHORT.mn_lantern }
      for _, b in ipairs(T.TEST_BOOSTS) do if b.group == "Mine" then texts[#texts + 1] = b.label end end
      for _, k in ipairs({ "dye_moonstone", "dye_citrine", "dye_arcane", "dye_diamond", "dye_darkiron" }) do texts[#texts + 1] = T.DYE_BY_KEY[k].name end
      for _, k in ipairs({ "mn_moonstone", "mn_citrine", "mn_diamond", "mn_candle", "mn_lantern" }) do texts[#texts + 1] = MN.USES[k]; texts[#texts + 1] = U.CardLine(k) end
      for _, t in ipairs(texts) do
        ck(type(t) == "string" and not t:find("!", 1, true) and not t:find("\226\128\148", 1, true), "plain text: " .. tostring(t))
      end
      for i = 1, 1 do
        local t = U.HINTS.badge .. MN.USES.mn_flint .. MN.ABOUT.mn_candle
        ck(not t:lower():find("test", 1, true), "never mentions test mode")
      end
      return table.concat(fails, "\n")
    ''' % seed)
    assert not r, "mine first-time experience:\n" + r
    print("mine first-time experience (start over, the sign, How it works once, the hints, First steps and their TapCoins, the burrow, the goal card's Build, Gilly's pick, the badge hint, the boosts for the whole mine): all checks passed")
