# 1.9.0 the Fargodeep Claim, M1 (MineSave.lua): one mine per account that stays dug.
#   - the cell encoding writes and reads back any set of cells (all, column runs, row runs, bitmask)
#   - only what changed is saved; a fully dug mine (with ladders, lamps and filled cells) stays under
#     100 KB; a whole 1.9.0 run dug like a player (winding tunnels with ladders in about half the chunks)
#     about 60 KB, and every chunk dug in part like that under 160 KB (M5 review: partly dug chunks are the
#     biggest form)
#   - a reload keeps every dug cell, ladder, lamp, the cat's place, the upgrades and (1.9.1, M7) each cat's ladders, and never rerolls a
#     block: the same cell gives the same drops before and after
#   - a save from before the mine (no db.mine) logs in fine and gets no mine until it is used; a broken
#     db.mine is repaired without losing its seed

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

def boot(load_addon, db):
    lua = load_addon(login=False)
    lua.execute(SER)
    lua.execute("TapCatForeverDB = loadstring(%r)()" % ("return " + db))
    lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    return lua

def check(seed, load_addon):
    lua = load_addon()
    lua.execute(SER)
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local MN = T.MINE
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      -- 1. the encoding round trip
      local rng = MN.NewRNG(%d)
      local bad = 0
      local forms = {}
      for n = 1, 400 do
        local bits = {}
        local kind = n %% 5
        for i = 0, 255 do
          local r, c = math.floor(i / 16), i %% 16
          if kind == 0 then bits[i] = rng:Next() < 0.5 or nil
          elseif kind == 1 then bits[i] = (c == 3 or c == 11) and r >= 2 or nil
          elseif kind == 2 then bits[i] = (r == 7 and c >= 1) or nil
          elseif kind == 3 then bits[i] = rng:Next() < 0.03 or nil
          else bits[i] = rng:Next() < 0.97 or nil end
        end
        if n == 5 then for i = 0, 255 do bits[i] = true end end
        local s = MN.EncodeCells(bits)
        forms[s:sub(1, 1)] = true
        local back = MN.DecodeCells(s, {})
        for i = 0, 255 do if (bits[i] or false) ~= (back[i] or false) then bad = bad + 1; break end end
        if #s > 43 then bad = bad + 1 end
      end
      ck(bad == 0, "the cell encoding reads back every pattern, never longer than 43 letters: " .. bad)
      ck(forms["*"] and forms["~"] and forms["="], "all three short forms are used")
      ck(MN.EncodeCells({}) == "" and next(MN.DecodeCells("", {})) == nil, "nothing set, nothing written")

      -- 2. the size: normal play, then the whole mine dug
      T.db.mine = MN.SaveDefaults(%d)
      T:MineForget()
      local cl = T:MineClaim()
      ck(MN.SaveSize(T.db.mine) < 1000, "a new mine saves almost nothing: " .. MN.SaveSize(T.db.mine))
      -- normal play: a shaft to the bottom with a ladder, a tunnel every 6 rows 160 cells long, lamps
      for r = 0, MN.ROW_MAX do cl:SetDug(r, 0, true); cl:SetLadder(r, 0, true) end
      for r = 4, MN.ROW_MAX, 6 do
        for c = -80, 80 do cl:SetDug(r, c, true) end
        cl:SetItem(r, 12, "c"); cl:SetItem(r, -12, "n")
      end
      local normal = MN.SaveSize(T.db.mine)
      ck(normal < 30000, "a laddered shaft and long tunnels save under 30 KB: " .. normal)
      -- (M5 review) dug the way a player digs: in each chunk a winding tunnel of about 56 cells (the bot's
      -- average), a ladder on every step up or down. In about half the chunks, as the bot's whole 1.9.0 run
      -- left it (617 dug chunks, 34,358 blocks, 60.5 KB), then in every chunk: a chunk dug in part takes up
      -- to 43 letters for its cells and as many for its ladders
      local function playerDig(share)
        T.db.mine = MN.SaveDefaults(%d)
        T:MineForget()
        local pc = T:MineClaim()
        math.randomseed(77)
        for cy = 0, MN.CY_MAX do
          for cx = MN.CX_MIN, MN.CX_MAX do
            if math.random() < share then
              local r, c = cy * 16 + math.random(0, 15), cx * 16 + math.random(0, 15)
              local dir = math.random() < 0.5 and -1 or 1
              for step = 1, 56 do
                -- (four short tunnels and side trips to ore, as the bot leaves a chunk)
                if step %% 14 == 0 then r, c = cy * 16 + math.random(0, 15), cx * 16 + math.random(0, 15) end
                if r >= 0 and r <= MN.ROW_MAX then pc:SetDug(r, c, true) end
                local x = math.random()
                if x < 0.2 then
                  if r >= 0 and r <= MN.ROW_MAX then pc:SetLadder(r, c, true) end
                  r = math.max(cy * 16, math.min(cy * 16 + 15, r + (x < 0.1 and -1 or 1)))
                  if r <= MN.ROW_MAX then pc:SetLadder(r, c, true) end
                else
                  if x > 0.95 then dir = -dir end
                  c = math.max(cx * 16, math.min(cx * 16 + 15, c + dir))
                end
              end
            end
          end
        end
        return MN.SaveSize(T.db.mine)
      end
      local half = playerDig(0.48)
      ck(half > 30000 and half < 75000, "a whole 1.9.0 run dug like a player saves about 60 KB: " .. half)
      local touched = playerDig(1)
      ck(touched < 160000, "every chunk dug in part like a player saves under 160 KB: " .. touched)
      T.db.mine = MN.SaveDefaults(%d)
      T:MineForget()
      cl = T:MineClaim()
      -- everything dug, a ladder every 8 columns all the way down, a lamp in every chunk, 500 filled cells
      for cy = 0, MN.CY_MAX do for cx = MN.CX_MIN, MN.CX_MAX do
        local ck_ = MN.ChunkKey(cx, cy)
        local bits = cl:Bits("dug", ck_)
        for i = 0, 255 do bits[i] = true end
        cl:Write(ck_)
      end end
      for c = MN.COL_MIN, MN.COL_MAX, 8 do for r = 0, MN.ROW_MAX do cl:SetLadder(r, c, true) end end
      for cy = 0, MN.CY_MAX do for cx = MN.CX_MIN, MN.CX_MAX do cl:SetItem(cy * 16 + 5, cx * 16 + 5, "n") end end
      for i = 1, 500 do cl:SetItem(100 + i %% 200, -300 + i, "d") end
      local full = MN.SaveSize(T.db.mine)
      ck(full < 100000, "the whole mine dug saves under 100 KB: " .. full)
      local all = true
      for r = 0, MN.ROW_MAX, 7 do for c = MN.COL_MIN, MN.COL_MAX, 5 do
        local id = cl:Cell(r, c)
        if MN.Diggable(id) and id ~= MN.B.fill then all = false end
      end end
      ck(all, "and every block reads as dug")
      return table.concat(fails, "; "), normal, full
    ''' % (seed, seed * 31 + 5, seed * 31 + 5, seed * 31 + 5))
    msg, normal, full = r
    if msg:
        raise AssertionError("mine save: " + msg)

    # 3. a reload keeps everything and never rerolls a block
    A = load_addon()
    A.execute(SER)
    A.execute("math.randomseed(%d)" % seed)
    res = A.execute(r'''
      local T = TapCatForever
      local MN = T.MINE
      T:SetClass("PRIEST")
      local m = T:Miner()
      m:Press(0, 0, "left"); m:Release()
      for _ = 1, 100 do m:Step(0.05) end
      m:Press(m.r + 1, m.c, "left")
      for _ = 1, 600 do m:Step(0.05) end
      m:Release()
      m.claim:SetDug(m.r, m.c + 1, true)
      m:Place("ladder", m.r, m.c + 1)
      T:ProfState().mats.mn_candle = 2
      m:Place("candle", m.r - 1, m.c)
      m.sv.up.whet = 3
      -- the cells around, and what the next blocks would drop (in a copy of the world)
      local look = {}
      for r = 0, 40 do for c = -10, 10 do look[#look + 1] = m.claim:Cell(r, c) end end
      return table.concat(look, ","), m.r, m.c, m.sv.seed
    ''')
    look, catR, catC, wseed = res
    db = A.eval("_dbString()")
    Bz = boot(load_addon, db)
    res2 = Bz.execute(r'''
      local T = TapCatForever
      local m = T:Miner()
      local look = {}
      for r = 0, 40 do for c = -10, 10 do look[#look + 1] = m.claim:Cell(r, c) end end
      return table.concat(look, ","), m.r, m.c, m.sv.seed, m.claim:Ladder(m.r, m.c + 1), m.claim:Item(m.r - 1, m.c), m.sv.up.whet,
        T:MineLadders("PRIEST"), T:MineLadders("WARRIOR")
    ''')
    look2, catR2, catC2, wseed2, lad, lamp, whet, ladP, ladW = res2
    if not (look == look2 and catR == catR2 and catC == catC2 and wseed == wseed2):
        raise AssertionError("mine save: a reload keeps the same mine, dug cells and the cat's place (%s,%s -> %s,%s)" % (catR, catC, catR2, catC2))
    if not (lad and lamp == "c" and whet == 3):
        raise AssertionError("mine save: ladders, lamps and upgrades come back (%s %s %s)" % (lad, lamp, whet))
    # (1.9.1, M7) each cat's ladders: the Priest hung one of its 50, the Warrior never came
    if not (ladP == 49 and ladW == 50):
        raise AssertionError("mine save: each cat's ladders come back (%s %s)" % (ladP, ladW))
    # the same blocks give the same drops in both: dig the same three cells in A and in B
    DIG = r'''
      local T = TapCatForever
      local m = T:Miner()
      local s = T:ProfState()
      local got = {}
      for _, p in ipairs({ { 20, 5 }, { 30, -4 }, { 7, 9 }, { 1, 1 }, { 2, 2 }, { 3, 3 } }) do
        local id = m.claim:Cell(p[1], p[2])
        if T.MINE.Diggable(id) then
          local before = {}
          for k, v in pairs(s.mats) do before[k] = v end
          m:Break(p[1], p[2], id)
          for k, v in pairs(s.mats) do if v ~= (before[k] or 0) then got[#got + 1] = k .. "+" .. (v - (before[k] or 0)) end end
        end
      end
      table.sort(got)
      return table.concat(got, " ")
    '''
    gA, gB = A.execute(DIG), Bz.execute(DIG)
    if gA != gB or not gA:
        raise AssertionError("mine save: the same blocks drop the same after a reload: %r vs %r" % (gA, gB))

    # 4. a save from before the mine, and a broken mine
    O = load_addon()
    old = O.execute(r'''
      local T = TapCatForever
      local before = rawget(TapCatForeverDB, "mine")
      local st = T:MineState()
      return before == nil and type(st.seed) == "number" and st.pos[1] == -1 and st.up.pick == 1
    ''')
    if not old:
        raise AssertionError("mine save: an old save has no mine until it is used, then a new one")
    fix = O.execute(r'''
      local T = TapCatForever
      local MN = T.MINE
      -- (a save with no format is read as format 1, the first 1.9.0 keys: chunk 6 is cx -26, cy 0; cell 70000 is
      -- row 68, column -144)
      T.db.mine = { seed = 777, dug = { [5] = 12, x = "abc", [6] = "*" }, lad = "no", items = { [3] = "zz", [70000] = "c" },
                    pos = "here", face = 5, wear = { "x" }, up = { pick = 999999, whet = -3, lamp = "a" }, stats = { blocks = "many" }, reached = { [99] = "x", [2.5] = true }, bp = { 4 } }
      T:MineForget()
      local m = T:Miner()
      local sv = T.db.mine
      local n = 0
      for _ in pairs(sv.dug) do n = n + 1 end
      local ok = sv.seed == 777 and sv.v == 2 and n == 1 and sv.dug[MN.ChunkKey(-26, 0)] == "*" and sv.lad == nil and sv.wear == nil
        and sv.items[MN.CellKey(0, -509)] == nil and sv.items[MN.CellKey(68, -144)] == "c" and sv.pos[1] == -1 and sv.face == nil
        and sv.up.pick == MN.PICK_MAX and sv.up.whet == 0 and sv.up.lamp == 0 and sv.stats.blocks == 0
        and sv.reached[99] == nil and sv.reached[2.5] == nil and sv.reached[1] and next(sv.bp) == nil and m.r == -1
      m:Press(0, 0, "left"); m:Release(); for _ = 1, 40 do m:Step(0.05) end
      return ok and sv.stats.blocks == 1
    ''')
    if not fix:
        raise AssertionError("mine save: a broken mine is repaired and keeps its seed")
    print("mine save section (cell encoding round trip, normal play %d bytes, whole mine dug %d bytes, reload keeps dug cells/ladders/lamps/cat/upgrades and never rerolls, old saves, broken saves): all checks passed" % (normal, full))
