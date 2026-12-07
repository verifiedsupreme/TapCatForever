-- TapCatForever: the profession mini-games' shared scene kit (1.8.0). ProfGames.lua holds the rules;
-- this file only draws. Every piece is pooled and made once: nothing here creates frames or
-- textures while a game runs, after its first use.
--
-- API (TCF.UI.PG, called UPG below; x and y are from the TOP LEFT of the parent, y down, in the
-- parent's own units, like the cells of a playfield)
--   Takeover (a view that covers the whole window like the Casino; UI_Window.lua places it)
--     UPG.Takeover(win, opts) -> view     opts: key, title, sub, icon, homeTab (default the
--                                          Professions tab), backText, onOpen(view), onClose(view),
--                                          canClose(view) -> ok, onLayout(view, mode, k)
--       view.sign   the sign plate where the profile cat's stage starts (316 x 60), with the
--                   game's icon, title and sub on the left and view.back (the Back button) on it
--       view.top    the 870 x 26 strip under the sign line, all of it free (a tab row)
--       view.area   the 870 x 456 game area (TCF.CASINO_AREA), (9, -32) from the view's top left
--       view:Open() view:Close() view:IsOpen()   (the window shows it while its home tab is chosen,
--                   and hides that tab's page under it, so the page's OnUpdate stops)
--   Cursor
--     UPG.CursorIn(frame) -> x, y, inside           (GetCursorPosition / effective scale - left/top)
--     UPG.CursorCell(frame, cellW, cellH, camX, camY) -> col, row, inside, x, y (0-based cells,
--                                                    camera offsets in cells)
--   Drawing helpers
--     UPG.Clip(frame) -> true when the client can clip children (SetClipsChildren)
--     UPG.Level(frame, parent, plus)   UPG.Ease.out/inOut/back(p)   UPG.ART (Art\profgames\)
--     UPG.AtlasCoords(cell) -> l, r, t, b for the particle atlas (half a texel inset)
--   Pools (each has :Update(elapsed) and :Clear(); call Update from the view's OnUpdate)
--     UPG.Particles(parent, { max = 64, level = 40 }) -> P
--       P:Emit(x, y, n, preset, o) -> emitted    preset: a UPG.PRESETS name or a spec table;
--         o overrides: color {r,g,b}, power (speed x), angle (radians, 0 = right, pi/2 = up),
--         spread, size (x), life (x). Presets: coins, sparkle, chips, dust, sparks, embers,
--         petals, leaves, pollen, drops, steam, shards, threads, ring
--       P:Live() -> particles alive now (never more than max: the oldest is reused)
--     UPG.Floats(parent, { max = 8, level = 45 }) -> F   F:Add(text, x, y, color, big)
--     UPG.Banner(parent, w, h) -> B   B:Play(text, sub, color)  (pops in, holds, fades)
--     UPG.Shaker() -> S   S:Kick(amount, secs), S:Update(e) -> dx, dy
--     UPG.Overlay(parent, { w, h, title, dim = 0.55, onClose }) -> O   O:Open() O:Close()   O.boxScale (default 1)
--       O.content (w x h frame for a game inside a game, like the geode)
--     UPG.ChargePips(parent, source, opts) -> widget   source: a game key or fn() -> n, max, nextIn
--       opts (all optional): full (the label when every charge is ready, "All Fresh"), tip = fn(tt)
--       (the game's own tooltip instead of the Fresh rounds one). More than max stored shows every one.
--     UPG.GradeStamp(parent, size) -> stamp      stamp:Play(gradeRow, particles)
--   Loop
--     UPG.Driver(frame, { step = 0.05, max = 4, onStep = fn(dt), onRender = fn(elapsed) })
--       a fixed-step logic clock (TCF.PG.NewStepper) plus a render call, on the frame's OnUpdate
--       (which only runs while the frame is shown)
--   The Professions page (UI_Professions.lua calls these while it builds the page)
--     UPG.Header(page, win)          the header's extras (TCF.UI.PROF_HEADER) and page.headerCrowded
--     UPG.HeaderRow(page) -> x, goldX where the header's own buttons end and the Trade Gold starts
--     UPG.ProfCards(page, win, views) each mini-game's card in its own profession's view
--       (TCF.UI.PROF_CARDS, UPG.CARD_SLOTS; page.cardsRefresh, page.gameCards, page.gameCard)
--     UPG.CardFor(slot, prof, fam) -> def, "play" | "practice"   UPG.CardCharges(key, noun) -> text, ready
--   Test tools: UPG.KitPreview() opens a playground of the kit on the Professions tab (test mode).
local ADDON, TCF = ...
local floor, min, max, random = math.floor, math.min, math.max, math.random
local sin, cos, pi = math.sin, math.cos, math.pi

TCF.UI = TCF.UI or {}
local UPG = TCF.UI.PG or {}
TCF.UI.PG = UPG
TCF.TAKEOVERS = TCF.TAKEOVERS or {}
local ART = TCF.ART_PATH .. "profgames\\"
UPG.ART = ART

local function level(f, parent, plus)
  if f.SetFrameLevel and parent and parent.GetFrameLevel then pcall(f.SetFrameLevel, f, (parent:GetFrameLevel() or 1) + plus) end
end
UPG.Level = level
UPG.Ease = {
  out = function(p) return 1 - (1 - p) ^ 3 end,
  inOut = function(p) return p < 0.5 and 4 * p ^ 3 or 1 - (-2 * p + 2) ^ 3 / 2 end,
  back = function(p) local c = 1.70158; return 1 + (c + 1) * (p - 1) ^ 3 + c * (p - 1) ^ 2 end,
}

---------------------------------------------------------------- cursor
function UPG.CursorIn(frame)
  if not (frame and GetCursorPosition) then return nil end
  local cx, cy = GetCursorPosition()
  local sc = frame.GetEffectiveScale and frame:GetEffectiveScale() or 1
  local l = frame.GetLeft and frame:GetLeft()
  local t = frame.GetTop and frame:GetTop()
  if type(cx) ~= "number" or type(cy) ~= "number" or type(l) ~= "number" or type(t) ~= "number" or not sc or sc <= 0 then return nil end
  local x, y = cx / sc - l, t - cy / sc
  local w, h = frame:GetWidth() or 0, frame:GetHeight() or 0
  return x, y, (x >= 0 and y >= 0 and x < w and y < h)
end
function UPG.CursorCell(frame, cw, ch, camX, camY)
  local x, y, inside = UPG.CursorIn(frame)
  if not x then return nil end
  return floor(x / cw + (camX or 0)), floor(y / ch + (camY or 0)), inside, x, y
end

function UPG.Clip(frame)
  if frame and frame.SetClipsChildren then
    local ok = pcall(frame.SetClipsChildren, frame, true)
    return ok
  end
  return false
end

---------------------------------------------------------------- the particle atlas (256 x 64, 32 px cells)
local CELLS = { chip1 = 0, chip2 = 1, chip3 = 2, dust1 = 3, dust2 = 4, spark = 5, ember = 6, star = 7,
                petal = 8, leaf = 9, pollen = 10, drop = 11, steam = 12, shard = 13, thread = 14, coin = 15 }
UPG.CELLS = CELLS
function UPG.AtlasCoords(cell)
  local i = type(cell) == "number" and cell or CELLS[cell] or 0
  local c, r = i % 8, floor(i / 8)
  local hu, hv = 0.5 / 256, 0.5 / 64
  return c / 8 + hu, (c + 1) / 8 - hu, r / 2 + hv, (r + 1) / 2 - hv
end

-- size, speed, life: {lo, hi}; angle: radians (pi/2 = up); gravity: px/s^2 down; drag: speed lost a
-- second (0-1 range per second); grow: size at the end of life (x); fade: when the fade-out starts
-- (fraction of life); wobble: sideways sway px/s; blend "ADD" for glows
local UP = pi / 2
UPG.PRESETS = {
  coins   = { cells = { "coin" }, size = { 14, 22 }, speed = { 220, 460 }, angle = UP, spread = 2.0, gravity = 950, life = { 1.1, 1.8 }, spin = 6 },
  sparkle = { cells = { "star" }, size = { 12, 26 }, speed = { 60, 200 }, spread = 2 * pi, drag = 2.5, life = { 0.5, 0.9 }, grow = 0.3, spin = 3, blend = "ADD" },
  chips   = { cells = { "chip1", "chip2", "chip3" }, size = { 6, 12 }, speed = { 120, 260 }, angle = UP, spread = 2.4, gravity = 900, life = { 0.55, 0.95 }, spin = 10 },
  dust    = { cells = { "dust1", "dust2" }, size = { 18, 32 }, speed = { 20, 60 }, spread = 2 * pi, gravity = -20, drag = 1.5, life = { 0.6, 1.0 }, alpha = 0.6, grow = 1.7, fade = 0.3 },
  sparks  = { cells = { "spark" }, size = { 8, 14 }, speed = { 200, 380 }, angle = UP, spread = 2.6, gravity = 600, life = { 0.25, 0.5 }, blend = "ADD", grow = 0.4 },
  embers  = { cells = { "ember" }, size = { 6, 12 }, speed = { 30, 90 }, angle = UP, spread = 1.2, gravity = -60, life = { 1.0, 1.8 }, blend = "ADD", wobble = 30 },
  petals  = { cells = { "petal" }, size = { 10, 16 }, speed = { 40, 120 }, angle = UP, spread = 2.4, gravity = 120, drag = 1.2, life = { 1.2, 2.0 }, spin = 4, wobble = 40 },
  leaves  = { cells = { "leaf" }, size = { 10, 16 }, speed = { 40, 120 }, angle = UP, spread = 2.4, gravity = 120, drag = 1.2, life = { 1.2, 2.0 }, spin = 4, wobble = 40 },
  pollen  = { cells = { "pollen" }, size = { 6, 10 }, speed = { 10, 50 }, spread = 2 * pi, gravity = -10, life = { 0.8, 1.5 }, blend = "ADD", wobble = 20 },
  drops   = { cells = { "drop" }, size = { 6, 10 }, speed = { 100, 220 }, angle = UP, spread = 1.6, gravity = 900, life = { 0.45, 0.8 } },
  steam   = { cells = { "steam" }, size = { 20, 34 }, speed = { 20, 50 }, angle = UP, spread = 0.8, gravity = -40, life = { 1.0, 1.6 }, alpha = 0.5, grow = 1.8, fade = 0.2, wobble = 15 },
  shards  = { cells = { "shard" }, size = { 8, 16 }, speed = { 150, 300 }, spread = 2 * pi, gravity = 700, life = { 0.6, 1.0 }, spin = 8 },
  threads = { cells = { "thread" }, size = { 10, 16 }, speed = { 60, 160 }, angle = UP, spread = 2.0, gravity = 300, drag = 0.8, life = { 0.8, 1.3 }, spin = 5 },
  ring    = { tex = "ring", size = { 16, 16 }, speed = { 0, 0 }, life = { 0.4, 0.4 }, grow = 7, fade = 0.1, blend = "ADD", alpha = 0.9 },
}

local function rnd(r, k) if type(r) ~= "table" then return (r or 0) * (k or 1) end return (r[1] + (r[2] - r[1]) * random()) * (k or 1) end

function UPG.Particles(parent, opts)
  opts = opts or {}
  local layer = CreateFrame("Frame", nil, parent)
  layer:SetAllPoints()
  level(layer, parent, opts.level or 40)
  local P = { live = {}, pool = {}, layer = layer, max = opts.max or 64, made = 0 }
  local function take(self)
    local p = table.remove(self.pool)
    if p then return p end
    if self.made < self.max then
      self.made = self.made + 1
      return { t = layer:CreateTexture(nil, "OVERLAY") }
    end
    p = table.remove(self.live, 1)   -- every texture is busy: reuse the oldest
    return p
  end
  function P:Emit(x, y, n, preset, o)
    local spec = type(preset) == "table" and preset or UPG.PRESETS[preset] or UPG.PRESETS.sparkle
    o = o or {}
    local count = 0
    for _ = 1, max(0, floor(n or 1)) do
      local p = take(self)
      if not p then break end
      local t = p.t
      if spec.tex then
        t:SetTexture(ART .. spec.tex); t:SetTexCoord(0, 1, 0, 1)
      else
        t:SetTexture(ART .. "particles")
        local cells = spec.cells
        t:SetTexCoord(UPG.AtlasCoords(cells[random(1, #cells)]))
      end
      if t.SetBlendMode then t:SetBlendMode(spec.blend or "BLEND") end
      local col = o.color or spec.color
      if col then t:SetVertexColor(col[1], col[2], col[3]) else t:SetVertexColor(1, 1, 1) end
      p.size = rnd(spec.size, o.size)
      t:SetSize(p.size, p.size)
      local a = (o.angle or spec.angle or 0) + (random() - 0.5) * (o.spread or spec.spread or 0)
      local sp = rnd(spec.speed, o.power)
      p.x, p.y, p.vx, p.vy = x, y, cos(a) * sp, -sin(a) * sp   -- y grows downwards
      p.rot, p.vr = random() * 6.28, (random() - 0.5) * 2 * (spec.spin or 0)
      p.age, p.life = 0, max(0.05, rnd(spec.life, o.life))
      p.spec, p.alpha, p.phase = spec, o.alpha or spec.alpha or 1, random() * 6.28
      t:SetAlpha(p.alpha); t:Show()
      self.live[#self.live + 1] = p
      count = count + 1
    end
    return count
  end
  function P:Update(e)
    for i = #self.live, 1, -1 do
      local p = self.live[i]
      p.age = p.age + e
      if p.age >= p.life then
        p.t:Hide(); table.remove(self.live, i); self.pool[#self.pool + 1] = p
      else
        local s = p.spec
        if s.drag then local k = max(0, 1 - s.drag * e); p.vx, p.vy = p.vx * k, p.vy * k end
        p.vy = p.vy + (s.gravity or 0) * e
        p.x, p.y = p.x + p.vx * e, p.y + p.vy * e
        if s.wobble then p.x = p.x + sin(p.age * 5 + p.phase) * s.wobble * e end
        p.rot = p.rot + p.vr * e
        local f = p.age / p.life
        local t = p.t
        t:ClearAllPoints(); t:SetPoint("CENTER", layer, "TOPLEFT", p.x, -p.y)
        if t.SetRotation and p.vr ~= 0 then t:SetRotation(p.rot) end
        if s.grow then local z = p.size * (1 + (s.grow - 1) * f); t:SetSize(z, z) end
        local fade = s.fade or 0.65
        t:SetAlpha(p.alpha * (f < fade and 1 or (1 - f) / (1 - fade)))
      end
    end
  end
  function P:Clear()
    for i = #self.live, 1, -1 do local p = self.live[i]; p.t:Hide(); self.pool[#self.pool + 1] = p; self.live[i] = nil end
  end
  function P:Live() return #self.live end
  return P
end

---------------------------------------------------------------- floating text
function UPG.Floats(parent, opts)
  opts = opts or {}
  local layer = CreateFrame("Frame", nil, parent)
  layer:SetAllPoints()
  level(layer, parent, opts.level or 45)
  local F = { list = {}, max = opts.max or 8, layer = layer }
  for i = 1, F.max do
    local fs = layer:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
    if fs.SetShadowOffset then fs:SetShadowOffset(1, -1) end
    fs:Hide()
    F.list[i] = { fs = fs, active = false, age = 0 }
  end
  function F:Add(text, x, y, col, big)
    local f, oldest = nil, nil
    for _, it in ipairs(self.list) do
      if not it.active then f = it; break end
      if not oldest or it.age > oldest.age then oldest = it end
    end
    f = f or oldest
    f.fs:SetFontObject(big and "GameFontNormalHuge" or "GameFontNormalLarge")
    f.fs:SetText(text)
    col = col or { 1, 0.85, 0.3 }
    f.fs:SetTextColor(col[1], col[2], col[3])
    f.active, f.age, f.x, f.y, f.life = true, 0, x + random(-6, 6), y, big and 1.5 or 1.1
    f.fs:Show()
    return f
  end
  function F:Update(e)
    for _, f in ipairs(self.list) do
      if f.active then
        f.age = f.age + e
        if f.age >= f.life then f.active = false; f.fs:Hide()
        else
          local p = f.age / f.life
          f.fs:ClearAllPoints(); f.fs:SetPoint("CENTER", layer, "TOPLEFT", f.x, -(f.y - 46 * UPG.Ease.out(p)))
          f.fs:SetAlpha(p < 0.08 and p / 0.08 or p < 0.6 and 1 or (1 - p) / 0.4)
        end
      end
    end
  end
  function F:Clear() for _, f in ipairs(self.list) do f.active = false; f.fs:Hide() end end
  return F
end

---------------------------------------------------------------- a big banner (pops in, holds, fades)
function UPG.Banner(parent, w, h)
  local f = CreateFrame("Frame", nil, parent)
  f:SetSize(w or 380, h or 74)
  f:SetPoint("CENTER")
  level(f, parent, 50)
  local g = f:CreateTexture(nil, "BACKGROUND"); g:SetTexture(ART .. "glow"); g:SetSize((w or 380) * 1.2, (h or 74) * 1.7)
  g:SetPoint("CENTER"); if g.SetBlendMode then g:SetBlendMode("ADD") end
  f.glow = g
  f.text = TCF.UI.Text(f, "GameFontNormalHuge"); f.text:SetPoint("CENTER", 0, 6)
  f.sub = TCF.UI.Text(f, "GameFontHighlight"); f.sub:SetPoint("TOP", f.text, "BOTTOM", 0, -4)
  f:Hide()
  function f:Play(text, sub, col)
    col = col or { 1, 0.85, 0.25 }
    self.text:SetText(text); self.text:SetTextColor(col[1], col[2], col[3])
    self.glow:SetVertexColor(col[1], col[2], col[3])
    self.sub:SetText(sub or "")
    self.t = 0; self:SetAlpha(1); self:Show()
  end
  function f:Update(e)
    if not self.t then return end
    self.t = self.t + e
    local t = self.t
    local s = t < 0.22 and (0.3 + 0.95 * UPG.Ease.out(t / 0.22)) or t < 0.36 and (1.25 - (t - 0.22) / 0.14 * 0.25) or (1 + 0.03 * sin(t * 6))
    if self.SetScale then self:SetScale(max(0.05, s)) end
    self.glow:SetAlpha(0.55 + 0.25 * sin(t * 5))
    if t > 2.4 then self:SetAlpha(max(0, 1 - (t - 2.4) / 0.5)) end
    if t > 2.9 then self:Hide(); self.t = nil end
  end
  return f
end

---------------------------------------------------------------- screen shake (the game applies dx, dy)
function UPG.Shaker()
  local S = { amp = 0, t = 0, dur = 0 }
  function S:Kick(amount, secs) self.amp = max(self.amp, amount or 4); self.dur = secs or 0.25; self.t = 0 end
  function S:Update(e)
    if self.amp <= 0 then return 0, 0 end
    self.t = self.t + e
    local k = 1 - self.t / self.dur
    if k <= 0 then self.amp = 0; return 0, 0 end
    local a = self.amp * k * k
    return (random() * 2 - 1) * a, (random() * 2 - 1) * a
  end
  return S
end

---------------------------------------------------------------- an overlay over a playfield
function UPG.Overlay(parent, opts)
  opts = opts or {}
  local O = CreateFrame("Frame", nil, parent)
  O:SetAllPoints()
  level(O, parent, opts.level or 70)
  O:EnableMouse(true)   -- clicks never reach the game under it
  local dim = O:CreateTexture(nil, "BACKGROUND"); dim:SetAllPoints(); dim:SetColorTexture(0, 0, 0, opts.dim or 0.55)
  local box = TCF.UI.Panel(O, opts.w or 420, opts.h or 300, 0.95)
  box:SetPoint("CENTER")
  O.box = box
  if opts.title then
    O.title = TCF.UI.Text(box, "GameFontNormalLarge", opts.title); O.title:SetPoint("TOP", 0, -10)
  end
  O.content = CreateFrame("Frame", nil, box)
  O.content:SetPoint("TOPLEFT", 6, opts.title and -34 or -6); O.content:SetPoint("BOTTOMRIGHT", -6, 6)
  O:Hide()
  local anim
  function O:Open()
    anim = { t = 0, dir = 1 }
    self:SetAlpha(0); self:Show()
  end
  function O:Close()
    if not self:IsShown() then return end
    anim = { t = 0, dir = -1 }
  end
  function O:IsOpen() return self:IsShown() and not (anim and anim.dir < 0) end
  O:SetScript("OnUpdate", function(self, e)
    if not anim then return end
    anim.t = anim.t + e
    local p = min(1, anim.t / (anim.dir > 0 and 0.18 or 0.14))
    local a = anim.dir > 0 and p or 1 - p
    self:SetAlpha(a)
    -- (boxScale: a game that scales its playfield shows the box at that scale too)
    if box.SetScale then box:SetScale(max(0.05, (self.boxScale or 1) * (anim.dir > 0 and (0.85 + 0.15 * UPG.Ease.back(p)) or (1 - 0.08 * p)))) end
    if p >= 1 then
      if anim.dir < 0 then self:Hide(); if opts.onClose then opts.onClose(self) end end
      anim = nil
    end
  end)
  return O
end

---------------------------------------------------------------- Fresh charges, as pips
function UPG.ChargePips(parent, source, opts)
  opts = opts or {}
  local w = CreateFrame("Frame", nil, parent)
  w:SetSize(120, 30)
  w.pips = {}
  w.timer = TCF.UI.Text(w, "GameFontDisableSmall", "", "LEFT"); w.timer:SetPoint("BOTTOMLEFT", 0, 0)
  w:EnableMouse(true)
  local function read()
    if type(source) == "function" then return source() end
    return TCF:PGCharges(source)
  end
  function w:Refresh()
    local n, mx, nextIn = read()
    n, mx = n or 0, mx or 0
    local shown = max(mx, n)
    for i = 1, max(shown, #self.pips) do
      local p = self.pips[i]
      if not p and i <= shown then
        p = self:CreateTexture(nil, "ARTWORK"); p:SetTexture(ART .. "pips"); p:SetSize(16, 16)
        p:SetPoint("TOPLEFT", (i - 1) * 18, 0)
        self.pips[i] = p
      end
      if p then
        p:SetShown(i <= shown)
        if i <= n then p:SetTexCoord(0, 0.5, 0, 1) else p:SetTexCoord(0.5, 1, 0, 1) end
      end
    end
    local txt = (mx > 0 and n < mx and nextIn and nextIn > 0) and ("Next in " .. TCF.PG.Clock(nextIn)) or (mx > 0 and (opts.full or "All Fresh") or "")
    if txt ~= self.shown then self.timer:SetText(txt); self.shown = txt end
  end
  TCF.UI.Tip(w, function(tt)
    if opts.tip then opts.tip(tt); return end
    local n, mx, nextIn = read()
    tt:AddLine("Fresh rounds", 1, 0.82, 0)
    tt:AddLine(string.format("%d of %d ready.", n or 0, mx or 0), 1, 1, 1)
    tt:AddLine("A Fresh round pays Trade Gold and can find rare things. One comes back every few hours, also while you're away.", 1, 1, 1, true)
    tt:AddLine("With none left you can keep playing practice rounds. They still count for your records and skill.", 0.8, 0.8, 0.8, true)
    if (nextIn or 0) > 0 and (n or 0) < (mx or 0) then tt:AddLine("Next one in " .. TCF.PG.Clock(nextIn) .. ".", 0.6, 1, 0.6) end
  end)
  local acc = 0
  w:SetScript("OnUpdate", function(self, e) acc = acc + e; if acc >= 1 then acc = 0; self:Refresh() end end)
  w:SetScript("OnShow", function(self) self:Refresh() end)
  return w
end

---------------------------------------------------------------- a grade stamp (S, A, B, C, Perfect...)
function UPG.GradeStamp(parent, size)
  size = size or 128
  local f = CreateFrame("Frame", nil, parent)
  f:SetSize(size, size)
  level(f, parent, 55)
  f.seal = f:CreateTexture(nil, "ARTWORK"); f.seal:SetTexture(ART .. "stamp"); f.seal:SetAllPoints()
  f.glow = f:CreateTexture(nil, "BACKGROUND"); f.glow:SetTexture(ART .. "glow"); f.glow:SetPoint("CENTER")
  f.glow:SetSize(size * 1.8, size * 1.8); if f.glow.SetBlendMode then f.glow:SetBlendMode("ADD") end
  f.letter = TCF.UI.Text(f, "GameFontNormalHuge"); f.letter:SetPoint("CENTER", 0, 2)
  f.word = TCF.UI.Text(f, "GameFontHighlightSmall"); f.word:SetPoint("TOP", f, "BOTTOM", 0, -2)
  f:Hide()
  function f:Play(row, particles)
    local c = row.color or { 1, 1, 1 }
    self.seal:SetVertexColor(c[1], c[2], c[3]); self.glow:SetVertexColor(c[1], c[2], c[3])
    self.letter:SetText(row.name or row.key); self.letter:SetTextColor(1, 1, 1)
    self.word:SetText(row.word or "")
    self.t, self.burst, self.particles = 0, false, particles
    self:SetAlpha(0); self:Show()
  end
  f:SetScript("OnUpdate", function(self, e)
    if not self.t then return end
    self.t = self.t + e
    local t = self.t
    local p = min(1, t / 0.2)
    if self.SetScale then self:SetScale(max(0.05, 2.2 - 1.2 * UPG.Ease.out(p))) end
    self:SetAlpha(min(1, t / 0.1))
    self.glow:SetAlpha(0.4 + 0.3 * sin(t * 4))
    if p >= 1 and not self.burst then
      self.burst = true
      local P = self.particles
      if P and self.GetCenter and P.layer.GetLeft then
        local cx, cy = self:GetCenter()
        local l, top = P.layer:GetLeft(), P.layer:GetTop()
        if cx and l then P:Emit(cx - l, top - cy, 1, "ring"); P:Emit(cx - l, top - cy, 14, "sparkle") end
      end
    end
  end)
  return f
end

---------------------------------------------------------------- the loop
function UPG.Driver(frame, opts)
  local st = TCF.PG.NewStepper(opts.step or 0.05, opts.max or 4)
  frame.stepper = st
  frame:SetScript("OnUpdate", function(self, e)
    if opts.onStep then st:Advance(e, opts.onStep) end
    if opts.onRender then opts.onRender(e) end
  end)
  return st
end

---------------------------------------------------------------- takeover views
UPG.BACK_W = 110   -- the Back button on the sign ("Back to Professions" fits)
function UPG.Takeover(win, opts)
  opts = opts or {}
  local U = TCF.UI
  local cv = U.Panel(win, 888, 494, 1)
  cv:ClearAllPoints(); cv:SetPoint("TOPLEFT", win, "TOPLEFT", 16, -106)
  level(cv, win, 60)
  cv:EnableMouse(true)
  cv:Hide()
  cv.key, cv.title, cv.homeTab = opts.key, opts.title or "", opts.homeTab or win.TAB_PROFESSIONS
  cv.open = false
  cv.inWindow = true   -- a child of the window itself (UI_Window.lua scales it by k alone in compact)
  -- the sign where the profile cat's stage starts (left of the tabs), as the Casino's
  local sign = U.Panel(cv, 316, 60, 1)
  sign:ClearAllPoints(); sign:SetPoint("TOPLEFT", win, "TOPLEFT", 16, -46)
  level(sign, win, 60)
  sign:EnableMouse(true)
  cv.sign = sign
  local plate = sign:CreateTexture(nil, "ARTWORK"); plate:SetTexture(ART .. "sign"); plate:SetSize(306, 58)
  plate:SetPoint("CENTER", 0, 0); plate:SetTexCoord(0, 1, 0.05, 0.95)
  -- the sign: the game's icon, its name and place on the left, the Back button on the right, so
  -- the whole strip under it (view.top) is free for a game's own tab row
  local textX = opts.icon and 52 or 18
  if opts.icon then
    local ic = sign:CreateTexture(nil, "OVERLAY"); ic:SetSize(30, 30); ic:SetPoint("LEFT", 16, 0)
    ic:SetTexture(TCF.Icon and TCF.Icon(opts.icon) or opts.icon); ic:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    sign.icon = ic
  end
  sign.title = U.Text(sign, "GameFontNormalLarge", opts.title or "", "LEFT"); sign.title:SetPoint("TOPLEFT", textX, -12)
  sign.title:SetTextColor(1, 0.86, 0.45)
  sign.sub = U.Text(sign, "GameFontHighlightSmall", opts.sub or "", "LEFT"); sign.sub:SetPoint("TOPLEFT", sign.title, "BOTTOMLEFT", 0, -2)
  sign.sub:SetTextColor(0.95, 0.88, 0.75)
  local backText = opts.backText or (cv.homeTab == win.TAB_PROFESSIONS and "Back to Professions" or "Back")
  cv.back = U.Button(sign, backText, UPG.BACK_W, 22, function() cv:Close(); TCF:PlaySound("click") end)
  cv.back:SetPoint("RIGHT", sign, "RIGHT", -14, 0)
  if cv.back.SetNormalFontObject then cv.back:SetNormalFontObject("GameFontNormalSmall"); cv.back:SetHighlightFontObject("GameFontHighlightSmall") end
  level(cv.back, sign, 2)
  sign.back = cv.back
  local textW = 316 - textX - UPG.BACK_W - 20
  sign.title:SetWidth(textW); sign.sub:SetWidth(textW)
  if sign.title.SetWordWrap then sign.title:SetWordWrap(false); sign.sub:SetWordWrap(false) end
  cv.top = CreateFrame("Frame", nil, cv); cv.top:SetSize(870, 26); cv.top:SetPoint("TOPLEFT", 9, -4)
  cv.area = CreateFrame("Frame", nil, cv); cv.area:SetSize(870, 456); cv.area:SetPoint("TOPLEFT", 9, -32)
  U.Tip(cv.back, function(tt)
    tt:AddLine(backText, 1, 0.82, 0)
    tt:AddLine(opts.backTip or "Back to the Professions page.", 1, 1, 1, true)
  end)
  function cv:SetSign(title, sub)
    if title then self.title = title; sign.title:SetText(title) end
    if sub then sign.sub:SetText(sub) end
  end
  function cv:IsOpen() return self.open end
  -- one takeover at a time: opening one (a game's card, a header button, /tcf delve) first closes any other open on the
  -- same home tab, as its Back button would, so the game under it stops. One that will not close yet
  -- (a running dive asks first) stays, shown, and this one does not open.
  function cv:Open()
    if not self.open then
      for _, o in ipairs(TCF.TAKEOVERS) do
        if o ~= self and o.open and (o.homeTab == nil or self.homeTab == nil or o.homeTab == self.homeTab) and not o:Close() then
          if win.tab ~= o.homeTab and win.SelectTab and o.homeTab then win:SelectTab(o.homeTab)
          elseif win.SyncTakeovers then win:SyncTakeovers() end
          return false
        end
      end
      self.open = true
      if opts.onOpen then opts.onOpen(self) end
    end
    if win.tab ~= self.homeTab and win.SelectTab and self.homeTab then win:SelectTab(self.homeTab)
    else
      win.compactChar = nil   -- (compact: a game that opens shows, not hidden under the character view)
      if win.SyncTakeovers then win:SyncTakeovers() end
      if win.ApplyLayout then win:ApplyLayout(true) end
    end
    return true
  end
  function cv:Close(force)
    if not self.open then return true end
    if not force and opts.canClose and not opts.canClose(self) then return false end
    self.open = false
    if win.SyncTakeovers then win:SyncTakeovers() end
    if win.ApplyLayout then win:ApplyLayout(true) end
    if opts.onClose then opts.onClose(self) end
    if win.Refresh and win:IsShown() then win:Refresh() end   -- the page under it is up to date at once
    return true
  end
  function cv:OnPlaced(mode, k) if opts.onLayout then opts.onLayout(self, mode, k) end end
  -- opts.onShow(view): every time an open view shows again (SyncTakeovers shows it when you come back
  -- to its home tab; Open's onOpen runs only the first time)
  if opts.onShow and cv.HookScript then
    cv:HookScript("OnShow", function(self) if self.open then opts.onShow(self) end end)
  end
  TCF.TAKEOVERS[#TCF.TAKEOVERS + 1] = cv
  return cv
end

---------------------------------------------------------------- the Professions page header
-- The header row holds the profession's name, Help, Bag, the Monument, Deepdelve (every cat can dive)
-- and the Trade Gold readout on the right. The profession mini-games are not in it: each one has a card
-- in its own profession's view (the cards, below).
-- A game can still add something to the header that is not a button in the row (Cross-Pollination's
-- Nectar beside the Renown line): { key, build = fn(page, win), refresh = fn(page) } in
-- TCF.UI.PROF_HEADER. UI_Professions.lua calls UPG.Header(page, win) once while it builds the page and
-- page.headerRefresh() on every refresh. page.headerCrowded tells the page that the row reaches the
-- gold (a long name, a long amount), so the gold uses its smaller font.
TCF.UI.PROF_HEADER = TCF.UI.PROF_HEADER or {}
UPG.HEADER_GOLD_GAP = 10   -- the room kept clear before the Trade Gold readout
-- a font string's width on one line; an estimate where the client can't measure (the test mock)
local function textWidth(fs, perChar)
  if not fs then return 0 end
  local w = fs.GetUnboundedStringWidth and fs:GetUnboundedStringWidth()
  if type(w) ~= "number" or w <= 0 then w = fs.GetStringWidth and fs:GetStringWidth() end
  if type(w) == "number" and w > 0 then return w end
  local t, icons = tostring(fs.GetText and fs:GetText() or ""), 0
  t = t:gsub("|T.-|t", function() icons = icons + 1; return "" end):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")
  return #t * (perChar or 9) + icons * 18
end
local function frameWidth(f, default)
  local w = f and f.GetWidth and tonumber((f:GetWidth())) or nil
  return (w and w > 0) and w or default
end
-- the header row from the page's left edge: where the last of the page's own buttons ends, and where
-- the Trade Gold readout starts (the page sets page.profName, helpBtn, bagBtn, goldText; nil: unknown)
local HEADER_OWN = { { "helpBtn", 8, 54 }, { "bagBtn", 4, 48 }, { "monumentBtn", 6, 24 }, { "deepdelveBtn", 6, 30 } }
function UPG.HeaderRow(page)
  local name = page and page.profName
  if not (name and page.goldText) then return nil end
  local x = 200 + textWidth(name, 9)
  for _, f in ipairs(HEADER_OWN) do
    local b = page[f[1]]
    if b and b:IsShown() then x = x + f[2] + frameWidth(b, f[3]) end
  end
  local pw = page.GetWidth and tonumber((page:GetWidth())) or nil
  if not pw or pw < 400 then pw = 560 end
  return x, pw - 14 - textWidth(page.goldText, 10)
end
function UPG.Header(page, win)
  for _, h in ipairs(TCF.UI.PROF_HEADER) do
    if h.build then pcall(h.build, page, win) end
  end
  page.headerRefresh = function()
    for _, h in ipairs(TCF.UI.PROF_HEADER) do
      if h.refresh then pcall(h.refresh, page) end
    end
    local x, goldX = UPG.HeaderRow(page)
    page.headerCrowded = (x ~= nil and x > goldX - UPG.HEADER_GOLD_GAP) or nil
  end
  page.headerRefresh()
end

---------------------------------------------------------------- the mini-games' cards on the Professions page
-- Each mini-game has a card in its own profession's view: the game's icon, its name, one line of what
-- it is, a Play button, its Fresh rounds (or when the next one comes) and a glow when something waits.
-- Rush Hour sits under Cooking's Kitchen, Cross-Pollination under the Herbalism garden, Pattern Stitch
-- in Tailoring (a cloth cat's crafting view) and The Rare Hunt in the Hunting Grounds (a leather cat's
-- spots). A cat that hasn't learned Cooking or Herbalism finds the game's one free practice round on
-- that profession's locked card; a cat of another family finds Pattern Stitch's in its own crafting
-- view and The Rare Hunt's in its own spots, until it has tried it or hidden the offer (its x).
-- A game adds a card def to TCF.UI.PROF_CARDS:
--   key, name, desc (one line), icon (a texture path), coords (tex coords), plate {r,g,b} (behind the icon)
--   view      "cook" (Cooking's Kitchen), "garden" (the Herbalism garden), "craft" (the crafting view of
--             the cat's own family) or "spots" (its gathering spots)
--   prof      a secondary profession ("cooking", "herbalism"): the card shows in that profession's view,
--             and its practice offer on that profession's locked card
--   fam       a family ("cloth", "skinning"): the card shows in that family's view; a cat of another
--             family gets the practice offer in its own family's view of that kind
--   learn     the practice line          practice  fn() -> true while the free practice round is unused
--   state     fn() -> { status, note, ready }: the status on the right of the name, the note (when
--             there is one) in place of the one line, and the glow
--   play      fn() opens the game        tip  fn(tt, mode) the tooltip ("play" or "practice")
--   attach    fn(card) once, after the card is made (a game's own extras on it)
-- UI_Professions.lua calls UPG.ProfCards(page, win, views) once (views: locked, spots, craft, cook,
-- garden) and page.cardsRefresh(prof, fam, target) on every refresh before it draws the view. That
-- places the view's card in its slot and sets win.spotRows / win.craftRows: the spot and recipe lists
-- show one row less while the card takes their last row's place.
TCF.UI.PROF_CARDS = TCF.UI.PROF_CARDS or {}
UPG.CARD_W = 532
-- each view's slot, from the view's top (the view is 560 x 418, under the page's header)
UPG.CARD_SLOTS = {
  spots = { y = -5 * 61, h = 58, rows = 5 },         -- the sixth spot row's place (rows are 61 apart)
  craft = { y = -22 - 6 * 50, h = 48, rows = 6 },    -- the seventh recipe row's place (rows are 50 apart)
  cook = { y = -375, h = 40 },                       -- under the Kitchen's recipes and its two upgrades
  garden = { y = -368, h = 46 },                     -- under the rare herbs and the potion line
  locked = { y = -350, h = 54 },                     -- under the locked profession's text
}
local CARD_PLAY_W = 84
local CARD_TEXT_X = 52
local CARD_RIGHT = 8 + CARD_PLAY_W + 10   -- the text's right edge, from the card's right
local function setIf(fs, txt)
  txt = txt or ""
  if fs.shownText ~= txt then fs.shownText = txt; fs:SetText(txt) end
end
local function cardLayout(c)
  local practice = c.mode == "practice"
  local hasNote = not practice and (c.note.shownText or "") ~= ""
  local canHide = practice and c.def.fam and true or false   -- (a practice offer in another family's list)
  local key = tostring(c.h) .. (practice and "p" or "o") .. (hasNote and "n" or "") .. (canHide and "x" or "")
  if c.layoutKey == key then return end
  c.layoutKey = key
  -- the icon: 32 on a short card (the Kitchen's, 40 high), and its ring only a little past it, so the
  -- glow stays in the gaps around the card
  local icon = c.h < 44 and 32 or 36
  c.icon:SetSize(icon, icon)
  local pad = math.min(12, floor((c.h - icon) / 2) + 2)
  c.ring:ClearAllPoints(); c.ring:SetPoint("TOPLEFT", -pad, pad); c.ring:SetPoint("BOTTOMRIGHT", pad, -pad)
  -- the text block in the middle of the card's height: the name and one line (two for practice)
  local top = max(3, floor((c.h - (practice and 38 or 28)) / 2))
  local textW = UPG.CARD_W - CARD_TEXT_X - CARD_RIGHT
  c.name:ClearAllPoints(); c.name:SetPoint("TOPLEFT", CARD_TEXT_X, -top)
  c.name:SetWidth(practice and textW or textW - 182)
  -- the second line: the game's one line, or (when there is one) the note in its place at the full
  -- width: the helpers' cart, the hive, the Nectar, what Bless mode wants (the tooltip says what the
  -- game is)
  c.desc:ClearAllPoints(); c.desc:SetPoint("TOPLEFT", CARD_TEXT_X, -top - 16)
  c.desc:SetWidth(canHide and textW - 26 or textW)
  if c.desc.SetWordWrap then c.desc:SetWordWrap(practice) end
  if c.desc.SetMaxLines then c.desc:SetMaxLines(practice and 2 or 1) end
  c.desc:SetShown(not hasNote)
  c.status:ClearAllPoints(); c.status:SetPoint("TOPRIGHT", -CARD_RIGHT, -top - 1); c.status:SetWidth(176)
  c.note:ClearAllPoints(); c.note:SetPoint("TOPLEFT", CARD_TEXT_X, -top - 16); c.note:SetWidth(textW)
  c.status:SetShown(not practice); c.note:SetShown(hasNote)
  c.hide:SetShown(canHide)
end
-- a practice offer this cat has hidden (the x on the card): Pattern Stitch's in Blacksmithing or
-- Leatherworking, The Rare Hunt's in the Veins or the Cloth Spots
function UPG.OfferHidden(key)
  local s = TCF.ProfState and TCF:ProfState()
  return type(s) == "table" and type(s.gameOfferHidden) == "table" and s.gameOfferHidden[key] and true or false
end
local function buildCard(def, parent)
  local U = TCF.UI
  local c = U.Panel(parent, UPG.CARD_W, 48, 0.95)
  c.def, c.h = def, 48
  if c.EnableMouse then c:EnableMouse(true) end
  -- the game's icon (click: play too), on its plate, with a ring that glows when something waits
  c.icon = CreateFrame("Button", nil, c)
  c.icon:SetSize(36, 36); c.icon:SetPoint("LEFT", 8, 0)
  if def.plate then
    c.icon.bg = c.icon:CreateTexture(nil, "BACKGROUND"); c.icon.bg:SetAllPoints()
    c.icon.bg:SetColorTexture(def.plate[1], def.plate[2], def.plate[3], 0.95)
  end
  c.icon.tex = c.icon:CreateTexture(nil, "ARTWORK")
  c.icon.tex:SetPoint("TOPLEFT", def.inset or 0, -(def.inset or 0)); c.icon.tex:SetPoint("BOTTOMRIGHT", -(def.inset or 0), def.inset or 0)
  c.icon.tex:SetTexture(def.icon)
  if def.coords and c.icon.tex.SetTexCoord then c.icon.tex:SetTexCoord(def.coords[1], def.coords[2], def.coords[3], def.coords[4]) end
  c.icon:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
  c.ring = c.icon:CreateTexture(nil, "OVERLAY"); c.ring:SetTexture(ART .. "ring")   -- (placed by cardLayout)
  c.ring:SetVertexColor(1, 0.85, 0.3); c.ring:Hide()
  if c.ring.SetBlendMode then c.ring:SetBlendMode("ADD") end
  c.name = U.Text(c, "GameFontNormal", def.name, "LEFT")
  c.desc = U.Text(c, "GameFontHighlightSmall", "", "LEFT")
  c.status = U.Text(c, "GameFontHighlightSmall", "", "RIGHT")
  c.note = U.Text(c, "GameFontHighlightSmall", "", "LEFT")
  for _, fs in ipairs({ c.name, c.status, c.note }) do if fs.SetWordWrap then fs:SetWordWrap(false) end end
  local function play()
    TCF:PlaySound("click")
    if def.play then def.play() end
  end
  c.play = U.Button(c, "Play", CARD_PLAY_W, 24, play)
  c.play:SetPoint("RIGHT", -8, 0)
  c.icon:SetScript("OnClick", play)
  -- the x beside Try it on a practice offer in another family's list: this cat doesn't see it again,
  -- and the list has its row back
  c.hide = U.Button(c, "x", 20, 20, function()
    TCF:PlaySound("click")
    local s = TCF:ProfState()
    if type(s.gameOfferHidden) ~= "table" then s.gameOfferHidden = {} end
    s.gameOfferHidden[def.key] = true
    if TCF.window and TCF.window.Refresh then TCF.window:Refresh() end
  end)
  c.hide:SetPoint("RIGHT", c.play, "LEFT", -6, 0); c.hide:Hide()
  U.Tip(c.hide, function(tt)
    tt:AddLine("Hide this offer", 1, 0.82, 0)
    tt:AddLine("This cat won't see the practice offer here again.", 1, 1, 1, true)
  end)
  -- the glow behind the Play button
  c.glow = c:CreateTexture(nil, "ARTWORK"); c.glow:SetTexture(ART .. "glow")
  c.glow:SetPoint("TOPLEFT", c.play, "TOPLEFT", -14, 12); c.glow:SetPoint("BOTTOMRIGHT", c.play, "BOTTOMRIGHT", 14, -12)
  c.glow:SetVertexColor(1, 0.8, 0.3); c.glow:Hide()
  if c.glow.SetBlendMode then c.glow:SetBlendMode("ADD") end
  local function tip(tt)
    tt:AddLine(def.name, 1, 0.82, 0)
    if def.tip then def.tip(tt, c.mode) end
  end
  U.Tip(c, tip); U.Tip(c.icon, tip); U.Tip(c.play, tip)
  local t = 0
  c:SetScript("OnUpdate", function(_, e)
    if not c.ready then return end
    t = t + (e or 0)
    local a = 0.55 + 0.35 * sin(t * 4)
    c.glow:SetAlpha(a); c.ring:SetAlpha(a)
  end)
  if def.attach then pcall(def.attach, c) end
  return c
end
-- what goes in a view's slot: the card def and "play" or "practice" (fam: the family's key, on its tab)
function UPG.CardFor(slot, prof, fam)
  for _, def in ipairs(TCF.UI.PROF_CARDS) do
    if slot == "locked" then
      if def.prof and def.prof == prof and def.practice and def.practice() then return def, "practice" end
    elseif def.view == slot then
      if def.prof then return def, "play"   -- (the Kitchen and the garden show once the profession is learned)
      elseif def.fam == fam then return def, "play"
      elseif def.practice and def.practice() and not UPG.OfferHidden(def.key) then return def, "practice" end
    end
  end
end
function UPG.ProfCards(page, win, views)
  local cards = {}
  page.gameCards = cards
  page.cardsRefresh = function(prof, fam, target)
    local slotKey
    for k, v in pairs(views) do if v == target then slotKey = k end end
    if slotKey == "craft" and not fam then slotKey = nil end   -- (a secondary profession's crafting)
    local def, mode
    if slotKey then
      local ok, d, m = pcall(UPG.CardFor, slotKey, prof, fam and prof or nil)   -- (a family's tab: prof is its key)
      if ok then def, mode = d, m end
    end
    for k, c in pairs(cards) do
      if not (def and def.key == k) and c:IsShown() then c:Hide() end
    end
    win.spotRows, win.craftRows = nil, nil
    page.gameCard = nil
    if not def then return end
    local c = cards[def.key]
    if not c then c = buildCard(def, target); cards[def.key] = c end
    local slot = UPG.CARD_SLOTS[slotKey]
    if c.slotView ~= target or c.slotKey ~= slotKey then
      c.slotView, c.slotKey = target, slotKey
      if c.SetParent then c:SetParent(target) end
      -- above the view, and its buttons above it (a new parent can reset the levels)
      level(c, target, 4); level(c.icon, c, 2); level(c.play, c, 2); level(c.hide, c, 2)
      c:ClearAllPoints(); c:SetPoint("TOP", target, "TOP", 0, slot.y)
      c:SetHeight(slot.h); c.h = slot.h
    end
    c.mode = mode
    local s = {}
    if mode == "play" and def.state then
      local ok, got = pcall(def.state)
      if ok and type(got) == "table" then s = got end
    end
    if mode == "practice" then
      setIf(c.desc, def.learn); setIf(c.status, ""); setIf(c.note, "")
      setIf(c.play, def.tryText or "Try it")
    else
      setIf(c.desc, def.desc); setIf(c.status, s.status); setIf(c.note, s.note)
      setIf(c.play, s.playText or "Play")
    end
    cardLayout(c)
    c.ready = s.ready and true or nil
    if (c.glow:IsShown() and true or false) ~= (c.ready or false) then c.glow:SetShown(c.ready or false); c.ring:SetShown(c.ready or false) end
    if not c:IsShown() then c:Show() end
    if slot.rows then
      if slotKey == "spots" then win.spotRows = slot.rows else win.craftRows = slot.rows end
    end
    page.gameCard = c
  end
end
-- a charge count for a card: "2 of 3 Fresh shifts ready", or when the next one comes
function UPG.CardCharges(key, noun)
  local n, mx, nextIn = TCF:PGCharges(key)
  if n > 0 then return string.format("|cff60ff60%d of %d Fresh %s ready|r", n, mx, noun), true end
  return string.format("Next Fresh %s in %s", noun:gsub("s$", ""), TCF.PG.Clock(nextIn)), false
end

---------------------------------------------------------------- the kit preview (test tools)
-- A playground of every piece: click the field for chips and a float, the buttons for each preset,
-- the banner, the overlay with a grade stamp, and the charge pips. Test mode only.
local function buildPreview(win)
  local U = TCF.UI
  local cv = UPG.Takeover(win, { key = "pgpreview", title = "Mini-game kit", sub = "Test tools preview", icon = "Trade_Mining",
    backTip = "Close the preview." })
  local field = U.Panel(cv.area, 640, 440, 1); field:SetPoint("TOPLEFT", 0, 0)
  UPG.Clip(field)
  local bg = field:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0.12, 0.09, 0.07, 1)
  for c = 1, 15 do
    local l = field:CreateTexture(nil, "BORDER"); l:SetColorTexture(1, 1, 1, 0.05); l:SetSize(1, 440); l:SetPoint("TOPLEFT", c * 40, 0)
  end
  for r = 1, 10 do
    local l = field:CreateTexture(nil, "BORDER"); l:SetColorTexture(1, 1, 1, 0.05); l:SetSize(640, 1); l:SetPoint("TOPLEFT", 0, -r * 40)
  end
  local hover = field:CreateTexture(nil, "ARTWORK"); hover:SetSize(40, 40); hover:SetColorTexture(1, 0.85, 0.3, 0.18); hover:Hide()
  local P = UPG.Particles(field, { max = 64 })
  local F = UPG.Floats(field)
  local B = UPG.Banner(field)
  local S = UPG.Shaker()
  local status = U.Text(cv.area, "GameFontHighlightSmall", "", "LEFT"); status:SetPoint("TOPLEFT", 4, -442); status:SetWidth(636)
  local side = U.Panel(cv.area, 214, 440, 0.9); side:SetPoint("TOPLEFT", 656, 0)
  local list = { "chips", "dust", "sparks", "embers", "coins", "sparkle", "petals", "pollen", "steam", "drops", "shards", "threads" }
  for i, name in ipairs(list) do
    local b = U.Button(side, name, 96, 22, function() P:Emit(320, 220, name == "ring" and 1 or 14, name) end)
    b:SetPoint("TOPLEFT", 8 + ((i - 1) % 2) * 100, -8 - floor((i - 1) / 2) * 26)
  end
  local fake = { n = 3 }
  local pips = UPG.ChargePips(side, function() return fake.n, 4, fake.n < 4 and 7300 or 0 end)
  pips:SetPoint("TOPLEFT", 8, -172)
  local ov = UPG.Overlay(field, { w = 300, h = 200, title = "A round is over" })
  local stamp = UPG.GradeStamp(ov.content, 96); stamp:SetPoint("CENTER", 0, 8)
  local oP = UPG.Particles(ov.content, { max = 32 })
  U.Button(ov.content, "Close", 80, 22, function() ov:Close() end):SetPoint("BOTTOM", 0, 6)
  U.Button(side, "Banner", 96, 22, function() B:Play("New record", "212 yards deep", { 1, 0.8, 0.25 }) end):SetPoint("TOPLEFT", 8, -210)
  U.Button(side, "Overlay", 96, 22, function()
    ov:Open(); stamp:Play(TCF.PG.GRADES[random(1, 4)], oP)
  end):SetPoint("TOPLEFT", 108, -210)
  U.Button(side, "Shake", 96, 22, function() S:Kick(6, 0.3) end):SetPoint("TOPLEFT", 8, -236)
  U.Button(side, "Use charge", 96, 22, function() fake.n = max(0, fake.n - 1); pips:Refresh() end):SetPoint("TOPLEFT", 108, -236)
  local hit = CreateFrame("Button", nil, field); hit:SetAllPoints(); level(hit, field, 5)
  hit:SetScript("OnMouseDown", function()
    local c, r, inside, x, y = UPG.CursorCell(field, 40, 40, 0, 0)
    if not (c and inside) then return end
    P:Emit(x, y, 8, "chips", { color = { 0.75, 0.68, 0.6 } }); P:Emit(x, y, 3, "dust", { color = { 0.7, 0.6, 0.5 } })
    P:Emit(x, y, 4, "sparks")
    F:Add("+12 Glimmer", x, y - 10)
    TCF:PGSound("click", 9)
  end)
  UPG.Driver(cv, { onRender = function(e)
    P:Update(e); F:Update(e); B:Update(e); oP:Update(e)
    local dx, dy = S:Update(e)
    field:ClearAllPoints(); field:SetPoint("TOPLEFT", cv.area, "TOPLEFT", dx, dy)
    local c, r, inside = UPG.CursorCell(field, 40, 40, 0, 0)
    if c and inside then
      hover:ClearAllPoints(); hover:SetPoint("TOPLEFT", c * 40, -r * 40); hover:Show()
      local txt = string.format("Cell %d, %d  -  %d particles", c, r, P:Live())
      if txt ~= cv.statusText then cv.statusText = txt; status:SetText(txt) end
    else hover:Hide() end
  end })
  cv.P, cv.F, cv.field = P, F, field
  return cv
end
function UPG.KitPreview()
  if not (TCF.TestModeOn and TCF:TestModeOn()) then return false end
  if not TCF.window and TCF.CreateWindow then TCF:CreateWindow() end
  local win = TCF.window
  if not win then return false end
  win:Show()
  UPG.preview = UPG.preview or buildPreview(win)
  UPG.preview:Open()
  return true
end
TCF.UI.PGKitPreview = UPG.KitPreview
if TCF.PG and TCF.PG.RegisterBoosts then TCF.PG.RegisterBoosts() end
