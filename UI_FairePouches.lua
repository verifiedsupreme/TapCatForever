-- TapCatForever: Silas Darkmoon's offer for old Cat Treat Pouches (1.8.0) and the Darkmoon Faire's card in
-- the Shop's Chests view, where the pouch used to be sold. The rules are in FairePouches.lua.
--   TCF:ShowPouchTrade()            the window: Trade, Bundle or Keep them (once at login, then from the
--                                   Treasure Bag's old pouch rows and the Shop card)
--   TCF.UI.FaireShopCard(parent, x, y)   the Shop card (tickets, the Ticket Jar, a draw, old pouches)
local ADDON, TCF = ...
local floor, min, max = math.floor, math.min, math.max
local F = TCF.FAIRE

local PURPLE = { 0.62, 0.36, 0.95 }
local function plural(n, one, many) return n == 1 and one or many end
local function C(n) return TCF.Commas(n) end
local function tickets(n) return TCF.FaireTicketsWord and TCF.FaireTicketsWord(n) or (C(n) .. " Prize Tickets") end

---------------------------------------------------------------- the words of the offer
-- Silas's offer for the pouches the account holds now (also read by the tests)
function TCF:FairePouchOfferText()
  local f = self:FaireState()
  local total, can, boxes = self:FaireOldPouches()
  if total == 0 then
    return "Your cats have no old Cat Treat Pouches left. Thank you for visiting the Faire."
  end
  local held = string.format("Your cats are holding %s %s.", C(total), plural(total, "Cat Treat Pouch", "Cat Treat Pouches"))
  local trade
  if f.tradeLeft >= F.TRADE_ALLOWANCE then
    trade = string.format("I will trade them for Prize Tickets: %d tickets each, up to %s tickets for your account.", F.TRADE_TICKETS, C(F.TRADE_ALLOWANCE))
  elseif can > 0 then
    trade = string.format("I will trade them for Prize Tickets: %d tickets each, up to %s tickets for your account (%s of those are left).",
      F.TRADE_TICKETS, C(F.TRADE_ALLOWANCE), C(f.tradeLeft))
  else
    trade = string.format("I have already traded the %s tickets your account can get for pouches.", C(F.TRADE_ALLOWANCE))
  end
  return string.format("%s %s You can also bundle %d of them into an Adventurer's Strongbox, or keep them and open them as before.",
    held, trade, F.BUNDLE_SIZE)
end

-- the exact result of each button, one line each
function TCF:FairePouchOfferLines()
  local f = self:FaireState()
  local total, can, boxes = self:FaireOldPouches()
  local lines = {}
  if can > 0 then
    lines[#lines + 1] = string.format("|cffffd100Trade|r: %s %s for %s, lowest levels first, from all your cats. %s stay.",
      C(can), plural(can, "pouch", "pouches"), tickets(can * F.TRADE_TICKETS), C(total - can))
  else
    lines[#lines + 1] = "|cffffd100Trade|r: your account's trade allowance is used up."
  end
  if boxes > 0 then
    lines[#lines + 1] = string.format("|cffffd100Bundle|r: every %d pouches of the same level make one Adventurer's Strongbox of that level: %s %s from %s pouches. Leftovers stay.",
      F.BUNDLE_SIZE, C(boxes), plural(boxes, "Strongbox", "Strongboxes"), C(boxes * F.BUNDLE_SIZE))
  else
    lines[#lines + 1] = string.format("|cffffd100Bundle|r: no cat has %d pouches of the same level.", F.BUNDLE_SIZE)
  end
  lines[#lines + 1] = "|cffffd100Keep them|r: they stay in your cats' Treasure Bags as old pouches. Open them any time, or trade and bundle them later from the Treasure Bag."
  return lines
end

---------------------------------------------------------------- Silas's window
local function tradeTip(tt)
  local f = TCF:FaireState()
  local _, can = TCF:FaireOldPouches()
  tt:AddLine("Trade old pouches", 1, 0.82, 0)
  tt:AddLine(string.format("Silas takes old pouches from all your cats at once, lowest levels first, for %d Prize Tickets each. Your account can get up to %s tickets this way, ever: %s are left.",
    F.TRADE_TICKETS, C(F.TRADE_ALLOWANCE), C(f.tradeLeft)), 1, 1, 1, true)
  if can > 0 then tt:AddLine(string.format("Now: %s pouches for %s.", C(can), tickets(can * F.TRADE_TICKETS)), 0.88, 0.66, 1, true) end
  tt:AddLine("Trading in parts never pays more. 10 tickets buy a draw from Sayge's Darkmoon Deck.", 0.7, 0.7, 0.7, true)
end
local function bundleTip(tt)
  local _, _, boxes = TCF:FaireOldPouches()
  tt:AddLine("Bundle old pouches", 1, 0.82, 0)
  tt:AddLine(string.format("Every %d pouches of the same level in a cat's bag become one Adventurer's Strongbox of that level, for all your cats at once. Fewer than %d of a level stay as pouches. Strongboxes are never bundled further.",
    F.BUNDLE_SIZE, F.BUNDLE_SIZE), 1, 1, 1, true)
  if boxes > 0 then tt:AddLine(string.format("Now: %s %s.", C(boxes), plural(boxes, "Strongbox", "Strongboxes")), 0.88, 0.66, 1, true) end
end
TCF.FairePouchTradeTip, TCF.FairePouchBundleTip = tradeTip, bundleTip

function TCF:CreatePouchTrade()
  local U = TCF.UI
  local Text, Button, Tip = U.Text, U.Button, U.Tip
  local f = CreateFrame("Frame", "TapCatForeverPouchTrade", UIParent, U.BT)
  f:SetSize(440, 300); f:SetPoint("CENTER", 0, 60)
  f:SetFrameStrata("DIALOG"); f:SetToplevel(true)
  f:EnableMouse(true); f:SetMovable(true); f:RegisterForDrag("LeftButton")
  f:SetScript("OnDragStart", f.StartMoving); f:SetScript("OnDragStop", f.StopMovingOrSizing)
  if f.SetBackdrop then
    f:SetBackdrop(U.BACKDROP_DIALOG)
    if f.SetBackdropBorderColor then f:SetBackdropBorderColor(PURPLE[1], PURPLE[2], PURPLE[3], 1) end
  end
  f:Hide()
  if UISpecialFrames then tinsert(UISpecialFrames, "TapCatForeverPouchTrade") end
  local close = CreateFrame("Button", nil, f, "UIPanelCloseButton"); close:SetPoint("TOPRIGHT", -6, -6)
  -- a purple glow behind the ticket, the Faire's colour
  local glow = f:CreateTexture(nil, "BACKGROUND", nil, 3)
  glow:SetTexture("Interface\\Buttons\\CheckButtonHilight"); glow:SetBlendMode("ADD")
  glow:SetSize(80, 80); glow:SetPoint("TOPLEFT", 8, -8); glow:SetVertexColor(PURPLE[1], PURPLE[2], PURPLE[3])
  local icon = f:CreateTexture(nil, "ARTWORK"); icon:SetSize(44, 44); icon:SetPoint("TOPLEFT", 26, -26)
  icon:SetTexture(TCF.Icon(F.TICKET_ICON))
  f.title = Text(f, "GameFontNormalLarge", "Silas Darkmoon", "LEFT"); f.title:SetPoint("TOPLEFT", icon, "TOPRIGHT", 12, -2)
  f.sub = Text(f, "GameFontDisableSmall", "The Darkmoon Faire's owner", "LEFT"); f.sub:SetPoint("TOPLEFT", f.title, "BOTTOMLEFT", 0, -4)
  f.body = Text(f, "GameFontHighlight", nil, "LEFT"); f.body:SetPoint("TOPLEFT", 26, -84); f.body:SetWidth(388)
  if f.body.SetJustifyV then f.body:SetJustifyV("TOP") end
  f.lines = Text(f, "GameFontHighlightSmall", nil, "LEFT"); f.lines:SetPoint("TOPLEFT", 26, -160); f.lines:SetWidth(388)
  if f.lines.SetJustifyV then f.lines:SetJustifyV("TOP") end
  if f.lines.SetSpacing then f.lines:SetSpacing(3) end
  f.trade = Button(f, "Trade", 110, 24, function()
    TCF:FaireTradePouches(); f:Refresh()
  end)
  f.bundle = Button(f, "Bundle", 110, 24, function()
    TCF:FaireBundlePouches(); f:Refresh()
  end)
  f.keep = Button(f, "Keep them", 110, 24, function()
    TCF:FaireKeepPouches(); TCF:PlaySound("click"); f:Hide()
  end)
  f.bundle:SetPoint("BOTTOM", 0, 18)
  f.trade:SetPoint("RIGHT", f.bundle, "LEFT", -12, 0)
  f.keep:SetPoint("LEFT", f.bundle, "RIGHT", 12, 0)
  Tip(f.trade, tradeTip)
  Tip(f.bundle, bundleTip)
  Tip(f.keep, function(tt)
    tt:AddLine("Keep them", 1, 0.82, 0)
    tt:AddLine("Nothing changes. Your old pouches stay in your cats' Treasure Bags and open as before. The Treasure Bag's Trade and Bundle buttons bring this offer back.", 1, 1, 1, true)
  end)

  function f:Refresh()
    local total, can, boxes = TCF:FaireOldPouches()
    self.body:SetText(TCF:FairePouchOfferText())
    self.lines:SetText(total > 0 and table.concat(TCF:FairePouchOfferLines(), "\n") or "")
    self.trade:SetEnabled(can > 0)
    self.bundle:SetEnabled(boxes > 0)
    self.keep:SetText(total > 0 and "Keep them" or "Close")
    if TCF.bag and TCF.bag:IsShown() and TCF.bag.Refresh then TCF.bag:Refresh() end
  end
  f:SetScript("OnShow", function(s) s:Refresh() end)
  self.pouchTrade = f
  return f
end

function TCF:ShowPouchTrade()
  local f = self.pouchTrade or self:CreatePouchTrade()
  if f:IsShown() then f:Refresh() else f:Show() end
  return f
end

---------------------------------------------------------------- the Shop card
-- In the Chests view, where the Cat Treat Pouch used to be sold: Prize Tickets, the Ticket Jar, one
-- draw from Sayge's Darkmoon Deck and Silas's offer for old pouches. Returns the card (card:Refresh()).
function TCF.UI.FaireShopCard(parent, x, y)
  local U = TCF.UI
  local Text, Button, Tip, Panel = U.Text, U.Button, U.Tip, U.Panel
  local c = Panel(parent, 172, 240, 0.92)
  c:SetPoint("TOPLEFT", x, y)
  if c.SetBackdropBorderColor then c:SetBackdropBorderColor(PURPLE[1], PURPLE[2], PURPLE[3], 1) end
  local tint = c:CreateTexture(nil, "BACKGROUND", nil, 1); tint:SetColorTexture(PURPLE[1], PURPLE[2], PURPLE[3], 0.08)
  tint:SetPoint("TOPLEFT", 4, -4); tint:SetPoint("BOTTOMRIGHT", -4, 4)
  local hi = c:CreateTexture(nil, "BACKGROUND", nil, 2); hi:SetColorTexture(PURPLE[1], PURPLE[2], PURPLE[3], 0.18)
  hi:SetPoint("TOPLEFT", 4, -4); hi:SetPoint("TOPRIGHT", -4, -4); hi:SetHeight(52)
  local ic = c:CreateTexture(nil, "ARTWORK"); ic:SetSize(44, 44); ic:SetPoint("TOP", 0, -10)
  ic:SetTexture(TCF.Icon(F.TICKET_ICON))
  local glow = c:CreateTexture(nil, "BACKGROUND", nil, 3)
  glow:SetTexture("Interface\\Buttons\\CheckButtonHilight"); glow:SetBlendMode("ADD")
  glow:SetSize(72, 72); glow:SetPoint("CENTER", ic, "CENTER"); glow:SetVertexColor(PURPLE[1], PURPLE[2], PURPLE[3])
  local n = Text(c, "GameFontNormal", "Darkmoon Faire", "CENTER"); n:SetPoint("TOP", 0, -58); n:SetWidth(160)
  n:SetHeight(28); if n.SetJustifyV then n:SetJustifyV("TOP") end
  local d = Text(c, "GameFontDisableSmall", "Prize Tickets replace the Cat Treat Pouch. Never sold for TapCoins.", "CENTER")
  d:SetPoint("TOP", 0, -76); d:SetWidth(156); d:SetHeight(50); if d.SetJustifyV then d:SetJustifyV("TOP") end
  c.info = Text(c, "GameFontHighlightSmall", nil, "LEFT"); c.info:SetPoint("TOPLEFT", 14, -126); c.info:SetWidth(148)
  if c.info.SetSpacing then c.info:SetSpacing(1) end
  c.draw = Button(c, "Draw a card", 156, 24, function()
    local ok, why = TCF:FaireDraw(1)
    if not ok and why == "tickets" then TCF:Print(string.format("A draw costs %d Prize Tickets.", F.TICKETS_PER_DRAW), true) end
    TCF:PlaySound("click")
  end)
  c.draw:SetPoint("BOTTOM", 0, 34)
  c.old = Button(c, "Old pouches", 156, 20, function() TCF:ShowPouchTrade(); TCF:PlaySound("click") end)
  c.old:SetPoint("BOTTOM", 0, 10)
  local function tip(tt)
    tt:AddLine("Darkmoon Faire Prize Tickets", 1, 0.82, 0)
    tt:AddLine("The Cat Treat Pouch no longer drops or sells. Daily quests, Adventure fighting, expeditions, fishing, class achievements and profession milestones pay Prize Tickets instead.", 1, 1, 1, true)
    if TCF.FaireJarTip then TCF:FaireJarTip(tt) end
    tt:AddLine(string.format("%d tickets buy a draw from Sayge's Darkmoon Deck: Darkmoon cards, Faire prizes and a featured Legendary. The odds and pity are always shown with the deck.", F.TICKETS_PER_DRAW), 1, 1, 1, true)
    tt:AddLine("Tickets are never sold for TapCoins, and the Casino never pays or takes them.", 0.7, 0.7, 0.7, true)
  end
  Tip(c, tip); Tip(c.draw, tip)
  Tip(c.old, function(tt)
    tt:AddLine("Old Cat Treat Pouches", 1, 0.82, 0)
    tt:AddLine("Pouches from before the Faire stay yours. Silas Darkmoon trades them for Prize Tickets or bundles them into Adventurer's Strongboxes, or you keep them and open them as before.", 1, 1, 1, true)
  end)

  function c:Refresh()
    local f = TCF:FaireState()
    local jar, cap = TCF:FaireJar()
    local old = TCF:FaireOldPouches()
    local lines = {
      string.format("Tickets: |c%s%s|r", TCF.FAIRE_TICKET_HEX or "ffffffff", C(f.tickets)),
      string.format("Ticket Jar: %d of %d today", jar, cap),
    }
    if old > 0 then lines[#lines + 1] = string.format("Old pouches: %s", C(old)) end
    self.info:SetText(table.concat(lines, "\n"))
    self.draw:SetText(string.format("Draw a card (%d)", F.TICKETS_PER_DRAW))
    self.draw:SetEnabled(f.tickets >= F.TICKETS_PER_DRAW)
    self.old:SetShown(old > 0)
  end
  return c
end
