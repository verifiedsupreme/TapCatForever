-- TapCatForever: the "Forged" window skin (a look test; /tcf skin forged, or Settings). A dark launcher look: charcoal and
-- gunmetal panels with a faint brushed-metal grain, thin bronze-gold hairlines with small angled corner brackets, a left
-- sidebar with icons and section headers, bold letter-spaced titles in Inter, dark buttons with a gold edge. Only the look
-- changes: every page, button and number is the same one the classic window has (Skin.lua has the hooks' contract).
-- Art: Art/skin/forged/ (tools/make_skin_forged_art.py). Fonts: Fonts/Inter*.ttf (SIL Open Font License, Fonts/OFL.txt).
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
  ink = { 0.10, 0.075, 0.035 }, cta = { 0.86, 0.68, 0.36 }, ctaEdge = { 1.0, 0.88, 0.60 },
  tabText = { 0.66, 0.65, 0.62 },
}
F.colors = C
local GOLD_HEX = "e2bf72"

-- a title in capitals with a little air between the letters (hair spaces; Inter has them, so does the client's
-- font renderer)
local HAIR = "\226\128\138"
local function Spaced(s, thin)
  s = tostring(s or ""):upper()
  -- (the game's own font, standing in while ours can't load, has no hair space: plain capitals then)
  if F.fontFallback then return s end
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
  -- a page's main action: dark text on a gold plate
  cta = { "Inter-Bold", 12, "", "ink", false }, ctaHi = { "Inter-Bold", 12, "", "ink", false },
  ctaSmall = { "Inter-Bold", 10, "", "ink", false }, ctaSmallHi = { "Inter-Bold", 10, "", "ink", false },
  ctaLarge = { "InterDisplay-Bold", 16, "", "ink", false }, ctaLargeHi = { "InterDisplay-Bold", 16, "", "ink", false },
  -- the stat card, the HUD pills, the profile card
  statLabel = { "Inter-Bold", 8, "", "muted", false }, statVal = { "InterDisplay-Bold", 15, "", "white", true },
  statValGold = { "InterDisplay-Bold", 15, "", "goldHi", true },
  listLabel = { "Inter-Medium", 10, "", "muted", false }, listVal = { "Inter-SemiBold", 10, "", "text", false },
  hud = { "InterDisplay-ExtraBold", 13, "", "white", true }, hudSub = { "Inter-Bold", 8, "", "goldHi", false },
  pill = { "Inter-Bold", 12, "", "text", true }, pillLabel = { "Inter-SemiBold", 10, "", "muted", false },
  level = { "InterDisplay-Black", 16, "", "goldHi", true }, profName = { "Inter-Bold", 11, "", "text", false },
  hit2 = { "InterDisplay-Black", 24, "OUTLINE", "white", false }, crit2 = { "InterDisplay-Black", 38, "OUTLINE", "goldHi", false },
}
F.fonts = {}      -- GameFont* name -> our font object's name (the shared Text helper and the walker use it)
F.own = {}        -- our own fonts by key

-- Whether SetFont really read the file. Clients differ in what SetFont answers (true, false, or nothing at all for a
-- file they can't read: one the client hasn't seen yet, as files added to an addon are only found after the game
-- restarts, or a broken one), so the answer only counts when it is a plain false (or an error). Otherwise the font
-- is read back: a client that has a font to give says which file it uses, and that must be the one we set (case and
-- slashes aside). Only a client that gives no font back at all (a test stand-in) is taken at its word.
local function normPath(p) return type(p) == "string" and (p:lower():gsub("/", "\\")) or nil end
local function trySetFont(f, path, size, flags, setter)
  if type(path) ~= "string" or path == "" then return false end
  local ok, r = pcall(setter or f.SetFont, f, path, size, flags)
  if not ok or r == false then return false end
  local gok, got = true, nil
  if f.GetFont then gok, got = pcall(f.GetFont, f) end
  if gok and type(got) == "string" then return normPath(got) == normPath(path) end
  return true
end
F.trySetFont = trySetFont
-- the game's own font file for a stand-in: the font object's (GameFontNormal for ours), else the client's default
local function gameFontPath(obj)
  local g = type(obj) == "string" and _G[obj] or obj
  local p = g and g.GetFont and g:GetFont()
  if type(p) == "string" and p ~= "" then return p end
  return STANDARD_TEXT_FONT or "Fonts\\FRIZQT__.TTF"
end
F.gameFontPath = gameFontPath
-- F.SetFontFile(obj, file, size, flags[, gameObj]): a font object or font string in one of our fonts (file: "Inter-Bold"
-- or a full path); when the file can't be read, the game's font (gameObj's, GameFontNormal's by default) at the same
-- size, so no text is ever blank. Returns true when our own file was read. The other Forged files use it too.
function F.SetFontFile(f, file, size, flags, gameObj)
  if not (f and f.SetFont) then return false end
  flags = flags or ""
  local path = (type(file) == "string" and file:find("\\", 1, true)) and file or (FONT .. tostring(file) .. ".ttf")
  if trySetFont(f, path, size, flags) then return true end
  F.fontFallback = true
  if not trySetFont(f, gameFontPath(gameObj or "GameFontNormal"), size, flags)
     and not trySetFont(f, STANDARD_TEXT_FONT or "Fonts\\FRIZQT__.TTF", size, flags) then
    local g = _G[gameObj or "GameFontNormal"]
    if g and f.SetFontObject then pcall(f.SetFontObject, f, g) end
  end
  return false
end
-- F.MakeFont(name, file, size, flags, colour, shadow[, gameObj]): a named font object (CreateFont) in one of our
-- fonts, with the game's font standing in when ours can't be read. Returns its name, or nil without CreateFont.
-- A new font object starts as a copy of the game's (gameObj, GameFontNormal by default): it is never without a font,
-- and a file the client can't read shows as the game's font still being there. Every Forged file makes its fonts
-- here (F.madeFonts lists them).
F.madeFonts = {}
function F.MakeFont(name, file, size, flags, colour, shadow, gameObj)
  if not CreateFont then return nil end
  local f = _G[name]
  if not f then
    f = CreateFont(name)
    if not f then return nil end
    local g = _G[gameObj or "GameFontNormal"]
    if g and f.SetFontObject then pcall(f.SetFontObject, f, g) end
    F.madeFonts[#F.madeFonts + 1] = name
  end
  F.SetFontFile(f, file, size, flags, gameObj)
  local c = (type(colour) == "table" and colour) or C[colour or "text"] or C.text
  if f.SetTextColor then f:SetTextColor(c[1], c[2], c[3]) end
  if shadow then
    if f.SetShadowColor then f:SetShadowColor(0, 0, 0, 0.9) end
    if f.SetShadowOffset then f:SetShadowOffset(1, -1) end
  elseif f.SetShadowOffset then
    f:SetShadowOffset(0, 0)
  end
  return name
end
local function makeFont(key, spec, fallback, gameObj)
  -- (a client without CreateFont, such as a test stand-in, keeps WoW's own fonts)
  return F.MakeFont("TCFForged_" .. key, spec[1], spec[2], spec[3] or "", spec[4], spec[5], gameObj) or fallback
end
-- our files couldn't be read (the client finds files added to an addon after the game restarts): the fonts made so
-- far (F.madeFonts, never a sweep of the globals) each get the game's font if one has none, and the player is told
-- once. Runs when the window is built and on a tab change; after the first time it does nothing.
function F.FixFonts()
  if not F.fontFallback or F.fontsFixed then return end
  F.fontsFixed = true
  local gp = gameFontPath("GameFontNormal")
  for _, n in ipairs(F.madeFonts) do
    local v = _G[n]
    if type(v) == "table" and v.GetFont and v.SetFont then
      local ok, p = pcall(v.GetFont, v)
      if ok and not p then trySetFont(v, gp, 12, "") end
    end
  end
  if not F.fontNoticeShown and TCF.Print then
    F.fontNoticeShown = true
    TCF:Print("The Forged look couldn't load its fonts, so it uses the game's font for now. They usually load after the game restarts.", true)
  end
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
  F.fontFallback = nil
  for k, spec in pairs(SPECS) do F.fonts[k] = makeFont(k, spec, k, k) end
  for k, spec in pairs(OWN) do F.own[k] = makeFont(k, spec, "GameFontHighlight", spec[3] == "OUTLINE" and "NumberFontNormal" or "GameFontNormal") end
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

BTN_SET.cta = { "cta", "ctaHi", "btnOff" }; BTN_SET.ctaSmall = { "ctaSmall", "ctaSmallHi", "btnSmallOff" }
BTN_SET.ctaLarge = { "ctaLarge", "ctaLargeHi", "btnLargeOff" }
local CTA_OF = { btn = "cta", btnSmall = "ctaSmall", btnLarge = "ctaLarge", btnHuge = "ctaLarge" }
-- the label's fonts for the button's size (b.fgSize) and kind: dark on gold for the main action
-- a page's main action: marked where the page makes it (TCF:SkinMark(b, "primary"), or b.tcfPrimary = true)
local function isPrimary(b)
  local m = rawget(b, "tcfMarks")
  if m and m.primary then return true end
  return rawget(b, "tcfPrimary") == true
end
local function applyFonts(b)
  local base = b.fgSize or "btn"
  local set = (isPrimary(b) and not b.fgTab and not (b.IsEnabled and not b:IsEnabled())) and CTA_OF[base] or base
  if b.fgSet == set then return end
  b.fgSet = set
  local s = BTN_SET[set] or BTN_SET.btn
  b.__rawNormalFont(b, F.own[s[1]]); b.__rawHighlightFont(b, F.own[s[2]]); b.__rawDisabledFont(b, F.own[s[3]])
end
local function buttonFonts(b, size)
  b.fgSize = size
  applyFonts(b)
end
local function edgeShown(e, top, bottom, sides)
  if not e then return end
  e[1]:SetAlpha(top and 1 or 0); e[2]:SetAlpha(bottom and 1 or 0); e[3]:SetAlpha(sides and 1 or 0); e[4]:SetAlpha(sides and 1 or 0)
end
function F.ButtonState(b)
  local on = not (b.IsEnabled and not b:IsEnabled())
  local sel, tab, cta = b.fgSelected, b.fgTab, isPrimary(b) and not b.fgTab and on
  applyFonts(b)
  local n = b.GetNormalTexture and b:GetNormalTexture()
  if n then
    if tab then
      -- a tab: no plate, a warm light rising under the chosen one
      n:SetTexture(A .. "glow_up")
      if sel then n:SetVertexColor(C.gold[1], C.gold[2], C.gold[3], 0.16) else n:SetVertexColor(1, 1, 1, 0) end
    elseif cta then
      n:SetTexture(A .. "grad_v"); n:SetVertexColor(C.cta[1], C.cta[2], C.cta[3], 1)
    else
      n:SetTexture(A .. "grad_v"); local c = sel and C.btnSel or C.btn; n:SetVertexColor(c[1], c[2], c[3], 1)
    end
  end
  if b.fgSel then b.fgSel:SetShown(sel and true or false) end
  if b.fgSheen then b.fgSheen:SetAlpha(tab and 0 or (cta and 0.35 or 1)) end
  if b.fgEdge then
    local c = tab and C.line or cta and C.ctaEdge or (sel and C.goldDim) or C.btnLine
    b.fgEdge:Color(c[1], c[2], c[3], 1)
    edgeShown(b.fgEdge, not tab, true, not tab)
    edgeShown(b.fgHoverEdge, not tab, not tab, not tab)
  end
  local fs = b.GetFontString and b:GetFontString()
  if fs and fs.SetTextColor and not (b.IsEnabled and not b:IsEnabled()) then
    local c = cta and C.ink or sel and (tab and C.white or C.goldHi) or tab and C.tabText or C.btnText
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
  b.fgSheen = sheen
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
    if set then self.fgSet = nil; buttonFonts(self, (set:gsub("Off$", ""))); F.ButtonState(self) else self.__rawNormalFont(self, f) end
  end
  b.SetHighlightFontObject = function(self, f) if not BTN_FONTS[fontName(f)] then self.__rawHighlightFont(self, f) end end
  b.SetDisabledFontObject = function(self, f) if not BTN_FONTS[fontName(f)] then self.__rawDisabledFont(self, f) end end
  buttonFonts(b, "btn")
  if b.SetPushedTextOffset then b:SetPushedTextOffset(1, -1) end
  local lock, unlock = b.LockHighlight, b.UnlockHighlight
  -- a button that is ever chosen or unchosen is one of a row of tabs (or a toggle): the underline look
  b.LockHighlight = function(self) lock(self); self.fgTab = true; self.fgSelected = true; F.ButtonState(self) end
  b.UnlockHighlight = function(self) unlock(self); self.fgTab = true; self.fgSelected = nil; F.ButtonState(self) end
  local en, dis = b.Enable, b.Disable
  b.Enable = function(self) en(self); F.ButtonState(self) end
  b.Disable = function(self) dis(self); F.ButtonState(self); local fs = self:GetFontString(); if fs then local c = C.dim; fs:SetTextColor(c[1], c[2], c[3]) end end
  b.SetEnabled = function(self, v) if v then self:Enable() else self:Disable() end end
  b.fgButton = true
end
function F.Button(parent, txt, w, h)
  local b = CreateFrame("Button", nil, parent)
  b:SetSize(w, h)
  F.StyleButton(b)
  b:SetText(txt)
  F.ButtonState(b)
  return b
end
-- TCF:SkinMark(frame, kind, on) (Skin.lua): "primary" makes a dark button the gold main action (while it is enabled),
-- "close" makes a close button our X
function F.Mark(f, kind, on)
  if kind == "primary" then
    if rawget(f, "fgButton") then f.fgSet = nil; F.ButtonState(f) end
  elseif kind == "close" and on and not rawget(f, "fgClose") then
    F.SkinClose(f)
  end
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
-- a texture's file as a lower-case path with backslashes; newer clients answer GetTexture with a file number, so the
-- path is asked for first (GetTextureFilePath), and a number is kept only when there is no path. Only ever compared
-- with the tables below: a texture we don't know is left as it is.
local function pathOf(t)
  local p = t.GetTextureFilePath and t:GetTextureFilePath()
  if type(p) ~= "string" then p = t.GetTexture and t:GetTexture() end
  if type(p) == "string" then return (p:lower():gsub("/", "\\")) end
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
  if near(r, g, b, 1, 0.72, 0.3) then return C.goldDim[1], C.goldDim[2], C.goldDim[3], a end
  return r, g, b, a
end
local function mapBg(r, g, b, a)
  if near(r, g, b, 0.06, 0.05, 0.09) or near(r, g, b, 0.05, 0.05, 0.08) or near(r, g, b, 0.05, 0.04, 0.08) then
    return C.card[1], C.card[2], C.card[3], a
  end
  -- the classic purple banners (the Cat family invite): a warm dark
  if near(r, g, b, 0.10, 0.06, 0.14) then return 0.085, 0.072, 0.050, a end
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
  if kind == "FontString" then
    F.SkinFontString(r)
    -- a profession spot's hand tool: its label sat on the row's bottom edge; the tool moves up to make room
    local pick = parent and rawget(parent, "pick")
    if pick and rawget(parent, "pickLabel") == r and pick.ClearAllPoints then
      pick:ClearAllPoints(); pick:SetPoint("RIGHT", parent, "RIGHT", -130, 6)
      r:ClearAllPoints(); r:SetPoint("TOP", pick, "BOTTOM", 0, 0); SetFont(r, "tiny")
    end
    return
  end
  if kind == "Texture" and parent and rawget(parent, "band") == r and not r.fgBand then
    -- the Shop card's quality band: white (common) drawn as a quiet grey, the colours stay
    r.fgBand = true
    local raw = r.SetColorTexture
    r.SetColorTexture = function(self, cr, cg, cb, ca)
      if cr and cr > 0.95 and cg > 0.95 and cb > 0.95 then cr, cg, cb = C.lineHi[1], C.lineHi[2], C.lineHi[3] end
      return raw(self, cr, cg, cb, ca)
    end
  end
  if kind ~= "Texture" then return end
  local p = pathOf(r)
  if not p then return end
  if CLOSE_PATHS[p] == "n" and parent and rawget(parent, "fgClose") == nil and not TCF.SkinMarked(parent, "plain")
     and parent.GetObjectType and parent:GetObjectType() == "Button" and parent.GetNormalTexture and parent:GetNormalTexture() == r then
    F.SkinClose(parent)
  elseif SEL_PATHS[p] then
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
  if not (b and b.SetNormalTexture) or rawget(b, "fgClose") then return end
  b.fgClose = true
  local n = stateTex(b, "SetNormalTexture", "GetNormalTexture", C.muted, 1, "i_close")
  local p = stateTex(b, "SetPushedTexture", "GetPushedTexture", C.gold, 1, "i_close")
  local h = stateTex(b, "SetHighlightTexture", "GetHighlightTexture", C.goldHi, 0.9, "i_close", "ADD")
  if b.SetDisabledTexture then stateTex(b, "SetDisabledTexture", "GetDisabledTexture", C.dim, 1, "i_close") end
  for _, t in ipairs({ n or false, p or false, h or false }) do
    if t and t.ClearAllPoints then t:ClearAllPoints(); t:SetPoint("CENTER"); t:SetSize(14, 14) end
  end
end
-- a close button: marked where it is made (TCF:SkinMark(b, "close")), or made from WoW's UIPanelCloseButton (its
-- click handler says so). The last guess, its picture (a path, or the file number newer clients give), is made in
-- SkinRegion, where the walker meets the picture anyway.
local function isCloseButton(b)
  if TCF.SkinMarked(b, "close") then return true end
  local oc = UIPanelCloseButton_OnClick
  local s = oc and b.GetScript and b:GetScript("OnClick")
  return s ~= nil and s == oc
end
F.SkinClose = skinClose

function F.SkinFrame(f)
  local kind = f.GetObjectType and f:GetObjectType()
  if kind == "StatusBar" then skinBar(f)
  elseif kind == "CheckButton" then skinCheck(f)
  elseif kind == "EditBox" then if rawget(f, "inputBox") or type(rawget(f, "Left")) == "table" then skinEdit(f) end
  elseif kind == "Button" and not rawget(f, "fgButton") and isCloseButton(f) then skinClose(f)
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

-- a header readout: a dark pill round an icon button and its count (the Treasure Bag, the Faire tickets). The
-- button's own round glow (something waits) becomes a gold edge and a soft pulse on the pill.
function F.HudPill(win, btn, level)
  if not btn or btn.fgPill then return btn and btn.fgPill end
  local p = CreateFrame("Frame", nil, win, TCF.UI.BT)
  if p.SetBackdrop then
    p:SetBackdrop(BD_HAIR); p:SetBackdropColor(0.035, 0.037, 0.042, 1); p:SetBackdropBorderColor(C.line[1], C.line[2], C.line[3], 1)
  end
  p:SetHeight(26)
  if p.SetFrameLevel then p:SetFrameLevel(level or ((win:GetFrameLevel() or 1) + 2)) end
  if btn.SetFrameLevel then btn:SetFrameLevel((p:GetFrameLevel() or 3) + 1) end
  btn:SetSize(20, 20)
  btn:SetHighlightTexture(A .. "hover_sq", "ADD")
  local hlt = btn:GetHighlightTexture(); if hlt then hlt:SetVertexColor(C.gold[1], C.gold[2], C.gold[3], 0.9) end
  local count = btn.count
  if not count and btn.GetRegions then
    for _, r in ipairs({ btn:GetRegions() }) do if r.GetObjectType and r:GetObjectType() == "FontString" then count = r end end
  end
  btn.fgCount = count
  if count then SetFont(count, "pill"); count:SetJustifyH("RIGHT") end
  local g = Tex(p, "BACKGROUND", -8, A .. "glow", C.gold[1], C.gold[2], C.gold[3], 0.5); g:SetBlendMode("ADD")
  g:SetPoint("TOPLEFT", -22, 16); g:SetPoint("BOTTOMRIGHT", 22, -16); g:Hide()
  local dot = Solid(p, "OVERLAY", 3, C.goldHi, 1); dot:SetSize(5, 5); dot:SetPoint("TOPRIGHT", -3, -3); dot:Hide()
  function p:SetWaiting(on)
    on = on and true or false
    g:SetShown(on); dot:SetShown(on)
    local c = on and C.gold or C.line
    ;(self.__rawBorder or self.SetBackdropBorderColor)(self, c[1], c[2], c[3], 1)
  end
  local glow = btn.glow
  if glow then
    glow:SetVertexColor(1, 1, 1, 0); glow.SetVertexColor = function() end
    local rawShown, rawShow, rawHide, rawAlpha = glow.SetShown, glow.Show, glow.Hide, glow.SetAlpha
    glow.SetShown = function(self, v) rawShown(self, v); p:SetWaiting(v) end
    glow.Show = function(self) rawShow(self); p:SetWaiting(true) end
    glow.Hide = function(self) rawHide(self); p:SetWaiting(false) end
    glow.SetAlpha = function(self, a) rawAlpha(self, a); g:SetAlpha(0.35 + (a or 0) * 0.6) end
    p:SetWaiting(glow.IsShown and glow:IsShown())
  end
  btn.fgPill = p
  return p
end
-- lay a pill out from its right edge: [icon][label][count], the pill round them
local function placePill(p, btn, label, anchor, rel, x, y)
  local count = btn.fgCount
  btn:ClearAllPoints()
  if not count then
    -- (no count to show: the icon alone, with the label before it)
    btn:SetPoint("RIGHT", anchor, rel, x - 4, y)
    if label and label:IsShown() then label:ClearAllPoints(); label:SetPoint("RIGHT", btn, "LEFT", -7, 0) end
    p:ClearAllPoints(); p:SetPoint("LEFT", (label and label:IsShown()) and label or btn, "LEFT", -4, 0); p:SetPoint("RIGHT", anchor, rel, x, y)
    return
  end
  count:ClearAllPoints(); count:SetPoint("RIGHT", anchor, rel, x - 9, y)
  local last = count
  if label and label:IsShown() then label:ClearAllPoints(); label:SetPoint("RIGHT", count, "LEFT", -7, 0); last = label end
  btn:SetPoint("RIGHT", last, "LEFT", (last == count and (count:GetText() or "") == "") and 0 or -6, 0)
  p:ClearAllPoints(); p:SetPoint("LEFT", btn, "LEFT", -4, 0); p:SetPoint("RIGHT", anchor, rel, x, y)
end
F.placePill = placePill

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
  -- the profile card over the bottom group: the level in a gold square, the class, the title, the XP
  do
    local pc = CreateFrame("Frame", nil, nav, TCF.UI.BT)
    pc:SetPoint("TOPLEFT", 12, by - 56); pc:SetPoint("TOPRIGHT", -12, by - 56); pc:SetHeight(50)
    pc:ClearAllPoints(); pc:SetPoint("BOTTOMLEFT", sep2, "TOPLEFT", 0, 12); pc:SetPoint("BOTTOMRIGHT", sep2, "TOPRIGHT", 0, 12)
    if pc.SetBackdrop then
      pc:SetBackdrop(BD_HAIR); pc:SetBackdropColor(0.055, 0.058, 0.066, 1); pc:SetBackdropBorderColor(C.line[1], C.line[2], C.line[3], 1)
    end
    local top = Tex(pc, "ARTWORK", 1, A .. "fade_both", C.gold[1], C.gold[2], C.gold[3], 0.6); top:SetHeight(1)
    top:SetPoint("TOPLEFT", 1, -1); top:SetPoint("TOPRIGHT", -1, -1)
    local lv = CreateFrame("Frame", nil, pc, TCF.UI.BT); lv:SetSize(32, 32); lv:SetPoint("LEFT", 8, 2)
    if lv.SetBackdrop then
      lv:SetBackdrop(BD_HAIR); lv:SetBackdropColor(0.14, 0.11, 0.06, 1); lv:SetBackdropBorderColor(C.gold[1], C.gold[2], C.gold[3], 1)
    end
    local lvg = Tex(lv, "ARTWORK", 0, A .. "glow_up", C.gold[1], C.gold[2], C.gold[3], 0.25); lvg:SetPoint("TOPLEFT", 1, -1); lvg:SetPoint("BOTTOMRIGHT", -1, 1)
    pc.fgLevel = lv:CreateFontString(nil, "OVERLAY", F.own.level); pc.fgLevel:SetPoint("CENTER", 0, 0)
    pc.class = pc:CreateFontString(nil, "OVERLAY", F.own.profName); pc.class:SetPoint("TOPLEFT", lv, "TOPRIGHT", 8, -2); pc.class:SetJustifyH("LEFT")
    pc.title = pc:CreateFontString(nil, "OVERLAY", F.own.tiny); pc.title:SetPoint("TOPLEFT", pc.class, "BOTTOMLEFT", 0, -3); pc.title:SetJustifyH("LEFT")
    pc.title:SetPoint("RIGHT", pc, "RIGHT", -6, 0); if pc.title.SetWordWrap then pc.title:SetWordWrap(false) end
    local xbg = Solid(pc, "ARTWORK", 0, { 0, 0, 0 }, 0.7); xbg:SetHeight(3); xbg:SetPoint("BOTTOMLEFT", 1, 1); xbg:SetPoint("BOTTOMRIGHT", -1, 1)
    pc.xp = Solid(pc, "ARTWORK", 1, C.gold, 1); pc.xp:SetHeight(3); pc.xp:SetPoint("BOTTOMLEFT", 1, 1)
    pc.xpW = (F.navW - 2 - 24) - 2
    win.skinProfile = pc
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
  -- the Treasure Bag: a pill like the coins, [bag] Treasure Bag [count]; it lights up while a chest waits
  if P.bagBtn then
    local bb = P.bagBtn
    if bb.SetFrameLevel then bb:SetFrameLevel((pill:GetFrameLevel() or 3) + 1) end
    win.skinBagPill = F.HudPill(win, bb, pill:GetFrameLevel())
  end
  if P.bagLabel then SetFont(P.bagLabel, "pillLabel") end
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
  F.FixFonts()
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
  -- the column: a soft gold line over the level, and the stats as a card
  local left = P.left
  if left then
    local ln = Tex(left, "ARTWORK", 0, A .. "fade_both", C.gold[1], C.gold[2], C.gold[3], 0.4); ln:SetHeight(1)
    ln:SetPoint("TOPLEFT", 12, -352); ln:SetPoint("TOPRIGHT", -12, -352)
  end
  F.StatCard(win)
end

-- the stats under the cat: six tiles (the fight numbers) and a short list (the counts), from the numbers the classic
-- column shows (UI.lua's "Stats" hook). The classic text stays under it, hidden; it shows again, and the card hides,
-- if the numbers ever can't be read.
local TILE_KEYS = { "Power", "DPS", "Health", "Armor", "Crit", "Item level" }
function F.StatCard(win)
  local P = win.parts
  local left, stats = P.left, P.stats
  if not (left and stats) then return end
  local card = CreateFrame("Frame", nil, left)
  card:SetPoint("TOPLEFT", 10, -400); card:SetPoint("BOTTOMRIGHT", -10, 8)
  local tiles = {}
  local TW, TH, GAP = 94, 29, 4
  for i, key in ipairs(TILE_KEYS) do
    local col, row = (i - 1) % 3, floor((i - 1) / 3)
    local t = CreateFrame("Frame", nil, card, TCF.UI.BT)
    t:SetSize(TW, TH); t:SetPoint("TOPLEFT", col * (TW + GAP), -row * (TH + GAP))
    if t.SetBackdrop then
      t:SetBackdrop(BD_HAIR); t:SetBackdropColor(0.035, 0.037, 0.043, 1); t:SetBackdropBorderColor(C.line[1], C.line[2], C.line[3], 1)
    end
    local acc = Solid(t, "ARTWORK", 1, i == 1 and C.gold or C.lineHi, i == 1 and 1 or 0.7)
    acc:SetPoint("TOPLEFT", 1, -1); acc:SetPoint("BOTTOMLEFT", 1, 1); acc:SetWidth(2)
    t.label = t:CreateFontString(nil, "OVERLAY", F.own.statLabel); t.label:SetPoint("TOPLEFT", 9, -4)
    t.label:SetText(Spaced(key, true))
    t.val = t:CreateFontString(nil, "OVERLAY", F.own[i == 1 and "statValGold" or "statVal"]); t.val:SetPoint("BOTTOMLEFT", 8, 3)
    tiles[key] = t
  end
  local list = {}
  local LY = -2 * (TH + GAP) - 3
  for i = 1, 5 do
    local r = CreateFrame("Frame", nil, card)
    r:SetHeight(15); r:SetPoint("TOPLEFT", 2, LY - (i - 1) * 15); r:SetPoint("TOPRIGHT", -2, LY - (i - 1) * 15)
    r.label = r:CreateFontString(nil, "OVERLAY", F.own.listLabel); r.label:SetPoint("LEFT", 0, 0)
    r.val = r:CreateFontString(nil, "OVERLAY", F.own.listVal); r.val:SetPoint("RIGHT", 0, 0); r.val:SetJustifyH("RIGHT")
    local ln = Tex(r, "ARTWORK", 0, A .. "fade_both", C.line[1], C.line[2], C.line[3], 0.8); ln:SetHeight(1)
    ln:SetPoint("BOTTOMLEFT", 0, 0); ln:SetPoint("BOTTOMRIGHT", 0, 0)
    if i == 5 then ln:Hide() end
    list[i] = r
  end
  card.tiles, card.list = tiles, list
  card.stats = stats
  win.skinStatCard = card
  -- (until the first numbers come, and whenever they can't be read, the classic text shows)
  card:Hide()
end
-- UI.lua, each refresh: TCF.SkinHook("Stats", win, combatStats, gearOwned, cosmeticsOwned, cosmeticsTotal)
local function statStrings(cs, nGear, n, total)
  local db = TCF.db
  local function N(v) return TCF.Commas(floor(tonumber(v) or 0)) end
  local crit = tonumber(cs.crit)
  if not crit then return nil end
  local tilesV = { Power = N(cs.power), DPS = N(cs.dps), Health = N(cs.hp), Armor = N(cs.armor),
                   Crit = string.format("%.1f%%", crit), ["Item level"] = N(cs.ilvl) }
  local daily = db.daily or {}
  local listV = {
    { "Gear owned", N(nGear) },
    { "Cosmetics", N(n) .. " / " .. N(total) },
    { "Lifetime taps", TCF.Commas(db.taps or 0) },
    { "TapCoins earned", TCF.Commas(db.coinsEarned or 0) },
    { "Daily streak", N(daily.streak) .. "   |cff8a8780best " .. N(daily.best) .. "|r" },
  }
  return tilesV, listV
end
function F.Stats(win, cs, nGear, n, total)
  local card = win and win.skinStatCard
  if not card then return end
  local ok, tilesV, listV = pcall(statStrings, cs or {}, nGear, n, total)
  if not (ok and tilesV) then
    card:Hide(); card.stats:SetAlpha(1)
    if not ok then TCF:SkinError("Stats", tilesV) end
    return
  end
  for _, k in ipairs(TILE_KEYS) do card.tiles[k].val:SetText(tilesV[k]) end
  for i, r in ipairs(card.list) do
    local e = listV[i]
    if e then r.label:SetText(e[1]); r.val:SetText(e[2]); r:Show() else r:Hide() end
  end
  card:Show(); card.stats:SetAlpha(0)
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
  F.FixFonts()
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
  -- (the page was walked just before, by the window's OnTabSelected: no second walk here)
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
  -- the Faire ticket: a pill too
  local fb = win.faireButton
  if fb and not fb.fgPill then F.HudPill(win, fb, win.skinCoinPill and win.skinCoinPill:GetFrameLevel()) end
  local bagPill, coinPill, fairePill = win.skinBagPill, win.skinCoinPill, fb and fb.fgPill
  if compact then
    if achB then achB:Show() end
    if setB then setB:Show() end
    -- two rows: [title v1.9.3] ... [coins][x], then [column][layout][achievements][settings][Compendium][Tabs] ... [ticket][bag]
    if P.coins and P.close then P.coins:ClearAllPoints(); P.coins:SetPoint("RIGHT", P.close, "LEFT", -20, -1) end
    if pane then pane:ClearAllPoints(); pane:SetPoint("TOPLEFT", win, "TOPLEFT", 16, -45) end
    if lay then lay:ClearAllPoints(); lay:SetPoint("LEFT", pane, "RIGHT", 4, 0) end
    local prevB = lay
    for _, b in ipairs({ achB, setB }) do
      if b then b:ClearAllPoints(); b:SetPoint("LEFT", prevB, "RIGHT", 4, 0); prevB = b end
    end
    if P.compBtn then P.compBtn:ClearAllPoints(); P.compBtn:SetWidth(98); P.compBtn:SetPoint("LEFT", prevB, "RIGHT", 8, 0) end
    local tog = win.compactMenuToggle
    if tog and P.compBtn then tog:ClearAllPoints(); tog:SetPoint("LEFT", P.compBtn, "RIGHT", 6, 0) end
    if bagPill and P.bagBtn then placePill(bagPill, P.bagBtn, nil, win, "TOPRIGHT", -14, -57) end
    if fairePill then placePill(fairePill, fb, nil, bagPill or win, bagPill and "LEFT" or "TOPRIGHT", bagPill and -8 or -14, bagPill and 0 or -57) end
  else
    -- the icons live in the sidebar; the header keeps the column and layout buttons
    if compIcon then compIcon:Hide() end
    if achB then achB:Hide() end
    if setB then setB:Hide() end
    if pane then pane:ClearAllPoints(); pane:SetPoint("TOPLEFT", win, "TOPLEFT", F.navW + 14, -10) end
    if lay then lay:ClearAllPoints(); lay:SetPoint("LEFT", pane, "RIGHT", 8, 0) end
    if P.coins then P.coins:ClearAllPoints(); P.coins:SetPoint("TOPRIGHT", win, "TOPRIGHT", -58, -14) end
    if bagPill and coinPill then placePill(bagPill, P.bagBtn, P.bagLabel, coinPill, "LEFT", -8, 0) end
    if fairePill and bagPill then placePill(fairePill, fb, nil, bagPill, "LEFT", -8, 0) end
    -- buttons other parts added to the header (in the narrow window they followed the Settings icon)
    local first = true
    for _, e in ipairs(win.headerExtras or {}) do
      if e.moved and first and e.frame ~= fb then
        first = false
        e.frame:ClearAllPoints(); e.frame:SetPoint("LEFT", lay, "RIGHT", 12, 0)
      end
    end
  end
  if win.skinCoinPill then win.skinCoinPill:SetShown(true) end
end

-- every refresh of the window: the sidebar's profile card
function F.OnRefresh(win)
  local pc = win and win.skinProfile
  if not pc or not (TCF.CD and TCF.db) then return end
  local ok, cd = pcall(TCF.CD, TCF)
  if not ok or not cd then return end
  pc.fgLevel:SetText(tostring(cd.level or 1))
  local cl = TCF.CLASS_BY_KEY and TCF.CLASS_BY_KEY[TCF.db.class]
  if cl then pc.class:SetText(cl.name); pc.class:SetTextColor(cl.color[1], cl.color[2], cl.color[3]) end
  local t = TCF.GetTitle and TCF:GetTitle()
  pc.title:SetText(t or ("Level " .. tostring(cd.level or 1)))
  local need = TCF.XPForLevel and TCF.XPForLevel(cd.level or 1) or 1
  local k = (TCF.IsMaxLevel and TCF:IsMaxLevel()) and 1 or min(1, max(0, (cd.xp or 0) / max(1, need)))
  pc.xp:SetWidth(max(1, pc.xpW * k))
end

---------------------------------------------------------------- the Quests tab's Quests / Darkmoon Faire switch
function F.FaireSwitch(sw)
  local function hidePill(p) for _, t in ipairs(p and p.parts or {}) do t:Hide(); t.Show = t.Hide end end
  hidePill(sw.pill)
  -- (4 higher, so 8 clear of the section title under it)
  local pt, rel, rp, x, y = sw:GetPoint(1)
  if pt and type(y) == "number" then sw:ClearAllPoints(); sw:SetPoint(pt, rel, rp, x, y + 4) end
  -- underline tabs, as the Compendium's and the Commissions' are: no box, a hairline under both, the chosen one's
  -- words white over a gold line and a faint warm light
  local base = Solid(sw, "BORDER", 1, C.line, 1); base:SetPoint("BOTTOMLEFT", 0, 0); base:SetPoint("BOTTOMRIGHT", 0, 0); base:SetHeight(1)
  for _, h in ipairs(sw.halves or {}) do
    hidePill(h.lamp)
    local on = Tex(h, "BACKGROUND", 3, A .. "glow_up", C.gold[1], C.gold[2], C.gold[3], 0.12); on:SetAllPoints()
    local bar = Solid(h, "ARTWORK", 3, C.gold, 1); bar:SetPoint("BOTTOMLEFT", 0, -1); bar:SetPoint("BOTTOMRIGHT", 0, -1); bar:SetHeight(2)
    h.lamp.SetShown = function(self, v) self.shown = v and true or false; on:SetShown(self.shown); bar:SetShown(self.shown) end
    h.lamp.SetLit = function() end
    SetFont(h.label, "btn")
    local raw = h.label.SetTextColor
    h.label.SetTextColor = function(self, r, g, b, a)
      if r and g and b then
        if r > 0.99 and g > 0.99 and b > 0.99 then r, g, b = C.white[1], C.white[2], C.white[3]
        elseif b > r then r, g, b = C.tabText[1], C.tabText[2], C.tabText[3] end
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
  -- a card round the button and its label: the icon over the name, lit from below when chosen
  local card = CreateFrame("Frame", nil, b)
  card:SetPoint("TOPLEFT", b, "TOPLEFT", -27, 1); card:SetPoint("BOTTOMRIGHT", b, "BOTTOMRIGHT", 27, -15)
  if card.SetFrameLevel and b.GetFrameLevel then card:SetFrameLevel(max(0, (b:GetFrameLevel() or 1) - 1)) end
  local bg = Tex(card, "BACKGROUND", 1, A .. "grad_v", C.card[1], C.card[2], C.card[3], 1); bg:SetAllPoints()
  local lit = Tex(card, "BACKGROUND", 2, A .. "glow_up", C.gold[1], C.gold[2], C.gold[3], 0.22); lit:SetAllPoints(); lit:SetBlendMode("ADD")
  local e = Lines(card, "BORDER", C.line, 1)
  local ic = Tex(b, "ARTWORK", 2, A .. (file or "i_diamond")); ic:SetSize(22, 22); ic:SetPoint("CENTER", 0, 2)
  local bar = Solid(card, "OVERLAY", 4, C.gold, 1); bar:SetPoint("TOPLEFT", 1, -1); bar:SetPoint("TOPRIGHT", -1, -1); bar:SetHeight(2)
  b.fg = { bg = bg, e = e, ic = ic, bar = bar, lit = lit }
  if b.label then SetFont(b.label, "tile"); b.label:ClearAllPoints(); b.label:SetPoint("TOP", b, "BOTTOM", 0, -1) end
  function b:ShowGlow()
    local on, hv = self.selected, self.hover
    local c = on and C.goldHi or hv and C.text or C.muted
    self.fg.ic:SetVertexColor(c[1], c[2], c[3], 1)
    self.fg.bar:SetShown(on and true or false)
    self.fg.lit:SetShown(on and true or false)
    local lc = on and C.goldDim or hv and C.lineHi or C.line
    self.fg.e:Color(lc[1], lc[2], lc[3], 1)
    if self.glow then self.glow:Hide() end
    if self.label then
      local tc = on and C.white or hv and C.text or C.muted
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
  -- the fight's HUD in the top right corner: the stage, a divider, and whether the cat is fighting on its own
  local hud = CreateFrame("Frame", nil, over, TCF.UI.BT)
  hud:SetSize(200, 22); hud:SetPoint("TOPRIGHT", over, "TOPRIGHT", -24, -8)
  if hud.SetBackdrop then
    hud:SetBackdrop(BD_HAIR); hud:SetBackdropColor(0.02, 0.022, 0.026, 0.85); hud:SetBackdropBorderColor(C.goldDim[1], C.goldDim[2], C.goldDim[3], 1)
  end
  local hl = Tex(hud, "ARTWORK", 1, A .. "fade_both", C.goldHi[1], C.goldHi[2], C.goldHi[3], 0.9); hl:SetHeight(1)
  hl:SetPoint("TOPLEFT", 1, -1); hl:SetPoint("TOPRIGHT", -1, -1)
  hud.fgStage = hud:CreateFontString(nil, "OVERLAY", F.own.hud); hud.fgStage:SetPoint("LEFT", 10, 0)
  local div = Solid(hud, "ARTWORK", 2, C.line, 1); div:SetSize(1, 12); div:SetPoint("LEFT", hud.fgStage, "RIGHT", 9, 0)
  hud.fgDot = Solid(hud, "OVERLAY", 2, C.good, 1); hud.fgDot:SetSize(5, 5); hud.fgDot:SetPoint("LEFT", div, "RIGHT", 9, 0)
  hud.fgText = hud:CreateFontString(nil, "OVERLAY", F.own.hudSub); hud.fgText:SetPoint("LEFT", hud.fgDot, "RIGHT", 5, 0)
  local t = 0
  local function upd(_, e)
    t = t + (e or 0)
    if t < 0.25 and hud.done then return end
    t = 0; hud.done = true
    -- the log under the fight: a dark inset, once the page has made it
    local page = scene:GetParent()
    local lt = page and rawget(page, "advLogText")
    if lt and not page.fgLogBox then
      -- (textures on the page itself, under its text)
      local bg = Solid(page, "BACKGROUND", 6, { 0.028, 0.030, 0.035 }, 0.9)
      bg:SetPoint("TOPLEFT", lt, "TOPLEFT", -8, 7); bg:SetPoint("RIGHT", scene, "RIGHT", 0, 0)
      bg:SetHeight((rawget(page, "advLogH") or 80) + 12)
      local function edge(p1, p2, w, h, c)
        local x = Solid(page, "BORDER", 6, c or C.line, 1); x:SetPoint(p1, bg, p1); x:SetPoint(p2, bg, p2)
        if w then x:SetWidth(w) else x:SetHeight(h) end
        return x
      end
      edge("TOPLEFT", "TOPRIGHT", nil, 1); edge("BOTTOMLEFT", "BOTTOMRIGHT", nil, 1); edge("TOPRIGHT", "BOTTOMRIGHT", 1)
      edge("TOPLEFT", "BOTTOMLEFT", 2, nil, C.goldDim)
      page.fgLogBox = bg
    end
    local ok, cd = pcall(TCF.CD, TCF)
    local adv = ok and cd and cd.adv
    if not adv or not adv.tier then hud:Hide(); hud.lTier = nil; return end
    local fighting = adv.active and true or false
    -- (nothing changed since the last look: nothing to redo)
    if hud.lTier == adv.tier and hud.lStage == adv.stage and hud.lOn == fighting and hud:IsShown() then return end
    hud.lTier, hud.lStage, hud.lOn = adv.tier, adv.stage, fighting
    local n = TCF.AdvStages and TCF:AdvStages(adv.tier) or 0
    local boss = (adv.stage or 0) % 2 == 0
    hud.fgStage:SetText(Spaced(boss and "Boss" or "Stage", true) .. "  " .. tostring(adv.stage or 1) .. " / " .. tostring(n))
    if boss then hud.fgStage:SetTextColor(1, 0.62, 0.30) else hud.fgStage:SetTextColor(1, 1, 1) end
    hud.fgText:SetText(Spaced(fighting and "Auto-fighting" or "Resting", true))
    local w = (tonumber(hud.fgStage:GetStringWidth() or nil) or 80) + (tonumber(hud.fgText:GetStringWidth() or nil) or 70) + 52
    hud:SetWidth(max(150, w))
    local c = fighting and C.good or C.dim
    hud.fgDot:SetColorTexture(c[1], c[2], c[3], 1)
    hud:Show()
  end
  over:SetScript("OnUpdate", upd)
  scene.fgHud = hud
end
function F.EnemySlot(f)
  local fl = Tex(f, "BACKGROUND", 6, A .. "floor", C.goldHi[1], C.goldHi[2], C.goldHi[3], 0.30)
  fl:SetBlendMode("ADD"); fl:SetSize(140, 26); fl:SetPoint("BOTTOM", f, "BOTTOM", 0, -4)
  local sh = Tex(f, "BACKGROUND", 5, A .. "floor", 0, 0, 0, 0.65); sh:SetSize(110, 18); sh:SetPoint("BOTTOM", f, "BOTTOM", 0, 0)
  if f.name then SetFont(f.name, "btnSmall"); f.name:SetTextColor(C.text[1], C.text[2], C.text[3]) end
end
-- a framed skill bar: each ability in a hairline square
function F.AbilitySlot(b)
  local bg = Solid(b, "BACKGROUND", 0, { 0, 0, 0 }, 0.8); bg:SetPoint("TOPLEFT", -1, 1); bg:SetPoint("BOTTOMRIGHT", 1, -1)
  local e = Lines(b, "OVERLAY", C.line, 1, 6, -1)
  local sh = Tex(b, "OVERLAY", 5, A .. "fade_up", 0, 0, 0, 0.45); sh:SetPoint("BOTTOMLEFT", 1, 1); sh:SetPoint("BOTTOMRIGHT", -1, 1); sh:SetHeight(9)
  if b.icon then b.icon:ClearAllPoints(); b.icon:SetPoint("TOPLEFT", 1, -1); b.icon:SetPoint("BOTTOMRIGHT", -1, 1) end
end
function F.AbilityBar(abar)
  -- a framed plate round the abilities in use (sized to them), with gold end caps
  local plate = CreateFrame("Frame", nil, abar, TCF.UI.BT)
  if plate.SetFrameLevel and abar.GetFrameLevel then plate:SetFrameLevel(max(0, (abar:GetFrameLevel() or 1))) end
  if plate.SetBackdrop then
    plate:SetBackdrop(BD_HAIR); plate:SetBackdropColor(0.03, 0.032, 0.037, 0.96); plate:SetBackdropBorderColor(C.goldDim[1], C.goldDim[2], C.goldDim[3], 1)
  end
  local top = Tex(plate, "ARTWORK", 1, A .. "fade_both", C.goldHi[1], C.goldHi[2], C.goldHi[3], 0.7); top:SetHeight(1)
  top:SetPoint("TOPLEFT", 1, -1); top:SetPoint("TOPRIGHT", -1, -1)
  local capL = Solid(plate, "ARTWORK", 2, C.gold, 1); capL:SetPoint("TOPLEFT", 1, -1); capL:SetPoint("BOTTOMLEFT", 1, 1); capL:SetWidth(3)
  local capR = Solid(plate, "ARTWORK", 2, C.gold, 1); capR:SetPoint("TOPRIGHT", -1, -1); capR:SetPoint("BOTTOMRIGHT", -1, 1); capR:SetWidth(3)
  plate:Hide()
  local function fit()
    local list = TCF.UI.advAbilityButtons or {}
    local first, last
    for _, b in ipairs(list) do if b:IsShown() then first = first or b; last = b end end
    if not first then plate:Hide(); plate.fgFirst = nil; return end
    -- (the same abilities shown: the plate already sits round them)
    if first == plate.fgFirst and last == plate.fgLast and plate:IsShown() then return end
    plate.fgFirst, plate.fgLast = first, last
    plate:ClearAllPoints(); plate:SetPoint("TOPLEFT", first, "TOPLEFT", -9, 4); plate:SetPoint("BOTTOMRIGHT", last, "BOTTOMRIGHT", 9, -4)
    plate:Show()
  end
  local t = 1
  local d = CreateFrame("Frame", nil, abar)
  d:SetScript("OnUpdate", function(_, e) t = t + (e or 0); if t >= 0.3 then t = 0; fit() end end)
  abar.fgFit = fit
end
-- the damage numbers: spaced-out Inter, big gold crits with an outline, a little higher than the health bars
F.float = { dy = 44, catDy = 30 }
function F.FloatText(fs, big, r, g, b)
  local raw = fs.__rawSetFontObject or fs.SetFontObject
  raw(fs, big and F.own.crit2 or F.own.hit2)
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
