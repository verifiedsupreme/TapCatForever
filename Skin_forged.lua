-- TapCatForever: the "Forged" window skin (a look test; /tcf skin forged, or Settings). A dark launcher look: charcoal and
-- gunmetal panels with a faint brushed-metal grain, thin bronze-gold hairlines with small angled corner brackets, a left
-- sidebar with icons and section headers, bold letter-spaced titles in Inter, dark buttons with a gold edge. Only the look
-- changes: every page, button and number is the same one the classic window has (Skin.lua has the hooks' contract).
-- Art: Art/skin/forged/ (tools/make_skin_forged_art.py). Fonts: Fonts/Inter*.otf (SIL Open Font License, Fonts/OFL.txt).
local ADDON, TCF = ...

local F = { key = "forged", name = "Forged", nav = "sidebar", navW = 168 }
local A = "Interface\\AddOns\\TapCatForever\\Art\\skin\\forged\\"
local FONT = "Interface\\AddOns\\TapCatForever\\Fonts\\"
local floor, max, min, abs = math.floor, math.max, math.min, math.abs
F.A = A

local C = {
  win = { 0.050, 0.053, 0.060 }, side = { 0.034, 0.036, 0.041 }, head = { 0.064, 0.067, 0.076 },
  panel = { 0.078, 0.082, 0.092 }, card = { 0.105, 0.110, 0.123 }, cardHi = { 0.135, 0.140, 0.155 },
  stage = { 0.060, 0.062, 0.070 },
  line = { 0.27, 0.28, 0.31 }, lineHi = { 0.40, 0.41, 0.44 }, btnLine = { 0.33, 0.34, 0.37 },
  gold = { 0.784, 0.635, 0.353 }, goldHi = { 0.93, 0.80, 0.52 }, goldDim = { 0.50, 0.41, 0.24 },
  text = { 0.90, 0.88, 0.83 }, muted = { 0.60, 0.59, 0.56 }, dim = { 0.42, 0.42, 0.42 }, white = { 1, 1, 1 },
  bad = { 0.92, 0.36, 0.32 }, good = { 0.45, 0.82, 0.45 },
  btn = { 0.165, 0.170, 0.186 }, btnDown = { 0.085, 0.088, 0.096 }, btnOff = { 0.095, 0.098, 0.105 }, btnSel = { 0.235, 0.195, 0.125 },
  btnText = { 0.86, 0.84, 0.79 },
  xp = { 0.62, 0.45, 0.19 },
}
F.colors = C
local GOLD_HEX = "e2bf72"

-- a title in capitals with a little air between the letters (hair spaces; Inter has them, so does the client's
-- font renderer)
local HAIR = "\226\128\138"
local function Spaced(s, thin)
  s = tostring(s or ""):upper()
  local sep = thin and HAIR or (HAIR .. HAIR)
  local out = {}
  for ch in s:gmatch("[%z\1-\127\194-\244][\128-\191]*") do out[#out + 1] = ch end
  return table.concat(out, sep)
end
F.Spaced = Spaced

---------------------------------------------------------------- fonts
local SPECS = {
  -- the client's font objects the addon uses, drawn in Inter (the game's own objects are never changed)
  GameFontNormal = { "Inter-SemiBold", 12, "", "gold", true },
  GameFontHighlight = { "Inter-Medium", 12, "", "text", true },
  GameFontDisable = { "Inter-Medium", 12, "", "dim", true },
  GameFontNormalSmall = { "Inter-SemiBold", 10, "", "gold", true },
  GameFontHighlightSmall = { "Inter-Medium", 10, "", "text", true },
  GameFontDisableSmall = { "Inter-Medium", 10, "", "muted", true },
  GameFontRedSmall = { "Inter-Medium", 10, "", "bad", true },
  GameFontNormalLarge = { "InterDisplay-Bold", 16, "", "goldHi", true },
  GameFontHighlightLarge = { "InterDisplay-Bold", 16, "", "text", true },
  GameFontDisableLarge = { "InterDisplay-Bold", 16, "", "dim", true },
  GameFontNormalHuge = { "InterDisplay-ExtraBold", 20, "", "goldHi", true },
  NumberFontNormal = { "Inter-Bold", 13, "OUTLINE", "white", false },
  NumberFontNormalSmall = { "Inter-Bold", 11, "OUTLINE", "white", false },
  NumberFontNormalLarge = { "Inter-Bold", 16, "OUTLINE", "white", false },
  ChatFontNormal = { "Inter-Medium", 13, "", "text", false },
}
local OWN = {
  btn = { "Inter-SemiBold", 12, "", "btnText", true }, btnHi = { "Inter-SemiBold", 12, "", "goldHi", true },
  btnOff = { "Inter-SemiBold", 12, "", "dim", true },
  btnSmall = { "Inter-SemiBold", 10, "", "btnText", true }, btnSmallHi = { "Inter-SemiBold", 10, "", "goldHi", true },
  btnSmallOff = { "Inter-SemiBold", 10, "", "dim", true },
  btnLarge = { "InterDisplay-Bold", 16, "", "btnText", true }, btnLargeHi = { "InterDisplay-Bold", 16, "", "goldHi", true },
  btnLargeOff = { "InterDisplay-Bold", 16, "", "dim", true },
  btnHuge = { "InterDisplay-ExtraBold", 20, "", "btnText", true }, btnHugeHi = { "InterDisplay-ExtraBold", 20, "", "goldHi", true },
  btnHugeOff = { "InterDisplay-ExtraBold", 20, "", "dim", true },
  title = { "InterDisplay-ExtraBold", 21, "", "text", true }, sub = { "Inter-Medium", 11, "", "muted", false },
  nav = { "Inter-SemiBold", 12, "", "muted", false }, navOn = { "Inter-SemiBold", 12, "", "text", false },
  navHead = { "Inter-Bold", 9, "", "dim", false }, badge = { "Inter-Bold", 10, "", "goldHi", false },
  logo = { "InterDisplay-Black", 17, "", "text", true }, logoSub = { "Inter-Bold", 9, "", "gold", false },
  coins = { "Inter-Bold", 15, "", "text", true }, tiny = { "Inter-Medium", 9, "", "dim", false },
  crit = { "InterDisplay-Black", 30, "OUTLINE", "goldHi", false }, hit = { "InterDisplay-ExtraBold", 19, "OUTLINE", "white", false },
  sign = { "InterDisplay-ExtraBold", 15, "", "goldHi", true }, tile = { "Inter-SemiBold", 10, "", "muted", false },
}
F.fonts = {}      -- GameFont* name -> our font object's name (the shared Text helper and the walker use it)
F.own = {}        -- our own fonts by key

local function makeFont(key, spec, fallback)
  local name = "TCFForged_" .. key
  -- (a client without CreateFont, such as a test stand-in, keeps WoW's own fonts)
  if not CreateFont then return fallback end
  local f = _G[name] or CreateFont(name)
  f:SetFont(FONT .. spec[1] .. ".otf", spec[2], spec[3] or "")
  local c = C[spec[4]] or C.text
  f:SetTextColor(c[1], c[2], c[3])
  if spec[5] then
    if f.SetShadowColor then f:SetShadowColor(0, 0, 0, 0.9) end
    f:SetShadowOffset(1, -1)
  else
    f:SetShadowOffset(0, 0)
  end
  return name
end

---------------------------------------------------------------- backdrops (the shared tables are changed in place, so
-- every frame that uses TCF.UI.BACKDROP_PANEL / _DIALOG after this follows the skin)
local BD_PANEL = { bgFile = A .. "metal", edgeFile = A .. "edge", tile = true, tileSize = 256, edgeSize = 16,
                   insets = { left = 1, right = 1, top = 1, bottom = 1 } }
local BD_HAIR = { bgFile = A .. "metal", edgeFile = A .. "edge_hair", tile = true, tileSize = 256, edgeSize = 16,
                  insets = { left = 1, right = 1, top = 1, bottom = 1 } }
local BD_DIALOG = { bgFile = A .. "metal", edgeFile = A .. "edge_win", tile = true, tileSize = 256, edgeSize = 32,
                    insets = { left = 2, right = 2, top = 2, bottom = 2 } }
F.backdrops = { panel = BD_PANEL, hair = BD_HAIR, dialog = BD_DIALOG }

function F:Activate()
  for k, spec in pairs(SPECS) do F.fonts[k] = makeFont(k, spec, k) end
  for k, spec in pairs(OWN) do F.own[k] = makeFont(k, spec, "GameFontHighlight") end
  local U = TCF.UI
  if U then
    local function copy(dst, src)
      for k in pairs(dst) do dst[k] = nil end
      for k, v in pairs(src) do
        if type(v) == "table" then local t = {}; for a, b in pairs(v) do t[a] = b end; dst[k] = t else dst[k] = v end
      end
    end
    if U.BACKDROP_PANEL then copy(U.BACKDROP_PANEL, BD_HAIR) end
    if U.BACKDROP_DIALOG then copy(U.BACKDROP_DIALOG, BD_DIALOG) end
  end
  F.textures = { chessBoard = A .. "board" }
  self.textures = F.textures
end

---------------------------------------------------------------- small builders
local function Tex(f, layer, sub, path, r, g, b, a)
  local t = f:CreateTexture(nil, layer or "ARTWORK", nil, sub or 0)
  if path then t:SetTexture(path) end
  if r then t:SetVertexColor(r, g, b, a or 1) end
  return t
end
local function Solid(f, layer, sub, c, a)
  local t = f:CreateTexture(nil, layer or "ARTWORK", nil, sub or 0)
  t:SetColorTexture(c[1], c[2], c[3], a or 1)
  return t
end
-- four 1 px lines round a frame (inset px inside it)
local function Lines(f, layer, c, a, sub, inset)
  inset = inset or 0
  local t = {}
  local specs = { { "TOPLEFT", inset, -inset, "TOPRIGHT", -inset, -inset, "h" }, { "BOTTOMLEFT", inset, inset, "BOTTOMRIGHT", -inset, inset, "h" },
                  { "TOPLEFT", inset, -inset, "BOTTOMLEFT", inset, inset, "w" }, { "TOPRIGHT", -inset, -inset, "BOTTOMRIGHT", -inset, inset, "w" } }
  for i, s in ipairs(specs) do
    local x = Solid(f, layer, sub, c, a)
    x:SetPoint(s[1], s[2], s[3]); x:SetPoint(s[4], s[5], s[6])
    if s[7] == "h" then x:SetHeight(1) else x:SetWidth(1) end
    t[i] = x
  end
  function t:Color(r, g, b, al) for _, x in ipairs(self) do x:SetColorTexture(r, g, b, al or 1) end end
  function t:Show() for _, x in ipairs(self) do x:Show() end end
  function t:Hide() for _, x in ipairs(self) do x:Hide() end end
  return t
end
F.Lines = Lines
-- small angled brackets in the four corners (OVERLAY, gold)
local function Brackets(f, size, c, a, inset, layer)
  size, inset = size or 12, inset or 0
  c = c or C.gold
  local t = {}
  local tc = { { 0, 1, 0, 1 }, { 1, 0, 0, 1 }, { 0, 1, 1, 0 }, { 1, 0, 1, 0 } }
  local pts = { { "TOPLEFT", inset, -inset }, { "TOPRIGHT", -inset, -inset }, { "BOTTOMLEFT", inset, inset }, { "BOTTOMRIGHT", -inset, inset } }
  for i = 1, 4 do
    local x = Tex(f, layer or "OVERLAY", 6, A .. "bracket", c[1], c[2], c[3], a or 1)
    x:SetSize(size, size); x:SetPoint(pts[i][1], pts[i][2], pts[i][3]); x:SetTexCoord(unpack(tc[i]))
    t[i] = x
  end
  return t
end
F.Brackets = Brackets
-- a button's state texture (Normal, Pushed, Highlight, Checked) set to one of our files and tinted
local function stateTex(b, set, get, c, a, file, blend)
  if blend then b[set](b, A .. (file or "grad_v"), blend) else b[set](b, A .. (file or "grad_v")) end
  local t = b[get] and b[get](b)
  if t then t:SetVertexColor(c[1], c[2], c[3], a or 1) end
  return t
end
local function SetFont(fs, key)
  local n = F.own[key]
  if n and fs and fs.SetFontObject then
    local raw = fs.__rawSetFontObject or fs.SetFontObject
    raw(fs, n)
  end
end
F.SetFont = SetFont

---------------------------------------------------------------- panels
-- Panel(parent, w, h, alpha): a big frame (the character column, the pages, the Casino table, the fight) gets the
-- bracketed gold edge; a card or a list row gets a plain hairline, a row a thin gold accent on its left
function F.Panel(f, w, h, alpha)
  if not f.SetBackdrop then return end
  local big = w and h and w >= 300 and h >= 200
  if big then
    f:SetBackdrop(BD_PANEL)
    f:SetBackdropColor(C.panel[1], C.panel[2], C.panel[3], alpha or 0.92)
    f:SetBackdropBorderColor(C.gold[1], C.gold[2], C.gold[3], 0.85)
    f.fgKind = "frame"
  else
    f:SetBackdrop(BD_HAIR)
    f:SetBackdropColor(C.card[1], C.card[2], C.card[3], alpha or 0.9)
    f:SetBackdropBorderColor(C.line[1], C.line[2], C.line[3], 1)
    f.fgKind = "card"
    if w and h and w >= 380 and h <= 90 then
      -- a list row: a gold accent down its left side, brighter under the mouse
      local acc = Solid(f, "ARTWORK", 7, C.gold, 0.75)
      acc:SetPoint("TOPLEFT", 1, -1); acc:SetPoint("BOTTOMLEFT", 1, 1); acc:SetWidth(2)
      f.fgAccent = acc
      local hi = Tex(f, "BACKGROUND", 7, A .. "fade_right", C.gold[1], C.gold[2], C.gold[3], 0.07)
      hi:SetPoint("TOPLEFT", 3, -1); hi:SetPoint("BOTTOMLEFT", 3, 1); hi:SetWidth(min(w * 0.6, 260)); hi:Hide()
      f.fgHover = hi
      if f.EnableMouseMotion then pcall(f.EnableMouseMotion, f, true) end
      if f.HookScript then
        f:HookScript("OnEnter", function(s) F.RowHover(s, true) end)
        f:HookScript("OnLeave", function(s) F.RowHover(s, false) end)
      end
    elseif w and h and w >= 120 and h >= 60 then
      -- a card: a gold hairline along its top, fading at both ends
      local top = Tex(f, "ARTWORK", 7, A .. "fade_both", C.gold[1], C.gold[2], C.gold[3], 0.55)
      top:SetPoint("TOPLEFT", 1, -1); top:SetPoint("TOPRIGHT", -1, -1); top:SetHeight(1)
      f.fgAccent = top
    end
  end
end
function F.RowHover(f, on)
  if f.fgHover then f.fgHover:SetShown(on) end
  if f.fgAccent then f.fgAccent:SetAlpha(on and 1 or 0.75) end
  if f.SetBackdropBorderColor and f.fgKind == "card" and not f.fgOwnBorder then
    local c = on and C.lineHi or C.line
    ;(f.__rawBorder or f.SetBackdropBorderColor)(f, c[1], c[2], c[3], 1)
  end
end

---------------------------------------------------------------- buttons
local BTN_FONTS = {
  GameFontNormal = "btn", GameFontHighlight = "btn", GameFontDisable = "btnOff",
  GameFontNormalSmall = "btnSmall", GameFontHighlightSmall = "btnSmall", GameFontDisableSmall = "btnSmallOff",
  GameFontNormalLarge = "btnLarge", GameFontHighlightLarge = "btnLarge", GameFontDisableLarge = "btnLargeOff",
  GameFontNormalHuge = "btnHuge",
}
local BTN_SET = { btn = { "btn", "btnHi", "btnOff" }, btnSmall = { "btnSmall", "btnSmallHi", "btnSmallOff" },
                  btnLarge = { "btnLarge", "btnLargeHi", "btnLargeOff" }, btnHuge = { "btnHuge", "btnHugeHi", "btnHugeOff" } }
local function fontName(f) if type(f) == "string" then return f end; return f and f.GetName and f:GetName() end

local function buttonFonts(b, set)
  local s = BTN_SET[set] or BTN_SET.btn
  b.fgSet = set
  b.__rawNormalFont(b, F.own[s[1]]); b.__rawHighlightFont(b, F.own[s[2]]); b.__rawDisabledFont(b, F.own[s[3]])
end
function F.ButtonState(b)
  local sel = b.fgSelected
  local n = b.GetNormalTexture and b:GetNormalTexture()
  if n then local c = sel and C.btnSel or C.btn; n:SetVertexColor(c[1], c[2], c[3], 1) end
  if b.fgSel then b.fgSel:SetShown(sel and true or false) end
  if b.fgEdge then local c = (sel or b.fgPrimary) and C.goldDim or C.btnLine; b.fgEdge:Color(c[1], c[2], c[3], 1) end
  local fs = b.GetFontString and b:GetFontString()
  if fs and fs.SetTextColor and not (b.IsEnabled and not b:IsEnabled()) then
    local c = sel and C.goldHi or C.btnText
    fs:SetTextColor(c[1], c[2], c[3])
  end
end
-- a dark button: a soft top-lit fill, a hairline, a gold edge and a warm glow under the mouse, pressed darker;
-- LockHighlight (the chosen tab, section or filter) keeps the gold edge and adds a gold bar under gold text
function F.StyleButton(b)
  stateTex(b, "SetNormalTexture", "GetNormalTexture", C.btn)
  stateTex(b, "SetPushedTexture", "GetPushedTexture", C.btnDown)
  stateTex(b, "SetDisabledTexture", "GetDisabledTexture", C.btnOff, 0.95)
  -- (over the state textures, which draw on ARTWORK and fill the button)
  b.fgEdge = Lines(b, "OVERLAY", C.btnLine, 1, 0)
  local sheen = Solid(b, "OVERLAY", 0, { 1, 1, 1 }, 0.06)
  sheen:SetPoint("TOPLEFT", 1, -1); sheen:SetPoint("TOPRIGHT", -1, -1); sheen:SetHeight(1)
  local glow = b:CreateTexture(nil, "HIGHLIGHT", nil, 0)
  glow:SetTexture(A .. "glow_up"); glow:SetPoint("TOPLEFT", 1, -1); glow:SetPoint("BOTTOMRIGHT", -1, 1)
  glow:SetVertexColor(C.gold[1], C.gold[2], C.gold[3], 0.20); glow:SetBlendMode("ADD")
  b.fgHoverEdge = Lines(b, "HIGHLIGHT", C.gold, 0.95, 1)
  local sel = Solid(b, "OVERLAY", 5, C.gold, 1)
  sel:SetPoint("BOTTOMLEFT", 1, 1); sel:SetPoint("BOTTOMRIGHT", -1, 1); sel:SetHeight(2); sel:Hide()
  b.fgSel = sel
  b.__rawNormalFont, b.__rawHighlightFont, b.__rawDisabledFont = b.SetNormalFontObject, b.SetHighlightFontObject, b.SetDisabledFontObject
  -- a caller's GameFont* for the label (the small tab font, the Casino's big compact switch) picks our matching size
  b.SetNormalFontObject = function(self, f)
    local set = BTN_FONTS[fontName(f)]
    if set then buttonFonts(self, (set:gsub("Off$", ""))); F.ButtonState(self) else self.__rawNormalFont(self, f) end
  end
  b.SetHighlightFontObject = function(self, f) if not BTN_FONTS[fontName(f)] then self.__rawHighlightFont(self, f) end end
  b.SetDisabledFontObject = function(self, f) if not BTN_FONTS[fontName(f)] then self.__rawDisabledFont(self, f) end end
  buttonFonts(b, "btn")
  if b.SetPushedTextOffset then b:SetPushedTextOffset(1, -1) end
  local lock, unlock = b.LockHighlight, b.UnlockHighlight
  b.LockHighlight = function(self) lock(self); self.fgSelected = true; F.ButtonState(self) end
  b.UnlockHighlight = function(self) unlock(self); self.fgSelected = nil; F.ButtonState(self) end
  local en, dis = b.Enable, b.Disable
  b.Enable = function(self) en(self); F.ButtonState(self) end
  b.Disable = function(self) dis(self); local fs = self:GetFontString(); if fs then local c = C.dim; fs:SetTextColor(c[1], c[2], c[3]) end end
  b.SetEnabled = function(self, v) if v then self:Enable() else self:Disable() end end
  b.fgButton = true
end
-- a page's main action (the one the eye should land on) keeps a gold edge
local PRIMARY = { "^Equip best", "^Open", "^Join", "^Claim", "^Start", "^Craft all", "^Choose", "^Spin", "^Deal", "^Browse" }
local function isPrimary(t)
  if type(t) ~= "string" then return false end
  for _, p in ipairs(PRIMARY) do if t:find(p) then return true end end
  return false
end
function F.Button(parent, txt, w, h)
  local b = CreateFrame("Button", nil, parent)
  b:SetSize(w, h)
  F.StyleButton(b)
  local rawText = b.SetText
  b.SetText = function(self, t)
    rawText(self, t)
    local p = isPrimary(t)
    if p ~= (self.fgPrimary or false) then self.fgPrimary = p or nil; F.ButtonState(self) end
  end
  b:SetText(txt)
  F.ButtonState(b)
  return b
end

-- a gear slot / item square: a hairline in the item's quality colour, a soft gold edge under the mouse
function F.GearButton(b)
  if b.SetBackdrop then b:SetBackdrop(BD_HAIR) end
  if b.icon then b.icon:ClearAllPoints(); b.icon:SetPoint("TOPLEFT", 2, -2); b.icon:SetPoint("BOTTOMRIGHT", -2, 2) end
  b:SetHighlightTexture(A .. "hover_sq", "ADD")
  local hl = b.GetHighlightTexture and b:GetHighlightTexture(); if hl then hl:SetVertexColor(C.gold[1], C.gold[2], C.gold[3], 0.9) end
  local sh = Tex(b, "OVERLAY", 1, A .. "fade_up", 0, 0, 0, 0.35)
  sh:SetPoint("BOTTOMLEFT", 2, 2); sh:SetPoint("BOTTOMRIGHT", -2, 2); sh:SetHeight(10)
end
F.ItemCell = F.GearButton

---------------------------------------------------------------- the walker: what the helpers didn't make
local UPPER_PATHS = {}
local function pathOf(t)
  local p = t.GetTexture and t:GetTexture()
  if type(p) == "string" then return p:lower():gsub("/", "\\") end
  return p
end
local SEL_PATHS = { ["interface\\buttons\\checkbuttonhilight"] = true }
local HOVER_PATHS = { ["interface\\buttons\\buttonhilight-square"] = true }
local BAR_PATHS = { ["interface\\targetingframe\\ui-statusbar"] = true, [137012] = true }
local CLOSE_PATHS = { ["interface\\buttons\\ui-panel-minimizebutton-up"] = "n", ["interface\\buttons\\ui-panel-minimizebutton-down"] = "p",
                      ["interface\\buttons\\ui-panel-minimizebutton-highlight"] = "h" }

local function near(r, g, b, x, y, z)
  if not (r and g and b and x and y and z) then return false end
  return abs(r - x) < 0.02 and abs(g - y) < 0.02 and abs(b - z) < 0.02
end
-- the classic window's purple-greys, in our neutrals
local function mapBorder(r, g, b, a)
  if near(r, g, b, 0.45, 0.40, 0.55) or near(r, g, b, 0.35, 0.32, 0.42) or near(r, g, b, 0.4, 0.4, 0.4) then
    return C.line[1], C.line[2], C.line[3], a
  end
  return r, g, b, a
end
local function mapBg(r, g, b, a)
  if near(r, g, b, 0.06, 0.05, 0.09) or near(r, g, b, 0.05, 0.05, 0.08) or near(r, g, b, 0.05, 0.04, 0.08) then
    return C.card[1], C.card[2], C.card[3], a
  end
  return r, g, b, a
end
local function mapText(r, g, b)
  if near(r, g, b, 1, 0.82, 0) or near(r, g, b, 1, 0.82, 0.1) or near(r, g, b, 1, 0.85, 0.3) then return C.goldHi[1], C.goldHi[2], C.goldHi[3] end
  return r, g, b
end
local function mapMarkup(t)
  if type(t) ~= "string" or not t:find("|c", 1, true) then return t end
  return (t:gsub("|c[fF][fF][fF][fF][dD]100", "|cff" .. GOLD_HEX))
end

function F.SkinFontString(fs)
  if fs.__rawSetFontObject then return end
  local raw = fs.SetFontObject
  fs.__rawSetFontObject = raw
  fs.SetFontObject = function(self, f)
    local n = fontName(f)
    return raw(self, (n and F.fonts[n]) or f)
  end
  local rawColor = fs.SetTextColor
  fs.SetTextColor = function(self, r, g, b, a)
    r, g, b = mapText(r, g, b)
    return rawColor(self, r, g, b, a)
  end
  local rawText = fs.SetText
  fs.SetText = function(self, t) return rawText(self, mapMarkup(t)) end
  local fo = fs.GetFontObject and fs:GetFontObject()
  local n = fontName(fo)
  if n and F.fonts[n] and not fs.btnTextSkinned then
    local r, g, b = fs:GetTextColor()
    local fr, fg, fb = fo.GetTextColor and fo:GetTextColor()
    raw(fs, F.fonts[n])
    -- a colour set on the string itself (not the font's own) stays
    if r and fr and not near(r, g, b, fr, fg, fb) then fs:SetTextColor(r, g, b) end
  end
  local t = fs.GetText and fs:GetText()
  if type(t) == "string" and t:find("|c", 1, true) then rawText(fs, mapMarkup(t)) end
end

function F.SkinRegion(r, parent)
  local kind = r.GetObjectType and r:GetObjectType()
  if kind == "FontString" then F.SkinFontString(r); return end
  if kind ~= "Texture" then return end
  local p = pathOf(r)
  if not p then return end
  if SEL_PATHS[p] then
    r:SetTexture(A .. "sel_sq"); r:SetVertexColor(C.goldHi[1], C.goldHi[2], C.goldHi[3], 1)
  elseif HOVER_PATHS[p] then
    r:SetTexture(A .. "hover_sq"); r:SetVertexColor(C.gold[1], C.gold[2], C.gold[3], 0.8)
  end
end

local function skinBar(f)
  local t = f.GetStatusBarTexture and f:GetStatusBarTexture()
  if not t then return end
  local p = pathOf(t)
  if not (p and BAR_PATHS[p]) then return end
  local r, g, b, a = f:GetStatusBarColor()
  f:SetStatusBarTexture(A .. "bar")
  if near(r, g, b, 0.58, 0, 0.55) then r, g, b = C.xp[1], C.xp[2], C.xp[3] end
  f:SetStatusBarColor(r, g, b, a or 1)
  -- a dark hairline round it
  local e = Lines(f, "OVERLAY", { 0, 0, 0 }, 0.55, 7)
  f.fgEdge = e
  local rawColor = f.SetStatusBarColor
  f.SetStatusBarColor = function(self, r2, g2, b2, a2)
    if near(r2, g2, b2, 0.58, 0, 0.55) then r2, g2, b2 = C.xp[1], C.xp[2], C.xp[3] end
    return rawColor(self, r2, g2, b2, a2)
  end
end

local function skinCheck(cb)
  stateTex(cb, "SetNormalTexture", "GetNormalTexture", C.lineHi, 1, "check_box")
  stateTex(cb, "SetPushedTexture", "GetPushedTexture", C.gold, 1, "check_box")
  stateTex(cb, "SetHighlightTexture", "GetHighlightTexture", C.gold, 0.6, "check_box", "ADD")
  stateTex(cb, "SetCheckedTexture", "GetCheckedTexture", C.goldHi, 1, "check_mark")
  if cb.SetDisabledCheckedTexture then cb:SetDisabledCheckedTexture(A .. "check_mark"); local t = cb.GetDisabledCheckedTexture and cb:GetDisabledCheckedTexture(); if t then t:SetVertexColor(0.4, 0.4, 0.4, 1) end end
end

local function skinEdit(e)
  for _, k in ipairs({ "Left", "Middle", "Right" }) do local t = rawget(e, k); if type(t) == "table" and t.Hide then t:Hide() end end
  local bg = Solid(e, "BACKGROUND", -1, { 0.03, 0.032, 0.036 }, 0.95)
  bg:SetPoint("TOPLEFT", -6, 3); bg:SetPoint("BOTTOMRIGHT", 2, -3)
  local l = {}
  local lines = Lines(e, "BORDER", C.line, 1, 0, 0)
  for i, x in ipairs(lines) do x:ClearAllPoints() end
  lines[1]:SetPoint("TOPLEFT", bg, "TOPLEFT"); lines[1]:SetPoint("TOPRIGHT", bg, "TOPRIGHT")
  lines[2]:SetPoint("BOTTOMLEFT", bg, "BOTTOMLEFT"); lines[2]:SetPoint("BOTTOMRIGHT", bg, "BOTTOMRIGHT")
  lines[3]:SetPoint("TOPLEFT", bg, "TOPLEFT"); lines[3]:SetPoint("BOTTOMLEFT", bg, "BOTTOMLEFT")
  lines[4]:SetPoint("TOPRIGHT", bg, "TOPRIGHT"); lines[4]:SetPoint("BOTTOMRIGHT", bg, "BOTTOMRIGHT")
  e.fgEdit = true
  if e.SetFontObject then e:SetFontObject(F.fonts.ChatFontNormal) end
end

local function skinClose(b)
  local n = stateTex(b, "SetNormalTexture", "GetNormalTexture", C.muted, 1, "i_close")
  local p = stateTex(b, "SetPushedTexture", "GetPushedTexture", C.gold, 1, "i_close")
  local h = stateTex(b, "SetHighlightTexture", "GetHighlightTexture", C.goldHi, 0.9, "i_close", "ADD")
  for _, t in pairs({ n, p, h }) do t:ClearAllPoints(); t:SetPoint("CENTER"); t:SetSize(14, 14) end
end
F.SkinClose = skinClose

function F.SkinFrame(f)
  local kind = f.GetObjectType and f:GetObjectType()
  if kind == "StatusBar" then skinBar(f)
  elseif kind == "CheckButton" then skinCheck(f)
  elseif kind == "EditBox" then if rawget(f, "inputBox") or type(rawget(f, "Left")) == "table" then skinEdit(f) end
  elseif kind == "Slider" then
    -- a thin dark groove with a hairline edge in place of WoW's rounded bar
    if f.SetBackdrop and f.GetBackdrop and f:GetBackdrop() then
      f:SetBackdrop(nil)
      local g = CreateFrame("Frame", nil, f)
      g:SetPoint("LEFT", 2, 0); g:SetPoint("RIGHT", -2, 0); g:SetHeight(6)
      local bg = Solid(g, "BACKGROUND", 0, C.well or { 0.05, 0.05, 0.06 }, 1); bg:SetAllPoints()
      Lines(g, "BORDER", C.line, 1)
      local sh = Solid(g, "BORDER", 1, { 0, 0, 0 }, 0.5); sh:SetPoint("TOPLEFT", 1, -1); sh:SetPoint("TOPRIGHT", -1, -1); sh:SetHeight(1)
      f.fgGroove = g
    end
    if f.SetThumbTexture then f:SetThumbTexture(A .. "thumb"); local t = f:GetThumbTexture(); if t then t:SetSize(16, 16); t:SetVertexColor(C.goldHi[1], C.goldHi[2], C.goldHi[3], 1) end end
  end
  -- backdrops: the classic purple-greys in our neutrals, now and when the page sets them again
  if f.SetBackdropBorderColor and f.GetBackdrop and f:GetBackdrop() and not f.__rawBorder then
    local rawB, rawC = f.SetBackdropBorderColor, f.SetBackdropColor
    f.__rawBorder, f.__rawBg = rawB, rawC
    f.SetBackdropBorderColor = function(self, r, g, b, a)
      if not near(r, g, b, 0.45, 0.40, 0.55) then self.fgOwnBorder = true end
      return rawB(self, mapBorder(r, g, b, a))
    end
    f.SetBackdropColor = function(self, r, g, b, a) return rawC(self, mapBg(r, g, b, a)) end
    local r, g, b, a = f:GetBackdropBorderColor(); if r then rawB(f, mapBorder(r, g, b, a)) end
    r, g, b, a = f:GetBackdropColor(); if r then rawC(f, mapBg(r, g, b, a)) end
  end
end

---------------------------------------------------------------- the window: frame, header, sidebar, page title
local NAV = {
  { head = "Character" },
  { tab = "Gear", icon = "i_gear" }, { tab = "Appearance", icon = "i_appearance" }, { tab = "Adventure", icon = "i_adventure" },
  { head = "Make" },
  { tab = "Professions", icon = "i_professions" }, { tab = "Quests", icon = "i_quests" }, { tab = "Shop", icon = "i_shop" },
  { head = "Play" },
  { tab = "Casino", icon = "i_casino" }, { tab = "Leaderboard", icon = "i_leaderboard" },
}
local NAV_BOTTOM = { { tab = "Achievements", icon = "i_achievements" }, { action = "compendium", label = "Compendium", icon = "i_compendium" },
                     { tab = "Settings", icon = "i_settings" } }
F.GLYPH = { Gear = "i_gear", Appearance = "i_appearance", Adventure = "i_adventure", Professions = "i_professions", Quests = "i_quests",
            Shop = "i_shop", Casino = "i_casino", Leaderboard = "i_leaderboard", Achievements = "i_achievements", Settings = "i_settings" }
local SUBTITLES = { Achievements = "Achievements you earned and the ones still to get.", Settings = "Cat, display, chat and sound options, help and info." }
local ROW_H = 30

local function stripCodes(s)
  s = tostring(s or "")
  s = s:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")
  return s
end
-- "Adventure |cff20ff20(36)|r" -> "Adventure", "36"
local function splitCount(s)
  local plain = stripCodes(s)
  local label, n = plain:match("^(.-)%s*%(([%d,]+)%)%s*$")
  if label then return label, n end
  return plain, nil
end

function F.NavState(b)
  local on, hover = b.selected, b.hover
  b.selBar:SetShown(on and true or false); b.selGlow:SetShown(on and true or false)
  b.hoverBg:SetShown((hover and not on) and true or false)
  local c = on and C.goldHi or hover and C.text or C.muted
  b.icon:SetVertexColor(c[1], c[2], c[3], 1)
  SetFont(b.label, (on or hover) and "navOn" or "nav")
  local tc = on and C.white or hover and C.text or C.muted
  b.label:SetTextColor(tc[1], tc[2], tc[3])
end

local function NavRow(win, parent, spec, y)
  local b = CreateFrame("Button", nil, parent)
  b:SetSize(F.navW - 18, ROW_H); b:SetPoint("TOPLEFT", 9, y)
  b.hoverBg = Tex(b, "BACKGROUND", 1, A .. "fade_right", 1, 1, 1, 0.045); b.hoverBg:SetAllPoints()
  b.selGlow = Tex(b, "BACKGROUND", 2, A .. "fade_right", C.gold[1], C.gold[2], C.gold[3], 0.16); b.selGlow:SetAllPoints()
  b.selGlow:SetBlendMode("ADD")
  b.selBar = Solid(b, "ARTWORK", 3, C.gold, 1); b.selBar:SetPoint("TOPLEFT", 0, -3); b.selBar:SetPoint("BOTTOMLEFT", 0, 3); b.selBar:SetWidth(3)
  b.icon = Tex(b, "ARTWORK", 1, A .. spec.icon); b.icon:SetSize(16, 16); b.icon:SetPoint("LEFT", 14, 0)
  b.label = b:CreateFontString(nil, "OVERLAY", F.own.nav); b.label:SetPoint("LEFT", 40, 0); b.label:SetJustifyH("LEFT")
  b.badge = CreateFrame("Frame", nil, b, TCF.UI.BT)
  b.badge:SetSize(26, 16); b.badge:SetPoint("RIGHT", -8, 0)
  if b.badge.SetBackdrop then
    b.badge:SetBackdrop(BD_HAIR); b.badge:SetBackdropColor(0.16, 0.13, 0.08, 1); b.badge:SetBackdropBorderColor(C.goldDim[1], C.goldDim[2], C.goldDim[3], 1)
  end
  b.badge.text = b.badge:CreateFontString(nil, "OVERLAY", F.own.badge); b.badge.text:SetPoint("CENTER", 0, 0)
  b.badge:Hide()
  function b:SetLabel(s)
    local label, n = splitCount(s)
    self.label:SetText(label)
    if n then
      self.badge.text:SetText(n); self.badge:SetWidth(max(22, (tonumber(self.badge.text:GetStringWidth() or nil) or 14) + 12)); self.badge:Show()
    else self.badge:Hide() end
  end
  b:SetLabel(spec.label or spec.tab)
  b:SetScript("OnEnter", function(s)
    s.hover = true; F.NavState(s)
    local info = spec.tab and TCF.WIN_TAB_ICONS and TCF.WIN_TAB_ICONS[spec.tab]
    GameTooltip:SetOwner(s, "ANCHOR_RIGHT")
    GameTooltip:AddLine(spec.label or spec.tab, 1, 0.82, 0)
    local tip = (info and info[2]) or SUBTITLES[spec.tab or ""]
    if spec.action == "compendium" then tip = "Every skin, cosmetic, effect and piece of gear, what you have, and how to get the rest." end
    if tip then GameTooltip:AddLine(tip, 1, 1, 1, true) end
    GameTooltip:Show()
  end)
  b:SetScript("OnLeave", function(s) s.hover = nil; F.NavState(s); GameTooltip:Hide() end)
  b:SetScript("OnMouseDown", function(s) s.label:SetPoint("LEFT", 41, -1) end)
  b:SetScript("OnMouseUp", function(s) s.label:SetPoint("LEFT", 40, 0) end)
  F.NavState(b)
  return b
end

local function headerLabel(parent, text, y)
  local fs = parent:CreateFontString(nil, "OVERLAY", F.own.navHead)
  fs:SetPoint("TOPLEFT", 22, y); fs:SetText(Spaced(text))
  local ln = Tex(parent, "ARTWORK", 0, A .. "fade_right", C.line[1], C.line[2], C.line[3], 0.9)
  ln:SetHeight(1); ln:SetPoint("LEFT", fs, "RIGHT", 8, 0); ln:SetPoint("RIGHT", parent, "RIGHT", -14, 0)
  ln:SetPoint("TOP", fs, "CENTER", 0, 0)
  return fs
end

function F.WindowFrame(win)
  local P = win.parts
  local U = TCF.UI
  win.skin = F
  -- the frame itself: near-black gunmetal, the bracketed gold edge
  if win.SetBackdrop then
    win:SetBackdrop(BD_DIALOG)
    win:SetBackdropColor(C.win[1], C.win[2], C.win[3], 0.98)
    win:SetBackdropBorderColor(C.gold[1], C.gold[2], C.gold[3], 0.9)
  end

  ------------------------------------------------ sidebar
  local nav = CreateFrame("Frame", nil, win)
  nav:SetPoint("TOPLEFT", 2, -2); nav:SetPoint("BOTTOMLEFT", 2, 2); nav:SetWidth(F.navW - 2)
  -- (its background and edge are the window's own textures, under every frame of the window)
  local nbg = Tex(win, "BACKGROUND", 1, A .. "metal", C.side[1], C.side[2], C.side[3], 1); nbg:SetAllPoints(nav)
  local edge = Tex(win, "BORDER", 0, A .. "fade_both", C.gold[1], C.gold[2], C.gold[3], 0.45)
  edge:SetWidth(1); edge:SetPoint("TOPRIGHT", nav, "TOPRIGHT", 0, -30); edge:SetPoint("BOTTOMRIGHT", nav, "BOTTOMRIGHT", 0, 30)
  -- fade_both runs left to right: turn it to run down the edge
  edge:SetTexCoord(0, 0, 1, 0, 0, 1, 1, 1)
  win.skinNav = nav
  win.skinNavArt = { nbg, edge }
  -- the emblem and the name
  local em = Tex(nav, "ARTWORK", 0, A .. "emblem"); em:SetSize(34, 34); em:SetPoint("TOPLEFT", 16, -14)
  local l1 = nav:CreateFontString(nil, "OVERLAY", F.own.logo); l1:SetPoint("TOPLEFT", em, "TOPRIGHT", 9, -1); l1:SetText(Spaced("TapCat", true))
  local l2 = nav:CreateFontString(nil, "OVERLAY", F.own.logoSub); l2:SetPoint("TOPLEFT", l1, "BOTTOMLEFT", 1, -3); l2:SetText(Spaced("Forever"))
  local lv = nav:CreateFontString(nil, "OVERLAY", F.own.tiny); lv:SetPoint("LEFT", l2, "RIGHT", 6, 0); lv:SetText("v" .. tostring(TCF.version or ""))
  local sep = Tex(nav, "ARTWORK", 0, A .. "fade_both", C.gold[1], C.gold[2], C.gold[3], 0.5); sep:SetHeight(1)
  sep:SetPoint("TOPLEFT", 12, -60); sep:SetPoint("TOPRIGHT", -12, -60)
  win.skinLogo = { em, l1, l2, lv }

  local byName = {}
  for i, n in ipairs(win.tabNames or {}) do byName[n] = i end
  win.navButtons = {}
  local y = -70
  for _, spec in ipairs(NAV) do
    if spec.head then
      headerLabel(nav, spec.head, y - 4)
      y = y - 20
    else
      local i = byName[spec.tab]
      if i then
        local b = NavRow(win, nav, spec, y)
        b.tab = i
        b:SetScript("OnClick", function() win:ClickTab(i); TCF:PlaySound("click") end)
        win.navButtons[i] = b
        y = y - ROW_H
      end
    end
    if spec.tab == "Adventure" or spec.tab == "Shop" then y = y - 10 end
  end
  -- the bottom group: Achievements, the Compendium, Settings
  local H = P.H or 620
  local by = -(H - 14 - #NAV_BOTTOM * ROW_H)
  local sep2 = Tex(nav, "ARTWORK", 0, A .. "fade_both", C.line[1], C.line[2], C.line[3], 1); sep2:SetHeight(1)
  sep2:SetPoint("TOPLEFT", 12, by + 8); sep2:SetPoint("TOPRIGHT", -12, by + 8)
  for k, spec in ipairs(NAV_BOTTOM) do
    local b = NavRow(win, nav, spec, by - (k - 1) * ROW_H)
    if spec.action == "compendium" then
      b:SetScript("OnClick", function() TCF:ToggleCompendium(); TCF:PlaySound("click") end)
      win.navCompendium = b
    else
      local i = byName[spec.tab]
      b.tab = i
      b:SetScript("OnClick", function() win:ClickTab(i); TCF:PlaySound("click") end)
      if i then win.navButtons[i] = b end
    end
  end
  -- the text tabs stay (they hold which tab is chosen, and their labels carry the counts): their labels follow here
  for i, t in pairs(win.tabButtons or {}) do
    local nb = win.navButtons[i]
    if nb and t.SetText and not (win.foldedTabs and win.foldedTabs[i]) then
      local raw = t.SetText
      t.SetText = function(self, s) raw(self, s); nb:SetLabel(s) end
      local cur = t.GetText and t:GetText()
      if cur then nb:SetLabel(cur) end
    end
  end

  ------------------------------------------------ header bar over the pages
  -- (a frame only to place it by: its textures are the window's own, under every frame of the window)
  local head = CreateFrame("Frame", nil, win)
  head:SetPoint("TOPLEFT", F.navW, -2); head:SetPoint("TOPRIGHT", -2, -2); head:SetHeight(40)
  local hbg = Tex(win, "BACKGROUND", 1, A .. "metal", C.head[1], C.head[2], C.head[3], 1); hbg:SetAllPoints(head)
  local hsh = Tex(win, "BACKGROUND", 2, A .. "fade_down", 1, 1, 1, 0.025); hsh:SetAllPoints(head)
  local hl = Tex(win, "BORDER", 0, A .. "fade_both", C.gold[1], C.gold[2], C.gold[3], 0.45); hl:SetHeight(1)
  hl:SetPoint("BOTTOMLEFT", head, "BOTTOMLEFT", 0, 0); hl:SetPoint("BOTTOMRIGHT", head, "BOTTOMRIGHT", 0, 0)
  win.skinHead = head

  -- the TapCoins as a readout: a dark pill with a hairline
  local pill = CreateFrame("Frame", nil, win, TCF.UI.BT)
  if pill.SetBackdrop then
    pill:SetBackdrop(BD_HAIR); pill:SetBackdropColor(0.035, 0.037, 0.042, 1); pill:SetBackdropBorderColor(C.goldDim[1], C.goldDim[2], C.goldDim[3], 1)
  end
  pill:SetHeight(26)
  pill:SetPoint("LEFT", P.coins, "LEFT", -10, 0); pill:SetPoint("RIGHT", P.coins, "RIGHT", 10, 0)
  if pill.SetFrameLevel and win.GetFrameLevel then pill:SetFrameLevel((win:GetFrameLevel() or 1) + 2) end
  win.skinCoinPill = pill
  if P.coins then SetFont(P.coins, "coins") end
  -- the coins text must draw over the pill: reparent it to a layer above
  local over = CreateFrame("Frame", nil, win)
  over:SetAllPoints(win)
  if over.SetFrameLevel then over:SetFrameLevel((pill:GetFrameLevel() or 3) + 1) end
  if P.coins and P.coins.SetParent then P.coins:SetParent(over) end
  if P.bagLabel and P.bagLabel.SetParent then P.bagLabel:SetParent(over) end
  -- the Treasure Bag: its icon in a hairline square
  if P.bagBtn then
    local bb = P.bagBtn
    if bb.SetFrameLevel then bb:SetFrameLevel((pill:GetFrameLevel() or 3) + 1) end
    local e = Lines(bb, "OVERLAY", C.goldDim, 1, 3, 0)
    bb:SetHighlightTexture(A .. "hover_sq", "ADD")
    local hlt = bb:GetHighlightTexture(); if hlt then hlt:SetVertexColor(C.gold[1], C.gold[2], C.gold[3], 0.9) end
  end
  if P.close then
    skinClose(P.close); P.close:SetSize(26, 26)
    P.close:ClearAllPoints(); P.close:SetPoint("TOPRIGHT", -10, -9)
  end
  -- the old title (the compact header shows it); the sidebar has the name in the full window
  if P.title then
    SetFont(P.title, "logo")
    P.title:SetText(Spaced("TapCat", true) .. "  |cff" .. GOLD_HEX .. Spaced("Forever", true) .. "|r")
  end
  if P.ver then SetFont(P.ver, "tiny") end

  ------------------------------------------------ the page title over the pages
  local band = CreateFrame("Frame", nil, win)
  band:SetSize(560, 56)
  win.skinBand = band
  local acc = Solid(band, "ARTWORK", 0, C.gold, 1); acc:SetSize(3, 20); acc:SetPoint("TOPLEFT", 0, -6)
  local title = band:CreateFontString(nil, "OVERLAY", F.own.title); title:SetPoint("TOPLEFT", 14, -4); title:SetJustifyH("LEFT")
  local sub = band:CreateFontString(nil, "OVERLAY", F.own.sub); sub:SetPoint("TOPLEFT", title, "BOTTOMLEFT", 0, -5); sub:SetJustifyH("LEFT")
  sub:SetWidth(540); if sub.SetWordWrap then sub:SetWordWrap(false) end
  band.title, band.sub = title, sub

  ------------------------------------------------ header buttons: glyphs in place of the WoW icons
  local function glyph(btn, file)
    if not btn then return end
    local ic = btn.icon
    if not ic and btn.GetRegions then
      -- (the Achievements and Settings icons keep their picture in a plain ARTWORK texture)
      for _, r in ipairs({ btn:GetRegions() }) do
        if r.GetDrawLayer and r:GetObjectType() == "Texture" and r:GetDrawLayer() == "ARTWORK" then ic = r; btn.icon = r; break end
      end
    end
    if ic then ic:SetTexture(A .. file); ic:SetTexCoord(0, 1, 0, 1); ic:SetVertexColor(C.muted[1], C.muted[2], C.muted[3], 1)
      ic:ClearAllPoints(); ic:SetPoint("CENTER"); ic:SetSize(18, 18) end
    btn:SetHighlightTexture(A .. file, "ADD")
    local h = btn:GetHighlightTexture()
    if h then h:ClearAllPoints(); h:SetPoint("CENTER"); h:SetSize(18, 18); h:SetVertexColor(C.gold[1], C.gold[2], C.gold[3], 0.9) end
    if btn.arrow then btn.arrow:SetAlpha(0) end
  end
  F.glyph = glyph
  win.skinGlyph = glyph

  ------------------------------------------------ the character column: the cat on a lit stage
  F.CharacterPane(win)
end

-- the showcase: a dark stage lit from below, a soft gold glow behind the model, a floor, brackets in the corners
function F.Showcase(f, opts)
  opts = opts or {}
  local inset = opts.inset or 1
  local bg = Tex(f, "BACKGROUND", 2, A .. "grad_v", C.stage[1] * 1.6, C.stage[2] * 1.6, C.stage[3] * 1.7, 1)
  bg:SetPoint("TOPLEFT", inset, -inset); bg:SetPoint("BOTTOMRIGHT", -inset, inset)
  bg:SetTexCoord(0, 1, 1, 0)   -- lighter at the foot
  local glow = Tex(f, "BACKGROUND", 3, A .. "glow", C.gold[1], C.gold[2], C.gold[3], opts.glow or 0.22)
  glow:SetBlendMode("ADD")
  local w, h = f:GetWidth() or 100, f:GetHeight() or 100
  glow:SetSize(w * (opts.glowW or 1.1), h * (opts.glowH or 0.95)); glow:SetPoint("CENTER", f, "CENTER", 0, -(h * (opts.glowY or 0.08)))
  local floorT = Tex(f, "BACKGROUND", 4, A .. "floor", C.goldHi[1], C.goldHi[2], C.goldHi[3], opts.floor or 0.20)
  floorT:SetBlendMode("ADD")
  floorT:SetSize(w * (opts.floorW or 0.8), max(8, h * 0.16)); floorT:SetPoint("BOTTOM", f, "BOTTOM", 0, opts.floorY or (h * 0.04))
  local vig = Tex(f, "BACKGROUND", 5, A .. "vignette", 0, 0, 0, opts.vignette or 0.75)
  vig:SetPoint("TOPLEFT", inset, -inset); vig:SetPoint("BOTTOMRIGHT", -inset, inset)
  local br
  if opts.brackets ~= false then br = Brackets(f, opts.bracket or 12, C.gold, 0.95, opts.bracketInset or 3) end
  f.fgShow = { bg = bg, glow = glow, floor = floorT, vig = vig, br = br }
  return f.fgShow
end

function F.CharacterPane(win)
  local P = win.parts
  local stage = P.stage
  if not stage then return end
  -- the stage: a hairline card with a lit floor
  if stage.SetBackdrop then
    stage:SetBackdrop(BD_HAIR); stage:SetBackdropColor(C.stage[1], C.stage[2], C.stage[3], 1)
    stage:SetBackdropBorderColor(C.line[1], C.line[2], C.line[3], 1)
  end
  if stage.bg then stage.bg:Hide() end
  F.Showcase(stage, { glow = 0.55, glowY = -0.02, glowW = 1.25, glowH = 1.1, floor = 0.5, floorY = 22, floorW = 0.95, bracket = 14, vignette = 0.6 })
  -- the companion: its own little floor light in the corner
  local cm = win.companionModel
  if cm then
    local fl = Tex(stage, "BACKGROUND", 6, A .. "floor", C.goldHi[1], C.goldHi[2], C.goldHi[3], 0.28)
    fl:SetBlendMode("ADD"); fl:SetSize(86, 16); fl:SetPoint("BOTTOM", cm, "BOTTOM", 0, 2)
  end
  -- the column: a soft gold line over the stats
  local left = P.left
  if left then
    local ln = Tex(left, "ARTWORK", 0, A .. "fade_both", C.gold[1], C.gold[2], C.gold[3], 0.4); ln:SetHeight(1)
    ln:SetPoint("TOPLEFT", 12, -352); ln:SetPoint("TOPRIGHT", -12, -352)
    local st = Solid(left, "BACKGROUND", 3, { 0, 0, 0 }, 0.22)
    st:SetPoint("TOPLEFT", 6, -396); st:SetPoint("BOTTOMRIGHT", -6, 6)
  end
end

-- the page title for the tab shown
function F.UpdateBand(win, i, view)
  local band = win.skinBand
  if not band then return end
  local name = win.tabNames and win.tabNames[i] or ""
  local info = TCF.WIN_TAB_ICONS and TCF.WIN_TAB_ICONS[name]
  band.title:SetText(Spaced(name))
  band.sub:SetText((info and info[2]) or SUBTITLES[name] or "")
end

-- a tab chosen: the sidebar row lit, the title, and the page fades in
function F.OnTab(win, i, view)
  for j, b in pairs(win.navButtons or {}) do
    local on = (j == i)
    if b.selected ~= on then b.selected = on; F.NavState(b) end
  end
  F.UpdateBand(win, i, view)
  local pages = win.parts and win.parts.pages
  local page = pages and pages[view or i]
  if page and page.SetAlpha then
    page:SetAlpha(0.0)
    local d = win.skinFade
    if not d then
      d = CreateFrame("Frame", nil, win); win.skinFade = d
      d:SetScript("OnUpdate", function(s, e)
        s.t = (s.t or 0) + (e or 0)
        local k = min(1, s.t / 0.16)
        if s.page then s.page:SetAlpha(k) end
        if win.skinBand then win.skinBand:SetAlpha(0.4 + 0.6 * k) end
        if k >= 1 then s:Hide() end
      end)
    end
    d.page, d.t = page, 0
    d:Show()
  end
  TCF:SkinApply(win)
end

-- after the window's layout (UI_Window.lua ApplyLayout): the sidebar in the full and narrow windows, the header rows
function F.OnLayout(win, mode)
  local P = win.parts
  local compact = mode == "compact"
  local nav = win.skinNav
  if nav then nav:SetShown(not compact) end
  for _, t in ipairs(win.skinNavArt or {}) do t:SetShown(not compact) end
  -- the Casino (and any view over the whole window) covers the character column: it fades out under it, so its
  -- corner brackets don't show through the table's edge
  if P.left then P.left:SetAlpha((not compact and win.IsWideView and win:IsWideView()) and 0 or 1) end
  local head = win.skinHead
  if head then
    head:ClearAllPoints()
    if compact then head:SetPoint("TOPLEFT", 2, -2); head:SetPoint("TOPRIGHT", -2, -2); head:SetHeight(70)
    else head:SetPoint("TOPLEFT", F.navW, -2); head:SetPoint("TOPRIGHT", -2, -2); head:SetHeight(40) end
  end
  if P.title then P.title:SetShown(compact) end
  if P.ver then P.ver:SetShown(compact) end
  local band = win.skinBand
  if band then
    band:ClearAllPoints()
    band:SetPoint("BOTTOMLEFT", P.right, "TOPLEFT", 2, 4)
    band:SetShown(not compact)
  end
  local achB = win.tabButtons and win.TAB_ACH and win.tabButtons[win.TAB_ACH]
  local setB = win.tabButtons and win.TAB_SETTINGS and win.tabButtons[win.TAB_SETTINGS]
  local pane, lay, compIcon = win.paneButton, win.layoutButton, win.compIcon
  if not win.skinGlyphsDone then
    win.skinGlyphsDone = true
    F.glyph(pane, "i_pane"); F.glyph(lay, "i_layout"); F.glyph(compIcon, "i_compendium")
    if achB then F.glyph(achB, "i_achievements") end
    if setB then F.glyph(setB, "i_settings") end
    -- the round icons' "chosen" ring
    for _, b in ipairs({ achB, setB }) do
      if b and b.sel then b.sel:SetTexture(A .. "sel_sq"); b.sel:SetVertexColor(C.goldHi[1], C.goldHi[2], C.goldHi[3], 1) end
    end
    if lay and lay.icon then
      -- the layout button swaps its picture per layout: keep ours
      local ic = lay.icon
      local raw = ic.SetTexture
      ic.SetTexture = function(self, p) return raw(self, A .. "i_layout") end
    end
  end
  if compact then
    if achB then achB:Show() end
    if setB then setB:Show() end
  else
    -- the icons live in the sidebar; the header keeps the column and layout buttons
    if compIcon then compIcon:Hide() end
    if achB then achB:Hide() end
    if setB then setB:Hide() end
    if pane then pane:ClearAllPoints(); pane:SetPoint("TOPLEFT", win, "TOPLEFT", F.navW + 14, -10) end
    if lay then lay:ClearAllPoints(); lay:SetPoint("LEFT", pane, "RIGHT", 8, 0) end
    if P.coins then P.coins:ClearAllPoints(); P.coins:SetPoint("TOPRIGHT", win, "TOPRIGHT", -58, -14) end
    if P.bagBtn and P.coins then P.bagBtn:ClearAllPoints(); P.bagBtn:SetPoint("RIGHT", P.coins, "LEFT", -22, 0) end
    if P.bagLabel and P.bagBtn then P.bagLabel:ClearAllPoints(); P.bagLabel:SetPoint("RIGHT", P.bagBtn, "LEFT", -12, 0) end
    -- buttons other parts added to the header (in the narrow window they followed the Settings icon)
    local first = true
    for _, e in ipairs(win.headerExtras or {}) do
      if e.moved and first then
        first = false
        e.frame:ClearAllPoints(); e.frame:SetPoint("LEFT", lay, "RIGHT", 12, 0)
      end
    end
  end
  if win.skinCoinPill then win.skinCoinPill:SetShown(true) end
end

---------------------------------------------------------------- the Quests tab's Quests / Darkmoon Faire switch
function F.FaireSwitch(sw)
  local function hidePill(p) for _, t in ipairs(p and p.parts or {}) do t:Hide(); t.Show = t.Hide end end
  hidePill(sw.pill)
  local bg = Tex(sw, "BACKGROUND", 1, A .. "grad_v", C.btn[1], C.btn[2], C.btn[3], 1); bg:SetAllPoints()
  Lines(sw, "BORDER", C.line, 1)
  for _, h in ipairs(sw.halves or {}) do
    hidePill(h.lamp)
    local on = Tex(h, "BACKGROUND", 3, A .. "glow_up", C.gold[1], C.gold[2], C.gold[3], 0.35); on:SetAllPoints()
    local bar = Solid(h, "ARTWORK", 3, C.gold, 1); bar:SetPoint("BOTTOMLEFT", 0, -1); bar:SetPoint("BOTTOMRIGHT", 0, -1); bar:SetHeight(2)
    h.lamp.SetShown = function(_, v) on:SetShown(v and true or false); bar:SetShown(v and true or false) end
    h.lamp.SetLit = function() end
    SetFont(h.label, "btn")
    local raw = h.label.SetTextColor
    h.label.SetTextColor = function(self, r, g, b, a)
      if r and g and b then
        if r > 0.99 and g > 0.99 and b > 0.99 then r, g, b = C.goldHi[1], C.goldHi[2], C.goldHi[3]
        elseif b > r then r, g, b = C.muted[1], C.muted[2], C.muted[3] end
      end
      return raw(self, r, g, b, a)
    end
  end
  if sw.Update then sw:Update() end
end

---------------------------------------------------------------- compact: the round tabs become square tiles
function F.RoundTab(b, name)
  local file = F.GLYPH[name]
  if b.ring then b.ring:Hide() end
  if b.icon then b.icon:Hide() end
  if b.glow then b.glow:SetTexture(A .. "glow"); b.glow:SetVertexColor(C.gold[1], C.gold[2], C.gold[3], 1) end
  local bg = Tex(b, "BACKGROUND", 1, A .. "grad_v", C.card[1] * 1.2, C.card[2] * 1.2, C.card[3] * 1.2, 1); bg:SetAllPoints()
  local e = Lines(b, "BORDER", C.line, 1)
  local ic = Tex(b, "ARTWORK", 2, A .. (file or "i_diamond")); ic:SetSize(22, 22); ic:SetPoint("CENTER")
  local bar = Solid(b, "OVERLAY", 4, C.gold, 1); bar:SetPoint("BOTTOMLEFT", 1, 1); bar:SetPoint("BOTTOMRIGHT", -1, 1); bar:SetHeight(2)
  local br = Brackets(b, 8, C.gold, 1, 0)
  b.fg = { bg = bg, e = e, ic = ic, bar = bar, br = br }
  if b.label then SetFont(b.label, "tile") end
  function b:ShowGlow()
    local on, hv = self.selected, self.hover
    local c = on and C.goldHi or hv and C.text or C.muted
    self.fg.ic:SetVertexColor(c[1], c[2], c[3], 1)
    self.fg.bar:SetShown(on and true or false)
    for _, x in ipairs(self.fg.br) do x:SetShown(on and true or false) end
    local lc = on and C.goldDim or hv and C.lineHi or C.line
    self.fg.e:Color(lc[1], lc[2], lc[3], 1)
    if self.glow then
      if on then self.glow:SetAlpha(0.35); self.glow:Show() elseif hv then self.glow:SetAlpha(0.15); self.glow:Show() else self.glow:Hide() end
    end
    if self.label then
      local tc = on and C.goldHi or C.muted
      self.label:SetTextColor(tc[1], tc[2], tc[3])
    end
  end
  b:ShowGlow()
end

---------------------------------------------------------------- pages
-- the Casino's sign: a dark plate with the name in spaced gold capitals, no bulbs
function F.CasinoSign(sign, plate, title, bulbs)
  if plate then plate:Hide() end
  for _, b in ipairs(bulbs or {}) do b:Hide() end
  if sign.SetBackdrop then
    sign:SetBackdrop(BD_PANEL); sign:SetBackdropColor(C.panel[1], C.panel[2], C.panel[3], 1)
    sign:SetBackdropBorderColor(C.gold[1], C.gold[2], C.gold[3], 0.9)
  end
  local glow = Tex(sign, "BACKGROUND", 3, A .. "glow", C.gold[1], C.gold[2], C.gold[3], 0.16); glow:SetBlendMode("ADD")
  glow:SetSize(300, 70); glow:SetPoint("CENTER", 0, 8)
  if title then
    SetFont(title, "sign")
    title:SetText(Spaced("TapCat Casino"))
    title:SetTextColor(C.goldHi[1], C.goldHi[2], C.goldHi[3])
    local l = Tex(sign, "ARTWORK", 1, A .. "fade_right", C.gold[1], C.gold[2], C.gold[3], 0.6); l:SetHeight(1)
    l:SetPoint("LEFT", title, "RIGHT", 10, 0); l:SetPoint("RIGHT", sign, "RIGHT", -14, 0)
    local r = Tex(sign, "ARTWORK", 1, A .. "fade_right", C.gold[1], C.gold[2], C.gold[3], 0.6); r:SetHeight(1)
    r:SetTexCoord(1, 0, 0, 1)
    r:SetPoint("RIGHT", title, "LEFT", -10, 0); r:SetPoint("LEFT", sign, "LEFT", 14, 0)
  end
end

-- the fight: the zone art under a vignette, brackets in the corners, a floor light under each enemy
function F.Scene(scene)
  local vig = Tex(scene, "BACKGROUND", 4, A .. "vignette", 0, 0, 0, 0.85)
  vig:SetPoint("TOPLEFT", 2, -2); vig:SetPoint("BOTTOMRIGHT", -2, 2)
  local top = Tex(scene, "BACKGROUND", 5, A .. "fade_down", 0, 0, 0, 0.45)
  top:SetPoint("TOPLEFT", 2, -2); top:SetPoint("TOPRIGHT", -2, -2); top:SetHeight(50)
  local over = CreateFrame("Frame", nil, scene)
  over:SetAllPoints(scene)
  if over.SetFrameLevel and scene.GetFrameLevel then over:SetFrameLevel((scene:GetFrameLevel() or 1) + 30) end
  Brackets(over, 16, C.goldHi, 1, 3)
end
function F.EnemySlot(f)
  local fl = Tex(f, "BACKGROUND", 6, A .. "floor", C.goldHi[1], C.goldHi[2], C.goldHi[3], 0.30)
  fl:SetBlendMode("ADD"); fl:SetSize(140, 26); fl:SetPoint("BOTTOM", f, "BOTTOM", 0, -4)
  local sh = Tex(f, "BACKGROUND", 5, A .. "floor", 0, 0, 0, 0.65); sh:SetSize(110, 18); sh:SetPoint("BOTTOM", f, "BOTTOM", 0, 0)
  if f.name then SetFont(f.name, "btnSmall"); f.name:SetTextColor(C.text[1], C.text[2], C.text[3]) end
end
-- a framed skill bar: each ability in a hairline square
function F.AbilitySlot(b)
  local bg = Solid(b, "BACKGROUND", 0, { 0, 0, 0 }, 0.8); bg:SetPoint("TOPLEFT", -2, 2); bg:SetPoint("BOTTOMRIGHT", 2, -2)
  local e = Lines(b, "OVERLAY", C.goldDim, 1, 6, -2)
  if b.icon then b.icon:ClearAllPoints(); b.icon:SetPoint("TOPLEFT", 1, -1); b.icon:SetPoint("BOTTOMRIGHT", -1, 1) end
end
function F.AbilityBar(abar)
  local bg = Tex(abar, "BACKGROUND", 0, A .. "fade_both", 0, 0, 0, 0.7)
  bg:SetAllPoints()
  local ln = Tex(abar, "BACKGROUND", 1, A .. "fade_both", C.gold[1], C.gold[2], C.gold[3], 0.4); ln:SetHeight(1)
  ln:SetPoint("BOTTOMLEFT", 0, 0); ln:SetPoint("BOTTOMRIGHT", 0, 0)
end
-- the damage numbers: spaced-out Inter, big gold crits with an outline, a little higher than the health bars
F.float = { dy = 44, catDy = 30 }
function F.FloatText(fs, big, r, g, b)
  local raw = fs.__rawSetFontObject or fs.SetFontObject
  raw(fs, big and F.own.crit or F.own.hit)
  if big then fs:SetTextColor(1, 0.84, 0.36) else fs:SetTextColor(r, g, b) end
end
-- a profession spot's picture: the creature on a small lit stage
function F.ShowcaseBox(box)
  if box.SetBackdrop then
    box:SetBackdrop(BD_HAIR); box.__fgBd = true
    box:SetBackdropColor(C.stage[1], C.stage[2], C.stage[3], 1); box:SetBackdropBorderColor(C.line[1], C.line[2], C.line[3], 1)
  end
  F.Showcase(box, { glow = 0.24, glowY = 0.0, floorY = 3, floorW = 0.9, bracket = 8, bracketInset = 1, vignette = 0.6 })
  local acc = Solid(box, "OVERLAY", 7, C.gold, 0.9); acc:SetPoint("BOTTOMLEFT", 1, 1); acc:SetPoint("BOTTOMRIGHT", -1, 1); acc:SetHeight(1)
  box:SetHighlightTexture(A .. "hover_sq", "ADD")
  local h = box:GetHighlightTexture(); if h then h:SetVertexColor(C.gold[1], C.gold[2], C.gold[3], 0.8) end
end

TCF:RegisterSkin(F)
