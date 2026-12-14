# 1.9.1 the mine redesign, M1 (UI_Mine.lua, MineGen.lua, tools/make_mine_art.py): the background and the water.
#   - the scrolling bug: the back wall is locked to the cells (1:1), the next layer's wall at a border too, and the
#     sky sits on the grass line every frame (1.9.0 pinned the sky to the grid and re-pinned it only when a new cell
#     came into view, so it slid up to 40 px with the cells and snapped back)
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
      T:TestBoost("mineopen")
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

      ------------------------------------------------ 1. the scrolling bug
      do
        local wall, wall2, sky = spy(v.wall), spy(v.wall2), spy(v.sky)
        -- a cat walking along the grass: the sky's bottom stays on the grass line, the wall's texel under a cell never moves
        m:Teleport(-1, 10); v.snap = true
        for _ = 1, 3 do frame(0.05) end
        local worst, skyOff, n = 0, 0, 0
        local function wallDrift(rec, x0, y0)
          -- the world pixel at the texture's top left, against where the texture's top left is in the world
          local W = U.WALL_PX
          local du = (rec.tc[1] * W - x0) % W
          local dv = (rec.tc[3] * W - y0) % W
          du = math.min(du, W - du); dv = math.min(dv, W - dv)
          return math.max(du, dv)
        end
        m:Press(-1, 22, "left"); m:Release()
        for _ = 1, 80 do
          frame(0.033)
          n = n + 1
          worst = math.max(worst, wallDrift(wall, v.camC * CELL, v.camR * CELL))
          if v.camR < 0 then
            -- the sky's bottom: on the grass line (camR rows above the field's top), across the whole field
            skyOff = math.max(skyOff, math.abs(sky.y - v.camR * CELL), math.abs((sky.x or 0)), math.abs(sky.w - U.FIELD_W))
          end
        end
        ck(m.c == 22, "the cat walked along the grass: " .. m.c)
        ck(worst < 1e-6, "the back wall is locked to the cells: drift " .. worst)
        ck(sky.rel == v.field and skyOff < 1e-6 and v.sky:IsShown(), "the sky sits on the grass line every frame: " .. skyOff)
        -- under the grass the sky goes
        m:Teleport(30, 10); cl:SetDug(30, 10, true); v.snap = true
        for _ = 1, 3 do frame(0.05) end
        ck(not v.sky:IsShown(), "no sky underground")
        -- a layer border in view: the next layer's wall is locked to the world too (its texel at the grid's first
        -- column and the layer's top row)
        local nb = MN.Layer(2)
        m:Teleport(nb.top - 4, 10); v.snap = true
        local w2 = 0
        for k = 1, 40 do
          if k == 2 then m:Press(nb.top - 4, 20, "left"); m:Release() end
          if k == 3 then for c = 10, 20 do cl:SetDug(nb.top - 4, c, true) end; m:Press(nb.top - 4, 20, "left"); m:Release() end
          frame(0.033)
          if v.wall2:IsShown() then w2 = math.max(w2, wallDrift(wall2, v.baseC * CELL, nb.top * CELL)) end
        end
        ck(v.wall2:IsShown() and w2 < 1e-6, "the next layer's wall is locked to the cells: " .. w2)
      end

      if #fails > 0 then return table.concat(fails, "\n") end
      return "ok"
    '''.replace("SEEDVAL", str(seed)))
    assert r == "ok", "mine backdrop:\n" + str(r)
    print("mine backdrop section (the wall locked to the cells, the sky on the grass line): all checks passed")
