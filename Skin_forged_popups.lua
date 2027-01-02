-- TapCatForever: the "Forged" skin for everything outside the main window: the Compendium, the Treasure Bag, the loot
-- box and the chest reel, the welcome tour, What's new and the patch notes, the Cat family card, Silas's offer and the
-- Faire's Haul, the welcome back card, the small invites, the other windows (Hall of Renown, Forge, Dye Vat...), the
-- addon's StaticPopup boxes and the addon's own tooltips.
--
-- Nothing here runs with the classic look: the popups are restyled once, right after they are made, and only when the
-- look is Forged (db.ui.skin, fixed for the session by TCF:ActivateSkin). They are found three ways:
--   * the addon's own openers (TCF:CreateBag, TCF:ShowWelcome, ...) are wrapped here when Forged is on: the skin is
--     switched on before the popup is built (so the shared helpers make Forged buttons and panels), and the new frame
--     is restyled after it (by its global name, see POPUPS);
--   * a popup made by a local builder calls TCF.SkinPopup(f) (a one-line hook that does nothing in classic);
--   * StaticPopup boxes and GameTooltip are WoW's own: they are restyled only while they show the addon's popup or
--     tooltip, and put back as they were the moment they show anything else or hide.
-- Art: Art/skin/forged/popups/ (tools/make_skin_forged_popups_art.py) and the Forged art.
local ADDON, TCF = ...

local F = TCF.SKINS and TCF.SKINS.forged
if not F then return end
local A = F.A
local AP = A .. "popups\\"
local FONT = "Interface\\AddOns\\TapCatForever\\Fonts\\"
local C = F.colors
local abs, max, min = math.abs, math.max, math.min

local P = {}
F.popups = P
P.errors = {}

---------------------------------------------------------------- is Forged on
local function chosen()
  local db = TCF.db
  return db and db.ui and db.ui.skin == "forged"
end
-- Forged is (or now becomes) the look of this session
local function on()
  if TCF.skinActive then return TCF.skinActive == F end
  if not chosen() or not TCF.ActivateSkin then return false end
  TCF:ActivateSkin()
  return TCF.skinActive == F
end
P.On = on

---------------------------------------------------------------- fonts (our own objects; WoW's are never changed)
local FONTS = {
  popTitle = { "InterDisplay-ExtraBold", 16, "text", true },
  popTitleBig = { "InterDisplay-ExtraBold", 19, "text", true },
  tipHead = { "InterDisplay-Bold", 14, "white", true },
  tipText = { "Inter-Medium", 12, "white", true },
  tipSmall = { "Inter-Medium", 11, "white", true },
  dlgText = { "Inter-Medium", 12, "text", true },
  dlgBtn = { "Inter-SemiBold", 12, "btnText", true },
  dlgBtnHi = { "Inter-SemiBold", 12, "goldHi", true },
  dlgBtnOff = { "Inter-SemiBold", 12, "dim", true },
}
P.fonts = {}
local function makeFonts()
  if P.fontsMade or not CreateFont then return end
  P.fontsMade = true
  for k, s in pairs(FONTS) do P.fonts[k] = F.MakeFont("TCFForgedPop_" .. k, s[1], s[2], "", s[3], s[4]) end
end
local function setFont(fs, key)
  local n = P.fonts[key]
  if not (n and fs and fs.SetFontObject) then return end
  ;(fs.__rawSetFontObject or fs.SetFontObject)(fs, n)
end

---------------------------------------------------------------- small builders
local function Tex(f, layer, sub, path, c, a)
  local t = f:CreateTexture(nil, layer or "ARTWORK", nil, sub or 0)
  if path then t:SetTexture(path) end
  if c then t:SetVertexColor(c[1], c[2], c[3], a or 1) end
  return t
end
local function near(r, g, b, x, y, z)
  if not (r and g and b) then return false end
  return abs(r - x) < 0.03 and abs(g - y) < 0.03 and abs(b - z) < 0.03
end
local BD_DIALOG = F.backdrops.dialog
local BD_SMALL = { bgFile = A .. "metal", edgeFile = AP .. "edge_tip", tile = true, tileSize = 256, edgeSize = 16,
                   insets = { left = 1, right = 1, top = 1, bottom = 1 } }
P.BD_SMALL = BD_SMALL

-- a title in capitals with air between the letters; a title with colour codes or a picture keeps its words as they are
local function spaced(t)
  if type(t) ~= "string" or t == "" then return t end
  if t:find("|", 1, true) then return t end
  return F.Spaced(t, true)
end
P.spaced = spaced

---------------------------------------------------------------- close buttons
-- UIPanelCloseButton is found by what it is, not by its picture's path (a client can answer GetTexture with a file
-- number): the button a builder marked (b.fgClose), the template's own click handler, its pictures' paths or file
-- numbers, or else a 32 px square button with no label in the popup's top right corner.
local CLOSE_TEX = { ["interface\\buttons\\ui-panel-minimizebutton-up"] = true, [130832] = true, [130830] = true, [130831] = true }
local function texKey(t)
  local p = t and t.GetTexture and t:GetTexture()
  if type(p) == "string" then return (p:lower():gsub("/", "\\")) end
  return p
end
local function marked(f, kind) return TCF.SkinMarked and TCF.SkinMarked(f, kind) end
local function isClose(b, root)
  if b.fgClose or marked(b, "close") then return true end
  if b.fgButton or b.fgCloseSkinned then return false end
  local click = b.GetScript and b:GetScript("OnClick")
  if click and _G.UIPanelCloseButton_OnClick and click == _G.UIPanelCloseButton_OnClick then return true end
  local n = b.GetNormalTexture and b:GetNormalTexture()
  local k = texKey(n)
  if k and CLOSE_TEX[k] then return true end
  local txt = b.GetText and b:GetText()
  if txt and txt ~= "" then return false end
  local w, h = b.GetWidth and b:GetWidth(), b.GetHeight and b:GetHeight()
  if not (n and w and h and abs(w - 32) < 1 and abs(h - 32) < 1) then return false end
  local pt, rel = b:GetPoint(1)
  return (pt == "TOPRIGHT" or pt == "RIGHT") and (rel == nil or rel == root or rel == b:GetParent())
end
P.IsClose = isClose
local function skinCloseBtn(b)
  if b.fgCloseSkinned then return end
  b.fgCloseSkinned = true
  F.SkinClose(b)
  b:SetSize(24, 24)
  local pt, rel, rp, x, y = b:GetPoint(1)
  if pt == "TOPRIGHT" and type(x) == "number" then
    b:ClearAllPoints(); b:SetPoint("TOPRIGHT", rel, rp, x - 4, y - 4)
  end
end
P.SkinClose = skinCloseBtn

---------------------------------------------------------------- WoW's red panel buttons (a popup built before the skin came on)
local function isPanelButton(b)
  if rawget(b, "fgButton") then return false end
  if type(rawget(b, "Middle")) == "table" and type(rawget(b, "Left")) == "table" then return true end
  local k = texKey(b.GetNormalTexture and b:GetNormalTexture())
  return k == "interface\\buttons\\ui-panel-button-up"
end
local function skinPanelButton(b)
  for _, k in ipairs({ "Left", "Middle", "Right" }) do
    local t = rawget(b, k)
    if type(t) == "table" and t.SetAlpha then t:SetAlpha(0) end
  end
  F.StyleButton(b)
  if F.ButtonState then F.ButtonState(b) end
end
P.SkinPanelButton = skinPanelButton

---------------------------------------------------------------- the walk: fonts, controls, backdrops under a popup
-- (the Forged walker's frame part, with its own texture part: WoW's square glow under an ADD blend stays a glow)
local function skinRegion(r, parent)
  local kind = r.GetObjectType and r:GetObjectType()
  if kind == "FontString" then F.SkinFontString(r); return end
  if kind ~= "Texture" then return end
  local k = texKey(r)
  if k == "interface\\buttons\\ui-microstream-yellow" then
    -- the little yellow arrows: a gold caret
    r:SetTexture(AP .. "caret"); r:SetVertexColor(C.goldHi[1], C.goldHi[2], C.goldHi[3], 1)
  elseif k == "interface\\buttons\\buttonhilight-square" then
    r:SetTexture(A .. "hover_sq"); r:SetVertexColor(C.gold[1], C.gold[2], C.gold[3], 0.8)
  elseif k == "interface\\buttons\\checkbuttonhilight" then
    if r.GetBlendMode and r:GetBlendMode() == "ADD" then
      -- WoW's square glow behind a prize or an icon: a soft round one, in the colour the popup gave it
      r:SetTexture(A .. "glow")
    else
      r:SetTexture(A .. "sel_sq"); r:SetVertexColor(C.goldHi[1], C.goldHi[2], C.goldHi[3], 1)
    end
  end
end
-- (like the window's walker in Skin.lua: each frame restyled once; a later walk asks each frame how many regions and
-- children it has, looks at its regions again only when it has new ones and keeps its list of children until the
-- count changes, so a walk that finds nothing new makes no tables)
local function walk(f, root, depth)
  if depth > 40 or type(f) ~= "table" or marked(f, "plain") then return end
  if not rawget(f, "__skinned") then
    f.__skinned = true
    if F.SkinFrame then F.SkinFrame(f) end
    local kind = f.GetObjectType and f:GetObjectType()
    if kind == "Button" then
      if isClose(f, root) then skinCloseBtn(f)
      elseif isPanelButton(f) then skinPanelButton(f) end
    end
  end
  if f.GetRegions then
    local n = f.GetNumRegions and f:GetNumRegions()
    if n == nil or n ~= rawget(f, "__fgPopNR") then
      f.__fgPopNR = n
      local regs = { f:GetRegions() }
      for i = 1, #regs do
        local r = regs[i]
        if r and not rawget(r, "__skinned") then r.__skinned = true; skinRegion(r, f) end
      end
    end
  end
  if f.GetChildren then
    local n = f.GetNumChildren and f:GetNumChildren()
    if n == 0 then return end
    local kids = rawget(f, "__fgPopKids")
    if n == nil or not kids or #kids ~= n then
      kids = { f:GetChildren() }
      if n ~= nil then f.__fgPopKids = kids end
    end
    for i = 1, #kids do local k = kids[i]; if k then walk(k, root, depth + 1) end end
  end
end
function P.Walk(f)
  if f then walk(f, f, 0) end
end
-- a walk after a refresh: at most five times a second per popup (rows a refresh builds are pooled and kept)
local function walkSoon(f)
  local now = GetTime and GetTime() or 0
  if f.fgWalkAt and now - f.fgWalkAt < 0.2 then return end
  f.fgWalkAt = now
  walk(f, f, 0)
end

---------------------------------------------------------------- one popup
local markPrimary
local function findTitle(f)
  local t = rawget(f, "title")
  if type(t) == "table" and t.GetObjectType and t:GetObjectType() == "FontString" then return t end
  if not f.GetRegions then return nil end
  for _, r in ipairs({ f:GetRegions() }) do
    if r.GetObjectType and r:GetObjectType() == "FontString" then
      local pt, rel, _, _, y = r:GetPoint(1)
      local fo = r.GetFontObject and r:GetFontObject()
      local n = fo and fo.GetName and fo:GetName() or ""
      if (pt == "TOP" or pt == "TOPLEFT") and (rel == nil or rel == f) and type(y) == "number" and y > -30
        and (n:find("Large") or n:find("Huge") or n:find("Bold")) then
        return r
      end
    end
  end
  return nil
end

local function styleTitle(f, t, spec)
  if t.fgTitle then return end
  t.fgTitle = true
  setFont(t, spec.bigTitle and "popTitleBig" or "popTitle")
  if t.SetTextColor then (t.__rawSetTextColor or t.SetTextColor)(t, C.text[1], C.text[2], C.text[3]) end
  local raw = t.SetText
  t.SetText = function(self, s) return raw(self, spaced(s)) end
  local cur = t.GetText and t:GetText()
  if cur then raw(t, spaced(cur)) end
  -- a title on the left edge moves in a little to make room for its tick
  local pt, rel, rp, x, y = t:GetPoint(1)
  local own = (rel == nil or rel == f)
  if spec.titleX and own and pt == "TOPLEFT" then t:ClearAllPoints(); t:SetPoint(pt, f, rp or pt, spec.titleX, y or 0) end
  -- a gold tick before it, like the window's page titles: only for a title on the popup's left edge (a centred title
  -- stays centred, with no tick, and one beside an icon has the icon)
  local left = pt == "TOPLEFT" or pt == "LEFT"
  if spec.tick == true or (spec.tick == nil and own and left) then
    local parent = t.GetParent and t:GetParent() or f
    local tick = parent:CreateTexture(nil, "OVERLAY", nil, 1)
    tick:SetColorTexture(C.gold[1], C.gold[2], C.gold[3], 1)
    tick:SetSize(3, spec.bigTitle and 18 or 15)
    tick:SetPoint("RIGHT", t, "LEFT", -9, 0)
    f.fgTick = tick
    -- a title with a set width (centred in a wide box) has no left edge of its own to follow
    local w, sw = t.GetWidth and tonumber(t:GetWidth()), t.GetStringWidth and tonumber(t:GetStringWidth())
    if spec.tick == nil and w and sw and w > sw + 12 then tick:Hide() end
  end
end

-- a header band behind the title: the window's header metal with a gold hairline under it
local function headBand(f, h)
  local bg = Tex(f, "BACKGROUND", 3, A .. "metal", C.head, 1)
  bg:SetPoint("TOPLEFT", 2, -2); bg:SetPoint("TOPRIGHT", -2, -2); bg:SetHeight(h - 2)
  local sh = Tex(f, "BACKGROUND", 4, AP .. "head", { 1, 1, 1 }, 1)
  sh:SetAllPoints(bg)
  local ln = Tex(f, "BORDER", 2, A .. "fade_both", C.gold, 0.5)
  ln:SetHeight(1); ln:SetPoint("TOPLEFT", 2, -h); ln:SetPoint("TOPRIGHT", -2, -h)
  f.fgHead = { bg, sh, ln }
end
-- a divider with a diamond in the middle (under a centred title)
local function rule(f, y, w, anchor)
  local r = Tex(f, "ARTWORK", 2, AP .. "rule", C.gold, 0.75)
  r:SetSize(w or 220, 16)
  if anchor then r:SetPoint("TOP", anchor, "BOTTOM", 0, y) else r:SetPoint("TOP", 0, y) end
  f.fgRule = r
  return r
end

local function skinFrame(f, spec)
  -- the frame: the window's near-black gunmetal and its bracketed gold edge (a small box: a hairline with small brackets)
  if f.SetBackdrop and (spec.force or (f.GetBackdrop and f:GetBackdrop())) then
    local small = spec.small
    f:SetBackdrop(small and BD_SMALL or BD_DIALOG)
    local bg = spec.bg or (small and C.panel or C.win)
    f:SetBackdropColor(bg[1], bg[2], bg[3], spec.alpha or 0.97)
    local e = spec.edge or C.gold
    f:SetBackdropBorderColor(e[1], e[2], e[3], small and 0.8 or 0.9)
    f.fgRawBd, f.fgRawBorder = f.SetBackdropColor, f.SetBackdropBorderColor
  end
  -- a popup's own fill (the dialog backdrop alone let the page behind show through) and its tinted band
  local fill = rawget(f, "fill")
  if type(fill) == "table" and fill.SetColorTexture then
    fill:SetColorTexture(C.win[1], C.win[2], C.win[3], 0.97)
    fill:ClearAllPoints(); fill:SetPoint("TOPLEFT", 2, -2); fill:SetPoint("BOTTOMRIGHT", -2, 2)
  end
  local band = rawget(f, "band")
  if type(band) == "table" and band.SetColorTexture and band.GetObjectType and band:GetObjectType() == "Texture" then
    band:SetTexture(A .. "metal"); band:SetVertexColor(C.head[1], C.head[2], C.head[3], 1)
    band:ClearAllPoints(); band:SetPoint("TOPLEFT", 2, -2); band:SetPoint("TOPRIGHT", -2, -2)
    band:SetHeight(spec.bandH or 68)
    local ln = Tex(f, "BORDER", 2, A .. "fade_both", C.gold, 0.5)
    ln:SetHeight(1); ln:SetPoint("TOPLEFT", band, "BOTTOMLEFT", 0, 0); ln:SetPoint("TOPRIGHT", band, "BOTTOMRIGHT", 0, 0)
  end
end

-- the popup's main action in gold: a field of the popup, or a button with that label
local function findButtons(f, label, out, depth)
  if depth > 12 then return out end
  for _, k in ipairs({ f:GetChildren() }) do
    if k.GetObjectType and k:GetObjectType() == "Button" and k.GetText and k:GetText() == label then out[#out + 1] = k end
    findButtons(k, label, out, depth + 1)
  end
  return out
end
markPrimary = function(f, list)
  if not TCF.SkinMark then return end
  for _, key in ipairs(list) do
    local b = rawget(f, key)
    if type(b) == "table" and b.GetObjectType then TCF:SkinMark(b, "primary")
    else for _, x in ipairs(findButtons(f, key, {}, 0)) do TCF:SkinMark(x, "primary") end end
  end
end

function P.Skin(f, spec)
  if not f or f.fgPopup then return f end
  f.fgPopup = true
  spec = spec or {}
  makeFonts()
  walk(f, f, 0)
  skinFrame(f, spec)
  if spec.head then headBand(f, spec.head) end
  local t = spec.title ~= false and ((spec.title and rawget(f, spec.title)) or findTitle(f))
  if t then styleTitle(f, t, spec) end
  if spec.rule then rule(f, spec.rule, spec.ruleW, spec.ruleAnchor and rawget(f, spec.ruleAnchor)) end
  if spec.primary then markPrimary(f, spec.primary) end
  if spec.extra then spec.extra(f, spec) end
  -- rows and lines built later (a refresh, a new page): restyled on the next refresh or show
  if type(rawget(f, "Refresh")) == "function" and not f.fgRefreshWrapped then
    f.fgRefreshWrapped = true
    local raw = f.Refresh
    f.Refresh = function(self, ...)
      local a, b, c = raw(self, ...)
      walkSoon(self)
      return a, b, c
    end
  end
  -- (HookScript: a handler the popup or another addon added with HookScript stays)
  if f.HookScript then f:HookScript("OnShow", function(self) walkSoon(self) end) end
  return f
end

-- restyle safely: a fault in the look never stops a popup from working (it is reported once)
local function safeSkin(f, spec)
  local ok, err = pcall(P.Skin, f, spec)
  if not ok then
    P.errors[#P.errors + 1] = tostring(err)
    if f then f.fgPopup = true end
    if #P.errors == 1 and geterrorhandler then local h = geterrorhandler(); if h then pcall(h, err) end end
  end
  return f
end

---------------------------------------------------------------- the popups, by global name
local function goldLine(fs)
  if fs and fs.SetTextColor then fs:SetTextColor(C.goldHi[1], C.goldHi[2], C.goldHi[3]) end
end
local POPUPS = {
  TapCatForeverBag = { primary = { "Open everything" } },
  TapCatForeverCompendium = { titleX = 34 },
  TapCatForeverLootReveal = { primary = { "ok" } },
  TapCatForeverReel = { extra = function(f)
    -- the marker down the middle: gold, thinner, with the gold carets
    for _, r in ipairs({ f:GetRegions() }) do
      if r.GetObjectType and r:GetObjectType() == "Texture" and r.GetWidth and abs((r:GetWidth() or 0) - 4) < 0.5 then
        r:SetColorTexture(C.goldHi[1], C.goldHi[2], C.goldHi[3], 0.95); r:SetWidth(2)
      end
    end
    -- (the carets point in at the marker: down over it, up under it)
    local ar = rawget(f, "arrows")
    if type(ar) == "table" and ar[1] and ar[2] then ar[1]:SetTexCoord(0, 1, 0, 1); ar[2]:SetTexCoord(0, 1, 1, 0) end
  end },
  TapCatForeverWelcome = { title = false, primary = { "Next", "Let's tap" } },
  TapCatForeverWhatsNew = { bigTitle = true, primary = { "done" } },
  TapCatForeverPatchNotes = { head = 44 },
  TapCatForeverFamilyCard = { bandH = 66, primary = { "ok" } },
  TapCatForeverPouchTrade = { extra = function(f)
    -- the glow behind Silas's ticket: the skin's gold, softer
    for _, r in ipairs({ f:GetRegions() }) do
      if r.GetObjectType and r:GetObjectType() == "Texture" and r.GetBlendMode and r:GetBlendMode() == "ADD" then
        r:SetVertexColor(C.gold[1], C.gold[2], C.gold[3], 0.45)
      end
    end
  end },
  -- (by day, the haul and the Faire's deals: Collect is a taller button here, so the odds and the summary over it
  -- move up clear of it, after each deal's layout; its label without the game font's shadow, which shows as a ghost
  -- beside Inter)
  TapCatForeverFaireReveal = { after = function(f)
    -- (at night: the Forged panel with its violet glow and the motes, without the tent's velvet curtains)
    local d = f.night
    if d and not d.fgPlain then
      d.fgPlain = true
      for i = 1, 2 do local c = d["curtain" .. i]; if c then c:Hide(); c.Show = c.Hide end end
    end
    if not (f.odds and f.collect) then return end
    local l = f.collect.label
    if l and l.SetShadowOffset then l:SetShadowOffset(0, 0) end
    if not f.nightOn then f.odds:ClearAllPoints(); f.odds:SetPoint("BOTTOM", 0, 62) end
  end },
  TapCatForeverDungeonReward = { },
  TapCatForeverQuartermaster = { },
  TapCatForeverDiscord = { tick = false, primary = { "claim" } },
  TapCatForeverPartyProfile = { },
  TapCatForeverDyeVat = { },
  TapCatForeverFeedback = { },
  TapCatForeverCompanions = { },
  -- (the footnote's two lines of Inter need more room than the game font's: it goes under the milestone cards and
  -- the popup grows to hold it, with a little air between its lines)
  TapCatForeverHall = { extra = function(f)
    local m = f.miles and f.miles[1]
    if not (f.foot and m) then return end
    f:SetHeight((f:GetHeight() or 486) + 30)
    f.foot:ClearAllPoints(); f.foot:SetPoint("TOP", f, "TOP", 0, -(364 + 92 + 12))
    if f.foot.SetSpacing then f.foot:SetSpacing(2) end
  end },
  TapCatForeverCommissions = { extra = function(f)
    for _, fs in ipairs({ f.help, f.shopView and f.shopView.help }) do
      if fs and fs.SetSpacing then fs:SetSpacing(2) end
    end
  end },
  -- (the Forge's page buttons: underline tabs, as the Commissions' are, the chosen one white over a gold line; the
  -- page greys out the chosen one, so each stays clickable here and a click on the chosen one does nothing)
  TapCatForeverForge = { extra = function(f)
    if not (f.tabs and f.Refresh) or f.fgTabs then return end
    f.fgTabs = true
    for _, b in ipairs(f.tabs) do
      local click = b.GetScript and b:GetScript("OnClick")
      if click then b:SetScript("OnClick", function(self, ...) if self.key ~= f.page then return click(self, ...) end end) end
    end
    local raw = f.Refresh
    f.Refresh = function(self, ...)
      local r = raw(self, ...)
      for _, b in ipairs(self.tabs) do
        b:SetEnabled(true)
        if b.key == self.page then b:LockHighlight() else b:UnlockHighlight() end
      end
      return r
    end
    if f.IsShown and f:IsShown() then f:Refresh() end
  end },
  TapCatForeverTitles = { },
  TapCatForeverWelcomeBack = { primary = { "collect" } },
  TapCatForeverCompanionTreats = { },
  TapCatForeverChessPrompt = { small = true, title = false, primary = { "yes" } },
  TapCatForeverDeathRollPrompt = { small = true, title = false, primary = { "yes" } },
  TapCatForeverGroupExpPrompt = { small = true, title = false, primary = { "yes" } },
  TapCatForeverNewsStrip = { small = true, title = false },
  TapCatForeverLootToasts = { title = false },
  TapCatForeverNotices = { title = false },
}
P.POPUPS = POPUPS
-- the notices and loot lines are small frames that come and go: walked (fonts) after each one, never framed
local LINES = { TapCatForeverLootToasts = true, TapCatForeverNotices = true }

-- the notices and loot lines: every new line walked (the walk finds only what is new)
local function skinLines(name)
  local f = rawget(_G, name)
  if type(f) ~= "table" then return end
  if not f.fgPopup then f.fgPopup = true; makeFonts() end
  walk(f, f, 0)
end
-- every popup made so far and not yet restyled (the frames come from the openers below)
local function scan()
  for name, spec in pairs(POPUPS) do
    if LINES[name] then skinLines(name)
    else
      local f = rawget(_G, name)
      if type(f) == "table" and not f.fgPopup then safeSkin(f, spec) end
    end
  end
end
P.Scan = scan

-- a popup made by a local builder: TCF.SkinPopup(f) right after it is made (does nothing in classic)
function TCF.SkinPopup(f, spec)
  if not f or not on() then return f end
  if type(spec) ~= "table" then
    local n = f.GetName and f:GetName()
    spec = (n and POPUPS[n]) or {}
  end
  return safeSkin(f, spec)
end

---------------------------------------------------------------- the addon's openers, wrapped while Forged is on
local OPENERS = {
  "CreateBag", "ToggleBag", "CreateCompendium", "ToggleCompendium", "CreateLootReveal", "ShowLootReveal",
  "ShowLootRevealDirect", "PlayChestReel", "ShowWelcome", "ShowNewsPopup", "ShowPatchNotes", "CheckNews", "RefCardCheck",
  "ShowPouchTrade", "CreatePouchTrade", "PlayFaireReveal", "ShowDungeonReward", "CreateQuartermaster",
  "ToggleQuartermaster", "ShowDiscord", "ShowPartyProfile", "CreateDyeVatWindow", "ToggleDyeVat", "ShowFeedback",
  "CreateCompanionWindow", "ToggleCompanions", "CreateHallWindow", "ToggleHall", "CreateCommissionWindow",
  "ToggleCommissions", "CreateForge", "ToggleForge", "OpenTitlePicker", "ShowWelcomeBack", "ShowLootToast", "ShowNotice",
}
-- (the openers that come often only look at their own lines; the others look for any popup not yet restyled)
local LINE_OF = { ShowLootToast = "TapCatForeverLootToasts", ShowNotice = "TapCatForeverNotices" }
-- (a popup that lays itself out afresh each time it opens: its spec's after(f) runs once that is done)
local AFTER_OF = { PlayFaireReveal = "TapCatForeverFaireReveal" }
local function after(name, ...)
  if TCF.skinActive == F then
    local own = LINE_OF[name]
    if own then skinLines(own) else scan() end
    local an = AFTER_OF[name]
    local af = an and rawget(_G, an)
    if type(af) == "table" and POPUPS[an].after then
      local ok, e = pcall(POPUPS[an].after, af)
      if not ok then P.errors[#P.errors + 1] = an .. ": " .. tostring(e) end
    end
  end
  return ...
end
local function wrap(name)
  local raw = rawget(TCF, name)
  if type(raw) ~= "function" or P.wrapped[name] == raw then return end
  -- (the answers pass straight through: no table per call)
  local w = function(...)
    on()
    return after(name, raw(...))
  end
  TCF[name] = w
  P.wrapped[name] = w
end

---------------------------------------------------------------- GameTooltip while the addon owns it
local TIP = { on = {}, lines = {} }
P.tip = TIP
local function ownedByAddon(o)
  local n = 0
  while o and n < 30 do
    local nm = o.GetName and o:GetName()
    if type(nm) == "string" and nm:sub(1, 13) == "TapCatForever" then return true end
    o = o.GetParent and o:GetParent()
    n = n + 1
  end
  return false
end
P.OwnedByAddon = ownedByAddon
local BD_TIP = { bgFile = A .. "white", edgeFile = AP .. "edge_tip", tile = true, tileSize = 8, edgeSize = 16,
                 insets = { left = 2, right = 2, top = 2, bottom = 2 } }
local function tipDeco(tt)
  local d = tt.fgTipDeco
  if d then return d end
  d = {}
  -- (the tooltip's own picture is hidden while ours shows: a textured fill, a gold hairline along the top)
  local fill = Tex(tt, "BACKGROUND", -7, A .. "metal", C.panel, 0.97)
  fill:SetPoint("TOPLEFT", 1, -1); fill:SetPoint("BOTTOMRIGHT", -1, 1)
  local top = Tex(tt, "BORDER", 1, A .. "fade_both", C.gold, 0.6)
  top:SetHeight(1); top:SetPoint("TOPLEFT", 2, -2); top:SetPoint("TOPRIGHT", -2, -2)
  local lines = F.Lines(tt, "BORDER", C.line, 1, 0, 0)
  local br = F.Brackets(tt, 8, C.gold, 0.9, 0, "BORDER")
  d.tex = { fill, top }
  for _, x in ipairs(lines) do d.tex[#d.tex + 1] = x end
  for _, x in ipairs(br) do d.tex[#d.tex + 1] = x end
  for _, x in ipairs(d.tex) do x:Hide() end
  tt.fgTipDeco = d
  return d
end
local function lineFS(tt, i, side)
  local n = tt.GetName and tt:GetName()
  return n and rawget(_G, n .. "Text" .. side .. i)
end
-- a line in Inter while the box is ours; WoW's own font comes back when it isn't
local function fontLine(tt, i)
  for _, side in ipairs({ "Left", "Right" }) do
    local fs = lineFS(tt, i, side)
    if fs and fs.SetFontObject then
      if not fs.fgTipSaved then
        fs.fgTipSaved = true
        fs.fgTipFO = fs.GetFontObject and fs:GetFontObject()
        if not fs.fgTipFO and fs.GetFont then fs.fgTipFont = { fs:GetFont() } end
        local l = tt.fgTipLines or {}
        tt.fgTipLines = l
        l[#l + 1] = fs
      end
      local want = (i == 1 and side == "Left") and P.fonts.tipHead or P.fonts.tipText
      -- (a font object brings its own colour: the line's colour is kept, WoW's gold heading in the skin's gold)
      local r, g, b, a
      if fs.GetTextColor then r, g, b, a = fs:GetTextColor() end
      if want and fs.fgTipWant ~= want then
        fs.fgTipWant = want
        fs:SetFontObject(want)
        TIP.changed = true
        if r then fs:SetTextColor(r, g, b, a) end
      end
      if near(r, g, b, 1, 0.82, 0) then fs:SetTextColor(C.goldHi[1], C.goldHi[2], C.goldHi[3]) end
    end
  end
end
local function tipFonts(tt)
  local n = tt.NumLines and tonumber(tt:NumLines()) or 0
  for i = 1, n do fontLine(tt, i) end
end
local function tipStyle(tt)
  if TIP.on[tt] then return end
  TIP.on[tt] = true
  makeFonts()
  local d = tipDeco(tt)
  local ns = rawget(tt, "NineSlice")
  if type(ns) == "table" and ns.SetAlpha then
    d.nsAlpha = ns.GetAlpha and ns:GetAlpha() or 1
    ns:SetAlpha(0)
  elseif tt.GetBackdrop and tt.SetBackdrop then
    local bd = tt:GetBackdrop()
    if bd then
      d.bd = bd
      d.bdC = { tt:GetBackdropColor() }
      d.bdE = { tt:GetBackdropBorderColor() }
      tt:SetBackdrop(nil)
    end
  end
  for _, x in ipairs(d.tex) do x:Show() end
end
local function tipRestore(tt)
  if not TIP.on[tt] then return end
  TIP.on[tt] = nil
  local d = tt.fgTipDeco
  if d then
    for _, x in ipairs(d.tex) do x:Hide() end
    local ns = rawget(tt, "NineSlice")
    if d.nsAlpha and type(ns) == "table" then ns:SetAlpha(d.nsAlpha) end
    d.nsAlpha = nil
    if d.bd then
      tt:SetBackdrop(d.bd)
      if d.bdC[1] then tt:SetBackdropColor(unpack(d.bdC)) end
      if d.bdE[1] then tt:SetBackdropBorderColor(unpack(d.bdE)) end
      d.bd = nil
    end
  end
  -- every line we changed goes back to the font it had
  for _, fs in ipairs(tt.fgTipLines or {}) do
    if fs.fgTipFO then fs:SetFontObject(fs.fgTipFO)
    elseif fs.fgTipFont and fs.fgTipFont[1] then fs:SetFont(unpack(fs.fgTipFont)) end
    fs.fgTipSaved, fs.fgTipFO, fs.fgTipFont, fs.fgTipWant = nil, nil, nil, nil
  end
  tt.fgTipLines = nil
end
P.TipStyle, P.TipRestore = tipStyle, tipRestore
-- on each SetOwner: ours or not; on each line and Show: the fonts; on hide: put back
local function tipOwner(tt, owner)
  if on() and ownedByAddon(owner) then tipStyle(tt) else tipRestore(tt) end
end
local function tipShown(tt)
  if TIP.busy then return end
  if not TIP.on[tt] then
    -- (no SetOwner hook on this client: decide on show)
    if not TIP.ownerHooked and on() and tt.GetOwner and ownedByAddon(tt:GetOwner()) then tipStyle(tt) else return end
  end
  TIP.changed = false
  tipFonts(tt)
  -- the box sized itself with the old fonts: once more with ours. (The lines get our fonts as they are added, in
  -- the AddLine hooks, so this second Show, which other addons' Show hooks also see, only happens for a line set
  -- another way, such as the first line by SetText.)
  if TIP.changed then TIP.busy = true; pcall(tt.Show, tt); TIP.busy = false end
end
P.TipShown = tipShown
local function hookTooltip(tt)
  if not tt or tt.fgTipHooked then return end
  tt.fgTipHooked = true
  if hooksecurefunc then
    hooksecurefunc(tt, "SetOwner", tipOwner)
    TIP.ownerHooked = true
    hooksecurefunc(tt, "Show", tipShown)
    local function added() if TIP.on[tt] then local n = tt:NumLines(); if n then fontLine(tt, n) end end end
    if tt.AddLine then hooksecurefunc(tt, "AddLine", added) end
    if tt.AddDoubleLine then hooksecurefunc(tt, "AddDoubleLine", added) end
  elseif tt.HookScript then
    tt:HookScript("OnShow", tipShown)
  end
  if tt.HookScript then tt:HookScript("OnHide", tipRestore) end
end
-- the gear compare boxes are the addon's own tooltips: always in the skin
local function compareTips()
  for i = 1, 4 do
    local tt = rawget(_G, "TapCatForeverCompareTip" .. i)
    if tt and not tt.fgOwnTip then
      tt.fgOwnTip = true
      tipStyle(tt); tipFonts(tt)
      -- (like GameTooltip: a box that sized itself with the old fonts sizes itself once more with ours)
      if hooksecurefunc then hooksecurefunc(tt, "Show", function(self)
        if TIP.busy then return end
        TIP.on[self] = nil; tipStyle(self)
        TIP.changed = false
        tipFonts(self)
        if TIP.changed then TIP.busy = true; pcall(self.Show, self); TIP.busy = false end
      end) end
    end
  end
end

---------------------------------------------------------------- StaticPopup boxes while they show the addon's question
local DLG = { on = {} }
P.dlg = DLG
local function ours(which) return type(which) == "string" and which:sub(1, 14) == "TAPCATFOREVER_" end
local function dlgParts(d)
  local n = d.GetName and d:GetName()
  local parts = { text = rawget(d, "text") or (n and rawget(_G, n .. "Text")), buttons = {} }
  for i = 1, 4 do
    local b = rawget(d, "button" .. i) or (n and rawget(_G, n .. "Button" .. i))
    if b then parts.buttons[#parts.buttons + 1] = b end
  end
  return parts
end
local function btnSkin(b, primary)
  local s = b.fgDlg
  if not s then
    s = {}
    local fill = Tex(b, "BACKGROUND", 7, A .. "grad_v", C.btn, 1)
    fill:SetPoint("TOPLEFT", 1, -1); fill:SetPoint("BOTTOMRIGHT", -1, 1)
    local edge = F.Lines(b, "OVERLAY", C.btnLine, 1, 0)
    local glow = Tex(b, "HIGHLIGHT", 0, A .. "glow_up", C.gold, 0.2); glow:SetBlendMode("ADD")
    glow:SetPoint("TOPLEFT", 1, -1); glow:SetPoint("BOTTOMRIGHT", -1, 1)
    s.fill, s.edge, s.glow = fill, edge, glow
    b.fgDlg = s
  end
  s.hidden = {}
  -- the template's red three-part plate goes while the box is ours
  for _, k in ipairs({ "Left", "Middle", "Right" }) do
    local t = rawget(b, k)
    if type(t) == "table" and t.SetAlpha then s.hidden[#s.hidden + 1] = { t, t.GetAlpha and t:GetAlpha() or 1 }; t:SetAlpha(0) end
  end
  for _, g in ipairs({ "GetNormalTexture", "GetPushedTexture", "GetHighlightTexture", "GetDisabledTexture" }) do
    local t = b[g] and b[g](b)
    if t and t ~= s.glow and t.SetAlpha then s.hidden[#s.hidden + 1] = { t, t.GetAlpha and t:GetAlpha() or 1 }; t:SetAlpha(0) end
  end
  local c = primary and C.cta or C.btn
  s.fill:SetVertexColor(c[1], c[2], c[3], 1)
  local e = primary and C.ctaEdge or C.btnLine
  s.edge:Color(e[1], e[2], e[3], 1)
  s.fill:Show(); s.edge:Show(); s.glow:Show()
  if b.GetNormalFontObject then
    s.fonts = { b:GetNormalFontObject(), b.GetHighlightFontObject and b:GetHighlightFontObject(), b.GetDisabledFontObject and b:GetDisabledFontObject() }
    local n = primary and F.own.cta or P.fonts.dlgBtn
    if n then
      b:SetNormalFontObject(n)
      if b.SetHighlightFontObject then b:SetHighlightFontObject(primary and F.own.ctaHi or P.fonts.dlgBtnHi) end
      if b.SetDisabledFontObject then b:SetDisabledFontObject(P.fonts.dlgBtnOff) end
    end
  end
end
local function btnRestore(b)
  local s = b.fgDlg
  if not s then return end
  s.fill:Hide(); s.edge:Hide(); s.glow:Hide()
  for _, h in ipairs(s.hidden or {}) do h[1]:SetAlpha(h[2]) end
  s.hidden = nil
  if s.fonts then
    if s.fonts[1] then b:SetNormalFontObject(s.fonts[1]) end
    if s.fonts[2] and b.SetHighlightFontObject then b:SetHighlightFontObject(s.fonts[2]) end
    if s.fonts[3] and b.SetDisabledFontObject then b:SetDisabledFontObject(s.fonts[3]) end
    s.fonts = nil
  end
end
local function dlgStyle(d)
  if DLG.on[d] then return end
  DLG.on[d] = true
  makeFonts()
  local s = d.fgDlgDeco
  if not s then
    s = {}
    local fill = Tex(d, "BACKGROUND", -7, A .. "metal", C.win, 0.97)
    fill:SetPoint("TOPLEFT", 2, -2); fill:SetPoint("BOTTOMRIGHT", -2, 2)
    local top = Tex(d, "BORDER", 1, A .. "fade_both", C.gold, 0.55)
    top:SetHeight(1); top:SetPoint("TOPLEFT", 3, -3); top:SetPoint("TOPRIGHT", -3, -3)
    s.tex = { fill, top }
    for _, x in ipairs(F.Lines(d, "BORDER", C.goldDim, 1, 0, 1)) do s.tex[#s.tex + 1] = x end
    for _, x in ipairs(F.Brackets(d, 14, C.gold, 1, 0, "BORDER")) do s.tex[#s.tex + 1] = x end
    d.fgDlgDeco = s
  end
  s.hidden = {}
  for _, k in ipairs({ "NineSlice", "Border", "BG", "Bg" }) do
    local x = rawget(d, k)
    if type(x) == "table" and x.SetAlpha then s.hidden[#s.hidden + 1] = { x, x.GetAlpha and x:GetAlpha() or 1 }; x:SetAlpha(0) end
  end
  if d.GetBackdrop and d.SetBackdrop then
    local bd = d:GetBackdrop()
    if bd then s.bd, s.bdC, s.bdE = bd, { d:GetBackdropColor() }, { d:GetBackdropBorderColor() }; d:SetBackdrop(nil) end
  end
  for _, x in ipairs(s.tex) do x:Show() end
  local parts = dlgParts(d)
  if parts.text and parts.text.SetFontObject then
    s.textFO = parts.text.GetFontObject and parts.text:GetFontObject()
    parts.text:SetFontObject(P.fonts.dlgText)
  end
  s.text = parts.text
  for i, b in ipairs(parts.buttons) do btnSkin(b, i == 1) end
  s.buttons = parts.buttons
  -- (the box measured its text in WoW's font: once more in ours)
  if StaticPopup_Resize then pcall(StaticPopup_Resize, d, d.which) end
end
local function dlgRestore(d)
  if not DLG.on[d] then return end
  DLG.on[d] = nil
  local s = d.fgDlgDeco
  if not s then return end
  for _, x in ipairs(s.tex) do x:Hide() end
  for _, h in ipairs(s.hidden or {}) do h[1]:SetAlpha(h[2]) end
  s.hidden = nil
  if s.bd then
    d:SetBackdrop(s.bd)
    if s.bdC[1] then d:SetBackdropColor(unpack(s.bdC)) end
    if s.bdE[1] then d:SetBackdropBorderColor(unpack(s.bdE)) end
    s.bd = nil
  end
  if s.text and s.textFO then s.text:SetFontObject(s.textFO) end
  s.textFO = nil
  for _, b in ipairs(s.buttons or {}) do btnRestore(b) end
  s.buttons = nil
end
P.DlgStyle, P.DlgRestore = dlgStyle, dlgRestore
local function dlgCheck(d)
  if not d then return end
  if not d.fgDlgHooked and d.HookScript then
    d.fgDlgHooked = true
    d:HookScript("OnHide", dlgRestore)
  end
  if on() and d.IsShown and d:IsShown() and ours(d.which) then dlgStyle(d) else dlgRestore(d) end
end
local function dlgAll()
  for i = 1, (STATICPOPUP_NUMDIALOGS or 4) do dlgCheck(rawget(_G, "StaticPopup" .. i)) end
end
P.DlgAll = dlgAll

---------------------------------------------------------------- switching it on
function P.Install()
  if P.installed or TCF.skinActive ~= F and not chosen() then return end
  P.installed = true
  P.wrapped = P.wrapped or {}
  for _, name in ipairs(OPENERS) do wrap(name) end
  -- the compare boxes come with the gear tooltips (on every hover: only they are looked at)
  do
    local raw = rawget(TCF, "ShowGearCompare")
    if type(raw) == "function" and not P.wrapped.ShowGearCompare then
      local function done(...)
        if TCF.skinActive == F then compareTips() end
        return ...
      end
      TCF.ShowGearCompare = function(...) return done(raw(...)) end
      P.wrapped.ShowGearCompare = TCF.ShowGearCompare
    end
  end
  if GameTooltip then hookTooltip(GameTooltip) end
  if hooksecurefunc and StaticPopup_Show then
    hooksecurefunc("StaticPopup_Show", function() if TCF.skinActive == F then dlgAll() end end)
  end
  -- (the popups already up when the skin came on)
  if TCF.skinActive == F then scan() end
end

-- the skin comes on with the window (Skin.lua's TCF:ActivateSkin): the popups follow
do
  local act = F.Activate
  F.Activate = function(self, ...)
    local r = act and act(self, ...)
    makeFonts()
    P.Install()
    return r
  end
end
-- with Forged saved, the openers are wrapped at login, before any popup can be made (the skin itself comes on with the
-- first popup or the window, whichever is first)
do
  local ev = CreateFrame("Frame")
  ev:RegisterEvent("PLAYER_LOGIN")
  ev:SetScript("OnEvent", function(self)
    if self.UnregisterEvent then self:UnregisterEvent("PLAYER_LOGIN") end
    if chosen() then P.Install() end
  end)
end
