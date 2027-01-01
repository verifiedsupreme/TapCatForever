-- TapCatForever: the Neon Arcade window look (db.ui.skin = "neon"; Skin.lua). A sharp arcade HUD: deep ink glass
-- panels with cut corners and an inner glow, a cyan to magenta accent on the lit sidebar row, tabs and bars,
-- Inter for text and JetBrains Mono for small labels and numbers (Fonts/, OFL), a left sidebar in place of the
-- two rows of tabs, and a showcase frame round every picture of the cat and the 3D models.
--
-- Only looks change here: the pages, their text and what every button does stay as they are. Art is
-- Art/skin/neon/*.tga (tools/make_skin_neon_art.py).
local ADDON, TCF = ...

local ART = TCF.ART_PATH .. "skin\\neon\\"
local FONT = "Interface\\AddOns\\TapCatForever\\Fonts\\"
local BT = BackdropTemplateMixin and "BackdropTemplate" or nil
local floor, max, min = math.floor, math.max, math.min

local S = { key = "neon", name = "Neon Arcade", navW = 156 }

-- colours
local CYAN, MAGENTA = { 0.13, 0.90, 1.00 }, { 1.00, 0.24, 0.95 }
local GOLD = { 1, 0.82, 0 }
local TEXT, MUTED, WHITE = { 0.90, 0.94, 1.00 }, { 0.54, 0.60, 0.72 }, { 0.97, 0.98, 1.00 }
local INK = { 0.043, 0.055, 0.102 }
S.colors = {
  panel = { 0.070, 0.086, 0.155 }, border = { 0.20, 0.34, 0.52, 1 }, stage = { 0.050, 0.065, 0.125 },
  accent = CYAN, accent2 = MAGENTA, text = TEXT, muted = MUTED, gold = GOLD,
}

S.tex = {}
for _, n in ipairs({ "edge", "bg", "accent_h", "accent_v", "accent_fade", "glow", "floor", "vignette", "fade_b", "bar",
                     "bar_accent", "tile", "tile_fill", "check", "check_mark", "check_hl", "close", "close_hi", "sign",
                     "chessboard", "logo", "diamond" }) do
  S.tex[n] = ART .. n
end
local TX = S.tex

-- backdrops: one chamfered edge (the top-left and bottom-right corners cut) at different sizes; the centre is
-- inset a quarter of the edge, so it stays inside the cut corners
local function bd(edge)
  local i = edge / 4
  return { bgFile = TX.bg, edgeFile = TX.edge, tile = false, edgeSize = edge, insets = { left = i, right = i, top = i, bottom = i } }
end
S.backdrops = { panel = bd(12), dialog = bd(16), button = bd(8), slot = bd(10) }

-- fonts: the game's font objects the pages use, remade in Inter / JetBrains Mono at the same sizes
local INTER_M, INTER_SB, INTER_B, DISPLAY = "Inter-Medium.otf", "Inter-SemiBold.otf", "Inter-Bold.otf", "InterDisplay-ExtraBold.otf"
local MONO_M, MONO_B, MONO_XB = "JetBrainsMono-Medium.ttf", "JetBrainsMono-Bold.ttf", "JetBrainsMono-ExtraBold.ttf"
local GREEN, RED = { 0.35, 1, 0.55 }, { 1, 0.35, 0.42 }
local FONTDEFS = {
  -- name = { file, size, flags, colour, shadow }
  GameFontNormal = { INTER_SB, 11.5, "", GOLD }, GameFontHighlight = { INTER_M, 11.5, "", TEXT },
  GameFontDisable = { INTER_M, 11.5, "", MUTED }, GameFontGreen = { INTER_SB, 11.5, "", GREEN },
  GameFontRed = { INTER_SB, 11.5, "", RED }, GameFontWhite = { INTER_M, 11.5, "", WHITE },
  GameFontNormalSmall = { INTER_SB, 9.5, "", GOLD }, GameFontHighlightSmall = { INTER_M, 9.5, "", TEXT },
  GameFontDisableSmall = { INTER_M, 9.5, "", MUTED }, GameFontRedSmall = { INTER_SB, 9.5, "", RED },
  GameFontGreenSmall = { INTER_SB, 9.5, "", GREEN },
  GameFontNormalMed1 = { INTER_SB, 12.5, "", GOLD }, GameFontHighlightMedium = { INTER_M, 13.5, "", TEXT },
  GameFontNormalMed3 = { INTER_SB, 13.5, "", GOLD },
  GameFontNormalLarge = { INTER_B, 15.5, "", WHITE }, GameFontHighlightLarge = { INTER_B, 15.5, "", WHITE },
  GameFontDisableLarge = { INTER_B, 15.5, "", MUTED },
  GameFontNormalHuge = { DISPLAY, 20, "", WHITE }, GameFontHighlightHuge = { DISPLAY, 20, "", WHITE },
  NumberFontNormal = { MONO_B, 12.5, "OUTLINE", WHITE, false }, NumberFontNormalSmall = { MONO_B, 10.5, "OUTLINE", WHITE, false },
  NumberFontNormalLarge = { MONO_B, 15, "OUTLINE", WHITE, false }, NumberFontNormalYellow = { MONO_B, 12.5, "OUTLINE", GOLD, false },
  ChatFontNormal = { INTER_M, 12.5, "", TEXT },
}
-- the look's own fonts
local OWN = {
  Btn = { INTER_SB, 11, "", { 0.84, 0.90, 1.00 } }, BtnHi = { INTER_SB, 11, "", WHITE }, BtnDis = { INTER_SB, 11, "", { 0.40, 0.45, 0.56 } },
  BtnSmall = { INTER_SB, 9.5, "", { 0.84, 0.90, 1.00 } }, BtnSmallHi = { INTER_SB, 9.5, "", WHITE },
  BtnHuge = { INTER_B, 18, "", { 0.88, 0.93, 1.00 } },
  Nav = { INTER_SB, 11.5, "", { 0.66, 0.73, 0.86 } }, NavHi = { INTER_B, 11.5, "", WHITE },
  Section = { MONO_B, 8.5, "", { 0.36, 0.47, 0.63 } },
  Title = { DISPLAY, 22, "", WHITE }, Sub = { INTER_M, 10.5, "", MUTED },
  Mono = { MONO_M, 9.5, "", TEXT }, MonoLabel = { MONO_B, 8.5, "", { 0.45, 0.80, 0.95 } },
  Coins = { MONO_XB, 15, "", WHITE }, Badge = { MONO_B, 8.5, "", WHITE, false },
  Float = { MONO_XB, 17, "OUTLINE", WHITE, false }, FloatBig = { MONO_XB, 28, "THICKOUTLINE", WHITE, false },
  Sign = { DISPLAY, 17, "", WHITE },
  SceneName = { INTER_SB, 9, "", { 1.00, 0.82, 0.00 } },
}

local F = {}          -- own font name -> font object name
S.fonts = {}          -- the game's font name -> the look's
S.fontMap = {}        -- the game's font object -> the look's name (the walker, S.Apply)
S.btnFontMap = {}     -- the same for a button's label (button fonts are lighter)

local function makeFont(n, d, base)
  local f = _G[n] or CreateFont(n)
  local ok = f.SetFont and f:SetFont(FONT .. d[1], d[2], d[3] or "")
  if ok == false and base and _G[base] and f.CopyFontObject then f:CopyFontObject(_G[base]) end   -- a client that can't read the file
  local c = d[4] or TEXT
  if f.SetTextColor then f:SetTextColor(c[1], c[2], c[3]) end
  if d[5] == false then
    if f.SetShadowOffset then f:SetShadowOffset(0, 0) end
  else
    if f.SetShadowColor then f:SetShadowColor(0, 0, 0, 0.85) end
    if f.SetShadowOffset then f:SetShadowOffset(1, -1) end
  end
  return n
end

function S:Init()
  if not CreateFont then error("no CreateFont") end
  for name, d in pairs(FONTDEFS) do
    local n = makeFont("TapCatForeverNeon_" .. name, d, name)
    self.fonts[name] = n
    if _G[name] then self.fontMap[_G[name]] = n end
  end
  for name, d in pairs(OWN) do F[name] = makeFont("TapCatForeverNeonOwn_" .. name, d, "GameFontHighlight") end
  local bmap = { GameFontNormal = F.Btn, GameFontHighlight = F.BtnHi, GameFontDisable = F.BtnDis,
                 GameFontNormalSmall = F.BtnSmall, GameFontHighlightSmall = F.BtnSmallHi, GameFontDisableSmall = F.BtnDis,
                 GameFontNormalHuge = F.BtnHuge, GameFontHighlightHuge = F.BtnHuge }
  for name, n in pairs(bmap) do if _G[name] then self.btnFontMap[_G[name]] = n end end
  for name, n in pairs(self.fonts) do self.fontMap[_G[n]] = nil end
  S.F = F
  S.float = { normal = F.Float, big = F.FloatBig, dy = 28,
    color = function(r, g, b, big)
      -- crits magenta, plain hits ice white, taps cyan; heals, hurts and the rest keep their colours
      if big then return MAGENTA[1], 0.45, MAGENTA[3] end
      if r == 1 and g == 1 and b == 1 then return 0.86, 0.97, 1 end
      if r == 0.55 and g == 0.85 and b == 1 then return CYAN[1], CYAN[2], CYAN[3] end
      return r, g, b
    end }
end

---------------------------------------------------------------- small helpers
local function tex(parent, path, layer, sub)
  local t = parent:CreateTexture(nil, layer or "ARTWORK", nil, sub or 0)
  if path then t:SetTexture(path) end
  return t
end
local function col(parent, r, g, b, a, layer, sub)
  local t = parent:CreateTexture(nil, layer or "ARTWORK", nil, sub or 0)
  t:SetColorTexture(r, g, b, a or 1)
  return t
end
local function lift(f, parent, plus)
  if f.SetFrameLevel and parent and parent.GetFrameLevel then pcall(f.SetFrameLevel, f, (parent:GetFrameLevel() or 1) + plus) end
end
local function fontOf(fs, name) if fs and fs.SetFontObject and name then fs:SetFontObject(name) end end

-- a frame's scripts chained after the look's own (hover and press visuals): a page that sets OnEnter for its
-- tooltip keeps it, and the look's handler runs first
local HOOKED = { OnEnter = true, OnLeave = true, OnMouseDown = true, OnMouseUp = true }
local function chainScripts(f, handlers, now)
  local set = f.SetScript
  f.neonHandlers = handlers
  f.SetScript = function(self, k, fn)
    local h = HOOKED[k] and self.neonHandlers[k]
    if h then
      return set(self, k, function(...) h(...); if fn then return fn(...) end end)
    end
    return set(self, k, fn)
  end
  -- (now: the look's handlers go on at once; else only with the page's own, so a frame the page never
  -- gave mouse scripts stays as it was)
  if now then for k, h in pairs(handlers) do set(f, k, h) end end
end

---------------------------------------------------------------- panels
local PANEL_BORDER = S.colors.border
function S.PanelStyle(f, alpha)
  if not f.SetBackdrop then return end
  f:SetBackdrop(S.backdrops.panel)
  local c = S.colors.panel
  f:SetBackdropColor(c[1], c[2], c[3], alpha or 0.85)
  f:SetBackdropBorderColor(PANEL_BORDER[1], PANEL_BORDER[2], PANEL_BORDER[3], 1)
  -- a row with a tooltip lights up under the mouse
  chainScripts(f, {
    OnEnter = function(self)
      if not self.SetBackdropBorderColor or self.neonLit then return end
      self.neonLit = { self:GetBackdropBorderColor() }
      self.neonLitBg = { self:GetBackdropColor() }
      local b = self.neonLit
      self:SetBackdropBorderColor(min(1, b[1] * 0.5 + CYAN[1] * 0.6), min(1, b[2] * 0.5 + CYAN[2] * 0.6), min(1, b[3] * 0.5 + CYAN[3] * 0.6), 1)
      local g = self.neonLitBg
      self:SetBackdropColor(min(1, g[1] + 0.035), min(1, g[2] + 0.045), min(1, g[3] + 0.07), g[4])
    end,
    OnLeave = function(self)
      local b, g = self.neonLit, self.neonLitBg
      self.neonLit, self.neonLitBg = nil, nil
      if b then self:SetBackdropBorderColor(b[1], b[2], b[3], b[4]) end
      if g then self:SetBackdropColor(g[1], g[2], g[3], g[4]) end
    end,
  })
end

---------------------------------------------------------------- buttons
-- The look's button: a chamfered glass plate. States by script: hover lights the outline, a press darkens it,
-- the lit state (LockHighlight, the chosen tab or view) gets the accent wash and an accent underline.
local PRIMARY = { ["Equip best"] = true, ["Start Adventure"] = true, ["New game"] = true, ["Forge"] = true, ["Browse"] = true, ["Buy x1"] = true }
local function paintButton(b)
  local st = b.neon
  if not st then return end
  local bgc, brc
  if st.disabled then bgc, brc = { 0.055, 0.065, 0.105, 0.85 }, { 0.20, 0.23, 0.30, 1 }
  elseif st.down then bgc, brc = { 0.040, 0.055, 0.110, 1 }, { 0.55, 0.96, 1.00, 1 }
  elseif st.locked then bgc, brc = { 0.085, 0.120, 0.230, 1 }, { 0.32, 0.86, 1.00, 1 }
  elseif st.over then bgc, brc = { 0.105, 0.150, 0.270, 1 }, { 0.45, 0.92, 1.00, 1 }
  elseif st.primary then bgc, brc = { 0.075, 0.110, 0.200, 0.98 }, { 0.22, 0.78, 0.95, 1 }
  else bgc, brc = { 0.070, 0.088, 0.160, 0.96 }, { 0.23, 0.38, 0.56, 1 } end
  if b.SetBackdropColor then
    b:SetBackdropColor(bgc[1], bgc[2], bgc[3], bgc[4]); b:SetBackdropBorderColor(brc[1], brc[2], brc[3], brc[4])
  end
  st.wash:SetShown(st.locked and not st.disabled)
  st.line:SetShown(st.locked and not st.disabled)
  local glow = (not st.disabled) and (st.over and 0.22 or (st.primary and 0.14) or (st.locked and 0.10)) or nil
  if glow then st.glow:SetAlpha(glow); st.glow:Show() else st.glow:Hide() end
  -- the label: white while lit (only when the look's own font is on it: a page may have set its own)
  local fo = b.GetNormalFontObject and b:GetNormalFontObject()
  local want = (st.locked and not st.disabled) and F.BtnHi or F.Btn
  if fo == _G[F.Btn] or fo == _G[F.BtnHi] then
    if fo ~= _G[want] and b.SetNormalFontObject then b:SetNormalFontObject(want) end
  end
end
S.PaintButton = paintButton

function S.MakeButton(parent, w, h)
  local b = CreateFrame("Button", nil, parent, BT)
  b:SetSize(w or 100, h or 22)
  if b.SetBackdrop then b:SetBackdrop(S.backdrops.button) end
  b:SetNormalFontObject(F.Btn); b:SetHighlightFontObject(F.BtnHi); b:SetDisabledFontObject(F.BtnDis)
  if b.SetPushedTextOffset then b:SetPushedTextOffset(0, -1) end
  local st = {}
  b.neon = st
  -- the lit state: the accent, faint across the plate and bright along its foot
  st.wash = tex(b, TX.accent_h, "ARTWORK", 1); st.wash:SetPoint("TOPLEFT", 2, -2); st.wash:SetPoint("BOTTOMRIGHT", -2, 2); st.wash:SetAlpha(0.20)
  st.line = tex(b, TX.accent_h, "ARTWORK", 2); st.line:SetPoint("BOTTOMLEFT", 3, 1); st.line:SetPoint("BOTTOMRIGHT", -3, 1); st.line:SetHeight(2)
  st.glow = tex(b, TX.glow, "ARTWORK", 0); st.glow:SetPoint("TOPLEFT", -10, 8); st.glow:SetPoint("BOTTOMRIGHT", 10, -8)
  st.glow:SetVertexColor(CYAN[1], CYAN[2], CYAN[3]); st.glow:SetBlendMode("ADD")
  chainScripts(b, {
    OnEnter = function(self) self.neon.over = true; paintButton(self) end,
    OnLeave = function(self) self.neon.over = nil; self.neon.down = nil; paintButton(self) end,
    OnMouseDown = function(self) if self.neon.disabled then return end; self.neon.down = true; paintButton(self) end,
    OnMouseUp = function(self) self.neon.down = nil; paintButton(self) end,
  }, true)
  -- the chosen state, as UIPanelButtonTemplate shows it with LockHighlight
  b.LockHighlight = function(self) self.neon.locked = true; paintButton(self) end
  b.UnlockHighlight = function(self) self.neon.locked = nil; paintButton(self) end
  local en, dis, set = b.Enable, b.Disable, b.SetEnabled
  b.Enable = function(self) en(self); self.neon.disabled = nil; paintButton(self) end
  b.Disable = function(self) dis(self); self.neon.disabled = true; self.neon.down = nil; paintButton(self) end
  b.SetEnabled = function(self, v) if v then self:Enable() else self:Disable() end end
  local setText = b.SetText
  b.SetText = function(self, t)
    setText(self, t)
    local plain = type(t) == "string" and t:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "") or nil
    local p = plain and PRIMARY[plain] or nil
    if p ~= self.neon.primary then self.neon.primary = p; paintButton(self) end
  end
  paintButton(b)
  return b
end

---------------------------------------------------------------- gear slots, selection rings, bars
function S.SlotStyle(b)
  if b.SetBackdrop then b:SetBackdrop(S.backdrops.slot) end
  if b.SetHighlightTexture then
    b:SetHighlightTexture(TX.tile, "ADD")
    local h = b.GetHighlightTexture and b:GetHighlightTexture()
    if h then h:SetVertexColor(CYAN[1], CYAN[2], CYAN[3], 0.9) end
  end
end

-- a selection ring (a chosen slot, class, profession): the chamfered tile lit in the accent
function S.SelTex(t)
  if not t then return end
  t:SetTexture(TX.tile); t:SetBlendMode("ADD"); t:SetVertexColor(CYAN[1], CYAN[2], CYAN[3], 1)
end

-- a status bar: the glossy bar texture, tinted as the page colours it (kind "xp": the accent gradient)
function S.Bar(bar, kind)
  if not (bar and bar.SetStatusBarTexture) or bar.neonBar then return end
  bar.neonBar = true
  local r, g, b, a = 1, 1, 1, 1
  if bar.GetStatusBarColor then r, g, b, a = bar:GetStatusBarColor() end
  -- a plain blue progress bar (no meaning in its colour) takes the accent gradient
  if not kind and (b or 0) > 0.75 and (r or 0) < 0.35 and (g or 0) < 0.6 then kind = "progress" end
  if kind == "xp" or kind == "progress" then
    bar:SetStatusBarTexture(TX.bar_accent); bar:SetStatusBarColor(1, 1, 1, 1)
  else
    bar:SetStatusBarTexture(TX.bar); bar:SetStatusBarColor(r or 1, g or 1, b or 1, a or 1)
  end
  -- a hairline frame round it
  if not bar.neonFrame then
    local fr = CreateFrame("Frame", nil, bar)
    fr:SetPoint("TOPLEFT", -1, 1); fr:SetPoint("BOTTOMRIGHT", 1, -1)
    lift(fr, bar, 2)
    for _, side in ipairs({ { "TOPLEFT", "TOPRIGHT", 0, 1 }, { "BOTTOMLEFT", "BOTTOMRIGHT", 0, 1 }, { "TOPLEFT", "BOTTOMLEFT", 1, 0 }, { "TOPRIGHT", "BOTTOMRIGHT", 1, 0 } }) do
      local l = col(fr, 0.30, 0.45, 0.65, 0.55, "OVERLAY")
      l:SetPoint(side[1]); l:SetPoint(side[2])
      if side[3] == 1 then l:SetWidth(1) else l:SetHeight(1) end
    end
    bar.neonFrame = fr
  end
end

---------------------------------------------------------------- the walker: what the hooks don't reach
local function near(a, b) return math.abs((a or 0) - (b or 0)) < 0.02 end
local function remapFontString(fs)
  local fo = fs.GetFontObject and fs:GetFontObject()
  local n = fo and S.fontMap[fo]
  if not n then return end
  local r, g, b, a = fs:GetTextColor()
  local cr, cg, cb = 1, 1, 1
  if fo.GetTextColor then cr, cg, cb = fo:GetTextColor() end
  fs:SetFontObject(n)
  -- a colour the page set (a class colour, an item's quality) stays
  if r and not (near(r, cr) and near(g, cg) and near(b, cb)) then fs:SetTextColor(r, g, b, a) end
end

local function skinCheck(c)
  if c.neonCheck then return end
  c.neonCheck = true
  c:SetNormalTexture(TX.check); c:SetPushedTexture(TX.check)
  c:SetHighlightTexture(TX.check_hl, "ADD")
  c:SetCheckedTexture(TX.check_mark)
  if c.SetDisabledCheckedTexture then
    c:SetDisabledCheckedTexture(TX.check_mark)
    local d = c.GetDisabledCheckedTexture and c:GetDisabledCheckedTexture()
    if d and d.SetDesaturated then d:SetDesaturated(true) end
  end
end

local function skinEdit(e)
  if e.neonInput then return end
  e.neonInput = true
  local name = e.GetName and e:GetName()
  for _, k in ipairs({ "Left", "Middle", "Right", "Mid" }) do
    local t = e[k] or (name and _G[name .. k])
    if type(t) == "table" and t.Hide then t:Hide() end
  end
  local bg = col(e, 0.030, 0.040, 0.080, 0.92, "BACKGROUND", -2)
  bg:SetPoint("TOPLEFT", -5, 2); bg:SetPoint("BOTTOMRIGHT", 2, -2)
  local line = tex(e, TX.accent_h, "BORDER"); line:SetPoint("BOTTOMLEFT", bg, "BOTTOMLEFT", 0, 0); line:SetPoint("BOTTOMRIGHT", bg, "BOTTOMRIGHT", 0, 0)
  line:SetHeight(1); line:SetAlpha(0.8)
  local top = col(e, 0.30, 0.45, 0.65, 0.5, "BORDER"); top:SetPoint("TOPLEFT", bg); top:SetPoint("TOPRIGHT", bg); top:SetHeight(1)
end

local function skinSlider(s)
  if s.neonSlider then return end
  s.neonSlider = true
  if s.SetThumbTexture then
    s:SetThumbTexture(TX.tile_fill)
    local t = s.GetThumbTexture and s:GetThumbTexture()
    if t then t:SetSize(12, 16); t:SetVertexColor(CYAN[1], CYAN[2], CYAN[3], 1) end
  end
  if s.SetBackdrop and s.GetBackdrop and s:GetBackdrop() then
    s:SetBackdrop(S.backdrops.button); s:SetBackdropColor(0.03, 0.04, 0.08, 0.95); s:SetBackdropBorderColor(0.25, 0.40, 0.60, 1)
  end
end

local function remapButtonFonts(b)
  if not b.GetNormalFontObject then return end
  local fo = b:GetNormalFontObject()
  local n = fo and S.btnFontMap[fo]
  if n then
    b:SetNormalFontObject(n)
    local hi = b.GetHighlightFontObject and b:GetHighlightFontObject()
    local hn = hi and S.btnFontMap[hi]
    if hn and b.SetHighlightFontObject then b:SetHighlightFontObject(hn) end
    if b.neon then paintButton(b) end
  end
end

-- a frame given the look's backdrop and no colour of its own (the game's default is white) gets the ink
local function inkBackdrop(f)
  local bdt = f.GetBackdrop and f:GetBackdrop()
  if not (bdt and (bdt == S.backdrops.panel or bdt == S.backdrops.dialog)) or not f.GetBackdropColor then return end
  local r, g, b = f:GetBackdropColor()
  if r and r > 0.98 and g > 0.98 and b > 0.98 then
    local c = bdt == S.backdrops.dialog and INK or S.colors.panel
    f:SetBackdropColor(c[1], c[2], c[3], 1)
    if f.SetBackdropBorderColor and f.GetBackdropBorderColor then
      local br, bg2, bb = f:GetBackdropBorderColor()
      if br and br > 0.98 and bg2 > 0.98 and bb > 0.98 then f:SetBackdropBorderColor(PANEL_BORDER[1], PANEL_BORDER[2], PANEL_BORDER[3], 1) end
    end
  end
end

local function walk(f, depth)
  if depth > 40 or f.neonSkip then return end
  inkBackdrop(f)
  local regions = { f:GetRegions() }
  for i = 1, #regions do
    local r = regions[i]
    if r and r.GetObjectType and r:GetObjectType() == "FontString" then remapFontString(r) end
  end
  local t = f.GetObjectType and f:GetObjectType()
  if t == "StatusBar" then S.Bar(f)
  elseif t == "CheckButton" then skinCheck(f)
  elseif t == "EditBox" then skinEdit(f)
  elseif t == "Slider" then skinSlider(f)
  elseif t == "Button" then remapButtonFonts(f) end
  local kids = { f:GetChildren() }
  for i = 1, #kids do
    local c = kids[i]
    if c and c.GetRegions then walk(c, depth + 1) end
  end
end
function S.Apply(root)
  if root and root.GetRegions then
    local ok, err = pcall(walk, root, 0)
    if not ok and TCF.Debug then TCF:Debug("neon walk: " .. tostring(err)) end
  end
end

---------------------------------------------------------------- the window
local function logoTex(parent)
  local t = tex(parent, TX.logo, "OVERLAY")
  t:SetSize(148, 37)
  return t
end

-- a currency chip behind a readout: the slot plate, from a little left of the text to past its end
local function chip(win, anchor, padL, padR)
  local c = CreateFrame("Frame", nil, win, BT)
  c:SetPoint("LEFT", anchor, "LEFT", -padL, 0); c:SetPoint("RIGHT", anchor, "RIGHT", padR, 0); c:SetHeight(26)
  if c.SetBackdrop then
    c:SetBackdrop(S.backdrops.slot); c:SetBackdropColor(0.05, 0.07, 0.13, 0.95); c:SetBackdropBorderColor(0.22, 0.40, 0.58, 1)
  end
  lift(c, win, 1)
  local l = tex(c, TX.accent_h, "ARTWORK"); l:SetPoint("BOTTOMLEFT", 4, 1); l:SetPoint("BOTTOMRIGHT", -4, 1); l:SetHeight(1); l:SetAlpha(0.7)
  return c
end

function S.WindowFrame(win)
  local P = win.parts
  S.win = win
  if win.SetBackdrop then
    win:SetBackdrop(S.backdrops.dialog)
    win:SetBackdropColor(INK[1], INK[2], INK[3], 0.98)
    win:SetBackdropBorderColor(0.24, 0.42, 0.62, 1)
  end
  -- the sidebar's dark strip and the header's glass band (placed by S.LayoutNav)
  local side = col(win, 0.028, 0.036, 0.070, 0.96, "BACKGROUND", 2)
  local sideLine = tex(win, TX.accent_v, "BORDER", 1); sideLine:SetWidth(1); sideLine:SetAlpha(0.45)
  local head = tex(win, TX.bg, "BACKGROUND", 1); head:SetVertexColor(0.085, 0.105, 0.190, 0.9)
  local headLine = col(win, 0.25, 0.40, 0.60, 0.35, "BORDER", 1); headLine:SetHeight(1)
  local headAcc = tex(win, TX.accent_fade, "BORDER", 2); headAcc:SetHeight(1); headAcc:SetAlpha(0.9)
  win.neonChrome = { side = side, sideLine = sideLine, head = head, headLine = headLine, headAcc = headAcc }
  -- the wordmark in place of the title (the same words), the version under it
  local logo = logoTex(win)
  win.neonLogo = logo
  if P.title then P.title:Hide() end
  if P.ver then fontOf(P.ver, F.Mono); P.ver:SetTextColor(MUTED[1], MUTED[2], MUTED[3]) end
  -- the close button
  if P.close then
    P.close:SetNormalTexture(TX.close); P.close:SetPushedTexture(TX.close_hi); P.close:SetHighlightTexture(TX.close_hi, "BLEND")
    P.close:SetSize(30, 30); P.close:ClearAllPoints(); P.close:SetPoint("TOPRIGHT", -8, -8)
  end
  -- TapCoins and the Treasure Bag in chips
  if P.coins then
    fontOf(P.coins, F.Coins)
    win.neonCoinChip = chip(win, P.coins, 10, 6)
    -- (the readout moves into the chip, so the chip draws under it)
    if P.coins.SetParent then P.coins:SetParent(win.neonCoinChip); P.coins:SetDrawLayer("OVERLAY") end
  end
  if P.bagLabel then
    fontOf(P.bagLabel, F.MonoLabel)
    if P.bagBtn then P.bagLabel:ClearAllPoints(); P.bagLabel:SetPoint("RIGHT", P.bagBtn, "LEFT", -10, 0) end
  end
  if P.bagBtn then
    local ring = tex(P.bagBtn, TX.tile, "OVERLAY", 1); ring:SetPoint("TOPLEFT", -4, 4); ring:SetPoint("BOTTOMRIGHT", 4, -4)
    ring:SetVertexColor(0.35, 0.60, 0.85, 0.9)
  end
  -- the character column: the level line, the XP bar and the stats in the look's fonts
  if P.xp then S.Bar(P.xp, "xp"); P.xp:SetHeight(12) end
  if P.xpText then fontOf(P.xpText, F.Mono); P.xpText:SetTextColor(1, 1, 1) end
  if P.statLines then fontOf(P.statLines, F.Mono); P.statLines:SetSpacing(4) end
  if P.stage then S.Stage(P.stage, P.stageBg) end
  S.BuildNav(win)
end

-- after the window's layout is set up (UI_Window.lua): the walker, the page switch and the sidebar's state
function S.WindowReady(win)
  local P = win.parts
  -- every page once now, then again when a tab opens and now and then while the window is up
  S.Apply(win)
  local sweep = CreateFrame("Frame", nil, win)
  local t = 0
  sweep:SetScript("OnUpdate", function(_, e)
    t = t + (e or 0)
    if t >= 1 then t = 0; S.Apply(win) end
  end)
  -- the page switch: the page fades in
  local fade = CreateFrame("Frame", nil, win)
  fade:Hide()
  fade:SetScript("OnUpdate", function(self, e)
    self.t = (self.t or 0) + (e or 0)
    local a = min(1, self.t / 0.14)
    if P.right then P.right:SetAlpha(0.25 + 0.75 * a) end
    if win.neonTitle then win.neonTitle:SetAlpha(a) end
    if a >= 1 then self:Hide() end
  end)
  win.neonFade = fade
  local onSel = win.OnTabSelected
  function win:OnTabSelected(i)
    local was = self.neonTab
    if onSel then onSel(self, i) end
    S.Apply(self)
    if was and was ~= (self.subTab or self.tab) then fade.t = 0; fade:Show() end
    self.neonTab = self.subTab or self.tab
  end
  local refresh = win.Refresh
  function win:Refresh(...)
    local r = refresh(self, ...)
    S.SyncNav(self)
    return r
  end
end

-- the cat's stage: deep ink, a glow behind the cat, a floor under it and the accent along its foot
function S.Stage(stage, bgTex)
  if bgTex then bgTex:SetColorTexture(0.040, 0.052, 0.105, 1) end
  local g1 = tex(stage, TX.glow, "BACKGROUND", 2); g1:SetSize(230, 230); g1:SetPoint("CENTER", -20, 14)
  g1:SetVertexColor(CYAN[1], CYAN[2], CYAN[3], 0.22); g1:SetBlendMode("ADD")
  local g2 = tex(stage, TX.glow, "BACKGROUND", 3); g2:SetSize(200, 200); g2:SetPoint("CENTER", 34, -10)
  g2:SetVertexColor(MAGENTA[1], MAGENTA[2], MAGENTA[3], 0.16); g2:SetBlendMode("ADD")
  local fl = tex(stage, TX.floor, "BACKGROUND", 4); fl:SetSize(190, 40); fl:SetPoint("BOTTOM", 0, 14)
  fl:SetVertexColor(CYAN[1], CYAN[2], CYAN[3], 0.35); fl:SetBlendMode("ADD")
  local vg = tex(stage, TX.vignette, "BACKGROUND", 5); vg:SetPoint("TOPLEFT", 3, -3); vg:SetPoint("BOTTOMRIGHT", -3, 3); vg:SetAlpha(0.8)
  local line = tex(stage, TX.accent_h, "BORDER", 3); line:SetPoint("BOTTOMLEFT", 6, 3); line:SetPoint("BOTTOMRIGHT", -6, 3); line:SetHeight(2)
  if stage.SetBackdropBorderColor then stage:SetBackdropBorderColor(0.26, 0.50, 0.72, 1) end
end

-- a 3D model's box (a profession spot's creature, a companion): the same showcase, smaller
function S.ModelBox(box)
  if not box or box.neonBox then return end
  box.neonBox = true
  if box.SetBackdropColor then box:SetBackdropColor(0.035, 0.048, 0.098, 1); box:SetBackdropBorderColor(0.24, 0.44, 0.64, 1) end
  local g = tex(box, TX.glow, "BACKGROUND", 2); g:SetPoint("TOPLEFT", 4, -2); g:SetPoint("BOTTOMRIGHT", -4, -14)
  g:SetVertexColor(CYAN[1], CYAN[2], CYAN[3], 0.26); g:SetBlendMode("ADD")
  local fl = tex(box, TX.floor, "BACKGROUND", 3); fl:SetPoint("BOTTOMLEFT", 10, 3); fl:SetPoint("BOTTOMRIGHT", -10, 3); fl:SetHeight(12)
  fl:SetVertexColor(MAGENTA[1], MAGENTA[2], MAGENTA[3], 0.40); fl:SetBlendMode("ADD")
  local fade = tex(box, TX.fade_b, "BORDER", 2); fade:SetPoint("BOTTOMLEFT", 3, 3); fade:SetPoint("BOTTOMRIGHT", -3, 3); fade:SetHeight(20); fade:SetAlpha(0.7)
  local line = tex(box, TX.accent_h, "BORDER", 3); line:SetPoint("BOTTOMLEFT", 4, 2); line:SetPoint("BOTTOMRIGHT", -4, 2); line:SetHeight(1)
end

-- the Adventure fight: a vignette over the zone art, floor glows under the fighters and the accent along the foot
function S.Scene(scene, parts)
  if scene.SetBackdropBorderColor then scene:SetBackdropBorderColor(0.26, 0.50, 0.72, 1) end
  local vg = tex(scene, TX.vignette, "BACKGROUND", 4); vg:SetPoint("TOPLEFT", 3, -3); vg:SetPoint("BOTTOMRIGHT", -3, 3); vg:SetAlpha(0.9)
  local line = tex(scene, TX.accent_h, "BORDER", 3); line:SetPoint("BOTTOMLEFT", 6, 3); line:SetPoint("BOTTOMRIGHT", -6, 3); line:SetHeight(2)
  if parts and parts.catHolder then
    local fl = tex(scene, TX.floor, "BACKGROUND", 5); fl:SetSize(150, 30); fl:SetPoint("CENTER", parts.catHolder, "BOTTOM", 0, 6)
    fl:SetVertexColor(CYAN[1], CYAN[2], CYAN[3], 0.55); fl:SetBlendMode("ADD")
  end
  for _, f in ipairs(parts and parts.slots or {}) do
    local fl = tex(f, TX.floor, "BACKGROUND", 0); fl:SetSize(130, 26); fl:SetPoint("CENTER", f, "BOTTOM", 0, 6)
    fl:SetVertexColor(MAGENTA[1], 0.30, 0.55, 0.55); fl:SetBlendMode("ADD")
    -- (the look's face is wider than the game's: the foes' names a size smaller, so side by side they don't touch)
    if f.name then fontOf(f.name, F.SceneName) end
  end
end

-- the ability bar: a plate under the row, each icon in a tile
function S.AbilityBar(abar)
  -- (each icon gets its own tile: S.AbilityButton; no plate, it would run past a short row)
end
function S.AbilityButton(b)
  local ring = tex(b, TX.tile, "OVERLAY", 3); ring:SetPoint("TOPLEFT", -3, 3); ring:SetPoint("BOTTOMRIGHT", 3, -3)
  ring:SetVertexColor(0.35, 0.65, 0.95, 0.95)
end

-- the Casino's sign: the neon plate, no bulbs, the title in the display face
function S.Sign(sign, plate, title, bulbs)
  if plate then plate:SetTexture(TX.sign); plate:SetTexCoord(0, 1, 0, 1); plate:SetSize(308, 62); plate:ClearAllPoints(); plate:SetPoint("CENTER", 0, 0) end
  for _, b in ipairs(bulbs or {}) do b:Hide() end
  if title then fontOf(title, F.Sign); title:SetTextColor(0.90, 0.98, 1) end
  if sign.SetBackdrop then sign:SetBackdrop(nil) end
end

S.chess = { board = TX.chessboard, last = { 0.13, 0.90, 1.00, 0.30 }, sel = { 1.00, 0.24, 0.95, 0.42 } }

-- the compact window's round tab buttons: chamfered tiles
function S.RoundButton(b, size)
  if b.mask and b.icon.RemoveMaskTexture then pcall(b.icon.RemoveMaskTexture, b.icon, b.mask) end
  b.icon:SetSize(size * 0.62, size * 0.62)
  b.ring:SetTexture(TX.tile); b.ring:SetVertexColor(0.30, 0.55, 0.85, 1)
  local fill = tex(b, TX.tile_fill, "BACKGROUND", 1); fill:SetPoint("TOPLEFT", 2, -2); fill:SetPoint("BOTTOMRIGHT", -2, 2)
  fill:SetVertexColor(0.06, 0.08, 0.15, 0.95)
  b.glow:SetTexture(TX.glow); b.glow:SetVertexColor(CYAN[1], CYAN[2], CYAN[3], 1); b.glow:SetSize(size * 1.5, size * 1.5)
  local show = b.ShowGlow
  function b:ShowGlow()
    show(self)
    if self.selected then self.ring:SetVertexColor(CYAN[1], CYAN[2], CYAN[3], 1); self.glow:SetAlpha(0.35)
    elseif self.hover then self.ring:SetVertexColor(0.55, 0.85, 1, 1); self.glow:SetAlpha(0.2)
    else self.ring:SetVertexColor(0.30, 0.55, 0.85, 1) end
  end
  if b.label then fontOf(b.label, F.Nav) end
end

---------------------------------------------------------------- the sidebar
local SECTIONS = {
  { title = "CHARACTER", tabs = { "Gear", "Appearance", "Adventure" } },
  { title = "MAKE", tabs = { "Professions", "Quests", "Shop" } },
  { title = "PLAY", tabs = { "Casino", "Leaderboard" } },
}
local BOTTOM = {
  { tab = "Achievements", icon = "Achievement_General", fallback = "INV_Jewelry_Talisman_07" },
  { tab = "Settings", icon = "INV_Misc_Gear_01" },
  { action = "Compendium", icon = "INV_Misc_Book_09" },
}
local ROW_H, SEC_H = 28, 24

local function paintRow(r)
  local on, over = r.selected, r.over
  r.wash:SetShown(on); r.bar:SetShown(on)
  r.hover:SetShown(over and not on)
  r.hoverBar:SetShown(over and not on)
  fontOf(r.label, (on or over) and F.NavHi or F.Nav)
  r.icon:SetAlpha((on or over) and 1 or 0.78)
  if on then r.ring:SetVertexColor(CYAN[1], CYAN[2], CYAN[3], 1)
  elseif over then r.ring:SetVertexColor(0.55, 0.80, 1.00, 1)
  else r.ring:SetVertexColor(0.30, 0.48, 0.70, 0.8) end
end

local function navRow(parent, w, name, icon, fallback, onClick, tip)
  local r = CreateFrame("Button", nil, parent)
  r:SetSize(w, ROW_H)
  r.hover = col(r, 0.55, 0.75, 1, 0.07, "BACKGROUND", 1); r.hover:SetAllPoints()
  r.hoverBar = col(r, 0.40, 0.60, 0.85, 0.6, "BORDER", 1); r.hoverBar:SetPoint("TOPLEFT", 0, -5); r.hoverBar:SetPoint("BOTTOMLEFT", 0, 5); r.hoverBar:SetWidth(2)
  r.wash = tex(r, TX.accent_fade, "BACKGROUND", 2); r.wash:SetAllPoints(); r.wash:SetAlpha(0.30)
  r.bar = tex(r, TX.accent_v, "BORDER", 2); r.bar:SetPoint("TOPLEFT", 0, -3); r.bar:SetPoint("BOTTOMLEFT", 0, 3); r.bar:SetWidth(3)
  r.icon = tex(r, nil, "ARTWORK"); r.icon:SetSize(18, 18); r.icon:SetPoint("LEFT", 16, 0)
  r.icon:SetTexture(TCF.Icon(icon, fallback)); r.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
  r.ring = tex(r, TX.tile, "OVERLAY"); r.ring:SetPoint("TOPLEFT", r.icon, "TOPLEFT", -3, 3); r.ring:SetPoint("BOTTOMRIGHT", r.icon, "BOTTOMRIGHT", 3, -3)
  r.label = r:CreateFontString(nil, "OVERLAY", F.Nav); r.label:SetPoint("LEFT", r.icon, "RIGHT", 10, 0); r.label:SetJustifyH("LEFT")
  r.label:SetText(name)
  -- a count (ranks to train, quests to hand in): a small pill at the row's end
  r.badge = CreateFrame("Frame", nil, r); r.badge:SetSize(24, 14); r.badge:SetPoint("RIGHT", -10, 0)
  local bbg = tex(r.badge, TX.tile_fill, "ARTWORK"); bbg:SetAllPoints(); bbg:SetVertexColor(MAGENTA[1] * 0.85, MAGENTA[2] * 0.85, MAGENTA[3] * 0.85, 1)
  r.badge.text = r.badge:CreateFontString(nil, "OVERLAY", F.Badge); r.badge.text:SetPoint("CENTER", 0, 0)
  r.badge:Hide()
  function r:SetCount(n)
    n = tonumber(n) or 0
    if n > 0 then
      local s = n > 99 and "99+" or tostring(n)
      self.badge.text:SetText(s); self.badge:SetWidth(max(20, 8 + 6 * #s)); self.badge:Show()
    else self.badge:Hide() end
  end
  r:SetScript("OnClick", onClick)
  r:SetScript("OnEnter", function(self)
    self.over = true; paintRow(self)
    if tip then GameTooltip:SetOwner(self, "ANCHOR_RIGHT"); tip(GameTooltip); GameTooltip:Show() end
  end)
  r:SetScript("OnLeave", function(self) self.over = nil; paintRow(self); GameTooltip:Hide() end)
  r:SetScript("OnMouseDown", function(self) self.label:SetPoint("LEFT", self.icon, "RIGHT", 11, -1) end)
  r:SetScript("OnMouseUp", function(self) self.label:SetPoint("LEFT", self.icon, "RIGHT", 10, 0) end)
  paintRow(r)
  return r
end

function S.BuildNav(win)
  local names = win.tabNames or {}
  local byName = {}
  for i, n in ipairs(names) do byName[n] = i end
  local nav = CreateFrame("Frame", nil, win)
  nav:SetSize(S.navW - 6, 520)
  win.neonNav = nav
  local rows = {}
  win.navButtons = rows
  local icons = TCF.WIN_TAB_ICONS or {}
  local y = 0
  local w = S.navW - 6
  for _, sec in ipairs(SECTIONS) do
    local h = nav:CreateFontString(nil, "OVERLAY", F.Section); h:SetPoint("TOPLEFT", 16, -y - 10); h:SetText(sec.title)
    local dash = col(nav, 0.25, 0.38, 0.55, 0.35, "ARTWORK"); dash:SetHeight(1)
    dash:SetPoint("LEFT", h, "RIGHT", 8, 0); dash:SetPoint("RIGHT", h, "LEFT", w - 28, 0)
    y = y + SEC_H
    for _, n in ipairs(sec.tabs) do
      local i = byName[n]
      if i then
        local info = icons[n] or {}
        local r = navRow(nav, w, n, info[1] or "INV_Misc_QuestionMark", nil, function() win:ClickTab(i); TCF:PlaySound("click") end,
          function(tt) tt:AddLine(n, 1, 0.82, 0); if info[2] then tt:AddLine(info[2], 1, 1, 1, true) end end)
        r:SetPoint("TOPLEFT", 0, -y)
        r.tab = i
        rows[i] = r
        y = y + ROW_H
      end
    end
    y = y + 6
  end
  -- Achievements, Settings and the Compendium at the foot
  local foot = CreateFrame("Frame", nil, win)
  foot:SetSize(w, #BOTTOM * ROW_H + 10)
  win.neonNavFoot = foot
  local fl = col(foot, 0.25, 0.38, 0.55, 0.35, "ARTWORK"); fl:SetHeight(1); fl:SetPoint("TOPLEFT", 14, 0); fl:SetPoint("TOPRIGHT", -12, 0)
  local iconTabs = win.parts and win.parts.iconTabs or {}
  for k, e in ipairs(BOTTOM) do
    local r
    if e.tab then
      local i = byName[e.tab]
      local it = i and iconTabs[i]
      r = navRow(foot, w, e.tab, e.icon, e.fallback, function() win:ClickTab(i); TCF:PlaySound("click") end,
        function(tt) tt:AddLine(e.tab, 1, 0.82, 0); if it and it.tip then tt:AddLine(it.tip, 1, 1, 1, true) end end)
      r.tab = i
      if i then rows[i] = r end
    else
      r = navRow(foot, w, e.action, e.icon, nil, function() TCF:ToggleCompendium(); TCF:PlaySound("click") end,
        function(tt)
          tt:AddLine("Compendium", 1, 0.82, 0)
          tt:AddLine("Every skin, cosmetic, effect and piece of gear, what you have, and how to get the rest.", 1, 1, 1, true)
        end)
      win.navCompendium = r
    end
    r:SetPoint("TOPLEFT", 0, -6 - (k - 1) * ROW_H)
  end
  -- the page's title and what it is for, over the page
  local title = win:CreateFontString(nil, "OVERLAY", F.Title); title:SetJustifyH("LEFT")
  local sub = win:CreateFontString(nil, "OVERLAY", F.Sub); sub:SetJustifyH("LEFT")
  local dia = tex(win, TX.diamond, "OVERLAY"); dia:SetSize(9, 9); dia:SetVertexColor(MAGENTA[1], MAGENTA[2], MAGENTA[3], 1)
  local under = tex(win, TX.accent_fade, "OVERLAY"); under:SetHeight(2)
  win.neonTitle, win.neonSub, win.neonDiamond, win.neonUnder = title, sub, dia, under
end

local SUBS = {
  Achievements = "Achievements you earned and the ones still to get.",
  Settings = "Cat, display, chat and sound options, help and info.",
}
-- the lit row, the counts and the page title, after every refresh
function S.SyncNav(win)
  local rows = win.navButtons
  if not rows then return end
  local tab = win.tab
  for i, r in pairs(rows) do
    local on = (i == tab)
    if r.selected ~= on then r.selected = on; paintRow(r) end
    -- the count the text tab shows, "Adventure (36)", as a pill
    local b = win.tabButtons and win.tabButtons[i]
    local t = b and b.GetText and b:GetText()
    local n = t and tostring(t):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):match("%((%d[%d,]*)%)")
    r:SetCount(n and tonumber((n:gsub(",", ""))) or 0)
  end
  local names = win.tabNames or {}
  local name = names[tab] or ""
  local info = TCF.WIN_TAB_ICONS and TCF.WIN_TAB_ICONS[name]
  local sub = (info and info[2]) or SUBS[name] or ""
  if win.subTab and names[win.subTab] then name = name .. "  /  " .. names[win.subTab] end
  local cv = TCF.casinoView
  if tab == win.TAB_CASINO and cv and cv.Section and cv:Section() == "party" then name = name .. "  /  Party Games" end
  if win.neonTitle then
    if win.neonTitle:GetText() ~= name then win.neonTitle:SetText(name) end
    win.neonSub:SetText(sub)
  end
end

-- where the sidebar, the header and the page title go in each layout (UI_Window.lua ApplyLayout, at its end)
function S.LayoutNav(win, mode)
  local P = win.parts
  local ch = win.neonChrome
  local compact = mode == "compact"
  local nw = S.navW
  local nav, foot = win.neonNav, win.neonNavFoot
  if ch then
    ch.side:ClearAllPoints(); ch.sideLine:ClearAllPoints(); ch.head:ClearAllPoints(); ch.headLine:ClearAllPoints(); ch.headAcc:ClearAllPoints()
    ch.side:SetShown(not compact); ch.sideLine:SetShown(not compact)
    if not compact then
      ch.side:SetPoint("TOPLEFT", win, "TOPLEFT", 4, -4); ch.side:SetPoint("BOTTOMRIGHT", win, "BOTTOMLEFT", nw, 4)
      ch.sideLine:SetPoint("TOPLEFT", win, "TOPLEFT", nw, -4); ch.sideLine:SetPoint("BOTTOMLEFT", win, "BOTTOMLEFT", nw, 4)
    end
    local hx = compact and 4 or nw + 1
    ch.head:SetPoint("TOPLEFT", win, "TOPLEFT", hx, -4); ch.head:SetPoint("TOPRIGHT", win, "TOPRIGHT", -4, -4); ch.head:SetHeight(38)
    ch.headLine:SetPoint("TOPLEFT", win, "TOPLEFT", hx, -42); ch.headLine:SetPoint("TOPRIGHT", win, "TOPRIGHT", -4, -42)
    ch.headAcc:SetPoint("TOPLEFT", win, "TOPLEFT", hx, -42); ch.headAcc:SetWidth(260)
  end
  if nav then
    nav:ClearAllPoints(); nav:SetPoint("TOPLEFT", win, "TOPLEFT", 4, -62); nav:SetShown(not compact)
    foot:ClearAllPoints(); foot:SetPoint("BOTTOMLEFT", win, "BOTTOMLEFT", 4, 10); foot:SetShown(not compact)
  end
  if win.neonLogo then
    win.neonLogo:ClearAllPoints()
    if compact then win.neonLogo:SetPoint("TOPLEFT", win, "TOPLEFT", 14, -8)
    else win.neonLogo:SetPoint("TOPLEFT", win, "TOPLEFT", 6, -8) end
  end
  if P.ver then
    P.ver:ClearAllPoints()
    if compact then P.ver:SetPoint("LEFT", win.neonLogo, "RIGHT", 2, -8)
    else P.ver:SetPoint("TOPLEFT", win, "TOPLEFT", 18, -44) end
  end
  -- full and narrow: the header's icons (character column, layout) right of the sidebar; the Compendium,
  -- Achievements and Settings are sidebar rows
  if not compact then
    local pane, lay = win.paneButton, win.layoutButton
    if pane then pane:ClearAllPoints(); pane:SetPoint("TOPLEFT", win, "TOPLEFT", nw + 16, -13) end
    if lay and pane then lay:ClearAllPoints(); lay:SetPoint("LEFT", pane, "RIGHT", 8, 0) end
    if win.compIcon then win.compIcon:Hide() end
    local tb = win.tabButtons or {}
    for _, i in ipairs({ win.TAB_ACH, win.TAB_SETTINGS }) do if i and tb[i] then tb[i]:Hide() end end
    local prev = lay
    for _, e in ipairs(win.headerExtras or {}) do
      local b = e.frame
      if b and prev then b:ClearAllPoints(); b:SetPoint("LEFT", prev, "RIGHT", 8, 0); prev = b; e.moved = true end
    end
  else
    local tb = win.tabButtons or {}
    for _, i in ipairs({ win.TAB_ACH, win.TAB_SETTINGS }) do if i and tb[i] then tb[i]:Show() end end
    if tb[win.TAB_ACH] and win.neonLogo then tb[win.TAB_ACH]:ClearAllPoints(); tb[win.TAB_ACH]:SetPoint("LEFT", P.ver, "RIGHT", 12, 8) end
  end
  -- the page title over the right column
  local title, sub = win.neonTitle, win.neonSub
  if title then
    local show = not compact
    title:SetShown(show); sub:SetShown(show); win.neonDiamond:SetShown(show); win.neonUnder:SetShown(show)
    if show then
      title:ClearAllPoints(); title:SetPoint("BOTTOMLEFT", P.right, "TOPLEFT", 20, 26)
      win.neonDiamond:ClearAllPoints(); win.neonDiamond:SetPoint("RIGHT", title, "LEFT", -6, 0)
      sub:ClearAllPoints(); sub:SetPoint("TOPLEFT", title, "BOTTOMLEFT", 0, -3)
      win.neonUnder:ClearAllPoints(); win.neonUnder:SetPoint("BOTTOMLEFT", P.right, "TOPLEFT", 4, 4); win.neonUnder:SetWidth(300)
      sub:SetWidth(520)
    end
  end
  -- the coin chip follows the coins (their place changes in compact)
  S.SyncNav(win)
end

TCF.RegisterSkin(S)
