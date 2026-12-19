-- TapCatForever: the Darkmoon Faire's deck levels (1.9.1). Professor Paleo's re-deal became the raise: a
-- turned-in deck is Level 1, and one Spare of each of its 8 cards raises it a level, with no cap until Level
-- 100, Eternal, its final edition. Lhara's Wild Cards (Faire Tokens) stand in for a missing Spare. Collector
-- Level is the four decks' levels added up, with a Darkmoon Deck Box every 5 and titles along the way. The
-- numbers are FaireData.lua's (F.LEVEL_*, F.WILD_*, F.COLLECTOR_*, F.EDITIONS); the Album row, the raise
-- dialog and Lhara's Wild Cards are UI_Faire.lua and UI_FaireLevels.lua.
--
-- Save data (db.faire): levels[deck] (a turned-in deck's level; missing means 1), raiseDay[deck] (the server
-- day its raise last paid TapCoins), collectorPaid (the Collector Level whose Deck Boxes and titles are given),
-- stats.raises and stats.wilds. A save with the old re-deal count (redeals[deck]) starts each deck at
-- 1 + its re-deals.
--
-- No loop: a Wild Card is bought for one raise and used up by it, so it never becomes a Spare Lhara could buy
-- back, and a raise pays back far fewer tokens than the Wild Cards it would take (40 + 10 x L against eight
-- cards at about 1,180 x (0.9 + 0.1 x L)).
-- Day-one guard: a deck's raise pays its TapCoins once a server day, so a veteran's big Spare pile raising ten
-- levels at once pays at most one raise's TapCoins a deck that day. The Heroic Cache and the tokens come with
-- every raise.
--
--   TCF:FaireDeckLevel(key)          0 for a deck not turned in yet
--   TCF:FaireCollectorLevel()        the four levels added up
--   TCF:FaireRaiseNeeds(key)         { level, missing = { cards }, cost, ready, afford, why }
--   TCF:FaireCanRaise(key, wild)     true, or false and why ("turnin", "eternal", "spares", "tokens")
--   TCF:FaireRaise(key, wild, class) one raise (wild: Wild Cards for the missing Spares); the result
--   TCF:FaireRaiseAll(class)         every deck its Spares can raise, again and again; the results
local ADDON, TCF = ...

local F = TCF.FAIRE
local floor, min, max = math.floor, math.min, math.max
local HUGE = math.huge

local function int(v, lo, hi)
  v = tonumber(v)
  if not v or v ~= v or v == HUGE or v == -HUGE then v = lo or 0 end
  v = floor(v)
  if lo and v < lo then v = lo end
  if hi and v > hi then v = hi end
  return v
end
local function C(n) return TCF.Commas(n) end
local function plural(n, one, many) return n == 1 and one or many end

---------------------------------------------------------------- the numbers
-- what raising a deck to Level L pays: TapCoins (capped) and Faire Tokens
function TCF.FaireLevelCoins(L)
  L = int(L, 1)
  return min(F.LEVEL_COINS_CAP, F.LEVEL_COINS_BASE + F.LEVEL_COINS_STEP * L)
end
function TCF.FaireLevelTokens(L)
  return F.LEVEL_TOKENS_BASE + F.LEVEL_TOKENS_STEP * int(L, 1)
end
-- a Wild Card for a card of this rarity, for a deck at Level L now
function TCF.FaireWildPrice(rarity, L)
  local base = F.WILD_PRICE[rarity] or 0
  return floor(base * (1 + F.WILD_STEP * (int(L, 1) - 1)) + 1e-6)
end

-- the edition a level reaches (nil for Level 1, the deck as turned in). Editions marked later (2.0) are
-- skipped unless all is true.
function TCF.FaireEdition(level, all)
  level = int(level, 0)
  for i = #F.EDITIONS, 1, -1 do
    local e = F.EDITIONS[i]
    if level >= e.from and (all or not e.later) then return e end
  end
  return nil
end

-- the Collector title at exactly this Collector Level (nil: none)
local function collectorTitle(m)
  for _, t in ipairs(F.COLLECTOR_TITLES) do if t.at == m then return t.title end end
  return nil
end
TCF.FaireCollectorTitle = collectorTitle

---------------------------------------------------------------- save data
local function eternalTitle(d) return F.ETERNAL_PREFIX .. d.title end

-- the Deck Boxes and titles of every Collector Level up to now that hasn't been given yet. out (optional)
-- gathers them: out.boxes, out.titles = { "..." }, out.collector = { levels reached with something }
local function collectorCheck(self, f, out)
  local cl = 0
  for _, d in ipairs(F.DECKS) do if f.decks[d.key] then cl = cl + (f.levels[d.key] or 1) end end
  local paid = f.collectorPaid or 0
  if cl <= paid then return end
  for m = paid + 1, cl do
    local box = m % F.COLLECTOR_BOX_EVERY == 0
    local title = collectorTitle(m)
    if box then f.deckBoxes = f.deckBoxes + 1 end
    if title then self:EarnTitle(title, true) end
    if out and (box or title) then
      out.boxes = (out.boxes or 0) + (box and 1 or 0)
      out.titles = out.titles or {}
      if title then out.titles[#out.titles + 1] = title end
      out.collector = out.collector or {}
      out.collector[#out.collector + 1] = m
    end
  end
  f.collectorPaid = cl
end
TCF.FaireCollectorCheck = collectorCheck

-- the Eternal titles of every deck at Level 100, and "the Eternal Collector" with all four (a raise gives them
-- as it happens; this is for a level set any other way: an old re-deal count, a test boost). Returns the keys
-- of the decks whose title is new.
local function eternalCheck(self, f)
  local new, all = {}, true
  local titles = self.db and type(self.db.titles) == "table" and self.db.titles or {}
  for _, d in ipairs(F.DECKS) do
    if f.decks[d.key] and (f.levels[d.key] or 1) >= F.LEVEL_MAX then
      if not titles[eternalTitle(d)] then new[#new + 1] = d.key end
      self:EarnTitle(eternalTitle(d), true)
    else
      all = false
    end
  end
  if all then self:EarnTitle(F.ETERNAL_TITLE, true) end
  return new
end

-- (repair, once per load) levels for turned-in decks only, the old re-deal count, the days and what's given
function TCF.FaireRepairLevels(self, f)
  local lv = type(f.levels) == "table" and f.levels or {}
  local old = type(f.redeals) == "table" and f.redeals or nil
  for k in pairs(lv) do if not F.DECK_BY_KEY[k] then lv[k] = nil end end
  for _, d in ipairs(F.DECKS) do
    local k = d.key
    if f.decks[k] then
      local L = int(lv[k], 1, F.LEVEL_MAX)
      -- a save that counted re-deals: each one was a raise
      if old and L == 1 then L = min(F.LEVEL_MAX, 1 + int(old[k], 0)) end
      lv[k] = L > 1 and L or nil
    else
      lv[k] = nil
    end
  end
  f.levels = lv
  f.redeals = nil
  local days = type(f.raiseDay) == "table" and f.raiseDay or {}
  for k, v in pairs(days) do if not F.DECK_BY_KEY[k] or type(v) ~= "string" then days[k] = nil end end
  f.raiseDay = days
  f.collectorPaid = int(f.collectorPaid, 0, #F.DECKS * F.LEVEL_MAX)
  -- a Collector Level the save already has (counted re-deals) gives its Deck Boxes and titles now, and a deck
  -- it puts at Level 100 its Eternal title
  collectorCheck(self, f)
  eternalCheck(self, f)
end

---------------------------------------------------------------- levels
function TCF:FaireDeckLevel(key)
  local f = self:FaireState()
  if not f.decks[key] then return 0 end
  return f.levels[key] or 1
end

function TCF:FaireCollectorLevel()
  local f = self:FaireState()
  local n = 0
  for _, d in ipairs(F.DECKS) do if f.decks[d.key] then n = n + (f.levels[d.key] or 1) end end
  return n
end

-- the next Collector Level with a Deck Box, and the next with a title (at, title), after level cl
function TCF:FaireCollectorNext(cl)
  cl = cl or self:FaireCollectorLevel()
  local box = (floor(cl / F.COLLECTOR_BOX_EVERY) + 1) * F.COLLECTOR_BOX_EVERY
  if box > #F.DECKS * F.LEVEL_MAX then box = nil end
  for _, t in ipairs(F.COLLECTOR_TITLES) do if t.at > cl then return box, t.at, t.title end end
  return box, nil, nil
end

-- what Lhara's "keep what raises use" keeps of a card: every full set its deck can raise with now (the fewest
-- Spares of any of its 8 cards, no more than the levels left to Eternal), and at least one; none of an Eternal
-- deck's. So the button never trades away a raise that is ready.
function TCF.FaireRaiseKeep(self, f, c)
  local d = F.DECK_BY_KEY[c.deck]
  if not d then return 1 end
  local L = f.decks[c.deck] and (f.levels[c.deck] or 1) or 0
  if L >= F.LEVEL_MAX then return 0 end
  if L == 0 then return 1 end
  local sets = HUGE
  for _, x in ipairs(d.cards) do sets = min(sets, f.spares[x.id] or 0) end
  return max(1, min(sets, F.LEVEL_MAX - L))
end

---------------------------------------------------------------- the raise
-- what a deck's next raise takes
function TCF:FaireRaiseNeeds(key)
  local f = self:FaireState()
  local d = F.DECK_BY_KEY[key]
  local out = { deck = d, level = 0, missing = {}, cost = 0, spares = 0 }
  if not d or not f.decks[key] then out.why = "turnin"; return out end
  local L = f.levels[key] or 1
  out.level = L
  if L >= F.LEVEL_MAX then out.why, out.eternal = "eternal", true; return out end
  for _, c in ipairs(d.cards) do
    if (f.spares[c.id] or 0) >= 1 then
      out.spares = out.spares + 1
    else
      out.missing[#out.missing + 1] = c
      out.cost = out.cost + TCF.FaireWildPrice(c.rarity, L)
    end
  end
  out.ready = #out.missing == 0
  out.afford = f.tokens >= out.cost
  return out
end

-- a deck its Spares alone can raise now (no tables made: the switch's glow asks on every refresh)
function TCF:FaireRaiseReady(key)
  local f = self:FaireState()
  local d = F.DECK_BY_KEY[key]
  if not (d and f.decks[key]) or (f.levels[key] or 1) >= F.LEVEL_MAX then return false end
  for _, c in ipairs(d.cards) do if (f.spares[c.id] or 0) < 1 then return false end end
  return true
end

function TCF:FaireCanRaise(key, wild)
  local n = self:FaireRaiseNeeds(key)
  if n.why then return false, n.why, n end
  if not n.ready and not wild then return false, "spares", n end
  if not n.afford then return false, "tokens", n end
  return true, nil, n
end

-- one raise, given at once; nothing is printed or refreshed (FaireRaise and FaireRaiseAll do that)
local function raiseOne(self, key, wild, class)
  local ok, why, n = self:FaireCanRaise(key, wild)
  if not ok then return nil, why end
  local f, d = self:FaireState(), F.DECK_BY_KEY[key]
  local from = n.level
  local to = from + 1
  -- the Wild Cards are paid for and used up here: they never become Spares
  if n.cost > 0 then f.tokens = f.tokens - n.cost end
  for _, c in ipairs(d.cards) do
    local have = f.spares[c.id] or 0
    if have >= 1 then f.spares[c.id] = have > 1 and have - 1 or nil end
  end
  f.levels[key] = to
  local res = { key = key, from = from, to = to, wilds = #n.missing, wildTokens = n.cost, tokens = TCF.FaireLevelTokens(to), cache = true }
  self:AddChests(F.PRIZE_CHEST, 1, self:FaireDealFor(class))
  -- the day-one guard: this deck's raise pays TapCoins once a server day
  local day = TCF.FaireNewDay(f.raiseDay[key])
  if day then
    f.raiseDay[key] = day
    res.coins = TCF.FaireLevelCoins(to)
    self:AddCoins(res.coins)
  else
    res.coins, res.held = 0, true
  end
  f.tokens = f.tokens + res.tokens
  local st = f.stats
  st.raises = st.raises + 1
  st.wilds = st.wilds + #n.missing
  if to >= F.LEVEL_MAX then
    res.eternal = eternalTitle(d)
    self:EarnTitle(res.eternal, true)
    local all = true
    for _, x in ipairs(F.DECKS) do if not (f.decks[x.key] and (f.levels[x.key] or 1) >= F.LEVEL_MAX) then all = false end end
    if all then self:EarnTitle(F.ETERNAL_TITLE, true); res.allEternal = true end
  end
  collectorCheck(self, f, res)
  return res
end

-- The raise's notices: one line for the raise itself, and the Eternal edition and the Collector Level's rewards
-- each on a line of their own, so each fits a notice's two lines (Notices.lua) and the reward is never the part
-- cut off. Once a deck's TapCoins are paid for the day the line says so in a few words; the dialog and the
-- tooltips say why.

-- "Collector Level 25: a Darkmoon Deck Box and the title Darkmoon Collector." (nil: nothing)
local function collectorText(boxes, titles, levels)
  if not levels or #levels == 0 then return nil end
  local bits = {}
  if boxes and boxes > 0 then bits[#bits + 1] = boxes == 1 and "a Darkmoon Deck Box" or (boxes .. " Darkmoon Deck Boxes") end
  titles = titles or {}
  if #titles == 1 then
    bits[#bits + 1] = "the title |cffffd100" .. titles[1] .. "|r"
  elseif #titles > 1 then
    bits[#bits + 1] = string.format("%d titles, the newest |cffffd100%s|r", #titles, titles[#titles])
  end
  local s = #bits > 1 and (bits[1] .. " and " .. bits[2]) or bits[1]
  return string.format("Collector Level %d: %s.", levels[#levels], s)
end

-- the Eternal line for the decks that reached it (names of the titles, in raise order; nil: none)
local function eternalText(keys)
  if #keys == 0 then return nil end
  if #keys == 1 then
    local d = F.DECK_BY_KEY[keys[1]]
    return string.format("Your %s deck is Eternal, its final edition: the title |cffffd100%s|r.", d.name, eternalTitle(d))
  end
  local names = {}
  for _, k in ipairs(keys) do names[#names + 1] = F.DECK_BY_KEY[k].name end
  return string.format("Eternal, the final edition: your %s and %s decks, each with its Eternal title.",
    table.concat(names, ", ", 1, #names - 1), names[#names])
end

-- "Paleo raises Beasts to Level 5: a Heroic Cache, 825 TapCoins and 90 Faire Tokens."
function TCF.FaireRaiseText(res)
  local d = F.DECK_BY_KEY[res.key]
  local name = d and d.name or "Darkmoon"
  local with = res.wilds > 0 and string.format(" with %s", res.wilds == 1 and "a Wild Card" or (res.wilds .. " Wild Cards")) or ""
  local to = res.to >= F.LEVEL_MAX and "Eternal" or ("Level " .. res.to)
  if res.coins > 0 then
    return string.format("Paleo raises %s to %s%s: a Heroic Cache, %s TapCoins and %s Faire Tokens.",
      name, to, with, C(res.coins), C(res.tokens))
  end
  return string.format("Paleo raises %s to %s%s: a Heroic Cache and %s Faire Tokens. TapCoins again tomorrow.",
    name, to, with, C(res.tokens))
end

-- every notice for these raises, in order: the raise line, then Eternal, then Collector Level
function TCF.FaireRaiseNotices(list)
  local out = {}
  if #list == 1 then
    out[1] = TCF.FaireRaiseText(list[1])
  elseif #list > 1 then
    out[1] = TCF.FaireRaiseAllText(list)
  end
  local eternals, boxes, titles, levels = {}, 0, {}, {}
  for _, r in ipairs(list) do
    if r.eternal then eternals[#eternals + 1] = r.key end
    boxes = boxes + (r.boxes or 0)
    for _, t in ipairs(r.titles or {}) do titles[#titles + 1] = t end
    for _, m in ipairs(r.collector or {}) do levels[#levels + 1] = m end
  end
  out[#out + 1] = eternalText(eternals)
  out[#out + 1] = collectorText(boxes, titles, levels)
  return out
end

local function tell(self, list)
  for _, s in ipairs(TCF.FaireRaiseNotices(list)) do self:Print(s, true) end
end

function TCF:FaireRaise(key, wild, class, quiet)
  local res, why = raiseOne(self, key, wild, class)
  if not res then return nil, why end
  TCF.faireRaiseFx = { [key] = true }   -- the Album's raise moment (UI_Faire.lua)
  if not quiet then
    tell(self, { res })
    self:PlaySound(res.eternal and "legendary" or "rare")
  end
  self:MarkDirty(); self:RefreshAll()
  return res
end

-- "Raise all ready": every deck its Spares can raise, as long as they can, lowest level first. One notice for
-- the raises (and one each for Eternal and Collector Level).
function TCF:FaireRaiseAll(class)
  local list, fx = {}, {}
  for _ = 1, #F.DECKS * F.LEVEL_MAX do
    local best
    for _, d in ipairs(F.DECKS) do
      if self:FaireRaiseReady(d.key) and (not best or self:FaireDeckLevel(d.key) < self:FaireDeckLevel(best)) then best = d.key end
    end
    if not best then break end
    local res = raiseOne(self, best, false, class)
    if not res then break end
    list[#list + 1] = res
    fx[best] = true
  end
  if #list == 0 then return list end
  TCF.faireRaiseFx = fx
  tell(self, list)
  local eternal = false
  for _, r in ipairs(list) do if r.eternal then eternal = true end end
  self:PlaySound(eternal and "legendary" or "rare")
  self:MarkDirty(); self:RefreshAll()
  return list
end

-- the raise line for many raises: the decks and their new levels when it is one or two decks and every raise
-- paid its TapCoins, else how many raises; what they paid all together
function TCF.FaireRaiseAllText(list)
  if #list == 1 then return TCF.FaireRaiseText(list[1]) end
  local top, order, coins, tokens, held = {}, {}, 0, 0, false
  for _, r in ipairs(list) do
    if not top[r.key] then order[#order + 1] = r.key end
    top[r.key] = r.to
    coins, tokens = coins + r.coins, tokens + r.tokens
    if r.held then held = true end
  end
  local which
  if #order <= 2 and not held then
    local decks = {}
    for _, k in ipairs(order) do
      decks[#decks + 1] = string.format("%s to %s", F.DECK_BY_KEY[k].name, top[k] >= F.LEVEL_MAX and "Eternal" or ("Level " .. top[k]))
    end
    which = table.concat(decks, " and ")
  else
    which = string.format("your decks %d %s", #list, plural(#list, "time", "times"))
  end
  local pays = coins > 0 and string.format("%d Heroic Caches, %s TapCoins and %s Faire Tokens", #list, C(coins), C(tokens))
    or string.format("%d Heroic Caches and %s Faire Tokens", #list, C(tokens))
  local s = string.format("Paleo raises %s: %s.", which, pays)
  if held then s = s .. (coins > 0 and " More TapCoins tomorrow." or " TapCoins again tomorrow.") end
  return s
end

-- (1.8.0 names) the re-deal is a raise with Spares alone
function TCF:FaireCanRedeal(key) return (self:FaireCanRaise(key, false)) end
function TCF:FaireRedeal(key, class) return self:FaireRaise(key, false, class) ~= nil end

---------------------------------------------------------------- titles
-- a deck's Eternal title takes the place of its Gilded one: the Gilded one stays saved but isn't listed
do
  local hidden = TCF.TitleHidden
  function TCF:TitleHidden(t)
    if hidden and hidden(self, t) then return true end
    if type(t) == "string" and t:sub(1, #F.GILDED_PREFIX) == F.GILDED_PREFIX then
      local titles = self.db and self.db.titles
      if type(titles) == "table" and titles[F.ETERNAL_PREFIX .. t:sub(#F.GILDED_PREFIX + 1)] then return true end
    end
    return false
  end
end

---------------------------------------------------------------- test boosts and the daily reset
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  -- every deck turned in and Gilded, so it has a level
  local function turnAll(self)
    local f = self:FaireState()
    for _, c in ipairs(F.CARDS) do f.album[c.id] = 2 end
    for _, d in ipairs(F.DECKS) do
      if not f.decks[d.key] then f.decks[d.key] = time(); self:EarnTitle(d.title, true) end
      f.gilded[d.key] = f.gilded[d.key] or time()
    end
    self:FaireSyncPrizes()
    return f
  end
  local function setAll(self, fn)
    local f = turnAll(self)
    for _, d in ipairs(F.DECKS) do f.levels[d.key] = max(1, min(F.LEVEL_MAX, fn(f.levels[d.key] or 1))) end
    local out = {}
    collectorCheck(self, f, out)
    local e = eternalText(eternalCheck(self, f))
    if e then self:Print(e, true) end
    local m = collectorText(out.boxes, out.titles, out.collector)
    if m then self:Print(m, true) end
  end
  R("Faire", "faireraiseready", "Every deck turned in, a Spare of every card", function(self)
    local f = turnAll(self)
    for _, c in ipairs(F.CARDS) do f.spares[c.id] = (f.spares[c.id] or 0) + 1 end
  end)
  R("Faire", "fairelevelup", "Every deck up a level", function(self) setAll(self, function(L) return L + 1 end) end)
  R("Faire", "fairelevel10", "Every deck to Level 10", function(self) setAll(self, function() return 10 end) end)
  R("Faire", "fairelevel99", "Every deck to Level 99", function(self) setAll(self, function() return F.LEVEL_MAX - 1 end) end)
end
if TCF.RegisterTestDayReset then
  -- each deck's raise pays its TapCoins again
  TCF.RegisterTestDayReset("fairelevels", function(self) self:FaireState().raiseDay = {} end)
end
