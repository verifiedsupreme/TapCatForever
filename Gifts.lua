-- TapCatForever: gifts from the TapCat Discord (2.0). The addon has no internet, so a giveaway won on the
-- TapCat Discord is honored in the next patch: the Discord bot writes each winner into giveaways/winners.json,
-- tools/make_gifts.py turns that into GiftsData.lua (TCF.GIFTS), and this file gives the prize when that
-- character logs in. notes/2.0/giveaways.md has the whole story.
--
-- TCF.GIFTS = { { id, k, n, prize, amount or key, note }, ... }
--   id      the giveaway's own id ("2026-12-27-weekly"), unique: what "given" is kept by
--   k       keyHash of the winner's "name-realm": the name in lower case without spaces, "-", the realm in
--           lower case without spaces, hyphens or apostrophes (A-Z and Latin-1's accented capitals are
--           lowered, byte for byte the same here and in the tool)
--   n       keyHash of the name alone, used only while the game won't tell this character's realm
--   prize   "coins" (amount, at most TCF.GIFT_MAX_COINS), "title" (key, TCF.GIFT_TITLES) or "set" (key, TCF.GIFT_SETS)
--   note    the giveaway's name, shown to the player ("Weekly paw giveaway")
-- No name is ever written into the addon in clear.
--
-- Given once: db.giftsGiven[id] (the account's, so another character, even one with the same name on another
-- realm, can't claim it again) and charData.gifts[id] (the character's own). A title or set the account was
-- given comes back quietly if it goes missing (an older version or "Reset your cats" took it).
-- TapCoins go through TCF:AddCoins, so they count in "TapCoins earned" for achievements; nothing that
-- scales reads that number (TCF.giftPaying is true while a gift pays, for anything that ever needs to tell).
--
-- When: at login (after the Welcome back catch-up, so the notice shows on screen), again when the game
-- tells us our own name (Party.lua TCF.LearnSelf), and twice more a little later. One notice on screen, a
-- line on the Welcome back card if that card is due, and a small card over the window: at once if it is
-- open, else the next time it opens (after the Welcome back card, What's new or the welcome tour).
local ADDON, TCF = ...
local floor, max, min = math.floor, math.max, math.min

TCF.GIFT_MAX_COINS = 100000
TCF.GIFT_HOW = "Win a TapCat Discord giveaway"
-- prize key -> title (the picker's "TapCat Discord" group lists them in this order)
TCF.GIFT_TITLES = { title_luckypaw = "the Lucky Paw", title_discordchampion = "Discord Champion" }
TCF.GIFT_TITLE_LIST = { TCF.GIFT_TITLES.title_luckypaw, TCF.GIFT_TITLES.title_discordchampion }
-- prize key -> cosmetic set key (Sets/TapCatDiscord.lua)
TCF.GIFT_SETS = { set_discord = "discord" }
TCF.GIFT_SOURCE = "TapCat Discord giveaway"   -- where the set's pieces came from (ItemSources.lua)
TCF.GIFTS = TCF.GIFTS or {}

local function keyHash(s)
  local x = 5381
  for i = 1, #s do x = (x * 33 + s:byte(i)) % 4294967296 end
  return x
end
TCF.GiftHash = keyHash

local function isSecret(v) return TCF.IsSecret and TCF.IsSecret(v) end
local function plain(v) return type(v) == "string" and v ~= "" and not isSecret(v) end
-- lower case the same way as make_gifts.py, whatever the client's locale: A-Z, and the accented capitals of
-- Latin-1 (UTF-8 C3 80 to C3 9E, not the times sign C3 97), so "\195\137lodie" and "\195\169lodie" match.
-- Explicit byte classes, not %u or %s: those follow the C locale, which could take a byte out of a UTF-8 letter.
local function lowerAZ(s)
  s = s:gsub("[A-Z]", function(c) return string.char(c:byte() + 32) end)
  return (s:gsub("\195([\128-\158])", function(c)
    local b = c:byte()
    if b == 151 then return nil end
    return "\195" .. string.char(b + 32)
  end))
end
local function normName(n) return lowerAZ((n:gsub("[ \t\r\n]", ""))) end
local function normRealm(r) return lowerAZ((r:gsub("[ \t\r\n%-']", ""))) end
TCF.GiftNormName, TCF.GiftNormRealm = normName, normRealm

local function commas(n) return TCF.Commas and TCF.Commas(n) or tostring(n) end

---------------------------------------------------------------- who am I
-- names: this character's name as the keys are made (lower case, no spaces); one, or two while it isn't
-- certain whether the game gave the whole name. realms: the realm as the game tells it, normalized (none
-- on a client that won't say: then the gift is matched by name alone).
function TCF:GiftIdentity()
  local realms, rseen = {}, {}
  local function addRealm(r)
    if not plain(r) or #r > 64 then return end
    local k = normRealm(r)
    if k ~= "" and not rseen[k] then rseen[k] = true; realms[#realms + 1] = k end
  end
  for _, fn in ipairs({ "GetNormalizedRealmName", "GetRealmName" }) do
    local f = _G[fn]
    if f then local ok, v = pcall(f); if ok then addRealm(v) end end
  end
  local ss = TCF.SelfSender
  if plain(ss) then addRealm(ss:match("^[^%-]+%-(.+)$")) end

  local names, nseen = {}, {}
  local function addName(n)
    if not plain(n) or #n > 64 or n:find("[%-|\1-\31\127]") then return end
    local k = normName(n)
    if k ~= "" and not nseen[k] then nseen[k] = true; names[#names + 1] = k end
  end
  -- One name only, so a two-word name can never also claim the gift of a character called by its first word
  -- ("Sir Whiskers" never gets Sir's). The name the game puts on our own messages is certain: it wins.
  if plain(ss) then
    addName(TCF.SelfName and TCF.SelfName())
  else
    local u = UnitName and UnitName("player")
    -- WoW: Forever gives UnitName the first word of a two-word name, and UnitFullName the second word where
    -- the realm goes: a second part that isn't a realm the game told us is the rest of the name
    local ok, a, b = pcall(function() if UnitFullName then return UnitFullName("player") end end)
    if ok and plain(a) and plain(b) and plain(u) and a == u and not u:find(" ", 1, true) and not rseen[normRealm(b)] then addName(a .. b)
    else addName(u) end
  end
  return names, realms
end

-- the gifts for this character in a list of gifts (default TCF.GIFTS and the test boosts' own)
local function validGift(g)
  if type(g) ~= "table" or type(g.id) ~= "string" or g.id == "" or type(g.k) ~= "number" then return false end
  if g.prize == "coins" then
    local a = tonumber(g.amount)
    return a ~= nil and a >= 1 and a <= TCF.GIFT_MAX_COINS and a == floor(a)
  elseif g.prize == "title" then return TCF.GIFT_TITLES[g.key] ~= nil
  elseif g.prize == "set" then
    local sk = TCF.GIFT_SETS[g.key]
    return sk ~= nil and TCF.COSMETIC_SET_BY_KEY and TCF.COSMETIC_SET_BY_KEY[sk] ~= nil
  end
  return false
end
TCF.GiftValid = validGift

function TCF:GiftList()
  local out = {}
  for _, g in ipairs(TCF.GIFTS or {}) do out[#out + 1] = g end
  for _, g in ipairs(self.giftTest or {}) do out[#out + 1] = g end
  return out
end

-- the gifts this character could get (given or not), and whether its name could be read at all
function TCF:GiftsForMe(list)
  local names, realms = self:GiftIdentity()
  if #names == 0 then return {}, false end
  local full, alone = {}, {}
  for _, n in ipairs(names) do
    alone[keyHash(n)] = true
    for _, r in ipairs(realms) do full[keyHash(n .. "-" .. r)] = true end
  end
  local out = {}
  for _, g in ipairs(list or self:GiftList()) do
    if validGift(g) then
      local hit
      if #realms > 0 then hit = full[g.k] else hit = type(g.n) == "number" and alone[g.n] end
      if hit then out[#out + 1] = g end
    end
  end
  return out, true
end

---------------------------------------------------------------- records
local function accountRec(self)
  local db = self.db
  if type(db.giftsGiven) ~= "table" then db.giftsGiven = {} end
  return db.giftsGiven
end
local function charRec(self)
  local ch = self.charData
  if type(ch) ~= "table" then return nil end
  if type(ch.gifts) ~= "table" then ch.gifts = {} end
  return ch.gifts
end
function TCF:GiftGiven(id)
  if not (self.db and id) then return false end
  if accountRec(self)[id] then return true end
  local c = charRec(self)
  return c and c[id] and true or false
end

---------------------------------------------------------------- the prizes
function TCF.GiftSetDef(g)
  local sk = g and TCF.GIFT_SETS[g.key]
  return sk and TCF.COSMETIC_SET_BY_KEY[sk] or nil
end

-- the prize in a few words: "25,000 TapCoins", "New title: the Lucky Paw", "The TapCat Discord Party set for all your cats"
function TCF.GiftPrizeText(g, color)
  local hi, e = color and "|cffffd100" or "", color and "|r" or ""
  if g.prize == "coins" then return hi .. commas(floor(tonumber(g.amount) or 0)) .. " TapCoins" .. e end
  if g.prize == "title" then return "New title: " .. hi .. (TCF.GIFT_TITLES[g.key] or "?") .. e end
  if g.prize == "set" then
    local def = TCF.GiftSetDef(g)
    return "The " .. hi .. (def and def.name or "TapCat Discord") .. e .. " set for all your cats"
  end
  return "?"
end
local function noteOf(g)
  local n = type(g.note) == "string" and g.note or ""
  if n == "" or isSecret(n) then return "a giveaway" end
  return n
end
TCF.GiftNote = noteOf

-- "A gift from the TapCat Discord: Weekly paw giveaway. 25,000 TapCoins."
function TCF.GiftLine(g, color)
  return string.format("A gift from the TapCat Discord: %s. %s.", noteOf(g), TCF.GiftPrizeText(g, color))
end

-- the set to every cat of the account (quiet); returns how many pieces were new
local function giveSet(self, def, note)
  local n = 0
  for _, cl in ipairs(TCF.CLASSES or {}) do
    local cd = self.db.classData and self.db.classData[cl.key]
    if type(cd) == "table" then
      if type(cd.owned) ~= "table" then cd.owned = {} end
      for _, it in ipairs(def.items) do
        if not cd.owned[it.id] then
          cd.owned[it.id] = 1
          n = n + 1
          if self.NoteItemSource then pcall(self.NoteItemSource, self, it.id, note or TCF.GIFT_SOURCE, nil, false, cl.key) end
        end
      end
    end
  end
  return n
end

-- gives one gift (once); true when it was given now
function TCF:GiveGift(g)
  if not (self.db and validGift(g)) or self:GiftGiven(g.id) then return false end
  -- kept first, so nothing can give it twice even if a step below fails
  accountRec(self)[g.id] = { t = time and time() or 0, prize = g.prize, key = g.key, amount = g.amount, note = g.note }
  local c = charRec(self)
  if c then c[g.id] = time and time() or 0 end
  if g.prize == "coins" then
    local n = floor(tonumber(g.amount) or 0)
    self.giftPaying = true
    local ok, err = pcall(self.AddCoins, self, n, true)
    self.giftPaying = nil
    if not ok then error(err, 0) end
    self.db.giftCoins = (tonumber(self.db.giftCoins) or 0) + n
  elseif g.prize == "title" then
    if self.EarnTitle then self:EarnTitle(TCF.GIFT_TITLES[g.key], true) end
  elseif g.prize == "set" then
    giveSet(self, TCF.GiftSetDef(g))
  end
  self:MarkDirty()
  return true
end

-- a title or set the account was given and lost (an older version, "Reset your cats") comes back quietly
function TCF:GiftsRestore()
  if not self.db then return 0 end
  local n = 0
  for _, rec in pairs(accountRec(self)) do
    if type(rec) == "table" then
      if rec.prize == "title" and TCF.GIFT_TITLES[rec.key] then
        local t = TCF.GIFT_TITLES[rec.key]
        if not (type(self.db.titles) == "table" and self.db.titles[t]) then self:EarnTitle(t, true); n = n + 1 end
      elseif rec.prize == "set" then
        local def = TCF.GiftSetDef(rec)
        if def then n = n + giveSet(self, def) end
      end
    end
  end
  return n
end

---------------------------------------------------------------- giving at login
-- gives every gift for this character not given yet: one notice, a Welcome back line, the card.
-- Returns the gifts given now.
function TCF:GiftsCheck()
  if not self.db then return {} end
  local mine = self:GiftsForMe()
  local got = {}
  for _, g in ipairs(mine) do
    if not self:GiftGiven(g.id) then
      local ok, done = pcall(self.GiveGift, self, g)
      if not ok and geterrorhandler then geterrorhandler()(done) end
      if ok and done then got[#got + 1] = g end
    end
  end
  if #got == 0 then return got end
  -- one notice on screen
  local line
  if #got == 1 then line = TCF.GiftLine(got[1], true)
  else
    local bits = {}
    for _, g in ipairs(got) do bits[#bits + 1] = TCF.GiftPrizeText(g, true) end
    line = string.format("%d gifts from the TapCat Discord: %s.", #got, table.concat(bits, ", ", 1, #bits - 1) .. " and " .. bits[#bits])
  end
  if self.Notice then self:Notice(line, "show") elseif self.Print then self:Print(line, true) end
  -- a line on the Welcome back card, when it is due
  if self.AwayAdd and self.AwayDue and self:AwayDue() then
    local plainLine = #got == 1 and TCF.GiftLine(got[1]) or string.format("%d gifts from the TapCat Discord came in.", #got)
    self:AwayAdd("discordgift", { title = "TapCat Discord", icon = "INV_Misc_Gift_02", order = 5 }, plainLine)
  end
  -- the card: now if the window is open, else the next time it opens
  local c = self.charData
  if type(c) == "table" then
    if type(c.giftCard) ~= "table" then c.giftCard = {} end
    for _, g in ipairs(got) do c.giftCard[#c.giftCard + 1] = g.id end
  end
  self.giftCardGifts = self.giftCardGifts or {}
  for _, g in ipairs(got) do self.giftCardGifts[g.id] = g end
  if self.PlaySound then self:PlaySound("ach") end
  if self.cat and self.cat.Celebrate then self.cat:Celebrate("A gift", 0.55, 0.6, 1, "TapCat Discord") end
  if self.RefreshAll then self:RefreshAll() end
  self:GiftCardWait()
  return got
end

---------------------------------------------------------------- the card
-- (in the window's look: a child of the window like the Welcome back card, its size and scale)
local CARD_W, CAT = 380, 130

local function cardGifts(self)
  local c = self.charData
  local ids = type(c) == "table" and type(c.giftCard) == "table" and c.giftCard or {}
  local out, seen = {}, {}
  local all = {}
  for _, g in ipairs(self:GiftList()) do all[g.id] = g end
  for id, g in pairs(self.giftCardGifts or {}) do all[id] = all[id] or g end
  for _, id in ipairs(ids) do
    local g = all[id]
    if not g then
      -- a gift no longer in the data (a later patch left it out): the account's record still says what it was
      local rec = self.db and accountRec(self)[id]
      if type(rec) == "table" then g = { id = id, prize = rec.prize, key = rec.key, amount = rec.amount, note = rec.note } end
    end
    if g and not seen[id] then seen[id] = true; out[#out + 1] = g end
  end
  return out
end

local function createCard(win)
  local U = TCF.UI
  local f = CreateFrame("Frame", "TapCatForeverGiftCard", win, U.BT)
  f:SetSize(CARD_W, 220)
  -- over the window's pages (and the Casino's Solitaire table, about + 400), before the cat is made, so its
  -- layers sit above the card
  if f.SetFrameLevel and win.GetFrameLevel then pcall(f.SetFrameLevel, f, (win:GetFrameLevel() or 1) + 540) end
  if f.SetBackdrop then f:SetBackdrop(U.BACKDROP_DIALOG) end
  if f.SetBackdropBorderColor then f:SetBackdropBorderColor(0.55, 0.6, 1, 1) end
  f:EnableMouse(true)
  f.fill = f:CreateTexture(nil, "BACKGROUND", nil, 1)
  f.fill:SetPoint("TOPLEFT", 11, -12); f.fill:SetPoint("BOTTOMRIGHT", -12, 11)
  f.fill:SetColorTexture(0.07, 0.07, 0.14, 0.97)
  -- a blurple band behind the title
  f.band = f:CreateTexture(nil, "BACKGROUND", nil, 2)
  f.band:SetPoint("TOPLEFT", 11, -12); f.band:SetPoint("TOPRIGHT", -12, -12); f.band:SetHeight(58)
  f.band:SetColorTexture(0.345, 0.396, 0.949, 0.28)
  local veil = CreateFrame("Frame", nil, win)
  veil:SetPoint("TOPLEFT", win, "TOPLEFT", 4, -4); veil:SetPoint("BOTTOMRIGHT", win, "BOTTOMRIGHT", -4, 4)
  veil.tex = veil:CreateTexture(nil, "BACKGROUND"); veil.tex:SetAllPoints(); veil.tex:SetColorTexture(0, 0, 0, 0.55)
  veil:EnableMouse(true)
  veil:Hide()
  f.veil = veil
  f:SetScript("OnShow", function() veil:Show() end)
  f:SetScript("OnHide", function() veil:Hide() end)
  f.close = CreateFrame("Button", nil, f, "UIPanelCloseButton"); f.close:SetPoint("TOPRIGHT", -4, -4)
  f.close:SetScript("OnClick", function() TCF:GiftCardDone() end)
  f.icon = f:CreateTexture(nil, "ARTWORK"); f.icon:SetSize(34, 34); f.icon:SetPoint("TOPLEFT", 24, -22)
  f.icon:SetTexture(TCF.Icon("INV_Misc_Gift_02")); f.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  f.title = U.Text(f, "GameFontNormalLarge", "A gift from the TapCat Discord", "LEFT"); f.title:SetPoint("TOPLEFT", f.icon, "TOPRIGHT", 10, -2)
  f.sub = U.Text(f, "GameFontHighlightSmall", "", "LEFT"); f.sub:SetPoint("TOPLEFT", f.title, "BOTTOMLEFT", 0, -4)
  f.sub:SetWidth(CARD_W - 110)
  if f.sub.SetWordWrap then f.sub:SetWordWrap(false) end
  -- the cat wearing the set (a set prize only)
  f.cat = TCF.CreateCat and TCF.CreateCat(f, CAT, { preview = true }) or nil
  if f.cat and f.cat.frame then
    f.cat.frame:Hide()
    -- feet on the line under it; a piece that reaches far past the cat's square draws it smaller
    f.cat.onLook = function(c) c:FitIn("Gift card", CAT, { top = 8, left = 110, right = 110, bottom = 6 }, "BOTTOM", false) end
  end
  f.rows = {}
  for i = 1, 3 do
    local r = CreateFrame("Frame", nil, f); r:SetSize(CARD_W - 48, 36)
    r.icon = r:CreateTexture(nil, "ARTWORK"); r.icon:SetSize(26, 26); r.icon:SetPoint("LEFT", 0, 0)
    r.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    r.text = U.Text(r, "GameFontHighlight", "", "LEFT"); r.text:SetPoint("TOPLEFT", r.icon, "TOPRIGHT", 10, 2)
    r.text:SetWidth(CARD_W - 48 - 36)
    r.note = U.Text(r, "GameFontDisableSmall", "", "LEFT"); r.note:SetPoint("TOPLEFT", r.text, "BOTTOMLEFT", 0, -3)
    r.note:SetWidth(CARD_W - 48 - 36)
    for _, fs in ipairs({ r.text, r.note }) do if fs.SetWordWrap then fs:SetWordWrap(false) end end
    f.rows[i] = r
  end
  f.more = U.Text(f, "GameFontDisableSmall", "", "CENTER"); f.more:SetWidth(CARD_W - 48)
  f.act = U.Button(f, "Wear the set", 136, 24, function() TCF:GiftCardAct() end)
  f.ok = U.Button(f, "OK", 100, 24, function() TCF:GiftCardDone() end)
  f:Hide()
  return f
end

local function prizeIcon(g)
  if g.prize == "coins" then return TCF.Icon("INV_Misc_Coin_02") end
  if g.prize == "title" then return TCF.Icon("INV_Scroll_03") end
  local def = TCF.GiftSetDef(g)
  return TCF.Icon(def and def.items[1] and def.items[1].icon or "INV_Misc_Gift_02")
end

-- another card or popup is up over the window (the gift card waits for it)
function TCF:GiftCardBlocked()
  if self.welcome and self.welcome:IsShown() then return true end
  if self.welcomeBack and self.welcomeBack:IsShown() then return true end
  if self.awayPending then return true end
  if self.AwayPopupUp and self:AwayPopupUp() then return true end
  local win = self.window
  if win and win.titlePicker and win.titlePicker:IsShown() then return true end
  return false
end

-- shows the card if the window is open and nothing else is up; true when it showed
function TCF:ShowGiftCard()
  local win = self.window
  if not (self.db and win and win:IsShown()) then return false end
  local list = cardGifts(self)
  if #list == 0 then return false end
  if self:GiftCardBlocked() then return false end
  local f = self.giftCard or createCard(win)
  self.giftCard = f
  f.gifts = list
  f.title:SetText(#list == 1 and "A gift from the TapCat Discord" or "Gifts from the TapCat Discord")
  local notes, nseen = {}, {}
  for _, g in ipairs(list) do local n = noteOf(g); if not nseen[n] then nseen[n] = true; notes[#notes + 1] = n end end
  -- one giveaway: its name under the title (each row says its own when there are more)
  f.sub:SetText(#notes == 1 and notes[1] or "Thank you for being part of the TapCat Discord.")
  -- the set on the cat
  local set
  for _, g in ipairs(list) do if g.prize == "set" then set = TCF.GiftSetDef(g) end end
  local y = 80
  if f.cat and f.cat.frame then
    if set then
      local look = self:GetAppearance()
      for _, it in ipairs(set.items) do if self:CanEquip(it) then look[it.slot] = it end end
      f.cat.frame:ClearAllPoints(); f.cat.frame:SetPoint("BOTTOM", f, "TOP", 0, -(y + CAT))
      f.cat:ApplyAppearance(look)
      f.cat.frame:Show()
      y = y + CAT + 6
    else
      f.cat.frame:Hide()
    end
  end
  local shown = min(#list, #f.rows)
  for i, r in ipairs(f.rows) do
    local g = list[i]
    if g and i <= shown then
      r.icon:SetTexture(prizeIcon(g))
      r.text:SetText(TCF.GiftPrizeText(g, true) .. ".")
      r.note:SetText(#notes > 1 and noteOf(g) or (g.prize == "title" and "Choose it any time by clicking your cat's title."
        or g.prize == "set" and "Cosmetic only. Find it in Appearance on every cat."
        or "Added to your TapCoins."))
      r:ClearAllPoints(); r:SetPoint("TOPLEFT", 24, -y)
      r:Show()
      y = y + 40
    else
      r:Hide()
    end
  end
  if #list > shown then
    f.more:SetText(string.format("And %d more. They are all yours already.", #list - shown))
    f.more:ClearAllPoints(); f.more:SetPoint("TOP", f, "TOP", 0, -(y + 2)); f.more:Show()
    y = y + 20
  else f.more:Hide() end
  -- the one extra button: wear the set, or show the title
  local title
  for _, g in ipairs(list) do if g.prize == "title" then title = TCF.GIFT_TITLES[g.key] end end
  f.actKind = set and "set" or (title and "title") or nil
  f.actSet, f.actTitle = set, title
  f.act:ClearAllPoints(); f.ok:ClearAllPoints()
  if f.actKind then
    f.act:SetText(set and "Wear the set" or "Show this title")
    f.act:SetPoint("BOTTOMRIGHT", f, "BOTTOM", -6, 18); f.ok:SetPoint("BOTTOMLEFT", f, "BOTTOM", 6, 18)
    f.act:Show()
  else
    f.act:Hide()
    f.ok:SetPoint("BOTTOM", 0, 18)
  end
  f.cardH = y + 56
  f:SetHeight(f.cardH)
  -- in the window's look: centred, scaled like the Welcome back card, over the window's pages
  f:ClearAllPoints(); f:SetPoint("CENTER", win, "CENTER", 0, 0)
  local scale = TCF.AwayCardScale and TCF.AwayCardScale(win, f.cardH, CARD_W) or 1
  f.cardScale = scale
  if f.SetScale then f:SetScale(scale) end
  if f.SetFrameLevel and win.GetFrameLevel then pcall(f.SetFrameLevel, f, (win:GetFrameLevel() or 1) + 540) end
  if f.veil and f.veil.SetFrameLevel and win.GetFrameLevel then pcall(f.veil.SetFrameLevel, f.veil, (win:GetFrameLevel() or 1) + 539) end
  f:Show()
  if self.PlaySound then self:PlaySound("click") end
  return true
end

-- the card's extra button
function TCF:GiftCardAct()
  local f = self.giftCard
  if not f then return false end
  if f.actKind == "set" and f.actSet then
    for _, it in ipairs(f.actSet.items) do
      if self.db.owned[it.id] and self:CanEquip(it) then
        if TCF.SLOT_BY_KEY[it.slot] and TCF.SLOT_BY_KEY[it.slot].look then self:LookOf()[it.slot] = it.id
        else self:GetLoadout()[it.slot] = it.id end
      end
    end
    self:MarkDirty()
    if self.RefreshAll then self:RefreshAll() end
  elseif f.actKind == "title" and f.actTitle then
    self:SetTitle(f.actTitle)
  end
  return self:GiftCardDone()
end

-- the card is done with: closed, and not shown again
function TCF:GiftCardDone()
  local c = self.charData
  if type(c) == "table" then c.giftCard = nil end
  self.giftCardGifts = nil
  if self.giftCard then self.giftCard:Hide() end
  return true
end

-- waits (every quarter second) until the window is open and nothing else is over it, then shows the card
local waiter
function TCF:GiftCardWait()
  if #cardGifts(self) == 0 then return false end
  if not waiter then
    waiter = CreateFrame("Frame")
    local t = 0
    waiter:SetScript("OnUpdate", function(w, e)
      t = t + e
      if t < 0.25 then return end
      t = 0
      local win = TCF.window
      -- the window is closed: stop until it opens again (its watcher starts this again)
      if not (win and win:IsShown()) then if win and win.giftWatch then w:Hide() end; return end
      if #cardGifts(TCF) == 0 then w:Hide(); return end
      if TCF:ShowGiftCard() then w:Hide() end
    end)
    TCF.giftWaiter = waiter   -- (the test harness drives it)
  end
  waiter:Show()
  return true
end

-- the Welcome back card waits while the gift card is up, as it does for What's new
do
  local up = TCF.AwayPopupUp
  if up then
    function TCF:AwayPopupUp()
      if self.giftCard and self.giftCard:IsShown() then return true end
      return up(self)
    end
  end
end

-- the window opened: a card not seen yet shows (after the Welcome back card and the others)
do
  local create = TCF.CreateWindow
  if create then
    function TCF:CreateWindow(...)
      local r = create(self, ...)
      local win = self.window
      if win and not win.giftWatch then
        win.giftWatch = CreateFrame("Frame", nil, win)
        win.giftWatch:SetScript("OnShow", function() TCF:GiftCardWait() end)
        win.giftWatch:SetScript("OnHide", function() if TCF.giftCard then TCF.giftCard:Hide() end end)
      end
      return r
    end
  end
end

---------------------------------------------------------------- when
local function check()
  if not TCF.db then return end
  local ok, err = pcall(TCF.GiftsRestore, TCF)
  if not ok and geterrorhandler then geterrorhandler()(err) end
  ok, err = pcall(TCF.GiftsCheck, TCF)
  if not ok and geterrorhandler then geterrorhandler()(err) end
end
TCF.GiftsLoginCheck = check

do
  local ev = CreateFrame("Frame")
  ev:RegisterEvent("PLAYER_LOGIN")
  ev:SetScript("OnEvent", function()
    -- (this file loads after WelcomeBack.lua: the login catch-up is over, so the notice shows on screen)
    check()
    -- the name may not be readable yet: again in a little while
    if C_Timer and C_Timer.After then
      C_Timer.After(20, check)
      C_Timer.After(90, check)
    end
  end)
  -- the game told us our own name (a party message came back): it may be the whole two-word name
  local learn = TCF.LearnSelf
  if learn then
    TCF.LearnSelf = function(...)
      local r = learn(...)
      if TCF.db and TCF.awayReady then
        local ok, err = pcall(TCF.GiftsCheck, TCF)
        if not ok and geterrorhandler then geterrorhandler()(err) end
      end
      return r
    end
  end
end

---------------------------------------------------------------- /tcf giftname
-- what this character's name and realm look like to the addon, to give the TapCat Discord when you win
function TCF:GiftNameLine()
  -- the name: the whole name from our own messages, else UnitName (with the second word WoW: Forever puts where
  -- the realm goes, when that isn't a realm the game told us)
  local realm
  for _, fn in ipairs({ "GetRealmName", "GetNormalizedRealmName" }) do
    local f = _G[fn]
    if not realm and f then local ok, v = pcall(f); if ok and plain(v) then realm = v end end
  end
  local ss = TCF.SelfSender
  if not realm and plain(ss) then realm = ss:match("^[^%-]+%-(.+)$") end
  -- (the same one name GiftIdentity matches by)
  local name
  if plain(ss) then
    local own = TCF.SelfName and TCF.SelfName()
    if plain(own) then name = own end
  else
    local u = UnitName and UnitName("player")
    local ok, a, b = pcall(function() if UnitFullName then return UnitFullName("player") end end)
    local _, realms = self:GiftIdentity()
    local isRealm = false
    for _, r in ipairs(realms) do if plain(b) and normRealm(b) == r then isRealm = true end end
    if ok and plain(a) and plain(b) and plain(u) and a == u and not u:find(" ", 1, true) and not isRealm then name = a .. " " .. b
    elseif plain(u) then name = u end
  end
  if not name then return "Your character's name can't be read yet. Try again in a moment." end
  local given = 0
  for _ in pairs(self.db and accountRec(self) or {}) do given = given + 1 end
  local tail = given > 0 and string.format(" Gifts received on this account: %d.", given) or ""
  if not realm then
    return string.format("For TapCat Discord giveaways this character is %s. The game doesn't tell addons your realm here, so give the realm you see in game.%s", name, tail)
  end
  return string.format("For TapCat Discord giveaways this character is %s on %s.%s", name, realm, tail)
end
do
  local orig = SlashCmdList and SlashCmdList.TAPCATFOREVER
  if orig and not TCF.giftSlash then
    TCF.giftSlash = true
    local WORDS = { giftname = true, gift = true, gifts = true, giveaway = true }
    SlashCmdList.TAPCATFOREVER = function(msg, ...)
      local cmd = (msg or ""):lower():match("^%s*(%S*)")
      if WORDS[cmd] and TCF.db then TCF:Chat(TCF:GiftNameLine()); return end
      return orig(msg, ...)
    end
  end
end

---------------------------------------------------------------- test boosts (TestTools.lua, test mode only)
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  -- a gift for this character, as if the next patch had it in GiftsData.lua
  local function testGift(self, prize, key, amount, note)
    local names, realms = self:GiftIdentity()
    if #names == 0 then return false end
    self.giftTest = self.giftTest or {}
    local id = string.format("test-%s-%d", prize, #self.giftTest + 1 + floor((time and time() or 0) % 100000))
    local g = { id = id, k = keyHash(names[1] .. "-" .. (realms[1] or "")), n = keyHash(names[1]), prize = prize, key = key, amount = amount, note = note }
    self.giftTest[#self.giftTest + 1] = g
    return #self:GiftsCheck() > 0
  end
  R("TapCat Discord", "giftcoins", "Gift: 25,000 TapCoins (Weekly paw giveaway)", function(self)
    return testGift(self, "coins", nil, 25000, "Weekly paw giveaway")
  end)
  R("TapCat Discord", "gifttitle", "Gift: the title the Lucky Paw", function(self)
    return testGift(self, "title", "title_luckypaw", nil, "Lucky paw raffle")
  end)
  R("TapCat Discord", "giftchamp", "Gift: the title Discord Champion", function(self)
    return testGift(self, "title", "title_discordchampion", nil, "Server birthday contest")
  end)
  R("TapCat Discord", "giftset", "Gift: the TapCat Discord Party set", function(self)
    return testGift(self, "set", "set_discord", nil, "Holiday party giveaway")
  end)
  -- forget every gift this account and character were given (the prizes stay), and the test gifts
  R("TapCat Discord", "giftforget", "Gift: forget given gifts", function(self)
    self.db.giftsGiven = nil
    if type(self.charData) == "table" then self.charData.gifts = nil; self.charData.giftCard = nil end
    self.giftTest, self.giftCardGifts = nil, nil
    if self.giftCard then self.giftCard:Hide() end
    return true
  end)
  -- take the giveaway titles and set away again (and forget them, so they don't come back)
  R("TapCat Discord", "giftclear", "Gift: take the titles and set away", function(self)
    local def = TCF.COSMETIC_SET_BY_KEY.discord
    for _, cl in ipairs(TCF.CLASSES) do
      local cd = self.db.classData[cl.key]
      if type(cd) == "table" and type(cd.owned) == "table" and def then
        for _, it in ipairs(def.items) do cd.owned[it.id] = nil end
      end
    end
    if type(self.db.titles) == "table" then
      for _, t in pairs(TCF.GIFT_TITLES) do self.db.titles[t] = nil; if self.db.titleSel == t then self.db.titleSel = nil end end
    end
    for id, rec in pairs(type(self.db.giftsGiven) == "table" and self.db.giftsGiven or {}) do
      if type(rec) == "table" and rec.prize ~= "coins" then self.db.giftsGiven[id] = nil end
    end
    self:MarkDirty()
    return true
  end)
end
