-- TapCatForever: the mine screen's kit (1.9.0). Small drawing pieces the Fargodeep Claim's screen
-- (UI_Mine.lua, UI_MinePanel.lua) is built from, taken from the 1.8.0 mini-game kit and made to
-- allocate nothing while the screen runs: every texture and font string is made once and reused.
--
-- API (TCF.UI.MK; x and y are from the TOP LEFT of the parent, y down, in the parent's own units)
--   MK.Takeover(win, opts) -> view   a view that covers the whole window like the Casino, over its home
--     tab's page (UI_Window.lua places it and hides the page under it). opts: key, title, sub, icon,
--     homeTab (default the Professions tab), backText, backTip, onOpen(view), onClose(view),
--     canClose(view) -> ok, onLayout(view, mode, k). view.sign (the 316 x 60 plate left of the tabs,
--     with the Back button), view.top (870 x 26 strip), view.area (870 x 456), view:Open(), view:Close(),
--     view:IsOpen(), view:SetSign(title, sub)
--   MK.CursorIn(frame) -> x, y, inside        the cursor in the frame's own units
--   MK.Clip(frame) -> true when the client clips children
--   MK.Level(frame, parent, plus)   MK.Ease.out/inOut(p)   MK.CellCoords(i, n, m, px) -> {l, r, t, b}
--   MK.Particles(parent, { max, level }) -> P   P:Emit(x, y, n, preset, o) (o: color, power, angle,
--     spread, size, life; read only, never kept), P:Update(e), P:Clear(), P:Live()
--   MK.Floats(parent, { max, level }) -> F      F:Add(text, x, y, color, big), F:Update(e), F:Clear()
--   MK.Shaker() -> S                            S:Kick(amount, secs), S:Update(e) -> dx, dy
local ADDON, TCF = ...
local floor, min, max, random = math.floor, math.min, math.max, math.random
local sin, cos, pi, abs = math.sin, math.cos, math.pi, math.abs

TCF.UI = TCF.UI or {}
local MK = TCF.UI.MK or {}
TCF.UI.MK = MK
TCF.TAKEOVERS = TCF.TAKEOVERS or {}
local ART = TCF.ART_PATH .. "mine\\"
MK.ART = ART

local function level(f, parent, plus)
  if f.SetFrameLevel and parent and parent.GetFrameLevel then pcall(f.SetFrameLevel, f, (parent:GetFrameLevel() or 1) + plus) end
end
MK.Level = level
MK.Ease = {
  out = function(p) return 1 - (1 - p) ^ 3 end,
  inOut = function(p) return p < 0.5 and 4 * p ^ 3 or 1 - (-2 * p + 2) ^ 3 / 2 end,
}

-- texture coordinates of cell i (0-based) in an atlas of n x m cells of px pixels, inset half a texel so
-- neighbouring cells never bleed
function MK.CellCoords(i, n, m, px)
  local cx, cy = i % n, floor(i / n)
  local hu, hv = 0.5 / (px * n), 0.5 / (px * m)
  return { cx / n + hu, (cx + 1) / n - hu, cy / m + hv, (cy + 1) / m - hv }
end

---------------------------------------------------------------- cursor
function MK.CursorIn(frame)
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

function MK.Clip(frame)
  if frame and frame.SetClipsChildren then
    local ok = pcall(frame.SetClipsChildren, frame, true)
    return ok
  end
  return false
end

---------------------------------------------------------------- particles (particles.tga: 256 x 64, 32 px cells)
local CELLS = { chip1 = 0, chip2 = 1, chip3 = 2, dust1 = 3, dust2 = 4, spark = 5, ember = 6, star = 7,
                petal = 8, leaf = 9, pollen = 10, drop = 11, steam = 12, shard = 13, thread = 14, coin = 15 }
local CELL_TC = {}
for name, i in pairs(CELLS) do
  local c, r = i % 8, floor(i / 8)
  local hu, hv = 0.5 / 256, 0.5 / 64
  CELL_TC[name] = { c / 8 + hu, (c + 1) / 8 - hu, r / 2 + hv, (r + 1) / 2 - hv }
end
-- size, speed, life: {lo, hi}; angle: radians (pi/2 = up); gravity: px/s^2 down; drag: speed lost a second;
-- grow: size at the end of life (x); fade: when the fade-out starts; wobble: sideways sway; blend "ADD"
local UP = pi / 2
MK.PRESETS = {
  sparkle = { cells = { "star" }, size = { 12, 24 }, speed = { 60, 180 }, spread = 2 * pi, drag = 2.5, life = { 0.5, 0.9 }, grow = 0.3, spin = 3, blend = "ADD" },
  chips   = { cells = { "chip1", "chip2", "chip3" }, size = { 6, 12 }, speed = { 120, 260 }, angle = UP, spread = 2.4, gravity = 900, life = { 0.55, 0.95 }, spin = 10 },
  dust    = { cells = { "dust1", "dust2" }, size = { 18, 32 }, speed = { 20, 60 }, spread = 2 * pi, gravity = -20, drag = 1.5, life = { 0.6, 1.0 }, alpha = 0.6, grow = 1.7, fade = 0.3 },
  sparks  = { cells = { "spark" }, size = { 8, 14 }, speed = { 200, 380 }, angle = UP, spread = 2.6, gravity = 600, life = { 0.25, 0.5 }, blend = "ADD", grow = 0.4 },
  embers  = { cells = { "ember" }, size = { 6, 12 }, speed = { 30, 90 }, angle = UP, spread = 1.2, gravity = -60, life = { 1.0, 1.8 }, blend = "ADD", wobble = 30 },
  trail   = { cells = { "star" }, size = { 8, 14 }, speed = { 5, 25 }, spread = 2 * pi, drag = 3, life = { 0.3, 0.5 }, grow = 0.2, blend = "ADD" },
  ring    = { tex = "ring", size = { 16, 16 }, speed = { 0, 0 }, life = { 0.4, 0.4 }, grow = 7, fade = 0.1, blend = "ADD", alpha = 0.9 },
  -- (1.9.1) a drop falling from a dripping ceiling in the Flooded Deadmines
  drip    = { cells = { "drop" }, size = { 7, 9 }, speed = { 0, 8 }, angle = -pi / 2, spread = 0.2, gravity = 520, life = { 0.45, 0.6 },
              alpha = 0.9, fade = 0.85 },
}

local function rnd(r, k) return (r[1] + (r[2] - r[1]) * random()) * (k or 1) end

-- all textures are made up front (max), so emitting never makes one; a full pool reuses the oldest
function MK.Particles(parent, opts)
  opts = opts or {}
  local layer = CreateFrame("Frame", nil, parent)
  layer:SetAllPoints()
  level(layer, parent, opts.level or 40)
  local P = { live = {}, n = 0, pool = {}, layer = layer, max = opts.max or 64 }
  for i = 1, P.max do
    local t = layer:CreateTexture(nil, "OVERLAY")
    t:SetTexture(ART .. "particles"); t:Hide()
    P.pool[i] = { t = t, tex = "particles" }
  end
  P.free = P.max
  local function take(self)
    if self.free > 0 then
      local p = self.pool[self.free]
      self.pool[self.free] = nil
      self.free = self.free - 1
      return p
    end
    -- every texture is busy: the oldest goes
    local p = self.live[1]
    for i = 1, self.n - 1 do self.live[i] = self.live[i + 1] end
    self.live[self.n] = nil
    self.n = self.n - 1
    return p
  end
  function P:Emit(x, y, n, preset, o)
    local spec = MK.PRESETS[preset] or MK.PRESETS.sparkle
    local count = 0
    for _ = 1, max(0, floor(n or 1)) do
      local p = take(self)
      if not p then break end
      local t = p.t
      local tex = spec.tex or "particles"
      if p.tex ~= tex then t:SetTexture(ART .. tex); p.tex = tex end
      if spec.tex then t:SetTexCoord(0, 1, 0, 1)
      else
        local q = CELL_TC[spec.cells[random(1, #spec.cells)]]
        t:SetTexCoord(q[1], q[2], q[3], q[4])
      end
      if t.SetBlendMode then t:SetBlendMode(spec.blend or "BLEND") end
      local col = (o and o.color) or spec.color
      if col then t:SetVertexColor(col[1], col[2], col[3]) else t:SetVertexColor(1, 1, 1) end
      p.size = rnd(spec.size, o and o.size)
      t:SetSize(p.size, p.size)
      local a = ((o and o.angle) or spec.angle or 0) + (random() - 0.5) * ((o and o.spread) or spec.spread or 0)
      local sp = rnd(spec.speed, o and o.power)
      p.x, p.y, p.vx, p.vy = x, y, cos(a) * sp, -sin(a) * sp   -- y grows downwards
      p.rot, p.vr = random() * 6.28, (random() - 0.5) * 2 * (spec.spin or 0)
      p.age, p.life = 0, max(0.05, rnd(spec.life, o and o.life))
      p.spec, p.alpha, p.phase = spec, spec.alpha or 1, random() * 6.28
      t:SetAlpha(p.alpha); t:Show()
      self.n = self.n + 1
      self.live[self.n] = p
      count = count + 1
    end
    return count
  end
  function P:Update(e)
    local i = 1
    while i <= self.n do
      local p = self.live[i]
      p.age = p.age + e
      if p.age >= p.life then
        p.t:Hide()
        self.live[i] = self.live[self.n]
        self.live[self.n] = nil
        self.n = self.n - 1
        self.free = self.free + 1
        self.pool[self.free] = p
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
        i = i + 1
      end
    end
  end
  -- everything moved by (dx, dy) (the world under the particles scrolled)
  function P:Shift(dx, dy)
    for i = 1, self.n do local p = self.live[i]; p.x, p.y = p.x + dx, p.y + dy end
  end
  function P:Clear()
    for i = self.n, 1, -1 do
      local p = self.live[i]
      p.t:Hide()
      self.live[i] = nil
      self.free = self.free + 1
      self.pool[self.free] = p
    end
    self.n = 0
  end
  function P:Live() return self.n end
  return P
end

---------------------------------------------------------------- floating text
local GOLD = { 1, 0.85, 0.3 }
function MK.Floats(parent, opts)
  opts = opts or {}
  local layer = CreateFrame("Frame", nil, parent)
  layer:SetAllPoints()
  level(layer, parent, opts.level or 45)
  local F = { list = {}, max = opts.max or 8, layer = layer }
  for i = 1, F.max do
    local fs = layer:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
    if fs.SetShadowOffset then fs:SetShadowOffset(1, -1) end
    fs:Hide()
    F.list[i] = { fs = fs, active = false, age = 0, x = 0, y = 0, life = 1 }
  end
  function F:Add(text, x, y, col, big)
    local f, oldest = nil, nil
    for _, it in ipairs(self.list) do
      if not it.active then f = it; break end
      if not oldest or it.age > oldest.age then oldest = it end
    end
    f = f or oldest
    if f.big ~= (big and true or false) then
      f.big = big and true or false
      f.fs:SetFontObject(big and "GameFontNormalHuge" or "GameFontNormalLarge")
    end
    f.fs:SetText(text)
    -- (1.9.1 review) lines that come up together (a new layer, its TapCoins, a deepest row, First steps done) stack one
    -- under another instead of drawing over each other: a young line near this one pushes it down a line
    local lh = big and 24 or 19
    for _ = 1, self.max do
      local moved = false
      for _, o in ipairs(self.list) do
        if o ~= f and o.active and o.age < o.life * 0.6 and abs(o.x - x) < 260 then
          local oy = o.y - 46 * MK.Ease.out(o.age / o.life)
          local olh = o.big and 24 or 19
          if abs(oy - y) < (lh + olh) / 2 then y = oy + (lh + olh) / 2; moved = true end
        end
      end
      if not moved then break end
    end
    col = col or GOLD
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
          f.fs:ClearAllPoints(); f.fs:SetPoint("CENTER", layer, "TOPLEFT", f.x, -(f.y - 46 * MK.Ease.out(p)))
          f.fs:SetAlpha(p < 0.08 and p / 0.08 or p < 0.6 and 1 or (1 - p) / 0.4)
        end
      end
    end
  end
  function F:Shift(dx, dy)
    for _, f in ipairs(self.list) do if f.active then f.x, f.y = f.x + dx, f.y + dy end end
  end
  function F:Clear() for _, f in ipairs(self.list) do f.active = false; f.fs:Hide() end end
  return F
end

---------------------------------------------------------------- screen bump (the view applies dx, dy)
function MK.Shaker()
  local S = { amp = 0, t = 0, dur = 0 }
  function S:Kick(amount, secs) self.amp = max(self.amp, amount or 2); self.dur = secs or 0.2; self.t = 0 end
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

---------------------------------------------------------------- takeover views
MK.BACK_W = 110   -- the Back button on the sign ("Back to Professions" fits)
function MK.Takeover(win, opts)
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
  local textX = opts.icon and 52 or 18
  if opts.icon then
    local ic = sign:CreateTexture(nil, "OVERLAY"); ic:SetSize(30, 30); ic:SetPoint("LEFT", 16, 0)
    ic:SetTexture(TCF.Icon and TCF.Icon(opts.icon) or opts.icon); ic:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    sign.icon = ic
  end
  -- wideSub: the Back button sits top right beside the title, and the line under them gets the sign's
  -- whole width (the mine's "where you are, and the deepest row" line)
  sign.title = U.Text(sign, "GameFontNormalLarge", opts.title or "", "LEFT"); sign.title:SetPoint("TOPLEFT", textX, opts.wideSub and -11 or -12)
  sign.title:SetTextColor(1, 0.86, 0.45)
  -- (1.9.1 review) a long title in a smaller size, so it stays on its line beside the Back button ("The Fargodeep Claim")
  if opts.titleSize and sign.title.SetFont then sign.title:SetFont(STANDARD_TEXT_FONT or "Fonts\\FRIZQT__.TTF", opts.titleSize, "") end
  sign.sub = U.Text(sign, "GameFontHighlightSmall", opts.sub or "", "LEFT"); sign.sub:SetPoint("TOPLEFT", sign.title, "BOTTOMLEFT", 0, -2)
  sign.sub:SetTextColor(0.95, 0.88, 0.75)
  local backText = opts.backText or (cv.homeTab == win.TAB_PROFESSIONS and "Back to Professions" or "Back")
  cv.back = U.Button(sign, backText, MK.BACK_W, 22, function() cv:Close(); TCF:PlaySound("click") end)
  if opts.wideSub then cv.back:SetPoint("TOPRIGHT", sign, "TOPRIGHT", -14, -8) else cv.back:SetPoint("RIGHT", sign, "RIGHT", -14, 0) end
  if cv.back.SetNormalFontObject then cv.back:SetNormalFontObject("GameFontNormalSmall"); cv.back:SetHighlightFontObject("GameFontHighlightSmall") end
  level(cv.back, sign, 2)
  sign.back = cv.back
  local textW = 316 - textX - MK.BACK_W - 20
  sign.titleW, sign.subW = textW, opts.wideSub and (316 - textX - 18) or textW
  sign.title:SetWidth(sign.titleW); sign.sub:SetWidth(sign.subW)
  if opts.wideSub then sign.sub:ClearAllPoints(); sign.sub:SetPoint("TOPLEFT", sign, "TOPLEFT", textX, -36) end
  if sign.title.SetWordWrap then sign.title:SetWordWrap(false); sign.sub:SetWordWrap(false) end
  cv.top = CreateFrame("Frame", nil, cv); cv.top:SetSize(870, 26); cv.top:SetPoint("TOPLEFT", 9, -4)
  cv.area = CreateFrame("Frame", nil, cv); cv.area:SetSize(870, 456); cv.area:SetPoint("TOPLEFT", 9, -32)
  U.Tip(cv.back, function(tt)
    tt:AddLine(backText, 1, 0.82, 0)
    tt:AddLine(opts.backTip or "Back to the Professions page.", 1, 1, 1, true)
  end)
  function cv:SetSign(title, sub)
    if title and title ~= self.signTitle then self.signTitle = title; sign.title:SetText(title) end
    if sub and sub ~= self.signSub then self.signSub = sub; sign.sub:SetText(sub) end
  end
  function cv:IsOpen() return self.open end
  -- one takeover at a time: opening one first closes any other open on the same home tab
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
      win.compactChar = nil   -- (compact: a view that opens shows, not hidden under the character view)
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
  TCF.TAKEOVERS[#TCF.TAKEOVERS + 1] = cv
  return cv
end
