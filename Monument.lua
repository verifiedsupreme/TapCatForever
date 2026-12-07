-- TapCatForever: the Tycoon's Monument and the Goldsmith's Exchange (1.7.17).
--
-- The Monument: a statue of your cat that the whole account builds with Trade Gold, the one place
-- Trade Gold goes outside a cat's own business. Any cat can pour its gold in; selling a business
-- never takes the Monument down (it lives in TapCatForeverDB.monument, account-wide).
--   * Tier n costs MONUMENT_BASE * n^MONUMENT_POWER Trade Gold up to tier MONUMENT_KNEE (1.2e5 * n^12:
--     tier 1 is 120K, tier 5 about 2.9e13, tier 10 1.2e17, tier 20 about 4.9e20), then
--     cost(20) * (n / 20)^MONUMENT_TAIL (squared: tier 25 about 7.7e20, tier 30 about 1.1e21; all of
--     tiers 21-30 about 8.1e21, 8 times tiers 1-20). Gold poured past a tier counts toward the next one. (1.8.0 retune: it was 1e9 * 8^n, set when Renown was broken.
--     On the fixed Renown curve a player's income grows fast for a month and then only about
--     steadily, so a cost that grows by the same factor every tier put the Gold statue a year away
--     and Mithril out of reach. With the power the factor shrinks as tiers go up. tools/trade_sim.py
--     --renown, good player: bronze about day 10, silver about day 27, gold about day 56, mithril about
--     day 238, diamond about day 950-1000 (the very long goal, about 2.5 years; the flatter tail past
--     tier 20 keeps it there, n^12 all the way put it about 40 years off); casual player about twice
--     as long or more.)
--   * Every tier: +1% Trade Gold for every cat on the account (Professions.lua TCF:EarnGold
--     multiplies by TCF:MonumentMult) and, once, 50 * n TapCoins (at most 1,000 for a tier; 1.8.0:
--     halved from 100 * n, at most 2,000, so the faster tiers don't flood TapCoins).
--   * Statue looks at tiers 1 (stone), 5 (bronze), 10 (silver), 15 (gold), 20 (mithril), 30 (diamond),
--     shown on the Professions header (UI_Monument.lua) and in the party profile (Party.lua, k=<tier>).
--   * Titles at tiers 10, 20 and 30: Tycoon, Trade Prince, Magnate.
-- The Goldsmith's Exchange (opens at Monument tier 1): the goblin goldsmith buys Trade Gold for
-- TapCoins, at most EXCHANGE_WEEKLY coins a week for the whole account (not per cat, so alts can't
-- farm it). A coin costs EXCHANGE_SECONDS of the cat's gathering income (with its Renown and the
-- Monument, as TCF:EarnGold pays it), and EXCHANGE_RISE (0.06%) more for each coin bought that week,
-- compounding, so the week's last coin costs about 20 times the first (1.0006^4999). (1.8.0: 5,000 a
-- week, was 300 at 1% a coin, which gave the same 20 times; 1.01^5000 would be absurd.) Selling a business
-- never makes coins cheaper: the price never drops below the best income the cat ever had (kept in
-- db.monument.best, written before a sale too), nor below EXCHANGE_LIFE of all the Trade Gold the cat
-- ever earned (for cats whose gold comes from Herbalism, Fishing, Cooking or stock), nor EXCHANGE_FLOOR.
-- Weeks follow the realm's weekly reset (C_DateAndTime.GetSecondsUntilWeeklyReset, on the realm's
-- clock; without it, Tuesday 15:00 UTC), never the computer's time zone. The week start is a number
-- and a new week only counts when it starts at least half a week after the stored one, so the cap
-- can't be reset again by DST, a time zone change or a clock moved back and forward.
-- Leaderboard (Leaderboard.lua LeaderboardOwnExtra): TCF:TycoonStats() gives the Monument tier, the
-- best Renown, Masterworks crafted, the best guild rank and the profession sets finished.
--
-- PUBLIC API
--   TCF:MonumentState()            db.monument { tier, progress, poured, paid, byClass, ex }
--   TCF:MonumentTier()             0..MONUMENT_MAX_TIER
--   TCF:MonumentMult()             1 + 1% per tier (cheap: EarnGold calls it)
--   TCF.MonumentCost(n)            Trade Gold for tier n
--   TCF:MonumentNeed()             gold still needed for the next tier (nil when finished)
--   TCF:MonumentPour(amount|"all"|"tier")   pour the current cat's Trade Gold in (says so in chat)
--                                  -> ok, why not (nil when it worked), tiers gained, TapCoins paid
--   TCF.MonumentLook(tier)         the statue look row { tier, key, name, icon, art, color }
--   TCF.MonumentNextLook(tier) / TCF.MonumentNextTitle(tier)
--   TCF.MonumentAddDecor(d) / TCF:MonumentDecorOn(d)   decorations around the statue (TCF.MONUMENT_DECOR)
--   TCF:ExchangeState()            { week (start, server seconds), bought } for this week (resets itself)
--   TCF.ExchangeWeekKey()          when the current week started (server seconds)
--   TCF:ExchangeRemember()         keep the current cat's income as its best (PrestigeTrade calls it)
--   TCF:ExchangeLeft()             coins still for sale this week
--   TCF:ExchangeBase()             price of a coin before this week's rise, for the current cat
--   TCF:ExchangeCost(n)            Trade Gold for the next n coins
--   TCF:ExchangeMaxBuy()           coins the current cat can afford now (within the cap)
--   TCF:ExchangeBuy(n|"max")       -> ok, msg
--   TCF:TycoonStats()              m, rn, mw, gr, st (the leaderboard's Tycoon numbers)
local ADDON, TCF = ...
local floor, min, max = math.floor, math.min, math.max

TCF.MONUMENT_BASE, TCF.MONUMENT_POWER = 1.2e5, 12   -- tier n costs BASE * n^POWER up to the knee (1.8.0)
TCF.MONUMENT_KNEE, TCF.MONUMENT_TAIL = 20, 2   -- past tier 20: cost(20) * (n / 20)^TAIL
TCF.MONUMENT_BONUS = 0.01                 -- Trade Gold per tier, every cat
TCF.MONUMENT_COINS, TCF.MONUMENT_COINS_CAP = 50, 1000   -- TapCoins for tier n: 50 * n, at most 1,000
TCF.MONUMENT_MAX_TIER = 300               -- "finished" (tier 300 alone costs about 1.1e23, tiers 1-300 about 1.1e25: never in play)
TCF.EXCHANGE_WEEKLY = 5000                -- TapCoins a week, whole account (1.8.0: was 300)
TCF.EXCHANGE_SECONDS = 120                -- a coin costs 2 minutes of the cat's gathering income
TCF.EXCHANGE_RISE = 0.0006                -- 0.06% more for each coin bought this week (was 1% at 300 a week):
                                          -- the 5,000th coin costs about 20 times the first, as the 300th did
TCF.EXCHANGE_FLOOR = 1e6                  -- and never less than this
TCF.EXCHANGE_LIFE = 1e-5                  -- nor less than this share of the cat's lifetime Trade Gold
TCF.EXCHANGE_FALLBACK_RESET = 5 * 86400 + 15 * 3600   -- no realm reset known: Tuesday 15:00 UTC (1970-01-06 was a Tuesday)
TCF.EXCHANGE_MIN_TIER = 1                 -- the goldsmith deals with Monument builders

local ART = "Interface\\AddOns\\TapCatForever\\Art\\v\\"
-- statue looks: from tier, art key, name, text colour
TCF.MONUMENT_LOOKS = {
  { tier = 0,  key = "plinth",  name = "Empty plinth",    color = { 0.75, 0.72, 0.68 } },
  { tier = 1,  key = "stone",   name = "Stone statue",    color = { 0.78, 0.76, 0.72 } },
  { tier = 5,  key = "bronze",  name = "Bronze statue",   color = { 0.85, 0.58, 0.30 } },
  { tier = 10, key = "silver",  name = "Silver statue",   color = { 0.86, 0.89, 0.94 } },
  { tier = 15, key = "gold",    name = "Gold statue",     color = { 1.00, 0.82, 0.25 } },
  { tier = 20, key = "mithril", name = "Mithril statue",  color = { 0.62, 0.88, 1.00 } },
  { tier = 30, key = "diamond", name = "Diamond statue",  color = { 0.80, 0.97, 1.00 } },
}
for _, l in ipairs(TCF.MONUMENT_LOOKS) do
  l.icon = ART .. "ic_mon_" .. l.key     -- 64 x 64, the header button
  l.art = ART .. "mon_" .. l.key         -- 128 x 128, the Monument panel
end
TCF.MONUMENT_TITLES = { { tier = 10, title = "Tycoon" }, { tier = 20, title = "Trade Prince" }, { tier = 30, title = "Magnate" } }
-- Decorations other systems put around the statue (cosmetic only; UI_Monument.lua draws them in the
-- panel): { key, name, art, w, h, x, y (from the statue's centre, y up), how, test = fn(self) -> bool }.
-- Cross-Pollination (Grove.lua) adds a beehive at Grove Mastery 10 and a flower wreath at 20.
TCF.MONUMENT_DECOR = TCF.MONUMENT_DECOR or {}
function TCF.MonumentAddDecor(d)
  for i, e in ipairs(TCF.MONUMENT_DECOR) do if e.key == d.key then TCF.MONUMENT_DECOR[i] = d; return d end end
  TCF.MONUMENT_DECOR[#TCF.MONUMENT_DECOR + 1] = d
  return d
end
function TCF:MonumentDecorOn(d)
  local ok, on = pcall(d.test, self)
  return ok and on and true or false
end

local function num(v)
  v = tonumber(v)
  if not v or v ~= v or v == math.huge or v == -math.huge then return 0 end
  return v
end

-- the saved state, repaired (an older save has none: tier 0)
local function mon(self)
  local db = self.db
  if type(db.monument) ~= "table" then db.monument = {} end
  local m = db.monument
  m.tier = max(0, min(TCF.MONUMENT_MAX_TIER, floor(num(m.tier))))
  m.progress = max(0, num(m.progress))
  m.poured = max(0, num(m.poured))
  m.paid = max(0, floor(num(m.paid)))
  if type(m.byClass) ~= "table" then m.byClass = {} end
  if type(m.ex) ~= "table" then m.ex = { week = 0, bought = 0 } end
  m.ex.bought = min(TCF.EXCHANGE_WEEKLY, max(0, floor(num(m.ex.bought))))
  m.ex.week = max(0, num(m.ex.week))
  if type(m.best) ~= "table" then m.best = {} end
  m.exTotal = max(0, floor(num(m.exTotal)))
  return m
end
function TCF:MonumentState() return mon(self) end

function TCF:MonumentTier()
  local m = self.db and self.db.monument
  local t = type(m) == "table" and num(m.tier) or 0
  return max(0, min(TCF.MONUMENT_MAX_TIER, floor(t)))
end

-- called by every TCF:EarnGold, so it only reads
function TCF:MonumentMult()
  local m = self.db and self.db.monument
  if type(m) ~= "table" then return 1 end
  local t = tonumber(m.tier)
  if not t or t ~= t or t <= 0 then return 1 end
  return 1 + TCF.MONUMENT_BONUS * min(TCF.MONUMENT_MAX_TIER, floor(t))
end

function TCF.MonumentCost(n)
  local k = TCF.MONUMENT_KNEE
  if n <= k then return TCF.MONUMENT_BASE * n ^ TCF.MONUMENT_POWER end
  return TCF.MONUMENT_BASE * k ^ TCF.MONUMENT_POWER * (n / k) ^ TCF.MONUMENT_TAIL
end

function TCF:MonumentNeed()
  local m = mon(self)
  if m.tier >= TCF.MONUMENT_MAX_TIER then return nil end
  return max(0, TCF.MonumentCost(m.tier + 1) - m.progress)
end

function TCF.MonumentLook(tier)
  local look = TCF.MONUMENT_LOOKS[1]
  for _, l in ipairs(TCF.MONUMENT_LOOKS) do if (tier or 0) >= l.tier then look = l end end
  return look
end
function TCF.MonumentNextLook(tier)
  for _, l in ipairs(TCF.MONUMENT_LOOKS) do if l.tier > (tier or 0) then return l end end
end
function TCF.MonumentNextTitle(tier)
  for _, t in ipairs(TCF.MONUMENT_TITLES) do if t.tier > (tier or 0) then return t end end
end
function TCF.MonumentTierCoins(n) return min(TCF.MONUMENT_COINS_CAP, TCF.MONUMENT_COINS * n) end

-- a new tier: its TapCoins (once per tier for the account) and its title
local function reached(self, m, t)
  local coins = 0
  if t > m.paid then
    coins = TCF.MonumentTierCoins(t)
    m.paid = t
    self:AddCoins(coins)
  end
  for _, e in ipairs(TCF.MONUMENT_TITLES) do
    if e.tier == t and self.EarnTitle then self:EarnTitle(e.title) end
  end
  return coins
end
-- one chat line for a pour that raised the Monument (however many tiers), and one for a new look
local function announce(self, before, after, coins)
  local n = after - before
  self:Print(string.format("The Monument rises to |cffffd100tier %d|r%s. Every cat now earns %d%% more Trade Gold.%s",
    after, n > 1 and string.format(" (%d tiers at once)", n) or "", floor(TCF.MONUMENT_BONUS * 100 * after + 0.5),
    coins > 0 and string.format(" +%s TapCoins.", TCF.Commas(coins)) or ""), true)
  local look = TCF.MonumentLook(after)
  if look.tier > before then self:Print(string.format("Your cat's statue is now a |cffffd100%s|r.", look.name:lower()), true) end
end

-- Pours the current cat's Trade Gold into the Monument. amount: a number, "all" or "tier" (just
-- what the next tier still needs). Returns ok and, when it didn't work, why (a line for chat).
function TCF:MonumentPour(amount)
  local m = mon(self)
  local s = self:ProfState()
  if m.tier >= TCF.MONUMENT_MAX_TIER then return false, "The Monument is finished. There is nothing left to build." end
  local gold = num(s.gold)
  if amount == "all" then amount = gold
  elseif amount == "tier" then amount = self:MonumentNeed() or 0 end
  amount = num(amount)
  if amount <= 0 then return false, "Pour some Trade Gold in first." end
  if gold < 1 then return false, "This cat has no Trade Gold to pour." end
  if amount > gold then
    if amount == (self:MonumentNeed() or -1) then return false, "This cat doesn't have enough Trade Gold to finish the tier." end
    amount = gold
  end
  -- never more than the last tier can take
  local room = 0
  for t = m.tier + 1, TCF.MONUMENT_MAX_TIER do
    room = room + TCF.MonumentCost(t)
    if room >= amount + m.progress then break end
  end
  amount = min(amount, max(0, room - m.progress))
  if amount <= 0 or not self:SpendGold(amount) then return false, "This cat doesn't have that much Trade Gold." end
  m.poured = m.poured + amount
  m.progress = m.progress + amount
  local cl = self.tradeClass or self.db.class or "?"
  m.byClass[cl] = num(m.byClass[cl]) + amount
  local before, coins = m.tier, 0
  while m.tier < TCF.MONUMENT_MAX_TIER do
    local cost = TCF.MonumentCost(m.tier + 1)
    -- (a tier poured exactly can land a hair short in floating point)
    if m.progress < cost * (1 - 1e-9) then break end
    m.progress = max(0, m.progress - cost)
    m.tier = m.tier + 1
    coins = coins + reached(self, m, m.tier)
  end
  if m.tier >= TCF.MONUMENT_MAX_TIER then m.progress = 0 end
  if not self.tradeQuiet then self:Print(string.format("Poured %s Trade Gold into the Monument.", TCF.GoldStr(amount)), true) end
  if m.tier > before then
    if not self.tradeQuiet then announce(self, before, m.tier, coins) end
    self:PlaySound("ach")
  end
  self:MarkDirty()
  return true, nil, m.tier - before, coins
end

---------------------------------------------------------------- the Goldsmith's Exchange
local WEEK = 7 * 86400
-- when this week started, in server seconds: the realm's weekly reset. Plain arithmetic on the
-- server's clock, never date() (that is the computer's time zone, which DST and the player can move).
local function weekKey()
  local now = TCF.ProfNow and TCF.ProfNow() or time()
  if C_DateAndTime and C_DateAndTime.GetSecondsUntilWeeklyReset then
    local ok, left = pcall(C_DateAndTime.GetSecondsUntilWeeklyReset)
    if ok and type(left) == "number" and not (TCF.IsSecret and TCF.IsSecret(left)) and left == left and left >= 0 and left <= WEEK + 3600 then
      return floor((now + left - WEEK) / 60 + 0.5) * 60   -- (to the minute: the two clocks are read a moment apart)
    end
  end
  local r = TCF.EXCHANGE_FALLBACK_RESET
  return floor((now - r) / WEEK) * WEEK + r
end
TCF.ExchangeWeekKey = weekKey

function TCF:ExchangeState()
  local m = mon(self)
  local wk = weekKey()
  -- only forward, and only a real new week: a start that moved by a few hours is the same week
  if wk >= m.ex.week + WEEK / 2 then m.ex.week, m.ex.bought = wk, 0 end
  return m.ex
end
function TCF:ExchangeOpen() return self:MonumentTier() >= TCF.EXCHANGE_MIN_TIER end
function TCF:ExchangeLeft() return max(0, TCF.EXCHANGE_WEEKLY - self:ExchangeState().bought) end

-- what this cat's spots earn in a second, with its Renown and the Monument (as TCF:EarnGold pays it)
function TCF:ExchangeIncome()
  local s = self:ProfState()
  local ok, inc = pcall(self.GatherIncome, self)
  inc = ok and num(inc) or 0
  return max(0, inc * (1 + 0.02 * num(s.renown)) * self:MonumentMult())
end
-- the best income this cat ever had: a sale resets its spots, never this
function TCF:ExchangeRemember()
  local m = mon(self)
  local cl = self.tradeClass or self.db.class or "?"
  local inc = self:ExchangeIncome()
  local best = max(0, num(m.best[cl]))
  if inc > best then m.best[cl] = inc; best = inc end
  return inc, best
end
function TCF:ExchangeBase()
  local _, best = self:ExchangeRemember()
  local life = max(0, num(self:ProfState().lifetime))
  return max(TCF.EXCHANGE_FLOOR, TCF.EXCHANGE_SECONDS * best, TCF.EXCHANGE_LIFE * life)
end
-- n coins in a row, the first at `first`, each EXCHANGE_RISE dearer than the one before:
-- first * (r^n - 1) / (r - 1). Every number stays small (r^5000 is about 20), so no overflow.
local function series(first, n)
  if n <= 0 then return 0 end
  local rise = TCF.EXCHANGE_RISE
  if n == 1 or rise <= 0 then return first * n end
  return first * ((1 + rise) ^ n - 1) / rise
end
-- the price of the next coin this week, for the current cat
local function nextPrice(self)
  return self:ExchangeBase() * (1 + max(0, TCF.EXCHANGE_RISE)) ^ self:ExchangeState().bought
end
-- the next n coins this week, each a little dearer than the one before
function TCF:ExchangeCost(n)
  n = max(0, floor(num(n)))
  if n == 0 then return 0 end
  return series(nextPrice(self), n)
end
function TCF:ExchangeMaxBuy()
  local left = self:ExchangeLeft()
  if left <= 0 or not self:ExchangeOpen() then return 0 end
  local gold = num(self:ProfState().gold)
  local first = nextPrice(self)
  if not (first > 0 and first < math.huge) or gold < first then return 0 end
  local rise = TCF.EXCHANGE_RISE
  local n = left
  if rise > 0 then
    -- solve first * (r^n - 1) / rise <= gold for n, then step to the exact answer (rounding)
    local x = math.log(1 + gold * rise / first) / math.log(1 + rise)
    if x == x and x < left then n = max(0, floor(x)) end
  else
    n = min(left, floor(gold / first))
  end
  while n > 0 and series(first, n) > gold do n = n - 1 end
  while n < left and series(first, n + 1) <= gold do n = n + 1 end
  return n
end

function TCF:ExchangeBuy(n)
  if not self:ExchangeOpen() then
    return false, string.format("The goldsmith only deals with Monument builders. Raise the Monument to tier %d first.", TCF.EXCHANGE_MIN_TIER)
  end
  local left = self:ExchangeLeft()
  if left <= 0 then return false, "The goldsmith has sold all the TapCoins he will this week. More after the weekly reset." end
  if n == "max" then n = self:ExchangeMaxBuy() else n = min(left, max(0, floor(num(n)))) end
  if n <= 0 then return false, "This cat doesn't have enough Trade Gold for a TapCoin yet." end
  local cost = self:ExchangeCost(n)
  if not self:SpendGold(cost) then return false, "This cat doesn't have enough Trade Gold for that many." end
  local ex, m = self:ExchangeState(), mon(self)
  ex.bought = ex.bought + n
  m.exTotal = m.exTotal + n
  self:AddCoins(n)
  self:PlaySound("buy")
  self:MarkDirty()
  return true, string.format("The goldsmith took %s Trade Gold for %s TapCoins (%s of %s this week).",
    TCF.GoldStr(cost), TCF.Commas(n), TCF.Commas(ex.bought), TCF.Commas(TCF.EXCHANGE_WEEKLY))
end

---------------------------------------------------------------- leaderboard numbers
-- m: Monument tier, rn: best Renown of any cat, mw: Masterworks crafted by all cats,
-- gr: best guild rank of any cat (1 Initiate .. 7 Grand Master), st: profession sets finished
function TCF:TycoonStats()
  local db = self.db
  local m, rn, mw, gr, st = self:MonumentTier(), 0, 0, 1, 0
  local ranks = TCF.GUILD_RANKS or {}
  for _, cl in ipairs(TCF.TradeClasses and TCF.TradeClasses(self) or {}) do
    local cd = db.classData and db.classData[cl]
    local s = type(cd) == "table" and cd.trade
    if type(s) == "table" then
      rn = max(rn, num(s.renown))
      local d = s.depth
      if type(d) == "table" then
        mw = mw + max(0, num(d.masterworks))
        if type(d.rep) == "table" then
          for _, rep in pairs(d.rep) do
            rep = num(rep)
            for i, e in ipairs(ranks) do if rep >= e.rep then gr = max(gr, i) end end
          end
        end
      end
    end
  end
  local titles = type(db.titles) == "table" and db.titles or {}
  for _, def in ipairs(TCF.COSMETIC_SETS or {}) do
    if def.title and titles[def.title] then st = st + 1 end
  end
  if self.HallBestRenown then rn = max(rn, num(self:HallBestRenown())) end   -- (1.7.17) the Hall of Renown's best ever (the Renown board)
  local cap = 999999999
  return min(m, cap), min(floor(rn), cap), min(floor(mw), cap), min(gr, 99), min(st, 999)
end

---------------------------------------------------------------- test boosts (TestTools.lua, test mode only)
-- the Monument rises n tiers: this cat gets the Trade Gold each tier still needs and pours it in, so
-- the TapCoins, titles and looks come exactly as they do in play
local function testTiers(self, n)
  local up = 0
  for _ = 1, n do
    local need = self:MonumentNeed()
    if not need then break end
    local s = self:ProfState()
    s.gold = num(s.gold) + need + 1
    local ok, _, gained = self:MonumentPour("tier")
    if not ok then break end
    up = up + (gained or 0)
  end
  return up > 0
end
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  R("Monument", "montier", "Monument +1 tier", function(self) return testTiers(self, 1) end, { all = true })
  R("Monument", "montier5", "Monument +5 tiers", function(self) return testTiers(self, 5) end)
  R("Monument", "montier10", "Monument tier 10", function(self)
    local t = self:MonumentTier()
    if t >= 10 then return false end
    return testTiers(self, 10 - t)
  end)
  R("Monument", "monexcap", "Exchange cap reset", function(self) mon(self).ex.bought = 0 end, { all = true })
  -- the weekly reset: the goldsmith sells his full 5,000 TapCoins again
  TCF.RegisterTestWeekReset("monument", function(self) mon(self).ex.bought = 0 end)
end

-- one line for a party member's profile (Party.lua): "Monument: Bronze statue (tier 7)"
function TCF.MonumentProfileLine(tier)
  tier = floor(num(tier))
  if tier <= 0 then return nil end
  return string.format("Monument: %s (tier %d)", TCF.MonumentLook(tier).name, tier)
end
