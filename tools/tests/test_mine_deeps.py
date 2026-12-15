# 1.9.0 the endless mine, step 5 (notes/1.9.0/mine_v2_proposal.md sections 2.1 to 2.4 and 3.3, build step 5): the Deeps.
#   - the named rows (0 to 405) come out exactly as before the Deeps, at any column (pinned digests of three seeds)
#   - MN.Layer(i): Deep k is rows 406 + 40 (k - 1) to 40 rows on, its rock 415 x 1.3 ^ (k - 1) at its top and 25%
#     harder at its bottom, built once and remembered, clamped at Deep 2,000; five themes come round with numerals
#     and a deeper tint from the second time round
#   - the same mix in every Deep: its own ore about 6.5% of cells, Thorium or Dark Iron about 1.5%, a Coal seam about
#     2%, its theme's gem about 0.8%, caves, and one landmark room with a chest of that Deep's goods; the Wonder hook
#   - each Deep's ore, bar and stone are its own items (mn_d6_ore ...), registered the first time one drops; a Deep's
#     rock and ore drop that Deep's goods; the gems are per theme
#   - the Deep picks from data: power 65 x 1.3 ^ k (5 to 7 swings at home in every Deep), 1,500 (V7 balance; was 1,400) x 1.025 ^ (k + 1) (V7 review; was 1.03) of
#     the Deep's bars (the growth stops at Deep 20), twice that of the stone above, 8 of the theme's gem; made at the
#     camp, NEXT walks on to them, their Whetstone takes the next Deep's stone; bars and Cut Stone at the camp
#   - 1,000 TapCoins the first time the account reaches each Deep, waiting for the pick one Deep behind
#   - the Bag folds each Deep's goods under one heading; a Deep the pick is past is done (once the pick made for it has
#     its three Forge Stars, step 6): folded, and Sell leftovers clears its goods; the next pick's goods are kept
#   - the claim foreman's crate and the Commission part follow you down; Deep Haul too
#   - the screen: a Deep's tiles and wall, the deeper tint from the second time round, the readout's Deep goods
#   - the explored-box Map: the box holds every dig, pieces of 32 x 32 chunks, the depth ruler and the Deeps' names
#   - the save keeps digging in a far Deep; the test boosts; plain player text
import os


def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local MN, U = T.MINE, T.UI.MINE
      local B, BLOCKS = MN.B, MN.BLOCKS
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local function near(a, b, tol) return math.abs(a - b) <= (tol or 1e-9) * math.max(1, math.abs(b)) end
      T.db.ui.testMode = true
      T:SetClass("WARRIOR")
      local wseed = SEEDVAL

      ------------------------------------------------ 1. the named rows did not move (generator 2 at any column)
      -- (1.9.1: the recipe as it is, a raw world with its water; the water outside the Deadmines dries after it)
      local function namedDigest(s)
        local w = MN.NewWorld(s, nil, true)
        local h = 0
        for _, cx in ipairs({ -40000, -33, -1, 0, 5, 31, 32, 2500, 65535 }) do
          for cy = 20, 25 do
            local ch = w:Chunk(cx, cy)
            for i = 0, 255 do
              local r = cy * 16 + math.floor(i / 16)
              if r <= 405 then h = (h * 31 + MN.Hash(BLOCKS[ch.cells[i]].key) % 1000 + (ch.rich[i] and 1000 or 0)) % 2147483647 end
            end
          end
        end
        return h
      end
      ck(namedDigest(424242) == 249602081 and namedDigest(1) == 335495730 and namedDigest(777) == 1644256256,
        "the named rows are as before the Deeps: " .. namedDigest(424242) .. " " .. namedDigest(1) .. " " .. namedDigest(777))
      local A = MN.NewWorld(wseed)
      local dips = 0
      for c = -300, 300 do local t = A:Top(10, c); if t >= 406 and t <= 410 then dips = dips + 1 end end
      ck(dips == 601, "Deep 1's wavy top only dips below row 406")

      ------------------------------------------------ 2. the layers
      for k = 1, 12 do
        local L = MN.Deep(k)
        ck(L.deep == k and L.index == 9 + k and MN.Layer(9 + k) == L, "Deep " .. k .. " is layer " .. (9 + k) .. ", remembered")
        ck(L.top == 406 + 40 * (k - 1) and L.bottom == L.top + 39, "Deep " .. k .. "'s rows: " .. L.top .. ".." .. L.bottom)
        ck(near(L.H[1], 415 * 1.3 ^ (k - 1)) and near(L.H[2], L.H[1] * 1.25), "Deep " .. k .. "'s rock: " .. L.H[1])
        ck(MN.LayerOfRow(L.top) == 9 + k and MN.LayerOfRow(L.bottom) == 9 + k, "Deep " .. k .. "'s rows lie in it")
      end
      ck(MN.Deep(2000).H[1] == MN.Deep(2500).H[1] and MN.Deep(2000).H[1] < math.huge and MN.Deep(1999).H[1] < MN.Deep(2000).H[1], "the hardness is clamped at Deep 2,000")
      ck(MN.Deep(1).name == "Obsidian Deeps" and MN.Deep(2).name == "Crystal Hollows" and MN.Deep(3).name == "Titan Vaults"
        and MN.Deep(4).name == "Earthen Halls" and MN.Deep(5).name == "Elemental Rift" and MN.Deep(6).name == "Obsidian Deeps II"
        and MN.Deep(11).name == "Obsidian Deeps III" and MN.Deep(24).name == "Earthen Halls V", "five themes, numerals from the second time round")
      ck(MN.LayerTitle(15) == "Deep 6: Obsidian Deeps II" and MN.LayerInText(15) == "Deep 6 (the Obsidian Deeps II)", "a Deep's heading and its name in a sentence")
      ck(MN.Deep(1).tint[1] == 1 and MN.Deep(6).tint[1] < 1 and MN.Deep(11).tint[1] < MN.Deep(6).tint[1], "the tint deepens each time a theme comes round")
      for i = 1, 600 do MN.Layer(9 + i) end
      ck(MN.Layer(9 + 3) and MN.Layer(9 + 3).top == 486, "the Deeps' cache is bounded and builds again")
      ck(MN.DEEP_WONDER == nil and MN.Deep(4).wonder == nil, "the Wonder's hook is there, with no Wonder yet")

      ------------------------------------------------ 3. the mix in every Deep, far out and under the mouth
      local function census(w, k, c0)
        local L = MN.Deep(k)
        local n, cnt, air = 0, {}, 0
        for r = L.top + 5, L.bottom - 3 do
          for c = c0, c0 + 511 do
            if w:LayerAt(r, c) == 9 + k then
              local id = w:Base(r, c)
              n = n + 1
              cnt[id] = (cnt[id] or 0) + 1
              if id == 0 then air = air + 1 end
            end
          end
        end
        return n, cnt, air
      end
      for _, k in ipairs({ 1, 2, 3, 4, 5, 6, 17 }) do
        local L = MN.Deep(k)
        local T5 = MN.DEEP_THEMES[L.theme]
        local n, cnt, air = census(A, k, k % 2 == 0 and 40000 or -40512)
        local ore, carry, coal, gem = (cnt[T5.oreId] or 0) / n, (cnt[B[T5.carry]] or 0) / n, (cnt[B.s_coal] or 0) / n, (cnt[T5.gemId] or 0) / n
        ck(ore > 0.035 and ore < 0.1 and carry > 0.005 and carry < 0.03 and coal > 0.01 and coal < 0.035 and gem > 0.003 and gem < 0.014 and air > 0,
          string.format("Deep %d's mix: ore %.3f, %s %.3f, coal %.3f, gems %.3f, caves %d", k, ore, T5.carry, carry, coal, gem, air))
        ck((cnt[T5.rockId] or 0) / n > 0.7, "Deep " .. k .. " is mostly its theme's rock")
      end
      -- each Deep's landmark room: a chest of its own goods, opened like any other
      T.db.mine = MN.SaveDefaults(wseed); T:MineForget()
      local m = T:Miner()
      local s = T:ProfState()
      for _, k in ipairs({ 1, 7 }) do
        local lm = MN.DeepLandmark(9 + k)
        local L = MN.Deep(k)
        ck(lm and lm.r > L.top + 2 and lm.r + lm.h < L.bottom - 2, "Deep " .. k .. "'s landmark lies inside it")
        local cr, cc = lm.r + lm.chest[1], lm.c + lm.chest[2]
        ck(m.claim:Cell(cr, cc) == B.chest and MN.ChestAt(cr, cc) == lm and MN.LandmarkAt(lm.r, lm.c) == lm and MN.LandmarkByKey(lm.key) == lm, "Deep " .. k .. "'s chest")
        local open = 0
        for dr = 0, lm.h - 1 do for dc = 0, lm.w - 1 do if MN.Passable(m.claim:Cell(lm.r + dr, lm.c + dc)) then open = open + 1 end end end
        ck(open >= lm.w * lm.h - 1, "Deep " .. k .. "'s room is open")
        local ore0 = s.mats[L.oreMat] or 0
        m:Break(cr, cc, B.chest)
        ck((s.mats[L.oreMat] or 0) == ore0 + 25 and (s.mats[L.stone] or 0) >= 50 and (s.mats[L.gemMat] or 0) >= 1, "Deep " .. k .. "'s chest holds its own goods")
      end
      ck(MN.SideLandmark(12, 7) and MN.SideLandmark(12, 7).r >= MN.Deep(3).top, "the Deeps have sideways landmarks too")

      ------------------------------------------------ 4. a Deep's own goods
      ck(rawget(MN.MAT, "mn_d43_ore") == nil, "a Deep's goods are made only when first asked for")
      -- a block of Deep 43's ore and rock, dug: its own goods, registered as Bag materials
      local L43 = MN.Deep(43)
      local found = {}
      for r = L43.top + 6, L43.top + 30 do
        for c = 0, 400 do
          local id = m.claim:Cell(r, c)
          local d = BLOCKS[id]
          if d and d.deep and (d.kind == "ore" or d.kind == "rock") and not found[d.kind] and m.claim:LayerAt(r, c) == 9 + 43 then
            found[d.kind] = true
            m:Break(r, c, id)
          end
        end
      end
      ck(found.ore and found.rock and (s.mats.mn_d43_ore or 0) >= 1 and (s.mats.mn_d43_stone or 0) >= 1, "Deep 43's ore and rock drop Deep 43's goods")
      local row = rawget(T.MAT_BY_KEY, "mn_d43_ore")
      ck(row and row.prof == "mine" and row.name == "Runed Ore IX (dug)" and T:MatSource("mn_d43_ore"), "registered on its first drop: " .. tostring(row and row.name))
      ck(MN.MAT.mn_d6_bar.name == "Obsidian Bar II" and MN.MatName("mn_d6_bar", 3) == "Obsidian Bars II" and MN.MAT.mn_d6_stone.name == "Obsidian Rubble II"
        and MN.MAT.mn_d2_ore.name == "Crystalline Ore (dug)" and MN.MAT.mn_nightglass.group == "gems", "the goods' names")
      ck(MN.MAT.mn_d0_ore == nil and MN.MAT.mn_dx_ore == nil and MN.MAT.mn_d5_gem == nil and MN.DeepOf("mn_d12_bar") == 12, "only real Deep goods")
      ck(MN.UseLine("mn_d6_stone") and MN.UseLine("mn_d6_bar"):find("Obsidian Pick II", 1, true) and MN.UseLine("mn_d6_ore"):find("Obsidian Bars II", 1, true)
        and MN.UseLine("mn_titanshard"), "each says what it is for")

      ------------------------------------------------ 5. the Deep picks
      for k = 1, 30 do
        local p = MN.Pick(8 + k)
        ck(p and p.deep == k and near(p.power, 65 * 1.3 ^ k) and p.home == 9 + k, "Deep " .. k .. "'s pick")
        local L = MN.Deep(k)
        local a = MN.Hits(MN.BlockH(MN.DEEP_THEMES[L.theme].rockId, L.top, 9 + k), p.power)
        local b = MN.Hits(MN.BlockH(MN.DEEP_THEMES[L.theme].rockId, L.bottom, 9 + k), p.power)
        ck(a >= 5 and b <= 7, "Deep " .. k .. "'s pick takes 5 to 7 swings at home: " .. a .. "-" .. b)
      end
      local p2 = MN.Pick(10)
      ck(p2.name == "Crystal Pick" and p2.cost.mn_d2_bar == 1620 and p2.cost.mn_d1_stone == 3240 and p2.cost.mn_powercrystal == 8, "the Crystal Pick's cost (proposal 3.3)")
      ck(MN.Pick(9).cost.mn_corestone == 2 * MN.Pick(9).cost.mn_d1_bar, "the Obsidian Pick takes Core Stone")
      ck(MN.Pick(8 + 20).cost.mn_d20_bar == MN.Pick(8 + 25).cost.mn_d25_bar and MN.Pick(8 + 19).cost.mn_d19_bar < MN.Pick(8 + 20).cost.mn_d20_bar, "the cost stops growing at Deep 20")
      ck(MN.Pick(8 + 6).name == "Obsidian Pick II" and MN.Pick(MN.PICK_MAX) and MN.Pick(MN.PICK_MAX + 1) == nil, "names, and the last pick")
      ck(MN.UpgradeCost("whet", 3, 10).mn_d3_stone == 3 * MN.DEEP_WHET and MN.DEEP_WHET == 140 and MN.UpgradeCost("whet", 1, 8).mn_d1_stone == 140,
        "the Whetstone takes the next Deep's stone (a Deep pick's 140 a rank, V7 review)")
      -- made at the camp, NEXT walks on
      T.db.mine = MN.SaveDefaults(wseed); T:MineForget()
      m = T:Miner()
      local sv = m.sv
      for _, b in ipairs(MN.CAMP) do sv.camp[b.key] = #b.levels end
      sv.up.pick = 8
      ck(MN.NextGoal(sv) == "Obsidian Pick", "after the Core Splitter, NEXT is the Obsidian Pick")
      for k, n in pairs(MN.Pick(9).cost) do s.mats[k] = (s.mats[k] or 0) + n end
      local _, done = T:MineHandIn("p:9")
      ck(done and sv.up.pick == 9 and sv.up.whet == 0, "the Obsidian Pick is made at the camp")
      ck(MN.NextGoal(sv) == "Crystal Pick" and select(2, MN.Project(sv, "p:11")) == "Make the Crystal Pick first.", "then the Crystal Pick")
      -- bars and Cut Stone at the camp
      s.mats.mn_d1_ore, s.mats.mn_d1_stone = 10, 10
      local made = T:MineRefine("bar_d1", 4)
      ck(made == 4 and s.mats.mn_d1_ore == 6 and (s.mats.mn_d1_bar or 0) >= 4, "Deep 1's bars at the Dwarven Forge")
      local cut0 = s.mats.mn_cutstone or 0
      ck(T:MineRefine("cut_d1", 2) == 2 and s.mats.mn_cutstone == cut0 + 2, "Deep 1's stone cuts into Cut Stone")
      ck(MN.RefineReady(sv, MN.REFINE_BY_KEY.bar_d9) == nil and MN.REFINE_BY_KEY.bar_x == nil, "any Deep's bars")

      ------------------------------------------------ 6. 1,000 TapCoins for each Deep, waiting for the pick one behind
      T.db.mineLayerCoins = nil
      local said = {}
      local print0 = T.Print
      T.Print = function(_, x) said[#said + 1] = x end
      sv.up.pick = 9
      local tops = m.claim.world.tops
      -- (V7: on harness seed 1848670422 the cell under column 3's spot in Deep 3 is a cave, so the cat fell on and the
      -- layer was not reached yet: the first column with rock under the spot)
      local function reach(L)
        for c = 3, 400 do
          local rr = tops[L][c] + 2
          if m.claim:LayerAt(rr, c) == L and MN.Solid(m.claim:Cell(rr + 1, c)) then
            for dr = -1, 0 do m.claim:SetDug(rr + dr, c, true) end
            m:Teleport(rr, c)
            m:PopEvents()
            return true
          end
        end
        ck(false, "a landing spot with rock under it in layer " .. L .. " (columns 3 to 400)")
        return false
      end
      local c0 = T.db.coins
      reach(11)
      ck(T.db.coins == c0 + 1000 and MN.LayerCoins(11) == 1000, "Deep 2 with the Obsidian Pick: 1,000 TapCoins")
      c0 = T.db.coins
      reach(12)
      ck(T.db.coins == c0 and sv.reached[12], "Deep 3 with the Obsidian Pick: they wait")
      ck((said[#said] or ""):find("Its 1,?000 TapCoins come when you make the Crystal Pick%.$"), "chat says which pick: " .. tostring(said[#said]))
      local wL, wC, wP = T:MineLayerCoinsWaiting()
      ck(wL == 12 and wC == 1000 and wP.name == "Crystal Pick", "waiting: Deep 3 for the Crystal Pick")
      for k, n in pairs(MN.Pick(10).cost) do s.mats[k] = (s.mats[k] or 0) + n end
      local _, done2 = T:MineHandIn("p:10")
      ck(done2 and T.db.coins == c0 + 1000, "it pays when the Crystal Pick is made")
      T.Print = print0

      ------------------------------------------------ 7. the Bag: each Deep under its heading; a done Deep folds and sells
      for k in pairs(s.mats) do if MN.DeepOf(k) then s.mats[k] = nil end end
      sv.up.pick = 11   -- the Vault Pick (Deep 3): Deeps 1 and 2 are done once their picks have their Forge Stars (step 6)
      sv.stars = {}
      ck(not MN.DeepFinished(sv, 1), "a Deep whose pick has no Forge Stars yet is not done: they take its goods")
      sv.stars[9], sv.stars[10] = 3, 3
      T.mineCampRev = (T.mineCampRev or 0) + 1
      s.mats.mn_d1_ore, s.mats.mn_d1_stone, s.mats.mn_d1_bar = 40, 300, 12
      s.mats.mn_d3_bar, s.mats.mn_d4_ore = 7, 9
      ck(MN.DeepFinished(sv, 1) and MN.DeepFinished(sv, 2) and not MN.DeepFinished(sv, 3) and not MN.DeepFinished(sv, 4), "Deeps 1 and 2 are done with the Vault Pick")
      T.UI.mineBagOpen = {}
      local list = T.UI.MineBagList(s.mats)
      local heads, rows = {}, {}
      for _, e in ipairs(list) do if e[1] == "head" then heads[#heads + 1] = e[2] else rows[e[2]] = true end end
      local hs = table.concat(heads, " / ")
      ck(hs:find("+ Deep 1, done", 1, true) and hs:find("- Deep 3: Titan Vaults", 1, true) and hs:find("- Deep 4: Earthen Halls", 1, true), "a heading for each Deep: " .. hs)
      -- (final review) every heading and a Deep good's row name to Deep 50, measured below
      _BAGTEXT = {}
      for k = 1, 50 do
        for _, op in ipairs({ true, false }) do
          for _, dn in ipairs({ true, false }) do _BAGTEXT[#_BAGTEXT + 1] = "head\t" .. T.UI.MineBagDeepHead(k, op, dn) end
        end
        ck(T.UI.MineBagDeepHead(k, false, true) ~= nil and T.UI.MineBagDeepHead(k, true, false):find("^%- Deep " .. k), "Deep " .. k .. "'s heading names it")
        for _, kind in ipairs(MN.DEEP_KINDS) do
          local key = MN.DeepMatKey(k, kind)
          local _ = MN.MAT[key]
          local nm = T.UI.MineBagRowName(key)
          ck(not nm:find("(dug)", 1, true), "a Deep good's row leaves out (dug): " .. nm)
          _BAGTEXT[#_BAGTEXT + 1] = "name\t" .. nm
        end
      end
      ck(not rows.mn_d1_ore and rows.mn_d3_bar and rows.mn_d4_ore, "a done Deep is folded, the others open")
      T.UI.MineBagFold(1)
      list = T.UI.MineBagList(s.mats)
      rows = {}
      for _, e in ipairs(list) do if e[1] == "mat" then rows[e[2]] = true end end
      ck(rows.mn_d1_ore and rows.mn_d1_bar, "a click opens it")
      local asked = T:MineAsked()
      ck(T:MineLeftover("mn_d1_ore", asked) == 40 and T:MineLeftover("mn_d1_stone", asked) == 300 and T:MineLeftover("mn_d1_bar", asked) == 12, "Sell leftovers clears a done Deep's goods")
      ck(T:MineLeftover("mn_d4_ore", asked) == 0 and (asked.mn_d4_ore or 0) > 0 and (asked.mn_d3_stone or 0) > 0, "and keeps what the next picks need")
      local _, sold = T:MineSellLeftovers()
      ck(sold >= 352 and (s.mats.mn_d1_ore or 0) == 0 and s.mats.mn_d4_ore == 9, "sold: " .. tostring(sold))
      ck(T:MineSellValue("mn_d4_ore", 1) > 0, "Deep goods sell")

      ------------------------------------------------ 8. the crate, the Commission part and Deep Haul follow you down
      sv.up.pick = 10   -- the Crystal Pick: home Deep 2, asks for Deep 3
      sv.reached = {}
      for k = 1, 20 do sv.reached[k] = true end
      sv.stats.blocks = 100
      local crate = T:MineCrate()
      local mc = T:MineCrate(9)
      ck(crate[2][1] == "mn_d3_bar" and crate[3][1] == "mn_titanshard" and crate[1][2] == mc[1][2] and crate[2][2] == 35 and crate[3][2] == mc[3][2],
        "the crate at Deep 3: its bar and gem, the Molten Core's amounts: " .. crate[2][1] .. " " .. crate[2][2] .. ", " .. crate[3][1])
      ck(T:MineAskLayer() == 12, "a Deep peeked at far below the pick is not asked for")
      local cm = T:CommissionBuildFor(3)
      ck(cm and cm.mats[4][1] == "mn_d3_bar", "the Commission part's bars follow you down: " .. tostring(cm and cm.mats[4][1]))
      local q = { counter = "mineHaul", tier = 1, goal = 60 }
      T.QUEST_DELIVERY.mineHaul.setup(T, q)
      ck(q.deliver[1][1] == "mn_d3_stone" and q.desc:find("from Deep 3", 1, true), "Deep Haul: " .. tostring(q.desc))

      ------------------------------------------------ 9. the screen: the Deeps' tiles, tint, wall and readout
      T.db.mine = MN.SaveDefaults(wseed); T:MineForget()
      T:ToggleWindow()
      ck(U.Open(), "the mine opens")
      local v = U.v
      local function frame(e) _clock = (_clock or 0) + e; v.scripts.OnUpdate(v, e) end
      for _ = 1, 3 do frame(0.05) end
      m = v.m
      ck(T:TestBoost("minedeep1") and m.claim:LayerAt(m.r, m.c) == 10, "boost: down to Deep 1")
      for _ = 1, 3 do frame(0.05) end
      local atlas, tinted = 0, 0
      for _, sl in ipairs(v.slots) do
        if sl.file == 10 then atlas = atlas + 1 end
        if sl.tint then tinted = tinted + 1 end
      end
      -- (1.9.1) the Deep's wall in view: the view's top row's layer's, or the next layer's under a border in view (the
      -- boost leaves the cat at the Deep's wavy top, a row or two over its first full row)
      local function shows(file, tint)
        if v.wallFile == file and v.wallTint == (tint or false) then return file end
        if v.wall2:IsShown() and v.wall2File == file and v.wall2Tint == (tint or false) then return file end
        return tostring(v.wallFile) .. "/" .. tostring(v.wall2:IsShown() and v.wall2File)
      end
      local wf = shows("wall_d1")
      ck(atlas > 20 and tinted == 0 and wf == "wall_d1", "Deep 1: the Obsidian tiles, untinted, its wall: " .. atlas .. " " .. tinted .. " " .. tostring(wf))
      for _ = 1, 5 do T:TestBoost("minedeepnext") end
      for _ = 1, 3 do frame(0.05) end
      ck(m.claim:LayerAt(m.r, m.c) == 15, "boost: next Deep down, five times: Deep 6")
      atlas, tinted = 0, 0
      for _, sl in ipairs(v.slots) do
        if sl.file == 10 then atlas = atlas + 1 end
        if sl.tint == MN.Deep(6).tint then tinted = tinted + 1 end
      end
      wf = shows("wall_d1", MN.Deep(6).tint)
      ck(atlas > 20 and tinted > 20 and wf == "wall_d1", "Deep 6: the same tiles and wall, the deeper tint: " .. atlas .. " " .. tinted .. " " .. tostring(wf))
      local orc
      for dr = -6, 6 do for dc = -8, 8 do
        local id = m.claim:Cell(m.r + dr, m.c + dc)
        if BLOCKS[id] and BLOCKS[id].key == "o_obsidian" and m.claim:LayerAt(m.r + dr, m.c + dc) == 15 then orc = { m.r + dr, m.c + dc } end
      end end
      if orc then
        local line = U.Readout(m, orc[1], orc[2], true)
        ck(line:find("Obsidian Ore II", 1, true) and line:find("Obsidian Rubble II", 1, true), "the readout names Deep 6's goods: " .. line)
      end
      for L = 10, 20 do T.db.mineLayerCoins = T.db.mineLayerCoins or {}; T.db.mineLayerCoins[L] = true end
      U.RefreshPanel()
      ck((v.depthText:GetText() or ""):find("Deep 6", 1, true) and (U.v.hudPick:GetText() or ""):find("Deep 6", 1, true), "the panel says Deep 6: " .. tostring(v.depthText:GetText()))
      ck(T:TestBoost("minedeepgoods") and (T:ProfState().mats.mn_d6_ore or 0) >= 5000, "boost: this Deep's goods")
      -- (V3 review) a Deep pick's power stays short however deep: the panel's pick line, the camp's lines, big counts
      local pick0 = m.sv.up.pick
      for _, k in ipairs({ 1, 20, 100, 200, 2000 }) do
        m.sv.up.pick = MN.NAMED_PICKS + k
        U.RefreshPanel()
        local line = v.pickSub:GetText() or ""
        ck(#line <= 48 and not line:find("%d%d%d%d%d%d%d") and U.PowerText(MN.Pick(MN.NAMED_PICKS + k).power) ~= "", "Deep " .. k .. "'s pick line is short: " .. line)
      end
      m.sv.up.pick = pick0; U.RefreshPanel()
      -- (V3 review) the top-left line in the Deeps (its width is checked in Python below)
      _WHERE = {}
      local wr, wc = m.r, m.c
      for _, k in ipairs({ 1, 2, 5, 6, 13, 14, 19, 24, 99, 388, 1888, 3888, 18888, MN.DEEP_LAST - 1, MN.DEEP_LAST }) do
        m.r = MN.Deep(k).top + 20
        U.RefreshPanel()
        _WHERE[#_WHERE + 1] = v.where:GetText() or ""
      end
      m.r = MN.LAYERS[9].top + 3
      U.RefreshPanel()
      _WHERE[#_WHERE + 1] = v.where:GetText() or ""
      m.r, m.c = wr, wc
      U.RefreshPanel()
      ck(_WHERE[4] == "Deep 6: Obsidian Deeps II, Deep 7 (row 646) below" and _WHERE[1] == "Deep 1: Obsidian Deeps, Deep 2 (row 446) below",
        "the top-left line in the Deeps: " .. _WHERE[4] .. " / " .. _WHERE[1])
      ck(_WHERE[16]:find("Below: Deep 1: Obsidian Deeps (row 406)", 1, true), "the Molten Core's top-left line: " .. _WHERE[16])
      ck(U.Count(999999) == T.Commas(999999) and U.Count(2.1e6) == "2.1 million" and U.Count(1.6115e13) == "16.1 trillion"
        and U.Count(4e33) == "4 decillion" and U.Count(4.2e45) == "4.2 x 10^45" and U.Count(9.99e40) == "1 x 10^41",
        "big counts: " .. U.Count(1.6115e13) .. ", " .. U.Count(4e33) .. ", " .. U.Count(4.2e45) .. ", " .. U.Count(9.99e40))
      ck(U.PowerText(1.25) == "1.25" and U.PowerText(65) == "65" and U.PowerText(12331.2) == T.Commas(12331) and U.PowerText(2.01e13) == "20.1 trillion",
        "pick power: " .. U.PowerText(12331.2) .. ", " .. U.PowerText(2.01e13))

      ------------------------------------------------ 10. the explored-box Map
      local mr, mcol = m.r, m.c
      U.OpenMap()
      local mp = v.map
      ck(v.mapShown and mp.r1 >= mr and mp.c0 <= mcol and mp.c1 >= mcol, "the box holds the cat deep down")
      local pk = MN.MapPieceOf(MN.ChunkKey(math.floor(mcol / 16), math.floor(mr / 16)))
      ck(mp.pieces[pk] and mp.pieces[pk].n >= 1, "the cat's piece of 32 x 32 chunks has its tunnels")
      for _ = 1, 10 do U.MapWheel(1) end
      local names = {}
      for i = 1, mp.nLabels do names[#names + 1] = mp.labels[i]:GetText() end
      ck(table.concat(names, " / "):find("Deep 6: Obsidian Deeps II", 1, true) and mp.nTicks >= 2, "zoomed in: the Deep's name and the ruler: " .. table.concat(names, " / ") .. string.format(" (view rows %.0f to %.0f, zoom %d, cat row %d, box %d..%d, vr %.1f)", mp.top, mp.top + mp.visH, mp.zoom, m.r, mp.r0, mp.r1, mp.vr))
      local shown = 0
      for _, pc in pairs(mp.pieces) do if pc.frame:IsShown() then shown = shown + 1 end end
      local all = 0
      for _ in pairs(mp.pieces) do all = all + 1 end
      ck(shown >= 1 and shown < all, "only the pieces in view show: " .. shown .. " of " .. all)
      -- a drag places the Map every frame: no garbage once the names and numbers in view were made
      for i = 1, 40 do U.MapPan(i % 2 == 0 and 7 or -7, i % 2 == 0 and 5 or -5) end
      collectgarbage("stop")
      local kb0 = collectgarbage("count")
      for i = 1, 200 do U.MapPan(i % 2 == 0 and 7 or -7, i % 2 == 0 and 5 or -5) end
      local grew = collectgarbage("count") - kb0
      collectgarbage("restart")
      ck(grew < 8, string.format("panning makes no garbage: %.1f KB over 200 pans", grew))
      U.CloseMap()
      -- (V3 review) a box deeper than the pool of bands: the Deeps share bands in groups, every layer in view is in
      -- one, and the cat's own Deep has a band of its own; far down a drag still makes no garbage
      local function bandsCheck(what)
        local cl = MN.LayerOfRow(m.r)
        local La, Lb = MN.LayerOfRow(math.max(0, math.floor(mp.top))), MN.LayerOfRow(math.floor(mp.top + mp.visH))
        local own, missing = cl < La or cl > Lb, nil
        for i = La, Lb do
          local inb = false
          for b = 1, mp.nBands do
            local t = mp.bands[b]
            if t.i0 <= i and i <= t.i1 then inb = true end
            if t.i0 == cl and t.i1 == cl and t:IsShown() then own = true end
          end
          if not inb and not missing then missing = i end
        end
        ck(mp.nBands <= U.MAP_BANDS and own and not missing, what .. ": " .. mp.nBands .. " bands, the cat's Deep " .. (cl - 9)
          .. (own and " has its own" or " has none") .. (missing and (", layer " .. missing .. " has no band") or ""))
      end
      for _, row in ipairs({ 1209, 2600, 24405 }) do
        m:Teleport(row, mcol)
        U.OpenMap()
        mp = v.map
        bandsCheck("the Map with the cat at row " .. row)
        local labels = {}
        for i = 1, mp.nLabels do labels[#labels + 1] = mp.labels[i]:GetText() end
        for _, t in ipairs(labels) do ck(not t:find("!", 1, true) and not t:find("\226\128\148", 1, true), "plain Map name: " .. t) end
        for i = 1, 20 do U.MapPan(0, i % 2 == 0 and 9 or -9) end
        collectgarbage("stop")
        local kb1 = collectgarbage("count")
        local t0 = os.clock()
        for i = 1, 100 do U.MapPan(i % 2 == 0 and 7 or -7, i % 2 == 0 and 9 or -9) end
        local dt = os.clock() - t0
        local grew2 = collectgarbage("count") - kb1
        collectgarbage("restart")
        ck(grew2 < 8, string.format("the cat at row %d: panning makes no garbage: %.1f KB over 100 pans", row, grew2))
        ck(dt < 0.5, string.format("the cat at row %d: 100 pans take %.2f s", row, dt))
        bandsCheck("after panning, the cat at row " .. row)
        U.MapWheel(1); U.MapWheel(1)
        bandsCheck("zoomed in twice, the cat at row " .. row)
        U.CloseMap()
      end
      m:Teleport(mr, mcol)

      ------------------------------------------------ 11. the save keeps a far Deep's digging; boosts; plain text
      local deep = MN.Deep(12)
      local fr, fc = deep.top + 15, -30000
      local dug = {}
      for dc = 0, 5 do
        local id = m.claim:Cell(fr, fc + dc)
        if MN.Diggable(id) then m:Break(fr, fc + dc, id); dug[#dug + 1] = fc + dc end
      end
      m:Teleport(-1, 0)
      sv = T.db.mine
      sv.reached[40] = true
      T:MineForget()
      MN.SaveRepair(sv)
      local m2 = T:Miner()
      local kept = 0
      for _, c in ipairs(dug) do if m2.claim:Cell(fr, c) == 0 then kept = kept + 1 end end
      ck(#dug >= 3 and kept == #dug and sv.reached[40] == true, "a far Deep's digging is kept after a reload: " .. kept .. " of " .. #dug)
      sv.up.pick = 15
      ck(T:TestBoost("minedeepreset") and sv.up.pick == MN.NAMED_PICKS, "boost: back to the Core Splitter")
      -- a junk save with a huge row: the cat is clamped into the last Deep a key can name (its rows run past the
      -- keys, with no Deep under it), and the mine opens, draws, digs and shows its Map there without an error
      U.CloseMap()
      T.db.mine = MN.SaveDefaults(wseed); T:MineForget()
      T.db.mine.pos = { 99999999, 0 }
      MN.SaveRepair(T.db.mine)
      ck(T.db.mine.pos[1] == MN.KEY_ROW_MAX and MN.LayerOfRow(MN.KEY_ROW_MAX) == MN.NAMED + MN.DEEP_LAST, "a huge row is clamped into the last Deep: " .. tostring(T.db.mine.pos[1]))
      local okLast, errLast = pcall(function()
        U.Open()
        for _ = 1, 3 do frame(0.05) end
        local mz = U.v.m
        mz:Teleport(MN.KEY_ROW_MAX, 0)
        for _ = 1, 3 do frame(0.05) end
        for dc = -40, 40 do mz.claim:Cell(MN.KEY_ROW_MAX - 30, dc); mz.claim:Cell(MN.KEY_ROW_MAX, dc) end
        U.RefreshPanel()
        U.Readout(mz, mz.r, mz.c + 1, true)
        U.OpenMap(); U.MapPan(5, 5); U.CloseMap()
        for _ = 1, 3 do frame(0.05) end
      end)
      ck(okLast, "the mine opens in the last Deep: " .. tostring(errLast))
      T.db.mine = sv; T:MineForget()
      local texts = {}
      for k = 1, 10 do
        local L = MN.Deep(k)
        texts[#texts + 1] = L.name; texts[#texts + 1] = MN.DeepLandmark(9 + k).name; texts[#texts + 1] = MN.Pick(8 + k).name
        for _, kind in ipairs(MN.DEEP_KINDS) do texts[#texts + 1] = MN.MAT[MN.DeepMatKey(k, kind)].name; texts[#texts + 1] = MN.UseLine(MN.DeepMatKey(k, kind)) end
      end
      for _, t in ipairs(texts) do ck(not t:find("!", 1, true) and not t:find("\226\128\148", 1, true) and not t:lower():find("test", 1, true), "plain text: " .. t) end
      return table.concat(fails, "\n")
    '''.replace("SEEDVAL", str(seed * 7 + 3)))
    assert r == "", "mine deeps:\n" + r
    # (V3 review) the top-left line fits its 360 px in the small font (est_width is for GameFontNormal; the small
    # font is about 10/12 of it), at any Deep, long numerals included
    from test_harness import est_width
    where = lua.eval('table.concat(_WHERE, "\\n")').split("\n")
    assert len(where) == 16, where
    for ln in where:
        assert ln and est_width(ln) * 10 / 12 <= 360, "the top-left line fits: %r is about %.0f" % (ln, est_width(ln) * 10 / 12)
    # (final review) the Bag's Deep headings fit the row's 182 px (GameFontNormal), the rows' names their 110 px (small)
    bag = lua.eval('table.concat(_BAGTEXT, "\\n")').split("\n")
    assert len(bag) >= 50 * 4, len(bag)
    for ln in bag:
        kind, t = ln.split("\t", 1)
        if kind == "head":
            assert est_width(t) <= 182, "a Deep heading fits the row: %r is about %.0f" % (t, est_width(t))
        else:
            assert est_width(t) * 10 / 12 <= 110, "a Deep good's name fits its 110 px: %r is about %.0f" % (t, est_width(t) * 10 / 12)
    print("mine deeps section (the named rows as before, the Deeps' layers, themes, numerals, tints and clamp, the mix and the landmark rooms, "
          "each Deep's own goods registered on their first drop, the Deep picks and their costs, Whetstone, bars and Cut Stone, 1,000 TapCoins "
          "a Deep waiting for the pick, the Bag's Deep headings and Sell leftovers, the crate, Commission part and Deep Haul down deep, the tiles, "
          "tint and wall, the explored-box Map, the save far down, the boosts, plain text): all checks passed")
