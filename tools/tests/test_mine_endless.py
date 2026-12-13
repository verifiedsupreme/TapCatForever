# 1.9.0 the endless mine, step 4 (notes/1.9.0/mine_v2_proposal.md sections 2.1 and 2.2, build step 4): generator 2,
# the endless width, the Magma Halls and the Molten Core.
#   - any chunk at any column and depth comes out the same in any order, from any world of the same seed, after
#     the LRU of 512 chunks has dropped it, and from a reused chunk table: far columns such as +/-40,000 too.
#     The 1.9.0 box's chunks are generator version 1, every other chunk version 2 (its own dice)
#   - the chunk cache is an LRU of 512: the chunk used longest ago goes, its tables are filled again
#   - the wavy borders are worked out per column on demand (cached 64 columns at a time, bounded), and the layer
#     of a cell is picked by its row, then its border: no column clamp anywhere
#   - endless width: every layer has the same rock, ore, seams and gems out at +/-40,000 as in the box (Clay in
#     the Topsoil at -40,000), and no rare profession node outside the box; a sideways landmark with a chest in
#     every layer every 512 columns past the box, opened like the others, with its content hook
#   - the Magma Halls (rows 306-355) and the Molten Core (356-405), the Deeps under them (step 5); their goods, bars at the
#     Smelter, Cut Stone, prices, the Magmaforged Pick (36) and the Core Splitter (65) with the proposal's costs,
#     the first-reach TapCoins 20,000 and 24,000 that wait for the pick one layer behind, the NEXT card after
#     the Shadowforge Pick, the achievements, the uses outside the mine (work orders, the crate, Deep Haul, decor)
#   - the Firelord's Seal: the Molten Core's landmark, asleep over its lava pool, drawn while its room is in
#     view, never a fight
#   - the save: digging far out in the Molten Core is kept; the test boosts (down to the Magma Halls and the
#     Molten Core, to the next sideways landmark) work anywhere; the player text is plain
import os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")


def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local MN, U = T.MINE, T.UI.MINE
      local B, BLOCKS = MN.B, MN.BLOCKS
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      T.db.ui.testMode = true
      T:SetClass("WARRIOR")
      local wseed = SEEDVAL
      local function digest(ch)
        local t = {}
        for i = 0, 255 do t[#t + 1] = ch.cells[i] .. (ch.rich[i] and "r" or "") end
        return table.concat(t, ",")
      end

      ------------------------------------------------ 1. any chunk, any order, anywhere
      local rng = MN.NewRNG(wseed + 5)
      local list = {}
      for _, cx in ipairs({ -2501, -2500, -2499, 2499, 2500, 2501, -33, -32, 31, 32, 0, 65535, -65536 }) do
        for _, cy in ipairs({ 0, 1, 18, 19, 20, 21, 22, 23, 24, 25, 26, 40 }) do list[#list + 1] = { cx, cy } end
      end
      for _ = 1, 120 do list[#list + 1] = { rng:Int(-65536, 65535), rng:Int(0, 30) } end
      local A = MN.NewWorld(wseed)
      local want = {}
      for _, o in ipairs(list) do want[o[1] .. ":" .. o[2]] = digest(A:Chunk(o[1], o[2])) end
      local Bw = MN.NewWorld(wseed)
      for i = #list, 2, -1 do local j = rng:Int(1, i); list[i], list[j] = list[j], list[i] end
      local same, fresh, reused = 0, 0, 0
      local spare = { cells = {}, rich = { [3] = true, [200] = true } }
      for _, o in ipairs(list) do
        local k = o[1] .. ":" .. o[2]
        if digest(Bw:Chunk(o[1], o[2])) == want[k] then same = same + 1 end
        if digest(MN.GenChunk(wseed, o[1], o[2])) == want[k] then fresh = fresh + 1 end
        if digest(MN.GenChunk(wseed, o[1], o[2], nil, spare)) == want[k] then reused = reused + 1 end
      end
      ck(same == #list and fresh == #list and reused == #list, "chunks anywhere come out the same in any order, fresh or in a reused table: "
        .. same .. " " .. fresh .. " " .. reused .. " of " .. #list)
      -- the same chunk after the LRU dropped it
      local C = MN.NewWorld(wseed)
      local d0 = digest(C:Chunk(2500, 21))
      for i = 1, 1500 do C:Chunk(-2500 - i, 3) end
      ck(C.n <= MN.WORLD_CACHE_MAX and digest(C:Chunk(2500, 21)) == d0, "a chunk the LRU dropped comes back the same: " .. C.n)
      ck(MN.ChunkGen(0, 0) == 1 and MN.ChunkGen(-32, 19) == 1 and MN.ChunkGen(31, 19) == 1 and MN.ChunkGen(32, 0) == 2
         and MN.ChunkGen(-33, 5) == 2 and MN.ChunkGen(0, 20) == 2 and MN.GEN == 2, "generator 1 makes the 1.9.0 box's chunks, generator 2 every other")
      ck(digest(MN.GenChunk(wseed, 5, 7, 2)) ~= digest(MN.GenChunk(wseed, 5, 7, 1)), "generator 2 rolls its own dice")
      local other = MN.NewWorld(wseed + 1)
      ck(digest(other:Chunk(2500, 2)) ~= digest(A:Chunk(2500, 2)) and digest(other:Chunk(-2500, 22)) ~= digest(A:Chunk(-2500, 22)), "another seed, another world far out too")

      ------------------------------------------------ 2. the LRU of 512 chunks
      local L1 = MN.NewWorld(wseed)
      local first = L1:Chunk(1000, 1)
      for i = 1, 511 do L1:Chunk(1000 + i, 1) end
      ck(L1.n == 512 and L1:Chunk(1000, 1) == first, "512 chunks are kept, and one used again stays")
      local keep = L1:Chunk(1000, 1)
      local oldest = L1:Chunk(1001, 1)
      for i = 1, 510 do L1:Chunk(1000 + i + 1, 1) end   -- (touches 1002..1511, and 1000 again last of all)
      L1:Chunk(1000, 1)
      local nw = L1:Chunk(5000, 1)
      ck(L1.n == 512 and L1.chunks[MN.ChunkKey(1001, 1)] == nil and L1.chunks[MN.ChunkKey(1000, 1)] == keep, "the chunk used longest ago goes first")
      ck(nw == oldest, "and its tables are filled again for the new chunk")
      local nl, cnt = L1.head, 0
      while nl and cnt < 1000 do cnt = cnt + 1; nl = nl._n end
      ck(cnt == 512 and L1.head == nw, "the LRU's list holds every cached chunk once: " .. cnt)

      ------------------------------------------------ 3. wavy borders per column, the layer by row
      local okTop, okDown, okProxy = 0, 0, 0
      for _, c in ipairs({ -40000, -39999, -512, -513, 511, 512, 40000, 40063, 40064, 999999, -1048576 }) do
        for L = 2, #MN.LAYERS do
          local t, T0 = MN.Top(wseed, L, c), MN.LAYERS[L].top
          if MN.LAYERS[L].waveDown then
            if t >= T0 and t <= T0 + 4 then okDown = okDown + 1 end
          elseif t >= T0 - 2 and t <= T0 + 2 then okTop = okTop + 1 end
          if A.tops[L][c] == t and A:Top(L, c) == t then okProxy = okProxy + 1 end
        end
      end
      ck(okTop == 11 * 7 and okDown == 11 and okProxy == 11 * 8, "each border within its wave at any column: " .. okTop .. " " .. okDown .. " " .. okProxy)
      for c = 100000, 100000 + 64 * (MN.TOPS_CACHE_MAX + 10), 64 do MN.Top(wseed, 3, c) end
      ck(MN.TopsCached() <= MN.TOPS_CACHE_MAX, "the borders' cache is bounded: " .. MN.TopsCached())
      local mono, byRow = 0, 0
      for _, c in ipairs({ -40000, -777, 0, 333, 40000 }) do
        local prev, ok = 1, true
        for r = 0, MN.MADE_ROW_MAX + 30 do
          local L = A:LayerAt(r, c)
          if L < prev or L > prev + 1 then ok = false end
          prev = L
          local nominal = MN.LayerOfRow(r)
          if L == nominal or math.abs(r - MN.Layer(math.max(L, nominal)).top) <= 4 then byRow = byRow + 1 end
        end
        if ok then mono = mono + 1 end
      end
      ck(mono == 5 and byRow == 5 * (MN.MADE_ROW_MAX + 31), "the layer goes down one at a time and follows the row but at a border: " .. mono .. " " .. byRow)

      ------------------------------------------------ 4. endless width: the same layers far out
      local function census(w, c0, c1)
        local kinds, rare, cells = {}, 0, 0
        for cx = math.floor(c0 / 16), math.floor(c1 / 16) do
          for cy = 0, MN.MADE_CY_MAX do
            local ch = w:Chunk(cx, cy)
            for i = 0, 255 do
              local r, c = cy * 16 + math.floor(i / 16), cx * 16 + i % 16
              if r <= MN.MADE_ROW_MAX then
                local L = w:LayerAt(r, c)
                local id = ch.cells[i]
                kinds[L] = kinds[L] or {}
                kinds[L][id] = (kinds[L][id] or 0) + 1
                if BLOCKS[id].kind == "rare" then rare = rare + 1 end
                cells = cells + 1
              end
            end
          end
        end
        return kinds, rare, cells
      end
      for _, span in ipairs({ { 40000, 40511 }, { -40512, -40001 } }) do
        local kinds, rare = census(A, span[1], span[2])
        ck(rare == 0, "no rare profession node outside the 1.9.0 box: " .. rare .. " at " .. span[1])
        for L, lay in ipairs(MN.LAYERS) do
          local k = kinds[L] or {}
          local function has(key) return (k[B[key]] or 0) > 0 end
          for _, e in ipairs(lay.rock) do ck(has(e[1]), lay.short .. " at column " .. span[1] .. " has its " .. e[1]) end
          for _, e in ipairs(lay.ores) do ck(has(e[1]), lay.short .. " at column " .. span[1] .. " has its " .. e[1]) end
          for _, e in ipairs(lay.seams) do ck(has(e[1]), lay.short .. " at column " .. span[1] .. " has its " .. e[1]) end
          local gems = 0
          for _, e in ipairs(lay.gems) do gems = gems + (k[B[e[1]]] or 0) end
          ck(gems > 0, lay.short .. " at column " .. span[1] .. " has gems")
        end
      end
      ck(A:LayerAt(420, -40000) == 10 and A:LayerAt(5000, 40000) == MN.LayerOfRow(5000) and BLOCKS[A:Base(5000, 40000)].kind ~= "bedrock"
         or BLOCKS[A:Base(5001, 40000)].kind ~= "bedrock", "(v2, step 5) the Deeps under the Molten Core, far out too")
      -- the ore share far out is about the box's
      local function oreShare(w, c0, c1, L)
        local kinds = census(w, c0, c1)
        local ore, all = 0, 0
        for id, n in pairs(kinds[L] or {}) do all = all + n; if BLOCKS[id].kind == "ore" then ore = ore + n end end
        return ore / math.max(1, all)
      end
      local sBox, sFar = oreShare(A, -256, 255, 5), oreShare(A, 39744, 40255, 5)
      ck(math.abs(sFar / sBox - 1) < 0.35, string.format("Uldaman's ore far out is about the box's: %.3f %.3f", sFar, sBox))

      ------------------------------------------------ 5. sideways landmarks every 512 columns
      ck(MN.SideLandmark(3, 0) == nil and MN.SideLandmark(3, -1) == nil and MN.SideLandmark(10, 5) ~= nil, "none in the 1.9.0 box (it has its own); (v2, step 5) the Deeps have them too")
      local rooms = 0
      for L = 1, #MN.LAYERS do
        for _, band in ipairs({ 1, -2, 78, -79 }) do
          local lm = MN.SideLandmark(L, band)
          local lay = MN.LAYERS[L]
          local ok = lm and lm.layer == L and lm.c >= band * 512 and lm.c + lm.w <= band * 512 + 511 and lm.r >= lay.top + 3 and lm.r + lm.h <= lay.bottom - 2
          if ok then
            local open, inLayer = 0, 0
            for dr = 0, lm.h - 1 do for dc = 0, lm.w - 1 do
              local id = A:Base(lm.r + dr, lm.c + dc)
              if MN.Passable(id) or id == B.chest then open = open + 1 end
              if A:LayerAt(lm.r + dr, lm.c + dc) == L then inLayer = inLayer + 1 end
            end end
            local cr, cc = lm.r + lm.chest[1], lm.c + lm.chest[2]
            ok = open == lm.w * lm.h and inLayer == lm.w * lm.h and A:Base(cr, cc) == B.chest and MN.ChestAt(cr, cc) == lm
              and MN.LandmarkAt(lm.r, lm.c) == lm and MN.LandmarkByKey(lm.key) == lm and #lm.loot >= 2
          end
          if ok then rooms = rooms + 1 else ck(false, "the sideways landmark of layer " .. L .. " in band " .. band) end
        end
      end
      ck(rooms == #MN.LAYERS * 4, "every layer has its room and chest in every band: " .. rooms)
      -- opening one: the layer's goods into the digging cat's Bag, counted like the others
      T.db.mine = MN.SaveDefaults(wseed)
      T:MineForget()
      local m = T:Miner()
      local slm = MN.SideLandmark(4, 78)
      local s = T:ProfState()
      local ore0, ch0 = s.mats.mn_iron or 0, m.sv.stats.chests
      m:Break(slm.r + slm.chest[1], slm.c + slm.chest[2], B.chest)
      ck((s.mats.mn_iron or 0) == ore0 + 15 and m.sv.stats.chests == ch0 + 1 and m.claim:Cell(slm.r + slm.chest[1], slm.c + slm.chest[2]) == 0,
        "a sideways chest gives Silver Stream's goods once")
      -- the hook: content for a layer's sideways landmarks (build step 7) is used by bands not made yet
      MN.SIDE_CONTENT.deadmines = { { name = "Smugglers' cove", at = "in the smugglers' cove", w = 12, h = 4, loot = { { "mn_salt", 5 } } } }
      local hk = MN.SideLandmark(3, 3001)
      MN.SIDE_CONTENT.deadmines = nil
      ck(hk and hk.name == "Smugglers' cove" and hk.w == 12 and hk.h == 4 and hk.loot[1][1] == "mn_salt", "the content hook")

      ------------------------------------------------ 6. the Magma Halls and the Molten Core
      local MH, MC = MN.LAYERS[8], MN.LAYERS[9]
      ck(MH.key == "magma" and MH.top == 306 and MH.bottom == 355 and MH.H[1] == 182 and MH.H[2] == 228 and MH.stone == "mn_scorched",
        "the Magma Halls: rows 306-355, rock 182 to 228")
      ck(MC.key == "moltencore" and MC.top == 356 and MC.bottom == 405 and MC.H[1] == 319 and MC.H[2] == 399 and MC.stone == "mn_corestone",
        "the Molten Core: rows 356-405, rock 319 to 399")
      ck(MN.LayerInText(8) == "the Magma Halls" and MN.LayerInText(9) == "the Molten Core", "their names in a sentence")
      local GOODS = { mn_scorched = { "stone", "Scorched Stone", 8 }, mn_sulfuron = { "ore", "Sulfuron Ore (dug)", 8 }, mn_fierycore = { "gems", "Fiery Core", 8 },
                      mn_corestone = { "stone", "Core Stone", 9 }, mn_elementium = { "ore", "Elementium Ore (dug)", 9 }, mn_lavacore = { "gems", "Lava Core", 9 } }
      for key, g in pairs(GOODS) do
        local mt, row = MN.MAT[key], T.MAT_BY_KEY[key]
        ck(mt and mt.group == g[1] and mt.name == g[2] and row and row.prof == "mine" and T:MatSource(key), key .. ": a mine good in the Bag")
        ck(MN.GOOD_LAYER[key] == g[3], key .. " is most common in layer " .. g[3] .. ": " .. tostring(MN.GOOD_LAYER[key]))
        ck(math.abs(MN.SellSecs(key) - mt.secs * MN.LayerPrice(g[3])) < 1e-6 and MN.SellSecs(key) > MN.SellSecs("mn_blackrock"), key .. " sells at its layer's price")
        ck(MN.UseLine(key) and MN.USES_SHORT[key], key .. " says what it is for")
      end
      ck(MN.MAT.mn_sulfuron.dug == "sulfuron" and MN.MAT.mn_elementium.dug == "elementium" and T.MAT_BY_KEY.elementium
         and T.MAT_BY_KEY.mn_elementium ~= T.MAT_BY_KEY.elementium, "the dug ores are their own items, apart from a Mining cat's Elementium Ore")
      ck(MN.LayerPrice(8) > MN.LayerPrice(7) and MN.LayerPrice(9) > MN.LayerPrice(8), "deeper sells for more")
      ck(BLOCKS[B.magmarock].drop[1] == "mn_scorched" and BLOCKS[B.corerock].drop[1] == "mn_corestone" and BLOCKS[B.o_sulfuron].drop[1] == "mn_sulfuron"
         and BLOCKS[B.o_elementium].drop[1] == "mn_elementium" and BLOCKS[B.g_fierycore].drop[1] == "mn_fierycore" and BLOCKS[B.g_lavacore].drop[1] == "mn_lavacore",
         "every new block drops its good")
      ck(B.o_copper == 15 and B.bedrock < B.magmarock, "the new blocks come after the old ones (no block id moved)")
      -- bars at the Smelter (the Dwarven Forge), Cut Stone at the Mason's Bench
      local rs, re = MN.REFINE_BY_KEY.bar_sulfuron, MN.REFINE_BY_KEY.bar_elementium
      ck(rs and rs.station == "smelter" and rs.lvl == 3 and rs.out == "mn_bar_sulfuron" and re and re.station == "smelter" and re.lvl == 3
         and re.out == "mn_bar_elementium" and MN.REFINE_BY_KEY.cut_scorched and MN.REFINE_BY_KEY.cut_corestone, "Sulfuron and Elementium Bars at the Dwarven Forge, Cut Stone from both stones")
      ck(MN.SellSecs("mn_bar_sulfuron") > MN.SellSecs("mn_sulfuron") and MN.SellSecs("mn_bar_elementium") > MN.SellSecs("mn_elementium"), "bars sell for more than their ore")
      -- the two picks
      local P7, P8 = MN.PICKS[7], MN.PICKS[8]
      ck(P7.name == "Magmaforged Pick" and P7.power == 36 and P7.home == 8 and P7.smelter == 3 and P7.cost.mn_bar_sulfuron == 1670 and P7.cost.mn_blackrock == 3340
         and P7.cost.mn_fierycore == 12, "the Magmaforged Pick: 36, 1,670 Sulfuron Bars, 3,340 Blackrock Chunks, 12 Fiery Cores")
      ck(P8.name == "Core Splitter" and P8.power == 65 and P8.home == 9 and P8.smelter == 3 and P8.cost.mn_bar_elementium == 2620 and P8.cost.mn_scorched == 4040
         and P8.cost.mn_lavacore == 12, "the Core Splitter: 65, 2,620 Elementium Bars, 4,040 Scorched Stone, 12 Lava Cores")
      for i, L in ipairs({ 8, 9 }) do
        local a, b = U.LayerSwings(L, MN.Power(6 + i, 0))
        ck(a >= 5 and b <= 7, MN.PICKS[6 + i].name .. " at home: " .. a .. "-" .. b .. " swings")
      end
      local sa, sb = U.LayerSwings(9, MN.Power(6, 0))
      ck(sa == 16 and sb == 20, "the Shadowforge Pick in the Molten Core: 16 to 20 swings")
      -- NEXT walks on to them
      local sv = T:MineState()
      for _, b in ipairs(MN.CAMP) do sv.camp[b.key] = #b.levels end
      sv.up.pick = 6
      ck(MN.NextGoal(sv) == "Magmaforged Pick", "after the Shadowforge Pick, NEXT is the Magmaforged Pick: " .. tostring(MN.NextGoal(sv)))
      sv.up.pick = 7
      ck(MN.NextGoal(sv) == "Core Splitter", "then the Core Splitter")
      sv.up.pick = 8
      ck(MN.NextGoal(sv) == "Obsidian Pick", "(v2, step 5) then the Deep picks, from the Obsidian Pick: " .. tostring(MN.NextGoal(sv)))
      -- the first-reach TapCoins: 20,000 and 24,000, each waiting for the pick one layer behind
      ck(MN.LAYER_COINS[8] == 20000 and MN.LAYER_COINS[9] == 24000, "20,000 and 24,000 TapCoins")
      ck(select(2, MN.LayerCoinsPick(8)).name == "Shadowforge Pick" and select(2, MN.LayerCoinsPick(9)).name == "Magmaforged Pick", "they wait for the Shadowforge and Magmaforged Picks")
      T.db.mine = MN.SaveDefaults(wseed); T.db.mineLayerCoins = nil
      T:MineForget()
      m = T:Miner()
      local c0 = T.db.coins or 0
      -- a shaft sunk with the Old Kobold Pick: every layer reached on the way down
      for _ = 1, 8 do T:TestBoost("minedeeper") end
      ck(T:TestBoost("minecore") and m.claim:LayerAt(m.r, m.c) == 9 and m:Supported(m.r, m.c), "boost: down to the Molten Core")
      local sv2 = T:MineState()
      ck(sv2.reached[8] and sv2.reached[9] and (T.db.coins or 0) - c0 == 2000 + 4000, "the Old Kobold Pick reaching the Molten Core: the Copper Seams and the Deadmines pay, the rest waits: " .. ((T.db.coins or 0) - c0))
      local wL, wC, wP = T:MineLayerCoinsWaiting()
      ck(wL == 4 and wP.name == "Miner's Pick", "the first layer waiting is Silver Stream")
      sv2.up.pick = 5
      T:MinePayWaitingLayers()
      local c1 = T.db.coins
      sv2.up.pick = 6
      ck(T:MinePayWaitingLayers() == 20000 and T.db.coins == c1 + 20000, "the Shadowforge Pick pays the Magma Halls' 20,000")
      local wl2, wc2, wp2 = T:MineLayerCoinsWaiting()
      ck(wl2 == 9 and wc2 == 24000 and wp2.name == "Magmaforged Pick", "the Molten Core's 24,000 wait for the Magmaforged Pick")
      ck(T:TestBoost("minepicknext") and sv2.up.pick == 7 and T:MineLayerCoinsWaiting() == nil and T.db.coins == c1 + 44000, "the Magmaforged Pick pays them")
      local MA = {}
      for _, a in ipairs(MN.ACHIEVEMENTS) do MA[a.layer] = a end
      ck(MA[8] and MA[9] and MA[8].desc == "Dig down to the Magma Halls." and MA[9].desc == "Dig down to the Molten Core.", "an achievement for each")
      -- making the Magmaforged Pick at the camp
      T.db.mine = MN.SaveDefaults(wseed); T:MineForget()
      local sv3 = T:MineState()
      for _, b in ipairs(MN.CAMP) do sv3.camp[b.key] = #b.levels end
      sv3.up.pick = 6
      local mats = T:ProfState().mats
      for k, n in pairs(P7.cost) do mats[k] = (mats[k] or 0) + n end
      local _, done = T:MineHandIn(P7.pkey)
      ck(done and sv3.up.pick == 7 and sv3.up.whet == 0, "the Magmaforged Pick is made at the camp")
      ck(MN.UpgradeCost("whet", 1, 6).mn_scorched == 140 and MN.UpgradeCost("whet", 1, 5).mn_blackrock == 100 and MN.UpgradeCost("whet", 5, 7).mn_corestone == 700 and MN.UpgradeCost("whet", 2, 8).mn_d1_stone == 280,
        "the Whetstone takes the stone of the layer under the pick's home (140 a rank from the Shadowforge Pick on, V7 review)")
      -- uses outside the mine: the Thorium Brotherhood's orders, the crate, Deep Haul, the decor
      sv3.reached = {}
      for k = 1, 9 do sv3.reached[k] = true end
      sv3.stats.blocks, sv3.stats.deepest = 10, 400
      local ordered = {}
      for _ = 1, 400 do local o = T:MineWorkOrder("blacksmithing", "WARRIOR", 1); if o then ordered[o.key] = true end end
      for _ = 1, 200 do local o = T:MineWorkOrder("tailoring", "WARRIOR", 1); if o then ordered[o.key] = true end end
      ck(ordered.mn_sulfuron and ordered.mn_elementium and ordered.mn_fierycore and ordered.mn_lavacore and ordered.mn_bar_elementium,
        "work orders ask for the new ore, cores and bars")
      local crate = T:MineCrate()
      ck(crate[2][1] == "mn_bar_elementium" and crate[3][1] == "mn_lavacore", "the claim foreman's crate asks for the deepest bar and gem")
      local q = { counter = "mineHaul", tier = 3, goal = 60 }
      T.QUEST_DELIVERY.mineHaul.setup(T, q)
      ck(q.deliver[1][1] == "mn_corestone" and q.desc == "Haul 60 Core Stone from the Molten Core.", "Deep Haul: " .. tostring(q.desc))
      ck(MN.DECOR_BY_KEY.ember_brazier.cost.mn_fierycore and MN.DECOR_BY_KEY.firelord_sigil.cost.mn_lavacore
         and MN.LANDMARK_BY_KEY.smeltery.blueprint == "ember_brazier" and MN.LANDMARK_BY_KEY.firelord.blueprint == "firelord_sigil",
         "two decor pieces, their blueprints in the two new landmarks")

      ------------------------------------------------ 7. the Firelord's Seal
      local seal = MN.LANDMARK_BY_KEY.firelord
      ck(seal and seal.layer == 9 and seal.seal and seal.lit and seal.name == "Firelord's Seal" and #seal.lava >= 4, "the Firelord's Seal in the Molten Core, over a lava pool")
      for k in pairs(seal) do ck(k ~= "boss" and k ~= "hp" and k ~= "fight" and k ~= "creature", "never a fight: " .. k) end
      ck(MN.ChestAt(seal.r + seal.chest[1], seal.c + seal.chest[2]) == seal and MN.LANDMARK_BY_KEY.smeltery.layer == 8, "its chest, and the Magma Halls' abandoned smeltery")
      T:ToggleWindow()
      U.Open()
      local v = U.v
      local function frame(e) _clock = _clock + e; v.scripts.OnUpdate(v, e) end
      m = T:Miner()
      local at = {}
      local setPoint = v.firelord.SetPoint
      v.firelord.SetPoint = function(self, ...) at = { ... }; return setPoint(self, ...) end
      m:Teleport(seal.r + seal.h - 1, seal.c + 2)
      for _ = 1, 4 do frame(0.05) end
      ck(v.firelord:IsShown() and v.sealWall:IsShown(), "the sleeping Firelord shows while his room is in view")
      ck(at[1] == "BOTTOM" and math.abs((at[4] or 0) - (seal.c + U.FIRELORD_COL - v.baseC) * U.CELL) < 0.01
         and math.abs((at[5] or 0) + (seal.r + seal.h - 1 - v.baseR + 0.45) * U.CELL) < 0.01, "over his pool: " .. tostring(at[4]) .. "," .. tostring(at[5]))
      v.firelord.SetPoint = setPoint
      m:Teleport(-1, 0)
      for _ = 1, 4 do frame(0.05) end
      ck(not v.firelord:IsShown() and not v.sealWall:IsShown(), "and hides away from it")
      for _, f in ipairs({ "tiles_8", "tiles_9", "wall_8", "wall_9", "wall_10", "firelord" }) do
        local found = false
        for _, t in ipairs(U.TEXTURES) do if t == f then found = true end end
        ck(found, "the screen knows " .. f)
      end
      v:Close()

      ------------------------------------------------ 8. the save far out, the boosts anywhere
      T.db.mine = MN.SaveDefaults(wseed); T:MineForget()
      m = T:Miner()
      m:Teleport(-1, -40000)
      ck(T:TestBoost("minemagma") and m.claim:LayerAt(m.r, m.c) == 8 and math.abs(m.c + 40000) <= 60 and m:Supported(m.r, m.c), "boost: down to the Magma Halls at column -40,000")
      ck(T:TestBoost("mineside"), "boost: to the next sideways landmark")
      local band = math.floor(m.c / 512)
      local slm2 = MN.SideLandmark(8, band)
      ck(slm2 and m.r == slm2.r + slm2.h - 1 and m.claim:Cell(slm2.r + slm2.chest[1], slm2.c + slm2.chest[2]) == B.chest, "the cat beside its chest: " .. m.r .. "," .. m.c)
      -- (v2 review) the shaft boosts never end in the still lava of the deep caves, wherever the cat is
      local r0, c0 = m.r, m.c
      for k = 0, 39 do
        m:Teleport(-1, -40000 + k * 37)
        T:TestBoost(k % 2 == 0 and "minecore" or "minemagma")
        ck(MN.Passable(m.claim:Cell(m.r, m.c)), "the shaft ends in an open cell at column " .. m.c .. ": " .. tostring(m.claim:Cell(m.r, m.c)))
      end
      m:Teleport(r0, c0)
      T:TestBoost("minecore")
      ck(MN.Passable(m.claim:Cell(m.r, m.c)), "the cat stands in an open cell")
      local dug = {}
      for dr = 1, 6 do for dc = -3, 3 do
        local r2, c2 = m.r + dr, m.c + dc
        if #dug < 6 and MN.Diggable(m.claim:Cell(r2, c2)) then m:Break(r2, c2, m.claim:Cell(r2, c2)); dug[#dug + 1] = { r2, c2 } end
      end end
      T:MineForget()
      local m2 = T:Miner()
      local kept = 0
      for _, p in ipairs(dug) do if m2.claim:Dug(p[1], p[2]) and m2.claim:Cell(p[1], p[2]) == 0 and m2.claim:LayerAt(p[1], p[2]) == 9 then kept = kept + 1 end end
      ck(#dug == 6 and kept == 6 and m2.c < -39000, "digging far out in the Molten Core is kept: " .. kept .. " of " .. #dug .. " at column " .. m2.c)
      ck(MN.Made(405, -40000) and MN.Made(406, 0) and MN.Made(0, 999999) and MN.Made(4000000, 5) and not MN.Made(-1, 0), "made for good: (v2, step 5) every row from the grass down, at any column")

      ------------------------------------------------ 9. plain player text
      local texts = {}
      for _, L in ipairs({ MH, MC }) do texts[#texts + 1] = L.name end
      for key in pairs(GOODS) do texts[#texts + 1] = MN.USES[key]; texts[#texts + 1] = MN.USES_SHORT[key] end
      for _, k in ipairs({ "mn_bar_sulfuron", "mn_bar_elementium", "mn_blackrock" }) do texts[#texts + 1] = MN.USES[k]; texts[#texts + 1] = MN.USES_SHORT[k] end
      for _, lm in ipairs({ MN.LANDMARK_BY_KEY.smeltery, seal, MN.SideLandmark(2, 5) }) do texts[#texts + 1] = lm.name; texts[#texts + 1] = lm.at end
      for _, a in ipairs({ MA[8], MA[9] }) do texts[#texts + 1] = a.name; texts[#texts + 1] = a.desc end
      texts[#texts + 1] = MN.CAMP_BY_KEY.smelter.levels[3].about
      for _, d in ipairs({ MN.DECOR_BY_KEY.ember_brazier, MN.DECOR_BY_KEY.firelord_sigil }) do texts[#texts + 1] = d.name end
      for _, b in ipairs(T.TEST_BOOSTS) do if b.key == "minemagma" or b.key == "minecore" or b.key == "mineside" then texts[#texts + 1] = b.label end end
      ck(#texts >= 30, "the new text: " .. #texts)
      for _, t in ipairs(texts) do
        ck(type(t) == "string" and t ~= "" and not t:find("!", 1, true) and not t:find("\226\128\148", 1, true), "plain text: " .. tostring(t))
        if type(t) == "string" and not t:find("^Mine: ") then ck(not t:lower():find("test", 1, true), "never mentions test mode: " .. t) end
      end
      return table.concat(fails, "; ")
    '''.replace("SEEDVAL", str(seed * 31 + 7)))
    assert r == "", "mine endless: " + r
    for f in ("tiles_8", "tiles_9", "wall_8", "wall_9", "wall_10", "firelord"):
        assert os.path.exists(os.path.join(ROOT, "Art", "mine", f + ".tga")), "mine endless: Art/mine/%s.tga" % f
    print("mine endless (generator 2: any chunk anywhere in any order, the LRU of 512, borders per column, the layers far out, "
          "sideways landmarks and their hook, the Magma Halls and the Molten Core, their goods, picks, TapCoins and uses, "
          "the Firelord's Seal, the save far out, the boosts, plain text): all checks passed")
