-- TapCatForever: Deepdelve's living mine on screen (1.8.0, milestone M3). DeepdelveHazards.lua and
-- DeepdelveCreatures.lua decide everything; this file only draws it and reads their events:
--   creatures (creatures.tga, two frames each, flipped by facing), the hammers they throw, falling
--   rock, the "!" over a creature winding up, the liquids' two-frame animation (water, lava and gas
--   are drawn by the cell slots' base layer from liquid.tga, see UD.BaseLook), the hazard tells
--   (drips under dripping rock, green motes over firedamp, embers over hot rock), creaking rock
--   shaking and trickling dust, the gas fuse fizzing, and the floats, particles and shakes of every
--   new event.
-- Everything here rides on v.gridFx (never on v.grid, whose 768 cell textures are the cell pool),
-- from small pools made once: 8 creatures, 4 marks, 4 hammers, 4 falling blocks.
local ADDON, TCF = ...
local floor, min, max, abs = math.floor, math.min, math.max, math.abs
local sin, pi, random = math.sin, math.pi, math.random

TCF.UI = TCF.UI or {}
local UD = TCF.UI.DD or {}
TCF.UI.DD = UD

local CELL, COLS, SROWS = 40, 16, 12
local MOBS_N, MARKS_N, HAMMERS_N, FALLS_N = 8, 4, 4, 4
-- a creature's size on screen (px) and whether it hangs in the air (drawn by its centre)
UD.MOB_SIZE = { kobold = 44, geomancer = 44, bat = 36, ambusher = 50, taskmaster = 50, lavaspawn = 44,
                anvilrage = 52, demolitionist = 48, fireguard = 48, lavaelem = 58, surger = 54, firesworn = 40, giant = 78 }
UD.LIQ_FRAME = 0.4    -- seconds a liquid frame
UD.TELL_EVERY = 0.3   -- seconds between hazard tell particles

local MOB_TC
local function mobTC(i)
  if not MOB_TC then
    MOB_TC = {}
    -- creatures.tga: 8 x 8 cells of 64 px (M8: the Sons of Flame from cell 32)
    for k = 0, 63 do MOB_TC[k] = UD.CellCoords(k, 8, 8, 64) end
  end
  return MOB_TC[i] or MOB_TC[0]
end
UD.MobTC = mobTC

---------------------------------------------------------------- the pools (made once, with the playfield)
function UD.BuildWorld(v)
  local fx = v.gridFx
  local ART = UD.ART
  v.mobTex = {}
  for i = 1, MOBS_N do
    local t = fx:CreateTexture(nil, "ARTWORK", nil, 2); t:SetTexture(ART .. "creatures"); t:SetSize(44, 44); t:Hide()
    v.mobTex[i] = t
  end
  v.marks = {}
  for i = 1, MARKS_N do
    local t = fx:CreateTexture(nil, "ARTWORK", nil, 4); t:SetTexture(ART .. "props")
    local tc = UD.PROP_TC.warn; t:SetTexCoord(tc[1], tc[2], tc[3], tc[4]); t:SetSize(22, 22); t:Hide()
    v.marks[i] = t
  end
  v.hamTex = {}
  for i = 1, HAMMERS_N do
    local t = fx:CreateTexture(nil, "ARTWORK", nil, 3); t:SetTexture(ART .. "creatures")
    local tc = mobTC(TCF.DD.MOB_ART.hammer); t:SetTexCoord(tc[1], tc[2], tc[3], tc[4]); t:SetSize(30, 30); t:Hide()
    v.hamTex[i] = t
  end
  v.fallTex = {}
  for i = 1, FALLS_N do
    local t = fx:CreateTexture(nil, "ARTWORK", nil, 1); t:SetSize(CELL, CELL); t:Hide()
    v.fallTex[i] = { t = t }
  end
  v.mobHit = setmetatable({}, { __mode = "k" })
  v.wobbled = {}
end

-- a new dive (or none): everything hidden, the clocks back to zero
function UD.ClearWorld(v)
  if not v.mobTex then return end
  for _, t in ipairs(v.mobTex) do t:Hide() end
  for _, t in ipairs(v.marks) do t:Hide() end
  for _, t in ipairs(v.hamTex) do t:Hide() end
  for _, f in ipairs(v.fallTex) do f.t:Hide() end
  UD.Unwobble(v, nil)
  v.liqT, v.liqF, v.tellT, v.creakT, v.fuseT = 0, 0, 0, 0, 0
  v.mobHit = setmetatable({}, { __mode = "k" })
end

---------------------------------------------------------------- reading the dive for drawing
-- how much of a cell's light shows a thing drawn over the fog (nil: hidden)
local SHOW = { lit = 1, dim = 0.55, seen = 0.3 }
local function shown(d, r, c)
  if r < 0 then return 1 end
  return SHOW[d:LightAt(r, c)]
end

-- a creature's drawn place (fractional while it moves): x of its centre, y of its feet (grid px, y down)
function UD.MobPos(d, m, base)
  local acc = (d.stepper and not d.paused and not d.done) and d.stepper.acc or 0
  local p = 1
  if (m.md or 0) > 0 then p = min(1, ((m.mt or 0) + acc) / m.md) end
  local r = m.fr + (m.r - m.fr) * p
  local c = m.fc + (m.c - m.fc) * p
  -- a 2 x 2 creature (the Molten Giant) stands over its cell and the one to its right
  return (c + ((m.def and m.def.span) or 1) / 2) * CELL, (r + 1 - base) * CELL, r, c
end

-- the cell of creature art to show now
function UD.MobFrame(m, t)
  local def = m.def
  local f = def.frame or 0
  if def.kind == "thrower" then return f + ((m.state == "windup" or m.state == "again") and 1 or 0) end
  -- (M7) a Surger glowing or charging, a Giant awake, a Demolitionist with its charge out
  if def.kind == "charger" then return f + ((m.state == "glow" or m.state == "charge") and 1 or 0) end
  if def.kind == "giant" then return f + ((m.state == "wake" or m.state == "stomp") and 1 or 0) end
  if def.kind == "sapper" then return f + (((m.flee or 0) > 0) and 1 or 0) end
  if def.kind == "caster" then return f + ((m.state == "glow") and 1 or 0) end
  if def.kind == "flyer" then return f + (floor(t * 8 + m.id) % 2) end
  if def.kind == "chaser" then return f + (floor(t * 3 + m.id) % 2) end
  -- walkers step while they move
  if (m.md or 0) > 0 then return f + (floor(t * 6) % 2) end
  return f
end

---------------------------------------------------------------- creaking rock shakes (its slot moves a pixel)
function UD.Unwobble(v, keep)
  for s in pairs(v.wobbled or {}) do
    if not (keep and keep[s]) then
      s.base:SetPoint("TOPLEFT", v.grid, "TOPLEFT", s.x, s.y)
      s.crack:SetPoint("TOPLEFT", v.grid, "TOPLEFT", s.x, s.y)
      v.wobbled[s] = nil
    end
  end
end

local function slotAt(v, r, c)
  local j = r - (v.baseRow or 0)
  if j < 0 or j >= SROWS then return nil end
  return v.slots[j * COLS + c + 1]
end

---------------------------------------------------------------- one rendered frame of the living mine
-- particle options made once (Emit only reads them; the creak dust's colour is set before each use)
local O_DUST = { size = 0.45, power = 0.3 }
local O_DRIP = { angle = -math.pi / 2, spread = 0.2, power = 0.15, size = 0.8, color = { 0.55, 0.8, 1 } }
local O_MOTE = { color = { 0.55, 1, 0.4 } }
local O_EMBER = { power = 0.6 }
local O_FUSE = { power = 0.5 }

function UD.RenderWorld(d, e, base)
  local v = UD.v
  if not v.mobTex then return end
  local t = v.t or 0
  local grid = v.grid
  local acc = (d.stepper and not d.paused and not d.done) and d.stepper.acc or 0
  -- creatures
  local k, mk = 0, 0
  for _, m in ipairs(d.mobs or {}) do
    if m.alive and k < MOBS_N then
      local x, yb, rf = UD.MobPos(d, m, base)
      local rr = floor(rf + 0.5)
      if rr - base >= -1 and rr - base <= SROWS then
        local a = shown(d, rr, floor(m.c))
        if a then
          k = k + 1
          local tex = v.mobTex[k]
          local size = UD.MOB_SIZE[m.key] or 44
          local tc = mobTC(UD.MobFrame(m, t))
          if (m.face or 1) < 0 then tex:SetTexCoord(tc[2], tc[1], tc[3], tc[4]) else tex:SetTexCoord(tc[1], tc[2], tc[3], tc[4]) end
          tex:SetSize(size, size)
          tex:ClearAllPoints()
          if m.def.fly then
            tex:SetPoint("CENTER", grid, "TOPLEFT", x, -(yb - CELL / 2) + sin(t * 6 + m.id) * 4)
          else
            tex:SetPoint("BOTTOM", grid, "TOPLEFT", x, -yb + 1)
          end
          -- a bonk flashes it red; a Geomancer casting glows purple; a Lava Spawn out of lava dims as it fizzles
          local hit = v.mobHit[m]
          if hit and t - hit < 0.15 then tex:SetVertexColor(1, 0.45, 0.4)
          elseif m.state == "glow" and m.def.fire then local g = 0.5 + 0.5 * sin(t * 24); tex:SetVertexColor(1, 0.75 + 0.25 * g, 0.4 + 0.5 * g)
          elseif m.state == "glow" then local g = 0.5 + 0.5 * sin(t * 18); tex:SetVertexColor(0.8 + 0.2 * g, 0.6 + 0.2 * g, 1)
          else tex:SetVertexColor(1, 1, 1) end
          if m.def.fizzle and (m.out or 0) > 0 then a = a * max(0.35, 1 - (m.out / m.def.fizzle) * 0.65) end
          tex:SetAlpha(a)
          tex:Show()
          -- the "!" over a creature about to throw
          if m.state == "windup" and mk < MARKS_N then
            mk = mk + 1
            local mt = v.marks[mk]
            mt:ClearAllPoints(); mt:SetPoint("BOTTOM", tex, "TOP", 0, -2 + abs(sin(t * 10)) * 4); mt:Show()
          end
        end
      end
    end
  end
  for i = k + 1, MOBS_N do v.mobTex[i]:Hide() end
  for i = mk + 1, MARKS_N do v.marks[i]:Hide() end
  -- hammers in flight (they spin)
  local DD = TCF.DD
  k = 0
  for _, h in ipairs(d.hammers or {}) do
    if k < HAMMERS_N and h.r - base >= -1 and h.r - base <= SROWS then
      k = k + 1
      local tex = v.hamTex[k]
      local x = h.x + h.dir * DD.N.HAMMER_SPEED * acc
      tex:ClearAllPoints(); tex:SetPoint("CENTER", grid, "TOPLEFT", x * CELL + CELL / 2, -(h.r - base) * CELL - CELL / 2)
      if tex.SetRotation then tex:SetRotation(-h.dir * t * 14) end
      tex:SetAlpha(shown(d, h.r, floor(h.x + 0.5)) or 0.3)
      tex:Show()
    end
  end
  for i = k + 1, HAMMERS_N do v.hamTex[i]:Hide() end
  -- falling rock (drawn a little ahead by the clock's leftover time, never into the floor)
  k = 0
  for _, f in ipairs(d.falls or {}) do
    if k < FALLS_N then
      local top = floor(f.y + 1e-9)
      local y = f.y
      if d:Open(top + 1, f.c) then y = min(top + 1, y + acc / DD.N.ROCK_FALL) end
      if y - base >= -1 and y - base <= SROWS then
        k = k + 1
        local s = v.fallTex[k]
        local key, file, tc, tint = UD.BaseLook(d, top, f.c, f.id, "lit")
        if key then
          if s.file ~= file then s.t:SetTexture(UD.ART .. file); s.file = file end
          s.t:SetTexCoord(tc[1], tc[2], tc[3], tc[4])
          if tint then s.t:SetVertexColor(tint[1], tint[2], tint[3]) else s.t:SetVertexColor(1, 1, 1) end
          s.t:ClearAllPoints(); s.t:SetPoint("TOPLEFT", grid, "TOPLEFT", f.c * CELL, -(y - base) * CELL)
          s.t:SetAlpha(shown(d, top, f.c) or 0.3)
          s.t:Show()
        else k = k - 1 end
      end
    end
  end
  for i = k + 1, FALLS_N do v.fallTex[i].t:Hide() end
  -- creaking rock: its slot shakes and dust trickles out under it
  local keep = v.keep
  if not keep then keep = {}; v.keep = keep end
  v.creakT = (v.creakT or 0) - e
  local dust = v.creakT <= 0
  if dust then v.creakT = 0.12 end
  for _, cr in ipairs(d.creaks or {}) do
    local s = slotAt(v, cr.r, cr.c)
    if s then
      keep[s] = true
      v.wobbled[s] = true
      local dx = ((t * 40) % 2 < 1) and 1 or -1
      s.base:SetPoint("TOPLEFT", grid, "TOPLEFT", s.x + dx, s.y)
      s.crack:SetPoint("TOPLEFT", grid, "TOPLEFT", s.x + dx, s.y)
      if dust then
        local x, y = UD.CellXY(cr.r, cr.c)
        local def = DD.BLOCKS[cr.id]
        O_DUST.color = def and def.tint
        v.P:Emit(x + random(-12, 12), y + CELL / 2, 1, "dust", O_DUST)
      end
    end
  end
  UD.Unwobble(v, keep)
  for s in pairs(keep) do keep[s] = nil end
  -- the liquids' two frames
  v.liqT = (v.liqT or 0) + e
  if v.liqT >= UD.LIQ_FRAME then v.liqT = v.liqT - UD.LIQ_FRAME; v.liqF = 1 - (v.liqF or 0) end
  local lf = v.liqF or 0
  local LIQ = UD.LIQ_TC
  for _, s in ipairs(v.liqSlots or {}) do
    if s.liq and s.lf ~= lf then
      s.lf = lf
      local q = LIQ[s.liq + lf]
      s.base:SetTexCoord(q[1], q[2], q[3], q[4])
    end
  end
  -- hazard tells: drips under dripping rock, green motes over firedamp, embers over hot rock
  v.tellT = (v.tellT or 0) - e
  if v.tellT <= 0 then
    v.tellT = UD.TELL_EVERY
    local n = 0
    for _, s in ipairs(v.glints or {}) do
      local g = s.gl
      if g and g ~= "ore" and n < 4 and random() < 0.45 then
        n = n + 1
        local x, y = s.x + CELL / 2 + random(-12, 12), (s.gr - base) * CELL
        if g == "water" then
          v.P:Emit(x, y + CELL - 2, 1, "drops", O_DRIP)
        elseif g == "gas" then
          v.P:Emit(x, y + 6, 1, "pollen", O_MOTE)
        else
          v.P:Emit(x, y + 6, 1, "embers", O_EMBER)
        end
      end
    end
  end
  -- the fuse fizzes
  if d.fuse then
    v.fuseT = (v.fuseT or 0) - e
    if v.fuseT <= 0 then
      v.fuseT = 0.08
      local x, y = UD.CellXY(d.fuse.r, d.fuse.c)
      v.P:Emit(x + random(-8, 8), y - 6, 2, "sparks", O_FUSE)
    end
  end
end

---------------------------------------------------------------- the events
local GOLDC, GREY = { 1, 0.85, 0.3 }, { 0.8, 0.8, 0.8 }
local WATER, GAS, LAVA, CANDLE = { 0.5, 0.78, 1 }, { 0.55, 1, 0.4 }, { 1, 0.55, 0.2 }, { 1, 0.78, 0.4 }
local function tintOf(id) local def = TCF.DD.BLOCKS[id]; return def and def.tint or GREY end
local function shake(kind, secs) UD.Kick(UD.SHAKE[kind], secs) end

local ON = UD.ON or {}
UD.ON = ON
ON.creak = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y + CELL / 2, 3, "dust", { color = tintOf(ev.block), size = 0.6 })
  if not ev.chain then shake("small", 0.25) end
end
ON.rockFall = function(v, d, ev) v.dirty = true end
ON.rockLand = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y + CELL / 2 - 4, 6, "dust", { color = tintOf(ev.block) })
  v.P:Emit(x, y + CELL / 2 - 4, 4, "chips", { color = tintOf(ev.block), spread = 2.6 })
  shake("medium", 0.25)
  v.dirty = true
  UD.Sound("click")
end
ON.shatter = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 8, "chips", { color = tintOf(ev.block), spread = 2 * pi })
  v.P:Emit(x, y, 5, "dust", { color = tintOf(ev.block) })
  v.dirty = true
end
ON.release = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  if ev.k == "water" then
    v.P:Emit(x, y, 10, "drops", { color = WATER })
    UD.Float("Water", ev.r, ev.c, WATER)
  elseif ev.k == "gas" then
    v.P:Emit(x, y, 8, "pollen", { color = GAS })
    UD.Float("Firedamp", ev.r, ev.c, GAS)
  else
    v.P:Emit(x, y, 10, "embers", { power = 1.5 })
    v.P:Emit(x, y, 4, "sparks")
    UD.Float("Lava", ev.r, ev.c, LAVA)
    shake("small", 0.2)
  end
  v.dirty = true
end
ON.drain = function(v, d, ev) v.dirty = true end
ON.gasFade = function(v, d, ev) v.dirty = true end
ON.cool = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 4, "steam")
  v.dirty = true
end
ON.obsidian = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 5, "steam"); v.P:Emit(x, y, 6, "sparkle", { color = { 0.75, 0.6, 1 } })
  UD.Float("Obsidian", ev.r, ev.c, { 0.8, 0.65, 1 }, true)
  v.cat:SetFaceFor("sparkle", 1.5)
  v.dirty = true
  UD.Sound("rare")
end
ON.fuse = function(v, d, ev)
  UD.Float("The gas is lit. Step out", ev.r, ev.c, LAVA, true)
  v.cat:SetFaceFor("focus", 2.2)
  v.fuseT = 0
end
ON.blast = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 1, "ring", { color = { 1, 0.7, 0.3 } })
  v.P:Emit(x, y, 12, "dust", { color = { 0.5, 0.45, 0.4 }, power = 2 })
  v.P:Emit(x, y, 10, "embers", { power = 3 })
  v.P:Emit(x, y, 8, "chips", { color = GREY, spread = 2 * pi, power = 1.4 })
  shake("large", 0.45)
  v.dirty = true
  UD.Sound("click")
end
ON.oreDrop = function(v, d, ev) v.dirty = true end
ON.hop = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y + 14, 4, "embers")
end
ON.warded = function(v, d, ev) UD.Float("Fire Ward", d.cat.r, d.cat.c, { 0.55, 0.85, 1 }, true) end
ON.mobArrive = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  if ev.mob and ev.mob.def.fire then v.P:Emit(x, y, 6, "embers", { power = 1.2 })
  else v.P:Emit(x, y + 10, 4, "dust", { color = { 0.6, 0.55, 0.5 } }) end
end
ON.steal = function(v, d, ev)
  UD.Float(ev.shout or "Stolen", ev.r, ev.c, CANDLE, true)
  local x, y = UD.CellXY(ev.r, ev.c)
  local fx, fy = UD.FieldToRoot(x, y)
  local def = TCF.DD.BLOCKS[ev.block] or {}
  if UD.PouchTarget and ev.block then
    local tx, ty = UD.PouchTarget(def.ore)
    UD.Fly(UD.BlockIcon(ev.block), tx, ty, fx, fy)
  end
  v.cat:SetFaceFor("focus", 1.2)
  v.panelT = 0
end
ON.cast = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y - 10, 6, "sparkle", { color = { 0.75, 0.5, 1 }, size = 0.7 })
end
ON.gravel = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 6, "dust", { color = { 0.6, 0.57, 0.52 } })
  v.P:Emit(x, y, 4, "sparkle", { color = { 0.75, 0.5, 1 }, size = 0.5 })
  v.dirty = true
end
ON.windup = function(v, d, ev) end
ON.throw = function(v, d, ev) UD.Sound("click") end
ON.clang = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x + 14, y, 5, "sparks")
end
ON.hammerHit = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 6, "sparks")
end
ON.bonk = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y - 8, 4, "sparkle", { size = 0.6 })
  if ev.mob then v.mobHit[ev.mob] = v.t or 0 end
  v.cat:Tap((d.cat.face or 1) > 0 and "R" or "L")
  v.cat:SetFaceFor("focus", 0.5)
  UD.Sound("click")
end
ON.miss = function(v, d, ev) UD.Float("Missed", ev.r, ev.c, GREY) end
ON.mobKO = function(v, d, ev)
  local m = ev.mob
  local x, y = UD.CellXY(ev.r, ev.c)
  if ev.why == "lava" or ev.why == "fizzle" then
    v.P:Emit(x, y, 4, "steam"); v.P:Emit(x, y, 5, "embers")
    if ev.why == "fizzle" and m then UD.Float(m.name .. " fizzles out", ev.r, ev.c, GREY) end
    return
  end
  v.P:Emit(x, y - 6, 8, "sparkle", { color = { 1, 0.9, 0.5 } })
  v.P:Emit(x, y, 1, "ring")
  if ev.why == "water" then v.P:Emit(x, y, 6, "drops", { color = WATER }) end
  if (ev.glim or 0) > 0 then UD.Float("+" .. ev.glim, ev.r, ev.c, GOLDC) end
  if ev.candle then
    UD.Float(string.format("Kobold Candle: +%d s oil", ev.candle), d.cat.r, d.cat.c, CANDLE, true)
    UD.Bounce("oil")
  end
  if ev.back and UD.PouchTarget then
    local def = TCF.DD.BLOCKS[ev.back] or {}
    local fx, fy = UD.FieldToRoot(x, y)
    local tx, ty = UD.PouchTarget(def.ore)
    UD.Fly(UD.BlockIcon(ev.back), fx, fy, tx, ty, function() UD.Bounce(def.ore); UD.Sound("loot") end)
  end
  v.cat:SetFaceFor("happy", 1.2)
  v.dirty = true
  v.panelT = 0
  UD.Sound("loot")
end
