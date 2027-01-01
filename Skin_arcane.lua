-- TapCatForever: the Arcane Glass look (db.ui.skin = "arcane"). Frosted glass panels over a deep blue-violet
-- nebula with a rune circle, thin bright white-blue edges with a soft glow, arcane blue and violet accents, Inter
-- (InterDisplay SemiBold titles, Inter body text), and a sidebar of glowing rune icons in place of the text tabs.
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
  GameFontNormalLarge = { "InterDisplay-SemiBold", 16, "", C.title },
  GameFontHighlightLarge = { "Inter-Medium", 15, "", C.text },
  GameFontDisableLarge = { "Inter-Medium", 15, "", C.dim },
  GameFontNormalHuge = { "InterDisplay-SemiBold", 22, "", C.title },
  GameFontHighlightHuge = { "InterDisplay-SemiBold", 22, "", C.text },
  NumberFontNormal = { "Inter-Bold", 11, "OUTLINE", C.text },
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
  TCFArcaneLogo = { "InterDisplay-SemiBold", 20, "", { 1, 1, 1 } },
  TCFArcanePageTitle = { "InterDisplay-SemiBold", 24, "", { 0.96, 0.98, 1.0 } },
  TCFArcanePageSub = { "Inter-Regular", 10, "", C.muted },
  TCFArcaneEyebrow = { "Inter-Bold", 8, "", { 0.48, 0.70, 1.0 } },
  TCFArcaneSign = { "InterDisplay-SemiBold", 19, "", { 0.92, 0.96, 1.0 } },
  TCFArcaneStatVal = { "InterDisplay-SemiBold", 14, "", { 0.97, 0.98, 1.0 } },
  TCFArcaneStatGold = { "InterDisplay-SemiBold", 14, "", { 1.0, 0.86, 0.45 } },
  TCFArcaneStatLbl = { "Inter-Bold", 7, "", { 0.50, 0.60, 0.82 } },
  TCFArcaneInfoLbl = { "Inter-Medium", 9, "", C.muted },
  TCFArcaneInfoVal = { "Inter-SemiBold", 9, "", C.text },
  TCFArcaneBadge = { "Inter-Bold", 8, "", { 1, 1, 1 } },
  TCFArcaneHud = { "InterDisplay-SemiBold", 13, "", { 0.95, 0.97, 1.0 } },
  TCFArcaneHudSmall = { "Inter-Bold", 7.5, "", { 0.55, 0.72, 1.0 } },
  TCFArcaneFloat = { "InterDisplay-ExtraBold", 24, "OUTLINE", { 1, 1, 1 } },
  TCFArcaneFloatBig = { "InterDisplay-ExtraBold", 36, "OUTLINE", { 1, 1, 1 } },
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
  -- the page's main action: filled with light, a bright rim and a soft glow around it
  local cta = on and b.arcanePrimary and not lit
  if b.ctaFill then
    b.ctaFill:SetShown(cta and true or false); b.ctaGlow:SetShown(cta and true or false)
    if cta then b:SetBackdropColor(0.30, 0.52, 1.0, 0.30); b:SetBackdropBorderColor(0.82, 0.93, 1.0, 1) end
  end
  if b.chev then b.chev:SetVertexColor(on and 0.80 or 0.45, on and 0.92 or 0.52, 1.0, on and 1 or 0.55) end
  if b.selFill then b.selFill:SetShown(lit and true or false); b.selLine:SetShown(lit and true or false) end
  if b.selShim then b.selShim:SetShown(lit and true or false) end
  if b.arcaneSN then
    local nf = b.arcaneNF or Fo("TCFArcaneButton")
    b.arcaneSN(b, (lit or cta) and (LIT_FONT[fontName(nf)] and Fo(LIT_FONT[fontName(nf)])) or nf)
  end
end

-- the labels of the main action on a page (the one filled button): a plain match on the words
local PRIMARY = { "^Equip best$", "^Open", "^Buy$", "^Buy %d", "^New game$", "^Start", "^Train all", "^Craft all",
  "^Claim", "^Upgrade ", "^Hire", "^Deal$", "^Spin" }
local function plain(txt)
  txt = tostring(txt or "")
  return (txt:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):gsub("|T.-|t", ""):gsub("^%s+", ""):gsub("%s+$", ""))
end
local function isPrimary(txt)
  local p = plain(txt)
  for _, pat in ipairs(PRIMARY) do if p:find(pat) then return true end end
  return false
end
S.IsPrimary = isPrimary

-- a text arrow ("<", ">", "< Stage", "Stage >") becomes a drawn chevron beside the words
local function chevronText(b, txt)
  if type(txt) ~= "string" then return txt end
  local side, rest
  if txt == "<" or txt == "<<" then side, rest = "L", ""
  elseif txt == ">" or txt == ">>" then side, rest = "R", ""
  else
    local r = txt:match("^<%s+(.+)$"); if r then side, rest = "L", r end
    if not side then r = txt:match("^(.+)%s+>$"); if r then side, rest = "R", r end end
  end
  if not side then
    if b.chev then b.chev:Hide() end
    return txt
  end
  if not b.chev then b.chev = Tex(b, "chev", "OVERLAY", 3) end
  local c = b.chev
  c:ClearAllPoints(); c:Show()
  local h = min(16, (b:GetHeight() or 22) - 4)
  c:SetSize(h, h)
  if side == "L" then c:SetTexCoord(1, 0, 0, 1) else c:SetTexCoord(0, 1, 0, 1) end
  local fs = b.GetFontString and b:GetFontString()
  if rest == "" then c:SetPoint("CENTER", 0, 0)
  elseif side == "L" then
    c:SetPoint("LEFT", 8, 0)
    if fs then fs:ClearAllPoints(); fs:SetPoint("CENTER", 7, 0) end
  else
    c:SetPoint("RIGHT", -8, 0)
    if fs then fs:ClearAllPoints(); fs:SetPoint("CENTER", -7, 0) end
  end
  return rest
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
  -- the main action's fill and glow (shown by ButtonLook when the label is one of PRIMARY)
  b.ctaFill = Tex(b, "cta", "BORDER", 0)
  b.ctaFill:SetPoint("TOPLEFT", 2, -2); b.ctaFill:SetPoint("BOTTOMRIGHT", -2, 2)
  b.ctaFill:SetVertexColor(0.24, 0.46, 0.98, 0.92); b.ctaFill:Hide()
  b.ctaGlow = Tex(b, "glow", "BACKGROUND", -1, "ADD")
  b.ctaGlow:SetPoint("TOPLEFT", -14, 12); b.ctaGlow:SetPoint("BOTTOMRIGHT", 14, -12)
  b.ctaGlow:SetVertexColor(0.30, 0.55, 1.0, 0.35); b.ctaGlow:Hide()
  local st = b.SetText
  b.SetText = function(self, txt, ...)
    self.arcanePrimary = isPrimary(txt)
    local r = st(self, chevronText(self, txt), ...)
    if self.__arcaneLooked then S:ButtonLook(self) end
    return r
  end
  b.__arcaneLooked = true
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

-- WoW's plain greens read as the look's mint, its reds as a deep rose
local function barColor(r, g, b)
  if type(r) ~= "number" or type(g) ~= "number" or type(b) ~= "number" then return r, g, b end
  if g > 0.6 and r < 0.45 and b < 0.45 then return 0.30, 0.88, 0.48 end
  if r > 0.75 and g < 0.35 and b < 0.35 then return 0.93, 0.28, 0.42 end
  return r, g, b
end
S.BarColor = barColor

-- the spark at the fill's end: it follows the value
local function placeSpark(bar)
  local sp = bar.arcaneSpark
  if not sp then return end
  local lo, hi = bar:GetMinMaxValues()
  local v = bar:GetValue()
  local span = (hi or 1) - (lo or 0)
  local f = span > 0 and ((v or 0) - (lo or 0)) / span or 0
  if f <= 0.005 or f >= 0.995 then sp:Hide(); return end
  sp:ClearAllPoints(); sp:SetPoint("CENTER", bar, "LEFT", (bar:GetWidth() or 0) * f, 0); sp:Show()
end

-- a status bar in the look: the glossy fill, a dark glass trough, a thin edge, a spark at the fill's end
function S:Bar(bar, r, g, b)
  local t = bar.GetStatusBarTexture and bar:GetStatusBarTexture()
  if t and t.SetTexture then t:SetTexture(A .. "bar") end
  if not bar.__arcaneBarColor and bar.SetStatusBarColor then
    bar.__arcaneBarColor = true
    local sc = bar.SetStatusBarColor
    bar.SetStatusBarColor = function(self, cr, cg, cb, ca)
      cr, cg, cb = barColor(cr, cg, cb)
      if self.arcaneSpark then self.arcaneSpark:SetVertexColor(min(1, cr + 0.45), min(1, cg + 0.45), min(1, cb + 0.45), 0.9) end
      return sc(self, cr, cg, cb, ca)
    end
    if bar.GetStatusBarColor then
      local gr, gg, gb = bar:GetStatusBarColor()
      if gr and gg and gb then bar:SetStatusBarColor(gr, gg, gb) end
    end
  end
  if r then bar:SetStatusBarColor(r, g, b) end
  if not bar.arcaneSpark and bar.SetValue and bar.GetMinMaxValues then
    local h = bar:GetHeight() or 10
    local sp = Tex(bar, "spark", "ARTWORK", 7, "ADD"); sp:SetSize(10, h + 10); sp:Hide()
    bar.arcaneSpark = sp
    local sv, smm = bar.SetValue, bar.SetMinMaxValues
    bar.SetValue = function(self, ...) local x = sv(self, ...); placeSpark(self); return x end
    if smm then bar.SetMinMaxValues = function(self, ...) local x = smm(self, ...); placeSpark(self); return x end end
    local gr, gg, gb = bar:GetStatusBarColor()
    if gr then sp:SetVertexColor(min(1, gr + 0.45), min(1, gg + 0.45), min(1, gb + 0.45), 0.9) end
    placeSpark(bar)
  end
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
  local pe = win:CreateFontString(nil, "OVERLAY"); pe:SetFontObject(Fo("TCFArcaneEyebrow")); pe:SetJustifyH("LEFT")
  sk.pageTitle, sk.pageSub, sk.pageEyebrow = pt, ps, pe
  -- a small diamond before the eyebrow
  local pd = Tex(win, "glow", "OVERLAY", 1, "ADD"); pd:SetSize(14, 14); pd:SetVertexColor(0.45, 0.70, 1.0, 0.9)
  sk.pageDot = pd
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
  -- the stats as tiles: six key numbers with icons, then the account's totals in two columns
  if win.statLines then self:StatTiles(win, left, win.statLines) end
end

local TILES = {
  { "power", "POWER", "st_power" }, { "dps", "DPS", "st_dps" }, { "hp", "HEALTH", "st_health" },
  { "armor", "ARMOR", "st_armor" }, { "crit", "CRIT", "st_crit" }, { "ilvl", "ITEM LEVEL", "st_ilvl" },
}
function S:StatTiles(win, left, statLines)
  local W, TW, TH, G = 292, 94, 32, 5
  local box = CreateFrame("Frame", nil, left)
  box:SetPoint("TOPLEFT", statLines, "TOPLEFT", 0, 0); box:SetSize(W, 130)
  local tiles = {}
  for i, d in ipairs(TILES) do
    local col, row = (i - 1) % 3, floor((i - 1) / 3)
    local t = CreateFrame("Frame", nil, box, BT)
    t:SetSize(TW, TH); t:SetPoint("TOPLEFT", col * (TW + G), -row * (TH + G))
    if t.SetBackdrop then
      t:SetBackdrop(self.bd.button); t:SetBackdropColor(0.40, 0.58, 1.0, 0.07); t:SetBackdropBorderColor(0.55, 0.76, 1.0, 0.38)
    end
    local sh = Tex(t, "grad_v", "BACKGROUND", 2); sh:SetPoint("TOPLEFT", 2, -2); sh:SetPoint("TOPRIGHT", -2, -2); sh:SetHeight(14)
    sh:SetVertexColor(0.6, 0.8, 1.0, 0.08)
    local ig = Tex(t, "glow", "ARTWORK", 0, "ADD"); ig:SetSize(26, 26); ig:SetPoint("CENTER", t, "LEFT", 14, 0)
    ig:SetVertexColor(0.35, 0.55, 1.0, 0.35)
    local ic = Tex(t, "ic_" .. d[3], "ARTWORK", 1); ic:SetSize(15, 15); ic:SetPoint("CENTER", t, "LEFT", 14, 0)
    if d[1] == "power" then ic:SetVertexColor(1.0, 0.84, 0.45, 1) else ic:SetVertexColor(0.62, 0.82, 1.0, 1) end
    local lb = t:CreateFontString(nil, "OVERLAY"); lb:SetFontObject(Fo("TCFArcaneStatLbl")); lb:SetJustifyH("LEFT")
    lb:SetPoint("TOPLEFT", 27, -5); lb:SetText(d[2])
    local v = t:CreateFontString(nil, "OVERLAY"); v:SetFontObject(Fo(d[1] == "power" and "TCFArcaneStatGold" or "TCFArcaneStatVal"))
    v:SetJustifyH("LEFT"); v:SetPoint("BOTTOMLEFT", 27, 4)
    t.value = v
    tiles[d[1]] = t
  end
  -- the totals: label on the left, number on the right, a faint rule under each row
  local info = {}
  local IW, IH, top = (W - 12) / 2, 16, -(2 * TH + G + 9)
  for i = 1, 6 do
    local col, row = (i - 1) % 2, floor((i - 1) / 2)
    local x, y = col * (IW + 12), top - row * IH
    local l = box:CreateFontString(nil, "OVERLAY"); l:SetFontObject(Fo("TCFArcaneInfoLbl")); l:SetJustifyH("LEFT")
    l:SetPoint("TOPLEFT", x, y - 3)
    local v = box:CreateFontString(nil, "OVERLAY"); v:SetFontObject(Fo("TCFArcaneInfoVal")); v:SetJustifyH("RIGHT")
    v:SetPoint("TOPRIGHT", box, "TOPLEFT", x + IW, y - 3)
    local r = Tex(box, "line_fade", "ARTWORK", 1); r:SetHeight(1); r:SetWidth(IW)
    r:SetPoint("TOPLEFT", x, y - IH + 1); r:SetVertexColor(C.accent[1], C.accent[2], C.accent[3], 0.16)
    info[i] = { l = l, v = v, r = r }
  end
  win.skinStats = { box = box, tiles = tiles, info = info }
  statLines:SetAlpha(0)
  -- the page still writes its stat lines: each write fills the tiles from the same numbers
  local st = statLines.SetText
  statLines.SetText = function(fs, ...)
    local r = st(fs, ...)
    S:FillStats(win)
    return r
  end
end

function S:FillStats(win)
  local k = win.skinStats
  if not k then return end
  local db = TCF.db
  local okS, cs = pcall(TCF.CombatStats, TCF)
  if not okS or type(cs) ~= "table" then return end
  local Cm = function(v) return TCF.Commas(floor(tonumber(v) or 0)) end
  k.tiles.power.value:SetText(Cm(cs.power)); k.tiles.dps.value:SetText(Cm(cs.dps)); k.tiles.hp.value:SetText(Cm(cs.hp))
  k.tiles.armor.value:SetText(Cm(cs.armor)); k.tiles.crit.value:SetText(string.format("%.1f%%", cs.crit or 0))
  k.tiles.ilvl.value:SetText(Cm(cs.ilvl))
  local nGear = 0
  for _ in pairs(TCF:Bag()) do nGear = nGear + 1 end
  local n, total = TCF:CountOwned()
  local rows = {
    { "Gear owned", Cm(nGear) }, { "Cosmetics", Cm(n) .. " / " .. Cm(total) },
    { "Lifetime taps", TCF.Commas(db.taps or 0) }, { "TapCoins earned", TCF.Commas(db.coinsEarned or 0) },
    { "Daily streak", Cm(db.daily and db.daily.streak) }, { "Best streak", Cm(db.daily and db.daily.best) },
  }
  for i, it in ipairs(rows) do k.info[i].l:SetText(it[1]); k.info[i].v:SetText(it[2]) end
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

-- the fight's HUD: the stage counter with its segments over the fight, an "Auto battle" chip, a glass tray under the
-- ability icons, a strip behind the stats and a soft panel behind the fight log
function S:AdventurePage(page, p)
  if page.__arcaneHud or not (p and p.scene) then return end
  page.__arcaneHud = true
  local scene = p.scene
  local hud = CreateFrame("Frame", nil, scene)
  hud:SetAllPoints(scene)
  if hud.SetFrameLevel and scene.GetFrameLevel then hud:SetFrameLevel((scene:GetFrameLevel() or 1) + 20) end
  page.arcaneHud = hud
  -- the stage counter: a dark glass plate at the top middle
  local plate = CreateFrame("Frame", nil, hud, BT)
  plate:SetSize(196, 36); plate:SetPoint("TOPRIGHT", -8, -6)
  if plate.SetBackdrop then
    plate:SetBackdrop(self.bd.button); plate:SetBackdropColor(0.02, 0.03, 0.10, 0.72); plate:SetBackdropBorderColor(0.62, 0.84, 1.0, 0.55)
  end
  local lbl = plate:CreateFontString(nil, "OVERLAY"); lbl:SetFontObject(Fo("TCFArcaneHudSmall")); lbl:SetPoint("TOPLEFT", 10, -6)
  lbl:SetText("STAGE")
  local num = plate:CreateFontString(nil, "OVERLAY"); num:SetFontObject(Fo("TCFArcaneHud")); num:SetPoint("LEFT", lbl, "RIGHT", 5, -1)
  local kind = plate:CreateFontString(nil, "OVERLAY"); kind:SetFontObject(Fo("TCFArcaneHudSmall")); kind:SetJustifyH("RIGHT")
  kind:SetPoint("TOPRIGHT", -10, -6)
  hud.plate, hud.num, hud.kind, hud.pips = plate, num, kind, {}
  -- the Auto battle chip, top right
  local chip = CreateFrame("Frame", nil, hud, BT)
  chip:SetSize(92, 20); chip:SetPoint("TOPRIGHT", plate, "BOTTOMRIGHT", 0, -4)
  if chip.SetBackdrop then
    chip:SetBackdrop(self.bd.button); chip:SetBackdropColor(0.02, 0.03, 0.10, 0.72); chip:SetBackdropBorderColor(0.62, 0.84, 1.0, 0.5)
  end
  local dotG = Tex(chip, "glow", "ARTWORK", 0, "ADD"); dotG:SetSize(16, 16); dotG:SetPoint("CENTER", chip, "LEFT", 12, 0)
  dotG:SetVertexColor(0.30, 1.0, 0.62, 0.9)
  local dot = Color(chip, 0.55, 1.0, 0.75, 1, "ARTWORK", 1); dot:SetSize(4, 4); dot:SetPoint("CENTER", chip, "LEFT", 12, 0)
  local ct = chip:CreateFontString(nil, "OVERLAY"); ct:SetFontObject(Fo("TCFArcaneHudSmall")); ct:SetPoint("LEFT", 21, 0)
  ct:SetText("AUTO BATTLE"); ct:SetTextColor(0.80, 0.92, 1.0)
  hud.chip, hud.dot, hud.dotG = chip, dot, dotG
  -- the skill tray: a glass bar under the icons, and a thin frame on each icon
  if p.abar then
    local tray = CreateFrame("Frame", nil, page, BT)
    tray:SetPoint("CENTER", p.abar, "CENTER", 0, 0); tray:SetSize(200, 37)
    if tray.SetFrameLevel and p.abar.GetFrameLevel then tray:SetFrameLevel(max(0, (p.abar:GetFrameLevel() or 1) - 1)) end
    if tray.SetBackdrop then
      tray:SetBackdrop(self.bd.panel); tray:SetBackdropColor(0.02, 0.03, 0.10, 0.80); tray:SetBackdropBorderColor(0.62, 0.84, 1.0, 0.7)
    end
    local tl = HLine(tray, 0.9, "OVERLAY"); tl:SetPoint("TOPLEFT", 14, -3); tl:SetPoint("TOPRIGHT", -14, -3)
    hud.tray = tray
    p.abar:SetHeight(32)
  end
  hud.abar, hud.abtns = p.abar, p.abtns or {}
  -- the stats: labels quiet, numbers bright, on a strip of glass
  if p.stats then
    p.stats:SetTextColor(C.muted[1], C.muted[2], C.muted[3])
    local strip = CreateFrame("Frame", nil, page, BT)
    strip:SetPoint("TOPLEFT", p.stats, "TOPLEFT", -8, 6); strip:SetPoint("BOTTOMRIGHT", p.stats, "BOTTOMRIGHT", 8, -6)
    if strip.SetFrameLevel and page.GetFrameLevel then strip:SetFrameLevel(max(0, (page:GetFrameLevel() or 1))) end
    if strip.SetBackdrop then
      strip:SetBackdrop(self.bd.button); strip:SetBackdropColor(0.40, 0.58, 1.0, 0.06); strip:SetBackdropBorderColor(0.55, 0.76, 1.0, 0.30)
    end
  end
  -- the fight log on a soft panel with a small heading
  if p.log then
    local lp = CreateFrame("Frame", nil, page, BT)
    lp:SetPoint("TOPLEFT", p.log, "TOPLEFT", -8, 8); lp:SetPoint("BOTTOMRIGHT", p.log, "BOTTOMRIGHT", 8, -4)
    if lp.SetFrameLevel and page.GetFrameLevel then lp:SetFrameLevel(max(0, (page:GetFrameLevel() or 1))) end
    if lp.SetBackdrop then
      lp:SetBackdrop(self.bd.button); lp:SetBackdropColor(0.02, 0.03, 0.10, 0.35); lp:SetBackdropBorderColor(0.55, 0.76, 1.0, 0.22)
    end
    local h = lp:CreateFontString(nil, "OVERLAY"); h:SetFontObject(Fo("TCFArcaneHudSmall")); h:SetPoint("TOPRIGHT", -10, -6)
    h:SetText("FIGHT LOG"); h:SetAlpha(0.8)
  end
  hud.t = 0
  hud:SetScript("OnUpdate", function(f, e)
    f.t = f.t + e
    f.dotG:SetAlpha(0.55 + 0.45 * math.sin(f.t * 4))
    f.acc = (f.acc or 0) + e
    if f.acc > 0.5 then f.acc = 0; S:AdventureRefresh(page) end
  end)
  self:AdventureRefresh(page)
end

function S:AdventureRefresh(page)
  local hud = page and page.arcaneHud
  if not hud then return end
  local cd = TCF:CD()
  local adv = cd and cd.adv
  if not adv then return end
  local n = TCF:AdvStages(adv.tier) or 1
  local stage = adv.stage or 1
  hud.num:SetText(string.format("%d / %d", stage, n))
  local boss = stage % 2 == 0
  hud.kind:SetText(boss and "BOSS" or "TRASH PACK")
  if boss then hud.kind:SetTextColor(1.0, 0.62, 0.35) else hud.kind:SetTextColor(0.55, 0.72, 1.0) end
  -- the segments: one per stage, taller on a boss, lit up to this one
  local PW, PG = 11, 3
  local total = n * PW + (n - 1) * PG
  hud.plate:SetWidth(max(196, total + 24))
  for i = 1, max(n, #hud.pips) do
    local pp = hud.pips[i]
    if i <= n then
      if not pp then pp = Color(hud.plate, 1, 1, 1, 1, "ARTWORK", 2); hud.pips[i] = pp end
      local isBoss = i % 2 == 0
      pp:ClearAllPoints(); pp:SetSize(PW, isBoss and 5 or 3)
      pp:SetPoint("BOTTOMLEFT", hud.plate, "BOTTOM", -total / 2 + (i - 1) * (PW + PG), 6)
      if i < stage then pp:SetColorTexture(0.42, 0.68, 1.0, 0.95)
      elseif i == stage then pp:SetColorTexture(1, 1, 1, 1)
      else pp:SetColorTexture(0.42, 0.52, 0.78, 0.35) end
      pp:Show()
    elseif pp then pp:Hide() end
  end
  if not hud.cur then
    hud.cur = Tex(hud.plate, "glow", "ARTWORK", 1, "ADD"); hud.cur:SetSize(26, 16); hud.cur:SetVertexColor(0.55, 0.80, 1.0, 0.9)
  end
  local cp = hud.pips[stage]
  if cp then hud.cur:ClearAllPoints(); hud.cur:SetPoint("CENTER", cp, "CENTER", 0, 0); hud.cur:Show() else hud.cur:Hide() end
  hud.chip:SetShown(adv.active and true or false)
  -- the threat line in the top-left corner: the same glass as the stage counter
  local th = page.advThreat
  if th and not th.__arcane then
    th.__arcane = true
    for _, r in ipairs({ th:GetRegions() }) do
      if r.GetObjectType and r:GetObjectType() == "Texture" and r.GetDrawLayer and r:GetDrawLayer() == "BACKGROUND" then r:SetAlpha(0) end
    end
    local g = CreateFrame("Frame", nil, th, BT)
    g:SetPoint("TOPLEFT", -2, 3); g:SetPoint("BOTTOMRIGHT", 2, -3)
    if g.SetFrameLevel and th.GetFrameLevel then g:SetFrameLevel(max(0, (th:GetFrameLevel() or 1) - 1)) end
    if g.SetBackdrop then
      g:SetBackdrop(self.bd.button); g:SetBackdropColor(0.02, 0.03, 0.10, 0.72); g:SetBackdropBorderColor(0.62, 0.84, 1.0, 0.5)
    end
    if th.text then th.text:SetTextColor(0.86, 0.93, 1.0) end
  end
  if th and not th.__arcaneW then
    th.__arcaneW = true
    local sw = th.SetWidth
    th.SetWidth = function(self, w)
      local t = self.text
      local tw = t and t.GetStringWidth and t:GetStringWidth()
      if tw and tw > 0 then w = min(w, (w - 190) + tw + 12) end
      return sw(self, w)
    end
    if th.text and th.text.GetStringWidth then th:SetWidth(th:GetWidth()) end
  end
  -- the tray fits the icons shown
  if hud.tray and hud.abar then
    local cnt = hud.abar.count or 0
    hud.tray:SetShown(cnt > 0)
    hud.tray:SetWidth(cnt * 34 + 14)
    for _, b in ipairs(hud.abtns) do
      if not b.arcaneFrame then
        local f = CreateFrame("Frame", nil, b, BT)
        f:SetPoint("TOPLEFT", -2, 2); f:SetPoint("BOTTOMRIGHT", 2, -2)
        if f.SetFrameLevel and b.GetFrameLevel then f:SetFrameLevel((b:GetFrameLevel() or 1) + 2) end
        if f.SetBackdrop then
          f:SetBackdrop({ edgeFile = A .. "edge_thin", edgeSize = 8, insets = { left = 2, right = 2, top = 2, bottom = 2 } })
          f:SetBackdropBorderColor(0.62, 0.84, 1.0, 0.7)
        end
        b.arcaneFrame = f
      end
    end
  end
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

-- a Daily Wares card: its quality band is a thin lit line that fades at the ends, in the quality's colour
function S:ShopCard(c)
  local band = c and c.band
  if not band or band.__arcane then return end
  band.__arcane = true
  band:SetTexture(A .. "line_fade"); band:SetHeight(2)
  band:ClearAllPoints(); band:SetPoint("TOPLEFT", 14, -3); band:SetPoint("TOPRIGHT", -14, -3)
  band.SetColorTexture = function(self, r, g, b, a)
    self:SetTexture(A .. "line_fade"); self:SetVertexColor(r, g, b, (a or 1) * 0.9)
  end
  band:SetVertexColor(1, 1, 1, 0.9)
end

---------------------------------------------------------------- the casino sign
function S:CasinoSign(sign, plate, title, bulbs)
  if plate then plate:Hide() end
  for _, b in ipairs(bulbs or {}) do b:Hide() end
  if title then title:SetFontObject(Fo("TCFArcaneSign")); title:SetTextColor(0.92, 0.96, 1.0) end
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
  -- a count (quests ready, abilities to train) as a lit capsule on the right
  b.badge = Tex(b, "pill", "ARTWORK", 3); b.badge:SetHeight(15); b.badge:SetPoint("RIGHT", -8, 0)
  b.badge:SetVertexColor(0.30, 0.56, 1.0, 0.95); b.badge:Hide()
  b.badgeText = b:CreateFontString(nil, "OVERLAY"); b.badgeText:SetFontObject(Fo("TCFArcaneBadge"))
  b.badgeText:SetPoint("CENTER", b.badge, "CENTER", 0, 0); b.badgeText:Hide()
  function b:SetBadge(n)
    if n and n ~= "" then
      self.badgeText:SetText(n); self.badgeText:Show()
      self.badge:SetWidth(max(20, (self.badgeText:GetStringWidth() or 8) + 12)); self.badge:Show()
    else self.badge:Hide(); self.badgeText:Hide() end
  end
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
  local y = -92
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
  -- the cat's card over them: its class, level and XP (a click opens Gear)
  self:NavCard(win, nav, yb + 16, byName.Gear)
  -- the rows keep the text tabs' labels (counts like Quests (2) included)
  local tabs = win.tabButtons or {}
  nav.t = 0
  local function syncLabels()
    for i, b in pairs(rows) do
      local t = tabs[i]
      local txt = t and t.GetText and t:GetText()
      if type(txt) == "string" and txt ~= "" and txt ~= b.labelText then
        b.labelText = txt
        local p = plain(txt)
        local nm, cnt = p:match("^(.-)%s*%((%d+)%)$")
        b.label:SetText(nm or p); b:SetBadge(cnt)
      end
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

function S:NavCard(win, nav, y, gearTab)
  local card = CreateFrame("Button", nil, nav, BT)
  card:SetSize(ROW_W, 50); card:SetPoint("BOTTOMLEFT", 10, y)
  if card.SetBackdrop then
    card:SetBackdrop(self.bd.button); card:SetBackdropColor(0.40, 0.58, 1.0, 0.07); card:SetBackdropBorderColor(0.55, 0.76, 1.0, 0.40)
  end
  local hl = Tex(card, "grad_v", "HIGHLIGHT", 0, "ADD"); hl:SetPoint("TOPLEFT", 2, -2); hl:SetPoint("BOTTOMRIGHT", -2, 2)
  hl:SetTexCoord(0, 1, 1, 0); hl:SetVertexColor(0.45, 0.72, 1.0, 0.22)
  local g = Tex(card, "glow", "ARTWORK", 0, "ADD"); g:SetSize(44, 44); g:SetPoint("CENTER", card, "LEFT", 23, 0)
  g:SetVertexColor(0.35, 0.55, 1.0, 0.45)
  local ic = card:CreateTexture(nil, "ARTWORK", nil, 1); ic:SetSize(28, 28); ic:SetPoint("CENTER", card, "LEFT", 23, 0)
  local rg = Tex(card, "ring", "ARTWORK", 2); rg:SetSize(36, 36); rg:SetPoint("CENTER", ic, "CENTER", 0, 0)
  rg:SetVertexColor(0.62, 0.84, 1.0, 0.9)
  local nm = card:CreateFontString(nil, "OVERLAY"); nm:SetFontObject(Fo("TCFArcaneNavOn")); nm:SetJustifyH("LEFT")
  nm:SetPoint("TOPLEFT", 46, -9)
  local lv = card:CreateFontString(nil, "OVERLAY"); lv:SetFontObject(Fo("TCFArcaneInfoLbl")); lv:SetJustifyH("RIGHT")
  lv:SetPoint("TOPRIGHT", -9, -11)
  local xp = CreateFrame("StatusBar", nil, card)
  xp:SetSize(ROW_W - 56, 4); xp:SetPoint("BOTTOMLEFT", 46, 11)
  xp:SetStatusBarTexture(A .. "bar"); xp:SetStatusBarColor(0.50, 0.44, 1.0); xp:SetMinMaxValues(0, 1); xp:SetValue(0)
  self:Bar(xp, 0.50, 0.44, 1.0)
  card:SetScript("OnClick", function() if gearTab then win:ClickTab(gearTab); TCF:PlaySound("click") end end)
  card.t = 1
  card:SetScript("OnUpdate", function(f, e)
    f.t = f.t + e
    if f.t < 1 then return end
    f.t = 0
    local db = TCF.db
    local cl = db and TCF.CLASS_BY_KEY and TCF.CLASS_BY_KEY[db.class]
    if not cl then return end
    if f.cls ~= cl.key then f.cls = cl.key; TCF.SetClassIcon(ic, cl.key) end
    nm:SetText(cl.name); nm:SetTextColor(cl.color[1], cl.color[2], cl.color[3])
    local cd = TCF:CD()
    lv:SetText("Level " .. (cd.level or 1))
    local need = TCF.XPForLevel(cd.level or 1) or 1
    if TCF:IsMaxLevel() then xp:SetMinMaxValues(0, 1); xp:SetValue(1)
    else xp:SetMinMaxValues(0, max(1, need)); xp:SetValue(cd.xp or 0) end
  end)
  win.skinNavCard = card
  return card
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
  -- the Settings panel's own "Settings" title: the page's title over it says it already
  if i == win.TAB_SETTINGS and page and not win.skinSettingsTitle then
    local function find(f, d)
      if d > 3 or win.skinSettingsTitle then return end
      for _, r in ipairs({ f:GetRegions() }) do
        if r.GetObjectType and r:GetObjectType() == "FontString" and r:GetText() == "Settings" then win.skinSettingsTitle = r; return end
      end
      for _, c in ipairs({ f:GetChildren() }) do find(c, d + 1) end
    end
    find(page, 0)
    if win.skinSettingsTitle then win.skinSettingsTitle:SetAlpha(0) end
  end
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
  if sk.pageEyebrow then
    local grp = (name == "Settings" and "OPTIONS") or (name == "Achievements" and "PROGRESS") or "TAPCATFOREVER"
    for _, g in ipairs(NAV_GROUPS) do for _, n in ipairs(g.tabs) do if n == name then grp = g.head end end end
    sk.pageEyebrow:SetText(grp)
  end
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
    pt:Hide(); ps:Hide(); pl:Hide(); sk.pageEyebrow:Hide(); sk.pageDot:Hide()
    P.title:ClearAllPoints(); P.title:SetPoint("TOPLEFT", 22, -16)
    P.ver:ClearAllPoints(); P.ver:SetPoint("LEFT", P.title, "RIGHT", 8, -1)
    sk.headLine:SetPoint("TOPLEFT", win, "TOPLEFT", 14, -36); sk.headLine:SetPoint("TOPRIGHT", win, "TOPRIGHT", -14, -36)
    if achB then achB:Show(); self:HeaderIcon(achB) end
    if setB then setB:Show(); self:HeaderIcon(setB) end
    if win.compIcon then win.compIcon:Hide() end
  else
    pt:Show(); ps:Show(); pl:Show(); sk.pageEyebrow:Show(); sk.pageDot:Show()
    -- the logo at the sidebar's top, the version under it
    P.title:ClearAllPoints(); P.title:SetPoint("TOPLEFT", win, "TOPLEFT", 22, -22)
    P.ver:ClearAllPoints(); P.ver:SetPoint("TOPLEFT", P.title, "BOTTOMLEFT", 1, -5)
    sk.headLine:SetPoint("TOPLEFT", win, "TOPLEFT", navW + 12, -44); sk.headLine:SetPoint("TOPRIGHT", win, "TOPRIGHT", -14, -44)
    -- the header: [cat][layout] after the sidebar; Achievements, Settings and the Compendium live in the sidebar
    -- the window's own controls (the character column, the compact window) sit in the sidebar by the version
    local pane, lay = win.paneButton, win.layoutButton
    if lay then lay:ClearAllPoints(); lay:SetPoint("TOPRIGHT", win, "TOPLEFT", navW - 20, -50) end
    if pane and lay then pane:ClearAllPoints(); pane:SetPoint("RIGHT", lay, "LEFT", -10, 0) end
    if win.compIcon then win.compIcon:Hide() end
    if achB then achB:Hide() end
    if setB then setB:Hide() end
    -- buttons other parts added (the Faire tickets) stay in the HUD on the right
    for _, e in ipairs(win.headerExtras or {}) do
      local b = e.frame
      if b and e.placeFull then
        b:ClearAllPoints()
        -- (the narrow window hides the Treasure Bag's label: then beside the bag itself)
        if sk.bagLabel and not sk.bagLabel:IsShown() and P.bagBtn then b:SetPoint("RIGHT", P.bagBtn, "LEFT", -18, 0)
        else e.placeFull(b) end
      end
    end
    -- the page's title over the page, where the text tabs were
    local right = P.right
    pt:SetPoint("BOTTOMLEFT", right, "TOPLEFT", 6, 26)
    ps:SetPoint("TOPLEFT", pt, "BOTTOMLEFT", 1, -5)
    ps:SetWidth(540)
    pl:SetPoint("TOPLEFT", ps, "BOTTOMLEFT", -1, -7)
    sk.pageEyebrow:ClearAllPoints(); sk.pageEyebrow:SetPoint("BOTTOMLEFT", pt, "TOPLEFT", 12, 3)
    sk.pageDot:ClearAllPoints(); sk.pageDot:SetPoint("CENTER", sk.pageEyebrow, "LEFT", -7, 0)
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
  -- glass frames behind the header's icon buttons, the look's own rune icons in them
  for _, b in ipairs({ win.paneButton, win.layoutButton }) do self:HeaderIcon(b) end
  local pane, lay = win.paneButton, win.layoutButton
  if pane and pane.icon then
    pane.icon:SetTexture(A .. "ic_character"); pane.icon:SetTexCoord(0, 1, 0, 1)
    pane.icon:ClearAllPoints(); pane.icon:SetPoint("TOPLEFT", 2, -2); pane.icon:SetPoint("BOTTOMRIGHT", -2, 2)
    local off = not compact and win:IsWideView()
    pane.icon:SetVertexColor(off and 0.40 or 0.72, off and 0.46 or 0.86, 1.0, off and 0.6 or 1)
    if pane.arrow then pane.arrow:Hide() end
  end
  if lay and lay.icon then
    lay.icon:SetTexture(A .. (compact and "ic_wide" or "ic_compact")); lay.icon:SetTexCoord(0, 1, 0, 1)
    lay.icon:ClearAllPoints(); lay.icon:SetPoint("TOPLEFT", 2, -2); lay.icon:SetPoint("BOTTOMRIGHT", -2, 2)
    lay.icon:SetVertexColor(0.72, 0.86, 1.0, 1)
  end
  if compact then
    self:RuneIcon(achB, "achievements"); self:RuneIcon(setB, "settings")
  end
  -- the things that ask for a look (a chest waiting, tickets to spend) glow in the look's blue
  if P.bagBtn and P.bagBtn.glow then P.bagBtn.glow:SetVertexColor(0.45, 0.70, 1.0) end
  local fb = win.faireButton
  if fb and fb.glow then fb.glow:SetVertexColor(0.45, 0.70, 1.0); fb.glow:SetSize(50, 50) end
  -- the wide window's HUD: tickets, the Treasure Bag and the TapCoins in one glass bar with dividers
  if pill and not compact and fb and fb:IsShown() then
    pill:ClearAllPoints()
    pill:SetPoint("TOPLEFT", fb, "TOPLEFT", -9, 6); pill:SetPoint("BOTTOMRIGHT", P.coins, "BOTTOMRIGHT", 14, -8)
  end
  if pill and not sk.hudDiv then
    sk.hudDiv = {}
    for i = 1, 2 do
      local d = Tex(pill, "grad_v", "ARTWORK", 1); d:SetWidth(1); d:SetHeight(24)
      d:SetVertexColor(0.62, 0.84, 1.0, 0.35)
      sk.hudDiv[i] = d
    end
  end
  if sk.hudDiv then
    local show = not compact and fb and fb:IsShown() and true or false
    for _, d in ipairs(sk.hudDiv) do d:ClearAllPoints(); d:SetShown(show) end
    if show then
      sk.hudDiv[1]:SetPoint("CENTER", fb, "RIGHT", 9, 0)
      sk.hudDiv[2]:SetPoint("CENTER", P.bagBtn, "RIGHT", 9, 0)
    end
  end
  for _, e in ipairs(win.headerExtras or {}) do
    if e.frame ~= fb then self:HeaderIcon(e.frame) end
  end
  if fb and compact then self:HeaderIcon(fb) end
  self:PageHeader(win)
end

-- an icon button of the header drawn as the look's rune icon (the compact header's Achievements and Settings)
function S:RuneIcon(b, key)
  if not b or b.__arcaneRune then return end
  b.__arcaneRune = true
  for _, r in ipairs({ b:GetRegions() }) do
    if r.GetObjectType and r:GetObjectType() == "Texture" and r.GetDrawLayer and r:GetDrawLayer() == "ARTWORK" then
      r:SetTexture(A .. "ic_" .. key); r:SetTexCoord(0, 1, 0, 1); r:SetVertexColor(0.72, 0.86, 1.0, 1)
      r:ClearAllPoints(); r:SetPoint("TOPLEFT", 2, -2); r:SetPoint("BOTTOMRIGHT", -2, 2)
      break
    end
  end
  if b.sel and b.sel.SetTexture then b.sel:SetTexture(A .. "glow"); b.sel:SetVertexColor(0.45, 0.78, 1.0, 0.8) end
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
