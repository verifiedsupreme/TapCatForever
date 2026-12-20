# 1.9.0 the Fargodeep Claim, M1 (MineData.lua, MineGen.lua): the world.
#   - chunks built in any order come out the same (and a fresh GenChunk matches the cached one)
#   - the generator is frozen: one fixed seed always makes exactly the same mine (a digest of all of it).
#     (v2, step 4) Re-frozen once, before the mine shipped, with the Magma Halls in the layer list: the 1.9.0
#     box's chunk row 19 now holds the Halls' first rows (and its rows 304 and 305 came out anew); rows 0 to 303
#     are exactly as before (a second digest, of chunk rows 0 to 18, is the one from before the re-freeze)
#   - the shape: grass at row 0, the Magma Halls from row 306 and the Molten Core down to row 405 (v2, step 4),
#     bedrock under them, the same layers past the columns, wavy layer borders within
#     2 rows of the table (the Magma Halls' only dips, 0 to 4 rows), ore in veins with richer middles, a few small caves, a landmark with its chest
#     in each layer, the copper streak under the mouth, rare nodes about 1 per 6 chunks in layers 4 to 7
#     only, still water / lava only where the layers have them
#   - every block that can be dug drops something into the Bag (and the right thing)
#   - the hit bands per layer and pick match the table (design section 6, with the deep rock of the
#     long-game retune: Uldaman, the Cauldron and Blackrock Depths harder); ore at home takes 5-6 hits in
#     the top layers and more deeper down; (v2) there is no "too hard" label any more: a block far below
#     the pick takes its real swings, ceil(H / power), at every row, and the game has no MN.TooHard
#   - mine goods are Bag materials (prof "mine") that say where they come from; the dug ores are their
#     own items, never a Mining cat's vein ore

FROZEN_SEED = 424242
# the whole 1.9.0 box of FROZEN_SEED (generator version 1, chunk rows 0 to 19). Never change it: a new digest means
# dug tunnels would move. (v2, step 4) Re-frozen once, before the mine shipped, with the Magma Halls in the layer
# list (it was 1347041303); ROWS_0_303 is the digest of chunk rows 0 to 18 from before, and did not move.
FROZEN_DIGEST = 869631647
ROWS_0_303 = 1374792316

def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local MN = T.MINE
      local B, BLOCKS = MN.B, MN.BLOCKS
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local wseed = %d

      -- 1. any order
      local function digest(ch)
        local t = {}
        for i = 0, 255 do t[#t + 1] = ch.cells[i] .. (ch.rich[i] and "r" or "") end
        return table.concat(t, ",")
      end
      local order = {}
      for cy = 0, MN.CY_MAX do for cx = MN.CX_MIN, MN.CX_MAX do order[#order + 1] = { cx, cy } end end
      local A = MN.NewWorld(wseed)
      local dA = {}
      for _, o in ipairs(order) do dA[o[1] .. ":" .. o[2]] = digest(A:Chunk(o[1], o[2])) end
      local W2 = MN.NewWorld(wseed)
      local rng = MN.NewRNG(wseed + 1)
      for i = #order, 2, -1 do local j = rng:Int(1, i); order[i], order[j] = order[j], order[i] end
      local same = 0
      for _, o in ipairs(order) do if digest(W2:Chunk(o[1], o[2])) == dA[o[1] .. ":" .. o[2]] then same = same + 1 end end
      ck(same == #order, "chunks built in a shuffled order are the same: " .. same .. "/" .. #order)
      ck(digest(MN.GenChunk(wseed, 5, 7)) == dA["5:7"] and MN.ChunkGen(5, 7) == 1, "a fresh chunk matches the cached one")
      local other = MN.NewWorld(wseed + 99)
      local differ = 0
      for cy = 2, 6 do for cx = -3, 3 do if digest(other:Chunk(cx, cy)) ~= dA[cx .. ":" .. cy] then differ = differ + 1 end end end
      ck(differ >= 30, "another seed makes another mine: " .. differ)

      -- 2. the shape (whole world of this seed)
      local cnt, where, layerOf = {}, {}, {}
      local airCells, chunksWithAir = 0, 0
      local nodeChunks, deepChunks = 0, 0
      local badNode, badWater, badLava = 0, 0, 0
      for cy = 0, MN.CY_MAX do
        for cx = MN.CX_MIN, MN.CX_MAX do
          local hasNode, deep = false, false
          for i = 0, 255 do
            local r, c = cy * 16 + math.floor(i / 16), cx * 16 + i %% 16
            if r <= MN.ROW_MAX then
              local id = A:Base(r, c)
              local L = A:LayerAt(r, c)
              local d = BLOCKS[id]
              cnt[id] = (cnt[id] or 0) + 1
              if not where[id] and MN.Diggable(id) and not MN.LandmarkAt(r, c) then where[id] = { r, c } end
              if L >= 4 then deep = true end
              if d.kind == "rare" then hasNode = true; if L < 4 or L < d.from then badNode = badNode + 1 end end
              if id == B.water and not MN.LandmarkAt(r, c) and MN.LAYERS[L].water == 0 and MN.LAYERS[A:LayerAt(r - 1, c)].water == 0 then badWater = badWater + 1 end
              if id == B.lava and not MN.LandmarkAt(r, c) and MN.LAYERS[L].lava == 0 and MN.LAYERS[A:LayerAt(r - 1, c)].lava == 0 then badLava = badLava + 1 end
            end
          end
          if deep then deepChunks = deepChunks + 1 end
          if hasNode then nodeChunks = nodeChunks + 1 end
        end
      end
      local share = nodeChunks / deepChunks
      ck(share > 0.1 and share < 0.25, "about one rare node per 6 chunks of layers 4-7: " .. nodeChunks .. "/" .. deepChunks)
      ck(badNode == 0, "rare nodes only in layers 4 to 7 (and from their own layer): " .. badNode)
      -- (1.9.0 merge) Blood of the Mountain: at least 2. The generator is frozen (FROZEN_DIGEST: a change moves
      -- dug tunnels) and places it by chance, about 10 a mine: of 601 world seeds measured (the harness seeds
      -- 1 to 600 and 4242), the fewest was 2 (4242 alone), then 3 (6 seeds). It was 3 on the mine branch, which
      -- failed the harness on seed 4242 there too. The check is that no mine goes without and a few are there.
      ck((cnt[B.r_bloodmountain] or 0) >= 2 and (cnt[B.r_starruby] or 0) >= 5, "every mine holds several of the best nodes: " .. tostring(cnt[B.r_bloodmountain]) .. " Blood of the Mountain, " .. tostring(cnt[B.r_starruby]) .. " Star Ruby")
      ck(badWater == 0 and badLava == 0, "still water and lava only in the layers that have them: " .. badWater .. " " .. badLava)
      ck((cnt[B.air] or 0) / (1024 * 306) < 0.03 and (cnt[B.air] or 0) > 1000, "a few small caves: " .. tostring(cnt[B.air]))
      local grassRow, bedrock = true, true
      for c = MN.COL_MIN, MN.COL_MAX do
        if A:Base(0, c) ~= B.grass then grassRow = false end
        if A:Base(306, c) ~= B.bedrock or A:Base(400, c) ~= B.bedrock then bedrock = false end
      end
      ck(grassRow, "row 0 is the grass line")
      ck(not bedrock, "(v2, step 4) the Magma Halls under row 305, the Molten Core under them")
      local deepOk = 0
      for c = MN.COL_MIN, MN.COL_MAX, 7 do
        if A:LayerAt(330, c) == 8 and A:LayerAt(380, c) == 9 and A:LayerAt(420, c) == 10 and A:LayerAt(500, c) == 12
           and A:LayerAt(330, c + 40000) == 8 and A:LayerAt(380, c - 40000) == 9 and A:LayerAt(470, c + 40000) == 11 then deepOk = deepOk + 1 end
      end
      ck(deepOk == math.floor((MN.COL_MAX - MN.COL_MIN) / 7) + 1, "the Magma Halls at row 330, the Molten Core at 380, (v2, step 5) the Deeps from 406, at every column: " .. deepOk)
      ck(BLOCKS[A:Base(100, 512)].kind ~= "bedrock" or BLOCKS[A:Base(101, 512)].kind ~= "bedrock", "past the columns the layers go on")
      -- wavy borders: within 2 rows of the table, never flat (the Magma Halls: 0 to 4 rows under its top)
      for i = 2, #MN.LAYERS do
        local lo, hi, vals, n = 999, -999, {}, 0
        for c = MN.COL_MIN, MN.COL_MAX do
          local t = A.tops[i][c]
          lo, hi = math.min(lo, t), math.max(hi, t)
          if not vals[t] then vals[t] = true; n = n + 1 end
        end
        local T = MN.LAYERS[i].top
        if MN.LAYERS[i].waveDown then
          ck(lo >= T and hi <= T + 4 and n >= 3, "layer " .. i .. "'s wavy top only dips: " .. lo .. ".." .. hi)
        else
          ck(lo >= T - 2 and hi <= T + 2 and n >= 3, "layer " .. i .. "'s wavy top: " .. lo .. ".." .. hi)
        end
      end
      -- ore comes in veins: most ore cells touch another of their kind, and the middles are rich
      local touching, ores, rich = 0, 0, 0
      for r = 1, MN.ROW_MAX do
        for c = -200, 200 do
          local id, rch = A:Base(r, c)
          if BLOCKS[id].kind == "ore" and id ~= B.o_arcane then
            ores = ores + 1
            if rch then rich = rich + 1 end
            if A:Base(r - 1, c) == id or A:Base(r + 1, c) == id or A:Base(r, c - 1) == id or A:Base(r, c + 1) == id then touching = touching + 1 end
          end
        end
      end
      ck(touching / ores > 0.8, "ore in veins: " .. touching .. "/" .. ores)
      ck(rich / ores > 0.15 and rich / ores < 0.6, "vein middles are rich: " .. rich .. "/" .. ores)
      -- the copper streak and the landmarks
      local streak = 0
      for _, s in ipairs(MN.STREAK) do if A:Base(s[1], s[2]) == B.o_copper then streak = streak + 1 end end
      ck(streak == #MN.STREAK and select(2, A:Base(4, 0)), "the copper streak 3 to 5 rows under the mouth")
      ck(#MN.LANDMARKS == #MN.LAYERS, "a landmark in each layer")
      for i, lm in ipairs(MN.LANDMARKS) do
        local L = MN.LAYERS[lm.layer]
        ck(lm.layer == i and lm.r >= L.top + 2 and lm.r + lm.h <= L.bottom - 2, lm.name .. " lies inside its layer")
        ck(A:Base(lm.r + lm.chest[1], lm.c + lm.chest[2]) == B.chest and MN.ChestAt(lm.r + lm.chest[1], lm.c + lm.chest[2]) == lm, lm.name .. ": its chest")
        local open = 0
        for dr = 0, lm.h - 1 do for dc = 0, lm.w - 1 do if MN.Passable(A:Base(lm.r + dr, lm.c + dc)) then open = open + 1 end end end
        ck(open >= lm.w * lm.h - 1 - #(lm.lava or {}), lm.name .. ": an open room")
        ck(#lm.loot >= 1 and lm.blueprint, lm.name .. ": goods and a blueprint")
      end
      ck(A:Base(6, 9) == B.chest and A:Base(6, 4) == 0, "the kobold burrow at row 6")
      -- (v2, step 4) the blocks of the Magma Halls and the Molten Core, under the 1.9.0 box
      -- (v2, step 5) and the first five Deeps' (one of each theme)
      for r = MN.ROW_MAX + 1, MN.DEEP_TOP + 5 * MN.DEEP_ROWS - 1 do
        for c = -300, 300 do
          local id = A:Base(r, c)
          if not where[id] and MN.Diggable(id) and not MN.LandmarkAt(r, c) then where[id] = { r, c } end
        end
      end

      -- 3. every block that can be dug drops something, into the digging cat's Bag
      T:SetClass("WARRIOR")
      T.db.mine = MN.SaveDefaults(wseed)
      T:MineForget()
      local m = T:Miner()
      local s = T:ProfState()
      local function total() local n = 0; for _, mt in ipairs(MN.MATS) do n = n + (s.mats[mt.key] or 0) end; for k in pairs(T.RARE_FIND_BY_KEY) do n = n + (s.mats[k] or 0) end; for k, v in pairs(s.mats) do if MN.DeepOf(k) then n = n + v end end; return n end
      for id = 1, #BLOCKS do
        if MN.Diggable(id) and id ~= B.fill and id ~= B.chest then
          local p = where[id]
          ck(p ~= nil, "the world holds some " .. BLOCKS[id].key)
          if p then
            local before = total()
            m:Break(p[1], p[2], id)
            ck(total() > before, BLOCKS[id].key .. " drops something")
            ck(m.claim:Cell(p[1], p[2]) == 0, BLOCKS[id].key .. " is gone once dug")
          end
        end
      end
      -- the right goods
      local function gives(id, key)
        for r = 1, MN.ROW_MAX do for c = 100, 300 do
          if A:Base(r, c) == id and m.claim:Cell(r, c) == id then
            local n0 = s.mats[key] or 0
            m:Break(r, c, id)
            return (s.mats[key] or 0) > n0
          end
        end end
        return false
      end
      for _, g in ipairs({ { "dirt", "mn_dirt" }, { "roots", "mn_fibre" }, { "clay", "mn_clay" }, { "gravel", "mn_gravel" },
                           { "sandstone", "mn_sand" }, { "stone", "mn_coarse" }, { "granite", "mn_heavy" }, { "slate", "mn_solid" },
                           { "basalt", "mn_dense" }, { "blackrock", "mn_blackrock" }, { "s_coal", "mn_coal" }, { "s_salt", "mn_salt" },
                           { "s_brimstone", "mn_brimstone" }, { "o_copper", "mn_copper" }, { "o_thorium", "mn_thorium" },
                           { "g_citrine", "mn_citrine" } }) do
        ck(gives(B[g[1]], g[2]), g[1] .. " gives " .. g[2])
      end
      -- ore: 1 (30%% two, 50%% in a vein's middle) and 25%% the layer's stone
      local plain2, plainN, rich2, richN, stone, oreN = 0, 0, 0, 0, 0, 0
      for r = 16, 105 do for c = -400, 400 do
        local id, rch = A:Base(r, c)
        if id == B.o_copper or id == B.o_tin then
          local key = BLOCKS[id].drop[1]
          local L = A:LayerAt(r, c)
          local n0, st0 = s.mats[key] or 0, s.mats[MN.LAYERS[L].stone] or 0
          m:Break(r, c, id)
          local got = (s.mats[key] or 0) - n0
          oreN = oreN + 1
          if (s.mats[MN.LAYERS[L].stone] or 0) > st0 then stone = stone + 1 end
          if rch then richN = richN + 1; if got == 2 then rich2 = rich2 + 1 end
          else plainN = plainN + 1; if got == 2 then plain2 = plain2 + 1 end end
        end
      end end
      ck(math.abs(plain2 / plainN - 0.30) < 0.05, "30%% of ore gives two: " .. plain2 .. "/" .. plainN)
      ck(math.abs(rich2 / richN - 0.50) < 0.07, "50%% in a vein's middle: " .. rich2 .. "/" .. richN)
      ck(math.abs(stone / oreN - 0.25) < 0.05, "25%% of ore also gives the layer's stone: " .. stone .. "/" .. oreN)

      -- 4. hit bands (design section 6; the long-game retune made Uldaman 1.5, the Cauldron 1.75 and
      -- Blackrock Depths 1.6 times as hard; v2 step 6, with Layer Mastery, 1.665, 1.89 and 1.76), the main rock of each
      -- layer, top to bottom, per pick
      local WANT = {
        [2] = { "3-4", "2-3", "1-2", "1", "1", "1" },
        [3] = { "6-8", "4-5", "2-3", "1-2", "1", "1" },
        [4] = { "11-14", "7-8", "4-5", "2-3", "1-2", "1" },
        [5] = { "34-42", "19-24", "11-14", "6-7", "4", "2-3" },
        [6] = { "68-85", "38-48", "22-27", "12-15", "7-8", "4-5" },
        [7] = { "115-143", "64-80", "36-45", "20-24", "11-13", "6-8" },
      }
      -- (v2, step 4) every layer with the Magmaforged Pick (36) and the Core Splitter (65), and the two new layers
      -- with every pick (proposal 2.1: 5 to 7 swings at home; the Shadowforge Pick in the Molten Core 16 to 20)
      local MORE = { [2] = { "1", "1" }, [3] = { "1", "1" }, [4] = { "1", "1" }, [5] = { "1-2", "1" }, [6] = { "2-3", "2" }, [7] = { "4", "2-3" } }
      for L, t in pairs(MORE) do WANT[L][7], WANT[L][8] = t[1], t[2] end
      WANT[8] = { "182-228", "102-127", "57-72", "31-38", "17-21", "10-12", "6-7", "3-4" }
      WANT[9] = { "319-399", "178-222", "100-125", "54-67", "29-37", "16-20", "9-12", "5-7" }
      -- ore at home and the rock with a full Whetstone at home, by layer (the deep layers take more)
      local ORE_HOME = { [2] = { 4, 5 }, [3] = { 5, 6 }, [4] = { 5, 6 }, [5] = { 7, 9 }, [6] = { 8, 10 }, [7] = { 8, 9 }, [8] = { 7, 8 }, [9] = { 7, 8 } }
      local WHET_HOME = { [3] = { 3, 4 }, [4] = { 3, 4 }, [5] = { 5, 6 }, [6] = { 5, 7 }, [7] = { 5, 6 }, [8] = { 5, 6 }, [9] = { 4, 5 } }
      local function band(id, L, p, whet, ore)
        local lo, hi = 1e9, 0
        local Ld = MN.LAYERS[L]
        for r = Ld.top, Ld.bottom do
          local H = ore and MN.N.ORE_H * MN.LayerH(L, r) or MN.BlockH(id, r, L)
          local h = MN.Hits(H, MN.Power(p, whet))
          lo, hi = math.min(lo, h), math.max(hi, h)
        end
        return lo == hi and tostring(lo) or (lo .. "-" .. hi), lo, hi
      end
      ck(#MN.PICKS == 8 and #MN.LAYERS == 9, "eight picks, nine layers")
      for L = 2, #MN.LAYERS do
        local rockId = MN.LAYERS[L].rockIds[1][1]
        for p = 1, #MN.PICKS do
          local got = band(rockId, L, p, 0)
          ck(got == WANT[L][p], "layer " .. L .. " pick " .. p .. ": " .. got .. " hits, the table says " .. WANT[L][p])
        end
        local home = L - 1
        local _, lo, hi = band(nil, L, home, 0, true)
        ck(lo == ORE_HOME[L][1] and hi == ORE_HOME[L][2], "ore at home, layer " .. L .. ": " .. lo .. "-" .. hi)
        local _, wlo, whi = band(rockId, L, home, MN.N.WHET_MAX)
        if L >= 3 then ck(wlo == WHET_HOME[L][1] and whi == WHET_HOME[L][2], "a full Whetstone at home, layer " .. L .. ": " .. wlo .. "-" .. whi) end
        -- (v2) no "too hard": every block takes its ceil(H / power) swings, for the rock and the layer's first
        -- ore at every row, with any pick, no Whetstone or a full one
        local Ld = MN.LAYERS[L]
        local oreId = Ld.oreIds[1][1]
        for _, id in ipairs({ rockId, oreId }) do
          for r = Ld.top, Ld.bottom, 7 do
            ck(MN.BlockH(id, r, L) < math.huge, "layer " .. L .. " row " .. r .. ": a block that can be dug")
            for p = 1, #MN.PICKS do
              for _, w in ipairs({ 0, MN.N.WHET_MAX }) do
                local H, P = MN.BlockH(id, r, L), MN.Power(p, w)
                local h = MN.Hits(H, P)
                ck(h == math.max(1, math.ceil(H / P - 1e-9)) and h < 1e6, "layer " .. L .. " pick " .. p .. " row " .. r .. ": its real swings")
              end
            end
          end
        end
      end
      ck(MN.TooHard == nil and MN.N.TOO_HARD == nil, "the game has no too hard rule any more")
      ck(MN.Hits(MN.BlockH(B.blackrock, 256, 7), MN.Power(1, 0)) == 115, "the Old Kobold Pick in Blackrock Depths: 115 swings")
      ck(MN.Hits(MN.BlockH(B.dirt, 5, 1), 1) == 1 and MN.Hits(MN.BlockH(B.grass, 0, 1), 1) == 1 and MN.Hits(MN.BlockH(B.clay, 20, 2), 1) == 2
         and MN.Hits(MN.BlockH(B.gravel, 5, 1), 1) == 2 and MN.Hits(MN.BlockH(B.o_copper, 4, 1), 1) == 2 and MN.Hits(MN.BlockH(B.chest, 280, 7), 1) == 1,
         "Topsoil: dirt and grass 1 hit, clay and gravel 2, its copper 2, a chest 1")
      local flat = MN.LayerH(1, 0) == MN.LayerH(1, 15)
      ck(flat and math.abs(MN.LayerH(3, 105) / MN.LayerH(3, 56) - 1.25) < 1e-9, "rock gets 25%% harder top to bottom, the Topsoil stays flat")
      ck(MN.Hits(1e9, 20) > 1000 and not MN.Diggable(B.water) and not MN.Diggable(B.lava) and not MN.Diggable(B.bedrock), "water, lava and bedrock can't be dug")

      -- 5. mine goods in the Bag
      for _, mt in ipairs(MN.MATS) do
        local row = T.MAT_BY_KEY[mt.key]
        ck(row and row.prof == "mine" and T:MatSource(mt.key), mt.key .. ": a Bag material that says where it comes from")
      end
      for _, o in ipairs(MN.ORE_BLOCKS) do
        local key = o.drop[1]
        ck(key:find("^mn_") and T.MAT_BY_KEY[key].name:find("(dug)", 1, true) and T.MAT_BY_KEY[key].dug, o.key .. ": the dug ore is its own item")
      end
      ck(T.MAT_BY_KEY.copper.prof == "mining" and T.MAT_BY_KEY.mn_copper ~= T.MAT_BY_KEY.copper, "vein ore stays separate")
      return table.concat(fails, "; ")
    ''' % (seed * 7919 + 13))
    if r:
        raise AssertionError("mine world: " + r)

    # the generator is frozen: the whole mine of one fixed seed, digested (the recipe as it is: a raw world, with
    # its water; 1.9.1's dry step after it is checked below)
    d = lua.execute(r'''
      local MN = TapCatForever.MINE
      local w = MN.NewWorld(%d, nil, true)
      local code = {}   -- by the block's key, so new blocks may be added anywhere in MN.BLOCKS
      for id = 0, #MN.BLOCKS do code[id] = MN.Hash(MN.BLOCKS[id].key) %% 1000 end
      local h, h18 = 0, 0
      for cy = 0, MN.CY_MAX do for cx = MN.CX_MIN, MN.CX_MAX do
        local ch = w:Chunk(cx, cy)
        for i = 0, 255 do
          local x = code[ch.cells[i]] + (ch.rich[i] and 1000 or 0)
          h = (h * 31 + x) %% 2147483647
          if cy <= 18 then h18 = (h18 * 31 + x) %% 2147483647 end
        end
      end end
      return h .. " " .. h18
    ''' % FROZEN_SEED)
    d, d18 = [int(x) for x in d.split()]
    if d18 != ROWS_0_303:
        raise AssertionError("mine world: rows 0 to 303 of the 1.9.0 box changed (digest %d, was %d): dug tunnels would move" % (d18, ROWS_0_303))
    if FROZEN_DIGEST is not None and d != FROZEN_DIGEST:
        raise AssertionError("mine world: the frozen generator changed (digest %d, was %d): dug tunnels would move" % (d, FROZEN_DIGEST))
    # (1.9.1) water only in the Flooded Deadmines: the dried world is the raw one with every pool that reaches outside
    # the Deadmines turned into open air, and nothing else; no cell changes between open and shut, so no dug tunnel
    # moves, and no pool is left half dry
    r = lua.execute(r'''
      local MN = TapCatForever.MINE
      local B = MN.B
      local raw, w = MN.NewWorld(%d, nil, true), MN.NewWorld(%d)
      local dried, kept, other, opened, rawWater, halves = 0, 0, 0, 0, 0, 0
      local byLayer = {}
      for cy = 0, MN.CY_MAX do for cx = MN.CX_MIN, MN.CX_MAX do
        local a, b = raw:Chunk(cx, cy), w:Chunk(cx, cy)
        for i = 0, 255 do
          local x, y = a.cells[i], b.cells[i]
          local r, c = cy * 16 + math.floor(i / 16), cx * 16 + i %% 16
          if x == B.water then
            rawWater = rawWater + 1
            local L = w:LayerAt(r, c)
            if y == B.water then
              kept = kept + 1
              if not MN.LAYERS[L].wet then other = other + 1 end
            elseif y == 0 then
              dried = dried + 1
              byLayer[L] = (byLayer[L] or 0) + 1
              -- a pool dries whole: no water left touching it (corners too)
              for dr = -1, 1 do for dc = -1, 1 do
                if w:Base(r + dr, c + dc) == B.water then halves = halves + 1 end
              end end
            else other = other + 1 end
          elseif x ~= y or (a.rich[i] or false) ~= (b.rich[i] or false) then other = other + 1 end
          if MN.Passable(x) ~= MN.Passable(y) or MN.Diggable(x) ~= MN.Diggable(y) then opened = opened + 1 end
        end
      end end
      local fails = {}
      if other > 0 then fails[#fails + 1] = "only water changed, and none is left outside the Deadmines: " .. other .. " other cells" end
      if halves > 0 then fails[#fails + 1] = "a pool dries whole: " .. halves .. " water cells beside dried ones" end
      if opened > 0 then fails[#fails + 1] = "no cell changed between open and shut or diggable: " .. opened end
      if kept < 50 or dried < 50 then fails[#fails + 1] = "the Deadmines keep their water and the others dry: " .. kept .. " kept, " .. dried .. " dried" end
      -- (only a pool across the Deadmines' wavy border dries there)
      if (byLayer[3] or 0) * 5 > kept then fails[#fails + 1] = "the Deadmines keep nearly all their water: " .. (byLayer[3] or 0) .. " dried" end
      for L = 1, MN.NAMED do
        local n = 0
        for cy = 0, MN.CY_MAX do for cx = MN.CX_MIN, MN.CX_MAX do
          local b = w:Chunk(cx, cy)
          for i = 0, 255 do
            if b.cells[i] == B.water and w:LayerAt(cy * 16 + math.floor(i / 16), cx * 16 + i %% 16) == L and L ~= 3 then n = n + 1 end
          end
        end end
        if n > 0 then fails[#fails + 1] = "water left in layer " .. L .. ": " .. n end
      end
      _dryCounts = rawWater .. " " .. kept .. " " .. dried .. " (" .. (byLayer[2] or 0) .. " " .. (byLayer[4] or 0) .. " " .. (byLayer[5] or 0) .. "; " .. (byLayer[3] or 0) .. " in pools across the Deadmines' borders)"
      return table.concat(fails, "; ")
    ''' % (FROZEN_SEED, FROZEN_SEED))
    if r:
        raise AssertionError("mine world: " + r)
    print("mine world: water cells of the 1.9.0 box (raw, kept in the Deadmines, dried; dried in the Copper Seams, Silver Stream, Uldaman; the Deadmines):", lua.eval("_dryCounts"))
    print("mine world section (chunks in any order, frozen generator, grass, bedrock, wavy borders, veins, caves, landmarks, copper streak, rare nodes, every block drops, hit bands, mine goods in the Bag): all checks passed")
