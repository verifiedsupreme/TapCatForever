-- TapCatForever: the daily quests' Faire parts (1.8.0, 1.9.1). A reroll button on each daily quest row, one
-- line under the dailies for Silas's Purse that leads to the Ticket Booth (1.9.1; it was a strip with the
-- Purse, the coffer and the punch card), the Ticket Booth itself (the Faire side's first page: Silas's
-- Purse, Yebb Neblegear's Time-Lock Coffer with its three brass gauges, the Faire Week punch card with any
-- Deck Box waiting, the Ticket Jar and Silas's old pouches) and the weekly quest picker.
-- UI.lua builds the Quests side and calls TCF.UI.BountyRow / TCF.UI.PurseLine / TCF.UI.WeeklyPicker;
-- UI_Faire.lua calls TCF.UI.TicketBooth for its "booth" page. The rules are FaireBounties.lua.
--
-- Nothing is created while anything plays: the Purse line and the Booth each have one OnUpdate (it only
-- runs while they show), every texture is made once, and text is only formatted once a second.
local ADDON, TCF = ...

local F = TCF.FAIRE
local floor, min, max, sin, cos, pi = math.floor, math.min, math.max, math.sin, math.cos, math.pi
local ART = TCF.ART_PATH .. "faire\\"
local GLOW = TCF.ART_PATH .. "casino\\glow"
local SPARK = TCF.ART_PATH .. "casino\\sparkle"
local PURPLE = { 0.62, 0.36, 1.00 }
local GOLD = { 1.00, 0.80, 0.25 }
local GAUGE_MIN, GAUGE_MAX = -0.75 * pi, 0.75 * pi   -- the dial's sweep (needle up is 0)

local rows = {}   -- the daily rows, for the reroll flash (played by the Purse line)

-- asks first (the Faire's Yes / No box, shared with UI_Faire.lua); runs fn on Yes
local function confirm(text, fn)
  if StaticPopup_Show and StaticPopupDialogs then
    StaticPopupDialogs.TAPCATFOREVER_FAIRE = StaticPopupDialogs.TAPCATFOREVER_FAIRE or {
      text = "%s", button1 = YES or "Yes", button2 = NO or "No",
      OnAccept = function(_, data) if type(data) == "table" and data.fn then data.fn() end end,
      timeout = 0, whileDead = true, hideOnEscape = true,
    }
    local dlg = StaticPopup_Show("TAPCATFOREVER_FAIRE", text)
    if dlg then dlg.data = { fn = fn } end
  else
    fn()
  end
end
TCF.UI.FaireConfirm = confirm

-- "2h 05m", "12m", "under a minute"
local function hm(secs)
  secs = max(0, floor(secs))
  local h, m = floor(secs / 3600), floor(secs % 3600 / 60)
  if h > 0 then return string.format("%dh %02dm", h, m) end
  if m > 0 then return string.format("%dm", m) end
  return "under a minute"
end
TCF.FaireHM = hm

local function easeOut(p) return 1 - (1 - p) ^ 3 end

---------------------------------------------------------------- the daily rows
local WHY = {
  claimed = "This quest is already claimed.",
  done = "This quest is finished. Claim it instead.",
  coins = "You don't have enough TapCoins for another reroll today.",
  none = "There is no other quest to swap in right now.",
}

function TCF.UI.BountyRow(r, i)
  local U = TCF.UI
  r.reroll = U.Button(r, "Reroll", 84, 22, function()
    local ok, why = TCF:RerollBounty(i)
    if not ok and WHY[why] then TCF:Notice(WHY[why], "why") end
  end)
  r.reroll:SetPoint("RIGHT", r.claim, "LEFT", -6, 0)
  r.idle = U.Text(r, "GameFontDisableSmall", nil, "LEFT")
  r.idle:SetPoint("LEFT", r.name, "RIGHT", 6, 0)
  r.flash = r:CreateTexture(nil, "BACKGROUND", nil, 4)
  r.flash:SetTexture(GLOW); r.flash:SetBlendMode("ADD")
  r.flash:SetPoint("TOPLEFT", 2, -2); r.flash:SetPoint("BOTTOMRIGHT", -2, 2)
  r.flash:SetVertexColor(PURPLE[1], PURPLE[2], PURPLE[3]); r.flash:SetAlpha(0); r.flash:Hide()
  r.flashT = -1
  U.Tip(r.reroll, function(tt)
    tt:AddLine("Reroll this quest", 1, 0.82, 0)
    tt:AddLine("Swap it for a different daily quest with the same goal tier, so it pays the same Prize Tickets. A quest that fills while your cat fights is swapped for another one that does, if it was the only one.", 1, 1, 1, true)
    local rc = F.REROLL_COSTS
    tt:AddLine(string.format("Your first reroll each day is free. After that they cost %s, %s, then %s TapCoins each.",
      TCF.Commas(rc[1]), TCF.Commas(rc[2]), TCF.Commas(rc[#rc])), 1, 1, 1, true)
    local cost = TCF:BountyRerollCost()
    tt:AddLine(cost > 0 and string.format("Next reroll: %s TapCoins", TCF.Commas(cost)) or "Next reroll: free", 0.4, 1, 0.4)
    local ok, why = TCF:CanRerollBounty(i)
    if not ok and WHY[why] then tt:AddLine(WHY[why], 1, 0.4, 0.4, true) end
  end)
  r:EnableMouse(true)
  U.Tip(r, function(tt)
    local q = r.quest
    if not q then return end
    tt:AddLine(q.name, 1, 0.82, 0)
    tt:AddLine(q.desc, 1, 1, 1, true)
    local tk = TCF.QuestTickets(q)
    tt:AddLine(string.format("Pays %d TapCoins%s.", q.reward, tk and string.format(" and %d Prize Tickets", tk) or ""), 0.4, 1, 0.4, true)
    if TCF.QUEST_IDLE[q.counter] then
      tt:AddLine("This one fills by itself while your cat fights in Adventure, even during a flight or a crafting queue.", 0.55, 0.8, 1, true)
    end
    if TCF.QUEST_DELIVERY and TCF.QUEST_DELIVERY[q.counter] then
      -- (1.9.0) a delivery is never paid at the reset: it would have to take goods nobody handed over
      tt:AddLine("Claim it to hand the goods over. A delivery is not paid out at the daily reset, and the goods stay in your Bag.", 1, 0.7, 0.4, true)
    else
      tt:AddLine("Finished but not claimed at the daily reset? It is paid out for you then, with its full rewards.", 0.7, 0.7, 0.7, true)
    end
  end)
  r.rowIndex = i
  function r:BountyUpdate(quest, prog)
    local open = not quest.claimed and prog < quest.goal
    self.reroll:SetShown(open)
    if open then
      local cost = TCF:BountyRerollCost()
      self.reroll:SetText(cost > 0 and "Reroll" or "Free reroll")
      self.reroll:SetEnabled((TCF:CanRerollBounty(i)) and true or false)
    end
    self.idle:SetText(TCF.QUEST_IDLE[quest.counter] and not quest.claimed and "|cff88ccff(fills while your cat fights)|r" or "")
  end
  rows[i] = r
  return r
end

---------------------------------------------------------------- (1.9.1) the Purse line on the Quests side
-- One line under the daily quests: how far today's Silas's Purse is, or that Yebb's coffer is ready to
-- open, and a button to the Ticket Booth on the Faire side, where the Purse, the coffer and the punch card
-- live. Its OnUpdate (only while the Quests side shows) plays the Purse's swell and a rerolled quest's flash.
-- The line is one line, 356 px wide, with no word wrap: keep every text within 60 characters (the
-- longest, the 0 of 3 one, is about 320 px; tools/tests/test_faire_sides.py checks the length).
local function purseLineText()
  local c, g = TCF:FaireCoffer()
  if c and g >= 2 then
    return string.format("Yebb's coffer is %s. Open it at the Ticket Booth.", F.COFFER_GRADES[g].name), true
  end
  if TCF:FairePurseGiven() then
    return "Silas's Purse: 3 of 3, given today. Back after the reset.", false
  end
  local q = TCF.db.quests
  local n = TCF.FaireBountiesClaimed(q and q.daily)
  return string.format("Silas's Purse: %d of 3. Finish all three for %d more tickets.", n, F.PURSE_TICKETS), false
end
TCF.FairePurseLineText = purseLineText

local function purseTip(tt)
  tt:AddLine("Silas's Purse", 1, 0.82, 0)
  tt:AddLine(string.format("Claim all three of the day's daily quests and Silas Darkmoon hands you his Purse: %s TapCoins, %d Prize Tickets, Yebb Neblegear's Time-Lock Coffer and a stamp on your Faire Week punch card.",
    TCF.Commas(F.PURSE_COINS), F.PURSE_TICKETS), 1, 1, 1, true)
  tt:AddLine("Finished quests you haven't claimed are paid out for you at the daily reset, Purse included, so a day of fighting is never lost. Deliveries of mine goods are the one exception: claim them yourself.", 0.4, 1, 0.4, true)
  local q = TCF.db.quests
  local n = TCF.FaireBountiesClaimed(q and q.daily)
  tt:AddLine(TCF:FairePurseGiven() and "Today's Purse: given." or string.format("Today: %d of 3 claimed.", n), 0.88, 0.66, 1)
end

function TCF.UI.PurseLine(parent, win)
  local U = TCF.UI
  local Text, Button, Tip = U.Text, U.Button, U.Tip
  local s = U.Panel(parent, 508, 28, 0.9)
  if s.SetBackdropBorderColor then s:SetBackdropBorderColor(PURPLE[1], PURPLE[2], PURPLE[3], 0.9) end
  local tint = s:CreateTexture(nil, "BACKGROUND", nil, 1)
  tint:SetColorTexture(PURPLE[1], PURPLE[2], PURPLE[3], 0.10); tint:SetPoint("TOPLEFT", 4, -4); tint:SetPoint("BOTTOMRIGHT", -4, 4)
  local glow = s:CreateTexture(nil, "BACKGROUND", nil, 2); glow:SetTexture(GLOW); glow:SetBlendMode("ADD")
  glow:SetPoint("TOPLEFT", 2, -2); glow:SetPoint("BOTTOMRIGHT", -2, 2); glow:SetVertexColor(GOLD[1], GOLD[2], GOLD[3]); glow:SetAlpha(0)
  local purse = s:CreateTexture(nil, "ARTWORK"); purse:SetSize(22, 22); purse:SetPoint("CENTER", s, "LEFT", 18, 0)
  purse:SetTexture(F.PURSE_ICON)
  local text = Text(s, "GameFontHighlightSmall", nil, "LEFT"); text:SetPoint("LEFT", 34, 0); text:SetWidth(356)
  if text.SetWordWrap then text:SetWordWrap(false) end
  local go = Button(s, "Ticket Booth >", 108, 20, function() TCF:ShowFaire("booth"); TCF:PlaySound("click") end)
  go:SetPoint("RIGHT", -6, 0)
  if go.SetNormalFontObject then go:SetNormalFontObject("GameFontNormalSmall"); go:SetHighlightFontObject("GameFontHighlightSmall") end
  s.text, s.go, s.purse = text, go, purse
  s:EnableMouse(true)
  Tip(s, purseTip)
  Tip(go, function(tt)
    tt:AddLine("Ticket Booth", 1, 0.82, 0)
    tt:AddLine("On the Darkmoon Faire side: Silas's Purse, Yebb's Time-Lock Coffer, the Faire Week punch card, the Ticket Jar and Silas's old pouches.", 1, 1, 1, true)
    local c, g = TCF:FaireCoffer()
    if c and g >= 2 then tt:AddLine(string.format("Yebb's coffer is %s. Open it there.", F.COFFER_GRADES[g].name), 0.4, 1, 0.4, true) end
    if TCF:FaireState().deckBoxes > 0 then tt:AddLine("A Darkmoon Deck Box is waiting there.", 0.4, 1, 0.4, true) end
  end)
  local fx = { purse = -1, t = 0, ready = false }
  function s:Update()
    local t, ready = purseLineText()
    self.text:SetText(ready and ("|cffffd100" .. t .. "|r") or t)
    fx.ready = ready
    local q = TCF.db.quests
    purse:SetDesaturated(not ready and not TCF:FairePurseGiven() and TCF.FaireBountiesClaimed(q and q.daily) == 0)
    -- the Purse arriving and a rerolled quest play here, where they happened (the Faire side's Ticket
    -- Booth plays the coffer and the stamp)
    if not win.faireOn then
      if TCF.fairePurseFx then TCF.fairePurseFx = nil; fx.purse = 0 end
      if TCF.faireRerollFx then
        local r = rows[TCF.faireRerollFx]
        TCF.faireRerollFx = nil
        if r then r.flashT = 0; r.flash:Show() end
      end
    end
  end
  s:SetScript("OnUpdate", function(_, e)
    fx.t = fx.t + e
    -- a coffer ready to open breathes gold; the Purse arriving is a purple swell
    local a = fx.ready and (0.25 + 0.2 * sin(fx.t * 2.4)) or 0
    if fx.purse >= 0 then
      fx.purse = fx.purse + e
      local p = fx.purse
      local sc = 1 + 0.4 * sin(min(1, p / 0.45) * pi)
      purse:SetSize(22 * sc, 22 * sc)
      glow:SetVertexColor(PURPLE[1], PURPLE[2], PURPLE[3])
      a = p < 0.2 and p / 0.2 or max(0, 1 - (p - 0.2) / 0.9)
      if p >= 1.1 then fx.purse = -1; purse:SetSize(22, 22); glow:SetVertexColor(GOLD[1], GOLD[2], GOLD[3]) end
    end
    glow:SetAlpha(a)
    -- a rerolled quest flashes
    for _, r in pairs(rows) do
      if r.flashT >= 0 then
        r.flashT = r.flashT + e
        r.flash:SetAlpha(max(0, 0.8 * (1 - r.flashT / 0.7)))
        if r.flashT >= 0.7 then r.flashT = -1; r.flash:Hide() end
      end
    end
  end)
  return s
end

---------------------------------------------------------------- (1.9.1) the Ticket Booth
-- The Faire side's first page (UI_Faire.lua calls this for its "booth" view, p: the page, 560 wide): the
-- Faire's own goals in one place. Silas's Purse (all three daily quests), Yebb Neblegear's Time-Lock
-- Coffer with its three brass gauges and its Open button, the Faire Week punch card (with a Deck Box
-- waiting), the Ticket Jar and Silas's offer for old pouches.
--
-- One OnUpdate on the page runs what moves (only while the Booth shows): the gauge needles ease toward the
-- coffer's age, a Golden coffer glows, and the pops when a coffer opens, the Purse arrives or a stamp lands
-- (an event that happened while the Booth was closed plays the next time it opens). Every texture is made
-- once; nothing is created while it plays, and text is only formatted once a second.
-- (Each card's line under its title may take two lines: what follows it starts 58 down.)
local CARD_W, CARD_H = 262, 120
local function card(p, x, y, w, h)
  local U = TCF.UI
  local c = U.Panel(p, w or CARD_W, h or CARD_H, 0.9)
  c:SetPoint("TOPLEFT", x, y)
  if c.SetBackdropBorderColor then c:SetBackdropBorderColor(PURPLE[1], PURPLE[2], PURPLE[3], 0.9) end
  local tint = c:CreateTexture(nil, "BACKGROUND", nil, 1)
  tint:SetColorTexture(PURPLE[1], PURPLE[2], PURPLE[3], 0.07); tint:SetPoint("TOPLEFT", 4, -4); tint:SetPoint("BOTTOMRIGHT", -4, 4)
  c:EnableMouse(true)
  return c
end
local function heading(c, title, sub, x)
  local U = TCF.UI
  c.title = U.Text(c, "GameFontNormal", title, "LEFT"); c.title:SetPoint("TOPLEFT", x, -11)
  c.sub = U.Text(c, "GameFontHighlightSmall", sub, "LEFT"); c.sub:SetPoint("TOPLEFT", x, -29); c.sub:SetWidth(CARD_W - x - 10)
  if c.sub.SetJustifyV then c.sub:SetJustifyV("TOP") end
end

function TCF.UI.TicketBooth(p, win)
  local U = TCF.UI
  local Text, Button, Tip = U.Text, U.Button, U.Tip

  ------------------------------------------------ Silas's Purse
  local pc = card(p, 12, -4)
  p.purseCard = pc
  heading(pc, "Silas's Purse", "Finish all three daily quests.", 64)
  local purse = pc:CreateTexture(nil, "ARTWORK"); purse:SetSize(44, 44); purse:SetPoint("CENTER", pc, "TOPLEFT", 34, -36)
  purse:SetTexture(F.PURSE_ICON)
  local purseGlow = pc:CreateTexture(nil, "BACKGROUND", nil, 3); purseGlow:SetTexture(GLOW); purseGlow:SetBlendMode("ADD")
  purseGlow:SetSize(76, 76); purseGlow:SetPoint("CENTER", purse, "CENTER"); purseGlow:SetVertexColor(PURPLE[1], PURPLE[2], PURPLE[3]); purseGlow:SetAlpha(0)
  local pips = {}
  for k = 1, 3 do
    local t = pc:CreateTexture(nil, "ARTWORK"); t:SetSize(18, 18); t:SetPoint("TOPLEFT", 62 + (k - 1) * 20, -58)
    pips[k] = t
  end
  local purseText = Text(pc, "GameFontHighlight", nil, "LEFT"); purseText:SetPoint("LEFT", pips[3], "RIGHT", 8, 0); purseText:SetWidth(110)
  if purseText.SetWordWrap then purseText:SetWordWrap(false) end
  local purseFoot = Text(pc, "GameFontDisableSmall", nil, "LEFT"); purseFoot:SetPoint("BOTTOMLEFT", 12, 10); purseFoot:SetWidth(240)
  if purseFoot.SetJustifyV then purseFoot:SetJustifyV("BOTTOM") end
  purseFoot:SetText(string.format("Pays %s TapCoins, %d Prize Tickets, Yebb's coffer and a punch card stamp.", TCF.Commas(F.PURSE_COINS), F.PURSE_TICKETS))
  Tip(pc, purseTip)

  ------------------------------------------------ the Time-Lock Coffer
  local cc = card(p, 286, -4)
  p.cofferCard = cc
  heading(cc, "Time-Lock Coffer", "Yebb's coffer ripens on the clock.", 64)
  local coffer = cc:CreateTexture(nil, "ARTWORK"); coffer:SetSize(44, 44); coffer:SetPoint("CENTER", cc, "TOPLEFT", 34, -36)
  local cofferGlow = cc:CreateTexture(nil, "BACKGROUND", nil, 3); cofferGlow:SetTexture(GLOW); cofferGlow:SetBlendMode("ADD")
  cofferGlow:SetSize(80, 80); cofferGlow:SetPoint("CENTER", coffer, "CENTER"); cofferGlow:SetVertexColor(GOLD[1], GOLD[2], GOLD[3]); cofferGlow:SetAlpha(0)
  local gauges = {}
  for k = 1, 3 do
    local g = cc:CreateTexture(nil, "ARTWORK"); g:SetSize(22, 22); g:SetPoint("TOPLEFT", 62 + (k - 1) * 24, -58)
    g:SetTexture(ART .. "gauge")
    local nd = cc:CreateTexture(nil, "OVERLAY"); nd:SetSize(22, 22); nd:SetPoint("CENTER", g, "CENTER")
    nd:SetTexture(ART .. "needle")
    local lamp = cc:CreateTexture(nil, "OVERLAY", nil, 2); lamp:SetTexture(GLOW); lamp:SetBlendMode("ADD")
    lamp:SetSize(32, 32); lamp:SetPoint("CENTER", g, "CENTER"); lamp:SetVertexColor(GOLD[1], GOLD[2], GOLD[3]); lamp:SetAlpha(0)
    gauges[k] = { face = g, needle = nd, lamp = lamp, at = 0, want = 0 }
  end
  local cofferText = Text(cc, "GameFontHighlightSmall", nil, "LEFT"); cofferText:SetPoint("LEFT", gauges[3].face, "RIGHT", 8, 0); cofferText:SetWidth(108)
  if cofferText.SetWordWrap then cofferText:SetWordWrap(false) end
  local cofferFoot = Text(cc, "GameFontDisableSmall", nil, "LEFT"); cofferFoot:SetPoint("BOTTOMLEFT", 12, 12); cofferFoot:SetWidth(170)
  cofferFoot:SetText(string.format("Ripe at %dh, Golden at %dh", floor(F.COFFER_RIPE / 3600), floor(F.COFFER_GOLDEN / 3600)))
  -- Open: a Golden coffer opens at once (it plays its own sound); before that it asks first, saying what
  -- waiting would pay, so a stray click never throws the overnight Golden away
  local open = Button(cc, "Open", 64, 22, function()
    local c, g, el = TCF:FaireCoffer()
    if not c then return end
    if g >= 3 then TCF:FaireOpenCoffer(); return end
    local gr = F.COFFER_GRADES
    local text = string.format("Open the coffer now? It is %s and pays %s.", gr[g].name, TCF.FaireCofferPays(g))
    if g == 1 then
      text = text .. string.format(" It turns %s (%s) in %s and %s (%s) in %s.", gr[2].name, TCF.FaireCofferPays(2),
        hm(F.COFFER_RIPE - el), gr[3].name, TCF.FaireCofferPays(3), hm(F.COFFER_GOLDEN - el))
    else
      text = text .. string.format(" It turns %s (%s) in %s.", gr[3].name, TCF.FaireCofferPays(3), hm(F.COFFER_GOLDEN - el))
    end
    confirm(text, function() TCF:FaireOpenCoffer() end)
  end)
  open:SetPoint("BOTTOMRIGHT", -10, 8)
  p.openCoffer = open
  local function cofferTip(tt)
    tt:AddLine("Yebb Neblegear's Time-Lock Coffer", 1, 0.82, 0)
    tt:AddLine("Silas's Purse brings one. It ripens on the clock, even while you're logged out, and you open it whenever you like:", 1, 1, 1, true)
    for g, gr in ipairs(F.COFFER_GRADES) do
      local from = g == 1 and string.format("Under %d hours", floor(F.COFFER_RIPE / 3600))
        or string.format("From %d hours", floor((g == 2 and F.COFFER_RIPE or F.COFFER_GOLDEN) / 3600))
      tt:AddLine(string.format("%s: %s, %s", from, gr.name, TCF.FaireCofferPays(g)), g == 3 and 1 or 0.85, g == 3 and 0.82 or 0.85, g == 3 and 0.2 or 0.85, true)
    end
    tt:AddLine("The three brass gauges: sealed, ripe and golden. A full gauge's lamp lights up.", 0.7, 0.7, 0.7, true)
    tt:AddLine("You hold one coffer at a time. If the next Purse arrives first, the waiting coffer opens itself at its grade, so nothing is lost.", 0.7, 0.7, 0.7, true)
    local c, g, el = TCF:FaireCoffer()
    if c then
      local nextIn, nextGr = TCF:FaireCofferNext()
      tt:AddLine(string.format("Waiting for %s: %s now.%s", hm(el), F.COFFER_GRADES[g].name,
        nextIn and string.format(" %s in %s.", nextGr.name, hm(nextIn)) or ""), 0.4, 1, 0.4, true)
    else
      tt:AddLine("No coffer waiting. Claim all three daily quests for the next one.", 0.88, 0.66, 1, true)
    end
  end
  Tip(cc, cofferTip); Tip(open, cofferTip)

  ------------------------------------------------ the Faire Week punch card
  local kc = card(p, 12, -130)
  p.punchCard = kc
  heading(kc, "Faire Week punch card", "One stamp for each day you fill the Purse.", 12)
  local PS = 1     -- the card art at 136 x 34, as the strip drew it
  local pcard = kc:CreateTexture(nil, "ARTWORK"); pcard:SetSize(136 * PS, 34 * PS); pcard:SetPoint("TOPLEFT", 10, -56)
  pcard:SetTexture(ART .. "punchcard")
  local cardName = Text(kc, "GameFontNormalSmall", "Faire Week", "CENTER"); cardName:SetPoint("TOP", pcard, "TOP", 0, -5)
  cardName:SetTextColor(0.42, 0.18, 0.62)
  local holes = {}
  for k = 1, F.PUNCH_SLOTS do
    local h = kc:CreateTexture(nil, "OVERLAY"); h:SetSize(15, 15)
    h:SetPoint("CENTER", pcard, "TOPLEFT", (18 + (k - 1) * 16.7) * PS, -24 * PS)
    local mark
    if F.PUNCH[k] then   -- a prize on this stamp
      mark = kc:CreateTexture(nil, "OVERLAY", nil, 3); mark:SetSize(10, 10); mark:SetPoint("CENTER", h, "TOPRIGHT", -1, -1)
      local r = F.PUNCH[k]
      mark:SetTexture(r.deckBox and F.DECK_BOX_ICON or (r.chest and TCF.Icon(TCF.CHEST_BY_KEY[r.chest] and TCF.CHEST_BY_KEY[r.chest].icon or "INV_Box_02")) or TCF.Icon(F.TICKET_ICON))
    end
    holes[k] = { tex = h, mark = mark, popT = -1 }
  end
  local punchText = Text(kc, "GameFontHighlightSmall", nil, "LEFT"); punchText:SetPoint("TOPLEFT", 154, -59); punchText:SetWidth(100)
  local punchNext = Text(kc, "GameFontDisableSmall", nil, "LEFT"); punchNext:SetPoint("TOPLEFT", 154, -75); punchNext:SetWidth(100)
  if punchText.SetWordWrap then punchText:SetWordWrap(false); punchNext:SetWordWrap(false) end
  local boxStamp
  for k = 1, F.PUNCH_SLOTS do if F.PUNCH[k] and F.PUNCH[k].deckBox then boxStamp = k; break end end
  local boxText = Text(kc, "GameFontDisableSmall", nil, "LEFT"); boxText:SetPoint("BOTTOMLEFT", 12, 12); boxText:SetWidth(130)
  if boxText.SetWordWrap then boxText:SetWordWrap(false) end
  local box = Button(kc, "Open a Deck Box", 106, 22, function()
    TCF:PlaySound("click")
    local res, why = TCF:FaireOpenDeckBox()
    if not res and why == "none" then TCF:Print("You have no Darkmoon Deck Box to open.", true) end
  end)
  box:SetPoint("BOTTOMRIGHT", -10, 8)
  if box.SetNormalFontObject then box:SetNormalFontObject("GameFontNormalSmall"); box:SetHighlightFontObject("GameFontHighlightSmall") end
  p.deckBox = box
  Tip(box, function(tt)
    tt:AddLine("Darkmoon Deck Box", 1, 0.82, 0)
    tt:AddLine("One draw from Sayge's Darkmoon Deck that is always Epic or better. It counts toward Sayge's Promise (pity) like any other draw, and deals for the cat chosen in \"Deal for\".", 1, 1, 1, true)
    tt:AddLine(string.format("You have %d. Click to open one.", TCF:FaireState().deckBoxes), 0.4, 1, 0.4)
  end)
  Tip(kc, function(tt)
    tt:AddLine("Faire Week punch card", 1, 0.82, 0)
    tt:AddLine("Each day's Purse adds one stamp. The days don't need to be in a row, and the card starts over at the weekly reset, so four days a week still earn two prizes.", 1, 1, 1, true)
    for k = 1, F.PUNCH_SLOTS do
      local t = TCF.FairePunchText(k)
      if t then tt:AddLine(string.format("Stamp %d: %s", k, t), 0.88, 0.66, 1, true) end
    end
    tt:AddLine(string.format("This week: %d of %d stamps.", TCF:FairePunch().n, F.PUNCH_SLOTS), 0.4, 1, 0.4)
  end)

  ------------------------------------------------ the Ticket Jar
  local jc = card(p, 286, -130)
  p.jarCard = jc
  heading(jc, "Ticket Jar", "Your cats' fighting, expeditions and fishing fill it.", 64)
  local jar = CreateFrame("Frame", nil, jc); jar:SetSize(44, 44); jar:SetPoint("CENTER", jc, "TOPLEFT", 34, -36)
  local jarFill = jar:CreateTexture(nil, "ARTWORK", nil, 0); jarFill:SetAllPoints(); jarFill:SetTexture(ART .. "jar_fill")
  jarFill:SetVertexColor(PURPLE[1], PURPLE[2], PURPLE[3])
  local jarGlass = jar:CreateTexture(nil, "ARTWORK", nil, 1); jarGlass:SetAllPoints(); jarGlass:SetTexture(ART .. "jar")
  local jarText = Text(jc, "GameFontHighlight", nil, "LEFT"); jarText:SetPoint("TOPLEFT", 64, -62); jarText:SetWidth(186)
  local jarBar = CreateFrame("StatusBar", nil, jc); jarBar:SetSize(186, 10); jarBar:SetPoint("BOTTOMLEFT", 64, 16)
  jarBar:SetStatusBarTexture("Interface\\TargetingFrame\\UI-StatusBar"); jarBar:SetStatusBarColor(PURPLE[1], PURPLE[2], PURPLE[3])
  local jbg = jarBar:CreateTexture(nil, "BACKGROUND"); jbg:SetAllPoints(); jbg:SetColorTexture(0, 0, 0, 0.6)
  p.jarText, p.jarBar = jarText, jarBar
  Tip(jc, function(tt)
    tt:AddLine("Ticket Jar", 1, 0.82, 0)
    TCF:FaireJarTip(tt)
    tt:AddLine("Daily quests, Silas's Purse, the coffer, the punch card, the weekly quest and Weekly Commissions pay in full and never fill the Jar.", 0.7, 0.7, 0.7, true)
  end)

  ------------------------------------------------ Silas's old pouches
  local oc = card(p, 12, -256, 536, 52)
  p.oldCard = oc
  local oi = oc:CreateTexture(nil, "ARTWORK"); oi:SetSize(34, 34); oi:SetPoint("LEFT", 10, 0)
  oi:SetTexture(TCF.Icon(TCF.CHEST_BY_KEY and TCF.CHEST_BY_KEY.pouch and TCF.CHEST_BY_KEY.pouch.icon or "INV_Misc_Bag_10"))
  local ot = Text(oc, "GameFontNormal", "Silas's old pouches", "LEFT"); ot:SetPoint("TOPLEFT", 54, -9)
  local os_ = Text(oc, "GameFontHighlightSmall", "Swap pouches from before the Faire for Prize Tickets.", "LEFT"); os_:SetPoint("TOPLEFT", 54, -28); os_:SetWidth(320)
  local old = Button(oc, "Old pouches", 140, 22, function() TCF:ShowPouchTrade(); TCF:PlaySound("click") end)
  old:SetPoint("RIGHT", -10, 0)
  p.old = old
  local function oldTip(tt)
    local total = TCF:FaireOldPouches()
    tt:AddLine("Old Cat Treat Pouches", 1, 0.82, 0)
    tt:AddLine(string.format("Your cats still hold %s from before the Faire. Silas Darkmoon trades them for Prize Tickets or bundles them into Adventurer's Strongboxes, or you keep them and open them as before.", TCF.Commas(total)), 1, 1, 1, true)
  end
  Tip(old, oldTip); Tip(oc, oldTip)

  ------------------------------------------------ (1.9.1) Professor Paleo: Collector Level and what he can do now
  local pc2 = card(p, 12, -256, 536, 46)
  p.paleoCard = pc2
  local pi_ = pc2:CreateTexture(nil, "ARTWORK"); pi_:SetSize(30, 30); pi_:SetPoint("LEFT", 10, 0)
  p.paleoIcon = pi_
  local pt = Text(pc2, "GameFontNormal", "Professor Paleo", "LEFT"); pt:SetPoint("TOPLEFT", 50, -8)
  p.paleoLevel = Text(pc2, "GameFontHighlightSmall", nil, "LEFT"); p.paleoLevel:SetPoint("LEFT", pt, "RIGHT", 10, 0); p.paleoLevel:SetWidth(200)
  p.paleoText = Text(pc2, "GameFontHighlightSmall", nil, "LEFT"); p.paleoText:SetPoint("TOPLEFT", 50, -26); p.paleoText:SetWidth(366)
  if p.paleoText.SetWordWrap then p.paleoText:SetWordWrap(false) end
  p.paleoBtn = Button(pc2, "Album", 100, 22, function()
    if p.paleoRaise then TCF:FaireOpenRaise(p.paleoRaise) else TCF:ShowFaire("album") end
    TCF:PlaySound("click")
  end)
  p.paleoBtn:SetPoint("RIGHT", -10, 0)
  local function paleoTip(tt)
    tt:AddLine("Professor Thaddeus Paleo", 1, 0.82, 0)
    tt:AddLine("Turn in a full deck once, then Paleo raises it a level for one Spare of each of its 8 cards: a Heroic Cache, TapCoins and Faire Tokens each time. Lhara's Wild Cards stand in for missing Spares.", 1, 1, 1, true)
    if TCF.FaireCollectorTip then tt:AddLine(" "); TCF.FaireCollectorTip(tt) end
  end
  Tip(pc2, paleoTip); Tip(p.paleoBtn, paleoTip)

  p.foot = Text(p, "GameFontDisableSmall", "Prize Tickets also come from your daily quests, the weekly quest and Weekly Commissions on the Quests side.", "LEFT")
  p.foot:SetPoint("TOPLEFT", 14, -318); p.foot:SetWidth(532)
  if p.foot.SetJustifyV then p.foot:SetJustifyV("TOP") end

  ------------------------------------------------ pops (pooled, made once)
  local sparks = {}
  for k = 1, 10 do
    local t = p:CreateTexture(nil, "OVERLAY", nil, 5); t:SetTexture(SPARK); t:SetBlendMode("ADD"); t:SetSize(12, 12); t:Hide()
    sparks[k] = { tex = t, a = (k - 1) / 10 * 2 * pi, sp = 30 + (k % 3) * 12 }
  end
  local float = Text(cc, "GameFontNormal", nil, "CENTER"); float:SetPoint("CENTER", coffer, "CENTER"); float:Hide()
  local fx = { coffer = -1, purse = -1, sparkAt = coffer, golden = false, t = 0, acc = 1 }
  local function burst(at, r, g, b)
    fx.sparkT, fx.sparkAt = 0, at
    for _, sp in ipairs(sparks) do sp.tex:SetVertexColor(r, g, b); sp.tex:Show() end
  end

  ------------------------------------------------ the numbers (once a second, and on Update)
  local function readCoffer()
    local c, g, el = TCF:FaireCoffer()
    fx.golden = c and g == 3 or false
    coffer:SetTexture(fx.golden and F.COFFER_GOLD_ICON or F.COFFER_ICON)
    coffer:SetDesaturated(not c); coffer:SetAlpha(c and 1 or 0.45)
    -- sealed (full once there is a coffer), ripe (0 to 4 hours), golden (4 to 8 hours)
    for k, gz in ipairs(gauges) do
      local v = 0
      if c then
        if k == 1 then v = 1
        elseif k == 2 then v = min(1, el / F.COFFER_RIPE)
        else v = max(0, min(1, (el - F.COFFER_RIPE) / (F.COFFER_GOLDEN - F.COFFER_RIPE))) end
      end
      gz.want, gz.full = v, v >= 1
    end
    open:SetEnabled(c and true or false)
    open.on = c and true or false   -- (kept where the tests can read it)
    if not c then cofferText:SetText("|cff888888Comes with the Purse|r")
    else
      local nextIn, nextGr = TCF:FaireCofferNext()
      if nextIn then cofferText:SetText(string.format("%s in %s", nextGr.name, hm(nextIn)))
      else cofferText:SetText("|cffffd100Golden, open it|r") end
    end
  end

  function p:Update()
    local f = TCF:FaireState()
    local q = TCF.db.quests
    local n = TCF.FaireBountiesClaimed(q and q.daily)
    local given = TCF:FairePurseGiven()
    for k, t in ipairs(pips) do t:SetTexture(ART .. ((given or k <= n) and "punch_stamp" or "punch_hole")) end
    purseText:SetText(given and "|cff20ff20Given today|r" or string.format("%d of 3", n))
    purse:SetDesaturated(not given and n == 0)
    readCoffer()
    local pcn = TCF:FairePunch()
    for k, h in ipairs(holes) do
      local done = k <= pcn.n
      h.tex:SetTexture(ART .. (done and "punch_stamp" or "punch_hole"))
      if h.mark then h.mark:SetShown(not done) end
    end
    local nextK
    for k = pcn.n + 1, F.PUNCH_SLOTS do if F.PUNCH[k] then nextK = k; break end end
    punchText:SetText(string.format("%d of %d stamps", pcn.n, F.PUNCH_SLOTS))
    punchNext:SetText(nextK and string.format("next prize at %d", nextK) or "|cff20ff20all prizes|r")
    local boxes = f.deckBoxes
    box:SetShown(boxes > 0)
    if boxes > 0 then boxText:SetText(string.format("|cff40ff40%d Deck %s waiting|r", boxes, boxes == 1 and "Box" or "Boxes"))
    elseif boxStamp then boxText:SetText(string.format("A Deck Box at stamp %d", boxStamp))
    else boxText:SetText("") end
    local jn, cap = TCF:FaireJar()
    jarText:SetText(string.format("%d of %d today", jn, cap))
    jarBar:SetMinMaxValues(0, cap); jarBar:SetValue(jn)
    jarFill:SetAlpha(jn > 0 and (0.3 + 0.7 * min(1, jn / max(1, cap))) or 0)   -- an empty jar is clear glass
    local oldN = TCF:FaireOldPouches()
    oc:SetShown(oldN > 0)
    if oldN > 0 then old:SetText(string.format("Old pouches (%s)", TCF.Commas(oldN))) end
    -- (1.9.1) Professor Paleo under the cards; the footnote follows the last card shown (with the old pouches
    -- there too, there is no room for it)
    self:UpdatePaleo()
    pc2:ClearAllPoints(); pc2:SetPoint("TOPLEFT", 12, oldN > 0 and -312 or -256)
    self.foot:SetShown(oldN == 0)
    self.foot:ClearAllPoints(); self.foot:SetPoint("TOPLEFT", 14, -310)
    -- what happened while the Booth was closed plays now
    if TCF.faireCofferFx then
      local e = TCF.faireCofferFx
      TCF.faireCofferFx = nil
      fx.coffer = 0
      float:SetText(e.tickets > 0 and string.format("+%d |cffffd100TapCoins|r  +%d |cffe0a8ffTickets|r", e.coins, e.tickets)
        or string.format("+%d |cffffd100TapCoins|r", e.coins))
      float:Show()
      burst(coffer, GOLD[1], GOLD[2], e.g == 3 and 0.25 or 0.7)
    end
    if TCF.fairePurseFx then
      TCF.fairePurseFx = nil
      fx.purse = 0
      if not fx.sparkT then burst(purse, PURPLE[1], PURPLE[2], PURPLE[3]) end
    end
    if TCF.fairePunchFx then
      local k = TCF.fairePunchFx
      TCF.fairePunchFx = nil
      if holes[k] then holes[k].popT = 0 end
    end
  end

  -- Professor Paleo's line: a deck to turn in or to raise, else the next raise and what it is missing
  function p:UpdatePaleo()
    local cl = TCF:FaireCollectorLevel()
    self.paleoLevel:SetText(cl > 0 and string.format("Collector Level |cffffd100%d|r", cl) or "")
    self.paleoRaise = nil
    local ready, turn, best, bestN
    for _, d in ipairs(F.DECKS) do
      if TCF:FaireCanTurnIn(d.key) then turn = turn or d
      elseif TCF:FaireRaiseReady(d.key) then ready = ready or d
      elseif TCF:FaireDeckLevel(d.key) > 0 then
        local n = TCF:FaireRaiseNeeds(d.key)
        if not n.why and (not bestN or n.cost < bestN.cost) then best, bestN = d, n end
      end
    end
    local icon = (turn or ready or best or F.DECKS[1]).emblem
    self.paleoIcon:SetTexture(TCF.Icon(icon))
    self.paleoIcon:SetDesaturated(not (turn or ready))
    if turn then
      self.paleoText:SetText(string.format("|cff40ff40Your %s deck is ready to turn in.|r", turn.name))
      self.paleoBtn:SetText("Album")
    elseif ready then
      local to = TCF:FaireDeckLevel(ready.key) + 1
      self.paleoText:SetText(string.format("|cff40ff40Paleo can raise your %s deck to %s.|r", ready.name, to >= F.LEVEL_MAX and "Eternal" or ("Level " .. to)))
      self.paleoBtn:SetText("Raise"); self.paleoRaise = ready.key
    elseif best then
      local m = #bestN.missing
      local what = (TCF.FaireMissingText and TCF.FaireMissingText(bestN.missing) or "Missing Spares"):gsub("^Missing", "missing")
      self.paleoText:SetText(string.format("%s to Level %d: %s, %s for %s tokens.", best.name, bestN.level + 1,
        what, m == 1 and "a Wild Card" or (m .. " Wild Cards"), TCF.Commas(bestN.cost)))
      self.paleoBtn:SetText("Album")
    elseif cl > 0 then
      self.paleoText:SetText("|cffbfe6ffEvery deck you turned in is Eternal.|r")
      self.paleoBtn:SetText("Album")
    else
      local have = 0
      local f = TCF:FaireState()
      for _, c in ipairs(F.CARDS) do if (f.album[c.id] or 0) > 0 then have = have + 1 end end
      self.paleoText:SetText(string.format("Turn in a full deck for a Heroic Cache, %s TapCoins and a title. Album: %d of %d cards.", TCF.Commas(F.TURNIN_COINS), have, #F.CARDS))
      self.paleoBtn:SetText("Album")
    end
  end

  ------------------------------------------------ one OnUpdate for everything that moves
  p:SetScript("OnUpdate", function(_, e)
    fx.t = fx.t + e
    fx.acc = fx.acc + e
    if fx.acc >= 1 then fx.acc = 0; readCoffer() end
    -- needles ease toward the coffer's age; a full gauge's lamp glows
    for _, gz in ipairs(gauges) do
      if gz.at ~= gz.want then
        local d = gz.want - gz.at
        gz.at = (d > -0.002 and d < 0.002) and gz.want or gz.at + d * min(1, e * 6)
      end
      if gz.drawn ~= gz.at then
        gz.drawn = gz.at
        if gz.needle.SetRotation then gz.needle:SetRotation(-(GAUGE_MIN + (GAUGE_MAX - GAUGE_MIN) * gz.at)) end
      end
      gz.lamp:SetAlpha(gz.full and (0.35 + 0.2 * sin(fx.t * 3)) or 0)
    end
    -- a Golden coffer breathes
    cofferGlow:SetAlpha(fx.golden and (0.45 + 0.3 * sin(fx.t * 2.4)) or 0)
    -- the coffer pops open: a bounce and a rising line of what it paid
    if fx.coffer >= 0 then
      fx.coffer = fx.coffer + e
      local q = fx.coffer
      local sc = q < 0.18 and 1 + 0.45 * easeOut(q / 0.18) or max(1, 1.45 - 0.45 * easeOut(min(1, (q - 0.18) / 0.32)))
      coffer:SetSize(44 * sc, 44 * sc)
      float:ClearAllPoints(); float:SetPoint("CENTER", coffer, "CENTER", 0, 10 + 34 * easeOut(min(1, q / 1.6)))
      float:SetAlpha(q < 1.1 and 1 or max(0, 1 - (q - 1.1) / 0.6))
      if q >= 1.7 then fx.coffer = -1; float:Hide(); coffer:SetSize(44, 44) end
    end
    -- the Purse arrives: a purple swell
    if fx.purse >= 0 then
      fx.purse = fx.purse + e
      local q = fx.purse
      purseGlow:SetAlpha(q < 0.2 and q / 0.2 or max(0, 1 - (q - 0.2) / 0.9))
      local sc = 1 + 0.3 * sin(min(1, q / 0.45) * pi)
      purse:SetSize(44 * sc, 44 * sc)
      if q >= 1.1 then fx.purse = -1; purseGlow:SetAlpha(0); purse:SetSize(44, 44) end
    end
    -- sparks fly out and fall
    if fx.sparkT then
      fx.sparkT = fx.sparkT + e
      local q = fx.sparkT
      for _, sp in ipairs(sparks) do
        local d = sp.sp * easeOut(min(1, q / 0.7))
        sp.tex:ClearAllPoints()
        sp.tex:SetPoint("CENTER", fx.sparkAt, "CENTER", cos(sp.a) * d, sin(sp.a) * d - 18 * q * q)
        sp.tex:SetAlpha(max(0, 1 - q / 0.9))
      end
      if q >= 0.9 then fx.sparkT = nil; for _, sp in ipairs(sparks) do sp.tex:Hide() end end
    end
    -- a new stamp lands
    for _, h in ipairs(holes) do
      if h.popT >= 0 then
        h.popT = h.popT + e
        local q = min(1, h.popT / 0.35)
        local sz = 15 * (2.2 - 1.2 * easeOut(q))
        h.tex:SetSize(sz, sz); h.tex:SetAlpha(0.3 + 0.7 * q)
        if q >= 1 then h.popT = -1; h.tex:SetSize(15, 15); h.tex:SetAlpha(1) end
      end
    end
  end)
  return p
end

---------------------------------------------------------------- (1.9.0) the weekly quest picker
-- The weekly row (UI.lua's fourth quest row) has no quest until the player picks one: the row then says so
-- with a Choose button, which opens a panel over the Quests page with every weekly the account can do,
-- each with its goal and what it pays. Picking asks first, since it can't be changed until the weekly reset.
-- (a delivery weekly, the mine's Claim Foreman: the reset never takes goods, so it is never paid at the reset)
local DELIVER_LINE = "Claim it to hand the goods over. A delivery is not paid out at the weekly reset, and the goods stay in your Bag."
-- "from the moment you pick it", and when a choice is a delivery, that its goods already held count too
-- (1.9.0 merge review: the picker said only the first while Claim Foreman counts the goods the cat holds)
local function countsText(list)
  for _, tpl in ipairs(list or TCF:WeeklyChoices()) do
    if TCF.QUEST_DELIVERY and TCF.QUEST_DELIVERY[tpl[3]] then
      return "Only the quest you pick counts, from the moment you pick it (a crate also counts the goods your cat holds)"
    end
  end
  return "Only the quest you pick counts, from the moment you pick it"
end
function TCF.UI.WeeklyPicker(qp, row)
  local U = TCF.UI
  local Text, Button = U.Text, U.Button
  local MAXC = 6
  -- (1.9.1: as wide as the switch above it, 536, so the Quests side's headings don't show at its sides)
  local panel = U.Panel(qp, 536, 380, 0.97)
  panel:SetPoint("TOP", 0, -40)
  if panel.SetFrameLevel and qp.GetFrameLevel then panel:SetFrameLevel((qp:GetFrameLevel() or 1) + 20) end
  if panel.SetBackdropBorderColor then panel:SetBackdropBorderColor(GOLD[1], GOLD[2], GOLD[3], 1) end
  panel:EnableMouse(true)
  panel:Hide()
  local title = Text(panel, "GameFontNormalLarge", "Pick this week's quest", "LEFT"); title:SetPoint("TOPLEFT", 26, -14)
  local sub = Text(panel, "GameFontHighlightSmall", nil, "LEFT"); sub:SetPoint("TOPLEFT", 26, -38); sub:SetWidth(476)
  local close = Button(panel, "Close", 80, 22, function() panel:Hide() end)
  close:SetPoint("TOPRIGHT", -24, -10)
  local opts = {}
  for k = 1, MAXC do
    local o = U.Panel(panel, 484, 46, 0.85)
    o:SetPoint("TOP", 0, -78 - (k - 1) * 50)
    o.icon = o:CreateTexture(nil, "ARTWORK"); o.icon:SetSize(34, 34); o.icon:SetPoint("LEFT", 8, 0)
    o.name = Text(o, "GameFontNormal", nil, "LEFT"); o.name:SetPoint("TOPLEFT", o.icon, "TOPRIGHT", 8, -1)
    -- (the goal line has the whole width up to the Pick button: what it pays sits on the name's line)
    o.goal = Text(o, "GameFontHighlightSmall", nil, "LEFT"); o.goal:SetPoint("BOTTOMLEFT", o.icon, "BOTTOMRIGHT", 8, 1)
    o.goal:SetWidth(340)
    if o.goal.SetWordWrap then o.goal:SetWordWrap(false) end
    o.pick = Button(o, "Pick", 70, 22, function()
      local tpl = o.tpl
      if not tpl then return end
      -- (a delivery counts the goods the cat you play holds, so "from now" is not said for it)
      confirm(string.format(o.deliver and "Pick %s for this week? %s You can't change it until the weekly reset."
        or "Pick %s for this week? %s Only what you do from now counts, and you can't change it until the weekly reset.", tpl[1], o.goalText or ""), function()
        local ok, why = TCF:PickWeekly(tpl[1])
        if ok then panel:Hide() elseif why then TCF:Notice(why, "why") end
      end)
    end)
    o.pick:SetPoint("RIGHT", -8, 0)
    o.pays = Text(o, "GameFontHighlightSmall", nil, "RIGHT"); o.pays:SetPoint("TOPRIGHT", o, "TOPRIGHT", -86, -7)
    -- the whole story on hover: the goal, about how long it takes, and why it can't be picked now
    U.Tip(o, function(tt)
      if not o.tpl then return end
      tt:AddLine(o.tpl[1], 1, 0.82, 0)
      tt:AddLine(o.goalText or "", 1, 1, 1, true)
      if o.effort then tt:AddLine("That takes " .. o.effort .. ".", 0.8, 0.8, 0.8, true) end
      if o.deliver then tt:AddLine(DELIVER_LINE, 1, 0.7, 0.4, true) end
      if o.block then tt:AddLine(o.block, 1, 0.4, 0.4, true) end
    end)
    o:EnableMouse(true)
    opts[k] = o
  end

  local p = { panel = panel }
  -- what a weekly pays, as the row and the panel show it
  local function paysText()
    local tk = TCF.FAIRE and TCF.FAIRE.WEEKLY_TICKETS or 0
    return string.format("%s  |T%s:14:14|t%d  |T%s:14:14|t", TCF.Commas(TCF.WEEKLY_QUEST_COINS),
      TCF.Icon(TCF.FAIRE and TCF.FAIRE.TICKET_ICON or "INV_Misc_Ticket_Darkmoon_01"), tk, TCF.Icon(TCF.CHEST_BY_KEY.strong.icon))
  end
  function p:Refresh()
    local list = TCF:WeeklyChoices()
    local tk = TCF.FAIRE and TCF.FAIRE.WEEKLY_TICKETS or 0
    local q = TCF.db.quests
    local wleft = max(0, TCF.QuestWeekEnd(q and q.week) - (TCF.ProfNow and TCF.ProfNow() or time()))
    sub:SetText(string.format("Each pays %s TapCoins, an Adventurer's Strongbox and %d Prize Tickets, once for your account. %s, and it stays until the weekly reset. %dd %dh left this week.",
      TCF.Commas(TCF.WEEKLY_QUEST_COINS), tk, countsText(list), floor(wleft / 86400), floor(wleft % 86400 / 3600)))
    for k, o in ipairs(opts) do
      local tpl = list[k]
      o.tpl = tpl
      if tpl then
        -- the quest as a pick would make it (a delivery's text names its real goods: the mine's crate)
        local preview = TCF.QuestMakeWeekly(tpl, TCF.db)
        o.goalText = preview.desc
        o.deliver = TCF.QUEST_DELIVERY and TCF.QUEST_DELIVERY[tpl[3]] and true or false
        o.effort = TCF.WEEKLY_EFFORT and TCF.WEEKLY_EFFORT[tpl[1]] or nil
        o.block = TCF:WeeklyPickBlock(tpl)
        o.icon:SetTexture(TCF.Icon(tpl[6]))
        o.icon:SetDesaturated(o.block and true or false)
        o.name:SetText(tpl[1])
        if o.block then
          o.goal:SetText(o.goalText .. " |cffff6060(not enough days left)|r")
        elseif o.effort and not o.deliver then
          o.goal:SetText(o.goalText .. " |cffaaaaaa(" .. o.effort .. ")|r")
        else
          -- (a delivery's goal names its goods, which take the whole line; the tooltip says how long)
          o.goal:SetText(o.goalText)
        end
        o.pick:SetEnabled(not o.block)
        o.pays:SetText(paysText())
        o:Show()
      else
        o:Hide()
      end
    end
  end
  function p:Open() self:Refresh(); panel:Show() end
  -- the weekly row while nothing is picked
  function p:ShowRow()
    row.quest = nil
    row:Show()
    row.icon:SetTexture(TCF.Icon("INV_Misc_QuestionMark")); row.icon:SetDesaturated(false)
    row.name:SetText("Weekly quest: pick one")
    row.desc:SetText("Choose this week's quest. Nothing counts until you pick.")
    row.bar:SetMinMaxValues(0, 1); row.bar:SetValue(0)
    row.barText:SetText(#TCF:WeeklyChoices() .. " to choose from")
    row.reward:SetText(paysText())
    row.claim:SetEnabled(true)
    row.claim:SetText("Choose")
  end
  -- the picked quest on hover: its goal, and whether the reset pays it
  U.Tip(row, function(tt)
    local q = row.quest
    if type(q) ~= "table" then
      tt:AddLine("Weekly quest", 1, 0.82, 0)
      tt:AddLine("Pick one of this week's quests with the Choose button. " .. countsText() .. ".", 1, 1, 1, true)
      return
    end
    tt:AddLine(tostring(q.name), 1, 0.82, 0)
    tt:AddLine(tostring(q.desc or ""), 1, 1, 1, true)
    if q.claimed then return end
    if TCF.QUEST_DELIVERY and TCF.QUEST_DELIVERY[q.counter] then
      tt:AddLine(DELIVER_LINE, 1, 0.7, 0.4, true)
    else
      tt:AddLine("Finished but not claimed at the weekly reset? It is paid out for you then.", 0.7, 0.7, 0.7, true)
    end
  end)
  if row.EnableMouse then row:EnableMouse(true) end
  -- the row's button: Claim for a picked quest, Choose while none is picked
  local claim = row.claim:GetScript("OnClick")
  row.claim:SetScript("OnClick", function(...)
    if row.quest then if claim then return claim(...) end else p:Open() end
  end)
  return p
end
