-- TapCatForever: the Obsidian look (Skin.lua). Near-black slate panels with 1 px borders, one cool accent (teal)
-- for what is selected, toggled or the main action, Inter for every word, a sidebar with line icons in place of
-- the tab rows, and showcase frames (a soft stage glow, a floor light, a vignette) around the cat and every 3D
-- model. Only looks change: the same frames, pages, text and systems as the classic window.
-- Art: Art/skin/obsidian (tools/make_skin_obsidian_art.py). Fonts: Fonts/Inter-*.otf (SIL OFL 1.1, Fonts/OFL.txt).
local ADDON, TCF = ...
local floor, min, max = math.floor, math.min, math.max

local S = { key = "obsidian", name = "Obsidian", buttonW = 66, navW = 172,
  tip = "A dark, sleek window with a sidebar, clean type and soft glows around your cat and the creatures." }
TCF.SKINS = TCF.SKINS or {}
TCF.SKINS.obsidian = S
TCF.SKIN_ORDER = TCF.SKIN_ORDER or { "classic" }
table.insert(TCF.SKIN_ORDER, "obsidian")

local ART = (TCF.ART_PATH or "Interface\\AddOns\\TapCatForever\\Art\\") .. "skin\\obsidian\\"
local FONT = (TCF.ART_PATH or "Interface\\AddOns\\TapCatForever\\Art\\"):gsub("Art\\$", "Fonts\\")
local BT = BackdropTemplateMixin and "BackdropTemplate" or nil
local NAV_W = S.navW
local TOP_H = 46

---------------------------------------------------------------- palette
local C = {
  bg0 = { 0.043, 0.051, 0.063 },     -- the sidebar
  bg1 = { 0.063, 0.071, 0.086 },     -- the window
  card = { 0.082, 0.094, 0.114 },    -- cards and panels
  well = { 0.055, 0.063, 0.078 },    -- sunken boxes (the stage, slots, model boxes)
  btn = { 0.110, 0.125, 0.149 },
  btnHi = { 0.141, 0.161, 0.188 },
  btnDown = { 0.078, 0.090, 0.106 },
  border = { 0.165, 0.184, 0.212 },  -- #2a2f36
  borderHi = { 0.275, 0.306, 0.349 },
  text = { 0.910, 0.925, 0.945 },
  text2 = { 0.667, 0.698, 0.741 },
  text3 = { 0.431, 0.467, 0.514 },
  accent = { 0.247, 0.816, 0.788 },  -- #3fd0c9
  accentDim = { 0.106, 0.290, 0.286 },
  gold = { 0.949, 0.757, 0.306 },
  hp = { 0.898, 0.282, 0.302 },
  good = { 0.275, 0.788, 0.478 },
}
S.colors = C
local A = C.accent

local BD = { bgFile = ART .. "white", edgeFile = ART .. "edge", tile = false, edgeSize = 8,
  insets = { left = 1, right = 1, top = 1, bottom = 1 } }
local BD_EDGE = { edgeFile = ART .. "edge", edgeSize = 8 }
local BD_SHADOW = { edgeFile = ART .. "shadow", edgeSize = 16 }
S.backdrop = BD

---------------------------------------------------------------- fonts
-- the game fonts drawn in Inter. Inter is wider than the game's font at the same size, so each is a little
-- smaller (about the same width: the pages' text was fitted to the game's font)
local F = {}
S.fonts = {}
local function font(name, file, size, c, flags, shadow)
  local n = "TCFObsidian_" .. name
  local f = CreateFont(n)
  f:SetFont(FONT .. file, size, flags or "")
  f:SetTextColor(c[1], c[2], c[3])
  if f.SetShadowColor then f:SetShadowColor(0, 0, 0, shadow and 0.7 or 0) end
  if f.SetShadowOffset then if shadow then f:SetShadowOffset(0, -1) else f:SetShadowOffset(0, 0) end end
  F[name] = n
  return n
end
function S:Init()
  local W, T2, T3 = { 1, 1, 1 }, C.text2, C.text3
  local M = S.fonts
  M.GameFontNormal = font("Normal", "Inter-SemiBold.otf", 11, C.text, nil, true)
  M.GameFontHighlight = font("Highlight", "Inter-Regular.otf", 11, { 0.85, 0.87, 0.90 }, nil, true)
  M.GameFontDisable = font("Disable", "Inter-Regular.otf", 11, T3, nil, true)
  M.GameFontNormalSmall = font("NormalSmall", "Inter-SemiBold.otf", 9.5, { 0.80, 0.83, 0.87 }, nil, true)
  M.GameFontHighlightSmall = font("HighlightSmall", "Inter-Regular.otf", 9.5, { 0.76, 0.79, 0.83 }, nil, true)
  M.GameFontDisableSmall = font("DisableSmall", "Inter-Regular.otf", 9.5, T3, nil, true)
  M.GameFontRedSmall = font("RedSmall", "Inter-Regular.otf", 9.5, { 1, 0.38, 0.38 }, nil, true)
  M.GameFontNormalLarge = font("NormalLarge", "Inter-SemiBold.otf", 14.5, W, nil, true)
  M.GameFontHighlightLarge = font("HighlightLarge", "Inter-SemiBold.otf", 14.5, W, nil, true)
  M.GameFontDisableLarge = font("DisableLarge", "Inter-SemiBold.otf", 14.5, T3, nil, true)
  M.GameFontNormalHuge = font("NormalHuge", "Inter-Bold.otf", 18, W, nil, true)
  M.GameFontHighlightHuge = font("HighlightHuge", "Inter-Bold.otf", 18, W, nil, true)
  M.NumberFontNormal = font("Number", "Inter-Bold.otf", 11.5, W, "OUTLINE")
  M.NumberFontNormalSmall = font("NumberSmall", "Inter-Bold.otf", 10, W, "OUTLINE")
  M.NumberFontNormalLarge = font("NumberLarge", "Inter-Bold.otf", 14, W, "OUTLINE")
  M.NumberFontNormalYellow = font("NumberYellow", "Inter-Bold.otf", 11.5, C.gold, "OUTLINE")
  -- the skin's own
  font("Button", "Inter-SemiBold.otf", 11, { 0.86, 0.88, 0.91 })
  font("ButtonHi", "Inter-SemiBold.otf", 11, W)
  font("ButtonDis", "Inter-SemiBold.otf", 11, { 0.36, 0.39, 0.43 })
  font("ButtonPrimary", "Inter-Bold.otf", 11, { 0.03, 0.09, 0.10 })
  font("ButtonSmall", "Inter-SemiBold.otf", 9.5, { 0.86, 0.88, 0.91 })
  font("ButtonSmallHi", "Inter-SemiBold.otf", 9.5, W)
  font("ButtonSmallDis", "Inter-SemiBold.otf", 9.5, { 0.36, 0.39, 0.43 })
  font("ButtonHuge", "Inter-Bold.otf", 17, W)
  font("ButtonLarge", "Inter-SemiBold.otf", 14, W)
  font("Nav", "Inter-Medium.otf", 11.5, T2)
  font("NavHead", "Inter-Bold.otf", 8.5, { 0.36, 0.62, 0.61 })
  font("Logo", "Inter-Bold.otf", 16, W)
  font("LogoSub", "Inter-SemiBold.otf", 8, A)
  font("Title", "Inter-SemiBold.otf", 18, W, nil, true)
  font("Subtitle", "Inter-Regular.otf", 10.5, T2)
  font("Badge", "Inter-Bold.otf", 9, A)
  font("Coins", "Inter-SemiBold.otf", 14, W)
  font("Float", "Inter-ExtraBold.otf", 19, W, "OUTLINE")
  font("FloatBig", "Inter-ExtraBold.otf", 28, W, "THICKOUTLINE")
end
-- button fonts for the game font a page asks a button for
local BTN_FONT = {
  GameFontNormal = "Button", GameFontHighlight = "ButtonHi", GameFontDisable = "ButtonDis",
  GameFontNormalSmall = "ButtonSmall", GameFontHighlightSmall = "ButtonSmallHi", GameFontDisableSmall = "ButtonSmallDis",
  GameFontNormalHuge = "ButtonHuge", GameFontHighlightHuge = "ButtonHuge", GameFontNormalLarge = "ButtonLarge",
  GameFontHighlightLarge = "ButtonLarge",
}
local function fontName(f) if type(f) == "string" then return f end; return f and f.GetName and f:GetName() end

---------------------------------------------------------------- small helpers
local function tex(parent, layer, sub, file)
  local t = parent:CreateTexture(nil, layer or "ARTWORK", nil, sub or 0)
  if file then t:SetTexture(ART .. file) end
  return t
end
local function solid(parent, layer, sub, c, a)
  local t = parent:CreateTexture(nil, layer or "ARTWORK", nil, sub or 0)
  t:SetColorTexture(c[1], c[2], c[3], a or 1)
  return t
end
local function setBD(f, bg, border, a, ba)
  if not f.SetBackdrop then return end
  f:SetBackdrop(BD)
  f.__obsBD = true
  f.__obsSet = true
  f:SetBackdropColor(bg[1], bg[2], bg[3], a or 1)
  f:SetBackdropBorderColor(border[1], border[2], border[3], ba or 1)
  f.__obsSet = nil
end
S.SetBackdrop = setBD
local function level(f, rel, d) if f.SetFrameLevel and rel.GetFrameLevel then pcall(f.SetFrameLevel, f, max(0, (rel:GetFrameLevel() or 1) + d)) end end
local function fs(parent, fontKey, txt, justify, layer)
  local s = parent:CreateFontString(nil, layer or "OVERLAY", F[fontKey] or fontKey)
  if txt then s:SetText(txt) end
  if justify then s:SetJustifyH(justify) end
  return s
end
-- a flat box drawn with textures on f itself (under f's own text): a fill and a 1 px outline, placed by place(t)
local function texBox(f, place, bg, br, a, layer)
  local fill = solid(f, layer or "BACKGROUND", 2, bg, a or 1)
  place(fill)
  local lines = {}
  for k, pts in ipairs({ { "TOPLEFT", "TOPRIGHT", "h" }, { "BOTTOMLEFT", "BOTTOMRIGHT", "h" }, { "TOPLEFT", "BOTTOMLEFT", "v" }, { "TOPRIGHT", "BOTTOMRIGHT", "v" } }) do
    local l = solid(f, "BORDER", 2, br, 1)
    l:SetPoint(pts[1], fill, pts[1]); l:SetPoint(pts[2], fill, pts[2])
    if pts[3] == "h" then l:SetHeight(1) else l:SetWidth(1) end
    lines[k] = l
  end
  fill.lines = lines
  function fill:SetBorder(c) for _, l in ipairs(self.lines) do l:SetColorTexture(c[1], c[2], c[3], 1) end end
  return fill
end
local function lerp(a, b, t) return { a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t, a[3] + (b[3] - a[3]) * t } end

-- colours the pages give their panels, brought into the palette: the classic window's purple-grey borders become
-- the slate border, its near-black fills the card colour. A real colour (an item's quality, the Heroic Cache's
-- purple) stays as it is.
local function greyish(r, g, b) return (max(r, g, b) - min(r, g, b)) < 0.17 end
local function mapBorder(r, g, b, a)
  if r and greyish(r, g, b) then
    if max(r, g, b) < 0.62 then
      local t = max(r, g, b) > 0.5 and 0.35 or 0
      local c = lerp(C.border, C.borderHi, t)
      return c[1], c[2], c[3], a
    end
    -- white (a common item's border): a quiet light grey
    return 0.44, 0.47, 0.52, a
  end
  return r, g, b, a
end
local function mapBg(r, g, b, a)
  if r and (0.3 * r + 0.55 * g + 0.15 * b) < 0.2 and greyish(r, g, b) then
    local c = C.card
    return c[1], c[2], c[3], a
  end
  return r, g, b, a
end
-- a panel keeps taking colours from its page (a quality border, a locked row): translated as they come
local function translateColours(f)
  if f.__obsTr then return end
  f.__obsTr = true
  local sb, sbb = f.SetBackdropColor, f.SetBackdropBorderColor
  f.SetBackdropColor = function(self, r, g, b, a)
    if self.__obsSet then return sb(self, r, g, b, a) end
    return sb(self, mapBg(r, g, b, a))
  end
  f.SetBackdropBorderColor = function(self, r, g, b, a)
    if self.__obsSet then return sbb(self, r, g, b, a) end
    self.__obsBorder = { r, g, b, a }
    return sbb(self, mapBorder(r, g, b, a))
  end
end

-- a frame whose OnEnter / OnLeave a page may set later: fn(frame, over) runs first, then the page's own
local function hoverable(f, fn, setNow)
  if f.__obsHover then return end
  f.__obsHover = true
  local setScript = f.SetScript
  local user = {}
  local function enter(self, ...) fn(self, true); if user.OnEnter then return user.OnEnter(self, ...) end end
  local function leave(self, ...) fn(self, false); if user.OnLeave then return user.OnLeave(self, ...) end end
  f.SetScript = function(self, k, v)
    if k == "OnEnter" then user.OnEnter = v; return setScript(self, k, enter)
    elseif k == "OnLeave" then user.OnLeave = v; return setScript(self, k, leave) end
    return setScript(self, k, v)
  end
  local oe = f.GetScript and f:GetScript("OnEnter")
  local ol = f.GetScript and f:GetScript("OnLeave")
  if oe or ol or setNow then
    user.OnEnter, user.OnLeave = oe, ol
    setScript(f, "OnEnter", enter); setScript(f, "OnLeave", leave)
  end
end
S.Hoverable = hoverable

-- a card: the slate fill, the 1 px border and a thin accent line along its top
local function accentLine(f, inset, a, h)
  if f.__obsAccent then return f.__obsAccent end
  local t = f:CreateTexture(nil, "BORDER", nil, 3)
  t:SetTexture(ART .. "white")
  t:SetPoint("TOPLEFT", inset or 3, -1); t:SetPoint("TOPRIGHT", -(inset or 3), -1); t:SetHeight(h or 1)
  if t.SetGradient and CreateColor then
    local ok = pcall(t.SetGradient, t, "HORIZONTAL", CreateColor(A[1], A[2], A[3], 0.15), CreateColor(A[1], A[2], A[3], a or 0.9))
    if not ok then t:SetVertexColor(A[1], A[2], A[3], a or 0.9) end
  else
    t:SetVertexColor(A[1], A[2], A[3], a or 0.9)
  end
  f.__obsAccent = t
  return t
end
S.AccentLine = accentLine

---------------------------------------------------------------- panels
function S.Panel(f, alpha)
  translateColours(f)
  setBD(f, C.card, C.border, alpha or 0.85)
  -- a row the page gives an OnEnter: its border lights while the mouse is over it
  hoverable(f, function(self, on)
    if not self.SetBackdropBorderColor then return end
    if on then
      self.__obsRest = { self:GetBackdropBorderColor() }
      self.__obsSet = true; self:SetBackdropBorderColor(C.borderHi[1] + 0.08, C.borderHi[2] + 0.1, C.borderHi[3] + 0.1, 1); self.__obsSet = nil
    elseif self.__obsRest then
      local c = self.__obsRest
      self.__obsSet = true; self:SetBackdropBorderColor(c[1], c[2], c[3], c[4]); self.__obsSet = nil
      self.__obsRest = nil
    end
  end)
end

function S.FontString(s)
  if s.__obsFS then return end
  s.__obsFS = true
  local set = s.SetFontObject
  s.SetFontObject = function(self, f) return set(self, TCF.SkinFont(f)) end
end

---------------------------------------------------------------- buttons
-- a flat button with a thin outline. Hover lifts it, a press sinks it; a button a page lights with LockHighlight
-- (a tab, a view, a game, a filter) is "selected": a raised fill with the accent line under it. A few main actions
-- (Open, Equip best, Start Adventure) are filled with the accent.
local PRIMARY = { ["Equip best"] = true, ["Start Adventure"] = true }
local function isPrimary(t)
  if type(t) ~= "string" then return false end
  local plain = t:gsub("|T.-|t", ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):gsub("^%s+", ""):gsub("%s+$", "")
  return PRIMARY[plain] or plain:match("^Open%s") ~= nil or plain == "Open"
end
local function paintButton(b)
  if not b.SetBackdropColor then return end
  local enabled = not b.IsEnabled or b:IsEnabled()
  enabled = enabled and enabled ~= 0
  local bg, br, ba = C.btn, C.border, 1
  if not enabled then
    bg, br = C.btnDown, { 0.13, 0.145, 0.165 }
  elseif b.__obsPrimary then
    bg = b.__obsDown and { A[1] * 0.8, A[2] * 0.8, A[3] * 0.8 } or b.__obsOver and { 0.38, 0.9, 0.87 } or A
    br = bg
  elseif b.__obsSel then
    bg = b.__obsDown and C.btnDown or b.__obsOver and { 0.13, 0.17, 0.19 } or { 0.11, 0.14, 0.16 }
    br = { 0.20, 0.36, 0.36 }
  elseif b.__obsDown then
    bg, br = C.btnDown, C.border
  elseif b.__obsOver then
    bg, br = C.btnHi, C.borderHi
  end
  b.__obsSet = true
  b:SetBackdropColor(bg[1], bg[2], bg[3], 1)
  b:SetBackdropBorderColor(br[1], br[2], br[3], ba)
  b.__obsSet = nil
  local under = b.under or b.__obsUnder
  if b.under then b.under:SetColorTexture(A[1], A[2], A[3], 0.95) end
  if b.__obsUnder then b.__obsUnder:SetShown(b.__obsSel and enabled and not b.under and true or false) end
  -- the label: white when selected or the mouse is over it, the primary's dark text on the accent
  local fsx = b.GetFontString and b:GetFontString()
  if fsx and fsx.SetFontObject and enabled then
    local base = b.__obsFontBase or "Button"
    local want
    if b.__obsPrimary then want = F.ButtonPrimary
    elseif b.__obsSel or b.__obsOver then want = F[(base == "Button" and "ButtonHi") or (base == "ButtonSmall" and "ButtonSmallHi") or base] or F.ButtonHi
    else want = F[base] or F.Button end
    if b.__obsFontNow ~= want then
      b.__obsFontNow = want
      b.__obsSetFont = true
      b:SetNormalFontObject(want)
      b.__obsSetFont = nil
    end
  elseif not enabled then
    b.__obsFontNow = nil
  end
end
S.PaintButton = paintButton

local function skinButton(b)
  if b.__obs then return b end
  b.__obs = true
  setBD(b, C.btn, C.border)
  b.__obsSet = nil
  -- hover (the game shows the highlight layer by itself under the mouse) and the selected line
  local hl = b:CreateTexture(nil, "HIGHLIGHT")
  hl:SetTexture(ART .. "white"); hl:SetPoint("TOPLEFT", 1, -1); hl:SetPoint("BOTTOMRIGHT", -1, 1)
  hl:SetVertexColor(A[1], A[2], A[3], 0.07)
  if hl.SetBlendMode then hl:SetBlendMode("ADD") end
  b:SetHighlightTexture(hl)
  local u = b:CreateTexture(nil, "OVERLAY", nil, 2)
  u:SetTexture(ART .. "white"); u:SetVertexColor(A[1], A[2], A[3], 1)
  u:SetPoint("BOTTOMLEFT", 4, 1); u:SetPoint("BOTTOMRIGHT", -4, 1); u:SetHeight(2); u:Hide()
  b.__obsUnder = u
  if b.SetPushedTextOffset then b:SetPushedTextOffset(0, -1) end
  -- fonts: a page's game font becomes the matching button font
  local setN, setH, setD = b.SetNormalFontObject, b.SetHighlightFontObject, b.SetDisabledFontObject
  b.SetNormalFontObject = function(self, f)
    if self.__obsSetFont then return setN(self, f) end
    local n = fontName(f)
    local k = n and BTN_FONT[n]
    self.__obsFontBase = k or self.__obsFontBase
    self.__obsFontNow = nil
    setN(self, (k and F[k]) or TCF.SkinFont(f))
    paintButton(self)
  end
  b.SetHighlightFontObject = function(self, f) local n = fontName(f); local k = n and BTN_FONT[n]; return setH(self, (k and F[k]) or TCF.SkinFont(f)) end
  b.SetDisabledFontObject = function(self, f)
    local n = fontName(f)
    local k = n and BTN_FONT[n]
    if k == "ButtonSmall" or k == "ButtonSmallHi" then k = "ButtonSmallDis" elseif k and k ~= "ButtonDis" and k ~= "ButtonSmallDis" then k = "ButtonDis" end
    return setD(self, (k and F[k]) or TCF.SkinFont(f))
  end
  setN(b, F.Button); setH(b, F.ButtonHi); setD(b, F.ButtonDis)
  b.__obsFontBase = "Button"
  -- states
  local lock, unlock = b.LockHighlight, b.UnlockHighlight
  b.LockHighlight = function(self) lock(self); self.__obsSel = true; paintButton(self) end
  b.UnlockHighlight = function(self) unlock(self); self.__obsSel = nil; paintButton(self) end
  for _, m in ipairs({ "Enable", "Disable", "SetEnabled" }) do
    local o = b[m]
    if o then b[m] = function(self, ...) local r = o(self, ...); paintButton(self); return r end end
  end
  local setText = b.SetText
  b.SetText = function(self, t, ...)
    local r = setText(self, t, ...)
    local p = isPrimary(t) and true or nil
    if p ~= self.__obsPrimary then self.__obsPrimary = p; self.__obsFontNow = nil; paintButton(self) end
    return r
  end
  hoverable(b, function(self, on) self.__obsOver = on or nil; paintButton(self) end, true)
  if b.HookScript then
    b:HookScript("OnMouseDown", function(self) self.__obsDown = true; paintButton(self) end)
    b:HookScript("OnMouseUp", function(self) self.__obsDown = nil; paintButton(self) end)
  end
  paintButton(b)
  return b
end
S.SkinButton = skinButton

function S.Button(parent, txt, w, h, onClick)
  local b = CreateFrame("Button", nil, parent, BT)
  b:SetSize(w or 100, h or 22)
  local label = b:CreateFontString(nil, "OVERLAY", F.Button)
  label:SetPoint("CENTER", 0, 0)
  if b.SetFontString then b:SetFontString(label) end
  skinButton(b)
  b:SetText(txt)
  b:SetScript("OnClick", onClick)
  return b
end

---------------------------------------------------------------- gear squares, bars, toggles, boxes
function S.GearButton(b)
  translateColours(b)
  b.__obsSet = true; b:SetBackdrop(BD); b.__obsSet = nil
  b.__obsBD = true
  b.icon:ClearAllPoints(); b.icon:SetPoint("TOPLEFT", 3, -3); b.icon:SetPoint("BOTTOMRIGHT", -3, 3)
  local hl = b:CreateTexture(nil, "HIGHLIGHT"); hl:SetTexture(ART .. "white")
  hl:SetPoint("TOPLEFT", 1, -1); hl:SetPoint("BOTTOMRIGHT", -1, 1); hl:SetVertexColor(1, 1, 1, 0.10)
  if hl.SetBlendMode then hl:SetBlendMode("ADD") end
  b:SetHighlightTexture(hl)
  local set = b.SetGear
  function b:SetGear(it, emptyIcon)
    set(self, it, emptyIcon)
    self.__obsSet = true
    if it then self:SetBackdropColor(0.06, 0.07, 0.085, 1)
    else self:SetBackdropColor(C.well[1], C.well[2], C.well[3], 1); self:SetBackdropBorderColor(C.border[1], C.border[2], C.border[3], 1) end
    self.__obsSet = nil
  end
end

function S.Bar(bar)
  if bar.__obsBar then return end
  bar.__obsBar = true
  local t = bar.GetStatusBarTexture and bar:GetStatusBarTexture()
  if t and t.SetTexture then
    local r, g, b, a = bar:GetStatusBarColor()
    t:SetTexture(ART .. "bar")
    if r then t:SetVertexColor(r, g, b, a or 1) end
  end
  -- its dark track and a 1 px outline
  for _, reg in ipairs({ bar:GetRegions() }) do
    if reg ~= t and reg.GetDrawLayer and reg:GetDrawLayer() == "BACKGROUND" and reg.SetColorTexture then reg:SetColorTexture(0.03, 0.035, 0.045, 0.9) end
  end
  if BT then
    local o = CreateFrame("Frame", nil, bar, BT)
    o:SetPoint("TOPLEFT", -1, 1); o:SetPoint("BOTTOMRIGHT", 1, -1)
    if o.SetBackdrop then o:SetBackdrop(BD_EDGE); o:SetBackdropBorderColor(C.border[1], C.border[2], C.border[3], 1) end
    level(o, bar, 1)
    bar.__obsEdge = o
  end
end

local function styleCheck(cb)
  if cb.__obsChk then return end
  cb.__obsChk = true
  local w, h = cb:GetWidth() or 24, cb:GetHeight() or 24
  local tw = max(20, min(30, w + 2)); local th = floor(tw * 0.56 + 0.5)
  local function place(t)
    if not t then return end
    t:ClearAllPoints(); t:SetSize(tw, th); t:SetPoint("RIGHT", cb, "RIGHT", -4, 0)
  end
  cb:SetNormalTexture(ART .. "toggle_off"); place(cb:GetNormalTexture())
  cb:SetPushedTexture(ART .. "toggle_off"); place(cb:GetPushedTexture())
  cb:SetCheckedTexture(ART .. "toggle_on"); place(cb.GetCheckedTexture and cb:GetCheckedTexture())
  if cb.SetDisabledCheckedTexture then cb:SetDisabledCheckedTexture(ART .. "toggle_on"); place(cb.dcheckedTex or (cb.GetDisabledCheckedTexture and cb:GetDisabledCheckedTexture())) end
  local hl = cb:CreateTexture(nil, "HIGHLIGHT"); hl:SetTexture(ART .. "glow"); hl:SetVertexColor(A[1], A[2], A[3], 0.35)
  hl:SetSize(tw + 14, th + 12); hl:SetPoint("CENTER", cb:GetNormalTexture(), "CENTER")
  if hl.SetBlendMode then hl:SetBlendMode("ADD") end
  cb:SetHighlightTexture(hl)
  -- its label a little further from the wider switch
  local lab = rawget(cb, "Text") or rawget(cb, "text")
  if lab and lab.ClearAllPoints then lab:ClearAllPoints(); lab:SetPoint("LEFT", cb, "RIGHT", 4, 1) end
end

local function styleEdit(e)
  if e.__obsEdit then return end
  e.__obsEdit = true
  for _, k in ipairs({ "Left", "Right", "Middle", "Mid" }) do
    local t = rawget(e, k)
    if type(t) == "table" and t.Hide then t:Hide() end
  end
  local n = e.GetName and e:GetName()
  if n then for _, k in ipairs({ "Left", "Right", "Middle", "Mid" }) do local t = _G[n .. k]; if type(t) == "table" and t.Hide then t:Hide() end end end
  texBox(e, function(t) t:SetPoint("TOPLEFT", -6, 2); t:SetPoint("BOTTOMRIGHT", 2, -2) end, C.well, C.border)
  e.__skinned = true
end

local function styleSlider(s)
  if s.__obsSlider then return end
  s.__obsSlider = true
  if s.SetBackdrop then
    s:SetBackdrop({ bgFile = ART .. "white", edgeFile = ART .. "edge", edgeSize = 8, insets = { left = 1, right = 1, top = 6, bottom = 6 } })
    s:SetBackdropColor(C.border[1], C.border[2], C.border[3], 1)
    s:SetBackdropBorderColor(0, 0, 0, 0)
  end
  local th = s.GetThumbTexture and s:GetThumbTexture()
  if th then th:SetTexture(ART .. "disc"); th:SetSize(12, 12); th:SetVertexColor(A[1], A[2], A[3], 1) end
end

-- a 3D model's showcase: a dark well with a soft stage glow, a floor light, a vignette and an accent edge
local function showcase(f, opt)
  opt = opt or {}
  local glow = tex(f, "BACKGROUND", 3, "glow")
  glow:SetPoint("CENTER", 0, opt.glowY or -2); glow:SetSize(opt.glowW or 140, opt.glowH or 120)
  local gc = opt.color or A
  glow:SetVertexColor(gc[1], gc[2], gc[3], opt.glowA or 0.22)
  local fl = tex(f, "BACKGROUND", 4, "floor")
  fl:SetPoint("BOTTOM", 0, opt.floorY or 2); fl:SetSize(opt.floorW or 110, opt.floorH or 22)
  fl:SetVertexColor(gc[1], gc[2], gc[3], opt.floorA or 0.45)
  if fl.SetBlendMode then fl:SetBlendMode("ADD") end
  local v = tex(f, "BACKGROUND", 5, "vignette")
  v:SetPoint("TOPLEFT", 1, -1); v:SetPoint("BOTTOMRIGHT", -1, 1); v:SetAlpha(opt.vignette or 0.8)
  if not opt.noEdge then
    local e = tex(f, "BORDER", 4, "white")
    e:SetPoint("BOTTOMLEFT", 2, 1); e:SetPoint("BOTTOMRIGHT", -2, 1); e:SetHeight(1)
    e:SetVertexColor(gc[1], gc[2], gc[3], 0.55)
  end
  return glow, fl, v
end
S.Showcase = showcase

function S.ModelBox(box, cover)
  translateColours(box)
  setBD(box, C.well, C.border)
  showcase(box, { glowW = 110, glowH = 70, glowY = -4, floorW = 74, floorH = 14, floorY = 3, vignette = 0.9 })
  local hl = box:CreateTexture(nil, "HIGHLIGHT"); hl:SetTexture(ART .. "white")
  hl:SetPoint("TOPLEFT", 1, -1); hl:SetPoint("BOTTOMRIGHT", -1, 1); hl:SetVertexColor(A[1], A[2], A[3], 0.08)
  if hl.SetBlendMode then hl:SetBlendMode("ADD") end
  box:SetHighlightTexture(hl)
  if cover then
    -- the count and the material sit over a dark fade at the foot of the picture
    local fade = cover:CreateTexture(nil, "ARTWORK", nil, -1); fade:SetTexture(ART .. "vfade")
    fade:SetPoint("BOTTOMLEFT", 1, 1); fade:SetPoint("BOTTOMRIGHT", -1, 1); fade:SetHeight(22)
    fade:SetVertexColor(0, 0, 0, 0.75)
  end
end

function S.AbilityButton(b)
  if BT then
    local o = CreateFrame("Frame", nil, b, BT)
    o:SetPoint("TOPLEFT", -1, 1); o:SetPoint("BOTTOMRIGHT", 1, -1)
    if o.SetBackdrop then o:SetBackdrop(BD_EDGE); o:SetBackdropBorderColor(C.borderHi[1], C.borderHi[2], C.borderHi[3], 1) end
    level(o, b, 2)
  end
end

function S.RoundButton(b, size)
  b.ring:SetTexture(ART .. "ring"); b.ring:SetVertexColor(C.border[1] + 0.06, C.border[2] + 0.07, C.border[3] + 0.08, 1)
  b.glow:SetTexture(ART .. "glow"); b.glow:SetVertexColor(A[1], A[2], A[3], 1); b.glow:SetSize(size * 1.6, size * 1.6)
  local disc = b:CreateTexture(nil, "BACKGROUND", nil, 2); disc:SetTexture(ART .. "disc")
  disc:SetAllPoints(); disc:SetVertexColor(C.btn[1], C.btn[2], C.btn[3], 1)
  local show = b.ShowGlow
  function b:ShowGlow()
    show(self)
    if self.selected then self.ring:SetVertexColor(A[1], A[2], A[3], 1); self.glow:SetAlpha(0.45)
    elseif self.hover then self.ring:SetVertexColor(C.borderHi[1] + 0.15, C.borderHi[2] + 0.15, C.borderHi[3] + 0.15, 1); self.glow:SetAlpha(0.18)
    else self.ring:SetVertexColor(C.border[1] + 0.06, C.border[2] + 0.07, C.border[3] + 0.08, 1) end
    if self.label then self.label:SetTextColor(self.selected and 1 or C.text2[1], self.selected and 1 or C.text2[2], self.selected and 1 or C.text2[3]) end
    if self.__obsIcon then
      local c = self.selected and A or self.hover and { 1, 1, 1 } or { 0.62, 0.66, 0.72 }
      self.icon:SetVertexColor(c[1], c[2], c[3], 1)
    end
  end
end

---------------------------------------------------------------- the leftovers: one walk over a part of the window
local SEL_TEX = "interface\\buttons\\checkbuttonhilight"
function S.Walk(root)
  if not root then return end
  local function walk(f, depth)
    if depth > 40 then return end
    if not f.__obsW then
      f.__obsW = true
      local ot = f.GetObjectType and f:GetObjectType()
      if ot == "CheckButton" then styleCheck(f)
      elseif ot == "EditBox" then styleEdit(f)
      elseif ot == "StatusBar" then S.Bar(f)
      elseif ot == "Slider" then styleSlider(f) end
      -- a tooltip-bordered box a page made on its own (not through UI.Panel)
      if not f.__obsBD and f.GetBackdrop then
        local bd = f:GetBackdrop()
        local edge = bd and type(bd.edgeFile) == "string" and bd.edgeFile:lower() or ""
        if edge:find("ui%-tooltip%-border") or edge:find("ui%-dialogbox%-border") then
          local r, g, b, a = f:GetBackdropColor()
          local r2, g2, b2, a2 = f:GetBackdropBorderColor()
          translateColours(f)
          f:SetBackdrop(BD); f.__obsBD = true
          f:SetBackdropColor(r, g, b, a); f:SetBackdropBorderColor(r2, g2, b2, a2)
        elseif bd == BD then
          -- a page's own box on the look's backdrop (U.BACKDROP_DIALOG): a card, unless the page coloured it
          translateColours(f); f.__obsBD = true
          local r, g, b = f:GetBackdropColor()
          if r and r > 0.98 and g > 0.98 and b > 0.98 then
            f.__obsSet = true
            f:SetBackdropColor(C.card[1], C.card[2], C.card[3], 1); f:SetBackdropBorderColor(C.border[1], C.border[2], C.border[3], 1)
            f.__obsSet = nil
          elseif r then
            -- coloured before the look saw it: through the look's colour map once
            local a = select(4, f:GetBackdropColor())
            local r2, g2, b2, a2 = f:GetBackdropBorderColor()
            f:SetBackdropColor(r, g, b, a)
            if r2 then f:SetBackdropBorderColor(r2, g2, b2, a2) end
          end
        end
      end
      -- a quality band along a card's top (the Shop's wares): white ones in a quiet grey
      local band = rawget(f, "band")
      if type(band) == "table" and band.SetColorTexture and not band.__obs then
        band.__obs = true
        local sct = band.SetColorTexture
        band.SetColorTexture = function(self, r, g, b, a)
          if r and greyish(r, g, b) and max(r, g, b) > 0.62 then r, g, b = 0.44, 0.47, 0.52 end
          return sct(self, r, g, b, a)
        end
      end
      -- a selection glow (a chosen slot, class or spot): the accent outline
      local sel = rawget(f, "sel")
      if type(sel) == "table" and sel.SetTexture and not sel.__obs then
        sel.__obs = true
        sel:SetTexture(ART .. "sel"); if sel.SetBlendMode then sel:SetBlendMode("BLEND") end
        sel:SetVertexColor(A[1], A[2], A[3], 1)
      end
    end
    for _, r in ipairs({ f:GetRegions() }) do
      if not r.__obsW and r.GetObjectType and r:GetObjectType() == "FontString" then
        r.__obsW = true
        local fo = r.GetFontObject and r:GetFontObject()
        local name = fontName(fo)
        local m = name and S.fonts[name]
        if m then
          local cr, cg, cb, ca = r:GetTextColor()
          local fr, fg, fb = fo.GetTextColor and fo:GetTextColor()
          r:SetFontObject(m)
          -- a colour the page set (not the old font's own) stays
          if cr and fr and fg and fb and cg and cb and (math.abs(cr - fr) > 0.02 or math.abs(cg - fg) > 0.02 or math.abs(cb - fb) > 0.02) then r:SetTextColor(cr, cg, cb, ca) end
        end
        S.FontString(r)
      end
    end
    for _, c in ipairs({ f:GetChildren() }) do walk(c, depth + 1) end
  end
  walk(root, 0)
end

---------------------------------------------------------------- the window
local TAB_SUB = {
  Achievements = "Achievements you earned and the ones still to get.",
  Settings = "Cat, display, chat and sound options, help and info.",
}
local VIEW_SUB = {
  Fight = "Your cat fights through zones and dungeons.",
  Abilities = "Learn your cat's abilities and train their ranks with TapCoins.",
  Expeditions = "Send your cats away for real time, on their own or with your party.",
}
local ICON = { Gear = "ic_gear", Appearance = "ic_appearance", Adventure = "ic_adventure", Professions = "ic_professions",
  Quests = "ic_quests", Shop = "ic_shop", Casino = "ic_casino", Leaderboard = "ic_leaderboard",
  Achievements = "ic_achievements", Settings = "ic_settings", Compendium = "ic_compendium" }

local function plain(t) return tostring(t or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "") end

-- a sidebar row: its line icon, the label and a count on the right
local function navRow(win, nav, label, iconKey, onClick)
  local b = CreateFrame("Button", nil, nav)
  b:SetSize(NAV_W - 20, 28)
  b.bg = solid(b, "BACKGROUND", 1, C.btnHi, 1); b.bg:SetAllPoints(); b.bg:SetAlpha(0)
  b.glow = tex(b, "BACKGROUND", 2, "hfade"); b.glow:SetAllPoints(); b.glow:SetVertexColor(A[1], A[2], A[3], 0.16); b.glow:Hide()
  b.bar = solid(b, "ARTWORK", 2, A, 1); b.bar:SetPoint("TOPLEFT", 0, -5); b.bar:SetPoint("BOTTOMLEFT", 0, 5); b.bar:SetWidth(2); b.bar:Hide()
  b.icon = tex(b, "ARTWORK", 1, iconKey); b.icon:SetSize(16, 16); b.icon:SetPoint("LEFT", 12, 0)
  b.label = fs(b, "Nav", label, "LEFT"); b.label:SetPoint("LEFT", 36, 0)
  b.badge = CreateFrame("Frame", nil, b, BT); b.badge:SetSize(24, 15); b.badge:SetPoint("RIGHT", -8, 0)
  setBD(b.badge, C.accentDim, C.accentDim, 0.9)
  b.badge.text = fs(b.badge, "Badge", "", "CENTER"); b.badge.text:SetPoint("CENTER", 0, 0)
  b.badge:Hide()
  function b:Paint()
    local on, over, down = self.selected, self.over, self.down
    self.bg:SetAlpha(on and 0.9 or over and 0.55 or 0)
    if down then self.bg:SetAlpha(1) end
    self.glow:SetShown(on and true or false); self.bar:SetShown(on and true or false)
    local ic = on and A or over and { 0.9, 0.92, 0.95 } or { 0.50, 0.54, 0.60 }
    self.icon:SetVertexColor(ic[1], ic[2], ic[3], 1)
    local tc = (on or over) and { 1, 1, 1 } or C.text2
    self.label:SetTextColor(tc[1], tc[2], tc[3])
    self.label:SetPoint("LEFT", down and 37 or 36, down and -1 or 0)
  end
  function b:SetCount(n)
    n = tonumber(n) or 0
    if n > 0 then
      local t = n > 99 and "99+" or tostring(n)
      self.badge.text:SetText(t); self.badge:SetWidth(max(20, #t * 6 + 10)); self.badge:Show()
    else self.badge:Hide() end
  end
  b:SetScript("OnEnter", function(self) self.over = true; self:Paint() end)
  b:SetScript("OnLeave", function(self) self.over = nil; self.down = nil; self:Paint() end)
  b:SetScript("OnMouseDown", function(self) self.down = true; self:Paint() end)
  b:SetScript("OnMouseUp", function(self) self.down = nil; self:Paint() end)
  b:SetScript("OnClick", onClick)
  b:Paint()
  return b
end

local function buildSidebar(win)
  local P = win.parts
  local H = P.H or 620
  local nav = CreateFrame("Frame", nil, win, BT)
  nav:SetPoint("TOPLEFT", 1, -1); nav:SetPoint("BOTTOMLEFT", 1, 1); nav:SetWidth(NAV_W - 1)
  local bg = solid(nav, "BACKGROUND", 0, C.bg0, 1); bg:SetAllPoints()
  local line = solid(nav, "BORDER", 0, C.border, 0.9); line:SetPoint("TOPRIGHT"); line:SetPoint("BOTTOMRIGHT"); line:SetWidth(1)
  level(nav, win, 2)
  win.obsNav = nav
  local names = win.tabNames or P.tabNames or {}
  local idx = {}
  for i, n in ipairs(names) do idx[n] = i end
  local groups = {
    { "CHARACTER", { "Gear", "Appearance", "Adventure" } },
    { "MAKE", { "Professions", "Quests", "Shop" } },
    { "PLAY", { "Casino", "Leaderboard" } },
  }
  win.navButtons = {}
  local y = -66
  for _, g in ipairs(groups) do
    local h = fs(nav, "NavHead", g[1], "LEFT"); h:SetPoint("TOPLEFT", 22, y - 10)
    if h.SetSpacing then h:SetSpacing(0) end
    y = y - 26
    for _, n in ipairs(g[2]) do
      local i = idx[n]
      if i then
        local b = navRow(win, nav, n, ICON[n], function() win:ClickTab(i); TCF:PlaySound("click") end)
        b:SetPoint("TOPLEFT", 10, y)
        b.tab = i
        win.navButtons[i] = b
        y = y - 30
      end
    end
    y = y - 8
  end
  -- Achievements, Settings and the Compendium at the foot
  local foot = H - 14 - 3 * 30
  local div = solid(nav, "BORDER", 1, C.border, 0.8); div:SetPoint("TOPLEFT", 16, -(foot - 8)); div:SetPoint("TOPRIGHT", -16, -(foot - 8)); div:SetHeight(1)
  local fy = -foot
  for _, n in ipairs({ "Achievements", "Settings" }) do
    local i = idx[n]
    if i then
      local b = navRow(win, nav, n, ICON[n], function() win:ClickTab(i); TCF:PlaySound("click") end)
      b:SetPoint("TOPLEFT", 10, fy); b.tab = i; win.navButtons[i] = b
      fy = fy - 30
    end
  end
  local comp = navRow(win, nav, "Compendium", ICON.Compendium, function() TCF:ToggleCompendium(); TCF:PlaySound("click") end)
  comp:SetPoint("TOPLEFT", 10, fy)
  win.navCompendium = comp
  -- every row's tooltip, as the tab it stands for had (the round buttons' words)
  for i, b in pairs(win.navButtons) do
    local info = TCF.WIN_TAB_ICONS and TCF.WIN_TAB_ICONS[names[i]]
    local sub = (info and info[2]) or TAB_SUB[names[i]]
    if sub then
      local enter = b:GetScript("OnEnter")
      b:SetScript("OnEnter", function(self)
        enter(self)
        GameTooltip:SetOwner(self, "ANCHOR_RIGHT"); GameTooltip:AddLine(names[i], 1, 0.82, 0); GameTooltip:AddLine(sub, 1, 1, 1, true)
        if names[i] == "Adventure" and TCF.AdventureCountLines then for _, l in ipairs(TCF:AdventureCountLines()) do GameTooltip:AddLine(l, 0.4, 1, 0.4) end end
        GameTooltip:Show()
      end)
      local leave = b:GetScript("OnLeave")
      b:SetScript("OnLeave", function(self) leave(self); GameTooltip:Hide() end)
    end
  end
  return nav
end

-- the logo: the line cat mark, the name and the version (top-left, over the sidebar; alone in compact)
local function buildLogo(win)
  local L = CreateFrame("Frame", nil, win)
  L:SetSize(NAV_W - 20, 40); L:SetPoint("TOPLEFT", 14, -12)
  level(L, win, 4)
  local glow = tex(L, "BACKGROUND", 0, "glow"); glow:SetSize(46, 46); glow:SetPoint("CENTER", L, "LEFT", 14, -1)
  glow:SetVertexColor(A[1], A[2], A[3], 0.35)
  local mark = tex(L, "ARTWORK", 0, "mark"); mark:SetSize(24, 24); mark:SetPoint("LEFT", 2, 0); mark:SetVertexColor(A[1], A[2], A[3], 1)
  local name = fs(L, "Logo", "TapCat", "LEFT"); name:SetPoint("TOPLEFT", 34, -5)
  local sub = fs(L, "LogoSub", "F O R E V E R", "LEFT"); sub:SetPoint("TOPLEFT", name, "BOTTOMLEFT", 1, -3)
  local ver = fs(L, "DisableSmall", "v" .. tostring(TCF.version or ""), "LEFT"); ver:SetPoint("BOTTOMLEFT", name, "BOTTOMRIGHT", 5, 1)
  ver:SetFontObject(F.Subtitle); ver:SetTextColor(C.text3[1], C.text3[2], C.text3[3])
  win.obsLogo = L
  return L
end

-- a square header button with a line icon
local function headerIcon(b, iconKey, size)
  if not b then return end
  size = size or 28
  b:SetSize(size, size)
  if not b.__obsFrame then
    b.__obsFrame = texBox(b, function(t) t:SetAllPoints() end, C.btn, C.border)
  end
  local ic = b.icon
  if not ic then
    for _, r in ipairs({ b:GetRegions() }) do if r.GetDrawLayer and r:GetDrawLayer() == "ARTWORK" and r.SetTexture then ic = r; break end end
  end
  if ic then
    if iconKey then ic:SetTexture(ART .. iconKey); ic:SetTexCoord(0, 1, 0, 1); ic:SetVertexColor(0.78, 0.81, 0.86, 1) end
    ic:ClearAllPoints(); ic:SetPoint("CENTER"); ic:SetSize(size - (iconKey and 12 or 8), size - (iconKey and 12 or 8))
    b.__obsIcon = ic
  end
  if b.sel then
    b.sel:SetTexture(ART .. "sel"); if b.sel.SetBlendMode then b.sel:SetBlendMode("BLEND") end; b.sel:SetVertexColor(A[1], A[2], A[3], 1)
  end
  local hl = b:CreateTexture(nil, "HIGHLIGHT"); hl:SetTexture(ART .. "white"); hl:SetPoint("TOPLEFT", 1, -1); hl:SetPoint("BOTTOMRIGHT", -1, 1)
  hl:SetVertexColor(1, 1, 1, 0.08); if hl.SetBlendMode then hl:SetBlendMode("ADD") end
  b:SetHighlightTexture(hl)
  hoverable(b, function(self, on)
    local o = self.__obsFrame
    if o then o:SetBorder(on and C.borderHi or C.border) end
    if self.__obsIcon and iconKey then local v = on and 1 or 0.78; self.__obsIcon:SetVertexColor(v, v + 0.02, v + 0.05, 1) end
  end, true)
end

-- the page's title and subtitle, over the page in the right column's card
local function headerText(win)
  local names = win.tabNames or {}
  local t = win.tab
  local name = names[t] or ""
  local sub
  local info = TCF.WIN_TAB_ICONS and TCF.WIN_TAB_ICONS[name]
  sub = (info and info[2]) or TAB_SUB[name] or ""
  if t == win.TAB_ADVENTURE then
    local v = win.subTab and names[win.subTab] or "Fight"
    if v ~= "Fight" then name = name .. "  |cff6f7883/|r  " .. v end
    sub = VIEW_SUB[v] or sub
  elseif t == win.TAB_CASINO then
    local cv = TCF.casinoView
    if cv and cv.Section and cv:Section() == "party" then
      name = "Party Games"; sub = "Death roll, rock paper scissors and chess, against the house cat, the computer or a friend."
    else
      sub = "Slots, Blackjack and Solitaire."
    end
  end
  local tk = win.Takeover and win:Takeover()
  if tk and tk.title then name = tk.title end
  return name, sub
end

local function buildHeader(win)
  local P = win.parts
  local right = P.right
  -- the right column's card: the page title and subtitle over the page (the old tab rows' place)
  local card = CreateFrame("Frame", nil, win, BT)
  card:SetPoint("TOPLEFT", right, "TOPLEFT", 0, 60); card:SetPoint("BOTTOMRIGHT", right, "BOTTOMRIGHT", 0, 0)
  setBD(card, C.card, C.border, 0.96)
  accentLine(card, 3, 0.85, 1)
  level(card, right, 0)
  card.title = fs(card, "Title", "", "LEFT"); card.title:SetPoint("TOPLEFT", 16, -12)
  card.sub = fs(card, "Subtitle", "", "LEFT"); card.sub:SetPoint("TOPLEFT", 16, -36); card.sub:SetWidth(528)
  if card.sub.SetWordWrap then card.sub:SetWordWrap(false) end
  local div = solid(card, "BORDER", 1, C.border, 0.7); div:SetPoint("TOPLEFT", 12, -57); div:SetPoint("TOPRIGHT", -12, -57); div:SetHeight(1)
  win.obsCard = card
  -- the right column's own box goes: the card is its frame
  if right.SetBackdrop then right:SetBackdrop(nil) end
  -- the top bar: a hairline under the header row
  local top = CreateFrame("Frame", nil, win)
  top:SetPoint("TOPLEFT", NAV_W, 0); top:SetPoint("TOPRIGHT", 0, 0); top:SetHeight(TOP_H)
  local tl = solid(top, "BORDER", 0, C.border, 0.7); tl:SetPoint("BOTTOMLEFT", 0, 0); tl:SetPoint("BOTTOMRIGHT", 0, 0); tl:SetHeight(1)
  local tg = tex(top, "BACKGROUND", 0, "vfade"); tg:SetAllPoints(); tg:SetVertexColor(0.09, 0.105, 0.125, 0.9); tg:SetTexCoord(0, 1, 1, 0)
  win.obsTop = top
  -- the TapCoins in a pill, the Treasure Bag in a square, the close button as a thin cross
  if P.coins then
    P.coins:SetFontObject(F.Coins)
    win.obsCoinPill = texBox(win, function(t)
      t:SetPoint("TOPLEFT", P.coins, "TOPLEFT", -10, 7); t:SetPoint("BOTTOMRIGHT", P.coins, "BOTTOMRIGHT", 10, -7)
    end, C.well, C.border)
  end
  if P.bagBtn then
    local b = P.bagBtn
    texBox(b, function(t) t:SetPoint("TOPLEFT", -3, 3); t:SetPoint("BOTTOMRIGHT", 3, -3) end, C.well, C.border)
    if b.glow then b.glow:SetTexture(ART .. "glow"); b.glow:SetVertexColor(A[1], A[2], A[3], 0.9); b.glow:SetSize(64, 64) end
    local hl = b:CreateTexture(nil, "HIGHLIGHT"); hl:SetTexture(ART .. "white"); hl:SetAllPoints(); hl:SetVertexColor(1, 1, 1, 0.1)
    if hl.SetBlendMode then hl:SetBlendMode("ADD") end
    b:SetHighlightTexture(hl)
  end
  if P.bagLabel then P.bagLabel:SetFontObject(F.Subtitle); P.bagLabel:SetTextColor(C.text2[1], C.text2[2], C.text2[3]) end
  if P.close then
    local c = P.close
    c:SetSize(26, 26)
    c:SetNormalTexture(ART .. "close"); c:GetNormalTexture():SetVertexColor(0.62, 0.66, 0.72, 1)
    c:SetPushedTexture(ART .. "close"); c:GetPushedTexture():SetVertexColor(1, 1, 1, 1)
    local hl = c:CreateTexture(nil, "HIGHLIGHT"); hl:SetTexture(ART .. "white"); hl:SetAllPoints(); hl:SetVertexColor(0.9, 0.3, 0.32, 0.22)
    c:SetHighlightTexture(hl)
    c:ClearAllPoints(); c:SetPoint("TOPRIGHT", -10, -10)
  end
  -- the old title and version: the logo took their place
  if P.title then P.title:SetAlpha(0) end
  if P.ver then P.ver:SetAlpha(0) end
end

local function styleStage(win)
  local P = win.parts
  local stage, left = P.stage, P.left
  if not stage then return end
  accentLine(left, 3, 0.85, 1)
  translateColours(stage)
  setBD(stage, C.well, C.border)
  for _, r in ipairs({ stage:GetRegions() }) do
    if r.GetDrawLayer and r:GetDrawLayer() == "BACKGROUND" and r.SetColorTexture and not r.__obs then
      r:SetColorTexture(0.045, 0.052, 0.064, 1); r.__obs = true
    end
  end
  showcase(stage, { glowW = 300, glowH = 280, glowY = 6, glowA = 0.42, floorW = 220, floorH = 40, floorY = 4, floorA = 0.75, vignette = 0.75 })
  -- a soft light rising from the stage's floor
  local lift = tex(stage, "BACKGROUND", 2, "vfade"); lift:SetPoint("BOTTOMLEFT", 1, 1); lift:SetPoint("BOTTOMRIGHT", -1, 1); lift:SetHeight(90)
  lift:SetVertexColor(A[1], A[2], A[3], 0.10)
  -- the companion's own little floor light
  local cm = win.companionModel
  if cm then
    local fl = tex(stage, "BACKGROUND", 6, "floor"); fl:SetSize(70, 14); fl:SetPoint("BOTTOM", cm, "BOTTOM", 0, 2)
    fl:SetVertexColor(0.55, 0.75, 1, 0.35); if fl.SetBlendMode then fl:SetBlendMode("ADD") end
  end
  -- the XP bar in the accent
  if P.xpBar then S.Bar(P.xpBar); P.xpBar:SetStatusBarColor(A[1] * 0.9, A[2] * 0.9, A[3] * 0.9) end
  if P.className then P.className:SetFontObject(F.Title) end
  if win.compactStrip and win.compactStrip.xp then S.Bar(win.compactStrip.xp); win.compactStrip.xp:SetStatusBarColor(A[1] * 0.9, A[2] * 0.9, A[3] * 0.9) end
end

-- a quick fade and rise when a page changes
local function pageFade(win)
  local pages = win.parts and win.parts.pages
  local pi = win.PageIndex and win:PageIndex() or win.tab
  local page = pages and pi and pages[pi]
  local card = win.obsCard
  if not win.obsFader then
    local d = CreateFrame("Frame", nil, win)
    d:Hide()
    d:SetScript("OnUpdate", function(self, e)
      self.t = (self.t or 0) + (e or 0)
      local k = min(1, self.t / 0.16)
      local a = 1 - (1 - k) * (1 - k)
      if self.page then self.page:SetAlpha(a) end
      if self.title then self.title:SetAlpha(a) end
      if self.sub then self.sub:SetAlpha(a) end
      if k >= 1 then self:Hide() end
    end)
    win.obsFader = d
  end
  local d = win.obsFader
  if d.page and d.page ~= page then d.page:SetAlpha(1) end
  d.page, d.t = page, 0
  d.title, d.sub = card and card.title, card and card.sub
  if page then page:SetAlpha(0) end
  d:Show()
end

function S.Sync(win)
  if not win.navButtons then return end
  local names = win.tabNames or {}
  for i, b in pairs(win.navButtons) do
    local on = (win.tab == i) and true or false
    if b.selected ~= on then b.selected = on; b:Paint() end
    -- the counts the text tabs carry ("Adventure (3)", "Quests (1)")
    local t = win.tabButtons and win.tabButtons[i]
    local txt = t and t.GetText and plain(t:GetText()) or ""
    local n = (txt:match("%((%d[%d,]*)%)") or "0"):gsub(",", "")
    b:SetCount(tonumber(n) or 0)
  end
  local card = win.obsCard
  if card then
    local name, sub = headerText(win)
    card.title:SetText(name); card.sub:SetText(sub)
  end
end

function S.OnLayout(win, mode)
  if not win.obsNav then return end
  local P = win.parts
  local compact = mode == "compact"
  win.obsNav:SetShown(not compact)
  if win.obsTop then win.obsTop:ClearAllPoints(); win.obsTop:SetPoint("TOPLEFT", compact and 0 or NAV_W, 0); win.obsTop:SetPoint("TOPRIGHT", 0, 0); win.obsTop:SetHeight(compact and 76 or TOP_H) end
  if win.obsCard then win.obsCard:SetShown(not compact) end
  if P.right and P.right.SetBackdrop then P.right:SetBackdrop(nil) end
  -- the text tabs stay as the window's state (their labels, their counts), drawn in the sidebar instead
  local folded = win.foldedTabs or {}
  local icons = P.iconTabs or {}
  for i, b in ipairs(win.tabButtons or {}) do if not icons[i] and not folded[i] then b:Hide() end end
  local achB = win.tabButtons and win.TAB_ACH and win.tabButtons[win.TAB_ACH]
  local setB = win.tabButtons and win.TAB_SETTINGS and win.tabButtons[win.TAB_SETTINGS]
  if achB then achB:SetShown(compact) end
  if setB then setB:SetShown(compact) end
  if win.compIcon then win.compIcon:SetShown(false) end
  local L = win.obsLogo
  if compact then
    if L then L:ClearAllPoints(); L:SetPoint("TOPLEFT", 14, -10) end
    if achB and L then achB:ClearAllPoints(); achB:SetPoint("LEFT", L, "LEFT", 146, 0) end
    if setB and achB then setB:ClearAllPoints(); setB:SetPoint("LEFT", achB, "RIGHT", 6, 0) end
  else
    if L then L:ClearAllPoints(); L:SetPoint("TOPLEFT", 14, -12) end
    -- the header row: [character column] [compact window], then any buttons other parts added
    if win.paneButton then win.paneButton:ClearAllPoints(); win.paneButton:SetPoint("TOPLEFT", win, "TOPLEFT", NAV_W + 16, -9) end
    if win.layoutButton and win.paneButton then win.layoutButton:ClearAllPoints(); win.layoutButton:SetPoint("LEFT", win.paneButton, "RIGHT", 6, 0) end
    if P.coins then P.coins:ClearAllPoints(); P.coins:SetPoint("TOPRIGHT", win, "TOPRIGHT", -56, -16) end
    if P.bagBtn and P.coins then P.bagBtn:ClearAllPoints(); P.bagBtn:SetPoint("RIGHT", P.coins, "LEFT", -24, 0) end
  end
  if win.layoutButton and win.layoutButton.icon then
    win.layoutButton.icon:SetTexture(ART .. (compact and "ic_wide" or "ic_phone"))
  end
  if win.paneButton and win.paneButton.arrow then win.paneButton.arrow:Hide() end
  -- the compact window's round tabs: the sidebar's line icons
  for _, b in pairs(win.roundTabs or {}) do
    if not b.__obsIcon and b.name and ICON[b.name] then
      b.__obsIcon = true
      b.icon:SetTexture(ART .. ICON[b.name]); b.icon:SetTexCoord(0, 1, 0, 1); b.icon:SetSize(22, 22)
      b:ShowGlow()
    end
  end
  if win.paneButton and win.paneButton.icon then win.paneButton.icon:SetDesaturated(false) end
  S.Sync(win)
end

function S.CasinoSign(sign, parts)
  accentLine(sign, 3, 0.9, 1)
  if parts.plate then parts.plate:Hide() end
  for _, b in ipairs(parts.bulbs or {}) do b:Hide() end
  if parts.title then
    parts.title:SetFontObject(S.fonts.GameFontNormalLarge); parts.title:SetTextColor(1, 1, 1)
  end
  local glow = tex(sign, "BACKGROUND", 3, "glow"); glow:SetPoint("CENTER", 0, 14); glow:SetSize(260, 70)
  glow:SetVertexColor(A[1], A[2], A[3], 0.16)
end

function S.AdventureScene(scene, slots, catHolder)
  -- a dark vignette and a fade at the foot of the fight, the accent line along its top
  local v = tex(scene, "BACKGROUND", 4, "vignette"); v:SetPoint("TOPLEFT", 1, -1); v:SetPoint("BOTTOMRIGHT", -1, 1); v:SetAlpha(0.85)
  local foot = tex(scene, "BACKGROUND", 5, "vfade"); foot:SetPoint("BOTTOMLEFT", 1, 1); foot:SetPoint("BOTTOMRIGHT", -1, 1); foot:SetHeight(60)
  foot:SetVertexColor(0, 0, 0, 0.55)
  accentLine(scene, 3, 0.9, 1)
  -- the cat's floor light (the accent) and the enemies' (a warm red)
  if catHolder then
    local fl = tex(catHolder, "BACKGROUND", 0, "floor"); fl:SetSize(150, 30); fl:SetPoint("BOTTOM", 0, -6)
    fl:SetVertexColor(A[1], A[2], A[3], 0.6); if fl.SetBlendMode then fl:SetBlendMode("ADD") end
  end
  for _, f in ipairs(slots or {}) do
    local fl = tex(f, "BACKGROUND", 0, "floor"); fl:SetSize(130, 26); fl:SetPoint("BOTTOM", 0, 2)
    fl:SetVertexColor(1, 0.35, 0.28, 0.55); if fl.SetBlendMode then fl:SetBlendMode("ADD") end
    -- the name and health bar on a dark plate over the creature
    if f.top and f.bar and f.name and BT then
      f.name:SetFontObject(F.NormalSmall); f.name:SetWidth(100)
      if f.name.SetMaxLines then f.name:SetMaxLines(2) end
      local plate = CreateFrame("Frame", nil, f.top, BT)
      plate:SetPoint("BOTTOMLEFT", f.bar, "BOTTOMLEFT", -5, -4); plate:SetPoint("BOTTOMRIGHT", f.bar, "BOTTOMRIGHT", 5, -4)
      plate:SetPoint("TOP", f.name, "TOP", 0, 4)
      setBD(plate, { 0.02, 0.025, 0.03 }, C.border, 0.72, 0.9)
      level(plate, f.top, -1)
    end
  end
end

-- the fight's numbers: Inter, outlined, the big ones bigger, and started over the health bars
-- a page's section heading (Settings): accent small caps over a quiet rule
function S.Heading(h, line, red)
  h:SetFontObject(F.NavHead)
  if red then h:SetTextColor(1, 0.42, 0.42) else h:SetTextColor(A[1], A[2], A[3]) end
  h:SetText(h:GetText():upper())
  if red then line:SetColorTexture(0.85, 0.3, 0.3, 0.4) else line:SetColorTexture(C.border[1], C.border[2], C.border[3], 1) end
end

function S.Float(s, big, y, r, g, b)
  s:SetFontObject(big and F.FloatBig or F.Float)
  if r then s:SetTextColor(r, g, b) end
  return y + 34
end

---------------------------------------------------------------- building and finishing the window
-- the outermost wrapper of the window's constructor (this file loads last): the look is picked before anything is
-- built, and finished once every file has added its part
do
  local create = TCF.CreateWindow
  function TCF:CreateWindow(...)
    local Sk = TCF.PickSkin and TCF:PickSkin()
    local on = Sk == S
    -- the pages' own boxes (U.BACKDROP_PANEL / _DIALOG) take the look's backdrop
    local U = TCF.UI
    if on and U then U.BACKDROP_PANEL, U.BACKDROP_DIALOG = BD, BD end
    local r = create(self, ...)
    if on and self.window and not self.window.obsDone then S.Finish(self.window) end
    return r
  end
end

function S.Finish(win)
  win.obsDone = true
  local P = win.parts or {}
  -- the window: the slate fill, a 1 px border and a soft shadow around it
  if win.SetBackdrop then
    win:SetBackdrop(BD)
    win:SetBackdropColor(C.bg1[1], C.bg1[2], C.bg1[3], 0.98)
    win:SetBackdropBorderColor(C.border[1] + 0.03, C.border[2] + 0.03, C.border[3] + 0.03, 1)
  end
  if BT then
    local sh = CreateFrame("Frame", nil, win, BT)
    sh:SetPoint("TOPLEFT", -14, 14); sh:SetPoint("BOTTOMRIGHT", 14, -14)
    if sh.SetBackdrop then sh:SetBackdrop(BD_SHADOW); sh:SetBackdropBorderColor(1, 1, 1, 0.9) end
    if sh.SetFrameLevel then pcall(sh.SetFrameLevel, sh, max(0, (win:GetFrameLevel() or 1) - 1)) end
    win.obsShadow = sh
  end
  buildSidebar(win)
  buildLogo(win)
  buildHeader(win)
  styleStage(win)
  -- the header's own buttons as line-icon squares
  headerIcon(win.paneButton, "ic_pane", 28)
  headerIcon(win.layoutButton, "ic_phone", 28)
  headerIcon(win.compIcon, "ic_compendium", 28)
  local achB = win.tabButtons and win.TAB_ACH and win.tabButtons[win.TAB_ACH]
  local setB = win.tabButtons and win.TAB_SETTINGS and win.tabButtons[win.TAB_SETTINGS]
  headerIcon(achB, "ic_achievements", 26)
  headerIcon(setB, "ic_settings", 26)
  for _, e in ipairs(win.headerExtras or {}) do headerIcon(e.frame, nil, 28) end
  -- the compact menu button
  if win.compactMenuButton then
    local m = win.compactMenuButton
    if m.SetBackdrop then setBD(m, C.btn, C.border) end
  end
  -- the window's leftovers, once now and again on every page change and open
  S.Walk(win)
  local tabSel = win.OnTabSelected
  function win:OnTabSelected(...)
    if tabSel then tabSel(self, ...) end
    S.Walk(self)
    pageFade(self)
    S.Sync(self)
  end
  local refresh = win.Refresh
  function win:Refresh(...)
    local r = refresh(self, ...)
    S.Sync(self)
    return r
  end
  if win.HookScript then win:HookScript("OnShow", function(self) S.Walk(self) end) end
  -- the Casino's two sections change the header's title (Casino, Party Games)
  local cv = TCF.casinoView
  if cv and cv.SetSection then
    local setSec = cv.SetSection
    cv.SetSection = function(self, ...) local r = setSec(self, ...); S.Sync(win); S.Walk(self); return r end
  end
  if win.ApplyLayout then win:ApplyLayout() end
  S.Sync(win)
end
