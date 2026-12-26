-- TapCatForever: Fishing. Your cat fishes by itself (auto fishing, on from the moment Fishing is
-- learned, also offline), and Pip the Fishing Buddy fishes beside it once hired. Fishing by hand is a
-- bobber mini-game (cast, wait, click "Reel in" the moment the bobber splashes) that pays far more:
-- a quick reel is Perfect, catches in a row build a streak, now and then a big one bites, and some
-- catches only ever come by hand (Angler's Finds, the daily contest's Speckled Tastyfish).
-- Rare catches: Mr. Pinchy (a wish) and Messages in a Bottle (Prize Tickets).
--
-- (1.9.1) What a catch pays is seconds of the cat's income (TCF:GatherIncome, before Renown; EarnGold adds
-- Renown once), so fishing keeps its worth as a business grows. A fish's fixed MAT value stays as it was:
-- Dyes, BossPrep's fish oil, Alchemy, the Satchel and Gear price their own things from it at load time.
-- What a fish sells for in the Bag is TCF:MatSaleValue (a small share of its reel-in pay).
-- notes/1.9.1/fishing.md has the design and the measured numbers.
local ADDON, TCF = ...

local floor, min, max, random = math.floor, math.min, math.max, math.random

-- fish: key, name, icon, MAT value (kept for the things priced from it at load time)
local FISH = {
  { "smallfish",  "Raw Brilliant Smallfish",     "INV_Misc_Fish_02", 2e3 },
  { "longjaw",    "Raw Longjaw Mud Snapper",     "INV_Misc_Fish_04", 4e3 },
  { "bristle",    "Raw Bristle Whisker Catfish", "INV_Misc_Fish_05", 2e4 },
  { "blackmouth", "Oily Blackmouth",             "INV_Misc_Fish_07", 3e4 },
  { "trout",      "Raw Mithril Head Trout",      "INV_Misc_Fish_08", 1.5e5 },
  { "rockscale",  "Raw Rockscale Cod",           "INV_Misc_Fish_16", 2e5 },
  { "nightfin",   "Raw Nightfin Snapper",        "INV_Misc_Fish_03", 1e6 },
  { "sunscale",   "Raw Sunscale Salmon",         "INV_Misc_Fish_20", 1.3e6 },
  { "eel",        "Stonescale Eel",              "INV_Misc_Fish_36", 6e6 },
  { "whitescale", "Raw Whitescale Salmon",       "INV_Misc_Fish_21", 7e6 },
  { "boot",       "Old Boot",                    "INV_Boots_02",     50 },
  { "pinchy",     "Mr. Pinchy",                  "INV_Misc_Fish_35", 1e7 },
  -- (1.9.1) caught only by hand: the contest's fish and the Angler's Finds
  { "tastyfish",  "Speckled Tastyfish",          "INV_Misc_Fish_09", 4e3 },
  { "deviate",    "Deviate Fish",                "INV_Misc_Fish_10", 2e4 },
  { "wintersquid","Winter Squid",                "INV_Misc_Fish_13", 1e6 },
  { "ironjaw",    "Old Ironjaw",                 "INV_Misc_Fish_32", 1e7 },
  { "crafty",     "Old Crafty",                  "INV_Misc_Fish_31", 1e7 },
}
for _, f in ipairs(FISH) do TCF.AddMat(f[1], f[2], f[3], f[4], "fishing") end
-- the two old trophy fish are rare: a companion asks before eating one (CompanionTreats.lua), and the
-- cosmetic multiplier never touches them (Professions.lua)
TCF.COSMETIC_MAT_KEEP.ironjaw, TCF.COSMETIC_MAT_KEEP.crafty = true, true
TCF.FISH_HAND_ONLY = { tastyfish = true, deviate = true, wintersquid = true, ironjaw = true, crafty = true }

TCF.FISHING_SPOTS = {
  { key = "pond",     name = "Goldshire Pond",      skill = 1,   fish = { "smallfish", "longjaw" } },
  { key = "westfall", name = "Westfall Coast",      skill = 50,  fish = { "bristle", "blackmouth" } },
  { key = "stv",      name = "Stranglethorn Vale",  skill = 125, fish = { "trout", "rockscale" } },
  { key = "feralas",  name = "Feralas",             skill = 200, fish = { "nightfin", "sunscale" } },
  { key = "azshara",  name = "Azshara",             skill = 250, fish = { "eel", "whitescale" } },
}
-- 1.6: skill-ups use each spot's teach level (Professions.lua TCF.SetTeachLevels)
TCF.SetTeachLevels(TCF.FISHING_SPOTS, function(sp) return sp.skill end, function(sp, t) sp.teach = t end)

---------------------------------------------------------------- numbers (1.9.1)
-- Reel-in pay, in seconds of the cat's income (before Renown). Within a spot the two fish are still
-- caught half and half; bait still brings the second (better) one.
TCF.FISH_PAY = {
  smallfish = 8,    longjaw = 10,
  bristle = 9.5,    blackmouth = 12,
  trout = 11,       rockscale = 14,
  nightfin = 12.5,  sunscale = 15.5,
  eel = 13.5,       whitescale = 17,
  boot = 0.5,
  tastyfish = 12, deviate = 12, wintersquid = 16, ironjaw = 30, crafty = 34,
  pinchy = 200,     -- only for his Bag price: catching him is a wish, not pay
}
TCF.FISH_AUTO_SHARE = 0.15     -- an auto catch (your cat or Pip) pays this share of the reel-in pay
TCF.FISH_SALE_SHARE = 0.05     -- a fish sells in the Bag for this share of its reel-in pay
TCF.FISH_INCOME_FLOOR = 1000   -- income never counts as less than this (a cat right after a sale)
TCF.FISH_AUTO_EVERY = 60       -- your cat's auto catch, in seconds
TCF.FISH_AUTO_SKILL = 0.25     -- an auto catch's skill-up chance, against a hand catch's
TCF.FISH_HAND_PAUSE = 30       -- auto fishing rests this long after your last cast by hand
-- the mini-game
TCF.FISH_BITE = { 1.5, 4 }     -- seconds from the cast to the splash (was 2 to 7)
TCF.FISH_SPLASH = 1.2          -- the splash: this long to click Reel in (was 1.4)
TCF.FISH_PERFECT = 0.45        -- reeled in this soon after the splash: Perfect
TCF.FISH_PERFECT_MULT = 1.5    -- Perfect: pay and rare odds; and two skill-up rolls
TCF.FISH_STREAK_STEP, TCF.FISH_STREAK_MAX = 0.03, 0.30
TCF.FISH_STREAK_IDLE = 30      -- this long without a cast ends the streak
TCF.FISH_BIG_CHANCE = 1 / 30   -- a hand cast's chance of a big one
TCF.FISH_BIG_WINDOW, TCF.FISH_BIG_CLICKS, TCF.FISH_BIG_MULT = 1.5, 3, 5
TCF.FISH_JUNK = { hand = 0.04, auto = 0.08 }

-- Rare catch odds. Auto fishing and Pip fish all day (and offline), so their rare odds are much lower and
-- food luck doesn't help them; luck (and a Perfect reel) only boosts your own Reel in catches.
-- Mr. Pinchy by hand is 1 in 400 (1.9.0: 1 in 250): casts are quicker now and Perfect reels make him likelier,
-- so an hour at the dock finds about as many as an hour did in 1.9.0. Auto and Pip are 1 in 3,000 and 1 in
-- 1,000 (1.9.0's buddy: 1 in 2,000 and 1 in 667): your cat and Pip at level 5 together make 4,320 catches a
-- day, so they find what 1.9.0's buddy at level 5 found in its 2,880. notes/1.9.1/fishing.md has the numbers.
TCF.FISH_ODDS = { pinchy = 0.0025, treasure = 0.011, find = 1 / 150, buddyPinchy = 1 / 3000, buddyTreasure = 0.001 }
-- Mr. Pinchy's gold wish: this many seconds of your mines' output
TCF.PINCHY_GOLD_SECONDS = 600

-- Angler's Finds: hand catches only, weighted by spot like the Workshop's rare finds
TCF.ANGLER_FINDS = {
  { key = "deviate",     w = 55, spot = 1 },
  { key = "wintersquid", w = 25, spot = 4 },
  { key = "ironjaw",     w = 10, spot = 3 },
  { key = "crafty",      w = 10, spot = 5 },
}
TCF.FISH_TROPHIES = { "ironjaw", "crafty" }   -- the first of each is mounted on the dock post

-- Pip the Fishing Buddy: price in seconds of the cat's income (never less than half the best income it
-- had since learning Fishing), plus fish. Kept when the business is sold.
TCF.BUDDY_NAME = "Pip"
TCF.BUDDY_LEVELS = {
  { name = "Fishing Buddy",          every = 120, secs = 120,   fish = "smallfish",  n = 20 },
  { name = "Seasoned Angler",        every = 90,  secs = 900,   fish = "blackmouth", n = 100 },
  { name = "Master Angler",          every = 60,  secs = 3600,  fish = "rockscale",  n = 200 },
  { name = "Fishing Legend",         every = 45,  secs = 10800, fish = "sunscale",   n = 300 },
  { name = "Nat Pagle's Apprentice", every = 30,  secs = 28800, fish = "whitescale", n = 400 },
}

-- Riggle's Fishing Contest (daily, for the whole account, by the server's day)
TCF.FISH_CONTEST = {
  goal = 20, coins = 60, tickets = 10, name = "Riggle's Fishing Contest",
  sunday = { goal = 40, coins = 150, tickets = 25, name = "Stranglethorn Fishing Extravaganza" },
  share = 0.25,   -- while the goal is unmet, this share of hand-caught fish are Speckled Tastyfish
  rewards = { { wins = 1, item = "fish_hat" }, { wins = 5, bobber = true }, { wins = 15, title = "the Angler" } },
}

---------------------------------------------------------------- saved state
local function num(v, lo, hi)
  v = tonumber(v)
  if not v or v ~= v or v == math.huge or v == -math.huge then v = lo or 0 end
  if lo and v < lo then v = lo end
  if hi and v > hi then v = hi end
  return v
end
-- s.fish: spot, buddy (Pip's level), bp (Pip's next catch), ap (the cat's next auto catch), auto (false:
-- the player turned auto fishing off), bestInc (best income since learning Fishing), day (today's auto
-- tally), hand (today's hand tally), trophies, baits (MineUses.lua)
local function F(self)
  local s = TCF:ProfState()
  local f = s.fish
  if type(f) ~= "table" then f = { spot = 1, buddy = 0, bp = 0 }; s.fish = f end
  if not f.v191 then
    -- (1.9.1) an older save: spot, skill, bait and Pip's level are kept, auto fishing starts on
    f.v191 = true
    f.spot = floor(num(f.spot, 1, #TCF.FISHING_SPOTS))
    f.buddy = floor(num(f.buddy, 0, #TCF.BUDDY_LEVELS))
    f.bp = num(f.bp, 0)
    f.ap = num(f.ap, 0)
    if f.auto ~= false then f.auto = nil end
  end
  if type(f.buddy) ~= "number" then f.buddy = floor(num(f.buddy, 0, #TCF.BUDDY_LEVELS)) end
  return f, s
end
TCF.FishState = F

function TCF:FishLuck() return self.FoodBuff and self:FoodBuff("fishing") or 1 end

-- the server's day ("YYYYMMDD") and whether it is a Sunday
local function serverNow() return (GetServerTime and GetServerTime()) or time() end
local function today() return TCF.FaireServerDay and TCF.FaireServerDay() or date("%Y%m%d", serverNow()) end
function TCF.FishSunday() return tonumber(date("%w", serverNow())) == 0 end

-- today's tallies (they start over on another server day)
local function tally(t, fields)
  if type(t) ~= "table" then t = {} end
  local d = today()
  if t.d ~= d then
    t.d = d
    for _, k in ipairs(fields) do t[k] = 0 end
  end
  for _, k in ipairs(fields) do t[k] = num(t[k], 0) end
  return t
end
local AUTO_FIELDS, HAND_FIELDS = { "n", "gold", "pinchy", "bottles" }, { "n", "perfect" }
-- what your cat and Pip caught today: n, gold, pinchy, bottles
function TCF:FishAutoTally() local f = F(self); f.day = tally(f.day, AUTO_FIELDS); return f.day end
-- what you reeled in by hand today: n, perfect
function TCF:FishHandTally() local f = F(self); f.hand = tally(f.hand, HAND_FIELDS); return f.hand end

---------------------------------------------------------------- what things pay
-- Trade Gold a second the cat earns, before Renown (EarnGold adds it), never under the floor
function TCF:FishIncome()
  local g = tonumber(self:GatherIncome()) or 0
  if g ~= g then g = 0 end
  return max(TCF.FISH_INCOME_FLOOR, g)
end
-- what EarnGold multiplies Trade Gold by for this cat (Renown, the Monument, the Hall of Renown and, 1.9.1 merge, the
-- mine's town bonus, so the dock's prices and Pip's are what EarnGold really pays)
function TCF:FishGoldMult()
  local s = self:ProfState()
  local m = 1 + 0.02 * (tonumber(s.renown) or 0)
  if self.MonumentMult then m = m * self:MonumentMult() end
  if self.HallGoldMult then m = m * self:HallGoldMult() end
  if self.MineTownMult then m = m * self:MineTownMult() end
  return m
end
-- the cat's income as it really comes in (with Renown): what Pip's prices are counted in
function TCF:FishFullIncome() return self:FishIncome() * self:FishGoldMult() end
-- a catch's pay before Renown: by hand (mult: Perfect, streak, a big one) or auto (the auto share)
function TCF:FishPay(key, auto, mult)
  local secs = TCF.FISH_PAY[key] or 0
  return secs * self:FishIncome() * (auto and TCF.FISH_AUTO_SHARE or (mult or 1))
end
-- A fish's Bag price is set when it is caught: a small share of its reel-in pay at that moment's income. A pile
-- kept for later is worth what it was worth then, so keeping fish never beats selling them. s.matBank[key] =
-- { n, v }: how many of the pile have a price, and what they sell for in all (before Renown). The rest of a pile
-- (fish caught before 1.9.1, or from anything else) sells at the material's fixed value, as in 1.9.0. A dish
-- takes its fish's prices with it when it is cooked (Cooking.lua TCF:CookKnown), so the sous-chef never turns
-- fish into something worth less.
local function bank(s, key, create)
  local b = type(s.matBank) == "table" and s.matBank or nil
  if not b then
    if not create then return nil end
    b = {}; s.matBank = b
  end
  local e = b[key]
  if type(e) ~= "table" then
    if not create then return nil end
    e = { n = 0, v = 0 }; b[key] = e
  end
  e.n, e.v = floor(num(e.n, 0)), num(e.v, 0)
  -- some of the pile went somewhere else (cooking, Pip, a recipe, a treat): the rest keep their average price
  local have = max(0, floor(tonumber(s.mats and s.mats[key]) or 0))
  if e.n > have then
    e.v = e.n > 0 and e.v * have / e.n or 0
    e.n = have
  end
  if e.n <= 0 and not create then b[key] = nil; return nil end
  return e
end
-- n more of a pile now have a price (v in all, before Renown)
function TCF:MatBankAdd(key, v, n, s)
  s = s or self:ProfState()
  local e = bank(s, key, true)
  e.n, e.v = e.n + (n or 1), e.v + max(0, v or 0)
end
-- n of a pile are about to leave the Bag (call it before taking them off): the priced ones go first.
-- Returns the price they had in all, and how many had one.
function TCF:MatBankTake(key, n, s)
  s = s or self:ProfState()
  local e = bank(s, key)
  if not e or (n or 0) <= 0 then return 0, 0 end
  local t = min(floor(n), e.n)
  local v = e.v * t / e.n
  e.n, e.v = e.n - t, max(0, e.v - v)
  if e.n <= 0 then s.matBank[key] = nil end
  return v, t
end
-- what n of a material sell for, before Renown: the priced ones of the pile first (never under the fixed
-- value), the rest at the fixed value. Read only: TCF:MatSaleTake sells.
-- (1.9.2) Herbalism's goods (herbs, potions, dyes) sell at their own price, with no fixed floor: a herb's harvest
-- pay follows the cat's income now (Herbalism.lua TCF:HerbPay), so early herbs are worth far less than the fixed
-- value, and the floor would have made the Bag pay more than the harvest did.
function TCF:MatSaleValue(key, n, s)
  n = n or 1
  local m = TCF.MAT_BY_KEY[key]
  local fixed = (m and m.value) or 1
  s = s or (self.db and self:ProfState())
  local e = s and bank(s, key)
  if not e then return fixed * n end
  local t = min(n, e.n)
  local each = e.v / e.n
  if not (m and m.prof == "herbalism") then each = max(each, fixed) end
  return each * t + fixed * (n - t)
end
-- sells n of a pile (call it before taking them off s.mats): what they pay, before Renown (Bag.lua
-- TCF:SellMatStack and TCF:MatBagTrim, Professions.lua TCF:SellMat; the dock's sell buttons use SellMat)
function TCF:MatSaleTake(key, n, s)
  s = s or self:ProfState()
  local g = self:MatSaleValue(key, n, s)
  self:MatBankTake(key, n, s)
  return g
end
-- what one fish caught now will sell for in the Bag, before Renown
function TCF:FishSalePrice(key) return (TCF.FISH_PAY[key] or 0) * TCF.FISH_SALE_SHARE * self:FishIncome() end

-- Pip's prices are counted in this income: now, but never less than half the best since learning Fishing
function TCF:FishPriceIncome()
  local f = F(self)
  return max(self:FishFullIncome(), 0.5 * num(f.bestInc, 0))
end
-- Pip's next level: { level, name, every, secs, gold, fish, n } (nil at the top)
function TCF:BuddyNext()
  local f = F(self)
  local lv = TCF.BUDDY_LEVELS[f.buddy + 1]
  if not lv then return nil end
  return { level = f.buddy + 1, name = lv.name, every = lv.every, secs = lv.secs, gold = lv.secs * self:FishPriceIncome(), fish = lv.fish, n = lv.n }
end
-- "2 minutes", "1 hour", "8 hours" (Pip's prices)
function TCF.FishSecsWords(secs)
  secs = floor(secs or 0)
  if secs >= 3600 then local h = floor(secs / 3600 + 0.5); return h == 1 and "1 hour" or (h .. " hours") end
  local m = max(1, floor(secs / 60 + 0.5))
  return m == 1 and "1 minute" or (m .. " minutes")
end
-- "Pip, Fishing Legend"
function TCF:BuddyTitle(level)
  local f = F(self)
  local lv = TCF.BUDDY_LEVELS[level or f.buddy]
  return lv and (TCF.BUDDY_NAME .. ", " .. lv.name) or TCF.BUDDY_NAME
end

---------------------------------------------------------------- catching
-- a chest from fishing; with a bag (offline catch-up, or a cat you aren't playing) it is
-- collected quietly for one summary line
local function giveChest(self, key, source, bag)
  if bag then
    self.db.keys[key] = (self.db.keys[key] or 0) + 1
    bag[key] = (bag[key] or 0) + 1
    bag.chests = (bag.chests or 0) + 1
    self:MarkDirty()
  else self:AwardChest(key, source) end
end

local function pickFind(spotIndex)
  local list, total = {}, 0
  for _, a in ipairs(TCF.ANGLER_FINDS) do
    if spotIndex >= a.spot then list[#list + 1] = a; total = total + a.w end
  end
  local r = random() * total
  for _, a in ipairs(list) do
    r = r - a.w
    if r <= 0 then return a.key end
  end
  return list[#list].key
end

local function stat(self, k, n)
  local st = self.db and self.db.stats
  if st then st[k] = (tonumber(st[k]) or 0) + (n or 1) end
end

-- One catch at the current spot.
--   who: nil or false (you, by hand), "auto" (your cat by itself), "pip" or true (Pip)
--   bag: offline catch-up or a cat you aren't playing (collected quietly for one summary line)
--   opts (by hand): perfect, big, streak (the streak's bonus share, 0 to 0.30)
-- Returns name, kind ("fish", "junk", "treasure", "pinchy", "find", "contest"), key, gold
function TCF:CatchFish(who, bag, opts)
  if who == true then who = "pip" end
  local hand = not who
  opts = opts or {}
  local f, s = F(self)
  local spot = TCF.FISHING_SPOTS[f.spot] or TCF.FISHING_SPOTS[1]
  local odds = TCF.FISH_ODDS
  local key, kind
  local perfect = hand and opts.perfect and true or false
  if hand and opts.big then
    key, kind = spot.fish[#spot.fish], "fish"
  else
    local luck = hand and self:FishLuck() * (perfect and TCF.FISH_PERFECT_MULT or 1) or 1
    local pPinchy = hand and odds.pinchy * luck or odds.buddyPinchy
    local pTreasure = hand and odds.treasure * luck or odds.buddyTreasure
    local pFind = hand and odds.find * luck or 0
    local junk = hand and TCF.FISH_JUNK.hand or TCF.FISH_JUNK.auto
    local r = random()
    if r < pPinchy then key, kind = "pinchy", "pinchy"
    elseif r < pPinchy + pTreasure then kind = "treasure"
    elseif r < pPinchy + pTreasure + pFind then key, kind = pickFind(f.spot), "find"
    elseif r < pPinchy + pTreasure + pFind + junk then key, kind = "boot", "junk"
    else key, kind = spot.fish[random(#spot.fish)], "fish" end
  end
  -- Riggle's Fishing Contest: while today's goal is unmet, some fish you reel in are Speckled Tastyfish
  local contest
  if hand and kind == "fish" and not opts.big and self:FishContestOpen() and random() < TCF.FISH_CONTEST.share then
    key, kind, contest = "tastyfish", "contest", true
  end
  -- (1.9.0) bait from the mine (MineUses.lua): reeled in by hand, a cast with bait on may land the spot's best
  -- fish. A big one is the best fish already, and a contest Tastyfish stays one, so neither uses bait.
  if hand and not bag and not opts.big and not contest and self.FishBaitCast then key = self:FishBaitCast(f, spot, key, kind) end
  if key then
    s.mats[key] = (s.mats[key] or 0) + 1
    -- its Bag price is set now (TCF:MatSaleValue)
    if TCF.FISH_PAY[key] then self:MatBankAdd(key, self:FishSalePrice(key), 1, s) end
  end
  -- skill: a hand catch rolls once (Perfect twice), an auto catch a quarter as often
  local teach = spot.teach or spot.skill
  if hand then
    self:ProfSkillUp("fishing", teach)
    if perfect then self:ProfSkillUp("fishing", teach) end
  elseif random() < TCF.FISH_AUTO_SKILL then
    self:ProfSkillUp("fishing", teach)
  end
  -- pay: seconds of income
  local gold = 0
  if key and kind ~= "pinchy" then
    local mult
    if hand then mult = (opts.big and TCF.FISH_BIG_MULT or perfect and TCF.FISH_PERFECT_MULT or 1) * (1 + (opts.streak or 0)) end
    gold = self:EarnGold(self:FishPay(key, not hand, mult))
  end
  local t = (not hand) and self:FishAutoTally() or nil
  if bag then
    bag.fish = bag.fish or {}
    bag.n = (bag.n or 0) + 1
    if key then bag.fish[key] = (bag.fish[key] or 0) + 1 end
    bag[who or "hand"] = (bag[who or "hand"] or 0) + 1
  end
  if hand then
    local h = self:FishHandTally()
    h.n = h.n + 1
    if perfect then h.perfect = h.perfect + 1; stat(self, "fishPerfect") end
  else
    t.n = t.n + 1
    stat(self, "fishAuto")
  end
  local name
  if kind == "treasure" then
    -- (1.8.0) Prize Tickets instead of a Cat Treat Pouch (FairePouches.lua): one you reel in yourself pays
    -- 10 tickets (twice a day for the account, then the Jar); auto fishing's and Pip's go to the Ticket Jar
    if bag then
      local got, coins = self:FairePouch("buddy", nil, nil, true)
      bag.tickets = (bag.tickets or 0) + got
      bag.coins = (bag.coins or 0) + coins
      bag.bottles = (bag.bottles or 0) + 1
    else
      self:FairePouch(hand and "bottle" or "buddy", "Message in a Bottle")
    end
    if t then t.bottles = t.bottles + 1 end
    name = "Message in a Bottle"
  elseif kind == "pinchy" then
    -- Mr. Pinchy grants a wish
    local w, wish = random(3)
    -- the chest announces itself (or joins the offline summary), so it needs no wish line
    if w == 1 then giveChest(self, "strong", "Mr. Pinchy's wish", bag)
    elseif w == 2 then self:AddCoins(25); wish = "25 TapCoins"
    else
      -- gold based on what your gathering spots make, not on the gold you hold (that would snowball)
      local g = self:EarnGold(max(1e4, self:GatherIncome() * TCF.PINCHY_GOLD_SECONDS))
      gold = gold + g
      wish = TCF.GoldStr(g) .. " Trade Gold"
    end
    if bag then bag.pinchy = (bag.pinchy or 0) + 1 end
    if t then t.pinchy = t.pinchy + 1 end
    if wish and not bag and not self.tradeQuiet then
      local whose = hand and "You caught" or who == "pip" and (TCF.BUDDY_NAME .. " caught") or "Your cat caught"
      self:Print(whose .. " |cffa335eeMr. Pinchy|r. His wish gives you " .. wish .. ".", true)
    end
    name = "Mr. Pinchy"
  else
    name = TCF.MAT_BY_KEY[key].name
  end
  if t then t.gold = t.gold + gold end
  if bag then bag.gold = (bag.gold or 0) + gold end
  -- the first Old Ironjaw and Old Crafty are mounted on the dock post (the fish still goes in the Bag)
  if kind == "find" and (key == "ironjaw" or key == "crafty") then
    f.trophies = type(f.trophies) == "table" and f.trophies or {}
    if not f.trophies[key] then
      f.trophies[key] = true
      if not self.tradeQuiet then self:Print(string.format("You caught |cffa335ee%s|r. Your cat mounts it on the dock post.", name), true) end
    end
  end
  if contest then self:FishContestCatch() end
  self:MarkDirty()
  return name, kind, key, gold
end

function TCF:SetFishingSpot(i)
  local f = F(self)
  local spot = TCF.FISHING_SPOTS[i]
  if spot and self:ProfSkill("fishing") >= spot.skill then f.spot = i; return true end
end

-- hires Pip or makes him faster: Trade Gold (hours of income) and fish. Returns ok, why
function TCF:BuyBuddy()
  local f, s = F(self)
  local nx = self:BuddyNext()
  if not nx then return false, TCF.BUDDY_NAME .. " is as quick as he gets." end
  local have = floor(s.mats[nx.fish] or 0)
  if have < nx.n then
    return false, string.format("%s needs %s %s for that (you have %s).", TCF.BUDDY_NAME, TCF.Commas(nx.n), TCF.MAT_BY_KEY[nx.fish].name, TCF.Commas(have))
  end
  if not self:SpendGold(nx.gold) then return false, "Not enough Trade Gold yet." end
  s.mats[nx.fish] = have - nx.n
  f.buddy = nx.level
  self:Print(string.format("%s now catches a fish every %d seconds, also while you're away.", self:BuddyTitle(), nx.every), true)
  self:MarkDirty()
  return true
end

---------------------------------------------------------------- auto fishing
-- the player's choice (on unless turned off), and whether it is fishing right now (it rests while you
-- fish by hand: from your cast until 30 seconds after it, or until you leave the dock)
function TCF:FishAutoChosen() return F(self).auto ~= false end
function TCF:FishHandPaused() return (self.fishHandLeft or 0) > 0 end
function TCF:FishAutoOn() return self:FishAutoChosen() and not self:FishHandPaused() end
-- Switching it on while your line is in the water keeps it on until your next cast (TCF.fishAutoKeep).
function TCF:SetFishAuto(on)
  local f = F(self)
  if on then
    f.auto = nil; self.fishHandLeft = 0
    local run = self.fishRun
    self.fishAutoKeep = run and (run.state == "waiting" or run.state == "bite") or nil
  else f.auto = false; self.fishAutoKeep = nil end
  self:MarkDirty()
end
-- the dock closed: auto fishing goes back on, and a cast still in the water is pulled in
function TCF:FishLeaveDock()
  self.fishHandLeft, self.fishAutoKeep = 0, nil
  local run = self.fishRun
  if run and (run.state == "waiting" or run.state == "bite") then run.state, run.result, run.kind = nil, nil, nil end
end

---------------------------------------------------------------- the bobber mini-game (not saved)
-- states: idle -> waiting (bobber floats) -> bite (splash: click now) -> result
-- run.big: a big one is on the line (click Reel in 3 times during its splash)
-- The mini-game keeps real time (GetTime), not the 4-a-second ticker's steps: the splash, the Perfect window
-- and the wait for a bite are as long as they say at any frame rate. Where the clock doesn't move (the
-- tests step TCF:FishUpdate by hand), the ticker's steps count instead.
local function clock() return GetTime and GetTime() or 0 end
local function since(stamp, stepped)
  local real = stamp and (clock() - stamp) or 0
  return real > 0 and max(real, stepped or 0) or (stepped or 0)
end
-- how long the bobber has been splashing
function TCF:FishBiteAge(run)
  run = run or self.fishRun
  return run and since(run.biteStamp, run.biteT) or 0
end
function TCF:FishStreak() return self.fishStreak or 0 end
function TCF:FishStreakBonus() return min(TCF.FISH_STREAK_MAX, TCF.FISH_STREAK_STEP * self:FishStreak()) end
local function endStreak(self) self.fishStreak = 0 end

function TCF:FishCast()
  local run = self.fishRun or {}
  self.fishRun = run
  if run.state == "waiting" or run.state == "bite" then return end
  local b = TCF.FISH_BITE
  run.state, run.t, run.biteAt = "waiting", 0, b[1] + random() * (b[2] - b[1])
  run.result, run.kind, run.gold, run.key, run.perfect, run.clicks, run.biteT = nil, nil, nil, nil, nil, 0, nil
  run.castStamp, run.biteStamp = clock(), nil
  run.id = (run.id or 0) + 1   -- (the dock shows each cast's catch once)
  run.big = self.fishNextBig or random() < TCF.FISH_BIG_CHANCE
  self.fishNextBig = nil
  self.fishIdle = 0
  self.fishHandLeft, self.fishAutoKeep = TCF.FISH_HAND_PAUSE, nil
end

local function landed(self, run, opts)
  local bonus = self:FishStreakBonus()
  opts.streak = bonus
  local name, kind, key, gold = self:CatchFish(false, nil, opts)
  run.state, run.result, run.kind, run.key, run.gold = "result", name, kind, key, gold
  run.perfect, run.big, run.bonus = opts.perfect, opts.big, bonus
  self.fishStreak = self:FishStreak() + 1
  local st = self.db.stats
  st.fishCaught = (st.fishCaught or 0) + 1
  st.fishBestStreak = max(tonumber(st.fishBestStreak) or 0, self.fishStreak)
  self.fishIdle = 0
  self:MarkDirty()
end

local function gotAway(self, run)
  if run.big then
    -- a big one that gets away doesn't end the streak
    run.state, run.result, run.kind = "result", "The big one got away.", "escape"
  else
    run.state, run.result, run.kind = "result", "It got away...", "miss"
    endStreak(self)
  end
end

function TCF:FishReel()
  local run = self.fishRun
  if not run then return end
  if run.state == "bite" then
    local age = self:FishBiteAge(run)
    -- (the ticker may not have closed the splash yet: real time decides)
    if age > (run.big and TCF.FISH_BIG_WINDOW or TCF.FISH_SPLASH) then gotAway(self, run); return end
    if run.big then
      run.clicks = (run.clicks or 0) + 1
      if run.clicks >= TCF.FISH_BIG_CLICKS then landed(self, run, { big = true }) end
      return
    end
    landed(self, run, { perfect = age <= TCF.FISH_PERFECT })
  elseif run.state == "waiting" then
    run.state, run.result, run.kind = "result", "Too soon. You scared the fish away.", "miss"
    endStreak(self)
  end
end

function TCF:FishUpdate(dt)
  local run = self.fishRun
  local active = run and (run.state == "waiting" or run.state == "bite")
  if not active then
    -- resting: the streak ends and auto fishing comes back 30 seconds after the last cast
    self.fishIdle = (self.fishIdle or 0) + dt
    if self.fishIdle >= TCF.FISH_STREAK_IDLE then endStreak(self) end
    if (self.fishHandLeft or 0) > 0 then self.fishHandLeft = max(0, TCF.FISH_HAND_PAUSE - self.fishIdle) end
    return
  end
  -- (switched back on during this cast: auto fishing keeps going)
  if not self.fishAutoKeep then self.fishHandLeft = TCF.FISH_HAND_PAUSE end
  if run.state == "waiting" then
    run.t = run.t + dt
    local real = run.castStamp and (clock() - run.castStamp) or 0
    if real > 0 then run.t = real end
    if run.t >= run.biteAt then
      run.state, run.biteT, run.biteStamp = "bite", 0, clock()
      self:PlaySound("click")
    end
  elseif run.state == "bite" then
    run.biteT = (run.biteT or 0) + dt
    if self:FishBiteAge(run) > (run.big and TCF.FISH_BIG_WINDOW or TCF.FISH_SPLASH) then gotAway(self, run) end
  end
end

---------------------------------------------------------------- Riggle's Fishing Contest (the account's)
local function contestDB(self)
  local db = self.db
  local c = type(db.fishContest) == "table" and db.fishContest or {}
  db.fishContest = c
  c.wins = floor(num(c.wins, 0))
  -- a later server day starts a new contest (moving a clock back and forth never does: Faire.lua)
  local d
  if TCF.FaireNewDay then d = TCF.FaireNewDay(c.d) elseif c.d ~= today() then d = today() end
  if d then
    local sunday = TCF.FishSunday()
    local def = sunday and TCF.FISH_CONTEST.sunday or TCF.FISH_CONTEST
    c.d, c.n, c.won, c.sunday, c.goal = d, 0, nil, sunday or nil, def.goal
  end
  c.n = floor(num(c.n, 0))
  c.goal = floor(num(c.goal, TCF.FISH_CONTEST.goal, 1000))
  return c
end
-- today's contest: { name, goal, n, won, coins, tickets, wins, sunday }
function TCF:FishContest()
  local c = contestDB(self)
  local def = c.sunday and TCF.FISH_CONTEST.sunday or TCF.FISH_CONTEST
  return { name = def.name, goal = c.goal, n = min(c.n, c.goal), won = c.won and true or false, coins = def.coins,
    tickets = def.tickets, wins = c.wins, sunday = c.sunday and true or false }
end
function TCF:FishContestOpen()
  if not self.db then return false end
  local c = contestDB(self)
  return not c.won and c.n < c.goal
end
-- a Speckled Tastyfish was reeled in: count it, and pay the prize at the goal
function TCF:FishContestCatch()
  local c = contestDB(self)
  if c.won then return end
  c.n = c.n + 1
  if c.n >= c.goal then self:FishContestWin() end
end
function TCF:FishContestWin()
  local c = contestDB(self)
  if c.won then return false end
  local def = c.sunday and TCF.FISH_CONTEST.sunday or TCF.FISH_CONTEST
  c.won, c.n = true, max(c.n, c.goal)
  c.wins = c.wins + 1
  stat(self, "contestWins")
  self:AddCoins(def.coins, true)
  if self.AddTickets then self:AddTickets(def.tickets, "contest") end
  self:Print(string.format("You won |cffffd100%s|r: %d TapCoins and %d Prize Tickets. Come back tomorrow for the next one.", def.name, def.coins, def.tickets), true)
  for _, r in ipairs(TCF.FISH_CONTEST.rewards) do
    if c.wins == r.wins then
      if r.item and TCF.ITEMS[r.item] then self:GrantItem(TCF.ITEMS[r.item], def.name) end
      if r.bobber then
        c.bobber = true
        self:Print("Riggle gives you a |cffffd100Tastyfish Bobber|r: your bobber on the dock is a little fish now.", true)
      end
      if r.title and self.EarnTitle then self:EarnTitle(r.title) end
    end
  end
  self:PlaySound("ach")
  self:MarkDirty()
  if self.RefreshAll then self:RefreshAll() end
  return true
end
function TCF:FishTastyBobber() return self.db and type(self.db.fishContest) == "table" and self.db.fishContest.bobber and true or false end

---------------------------------------------------------------- the cosmetics (1.9.1)
local function addItem(it)
  if TCF.ITEMS[it.id] then return TCF.ITEMS[it.id] end
  it.price = TCF.RARITY[it.rarity].price
  TCF.ITEMS[it.id] = it
  TCF.ITEM_LIST[#TCF.ITEM_LIST + 1] = it
  return it
end
addItem({ id = "fish_hat", slot = "head", art = "head_featcap", name = "Weather-Beaten Fishing Hat", rarity = 3,
  c1 = { 0.56, 0.47, 0.33 }, c2 = { 0.86, 0.80, 0.62 }, icon = "INV_Helmet_31", source = "fishing" })
addItem({ id = "craft_fc5000", slot = "main", art = "wpn_fishpole", name = "Nat Pagle's Extreme Angler FC-5000", rarity = 5,
  c1 = { 0.95, 0.30, 0.22 }, c2 = { 1.00, 0.86, 0.32 }, icon = "INV_Fishingpole_01", source = "craft" })
-- added after Professions.lua's 1.6 cosmetic multiplier ran: these amounts are the real ones
table.insert(TCF.RECIPES.fishing, { item = "craft_fc5000", mats = { ironjaw = 2, crafty = 2, eel = 400 }, skill = 300, prof = "fishing", cosmetic = true })
-- the Compendium's lines for the contest's hat (Compendium.lua TCF:HowToGet, source "fishing")
function TCF:FishHowToGet(it)
  return { "Riggle's Fishing Contest: win it once (Professions, Fishing)", "A look only: it never changes your cat's power" }
end

---------------------------------------------------------------- advancing (online and offline)
local function summary(self, bag)
  if not bag or (bag.n or 0) <= 0 then return end
  local fish = {}
  for k, n in pairs(bag.fish or {}) do fish[#fish + 1] = { k, n } end
  table.sort(fish, function(a, b) if a[2] ~= b[2] then return a[2] > b[2] end return a[1] < b[1] end)
  local list = {}
  for i = 1, min(3, #fish) do list[i] = TCF.MAT_BY_KEY[fish[i][1]].name .. " x" .. TCF.Commas(fish[i][2]) end
  local who = ((bag.auto or 0) > 0 and (bag.pip or 0) > 0) and ("your cat and " .. TCF.BUDDY_NAME)
    or (bag.pip or 0) > 0 and TCF.BUDDY_NAME or "your cat"
  local found = {}
  if (bag.pinchy or 0) > 0 then found[#found + 1] = "Mr. Pinchy x" .. TCF.Commas(bag.pinchy) end
  if (bag.bottles or 0) > 0 then
    found[#found + 1] = bag.bottles == 1 and "a Message in a Bottle" or (TCF.Commas(bag.bottles) .. " Messages in a Bottle")
  end
  for _, ch in ipairs(TCF.CHESTS or {}) do
    if bag[ch.key] then
      -- each chest in its own quality colour, as in the "you earned" line (TCF:AwardChest)
      local col = TCF.RARITY[TCF.ChestQuality(ch)]
      local hex = ch.color or (col and col.hex) or "ff1eff00"
      found[#found + 1] = "|c" .. hex .. ch.name .. "|r x" .. bag[ch.key]
    end
  end
  -- (1.9.1) on the welcome back card (WelcomeBack.lua); each part keyed so no other row counts it again
  if self.AwayAdd then
    for k, n in pairs(bag.fish or {}) do self:AwayTake(k, n) end   -- the fish are in the cat's mats
    local parts = { { n = bag.n, one = "fish", many = "fish" } }
    if (bag.gold or 0) > 0 then parts[#parts + 1] = { n = bag.gold, one = "Trade Gold", gold = true, key = "gold" } end
    if (bag.pinchy or 0) > 0 then parts[#parts + 1] = { n = bag.pinchy, one = "visit from Mr. Pinchy", many = "visits from Mr. Pinchy" } end
    if (bag.bottles or 0) > 0 then parts[#parts + 1] = { n = bag.bottles, one = "Message in a Bottle", many = "Messages in a Bottle" } end
    for _, ch in ipairs(TCF.CHESTS or {}) do
      if bag[ch.key] then
        local col = TCF.RARITY[TCF.ChestQuality(ch)]
        parts[#parts + 1] = { n = bag[ch.key], one = ch.name, many = ch.plural or ch.name, color = ch.color or (col and col.hex), key = "chest:" .. ch.key }
      end
    end
    if (bag.tickets or 0) > 0 then parts[#parts + 1] = { n = bag.tickets, one = "Prize Ticket for your Ticket Jar", many = "Prize Tickets for your Ticket Jar", key = "tickets" } end
    if (bag.coins or 0) > 0 then parts[#parts + 1] = { n = bag.coins, one = "TapCoin from your full Ticket Jar", many = "TapCoins from your full Ticket Jar", key = "jarcoins" } end
    local chests = (bag.chests or 0) > 0
    if self:AwayAdd("autofish", { title = "Fishing", icon = "Trade_Fishing", open = chests and "bag" or "professions",
        button = chests and "Bag" or nil, lead = who:gsub("^%l", string.upper) .. " caught " }, parts) then return end
  end
  local text = string.format("While you were away %s caught %s fish%s for %s Trade Gold", who, TCF.Commas(bag.n),
    #list > 0 and (" (" .. table.concat(list, ", ") .. ")") or "", TCF.FormatBig(bag.gold or 0))
  if #found > 0 then
    text = text .. ", and found " .. (#found == 1 and found[1] or (table.concat(found, ", ", 1, #found - 1) .. " and " .. found[#found]))
  end
  text = text .. "."
  if (bag.tickets or 0) > 0 then
    text = text .. " " .. (TCF.FaireTicketsWord and TCF.FaireTicketsWord(bag.tickets) or (bag.tickets .. " Prize Tickets")) .. " went to your Ticket Jar."
  end
  if (bag.coins or 0) > 0 then text = text .. string.format(" Your Ticket Jar was full, so %s TapCoins instead.", TCF.Commas(bag.coins)) end
  if (bag.chests or 0) > 0 then text = text .. " Open the chests from your Treasure Bag." end
  self:Print(text, true)
end

local function advance(self, dt, offline)
  local f = F(self)
  -- (Pip's prices never fall below half the best income since learning Fishing)
  local inc = self:FishFullIncome()
  if inc > num(f.bestInc, 0) then f.bestInc = inc end
  -- a cat you aren't playing (TCF.tradeQuiet) fishes quietly: chests go to the bag, no lines
  local bag = (offline or self.tradeQuiet) and {} or nil
  -- your cat, once a minute while auto fishing is on (it rests while you fish by hand)
  if f.auto ~= false and (bag or not self:FishHandPaused()) then
    f.ap = num(f.ap, 0) + dt
    local guard = 0
    while f.ap >= TCF.FISH_AUTO_EVERY and guard < 5000 do
      guard = guard + 1
      f.ap = f.ap - TCF.FISH_AUTO_EVERY
      self:CatchFish("auto", bag)
    end
  end
  -- Pip, on his own line, whatever you do
  if f.buddy > 0 then
    local every = TCF.BUDDY_LEVELS[f.buddy].every
    f.bp = num(f.bp, 0) + dt
    local guard = 0
    while f.bp >= every and guard < 5000 do
      guard = guard + 1
      f.bp = f.bp - every
      self:CatchFish("pip", bag)
    end
  end
  -- offline catch-up: one line for everything your cat and Pip caught
  if bag and not self.tradeQuiet then summary(self, bag) end
  if not offline then self:FishUpdate(dt) end
end
TCF.FishAdvance = advance

-- Selling the business keeps Pip (his levels were bought with hours of income and with fish); only his
-- next catch starts over
table.insert(TCF.PROF_MODULES, { key = "fishing", advance = advance,
  reset = function(self, s) if type(s.fish) == "table" then s.fish.bp = 0 end end })

---------------------------------------------------------------- test boosts and the daily reset
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  R("Fishing", "fishhour", "Fishing: an hour of auto fishing and Pip", function(self)
    if not self:ProfUnlocked("fishing") then return false end
    advance(self, 3600, true)
  end, { all = true })
  R("Fishing", "fishpip", "Fishing: Pip to the next level", function(self)
    local f = F(self)
    if f.buddy >= #TCF.BUDDY_LEVELS then return false end
    f.buddy = f.buddy + 1
  end)
  R("Fishing", "fishskill", "Fishing: skill 300", function(self)
    self:ProfState().skill.fishing = 300
  end, { all = true })
  R("Fishing", "fishcontest", "Fishing: today's contest won", function(self)
    return self:FishContestWin()
  end)
  R("Fishing", "fishbig", "Fishing: the next cast is a big one", function(self)
    self.fishNextBig = true
  end)
  R("Fishing", "fishreset", "Fishing: no Pip, auto fishing on, tallies cleared", function(self)
    local f = F(self)
    f.buddy, f.bp, f.ap, f.auto, f.day, f.hand, f.trophies, f.bestInc = 0, 0, 0, nil, nil, nil, nil, nil
    self.fishHandLeft, self.fishStreak, self.fishAutoKeep = 0, 0, nil
  end)
end
if TCF.RegisterTestDayReset then
  TCF.RegisterTestDayReset("fishing", function(self)
    if type(self.db.fishContest) == "table" then self.db.fishContest.d = "" end
    local f = F(self)
    if type(f.day) == "table" then f.day.d = "" end
    if type(f.hand) == "table" then f.hand.d = "" end
  end)
end
