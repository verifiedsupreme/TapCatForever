-- TapCatForever: Companion Treats on screen (1.7.17; CompanionTreats.lua has the rules).
--  * the Treats panel beside the Companion Cats window: hearts, treats to feed, the Catnip Elixir,
--    favourites found, the daily present, the name tag and the Companion Beds
--  * hearts on each owned companion's card in the window (a gold heart for Best Friends)
--  * on Companion Stroll: the name tag under the companion, its happy glow, its bed while it naps,
--    and a little heart that pops up when it gets a treat (UI_Companions.lua calls TCF:CompanionDecorate)
local ADDON, TCF = ...
local floor, min, max = math.floor, math.min, math.max
local ART = TCF.ART_PATH
local HEART, HEART_GOLD, HEART_EMPTY = ART .. "comp_heart", ART .. "comp_heart_gold", ART .. "comp_heart_empty"
local function need(k) return TCF.FONDNESS_NEED[k] end
local function heartIcon(gold, size)
  return string.format("|T%s:%d:%d|t", gold and HEART_GOLD or HEART, size or 12, size or 12)
end
TCF.CompanionHeartIcon = heartIcon

---------------------------------------------------------------- the walker's looks
local POP_TIME = 1.2
local function deco(w)
  local d = w.treatDeco
  if d then return d end
  d = {}
  d.glow = w:CreateTexture(nil, "BACKGROUND")
  d.glow:SetTexture(ART .. "comp_glow")
  if d.glow.SetBlendMode then d.glow:SetBlendMode("ADD") end
  d.glow:Hide()
  d.bed = w:CreateTexture(nil, "BORDER")
  d.bed:Hide()
  d.tag = w:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
  if d.tag.SetShadowOffset then d.tag:SetShadowOffset(1, -1) end
  d.tag:SetTextColor(1, 0.86, 0.92)
  d.tag:Hide()
  -- above the model: the heart that pops up with a treat
  d.top = CreateFrame("Frame", nil, w)
  d.top:SetAllPoints(w)
  local level = w.GetFrameLevel and w:GetFrameLevel()
  if d.top.SetFrameLevel then d.top:SetFrameLevel((tonumber(level) or 1) + 20) end
  d.pop = d.top:CreateTexture(nil, "OVERLAY")
  d.pop:SetTexture(HEART)
  d.pop:Hide()
  w.treatDeco = d
  return d
end

-- every frame from the walker's placeBody: corner and dx place the companion's middle, y its feet
function TCF:CompanionDecorate(w, corner, dx, y)
  if not (w and w.comp and self.db) then return end
  local d = deco(w)
  local now = GetTime and GetTime() or 0
  -- what it has unlocked, looked at twice a second (or at once for a new companion)
  if d.comp ~= w.comp or d.ver ~= TCF.companionTreatVer or not d.at or now - d.at > 0.5 or now < d.at then
    d.at, d.comp, d.ver = now, w.comp, TCF.companionTreatVer
    local h = self:CompanionHearts(w.comp.key)
    d.hearts = h
    local bed = self:CompanionBed()
    d.bedArt = bed and bed.art or nil
    if d.bedArt and d.bedSet ~= d.bedArt then d.bed:SetTexture(ART .. d.bedArt); d.bedSet = d.bedArt end
    d.tagText = (h >= need("tag") and self:CompanionTagsShown()) and self:CompanionTag(w.comp.key) or nil
    if d.tagText then d.tag:SetText(d.tagText) end
  end
  local half = w.halfLen or (TCF.COMPANION_VIS or 52) * 1.05
  if (d.hearts or 0) >= need("glow") then
    d.glow:ClearAllPoints(); d.glow:SetPoint("CENTER", w, corner, dx, y + 2)
    d.glow:SetSize(half * 2.3, 26)
    d.glow:SetAlpha(0.45 + 0.2 * math.sin(now * 2))
    d.glow:Show()
  else
    d.glow:Hide()
  end
  local sleep = TCF.COMPANION_ANIM and TCF.COMPANION_ANIM.sleep
  if d.bedArt and sleep and w.anim == sleep then
    d.bed:ClearAllPoints(); d.bed:SetPoint("BOTTOM", w, corner, dx, y - 12)
    d.bed:SetSize(half * 2.4, half * 1.2)
    d.bed:Show()
  else
    d.bed:Hide()
  end
  if d.tagText then
    d.tag:ClearAllPoints(); d.tag:SetPoint("TOP", w, corner, dx, y - 3)
    d.tag:Show()
  else
    d.tag:Hide()
  end
  local pop = TCF.companionTreatPop
  if pop and now >= pop and now - pop < POP_TIME then
    local p = (now - pop) / POP_TIME
    d.pop:ClearAllPoints(); d.pop:SetPoint("CENTER", w, corner, dx, y + (TCF.COMPANION_VIS or 52) * 0.9 + p * 24)
    d.pop:SetSize(18, 18); d.pop:SetAlpha(1 - p * p)
    d.pop:Show()
  else
    d.pop:Hide()
  end
end

---------------------------------------------------------------- the Treats panel
local W, PAD = 284, 18
local COLS, ROWS, CELL = 6, 4, 40
local BED_TEXT = "Your companion naps in it on Companion Stroll, and naps a little more often. It's only a look, for the whole account."

local function treatTooltip(tt, btn)
  local t, comp = btn.treat, TCF:Companion()
  if not t then return end
  local m = TCF.MAT_BY_KEY[t.key]
  tt:AddLine(m and m.name or t.key, 1, 1, 1)
  -- a favourite not found yet stays hidden: its double fondness shows only once it is found
  local gain = TCF:TreatGain(t.key, comp and comp.key, true)
  tt:AddLine(string.format("Fondness: +%s each", TCF.Commas(gain)), 1, 0.55, 0.7)
  if comp and TCF.CompanionFavourite(comp.key) == t.key and TCF:CompanionFavouriteKnown(comp.key) then
    tt:AddLine(comp.name .. "'s favourite: double fondness.", 1, 0.82, 0, true)
  end
  if TCF:CatnipActive() then tt:AddLine("Catnip Elixir: double fondness.", 0.5, 1, 0.5, true) end
  tt:AddLine(string.format("You have %s.", TCF.Commas(btn.n or 0)), 0.8, 0.8, 0.8)
  if t.rare then
    tt:AddLine("A rare treat that crafting needs too. Click: asks first, then feeds one.", 0, 1, 0, true)
  else
    tt:AddLine("Click: feed one. Shift-click: feed 10. Ctrl-click: feed all of them. It never uses more than the last heart needs.", 0, 1, 0, true)
  end
end

local function feed(key, n)
  local ok, why = TCF:FeedCompanion(key, n)
  if not ok and why then TCF:Notice(why, "why") end
  if TCF.companionWin then TCF.companionWin:Refresh() end
end

-- a rare treat (Mr. Pinchy, the Feast): one at a time, and only after asking
local function confirmRare(t, comp)
  local m = TCF.MAT_BY_KEY[t.key]
  local name = m and m.name or t.key
  if not (StaticPopup_Show and StaticPopupDialogs) then feed(t.key, 1); return end
  StaticPopupDialogs.TAPCATFOREVER_FEED_RARE = StaticPopupDialogs.TAPCATFOREVER_FEED_RARE or {
    text = "Feed one %s to %s?\n\nIt is rare, and crafting needs it too.", button1 = YES or "Yes", button2 = NO or "No",
    OnAccept = function(_, data)
      if type(data) ~= "table" then return end
      -- the companion changed while the question was open: don't feed the other one
      local c = TCF:Companion()
      if not c or c.key ~= data.comp then return end
      feed(data.key, 1)
    end,
    timeout = 0, whileDead = true, hideOnEscape = true, preferredIndex = 3,
  }
  local dlg = StaticPopup_Show("TAPCATFOREVER_FEED_RARE", name, comp and comp.name or "your companion")
  if dlg then dlg.data = { key = t.key, comp = comp and comp.key } end
end

local function feedClick(btn)
  local t = btn.treat
  if not t then return end
  if t.rare then
    local comp = TCF:Companion()
    if not comp then feed(t.key, 1); return end     -- (it only says why it can't)
    confirmRare(t, comp)
    return
  end
  local n = (IsControlKeyDown and IsControlKeyDown()) and 1e9 or ((IsShiftKeyDown and IsShiftKeyDown()) and 10 or 1)
  feed(t.key, n)
end

function TCF.CreateCompanionTreatsPanel(win)
  local U = TCF.UI
  local Text, Button, Tip = U.Text, U.Button, U.Tip
  local p = CreateFrame("Frame", "TapCatForeverCompanionTreats", win, U.BT)
  p:SetSize(W, win.GetHeight and win:GetHeight() or 520)
  p:SetPoint("TOPLEFT", win, "TOPRIGHT", -6, 0)
  if p.SetBackdrop then p:SetBackdrop(U.BACKDROP_DIALOG) end
  p:EnableMouse(true)
  p.title = Text(p, "GameFontNormalLarge", "Treats", "CENTER"); p.title:SetPoint("TOP", 0, -18)
  p.name = Text(p, "GameFontNormal", nil, "CENTER"); p.name:SetPoint("TOP", 0, -42); p.name:SetWidth(W - 2 * PAD)
  -- ten hearts
  p.hearts = {}
  local hx = (W - 10 * 22) / 2
  for i = 1, 10 do
    local h = p:CreateTexture(nil, "ARTWORK")
    h:SetSize(20, 20)
    h:SetPoint("TOPLEFT", hx + (i - 1) * 22, -60)
    h:SetTexture(HEART_EMPTY)
    p.hearts[i] = h
  end
  p.heartHit = CreateFrame("Frame", nil, p)
  p.heartHit:SetSize(220, 22); p.heartHit:SetPoint("TOPLEFT", hx, -59); p.heartHit:EnableMouse(true)
  Tip(p.heartHit, function(tt)
    tt:AddLine("Fondness", 1, 0.55, 0.7)
    tt:AddLine("Feed your companion fish and dishes to fill its 10 hearts. Fondness belongs to the companion, so every one of your cats fills the same hearts.", 1, 1, 1, true)
    for h = 1, 10 do
      if TCF.FONDNESS_UNLOCKS[h] then
        tt:AddLine(string.format("%d hearts: %s", h, TCF.FONDNESS_UNLOCKS[h]), 1, 0.82, 0, true)
      end
    end
  end)
  p.fond = Text(p, "GameFontHighlightSmall", nil, "CENTER"); p.fond:SetPoint("TOP", 0, -86); p.fond:SetWidth(W - 2 * PAD)
  p.nextUnlock = Text(p, "GameFontHighlightSmall", nil, "CENTER"); p.nextUnlock:SetPoint("TOP", p.fond, "BOTTOM", 0, -3)
  p.nextUnlock:SetWidth(W - 2 * PAD); p.nextUnlock:SetTextColor(1, 0.82, 0)
  -- the treats this cat has
  p.gridLabel = Text(p, "GameFontNormalSmall", nil, "LEFT"); p.gridLabel:SetPoint("TOPLEFT", PAD, -128); p.gridLabel:SetWidth(W - 2 * PAD)
  local gx = (W - COLS * CELL) / 2
  p.cells = {}
  for i = 1, COLS * ROWS do
    local col, row = (i - 1) % COLS, floor((i - 1) / COLS)
    local b = CreateFrame("Button", nil, p)
    b:SetSize(CELL - 4, CELL - 4)
    b:SetPoint("TOPLEFT", gx + col * CELL + 2, -144 - row * CELL)
    b.icon = b:CreateTexture(nil, "ARTWORK"); b.icon:SetAllPoints(b)
    b.count = b:CreateFontString(nil, "OVERLAY", "NumberFontNormal"); b.count:SetPoint("BOTTOMRIGHT", -1, 2)
    b.fav = b:CreateTexture(nil, "OVERLAY"); b.fav:SetSize(13, 13); b.fav:SetPoint("TOPRIGHT", 2, 2); b.fav:SetTexture(HEART); b.fav:Hide()
    if b.SetHighlightTexture then b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD") end
    b:SetScript("OnClick", feedClick)
    Tip(b, treatTooltip)
    b:Hide()
    p.cells[i] = b
  end
  p.empty = Text(p, "GameFontHighlightSmall", "No treats yet. Catch fish with Fishing and cook dishes with Cooking, then feed them to your companion here.", "CENTER")
  p.empty:SetPoint("TOP", 0, -180); p.empty:SetWidth(W - 3 * PAD)
  -- the Catnip Elixir
  local y = -144 - ROWS * CELL - 6
  p.catnip = Text(p, "GameFontHighlightSmall", nil, "LEFT"); p.catnip:SetPoint("TOPLEFT", PAD, y); p.catnip:SetWidth(W - 2 * PAD - 64)
  p.drink = Button(p, "Drink", 58, 20, function()
    local ok, why = TCF:DrinkPotion("p_catnip")
    if not ok and why then TCF:Notice(why, "why") end
    win:Refresh()
  end)
  p.drink:SetPoint("TOPRIGHT", -PAD, y + 2)
  Tip(p.drink, function(tt)
    tt:AddLine("Catnip Elixir", 1, 1, 1)
    tt:AddLine("Doubles the fondness every treat gives, for an hour (two with the Alchemy Lab). It takes your cat's potion slot like any other potion.", 1, 0.82, 0, true)
    tt:AddLine("Brew it in Herbalism's Crafting list (skill 245) from Wintersbite, Ghost Mushroom and Firebloom.", 0.8, 0.8, 0.8, true)
  end)
  y = y - 30
  p.favs = Text(p, "GameFontHighlightSmall", nil, "LEFT"); p.favs:SetPoint("TOPLEFT", PAD, y); p.favs:SetWidth(W - 2 * PAD)
  p.favHit = CreateFrame("Frame", nil, p); p.favHit:SetSize(W - 2 * PAD, 14); p.favHit:SetPoint("TOPLEFT", PAD, y); p.favHit:EnableMouse(true)
  Tip(p.favHit, function(tt)
    tt:AddLine("Favourite treats", 1, 0.55, 0.7)
    tt:AddLine("Every companion has one favourite treat, a fish or a dish. It gives double fondness, and a little heart marks it once you have found it.", 1, 1, 1, true)
  end)
  -- the daily present
  y = y - 22
  p.gift = Button(p, "Open present", 110, 22, function()
    local ok, what = TCF:ClaimCompanionGift()
    if not ok and what then TCF:Notice(what, "why") end
    win:Refresh()
  end)
  p.gift:SetPoint("TOPLEFT", PAD, y)
  p.giftText = Text(p, "GameFontHighlightSmall", nil, "LEFT"); p.giftText:SetPoint("LEFT", p.gift, "RIGHT", 8, 0); p.giftText:SetWidth(W - 2 * PAD - 118)
  Tip(p.gift, function(tt)
    tt:AddLine("Presents", 1, 1, 1)
    tt:AddLine(string.format("At %d hearts a companion brings you a present once a day while it's with your cat: 3 Prize Tickets for your Ticket Jar, a rare find for your cat's profession, or a handful of herbs.", need("gift")), 1, 0.82, 0, true)
    tt:AddLine(string.format("Your companions bring at most %d presents a day in all.", TCF.COMPANION_GIFTS_PER_DAY), 0.8, 0.8, 0.8, true)
    local c = TCF:Companion()
    local why = c and TCF:CompanionGiftProblem(c.key)
    if why then tt:AddLine(why, 1, 0.5, 0.5, true) end
  end)
  -- the name tag
  y = y - 28
  p.tagBtn = Button(p, "Name tag", 110, 22, function()
    local c = TCF:Companion()
    if not c then return end
    p.edit:SetText(TCF:CompanionTag(c.key) or "")
    p.edit:Show(); if p.edit.SetFocus then p.edit:SetFocus() end
    p.tagBtn:Hide(); p.tagShow:Hide()
  end)
  p.tagBtn:SetPoint("TOPLEFT", PAD, y)
  Tip(p.tagBtn, function(tt)
    tt:AddLine("Name tag", 1, 1, 1)
    tt:AddLine(string.format("At %d hearts your companion wears a name tag under it on Companion Stroll. Click to give it a name of your own (leave it empty for its own name).", need("tag")), 1, 0.82, 0, true)
  end)
  p.tagShow = Button(p, "", 120, 22, function()
    TCF:SetCompanionTagsShown(not TCF:CompanionTagsShown())
    TCF:PlaySound("click")
    win:Refresh()
  end)
  p.tagShow:SetPoint("LEFT", p.tagBtn, "RIGHT", 8, 0)
  Tip(p.tagShow, function(tt) tt:AddLine("Show or hide the name tags of all your companions on Companion Stroll.", 1, 1, 1, true) end)
  p.edit = CreateFrame("EditBox", nil, p, "InputBoxTemplate")
  p.edit:SetSize(W - 2 * PAD - 12, 20); p.edit:SetPoint("TOPLEFT", PAD + 6, y - 1)
  if p.edit.SetAutoFocus then p.edit:SetAutoFocus(false) end
  if p.edit.SetMaxLetters then p.edit:SetMaxLetters(TCF.COMPANION_TAG_LEN) end
  local function closeEdit()
    p.edit:Hide(); if p.edit.ClearFocus then p.edit:ClearFocus() end
    p.tagBtn:Show(); p.tagShow:Show()
  end
  p.edit:SetScript("OnEnterPressed", function(self)
    local c = TCF:Companion()
    if c then
      local ok, why = TCF:SetCompanionTag(c.key, self:GetText())
      if not ok and why then TCF:Notice(why, "why") end
    end
    closeEdit(); win:Refresh()
  end)
  p.edit:SetScript("OnEscapePressed", function() closeEdit() end)
  p.edit:Hide()
  -- Companion Beds
  y = y - 30
  p.bedLabel = Text(p, "GameFontNormalSmall", "Nap beds for Companion Stroll", "LEFT"); p.bedLabel:SetPoint("TOPLEFT", PAD, y)
  p.beds = {}
  for i, bed in ipairs(TCF.COMPANION_BEDS) do
    local b = Button(p, bed.name, W - 2 * PAD, 20, function()
      if TCF:CompanionBedOwned(bed.key) then
        local cur = TCF:CompanionBed()
        TCF:SetCompanionBed((cur and cur.key == bed.key) and nil or bed.key)
        TCF:PlaySound("click")
      else
        local ok, why = TCF:BuyCompanionBed(bed.key)
        if not ok and why then TCF:Notice(why, "why") end
      end
      win:Refresh()
    end)
    b:SetPoint("TOPLEFT", PAD, y - 14 - (i - 1) * 22)
    b.bed = bed
    Tip(b, function(tt)
      tt:AddLine(string.format("|T%s%s:24:48|t %s", ART, bed.art, bed.name), 1, 1, 1)
      tt:AddLine(bed.desc, 0.8, 0.8, 0.8, true)
      tt:AddLine(BED_TEXT, 1, 0.82, 0, true)
      if TCF:CompanionBedOwned(bed.key) then
        tt:AddLine("Owned. Click to use it, or click the one in use to put it away.", 0.4, 1, 0.4, true)
      else
        tt:AddLine(string.format("%s TapCoins, once", TCF.Commas(bed.price)), 1, 0.65, 0.2)
        local why = TCF:CompanionBedProblem(bed.key)
        if why then tt:AddLine(why, 1, 0.5, 0.5, true) end
      end
    end)
    p.beds[i] = b
  end

  function p:Refresh()
    local c = TCF:Companion()
    local cl = TCF.CLASS_BY_KEY and TCF.CLASS_BY_KEY[TCF.db.class]
    local f = c and TCF:CompanionFondness(c.key) or 0
    local h, _, nxt = TCF.FondnessHearts(f)
    if c then
      self.name:SetText((h >= 10 and (heartIcon(true, 14) .. " ") or "") .. "|cffffd100" .. c.name .. "|r")
    else
      self.name:SetText("|cff999999No companion with your cat|r")
    end
    for i, t in ipairs(self.hearts) do
      t:SetTexture(not c and HEART_EMPTY or (h >= 10 and HEART_GOLD) or (i <= h and HEART) or HEART_EMPTY)
    end
    if not c then
      self.fond:SetText("Choose one of your companions for this cat in the window, then feed it here.")
      self.nextUnlock:SetText("")
    elseif h >= 10 then
      self.fond:SetText(string.format("Fondness %s: Best Friends.", TCF.Commas(floor(f))))
      self.nextUnlock:SetText("Every treat it could want. Spoil another companion next.")
    else
      self.fond:SetText(string.format("Fondness %s / %s for the next heart", TCF.Commas(floor(f)), TCF.Commas(nxt)))
      local nh
      for k = h + 1, 10 do if TCF.FONDNESS_UNLOCKS[k] then nh = k; break end end
      self.nextUnlock:SetText(nh and string.format("At %d hearts: %s.", nh, TCF.FONDNESS_UNLOCKS[nh]) or "")
    end
    -- treats
    self.gridLabel:SetText(string.format("Treats from your %s cat", cl and cl.name or ""))
    local list = TCF:TreatsOnHand()
    local favKey = c and TCF:CompanionFavouriteKnown(c.key) and TCF.CompanionFavourite(c.key)
    for i, b in ipairs(self.cells) do
      local e = list[i]
      if e then
        local m = TCF.MAT_BY_KEY[e.treat.key]
        b.treat, b.n = e.treat, e.count
        b.icon:SetTexture(TCF.Icon(m and m.icon or "INV_Misc_Fish_02"))
        b.count:SetText(e.count >= 10000 and (floor(e.count / 1000) .. "k") or tostring(e.count))
        if favKey == e.treat.key then b.fav:Show() else b.fav:Hide() end
        if c and h < 10 then b:Enable(); b.icon:SetAlpha(1) else b:Disable(); b.icon:SetAlpha(0.45) end
        b:Show()
      else
        b.treat, b.n = nil, nil
        b:Hide()
      end
    end
    if #list == 0 then self.empty:Show() else self.empty:Hide() end
    -- catnip
    local have = floor(tonumber(TCF:ProfState().mats.p_catnip) or 0)
    if TCF:CatnipActive() then
      local b = TCF:PotionActive()
      self.catnip:SetText(string.format("|cff80ff80Catnip: double fondness, %s left|r", TCF.FormatDuration(max(0, (b and b["until"] or 0) - time()))))
    elseif have > 0 then
      self.catnip:SetText(string.format("Catnip Elixir: %d. Drink one for double fondness.", have))
    else
      self.catnip:SetText("Catnip Elixir: none. Brew it in Herbalism.")
    end
    if have > 0 and not TCF:CatnipActive() then self.drink:Enable() else self.drink:Disable() end
    -- favourites
    local found, total = TCF:CompanionFavouritesFound()
    self.favs:SetText(string.format("%s Favourite treats found: %d / %d", heartIcon(false, 12), found, total))
    -- present
    local why = c and TCF:CompanionGiftProblem(c.key)
    if c and not why then
      self.gift:Enable(); self.giftText:SetText("|cff80ff80A present is waiting.|r")
    else
      self.gift:Disable()
      local st
      if not c then st = ""
      elseif h < need("gift") then st = string.format("Presents at %d hearts.", need("gift"))
      elseif TCF:CompanionGiftsLeft() <= 0 then st = "No more presents today."
      else st = "Next present tomorrow." end
      self.giftText:SetText(st)
    end
    -- name tag
    if c and h >= need("tag") then self.tagBtn:Enable() else self.tagBtn:Disable() end
    self.tagShow:SetText(TCF:CompanionTagsShown() and "Hide name tags" or "Show name tags")
    -- beds
    local cur = TCF:CompanionBed()
    for _, b in ipairs(self.beds) do
      local bed = b.bed
      if TCF:CompanionBedOwned(bed.key) then
        b:SetText(cur == bed and (bed.name .. " (in use)") or (bed.name .. ": use it"))
        b:Enable()
      else
        b:SetText(string.format("%s: %s", bed.name, TCF.Commas(bed.price)))
        if TCF:CompanionBedProblem(bed.key) then b:Disable() else b:Enable() end
      end
    end
  end
  return p
end

---------------------------------------------------------------- hooking into the Companion Cats window
local function cellHearts(cell)
  if not cell.treatHearts then
    -- on its own frame above the 3D preview (a child frame draws over its parent's text)
    local top = CreateFrame("Frame", nil, cell)
    top:SetAllPoints(cell)
    local level = (cell.model and cell.model.GetFrameLevel and cell.model:GetFrameLevel()) or (cell.GetFrameLevel and cell:GetFrameLevel())
    if top.SetFrameLevel then top:SetFrameLevel((tonumber(level) or 1) + 5) end
    cell.treatTop = top
    cell.treatHearts = top:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    cell.treatHearts:SetPoint("TOPRIGHT", -6, -6)
  end
  local c = cell.comp
  if c and cell.IsShown and cell:IsShown() and TCF:CompanionOwned(c.key) then
    local h = TCF:CompanionHearts(c.key)
    cell.treatHearts:SetText(h >= 10 and heartIcon(true, 14) or (heartIcon(false, 12) .. " " .. h))
    cell.treatHearts:Show()
  else
    cell.treatHearts:Hide()
  end
end

function TCF.AttachCompanionTreats(win)
  if win.treats then return win.treats end
  local p = TCF.CreateCompanionTreatsPanel(win)
  win.treats = p
  -- the panel hangs off the window's right edge: while it shows, the window sits half a panel to the
  -- left so both fit on a 4:3 or 5:4 screen (until the player drags the window somewhere else)
  local function place()
    if win.treatsMoved or not win.ClearAllPoints then return end
    win:ClearAllPoints()
    win:SetPoint("CENTER", p:IsShown() and -floor((W - 6) / 2) or 0, 30)
  end
  local dragStart = win.GetScript and win:GetScript("OnDragStart")
  win:SetScript("OnDragStart", function(self, ...)
    self.treatsMoved = true
    if dragStart then return dragStart(self, ...) end
  end)
  local st = TCF.CompanionTreatState(TCF)
  if st.treatsHidden then p:Hide() end
  place()
  win.treatsBtn = TCF.UI.Button(win, "Treats", 70, 22, function()
    local s = TCF.CompanionTreatState(TCF)
    if p:IsShown() then p:Hide(); s.treatsHidden = true else p:Show(); s.treatsHidden = nil; p:Refresh() end
    place()
    TCF:PlaySound("click")
  end)
  win.treatsBtn:SetPoint("TOPLEFT", 16, -14)
  TCF.UI.Tip(win.treatsBtn, function(tt)
    tt:AddLine("Treats", 1, 1, 1)
    tt:AddLine("Feed your companion the fish and dishes your cats make. Fondness fills 10 hearts that bring a name tag, a trick, a happy glow, a daily present and Best Friends.", 1, 0.82, 0, true)
  end)
  local refresh = win.Refresh
  function win:Refresh()
    refresh(self)
    for _, cell in ipairs(self.cells or {}) do cellHearts(cell) end
    if self.treats and self.treats:IsShown() then self.treats:Refresh() end
  end
  return p
end

local createWindow = TCF.CreateCompanionWindow
function TCF:CreateCompanionWindow()
  local f = createWindow(self)
  TCF.AttachCompanionTreats(f)
  return f
end
