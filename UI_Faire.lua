-- TapCatForever: the Darkmoon Faire side of the Quests tab (1.8.0; 1.9.1 a side of its own). A two-way
-- switch at the top of the Quests tab, on both sides, shows "Quests" or "Darkmoon Faire"; the Faire side
-- sits under the switch, so the way back is always where you clicked to get in. The rules are Faire.lua,
-- FairePouches.lua and FaireBounties.lua; the cards are turned over by FaireReveal.lua; Silas's offer for
-- old pouches (the migration window) is UI_FairePouches.lua; the Ticket Booth is UI_FaireBounties.lua.
--
--   Ticket Booth    Silas's Purse, Yebb's Time-Lock Coffer, the Faire Week punch card (and Deck Boxes),
--                   the Ticket Jar and Silas's old pouches (1.9.1)
--   Sayge's Table   the fortnight's featured banner, the draws (one card, a Spread of Five, "Deal
--                   everything", Sayge's free Reading, Deck Boxes), Sayge's Promise (the pity meter, with
--                   the exact counts) and the "Deal for" cat's Dark Fortunes
--   Odds            the next draw's odds as the deck rolls them (TCF:FaireOdds), the base odds, the long-run
--                   rates with pity and what each rarity holds
--   Album           the 32 cards by deck (missing ones as silhouettes, Gilded ones shimmer), Professor
--                   Paleo's turn-ins and re-deals, and the Faire prizes
--   Lhara's Curios  Faire Tokens for Spares, missing cards, featured prizes you missed and card backs
--   History         the last 100 results, newest first
--
-- Where you go (1.9.1): the Quests tab (text tab, round button, compact menu) always shows the Quests side;
-- the header ticket shows the Faire side, and a second click goes back; closing the window or leaving the
-- tab goes back to the Quests side for next time; switching sides closes the weekly picker.
--
-- One OnUpdate on the view (it only runs while the view is shown) moves what moves: the banner's glow and
-- the Gilded cards' foil. Text is only set in Update, which runs with the window's refresh. Nothing is made
-- after the view is built.
--   TCF:ShowFaire(view)      the Quests tab's Faire side (view: "booth", "table", "odds", "album", "curios",
--                            "history"; default the last one shown)
--   TCF:HideFaire()          back to the Quests side
--   TCF:FaireWaiting()       true while something waits at the Faire (the switch's glow), and what
--   TCF.UI.FaireView(qp, win), TCF.UI.FaireHeaderButton(win), TCF.UI.FaireSwitch(qp, win)
--                            built by the window (see the end of this file)
local ADDON, TCF = ...

local F = TCF.FAIRE
local floor, min, max, sin, pi = math.floor, math.min, math.max, math.sin, math.pi
local ART = TCF.ART_PATH .. "faire\\"
local GLOW = TCF.ART_PATH .. "casino\\glow"
local V = 0.75             -- every card texture holds its card in the top three quarters
local SHINE = 2.4          -- a Gilded card's foil sweeps across once every 2.4 seconds
local PURPLE = { 0.62, 0.36, 1.00 }
local GOLD = { 1.00, 0.80, 0.25 }
local ORANGE = { 1.00, 0.50, 0.00 }
local TOP = 58             -- the sub views start under the sub tabs and the ticket strip
local SWITCH_H = 38        -- (1.9.1) the Quests / Darkmoon Faire switch above the view
local HISTORY_ROWS = 14
local HISTORY_STEP = 24    -- (1.9.1, was 26: the switch took the room)
local MISSING_PER_PAGE = 16
local PAST_PER_PAGE = 12  -- Lhara's missed featured prizes, paged (up to 13 can be missed once all 8 Legendaries are live)

local VIEWS = { "booth", "table", "odds", "album", "curios", "history" }
local DEFAULT_VIEW = "booth"
local VIEW_NAME = { booth = "Ticket Booth", table = "Sayge's Table", odds = "Odds", album = "Album", curios = "Lhara's Curios", history = "History" }
local VIEW_TIP = {
  booth = "Silas's Purse, Yebb's Time-Lock Coffer, the Faire Week punch card, the Ticket Jar and Silas's old pouches.",
  table = "The featured banner, your draws, Sayge's free Reading, Deck Boxes and Sayge's Promise (pity).",
  odds = "The exact odds of your next draw, the base odds, the long-run rates and what each rarity holds.",
  album = "Your Darkmoon cards by deck, Gilded copies and Spares, and Professor Paleo's deck turn-ins.",
  curios = "Lhara trades Faire Tokens for Spares and sells missing cards, featured prizes you missed and card backs.",
  history = "Your last 100 cards from Sayge's deck, newest first.",
}
TCF.FAIRE_VIEWS = VIEWS
local KIND = { companion = "Companion", skin = "Cat skin", effect = "Back effect", shoulder = "Shoulder cosmetic",
  head = "Head cosmetic", chest = "Chest cosmetic", back = "Back cosmetic", main = "Main hand cosmetic",
  off = "Off hand cosmetic", tap = "Tap effect" }
local SOURCE = { reading = "Sayge's Reading", box = "Deck Box" }

local function C(n) return TCF.Commas(n) end
local function plural(n, one, many) return n == 1 and one or many end
local function tickets(n) return TCF.FaireTicketsWord and TCF.FaireTicketsWord(n) or (C(n) .. " Prize Tickets") end
local function rcol(r) local x = TCF.RARITY[r] or TCF.RARITY[1]; return x.color end
local function pct(x) return TCF.FairePct(x) end
local function hm(secs)
  if TCF.FaireHM then return TCF.FaireHM(secs) end
  return string.format("%dm", floor(max(0, secs) / 60))
end
local function now() return (GetServerTime and GetServerTime()) or time() end
local function icon(name) return "|T" .. TCF.Icon(name) .. ":16:16|t" end
local TICKET = "INV_Misc_Ticket_Darkmoon_01"
local TOKEN = "INV_Misc_Coin_17"

-- a button's enabled state, kept where the tests can read it
local function enable(b, on)
  on = on and true or false
  b.on = on
  if b.SetEnabled then b:SetEnabled(on) end
end

local function tex(parent, layer, sub, file)
  local t = parent:CreateTexture(nil, layer, nil, sub or 0)
  if file then t:SetTexture(ART .. file) end
  return t
end

local function level(fr, parent, plus)
  if fr.SetFrameLevel and parent.GetFrameLevel then pcall(fr.SetFrameLevel, fr, (parent:GetFrameLevel() or 1) + plus) end
end

---------------------------------------------------------------- save data
-- db.faire.bannerSeen: the fortnight the Table last showed (the header button glows for a new one)
function TCF.FaireRepairView(self, f)
  local s = tonumber(f.bannerSeen)
  if s and (s ~= s or s < 0 or s > 100000 or s ~= floor(s)) then s = nil end
  f.bannerSeen = s
end

-- the sub view last shown (a convenience, kept in the window settings; the Ticket Booth, the default, is
-- not stored). (1.9.1) An older build reads "booth" as unknown and opens its Table.
local function savedView()
  local ui = TCF.db and TCF.db.ui
  local v = ui and ui.faireView
  for _, k in ipairs(VIEWS) do if k == v then return v end end
  if ui then ui.faireView = nil end
  return DEFAULT_VIEW
end

-- true while there is something new on the banner the Table hasn't shown yet
function TCF:FaireBannerNew()
  local f = self:FaireState()
  return f.bannerSeen ~= self:FaireFortnight()
end

---------------------------------------------------------------- asking first
local function confirm(text, fn) return TCF.UI.FaireConfirm(text, fn) end   -- UI_FaireBounties.lua

---------------------------------------------------------------- words shared by the views and their tooltips
local function prizeExists(p)
  if p.kind == "companion" then return TCF.COMPANION_BY_KEY and TCF.COMPANION_BY_KEY[p.companion] ~= nil end
  return TCF.ITEMS and TCF.ITEMS[p.item] ~= nil
end

local function prizeTip(tt, p, where)
  local f = TCF:FaireState()
  local col = rcol(p.rarity)
  tt:AddLine(p.name, col[1], col[2], col[3])
  tt:AddLine(TCF.RARITY[p.rarity].name .. " " .. (KIND[p.kind] or "cosmetic"), 1, 1, 1)
  if p.rarity == 5 then
    tt:AddLine(string.format("A Legendary card from Sayge's deck is the featured prize %d%% of the time. If it isn't, your next Legendary is the featured prize for sure.",
      floor(F.FEATURED_CHANCE * 100 + 0.5)), 1, 1, 1, true)
  else
    tt:AddLine(string.format("Half of all Epic cards are one of the fortnight's two featured Epics from the Darkmoon Carnival set. Collect all %d for the title \"%s\".",
      #F.CARNIVAL, F.CARNIVAL_TITLE), 1, 1, 1, true)
  end
  if f.prizes[p.id] then
    tt:AddLine(string.format("You have it. Another copy pays %d Faire Tokens instead.", p.rarity == 5 and F.DUP_FEATURED_TOKENS or F.DUP_EPIC_TOKENS), 0.4, 1, 0.4, true)
  elseif where == "past" then
    local price = TCF:FairePrice("prize", p.id)
    if price then tt:AddLine(string.format("Lhara sells it for %d Faire Tokens.", price), 0.88, 0.66, 1, true) end
  elseif where == "later" then
    tt:AddLine("Not featured this fortnight. It comes back in its turn on the banner, and once its fortnight has passed Lhara sells it.", 0.7, 0.7, 0.7, true)
  end
  if not prizeExists(p) then
    tt:AddLine("Its look arrives in a later patch. Win it first and your cats get it the moment it does.", 0.7, 0.7, 0.7, true)
  end
  tt:AddLine(p.kind == "companion" and "A companion for your whole account. No combat power." or "Cosmetic for every cat. No combat power.", 0.7, 0.7, 0.7, true)
end

-- what a rarity holds, built from FaireData.lua's numbers (the Odds view and its tooltips)
local function holdsText(r)
  if r == 1 then
    local w = {}
    for _, e in ipairs(F.COMMON) do w[e.kind] = e.weight end
    return string.format("A Faire Prize: %d to %d TapCoins (%d%%), gear for your cat (%d%%), a Dark Fortune (%d%%), %d min of Trade Gold (%d%%) or %d tickets (%d%%).",
      F.COIN_PRIZE[1], F.COIN_PRIZE[2], w.coins or 0, w.gear or 0, w.fortune or 0, floor(F.GOLD_SECONDS / 60), w.gold or 0, F.TICKETS_BACK, w.tickets or 0)
  elseif r == 2 then
    return string.format("A Two, Three or Four of any deck. One you don't have is %d times as likely. A first copy also pays %d TapCoins.",
      F.CARD_UNOWNED_WEIGHT, F.FIRST_COPY_COINS[2] or 0)
  elseif r == 3 then
    return string.format("A Five, Six or Seven, the same way. A first copy also pays %d TapCoins.", F.FIRST_COPY_COINS[3] or 0)
  elseif r == 4 then
    local s = F.EPIC_SPLIT
    return string.format("%d%% a featured Epic, %d%% an Eight, %d%% a Darkmoon Prize Chest (a Heroic Cache).",
      floor(s.featured * 100 + 0.5), floor(s.eight * 100 + 0.5), floor(s.chest * 100 + 0.5))
  end
  return string.format("%d%% the featured Legendary (always after a miss), else an Ace you're missing, then a past featured Legendary you missed.",
    floor(F.FEATURED_CHANCE * 100 + 0.5))
end
TCF.FaireHoldsText = holdsText

-- "2h ago", "5m ago", "just now", "3 days ago"
local function ago(t)
  local d = max(0, time() - (tonumber(t) or 0))
  if d < 60 then return "just now" end
  if d < 3600 then return floor(d / 60) .. "m ago" end
  if d < 86400 then return floor(d / 3600) .. "h ago" end
  local n = floor(d / 86400)
  return n .. plural(n, " day ago", " days ago")
end

---------------------------------------------------------------- a small card (Album, Lhara's Curios)
-- c:Set(card, copies, spares): a missing card is a dark silhouette with a question mark, an owned one its
-- deck's frame and emblem, a Gilded one gold with the foil sweep (moved by the view's OnUpdate)
local function MiniCard(parent, view, w)
  local h = floor(w * 1.5 + 0.5)
  local c = CreateFrame("Button", nil, parent)
  c:SetSize(w, h)
  c.back = tex(c, "ARTWORK", 0, "card_back"); c.back:SetAllPoints(); c.back:SetTexCoord(0, 1, 0, V)
  c.face = tex(c, "ARTWORK", 0, "card_face"); c.face:SetAllPoints(); c.face:SetTexCoord(0, 1, 0, V)
  c.icon = tex(c, "ARTWORK", 1); c.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  c.icon:SetPoint("TOPLEFT", c, "TOPLEFT", w * 28 / 128, -h * 32 / 192)
  c.icon:SetPoint("BOTTOMRIGHT", c, "BOTTOMRIGHT", -w * 28 / 128, h * 88 / 192)
  c.frame = tex(c, "ARTWORK", 2, "card_frame"); c.frame:SetAllPoints(); c.frame:SetTexCoord(0, 1, 0, V)
  c.shine = tex(c, "OVERLAY", 0, "shimmer"); c.shine:SetAllPoints(); c.shine:SetBlendMode("ADD"); c.shine:Hide()
  c.num = c:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall"); c.num:SetPoint("CENTER", c, "TOPLEFT", w * 0.2, -h * 0.09)
  c.q = c:CreateFontString(nil, "OVERLAY", "GameFontDisableLarge"); c.q:SetPoint("CENTER", 0, 2); c.q:SetText("?")
  c.count = c:CreateFontString(nil, "OVERLAY", "NumberFontNormalSmall"); c.count:SetPoint("BOTTOMRIGHT", 3, -2)
  c:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
  c.phase = (#view.minis % 7) * 0.31   -- the sweeps don't all run together
  view.minis[#view.minis + 1] = c
  -- gilded: (1.9.1) the Gilded frame whatever the copies (every card of a raised deck)
  function c:Set(card, copies, spares, gilded)
    self.card = card
    local d = card and F.DECK_BY_KEY[card.deck]
    if not d then self:Hide(); return end
    self:Show()
    copies, spares = copies or 0, spares or 0
    self.copies, self.spares = copies, spares
    local have = copies > 0
    self.face:SetShown(have); self.frame:SetShown(have); self.num:SetShown(have)
    self.back:SetShown(not have); self.q:SetShown(not have)
    self.icon:SetTexture(TCF.Icon(card.icon))
    local gold = have and (copies >= 2 or gilded) and true or false
    if have then
      local col = gold and GOLD or d.color
      self.frame:SetVertexColor(col[1], col[2], col[3])
      self.icon:SetDesaturated(false); self.icon:SetAlpha(1)
      self.num:SetText(card.numeral)
      local rc = rcol(card.rarity)
      self.num:SetTextColor(rc[1], rc[2], rc[3])
    else
      self.back:SetVertexColor(0.16, 0.13, 0.22)
      self.icon:SetDesaturated(true); self.icon:SetAlpha(0.25)
    end
    self.gilded = gold
    if not self.gilded then self.shine:Hide() end
    self.count:SetText(spares > 0 and ("+" .. spares) or "")
  end
  return c
end

local function cardTip(tt, c, extra)
  local card = c.card
  if not card then return end
  local d = F.DECK_BY_KEY[card.deck]
  local col = rcol(card.rarity)
  tt:AddLine(card.name, col[1], col[2], col[3])
  tt:AddLine(string.format("%s card of the %s deck", TCF.RARITY[card.rarity].name, d and d.name or "?"), 1, 1, 1)
  local copies, spares = TCF:FaireCardCopies(card.id)
  local lv = TCF:FaireDeckLevel(card.deck)
  if copies == 0 then tt:AddLine("Not found yet.", 0.7, 0.7, 0.7)
  elseif copies == 1 then tt:AddLine("In your Album. Your next copy turns it Gilded.", 0.4, 1, 0.4, true)
  else tt:AddLine("Gilded. Any more copies are Spares.", GOLD[1], GOLD[2], GOLD[3], true) end
  if lv >= 2 then
    tt:AddLine(string.format("Its deck is Level %d, so every card in it has a Gilded frame.", lv), GOLD[1], GOLD[2], GOLD[3], true)
  end
  if spares > 0 then
    tt:AddLine(string.format("Spares: %d. Lhara gives %d Faire Tokens for each, and Professor Paleo's raise takes one of each card in a deck.",
      spares, F.SPARE_TOKENS[card.rarity]), 0.88, 0.66, 1, true)
  end
  tt:AddLine(string.format("Chance on your next draw: %s", pct(TCF:FaireCardChance(card.id))), 0.55, 0.8, 1)
  if card.rarity == 5 then
    tt:AddLine("Aces come from a Legendary that isn't the featured prize: one you're missing first.", 0.7, 0.7, 0.7, true)
  elseif card.rarity == 4 then
    tt:AddLine("Eights come from Epic cards that aren't a featured Epic or a prize chest.", 0.7, 0.7, 0.7, true)
  end
  local price = TCF:FairePrice("card", card.id)
  if price then tt:AddLine(string.format("Lhara sells it for %d Faire Tokens.", price), 0.88, 0.66, 1) end
  if extra then tt:AddLine(extra, 0, 1, 0) end
end

-- (1.9.1) for Professor Paleo's raise dialog and Lhara's Wild Cards (UI_FaireLevels.lua)
TCF.UI.FaireMiniCard, TCF.UI.FaireCardTip = MiniCard, cardTip

---------------------------------------------------------------- the top: sub tabs, tickets and "Deal for"
-- (1.9.1) the ticket strip: "100 Prize Tickets   23,480 Faire Tokens", or with the short words
-- "100 Tickets   23,480 Tokens" when the long ones would run into "Deal for"
function TCF.FaireStripText(tickets, tokens, short)
  return string.format("%s |cffffffff%s|r %s   %s |cffffffff%s|r %s", icon(TICKET), C(tickets), short and "Tickets" or "Prize Tickets",
    icon(TOKEN), C(tokens), short and "Tokens" or "Faire Tokens")
end
-- a FontString's width for this text: the client's own measure, or (where it has none) a generous guess
-- (12 px letters about 7 wide, an icon 16)
function TCF.FaireTextWidth(fs, text)
  local w = fs and fs.GetUnboundedStringWidth and fs:GetUnboundedStringWidth()
  if type(w) ~= "number" or w <= 0 then w = fs and fs.GetStringWidth and fs:GetStringWidth() end
  if type(w) == "number" and w > 0 then return w end
  local plain, icons = text:gsub("|T.-|t", "")
  plain = plain:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")
  local n = icons * 16
  for i = 1, #plain do
    local ch = plain:sub(i, i)
    if ch:find("[il%.,'|]") then n = n + 3.5
    elseif ch:find("[fjrt ]") then n = n + 4.5
    elseif ch:find("[mw]") then n = n + 10
    elseif ch:find("[MW]") then n = n + 11.5
    elseif ch:find("%u") then n = n + 8.5
    elseif ch:find("%d") then n = n + 7
    else n = n + 6.8 end
  end
  return n
end
-- the strip's room in the 560 wide view: from its left (14) to 8 short of "Deal for". x: where the next
-- "Deal for" icon would go (counted from the view's right), so the leftmost icon's left edge is x + 2 and
-- "Deal for" (about 44 wide) ends 6 before it
function TCF.FaireStripRoom(x, dealShown)
  if not dealShown then return 532 end
  return max(120, 560 + (x + 2 - 6 - 44) - 14 - 8)
end

local function buildTop(v, win)
  local U = TCF.UI
  local Text, Button, Tip = U.Text, U.Button, U.Tip
  -- the backdrop: a dark Faire purple over the page, with a soft glow from the top
  local bg = v:CreateTexture(nil, "BACKGROUND", nil, -8)
  bg:SetPoint("TOPLEFT", 4, -4); bg:SetPoint("BOTTOMRIGHT", -4, 4); bg:SetColorTexture(0.07, 0.04, 0.11, 1)
  local glow = v:CreateTexture(nil, "BACKGROUND", nil, -7)
  glow:SetTexture(GLOW); glow:SetBlendMode("ADD"); glow:SetVertexColor(PURPLE[1], PURPLE[2], PURPLE[3]); glow:SetAlpha(0.18)
  glow:SetPoint("TOPLEFT", -60, 40); glow:SetPoint("BOTTOMRIGHT", v, "TOPRIGHT", 60, -150)

  v.tabs = {}
  for i, key in ipairs(VIEWS) do
    local b = Button(v, VIEW_NAME[key], 86, 22, function() v:SetView(key); TCF:PlaySound("click") end)
    if b.SetNormalFontObject then
      b:SetNormalFontObject("GameFontNormalSmall"); b:SetHighlightFontObject("GameFontHighlightSmall")
      if b.SetDisabledFontObject then b:SetDisabledFontObject("GameFontDisableSmall") end
    end
    b:SetPoint("TOPLEFT", 10 + (i - 1) * 90, -6)
    Tip(b, function(tt) tt:AddLine(VIEW_NAME[key], 1, 0.82, 0); tt:AddLine(VIEW_TIP[key], 1, 1, 1, true) end)
    b.key = key
    v.tabs[i] = b
  end
  -- (1.9.1) no way back in this row: the switch above the view is it

  -- tickets, tokens and today's Ticket Jar
  v.purse = Text(v, "GameFontHighlight", nil, "LEFT"); v.purse:SetPoint("TOPLEFT", 14, -36)
  local hotP = CreateFrame("Frame", nil, v); hotP:SetPoint("TOPLEFT", 10, -30); hotP:SetSize(270, 24); hotP:EnableMouse(true)
  Tip(hotP, function(tt)
    local f = TCF:FaireState()
    tt:AddLine("Darkmoon Faire Prize Tickets", 1, 0.82, 0)
    tt:AddLine(string.format("You have %s: %d %s from Sayge's deck. Daily quests, the weekly quest, Silas's Purse, the coffer, the punch card, Weekly Commissions and your cats' play earn more. Tickets are never sold for TapCoins, and the Casino never pays or takes them.",
      C(f.tickets), floor(f.tickets / F.TICKETS_PER_DRAW), plural(floor(f.tickets / F.TICKETS_PER_DRAW), "draw", "draws")), 1, 1, 1, true)
    TCF:FaireJarTip(tt)
    tt:AddLine(" ")
    tt:AddLine("Faire Tokens", 1, 0.82, 0)
    tt:AddLine(string.format("You have %s. Every draw gives %d, Spares and prizes you already have give more. Spend them at Lhara's Curios. Lhara never sells tickets.",
      C(f.tokens), F.TOKENS_PER_DRAW), 1, 1, 1, true)
  end)

  -- "Deal for": the cat that gets gear, chests, Dark Fortunes and Trade Gold from the deck
  -- (the icons are packed right to left on each update, so cats you don't have leave no gaps)
  local label = Text(v, "GameFontNormalSmall", "Deal for", "RIGHT")
  v.dealLabel = label
  v.dealBtns = {}
  for i = #TCF.CLASSES, 1, -1 do
    local cl = TCF.CLASSES[i]
    local b = CreateFrame("Button", nil, v)
    b:SetSize(20, 20); b:SetPoint("TOPRIGHT", -12 - 22 * (#TCF.CLASSES - i), -32)
    local t = b:CreateTexture(nil, "ARTWORK"); t:SetAllPoints(); TCF.SetClassIcon(t, cl.key)
    b.icon = t
    b.sel = b:CreateTexture(nil, "OVERLAY"); b.sel:SetPoint("TOPLEFT", -4, 4); b.sel:SetPoint("BOTTOMRIGHT", 4, -4)
    b.sel:SetTexture("Interface\\Buttons\\CheckButtonHilight"); b.sel:SetBlendMode("ADD")
    b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    b.class = cl.key
    b:SetScript("OnClick", function()
      if TCF:SetFaireDealFor(cl.key) then TCF:PlaySound("click"); v:Update(true) end
    end)
    Tip(b, function(tt)
      local cd = TCF.db.classData[cl.key]
      tt:AddLine("Deal for your " .. cl.name .. " cat", cl.color[1], cl.color[2], cl.color[3])
      if cd then tt:AddLine(string.format("Level %d", tonumber(cd.level) or 1), 1, 1, 1) end
      tt:AddLine("Gear, Darkmoon Prize Chests, Sayge's Dark Fortunes and Trade Gold from the deck go to this cat. Cards, prizes, titles and tokens are for your whole account.", 1, 1, 1, true)
      if TCF:FaireDealFor() == cl.key then tt:AddLine("Dealing for this cat now.", 0.4, 1, 0.4) else tt:AddLine("Click to deal for this cat.", 0, 1, 0) end
    end)
    v.dealBtns[i] = b
  end
  label:SetPoint("RIGHT", v.dealBtns[1], "LEFT", -6, 0)

  function v:UpdateTop()
    local f = TCF:FaireState()
    local deal = TCF:FaireDealFor()
    local x, leftmost = -12, nil
    for i = #self.dealBtns, 1, -1 do
      local b = self.dealBtns[i]
      local has = TCF.db.classData[b.class] ~= nil
      b:SetShown(has)
      if has then
        b:ClearAllPoints(); b:SetPoint("TOPRIGHT", x, -32)
        x = x - 22; leftmost = b
      end
      b.sel:SetShown(b.class == deal)
      b.icon:SetDesaturated(b.class ~= deal); b.icon:SetAlpha(b.class == deal and 1 or 0.65)
    end
    self.dealLabel:SetShown(leftmost ~= nil)
    if leftmost then self.dealLabel:ClearAllPoints(); self.dealLabel:SetPoint("RIGHT", leftmost, "LEFT", -6, 0) end
    -- (1.9.1) tickets and tokens with commas, kept clear of "Deal for": the short words once the long ones
    -- don't fit (4 and 5 digit counts), and never wider than the room left
    local room = TCF.FaireStripRoom(x, leftmost ~= nil)
    self.purse:SetWidth(room)
    if self.purse.SetWordWrap then self.purse:SetWordWrap(false) end
    local long = TCF.FaireStripText(f.tickets, f.tokens, false)
    self.purse:SetText(long)
    if TCF.FaireTextWidth(self.purse, long) > room then self.purse:SetText(TCF.FaireStripText(f.tickets, f.tokens, true)) end
    self.purseRoom = room
    for _, b in ipairs(self.tabs) do if b.key == self.view then b:LockHighlight() else b:UnlockHighlight() end end
  end
end

---------------------------------------------------------------- Sayge's Table
local function buildBanner(v, p)
  local U = TCF.UI
  local Text, Tip = U.Text, U.Tip
  local b = CreateFrame("Frame", nil, p, U.BT)
  b:SetSize(536, 112); b:SetPoint("TOPLEFT", 12, -4)
  b.art = b:CreateTexture(nil, "BACKGROUND", nil, 0); b.art:SetPoint("TOPLEFT", 3, -3); b.art:SetPoint("BOTTOMRIGHT", -3, 3)
  b.art:SetTexCoord(0, 1, 0.12, 0.956)
  if b.SetBackdrop then
    b:SetBackdrop({ edgeFile = "Interface\\Tooltips\\UI-Tooltip-Border", edgeSize = 14, insets = { left = 3, right = 3, top = 3, bottom = 3 } })
    if b.SetBackdropBorderColor then b:SetBackdropBorderColor(GOLD[1], GOLD[2], GOLD[3], 1) end
  end
  -- quiet panels behind the words at both ends, and a strip along the bottom
  local function shade(x, w, h, y)
    local t = b:CreateTexture(nil, "BACKGROUND", nil, 2); t:SetColorTexture(0.03, 0.01, 0.06, 0.62)
    t:SetPoint("TOPLEFT", x, y or -3); t:SetSize(w, h)
    return t
  end
  shade(3, 196, 86); shade(356, 177, 86); shade(3, 530, 20, -89)
  b.cap = Text(b, "GameFontNormalSmall", "Featured Legendary", "LEFT"); b.cap:SetPoint("TOPLEFT", 12, -9)
  b.legBtn = CreateFrame("Button", nil, b); b.legBtn:SetSize(44, 44); b.legBtn:SetPoint("TOPLEFT", 12, -26)
  b.legGlow = b:CreateTexture(nil, "BACKGROUND", nil, 4); b.legGlow:SetTexture(GLOW); b.legGlow:SetBlendMode("ADD")
  b.legGlow:SetSize(90, 90); b.legGlow:SetPoint("CENTER", b.legBtn, "CENTER"); b.legGlow:SetVertexColor(ORANGE[1], ORANGE[2], ORANGE[3])
  b.legIcon = b.legBtn:CreateTexture(nil, "ARTWORK"); b.legIcon:SetAllPoints(); b.legIcon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  b.legName = Text(b, "GameFontNormal", nil, "LEFT"); b.legName:SetPoint("TOPLEFT", 64, -28); b.legName:SetWidth(130)
  b.legName:SetTextColor(ORANGE[1], 0.62, 0.15)
  b.legKind = Text(b, "GameFontHighlightSmall", nil, "LEFT"); b.legKind:SetPoint("TOPLEFT", b.legName, "BOTTOMLEFT", 0, -3); b.legKind:SetWidth(130)
  Tip(b.legBtn, function(tt) if b.leg then prizeTip(tt, b.leg, "now") end end)
  b.epCap = Text(b, "GameFontNormalSmall", "Featured Epics", "LEFT"); b.epCap:SetPoint("TOPLEFT", 366, -9)
  b.ep = {}
  for i = 1, 2 do
    local e = CreateFrame("Button", nil, b); e:SetSize(26, 26); e:SetPoint("TOPLEFT", 366, -26 - (i - 1) * 30)
    e.icon = e:CreateTexture(nil, "ARTWORK"); e.icon:SetAllPoints(); e.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    e.name = Text(b, "GameFontHighlightSmall", nil, "LEFT"); e.name:SetPoint("LEFT", e, "RIGHT", 6, 0); e.name:SetWidth(126)
    Tip(e, function(tt) if e.prize then prizeTip(tt, e.prize, "now") end end)
    b.ep[i] = e
  end
  b.foot = Text(b, "GameFontHighlightSmall", nil, "LEFT"); b.foot:SetPoint("BOTTOMLEFT", 12, 8); b.foot:SetWidth(512)
  local hot = CreateFrame("Frame", nil, b); hot:SetPoint("BOTTOMLEFT", 3, 3); hot:SetSize(530, 20); hot:EnableMouse(true)
  Tip(hot, function(tt)
    local nb = TCF:FaireBanner(1)
    tt:AddLine("The featured banner", 1, 0.82, 0)
    tt:AddLine("The featured Legendary and two featured Epics change at every second weekly reset. Prizes you miss are never gone: Lhara sells them once their fortnight has passed.", 1, 1, 1, true)
    tt:AddLine(string.format("Next banner: %s, with %s and %s.", nb.legendary.name, nb.epics[1].name, nb.epics[2].name), 0.88, 0.66, 1, true)
  end)

  function b:Update()
    local f = TCF:FaireState()
    local bn = TCF:FaireBanner()
    -- the Faire moves between Goldshire and Mulgore every fortnight
    self.art:SetTexture(ART .. (bn.index % 2 == 0 and "banner_goldshire" or "banner_mulgore"))
    self.leg = bn.legendary
    self.legIcon:SetTexture(TCF.Icon(bn.legendary.icon))
    local own = f.prizes[bn.legendary.id] and true or false
    self.legName:SetText(bn.legendary.name)
    self.legKind:SetText((KIND[bn.legendary.kind] or "Cosmetic") .. (own and "\n|cff40ff40You have it|r" or ""))
    for i, e in ipairs(self.ep) do
      local pz = bn.epics[i]
      e.prize = pz
      e.icon:SetTexture(TCF.Icon(pz.icon))
      e.name:SetText(pz.name .. (f.prizes[pz.id] and " |cff40ff40(have)|r" or ""))
      local col = rcol(4)
      e.name:SetTextColor(col[1], col[2], col[3])
    end
    local days = TCF:FaireBannerDaysLeft()
    local nb = TCF:FaireBanner(1)
    self.foot:SetText(string.format("New banner in %d %s. Next: |cffff9a30%s|r with %s and %s.", days, plural(days, "day", "days"),
      nb.legendary.name, nb.epics[1].name, nb.epics[2].name))
  end
  return b
end

local function buildDraws(v, p)
  local U = TCF.UI
  local Text, Button, Tip = U.Text, U.Button, U.Tip
  local d = U.Panel(p, 536, 74, 0.9); d:SetPoint("TOPLEFT", 12, -122)
  if d.SetBackdropBorderColor then d:SetBackdropBorderColor(PURPLE[1], PURPLE[2], PURPLE[3], 0.9) end
  local function tooFew(n)
    local have = TCF:FaireState().tickets
    TCF:Print(string.format("That costs %s. You have %s.", tickets(n * F.TICKETS_PER_DRAW), C(have)), true)
  end
  local function draw(n)
    local res, why = TCF:FaireDraw(n)
    if not res and why == "tickets" then tooFew(n) end
  end
  local defs = {
    { key = "one", label = "Draw a card", run = function() draw(1) end },
    { key = "spread", label = "Spread of Five", run = function() draw(F.SPREAD) end },
    { key = "all", label = "Deal everything", run = function()
      local n = min(F.DEAL_MAX, floor(TCF:FaireState().tickets / F.TICKETS_PER_DRAW))
      if n < 1 then return tooFew(1) end
      if n <= F.SPREAD then return draw(n) end
      confirm(string.format("Deal %d cards for %s?\n\nEvery card is saved before it is turned over.", n, tickets(n * F.TICKETS_PER_DRAW)),
        function() TCF:FaireDealAll() end)
    end },
    { key = "reading", label = "Sayge's Reading", run = function()
      local res, why = TCF:FaireReading()
      if not res and why == "done" then TCF:Print("Sayge reads your cards once a day. Come back tomorrow.", true) end
    end },
    { key = "box", label = "Open a Deck Box", run = function()
      local res, why = TCF:FaireOpenDeckBox()
      if not res and why == "none" then TCF:Print("You have no Darkmoon Deck Box to open. The punch card's 6th stamp gives one, and a Guild Quartermaster sells one a week for Guild Marks.", true) end
    end },
  }
  d.btn, d.cap = {}, {}
  for i, def in ipairs(defs) do
    local b = Button(d, def.label, 100, 26, function() def.run(); TCF:PlaySound("click") end)
    b:SetPoint("TOPLEFT", 12 + (i - 1) * 104, -10)
    local c = Text(d, "GameFontDisableSmall", nil, "CENTER"); c:SetPoint("TOP", b, "BOTTOM", 0, -4); c:SetWidth(100)
    d.btn[def.key], d.cap[def.key] = b, c
  end
  Tip(d.btn.one, function(tt)
    tt:AddLine("Draw a card", 1, 0.82, 0)
    tt:AddLine(string.format("One card from Sayge's Darkmoon Deck for %s. Every draw also gives a Faire Token. The odds are on the Odds page and in Sayge's Promise below.", tickets(F.TICKETS_PER_DRAW)), 1, 1, 1, true)
  end)
  Tip(d.btn.spread, function(tt)
    tt:AddLine("Spread of Five", 1, 0.82, 0)
    tt:AddLine(string.format("Five cards for %s. A Spread is exactly five single draws: the same odds, the same pity and no hidden bonus. The best card is turned over last.", tickets(F.SPREAD * F.TICKETS_PER_DRAW)), 1, 1, 1, true)
  end)
  Tip(d.btn.all, function(tt)
    local n = min(F.DEAL_MAX, floor(TCF:FaireState().tickets / F.TICKETS_PER_DRAW))
    tt:AddLine("Deal everything", 1, 0.82, 0)
    tt:AddLine(string.format("As many cards as your tickets cover, up to %d a click, turned over in one wave. Legendaries wait face down for their own flip at the end.", F.DEAL_MAX), 1, 1, 1, true)
    tt:AddLine(n > 0 and string.format("Now: %d %s for %s.", n, plural(n, "card", "cards"), tickets(n * F.TICKETS_PER_DRAW)) or "You need more tickets.", 0.4, 1, 0.4)
  end)
  Tip(d.btn.reading, function(tt)
    tt:AddLine("Sayge's Reading", 1, 0.82, 0)
    tt:AddLine("Free once a day. Sayge lays three cards face down: pick one and it is yours, a normal draw at the normal odds that counts toward Sayge's Promise. The other two are turned over in grey as \"Sayge also saw\". They were rolled at the same odds, never staged.", 1, 1, 1, true)
    tt:AddLine(TCF:FaireReadingReady() and "Ready today." or "Done for today. Sayge reads again after the daily reset.", 0.4, 1, 0.4)
  end)
  Tip(d.btn.box, function(tt)
    local o = TCF:FaireOdds("box")
    tt:AddLine("Darkmoon Deck Box", 1, 0.82, 0)
    tt:AddLine("One draw that is always Epic or better. The punch card's 6th stamp gives one, and a Guild Quartermaster sells one a week for Guild Marks (Apprentice rank, once for your whole account). It counts toward Sayge's Promise like any other draw.", 1, 1, 1, true)
    tt:AddLine(string.format("Now: Legendary %s, Epic %s.", pct(o.odds[5]), pct(o.odds[4])), 0.55, 0.8, 1)
    tt:AddLine(string.format("You have %d.", TCF:FaireState().deckBoxes), 0.4, 1, 0.4)
  end)

  function d:Update()
    local f = TCF:FaireState()
    local cost = F.TICKETS_PER_DRAW
    local n = min(F.DEAL_MAX, floor(f.tickets / cost))
    enable(self.btn.one, f.tickets >= cost)
    enable(self.btn.spread, f.tickets >= F.SPREAD * cost)
    enable(self.btn.all, n >= 1)
    local ready = TCF:FaireReadingReady()
    enable(self.btn.reading, ready)
    enable(self.btn.box, f.deckBoxes > 0)
    self.cap.one:SetText(tickets(cost))
    self.cap.spread:SetText(tickets(F.SPREAD * cost))
    self.cap.all:SetText(n > 0 and string.format("%d %s", n, plural(n, "card", "cards")) or "up to " .. F.DEAL_MAX .. " cards")
    self.cap.reading:SetText(ready and "Free today" or "Back tomorrow")
    self.cap.box:SetText(f.deckBoxes > 0 and string.format("%d waiting", f.deckBoxes) or "Epic or better")
  end
  return d
end

local function buildPity(v, p)
  local U = TCF.UI
  local Text, Tip = U.Text, U.Tip
  local m = U.Panel(p, 536, 116, 0.9); m:SetPoint("TOPLEFT", 12, -202)
  if m.SetBackdropBorderColor then m:SetBackdropBorderColor(GOLD[1], GOLD[2], GOLD[3], 0.8) end
  local title = Text(m, "GameFontNormal", "Sayge's Promise", "LEFT"); title:SetPoint("TOPLEFT", 12, -9)
  local sub = Text(m, "GameFontDisableSmall", "your pity, counted for your whole account", "LEFT"); sub:SetPoint("LEFT", title, "RIGHT", 8, -1)
  local rows = {
    { key = "l", name = "Legendary", hard = F.LEG_HARD, color = ORANGE },
    { key = "e", name = "Epic or better", hard = F.EPIC_HARD, color = rcol(4) },
    { key = "r", name = "Rare or better", hard = F.RARE_EVERY, color = rcol(3) },
  }
  m.bars = {}
  for i, r in ipairs(rows) do
    local y = -28 - (i - 1) * 19
    local label = Text(m, "GameFontHighlightSmall", r.name, "LEFT"); label:SetPoint("TOPLEFT", 12, y - 2); label:SetWidth(100)
    local bar = CreateFrame("StatusBar", nil, m); bar:SetSize(258, 12); bar:SetPoint("TOPLEFT", 120, y)
    bar:SetStatusBarTexture("Interface\\TargetingFrame\\UI-StatusBar"); bar:SetStatusBarColor(r.color[1], r.color[2], r.color[3])
    local bbg = bar:CreateTexture(nil, "BACKGROUND"); bbg:SetAllPoints(); bbg:SetColorTexture(0, 0, 0, 0.7)
    local rim = bar:CreateTexture(nil, "OVERLAY"); rim:SetTexture(ART .. "meter")
    rim:SetSize(258 * 256 / 232, 12 * 32 / 14); rim:SetPoint("CENTER", bar, "CENTER", 0, 0)
    local txt = Text(m, "GameFontHighlightSmall", nil, "LEFT"); txt:SetPoint("LEFT", bar, "RIGHT", 16, 0); txt:SetWidth(140)
    bar:SetMinMaxValues(0, r.hard)
    bar.txt, bar.def = txt, r
    if r.key == "l" then
      -- where the Legendary chance starts to climb
      local tick = bar:CreateTexture(nil, "OVERLAY", nil, 1); tick:SetColorTexture(GOLD[1], GOLD[2], GOLD[3], 0.95)
      tick:SetSize(2, 16); tick:SetPoint("CENTER", bar, "LEFT", 258 * (F.LEG_SOFT - 1) / F.LEG_HARD, 0)
    end
    local hot = CreateFrame("Frame", nil, m); hot:SetPoint("TOPLEFT", 8, y + 3); hot:SetSize(520, 18); hot:EnableMouse(true)
    Tip(hot, function(tt)
      local pz = TCF:FaireState().pity
      tt:AddLine(r.name, r.color[1], r.color[2], r.color[3])
      if r.key == "l" then
        tt:AddLine(string.format("A Legendary is %s for draws 1 to %d since your last one. From draw %d its chance rises by %d points a draw, and draw %d is certain.",
          pct(F.BASE[5]), F.LEG_SOFT - 1, F.LEG_SOFT, floor(F.LEG_STEP * 100 + 0.5), F.LEG_HARD), 1, 1, 1, true)
        tt:AddLine(string.format("On average that's one Legendary in %d draws.", F.LONGRUN_LEG_EVERY), 0.7, 0.7, 0.7, true)
      elseif r.key == "e" then
        tt:AddLine(string.format("Epic or better is certain by the %dth draw since your last one. On average it comes once in %d draws.", F.EPIC_HARD, F.LONGRUN_EPIC_EVERY), 1, 1, 1, true)
      else
        tt:AddLine(string.format("Every %dth draw without a Rare or better is Rare or better for sure (Rare or Epic at the base odds' ratio).", F.RARE_EVERY), 1, 1, 1, true)
      end
      tt:AddLine(string.format("Draws since the last one: %d.", pz[r.key] or 0), 0.4, 1, 0.4)
      -- a Legendary (or Epic or better) part way through a deal: the cards after it already count
      local since = r.key ~= "r" and TCF.FaireSinceText(pz, r.key)
      if since then tt:AddLine(since, 1, 0.82, 0, true) end
    end)
    bar.hot = hot
    m.bars[i] = bar
  end
  m.line = Text(m, "GameFontHighlightSmall", nil, "LEFT"); m.line:SetPoint("TOPLEFT", 12, -86); m.line:SetWidth(512)
  if m.line.SetJustifyV then m.line:SetJustifyV("TOP") end

  function m:Update()
    local f = TCF:FaireState()
    local o = TCF:FaireOdds()
    local pz = f.pity
    for _, bar in ipairs(self.bars) do
      local r = bar.def
      local n = pz[r.key] or 0
      bar:SetValue(n)
      local left = r.hard - n
      if r.key == "l" then
        bar.txt:SetText(string.format("%d of %d, next %s", n, r.hard, pct(o.odds[5])))
      else
        bar.txt:SetText(string.format("%d of %d, sure in %d", n, r.hard, left))
      end
    end
    -- after a deal with a Legendary part way through, the line says why the count isn't 0 (the bars
    -- already show the next draw's chances)
    self.line:SetText(o.legSince and (o.legSince .. " " .. o.featured) or o.line)
  end
  return m
end

local function buildFortunes(v, p)
  local U = TCF.UI
  local Text, Tip = U.Text, U.Tip
  local fr = U.Panel(p, 536, 50, 0.9); fr:SetPoint("TOPLEFT", 12, -322)
  fr.title = Text(fr, "GameFontNormalSmall", nil, "LEFT"); fr.title:SetPoint("TOPLEFT", 12, -8); fr.title:SetWidth(120)
  if fr.title.SetJustifyV then fr.title:SetJustifyV("TOP") end
  fr.btn = {}
  for i, fo in ipairs(F.FORTUNES) do
    local b = CreateFrame("Button", nil, fr); b:SetSize(28, 28); b:SetPoint("TOPLEFT", 138 + (i - 1) * 132, -11)
    b.icon = b:CreateTexture(nil, "ARTWORK"); b.icon:SetAllPoints(); b.icon:SetTexture(TCF.Icon(fo.icon))
    b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    b.txt = Text(fr, "GameFontHighlightSmall", nil, "LEFT"); b.txt:SetPoint("LEFT", b, "RIGHT", 6, 0); b.txt:SetWidth(96)
    b.kind = fo.key
    b:SetScript("OnClick", function()
      local class = TCF:FaireDealFor()
      local got, why = TCF:FaireUseFortune(fo.key, class)
      if got then
        TCF:PlaySound("rare")
        TCF:Print(string.format("%s started for your %s cat: %s for %s.", fo.name, TCF.CLASS_BY_KEY[class].name, fo.effect, hm(got)), true)
      elseif why == "full" then
        TCF:Print("That Fortune is already running 8 hours ahead. Start it again later.", true)
      else
        TCF:Print("Nothing banked of that Fortune for this cat yet. Common cards from Sayge's deck can hold one.", true)
      end
    end)
    Tip(b, function(tt)
      local class = TCF:FaireDealFor()
      local cl = TCF.CLASS_BY_KEY[class]
      tt:AddLine(fo.name, 1, 0.82, 0)
      tt:AddLine(string.format("%s for your %s cat for %s once started. Fortunes wait in that cat's bank, up to %s of each kind, and never run out until you start one.",
        fo.effect, cl and cl.name or "", hm(F.FORTUNE_SECONDS), hm(F.FORTUNE_BANK)), 1, 1, 1, true)
      local left, bank = TCF:FaireFortuneLeft(fo.key, class), TCF:FaireFortuneBanked(fo.key, class)
      if left > 0 then tt:AddLine("Running: " .. hm(left) .. " left.", 0.4, 1, 0.4) end
      tt:AddLine(bank > 0 and ("Banked: " .. hm(bank) .. ". Click to start up to " .. hm(F.FORTUNE_SECONDS) .. ".") or "Nothing banked.", bank > 0 and 0 or 0.7, bank > 0 and 1 or 0.7, bank > 0 and 0 or 0.7)
      tt:AddLine("Change the cat with \"Deal for\" at the top.", 0.7, 0.7, 0.7, true)
    end)
    fr.btn[i] = b
  end
  function fr:Update()
    local class = TCF:FaireDealFor()
    local cl = TCF.CLASS_BY_KEY[class]
    self.title:SetText(string.format("Dark Fortunes\n|cffbbbbbbfor your %s cat|r", cl and cl.name or ""))
    for _, b in ipairs(self.btn) do
      local left, bank = TCF:FaireFortuneLeft(b.kind, class), TCF:FaireFortuneBanked(b.kind, class)
      local bits = {}
      if left > 0 then bits[#bits + 1] = "|cff40ff40on " .. hm(left) .. "|r" end
      if bank > 0 then bits[#bits + 1] = hm(bank) .. " banked" end
      b.txt:SetText(#bits > 0 and table.concat(bits, "\n") or "|cff888888none banked|r")
      b.icon:SetDesaturated(left <= 0 and bank <= 0)
    end
  end
  return fr
end

local function buildTable(v, p)
  p.banner = buildBanner(v, p)
  p.draws = buildDraws(v, p)
  p.pity = buildPity(v, p)
  p.fortunes = buildFortunes(v, p)
  -- (1.9.1) the Ticket Jar line and the old pouches moved to the Ticket Booth
  function p:Update()
    self.banner:Update(); self.draws:Update(); self.pity:Update(); self.fortunes:Update()
    -- the Table has shown this fortnight's banner: the header button stops glowing for it
    local f = TCF:FaireState()
    local fn = TCF:FaireFortnight()
    if f.bannerSeen ~= fn then f.bannerSeen = fn; TCF:MarkDirty() end
  end
  return p
end

---------------------------------------------------------------- Odds
local function buildOdds(v, p)
  local U = TCF.UI
  local Text, Tip = U.Text, U.Tip
  local title = Text(p, "GameFontNormal", "The odds of your next draw", "LEFT"); title:SetPoint("TOPLEFT", 14, -4)
  local note = Text(p, "GameFontDisableSmall", "the same numbers the deck rolls", "LEFT"); note:SetPoint("LEFT", title, "RIGHT", 8, -1)
  local COLS = { { "Rarity", 14, 92 }, { "Next draw", 108, 64 }, { "Base", 174, 52 }, { "Over many draws", 228, 96 }, { "What it holds", 326, 222 } }
  for _, c in ipairs(COLS) do
    local h = Text(p, "GameFontNormalSmall", c[1], "LEFT"); h:SetPoint("TOPLEFT", c[2], -24); h:SetWidth(c[3])
  end
  local div = p:CreateTexture(nil, "ARTWORK"); div:SetColorTexture(GOLD[1], GOLD[2], GOLD[3], 0.4)
  div:SetSize(532, 1); div:SetPoint("TOPLEFT", 14, -38)
  p.rows = {}
  for i = 1, 5 do
    local r = 6 - i   -- Legendary first
    local y = -42 - (i - 1) * 52   -- (1.9.1: 52 a row, was 54, for the switch over the view)
    local row = CreateFrame("Frame", nil, p); row:SetPoint("TOPLEFT", 10, y); row:SetSize(540, 50); row:EnableMouse(true)
    local band = row:CreateTexture(nil, "BACKGROUND"); band:SetAllPoints()
    local col = rcol(r)
    band:SetColorTexture(col[1], col[2], col[3], i % 2 == 0 and 0.05 or 0.10)
    row.name = Text(row, "GameFontNormal", TCF.RARITY[r].name, "LEFT"); row.name:SetPoint("TOPLEFT", 4, -6); row.name:SetWidth(92)
    row.name:SetTextColor(col[1], col[2], col[3])
    row.now = Text(row, "GameFontHighlight", nil, "LEFT"); row.now:SetPoint("TOPLEFT", 98, -6); row.now:SetWidth(64)
    row.base = Text(row, "GameFontHighlightSmall", pct(F.BASE[r]), "LEFT"); row.base:SetPoint("TOPLEFT", 164, -8); row.base:SetWidth(52)
    row.long = Text(row, "GameFontHighlightSmall", string.format("%.1f%%", F.LONGRUN[r]), "LEFT"); row.long:SetPoint("TOPLEFT", 218, -8); row.long:SetWidth(96)
    if r == 5 then row.long:SetText(string.format("%.2f%%\n1 in %d draws", F.LONGRUN[5], F.LONGRUN_LEG_EVERY)) end
    row.holds = Text(row, "GameFontHighlightSmall", holdsText(r), "LEFT"); row.holds:SetPoint("TOPLEFT", 316, -4); row.holds:SetWidth(222)
    if row.holds.SetJustifyV then row.holds:SetJustifyV("TOP") end
    row.r = r
    Tip(row, function(tt)
      local o = TCF:FaireOdds()
      tt:AddLine(TCF.RARITY[r].name, col[1], col[2], col[3])
      tt:AddLine(string.format("Next draw: %s. Base: %s. Over many draws, with Sayge's Promise: %.2f%%.", pct(o.odds[r]), pct(F.BASE[r]), F.LONGRUN[r]), 1, 1, 1, true)
      tt:AddLine(holdsText(r), 0.88, 0.66, 1, true)
    end)
    p.rows[i] = row
  end
  p.line = Text(p, "GameFontHighlightSmall", nil, "LEFT"); p.line:SetPoint("TOPLEFT", 14, -308); p.line:SetWidth(532)
  p.long = Text(p, "GameFontDisableSmall", nil, "LEFT"); p.long:SetPoint("TOPLEFT", 14, -342); p.long:SetWidth(532)
  for _, fs in ipairs({ p.line, p.long }) do if fs.SetJustifyV then fs:SetJustifyV("TOP") end end
  -- (1.9.1) the footnotes are tooltips now, on the title and on the line about the long run: how a Spread
  -- and a Deck Box roll (p.rules holds the words the tooltips show)
  p.rules = { text = "" }
  local function rulesTip(tt)
    tt:AddLine("How the deck rolls", 1, 0.82, 0)
    tt:AddLine("These are the same numbers Sayge's deck rolls, with Sayge's Promise (your pity) counted in.", 1, 1, 1, true)
    tt:AddLine(p.rules.text, 0.88, 0.66, 1, true)
    local long = p.long:GetText()
    if long and long ~= "" then tt:AddLine(long, 0.7, 0.7, 0.7, true) end
  end
  local hotT = CreateFrame("Frame", nil, p); hotT:SetPoint("TOPLEFT", 10, -2); hotT:SetSize(540, 18); hotT:EnableMouse(true)
  Tip(hotT, rulesTip)
  local hotL = CreateFrame("Frame", nil, p); hotL:SetPoint("TOPLEFT", 10, -338); hotL:SetSize(540, 30); hotL:EnableMouse(true)
  Tip(hotL, rulesTip)
  p.rulesHot = hotT

  function p:Update()
    local o = TCF:FaireOdds()
    local box = TCF:FaireOdds("box")
    for _, row in ipairs(self.rows) do
      local ch = o.odds[row.r] or 0
      row.now:SetText(pct(ch))
      local col = ch > F.BASE[row.r] + 1e-9 and { 0.4, 1, 0.4 } or { 1, 1, 1 }
      row.now:SetTextColor(col[1], col[2], col[3])
    end
    self.line:SetText(o.line)
    self.long:SetText(o.longrun)
    self.rules.text = string.format("A Spread of Five is exactly five single draws, with no hidden bonus. A Deck Box is always Epic or better: now Legendary %s, Epic %s. Each card in your Album shows its own chance in its tooltip.",
      pct(box.odds[5]), pct(box.odds[4]))
  end
  return p
end

---------------------------------------------------------------- Album and Professor Paleo
-- (1.9.1) deck levels: a turned-in deck's row has its level badge, Gilded frames once it is raised, a dot under
-- each card whose Spare is ready, "Ready to raise" or what is missing with the Wild Cards' cost, and a glow
-- while its Spares alone can raise it. Raise opens Professor Paleo's raise dialog (UI_FaireLevels.lua). The
-- Collector Level line and "Raise all ready" sit above the Faire prizes.
local ALBUM_CARD, ALBUM_X, ALBUM_STEP = 32, 146, 35   -- the row's cards: 32 wide, from x 146, 35 apart

-- "Missing the Ace", "Missing 6 and 8", "Missing 3 cards"
local function missingText(list)
  local n = #list
  if n == 1 then return "Missing the " .. F.RANKS[list[1].rank].name end
  if n == 2 then return string.format("Missing %s and %s", list[1].numeral, list[2].numeral) end
  return string.format("Missing %d cards", n)
end
TCF.FaireMissingText = missingText

-- the Wild Cards' cost in two short lines (fits the row's right column at any count): "Wild Card\n780 tokens",
-- "Wild Cards\n12,744 tokens"
local function wildText(n, cost, afford)
  local num = (afford and "|cffffffff" or "|cffff6060") .. C(cost) .. " tokens|r"
  return (n == 1 and "|cffe0a8ffWild Card|r\n" or "|cffe0a8ffWild Cards|r\n") .. num
end
TCF.FaireWildShort = wildText

local function deckTip(tt, d)
  local f = TCF:FaireState()
  tt:AddLine("Professor Thaddeus Paleo", 1, 0.82, 0)
  if not f.decks[d.key] then
    tt:AddLine(string.format("Turn in a full %s deck once for a Heroic Cache, %s TapCoins, the title \"%s\" and %s for every cat (%s). Your cards stay in the Album.",
      d.name, C(F.TURNIN_COINS), d.title, d.card, d.look), 1, 1, 1, true)
    tt:AddLine("The deck is then Level 1, and Professor Paleo raises it with Spares.", 0.88, 0.66, 1, true)
  else
    local n = TCF:FaireRaiseNeeds(d.key)
    if n.eternal then
      tt:AddLine(string.format("Your %s deck is Eternal, Level %d, its final edition.", d.name, n.level), 1, 1, 1, true)
    else
      tt:AddLine(string.format("A raise takes one Spare of each of its %d cards and moves the deck up a level. Raising to Level %d pays a Heroic Cache, %s TapCoins and %s Faire Tokens.",
        #d.cards, n.level + 1, C(TCF.FaireLevelCoins(n.level + 1)), C(TCF.FaireLevelTokens(n.level + 1))), 1, 1, 1, true)
      if n.ready then
        tt:AddLine("Ready to raise: a Spare of every card.", 0.4, 1, 0.4, true)
      else
        local names = {}
        for _, c in ipairs(n.missing) do names[#names + 1] = c.name end
        tt:AddLine(string.format("No Spare yet: %s. Lhara's Wild Cards stand in for them: %s Faire Tokens.", table.concat(names, ", "), C(n.cost)), 0.88, 0.66, 1, true)
      end
      tt:AddLine(string.format("Each level pays %d more TapCoins, up to %s, and Paleo pays TapCoins for one raise of each deck a day. Level %d is Eternal, the final edition.",
        F.LEVEL_COINS_STEP, C(F.LEVEL_COINS_CAP), F.LEVEL_MAX), 0.7, 0.7, 0.7, true)
    end
  end
  tt:AddLine(string.format("A full Gilded deck gives the %s's Tarot Halo and the title \"%s%s\". All four decks turned in: \"%s\". None of these add combat power.",
    d.name, F.GILDED_PREFIX, d.title, F.ALL_DECKS_TITLE), 0.7, 0.7, 0.7, true)
  tt:AddLine("The Heroic Cache goes to the cat chosen in \"Deal for\".", 0.7, 0.7, 0.7, true)
end

local function collectorTip(tt)
  local cl = TCF:FaireCollectorLevel()
  tt:AddLine("Collector Level " .. cl, 1, 0.82, 0)
  tt:AddLine("Your four decks' levels added up. Every raise at Professor Paleo's adds one.", 1, 1, 1, true)
  tt:AddLine(string.format("A Darkmoon Deck Box every %d Collector Levels.", F.COLLECTOR_BOX_EVERY), 0.88, 0.66, 1, true)
  local titles = TCF.db and type(TCF.db.titles) == "table" and TCF.db.titles or {}
  for _, t in ipairs(F.COLLECTOR_TITLES) do
    local got = titles[t.title]
    tt:AddLine(string.format("%d: the title \"%s\"%s", t.at, t.title, got and " (yours)" or ""), got and 0.4 or 0.85, got and 1 or 0.85, got and 0.4 or 0.85, true)
  end
  tt:AddLine(string.format("A deck at Level %d is Eternal, its final edition. All four Eternal is Collector Level %d.", F.LEVEL_MAX, F.LEVEL_MAX * #F.DECKS), 0.7, 0.7, 0.7, true)
end
TCF.FaireCollectorTip = collectorTip

local function buildAlbum(v, p)
  local U = TCF.UI
  local Text, Button, Tip = U.Text, U.Button, U.Tip
  p.head = Text(p, "GameFontNormal", nil, "LEFT"); p.head:SetPoint("TOPLEFT", 14, -4); p.head:SetWidth(360)
  p.headLevel = Text(p, "GameFontNormal", nil, "RIGHT"); p.headLevel:SetPoint("TOPRIGHT", -14, -4); p.headLevel:SetWidth(170)
  p.headLevel:SetTextColor(1, 1, 1)
  p.decks = {}
  for di, d in ipairs(F.DECKS) do
    -- (1.9.1) 74 high, 78 apart (was 80 and 84), for the switch over the view
    local row = U.Panel(p, 536, 74, 0.85); row:SetPoint("TOPLEFT", 12, -22 - (di - 1) * 78)
    if row.SetBackdropBorderColor then row:SetBackdropBorderColor(d.color[1], d.color[2], d.color[3], 0.8) end
    local tint = row:CreateTexture(nil, "BACKGROUND", nil, 1); tint:SetColorTexture(d.color[1], d.color[2], d.color[3], 0.06)
    tint:SetPoint("TOPLEFT", 4, -4); tint:SetPoint("BOTTOMRIGHT", -4, 4)
    local em = row:CreateTexture(nil, "ARTWORK"); em:SetSize(30, 30); em:SetPoint("TOPLEFT", 10, -9); em:SetTexture(TCF.Icon(d.emblem))
    row.name = Text(row, "GameFontNormal", d.name, "LEFT"); row.name:SetPoint("TOPLEFT", 46, -9); row.name:SetTextColor(d.color[1], d.color[2], d.color[3])
    -- the level badge and the edition word (a turned-in deck)
    local badge = U.Panel(row, 40, 17, 0.95); badge:SetPoint("TOPLEFT", 44, -26)
    badge.text = Text(badge, "GameFontHighlightSmall", nil, "CENTER"); badge.text:SetPoint("CENTER", 0, 0)
    row.badge = badge
    row.edition = Text(row, "GameFontNormalSmall", nil, "LEFT"); row.edition:SetPoint("LEFT", badge, "RIGHT", 5, 0); row.edition:SetWidth(58)
    row.count = Text(row, "GameFontHighlightSmall", nil, "LEFT"); row.count:SetPoint("TOPLEFT", 46, -27); row.count:SetWidth(98)
    if row.count.SetJustifyV then row.count:SetJustifyV("TOP") end
    row.cards, row.dots = {}, {}
    local h = floor(ALBUM_CARD * 1.5 + 0.5)
    for ci, card in ipairs(d.cards) do
      local mc = MiniCard(row, v, ALBUM_CARD)
      -- (anchored by its centre, so the raise moment's flip turns it on the spot)
      mc.cx, mc.cy = ALBUM_X + (ci - 1) * ALBUM_STEP + ALBUM_CARD / 2, -9 - h / 2
      mc:SetPoint("CENTER", row, "TOPLEFT", mc.cx, mc.cy)
      mc.card = card
      Tip(mc, function(tt, s) cardTip(tt, s) end)
      row.cards[ci] = mc
      local dot = tex(row, "OVERLAY", 1, "punch_hole"); dot:SetSize(8, 8); dot:SetPoint("TOP", mc, "BOTTOM", 0, -3)
      row.dots[ci] = dot
    end
    -- the glow behind the button while the deck's Spares can raise it (moved by the view's OnUpdate)
    row.glow = row:CreateTexture(nil, "BACKGROUND", nil, 3); row.glow:SetTexture(GLOW); row.glow:SetBlendMode("ADD")
    row.glow:SetVertexColor(GOLD[1], GOLD[2], GOLD[3]); row.glow:Hide()
    row.btn = Button(row, "Turn in", 76, 22, function()
      if TCF:FaireCanTurnIn(d.key) then TCF:FaireTurnIn(d.key)
      elseif TCF:FaireDeckLevel(d.key) > 0 then TCF:FaireOpenRaise(d.key) end
    end)
    row.btn:SetPoint("TOPRIGHT", -16, -10)
    row.glow:SetPoint("TOPLEFT", row.btn, "TOPLEFT", -14, 10); row.glow:SetPoint("BOTTOMRIGHT", row.btn, "BOTTOMRIGHT", 14, -10)
    -- (the column right of the cards, 428 to 532, under the button)
    row.status = Text(row, "GameFontDisableSmall", nil, "CENTER"); row.status:SetPoint("TOPRIGHT", row, "TOPRIGHT", -4, -36); row.status:SetWidth(104)
    if row.status.SetJustifyV then row.status:SetJustifyV("TOP") end
    -- the raise moment: a gold word that rises from the badge
    row.float = Text(row, "GameFontNormal", nil, "LEFT"); row.float:SetPoint("LEFT", badge, "RIGHT", 4, 0); row.float:Hide()
    row.flipT = -1
    Tip(row.btn, function(tt) deckTip(tt, d) end)
    local hot = CreateFrame("Frame", nil, row); hot:SetPoint("TOPLEFT", 4, -4); hot:SetSize(144, 66); hot:EnableMouse(true)
    Tip(hot, function(tt) deckTip(tt, d) end)
    row.deck = d
    p.decks[di] = row
  end

  -- (1.9.1) Collector Level: the bar to the next Deck Box or title, and "Raise all ready"
  p.clLabel = Text(p, "GameFontNormal", nil, "LEFT"); p.clLabel:SetPoint("TOPLEFT", 14, -338)
  p.clBar = CreateFrame("StatusBar", nil, p); p.clBar:SetSize(100, 10); p.clBar:SetPoint("TOPLEFT", 150, -340)
  p.clBar:SetStatusBarTexture("Interface\\TargetingFrame\\UI-StatusBar"); p.clBar:SetStatusBarColor(GOLD[1], GOLD[2], GOLD[3])
  local cbg = p.clBar:CreateTexture(nil, "BACKGROUND"); cbg:SetAllPoints(); cbg:SetColorTexture(0, 0, 0, 0.7)
  p.clNext = Text(p, "GameFontHighlightSmall", nil, "LEFT"); p.clNext:SetPoint("LEFT", p.clBar, "RIGHT", 8, 0); p.clNext:SetWidth(176)
  if p.clNext.SetWordWrap then p.clNext:SetWordWrap(false) end
  p.clNone = Text(p, "GameFontDisableSmall", "Turn in a full deck to Professor Paleo, then raise its level with Spares.", "LEFT")
  p.clNone:SetPoint("TOPLEFT", 14, -336); p.clNone:SetWidth(532)
  local clHot = CreateFrame("Frame", nil, p); clHot:SetPoint("TOPLEFT", 10, -332); clHot:SetSize(418, 20); clHot:EnableMouse(true)
  Tip(clHot, collectorTip)
  p.raiseAll = Button(p, "Raise all ready", 108, 20, function() TCF:FaireRaiseAll() end)
  p.raiseAll:SetPoint("TOPRIGHT", -12, -333)
  if p.raiseAll.SetNormalFontObject then p.raiseAll:SetNormalFontObject("GameFontNormalSmall"); p.raiseAll:SetHighlightFontObject("GameFontHighlightSmall")
    if p.raiseAll.SetDisabledFontObject then p.raiseAll:SetDisabledFontObject("GameFontDisableSmall") end end
  Tip(p.raiseAll, function(tt)
    tt:AddLine("Raise all ready", 1, 0.82, 0)
    tt:AddLine("Professor Paleo raises every deck that has a Spare of all 8 cards, again and again while the Spares last, lowest level first. No Wild Cards are used.", 1, 1, 1, true)
    tt:AddLine("Each raise pays a Heroic Cache and Faire Tokens. TapCoins come with one raise of each deck a day.", 0.88, 0.66, 1, true)
  end)

  -- the Faire prizes: the featured Legendaries in the game and the 8 Darkmoon Carnival pieces
  p.prizes = {}
  local list = {}
  for _, pz in ipairs(F.FEATURED) do if not pz.later then list[#list + 1] = pz end end
  for _, pz in ipairs(F.CARNIVAL) do list[#list + 1] = pz end
  local right = 14
  for i, pz in ipairs(list) do
    local b = CreateFrame("Button", nil, p); b:SetSize(28, 28)
    local x = 14 + (i - 1) * 32 + (pz.rarity == 4 and 10 or 0)
    b:SetPoint("TOPLEFT", x, -358)
    right = x + 28
    b.icon = b:CreateTexture(nil, "ARTWORK"); b.icon:SetAllPoints(); b.icon:SetTexture(TCF.Icon(pz.icon)); b.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    b.ring = b:CreateTexture(nil, "BACKGROUND"); b.ring:SetPoint("TOPLEFT", -2, 2); b.ring:SetPoint("BOTTOMRIGHT", 2, -2)
    local col = rcol(pz.rarity); b.ring:SetColorTexture(col[1], col[2], col[3], 0.8)
    b.prize = pz
    Tip(b, function(tt)
      local bn = TCF:FaireBanner()
      local now = bn.legendary.id == pz.id or bn.epics[1].id == pz.id or bn.epics[2].id == pz.id
      local price = TCF:FairePrice("prize", pz.id)
      prizeTip(tt, pz, now and "now" or (price and "past" or "later"))
      if now then tt:AddLine("Featured now.", 1, 0.6, 0.2) end
    end)
    p.prizes[i] = b
  end
  p.prizeText = Text(p, "GameFontHighlightSmall", nil, "LEFT"); p.prizeText:SetPoint("TOPLEFT", right + 10, -359); p.prizeText:SetWidth(540 - right)
  if p.prizeText.SetJustifyV then p.prizeText:SetJustifyV("TOP") end

  -- Professor Paleo's raise dialog (UI_FaireLevels.lua)
  if TCF.UI.FaireRaiseDialog then p.dialog = TCF.UI.FaireRaiseDialog(v, p) end

  function p:Update()
    local f = TCF:FaireState()
    local have, gilded, spares = 0, 0, 0
    for _, c in ipairs(F.CARDS) do
      local n = f.album[c.id] or 0
      if n >= 1 then have = have + 1 end
      if n >= 2 then gilded = gilded + 1 end
      spares = spares + (f.spares[c.id] or 0)
    end
    self.head:SetText(string.format("Album: %d of %d cards, %d Gilded, %s %s", have, #F.CARDS, gilded, C(spares), plural(spares, "Spare", "Spares")))
    local cl = TCF:FaireCollectorLevel()
    self.headLevel:SetText(cl > 0 and ("Collector Level |cffffd100" .. cl .. "|r") or "")
    local anyReady = false
    for _, row in ipairs(self.decks) do
      local d = row.deck
      local lv = TCF:FaireDeckLevel(d.key)
      for _, mc in ipairs(row.cards) do mc:Set(mc.card, f.album[mc.card.id] or 0, f.spares[mc.card.id] or 0, lv >= 2) end
      local n, g = TCF:FaireDeckCount(d.key), TCF:FaireDeckCount(d.key, true)
      local can = TCF:FaireCanTurnIn(d.key)
      row.ready = false
      if lv > 0 then
        local need = TCF:FaireRaiseNeeds(d.key)
        local ed = TCF.FaireEdition(lv)
        row.badge:Show()
        row.badge.text:SetText("Lv " .. lv)
        row.badge:SetWidth(lv >= 100 and 46 or 40)   -- (three digits need a little more room)
        if row.badge.SetBackdropBorderColor then
          local bc = lv >= 2 and GOLD or { 0.55, 0.5, 0.62 }
          row.badge:SetBackdropBorderColor(bc[1], bc[2], bc[3], 1)
        end
        row.edition:SetText(ed and ed.name or "")
        if ed and ed.final then row.edition:SetTextColor(0.75, 0.9, 1) else row.edition:SetTextColor(GOLD[1], GOLD[2], GOLD[3]) end
        row.count:ClearAllPoints(); row.count:SetPoint("TOPLEFT", 46, -47)
        for i, mc in ipairs(row.cards) do
          local dot = row.dots[i]
          local ok = (f.spares[mc.card.id] or 0) >= 1
          dot:SetShown(not need.eternal)
          if ok then dot:SetVertexColor(0.25, 1, 0.3) else dot:SetVertexColor(0.3, 0.28, 0.36) end
        end
        if need.eternal then
          row.count:SetText("|cffbfe6ffThe final edition|r")
          row.btn:SetText("Eternal"); enable(row.btn, false)
          row.status:SetText("|cffbfe6ffEternal deck|r")
        else
          local next = lv + 1 >= F.LEVEL_MAX and "Next: Eternal" or ("Next: Level " .. (lv + 1))
          row.count:SetText(string.format("%s\n%s%d of %d Spares|r", next, need.ready and "|cff40ff40" or "|cffffffff", need.spares, #d.cards))
          row.btn:SetText("Raise"); enable(row.btn, true)
          if need.ready then
            row.status:SetText("|cff40ff40Ready to raise|r")
          else
            row.status:SetText(missingText(need.missing) .. "\n" .. wildText(#need.missing, need.cost, need.afford))
          end
          row.ready = need.ready
        end
      else
        row.badge:Hide(); row.edition:SetText("")
        for _, dot in ipairs(row.dots) do dot:Hide() end
        row.count:ClearAllPoints(); row.count:SetPoint("TOPLEFT", 46, -27)
        row.count:SetText(string.format("%d of %d cards\n|cffffcc40Gilded %d of %d|r", n, #d.cards, g, #d.cards))
        row.btn:SetText("Turn in"); enable(row.btn, can)
        row.status:SetText(can and "|cff40ff40Paleo is waiting|r" or string.format("%d to go", #d.cards - n))
        row.ready = can
      end
      row.glow:SetShown(row.ready)
      if not row.ready and row.SetBackdropBorderColor then row:SetBackdropBorderColor(d.color[1], d.color[2], d.color[3], 0.8) end
      if row.ready and lv > 0 then anyReady = true end
    end
    -- the raise moment for decks just raised (a raise made while the Album was closed plays when it opens)
    if TCF.faireRaiseFx then
      for _, row in ipairs(self.decks) do
        if TCF.faireRaiseFx[row.deck.key] then
          row.flipT = 0
          row.float:SetText("Level " .. TCF:FaireDeckLevel(row.deck.key)); row.float:Show()
        end
      end
      TCF.faireRaiseFx = nil
    end
    -- Collector Level
    local turned = cl > 0
    self.clNone:SetShown(not turned)
    self.clLabel:SetShown(turned); self.clBar:SetShown(turned); self.clNext:SetShown(turned); self.raiseAll:SetShown(turned)
    if turned then
      self.clLabel:SetText("Collector Level " .. cl)
      -- (the titles are all at a Deck Box's level, so the next Deck Box is the next thing to come)
      local box, tAt = TCF:FaireCollectorNext(cl)
      if box then
        self.clBar:SetMinMaxValues(box - F.COLLECTOR_BOX_EVERY, box); self.clBar:SetValue(cl)
        self.clNext:SetText(string.format(tAt == box and "a Deck Box and a title at %d" or "a Deck Box at %d", box))
      else
        self.clBar:SetMinMaxValues(0, 1); self.clBar:SetValue(1)
        self.clNext:SetText("|cffbfe6ffEvery deck Eternal|r")
      end
      enable(self.raiseAll, anyReady)
    end
    local owned, carn = 0, 0
    for _, b in ipairs(self.prizes) do
      local got = f.prizes[b.prize.id] and true or false
      b.icon:SetDesaturated(not got); b.icon:SetAlpha(got and 1 or 0.45)
      if got then owned = owned + 1; if b.prize.rarity == 4 then carn = carn + 1 end end
    end
    self.prizeText:SetText(string.format("|cffffd100Faire prizes|r %d of %d\nCarnival set %d of %d", owned, #self.prizes, carn, #F.CARNIVAL))
    if self.dialog and self.dialog:IsShown() then self.dialog:Update() end
  end

  -- the raise moment ends at once (leaving the Album mid-flip): the cards back in place
  function p:EndMoment()
    for _, row in ipairs(self.decks) do
      if row.flipT >= 0 then
        row.flipT = -1
        row.float:Hide(); row.edition:SetAlpha(1)
        for _, mc in ipairs(row.cards) do mc:SetWidth(ALBUM_CARD); mc.icon:SetShown(true); mc.num:SetShown(mc.copies > 0) end
      end
    end
  end

  -- what moves on the Album (the view's OnUpdate, only while it shows): a ready row's glow and border, and
  -- the raise moment, the row's cards flipping one after another to their new frames and "Level N" rising
  local FLIP, LAG, FLOAT = 0.32, 0.06, 1.3
  function p:Animate(t, e)
    for _, row in ipairs(self.decks) do
      if row.ready then
        local a = 0.5 + 0.5 * sin(t * 3.2)
        row.glow:SetAlpha(0.35 + 0.45 * a)
        if row.SetBackdropBorderColor then
          local c = row.deck.color
          row:SetBackdropBorderColor(c[1] + (GOLD[1] - c[1]) * a, c[2] + (GOLD[2] - c[2]) * a, c[3] + (GOLD[3] - c[3]) * a, 1)
        end
      end
      if row.flipT >= 0 then
        local ft = row.flipT + e
        row.flipT = ft
        local done = true
        for i, mc in ipairs(row.cards) do
          local q = (ft - (i - 1) * LAG) / FLIP
          local w = ALBUM_CARD
          if q > 0 and q < 1 then w = ALBUM_CARD * math.abs(math.cos(q * pi)); done = false
          elseif q <= 0 then done = false end
          if w < 1 then w = 1 end
          mc:SetWidth(w)
          local thin = w < ALBUM_CARD * 0.45
          mc.icon:SetShown(not thin); mc.num:SetShown(not thin and mc.copies > 0)
        end
        local fq = ft / FLOAT
        row.float:ClearAllPoints(); row.float:SetPoint("LEFT", row.badge, "RIGHT", 4, 6 * fq)
        row.float:SetAlpha(fq < 0.6 and 1 or max(0, 1 - (fq - 0.6) / 0.4))
        row.edition:SetAlpha(fq < 1 and 0 or 1)
        if done and fq >= 1 then
          row.flipT = -1
          row.float:Hide(); row.edition:SetAlpha(1)
          for _, mc in ipairs(row.cards) do mc:SetWidth(ALBUM_CARD); mc.icon:SetShown(true); mc.num:SetShown(mc.copies > 0) end
        end
      end
    end
  end
  return p
end

---------------------------------------------------------------- Lhara's Curios
local function buildCurios(v, p)
  local U = TCF.UI
  local Text, Button, Tip = U.Text, U.Button, U.Tip
  -- (1.9.1) everything a little higher, for the switch over the view
  p.head = Text(p, "GameFontNormal", nil, "LEFT"); p.head:SetPoint("TOPLEFT", 14, -4); p.head:SetWidth(530)
  p.note = Text(p, "GameFontDisableSmall", "Every draw gives a Faire Token, and Lhara pays more for Spares. Lhara never sells tickets.", "LEFT")
  p.note:SetPoint("TOPLEFT", 14, -21); p.note:SetWidth(530)

  -- Spares
  local sp = U.Panel(p, 536, 44, 0.85); sp:SetPoint("TOPLEFT", 12, -36)
  p.spText = Text(sp, "GameFontHighlightSmall", nil, "LEFT"); p.spText:SetPoint("LEFT", 12, 0); p.spText:SetWidth(266)
  p.sellAll = Button(sp, "Trade all", 90, 22, function()
    local t, n = TCF:FaireSpareValue(0)
    if n < 1 then return end
    confirm(string.format("Trade all %d %s to Lhara for %d Faire Tokens?", n, plural(n, "Spare", "Spares"), t), function() TCF:FaireSellSpares(nil, nil, 0) end)
  end)
  -- (1.9.1) "keep what raises use": one Spare of each card whose deck Professor Paleo can still raise, and every
  -- full set a deck has (FaireLevels.lua, TCF.FaireRaiseKeep)
  p.sellKeep = Button(sp, "Keep what raises use", 150, 22, function()
    local t, n = TCF:FaireSpareValue("raise")
    if n < 1 then return end
    confirm(string.format("Trade %d %s to Lhara for %s Faire Tokens, keeping what Professor Paleo's raises use?", n, plural(n, "Spare", "Spares"), C(t)),
      function() TCF:FaireSellSpares(nil, nil, "raise") end)
  end)
  p.sellAll:SetPoint("RIGHT", -10, 0); p.sellKeep:SetPoint("RIGHT", p.sellAll, "LEFT", -6, 0)
  local spareRates = string.format("Lhara pays %d Faire Tokens for an Uncommon Spare, %d for a Rare, %d for an Eight and %d for an Ace.",
    F.SPARE_TOKENS[2], F.SPARE_TOKENS[3], F.SPARE_TOKENS[4], F.SPARE_TOKENS[5])
  Tip(p.sellAll, function(tt)
    tt:AddLine("Trade all Spares", 1, 0.82, 0); tt:AddLine(spareRates, 1, 1, 1, true)
    tt:AddLine("Your Album and Gilded copies are never traded, only Spares.", 0.7, 0.7, 0.7, true)
  end)
  Tip(p.sellKeep, function(tt)
    tt:AddLine("Trade Spares, keep what raises use", 1, 0.82, 0); tt:AddLine(spareRates, 1, 1, 1, true)
    tt:AddLine("Keeps one Spare of every card for Professor Paleo's next raise of its deck, and every full set a deck has, so no raise that is ready is traded away. An Eternal deck's Spares are all traded.", 0.88, 0.66, 1, true)
  end)

  -- cards you're missing, or (1.9.1) Wild Cards for Professor Paleo's raises: while both have something, two
  -- small tabs pick which one shows; with every card found, Wild Cards
  local mt = Text(p, "GameFontNormalSmall", "Cards you're missing", "LEFT"); mt:SetPoint("TOPLEFT", 14, -88)
  p.missTitle = mt
  p.section = nil
  local function sectionTab(label, key, x)
    local b = Button(p, label, 92, 18, function() p.section = key; p:Update(); TCF:PlaySound("click") end)
    if b.SetNormalFontObject then b:SetNormalFontObject("GameFontNormalSmall"); b:SetHighlightFontObject("GameFontHighlightSmall") end
    b:SetPoint("TOPLEFT", x, -85)
    b.key = key
    return b
  end
  p.secMissing = sectionTab("Missing cards", "missing", 14)
  p.secWild = sectionTab("Wild Cards", "wild", 110)
  if TCF.UI.FaireWildRows then p.wild = TCF.UI.FaireWildRows(v, p, -106) end
  p.page = 1
  p.pageText = Text(p, "GameFontDisableSmall", nil, "RIGHT"); p.pageText:SetPoint("TOPRIGHT", -70, -89)
  p.prev = Button(p, "<", 24, 18, function() p.page = max(1, p.page - 1); p:Update() end); p.prev:SetPoint("TOPRIGHT", -40, -86)
  p.nextB = Button(p, ">", 24, 18, function() p.page = p.page + 1; p:Update() end); p.nextB:SetPoint("TOPRIGHT", -12, -86)
  p.missing = {}
  for i = 1, MISSING_PER_PAGE do
    local col, row = (i - 1) % 8, floor((i - 1) / 8)
    local mc = MiniCard(p, v, 34)
    mc:SetPoint("TOPLEFT", 26 + col * 66, -106 - row * 72)
    mc.price = Text(p, "GameFontHighlightSmall", nil, "CENTER"); mc.price:SetPoint("TOP", mc, "BOTTOM", 0, -2); mc.price:SetWidth(64)
    mc:SetScript("OnClick", function(s)
      local c = s.card
      local price = c and TCF:FairePrice("card", c.id)
      if not price then return end
      if TCF:FaireTokens() < price then
        TCF:Print(string.format("%s costs %d Faire Tokens. You have %s.", c.name, price, C(TCF:FaireTokens())), true)
        return
      end
      confirm(string.format("Buy the %s for %d Faire Tokens?", c.name, price), function()
        if TCF:FairePrice("card", c.id) == price then TCF:FaireBuy("card", c.id) end
      end)
    end)
    Tip(mc, function(tt, s) cardTip(tt, s, "Click to buy it from Lhara.") end)
    p.missing[i] = mc
  end
  p.noneMissing = Text(p, "GameFontDisableSmall", "You have every card. Turn in a full deck at Professor Paleo's in the Album, then Lhara's Wild Cards help raise it.", "LEFT")
  p.noneMissing:SetPoint("TOPLEFT", 26, -112); p.noneMissing:SetWidth(510)

  -- featured prizes you missed
  local pt = Text(p, "GameFontNormalSmall", "Featured prizes you missed", "LEFT"); pt:SetPoint("TOPLEFT", 14, -248)
  p.pastPage = 1
  p.pastPageText = Text(p, "GameFontDisableSmall", nil, "RIGHT"); p.pastPageText:SetPoint("TOPRIGHT", -70, -249)
  p.pastPrev = Button(p, "<", 24, 18, function() p.pastPage = max(1, p.pastPage - 1); p:Update() end); p.pastPrev:SetPoint("TOPRIGHT", -40, -246)
  p.pastNext = Button(p, ">", 24, 18, function() p.pastPage = p.pastPage + 1; p:Update() end); p.pastNext:SetPoint("TOPRIGHT", -12, -246)
  p.past, p.pastList = {}, {}
  for i = 1, PAST_PER_PAGE do
    local b = CreateFrame("Button", nil, p); b:SetSize(30, 30); b:SetPoint("TOPLEFT", 20 + (i - 1) * 44, -266)
    b.icon = b:CreateTexture(nil, "ARTWORK"); b.icon:SetAllPoints(); b.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    b.ring = b:CreateTexture(nil, "BACKGROUND"); b.ring:SetPoint("TOPLEFT", -2, 2); b.ring:SetPoint("BOTTOMRIGHT", 2, -2)
    b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    b.price = Text(p, "GameFontHighlightSmall", nil, "CENTER"); b.price:SetPoint("TOP", b, "BOTTOM", 0, -2); b.price:SetWidth(44)
    b:SetScript("OnClick", function(s)
      local pz = s.prize
      local price = pz and TCF:FairePrice("prize", pz.id)
      if not price then return end
      if TCF:FaireTokens() < price then
        TCF:Print(string.format("%s costs %d Faire Tokens. You have %s.", pz.name, price, C(TCF:FaireTokens())), true)
        return
      end
      confirm(string.format("Buy %s for %d Faire Tokens?", pz.name, price), function()
        if TCF:FairePrice("prize", pz.id) == price then TCF:FaireBuy("prize", pz.id) end
      end)
    end)
    Tip(b, function(tt, s) if s.prize then prizeTip(tt, s.prize, "past"); tt:AddLine("Click to buy it from Lhara.", 0, 1, 0) end end)
    p.past[i] = b
  end
  p.nonePast = Text(p, "GameFontDisableSmall", "Nothing here yet. A featured prize you miss comes here once its fortnight has passed, so nothing is gone for good.", "LEFT")
  p.nonePast:SetPoint("TOPLEFT", 20, -270); p.nonePast:SetWidth(520)

  -- card backs
  local bt = Text(p, "GameFontNormalSmall", "Card backs", "LEFT"); bt:SetPoint("TOPLEFT", 14, -316)
  p.backs = {}
  for i, bk in ipairs(F.BACKS) do
    local b = CreateFrame("Button", nil, p); b:SetSize(28, 42); b:SetPoint("TOPLEFT", 22 + (i - 1) * 106, -334)
    b.sel = b:CreateTexture(nil, "BACKGROUND"); b.sel:SetTexture(ART .. "card_glow"); b.sel:SetTexCoord(0, 1, 0, V); b.sel:SetBlendMode("ADD")
    b.sel:SetSize(48, 60); b.sel:SetPoint("CENTER"); b.sel:SetVertexColor(GOLD[1], GOLD[2], GOLD[3])
    b.pat = tex(b, "ARTWORK", 0, "card_back"); b.pat:SetAllPoints(); b.pat:SetTexCoord(0, 1, 0, V)
    b.pat:SetVertexColor(bk.color[1], bk.color[2], bk.color[3])
    b.trim = tex(b, "ARTWORK", 1, "card_trim"); b.trim:SetAllPoints(); b.trim:SetTexCoord(0, 1, 0, V)
    b.label = Text(p, "GameFontHighlightSmall", nil, "LEFT"); b.label:SetPoint("LEFT", b, "RIGHT", 6, 4); b.label:SetWidth(70)
    if b.label.SetJustifyV then b.label:SetJustifyV("TOP") end
    b.back = bk
    b:SetScript("OnClick", function()
      local f = TCF:FaireState()
      if f.backs[bk.key] then
        if TCF:SetFaireBack(bk.key) then TCF:PlaySound("click"); TCF:MarkDirty(); p:Update() end
        return
      end
      local price = TCF:FairePrice("back", bk.key)
      if not price then return end
      if f.tokens < price then
        TCF:Print(string.format("The %s card back costs %d Faire Tokens. You have %s.", bk.name, price, C(f.tokens)), true)
        return
      end
      confirm(string.format("Buy the %s card back for %d Faire Tokens?", bk.name, price), function() TCF:FaireBuy("back", bk.key) end)
    end)
    Tip(b, function(tt)
      local f = TCF:FaireState()
      tt:AddLine(bk.name .. " card back", 1, 0.82, 0)
      tt:AddLine("The back of every card Sayge deals you. Only the look changes.", 1, 1, 1, true)
      if f.back == bk.key then tt:AddLine("In use.", 0.4, 1, 0.4)
      elseif f.backs[bk.key] then tt:AddLine("Click to use it.", 0, 1, 0)
      else tt:AddLine(string.format("Lhara sells it for %d Faire Tokens. Click to buy it.", F.BACK_PRICE), 0.88, 0.66, 1, true) end
    end)
    p.backs[i] = b
  end

  function p:Update()
    local f = TCF:FaireState()
    self.head:SetText(string.format("Lhara's Curios   %s |cffffffff%s|r Faire Tokens", icon(TOKEN), C(f.tokens)))
    local t1, n1 = TCF:FaireSpareValue(0)
    local t2, n2 = TCF:FaireSpareValue("raise")
    self.spText:SetText(n1 > 0 and string.format("Spares: %s, worth %s Faire Tokens.\nTrade the rest, keeping what raises use: %s.", C(n1), C(t1), C(t2))
      or "No Spares yet. Your third copy of a card and on are Spares.")
    enable(self.sellAll, n1 > 0); enable(self.sellKeep, n2 > 0)
    -- missing cards, paged, or Wild Cards
    local miss = {}
    for _, c in ipairs(F.CARDS) do if (f.album[c.id] or 0) == 0 then miss[#miss + 1] = c end end
    local turned = TCF:FaireCollectorLevel() > 0
    local both = #miss > 0 and turned and self.wild ~= nil
    if not both then self.section = (#miss == 0 and turned and self.wild) and "wild" or "missing"
    elseif self.section ~= "wild" and self.section ~= "missing" then self.section = "missing" end
    local wildOn = self.section == "wild"
    self.secMissing:SetShown(both); self.secWild:SetShown(both)
    if both then
      if wildOn then self.secWild:LockHighlight(); self.secMissing:UnlockHighlight() else self.secMissing:LockHighlight(); self.secWild:UnlockHighlight() end
    end
    self.missTitle:SetShown(not both)
    self.missTitle:SetText(wildOn and "Wild Cards for Professor Paleo's raises" or "Cards you're missing")
    if self.wild then self.wild:SetShown(wildOn); if wildOn then self.wild:Update() end end
    local pages = max(1, math.ceil(#miss / MISSING_PER_PAGE))
    self.page = min(max(1, self.page), pages)
    for i, mc in ipairs(self.missing) do
      local c = (not wildOn) and miss[(self.page - 1) * MISSING_PER_PAGE + i]
      if c then
        mc:Set(c, 0, 0)
        local price = F.CARD_PRICE[c.rarity]
        mc.price:SetText((f.tokens >= price and "|cffffffff" or "|cffff6060") .. price .. "|r")
        mc.price:Show()
      else
        mc:Hide(); mc.card = nil; mc.price:Hide()
      end
    end
    self.noneMissing:SetShown(#miss == 0 and not wildOn)
    self.pageText:SetText((#miss > 0 and not wildOn) and string.format("%d missing, page %d of %d", #miss, self.page, pages) or "")
    self.prev:SetShown(pages > 1 and not wildOn); self.nextB:SetShown(pages > 1 and not wildOn)
    enable(self.prev, self.page > 1); enable(self.nextB, self.page < pages)
    -- past featured prizes you don't have
    -- (the list is built once per update and priced by rarity, the same prices FairePrice asks)
    local legs, epics = TCF:FairePastPrizes()
    local list = self.pastList
    for i = #list, 1, -1 do list[i] = nil end
    for _, pz in ipairs(legs) do if not f.prizes[pz.id] then list[#list + 1] = pz end end
    for _, pz in ipairs(epics) do if not f.prizes[pz.id] then list[#list + 1] = pz end end
    local pastPages = max(1, math.ceil(#list / PAST_PER_PAGE))
    self.pastPage = min(max(1, self.pastPage), pastPages)
    for i, b in ipairs(self.past) do
      local pz = list[(self.pastPage - 1) * PAST_PER_PAGE + i]
      b.prize = pz
      if pz then
        b:Show(); b.price:Show()
        b.icon:SetTexture(TCF.Icon(pz.icon))
        local col = rcol(pz.rarity); b.ring:SetColorTexture(col[1], col[2], col[3], 0.8)
        local price = pz.rarity == 5 and F.PAST_LEGENDARY_PRICE or F.PAST_EPIC_PRICE
        b.price:SetText((f.tokens >= price and "|cffffffff" or "|cffff6060") .. price .. "|r")
      else
        b:Hide(); b.price:Hide()
      end
    end
    self.nonePast:SetShown(#list == 0)
    self.pastPageText:SetText(pastPages > 1 and string.format("%d missed, page %d of %d", #list, self.pastPage, pastPages) or "")
    self.pastPrev:SetShown(pastPages > 1); self.pastNext:SetShown(pastPages > 1)
    enable(self.pastPrev, self.pastPage > 1); enable(self.pastNext, self.pastPage < pastPages)
    for _, b in ipairs(self.backs) do
      local owned, used = f.backs[b.back.key] and true or false, f.back == b.back.key
      b.sel:SetShown(used)
      b.label:SetText(b.back.name .. "\n" .. (used and "|cff40ff40in use|r" or owned and "|cffbbbbbbowned|r" or
        ((f.tokens >= F.BACK_PRICE and "|cffffffff" or "|cffff6060") .. F.BACK_PRICE .. " tokens|r")))
      b.pat:SetDesaturated(not owned)
    end
  end
  return p
end

---------------------------------------------------------------- History
local function buildHistory(v, p)
  local U = TCF.UI
  local Text, Button = U.Text, U.Button
  p.head = Text(p, "GameFontNormalSmall", nil, "LEFT"); p.head:SetPoint("TOPLEFT", 14, -5); p.head:SetWidth(530)
  p.rows = {}
  for i = 1, HISTORY_ROWS do
    local r = CreateFrame("Frame", nil, p); r:SetSize(536, HISTORY_STEP - 1); r:SetPoint("TOPLEFT", 12, -24 - (i - 1) * HISTORY_STEP)
    r.band = r:CreateTexture(nil, "BACKGROUND"); r.band:SetAllPoints()
    r.icon = r:CreateTexture(nil, "ARTWORK"); r.icon:SetSize(20, 20); r.icon:SetPoint("LEFT", 4, 0); r.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    r.text = Text(r, "GameFontHighlightSmall", nil, "LEFT"); r.text:SetPoint("LEFT", 30, 0); r.text:SetWidth(360)
    if r.text.SetWordWrap then r.text:SetWordWrap(false) end
    r.info = Text(r, "GameFontDisableSmall", nil, "RIGHT"); r.info:SetPoint("RIGHT", -6, 0); r.info:SetWidth(140)
    p.rows[i] = r
  end
  p.empty = Text(p, "GameFontDisableSmall", "Nothing drawn yet. Your last 100 cards show here, newest first.", "LEFT")
  p.empty:SetPoint("TOPLEFT", 16, -34)
  p.page = 1
  p.pageText = Text(p, "GameFontHighlightSmall", nil, "CENTER"); p.pageText:SetPoint("BOTTOM", 0, 10)
  p.prev = Button(p, "<", 28, 20, function() p.page = max(1, p.page - 1); p:Update() end); p.prev:SetPoint("RIGHT", p.pageText, "LEFT", -10, 0)
  p.nextB = Button(p, ">", 28, 20, function() p.page = p.page + 1; p:Update() end); p.nextB:SetPoint("LEFT", p.pageText, "RIGHT", 10, 0)
  p:EnableMouseWheel(true)
  p:SetScript("OnMouseWheel", function(_, d) p.page = max(1, p.page - d); p:Update() end)

  function p:Update()
    local f = TCF:FaireState()
    local st = f.stats
    self.head:SetText(string.format("%s draws, %d %s (%d featured). Tickets earned %s, spent %s.",
      C(st.draws), st.legendaries, plural(st.legendaries, "Legendary", "Legendaries"), st.featured, C(st.earned), C(st.spent)))
    local h = f.history
    local pages = max(1, math.ceil(#h / HISTORY_ROWS))
    self.page = min(max(1, self.page), pages)
    for i, r in ipairs(self.rows) do
      local res = h[#h - ((self.page - 1) * HISTORY_ROWS + i) + 1]
      if res then
        r:Show()
        local col = rcol(tonumber(res.r) or 1)
        r.band:SetColorTexture(col[1], col[2], col[3], i % 2 == 0 and 0.05 or 0.10)
        local ok, it = pcall(TCF.FaireResultText, TCF, res)
        r.text:SetText(ok and it or "?")
        local ic = "INV_Misc_QuestionMark"
        if res.k == "card" and F.CARD_BY_ID[res.id] then ic = F.CARD_BY_ID[res.id].icon
        elseif res.k == "prize" and F.PRIZE_BY_ID[res.id] then ic = F.PRIZE_BY_ID[res.id].icon
        elseif res.k == "gear" and TCF.GEAR and TCF.GEAR[res.id] then ic = TCF.GEAR[res.id].icon
        elseif res.k == "fortune" and F.FORTUNE_BY_KEY[res.id] then ic = F.FORTUNE_BY_KEY[res.id].icon
        elseif res.k == "chest" then ic = (TCF.CHEST_BY_KEY[F.PRIZE_CHEST] or {}).icon or ic
        elseif res.k == "coins" then ic = "INV_Misc_Coin_01"
        elseif res.k == "gold" then ic = "INV_Misc_Coin_02"
        elseif res.k == "tickets" then ic = TICKET end
        r.icon:SetTexture(TCF.Icon(ic))
        local cl = res.cls and TCF.CLASS_BY_KEY[res.cls]
        local who = cl and string.format("|cff%02x%02x%02x%s|r", floor(cl.color[1] * 255), floor(cl.color[2] * 255), floor(cl.color[3] * 255), cl.name) or ""
        local src = SOURCE[res.src]
        r.info:SetText((src and (src .. ", ") or "") .. who .. (who ~= "" and ", " or "") .. ago(res.t))
      else
        r:Hide()
      end
    end
    self.empty:SetShown(#h == 0)
    self.pageText:SetText(string.format("Page %d of %d", self.page, pages))
    enable(self.prev, self.page > 1); enable(self.nextB, self.page < pages)
  end
  return p
end

-- the Gilded foil on a list of small cards (no garbage: numbers and existing textures only)
local function shimmer(minis, t)
  for i = 1, #minis do
    local c = minis[i]
    if c.gilded and c:IsShown() then
      local k = ((t + c.phase) % SHINE) / 0.7
      if k < 1 then
        c.shine:Show()
        local u = 0.67 * k
        c.shine:SetTexCoord(u, u + 0.33, 0, 1)
      else
        c.shine:Hide()
      end
    end
  end
end

---------------------------------------------------------------- the view
-- (1.9.1) the Ticket Booth is UI_FaireBounties.lua's (it shares the Purse, coffer and punch card art there)
local function buildBooth(v, p, win)
  if TCF.UI.TicketBooth then TCF.UI.TicketBooth(p, win) end
  return p
end
local BUILD = { booth = buildBooth, table = buildTable, odds = buildOdds, album = buildAlbum, curios = buildCurios, history = buildHistory }

-- the Faire side: on the Quests page under the switch (qp: the Quests page)
function TCF.UI.FaireView(qp, win)
  local v = CreateFrame("Frame", nil, qp)
  v:SetPoint("TOPLEFT", 0, -SWITCH_H); v:SetPoint("BOTTOMRIGHT", 0, 0)
  level(v, qp, 40)
  v:EnableMouse(true)
  v.minis, v.pages, v.t = {}, {}, 0
  buildTop(v, win)
  for _, key in ipairs(VIEWS) do
    local p = CreateFrame("Frame", nil, v)
    p:SetPoint("TOPLEFT", 0, -TOP); p:SetPoint("BOTTOMRIGHT", 0, 0)
    BUILD[key](v, p, win)
    p:Hide()
    v.pages[key] = p
  end
  v.view = savedView()

  function v:SetView(key)
    if not self.pages[key] then key = DEFAULT_VIEW end
    -- (1.9.1) leaving the Album ends a raise moment, so it never waits half flipped
    if key ~= "album" and self.pages.album and self.pages.album.EndMoment then self.pages.album:EndMoment() end
    self.view = key
    if TCF.db and TCF.db.ui then TCF.db.ui.faireView = key ~= DEFAULT_VIEW and key or nil end
    for k, p in pairs(self.pages) do p:SetShown(k == key) end
    self:Update()
  end

  function v:Update()
    if not self:IsShown() then return end
    self:UpdateTop()
    local p = self.pages[self.view]
    if p and p.Update then p:Update() end
    if win.faireButton then win.faireButton:Update() end
  end

  -- what moves: the featured Legendary's glow and the Gilded cards' foil (only while the view is shown)
  v:SetScript("OnUpdate", function(self, e)
    local t = self.t + e
    self.t = t
    local tp = self.pages.table
    if self.view == "table" and tp.banner then tp.banner.legGlow:SetAlpha(0.45 + 0.3 * sin(t * 2.4)) end
    if self.view == "album" then self.pages.album:Animate(t, e) end
    shimmer(self.minis, t)
  end)
  v:Hide()
  return v
end

---------------------------------------------------------------- the header button and the switch
-- The ticket in the window's header: your Prize Tickets, a glow once 50 are ready (a Spread of Five) or
-- when a new banner arrives that the Table hasn't shown. No sounds and no popups.
local function needsGlow()
  local f = TCF:FaireState()
  return f.tickets >= F.SPREAD * F.TICKETS_PER_DRAW or TCF:FaireBannerNew()
end
TCF.FaireHeaderGlow = needsGlow

-- (1.9.1) what waits at the Faire, for the switch's glow: a Deck Box, a Ripe or Golden coffer, Sayge's
-- free Reading, 50 tickets or more (a Spread of Five), a banner the Table hasn't shown, or a deck Professor
-- Paleo can take or raise (its Spares alone, no Wild Cards).
-- Returns true while anything does, and the list of what, in words (quick: only the true or false, with no
-- words made, for the switch's refresh).
local waitingList = {}
function TCF:FaireWaiting(quick)
  local f = self:FaireState()
  if quick then
    local c, g = self:FaireCoffer()
    if f.deckBoxes > 0 or (c and g >= 2) or self:FaireReadingReady()
      or f.tickets >= F.SPREAD * F.TICKETS_PER_DRAW or self:FaireBannerNew() then return true end
    for _, d in ipairs(F.DECKS) do
      if self:FaireCanTurnIn(d.key) or self:FaireRaiseReady(d.key) then return true end
    end
    return false
  end
  local list = waitingList
  for i = #list, 1, -1 do list[i] = nil end
  if f.deckBoxes > 0 then
    list[#list + 1] = string.format("%d Darkmoon Deck %s to open at the Ticket Booth", f.deckBoxes, plural(f.deckBoxes, "Box", "Boxes"))
  end
  local c, g = self:FaireCoffer()
  if c and g >= 2 then list[#list + 1] = string.format("Yebb's coffer is %s, ready to open at the Ticket Booth", F.COFFER_GRADES[g].name) end
  if self:FaireReadingReady() then list[#list + 1] = "Sayge's free Reading for today" end
  if f.tickets >= F.SPREAD * F.TICKETS_PER_DRAW then
    list[#list + 1] = string.format("%s, enough for a Spread of Five", tickets(f.tickets))
  end
  if self:FaireBannerNew() then list[#list + 1] = string.format("A new banner: %s", self:FaireBanner().legendary.name) end
  for _, d in ipairs(F.DECKS) do
    if self:FaireCanTurnIn(d.key) then
      list[#list + 1] = string.format("Professor Paleo can take your %s deck in the Album", d.name)
    elseif self:FaireRaiseReady(d.key) then
      local lv = self:FaireDeckLevel(d.key) + 1
      list[#list + 1] = string.format("Professor Paleo can raise your %s deck to %s in the Album", d.name, lv >= F.LEVEL_MAX and "Eternal" or ("Level " .. lv))
    end
  end
  return #list > 0, list
end

local function glowButton(b)
  b.glow = b:CreateTexture(nil, "BACKGROUND", nil, 2); b.glow:SetTexture(GLOW); b.glow:SetBlendMode("ADD")
  b.glow:SetPoint("CENTER"); b.glow:SetVertexColor(GOLD[1], GOLD[2], GOLD[3]); b.glow:Hide()
  b.gt = 0
  b:SetScript("OnUpdate", function(s, e)
    if not s.glowing then return end
    s.gt = s.gt + e
    s.glow:SetAlpha(0.35 + 0.35 * sin(s.gt * 3.2))
  end)
end

local function questsTab(win)
  for i, n in ipairs(win.tabNames or {}) do if n == "Quests" then return i end end
end

-- the Faire side is what the player sees now (the window open on the Quests tab, nothing over the page)
local function faireShowing(win)
  if not (win and win.faireOn and win:IsShown() and win.faireView and win.faireView:IsShown()) then return false end
  if win.tab ~= questsTab(win) or win.menuOpen then return false end
  return not (win.compactChar and win.IsCompact and win:IsCompact())
end

local function headerTip(tt, switch)
  local f = TCF:FaireState()
  local draws = floor(f.tickets / F.TICKETS_PER_DRAW)
  tt:AddLine("Darkmoon Faire", 1, 0.82, 0)
  tt:AddLine(string.format("%s: %d %s from Sayge's Darkmoon Deck.", tickets(f.tickets), draws, plural(draws, "draw", "draws")), 1, 1, 1, true)
  TCF:FaireJarTip(tt)
  if TCF:FaireBannerNew() then
    local bn = TCF:FaireBanner()
    tt:AddLine(string.format("New banner: %s is the featured Legendary.", bn.legendary.name), 1, 0.6, 0.2, true)
  end
  if TCF:FaireReadingReady() then tt:AddLine("Sayge's free Reading is ready today.", 0.4, 1, 0.4) end
  if f.deckBoxes > 0 then tt:AddLine(string.format("Deck Boxes waiting: %d.", f.deckBoxes), 0.4, 1, 0.4) end
  if switch then
    if not (TCF.window and TCF.window.faireOn) then tt:AddLine("Click to open the Faire side of the Quests tab.", 0, 1, 0, true) end
  elseif faireShowing(TCF.window) then
    tt:AddLine("Click to go back to your quests.", 0, 1, 0, true)
  else
    tt:AddLine("Click to open the Faire: the Ticket Booth, Sayge's deck, the odds, your Album and Lhara's Curios.", 0, 1, 0, true)
  end
end

function TCF.UI.FaireHeaderButton(win)
  local b = CreateFrame("Button", nil, win)
  b:SetSize(30, 30)
  glowButton(b); b.glow:SetSize(64, 64)
  b.icon = b:CreateTexture(nil, "ARTWORK"); b.icon:SetAllPoints(); b.icon:SetTexture(TCF.Icon(TICKET))
  b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
  b.count = TCF.UI.Text(b, "NumberFontNormal", nil, "RIGHT"); b.count:SetPoint("BOTTOMRIGHT", 2, -2)
  -- (1.9.1) the Faire side, and a second click back to the quests
  b:SetScript("OnClick", function()
    if faireShowing(TCF.window) then TCF:HideFaire() else TCF:ShowFaire() end
    TCF:PlaySound("click")
  end)
  TCF.UI.Tip(b, function(tt) headerTip(tt) end)
  function b:Update()
    local f = TCF:FaireState()
    local n = f.tickets
    self.count:SetText(n > 0 and (n < 10000 and C(n) or TCF.FormatBig(n)) or "")
    self.icon:SetDesaturated(n < F.TICKETS_PER_DRAW and not TCF:FaireReadingReady())
    local g = needsGlow()
    self.glowing = g
    self.glow:SetShown(g)
    if win.faireSwitch then win.faireSwitch:Update() end
  end
  return b
end

-- (1.9.1) the switch at the top of the Quests tab, on both sides: "Quests" with how many are ready to hand
-- in, and "Darkmoon Faire" with your tickets. The side you are on is lit; the Faire half glows while
-- something waits there (TCF:FaireWaiting).
local SW = { W = 536, H = 32, HALF = 262, IN = 4 }
local LOOK = {
  quests = { on = { 0.55, 0.09, 0.05 }, off = { 0.17, 0.07, 0.06 }, icon = "INV_Misc_Note_01" },
  faire = { on = { 0.40, 0.18, 0.66 }, off = { 0.13, 0.07, 0.20 }, wait = { 0.30, 0.12, 0.48 }, icon = TICKET },
}
function TCF.UI.FaireSwitch(qp, win)
  local U = TCF.UI
  local sw = U.Panel(qp, SW.W, SW.H, 0.9)
  sw:SetPoint("TOP", 0, -4)
  if sw.SetBackdropBorderColor then sw:SetBackdropBorderColor(0.45, 0.40, 0.55, 0.9) end
  level(sw, qp, 45)
  local function half(key, x, label, onClick)
    local lk = LOOK[key]
    local h = CreateFrame("Button", nil, sw, U.BT)
    h:SetSize(SW.HALF, SW.H - 2 * SW.IN); h:SetPoint("TOPLEFT", x, -SW.IN)
    if h.SetBackdrop then h:SetBackdrop(U.BACKDROP_PANEL) end
    h.bg = h:CreateTexture(nil, "BACKGROUND", nil, 1); h.bg:SetPoint("TOPLEFT", 3, -3); h.bg:SetPoint("BOTTOMRIGHT", -3, 3)
    h.icon = h:CreateTexture(nil, "ARTWORK"); h.icon:SetSize(18, 18); h.icon:SetPoint("LEFT", 6, 0)
    h.icon:SetTexture(TCF.Icon(lk.icon)); h.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    h.label = U.Text(h, "GameFontNormal", label, "CENTER"); h.label:SetPoint("CENTER", 4, 0)
    h:SetHighlightTexture("Interface\\Buttons\\UI-Listbox-Highlight2", "ADD")
    h.key, h.look, h.name = key, lk, label
    h:SetScript("OnClick", function() onClick(); TCF:PlaySound("click") end)
    return h
  end
  sw.quests = half("quests", SW.IN + 1, "Quests", function() TCF:HideFaire() end)
  sw.faire = half("faire", SW.W - SW.IN - 1 - SW.HALF, "Darkmoon Faire", function() TCF:ShowFaire() end)
  -- the Faire half's glow sits behind it, on the switch: a soft gold halo just round the half that pulses,
  -- while the half itself stays purple with gold words (sw:Update)
  local fh = sw.faire
  fh.glow = sw:CreateTexture(nil, "BACKGROUND", nil, 2); fh.glow:SetTexture(GLOW); fh.glow:SetBlendMode("ADD")
  fh.glow:SetPoint("TOPLEFT", fh, "TOPLEFT", -6, 5); fh.glow:SetPoint("BOTTOMRIGHT", fh, "BOTTOMRIGHT", 6, -5)
  fh.glow:SetVertexColor(GOLD[1], GOLD[2], GOLD[3]); fh.glow:Hide()
  fh.gt = 0
  fh:SetScript("OnUpdate", function(h, e)
    if not h.glowing then return end
    h.gt = h.gt + e
    local a = 0.5 + 0.5 * sin(h.gt * 3.2)
    h.glow:SetAlpha(0.45 + 0.4 * a)
    if h.SetBackdropBorderColor then h:SetBackdropBorderColor(GOLD[1], GOLD[2], GOLD[3], 0.6 + 0.4 * a) end
  end)
  U.Tip(sw.quests, function(tt)
    tt:AddLine("Quests", 1, 0.82, 0)
    tt:AddLine("Your daily quests, Silas's Purse, the weekly quest and Weekly Commissions.", 1, 1, 1, true)
    local ready = TCF:QuestsReady()
    if ready > 0 then tt:AddLine(string.format("%d ready to hand in.", ready), 0.4, 1, 0.4) end
    if win.faireOn then tt:AddLine("Click to go back to your quests.", 0, 1, 0, true) end
  end)
  U.Tip(sw.faire, function(tt)
    headerTip(tt, true)
    local any, list = TCF:FaireWaiting()
    if any then
      tt:AddLine(" ")
      tt:AddLine("Waiting for you", 1, 0.82, 0)
      for _, w in ipairs(list) do tt:AddLine(w, 0.4, 1, 0.4, true) end
    end
  end)

  sw.halves = { sw.quests, sw.faire }   -- built once: Update runs on every refresh
  function sw:Update()
    local on = win.faireOn and true or false
    -- the Faire half glows while something waits there and you're on the Quests side
    local g = (not on) and TCF:FaireWaiting(true) or false
    for _, h in ipairs(self.halves) do
      local lit = (h.key == "faire") == on
      -- a waiting Faire half keeps its purple and gold words, so it reads as "come here"
      local warm = lit or (g and h.key == "faire")
      local c = lit and h.look.on or warm and h.look.wait or h.look.off
      h.bg:SetColorTexture(c[1], c[2], c[3], 0.95)
      if h.SetBackdropBorderColor then
        if warm then h:SetBackdropBorderColor(GOLD[1], GOLD[2], GOLD[3], 1) else h:SetBackdropBorderColor(0.35, 0.30, 0.40, 0.9) end
      end
      h.icon:SetDesaturated(not warm); h.icon:SetAlpha(warm and 1 or 0.6)
      if warm then h.label:SetTextColor(1, 0.82, 0) else h.label:SetTextColor(0.62, 0.58, 0.55) end
      h.lit = lit
    end
    local ready = TCF:QuestsReady()
    self.quests.label:SetText(ready > 0 and string.format("Quests   |cff20ff20%d ready|r", ready) or "Quests")
    local f = TCF:FaireState()
    self.faire.label:SetText(string.format("Darkmoon Faire   |cffffffff%s|r", f.tickets < 10000 and C(f.tickets) or TCF.FormatBig(f.tickets)))
    self.faire.glowing = g
    self.faire.glow:SetShown(g)
  end
  return sw
end

---------------------------------------------------------------- opening and closing
local function closePicker(win)
  local pk = win.weeklyPicker
  if pk and pk.panel and pk.panel:IsShown() then pk.panel:Hide() end
end

-- the Quests tab's Faire side (view: a sub view to show)
function TCF:ShowFaire(view)
  if not self.window then self:CreateWindow() end
  local win = self.window
  if not win:IsShown() then win:Show() end
  local qt = questsTab(win)
  -- (compact: the character view or the page menu would cover the Quests page, so both close)
  local covered = win.compactChar or win.menuOpen
  win.menuOpen = nil
  if qt and win.tab ~= qt then win:SelectTab(qt)
  elseif covered then win.compactChar = nil; if win.ApplyLayout then win:ApplyLayout() end end
  local v = win.faireView
  if not v then return end
  closePicker(win)
  win.faireOn = true
  if win.questSide then win.questSide:Hide() end
  v:Show()
  v:SetView(view or v.view or savedView())
  if win.faireSwitch then win.faireSwitch:Update() end
  return v
end

-- back to the Quests side
function TCF:HideFaire()
  local win = self.window
  if not (win and win.faireView) then return end
  closePicker(win)
  win.faireOn = nil
  win.faireView:Hide()
  if win.questSide then win.questSide:Show() end
  if win.RefreshQuests then win:RefreshQuests() end
  if win.faireSwitch then win.faireSwitch:Update() end
end

-- the window: the switch and the view on the Quests page, the header ticket, and the view's refresh
do
  local create = TCF.CreateWindow
  function TCF:CreateWindow(...)
    local r = create(self, ...)
    local win = self.window
    if win and not win.faireView and win.parts and win.parts.pages then
      local qt = questsTab(win)
      local qp = qt and win.parts.pages[qt]
      if qp then
        win.faireSwitch = TCF.UI.FaireSwitch(qp, win)
        win.faireView = TCF.UI.FaireView(qp, win)
      end
      local hb = TCF.UI.FaireHeaderButton(win)
      win.faireButton = hb
      local P = win.parts
      local function placeFull(b)
        if P.bagLabel then b:SetPoint("RIGHT", P.bagLabel, "LEFT", -16, 0)
        elseif P.bagBtn then b:SetPoint("RIGHT", P.bagBtn, "LEFT", -16, 0) end
      end
      if win.AddHeaderButton then win:AddHeaderButton(hb, placeFull) else placeFull(hb) end
      -- (1.9.1) the Quests tab clicked (text tab, round button, compact menu) always shows the Quests side
      local click = win.OnTabClick
      function win:OnTabClick(i, again)
        if click then click(self, i, again) end
        if i == qt and self.faireOn then TCF:HideFaire() end
      end
      -- (1.9.1) closing the window: the Quests tab opens on the Quests side next time (a child's OnHide
      -- runs when the window hides)
      local watch = CreateFrame("Frame", nil, win)
      watch:SetSize(1, 1); watch:SetPoint("TOPLEFT")
      watch:SetScript("OnHide", function() if win.faireOn then TCF:HideFaire() end end)
      win.faireWatch = watch
      -- the Faire side stays only while you're on the Quests tab
      local light = win.RefreshLight
      function win:RefreshLight(...)
        light(self, ...)
        local v = self.faireView
        if v then
          -- leaving the Quests page goes back to the Quests side: the Quests tab opens on it
          if not (qt and self.tab == qt) then self.faireOn = nil end
          local on = self.faireOn and true or false
          if v:IsShown() and not on then
            v:Hide()
            if self.questSide then self.questSide:Show() end
            closePicker(self)
          elseif on and not v:IsShown() then
            v:Show(); v:SetView(v.view)
            if self.questSide then self.questSide:Hide() end
          end
          if v:IsShown() then v:Update() end
        end
        if self.faireButton then self.faireButton:Update() end
      end
      hb:Update()
    end
    return r
  end
end

---------------------------------------------------------------- the Compendium's Darkmoon page
-- Every card by deck, what you have, and each card's chance on your next draw (the same odds as the deck,
-- TCF:FaireCardChance). Compendium.lua shows it for its "Darkmoon" category and calls this to draw it.
local function compendiumPage(cf, ctx)
  local U = TCF.UI
  local Text, Button, Tip = U.Text, U.Button, U.Tip
  local pg = CreateFrame("Frame", nil, cf)
  pg:SetPoint("TOPLEFT", 18, ctx.top); pg:SetSize(ctx.width, 452)
  pg.minis, pg.t = {}, 0
  pg.open = Button(pg, "Open the Faire", 130, 22, function()
    cf:Hide()  -- (the Compendium sits above the main window, so it closes to show the Faire)
    TCF:ShowFaire("album"); TCF:PlaySound("click")
  end)
  pg.open:SetPoint("BOTTOMRIGHT", -4, 4)
  Tip(pg.open, function(tt)
    tt:AddLine("Darkmoon Faire", 1, 0.82, 0)
    tt:AddLine("Draw from Sayge's deck, turn in decks to Professor Paleo and trade with Lhara.", 1, 1, 1, true)
  end)
  pg.rows = {}
  for di, d in ipairs(F.DECKS) do
    local y = -4 - (di - 1) * 106
    local em = pg:CreateTexture(nil, "ARTWORK"); em:SetSize(28, 28); em:SetPoint("TOPLEFT", 4, y); em:SetTexture(TCF.Icon(d.emblem))
    local nm = Text(pg, "GameFontNormal", d.name, "LEFT"); nm:SetPoint("TOPLEFT", 38, y - 2); nm:SetTextColor(d.color[1], d.color[2], d.color[3])
    local ct = Text(pg, "GameFontHighlightSmall", nil, "LEFT"); ct:SetPoint("TOPLEFT", 38, y - 20); ct:SetWidth(96)
    if ct.SetJustifyV then ct:SetJustifyV("TOP") end
    local row = { deck = d, count = ct, cards = {}, y = y }
    for ci, card in ipairs(d.cards) do
      local mc = MiniCard(pg, pg, 46)
      mc:SetPoint("TOPLEFT", 140 + (ci - 1) * 76, y)
      mc.card = card
      mc.chance = Text(pg, "GameFontHighlightSmall", nil, "CENTER"); mc.chance:SetPoint("TOP", mc, "BOTTOM", 0, -3); mc.chance:SetWidth(74)
      Tip(mc, function(tt, sf) cardTip(tt, sf) end)
      row.cards[ci] = mc
    end
    pg.rows[di] = row
  end
  pg:SetScript("OnUpdate", function(self, e) self.t = self.t + e; shimmer(self.minis, self.t) end)
  return pg
end

-- draws the Compendium's Darkmoon page; returns how many cards it shows
function TCF:RefreshCompendiumFaire(cf, ctx)
  local pg = cf.faireView
  if not pg then
    pg = compendiumPage(cf, ctx)
    cf.faireView = pg
  end
  pg:Show()
  local f = self:FaireState()
  local have, shown = 0, 0
  for _, c in ipairs(F.CARDS) do if (f.album[c.id] or 0) > 0 then have = have + 1 end end
  -- All / Owned / Missing: the cards that pass are packed to the left of their deck's row
  for _, row in ipairs(pg.rows) do
    local k = 0
    for _, mc in ipairs(row.cards) do
      local card = mc.card
      local copies = f.album[card.id] or 0
      if not ctx.passes or ctx.passes(copies > 0) then
        k = k + 1
        mc:ClearAllPoints(); mc:SetPoint("TOPLEFT", 140 + (k - 1) * 76, row.y)
        mc:Set(card, copies, f.spares[card.id] or 0)
        mc.chance:SetText(pct(self:FaireCardChance(card.id))); mc.chance:Show()
      else
        mc:Hide(); mc.chance:Hide()
      end
    end
    shown = shown + k
    row.count:SetText(string.format("%d of %d\n|cffffcc40Gilded %d|r", self:FaireDeckCount(row.deck.key), #row.deck.cards, self:FaireDeckCount(row.deck.key, true)))
  end
  if ctx.collected then ctx.collected(have, #F.CARDS) end
  if ctx.setPages then ctx.setPages(1, 1) end
  return shown
end

---------------------------------------------------------------- Silas's offer: a way to the Faire
do
  local create = TCF.CreatePouchTrade
  if create then
    function TCF:CreatePouchTrade(...)
      local f = create(self, ...)
      if f and not f.faireBtn then
        local b = TCF.UI.Button(f, "Open the Faire", 116, 20, function() f:Hide(); TCF:ShowFaire("table"); TCF:PlaySound("click") end)
        b:SetPoint("TOPRIGHT", -36, -12)
        TCF.UI.Tip(b, function(tt)
          tt:AddLine("Darkmoon Faire", 1, 0.82, 0)
          tt:AddLine(string.format("Spend your Prize Tickets on Sayge's Darkmoon Deck: %d tickets a draw. The odds and pity are always on the table.", F.TICKETS_PER_DRAW), 1, 1, 1, true)
        end)
        f.faireBtn = b
      end
      return f
    end
  end
end

---------------------------------------------------------------- test boosts
if TCF.RegisterTestBoost then
  TCF.RegisterTestBoost("Faire", "faireview", "Faire view: show the new banner glow again", function(self)
    self:FaireState().bannerSeen = nil
  end, { all = true })
end
