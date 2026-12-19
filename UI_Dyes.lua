-- TapCatForever: the Dye Vat window (1.7.17). Rules and data are in Dyes.lua; this file draws them.
-- Pick a slot along the top, a main colour (and a trim colour with the Two-Tone Vat), see it on the
-- cat on the left, then Apply (uses the dyes) or Wash out (free). The vats are bought at the bottom.
-- Opened by the Dyes button on the Appearance tab and the Dyes button in the Shop.
local ADDON, TCF = ...
local floor, min, max = math.floor, math.min, math.max

local COLS, CELL, STEP = 11, 32, 34
-- (1.9.0) the window grows a little when the dyes need a third row in each colour grid
local ROWS = math.max(2, math.ceil(#(TCF.DYES or {}) / COLS))
local W, H = 620, 470 + (ROWS - 2) * 2 * STEP
local GRID = ROWS * STEP - 2

local function itemName(it)
  if type(it) ~= "table" then return nil end
  local q = it.rarity or it.q
  local r = q and TCF.RARITY[q]
  return r and ("|c" .. r.hex .. (it.name or "?") .. "|r") or (it.name or "?")
end

-- one colour cell: the dye's icon, a strip of its colour and how many you have
local function DyeCell(f, parent, which)
  local U = TCF.UI
  local b = CreateFrame("Button", nil, parent, U.BT)
  b:SetSize(CELL, CELL)
  if b.SetBackdrop then b:SetBackdrop(U.BACKDROP_PANEL) end
  b.icon = b:CreateTexture(nil, "ARTWORK"); b.icon:SetPoint("TOPLEFT", 4, -4); b.icon:SetPoint("BOTTOMRIGHT", -4, 9)
  b.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
  b.strip = b:CreateTexture(nil, "ARTWORK", nil, 2); b.strip:SetPoint("BOTTOMLEFT", 4, 4); b.strip:SetPoint("BOTTOMRIGHT", -4, 4)
  b.strip:SetHeight(5)
  b.count = b:CreateFontString(nil, "OVERLAY", "NumberFontNormalSmall"); b.count:SetPoint("TOPRIGHT", -2, -2)
  b.sel = b:CreateTexture(nil, "OVERLAY"); b.sel:SetAllPoints()
  b.sel:SetTexture("Interface\\Buttons\\CheckButtonHilight"); b.sel:SetBlendMode("ADD"); b.sel:Hide()
  b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
  b:SetScript("OnEnter", function(s)
    if not s.dye then return end
    GameTooltip:SetOwner(s, "ANCHOR_RIGHT")
    TCF:DyeTooltip(GameTooltip, s.dye)
    if s.enabled then GameTooltip:AddLine(which == 1 and "Click to pick it as the main colour." or "Click to pick it as the trim colour.", 0, 1, 0, true) end
    GameTooltip:Show()
    if s.enabled then
      if which == 1 then f:Preview(s.dye, f.sel2) else f:Preview(f.sel1 or s.dye, s.dye) end
    end
  end)
  b:SetScript("OnLeave", function() GameTooltip:Hide(); f:Preview(f.sel1, f.sel2) end)
  b:SetScript("OnClick", function(s)
    if not (s.dye and s.enabled) then return end
    if which == 1 then f.sel1 = s.dye else f.sel2 = (f.sel2 == s.dye) and nil or s.dye end
    TCF:PlaySound("click")
    f:Refresh()
  end)
  function b:SetDye(d, have, enabled, selected)
    self.dye, self.enabled = d, enabled
    self.icon:SetTexture(TCF.Icon(d.icon))
    self.icon:SetDesaturated(have <= 0 or not enabled)
    self.icon:SetAlpha((have > 0 and enabled) and 1 or 0.45)
    local c = d.color
    self.strip:SetColorTexture(c[1], c[2], c[3], enabled and 1 or 0.4)
    self.count:SetText(have > 0 and (have > 999 and "999+" or tostring(have)) or "")
    self.sel:SetShown(selected and true or false)
    if self.SetBackdropBorderColor then
      local r = TCF.RARITY[d.rarity].color
      self:SetBackdropBorderColor(r[1], r[2], r[3], enabled and 1 or 0.35)
      self:SetBackdropColor(0.05, 0.05, 0.08, 0.95)
    end
  end
  return b
end

function TCF:CreateDyeVatWindow()
  local U = TCF.UI
  local Text, Button, Panel, Tip = U.Text, U.Button, U.Panel, U.Tip
  local f = CreateFrame("Frame", "TapCatForeverDyeVat", UIParent, U.BT)
  f:SetSize(W, H); f:SetPoint("CENTER", 0, 30)
  f:SetFrameStrata("DIALOG"); f:SetToplevel(true)
  f:EnableMouse(true); f:SetMovable(true); f:RegisterForDrag("LeftButton")
  f:SetScript("OnDragStart", f.StartMoving); f:SetScript("OnDragStop", f.StopMovingOrSizing)
  if f.SetBackdrop then f:SetBackdrop(U.BACKDROP_DIALOG) end
  f:Hide()
  if UISpecialFrames then tinsert(UISpecialFrames, "TapCatForeverDyeVat") end
  f.title = Text(f, "GameFontNormalLarge", "Dye Vat"); f.title:SetPoint("TOP", 0, -18)
  local close = CreateFrame("Button", nil, f, "UIPanelCloseButton"); close:SetPoint("TOPRIGHT", -6, -6)
  f.sub = Text(f, "GameFontHighlightSmall", nil, "CENTER"); f.sub:SetPoint("TOP", f.title, "BOTTOM", 0, -6); f.sub:SetWidth(W - 60)

  -- the slots along the top
  f.slotBtns = {}
  local slots = {}
  for _, k in ipairs(TCF.DYE_SLOTS) do if TCF.SLOT_BY_KEY[k] then slots[#slots + 1] = k end end
  local x0 = floor((W - (#slots * 40 - 4)) / 2)
  for i, key in ipairs(slots) do
    local s = TCF.SLOT_BY_KEY[key]
    local b = CreateFrame("Button", nil, f)
    b:SetSize(36, 36); b:SetPoint("TOPLEFT", x0 + (i - 1) * 40, -58)
    b.icon = b:CreateTexture(nil, "ARTWORK"); b.icon:SetAllPoints(); b.icon:SetTexture(TCF.Icon(s.icon))
    b.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    b.c1 = b:CreateTexture(nil, "OVERLAY", nil, 1); b.c1:SetPoint("BOTTOMLEFT", 2, 2); b.c1:SetSize(16, 6)
    b.c2 = b:CreateTexture(nil, "OVERLAY", nil, 1); b.c2:SetPoint("BOTTOMRIGHT", -2, 2); b.c2:SetSize(16, 6)
    b.sel = b:CreateTexture(nil, "OVERLAY", nil, 2); b.sel:SetAllPoints()
    b.sel:SetTexture("Interface\\Buttons\\CheckButtonHilight"); b.sel:SetBlendMode("ADD")
    b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    b.key = key
    b:SetScript("OnClick", function() f:SelectSlot(key); TCF:PlaySound("click") end)
    Tip(b, function(tt)
      tt:AddLine(s.name, 1, 0.82, 0)
      local it, hidden = TCF:DyeSlotItem(key)
      if it then tt:AddLine("Shows: " .. itemName(it), 1, 1, 1, true)
      elseif hidden then tt:AddLine("Your skin hides the pattern.", 0.7, 0.7, 0.7, true)
      else tt:AddLine("Your cat shows nothing here yet.", 0.7, 0.7, 0.7, true) end
      local d1, d2 = TCF:SlotDyes(key)
      if d1 then tt:AddLine("Dyed " .. d1.name .. (d2 and (", trim " .. d2.name) or "") .. ".", 0.8, 0.6, 1, true) end
      tt:AddLine("Dyes are saved for this class's cat and colour whatever the slot shows.", 0.7, 0.7, 0.7, true)
    end)
    f.slotBtns[i] = b
  end

  -- the cat, trying the colours on
  local catBox = Panel(f, 196, 236, 0.9); catBox:SetPoint("TOPLEFT", 20, -104)
  f.cat = TCF.CreateCat(catBox, 176, { preview = true })
  -- (1.9.1) feet where they always were (8 px down plus the cat). A look that reaches above the cat's square
  -- (a tall helm, a staff held up) moves it down into the free space over the slot line at the bottom,
  -- and what still doesn't fit is drawn a little smaller, so it all stays in the box
  f.cat.frame:SetPoint("BOTTOM", catBox, "TOP", 0, -8 - 176)
  f.cat.onLook = function(c)
    local oT, _, _, oB = c:Overflow(false)             -- canvas units: at the full 176 px, 176 / 512 px each
    local down = math.max(0, math.min(math.ceil(oT * 176 / 512) - 4, 18 - math.ceil(oB * 176 / 512)))
    c.frame:ClearAllPoints(); c.frame:SetPoint("BOTTOM", catBox, "TOP", 0, -8 - 176 - down)
    c:FitIn("Dyes", 176, { top = 4 + down, left = 6, right = 6, bottom = 18 - down }, "BOTTOM", false)
  end
  f.slotInfo = Text(catBox, "GameFontHighlightSmall", nil, "CENTER"); f.slotInfo:SetPoint("BOTTOM", 0, 10); f.slotInfo:SetWidth(180)

  -- main and trim colours
  local px = 232
  f.label1 = Text(f, "GameFontNormal", "Main colour", "LEFT"); f.label1:SetPoint("TOPLEFT", px, -106)
  f.label2 = Text(f, "GameFontNormal", "Trim colour", "LEFT"); f.label2:SetPoint("TOPLEFT", px, -124 - GRID - 8)
  f.trimNote = Text(f, "GameFontDisableSmall", nil, "LEFT"); f.trimNote:SetPoint("LEFT", f.label2, "RIGHT", 10, 0); f.trimNote:SetWidth(270)
  f.grid1, f.grid2 = {}, {}
  for i, d in ipairs(TCF.DYES) do
    local col, row = (i - 1) % COLS, floor((i - 1) / COLS)
    local a = DyeCell(f, f, 1); a:SetPoint("TOPLEFT", px + col * STEP, -124 - row * STEP); f.grid1[i] = a
    local b = DyeCell(f, f, 2); b:SetPoint("TOPLEFT", px + col * STEP, -124 - GRID - 26 - row * STEP); f.grid2[i] = b
  end
  f.cost = Text(f, "GameFontHighlightSmall", nil, "LEFT"); f.cost:SetPoint("TOPLEFT", px, -124 - 2 * GRID - 34); f.cost:SetWidth(W - px - 24)
  f.apply = Button(f, "Apply dye", 110, 24, function()
    local ok, why = TCF:ApplyDye(f.slot, f.sel1 and f.sel1.key, f.sel2 and f.sel2.key)
    if not ok and why then TCF:Notice(why, "why") end
    f:Refresh()
  end)
  f.apply:SetPoint("TOPLEFT", px, -124 - 2 * GRID - 60)
  Tip(f.apply, function(tt)
    tt:AddLine("Apply dye", 1, 0.82, 0)
    tt:AddLine("Colours the slot and uses up the dyes shown above. Your old colours are gone, so a new look always needs new dye.", 1, 1, 1, true)
    local ok, why = TCF:CanApplyDye(f.slot, f.sel1 and f.sel1.key, f.sel2 and f.sel2.key)
    if not ok and why then tt:AddLine(why, 1, 0.3, 0.3, true) end
  end)
  f.wash = Button(f, "Wash out", 100, 24, function()
    local ok, why = TCF:WashDye(f.slot)
    if not ok and why then TCF:Notice(why, "why") end
    f.sel1, f.sel2 = nil, nil
    f:Refresh()
  end)
  f.wash:SetPoint("LEFT", f.apply, "RIGHT", 8, 0)
  Tip(f.wash, function(tt)
    tt:AddLine("Wash out", 1, 0.82, 0)
    tt:AddLine("Free. The slot shows its own colours again. The dye is not given back.", 1, 1, 1, true)
  end)
  f.reset = Button(f, "Clear pick", 90, 24, function() f.sel1, f.sel2 = nil, nil; f:Refresh() end)
  f.reset:SetPoint("LEFT", f.wash, "RIGHT", 8, 0)
  Tip(f.reset, function(tt)
    tt:AddLine("Clear pick", 1, 0.82, 0)
    tt:AddLine("Forget the colours you picked here. Nothing on your cat changes.", 1, 1, 1, true)
  end)

  -- the vats
  local vat = Panel(f, W - 40, 78, 0.92); vat:SetPoint("BOTTOM", 0, 20)
  vat.icon = vat:CreateTexture(nil, "ARTWORK"); vat.icon:SetSize(44, 44); vat.icon:SetPoint("LEFT", 12, 0)
  vat.name = Text(vat, "GameFontNormal", nil, "LEFT"); vat.name:SetPoint("TOPLEFT", 66, -10); vat.name:SetWidth(360)
  vat.desc = Text(vat, "GameFontHighlightSmall", nil, "LEFT"); vat.desc:SetPoint("TOPLEFT", 66, -28); vat.desc:SetWidth(380)
  vat.desc:SetHeight(42); vat.desc:SetJustifyV("TOP")
  vat.buy = Button(vat, "Buy", 120, 24, function()
    local ok, why = TCF:BuyDyeVat()
    if not ok and why then TCF:Notice(why, "why") end
    f:Refresh()
  end)
  vat.buy:SetPoint("RIGHT", -12, 0)
  Tip(vat.buy, function(tt)
    local nxt = TCF:NextDyeVat()
    if not nxt then tt:AddLine("Every vat is yours", 1, 0.82, 0); return end
    tt:AddLine(nxt.name, 1, 0.82, 0)
    tt:AddLine(nxt.desc, 1, 1, 1, true)
    tt:AddLine(string.format("Costs %s TapCoins, once, for all your cats.", TCF.Commas(nxt.coins)), 1, 0.82, 0, true)
  end)
  f.vat = vat

  ---------------------------------------------------------------- behaviour
  function f:Preview(d1, d2)
    if not self:IsShown() then return end
    TCF.dyePreview = (d1 and self.slot) and { slot = self.slot, d1 = d1, d2 = d2 } or nil
    local ok, look = pcall(TCF.GetAppearance, TCF)
    TCF.dyePreview = nil
    if ok and look then self.cat:ApplyAppearance(look) end
  end

  function f:SelectSlot(key)
    self.slot = key
    self.sel1, self.sel2 = TCF:SlotDyes(key)
    self:Refresh()
  end

  function f:Refresh()
    local lv = TCF:DyeVat()
    local s = TCF:ProfState()
    if not self.slot or not TCF.DYE_SLOT_OK[self.slot] then self.slot = slots[1] end
    local cl = TCF.CLASS_BY_KEY[TCF.db.class]
    local vatName = lv > 0 and TCF.DYE_VATS[lv].name or "no vat yet"
    self.sub:SetText(string.format("%s's cat  |cff888888-|r  Your vat: |cffffd100%s|r  |cff888888-|r  Brew dyes in Herbalism's Crafting list",
      cl and cl.name or "Your", vatName))
    for _, b in ipairs(self.slotBtns) do
      b.sel:SetShown(b.key == self.slot)
      local d1, d2 = TCF:SlotDyes(b.key)
      if d1 then
        local c2 = d2 and d2.color or TCF.DyeShade(d1.color)
        b.c1:SetColorTexture(d1.color[1], d1.color[2], d1.color[3], 1); b.c1:Show()
        b.c2:SetColorTexture(c2[1], c2[2], c2[3], 1); b.c2:Show()
      else b.c1:Hide(); b.c2:Hide() end
      b.icon:SetDesaturated(TCF:DyeSlotItem(b.key) == nil)
    end
    local item, hidden = TCF:DyeSlotItem(self.slot)
    local sl = TCF.SLOT_BY_KEY[self.slot]
    local cur1, cur2 = TCF:SlotDyes(self.slot)
    local lines = { "|cffffd100" .. (sl and sl.name or self.slot) .. "|r: " .. (itemName(item) or (hidden and "|cff888888hidden by your skin|r" or "|cff888888nothing shown|r")) }
    if cur1 then lines[#lines + 1] = "|cffd38cffDyed|r " .. TCF.DyeSwatch(cur1, 10) .. " " .. cur1.name .. (cur2 and (", " .. TCF.DyeSwatch(cur2, 10) .. " " .. cur2.name) or "") end
    self.slotInfo:SetText(table.concat(lines, "\n"))
    -- the colour grids
    local twoTone = lv >= 2
    for i, d in ipairs(TCF.DYES) do
      local have = tonumber(s.mats[d.key]) or 0
      local okSpecial = not d.special or lv >= 3
      self.grid1[i]:SetDye(d, have, lv >= 1 and okSpecial, self.sel1 == d)
      self.grid2[i]:SetDye(d, have, twoTone and okSpecial and self.sel1 ~= d, self.sel2 == d)
    end
    if self.sel2 and (not twoTone or self.sel2 == self.sel1) then self.sel2 = nil end
    self.label2:SetTextColor(twoTone and 1 or 0.5, twoTone and 0.82 or 0.5, twoTone and 0 or 0.5)
    if not twoTone then self.trimNote:SetText("The Two-Tone Dye Vat picks the trim apart.")
    elseif not self.sel2 then self.trimNote:SetText("None picked: a matching darker trim.")
    else self.trimNote:SetText("Click it again for a matching trim.") end
    -- what applying costs, or why it can't happen
    local can, info = TCF:CanApplyDye(self.slot, self.sel1 and self.sel1.key, self.sel2 and self.sel2.key)
    if can then
      local parts = {}
      for _, e in ipairs(info) do
        local m = TCF.MAT_BY_KEY[e[1]]
        parts[#parts + 1] = string.format("%d %s", e[2], m and m.name or e[1])
      end
      self.cost:SetText("Uses " .. table.concat(parts, ", ") .. ".")
    elseif lv < 1 then
      self.cost:SetText("|cffff9933Buy the Basic Dye Vat below to start dyeing.|r")
    else
      self.cost:SetText("|cffff5050" .. tostring(info or "") .. "|r")
    end
    self.apply:SetEnabled(can and true or false)
    self.wash:SetEnabled(cur1 ~= nil)
    self.reset:SetEnabled(self.sel1 ~= nil)
    -- the next vat
    local nxt = TCF:NextDyeVat()
    if nxt then
      vat.icon:SetTexture(TCF.Icon(nxt.icon))
      vat.name:SetText(nxt.name .. (lv > 0 and ("  |cff888888(you have the " .. TCF.DYE_VATS[lv].name .. ")|r") or ""))
      vat.desc:SetText(nxt.desc)
      vat.buy:SetText(U.coinStr(nxt.coins, 13)); vat.buy:SetEnabled((TCF.db.coins or 0) >= nxt.coins); vat.buy:Show()
    else
      vat.icon:SetTexture(TCF.Icon(TCF.DYE_VATS[#TCF.DYE_VATS].icon))
      vat.name:SetText("Every Dye Vat is yours")
      vat.desc:SetText("Basic, Two-Tone and Prismatic: every colour, trim and special dye can be applied.")
      vat.buy:Hide()
    end
    self:Preview(self.sel1, self.sel2)
    self.sig = self:Sig()
  end
  -- redrawn when something it shows changes behind its back (a brew, another cat, TapCoins, or a new
  -- look picked in the Appearance tab while this window is open)
  function f:Sig()
    local s = TCF:ProfState()
    local n = {}
    for i, d in ipairs(TCF.DYES) do n[i] = tonumber(s.mats[d.key]) or 0 end
    local ok, look = pcall(TCF.GetAppearance, TCF)
    local ids = {}
    if ok and type(look) == "table" then
      local function id(it) return type(it) == "table" and tostring((it.dyeBase or it).id) or "-" end
      ids[1], ids[2] = id(look.skin), id(look.fur)
      for _, k in ipairs(slots) do ids[#ids + 1] = id(look[k]) end
    end
    return tostring(TCF.db.class) .. ":" .. TCF:DyeVat() .. ":" .. tostring(TCF.db.coins) .. ":" .. table.concat(n, ",")
      .. ":" .. table.concat(ids, ",")
  end
  f.t = 0
  f:SetScript("OnUpdate", function(self, e)
    self.t = self.t + (e or 0)
    if self.t < 0.5 then return end
    self.t = 0
    if self:Sig() ~= self.sig then self:Refresh() end
  end)
  f:SetScript("OnShow", function(self) self:Refresh() end)
  return f
end

function TCF:ToggleDyeVat(slot)
  local f = self.dyeVatWin or self:CreateDyeVatWindow()
  self.dyeVatWin = f
  if f:IsShown() and not slot then f:Hide(); return end
  if slot and TCF.DYE_SLOT_OK[slot] then f.slot = slot; f.sel1, f.sel2 = self:SlotDyes(slot) end
  f:Show()
  f:Refresh()
end

-- UI.lua's Appearance tab: a Dyes button beside "Show real gear"
function TCF.UI.DyeButton(page, anchor)
  local b = TCF.UI.Button(page, "Dyes", 64, 22, function()
    local win = TCF.window
    local slot = win and win.slot
    if slot and not TCF.DYE_SLOT_OK[slot] then slot = nil end
    local open = TCF.dyeVatWin
    if open and open:IsShown() and (not slot or open.slot == slot) then open:Hide()
    else TCF:ToggleDyeVat(slot or "head") end
    TCF:PlaySound("click")
  end)
  b:SetPoint("LEFT", anchor, "RIGHT", 6, 0)
  TCF.UI.Tip(b, function(tt)
    tt:AddLine("Dye Vat", 1, 0.82, 0)
    tt:AddLine("Colour this slot with dyes you brew in Herbalism's Crafting list. Each dye job uses up dye; washing it out is free. Needs a Dye Vat from the Shop.", 1, 1, 1, true)
  end)
  page.dyeButton = b
  return b
end
