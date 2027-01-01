-- TapCatForever: the Darkmoon Faire side of the Quests tab (1.8.0; 1.9.1 a side of its own, and the Cozy Night
-- Fair look). A two-way switch at the top of the Quests tab, on both sides, shows "Quests" or "Darkmoon Faire";
-- the Faire side fills the page around it, a warm night at the fair with string lights along the top. The rules
-- are Faire.lua, FairePouches.lua and FaireBounties.lua; the cards are turned over by FaireReveal.lua; Silas's
-- offer for old pouches (the migration window) is UI_FairePouches.lua; the Ticket Booth is UI_FaireBounties.lua;
-- the night pieces (panels, signs, lantern buttons, orbs, pills, badges) are UI_FaireNight.lua.
--
-- Three pages in a bar along the bottom, each with a badge while something waits there:
--   Sayge's Table   Sayge (your grey cat in a turban) in a curtained tent, the star prize (the fortnight's
--                   featured Legendary and its two featured Epics), Sayge's Promise as a row of 10 little
--                   lanterns (the nearest guarantee; the "?" has all three and the odds), and one Deal button:
--                   "Deal N cards" for all your tickets cover (up to 100 a click). Sayge's free Reading is a
--                   glowing gift orb while it is ready, a Deck Box a teal orb while one waits. The class bubble
--                   in the tent picks the cat you deal for and holds its Dark Fortunes.
--   Ticket Booth    Silas's Purse, Yebb's Time-Lock Coffer, the Faire Week punch card, the Ticket Jar, Lhara's
--                   Curios (a stall that opens her shop) and Silas's old pouches
--   Album           the Collector Level, the four decks with their levels and Professor Paleo's raise on each
--                   row ("Raise to N", or "Fill for N" with Lhara's Wild Cards), and "Lately", your last cards
--                   (See all opens the History)
-- and three popups over the page: the Odds (the "?" on the Promise), Lhara's Curios and the History.
-- At the top, beside the switch: your tickets (the "+" goes to the Ticket Booth) and your Faire Tokens.
--
-- Where you go (1.9.1): the Quests tab (text tab, round button, compact menu) always shows the Quests side;
-- the header ticket shows the Faire side, and a second click goes back; closing the window or leaving the
-- tab goes back to the Quests side for next time; switching sides closes the weekly picker.
--
-- One OnUpdate on the view (it only runs while the view is shown) moves what moves: the lights' twinkle, the
-- lanterns, the star prize's rays and glow, the orbs and the Gilded cards' foil. Text is only set in Update,
-- which runs with the window's refresh. Nothing is made after the view is built.
--   TCF:ShowFaire(view)      the Quests tab's Faire side (view: "table", "booth", "album", or a popup over its
--                            page: "odds", "curios", "history"; default the last page shown)
--   TCF:HideFaire()          back to the Quests side
--   TCF:FaireWaiting()       true while something waits at the Faire (the switch's glow), and what
--   TCF:FaireBadges()        what waits on each page (the bottom bar's badges)
--   TCF.UI.FaireView(qp, win), TCF.UI.FaireHeaderButton(win), TCF.UI.FaireSwitch(qp, win)
--                            built by the window (see the end of this file)
local ADDON, TCF = ...

local F = TCF.FAIRE
local N = TCF.UI.Night
local floor, min, max, sin, pi = math.floor, math.min, math.max, math.sin, math.pi
local ART = TCF.ART_PATH .. "faire\\"
local GLOW = TCF.ART_PATH .. "casino\\glow"
local V = 0.75             -- every card texture holds its card in the top three quarters
local SHINE = 2.4          -- a Gilded card's foil sweeps across once every 2.4 seconds
local PURPLE = { 0.62, 0.36, 1.00 }
local GOLD = { 1.00, 0.80, 0.25 }
local ORANGE = { 1.00, 0.50, 0.00 }
local PW, PH = 560, 494    -- the Quests page
local TOP = 44             -- the pages start under the top row (the switch and the two counters)
local NAV_H = 52           -- and end over the bottom bar
local HISTORY_ROWS = 14
local HISTORY_STEP = 24
local MISSING_PER_PAGE = 16
local PAST_PER_PAGE = 12  -- Lhara's missed featured prizes, paged (up to 13 can be missed once all 8 Legendaries are live)
local LATELY = 12         -- the Album's Lately strip

local TABS = { "table", "booth", "album" }
local POPUP_OF = { odds = "table", curios = "booth", history = "album" }   -- a popup and the page it opens over
local VIEWS = { "table", "booth", "album", "odds", "curios", "history" }
local DEFAULT_VIEW = "table"
local VIEW_NAME = { booth = "Ticket Booth", table = "Sayge's Table", odds = "The odds", album = "Album", curios = "Lhara's Curios", history = "Your cards" }
local VIEW_SHORT = { booth = "Booth", table = "Table", album = "Album" }
local VIEW_ICON = { table = "crystal", booth = "ticket", album = "album" }
local VIEW_TIP = {
  booth = "Silas's Purse, Yebb's Time-Lock Coffer, the Faire Week punch card, the Ticket Jar, Lhara's Curios and Silas's old pouches.",
  table = "Sayge's deck: the star prize, the Deal button, Sayge's free Reading, Deck Boxes and Sayge's Promise (pity).",
  album = "Your Darkmoon cards by deck, Professor Paleo's raises, your Collector Level and the cards you drew lately.",
}
TCF.FAIRE_VIEWS = VIEWS
TCF.FAIRE_TABS = TABS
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

-- a button's enabled state, kept where the tests can read it (a night button greys its art too)
local function enable(b, on)
  if b.parts then return N.Enable(b, on) end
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

-- how many cards the Deal button deals now: all your tickets cover, up to F.DEAL_MAX a click
local function dealCount()
  return min(F.DEAL_MAX, floor(TCF:FaireState().tickets / F.TICKETS_PER_DRAW))
end
TCF.FaireDealCount = dealCount
---------------------------------------------------------------- save data
-- db.faire.bannerSeen: the fortnight the Table last showed (the header button glows for a new one)
function TCF.FaireRepairView(self, f)
  local s = tonumber(f.bannerSeen)
  if s and (s ~= s or s < 0 or s > 100000 or s ~= floor(s)) then s = nil end
  f.bannerSeen = s
end

-- the page last shown (a convenience, kept in the window settings; Sayge's Table, the default, is not stored,
-- and a popup is never stored: it opens over its page). An older build reads "booth" and "album" as before,
-- and its "curios", "history" and "odds" pages (popups now) open the page the popup belongs to.
local function savedView()
  local ui = TCF.db and TCF.db.ui
  local v = ui and ui.faireView
  for _, k in ipairs(TABS) do if k == v then return v end end
  local page = type(v) == "string" and POPUP_OF[v]
  if ui then ui.faireView = (page and page ~= DEFAULT_VIEW) and page or nil end
  return page or DEFAULT_VIEW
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
  -- (the rank sits inside the card's top left corner, never over its edge)
  c.num = c:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall"); c.num:SetPoint("CENTER", c, "TOPLEFT", w * 0.24, -max(6, h * 0.12))
  if w < 30 and c.num.SetFont then c.num:SetFont(N.FONT, 8, "OUTLINE") end
  c.q = c:CreateFontString(nil, "OVERLAY", "GameFontDisableLarge"); c.q:SetPoint("CENTER", 0, 2); c.q:SetText("?")
  -- the Spares: a small "+1" inside the card's bottom right corner (clear of the next card)
  c.count = c:CreateFontString(nil, "OVERLAY", "NumberFontNormalSmall"); c.count:SetPoint("BOTTOMRIGHT", -1, 2)
  if w < 30 and c.count.SetFont then c.count:SetFont(N.FONT, 8, "OUTLINE") end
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
    -- (review) a card not found yet is the same card shape in soft grey, its emblem faint, instead of a dark "?"
    self.face:Show(); self.frame:Show(); self.num:SetShown(have)
    self.back:Hide(); self.q:Hide()
    self.face:SetDesaturated(not have); self.frame:SetDesaturated(not have)
    self.icon:SetTexture(TCF.Icon(card.icon))
    local gold = have and (copies >= 2 or gilded) and true or false
    if have then
      local col = gold and GOLD or d.color
      self.frame:SetVertexColor(col[1], col[2], col[3]); self.face:SetVertexColor(1, 1, 1)
      self.icon:SetDesaturated(false); self.icon:SetAlpha(1)
      self.num:SetText(card.numeral)
      local rc = rcol(card.rarity)
      self.num:SetTextColor(rc[1], rc[2], rc[3])
    else
      self.frame:SetVertexColor(0.55, 0.52, 0.62); self.face:SetVertexColor(0.52, 0.48, 0.58)
      self.icon:SetDesaturated(true); self.icon:SetAlpha(0.3)
    end
    self.gilded = gold
    if not self.gilded then self.shine:Hide() end
    -- (the Album shows a Spare as a soft glow behind the card and its count in the tooltip)
    self.count:SetText((spares > 0 and not self.noCount) and ("+" .. spares) or "")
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

---------------------------------------------------------------- the top: the night, the lights and the two counters
-- (the switch beside the counters is the page's own, so both sides show it: TCF.UI.FaireSwitch)
local function counter(v, x, w, kind, onClick)
  local U = TCF.UI
  local b = CreateFrame("Button", nil, v)
  b:SetSize(w, 26); b:SetPoint("TOPLEFT", x, -15)
  level(b, v, 6)
  b.pill = N.Pill(b, w, 26)
  b.halo = N.Glow(b, "BACKGROUND", 3, N.WARM, 0.55)
  b.halo:SetSize(48, 44); b.halo:SetPoint("CENTER", b, "LEFT", 6, 0)
  b.icon = N.Icon(b:CreateTexture(nil, "ARTWORK", nil, 1), kind)
  b.icon:SetSize(34, 34); b.icon:SetPoint("CENTER", b, "LEFT", 6, 0)
  b.value = N.Text(b, "bold", 15, "RIGHT", N.CREAM)
  b.value:SetPoint("RIGHT", onClick and -30 or -12, 0); b.value:SetWidth(w - (onClick and 52 or 34))
  if b.value.SetWordWrap then b.value:SetWordWrap(false) end
  if onClick then
    b.plus = CreateFrame("Button", nil, b)
    b.plus:SetSize(20, 20); b.plus:SetPoint("RIGHT", -3, 0)
    local dot = N.Icon(b.plus:CreateTexture(nil, "ARTWORK"), "dot"); dot:SetAllPoints(); dot:SetVertexColor(0.98, 0.67, 0.24)
    local ring = N.Icon(b.plus:CreateTexture(nil, "ARTWORK", nil, 1), "ring"); ring:SetAllPoints(); ring:SetVertexColor(0.13, 0.07, 0.2)
    b.plus.t = N.Text(b.plus, "bold", 15, "CENTER", N.BROWN)
    if b.plus.t.SetFont then b.plus.t:SetFont(N.FONT, 15, "") end
    b.plus.t:SetPoint("CENTER", 0, 1); b.plus.t:SetText("+")
    b.plus:SetScript("OnClick", function() onClick(); TCF:PlaySound("click") end)
    b:SetScript("OnClick", function() onClick(); TCF:PlaySound("click") end)
  end
  return b
end

local function ticketTip(tt)
  local f = TCF:FaireState()
  tt:AddLine("Darkmoon Faire Prize Tickets", 1, 0.82, 0)
  tt:AddLine(string.format("You have %s: %d %s from Sayge's deck. Daily quests, the weekly quest, Silas's Purse, the coffer, the punch card, Weekly Commissions and your cats' play earn more. Tickets are never sold for TapCoins, and the Casino never pays or takes them.",
    C(f.tickets), floor(f.tickets / F.TICKETS_PER_DRAW), plural(floor(f.tickets / F.TICKETS_PER_DRAW), "card", "cards")), 1, 1, 1, true)
  TCF:FaireJarTip(tt)
  tt:AddLine("Click to go to the Ticket Booth.", 0, 1, 0)
end
local function tokenTip(tt)
  local f = TCF:FaireState()
  tt:AddLine("Faire Tokens", 1, 0.82, 0)
  tt:AddLine(string.format("You have %s. Every card dealt gives %d, Spares and prizes you already have give more. Spend them at Lhara's Curios on missing cards, prizes you missed, card backs and Wild Cards. Lhara never sells tickets.",
    C(f.tokens), F.TOKENS_PER_DRAW), 1, 1, 1, true)
  tt:AddLine("Click to open Lhara's Curios.", 0, 1, 0)
end

local function buildTop(v, win)
  local U = TCF.UI
  v.sky = N.Sky(v)
  -- (16 high, repeated along the page so the bulbs keep their shape; they hang just over the pills)
  v.lights = N.Lights(v, 2, 16, PW, nil, nil, 0)
  -- the lights twinkle: the same strip again, added on top, breathing (the view's OnUpdate)
  v.twinkle = N.Lights(v, 2, 16, PW, true, nil, 0)
  v.ticketPill = counter(v, 266, 144, "ticket", function() v:SetView("booth") end)
  U.Tip(v.ticketPill, ticketTip); U.Tip(v.ticketPill.plus, ticketTip)
  v.tokenPill = counter(v, 420, 128, "token")
  v.tokenPill:SetScript("OnClick", function() v:SetView("curios"); TCF:PlaySound("click") end)
  U.Tip(v.tokenPill, tokenTip)
  -- (kept for the tests and old callers: the strip's words are the two counters now)
  v.purse = v.ticketPill.value

  function v:UpdateTop()
    local f = TCF:FaireState()
    self.ticketPill.value:SetText(f.tickets < 1000000 and C(f.tickets) or TCF.FormatBig(f.tickets))
    self.tokenPill.value:SetText(f.tokens < 1000000 and C(f.tokens) or TCF.FormatBig(f.tokens))
  end
end

---------------------------------------------------------------- Sayge's Table
-- Sayge's tent: the back wall, your grey cat as Sayge (the real cat drawing, with a turban worn over it), the
-- front (curtains, valance and the table with two cards face down), a hanging lantern and the crystal ball
local SAYGE_LOOK
local function saygeLook()
  if not SAYGE_LOOK then
    local I = TCF.ITEMS or {}
    SAYGE_LOOK = { fur = I.fur_silver or I.fur_ginger, pattern = I.pat_tabby_s }
  end
  return SAYGE_LOOK
end
-- the turban's place on a cat of a given size: over the top of the head, between the ears, the eyes clear
local function wearTurban(t, cat, size)
  local e = TCF.VEC and TCF.VEC["cat:head_t"]
  local hx, top, hw = size * 0.5, size * 0.16, size * 0.42
  if e then
    local s = size / 512
    hx, top, hw = (e[2] + e[4] / 2) * s, e[3] * s, e[4] * s
  end
  local tw = hw * 0.86
  t:SetSize(tw, tw)
  t:ClearAllPoints()
  -- (the turban's art has its brim at 86% of its height)
  t:SetPoint("BOTTOM", cat.frame, "TOPLEFT", hx, -(top + hw * 0.30) - tw * 0.14)
end
TCF.FaireWearTurban = wearTurban

function TCF.UI.FaireSayge(parent, size)
  local hold = CreateFrame("Frame", nil, parent)
  hold:SetSize(size, size)
  local cat = TCF.CreateCat(hold, size, { preview = true, static = true })
  cat.frame:SetPoint("CENTER")
  pcall(cat.ApplyAppearance, cat, saygeLook())
  if cat.SetFace then pcall(cat.SetFace, cat, "normal") end
  local over = CreateFrame("Frame", nil, hold)
  over:SetAllPoints()
  level(over, hold, 12)
  local tb = N.Tex(over, "ARTWORK", 3, "n_turban")
  wearTurban(tb, cat, size)
  hold.cat, hold.turban, hold.over = cat, tb, over
  return hold
end

local function buildStage(v, p)
  local U = TCF.UI
  local st = N.Plush(p, 336, 214, { stitch = false, tint = { 0.8, 0.72, 0.9 } })
  st:SetPoint("TOPLEFT", 12, -4)
  p.stage = st
  local back = N.Tex(st, "BACKGROUND", 3, "n_tent_back")
  back:SetPoint("TOPLEFT", 4, -4); back:SetPoint("BOTTOMRIGHT", -4, 4)
  st.warm = N.Glow(st, "BACKGROUND", 4, { 1, 0.66, 0.43 }, 0.35)
  st.warm:SetPoint("TOPLEFT", 60, -40); st.warm:SetPoint("BOTTOMRIGHT", -60, 20)
  -- Sayge, between the wall and the table
  local SZ = 156
  local sayge = TCF.UI.FaireSayge(st, SZ)
  sayge:SetPoint("BOTTOM", st, "BOTTOM", -6, -4)
  level(sayge, st, 2)
  st.sayge = sayge
  -- the front, over the cat
  local front = CreateFrame("Frame", nil, st)
  front:SetAllPoints()
  level(front, st, 20)
  st.front = front
  local ft = N.Tex(front, "ARTWORK", 0, "n_tent_front")
  ft:SetPoint("TOPLEFT", 4, -4); ft:SetPoint("BOTTOMRIGHT", -4, 4)
  -- the lantern hanging in the tent, and its glow
  st.lampGlow = N.Glow(front, "ARTWORK", 1, N.WARM, 0.6)
  st.lampGlow:SetSize(84, 84); st.lampGlow:SetPoint("CENTER", front, "TOPLEFT", 84, -48)
  local lamp = N.Icon(front:CreateTexture(nil, "ARTWORK", nil, 2), "lantern_hang")
  lamp:SetSize(38, 38); lamp:SetPoint("TOP", front, "TOPLEFT", 84, -12)
  -- the crystal ball on the table, beside the cat's paw
  st.ballGlow = N.Glow(front, "ARTWORK", 1, { 0.55, 0.86, 1 }, 0.6)
  st.ballGlow:SetSize(76, 76); st.ballGlow:SetPoint("CENTER", front, "BOTTOMLEFT", 246, 76)
  local ball = N.Icon(front:CreateTexture(nil, "ARTWORK", nil, 2), "crystal")
  ball:SetSize(44, 44); ball:SetPoint("CENTER", front, "BOTTOMLEFT", 246, 72)
  st:EnableMouse(true)
  U.Tip(st, function(tt)
    tt:AddLine("Sayge's tent", 1, 0.82, 0)
    tt:AddLine("Your cat plays Sayge tonight. Every card from the Darkmoon Deck is dealt here: the odds are the same for every card, and Sayge's Promise (the lanterns below) counts toward a sure Epic and a sure Legendary.", 1, 1, 1, true)
  end)

  -- the class bubble: the cat you deal for; it opens the picker with your cats and their Dark Fortunes
  local cb = CreateFrame("Button", nil, front)
  cb:SetSize(96, 26); cb:SetPoint("BOTTOMLEFT", 12, 12)
  level(cb, front, 4)
  cb.pill = N.Pill(cb, 96, 26)
  cb.icon = cb:CreateTexture(nil, "ARTWORK"); cb.icon:SetSize(20, 20); cb.icon:SetPoint("LEFT", 4, 0)
  cb.name = N.Text(cb, "bold", 11, "LEFT", N.CREAM); cb.name:SetPoint("LEFT", 28, 0); cb.name:SetWidth(64)
  if cb.name.SetWordWrap then cb.name:SetWordWrap(false) end
  cb:SetScript("OnClick", function() v:TogglePicker(); TCF:PlaySound("click") end)
  U.Tip(cb, function(tt)
    local class = TCF:FaireDealFor()
    local cl = TCF.CLASS_BY_KEY[class]
    tt:AddLine("Dealing for your " .. (cl and cl.name or "") .. " cat", 1, 0.82, 0)
    tt:AddLine("Gear, Darkmoon Prize Chests, Sayge's Dark Fortunes and Trade Gold from the deck go to this cat. Cards, prizes, titles and tokens are for your whole account.", 1, 1, 1, true)
    local any = false
    for _, fo in ipairs(F.FORTUNES) do
      local left, bank = TCF:FaireFortuneLeft(fo.key, class), TCF:FaireFortuneBanked(fo.key, class)
      if left > 0 or bank > 0 then
        if not any then tt:AddLine(" "); tt:AddLine("Dark Fortunes", 1, 0.82, 0); any = true end
        tt:AddLine(string.format("%s: %s%s", fo.name, left > 0 and ("on for " .. hm(left)) or "", bank > 0 and ((left > 0 and ", " or "") .. hm(bank) .. " banked") or ""), 0.4, 1, 0.4, true)
      end
    end
    tt:AddLine("Click to pick another cat or start a Dark Fortune.", 0, 1, 0, true)
  end)
  v.classBubble = cb
  function st:Update()
    local class = TCF:FaireDealFor()
    local cl = TCF.CLASS_BY_KEY[class]
    TCF.SetClassIcon(cb.icon, class)
    cb.name:SetText(cl and cl.name or "")
    if cl then cb.name:SetTextColor(cl.color[1], cl.color[2], cl.color[3]) end
  end
  return st
end

-- the star prize: the fortnight's featured Legendary, big, with its two featured Epics as chips
local function buildStar(v, p)
  local U = TCF.UI
  local Tip = U.Tip
  local b = N.Plush(p, 196, 214, { glow = { 1, 0.63, 0.27 }, glowA = 0.32 })
  b:SetPoint("TOPLEFT", 352, -4)
  b.title = N.Text(b, "title", 17, "CENTER", N.GOLD); b.title:SetPoint("TOP", 0, -11); b.title:SetText("Star prize")
  local legBtn = CreateFrame("Button", nil, b)
  legBtn:SetSize(60, 60); legBtn:SetPoint("TOP", 0, -44)
  b.legBtn = legBtn
  -- (a starburst of rays behind it, a warm glow, and a rounded orange frame with the ink edge)
  b.rays = b:CreateTexture(nil, "BORDER", nil, 1); b.rays:SetTexture(N.RAYS); b.rays:SetBlendMode("ADD")
  b.rays:SetVertexColor(1, 0.78, 0.4); b.rays:SetSize(140, 140); b.rays:SetPoint("CENTER", legBtn, "CENTER"); b.rays:SetAlpha(0.6)
  b.legGlow = N.Glow(b, "BORDER", 2, ORANGE, 0.7)
  b.legGlow:SetSize(112, 112); b.legGlow:SetPoint("CENTER", legBtn, "CENTER")
  local frame = N.Tex(legBtn, "ARTWORK", 0, "n_tile"); frame:SetPoint("TOPLEFT", -8, 8); frame:SetPoint("BOTTOMRIGHT", 8, -8)
  frame:SetVertexColor(1, 0.63, 0.2)
  b.legIcon = legBtn:CreateTexture(nil, "ARTWORK", nil, 1); b.legIcon:SetAllPoints(); b.legIcon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  b.sparkle = legBtn:CreateTexture(nil, "OVERLAY"); b.sparkle:SetTexture(N.SPARK); b.sparkle:SetBlendMode("ADD")
  b.sparkle:SetSize(18, 18); b.sparkle:SetPoint("CENTER", legBtn, "TOPRIGHT", -1, -1)
  Tip(legBtn, function(tt) if b.leg then prizeTip(tt, b.leg, "now") end end)
  b.legName = N.Text(b, "bold", 13, "CENTER", { 1, 0.69, 0.31 }); b.legName:SetPoint("TOP", legBtn, "BOTTOM", 0, -12); b.legName:SetWidth(184)
  if b.legName.SetWordWrap then b.legName:SetWordWrap(false) end
  b.legKind = N.Text(b, "plain", 10, "CENTER", N.LAV); b.legKind:SetPoint("TOP", b.legName, "BOTTOM", 0, -3); b.legKind:SetWidth(184)
  b.ep = {}
  for i = 1, 2 do
    -- (the two Epics and their words, centred in the tile)
    local e = CreateFrame("Button", nil, b); e:SetSize(24, 24); e:SetPoint("TOPLEFT", 30 + (i - 1) * 32, -160)
    local ring = N.Tex(e, "ARTWORK", 0, "n_tile"); ring:SetPoint("TOPLEFT", -4, 4); ring:SetPoint("BOTTOMRIGHT", 4, -4)
    local col = rcol(4); ring:SetVertexColor(col[1], col[2], col[3])
    e.icon = e:CreateTexture(nil, "ARTWORK", nil, 1); e.icon:SetAllPoints(); e.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    e.have = e:CreateTexture(nil, "OVERLAY"); e.have:SetSize(12, 12); e.have:SetPoint("BOTTOMRIGHT", 4, -4)
    e.have:SetTexture("Interface\\Buttons\\UI-CheckBox-Check")
    Tip(e, function(tt) if e.prize then prizeTip(tt, e.prize, "now") end end)
    b.ep[i] = e
  end
  b.epText = N.Text(b, "plain", 10, "LEFT", { 0.8, 0.65, 1 }); b.epText:SetPoint("LEFT", b.ep[2], "RIGHT", 7, 0); b.epText:SetText("Featured Epics")
  b.foot = N.Text(b, "plain", 10, "CENTER", N.LAV); b.foot:SetPoint("BOTTOM", 0, 12); b.foot:SetWidth(184)
  local hot = CreateFrame("Frame", nil, b); hot:SetPoint("BOTTOMLEFT", 4, 4); hot:SetSize(188, 24); hot:EnableMouse(true)
  local function bannerTip(tt)
    local nb = TCF:FaireBanner(1)
    tt:AddLine("The star prize", 1, 0.82, 0)
    tt:AddLine("The featured Legendary and two featured Epics change at every second weekly reset. Prizes you miss are never gone: Lhara sells them once their fortnight has passed.", 1, 1, 1, true)
    tt:AddLine(string.format("Next banner: %s, with %s and %s.", nb.legendary.name, nb.epics[1].name, nb.epics[2].name), 0.88, 0.66, 1, true)
  end
  Tip(hot, bannerTip)
  b:EnableMouse(true)
  Tip(b, bannerTip)
  b.hot = hot

  function b:Update()
    local f = TCF:FaireState()
    local bn = TCF:FaireBanner()
    self.leg = bn.legendary
    self.legIcon:SetTexture(TCF.Icon(bn.legendary.icon))
    local own = f.prizes[bn.legendary.id] and true or false
    self.legName:SetText(bn.legendary.name)
    self.legKind:SetText("Legendary " .. (KIND[bn.legendary.kind] or "cosmetic"):lower() .. (own and ", |cff40ff40yours|r" or ""))
    for i, e in ipairs(self.ep) do
      local pz = bn.epics[i]
      e.prize = pz
      e.icon:SetTexture(TCF.Icon(pz.icon))
      e.have:SetShown(f.prizes[pz.id] and true or false)
    end
    local days = TCF:FaireBannerDaysLeft()
    self.foot:SetText(string.format("New prizes in %d %s", days, plural(days, "day", "days")))
  end
  return b
end

-- Sayge's Promise: 10 little lanterns for the nearest guarantee (Epic or better, or a Legendary once that is
-- nearer), the words beside them, and a "?" with all three counts and the odds (a click opens the Odds)
local LANTERNS = 10
local function promiseKey(pz)
  local legIn, epicIn = F.LEG_HARD - (pz.l or 0), F.EPIC_HARD - (pz.e or 0)
  if legIn <= epicIn then return "l", legIn, F.LEG_HARD, pz.l or 0 end
  return "e", epicIn, F.EPIC_HARD, pz.e or 0
end
TCF.FairePromiseKey = promiseKey

local function promiseTip(tt)
  local f = TCF:FaireState()
  local pz = f.pity
  local o = TCF:FaireOdds()
  tt:AddLine("Sayge's Promise", 1, 0.82, 0)
  tt:AddLine("Your pity, counted for your whole account. Every card counts, from a deal, the Reading or a Deck Box.", 1, 1, 1, true)
  tt:AddLine(" ")
  tt:AddLine(string.format("Legendary: %d of %d, next card %s. Sure by card %d.", pz.l or 0, F.LEG_HARD, pct(o.odds[5]), F.LEG_HARD), ORANGE[1], 0.62, 0.15, true)
  tt:AddLine(string.format("A Legendary is %s for cards 1 to %d since your last one. From card %d its chance rises by %d points a card. On average that's one in %d cards.",
    pct(F.BASE[5]), F.LEG_SOFT - 1, F.LEG_SOFT, floor(F.LEG_STEP * 100 + 0.5), F.LONGRUN_LEG_EVERY), 0.85, 0.85, 0.85, true)
  local ec = rcol(4)
  tt:AddLine(string.format("Epic or better: %d of %d, sure in %d. On average once in %d cards.", pz.e or 0, F.EPIC_HARD, F.EPIC_HARD - (pz.e or 0), F.LONGRUN_EPIC_EVERY), ec[1], ec[2], ec[3], true)
  local rc = rcol(3)
  tt:AddLine(string.format("Rare or better: %d of %d, sure in %d. Every %dth card without one is Rare or better.", pz.r or 0, F.RARE_EVERY, F.RARE_EVERY - (pz.r or 0), F.RARE_EVERY), rc[1], rc[2], rc[3], true)
  local since = TCF.FaireSinceText and TCF.FaireSinceText(pz, "l")
  if since then tt:AddLine(since, 1, 0.82, 0, true) end
  local esince = TCF.FaireSinceText and TCF.FaireSinceText(pz, "e")
  if esince then tt:AddLine(esince, 1, 0.82, 0, true) end
  tt:AddLine(" ")
  tt:AddLine("Next card", 1, 0.82, 0)
  for r = 5, 1, -1 do
    local col = rcol(r)
    tt:AddDoubleLine(TCF.RARITY[r].name, pct(o.odds[r]), col[1], col[2], col[3], 1, 1, 1)
  end
  tt:AddLine(o.featured or "", 0.88, 0.66, 1, true)
  tt:AddLine("Click the ? for the full odds.", 0, 1, 0, true)
end
TCF.FairePromiseTip = promiseTip

local function buildPromise(v, p)
  local U = TCF.UI
  local m = N.Plush(p, 536, 36, { stitch = false, tint = { 0.62, 0.55, 0.72 } })
  m:SetPoint("TOPLEFT", 12, -226)
  m.label = N.Text(m, "bold", 13, "LEFT", N.CREAM); m.label:SetPoint("LEFT", 16, 0); m.label:SetWidth(270)
  if m.label.SetWordWrap then m.label:SetWordWrap(false) end
  local wire = m:CreateTexture(nil, "BORDER", nil, 2); wire:SetColorTexture(0.08, 0.04, 0.12, 1)
  wire:SetHeight(1); wire:SetPoint("TOPLEFT", 292, -7); wire:SetPoint("TOPRIGHT", -40, -7)
  m.lan, m.glows = {}, {}
  for i = 1, LANTERNS do
    local x = 300 + (i - 1) * 19.5
    local g = N.Glow(m, "BORDER", 3, N.WARM, 0)
    g:SetSize(30, 34); g:SetPoint("CENTER", m, "TOPLEFT", x + 7, -20)
    local t = N.Icon(m:CreateTexture(nil, "ARTWORK", nil, 1), "lantern_off")
    t:SetSize(26, 26); t:SetPoint("TOP", m, "TOPLEFT", x + 7, -5)
    m.lan[i], m.glows[i] = t, g
  end
  m.star = N.Icon(m:CreateTexture(nil, "ARTWORK", nil, 3), "star")
  m.star:SetSize(9, 9); m.star:SetPoint("CENTER", m.lan[LANTERNS], "CENTER", 0, -2)
  m.help = CreateFrame("Button", nil, m)
  m.help:SetSize(24, 24); m.help:SetPoint("RIGHT", -8, 0)
  N.Icon(m.help:CreateTexture(nil, "ARTWORK"), "help"):SetAllPoints()
  m.help:SetHighlightTexture(N.GLOW, "ADD")
  m.help:SetScript("OnClick", function() v:SetView("odds"); TCF:PlaySound("click") end)
  U.Tip(m.help, promiseTip)
  m:EnableMouse(true)
  U.Tip(m, promiseTip)
  -- (kept where the tests and the reveal read them: the line the panel used to show)
  m.line = { text = "" }

  function m:Update()
    local f = TCF:FaireState()
    local pz = f.pity
    local key, left, hard, n = promiseKey(pz)
    local lit = min(LANTERNS, floor(n / hard * LANTERNS + 1e-9))
    for i, t in ipairs(self.lan) do
      N.Icon(t, i <= lit and "lantern_on" or "lantern_off")
      self.glows[i].on = i <= lit
    end
    self.lit = lit
    self.key = key
    local what = key == "l" and "A Legendary" or "Epic or better"
    -- (1.9.1 review) "draws", as the odds line and the reveal say it
    if left <= 1 then self.label:SetText(string.format("%s on your next draw", what))
    else self.label:SetText(string.format("%s within %d draws", what, left)) end
    local o = TCF:FaireOdds()
    self.line.text = o.legSince and (o.legSince .. " " .. o.featured) or o.line
  end
  return m
end

-- one Deal button, the free Reading's gift orb and the Deck Box's orb
local function buildDeal(v, p)
  local U = TCF.UI
  local Tip = U.Tip
  local d = CreateFrame("Frame", nil, p)
  d:SetPoint("TOPLEFT", 0, -270); d:SetSize(PW, 126)
  local function tooFew(n)
    local have = TCF:FaireState().tickets
    TCF:Print(string.format("That costs %s. You have %s.", tickets(n * F.TICKETS_PER_DRAW), C(have)), true)
  end
  d.glow = N.Glow(d, "BACKGROUND", 1, N.WARM, 0.5)
  d.glow:SetSize(380, 140); d.glow:SetPoint("CENTER", d, "TOPLEFT", 280, -46)
  local deal = N.Button(d, "", 276, 84, "amber", function()
    -- (a deal still turning over: the first click shows it to the end, so no deal starts over another)
    local r = TCF.FaireRevealFrame
    if r and r:IsShown() and r.mode ~= "haul" and not r.done then r:SkipToEnd(); return end
    local n = dealCount()
    if n < 1 then return tooFew(1) end
    TCF:FaireDraw(n)
  end)
  deal:SetPoint("TOP", d, "TOPLEFT", 280, -4)
  deal.label:ClearAllPoints(); deal.label:SetPoint("CENTER", 0, 15); deal.labelY = 15
  if deal.label.SetFont then deal.label:SetFont(N.TITLE_FONT, 25, "") end
  deal.sub = N.Text(deal, "plain", 12, "CENTER", { 0.36, 0.16, 0.06 })
  if deal.sub.SetFont then deal.sub:SetFont(N.FONT, 12, "") end
  deal.sub:SetPoint("CENTER", 8, -12)
  deal.ticket = N.Icon(deal:CreateTexture(nil, "OVERLAY"), "ticket"); deal.ticket:SetSize(24, 24)
  deal.ticket:SetPoint("RIGHT", deal.sub, "LEFT", -3, 0)
  deal.spark = deal:CreateTexture(nil, "OVERLAY", nil, 2); deal.spark:SetTexture(N.SPARK); deal.spark:SetBlendMode("ADD")
  deal.spark:SetSize(20, 20); deal.spark:SetPoint("CENTER", deal, "TOPRIGHT", -26, -14)
  d.deal = deal
  Tip(deal, function(tt)
    local n = dealCount()
    tt:AddLine("Deal", 1, 0.82, 0)
    tt:AddLine(string.format("Sayge deals as many cards as your tickets cover, %s each, up to %d a click. Every card is a single draw at the same odds, with the same pity and no hidden bonus, and every card also gives a Faire Token.",
      tickets(F.TICKETS_PER_DRAW), F.DEAL_MAX), 1, 1, 1, true)
    tt:AddLine(n > 0 and string.format("Now: %d %s for %s.", n, plural(n, "card", "cards"), tickets(n * F.TICKETS_PER_DRAW)) or "You need 10 tickets for a card.", 0.4, 1, 0.4, true)
    local all = floor(TCF:FaireState().tickets / F.TICKETS_PER_DRAW)
    if all > F.DEAL_MAX then
      tt:AddLine(string.format("Your tickets cover %s cards in all, %d a deal.", C(all), F.DEAL_MAX), 0.4, 1, 0.4, true)
    end
    tt:AddLine("The odds are on the ? beside Sayge's Promise.", 0.7, 0.7, 0.7, true)
  end)
  -- Sayge's free Reading: a glowing gift, only while it is ready
  -- (the two orbs are the same size, at the same height, so they mirror each other)
  local rd = N.Orb(d, 76, "rose", "gift", "Free Reading")
  rd:SetPoint("CENTER", d, "TOPLEFT", 74, -44)
  rd.rays = rd:CreateTexture(nil, "BACKGROUND", nil, 1); rd.rays:SetTexture(N.RAYS); rd.rays:SetBlendMode("ADD")
  rd.rays:SetVertexColor(1, 0.8, 0.9); rd.rays:SetSize(150, 150); rd.rays:SetPoint("CENTER"); rd.rays:SetAlpha(0.35)
  rd:SetScript("OnClick", function()
    local res, why = TCF:FaireReading()
    if not res and why == "done" then TCF:Print("Sayge reads your cards once a day. Come back tomorrow.", true) end
    TCF:PlaySound("click")
  end)
  Tip(rd, function(tt)
    tt:AddLine("Sayge's Reading", 1, 0.82, 0)
    tt:AddLine("Free once a day. Sayge lays three cards face down: pick one and it is yours, a normal card at the normal odds that counts toward Sayge's Promise. The other two are turned over in grey as \"Sayge also saw\". They were rolled at the same odds, never staged.", 1, 1, 1, true)
    tt:AddLine(TCF:FaireReadingReady() and "Ready today." or "Done for today. Sayge reads again after the daily reset.", 0.4, 1, 0.4)
  end)
  d.reading = rd
  -- a Darkmoon Deck Box: a teal orb with the count, only while one waits
  local bx = N.Orb(d, 76, "teal", "deckbox", "Open Deck Box")
  bx:SetPoint("CENTER", d, "TOPLEFT", 486, -44)
  bx.badge = N.Badge(bx, 22); bx.badge:SetPoint("CENTER", bx, "TOPRIGHT", -8, -8)
  level(bx.badge, bx, 3)
  bx:SetScript("OnClick", function()
    local res, why = TCF:FaireOpenDeckBox()
    if not res and why == "none" then TCF:Print("You have no Darkmoon Deck Box to open. The punch card's 6th stamp gives one, and a Guild Quartermaster sells one a week for Guild Marks.", true) end
    TCF:PlaySound("click")
  end)
  Tip(bx, function(tt)
    local o = TCF:FaireOdds("box")
    tt:AddLine("Darkmoon Deck Box", 1, 0.82, 0)
    tt:AddLine("One card that is always Epic or better. The punch card's 6th stamp gives one, and a Guild Quartermaster sells one a week for Guild Marks (Apprentice rank, once for your whole account). It counts toward Sayge's Promise like any other card.", 1, 1, 1, true)
    tt:AddLine(string.format("Now: Legendary %s, Epic %s.", pct(o.odds[5]), pct(o.odds[4])), 0.55, 0.8, 1)
    tt:AddLine(string.format("You have %d.", TCF:FaireState().deckBoxes), 0.4, 1, 0.4)
  end)
  d.box = bx
  -- (kept for older tests and callers: the old names of the one button)
  d.btn = { all = deal, reading = rd, box = bx }

  function d:Update()
    local f = TCF:FaireState()
    local n = dealCount()
    if n >= 1 then
      self.deal:SetText(string.format("Deal %d %s", n, plural(n, "card", "cards")))
      -- (more tickets than one deal takes, 100 cards at most: the button says it spends part of them)
      local capped = floor(f.tickets / F.TICKETS_PER_DRAW) > F.DEAL_MAX
      if capped then self.deal.sub:SetText(string.format("%s of %s tickets", C(n * F.TICKETS_PER_DRAW), C(f.tickets)))
      else self.deal.sub:SetText(string.format("%s tickets", C(n * F.TICKETS_PER_DRAW))) end
      if self.deal.label.SetFont then self.deal.label:SetFont(N.TITLE_FONT, 25, "") end
      self.deal.sub:SetTextColor(0.36, 0.16, 0.06)
      self.deal.ticket:SetDesaturated(false)
    else
      self.deal:SetText("10 tickets for a card")
      self.deal.sub:SetText(string.format("You have %s", C(f.tickets)))
      if self.deal.label.SetFont then self.deal.label:SetFont(N.TITLE_FONT, 18, "") end
      self.deal.sub:SetTextColor(0.27, 0.23, 0.31)
      self.deal.ticket:SetDesaturated(true)
    end
    enable(self.deal, n >= 1)
    self.deal.spark:SetShown(n >= 1)
    self.glow:SetShown(n >= 1)
    local ready = TCF:FaireReadingReady()
    self.reading:SetShown(ready)
    self.reading.on = ready
    local boxes = f.deckBoxes
    self.box:SetShown(boxes > 0)
    self.box.on = boxes > 0
    self.box.badge:SetCount(boxes)
  end
  return d
end

-- the class picker: your cats (the one you deal for is lit) and that cat's Dark Fortunes
local function buildPicker(v, p)
  local U = TCF.UI
  local Tip = U.Tip
  local pk = N.Plush(p, 336, 214, {})
  pk:SetPoint("TOPLEFT", 12, -4)
  pk.over = true   -- (it opens over the tent on purpose)
  level(pk, p, 40)
  pk:EnableMouse(true)
  pk:Hide()
  pk.title = N.Text(pk, "title", 17, "LEFT", N.GOLD); pk.title:SetPoint("TOPLEFT", 16, -12); pk.title:SetText("Deal for")
  pk.sub = N.Text(pk, "plain", 10, "LEFT", N.LAV); pk.sub:SetPoint("TOPLEFT", 16, -34); pk.sub:SetWidth(270)
  pk.sub:SetText("Gear, chests and Fortunes go to this cat.")
  pk.close = CreateFrame("Button", nil, pk); pk.close:SetSize(22, 22); pk.close:SetPoint("TOPRIGHT", -8, -8)
  N.Icon(pk.close:CreateTexture(nil, "ARTWORK"), "close"):SetAllPoints()
  pk.close:SetScript("OnClick", function() pk:Hide(); TCF:PlaySound("click") end)
  -- "Deal for": the cats you have, packed from the left (no gaps for cats you don't have)
  v.dealBtns = {}
  for i = #TCF.CLASSES, 1, -1 do
    local cl = TCF.CLASSES[i]
    local b = CreateFrame("Button", nil, pk)
    b:SetSize(28, 28)
    local t = b:CreateTexture(nil, "ARTWORK"); t:SetAllPoints(); TCF.SetClassIcon(t, cl.key)
    b.icon = t
    b.sel = N.Icon(b:CreateTexture(nil, "OVERLAY"), "ring"); b.sel:SetPoint("TOPLEFT", -5, 5); b.sel:SetPoint("BOTTOMRIGHT", 5, -5)
    b:SetHighlightTexture(N.GLOW, "ADD")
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
  -- Dark Fortunes for the chosen cat
  local fr = CreateFrame("Frame", nil, pk); fr:SetPoint("TOPLEFT", 0, -104); fr:SetSize(336, 96)
  fr.title = N.Text(fr, "bold", 12, "LEFT", N.GOLD); fr.title:SetPoint("TOPLEFT", 16, -2); fr.title:SetWidth(300)
  fr.btn = {}
  for i, fo in ipairs(F.FORTUNES) do
    local b = CreateFrame("Button", nil, fr); b:SetSize(28, 28); b:SetPoint("TOPLEFT", 16 + (i - 1) * 104, -24)
    b.icon = b:CreateTexture(nil, "ARTWORK"); b.icon:SetAllPoints(); b.icon:SetTexture(TCF.Icon(fo.icon))
    b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    b.txt = N.Text(fr, "plain", 10, "LEFT", N.CREAM); b.txt:SetPoint("LEFT", b, "RIGHT", 5, 0); b.txt:SetWidth(68)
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
      v:Update()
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
    end)
    fr.btn[i] = b
  end
  function fr:Update()
    local class = TCF:FaireDealFor()
    local cl = TCF.CLASS_BY_KEY[class]
    self.title:SetText(string.format("Dark Fortunes for your %s cat", cl and cl.name or ""))
    for _, b in ipairs(self.btn) do
      local left, bank = TCF:FaireFortuneLeft(b.kind, class), TCF:FaireFortuneBanked(b.kind, class)
      local bits = {}
      if left > 0 then bits[#bits + 1] = "|cff40ff40on " .. hm(left) .. "|r" end
      if bank > 0 then bits[#bits + 1] = hm(bank) .. " banked" end
      b.txt:SetText(#bits > 0 and table.concat(bits, "\n") or "|cff9a8ab0none banked|r")
      b.icon:SetDesaturated(left <= 0 and bank <= 0)
    end
  end
  pk.fortunes = fr

  function pk:Update()
    local deal = TCF:FaireDealFor()
    local x = 16
    for i = 1, #v.dealBtns do
      local b = v.dealBtns[i]
      local has = TCF.db.classData[b.class] ~= nil
      b:SetShown(has)
      if has then
        b:ClearAllPoints(); b:SetPoint("TOPLEFT", x, -58)
        x = x + 34
      end
      b.sel:SetShown(b.class == deal)
      b.icon:SetDesaturated(b.class ~= deal); b.icon:SetAlpha(b.class == deal and 1 or 0.7)
    end
    self.fortunes:Update()
  end
  return pk
end

local function buildTable(v, p)
  p.stage = buildStage(v, p)
  p.banner = buildStar(v, p)
  p.pity = buildPromise(v, p)
  p.draws = buildDeal(v, p)
  p.picker = buildPicker(v, p)
  p.fortunes = p.picker.fortunes
  v.picker = p.picker
  function v:TogglePicker()
    local pk = self.picker
    if pk:IsShown() then pk:Hide() else pk:Show(); pk:Update() end
  end
  function p:Update()
    self.stage:Update(); self.banner:Update(); self.pity:Update(); self.draws:Update()
    self.picker:Update()
    -- the Table has shown this fortnight's banner: the header button stops glowing for it
    local f = TCF:FaireState()
    local fn = TCF:FaireFortnight()
    if f.bannerSeen ~= fn then f.bannerSeen = fn; TCF:MarkDirty() end
  end
  -- what moves on the Table (the view's OnUpdate): the star prize's rays and glow, the lantern's and the
  -- crystal ball's glow, the lit lanterns, the gift's rays and the Deal button's glow
  function p:Animate(t)
    local b = self.banner
    if b.rays.SetRotation then b.rays:SetRotation(t * 0.25) end
    b.legGlow:SetAlpha(0.5 + 0.25 * sin(t * 2.4))
    b.sparkle:SetAlpha(0.5 + 0.5 * sin(t * 3.1))
    local st = self.stage
    st.lampGlow:SetAlpha(0.5 + 0.12 * sin(t * 4.3) + 0.06 * sin(t * 7.1))
    st.ballGlow:SetAlpha(0.45 + 0.2 * sin(t * 1.7))
    local m = self.pity
    for i, g in ipairs(m.glows) do g:SetAlpha(g.on and (0.55 + 0.2 * sin(t * 3 + i * 0.7)) or 0) end
    local d = self.draws
    if d.reading:IsShown() then
      if d.reading.rays.SetRotation then d.reading.rays:SetRotation(-t * 0.4) end
      d.reading.halo:SetAlpha(0.55 + 0.25 * sin(t * 2.6))
    end
    if d.glow:IsShown() then d.glow:SetAlpha(0.35 + 0.15 * sin(t * 2)) end
    d.deal.spark:SetAlpha(0.4 + 0.6 * math.abs(sin(t * 1.6)))
  end
  return p
end

---------------------------------------------------------------- Odds
local function buildOdds(v, p)
  local U = TCF.UI
  local Text, Tip = U.Text, U.Tip
  local title = Text(p, "GameFontNormal", "The odds of your next draw", "LEFT"); title:SetPoint("TOPLEFT", 14, -4)
  local note = Text(p, "GameFontDisableSmall", "the same numbers the deck rolls", "LEFT"); note:SetPoint("LEFT", title, "RIGHT", 8, -1)
  note:SetTextColor(N.LAV[1], N.LAV[2], N.LAV[3])   -- (lavender reads on the night panel, grey doesn't)
  local COLS = { { "Rarity", 14, 92 }, { "Next draw", 108, 64 }, { "Base", 174, 52 }, { "Long run", 228, 96 }, { "What it holds", 326, 222 } }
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
    -- (the rarity's colour, lightened so a purple Epic and a blue Rare read on their own rows, with an outline)
    N.Font(row.name, "bold", 13)
    local k = (r >= 2 and r <= 4) and 0.45 or 0
    row.name:SetTextColor(col[1] + (1 - col[1]) * k, col[2] + (1 - col[2]) * k, col[3] + (1 - col[3]) * k)
    row.now = Text(row, "GameFontHighlight", nil, "LEFT"); row.now:SetPoint("TOPLEFT", 98, -6); row.now:SetWidth(64)
    row.base = Text(row, "GameFontHighlightSmall", pct(F.BASE[r]), "LEFT"); row.base:SetPoint("TOPLEFT", 164, -8); row.base:SetWidth(52)
    row.long = Text(row, "GameFontHighlightSmall", string.format("%.1f%%", F.LONGRUN[r]), "LEFT"); row.long:SetPoint("TOPLEFT", 218, -8); row.long:SetWidth(96)
    if r == 5 then row.long:SetText(string.format("%.2f%%\n1 in %d draws", F.LONGRUN[5], F.LONGRUN_LEG_EVERY)) end
    row.holds = Text(row, "GameFontHighlightSmall", holdsText(r), "LEFT"); row.holds:SetPoint("TOPLEFT", 316, -4); row.holds:SetWidth(214)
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
  p.long:SetTextColor(N.LAV[1], N.LAV[2], N.LAV[3])
  for _, fs in ipairs({ p.line, p.long }) do if fs.SetJustifyV then fs:SetJustifyV("TOP") end end
  -- (1.9.1) the footnotes are tooltips now, on the title and on the line about the long run: how a deal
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
    self.rules.text = string.format("A deal of many cards is exactly that many single draws, with no hidden bonus. A Deck Box is always Epic or better: now Legendary %s, Epic %s. Each card in your Album shows its own chance in its tooltip.",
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

-- the Album page: the Collector Level, a row a deck (its medallion and level, its 8 cards, Professor Paleo's
-- raise on the right: "Raise to N" glowing while its Spares are ready, "Fill for N" with Lhara's Wild Cards,
-- "Turn in" for a full deck) and "Lately", the cards you drew last (See all opens the History)
local ALBUM_CARD, ALBUM_X, ALBUM_STEP = 22, 170, 25   -- the row's cards: 22 wide, from x 170, 25 apart
local ROW_H, ROW_Y, ROW_STEP = 58, -56, 66   -- (review: 66 apart, so the rows and Lately fill the page)

-- what a History result looks like on a small tile: its icon, and the card's numeral
local function resultIcon(res)
  local ic = "INV_Misc_QuestionMark"
  if res.k == "card" and F.CARD_BY_ID[res.id] then ic = F.CARD_BY_ID[res.id].icon
  elseif res.k == "prize" and F.PRIZE_BY_ID[res.id] then ic = F.PRIZE_BY_ID[res.id].icon
  elseif res.k == "gear" and TCF.GEAR and TCF.GEAR[res.id] then ic = TCF.GEAR[res.id].icon
  elseif res.k == "fortune" and F.FORTUNE_BY_KEY[res.id] then ic = F.FORTUNE_BY_KEY[res.id].icon
  elseif res.k == "chest" then ic = (TCF.CHEST_BY_KEY[F.PRIZE_CHEST] or {}).icon or ic
  elseif res.k == "coins" then ic = "INV_Misc_Coin_01"
  elseif res.k == "gold" then ic = "INV_Misc_Coin_02"
  elseif res.k == "tickets" then ic = TICKET end
  return ic
end
TCF.FaireResultIcon = resultIcon

local function buildAlbum(v, p)
  local U = TCF.UI
  local Tip = U.Tip
  -- the Collector Level
  local hd = N.Plush(p, 536, 46, { stitch = false })
  hd:SetPoint("TOPLEFT", 12, -4)
  p.headPanel = hd
  hd.moonGlow = N.Glow(hd, "BORDER", 1, { 1, 0.9, 0.63 }, 0.55)
  hd.moonGlow:SetSize(64, 64); hd.moonGlow:SetPoint("CENTER", hd, "LEFT", 30, 0)
  hd.moon = N.Icon(hd:CreateTexture(nil, "ARTWORK"), "moon"); hd.moon:SetSize(38, 38); hd.moon:SetPoint("CENTER", hd, "LEFT", 30, 0)
  hd.moonN = N.Text(hd, "bold", 13, "CENTER", N.BROWN)
  if hd.moonN.SetFont then hd.moonN:SetFont(N.FONT, 13, "") end
  hd.moonN:SetPoint("CENTER", hd.moon, "CENTER", 0, 0)
  p.clLabel = N.Text(hd, "title", 17, "LEFT", N.GOLD); p.clLabel:SetPoint("TOPLEFT", 58, -6)
  p.clBar = CreateFrame("StatusBar", nil, hd); p.clBar:SetSize(150, 9); p.clBar:SetPoint("TOPLEFT", 60, -30)
  p.clBar:SetStatusBarTexture("Interface\\TargetingFrame\\UI-StatusBar"); p.clBar:SetStatusBarColor(0.98, 0.67, 0.24)
  -- (review) the bar sits in a dark pill, as the Ticket Jar's does
  local cbg = CreateFrame("Frame", nil, hd); cbg:SetPoint("TOPLEFT", p.clBar, "TOPLEFT", -5, 4); cbg:SetPoint("BOTTOMRIGHT", p.clBar, "BOTTOMRIGHT", 5, -4)
  N.Pill(cbg, 160, 17)
  level(p.clBar, cbg, 1)
  p.clPill = cbg
  p.clNext = N.Text(hd, "plain", 10, "LEFT", N.LAV); p.clNext:SetPoint("LEFT", p.clBar, "RIGHT", 8, 0); p.clNext:SetWidth(104)
  if p.clNext.SetWordWrap then p.clNext:SetWordWrap(false) end
  p.clNone = N.Text(hd, "plain", 11, "LEFT", N.CREAM); p.clNone:SetPoint("LEFT", 58, -1); p.clNone:SetWidth(330)
  p.clNone:SetText("Turn in a full deck to Professor Paleo, then raise its level with Spares.")
  local clHot = CreateFrame("Frame", nil, hd); clHot:SetPoint("TOPLEFT", 4, -4); clHot:SetSize(316, 38); clHot:EnableMouse(true)
  Tip(clHot, collectorTip)
  p.clHot = clHot
  p.raiseAll = N.Button(hd, "Raise all", 76, 28, "amber", function() TCF:FaireRaiseAll() end, 12)
  p.raiseAll:SetPoint("RIGHT", hd, "RIGHT", -136, 0)
  Tip(p.raiseAll, function(tt)
    tt:AddLine("Raise all ready", 1, 0.82, 0)
    tt:AddLine("Professor Paleo raises every deck that has a Spare of all 8 cards, again and again while the Spares last, lowest level first. No Wild Cards are used.", 1, 1, 1, true)
    tt:AddLine("Each raise pays a Heroic Cache and Faire Tokens. TapCoins come with one raise of each deck a day.", 0.88, 0.66, 1, true)
  end)
  -- the Faire prizes and the Carnival set, as two little counts (their tooltip lists every prize)
  p.prizeText = N.Text(hd, "plain", 10, "RIGHT", { 1, 0.75, 0.86 }); p.prizeText:SetPoint("TOPRIGHT", -8, -9); p.prizeText:SetWidth(124)
  if p.prizeText.SetJustifyV then p.prizeText:SetJustifyV("TOP") end
  local list = {}
  for _, pz in ipairs(F.FEATURED) do if not pz.later then list[#list + 1] = pz end end
  for _, pz in ipairs(F.CARNIVAL) do list[#list + 1] = pz end
  p.prizeList = list
  local prHot = CreateFrame("Frame", nil, hd); prHot:SetPoint("TOPRIGHT", -4, -4); prHot:SetSize(128, 38); prHot:EnableMouse(true)
  Tip(prHot, function(tt)
    local f = TCF:FaireState()
    local bn = TCF:FaireBanner()
    tt:AddLine("Faire prizes", 1, 0.82, 0)
    tt:AddLine(string.format("The featured Legendaries in the game and the %d pieces of the Darkmoon Carnival set (all of them: the title \"%s\").", #F.CARNIVAL, F.CARNIVAL_TITLE), 1, 1, 1, true)
    for _, pz in ipairs(list) do
      local col = rcol(pz.rarity)
      local now = bn.legendary.id == pz.id or bn.epics[1].id == pz.id or bn.epics[2].id == pz.id
      tt:AddDoubleLine(pz.name .. (now and " (featured now)" or ""), f.prizes[pz.id] and "yours" or "", col[1], col[2], col[3], 0.4, 1, 0.4)
    end
  end)
  p.prizeHot = prHot
  p.head = p.clLabel   -- (older callers read the Album's head line)

  p.decks = {}
  for di, d in ipairs(F.DECKS) do
    local row = N.Plush(p, 536, ROW_H, { tint = { 0.92 + d.color[1] * 0.08, 0.9 + d.color[2] * 0.1, 0.92 + d.color[3] * 0.08 } })
    row:SetPoint("TOPLEFT", 12, ROW_Y - (di - 1) * ROW_STEP)
    -- the medallion: the deck's colour, its emblem, and the level on a little moon
    row.medGlow = N.Glow(row, "BORDER", 1, d.color, 0.45)
    row.medGlow:SetSize(64, 64); row.medGlow:SetPoint("CENTER", row, "LEFT", 32, 0)
    local med = N.Icon(row:CreateTexture(nil, "ARTWORK", nil, 0), "dot"); med:SetSize(42, 42); med:SetPoint("CENTER", row, "LEFT", 32, 0)
    med:SetVertexColor(d.color[1], d.color[2], d.color[3])
    local medRing = N.Icon(row:CreateTexture(nil, "ARTWORK", nil, 2), "ring"); medRing:SetSize(46, 46); medRing:SetPoint("CENTER", med, "CENTER")
    medRing:SetVertexColor(0.13, 0.07, 0.2)
    local em = row:CreateTexture(nil, "ARTWORK", nil, 1); em:SetSize(26, 26); em:SetPoint("CENTER", med, "CENTER"); em:SetTexture(TCF.Icon(d.emblem))
    em:SetTexCoord(0.1, 0.9, 0.1, 0.9)
    local badge = CreateFrame("Frame", nil, row); badge:SetSize(22, 22); badge:SetPoint("CENTER", med, "BOTTOMRIGHT", -6, 5)
    level(badge, row, 3)
    badge.moon = N.Icon(badge:CreateTexture(nil, "ARTWORK"), "moon"); badge.moon:SetAllPoints()
    badge.text = N.Text(badge, "bold", 10, "CENTER", N.BROWN)
    if badge.text.SetFont then badge.text:SetFont(N.FONT, 10, "") end
    badge.text:SetPoint("CENTER", 0, 0)
    row.badge = badge
    row.name = N.Text(row, "title", 16, "LEFT", { 0.62 + d.color[1] * 0.38, 0.62 + d.color[2] * 0.38, 0.62 + d.color[3] * 0.38 })
    row.name:SetPoint("TOPLEFT", 62, -6); row.name:SetText(d.name)
    row.edition = N.Text(row, "plain", 11, "LEFT", N.CREAM); row.edition:SetPoint("TOPLEFT", 62, -26); row.edition:SetWidth(104)
    if row.edition.SetWordWrap then row.edition:SetWordWrap(false) end
    row.count = N.Text(row, "plain", 10, "LEFT", N.LAV); row.count:SetPoint("TOPLEFT", 62, -40); row.count:SetWidth(104)
    if row.count.SetWordWrap then row.count:SetWordWrap(false) end
    row.cards, row.dots = {}, {}
    local h = floor(ALBUM_CARD * 1.5 + 0.5)
    for ci, card in ipairs(d.cards) do
      local mc = MiniCard(row, v, ALBUM_CARD)
      mc.noCount = true
      -- (anchored by its centre, so the raise moment's flip turns it on the spot)
      mc.cx, mc.cy = ALBUM_X + (ci - 1) * ALBUM_STEP + ALBUM_CARD / 2, -ROW_H / 2 + 1
      mc:SetPoint("CENTER", row, "TOPLEFT", mc.cx, mc.cy)
      mc.card = card
      Tip(mc, function(tt, s) cardTip(tt, s) end)
      row.cards[ci] = mc
      -- the Spare's glow behind a card whose Spare is ready for the next raise
      local dot = N.Glow(row, "BORDER", 2, N.WARM, 0.55)
      dot:SetSize(36, 46); dot:SetPoint("CENTER", mc, "CENTER")
      dot.on = false
      row.dots[ci] = dot
    end
    -- the glow behind the button while the deck's Spares can raise it (moved by the view's OnUpdate)
    row.glow = N.Glow(row, "BORDER", 3, N.WARM, 0.5)
    row.glow:Hide()
    row.btn = N.Button(row, "Turn in", 132, 30, "amber", function()
      if TCF:FaireCanTurnIn(d.key) then TCF:FaireTurnIn(d.key)
      elseif TCF:FaireDeckLevel(d.key) > 0 then TCF:FaireOpenRaise(d.key) end
    end, 13)
    row.btn:SetPoint("CENTER", row, "TOPLEFT", 458, -ROW_H / 2 + 1)
    row.glow:SetPoint("TOPLEFT", row.btn, "TOPLEFT", -22, 16); row.glow:SetPoint("BOTTOMRIGHT", row.btn, "BOTTOMRIGHT", 22, -16)
    -- "Fill for N": the Wild Cards' cost, with the token
    row.fill = N.Button(row, "", 124, 24, "plum", function() TCF:FaireOpenRaise(d.key) end, 11)
    row.fill:SetPoint("CENTER", row, "TOPLEFT", 458, -38)
    row.fill.token = N.Icon(row.fill:CreateTexture(nil, "OVERLAY"), "token"); row.fill.token:SetSize(18, 18)
    row.fill.token:SetPoint("LEFT", 6, 2)
    row.fill.label:ClearAllPoints(); row.fill.label:SetPoint("CENTER", 8, 2); row.fill.labelX, row.fill.labelY = 8, 2
    -- the line over Fill, or the line alone (a deck not yet full, an Eternal deck)
    row.status = N.Text(row, "plain", 11, "CENTER", N.CREAM); row.status:SetPoint("CENTER", row, "TOPLEFT", 458, -14); row.status:SetWidth(146)
    if row.status.SetWordWrap then row.status:SetWordWrap(false) end
    -- the raise moment: a gold word that rises from the badge
    row.float = N.Text(row, "bold", 13, "LEFT", N.GOLD); row.float:SetPoint("LEFT", badge, "RIGHT", 4, 0); row.float:Hide()
    row.flipT = -1
    Tip(row.btn, function(tt) deckTip(tt, d) end)
    Tip(row.fill, function(tt) deckTip(tt, d) end)
    local hot = CreateFrame("Frame", nil, row); hot:SetPoint("TOPLEFT", 4, -4); hot:SetSize(160, 50); hot:EnableMouse(true)
    Tip(hot, function(tt) deckTip(tt, d) end)
    row.deck = d
    p.decks[di] = row
  end

  -- Lately: the last cards, newest first; See all opens the History
  local la = N.Plush(p, 536, 60, { stitch = false, tint = { 0.68, 0.6, 0.78 } })
  la:SetPoint("TOPLEFT", 12, ROW_Y - 4 * ROW_STEP)
  p.lately = la
  la.title = N.Text(la, "title", 16, "LEFT", N.GOLD); la.title:SetPoint("TOPLEFT", 14, -9); la.title:SetText("Lately")
  la.all = CreateFrame("Button", nil, la); la.all:SetSize(58, 18); la.all:SetPoint("TOPLEFT", 12, -32)
  la.all.t = N.Text(la.all, "bold", 11, "LEFT", { 0.6, 0.83, 1 }); la.all.t:SetPoint("LEFT", 2, 0); la.all.t:SetText("See all")
  la.all:SetScript("OnClick", function() v:SetView("history"); TCF:PlaySound("click") end)
  Tip(la.all, function(tt)
    tt:AddLine("Your cards", 1, 0.82, 0)
    tt:AddLine("Your last 100 cards from Sayge's deck, newest first, with your draws, Legendaries and tickets in all.", 1, 1, 1, true)
  end)
  la.empty = N.Text(la, "plain", 11, "LEFT", N.LAV); la.empty:SetPoint("LEFT", 84, 0); la.empty:SetWidth(440)
  la.empty:SetText("Nothing drawn yet. Your newest cards show here.")
  la.tiles = {}
  for i = 1, LATELY do
    -- (review) a rounded tile in the card's rarity colour, its picture, and its rank under it
    local b = CreateFrame("Button", nil, la); b:SetSize(32, 42); b:SetPoint("TOPLEFT", 84 + (i - 1) * 37.5, -9)
    b.edge = N.Tex(b, "ARTWORK", 0, "n_tile"); b.edge:SetAllPoints()
    b.bg = N.Tex(b, "ARTWORK", 1, "n_tile"); b.bg:SetPoint("TOPLEFT", 3, -3); b.bg:SetPoint("BOTTOMRIGHT", -3, 3)
    b.icon = b:CreateTexture(nil, "ARTWORK", nil, 2); b.icon:SetSize(20, 20); b.icon:SetPoint("TOP", 0, -6); b.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    b.num = N.Text(b, "bold", 9, "CENTER", N.CREAM); b.num:SetPoint("BOTTOM", 0, 4)
    b.glow = N.Glow(la, "BORDER", 1, GOLD, 0.6); b.glow:SetSize(52, 60); b.glow:SetPoint("CENTER", b, "CENTER")
    Tip(b, function(tt)
      local res = b.res
      if not res then return end
      local col = rcol(tonumber(res.r) or 1)
      local ok, it = pcall(TCF.FaireResultText, TCF, res)
      tt:AddLine(ok and it or "?", col[1], col[2], col[3], true)
      tt:AddLine(ago(res.t), 0.7, 0.7, 0.7)
    end)
    la.tiles[i] = b
  end
  function la:Update()
    local h = TCF:FaireState().history
    for i, b in ipairs(self.tiles) do
      local res = h[#h - i + 1]
      b.res = res
      if res then
        b:Show()
        local r = tonumber(res.r) or 1
        local col = rcol(r)
        b.edge:SetVertexColor(col[1], col[2], col[3])
        b.bg:SetVertexColor(col[1] * 0.4 + 0.14, col[2] * 0.4 + 0.08, col[3] * 0.4 + 0.22)
        b.icon:SetTexture(TCF.Icon(resultIcon(res)))
        local card = res.k == "card" and F.CARD_BY_ID[res.id]
        b.num:SetText(card and card.numeral or "")
        b.glow:SetShown(r >= 4)
        if r >= 4 then b.glow:SetVertexColor(col[1], col[2], col[3]) end
      else
        b:Hide(); b.glow:Hide()
      end
    end
    self.empty:SetShown(#h == 0)
  end

  -- Professor Paleo's raise dialog (UI_FaireLevels.lua)
  if TCF.UI.FaireRaiseDialog then p.dialog = TCF.UI.FaireRaiseDialog(v, p) end

  function p:Update()
    local f = TCF:FaireState()
    local cl = TCF:FaireCollectorLevel()
    local anyReady = false
    local tokens = f.tokens
    for _, row in ipairs(self.decks) do
      local d = row.deck
      local lv = TCF:FaireDeckLevel(d.key)
      for _, mc in ipairs(row.cards) do mc:Set(mc.card, f.album[mc.card.id] or 0, f.spares[mc.card.id] or 0, lv >= 2) end
      local n, g = TCF:FaireDeckCount(d.key), TCF:FaireDeckCount(d.key, true)
      local can = TCF:FaireCanTurnIn(d.key)
      row.ready = false
      row.fill:Hide()
      row.btn:Show()
      for _, dot in ipairs(row.dots) do dot.on = false; dot:Hide() end
      if lv > 0 then
        local need = TCF:FaireRaiseNeeds(d.key)
        local ed = TCF.FaireEdition(lv)
        row.badge:Show()
        row.badge.text:SetText(string.format("%d", lv))
        -- (the moon grows with the digits, so the number stays inside it)
        local bs = lv >= 100 and 32 or (lv >= 10 and 27 or 22)
        row.badge:SetSize(bs, bs)
        row.edition:SetText(string.format("Level %d%s", lv, ed and ("|cffffd278, " .. ed.name .. "|r") or ""))
        for i, mc in ipairs(row.cards) do
          local ok = (f.spares[mc.card.id] or 0) >= 1
          mc:SetAlpha((ok or need.eternal) and 1 or 0.55)
          local dot = row.dots[i]
          dot.on = ok and not need.eternal
          dot:SetShown(dot.on)
        end
        if need.eternal then
          row.count:SetText("|cffbfe6ffThe final edition|r")
          row.btn:SetText("Eternal"); enable(row.btn, false)
          row.status:SetText("")
        else
          local to = lv + 1 >= F.LEVEL_MAX and "Eternal" or tostring(lv + 1)
          row.count:SetText(string.format("%s%d of %d spares|r", need.ready and "|cffffd278" or "", need.spares, #d.cards))
          if need.ready then
            row.btn:SetText("Raise to " .. to); enable(row.btn, true)
            row.status:SetText("")
          else
            local m = #need.missing
            row.btn:Hide()
            row.status:SetText(string.format("%d %s short", m, plural(m, "spare", "spares")))
            row.fill:Show()
            row.fill:SetText(string.format("Fill for %s%s|r", need.afford and "" or "|cffff8080", C(need.cost)))
            enable(row.fill, true)
          end
          row.ready = need.ready
        end
      else
        row.badge:Hide()
        for _, mc in ipairs(row.cards) do mc:SetAlpha(1) end
        row.edition:SetText(string.format("%d of %d cards", n, #d.cards))
        row.count:SetText(string.format("|cffffd278Gilded %d of %d|r", g, #d.cards))
        if can then
          row.btn:SetText("Turn in"); enable(row.btn, true)
          row.status:SetText("")
        else
          row.btn:Hide()
          row.status:SetText(string.format("%d to go", #d.cards - n))
        end
        row.ready = can
      end
      row.status:ClearAllPoints()
      row.status:SetPoint("CENTER", row, "TOPLEFT", 458, row.fill:IsShown() and -15 or -ROW_H / 2 + 1)
      row.glow:SetShown(row.ready)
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
    self.clLabel:SetShown(turned); self.clBar:SetShown(turned); self.clNext:SetShown(turned); self.clPill:SetShown(turned)
    self.raiseAll:SetShown(turned and anyReady)
    self.headPanel.moonN:SetText(string.format("%d", cl))
    if turned then
      self.clLabel:SetText("Collector Level " .. cl)
      -- (the titles are all at a Deck Box's level, so the next Deck Box is the next thing to come)
      local box, tAt = TCF:FaireCollectorNext(cl)
      if box then
        self.clBar:SetMinMaxValues(box - F.COLLECTOR_BOX_EVERY, box); self.clBar:SetValue(cl)
        self.clNext:SetText(string.format(tAt == box and "Box and title at %d" or "Deck Box at %d", box))
      else
        self.clBar:SetMinMaxValues(0, 1); self.clBar:SetValue(1)
        self.clNext:SetText("|cffbfe6ffEvery deck Eternal|r")
      end
      enable(self.raiseAll, anyReady)
    end
    local owned, carn = 0, 0
    for _, pz in ipairs(self.prizeList) do
      if f.prizes[pz.id] then owned = owned + 1; if pz.rarity == 4 then carn = carn + 1 end end
    end
    self.prizeText:SetText(string.format("Prizes %d of %d\n|cffc8aaffCarnival set %d of %d|r", owned, #self.prizeList, carn, #F.CARNIVAL))
    self.lately:Update()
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

  -- what moves on the Album (the view's OnUpdate, only while it shows): a ready row's glow, the ready Spares'
  -- glow, and the raise moment, the row's cards flipping one after another to their new frames and "Level N"
  -- rising
  local FLIP, LAG, FLOAT = 0.32, 0.06, 1.3
  function p:Animate(t, e)
    for _, row in ipairs(self.decks) do
      if row.ready then row.glow:SetAlpha(0.3 + 0.35 * (0.5 + 0.5 * sin(t * 3.2))) end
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
  p.note:SetTextColor(N.LAV[1], N.LAV[2], N.LAV[3])   -- (lavender: grey doesn't read on the night panel)
  p.note:SetPoint("TOPLEFT", 14, -21); p.note:SetWidth(530)

  -- Spares
  local sp = N.Plush(p, 536, 44, { stitch = false, tint = { 0.75, 0.68, 0.84 } }); sp:SetPoint("TOPLEFT", 12, -36)
  p.spText = Text(sp, "GameFontHighlightSmall", nil, "LEFT"); p.spText:SetPoint("LEFT", 12, 0); p.spText:SetWidth(266)
  p.sellAll = N.Button(sp, "Trade all", 90, 26, "plum", function()
    local t, n = TCF:FaireSpareValue(0)
    if n < 1 then return end
    confirm(string.format("Trade all %s %s to Lhara for %s Faire Tokens?", C(n), plural(n, "Spare", "Spares"), C(t)), function() TCF:FaireSellSpares(nil, nil, 0) end)
  end)
  -- (1.9.1) "keep what raises use": one Spare of each card whose deck Professor Paleo can still raise, and every
  -- full set a deck has (FaireLevels.lua, TCF.FaireRaiseKeep)
  p.sellKeep = N.Button(sp, "Keep for raises", 140, 26, "plum", function()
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
  p.pageText:SetTextColor(N.LAV[1], N.LAV[2], N.LAV[3])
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
  p.noneMissing:SetTextColor(N.LAV[1], N.LAV[2], N.LAV[3])
  p.noneMissing:SetPoint("TOPLEFT", 26, -112); p.noneMissing:SetWidth(510)

  -- featured prizes you missed
  local pt = Text(p, "GameFontNormalSmall", "Featured prizes you missed", "LEFT"); pt:SetPoint("TOPLEFT", 14, -248)
  p.pastPage = 1
  p.pastPageText = Text(p, "GameFontDisableSmall", nil, "RIGHT"); p.pastPageText:SetPoint("TOPRIGHT", -70, -249)
  p.pastPageText:SetTextColor(N.LAV[1], N.LAV[2], N.LAV[3])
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
  p.nonePast:SetTextColor(N.LAV[1], N.LAV[2], N.LAV[3])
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
    self.head:SetText(string.format("%s |cffffffff%s|r Faire Tokens to spend", icon(TOKEN), C(f.tokens)))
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
  p.prev = N.Button(p, "<", 36, 24, "plum", function() p.page = max(1, p.page - 1); p:Update() end); p.prev:SetPoint("RIGHT", p.pageText, "LEFT", -10, 0)
  p.nextB = N.Button(p, ">", 36, 24, "plum", function() p.page = p.page + 1; p:Update() end); p.nextB:SetPoint("LEFT", p.pageText, "RIGHT", 10, 0)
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

-- what waits on each page, for the bottom bar's badges: the Table (Sayge's Reading, Deck Boxes), the Booth
-- (a Ripe or Golden coffer), the Album (a deck Professor Paleo can take or raise with its Spares alone)
local badgeCounts = { table = 0, booth = 0, album = 0 }
function TCF:FaireBadges()
  local f = self:FaireState()
  badgeCounts.table = f.deckBoxes + (self:FaireReadingReady() and 1 or 0)
  local c, g = self:FaireCoffer()
  badgeCounts.booth = (c and g >= 2) and 1 or 0
  local n = 0
  for _, d in ipairs(F.DECKS) do
    if self:FaireCanTurnIn(d.key) or self:FaireRaiseReady(d.key) then n = n + 1 end
  end
  badgeCounts.album = n
  return badgeCounts
end

-- the bottom bar: Sayge's Table, the Ticket Booth and the Album, each with its badge
local function buildNav(v)
  local U = TCF.UI
  local nav = N.Plush(v, 552, 48, { tint = { 0.8, 0.72, 0.88 } })
  nav:SetPoint("BOTTOMLEFT", 4, 3)
  level(nav, v, 4)
  v.nav = nav
  v.tabs = {}
  local tw = 548 / #TABS
  for i, key in ipairs(TABS) do
    local b = CreateFrame("Button", nil, nav)
    b:SetSize(tw - 8, 34); b:SetPoint("LEFT", 2 + (i - 1) * tw + 4, 1)
    b.lit = N.Pill(b, tw - 8, 34)
    b.lit:SetLit(true)
    b.halo = N.Glow(b, "BACKGROUND", 0, N.WARM, 0.35)
    b.halo:SetPoint("TOPLEFT", -10, 8); b.halo:SetPoint("BOTTOMRIGHT", 10, -8)
    b.icon = N.Icon(b:CreateTexture(nil, "ARTWORK"), VIEW_ICON[key]); b.icon:SetSize(26, 26)
    b.label = N.Text(b, "bold", 14, "LEFT", N.LAV)
    b.label:SetText(VIEW_NAME[key])
    b.icon:SetPoint("RIGHT", b.label, "LEFT", -5, 0)
    b.label:SetPoint("CENTER", 14, 0)
    b.badge = N.Badge(b, 20); b.badge:SetPoint("CENTER", b, "TOPRIGHT", -14, -2)
    level(b.badge, b, 3)
    b:SetHighlightTexture(N.GLOW, "ADD")
    local hl = b.GetHighlightTexture and b:GetHighlightTexture()
    if hl then hl:SetAlpha(0.15) end
    b:SetScript("OnClick", function() v:SetView(key); TCF:PlaySound("click") end)
    U.Tip(b, function(tt) tt:AddLine(VIEW_NAME[key], 1, 0.82, 0); tt:AddLine(VIEW_TIP[key], 1, 1, 1, true) end)
    b.key = key
    v.tabs[i] = b
  end
  function nav:Update(compact)
    local counts = TCF:FaireBadges()
    for _, b in ipairs(v.tabs) do
      local on = b.key == v.tab
      b.lit:SetShown(on); b.halo:SetShown(on)
      b.label:SetText(compact and VIEW_SHORT[b.key] or VIEW_NAME[b.key])
      local c = on and N.GOLD or N.LAV
      b.label:SetTextColor(c[1], c[2], c[3])
      b.icon:SetSize(on and 28 or 24, on and 28 or 24)
      b.badge:SetCount(on and 0 or counts[b.key])
      if on then b:LockHighlight() else b:UnlockHighlight() end
    end
  end
  return nav
end

-- a popup over the page and its bottom bar: a plush panel with a wooden sign and a close button; its content
-- is laid out on the page's own 560 wide grid, as the pages were
local function buildPopup(v, key)
  local pp = N.Plush(v, 552, PH - TOP - 2, { tint = { 0.86, 0.8, 0.94 } })
  pp:SetPoint("TOPLEFT", 4, -TOP + 2)
  level(pp, v, 30)
  pp:EnableMouse(true)
  pp.sign = N.Sign(pp, VIEW_NAME[key], 176)
  pp.sign:SetPoint("TOP", 0, 6)
  pp.close = CreateFrame("Button", nil, pp); pp.close:SetSize(26, 26); pp.close:SetPoint("TOPRIGHT", -10, -8)
  N.Icon(pp.close:CreateTexture(nil, "ARTWORK"), "close"):SetAllPoints()
  pp.close:SetHighlightTexture(N.GLOW, "ADD")
  pp.close:SetScript("OnClick", function() v:SetView(POPUP_OF[key]); TCF:PlaySound("click") end)
  TCF.UI.Tip(pp.close, function(tt) tt:AddLine("Close", 1, 0.82, 0); tt:AddLine("Back to " .. VIEW_NAME[POPUP_OF[key]] .. ".", 1, 1, 1, true) end)
  local p = CreateFrame("Frame", nil, pp)
  p:SetPoint("TOPLEFT", v, "TOPLEFT", 0, -TOP - 38); p:SetPoint("BOTTOMRIGHT", v, "BOTTOMRIGHT", 0, 6)
  level(p, pp, 1)
  pp.content = p
  return pp, p
end

-- the Faire side: on the Quests page, the whole page (the switch sits over its top left: qp the Quests page)
function TCF.UI.FaireView(qp, win)
  local v = CreateFrame("Frame", nil, qp)
  v:SetPoint("TOPLEFT", 0, 0); v:SetPoint("BOTTOMRIGHT", 0, 0)
  level(v, qp, 40)
  v:EnableMouse(true)
  v.minis, v.pages, v.t = {}, {}, 0
  buildTop(v, win)
  buildNav(v)
  v.popups = {}
  for _, key in ipairs(VIEWS) do
    local p
    if POPUP_OF[key] then
      local pp
      pp, p = buildPopup(v, key)
      BUILD[key](v, p, win)
      -- the page is the popup's content; the popup shows and hides with it
      p.popup = pp
      pp:Hide(); p:Hide()
      v.popups[key] = pp
      v.pages[key] = p
    else
      p = CreateFrame("Frame", nil, v)
      p:SetPoint("TOPLEFT", 0, -TOP); p:SetPoint("BOTTOMRIGHT", 0, NAV_H)
      level(p, v, 2)
      BUILD[key](v, p, win)
      p:Hide()
      v.pages[key] = p
    end
  end
  v.view, v.tab = savedView(), savedView()

  function v:SetView(key)
    if not self.pages[key] then key = DEFAULT_VIEW end
    local tab = POPUP_OF[key] or key
    -- (1.9.1) leaving the Album ends a raise moment, so it never waits half flipped
    if tab ~= "album" and self.pages.album and self.pages.album.EndMoment then self.pages.album:EndMoment() end
    self.view, self.tab = key, tab
    if TCF.db and TCF.db.ui then TCF.db.ui.faireView = tab ~= DEFAULT_VIEW and tab or nil end
    for k, p in pairs(self.pages) do
      local on = k == tab or k == key
      p:SetShown(on)
      if p.popup then p.popup:SetShown(on) end
    end
    if self.picker and self.picker:IsShown() then self.picker:Hide() end
    -- a popup covers the bottom bar (its close button goes back to the page)
    self.nav:SetShown(key == tab)
    self:Update()
  end

  function v:Update()
    if not self:IsShown() then return end
    self:UpdateTop()
    local compact = win.IsCompact and win:IsCompact() or false
    self.nav:Update(compact)
    local p = self.pages[self.tab]
    if p and p.Update then p:Update() end
    if self.view ~= self.tab then
      local pp = self.pages[self.view]
      if pp and pp.Update then pp:Update() end
    end
    if win.faireButton then win.faireButton:Update() end
  end

  -- what moves (only while the view is shown): the lights' twinkle, the Table's lanterns, rays and glows,
  -- the Album's glows and raise moment, and the Gilded cards' foil
  v:SetScript("OnUpdate", function(self, e)
    local t = self.t + e
    self.t = t
    self.twinkle:SetAlpha(0.18 + 0.14 * sin(t * 1.9) + 0.08 * sin(t * 5.3))
    if self.tab == "table" then self.pages.table:Animate(t) end
    if self.tab == "album" then self.pages.album:Animate(t, e) end
    shimmer(self.minis, t)
  end)
  v:Hide()
  return v
end

---------------------------------------------------------------- the header button and the switch
-- The ticket in the window's header: your Prize Tickets, a glow once 50 are ready (5 cards) or
-- when a new banner arrives that the Table hasn't shown. No sounds and no popups.
local function needsGlow()
  local f = TCF:FaireState()
  return f.tickets >= F.SPREAD * F.TICKETS_PER_DRAW or TCF:FaireBannerNew()
end
TCF.FaireHeaderGlow = needsGlow

-- (1.9.1) what waits at the Faire, for the switch's glow: a Deck Box, a Ripe or Golden coffer, Sayge's
-- free Reading, 50 tickets or more (5 cards), a banner the Table hasn't shown, or a deck Professor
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
    list[#list + 1] = string.format("%d Darkmoon Deck %s to open at Sayge's Table", f.deckBoxes, plural(f.deckBoxes, "Box", "Boxes"))
  end
  local c, g = self:FaireCoffer()
  if c and g >= 2 then list[#list + 1] = string.format("Yebb's coffer is %s, ready to open at the Ticket Booth", F.COFFER_GRADES[g].name) end
  if self:FaireReadingReady() then list[#list + 1] = "Sayge's free Reading for today" end
  if f.tickets >= F.SPREAD * F.TICKETS_PER_DRAW then
    list[#list + 1] = string.format("%s, enough to deal %d cards", tickets(f.tickets), dealCount())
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
    tt:AddLine("Click to open the Faire: Sayge's Table, the Ticket Booth and your Album.", 0, 1, 0, true)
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

-- (1.9.1) the switch at the top of the Quests tab, on both sides: a toggle pill, "Quests" (with a badge for the
-- quests ready to hand in) and "Darkmoon Faire". The side you are on is lit; the Faire half glows while
-- something waits there (TCF:FaireWaiting).
local SW = { W = 238, H = 26, Q = 88 }
local WHITE = { 1, 1, 1 }
function TCF.UI.FaireSwitch(qp, win)
  local U = TCF.UI
  local sw = CreateFrame("Frame", nil, qp)
  sw:SetSize(SW.W, SW.H)
  sw:SetPoint("TOPLEFT", 12, -15)   -- (under the string lights, the same place on both sides)
  level(sw, qp, 45)
  sw.pill = N.Pill(sw, SW.W, SW.H, "BACKGROUND", 0)
  local function half(key, x, w, label, onClick)
    local h = CreateFrame("Button", nil, sw)
    h:SetSize(w, SW.H - 4); h:SetPoint("TOPLEFT", x, -2)
    h.lamp = N.Pill(h, w, SW.H - 4, "BORDER")
    h.lamp:SetLit(true)
    h.label = N.Text(h, "bold", 13, "CENTER", N.LAV); h.label:SetPoint("CENTER", 0, 0)
    h.label:SetText(label)
    h:SetHighlightTexture(N.GLOW, "ADD")
    local hl = h.GetHighlightTexture and h:GetHighlightTexture()
    if hl then hl:SetAlpha(0.15) end
    h.key, h.name = key, label
    h:SetScript("OnClick", function() onClick(); TCF:PlaySound("click") end)
    return h
  end
  sw.quests = half("quests", 2, SW.Q, "Quests", function() TCF:HideFaire() end)
  sw.faire = half("faire", SW.Q + 2, SW.W - SW.Q - 4, "Darkmoon Faire", function() TCF:ShowFaire() end)
  sw.quests.badge = N.Badge(sw.quests, 18); sw.quests.badge:SetPoint("CENTER", sw.quests, "TOPRIGHT", -6, -3)
  level(sw.quests.badge, sw.quests, 3)
  -- the Faire half's glow sits behind it, on the switch: a soft gold halo that pulses while something waits
  local fh = sw.faire
  fh.glow = N.Glow(sw, "BACKGROUND", 0, GOLD, 0)
  fh.glow:SetPoint("TOPLEFT", fh, "TOPLEFT", -14, 12); fh.glow:SetPoint("BOTTOMRIGHT", fh, "BOTTOMRIGHT", 14, -12)
  fh.glow:Hide()
  fh.gt = 0
  fh:SetScript("OnUpdate", function(h, e)
    if not h.glowing then return end
    h.gt = h.gt + e
    h.glow:SetAlpha(0.35 + 0.35 * (0.5 + 0.5 * sin(h.gt * 3.2)))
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
      h.lamp:SetShown(lit)
      local warm = lit or (g and h.key == "faire")
      local c = lit and WHITE or warm and N.GOLD or N.LAV
      h.label:SetTextColor(c[1], c[2], c[3])
      h.lit = lit
    end
    local ready = TCF:QuestsReady()
    self.quests.badge:SetCount(on and 0 or ready)
    -- (1.9.1 review) the word steps a little left while the badge shows, so the badge sits clear of its last letter
    local b = (not on) and ready > 0
    if self.quests.badgeOn ~= b then
      self.quests.badgeOn = b
      self.quests.label:ClearAllPoints(); self.quests.label:SetPoint("CENTER", b and -6 or 0, 0)
    end
    self.quests.ready = ready
    self.faire.glowing = g
    self.faire.glow:SetShown(g)
  end
  if TCF.skinActive and TCF.skinActive.FaireSwitch then TCF.skinActive.FaireSwitch(sw) end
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
