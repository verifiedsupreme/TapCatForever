-- TapCatForever: the "Forged" look, page by page (Skin_forged.lua has the frame, the controls and the walker; this file
-- finishes the pages inside the window: Gear, Appearance, Adventure, Professions, Quests, Shop, Leaderboard,
-- Achievements, Settings, the compact strip and the patch notes' scroll bar).
--
-- Nothing here runs in the classic look: it only adds to the Forged skin table (TCF.SKINS.forged), whose hooks the
-- window calls when Forged is the look in use. It restyles each frame once, when the walker first meets it (or when a
-- page is first shown), by recognising the page's own parts (the fields the pages keep on their rows and cards); no
-- page builder is copied. Nothing here runs every frame: there is no OnUpdate and no timer.
local ADDON, TCF = ...
local F = TCF.SKINS and TCF.SKINS.forged
if not F then return end

local A, C = F.A, F.colors
local SetFont, Lines, Brackets = F.SetFont, F.Lines, F.Brackets
local abs, max, min, floor = math.abs, math.max, math.min, math.floor
local PA = A .. "pages\\"

local function near(r, g, b, x, y, z, e)
  if not (r and g and b) then return false end
  e = e or 0.03
  return abs(r - x) < e and abs(g - y) < e and abs(b - z) < e
end
local function Tex(f, layer, sub, path, c, a)
  local t = f:CreateTexture(nil, layer or "ARTWORK", nil, sub or 0)
  if path then t:SetTexture(path) end
  if c then t:SetVertexColor(c[1], c[2], c[3], a or 1) end
  return t
end
local function Solid(f, layer, sub, c, a)
  local t = f:CreateTexture(nil, layer or "ARTWORK", nil, sub or 0)
  t:SetColorTexture(c[1], c[2], c[3], a or 1)
  return t
end
local function plain(s)
  s = tostring(s or "")
  s = s:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):gsub("|T.-|t", "")
  return s
end
local function textOf(b)
  local t = b.GetText and b:GetText()
  if not t and b.GetFontString then local fs = b:GetFontString(); t = fs and fs:GetText() end
  return t and plain(t) or nil
end
-- the borders and fills a page sets on its own frames go through these (Skin_forged.lua keeps the raw setters)
local function rawBorder(f, c, a)
  if f.SetBackdropBorderColor then (f.__rawBorder or f.SetBackdropBorderColor)(f, c[1], c[2], c[3], a or 1) end
end
local function rawBg(f, c, a)
  if f.SetBackdropColor then (f.__rawBg or f.SetBackdropColor)(f, c[1], c[2], c[3], a or 1) end
end
F.pages = {}
local P = F.pages

---------------------------------------------------------------- progress bars
-- the classic blue progress bar (skills, reputation, achievements under way) in the Forged gold; the bright "done"
-- greens a touch softer. Health bars and the other colours that carry game information are kept.
local BAR_GOLD = { 0.76, 0.58, 0.28 }
local BAR_DONE = { 0.30, 0.50, 0.31 }   -- (a quiet sage: done, without a bright green next to the gold bars)
local function mapBar(r, g, b)
  if not (r and g and b) then return r, g, b end
  if b >= 0.85 and r <= 0.42 and g <= 0.75 then return BAR_GOLD[1], BAR_GOLD[2], BAR_GOLD[3] end
  if near(r, g, b, 0.2, 0.8, 0.2) or near(r, g, b, 0.3, 0.8, 0.3) or near(r, g, b, 0.25, 0.75, 0.3) then
    return BAR_DONE[1], BAR_DONE[2], BAR_DONE[3]
  end
  return r, g, b
end
P.mapBar = mapBar
local function skinBarColor(bar)
  if bar.fgBarMapped or not bar.SetStatusBarColor then return end
  bar.fgBarMapped = true
  local raw = bar.SetStatusBarColor
  bar.SetStatusBarColor = function(self, r, g, b, a)
    local r2, g2, b2 = mapBar(r, g, b)
    return raw(self, r2, g2, b2, a)
  end
  local r, g, b, a = bar:GetStatusBarColor()
  if r then raw(bar, mapBar(r, g, b)) end
end

---------------------------------------------------------------- overlays drawn with the dialog backdrop
-- (the Adventure guide, Bosses and loot, the professions' guide and bag...) never set a fill colour: on the
-- Forged metal that shows as bright brushed steel. They get the window's own dark, a gold edge and brackets.
local function darkDialog(f)
  if f.fgDialogDone or not (f.GetBackdrop and f.GetBackdropColor) then return end
  local bd = f:GetBackdrop()
  if not (bd and bd.bgFile == A .. "metal") then return end
  local r, g, b = f:GetBackdropColor()
  if not (r and r > 0.9 and g > 0.9 and b > 0.9) then return end
  f.fgDialogDone = true
  rawBg(f, C.win, 1)
  local fill = Solid(f, "BACKGROUND", -8, C.win, 1); fill:SetPoint("TOPLEFT", 2, -2); fill:SetPoint("BOTTOMRIGHT", -2, 2)
  local br, bg, bb = f:GetBackdropBorderColor()
  if not br or (br > 0.9 and bg > 0.9 and bb > 0.9) then rawBorder(f, C.gold, 0.9) end
  local w, h = f:GetWidth() or 0, f:GetHeight() or 0
  if w >= 200 and h >= 120 then
    Brackets(f, 12, C.gold, 0.95, 3)
    local top = Tex(f, "ARTWORK", 7, A .. "fade_both", C.gold, 0.5); top:SetHeight(1)
    top:SetPoint("TOPLEFT", 14, -3); top:SetPoint("TOPRIGHT", -14, -3)
  end
  -- (their titles: the page's gold heading, in the Forged heading font)
  local t = rawget(f, "title")
  if t and t.GetObjectType and t:GetObjectType() == "FontString" then
    F.SkinFontString(t); SetFont(t, "pageHead")
  end
end
P.darkDialog = darkDialog

---------------------------------------------------------------- choices made with a disabled button
-- Some pages mark the chosen one of a few options by disabling it (Solo / Party, Account / This class, the party
-- expedition's length and difficulty). Drawn plain, a disabled button reads "not available": here the chosen one
-- gets the selected look (a warm plate, a gold bar under gold text) and stays unclickable.
local SEGS = {
  { "Solo", "Party" }, { "Account", "This class" },
  { "15 min", "30 min", "1 h", "2 h", "4 h", "8 h" }, { "Normal", "Hard", "Heroic" },
}
local SEG_OF = {}
for i, set in ipairs(SEGS) do for _, l in ipairs(set) do SEG_OF[l] = i end end
local function segLabel(b)
  local t = textOf(b)
  if not t then return nil end
  t = t:gsub("%s*%([%d,]+%)%s*$", ""):gsub("^%s+", ""):gsub("%s+$", "")
  return t
end
local HI_OF = { btn = "btnHi", btnSmall = "btnSmallHi", btnLarge = "btnLargeHi", btnHuge = "btnHugeHi" }
local function segPaint(b)
  local chosen = b.IsEnabled and not b:IsEnabled()
  b.fgSegChosen = chosen and true or nil
  local dt = b.GetDisabledTexture and b:GetDisabledTexture()
  if dt then
    dt:SetTexture(A .. "grad_v")
    local c = chosen and C.btnSel or C.btnOff
    dt:SetVertexColor(c[1], c[2], c[3], 1)
  end
  if b.fgSel then b.fgSel:SetShown(chosen and true or false) end
  if b.fgEdge then
    local c = chosen and C.goldDim or C.btnLine
    b.fgEdge:Color(c[1], c[2], c[3], 1)
  end
  if chosen then
    local hi = F.own[HI_OF[b.fgSize or "btn"] or "btnHi"]
    if hi and b.__rawDisabledFont then b.__rawDisabledFont(b, hi) end
    local fs = b.GetFontString and b:GetFontString()
    if fs then fs:SetTextColor(C.goldHi[1], C.goldHi[2], C.goldHi[3]) end
  end
end
local function makeSeg(b)
  if b.fgSeg then return end
  b.fgSeg = true
  local en, dis = b.Enable, b.Disable
  b.Enable = function(self) en(self); segPaint(self) end
  b.Disable = function(self) dis(self); segPaint(self) end
  segPaint(b)
end
local function noteSeg(b)
  local l = segLabel(b)
  local set = l and SEG_OF[l]
  if not set then return end
  local p = b:GetParent()
  if not p then return end
  p.__fgSegs = p.__fgSegs or {}
  local g = p.__fgSegs[set] or {}
  p.__fgSegs[set] = g
  g[#g + 1] = b
  if #g >= 2 then for _, x in ipairs(g) do makeSeg(x) end end
end

---------------------------------------------------------------- a lone toggle is a button, not a tab
-- Skin_forged.lua draws every button that is ever LockHighlight-ed as an underline tab (a row of tabs). A toggle on
-- its own (the recipe list's Sets) has no row: it keeps its plate and shows "on" with the warm plate and gold bar.
local function tabCount(p) return p and p.__fgTabs or 0 end
-- a tab the page dropped to the small size (its label wouldn't fit a plated button) back at the normal size when it
-- fits with a little air (a tab has no plate); the normal size is about 12/10 of the small one
local function tabNormal(b)
  if b.fgSize ~= "btnSmall" or b.fgNoNormal then return end
  local fs = b.GetFontString and b:GetFontString()
  local w = fs and tonumber(fs.GetStringWidth and fs:GetStringWidth() or nil)
  local room = tonumber(b:GetWidth() or nil)
  if w and room and w * 1.2 <= room - 3 and b.fgRawNF then b.fgRawNF(b, "GameFontNormal") else b.fgNoNormal = true end
end
local function fixTabs(b)
  local p = b:GetParent()
  if not p then return end
  if not b.fgTabSeen then
    b.fgTabSeen = true
    p.__fgTabs = tabCount(p) + 1
    p.__fgTabList = p.__fgTabList or {}
    p.__fgTabList[#p.__fgTabList + 1] = b
  end
  if tabCount(p) >= 2 then
    for _, x in ipairs(p.__fgTabList) do
      if not x.fgTab then x.fgTab = true; F.ButtonState(x) end
      tabNormal(x)
    end
  elseif b.fgTab then
    b.fgTab = nil; F.ButtonState(b)
  end
end
local function watchTabs(b)
  if b.fgTabWatch then return end
  b.fgTabWatch = true
  local lock, unlock = b.LockHighlight, b.UnlockHighlight
  b.LockHighlight = function(self) lock(self); fixTabs(self) end
  b.UnlockHighlight = function(self) unlock(self); fixTabs(self) end
  if b.fgTab then fixTabs(b) end
  -- a tab has no plate: a label the page would drop to the small size still fits at the normal one with a little air
  local rawNF = b.SetNormalFontObject
  b.fgRawNF = rawNF
  b.SetNormalFontObject = function(self, f)
    local n = type(f) == "string" and f or (f and f.GetName and f:GetName())
    if n == "GameFontNormalSmall" and (self.fgTab or self.fgTabSeen) and (self.fgSize or "btn") == "btn" then
      local fs = self.GetFontString and self:GetFontString()
      local w = fs and tonumber(fs.GetStringWidth and fs:GetStringWidth() or nil)
      local room = tonumber(self:GetWidth() or nil)
      if w and room and w <= room - 6 then return end
    end
    return rawNF(self, f)
  end
end

---------------------------------------------------------------- a chosen icon (Appearance slots, class pickers)
-- The classic ring (CheckButtonHilight, added over the icon) barely shows on a bright icon: a clear gold frame and
-- a gold bar under the chosen one.
local function selBox(btn, sel)
  if btn.fgSelBox then return end
  -- (an icon with its own text over its foot, such as the expedition's cats with their Power: corner brackets only,
  -- so no line runs through the number)
  local labelled = false
  for _, r in ipairs({ btn:GetRegions() }) do
    if r.GetObjectType and r:GetObjectType() == "FontString" then labelled = true end
  end
  local parts = {}
  if labelled then
    parts = Brackets(btn, 9, C.goldHi, 1, -2)
  else
    parts = Lines(btn, "OVERLAY", C.goldHi, 1, 7, -1)
    local bar = Solid(btn, "OVERLAY", 7, C.gold, 1)
    bar:SetPoint("TOPLEFT", btn, "BOTTOMLEFT", -1, -3); bar:SetPoint("TOPRIGHT", btn, "BOTTOMRIGHT", 1, -3); bar:SetHeight(2)
    parts[#parts + 1] = bar
  end
  btn.fgSelBox = parts
  sel:SetAlpha(0)
  local function set(on)
    for _, x in ipairs(parts) do if on then x:Show() else x:Hide() end end
  end
  local rawShown, rawShow, rawHide = sel.SetShown, sel.Show, sel.Hide
  sel.SetShown = function(self, v) rawShown(self, v); set(v) end
  sel.Show = function(self) rawShow(self); set(true) end
  sel.Hide = function(self) rawHide(self); set(false) end
  set(sel.IsShown and sel:IsShown())
end

---------------------------------------------------------------- page rows the walker recognises
-- a one-line text that doesn't fit its width gets the next smaller font (no wrapping into the line above)
local function fitOneLine(fs, small)
  if not fs or fs.fgFit then return end
  fs.fgFit = true
  F.SkinFontString(fs)
  local raw = fs.SetText
  local base = fs.GetFontObject and fs:GetFontObject()
  local n = base and (type(base) == "string" and base or (base.GetName and base:GetName()))
  base = (n and F.fonts[n]) or n or base
  fs.SetText = function(self, t)
    if base and self.__rawSetFontObject then self.__rawSetFontObject(self, base) end
    raw(self, t)
    local w = tonumber(self:GetWidth() or nil) or 0
    local sw = self.GetUnboundedStringWidth and self:GetUnboundedStringWidth()
    if type(sw) ~= "number" then sw = tonumber(self.GetStringWidth and self:GetStringWidth() or nil) or 0 end
    local lines = self.GetNumLines and tonumber(self:GetNumLines() or nil) or 1
    if w > 0 and (sw > w + 1 or lines > 1) then SetFont(self, small) end
  end
  local cur = fs.GetText and fs:GetText()
  if cur then fs:SetText(cur) end
end
P.fitOneLine = fitOneLine

local function gearRow(f)
  -- (UI_Gear.lua) the "Not ideal" / "Also worn" tag sits over the gain; Inter's taller figures made them touch
  local tag, delta = rawget(f, "tag"), rawget(f, "delta")
  if tag and tag.SetPoint then
    tag:ClearAllPoints(); tag:SetPoint("TOPRIGHT", f, "TOPLEFT", 380, -5)
    SetFont(tag, "rowTag")
  end
  if delta and delta.SetPoint then delta:ClearAllPoints(); delta:SetPoint("RIGHT", f, "RIGHT", -148, -5) end
end
local function abilityRow(f)
  -- (UI_Abilities.lua) a long description stays on its line in a smaller size
  fitOneLine(rawget(f, "desc"), "rowSmall")
  fitOneLine(rawget(f, "next"), "rowSmall")
end
local function achRow(f)
  -- (UI.lua) an earned achievement: a warm gold edge (the classic bright yellow one, toned down)
  if f.fgAchRow then return end
  f.fgAchRow = true
  local raw = f.SetBackdropBorderColor
  f.SetBackdropBorderColor = function(self, r, g, b, a)
    if near(r, g, b, 1, 0.82, 0.2) then self.fgEarned = true; return rawBorder(self, C.goldDim, 1) end
    self.fgEarned = nil
    return raw(self, r, g, b, a)
  end
  local r, g, b = f:GetBackdropBorderColor()
  if near(r, g, b, 1, 0.82, 0.2) then rawBorder(f, C.goldDim, 1) end
  -- an Achievements row (488 x 46, placed by its top left corner): it reaches the page's right edge, in line with
  -- the Account / This class buttons over it, in the full and the compact window alike
  local pt, rel = f:GetPoint(1)
  local w, h = tonumber(f:GetWidth() or nil), tonumber(f:GetHeight() or nil)
  if pt == "TOPLEFT" and rel and w and h and math.abs(w - 488) < 1 and math.abs(h - 46) < 1 then
    f:SetPoint("RIGHT", rel, "RIGHT", -16, 0)
  end
end

---------------------------------------------------------------- the walker's additions
local baseFrame, baseRegion = F.SkinFrame, F.SkinRegion
function F.SkinFrame(f)
  baseFrame(f)
  local kind = f.GetObjectType and f:GetObjectType()
  if kind == "StatusBar" then skinBarColor(f)
  elseif kind == "Button" and f.fgButton then
    noteSeg(f)
    watchTabs(f)
  end
  darkDialog(f)
  if rawget(f, "tag") and rawget(f, "delta") and rawget(f, "equip") then gearRow(f)
  elseif rawget(f, "learn") and rawget(f, "kind") and rawget(f, "desc") then abilityRow(f)
  elseif rawget(f, "bar") and rawget(f, "reward") and rawget(f, "barText") then achRow(f) end
end

local GLOW_PATH = "interface\\buttons\\checkbuttonhilight"
function F.SkinRegion(r, parent)
  local kind = r.GetObjectType and r:GetObjectType()
  if kind == "Texture" and parent then
    local p = r.GetTexture and r:GetTexture()
    p = type(p) == "string" and p:lower():gsub("/", "\\") or p
    if p == GLOW_PATH then
      if rawget(parent, "sel") == r then
        -- a chosen icon's ring: a gold frame (its own ring stays, see-through, so its Show / Hide still count)
        baseRegion(r, parent)
        selBox(parent, r)
        return
      end
      -- the Shop's soft glows behind a chest or a prize (the ring texture, drawn large): a round glow in their colour
      local vr, vg, vb, va = r:GetVertexColor()
      r:SetTexture(A .. "glow")
      r:SetVertexColor(vr or 1, vg or 1, vb or 1, (va or 1) * 0.55)
      return
    end
  end
  return baseRegion(r, parent)
end

---------------------------------------------------------------- fonts of our own
local OWN = {
  pageHead = { "InterDisplay-Bold", 15, "", "goldHi", true },
  rowTag = { "Inter-SemiBold", 9, "", "gold", false },
  rowSmall = { "Inter-Medium", 9, "", "text", false },
  segLabel = { "Inter-Bold", 8, "", "muted", false },
  stripLvl = { "Inter-SemiBold", 11, "", "text", true }, stripPow = { "InterDisplay-Bold", 12, "", "goldHi", true },
}
local baseActivate = F.Activate
function F:Activate()
  baseActivate(self)
  for k, spec in pairs(OWN) do
    F.own[k] = F.MakeFont("TCFForgedP_" .. k, spec[1], spec[2], spec[3] or "", spec[4], spec[5]) or F.own[k] or "GameFontHighlight"
  end
  P.WrapLater()
end

---------------------------------------------------------------- pages, once each when first shown
local done = {}
local baseOnTab = F.OnTab
function F.OnTab(win, i, view)
  baseOnTab(win, i, view)
  local k = view or i
  if not done[k] then
    done[k] = true
    local name = win.tabNames and win.tabNames[k]
    local fn = name and P[name]
    if fn then pcall(fn, win) end
  end
end
local baseLayout = F.OnLayout
function F.OnLayout(win, mode)
  baseLayout(win, mode)
  P.Strip(win)
end

-- the Shop: quality cards as dark cards with a quality edge and band, not a coloured fill
local function damp(f, c, a)
  -- a dark veil over the page's own tint (its tints are BACKGROUND textures; this sits just over them)
  if f.fgDamp then return f.fgDamp end
  local v = Solid(f, "BACKGROUND", 4, C.card, a or 0.82)
  v:SetPoint("TOPLEFT", 2, -2); v:SetPoint("BOTTOMRIGHT", -2, 2)
  f.fgDamp = v
  return v
end
local function band(f, c, h)
  local b = rawget(f, "fgBandTop")
  if not b then
    b = Tex(f, "ARTWORK", 6, A .. "fade_both", c, 0.95); b:SetHeight(h or 2)
    b:SetPoint("TOPLEFT", 2, -2); b:SetPoint("TOPRIGHT", -2, -2)
    f.fgBandTop = b
  end
  b:SetVertexColor(c[1], c[2], c[3], 0.95)
  return b
end
local function qualityEdge(f)
  -- the page sets the border in the quality colour each refresh: keep the colour, a little softer, and a band on top
  if f.fgQEdge then return end
  f.fgQEdge = true
  local raw = f.SetBackdropBorderColor
  f.SetBackdropBorderColor = function(self, r, g, b, a)
    band(self, { r, g, b })
    return raw(self, r, g, b, (a or 1) * 0.7)
  end
  local r, g, b, a = f:GetBackdropBorderColor()
  if r then band(f, { r, g, b }); (f.__rawBorder or raw)(f, r, g, b, (a or 1) * 0.7) end
end
function P.Shop(win)
  local S = win.shopUI
  if not S then return end
  local ban = S.banner and S.banner.frame
  if ban then
    damp(ban, nil, 0.78); qualityEdge(ban)
    local g = Tex(ban, "BACKGROUND", 5, A .. "glow", { 0.64, 0.21, 0.93 }, 0.18); g:SetBlendMode("ADD")
    g:SetPoint("TOPLEFT", 2, -2); g:SetPoint("BOTTOMLEFT", 2, 2); g:SetWidth(220)
  end
  for _, c in ipairs(S.wares or {}) do damp(c, nil, 0.8); qualityEdge(c) end
  for _, c in ipairs(S.skinCards or {}) do damp(c, nil, 0.86); qualityEdge(c) end
  for _, c in ipairs(S.chests or {}) do damp(c, nil, 0.72); qualityEdge(c) end
  for _, t in ipairs({ S.sotd, S.heritage, S.companions }) do if t and t.SetBackdrop then damp(t, nil, 0.7) end end
  -- (the Featured card's own thin quality band: the band on top takes its place)
  for _, c in ipairs(S.wares or {}) do local b = rawget(c, "band"); if b then b:SetAlpha(0) end end
end

-- Settings: the Look row gets its name, and its two choices sit in one box
function P.Settings(win)
  local btns = win.skinButtons
  if not btns then return end
  local first, last
  for _, key in ipairs(TCF.SKIN_ORDER or {}) do
    local b = btns[key]
    if b then first = first or b; last = b end
  end
  if not first then return end
  local st = first:GetParent()
  local box = CreateFrame("Frame", nil, st, TCF.UI.BT)
  box:SetPoint("TOPLEFT", first, "TOPLEFT", -4, 3); box:SetPoint("BOTTOMRIGHT", last, "BOTTOMRIGHT", 4, -3)
  if box.SetBackdrop then
    box:SetBackdrop(F.backdrops.hair); box:SetBackdropColor(0.035, 0.037, 0.042, 1); box:SetBackdropBorderColor(C.line[1], C.line[2], C.line[3], 1)
  end
  if box.SetFrameLevel then box:SetFrameLevel(max(0, (first:GetFrameLevel() or 1) - 1)) end
  local lab = st:CreateFontString(nil, "OVERLAY", F.own.segLabel)
  lab:SetPoint("RIGHT", box, "LEFT", -8, 0); lab:SetText(F.Spaced("Look", true))
  win.fgLookLabel = lab
end

-- the compact strip under the pages: a dark bar with a hairline, the level and Power, a slim gold XP line
function P.Strip(win)
  local s = win.compactStrip
  if not s or s.fgDone then return end
  s.fgDone = true
  local card = CreateFrame("Frame", nil, s, TCF.UI.BT)
  -- (its sides in line with the page panel's over it; its words and its XP line inside it)
  local panel = win.parts and win.parts.right
  card:SetPoint("TOP", s, "TOP", 0, 5); card:SetPoint("BOTTOM", s, "BOTTOM", 0, 0)
  if panel then card:SetPoint("LEFT", panel, "LEFT", 0, 0); card:SetPoint("RIGHT", panel, "RIGHT", 0, 0)
  else card:SetPoint("LEFT", s, "LEFT", -8, 0); card:SetPoint("RIGHT", s, "RIGHT", 8, 0) end
  s.fgCard = card
  if card.SetBackdrop then
    card:SetBackdrop(F.backdrops.hair); card:SetBackdropColor(0.035, 0.037, 0.042, 1); card:SetBackdropBorderColor(C.line[1], C.line[2], C.line[3], 1)
  end
  if card.SetFrameLevel then card:SetFrameLevel(max(0, (s:GetFrameLevel() or 1) - 1)) end
  local acc = Solid(card, "ARTWORK", 1, C.gold, 1); acc:SetPoint("TOPLEFT", 1, -1); acc:SetPoint("BOTTOMLEFT", 1, 1); acc:SetWidth(2)
  local hov = Tex(card, "ARTWORK", 0, A .. "fade_right", C.gold, 0.08); hov:SetPoint("TOPLEFT", 3, -1); hov:SetPoint("BOTTOMLEFT", 3, 1); hov:SetWidth(200); hov:Hide()
  s:HookScript("OnEnter", function() hov:Show(); rawBorder(card, C.lineHi, 1) end)
  s:HookScript("OnLeave", function() hov:Hide(); rawBorder(card, C.line, 1) end)
  if s.lvl then F.SkinFontString(s.lvl); SetFont(s.lvl, "stripLvl"); s.lvl:ClearAllPoints(); s.lvl:SetPoint("TOPLEFT", card, "TOPLEFT", 12, -6) end
  if s.power then F.SkinFontString(s.power); SetFont(s.power, "stripPow"); s.power:ClearAllPoints(); s.power:SetPoint("TOPRIGHT", card, "TOPRIGHT", -12, -6) end
  local xp = s.xp
  if xp then
    xp:ClearAllPoints(); xp:SetPoint("BOTTOMLEFT", card, "BOTTOMLEFT", 12, 6); xp:SetPoint("BOTTOMRIGHT", card, "BOTTOMRIGHT", -12, 6); xp:SetHeight(5)
  end
end

---------------------------------------------------------------- outside the pages' builders (wrapped at activation,
-- when every file has loaded): the patch notes get a slim scroll bar (they scroll with the wheel; the bar shows where)
function P.WrapLater()
  if P.wrapped then return end
  P.wrapped = true
  -- the Cat family view makes its rows as it fills them (after the window's walk): each refresh restyles the new
  -- ones (the walk only looks at what is new)
  local U = TCF.UI
  local fam = U and U.CatFamilyView
  if fam then
    U.CatFamilyView = function(...)
      local f = fam(...)
      local raw = type(f) == "table" and f.Refresh
      if raw then
        f.Refresh = function(self, ...)
          local r = raw(self, ...)
          if TCF.skinActive == F then TCF:SkinApply(self) end
          return r
        end
      end
      return f
    end
  end
  -- the Leaderboard: your own row as a selected row (a lighter dark fill and a gold bar on its left, like the
  -- sidebar's page), not a gold wash; the names keep their class colours
  -- the Cat family banner over the party games: the window's close glyph in place of its "x"
  local ban = U and U.InviteBanner
  if ban then
    U.InviteBanner = function(...)
      local h = ban(...)
      local x = type(h) == "table" and h.x
      if TCF.skinActive == F and x and not x.fgClose then
        if x.label then x.label:Hide() end
        pcall(F.SkinClose, x)
        if x.SetSize then x:SetSize(16, 16) end
      end
      return h
    end
  end
  local B = U and U.Builders
  local lb = B and B.leaderboard
  if lb then
    B.leaderboard = function(page, win, ...)
      local r = lb(page, win, ...)
      if TCF.skinActive == F and type(page) == "table" then pcall(P.LeaderRows, page) end
      return r
    end
  end
  local show = TCF.ShowPatchNotes
  if show then
    TCF.ShowPatchNotes = function(self, ...)
      local r = show(self, ...)
      if TCF.skinActive == F then pcall(P.NotesScroll, self.patchNotes) end
      return r
    end
  end
end

function P.LeaderRows(page)
  -- (the footnote: a little air between its lines)
  if page.note and page.note.SetSpacing then page.note:SetSpacing(2) end
  for _, row in ipairs(page.rows or {}) do
    local hl = row.hl
    if hl and not hl.fgSel then
      hl.fgSel = true
      hl:SetColorTexture(C.cardHi[1], C.cardHi[2], C.cardHi[3], 1)
      local bar = hl:GetParent():CreateTexture(nil, "BORDER")
      bar:SetColorTexture(C.gold[1], C.gold[2], C.gold[3], 1)
      bar:SetPoint("TOPLEFT", hl, "TOPLEFT"); bar:SetPoint("BOTTOMLEFT", hl, "BOTTOMLEFT"); bar:SetWidth(2)
      -- (the bar shows and hides with the fill)
      local show = hl.Show
      hl.Show = function(self) bar:Show(); return show(self) end
      local hide = hl.Hide
      hl.Hide = function(self) bar:Hide(); return hide(self) end
      local shown = hl.SetShown
      hl.SetShown = function(self, on) bar:SetShown(on and true or false); return shown(self, on) end
      bar:SetShown(hl:IsShown() and true or false)
    end
  end
end

function P.NotesScroll(f)
  if not f or not f.scroll then return end
  local sf = f.scroll
  local bar = f.fgScroll
  if not bar then
    darkDialog(f)
    bar = CreateFrame("Frame", nil, f)
    bar:SetPoint("TOPLEFT", sf, "TOPRIGHT", 8, 0); bar:SetPoint("BOTTOMLEFT", sf, "BOTTOMRIGHT", 8, 0); bar:SetWidth(4)
    local track = Solid(bar, "BACKGROUND", 0, { 0.02, 0.021, 0.025 }, 1); track:SetAllPoints()
    Lines(bar, "BORDER", C.line, 1)
    local thumb = Tex(bar, "ARTWORK", 0, A .. "grad_v", C.gold, 1)
    thumb:SetPoint("TOPLEFT", 0, 0); thumb:SetPoint("TOPRIGHT", 0, 0); thumb:SetHeight(20)
    bar.thumb = thumb
    f.fgScroll = bar
    function bar:Sync()
      local range = tonumber(sf.GetVerticalScrollRange and sf:GetVerticalScrollRange() or nil) or 0
      local cur = tonumber(sf.GetVerticalScroll and sf:GetVerticalScroll() or nil) or 0
      local h = tonumber(self:GetHeight() or nil) or 0
      if range <= 1 or h <= 0 then self:SetAlpha(0.35); thumb:SetHeight(max(1, h)); thumb:SetPoint("TOPLEFT", 0, 0); thumb:SetPoint("TOPRIGHT", 0, 0); return end
      self:SetAlpha(1)
      local view = tonumber(sf.GetHeight and sf:GetHeight() or nil) or h
      local th = max(18, floor(h * view / (view + range)))
      thumb:SetHeight(th)
      local y = floor((h - th) * min(1, max(0, cur / range)))
      thumb:ClearAllPoints(); thumb:SetPoint("TOPLEFT", 0, -y); thumb:SetPoint("TOPRIGHT", 0, -y)
    end
    if sf.HookScript then sf:HookScript("OnMouseWheel", function() bar:Sync() end) end
    if sf.HookScript then sf:HookScript("OnScrollRangeChanged", function() bar:Sync() end) end
    if sf.HookScript then sf:HookScript("OnVerticalScroll", function() bar:Sync() end) end
  end
  bar:Sync()
end
