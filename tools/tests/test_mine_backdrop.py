# 1.9.1 the mine redesign, M1 (UI_Mine.lua, MineGen.lua, tools/make_mine_art.py): the background and the water.
#   - the scrolling bug: the back wall is locked to the cells (1:1), the next layer's wall at a border too, and the
#     sky sits on the grass line every frame (1.9.0 pinned the sky to the grid and re-pinned it only when a new cell
#     came into view, so it slid up to 40 px with the cells and snapped back)
import ast, os, struct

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
      T.db.mine = MN.SaveDefaults(SEEDVAL)
      T:MineForget()
      local nObj0 = #_frames
      T:TestBoost("mineopen")
      -- the textures the mine screen made (once, when it was built)
      local nTex = 0
      for i = nObj0 + 1, #_frames do if _frames[i].kind == "Texture" then nTex = nTex + 1 end end
      _nTex = nTex
      local v = U.v
      local m = T:Miner()
      local cl = m.claim
      local function frame(e) _clock = _clock + e; v.scripts.OnUpdate(v, e) end
      for _ = 1, 5 do frame(0.05) end
      -- what the backdrop's textures were last given
      local function spy(t)
        local rec = { tc = { 0, 1, 0, 1 } }
        local stc, spt, ssz = t.SetTexCoord, t.SetPoint, t.SetSize
        t.SetTexCoord = function(self, a, b, c, d) rec.tc[1], rec.tc[2], rec.tc[3], rec.tc[4] = a, b, c, d; return stc(self, a, b, c, d) end
        t.SetPoint = function(self, p, rel, rp, x, y) rec.p, rec.rel, rec.x, rec.y = p, rel, x, y; return spt(self, p, rel, rp, x, y) end
        t.SetSize = function(self, w, h) rec.w, rec.h = w, h; return ssz(self, w, h) end
        return rec
      end
      local CELL = U.CELL

      ------------------------------------------------ 1. the scrolling bug and the parallax
      do
        local wall, wall2, far, far2 = spy(v.wall), spy(v.wall2), spy(v.far), spy(v.far2)
        local skyFar, skyNear = spy(v.skyFar), spy(v.skyNear)
        -- the texel at a texture's top left against where it should be: the world pixel there times the speed k
        local function drift(rec, x0, y0, W, H)
          local du = (rec.tc[1] * W - x0) % W
          local dv = (rec.tc[3] * (H or W) - y0) % (H or W)
          du = math.min(du, W - du); dv = math.min(dv, (H or W) - dv)
          return math.max(du, dv)
        end
        local function uDrift(rec, x0, W)
          local du = (rec.tc[1] * W - x0) % W
          return math.min(du, W - du)
        end
        -- a cat walking along the grass and back
        m:Teleport(-1, 10); v.snap = true
        for _ = 1, 3 do frame(0.05) end
        local worst, farW, skyW, skyY, n, moved = 0, 0, 0, 0, 0, 0
        local c0 = v.camC
        local function sample()
          worst = math.max(worst, drift(wall, v.camC * CELL, v.camR * CELL, U.WALL_PX))
          farW = math.max(farW, drift(far, v.camC * CELL * U.FAR_K, v.camR * CELL * U.FAR_K, U.FAR_W, U.FAR_H))
          if v.camR < 0 then
            skyW = math.max(skyW, uDrift(skyFar, v.camC * CELL * U.SKY_K[1], U.SKY_W), uDrift(skyNear, v.camC * CELL * U.SKY_K[2], U.SKY_W))
            skyY = math.max(skyY, math.abs(skyFar.y - v.camR * CELL), math.abs(skyNear.y - v.camR * CELL), math.abs(skyFar.w - U.FIELD_W))
          end
          moved = math.max(moved, math.abs(v.camC - c0))
        end
        m:Press(-1, 22, "left"); m:Release()
        for _ = 1, 80 do frame(0.033); sample() end
        ck(m.c == 22 and moved > 8, "the cat walked along the grass: " .. m.c .. " " .. moved)
        m:Press(-1, 12, "left"); m:Release()
        for _ = 1, 80 do frame(0.033); sample() end
        ck(m.c == 12, "and back: " .. m.c)
        ck(worst < 1e-6, "the back wall is locked to the cells: drift " .. worst)
        ck(farW < 1e-6, "the far layer moves at half the camera's speed: " .. farW)
        ck(skyW < 1e-6, "the far hills move at a quarter, the near hills at half: " .. skyW)
        ck(skyFar.rel == v.field and skyNear.rel == v.field and skyY < 1e-6 and v.skyFar:IsShown() and v.skyNear:IsShown(),
          "the hills sit on the grass line every frame: " .. skyY)
        ck(v.skyFill:IsShown() == (-v.camR * CELL > U.SKY_H), "the sky's colour fills above the far hills")
        -- under the grass the sky goes
        m:Teleport(30, 10); cl:SetDug(30, 10, true); v.snap = true
        for _ = 1, 3 do frame(0.05) end
        ck(not v.skyFar:IsShown() and not v.skyNear:IsShown() and not v.skyFill:IsShown(), "no sky underground")
        ck(v.farFile == "far_2" and v.wallFile == "wall_2", "the Copper Seams' far layer and wall: " .. tostring(v.farFile))
        -- a layer border in view: the next layer's wall is locked to the world too (its texel at the grid's first
        -- column and the layer's top row), and its far layer moves at half speed from the border row down
        local nb = MN.Layer(2)
        m:Teleport(nb.top - 4, 10); v.snap = true
        for c = 10, 20 do cl:SetDug(nb.top - 4, c, true) end
        local w2, f2, seen2 = 0, 0, 0
        for k = 1, 40 do
          if k == 2 then m:Press(nb.top - 4, 20, "left"); m:Release() end
          frame(0.033)
          if v.wall2:IsShown() then
            seen2 = seen2 + 1
            w2 = math.max(w2, drift(wall2, v.baseC * CELL, nb.top * CELL, U.WALL_PX))
            f2 = math.max(f2, math.abs(far2.y + (nb.top - v.camR) * CELL),
              drift(far2, v.camC * CELL * U.FAR_K, v.camR * CELL * U.FAR_K + (nb.top - v.camR) * CELL, U.FAR_W, U.FAR_H))
          end
        end
        ck(seen2 > 30 and v.far2:IsShown() and v.far2File == "far_2", "the next layer's wall and far layer show at the border: " .. seen2)
        ck(w2 < 1e-6 and f2 < 1e-6, "the next layer's wall is locked to the cells, its far layer at half speed from its top row: " .. w2 .. " " .. f2)
        -- every layer and Deep theme has its own wall and far layer
        local files = {}
        for L = 1, MN.NAMED + 5 do files[U.WallOf(L)] = true; files[U.FarOf(L)] = true end
        local nf = 0
        for _ in pairs(files) do nf = nf + 1 end
        ck(nf == 28, "14 walls and 14 far layers: " .. nf)
      end

      ------------------------------------------------ 1b. the decor in dug cells
      do
        -- a tunnel two cells high along the Topsoil's row 8: timber frames every 6th column, posts under them, the rest
        -- chosen by the cell's place, the same every time it is drawn
        local r0 = 8
        for c = 30, 60 do cl:SetDug(r0, c, true); cl:SetDug(r0 + 1, c, true); cl:SetItem(r0, c, nil); cl:SetItem(r0 + 1, c, nil) end
        m:Teleport(r0 + 1, 45); v.snap = true
        for _ = 1, 3 do frame(0.05) end
        local frames, posts, other, inRock, got = 0, 0, 0, 0, {}
        for _, s in ipairs(v.slots) do
          local r, c = v.baseR + s.j, v.baseC + s.i
          if s.dk then
            got[r .. ":" .. c] = s.dk
            if cl:Cell(r, c) ~= 0 then inRock = inRock + 1 end
            if s.dk == U.DECO.timber_frame then frames = frames + 1; ck(c % 6 == 0 and r == r0, "a frame under the tunnel's roof: " .. r .. " " .. c) 
            elseif s.dk == U.DECO.timber_posts then posts = posts + 1; ck(c % 6 == 0 and r == r0 + 1, "posts under it: " .. r .. " " .. c)
            else other = other + 1 end
          end
          ck(s.deco:IsShown() == (s.dk and true or false), "a slot's decor shows when it has one")
        end
        ck(inRock == 0, "decor only in open cells: " .. inRock)
        ck(frames >= 2 and posts == frames and other >= 4, "timber frames, their posts and other decor: " .. frames .. " " .. posts .. " " .. other)
        -- drawn again from elsewhere: the same pieces
        m:Teleport(r0 + 1, 52); v.snap = true
        for _ = 1, 3 do frame(0.05) end
        local same, cmp = true, 0
        for _, s in ipairs(v.slots) do
          local k = (v.baseR + s.j) .. ":" .. (v.baseC + s.i)
          if got[k] ~= nil or s.dk then
            if got[k] ~= nil and (v.baseC + s.i) >= 37 and (v.baseC + s.i) <= 54 then cmp = cmp + 1; if got[k] ~= s.dk then same = false end end
          end
        end
        ck(same and cmp > 6, "the same decor when the view comes back: " .. cmp)
        -- every piece the decor can pick is in the atlas (14 themes of 4, then the shared ones)
        ck(U.DECO_THEMES * 4 + #U.BACKDECO_SHARED <= 64, "the decor atlas holds them all")
        -- the Deep themes use their own cells
        local L = MN.NAMED + 2
        ck(U.ThemeOf(L) == MN.NAMED + MN.Layer(L).theme, "a Deep's decor is its theme's")
      end

      ------------------------------------------------ 1c. the Deadmines drip
      do
        T:TestBoost("minegoods")
        local L3 = MN.Layer(3)
        local r0 = L3.top + 12
        -- a lit tunnel with a ceiling of stone, a lantern in it
        for c = 0, 30 do cl:SetDug(r0, c, true); cl:SetItem(r0, c, nil) end
        cl:SetItem(r0, 15, "n")
        m:Teleport(r0, 14); v.snap = true
        for _ = 1, 3 do frame(0.05) end
        local dripping = v.nDrips
        local drops = 0
        local emit0 = v.P.Emit
        v.P.Emit = function(self, x, y, n, preset, o) if preset == "drip" then drops = drops + 1 end; return emit0(self, x, y, n, preset, o) end
        for _ = 1, 120 do frame(0.05) end
        v.P.Emit = emit0
        ck(dripping > 0, "the Deadmines' tunnel has dripping ceilings in view: " .. dripping)
        ck(drops >= 3, "drops fall from them in the light: " .. drops)
        -- not in the Copper Seams
        local L2 = MN.Layer(2)
        for c = 0, 30 do cl:SetDug(L2.top + 10, c, true) end
        m:Teleport(L2.top + 10, 14); v.snap = true
        for _ = 1, 3 do frame(0.05) end
        ck(v.nDrips == 0, "no drips outside the Deadmines: " .. v.nDrips)
      end

      ------------------------------------------------ 1d. the texture budget, and no garbage a frame
      do
        -- (1.9.0 made 4,790 textures when the mine was built; the backdrop adds a decor texture to each of the 187 slots,
        -- the far layer, the next layer's far layer and the sky's three pieces in place of its one: 191)
        ck(_nTex <= 4790 + 191, "the mine's textures: " .. _nTex)
        local n0 = #_frames
        local function walkGarbage(r, ca, cb, label)
          for c = math.min(ca, cb), math.max(ca, cb) do if r >= 0 then cl:SetDug(r, c, true); cl:SetDug(r - 1, c, true) end end
          m:Teleport(r, ca); v.snap = true
          for _ = 1, 5 do frame(0.033) end
          -- once there and back first (the chunks, the seen cells, the decor's first look), then measured
          for _, c in ipairs({ cb, ca }) do m:Press(r, c, "left"); m:Release(); for _ = 1, 140 do frame(0.033) end end
          m:Press(r, cb, "left"); m:Release()
          collectgarbage("collect"); collectgarbage("stop")
          local kb0 = collectgarbage("count")
          for _ = 1, 60 do frame(0.033) end
          local used = collectgarbage("count") - kb0
          collectgarbage("restart")
          -- (1.9.0 made 3.4, 2.6 and 18.8 KB on these walks with seed 11, the same as now, up to 26 KB with others: the
          -- depth markers' text, the side panel, the readout and the chunks; the backdrop's own part is measured alone below)
          ck(used < 60, string.format("%s: a walking cat makes little garbage: %.2f KB over 60 frames", label, used))
          return used
        end
        -- the backdrop alone: placed from a moving camera every frame, and every slot's decor looked up again, with the far
        -- layers, the sky and the decor in view, makes none (a re-skin as a whole makes what 1.9.0's made: the depth
        -- markers' text and the chunks; measured the same before and after)
        local function backdropGarbage(r, c)
          m:Teleport(r, c); v.snap = true
          for _ = 1, 5 do frame(0.033) end
          local r0, c0 = v.camR, v.camC
          local bR, bC = v.baseR, v.baseC
          local function run()
            for k = 1, 200 do
              v.camC = c0 + k * 0.1; v.camR = r0 + (k % 7) * 0.05
              U.PlaceBackdrop()
            end
            for _ = 1, 20 do
              for _, sl in ipairs(v.slots) do
                local rr, cc = bR + sl.j, bC + sl.i
                if rr >= 1 and cl:Cell(rr, cc) == 0 then U.DecoAt(cl, rr, cc, sl.j, sl.i, cl:LayerAt(rr, cc)) end
              end
            end
          end
          run()
          collectgarbage("collect"); collectgarbage("stop")
          local kb0 = collectgarbage("count")
          run()
          local used = collectgarbage("count") - kb0
          collectgarbage("restart")
          v.snap = true; frame(0.033)
          return used
        end
        local b1, b2, b3 = backdropGarbage(-1, 30), backdropGarbage(MN.Layer(3).top + 20, 30), backdropGarbage(MN.Layer(2).top - 4, 30)
        ck(b1 < 0.05 and b2 < 0.05 and b3 < 0.05, string.format("the backdrop makes no garbage: %.2f %.2f %.2f KB over 200 frames and 20 looks at every slot's decor", b1, b2, b3))
        local g1 = walkGarbage(-1, 30, 44, "the surface")
        local g2 = walkGarbage(MN.Layer(3).top + 20, 30, 44, "the Deadmines")
        local g3 = walkGarbage(MN.Layer(2).top - 4, 30, 44, "a layer border")
        _garbage = string.format("%.2f %.2f %.2f (the backdrop alone: %.2f %.2f %.2f over 200)", g1, g2, g3, b1, b2, b3)
        ck(#_frames == n0, "no frame or texture made while walking: " .. (#_frames - n0))
      end

      ------------------------------------------------ 2. water only in the Flooded Deadmines
      do
        local B = MN.B
        local w, raw = MN.NewWorld(SEEDVAL), MN.NewWorld(SEEDVAL, nil, true)
        -- the Deeps: none (the Crystal Hollows, the Titan Vaults, the Earthen Halls and the Elemental Rift had some)
        local deepWater, rawDeep = 0, 0
        for cy = 25, 25 + 13 do for cx = -24, 24 do
          local a, b = raw:Chunk(cx, cy), w:Chunk(cx, cy)
          for i = 0, 255 do
            if a.cells[i] == B.water then rawDeep = rawDeep + 1 end
            if b.cells[i] == B.water then deepWater = deepWater + 1 end
          end
        end end
        ck(rawDeep > 0 and deepWater == 0, "no water in the Deeps: " .. deepWater .. " (the recipe made " .. rawDeep .. ")")
        -- a still-water cell of the old recipe in the Copper Seams, with rock to its side
        local wr, wc
        for cy = 1, 3 do for cx = -30, 30 do
          if not wr then
            local a = raw:Chunk(cx, cy)
            for i = 0, 255 do
              local r, c = cy * 16 + math.floor(i / 16), cx * 16 + i % 16
              if not wr and a.cells[i] == B.water and w:LayerAt(r, c) == 2 and MN.Diggable(raw:Base(r, c + 1)) then wr, wc = r, c end
            end
          end
        end end
        ck(wr ~= nil, "a cave of the Copper Seams held water in 1.9.0")
        if wr then
          ck(w:Base(wr, wc) == 0 and raw:Base(wr, wc) == B.water, "its water is open air now")
          -- a 1.9.0 save (written over the old water): a tunnel into the cave, a ladder beside the water, the cat in it
          local sv = MN.SaveDefaults(SEEDVAL)
          local old = MN.NewClaim(sv)
          old.world = raw
          for c = wc + 1, wc + 6 do old:SetDug(wr, c, true) end
          old:SetLadder(wr, wc + 2, true); old:SetLadder(wr - 1, wc + 2, true); old:SetDug(wr - 1, wc + 2, true)
          sv.pos = { wr, wc }
          local strings = {}
          for k, str in pairs(sv.dug) do strings[k] = str end
          local cl2 = MN.NewClaim(sv)
          old = MN.NewClaim(sv); old.world = raw    -- (read back as 1.9.0 read it)
          local same = true
          for r = wr - 3, wr + 3 do for c = wc - 3, wc + 9 do
            if cl2:Dug(r, c) ~= old:Dug(r, c) or cl2:Ladder(r, c) ~= old:Ladder(r, c) then same = false end
            if MN.Passable(cl2:Cell(r, c)) ~= MN.Passable(old:Cell(r, c)) then same = false end
          end end
          ck(same, "the 1.9.0 save reads the same: dug cells, ladders, open cells")
          -- writing again keeps the same strings (water and open air both count as dug when written)
          for k in pairs(strings) do cl2:Write(k) end
          local kept = true
          for k, str in pairs(strings) do if sv.dug[k] ~= str then kept = false end end
          ck(kept, "the chunk strings come back the same when written again")
          -- the cat in the old water: it stands there (the cell is open, held up by the cave floor)
          T.db.mine = sv; T:MineForget()
          local m2 = T:Miner()
          ck(m2.r == wr and m2.c == wc, "the cat stays where the water was: " .. m2.r .. " " .. m2.c)
          -- a ladder may hang there now (it could not in water)
          ck(MN.Passable(m2.claim:Cell(wr, wc)) and m2.claim:Cell(wr, wc) == 0, "the old water cell is open tunnel")
        end
      end

      if #fails > 0 then return table.concat(fails, "\n") end
      return "ok"
    '''.replace("SEEDVAL", str(seed)))
    assert r == "ok", "mine backdrop:\n" + str(r)
    print("mine backdrop: %d textures in the mine screen; garbage walking (KB over 60 frames: surface, Deadmines, border): %s"
          % (lua.eval("_nTex"), lua.eval("_garbage")))
    # the art: every backdrop file, 32-bit RLE (8-bit alpha), top-left origin, power-of-two sides of the right size
    want = {"backdeco": (512, 512), "sky_far": (1024, 128), "sky_near": (1024, 128)}
    for k in ["1", "2", "3", "4", "5", "6", "7", "8", "9", "d1", "d2", "d3", "d4", "d5"]:
        want["wall_" + k] = (512, 512)
        want["far_" + k] = (512, 256)
    for name, (w, h) in want.items():
        path = os.path.join(ROOT, "Art", "mine", name + ".tga")
        assert os.path.exists(path), "missing art: " + path
        head = open(path, "rb").read(18)
        tw, th = struct.unpack("<HH", head[12:16])
        assert head[2] == 10 and head[16] == 32 and head[17] == 8 | 32, name + ": 32-bit RLE, top-left origin"
        assert (tw, th) == (w, h) and tw & (tw - 1) == 0 and th & (th - 1) == 0, "%s is %dx%d" % (name, tw, th)
    # the decor atlas's shared cells are in the same order in the art script and the screen
    src = open(os.path.join(ROOT, "tools", "mine_backdrop_art.py")).read()
    shared = themes = None
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id == "SHARED":
                shared = ast.literal_eval(node.value)
            if node.targets[0].id == "THEMES":
                themes = ast.literal_eval(node.value)
    ls = lua.eval("TapCatForever.UI.MINE.BACKDECO_SHARED")
    assert [ls[i] for i in range(1, len(ls) + 1)] == shared, "the shared decor cells differ"
    assert len(themes) == lua.eval("TapCatForever.UI.MINE.DECO_THEMES") == 14
    print("mine backdrop section (the wall locked to the cells, the far layers at half speed, the hills on the grass line, the "
          "border, the decor and the Deadmines' drips, the texture budget, no garbage; water only in the Deadmines, 1.9.0 saves over "
          "the old water; the art files): all checks passed")
