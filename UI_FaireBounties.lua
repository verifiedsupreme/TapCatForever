-- TapCatForever: the Faire Bounties on the Quests page (1.8.0). A reroll button on each daily bounty, and a
-- strip between the dailies and the weekly quest: Silas's Purse (all three bounties), Yebb Neblegear's
-- Time-Lock Coffer with its three brass gauges, and the Faire Week punch card (with any Deck Box waiting).
-- UI.lua builds the page and calls TCF.UI.BountyRow / TCF.UI.BountyStrip; the rules are FaireBounties.lua.
--
-- One OnUpdate on the strip runs everything that moves (it only runs while the Quests page is shown): the
-- gauge needles ease toward the coffer's age, a Golden coffer glows, and the pops when a coffer opens, the
-- Purse arrives, a stamp lands or a bounty is rerolled. Every texture is made once; nothing is created
-- while it plays, and text is only formatted once a second.
local ADDON, TCF = ...

local F = TCF.FAIRE
local floor, min, max, sin, cos, pi = math.floor, math.min, math.max, math.sin, math.cos, math.pi
local ART = TCF.ART_PATH .. "faire\\"
local GLOW = TCF.ART_PATH .. "casino\\glow"
local SPARK = TCF.ART_PATH .. "casino\\sparkle"
local PURPLE = { 0.62, 0.36, 1.00 }
local GOLD = { 1.00, 0.80, 0.25 }
local GAUGE_MIN, GAUGE_MAX = -0.75 * pi, 0.75 * pi   -- the dial's sweep (needle up is 0)

local rows = {}   -- the daily rows, for the reroll flash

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
  claimed = "This bounty is already claimed.",
  done = "This bounty is finished. Claim it instead.",
  coins = "You don't have enough TapCoins for another reroll today.",
  none = "There is no other bounty to swap in right now.",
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
    tt:AddLine("Reroll this bounty", 1, 0.82, 0)
    tt:AddLine("Swap it for a different bounty with the same goal tier, so it pays the same Prize Tickets. A bounty that fills while your cat fights is swapped for another one that does, if it was the only one.", 1, 1, 1, true)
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

---------------------------------------------------------------- the strip
function TCF.UI.BountyStrip(qp, win)
  local U = TCF.UI
  local Text, Button, Tip = U.Text, U.Button, U.Tip
  local s = U.Panel(qp, 508, 54, 0.9)
  if s.SetBackdropBorderColor then s:SetBackdropBorderColor(PURPLE[1], PURPLE[2], PURPLE[3], 0.9) end
  local tint = s:CreateTexture(nil, "BACKGROUND", nil, 1)
  tint:SetColorTexture(PURPLE[1], PURPLE[2], PURPLE[3], 0.07); tint:SetPoint("TOPLEFT", 4, -4); tint:SetPoint("BOTTOMRIGHT", -4, 4)
  for _, x in ipairs({ 170, 340 }) do
    local d = s:CreateTexture(nil, "ARTWORK"); d:SetColorTexture(PURPLE[1], PURPLE[2], PURPLE[3], 0.35)
    d:SetSize(1, 40); d:SetPoint("LEFT", x, 0)
  end
  local function hot(x, w)   -- a mouse area over one section, for its tooltip
    local h = CreateFrame("Frame", nil, s); h:SetPoint("TOPLEFT", x, -4); h:SetSize(w, 46); h:EnableMouse(true)
    return h
  end

  ------------------------------------------------ Silas's Purse
  local purseHot = hot(4, 164)
  local purse = s:CreateTexture(nil, "ARTWORK"); purse:SetSize(40, 40); purse:SetPoint("CENTER", s, "LEFT", 30, 0)
  purse:SetTexture(F.PURSE_ICON)
  local purseGlow = s:CreateTexture(nil, "BACKGROUND", nil, 3); purseGlow:SetTexture(GLOW); purseGlow:SetBlendMode("ADD")
  purseGlow:SetSize(64, 64); purseGlow:SetPoint("CENTER", purse, "CENTER"); purseGlow:SetVertexColor(PURPLE[1], PURPLE[2], PURPLE[3]); purseGlow:SetAlpha(0)
  local purseName = Text(s, "GameFontNormalSmall", "Silas's Purse", "LEFT"); purseName:SetPoint("TOPLEFT", 56, -9)
  local pips = {}
  for k = 1, 3 do
    local p = s:CreateTexture(nil, "ARTWORK"); p:SetSize(15, 15); p:SetPoint("TOPLEFT", 54 + (k - 1) * 16, -25)
    pips[k] = p
  end
  local purseText = Text(s, "GameFontHighlightSmall", nil, "LEFT"); purseText:SetPoint("LEFT", pips[3], "RIGHT", 5, 0); purseText:SetWidth(66)
  Tip(purseHot, function(tt)
    tt:AddLine("Silas's Purse", 1, 0.82, 0)
    tt:AddLine(string.format("Claim all three of the day's Faire Bounties and Silas Darkmoon hands you his Purse: %d TapCoins, %d Prize Tickets, Yebb Neblegear's Time-Lock Coffer and a stamp on your Faire Week punch card.",
      F.PURSE_COINS, F.PURSE_TICKETS), 1, 1, 1, true)
    tt:AddLine("Finished bounties you haven't claimed are paid out for you at the daily reset, Purse included, so a day of fighting is never lost. Deliveries of mine goods are the one exception: claim them yourself.", 0.4, 1, 0.4, true)
    local q = TCF.db.quests
    local n = TCF.FaireBountiesClaimed(q and q.daily)
    tt:AddLine(TCF:FairePurseGiven() and "Today's Purse: given." or string.format("Today: %d of 3 claimed.", n), 0.88, 0.66, 1)
  end)

  ------------------------------------------------ the Time-Lock Coffer
  local cofferHot = hot(172, 112)
  local coffer = s:CreateTexture(nil, "ARTWORK"); coffer:SetSize(40, 40); coffer:SetPoint("CENTER", s, "LEFT", 198, 0)
  local cofferGlow = s:CreateTexture(nil, "BACKGROUND", nil, 3); cofferGlow:SetTexture(GLOW); cofferGlow:SetBlendMode("ADD")
  cofferGlow:SetSize(70, 70); cofferGlow:SetPoint("CENTER", coffer, "CENTER"); cofferGlow:SetVertexColor(GOLD[1], GOLD[2], GOLD[3]); cofferGlow:SetAlpha(0)
  local cofferName = Text(s, "GameFontNormalSmall", "Time-Lock Coffer", "LEFT"); cofferName:SetPoint("TOPLEFT", 222, -6)
  local gauges = {}
  for k = 1, 3 do
    local g = s:CreateTexture(nil, "ARTWORK"); g:SetSize(20, 20); g:SetPoint("TOPLEFT", 222 + (k - 1) * 22, -19)
    g:SetTexture(ART .. "gauge")
    local nd = s:CreateTexture(nil, "OVERLAY"); nd:SetSize(20, 20); nd:SetPoint("CENTER", g, "CENTER")
    nd:SetTexture(ART .. "needle")
    local lamp = s:CreateTexture(nil, "OVERLAY", nil, 2); lamp:SetTexture(GLOW); lamp:SetBlendMode("ADD")
    lamp:SetSize(30, 30); lamp:SetPoint("CENTER", g, "CENTER"); lamp:SetVertexColor(GOLD[1], GOLD[2], GOLD[3]); lamp:SetAlpha(0)
    gauges[k] = { face = g, needle = nd, lamp = lamp, at = 0, want = 0 }
  end
  local cofferText = Text(s, "GameFontHighlightSmall", nil, "LEFT"); cofferText:SetPoint("TOPLEFT", 222, -41); cofferText:SetWidth(118)
  if cofferText.SetWordWrap then cofferText:SetWordWrap(false) end
  -- Open: a Golden coffer opens at once (it plays its own sound); before that it asks first, saying what
  -- waiting would pay, so a stray click never throws the overnight Golden away
  local open = Button(s, "Open", 50, 20, function()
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
  open:SetPoint("TOPLEFT", 290, -20)
  local function cofferTip(tt)
    tt:AddLine("Yebb Neblegear's Time-Lock Coffer", 1, 0.82, 0)
    tt:AddLine("Silas's Purse brings one. It ripens on the clock, even while you're logged out, and you open it whenever you like:", 1, 1, 1, true)
    for g, gr in ipairs(F.COFFER_GRADES) do
      local from = g == 1 and "Under 4 hours" or (g == 2 and "From 4 hours" or "From 8 hours")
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
      tt:AddLine("No coffer waiting. Claim all three bounties for the next one.", 0.88, 0.66, 1, true)
    end
  end
  Tip(cofferHot, cofferTip); Tip(open, cofferTip)

  ------------------------------------------------ the Faire Week punch card
  local punchHot = hot(342, 138)
  local card = s:CreateTexture(nil, "ARTWORK"); card:SetSize(136, 34); card:SetPoint("TOPLEFT", 344, -5)
  card:SetTexture(ART .. "punchcard")
  local cardName = Text(s, "GameFontNormalSmall", "Faire Week", "CENTER"); cardName:SetPoint("TOP", card, "TOP", 0, -5)
  cardName:SetTextColor(0.42, 0.18, 0.62)
  local holes = {}
  for k = 1, F.PUNCH_SLOTS do
    local h = s:CreateTexture(nil, "OVERLAY"); h:SetSize(14, 14)
    h:SetPoint("CENTER", card, "TOPLEFT", 18 + (k - 1) * 16.7, -24)
    local mark
    if F.PUNCH[k] then   -- a prize on this stamp
      mark = s:CreateTexture(nil, "OVERLAY", nil, 3); mark:SetSize(9, 9); mark:SetPoint("CENTER", h, "TOPRIGHT", -1, -1)
      local r = F.PUNCH[k]
      mark:SetTexture(r.deckBox and F.DECK_BOX_ICON or (r.chest and TCF.Icon(TCF.CHEST_BY_KEY[r.chest] and TCF.CHEST_BY_KEY[r.chest].icon or "INV_Box_02")) or TCF.Icon(F.TICKET_ICON))
    end
    holes[k] = { tex = h, mark = mark, popT = -1 }
  end
  local punchText = Text(s, "GameFontHighlightSmall", nil, "LEFT"); punchText:SetPoint("TOPLEFT", card, "BOTTOMLEFT", 4, -2); punchText:SetWidth(132)
  if punchText.SetWordWrap then punchText:SetWordWrap(false) end
  local box = CreateFrame("Button", nil, s); box:SetSize(22, 22); box:SetPoint("TOPLEFT", 482, -8)
  local boxIcon = box:CreateTexture(nil, "ARTWORK"); boxIcon:SetAllPoints(); boxIcon:SetTexture(F.DECK_BOX_ICON)
  box:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
  local boxN = Text(box, "NumberFontNormalSmall", nil, "RIGHT"); boxN:SetPoint("BOTTOMRIGHT", 3, -3)
  box:SetScript("OnClick", function()
    TCF:PlaySound("click")
    local res, why = TCF:FaireOpenDeckBox()
    if not res and why == "none" then TCF:Print("You have no Darkmoon Deck Box to open.", true) end
  end)
  Tip(box, function(tt)
    tt:AddLine("Darkmoon Deck Box", 1, 0.82, 0)
    tt:AddLine("One draw from Sayge's Darkmoon Deck that is always Epic or better. It counts toward Sayge's Promise (pity) like any other draw, and deals for the cat chosen in \"Deal for\".", 1, 1, 1, true)
    tt:AddLine(string.format("You have %d. Click to open one.", TCF:FaireState().deckBoxes), 0.4, 1, 0.4)
  end)
  Tip(punchHot, function(tt)
    tt:AddLine("Faire Week punch card", 1, 0.82, 0)
    tt:AddLine("Each day's Purse adds one stamp. The days don't need to be in a row, and the card starts over at the weekly reset, so four days a week still earn two prizes.", 1, 1, 1, true)
    for k = 1, F.PUNCH_SLOTS do
      local t = TCF.FairePunchText(k)
      if t then tt:AddLine(string.format("Stamp %d: %s", k, t), 0.88, 0.66, 1, true) end
    end
    tt:AddLine(string.format("This week: %d of %d stamps.", TCF:FairePunch().n, F.PUNCH_SLOTS), 0.4, 1, 0.4)
  end)

  ------------------------------------------------ pops (pooled, made once)
  local sparks = {}
  for k = 1, 10 do
    local t = s:CreateTexture(nil, "OVERLAY", nil, 5); t:SetTexture(SPARK); t:SetBlendMode("ADD"); t:SetSize(12, 12); t:Hide()
    sparks[k] = { tex = t, a = (k - 1) / 10 * 2 * pi, sp = 30 + (k % 3) * 12 }
  end
  local float = Text(s, "GameFontNormal", nil, "CENTER"); float:SetPoint("CENTER", coffer, "CENTER"); float:Hide()
  local fx = { coffer = -1, purse = -1, sparkX = 0, golden = false, t = 0, acc = 1 }

  local function burst(x, r, g, b)
    fx.sparkT, fx.sparkX = 0, x
    for _, p in ipairs(sparks) do p.tex:SetVertexColor(r, g, b); p.tex:Show() end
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
    if not c then cofferText:SetText("|cff888888Comes with the Purse|r")
    else
      local nextIn, nextGr = TCF:FaireCofferNext()
      if nextIn then cofferText:SetText(string.format("%s in %s", nextGr.name, hm(nextIn)))
      else cofferText:SetText("|cffffd100Golden, open it|r") end
    end
  end

  function s:Update()
    local f = TCF:FaireState()
    local q = TCF.db.quests
    local n = TCF.FaireBountiesClaimed(q and q.daily)
    local given = TCF:FairePurseGiven()
    for k, p in ipairs(pips) do p:SetTexture(ART .. ((given or k <= n) and "punch_stamp" or "punch_hole")) end
    purseText:SetText(given and "|cff20ff20Given today|r" or string.format("%d of 3", n))
    purse:SetDesaturated(not given and n == 0)
    readCoffer()
    local pc = TCF:FairePunch()
    for k, h in ipairs(holes) do
      local done = k <= pc.n
      h.tex:SetTexture(ART .. (done and "punch_stamp" or "punch_hole"))
      if h.mark then h.mark:SetShown(not done) end
    end
    local nextK
    for k = pc.n + 1, F.PUNCH_SLOTS do if F.PUNCH[k] then nextK = k; break end end
    punchText:SetText(nextK and string.format("%d of %d, prize at %d", pc.n, F.PUNCH_SLOTS, nextK)
      or string.format("|cff20ff20%d of %d, all prizes|r", pc.n, F.PUNCH_SLOTS))
    box:SetShown(f.deckBoxes > 0)
    boxN:SetText(f.deckBoxes > 1 and f.deckBoxes or "")
    -- what just happened plays here (it waits for the page if the window was closed)
    if TCF.faireCofferFx then
      local e = TCF.faireCofferFx
      TCF.faireCofferFx = nil
      fx.coffer = 0
      float:SetText(e.tickets > 0 and string.format("+%d |cffffd100TapCoins|r  +%d |cffe0a8ffTickets|r", e.coins, e.tickets)
        or string.format("+%d |cffffd100TapCoins|r", e.coins))
      float:Show()
      burst(198, GOLD[1], GOLD[2], e.g == 3 and 0.25 or 0.7)
    end
    if TCF.fairePurseFx then
      TCF.fairePurseFx = nil
      fx.purse = 0
      if not fx.sparkT then burst(30, PURPLE[1], PURPLE[2], PURPLE[3]) end
    end
    if TCF.fairePunchFx then
      local k = TCF.fairePunchFx
      TCF.fairePunchFx = nil
      if holes[k] then holes[k].popT = 0 end
    end
    if TCF.faireRerollFx then
      local r = rows[TCF.faireRerollFx]
      TCF.faireRerollFx = nil
      if r then r.flashT = 0; r.flash:Show() end
    end
  end

  ------------------------------------------------ one OnUpdate for everything that moves
  s:SetScript("OnUpdate", function(_, e)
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
      local p = fx.coffer
      local sc = p < 0.18 and 1 + 0.45 * easeOut(p / 0.18) or max(1, 1.45 - 0.45 * easeOut(min(1, (p - 0.18) / 0.32)))
      coffer:SetSize(40 * sc, 40 * sc)
      float:ClearAllPoints(); float:SetPoint("CENTER", coffer, "CENTER", 0, 10 + 34 * easeOut(min(1, p / 1.6)))
      float:SetAlpha(p < 1.1 and 1 or max(0, 1 - (p - 1.1) / 0.6))
      if p >= 1.7 then fx.coffer = -1; float:Hide(); coffer:SetSize(40, 40) end
    end
    -- the Purse arrives: a purple swell
    if fx.purse >= 0 then
      fx.purse = fx.purse + e
      local p = fx.purse
      purseGlow:SetAlpha(p < 0.2 and p / 0.2 or max(0, 1 - (p - 0.2) / 0.9))
      local sc = 1 + 0.3 * sin(min(1, p / 0.45) * pi)
      purse:SetSize(40 * sc, 40 * sc)
      if p >= 1.1 then fx.purse = -1; purseGlow:SetAlpha(0); purse:SetSize(40, 40) end
    end
    -- sparks fly out and fall
    if fx.sparkT then
      fx.sparkT = fx.sparkT + e
      local p = fx.sparkT
      for _, sp in ipairs(sparks) do
        local d = sp.sp * easeOut(min(1, p / 0.7))
        sp.tex:ClearAllPoints()
        sp.tex:SetPoint("CENTER", s, "LEFT", fx.sparkX + cos(sp.a) * d, sin(sp.a) * d - 18 * p * p)
        sp.tex:SetAlpha(max(0, 1 - p / 0.9))
      end
      if p >= 0.9 then fx.sparkT = nil; for _, sp in ipairs(sparks) do sp.tex:Hide() end end
    end
    -- a new stamp lands
    for _, h in ipairs(holes) do
      if h.popT >= 0 then
        h.popT = h.popT + e
        local p = min(1, h.popT / 0.35)
        local sz = 14 * (2.2 - 1.2 * easeOut(p))
        h.tex:SetSize(sz, sz); h.tex:SetAlpha(0.3 + 0.7 * p)
        if p >= 1 then h.popT = -1; h.tex:SetSize(14, 14); h.tex:SetAlpha(1) end
      end
    end
    -- a rerolled bounty flashes
    for _, r in pairs(rows) do
      if r.flashT >= 0 then
        r.flashT = r.flashT + e
        r.flash:SetAlpha(max(0, 0.8 * (1 - r.flashT / 0.7)))
        if r.flashT >= 0.7 then r.flashT = -1; r.flash:Hide() end
      end
    end
  end)
  s:SetScript("OnShow", function(self) self:Update() end)
  return s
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
  local panel = U.Panel(qp, 508, 380, 0.97)
  panel:SetPoint("TOP", 0, -40)
  if panel.SetFrameLevel and qp.GetFrameLevel then panel:SetFrameLevel((qp:GetFrameLevel() or 1) + 20) end
  if panel.SetBackdropBorderColor then panel:SetBackdropBorderColor(GOLD[1], GOLD[2], GOLD[3], 1) end
  panel:EnableMouse(true)
  panel:Hide()
  local title = Text(panel, "GameFontNormalLarge", "Pick this week's quest", "LEFT"); title:SetPoint("TOPLEFT", 16, -14)
  local sub = Text(panel, "GameFontHighlightSmall", nil, "LEFT"); sub:SetPoint("TOPLEFT", 16, -38); sub:SetWidth(476)
  local close = Button(panel, "Close", 80, 22, function() panel:Hide() end)
  close:SetPoint("TOPRIGHT", -10, -10)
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
