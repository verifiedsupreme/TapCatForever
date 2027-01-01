-- TapCatForever: the Arcane Glass look (db.ui.skin = "arcane"). Frosted glass panels over a deep blue-violet
-- nebula with a rune circle, thin bright white-blue edges with a soft glow, arcane blue and violet accents, Inter
-- (InterDisplay Light titles, Inter body text), and a sidebar of glowing rune icons in place of the text tabs.
-- Only looks: every page, button and system works as in the classic look (Skin.lua has the hooks' contract).
local ADDON, TCF = ...

local S = { key = "arcane", name = "Arcane Glass", nav = "sidebar", navW = 184 }
TCF.SKINS.arcane = S
table.insert(TCF.SKIN_ORDER, "arcane")

local A = "Interface\\AddOns\\TapCatForever\\Art\\skin\\arcane\\"
local FONTS = "Interface\\AddOns\\TapCatForever\\Fonts\\"
local BT = BackdropTemplateMixin and "BackdropTemplate" or nil
local floor, min, max, abs = math.floor, math.min, math.max, math.abs
S.ART = A

---------------------------------------------------------------- colours
local C = {
  accent = { 0.435, 0.718, 1.0 },     -- #6fb7ff
  violet = { 0.64, 0.50, 1.0 },
  text = { 0.93, 0.95, 1.0 },
  muted = { 0.60, 0.67, 0.84 },
  dim = { 0.42, 0.47, 0.62 },
  heading = { 0.66, 0.84, 1.0 },
  title = { 0.86, 0.93, 1.0 },
  button = { 0.84, 0.91, 1.0 },
}
S.colors = C

---------------------------------------------------------------- fonts
-- name = { file, size, flags, colour }. The GameFont* names are the game's font objects the addon asks for; the
-- TCFArcane* ones are this look's own (buttons, the sidebar, page titles, the damage numbers).
local F = {
  GameFontNormal = { "Inter-SemiBold", 11.5, "", C.heading },
  GameFontHighlight = { "Inter-Medium", 11.5, "", C.text },
  GameFontDisable = { "Inter-Medium", 11.5, "", C.dim },
  GameFontNormalSmall = { "Inter-SemiBold", 9.5, "", C.heading },
  GameFontHighlightSmall = { "Inter-Medium", 9.5, "", C.text },
  GameFontDisableSmall = { "Inter-Medium", 9.5, "", C.muted },
  GameFontNormalMed1 = { "Inter-SemiBold", 12.5, "", C.heading },
  GameFontNormalMed3 = { "Inter-SemiBold", 13, "", C.heading },
  GameFontHighlightMedium = { "Inter-Medium", 13, "", C.text },
  GameFontNormalLarge = { "InterDisplay-Light", 18, "", C.title },
  GameFontHighlightLarge = { "Inter-Medium", 15, "", C.text },
  GameFontDisableLarge = { "Inter-Medium", 15, "", C.dim },
  GameFontNormalHuge = { "InterDisplay-Light", 22, "", C.title },
  GameFontHighlightHuge = { "InterDisplay-Light", 22, "", C.text },
  NumberFontNormal = { "Inter-SemiBold", 12.5, "OUTLINE", C.text },
  NumberFontNormalSmall = { "Inter-SemiBold", 10.5, "OUTLINE", C.text },
  NumberFontNormalLarge = { "Inter-SemiBold", 15, "OUTLINE", C.text },
  NumberFontNormalYellow = { "Inter-SemiBold", 12.5, "OUTLINE", C.heading },
  TCFArcaneButton = { "Inter-SemiBold", 11, "", C.button },
  TCFArcaneButtonHi = { "Inter-SemiBold", 11, "", { 1, 1, 1 } },
  TCFArcaneButtonDis = { "Inter-SemiBold", 11, "", C.dim },
  TCFArcaneButtonSmall = { "Inter-SemiBold", 9.5, "", C.button },
  TCFArcaneButtonSmallHi = { "Inter-SemiBold", 9.5, "", { 1, 1, 1 } },
  TCFArcaneButtonSmallDis = { "Inter-SemiBold", 9.5, "", C.dim },
  TCFArcaneButtonBig = { "Inter-SemiBold", 18, "", C.button },
  TCFArcaneButtonBigHi = { "Inter-SemiBold", 18, "", { 1, 1, 1 } },
  TCFArcaneNav = { "Inter-Medium", 12, "", { 0.74, 0.80, 0.94 } },
  TCFArcaneNavOn = { "Inter-SemiBold", 12, "", { 1, 1, 1 } },
  TCFArcaneNavHead = { "Inter-SemiBold", 8.5, "", { 0.45, 0.58, 0.86 } },
  TCFArcaneLogo = { "InterDisplay-Light", 21, "", { 1, 1, 1 } },
  TCFArcanePageTitle = { "InterDisplay-Light", 24, "", { 0.95, 0.97, 1.0 } },
  TCFArcanePageSub = { "Inter-Regular", 10, "", C.muted },
  TCFArcaneFloat = { "InterDisplay-ExtraBold", 20, "OUTLINE", { 1, 1, 1 } },
  TCFArcaneFloatBig = { "InterDisplay-ExtraBold", 30, "OUTLINE", { 1, 1, 1 } },
}
S.fontDefs = F
local built = {}
local function fontName(f)
  if type(f) == "table" then return f.GetName and f:GetName() end
  return f
end
-- the look's font object for a name (built the first time it is asked for), nil for a name it leaves alone
function S:Font(font)
  local name = fontName(font)
  local d = name and F[name]
  if not d then return nil end
  local o = built[name]
  if o then return o end
  o = CreateFont("TCFArcane_" .. name)
  o:SetFont(FONTS .. d[1] .. ".otf", d[2], d[3])
  local c = d[4]
  o:SetTextColor(c[1], c[2], c[3])
  if d[3] == "" then
    if o.SetShadowColor then o:SetShadowColor(0, 0, 0.05, 0.85) end
    if o.SetShadowOffset then o:SetShadowOffset(1, -1) end
  end
  built[name] = o
  return o
end
local function Fo(name) return S:Font(name) end

-- WoW's gold heading colour (1, .82, 0) and its near kin read as the look's light arcane blue
local function remapColor(r, g, b)
  if type(r) == "number" and type(g) == "number" and type(b) == "number" and r > 0.94 and g > 0.70 and g < 0.92 and b < 0.25 then
    return C.heading[1], C.heading[2], C.heading[3]
  end
  return r, g, b
end
S.RemapColor = remapColor

-- every FontString made by TCF.UI.Text: gold set later turns arcane blue too
function S:TextCreated(fs)
  if fs.__arcaneText then return end
  fs.__arcaneText = true
  local orig = fs.SetTextColor
  if orig then
    fs.SetTextColor = function(self, r, g, b, a) r, g, b = remapColor(r, g, b); return orig(self, r, g, b, a) end
  end
  local sfo = fs.SetFontObject
  if sfo then
    fs.SetFontObject = function(self, f) return sfo(self, S:Font(f) or f) end
  end
end

---------------------------------------------------------------- backdrops
S.bd = {
  panel = { bgFile = A .. "frost", edgeFile = A .. "edge", tile = true, tileSize = 64, edgeSize = 12,
            insets = { left = 3, right = 3, top = 3, bottom = 3 } },
  dialog = { bgFile = A .. "dialog", edgeFile = A .. "edge", tile = true, tileSize = 128, edgeSize = 14,
             insets = { left = 4, right = 4, top = 4, bottom = 4 } },
  button = { bgFile = A .. "frost", edgeFile = A .. "edge_thin", tile = true, tileSize = 64, edgeSize = 8,
             insets = { left = 2, right = 2, top = 2, bottom = 2 } },
  window = { edgeFile = A .. "edge", edgeSize = 16, insets = { left = 4, right = 4, top = 4, bottom = 4 } },
}
local function copyInto(dst, src)
  for k in pairs(dst) do dst[k] = nil end
  for k, v in pairs(src) do
    if type(v) == "table" then local t = {}; for a, b in pairs(v) do t[a] = b end; dst[k] = t else dst[k] = v end
  end
end

-- once, when the window is first built: the shared backdrop tables (every frame the pages and pop-ups make with
-- TCF.UI.BACKDROP_PANEL or BACKDROP_DIALOG after this) become glass
function S:Activate()
  local U = TCF.UI
  if U.BACKDROP_PANEL then copyInto(U.BACKDROP_PANEL, self.bd.panel) end
  if U.BACKDROP_DIALOG then copyInto(U.BACKDROP_DIALOG, self.bd.dialog) end
end

---------------------------------------------------------------- small makers
local function Tex(parent, file, layer, sub, blend)
  local t = parent:CreateTexture(nil, layer or "ARTWORK", nil, sub or 0)
  if file then t:SetTexture(A .. file) end
  if blend then t:SetBlendMode(blend) end
  return t
end
local function Color(parent, r, g, b, a, layer, sub)
  local t = parent:CreateTexture(nil, layer or "ARTWORK", nil, sub or 0)
  t:SetColorTexture(r, g, b, a or 1)
  return t
end
S.Tex, S.Color = Tex, Color

-- a thin line that fades at both ends (horizontal)
local function HLine(parent, a, layer)
  local t = Tex(parent, "line_fade", layer or "ARTWORK", 2)
  t:SetHeight(1); t:SetVertexColor(C.accent[1], C.accent[2], C.accent[3], a or 0.5)
  return t
end
S.HLine = HLine

-- the shimmer on the active element: a soft band of light that slides across, over and over
local shimmers = {}
local driver
local function ensureDriver()
  if driver then return end
  driver = CreateFrame("Frame")
  driver.t = 0
  driver:SetScript("OnUpdate", function(_, e)
    driver.t = driver.t + e
    for t in pairs(shimmers) do
      local host = t.host
      if host and host:IsVisible() and t:IsShown() then
        local w = host:GetWidth() or 100
        local p = ((driver.t * 0.28 + (t.phase or 0)) % 1.6) - 0.3   -- -0.3 .. 1.3 across the host
        t:ClearAllPoints(); t:SetPoint("CENTER", host, "LEFT", p * w, 0)
        t:SetAlpha(0.30 * math.sin(math.max(0, math.min(1, (p + 0.3) / 1.6)) * math.pi))
      end
    end
  end)
end
local function Shimmer(host, h, phase)
  local t = Tex(host, "shimmer", "OVERLAY", 1, "ADD")
  t:SetSize(max(60, h * 5), h)
  t:SetVertexColor(0.55, 0.75, 1.0, 1)
  t.host, t.phase = host, phase or 0
  t:SetPoint("CENTER", host, "LEFT", (host:GetWidth() or 100) * 0.62, 0)
  t:SetAlpha(0.22)
  shimmers[t] = true
  ensureDriver()
  return t
end
S.Shimmer = Shimmer

---------------------------------------------------------------- panels
-- top level: dark blue glass over the nebula; inside another panel: a light frosted card; alpha 1 (a view that
-- covers what is under it: the Casino, the fight): nearly solid
function S:Panel(f, alpha)
  if not f.SetBackdrop then return true end
  f:SetBackdrop(self.bd.panel)
  local nested = false
  local p = f.GetParent and f:GetParent()
  while p do
    if p.__arcanePanel then nested = true; break end
    p = p.GetParent and p:GetParent()
  end
  f.__arcanePanel = true
  alpha = alpha or 0.85
  if alpha >= 1 then
    f:SetBackdropColor(0.055, 0.07, 0.17, 0.97); f:SetBackdropBorderColor(0.62, 0.82, 1.0, 0.75)
  elseif nested then
    f:SetBackdropColor(0.55, 0.70, 1.0, 0.075); f:SetBackdropBorderColor(0.55, 0.76, 1.0, 0.42)
  else
    f:SetBackdropColor(0.07, 0.09, 0.22, 0.66); f:SetBackdropBorderColor(0.62, 0.82, 1.0, 0.8)
    -- the glass sheen: a faint light at the top
    local sh = Tex(f, "grad_v", "BACKGROUND", 2); sh:SetPoint("TOPLEFT", 3, -3); sh:SetPoint("TOPRIGHT", -3, -3)
    sh:SetHeight(70); sh:SetVertexColor(0.6, 0.78, 1.0, 0.07)
    -- and a bright accent line along its top edge
    local al = HLine(f, 0.85, "BORDER"); al:SetPoint("TOPLEFT", 24, -3); al:SetPoint("TOPRIGHT", -24, -3)
  end
  return true
end

---------------------------------------------------------------- buttons
local BTN_FONT = {
  GameFontNormal = "TCFArcaneButton", GameFontHighlight = "TCFArcaneButtonHi", GameFontDisable = "TCFArcaneButtonDis",
  GameFontNormalSmall = "TCFArcaneButtonSmall", GameFontHighlightSmall = "TCFArcaneButtonSmallHi",
  GameFontDisableSmall = "TCFArcaneButtonSmallDis", GameFontNormalHuge = "TCFArcaneButtonBig",
  GameFontHighlightHuge = "TCFArcaneButtonBigHi", GameFontNormalLarge = "TCFArcaneButtonBig",
}
local function btnFont(f)
  local name = fontName(f)
  if name and BTN_FONT[name] then return Fo(BTN_FONT[name]) end
  return S:Font(f) or f
end

local function enabled(b)
  if b.IsEnabled then local e = b:IsEnabled(); return e and e ~= 0 end
  return true
end

-- a lit button's text: white, at the size the page asked for
local LIT_FONT = { TCFArcane_TCFArcaneButton = "TCFArcaneButtonHi", TCFArcane_TCFArcaneButtonSmall = "TCFArcaneButtonSmallHi",
  TCFArcane_TCFArcaneButtonBig = "TCFArcaneButtonBigHi" }
-- the state look: disabled, lit (the selected tab, section or view) or plain
function S:ButtonLook(b)
  if not b.SetBackdropColor then return end
  local on = enabled(b)
  if not on then
    b:SetBackdropColor(0.5, 0.6, 0.9, 0.035); b:SetBackdropBorderColor(0.5, 0.6, 0.85, 0.28)
  elseif b.arcaneSel then
    b:SetBackdropColor(0.35, 0.58, 1.0, 0.20); b:SetBackdropBorderColor(0.78, 0.92, 1.0, 1)
  else
    b:SetBackdropColor(0.45, 0.62, 1.0, 0.085); b:SetBackdropBorderColor(0.55, 0.76, 1.0, 0.6)
  end
  local lit = on and b.arcaneSel
  if b.selFill then b.selFill:SetShown(lit and true or false); b.selLine:SetShown(lit and true or false) end
  if b.selShim then b.selShim:SetShown(lit and true or false) end
  if b.arcaneSN then
    local nf = b.arcaneNF or Fo("TCFArcaneButton")
    b.arcaneSN(b, lit and (LIT_FONT[fontName(nf)] and Fo(LIT_FONT[fontName(nf)])) or nf)
  end
end

function S:StyleButton(b)
  if b.__arcaneBtn then return end
  b.__arcaneBtn = true
  if b.SetBackdrop then b:SetBackdrop(self.bd.button) end
  local fs = b:CreateFontString(nil, "OVERLAY")
  fs:SetFontObject(Fo("TCFArcaneButton")); fs:SetPoint("CENTER", 0, 0)
  if b.SetFontString then b:SetFontString(fs) end
  -- font objects the page asks for later go through the look's button fonts
  local sn, sh, sd = b.SetNormalFontObject, b.SetHighlightFontObject, b.SetDisabledFontObject
  b.arcaneSN = sn
  b.arcaneNF = Fo("TCFArcaneButton")
  sn(b, b.arcaneNF); sh(b, Fo("TCFArcaneButtonHi")); sd(b, Fo("TCFArcaneButtonDis"))
  b.SetNormalFontObject = function(self, f)
    self.arcaneNF = btnFont(f)
    if self.arcaneSel and enabled(self) then return end
    return sn(self, self.arcaneNF)
  end
  b.SetHighlightFontObject = function(self, f) return sh(self, btnFont(f)) end
  b.SetDisabledFontObject = function(self, f) return sd(self, btnFont(f)) end
  -- hover: a soft light rising from the bottom edge; pressed: a shade
  local hl = Tex(b, "grad_v", "HIGHLIGHT", 0, "ADD")
  hl:SetPoint("TOPLEFT", 2, -2); hl:SetPoint("BOTTOMRIGHT", -2, 2)
  hl:SetTexCoord(0, 1, 1, 0); hl:SetVertexColor(0.45, 0.72, 1.0, 0.32)
  b:SetHighlightTexture(hl)
  local pu = Color(b, 0, 0, 0.05, 0.35, "ARTWORK", 1)
  pu:SetPoint("TOPLEFT", 2, -2); pu:SetPoint("BOTTOMRIGHT", -2, 2)
  b:SetPushedTexture(pu)
  -- lit: filled with light from below, a bright line along the bottom, the shimmer
  b.selFill = Tex(b, "grad_v", "BORDER", 1, "ADD")
  b.selFill:SetPoint("TOPLEFT", 2, -2); b.selFill:SetPoint("BOTTOMRIGHT", -2, 2)
  b.selFill:SetTexCoord(0, 1, 1, 0); b.selFill:SetVertexColor(0.40, 0.62, 1.0, 0.42); b.selFill:Hide()
  b.selLine = Tex(b, "line_fade", "OVERLAY", 2, "ADD")
  b.selLine:SetHeight(2); b.selLine:SetPoint("BOTTOMLEFT", 4, 1); b.selLine:SetPoint("BOTTOMRIGHT", -4, 1)
  b.selLine:SetVertexColor(0.70, 0.90, 1.0, 1); b.selLine:Hide()
  -- the selected state: LockHighlight / UnlockHighlight stay the pages' way to light a button
  b.LockHighlight = function(self) self.arcaneSel = true; S:ButtonLook(self) end
  b.UnlockHighlight = function(self) self.arcaneSel = nil; S:ButtonLook(self) end
  local en, dis, se = b.Enable, b.Disable, b.SetEnabled
  if en then b.Enable = function(self, ...) en(self, ...); S:ButtonLook(self) end end
  if dis then b.Disable = function(self, ...) dis(self, ...); S:ButtonLook(self) end end
  if se then b.SetEnabled = function(self, ...) se(self, ...); S:ButtonLook(self) end end
  self:ButtonLook(b)
end

function S:Button(parent, txt, w, h, onClick)
  local b = CreateFrame("Button", nil, parent, BT)
  b:SetSize(w or 100, h or 22)
  self:StyleButton(b)
  b:SetText(txt)
  b:SetScript("OnClick", onClick)
  return b
end

-- the lit button also shimmers (the sidebar's row, the open tab's buttons)
function S:AddShimmer(b)
  if b.selShim then return end
  b.selShim = Shimmer(b, (b:GetHeight() or 20) - 4, (b:GetLeft() or 0) / 300)
  b.selShim:SetShown(b.arcaneSel and true or false)
end

---------------------------------------------------------------- gear squares, bars, checks, closes, inputs
function S:GearButton(b)
  local hl = Tex(b, "glow", "HIGHLIGHT", 0, "ADD")
  hl:SetPoint("TOPLEFT", -6, 6); hl:SetPoint("BOTTOMRIGHT", 6, -6); hl:SetVertexColor(0.5, 0.78, 1.0, 0.55)
  b:SetHighlightTexture(hl)
end

-- a status bar in the look: the glossy fill, a dark glass trough, a thin edge
function S:Bar(bar, r, g, b)
  local t = bar.GetStatusBarTexture and bar:GetStatusBarTexture()
  if t and t.SetTexture then t:SetTexture(A .. "bar") end
  if r then bar:SetStatusBarColor(r, g, b) end
  if not bar.arcaneTrough then
    local tr = Color(bar, 0.02, 0.03, 0.09, 0.75, "BACKGROUND", -1)
    tr:SetPoint("TOPLEFT", -1, 1); tr:SetPoint("BOTTOMRIGHT", 1, -1)
    bar.arcaneTrough = tr
    local top = Color(bar, 0.6, 0.8, 1.0, 0.35, "OVERLAY", 0); top:SetHeight(1)
    top:SetPoint("BOTTOMLEFT", bar, "TOPLEFT", -1, 0); top:SetPoint("BOTTOMRIGHT", bar, "TOPRIGHT", 1, 0)
    local bot = Color(bar, 0.6, 0.8, 1.0, 0.18, "OVERLAY", 0); bot:SetHeight(1)
    bot:SetPoint("TOPLEFT", bar, "BOTTOMLEFT", -1, 0); bot:SetPoint("TOPRIGHT", bar, "BOTTOMRIGHT", 1, 0)
  end
end

function S:Check(cb)
  if cb.__arcaneCheck then return end
  cb.__arcaneCheck = true
  local box = A .. "box"
  cb:SetNormalTexture(A .. "box"); cb:SetPushedTexture(A .. "box")
  local n = cb.GetNormalTexture and cb:GetNormalTexture()
  if n then n:ClearAllPoints(); n:SetPoint("TOPLEFT", 3, -3); n:SetPoint("BOTTOMRIGHT", -3, 3); n:SetVertexColor(0.62, 0.82, 1.0, 0.95) end
  local p = cb.GetPushedTexture and cb:GetPushedTexture()
  if p then p:ClearAllPoints(); p:SetPoint("TOPLEFT", 3, -3); p:SetPoint("BOTTOMRIGHT", -3, 3); p:SetVertexColor(0.9, 0.96, 1.0, 1) end
  cb:SetHighlightTexture(A .. "glow", "ADD")
  local h = cb.GetHighlightTexture and cb:GetHighlightTexture()
  if h then h:SetVertexColor(0.5, 0.78, 1.0, 0.45) end
  cb:SetCheckedTexture(A .. "check")
  local c = cb.GetCheckedTexture and cb:GetCheckedTexture()
  if c then c:ClearAllPoints(); c:SetPoint("TOPLEFT", 2, -2); c:SetPoint("BOTTOMRIGHT", -2, 2); c:SetVertexColor(0.75, 0.92, 1.0, 1) end
  if cb.SetDisabledCheckedTexture then
    cb:SetDisabledCheckedTexture(A .. "check")
    local d = cb.GetDisabledCheckedTexture and cb:GetDisabledCheckedTexture()
    if d then d:SetVertexColor(0.45, 0.5, 0.62, 0.8) end
  end
  local t = cb.Text or cb.text
  if t and t.SetFontObject then t:SetFontObject(Fo("GameFontNormalSmall")) end
end

function S:Close(b)
  if b.__arcaneClose then return end
  b.__arcaneClose = true
  b:SetNormalTexture(A .. "close"); b:SetPushedTexture(A .. "close"); b:SetHighlightTexture(A .. "glow", "ADD")
  local n = b:GetNormalTexture(); if n then n:SetVertexColor(0.72, 0.86, 1.0, 0.95) end
  local p = b:GetPushedTexture(); if p then p:SetVertexColor(1, 1, 1, 1); p:ClearAllPoints(); p:SetPoint("TOPLEFT", 1, -1); p:SetPoint("BOTTOMRIGHT", 1, -1) end
  local h = b:GetHighlightTexture(); if h then h:SetVertexColor(0.5, 0.75, 1.0, 0.5) end
  if b.SetDisabledTexture then b:SetDisabledTexture(A .. "close"); local d = b.GetDisabledTexture and b:GetDisabledTexture(); if d then d:SetVertexColor(0.4, 0.45, 0.6, 0.6) end end
end

function S:Input(e)
  if e.__arcaneInput then return end
  e.__arcaneInput = true
  e.tcfSkinned = true   -- (the look renderer: no template border)
  for _, k in ipairs({ "Left", "Middle", "Right" }) do local t = rawget(e, k); if type(t) == "table" and t.SetAlpha then t:SetAlpha(0) end end
  local bg = CreateFrame("Frame", nil, e, BT)
  bg:SetPoint("TOPLEFT", -6, 3); bg:SetPoint("BOTTOMRIGHT", 2, -3)
  if bg.SetFrameLevel and e.GetFrameLevel then bg:SetFrameLevel(max(0, (e:GetFrameLevel() or 1) - 1)) end
  if bg.SetBackdrop then
    bg:SetBackdrop(self.bd.button); bg:SetBackdropColor(0.02, 0.03, 0.10, 0.75); bg:SetBackdropBorderColor(0.55, 0.76, 1.0, 0.6)
  end
  if e.SetFontObject then e:SetFontObject(Fo("GameFontHighlight")) end
end

function S:Slider(s)
  if s.__arcaneSlider then return end
  s.__arcaneSlider = true
  if s.SetBackdrop then
    s:SetBackdrop({ bgFile = A .. "frost", edgeFile = A .. "edge_thin", tile = true, tileSize = 64, edgeSize = 8,
      insets = { left = 2, right = 2, top = 2, bottom = 2 } })
    s:SetBackdropColor(0.35, 0.55, 1.0, 0.12); s:SetBackdropBorderColor(0.55, 0.76, 1.0, 0.6)
  end
  local th = s.GetThumbTexture and s:GetThumbTexture()
  if th then th:SetTexture(A .. "thumb"); th:SetSize(18, 18) end
end

---------------------------------------------------------------- the leftovers: a walk over a frame's tree
local function isMapped(fo)
  local name = fontName(fo)
  return name and F[name] and not name:find("^TCFArcane") and name
end
function S:Apply(root)
  if not root then return end
  local seen = {}
  local function fontRegion(r)
    if r.__arcaneFS then return end
    local fo = r.GetFontObject and r:GetFontObject()
    local name = isMapped(fo)
    if not name then r.__arcaneFS = true; return end
    local cr, cg, cb, ca = r:GetTextColor()
    local fr, fg, fb
    if fo.GetTextColor then fr, fg, fb = fo:GetTextColor() end
    r:SetFontObject(S:Font(name))
    -- a colour the page set itself stays (gold turns arcane blue)
    if fr and fg and fb and cr and cg and cb and (abs(cr - fr) > 0.02 or abs(cg - fg) > 0.02 or abs(cb - fb) > 0.02) then
      local nr, ng, nb = remapColor(cr, cg, cb)
      r:SetTextColor(nr, ng, nb, ca)
    end
    r.__arcaneFS = true
  end
  local function walk(f, depth)
    if not f or seen[f] or depth > 40 then return end
    seen[f] = true
    if not f.__arcaneWalked then
      local kind = f.GetObjectType and f:GetObjectType()
      if kind == "CheckButton" then self:Check(f)
      elseif kind == "EditBox" then self:Input(f)
      elseif kind == "Slider" then self:Slider(f)
      elseif kind == "StatusBar" then self:Bar(f)
      end
      -- a gold border (a banner, a card) reads as the look's edge
      if not f.__arcanePanel and not f.__arcaneBtn and f.GetBackdropBorderColor and f.GetBackdrop and f:GetBackdrop() then
        local r, g, b, a = f:GetBackdropBorderColor()
        if r and g and b and r > 0.85 and g > 0.55 and g < 0.92 and b < 0.45 then f:SetBackdropBorderColor(0.62, 0.84, 1.0, a or 1) end
      end
      -- a page's own gold underline under its lit button: the button's lit look says it already
      local under = rawget(f, "under")
      if f.__arcaneBtn and type(under) == "table" and under.SetAlpha then under:SetAlpha(0) end
      f.__arcaneWalked = true
    end
    if f.GetRegions then
      for _, r in ipairs({ f:GetRegions() }) do
        if r.GetObjectType and r:GetObjectType() == "FontString" then fontRegion(r) end
      end
    end
    if f.GetChildren then
      for _, c in ipairs({ f:GetChildren() }) do walk(c, depth + 1) end
    end
  end
  walk(root, 0)
end

---------------------------------------------------------------- the window
function S:WindowFrame(win)
  local P = win.parts
  local sk = {}
  win.skin = sk
  if win.SetBackdrop then win:SetBackdrop(self.bd.window); win:SetBackdropBorderColor(0.62, 0.84, 1.0, 0.95) end
  -- the nebula with its rune circle behind everything
  local bg = Tex(win, "bg", "BACKGROUND", -8); bg:SetPoint("TOPLEFT", 4, -4); bg:SetPoint("BOTTOMRIGHT", -4, 4)
  sk.bg = bg
  -- the sidebar's column: darker glass, a lit edge on its right
  local nb = Color(win, 0.01, 0.015, 0.06, 0.62, "BACKGROUND", -6)
  nb:SetPoint("TOPLEFT", 4, -4); nb:SetPoint("BOTTOMLEFT", 4, 4); nb:SetWidth(self.navW - 4)
  sk.navBg = nb
  local nl = Tex(win, "grad_v", "BACKGROUND", -5)
  nl:SetPoint("TOPRIGHT", nb, "TOPRIGHT", 0, 0); nl:SetPoint("BOTTOMRIGHT", nb, "BOTTOMRIGHT", 0, 0); nl:SetWidth(1)
  nl:SetVertexColor(0.55, 0.78, 1.0, 0.55); nl:SetTexCoord(0, 1, 1, 0)
  sk.navLine = nl
  local ng = Tex(win, "grad_h", "BACKGROUND", -5, "ADD")
  ng:SetPoint("TOPLEFT", nb, "TOPRIGHT", 0, 0); ng:SetPoint("BOTTOMLEFT", nb, "BOTTOMRIGHT", 0, 0); ng:SetWidth(26)
  ng:SetVertexColor(0.35, 0.55, 1.0, 0.10)
  sk.navGlow = ng
  -- the header's line
  local hl = HLine(win, 0.45, "BORDER")
  hl:SetPoint("TOPLEFT", win, "TOPLEFT", self.navW + 10, -44); hl:SetPoint("TOPRIGHT", win, "TOPRIGHT", -12, -44)
  sk.headLine = hl
  -- the title: the same words, the look's font and colours
  if P and P.title then
    P.title:SetFontObject(Fo("TCFArcaneLogo"))
    P.title:SetText("|cff8fc8ffTapCat|r|cffffffffForever|r")
  end
  if P and P.ver then P.ver:SetFontObject(Fo("GameFontDisableSmall")) end
  -- the TapCoins and the Treasure Bag in a glass pill
  if P and P.coins and P.bagBtn then
    local pill = CreateFrame("Frame", nil, win, BT)
    pill:SetPoint("TOPLEFT", P.bagBtn, "TOPLEFT", -7, 5); pill:SetPoint("BOTTOMRIGHT", P.coins, "BOTTOMRIGHT", 12, -6)
    if pill.SetFrameLevel then pill:SetFrameLevel(max(0, (win:GetFrameLevel() or 1))) end
    if pill.SetBackdrop then
      pill:SetBackdrop(self.bd.panel); pill:SetBackdropColor(0.35, 0.55, 1.0, 0.10); pill:SetBackdropBorderColor(0.62, 0.84, 1.0, 0.7)
    end
    sk.coinPill = pill
    P.coins:SetFontObject(Fo("GameFontHighlightLarge"))
  end
  if P and P.bagLabel then P.bagLabel:SetFontObject(Fo("GameFontNormalSmall")) end
  if P and P.close then self:Close(P.close); P.close:SetSize(26, 26) end
  -- the page's title and what it is for, over the page (the text tabs' place)
  local pt = win:CreateFontString(nil, "OVERLAY"); pt:SetFontObject(Fo("TCFArcanePageTitle")); pt:SetJustifyH("LEFT")
  local ps = win:CreateFontString(nil, "OVERLAY"); ps:SetFontObject(Fo("TCFArcanePageSub")); ps:SetJustifyH("LEFT")
  if ps.SetWordWrap then ps:SetWordWrap(false) end
  sk.pageTitle, sk.pageSub = pt, ps
  local pl = HLine(win, 0.65, "OVERLAY"); pl:SetWidth(120)
  sk.pageLine = pl
end

-- the character column: the cat on a lit stage in a clean panel
function S:LeftPane(win)
  local P = win.parts
  local left, stage = P and P.left, P and P.stage
  if not (left and stage) then return end
  stage:SetBackdropColor(0.03, 0.045, 0.13, 0.9); stage:SetBackdropBorderColor(0.62, 0.84, 1.0, 0.85)
  if stage.bg then stage.bg:SetColorTexture(0.03, 0.04, 0.12, 0.85) end
  local gl = Tex(stage, "glow", "BACKGROUND", 3, "ADD"); gl:SetSize(250, 250); gl:SetPoint("CENTER", 0, 8)
  gl:SetVertexColor(0.30, 0.48, 1.0, 0.42)
  local gl2 = Tex(stage, "glow", "BACKGROUND", 3, "ADD"); gl2:SetSize(160, 120); gl2:SetPoint("BOTTOM", 0, 6)
  gl2:SetVertexColor(0.55, 0.38, 1.0, 0.30)
  local fl = Tex(stage, "floor", "BACKGROUND", 4, "ADD"); fl:SetSize(200, 34); fl:SetPoint("BOTTOM", 0, 12)
  fl:SetVertexColor(0.50, 0.75, 1.0, 0.65)
  -- a rune circle the cat stands on, seen at a slant
  local rc = Tex(stage, "ring", "BACKGROUND", 4, "ADD"); rc:SetSize(176, 38); rc:SetPoint("BOTTOM", 0, 10)
  rc:SetVertexColor(0.55, 0.80, 1.0, 0.75)
  local rc2 = Tex(stage, "ring", "BACKGROUND", 4, "ADD"); rc2:SetSize(122, 26); rc2:SetPoint("BOTTOM", 0, 16)
  rc2:SetVertexColor(0.62, 0.50, 1.0, 0.6)
  local vg = Tex(stage, "vignette", "BACKGROUND", 5); vg:SetPoint("TOPLEFT", 3, -3); vg:SetPoint("BOTTOMRIGHT", -3, 3)
  local tl = HLine(stage, 0.9, "OVERLAY"); tl:SetPoint("TOPLEFT", 14, -3); tl:SetPoint("TOPRIGHT", -14, -3)
  -- the selection glows of the gear slots and class buttons
  for _, c in ipairs({ left:GetChildren() }) do
    if c.sel and c.sel.SetTexture then
      c.sel:SetTexture(A .. "glow"); c.sel:SetBlendMode("ADD"); c.sel:SetVertexColor(0.45, 0.78, 1.0, 0.95)
    end
  end
  if win.xpBar then self:Bar(win.xpBar, 0.50, 0.44, 1.0) end
  -- a thin divider over the stats
  if win.statLines then
    local d = HLine(left, 0.35, "ARTWORK"); d:SetPoint("BOTTOMLEFT", win.statLines, "TOPLEFT", 0, 6); d:SetWidth(292)
  end
end

-- a 3D model shown off: a glow behind it, a lit floor, a vignette and a bright edge (where: "spot", "companion")
function S:ModelBox(box, where, host)
  if box.__arcaneModel then return end
  box.__arcaneModel = true
  if where == "spot" then
    if box.SetBackdropColor then box:SetBackdropColor(0.03, 0.045, 0.13, 0.95); box:SetBackdropBorderColor(0.62, 0.84, 1.0, 0.75) end
    local g = Tex(box, "glow", "BACKGROUND", 3, "ADD"); g:SetSize(96, 80); g:SetPoint("CENTER", 0, 2); g:SetVertexColor(0.30, 0.50, 1.0, 0.5)
    local fl = Tex(box, "floor", "BACKGROUND", 4, "ADD"); fl:SetSize(70, 12); fl:SetPoint("BOTTOM", 0, 5); fl:SetVertexColor(0.5, 0.78, 1.0, 0.6)
    local tl = HLine(box, 0.9, "OVERLAY"); tl:SetPoint("TOPLEFT", 8, -3); tl:SetPoint("TOPRIGHT", -8, -3)
    if box.GetHighlightTexture then
      local h = box:GetHighlightTexture()
      if h and h.SetTexture then h:SetTexture(A .. "glow"); h:SetVertexColor(0.5, 0.78, 1.0, 0.35) end
    end
  elseif where == "companion" and host then
    local g = Tex(host, "glow", "BACKGROUND", 4, "ADD"); g:SetSize(110, 70); g:SetPoint("CENTER", box, "BOTTOM", 0, 10)
    g:SetVertexColor(0.45, 0.70, 1.0, 0.55)
    box.arcaneGlow = g
    local show, hide = box.Show, box.Hide
    box.Show = function(self, ...) g:Show(); return show(self, ...) end
    box.Hide = function(self, ...) g:Hide(); return hide(self, ...) end
    if not box:IsShown() then g:Hide() end
  end
end

-- a square icon button's selection and hover (the Professions and Leaderboard icon rows)
function S:IconButton(b)
  if b.sel and b.sel.SetTexture then b.sel:SetTexture(A .. "glow"); b.sel:SetBlendMode("ADD"); b.sel:SetVertexColor(0.45, 0.78, 1.0, 0.95) end
  local hl = Tex(b, "glow", "HIGHLIGHT", 0, "ADD")
  hl:SetPoint("TOPLEFT", -6, 6); hl:SetPoint("BOTTOMRIGHT", 6, -6); hl:SetVertexColor(0.5, 0.78, 1.0, 0.5)
  b:SetHighlightTexture(hl)
end

-- an enemy in the fight: its floor glows, its name and bar sit over a fade
function S:EnemySlot(f)
  if f.__arcane then return end
  f.__arcane = true
  local fl = Tex(f, "floor", "BACKGROUND", 0, "ADD"); fl:SetSize(120, 22); fl:SetPoint("BOTTOM", 0, 2)
  fl:SetVertexColor(0.45, 0.70, 1.0, 0.55)
  if f.top then
    local fade = Tex(f.top, "glow", "BACKGROUND", 0); fade:SetSize(170, 48); fade:SetPoint("CENTER", f.bar, "CENTER", 0, 6)
    fade:SetVertexColor(0.0, 0.01, 0.06, 0.75)
  end
  if f.bar then self:Bar(f.bar, 0.95, 0.30, 0.42) end
  if f.name then
    f.name:SetFontObject(Fo("GameFontHighlightSmall")); f.name:SetWidth(100)
    if f.name.SetWordWrap then f.name:SetWordWrap(true) end
  end
end

-- the fight panel: a vignette over the zone's picture and a lit top edge
function S:Scene(scene)
  if scene.__arcaneScene then return end
  scene.__arcaneScene = true
  local vg = Tex(scene, "vignette", "BACKGROUND", 3); vg:SetPoint("TOPLEFT", 3, -3); vg:SetPoint("BOTTOMRIGHT", -3, 3)
  local tl = HLine(scene, 1, "BORDER"); tl:SetPoint("TOPLEFT", 20, -3); tl:SetPoint("TOPRIGHT", -20, -3)
end

-- the damage numbers: the look's heavy display font with an outline, the colours moved toward arcane
local FLOAT_COLORS = {
  { 1, 0.82, 0.1, { 0.62, 0.90, 1.0 } },      -- a crit
  { 1, 1, 1, { 0.96, 0.98, 1.0 } },           -- a hit
}
function S:FloatFont(big) return Fo(big and "TCFArcaneFloatBig" or "TCFArcaneFloat") end
function S:FloatColor(r, g, b)
  for _, c in ipairs(FLOAT_COLORS) do
    if abs(r - c[1]) < 0.05 and abs(g - c[2]) < 0.05 and abs(b - c[3]) < 0.05 then return c[4][1], c[4][2], c[4][3] end
  end
  -- blue taps turn violet, reds a little pinker
  if b > 0.8 and r < 0.6 then return 0.74, 0.60, 1.0 end
  if r > 0.8 and g < 0.4 and b < 0.4 then return 1.0, 0.40, 0.52 end
  return r, g, b
end
S.floatLift = -48   -- the numbers rise over the fighters' bodies, under their names and health bars

-- a page's thin heading rule (Settings' groups): gold turns to the accent, red stays red
function S:Rule(line, red)
  if red then return end
  line:SetTexture(A .. "line_fade"); line:SetVertexColor(C.accent[1], C.accent[2], C.accent[3], 0.6)
end

---------------------------------------------------------------- the casino sign
function S:CasinoSign(sign, plate, title, bulbs)
  if plate then plate:Hide() end
  for _, b in ipairs(bulbs or {}) do b:Hide() end
  if title then title:SetFontObject(Fo("GameFontNormalLarge")); title:SetTextColor(0.90, 0.95, 1.0) end
  local g = Tex(sign, "glow", "BACKGROUND", 3, "ADD"); g:SetSize(300, 70); g:SetPoint("CENTER", 0, 6); g:SetVertexColor(0.45, 0.35, 1.0, 0.35)
  local tl = HLine(sign, 0.9, "OVERLAY"); tl:SetPoint("TOPLEFT", 30, -3); tl:SetPoint("TOPRIGHT", -30, -3)
  if title then
    local i1 = Tex(sign, "ic_casino", "ARTWORK", 2); i1:SetSize(16, 16); i1:SetPoint("RIGHT", title, "LEFT", -10, 0); i1:SetVertexColor(0.62, 0.84, 1.0, 0.95)
    local i2 = Tex(sign, "ic_casino", "ARTWORK", 2); i2:SetSize(16, 16); i2:SetPoint("LEFT", title, "RIGHT", 10, 0); i2:SetVertexColor(0.62, 0.84, 1.0, 0.95)
  end
  return true
end

---------------------------------------------------------------- the sidebar
local NAV_GROUPS = {
  { head = "CHARACTER", tabs = { "Gear", "Appearance", "Adventure" } },
  { head = "MAKE", tabs = { "Professions", "Quests", "Shop" } },
  { head = "PLAY", tabs = { "Casino", "Leaderboard" } },
}
local NAV_ICON = { Gear = "gear", Appearance = "appearance", Adventure = "adventure", Professions = "professions",
  Quests = "quests", Shop = "shop", Casino = "casino", Leaderboard = "leaderboard", Achievements = "achievements",
  Settings = "settings", Compendium = "compendium" }
local NAV_TIP = {
  Achievements = "Achievements you earned and the ones still to get.",
  Settings = "Cat, display, chat and sound options, help and info.",
  Compendium = "Every skin, cosmetic, effect and piece of gear, what you have, and how to get the rest.",
}
S.NAV_ICON = NAV_ICON
local ROW_H, ROW_W = 30, 164

local function navLook(b)
  local on, hov = b.selected, b.hover
  b.fill:SetShown(on and true or false); b.bar:SetShown(on and true or false); b.barGlow:SetShown(on and true or false)
  b.shim:SetShown(on and true or false)
  b.hov:SetShown((hov and not on) and true or false)
  if on then b.icon:SetVertexColor(1, 1, 1, 1); b.label:SetFontObject(Fo("TCFArcaneNavOn"))
  elseif hov then b.icon:SetVertexColor(0.80, 0.92, 1.0, 1); b.label:SetFontObject(Fo("TCFArcaneNavOn"))
  else b.icon:SetVertexColor(0.50, 0.68, 1.0, 0.85); b.label:SetFontObject(Fo("TCFArcaneNav")) end
  b.iconGlow:SetShown((on or hov) and true or false)
end

local function NavRow(nav, name, onClick, tip)
  local b = CreateFrame("Button", nil, nav)
  b:SetSize(ROW_W, ROW_H)
  b.hov = Color(b, 0.62, 0.78, 1.0, 0.07, "BACKGROUND", 0); b.hov:SetAllPoints(); b.hov:Hide()
  b.fill = Tex(b, "grad_h", "BACKGROUND", 1); b.fill:SetAllPoints(); b.fill:SetVertexColor(0.35, 0.56, 1.0, 0.36)
  b.bar = Color(b, 0.70, 0.88, 1.0, 1, "BORDER", 0); b.bar:SetPoint("TOPLEFT", 0, -4); b.bar:SetPoint("BOTTOMLEFT", 0, 4); b.bar:SetWidth(2)
  b.barGlow = Tex(b, "glow", "BORDER", 1, "ADD"); b.barGlow:SetSize(18, ROW_H + 10); b.barGlow:SetPoint("CENTER", b, "LEFT", 1, 0)
  b.barGlow:SetVertexColor(0.45, 0.72, 1.0, 0.8)
  b.iconGlow = Tex(b, "glow", "ARTWORK", 0, "ADD"); b.iconGlow:SetSize(34, 34); b.iconGlow:SetPoint("CENTER", b, "LEFT", 23, 0)
  b.iconGlow:SetVertexColor(0.40, 0.65, 1.0, 0.55)
  b.icon = Tex(b, "ic_" .. (NAV_ICON[name] or "gear"), "ARTWORK", 2); b.icon:SetSize(20, 20); b.icon:SetPoint("CENTER", b, "LEFT", 23, 0)
  b.label = b:CreateFontString(nil, "OVERLAY"); b.label:SetFontObject(Fo("TCFArcaneNav")); b.label:SetPoint("LEFT", 42, 0)
  b.label:SetJustifyH("LEFT"); b.label:SetText(name)
  if b.label.SetWordWrap then b.label:SetWordWrap(false) end
  b.label:SetWidth(ROW_W - 48)
  b.shim = Shimmer(b, ROW_H - 6, 0.3)
  b.name = name
  b:SetScript("OnClick", onClick)
  b:SetScript("OnEnter", function(self)
    self.hover = true; navLook(self)
    GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
    GameTooltip:AddLine(name, 1, 0.82, 0)
    if tip then GameTooltip:AddLine(tip, 1, 1, 1, true) end
    GameTooltip:Show()
  end)
  b:SetScript("OnLeave", function(self) self.hover = nil; navLook(self); GameTooltip:Hide() end)
  function b:SetSelected(on) self.selected = on and true or false; navLook(self) end
  -- pressed: the row dips a pixel
  b:SetScript("OnMouseDown", function(self) self.icon:SetPoint("CENTER", self, "LEFT", 23, -1); self.label:SetPoint("LEFT", 42, -1) end)
  b:SetScript("OnMouseUp", function(self) self.icon:SetPoint("CENTER", self, "LEFT", 23, 0); self.label:SetPoint("LEFT", 42, 0) end)
  navLook(b)
  return b
end

function S:SetupLayout(win)
  local P = win.parts
  local names = win.tabNames or {}
  local byName = {}
  for i, n in ipairs(names) do byName[n] = i end
  local icons = TCF.WIN_TAB_ICONS or {}
  local nav = CreateFrame("Frame", nil, win)
  nav:SetPoint("TOPLEFT", 0, 0); nav:SetPoint("BOTTOMLEFT", 0, 0); nav:SetWidth(self.navW)
  win.skinNav = nav
  local rows = {}
  win.navButtons = rows
  local y = -82
  local function head(txt, yy)
    local h = nav:CreateFontString(nil, "OVERLAY"); h:SetFontObject(Fo("TCFArcaneNavHead")); h:SetJustifyH("LEFT")
    h:SetPoint("TOPLEFT", 20, yy); h:SetText(txt)
    local l = HLine(nav, 0.28, "ARTWORK"); l:SetPoint("LEFT", h, "RIGHT", 8, 0); l:SetPoint("RIGHT", nav, "RIGHT", -14, 0)
    return h
  end
  for _, g in ipairs(NAV_GROUPS) do
    head(g.head, y); y = y - 16
    for _, n in ipairs(g.tabs) do
      local i = byName[n]
      if i then
        local info = icons[n]
        local b = NavRow(nav, n, function() win:ClickTab(i); TCF:PlaySound("click") end, info and info[2])
        b:SetPoint("TOPLEFT", 10, y); y = y - ROW_H
        b.tab = i
        rows[i] = b
      end
    end
    y = y - 12
  end
  -- the bottom: Achievements, the Compendium and Settings
  local yb = 14
  local bottom = { { "Settings", byName.Settings }, { "Compendium", nil }, { "Achievements", byName.Achievements } }
  for _, it in ipairs(bottom) do
    local n, i = it[1], it[2]
    local b
    if i then
      b = NavRow(nav, n, function() win:ClickTab(i); TCF:PlaySound("click") end, NAV_TIP[n])
      rows[i] = b; b.tab = i
    else
      b = NavRow(nav, n, function() TCF:ToggleCompendium(); TCF:PlaySound("click") end, NAV_TIP[n])
      win.navCompendium = b
    end
    b:SetPoint("BOTTOMLEFT", 10, yb); yb = yb + ROW_H
  end
  local dl = HLine(nav, 0.3, "ARTWORK"); dl:SetPoint("BOTTOMLEFT", 20, yb + 6); dl:SetPoint("BOTTOMRIGHT", -14, yb + 6)
  -- the rows keep the text tabs' labels (counts like Quests (2) included)
  local tabs = win.tabButtons or {}
  nav.t = 0
  local function syncLabels()
    for i, b in pairs(rows) do
      local t = tabs[i]
      local txt = t and t.GetText and t:GetText()
      if type(txt) == "string" and txt ~= "" and txt ~= b.labelText then b.labelText = txt; b.label:SetText(txt) end
    end
  end
  nav:SetScript("OnUpdate", function(_, e) nav.t = nav.t + e; if nav.t > 0.5 then nav.t = 0; syncLabels() end end)
  syncLabels()
  -- the round tab buttons of the compact window: rune icons in glowing rings
  for i, b in pairs(win.roundTabs or {}) do self:RoundTab(b, names[i]) end
  if win.compactMenuButton then
    local m = win.compactMenuButton
    if m.SetBackdropColor then m:SetBackdropColor(0.35, 0.55, 1.0, 0.12); m:SetBackdropBorderColor(0.62, 0.84, 1.0, 0.8) end
  end
  -- the compact bottom line's XP bar
  if win.compactStrip and win.compactStrip.xp then self:Bar(win.compactStrip.xp, 0.50, 0.44, 1.0) end
  -- page fade driver
  local fader = CreateFrame("Frame", nil, win)
  fader:Hide()
  fader:SetScript("OnUpdate", function(f, e)
    f.t = (f.t or 0) + e
    local a = min(1, f.t / 0.18)
    if f.page then f.page:SetAlpha(a) end
    if a >= 1 then f:Hide() end
  end)
  win.skinFader = fader
  self:Apply(win)
end

function S:RoundTab(b, name)
  if b.__arcane or not b.ring then return end
  b.__arcane = true
  b.ring:SetTexture(A .. "ring"); b.ring:SetVertexColor(0.62, 0.84, 1.0, 0.95)
  b.glow:SetTexture(A .. "glow"); b.glow:SetVertexColor(0.40, 0.65, 1.0, 0.9)
  local disc = Color(b, 0.03, 0.05, 0.14, 0.9, "BACKGROUND", 1)
  disc:SetPoint("CENTER"); disc:SetSize((b:GetWidth() or 44) * 0.86, (b:GetWidth() or 44) * 0.86)
  if b.CreateMaskTexture then
    local ok, m = pcall(b.CreateMaskTexture, b)
    if ok and m then
      pcall(m.SetTexture, m, "Interface\\CharacterFrame\\TempPortraitAlphaMask", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
      m:SetAllPoints(disc); pcall(disc.AddMaskTexture, disc, m)
    end
  end
  local key = NAV_ICON[name]
  if key then
    b.icon:SetTexture(A .. "ic_" .. key); b.icon:SetTexCoord(0, 1, 0, 1)
    b.icon:SetSize((b:GetWidth() or 44) * 0.56, (b:GetWidth() or 44) * 0.56)
    b.icon:SetVertexColor(0.70, 0.86, 1.0, 1)
  end
  if b.label then b.label:SetFontObject(Fo("GameFontHighlightSmall")) end
  local show = b.ShowGlow
  function b:ShowGlow()
    show(self)
    if self.icon and key then
      if self.selected then self.icon:SetVertexColor(1, 1, 1, 1) else self.icon:SetVertexColor(0.62, 0.80, 1.0, 0.95) end
    end
  end
end

-- a tab chosen: the sidebar row lights up, the page title changes, the page fades in
function S:OnSelectTab(win, i)
  local rows = win.navButtons
  if rows then for j, b in pairs(rows) do b:SetSelected(j == i) end end
  self:PageHeader(win)
  local fader = win.skinFader
  local pages = win.parts and win.parts.pages
  local pi = win.PageIndex and win:PageIndex() or i
  local page = pages and pages[pi]
  if fader and page and win.skinLastPage ~= page then
    win.skinLastPage = page
    page:SetAlpha(0); fader.page = page; fader.t = 0; fader:Show()
  end
  -- the page just shown gets the look's leftovers (checks, inputs, bars, fonts made after the window was built)
  if page then self:Apply(page) end
  if i == win.TAB_CASINO and TCF.casinoView then self:Apply(TCF.casinoView) end
end

local PAGE_SUB = {
  Achievements = "Achievements you earned and the ones still to get.",
  Settings = "Cat, display, chat and sound options, help and info.",
  Abilities = "Learn your cat's abilities and train their ranks.",
  Expeditions = "Send your cats away for real time. They bring back TapCoins, XP, chests and materials.",
}
function S:PageHeader(win)
  local sk = win.skin
  if not sk or not sk.pageTitle then return end
  local names = win.tabNames or {}
  local name = names[win.tab] or ""
  local sub
  local info = TCF.WIN_TAB_ICONS and TCF.WIN_TAB_ICONS[name]
  sub = PAGE_SUB[name] or (info and info[2]) or ""
  if win.subTab and names[win.subTab] then sub = PAGE_SUB[names[win.subTab]] or sub end
  sk.pageTitle:SetText(name)
  sk.pageSub:SetText(sub)
end

-- after the window's layout: the sidebar shows in the full and narrow windows, the compact one keeps its header
function S:OnLayout(win, mode, navW)
  local P = win.parts
  local sk = win.skin
  if not (P and sk) then return end
  local compact = mode == "compact"
  local nav = win.skinNav
  if nav then nav:SetShown(not compact) end
  -- the Treasure Bag's label: a little more room from the bag's glow
  if sk.bagLabel == nil and P.bagBtn then
    sk.bagLabel = false
    for _, r in ipairs({ win:GetRegions() }) do
      if r.GetText and r:GetText() == "Treasure Bag" then sk.bagLabel = r end
    end
  end
  if sk.bagLabel and P.bagBtn then sk.bagLabel:ClearAllPoints(); sk.bagLabel:SetPoint("RIGHT", P.bagBtn, "LEFT", -12, 0) end
  for _, k in ipairs({ "navBg", "navLine", "navGlow", "crest" }) do if sk[k] then sk[k]:SetShown(not compact) end end
  local pt, ps, pl = sk.pageTitle, sk.pageSub, sk.pageLine
  pt:ClearAllPoints(); ps:ClearAllPoints(); pl:ClearAllPoints()
  sk.headLine:ClearAllPoints()
  local achB = win.tabButtons and win.TAB_ACH and win.tabButtons[win.TAB_ACH]
  local setB = win.tabButtons and win.TAB_SETTINGS and win.tabButtons[win.TAB_SETTINGS]
  if compact then
    pt:Hide(); ps:Hide(); pl:Hide()
    P.title:ClearAllPoints(); P.title:SetPoint("TOPLEFT", 22, -16)
    P.ver:ClearAllPoints(); P.ver:SetPoint("LEFT", P.title, "RIGHT", 8, -1)
    sk.headLine:SetPoint("TOPLEFT", win, "TOPLEFT", 14, -36); sk.headLine:SetPoint("TOPRIGHT", win, "TOPRIGHT", -14, -36)
    if achB then achB:Show(); self:HeaderIcon(achB) end
    if setB then setB:Show(); self:HeaderIcon(setB) end
    if win.compIcon then win.compIcon:Hide() end
  else
    pt:Show(); ps:Show(); pl:Show()
    -- the logo at the sidebar's top, the version under it
    P.title:ClearAllPoints(); P.title:SetPoint("TOPLEFT", win, "TOPLEFT", 22, -22)
    P.ver:ClearAllPoints(); P.ver:SetPoint("TOPLEFT", P.title, "BOTTOMLEFT", 1, -5)
    sk.headLine:SetPoint("TOPLEFT", win, "TOPLEFT", navW + 12, -44); sk.headLine:SetPoint("TOPRIGHT", win, "TOPRIGHT", -14, -44)
    -- the header: [cat][layout] after the sidebar; Achievements, Settings and the Compendium live in the sidebar
    local pane, lay = win.paneButton, win.layoutButton
    if pane then pane:ClearAllPoints(); pane:SetPoint("TOPLEFT", win, "TOPLEFT", navW + 18, -12) end
    if win.compIcon then win.compIcon:Hide() end
    if achB then achB:Hide() end
    if setB then setB:Hide() end
    if mode == "narrow" then
      local prev = lay
      for _, e in ipairs(win.headerExtras or {}) do
        local b = e.frame
        if b and prev then b:ClearAllPoints(); b:SetPoint("LEFT", prev, "RIGHT", 6, 0); prev = b end
      end
    end
    -- the page's title over the page, where the text tabs were
    local right = P.right
    pt:SetPoint("BOTTOMLEFT", right, "TOPLEFT", 6, 26)
    ps:SetPoint("TOPLEFT", pt, "BOTTOMLEFT", 1, -5)
    ps:SetWidth(540)
    pl:SetPoint("TOPLEFT", ps, "BOTTOMLEFT", -1, -7)
    -- the Casino and the mine views cover the character column: it hides under them
    if win:IsWideView() and P.left then P.left:Hide() end
  end
  -- the TapCoins pill: the coins sit left of the bag in compact, right of it in the wide window
  local pill = sk.coinPill
  if pill and P.coins and P.bagBtn then
    pill:ClearAllPoints()
    if compact then
      pill:SetPoint("TOPLEFT", P.coins, "TOPLEFT", -12, 9); pill:SetPoint("BOTTOMRIGHT", P.bagBtn, "BOTTOMRIGHT", 7, -5)
    else
      pill:SetPoint("TOPLEFT", P.bagBtn, "TOPLEFT", -7, 5); pill:SetPoint("BOTTOMRIGHT", P.coins, "BOTTOMRIGHT", 12, -6)
    end
  end
  -- glass frames behind the header's icon buttons
  for _, b in ipairs({ win.paneButton, win.layoutButton }) do self:HeaderIcon(b) end
  for _, e in ipairs(win.headerExtras or {}) do self:HeaderIcon(e.frame) end
  self:PageHeader(win)
end

function S:HeaderIcon(b)
  if not b or b.__arcaneIcon then return end
  b.__arcaneIcon = true
  local f = CreateFrame("Frame", nil, b, BT)
  f:SetPoint("TOPLEFT", -4, 4); f:SetPoint("BOTTOMRIGHT", 4, -4)
  if f.SetFrameLevel and b.GetFrameLevel then f:SetFrameLevel(max(0, (b:GetFrameLevel() or 1) - 1)) end
  if f.SetBackdrop then
    f:SetBackdrop(self.bd.button); f:SetBackdropColor(0.35, 0.55, 1.0, 0.10); f:SetBackdropBorderColor(0.6, 0.8, 1.0, 0.6)
  end
end
