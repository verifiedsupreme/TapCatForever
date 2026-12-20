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
-- A Faire side page (UI_Faire.lua calls this for its "booth" view, p: the page, 560 x 400): the Faire's
-- own goals in one place, as stalls at a night fair (plush panels with a wooden sign each, UI_FaireNight.lua).
-- Silas's Purse (all three daily quests), Yebb Neblegear's Time-Lock Coffer with its three brass gauges and
-- its Open button, the Faire Week punch card (with a Deck Box waiting), the Ticket Jar, Lhara's Curios (a
-- stall that opens her shop) and Silas's offer for old pouches.
--
-- One OnUpdate on the page runs what moves (only while the Booth shows): the gauge needles ease toward the
-- coffer's age, a Golden coffer glows, and the pops when a coffer opens, the Purse arrives or a stamp lands
-- (an event that happened while the Booth was closed plays the next time it opens). Every texture is made
-- once; nothing is created while it plays, and text is only formatted once a second.
-- (Each card's line under its sign may take two lines: what follows it starts 58 down.)
local CARD_W, CARD_H = 266, 118
local function card(p, x, y, w, h)
  local c = TCF.UI.Night.Plush(p, w or CARD_W, h or CARD_H, {})
  c:SetPoint("TOPLEFT", x, y)
  c:EnableMouse(true)
  return c
end
-- the stall's title on a wooden sign hanging over its top, and its line under it
local function heading(c, title, sub, x)
  local N = TCF.UI.Night
  c.sign = N.Sign(c, title, 176, 15)
  c.sign:SetPoint("TOP", 0, 12)
  c.title = c.sign.label
  c.sub = N.Text(c, "plain", 11, "LEFT", N.CREAM); c.sub:SetPoint("TOPLEFT", x, -36); c.sub:SetWidth(CARD_W - x - 12)
  c.sub:SetText(sub)
  if c.sub.SetJustifyV then c.sub:SetJustifyV("TOP") end
end

function TCF.UI.TicketBooth(p, win)
  local U = TCF.UI
  local Text, Button, Tip = U.Text, U.Button, U.Tip

  ------------------------------------------------ Silas's Purse
  local N = TCF.UI.Night
  local pc = card(p, 12, -16)
  p.purseCard = pc
  heading(pc, "Silas's Purse", "Finish the three dailies.", 70)
  local purse = pc:CreateTexture(nil, "ARTWORK"); purse:SetSize(48, 48); purse:SetPoint("CENTER", pc, "TOPLEFT", 38, -64)
  purse:SetTexture(F.PURSE_ICON)
  local purseGlow = pc:CreateTexture(nil, "BACKGROUND", nil, 3); purseGlow:SetTexture(GLOW); purseGlow:SetBlendMode("ADD")
  purseGlow:SetSize(76, 76); purseGlow:SetPoint("CENTER", purse, "CENTER"); purseGlow:SetVertexColor(PURPLE[1], PURPLE[2], PURPLE[3]); purseGlow:SetAlpha(0)
  local pips = {}
  for k = 1, 3 do
    local t = pc:CreateTexture(nil, "ARTWORK"); t:SetSize(18, 18); t:SetPoint("TOPLEFT", 70 + (k - 1) * 20, -60)
    pips[k] = t
  end
  local purseText = N.Text(pc, "bold", 13, "LEFT", N.CREAM); purseText:SetPoint("LEFT", pips[3], "RIGHT", 8, 0); purseText:SetWidth(110)
  if purseText.SetWordWrap then purseText:SetWordWrap(false) end
  -- (one short line of what it pays; the tooltip has the rest)
  local purseFoot = N.Text(pc, "plain", 10, "LEFT", N.LAV); purseFoot:SetPoint("TOPLEFT", 16, -94); purseFoot:SetWidth(236)
  if purseFoot.SetWordWrap then purseFoot:SetWordWrap(false) end
  purseFoot:SetText(string.format("%d tickets, %s TapCoins, coffer, stamp", F.PURSE_TICKETS, TCF.Commas(F.PURSE_COINS)))
  Tip(pc, purseTip)

  ------------------------------------------------ the Time-Lock Coffer
  local cc = card(p, 282, -16)
  p.cofferCard = cc
  heading(cc, "Time-Lock Coffer", "Yebb's coffer ripens on the clock.", 70)
  cc.sub:SetText("It ripens on the clock.")
  local coffer = cc:CreateTexture(nil, "ARTWORK"); coffer:SetSize(48, 48); coffer:SetPoint("CENTER", cc, "TOPLEFT", 38, -64)
  local cofferGlow = cc:CreateTexture(nil, "BACKGROUND", nil, 3); cofferGlow:SetTexture(GLOW); cofferGlow:SetBlendMode("ADD")
  cofferGlow:SetSize(80, 80); cofferGlow:SetPoint("CENTER", coffer, "CENTER"); cofferGlow:SetVertexColor(GOLD[1], GOLD[2], GOLD[3]); cofferGlow:SetAlpha(0)
  local gauges = {}
  for k = 1, 3 do
    local g = cc:CreateTexture(nil, "ARTWORK"); g:SetSize(22, 22); g:SetPoint("TOPLEFT", 70 + (k - 1) * 24, -58)
    g:SetTexture(ART .. "gauge")
    local nd = cc:CreateTexture(nil, "OVERLAY"); nd:SetSize(22, 22); nd:SetPoint("CENTER", g, "CENTER")
    nd:SetTexture(ART .. "needle")
    local lamp = cc:CreateTexture(nil, "OVERLAY", nil, 2); lamp:SetTexture(GLOW); lamp:SetBlendMode("ADD")
    lamp:SetSize(32, 32); lamp:SetPoint("CENTER", g, "CENTER"); lamp:SetVertexColor(GOLD[1], GOLD[2], GOLD[3]); lamp:SetAlpha(0)
    gauges[k] = { face = g, needle = nd, lamp = lamp, at = 0, want = 0 }
  end
  local cofferText = N.Text(cc, "plain", 10, "LEFT", N.CREAM); cofferText:SetPoint("LEFT", gauges[3].face, "RIGHT", 8, 0); cofferText:SetWidth(108)
  if cofferText.SetWordWrap then cofferText:SetWordWrap(false) end
  -- (under the gauges: when it ripens with no coffer, and what Golden pays while one waits)
  local cofferFoot = N.Text(cc, "plain", 10, "LEFT", N.LAV); cofferFoot:SetPoint("TOPLEFT", 16, -94); cofferFoot:SetWidth(160)
  if cofferFoot.SetWordWrap then cofferFoot:SetWordWrap(false) end
  cofferFoot:SetText(string.format("Ripe at %dh, Golden at %dh", floor(F.COFFER_RIPE / 3600), floor(F.COFFER_GOLDEN / 3600)))
  -- Open: a Golden coffer opens at once (it plays its own sound); before that it asks first, saying what
  -- waiting would pay, so a stray click never throws the overnight Golden away
  local open = N.Button(cc, "Open", 72, 26, "amber", function()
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
  open:SetPoint("BOTTOMRIGHT", -12, 8)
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
  local kc = card(p, 12, -150)
  p.punchCard = kc
  heading(kc, "Faire Week", "A stamp each day you fill the Purse.", 14)
  kc.sub:Hide()   -- (the sign and the tooltip say it; the card gets the room)
  -- (review) the card is big and plain: seven round slots, a pink star in each stamped one, and a little
  -- coloured dot over each slot with a prize (gold tickets, a purple Deck Box, an orange chest)
  local pcard = kc:CreateTexture(nil, "ARTWORK"); pcard:SetSize(236, 48); pcard:SetPoint("TOP", 0, -34)
  pcard:SetTexture(ART .. "punchcard")
  local holes = {}
  local PRIZE_DOT = { tickets = { 1, 0.82, 0.3 }, box = { 0.72, 0.45, 1 }, chest = { 1, 0.55, 0.2 } }
  for k = 1, F.PUNCH_SLOTS do
    local cx = 30 + (k - 1) * 29.3
    local ring = N.Icon(kc:CreateTexture(nil, "OVERLAY", nil, 0), "ring"); ring:SetSize(24, 24)
    ring:SetPoint("CENTER", pcard, "TOPLEFT", cx, -27); ring:SetVertexColor(0.78, 0.62, 0.45)
    local star = N.Icon(kc:CreateTexture(nil, "OVERLAY", nil, 1), "star"); star:SetSize(26, 26)
    star:SetPoint("CENTER", ring, "CENTER", 0, 0); star:SetVertexColor(1, 0.62, 1)   -- (the gold star turned coral pink)
    local mark
    if F.PUNCH[k] then   -- a prize on this stamp
      local r = F.PUNCH[k]
      local col = r.deckBox and PRIZE_DOT.box or (r.chest and PRIZE_DOT.chest or PRIZE_DOT.tickets)
      mark = N.Icon(kc:CreateTexture(nil, "OVERLAY", nil, 2), "dot"); mark:SetSize(8, 8)
      mark:SetPoint("CENTER", pcard, "TOPLEFT", cx, -9); mark:SetVertexColor(col[1], col[2], col[3])
    end
    holes[k] = { tex = star, ring = ring, mark = mark, popT = -1 }
  end
  -- under the card: the count and the next prize; a waiting Deck Box puts its button beside them
  local punchText = N.Text(kc, "bold", 11, "LEFT", N.CREAM); punchText:SetPoint("TOPLEFT", 16, -88); punchText:SetWidth(150)
  local punchNext = N.Text(kc, "plain", 10, "LEFT", N.LAV); punchNext:SetPoint("TOPLEFT", 16, -102); punchNext:SetWidth(150)
  if punchText.SetWordWrap then punchText:SetWordWrap(false); punchNext:SetWordWrap(false) end
  local boxText = punchNext   -- (the Deck Box's line is the second line)
  local box = N.Button(kc, "Open one", 84, 24, "plum", function()
    TCF:PlaySound("click")
    local res, why = TCF:FaireOpenDeckBox()
    if not res and why == "none" then TCF:Print("You have no Darkmoon Deck Box to open.", true) end
  end)
  box:SetPoint("BOTTOMRIGHT", -12, 8)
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
  local jc = card(p, 282, -150)
  p.jarCard = jc
  heading(jc, "Ticket Jar", "Fights, expeditions and fishing fill it.", 70)
  local jar = CreateFrame("Frame", nil, jc); jar:SetSize(48, 48); jar:SetPoint("CENTER", jc, "TOPLEFT", 38, -66)
  local jarFill = jar:CreateTexture(nil, "ARTWORK", nil, 0); jarFill:SetAllPoints(); jarFill:SetTexture(ART .. "jar_fill")
  jarFill:SetVertexColor(PURPLE[1], PURPLE[2], PURPLE[3])
  local jarGlass = jar:CreateTexture(nil, "ARTWORK", nil, 1); jarGlass:SetAllPoints(); jarGlass:SetTexture(ART .. "jar")
  local jarText = N.Text(jc, "bold", 12, "LEFT", N.CREAM); jarText:SetPoint("TOPLEFT", 72, -70); jarText:SetWidth(180)
  local jarBar = CreateFrame("StatusBar", nil, jc); jarBar:SetSize(180, 10); jarBar:SetPoint("BOTTOMLEFT", 72, 16)
  jarBar:SetStatusBarTexture("Interface\\TargetingFrame\\UI-StatusBar"); jarBar:SetStatusBarColor(1, 0.6, 0.44)
  -- (1.9.1 night) the bar sits in a dark pill
  local jbg = CreateFrame("Frame", nil, jc); jbg:SetPoint("TOPLEFT", jarBar, "TOPLEFT", -5, 4); jbg:SetPoint("BOTTOMRIGHT", jarBar, "BOTTOMRIGHT", 5, -4)
  N.Pill(jbg, 190, 18)
  if jarBar.SetFrameLevel and jbg.GetFrameLevel then jarBar:SetFrameLevel((jbg:GetFrameLevel() or 1) + 1) end
  p.jarText, p.jarBar = jarText, jarBar
  Tip(jc, function(tt)
    tt:AddLine("Ticket Jar", 1, 0.82, 0)
    TCF:FaireJarTip(tt)
    tt:AddLine("Daily quests, Silas's Purse, the coffer, the punch card, the weekly quest and Weekly Commissions pay in full and never fill the Jar.", 0.7, 0.7, 0.7, true)
  end)

  ------------------------------------------------ (1.9.1) Lhara's Curios: a stall that opens her shop over the page
  local lc = TCF.UI.Night.Plush(p, 536, 58, { glow = { 0.78, 0.47, 1 }, glowA = 0.25 })
  lc:SetPoint("TOPLEFT", 12, -282)
  lc:EnableMouse(true)
  p.curiosCard = lc
  local tent = lc:CreateTexture(nil, "ARTWORK"); tent:SetSize(96, 48); tent:SetPoint("BOTTOMLEFT", 16, 6)
  tent:SetTexture(ART .. "n_curios")
  local lt = N.Text(lc, "title", 17, "LEFT", N.GOLD); lt:SetPoint("TOPLEFT", 122, -10); lt:SetText("Lhara's Curios")
  p.curiosLine = N.Text(lc, "plain", 11, "LEFT", N.LAV); p.curiosLine:SetPoint("TOPLEFT", 122, -32); p.curiosLine:SetWidth(200)
  if p.curiosLine.SetWordWrap then p.curiosLine:SetWordWrap(false) end
  p.curiosIcons = {}
  for k = 1, 3 do
    local b = CreateFrame("Frame", nil, lc); b:SetSize(32, 32); b:SetPoint("LEFT", 326 + (k - 1) * 38, 0)
    b.edge = b:CreateTexture(nil, "ARTWORK", nil, 0); b.edge:SetPoint("TOPLEFT", -2, 2); b.edge:SetPoint("BOTTOMRIGHT", 2, -2)
    b.edge:SetColorTexture(0.6, 0.36, 0.9, 1)
    b.icon = b:CreateTexture(nil, "ARTWORK", nil, 1); b.icon:SetAllPoints(); b.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    p.curiosIcons[k] = b
  end
  local shop = N.Button(lc, "Shop", 72, 30, "plum", function() TCF:ShowFaire("curios"); TCF:PlaySound("click") end, 13)
  shop:SetPoint("RIGHT", -12, 1)
  p.shop = shop
  local function curiosTip(tt)
    tt:AddLine("Lhara's Curios", 1, 0.82, 0)
    tt:AddLine("Lhara trades Faire Tokens for Spares and sells missing cards, featured prizes you missed, card backs and Wild Cards for Professor Paleo's raises. Lhara never sells tickets.", 1, 1, 1, true)
    tt:AddLine(string.format("You have %s Faire Tokens.", TCF.Commas(TCF:FaireTokens())), 0.4, 1, 0.4)
  end
  Tip(lc, curiosTip); Tip(shop, curiosTip)

  ------------------------------------------------ Silas's old pouches
  local oc = TCF.UI.Night.Plush(p, 536, 44, { stitch = false, tint = { 0.75, 0.68, 0.84 } })
  oc:SetPoint("TOPLEFT", 12, -346)
  oc:EnableMouse(true)
  p.oldCard = oc
  local oi = oc:CreateTexture(nil, "ARTWORK"); oi:SetSize(30, 30); oi:SetPoint("LEFT", 12, 0)
  oi:SetTexture(TCF.Icon(TCF.CHEST_BY_KEY and TCF.CHEST_BY_KEY.pouch and TCF.CHEST_BY_KEY.pouch.icon or "INV_Misc_Bag_10"))
  local ot = N.Text(oc, "bold", 12, "LEFT", N.GOLD); ot:SetPoint("TOPLEFT", 52, -8); ot:SetText("Silas's old pouches")
  local os_ = N.Text(oc, "plain", 10, "LEFT", N.LAV); os_:SetPoint("TOPLEFT", 52, -25); os_:SetWidth(300)
  os_:SetText("Swap pouches from before the Faire for Prize Tickets.")
  local old = N.Button(oc, "Old pouches", 150, 26, "plum", function() TCF:ShowPouchTrade(); TCF:PlaySound("click") end, 11)
  old:SetPoint("RIGHT", -12, 1)
  p.old = old
  local function oldTip(tt)
    local total = TCF:FaireOldPouches()
    tt:AddLine("Old Cat Treat Pouches", 1, 0.82, 0)
    tt:AddLine(string.format("Your cats still hold %s from before the Faire. Silas Darkmoon trades them for Prize Tickets or bundles them into Adventurer's Strongboxes, or you keep them and open them as before.", TCF.Commas(total)), 1, 1, 1, true)
  end
  Tip(old, oldTip); Tip(oc, oldTip)

  p.foot = N.Text(p, "plain", 10, "LEFT", N.LAV)
  p.foot:SetText("Prize Tickets also come from your daily quests, the weekly quest and Weekly Commissions on the Quests side.")
  p.foot:SetPoint("TOPLEFT", 16, -350); p.foot:SetWidth(528)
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
    if fx.texGold ~= fx.golden then fx.texGold = fx.golden; coffer:SetTexture(fx.golden and F.COFFER_GOLD_ICON or F.COFFER_ICON) end
    coffer:SetDesaturated(false); coffer:SetAlpha(c and 1 or 0.6)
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
    TCF.UI.Night.Enable(open, c and true or false)   -- (open.on: where the tests read it)
    open:SetShown(c and true or false)                  -- (no coffer: nothing to open, so no button)
    -- (the words only change once a minute: written when they do, so the page makes no garbage)
    if fx.hasCoffer ~= (c and true or false) then
      fx.hasCoffer = c and true or false
      cofferFoot:SetText(c and string.format("Golden pays %d tickets", F.COFFER_GRADES[3].tickets)
        or string.format("Ripe at %dh, Golden at %dh", floor(F.COFFER_RIPE / 3600), floor(F.COFFER_GOLDEN / 3600)))
    end
    if not c then
      if fx.said ~= -1 then fx.said = -1; cofferText:SetText("|cffc4b0e2Comes with the Purse|r") end
    else
      local nextIn, nextGr = TCF:FaireCofferNext()
      if nextIn then
        local key = floor(max(0, nextIn) / 60) * 4 + (nextGr == F.COFFER_GRADES[3] and 1 or 0) + 2
        if fx.said ~= key then fx.said = key; cofferText:SetText(string.format("%s in %s", nextGr.name, hm(nextIn))) end
      elseif fx.said ~= -2 then fx.said = -2; cofferText:SetText("|cffffd100Golden, open it|r") end
    end
  end

  function p:Update()
    local f = TCF:FaireState()
    local q = TCF.db.quests
    local n = TCF.FaireBountiesClaimed(q and q.daily)
    local given = TCF:FairePurseGiven()
    for k, t in ipairs(pips) do t:SetTexture(ART .. ((given or k <= n) and "punch_stamp" or "punch_hole")) end
    purseText:SetText(given and "|cff20ff20Given today|r" or string.format("%d of 3", n))
    purse:SetDesaturated(false); purse:SetAlpha((given or n > 0) and 1 or 0.75)
    readCoffer()
    local pcn = TCF:FairePunch()
    for k, h in ipairs(holes) do
      local done = k <= pcn.n
      h.tex:SetShown(done)
      h.ring:SetAlpha(done and 0.35 or 1)
      if h.mark then h.mark:SetAlpha(done and 0.35 or 1) end
    end
    local nextK
    for k = pcn.n + 1, F.PUNCH_SLOTS do if F.PUNCH[k] then nextK = k; break end end
    punchText:SetText(string.format("%d of %d stamps", pcn.n, F.PUNCH_SLOTS))
    local boxes = f.deckBoxes
    box:SetShown(boxes > 0)
    -- the second line: a waiting Deck Box first, else the next prize
    if boxes > 0 then boxText:SetText(string.format("|cff40ff40%d Deck %s waiting|r", boxes, boxes == 1 and "Box" or "Boxes"))
    elseif nextK then boxText:SetText(string.format("Next prize at stamp %d", nextK))
    else boxText:SetText("|cff40ff40Every prize this week|r") end
    local jn, cap = TCF:FaireJar()
    jarText:SetText(string.format("%d of %d today", jn, cap))
    jarBar:SetMinMaxValues(0, cap); jarBar:SetValue(jn)
    jarFill:SetAlpha(jn > 0 and (0.3 + 0.7 * min(1, jn / max(1, cap))) or 0)   -- an empty jar is clear glass
    local oldN = TCF:FaireOldPouches()
    oc:SetShown(oldN > 0)
    if oldN > 0 then old:SetText(string.format("Old pouches (%s)", TCF.Commas(oldN))) end
    -- the footnote takes the old pouches' place once they are gone
    self.foot:SetShown(oldN == 0)
    self:UpdateCurios()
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

  -- Lhara's stall: what she has for you, as three little pictures (prizes you missed, then missing cards, then
  -- card backs) and one line
  function p:UpdateCurios()
    local f = TCF:FaireState()
    local legs, epics = TCF:FairePastPrizes()
    local k = 0
    local seen = self.curiosSeen
    if not seen then seen = {}; self.curiosSeen = seen end
    for key in pairs(seen) do seen[key] = nil end
    local function put(ic)
      if k >= 3 or seen[ic] then return end
      seen[ic] = true
      k = k + 1
      local b = self.curiosIcons[k]
      b.icon:SetTexture(TCF.Icon(ic)); b:Show()
    end
    local missedN = 0
    for _, pz in ipairs(legs) do if not f.prizes[pz.id] then missedN = missedN + 1; put(pz.icon) end end
    for _, pz in ipairs(epics) do if not f.prizes[pz.id] then missedN = missedN + 1; put(pz.icon) end end
    local missN = 0
    for _, c in ipairs(F.CARDS) do if (f.album[c.id] or 0) == 0 then missN = missN + 1; put(c.icon) end end
    for i = k + 1, 3 do self.curiosIcons[i]:Hide() end
    if missedN > 0 then self.curiosLine:SetText(string.format("%d %s you missed", missedN, missedN == 1 and "prize" or "prizes"))
    elseif missN > 0 then self.curiosLine:SetText(string.format("%d %s for your Album", missN, missN == 1 and "card" or "cards"))
    else self.curiosLine:SetText("Spend your tokens on prizes") end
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
        local sz = 26 * (2.2 - 1.2 * easeOut(q))
        h.tex:SetSize(sz, sz); h.tex:SetAlpha(0.3 + 0.7 * q)
        if q >= 1 then h.popT = -1; h.tex:SetSize(26, 26); h.tex:SetAlpha(1) end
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
-- (1.9.1) the tiers' texts: a tier's goal ("50,000 taps", "a crate") and what it pays as icons
local function tierGoal(counter, unit, unitName, k, g)
  if TCF.QUEST_DELIVERY and TCF.QUEST_DELIVERY[counter] then return k == 1 and "a crate" or "a half crate" end
  local word = TCF.WEEKLY_UNIT_WORD and TCF.WEEKLY_UNIT_WORD[counter] or unitName or ""
  unit = tonumber(unit)
  return TCF.Commas(unit and floor(g / unit) or g) .. (word ~= "" and (" " .. word) or "")
end
local function payIcons(pay)
  local s = "+" .. TCF.Commas(pay.coins or 0)
  if (pay.tickets or 0) > 0 then
    s = s .. string.format("  |T%s:12:12|t%d", TCF.Icon(TCF.FAIRE and TCF.FAIRE.TICKET_ICON or "INV_Misc_Ticket_Darkmoon_01"), pay.tickets)
  end
  local ch = pay.chest and TCF.CHEST_BY_KEY[pay.chest]
  if ch then s = s .. "  |T" .. TCF.Icon(ch.icon) .. ":12:12|t" end
  return s
end
local function payWords(pay)
  local parts = { TCF.Commas(pay.coins or 0) .. " TapCoins" }
  if (pay.tickets or 0) > 0 then parts[#parts + 1] = TCF.Commas(pay.tickets) .. " Prize Tickets" end
  local ch = pay.chest and TCF.CHEST_BY_KEY[pay.chest]
  if ch then parts[#parts + 1] = TCF.WithArticle(ch.name) end
  if #parts == 1 then return parts[1] end
  return table.concat(parts, ", ", 1, #parts - 1) .. " and " .. parts[#parts]
end
-- everything a weekly's tiers pay, added up
local function payTotal(pays)
  local c, t, n = 0, 0, 0
  for _, p in ipairs(pays) do c = c + (p.coins or 0); t = t + (p.tickets or 0); if p.chest then n = n + 1 end end
  return c, t, n
end
TCF.UI.WeeklyTierGoal, TCF.UI.WeeklyPayWords = tierGoal, payWords

function TCF.UI.WeeklyPicker(qp, row)
  local U = TCF.UI
  local Text, Button = U.Text, U.Button
  local MAXC = 6
  local NT = #TCF.WEEKLY_TIERS
  -- (1.9.1: as wide as the switch above it, 536, so the Quests side's headings don't show at its sides; each
  -- choice shows its three tiers, so the rows are taller and the panel too)
  -- (1.9.1 merge) PAD under the last row: 6, so that with four choices the panel still ends over the Weekly
  -- Commissions heading (the panel at -368, its heading 8 px into it) now that it starts 4 px lower
  local ROW_H, ROW_GAP, TOP, PAD = 58, 61, 82, 6
  local panel = U.Panel(qp, 536, TOP + 4 * ROW_GAP + PAD, 1)
  -- (1.9.1 merge) just under the Night Fair's switch (238 x 26 at y 15, its bottom at 41), with a little gap
  panel:SetPoint("TOP", 0, -44)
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
    local o = U.Panel(panel, 484, ROW_H, 0.85)
    o:SetPoint("TOP", 0, -TOP - (k - 1) * ROW_GAP)
    o.icon = o:CreateTexture(nil, "ARTWORK"); o.icon:SetSize(34, 34); o.icon:SetPoint("TOPLEFT", 8, -8)
    o.name = Text(o, "GameFontNormal", nil, "LEFT"); o.name:SetPoint("TOPLEFT", 50, -6)
    -- (1.9.1) the three tiers side by side under the name, the whole width: the goal, then what it pays
    o.tiers = {}
    for t = 1, NT do
      local x = 50 + (t - 1) * 144
      local g = Text(o, "GameFontHighlightSmall", nil, "LEFT"); g:SetPoint("TOPLEFT", x, -23); g:SetWidth(140)
      local pz = Text(o, "GameFontHighlightSmall", nil, "LEFT"); pz:SetPoint("TOPLEFT", x, -38); pz:SetWidth(140)
      for _, fs in ipairs({ g, pz }) do if fs.SetWordWrap then fs:SetWordWrap(false) end end
      if pz.SetTextColor then pz:SetTextColor(1, 0.82, 0) end
      o.tiers[t] = { goal = g, pay = pz }
    end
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
    o.pick:SetPoint("TOPRIGHT", -8, -4)
    if o.pick.SetHeight then o.pick:SetHeight(18) end
    o.pays = Text(o, "GameFontHighlightSmall", nil, "RIGHT"); o.pays:SetPoint("TOPRIGHT", o, "TOPRIGHT", -86, -8)
    -- the whole story on hover: every tier with its pay, about how long, and why it can't be picked now
    U.Tip(o, function(tt)
      if not o.tpl then return end
      tt:AddLine(o.tpl[1], 1, 0.82, 0)
      tt:AddLine(o.goalText or "", 1, 1, 1, true)
      for t, line in ipairs(o.tierLines or {}) do tt:AddLine(line, t == 1 and 1 or 0.85, t == 1 and 1 or 0.85, t == 1 and 1 or 0.85, true) end
      tt:AddLine(o.deliver and "Claim each crate when it is packed." or "Claim each tier when you reach it. One you leave is paid at the weekly reset.", 0.8, 0.8, 0.8, true)
      if o.effort then tt:AddLine("For a casual week, " .. o.effort .. ".", 0.8, 0.8, 0.8, true) end
      if o.deliver then tt:AddLine(DELIVER_LINE, 1, 0.7, 0.4, true) end
      if o.block then tt:AddLine(o.block, 1, 0.4, 0.4, true) end
    end)
    o:EnableMouse(true)
    opts[k] = o
  end

  local p = { panel = panel }
  -- what a weekly pays in all, as the row shows it before a pick
  local function paysText()
    local c, t = payTotal(TCF.WEEKLY_TIERS)
    return string.format("up to %s  |T%s:14:14|t%d", TCF.Commas(c),
      TCF.Icon(TCF.FAIRE and TCF.FAIRE.TICKET_ICON or "INV_Misc_Ticket_Darkmoon_01"), t)
  end
  function p:Refresh()
    local list = TCF:WeeklyChoices()
    local q = TCF.db.quests
    local wleft = max(0, TCF.QuestWeekEnd(q and q.week) - (TCF.ProfNow and TCF.ProfNow() or time()))
    -- (as tall as its choices: four, or five with the mine's)
    panel:SetHeight(TOP + max(4, min(MAXC, #list)) * ROW_GAP + PAD)
    local c, t, n = payTotal(TCF.WEEKLY_TIERS)
    sub:SetText(string.format("Each quest has %d tiers and pays at every tier you reach: up to %s TapCoins, %d Prize Tickets and %d chests, once for your account. %s. %dd %dh left this week.",
      NT, TCF.Commas(c), t, n, countsText(list), floor(wleft / 86400), floor(wleft % 86400 / 3600)))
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
        o.tierLines = {}
        for t2, cell in ipairs(o.tiers) do
          local pay = preview.pay and preview.pay[t2] or TCF.WEEKLY_TIERS[t2]
          local goal = tierGoal(tpl[3], preview.unit, preview.unitName, t2, preview.goals and preview.goals[t2] or 0)
          cell.goal:SetText(string.format("|cffaaaaaaTier %d:|r %s", t2, goal))
          cell.pay:SetText(payIcons(pay))
          o.tierLines[t2] = string.format("Tier %d: %s. Pays %s.", t2, goal, payWords(pay))
        end
        o.pays:SetText(o.block and "|cffff6060not enough days left|r" or "")
        o.pick:SetEnabled(not o.block)
        o:Show()
      else
        o:Hide()
      end
    end
  end
  function p:Open() self:Refresh(); panel:Show() end
  -- the Quests side's help line at the page's foot hides under the panel (p.help, set by UI.lua)
  -- (1.9.1 review) and so do the Weekly Commissions under it: the panel's foot cut across their row's top
  panel:SetScript("OnShow", function() if p.help then p.help:Hide() end; if p.comm then p.comm:Hide() end end)
  panel:SetScript("OnHide", function() if p.help then p.help:Show() end; if p.comm then p.comm:Show() end end)
  -- (1.9.1) the weekly row's bar: a third for each tier, a gold mark where each tier is reached
  row.bar:SetWidth(300)
  -- (short gold notches just outside the bar, a px off it so they stay clear of the bar's text, and a thin
  -- dark divider in the bar, as the XP bar's, under the text: the centred text always covers both thirds)
  local marks = {}
  for t = 1, NT - 1 do
    local x = 300 * t / NT
    -- (1.9.1 merge) 2 px each, so the upper ones stay clear of the description above the bar
    local up = row.bar:CreateTexture(nil, "OVERLAY"); up:SetSize(2, 2); up:SetColorTexture(1, 0.82, 0, 1)
    up:SetPoint("BOTTOM", row.bar, "TOPLEFT", x, 1)
    local dn = row.bar:CreateTexture(nil, "OVERLAY"); dn:SetSize(2, 2); dn:SetColorTexture(1, 0.82, 0, 1)
    dn:SetPoint("TOP", row.bar, "BOTTOMLEFT", x, -1)
    local mid = row.bar:CreateTexture(nil, "ARTWORK", nil, 7); mid:SetSize(1, 12); mid:SetColorTexture(0, 0, 0, 0.6)
    mid:SetPoint("CENTER", row.bar, "LEFT", x, 0)
    for _, m in ipairs({ up, dn, mid }) do m:Hide(); marks[#marks + 1] = m end
  end
  row.tierMarks = marks
  -- (the pay and its chest icons stay on one line, also in the narrow compact row)
  if row.reward.SetWordWrap then row.reward:SetWordWrap(false) end
  local function showMarks(on) for _, m in ipairs(marks) do m:SetShown(on) end end
  -- the weekly row while nothing is picked
  function p:ShowRow()
    row.quest = nil
    row:Show()
    showMarks(false)
    row.icon:SetTexture(TCF.Icon("INV_Misc_QuestionMark")); row.icon:SetDesaturated(false)
    row.name:SetText("Weekly quest: pick one")
    row.desc:SetText("Choose this week's quest. Nothing counts until you pick.")
    row.bar:SetMinMaxValues(0, 1); row.bar:SetValue(0)
    row.barText:SetText(#TCF:WeeklyChoices() .. " to choose from, 3 tiers each")
    row.reward:SetText(paysText())
    row.claim:SetEnabled(true)
    row.claim:SetText("Choose")
  end
  -- (1.9.1) a picked weekly with tiers on the row (UI.lua's RefreshQuests has set it up as any quest first):
  -- "Tier 2 of 3: 61,240 / 100,000 taps", the bar in thirds, Claim while a tier waits
  function p:TierRow(quest)
    local st = TCF.QuestTiered(quest) and TCF:WeeklyTierState(quest)
    showMarks(st and true or false)
    if not st then return end
    row.bar:SetMinMaxValues(0, st.n); row.bar:SetValue(st.bar)
    local ready = st.ready > 0
    row.bar:SetStatusBarColor(ready and 0.2 or 0.15, ready and 0.8 or 0.45, ready and 0.2 or 0.9)
    local text
    if st.done >= st.n then
      text = string.format("All %d tiers done", st.n)
    elseif ready and not (TCF.QUEST_DELIVERY and TCF.QUEST_DELIVERY[quest.counter]) then
      text = string.format("Tier %d of %d reached, claim it", st.done + st.ready, st.n)
    elseif TCF.QUEST_DELIVERY and TCF.QUEST_DELIVERY[quest.counter] then
      text = string.format("Tier %d of %d: %d / %d packed", st.work, st.n, st.prog, st.goal)
    else
      local unit = tonumber(quest.unit)
      local word = TCF.WEEKLY_UNIT_WORD[quest.counter] or quest.unitName or ""
      text = string.format("Tier %d of %d: %s / %s %s", st.work, st.n, TCF.Commas(unit and floor(st.prog / unit) or st.prog),
        TCF.Commas(unit and floor(st.goal / unit) or st.goal), word)
    end
    row.barText:SetText(text)
    -- what the Claim button pays now (every tier that waits), else the next tier's; all done: what it paid
    local pays = {}
    local from, to = st.done + 1, st.done + max(1, st.ready)
    if st.done >= st.n then from, to = 1, st.n end
    for t = from, to do
      local pay = type(quest.pay) == "table" and quest.pay[t] or TCF.WEEKLY_TIERS[t]
      if pay then pays[#pays + 1] = pay end
    end
    if #pays > 0 then
      local c, tk = payTotal(pays)
      local icons = ""
      for _, pay in ipairs(pays) do
        local ch = pay.chest and TCF.CHEST_BY_KEY[pay.chest]
        if ch then icons = icons .. "  |T" .. TCF.Icon(ch.icon) .. ":14:14|t" end
      end
      row.reward:SetText(string.format("%s%s%s", U.coinStr(c, 13),
        tk > 0 and string.format("  |T%s:14:14|t%d", TCF.Icon(TCF.FAIRE.TICKET_ICON), tk) or "", icons))
    end
    row.claim:SetEnabled(ready)
    row.claim.on = ready   -- (kept where the tests can read it)
    row.claim:SetText(st.done >= st.n and "Done" or (st.ready > 1 and string.format("Claim %d", st.ready) or "Claim"))
  end
  -- the picked quest on hover: its goal, its tiers, and whether the reset pays it
  U.Tip(row, function(tt)
    local q = row.quest
    if type(q) ~= "table" then
      tt:AddLine("Weekly quest", 1, 0.82, 0)
      tt:AddLine("Pick one of this week's quests with the Choose button. Each has 3 tiers and pays at every tier you reach. " .. countsText() .. ".", 1, 1, 1, true)
      return
    end
    tt:AddLine(tostring(q.name), 1, 0.82, 0)
    tt:AddLine(tostring(q.desc or ""), 1, 1, 1, true)
    local st = TCF.QuestTiered(q) and TCF:WeeklyTierState(q)
    if st then
      for t = 1, st.n do
        local pay = type(q.pay) == "table" and q.pay[t] or TCF.WEEKLY_TIERS[t]
        local state = t <= st.done and "|cff20ff20claimed|r" or (t <= st.done + st.ready and "|cff20ff20ready|r") or "|cff999999to go|r"
        tt:AddLine(string.format("Tier %d: %s, %s (%s)", t, tierGoal(q.counter, q.unit, q.unitName, t, q.goals[t]), payWords(pay or {}), state), 1, 1, 1, true)
      end
    end
    if q.claimed then return end
    if TCF.QUEST_DELIVERY and TCF.QUEST_DELIVERY[q.counter] then
      tt:AddLine(DELIVER_LINE, 1, 0.7, 0.4, true)
    else
      tt:AddLine("A tier you reach but don't claim is paid out for you at the weekly reset.", 0.7, 0.7, 0.7, true)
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
