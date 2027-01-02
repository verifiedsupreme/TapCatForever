-- TapCatForever: the Forged look on the game pages (the Casino's games, Party Games, the Darkmoon Faire side and
-- the mine). The game art itself stays as it is (the cards, the reels and the slot machine, the chess pieces, the
-- arenas, the carnival, the mine tiles and every cat); what is around it takes the Forged look: the rooms and the
-- table rims in gunmetal with a thin gold inlay, the panels, the buttons, the fonts and the headers.
--
-- Nothing here runs in the classic look: the Forged skin's Activate (Skin_forged.lua, once, when the window is first
-- built in Forged) calls G.Install, which wraps the game pages' builders so each one is restyled once, right after
-- it is built. Nothing is restyled every frame and nothing here has an OnUpdate.
-- Art: Art/skin/forged/games/ (tools/make_skin_forged_games_art.py).
local ADDON, TCF = ...

local F = TCF.SKINS and TCF.SKINS.forged
if not F then return end
local G = {}
F.games = G
local A = F.A
local GA = A .. "games\\"
local FONT = "Interface\\AddOns\\TapCatForever\\Fonts\\"
local C = F.colors
local floor, max, min = math.floor, math.max, math.min
G.errors = {}

-- a restyle that fails leaves the page as it was built (the error goes to the client's error handler)
local function safe(fn, ...)
  local ok, err = pcall(fn, ...)
  if not ok then
    G.errors[#G.errors + 1] = tostring(err)
    if TCF.SkinError then TCF:SkinError("games", err)
    else local h = geterrorhandler and geterrorhandler(); if h then pcall(h, err) end end
  end
end
G.safe = safe

---------------------------------------------------------------- small helpers
local function pathOf(t)
  local p = t and t.GetTexture and t:GetTexture()
  if type(p) == "string" then return (p:lower():gsub("/", "\\")) end
  return nil
end
-- true when texture t shows the addon file that ends in suffix ("casino\\room")
local function isArt(t, suffix)
  local p = pathOf(t)
  return p ~= nil and p:sub(-#suffix) == suffix
end
local function regions(f)
  if not (f and f.GetRegions) then return {} end
  return { f:GetRegions() }
end
local function children(f)
  if not (f and f.GetChildren) then return {} end
  return { f:GetChildren() }
end
local function layerOf(t)
  if not t.GetDrawLayer then return nil, 0 end
  local l, s = t:GetDrawLayer()
  return l, s or 0
end
-- a new file on a texture, keeping its tex coords (a new file resets them)
local function retex(t, path)
  if not t then return end
  local c = t.GetTexCoord and { t:GetTexCoord() }
  t:SetTexture(path)
  if c and #c >= 8 then t:SetTexCoord(c[1], c[2], c[3], c[4], c[5], c[6], c[7], c[8]) end
end
G.retex = retex
local function near(a, b, eps) return a and b and math.abs(a - b) < (eps or 1.5) end
-- four 1 px lines round a region (a texture, or a frame) of parent
local function LinesOn(parent, r, c, a, layer, sub)
  local t = {}
  local function one(p1, p2, horiz)
    local x = parent:CreateTexture(nil, layer or "BORDER", nil, sub or 0)
    x:SetColorTexture(c[1], c[2], c[3], a or 1)
    x:SetPoint(p1, r, p1); x:SetPoint(p2, r, p2)
    if horiz then x:SetHeight(1) else x:SetWidth(1) end
    t[#t + 1] = x
    return x
  end
  one("TOPLEFT", "TOPRIGHT", true); one("BOTTOMLEFT", "BOTTOMRIGHT", true)
  one("TOPLEFT", "BOTTOMLEFT", false); one("TOPRIGHT", "BOTTOMRIGHT", false)
  return t
end
-- a gold hairline along the top of region r that fades out at both ends
local function TopAccent(parent, r, a, layer)
  local x = parent:CreateTexture(nil, layer or "BORDER", nil, 2)
  x:SetTexture(A .. "fade_both"); x:SetVertexColor(C.gold[1], C.gold[2], C.gold[3], a or 0.6)
  x:SetPoint("TOPLEFT", r, "TOPLEFT", 1, 0); x:SetPoint("TOPRIGHT", r, "TOPRIGHT", -1, 0); x:SetHeight(1)
  return x
end
-- a dark card fill on a texture that was a tinted fill, with a hairline and a gold top accent
local function Card(parent, t, alpha, accent)
  if not t then return end
  t:SetColorTexture(C.panel[1], C.panel[2], C.panel[3], alpha or 0.92)
  if not t.fgLines then
    t.fgLines = LinesOn(parent, t, C.line, 1, "BORDER", 1)
    if accent ~= false then t.fgAccent = TopAccent(parent, t, 0.7) end
  end
end
G.Card = Card

-- the client's fonts in the page's own SetFont calls (Friz Quadrata, Morpheus) drawn in Inter, for every font string
-- under root (once each; later SetFont calls on them follow)
local FONT_MAP = {
  ["fonts\\frizqt__.ttf"] = "Inter-Medium", ["fonts\\morpheus.ttf"] = "InterDisplay-Bold",
  ["fonts\\skurri.ttf"] = "InterDisplay-ExtraBold",
}
local function mapFont(path, size, flags)
  -- (our files can't be read this session: the page keeps the game's fonts it asked for)
  if F.fontFallback then return path, size, flags end
  local p = type(path) == "string" and path:lower():gsub("/", "\\") or nil
  local std = STANDARD_TEXT_FONT and STANDARD_TEXT_FONT:lower():gsub("/", "\\")
  local to = p and (FONT_MAP[p] or (p == std and "Inter-Medium") or nil)
  if not to then return path, size, flags end
  -- (a big outlined number reads better in the bold cut, and THICKOUTLINE is heavy next to Inter)
  if to == "Inter-Medium" and size and size >= 16 then to = "InterDisplay-Bold" end
  if flags == "THICKOUTLINE" then flags = "OUTLINE" end
  return FONT .. to .. ".ttf", size, flags
end
G.mapFont = mapFont
-- the page's font in ours; when our file can't be read, the one the page asked for (never a failed SetFont)
local function setMapped(fs, raw, path, size, flags)
  local np, ns, nf = mapFont(path, size, flags)
  if np ~= path or nf ~= flags then
    if F.trySetFont(fs, np, ns, nf, raw) then return true end
    if np ~= path then F.fontFallback = true end
  end
  return raw(fs, path, size, flags)
end
local function fontString(fs)
  if fs.__fgFont then return end
  fs.__fgFont = true
  local raw = fs.SetFont
  if not raw then return end
  fs.SetFont = function(self, path, size, flags) return setMapped(self, raw, path, size, flags) end
  local p, s, fl = fs:GetFont()
  if p then
    local np, _, nf = mapFont(p, s, fl)
    if np ~= p or nf ~= fl then setMapped(fs, raw, p, s, fl) end
  end
end
function G.Fonts(root, depth)
  depth = depth or 0
  if not root or depth > 30 then return end
  for _, r in ipairs(regions(root)) do
    if r.GetObjectType and r:GetObjectType() == "FontString" then fontString(r) end
  end
  for _, k in ipairs(children(root)) do G.Fonts(k, depth + 1) end
end

-- wraps owner[key] (a function) so after(result...) runs after it (once per build); nothing happens when it is missing
local function after(owner, key, fn)
  local orig = owner and owner[key]
  if type(orig) ~= "function" or (owner.__fgWrapped and owner.__fgWrapped[key]) then return end
  owner.__fgWrapped = owner.__fgWrapped or {}
  owner.__fgWrapped[key] = true
  owner[key] = function(...)
    local r = { orig(...) }
    safe(fn, r, ...)
    return unpack(r)
  end
end
G.after = after

---------------------------------------------------------------- the Casino
-- the slot machine's room: a dark stage with a warm light on the machine; the pay table on a Forged card
function G.Slots(box)
  if not box then return end
  for _, r in ipairs(regions(box)) do
    if r.GetObjectType and r:GetObjectType() == "Texture" then
      local l, s = layerOf(r)
      if isArt(r, "casino\\room") then retex(r, GA .. "room")
      elseif l == "BACKGROUND" and s == 2 and near(r:GetWidth(), 408) and near(r:GetHeight(), 444) then Card(box, r, 0.9) end
    elseif r.GetObjectType and r:GetObjectType() == "FontString" then
      -- the lavender note under the pay table
      local cr, cg, cb = r:GetTextColor()
      if cr and cb and cb > cr + 0.08 and cb > 0.8 then r:SetTextColor(C.muted[1], C.muted[2], C.muted[3]) end
    end
  end
end
-- the blackjack table: the gunmetal rim and the dark green cloth
function G.Blackjack(box)
  for _, r in ipairs(regions(box)) do
    if isArt(r, "casino\\felt") then retex(r, GA .. "felt") end
  end
end
-- Solitaire: the rim, the side board and the Daily Deal box (the cloth keeps the felt the player picked)
function G.Solitaire(V)
  if not V then return end
  for _, t in ipairs(V.felt or {}) do retex(t, GA .. "sol_felt") end
  -- (the full table: the Forged rail is deeper at the top, so the card rows start 16 lower, inside it; the
  -- columns still end above the bottom, which only brings long columns a little closer together. Once: the
  -- layout is the same table the view reads every time it lays the cards out)
  local lay = TCF.SOL_LAYOUTS and TCF.SOL_LAYOUTS.full
  if lay and not lay.fgShift then
    lay.fgShift = true
    lay.topY, lay.tabY = lay.topY + 16, lay.tabY + 16
    -- (cards laid out already move at once)
    if V.Render and V.st then pcall(V.Render, V, 0) end
  end
  local side = V.side
  if side then
    for _, r in ipairs(regions(side)) do
      local l = layerOf(r)
      if l == "BACKGROUND" and r.GetObjectType and r:GetObjectType() == "Texture" and not pathOf(r) then Card(side, r, 1) end
    end
    for _, k in ipairs(children(side)) do
      -- the Daily Deal box (216 x 120): a card with a gold top edge
      if near(k:GetWidth(), 216) and near(k:GetHeight(), 120) then
        for _, r in ipairs(regions(k)) do
          local l = layerOf(r)
          if r.GetObjectType and r:GetObjectType() == "Texture" then
            if l == "BACKGROUND" then r:SetColorTexture(C.card[1], C.card[2], C.card[3], 0.95); if not r.fgLines then r.fgLines = LinesOn(k, r, C.line, 1, "BORDER", 1) end
            elseif l == "BORDER" and near(r:GetHeight(), 2) then r:SetHeight(1); r:SetColorTexture(C.gold[1], C.gold[2], C.gold[3], 0.9) end
          end
        end
      end
    end
  end
  -- the Collection and the mode chooser: the purple-black fills in the Forged panel colour
  for _, k in ipairs(children(V.box)) do
    for _, r in ipairs(regions(k)) do
      if r.GetObjectType and r:GetObjectType() == "Texture" and not pathOf(r) then
        local l, s = layerOf(r)
        if l == "BACKGROUND" and (near(k:GetWidth(), 460) or near(k:GetWidth(), 854)) then r:SetColorTexture(C.panel[1], C.panel[2], C.panel[3], 1) end
      end
    end
  end
end

-- the death roll and rock paper scissors arena: the arena art stays, framed; the plate, the "?" badge, the floor strip
function G.Arena(v)
  if not (v and v.scene) or v.fgDone then return end
  v.fgDone = true
  local scene = v.scene
  if v.plate then v.plate:SetTexture(GA .. "plate") end
  if v.help then
    if v.help.tex then v.help.tex:SetTexture(GA .. "help") end
    if v.help.SetHighlightTexture then
      v.help:SetHighlightTexture(GA .. "help", "ADD")
      local h = v.help:GetHighlightTexture(); if h then h:SetAlpha(0.35) end
    end
  end
  for _, r in ipairs(regions(scene)) do
    local l = layerOf(r)
    if r.GetObjectType and r:GetObjectType() == "Texture" and l == "BORDER" and not pathOf(r) and (r:GetHeight() or 0) > 30 then
      -- the floor strip under the names and the rules: a dark band with a gold hairline on top
      r:SetColorTexture(0.03, 0.032, 0.036, 0.62)
      local line = scene:CreateTexture(nil, "BORDER", nil, 2)
      line:SetTexture(A .. "fade_both"); line:SetVertexColor(C.gold[1], C.gold[2], C.gold[3], 0.5); line:SetHeight(1)
      line:SetPoint("BOTTOMLEFT", r, "TOPLEFT", 30, 0); line:SetPoint("BOTTOMRIGHT", r, "TOPRIGHT", -30, 0)
    end
  end
  -- the arena under a soft vignette, with gold brackets in its corners
  local vig = scene:CreateTexture(nil, "BORDER", nil, -1)
  vig:SetTexture(A .. "vignette"); vig:SetAllPoints(scene); vig:SetVertexColor(1, 1, 1, 0.75)
  local frame = CreateFrame("Frame", nil, scene)
  frame:SetAllPoints(scene)
  if frame.SetFrameLevel and scene.GetFrameLevel then frame:SetFrameLevel((scene:GetFrameLevel() or 1) + 1) end
  F.Brackets(frame, 14, C.gold, 0.9, 1, "OVERLAY")
  LinesOn(frame, frame, C.line, 1, "OVERLAY", 0)
  -- the How to play box and the numbers: the Forged gold and Inter
  if v.how and v.how.SetBackdropBorderColor then
    local raw = v.how.__rawBorder or v.how.SetBackdropBorderColor
    raw(v.how, C.gold[1], C.gold[2], C.gold[3], 0.9)
  end
  if v.rangeNum then F.SetFontFile(v.rangeNum, FONT .. "InterDisplay-ExtraBold.ttf", 34, "OUTLINE"); v.rangeNum:SetShadowOffset(0, -2) end
  if v.rangeCap then F.SetFont(v.rangeCap, "btn"); v.rangeCap:SetTextColor(C.goldHi[1], C.goldHi[2], C.goldHi[3]) end
  G.Fonts(scene)
end

-- chess: the move and selection marks in gold (the pieces and the red check stay), the side in Forged panels
local GOLD_MARK = { 0.86, 0.68, 0.36 }
function G.Chess(V)
  if not V or V.fgDone then return end
  V.fgDone = true
  if V.lastA then V.lastA:SetColorTexture(GOLD_MARK[1], GOLD_MARK[2], GOLD_MARK[3], 0.28) end
  if V.lastB then V.lastB:SetColorTexture(GOLD_MARK[1], GOLD_MARK[2], GOLD_MARK[3], 0.28) end
  if V.selTex then V.selTex:SetColorTexture(C.goldHi[1], C.goldHi[2], C.goldHi[3], 0.62) end
  -- (white marks, tinted: a gold dot for a move, a gold ring round a piece it can take)
  for _, t in ipairs(V.dots or {}) do t:SetTexture(GA .. "dot"); t:SetVertexColor(0.70, 0.54, 0.26, 0.85) end
  for _, t in ipairs(V.rings or {}) do t:SetTexture(GA .. "ring"); t:SetVertexColor(C.goldHi[1], C.goldHi[2], C.goldHi[3], 0.95) end
  -- the move list's last move: a gold light fading to the right, with a gold mark on its left
  for _, s in ipairs({ V.sideFull, V.sideCompact }) do
    for _, r in ipairs(s and s.rows or {}) do
      if r.hl then
        r.hl:SetTexture(A .. "fade_right"); r.hl:SetVertexColor(C.gold[1], C.gold[2], C.gold[3], 0.42)
        local bar = s.list:CreateTexture(nil, "BORDER", nil, 1)
        bar:SetColorTexture(C.goldHi[1], C.goldHi[2], C.goldHi[3], 1); bar:SetWidth(2)
        bar:SetPoint("TOPLEFT", r.hl, "TOPLEFT"); bar:SetPoint("BOTTOMLEFT", r.hl, "BOTTOMLEFT")
        local show, hide = r.hl.Show, r.hl.Hide
        r.hl.Show = function(self) show(self); bar:Show() end
        r.hl.Hide = function(self) hide(self); bar:Hide() end
        r.hl.SetShown = function(self, on) if on then self:Show() else self:Hide() end end
        if r.hl:IsShown() then bar:Show() else bar:Hide() end
      end
    end
  end
  -- the banner and the promotion picker
  for _, f in ipairs({ V.banner, V.promo }) do
    if f and f.SetBackdropColor then
      local bg, bd = f.__rawBg or f.SetBackdropColor, f.__rawBorder or f.SetBackdropBorderColor
      bg(f, C.panel[1], C.panel[2], C.panel[3], 0.97); bd(f, C.gold[1], C.gold[2], C.gold[3], 0.95)
    end
  end
  if V.promo then for _, b in ipairs(V.promo.btns or {}) do if b.hl then b.hl:SetColorTexture(C.gold[1], C.gold[2], C.gold[3], 0.22) end end end
  -- the New game panel: the dark cover and the panel's fill in the Forged neutrals, the chosen level in gold
  if V.cover and V.cover.fill then V.cover.fill:SetColorTexture(0.03, 0.032, 0.036, 0.88) end
  if V.setup and V.setup.fill then V.setup.fill:SetColorTexture(C.panel[1], C.panel[2], C.panel[3], 1) end
  local cpu = V.setup and V.setup.pages and V.setup.pages.cpu
  for _, b in ipairs(cpu and cpu.rows or {}) do
    if b.sel then
      b.sel:SetTexture(A .. "fade_right"); b.sel:SetVertexColor(C.gold[1], C.gold[2], C.gold[3], 0.40)
      local bar = b:CreateTexture(nil, "BORDER", nil, 1)
      bar:SetColorTexture(C.goldHi[1], C.goldHi[2], C.goldHi[3], 1); bar:SetWidth(2)
      bar:SetPoint("TOPLEFT"); bar:SetPoint("BOTTOMLEFT")
      local show, hide = b.sel.Show, b.sel.Hide
      b.sel.Show = function(self) show(self); bar:Show() end
      b.sel.Hide = function(self) hide(self); bar:Hide() end
      b.sel.SetShown = function(self, on) if on then self:Show() else self:Hide() end end
      if b.sel:IsShown() then bar:Show() else bar:Hide() end
    end
    if b.bg then b.bg:SetColorTexture(1, 1, 1, 0.035) end
  end
  G.Fonts(V.root)
end

function G.Casino(cv)
  if not cv or cv.fgGames then return end
  cv.fgGames = true
  -- the two lines over the games: a little lower, clear of the panel's top edge, and a little closer together
  if cv.limits and cv.stats then
    cv.limits:ClearAllPoints(); cv.limits:SetPoint("TOPLEFT", 346, -8)
    cv.stats:ClearAllPoints(); cv.stats:SetPoint("TOPLEFT", 346, -20)
  end
  G.Slots(cv.slotsBox)
  G.Blackjack(cv.bjBox)
  G.Solitaire(cv.sol)
  local DRU = TCF.DR and TCF.DR.UI
  for _, v in ipairs(DRU and DRU.views or {}) do G.Arena(v) end
  G.Chess(cv.chess)
  G.Fonts(cv)
end

---------------------------------------------------------------- the Darkmoon Faire side: the night pieces in Forged
-- (UI_FaireNight.lua's N: the pieces keep their API; their faces change)
local function nightFont(kind, size)
  if kind == "title" then return FONT .. "InterDisplay-Bold.ttf", size or 15, "" end
  if kind == "bold" then return FONT .. "Inter-Bold.ttf", size or 12, "" end
  return FONT .. "Inter-Medium.ttf", size or 11, ""
end
function G.Night(N)
  if not N or N.fgDone then return end
  N.fgDone = true
  N.CREAM = { C.text[1], C.text[2], C.text[3] }
  N.GOLD = { C.goldHi[1], C.goldHi[2], C.goldHi[3] }
  N.LAV = { C.muted[1], C.muted[2], C.muted[3] }
  N.WARM = { C.goldHi[1], C.goldHi[2], C.goldHi[3] }
  N.INK = { 0, 0, 0 }
  N.BROWN = { C.ink[1], C.ink[2], C.ink[3] }
  N.GREY_INK = { C.dim[1], C.dim[2], C.dim[3] }
  N.GREY_LAV = { C.dim[1], C.dim[2], C.dim[3] }
  function N.Font(fs, kind, size)
    if not (fs and fs.SetFont) then return fs end
    F.SetFontFile(fs, nightFont(kind, size))
    if fs.SetShadowOffset then fs:SetShadowOffset(1, -1) end
    if fs.SetShadowColor then fs:SetShadowColor(0, 0, 0, 0.9) end
    return fs
  end
  -- the sky: the Forged page, with a faint violet light along the top for the Faire
  local sky = N.Sky
  function N.Sky(f, inset)
    local s = sky(f, inset)
    s:SetTexture(A .. "metal"); s:SetVertexColor(C.win[1], C.win[2], C.win[3], 1)
    if s.SetHorizTile then s:SetHorizTile(true); s:SetVertTile(true) end
    local g = f:CreateTexture(nil, "BACKGROUND", nil, -7)
    g:SetTexture(A .. "glow_up"); g:SetTexCoord(0, 1, 1, 0)
    g:SetVertexColor(0.42, 0.28, 0.62, 0.16)
    g:SetPoint("TOPLEFT", s, "TOPLEFT"); g:SetPoint("TOPRIGHT", s, "TOPRIGHT"); g:SetHeight(120)
    return s
  end
  -- the string lights: none (the strip keeps its API, drawn clear)
  local lights = N.Lights
  function N.Lights(...)
    local st = lights(...)
    for _, l in ipairs(st.segs or {}) do l:SetTexture(A .. "white"); l:SetVertexColor(1, 1, 1, 0) end
    return st
  end
  -- the velvet panels: Forged cards (a hairline, a gold top accent); their tints only warm the dark a little
  local plush = N.Plush
  function N.Plush(parent, w, h, opts)
    local f = plush(parent, w, h, opts)
    for _, x in ipairs(f.pieces or {}) do retex(x, A .. "white") end
    for _, s in ipairs(f.st or {}) do s.t:Hide(); s.t.Show = s.t.Hide end
    local rawTint = f.SetTint
    function f:SetTint(r, g, b, a)
      r, g, b = r or 1, g or 1, b or 1
      local k = 0.06
      return rawTint(self, C.card[1] * (1 - k) + r * k * 0.5, C.card[2] * (1 - k) + g * k * 0.5, C.card[3] * (1 - k) + b * k * 0.5, self.fgOpaque and 1 or (a or 1) * 0.94)
    end
    f:SetTint(1, 1, 1, 1)
    if opts and opts.tint then f:SetTint(opts.tint[1], opts.tint[2], opts.tint[3], opts.tint[4]) end
    f.fgLines = LinesOn(f, f, C.line, 1, "BORDER", 1)
    f.fgAccent = TopAccent(f, f, 0.6)
    if f.glow then f.glow:SetVertexColor(C.gold[1], C.gold[2], C.gold[3]); f.glow:SetAlpha(0.12) end
    return f
  end
  -- the wooden signs: a title in spaced gold capitals between two fading hairlines
  local sign = N.Sign
  function N.Sign(parent, text, w, size)
    local s = sign(parent, text, w, size)
    if s.wood then s.wood:Hide() end
    local lbl = s.label
    F.SetFontFile(lbl, FONT .. "InterDisplay-ExtraBold.ttf", min(15, (size or 15)), "")
    lbl:SetTextColor(C.goldHi[1], C.goldHi[2], C.goldHi[3])
    lbl:ClearAllPoints(); lbl:SetPoint("CENTER", 0, 0)
    local function setText(self, t) self.label:SetText(F.Spaced(t, true)) end
    s.SetText = setText
    s:SetText(text)
    for i = 1, 2 do
      local l = s:CreateTexture(nil, "ARTWORK", nil, 1)
      l:SetTexture(A .. "fade_right"); l:SetVertexColor(C.gold[1], C.gold[2], C.gold[3], 0.6); l:SetHeight(1)
      if i == 1 then l:SetPoint("LEFT", lbl, "RIGHT", 8, 0); l:SetPoint("RIGHT", s, "RIGHT", 0, 0)
      else l:SetTexCoord(1, 0, 0, 1); l:SetPoint("RIGHT", lbl, "LEFT", -8, 0); l:SetPoint("LEFT", s, "LEFT", 0, 0) end
    end
    return s
  end
  -- the lantern buttons: amber is the page's main action (a gold plate, dark words), plum a dark button
  local button = N.Button
  function N.Button(parent, text, w, h, kind, onClick, size)
    local b = button(parent, text, w, h, kind, onClick, size)
    local gold = b.kind ~= "plum"
    for _, x in ipairs(b.parts or {}) do retex(x, GA .. (gold and "btn_gold" or "btn_dark")) end
    local e = LinesOn(b, b, gold and C.ctaEdge or C.btnLine, 1, "OVERLAY", 0)
    b.fgEdge = e
    local lsize = size or (h >= 30 and 14 or 12)
    F.SetFontFile(b.label, FONT .. (h >= 30 and "InterDisplay-Bold.ttf" or "Inter-Bold.ttf"), lsize, "")
    b.label:SetShadowOffset(gold and 0 or 1, gold and 0 or -1)
    b.textCol = gold and { C.ink[1], C.ink[2], C.ink[3] } or { C.btnText[1], C.btnText[2], C.btnText[3] }
    b.label:SetTextColor(b.textCol[1], b.textCol[2], b.textCol[3])
    b.labelY = 0; b.label:SetPoint("CENTER", b.labelX or 0, 0)
    local hl = b.GetHighlightTexture and b:GetHighlightTexture()
    if hl then
      hl:SetTexture(A .. "glow_up"); hl:ClearAllPoints(); hl:SetPoint("TOPLEFT", 1, -1); hl:SetPoint("BOTTOMRIGHT", -1, 1)
      hl:SetVertexColor(C.gold[1], C.gold[2], C.gold[3], 1); hl:SetAlpha(gold and 0.3 or 0.22)
    end
    -- the hover edge
    local he = LinesOn(b, b, C.goldHi, 0.95, "HIGHLIGHT", 1)
    b.fgHoverEdge = he
    return b
  end
  -- a greyed button keeps a dark plain face
  local enable = N.Enable
  function N.Enable(b, on)
    enable(b, on)
    if b.fgEdge then
      local c = (on and b.kind ~= "plum") and C.ctaEdge or C.btnLine
      for _, x in ipairs(b.fgEdge) do x:SetColorTexture(c[1], c[2], c[3], 1) end
    end
    if b.parts and b.kind ~= "plum" then
      for _, x in ipairs(b.parts) do retex(x, GA .. (on and "btn_gold" or "btn_dark")); x:SetDesaturated(false); x:SetAlpha(1) end
    end
  end
  -- the counter pills: dark, a gold edge when lit
  local pill = N.Pill
  function N.Pill(parent, w, h, layer, sub)
    local p = pill(parent, w, h, layer, sub)
    for _, x in ipairs(p.parts or {}) do x:SetTexture(GA .. "pill") end
    p:SetLit(p.lit)
    return p
  end
end

-- the Faire view once built: the fonts of what UI_Faire.lua and the Ticket Booth set themselves
function G.Faire(v)
  if not v then return end
  G.Fonts(v)
  -- the popups over the page (the odds, Lhara's curios, your cards): solid, so the page under them doesn't show
  for _, pp in pairs(v.popups or {}) do
    if pp.SetTint then pp.fgOpaque = true; pp:SetTint(0.86, 0.8, 0.94, 1) end
  end
end

---------------------------------------------------------------- the takeovers (the mine): the sign and the fonts
function G.Takeover(cv)
  if not cv or cv.fgDone then return end
  cv.fgDone = true
  local sign = cv.sign
  if sign and sign.SetBackdrop then
    sign:SetBackdrop(F.backdrops.panel)
    sign:SetBackdropColor(C.panel[1], C.panel[2], C.panel[3], 1)
    sign:SetBackdropBorderColor(C.gold[1], C.gold[2], C.gold[3], 0.9)
    local glow = sign:CreateTexture(nil, "BACKGROUND", nil, 3)
    glow:SetTexture(A .. "glow"); glow:SetBlendMode("ADD"); glow:SetVertexColor(C.gold[1], C.gold[2], C.gold[3], 0.12)
    glow:SetSize(300, 70); glow:SetPoint("CENTER", 0, 8)
  end
  if sign and sign.title then
    local _, size = sign.title:GetFont()
    F.SetFontFile(sign.title, FONT .. "InterDisplay-Bold.ttf", min(16, size or 15), "")
    sign.title:SetTextColor(C.goldHi[1], C.goldHi[2], C.goldHi[3])
  end
  if sign and sign.sub then F.SetFont(sign.sub, "sub"); sign.sub:SetTextColor(C.text[1], C.text[2], C.text[3]) end
  G.Fonts(cv)
  -- what the view builds later (its panels, popups): their fonts when it shows
  if cv.HookScript then cv:HookScript("OnShow", function(self) G.Fonts(self) end) end
end

-- the mine's "How the mine works" panel: solid (the mine didn't quite hide under it) and a little air between the lines
function G.MineHow(v)
  local H = v and v.how
  if not H or H.fgDone then return end
  H.fgDone = true
  local f = H.frame
  for _, r in ipairs(regions(f)) do
    if layerOf(r) == "BACKGROUND" and r.GetObjectType and r:GetObjectType() == "Texture" and not pathOf(r) then
      r:SetColorTexture(C.panel[1], C.panel[2], C.panel[3], 1)
    end
  end
  for _, p in ipairs(H.parts or {}) do
    if p.text and p.text.SetSpacing then p.text:SetSpacing(2) end
  end
end

---------------------------------------------------------------- install (Forged only, once, when the window is built)
function G.Install()
  if G.installed then return end
  G.installed = true
  local U = TCF.UI
  if not U then return end
  G.Night(U.Night)
  if U.Builders then after(U.Builders, "casino", function() G.Casino(TCF.casinoView) end) end
  after(U, "FaireView", function(r) G.Faire(r[1]) end)
  if U.MK then after(U.MK, "Takeover", function(r) G.Takeover(r[1]) end) end
  if U.MINE then after(U.MINE, "Build", function(r) G.Fonts(r[1]); G.MineHow(U.MINE.v) end) end
end

local activate = F.Activate
function F:Activate(...)
  local r = activate and activate(self, ...)
  safe(G.Install)
  return r
end
