-- TapCatForever: the Faire reveal (1.8.0). Every card from Sayge's Darkmoon Deck is turned over here, and
-- "Open all" in the Treasure Bag plays its Haul here too. Everything shown is already saved and given
-- (Faire.lua's FaireDraw, TreasureBag.lua's OpenAllChests); the reveal only shows it, so a click skips to
-- the end at any point and closing early loses nothing.
--   single   one card (2.2 s, a Legendary 3.4 s): a shuffle, the deal, the tell (a glow behind the face
--            down card that climbs to its true rarity and never higher), for a Legendary the hold (the
--            screen dims, the card shakes, rays turn), then the flip and the landing. The card waits for a
--            click to turn over, and turns itself after 4 seconds.
--   spread   a deal of 2 to 15 cards: the cards fan out, every tell lights at once, the best card is placed
--            last, large in the middle, with the rest in an arc under it (1.9.1); the others flip a quarter
--            second apart and the best gets the full tell when it's Epic or better, then one Collect button.
--   grid     a deal of 16 to 100 cards: small cards turn in a diagonal wave. Rares tick, the wave
--            pauses on an Epic, Legendaries stay face down glowing gold and get the full flip after it.
--   haul     "Open all" for chests: the same wave with the chests' icons; the best item then goes to the
--            loot box (with Equip). Over 100 results the best 100 get cards and five tally jars count the
--            rest.
--   reading  Sayge's Reading: pick one of three face-down cards. It's yours; the other two turn over in
--            grey as "Sayge also saw".
-- Built once and reused: a pool of 100 cards plus the big card, one OnUpdate that runs only while the
-- reveal is up, and nothing made while it plays. Quick reveals (Settings: "Full reveals" off, the same
-- setting as the chest reel) turn everything over at once and keep a 1 second glow for Legendaries.
-- TCF.FaireBurst (the coin and sparkle bursts) lives here too; the Casino uses it.
local ADDON, TCF = ...
local floor, min, max, abs = math.floor, math.min, math.max, math.abs
local sin, cos, pi, random = math.sin, math.cos, math.pi, math.random

local ART = TCF.ART_PATH .. "faire\\"
local CART = TCF.ART_PATH .. "casino\\"
local F = TCF.FAIRE
local V = 0.75            -- every card texture holds its card in the top three quarters

-- how long each moment lasts, in seconds (tools/tests/test_faire_reveal.py reads these)
local T = {
  shuffle = 0.5, deal = 0.3, tell = 0.5, hold = 1.2, wait = 4, flip = 0.35, land = 0.25,
  fanGap = 0.12, fanMove = 0.3, spreadGap = 0.25,
  lay = 0.25, wave = 0.025, tileFlip = 0.18, epicPause = 0.4, linger = 0.6, quickFlip = 0.3, quickLeg = 1.0,
  tally = 1.2, tick = 0.06, bar = 0.45, shine = 2.4,
}
TCF.FAIRE_REVEAL_TIMES = T

local POOL = 100
local COLS = 10
local SIZES = { big = { 128, 192 }, mid = { 96, 144 }, read = { 112, 168 }, tile = { 34, 40 } }
local TILE_PX, TILE_PY = 37, 43
-- The table's panel is fixed. The grid's is as tall as its rows need (at least room for a Legendary's
-- big card), with the tally jars and the wrapped summary lines under it; a panel taller than the screen
-- (a high UI scale) is scaled down to fit.
local PANEL = { table = { 640, 470 }, grid = { 460, 0 } }
local PANEL_Y = { table = 30, grid = 10 }
local STAGE = { table = { 600, 330 }, grid = { 380, 0 } }
local GRID_MIN_H = 240      -- a Legendary's big card and its line over the grid
local GRID_TEXT = 150       -- under the grid: the gold words of a finished deck, the summary, the odds, Collect
local JARS_H = 64
local SPREAD_MAX = 15       -- (1.9.1) a deal of up to 15 cards: the best one large and the rest in an arc
-- (1.9.1) a deal at night (2 cards and up) in Sayge's tent: the best card large at the top with its name and
-- rarity under it, the rest in an arc (up to 15) or in rows of small cards under it. The words (a finished
-- deck, the summary, the odds) sit between Sayge and Collect, over the chips, and the panel is as tall as the
-- cards and the words need, so the words never go under a card.
local NIGHT_W = 720         -- the panel's width
local NIGHT_TOP = 58        -- the cards start under the title and the "13 cards dealt" line
local NIGHT_TEXT_W = 420    -- the words' width (clear of Sayge on the left and Collect on the right)
local NIGHT_TEXT_Y = 60     -- the words' bottom, over the chips and Collect
local NIGHT_FLOOR = 124     -- the lowest card stays over Sayge's head (108 tall at y 8)
local NIGHT_COLS = 15       -- small cards in a row
local NIGHT_NAME_H = 50     -- the best card's name and rarity under it
local BEST_S = { spread = 0.82, grid = 0.66 }   -- the best card's scale (of the big card)
local HERO_Y = 34           -- the big card sits a little above the stage's middle (its line and bar go below)
local DECK_X = -200         -- where the single draw's deck is shuffled
local TAGS = {
  new = { "NEW", 0.25, 0.95, 0.30 }, gilded = { "GILDED", 1.00, 0.80, 0.25 },
  spare = { "Spare", 0.70, 0.70, 0.70 }, owned = { "Have it", 0.70, 0.70, 0.70 },
}

local function easeOut(u) return 1 - (1 - u) ^ 3 end
-- a line's length in letters, without colour codes and with an icon as two letters
local function plainLen(s)
  s = s:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):gsub("|T.-|t", "WW")
  return #s
end
local nightDecor
-- the reveal's edge at night: the dark dialog border with no background (the sky is drawn under it)
local NIGHT_EDGE = { edgeFile = "Interface\\DialogFrame\\UI-DialogBox-Border", tile = true, tileSize = 32, edgeSize = 32,
  insets = { left = 11, right = 12, top = 12, bottom = 11 } }
local function rcol(r)
  local x = TCF.RARITY[r] or TCF.RARITY[1]
  return x.color
end
local function levelUp(fr, parent, plus)
  if fr.SetFrameLevel and parent.GetFrameLevel then pcall(fr.SetFrameLevel, fr, (parent:GetFrameLevel() or 1) + plus) end
end

---------------------------------------------------------------- coin and sparkle bursts (also the Casino's)
-- B:Emit(x, y, n, power, sparkles, r, g, b, only): n coins (and some sparkles) from x, y (from the bottom
-- left of the parent); with only, every particle is a sparkle, tinted r, g, b. B:Update(e) each frame.
function TCF.FaireBurst(parent, plus)
  local layer = CreateFrame("Frame", nil, parent)
  layer:SetAllPoints()
  levelUp(layer, parent, plus or 40)
  local B = { live = {}, pool = {}, layer = layer }
  function B:Emit(x, y, n, power, sparkles, r, g, b, only)
    for _ = 1, n do
      local p = table.remove(self.pool) or { t = layer:CreateTexture(nil, "OVERLAY") }
      local spark = only or (sparkles and random() < 0.3)
      p.t:SetTexture(CART .. (spark and "sparkle" or "sym_coin"))
      if spark and r then p.t:SetVertexColor(r, g, b); p.t:SetBlendMode("ADD")
      else p.t:SetVertexColor(1, 1, 1); p.t:SetBlendMode("BLEND") end
      local size = spark and random(16, 28) or random(16, 26)
      p.t:SetSize(size, size)
      local a = pi / 2 + (random() - 0.5) * 2.0
      local sp = (220 + random() * 280) * (power or 1)
      p.x, p.y, p.vx, p.vy = x, y, cos(a) * sp, sin(a) * sp
      p.rot, p.vr, p.age, p.life = random() * 6, (random() - 0.5) * 12, 0, 1.1 + random() * 0.8
      p.t:SetAlpha(1); p.t:Show()
      table.insert(self.live, p)
    end
  end
  function B:Update(e)
    for i = #self.live, 1, -1 do
      local p = self.live[i]
      p.age = p.age + e
      if p.age >= p.life then
        p.t:Hide(); table.remove(self.live, i); table.insert(self.pool, p)
      else
        p.vy = p.vy - 950 * e
        p.x, p.y, p.rot = p.x + p.vx * e, p.y + p.vy * e, p.rot + p.vr * e
        p.t:ClearAllPoints(); p.t:SetPoint("CENTER", layer, "BOTTOMLEFT", p.x, p.y)
        if p.t.SetRotation then p.t:SetRotation(p.rot) end
        local fr = p.age / p.life
        p.t:SetAlpha(fr < 0.7 and 1 or (1 - fr) / 0.3)
      end
    end
  end
  -- made up front, so a burst during a reveal never makes anything new
  function B:Warm(n)
    for _ = #self.pool + #self.live + 1, n do
      local t = layer:CreateTexture(nil, "OVERLAY"); t:Hide()
      table.insert(self.pool, { t = t, x = 0, y = 0, vx = 0, vy = 0, rot = 0, vr = 0, age = 0, life = 0 })
    end
    -- (the live list gets room for every particle now too, so a big burst never grows it mid-reveal)
    local live = self.live
    for i = #live + 1, n do live[i] = false end
    for i = n, 1, -1 do if live[i] == false then live[i] = nil end end
  end
  function B:Clear()
    for i = #self.live, 1, -1 do local p = self.live[i]; p.t:Hide(); table.insert(self.pool, p); self.live[i] = nil end
  end
  return B
end

---------------------------------------------------------------- what a result looks like
-- A Faire result (Faire.lua's draw results, and Sayge's "also saw" cards) as a card: rarity, icon, name,
-- deck colour and numeral for Album cards, its tag, the line under it and what its tooltip says.
local function faireItem(res)
  local r = max(1, min(5, tonumber(res.r) or 1))
  local it = { r = r, res = res, tag = res.tag, seen = res.k == "seen" or nil }
  local cid = res.k == "card" and res.id or (res.k == "seen" and res.card)
  local card = cid and F.CARD_BY_ID[cid]
  local pid = res.k == "prize" and res.id or (res.k == "seen" and res.prize)
  local prize = pid and F.PRIZE_BY_ID[pid]
  if card then
    local d = F.DECK_BY_KEY[card.deck]
    it.icon, it.numeral, it.color, it.deck, it.card = card.icon, card.numeral, d and d.color, d, card
  elseif prize then
    it.icon, it.prize = prize.icon, prize
  elseif res.k == "gear" then
    local g = TCF.GEAR and TCF.GEAR[res.id]
    it.icon, it.gear = g and g.icon, g
  elseif res.k == "fortune" then
    local fo = F.FORTUNE_BY_KEY[res.id]
    it.icon = fo and fo.icon
  elseif res.k == "chest" or (it.seen and res.chest) then
    local ch = TCF.CHEST_BY_KEY and TCF.CHEST_BY_KEY[F.PRIZE_CHEST]
    it.icon = ch and ch.icon
  elseif res.k == "coins" then it.icon = "INV_Misc_Coin_01"
  elseif res.k == "gold" then it.icon = "INV_Misc_Coin_02"
  elseif res.k == "tickets" or it.seen then it.icon = F.TICKET_ICON end
  it.icon = it.icon or "INV_Misc_QuestionMark"
  it.iconPath = TCF.Icon(it.icon)
  it.name = TCF:FaireResultName(res)
  it.line = it.seen and it.name or TCF:FaireResultText(res)
  it.mile = TCF.FaireMilestoneText and TCF:FaireMilestoneText(res) or nil   -- a Gilded deck or the Carnival set
  return it
end

-- a chest reward from "Open all" (the loot box's arguments: it, isNew, salvage, title, chestKey, isGear, coins)
local function haulItem(args)
  local x, isNew, chestKey, isGear = args[1], args[2], args[5], args[6]
  local r = max(1, min(5, tonumber(isGear and x.q or x.rarity) or 1))
  local ch = chestKey and TCF.CHEST_BY_KEY and TCF.CHEST_BY_KEY[chestKey]
  return { r = r, icon = x.icon or "INV_Misc_QuestionMark", iconPath = TCF.Icon(x.icon or "INV_Misc_QuestionMark"),
    chestPath = TCF.Icon(ch and ch.icon or "INV_Box_02"), name = x.name or "?", tag = isNew and "new" or nil,
    args = args, isGear = isGear, thing = x, chestIcon = ch and ch.icon or "INV_Box_02", coins = tonumber(args[7]) or 0,
    line = x.name or "?" }
end

---------------------------------------------------------------- one card
local function tex(parent, layer, sub, file)
  local t = parent:CreateTexture(nil, layer, nil, sub or 0)
  if file then t:SetTexture(ART .. file) end
  return t
end

local function makeCard(f, parent)
  local c = CreateFrame("Frame", nil, parent)
  c.glow = tex(c, "BACKGROUND", 0, "card_glow"); c.glow:SetBlendMode("ADD"); c.glow:SetTexCoord(0, 1, 0, V)
  c.glow:SetPoint("CENTER")
  c.back = tex(c, "ARTWORK", 0, "card_back"); c.back:SetAllPoints()
  c.trim = tex(c, "ARTWORK", 1, "card_trim"); c.trim:SetAllPoints(); c.trim:SetTexCoord(0, 1, 0, V)
  c.face = tex(c, "ARTWORK", 0, "card_face"); c.face:SetAllPoints(); c.face:SetTexCoord(0, 1, 0, V)
  c.icon = tex(c, "ARTWORK", 1); c.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  c.frame = tex(c, "ARTWORK", 2, "card_frame"); c.frame:SetAllPoints(); c.frame:SetTexCoord(0, 1, 0, V)
  c.shine = tex(c, "OVERLAY", 0, "shimmer"); c.shine:SetAllPoints(); c.shine:SetBlendMode("ADD")
  c.ribbon = tex(c, "OVERLAY", 1, "tag")
  c.tagText = c:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
  c.tagText:SetPoint("CENTER", c.ribbon, "CENTER", 0, 0)
  c.num1 = c:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
  c.num2 = c:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
  c.nameHold = CreateFrame("Frame", nil, c); c.nameHold:SetSize(8, 8)
  c.name = c.nameHold:CreateFontString(nil, "OVERLAY", "GameFontNormal"); c.name:SetPoint("CENTER")
  c:EnableMouse(true)
  c:SetScript("OnMouseUp", function(s) f:CardClick(s) end)
  c:SetScript("OnEnter", function(s) f:CardTip(s) end)
  c:SetScript("OnLeave", function() GameTooltip:Hide() end)
  c:Hide()
  return c
end

-- the card's width as a share of its full width (the flip), keeping the emblem inside its window
local function squeeze(c, k)
  c:SetWidth(max(1, c.w * k))
  c.icon:ClearAllPoints()
  c.icon:SetPoint("TOPLEFT", c, "TOPLEFT", c.ix * k, -c.iy1)
  c.icon:SetPoint("BOTTOMRIGHT", c, "BOTTOMRIGHT", -c.ix * k, c.iy2)
end

-- the name pops from 1.6 to 1 on landing; a frame's offsets are in its own scale, so it is re-anchored
local function nameScale(c, s)
  c.nameHold:SetScale(s)
  c.nameHold:ClearAllPoints()
  c.nameHold:SetPoint("CENTER", c, "TOP", 0, c.ny / s)
end

-- sizes and fonts for a style: big (the single card and every Legendary), mid (a Spread), read (Sayge's
-- Reading) and tile (the grid and the Haul, no words on it)
local function layout(c, style)
  local s = SIZES[style]
  local w, h = s[1], s[2]
  c.style, c.w, c.h = style, w, h
  c:SetHeight(h); c:SetScale(1); c:SetAlpha(1)
  c.glow:SetSize(w * 1.6, h * 1.34)
  local tile = style == "tile"
  -- the emblem window is x 26..102, y 30..106 of the 128x192 card; a tile shows its icon nearly edge to edge
  if tile then c.ix, c.iy1, c.iy2 = 4, 4, 4
  else c.ix, c.iy1, c.iy2 = w * 28 / 128, h * 32 / 192, h * 88 / 192 end
  local big = style == "big"
  c.num1:SetFontObject(big and "GameFontNormalLarge" or "GameFontNormal")
  c.num2:SetFontObject(big and "GameFontNormalLarge" or "GameFontNormal")
  c.name:SetFontObject(big and "GameFontNormal" or "GameFontNormalSmall")
  c.name:SetWidth(w - (big and 26 or 18))
  if c.name.SetWordWrap then c.name:SetWordWrap(true) end
  c.num1:ClearAllPoints(); c.num1:SetPoint("CENTER", c, "TOPLEFT", w * 0.19, -h * 0.085)
  c.num2:ClearAllPoints(); c.num2:SetPoint("CENTER", c, "TOPRIGHT", -w * 0.19, -h * 0.085)
  c.ny = -h * 0.771
  nameScale(c, 1)
  c.ribbon:ClearAllPoints()
  if tile then c.ribbon:SetSize(w * 0.8, 5); c.ribbon:SetPoint("BOTTOM", c, "BOTTOM", 0, 2)   -- a coloured strip, no words
  else c.ribbon:SetSize(w * 0.6, w * 0.15); c.ribbon:SetPoint("CENTER", c, "TOP", 0, -h * 0.625) end
  c.back:SetTexCoord(0, 1, 0, V)
  squeeze(c, 1)
end

-- a tile shows no words: only a green strip for a new card and a gold one for a Gilded copy
local TILE_TAG = { new = true, gilded = true }
local function setTexts(c, on)
  local words = on and c.style ~= "tile" and not c.quiet
  c.num1:SetShown(words and c.numeral and true or false)
  c.num2:SetShown(words and c.numeral and true or false)
  c.name:SetShown(words)
  c.ribbon:SetShown((words and c.tagOn) or (on and not words and c.tagOn and TILE_TAG[c.tagKey]) or false)
  c.tagText:SetShown(words and c.tagOn or false)
end

-- the chosen card back (Lhara sells more); a Haul tile's back is the chest it came out of
local function backColor()
  local fs = TCF.db and TCF.db.faire
  local b = F.BACK_BY_KEY[type(fs) == "table" and fs.back or "darkmoon"] or F.BACKS[1]
  return b.color
end

local function showBack(c)
  c.faceUp = false
  c.face:Hide(); c.frame:Hide(); c.icon:Hide(); c.shine:Hide()
  setTexts(c, false)
  if c.item and c.item.chestPath and c.style == "tile" then
    c.back:SetTexture(c.item.chestPath); c.back:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    c.back:SetVertexColor(1, 1, 1); c.trim:Hide()
  else
    local col = backColor()
    c.back:SetTexture(ART .. "card_back"); c.back:SetTexCoord(0, 1, 0, V)
    c.back:SetVertexColor(col[1], col[2], col[3]); c.trim:Show()
  end
  c.back:Show()
end

-- (1.9.1) what the best card's scroll says when it isn't an Album card (its full name is under it)
local SCROLL_WORD = { prize = "Faire Prize", gear = "Gear", coins = "TapCoins", gold = "Gold", tickets = "Tickets",
  fortune = "Fortune", chest = "Prize Chest" }

-- the face of c.item: the deck's colour on the frame (a Faire Prize, chest loot: its rarity colour),
-- the emblem, numerals, the name in its rarity colour and the tag ribbon. Sayge's "also saw" cards are grey.
local function showFace(c)
  local it = c.item
  c.faceUp = true
  c.back:Hide(); c.trim:Hide()
  c.face:Show(); c.frame:Show(); c.icon:Show()
  local col = it.color or rcol(it.r)
  local rc = rcol(it.r)
  local grey = it.seen and true or false
  c.face:SetDesaturated(grey); c.frame:SetDesaturated(grey); c.icon:SetDesaturated(grey)
  if grey then
    c.frame:SetVertexColor(0.6, 0.6, 0.6); c.face:SetVertexColor(0.75, 0.75, 0.75); c.icon:SetVertexColor(0.7, 0.7, 0.7)
    c.name:SetTextColor(0.7, 0.7, 0.7)
  else
    c.frame:SetVertexColor(col[1], col[2], col[3]); c.face:SetVertexColor(1, 1, 1); c.icon:SetVertexColor(1, 1, 1)
    c.name:SetTextColor(rc[1], rc[2], rc[3])
  end
  c.icon:SetTexture(it.iconPath)
  c.numeral = it.numeral or false
  c.num1:SetText(it.numeral or ""); c.num2:SetText(it.numeral or "")
  -- (1.9.1) the name on the card's scroll: the best card of a night deal shows its deck there (its full name
  -- goes under it); a long name takes the small letters so it keeps to the scroll; the words are dark on a
  -- light scroll and white on a dark one
  local label = it.name or ""
  if c.short then label = (it.deck and it.deck.name) or SCROLL_WORD[it.res and it.res.k] or "" end
  if c.style ~= "tile" then
    local big = c.style == "big"
    local fits = plainLen(label) * (big and 6.6 or 5.6) <= c.w - (big and 26 or 18)
    c.name:SetFontObject(big and (fits and "GameFontNormal" or "GameFontNormalSmall") or "GameFontNormalSmall")
    if not grey then
      local lum = 0.3 * col[1] + 0.59 * col[2] + 0.11 * col[3]
      if lum > 0.6 then c.name:SetTextColor(0.16, 0.09, 0.22) else c.name:SetTextColor(1, 1, 1) end
    end
  end
  c.name:SetText(label)
  local tg = not grey and it.tag and TAGS[it.tag]
  c.tagOn = tg and true or false
  c.tagKey = tg and it.tag or false
  if tg then
    c.ribbon:SetVertexColor(tg[2], tg[3], tg[4])
    c.tagText:SetText(tg[1]); c.tagText:SetTextColor(0.1, 0.06, 0.08)
  end
  c.gild = (it.tag == "gilded" and not grey) and 0 or false   -- the foil sweep's clock
  c.shine:SetShown(false)
end

-- the glow behind a card: rarity level lv (1 white .. 4 purple, 5 the Legendary orange), alpha a
local GOLD = { 1.0, 0.72, 0.18 }
local ORANGE = { 1.0, 0.5, 0.0 }
local function setGlow(c, lv, a)
  if a <= 0 then c.glow:Hide(); return end
  local col = lv <= 1 and nil or (lv >= 5 and ORANGE or rcol(lv))
  if col then c.glow:SetVertexColor(col[1], col[2], col[3]) else c.glow:SetVertexColor(1, 1, 1) end
  c.glow:SetAlpha(a); c.glow:Show()
end

-- The tell: over T.tell seconds the glow climbs white, green, blue, purple, stopping at the card's true
-- rarity (a Legendary climbs to purple here and turns orange in its hold). It never shows a colour
-- higher than the card. Purple pulses at 4 Hz.
local function tellLevel(r, t)
  local top = min(4, r)
  if top <= 1 then return 1 end
  return min(top, 1 + floor(t / (T.tell / top) + 1e-9))
end
TCF.FaireTellLevel = tellLevel
local function tellGlow(c, r, t)
  local lv = tellLevel(r, t)
  local a = min(1, t / 0.15) * (lv <= 1 and 0.45 or 0.85)
  if lv >= 4 then a = a * (0.75 + 0.25 * sin(t * 8 * pi)) end
  setGlow(c, lv, a)
end
-- the steady glow a card keeps once it is face up (nothing for a Common)
local function restGlow(c)
  local r = c.item and c.item.r or 1
  if c.item and c.item.seen then setGlow(c, 1, 0) return end
  if r >= 5 then setGlow(c, 5, 0.85) elseif r >= 2 then setGlow(c, r, c.style == "tile" and (r >= 3 and 0.55 or 0) or 0.6)
  else setGlow(c, 1, 0) end
end

---------------------------------------------------------------- the reveal frame
local MODES = {}
local create

-- x, y from the stage's centre; s the card's scale (a frame's offsets are in its own scale)
local function place(c, x, y, s)
  s = s or 1
  c.x, c.y, c.s = x, y, s
  c:SetScale(s)
  c:ClearAllPoints()
  c:SetPoint("CENTER", c:GetParent(), "CENTER", x / s, y / s)
end

local function raise(f, c, on)
  local base = f.stage:GetFrameLevel() or 1
  local lv = on and base + 14 or base + 2
  pcall(c.SetFrameLevel, c, lv)
  pcall(c.nameHold.SetFrameLevel, c.nameHold, lv + 1)
end

local function burstAt(f, c, n, power)
  local col = c.item.r >= 5 and GOLD or rcol(c.item.r)
  local sw, sh = f.sw, f.sh
  f.burst:Emit(sw / 2 + (c.x or 0), sh / 2 + (c.y or 0), n, power, true, col[1], col[2], col[3], true)
end

-- dims the screen and the table under the big card (a Legendary's hold)
local function setDim(f, a)
  f.dimA = a
  f.dim:SetAlpha(a); f.shade:SetAlpha(a)
  f.dim:SetShown(a > 0); f.shade:SetShown(a > 0)
end

local function setRays(f, a)
  f.rayA = a
  f.rays:SetAlpha(a * 0.9); f.rays2:SetAlpha(a * 0.6)
  f.rays:SetShown(a > 0); f.rays2:SetShown(a > 0)
end

local function sound(f, kind, item)
  TCF:PlaySound(kind)
  if item and item == f.bestItem then f.bestSounded = true end
end

-- a card that finished a Gilded deck or the Carnival set: its words go up over the summary (once each)
local function showMile(f, it)
  if not it.mile or it.mileShown then return end
  it.mileShown = true
  f.mileText = f.mileText and (f.mileText .. " " .. it.mile) or it.mile
  f.mile:SetText(f.mileText)
  f.mile:Show()
end

-- the landing of one card: its words, the name popping from 1.6 to 1, a burst for Rare and up
-- (loud: the card's own sound; grid tiles stay quiet below Rare and only tick for a Rare). A card that
-- finished a Gilded deck or the Carnival set gets a gold burst, its words and a cheer from the cat.
local function landCard(f, c, loud)
  setTexts(c, true)
  c.lt = 0
  nameScale(c, 1.6)
  restGlow(c)
  local r = c.item.r
  if c.item.seen then return end   -- Sayge's "also saw" cards land quietly: they aren't yours
  if c.item.mile and not c.item.mileShown then
    showMile(f, c.item)
    local sw, sh = f.sw, f.sh
    f.burst:Emit(sw / 2 + (c.x or 0), sh / 2 + (c.y or 0), 30, 1.2, true, GOLD[1], GOLD[2], GOLD[3], true)
    if loud then sound(f, "legendary") end
    local res = c.item.res
    if TCF.cat and TCF.cat.Celebrate and res and res.title then
      pcall(TCF.cat.Celebrate, TCF.cat, res.title, 1, 0.82, 0.2, "New title")
    end
  end
  if c.style ~= "tile" then
    if r >= 3 then burstAt(f, c, r >= 5 and 34 or (r >= 4 and 22 or 12), r >= 4 and 1.1 or 0.8) end
    if loud then
      if r >= 5 then if not c.legSounded then sound(f, "legendary", c.item) end
      elseif r >= 4 then sound(f, "rare", c.item)
      elseif r >= 3 then sound(f, "loot", c.item)
      else sound(f, "click", c.item) end
    end
  elseif r >= 4 then
    burstAt(f, c, r >= 5 and 24 or 12, 0.7)
    if loud and not c.legSounded then sound(f, r >= 5 and "legendary" or "rare", c.item) end
  elseif r == 3 and loud and f.t - (f.lastTick or -1) >= T.tick then
    f.lastTick = f.t
    sound(f, "click", c.item)
  end
end

-- a card that has been turned over: face up, full width, its words, its steady glow
local function finalCard(c)
  c.ft, c.lt = false, false
  squeeze(c, 1)
  showFace(c)
  setTexts(c, true)
  nameScale(c, 1)
  restGlow(c)
  c:SetAlpha(1)
end

-- one step of a flip that started c.ft seconds ago (over dur): returns true on the frame it lands
local function flipStep(f, c, e, dur, loud)
  c.ft = c.ft + e
  local u = min(1, c.ft / dur)
  squeeze(c, max(0.02, abs(cos(pi * u))))
  if u >= 0.5 and not c.faceUp then showFace(c); setTexts(c, false) end
  if u >= 1 then
    c.ft = false
    squeeze(c, 1)
    landCard(f, c, loud)
    return true
  end
  return false
end

---------------------------------------------------------------- the big card's extras
-- a companion on the big card turns gently: facing FACE_MID, plus or minus FACE_SWAY (radians)
local FACE_MID, FACE_SWAY = 0.5, 0.6

-- under the big card: the deck bar ("Beasts Deck: 6 of 8") and the result's line; on it, a companion
-- turning in a PlayerModel or a cosmetic's picture in the emblem window
local function heroLook(f, c)
  local it = c.item
  f.model:Hide(); f.pic:Hide()
  if f.modelBox then f.modelBox:Hide() end
  if c.style ~= "big" or c ~= f.hero then return end   -- (the model and the picture live on the big card)
  local p = it.prize
  local comp = p and p.kind == "companion" and TCF.COMPANION_BY_KEY and TCF.COMPANION_BY_KEY[p.companion]
  local look = (p and p.item and TCF.ITEMS and TCF.ITEMS[p.item]) or (it.thing and not it.isGear and it.thing.slot and it.thing)
  if comp and comp.display and f.modelBox then
    -- (1.9.2) fitted inside the emblem window at every turn of its sway (UI_ModelFit.lua); the card is at
    -- its full width here (after the flip). A companion with no model keeps the emblem.
    local b = f.modelBox
    b:SetSize(max(8, c.w - 2 * c.ix), max(8, c.h - c.iy1 - c.iy2))
    b:SetPoint("TOPLEFT", c, "TOPLEFT", c.ix, -c.iy1)
    f.modelCard = c
    if b:SetDisplay(comp.display) then c.icon:Hide() else b:Hide() end
  elseif comp and TCF.CompanionSetModel and comp.display then
    f.model:ClearAllPoints(); f.model:SetAllPoints(c.icon)
    if pcall(TCF.CompanionSetModel, f.model, comp, 0.5) then c.icon:Hide() else f.model:Hide() end
  elseif look and f.pic.SetItem then
    f.pic:ClearAllPoints(); f.pic:SetPoint("CENTER", c.icon, "CENTER", 0, 0)
    if pcall(f.pic.SetItem, f.pic, look, false) then f.pic:Show(); c.icon:Hide() end
  end
end

local function heroExtras(f, c, animate)
  local it = c.item
  f.line:ClearAllPoints(); f.line:SetPoint("TOP", f.bar, "BOTTOM", 0, -6)
  f.line:SetText(it.line or "")
  f.line:Show()
  if it.deck and it.res and it.res.have then
    local have = it.res.have
    local from = (animate and it.tag == "new") and have - 1 or have
    f.bar.from, f.bar.to, f.bar.t = from / 8, have / 8, animate and 0 or false
    f.bar.text:SetText(string.format("%s Deck: %d of 8", it.deck.name, have))
    local col = it.deck.color
    f.bar.fill:SetVertexColor(col[1], col[2], col[3])
    f.bar.fill:SetWidth(max(1, f.bar.w * (animate and from or have) / 8))
    f.bar:Show()
  else
    f.bar:Hide()
  end
  heroLook(f, c)
end

local function hideExtras(f)
  f.line:Hide(); f.bar:Hide(); f.model:Hide(); f.pic:Hide()
  if f.modelBox then f.modelBox:Hide() end
end

---------------------------------------------------------------- the big moment (one card's full reveal)
-- the tell, a Legendary's hold, a wait for a click (a single draw: it turns itself after 4 s), the flip,
-- the landing and a short linger. Runs on any card: the big card, the Spread's last card, the
-- Reading's pick and each Legendary after the grid's wave.
local function heroStart(f, c, opts)
  local hs = f.hs
  hs.c, hs.t, hs.active, hs.go, hs.legSound = c, 0, true, false, false
  hs.wait = opts.wait and not f.quick
  hs.linger = opts.linger or 0
  hs.extras = opts.extras
  hs.x, hs.y, hs.s = c.x or 0, c.y or 0, c.s or 1
  f.rays:ClearAllPoints(); f.rays:SetPoint("CENTER", f.stage, "CENTER", hs.x, hs.y)
  f.rays2:ClearAllPoints(); f.rays2:SetPoint("CENTER", f.stage, "CENTER", hs.x, hs.y)
  c.legSounded = false
  if f.quick then
    hs.ph = c.item.r >= 5 and "qhold" or "flip"
    restGlow(c)
  else
    hs.ph = "tell"
  end
  if hs.ph == "flip" then c.ft = 0 end
end

local function heroNext(f, hs, ph)
  hs.ph, hs.t = ph, 0
  if ph == "flip" then hs.c.ft = 0 end
  if ph == "wait" then f.hint:SetText("Click the card to turn it over.") end
end

local function heroStep(f, e)
  local hs = f.hs
  local c = hs.c
  local r = c.item.r
  hs.t = hs.t + e
  local t = hs.t
  if hs.ph == "tell" then
    tellGlow(c, r, t)
    if t >= T.tell then
      if r >= 5 then sound(f, "rare"); heroNext(f, hs, "hold")
      else heroNext(f, hs, hs.wait and "wait" or "flip") end
    end
  elseif hs.ph == "hold" then
    -- a Legendary: the glow turns orange, the screen dims, the card shakes harder, rays fade in and turn
    local u = min(1, t / T.hold)
    setGlow(c, 5, 0.75 + 0.25 * sin(t * 8 * pi))
    setDim(f, 0.5 * min(1, t / 0.3))
    setRays(f, u)
    local amp = 2 * u
    place(c, hs.x + amp * sin(t * 61), hs.y + amp * cos(t * 53), hs.s)
    if not hs.legSound and t >= T.hold * 0.6 then
      hs.legSound = true; c.legSounded = true
      sound(f, "legendary", c.item)
    end
    if t >= T.hold then place(c, hs.x, hs.y, hs.s); heroNext(f, hs, hs.wait and "wait" or "flip") end
  elseif hs.ph == "qhold" then
    -- quick reveals keep a 1 second glow for a Legendary
    setGlow(c, 5, 0.75 + 0.25 * sin(t * 8 * pi))
    if t >= T.quickLeg then heroNext(f, hs, "flip") end
  elseif hs.ph == "wait" then
    local lv = min(4, r)
    setGlow(c, r >= 5 and 5 or lv, (lv <= 1 and 0.4 or 0.75) + 0.2 * sin(t * 4 * pi))
    if hs.go or t >= T.wait then f.hint:SetText(""); heroNext(f, hs, "flip") end
  elseif hs.ph == "flip" then
    if flipStep(f, c, e, T.flip, true) then
      if hs.extras then heroExtras(f, c, true) else heroLook(f, c) end
      heroNext(f, hs, "land")
    end
  elseif hs.ph == "land" then
    if f.dimA > 0 then setDim(f, max(0, f.dimA - e * 2)) end
    if t >= T.land then heroNext(f, hs, "linger") end
  elseif hs.ph == "linger" then
    if f.dimA > 0 then setDim(f, max(0, f.dimA - e * 2)) end
    if t >= hs.linger then hs.active = false; return true end
  end
  return false
end

---------------------------------------------------------------- the frame
local function makeJar(f, i)
  local j = CreateFrame("Frame", nil, f)
  j:SetSize(48, 48)
  j.fill = tex(j, "ARTWORK", 0, "jar_fill"); j.fill:SetAllPoints()
  j.glass = tex(j, "ARTWORK", 1, "jar"); j.glass:SetAllPoints()
  local col = rcol(i)
  j.fill:SetVertexColor(col[1], col[2], col[3])
  j.count = j:CreateFontString(nil, "OVERLAY", "NumberFontNormal"); j.count:SetPoint("TOP", j, "BOTTOM", 0, 2)
  j.r = i
  j:EnableMouse(true)
  j:SetScript("OnEnter", function(s)
    GameTooltip:SetOwner(s, "ANCHOR_TOP")
    GameTooltip:AddLine(TCF.RARITY[s.r].name .. " loot", col[1], col[2], col[3])
    GameTooltip:AddLine(string.format("%d more %s things that didn't fit on the table. They're already in your bags.", s.total or 0, TCF.RARITY[s.r].name), 1, 1, 1, true)
    GameTooltip:Show()
  end)
  j:SetScript("OnLeave", function() GameTooltip:Hide() end)
  j:Hide()
  return j
end

---------------------------------------------------------------- (1.9.1) the night tent around the reveal
-- Inside Sayge's tent at night: the sky, the string lights, the curtains pulled back at both sides, motes of
-- light drifting up, Sayge (your grey cat in a turban) with the crystal ball in the bottom left corner, and at
-- the end the summary chips (new cards, Spares, the best rarity) beside the Collect lantern. Built once; a
-- Haul from the Treasure Bag keeps the plain dialog.
local MOTES = 18
nightDecor = function(f)
  local N = TCF.UI.Night
  if not N then return end
  local d = CreateFrame("Frame", nil, f)
  d:SetAllPoints()
  levelUp(d, f, 0)
  f.night = d
  d.sky = N.Sky(d, 6)
  d.sky:SetDrawLayer("BACKGROUND", -7)
  d.warm = N.Glow(d, "BACKGROUND", -4, { 0.75, 0.47, 1 }, 0.22)
  d.warm:SetPoint("TOPLEFT", 80, -30); d.warm:SetPoint("BOTTOMRIGHT", -80, 60)
  d.lights = N.Lights(d, 8, 13, nil, nil, 4, 4)   -- (fitted to the panel's width in setSize; over the title)
  for side = 1, 2 do
    local c = d:CreateTexture(nil, "BORDER", nil, 1)
    c:SetTexture(N.ART .. "n_tent_front")
    if side == 1 then c:SetTexCoord(0, 0.23, 0.04, 0.62); c:SetPoint("TOPLEFT", 6, -6); c:SetPoint("BOTTOMLEFT", 6, 6)
    else c:SetTexCoord(0.77, 1, 0.04, 0.62); c:SetPoint("TOPRIGHT", -6, -6); c:SetPoint("BOTTOMRIGHT", -6, 6) end
    c:SetWidth(96)
    d["curtain" .. side] = c
  end
  d.motes = {}
  for i = 1, MOTES do
    local m = d:CreateTexture(nil, "BORDER", nil, 3)
    m:SetTexture(N.SPARK); m:SetBlendMode("ADD"); m:SetVertexColor(1, 0.86, 0.6)
    local sz = 6 + (i * 7) % 9
    m:SetSize(sz, sz)
    m.fx = ((i * 0.618) % 1)
    m.fy = ((i * 0.377) % 1)
    m.sp = 0.035 + (i % 5) * 0.012
    m.ph = i * 1.7
    m:SetPoint("CENTER", f, "BOTTOMLEFT", 70 + m.fx * 400, 40 + m.fy * 300); m:SetAlpha(0)
    d.motes[i] = m
  end
  -- Sayge watches from the corner, the crystal ball beside the paw
  local front = CreateFrame("Frame", nil, f)
  front:SetAllPoints()
  levelUp(front, f, 50)
  d.front = front
  if TCF.UI.FaireSayge then
    d.sayge = TCF.UI.FaireSayge(front, 108)
    d.sayge:SetPoint("BOTTOMLEFT", 12, 8)
  end
  d.ballGlow = N.Glow(front, "ARTWORK", 0, { 0.55, 0.86, 1 }, 0.6)
  d.ballGlow:SetSize(64, 64); d.ballGlow:SetPoint("CENTER", front, "BOTTOMLEFT", 124, 36)
  d.ball = N.Icon(front:CreateTexture(nil, "ARTWORK", nil, 1), "crystal")
  d.ball:SetSize(40, 40); d.ball:SetPoint("CENTER", front, "BOTTOMLEFT", 124, 34)
  -- the summary chips: new cards, Spares and the best rarity
  d.chips = {}
  for i = 1, 3 do
    local c = CreateFrame("Frame", nil, front)
    c:SetSize(90, 26)
    c.pill = N.Pill(c, 90, 26)
    c.text = N.Text(c, "bold", 12, "CENTER", N.CREAM); c.text:SetPoint("CENTER", 0, 0)
    c:Hide()
    d.chips[i] = c
  end
  -- the best card's name and rarity, under it
  d.bestName = N.Text(front, "title", 17, "CENTER", N.GOLD)
  d.bestName:SetWidth(NIGHT_W - 200)
  if d.bestName.SetWordWrap then d.bestName:SetWordWrap(false) end
  d.bestRar = N.Text(front, "bold", 12, "CENTER")
  d.bestRar:SetPoint("TOP", d.bestName, "BOTTOM", 0, -3)
  d.bestName:Hide(); d.bestRar:Hide()
  d:Hide(); front:Hide()
end

local GREY_TEXT = { 0.5, 0.5, 0.5 }   -- (GameFontDisableSmall's own grey)
-- the night tent on (the Faire's deals) or off (a Haul from the Treasure Bag)
local function setNight(f, on)
  local d = f.night
  if not d then return end
  d:SetShown(on); d.front:SetShown(on)
  if f.SetBackdrop then f:SetBackdrop(on and NIGHT_EDGE or TCF.UI.BACKDROP_DIALOG) end
  local N = TCF.UI.Night
  if N and f.title.SetFont then
    if on then f.title:SetFont(N.TITLE_FONT, 21, ""); f.title:SetTextColor(N.GOLD[1], N.GOLD[2], N.GOLD[3])
    else f.title:SetFontObject("GameFontNormalLarge"); f.title:SetTextColor(1, 0.82, 0) end
  end
  -- the small grey lines (the odds, the hint, "Sayge also saw") read in lavender on the night sky
  local c = (on and N) and N.LAV or GREY_TEXT
  for _, fs in ipairs({ f.odds, f.hint, f.also and f.also[1], f.also and f.also[2] }) do
    if fs and fs.SetTextColor then fs:SetTextColor(c[1], c[2], c[3]) end
  end
end

-- the chips at the end of a Faire deal: "3 new", "10 spares", "1 Epic", in light colours that read on the dark pills
local CHIP_COL = { new = { 0.47, 0.9, 0.55 }, spare = { 0.6, 0.78, 1 } }
local CHIP_RAR = {}
local function chipCol(r)
  if not CHIP_RAR[r] then
    local c = rcol(r)
    local k = (r >= 2 and r <= 4) and 0.45 or 0
    CHIP_RAR[r] = { c[1] + (1 - c[1]) * k, c[2] + (1 - c[2]) * k, c[3] + (1 - c[3]) * k }
  end
  return CHIP_RAR[r]
end
local function showChips(f)
  local d = f.night
  if not (d and d:IsShown()) then return end
  local new, spares, best = 0, 0, nil
  for _, it in ipairs(f.items) do
    local res = it.res
    if not it.seen and res then
      -- (counted as the summary line counts them: new cards and prizes, and Spares)
      if (res.k == "card" or res.k == "prize") and it.tag == "new" then new = new + 1 end
      if it.tag == "spare" then spares = spares + 1 end
      if not best or it.r > best then best = it.r end
    end
  end
  local n = 0
  local function chip(text, col)
    n = n + 1
    local c = d.chips[n]
    c.text:SetText(text); c.text:SetTextColor(col[1], col[2], col[3])
    c.w = max(72, plainLen(text) * 7.6 + 32)   -- (1.9.1 review: 24 of room let the pill's end cut into "1 Epic")
    c:SetWidth(c.w)
    c:Show()
  end
  if new > 0 then chip(string.format("%d new", new), CHIP_COL.new) end
  if spares > 0 then chip(string.format("%d %s", spares, spares == 1 and "spare" or "spares"), CHIP_COL.spare) end
  if best then
    local count = 0
    for _, it in ipairs(f.items) do if not it.seen and it.res and it.r == best then count = count + 1 end end
    -- (as the summary line words it: "3 Legendaries", "2 Epics", "1 Rare")
    local name = TCF.RARITY[best].name
    if count ~= 1 then name = name:sub(-1) == "y" and (name:sub(1, -2) .. "ies") or (name .. "s") end
    chip(string.format("%d %s", count, name), chipCol(best))
  end
  for i = n + 1, 3 do d.chips[i]:Hide() end
  -- in a row, centred between the crystal ball and Collect (the gaps shrink before they would touch)
  local left, right = 150, f:GetWidth() - 22 - 138 - 10
  local total = 0
  for i = 1, n do total = total + d.chips[i].w end
  local gap = n > 1 and max(2, min(10, (right - left - total) / (n - 1))) or 0
  local x = left + max(0, (right - left - total - gap * (n - 1)) / 2)
  for i = 1, n do
    local c = d.chips[i]
    c:ClearAllPoints(); c:SetPoint("BOTTOMLEFT", f, "BOTTOMLEFT", x, 22)
    x = x + c.w + gap
  end
end

-- (1.9.1) under the best card of a night deal: its name, and its rarity (and whether it's new)
local TAG_WORD = { new = ", new", gilded = ", Gilded" }
local function showBest(f)
  local d, c = f.night, f.bestCard
  if not (d and d:IsShown() and c and c.item) then return end
  local it = c.item
  local sc = c.slotS or c.s or 1
  d.bestName:ClearAllPoints()
  d.bestName:SetPoint("TOP", f.stage, "CENTER", c.slotX or c.x or 0, (c.slotY or c.y or 0) - c.h * sc / 2 - 6)
  d.bestName:SetText(it.name or "")
  d.bestName:Show()
  local col = chipCol(it.r)
  d.bestRar:SetText(TCF.RARITY[it.r].name .. (TAG_WORD[it.tag] or ""))
  d.bestRar:SetTextColor(col[1], col[2], col[3])
  d.bestRar:Show()
end

create = function()
  local U = TCF.UI
  local f = CreateFrame("Frame", "TapCatForeverFaireReveal", UIParent, U.BT)
  f:SetFrameStrata("FULLSCREEN_DIALOG"); f:SetToplevel(true); f:EnableMouse(true)
  f:SetPoint("CENTER", 0, 30)
  f:SetSize(PANEL.table[1], PANEL.table[2])
  if f.SetBackdrop then f:SetBackdrop(U.BACKDROP_DIALOG) end
  tinsert(UISpecialFrames, "TapCatForeverFaireReveal")
  -- the screen behind the panel dims for a Legendary
  f.dim = f:CreateTexture(nil, "BACKGROUND", nil, -8)
  f.dim:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 0, 0); f.dim:SetPoint("BOTTOMRIGHT", UIParent, "BOTTOMRIGHT", 0, 0)
  f.dim:SetColorTexture(0, 0, 0, 1); f.dim:Hide()
  f.title = U.Text(f, "GameFontNormalLarge"); f.title:SetPoint("TOP", 0, -16)
  -- (1.9.1) the line under the title at night: how many cards were dealt
  f.sub = U.Text(f, "GameFontHighlightSmall"); f.sub:SetPoint("TOP", f.title, "BOTTOM", 0, -2)
  if TCF.UI.Night then TCF.UI.Night.Font(f.sub, "bold", 12); f.sub:SetTextColor(0.77, 0.69, 0.89) end
  f.stage = CreateFrame("Frame", nil, f)
  f.stage:SetPoint("TOP", 0, -42)
  local base = f.stage:GetFrameLevel() or 1
  -- rays behind the big card (a Legendary)
  f.rays = f.stage:CreateTexture(nil, "BACKGROUND"); f.rays:SetSize(300, 300); f.rays:SetPoint("CENTER", 0, HERO_Y)
  f.rays:SetTexture(TCF.ART_PATH .. "fx_rays"); f.rays:SetBlendMode("ADD"); f.rays:SetVertexColor(1, 0.72, 0.2)
  f.rays2 = f.stage:CreateTexture(nil, "BACKGROUND", nil, 1); f.rays2:SetSize(360, 360); f.rays2:SetPoint("CENTER", 0, HERO_Y)
  f.rays2:SetTexture(TCF.ART_PATH .. "fx_rays"); f.rays2:SetBlendMode("ADD"); f.rays2:SetVertexColor(1, 0.5, 0.1)
  f.cards = {}
  for i = 1, POOL do
    local c = makeCard(f, f.stage)
    pcall(c.SetFrameLevel, c, base + 2)
    c.index = i
    f.cards[i] = c
  end
  -- the table darkens under the big card
  f.shadeFrame = CreateFrame("Frame", nil, f.stage); f.shadeFrame:SetAllPoints()
  pcall(f.shadeFrame.SetFrameLevel, f.shadeFrame, base + 10)
  f.shade = f.shadeFrame:CreateTexture(nil, "BACKGROUND"); f.shade:SetAllPoints(); f.shade:SetColorTexture(0, 0, 0, 1); f.shade:Hide()
  f.hero = makeCard(f, f.stage)
  pcall(f.hero.SetFrameLevel, f.hero, base + 14)
  pcall(f.hero.nameHold.SetFrameLevel, f.hero.nameHold, base + 15)
  f.model = CreateFrame("PlayerModel", nil, f.hero); f.model:Hide()
  -- (1.9.2) a companion prize on the big card: fitted for its turning (0.5 +- 0.6, see Animate); the
  -- PlayerModel above is only for a client with no 3D scene
  f.modelBox = TCF.ModelFit and TCF.ModelFit.NewBox(f.hero, { w = 76, h = 76, margin = 2, facing = FACE_MID, sway = FACE_SWAY,
    label = "Faire big card", onMissing = function() if f.modelCard then f.modelCard.icon:Show() end end })
  f.pic = U.ItemPicture and U.ItemPicture(f.hero, 76) or CreateFrame("Frame", nil, f.hero)
  f.pic:Hide()
  f.burst = TCF.FaireBurst(f.stage, 30)
  f.burst:Warm(120)
  -- under the big card: the deck bar and the prize line
  local bar = CreateFrame("Frame", nil, f.stage)
  bar.w = 180
  bar:SetSize(bar.w, 12); bar:SetPoint("TOP", f.stage, "CENTER", 0, HERO_Y - 104)
  bar.bg = bar:CreateTexture(nil, "BACKGROUND"); bar.bg:SetAllPoints(); bar.bg:SetColorTexture(0.08, 0.06, 0.1, 0.9)
  bar.fill = bar:CreateTexture(nil, "ARTWORK"); bar.fill:SetPoint("TOPLEFT"); bar.fill:SetPoint("BOTTOMLEFT")
  bar.fill:SetColorTexture(1, 1, 1, 1); bar.fill:SetWidth(1)
  bar.text = U.Text(bar, "GameFontHighlightSmall"); bar.text:SetPoint("CENTER")
  bar:Hide()
  f.bar = bar
  f.line = U.Text(f.stage, "GameFontHighlight"); f.line:SetPoint("TOP", bar, "BOTTOM", 0, -6); f.line:SetWidth(520)
  f.line:Hide()
  -- Sayge's Reading: the words over the two cards you didn't pick
  f.also = { U.Text(f.stage, "GameFontDisableSmall", "Sayge also saw"), U.Text(f.stage, "GameFontDisableSmall", "Sayge also saw") }
  f.also[1]:Hide(); f.also[2]:Hide()
  -- the Haul's tally jars (results past the 100 on the table)
  f.jars = {}
  for i = 1, 5 do f.jars[i] = makeJar(f, i) end
  -- the odds line sits just over Collect and the summary just over it; both wrap to the panel's width
  f.odds = U.Text(f, "GameFontDisableSmall"); f.odds:SetPoint("BOTTOM", 0, 44)
  f.summary = U.Text(f, "GameFontHighlight"); f.summary:SetPoint("BOTTOM", f.odds, "TOP", 0, 6)
  for _, fs in ipairs({ f.odds, f.summary }) do
    if fs.SetWordWrap then fs:SetWordWrap(true) end
    if fs.SetJustifyH then fs:SetJustifyH("CENTER") end
  end
  -- a finished Gilded deck or Carnival set, in gold over the summary
  f.mile = U.Text(f, "GameFontNormal"); f.mile:SetPoint("BOTTOM", f.summary, "TOP", 0, 6)
  if f.mile.SetWordWrap then f.mile:SetWordWrap(true) end
  if f.mile.SetJustifyH then f.mile:SetJustifyH("CENTER") end
  f.mile:Hide()
  f.hint = U.Text(f, "GameFontDisableSmall"); f.hint:SetPoint("BOTTOM", 0, 20)
  local N = TCF.UI.Night
  if N then
    f.collect = N.Button(f, "Collect", 138, 40, "amber", function() f:Hide() end, 18)
    if f.collect.label.SetFont then f.collect.label:SetFont(N.TITLE_FONT, 20, "") end
    levelUp(f.collect, f, 60)
  else
    f.collect = U.Button(f, "Collect", 110, 24, function() f:Hide() end)
  end
  f.collect:SetPoint("BOTTOM", 0, 14)
  U.Tip(f.collect, function(tt)
    tt:AddLine("Collect", 1, 0.82, 0)
    tt:AddLine(f.mode == "haul" and "Everything is already in your bags. The best of it waits in the loot box, where you can equip it."
      or "Everything is already yours: cards are in the Album, prizes and gear with the cat you dealt for. History lists your last 100 cards.", 1, 1, 1, true)
  end)
  f.hs = {}
  f.items, f.used, f.order, f.legs = {}, 0, {}, {}
  nightDecor(f)

  f:SetScript("OnMouseUp", function(s) s:Click() end)
  f:SetScript("OnHide", function(s)
    if not (s.mode and s.PrintSummary) then return end
    if s.mode == "haul" and not s.handed then s.handed = true; s:HandOff() end
    if not s.printed then s:PrintSummary() end
    setDim(s, 0)
    s.model:Hide()
    if s.modelBox then s.modelBox:Hide() end
  end)
  f:SetScript("OnUpdate", function(s, e)
    if e > 0.1 then e = 0.1 end   -- a hitch never skips a moment
    s.t = s.t + e
    s.burst:Update(e)
    if s.nightOn then s:Motes() end
    if s.rayA > 0 then s.rays:SetRotation(s.t * 0.5); s.rays2:SetRotation(-s.t * 0.3) end
    s:Animate(e)
    if not s.done then
      -- a step that breaks ends the reveal on the spot (everything is already given) and reports once
      local ok, err = pcall(MODES[s.mode].step, s, e)
      if not ok then
        pcall(s.SkipToEnd, s)
        s.done = true
        if geterrorhandler then geterrorhandler()(err) else error(err, 0) end
      end
    end
  end)

  -- the motes of light drift up through the tent and fade at the top (numbers only, no garbage)
  function f:Motes()
    local d = self.night
    local w, h = self:GetWidth(), self:GetHeight()
    for _, m in ipairs(d.motes) do
      local y = (m.fy + self.t * m.sp) % 1
      local x = m.fx + 0.025 * sin(self.t * 0.9 + m.ph)
      m:ClearAllPoints(); m:SetPoint("CENTER", self, "BOTTOMLEFT", 70 + x * (w - 140), 40 + y * (h - 90))
      m:SetAlpha((y < 0.1 and y * 10 or (y > 0.8 and (1 - y) * 5 or 1)) * (0.45 + 0.35 * sin(self.t * 2 + m.ph)))
    end
    d.ballGlow:SetAlpha(0.45 + 0.2 * sin(self.t * 1.7))
  end
  -- the little animations every face-up card keeps: the name pop, the Gilded foil sweep, the deck bar,
  -- a Legendary tile's gold pulse while it waits, the tally jars
  function f:Animate(e)
    for i = 1, self.used do
      local c = self.cards[i]
      self:AnimCard(c, e)
    end
    if self.hero.item and self.hero:IsShown() then self:AnimCard(self.hero, e) end
    if self.model:IsShown() and self.model.SetFacing then self.model:SetFacing(FACE_MID + FACE_SWAY * sin(self.t * 0.9)) end
    if self.modelBox and self.modelBox:IsShown() then self.modelBox:SetFacing(FACE_MID + FACE_SWAY * sin(self.t * 0.9)) end
    local b = self.bar
    if b.t then
      b.t = b.t + e
      local u = min(1, b.t / T.bar)
      b.fill:SetWidth(max(1, b.w * (b.from + (b.to - b.from) * easeOut(u))))
      if u >= 1 then b.t = false end
    end
  end
  function f:AnimCard(c, e)
    if c.lt then
      c.lt = c.lt + e
      local u = min(1, c.lt / T.land)
      nameScale(c, 1.6 - 0.6 * easeOut(u))
      if u >= 1 then c.lt = false end
    end
    if c.gild and c.faceUp then
      c.gild = c.gild + e
      local k = (c.gild % T.shine) / 0.7
      if k < 1 then
        c.shine:Show()
        local u = 0.67 * k
        c.shine:SetTexCoord(u, u + 0.33, 0, 1)
      else c.shine:Hide() end
    end
    if c.waitGold and not c.faceUp then setGlow(c, 5, 0.6 + 0.35 * sin(self.t * 5 * pi)) end
  end
  f:Hide()
  return f
end

---------------------------------------------------------------- start, skip, end
local function reset(f)
  for i = 1, POOL do
    local c = f.cards[i]
    if c.item or c:IsShown() then
      c:Hide()
      c.item, c.faceUp, c.ft, c.lt, c.gild, c.slot, c.waitGold, c.legSounded, c.tagOn, c.dealt = false, false, false, false, false, false, false, false, false, false
      c.quiet, c.short = false, false
      raise(f, c, false)
    end
  end
  local h = f.hero
  h:Hide(); h.item, h.faceUp, h.ft, h.lt, h.gild, h.waitGold, h.legSounded = false, false, false, false, false, false, false
  hideExtras(f)
  for _, j in ipairs(f.jars) do j:Hide(); j.total, j.shown = 0, -1 end
  f.also[1]:Hide(); f.also[2]:Hide()
  f.burst:Clear()
  setDim(f, 0); setRays(f, 0)
  f.t, f.ph, f.pt, f.done, f.handed, f.printed, f.used = 0, nil, 0, false, false, false, 0
  f.hs.active, f.pause, f.lastTick, f.bestItem, f.bestSounded, f.pick = false, 0, -1, nil, false, false
  wipe(f.items); wipe(f.order); wipe(f.legs)
  f.summary:SetText(""); f.odds:SetText(""); f.hint:SetText("")
  f.mile:SetText(""); f.mile:Hide(); f.mileText = nil
  f.collect:Hide()
  if f.night then
    for _, c in ipairs(f.night.chips) do c:Hide() end
    f.night.bestName:Hide(); f.night.bestRar:Hide()
  end
  f.bestCard = nil
end

-- the panel on the screen: centred, scaled down when it is taller than the screen (a high UI scale)
local function fitPanel(f, pw, ph, y)
  f:SetSize(pw, ph)
  if f.night and f.night.lights then f.night.lights:Layout(pw) end
  local ok, uh = pcall(function() return UIParent:GetHeight() end)
  local k = 1
  if ok and type(uh) == "number" and uh > 0 and ph + 2 * y + 16 > uh then k = max(0.5, (uh - 16) / (ph + 2 * y)) end
  if f.SetScale then f:SetScale(k) end
  f:ClearAllPoints(); f:SetPoint("CENTER", 0, y)
end

-- rows: the grid's rows of cards; jars: the tally jars go under it
local function setSize(f, size, rows, jars)
  local pw, ph, sw, sh = PANEL[size][1], PANEL[size][2], STAGE[size][1], STAGE[size][2]
  if size == "grid" then
    sh = max(GRID_MIN_H, (rows or COLS) * TILE_PY + 10)
    ph = 42 + sh + (jars and JARS_H or 0) + GRID_TEXT
  end
  f.size, f.sw, f.sh = size, sw, sh
  fitPanel(f, pw, ph, PANEL_Y[size])
  f.stage:ClearAllPoints(); f.stage:SetPoint("TOP", 0, -42)
  f.stage:SetSize(sw, sh)
  local w = pw - 40
  -- at night Sayge sits in the bottom left corner and Collect in the bottom right, so the words keep to the
  -- middle, over Collect's top
  f.odds:ClearAllPoints(); f.hint:ClearAllPoints(); f.collect:ClearAllPoints()
  if f.nightOn then
    w = pw - 290
    f.odds:SetPoint("BOTTOM", 0, 62)
    f.hint:SetPoint("BOTTOM", 0, 22); f.hint:SetWidth(w)
    f.collect:SetPoint("BOTTOMRIGHT", -22, 14)
  else
    f.odds:SetPoint("BOTTOM", 0, 44)
    f.hint:SetPoint("BOTTOM", 0, 20); f.hint:SetWidth(0)
    f.collect:SetPoint("BOTTOM", 0, 14)
  end
  f.summary:SetWidth(w); f.odds:SetWidth(w); f.mile:SetWidth(w); f.line:SetWidth(min(520, pw - 40))
end

-- (1.9.1) how tall a block of words is: the client measures it; without a client (the tests) a generous guess
-- from its length (cw: a letter's width, lh: a line's height)
local function wordsHeight(fs, text, w, cw, lh)
  if not text or text == "" then return 0 end
  fs:SetWidth(w); fs:SetText(text)
  local h = fs.GetStringHeight and fs:GetStringHeight()
  fs:SetText("")
  if type(h) == "number" and h > 0 then return h end
  return math.ceil(plainLen(text) * cw * 1.1 / w) * lh
end

-- the words a night deal ends with: a finished deck (gold), the summary and the odds line
local function nightWords(f)
  local mile = nil
  for _, it in ipairs(f.items) do if it.mile and not it.seen then mile = mile and (mile .. " " .. it.mile) or it.mile end end
  local ok, o = pcall(TCF.FaireOdds, TCF)
  local hm = wordsHeight(f.mile, mile, NIGHT_TEXT_W, 6.8, 15)
  local hs = wordsHeight(f.summary, TCF:FaireSummary(f.list), NIGHT_TEXT_W, 6.8, 15)
  local ho = wordsHeight(f.odds, ok and o and (o.dealLine or o.line) or "", NIGHT_TEXT_W, 5.8, 12)
  return hm + (hm > 0 and 6 or 0) + hs + 6 + ho
end

-- the night panel for a deal: sh, the cards' height; the words go under them, between Sayge and Collect
local function setNightSize(f, sh)
  local words = nightWords(f)
  local pw = NIGHT_W
  local ph = NIGHT_TOP + sh + max(8 + NIGHT_TEXT_Y + words, NIGHT_FLOOR)
  f.nightWords, f.nightPH = words, ph   -- (tools/tests/test_faire_night.py reads them)
  f.size, f.sw, f.sh = "night", pw - 40, sh
  fitPanel(f, pw, ph, PANEL_Y.grid)
  f.stage:ClearAllPoints(); f.stage:SetPoint("TOP", 0, -NIGHT_TOP)
  f.stage:SetSize(f.sw, sh)
  f.odds:ClearAllPoints(); f.hint:ClearAllPoints(); f.collect:ClearAllPoints()
  f.odds:SetPoint("BOTTOM", 0, NIGHT_TEXT_Y)
  f.hint:SetPoint("BOTTOM", 0, 22); f.hint:SetWidth(NIGHT_TEXT_W)
  f.collect:SetPoint("BOTTOMRIGHT", -22, 14)
  f.summary:SetWidth(NIGHT_TEXT_W); f.odds:SetWidth(NIGHT_TEXT_W); f.mile:SetWidth(NIGHT_TEXT_W)
  f.line:SetWidth(min(520, pw - 40))
end

local function phase(f, ph) f.ph, f.pt = ph, 0 end

-- the best of a list: highest rarity, then something new
local function bestOf(items)
  local best
  for _, it in ipairs(items) do
    if not best or it.r > best.r or (it.r == best.r and it.tag == "new" and best.tag ~= "new") then best = it end
  end
  return best
end

function TCF:PlayFaireReveal(list, kind, extra)
  if type(list) ~= "table" or #list == 0 then return end
  local f = self.faireReveal or create()
  self.faireReveal = f
  TCF.FaireRevealFrame = f
  if f:IsShown() then
    -- a new deal while the last one is still on the table: the last one ends here (it's all given)
    if f.mode == "haul" and not f.handed then f.handed = true; f:HandOff() end
    if not f.printed then f:PrintSummary() end
  end
  reset(f)
  if kind == "haul" then f.mode = "haul"
  elseif kind == "reading" and #list >= 3 then f.mode = "reading"
  elseif #list == 1 then f.mode = "single"
  elseif #list <= max(F.SPREAD, SPREAD_MAX) then f.mode = "spread"
  else f.mode = "grid" end
  f.kind, f.list, f.extra = kind, list, extra
  f.nightOn = f.mode ~= "haul" and f.night ~= nil
  setNight(f, f.nightOn)
  f.sub:SetText(f.nightOn and (f.mode == "spread" or f.mode == "grid") and string.format("%d cards dealt", #list) or "")
  f.quick = self.db.ui.chestAnim == false
  local items = f.items
  for i, x in ipairs(list) do items[i] = f.mode == "haul" and haulItem(x) or faireItem(x) end
  f.bestItem = bestOf(f.mode == "reading" and { items[1] } or items)
  local ok, err = pcall(MODES[f.mode].start, f)
  if not ok then
    f.mode = nil
    f:Hide()
    error(err, 0)
  end
  f:Show()
  return f
end

function TCF:FaireRevealSkip()
  local f = self.faireReveal
  if f and f:IsShown() and not f.done then f:SkipToEnd() end
end

local function frameMethods(f)
  function f:CardClick(c)
    if self.ph == "pick" and c.slot then return self:Pick(c.slot) end
    self:Click()
  end
  function f:Click()
    if self.done or self.ph == "pick" then return end
    local hs = self.hs
    if hs.active and hs.ph == "wait" then hs.go = true; return end
    self:SkipToEnd()
  end
  function f:SkipToEnd()
    if self.done then return end
    self.hs.active = false
    MODES[self.mode].finish(self)
    self:Done()
  end
  function f:Done()
    self.done = true
    self.ph = "done"
    self.hint:SetText("")
    setDim(self, 0)
    MODES[self.mode].summary(self)
    -- a deck or set finished by a card that was skipped past still gets its words
    for _, it in ipairs(self.items) do if not it.seen then showMile(self, it) end end
    self.collect:Show()
    showChips(self)
    showBest(self)
    if not self.bestSounded and self.bestItem then
      local r = self.bestItem.r
      sound(self, r >= 5 and "legendary" or (r >= 4 and "rare" or "loot"), self.bestItem)
    end
    self:PrintSummary()
  end
  -- a line in chat (when chat lines are on) so a reveal closed early still says what it gave
  function f:PrintSummary()
    if self.printed then return end
    self.printed = true
    if self.mode == "haul" then return end   -- "Open all" prints its own line
    local list = self.list
    if self.mode == "reading" then list = { self.list[1] } end
    TCF:Print(TCF:FaireSummary(list))
  end
  -- the Haul's best item goes to the loot box (with Equip), then any other Epic or Legendary loot
  function f:HandOff()
    local show = TCF.ShowLootRevealDirect or TCF.ShowLootReveal
    local best = self.bestItem
    if not (best and best.args and show) then return end
    show(TCF, unpack(best.args, 1, 7))
    local more = 0
    for _, it in ipairs(self.items) do
      if it ~= best and it.r >= 4 and more < 8 then more = more + 1; show(TCF, unpack(it.args, 1, 7)) end
    end
  end
  function f:CardTip(c)
    local it = c.item
    if not (it and c.faceUp) then
      if self.ph == "pick" and c.slot then
        GameTooltip:SetOwner(c, "ANCHOR_RIGHT")
        GameTooltip:AddLine("Pick this card", 1, 0.82, 0)
        GameTooltip:AddLine("The card you pick is yours. All three were dealt at the same odds before you chose, so no pick is better than another.", 1, 1, 1, true)
        GameTooltip:Show()
      end
      return
    end
    GameTooltip:SetOwner(c, "ANCHOR_RIGHT")
    if it.isGear and TCF.GearTooltip then TCF:GearTooltip(GameTooltip, it.thing)
    elseif it.args and TCF.ItemTooltip then TCF:ItemTooltip(GameTooltip, it.thing)
    elseif it.res and it.res.k == "gear" and it.gear and TCF.GearTooltip then TCF:GearTooltip(GameTooltip, it.gear)
    else
      local col = rcol(it.r)
      GameTooltip:AddLine(it.name, col[1], col[2], col[3])
      GameTooltip:AddLine(it.line, 1, 1, 1, true)
      if it.card then
        local have, spares = TCF:FaireCardCopies(it.card.id)
        GameTooltip:AddLine(string.format("%s, %s Deck. You have %d %s%s.", TCF.RARITY[it.r].name, it.deck.name, min(have, 2),
          min(have, 2) == 1 and "copy" or "copies", spares > 0 and string.format(" and %d %s", spares, spares == 1 and "Spare" or "Spares") or ""), 0.8, 0.8, 0.8, true)
      end
    end
    if it.seen then GameTooltip:AddLine("Sayge also saw this card. It was dealt at the same odds as yours, and it isn't yours.", 0.7, 0.7, 0.7, true) end
    GameTooltip:Show()
  end
  function f:Pick(slot)
    MODES.reading.pick(self, slot)
  end
end

do
  local orig = create
  create = function()
    local f = orig()
    frameMethods(f)
    return f
  end
end

-- the summary and the live pity line under a Faire deal
local function faireSummary(f, list)
  f.summary:SetText(TCF:FaireSummary(list))
  local ok, o = pcall(TCF.FaireOdds, TCF)
  f.odds:SetText(ok and o and (o.dealLine or o.line) or "")
end

local function titleFor(f)
  local res = f.list[1]
  if f.mode == "single" then return (res and res.src == "box") and "A Darkmoon Deck Box" or "Sayge's Darkmoon Deck" end
  if f.mode == "spread" then
    return "Sayge turns your cards"
  end
  if f.mode == "reading" then return "Sayge's Reading" end
  return "Sayge turns your cards"
end

local SKIP_HINT = "The glow climbs to each card's true rarity, never higher. Click to skip."

---------------------------------------------------------------- single
MODES.single = {
  start = function(f)
    setSize(f, "table")
    f.title:SetText(titleFor(f))
    local h = f.hero
    layout(h, "big")
    h.item = f.items[1]
    showBack(h)
    h:Show()
    if f.quick then
      place(h, 0, HERO_Y, 1)
      heroStart(f, h, { wait = false, extras = true })
      phase(f, "hero")
      return
    end
    f.hint:SetText(SKIP_HINT)
    -- the deck: the top card (the big one) and four more under it, shuffled at the left
    for i = 1, 4 do
      local c = f.cards[i]
      layout(c, "big")
      c.item = false
      showBack(c)
      place(c, DECK_X, HERO_Y, 0.6)
      c:Show()
    end
    f.used = 4
    place(h, DECK_X, HERO_Y, 0.6)
    setGlow(h, 1, 0)
    f.clicks = 0
    phase(f, "shuffle")
  end,
  step = function(f, e)
    f.pt = f.pt + e
    local t = f.pt
    local h = f.hero
    if f.ph == "shuffle" then
      -- the cards slide on a sine, a soft click each time they cross
      local damp = 1 - 0.5 * t / T.shuffle
      for i = 1, 4 do
        local c = f.cards[i]
        place(c, DECK_X + sin(t * 2 * pi * 2.5 + i * 1.6) * 26 * damp, HERO_Y + i * 2, 0.6)
      end
      place(h, DECK_X + sin(t * 2 * pi * 2.5) * 26 * damp, HERO_Y + 10, 0.6)
      if t >= f.clicks * 0.17 then f.clicks = f.clicks + 1; sound(f, "click") end
      if t >= T.shuffle then phase(f, "deal") end
    elseif f.ph == "deal" then
      local u = min(1, t / T.deal)
      local k = easeOut(u)
      place(h, DECK_X + (0 - DECK_X) * k, HERO_Y + 10 * (1 - k), 0.6 + 0.4 * k)
      for i = 1, 4 do f.cards[i]:SetAlpha(1 - u) end
      if u >= 1 then
        for i = 1, 4 do f.cards[i]:Hide() end
        f.used = 0
        place(h, 0, HERO_Y, 1)
        heroStart(f, h, { wait = true, extras = true })
        phase(f, "hero")
      end
    elseif f.ph == "hero" then
      if heroStep(f, e) or (not f.hs.active) then f:Done() end
    end
  end,
  finish = function(f)
    for i = 1, 4 do f.cards[i]:Hide() end
    f.used = 0
    local h = f.hero
    place(h, 0, HERO_Y, 1)
    finalCard(h)
    heroExtras(f, h, false)
  end,
  summary = function(f)
    local h = f.hero
    if not f.line:IsShown() then heroExtras(f, h, false) end
    if h.item.r >= 5 then setRays(f, 1) end
    local ok, o = pcall(TCF.FaireOdds, TCF)
    f.summary:SetText("")
    f.odds:SetText(ok and o and o.line or "")
  end,
}

---------------------------------------------------------------- a deal of 2 to 15 cards
-- (1.9.1) the best card (the last turned over) large in the middle, glowing, and the rest in a gentle arc
-- under it; returns x, y and the card's scale
local function fanSlot(n, j)
  if j == n then return 0, 58, 1.15 end
  local m = n - 1
  local t = m > 1 and ((j - 1) / (m - 1)) * 2 - 1 or 0
  local spread = min(262, 34 * m)
  local s = m <= 4 and 0.66 or (m <= 8 and 0.58 or 0.5)
  return t * spread, -78 - 14 * t * t, s
end
TCF.FaireFanSlot = fanSlot

-- (1.9.1) at night: the best card (the big card, a little smaller) at the top with its name and rarity under it,
-- the rest in a gentle arc under those. The stage's height, then card j's x, y (from the stage's centre) and scale.
local function arcScale(m) return m <= 4 and 0.66 or (m <= 8 and 0.58 or 0.5) end
local function nightSpreadH(n)
  local bh = SIZES.big[2] * BEST_S.spread
  return 4 + bh + NIGHT_NAME_H + SIZES.mid[2] * arcScale(n - 1) + 12 + 4
end
local function nightFanSlot(n, j, sh)
  local bh = SIZES.big[2] * BEST_S.spread
  if j == n then return 0, sh / 2 - (4 + bh / 2), BEST_S.spread end
  local m = n - 1
  local t = m > 1 and ((j - 1) / (m - 1)) * 2 - 1 or 0
  local s = arcScale(m)
  local ah = SIZES.mid[2] * s
  local top = 4 + bh + NIGHT_NAME_H
  return t * min(246, 36 * m), sh / 2 - (top + ah / 2 + 12 * t * t), s
end
TCF.FaireNightFanSlot = nightFanSlot

-- an arc or grid card at night shows no words (its name is in its tooltip): only a strip, green for a new card
-- and gold for a Gilded copy, along its foot
local function quiet(c)
  c.quiet = true
  c.ribbon:ClearAllPoints()
  c.ribbon:SetSize(c.w * 0.62, 12); c.ribbon:SetPoint("BOTTOM", c, "BOTTOM", 0, 8)
end

MODES.spread = {
  start = function(f)
    local n = #f.items
    local night = f.nightOn
    local sh = nightSpreadH(n)
    if night then setNightSize(f, sh) else setSize(f, "table") end
    f.title:SetText(titleFor(f))
    -- the order on the table: lowest rarity first, so the best card is turned over last
    local order = f.order
    for i = 1, n do order[i] = i end
    table.sort(order, function(a, b)
      local ra, rb = f.items[a].r, f.items[b].r
      if ra ~= rb then return ra < rb end
      return a < b
    end)
    for j = 1, n do
      local c = f.cards[j]
      if night then
        -- the best card large (its deck on its scroll, its name under it), the rest small and quiet
        layout(c, j == n and "big" or "mid")
        if j == n then c.short = true; f.bestCard = c else quiet(c) end
      else
        layout(c, "mid")
      end
      c.item = f.items[order[j]]
      showBack(c)
      if night then c.slotX, c.slotY, c.slotS = nightFanSlot(n, j, sh)
      else c.slotX, c.slotY, c.slotS = fanSlot(n, j) end
      if f.quick then place(c, c.slotX, c.slotY, c.slotS) else place(c, DECK_X, 0, 0.6 * c.slotS); c:SetAlpha(0) end
      c:Show()
    end
    f.used = n
    f.hint:SetText(SKIP_HINT)
    if f.quick then
      -- quick: everything turns over together; a Legendary keeps its 1 second glow first
      for j = 1, n do local c = f.cards[j]; restGlow(c); if c.item.r < 5 then c.ft = 0 end end
      phase(f, "quick")
    else
      phase(f, "fan")
    end
  end,
  step = function(f, e)
    f.pt = f.pt + e
    local t = f.pt
    local n = f.used
    if f.ph == "fan" then
      for j = 1, n do
        local c = f.cards[j]
        local u = min(1, max(0, (t - (j - 1) * T.fanGap) / T.fanMove))
        if u > 0 and not c.dealt then c.dealt = true; sound(f, "click") end
        local k = easeOut(u)
        place(c, DECK_X + (c.slotX - DECK_X) * k, c.slotY * k, (0.6 + 0.4 * k) * c.slotS)
        c:SetAlpha(min(1, u * 3))
      end
      if t >= (n - 1) * T.fanGap + T.fanMove then phase(f, "tells") end
    elseif f.ph == "tells" then
      -- every card's tell lights at once, so a purple shows early
      for j = 1, n do local c = f.cards[j]; tellGlow(c, c.item.r, t) end
      if t >= T.tell then phase(f, "flips") end
    elseif f.ph == "flips" then
      local last = f.cards[n]
      local heroLast = last.item.r >= 4
      local upto = heroLast and n - 1 or n
      local busy = false
      for j = 1, upto do
        local c = f.cards[j]
        if not c.faceUp or c.ft then
          if not c.ft and t >= (j - 1) * T.spreadGap then c.ft = 0 end
          if c.ft then flipStep(f, c, e, T.flip, true) end
          busy = true
        else
          -- still glowing face down: keep the tell's colour steady
        end
      end
      if heroLast and t >= max(0, upto - 1) * T.spreadGap + T.flip then
        -- the best card: the full tell (and a Legendary's hold), a little bigger, the rest dimmed
        raise(f, last, true)
        place(last, last.slotX, last.slotY, last.slotS * 1.08)
        heroStart(f, last, { wait = false })
        phase(f, "hero")
      elseif not busy then
        f:Done()
      end
    elseif f.ph == "hero" then
      if heroStep(f, e) then raise(f, f.cards[n], false); f:Done() end
    elseif f.ph == "quick" then
      local busy = false
      for j = 1, n do
        local c = f.cards[j]
        if c.item.r >= 5 and not c.faceUp and not c.ft then
          setGlow(c, 5, 0.75 + 0.25 * sin(t * 8 * pi))
          if t >= T.quickLeg then c.ft = 0 end
          busy = true
        elseif c.ft then flipStep(f, c, e, T.quickFlip, false); busy = true end
      end
      if not busy then f:Done() end
    end
  end,
  finish = function(f)
    for j = 1, f.used do
      local c = f.cards[j]
      raise(f, c, false)
      place(c, c.slotX, c.slotY, c.slotS or 1)
      finalCard(c)
    end
  end,
  summary = function(f) faireSummary(f, f.list) end,
}

---------------------------------------------------------------- a deal of 16 to 100 (the grid) and the Haul
local function gridPos(n, i)
  local rows = math.ceil(n / COLS)
  local cols = min(COLS, n)
  local row, col = floor((i - 1) / COLS) + 1, (i - 1) % COLS + 1
  return (col - (cols + 1) / 2) * TILE_PX, ((rows + 1) / 2 - row) * TILE_PY, row, col
end

-- the Haul: over 100 results, the best 100 get cards (kept in the order they were opened) and the rest
-- go into the tally jars by rarity
local function haulPick(f)
  local items, n = f.items, #f.items
  if n <= POOL then
    local out = {}
    for i = 1, n do out[i] = items[i] end
    return out
  end
  local idx = {}
  for i = 1, n do idx[i] = i end
  table.sort(idx, function(a, b)
    if items[a].r ~= items[b].r then return items[a].r > items[b].r end
    return a < b
  end)
  local keep = {}
  for k = 1, POOL do keep[idx[k]] = true end
  local out = {}
  for i = 1, n do
    if keep[i] then out[#out + 1] = items[i]
    else local j = f.jars[items[i].r]; j.total = j.total + 1 end
  end
  return out
end

local function gridStart(f)
  local haul = f.mode == "haul"
  local tiles = haul and haulPick(f) or f.items
  local n = #tiles
  local jars = false
  for _, j in ipairs(f.jars) do if j.total > 0 then jars = true end end
  setSize(f, "grid", math.ceil(n / COLS), jars)
  f.used = n
  for i = 1, n do
    local c = f.cards[i]
    layout(c, "tile")
    c.item = tiles[i]
    showBack(c)
    local x, y, row, col = gridPos(n, i)
    place(c, x, y - 10, 1)
    c.row, c.col = row, col
    c:SetAlpha(f.quick and 1 or 0)
    -- a Legendary waits face down, glowing gold, for its own flip after the wave
    if c.item.r >= 5 then c.waitGold = true; f.legs[#f.legs + 1] = i end
    c:Show()
  end
  -- the wave: along the diagonals from the top left
  local order = f.order
  for i = 1, n do if tiles[i].r < 5 then order[#order + 1] = i end end
  table.sort(order, function(a, b)
    local ca, cb = f.cards[a], f.cards[b]
    local da, db = ca.row + ca.col, cb.row + cb.col
    if da ~= db then return da < db end
    return ca.row < cb.row
  end)
  for k, i in ipairs(order) do f.cards[i].waveAt = (k - 1) * T.wave end
  -- the tally jars under the table, only the rarities that have any
  local shown = {}
  for _, j in ipairs(f.jars) do if j.total > 0 then shown[#shown + 1] = j end end
  for k, j in ipairs(shown) do
    j:ClearAllPoints(); j:SetPoint("TOP", f.stage, "BOTTOM", (k - (#shown + 1) / 2) * 64, -16)
    j.count:SetText("0"); j.shown = 0
    j:Show()
  end
  f.wc, f.wi, f.legI = 0, 1, 0
  if haul then
    f.title:SetText(string.format("Your Haul: %d %s", f.extra or n, (f.extra or n) == 1 and "chest" or "chests"))
    f.hint:SetText("Click to skip. Everything is already in your bags.")
  else
    f.title:SetText(titleFor(f))
    f.hint:SetText("Legendaries wait face down, glowing gold, and turn over last. Click to skip.")
  end
  phase(f, "lay")
end

-- (1.9.1) a deal of 16 to 100 at night: the best card large at the top (its name and rarity under it) and the
-- rest in rows of small cards under it, the last row centred. The best card is turned over last, with the
-- full tell (and a Legendary's hold), after the wave and any other Legendaries.
local function nightGridH(n)
  local tiles = n - 1
  local cols = min(NIGHT_COLS, tiles)
  local rows = math.ceil(tiles / cols)
  return 4 + SIZES.big[2] * BEST_S.grid + NIGHT_NAME_H + rows * TILE_PY + 4, cols, rows
end
local function nightGridPos(n, i, sh)
  local _, cols, rows = nightGridH(n)
  local tiles = n - 1
  local row, col = floor((i - 1) / cols) + 1, (i - 1) % cols + 1
  local inRow = row < rows and cols or (tiles - (rows - 1) * cols)
  local top = 4 + SIZES.big[2] * BEST_S.grid + NIGHT_NAME_H
  return (col - (inRow + 1) / 2) * TILE_PX, sh / 2 - (top + (row - 1) * TILE_PY + TILE_PY / 2), row, col
end

local function gridStartNight(f)
  local n = #f.items
  -- the best card goes last; the rest keep the order they were dealt in
  local tiles, best = {}, f.bestItem
  for _, it in ipairs(f.items) do if it ~= best then tiles[#tiles + 1] = it end end
  tiles[#tiles + 1] = best
  local sh = nightGridH(n)
  setNightSize(f, sh)
  f.used = n
  for i = 1, n do
    local c = f.cards[i]
    c.item = tiles[i]
    if i == n then
      layout(c, "big")
      c.short = true
      f.bestCard = c
      c.slotX, c.slotY, c.slotS = 0, sh / 2 - (4 + SIZES.big[2] * BEST_S.grid / 2), BEST_S.grid
      c.row, c.col = 0, 0
    else
      layout(c, "tile")
      local x, y, row, col = nightGridPos(n, i, sh)
      c.slotX, c.slotY, c.slotS = x, y, 1
      c.row, c.col = row, col
      -- a Legendary waits face down, glowing gold, for its own flip after the wave
      if c.item.r >= 5 then f.legs[#f.legs + 1] = i end
    end
    showBack(c)
    place(c, c.slotX, c.slotY, c.slotS)
    if c.item.r >= 5 then c.waitGold = true end
    c:SetAlpha(f.quick and 1 or 0)
    c:Show()
  end
  local order = f.order
  for i = 1, n - 1 do if tiles[i].r < 5 then order[#order + 1] = i end end
  table.sort(order, function(a, b)
    local ca, cb = f.cards[a], f.cards[b]
    local da, db = ca.row + ca.col, cb.row + cb.col
    if da ~= db then return da < db end
    return ca.row < cb.row
  end)
  for k, i in ipairs(order) do f.cards[i].waveAt = (k - 1) * T.wave end
  f.wc, f.wi, f.legI = 0, 1, 0
  f.title:SetText(titleFor(f))
  f.hint:SetText("Legendaries wait face down, glowing gold, and turn over last. Click to skip.")
  phase(f, "lay")
end

-- after the wave and the Legendaries: at night the best card's own moment, then the jars (a Haul) or the end
local function afterWave(f)
  local c = f.bestCard
  if c and not c.faceUp and not f.quick then
    c.waitGold = false
    raise(f, c, true)
    place(c, c.slotX, c.slotY, c.slotS * 1.08)
    heroStart(f, c, { wait = false })
    phase(f, "best")
  else
    phase(f, "tally")
  end
end

-- one Legendary after the wave: the big card over the table, the full tell, hold, flip and landing
local function nextLeg(f)
  f.legI = f.legI + 1
  local i = f.legs[f.legI]
  if not i then return false end
  local h = f.hero
  layout(h, "big")
  h.item = f.cards[i].item
  showBack(h)
  place(h, 0, 10, 1)
  h:Show()
  heroStart(f, h, { wait = false, linger = T.linger, extras = false })
  f.line:ClearAllPoints(); f.line:SetPoint("TOP", h, "BOTTOM", 0, -8)
  f.line:SetText(""); f.line:Show()
  f.legLine = false
  return true
end

local function legDone(f)
  local i = f.legs[f.legI]
  local c = f.cards[i]
  c.waitGold = false
  finalCard(c)
  f.hero:Hide()
  f.line:Hide()
end

local function gridStep(f, e)
  f.pt = f.pt + e
  local t = f.pt
  if f.ph == "lay" then
    if f.quick then
      for i = 1, f.used do local c = f.cards[i]; if c.item.r < 5 then c.ft = 0 end end
      phase(f, "quick")
      return
    end
    local u = min(1, t / T.lay)
    for i = 1, f.used do f.cards[i]:SetAlpha(u) end
    if u >= 1 then sound(f, "click"); phase(f, "wave") end
  elseif f.ph == "wave" then
    -- the wave clock stops for 0.4 s on an Epic
    if f.pause > 0 then f.pause = f.pause - e else f.wc = f.wc + e end
    local order = f.order
    while f.wi <= #order and f.cards[order[f.wi]].waveAt <= f.wc do
      f.cards[order[f.wi]].ft = 0
      f.wi = f.wi + 1
    end
    local busy = f.wi <= #order
    for k = 1, f.wi - 1 do
      local c = f.cards[order[k]]
      if c.ft then
        busy = true
        if flipStep(f, c, e, T.tileFlip, true) and (c.item.r >= 4 or c.item.mile) then f.pause = T.epicPause end
      end
    end
    if not busy then
      if nextLeg(f) then phase(f, "legs") else afterWave(f) end
    end
  elseif f.ph == "best" then
    if heroStep(f, e) then raise(f, f.bestCard, false); phase(f, "tally") end
  elseif f.ph == "legs" then
    if heroStep(f, e) then
      legDone(f)
      if not nextLeg(f) then setDim(f, 0); afterWave(f) end
    elseif f.hs.ph == "land" and not f.legLine then
      f.legLine = true
      f.line:SetText(f.hero.item.line or "")
    end
  elseif f.ph == "quick" then
    local busy = false
    for i = 1, f.used do
      local c = f.cards[i]
      if c.ft then flipStep(f, c, e, T.quickFlip, false); busy = true
      elseif c.waitGold and not c.faceUp then
        busy = true
        if t >= T.quickLeg then c.waitGold = false; c.ft = 0 end
      end
    end
    if not busy then phase(f, "tally") end
  elseif f.ph == "tally" then
    local u = min(1, t / T.tally)
    local any = false
    for _, j in ipairs(f.jars) do
      if j.total > 0 then
        any = true
        local v = floor(j.total * easeOut(u) + 0.5)
        if v ~= j.shown then j.shown = v; j.count:SetText("+" .. v) end
      end
    end
    if not any or u >= 1 then f:Done() end
  end
end

local function gridFinish(f)
  for i = 1, f.used do
    local c = f.cards[i]
    c.waitGold = false
    if f.bestCard then
      raise(f, c, false)
      place(c, c.slotX, c.slotY, c.slotS)
    else
      local x, y = gridPos(f.used, i)
      place(c, x, y - 10, 1)
    end
    finalCard(c)
  end
  f.hero:Hide()
  f.line:Hide()
  for _, j in ipairs(f.jars) do if j.total > 0 then j.shown = j.total; j.count:SetText("+" .. j.total) end end
end

-- "Opened 240 chests: 240 items, 31 new, 1,120 TapCoins, 3 Epic, 1 Legendary (Thunderfury)."
local function haulText(f)
  local new, coins, epic, gear = 0, 0, 0, 0
  local legs = {}
  for _, it in ipairs(f.items) do
    if it.tag == "new" then new = new + 1 end
    coins = coins + (it.coins or 0)
    if it.isGear then gear = gear + 1 end
    if it.r == 4 then epic = epic + 1 elseif it.r >= 5 then legs[#legs + 1] = it.name end
  end
  local bits = { string.format("%d %s", #f.items, #f.items == 1 and "item" or "items"), string.format("%d new", new) }
  if gear > 0 then bits[#bits + 1] = string.format("%d %s of gear", gear, gear == 1 and "piece" or "pieces") end
  if coins > 0 then bits[#bits + 1] = TCF.Commas(coins) .. " TapCoins" end
  if epic > 0 then bits[#bits + 1] = string.format("%d %s", epic, epic == 1 and "Epic" or "Epics") end
  if #legs > 0 then
    local shownLegs = {}
    for k = 1, min(3, #legs) do shownLegs[k] = legs[k] end
    bits[#bits + 1] = string.format("%d %s (%s%s)", #legs, #legs == 1 and "Legendary" or "Legendaries", table.concat(shownLegs, ", "), #legs > 3 and ", ..." or "")
  end
  local chests = f.extra or #f.items
  return string.format("Opened %d %s: %s.", chests, chests == 1 and "chest" or "chests", table.concat(bits, ", "))
end

MODES.grid = {
  start = function(f) if f.nightOn then gridStartNight(f) else gridStart(f) end end,
  step = gridStep, finish = gridFinish,
  summary = function(f) faireSummary(f, f.list) end,
}
MODES.haul = {
  start = gridStart, step = gridStep, finish = gridFinish,
  summary = function(f)
    -- (1.9.2) no hint line under the summary: the Collect button sat on it, and the summary says it all
    -- (the jars' note joins the summary when there are jars)
    f.summary:SetText(haulText(f) .. (#f.items > POOL and " The jars count what didn't fit on the table." or ""))
    f.odds:SetText("")
  end,
}

---------------------------------------------------------------- Sayge's Reading
-- the picked slot gets your card, the other two what Sayge also saw
local function readingDeal(f, slot)
  f.pick = slot
  local k = 2
  for j = 1, 3 do
    local c = f.cards[j]
    if j == slot then c.item = f.items[1] else c.item = f.items[k]; k = k + 1 end
    c.slot = false
  end
end

MODES.reading = {
  start = function(f)
    setSize(f, "table")
    f.title:SetText(titleFor(f))
    for j = 1, 3 do
      local c = f.cards[j]
      layout(c, "read")
      c.item = false
      showBack(c)
      c.slot = j
      c.slotX, c.slotY = (j - 2) * 150, HERO_Y - 10
      place(c, c.slotX, c.slotY, 1)
      setGlow(c, 1, 0)
      c:Show()
    end
    f.used = 3
    f.hint:SetText("Pick a card. It's yours, and Sayge shows you the other two.")
    phase(f, "pick")
  end,
  -- the card you pick gets your card; the other two get what Sayge also saw. All three were dealt
  -- before the pick at the same odds, so which you pick changes nothing; there are no tells before it.
  pick = function(f, slot)
    if f.ph ~= "pick" then return end
    readingDeal(f, slot)
    sound(f, "click")
    f.hint:SetText(SKIP_HINT)
    local mine = f.cards[slot]
    raise(f, mine, true)
    place(mine, mine.slotX, mine.slotY, 1.1)
    heroStart(f, mine, { wait = false })
    phase(f, "hero")
  end,
  step = function(f, e)
    f.pt = f.pt + e
    if f.ph == "hero" then
      if heroStep(f, e) then phase(f, "others") end
    elseif f.ph == "others" then
      local busy = false
      for j = 1, 3 do
        local c = f.cards[j]
        if j ~= f.pick and not c.faceUp and not c.ft and f.pt >= 0.3 then c.ft = 0 end
        if c.ft then flipStep(f, c, e, T.flip, false); busy = true
        elseif j ~= f.pick and not c.faceUp then busy = true end
      end
      if not busy then f:Done() end
    end
  end,
  finish = function(f)
    -- skipped before a pick (the reveal closed, or a new deal came): the middle card is yours
    if not f.pick then readingDeal(f, 2) end
    for j = 1, 3 do
      local c = f.cards[j]
      raise(f, c, false)
      place(c, c.slotX, c.slotY, j == f.pick and 1.1 or 1)
      finalCard(c)
    end
  end,
  summary = function(f)
    local k = 1
    for j = 1, 3 do
      if j ~= f.pick then
        local c = f.cards[j]
        local a = f.also[k]
        a:ClearAllPoints(); a:SetPoint("BOTTOM", c, "TOP", 0, 6); a:Show()
        k = k + 1
      end
    end
    local yours = f.items[1]
    f.summary:SetText(string.format("Yours: %s. Sayge also saw %s and %s.", yours.line, f.items[2].name, f.items[3].name))
    local ok, o = pcall(TCF.FaireOdds, TCF)
    f.odds:SetText(ok and o and o.line or "")
  end,
}
