# 1.9.1 the mine redesign, M2 (UI_Mine.lua, MineSave.lua, MineData.lua): the light.
#   - the helmet lamp: full to its radius less 0.5, then fading over 2 cells, worked out every frame from where the cat
#     is (no lag mid-step), in half cells; the tunnels and the rock faces touching them take all of it, rock further in
#     ROCK_LIGHT of it; ore shows within the radius
#   - the seen memory: within the helmet lamp's radius of a dug cell (worked out, never saved, the same after a /reload)
#     or lit this session; seen ore stays drawn as ore; dug tunnels never darker than the rock beside them
#   - daylight down open shafts (none through solid ground), the helmet glow fading in it; the kobold burrow lit by its
#     own candles; lava and Power Crystals give light; the dark tinted per layer; the Kobold Candle's radius 4
#   - the cost: half cells looked at a moving frame, no work standing still, no garbage, nothing new in the save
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
      T.db.mine = MN.SaveDefaults(SEEDVAL)
      T:MineForget()
      local sv = T:MineState()
      T:TestBoost("mineopen")
      local v = U.v
      local m = T:Miner()
      local cl = m.claim
      local function frame(e) _clock = _clock + e; v.scripts.OnUpdate(v, e) end
      local function frames(n) for _ = 1, n do frame(0.05) end end
      local function dig(r, c) if MN.Diggable(cl:Cell(r, c)) then cl:SetDug(r, c, true); cl:SetItem(r, c, nil) end end
      local function slot(r, c)
        local j, i = r - v.baseR, c - v.baseC
        if j < 0 or j >= U.SR or i < 0 or i >= U.SC then return nil end
        return v.slots[j * U.SC + i + 1]
      end
      -- a half cell's dark (0..20 steps of 0.05) at a point of the mine (row, column, in cells)
      local HW = 2 * U.SC
      local function q(rr, cc)
        local hj, hi = math.floor((rr - v.baseR) * 2), math.floor((cc - v.baseC) * 2)
        if hj < 0 or hj >= 2 * U.SR or hi < 0 or hi >= HW then return nil end
        return v.fogQ[hj * HW + hi + 1]
      end
      local function solidAt(r, c) local id = cl:Cell(r, c); return MN.Solid(id) and MN.BLOCKS[id].kind ~= "lava" end
      frames(5)

      ------------------------------------------------ 1. the data: the candle, the burrow, the Seal
      ck(MN.PLACE_BY_KEY.candle.lamp == 4 and MN.PLACE_BY_KEY.lantern.lamp == 5, "a Kobold Candle lights 4 cells, more than the first helmet lamp")
      ck(MN.N.LIGHT[1] == 3 and m:LightRadius() == 3, "the helmet lamp starts at 3")
      local bur = MN.LANDMARK_BY_KEY.burrow
      ck(not bur.lit and bur.candles and #bur.candles == 2, "the burrow has candles, and is not lit from nowhere")
      ck(MN.LANDMARK_BY_KEY.firelord.lit, "the Firelord's Seal glows from its lavafalls")

      ------------------------------------------------ 2. the helmet lamp in a fresh tunnel
      local R0, C0 = 12, -40
      for r = 0, R0 do dig(r, C0) end
      for c = C0 - 12, C0 do dig(R0, c) end
      m:Teleport(R0, C0 - 12); v.snap = true; frames(6)
      local lr = m:LightRadius()
      do
        local me = slot(m.r, m.c)
        ck(me and me.fa == 0 and me.lit, "the cat's cell is lit")
        ck(q(m.r + 0.25, m.c + 0.25) == 0, "the cat's half cells are clear")
        -- the tunnel's open cells and the faces touching it take all of the light; rock further in a share of it
        local open, face, deep = slot(R0, C0 - 10), slot(R0 - 1, C0 - 10), slot(R0 - 2, C0 - 12)
        ck(open and open.fa == 0, "the tunnel two cells along is clear: " .. tostring(open and open.fa))
        ck(face and face.fa == 0, "the rock face over it is clear: " .. tostring(face and face.fa))
        ck(deep and solidAt(R0 - 2, C0 - 12) and math.abs(deep.fa - (1 - U.ROCK_LIGHT)) < 0.051, "rock further in gets a share: " .. tostring(deep and deep.fa))
        ck(deep and deep.lit, "and its ore would show (within the radius)")
        -- the edge is soft: from full to nothing over LIGHT_FADE cells past the radius less LIGHT_SOFT
        local prev, soft, ok = -1, 0, true
        for d = 0, lr + 3, 0.5 do
          local qq = q(m.r + 0.25, m.c + 0.25 + d)    -- (along the tunnel, east of the cat)
          if qq then
            if qq < prev then ok = false end
            if qq > 0 and qq < 20 then soft = soft + 1 end
            prev = qq
          end
        end
        ck(ok and soft >= 2, "the light fades out along the tunnel, never brighter further off: " .. soft .. " steps between")
        -- nothing in the dark past the fade is lit by the lamp
        local far = slot(R0 + 5, C0 - 12)
        ck(far and far.fa == 1 and not far.known, "unseen rock past the light is dark: " .. tostring(far and far.fa))
      end

      ------------------------------------------------ 3. no lag: the light moves with the cat every frame
      do
        m:Press(R0, C0 - 6, "left"); m:Release()
        local moved, behind = 0, 0
        local re0 = v.reskins
        for k = 1, 30 do
          frame(0.05)
          local rowF, colF = m:CatPos()
          if colF ~= math.floor(colF) then
            moved = moved + 1
            -- the half cells under the cat's middle are clear wherever it is mid-step
            if q(rowF + 0.5, colF + 0.5) ~= 0 then behind = behind + 1 end
            -- and the light ahead of it reaches as far ahead as its radius less the soft edge
            local ahead = q(rowF + 0.5, colF + 0.5 + lr - 1)
            if ahead ~= 0 then behind = behind + 1 end
          end
        end
        ck(moved >= 3 and behind == 0, "mid-step the light is with the cat: " .. moved .. " frames, " .. behind .. " behind")
        frames(30)
      end

      ------------------------------------------------ 4. what was seen: dimmed, ore drawn, the same after a /reload
      do
        -- an ore cell under a row of plain rock, away from the tunnels above: a tunnel dug along the row over it
        local oreR, oreC
        for c = 60, 400 do
          for r = 9, 14 do
            local d = MN.BLOCKS[cl:Cell(r, c)]
            if not oreR and d and d.kind == "ore" and MN.Diggable(cl:Cell(r - 1, c)) then oreR, oreC = r, c end
          end
          if oreR then break end
        end
        if oreR then
          for c = oreC - 12, oreC + 2 do dig(oreR - 1, c) end
          for r = 0, oreR - 1 do dig(r, oreC - 12) end
        end
        ck(oreR ~= nil, "some ore beside the tunnel")
        if oreR then
          m:Teleport(oreR - 1, oreC); v.snap = true; frames(4)
          local s = slot(oreR, oreC)
          ck(s and s.lit and s.gl, "the ore beside the cat is lit and glints")
          local L = cl:LayerAt(oreR, oreC)
          local kOre = U.Look(cl, oreR, oreC, cl:Cell(oreR, oreC), true, L)
          -- the cat walks off, past the light, to the tunnel's far end
          m:Teleport(oreR - 1, oreC - 12); v.snap = true; frames(4)
          v.lookC = 6; v.lookCell = U.SeenKey(m.r, m.c); frames(40)
          s = slot(oreR, oreC)
          ck(s and not s.lit and s.known and s.key == kOre and not s.gl, "seen ore stays drawn as ore, dimmed, no glint: " .. tostring(s and s.key) .. " " .. tostring(kOre))
          ck(s and s.fa < 1 and s.fa >= 1 - U.MEM_OPEN - 0.001, "seen rock is dim, never black: " .. tostring(s and s.fa))
          -- the hover readout names it
          ck(U.Readout(m, oreR, oreC, s.lit or s.known):find(MN.BLOCKS[cl:Cell(oreR, oreC)].name, 1, true), "the readout names the seen ore")
          -- a /reload: the session's seen cells are gone, the memory worked out from the dug cells is not
          T:TestBoost("mineseenforget"); frames(3)
          s = slot(oreR, oreC)
          ck(s and s.known and s.key == kOre and s.fa < 1, "after a reload the ore beside a tunnel is still seen")
          local tun = slot(oreR - 1, oreC)
          ck(tun and tun.known and tun.key == nil and tun.fa <= 1 - U.MEM_OPEN + 0.001, "and the tunnel is still drawn: " .. tostring(tun and tun.fa))
          -- the memory reaches the helmet lamp's radius from a dug cell, no further
          local a, b = slot(oreR - 1 + lr, oreC), slot(oreR + lr, oreC)
          ck(a and a.known, "seen: " .. lr .. " cells under the tunnel")
          ck(b and not b.known and b.fa == 1, "not seen: " .. (lr + 1) .. " cells under it: " .. tostring(b and b.fa))
        end
        v.lookR, v.lookC = 0, 0
      end

      ------------------------------------------------ 5. dug tunnels are never darker than the rock beside them
      do
        local bad, n = 0, 0
        for _, s in ipairs(v.slots) do
          local r, c = v.baseR + s.j, v.baseC + s.i
          if r > 0 and s.id == 0 and s.known and not s.lit then
            for _, d in ipairs({ { -1, 0 }, { 1, 0 }, { 0, -1 }, { 0, 1 } }) do
              local o = slot(r + d[1], c + d[2])
              if o and o.id ~= 0 and solidAt(r + d[1], c + d[2]) then
                n = n + 1
                if s.fa > o.fa + 1e-9 then bad = bad + 1 end
              end
            end
          end
        end
        ck(n > 0 and bad == 0, "a seen tunnel is no darker than the rock beside it: " .. bad .. " of " .. n)
      end

      ------------------------------------------------ 6. daylight comes down open shafts, not through the ground
      do
        m:Teleport(-1, C0 + 20); v.snap = true; v.lookR = 0; frames(6)
        -- a shaft 10 deep, away from every tunnel
        local SC = C0 + 20
        for r = 0, 9 do dig(r, SC); cl:SetLadder(r, SC, true) end
        m:Teleport(-1, SC + 6); v.snap = true; frames(6)
        local top, mid, bottom = slot(1, SC), slot(3, SC), slot(6, SC)
        ck(top and mid and bottom and top.fa < mid.fa and mid.fa < bottom.fa and top.fa <= 0.1, "daylight fades down the shaft: " ..
          tostring(top and top.fa) .. " " .. tostring(mid and mid.fa) .. " " .. tostring(bottom and bottom.fa))
        local wall = slot(3, SC + 1)
        ck(wall and wall.lit and wall.fa <= 0.3, "it falls on the shaft's walls: " .. tostring(wall and wall.fa))
        -- away from the shaft and the cat, the ground under the grass is not lit through
        local g, r1, r2 = slot(0, SC + 12), slot(1, SC + 12), slot(2, SC + 12)
        ck(g and g.fa == 0 and g.lit, "the grass is in the sun")
        ck(r1 and r1.fa == 1 - U.DUSK and not r1.lit, "row 1 gets a little dusk, no more: " .. tostring(r1 and r1.fa))
        ck(r2 and r2.fa == 1, "row 2 is dark (1.9.0 lit it everywhere): " .. tostring(r2 and r2.fa))
        -- the helmet glow fades out in the sun
        local glowA
        local sa = v.lightGlow.SetAlpha
        v.lightGlow.SetAlpha = function(self, a) glowA = a; return sa(self, a) end
        m:Teleport(2, SC); v.snap = true; frames(4)
        ck(v.catDay > 0.8 and glowA and glowA < 0.1, "the helmet glow fades in daylight: " .. tostring(v.catDay) .. " " .. tostring(glowA))
        m:Teleport(R0, C0 - 12); v.snap = true; frames(4)
        ck(v.catDay == 0 and glowA and glowA > 0.2, "and is back underground: " .. tostring(glowA))
        v.lightGlow.SetAlpha = nil
      end

      ------------------------------------------------ 7. the kobold burrow: lit by its candles, which are drawn
      do
        m:Teleport(-1, 0); v.snap = true; frames(4)
        v.lookR = 6; v.lookCell = U.SeenKey(m.r, m.c); frames(40)
        local c1 = bur.candles[1]
        local s = slot(bur.r + c1[1], bur.c + c1[2])
        ck(s and s.key == U.F_PROPS * 1000 + U.PROP_I.candle and s.fa == 0 and s.lit, "a kobold candle is drawn, and lit")
        ck(U.nLamps >= 2 and U.nLampGlows >= 2, "the burrow's candles glow: " .. tostring(U.nLamps))
        ck(U.Readout(m, bur.r + c1[1], bur.c + c1[2], true):find("kobolds", 1, true), "its readout: " .. U.Readout(m, bur.r + c1[1], bur.c + c1[2], true))
        -- past a candle's reach the burrow's rock is as dark as any (1.9.0 lit a box round the room)
        local edge = slot(bur.r + bur.h + 2, bur.c + c1[2] - 6)
        ck(edge and edge.fa == 1, "rock past the candles' reach is dark: " .. tostring(edge and edge.fa))
        v.lookR = 0
      end

      ------------------------------------------------ 8. lava and Power Crystals give light; the dark's colour
      do
        -- the colour of the dark, per slot: spy on the fog squares
        local cols = {}
        for h, t in ipairs(v.fogT) do
          local set = t.SetColorTexture
          t.SetColorTexture = function(self, r, g, b, a) cols[h] = r .. "," .. g .. "," .. b; return set(self, r, g, b, a) end
        end
        T:TestBoost("minemagma"); v.snap = true; frames(4)
        -- a lava cell below the cat, far from every tunnel, brought into view by looking down
        local found
        for r = m.r + 6, m.r + 38 do
          for c = m.c - 20, m.c + 20 do
            local d = MN.BLOCKS[cl:Cell(r, c)]
            if not found and d and d.kind == "lava" then found = { r, c } end
          end
          if found then break end
        end
        ck(found ~= nil, "some lava under the cat")
        if found then
          v.lookR, v.lookC = found[1] - m.r, found[2] - m.c; v.lookCell = U.SeenKey(m.r, m.c); frames(60)
          local s = slot(found[1], found[2])
          ck(s and s.fa == 0 and not s.known, "lava lights itself, unseen: " .. tostring(s and s.fa))
          local up = 1
          while slot(found[1] - up, found[2]) and MN.BLOCKS[cl:Cell(found[1] - up, found[2])].kind == "lava" do up = up + 1 end
          local n = slot(found[1] - up, found[2])
          ck(n and n.fa <= 0.5 and n.lit, "and the rock over the pool: " .. tostring(n and n.fa))
          v.lookR, v.lookC = 0, 0; frames(40)
        end
        local L = cl:LayerAt(m.r, m.c)
        local me = slot(m.r, m.c)
        local h = 2 * me.j * HW + 2 * me.i + 1
        ck(me.dark == U.ThemeOf(L) and cols[h] == table.concat(U.DARK[U.ThemeOf(L)], ","), "the dark takes the layer's colour: " .. tostring(cols[h]))
        ck(U.DARK[8][1] > U.DARK[8][3] * 4 and U.DARK[11][3] > U.DARK[11][1] * 3, "deep red in the Magma Halls, navy in the Crystal Hollows")
        for _, t in ipairs(v.fogT) do t.SetColorTexture = nil end
        -- a Power Crystal far from the cat lights itself
        T:TestBoost("minedeep1"); T:TestBoost("minedeepnext"); v.snap = true; frames(4)
        local gem = MN.B.g_crystal
        local crystal
        for r = m.r - 40, m.r + 40 do
          for c = m.c - 200, m.c + 200 do
            if not crystal and cl:Cell(r, c) == gem then crystal = { r, c } end
          end
          if crystal then break end
        end
        ck(crystal ~= nil, "a Power Crystal to look at")
        if crystal then
          m:Teleport(crystal[1], crystal[2] - (lr + 4)); v.snap = true; frames(2)
          v.lookC = 3; v.lookCell = U.SeenKey(m.r, m.c); frames(40)
          local s = slot(crystal[1], crystal[2])
          ck(s and s.fa <= 0.2 and s.lit and s.gl and not s.known, "a Power Crystal shows itself in the dark: " .. tostring(s and s.fa))
          v.lookR, v.lookC = 0, 0
        end
      end

      ------------------------------------------------ 9. the cost: half cells a moving frame, none standing, no garbage
      do
        m:Teleport(R0, C0 - 12); v.snap = true; frames(6)
        sv.up.lamp = #MN.N.LIGHT - 1
        v.dirty = true; frames(3)
        ck(m:LightRadius() == 6 and U.lr == 6, "the best helmet lamp")
        local most = 0
        m:Press(R0, C0 - 2, "left"); m:Release()
        local L0 = U.Light
        local nAll, nMove = 0, 0
        U.Light = function(vv, a, b, all) local n = L0(vv, a, b, all); if all then nAll = nAll + 1 elseif n > 0 then nMove = nMove + 1; if n > most then most = n end end; return n end
        for _ = 1, 60 do frame(0.05) end
        ck(nMove > 10 and most <= 1100, "at radius 6 the lamp looks at most 1,100 half cells a frame: " .. most .. " (" .. nMove .. " frames)")
        local before = nMove
        for _ = 1, 30 do frame(0.05) end
        ck(nMove == before, "standing still it does no work: " .. (nMove - before))
        U.Light = L0
        -- no garbage: walking there and back, measured the second time
        m:Press(R0, C0 - 12, "left"); m:Release(); frames(60)
        m:Press(R0, C0 - 2, "left"); m:Release(); frames(60)
        collectgarbage("collect"); collectgarbage("stop")
        local g0 = collectgarbage("count")
        for _ = 1, 200 do U.Light(v, R0 + 0.5 * math.sin(_ * 0.3), C0 - 7 + 3 * math.sin(_ * 0.1), _ % 50 == 0) end
        local g1 = collectgarbage("count")
        collectgarbage("restart")
        ck(g1 - g0 < 0.5, "the light makes no garbage: " .. string.format("%.2f KB", g1 - g0))
        _lightMost = most
        sv.up.lamp = 0; v.dirty = true; frames(3)
      end

      ------------------------------------------------ 10. the save holds nothing new; the texts are plain
      do
        local keys = {}
        for k in pairs(sv) do keys[#keys + 1] = k end
        table.sort(keys)
        for _, k in ipairs(keys) do ck(not tostring(k):lower():find("seen") and not tostring(k):lower():find("light"), "nothing about the light is saved: " .. k) end
        for _, line in ipairs({ U.UNSEEN, U.Readout(m, bur.r + 1, bur.c + 1, true) }) do
          ck(not line:find("!") and not line:find("\226\128\148"), "plain text: " .. line)
        end
      end

      if #fails > 0 then return table.concat(fails, "\n") end
      return "ok"
    '''.replace("SEEDVAL", str(seed)))
    assert r == "ok", "mine light:\n" + str(r)
    print("mine light section (the helmet lamp's soft radius in half cells, open cells and faces fully lit, rock further in a "
          "share; no lag mid-step; seen ore drawn, the memory from the dug cells after a reload; tunnels never darker than "
          "their rock; daylight down shafts only, the glow fading in it; the burrow's candles; lava, Power Crystals, the dark's "
          "colour; at most %d half cells a moving frame at radius 6, none standing, no garbage, nothing saved): all checks passed"
          % lua.eval("_lightMost"))
