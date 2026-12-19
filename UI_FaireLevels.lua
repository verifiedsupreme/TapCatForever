-- TapCatForever: Professor Paleo's raise dialog and Lhara's Wild Cards (1.9.1, deck levels). The rules are
-- FaireLevels.lua; the Album rows, their glow and the raise moment are UI_Faire.lua's.
--
--   TCF:FaireOpenRaise(key)            the Album with Paleo's raise dialog for a deck
--   TCF.UI.FaireRaiseDialog(v, p)      built once on the Album page (p)
--   TCF.UI.FaireWildRows(v, p, y)      Lhara's Wild Cards: a row a deck, on Lhara's Curios page (p)
--
-- The dialog shows the deck's next level, its 8 cards with "Spare" or the Wild Card that stands in, what the
-- level pays (a Heroic Cache, TapCoins, Faire Tokens, and any Collector Level reward or the Eternal edition),
-- and one button: Raise, or Raise with Wild Cards when the tokens cover them. The Wild Cards are bought and
-- used up by that raise, so they never become Spares.
local ADDON, TCF = ...

local F = TCF.FAIRE
local floor, min, max = math.floor, math.min, math.max
local GOLD = { 1.00, 0.80, 0.25 }
local TOKEN = "INV_Misc_Coin_17"
local COIN = "INV_Misc_Coin_01"

local function C(n) return TCF.Commas(n) end
local function enable(b, on)
  on = on and true or false
  b.on = on
  if b.SetEnabled then b:SetEnabled(on) end
  if b.parts then TCF.UI.Night.Enable(b, on) end
end

-- what Paleo says as you raise a deck to Level `to`
local function quote(to)
  if to >= F.LEVEL_MAX then return "\"The final edition. In all my years I have seen few Eternal decks.\"" end
  if to == 2 then return "\"A fine deck. Gilded frames suit it, I think. Shall we?\"" end
  return string.format("\"Splendid. Let us see this deck reach Level %d.\"", to)
end

---------------------------------------------------------------- opening it
function TCF:FaireOpenRaise(key)
  if not F.DECK_BY_KEY[key] then return nil end
  local v = self:ShowFaire("album")
  local dlg = v and v.pages and v.pages.album and v.pages.album.dialog
  if dlg then dlg:Open(key) end
  return dlg
end

---------------------------------------------------------------- the raise dialog
function TCF.UI.FaireRaiseDialog(v, p)
  local U = TCF.UI
  local Text, Button, Tip = U.Text, U.Button, U.Tip
  local MiniCard = U.FaireMiniCard
  local N = TCF.UI.Night
  local dlg = N.Plush(p, 536, 394, { glow = GOLD, glowA = 0.2 })
  dlg:SetPoint("TOPLEFT", 12, -2)
  dlg.over = true   -- (it opens over the Album's rows on purpose)
  if dlg.SetFrameLevel and p.GetFrameLevel then pcall(dlg.SetFrameLevel, dlg, (p:GetFrameLevel() or 1) + 30) end
  dlg:EnableMouse(true)
  dlg:Hide()

  -- (review) the night look: Professor Paleo's name on a wooden sign, his words in lavender under it, the
  -- headings in Morpheus, and the words placed so no band of the panel is left empty
  dlg.sign = N.Sign(dlg, "Professor Paleo", 200, 15)
  dlg.sign:SetPoint("TOP", 0, -4)
  dlg.quote = N.Text(dlg, "plain", 11, "CENTER", N.LAV); dlg.quote:SetPoint("TOP", 0, -58); dlg.quote:SetWidth(480)
  local div = dlg:CreateTexture(nil, "ARTWORK"); div:SetColorTexture(N.LAV[1], N.LAV[2], N.LAV[3], 0.25)
  div:SetSize(508, 1); div:SetPoint("TOPLEFT", 14, -76)

  -- the deck's Ace, big, in its frame
  dlg.bigGlow = N.Glow(dlg, "BORDER", 1, GOLD, 0.35); dlg.bigGlow:SetSize(130, 150)
  dlg.big = MiniCard(dlg, v, 72); dlg.big:SetPoint("TOPLEFT", 20, -86)
  dlg.bigGlow:SetPoint("CENTER", dlg.big, "CENTER")
  dlg.big:EnableMouse(false)
  dlg.bigCap = N.Text(dlg, "bold", 10, "CENTER", N.GOLD); dlg.bigCap:SetPoint("TOP", dlg.big, "BOTTOM", 0, -6); dlg.bigCap:SetWidth(88)
  if dlg.bigCap.SetJustifyV then dlg.bigCap:SetJustifyV("TOP") end

  dlg.head = N.Text(dlg, "title", 16, "LEFT", N.GOLD); dlg.head:SetPoint("TOPLEFT", 112, -84); dlg.head:SetWidth(410)
  dlg.sub = N.Text(dlg, "plain", 11, "LEFT", N.CREAM); dlg.sub:SetPoint("TOPLEFT", 112, -104); dlg.sub:SetWidth(410)
  dlg.cards = {}
  for i = 1, 8 do
    local mc = MiniCard(dlg, v, 34); mc:SetPoint("TOPLEFT", 112 + (i - 1) * 50, -122)
    mc.cap = Text(dlg, "GameFontHighlightSmall", nil, "CENTER"); mc.cap:SetPoint("TOP", mc, "BOTTOM", 0, -3); mc.cap:SetWidth(50)
    if mc.cap.SetJustifyV then mc.cap:SetJustifyV("TOP") end
    Tip(mc, function(tt, s)
      U.FaireCardTip(tt, s)
      if s.wild then tt:AddLine(string.format("No Spare: a Wild Card stands in for it, %s Faire Tokens. It is used up by this raise.", C(s.wild)), 0.88, 0.66, 1, true) end
    end)
    dlg.cards[i] = mc
  end

  dlg.brings = N.Text(dlg, "title", 15, "LEFT", N.GOLD); dlg.brings:SetPoint("TOPLEFT", 112, -216)
  dlg.lines = {}
  for i = 1, 5 do
    local ic = dlg:CreateTexture(nil, "ARTWORK"); ic:SetSize(16, 16); ic:SetPoint("TOPLEFT", 112, -236 - (i - 1) * 17)
    local t = N.Text(dlg, "plain", 12, "LEFT", N.CREAM); t:SetPoint("LEFT", ic, "RIGHT", 6, 0); t:SetWidth(386)
    if t.SetWordWrap then t:SetWordWrap(false) end
    dlg.lines[i] = { icon = ic, text = t }
  end
  -- (the footnote sits under the last line it brings: placed in Update)
  dlg.foot = N.Text(dlg, "plain", 10, "LEFT", N.LAV); dlg.foot:SetPoint("TOPLEFT", 112, -296); dlg.foot:SetWidth(410)
  if dlg.foot.SetJustifyV then dlg.foot:SetJustifyV("TOP") end

  dlg.close = N.Button(dlg, "Not now", 88, 28, "plum", function() dlg:Hide(); TCF:PlaySound("click") end, 12)
  dlg.close:SetPoint("BOTTOMRIGHT", -14, 8)
  dlg.go = N.Button(dlg, "Raise", 240, 32, "amber", function()
    local key = dlg.key
    if not key then return end
    local res, why = TCF:FaireRaise(key, true)
    if res then
      dlg:Hide()
    elseif why == "tokens" then
      local n = TCF:FaireRaiseNeeds(key)
      -- (a click that didn't work: an orange "why" notice, notes/1.9.1/qol.md)
      TCF:Notice(string.format("The Wild Cards for this raise cost %s Faire Tokens. You have %s.", C(n.cost), C(TCF:FaireTokens())), "why")
    end
  end)
  dlg.go:SetPoint("RIGHT", dlg.close, "LEFT", -8, 0)
  Tip(dlg.go, function(tt)
    local n = dlg.key and TCF:FaireRaiseNeeds(dlg.key)
    tt:AddLine("Professor Paleo's raise", 1, 0.82, 0)
    tt:AddLine("Takes one Spare of each card. Lhara's Wild Cards stand in for any that have none, for Faire Tokens, and are used up by the raise: they never become Spares.", 1, 1, 1, true)
    if n and not n.why and not n.afford then tt:AddLine(string.format("You need %s more Faire Tokens for the Wild Cards.", C(n.cost - TCF:FaireTokens())), 1, 0.4, 0.4, true) end
  end)

  local function line(i, iconName, text)
    local l = dlg.lines[i]
    if not text then l.icon:Hide(); l.text:Hide(); return end
    l.icon:Show(); l.text:Show()
    l.icon:SetTexture(iconName:find("\\", 1, true) and iconName or TCF.Icon(iconName))
    l.text:SetText(text)
  end

  function dlg:Open(key)
    self.key = key
    self:Show()
    self:Update()
  end

  function dlg:Update()
    local key = self.key
    local d = key and F.DECK_BY_KEY[key]
    if not d then self:Hide(); return end
    local f = TCF:FaireState()
    local n = TCF:FaireRaiseNeeds(key)
    if n.why then self:Hide(); return end   -- not turned in, or Eternal already
    local L, to = n.level, n.level + 1
    self.quote:SetText(quote(to))
    local ace = d.cards[#d.cards]
    self.big:Set(ace, max(1, f.album[ace.id] or 0), 0, true)
    local ed = TCF.FaireEdition(L)
    self.bigCap:SetText(string.format("%s deck\nLevel %d%s", d.name, L, ed and (", " .. ed.name) or ""))
    self.head:SetText(string.format("Raise %s: Level %d to %s", d.name, L, to >= F.LEVEL_MAX and "Eternal" or ("Level " .. to)))
    self.sub:SetText(string.format("Takes one Spare of each of its %d cards.", #d.cards))
    local miss = {}
    for _, c in ipairs(n.missing) do miss[c.id] = true end
    for i, mc in ipairs(self.cards) do
      local c = d.cards[i]
      mc:Set(c, max(1, f.album[c.id] or 0), 0, true)
      if miss[c.id] then
        mc.wild = TCF.FaireWildPrice(c.rarity, L)
        mc:SetAlpha(0.4)
        mc.cap:SetText(string.format("|cffe0a8ffWild Card|r\n%s%s|r", n.afford and "|cffffffff" or "|cffff6060", C(mc.wild)))
      else
        mc.wild = nil
        mc:SetAlpha(1)
        mc.cap:SetText("|cff40ff40Spare|r")
      end
    end
    self.brings:SetText((to >= F.LEVEL_MAX and "Eternal" or ("Level " .. to)) .. " brings")
    local cls = TCF.CLASS_BY_KEY[TCF:FaireDealFor()]
    local heroic = TCF.CHEST_BY_KEY and TCF.CHEST_BY_KEY[F.PRIZE_CHEST]
    local k = 1
    line(k, heroic and heroic.icon or "INV_Box_04", string.format("A Heroic Cache for your %s cat", cls and cls.name or "")); k = k + 1
    if TCF.FaireNewDay(f.raiseDay[key]) then
      line(k, COIN, string.format("%s TapCoins", C(TCF.FaireLevelCoins(to))))
    else
      line(k, COIN, "|cffaaaaaaNo TapCoins: this deck's raise paid them today|r")
    end
    k = k + 1
    line(k, TOKEN, string.format("%s Faire Tokens", C(TCF.FaireLevelTokens(to)))); k = k + 1
    local cl = TCF:FaireCollectorLevel() + 1
    if cl % F.COLLECTOR_BOX_EVERY == 0 then
      local t = TCF.FaireCollectorTitle(cl)
      line(k, F.DECK_BOX_ICON, string.format("Collector Level %d: a Darkmoon Deck Box%s", cl, t and string.format(" and the title \"%s\"", t) or "")); k = k + 1
    end
    if to >= F.LEVEL_MAX then
      line(k, d.emblem, string.format("|cffbfe6ffThe title \"%s%s\"|r", F.ETERNAL_PREFIX, d.title)); k = k + 1
    elseif to == 2 then
      line(k, d.emblem, "|cffffd100Gilded frames for every card in the deck|r"); k = k + 1
    end
    for i = k, #self.lines do line(i, nil, nil) end
    self.foot:ClearAllPoints(); self.foot:SetPoint("TOPLEFT", 112, -236 - (k - 1) * 17 - 8)
    local tokens = f.tokens
    local foot = string.format("Collector Level %d to %d. You have %s Faire Tokens", cl - 1, cl, C(tokens))
    if #n.missing > 0 then
      foot = foot .. (n.afford and string.format("; the Wild %s %s.", #n.missing == 1 and "Card uses" or "Cards use", C(n.cost))
        or string.format("; you need %s more for the Wild %s.", C(n.cost - tokens), #n.missing == 1 and "Card" or "Cards"))
    else
      foot = foot .. "."
    end
    if to < F.LEVEL_MAX and TCF.FaireLevelCoins(to) < F.LEVEL_COINS_CAP then
      foot = foot .. string.format(" Each level pays %d more TapCoins, up to %s.", F.LEVEL_COINS_STEP, C(F.LEVEL_COINS_CAP))
    end
    self.foot:SetText(foot)
    local m = #n.missing
    self.go:SetText(m == 0 and "Raise" or (m == 1 and "Raise with a Wild Card" or string.format("Raise with %d Wild Cards", m)))
    enable(self.go, n.afford)
  end
  return dlg
end

---------------------------------------------------------------- Lhara's Wild Cards
-- A row for each deck on Lhara's Curios page: its level, what its next raise is missing and what the Wild
-- Cards for it cost, and a button to Professor Paleo's raise dialog.
function TCF.UI.FaireWildRows(v, p, y)
  local U = TCF.UI
  local Text, Button, Tip = U.Text, U.Button, U.Tip
  local box = CreateFrame("Frame", nil, p); box:SetPoint("TOPLEFT", 12, y); box:SetSize(536, 128)
  local rateLine = string.format("Uncommon %d, Rare %d, an Eight %d and an Ace %d Faire Tokens, and a tenth more for each level the deck has past 1.",
    F.WILD_PRICE[2], F.WILD_PRICE[3], F.WILD_PRICE[4], F.WILD_PRICE[5])
  local function wildTip(tt, d)
    tt:AddLine("Lhara's Wild Cards", 1, 0.82, 0)
    tt:AddLine("A Wild Card stands in for a card with no Spare in one of Professor Paleo's raises, and is used up by it: it never becomes a Spare.", 1, 1, 1, true)
    tt:AddLine(rateLine, 0.88, 0.66, 1, true)
    if d then
      local n = TCF:FaireRaiseNeeds(d.key)
      if not n.why and #n.missing > 0 then
        for _, c in ipairs(n.missing) do tt:AddLine(string.format("%s: %s", c.name, C(TCF.FaireWildPrice(c.rarity, n.level))), 0.85, 0.85, 0.85) end
      end
    end
  end
  box.rows = {}
  for i, d in ipairs(F.DECKS) do
    -- (review) a little plush row in the deck's colour, like the Album's rows
    local r = TCF.UI.Night.Plush(box, 536, 29, { stitch = false, corner = 10,
      tint = { 0.62 + d.color[1] * 0.3, 0.58 + d.color[2] * 0.3, 0.66 + d.color[3] * 0.3 } })
    r:SetPoint("TOPLEFT", 0, -(i - 1) * 31)
    local em = r:CreateTexture(nil, "ARTWORK"); em:SetSize(20, 20); em:SetPoint("LEFT", 8, 0); em:SetTexture(TCF.Icon(d.emblem))
    r.name = Text(r, "GameFontNormal", nil, "LEFT"); r.name:SetPoint("LEFT", 34, 0); r.name:SetWidth(126)
    TCF.UI.Night.Font(r.name, "bold", 12)
    r.need = Text(r, "GameFontHighlightSmall", nil, "LEFT"); r.need:SetPoint("LEFT", 162, 0); r.need:SetWidth(290)
    if r.need.SetWordWrap then r.need:SetWordWrap(false) end
    r.btn = TCF.UI.Night.Button(r, "Raise", 70, 22, "plum", function() TCF:FaireOpenRaise(d.key) end, 11)
    r.btn:SetPoint("RIGHT", -6, 0)
    r:EnableMouse(true)
    Tip(r, function(tt) wildTip(tt, d) end)
    Tip(r.btn, function(tt)
      tt:AddLine("Professor Paleo's raise", 1, 0.82, 0)
      tt:AddLine(string.format("Opens the raise for your %s deck in the Album, with any Wild Cards it needs.", d.name), 1, 1, 1, true)
    end)
    r.deck = d
    box.rows[i] = r
  end
  function box:Update()
    local tokens = TCF:FaireTokens()
    for _, r in ipairs(self.rows) do
      local d = r.deck
      local n = TCF:FaireRaiseNeeds(d.key)
      r.btn:Show()   -- (hidden for an Eternal deck: nothing left to raise)
      r.name:SetText(n.level > 0 and string.format("%s  |cffffffffLv %d|r", d.name, n.level) or d.name)
      r.name:SetTextColor(d.color[1], d.color[2], d.color[3])
      if n.why == "turnin" then
        r.need:SetText("|cff999999Turn the full deck in at Professor Paleo's first|r")
        enable(r.btn, false)
      elseif n.why == "eternal" then
        r.need:SetText("|cffbfe6ffEternal, the final edition|r")
        enable(r.btn, false)
        r.btn:Hide()
      elseif n.ready then
        r.need:SetText("|cff40ff40Ready to raise, no Wild Cards needed|r")
        enable(r.btn, true)
      else
        local m = #n.missing
        r.need:SetText(string.format("%s: %s for %s%s|r", TCF.FaireMissingText(n.missing), m == 1 and "a Wild Card" or (m .. " Wild Cards"),
          tokens >= n.cost and "|cffffffff" or "|cffff6060", C(n.cost)))
        enable(r.btn, true)
      end
    end
  end
  box:Hide()
  return box
end
