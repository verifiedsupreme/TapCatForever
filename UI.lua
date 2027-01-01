-- TapCatForever: HUD cat, main window (wardrobe / shop / achievements / settings), minimap button
local ADDON, TCF = ...

local floor, min, max = math.floor, math.min, math.max
local BT = BackdropTemplateMixin and "BackdropTemplate" or nil
local ART = TCF.ART_PATH
local function coinStr(n, size) return "|T" .. ART .. "ui_coin:" .. (size or 14) .. ":" .. (size or 14) .. "|t " .. TCF.Commas(n) end

local BACKDROP_PANEL = {
  bgFile = "Interface\\Tooltips\\UI-Tooltip-Background", edgeFile = "Interface\\Tooltips\\UI-Tooltip-Border",
  tile = true, tileSize = 16, edgeSize = 14, insets = { left = 3, right = 3, top = 3, bottom = 3 },
}
local BACKDROP_DIALOG = {
  bgFile = "Interface\\DialogFrame\\UI-DialogBox-Background-Dark", edgeFile = "Interface\\DialogFrame\\UI-DialogBox-Border",
  tile = true, tileSize = 32, edgeSize = 32, insets = { left = 11, right = 12, top = 12, bottom = 11 },
}

local function Panel(parent, w, h, alpha)
  local f = CreateFrame("Frame", nil, parent, BT)
  if w then f:SetSize(w, h) end
  local S = TCF:Skin()   -- (the window's look, Skin.lua: the classic one has no PanelStyle)
  if S.PanelStyle then S.PanelStyle(f, alpha)
  elseif f.SetBackdrop then
    f:SetBackdrop(BACKDROP_PANEL)
    f:SetBackdropColor(0.06, 0.05, 0.09, alpha or 0.85)
    f:SetBackdropBorderColor(0.45, 0.40, 0.55, 1)
  end
  return f
end

local function Text(parent, font, txt, justify)
  local fs = parent:CreateFontString(nil, "OVERLAY", TCF.SkinFont(font or "GameFontHighlight"))
  if txt then fs:SetText(txt) end
  if justify then fs:SetJustifyH(justify) end
  return fs
end

local function Button(parent, txt, w, h, onClick)
  local S = TCF:Skin()
  local b = S.MakeButton and S.MakeButton(parent, w, h) or CreateFrame("Button", nil, parent, "UIPanelButtonTemplate")
  b:SetSize(w or 100, h or 22)
  b:SetText(txt)
  b:SetScript("OnClick", onClick)
  return b
end

-- (1.9.2) the title line in the character column: the pencil's size and its gap after the title,
-- and the room the title has (the 292 px column, less the pencil and its gap)
local TITLE_EDIT, TITLE_EDIT_GAP, TITLE_COL = 14, 5, 292
TCF.UI = TCF.UI or {}
TCF.UI.TITLE_EDIT, TCF.UI.TITLE_EDIT_GAP, TCF.UI.TITLE_COL = TITLE_EDIT, TITLE_EDIT_GAP, TITLE_COL
TCF.UI.TITLE_ROOM = TITLE_COL - TITLE_EDIT - TITLE_EDIT_GAP
-- a long title steps down to the small font only when it would not fit at the normal size: the width
-- measured in the game (outside it, about 6.5 a letter at the normal size, 5.5 at the small one); in the
-- small font it goes back up once it would fit at the normal size again (12 to 10: 5/6 of the width)
function TCF.UI.FitTitleLine(fs, plain)
  local room = TCF.UI.TITLE_ROOM
  local w = fs.GetStringWidth and fs:GetStringWidth()
  w = tonumber(w)
  if not w or w <= 0 then w = #plain * (fs.small and 5.5 or 6.5) end
  local small
  if fs.small then small = w > room * 10 / 12 else small = w > room end
  if small ~= (fs.small or false) and fs.SetFontObject then
    fs.small = small
    fs:SetFontObject(TCF.SkinFont(small and "GameFontHighlightSmall" or "GameFontHighlight"))
  end
  return small
end

local function Tip(owner, fn)
  owner:SetScript("OnEnter", function(self)
    GameTooltip:SetOwner(self, "ANCHOR_RIGHT"); fn(GameTooltip, self); GameTooltip:Show()
  end)
  owner:SetScript("OnLeave", function() GameTooltip:Hide() end)
end

-- A quiet tooltip, for a control players click over and over (a gathering spot and its hand
-- tool, a garden plot): no box while they click, so it never covers the page. Holding Shift while
-- pointing at it shows the box, and it comes and goes as Shift is pressed or let go. always(owner),
-- when given and true, shows the box without Shift (a locked spot, a tool that can't be used yet or
-- a plot to buy: nobody clicks those over and over). The keys are checked only while the mouse is
-- over such a control. Whether the box is up is read from GameTooltip itself (owned by the control
-- and shown), so a box something else took or hid is never hidden or left up by mistake.
local quietOwner, quietT = nil, 0
local quietWatch = CreateFrame("Frame")
quietWatch:Hide()
local function quietWant(o)
  if IsShiftKeyDown and IsShiftKeyDown() then return true end
  return (o.quietAlways and o.quietAlways(o)) and true or false
end
local function quietUp(o)
  return (GameTooltip:IsOwned(o) and GameTooltip:IsShown()) and true or false
end
local function quietStop()
  quietOwner = nil; quietWatch:Hide()
end
local function quietDraw(o)
  local want, up = quietWant(o), quietUp(o)
  if want and not up then
    GameTooltip:SetOwner(o, "ANCHOR_RIGHT")
    local ok, err = pcall(o.quietTip, GameTooltip, o)
    if not ok then
      -- a broken box: stop watching (no retry every tick) and report the error once
      GameTooltip:Hide(); quietStop(); error(err, 0)
    end
    GameTooltip:Show()
  elseif up and not want then
    GameTooltip:Hide()
  end
end
quietWatch:SetScript("OnUpdate", function(self, e)
  local o = quietOwner
  if not o or (o.IsVisible and not o:IsVisible()) then
    if o and quietUp(o) then GameTooltip:Hide() end
    quietStop(); return
  end
  quietT = quietT + (e or 0)
  if quietT < 0.05 then return end
  quietT = 0
  quietDraw(o)
end)
local function QuietTip(owner, fn, always)
  owner.quietTip, owner.quietAlways = fn, always
  owner:SetScript("OnEnter", function(self)
    -- the last quiet control's box goes, even when its OnLeave comes late
    local prev = quietOwner
    if prev and prev ~= self and quietUp(prev) then GameTooltip:Hide() end
    quietOwner, quietT = self, 0
    quietWatch:Show()
    quietDraw(self)
  end)
  owner:SetScript("OnLeave", function(self)
    if quietOwner == self then quietStop() end
    if quietUp(self) then GameTooltip:Hide() end
  end)
end

-- noSource: leave out the "how to get" lines (the Compendium adds its own section)
function TCF:ItemTooltip(tt, it, noSource)
  local col = TCF.RARITY[it.rarity].color
  tt:AddLine("|T" .. TCF.Icon(it.icon) .. ":20:20|t " .. it.name, col[1], col[2], col[3])
  tt:AddLine(TCF.RARITY[it.rarity].name .. " " .. TCF.SLOT_BY_KEY[it.slot].name, 1, 1, 1)
  -- crafted cosmetics and skins (Compendium.lua knows the recipes)
  local crafted = TCF.CraftSourceOf and TCF.CraftSourceOf(it)
  if crafted then
    tt:AddLine("Cosmetic only (no stats)", 0.82, 0.55, 1)
  else
    tt:AddLine("Cosmetic: changes your cat's look only, no stats", 0.82, 0.55, 1)
  end
  if it.class then
    local cl = TCF.CLASS_BY_KEY[it.class]
    tt:AddLine(cl.name .. " only", cl.color[1], cl.color[2], cl.color[3])
  else
    tt:AddLine("Any class", 0.7, 0.7, 0.7)
  end
  local owned = self.db.owned[it.id]
  if owned then
    tt:AddLine("Collected" .. (owned > 1 and (" (x" .. owned .. ")") or ""), 0.3, 1, 0.3)
    -- the full recipe is in "how to get"; once collected, just say how it is made
    local how = crafted and not noSource and TCF.CraftShortLine and TCF.CraftShortLine(it)
    if how then tt:AddLine(how, 1, 0.82, 0, true) end
  elseif not noSource and self.HowToGet then
    -- how to get it (Compendium.lua), the same lines the Compendium shows
    for _, line in ipairs(self:HowToGet(it)) do tt:AddLine(line, 1, 0.82, 0, true) end
  end
end

---------------------------------------------------------------- item preview cell
local function CropToBounds(tex, art)
  local b = TCF.ArtBounds[art] or { 0, 0, 1, 1 }
  local w, h = b[3] - b[1], b[4] - b[2]
  local s = min(1, max(w, h) + 0.06)
  local cx, cy = (b[1] + b[3]) / 2, (b[2] + b[4]) / 2
  local l, t = cx - s / 2, cy - s / 2
  l = max(0, min(1 - s, l)); t = max(0, min(1 - s, t))
  tex:SetTexCoord(l, l + s, t, t + s)
end

-- Cartoon cat pictures (skins, fur colours, fur patterns): the same drawings as the cat on
-- screen (TCF.VEC "cat:" keys), tinted and fitted to the box. Draw order follows CatVector.lua.
-- { texture slot, layer, sublevel }. ARTWORK 0-2 belong to the cosmetic layers (hidden here).
local CAT_LAYERS = {
  { "body_t", "BORDER", -5 }, { "belly", "BORDER", -4 }, { "body_marks_t", "BORDER", -3 }, { "patB", "BORDER", -2 },
  { "patB2", "BORDER", -1 }, { "body_line", "BORDER", 0 }, { "mane", "BORDER", 1 },
  { "head_t", "ARTWORK", 3 }, { "head_marks_t", "ARTWORK", 4 }, { "patH", "ARTWORK", 5 }, { "patH2", "ARTWORK", 6 },
  { "face", "ARTWORK", 7 }, { "iris", "OVERLAY", -8 },
  { "paw_L_t", "OVERLAY", -6 }, { "patPL", "OVERLAY", -5 }, { "paw_L", "OVERLAY", -4 },
  { "paw_R_t", "OVERLAY", -3 }, { "patPR", "OVERLAY", -2 }, { "paw_R", "OVERLAY", -1 },
}
local CAT_STRIPE = 0.8  -- plain tabby stripes: the fur colour, darker (as in CatVector.lua)

-- fur colour, fur alpha, pattern art, pattern colours, eye colour, mane colour, plain stripes?
local function catLook(it)
  if it.slot == "skin" then
    local ov = it.overlay
    return it.c1, it.alpha or 1, ov and ov[1], ov and ov[2], ov and (ov[3] or ov[2]), it.eyes, it.mane, false
  elseif it.slot == "fur" then
    return it.c1, it.alpha or 1, nil, nil, nil, nil, nil, true
  end
  -- a fur pattern on its own: shown on a fur that makes its colour stand out
  local c = it.c1
  local light = 0.3 * c[1] + 0.59 * c[2] + 0.11 * c[3] > 0.7
  return light and { 0.36, 0.34, 0.40 } or { 1.00, 0.92, 0.80 }, 1, it.art, it.c1, it.c2 or it.c1, nil, nil, false
end

local function SetCatPicture(self, it, desat)
  local V = TCF.VEC
  local T = self.catTex
  if not T then
    T = {}
    for _, l in ipairs(CAT_LAYERS) do T[l[1]] = self:CreateTexture(nil, l[2], nil, l[3]) end
    self.catTex = T
  end
  local fur, alpha, art, c1, c2, eyes, mane, plain = catLook(it)
  local white = { 1, 1, 1 }
  local want = {
    body_t = { "cat:body_t", fur, alpha }, belly = { "cat:belly" }, body_line = { "cat:body_line" },
    head_t = { "cat:head_t", fur, alpha }, face = { "cat:face_normal" },
    paw_L_t = { "cat:paw_L_down_t", fur, alpha }, paw_L = { "cat:paw_L_down" },
    paw_R_t = { "cat:paw_R_down_t", fur, alpha }, paw_R = { "cat:paw_R_down" },
  }
  if plain then
    local dark = { fur[1] * CAT_STRIPE, fur[2] * CAT_STRIPE, fur[3] * CAT_STRIPE }
    want.body_marks_t = { "cat:body_marks_t", dark, alpha }; want.head_marks_t = { "cat:head_marks_t", dark, alpha }
  end
  if art then
    local name = art:gsub("^pat_", ""):gsub("^skin_", "")
    local k = "cat:pat_" .. name .. "_"
    want.patB, want.patB2 = { k .. "body", c1 }, { k .. "body2", c2 }
    want.patH, want.patH2 = { k .. "head", c1 }, { k .. "head2", c2 }
    want.patPL, want.patPR = { k .. "paw_L", c1 }, { k .. "paw_R", c1 }
  end
  if mane then want.mane = { "cat:mane", mane } end
  if eyes then want.iris = { "cat:iris_normal", eyes } end
  -- fit everything that is drawn into the box
  local x0, y0, x1, y1 = 1e9, 1e9, -1e9, -1e9
  for _, w in pairs(want) do
    local e = V[w[1]]
    if e then x0 = min(x0, e[2]); y0 = min(y0, e[3]); x1 = max(x1, e[2] + e[4]); y1 = max(y1, e[3] + e[5]) end
  end
  local size = self:GetWidth()
  local k = size * 0.96 / max(x1 - x0, y1 - y0)
  local ox, oy = (size - (x1 - x0) * k) / 2, (size - (y1 - y0) * k) / 2
  for slot, t in pairs(T) do
    local w = want[slot]
    local e = w and V[w[1]]
    if e then
      local c = w[2] or white
      t:SetTexture(ART .. "v\\" .. e[1]); t:SetTexCoord(0, e[6], 0, e[7])
      t:ClearAllPoints(); t:SetSize(e[4] * k, e[5] * k)
      t:SetPoint("TOPLEFT", self, "TOPLEFT", ox + (e[2] - x0) * k, -(oy + (e[3] - y0) * k))
      t:SetVertexColor(c[1], c[2], c[3]); t:SetAlpha(w[3] or 1); t:SetDesaturated(desat); t:Show()
    else
      t:Hide()
    end
  end
end

local function ItemPicture(parent, size)
  local f = CreateFrame("Frame", nil, parent)
  f:SetSize(size, size)
  f.base = f:CreateTexture(nil, "ARTWORK", nil, 0); f.base:SetAllPoints()
  f.a = f:CreateTexture(nil, "ARTWORK", nil, 1); f.a:SetAllPoints()
  f.b = f:CreateTexture(nil, "ARTWORK", nil, 2); f.b:SetAllPoints()
  function f:SetItem(it, desat)
    self.base:Hide(); self.b:Hide()
    if self.model then self.model:Hide() end
    if self.catTex then for _, t in pairs(self.catTex) do t:Hide() end end
    desat = desat and true or false
    -- skins, fur colours and fur patterns: the cartoon cat itself
    if (it.slot == "skin" or it.slot == "fur" or it.slot == "pattern") and not (TCF.USE_3D and it.display3d)
      and TCF.VEC and TCF.VEC["cat:body_t"] then
      self.a:Hide()
      SetCatPicture(self, it, desat)
      return
    end
    local art = it.art
    if TCF.USE_3D and it.slot == "skin" and it.display3d then
      -- cats show as their real 3D model
      if not self.model then
        self.model = CreateFrame("PlayerModel", nil, self); self.model:SetAllPoints()
      end
      self.a:Hide()
      local ok = pcall(self.model.SetDisplayInfo, self.model, it.display3d)
      if ok then
        pcall(self.model.SetFacing, self.model, 0.5)
        pcall(self.model.SetPortraitZoom, self.model, 0.3)
        self.model:SetAlpha(desat and 0.45 or 1)
        self.model:Show()
        return
      end
    end
    -- cartoon cosmetics: fit their tinted layers into the box
    local vb = TCF.VEC and it.art and ("cos:" .. it.art .. ":")
    if vb and (TCF.VEC[vb .. "a"] or TCF.VEC[vb .. "f"]) then
      local x0, y0, x1, y1 = 1e9, 1e9, -1e9, -1e9
      for _, p in ipairs({ "a", "b", "f" }) do
        local e = TCF.VEC[vb .. p]
        if e then x0 = math.min(x0, e[2]); y0 = math.min(y0, e[3]); x1 = math.max(x1, e[2] + e[4]); y1 = math.max(y1, e[3] + e[5]) end
      end
      local size = self:GetWidth()
      local k = size * 0.92 / math.max(x1 - x0, y1 - y0)
      local ox, oy = (size - (x1 - x0) * k) / 2, (size - (y1 - y0) * k) / 2
      local c2 = it.c2 or it.c1
      for p, t in pairs({ a = self.base, b = self.a, f = self.b }) do
        local e = TCF.VEC[vb .. p]
        if e then
          t:SetTexture(TCF.ART_PATH .. "v\\" .. e[1]); t:SetTexCoord(0, e[6], 0, e[7])
          t:ClearAllPoints(); t:SetSize(e[4] * k, e[5] * k); t:SetPoint("TOPLEFT", self, "TOPLEFT", ox + (e[2] - x0) * k, -(oy + (e[3] - y0) * k))
          local c = p == "a" and it.c1 or p == "b" and c2 or { 1, 1, 1 }
          t:SetVertexColor(c[1], c[2], c[3]); t:SetDesaturated(desat); t:Show()
        else t:Hide() end
      end
      self.restore = true
      return
    end
    if self.restore then
      -- back to full-box layers for pixel-style pictures
      self.restore = nil
      for _, t in ipairs({ self.base, self.a, self.b }) do t:ClearAllPoints(); t:SetAllPoints(self) end
    end
    if it.slot == "tap" or it.slot == "pet" then
      self.a:SetTexture(ART .. "v\\t_" .. art); self.a:SetTexCoord(0, 1, 0, 1)
      self.a:SetVertexColor(it.c1[1], it.c1[2], it.c1[3]); self.a:SetDesaturated(desat); self.a:Show()
      return
    end
    if it.slot == "skin" then
      self.base:SetTexture(ART .. "cat_fur", nil, nil, "NEAREST"); CropToBounds(self.base, "cat_fur")
      self.base:SetVertexColor(it.c1[1], it.c1[2], it.c1[3]); self.base:SetDesaturated(desat); self.base:Show()
      local ov = it.overlay or (it.mane and { "skin_mane", it.mane })
      if ov then
        local pb = TCF.PART_B[ov[1]]
        self.a:SetTexture(ART .. ov[1] .. (pb and "_a" or ""), nil, nil, "NEAREST"); CropToBounds(self.a, "cat_fur")
        self.a:SetVertexColor(ov[2][1], ov[2][2], ov[2][3]); self.a:SetDesaturated(desat); self.a:Show()
        if pb and ov[3] then
          self.b:SetTexture(ART .. ov[1] .. "_b", nil, nil, "NEAREST"); CropToBounds(self.b, "cat_fur")
          self.b:SetVertexColor(ov[3][1], ov[3][2], ov[3][3]); self.b:SetDesaturated(desat); self.b:Show()
        end
      else self.a:Hide() end
      return
    end
    if it.slot == "fur" or it.slot == "pattern" then
      self.base:SetTexture(ART .. "cat_fur", nil, nil, "NEAREST")
      CropToBounds(self.base, "cat_fur")
      local c = it.slot == "fur" and it.c1 or { 0.85, 0.85, 0.85 }
      self.base:SetVertexColor(c[1], c[2], c[3]); self.base:Show()
      if it.slot == "fur" then self.a:Hide(); self.base:SetDesaturated(desat); return end
      self.base:SetDesaturated(desat)
      CropToBounds(self.a, "cat_fur"); CropToBounds(self.b, "cat_fur")
    else
      CropToBounds(self.a, art); CropToBounds(self.b, art)
    end
    local pb = TCF.PART_B[art]
    if it.slot == "effect" then
      self.a:SetTexture(ART .. art); self.a:SetTexCoord(0, 1, 0, 1)
    else
      self.a:SetTexture(ART .. art .. (pb and "_a" or ""), nil, nil, "NEAREST")
    end
    self.a:SetVertexColor(it.c1[1], it.c1[2], it.c1[3]); self.a:SetDesaturated(desat); self.a:Show()
    if pb then
      local c2 = it.c2 or it.c1
      self.b:SetTexture(ART .. art .. "_b", nil, nil, "NEAREST")
      self.b:SetVertexColor(c2[1], c2[2], c2[3]); self.b:SetDesaturated(desat); self.b:Show()
    end
  end
  return f
end

local function ItemCell(parent, size)
  local b = CreateFrame("Button", nil, parent, BT)
  b:SetSize(size, size)
  if b.SetBackdrop then b:SetBackdrop(BACKDROP_PANEL) end
  b.pic = ItemPicture(b, size - 8); b.pic:SetPoint("CENTER")
  -- the check, the count and the price/source label sit on a layer above the picture (a child
  -- frame draws over its parent's text, and a faded picture made the label look see-through)
  b.over = CreateFrame("Frame", nil, b)
  b.over:SetAllPoints()
  if b.over.SetFrameLevel and b.pic.GetFrameLevel and b.pic:GetFrameLevel() then b.over:SetFrameLevel(b.pic:GetFrameLevel() + 2) end
  b.check = b.over:CreateTexture(nil, "OVERLAY"); b.check:SetSize(18, 18)
  b.check:SetPoint("TOPRIGHT", 2, 2); b.check:SetTexture("Interface\\Buttons\\UI-CheckBox-Check")
  b.countBg = b.over:CreateTexture(nil, "ARTWORK")
  b.countBg:SetColorTexture(0, 0, 0, 0.7)
  b.countBg:SetPoint("BOTTOMLEFT", 3, 3); b.countBg:SetPoint("BOTTOMRIGHT", -3, 3); b.countBg:SetHeight(13)
  b.countBg:Hide()
  b.count = b.over:CreateFontString(nil, "OVERLAY", "NumberFontNormalSmall")
  b.count:SetJustifyH("RIGHT"); b.count:SetPoint("BOTTOMRIGHT", -4, 4)
  -- show the dark strip only when there is text
  local setText = b.count.SetText
  b.count.SetText = function(fs, t)
    setText(fs, t)
    b.countBg:SetShown(t ~= nil and t ~= "")
  end
  b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
  function b:SetItem(it, owned, equipped)
    self.item = it
    local col = TCF.RARITY[it.rarity].color
    if self.SetBackdrop then
      self:SetBackdropColor(0.05, 0.05, 0.08, owned and 0.95 or 0.6)
      self:SetBackdropBorderColor(col[1], col[2], col[3], owned and 1 or 0.45)
    end
    self.pic:SetItem(it, not owned)
    self.pic:SetAlpha(owned and 1 or 0.35)
    self.check:SetShown(equipped and true or false)
    local n = TCF.db.owned[it.id]
    self.count:SetText((n and n > 1) and ("x" .. n) or "")
    self:Show()
  end
  return b
end

-- shared with the page files (UI_*.lua)
TCF.UI = TCF.UI or {}
TCF.UI.Panel, TCF.UI.Text, TCF.UI.Button, TCF.UI.Tip = Panel, Text, Button, Tip
TCF.UI.QuietTip = QuietTip

-- (1.7.11) Call back a party before it's home (Expeditions, Solo and Party): asks first.
-- name: where they went; xp: what each cat brings home; onAccept: does it
function TCF.UI.ConfirmRecall(name, xp, party, onAccept)
  local text = string.format("Call your cats back from %s?\n\nThey come home now%s, but bring no TapCoins or chests.%s", name,
    xp > 0 and string.format(" with %d XP each for the time they were away", xp) or "",
    party and "\n\nThe rest of the party keeps going." or "")
  if not StaticPopup_Show then onAccept(); return end
  StaticPopupDialogs.TAPCATFOREVER_RECALL = {
    text = "%s", button1 = "Call back", button2 = CANCEL or "Cancel",
    OnAccept = function(_, data) if data and data.go then data.go() end end,
    timeout = 0, whileDead = true, hideOnEscape = true, preferredIndex = 3,
  }
  StaticPopup_Show("TAPCATFOREVER_RECALL", text, nil, { go = onAccept })
end

TCF.UI.ItemCell, TCF.UI.ItemPicture, TCF.UI.coinStr = ItemCell, ItemPicture, coinStr
TCF.UI.BACKDROP_PANEL, TCF.UI.BACKDROP_DIALOG, TCF.UI.BT = BACKDROP_PANEL, BACKDROP_DIALOG, BT
-- (the window's look may swap BACKDROP_PANEL / BACKDROP_DIALOG for its own, Skin.lua; these stay the classic ones)
TCF.UI.CLASSIC_BACKDROP_PANEL, TCF.UI.CLASSIC_BACKDROP_DIALOG = BACKDROP_PANEL, BACKDROP_DIALOG
-- (a selection ring in the look's style; the classic look keeps CheckButtonHilight)
function TCF.UI.SkinSel(t) local S = TCF:Skin(); if S.SelTex and t then S.SelTex(t) end; return t end
TCF.UI.Builders = TCF.UI.Builders or {}

-- Buying a shop skin, from the Shop (where = "shop") or the Appearance tab: asks first, at today's
-- price (the Skin of the Day costs less, TCF:SkinPrice)
function TCF.UI.ConfirmBuySkin(it, where)
  if not it or not it.skinPrice or TCF.db.owned[it.id] then return end
  local price = TCF:SkinPrice(it)
  if TCF.db.coins < price then TCF:Print("You need " .. TCF.Commas(price) .. " TapCoins for " .. it.name .. ".", true) return end
  if StaticPopup_Show then
    StaticPopupDialogs.TAPCATFOREVER_BUY_SKIN = StaticPopupDialogs.TAPCATFOREVER_BUY_SKIN or {
      text = "Buy the %s skin for %s TapCoins?", button1 = YES or "Yes", button2 = NO or "No",
      OnAccept = function(_, data)
        if type(data) ~= "table" then return end
        local it = TCF.ITEMS[data.id]
        -- the price or the cat changed while the question was open (midnight, switching class): ask again
        if not it or TCF:SkinPrice(it) ~= data.price or TCF.db.class ~= data.class then
          if it then TCF.UI.ConfirmBuySkin(it, data.where) end
          return
        end
        TCF:BuySkin(data.id, data.where)
      end,
      timeout = 0, whileDead = true, hideOnEscape = true,
    }
    local dlg = StaticPopup_Show("TAPCATFOREVER_BUY_SKIN", it.name, TCF.Commas(price))
    if dlg then dlg.data = { id = it.id, where = where, price = price, class = TCF.db.class } end
  else
    TCF:BuySkin(it.id, where)
  end
end

-- A square button showing a real gear item (WoW icon, quality border)
function TCF.UI.GearButton(parent, size)
  local b = CreateFrame("Button", nil, parent, BT)
  b:SetSize(size, size)
  if b.SetBackdrop then b:SetBackdrop(BACKDROP_PANEL) end
  b.icon = b:CreateTexture(nil, "ARTWORK"); b.icon:SetPoint("TOPLEFT", 4, -4); b.icon:SetPoint("BOTTOMRIGHT", -4, 4)
  b.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  b.count = Text(b, "NumberFontNormalSmall", nil, "RIGHT"); b.count:SetPoint("BOTTOMRIGHT", -3, 3)
  b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
  local S = TCF:Skin(); if S.SlotStyle then S.SlotStyle(b) end
  function b:SetGear(it, emptyIcon)
    self.item = it
    if it then
      self.icon:SetTexture(TCF.Icon(it.icon)); self.icon:SetDesaturated(false); self.icon:SetAlpha(1)
      local col = TCF.RARITY[it.q].color
      if self.SetBackdropBorderColor then self:SetBackdropBorderColor(col[1], col[2], col[3], 1); self:SetBackdropColor(0.05, 0.05, 0.08, 0.95) end
    else
      self.icon:SetTexture(TCF.Icon(emptyIcon or "INV_Misc_QuestionMark")); self.icon:SetDesaturated(true); self.icon:SetAlpha(0.35)
      if self.SetBackdropBorderColor then self:SetBackdropBorderColor(0.35, 0.32, 0.42, 1); self:SetBackdropColor(0.05, 0.05, 0.08, 0.8) end
    end
  end
  return b
end

-- Full tooltip for a real gear item
local STAT_LINES = {
  { "str", "+%d Strength" }, { "agi", "+%d Agility" }, { "sta", "+%d Stamina" }, { "int", "+%d Intellect" }, { "spi", "+%d Spirit" },
}
local EQUIP_LINES = {
  { "ap", "Equip: +%d Attack Power." }, { "rap", "Equip: +%d Ranged Attack Power." }, { "sp", "Equip: Increases spell power by %d." },
  { "heal", "Equip: Increases healing by up to %d." }, { "critr", "Equip: Improves critical strike rating by %d." },
  { "crit", "Equip: Improves your chance to get a critical strike by %d%%." }, { "hitr", "Equip: Improves hit rating by %d." },
  { "hit", "Equip: Improves your chance to hit by %d%%." }, { "def", "Equip: Increases defense rating by %d." },
  { "dodger", "Equip: Increases your dodge rating by %d." }, { "mp5", "Equip: Restores %d mana per 5 sec." },
}
function TCF:GearTooltip(tt, it, class)
  class = class or self.db.class
  local st = TCF.GearStats(it)
  local col = TCF.RARITY[it.q].color
  tt:AddLine(it.name, col[1], col[2], col[3])
  tt:AddLine("Item Level " .. it.ilvl, 1, 0.82, 0)
  tt:AddDoubleLine(TCF.ITEM_SLOT_NAMES[it.slot] or "", TCF.ITEM_TYPE_NAMES[it.sub] or "", 1, 1, 1, 1, 1, 1)
  if st.min then
    tt:AddDoubleLine(string.format("%d - %d Damage", st.min, st.max), st.spd and string.format("Speed %.2f", st.spd) or "", 1, 1, 1, 1, 1, 1)
    if st.dps then tt:AddLine(string.format("(%.1f damage per second)", st.dps), 1, 1, 1) end
  end
  if st.arm then tt:AddLine(st.arm .. " Armor", 1, 1, 1) end
  if st.blk then tt:AddLine(st.blk .. " Block", 1, 1, 1) end
  for _, l in ipairs(STAT_LINES) do if st[l[1]] then tt:AddLine(string.format(l[2], st[l[1]]), 1, 1, 1) end end
  if it.cls then tt:AddLine("Classes: " .. it.cls:gsub(",", ", "):lower():gsub("(%a)(%a*)", function(a, b) return a:upper() .. b end), 1, 1, 1) end
  if it.req > 0 then
    local ok = self:CD(class).level >= it.req
    if not ok and self.IsStarterWeapon and self:IsStarterWeapon(it, class) then
      tt:AddLine("Starter weapon: your cat can wear it at any level", 1, 1, 1)   -- Gear.lua TCF:CanEquipGear
    else
      tt:AddLine("Requires class level " .. it.req, ok and 1 or 1, ok and 1 or 0.2, ok and 1 or 0.2)
    end
  end
  for _, l in ipairs(EQUIP_LINES) do if st[l[1]] then tt:AddLine(string.format(l[2], st[l[1]]), 0.12, 1, 0) end end
  if it.crafted then
    -- "Crafted by Blacksmithing (skill 125)"; its Sell gives Trade Gold, not TapCoins
    local p = TCF.PROF_BY_KEY and TCF.PROF_BY_KEY[it.crafted]
    local skill = it.craftSkill
    tt:AddLine(string.format("Crafted by %s%s", p and p.name or "a profession", (skill and skill > 0) and (" (skill " .. skill .. ")") or ""), 0.6, 0.8, 1, true)
  elseif it.tier > 0 then
    local t = TCF.TIERS[it.tier]
    local src = it.boss > 0 and t.bosses[it.boss][1] or "enemies"
    tt:AddLine(string.format("Adventure: drops from %s (%s)%s", src, t.name, it.dc > 0 and string.format(" - %.1f%%", it.dc / 10) or ""), 0.6, 0.8, 1, true)
    -- (1.9.0) a zone that isn't out yet: nothing drops it for now
    if t.advHidden and TCF.HiddenTierNote then tt:AddLine(TCF.HiddenTierNote(t) .. ".", 0.7, 0.7, 0.7, true) end
  elseif it.q == 5 then
    -- (1.7.7) Legendaries come only from the Heroic Cache and Raider's Hoard at level 60 (not a world drop)
    tt:AddLine("Legendary: only in a Heroic Cache or Raider's Hoard opened at level 60", 0.6, 0.8, 1, true)
  else
    tt:AddLine("World drop", 0.6, 0.8, 1)
  end
  if it.flavor then tt:AddLine("\"" .. it.flavor .. "\"", 1, 0.82, 0, true) end
  if not self:GearUsable(it, class) then tt:AddLine("Your " .. TCF.CLASS_BY_KEY[class].name .. " can't use this.", 1, 0.2, 0.2)
  elseif not self:GearSuits(it, class) then tt:AddLine("Not ideal for a " .. TCF.CLASS_BY_KEY[class].name .. " (wrong stats or weapon type).", 1, 0.6, 0.2, true) end
  local have = TCF:Bag()[it.id]
  if have then tt:AddLine("In your collection" .. (have > 1 and (" (x" .. have .. ")") or ""), 0.3, 1, 0.3) end
end

---------------------------------------------------------------- HUD (the cat on screen)
local CAT_SIZE = 120
-- space between the cat and its level, XP bar and counters, above or below it (db.ui.textGap)
TCF.TEXT_GAP_DEFAULT, TCF.TEXT_GAP_MIN, TCF.TEXT_GAP_MAX = 4, -10, 40
function TCF.HudTextGap()
  local g = TCF.db and TCF.db.ui and tonumber(TCF.db.ui.textGap)
  if not g then return TCF.TEXT_GAP_DEFAULT end
  return max(TCF.TEXT_GAP_MIN, min(TCF.TEXT_GAP_MAX, floor(g + 0.5)))
end

function TCF:CreateHUD()
  local ui = self.db.ui
  local f = CreateFrame("Frame", "TapCatForeverFrame", UIParent)
  f:SetSize(CAT_SIZE, CAT_SIZE + 40)
  f:SetFrameStrata("MEDIUM")
  f:SetMovable(true); f:SetClampedToScreen(true)
  f:RegisterForDrag("LeftButton")
  self.hud = f

  local cat = TCF.CreateCat(f, CAT_SIZE)
  cat.frame:SetPoint("TOP", f, "TOP", 0, 0)
  self.cat = cat

  -- info block
  local info = CreateFrame("Frame", nil, f)
  info:SetSize(CAT_SIZE + 40, 40); info:SetPoint("TOP", cat.frame, "BOTTOM", 0, -4)
  f.info = info
  f.level = Text(info, "GameFontNormalSmall"); f.level:SetPoint("TOP", 0, 0)
  local xp = CreateFrame("StatusBar", nil, info, BT)
  xp:SetSize(CAT_SIZE - 20, 6); xp:SetPoint("TOP", f.level, "BOTTOM", 0, -2)
  xp:SetStatusBarTexture("Interface\\TargetingFrame\\UI-StatusBar")
  xp:SetStatusBarColor(0.58, 0.0, 0.55)
  local xbg = xp:CreateTexture(nil, "BACKGROUND"); xbg:SetAllPoints(); xbg:SetColorTexture(0, 0, 0, 0.55)
  f.xp = xp
  -- (1.6.6) Happy Purrs: a tiny heart right of the XP bar while the cat purrs, nothing otherwise
  f.purr = info:CreateTexture(nil, "OVERLAY"); f.purr:SetSize(9, 9); f.purr:SetPoint("LEFT", xp, "RIGHT", 3, 0)
  f.purr:SetTexture(ART .. "ui_heart"); f.purr:SetVertexColor(1, 0.55, 0.75); f.purr:Hide()
  function f:RefreshPurr()
    self.purr:SetShown(TCF:PurrActive() and self.xp:IsShown() and true or false)
  end
  f.stats = Text(info, "GameFontHighlightSmall"); f.stats:SetPoint("TOP", xp, "BOTTOM", 0, -2)

  -- unopened-chest badge (click to open the Treasure Bag)
  local badge = CreateFrame("Button", nil, f)
  badge:SetSize(26, 26); badge:SetPoint("BOTTOMRIGHT", cat.frame, "BOTTOMRIGHT", 6, 4)
  local bi = badge:CreateTexture(nil, "ARTWORK"); bi:SetAllPoints(); bi:SetTexture(TCF.Icon("INV_Box_02"))
  badge.count = Text(badge, "NumberFontNormal", nil, "RIGHT"); badge.count:SetPoint("BOTTOMRIGHT", 3, -3)
  badge:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
  badge:SetScript("OnClick", function() TCF:ToggleBag() end)
  Tip(badge, function(tt)
    tt:AddLine("Unopened chests", 1, 0.82, 0)
    tt:AddLine("Click to open your Treasure Bag.", 1, 1, 1)
  end)
  f.badge = badge

  -- input
  f:SetScript("OnDragStart", function(s)
    if not ui.locked then s.dragging = true; s:StartMoving() end
  end)
  f:SetScript("OnDragStop", function(s)
    s:StopMovingOrSizing()
    local p, _, rp, x, y = s:GetPoint()
    ui.point = { p, rp, x, y }
    s.justDragged = true
    s.dragging = false
  end)
  f:SetScript("OnMouseUp", function(s, button)
    if s.justDragged then s.justDragged = false; return end
    if button == "RightButton" then
      TCF:ToggleWindow()
    elseif button == "LeftButton" then
      TCF.db.stats.pets = TCF.db.stats.pets + 1
      TCF:MarkDirty()
      cat:Pet()
      if TCF.PurrPet then TCF:PurrPet() end   -- Happy Purrs (Purr.lua)
    end
  end)
  f:SetScript("OnMouseWheel", function(s, delta)
    if IsControlKeyDown() then
      ui.scale = max(0.3, min(3, ui.scale + delta * 0.05)); s:ApplySettings()
    elseif IsShiftKeyDown() then
      ui.alpha = max(0.1, min(1, ui.alpha + delta * 0.05)); s:ApplySettings()
    end
    if TCF.window and TCF.window:IsShown() then TCF.window:RefreshSettings() end
  end)
  Tip(f, function(tt)
    tt:AddLine("TapCatForever", 1, 0.72, 0.3)
    local cl = TCF.CLASS_BY_KEY[TCF.db.class]
    tt:AddLine(string.format("Level %d %s %s", TCF:CD().level, cl.name, TCF:GetTitle()), 1, 1, 1)
    if TCF.PurrTooltip then TCF:PurrTooltip(tt) end
    local friends = TCF.PartyCount and TCF:PartyCount() or 0
    if friends > 0 then
      tt:AddLine(string.format("Party bonus: your taps count +%d%%", floor((TCF:PartyTapMult() - 1) * 100 + 0.5)), 0.4, 1, 0.4)
      tt:AddLine(string.format(friends == 1 and "%d party member has TapCatForever" or "%d party members have TapCatForever", friends), 0.8, 0.8, 0.8)
    end
    -- (Referrals.lua) the Cat family: more XP together, and the bonus on your own TapCoins
    if TCF.RefXPMult and TCF:RefXPMult() > 1 then
      tt:AddLine(string.format("Cat family: +%d%% cat XP while you play together", floor(TCF.REF.XP_BONUS * 100 + 0.5)), 1, 0.72, 0.3)
    end
    if TCF.RefCounts then
      local c = TCF:RefCounts()
      if c.bonus > 0 then
        tt:AddLine(string.format("Cat family bonus: +%s TapCoins from tapping", TCF.RefPct and TCF.RefPct(c.bonus) or (floor(c.bonus * 1000 + 0.5) / 10 .. "%")), 1, 0.72, 0.3)
        tt:AddLine(string.format("%d invites, %s of theirs, %s after that", c.d1, TCF.Commas(c.d2), TCF.Commas(c.d3)), 0.8, 0.8, 0.8)
      end
    end
    tt:AddLine(" ")
    tt:AddLine("Left-click: pet the cat", 0.8, 0.8, 0.8)
    tt:AddLine("Right-click: wardrobe, shop & settings", 0.8, 0.8, 0.8)
    if not ui.locked then tt:AddLine("Drag: move", 0.8, 0.8, 0.8) end
    tt:AddLine("Ctrl+wheel: size   Shift+wheel: opacity", 0.8, 0.8, 0.8)
  end)

  -- A wheel-enabled frame swallows every scroll, so the wheel is only taken while Ctrl or
  -- Shift is held; plain scrolls over the cat still reach the camera zoom.
  function f:UpdateWheel()
    local want = self.interactive and (IsControlKeyDown() or IsShiftKeyDown()) and true or false
    if want ~= self.wheelOn and self.EnableMouseWheel then self.wheelOn = want; self:EnableMouseWheel(want) end
  end
  if pcall(f.RegisterEvent, f, "MODIFIER_STATE_CHANGED") then
    f:SetScript("OnEvent", function(s) s:UpdateWheel() end)
  else
    -- no modifier event in this client: check the keys only while the mouse is over the cat
    f:HookScript("OnEnter", function(s) s:SetScript("OnUpdate", s.UpdateWheel) end)
    f:HookScript("OnLeave", function(s) s:SetScript("OnUpdate", nil); s:UpdateWheel() end)
  end

  function f:ResetPosition()
    ui.point = { "BOTTOM", "BOTTOM", 0, 160 }
    self:ApplySettings()
  end

  function f:ApplySettings()
    self:SetScale(ui.scale)
    self:SetAlpha(ui.alpha)
    -- text keeps its own size no matter how small the cat is
    self.info:SetScale((ui.textScale or 1) / ui.scale)
    -- text block below the cat or above it (default). The cat moves to the other end of the
    -- frame so the frame always covers cat + text: no empty click-eating strip, and the
    -- screen clamp keeps the text on screen too. With no text shown the frame shrinks to the cat.
    local showInfo = not ui.catOnly
    -- the space between the cat and its text (Settings: Text distance; 4 before 1.5.3). The
    -- frame grows or shrinks with it, so it still covers the cat and the text.
    local gap = TCF.HudTextGap()
    -- (1.9.1) the text keeps clear of what the cat wears: a tall hat, flames over a crown or a staff
    -- held up reach above the cat's square, a long cape below it (Cat:Overflow). The frame grows by as
    -- much, so it still covers cat and text, and the cat's feet stay put (below).
    local text = showInfo and (ui.showLevel or ui.showXP or ui.showTaps or ui.showCoins)
    local oT, _, _, oB = cat:Overflow(false, true)
    local head = text and math.ceil(ui.textAbove and oT or oB) or 0   -- in the cat's frame's units
    self.headroom = head
    local height = text and CAT_SIZE + 36 + gap + head or CAT_SIZE
    self:SetHeight(height)
    -- the text has its own scale (above), and its offset is in its own units: the reach, measured at the
    -- cat's size, is turned into text units, so it clears the hat at any cat or text size
    local tk = (ui.textScale or 1) / ui.scale
    local lift = gap + math.ceil(head / tk)
    self.info:ClearAllPoints(); cat.frame:ClearAllPoints()
    if ui.textAbove then
      cat.frame:SetPoint("BOTTOM", self, "BOTTOM", 0, 0)
      self.info:SetPoint("BOTTOM", cat.frame, "TOP", 0, lift)
    else
      cat.frame:SetPoint("TOP", self, "TOP", 0, 0)
      self.info:SetPoint("TOP", cat.frame, "BOTTOM", 0, -lift)
    end
    cat:SetRoom("HUD", { top = text and ui.textAbove and lift * tk or nil, bottom = text and not ui.textAbove and lift * tk or nil })
    -- keep the cat's feet where they were when the frame's layout changes (text above/below,
    -- text hidden, text distance, or the first load after 1.3.3, when the frame was 160 tall
    -- with the cat on top)
    local p = ui.point
    local function catBottom(h, above)
      local a = p[1]
      local frameBottom = a:find("BOTTOM") and 0 or a:find("TOP") and -h or -h / 2
      return frameBottom + (above and 0 or h - CAT_SIZE)
    end
    local was = ui.hudLayout or { CAT_SIZE + 40, false }
    local now = { height, ui.textAbove and true or false }
    if was[1] ~= now[1] or was[2] ~= now[2] then
      p[4] = p[4] + catBottom(was[1], was[2]) - catBottom(now[1], now[2])
      ui.hudLayout = now
    end
    self:ClearAllPoints()
    self:SetPoint(p[1], UIParent, p[2], p[3], p[4])
    self:SetShown(ui.shown)
    local interactive = not (ui.locked and ui.clickThrough)
    self.interactive = interactive
    self:EnableMouse(interactive)
    self:UpdateWheel()
    self.level:SetShown(showInfo and ui.showLevel)
    self.xp:SetShown(showInfo and ui.showXP)
    self.stats:SetShown(showInfo and (ui.showTaps or ui.showCoins))
    self:Refresh()
    -- the party cats beside it keep clear of its cape too (Party.lua)
    if TCF.PartyRowPlace then TCF.PartyRowPlace() end
  end
  -- a new look can need more (or less) room for the text
  cat.onLook = function(c)
    local ui2 = TCF.db.ui
    local oT, _, _, oB = c:Overflow(false, true)
    local text = not ui2.catOnly and (ui2.showLevel or ui2.showXP or ui2.showTaps or ui2.showCoins)
    local head = text and math.ceil(ui2.textAbove and oT or oB) or 0
    if head ~= f.headroom then f:ApplySettings() elseif TCF.PartyRowPlace then TCF.PartyRowPlace() end
  end

  function f:Refresh()
    local db = TCF.db
    local cd = TCF:CD()
    local cl = TCF.CLASS_BY_KEY[db.class]
    self.level:SetText(string.format("Lv %d%s |cff%02x%02x%02x%s|r", cd.level, cd.level >= TCF.MAX_LEVEL and " (max)" or "",
      cl.color[1] * 255, cl.color[2] * 255, cl.color[3] * 255, cl.name))
    self.xp:SetMinMaxValues(0, TCF.XPForLevel(cd.level))
    self.xp:SetValue(cd.xp)
    self:RefreshPurr()
    local parts = {}
    if ui.showTaps then parts[#parts + 1] = TCF.Commas(db.taps) .. " taps" end
    if ui.showCoins then parts[#parts + 1] = coinStr(TCF:ShownCoins(), 11) end
    self.stats:SetText(table.concat(parts, "   "))
    local n = TCF:ChestCount()
    self.badge:Hide()  -- chests are opened from the window's Treasure Bag button
    self.badge.count:SetText(n)
  end

  f:ApplySettings()
end

---------------------------------------------------------------- main window
function TCF:ToggleWindow()
  if not self.window then self:CreateWindow() end
  if self.window:IsShown() then self.window:Hide() else self.window:Show() end
end

function TCF:CreateWindow()
  local W, H = 920, 620
  local S = TCF:SetSkinFromDB()   -- the window's look (Skin.lua), read once as the window is built
  local win = CreateFrame("Frame", "TapCatForeverWindow", UIParent, BT)
  win:SetSize(W, H); win:SetPoint("CENTER")
  win:SetFrameStrata("HIGH"); win:SetToplevel(true)
  win:SetMovable(true); win:EnableMouse(true); win:SetClampedToScreen(true)
  win:RegisterForDrag("LeftButton")
  win:SetScript("OnDragStart", win.StartMoving)
  win:SetScript("OnDragStop", function(s)
    s:StopMovingOrSizing()
    if TCF.PlaceCompendium then TCF:PlaceCompendium("window") end   -- (1.9.2) the Compendium stays off the cat
  end)
  if win.SetBackdrop then win:SetBackdrop(BACKDROP_DIALOG) end
  win:Hide()
  tinsert(UISpecialFrames, "TapCatForeverWindow")
  self.window = win

  local title = Text(win, "GameFontNormalLarge", "|cffffb84dTapCat|r|cffffffffForever|r")
  title:SetPoint("TOPLEFT", 22, -18)
  local ver = Text(win, "GameFontDisableSmall", "v" .. TCF.version); ver:SetPoint("LEFT", title, "RIGHT", 8, -1)
  local close = CreateFrame("Button", nil, win, "UIPanelCloseButton"); close:SetPoint("TOPRIGHT", -6, -6)
  local coins = Text(win, "GameFontHighlightLarge"); coins:SetPoint("TOPRIGHT", -44, -18)
  local bagBtn = CreateFrame("Button", nil, win)
  bagBtn:SetSize(30, 30); bagBtn:SetPoint("RIGHT", coins, "LEFT", -18, 0)
  local bagIcon = bagBtn:CreateTexture(nil, "ARTWORK"); bagIcon:SetAllPoints(); bagIcon:SetTexture(TCF.Icon("INV_Misc_Bag_10"))
  bagBtn:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
  -- (1.9.1) a glow while a chest earned since the bag was last opened waits (db.chestGlow, Core.lua)
  local bagGlow = bagBtn:CreateTexture(nil, "BACKGROUND"); bagGlow:SetPoint("CENTER"); bagGlow:SetSize(46, 46)
  bagGlow:SetTexture(ART .. "win\\tab_glow"); bagGlow:SetBlendMode("ADD"); bagGlow:Hide()
  bagBtn.glow = bagGlow
  local bagCount = Text(bagBtn, "NumberFontNormal", nil, "RIGHT"); bagCount:SetPoint("BOTTOMRIGHT", 2, -2)
  local bagLabel = Text(win, "GameFontNormalSmall", "Treasure Bag"); bagLabel:SetPoint("RIGHT", bagBtn, "LEFT", -4, 0)
  bagBtn:SetScript("OnClick", function() TCF:ToggleBag(); TCF:PlaySound("click") end)
  Tip(bagBtn, function(tt)
    tt:AddLine("Treasure Bag", 1, 0.82, 0)
    tt:AddLine("Unopened chests from quests, dungeons, raids, expeditions and level-ups.", 1, 1, 1, true)
  end)

  -- the Compendium (Compendium.lua): every item in the game and how to get it
  local compBtn = Button(win, "Compendium", 120, 22, function() TCF:ToggleCompendium(); TCF:PlaySound("click") end)
  compBtn:SetPoint("TOP", 0, -15)  -- between the title (ends near x 200) and the Treasure Bag label (starts near x 610)
  Tip(compBtn, function(tt)
    tt:AddLine("Compendium", 1, 0.82, 0)
    tt:AddLine("Every skin, cosmetic, effect and piece of gear, what you have, and how to get the rest.", 1, 1, 1, true)
  end)

  local tabs, pages = {}, {}
  local TAB_GEAR, TAB_ADVENTURE, TAB_ABILITIES, TAB_EXPEDITIONS, TAB_PROFESSIONS, TAB_WARDROBE = 1, 2, 3, 4, 5, 6
  local TAB_QUESTS, TAB_SHOP, TAB_ACH, TAB_LEADERBOARD, TAB_CASINO, TAB_SETTINGS = 7, 8, 9, 10, 11, 12
  local tabNames = { "Gear", "Adventure", "Abilities", "Expeditions", "Professions", "Appearance",
                     "Quests", "Shop", "Achievements", "Leaderboard", "Casino", "Settings" }
  local builderKeys = { [TAB_GEAR] = "gear", [TAB_ADVENTURE] = "adventure", [TAB_ABILITIES] = "abilities",
                        [TAB_EXPEDITIONS] = "expeditions", [TAB_PROFESSIONS] = "professions",
                        [TAB_LEADERBOARD] = "leaderboard", [TAB_CASINO] = "casino", [TAB_SHOP] = "shop" }
  local pageRefresh = {}
  win.TAB_GEAR, win.TAB_LEADERBOARD, win.TAB_CASINO, win.TAB_SETTINGS = TAB_GEAR, TAB_LEADERBOARD, TAB_CASINO, TAB_SETTINGS
  win.TAB_ACH, win.TAB_PROFESSIONS, win.TAB_QUESTS = TAB_ACH, TAB_PROFESSIONS, TAB_QUESTS
  win.TAB_ADVENTURE, win.TAB_ABILITIES, win.TAB_EXPEDITIONS = TAB_ADVENTURE, TAB_ABILITIES, TAB_EXPEDITIONS
  win.tabNames = tabNames
  -- (1.9.2) Abilities and Expeditions are views inside the Adventure tab, not tabs of their own: the
  -- Adventure tab holds three views (the fight, Abilities and Expeditions), picked by a switch row at the
  -- top of its page. SelectTab(TAB_ABILITIES) or SelectTab(TAB_EXPEDITIONS) opens the Adventure tab on
  -- that view (win.tab is TAB_ADVENTURE, win.subTab the view's number; win:PageIndex() the page shown).
  -- The tab numbers stay as they were and their "tab buttons" are the switch row's buttons, so nothing
  -- that opened the old tabs by number or name needs to change.
  local FOLDED = { [TAB_ABILITIES] = TAB_ADVENTURE, [TAB_EXPEDITIONS] = TAB_ADVENTURE }
  win.foldedTabs = FOLDED
  -- the switch row's views, in order, and their labels (the fight is the Adventure tab's own page)
  local VIEWS = { TAB_ADVENTURE, TAB_ABILITIES, TAB_EXPEDITIONS }
  local VIEW_NAMES = { [TAB_ADVENTURE] = "Fight", [TAB_ABILITIES] = "Abilities", [TAB_EXPEDITIONS] = "Expeditions" }
  win.adventureViews, win.viewNames = VIEWS, VIEW_NAMES
  -- 1.6.0: where each text tab sits in the two rows (the tab numbers stay as they were): the Casino
  -- takes Achievements' place, Achievements is a round icon by the title. (1.9.2) Eight tabs in two even
  -- rows of four, each row as wide as the page: what your cat does on top, the rest below.
  local TAB_ORDER = { TAB_GEAR, TAB_ADVENTURE, TAB_PROFESSIONS, TAB_WARDROBE,
                      TAB_QUESTS, TAB_SHOP, TAB_CASINO, TAB_LEADERBOARD }
  local TAB_ROWS = { 4, 4 }
  local TAB_SLOT = {}
  for k, i in ipairs(TAB_ORDER) do TAB_SLOT[i] = k end
  win.tabOrder, win.tabRows = TAB_ORDER, TAB_ROWS
  local SelectTab -- defined below
  function win:SelectTab(i) SelectTab(i) end

  ------------------------------------------------ left column: gear paperdoll, class, stats
  local left = Panel(win, 316, H - 66); left:SetPoint("TOPLEFT", 16, -46)
  local stage = Panel(left, 212, 252, 0.95); stage:SetPoint("TOP", 0, -10)
  local stageBg = stage:CreateTexture(nil, "BACKGROUND", nil, 1); stageBg:SetPoint("TOPLEFT", 4, -4); stageBg:SetPoint("BOTTOMRIGHT", -4, 4)
  stageBg:SetColorTexture(0.12, 0.10, 0.18, 1)
  -- the profile cat sits still (it only blinks); it taps on the Adventure tab
  local preview = TCF.CreateCat(stage, 200, { preview = true })
  preview.viewFrame = left   -- (1.9.1) the character column it is laid out in (Cat:SetRoom)
  preview.frame:SetPoint("CENTER", 0, -2)
  win.preview = preview
  -- (1.9.1) a look that reaches past the cat's square (a wide cape, a tall helm) is drawn smaller, so it
  -- stays off the paperdoll buttons beside and under the stage (6 px out from it) and inside the column's
  -- 12 px border above it (the stage's top is 10 px under the column's); soft glows may spread behind the
  -- buttons. The cat's square is 28 px under the stage's top and 24 px over its bottom.
  -- While the "Psst" note shows over the picture (the first time the window opens, win.purrHint), the cat
  -- makes room for it too: only a look whose top would reach the note (a staff held up, a tall hat) moves,
  -- just enough that its top stays 3 px under the note's last line (the note is 12 px under the stage's top,
  -- its last line about 10 px inside the cat's square). It first moves down into the free space at the
  -- stage's foot (its feet stay 4 px inside the stage), and only what that can't clear is drawn smaller. A bare
  -- cat stays as it is. As the note fades (seconds 5 to 7) the room grows back, so the cat eases back.
  preview.onLook = function(c)
    local top, down = 28 + 10 - 12, 0
    local hint = win.purrHint
    if hint and hint:IsShown() then
      local h = tonumber(hint.GetStringHeight and hint:GetStringHeight()) or 0
      if h <= 0 then h = 26 end   -- (two lines of GameFontHighlightSmall)
      local under = 28 - 12 - h - 3
      local fade = min(1, max(0, ((hint.t or 0) - 5) / 2))
      top = min(top, under + (top - under) * fade)
      -- (the reach at the full 200 px, whatever size the cat has now)
      local k = 200 / max(1, tonumber(c.size) or 200)
      local rT, _, _, rB = c:Reach(false, true)
      down = floor(max(0, min(rT * k - top, 24 - 4 - max(0, rB * k))))
    end
    c.noteDown = down
    c.frame:ClearAllPoints(); c.frame:SetPoint("CENTER", 0, -2 - down)
    c:FitIn("Window", 200, { top = top + down, left = 12, right = 12, bottom = 24 + 6 - down }, "CENTER", false)
  end
  -- (1.6.3) shift-clicked items stay on the cat: this takes them all off again
  local clearPv = Button(stage, "Clear preview", 104, 20, function() TCF.UI.ClearPreview(win) end)
  clearPv:SetPoint("BOTTOM", stage, "BOTTOM", 0, 6)
  if clearPv.SetFrameLevel and stage.GetFrameLevel then clearPv:SetFrameLevel((stage:GetFrameLevel() or 1) + 20) end
  Tip(clearPv, function(tt)
    tt:AddLine("Clear preview", 1, 0.82, 0)
    tt:AddLine("Takes off everything you shift-clicked onto your cat. Nothing was equipped or bought.", 1, 1, 1, true)
  end)
  clearPv:Hide()
  win.previewClear = clearPv
  function win:UpdatePreviewClear()
    local n = self.pinOrder and #self.pinOrder or 0
    clearPv:SetShown(n > 0)
    if self.tryOnClear then
      self.tryOnClear:SetShown(n > 0)
      if self.tryOnStage and self.tryOnStage.label then self.tryOnStage.label:SetShown(n == 0) end
    end
  end

  local DOLL_LEFT = { "HEAD", "NECK", "SHOULDER", "BACK", "CHEST", "WRIST", "WAIST" }
  local DOLL_RIGHT = { "HANDS", "LEGS", "FEET", "FINGER1", "FINGER2", "TRINKET1", "TRINKET2" }
  local DOLL_BOTTOM = { "MAINHAND", "OFFHAND", "RANGED" }
  local dollBtns = {}
  win.gearSlot = nil
  local function DollButton(key)
    local s = TCF.GEAR_SLOT_BY_KEY[key]
    local b = TCF.UI.GearButton(left, 34)
    b.key = key
    b.sel = b:CreateTexture(nil, "OVERLAY", nil, 2); b.sel:SetPoint("TOPLEFT", -4, 4); b.sel:SetPoint("BOTTOMRIGHT", 4, -4)
    b.sel:SetTexture("Interface\\Buttons\\CheckButtonHilight"); b.sel:SetBlendMode("ADD"); TCF.UI.SkinSel(b.sel)
    b:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    b:SetScript("OnClick", function(_, button)
      if TCF.ForgeSlotClick and TCF:ForgeSlotClick(key, button) then return end   -- (1.7.17) Ctrl-click: enchant (UI_Enchanting.lua)
      if button == "RightButton" then TCF:UnequipGear(key)
      else win.gearSlot = key; win.gearPage = 1; SelectTab(TAB_GEAR) end
      TCF:PlaySound("click")
    end)
    b:SetScript("OnEnter", function(self)
      GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
      if self.item then TCF:GearTooltip(GameTooltip, self.item) else GameTooltip:AddLine(s.name, 1, 0.82, 0); GameTooltip:AddLine("Empty", 0.6, 0.6, 0.6) end
      GameTooltip:AddLine(" ")
      GameTooltip:AddLine("Left-click: choose gear for this slot", 0, 1, 0)
      GameTooltip:AddLine("Right-click: take it off", 0, 1, 0)
      if TCF.ForgeSlotTooltip then TCF:ForgeSlotTooltip(GameTooltip, key) end   -- (1.7.17) the slot's enchant
      GameTooltip:Show()
    end)
    b:SetScript("OnLeave", function() GameTooltip:Hide() end)
    function b:Update()
      local id = TCF:GearEquipped()[key]
      self:SetGear(id and TCF.GEAR[id], s.icon)
      self.sel:SetShown(win.tab == TAB_GEAR and win.gearSlot == key)
    end
    dollBtns[#dollBtns + 1] = b
    return b
  end
  for i, k in ipairs(DOLL_LEFT) do DollButton(k):SetPoint("TOPRIGHT", stage, "TOPLEFT", -6, -(i - 1) * 36) end
  for i, k in ipairs(DOLL_RIGHT) do DollButton(k):SetPoint("TOPLEFT", stage, "TOPRIGHT", 6, -(i - 1) * 36) end
  for i, k in ipairs(DOLL_BOTTOM) do DollButton(k):SetPoint("TOP", stage, "BOTTOM", (i - 2) * 40, -6) end
  -- (1.9.1) the buttons draw over the stage's cat, so an aura's glow spreads behind them, not over them
  for _, b in ipairs(dollBtns) do
    if b.SetFrameLevel and stage.GetFrameLevel then pcall(b.SetFrameLevel, b, (stage:GetFrameLevel() or 1) + 10) end
  end

  -- (1.7.4) the companion slot (Companions.lua): right of the ranged slot; the chosen companion's
  -- real model sits in the corner of the cat's picture
  local compSlot = TCF.UI.GearButton(left, 34)
  compSlot:SetPoint("TOP", stage, "BOTTOM", 2 * 40 + 6, -6)
  compSlot.ring = compSlot:CreateTexture(nil, "BACKGROUND", nil, -1)
  compSlot.ring:SetPoint("TOPLEFT", -3, 3); compSlot.ring:SetPoint("BOTTOMRIGHT", 3, -3)
  compSlot.ring:SetColorTexture(1, 0.55, 0.15, 0.25)
  compSlot:SetScript("OnClick", function() TCF:ToggleCompanions(); TCF:PlaySound("click") end)
  compSlot:SetScript("OnEnter", function(self)
    GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
    local c = TCF:Companion()
    if c then TCF:CompanionTooltip(GameTooltip, c)
    else
      GameTooltip:AddLine("Companion", 1, 0.82, 0)
      GameTooltip:AddLine("A real WoW cat to keep your cat company. Buy one with TapCoins, defeat the last boss of a real dungeon in WoW, or clear a raid in Adventure.", 1, 1, 1, true)
    end
    GameTooltip:AddLine(" ")
    GameTooltip:AddLine("Click: choose or buy companions", 0, 1, 0)
    GameTooltip:Show()
  end)
  compSlot:SetScript("OnLeave", function() GameTooltip:Hide() end)
  win.companionButton = compSlot
  -- (1.7.6) the companion fitted in its box like the Companion Cats window (TCF.CompanionPreview)
  local compModel = TCF.CompanionPreview(stage, 78, 78, function(c)
    TCF:CompanionModelMissing(c.key); if win.RefreshCompanion then win:RefreshCompanion() end
  end)
  -- above the Clear preview row, in front of the cat picture, below the Clear preview button
  compModel:SetPoint("BOTTOMLEFT", stage, "BOTTOMLEFT", 4, 30)
  if compModel.SetFrameLevel and stage.GetFrameLevel then compModel:SetFrameLevel((stage:GetFrameLevel() or 1) + 8) end
  compModel:Hide()
  win.companionModel = compModel
  function win:RefreshCompanion()
    local c = TCF.Companion and TCF:Companion()
    compSlot.icon:SetTexture(TCF.Icon(c and "Ability_Hunter_Pet_Cat" or "Ability_Hunter_BeastCall"))
    compSlot.icon:SetDesaturated(not c); compSlot.icon:SetAlpha(c and 1 or 0.5)
    compSlot.ring:SetShown(c ~= nil)
    local col = c and TCF.RARITY[c.rarity] and TCF.RARITY[c.rarity].color
    if compSlot.SetBackdropBorderColor then
      if col then compSlot:SetBackdropBorderColor(col[1], col[2], col[3], 1) else compSlot:SetBackdropBorderColor(0.35, 0.32, 0.42, 1) end
    end
    if c and not TCF:CompanionMissing(c.key) then
      if compModel.comp ~= c or not compModel:IsShown() then compModel:Show(); compModel:SetComp(c) end
    else
      compModel:SetComp(nil); compModel:Hide()
    end
  end

  local className = Text(left, "GameFontNormal"); className:SetPoint("TOP", stage, "BOTTOM", 0, -46)
  -- (1.6.6) Happy Purrs (Purr.lua): a small heart by the class name, grey until the cat purrs
  local purrBtn = CreateFrame("Button", nil, left)
  purrBtn:SetSize(14, 14); purrBtn:SetPoint("LEFT", className, "RIGHT", 5, 0)
  purrBtn.tex = purrBtn:CreateTexture(nil, "ARTWORK"); purrBtn.tex:SetAllPoints(); purrBtn.tex:SetTexture(ART .. "ui_heart")
  Tip(purrBtn, function(tt) TCF:PurrTooltip(tt, true) end)
  win.purrButton = purrBtn
  function win:RefreshPurr()
    local on = TCF:PurrActive()
    purrBtn.tex:SetDesaturated(not on)
    if on then purrBtn.tex:SetVertexColor(1, 0.55, 0.75); purrBtn:SetAlpha(1) else purrBtn.tex:SetVertexColor(1, 1, 1); purrBtn:SetAlpha(0.45) end
  end
  -- the cat's picture can be petted too (left-click); below the Clear preview button
  local petPic = CreateFrame("Button", nil, stage)
  petPic:SetPoint("TOPLEFT", 6, -6); petPic:SetPoint("BOTTOMRIGHT", -6, 30)
  petPic:SetScript("OnClick", function()
    TCF.db.stats.pets = (TCF.db.stats.pets or 0) + 1
    TCF:MarkDirty()
    if win.preview and win.preview.Pet then win.preview:Pet() end
    TCF:PurrPet()
    if GameTooltip:IsOwned(purrBtn) then GameTooltip:Hide() end
  end)
  win.petPicture = petPic
  -- the first time the window opens: a soft note over the picture that fades by itself
  local hint = Text(stage, "GameFontHighlightSmall", nil, "CENTER")
  hint:SetPoint("TOP", stage, "TOP", 0, -12); hint:SetWidth(190)
  hint:SetText("|cffff99ccPsst. Pet me 100 times in a row\nand I'll purr: +5% XP for an hour.|r")
  hint:Hide()
  win.purrHint = hint
  -- (1.9.1) the cat is fitted again when the note comes and goes (preview.onLook makes room for it)
  local function refit() if win.preview and win.preview.onLook then win.preview:onLook() end end
  function win:ShowPurrHint()
    if TCF.db.purrHintSeen then return end
    TCF.db.purrHintSeen = true
    hint:SetAlpha(1); hint:Show()
    refit()
    hint.t = 0
    if not hint.driver then
      hint.driver = CreateFrame("Frame", nil, stage)
      hint.driver:SetScript("OnUpdate", function(d, e)
        hint.t = (hint.t or 0) + e
        if hint.t > 7 then hint:Hide(); d:Hide(); refit()
        elseif hint.t > 5 then hint:SetAlpha(1 - (hint.t - 5) / 2); refit() end
      end)
    end
    hint.driver:Show()
  end
  local classBtns = {}
  for i, cl in ipairs(TCF.CLASSES) do
    local b = CreateFrame("Button", nil, left)
    b:SetSize(28, 28)
    b:SetPoint("TOPLEFT", left, "TOPLEFT", 11 + (i - 1) * 33, -326)
    local t = b:CreateTexture(nil, "ARTWORK"); t:SetAllPoints()
    TCF.SetClassIcon(t, cl.key)
    b.sel = b:CreateTexture(nil, "OVERLAY"); b.sel:SetPoint("TOPLEFT", -5, 5); b.sel:SetPoint("BOTTOMRIGHT", 5, -5)
    b.sel:SetTexture("Interface\\Buttons\\CheckButtonHilight"); b.sel:SetBlendMode("ADD"); TCF.UI.SkinSel(b.sel)
    b.away = b:CreateTexture(nil, "OVERLAY", nil, 2); b.away:SetSize(14, 14); b.away:SetPoint("BOTTOMRIGHT", 3, -3)
    b.away:SetTexture(TCF.Icon("INV_Misc_Map_01"))
    b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    b:SetScript("OnClick", function() TCF:SetClass(cl.key); TCF:PlaySound("click") end)
    Tip(b, function(tt)
      local cd = TCF:CD(cl.key)
      local cs = TCF:CombatStats(cl.key)
      tt:AddLine(cl.name, cl.color[1], cl.color[2], cl.color[3])
      tt:AddLine(string.format("Level %d %s", cd.level, TCF.ShownTitle and TCF:ShownTitle(cl.key) or TCF:GetTitle(cd.level)), 1, 1, 1)
      tt:AddLine(string.format("Power %d  (DPS %d, Health %d, item level %d)", cs.power, cs.dps, cs.hp, cs.ilvl), 0.8, 0.8, 0.8)
      if TCF:IsOnExpedition(cl.key) then tt:AddLine("Away on an expedition", 1, 0.6, 0.2) end
      tt:AddLine("Each class has its own level, gear, abilities and Adventure progress.", 0.7, 0.7, 0.7, true)
    end)
    classBtns[i] = b
  end

  local lvl = Text(left, "GameFontHighlight", nil, "LEFT"); lvl:SetPoint("TOPLEFT", 12, -362)
  -- (1.9.1) the title picker (UI_Titles.lua): the pencil after the title, and the title itself, open it
  -- (1.7.0's click on the title cycled the earned titles, and few players found it)
  local function openTitles() if TCF.OpenTitlePicker then TCF:OpenTitlePicker(); TCF:PlaySound("click") end end
  local function titleTip(tt)
    tt:AddLine("Your cat's title", 1, 0.82, 0)
    tt:AddLine("Click to choose the title your cats show: your level title, or any title you have earned. The list also shows how to earn the rest.", 1, 1, 1, true)
  end
  local titleBtn = CreateFrame("Button", nil, left)
  titleBtn:SetPoint("TOPLEFT", lvl, "TOPLEFT", -2, 2); titleBtn:SetPoint("BOTTOMRIGHT", lvl, "BOTTOMRIGHT", 2, -2)
  titleBtn:SetScript("OnClick", openTitles)
  Tip(titleBtn, titleTip)
  win.titleButton = titleBtn
  -- (1.9.2) a small gold pencil (Art/ui_edit, tools/make_title_edit_art.py) 5 px after the title, in place
  -- of 1.9.1's 60 px Change button: a little dimmed until the mouse is over it, its click area 3 px
  -- larger all round, the same tooltip and click
  local titleChange = CreateFrame("Button", nil, left)
  titleChange:SetSize(TITLE_EDIT, TITLE_EDIT)
  titleChange:SetPoint("LEFT", lvl, "RIGHT", TITLE_EDIT_GAP, 0)
  if titleChange.SetHitRectInsets then titleChange:SetHitRectInsets(-3, -3, -3, -3) end
  titleChange.icon = titleChange:CreateTexture(nil, "ARTWORK"); titleChange.icon:SetAllPoints()
  titleChange.icon:SetTexture(ART .. "ui_edit")
  titleChange.icon:SetAlpha(0.75)
  titleChange:SetScript("OnClick", openTitles)
  Tip(titleChange, titleTip)
  local tipIn, tipOut = titleChange:GetScript("OnEnter"), titleChange:GetScript("OnLeave")
  titleChange:SetScript("OnEnter", function(self) self.icon:SetAlpha(1); tipIn(self) end)
  titleChange:SetScript("OnLeave", function(self) self.icon:SetAlpha(0.75); tipOut(self) end)
  win.titleChange = titleChange
  local xp = CreateFrame("StatusBar", nil, left)
  xp:SetSize(292, 14); xp:SetPoint("TOPLEFT", 12, -380)
  xp:SetStatusBarTexture("Interface\\TargetingFrame\\UI-StatusBar"); xp:SetStatusBarColor(0.58, 0.0, 0.55)
  local xbg = xp:CreateTexture(nil, "BACKGROUND"); xbg:SetAllPoints(); xbg:SetColorTexture(0, 0, 0, 0.6)
  local xpText = Text(xp, "GameFontHighlightSmall"); xpText:SetPoint("CENTER")
  local statLines = Text(left, "GameFontHighlightSmall", nil, "LEFT")
  statLines:SetPoint("TOPLEFT", 12, -402); statLines:SetWidth(292); statLines:SetSpacing(3)

  ------------------------------------------------ right column: two rows of tabs over the 560 wide panel
  local right = Panel(win, W - 360, H - 126); right:SetPoint("TOPLEFT", left, "TOPRIGHT", 12, -60)
  -- 1.6.0: the text tabs in two rows; Achievements and Settings are the two round icon buttons next
  -- to the title instead, so every label has room. (1.9.2) Each row fills the panel's 560 with 2.5
  -- between tabs: four in a row are 138.125 wide (3 * 140.625 + 138.125 = 560).
  local PANEL_W, TAB_GAP = 560, 2.5
  local function rowGeom(n) local w = (PANEL_W - (n - 1) * TAB_GAP) / n; return w, w + TAB_GAP end
  local TAB_W, TAB_STEP = rowGeom(math.max(unpack(TAB_ROWS)))   -- the narrowest tabs (the label check below uses them)
  -- where text tab i sits: its row (1 the top one), column, width and step
  local function tabPlace(i)
    local k = TAB_SLOT[i] or i
    local row = 1
    while TAB_ROWS[row + 1] and k > TAB_ROWS[row] do k = k - TAB_ROWS[row]; row = row + 1 end
    local w, step = rowGeom(TAB_ROWS[row])
    return row, k - 1, w, step
  end
  local ICON_TABS = { [TAB_ACH] = { icon = "Achievement_General", fallback = "INV_Jewelry_Talisman_07", title = "Achievements", tip = "Achievements you earned and the ones still to get." },
                      [TAB_SETTINGS] = { icon = "INV_Misc_Gear_01", title = "Settings", tip = "Cat, display, chat and sound options, help and info." } }
  win.tabButtons, win.tabWidth, win.tabStep = tabs, TAB_W, TAB_STEP
  -- (1.9.2) the Adventure tab's switch row: Fight, Abilities and Expeditions, side by side over the top of
  -- the page, as wide as the fight panel (532). The three views' pages sit under it (VIEW_TOP lower than
  -- the other pages), and it shows only while the Adventure tab does.
  local VIEW_TOP, VIEW_H, VIEW_GAP = 19, 18, 6
  local VIEW_W = (532 - 2 * VIEW_GAP) / 3
  local viewBar = CreateFrame("Frame", nil, right)
  viewBar:SetPoint("TOPLEFT", 14, -3); viewBar:SetSize(532, VIEW_H); viewBar:Hide()
  local viewBtns = {}
  win.viewBar, win.viewButtons, win.viewTop = viewBar, viewBtns, VIEW_TOP
  local function syncViewBar()
    local on = win.tab == TAB_ADVENTURE and not (win.Takeover and win:Takeover())
    if (viewBar:IsShown() and true or false) ~= on then viewBar:SetShown(on) end
  end
  win.SyncViewBar = syncViewBar
  SelectTab = function(i)
    -- (1.9.2) a folded tab (Abilities, Expeditions) opens its home tab (Adventure) on its own page
    local view
    if FOLDED[i] then view, i = i, FOLDED[i] end
    win.tab, win.subTab = i, view
    local shown = view or i
    for j = 1, #tabNames do
      local p = pages[j]
      if p then p:SetShown(j == shown) end
      local t = tabs[j]
      if t and not FOLDED[j] then if j == i then t:LockHighlight() else t:UnlockHighlight() end end
    end
    -- the switch row: the view shown is the lit one
    for j, b in pairs(viewBtns) do if j == shown then b:LockHighlight() else b:UnlockHighlight() end end
    syncViewBar()
    if win.OnTabSelected then win:OnTabSelected(i) end
    win:Refresh()
  end
  -- the page shown for the open tab: its own, or a folded tab's (the Adventure tab's abilities page)
  function win:PageIndex() return self.subTab or self.tab end
  -- (1.9.1) a tab clicked by the player (text tab, round button, compact menu): what covers a tab's page
  -- (the Darkmoon Faire side of Quests, a takeover such as the Fargodeep Claim) can go back to the page
  -- first. again: the tab was already the one shown.
  function win:ClickTab(i)
    local again = self.tab == i
    if self.OnTabClick then self:OnTabClick(i, again) end
    SelectTab(i)
  end
  local iconPrev = ver
  for i, n in ipairs(tabNames) do
    local b
    local it = ICON_TABS[i]
    if it then
      b = CreateFrame("Button", nil, win)
      b:SetSize(26, 26)
      b:SetPoint("LEFT", iconPrev, "RIGHT", iconPrev == ver and 12 or 6, 0)
      local ic = b:CreateTexture(nil, "ARTWORK"); ic:SetAllPoints(); ic:SetTexture(TCF.Icon(it.icon, it.fallback)); ic:SetTexCoord(0.07, 0.93, 0.07, 0.93)
      b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
      b.sel = b:CreateTexture(nil, "OVERLAY"); b.sel:SetPoint("TOPLEFT", -3, 3); b.sel:SetPoint("BOTTOMRIGHT", 3, -3)
      b.sel:SetTexture("Interface\\Buttons\\CheckButtonHilight"); b.sel:SetBlendMode("ADD"); b.sel:Hide(); TCF.UI.SkinSel(b.sel)
      b.LockHighlight = function(self) self.sel:Show() end
      b.UnlockHighlight = function(self) self.sel:Hide() end
      b:SetScript("OnClick", function() win:ClickTab(i); TCF:PlaySound("click") end)
      Tip(b, function(tt) tt:AddLine(it.title, 1, 0.82, 0); tt:AddLine(it.tip, 1, 1, 1, true) end)
      iconPrev = b
    elseif FOLDED[i] then
      -- (1.9.2) a view's button on the Adventure tab's switch row (placed below with the Fight button)
      b = Button(viewBar, n, VIEW_W, VIEW_H, function() win:ClickTab(i); TCF:PlaySound("click") end)
      b.folded = FOLDED[i]
    else
      local row, col, w, step = tabPlace(i)
      b = Button(win, n, w, 24, function() win:ClickTab(i); TCF:PlaySound("click") end)
      b:SetPoint("BOTTOMLEFT", right, "TOPLEFT", col * step, 4 + (row == 1 and 27 or 0))
    end
    tabs[i] = b
    local p = CreateFrame("Frame", nil, right); p:SetAllPoints(); p:Hide()
    pages[i] = p
  end
  -- the switch row: the Fight button opens the Adventure tab's own page (the fight); each view's page sits
  -- under the row
  viewBtns[TAB_ADVENTURE] = Button(viewBar, VIEW_NAMES[TAB_ADVENTURE], VIEW_W, VIEW_H, function()
    win:ClickTab(TAB_ADVENTURE); TCF:PlaySound("click")
  end)
  for k, i in ipairs(VIEWS) do
    local b = viewBtns[i] or tabs[i]
    viewBtns[i] = b
    b.view, b.label = i, VIEW_NAMES[i]
    b:SetText(VIEW_NAMES[i])
    b:ClearAllPoints(); b:SetPoint("TOPLEFT", viewBar, "TOPLEFT", (k - 1) * (VIEW_W + VIEW_GAP), 0)
    -- the green count after the label (ranks to train, expeditions to claim or answer); none at 0
    function b:SetCount(n)
      n = tonumber(n) or 0
      if self.count == n then return end
      self.count = n
      self:SetText(n > 0 and (self.label .. " |cff20ff20(" .. TCF.Commas(n) .. ")|r") or self.label)
    end
    local p = pages[i]
    p:ClearAllPoints(); p:SetPoint("TOPLEFT", right, "TOPLEFT", 0, -VIEW_TOP); p:SetPoint("BOTTOMRIGHT", right, "BOTTOMRIGHT", 0, 0)
  end
  -- the Adventure tab's tooltip says what its count is made of
  Tip(tabs[TAB_ADVENTURE], function(tt)
    tt:AddLine("Adventure", 1, 0.82, 0)
    tt:AddLine("The fight, your cat's abilities and expeditions: pick one at the top of the page.", 1, 1, 1, true)
    for _, l in ipairs(TCF:AdventureCountLines()) do tt:AddLine(l, 0.4, 1, 0.4) end
  end)
  Tip(viewBtns[TAB_ADVENTURE], function(tt)
    tt:AddLine("Fight", 1, 0.82, 0)
    tt:AddLine("Your cat fights through zones and dungeons. It keeps fighting while you look at Abilities or Expeditions.", 1, 1, 1, true)
  end)
  Tip(viewBtns[TAB_ABILITIES], function(tt)
    tt:AddLine("Abilities", 1, 0.82, 0)
    tt:AddLine("Learn your cat's abilities and train their ranks with TapCoins. Your cat fights with them at the highest rank you trained.", 1, 1, 1, true)
    local n = TCF.AbilityReadyCount and TCF:AbilityReadyCount() or 0
    if n > 0 then tt:AddLine(string.format("%s ready to train or learn.", TCF.Commas(n)), 0.4, 1, 0.4) end
  end)
  Tip(viewBtns[TAB_EXPEDITIONS], function(tt)
    tt:AddLine("Expeditions", 1, 0.82, 0)
    tt:AddLine("Send your cats away for real time, on their own or with your party. They bring back TapCoins, XP, chests and materials, even offline.", 1, 1, 1, true)
    for _, l in ipairs(TCF.ExpeditionsWaitingLines and TCF:ExpeditionsWaitingLines() or {}) do tt:AddLine(l, 0.4, 1, 0.4) end
  end)
  -- every label has to fit its tab ("Achievements" is the longest), clear of the button's rounded
  -- ends (5 px each side): if one doesn't in this client's font, all the tabs use the small font
  -- so they still match
  do
    local tooWide = false
    for i, b in ipairs(tabs) do
      local fs = not ICON_TABS[i] and not FOLDED[i] and b.GetFontString and b:GetFontString()
      local w = fs and fs.GetStringWidth and fs:GetStringWidth()
      if type(w) == "number" and w > select(3, tabPlace(i)) - 10 then tooWide = true end
    end
    if tooWide then
      for i, b in ipairs(tabs) do if not ICON_TABS[i] and not FOLDED[i] then
        b:SetNormalFontObject("GameFontNormalSmall"); b:SetHighlightFontObject("GameFontHighlightSmall")
        b:SetDisabledFontObject("GameFontDisableSmall")
      end end
    end
    win.tabSmallFont = tooWide
  end
  -- pages built by UI_*.lua files
  for i, key in pairs(builderKeys) do
    local build = TCF.UI.Builders[key]
    if build then pageRefresh[i] = build(pages[i], win) end
  end

  ------------------------------------------------ Appearance (cosmetics you've collected)
  local wd = pages[TAB_WARDROBE]
  win.slot = "head"
  local slotBtns = {}
  local slotN = 0
  for _, s in ipairs(TCF.SLOTS) do if not s.hidden then   -- (1.7.4) no Fur button
    slotN = slotN + 1
    local i = slotN
    local b = CreateFrame("Button", nil, wd)
    b:SetSize(34, 34); b:SetPoint("TOPLEFT", 12 + (i - 1) * 38, -12)
    local t = b:CreateTexture(nil, "ARTWORK"); t:SetAllPoints(); t:SetTexture(TCF.Icon(s.icon))
    t:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    b.sel = b:CreateTexture(nil, "OVERLAY"); b.sel:SetAllPoints()
    b.sel:SetTexture("Interface\\Buttons\\CheckButtonHilight"); b.sel:SetBlendMode("ADD")
    b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    b:SetScript("OnClick", function() win.slot = s.key; win.page = 1; win:RefreshWardrobe(); TCF:PlaySound("click") end)
    Tip(b, function(tt)
      tt:AddLine(s.name, 1, 0.82, 0)
      tt:AddLine(s.desc or (s.look and "Saved separately for each class's cat." or "Saved separately for each class. Shows over your real gear."), 0.8, 0.8, 0.8, true)
    end)
    b.key = s.key
    slotBtns[i] = b
  end end
  local slotTitle = Text(wd, "GameFontNormal", nil, "LEFT"); slotTitle:SetPoint("TOPLEFT", 14, -54)
  -- animated cosmetics on or off (CatAnim.lua), right of the slot title
  if TCF.UI.AnimCheck then TCF.UI.AnimCheck(wd) end

  local COLS, ROWS, CELL, GAP = 8, 6, 54, 5
  local cells = {}
  local grid = CreateFrame("Frame", nil, wd)
  grid:SetSize(COLS * (CELL + GAP), ROWS * (CELL + GAP)); grid:SetPoint("TOP", 0, -76)
  for i = 1, COLS * ROWS do
    local c = ItemCell(grid, CELL)
    c:SetPoint("TOPLEFT", ((i - 1) % COLS) * (CELL + GAP), -floor((i - 1) / COLS) * (CELL + GAP))
    c:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    c:SetScript("OnClick", function(s)
      local it = s.item
      -- (1.6.3) shift-click: try it on (or take it off) without equipping
      if it and TCF.UI.PreviewClick(win, it) then s:GetScript("OnEnter")(s); return end
      if it and it.slot == "skin" and not TCF.db.owned[it.id] then
        if not it.skinPrice then
          local how = TCF.HowToGet and TCF:HowToGet(it) or {}
          local line = how[1] or "see its tooltip for how to get it"
          if not line:find("[%.!?%)]$") then line = line .. "." end
          TCF:Print(it.name .. ": " .. line, true)
          return
        end
        TCF.UI.ConfirmBuySkin(it)
        return
      end
      if not it or not TCF.db.owned[it.id] then return end
      if TCF:IsEquipped(it) then TCF:Unequip(it.slot) else TCF:Equip(it) end
      TCF:PlaySound("click")
    end)
    c:SetScript("OnEnter", function(s)
      GameTooltip:SetOwner(s, "ANCHOR_RIGHT"); TCF:ItemTooltip(GameTooltip, s.item)
      if TCF.db.owned[s.item.id] then
        GameTooltip:AddLine(TCF:IsEquipped(s.item) and "Click to unequip" or "Click to equip", 0, 1, 0)
      end
      TCF.UI.PreviewHint(GameTooltip, win, s.item)
      GameTooltip:Show()
      TCF.UI.ShowTryOn(win, s.item)
    end)
    c:SetScript("OnLeave", function() GameTooltip:Hide(); TCF.UI.HideTryOn(win) end)
    cells[i] = c
  end
  local pageText = Text(wd, "GameFontHighlightSmall"); pageText:SetPoint("BOTTOM", 0, 16)
  local prev = Button(wd, "<", 28, 22, function() win.page = max(1, (win.page or 1) - 1); win:RefreshWardrobe() end)
  prev:SetPoint("RIGHT", pageText, "LEFT", -10, 0)
  local nextB = Button(wd, ">", 28, 22, function() win.page = (win.page or 1) + 1; win:RefreshWardrobe() end)
  nextB:SetPoint("LEFT", pageText, "RIGHT", 10, 0)
  local unequip = Button(wd, "Show real gear", 120, 22, function() TCF:Unequip(win.slot) end)
  unequip:SetPoint("BOTTOMLEFT", 12, 12)
  -- (1.7.17) the Dye Vat (UI_Dyes.lua), beside it
  if TCF.UI.DyeButton then TCF.UI.DyeButton(wd, unequip) end
  local collected = Text(wd, "GameFontDisableSmall", nil, "RIGHT"); collected:SetPoint("BOTTOMRIGHT", -14, 18)
  -- shown in the middle of the empty grid (not in the page line, where it would push the arrows onto the buttons)
  local emptyText = Text(wd, "GameFontHighlight", "|cff888888Nothing collected for this slot yet.\nOpen chests, craft, or visit the Shop.|r")
  emptyText:SetPoint("CENTER", 0, 0); emptyText:SetWidth(420)
  wd:EnableMouseWheel(true)
  wd:SetScript("OnMouseWheel", function(_, d) win.page = max(1, (win.page or 1) - d); win:RefreshWardrobe() end)

  function win:WardrobeItems()
    local list = {}
    local class = TCF.db.class
    for _, it in ipairs(TCF.ITEM_LIST) do
      if it.slot == self.slot and (not it.class or it.class == class) and (TCF.db.owned[it.id] or it.slot == "skin") then
        list[#list + 1] = it
      end
    end
    table.sort(list, function(a, b)
      local ao, bo = TCF.db.owned[a.id] and 1 or 0, TCF.db.owned[b.id] and 1 or 0
      if ao ~= bo then return ao > bo end
      if (a.class and 1 or 0) ~= (b.class and 1 or 0) then return a.class ~= nil end
      if a.art ~= b.art then return a.art < b.art end
      if a.rarity ~= b.rarity then return a.rarity < b.rarity end
      return a.name < b.name
    end)
    return list
  end

  function win:RefreshWardrobe()
    for _, b in ipairs(slotBtns) do b.sel:SetShown(b.key == self.slot) end
    local s = TCF.SLOT_BY_KEY[self.slot]
    local cl = TCF.CLASS_BY_KEY[TCF.db.class]
    -- (1.6.0) everything here belongs to the cat you are playing: its look and its collection
    slotTitle:SetText(s.name .. "  |cff888888(" .. cl.name .. ")|r")
    local list = self:WardrobeItems()
    local per = COLS * ROWS
    local pagesN = max(1, math.ceil(#list / per))
    self.page = min(max(1, self.page or 1), pagesN)
    local owned = 0
    for _, it in ipairs(list) do if TCF.db.owned[it.id] then owned = owned + 1 end end
    for i = 1, per do
      local it = list[(self.page - 1) * per + i]
      if it then
        cells[i]:SetItem(it, TCF.db.owned[it.id], TCF:IsEquipped(it))
        if it.slot == "skin" and not TCF.db.owned[it.id] then
          cells[i].count:SetText(it.skinPrice and ("|cffffd100" .. TCF.Commas(TCF:SkinPrice(it)) .. "|r") or ("|cffff8000" .. TCF.SkinSourceTag(it) .. "|r"))
          cells[i].pic:SetAlpha(0.7)
        end
      else cells[i]:Hide() end
    end
    pageText:SetText(string.format("Page %d / %d", self.page, pagesN))
    prev:SetEnabled(self.page > 1); nextB:SetEnabled(self.page < pagesN)
    unequip:SetEnabled(self.slot ~= "fur")
    unequip:SetText(self.slot == "skin" and "Remove skin" or "Show real gear")
    collected:SetText(string.format("%d collected", owned))
    local empty = #list == 0
    emptyText:SetShown(empty)
    if empty then
      emptyText:SetText(win.slot == "pet"
        and "|cff888888Your cat floats hearts when you pet it.\nGive it Happy Purrs on more days, and days in a row,\nto unlock new pet effects.|r"
        or "|cff888888Nothing collected for this slot yet.\nOpen chests, craft, or visit the Shop.|r")
    end
    pageText:SetShown(not empty); prev:SetShown(not empty); nextB:SetShown(not empty)
  end

  ------------------------------------------------ Quests
  -- (1.9.1) the Quests tab has two sides under a switch at its top (UI_Faire.lua): the Quests side (this,
  -- win.questSide) and the Darkmoon Faire side. Daily Quests, Silas's Purse line, the Weekly Quest and the
  -- Weekly Commissions; everything is built on the side's own frame, which hides while the Faire shows.
  local qp = pages[TAB_QUESTS]
  local qs = CreateFrame("Frame", nil, qp); qs:SetAllPoints()
  win.questSide = qs
  local qHeader = Text(qs, "GameFontNormalLarge", "Daily Quests", "LEFT"); qHeader:SetPoint("TOPLEFT", 16, -42)
  local qReset = Text(qs, "GameFontDisableSmall", nil, "LEFT"); qReset:SetPoint("LEFT", qHeader, "RIGHT", 10, -1)
  local wHeader = Text(qs, "GameFontNormalLarge", "Weekly Quest", "LEFT"); wHeader:SetPoint("TOPLEFT", 16, -284)
  local wReset = Text(qs, "GameFontDisableSmall", nil, "LEFT"); wReset:SetPoint("LEFT", wHeader, "RIGHT", 10, -1)
  local qRows = {}
  local function QuestRow(y)
    local r = Panel(qs, 508, 58, 0.85); r:SetPoint("TOP", 0, y)
    r.icon = r:CreateTexture(nil, "ARTWORK"); r.icon:SetSize(40, 40); r.icon:SetPoint("LEFT", 10, 0)
    -- (1.9.1) the name a little higher and the bar a little lower, so the description has room between them: it
    -- touched the bar's top, and the weekly's tier notches over the bar poked into it
    r.name = Text(r, "GameFontNormal", nil, "LEFT"); r.name:SetPoint("TOPLEFT", r.icon, "TOPRIGHT", 10, 1)
    r.desc = Text(r, "GameFontHighlightSmall", nil, "LEFT"); r.desc:SetPoint("TOPLEFT", r.name, "BOTTOMLEFT", 0, -1)
    r.bar = CreateFrame("StatusBar", nil, r); r.bar:SetSize(200, 12); r.bar:SetPoint("BOTTOMLEFT", r.icon, "BOTTOMRIGHT", 10, -3)
    r.bar:SetStatusBarTexture("Interface\\TargetingFrame\\UI-StatusBar"); r.bar:SetStatusBarColor(0.15, 0.45, 0.9)
    local bg = r.bar:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0, 0, 0, 0.6)
    r.barText = Text(r.bar, "GameFontHighlightSmall"); r.barText:SetPoint("CENTER")
    r.reward = Text(r, "GameFontHighlight", nil, "RIGHT"); r.reward:SetPoint("TOPRIGHT", -12, -9)
    r.claim = Button(r, "Claim", 80, 22, function() if r.quest then TCF:ClaimQuest(r.quest) end end)
    r.claim:SetPoint("BOTTOMRIGHT", -10, 8)
    qRows[#qRows + 1] = r
    return r
  end
  for i = 1, 3 do QuestRow(-64 - (i - 1) * 62) end
  QuestRow(-306)
  -- (1.9.0) the weekly row asks the player to pick this week's quest until they do (UI_FaireBounties.lua)
  local picker = TCF.UI.WeeklyPicker and TCF.UI.WeeklyPicker(qp, qRows[4])
  win.weeklyPicker = picker
  -- (1.8.0) a reroll on each daily row; (1.9.1) under the dailies one line for Silas's Purse, which leads
  -- to the Ticket Booth on the Faire side (UI_FaireBounties.lua)
  if TCF.UI.BountyRow then for i = 1, 3 do TCF.UI.BountyRow(qRows[i], i) end end
  win.questRows = qRows
  win.purseLine = TCF.UI.PurseLine and TCF.UI.PurseLine(qs, win)
  if win.purseLine then win.purseLine:SetPoint("TOP", 0, -250) end
  -- (1.7.17) the Weekly Commissions (UI_Commissions.lua)
  local commPanel = TCF.UI.CommissionPanel and TCF.UI.CommissionPanel(qs, win)
  if commPanel then commPanel:ClearAllPoints(); commPanel:SetPoint("TOP", 0, -368) end
  win.commPanel = commPanel
  local weeklyAll = 0   -- (1.9.1) every tier of a weekly, added up
  for _, t in ipairs(TCF.WEEKLY_TIERS or {}) do weeklyAll = weeklyAll + t.coins end
  local qHelp = Text(qs, "GameFontDisableSmall", nil, "LEFT"); qHelp:SetPoint("BOTTOMLEFT", 16, 12); qHelp:SetWidth(500)
  if picker then picker.help, picker.comm = qHelp, commPanel end
  -- (1.9.1 merge: kept to about four lines, so it stays clear of the Weekly Commissions above it)
  qHelp:SetText("Daily Quests are your main source of TapCoins and Prize Tickets. One always fills while your cat fights, and finished quests pay out at the daily reset (claim deliveries yourself). Each week, pick one weekly quest with three tiers, worth up to " .. TCF.Commas(weeklyAll) .. " TapCoins. Spend tickets on the Darkmoon Faire side.")

  function win:RefreshQuests()
    TCF:EnsureQuests()
    local q = TCF.db.quests
    local secs = TCF:SecondsUntilReset()
    qReset:SetText(string.format("new quests in %dh %dm", floor(secs / 3600), floor(secs % 3600 / 60)))
    -- (1.9.0) the realm's weekly reset, on the server's clock
    local wleft = max(0, TCF.QuestWeekEnd(q.week) - (TCF.ProfNow and TCF.ProfNow() or time()))
    wReset:SetText(string.format("new pick in %dd %dh", floor(wleft / 86400), floor(wleft % 86400 / 3600)))
    local list = { q.daily[1], q.daily[2], q.daily[3], q.weekly[1] }
    for i, r in ipairs(qRows) do
      local quest = list[i]
      r.quest = quest
      if quest then
        r:Show()
        local prog = TCF:QuestProgress(quest)
        local done = prog >= quest.goal
        r.icon:SetTexture(TCF.Icon(quest.icon)); r.icon:SetDesaturated(quest.claimed)
        r.name:SetText(quest.claimed and ("|cff888888" .. quest.name .. "|r") or quest.name)
        r.desc:SetText(quest.desc)
        r.bar:SetMinMaxValues(0, quest.goal); r.bar:SetValue(prog)
        r.bar:SetStatusBarColor(done and 0.2 or 0.15, done and 0.8 or 0.45, done and 0.2 or 0.9)
        r.barText:SetText(quest.claimed and "Claimed" or TCF.QuestProgressText(quest, prog))
        local ch = quest.key and quest.key ~= "pouch" and TCF.CHEST_BY_KEY[quest.key]
        -- (1.8.0) Prize Tickets (FairePouches.lua) instead of a pouch
        local tk = TCF.QuestTickets and TCF.QuestTickets(quest)
        r.reward:SetText(coinStr(quest.reward, 13) .. (tk and string.format("  |T%s:14:14|t%d", TCF.Icon(TCF.FAIRE.TICKET_ICON), tk) or "")
          .. (ch and ("  |T" .. TCF.Icon(ch.icon) .. ":14:14|t") or ""))
        r.claim:SetEnabled(done and not quest.claimed)
        r.claim:SetText(quest.claimed and "Done" or "Claim")
        if r.BountyUpdate then r:BountyUpdate(quest, prog) end
        if i == 4 and picker and picker.TierRow then picker:TierRow(quest) end   -- (1.9.1) the weekly's tiers
      elseif i == 4 and picker then
        picker:ShowRow()
      else
        r:Hide()
      end
    end
    if win.purseLine then win.purseLine:Update() end
    if commPanel then commPanel:Update() end
  end

  -- the Shop page: UI_Shop.lua (TCF.UI.Builders.shop)

  ------------------------------------------------ Achievements
  local ac = pages[TAB_ACH]
  local acHeader = Text(ac, "GameFontNormalLarge"); acHeader:SetPoint("TOPLEFT", 16, -14)
  local ROWS_A = 8
  local rows = {}
  for i = 1, ROWS_A do
    local r = Panel(ac, 488, 46, 0.85)
    r:SetPoint("TOPLEFT", 12, -40 - (i - 1) * 49)
    r.icon = r:CreateTexture(nil, "ARTWORK"); r.icon:SetSize(34, 34); r.icon:SetPoint("LEFT", 6, 0)
    r.name = Text(r, "GameFontNormal", nil, "LEFT"); r.name:SetPoint("TOPLEFT", r.icon, "TOPRIGHT", 8, -1)
    r.desc = Text(r, "GameFontHighlightSmall", nil, "LEFT"); r.desc:SetPoint("BOTTOMLEFT", r.icon, "BOTTOMRIGHT", 8, 2)
    r.bar = CreateFrame("StatusBar", nil, r); r.bar:SetSize(150, 12); r.bar:SetPoint("TOPRIGHT", -10, -8)
    r.bar:SetStatusBarTexture("Interface\\TargetingFrame\\UI-StatusBar")
    local bg = r.bar:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0, 0, 0, 0.6)
    r.barText = Text(r.bar, "GameFontHighlightSmall"); r.barText:SetPoint("CENTER")
    r.reward = Text(r, "GameFontHighlightSmall", nil, "RIGHT"); r.reward:SetPoint("BOTTOMRIGHT", -10, 6)
    r:SetScript("OnLeave", function() GameTooltip:Hide() end)
    rows[i] = r
  end
  local acPage = Text(ac, "GameFontHighlightSmall"); acPage:SetPoint("BOTTOM", 0, 12)
  -- class achievements (ClassAchievements.lua): the Account / This class filter and class picker
  if TCF.ClassAchBuild then TCF:ClassAchBuild(win, ac, rows, acHeader, acPage, ROWS_A) end
  ac:EnableMouseWheel(true)
  ac:SetScript("OnMouseWheel", function(_, d) win.acScroll = max(0, (win.acScroll or 0) - d); win:RefreshAchievements() end)

  function win:RefreshAchievements()
    if TCF.ClassAchRefresh and TCF:ClassAchRefresh(self) then return end
    local list, done = {}, 0
    for _, a in ipairs(TCF.ACHIEVEMENTS) do
      -- (1.9.0) not one for a zone that isn't out yet, unless it was earned (TCF:AchievementHidden)
      if not (TCF.AchievementHidden and TCF:AchievementHidden(a)) then
        list[#list + 1] = a
        if TCF.db.achievements[a.id] then done = done + 1 end
      end
    end
    acHeader:SetText(string.format("Achievements  |cffffffff%d / %d|r", done, #list))
    local maxScroll = max(0, #list - ROWS_A)
    self.acScroll = min(self.acScroll or 0, maxScroll)
    for i, r in ipairs(rows) do
      local a = list[i + self.acScroll]
      if a then
        r:Show()
        local got = TCF.db.achievements[a.id]
        local cur = min(TCF:GetStat(a.stat), a.goal)
        r.icon:SetTexture(TCF.Icon(a.icon)); r.icon:SetDesaturated(not got)
        r.name:SetText(got and ("|cffffd100" .. a.name .. "|r") or ("|cffaaaaaa" .. a.name .. "|r"))
        r.desc:SetText(a.desc)
        r.bar:SetMinMaxValues(0, a.goal); r.bar:SetValue(cur)
        r.bar:SetStatusBarColor(got and 0.2 or 0.15, got and 0.8 or 0.45, got and 0.2 or 0.9)
        r.barText:SetText(got and "Complete" or (TCF.Commas(cur) .. " / " .. TCF.Commas(a.goal)))
        local rw = (a.coins or 0) > 0 and coinStr(a.coins, 12) or ""
        local rid = a.item or a.skin
        if rid and TCF.ITEMS[rid] then rw = (rw ~= "" and (rw .. " + ") or "") .. TCF.ItemLink(TCF.ITEMS[rid]) end
        r.reward:SetText(rw)
        if r.SetBackdropBorderColor then
          if got then r:SetBackdropBorderColor(1, 0.82, 0.2, 1) else r:SetBackdropBorderColor(0.45, 0.40, 0.55, 1) end
        end
        r:SetScript("OnEnter", function(s)
          local rit = TCF.ITEMS[a.item or a.skin or ""]
          if not rit then return end
          GameTooltip:SetOwner(s, "ANCHOR_RIGHT"); TCF:ItemTooltip(GameTooltip, rit); GameTooltip:Show()
        end)
      else
        r:Hide()
      end
    end
    acPage:SetText(maxScroll > 0 and "Scroll for more" or "")
  end

  ------------------------------------------------ Settings
  do
    -- Groups, each with a small gold heading and a thin line under it, on one grid (the page is
    -- 560 x 494). Buttons sit in four columns 126 wide at x 16, 150, 284 and 418; the sliders use the
    -- first column and the checkboxes two columns beside them. Every control's box (x, y from the
    -- page's top left) goes into win.settingsLayout, so the test harness can check that nothing
    -- overlaps and everything stays inside the page.
    local st = pages[TAB_SETTINGS]
    local ui = TCF.db.ui
    local layout = {}
    win.settingsLayout = layout
    local COL, COL_W = { 16, 150, 284, 418 }, 126
    local function Place(f, x, y, w, h, kind, label)
      f:SetPoint("TOPLEFT", x, -y)
      layout[#layout + 1] = { x = x, y = y, w = w, h = h, kind = kind, label = label, frame = f }
    end
    -- a group heading at y with its line 15 below; the group's controls start at y + 21
    local function Heading(txt, x, y, w, red)
      local h = Text(st, "GameFontNormal", txt, "LEFT")
      if red then h:SetTextColor(1, 0.38, 0.38) end
      Place(h, x, y, w, 14, "heading", txt)
      local line = st:CreateTexture(nil, "ARTWORK")
      if red then line:SetColorTexture(0.85, 0.25, 0.25, 0.55) else line:SetColorTexture(0.85, 0.68, 0.25, 0.45) end
      line:SetSize(w, 1)
      Place(line, x, y + 15, w, 1, "line", txt)
      return y + 21
    end
    local stTitle = Text(st, "GameFontNormalLarge", "Settings", "LEFT")
    Place(stTitle, 16, 14, 200, 16, "title", "Settings")
    -- (1.7.11) the TapCat Discord: its link to copy, and the thank you for joining (Discord.lua)
    do
      local db = Button(st, "     Join our Discord", 180, 24, function() TCF:ShowDiscord(); TCF:PlaySound("click") end)
      Place(db, 364, 8, 180, 24, "button", "Join our Discord")
      local ic = db:CreateTexture(nil, "OVERLAY"); ic:SetSize(18, 18); ic:SetPoint("LEFT", 10, 0)
      ic:SetTexture("Interface\\AddOns\\TapCatForever\\Art\\v\\ic_discord")
      Tip(db, function(tt)
        tt:AddLine("Join our Discord", 1, 0.82, 0)
        tt:AddLine("Chat with other players, share your cats and see what's coming next. Shows the link to copy, and a thank you for joining: 3 Heroic Caches, once.", 1, 1, 1, true)
      end)
      win.discordButton = db
    end
    -- the main window's look (Skin.lua): the next one in the list; the window is built once, so the UI reloads
    do
      local function lookName(key) local sk = TCF.SKINS and TCF.SKINS[key]; return sk and sk.name or "Classic" end
      local lb = Button(st, "Look: " .. lookName(ui.skin or "classic"), 126, 24, function()
        local order, cur = TCF.SKIN_ORDER or { "classic" }, ui.skin or "classic"
        local nextKey = order[1]
        for k, key in ipairs(order) do if key == cur then nextKey = order[k % #order + 1] end end
        if StaticPopup_Show then
          StaticPopupDialogs.TAPCATFOREVER_LOOK = {
            text = "Switch the window look to %s? This reloads your interface.", button1 = "Reload", button2 = CANCEL or "Cancel",
            OnAccept = function(_, key) TCF:SetSkinKey(key); if ReloadUI then ReloadUI() end end,
            timeout = 0, whileDead = true, hideOnEscape = true, preferredIndex = 3,
          }
          StaticPopup_Show("TAPCATFOREVER_LOOK", lookName(nextKey), nil, nextKey)
        else
          TCF:SetSkinKey(nextKey)
        end
        TCF:PlaySound("click")
      end)
      Place(lb, 226, 8, 126, 24, "button", "Look")
      Tip(lb, function(tt)
        tt:AddLine("Window look", 1, 0.82, 0)
        tt:AddLine("How this window looks. Only the look changes: every page and button works the same. Click to switch to the next look (the interface reloads). Also /tcf skin classic.", 1, 1, 1, true)
      end)
      win.lookButton = lb
    end

    local checks = {}
    win.settingsChecks = checks
    local function Check(label, key, x, y, w, tip, after)
      local cb = CreateFrame("CheckButton", nil, st, "UICheckButtonTemplate")
      cb:SetSize(22, 22); Place(cb, x, y, w, 22, "check", label)
      local t = Text(cb, "GameFontHighlight", label, "LEFT"); t:SetPoint("LEFT", cb, "RIGHT", 2, 1)
      cb:SetScript("OnClick", function(s)
        ui[key] = s:GetChecked() and true or false
        TCF.hud:ApplySettings()
        if after then after() end
        TCF:PlaySound("click")
      end)
      if tip then Tip(cb, function(tt) tt:AddLine(label, 1, 0.82, 0); tt:AddLine(tip, 1, 1, 1, true) end) end
      cb.key = key
      checks[#checks + 1] = cb
      return cb
    end
    local function Slider(label, minV, maxV, step, y, get, set, fmt, tip)
      local s = CreateFrame("Slider", nil, st, BT)
      s:SetOrientation("HORIZONTAL"); s:SetSize(COL_W, 16)
      -- the box covers the label above the bar too
      Place(s, COL[1], y + 15, COL_W, 16, "slider", label)
      layout[#layout].y, layout[#layout].h = y, 31
      if s.SetBackdrop then
        s:SetBackdrop({ bgFile = "Interface\\Buttons\\UI-SliderBar-Background", edgeFile = "Interface\\Buttons\\UI-SliderBar-Border",
          tile = true, tileSize = 8, edgeSize = 8, insets = { left = 3, right = 3, top = 6, bottom = 6 } })
      end
      s:SetThumbTexture("Interface\\Buttons\\UI-SliderBar-Button-Horizontal")
      s:SetMinMaxValues(minV, maxV); s:SetValueStep(step)
      if s.SetObeyStepOnDrag then s:SetObeyStepOnDrag(true) end
      -- the bars are short (COL_W), so the mouse wheel over one moves it a single step
      -- (the Settings page doesn't scroll, so this takes the wheel from nothing else)
      s:EnableMouseWheel(true)
      s:SetScript("OnMouseWheel", function(self, d) self:SetValue(max(minV, min(maxV, self:GetValue() + d * step))) end)
      Tip(s, function(tt)
        tt:AddLine(label, 1, 0.82, 0)
        if tip then tt:AddLine(tip, 1, 1, 1, true) end
        tt:AddLine("Drag, or scroll the mouse wheel over the bar to change it one step at a time.", 1, 1, 1, true)
      end)
      local t = Text(s, "GameFontHighlight", nil, "LEFT"); t:SetPoint("BOTTOMLEFT", s, "TOPLEFT", 0, 3)
      s:SetScript("OnValueChanged", function(_, v)
        v = floor(v / step + 0.5) * step
        set(v); t:SetText(string.format(fmt, label, v)); TCF.hud:ApplySettings()
      end)
      s.Sync = function() s:SetValue(get()); t:SetText(string.format(fmt, label, get())) end
      return s
    end
    local function PageButton(txt, x, y, w, onClick, tipTitle, tip)
      local b = Button(st, txt, w, 22, onClick)
      Place(b, x, y, w, 22, "button", tipTitle or txt)
      if tip then Tip(b, function(tt) tt:AddLine(tipTitle or txt, 1, 0.82, 0); tt:AddLine(tip, 1, 1, 1, true) end) end
      return b
    end

    -- Cat and display: four sliders on the left (42 apart), then two columns of checkboxes (rows 23 apart)
    local gy = Heading("Cat and display", 16, 38, 528)
    local scaleS = Slider("Cat size", 0.3, 3, 0.05, gy + 4, function() return ui.scale end, function(v) ui.scale = v end, "%s: %.2fx",
      "Ctrl + mouse wheel over the cat changes it too.")
    local alphaS = Slider("Opacity", 0.1, 1, 0.05, gy + 46, function() return ui.alpha end, function(v) ui.alpha = v end, "%s: %.2f",
      "Shift + mouse wheel over the cat changes it too.")
    local textS = Slider("Text size", 0.5, 2.5, 0.05, gy + 88, function() return ui.textScale or 1 end, function(v) ui.textScale = v end, "%s: %.2fx")
    local gapS = Slider("Text distance", TCF.TEXT_GAP_MIN, TCF.TEXT_GAP_MAX, 1, gy + 130, function() return TCF.HudTextGap() end,
      function(v) ui.textGap = v end, "%s: %d", "The space between the cat and its level, XP bar and counters, above or below it. The cat stays where it is.")
    local CA, CB = COL[2], 352
    local CA_W, CB_W = CB - 8 - CA, 544 - CB
    local function Row(r) return gy + r * 23 end
    Check("Show cat", "shown", CA, Row(0), CA_W, "Show or hide the cat on your screen.")
    Check("Lock position", "locked", CA, Row(1), CA_W, "Stop the cat being dragged.")
    Check("Click-through when locked", "clickThrough", CA, Row(2), CA_W, "When locked, mouse clicks pass straight through the cat.")
    Check("Count mouse clicks", "mouse", CA, Row(3), CA_W, "Mouse clicks also make the cat tap and earn progress.")
    Check("Popups on cat", "popups", CA, Row(4), CA_W, "Floating text and notices over your cat while the window is closed: level ups, rewards, expeditions coming home. With this off, notices show at the top of the screen instead.")
    Check("Full reveals", "chestAnim", CA, Row(5), CA_W, "On: opening a chest spins a reel of possible loot before it lands on your reward, and Sayge's cards are shuffled, glow and turn over one at a time. Off: chests open at once and cards turn over all together, with a short glow for a Legendary. Either way the glow only ever shows a card's true rarity.")
    Check("Show racial accessory", "racial", CA, Row(6), CA_W, "Show your race's accessory (tusks, horns, ears...). You keep it either way.", function() TCF:RefreshAll() end)
    Check("Cat only (hide all text)", "catOnly", CB, Row(0), CB_W, "Hide the level, XP bar and counters.")
    Check("Text above the cat", "textAbove", CB, Row(1), CB_W, "Put the level, XP bar and counters above the cat instead of below. (\"Cat only\" hides them.)")
    Check("Show level", "showLevel", CB, Row(2), CB_W)
    Check("Show XP bar", "showXP", CB, Row(3), CB_W)
    Check("Show tap counter", "showTaps", CB, Row(4), CB_W)
    Check("Show TapCoins", "showCoins", CB, Row(5), CB_W)
    -- Window size (UI_Window.lua): - and + in the free spot under the text checkboxes
    if TCF.UI.WindowSizeControl then TCF.UI.WindowSizeControl(win, st, Place, CB, Row(6), CB_W) end

    -- Chat and sounds (left half) beside Position (right half)
    gy = Heading("Chat and sounds", COL[1], 231, COL[3] - 8 - COL[1])
    Heading("Position", COL[3], 231, 544 - COL[3])
    Check("Sounds", "sound", COL[1], gy, COL_W, "Play TapCatForever's sounds.")
    Check("Notices in chat", "chat", COL[2], gy, COL_W, "Also write every notice into your chat window: rewards, loot, level ups and replies to your clicks. Off: they show under the window or over your cat, and chat only gets replies to your slash commands. /tcf log shows the last ones.")
    PageButton("Reset position", COL[3], gy + 1, COL_W, function() TCF.hud:ResetPosition() end,
      "Reset position", "Put the cat back at the bottom middle of your screen.")
    local mmB = PageButton("Hide minimap icon", COL[4], gy + 1, COL_W, function()
      ui.minimap.hide = not ui.minimap.hide; TCF:UpdateMinimapButton()
      win:RefreshSettings()
    end, "Minimap icon", "Show or hide the TapCatForever button on the minimap.")
    -- Help and info: four buttons the same size in one row, then the sharing checkbox beside the
    -- Leaderboard button
    gy = Heading("Help and info", 16, 285, 528)
    PageButton("Welcome tour", COL[1], gy, COL_W, function() TCF:ShowWelcome() end,
      "Welcome tour", "A short tour of what TapCatForever does.")
    PageButton("Patch notes", COL[2], gy, COL_W, function() TCF:ShowPatchNotes() end,
      "Patch notes", "What changed in every version of TapCatForever. Also /tcf news.")
    PageButton("Send feedback", COL[3], gy, COL_W, function() TCF:ShowFeedback() end,
      "Send feedback", "Report a bug or suggest an idea. Shows links you can copy into your browser.")
    PageButton("Compendium", COL[4], gy, COL_W, function() TCF:ToggleCompendium(); TCF:PlaySound("click") end,
      "Compendium", "Every skin, cosmetic, effect and piece of gear, what you have, and how to get the rest. Also /tcf compendium.")
    -- opt-in, off by default: developer stats (DevView.lua) and the realm leaderboard (Leaderboard.lua).
    -- Not in win.settingsChecks: it also joins or leaves the hidden channel, and RefreshSettings sets it on its own.
    local shareCB = Check("Share my cat's progress (developer stats and leaderboard)", "shareDev", COL[1], gy + 28, COL[4] - 8 - COL[1],
      "Off by default. When it is on, your addon shares two things, both inside the game through the addon, never over the internet.\n\n" ..
      "Developer stats: when the developer of TapCatForever asks, your addon answers with the addon version, " ..
      "your cat's class, cat level, zones cleared and TapCoins. This is only shared with the addon's developer " ..
      "(checked by character name), and only while you are both online.\n\n" ..
      "Realm leaderboard: your character's name and realm, your cat's class and cat level, the level of each of " ..
      "your class cats, your total taps, achievements earned, Adventure zones cleared, Trade Gold earned, best " ..
      "profession skills, Monument tier, best Renown, Masterworks crafted, best guild rank, profession sets finished, " ..
      "the deepest row in your mine, blocks dug in your mine, your Darkmoon Faire Collector Level and addon version are " ..
      "sent to TapCatForever players on " ..
      "your realm who turned this on when you are in a " ..
      "party, raid or guild with them (and on an addon channel, where the game allows it). They pass it on to each " ..
      "other, so it can reach players you are never grouped with. In return you see their cats on the leaderboard. " ..
      "Nothing else is sent.\n\n" ..
      "Party cats work with this on or off: when you group with players who have the addon, your cat's class, " ..
      "level and look (gear, cosmetics and dye colours), title, Monument tier, total taps, achievements, zones " ..
      "cleared, addon version and whether you are on the leaderboard go to your party or raid so their cats can " ..
      "sit beside yours.\n\n" ..
      "This setting applies to every character on your account. Each of them joins the channel and shares its own " ..
      "name once it logs in, and because taps and achievements are shared by all your characters, other players " ..
      "may be able to tell your characters on the same realm belong together.\n\n" ..
      "Nothing from the channel prints in your chat, but the game lists it in the Chat Channels window. Anyone who " ..
      "joins that channel can see your character's name in it, and with an addon could also read what is shared there. " ..
      "Turning this off stops sharing and asks other players to take you off their leaderboard. Players who are " ..
      "offline then hear it later from the others, and each of your other characters that shared asks the next time " ..
      "you log in on it.\n\n" ..
      "The first time you turn it on, your cat gets a Heroic Cache.",
      function() if TCF.SetShareProgress then TCF:SetShareProgress(ui.shareDev) end end)
    table.remove(checks)
    win.settingsShare = shareCB
    PageButton("Leaderboard", COL[4], gy + 28, COL_W, function() TCF:ShowLeaderboard(); TCF:PlaySound("click") end,
      "Leaderboard", "Opens the Leaderboard tab: players on your realm who share their cat's progress, by total taps, " ..
      "per class and by professions. Join there, or turn on the sharing option beside this button. Also /tcf top.")

    -- notes between Help and Progress (y 363 to 431): the party note, then the help line, or
    -- the test mode buttons in place of both while test mode is on
    local INFO_Y, INFO_BOTTOM = 363, 431
    -- (1.6.7) the party cats beside yours can be hidden (only the picture: the bonus stays)
    local partyCB = Check("Show party cats", "partyCats", 16, INFO_Y, 126,
      "Show the cats of party members who have TapCatForever in a little row beside yours. Turning it off only hides the row: your taps still count more with friends, and death roll, rock paper scissors and party expeditions still work.",
      function() if TCF.PartyRefresh then TCF.PartyRefresh() end end)
    win.partyCatsCheck = partyCB
    -- (1.7.5) which side the party cats stand on; your companion walks on the other side
    win.partySideButton = PageButton("On the right", 158, INFO_Y, 104, function()
      ui.partySide = (ui.partySide == "left") and "right" or "left"
      if TCF.PartyRefresh then TCF.PartyRefresh() end
      if TCF.CompanionRefresh then TCF:CompanionRefresh() end
      win:Refresh()
      TCF:PlaySound("click")
    end, "Party cats side", "Which side of your cat the party cats stand on. Your companion cat walks on the other side. Near the edge of the screen, whichever doesn't fit moves to the side that has room.")
    -- (1.6.8) the faces that change as you tap faster
    local faceCB = Check("Tapping and petting faces", "tapFaces", 272, INFO_Y, 260,
      "Your cat's face changes the longer and faster you tap, in ten steps from Keen to Legendary (that one takes a long run of fast tapping). While you pet it, it goes from Curious to Pure love as you get closer to Happy Purrs. Turn it off to keep its calm face.")
    win.tapFacesCheck = faceCB
    local partyNote = Text(st, "GameFontHighlightSmall", nil, "LEFT"); partyNote:SetWidth(528)
    Place(partyNote, 16, INFO_Y + 25, 528, INFO_BOTTOM - INFO_Y - 25, "info", "notes")
    local help = Text(st, "GameFontDisableSmall", nil, "LEFT"); help:SetWidth(528)
    help:SetPoint("TOPLEFT", partyNote, "BOTTOMLEFT", 0, -6)
    help:SetText("Slash commands: /tcf show, hide, lock, unlock, reset, scale <n>, stats, compendium, news, top, feedback")
    win.settingsInfo = { y = INFO_Y, bottom = INFO_BOTTOM, note = partyNote, help = help }

    -- test mode shortcuts (/tcf testmode): 60 tall, in the party note's and help line's place
    local testBox = CreateFrame("Frame", nil, st)
    testBox:SetSize(528, 60); testBox:SetPoint("TOPLEFT", st, "TOPLEFT", 16, -INFO_Y)
    win.settingsInfo.testBox = testBox
    local tt = Text(testBox, "GameFontNormalSmall", "|cffff6060Test mode|r  |cffaaaaaa(/tcf testmode to hide)|r", "LEFT"); tt:SetPoint("TOPLEFT", 0, 0)
    -- (1.7.4) saved states, open or close anything, quick setters (TestTools.lua)
    local toolsBtn = Button(testBox, "Test tools...", 110, 16, function() TCF:ToggleTestTools() end)
    toolsBtn:SetPoint("TOPRIGHT", testBox, "TOPRIGHT", 0, 2)
    -- (1.8.0) boosts for every system, each system adds its own (TestTools.lua)
    local boostBtn = Button(testBox, "Boosts...", 90, 16, function() TCF:ToggleTestBoosts() end)
    boostBtn:SetPoint("RIGHT", toolsBtn, "LEFT", -4, 0)
    local cheats = { { "+5,000 TapCoins", "coins" }, { "+10M Trade Gold", "gold" }, { "Unlock professions", "renown" },
                     { "+5 of each chest", "chests" }, { "+10 cat levels", "levels" }, { "Skip 1 hour", "hour" },
                     { "+1,000 taps", "taps" }, { "All companions", "companions" } }
    -- four per row on the button grid
    for i, c in ipairs(cheats) do
      local b = Button(testBox, c[1], COL_W, 22, function() TCF:TestCheat(c[2]) end)
      b:SetPoint("TOPLEFT", COL[(i - 1) % 4 + 1] - COL[1], -14 - math.floor((i - 1) / 4) * 24)
    end

    -- Progress: set apart at the bottom, in red, on the right away from the buttons above
    local function ConfirmReset(which, text)
      StaticPopupDialogs.TAPCATFOREVER_RESET = {
        text = text, button1 = "Reset", button2 = CANCEL or "Cancel",
        OnAccept = function() TCF:ResetProgress(which) end,
        timeout = 0, whileDead = true, hideOnEscape = true, showAlert = true, preferredIndex = 3,
      }
      StaticPopup_Show("TAPCATFOREVER_RESET")
    end
    gy = Heading("Progress", 16, 437, 528, true)
    local resetNote = Text(st, "GameFontDisableSmall", "Both ask before they reset anything.", "LEFT"); resetNote:SetWidth(210)
    Place(resetNote, 16, gy + 6, 210, 12, "text", "reset note")
    PageButton("|cffff5555Reset your cats|r", 244, gy, 146, function()
      ConfirmReset("cats", "Reset all nine of your cats?\n\nYour cats are shared by all your characters, so this resets them for every character. Gear, cosmetics, professions, cat levels, abilities, adventures and expeditions go back to the start. TapCoins, quests and achievements are kept.\n\nLevel-up TapCoins and level chests are paid once per class for your account, so your cats get them again only above the highest level your account already reached with that class.\n\nYour UI will reload.")
    end, "Reset your cats", "Start all nine cats over, on every character. TapCoins, quests and achievements are kept. Level-up rewards come again only above the highest level your account reached with each class.")
    PageButton("|cffff5555Reset ALL progress|r", 398, gy, 146, function()
      ConfirmReset("all", "Reset ALL TapCatForever progress on EVERY character?\n\nEverything goes back to level 1: TapCoins, gear, cosmetics, professions, renown, quests and achievements. Your settings and your Cat family are kept.\n\nThis cannot be undone. Your UI will reload.")
    end, "Reset ALL progress", "Start over on every character. Your settings are kept. This cannot be undone.")

    function win:RefreshSettings()
      local testOn = TCF:TestModeOn()
      testBox:SetShown(testOn)
      local note = "|cffffd100Play with friends:|r your taps count 20% more with one friend who has TapCatForever, and 10% more for each friend after that, up to +50% with a full party."
      local friends = TCF.PartyCount and TCF:PartyCount() or 0
      if friends > 0 then note = note .. string.format(" |cff66ff66Now: +%d%%.|r", floor((TCF:PartyTapMult() - 1) * 100 + 0.5)) end
      partyNote:SetText(note)
      partyNote:SetShown(not testOn)
      partyCB:SetShown(not testOn)
      win.partySideButton:SetShown(not testOn)
      win.partySideButton:SetText(ui.partySide == "left" and "On the left" or "On the right")
      faceCB:SetShown(not testOn)
      help:SetShown(not testOn)
      mmB:SetText(ui.minimap.hide and "Show minimap icon" or "Hide minimap icon")
      for _, cb in ipairs(checks) do cb:SetChecked(ui[cb.key] and true or false) end
      shareCB:SetChecked(ui.shareDev and true or false)
      scaleS.Sync(); alphaS.Sync(); textS.Sync(); gapS.Sync()
    end
  end

  ------------------------------------------------ refresh
  function win:RefreshLight()
    local db = TCF.db
    -- (1.6.2) up to 999,999 in full, then short (1.25M), so the header's buttons always have room
    local c = TCF:ShownCoins()
    coins:SetText(c < 1e6 and coinStr(c, 18) or ("|T" .. ART .. "ui_coin:18:18|t " .. TCF.FormatBig(c)))
    local nChests = TCF:ChestCount()
    bagCount:SetText(nChests > 0 and nChests or "")
    bagIcon:SetDesaturated(nChests == 0)
    if nChests == 0 then db.chestGlow = nil end
    bagGlow:SetShown(db.chestGlow and true or false)
    local cd = TCF:CD()
    lvl:SetText(string.format("Level %d  |cffbbbbbb%s|r", cd.level, TCF:GetTitle()))
    -- (1.9.1) a long title steps down a font size, so the pencil after it stays in the column; (1.9.2)
    -- only when it would not fit at the normal size (the pencil is far smaller than the old button)
    TCF.UI.FitTitleLine(lvl, string.format("Level %d  %s", cd.level, TCF:GetTitle()))
    local need = TCF.XPForLevel(cd.level)
    xp:SetMinMaxValues(0, need); xp:SetValue(cd.xp)
    if TCF:IsMaxLevel() then xpText:SetText("Max level")   -- the cap: a full bar, no more XP
    else xpText:SetText(TCF.Commas(cd.xp) .. " / " .. TCF.Commas(need)) end
    local n, total = TCF:CountOwned()
    local cs = TCF:CombatStats()
    local nGear = 0
    for _ in pairs(TCF:Bag()) do nGear = nGear + 1 end
    -- (every count with commas past 999: Power 1,158, Cosmetics 25 / 1,174)
    local C = function(v) return TCF.Commas(floor(tonumber(v) or 0)) end
    statLines:SetText(string.format(
      "|cffffd100Power %s|r   DPS |cffffffff%s|r   Health |cffffffff%s|r\nArmor |cffffffff%s|r   Crit |cffffffff%.1f%%|r   Item level |cffffffff%s|r\nGear owned: |cffffffff%s|r   Cosmetics: |cffffffff%s / %s|r\nLifetime taps: |cffffffff%s|r\nTapCoins earned: |cffffffff%s|r\nDaily streak: |cffffffff%s|r (best %s)",
      C(cs.power), C(cs.dps), C(cs.hp), C(cs.armor), cs.crit, C(cs.ilvl), C(nGear), C(n), C(total),
      TCF.Commas(db.taps), TCF.Commas(db.coinsEarned), C(db.daily.streak), C(db.daily.best)))
    if self.tab == TAB_ACH then self:RefreshAchievements()
    elseif self.tab == TAB_QUESTS then self:RefreshQuests()
    elseif pageRefresh[self:PageIndex()] and not (self.Takeover and self:Takeover()) then pageRefresh[self:PageIndex()](true) end   -- (a takeover covers the page)
    local ready = TCF:QuestsReady()
    tabs[TAB_QUESTS]:SetText(ready > 0 and ("Quests |cff20ff20(" .. ready .. ")|r") or "Quests")
    -- (1.9.2) the Adventure tab's two counts: ranks and abilities ready to train (Train all's count) on
    -- the Abilities button, expeditions home to claim or a party invite waiting on the Expeditions button,
    -- and both added up on the Adventure tab (its tooltip says which is which)
    local abil, exp = TCF:AdventureCounts()
    tabs[TAB_ADVENTURE]:SetText(TCF.AdventureTabLabel(abil + exp))
    viewBtns[TAB_ABILITIES]:SetCount(abil)
    viewBtns[TAB_EXPEDITIONS]:SetCount(exp)
    syncViewBar()
  end

  function win:Refresh()
    local cl = TCF.CLASS_BY_KEY[TCF.db.class]
    className:SetText(cl.name)
    className:SetTextColor(cl.color[1], cl.color[2], cl.color[3])
    for i, b in ipairs(classBtns) do b.sel:SetShown(TCF.CLASSES[i].key == TCF.db.class) end
    TCF.UI.HideTryOn(self)   -- the cat's look, with any items shift-clicked on
    self:RefreshPurr()
    for _, b in ipairs(dollBtns) do b:Update() end
    if self.RefreshCompanion then self:RefreshCompanion() end
    for i, b in ipairs(classBtns) do b.away:SetShown(TCF:IsOnExpedition(TCF.CLASSES[i].key) and true or false) end
    if self.tab == TAB_WARDROBE then self:RefreshWardrobe()
    elseif self.tab == TAB_SETTINGS then self:RefreshSettings()
    elseif pageRefresh[self:PageIndex()] and not (self.Takeover and self:Takeover()) then pageRefresh[self:PageIndex()](false) end   -- (a takeover covers the page)
    self:RefreshLight()
  end

  -- window size, character pane and compact layout (UI_Window.lua)
  win.parts = { W = W, H = H, title = title, ver = ver, close = close, coins = coins, bagBtn = bagBtn, bagLabel = bagLabel,
                compBtn = compBtn, left = left, right = right, pages = pages, iconTabs = ICON_TABS,
                stage = stage, previewClear = clearPv }   -- (1.9.2) where the cat is (win:CatSpot, UI_Window.lua)
  -- (the look's own parts of the character column: its stage, XP bar and stat lines; Skin.lua)
  win.parts.stageBg, win.parts.xp, win.parts.xpText, win.parts.statLines = stageBg, xp, xpText, statLines
  if S.WindowFrame then S.WindowFrame(win) end
  if TCF.UI.SetupWindowLayout then TCF.UI.SetupWindowLayout(win) end
  if S.WindowReady then S.WindowReady(win) end
  win:SetScript("OnShow", function(s)
    s:Refresh(); if s.ShowPurrHint then s:ShowPurrHint() end
    if TCF.PlaceCompendium then TCF:PlaceCompendium("window") end
  end)
  SelectTab(TAB_ADVENTURE)
end

---------------------------------------------------------------- class icons
-- Modern clients (WoW: Forever / Midnight) ship class icons as atlases.
function TCF.SetClassIcon(t, key)
  local atlas = "classicon-" .. key:lower()
  if t.SetAtlas and C_Texture and C_Texture.GetAtlasInfo and C_Texture.GetAtlasInfo(atlas) then
    t:SetAtlas(atlas)
    return
  end
  t:SetTexture("Interface\\TargetingFrame\\UI-Classes-Circles")
  local tc = CLASS_ICON_TCOORDS and CLASS_ICON_TCOORDS[key]
  if tc then t:SetTexCoord(unpack(tc)) end
end

---------------------------------------------------------------- game options panel (Esc > Options > AddOns)
function TCF:RegisterSettingsPanel()
  if self.settingsCategory or not (Settings and Settings.RegisterCanvasLayoutCategory and Settings.RegisterAddOnCategory) then return end
  local panel = CreateFrame("Frame")
  panel:Hide()
  local title = Text(panel, "GameFontNormalHuge", "|cffffb84dTapCat|r|cffffffffForever|r")
  title:SetPoint("TOPLEFT", 16, -16)
  local desc = Text(panel, "GameFontHighlight", nil, "LEFT")
  desc:SetPoint("TOPLEFT", title, "BOTTOMLEFT", 0, -10); desc:SetWidth(560)
  desc:SetText("Your tapping cat companion. The wardrobe, shop, achievements and all settings live in the TapCatForever window.\n\nRight-click the cat, click the minimap button, or type /tapcat to open it.")
  local open = Button(panel, "Open TapCatForever", 180, 26, function()
    if SettingsPanel and SettingsPanel.Close then pcall(SettingsPanel.Close, SettingsPanel, true) end
    if not TCF.window or not TCF.window:IsShown() then TCF:ToggleWindow() end
  end)
  open:SetPoint("TOPLEFT", desc, "BOTTOMLEFT", 0, -16)
  local ok, category = pcall(Settings.RegisterCanvasLayoutCategory, panel, "TapCatForever")
  if ok and category then
    pcall(Settings.RegisterAddOnCategory, category)
    self.settingsCategory = category
  end
end

---------------------------------------------------------------- minimap button
function TCF:CreateMinimapButton()
  if not Minimap then return end
  local b = CreateFrame("Button", "TapCatForeverMinimapButton", Minimap)
  b:SetSize(31, 31); b:SetFrameStrata("MEDIUM"); b:SetFrameLevel(8)
  b:RegisterForClicks("LeftButtonUp", "RightButtonUp"); b:RegisterForDrag("LeftButton")
  local bg = b:CreateTexture(nil, "BACKGROUND"); bg:SetSize(20, 20); bg:SetPoint("CENTER")
  bg:SetTexture("Interface\\Minimap\\UI-Minimap-Background")
  local fur = b:CreateTexture(nil, "ARTWORK", nil, 0); fur:SetSize(20, 20); fur:SetPoint("CENTER", 0, 1)
  fur:SetTexture(ART .. "cat_fur", nil, nil, "NEAREST"); fur:SetTexCoord(0.2, 0.8, 0.1, 0.7)
  local face = b:CreateTexture(nil, "ARTWORK", nil, 1); face:SetAllPoints(fur)
  face:SetTexture(ART .. "face_happy", nil, nil, "NEAREST"); face:SetTexCoord(0.2, 0.8, 0.1, 0.7)
  b.fur = fur
  local border = b:CreateTexture(nil, "OVERLAY"); border:SetSize(53, 53); border:SetPoint("TOPLEFT")
  border:SetTexture("Interface\\Minimap\\MiniMap-TrackingBorder")
  b:SetHighlightTexture("Interface\\Minimap\\UI-Minimap-ZoomButton-Highlight")
  self.minimapButton = b

  local function place()
    local a = math.rad(TCF.db.ui.minimap.angle)
    local r = (Minimap:GetWidth() / 2) + 10
    b:ClearAllPoints(); b:SetPoint("CENTER", Minimap, "CENTER", math.cos(a) * r, math.sin(a) * r)
  end
  b:SetScript("OnDragStart", function(s)
    s:SetScript("OnUpdate", function()
      local mx, my = Minimap:GetCenter()
      local cx, cy = GetCursorPosition()
      local sc = Minimap:GetEffectiveScale()
      TCF.db.ui.minimap.angle = math.deg(math.atan2(cy / sc - my, cx / sc - mx))
      place()
    end)
  end)
  b:SetScript("OnDragStop", function(s) s:SetScript("OnUpdate", nil) end)
  b:SetScript("OnClick", function(_, button)
    if button == "RightButton" then
      TCF.db.ui.shown = not TCF.db.ui.shown; TCF.hud:ApplySettings()
      if TCF.window and TCF.window:IsShown() then TCF.window:RefreshSettings() end
    elseif IsShiftKeyDown and IsShiftKeyDown() and TCF.ToggleCompendium then
      TCF:ToggleCompendium()
    else
      TCF:ToggleWindow()
    end
  end)
  Tip(b, function(tt)
    tt:AddLine("TapCatForever", 1, 0.72, 0.3)
    tt:AddLine(string.format("Level %d  |  %s TapCoins", TCF:CD().level, TCF.Commas(TCF:ShownCoins())), 1, 1, 1)
    tt:AddLine("Left-click: open window", 0.8, 0.8, 0.8)
    tt:AddLine("Shift-click: Compendium", 0.8, 0.8, 0.8)
    tt:AddLine("Right-click: show / hide cat", 0.8, 0.8, 0.8)
    tt:AddLine("Drag: move this button", 0.8, 0.8, 0.8)
  end)
  place()
  self:UpdateMinimapButton()
end

function TCF:UpdateMinimapButton()
  local b = self.minimapButton
  if not b then return end
  b:SetShown(not self.db.ui.minimap.hide)
  local fur = TCF.ITEMS[self.db.look.skin or ""] or TCF.ITEMS[self.db.look.fur]   -- (1.7.4) the skin's colour
  if fur and fur.c1 then b.fur:SetVertexColor(fur.c1[1], fur.c1[2], fur.c1[3]) end
end

---------------------------------------------------------------- loot reveal box
-- Pops up above everything (including the main window) and shows what you got.
local revealQueue = {}

function TCF:CreateLootReveal()
  local f = CreateFrame("Frame", "TapCatForeverLootReveal", UIParent, BT)
  f:SetSize(470, 360); f:SetPoint("CENTER", 0, 60)  -- wide enough for Open another, Equip, OK to all and OK side by side
  f:SetFrameStrata("FULLSCREEN_DIALOG"); f:SetToplevel(true)
  f:EnableMouse(true); f:SetMovable(true); f:RegisterForDrag("LeftButton")
  f:SetScript("OnDragStart", f.StartMoving); f:SetScript("OnDragStop", f.StopMovingOrSizing)
  if f.SetBackdrop then f:SetBackdrop(BACKDROP_DIALOG) end
  f:Hide()
  tinsert(UISpecialFrames, "TapCatForeverLootReveal")

  f.title = Text(f, "GameFontNormalLarge"); f.title:SetPoint("TOP", 0, -20)
  local stage = CreateFrame("Frame", nil, f); stage:SetSize(120, 120); stage:SetPoint("TOP", 0, -48)
  f.rays = stage:CreateTexture(nil, "BACKGROUND"); f.rays:SetSize(190, 190); f.rays:SetPoint("CENTER")
  f.rays:SetTexture(ART .. "fx_rays"); f.rays:SetBlendMode("ADD")
  -- Legendary gear: a second, gold ray layer turning the other way and a soft pulsing glow
  f.legendRays = stage:CreateTexture(nil, "BACKGROUND", nil, 1); f.legendRays:SetSize(230, 230); f.legendRays:SetPoint("CENTER")
  f.legendRays:SetTexture(ART .. "fx_rays"); f.legendRays:SetBlendMode("ADD"); f.legendRays:SetVertexColor(1, 0.75, 0.2)
  f.legendRays:Hide()
  f.legendGlow = stage:CreateTexture(nil, "BORDER"); f.legendGlow:SetSize(150, 150); f.legendGlow:SetPoint("CENTER")
  f.legendGlow:SetTexture("Interface\\Buttons\\CheckButtonHilight"); f.legendGlow:SetBlendMode("ADD"); f.legendGlow:SetVertexColor(1, 0.5, 0)
  f.legendGlow:Hide()
  f.box = CreateFrame("Frame", nil, stage, BT); f.box:SetSize(104, 104); f.box:SetPoint("CENTER")
  if f.box.SetBackdrop then f.box:SetBackdrop(BACKDROP_PANEL); f.box:SetBackdropColor(0.04, 0.04, 0.07, 1) end
  f.pic = ItemPicture(f.box, 94); f.pic:SetPoint("CENTER")
  f.gearIcon = f.box:CreateTexture(nil, "ARTWORK"); f.gearIcon:SetPoint("TOPLEFT", 8, -8); f.gearIcon:SetPoint("BOTTOMRIGHT", -8, 8)
  f.gearIcon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  f.box:EnableMouse(true)
  f.box:SetScript("OnEnter", function(self)
    if not f.item then return end
    GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
    if f.isGear then TCF:GearTooltip(GameTooltip, f.item) else TCF:ItemTooltip(GameTooltip, f.item) end
    GameTooltip:Show()
  end)
  f.box:SetScript("OnLeave", function() GameTooltip:Hide() end)
  f.icon = f:CreateTexture(nil, "ARTWORK"); f.icon:SetSize(22, 22)
  f.name = Text(f, "GameFontNormalLarge"); f.name:SetPoint("TOP", stage, "BOTTOM", 12, -10); f.name:SetWidth(270)
  f.icon:SetPoint("RIGHT", f.name, "LEFT", 0, 0)
  f.kind = Text(f, "GameFontHighlight"); f.kind:SetPoint("TOP", f.name, "BOTTOM", -12, -4)
  f.status = Text(f, "GameFontNormal"); f.status:SetPoint("TOP", f.kind, "BOTTOM", 0, -6); f.status:SetWidth(430)
  -- TapCoins that came with a chest (TCF.chestCoins while it opens): one plain line, nothing more
  f.coins = Text(f, "GameFontNormal"); f.coins:SetPoint("TOP", f.status, "BOTTOM", 0, -4)
  f.ok = Button(f, "OK", 80, 24, function() f:Next() end); f.ok:SetPoint("BOTTOMRIGHT", -18, 16)
  -- drops waiting behind this one
  f.queueLabel = Text(f, "GameFontDisableSmall", nil, "LEFT"); f.queueLabel:SetPoint("BOTTOMLEFT", 22, 76)
  f.queueIcons = {}
  for i = 1, 8 do
    local q = CreateFrame("Frame", nil, f, BT); q:SetSize(30, 30); q:SetPoint("BOTTOMLEFT", 20 + (i - 1) * 34, 44)
    if q.SetBackdrop then q:SetBackdrop(BACKDROP_PANEL) end
    q.tex = q:CreateTexture(nil, "ARTWORK"); q.tex:SetPoint("TOPLEFT", 4, -4); q.tex:SetPoint("BOTTOMRIGHT", -4, 4)
    q.tex:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    q:Hide()
    f.queueIcons[i] = q
  end
  f.more = Text(f, "GameFontHighlightSmall", nil, "LEFT"); f.more:SetPoint("LEFT", f.queueIcons[8], "RIGHT", 6, 0)
  f.okAll = Button(f, "OK to all", 90, 24, function() f:Next(true) end)
  f.okAll:SetPoint("RIGHT", f.ok, "LEFT", -6, 0)
  Tip(f.okAll, function(tt) tt:AddLine("OK to all", 1, 0.82, 0); tt:AddLine("Close this and everything waiting behind it. All of it is already in your inventory.", 1, 1, 1, true) end)
  f.equip = Button(f, "Equip", 90, 24, function()
    if f.item then
      if f.isGear then TCF:EquipGear(f.item.id) else TCF:Equip(f.item) end
      TCF:PlaySound("click")
    end
    f:Next()
  end)
  f.equip:SetPoint("RIGHT", f.okAll, "LEFT", -6, 0)
  f.again = Button(f, "Open another", 110, 24, function()
    local key = f.chestKey
    f:Next(true)
    -- the box is hidden for the reel, so tell the pop-up gate this open came from a click here
    if key then
      TCF.forceReveal = true
      local ok, err = pcall(TCF.OpenChest, TCF, key, true)
      TCF.forceReveal = nil   -- always cleared, even if opening failed
      if not ok then error(err, 0) end
    end
  end)
  f.again:SetPoint("BOTTOMLEFT", 18, 16)
  function f:UpdateQueue()
    local waiting = #revealQueue - 1
    self.okAll:SetShown(waiting > 0)
    self.queueLabel:SetText(waiting > 0 and ("Also found (" .. waiting .. " more):") or "")
    for i, q in ipairs(self.queueIcons) do
      local e = revealQueue[i + 1]
      if e then
        local it, isGear = e[1], e[6]
        q.tex:SetTexture(TCF.Icon(it.icon))
        local col = TCF.RARITY[isGear and it.q or it.rarity].color
        if q.SetBackdropBorderColor then q:SetBackdropBorderColor(col[1], col[2], col[3], 1) end
        q:Show()
      else q:Hide() end
    end
    self.more:SetText(waiting > 8 and ("+" .. (waiting - 8)) or "")
  end

  local t = 0
  f:SetScript("OnUpdate", function(_, e)
    t = t + e
    f.rays:SetRotation(t * 0.6)
    if f.legendary then
      f.legendRays:SetRotation(-t * 0.35)
      local pulse = 0.5 + 0.5 * math.sin(t * 3)
      f.legendRays:SetAlpha(0.45 + 0.35 * pulse)
      f.legendGlow:SetAlpha(0.35 + 0.45 * pulse)
    end
    local pop = math.min(1, (f.age or 1) / 0.25)
    f.age = (f.age or 0) + e
    f.box:SetScale(0.6 + 0.4 * pop)
  end)

  function f:Show1(entry)
    local it, isNew, salvage, title, chestKey, isGear, coins = unpack(entry, 1, 7)
    self.item, self.chestKey, self.isGear = it, chestKey, isGear
    self.coins:SetText(TCF.ChestCoinsText(coins) or "")
    if isGear then self:ShowGear(it, isNew, title, chestKey); self:UpdateQueue(); return end
    self.pic:Show(); self.gearIcon:Hide()
    self:SetLegendary(false)
    local col = TCF.RARITY[it.rarity].color
    self.title:SetText(title or "Loot")
    self.rays:SetVertexColor(col[1], col[2], col[3]); self.rays:SetAlpha(it.rarity >= 3 and 0.9 or 0.45)
    if self.box.SetBackdropBorderColor then self.box:SetBackdropBorderColor(col[1], col[2], col[3], 1) end
    self.pic:SetItem(it, false)
    self.icon:SetTexture(TCF.Icon(it.icon))
    self.name:SetText(it.name); self.name:SetTextColor(col[1], col[2], col[3])
    local cl = it.class and TCF.CLASS_BY_KEY[it.class]
    self.kind:SetText("|cffd28cffCOSMETIC|r  " .. TCF.RARITY[it.rarity].name .. " " .. TCF.SLOT_BY_KEY[it.slot].name .. "  |cffaaaaaa" .. (cl and cl.name or "Any class") .. "|r")
    local note = "\n|cffd28cffAppearance only, no stats. Wear it from the Appearance tab.|r"
    if isNew then self.status:SetText("|cff20ff20New: added to your collection|r" .. note)
    else self.status:SetText(string.format("|cffaaaaaaDuplicate: salvaged for|r %s", coinStr(salvage, 14)) .. note) end
    local canEquip = TCF.db.owned[it.id] and TCF:CanEquip(it) and not TCF:IsEquipped(it)
    self.equip:SetShown(canEquip and true or false)
    local left = chestKey and (TCF.db.keys[chestKey] or 0) or 0
    self.again:SetShown(left > 0)
    self.again:SetText("Open another (" .. left .. ")")
    self.age = 0
    self:Show()
    self:UpdateQueue()
    if it.rarity >= 4 then TCF:PlaySound("rare") end
  end

  -- the little celebration for real Legendary gear
  function f:SetLegendary(on)
    self.legendary = on
    self.legendRays:SetShown(on)
    self.legendGlow:SetShown(on)
  end

  function f:ShowGear(it, isNew, title, chestKey)
    local col = TCF.RARITY[it.q].color
    self:SetLegendary(it.q >= 5)
    self.title:SetText(title or "Loot")
    self.rays:SetVertexColor(col[1], col[2], col[3]); self.rays:SetAlpha(it.q >= 3 and 0.9 or 0.45)
    if self.box.SetBackdropBorderColor then self.box:SetBackdropBorderColor(col[1], col[2], col[3], 1) end
    self.pic:Hide(); self.gearIcon:Show(); self.gearIcon:SetTexture(TCF.Icon(it.icon))
    self.icon:SetTexture(nil)
    self.name:SetText(it.name); self.name:SetTextColor(col[1], col[2], col[3])
    self.kind:SetText(string.format("|cff40ff40GEAR|r  %s %s %s  |cffffd100Item Level %d|r", TCF.RARITY[it.q].name, TCF.ITEM_TYPE_NAMES[it.sub] or "", TCF.ITEM_SLOT_NAMES[it.slot] or "", it.ilvl))
    local d = TCF.GearUpgrade and TCF:GearUpgrade(it)
    local status = isNew and "|cff20ff20New gear|r" or ("|cffaaaaaaAnother copy (you have " .. (TCF:Bag()[it.id] or 1) .. ")|r")
    if d and d > 0 then status = status .. "  |cff20ff20Upgrade: +" .. d .. " Power|r"
    elseif d and d < 0 then status = status .. "  |cffff4040" .. d .. " Power if worn|r"
    elseif d then status = status .. "  |cffaaaaaaSame Power as what you wear|r" end
    if not TCF:GearUsable(it, TCF.db.class) then status = status .. "\n|cffff8040Your current class can't use it.|r" end
    if it.q >= 5 then
      status = (it.friend and string.format("|cffff8000A one of a kind Legendary, named for %s. Very few cats ever find one.|r\n", it.friend)
        or "|cffff8000A real Legendary. Very few cats ever find one.|r\n") .. status
    end
    self.status:SetText(status)
    local canEquip = TCF:CanEquipGear(it, TCF.db.class)
    self.equip:SetShown(canEquip and true or false)
    local left = chestKey and (TCF.db.keys[chestKey] or 0) or 0
    self.again:SetShown(left > 0)
    self.again:SetText("Open another (" .. left .. ")")
    self.age = 0
    self:Show()
    if it.q >= 5 then TCF:PlaySound("legendary") elseif it.q >= 4 then TCF:PlaySound("rare") end
  end

  function f:Next(skipQueue)
    table.remove(revealQueue, 1)
    if not skipQueue and revealQueue[1] then self:Show1(revealQueue[1]) else self:Hide() end
  end
  -- Show a fresh chest reward right away in place of the item on show (already in your bags),
  -- keeping anything else that is waiting. Used when you open a chest while the box is up.
  function f:ShowFront(entry)
    if not self:IsShown() or not revealQueue[1] then return (TCF.ShowLootRevealDirect or TCF.ShowLootReveal)(TCF, unpack(entry, 1, 7)) end
    revealQueue[1] = entry
    self:Show1(entry)
  end
  f:SetScript("OnHide", function() wipe(revealQueue) end)
  self.lootReveal = f
  return f
end

-- "+12 TapCoins" for TapCoins found in a chest, or nil for none
function TCF.ChestCoinsText(coins)
  coins = tonumber(coins)
  if not coins or coins < 1 then return nil end
  return "+" .. TCF.Commas(coins) .. " TapCoins"
end

-- coins: TapCoins that came with this chest (ChestReel.lua passes them on), or nil
function TCF:ShowLootReveal(it, isNew, salvage, title, chestKey, isGear, coins)
  local f = self.lootReveal or self:CreateLootReveal()
  if not f:IsShown() then wipe(revealQueue) end
  table.insert(revealQueue, { it, isNew, salvage, title, chestKey, isGear, coins })
  if #revealQueue == 1 then f:Show1(revealQueue[1]) else f:UpdateQueue() end
end

---------------------------------------------------------------- Treasure Bag (unopened chests)
-- Where each chest comes from (one short line in the Treasure Bag; the Shop's Bag tooltip
-- lists CHEST_SOURCES).
TCF.CHEST_BAG_TEXT = {
  pouch = "before the Darkmoon Faire (it no longer drops). Trade them for Prize Tickets or Bundle them into Strongboxes", strong = "Weekly quest tiers 1 and 2, levels, zone clears, every 5th Adventure drop, the Faire Week punch card",
  heroic = "Every 20 levels, the weekly quest's tier 3, raid expeditions", dungeon = "Adventure dungeons, expeditions",
  raid = "Real WoW raid bosses (each one once a week), Adventure raids, raid expeditions",
}
TCF.CHEST_SOURCES = {
  "Cat Treat Pouch: no longer drops or sells (Prize Tickets instead). Old ones still open, and Silas Darkmoon trades or bundles them.",
  "Adventurer's Strongbox: the weekly quest's tiers 1 and 2, the Faire Week punch card's 4th stamp, every 5 class levels, first clears of open-world zones in Adventure, every 5th drop on the Adventure fighting clock, dungeon expeditions.",
  "Heroic Cache: every 20 class levels, the weekly quest's tier 3, raid expeditions.",
  "Dungeon Chest: finishing a dungeon in Adventure (always the first time, then a chance on later clears that grows with dungeon fighting), dungeon expeditions. Never sold.",
  "Raider's Hoard: every raid boss you defeat in real WoW (once a week for each boss, on each character), raid bosses and first raid clears in Adventure, raid expeditions. Never sold.",
}

-- A chest's odds per opening (TCF:ChestOdds), for the Shop and Treasure Bag tooltips.
-- level: a chest's level stamp (Treasure Bag rows); its odds and gear are for that level.
function TCF:ChestOddsTooltip(tt, ch, shop, level)
  tt:AddLine(ch.name, 1, 0.82, 0)
  if level then tt:AddLine("Holds gear for about level " .. level .. ".", 1, 1, 1, true) end
  for _, o in ipairs(self:ChestOdds(ch, level)) do
    tt:AddDoubleLine("|c" .. o[3] .. o[1] .. "|r", TCF.OddsText(o[2]), 1, 1, 1, 1, 1, 1)
  end
  if ch.raidLoot then
    local first
    for _, t in ipairs(TCF.TIERS or {}) do if t.raid and not t.advHidden then first = t.name; break end end
    tt:AddLine("Epic loot from the bosses of the raids your cat has reached in Adventure" .. (first and (" (" .. first .. " until it reaches one)") or "") .. ".", 0.8, 0.8, 0.8, true)
  elseif ch.dungeonLoot then
    local first
    for _, t in ipairs(TCF.TIERS or {}) do if TCF.IsDungeonTier(t) and not t.advHidden then first = t.name; break end end
    tt:AddLine("Loot from the bosses of the dungeons your cat has reached in Adventure" .. (first and (" (" .. first .. " until it reaches one)") or "") .. ", close to your cat's level and for its class.", 0.8, 0.8, 0.8, true)
    tt:AddLine("When those dungeons have no gear of the rolled quality near its level, you get gear of that quality for its level instead.", 0.7, 0.7, 0.7, true)
  else
    tt:AddLine("Gear is for your cat's class and level.", 0.8, 0.8, 0.8, true)
  end
  if (ch.legendary or 0) > 0 then
    tt:AddLine("Legendary: a real Legendary item your class can use.", 0.8, 0.8, 0.8, true)
  end
  if shop and not ch.gearOnly then tt:AddLine("Duplicate cosmetics are salvaged into TapCoins.", 0.7, 0.7, 0.7, true) end
end

-- TCF:CreateBag and TCF:OpenAllChests: TreasureBag.lua (one bag per class cat, chests stamped with a level)
function TCF:ToggleBag()
  local f = self.bag or self:CreateBag()
  if f:IsShown() then f:Hide() else f:Show() end
  -- (1.9.1) the bag was looked in: the Treasure Bag button stops glowing
  if f:IsShown() and self.db then self.db.chestGlow = nil; if self.window and self.window:IsShown() then self.window:RefreshLight() end end
end
