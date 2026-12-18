-- TapCatForever: Prize Tickets instead of the Cat Treat Pouch (1.8.0). The pouch no longer drops or sells.
-- Every source that gave one pays Prize Tickets (FaireData.lua F.SOURCES): one-time and hand sources in
-- full, idle and per-cat sources into the account's Ticket Jar (30 a day, then 20 TapCoins each instead).
-- Every 5th Adventure clock drop for a cat is an Adventurer's Strongbox. TCF:AwardChest("pouch") from
-- anything else goes to the Jar too (Core.lua), so no new pouch ever reaches a bag.
--
-- Old pouches already in the cats' bags are never touched without asking. On the first login with the
-- Faire every account gets 100 welcome tickets, and Silas Darkmoon offers to trade the old pouches
-- (3 tickets each, up to 900 tickets for the account, ever), to bundle 4 of one level into an
-- Adventurer's Strongbox, or to let the player keep them and open them as before (UI_FairePouches.lua).
--
--   TCF:FairePouch(kind, source, force, quiet)          pays a source that used to give a pouch
--   TCF:AwardChestOrTickets(key, source, kind, ...)     a chest, or tickets when key is "pouch"
--   TCF:FaireClockDrop(m)                               Adventure's chest clock in zones and dungeons
--   TCF:FaireTradePouches() / TCF:FaireBundlePouches()  Silas's offer for old pouches
local ADDON, TCF = ...

local floor, min, max = math.floor, math.min, math.max
local HUGE = math.huge
local F = TCF.FAIRE

local function int(v, lo, hi)
  v = tonumber(v)
  if not v or v ~= v or v == HUGE or v == -HUGE then v = lo or 0 end
  v = floor(v)
  if lo and v < lo then v = lo end
  if hi and v > hi then v = hi end
  return v
end
local function plural(n, one, many) return n == 1 and one or many end

local TICKET_HEX = "ffe0a8ff"
TCF.FAIRE_TICKET_HEX = TICKET_HEX

-- "3 Prize Tickets" in the tickets' colour
local function ticketsWord(n)
  return string.format("|c%s%s %s|r", TICKET_HEX, TCF.Commas(n), plural(n, "Prize Ticket", "Prize Tickets"))
end
TCF.FaireTicketsWord = ticketsWord

---------------------------------------------------------------- saved state (repaired with db.faire)
-- Called by Faire.lua's repair once per load: old saves have none of this; a broken one is cleaned.
function TCF.FaireRepairPouches(self, f)
  f.pouchMigrated = f.pouchMigrated and true or nil
  f.pouchAsked = f.pouchAsked and true or nil
  f.oldPouches = int(f.oldPouches, 0)
  f.traded = int(f.traded, 0)
  f.bundled = int(f.bundled, 0)
  -- the allowance never refills; a save that lost it (or never migrated) holds the full amount
  f.tradeLeft = int(f.tradeLeft == nil and F.TRADE_ALLOWANCE or f.tradeLeft, 0, F.TRADE_ALLOWANCE)
  local b = type(f.bottles) == "table" and f.bottles or {}
  b.day = type(b.day) == "string" and b.day or ""
  b.n = int(b.n, 0, 1000)
  f.bottles = b
end

---------------------------------------------------------------- what a source pays
function TCF.FaireSource(kind) return F.SOURCES[kind] or F.SOURCES.other end

-- What a source pays, in words for tooltips: "10 Prize Tickets", "3 Prize Tickets for your Ticket Jar"
function TCF.FaireSourceText(kind)
  local s = TCF.FaireSource(kind)
  local n = s.n
  if s.jar then return string.format("%d %s for your Ticket Jar", n, plural(n, "Prize Ticket", "Prize Tickets")) end
  return string.format("%d %s", n, plural(n, "Prize Ticket", "Prize Tickets"))
end

-- A reward key in words with its article: "an Adventurer's Strongbox", or for a pouch source what it pays
-- now ("3 Prize Tickets for your Ticket Jar"). kind: the pouch source (F.SOURCES).
function TCF.ChestRewardText(key, kind)
  if key == "pouch" then return TCF.FaireSourceText(kind) end
  local ch = TCF.CHEST_BY_KEY[key]
  return ch and TCF.WithArticle(ch.name) or "a chest"
end

-- one tooltip line on how the Ticket Jar works, with today's count
function TCF:FaireJarTip(tt)
  local n, cap = self:FaireJar()
  tt:AddLine(string.format("Ticket Jar: %d of %d today. Idle rewards (fighting, expeditions, auto fishing, presents) share it for your whole account. Once it is full they pay %d TapCoins each instead, and it empties at the daily reset. Messages in a Bottle you reel in past the 2 a day go in too, but pay nothing once it is full.",
    n, cap, F.JAR_OVERFLOW_COINS), 0.88, 0.66, 1, true)
end

-- "+3 Prize Tickets for your Ticket Jar (18 of 30 today)" for what AddTickets gave
function TCF:FaireTicketsText(got, coins, jar)
  local n, cap = self:FaireJar()
  if not jar then return "+" .. ticketsWord(got) end
  if got > 0 and coins > 0 then
    return string.format("+%s for your Ticket Jar (now full for today) and %d TapCoins", ticketsWord(got), coins)
  elseif coins > 0 then
    return string.format("your Ticket Jar is full for today (%d of %d), so %d TapCoins instead", n, cap, coins)
  elseif got <= 0 then
    return string.format("your Ticket Jar is full for today (%d of %d)", n, cap)
  end
  return string.format("+%s for your Ticket Jar (%d of %d today)", ticketsWord(got), n, cap)
end

-- the same in a few words for a log or a list: "3 Prize Tickets for your Ticket Jar", "5 Prize Tickets"
local function shortText(got, coins, jar)
  if jar and got <= 0 and coins <= 0 then return "nothing (your Ticket Jar is full for today)" end
  local t = got > 0 and ticketsWord(got) .. (jar and " for your Ticket Jar" or "") or nil
  if coins > 0 then
    local c = string.format("%d TapCoins (your Ticket Jar is full for today)", coins)
    t = t and (t .. " and " .. c) or c
  end
  return t or ticketsWord(0)
end

-- Pays a source that used to give a Cat Treat Pouch (kind: a key of F.SOURCES). Hand-reeled bottles pay in
-- full twice a day for the account, then go to the Jar. Prints one line unless quiet (force: even with chat
-- messages off). Returns tickets, TapCoins, the words for them, the same in a few words.
function TCF:FairePouch(kind, source, force, quiet)
  local s = TCF.FaireSource(kind)
  local n, jar, key = s.n, s.jar, F.SOURCES[kind] and kind or "other"
  local noCoins
  if s.daily then
    local f = self:FaireState()
    local b = f.bottles
    local d = TCF.FaireNewDay(b.day)   -- the server's day, and only a later one
    if d then b.day, b.n = d, 0 end
    if b.n < s.daily then
      b.n = b.n + 1
    else
      key = s.after
      local a = TCF.FaireSource(key)
      n, jar, noCoins = a.n, a.jar, s.afterNoCoins
    end
  end
  local got, coins = self:AddTickets(n, key, jar, noCoins)
  local text = self:FaireTicketsText(got, coins, jar)
  if not quiet then
    local kind = self.noticeKind
    self.noticeKind = "tickets"   -- (the welcome back card's Ticket Jar row counts them: WelcomeBack.lua)
    self:Print(string.format("%s: %s.", source or "Reward", text), force)
    self.noticeKind = kind
    self:PlaySound("loot")
    if self.RefreshAll then self:RefreshAll() end
  end
  return got, coins, text, shortText(got, coins, jar)
end

-- a chest from a source, or Prize Tickets when it was a Cat Treat Pouch; returns words for a log line
function TCF:AwardChestOrTickets(key, source, kind, force, class, level)
  if key == "pouch" then
    local _, _, _, short = self:FairePouch(kind, source, force)
    return short
  end
  self:AwardChest(key, source, force, class, level)
  local ch = TCF.CHEST_BY_KEY[key]
  return ch and TCF.WithArticle(ch.name) or ""
end

---------------------------------------------------------------- Adventure's chest clock
-- A drop on the fighting-time clock in a zone or dungeon (Adventure.lua; raids keep the Raider's Hoard).
-- 3 Prize Tickets for the Ticket Jar, with a slim line under the window; every 5th drop for this cat is
-- an Adventurer's Strongbox at its level instead (never capped). Returns words for the Adventure log.
function TCF:FaireClockDrop(m)
  local adv = self:CD().adv
  local n = int(adv.clockDrops, 0) + 1
  adv.clockDrops = n
  local name = m and m.name or "Adventure"
  if n % F.CLOCK_STRONGBOX_EVERY == 0 then
    self:AwardChest("strong", name)
    return TCF.WithArticle(TCF.CHEST_BY_KEY.strong.name)
  end
  local got, coins, _, short = self:FairePouch("clock", name)
  if self.ShowLootToast then
    local sub = coins > 0 and (got > 0 and string.format("+%d TapCoins, Jar full", coins) or string.format("Jar full: +%d TapCoins", coins))
      or string.format("Jar %d/%d", self:FaireJar())
    local label = got > 0 and string.format("%d %s from %s", got, plural(got, "Prize Ticket", "Prize Tickets"), name)
      or string.format("TapCoins from %s", name)
    pcall(self.ShowLootToast, self, { info = true, name = label, icon = F.TICKET_ICON, rarity = 2, sub = sub,
      tip = { "Prize Tickets", "Adventure boss kills on the fighting clock fill your Ticket Jar: 3 tickets each, up to 30 a day for your account. Once the Jar is full they pay " .. F.JAR_OVERFLOW_COINS .. " TapCoins instead. Every 5th drop for a cat is an Adventurer's Strongbox.", "10 tickets buy a draw from Sayge's Darkmoon Deck." } })
  end
  return short
end

-- drops until this cat's next Strongbox on the clock (1 to 5)
function TCF:FaireClockNext(class)
  local cd = self:CD(class)
  local n = int(cd and cd.adv and cd.adv.clockDrops, 0)
  return F.CLOCK_STRONGBOX_EVERY - n % F.CLOCK_STRONGBOX_EVERY
end

---------------------------------------------------------------- old pouches
local function pouchTable(self, class)
  local cd = self.db.classData[class]
  local c = cd and type(cd.chests) == "table" and cd.chests
  local t = c and c.pouch
  return type(t) == "table" and t or nil
end

-- Every old pouch stamp on the account, lowest level first (then class order). A stamp whose count
-- isn't a whole positive number is junk from a broken save and is cleaned out here.
function TCF:FaireOldPouchList()
  local out = {}
  for i, cl in ipairs(TCF.CLASSES) do
    local t = pouchTable(self, cl.key)
    if t then
      local junk = {}
      for k, v in pairs(t) do
        local n, lv = tonumber(v), tonumber(k)
        if not n or n ~= n or n == HUGE or n < 1 or not lv or lv ~= lv then junk[#junk + 1] = k
        else
          out[#out + 1] = { class = cl.key, key = k, level = TCF.ClampChestLevel(lv), n = floor(n), order = i }
        end
      end
      for _, k in ipairs(junk) do t[k] = nil end
    end
  end
  table.sort(out, function(a, b)
    if a.level ~= b.level then return a.level < b.level end
    return a.order < b.order
  end)
  return out
end

-- old pouches on the account: total, how many Trade would take now, Strongboxes Bundle would make,
-- how many cats hold some
function TCF:FaireOldPouches()
  local f = self:FaireState()
  local total, boxes, cats, seen = 0, 0, 0, {}
  for _, e in ipairs(self:FaireOldPouchList()) do
    total = total + e.n
    boxes = boxes + floor(e.n / F.BUNDLE_SIZE)
    if not seen[e.class] then seen[e.class] = true; cats = cats + 1 end
  end
  local can = min(total, floor(f.tradeLeft / F.TRADE_TICKETS))
  return total, can, boxes, cats
end

-- Trade: Silas takes old pouches from every cat at once, lowest level stamps first, for 3 tickets each
-- until the account's allowance (900 tickets, ever) is used. Returns pouches taken, tickets given.
function TCF:FaireTradePouches()
  local f = self:FaireState()
  local can = floor(f.tradeLeft / F.TRADE_TICKETS)
  if can <= 0 then return 0, 0 end
  local taken = 0
  for _, e in ipairs(self:FaireOldPouchList()) do
    if taken >= can then break end
    local take = min(e.n, can - taken)
    local t = pouchTable(self, e.class)
    local left = e.n - take
    t[e.key] = left > 0 and left or nil
    taken = taken + take
  end
  if taken <= 0 then return 0, 0 end
  local tickets = taken * F.TRADE_TICKETS
  f.tradeLeft = f.tradeLeft - tickets
  f.traded = f.traded + taken
  self:AddTickets(tickets, "trade")
  f.pouchAsked = true
  local total = self:FaireOldPouches()
  self:Print(string.format("Silas Darkmoon traded %s old %s for %s.%s", TCF.Commas(taken), plural(taken, "pouch", "pouches"),
    ticketsWord(tickets), total > 0 and string.format(" %s %s stay in your cats' bags.", TCF.Commas(total), plural(total, "pouch", "pouches")) or ""), true)
  self:PlaySound("loot")
  self:MarkDirty()
  if self.RefreshAll then self:RefreshAll() end
  return taken, tickets
end

-- Bundle: every 4 old pouches of the same level stamp in each cat's bag become 1 Adventurer's Strongbox
-- of that stamp, for every cat at once. Leftovers under 4 stay. Returns pouches used, Strongboxes made.
function TCF:FaireBundlePouches()
  local f = self:FaireState()
  local used, boxes = 0, 0
  for _, e in ipairs(self:FaireOldPouchList()) do
    local b = floor(e.n / F.BUNDLE_SIZE)
    if b > 0 then
      local t = pouchTable(self, e.class)
      local left = e.n - b * F.BUNDLE_SIZE
      t[e.key] = left > 0 and left or nil
      self:AddChests(F.BUNDLE_CHEST, b, e.class, e.level)
      used, boxes = used + b * F.BUNDLE_SIZE, boxes + b
    end
  end
  if boxes <= 0 then return 0, 0 end
  f.bundled = f.bundled + used
  f.pouchAsked = true
  local ch = TCF.CHEST_BY_KEY[F.BUNDLE_CHEST]
  self:Print(string.format("Silas Darkmoon bundled %s old pouches into %s %s. They wait in your cats' Treasure Bags.",
    TCF.Commas(used), TCF.Commas(boxes), boxes == 1 and ch.name or (ch.plural or ch.name)), true)
  self:PlaySound("loot")
  self:MarkDirty()
  if self.RefreshAll then self:RefreshAll() end
  return used, boxes
end

-- Keep them: nothing changes; Silas doesn't ask again at login
function TCF:FaireKeepPouches()
  self:FaireState().pouchAsked = true
  self:MarkDirty()
end

---------------------------------------------------------------- the first login with the Faire
-- Once per account (db.faire.pouchMigrated): counts every old pouch in every cat's bag (nothing is
-- removed), opens the trade allowance and gives 100 welcome tickets. Returns true the first time.
function TCF:FairePouchMigrate()
  local f = self:FaireState()
  if f.pouchMigrated then return false end
  -- (InitDB already moved chests saved by 1.5.3 and older into the cats' bags; again is harmless)
  if self.InitChests then pcall(self.InitChests, self) end
  f.oldPouches = (self:FaireOldPouches())
  f.tradeLeft = F.TRADE_ALLOWANCE
  f.pouchMigrated = true
  self:AddTickets(F.WELCOME_TICKETS, "welcome")
  return true
end

local ev = CreateFrame and CreateFrame("Frame")
if ev then
  ev:RegisterEvent("PLAYER_LOGIN")
  ev:SetScript("OnEvent", function()
    local self = TCF
    if not self.db then return end
    local ok, first = pcall(self.FairePouchMigrate, self)
    if not ok then
      if geterrorhandler then geterrorhandler()(first) end
      return
    end
    if first then
      self:Print(string.format("The Darkmoon Faire is in town. Silas Darkmoon gives you %s to welcome you: %d draws from Sayge's Darkmoon Deck. Cat Treat Pouches no longer drop. Quests, fighting, expeditions and fishing pay Prize Tickets instead.",
        ticketsWord(F.WELCOME_TICKETS), F.WELCOME_TICKETS / F.TICKETS_PER_DRAW), true)
    end
    local f = self:FaireState()
    if not f.pouchAsked and (self:FaireOldPouches()) > 0 and self.ShowPouchTrade then
      f.pouchAsked = true   -- one time; the Treasure Bag and the Shop open it again
      pcall(self.ShowPouchTrade, self)
    end
  end)
end

---------------------------------------------------------------- test boosts and the daily reset
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  R("Faire", "fairepouches", "Old pouches: 1,240 across cats", function(self)
    local list = {}
    for _, cl in ipairs(TCF.CLASSES) do if self.db.classData[cl.key] then list[#list + 1] = cl.key end end
    local left, i = 1240, 0
    while left > 0 and #list > 0 do
      i = i + 1
      local class = list[(i - 1) % #list + 1]
      local n = min(left, 37 + (i * 53) % 60)
      self:AddChests("pouch", n, class, 5 + (i * 7) % 56)
      left = left - n
    end
    local f = self:FaireState()
    f.pouchMigrated, f.tradeLeft, f.pouchAsked = true, F.TRADE_ALLOWANCE, nil
    if self.ShowPouchTrade then self:ShowPouchTrade() end
  end)
  R("Faire", "fairejar27", "Ticket Jar to 27 of 30", function(self)
    self:FaireJar()
    self:FaireState().jar.n = F.JAR_CAP - 3
  end, { all = true })
  R("Faire", "fairehaul", "Haul test: +150 of each chest", function(self)
    for _, ch in ipairs(TCF.CHESTS) do self:AddChests(ch.key, 150, self.db.class) end
  end)
end
if TCF.RegisterTestDayReset then
  TCF.RegisterTestDayReset("fairepouches", function(self)
    local f = self:FaireState()
    f.bottles.day, f.bottles.n = "", 0
  end)
end
