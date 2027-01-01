-- TapCatForever: the Town Hub look (db.ui.skin = "town"). A browser-game style: your homestead is the
-- home screen (UI_Town.lua), every system opens in a gilded window over it, and the shared buttons,
-- panels and fonts get the gold and navy style here. Only the look changes; the classic look is untouched.
local ADDON, TCF = ...

local ART = TCF.ART_PATH .. "skin\\town\\"
local FONT = "Interface\\AddOns\\TapCatForever\\Fonts\\"
local BT = BackdropTemplateMixin and "BackdropTemplate" or nil

local S = { key = "town", name = "Town Hub", art = ART, nav = "town" }
TCF.SKINS.town = S
TCF.SKIN_ORDER[#TCF.SKIN_ORDER + 1] = "town"

S.colors = {
  panel = { 0.055, 0.075, 0.13, 0.92 }, border = { 1, 1, 1, 1 },
  gold = { 1, 0.82, 0.36 }, text = { 0.96, 0.93, 0.86 }, dim = { 0.62, 0.64, 0.70 },
  stage = { 0.09, 0.12, 0.21, 1 }, xp = { 0.62, 0.22, 0.86 }, hp = { 0.85, 0.16, 0.16 },
}

-- the panel and slot backdrops: a dark fill in a thin gold edge; the slot edge is pale so a quality
-- colour tints it true
S.backdrops = {
  panel = { bgFile = ART .. "ui_white", edgeFile = ART .. "ui_panel_edge", tile = false, edgeSize = 12,
            insets = { left = 3, right = 3, top = 3, bottom = 3 } },
  slot = { bgFile = ART .. "ui_white", edgeFile = ART .. "ui_slot_edge", tile = false, edgeSize = 12,
           insets = { left = 3, right = 3, top = 3, bottom = 3 } },
  dialog = { bgFile = ART .. "ui_bg", edgeFile = ART .. "ui_panel_edge", tile = true, tileSize = 128, edgeSize = 16,
             insets = { left = 4, right = 4, top = 4, bottom = 4 } },
}

---------------------------------------------------------------- fonts
-- Inter (SIL Open Font License, Fonts/OFL.txt): semibold for text, bold for numbers, Inter Display
-- extra bold for titles. Each classic font name gets a font object of the same role.
local FACES = { body = FONT .. "Inter-SemiBold.otf", bold = FONT .. "Inter-Bold.otf", title = FONT .. "InterDisplay-ExtraBold.otf" }
S.faces = FACES
local GOLD, WHITE, GREY = { 1, 0.80, 0.34 }, { 0.97, 0.95, 0.90 }, { 0.56, 0.58, 0.64 }
local FONTS = {
  GameFontNormal = { "body", 11.5, GOLD }, GameFontHighlight = { "body", 11.5, WHITE },
  GameFontNormalSmall = { "body", 10, GOLD }, GameFontHighlightSmall = { "body", 10, WHITE },
  GameFontDisableSmall = { "body", 10, GREY }, GameFontDisable = { "body", 11.5, GREY },
  GameFontNormalLarge = { "title", 15, GOLD }, GameFontHighlightLarge = { "title", 15, WHITE },
  GameFontDisableLarge = { "title", 15, GREY },
  GameFontNormalHuge = { "title", 19, GOLD }, GameFontHighlightHuge = { "title", 19, WHITE },
  GameFontNormalMed3 = { "title", 13, GOLD }, GameFontHighlightMedium = { "title", 13, WHITE },
  GameFontGreen = { "body", 11.5, { 0.3, 1, 0.35 } }, GameFontRed = { "body", 11.5, { 1, 0.3, 0.3 } },
  GameFontGreenSmall = { "body", 10, { 0.3, 1, 0.35 } }, GameFontRedSmall = { "body", 10, { 1, 0.3, 0.3 } },
  GameFontWhite = { "body", 11.5, WHITE }, GameFontWhiteSmall = { "body", 10, WHITE },
  NumberFontNormal = { "bold", 12, WHITE, "OUTLINE" }, NumberFontNormalSmall = { "bold", 10, WHITE, "OUTLINE" },
  NumberFontNormalLarge = { "bold", 15, WHITE, "OUTLINE" },
}
-- own styles: the button text, the selected (gold) button's dark text, a big title and numbers
local OWN = {
  Button = { "bold", 11.5, { 0.98, 0.92, 0.78 } }, ButtonSel = { "bold", 11.5, { 0.20, 0.11, 0.02 }, nil, true },
  ButtonDis = { "bold", 11.5, { 0.55, 0.55, 0.58 } }, ButtonSmall = { "bold", 10, { 0.98, 0.92, 0.78 } },
  ButtonSmallSel = { "bold", 10, { 0.20, 0.11, 0.02 }, nil, true },
  Title = { "title", 22, GOLD, "OUTLINE" }, Banner = { "title", 17, { 1, 0.88, 0.55 } },
  Label = { "title", 11, { 1, 0.93, 0.74 }, "OUTLINE" }, Num = { "bold", 13, WHITE, "OUTLINE" },
  NumBig = { "title", 17, WHITE, "OUTLINE" }, Level = { "title", 13, { 1, 0.95, 0.8 }, "OUTLINE" },
  Head = { "title", 14, { 0.97, 0.93, 0.84 } },
  TagHot = { "title", 11.5, { 1, 1, 1 } },
  Name = { "title", 17, GOLD, "OUTLINE" },
  Badge = { "bold", 10, WHITE, "OUTLINE" }, Tag = { "title", 9.5, { 1, 0.9, 0.62 } }, Small = { "body", 9.5, { 0.85, 0.85, 0.9 } },
}

local function makeFont(name, d)
  local f = CreateFont(name)
  f:SetFont(FACES[d[1]], d[2], d[4] or "")
  f:SetTextColor(d[3][1], d[3][2], d[3][3])
  if not d[5] then f:SetShadowColor(0, 0, 0, 0.85); f:SetShadowOffset(1, -1) end
  return name
end

function S:Init()
  self.fonts = {}
  for k, d in pairs(FONTS) do self.fonts[k] = makeFont("TCFTown_" .. k, d) end
  self.own = {}
  for k, d in pairs(OWN) do self.own[k] = makeFont("TCFTown" .. k, d) end
end

---------------------------------------------------------------- pieces
local function tex(parent, layer, file, sub)
  local t = parent:CreateTexture(nil, layer or "ARTWORK", nil, sub)
  if file then t:SetTexture(ART .. file) end
  return t
end
S.Tex = tex

-- the button's art: three slices of one of the four looks in ui_btn (normal, selected, disabled, pushed)
local ROW = { normal = 0, selected = 1, disabled = 2, pushed = 3 }
local CAP = 14 / 256
local function setLook(b, look)
  if b.__look == look then return end
  b.__look = look
  local r = ROW[look] or 0
  local t0, t1 = r * 0.25, r * 0.25 + 0.25
  b.__tL:SetTexCoord(0, CAP, t0, t1); b.__tM:SetTexCoord(CAP, 1 - CAP, t0, t1); b.__tR:SetTexCoord(1 - CAP, 1, t0, t1)
end
local function sizeCaps(b)
  local h = b:GetHeight() or 22
  if type(h) ~= "number" or h <= 0 then h = 22 end
  local w = math.floor(h * 14 / 32 + 0.5)
  b.__tL:SetWidth(w); b.__tR:SetWidth(w)
end
local function small(b) return (b:GetHeight() or 22) < 21 end
local function refreshLook(b)
  local look = b.__disabled and "disabled" or b.__sel and "selected" or b.__down and "pushed" or "normal"
  setLook(b, look)
  local own = S.own
  if b.__sel then
    b.__setNF(b, small(b) and own.ButtonSmallSel or own.ButtonSel); b.__setHF(b, small(b) and own.ButtonSmallSel or own.ButtonSel)
  else
    local f = b.__font or (small(b) and own.ButtonSmall or own.Button)
    b.__setNF(b, f); b.__setHF(b, f)
  end
end

-- Dress a plain Button (no template) as a town button. Keeps the LockHighlight contract: the
-- locked button is the selected one (gold).
function S:StyleButton(b)
  if b.__town then return b end
  b.__town = true
  b.__tL = tex(b, "BACKGROUND", "ui_btn"); b.__tM = tex(b, "BACKGROUND", "ui_btn"); b.__tR = tex(b, "BACKGROUND", "ui_btn")
  b.__tL:SetPoint("TOPLEFT"); b.__tL:SetPoint("BOTTOMLEFT")
  b.__tR:SetPoint("TOPRIGHT"); b.__tR:SetPoint("BOTTOMRIGHT")
  b.__tM:SetPoint("TOPLEFT", b.__tL, "TOPRIGHT"); b.__tM:SetPoint("BOTTOMRIGHT", b.__tR, "BOTTOMLEFT")
  b:SetHighlightTexture(ART .. "ui_btn_glow", "ADD")
  b.__setNF, b.__setHF = b.SetNormalFontObject, b.SetHighlightFontObject
  b:SetDisabledFontObject(S.own.ButtonDis)
  -- fonts set later by other code (a smaller font for a long label) map to the town ones
  b.SetNormalFontObject = function(s, f)
    local name = type(f) == "string" and f or (f and f.GetName and f:GetName())
    if name and name:find("Small") then s.__font = S.own.ButtonSmall elseif name then s.__font = S.own.Button end
    refreshLook(s)
  end
  b.SetHighlightFontObject = function() end
  local lock, unlock = b.LockHighlight, b.UnlockHighlight
  b.LockHighlight = function(s) lock(s); s.__sel = true; refreshLook(s) end
  b.UnlockHighlight = function(s) unlock(s); s.__sel = nil; refreshLook(s) end
  local en, dis, set = b.Enable, b.Disable, b.SetEnabled
  b.Enable = function(s) en(s); s.__disabled = nil; refreshLook(s) end
  b.Disable = function(s) dis(s); s.__disabled = true; refreshLook(s) end
  b.SetEnabled = function(s, v) if v then s:Enable() else s:Disable() end end
  if b.HookScript then
    b:HookScript("OnMouseDown", function(s) if not s.__disabled then s.__down = true; refreshLook(s) end end)
    b:HookScript("OnMouseUp", function(s) s.__down = nil; refreshLook(s) end)
    b:HookScript("OnSizeChanged", function(s) sizeCaps(s); refreshLook(s) end)
  end
  local setSize, setHeight = b.SetSize, b.SetHeight
  b.SetSize = function(s, w, h) setSize(s, w, h); sizeCaps(s); refreshLook(s) end
  b.SetHeight = function(s, h) setHeight(s, h); sizeCaps(s); refreshLook(s) end
  if b.SetPushedTextOffset then b:SetPushedTextOffset(1, -1) end
  sizeCaps(b); refreshLook(b)
  return b
end

-- map a classic panel colour to the town one (other code colours panels after Panel())
local function near(a, b) return math.abs((a or 0) - b) < 0.03 end
function S:StylePanel(f, alpha)
  if not f.SetBackdrop then return f end
  f:SetBackdrop(S.backdrops.panel)
  local c = S.colors.panel
  f:SetBackdropColor(c[1], c[2], c[3], alpha or c[4])
  f:SetBackdropBorderColor(1, 1, 1, 1)
  if not f.__townColors then
    f.__townColors = true
    local setC, setB = f.SetBackdropColor, f.SetBackdropBorderColor
    f.SetBackdropColor = function(s, r, g, b, a)
      -- the classic purple-black panel fill and its lighter stage fill: navy
      if near(r, 0.06) and near(g, 0.05) and near(b, 0.09) then r, g, b = c[1], c[2], c[3]
      elseif r and g and b and b > r and b > g and r < 0.2 then r, g, b = r * 0.6, g * 0.8, math.min(1, b * 1.25) end
      setC(s, r, g, b, a)
    end
    f.SetBackdropBorderColor = function(s, r, g, b, a)
      -- the classic lilac edge: the gold as drawn
      if near(r, 0.45) and near(g, 0.40) and near(b, 0.55) then r, g, b = 1, 1, 1 end
      setB(s, r, g, b, a)
    end
  end
  return f
end

-- The rest of a window after it is built: check boxes, classic backdrops set directly, font strings
-- in a classic font. Marks what it did, so it can run again on new parts.
local CLASSIC_EDGES = { ["Interface\\Tooltips\\UI-Tooltip-Border"] = true }
local function walk(f, depth)
  if not f or depth > 40 then return end
  if not f.__townWalked then
    f.__townWalked = true
    local ot = f.GetObjectType and f:GetObjectType()
    if ot == "CheckButton" and not f.__town then S:StyleCheck(f) end
    if f.GetBackdrop and not f.__townColors and not f.__town then
      local bd = f:GetBackdrop()
      if bd and bd.edgeFile and CLASSIC_EDGES[bd.edgeFile] then
        local r, g, b, a = f:GetBackdropColor()
        local br, bg, bb, ba = f:GetBackdropBorderColor()
        S:StylePanel(f, a)
        if r then f:SetBackdropColor(r, g, b, a) end
        if br then f:SetBackdropBorderColor(br, bg, bb, ba) end
      end
    end
  end
  if f.GetRegions then
    for _, r in ipairs({ f:GetRegions() }) do
      if not r.__townWalked and r.GetObjectType and r:GetObjectType() == "FontString" then
        r.__townWalked = true
        local fo = r.GetFontObject and r:GetFontObject()
        local name = fo and fo.GetName and fo:GetName()
        local to = name and S.fonts[name]
        if to and not (f.__town and r == (f.GetFontString and f:GetFontString())) then
          local cr, cg, cb = r:GetTextColor()
          local fr, fg, fb = fo:GetTextColor()
          r:SetFontObject(to)
          -- a colour set on the string itself stays
          if cr and fr and (math.abs(cr - fr) > 0.02 or math.abs(cg - fg) > 0.02 or math.abs(cb - fb) > 0.02) then r:SetTextColor(cr, cg, cb) end
        end
      end
    end
  end
  if f.GetChildren then
    for _, c in ipairs({ f:GetChildren() }) do walk(c, depth + 1) end
  end
end
function S:Apply(root) walk(root, 0) end

function S:StyleCheck(cb)
  cb.__town = true
  cb:SetNormalTexture(ART .. "ui_check")
  cb:SetPushedTexture(ART .. "ui_check")
  cb:SetCheckedTexture(ART .. "ui_checkmark")
  if cb.SetDisabledCheckedTexture then cb:SetDisabledCheckedTexture(ART .. "ui_checkmark") end
  cb:SetHighlightTexture(ART .. "ui_glow", "ADD")
  local h = cb:GetHighlightTexture(); if h then h:SetAlpha(0.35) end
end

function S:StyleClose(b)
  b.__town = true
  b:SetNormalTexture(ART .. "ui_close")
  b:SetPushedTexture(ART .. "ui_close")
  local p = b:GetPushedTexture(); if p then p:SetVertexColor(0.8, 0.8, 0.8) end
  b:SetHighlightTexture(ART .. "ui_glow", "ADD")
  local h = b:GetHighlightTexture(); if h then h:SetAlpha(0.4) end
  b:SetSize(28, 28)
end

-- the gilded frame around a window: gold bars on the four sides, ornate corners (a child frame over
-- the window's own parts, so the pages can't cover it)
function S:GildFrame(win, level)
  local g = CreateFrame("Frame", nil, win)
  g:SetAllPoints()
  g:SetFrameLevel((win:GetFrameLevel() or 1) + (level or 40))
  if g.EnableMouse then g:EnableMouse(false) end
  local E = 18    -- the bar's width
  local function bar(p1, p2)
    local x = tex(g, "BORDER", "ui_gild_h")
    x:SetPoint(p1[1], win, p1[2], p1[3], p1[4]); x:SetPoint(p2[1], win, p2[2], p2[3], p2[4])
    return x
  end
  -- top and bottom: the strip as drawn (bottom turned over); left and right: the strip turned a quarter
  local top = bar({ "TOPLEFT", "TOPLEFT", 0, 4 }, { "BOTTOMRIGHT", "TOPRIGHT", 0, 4 - E })
  top:SetTexCoord(0, 1, 0, 1)
  local bot = bar({ "TOPLEFT", "BOTTOMLEFT", 0, E - 4 }, { "BOTTOMRIGHT", "BOTTOMRIGHT", 0, -4 })
  bot:SetTexCoord(0, 1, 1, 0)
  local lft = bar({ "TOPLEFT", "TOPLEFT", -4, 0 }, { "BOTTOMRIGHT", "BOTTOMLEFT", E - 4, 0 })
  lft:SetTexCoord(0, 0, 1, 0, 0, 1, 1, 1)   -- UL, LL, UR, LR: the strip's top side faces out (left)
  local rgt = bar({ "TOPLEFT", "TOPRIGHT", 4 - E, 0 }, { "BOTTOMRIGHT", "BOTTOMRIGHT", 4, 0 })
  rgt:SetTexCoord(0, 1, 1, 1, 0, 0, 1, 0)
  g.bars = { top, bot, lft, rgt }
  local K = 58
  local corners = {}
  for i, c in ipairs({ { "TOPLEFT", -10, 10, 0, 1, 0, 1 }, { "TOPRIGHT", 10, 10, 1, 0, 0, 1 },
                       { "BOTTOMLEFT", -10, -10, 0, 1, 1, 0 }, { "BOTTOMRIGHT", 10, -10, 1, 0, 1, 0 } }) do
    local t = tex(g, "OVERLAY", "ui_gild_corner")
    t:SetSize(K, K); t:SetPoint(c[1], win, c[1], c[2], c[3]); t:SetTexCoord(c[4], c[5], c[6], c[7])
    corners[i] = t
  end
  g.corners = corners
  return g
end

-- a textured bar (status bars): the town fill, tinted
function S:StyleBar(sb, r, g, b)
  if not sb.SetStatusBarTexture then return end
  sb:SetStatusBarTexture(ART .. "ui_barfill")
  if r then sb:SetStatusBarColor(r, g, b) end
end
