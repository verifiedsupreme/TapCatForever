# 1.9.0 the Fargodeep Claim, M1 (Mine.lua): the digging rules.
#   - a click on a block next to the cat is one swing (0.40 s; a Mining-family cat 10% faster; the Strong
#     Haft down to 0.32 s); hits = ceil(H / power), the Whetstone adds 5% a rank
#   - holding keeps digging and the cat steps in: down sinks a shaft, sideways drives a tunnel, up hangs a
#     ladder in every cell; one press digs at most 12 blocks
#   - a click on a block further away walks there along the tunnels and digs; a click on an open cell walks
#   - (1.9.1, M7) ladders are the cat's own (MineClimb.lua): hanging one takes one, climbing takes one a cell, picking one up
#     gives it back; lamps cost a candle, Fill with Dirt costs a Dirt; right-click picks any of them up again with a full
#     refund; only within 2 cells; never fill the cat's own cell
#   - falls are free and do no harm; Go to camp / Back to the face are (1.9.1) instant
#   - drops land in the digging cat's own Bag; rare nodes give that cat's family its rare find, once;
#     a landmark chest gives its goods and blueprint; the first time a layer is reached pays TapCoins once
#   - stepping the cat allocates nothing while it walks or stands
#   - the Mine test boosts (goods, picks, depth, room, reset) work and the mine is reset by its boost

def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local MN = T.MINE
      local B, BLOCKS = MN.B, MN.BLOCKS
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      T.db.ui.testMode = true
      T:SetClass("MAGE")
      T.db.mine = MN.SaveDefaults(%d)
      T:MineForget()
      local m = T:Miner()
      local cl = m.claim
      local function run(sec) for _ = 1, math.floor(sec * 50 + 0.5) do m:Step(0.02) end end
      local function mats(cls) return T:ProfState(cls).mats end

      local coinsStart = T.db.coins or 0
      -- the cat starts at the camp on the surface
      ck(m.r == -1 and m.c == 0 and not m:Busy(), "the cat starts at the mine mouth")
      ck(math.abs(m:SwingTime() - 0.40) < 1e-9, "a swing takes 0.40 s: " .. m:SwingTime())
      T:SetClass("WARRIOR")
      ck(math.abs(m:SwingTime() - 0.36) < 1e-9, "a Mining-family cat swings 10%% faster")
      T:SetClass("MAGE")
      m.sv.up.haft = 3
      ck(math.abs(m:SwingTime() - 0.32) < 1e-9, "the Strong Haft takes it to 0.32 s")
      m.sv.up.haft = 0
      m.sv.up.whet = 2
      ck(math.abs(m:Power() - 1.1) < 1e-9, "the Whetstone: +5%% pick power a rank")
      m.sv.up.whet = 0

      -- one click on the grass under the cat: one swing, one hit, the Dirt into the Mage's Bag
      local d0, w0 = mats("MAGE").mn_dirt or 0, mats("WARRIOR").mn_dirt or 0
      m:Press(0, 0, "left"); m:Release()
      ck(m.swinging, "a click starts a swing")
      m:Step(0.39)
      ck(cl:Cell(0, 0) == B.grass, "the block breaks when the swing lands, not before")
      run(2)
      ck(cl:Cell(0, 0) == 0 and (mats("MAGE").mn_dirt or 0) == d0 + 1 and (mats("WARRIOR").mn_dirt or 0) == w0, "the grass gives 1 Dirt to the digging cat only")
      ck(m.r >= 0 and m:Supported(m.r, m.c), "the cat drops into the hole and stands")

      -- a block of rock 11 columns wide and 15 rows deep, away from the mouth (column +3 goes on to row 27)
      local X
      for c = 20, 480 do
        local ok = true
        for r = 0, 27 do
          for dc = 0, 10 do
            local id = cl:Cell(r, c + dc)
            if (r <= 15 or dc == 3) and (not MN.Diggable(id) or id == B.chest) then ok = false; break end
          end
          if not ok then break end
        end
        if ok then X = c; break end
      end
      ck(X ~= nil, "a block of rock to dig")
      X = X or 100
      m:Teleport(-1, X)
      -- a single click on a 2-hit block only cracks it: one click, one swing
      local function clickUntilBroken(r, c)
        local n = 0
        while MN.Diggable(cl:Cell(r, c)) and n < 50 do
          m:Press(r, c, "left"); m:Release(); run(0.5); n = n + 1
        end
        return n
      end
      local want = m:HitsAt(0, X)
      ck(clickUntilBroken(0, X) == want, "one click is one swing (" .. want .. " clicks for " .. want .. " hits)")
      run(2)
      -- hold down: a shaft, at most 12 blocks for one press
      local b0 = m.sv.stats.blocks
      local startR = m.r
      m:Press(m.r + 1, X, "left")
      run(60)
      ck(m.sv.stats.blocks - b0 == 12, "one held press digs 12 blocks: " .. (m.sv.stats.blocks - b0))
      ck(m.c == X and m.r == startR + 12, "holding down sinks a shaft: the cat at row " .. m.r)
      m:Release()
      run(5)
      ck(m.sv.stats.blocks - b0 == 12, "and stops there until the next press")
      -- holding up from row 12 of a new column: 12 blocks up to the grass, a ladder in every cell climbed
      local U = X + 3
      cl:SetDug(12, U, true)
      m:Teleport(12, U)
      ck(m:Supported(12, U) and m.r == 12, "the cat stands at the bottom of a new column")
      b0 = m.sv.stats.blocks
      local lad0 = T:MineLadders()
      m:Press(11, U, "left")
      run(60); m:Release()
      ck(T:MineLadders() == lad0 - 12, "climbing 12 cells takes 12 of the cat's ladders: " .. lad0 .. " -> " .. T:MineLadders())
      local ladders = 0
      for r = 0, 12 do if cl:Ladder(r, U) then ladders = ladders + 1 end end
      ck(m.sv.stats.blocks - b0 == 12 and cl:Cell(0, U) == 0, "holding up digs 12 blocks, up to the grass")
      ck(ladders == 12 and cl:Ladder(1, U) and cl:Ladder(12, U) and m.r == 1, "a ladder in every cell the cat climbs: " .. ladders .. " ladders, cat at row " .. m.r)
      -- holding down from the column's bottom ladder: the ladder holds the cat, so it steps into each hole
      m:Teleport(12, U)
      ck(m.r == 12 and cl:Ladder(12, U) and not m:Busy(), "the cat stands on the bottom ladder")
      b0 = m.sv.stats.blocks
      m:Press(13, U, "left")
      run(60); m:Release(); run(2)
      ck(m.sv.stats.blocks - b0 == 12 and m.c == U and m.r >= 24, "holding down from a ladder sinks a 12-block shaft: " .. (m.sv.stats.blocks - b0) .. " blocks, cat at row " .. m.r)
      -- and from a ladder in the middle of a laddered shaft
      for r = 13, 24 do cl:SetLadder(r, U, true) end
      cl:SetDug(25, U, false)
      m:Teleport(24, U)
      b0 = m.sv.stats.blocks
      m:Press(25, U, "left")
      run(10); m:Release(); run(2)
      ck(m.sv.stats.blocks - b0 >= 2 and m.r >= 25, "holding down in a laddered shaft keeps going: " .. (m.sv.stats.blocks - b0) .. " blocks, cat at row " .. m.r)
      for r = 13, 24 do cl:SetLadder(r, U, false) end
      -- sideways from the ladder: a tunnel
      m:Teleport(5, U)
      b0 = m.sv.stats.blocks
      m:Press(5, U + 1, "left")
      run(40); m:Release(); run(2)
      ck(m.sv.stats.blocks - b0 >= 7 and m.c >= X + 10 and cl:Cell(5, X + 10) == 0, "holding sideways drives a tunnel: the cat at column +" .. (m.c - X))

      -- walking: a click on an open cell walks there along the tunnels (up the ladders, out of the hole)
      m:Teleport(12, U)
      m:Press(-1, X + 6, "left"); m:Release()
      ck(m.moving, "a click on an open cell walks")
      run(20)
      ck(m.r == -1 and m.c == X + 6, "the cat climbs the ladders and walks out: " .. m.r .. "," .. (m.c - X))
      -- across the open shaft: a hole one cell wide is hopped
      m:Press(-1, X - 3, "left"); m:Release(); run(20)
      ck(m.r == -1 and m.c == X - 3, "the cat hops across a one-cell hole: " .. m.r .. "," .. (m.c - X))
      -- a click on a block further away: walk, then dig it
      local tr, tc = 0, X + 8
      m:Press(tr, tc, "left")
      run(10); m:Release(); run(3)
      ck(cl:Cell(tr, tc) == 0, "a far block: the cat walks there and digs it")

      -- placing: a ladder takes one of the cat's own, lamps cost a candle, Fill with Dirt costs a Dirt; refunds
      local P = X + 6
      cl:SetDug(9, P, true); cl:SetDug(9, P - 1, true); cl:SetDug(9, P + 1, true)
      m:Teleport(9, P)
      ck(m.r == 9 and m.c == P, "the cat stands in a small room")
      local s = T:ProfState()
      local before = {}
      for _, mt in ipairs(MN.MATS) do before[mt.key] = s.mats[mt.key] or 0 end
      local lad1 = T:MineLadders()
      ck(m:Select("ladder") and m:Press(9, P + 1, "right") and cl:Ladder(9, P + 1), "right-click places a ladder")
      local same = true
      for _, mt in ipairs(MN.MATS) do if (s.mats[mt.key] or 0) ~= before[mt.key] then same = false end end
      ck(same and T:MineLadders() == lad1 - 1, "a ladder takes one of the cat's ladders and no mine goods")
      ck(m:Press(9, P + 1, "right") and not cl:Ladder(9, P + 1) and T:MineLadders() == lad1, "right-click on it picks it up and gives it back")
      s.mats.mn_candle = 1
      m:Select("candle")
      ck(m:Press(9, P + 1, "right") and cl:Item(9, P + 1) == "c" and s.mats.mn_candle == 0, "a lamp costs a candle")
      ck(not m:Place("candle", 9, P - 1), "no candle left, no lamp")
      ck(m:Press(9, P + 1, "right") and cl:Item(9, P + 1) == nil and s.mats.mn_candle == 1, "picked up, the candle comes back")
      s.mats.mn_dirt = 3
      m:Select("fill")
      ck(not m:Place("fill", 9, P), "never fill the cat's own cell")
      ck(not m:Place("fill", 5, P + 4) and not m:Place("ladder", 10, P), "only within 2 cells, only in open cells")
      ck(m:Press(9, P - 1, "right") and cl:Cell(9, P - 1) == B.fill and s.mats.mn_dirt == 2, "Fill with Dirt uses 1 Dirt and makes the cell solid again")
      ck(m:PickUp(9, P - 1) and cl:Cell(9, P - 1) == 0 and s.mats.mn_dirt == 3, "picked up, the Dirt comes back")
      m:Place("fill", 9, P - 1)
      local bf = m.sv.stats.blocks
      m:Press(9, P - 1, "left"); m:Release(); run(2)
      ck(cl:Cell(9, P - 1) == 0 and s.mats.mn_dirt == 3, "digging a filled cell gives the Dirt back")
      ck(m.sv.stats.blocks == bf, "a filled cell dug again is not a block dug: " .. (m.sv.stats.blocks - bf))
      ck(m:Place("ladder", 9, P - 1) and m:Place("ladder", 9, P + 1) and m:Place("ladder", 9, P) and T:MineLadders() == lad1 - 3, "three ladders, three taken")
      for dc = -1, 1 do ck(m:PickUp(9, P + dc), "and picked up") end
      ck(T:MineLadders() == lad1, "all three back")

      -- falls are free: the floor gives way under the cat, it falls and keeps everything
      for r = 10, 15 do cl:SetDug(r, P, true) end
      local held = {}
      for k, v in pairs(s.mats) do held[k] = v end
      m:Teleport(9, P)
      run(3)
      local kept = true
      for k, v in pairs(held) do if s.mats[k] ~= v then kept = false end end
      ck(m.r >= 15 and kept, "a fall does no harm: the cat lands at row " .. m.r)

      -- Go to camp / Back to the face: free and (1.9.1) instant
      local fr, fc = m.r, m.c
      ck(m:GoCamp(), "Go to camp")
      run(2.02)
      ck(m.r == -1 and m.c == MN.CAMP_COL and not m.moving, "the cat is at the camp: " .. m.r .. "," .. m.c)
      ck(m:BackToFace(), "Back to the face")
      run(2.02)
      ck(m.r == fr and m.c == fc and not m.moving, "and back at the face: " .. m.r .. "," .. m.c)

      -- the first time a layer is reached: TapCoins once
      ck(MN.LayerInText(1) == "the Elwynn Topsoil" and MN.LayerInText(2) == "the Fargodeep Copper Seams" and MN.LayerInText(3) == "the Flooded Deadmines"
        and MN.LayerInText(4) == "the Silver Stream Mine" and MN.LayerInText(7) == "Blackrock Depths", "layer names read well inside a sentence")
      for _, lm in ipairs(MN.LANDMARKS) do ck(type(lm.at) == "string" and lm.at:find("^%%l+ the %%a"), lm.key .. ": where it is, inside a sentence") end
      -- (the fall above can already have reached the Copper Seams where its border waves up: the coins
      -- are counted from the start of the test, so they must have come exactly once either way)
      local c0 = coinsStart
      local tops = cl.world.tops
      local r2 = tops[2][X - 6] + 3
      X = X - 6
      for r = r2 - 1, r2 do cl:SetDug(r, X, true) end
      m:Teleport(r2, X)
      ck(m.sv.reached[2] and T.db.coins == c0 + MN.LAYER_COINS[2], "the Copper Seams the first time: +2,000 TapCoins")
      m:Teleport(-1, 0); m:Teleport(r2, X)
      ck(T.db.coins == c0 + MN.LAYER_COINS[2], "only once")

      -- a rare node: the digging cat's family rare find, and the node never comes back
      local nr, nc, nid
      for cy = 7, MN.CY_MAX do for cx = MN.CX_MIN, MN.CX_MAX do
        if not nr then
          for r = cy * 16, cy * 16 + 15 do for c = cx * 16, cx * 16 + 15 do
            local id = cl:Cell(r, c)
            if not nr and BLOCKS[id] and BLOCKS[id].kind == "rare" and (MN.Diggable(cl:Cell(r - 1, c)) or cl:Cell(r - 1, c) == 0) then nr, nc, nid = r, c, id end
          end end
        end
      end end
      ck(nr ~= nil, "a rare node somewhere")
      if nr then
        local node = BLOCKS[nid]
        local want
        for _, x in ipairs(T.RARE_FINDS.cloth) do if x.spot == node.spot then want = x.key end end
        local n0 = mats("MAGE")[want] or 0
        cl:SetDug(nr - 1, nc, true)
        m.sv.up.pick = #MN.PICKS
        m:Teleport(nr - 1, nc)
        local tries = 0
        while cl:Cell(nr, nc) == nid and tries < 100 do m:Press(nr, nc, "left"); m:Release(); run(0.5); tries = tries + 1 end
        run(2)
        m.sv.up.pick = 1
        ck((mats("MAGE")[want] or 0) == n0 + 1 and m.sv.stats.rare == 1, "a Mage digs a " .. node.name .. ": its cloth family's " .. tostring(want))
        ck(cl:Cell(nr, nc) == 0 and MN.Diggable(cl.world:Base(nr, nc)), "the node is gone for good (dug cells stay dug)")
      end

      -- the kobold burrow's chest
      cl:SetLadder(6, 8, true)
      m:Teleport(6, 8)
      local c1 = mats("MAGE").mn_candle or 0
      local said
      local print0 = T.Print
      T.Print = function(_, msg) said = msg end
      m:Press(6, 9, "left"); m:Release(); run(1)
      T.Print = print0
      ck(said == "Your cat opens the old chest in the kobold burrow.", "the chest's line reads well: " .. tostring(said))
      ck((mats("MAGE").mn_candle or 0) == c1 + 10 and m.sv.bp.kobold_statue and m.sv.stats.chests == 1, "the kobold burrow's chest: 10 Kobold Candles and a blueprint")
      ck(cl:Cell(6, 9) == 0, "an opened chest is gone")

      -- the path search. claim:Way is Passable and Ladder in one look (open cells, ladders, a filled cell,
      -- water, the edges of the mine)
      cl:SetItem(9, P - 1, "d"); cl:SetLadder(9, P, true)
      local agree, wrong = true, ""
      local function cmp(r0, r1, c0, c1)
        for r = r0, r1 do for c = c0, c1 do
          local want = m:Passable(r, c) and (cl:Ladder(r, c) and 2 or 1) or 0
          if cl:Way(r, c) ~= want then agree = false; wrong = r .. "," .. c end
        end end
      end
      cmp(-3, 30, X - 12, X + 22); cmp(76, 86, 54, 76); cmp(-2, 3, MN.COL_MAX - 2, MN.COL_MAX + 2)
      cmp(MN.ROW_MAX - 1, MN.ROW_MAX + 2, MN.COL_MIN - 2, MN.COL_MIN + 2)
      ck(agree, "claim:Way agrees with Passable and Ladder: " .. wrong)
      cl:SetItem(9, P - 1, nil); cl:SetLadder(9, P, false)
      -- a block deep in the rock: turned down at once, without a search
      local looks = 0
      cl.Way = function(self, r, c) looks = looks + 1; return MN.Claim.Way(self, r, c) end
      local deepR, deepC
      for r = 20, 50 do for c = X, X + 60 do
        if not deepR and MN.Diggable(cl:Cell(r, c)) and not (m:Passable(r - 1, c) or m:Passable(r + 1, c) or m:Passable(r, c - 1) or m:Passable(r, c + 1)) then deepR, deepC = r, c end
      end end
      m:Teleport(-1, 0)
      ck(m:Search(m.r, m.c, deepR, deepC, "dig") == nil and looks == 0, "a block with nowhere to stand beside it is turned down without a search: " .. looks)
      run(3); m:PopEvents()
      m:Press(deepR, deepC, "left"); m:Release()
      local ev, n = m:PopEvents()
      ck(n >= 1 and ev[n].kind == "nopath" and not m:Busy(), "a click on it: nopath, and the cat stays")
      -- a big laddered network and a cell it can't reach: the search stops at its cap, and its tables
      -- never keep more than one search's cells
      for r = 40, 100 do for c = -150, 150, 10 do cl:SetDug(r, c, true); cl:SetLadder(r, c, true) end end
      for r = 41, 100, 3 do for c = -150, 150 do cl:SetDug(r, c, true) end end
      cl:SetDug(102, 300, true); cl:SetDug(102, 301, true)
      m:Teleport(41, 0)
      looks = 0
      ck(m:Search(41, 0, 102, 300, "at", false) == nil, "an open cell the cat can't reach: no path")
      ck(looks <= MN.N.PATH_MAX * 4, "the search looks at a bounded number of cells: " .. looks)
      collectgarbage("collect")
      local kb0 = collectgarbage("count")
      for i = 1, 20 do
        local r, c = 41 + 3 * (i %% 20), -150 + 15 * i
        m:Search(r, c, 102, 300 - i %% 2, "at", true)
      end
      collectgarbage("collect")
      local grew = collectgarbage("count") - kb0
      ck(grew < 256, "20 searches from different places keep no memory: " .. math.floor(grew) .. " KB")
      cl.Way = nil

      -- stepping allocates nothing while the cat walks or stands
      m:Teleport(-1, 0)
      m:Press(-1, -60, "left"); m:Release()
      collectgarbage("collect"); collectgarbage("stop")
      local kb = collectgarbage("count")
      for _ = 1, 600 do m:Step(1 / 60); m:CatPos() end
      local used = collectgarbage("count") - kb
      collectgarbage("restart")
      ck(used < 2, "no garbage a frame while walking: " .. used .. " KB")

      -- the events for the screen come from a pool
      local ev, n = m:PopEvents()
      local ev2 = m:PopEvents()
      ck(ev == ev2, "the event list is reused")

      -- the test boosts
      ck(T:TestBoost("minegoods") and (T:ProfState().mats.mn_diamond or 0) >= 500, "boost: mine goods")
      -- mine goods are priced in seconds of income later: no flat-price selling, no stack trim
      local sm = T:ProfState().mats
      local dia, dirt = sm.mn_diamond, sm.mn_dirt
      ck(T:SellMatStack("mn_diamond") == 0 and T:SellMat("mn_dirt", 10) == 0 and sm.mn_diamond == dia and sm.mn_dirt == dirt, "mine goods don't sell at a flat price")
      ck(T.MAT_BY_KEY.mn_diamond.value == 0, "no flat price on them")
      local cap = T:MatStackCap()
      if cap < math.huge then
        sm.mn_dirt = cap + 50
        T:MatBagTrim()
        ck(sm.mn_dirt == cap + 50, "the stack trim leaves mine goods alone")
        sm.mn_dirt = dirt
      end
      ck(T:TestBoost("minepicks") and m.sv.up.pick == #MN.PICKS and m.sv.up.whet == MN.N.WHET_MAX and m.sv.up.lamp == 3, "boost: every pick and upgrade")
      T:MineState().up.pick = 1
      ck(T:TestBoost("minepicknext") and T:MineState().up.pick == 2 and T:MineState().up.whet == 0, "boost: next pick")
      m = T:Miner()
      m:Teleport(-1, 0)
      local layers = {}
      for i = 1, #MN.LAYERS + 2 do
        T:TestBoost("minedeeper")
        m = T:Miner()
        layers[#layers + 1] = m.r >= 0 and m.claim:LayerAt(m.r, m.c) or 0
      end
      ck(table.concat(layers, ",") == "1,2,3,4,5,6,7,8,9,10,11", "boost: next layer down, (v2, step 5) on into the Deeps: " .. table.concat(layers, ","))
      m:Teleport(40, 0)
      ck(T:TestBoost("mineroom") and m.claim:Cell(40, 5) == 0, "boost: a room around the cat")
      local seedBefore = T.db.mine.seed
      ck(T:TestBoost("minereset") and T.db.mine.seed == seedBefore and next(T.db.mine.dug) == nil and T:Miner().r == -1, "boost: reset the mine (same world, nothing dug)")
      T.db.ui.testMode = nil
      ck(not T:TestBoost("minegoods"), "boosts only in test mode")
      return table.concat(fails, "; ")
    ''' % (seed * 104729 + 7))
    if r:
        raise AssertionError("mine digging: " + r)
    print("mine digging section (one click one swing, swing times, Whetstone, hold 12 down/up/sideways, ladders on the way up, walking by path, far blocks, the cat's own ladders, lamps and Fill with Dirt with refunds, falls, Go to camp and back in 2 s, layer TapCoins once, rare node once, burrow chest, no garbage, test boosts): all checks passed")
