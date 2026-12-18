-- TapCatForever: the Darkmoon Faire (1.8.0), its core. Prize Tickets and the Ticket Jar, Sayge's Darkmoon
-- Deck (draws, odds, pity and the featured prize), what a draw gives, the Album (Gilded copies and spares),
-- Professor Paleo's deck turn-ins and re-deals, Lhara's Curios and Sayge's Reading. The data is in
-- FaireData.lua. Everything here is the account's (db.faire), except Sayge's Dark Fortunes, which belong
-- to the cat that got them (classData[class].faireFortune).
--
-- Fairness and save safety: draws use their own Park-Miller streams (db.faire.seed for the deck,
-- seedRead for Sayge's Reading, seedBox for Deck Boxes; the same generator as Core.lua's seededRandom),
-- never math.random. Each card takes exactly one number from its stream and rolls everything else from
-- a short stream of its own seeded by that number, so the next card's numbers never depend on which cat
-- it was dealt for, what the card held, or whether a Reading or a Deck Box came first. A brand new seed
-- comes from the save as it was loaded (TCF.faireLoadKey), so it is the same again after a crash.
-- TCF:FaireDraw spends the tickets, rolls each card, saves the seed, pity, tokens and results and gives
-- every prize before the reveal starts, so a reload or a crash in the middle of a reveal loses nothing,
-- and a crash before the game saves comes back to the same seed: the same cards again, never a reroll.
--
--   TCF:AddTickets(n, source, jar)   tickets from play; jar = true for idle and per-cat sources (30 a day)
--   TCF:FaireOdds()                  the next draw's odds: the table the roll reads and the text shown
--   TCF:FaireDraw(n, class)          n draws (1 to 100) for class's cat (default: the "Deal for" cat)
--   TCF:FaireReading(class)          Sayge's free card of the day
--   TCF:FaireOpenDeckBox(class)      a Darkmoon Deck Box: one draw, Epic or better
--   TCF:FaireUseFortune(kind, class) starts a banked Dark Fortune (2 hours) for class's cat
local ADDON, TCF = ...

local floor, min, max = math.floor, math.min, math.max
local HUGE = math.huge
local F = TCF.FAIRE

local function today() return date("%Y%m%d") end
local function now() return (GetServerTime and GetServerTime()) or time() end

-- the day by the server's clock where the game has one ("YYYYMMDD"): moving the computer's clock doesn't
-- change it
local function serverDay() return date("%Y%m%d", now()) end
TCF.FaireServerDay = serverDay
-- A daily limit stored with the day d starts over only on a later server day, so moving a clock back and
-- forth never opens it again. Returns the new day when it starts over, else nil. A day more than two
-- ahead of the server's can only come from an older save written with a moved clock: it counts as none.
-- (1.9.0: was more than one. The day is written in the computer's time zone, and time zones span 26 hours,
-- so a day one or two ahead can come from changing the time zone: counting that as none let a player
-- switch time zones back and forth for a new day each time.)
-- (Silas's Purse, the free reroll, the Ticket Jar, hand-reeled bottles, Sayge's Reading, the bounty list,
-- the login treat, the Casino's lucky odds)
local function newDay(d)
  local sd = serverDay()
  if type(d) ~= "string" or d < sd or d > date("%Y%m%d", now() + 2 * 86400 + 3600) then return sd end
  return nil
end
TCF.FaireNewDay = newDay

-- a whole number in [lo, hi] from anything a save might hold
local function int(v, lo, hi)
  v = tonumber(v)
  if not v or v ~= v or v == HUGE or v == -HUGE then v = lo or 0 end
  v = floor(v)
  if lo and v < lo then v = lo end
  if hi and v > hi then v = hi end
  return v
end
local function tbl(t) return type(t) == "table" and t or {} end

---------------------------------------------------------------- saved state
local PARK = 2147483647
local SUB = 48271   -- a card's own short stream: Park-Miller with the other standard multiplier

-- a seed in [1, PARK - 1] from a string
local function hashSeed(str)
  local h = 5381
  for i = 1, #str do h = (h * 33 + str:byte(i)) % PARK end
  for _ = 1, 3 do h = (h * 16807 + 12345) % PARK end
  return h >= 1 and h or 1
end
TCF.FaireHashSeed = hashSeed

-- What a brand new seed is made from: the account's numbers as the save was loaded (TapCatForeverDB,
-- read at ADDON_LOADED before anything at login changes them). A crash before the game saves loads the
-- same save, so it makes the same seed: even the very first draws can't be rerolled. A brand new
-- account (all zero) adds the character's name so new players don't all share one seed.
local function loadKey(sv)
  if type(sv) ~= "table" then return nil end
  local st = rawget(sv, "stats")
  st = type(st) == "table" and st or {}
  local nums = { rawget(sv, "taps"), rawget(sv, "coinsEarned"), rawget(sv, "coinsSpent"), rawget(st, "chests"), rawget(st, "drops") }
  local bits, any = {}, false
  for i = 1, 5 do
    local x = tonumber(nums[i]) or 0
    if x ~= x or x == HUGE or x == -HUGE then x = 0 end
    if x ~= 0 then any = true end
    bits[i] = string.format("%.0f", x)
  end
  if not any then
    local name = UnitName and UnitName("player")
    local realm = GetRealmName and GetRealmName()
    bits[#bits + 1] = (type(name) == "string" and name or "") .. "-" .. (type(realm) == "string" and realm or "")
  end
  return table.concat(bits, ":")
end
TCF.FaireLoadKey = loadKey

local function freshSeed(self)
  if not TCF.faireLoadKey then TCF.faireLoadKey = loadKey(rawget(_G, "TapCatForeverDB")) or loadKey(self.db) or "tapcat" end
  return hashSeed("faire:" .. TCF.faireLoadKey)
end

local function validSeed(s)
  s = tonumber(s)
  return s and s == s and s >= 1 and s < PARK and s == floor(s)
end

local function cleanSet(t, valid)
  t = tbl(t)
  for k, v in pairs(t) do if not valid[k] or not v then t[k] = nil end end
  return t
end

local function repairCards(f)
  local album, spares = tbl(f.album), tbl(f.spares)
  for id, n in pairs(album) do
    if not F.CARD_BY_ID[id] then album[id] = nil else album[id] = int(n, 0, 2); if album[id] == 0 then album[id] = nil end end
  end
  for id, n in pairs(spares) do
    if not F.CARD_BY_ID[id] then spares[id] = nil else spares[id] = int(n, 0); if spares[id] == 0 then spares[id] = nil end end
  end
  -- a spare without a Gilded copy (an odd save) fills the album first
  for id, n in pairs(spares) do
    while n > 0 and (album[id] or 0) < 2 do album[id] = (album[id] or 0) + 1; n = n - 1 end
    spares[id] = n > 0 and n or nil
  end
  f.album, f.spares = album, spares
end

local function repairHistory(f)
  local h, out = tbl(f.history), {}
  for _, e in ipairs(h) do
    if type(e) == "table" and tonumber(e.r) and e.k then out[#out + 1] = e end
  end
  while #out > F.HISTORY do table.remove(out, 1) end
  f.history = out
end

local function repair(self, f)
  f.tickets, f.tokens, f.deckBoxes = int(f.tickets, 0), int(f.tokens, 0), int(f.deckBoxes, 0)
  if not validSeed(f.seed) then f.seed = freshSeed(self) end
  -- the Reading and Deck Boxes have streams of their own, so doing one first never moves the deck's
  if not validSeed(f.seedRead) then f.seedRead = hashSeed("read:" .. f.seed) end
  if not validSeed(f.seedBox) then f.seedBox = hashSeed("box:" .. f.seed) end
  local p = tbl(f.pity)
  p.l, p.e, p.r = int(p.l, 0, F.LEG_HARD - 1), int(p.e, 0, F.EPIC_HARD - 1), int(p.r, 0, F.RARE_EVERY - 1)
  p.guar = p.guar and true or nil
  -- where the last Legendary and the last Epic or better landed: card `at` of an `of`-card deal
  for _, k in ipairs({ "lastLeg", "lastEpic" }) do
    local s = p[k]
    if type(s) == "table" and tonumber(s.at) and tonumber(s.of) then
      local of = int(s.of, 1, F.DEAL_MAX)
      p[k] = { at = int(s.at, 1, of), of = of, t = int(s.t, 0) }
    else
      p[k] = nil
    end
  end
  f.pity = p
  local jar = tbl(f.jar)
  jar.day = type(jar.day) == "string" and jar.day or ""
  jar.n = int(jar.n, 0, F.JAR_CAP)
  f.jar = jar
  repairCards(f)
  f.prizes = cleanSet(f.prizes, F.PRIZE_BY_ID)
  f.decks = cleanSet(f.decks, F.DECK_BY_KEY)
  f.gilded = cleanSet(f.gilded, F.DECK_BY_KEY)
  f.backs = cleanSet(f.backs, F.BACK_BY_KEY)
  for _, b in ipairs(F.BACKS) do if b.free then f.backs[b.key] = true end end
  if not (type(f.back) == "string" and f.backs[f.back]) then f.back = F.BACKS[1].key end
  f.readingDay = type(f.readingDay) == "string" and f.readingDay or ""
  repairHistory(f)
  local st = tbl(f.stats)
  for _, k in ipairs({ "draws", "legendaries", "featured", "earned", "spent", "jarCoins" }) do st[k] = int(st[k], 0) end
  f.stats = st
  local by = tbl(f.earnedBy)
  for k, v in pairs(by) do if type(k) ~= "string" then by[k] = nil else by[k] = int(v, 0) end end
  f.earnedBy = by
  if f.dealFor ~= nil and not (type(f.dealFor) == "string" and self.db.classData[f.dealFor]) then f.dealFor = nil end
  f.shift = int(f.shift, 0, 1000)
  if f.shift == 0 then f.shift = nil end
  -- old pouches, the trade allowance and the hand-bottle count (FairePouches.lua)
  if TCF.FaireRepairPouches then TCF.FaireRepairPouches(self, f) end
  -- the bounties' Purse and rerolls, the Time-Lock Coffer and the punch card (FaireBounties.lua)
  if TCF.FaireRepairBounties then TCF.FaireRepairBounties(self, f) end
  -- the banner the Faire view last showed (UI_Faire.lua)
  if TCF.FaireRepairView then TCF.FaireRepairView(self, f) end
end

-- the account's Faire, repaired once per load (an older save has none; a broken one is cleaned)
function TCF:FaireState()
  local db = self.db
  local f = db.faire
  if type(f) ~= "table" then f = {}; db.faire = f end
  if self.faireChecked ~= f then
    repair(self, f)
    self.faireChecked = f
    self:FaireSyncPrizes()
  end
  return f
end

---------------------------------------------------------------- Prize Tickets and the Ticket Jar
-- the Jar's count today (it empties at the daily reset)
function TCF:FaireJar()
  local f = self:FaireState()
  local d = newDay(f.jar.day)
  if d then f.jar.day, f.jar.n = d, 0 end
  return f.jar.n, F.JAR_CAP
end

-- Gives Prize Tickets earned by play. Direct sources (one-time or hand actions) pay in full; jar = true
-- (idle and per-cat sources) pays into the account's Ticket Jar, up to 30 tickets a day: past that the
-- source pays F.JAR_OVERFLOW_COINS TapCoins instead (20 since 1.9.0), unless noCoins (hand-reeled bottles past
-- the 2 a day, 1.9.1). Returns tickets given, TapCoins given.
-- The Casino never calls this, and nothing sells tickets for TapCoins.
function TCF:AddTickets(n, source, jar, noCoins)
  n = int(n, 0, 100000)
  if n <= 0 or not self.db then return 0, 0 end
  local f = self:FaireState()
  local give, coins = n, 0
  if jar then
    local have = self:FaireJar()
    give = min(n, F.JAR_CAP - have)
    f.jar.n = have + give
    if give < n and not noCoins then coins = F.JAR_OVERFLOW_COINS end
  end
  if give > 0 then
    f.tickets = f.tickets + give
    f.stats.earned = f.stats.earned + give
    local key = type(source) == "string" and source:sub(1, 24) or "other"
    f.earnedBy[key] = (f.earnedBy[key] or 0) + give
  end
  if coins > 0 then
    self:AddCoins(coins)
    f.stats.jarCoins = f.stats.jarCoins + coins
  end
  self:MarkDirty()
  return give, coins
end

function TCF:FaireTickets() return self:FaireState().tickets end
function TCF:FaireTokens() return self:FaireState().tokens end

---------------------------------------------------------------- the seeded stream
-- Park-Miller, as Core.lua's seededRandom, but it reads and writes db.faire.seed on every number, so
-- the saved seed is always where the last draw left it. Numbers are in (0, 1).
local function stream(f)
  return function()
    local s = (f.seed * 16807) % PARK
    f.seed = s
    return s / PARK
  end
end
TCF.FaireStream = stream

-- One card's numbers: one step of the save's stream f[key] seeds a short stream of the card's own (the
-- other multiplier, so it never runs along the save's stream). However many numbers a card uses (a
-- gear prize that fits or not, a Trade Gold prize or TapCoins), the next card starts from the same place.
local function cardStream(f, key)
  local s = (f[key] * 16807) % PARK
  f[key] = s
  return function()
    s = (s * SUB) % PARK
    return s / PARK
  end
end
TCF.FaireCardStream = cardStream

---------------------------------------------------------------- the banner (fortnights)
local function dayNumber(key)
  if type(key) == "number" then return floor(key / 86400) end   -- (1.9.0) a week start in server seconds
  local y, m, d = tostring(key or ""):match("^(%d%d%d%d)(%d%d)(%d%d)$")
  if not y then return nil end
  return floor(time({ year = tonumber(y), month = tonumber(m), day = tonumber(d), hour = 12 }) / 86400)
end

local function liveFeatured()
  local out = {}
  for _, p in ipairs(F.FEATURED) do if not p.later then out[#out + 1] = p end end
  return out
end

-- the fortnight's index (0 from F.EPOCH), changing on every second quest-week Tuesday
function TCF:FaireFortnight()
  local wk = TCF.QuestWeekKey and TCF.QuestWeekKey()
  local dn, ep = dayNumber(wk), dayNumber(F.EPOCH)
  local idx = 0
  if dn and ep and dn > ep then idx = floor(floor((dn - ep) / 7) / 2) end
  local f = self.db and self.db.faire
  return idx + (type(f) == "table" and tonumber(f.shift) or 0)
end

-- what fortnight idx features: its Legendary and two Carnival Epics
function TCF.FaireBannerOf(idx)
  idx = max(0, floor(tonumber(idx) or 0))
  local live = liveFeatured()
  local n = #F.CARNIVAL
  return {
    index = idx,
    legendary = live[(idx % #live) + 1],
    epics = { F.CARNIVAL[((2 * idx) % n) + 1], F.CARNIVAL[((2 * idx + 1) % n) + 1] },
  }
end
function TCF:FaireBanner(ahead) return TCF.FaireBannerOf(self:FaireFortnight() + (ahead or 0)) end

-- days until the next banner (the next second Tuesday)
function TCF:FaireBannerDaysLeft()
  local wk = TCF.QuestWeekKey and TCF.QuestWeekKey()
  local dn, ep = dayNumber(wk), dayNumber(F.EPOCH)
  local td = dayNumber(today())
  if not (dn and ep and td) then return 14 end
  if dn <= ep then return max(1, ep + 14 - td) end
  local since = dn > ep and (floor((dn - ep) / 7) % 2) * 7 or 0
  return max(1, dn - since + 14 - td)
end

-- prizes featured before this fortnight (Lhara sells the ones you missed); never the current ones
function TCF:FairePastPrizes()
  local cur = self:FaireFortnight()
  local curB = TCF.FaireBannerOf(cur)
  local seen, legs, epics = {}, {}, {}
  local skip = { [curB.legendary.id] = true, [curB.epics[1].id] = true, [curB.epics[2].id] = true }
  -- (stops once every prize the rotation can show has been found, so it rarely walks all 64)
  local target, found = #liveFeatured() + #F.CARNIVAL - 3, 0
  for i = cur - 1, max(0, cur - 64), -1 do
    local b = TCF.FaireBannerOf(i)
    for k = 1, 3 do
      local p = k == 1 and b.legendary or b.epics[k - 1]
      if not seen[p.id] and not skip[p.id] then
        seen[p.id] = true; found = found + 1
        if p.rarity == 5 then legs[#legs + 1] = p else epics[#epics + 1] = p end
      end
    end
    if found >= target then break end
  end
  return legs, epics
end

-- past featured Legendaries the account doesn't have (a Legendary that isn't featured can give one)
function TCF.FaireMissedLegendaries(self, f)
  local out = {}
  for _, p in ipairs((self:FairePastPrizes())) do if not f.prizes[p.id] then out[#out + 1] = p end end
  return out
end

---------------------------------------------------------------- odds and pity
-- The chance of each rarity (1 Common .. 5 Legendary) for the next draw, from the pity counters
-- p = { l, e, r } (draws since the last Legendary, Epic or better, Rare or better). mode "box": a Deck
-- Box (Epic or better). This is the one table the roll reads and the Odds panel shows.
function TCF.FaireOddsFor(p, mode)
  local B = F.BASE
  local l = (p.l or 0) + 1
  local pL = B[5]
  if l >= F.LEG_SOFT then pL = min(1, B[5] + F.LEG_STEP * (l - F.LEG_SOFT + 1)) end
  local rest = 1 - pL
  local o = { 0, 0, 0, 0, pL }
  if mode == "box" or (p.e or 0) + 1 >= F.EPIC_HARD then
    o[4] = rest
  elseif (p.r or 0) + 1 >= F.RARE_EVERY then
    o[3] = rest * B[3] / (B[3] + B[4])
    o[4] = rest * B[4] / (B[3] + B[4])
  else
    for k = 1, 4 do o[k] = rest * B[k] / (1 - B[5]) end
  end
  return o
end

-- the rarity a number u in [0, 1) lands on: Legendary first, then Epic, Rare, Uncommon, Common
function TCF.FaireRollRarity(o, u)
  local acc = 0
  for r = 5, 1, -1 do
    acc = acc + (o[r] or 0)
    if u < acc then return r end
  end
  for r = 1, 5 do if (o[r] or 0) > 0 then return r end end
  return 1
end

-- moves the pity counters on after a draw of rarity r; a Legendary also settles the featured 50/50
-- (one more number from the stream unless the featured prize is already promised). Returns featured.
function TCF.FaireAdvancePity(p, r, rnd)
  p.l, p.e, p.r = (p.l or 0) + 1, (p.e or 0) + 1, (p.r or 0) + 1
  if r >= 3 then p.r = 0 end
  if r >= 4 then p.e = 0 end
  if r < 5 then return false end
  p.l = 0
  if p.guar or rnd() < F.FEATURED_CHANCE then p.guar = nil; return true end
  p.guar = true
  return false
end

-- Sayge's Promise counts every card after the last Legendary (key "l") or Epic or better ("e"), the rest
-- of that deal included. When that card had more after it in its deal and nothing has been drawn since,
-- this gives at, of, after (card `at` of an `of`-card deal, `after` cards counted since); else nil.
function TCF.FaireSinceLast(p, key)
  local s = type(p) == "table" and p[key == "e" and "lastEpic" or "lastLeg"]
  if type(s) ~= "table" or not (tonumber(s.at) and tonumber(s.of)) then return nil end
  local after = s.of - s.at
  if after < 1 or p[key == "e" and "e" or "l"] ~= after then return nil end
  return s.at, s.of, after
end

-- the words for it (nil: nothing to say). short: the line under a deal
function TCF.FaireSinceText(p, key, short)
  local at, of, after = TCF.FaireSinceLast(p, key)
  if not at then return nil end
  local name = key == "e" and "Epic or better" or "Legendary"
  if short then
    if key == "e" then return string.format("%d %s since your last one", after, after == 1 and "card" or "cards") end
    return string.format("Sayge's Promise starts again from your Legendary: %d %s since.", after, after == 1 and "card" or "cards")
  end
  return string.format("Your last %s was card %d of a %d-card deal, so %s after it already %s toward the next one.",
    name, at, of, after == 1 and "the card" or string.format("the %d cards", after), after == 1 and "counts" or "count")
end

local function pct(x)
  x = x * 100
  if x > 0 and x < 0.1 then return string.format("%.2f%%", x) end
  return string.format("%.1f%%", x)
end
TCF.FairePct = pct

-- The next draw's odds as the roll reads them (odds[1..5]) and as the Odds panel shows them (rows,
-- line, longrun). tools/tests/test_faire.py checks the two agree.
function TCF:FaireOdds(mode)
  local f = self:FaireState()
  local p = f.pity
  local o = TCF.FaireOddsFor(p, mode)
  local rows = {}
  for r = 5, 1, -1 do
    rows[#rows + 1] = { rarity = r, chance = o[r], text = TCF.RARITY[r].name .. " " .. pct(o[r]) }
  end
  local legIn = F.LEG_HARD - p.l
  local epicIn = F.EPIC_HARD - p.e
  local rareIn = F.RARE_EVERY - p.r
  local bits = { string.format("Next draw: Legendary %s (draw %d)", pct(o[5]), p.l + 1) }
  if mode == "box" or epicIn <= 1 then bits[#bits + 1] = "Epic or better is certain"
  else bits[#bits + 1] = string.format("Epic or better within %d draws", epicIn) end
  if p.guar then bits[#bits + 1] = "your next Legendary is the featured prize"
  else bits[#bits + 1] = "your next Legendary has a 50% chance to be the featured prize" end
  -- the line under a deal (the reveal has no meter): after a Legendary with more cards behind it, where
  -- Sayge's Promise starts again takes the place of the next draw's Legendary chance while that chance is
  -- the base one; once the cards since reach the climb, the chance stays and a few words say how many
  -- already count (as after an Epic or better with more cards behind it)
  local legSince, epicSince = TCF.FaireSinceText(p, "l", true), TCF.FaireSinceText(p, "e", true)
  local dealLine
  if legSince and o[5] > F.BASE[5] then
    local n = p.l
    dealLine = table.concat({ string.format("Next draw: Legendary %s (%d %s since your last one)", pct(o[5]), n, n == 1 and "card" or "cards"),
      bits[2], bits[3] }, ", ") .. "."
  elseif legSince then
    dealLine = legSince .. " " .. table.concat(bits, ", ", 2) .. "."
  elseif epicSince and not (mode == "box" or epicIn <= 1) then
    dealLine = table.concat({ bits[1], bits[2] .. " (" .. epicSince .. ")", bits[3] }, ", ") .. "."
  end
  return {
    odds = o, rows = rows, legIn = legIn, epicIn = epicIn, rareIn = rareIn, featuredSure = p.guar and true or false,
    line = table.concat(bits, ", ") .. ".",
    dealLine = dealLine or (table.concat(bits, ", ") .. "."),
    legSince = TCF.FaireSinceText(p, "l"), epicSince = TCF.FaireSinceText(p, "e"),
    featured = p.guar and "Your next Legendary is the featured prize." or "Your next Legendary has a 50% chance to be the featured prize.",
    longrun = string.format("Over many draws: Legendary 1 in %d draws, Epic or better 1 in %d. A Legendary is certain by the %dth draw since the last one, Epic or better by the %dth, Rare or better on every %dth.",
      F.LONGRUN_LEG_EVERY, F.LONGRUN_EPIC_EVERY, F.LEG_HARD, F.EPIC_HARD, F.RARE_EVERY),
  }
end

-- a card's share of its rarity: one you don't have yet counts twice
local function cardWeight(f, c) return (f.album[c.id] or 0) == 0 and F.CARD_UNOWNED_WEIGHT or 1 end

-- the chance that the next draw is this card (for the Album and Odds panel)
function TCF:FaireCardChance(id)
  local f = self:FaireState()
  local c = F.CARD_BY_ID[id]
  if not c then return 0 end
  local o = TCF.FaireOddsFor(f.pity)
  local list, total = F.CARDS_BY_RARITY[c.rarity], 0
  for _, x in ipairs(list) do total = total + cardWeight(f, x) end
  local share = cardWeight(f, c) / total
  if c.rarity == 4 then return o[4] * F.EPIC_SPLIT.eight * share end
  if c.rarity == 5 then
    -- an Ace comes from a Legendary that isn't the featured prize: one you're missing first, then (once
    -- no past featured Legendary is missing either) a copy of any of the four alike
    local notFeat = o[5] * (f.pity.guar and 0 or (1 - F.FEATURED_CHANCE))
    local missing = 0
    for _, x in ipairs(list) do if (f.album[x.id] or 0) == 0 then missing = missing + 1 end end
    if missing > 0 then return (f.album[c.id] or 0) == 0 and notFeat / missing or 0 end
    if #TCF.FaireMissedLegendaries(self, f) > 0 then return 0 end
    return notFeat / #list
  end
  return o[c.rarity] * share
end

---------------------------------------------------------------- the receiving cat ("Deal for")
function TCF:FaireDealFor(class)
  local f = self:FaireState()
  class = class or f.dealFor
  if not (class and self.db.classData[class]) then class = self:ChestOwner() end
  return class
end
function TCF:SetFaireDealFor(class)
  local f = self:FaireState()
  if class ~= nil and not self.db.classData[class] then return false end
  f.dealFor = (class ~= self.db.class) and class or nil
  return true
end

---------------------------------------------------------------- prizes for the whole account
local function giveCosmetic(self, id, why)
  if not (id and TCF.ITEMS and TCF.ITEMS[id]) then return false end
  for _, cl in ipairs(TCF.CLASSES) do
    local o = self:Owned(cl.key)
    if not o[id] then
      o[id] = 1
      if self.NoteItemSource then self:NoteItemSource(id, why, nil, nil, cl.key) end
    end
  end
  return true
end

-- a featured prize's real reward: a companion for the account, or a cosmetic for every cat. A prize
-- whose companion or cosmetic isn't in the game yet stays owned and is given once it arrives.
local function syncPrize(self, p)
  if p.kind == "companion" then
    if TCF.COMPANION_BY_KEY and TCF.COMPANION_BY_KEY[p.companion] and self.CompanionState then
      local cs = self:CompanionState()
      if not cs.owned[p.companion] then cs.owned[p.companion] = time() end
      return true
    end
    return false
  end
  return giveCosmetic(self, p.item, "Sayge's Darkmoon Deck")
end

-- every prize, deck card and halo the account has earned is on every cat (cats made later included)
function TCF:FaireSyncPrizes()
  local f = self.db.faire
  if type(f) ~= "table" then return end
  for id in pairs(f.prizes or {}) do local p = F.PRIZE_BY_ID[id]; if p then syncPrize(self, p) end end
  for key in pairs(f.decks or {}) do local d = F.DECK_BY_KEY[key]; if d then giveCosmetic(self, d.cosmetic, "Professor Paleo") end end
  for key in pairs(f.gilded or {}) do local d = F.DECK_BY_KEY[key]; if d then giveCosmetic(self, d.halo, "A Gilded deck") end end
end

-- the whole Darkmoon Carnival set: its title, earned quietly here and named when the card lands (res.title,
-- TCF:FaireMilestoneText) so the chat never tells before the reveal does
local function checkCarnival(self, f, res)
  for _, p in ipairs(F.CARNIVAL) do if not f.prizes[p.id] then return end end
  local had = type(self.db.titles) == "table" and self.db.titles[F.CARNIVAL_TITLE]
  self:EarnTitle(F.CARNIVAL_TITLE, true)
  if not had then res.title, res.carnival = F.CARNIVAL_TITLE, true end
end

-- gives a featured prize (Legendary or Carnival Epic); one you have pays tokens instead
local function givePrize(self, f, p, res)
  res.k, res.id = "prize", p.id
  if f.prizes[p.id] then
    local t = p.rarity == 5 and F.DUP_FEATURED_TOKENS or F.DUP_EPIC_TOKENS
    f.tokens = f.tokens + t
    res.tag, res.tokens = "owned", t
    return
  end
  f.prizes[p.id] = time()
  res.tag = "new"
  syncPrize(self, p)
  if p.rarity == 4 then checkCarnival(self, f, res) end
end

---------------------------------------------------------------- the Album
local function deckCount(f, d, gilded)
  local n = 0
  for _, c in ipairs(d.cards) do if (f.album[c.id] or 0) >= (gilded and 2 or 1) then n = n + 1 end end
  return n
end
function TCF:FaireDeckCount(key, gilded)
  local d = F.DECK_BY_KEY[key]
  return d and deckCount(self:FaireState(), d, gilded) or 0, 8
end
function TCF:FaireCardCopies(id)
  local f = self:FaireState()
  return f.album[id] or 0, f.spares[id] or 0
end

-- a full Gilded deck: its Tarot Halo for every cat and the Gilded title (once). The title is earned quietly
-- and named when the card lands (res.title, TCF:FaireMilestoneText), so the chat never tells first.
local function checkGilded(self, f, d, res)
  if f.gilded[d.key] or deckCount(f, d, true) < #d.cards then return false end
  f.gilded[d.key] = time()
  giveCosmetic(self, d.halo, "A Gilded deck")
  self:EarnTitle(F.GILDED_PREFIX .. d.title, true)
  res.title = F.GILDED_PREFIX .. d.title
  return true
end

-- adds a copy of a card: the 1st is new, the 2nd turns it Gilded, the 3rd and on are Spares
local function addCard(self, f, c, res)
  local n = f.album[c.id] or 0
  res.k, res.id = "card", c.id
  if n == 0 then
    f.album[c.id] = 1
    res.tag = "new"
    local coins = F.FIRST_COPY_COINS[c.rarity]
    if coins then self:AddCoins(coins); res.coins = coins end
  elseif n == 1 then
    f.album[c.id] = 2
    res.tag = "gilded"
    if checkGilded(self, f, F.DECK_BY_KEY[c.deck], res) then res.halo = true end
  else
    f.spares[c.id] = (f.spares[c.id] or 0) + 1
    res.tag = "spare"
  end
  res.have = deckCount(f, F.DECK_BY_KEY[c.deck])
end

local function pickCard(f, rnd, list)
  local total = 0
  for _, c in ipairs(list) do total = total + cardWeight(f, c) end
  local u = rnd() * total
  for _, c in ipairs(list) do
    u = u - cardWeight(f, c)
    if u < 0 then return c end
  end
  return list[#list]
end

---------------------------------------------------------------- Common: a Faire Prize
-- a gear piece of quality q near the cat's level that it can wear, preferring one it doesn't have.
-- It reads only the seeded stream, so the same seed always finds the same piece.
local function gearCandidates(self, class, level, q, lo, test)
  local out = {}
  for b = floor(max(0, lo) / 5), floor((level + 2) / 5) do
    for _, it in ipairs(TCF.WORLD_POOL[b] or {}) do
      if it.q == q and not it.crafted and it.req >= lo and it.req <= level + 2 and test(it) then out[#out + 1] = it end
    end
  end
  return out
end
local function pickGear(self, rnd, class)
  local cd = self.db.classData[class]
  local level = min(60, max(1, int(cd and cd.level, 1)))
  local q = rnd() < F.GEAR_RARE_CHANCE and 3 or 2
  local bag = self:Bag(class)
  local suits = function(it) return self:GearSuits(it, class) end
  local usable = function(it) return self:GearUsable(it, class) end
  for wq = q, 2, -1 do
    for _, try in ipairs({ { level - 8, suits }, { level - 20, suits }, { level - 20, usable } }) do
      local list = gearCandidates(self, class, level, wq, try[1], try[2])
      if #list > 0 then
        local fresh = {}
        for _, it in ipairs(list) do if (bag[it.id] or 0) == 0 then fresh[#fresh + 1] = it end end
        if #fresh > 0 then list = fresh end
        return list[min(#list, floor(rnd() * #list) + 1)]
      end
    end
  end
end

local function coinPrize(self, rnd, res)
  local lo, hi = F.COIN_PRIZE[1], F.COIN_PRIZE[2]
  local n = lo + min(hi - lo, floor(rnd() * (hi - lo + 1)))
  self:AddCoins(n)
  res.k, res.n = "coins", n
end

-- what the cat's spots earn in 15 minutes (before Renown), paid through EarnGold (Renown once)
local function goldPrize(self, class, res)
  local ok, inc = pcall(self.WithTradeClass, self, class, function(me) return me:GatherIncome() end)
  inc = ok and tonumber(inc) or 0
  if not (inc and inc > 0 and inc < HUGE) then return false end
  local got = self:WithTradeClass(class, function(me) return me:EarnGold(inc * F.GOLD_SECONDS) end)
  res.k, res.n = "gold", tonumber(got) or 0
  return true
end

-- Sayge's Dark Fortunes belong to the cat they were dealt for: cd.faireFortune = { bank = { kind = seconds },
-- on = { kind = end time } }. A drawn Fortune goes into the bank (up to 8 hours of each kind) and waits
-- there, never running out, until the player starts it with TCF:FaireUseFortune. A started Fortune runs
-- for its 2 hours like a Well Fed buff.
local function fortuneSecs(v, hi)
  v = tonumber(v)
  if not v or v ~= v or v <= 0 or v == HUGE then return nil end
  return hi and min(v, hi) or v
end
function TCF:FaireFortunes(class)
  local cd = self.db.classData[class or self.db.class]
  if type(cd) ~= "table" then return { bank = {}, on = {} } end
  local t = cd.faireFortune
  if type(t) ~= "table" then t = {}; cd.faireFortune = t end
  -- an early 1.8.0 save kept end times right in the table: those are Fortunes already running
  local on, bank = tbl(t.on), tbl(t.bank)
  for k, v in pairs(t) do
    if k ~= "on" and k ~= "bank" then
      if F.FORTUNE_BY_KEY[k] and tonumber(v) then on[k] = max(tonumber(on[k]) or 0, tonumber(v)) end
      t[k] = nil
    end
  end
  for k, v in pairs(on) do if not F.FORTUNE_BY_KEY[k] or not fortuneSecs(v) then on[k] = nil end end
  for k, v in pairs(bank) do
    if not F.FORTUNE_BY_KEY[k] then bank[k] = nil else bank[k] = fortuneSecs(v, F.FORTUNE_BANK) end
  end
  t.on, t.bank = on, bank
  return t
end
-- seconds left on a started Fortune (read only: gear stats ask about every cat)
function TCF:FaireFortuneLeft(kind, class)
  local cd = self.db and self.db.classData and self.db.classData[class or self.db.class]
  local t = type(cd) == "table" and type(cd.faireFortune) == "table" and cd.faireFortune
  local u = t and (type(t.on) == "table" and tonumber(t.on[kind]) or tonumber(t[kind]))
  if not u then return 0 end
  return max(0, u - now())
end
-- seconds of a kind waiting in the cat's bank
function TCF:FaireFortuneBanked(kind, class)
  local cd = self.db and self.db.classData and self.db.classData[class or self.db.class]
  local t = type(cd) == "table" and type(cd.faireFortune) == "table" and cd.faireFortune
  return t and type(t.bank) == "table" and fortuneSecs(t.bank[kind], F.FORTUNE_BANK) or 0
end
-- the combat bonus a started Fortune gives (Gear.lua: damage and Health, Adventure.lua: attack speed)
function TCF:FaireFortuneMult(kind, class)
  if self:FaireFortuneLeft(kind, class) > 0 then return 1 + F.FORTUNE_BONUS end
  return 1
end
-- Starts one banked Fortune (2 hours, or what is left in the bank) for class's cat. A Fortune that is
-- already running gets the time added on, up to 8 hours ahead. Returns the seconds started, or nil and
-- why ("none": nothing banked, "full": already 8 hours ahead).
function TCF:FaireUseFortune(kind, class)
  if not F.FORTUNE_BY_KEY[kind] then return nil, "none" end
  class = class or self.db.class
  if type(self.db.classData[class]) ~= "table" then return nil, "none" end
  local t = self:FaireFortunes(class)
  local have = t.bank[kind] or 0
  if have <= 0 then return nil, "none" end
  local nw = now()
  local from = max(nw, tonumber(t.on[kind]) or 0)
  local take = min(have, F.FORTUNE_SECONDS, nw + F.FORTUNE_BANK - from)
  if take <= 0 then return nil, "full" end
  t.on[kind] = from + take
  t.bank[kind] = have - take > 0 and have - take or nil
  self:MarkDirty()
  if self.RefreshAll then self:RefreshAll() end
  return take
end
local function fortunePrize(self, rnd, class, res)
  local fo = F.FORTUNES[min(#F.FORTUNES, floor(rnd() * #F.FORTUNES) + 1)]
  local t = self:FaireFortunes(class)
  local have = t.bank[fo.key] or 0
  local got = min(F.FORTUNE_SECONDS, F.FORTUNE_BANK - have)
  t.bank[fo.key] = have + got
  res.k, res.id, res.n = "fortune", fo.key, t.bank[fo.key]
  -- the bank holds 8 hours of each kind: say so when a Fortune didn't fit
  if got < F.FORTUNE_SECONDS then res.lost = F.FORTUNE_SECONDS - got end
end

local function rollCommon(self, f, rnd, class, res)
  local u, kind = rnd() * 100, F.COMMON[#F.COMMON].kind
  for _, e in ipairs(F.COMMON) do
    u = u - e.weight
    if u < 0 then kind = e.kind; break end
  end
  if kind == "gear" then
    local it = pickGear(self, rnd, class)
    if it then
      local bag = self:Bag(class)
      res.tag = (bag[it.id] or 0) == 0 and "new" or nil
      bag[it.id] = (bag[it.id] or 0) + 1
      self.db.stats.gearFound = (self.db.stats.gearFound or 0) + 1
      res.k, res.id = "gear", it.id
      return
    end
  elseif kind == "fortune" then return fortunePrize(self, rnd, class, res)
  elseif kind == "gold" then if goldPrize(self, class, res) then return end
  elseif kind == "tickets" then
    f.tickets = f.tickets + F.TICKETS_BACK
    res.k, res.n = "tickets", F.TICKETS_BACK
    return
  end
  -- coins, and a gear or Trade Gold prize that found nothing for this cat
  coinPrize(self, rnd, res)
end

---------------------------------------------------------------- Epic and Legendary
local function heroicCache(self, class, res)
  self:AddChests(F.PRIZE_CHEST, 1, class)
  res.k, res.id = "chest", F.PRIZE_CHEST
end

local function rollEpic(self, f, rnd, class, res)
  local u = rnd()
  if u < F.EPIC_SPLIT.featured then
    local b = self:FaireBanner()
    local a, c = b.epics[1], b.epics[2]
    local pick
    if f.prizes[a.id] and not f.prizes[c.id] then pick = c
    elseif f.prizes[c.id] and not f.prizes[a.id] then pick = a
    else pick = rnd() < 0.5 and a or c end
    res.feat = true
    return givePrize(self, f, pick, res)
  elseif u < F.EPIC_SPLIT.featured + F.EPIC_SPLIT.eight then
    return addCard(self, f, pickCard(f, rnd, F.CARDS_BY_RARITY[4]), res)
  end
  heroicCache(self, class, res)
end

local function rollLegendary(self, f, rnd, class, featured, res)
  if featured then
    res.feat = true
    return givePrize(self, f, self:FaireBanner().legendary, res)
  end
  -- not the featured prize: an Ace you're missing, then a past featured Legendary you missed, then
  -- another copy of an Ace (any of the four alike: the 2nd is Gilded, then Spares for Lhara and re-deals)
  local aces = {}
  for _, c in ipairs(F.CARDS_BY_RARITY[5]) do if (f.album[c.id] or 0) == 0 then aces[#aces + 1] = c end end
  if #aces > 0 then return addCard(self, f, aces[min(#aces, floor(rnd() * #aces) + 1)], res) end
  local missing = TCF.FaireMissedLegendaries(self, f)
  if #missing > 0 then return givePrize(self, f, missing[min(#missing, floor(rnd() * #missing) + 1)], res) end
  addCard(self, f, pickCard(f, rnd, F.CARDS_BY_RARITY[5]), res)
end

---------------------------------------------------------------- one draw
local function pushHistory(f, res)
  local h = f.history
  h[#h + 1] = res
  while #h > F.HISTORY do table.remove(h, 1) end
end

-- One card: the rarity from the odds table, the pity counters, then what it holds, given at once.
-- Every number comes from rnd (the card's own stream, TCF.FaireCardStream), in the same order every time.
-- at, of: the card's place in its deal (a Reading or a Deck Box is card 1 of 1), kept for the last Legendary
-- and the last Epic or better so Sayge's Promise can say where its count starts again
local function drawOne(self, f, rnd, class, mode, at, of)
  local o = TCF.FaireOddsFor(f.pity, mode == "box" and "box" or nil)
  local r = TCF.FaireRollRarity(o, rnd())
  local featured = TCF.FaireAdvancePity(f.pity, r, rnd)
  local res = { r = r, t = time(), cls = class, src = mode }
  if r >= 4 then
    local where = { at = at or 1, of = of or 1, t = res.t }
    f.pity.lastEpic = where
    if r == 5 then f.pity.lastLeg = { at = where.at, of = where.of, t = where.t } end
  end
  if r == 5 then rollLegendary(self, f, rnd, class, featured, res)
  elseif r == 4 then rollEpic(self, f, rnd, class, res)
  elseif r >= 2 then addCard(self, f, pickCard(f, rnd, F.CARDS_BY_RARITY[r]), res)
  else rollCommon(self, f, rnd, class, res) end
  f.tokens = f.tokens + F.TOKENS_PER_DRAW
  local st = f.stats
  st.draws = st.draws + 1
  if r == 5 then st.legendaries = st.legendaries + 1 end
  if res.feat and r == 5 then st.featured = st.featured + 1 end
  self.db.stats.faireDraws = (tonumber(self.db.stats.faireDraws) or 0) + 1
  pushHistory(f, res)
  return res
end

-- Everything is saved and given before the reveal starts (TCF:PlayFaireReveal, when it exists).
local function finish(self, out, kind)
  self:MarkDirty()
  self:RefreshAll()
  if self.PlayFaireReveal then
    pcall(self.PlayFaireReveal, self, out, kind)
  elseif #out > 0 then
    self:Print(self:FaireSummary(out), true)
  end
  return out
end

-- after an error part way through: the cards already dealt are saved and shown, then the error goes on
local function finishAfterError(self, out, kind, err)
  pcall(finish, self, out, kind)
  error(err, 0)
end

local function dealKind(n) return n == 1 and "single" or (n <= F.SPREAD and "spread" or "grid") end

-- n draws from Sayge's deck (10 tickets each) for class's cat. A Spread of Five is FaireDraw(5): exactly
-- five single draws. Returns the results, or nil and why ("count", "tickets").
-- Each card's tickets are taken as it is dealt: if something breaks part way, the card that broke is
-- refunded and the cards after it were never paid for.
function TCF:FaireDraw(n, class)
  local f = self:FaireState()
  n = int(n, 0)
  if n < 1 or n > F.DEAL_MAX then return nil, "count" end
  local cost = F.TICKETS_PER_DRAW
  if f.tickets < n * cost then return nil, "tickets" end
  class = self:FaireDealFor(class)
  local out = {}
  local ok, err = pcall(function()
    for i = 1, n do
      f.tickets = f.tickets - cost
      f.stats.spent = f.stats.spent + cost
      out[i] = drawOne(self, f, cardStream(f, "seed"), class, "draw", i, n)
    end
  end)
  if not ok then
    if #out < n then f.tickets, f.stats.spent = f.tickets + cost, max(0, f.stats.spent - cost) end
    finishAfterError(self, out, dealKind(n), err)
  end
  return finish(self, out, dealKind(n))
end

-- "Deal everything": as many draws as the tickets cover, up to 100 a click
function TCF:FaireDealAll(class)
  local n = min(F.DEAL_MAX, floor(self:FaireState().tickets / F.TICKETS_PER_DRAW))
  if n < 1 then return nil, "tickets" end
  return self:FaireDraw(n, class)
end

-- a Darkmoon Deck Box (the punch card's 6th stamp, the Guild Marks Quartermaster): one draw, Epic or
-- better, that counts toward pity like any other
function TCF:FaireAddDeckBox(n)
  local f = self:FaireState()
  f.deckBoxes = f.deckBoxes + max(0, int(n, 0))
  self:MarkDirty()
end
function TCF:FaireOpenDeckBox(class)
  local f = self:FaireState()
  if f.deckBoxes < 1 then return nil, "none" end
  f.deckBoxes = f.deckBoxes - 1
  local ok, res = pcall(drawOne, self, f, cardStream(f, "seedBox"), self:FaireDealFor(class), "box")
  if not ok then
    f.deckBoxes = f.deckBoxes + 1
    finishAfterError(self, {}, "single", res)
  end
  return finish(self, { res }, "single")
end

---------------------------------------------------------------- Sayge's Reading
-- what a card Sayge also saw holds, rolled the way a real draw rolls it (a Legendary's featured 50/50, an
-- Epic's split between the featured Epics, the Eights and the Prize Chest) and given to nobody, so the
-- grey cards are never staged as a near miss
local function seenContent(self, f, rnd, r, guar, seen)
  if r == 5 then
    if guar or rnd() < F.FEATURED_CHANCE then seen.prize = self:FaireBanner().legendary.id; return end
    local aces = {}
    for _, c in ipairs(F.CARDS_BY_RARITY[5]) do if (f.album[c.id] or 0) == 0 then aces[#aces + 1] = c end end
    seen.card = (#aces > 0 and aces[min(#aces, floor(rnd() * #aces) + 1)] or pickCard(f, rnd, F.CARDS_BY_RARITY[5])).id
  elseif r == 4 then
    local u = rnd()
    if u < F.EPIC_SPLIT.featured then
      local e = self:FaireBanner().epics
      local a, c = e[1], e[2]
      if f.prizes[a.id] and not f.prizes[c.id] then a = c
      elseif not (f.prizes[c.id] and not f.prizes[a.id]) and rnd() >= 0.5 then a = c end
      seen.prize = a.id
    elseif u < F.EPIC_SPLIT.featured + F.EPIC_SPLIT.eight then
      seen.card = pickCard(f, rnd, F.CARDS_BY_RARITY[4]).id
    else
      seen.chest = true
    end
  elseif r >= 2 then
    seen.card = pickCard(f, rnd, F.CARDS_BY_RARITY[r]).id
  end
end

function TCF:FaireReadingReady() return newDay(self:FaireState().readingDay) ~= nil end

-- Sayge's free card, once a day: three face-down cards, the one picked is yours (a normal draw at
-- normal odds that counts toward pity). The other two are rolled at the same odds from the Reading's
-- own stream and shown in grey as "Sayge also saw"; they are never staged. Your card is always rolled
-- first, so which card you pick can't be rerolled by a crash. Returns { yours, also1, also2 }.
function TCF:FaireReading(class)
  local f = self:FaireState()
  local day = newDay(f.readingDay)   -- the server's day, and only a later one (a moved clock gives none)
  if not day then return nil, "done" end
  f.readingDay = day
  class = self:FaireDealFor(class)
  local o = TCF.FaireOddsFor(f.pity)   -- the odds shown before the pick: all three are rolled at these
  local guar = f.pity.guar             -- and the featured 50/50 as it stood then
  local ok, yours = pcall(drawOne, self, f, cardStream(f, "seedRead"), class, "reading")
  if not ok then
    f.readingDay = ""
    finishAfterError(self, {}, "reading", yours)
  end
  local also = {}
  for i = 1, 2 do
    local rnd = cardStream(f, "seedRead")
    local r = TCF.FaireRollRarity(o, rnd())
    local seen = { r = r, k = "seen", seen = true }
    seenContent(self, f, rnd, r, guar, seen)
    also[i] = seen
  end
  self:MarkDirty(); self:RefreshAll()
  local out = { yours, also[1], also[2] }
  if self.PlayFaireReveal then pcall(self.PlayFaireReveal, self, out, "reading")
  else self:Print("Sayge's Reading: " .. self:FaireResultText(yours) .. ".", true) end
  return out
end

---------------------------------------------------------------- Professor Paleo: deck turn-ins
function TCF:FaireCanTurnIn(key)
  local f, d = self:FaireState(), F.DECK_BY_KEY[key]
  return d ~= nil and not f.decks[key] and deckCount(f, d) == #d.cards
end

-- the first time a deck is complete: a Heroic Cache, 2,000 TapCoins, a title and the deck's Darkmoon
-- Card cosmetic for every cat. The cards stay in the Album. No combat power.
function TCF:FaireTurnIn(key, class)
  if not self:FaireCanTurnIn(key) then return false end
  local f, d = self:FaireState(), F.DECK_BY_KEY[key]
  f.decks[key] = time()
  class = self:FaireDealFor(class)
  self:AddChests(F.PRIZE_CHEST, 1, class)
  self:AddCoins(F.TURNIN_COINS)
  giveCosmetic(self, d.cosmetic, "Professor Paleo")
  self:EarnTitle(d.title)
  local all = true
  for _, x in ipairs(F.DECKS) do if not f.decks[x.key] then all = false end end
  if all then self:EarnTitle(F.ALL_DECKS_TITLE) end
  self:Print(string.format("Professor Paleo takes a look at your %s deck: a Heroic Cache, %s TapCoins, the title %s and %s for every cat. Your cards stay in the Album.",
    d.name, TCF.Commas(F.TURNIN_COINS), d.title, d.card), true)
  self:PlaySound("legendary")
  self:MarkDirty(); self:RefreshAll()
  return true
end

-- re-deal a turned-in deck: one Spare of each of its 8 cards for a Heroic Cache, 750 TapCoins, 50 tokens
function TCF:FaireCanRedeal(key)
  local f, d = self:FaireState(), F.DECK_BY_KEY[key]
  if not (d and f.decks[key]) then return false end
  for _, c in ipairs(d.cards) do if (f.spares[c.id] or 0) < 1 then return false end end
  return true
end
function TCF:FaireRedeal(key, class)
  if not self:FaireCanRedeal(key) then return false end
  local f, d = self:FaireState(), F.DECK_BY_KEY[key]
  for _, c in ipairs(d.cards) do
    f.spares[c.id] = f.spares[c.id] - 1
    if f.spares[c.id] <= 0 then f.spares[c.id] = nil end
  end
  self:AddChests(F.PRIZE_CHEST, 1, self:FaireDealFor(class))
  self:AddCoins(F.REDEAL_COINS)
  f.tokens = f.tokens + F.REDEAL_TOKENS
  self:Print(string.format("Professor Paleo re-deals your %s deck: a Heroic Cache, %s TapCoins and %d Faire Tokens.",
    d.name, TCF.Commas(F.REDEAL_COINS), F.REDEAL_TOKENS), true)
  self:PlaySound("rare")
  self:MarkDirty(); self:RefreshAll()
  return true
end

---------------------------------------------------------------- Lhara's Curios
-- Lhara takes spares for tokens (n of one card, or every spare when id is nil). keep: with id nil, keep
-- this many of each card (1 keeps a re-deal's worth). Returns tokens paid.
function TCF:FaireSellSpares(id, n, keep)
  local f = self:FaireState()
  local paid = 0
  keep = int(keep, 0)
  for _, c in ipairs(F.CARDS) do
    if id == nil or c.id == id then
      local have = f.spares[c.id] or 0
      local k = (id == nil or n == nil) and max(0, have - (id == nil and keep or 0)) or min(have, int(n, 0))
      if k > 0 then
        f.spares[c.id] = have - k > 0 and have - k or nil
        paid = paid + k * F.SPARE_TOKENS[c.rarity]
      end
    end
  end
  if paid <= 0 then return 0 end
  f.tokens = f.tokens + paid
  self:PlaySound("buy")
  self:MarkDirty(); self:RefreshAll()
  return paid
end

-- what Lhara would pay for spares now (keep as above): tokens, spares
function TCF:FaireSpareValue(keep)
  local f = self:FaireState()
  keep = int(keep, 0)
  local tokens, n = 0, 0
  for _, c in ipairs(F.CARDS) do
    local k = max(0, (f.spares[c.id] or 0) - keep)
    tokens, n = tokens + k * F.SPARE_TOKENS[c.rarity], n + k
  end
  return tokens, n
end

-- what Lhara asks for something: a card you're missing, a past featured prize you missed, a card back
function TCF:FairePrice(kind, id)
  local f = self:FaireState()
  if kind == "card" then
    local c = F.CARD_BY_ID[id]
    if not c or (f.album[id] or 0) > 0 then return nil end
    return F.CARD_PRICE[c.rarity]
  elseif kind == "prize" then
    if f.prizes[id] then return nil end
    local legs, epics = self:FairePastPrizes()
    for _, p in ipairs(legs) do if p.id == id then return F.PAST_LEGENDARY_PRICE end end
    for _, p in ipairs(epics) do if p.id == id then return F.PAST_EPIC_PRICE end end
    return nil
  elseif kind == "back" then
    if not F.BACK_BY_KEY[id] or f.backs[id] then return nil end
    return F.BACK_PRICE
  end
end

function TCF:FaireBuy(kind, id)
  local price = self:FairePrice(kind, id)
  local f = self:FaireState()
  if not price or f.tokens < price then return false end
  f.tokens = f.tokens - price
  local res = {}
  if kind == "card" then
    addCard(self, f, F.CARD_BY_ID[id], res)
  elseif kind == "prize" then
    givePrize(self, f, F.PRIZE_BY_ID[id], res)
  else
    f.backs[id] = true
    f.back = id
  end
  self:PlaySound("buy")
  local m = self:FaireMilestoneText(res)   -- a deck or the Carnival set finished by this buy
  if m then self:Print(m, true) end
  self:MarkDirty(); self:RefreshAll()
  return true
end

function TCF:SetFaireBack(key)
  local f = self:FaireState()
  if not f.backs[key] then return false end
  f.back = key
  return true
end

---------------------------------------------------------------- words for results
local function plural(n, one, many) return n == 1 and one or many end

function TCF:FaireResultName(res)
  if res.k == "card" then local c = F.CARD_BY_ID[res.id]; return c and c.name or "a card"
  elseif res.k == "prize" then local p = F.PRIZE_BY_ID[res.id]; return p and p.name or "a prize"
  elseif res.k == "gear" then local it = TCF.GEAR and TCF.GEAR[res.id]; return it and it.name or "a piece of gear"
  elseif res.k == "fortune" then local fo = F.FORTUNE_BY_KEY[res.id]; return fo and fo.name or "a Fortune"
  elseif res.k == "chest" then return "Darkmoon Prize Chest"
  elseif res.k == "coins" then return string.format("%d TapCoins", res.n or 0)
  elseif res.k == "gold" then return "15 minutes of Trade Gold"
  elseif res.k == "tickets" then return string.format("%d Prize Tickets", res.n or 0)
  elseif res.k == "seen" then
    if res.card and F.CARD_BY_ID[res.card] then return F.CARD_BY_ID[res.card].name end
    if res.prize and F.PRIZE_BY_ID[res.prize] then return F.PRIZE_BY_ID[res.prize].name end
    if res.chest then return "Darkmoon Prize Chest" end
    return "a Faire Prize"
  end
  return "a prize"
end

-- one result in a few words: "Six of Beasts (Gilded)", "Darkmoon Tiger (you have it: 150 Faire Tokens)"
function TCF:FaireResultText(res)
  local name = self:FaireResultName(res)
  local hex = TCF.RARITY[res.r] and TCF.RARITY[res.r].hex or "ffffffff"
  local s = "|c" .. hex .. name .. "|r"
  local it = res.k == "gear" and TCF.GEAR and TCF.GEAR[res.id]
  if it and TCF.GearLink then s = TCF.GearLink(it) .. (res.tag == "new" and " (new)" or "") end
  if res.k == "card" then
    if res.tag == "new" then s = s .. " (new" .. (res.coins and string.format(", +%d TapCoins", res.coins) or "") .. ")"
    elseif res.tag == "gilded" then s = s .. " (Gilded)"
    else s = s .. " (Spare)" end
  elseif res.k == "prize" and res.tag == "owned" then
    s = s .. string.format(" (you have it: %d Faire Tokens)", res.tokens or 0)
  elseif res.k == "chest" then
    s = s .. " (a Heroic Cache" .. (res.tokens and string.format(" and %d Faire Tokens", res.tokens) or "") .. ")"
  elseif res.k == "gold" then
    s = s .. " (" .. (TCF.GoldStr and TCF.GoldStr(res.n or 0) or TCF.Commas(res.n or 0)) .. ")"
  elseif res.k == "fortune" then
    local fo = F.FORTUNE_BY_KEY[res.id]
    s = s .. string.format(" (%s, %d h banked", fo and fo.effect or "", floor((res.n or 0) / 3600 + 0.5))
    if res.lost then s = s .. string.format(", the bank was full so %d h didn't fit", floor(res.lost / 3600 + 0.5)) end
    s = s .. ")"
  end
  return s
end

-- the rare moment a result finished, in a sentence (nil: none): a full Gilded deck (its Tarot Halo for
-- every cat and the Gilded title) or the whole Darkmoon Carnival set (its title)
function TCF:FaireMilestoneText(res)
  if type(res) ~= "table" or res.k == "seen" or not res.title then return nil end
  local title = "|cffffd100" .. tostring(res.title) .. "|r"
  if res.halo then
    local c = F.CARD_BY_ID[res.id]
    local d = c and F.DECK_BY_KEY[c.deck]
    local halo = d and TCF.ITEMS and TCF.ITEMS[d.halo]
    return string.format("Your %s Deck is Gilded: the %s for every cat and the title %s.", d and d.name or "Darkmoon",
      halo and halo.name or "Tarot Halo", title)
  end
  if res.carnival then return string.format("Your Darkmoon Carnival set is complete: the title %s.", title) end
  return string.format("New title: %s.", title)
end

-- "100 cards: 6 new, 3 Gilded, 1 Legendary (Ace of Portals), 1,120 TapCoins, 9 pieces of gear", then
-- any deck or set it finished
function TCF:FaireSummary(list)
  local new, gilded, coins, gear, tokens, lost = 0, 0, 0, 0, 0, 0
  local legs = {}
  for _, res in ipairs(list) do
    if res.k == "card" or res.k == "prize" then
      if res.tag == "new" then new = new + 1 elseif res.tag == "gilded" then gilded = gilded + 1 end
    end
    coins = coins + (res.coins or 0) + (res.k == "coins" and res.n or 0)
    tokens = tokens + (res.tokens or 0)
    if res.k == "gear" then gear = gear + 1 end
    lost = lost + (res.lost or 0)
    if res.r == 5 then legs[#legs + 1] = self:FaireResultName(res) end
  end
  local bits = { string.format("%d new", new), string.format("%d Gilded", gilded) }
  if #legs > 0 then bits[#bits + 1] = string.format("%d %s (%s)", #legs, plural(#legs, "Legendary", "Legendaries"), table.concat(legs, ", ")) end
  if coins > 0 then bits[#bits + 1] = TCF.Commas(coins) .. " TapCoins" end
  if gear > 0 then bits[#bits + 1] = string.format("%d %s of gear", gear, plural(gear, "piece", "pieces")) end
  if tokens > 0 then bits[#bits + 1] = TCF.Commas(tokens) .. " extra Faire Tokens" end
  if lost > 0 then bits[#bits + 1] = string.format("%d h of Dark Fortunes that didn't fit in a full bank (8 h of each kind)", floor(lost / 3600 + 0.5)) end
  local more = ""
  for _, res in ipairs(list) do
    local m = self:FaireMilestoneText(res)
    if m then more = more .. " " .. m end
  end
  if #list == 1 then return "Sayge's deck: " .. self:FaireResultText(list[1]) .. "." .. more end
  return string.format("%d cards: %s.", #list, table.concat(bits, ", ")) .. more
end

---------------------------------------------------------------- test boosts and the daily reset
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  local function all(fn) return function(self)
    local f = self:FaireState()
    for _, c in ipairs(F.CARDS) do fn(f, c) end
    for _, d in ipairs(F.DECKS) do
      local res = { k = "card", id = d.cards[1].id }
      if checkGilded(self, f, d, res) then res.halo = true; self:Print(self:FaireMilestoneText(res), true) end
    end
  end end
  R("Faire", "faire100", "+100 Prize Tickets", function(self) self:FaireState().tickets = self:FaireState().tickets + 100 end, { all = true })
  R("Faire", "faire1000", "+1,000 Prize Tickets", function(self) self:FaireState().tickets = self:FaireState().tickets + 1000 end, { all = true })
  R("Faire", "fairetokens", "+500 Faire Tokens", function(self) self:FaireState().tokens = self:FaireState().tokens + 500 end, { all = true })
  R("Faire", "fairebox", "Give a Deck Box", function(self) self:FaireAddDeckBox(1) end, { all = true })
  R("Faire", "fairelegpity", "Legendary pity to 85", function(self) self:FaireState().pity.l = 85 end, { all = true })
  R("Faire", "faireepicpity", "Epic pity to 29", function(self) self:FaireState().pity.e = 29 end, { all = true })
  R("Faire", "fairefeat", "Featured guarantee", function(self) self:FaireState().pity.guar = true end)
  R("Faire", "fairecards", "Every card", all(function(f, c) f.album[c.id] = max(1, f.album[c.id] or 0) end), { all = true })
  R("Faire", "faireshort", "One card short in each deck", function(self)
    local f = self:FaireState()
    for _, d in ipairs(F.DECKS) do
      for i, c in ipairs(d.cards) do
        if i == 1 then f.album[c.id] = nil else f.album[c.id] = max(1, f.album[c.id] or 0) end
      end
    end
  end, { all = true })
  R("Faire", "fairegilded", "All Gilded", all(function(f, c) f.album[c.id] = 2 end), { all = true })
  R("Faire", "fairespares", "+3 spares of everything", all(function(f, c) f.album[c.id] = 2; f.spares[c.id] = (f.spares[c.id] or 0) + 3 end))
  R("Faire", "fairefortunes", "Bank 8 h of every Dark Fortune", function(self)
    local t = self:FaireFortunes()
    for _, fo in ipairs(F.FORTUNES) do t.bank[fo.key] = F.FORTUNE_BANK end
  end, { all = true })
  R("Faire", "fairebanner", "Next fortnight banner", function(self)
    local f = self:FaireState()
    f.shift = (f.shift or 0) + 1
  end)
end
if TCF.RegisterTestDayReset then
  TCF.RegisterTestDayReset("faire", function(self)
    local f = self:FaireState()
    f.jar.day, f.jar.n = "", 0
    f.readingDay = ""
  end)
end

-- the save as it was loaded, for a brand new seed (see loadKey): read before anything at login changes it
if CreateFrame then
  local ev = CreateFrame("Frame")
  ev:RegisterEvent("ADDON_LOADED")
  ev:SetScript("OnEvent", function(_, event, name)
    if event == "ADDON_LOADED" and name == ADDON then
      TCF.faireLoadKey = loadKey(rawget(_G, "TapCatForeverDB") or {})
      ev:UnregisterEvent("ADDON_LOADED")
    end
  end)
end
