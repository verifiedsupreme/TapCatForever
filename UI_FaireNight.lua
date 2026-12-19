-- TapCatForever: the Cozy Night Fair look (1.9.1). The pieces the Darkmoon Faire side is built from: the night sky
-- and its string lights, plush stitched velvet panels, wooden hanging signs, amber and plum lantern buttons, the
-- round glowing orbs, counter pills, count badges, the little lanterns and the 64 px icons. UI_Faire.lua (Sayge's
-- Table, the Album and the popups), UI_FaireBounties.lua (the Ticket Booth) and FaireReveal.lua (the card reveal)
-- use them. The art is tools/make_faire_night_art.py (Art/faire/n_*.tga): every piece is made once, when its
-- frame is built, and nothing here makes a table or a string while the page shows.
--
--   N.Sky(f), N.Lights(f)              the backdrop: sky (stars, distant tents) and the string lights
--   N.Plush(parent, w, h, opts)        a velvet panel (nine-slice, stitched); opts.tint, opts.glow, opts.stitch
--   N.Sign(parent, text, w)            a wooden sign with the title in Morpheus
--   N.Button(parent, text, w, h, kind, onClick)   a lantern button: "amber" or "plum"
--   N.Orb(parent, size, kind, icon)    a round orb button: "rose" or "teal", with an icon from the atlas
--   N.Pill(parent, w, h)               a pill on the parent, filling it (dark, or lit with :SetLit), 3-slice
--   N.Badge(parent, size)              a red count badge: b:SetCount(n) (0 hides it)
--   N.Icon(tex, name)                  puts an atlas icon on a texture (ticket, token, gift, deckbox, ...)
--   N.Glow(parent, layer, sub, col, a) a soft ADD glow (the casino's glow)
--   N.Font(fs, kind, size)             "title" (Morpheus), "bold" (Friz with an outline) or "plain"
local ADDON, TCF = ...

local N = {}
TCF.UI.Night = N
local ART = TCF.ART_PATH .. "faire\\"
N.ART = ART
N.GLOW = TCF.ART_PATH .. "casino\\glow"
N.SPARK = TCF.ART_PATH .. "casino\\sparkle"
N.RAYS = TCF.ART_PATH .. "fx_rays"
N.FONT = STANDARD_TEXT_FONT or "Fonts\\FRIZQT__.TTF"
N.TITLE_FONT = "Fonts\\MORPHEUS.TTF"

-- the colours (0 to 1), from the mockups
N.CREAM = { 1.00, 0.94, 0.84 }
N.GOLD = { 1.00, 0.82, 0.47 }
N.LAV = { 0.77, 0.69, 0.89 }
N.WARM = { 1.00, 0.77, 0.39 }
N.ROSE_T = { 1.00, 0.82, 0.90 }
N.TEAL_T = { 0.70, 0.94, 0.94 }
N.INK = { 0.13, 0.07, 0.20 }
N.BROWN = { 0.27, 0.13, 0.05 }
N.GREY_INK = { 0.27, 0.23, 0.31 }   -- the words on a greyed amber button
N.GREY_LAV = { 0.62, 0.56, 0.66 }   -- and on a greyed plum one

local function tex(parent, layer, sub, file)
  local t = parent:CreateTexture(nil, layer or "ARTWORK", nil, sub or 0)
  if file then t:SetTexture(ART .. file) end
  return t
end
N.Tex = tex

-- the icon atlas: 4 x 4 cells of 64 px
local CELLS = { ticket = 0, token = 1, gift = 2, deckbox = 3, crystal = 4, album = 5, moon = 6, badge = 7,
  lantern_on = 8, lantern_off = 9, lantern_hang = 10, help = 11, star = 12, dot = 13, close = 14, ring = 15 }
N.CELLS = CELLS
function N.Icon(t, name)
  local i = CELLS[name] or 0
  local c, r = i % 4, (i - i % 4) / 4
  t:SetTexture(ART .. "n_icons")
  t:SetTexCoord(c * 0.25, c * 0.25 + 0.25, r * 0.25, r * 0.25 + 0.25)
  return t
end
-- an icon as text (|T..|t) for a line of words: size in px
function N.IconText(name, size)
  local i = CELLS[name] or 0
  local c, r = i % 4, (i - i % 4) / 4
  return string.format("|T%sn_icons:%d:%d:0:0:256:256:%d:%d:%d:%d|t", ART, size, size, c * 64, c * 64 + 64, r * 64, r * 64 + 64)
end

function N.Glow(parent, layer, sub, col, a)
  local g = parent:CreateTexture(nil, layer or "BACKGROUND", nil, sub or 0)
  g:SetTexture(N.GLOW); g:SetBlendMode("ADD")
  if col then g:SetVertexColor(col[1], col[2], col[3]) end
  g:SetAlpha(a or 0.6)
  return g
end

-- fonts: the client's own (Friz Quadrata, Morpheus); a size is in the page's units
function N.Font(fs, kind, size)
  if not (fs and fs.SetFont) then return fs end
  if kind == "title" then fs:SetFont(N.TITLE_FONT, size or 15, "")
  elseif kind == "bold" then fs:SetFont(N.FONT, size or 12, "OUTLINE")
  else fs:SetFont(N.FONT, size or 11, "") end
  if fs.SetShadowOffset then fs:SetShadowOffset(1, -1) end
  if fs.SetShadowColor then fs:SetShadowColor(N.INK[1], N.INK[2], N.INK[3], 0.9) end
  return fs
end
-- a font string in one call: parent, kind, size, justify, colour
function N.Text(parent, kind, size, justify, col, layer)
  local fs = parent:CreateFontString(nil, layer or "OVERLAY", kind == "title" and "GameFontNormalLarge" or (size and size >= 12 and "GameFontHighlight" or "GameFontHighlightSmall"))
  N.Font(fs, kind, size)
  if justify then fs:SetJustifyH(justify) end
  col = col or N.CREAM
  fs:SetTextColor(col[1], col[2], col[3])
  return fs
end

---------------------------------------------------------------- the sky and the string lights
function N.Sky(f, inset)
  inset = inset or 2
  local s = tex(f, "BACKGROUND", -8, "n_sky")
  s:SetPoint("TOPLEFT", inset, -inset); s:SetPoint("BOTTOMRIGHT", -inset, inset)
  return s
end
-- the strip is 512 x 32: over a wide panel it repeats (w, the panel's width) so the bulbs keep their shape;
-- add: the same strip again, added on top, for the twinkle; top: how far down its top is (inset if not given).
-- It returns the strip (:SetAlpha, :SetShown, .segs);
-- strip:Layout(w) fits it to a panel that changed its width (up to the pieces it was made with, most 4).
local Strip = {}
Strip.__index = Strip
function Strip:SetAlpha(a) for _, s in ipairs(self.segs) do s:SetAlpha(a) end end
function Strip:SetShown(on) for i, s in ipairs(self.segs) do s:SetShown(on and i <= self.n) end end
function Strip:GetHeight() return self.h end
function Strip:Layout(w)
  local segs, inset, h = self.segs, self.inset, self.h
  local top = self.top or inset   -- (the strip's top can sit higher than its sides are inset)
  local n = w and math.min(#segs, math.max(1, math.floor((w - 2 * inset) / (h * 16) + 0.5))) or 1
  self.n = n
  for i, l in ipairs(segs) do
    l:ClearAllPoints()
    if i > n then l:Hide()
    elseif n == 1 then
      l:SetPoint("TOPLEFT", inset, -top); l:SetPoint("TOPRIGHT", -inset, -top); l:Show()
    else
      local sw = (w - 2 * inset) / n
      l:SetWidth(sw); l:SetPoint("TOPLEFT", inset + (i - 1) * sw, -top); l:Show()
    end
  end
end
function N.Lights(f, inset, h, w, add, most, top)
  inset, h = inset or 2, h or 18
  local k = most or (w and math.max(1, math.floor((w - 2 * inset) / (h * 16) + 0.5))) or 1
  local segs = {}
  for i = 1, k do
    local l = tex(f, "BACKGROUND", add and -5 or -6, "n_lights")
    l:SetHeight(h)
    if add then l:SetBlendMode("ADD"); l:SetAlpha(0) end
    segs[i] = l
  end
  local st = setmetatable({ segs = segs, h = h, inset = inset, n = k, top = top }, Strip)
  st:Layout(w)
  return st
end

---------------------------------------------------------------- the plush panel
-- nine-slice from a 64 px texture with 16 px corners; the stitching along the edges is cropped to the length
local C16 = 16 / 64
function N.Plush(parent, w, h, opts)
  opts = opts or {}
  local f = CreateFrame("Frame", nil, parent)
  f:SetSize(w, h)
  f.night = true
  local k = opts.corner or 14            -- the corners' size on screen
  local p = {}
  local function piece(l, r, t, b)
    local x = tex(f, "BACKGROUND", opts.sub or 1, "n_plush")
    x:SetTexCoord(l, r, t, b)
    p[#p + 1] = x
    return x
  end
  local tl = piece(0, C16, 0, C16); tl:SetSize(k, k); tl:SetPoint("TOPLEFT")
  local tr = piece(1 - C16, 1, 0, C16); tr:SetSize(k, k); tr:SetPoint("TOPRIGHT")
  local bl = piece(0, C16, 1 - C16, 1); bl:SetSize(k, k); bl:SetPoint("BOTTOMLEFT")
  local br = piece(1 - C16, 1, 1 - C16, 1); br:SetSize(k, k); br:SetPoint("BOTTOMRIGHT")
  local top = piece(C16, 1 - C16, 0, C16); top:SetPoint("TOPLEFT", tl, "TOPRIGHT"); top:SetPoint("BOTTOMRIGHT", tr, "BOTTOMLEFT")
  local bot = piece(C16, 1 - C16, 1 - C16, 1); bot:SetPoint("TOPLEFT", bl, "TOPRIGHT"); bot:SetPoint("BOTTOMRIGHT", br, "BOTTOMLEFT")
  local lft = piece(0, C16, C16, 1 - C16); lft:SetPoint("TOPLEFT", tl, "BOTTOMLEFT"); lft:SetPoint("BOTTOMRIGHT", bl, "TOPRIGHT")
  local rgt = piece(1 - C16, 1, C16, 1 - C16); rgt:SetPoint("TOPLEFT", tr, "BOTTOMLEFT"); rgt:SetPoint("BOTTOMRIGHT", br, "TOPRIGHT")
  local mid = piece(C16, 1 - C16, C16, 1 - C16); mid:SetPoint("TOPLEFT", tl, "BOTTOMRIGHT"); mid:SetPoint("BOTTOMRIGHT", br, "TOPLEFT")
  f.pieces = p
  if opts.stitch ~= false then
    local st = {}
    local function line(file, a, b, x, y, horiz)
      local t = tex(f, "BORDER", 0, file)
      t:SetPoint(a, x, y)
      st[#st + 1] = { t = t, horiz = horiz }
      return t
    end
    f.st = st
    line("n_stitch", "TOPLEFT", nil, k, -4, true)
    line("n_stitch", "BOTTOMLEFT", nil, k, 3, true)
    line("n_stitchv", "TOPLEFT", nil, 4, -k, false)
    line("n_stitchv", "TOPRIGHT", nil, -3, -k, false)
  end
  if opts.glow then
    f.glow = N.Glow(f, "BACKGROUND", -1, opts.glow, opts.glowA or 0.45)
    f.glow:SetPoint("TOPLEFT", -w * 0.12, h * 0.18); f.glow:SetPoint("BOTTOMRIGHT", w * 0.12, -h * 0.18)
  end
  -- the panel's size: the stitching is cropped to the edges' length (the corners keep theirs)
  function f:SetPlushSize(nw, nh)
    self:SetSize(nw, nh)
    if not self.st then return end
    local lw, lh = math.max(1, nw - 2 * k), math.max(1, nh - 2 * k)
    for _, s in ipairs(self.st) do
      if s.horiz then s.t:SetSize(lw, 4); s.t:SetTexCoord(0, math.min(1, lw / 512), 0, 1)
      else s.t:SetSize(4, lh); s.t:SetTexCoord(0, 1, 0, math.min(1, lh / 512)) end
    end
  end
  function f:SetTint(r, g, b, a)
    for _, x in ipairs(self.pieces) do x:SetVertexColor(r, g, b, a or 1) end
  end
  if opts.tint then f:SetTint(opts.tint[1], opts.tint[2], opts.tint[3], opts.tint[4]) end
  f:SetPlushSize(w, h)
  return f
end

---------------------------------------------------------------- the wooden sign
function N.Sign(parent, text, w, size)
  w = w or 168
  local s = CreateFrame("Frame", nil, parent)
  s:SetSize(w, w / 4)
  s.wood = tex(s, "ARTWORK", 0, "n_sign"); s.wood:SetAllPoints()
  s.label = N.Text(s, "title", size or 15, "CENTER", N.GOLD)
  s.label:SetPoint("CENTER", 0, -w / 4 * 0.12)
  s.label:SetText(text)
  function s:SetText(t) self.label:SetText(t) end
  return s
end

---------------------------------------------------------------- lantern buttons
local function enable(b, on)
  on = on and true or false
  b.on = on
  if b.SetEnabled then b:SetEnabled(on) end
  if b.parts then
    for _, x in ipairs(b.parts) do x:SetDesaturated(not on); x:SetAlpha(on and 1 or 0.7) end
  end
  if b.label then
    -- (greyed: dark words on the grey amber face, light ones on the grey plum)
    local c = on and b.textCol or (b.kind == "amber" and N.GREY_INK or N.GREY_LAV)
    b.label:SetTextColor(c[1], c[2], c[3])
  end
  if b.glow then b.glow:SetShown(on and b.glowing) end
end
N.Enable = enable

-- kind: "amber" (the big warm one, dark brown words) or "plum" (cream words)
function N.Button(parent, text, w, h, kind, onClick, size)
  local b = CreateFrame("Button", nil, parent)
  b:SetSize(w, h)
  kind = kind or "amber"
  local file = kind == "plum" and "n_btn_plum" or "n_btn_amber"
  local cap = math.floor(h * 0.5 * 64 / 58 + 0.5)   -- (the texture's caps are 32 px of its 64 px height, of which 58 are the button)
  if cap > w / 2 then cap = w / 2 end
  local l = tex(b, "ARTWORK", 0, file); l:SetTexCoord(0, 0.25, 0, 1); l:SetPoint("TOPLEFT"); l:SetPoint("BOTTOMLEFT"); l:SetWidth(cap)
  local r = tex(b, "ARTWORK", 0, file); r:SetTexCoord(0.75, 1, 0, 1); r:SetPoint("TOPRIGHT"); r:SetPoint("BOTTOMRIGHT"); r:SetWidth(cap)
  local m = tex(b, "ARTWORK", 0, file); m:SetTexCoord(0.25, 0.75, 0, 1); m:SetPoint("TOPLEFT", l, "TOPRIGHT"); m:SetPoint("BOTTOMRIGHT", r, "BOTTOMLEFT")
  b.parts = { l, m, r }
  b.textCol = kind == "plum" and N.CREAM or N.BROWN
  b.label = N.Text(b, kind == "plum" and "bold" or "plain", size or (h >= 30 and 14 or 12), "CENTER", b.textCol)
  if kind ~= "plum" and b.label.SetFont then b.label:SetFont(N.FONT, size or (h >= 30 and 14 or 12), "") end
  b.labelX, b.labelY = 0, h * 0.06   -- (a caller that moves the words sets these too, for the press)
  b.label:SetPoint("CENTER", 0, h * 0.06)
  b.label:SetText(text)
  b.text = text
  b.kind = kind
  -- a soft press: the face darkens and the words drop a pixel
  b:SetScript("OnMouseDown", function(s) if s.on ~= false then for _, x in ipairs(s.parts) do x:SetVertexColor(0.82, 0.78, 0.82) end; s.label:SetPoint("CENTER", s.labelX, s.labelY - 1) end end)
  b:SetScript("OnMouseUp", function(s) for _, x in ipairs(s.parts) do x:SetVertexColor(1, 1, 1) end; s.label:SetPoint("CENTER", s.labelX, s.labelY) end)
  b:SetHighlightTexture(N.GLOW, "ADD")
  local hl = b.GetHighlightTexture and b:GetHighlightTexture()
  if hl then hl:SetAlpha(0.18); hl:ClearAllPoints(); hl:SetPoint("TOPLEFT", 6, -2); hl:SetPoint("BOTTOMRIGHT", -6, 4) end
  function b:SetText(t) self.label:SetText(t); self.text = t end
  function b:GetText() return self.text end
  b:SetScript("OnClick", function(s, ...) if s.on == false then return end; if onClick then onClick(s, ...) end end)
  b.on = true
  return b
end

---------------------------------------------------------------- orbs
-- a round button: kind "rose" (left of the texture) or "teal"; icon from the atlas; the label goes under it
function N.Orb(parent, size, kind, icon, label)
  local b = CreateFrame("Button", nil, parent)
  b:SetSize(size, size)
  b.halo = N.Glow(b, "BACKGROUND", 0, kind == "rose" and { 1, 0.6, 0.82 } or { 0.5, 1, 0.95 }, 0.7)
  b.halo:SetPoint("TOPLEFT", -size * 0.5, size * 0.5); b.halo:SetPoint("BOTTOMRIGHT", size * 0.5, -size * 0.5)
  b.ball = tex(b, "ARTWORK", 0, "n_orbs")
  if kind == "rose" then b.ball:SetTexCoord(0, 0.5, 0, 1) else b.ball:SetTexCoord(0.5, 1, 0, 1) end
  b.ball:SetAllPoints()
  b.icon = N.Icon(tex(b, "ARTWORK", 2), icon)
  b.icon:SetSize(size * 0.56, size * 0.56); b.icon:SetPoint("CENTER", 0, size * 0.04)
  b.label = N.Text(b, "bold", 12, "CENTER", kind == "rose" and N.ROSE_T or N.TEAL_T)
  b.label:SetPoint("TOP", b, "BOTTOM", 0, -2)
  b.label:SetText(label or "")
  b:SetHighlightTexture(N.GLOW, "ADD")
  local hl = b.GetHighlightTexture and b:GetHighlightTexture()
  if hl then hl:SetAlpha(0.25) end
  b.parts = { b.ball, b.icon }
  b.on = true
  return b
end

---------------------------------------------------------------- pills and badges
-- a pill drawn on the parent itself (so the parent's words sit over it), filling it; dark, or lit with :SetLit
local Pill = {}
Pill.__index = Pill
function Pill:SetLit(on)
  self.lit = on and true or false
  local t0, t1 = on and 0.5 or 0, on and 1 or 0.5
  for _, p in ipairs(self.parts) do p:SetTexCoord(p.l, p.r, t0, t1) end
end
function Pill:SetShown(on) for _, p in ipairs(self.parts) do p:SetShown(on) end; self.shown = on and true or false end
function Pill:Show() self:SetShown(true) end
function Pill:Hide() self:SetShown(false) end
function Pill:IsShown() return self.shown end
function N.Pill(parent, w, h, layer, sub)
  local cap = math.floor(h * 0.5 * 32 / 26 + 0.5)
  if cap > w / 2 then cap = w / 2 end
  local function part(l, r)
    local t = tex(parent, layer or "BACKGROUND", sub or 2, "n_pill")
    t.l, t.r = l, r
    return t
  end
  local a, m, z = part(0, 0.25), part(0.25, 0.75), part(0.75, 1)
  a:SetPoint("TOPLEFT"); a:SetPoint("BOTTOMLEFT"); a:SetWidth(cap)
  z:SetPoint("TOPRIGHT"); z:SetPoint("BOTTOMRIGHT"); z:SetWidth(cap)
  m:SetPoint("TOPLEFT", a, "TOPRIGHT"); m:SetPoint("BOTTOMRIGHT", z, "BOTTOMLEFT")
  local f = setmetatable({ parts = { a, m, z }, shown = true }, Pill)
  f:SetLit(false)
  return f
end

-- (1.9.1) the badge grows into a pill for two digits, and says "99+" past 99
function N.Badge(parent, size)
  size = size or 18
  local b = CreateFrame("Frame", nil, parent)
  b:SetSize(size, size)
  b.size = size
  -- the round dot cut in two halves, with its middle column stretched between them for a wider pill
  local i = CELLS.badge
  local u0, v0 = (i % 4) * 0.25, ((i - i % 4) / 4) * 0.25
  local half = size / 2
  b.capL = tex(b, "OVERLAY", 0, "n_icons"); b.capL:SetTexCoord(u0, u0 + 0.125, v0, v0 + 0.25)
  b.capL:SetPoint("TOPLEFT"); b.capL:SetPoint("BOTTOMLEFT"); b.capL:SetWidth(half)
  b.capR = tex(b, "OVERLAY", 0, "n_icons"); b.capR:SetTexCoord(u0 + 0.125, u0 + 0.25, v0, v0 + 0.25)
  b.capR:SetPoint("TOPRIGHT"); b.capR:SetPoint("BOTTOMRIGHT"); b.capR:SetWidth(half)
  b.mid = tex(b, "OVERLAY", 0, "n_icons"); b.mid:SetTexCoord(u0 + 0.124, u0 + 0.126, v0, v0 + 0.25)
  b.mid:SetPoint("TOPLEFT", b.capL, "TOPRIGHT"); b.mid:SetPoint("BOTTOMRIGHT", b.capR, "BOTTOMLEFT")
  b.dot = b.capL   -- (older callers; the halves aren't named l and r, which other code reads as a rect)
  b.text = N.Text(b, "bold", size * 0.62, "CENTER", { 1, 1, 1 })
  b.text:SetPoint("CENTER", 0, 0.5)
  function b:SetCount(n)
    n = tonumber(n) or 0
    self.n = n
    if n <= 0 then self:Hide(); return end
    local t = n > 99 and "99+" or tostring(n)
    self.text:SetText(t)
    -- one digit: the round dot; two: a little wider; "99+": wider still
    local w = #t == 1 and self.size or (#t == 2 and self.size * 1.4 or self.size * 1.85)
    self:SetWidth(math.floor(w + 0.5))
    self.mid:SetShown(#t > 1)
    self:Show()
  end
  b:Hide()
  return b
end
