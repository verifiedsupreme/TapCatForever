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
      -- every world is different: the scenes are built in rock packed solid first (a natural cave, lava or water in the
      -- box is filled with Dirt), so what is checked never depends on the seed
      local function pack(r0, r1, c0, c1)
        for r = math.max(0, r0), r1 do
          for c = c0, c1 do if not solidAt(r, c) then cl:SetItem(r, c, "d") end end
        end
      end
      -- a cell with nothing open (lava aside) in the 3 x 3 round it and no dug cell within reach cells
      local function alone(r, c, reach)
        for dr = -1, 1 do for dc = -1, 1 do
          local id = cl:Cell(r + dr, c + dc)
          if not (solidAt(r + dr, c + dc) or MN.BLOCKS[id].kind == "lava") then return false end
        end end
        for dr = -reach, reach do for dc = -reach, reach do
          if cl:Dug(r + dr, c + dc) then return false end
        end end
        return true
      end
      frames(5)

      ------------------------------------------------ 1. the data: the candle, the burrow, the Seal
      ck(MN.PLACE_BY_KEY.candle.lamp == 4 and MN.PLACE_BY_KEY.lantern.lamp == 5, "a Kobold Candle lights 4 cells, more than the first helmet lamp")
      ck(MN.N.LIGHT[1] == 3 and m:LightRadius() == 3, "the helmet lamp starts at 3")
      local bur = MN.LANDMARK_BY_KEY.burrow
      ck(not bur.lit and bur.candles and #bur.candles == 2, "the burrow has candles, and is not lit from nowhere")
      ck(MN.LANDMARK_BY_KEY.firelord.lit, "the Firelord's Seal glows from its lavafalls")

      ------------------------------------------------ 2. the helmet lamp in a fresh tunnel
      local R0, C0 = 12, -40
      pack(0, R0 + 10, C0 - 17, C0 + 5)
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
          pack(0, oreR + lr + 4, oreC - 17, oreC + 7)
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
          -- (past the helmet lamp's radius its light fades out: a face nearer the cat may take more of it there)
          local dr, dc = r - m.r, c - m.c
          local nearCat = math.sqrt(dr * dr + dc * dc) < lr - U.LIGHT_SOFT + U.LIGHT_FADE + 1.5
          if r > 0 and s.id == 0 and s.known and not s.lit and not nearCat then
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

      ------------------------------------------------ 5b. a natural cave the cat's tunnel opens into is remembered after a /reload
      do
        -- five open cells of a cave in a row (nobody dug them), away from the landmarks and the other scenes
        local function inRoom(r, c)
          for _, lm in ipairs(MN.LANDMARKS) do
            if r >= lm.r - 16 and r <= lm.r + lm.h + 16 and c >= lm.c - 20 and c <= lm.c + lm.w + 20 then return true end
          end
          return false
        end
        -- the rock two cells past the cave's far end, alone, and far from the tunnel: it was never in the lamp's reach
        local function past(r, c)
          for _, o in ipairs({ { -2, 4 }, { 2, 4 }, { -2, 3 }, { 2, 3 }, { 0, 6 } }) do
            if alone(r + o[1], c + o[2], U.MEM_RADIUS + 5) then return r + o[1], c + o[2] end
          end
        end
        local cr, cc, xr, xc
        for r = 10, 200 do
          for c = -400, 400 do
            if not cr and not inRoom(r, c) then
              local ok = true
              for k = 0, 4 do if cl:Cell(r, c + k) ~= 0 then ok = false; break end end
              if ok and not solidAt(r, c - 1) then ok = false end
              -- nothing dug near it (the other scenes, the boosts' shafts)
              for dr = -8, 8 do
                if not ok then break end
                for dc = -12, 12 do if cl:Dug(r + dr, c + dc) then ok = false; break end end
              end
              if ok then xr, xc = past(r, c); if xr then cr, cc = r, c end end
            end
          end
          if cr then break end
        end
        ck(cr ~= nil, "a natural cave to walk into")
        if cr then
          -- a tunnel from the west into it; the cat walks through the cave, then back to the tunnel's far end
          for k = 1, 4 do dig(cr, cc - k) end
          m:Teleport(cr, cc - 4); v.snap = true; frames(3)
          for k = 0, 4 do m:Teleport(cr, cc + k); frames(2) end
          m:Teleport(cr, cc - 4); v.snap = true; frames(3)
          T:TestBoost("mineseenforget")
          v.lookC = 4; v.lookCell = U.SeenKey(m.r, m.c); frames(40)
          local far = slot(cr, cc + 4)
          ck(far and far.known and far.fa <= 1 - U.MEM_OPEN + 0.001, "after a reload the cave the cat walked through is still drawn: " .. tostring(far and far.fa))
          local face
          for _, o in ipairs({ { -1, 4 }, { 1, 4 }, { 0, 5 } }) do
            if not face and solidAt(cr + o[1], cc + o[2]) then face = slot(cr + o[1], cc + o[2]) end
          end
          ck(not face or (face.known and face.fa <= 1 - U.MEM_OPEN + 0.001), "and the rock face beside it")
          ck(xr ~= nil, "some rock past the cave to look at")
          if xr then
            local x = slot(xr, xc)
            ck(x and not x.known and x.fa == 1, "the rock further in stays unseen: " .. tostring(x and x.fa))
          end
          v.lookR, v.lookC = 0, 0
        end
      end

      ------------------------------------------------ 6. daylight comes down open shafts, not through the ground
      do
        m:Teleport(-1, C0 + 20); v.snap = true; v.lookR = 0; frames(6)
        -- a shaft 10 deep, away from every tunnel
        local SC = C0 + 20
        pack(0, 14, SC - 8, SC + 14)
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
        -- daylight goes a little way into a tunnel that opens off the shaft: never darker than the rock round it
        for c = SC - 5, SC - 1 do dig(3, c) end
        v.dirty = true; frames(3)
        local mouth, over, under = slot(3, SC - 1), slot(2, SC - 1), slot(4, SC - 1)
        ck(mouth and mouth.fa <= 0.2 and mouth.fa <= over.fa and mouth.fa <= under.fa, "daylight comes into a side tunnel's mouth: " ..
          tostring(mouth and mouth.fa) .. " " .. tostring(over and over.fa) .. " " .. tostring(under and under.fa))
        local worse = 0
        for c = SC - 5, SC - 1 do
          local t = slot(3, c)
          for _, o in ipairs({ slot(2, c), slot(4, c), slot(3, c - 1) }) do
            if solidAt(o and (v.baseR + o.j) or 0, o and (v.baseC + o.i) or 0) and t.fa > o.fa + 1e-9 then worse = worse + 1 end
          end
        end
        ck(worse == 0, "and the side tunnel is never darker than its rock: " .. worse)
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
        -- the candles light their room and its walls, not the rock over it: from the grass no ore shows above the burrow
        local ceil, over = slot(bur.r - 1, bur.c + c1[2]), slot(bur.r - 2, bur.c + c1[2])
        ck(ceil and ceil.fa == 0 and ceil.lit, "the burrow's ceiling is lit by its candle: " .. tostring(ceil and ceil.fa))
        ck(over and over.fa == 1 and not over.lit, "the rock over it is dark from the grass: " .. tostring(over and over.fa))
        local lit = 0
        for r = 0, bur.r - 2 do
          for c = bur.c - 4, bur.c + bur.w + 4 do
            local t = slot(r, c)
            local dr, dc = r - m.r, c - m.c
            if t and t.lit and r > 0 and dr * dr + dc * dc > lr * lr then lit = lit + 1 end
          end
        end
        ck(lit == 0, "no rock between the grass and the burrow shows its ore: " .. lit)
        -- a ladder hung on a candle's cell hides it, and it stops lighting; a filled cell too
        local n0 = U.nLamps
        local cr, cc = bur.r + c1[1], bur.c + c1[2]
        cl:SetLadder(cr, cc, true); v.dirty = true; frames(3)
        ck(U.nLamps == n0 - 1 and slot(cr, cc).key == U.F_LADDERS * 1000 + T.MINE.LadderKind(T).cell, "a ladder over a candle hides it and its light: " .. U.nLamps)
        cl:SetLadder(cr, cc, false); cl:SetItem(cr, cc, "d"); v.dirty = true; frames(3)
        ck(U.nLamps == n0 - 1, "a candle under Dirt gives no light")
        cl:SetItem(cr, cc, nil); v.dirty = true; frames(3)
        ck(U.nLamps == n0, "and it is back when the cell is clear")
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
        -- a lava cell in the Magma Halls with rock round it, far from every tunnel; the cat a little way off in the dark
        local found
        for r = m.r, m.r + 60 do
          for c = m.c - 200, m.c + 200 do
            local d = MN.BLOCKS[cl:Cell(r, c)]
            if not found and d and d.kind == "lava" and alone(r, c, 6) then found = { r, c } end
          end
          if found then break end
        end
        ck(found ~= nil, "some lava in the Magma Halls")
        if found then
          m:Teleport(found[1], found[2] - (lr + 4)); v.snap = true; frames(2)
          v.lookC = 3; v.lookCell = U.SeenKey(m.r, m.c); frames(60)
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
            if not crystal and cl:Cell(r, c) == gem and alone(r, c, 6) then crystal = { r, c } end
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
        -- a better lamp shows no ore along old tunnels that no lamp lit: what was seen reaches the first lamp's radius
        -- (the cat on the grass, looking down at the tunnel; column C0 - 4 is clear of the shafts the boosts dug)
        m:Teleport(-1, C0 - 4); v.snap = true; frames(3)
        T:TestBoost("mineseenforget")
        v.lookR, v.lookC = R0 + 1, 0; v.lookCell = U.SeenKey(m.r, m.c); frames(40)
        local near, far = slot(R0 + U.MEM_RADIUS, C0 - 4), slot(R0 + U.MEM_RADIUS + 2, C0 - 4)
        ck(U.MEM_RADIUS == MN.N.LIGHT[1] and near and near.known, "the rock 3 cells from an old tunnel was seen")
        ck(far and not far.known and not far.lit and far.fa == 1, "a better lamp does not show the rock 5 cells from it: " .. tostring(far and far.fa))
        v.lookR, v.lookC = 0, 0
        m:Teleport(R0, C0 - 12); v.snap = true; frames(6)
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
