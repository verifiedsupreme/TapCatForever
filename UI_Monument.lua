-- TapCatForever: the Tycoon's Monument on the Professions page (1.7.17; the rules are in Monument.lua).
-- UI_Professions.lua calls TCF.UI.MonumentHeader(page, win, anchor) once while it builds the page:
-- a small statue button in the header (its picture is the Monument's current look) that opens the
-- Monument panel over the page, like the Profession Bag. Every page refresh calls
-- page.monumentRefresh(), which only redraws the panel while it is open.
-- Friezes: other systems carve cosmetic friezes into the plinth. TCF.MONUMENT_FRIEZES is a list of
-- fn(self) -> { { icon, name, text }, ... } (looks only); the panel shows them under the statue.
local ADDON, TCF = ...
TCF.MONUMENT_FRIEZES = TCF.MONUMENT_FRIEZES or {}
local FRIEZE_MAX = 7
local floor, max, min = math.floor, math.max, math.min

local CONFIRM_SECONDS = 5
local EXCHANGE_ICON = "INV_Misc_Coin_03"

local function pct(t) return floor(TCF.MONUMENT_BONUS * 100 * t + 0.5) end
local function hex(c) return string.format("|cff%02x%02x%02x", floor(c[1] * 255), floor(c[2] * 255), floor(c[3] * 255)) end
local function now() return GetTime and GetTime() or 0 end

-- the next look and title as one short line ("" when there are none left)
local function nextLines(tier)
  local out = {}
  local look, title = TCF.MonumentNextLook(tier), TCF.MonumentNextTitle(tier)
  if look then out[#out + 1] = string.format("Next look: %s at tier %d.", look.name, look.tier) end
  if title then out[#out + 1] = string.format("Next title: %s at tier %d.", title.title, title.tier) end
  return table.concat(out, "  ")
end

function TCF.UI.MonumentHeader(page, win, anchor)
  local U = TCF.UI
  local Text, Button, Tip = U.Text, U.Button, U.Tip

  ------------------------------------------------ the header button
  local btn = CreateFrame("Button", nil, page)
  btn:SetSize(24, 24)
  btn:SetPoint("LEFT", anchor, "RIGHT", 6, 0)
  if btn.SetFrameLevel and page.GetFrameLevel and page:GetFrameLevel() then btn:SetFrameLevel(page:GetFrameLevel() + 6) end
  btn.tex = btn:CreateTexture(nil, "ARTWORK"); btn.tex:SetAllPoints()
  btn:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
  page.monumentBtn = btn
  Tip(btn, function(tt)
    local tier = TCF:MonumentTier()
    local look = TCF.MonumentLook(tier)
    tt:AddLine("The Tycoon's Monument", 1, 0.82, 0)
    if tier > 0 then
      tt:AddLine(string.format("%s%s|r, tier %d: every cat on your account earns +%d%% Trade Gold.", hex(look.color), look.name, tier, pct(tier)), 1, 1, 1, true)
    else
      tt:AddLine("An empty plinth waits for a statue of your cat. Pour in Trade Gold from any cat to raise it.", 1, 1, 1, true)
    end
    tt:AddLine("Each tier gives every cat 1% more Trade Gold and pays TapCoins once. Selling a business never takes it down.", 0.8, 0.8, 0.8, true)
    tt:AddLine("Click to open the Monument and the Goldsmith's Exchange.", 0.6, 0.8, 1, true)
  end)

  ------------------------------------------------ the panel
  local f = CreateFrame("Frame", nil, page, U.BT)
  f:SetPoint("TOPLEFT", 10, -74); f:SetPoint("BOTTOMRIGHT", -10, 10)
  if f.SetFrameLevel and page.GetFrameLevel and page:GetFrameLevel() then f:SetFrameLevel(page:GetFrameLevel() + 26) end
  if f.SetBackdrop then f:SetBackdrop(U.BACKDROP_DIALOG) end
  f.bg = f:CreateTexture(nil, "BACKGROUND"); f.bg:SetPoint("TOPLEFT", 6, -6); f.bg:SetPoint("BOTTOMRIGHT", -6, 6)
  f.bg:SetColorTexture(0.07, 0.06, 0.10, 0.98)
  f:EnableMouse(true)
  f:Hide()
  win.profMonument = f
  page.monumentFrame = f
  -- the Bag and the Monument share the space: opening one closes the other
  if win.profBag and win.profBag.HookScript then win.profBag:HookScript("OnShow", function() f:Hide() end) end
  btn:SetScript("OnClick", function()
    if f:IsShown() then f:Hide()
    else
      if win.profBag then win.profBag:Hide() end
      f:Show()
    end
    TCF:PlaySound("click"); win:Refresh()
  end)

  local title = Text(f, "GameFontNormalLarge", "The Tycoon's Monument", "LEFT"); title:SetPoint("TOPLEFT", 20, -16)
  local close = Button(f, "Close", 70, 22, function() f:Hide() end); close:SetPoint("TOPRIGHT", -14, -14)

  local statue = f:CreateTexture(nil, "ARTWORK"); statue:SetSize(128, 128); statue:SetPoint("TOPLEFT", 18, -40)
  local lookName = Text(f, "GameFontNormal", nil, "CENTER"); lookName:SetPoint("TOP", statue, "BOTTOM", 0, -2); lookName:SetWidth(150)
  local tierText = Text(f, "GameFontHighlightSmall", nil, "CENTER"); tierText:SetPoint("TOP", lookName, "BOTTOM", 0, -2); tierText:SetWidth(150)
  -- the friezes carved into the plinth (pooled: made the first time one shows)
  local friezeRow = CreateFrame("Frame", nil, f); friezeRow:SetSize(150, 18); friezeRow:SetPoint("TOP", tierText, "BOTTOM", 0, -4)
  local friezes = {}
  local function frieze(i)
    local b = friezes[i]
    if b then return b end
    b = CreateFrame("Frame", nil, friezeRow); b:SetSize(18, 18); b:EnableMouse(true)
    b.edge = b:CreateTexture(nil, "BACKGROUND"); b.edge:SetPoint("TOPLEFT", -1, 1); b.edge:SetPoint("BOTTOMRIGHT", 1, -1)
    b.edge:SetColorTexture(0.85, 0.7, 0.35, 0.8)
    b.icon = b:CreateTexture(nil, "ARTWORK"); b.icon:SetAllPoints(); b.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    Tip(b, function(tt, self)
      local e = self.entry
      if not e then return end
      tt:AddLine(e.name or "A frieze", 1, 0.82, 0)
      if e.text then tt:AddLine(e.text, 1, 1, 1, true) end
      tt:AddLine("A frieze on your Monument: a look only, it gives no bonus.", 0.8, 0.8, 0.8, true)
    end)
    friezes[i] = b
    return b
  end
  local function drawFriezes()
    local list = {}
    for _, fn in ipairs(TCF.MONUMENT_FRIEZES) do
      local ok, got = pcall(fn, TCF)
      if ok and type(got) == "table" then
        for _, e in ipairs(got) do if #list < FRIEZE_MAX and type(e) == "table" and e.icon then list[#list + 1] = e end end
      end
    end
    local n = #list
    for i = 1, max(n, #friezes) do
      local e = list[i]
      if e then
        local b = frieze(i)
        b.entry = e
        b.icon:SetTexture(TCF.Icon(e.icon))
        b:ClearAllPoints(); b:SetPoint("LEFT", friezeRow, "CENTER", (i - 1) * 21 - (n * 21 - 3) / 2, 0)
        b:Show()
      elseif friezes[i] then friezes[i].entry = nil; friezes[i]:Hide() end
    end
  end

  -- decorations other systems add (TCF.MONUMENT_DECOR, e.g. Cross-Pollination's beehive and wreath)
  local decor = {}
  for i, d in ipairs(TCF.MONUMENT_DECOR or {}) do
    local t = f:CreateTexture(nil, "OVERLAY"); t:SetTexture(d.art); t:SetSize(d.w or 32, d.h or d.w or 32)
    t:SetPoint("CENTER", statue, "CENTER", d.x or 0, d.y or 0); t:Hide()
    decor[i] = { d = d, t = t }
  end
  local statueHover = CreateFrame("Frame", nil, f); statueHover:SetAllPoints(statue); statueHover:EnableMouse(true)
  Tip(statueHover, function(tt)
    tt:AddLine("Statue looks", 1, 0.82, 0)
    for _, l in ipairs(TCF.MONUMENT_LOOKS) do
      if l.tier > 0 then tt:AddLine(string.format("Tier %d: %s", l.tier, l.name), l.color[1], l.color[2], l.color[3]) end
    end
    tt:AddLine("Party friends see your statue's look and tier in your cat's profile.", 0.8, 0.8, 0.8, true)
    if #decor > 0 then
      tt:AddLine(" ")
      tt:AddLine("Decorations", 1, 0.82, 0)
      for _, e in ipairs(decor) do
        local on = TCF:MonumentDecorOn(e.d)
        tt:AddLine(string.format("%s: %s", e.d.name, on and "on your Monument" or e.d.how), on and 0.4 or 0.6, on and 1 or 0.6, on and 0.4 or 0.6, true)
      end
    end
  end)

  local X = 166
  local bonus = Text(f, "GameFontHighlight", nil, "LEFT"); bonus:SetPoint("TOPLEFT", X, -46); bonus:SetWidth(354)
  local about = Text(f, "GameFontHighlightSmall", "Pour in Trade Gold from any cat. The Monument belongs to your whole account, " ..
    "so selling a business never takes it down, and a new cat starts with the bonus too.", "LEFT")
  about:SetPoint("TOPLEFT", X, -66); about:SetWidth(354)

  local bar = CreateFrame("StatusBar", nil, f)
  bar:SetSize(354, 16); bar:SetPoint("TOPLEFT", X, -102)
  bar:SetStatusBarTexture("Interface\\TargetingFrame\\UI-StatusBar"); bar:SetStatusBarColor(0.95, 0.72, 0.25)
  bar.bgt = bar:CreateTexture(nil, "BACKGROUND"); bar.bgt:SetAllPoints(); bar.bgt:SetColorTexture(0, 0, 0, 0.6)
  bar.text = Text(bar, "GameFontHighlightSmall"); bar.text:SetPoint("CENTER")
  bar:SetMinMaxValues(0, 1); bar:SetValue(0)

  local function act(ok, msg)
    if msg then TCF:Print(msg, true) end
    win:Refresh()
  end
  local armedAt = nil
  local pours = {
    { "Pour 10%", function() return TCF:ProfState().gold * 0.1 end,
      "Pours a tenth of this cat's Trade Gold into the Monument." },
    { "Pour half", function() return TCF:ProfState().gold * 0.5 end,
      "Pours half of this cat's Trade Gold into the Monument." },
    { "Pour all", "all",
      "Pours all of this cat's Trade Gold into the Monument. Click twice: the first click asks." },
    { "Finish tier", "tier",
      "Pours exactly what the next tier still needs, when this cat has that much." },
  }
  local pourBtns = {}
  for i, p in ipairs(pours) do
    local b = Button(f, p[1], 86, 22, function()
      if p[2] == "all" then
        if not (armedAt and now() - armedAt <= CONFIRM_SECONDS) then
          armedAt = now(); TCF:PlaySound("click"); win:Refresh(); return
        end
        armedAt = nil
      end
      local amount = type(p[2]) == "function" and p[2]() or p[2]
      act(TCF:MonumentPour(amount))
    end)
    b:SetPoint("TOPLEFT", X + (i - 1) * 89, -126)
    b.label = p[1]
    Tip(b, function(tt)
      tt:AddLine(p[1], 1, 0.82, 0)
      tt:AddLine(p[3], 1, 1, 1, true)
      local s = TCF:ProfState()
      local amount = type(p[2]) == "function" and p[2]() or (p[2] == "all" and s.gold or TCF:MonumentNeed() or 0)
      tt:AddLine("Trade Gold: " .. TCF.GoldStr(amount), 0.8, 0.8, 0.8)
      tt:AddLine("Your Trade Gold is spent. Your spots, helpers and Renown stay as they are.", 0.7, 0.7, 0.7, true)
    end)
    pourBtns[i] = b
  end
  local nextText = Text(f, "GameFontHighlightSmall", nil, "LEFT"); nextText:SetPoint("TOPLEFT", X, -156); nextText:SetWidth(354)
  if nextText.SetSpacing then nextText:SetSpacing(2) end
  local poured = Text(f, "GameFontDisableSmall", nil, "LEFT"); poured:SetPoint("TOPLEFT", X, -198); poured:SetWidth(354)

  local line = f:CreateTexture(nil, "ARTWORK"); line:SetColorTexture(1, 0.82, 0.3, 0.25)
  line:SetPoint("TOPLEFT", 18, -226); line:SetSize(504, 1)

  ------------------------------------------------ the Goldsmith's Exchange
  local exIcon = f:CreateTexture(nil, "ARTWORK"); exIcon:SetSize(38, 38); exIcon:SetPoint("TOPLEFT", 20, -240)
  exIcon:SetTexture(TCF.Icon(EXCHANGE_ICON, "INV_Misc_Coin_02"))
  local exTitle = Text(f, "GameFontNormal", "The Goldsmith's Exchange", "LEFT"); exTitle:SetPoint("TOPLEFT", 68, -240)
  local exAbout = Text(f, "GameFontHighlightSmall", string.format("Trade your Trade Gold to a goblin goldsmith for TapCoins: up to %s a week " ..
    "for your whole account. A coin costs about 2 minutes of this cat's best gathering income, and each one bought that week " ..
    "costs a little more (the last about %d times the first).",
    TCF.Commas(TCF.EXCHANGE_WEEKLY), floor((1 + TCF.EXCHANGE_RISE) ^ (TCF.EXCHANGE_WEEKLY - 1) + 0.5)), "LEFT")
  exAbout:SetPoint("TOPLEFT", 68, -258); exAbout:SetWidth(452)
  local exStatus = Text(f, "GameFontHighlight", nil, "LEFT"); exStatus:SetPoint("TOPLEFT", 68, -296); exStatus:SetWidth(452)
  -- (1.8.0) 5,000 a week: Buy 100 and Buy 1,000, and Buy max takes as many as this cat can afford
  local buys = { { "Buy 1", 1 }, { "Buy 10", 10 }, { "Buy 100", 100 }, { "Buy 1,000", 1000 }, { "Buy max", "max" } }
  local buyBtns = {}
  for i, bdef in ipairs(buys) do
    local b = Button(f, bdef[1], 86, 22, function() act(TCF:ExchangeBuy(bdef[2])) end)
    b:SetPoint("TOPLEFT", 68 + (i - 1) * 89, -320)
    b.label = bdef[1]
    Tip(b, function(tt)
      tt:AddLine("The Goldsmith's Exchange", 1, 0.82, 0)
      if bdef[2] == "max" then tt:AddLine("Buys as many TapCoins as this cat can afford, up to what is left this week.", 1, 1, 1, true) end
      if not TCF:ExchangeOpen() then
        tt:AddLine(string.format("Opens when the Monument reaches tier %d.", TCF.EXCHANGE_MIN_TIER), 1, 1, 1, true)
        return
      end
      local n = bdef[2] == "max" and TCF:ExchangeMaxBuy() or min(bdef[2], TCF:ExchangeLeft())
      if n <= 0 then
        tt:AddLine(TCF:ExchangeLeft() <= 0 and "No more TapCoins this week. New ones after the weekly reset." or
          "This cat doesn't have enough Trade Gold for that.", 1, 1, 1, true)
      else
        tt:AddLine(string.format("%s TapCoins for %s Trade Gold.", TCF.Commas(n), TCF.GoldStr(TCF:ExchangeCost(n))), 1, 1, 1, true)
      end
      tt:AddLine("The price is set by the cat you are playing: a cat that earns more pays more, so every cat pays about the same time's work. Selling a business doesn't make coins cheaper.", 0.7, 0.7, 0.7, true)
    end)
    buyBtns[i] = b
  end
  local exNote = Text(f, "GameFontDisableSmall", "The weekly limit is for your whole account, so playing another cat doesn't sell you more. New coins after each weekly reset.", "LEFT")
  exNote:SetPoint("TOPLEFT", 68, -350); exNote:SetWidth(452)

  ------------------------------------------------ refresh
  local shownIcon
  local function draw()
    local tier = TCF:MonumentTier()
    local look = TCF.MonumentLook(tier)
    if shownIcon ~= look.key then
      shownIcon = look.key
      btn.tex:SetTexture(look.icon)
      statue:SetTexture(look.art)
    end
    if not f:IsShown() then armedAt = nil; return end
    for _, e in ipairs(decor) do if TCF:MonumentDecorOn(e.d) then e.t:Show() else e.t:Hide() end end
    local m = TCF:MonumentState()
    local s = TCF:ProfState()
    lookName:SetText(hex(look.color) .. look.name .. "|r")
    tierText:SetText(tier > 0 and string.format("Tier %d", tier) or "Not built yet")
    drawFriezes()
    bonus:SetText(tier > 0 and string.format("Every cat on your account earns |cff20ff20+%d%%|r Trade Gold.", pct(tier)) or
      "Raise the first tier and every cat on your account earns 1% more Trade Gold.")
    local need = TCF:MonumentNeed()
    if need then
      local cost = TCF.MonumentCost(tier + 1)
      bar:SetValue(max(0, min(1, m.progress / cost)))
      bar.text:SetText(string.format("Tier %d: %s / %s", tier + 1, TCF.FormatBig(m.progress), TCF.FormatBig(cost)))
      local coins = TCF.MonumentTierCoins(tier + 1)
      local nl = nextLines(tier)
      nextText:SetText(string.format("Next tier: +1%% Trade Gold for every cat and %s TapCoins.%s", U.coinStr(coins, 12), nl ~= "" and ("\n" .. nl) or ""))
    else
      bar:SetValue(1)
      bar.text:SetText("Finished")
      nextText:SetText("The Monument is finished. Nothing in Azeroth stands taller.")
    end
    local cl = TCF.CLASS_BY_KEY and TCF.CLASS_BY_KEY[TCF.db.class]
    poured:SetText(string.format("Your %s cat has poured %s. All your cats: %s.", cl and cl.name or "", TCF.GoldStr(m.byClass[TCF.db.class] or 0, 10), TCF.GoldStr(m.poured, 10)))
    local gold = s.gold or 0
    if armedAt and now() - armedAt > CONFIRM_SECONDS then armedAt = nil end
    for i, b in ipairs(pourBtns) do
      local ok = need ~= nil and gold >= 1
      if i == 4 then ok = need ~= nil and gold >= need and need > 0 end
      b:SetEnabled(ok)
      if i == 3 then b:SetText(armedAt and "Sure?" or b.label) end
    end
    -- the exchange
    local open = TCF:ExchangeOpen()
    local ex = TCF:ExchangeState()
    local left = TCF:ExchangeLeft()
    if not open then
      exStatus:SetText(string.format("|cffaaaaaaOpens when the Monument reaches tier %d.|r", TCF.EXCHANGE_MIN_TIER))
    elseif left <= 0 then
      exStatus:SetText(string.format("This week: %s of %s TapCoins bought. New coins after the weekly reset.", TCF.Commas(ex.bought), TCF.Commas(TCF.EXCHANGE_WEEKLY)))
    else
      exStatus:SetText(string.format("This week: %s of %s bought. Next coin: %s", TCF.Commas(ex.bought), TCF.Commas(TCF.EXCHANGE_WEEKLY), TCF.GoldStr(TCF:ExchangeCost(1))))
    end
    local maxN = open and TCF:ExchangeMaxBuy() or 0
    for i, b in ipairs(buyBtns) do
      local want = buys[i][2]
      b:SetEnabled(open and left > 0 and maxN >= (want == "max" and 1 or min(want, left)))
      if want == "max" then b:SetText(maxN > 0 and ("Buy " .. TCF.Commas(maxN)) or "Buy max") end
    end
  end
  page.monumentRefresh = function()
    local ok, err = pcall(draw)
    if not ok and not page.monumentErr then page.monumentErr = true; TCF:Print("Monument error: " .. tostring(err), true) end
  end
  page.monumentRefresh()
end
