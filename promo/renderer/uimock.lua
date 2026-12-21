-- uimock.lua: WoW widgets that keep their layout, for drawing the addon's frames outside the game.
-- Run after tools/test_harness.py's MOCK and before the addon's files. Every frame, texture, text and
-- line is recorded with its anchors, size, scale, alpha, strata, level, layer and look; _ui.export()
-- works out where each one is on the screen (WoW's anchor rules) and hands a flat draw list to Python.
-- Text sizes come from Python (_py_text: the stand-in font's real widths and wrapping).
local SW, SH = _UI_SCREEN_W or 1920, _UI_SCREEN_H or 1080
local frames = _frames
local gen = 1
local function bump() gen = gen + 1 end
local noop = function() end
local AX = { TOPLEFT = 0, TOP = .5, TOPRIGHT = 1, LEFT = 0, CENTER = .5, RIGHT = 1, BOTTOMLEFT = 0, BOTTOM = .5, BOTTOMRIGHT = 1 }
local AY = { TOPLEFT = 1, TOP = 1, TOPRIGHT = 1, LEFT = .5, CENTER = .5, RIGHT = .5, BOTTOMLEFT = 0, BOTTOM = 0, BOTTOMRIGHT = 0 }
local STRATA = { WORLD = 0, BACKGROUND = 1, LOW = 2, MEDIUM = 3, HIGH = 4, DIALOG = 5, FULLSCREEN = 6, FULLSCREEN_DIALOG = 7, TOOLTIP = 8 }
local LAYER = { BACKGROUND = 0, BORDER = 1, ARTWORK = 2, OVERLAY = 3, HIGHLIGHT = 4 }
_ui = { all = {}, n = 0 }
local U = _ui

---------------------------------------------------------------- fonts
-- name = { file, size, flags, r, g, b, shadow }
local FONTS = {
  GameFontNormal = { "FRIZ", 12, "", 1, .82, 0, true }, GameFontHighlight = { "FRIZ", 12, "", 1, 1, 1, true },
  GameFontDisable = { "FRIZ", 12, "", .5, .5, .5, true }, GameFontGreen = { "FRIZ", 12, "", .1, 1, .1, true },
  GameFontRed = { "FRIZ", 12, "", 1, .1, .1, true }, GameFontWhite = { "FRIZ", 12, "", 1, 1, 1, true },
  GameFontBlack = { "FRIZ", 12, "", 0, 0, 0, false },
  GameFontNormalSmall = { "FRIZ", 10, "", 1, .82, 0, true }, GameFontHighlightSmall = { "FRIZ", 10, "", 1, 1, 1, true },
  GameFontDisableSmall = { "FRIZ", 10, "", .5, .5, .5, true }, GameFontRedSmall = { "FRIZ", 10, "", 1, .1, .1, true },
  GameFontGreenSmall = { "FRIZ", 10, "", .1, 1, .1, true },
  GameFontNormalMed1 = { "FRIZ", 13, "", 1, .82, 0, true }, GameFontHighlightMedium = { "FRIZ", 14, "", 1, 1, 1, true },
  GameFontNormalMed3 = { "FRIZ", 14, "", 1, .82, 0, true },
  GameFontNormalLarge = { "FRIZ", 16, "", 1, .82, 0, true }, GameFontHighlightLarge = { "FRIZ", 16, "", 1, 1, 1, true },
  GameFontDisableLarge = { "FRIZ", 16, "", .5, .5, .5, true },
  GameFontNormalHuge = { "FRIZ", 20, "", 1, .82, 0, true }, GameFontHighlightHuge = { "FRIZ", 20, "", 1, 1, 1, true },
  NumberFontNormal = { "NUM", 14, "OUTLINE", 1, 1, 1, false }, NumberFontNormalSmall = { "NUM", 12, "OUTLINE", 1, 1, 1, false },
  NumberFontNormalLarge = { "NUM", 16, "OUTLINE", 1, 1, 1, false }, NumberFontNormalYellow = { "NUM", 14, "OUTLINE", 1, .82, 0, false },
  GameTooltipText = { "FRIZ", 12, "", 1, 1, 1, true }, GameTooltipHeaderText = { "FRIZ", 14, "", 1, 1, 1, true },
  ChatFontNormal = { "ARIAL", 14, "", 1, 1, 1, true },
}
STANDARD_TEXT_FONT = "Fonts\\FRIZQT__.TTF"
-- the game's own number formatting (the harness's mock leaves the commas out)
function BreakUpLargeNumbers(n)
  if type(n) ~= "number" then return tostring(n) end
  local neg = n < 0
  local i, f = math.modf(math.abs(n))
  local s = string.format("%d", i)
  local k
  repeat s, k = s:gsub("^(%d+)(%d%d%d)", "%1,%2") until k == 0
  if f > 0 then s = s .. (string.format("%.2f", f)):sub(2):gsub("0+$", "") end
  return (neg and "-" or "") .. s
end
UNIT_NAME_FONT = "Fonts\\FRIZQT__.TTF"
local function fileKey(path)
  local p = tostring(path or ""):upper()
  if p:find("ARIALN") then return "NUM" elseif p:find("MORPHEUS") then return "MORPHEUS" elseif p:find("SKURRI") then return "SKURRI"
  elseif p:find("ARIAL") then return "ARIAL" end
  return "FRIZ"
end
local FontObj = {}
FontObj.__index = FontObj
function FontObj:GetFont() return self.path, self.size, self.flags end
function FontObj:SetFont(p, s, f) self.path, self.size, self.flags, self.key = p, s, f or "", fileKey(p) end
function FontObj:GetTextColor() return self.r, self.g, self.b, 1 end
function FontObj:SetTextColor(r, g, b) self.r, self.g, self.b = r, g, b end
function FontObj:SetShadowColor() end
function FontObj:SetShadowOffset(x, y) self.shadow = (x or 0) ~= 0 or (y or 0) ~= 0 end
function FontObj:CopyFontObject(o) if type(o) == "string" then o = _G[o] end; if o then for k, v in pairs(o) do self[k] = v end end end
function FontObj:SetFontObject(o) self:CopyFontObject(o) end
function FontObj:GetName() return self.name end
function FontObj:SetJustifyH() end
function FontObj:SetJustifyV() end
function FontObj:SetSpacing() end
for name, d in pairs(FONTS) do
  local path = d[1] == "NUM" and "Fonts\\ARIALN.TTF" or d[1] == "ARIAL" and "Fonts\\ARIALN.TTF" or "Fonts\\FRIZQT__.TTF"
  _G[name] = setmetatable({ name = name, path = path, key = d[1], size = d[2], flags = d[3], r = d[4], g = d[5], b = d[6], shadow = d[7] }, FontObj)
end
function CreateFont(name)
  local f = setmetatable({ name = name, path = STANDARD_TEXT_FONT, key = "FRIZ", size = 12, flags = "", r = 1, g = 1, b = 1, shadow = false }, FontObj)
  if name then _G[name] = f end
  return f
end
local function fontOf(o)
  if type(o) == "string" then o = _G[o] end
  if type(o) == "table" and getmetatable(o) == FontObj then return o end
  return nil
end

---------------------------------------------------------------- atlases (filled by Python: name -> { file, w, h, l, r, t, b })
_ui.atlas = _ui.atlas or {}
C_Texture = C_Texture or {}
C_Texture.GetAtlasInfo = function(name)
  local a = _ui.atlas[tostring(name):lower()]
  if not a then return nil end
  return { width = a[2], height = a[3], leftTexCoord = a[4], rightTexCoord = a[5], topTexCoord = a[6], bottomTexCoord = a[7], file = a[1] }
end

---------------------------------------------------------------- classes
local Base, FrameM, TexM, FontM, LineM = {}, {}, {}, {}, {}
setmetatable(FrameM, { __index = Base }); setmetatable(TexM, { __index = Base })
setmetatable(FontM, { __index = Base }); setmetatable(LineM, { __index = TexM })
local KIND_METHODS = {}
local function mt(methods)
  return { __index = function(t, k)
    local m = methods[k]
    if m ~= nil then return m end
    if type(k) == "string" and k:match("^%u") then return noop end
    return nil
  end }
end
local FrameMT, TexMT, FontMT, LineMT = mt(FrameM), mt(TexM), mt(FontM), mt(LineM)

local function register(o)
  U.n = U.n + 1; o.idx = U.n; U.all[U.n] = o
end

-- anchors ---------------------------------------------------------------
function Base:SetPoint(p, a, b, c, d)
  local rel, rp, x, y
  if a == nil or type(a) == "number" then rel, rp, x, y = nil, p, a, b
  elseif type(b) == "number" then rel, rp, x, y = a, p, b, c
  else rel, rp, x, y = a, b or p, c, d end
  if type(rel) == "string" then rel = _G[rel:gsub("%$parent", self.parent and self.parent.name or "")] end
  p = p:upper(); rp = (rp or p):upper()
  local pts = self.pts
  for i = #pts, 1, -1 do if pts[i][1] == p then table.remove(pts, i) end end
  pts[#pts + 1] = { p, rel, rp, x or 0, y or 0 }
  bump()
end
function Base:ClearAllPoints() self.pts = {}; bump() end
function Base:ClearPoint(p) for i = #self.pts, 1, -1 do if self.pts[i][1] == p then table.remove(self.pts, i) end end; bump() end
function Base:SetAllPoints(rel)
  if type(rel) == "string" then rel = _G[rel] end
  if rel == true then rel = nil end
  self.pts = { { "TOPLEFT", rel, "TOPLEFT", 0, 0 }, { "BOTTOMRIGHT", rel, "BOTTOMRIGHT", 0, 0 } }; bump()
end
function Base:GetNumPoints() return #self.pts end
function Base:GetPoint(i)
  local q = self.pts[i or 1]
  if not q then return nil end
  return q[1], q[2] or self.parent, q[3], q[4], q[5]
end
function Base:GetPointByName(name) for i, q in ipairs(self.pts) do if q[1] == name then return self:GetPoint(i) end end end
function Base:SetSize(w, h) self.w, self.h = w, h or w; bump() end
function Base:SetWidth(w) self.w = w; bump() end
function Base:SetHeight(h) self.h = h; bump() end
function Base:GetParent() return self.parent end
function Base:SetParent(p)
  if type(p) == "string" then p = _G[p] end
  self.parent = p; bump()
end
function Base:GetName() return self.name end
function Base:GetDebugName() return self.name or tostring(self) end
function Base:GetObjectType() return self.kind end
function Base:IsObjectType(t) return self.kind == t or (t == "Frame" and self.isFrame) or (t == "Region" and not self.isFrame) end
function Base:SetAlpha(a) self.alpha = a end
function Base:GetAlpha() return self.alpha or 1 end
function Base:GetEffectiveAlpha()
  local a, f = 1, self
  while f do a = a * (f.alpha or 1); f = f.parent end
  return a
end
function Base:Show()
  local was = self:IsVisible()
  self.shown = true
  if not was and self:IsVisible() then U.fireShow(self) end
  bump()
end
function Base:Hide()
  local was = self:IsVisible()
  self.shown = false
  if was then U.fireHide(self) end
  bump()
end
function Base:SetShown(v) if v then self:Show() else self:Hide() end end
function Base:IsShown() return self.shown and true or false end
function Base:IsVisible()
  local f = self
  while f do if not f.shown then return false end; f = f.parent end
  return true
end
function Base:GetEffectiveScale()
  local k, f = 1, self.isFrame and self or self.parent
  while f do k = k * (f.scale or 1); f = f.parent end
  return k
end
function Base:GetScale() return self.scale or 1 end
function Base:SetScale(s) self.scale = s; bump() end
function Base:IsMouseOver() return false end
function Base:IsDragging() return false end
function Base:IsForbidden() return false end
function Base:IsProtected() return false end
function Base:SetDrawLayer(l, s) self.layer, self.sub = l or self.layer, s or self.sub or 0 end
function Base:GetDrawLayer() return self.layer, self.sub end
function Base:SetIgnoreParentAlpha(v) self.ignoreParentAlpha = v end
function Base:SetIgnoreParentScale(v) self.ignoreParentScale = v end
function Base:CreateAnimationGroup()
  local ag = setmetatable({}, { __index = function(t, k)
    if k == "CreateAnimation" then
      return function() return setmetatable({}, { __index = function(_, kk) if kk == "GetDuration" or kk == "GetProgress" or kk == "GetElapsed" then return function() return 0 end end; return noop end }) end
    elseif k == "IsPlaying" or k == "IsDone" or k == "IsPaused" then return function() return false end
    elseif k == "GetDuration" or k == "GetProgress" or k == "GetElapsed" or k == "GetLoopState" then return function() return 0 end end
    return noop end })
  return ag
end

-- where it is ---------------------------------------------------------------
local function effScale(o)
  local k, f = 1, o.isFrame and o or o.parent
  while f do k = k * (f.scale or 1); f = f.parent end
  return k
end
U.effScale = effScale
local textSize   -- (below)
local function rect(o)
  if o == UIParent or o == WorldFrame then return 0, 0, SW, SH end
  if o.rg == gen then local r = o.r; if r then return r[1], r[2], r[3], r[4] end; return nil end
  o.rg, o.r = gen, nil
  if o.scrollChildOf then
    -- a scroll child sits at its scroll frame's top left, moved by the scroll
    local sf = o.scrollChildOf
    local l, b, r, t = rect(sf)
    if not l then return nil end
    local k = effScale(o)
    local w, h = (o.w or 0) * k, (o.h or 0) * k
    local L, T = l - (sf.hscroll or 0) * k, t + (sf.vscroll or 0) * k
    o.r = { L, T - h, L + w, T }
    return L, T - h, L + w, T
  end
  local pts = o.pts
  if #pts == 0 then return nil end
  local k = effScale(o)
  local L, R, CX, B, T, CY
  for _, q in ipairs(pts) do
    local rel = q[2] or o.parent
    if not rel then return nil end
    local l, b, r, t = rect(rel)
    if not l then return nil end
    local x = l + AX[q[3]] * (r - l) + q[4] * k
    local y = b + AY[q[3]] * (t - b) + q[5] * k
    local ax, ay = AX[q[1]], AY[q[1]]
    if ax == 0 then L = x elseif ax == 1 then R = x else CX = x end
    if ay == 0 then B = y elseif ay == 1 then T = y else CY = y end
  end
  local w, h
  if o.kind == "FontString" then
    local boxW = (L and R) and (R - L) / k or o.w
    local tw, th = textSize(o, boxW)
    w = (o.w or tw) * k
    h = (o.h or th) * k
  else
    w, h = o.w and o.w * k, o.h and o.h * k
  end
  if L and R then w = R - L end
  if B and T then h = T - B end
  if not w or not h then return nil end
  local l = L or (R and R - w) or (CX and CX - w / 2)
  local b = B or (T and T - h) or (CY and CY - h / 2)
  if not l or not b then return nil end
  o.r = { l, b, l + w, b + h }
  return l, b, l + w, b + h
end
U.rect = rect
function Base:GetRect() local l, b, r, t = rect(self); if not l then return nil end; local k = effScale(self); return l / k, b / k, (r - l) / k, (t - b) / k end
function Base:GetLeft() local l = rect(self); return l and l / effScale(self) end
function Base:GetBottom() local _, b = rect(self); return b and b / effScale(self) end
function Base:GetRight() local _, _, r = rect(self); return r and r / effScale(self) end
function Base:GetTop() local _, _, _, t = rect(self); return t and t / effScale(self) end
function Base:GetCenter() local l, b, r, t = rect(self); if not l then return nil end; local k = effScale(self); return (l + r) / 2 / k, (b + t) / 2 / k end
function Base:GetWidth()
  if self.kind == "FontString" then
    if self.w then return self.w end
    local l, _, r = rect(self); if l then return (r - l) / effScale(self) end
    return (textSize(self, nil))
  end
  if self.w and not (self.pts and #self.pts >= 2) then return self.w end
  local l, _, r = rect(self)
  if l then return (r - l) / effScale(self) end
  return self.w or 0
end
function Base:GetHeight()
  if self.kind == "FontString" then
    if self.h then return self.h end
    local _, b, _, t = rect(self); if b then return (t - b) / effScale(self) end
    local _, h = textSize(self, self.w); return h
  end
  if self.h and not (self.pts and #self.pts >= 2) then return self.h end
  local _, b, _, t = rect(self)
  if b then return (t - b) / effScale(self) end
  return self.h or 0
end
function Base:GetSize() return self:GetWidth(), self:GetHeight() end

---------------------------------------------------------------- textures
local function newTex(parent, kind, layer, sub, mtab)
  local t = setmetatable({ kind = kind, parent = parent, pts = {}, shown = true, layer = layer or "ARTWORK", sub = sub or 0,
    vc = { 1, 1, 1, 1 } }, mtab or TexMT)
  register(t)
  return t
end
function TexM:SetTexture(p, wh, wv)
  self.color, self.atlas, self.grad = nil, nil, nil
  if type(p) == "number" then p = "fileid:" .. p end
  self.path = p; self.wrapH, self.wrapV = wh, wv
  if p ~= nil then self.tc = nil end
  return p ~= nil
end
function TexM:GetTexture() return self.path or (self.atlas and self.atlas) end
function TexM:GetTextureFilePath() return self.path end
function TexM:GetTextureFileID() return self.path and 12345 or nil end
function TexM:SetColorTexture(r, g, b, a) self.path, self.atlas, self.grad = nil, nil, nil; self.color = { r or 1, g or 1, b or 1, a or 1 } end
function TexM:SetAtlas(name, useSize)
  local a = _ui.atlas[tostring(name):lower()]
  self.color, self.grad = nil, nil
  if not a then self.path = nil; self.missingAtlas = name; return false end
  self.path, self.atlas = a[1], name
  self.tc = { a[4], a[6], a[4], a[7], a[5], a[6], a[5], a[7] }
  if useSize then self:SetSize(a[2], a[3]) end
  return true
end
function TexM:GetAtlas() return self.atlas end
function TexM:SetTexCoord(...)
  local n = select("#", ...)
  local v = { ... }
  if n == 4 then self.tc = { v[1], v[3], v[1], v[4], v[2], v[3], v[2], v[4] }
  elseif n >= 8 then self.tc = { v[1], v[2], v[3], v[4], v[5], v[6], v[7], v[8] } end
end
function TexM:GetTexCoord()
  local c = self.tc or { 0, 0, 0, 1, 1, 0, 1, 1 }
  return c[1], c[2], c[3], c[4], c[5], c[6], c[7], c[8]
end
function TexM:SetVertexColor(r, g, b, a) self.vc = { r or 1, g or 1, b or 1, a or 1 } end
function TexM:GetVertexColor() return self.vc[1], self.vc[2], self.vc[3], self.vc[4] end
function TexM:SetBlendMode(m) self.blend = m end
function TexM:GetBlendMode() return self.blend or "BLEND" end
function TexM:SetRotation(r, cx, cy) self.rot = r end
function TexM:GetRotation() return self.rot or 0 end
function TexM:SetDesaturated(d) self.desat = d and 1 or nil end
function TexM:SetDesaturation(d) self.desat = (d and d > 0) and d or nil end
function TexM:IsDesaturated() return self.desat ~= nil end
function TexM:SetGradient(orient, c1, c2, ...)
  if type(c1) == "table" then
    local function rgba(c) if c.GetRGBA then return { c:GetRGBA() } end; return { c.r or 1, c.g or 1, c.b or 1, c.a or 1 } end
    self.grad = { orient, rgba(c1), rgba(c2) }
  else
    local a = { c1, c2, ... }
    self.grad = { orient, { a[1], a[2], a[3], 1 }, { a[4], a[5], a[6], 1 } }
  end
end
function TexM:SetGradientAlpha(orient, r1, g1, b1, a1, r2, g2, b2, a2) self.grad = { orient, { r1, g1, b1, a1 }, { r2, g2, b2, a2 } } end
function TexM:SetHorizTile(v) self.htile = v end
function TexM:SetVertTile(v) self.vtile = v end
function TexM:AddMaskTexture(m) self.masks = self.masks or {}; table.insert(self.masks, m) end
function TexM:RemoveMaskTexture(m) for i, x in ipairs(self.masks or {}) do if x == m then table.remove(self.masks, i); break end end end
function TexM:SetMask(p) if p then local m = newTex(self.parent, "MaskTexture"); m.isMask = true; m.path = p; m:SetAllPoints(self); self.masks = { m } else self.masks = nil end end
function TexM:SetTexelSnappingBias() end
function TexM:SetSnapToPixelGrid() end
-- lines
function LineM:SetStartPoint(p, rel, x, y) if type(rel) ~= "table" then rel, x, y = self.parent, rel, x end; self.p1 = { p, rel or self.parent, x or 0, y or 0 } end
function LineM:SetEndPoint(p, rel, x, y) if type(rel) ~= "table" then rel, x, y = self.parent, rel, x end; self.p2 = { p, rel or self.parent, x or 0, y or 0 } end
function LineM:SetThickness(t) self.thick = t end
function LineM:GetThickness() return self.thick or 1 end

---------------------------------------------------------------- font strings
local function plain(t)
  return (tostring(t):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""))
end
-- size of the text in its box: Python lays it out (word wrap, max lines) with the stand-in font
textSize = function(o, boxW)
  local t = o.text
  if t == nil or t == "" then return 0, 0 end
  local f = o.font
  local key = table.concat({ tostring(t), f.key, f.size, f.flags or "", tostring(boxW or 0), tostring(o.wrap ~= false), tostring(o.maxLines or 0), tostring(o.spacing or 0), tostring(o.nonSpaceWrap or false) }, "\1")
  local c = U.tcache[key]
  if not c then
    local w, h, n = _py_text(tostring(t), f.key, f.size, f.flags or "", boxW or 0, o.wrap ~= false, o.maxLines or 0, o.spacing or 0, o.nonSpaceWrap or false)
    c = { w, h, n }; U.tcache[key] = c
  end
  return c[1], c[2], c[3]
end
U.tcache = {}
local function newFont(parent, layer, font)
  local fo = fontOf(font) or GameFontNormal
  local o = setmetatable({ kind = "FontString", parent = parent, pts = {}, shown = true, layer = layer or "ARTWORK", sub = 0,
    font = { key = fo.key, size = fo.size, flags = fo.flags, path = fo.path }, fontObj = fo,
    color = { fo.r, fo.g, fo.b, 1 }, shadow = fo.shadow, jh = "CENTER", jv = "MIDDLE" }, FontMT)
  register(o)
  return o
end
U.newFont = newFont
function FontM:SetText(t)
  if t ~= nil then t = tostring(t) end
  if t ~= self.text then self.text = t; bump() end
end
function FontM:SetFormattedText(fmt, ...) self:SetText(string.format(fmt, ...)) end
function FontM:GetText() return self.text end
function FontM:SetFont(p, size, flags)
  self.font = { key = fileKey(p), size = size or self.font.size, flags = flags or "", path = p }; bump(); return true
end
function FontM:GetFont() return self.font.path or STANDARD_TEXT_FONT, self.font.size, self.font.flags end
function FontM:SetFontObject(f)
  local fo = fontOf(f)
  if not fo then return end
  self.fontObj = fo
  self.font = { key = fo.key, size = fo.size, flags = fo.flags, path = fo.path }
  self.color = { fo.r, fo.g, fo.b, 1 }; self.shadow = fo.shadow; bump()
end
function FontM:GetFontObject() return self.fontObj end
function FontM:SetTextColor(r, g, b, a) self.color = { r or 1, g or 1, b or 1, a or 1 } end
function FontM:GetTextColor() return self.color[1], self.color[2], self.color[3], self.color[4] end
function FontM:SetJustifyH(j) self.jh = (j or "CENTER"):upper(); bump() end
function FontM:SetJustifyV(j) self.jv = (j or "MIDDLE"):upper(); bump() end
function FontM:GetJustifyH() return self.jh end
function FontM:GetJustifyV() return self.jv end
function FontM:SetWordWrap(v) self.wrap = v and true or false; bump() end
function FontM:GetWordWrap() return self.wrap ~= false end
function FontM:SetNonSpaceWrap(v) self.nonSpaceWrap = v and true or false; bump() end
function FontM:SetMaxLines(n) self.maxLines = n; bump() end
function FontM:GetMaxLines() return self.maxLines or 0 end
function FontM:SetSpacing(s) self.spacing = s; bump() end
function FontM:GetSpacing() return self.spacing or 0 end
function FontM:SetShadowOffset(x, y) self.shadow = (x or 0) ~= 0 or (y or 0) ~= 0 end
function FontM:SetShadowColor(r, g, b, a) if a == 0 then self.shadow = false end end
function FontM:SetVertexColor(r, g, b, a) self.color = { r or 1, g or 1, b or 1, a or 1 } end
function FontM:GetStringWidth() local w = textSize(self, self.w); return w end
function FontM:GetUnboundedStringWidth() local w = textSize(self, nil); return w end
function FontM:GetStringHeight()
  local boxW = self.w
  if not boxW then local l, _, r = rect(self); if l and #self.pts >= 2 then boxW = (r - l) / effScale(self) end end
  local _, h = textSize(self, boxW); return h
end
function FontM:GetLineHeight() return self.font.size end
function FontM:GetNumLines() local _, _, n = textSize(self, self.w); return n or 0 end
function FontM:IsTruncated()
  local boxW = self.w
  if not boxW then return false end
  local w = textSize(self, nil)
  return w > boxW + 0.5 and self.wrap == false
end
function FontM:CanWordWrap() return true end
function FontM:CanNonSpaceWrap() return true end
function FontM:SetTextScale(s) self.textScale = s end
function FontM:SetIndentedWordWrap() end

---------------------------------------------------------------- frames
local frameCount = 0
U.fireShow = function(f)
  if not f.isFrame then return end
  if f.scripts.OnShow then f.scripts.OnShow(f) end
  for _, c in ipairs(f.children or {}) do
    if c.shown and c.isFrame then U.fireShow(c) end
  end
end
U.fireHide = function(f)
  if not f.isFrame then return end
  if f.scripts.OnHide then f.scripts.OnHide(f) end
  for _, c in ipairs(f.children or {}) do
    if c.shown and c.isFrame then U.fireHide(c) end
  end
end
function FrameM:SetParent(p)
  if type(p) == "string" then p = _G[p] end
  local old = self.parent
  if old and old.children then for i, c in ipairs(old.children) do if c == self then table.remove(old.children, i); break end end end
  self.parent = p
  if p then p.children = p.children or {}; table.insert(p.children, self) end
  bump()
end
function FrameM:GetChildren() return unpack(self.children or {}) end
function FrameM:GetNumChildren() return #(self.children or {}) end
function FrameM:GetRegions()
  local out = {}
  for _, r in ipairs(self.regions or {}) do out[#out + 1] = r end
  return unpack(out)
end
function FrameM:CreateTexture(name, layer, tmpl, sub)
  local t = newTex(self, "Texture", layer, sub)
  if name then t.name = name:gsub("%$parent", self.name or ""); _G[t.name] = t end
  self.regions = self.regions or {}; table.insert(self.regions, t)
  return t
end
function FrameM:CreateMaskTexture(name, layer, tmpl, sub)
  local t = newTex(self, "MaskTexture", layer, sub); t.isMask = true
  return t
end
function FrameM:CreateLine(name, layer, tmpl, sub)
  local t = newTex(self, "Line", layer, sub, LineMT)
  self.regions = self.regions or {}; table.insert(self.regions, t)
  return t
end
function FrameM:CreateFontString(name, layer, font)
  local fs = newFont(self, layer, font)
  if name then fs.name = name:gsub("%$parent", self.name or ""); _G[fs.name] = fs end
  self.regions = self.regions or {}; table.insert(self.regions, fs)
  return fs
end
function FrameM:SetScript(k, f) self.scripts[k] = f end
function FrameM:GetScript(k) return self.scripts[k] end
function FrameM:HasScript(k) return true end
function FrameM:HookScript(k, f)
  local old = self.scripts[k]
  if old then self.scripts[k] = function(...) old(...); return f(...) end else self.scripts[k] = f end
end
function FrameM:RegisterEvent(e) self.events[e] = true end
function FrameM:RegisterUnitEvent(e) self.events[e] = true end
function FrameM:UnregisterEvent(e) self.events[e] = nil end
function FrameM:UnregisterAllEvents() self.events = {} end
function FrameM:IsEventRegistered(e) return self.events[e] and true or false end
function FrameM:SetFrameStrata(s) self.strata = s end
function FrameM:GetFrameStrata() local f = self; while f do if f.strata then return f.strata end; f = f.parent end; return "MEDIUM" end
function FrameM:SetFrameLevel(l) self.level = l end
function FrameM:GetFrameLevel()
  if self.level then return self.level end
  return self.parent and self.parent.GetFrameLevel and (self.parent:GetFrameLevel() + 1) or 0
end
function FrameM:Raise() end
function FrameM:Lower() end
function FrameM:SetToplevel() end
function FrameM:EnableMouse(v) self.mouse = v end
function FrameM:IsMouseEnabled() return self.mouse and true or false end
function FrameM:EnableMouseWheel(v) self.wheel = v end
function FrameM:IsMouseWheelEnabled() return self.wheel and true or false end
function FrameM:SetClipsChildren(v) self.clips = v and true or nil end
function FrameM:DoesClipChildren() return self.clips and true or false end
function FrameM:SetID(i) self.id = i end
function FrameM:GetID() return self.id or 0 end
function FrameM:SetPropagateKeyboardInput(v) self.prop = v end
function FrameM:EnableKeyboard(v) self.kb = v end
function FrameM:IsMovable() return self.movable end
function FrameM:SetMovable(v) self.movable = v end
function FrameM:SetResizable(v) self.resizable = v end
function FrameM:GetBoundsRect() return self:GetRect() end
function FrameM:SetHitRectInsets() end
-- backdrops
function FrameM:SetBackdrop(b) self.backdrop = b; if b then self.bdColor = self.bdColor or { 1, 1, 1, 1 }; self.bdBorder = self.bdBorder or { 1, 1, 1, 1 } end end
function FrameM:GetBackdrop() return self.backdrop end
function FrameM:SetBackdropColor(r, g, b, a) self.bdColor = { r or 1, g or 1, b or 1, a or 1 } end
function FrameM:GetBackdropColor() local c = self.bdColor or { 1, 1, 1, 1 }; return c[1], c[2], c[3], c[4] end
function FrameM:SetBackdropBorderColor(r, g, b, a) self.bdBorder = { r or 1, g or 1, b or 1, a or 1 } end
function FrameM:GetBackdropBorderColor() local c = self.bdBorder or { 1, 1, 1, 1 }; return c[1], c[2], c[3], c[4] end
function FrameM:ApplyBackdrop() end
-- buttons
local function btnTex(self, key, v, blend, layer)
  if v == nil then if self[key] then self[key].path = nil end; return end
  local t
  if type(v) == "table" then t = v; t.parent = self
  else
    t = self[key]
    if not t then t = self:CreateTexture(nil, layer or "ARTWORK"); t:SetAllPoints(self); self[key] = t end
    t:SetTexture(v)
  end
  if #t.pts == 0 then t:SetAllPoints(self) end
  if blend then t:SetBlendMode(blend) end
  self[key] = t
  t.btnRole = key
  return t
end
function FrameM:SetNormalTexture(v) btnTex(self, "normalTex", v) end
function FrameM:SetPushedTexture(v) btnTex(self, "pushedTex", v) end
function FrameM:SetDisabledTexture(v) btnTex(self, "disabledTex", v) end
function FrameM:SetHighlightTexture(v, blend) btnTex(self, "highlightTex", v, blend, "HIGHLIGHT") end
function FrameM:SetCheckedTexture(v) btnTex(self, "checkedTex", v, nil, "OVERLAY") end
function FrameM:SetDisabledCheckedTexture(v) btnTex(self, "dcheckedTex", v, nil, "OVERLAY") end
function FrameM:SetNormalAtlas(a) local t = btnTex(self, "normalTex", ""); t:SetAtlas(a) end
function FrameM:SetPushedAtlas(a) local t = btnTex(self, "pushedTex", ""); t:SetAtlas(a) end
function FrameM:SetHighlightAtlas(a, blend) local t = btnTex(self, "highlightTex", "", blend, "HIGHLIGHT"); t:SetAtlas(a) end
function FrameM:SetDisabledAtlas(a) local t = btnTex(self, "disabledTex", ""); t:SetAtlas(a) end
function FrameM:GetNormalTexture() return self.normalTex or btnTex(self, "normalTex", "") end
function FrameM:GetPushedTexture() return self.pushedTex or btnTex(self, "pushedTex", "") end
function FrameM:GetDisabledTexture() return self.disabledTex or btnTex(self, "disabledTex", "") end
function FrameM:GetHighlightTexture() return self.highlightTex or btnTex(self, "highlightTex", "", nil, "HIGHLIGHT") end
function FrameM:GetCheckedTexture() return self.checkedTex end
function FrameM:LockHighlight() self.hlLocked = true end
function FrameM:UnlockHighlight() self.hlLocked = nil end
function FrameM:SetButtonState(s, lock) self.pushed = (s == "PUSHED") or nil end
function FrameM:GetButtonState() return self.pushed and "PUSHED" or "NORMAL" end
local function btnFont(self)
  if not self.fs then
    local fo = self.normalFont or GameFontNormal
    self.fs = self:CreateFontString(nil, "ARTWORK", fo); self.fs:SetPoint("CENTER", self.textOffX or 0, self.textOffY or 0)
    self.fs.btnText = true
  end
  return self.fs
end
local function btnFontState(self)
  local fs = self.fs
  if not fs then return end
  local fo = self.disabled and (self.disabledFont or (self.template_panel and GameFontDisable)) or self.normalFont
  if fo then
    local keep = fs.colorSetByUser and fs.color
    fs:SetFontObject(fo)
  end
end
function FrameM:SetText(t)
  if self.kind == "EditBox" then self.text = t and tostring(t) or ""; if self.fs then self.fs:SetText(self.text) end; return end
  local fs = btnFont(self); fs:SetText(t); btnFontState(self)
end
function FrameM:SetFormattedText(fmt, ...) self:SetText(string.format(fmt, ...)) end
function FrameM:GetText() if self.kind == "EditBox" then return self.text or "" end; return self.fs and self.fs.text end
function FrameM:GetFontString() return btnFont(self) end
function FrameM:SetFontString(fs) self.fs = fs end
function FrameM:GetTextWidth() return self.fs and self.fs:GetStringWidth() or 0 end
function FrameM:GetTextHeight() return self.fs and self.fs:GetStringHeight() or 0 end
function FrameM:SetNormalFontObject(f) self.normalFont = fontOf(f); if self.fs and not self.disabled then self.fs:SetFontObject(self.normalFont) end end
function FrameM:SetHighlightFontObject(f) self.hlFont = fontOf(f) end
function FrameM:SetDisabledFontObject(f) self.disabledFont = fontOf(f); if self.fs and self.disabled then self.fs:SetFontObject(self.disabledFont) end end
function FrameM:GetNormalFontObject() return self.normalFont end
function FrameM:SetPushedTextOffset() end
function FrameM:Enable() self.disabled = nil; btnFontState(self) end
function FrameM:Disable() self.disabled = true; btnFontState(self) end
function FrameM:SetEnabled(v) if v then self:Enable() else self:Disable() end end
function FrameM:IsEnabled() return not self.disabled end
function FrameM:Click(button) if not self.disabled and self.scripts.OnClick then self.scripts.OnClick(self, button or "LeftButton", false) end end
function FrameM:RegisterForClicks() end
function FrameM:RegisterForDrag() end
function FrameM:SetMotionScriptsWhileDisabled() end
function FrameM:SetChecked(v) self.checked = v and true or false end
function FrameM:GetChecked() return self.checked and true or false end
-- status bars and sliders
function FrameM:SetStatusBarTexture(v)
  local t
  if type(v) == "table" then t = v else t = self.barTex or self:CreateTexture(nil, "ARTWORK"); if v then t:SetTexture(v) end end
  t.barOf = self; self.barTex = t
  return true
end
function FrameM:GetStatusBarTexture() if not self.barTex then self:SetStatusBarTexture(nil) end; return self.barTex end
function FrameM:SetStatusBarColor(r, g, b, a) if not self.barTex then self:SetStatusBarTexture(nil) end; self.barTex:SetVertexColor(r, g, b, a) end
function FrameM:GetStatusBarColor() if self.barTex then return self.barTex:GetVertexColor() end; return 1, 1, 1, 1 end
function FrameM:SetStatusBarAtlas(a) if not self.barTex then self:SetStatusBarTexture(nil) end; self.barTex:SetAtlas(a) end
function FrameM:SetMinMaxValues(a, b) self.min, self.max = a, b; if self.kind == "Slider" or self.kind == "StatusBar" then self.value = math.max(a, math.min(b, self.value or a)) end end
function FrameM:GetMinMaxValues() return self.min or 0, self.max or 1 end
function FrameM:SetValue(v)
  local a, b = self.min or 0, self.max or 1
  v = math.max(a, math.min(b, v or 0))
  local changed = v ~= self.value
  self.value = v
  if changed and self.scripts.OnValueChanged then self.scripts.OnValueChanged(self, v, false) end
end
function FrameM:GetValue() return self.value or self.min or 0 end
function FrameM:SetOrientation(o) self.orient = o end
function FrameM:GetOrientation() return self.orient or "HORIZONTAL" end
function FrameM:SetReverseFill(v) self.reverse = v end
function FrameM:SetFillStyle(s) self.fillStyle = s end
function FrameM:SetRotatesTexture() end
function FrameM:SetValueStep(s) self.step = s end
function FrameM:GetValueStep() return self.step or 0 end
function FrameM:SetObeyStepOnDrag() end
function FrameM:SetThumbTexture(v) local t = v; if type(v) ~= "table" then t = self:CreateTexture(nil, "OVERLAY"); t:SetTexture(v); t:SetSize(32, 32) end; self.thumb = t; t.thumbOf = self end
function FrameM:GetThumbTexture() return self.thumb end
-- scroll frames
function FrameM:SetScrollChild(c) self.scrollChild = c; c.scrollChildOf = self; c:SetParent(self); bump() end
function FrameM:GetScrollChild() return self.scrollChild end
function FrameM:SetVerticalScroll(v) self.vscroll = v; bump() end
function FrameM:GetVerticalScroll() return self.vscroll or 0 end
function FrameM:SetHorizontalScroll(v) self.hscroll = v; bump() end
function FrameM:GetHorizontalScroll() return self.hscroll or 0 end
function FrameM:GetVerticalScrollRange()
  local c = self.scrollChild
  if not c then return 0 end
  return math.max(0, (c:GetHeight() or 0) - (self:GetHeight() or 0))
end
function FrameM:GetHorizontalScrollRange() return 0 end
function FrameM:UpdateScrollChildRect() end
-- edit boxes
function FrameM:SetFocus() self.focus = true end
function FrameM:ClearFocus() self.focus = nil end
function FrameM:HasFocus() return self.focus and true or false end
function FrameM:SetAutoFocus() end
function FrameM:HighlightText() end
function FrameM:SetCursorPosition() end
function FrameM:SetMaxLetters(n) self.maxLetters = n end
function FrameM:GetNumber() return tonumber(self.text) or 0 end
function FrameM:SetNumber(n) self:SetText(tostring(n)) end
function FrameM:SetTextInsets(l, r, t, b) self.insets = { l, r, t, b } end
function FrameM:SetFont(p, s, f) local fs = self.fs or btnFont(self); fs:SetFont(p, s, f) end
function FrameM:SetFontObject(fo) self.normalFont = fontOf(fo); if self.fs then self.fs:SetFontObject(fo) end end
function FrameM:SetTextColor(r, g, b, a) if self.fs then self.fs:SetTextColor(r, g, b, a) end end
function FrameM:SetJustifyH(j) if self.fs then self.fs:SetJustifyH(j) end end
function FrameM:SetMultiLine() end
function FrameM:SetNumeric() end
function FrameM:IsNumeric() return false end
-- models: kept, never drawn (a 3D model can't be drawn here)
function FrameM:SetDisplayInfo(id) self.display = id end
function FrameM:SetCreature(id) self.display = id end
function FrameM:SetUnit(u) self.display = u end
function FrameM:GetModelFileID() return nil end
function FrameM:GetDisplayInfo() return self.display end
function FrameM:ClearModel() self.display = nil end
-- cooldowns
function FrameM:SetCooldown(start, dur) self.cdStart, self.cdDur = start, dur end
function FrameM:Clear() self.cdStart = nil end
-- tooltips
function FrameM:SetOwner(o) self.owner = o; self.lines = {} end
function FrameM:GetOwner() return self.owner end
function FrameM:AddLine(t) self.lines = self.lines or {}; table.insert(self.lines, t) end
function FrameM:AddDoubleLine(a, b) self.lines = self.lines or {}; table.insert(self.lines, tostring(a) .. "  " .. tostring(b)) end
function FrameM:ClearLines() self.lines = {} end
function FrameM:NumLines() return #(self.lines or {}) end
function FrameM:IsOwned(o) return self.owner == o end
function FrameM:SetMinimumWidth() end
-- moving
function FrameM:StartMoving() end
function FrameM:StopMovingOrSizing() end
function FrameM:SetClampedToScreen() end
function FrameM:SetClampRectInsets() end
function FrameM:SetDontSavePosition() end
function FrameM:SetUserPlaced() end
function FrameM:IsUserPlaced() return false end
function FrameM:SetFixedFrameStrata() end
function FrameM:SetFixedFrameLevel() end

---------------------------------------------------------------- templates
local function T(path) return "Interface\\" .. path end
local TEMPLATES = {}
TEMPLATES.UIPanelButtonTemplate = function(b)
  b.template_panel = true
  b.normalFont, b.hlFont, b.disabledFont = GameFontNormal, GameFontHighlight, GameFontDisable
  b.panelButton = true    -- drawn by Python as WoW's three-part red button (Left / Middle / Right)
  b:SetSize(40, 22)
end
TEMPLATES.UIPanelButtonNoTooltipTemplate = TEMPLATES.UIPanelButtonTemplate
TEMPLATES.UIPanelCloseButton = function(b)
  b:SetSize(32, 32)
  b:SetNormalTexture(T"Buttons\\UI-Panel-MinimizeButton-Up")
  b:SetPushedTexture(T"Buttons\\UI-Panel-MinimizeButton-Down")
  b:SetHighlightTexture(T"Buttons\\UI-Panel-MinimizeButton-Highlight", "ADD")
end
TEMPLATES.UICheckButtonTemplate = function(b)
  b:SetSize(32, 32)
  b:SetNormalTexture(T"Buttons\\UI-CheckBox-Up")
  b:SetPushedTexture(T"Buttons\\UI-CheckBox-Down")
  b:SetHighlightTexture(T"Buttons\\UI-CheckBox-Highlight", "ADD")
  b:SetCheckedTexture(T"Buttons\\UI-CheckBox-Check")
  b:SetDisabledCheckedTexture(T"Buttons\\UI-CheckBox-Check-Disabled")
  b.normalFont = GameFontNormalSmall
  local fs = b:CreateFontString(b.name and (b.name .. "Text") or nil, "ARTWORK", GameFontNormalSmall)
  fs:SetPoint("LEFT", b, "RIGHT", -2, 1)
  b.Text, b.text = fs, fs
end
TEMPLATES.InterfaceOptionsCheckButtonTemplate = TEMPLATES.UICheckButtonTemplate
TEMPLATES.InputBoxTemplate = function(e)
  e.inputBox = true
  e.normalFont = ChatFontNormal
  local fs = e:CreateFontString(nil, "ARTWORK", ChatFontNormal)
  fs:SetPoint("LEFT", 0, 0); fs:SetPoint("RIGHT", 0, 0); fs:SetJustifyH("LEFT")
  e.fs = fs
end
TEMPLATES.CooldownFrameTemplate = function(c) end
TEMPLATES.BackdropTemplate = function(f) end
TEMPLATES.GameTooltipTemplate = function(f) f.tooltip = true end
TEMPLATES.OptionsSliderTemplate = function(s)
  s.optionsSlider = true
  s:SetSize(144, 17)
  s:SetBackdrop({ bgFile = T"Buttons\\UI-SliderBar-Background", edgeFile = T"Buttons\\UI-SliderBar-Border", tile = true, tileSize = 8, edgeSize = 8,
    insets = { left = 3, right = 3, top = 6, bottom = 6 } })
  s:SetThumbTexture(T"Buttons\\UI-SliderBar-Button-Horizontal")
end

local function applyTemplates(f, tmpl)
  if type(tmpl) ~= "string" then return end
  for t in tmpl:gmatch("[^,%s]+") do
    local fn = TEMPLATES[t]
    if fn then fn(f) else f.unknownTemplate = (f.unknownTemplate and (f.unknownTemplate .. ",") or "") .. t end
  end
end

function CreateFrame(kind, name, parent, tmpl)
  if type(parent) == "string" then parent = _G[parent] end
  if name then name = name:gsub("%$parent", parent and parent.name or "") end
  local f = setmetatable({ kind = kind, isFrame = true, name = name, pts = {}, shown = true, scripts = {}, events = {}, children = {} }, FrameMT)
  register(f)
  frameCount = frameCount + 1
  f.fidx = frameCount
  if parent then f:SetParent(parent) end
  if kind == "StatusBar" then f.min, f.max, f.value = 0, 1, 0 end
  if kind == "Slider" then f.min, f.max, f.value = 0, 1, 0 end
  if kind == "ScrollFrame" then f.clips = true end
  if kind == "GameTooltip" then f.tooltip = true end
  applyTemplates(f, tmpl)
  if name then _G[name] = f end
  table.insert(frames, f)
  return f
end
UIParent = CreateFrame("Frame", "UIParent"); UIParent.w, UIParent.h = SW, SH; UIParent.isRoot = true
WorldFrame = CreateFrame("Frame", "WorldFrame"); WorldFrame.w, WorldFrame.h = SW, SH
Minimap = CreateFrame("Frame", "Minimap", UIParent); Minimap:SetSize(140, 140); Minimap:SetPoint("TOPRIGHT", -20, -20); Minimap:Hide()
GameTooltip = CreateFrame("GameTooltip", "GameTooltip", UIParent); GameTooltip:Hide()
ItemRefTooltip = CreateFrame("GameTooltip", "ItemRefTooltip", UIParent); ItemRefTooltip:Hide()
function GetScreenWidth() return SW end
function GetScreenHeight() return SH end
function GetCursorPosition() return -1000, -1000 end
function GetMouseFocus() return nil end
function GetMouseFoci() return {} end
-- OnUpdate runs only on visible frames, as in the game
function _update(dt)
  _clock = _clock + dt
  for _, f in ipairs(frames) do
    local s = f.scripts and f.scripts.OnUpdate
    if s and (f.IsVisible and f:IsVisible() or (not f.IsVisible and f.shown)) then s(f, dt) end
  end
end

---------------------------------------------------------------- export: what is drawn, where
local function strataOf(f)
  while f do if f.strata then return STRATA[f.strata] or 3 end; f = f.parent end
  return 3
end
local function levelOf(f)
  if f.level then return f.level end
  if f.parent then return levelOf(f.parent) + 1 end
  return 0
end
local function clipOf(f)
  -- the intersection of every clipping ancestor's rect (screen px), or nil
  local cl, cb, cr, ct
  local p = f
  while p do
    if p.clips then
      local l, b, r, t = rect(p)
      if l then
        if not cl then cl, cb, cr, ct = l, b, r, t
        else cl, cb, cr, ct = math.max(cl, l), math.max(cb, b), math.min(cr, r), math.min(ct, t) end
      else return { 0, 0, 0, 0 } end
    end
    p = p.parent
  end
  if cl then return { cl, cb, cr, ct } end
  return nil
end
local function alphaOf(o)
  local a, f = 1, o
  while f do a = a * (f.alpha or 1); if f.ignoreParentAlpha then break end; f = f.parent end
  return a
end
function U.export(root)
  local out = {}
  local roots = {}
  if root and root.isFrame then roots[root] = true elseif root then for _, r in ipairs(root) do roots[r] = true end end
  local function under(o)
    if not root then return true end
    local f = o
    while f do if roots[f] then return true end; f = f.parent end
    return false
  end
  for _, o in ipairs(U.all) do
    if not o.isFrame and not o.isMask and o.parent and o:IsVisible() and under(o) then
      local f = o.parent
      local e = { o = o, kind = o.kind, strata = strataOf(f), level = levelOf(f), fidx = f.fidx or 0, layer = LAYER[o.layer] or 2,
        sub = o.sub or 0, idx = o.idx, alpha = alphaOf(o), clip = clipOf(f) }
      local role = o.btnRole
      local skip = false
      if o.layer == "HIGHLIGHT" and not f.hlLocked then skip = true end
      if role == "pushedTex" and not f.pushed then skip = true end
      if role == "disabledTex" and not f.disabled then skip = true end
      if role == "normalTex" and f.disabled and f.disabledTex and f.disabledTex.path then skip = true end
      if role == "checkedTex" and (not f.checked or (f.disabled and f.dcheckedTex and f.dcheckedTex.path)) then skip = true end
      if role == "dcheckedTex" and not (f.checked and f.disabled) then skip = true end
      if not skip then
        if o.kind == "Line" then
          local function pt(q)
            if not q then return nil end
            local l, b, r, t = rect(q[2])
            if not l then return nil end
            local k = effScale(f)
            return l + AX[q[1]] * (r - l) + q[3] * k, b + AY[q[1]] * (t - b) + q[4] * k
          end
          local x1, y1 = pt(o.p1); local x2, y2 = pt(o.p2)
          if x1 and x2 then e.line = { x1, y1, x2, y2, (o.thick or 1) * effScale(f) }; out[#out + 1] = e end
        else
          local l, b, r, t = rect(o)
          if l and r - l > 0.01 and t - b > 0.01 then
            e.l, e.b, e.r, e.t = l, b, r, t
            if o.barOf then
              -- a status bar's fill: its share of the bar, from the left (or bottom)
              local bar = o.barOf
              local lo, hi = bar.min or 0, bar.max or 1
              local frac = hi > lo and math.max(0, math.min(1, ((bar.value or lo) - lo) / (hi - lo))) or 0
              if #o.pts == 0 then
                local bl, bb, br, bt = rect(bar)
                if bl then e.l, e.b, e.r, e.t = bl, bb, br, bt else e.l = nil end
              end
              e.frac = frac; e.vertical = bar.orient == "VERTICAL"; e.reverse = bar.reverse
            end
            if e.l then out[#out + 1] = e end
          elseif o.barOf and #o.pts == 0 then
            local bar = o.barOf
            local bl, bb, br, bt = rect(bar)
            if bl then
              local lo, hi = bar.min or 0, bar.max or 1
              e.l, e.b, e.r, e.t = bl, bb, br, bt
              e.frac = hi > lo and math.max(0, math.min(1, ((bar.value or lo) - lo) / (hi - lo))) or 0
              e.vertical = bar.orient == "VERTICAL"; e.reverse = bar.reverse
              out[#out + 1] = e
            end
          end
        end
      end
    end
  end
  -- frames that draw something of their own: backdrops, WoW's panel buttons, input boxes, thumbs
  for _, f in ipairs(U.all) do
    if f.isFrame and f ~= UIParent and f:IsVisible() and under(f) and (f.backdrop or f.panelButton or f.inputBox or f.isModel) then
      local l, b, r, t = rect(f)
      if l and r - l > 0.01 and t - b > 0.01 then
        local p = f
        local e = { o = f, kind = "FrameArt", strata = strataOf(f), level = levelOf(f), fidx = f.fidx or 0, layer = 0, sub = -9,
          idx = f.idx, alpha = alphaOf(f), clip = clipOf(f.parent or f), l = l, b = b, r = r, t = t }
        out[#out + 1] = e
        -- a backdrop's edge pieces are BORDER textures (NineSliceUtil's default layer), its Center a
        -- BACKGROUND one: a frame's own BACKGROUND texture covers the centre, never the edge
        if f.backdrop and f.backdrop.edgeFile then
          local e2 = {}
          for k2, v2 in pairs(e) do e2[k2] = v2 end
          e2.layer = 1; e2.edge = true
          out[#out + 1] = e2
        end
      end
    end
  end
  table.sort(out, function(a, b)
    if a.strata ~= b.strata then return a.strata < b.strata end
    if a.level ~= b.level then return a.level < b.level end
    if a.fidx ~= b.fidx then return a.fidx < b.fidx end
    if a.layer ~= b.layer then return a.layer < b.layer end
    if a.sub ~= b.sub then return a.sub < b.sub end
    return a.idx < b.idx
  end)
  return out
end
for _, k in ipairs({ "PlayerModel", "Model", "ModelScene", "DressUpModel", "CinematicModel" }) do KIND_METHODS[k] = true end
local cf = CreateFrame
CreateFrame = function(kind, ...)
  local f = cf(kind, ...)
  if KIND_METHODS[kind] then f.isModel = true end
  return f
end
