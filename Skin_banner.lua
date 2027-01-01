-- TapCatForever: the War Banner window look (Skin.lua). Dark carved stone and dark wood bound in iron,
-- hammered metal buttons that press in, torch-warm light under the mouse, cloth war banners as the side
-- navigation, engraved titles. Crimson (Horde) and deep blue (Alliance) are the two banner colours: the
-- cat's faction leads unless db.ui.bannerColor picks one. Only the look changes; every page, button and
-- click stays the same. Art: Art\skin\banner (tools/make_skin_banner_art.py). Fonts: Fonts\ (TCF Banner:
-- Cinzel's letters with Inter's figures, tools/make_skin_banner_fonts.py; Lato; SIL Open Font License,
-- Fonts\OFL.txt).
local ADDON, TCF = ...
local floor, min, max = math.floor, math.min, math.max

local A = "Interface\\AddOns\\TapCatForever\\Art\\skin\\banner\\"
local F = "Interface\\AddOns\\TapCatForever\\Fonts\\"
local BT = BackdropTemplateMixin and "BackdropTemplate" or nil

local S = TCF.AddSkin({ key = "banner", name = "War Banner", nav = "sidebar" })

---------------------------------------------------------------- colours
local LEADS = {
  horde = { 0.62, 0.10, 0.08 },      -- crimson
  alliance = { 0.12, 0.27, 0.60 },   -- deep blue
}
local IRONC = { 0.92, 0.90, 0.88 }
local BRONZE = { 0.66, 0.53, 0.35 }
local CARD = { 0.075, 0.068, 0.062 }
local GOLD = { 0.96, 0.79, 0.44 }
local PARCH = { 0.94, 0.90, 0.82 }
local DIM = { 0.56, 0.52, 0.46 }
local TORCH = { 1.0, 0.58, 0.22 }

-- which banner colour leads: db.ui.bannerColor ("horde", "alliance", or nil for the cat's faction)
function S:LeadKey()
  local pick = TCF.db and TCF.db.ui and TCF.db.ui.bannerColor
  if pick ~= "horde" and pick ~= "alliance" then
    local f = UnitFactionGroup and UnitFactionGroup("player")
    pick = (f == "Alliance") and "alliance" or "horde"
  end
  return pick
end
function S:Lead() return LEADS[self:LeadKey()] end
function S:Second() return LEADS[self:LeadKey() == "horde" and "alliance" or "horde"] end

---------------------------------------------------------------- fonts
local FONT_FILES = {
  cinzel = F .. "TCFBanner-Bold.ttf", black = F .. "TCFBanner-Black.ttf",
  lato = F .. "Lato-Regular.ttf", latob = F .. "Lato-Bold.ttf",
}
local made = {}
local function Font(name, file, size, c, flags, shadow)
  local full = "TCFBanner_" .. name
  if made[full] then return full end
  local fo = _G[full] or CreateFont(full)
  fo:SetFont(FONT_FILES[file], size, flags or "")
  fo:SetTextColor(c[1], c[2], c[3])
  if shadow ~= false then
    if fo.SetShadowColor then fo:SetShadowColor(0, 0, 0, 1) end
    fo:SetShadowOffset(1, -1)
  else
    fo:SetShadowOffset(0, 0)
  end
  made[full] = true
  return full
end

-- the WoW font objects the pages use, and what each becomes in this look
local function buildFonts()
  local f = {}
  f.GameFontNormal = Font("Normal", "latob", 13, GOLD)
  f.GameFontHighlight = Font("Highlight", "lato", 13, PARCH)
  f.GameFontDisable = Font("Disable", "lato", 13, DIM)
  f.GameFontNormalSmall = Font("NormalSmall", "latob", 10, GOLD)
  f.GameFontHighlightSmall = Font("HighlightSmall", "lato", 10, PARCH)
  f.GameFontDisableSmall = Font("DisableSmall", "lato", 10, DIM)
  f.GameFontNormalMed1 = Font("NormalMed", "latob", 14, GOLD)
  f.GameFontNormalMed3 = Font("NormalMed3", "latob", 15, GOLD)
  f.GameFontHighlightMedium = Font("HighlightMed", "lato", 15, PARCH)
  f.GameFontNormalLarge = Font("NormalLarge", "cinzel", 15, GOLD)
  f.GameFontHighlightLarge = Font("HighlightLarge", "cinzel", 15, PARCH)
  f.GameFontDisableLarge = Font("DisableLarge", "cinzel", 15, DIM)
  f.GameFontNormalHuge = Font("NormalHuge", "black", 19, GOLD)
  f.GameFontHighlightHuge = Font("HighlightHuge", "black", 19, PARCH)
  f.NumberFontNormal = Font("Number", "latob", 14, { 1, 1, 1 }, "OUTLINE", false)
  f.NumberFontNormalSmall = Font("NumberSmall", "latob", 12, { 1, 1, 1 }, "OUTLINE", false)
  f.NumberFontNormalLarge = Font("NumberLarge", "latob", 16, { 1, 1, 1 }, "OUTLINE", false)
  f.NumberFontNormalYellow = Font("NumberYellow", "latob", 14, GOLD, "OUTLINE", false)
  return f
end

-- button fonts: TCF Banner (Cinzel's letters, Inter's figures, so words and prices share one face) in a
-- few sizes, for the normal, lit, hovered and greyed text
local BTN_C = { n = { 0.98, 0.90, 0.72 }, s = { 1.0, 0.96, 0.84 }, h = { 1.0, 0.93, 0.66 }, d = { 0.50, 0.46, 0.41 } }
local function BtnFont(size, state)
  size = max(8, min(18, floor(size + 0.5)))
  return Font("Btn" .. size .. state, "cinzel", size, BTN_C[state])
end
local function btnSizeFor(h)
  if h <= 18 then return 10 elseif h <= 21 then return 11 elseif h <= 26 then return 12 elseif h <= 32 then return 13 end
  return 15
end
-- a WoW font object name given to a button: the same size step in Cinzel
local BTN_REMAP = { Small = -2, Med = 1, Large = 2, Huge = 4 }
local function btnRemapSize(name, base)
  name = tostring(name or "")
  for k, d in pairs(BTN_REMAP) do if name:find(k) then return base + d end end
  return base
end

function S:Init()
  if self.ready then return end
  self.ready = true
  self.fonts = buildFonts()
  self.F = {
    title = Font("Title", "black", 21, { 1, 0.86, 0.55 }),
    version = Font("Version", "lato", 11, DIM),
    page = Font("Page", "black", 26, { 0.98, 0.82, 0.48 }),
    pageSub = Font("PageSub", "lato", 12, { 0.72, 0.67, 0.58 }),
    section = Font("Section", "cinzel", 11, { 0.74, 0.62, 0.42 }),
    nav = Font("Nav", "cinzel", 13, { 0.90, 0.84, 0.72 }),
    navHi = Font("NavHi", "cinzel", 13, { 1.0, 0.90, 0.66 }),
    navCount = Font("NavCount", "latob", 12, { 0.86, 0.79, 0.66 }),
    navSel = Font("NavSel", "cinzel", 13, { 1.0, 0.95, 0.82 }),
    coins = Font("Coins", "black", 18, { 1.0, 0.93, 0.76 }),
    coinsSmall = Font("CoinsSmall", "black", 15, { 1.0, 0.93, 0.76 }),
    statVal = Font("StatVal", "cinzel", 14, { 0.98, 0.95, 0.88 }),
    statLbl = Font("StatLbl", "lato", 9, { 0.66, 0.60, 0.50 }),
    ledLbl = Font("LedLbl", "lato", 11, { 0.66, 0.61, 0.53 }),
    ledVal = Font("LedVal", "latob", 11, { 0.95, 0.91, 0.83 }),
    bag = Font("Bag", "cinzel", 11, { 0.90, 0.78, 0.55 }),
    sign = Font("Sign", "black", 19, { 1.0, 0.84, 0.46 }),
    dmg = Font("Dmg", "black", 26, { 1, 1, 1 }, "OUTLINE", false),
    dmgBig = Font("DmgBig", "black", 40, { 1, 0.82, 0.1 }, "THICKOUTLINE", false),
  }
  -- the shared backdrops: pages that call SetBackdrop(TCF.UI.BACKDROP_PANEL) get the card look
  self.backdrops = {
    card = { bgFile = A .. "white", edgeFile = A .. "edge_card", tile = true, tileSize = 8, edgeSize = 10,
             insets = { left = 3, right = 3, top = 3, bottom = 3 } },
    heavy = { bgFile = A .. "wood", edgeFile = A .. "edge_iron", tile = true, tileSize = 128, edgeSize = 18,
              insets = { left = 6, right = 6, top = 6, bottom = 6 } },
    window = { bgFile = A .. "hall", edgeFile = A .. "edge_iron", tile = true, tileSize = 384, edgeSize = 22,
               insets = { left = 7, right = 7, top = 7, bottom = 7 } },
    plain = { bgFile = A .. "white", tile = true, tileSize = 8, insets = { left = 0, right = 0, top = 0, bottom = 0 } },
  }
  if TCF.UI then
    TCF.UI.BACKDROP_PANEL = self.backdrops.card
    TCF.UI.BACKDROP_DIALOG = self.backdrops.heavy
  end
  self.float = { normal = self.F.dmg, big = self.F.dmgBig, dy = 40 }
end

---------------------------------------------------------------- little helpers
local function Tex(parent, layer, sub, file, blend)
  local t = parent:CreateTexture(nil, layer or "ARTWORK", nil, sub or 0)
  if file then t:SetTexture(A .. file) end
  if blend then t:SetBlendMode(blend) end
  return t
end
local function Lvl(f, parent, d)
  if f.SetFrameLevel and parent and parent.GetFrameLevel and parent:GetFrameLevel() then pcall(f.SetFrameLevel, f, parent:GetFrameLevel() + d) end
end
local function num(v, d) v = tonumber(v); return v or d end

-- three slices of a 256 x 64 picture: end caps 24 px of it, as wide as the button's height allows
local CAPU = 24 / 256
local function Slices(b, layer, sub, file, blend)
  local s = {}
  for i = 1, 3 do s[i] = Tex(b, layer, sub, file, blend) end
  s[1]:SetTexCoord(0, CAPU, 0, 1); s[2]:SetTexCoord(CAPU, 1 - CAPU, 0, 1); s[3]:SetTexCoord(1 - CAPU, 1, 0, 1)
  s[1]:SetPoint("TOPLEFT"); s[1]:SetPoint("BOTTOMLEFT")
  s[3]:SetPoint("TOPRIGHT"); s[3]:SetPoint("BOTTOMRIGHT")
  s[2]:SetPoint("TOPLEFT", s[1], "TOPRIGHT"); s[2]:SetPoint("BOTTOMRIGHT", s[3], "BOTTOMLEFT")
  s.file = file
  function s:Size(w, h)
    local cap = max(2, min(h * 24 / 64, w / 2 - 1))
    self[1]:SetWidth(cap); self[3]:SetWidth(cap)
  end
  function s:File(file)
    if self.file == file then return end
    self.file = file
    for i = 1, 3 do self[i]:SetTexture(A .. file) end
    -- (the slices' texture coordinates again: a new file can reset them)
    self[1]:SetTexCoord(0, CAPU, 0, 1); self[2]:SetTexCoord(CAPU, 1 - CAPU, 0, 1); self[3]:SetTexCoord(1 - CAPU, 1, 0, 1)
  end
  function s:Show(on) for i = 1, 3 do self[i]:SetShown(on and true or false) end end
  function s:Color(r, g, b, a) for i = 1, 3 do self[i]:SetVertexColor(r, g, b, a or 1) end end
  return s
end

---------------------------------------------------------------- buttons
-- The hammered iron plate: normal, pressed (darker, lit from below, the text a pixel down), greyed; the
-- chosen one (LockHighlight, the tabs' and switches' lit state) gets banner-coloured enamel and a gold
-- rim; the mouse over it a warm torch light. Every click, tooltip and state stays the button's own.
local function ButtonLook(b)
  local S = TCF.SKIN
  local base = Slices(b, "BACKGROUND", 1, "btn_n")
  b.skinBase = base
  local fs = b:CreateFontString(nil, "OVERLAY")
  fs:SetPoint("CENTER", 0, 1)
  if b.SetFontString then b:SetFontString(fs) end
  b.skinFS = fs
  local st = { hover = false, down = false, sel = false, size = 12 }
  b.skinState = st
  local function layout()
    local w, h = num(b:GetWidth(), 100), num(b:GetHeight(), 22)
    base:Size(w, h)
    if b.skinSel then b.skinSel:Size(w, h); b.skinRim:Size(w, h) end
    if b.skinGlow then b.skinGlow:Size(w, h) end
  end
  b.skinLayout = layout
  local function fonts()
    local sz = st.size
    local n = st.sel and BtnFont(sz, "s") or BtnFont(sz, "n")
    b.skinSet = true
    b:SetNormalFontObject(n)
    if b.SetHighlightFontObject then b:SetHighlightFontObject(st.sel and n or BtnFont(sz, "h")) end
    if b.SetDisabledFontObject then b:SetDisabledFontObject(BtnFont(sz, "d")) end
    b.skinSet = nil
  end
  local function paint()
    local enabled = not b.IsEnabled or b:IsEnabled()
    if not enabled then base:File("btn_d")
    elseif st.down then base:File("btn_p")
    else base:File("btn_n") end
    -- the plate a shade darker than the raw iron, so the text stands out (lighter under the mouse)
    local k = (not enabled) and 0.9 or st.hover and 0.92 or 0.74
    base:Color(k, k * 0.97, k * 0.94)
    if st.sel and not b.skinSel then
      b.skinSel = Slices(b, "BACKGROUND", 2, "btn_enamel")
      b.skinRim = Slices(b, "BORDER", 1, "btn_rim")
      layout()
    end
    if b.skinSel then
      local c = S:Lead()
      b.skinSel:Color(c[1], c[2], c[3]); b.skinSel:Show(st.sel)
      b.skinRim:Show(st.sel)
    end
    local glow = st.hover and enabled
    if glow and not b.skinGlow then
      b.skinGlow = Slices(b, "BORDER", 2, "btn_glow", "ADD")
      layout()
    end
    if b.skinGlow then b.skinGlow:Show(glow); b.skinGlow:Color(1, 1, 1, st.sel and 0.55 or 0.8) end
    fs:ClearAllPoints(); fs:SetPoint("CENTER", st.down and 1 or 0, st.down and 0 or 1)
  end
  b.skinPaint = paint
  -- the size: the caps follow it, the text size follows the height
  for _, k in ipairs({ "SetSize", "SetWidth", "SetHeight" }) do
    local orig = b[k]
    b[k] = function(self, ...)
      orig(self, ...)
      layout()
      local want = btnSizeFor(num(self:GetHeight(), 22))
      if want ~= st.base then st.base = want; st.size = want; fonts(); self:SkinFit() end
    end
  end
  -- fonts a page sets (the small tab font, the Casino's big switch) become the same step in Cinzel
  for _, k in ipairs({ "SetNormalFontObject", "SetHighlightFontObject", "SetDisabledFontObject" }) do
    local orig = b[k]
    b[k] = function(self, f)
      if self.skinSet or (type(f) == "string" and f:find("^TCFBanner_")) then return orig(self, f) end
      local name = type(f) == "string" and f or (f and f.GetName and f:GetName())
      st.base = btnRemapSize(name, btnSizeFor(num(self:GetHeight(), 22)))
      st.size = st.base; fonts(); self:SkinFit()
    end
  end
  -- the text steps down a size or two when it would not fit
  local setText = b.SetText
  function b:SkinFit()
    local w = num(self:GetWidth(), 0)
    if w <= 0 then return end
    local room = w - max(8, num(self:GetHeight(), 22) * 0.55)
    local sz = st.base or st.size
    if st.size ~= sz then st.size = sz; fonts() end
    local tw = num(fs:GetStringWidth(), 0)
    while tw > room and st.size > sz - 3 and st.size > 8 do
      st.size = st.size - 1; fonts()
      tw = num(fs:GetStringWidth(), 0)
    end
  end
  b.SetText = function(self, t)
    setText(self, t)
    self:SkinFit()
  end
  -- the lit state
  local lock, unlock = b.LockHighlight, b.UnlockHighlight
  b.LockHighlight = function(self) lock(self); if not st.sel then st.sel = true; fonts(); paint() end end
  b.UnlockHighlight = function(self) unlock(self); if st.sel then st.sel = false; fonts(); paint() end end
  -- greyed
  for _, k in ipairs({ "Enable", "Disable", "SetEnabled" }) do
    local orig = b[k]
    b[k] = function(self, ...) orig(self, ...); paint() end
  end
  -- the mouse: the page's own scripts still run (they are wrapped, whenever they are set)
  local setScript = b.SetScript
  local wrap = {
    OnEnter = function(fn) return function(self, ...) st.hover = true; paint(); if fn then return fn(self, ...) end end end,
    OnLeave = function(fn) return function(self, ...) st.hover = false; st.down = false; paint(); if fn then return fn(self, ...) end end end,
    OnMouseDown = function(fn) return function(self, ...) if not self.IsEnabled or self:IsEnabled() then st.down = true; paint() end; if fn then return fn(self, ...) end end end,
    OnMouseUp = function(fn) return function(self, ...) st.down = false; paint(); if fn then return fn(self, ...) end end end,
  }
  b.SetScript = function(self, what, fn)
    local w = wrap[what]
    if w then return setScript(self, what, w(fn)) end
    return setScript(self, what, fn)
  end
  for k in pairs(wrap) do b:SetScript(k, nil) end
  if b.SetPushedTextOffset then b:SetPushedTextOffset(0, 0) end
  st.base = btnSizeFor(num(b:GetHeight(), 22)); st.size = st.base
  fonts(); layout(); paint()
end
S.ButtonLook = ButtonLook

function S:MakeButton(parent, txt, w, h)
  local b = CreateFrame("Button", nil, parent)
  b:SetSize(w, h)
  ButtonLook(b)
  b:SetSize(w, h)
  b:SetText(txt)
  return b
end

---------------------------------------------------------------- panels
-- Big panels (the character column, the pages, the Casino table, the fight) are dark wood bound in
-- iron; everything smaller is a dark card with a thin bronze edge. Rows in a list get an accent line
-- and a warm light under the mouse.
local function RowHover(f)
  if f.skinRowHover then return end
  local glow = Tex(f, "BACKGROUND", 3, "btn_glow", "ADD")
  glow:SetTexCoord(0.1, 0.9, 0.2, 1)
  glow:SetPoint("TOPLEFT", 3, -3); glow:SetPoint("BOTTOMRIGHT", -3, 3)
  glow:SetVertexColor(1, 1, 1, 0.35); glow:Hide()
  f.skinRowHover = glow
  local function on() glow:Show(); if f.skinAccent then f.skinAccent:SetAlpha(1) end end
  local function off() glow:Hide(); if f.skinAccent then f.skinAccent:SetAlpha(0.7) end end
  f.SkinHover = function(_, v) if v then on() else off() end end
  if f.EnableMouseMotion then pcall(f.EnableMouseMotion, f, true) end
  local poll
  if f.HookScript then
    f:HookScript("OnEnter", on)
    f:HookScript("OnLeave", function(self)
      -- moving onto a button in the row keeps the light; a short watch turns it off once the mouse leaves
      if self.IsMouseOver and self:IsMouseOver() then
        if not poll then
          poll = CreateFrame("Frame", nil, self)
          poll:SetScript("OnUpdate", function(p)
            if not (self.IsMouseOver and self:IsMouseOver()) then off(); p:Hide() end
          end)
        end
        poll:Show()
      else off() end
    end)
  end
end
S.RowHover = RowHover

function S:Panel(f, w, h, alpha)
  if not f.SetBackdrop then return end
  w, h = num(w, 0), num(h, 0)
  local heavy = w >= 300 and h >= 240
  if heavy then
    f:SetBackdrop(self.backdrops.heavy)
    f:SetBackdropColor(0.60, 0.57, 0.54, alpha or 0.95)
    f:SetBackdropBorderColor(IRONC[1], IRONC[2], IRONC[3], 1)
    f.skinHeavy = true
    -- a soft darkening inside the iron, so text over the wood reads
    local v = Tex(f, "BACKGROUND", 2, "vignette")
    v:SetPoint("TOPLEFT", 6, -6); v:SetPoint("BOTTOMRIGHT", -6, 6); v:SetAlpha(0.75)
    f.skinVignette = v
  else
    f:SetBackdrop(self.backdrops.card)
    f:SetBackdropColor(CARD[1], CARD[2], CARD[3], alpha or 0.88)
    f:SetBackdropBorderColor(BRONZE[1], BRONZE[2], BRONZE[3], 1)
    -- a list row: an accent line on its left and the light under the mouse
    if w >= 300 and h >= 34 and h <= 72 then
      local c = self:Lead()
      local acc = Tex(f, "BORDER", 2, "white")
      acc:SetPoint("TOPLEFT", 3, -4); acc:SetPoint("BOTTOMLEFT", 3, 4); acc:SetWidth(2)
      acc:SetVertexColor(min(1, c[1] * 1.6), min(1, c[2] * 1.6), min(1, c[3] * 1.6), 1); acc:SetAlpha(0.7)
      f.skinAccent = acc
      RowHover(f)
    end
  end
end

---------------------------------------------------------------- showcases (the 3D models)
-- A model's box becomes a showcase: dark inside, a light behind the model, a glow on its floor, the
-- corners shaded, a banner-coloured line along the foot.
function S:Showcase(box, kind)
  if box.skinShowcase then return end
  box.skinShowcase = true
  local c = self:Lead()
  if box.SetBackdrop then
    box:SetBackdrop(self.backdrops.card)
    box:SetBackdropColor(0.03, 0.028, 0.03, 1)
    box:SetBackdropBorderColor(BRONZE[1], BRONZE[2], BRONZE[3], 1)
  end
  local back = Tex(box, "BACKGROUND", 2, "radial", "ADD")
  back:SetPoint("CENTER", 0, 4)
  local w, h = num(box:GetWidth(), 90), num(box:GetHeight(), 54)
  back:SetSize(w * 1.1, h * 1.6)
  back:SetVertexColor(TORCH[1] * 0.55, TORCH[2] * 0.45, TORCH[3] * 0.35, 1)
  local fl = Tex(box, "BACKGROUND", 3, "floor", "ADD")
  fl:SetPoint("BOTTOM", 0, 2); fl:SetSize(w * 0.9, h * 0.32)
  fl:SetVertexColor(min(1, c[1] * 1.5), min(1, c[2] * 1.5), min(1, c[3] * 1.5), 0.9)
  local v = Tex(box, "BORDER", 3, "vignette")
  v:SetPoint("TOPLEFT", 3, -3); v:SetPoint("BOTTOMRIGHT", -3, 3); v:SetAlpha(0.85)
  local line = Tex(box, "BORDER", 4, "white")
  line:SetPoint("BOTTOMLEFT", 4, 3); line:SetPoint("BOTTOMRIGHT", -4, 3); line:SetHeight(2)
  line:SetVertexColor(min(1, c[1] * 1.7), min(1, c[2] * 1.7), min(1, c[3] * 1.7), 1)
  box.skinGlow, box.skinFloor, box.skinLine = back, fl, line
  if box.SetHighlightTexture then
    box:SetHighlightTexture(A .. "radial", "ADD")
    local hl = box.GetHighlightTexture and box:GetHighlightTexture()
    if hl then hl:SetVertexColor(TORCH[1], TORCH[2], TORCH[3], 0.5) end
  end
end

-- the cat's stage in the character column: a lit showcase with the cat standing on a glowing floor
function S:Stage(stage, stageBg)
  local c = self:Lead()
  if stage.SetBackdrop then
    stage:SetBackdrop(self.backdrops.card)
    stage:SetBackdropColor(0.02, 0.02, 0.025, 1)
    stage:SetBackdropBorderColor(BRONZE[1], BRONZE[2], BRONZE[3], 1)
  end
  if stageBg then stageBg:SetColorTexture(0.035, 0.03, 0.035, 1) end
  local back = Tex(stage, "BACKGROUND", 2, "radial", "ADD")
  back:SetPoint("CENTER", 0, 18); back:SetSize(300, 300)
  back:SetVertexColor(TORCH[1] * 0.42, TORCH[2] * 0.36, TORCH[3] * 0.30, 1)
  local lead = Tex(stage, "BACKGROUND", 3, "radial", "ADD")
  lead:SetPoint("BOTTOM", 0, -60); lead:SetSize(320, 200)
  lead:SetVertexColor(c[1] * 0.8, c[2] * 0.8, c[3] * 0.8, 1)
  local fl = Tex(stage, "BACKGROUND", 4, "floor", "ADD")
  fl:SetPoint("BOTTOM", 0, 10); fl:SetSize(190, 40)
  fl:SetVertexColor(min(1, c[1] * 1.8 + 0.1), min(1, c[2] * 1.8 + 0.05), min(1, c[3] * 1.8), 0.9)
  local v = Tex(stage, "BORDER", 3, "vignette")
  v:SetPoint("TOPLEFT", 3, -3); v:SetPoint("BOTTOMRIGHT", -3, 3); v:SetAlpha(0.9)
  local line = Tex(stage, "BORDER", 4, "white")
  line:SetPoint("BOTTOMLEFT", 4, 3); line:SetPoint("BOTTOMRIGHT", -4, 3); line:SetHeight(2)
  line:SetVertexColor(min(1, c[1] * 1.7), min(1, c[2] * 1.7), min(1, c[3] * 1.7), 1)
  stage.skinFloor = fl
end

-- an icon button (the profession tabs, the header's small buttons): set in a small iron frame
function S:IconButton(b, kind)
  if b.skinIcon then return end
  b.skinIcon = true
  local fr = Tex(b, "OVERLAY", 6, "sq_n")
  fr:SetPoint("TOPLEFT", -4, 4); fr:SetPoint("BOTTOMRIGHT", 4, -4)
  -- only the frame of the square picture shows over the icon (its middle is nearly black: drawn behind)
  fr:SetTexCoord(0, 1, 0, 1)
  fr:SetDrawLayer("BACKGROUND", -2)
  b.skinFrame = fr
  if b.SetHighlightTexture then
    b:SetHighlightTexture(A .. "btn_glow", "ADD")
    local hl = b.GetHighlightTexture and b:GetHighlightTexture()
    if hl then hl:SetTexCoord(0.1, 0.9, 0, 1); hl:SetVertexColor(1, 1, 1, 0.6) end
  end
end

-- the compact window's round tab buttons: iron rings, the chosen one glowing in the banner colour
function S:RoundButton(b, size)
  if b.ring then b.ring:SetTexture(A .. "medal"); b.ring:SetVertexColor(1, 1, 1) end
  if b.glow then
    b.glow:SetTexture(A .. "radial")
    local c = self:Lead()
    b.glow:SetVertexColor(min(1, c[1] * 2 + 0.2), min(1, c[2] * 2 + 0.1), min(1, c[3] * 2), 1)
  end
  local plate = Tex(b, "BACKGROUND", -2, "radial")
  plate:SetPoint("CENTER"); plate:SetSize(size * 0.96, size * 0.96); plate:SetVertexColor(0, 0, 0, 0.9)
end

-- the fight: the zone's picture framed like a stage, darker at the edges, the cat on a banner-coloured
-- glow and each enemy on a warm one, its name over a dark fade
function S:FightScene(scene)
  if scene.skinVignette then scene.skinVignette:Hide() end   -- (the zone's picture stays bright)
  local v = Tex(scene, "BACKGROUND", 3, "vignette")
  v:SetPoint("TOPLEFT", 4, -4); v:SetPoint("BOTTOMRIGHT", -4, 4); v:SetAlpha(0.45)
  local c = self:Lead()
  local fl = Tex(scene, "BACKGROUND", 4, "floor", "ADD")
  fl:SetPoint("BOTTOM", scene, "BOTTOMLEFT", 95, 4); fl:SetSize(170, 34)
  fl:SetVertexColor(min(1, c[1] * 1.8 + 0.1), min(1, c[2] * 1.8 + 0.05), min(1, c[3] * 1.8), 0.95)
  local line = Tex(scene, "BORDER", 4, "white")
  line:SetPoint("BOTTOMLEFT", 6, 5); line:SetPoint("BOTTOMRIGHT", -6, 5); line:SetHeight(2)
  line:SetVertexColor(min(1, c[1] * 1.7), min(1, c[2] * 1.7), min(1, c[3] * 1.7), 1)
  scene.skinCatFloor = fl
end
function S:EnemySlot(f)
  local fl = Tex(f, "BACKGROUND", 0, "floor", "ADD")
  fl:SetPoint("BOTTOM", 0, -2); fl:SetSize(130, 28)
  fl:SetVertexColor(1, 0.42, 0.16, 0.75)
  if f.name then
    f.name:SetWidth(100)
    if f.name.SetWordWrap then f.name:SetWordWrap(true) end
    if f.name.SetMaxLines then f.name:SetMaxLines(2) end
    f.name:SetSpacing(1)
  end
  if f.name and f.top then
    local plate = Tex(f.top, "BACKGROUND", 0, "radial")
    plate:SetPoint("TOPLEFT", f.name, "TOPLEFT", -26, 8); plate:SetPoint("BOTTOMRIGHT", f.bar or f.name, "BOTTOMRIGHT", 26, -8)
    plate:SetVertexColor(0, 0, 0, 0.8)
    f.skinNamePlate = plate
  end
  f.skinFloor = fl
end

---------------------------------------------------------------- damage numbers
function S:FloatFont(big) return big and self.float.big or self.float.normal end

---------------------------------------------------------------- the Casino's sign
function S:CasinoSign(sign, plate, title, bulbs)
  if sign.SetBackdrop then sign:SetBackdrop(nil) end
  plate:SetTexture(A .. "sign")
  plate:ClearAllPoints(); plate:SetPoint("CENTER", 0, 2); plate:SetSize(330, 74)
  plate:SetTexCoord(0, 1, 0, 1)
  title:SetFontObject(self.F.sign)
  title:SetTextColor(1, 0.84, 0.46)
  for _, b in ipairs(bulbs or {}) do b:Hide(); b.Show = function() end end
end

---------------------------------------------------------------- leftovers: checks, bars, boxes, fonts
-- One pass over a frame and everything under it: WoW check boxes become iron boxes with a gold check,
-- status bars get a glassy fill and an iron frame, input boxes a dark inset, sliders an iron knob, and
-- text still in a WoW font gets this look's font (the text's own colour kept when the page set one).
local FONT_BACK
local function fontPairs(self)
  if FONT_BACK then return FONT_BACK end
  FONT_BACK = {}
  for from, to in pairs(self.fonts) do
    local a, b = _G[from], _G[to]
    if a and b then FONT_BACK[a] = b end
  end
  return FONT_BACK
end
local function same(a, b, c, x, y, z) return math.abs(a - x) < 0.01 and math.abs(b - y) < 0.01 and math.abs(c - z) < 0.01 end
local function fixFont(self, fs)
  if fs.skinFontDone == true or not fs.GetFontObject then return end
  local fo = fs:GetFontObject()
  local to = fo and fontPairs(self)[fo]
  if not to then return end
  local r, g, b, a = fs:GetTextColor()
  local dr, dg, db = fo:GetTextColor()
  fs:SetFontObject(to)
  if r and dr and not same(r, g, b, dr, dg, db) then fs:SetTextColor(r, g, b, a) end
end

local function checkLook(cb)
  cb:SetNormalTexture(A .. "check_box")
  cb:SetPushedTexture(A .. "sq_p")
  if cb.SetHighlightTexture then
    cb:SetHighlightTexture(A .. "radial", "ADD")
    local hl = cb.GetHighlightTexture and cb:GetHighlightTexture()
    if hl then hl:SetVertexColor(TORCH[1], TORCH[2], TORCH[3], 0.55) end
  end
  if cb.SetCheckedTexture then cb:SetCheckedTexture(A .. "check_mark") end
  if cb.SetDisabledCheckedTexture then
    cb:SetDisabledCheckedTexture(A .. "check_mark")
    local t = cb.GetDisabledCheckedTexture and cb:GetDisabledCheckedTexture()
    if t and t.SetDesaturated then t:SetDesaturated(true) end
  end
end

local function barLook(self, bar)
  local r, g, b, a = 1, 1, 1, 1
  if bar.GetStatusBarColor then r, g, b, a = bar:GetStatusBarColor() end
  bar:SetStatusBarTexture(A .. "bar")
  bar:SetStatusBarColor(r or 1, g or 1, b or 1, a or 1)
  local fr = CreateFrame("Frame", nil, bar, BT)
  fr:SetPoint("TOPLEFT", -3, 3); fr:SetPoint("BOTTOMRIGHT", 3, -3)
  Lvl(fr, bar, 1)
  if fr.SetBackdrop then
    fr:SetBackdrop({ edgeFile = A .. "edge_card", edgeSize = 8, insets = { left = 2, right = 2, top = 2, bottom = 2 } })
    fr:SetBackdropBorderColor(BRONZE[1] * 0.9, BRONZE[2] * 0.9, BRONZE[3] * 0.9, 1)
  end
  bar.skinFrame = fr
  -- the bar's dark trough
  for _, rg in ipairs({ bar:GetRegions() }) do
    if rg.GetDrawLayer and rg:GetDrawLayer() == "BACKGROUND" and rg.SetColorTexture and rg ~= bar:GetStatusBarTexture() then
      rg:SetColorTexture(0.02, 0.018, 0.016, 0.92)
    end
  end
end

local function editLook(self, eb)
  for _, k in ipairs({ "Left", "Middle", "Right" }) do local t = rawget(eb, k); if type(t) == "table" and t.Hide then t:Hide() end end
  local bg = CreateFrame("Frame", nil, eb, BT)
  bg:SetPoint("TOPLEFT", -6, 2); bg:SetPoint("BOTTOMRIGHT", 2, -2)
  Lvl(bg, eb, -1)
  if bg.SetBackdrop then
    bg:SetBackdrop(self.backdrops.card)
    bg:SetBackdropColor(0.02, 0.02, 0.02, 0.95)
    bg:SetBackdropBorderColor(BRONZE[1], BRONZE[2], BRONZE[3], 1)
  end
  eb.skinBox = bg
end

local function sliderLook(self, s)
  if s.SetBackdrop then
    s:SetBackdrop({ bgFile = A .. "white", edgeFile = A .. "edge_card", tile = true, tileSize = 8, edgeSize = 8,
                    insets = { left = 3, right = 3, top = 5, bottom = 5 } })
    s:SetBackdropColor(0.02, 0.02, 0.02, 1); s:SetBackdropBorderColor(BRONZE[1], BRONZE[2], BRONZE[3], 1)
  end
  if s.SetThumbTexture then
    s:SetThumbTexture(A .. "sq_n")
    local t = s.GetThumbTexture and s:GetThumbTexture()
    if t and t.SetSize then t:SetSize(14, 18) end
  end
end

function S:Apply(root, depth)
  if not root then return end
  depth = depth or 0
  if depth > 40 then return end
  local kind = root.GetObjectType and root:GetObjectType()
  if not root.skinApplied then
    root.skinApplied = true
    if kind == "CheckButton" and num(root:GetWidth(), 0) <= 34 and not root.skinBase then checkLook(root)
    elseif kind == "StatusBar" then barLook(self, root)
    elseif kind == "EditBox" and (type(rawget(root, "Left")) == "table" or type(rawget(root, "Middle")) == "table" or root.inputBox) then editLook(self, root)
    elseif kind == "Slider" then sliderLook(self, root) end
  end
  if root.GetRegions then
    for _, r in ipairs({ root:GetRegions() }) do
      if r.GetObjectType and r:GetObjectType() == "FontString" then fixFont(self, r) end
    end
  end
  if root.GetChildren then
    for _, c in ipairs({ root:GetChildren() }) do self:Apply(c, depth + 1) end
  end
end


---------------------------------------------------------------- the stats as tiles and a ledger
-- The character column's stat lines (one text the window fills on every refresh) are shown as six tiles
-- (a big number over a small label: Power, DPS, Health, Armor, Crit, Item level) and a two-column ledger for
-- the rest. The same words and numbers; if the text ever comes in a shape this does not know, the plain
-- lines show as before.
local function plainText(t)
  return (tostring(t or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""))
end
local function splitStats(t)
  local tiles, ledger = {}, {}
  local n = 0
  for line in (plainText(t) .. "\n"):gmatch("(.-)\n") do
    n = n + 1
    for seg in (line .. "   "):gmatch("(.-)%s%s%s+") do
      seg = seg:match("^%s*(.-)%s*$")
      if seg ~= "" then
        local l, v = seg:match("^(.-):%s*(.+)$")
        if l then ledger[#ledger + 1] = { l, v }
        else
          l, v = seg:match("^(.-)%s+([%-%d][%d,%.%%]*)$")
          if not l then return nil end
          tiles[#tiles + 1] = { l, v }
        end
      end
    end
  end
  if #tiles ~= 6 or #ledger < 1 or #ledger > 6 then return nil end
  return tiles, ledger
end

function S:StatGrid(win)
  local P = win.parts or {}
  local src, left = P.statLines, P.left
  if not (src and left) then return end
  local g = CreateFrame("Frame", nil, left)
  g:SetPoint("TOPLEFT", left, "TOPLEFT", 10, -399); g:SetSize(296, 148)
  Lvl(g, left, 2)
  local TW, TH, GAP = 96, 28, 4
  local tiles, rows = {}, {}
  for i = 1, 6 do
    local t = CreateFrame("Frame", nil, g)
    t:SetSize(TW, TH)
    t:SetPoint("TOPLEFT", g, "TOPLEFT", ((i - 1) % 3) * (TW + GAP), -floor((i - 1) / 3) * (TH + GAP))
    local bg = Tex(t, "BACKGROUND", 1, "tile"); bg:SetAllPoints()
    t.val = t:CreateFontString(nil, "OVERLAY"); t.val:SetFontObject(self.F.statVal); t.val:SetPoint("TOP", 0, -3)
    t.lbl = t:CreateFontString(nil, "OVERLAY"); t.lbl:SetFontObject(self.F.statLbl); t.lbl:SetPoint("BOTTOM", 0, 3)
    tiles[i] = t
  end
  for i = 1, 6 do
    local r = CreateFrame("Frame", nil, g)
    r:SetSize(296, 15)
    r:SetPoint("TOPLEFT", g, "TOPLEFT", 0, -(2 * TH + GAP + 7) - (i - 1) * 15)
    r.lbl = r:CreateFontString(nil, "OVERLAY"); r.lbl:SetFontObject(self.F.ledLbl); r.lbl:SetPoint("LEFT", 4, 0)
    r.val = r:CreateFontString(nil, "OVERLAY"); r.val:SetFontObject(self.F.ledVal); r.val:SetPoint("RIGHT", -4, 0)
    local ln = Tex(r, "BACKGROUND", 1, "white"); ln:SetHeight(1)
    ln:SetPoint("BOTTOMLEFT", 2, 0); ln:SetPoint("BOTTOMRIGHT", -2, 0); ln:SetVertexColor(BRONZE[1], BRONZE[2], BRONZE[3], 0.16)
    rows[i] = r
  end
  local function fill(t)
    local tl, ld = splitStats(t)
    if not tl then g:Hide(); src:SetAlpha(1); return end
    g:Show(); src:SetAlpha(0)
    for i, tile in ipairs(tiles) do
      tile.val:SetText(tl[i][2]); tile.lbl:SetText(tl[i][1])
      -- Power leads, in gold (as the plain lines have it)
      if i == 1 then tile.val:SetTextColor(GOLD[1], GOLD[2], GOLD[3]) else tile.val:SetTextColor(0.98, 0.95, 0.88) end
    end
    for i, r in ipairs(rows) do
      local e = ld[i]
      r:SetShown(e and true or false)
      if e then r.lbl:SetText(e[1]); r.val:SetText(e[2]) end
    end
  end
  local set = src.SetText
  src.SetText = function(self, t) set(self, t); fill(t) end
  src.skinFontDone = true
  if src.GetText and src:GetText() then fill(src:GetText()) end
  win.skinStats = g
end

-- the XP bar: a deep violet glow in a bronze-edged trough, its numbers in the look's font
function S:XPBar(win)
  local P = win.parts or {}
  local xp = P.xp
  if not xp then return end
  if xp.SetStatusBarTexture then xp:SetStatusBarTexture(A .. "bar") end
  if xp.SetStatusBarColor then xp:SetStatusBarColor(0.60, 0.30, 0.95) end
  local sheen = Tex(xp, "OVERLAY", 1, "fade"); sheen:SetAllPoints(); sheen:SetTexCoord(0, 1, 1, 0)
  sheen:SetVertexColor(1, 1, 1, 0.12); sheen:SetBlendMode("ADD")
  if P.xpText then P.xpText:SetFontObject(self.fonts.GameFontHighlightSmall); P.xpText.skinFontDone = true end
end

---------------------------------------------------------------- compact: two war banners beside the cat
-- The compact window's character view leaves room either side of the cat's column: a tall war banner hangs
-- in each, the lead colour with gold trim and the crest, so the narrow window is framed like a hall.
function S:CompactBanners(win)
  local P = win.parts or {}
  if not P.left then return end
  local list = {}
  for k, side in ipairs({ "LEFT", "RIGHT" }) do
    local f = CreateFrame("Frame", nil, win)
    f:SetSize(74, 214)
    Lvl(f, win, 3)
    local sh = Tex(f, "BACKGROUND", 0, "radial"); sh:SetPoint("CENTER", 3, -6); sh:SetSize(124, 290); sh:SetVertexColor(0, 0, 0, 0.75)
    local cloth = Tex(f, "BACKGROUND", 1, "standard"); cloth:SetAllPoints()
    local trim = Tex(f, "BORDER", 1, "standard_trim"); trim:SetAllPoints()
    local crest = Tex(f, "ARTWORK", 1, "crest"); crest:SetSize(56, 56); crest:SetPoint("CENTER", 0, 12)
    local rod = Tex(f, "ARTWORK", 2, "rod"); rod:SetSize(96, 14); rod:SetPoint("BOTTOM", f, "TOP", 0, -6)
    if side == "RIGHT" then crest:SetTexCoord(1, 0, 0, 1) end
    f.cloth = cloth
    list[k] = f
  end
  win.skinCompactBanners = list
end
function S:PlaceCompactBanners(win, show)
  local list = win.skinCompactBanners
  if not list then return end
  local P = win.parts
  local c = self:Lead()
  for k, f in ipairs(list) do
    f:ClearAllPoints()
    if show then
      if k == 1 then f:SetPoint("TOPRIGHT", P.left, "TOPLEFT", -22, -40) else f:SetPoint("TOPLEFT", P.left, "TOPRIGHT", 22, -40) end
      f.cloth:SetVertexColor(c[1] * 1.3, c[2] * 1.3, c[3] * 1.3)
    end
    f:SetShown(show and true or false)
  end
end

---------------------------------------------------------------- chess, the fight's ability bar and log
function S:ChessBoard(tex)
  tex:SetTexture(A .. "chess_board")
  tex:SetTexCoord(0, 1, 0, 1)
end

-- the ability icons sit in a dark iron tray, each in its own iron slot; the fight log below gets a dark inset
function S:AbilityBar(abar, page)
  -- an iron action bar as wide as the icons on it (the count changes as abilities are trained)
  local holder = CreateFrame("Frame", nil, abar)
  holder:SetPoint("CENTER"); holder:SetSize(100, 38)
  Lvl(holder, abar, -1)
  local plate = Slices(holder, "BACKGROUND", 0, "btn_p")
  plate:Color(0.55, 0.53, 0.51)
  local shade = Tex(holder, "BACKGROUND", 1, "tray"); shade:SetPoint("TOPLEFT", 6, -5); shade:SetPoint("BOTTOMRIGHT", -6, 5)
  holder:SetScript("OnUpdate", function(h)
    local n = abar.count or 0
    if n == h.n then return end
    h.n = n
    h:SetShown(n > 0)
    local w = n * 34 - 4 + 22
    h:SetWidth(w); plate:Size(w, 38)
  end)
  local log = page and page.advLogText
  if log and page.advLogH then
    local card = CreateFrame("Frame", nil, page, BT)
    card:SetPoint("TOPLEFT", log, "TOPLEFT", -8, 6)
    card:SetPoint("BOTTOMRIGHT", log, "TOPRIGHT", 8, -(page.advLogH + 4))
    Lvl(card, page, 0)
    if card.SetBackdrop then
      card:SetBackdrop(self.backdrops.card)
      card:SetBackdropColor(0.02, 0.018, 0.016, 0.55)
      card:SetBackdropBorderColor(BRONZE[1], BRONZE[2], BRONZE[3], 0.55)
    end
    page.skinLogCard = card
  end
end
function S:AbilitySlot(b)
  local fr = Tex(b, "BACKGROUND", -2, "sq_n")
  fr:SetPoint("TOPLEFT", -3, 3); fr:SetPoint("BOTTOMRIGHT", 3, -3)
end

---------------------------------------------------------------- the window
local NAV_W = 176          -- the navigation column (the pages move right by this much)
function S:NavW(mode) if mode == "compact" then return 0 end; return NAV_W end

-- the sidebar's groups: the tabs in each (the text tabs' numbers, UI.lua)
local NAV = {
  { title = "Character", tabs = { "Gear", "Appearance", "Adventure" } },
  { title = "Make", tabs = { "Professions", "Quests", "Shop" } },
  { title = "Play", tabs = { "Casino", "Leaderboard" } },
}

local function frameWindow(self, win)
  local P = win.parts
  if win.SetBackdrop then
    win:SetBackdrop(self.backdrops.window)
    win:SetBackdropColor(1, 1, 1, 1)
    win:SetBackdropBorderColor(IRONC[1], IRONC[2], IRONC[3], 1)
  end
  -- the hall's light: darker towards the edges, a faint warm glow from above
  local vig = Tex(win, "BACKGROUND", 1, "vignette")
  vig:SetPoint("TOPLEFT", 7, -7); vig:SetPoint("BOTTOMRIGHT", -7, 7); vig:SetAlpha(0.85)
  local warm = Tex(win, "BACKGROUND", 1, "radial", "ADD")
  warm:SetPoint("TOPLEFT", win, "TOPLEFT", 120, 160); warm:SetPoint("BOTTOMRIGHT", win, "TOPRIGHT", -120, -300)
  warm:SetVertexColor(TORCH[1] * 0.10, TORCH[2] * 0.07, TORCH[3] * 0.05, 1)
  win.skinHallLight = warm
  -- the header: darker stone under the title, an iron band under it, iron brackets at the corners
  local shade = Tex(win, "BACKGROUND", 2, "fade")
  shade:SetPoint("TOPLEFT", 7, -7); shade:SetPoint("TOPRIGHT", -7, -7); shade:SetHeight(40)
  shade:SetTexCoord(0, 1, 1, 0); shade:SetAlpha(0.7)
  local band = Tex(win, "BORDER", 2, "band")
  band:SetPoint("TOPLEFT", 8, -40); band:SetPoint("TOPRIGHT", -8, -40); band:SetHeight(10)
  win.skinBand = band
  local corners = {}
  for i, pt in ipairs({ "TOPLEFT", "TOPRIGHT", "BOTTOMLEFT", "BOTTOMRIGHT" }) do
    local holder = CreateFrame("Frame", nil, win)
    holder:SetAllPoints(); Lvl(holder, win, 30)
    local c = Tex(holder, "OVERLAY", 5, "corner")
    c:SetSize(46, 46); c:SetPoint(pt, pt:find("LEFT") and -3 or 3, pt:find("TOP") and 3 or -3)
    local l, r = 0, 1
    local t, b = 0, 1
    if pt:find("RIGHT") then l, r = 1, 0 end
    if pt:find("BOTTOM") then t, b = 1, 0 end
    c:SetTexCoord(l, r, t, b)
    corners[i] = holder
  end
  win.skinCorners = corners
  -- title and version
  if P.title then P.title:SetFontObject(self.F.title); P.title:ClearAllPoints(); P.title:SetPoint("TOPLEFT", 24, -14) end
  if P.ver then P.ver:SetFontObject(self.F.version) end
  -- TapCoins on an iron plaque
  if P.coins then
    P.coins:SetFontObject(self.F.coins)
    local plaque = CreateFrame("Frame", nil, win)
    plaque:SetPoint("TOPLEFT", P.coins, "TOPLEFT", -14, 7); plaque:SetPoint("BOTTOMRIGHT", P.coins, "BOTTOMRIGHT", 14, -7)
    Lvl(plaque, win, 2)
    -- the number sits on the plaque (a frame draws over its parent's text)
    if P.coins.SetParent then P.coins:SetParent(plaque) end
    local s = Slices(plaque, "BACKGROUND", 3, "btn_p")
    plaque:SetScript("OnSizeChanged", function(f, w, h) s:Size(num(w, 100), num(h, 30)) end)
    s:Size(120, 30)
    win.skinCoinPlaque, win.skinCoinSlices = plaque, s
  end
  -- the Treasure Bag in an iron square
  if P.bagBtn then
    local fr = Tex(P.bagBtn, "BACKGROUND", -1, "sq_n")
    fr:SetPoint("TOPLEFT", -5, 5); fr:SetPoint("BOTTOMRIGHT", 5, -5)
    if P.bagBtn.SetHighlightTexture then
      P.bagBtn:SetHighlightTexture(A .. "radial", "ADD")
      local hl = P.bagBtn:GetHighlightTexture(); if hl then hl:SetVertexColor(TORCH[1], TORCH[2], TORCH[3], 0.6) end
    end
  end
  if P.bagLabel then P.bagLabel:SetFontObject(self.F.bag) end
  -- the close button: an iron square with an engraved X
  if P.close then
    local c = P.close
    c:SetSize(28, 28); c:ClearAllPoints(); c:SetPoint("TOPRIGHT", -12, -10)
    c:SetNormalTexture(A .. "close_n"); c:SetPushedTexture(A .. "close_p")
    if c.SetHighlightTexture then
      c:SetHighlightTexture(A .. "radial", "ADD")
      local hl = c:GetHighlightTexture(); if hl then hl:SetVertexColor(1, 0.35, 0.15, 0.7) end
    end
    if c.SetDisabledTexture then c:SetDisabledTexture(A .. "close_p") end
  end
  if P.bagLabel and P.bagBtn then P.bagLabel:ClearAllPoints(); P.bagLabel:SetPoint("RIGHT", P.bagBtn, "LEFT", -10, 0) end
  -- the other small header buttons in the same iron squares
  if win.layoutButton then self:IconButton(win.layoutButton, "header") end
  for _, i in ipairs({ win.TAB_ACH, win.TAB_SETTINGS }) do
    local b = i and win.tabButtons and win.tabButtons[i]
    if b and not b.skinIcon then
      b.skinIcon = true
      local fr = Tex(b, "BACKGROUND", -1, "sq_n"); fr:SetPoint("TOPLEFT", -4, 4); fr:SetPoint("BOTTOMRIGHT", 4, -4)
    end
  end
  if win.faireButton then
    local fr = Tex(win.faireButton, "BACKGROUND", -1, "sq_n")
    fr:SetPoint("TOPLEFT", -4, 4); fr:SetPoint("BOTTOMRIGHT", 4, -4)
  end
end

-- one navigation pennant
local function NavRow(self, parent, label, icon, onClick)
  local b = CreateFrame("Button", nil, parent)
  b:SetSize(NAV_W - 38, 30)
  local cloth = Tex(b, "BACKGROUND", 1, "pennant")
  cloth:SetPoint("TOPLEFT", 0, 0); cloth:SetPoint("BOTTOMRIGHT", 0, 0)
  local trim = Tex(b, "BORDER", 1, "pennant_trim"); trim:SetAllPoints(cloth); trim:Hide()
  local glow = Tex(b, "BORDER", 2, "btn_glow", "ADD")
  glow:SetPoint("TOPLEFT", 0, -2); glow:SetPoint("BOTTOMRIGHT", -14, 2); glow:SetTexCoord(0.02, 0.98, 0, 1); glow:Hide()
  local ic = Tex(b, "ARTWORK", 1); ic:SetSize(20, 20); ic:SetPoint("LEFT", 12, 0)
  if icon then ic:SetTexture(TCF.Icon(icon)); ic:SetTexCoord(0.08, 0.92, 0.08, 0.92) end
  local icf = Tex(b, "ARTWORK", 0, "sq_n"); icf:SetPoint("TOPLEFT", ic, -3, 3); icf:SetPoint("BOTTOMRIGHT", ic, 3, -3)
  local fs = b:CreateFontString(nil, "OVERLAY")
  fs:SetFontObject(self.F.nav); fs:SetPoint("LEFT", ic, "RIGHT", 8, 0); fs:SetJustifyH("LEFT")
  fs:SetText(label)
  local cnt = b:CreateFontString(nil, "OVERLAY")
  cnt:SetFontObject(self.F.navCount); cnt:SetPoint("LEFT", fs, "RIGHT", 4, 0)
  b.count = cnt
  -- the tab's text ("Adventure (43)", colour codes and all): the name on the banner, the count after it
  function b:SetLabel(t)
    t = tostring(t or "")
    local plain = t:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")
    local name, rest = plain:match("^(.-)%s*(%(.*%))%s*$")
    if name and name ~= "" then
      fs:SetText(name)
      local col = t:match("|c(%x%x%x%x%x%x%x%x)%(") or t:match("|c(%x%x%x%x%x%x%x%x)")
      cnt:SetText(col and ("|c" .. col .. rest .. "|r") or rest)
    else
      fs:SetText(plain); cnt:SetText("")
    end
  end
  b.cloth, b.trim, b.glow, b.icon, b.label = cloth, trim, glow, ic, fs
  b.baseLabel = label
  local st = { hover = false, sel = false }
  function b:Paint()
    local c = S:Lead()
    -- (the chosen banner hangs longest, its point still clear of the pillar's iron band)
    if st.sel then
      cloth:SetVertexColor(c[1] * 1.25, c[2] * 1.25, c[3] * 1.25)
      trim:Show()
      fs:SetFontObject(S.F.navSel)
      self:SetWidth(NAV_W - 36)
    elseif st.hover then
      cloth:SetVertexColor(0.34, 0.24, 0.17)
      trim:Hide(); fs:SetFontObject(S.F.navHi)
      self:SetWidth(NAV_W - 39)
    else
      cloth:SetVertexColor(0.15, 0.135, 0.125)
      trim:Hide(); fs:SetFontObject(S.F.nav)
      self:SetWidth(NAV_W - 42)
    end
    glow:SetShown(st.hover)
    glow:SetAlpha(st.sel and 0.35 or 0.55)
  end
  function b:SetSelected(on) st.sel = on and true or false; self:Paint() end
  b:SetScript("OnEnter", function(self)
    st.hover = true; self:Paint()
    if self.tip then
      GameTooltip:SetOwner(self, "ANCHOR_RIGHT"); self.tip(GameTooltip); GameTooltip:Show()
    end
  end)
  b:SetScript("OnLeave", function(self) st.hover = false; self:Paint(); GameTooltip:Hide() end)
  b:SetScript("OnMouseDown", function() fs:SetPoint("LEFT", ic, "RIGHT", 9, -1) end)
  b:SetScript("OnMouseUp", function() fs:SetPoint("LEFT", ic, "RIGHT", 8, 0) end)
  b:SetScript("OnClick", onClick)
  b:Paint()
  return b
end

-- a square iron button with an icon (the sidebar's foot: Achievements, Compendium, Settings)
local function SquareButton(self, parent, icon, size, onClick)
  local b = CreateFrame("Button", nil, parent)
  b:SetSize(size, size)
  local fr = Tex(b, "BACKGROUND", 1, "sq_n"); fr:SetAllPoints()
  local ic = Tex(b, "ARTWORK", 1); ic:SetPoint("TOPLEFT", 6, -6); ic:SetPoint("BOTTOMRIGHT", -6, 6)
  ic:SetTexture(TCF.Icon(icon)); ic:SetTexCoord(0.08, 0.92, 0.08, 0.92)
  local sel = Tex(b, "BORDER", 1, "radial", "ADD"); sel:SetPoint("CENTER"); sel:SetSize(size * 1.7, size * 1.7); sel:Hide()
  local glow = Tex(b, "OVERLAY", 2, "btn_glow", "ADD"); glow:SetPoint("TOPLEFT", 3, -3); glow:SetPoint("BOTTOMRIGHT", -3, 3)
  glow:SetTexCoord(0.05, 0.3, 0, 1); glow:SetAlpha(0.6); glow:Hide()
  b.frame, b.icon, b.sel, b.glow = fr, ic, sel, glow
  function b:SetSelected(on)
    local c = S:Lead()
    sel:SetVertexColor(min(1, c[1] * 2), min(1, c[2] * 2), min(1, c[3] * 2), 1); sel:SetShown(on and true or false)
  end
  b:SetScript("OnEnter", function(self)
    glow:Show()
    if self.tip then GameTooltip:SetOwner(self, "ANCHOR_RIGHT"); self.tip(GameTooltip); GameTooltip:Show() end
  end)
  b:SetScript("OnLeave", function() glow:Hide(); GameTooltip:Hide() end)
  b:SetScript("OnMouseDown", function() fr:SetTexture(A .. "sq_p"); ic:SetPoint("TOPLEFT", 7, -7); ic:SetPoint("BOTTOMRIGHT", -5, 5) end)
  b:SetScript("OnMouseUp", function() fr:SetTexture(A .. "sq_n"); ic:SetPoint("TOPLEFT", 6, -6); ic:SetPoint("BOTTOMRIGHT", -6, 6) end)
  b:SetScript("OnClick", onClick)
  return b
end

local function buildSidebar(self, win)
  local names = win.tabNames or {}
  local byName = {}
  for i, n in ipairs(names) do byName[n] = i end
  local icons = TCF.WIN_TAB_ICONS or {}
  local nav = CreateFrame("Frame", nil, win)
  nav:SetPoint("TOPLEFT", win, "TOPLEFT", 7, -46)
  nav:SetPoint("BOTTOMLEFT", win, "BOTTOMLEFT", 7, 7)
  nav:SetWidth(NAV_W - 10)
  Lvl(nav, win, 4)
  win.skinNav = nav
  local wood = Tex(nav, "BACKGROUND", 0, "pillar"); wood:SetAllPoints(); wood:SetVertexColor(0.85, 0.8, 0.76)
  local v = Tex(nav, "BACKGROUND", 1, "vignette"); v:SetAllPoints(); v:SetAlpha(0.6)
  -- an iron band down its right side
  local band = Tex(nav, "BORDER", 0, "band")
  band:SetSize(10, 10)
  band:SetPoint("TOPRIGHT", nav, "TOPRIGHT", 3, 4); band:SetPoint("BOTTOMRIGHT", nav, "BOTTOMRIGHT", 3, -2)
  band:SetTexCoord(0, 0, 1, 0, 0, 1, 1, 1)
  -- the pole the banners hang on
  local pole = Tex(nav, "BORDER", 1, "pole")
  pole:SetWidth(12); pole:SetPoint("TOPLEFT", 12, -4); pole:SetPoint("BOTTOMLEFT", 12, 52)
  local lead = self:Lead()
  -- the war standard at the top: the banner colour, gold trim and the faction's crest embroidered in gold
  local stdW, stdH = 104, 118
  local std = CreateFrame("Button", nil, nav)
  std:SetSize(stdW, stdH); std:SetPoint("TOP", nav, "TOP", 8, -12)
  local cloth = Tex(std, "BACKGROUND", 1, "standard"); cloth:SetAllPoints()
  local trim = Tex(std, "BORDER", 1, "standard_trim"); trim:SetAllPoints()
  local crest = Tex(std, "ARTWORK", 1, "crest"); crest:SetSize(80, 80); crest:SetPoint("CENTER", 0, 10)
  local rod = Tex(nav, "ARTWORK", 2, "rod"); rod:SetSize(stdW + 34, 18); rod:SetPoint("BOTTOM", std, "TOP", -6, -8)
  local shadow = Tex(nav, "BACKGROUND", 2, "radial"); shadow:SetPoint("CENTER", std, "CENTER", 3, -4); shadow:SetSize(stdW * 1.5, stdH * 1.3)
  shadow:SetVertexColor(0, 0, 0, 0.7)
  win.skinStandard = { frame = std, cloth = cloth, crest = crest }
  function win:SkinPaintStandard()
    local k = S:LeadKey()
    local c = LEADS[k]
    cloth:SetVertexColor(c[1] * 1.3, c[2] * 1.3, c[3] * 1.3)
  end
  win:SkinPaintStandard()
  std:SetScript("OnClick", function()
    local ui = TCF.db.ui
    local order = { nil, "horde", "alliance" }
    local now = ui.bannerColor
    if now == nil then ui.bannerColor = "horde" elseif now == "horde" then ui.bannerColor = "alliance" else ui.bannerColor = nil end
    TCF:PlaySound("click")
    if ReloadUI then ReloadUI() end
  end)
  std:SetScript("OnEnter", function(s)
    GameTooltip:SetOwner(s, "ANCHOR_RIGHT")
    GameTooltip:AddLine("Banner colour", 1, 0.82, 0)
    local pick = TCF.db.ui.bannerColor
    GameTooltip:AddLine(pick == "horde" and "Horde red." or pick == "alliance" and "Alliance blue." or "Your faction's colour.", 1, 1, 1, true)
    GameTooltip:AddLine("Click to change it. Your UI reloads.", 0.7, 0.7, 0.7, true)
    GameTooltip:Show()
  end)
  std:SetScript("OnLeave", function() GameTooltip:Hide() end)

  -- the groups
  local rows = {}
  win.navButtons = rows
  local y = -12 - stdH - 14
  for _, g in ipairs(NAV) do
    local h = nav:CreateFontString(nil, "OVERLAY"); h:SetFontObject(self.F.section)
    h:SetPoint("TOPLEFT", nav, "TOPLEFT", 26, y); h:SetText(g.title)
    local rl = Tex(nav, "ARTWORK", 1, "line"); rl:SetHeight(8)
    rl:SetPoint("LEFT", h, "RIGHT", 6, 0); rl:SetPoint("RIGHT", nav, "TOPRIGHT", -14, y - 7)
    rl:SetAlpha(0.55)
    y = y - 18
    for _, n in ipairs(g.tabs) do
      local i = byName[n]
      if i then
        local info = icons[n] or {}
        local r = NavRow(self, nav, n, info[1], function() win:ClickTab(i); TCF:PlaySound("click") end)
        r:SetPoint("TOPLEFT", nav, "TOPLEFT", 21, y)
        r.tab = i
        if info[2] then r.tip = function(tt) tt:AddLine(n, 1, 0.82, 0); tt:AddLine(info[2], 1, 1, 1, true) end end
        -- the text tab's label (with its green count) shows on the banner too
        local tab = win.tabButtons and win.tabButtons[i]
        if tab and tab.SetText then
          local set = tab.SetText
          tab.SetText = function(s, t) set(s, t); r:SetLabel(t) end
          local cur = tab.GetText and tab:GetText()
          if cur then r:SetLabel(cur) end
        end
        rows[i] = r
        y = y - 33
      end
    end
    y = y - 8
  end
  -- the foot: Achievements, the Compendium and Settings
  local foot = {}
  local defs = {
    { tab = win.TAB_ACH, icon = "Achievement_General", title = "Achievements", tip = "Achievements you earned and the ones still to get." },
    { icon = "INV_Misc_Book_09", title = "Compendium", tip = "Every skin, cosmetic, effect and piece of gear, what you have, and how to get the rest.",
      click = function() TCF:ToggleCompendium(); TCF:PlaySound("click") end },
    { tab = win.TAB_SETTINGS, icon = "INV_Misc_Gear_01", title = "Settings", tip = "Cat, display, chat and sound options, help and info." },
  }
  local size, gap = 38, 10
  local x0 = (NAV_W - 10 - (3 * size + 2 * gap)) / 2 + 6
  for k, d in ipairs(defs) do
    local b = SquareButton(self, nav, d.icon, size, d.click or function() win:ClickTab(d.tab); TCF:PlaySound("click") end)
    b:SetPoint("BOTTOMLEFT", nav, "BOTTOMLEFT", x0 + (k - 1) * (size + gap), 12)
    b.tip = function(tt) tt:AddLine(d.title, 1, 0.82, 0); tt:AddLine(d.tip, 1, 1, 1, true) end
    b.tab = d.tab
    if d.tab then rows[d.tab] = b end
    foot[k] = b
  end
  local base = Tex(nav, "BORDER", 2, "band"); base:SetHeight(10)
  base:SetPoint("BOTTOMLEFT", nav, "BOTTOMLEFT", 0, 58); base:SetPoint("BOTTOMRIGHT", nav, "BOTTOMRIGHT", 0, 58)
  win.navFoot = foot
end

-- the page's title and the line under it, over the page (the tab's name and what it is for)
local function buildTitle(self, win)
  local holder = CreateFrame("Frame", nil, win)
  holder:SetSize(560, 56)
  Lvl(holder, win, 3)
  local t = holder:CreateFontString(nil, "OVERLAY"); t:SetFontObject(self.F.page)
  t:SetPoint("BOTTOMLEFT", holder, "BOTTOMLEFT", 4, 20); t:SetJustifyH("LEFT")
  local sub = holder:CreateFontString(nil, "OVERLAY"); sub:SetFontObject(self.F.pageSub)
  sub:SetPoint("BOTTOMLEFT", holder, "BOTTOMLEFT", 5, 4); sub:SetJustifyH("LEFT")
  local rule = Tex(holder, "ARTWORK", 1, "line"); rule:SetHeight(12)
  rule:SetPoint("LEFT", t, "RIGHT", 12, -3); rule:SetPoint("RIGHT", holder, "BOTTOMRIGHT", -2, 30)
  rule:SetAlpha(0.8)
  local lead = Tex(holder, "ARTWORK", 2, "white"); lead:SetSize(3, 24)
  lead:SetPoint("RIGHT", t, "LEFT", -6, 1)
  win.skinTitle = { frame = holder, title = t, sub = sub, rule = rule, lead = lead }
end

local SUBS = {
  Achievements = "Achievements you earned and the ones still to get.",
  Settings = "Cat, display, chat and sound options, help and info.",
}
local function titleFor(win)
  local names = win.tabNames or {}
  local name = names[win.tab] or ""
  local info = TCF.WIN_TAB_ICONS and TCF.WIN_TAB_ICONS[name]
  local sub = info and info[2] or SUBS[name] or ""
  if win.tab == win.TAB_CASINO then
    local cv = TCF.casinoView
    if cv and cv.Section and cv:Section() == "party" then name = "Party Games" end
  end
  return name, sub
end

local function placeTitle(self, win, mode)
  local T = win.skinTitle
  if not T then return end
  local P = win.parts
  local f = T.frame
  f:ClearAllPoints()
  if mode == "compact" then f:Hide(); return end
  f:Show()
  local wide = win.IsWideView and win:IsWideView()
  if wide then
    -- the Casino: right of its sign
    local x = 16 + NAV_W + 316 + 24
    f:SetPoint("BOTTOMLEFT", win, "TOPLEFT", x, -106 + 2)
    f:SetWidth(max(200, num(win.layoutW, 920) - x - 20))
  else
    f:SetPoint("BOTTOMLEFT", P.right, "TOPLEFT", 8, 2)
    f:SetWidth(548)
  end
  local name, sub = titleFor(win)
  T.title:SetText(name)
  T.sub:SetText(sub)
  local c = self:Lead()
  T.lead:SetVertexColor(min(1, c[1] * 1.7), min(1, c[2] * 1.7), min(1, c[3] * 1.7), 1)
end

-- the quick page change: the new page and its title fade in
local function fadeIn(win, frames)
  local d = win.skinFader
  if not d then
    d = CreateFrame("Frame", nil, win)
    d:Hide()
    d:SetScript("OnUpdate", function(s, e)
      s.t = s.t + (e or 0)
      local a = min(1, s.t / 0.16)
      for _, f in ipairs(s.list) do f:SetAlpha(a) end
      if a >= 1 then s:Hide() end
    end)
    win.skinFader = d
  end
  d.list, d.t = frames, 0
  for _, f in ipairs(frames) do f:SetAlpha(0) end
  d:Show()
end

local function syncNav(self, win)
  local rows = win.navButtons or {}
  for i, r in pairs(rows) do r:SetSelected(i == win.tab) end
end

function S:AfterWindow(win)
  local P = win.parts or {}
  frameWindow(self, win)
  if P.left and P.right then
    buildSidebar(self, win)
    buildTitle(self, win)
  end
  -- the layout: the sidebar and the title follow the window's modes (full, narrow, compact)
  local apply = win.ApplyLayout
  if apply then
    function win:ApplyLayout(...)
      apply(self, ...)
      local mode = self.layoutMode or (self.LayoutMode and self:LayoutMode()) or "full"
      local side = mode ~= "compact"
      if self.skinNav then self.skinNav:SetShown(side) end
      if not side then
        -- compact: Achievements and Settings by the title again (the sidebar holds them in the other views)
        local achB = self.TAB_ACH and self.tabButtons and self.tabButtons[self.TAB_ACH]
        local setB = self.TAB_SETTINGS and self.tabButtons and self.tabButtons[self.TAB_SETTINGS]
        if achB then achB:Show() end
        if setB then setB:Show() end
        if P.coins then P.coins:SetFontObject(S.F.coinsSmall) end
      elseif P.coins then P.coins:SetFontObject(S.F.coins) end
      S:PlaceCompactBanners(self, (not side) and self.compactChar and true or false)
      if side then
        -- the text tabs stay (they keep the chosen state) but the banners take their place
        local icon = P.iconTabs or {}
        local folded = self.foldedTabs or {}
        for i, b in ipairs(self.tabButtons or {}) do if not folded[i] then b:Hide() end end
        if self.compIcon then self.compIcon:Hide() end
      end
      if side and P.coins then
        -- the TapCoins plaque clear of the close button, the bag clear of the plaque
        P.coins:ClearAllPoints(); P.coins:SetPoint("TOPRIGHT", self, "TOPRIGHT", -68, -17)
        if P.bagBtn then P.bagBtn:ClearAllPoints(); P.bagBtn:SetPoint("RIGHT", P.coins, "LEFT", -28, 0) end
      end
      local pl = self.skinCoinPlaque
      if pl and P.coins then
        -- compact: a tighter plaque, clear of the bag on its right and the ticket on its left
        local l, r = side and 14 or 10, side and 14 or 3
        pl:ClearAllPoints()
        pl:SetPoint("TOPLEFT", P.coins, "TOPLEFT", -l, 7); pl:SetPoint("BOTTOMRIGHT", P.coins, "BOTTOMRIGHT", r, -7)
      end
      placeTitle(S, self, mode)
    end
  end
  -- every tab change: the banners, the title, the new page's leftovers, a quick fade in
  local selected = win.OnTabSelected
  function win:OnTabSelected(i, ...)
    if selected then selected(self, i, ...) end
    syncNav(S, self)
    local pages = P.pages
    local pi = self.PageIndex and self:PageIndex() or self.tab
    local page = pages and pages[pi]
    if page then S:Apply(page) end
    if self.IsWideView and self:IsWideView() and TCF.casinoView then S:Apply(TCF.casinoView) end
    local list = {}
    if page and page:IsShown() then list[#list + 1] = page end
    if self.IsWideView and self:IsWideView() and TCF.casinoView then list[#list + 1] = TCF.casinoView end
    if self.skinTitle then list[#list + 1] = self.skinTitle.frame end
    fadeIn(self, list)
  end
  -- the stage, the XP bar and the rest of what the window holds
  if P.stage then
    local bg
    for _, r in ipairs({ P.stage:GetRegions() }) do
      if r.GetDrawLayer and r:GetDrawLayer() == "BACKGROUND" and r.SetColorTexture then bg = r end
    end
    self:Stage(P.stage, bg)
  end
  self:StatGrid(win)
  self:XPBar(win)
  self:CompactBanners(win)
  self:Apply(win)
  -- text a page sets later in a WoW font (a refresh) gets this look's font too: the page shown is looked
  -- over a few times a second
  local tick = CreateFrame("Frame", nil, win)
  tick.t = 0
  tick:SetScript("OnUpdate", function(s, e)
    s.t = s.t + (e or 0)
    if s.t < 0.4 then return end
    s.t = 0
    local pi = win.PageIndex and win:PageIndex() or win.tab
    local page = P.pages and pi and P.pages[pi]
    if page and page:IsShown() then S:Apply(page) end
    if TCF.casinoView and TCF.casinoView:IsShown() then S:Apply(TCF.casinoView) end
    if win.skinTitle and win.skinTitle.frame:IsShown() then
      local name = titleFor(win)
      if win.skinTitle.title:GetText() ~= name then win.skinTitle.title:SetText(name) end
    end
    if P.left and P.left:IsShown() then S:Apply(P.left) end
  end)
  if win.ApplyLayout then win:ApplyLayout() end
  syncNav(self, win)
  placeTitle(self, win, win.layoutMode or "full")
end
