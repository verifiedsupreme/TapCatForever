# 1.9.0 the endless mine, step 2 (notes/1.9.0/mine_v2_proposal.md section 2.2): keys for a mine with no edge.
#   - the keys: chunk cy * 131072 + (cx + 65536), cell r * 2097152 + (c + 1048576), exact and one to one out
#     to a million columns each way and millions of rows; the path search keys cells relative to where it
#     starts ((dr + 16384) * 32768 + (dc + 16384)) and keeps its 12,000-cell cap; the screen's seen cells use
#     the cell key
#   - no column or row bound is left but the sky: the save keeps a cat (and its face, its deepest row and the
#     block it was working on) far out, the claim digs and walks there, the camera follows it
#   - the chunk string: the dug cells, then the ladders as a mask over them ("|"), or as cells of their own
#     when that is shorter ("!"); it reads back exactly
#   - a save made by this branch before the endless keys (save format 1, tools/tests/fixtures/mine_v1_save.lua,
#     made by that code) loads: every cell, ladder and lamp as that code read it; and it stays so after a write
#     and another reload
#   - a guard: a save the size of 1,000 active hours (about 2 MB) loads and writes in time
import os, time, random

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")

SER = r'''
function _ser(v)
  local t = type(v)
  if t == "string" then return string.format("%q", v) end
  if t == "number" or t == "boolean" then return tostring(v) end
  if t ~= "table" then return "nil" end
  local parts = {}
  for k, x in pairs(v) do
    local tk = type(k)
    if (tk == "string" or tk == "number") and type(x) ~= "function" then parts[#parts + 1] = "[" .. _ser(k) .. "]=" .. _ser(x) end
  end
  return "{" .. table.concat(parts, ",") .. "}"
end
function _dbString() setmetatable(TapCatForeverDB, nil); return _ser(TapCatForeverDB) end
'''


# far out, past 600,000 columns, the test's world is stone: a stand-in for the layers generator 2 will make
# there (generator version 1 makes bedrock outside the 1.9.0 world)
FAR_STONE = r'''
local MN = TapCatForever.MINE
local gen = MN.GenChunk
MN.GenChunk = function(seed, cx, cy, g)
  local ch = gen(seed, cx, cy, g)
  if cx * 16 >= 600000 then for i = 0, 255 do ch.cells[i] = MN.B.stone end end
  return ch
end
'''


def boot(load_addon, db, pre=None):
    lua = load_addon(login=False)
    if pre:
        lua.execute(pre)
    lua.execute(SER)
    lua.execute("TapCatForeverDB = loadstring(%r)()" % ("return " + db))
    lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    return lua


def check(seed, load_addon):
    lua = load_addon()
    lua.execute(SER)
    lua.execute(FAR_STONE)
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local MN, U = T.MINE, T.UI.MINE
      local B = MN.B
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      T.db.ui.testMode = true
      T:SetClass("WARRIOR")

      -- 1. the keys, out to their ends
      for _, cx in ipairs({ -65536, -65535, -33, -32, -1, 0, 31, 32, 65535 }) do
        for _, cy in ipairs({ 0, 1, 19, 20, 262143 }) do
          local k = MN.ChunkKey(cx, cy)
          local x2, y2 = MN.KeyChunk(k)
          ck(x2 == cx and y2 == cy and k == math.floor(k), "chunk key " .. cx .. "," .. cy)
          ck(MN.ChunkKey(cx + 1, cy) ~= k and (cx == 65535 or MN.ChunkKey(cx + 1, cy) == k + 1), "next chunk east")
        end
      end
      for _, c in ipairs({ MN.KEY_COL_MIN, MN.KEY_COL_MIN + 1, -513, -512, 0, 511, 512, 900000, MN.KEY_COL_MAX }) do
        for _, r in ipairs({ 0, 1, 305, 306, 99999, MN.KEY_ROW_MAX }) do
          local k = MN.CellKey(r, c)
          local r2, c2 = MN.KeyCell(k)
          ck(r2 == r and c2 == c and k == math.floor(k) and k + 1 ~= k, "cell key " .. r .. "," .. c)
          ck(U.SeenKey(r, c) == k, "the screen's seen key is the cell key")
        end
      end
      ck(MN.CellKey(0, MN.KEY_COL_MAX) + 1 == MN.CellKey(1, MN.KEY_COL_MIN), "rows follow on without overlap")
      ck(MN.KEY_COL_MAX - MN.KEY_COL_MIN + 1 == 2097152 and MN.KEY_ROW_MAX * 2097152 + 2097151 < 2 ^ 53, "every key is exact in a double")
      ck(MN.PathKey(5, 7, 5, 7) == 16384 * 32768 + 16384 and MN.PathKey(6, 7, 5, 7) == MN.PathKey(5, 7, 5, 7) + 32768
        and MN.PathKey(900005, -700000, 900000, -700010) == MN.PathKey(5, 10, 0, 0), "the path search's keys are relative to its start")

      -- 2. the chunk string
      local function same(a, b) for i = 0, 255 do if (a[i] or false) ~= (b[i] or false) then return false end end return true end
      local bar, bang = 0, 0
      for trial = 1, 300 do
        local dug, lad = {}, {}
        local kind = trial % 5
        for i = 0, 255 do
          if kind == 0 then dug[i] = true
          elseif kind == 1 then dug[i] = (i % 16 == 7) or (math.floor(i / 16) == 3) or nil
          else dug[i] = math.random() < (kind * 0.2) or nil end
          if kind == 0 then lad[i] = (i % 16 == trial % 16) or nil   -- a ladder down a dug-out chunk
          elseif dug[i] and math.random() < (trial % 3 == 0 and 0.9 or 0.15) then lad[i] = true end
        end
        if trial % 7 == 0 then lad[5] = true; dug[5] = nil end   -- a ladder off the written cells is not kept
        local s = MN.EncodeChunk(dug, lad)
        if s:find("|", 1, true) then bar = bar + 1 elseif s:find("!", 1, true) then bang = bang + 1 end
        local d2, l2 = MN.DecodeChunk(s, {}, {})
        local want = {}
        for i = 0, 255 do want[i] = (dug[i] and lad[i]) or nil end
        local any = false
        for i = 0, 255 do if dug[i] then any = true end end
        ck((not any and s == "") or (same(d2, dug) and same(l2, want)), "chunk string round trip " .. trial .. ": " .. s)
        ck(not s:find("[^%w%+/%*~=|!]"), "only the save's letters: " .. s)
      end
      ck(bar > 50 and bang > 10, "both ladder forms are used: " .. bar .. " / " .. bang)
      local lad1 = {}
      for i = 0, 255 do if i % 16 == 3 then lad1[i] = true end end
      local all = {}
      for i = 0, 255 do all[i] = true end
      ck(MN.EncodeChunk(all, lad1) == "*!~DAP", "a dug-out chunk with one ladder down it: " .. MN.EncodeChunk(all, lad1))
      ck(MN.EncodeChunk(all, {}) == "*" and MN.EncodeChunk({}, lad1) == "", "a dug-out chunk is one letter; nothing dug writes nothing")

      -- 3. far out: the save keeps the cat where it is; the claim digs, saves and walks there
      T.db.mine = MN.SaveDefaults(SEEDVAL)
      T:MineForget()
      local m = T:Miner()
      local cl = m.claim
      local FR, FC = 120000, 900000
      ck(cl:Cell(FR - 2, FC) == B.stone and cl:LayerAt(FR, 0) == MN.LayerOfRow(FR) or cl:LayerAt(FR, 0) == MN.LayerOfRow(FR) + 1 or cl:LayerAt(FR, 0) == MN.LayerOfRow(FR) - 1,
        "the test's far stone, and (v2, step 5) the Deeps under the 1.9.0 world")
      for c = FC - 18, FC + 18 do cl:SetDug(FR, c, true) end
      cl:SetDug(FR - 1, FC + 3, true); cl:SetLadder(FR - 1, FC + 3, true); cl:SetLadder(FR, FC + 3, true)
      cl:SetItem(FR, FC - 2, "n")
      m:Teleport(FR, FC)
      ck(m.r == FR and m.c == FC and cl:Dug(FR, FC + 18) and not cl:Dug(FR, FC + 19), "a tunnel 900,000 columns out, row 120,000")
      ck(T.db.mine.dug[MN.ChunkKey(math.floor(FC / 16), math.floor(FR / 16))] ~= nil, "saved under its own chunk key")
      ck(cl:Ladder(FR, FC + 3) and cl:Ladder(FR - 1, FC + 3) and cl:Item(FR, FC - 2) == "n", "its ladder and lamp")
      -- walk there through the tunnel (a path search far from the start of the keys)
      m:Press(FR, FC + 17, "left"); m:Release()
      for _ = 1, 600 do if not m:Busy() then break end; m:Step(0.05) end
      ck(m.r == FR and m.c == FC + 17, "the cat walks the far tunnel: " .. m.r .. "," .. m.c)
      -- and digs there (a block just past the tunnel's end)
      m:Press(FR, FC + 19, "left"); m:Release()
      for _ = 1, 200 do if not m:Busy() then break end; m:Step(0.05) end
      ck(m:DamageAt(FR, FC + 19) >= 1 or cl:Dug(FR, FC + 19), "and swings at the rock there")
      m.sv.face = { FR, FC + 17 }
      m.sv.wear = { FR, FC + 19, 1 }
      -- the camera follows (only the sky bounds it)
      local tr, tc = U.CamTarget({ lookR = 0, lookC = 0 }, FR, FC)
      ck(tr == FR - 4 and math.abs(tc - (FC - (U.COLS - 1) / 2)) < 1e-9, "the camera is not clamped: " .. tr .. "," .. tc)
      local sr = U.CamTarget({ lookR = 0, lookC = 0 }, -1, 0)
      ck(sr == U.CAM_MIN, "the sky still bounds it: " .. sr)
      -- the surface goes on past the 1.9.0 world's edge; the sky is never a place to stand
      ck(cl:Way(-1, 600000) == 1 and cl:Way(-2, 0) == 0 and cl:Cell(-5, 900000) == 0, "the surface and the sky")
      -- a long walk sideways never holds every chunk it passed, nor every cell it lit
      local w = MN.NewWorld(SEEDVAL)
      local b0, r0 = w:Base(40, 7)
      for cx = 40, 4040 do w:Base(5, cx * 16) end
      local b1, r1 = w:Base(40, 7)
      ck(w.n <= MN.WORLD_CACHE_MAX and MN.WORLD_CACHE_MAX == 512 and b1 == b0 and r1 == r0,
        "the world's chunk cache starts again past 512 and a chunk comes back the same: " .. w.n)
      local oldMax, oldLr = U.SEEN_MAX, U.lr
      U.SEEN_MAX, U.lr = 1000, U.lr or 3
      U.seen, U.nSeen = {}, 0
      for c = 1, 5000 do U.FogAt(m, 0, 600000 + c, 0, 0) end
      local n = 0
      for _ in pairs(U.seen) do n = n + 1 end
      ck(n <= 1000 and U.nSeen == n and U.seen[U.SeenKey(0, 605000)], "the seen cells start again past their cap: " .. n)
      U.SEEN_MAX, U.lr = oldMax, oldLr
      U.seen, U.nSeen = {}, 0
      -- a search that would run past its keys' span gives up at the cap (12,000 cells) and never wraps:
      -- the cat 20,000 columns along the surface from where it is
      m:Teleport(-1, 0)
      m:Press(-1, 20000, "left"); m:Release()
      for _ = 1, 4000 do if not m:Busy() then break end; m:Step(0.05) end
      ck(m.c > 0 and m.c < 16384 and m.r == -1, "a search stays inside its span: " .. m.c)
      -- (v2, step 4) past the 1.9.0 world's edge the layers go on, so the test boosts that go down do it where the
      -- cat is (before generator 2 they started from the box's nearest column)
      m:Teleport(-1, 600)
      T:TestBoost("minedeeper")
      ck(not MN.InBox(m.r, m.c) and math.abs(m.c - 600) <= 60 and m:Passable(m.r, m.c) and m.claim:LayerAt(m.r, m.c) == 1, "next layer down past the edge: " .. m.r .. "," .. m.c)
      m:Teleport(-1, -700)
      T:TestBoost("minebottom")
      ck(not MN.InBox(m.r, m.c) and math.abs(m.c + 700) <= 60 and m:Passable(m.r, m.c) and m.claim:LayerAt(m.r, m.c) == 7, "down to Blackrock Depths past the edge: " .. m.r .. "," .. m.c)
      m:Teleport(FR, FC + 17)
      _G._far = { FR, FC }
      return table.concat(fails, "; ")
    '''.replace("SEEDVAL", str(seed * 13 + 1)))
    assert r == "", "mine keys: " + r

    # 4. a reload keeps the far tunnel, the cat, its face and the block it was working on
    db = lua.eval("_dbString()")
    FR, FC = lua.eval("_far[1]"), lua.eval("_far[2]")
    B = boot(load_addon, db, FAR_STONE)
    r2 = B.execute(r'''
      local T = TapCatForever
      local MN = T.MINE
      local FR, FC = %d, %d
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local m = T:Miner()
      local cl = m.claim
      local sv = T.db.mine
      ck(sv.v == 2 and sv.pos[1] == FR and sv.pos[2] == FC + 17 and sv.face[2] == FC + 17 and sv.stats.deepest == FR, "the save keeps the far place")
      ck(sv.wear and sv.wear[2] == FC + 19 and m:DamageAt(FR, FC + 19) == 1, "and the block it was working on")
      ck(cl:Dug(FR, FC - 18) and cl:Dug(FR, FC + 18) and cl:Ladder(FR - 1, FC + 3) and cl:Item(FR, FC - 2) == "n", "the far tunnel, ladder and lamp")
      return table.concat(fails, "; ")
    ''' % (FR, FC))
    assert r2 == "", "mine keys (reload): " + r2

    # 5. a save made by this branch before the endless keys loads (format 1, made by that code), and stays so
    fx = open(os.path.join(ROOT, "tools", "tests", "fixtures", "mine_v1_save.lua"), encoding="utf-8").read()
    C = load_addon(login=False)
    C.execute(SER)
    C.execute("_fx = assert(loadstring(%r))()" % fx)
    C.execute("TapCatForeverDB = { mine = _fx.mine }")
    C.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    conv = r'''
      local T = TapCatForever
      local MN = T.MINE
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local cl = T:MineClaim()
      local sv = T.db.mine
      ck(sv.v == 2 and sv.lad == nil and sv.seed == 90210 and sv.up.pick == 4, "format 2, the ladders inside the chunk strings, the same seed and pick")
      for ck_ in pairs(sv.dug) do local cx, cy = MN.KeyChunk(ck_); ck(cy >= 0 and cy <= 19 and cx >= -32 and cx <= 31, "a new chunk key: " .. ck_) end
      local n, bad = 0, 0
      for row in _fx.expect:gmatch("[^;]+") do
        local r, c, id, lad, item = row:match("^(%-?%d+),(%-?%d+),(%d+),(%d),(.)$")
        r, c, id = tonumber(r), tonumber(c), tonumber(id)
        n = n + 1
        local got = cl:Cell(r, c)
        local gl = cl:Ladder(r, c) and "1" or "0"
        local gi = cl:Item(r, c) or "-"
        if got ~= id or gl ~= lad or gi ~= item then
          bad = bad + 1
          if bad < 5 then ck(false, string.format("cell %d,%d: %s/%s/%s, was %s/%s/%s", r, c, tostring(got), gl, gi, id, lad, item)) end
        end
      end
      ck(n > 500 and bad == 0, "every cell as the old code read it: " .. n .. " cells, " .. bad .. " differ")
      ck(cl:Ladder(_fx.cave[1], _fx.cave[2]), "the ladder in a cave of a chunk nothing was dug in")
      local m = T:Miner()
      ck(m.r == 53 and m.c == 6 and sv.face[1] == 53 and sv.face[2] == 5, "the cat and its face")
      return table.concat(fails, "; ")
    '''
    r3 = C.execute(conv)
    assert r3 == "", "mine keys (format 1 save): " + r3
    # written again (a dig) and loaded once more: the same
    C.execute("local cl = TapCatForever:MineClaim(); cl:SetDug(1, 5, true); cl:SetDug(1, 5, false)")
    db2 = C.eval("_dbString()")
    D = boot(load_addon, db2)
    D.execute("_fx = assert(loadstring(%r))()" % fx)
    r4 = D.execute(conv)
    assert r4 == "", "mine keys (format 1 save, written and loaded again): " + r4
    # a save with its v missing or junk is told by its keys: format 2 keeps its digging, format 1 converts
    r4b = D.execute(r'''
      local T = TapCatForever
      local MN = T.MINE
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local function count(t) local n = 0; for _ in pairs(t) do n = n + 1 end; return n end
      for _, v in ipairs({ "nil", "junk", "2", "inf" }) do
        local sv = { seed = 77, dug = { [MN.ChunkKey(0, 1)] = "*", [MN.ChunkKey(1, 0)] = "*", [MN.ChunkKey(-30, 0)] = "*" },
          items = { [MN.CellKey(20, 3)] = "n" } }
        if v == "junk" then sv.v = {} elseif v == "2" then sv.v = "2" elseif v == "inf" then sv.v = math.huge end
        sv = MN.SaveRepair(sv)
        ck(sv.v == 2 and count(sv.dug) == 3 and sv.dug[MN.ChunkKey(1, 0)] == "*" and sv.items[MN.CellKey(20, 3)] == "n",
          "a format 2 save with v " .. v .. " keeps its chunks and lamp: " .. count(sv.dug))
      end
      local lamps = { seed = 77, items = { [5 * 1024 + 3 + 512] = "n" } }
      lamps = MN.SaveRepair(lamps)
      ck(lamps.items[MN.CellKey(5, 3)] == "n", "a format 1 save with only a lamp and no v converts")
      local v1 = assert(loadstring(%r))().mine
      v1.v = nil
      v1 = MN.SaveRepair(v1)
      local n = count(v1.dug)
      for ck_ in pairs(v1.dug) do local cx, cy = MN.KeyChunk(ck_); ck(cy >= 0 and cy <= 19 and cx >= -32 and cx <= 31, "converted: " .. ck_) end
      ck(n > 0 and v1.lad == nil, "the format 1 fixture with no v still converts: " .. n)
      local v1b = assert(loadstring(%r))().mine
      v1b.v, v1b.lad = nil, nil
      ck(MN.SaveLooksV1(v1b), "format 1 keys with no ladders are told by the chunk keys")
      return table.concat(fails, "; ")
    ''' % (fx, fx))
    assert r4b == "", "mine keys (a save with no version): " + r4b

    # 6. the guard: a save the size of 1,000 active hours loads and writes in time. About 21 new chunks an
    # active hour (the bot): 21,000 chunks; the guard takes 30,000, each dug in part with ladders (the
    # biggest form), out to the sides and down: about 2 MB
    E = load_addon()
    E.execute(SER)
    E.execute("math.randomseed(%d)" % (seed + 99))
    size = E.execute(r'''
      local T = TapCatForever
      local MN = T.MINE
      local sv = MN.SaveDefaults(4242)
      local dug, lad = {}, {}
      local n = 0
      for cy = 0, 199 do
        for cx = -75, 74 do
          n = n + 1
          for i = 0, 255 do dug[i], lad[i] = nil, nil end
          -- two winding tunnels and a shaft, about half the chunk, ladders down the shaft
          for _ = 1, 2 do
          local r, c = math.random(0, 15), 0
          for _ = 1, 60 do
            dug[r * 16 + c] = true
            local x = math.random()
            if x < 0.6 then c = math.min(15, c + 1) elseif x < 0.8 then r = math.min(15, r + 1) else r = math.max(0, r - 1) end
          end
          end
          local sc = math.random(0, 15)
          for rr = 0, 15 do dug[rr * 16 + sc] = true; if cx % 2 == 0 then lad[rr * 16 + sc] = true end end
          sv.dug[MN.ChunkKey(cx * 3, cy)] = MN.EncodeChunk(dug, lad)
          if n % 7 == 0 then sv.items[MN.CellKey(cy * 16 + 5, cx * 48 + 5)] = "n" end
        end
      end
      sv.pos = { 100, 500 }
      T.db.mine = sv
      T:MineForget()
      return MN.SaveSize(sv), n
    ''')
    nbytes, nchunks = size
    assert nchunks == 30000 and 1.8e6 < nbytes < 5e6, "a 1,000-hour save: %d chunks, %d bytes" % (nchunks, nbytes)
    # written the way WoW writes it, then read back
    # (1.9.1) every time here is this process's CPU time (time.process_time), not the wall clock: with other test runs on
    # the machine the wall clock counted their work too, and the limits below failed under load
    t0 = time.process_time()
    db3 = E.eval("_dbString()")
    t_write = time.process_time() - t0
    t0 = time.process_time()
    F = boot(load_addon, db3)
    t_load = time.process_time() - t0
    # (v2, step 5) every chunk read is a made chunk now (the Deeps under row 405, where it was free bedrock): the time to
    # make the same chunks in a world of its own is counted out, so this measures the save's caches. (1.9.1) Both are
    # timed a row of chunks at a time, one after the other, in the same Lua call: timed a few seconds apart, as before,
    # they ran under different load (other test runs on the machine), and their difference, a second or two out of six
    # or more each, swung by more than the limit. What is checked is that share: the save's own work against the
    # world's (about 0.3 with or without load), so a slowdown in the save's repair, the decoder or the caches fails here.
    r5 = F.execute(r'''
      local T = TapCatForever
      local MN = T.MINE
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local cl = T:MineClaim()
      local m = T:Miner()
      local n = 0
      for _ in pairs(T.db.mine.dug) do n = n + 1 end
      ck(n == 30000, "every chunk survives the load: " .. n)
      -- a session's reading and digging over the whole save: every chunk read, 2,000 written
      local w = MN.NewWorld(T.db.mine.seed)
      local clock = os.clock
      collectgarbage("collect")
      local tGen, tRead = 0, 0
      for cy = 0, 199 do
        local t0 = clock()
        for cx = -75, 74 do w:Base(cy * 16 + 8, cx * 48 + 8) end
        local t1 = clock()
        for cx = -75, 74 do cl:Cell(cy * 16 + 8, cx * 48 + 8) end
        local t2 = clock()
        tGen, tRead = tGen + (t1 - t0), tRead + (t2 - t1)
      end
      local t0 = clock()
      local k = 0
      for cy = 0, 199, 7 do for cx = -75, 74, 1 do
        k = k + 1
        if k <= 2000 then cl:SetDug(cy * 16 + 1, cx * 48 + 1, true) end
      end end
      local tWrite = clock() - t0
      _PLAY = { gen = tGen, play = math.max(0, tRead - tGen) + tWrite }
      return table.concat(fails, "; ")
    ''')
    assert r5 == "", "mine keys (1,000-hour save): " + r5
    # (final review) the Map of the 1,000-hour save: at most UM.MAP_TOTAL rectangles, and textures made for no more
    t0 = time.process_time()
    r6 = F.execute(r'''
      local T = TapCatForever
      local U = T.UI.MINE
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      T:ToggleWindow()
      ck(U.Open(), "the mine opens")
      U.OpenMap()
      local mp = U.v.map
      local made = 0
      for _, pc in pairs(mp.pieces) do made = made + #pc.tex end
      for i = 1, mp.nPool do made = made + #mp.piecePool[i].tex end
      ck(mp.nRuns > 0 and mp.nRuns <= U.MAP_TOTAL and made <= U.MAP_TOTAL, string.format("the Map: %d rectangles, %d textures, grain %d", mp.nRuns, made, mp.grain))
      U.CloseMap()
      _MAPSAY = string.format("%d rectangles at grain %d", mp.nRuns, mp.grain)
      return table.concat(fails, "; ")
    ''')
    t_map = time.process_time() - t0
    assert r6 == "", "mine keys (the 1,000-hour save's Map): " + r6
    assert t_map < 10, "the 1,000-hour save's Map opens in %.1f s" % t_map
    t_gen, t_play = F.eval("_PLAY.gen"), F.eval("_PLAY.play")
    # (write and load measured about 0.1 and 0.3 s: the limits are a few times that; the load is counted over an empty
    # save's boot in the same run. Read and dig: at most the world's own time for the same chunks, about 3 times the share
    # measured.)
    t0 = time.process_time()
    boot(load_addon, E.eval("(function() local d = TapCatForeverDB; local keep = d.mine; d.mine = nil; local s = _dbString(); d.mine = keep; return s end)()"))
    t_base = time.process_time() - t0
    assert t_write < 1 and t_load - t_base < 1.5 and t_play < t_gen, "a 1,000-hour save in time: write %.1f s, load %.1f s (an empty save %.1f s), read and dig %.1f s (making the same chunks %.1f s)" % (t_write, t_load, t_base, t_play, t_gen)
    print("mine keys section (chunk and cell keys to their ends, relative path keys, seen keys, a far tunnel dug, walked, saved and reloaded, "
          "the camera and the sky, the chunk string both ladder forms, a format 1 save converted and reloaded, a 1,000-hour save of %.1f MB: "
          "write %.1f s, load %.1f s, read and dig %.1f s (%.2f of making the same chunks); its Map %s in %.1f s): all checks passed" % (nbytes / 1e6, t_write, t_load, t_play, t_play / max(t_gen, 1e-9), F.eval("_MAPSAY"), t_map))
