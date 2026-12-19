-- TapCatForever: Faire Bounties (1.8.0). The daily quests (Quests.lua) are Faire Bounties: TapCoins x3 (1.9.0),
-- 6 / 8 / 10 Prize Tickets by goal tier, one of the three always fills while the cat fights, and one free
-- reroll a day (then 100, 250, then 500 TapCoins, 1.9.0). Claiming all three gives Silas's Purse: 150 TapCoins, 20 tickets,
-- Yebb Neblegear's Time-Lock Coffer and a stamp on the Faire Week punch card. Finished bounties nobody
-- claimed are paid out at the daily reset, Purse included, so a cat that fought all day still gets paid.
-- The weekly quest (picked, 1.9.0) pays by its tiers (1.9.1, Quests.lua TCF.WEEKLY_TIERS): tickets and a chest each. Everything here is the account's
-- (db.faire.bounty, db.faire.coffer, db.faire.punch). The quest page's rows are UI_FaireBounties.lua.
-- (1.9.1) Players see them as Daily Quests again, the name they had before 1.8.0; the code and the save
-- keep the bounty names.
--
--   TCF:RerollBounty(i)            swaps today's bounty i for another of the same tier
--   TCF:FairePurseCheck()          all three bounties of the day claimed: Silas's Purse, once
--   TCF:FaireCoffer()              the waiting coffer, its grade (1 Unripe, 2 Ripe, 3 Golden), its age
--   TCF:FaireOpenCoffer()          opens it at its grade
--   TCF:FairePunch()               this week's punch card ({ n = stamps })
--   TCF:FaireBountyPayout(list)    the reset payout (Quests.lua EnsureQuests)
local ADDON, TCF = ...

local floor, min, max = math.floor, math.min, math.max
local random = math.random
local HUGE = math.huge
local F = TCF.FAIRE

local function now() return (GetServerTime and GetServerTime()) or time() end
-- the day by the server's clock where the game has one (Faire.lua: moving the computer's clock doesn't
-- change it), and the rule that a daily limit starts over only on a later one
local serverDay, newDay = TCF.FaireServerDay, TCF.FaireNewDay

-- the quest week (its Tuesday, "YYYYMMDD", as TCF.QuestWeekKey) that a day "YYYYMMDD" falls in ("": not a
-- day). Calendar arithmetic only, so it doesn't depend on the clock or the time zone.
local function weekOfDay(d)
  local y, m, dd = tostring(d or ""):match("^(%d%d%d%d)(%d%d)(%d%d)$")
  if not y then return "" end
  y, m, dd = tonumber(y), tonumber(m), tonumber(dd)
  if m < 1 or m > 12 or dd < 1 or dd > 31 then return "" end
  -- days since 1970-01-01 (a Thursday)
  if m <= 2 then y = y - 1 end
  local era = floor(y / 400)
  local yoe = y - era * 400
  local doy = floor((153 * (m > 2 and m - 3 or m + 9) + 2) / 5) + dd - 1
  local doe = yoe * 365 + floor(yoe / 4) - floor(yoe / 100) + doy
  local days = era * 146097 + doe - 719468
  days = days - (days + 4 - 2) % 7   -- back to the Tuesday (weekday 0 is Sunday, 1970-01-01 is 4)
  -- and that day as "YYYYMMDD"
  local z = days + 719468
  era = floor(z / 146097)
  doe = z - era * 146097
  yoe = floor((doe - floor(doe / 1460) + floor(doe / 36524) - floor(doe / 146096)) / 365)
  doy = doe - (365 * yoe + floor(yoe / 4) - floor(yoe / 100))
  local mp = floor((5 * doy + 2) / 153)
  local day = doy - floor((153 * mp + 2) / 5) + 1
  local mon = mp < 10 and mp + 3 or mp - 9
  local year = yoe + era * 400 + (mon <= 2 and 1 or 0)
  return string.format("%04d%02d%02d", year, mon, day)
end
TCF.FaireWeekOfDay = weekOfDay
local function int(v, lo, hi)
  v = tonumber(v)
  if not v or v ~= v or v == HUGE or v == -HUGE then v = lo or 0 end
  v = floor(v)
  if lo and v < lo then v = lo end
  if hi and v > hi then v = hi end
  return v
end
local function plural(n, one, many) return n == 1 and one or many end
local function tickets(n) return TCF.FaireTicketsWord and TCF.FaireTicketsWord(n) or (n .. " Prize Tickets") end
local function coins(n) return TCF.Commas(n) .. " TapCoins" end

-- "a, b and c"
local function andList(t)
  if #t <= 1 then return t[1] or "" end
  return table.concat(t, ", ", 1, #t - 1) .. " and " .. t[#t]
end

---------------------------------------------------------------- saved state (repaired with db.faire)
-- Called by Faire.lua's repair once per load: older saves have none of this; junk is cleaned.
function TCF.FaireRepairBounties(self, f)
  local b = type(f.bounty) == "table" and f.bounty or {}
  b.freeDay = type(b.freeDay) == "string" and b.freeDay or ""
  b.purseFor = type(b.purseFor) == "string" and b.purseFor or ""
  b.purseDay = type(b.purseDay) == "string" and b.purseDay or ""
  b.purses, b.rerolls, b.paidOut = int(b.purses, 0), int(b.rerolls, 0), int(b.paidOut, 0)
  -- (1.9.0) the paid rerolls of a server day, for their rising price
  b.paidDay = type(b.paidDay) == "string" and b.paidDay or ""
  b.paidN = int(b.paidN, 0)
  f.bounty = b
  local c = f.coffer
  if c ~= nil then
    if type(c) ~= "table" then c = nil
    else
      local t = tonumber(c.t)
      if not t or t ~= t or t == HUGE or t == -HUGE or t < 0 then t = now() end
      c.t = floor(min(t, now()))   -- a time from the future (a clock that went back) counts from now
    end
    f.coffer = c
  end
  local p = type(f.punch) == "table" and f.punch or {}
  -- (1.9.0) a card's week is the quest week's start in server seconds ("YYYYMMDD" before 1.9.0, still read;
  -- a number that can't be a server time is junk)
  local function week(w)
    local n = TCF.QuestWeekNum(w)
    return n and n >= 1e8 and n or nil
  end
  p.week = week(p.week) and p.week or ""   -- (an old "YYYYMMDD" stays one until FairePunch reads it)
  p.n = int(p.n, 0, F.PUNCH_SLOTS)
  local l = p.last
  local lw = type(l) == "table" and week(l.week)
  if lw then l.week, l.n = lw, int(l.n, 0, F.PUNCH_SLOTS) else p.last = nil end
  f.punch = p
  f.coffers = int(f.coffers, 0)
end

function TCF:FaireBountyState() return self:FaireState().bounty end

---------------------------------------------------------------- the Time-Lock Coffer
-- one coffer at a time, ripening on the server clock (offline too): Unripe under 4 hours, Ripe from 4,
-- Golden from 8. Returns the coffer (nil: none), its grade (1 to 3), seconds since it was given.
function TCF:FaireCoffer()
  local f = self:FaireState()
  local c = f.coffer
  if not c then return nil, 0, 0 end
  local n = now()
  if c.t > n then c.t = n end
  local el = n - c.t
  local g = el >= F.COFFER_GOLDEN and 3 or (el >= F.COFFER_RIPE and 2 or 1)
  return c, g, el
end

-- seconds until the coffer's next grade (nil: Golden or none)
function TCF:FaireCofferNext()
  local c, g, el = self:FaireCoffer()
  if not c or g >= 3 then return nil end
  return (g == 1 and F.COFFER_RIPE or F.COFFER_GOLDEN) - el, F.COFFER_GRADES[g + 1]
end

-- what a grade pays, in words: "100 TapCoins and 10 Prize Tickets"
function TCF.FaireCofferPays(g)
  local gr = F.COFFER_GRADES[g] or F.COFFER_GRADES[1]
  if gr.tickets > 0 then return coins(gr.coins) .. " and " .. tickets(gr.tickets) end
  return coins(gr.coins)
end

-- Opens the waiting coffer at its grade. auto: a new coffer arrived first (it opens itself, so nothing is
-- lost). Returns the grade, TapCoins, tickets (nil: no coffer).
function TCF:FaireOpenCoffer(auto)
  local c, g = self:FaireCoffer()
  if not c then return nil end
  local f = self:FaireState()
  f.coffer = nil
  f.coffers = f.coffers + 1
  local gr = F.COFFER_GRADES[g]
  self:AddCoins(gr.coins)
  if gr.tickets > 0 and self.AddTickets then self:AddTickets(gr.tickets, "coffer") end
  local what = TCF.FaireCofferPays(g)
  if auto then
    self:Print(string.format("A new Time-Lock Coffer arrived, so your waiting one opened itself (%s): +%s.", gr.name, what), true)
  else
    self:Print(string.format("Yebb Neblegear's Time-Lock Coffer (%s): +%s.", gr.name, what), true)
    self:PlaySound(g == 3 and "rare" or "loot")
  end
  self.faireCofferFx = { g = g, coins = gr.coins, tickets = gr.tickets }   -- the Ticket Booth's pop (UI_FaireBounties.lua)
  self:MarkDirty()
  if not auto then self:RefreshAll() end
  return g, gr.coins, gr.tickets
end

function TCF:FaireAddCoffer()
  local f = self:FaireState()
  if f.coffer then self:FaireOpenCoffer(true) end
  f.coffer = { t = now() }
  self:MarkDirty()
end

---------------------------------------------------------------- the Faire Week punch card
-- One stamp for each day's Purse; it starts over at the weekly reset (the quest week, TCF.QuestWeekKey: the
-- realm's reset on the server's clock). 2nd: 25 tickets, 4th: an Adventurer's Strongbox and 25 tickets, 6th: a
-- Darkmoon Deck Box, 7th: 40 tickets.
-- week: the card of that quest week (default this one; a "YYYYMMDD" from before 1.9.0 is read too). The card
-- only starts over for a later week, so no clock can clear it; the card before it is kept (p.last) for a
-- Purse paid at the reset, which stamps the week it was earned in.
function TCF:FairePunch(week)
  local p = self:FaireState().punch
  local cur = TCF.QuestWeekNum(TCF.QuestWeekKey()) or 0
  local wk = TCF.QuestWeekNum(week) or cur
  local pw = TCF.QuestWeekNum(p.week)
  -- a "YYYYMMDD" from before 1.9.0 far ahead: only a save written with a moved computer clock has that
  if pw and type(p.week) == "string" and pw > cur + TCF.QUEST_WEEK then pw = nil end
  if pw and TCF.QuestSameWeek(pw, wk) then p.week = pw; return p end
  if not pw or wk > pw then
    p.last = pw and { week = pw, n = p.n } or nil
    p.week, p.n = wk, 0
    return p
  end
  local l = p.last
  if type(l) == "table" and TCF.QuestSameWeek(l.week, wk) then return l end
  return p   -- an older week: the newest card
end

-- what a stamp pays, in words (nil: nothing)
function TCF.FairePunchText(n)
  local r = F.PUNCH[n]
  if not r then return nil end
  local bits = {}
  if r.chest then
    local ch = TCF.CHEST_BY_KEY and TCF.CHEST_BY_KEY[r.chest]
    bits[#bits + 1] = ch and TCF.WithArticle(ch.name) or "a chest"
  end
  if r.deckBox then bits[#bits + 1] = "a Darkmoon Deck Box (one draw, Epic or better)" end
  if r.tickets then bits[#bits + 1] = tickets(r.tickets) end
  return andList(bits)
end

-- adds a stamp (to week's card, default this week's) and gives its reward; returns the stamps now and the
-- reward's words (nil: none)
function TCF:FaireStamp(week)
  local p = self:FairePunch(week)
  if p.n >= F.PUNCH_SLOTS then return p.n end
  p.n = p.n + 1
  local r = F.PUNCH[p.n]
  if r then
    if r.tickets and self.AddTickets then self:AddTickets(r.tickets, "punch") end
    if r.deckBox and self.FaireAddDeckBox then self:FaireAddDeckBox(r.deckBox) end
    if r.chest then
      local cls = self.FaireDealFor and self:FaireDealFor() or nil
      self:AwardChest(r.chest, "Faire Week punch card", nil, cls)
    end
  end
  if p == self:FaireState().punch then self.fairePunchFx = p.n end   -- the new stamp pops on the Ticket Booth
  self:MarkDirty()
  return p.n, TCF.FairePunchText(p.n)
end

---------------------------------------------------------------- Silas's Purse
local function dayKey(q) return "#" .. tostring(q and tonumber(q.id) or 0) end
TCF.FaireBountyDayKey = dayKey

-- how many of a list's three bounties are claimed
local function claimedOf(list)
  local n = 0
  for i = 1, 3 do local x = list and list[i]; if type(x) == "table" and x.claimed then n = n + 1 end end
  return n
end
TCF.FaireBountiesClaimed = claimedOf

-- today's Purse was given (also when the clock was moved and this list's server day already had one)
function TCF:FairePurseGiven()
  local q = self.db.quests
  if type(q) ~= "table" then return false end
  local b = self:FaireBountyState()
  if b.purseFor == dayKey(q) then return true end
  return type(q.sday) == "string" and q.sday ~= "" and q.sday <= b.purseDay or false
end

-- Silas's Purse for a day whose three bounties are all claimed, once (list, key: that day; default today).
-- quiet: no chat line or sound (the reset payout says it). sday: the server's day the list was rolled on
-- (Quests.lua q.sday; nil: unknown), one Purse each, so moving the computer's clock can't add more.
-- lday: the list's local day; wk: the quest week it was rolled in (Quests.lua q.wk, 1.9.0), whose punch
-- card gets the stamp (a list from before 1.9.0: lday's week). Returns true when given.
function TCF:FairePurseCheck(list, key, quiet, sday, lday, wk)
  if not list then
    local q = self.db.quests
    if type(q) ~= "table" then return false end
    list, key, sday, lday, wk = q.daily, dayKey(q), q.sday, q.day, q.wk
  end
  if type(list) ~= "table" or claimedOf(list) < 3 then return false end
  local b = self:FaireBountyState()
  if b.purseFor == key then return false end
  if type(sday) == "string" and sday ~= "" and sday <= b.purseDay then
    if not quiet and self.fairePurseRefused ~= key then
      self.fairePurseRefused = key
      self:Print("Silas's Purse comes once a day, and today's was already given. Your computer's clock may have been moved.", true)
    end
    return false
  end
  b.purseFor = key
  if type(sday) == "string" and sday ~= "" then b.purseDay = sday end
  b.purses = b.purses + 1
  self:AddCoins(F.PURSE_COINS)
  if self.AddTickets then self:AddTickets(F.PURSE_TICKETS, "purse") end
  self:FaireAddCoffer()
  local n, extra = self:FaireStamp(TCF.QuestWeekNum(wk) or (lday and weekOfDay(lday)) or nil)
  if not quiet then
    self:Print(string.format("Silas's Purse: +%s, %s, Yebb Neblegear's Time-Lock Coffer and a stamp on your Faire Week punch card (%d of %d)%s.",
      coins(F.PURSE_COINS), tickets(F.PURSE_TICKETS), n, F.PUNCH_SLOTS, extra and (". The stamp gives " .. extra) or ""), true)
    if self.cat then self.cat:Celebrate("Silas's Purse", 0.75, 0.45, 1, "All three daily quests") end
    self:PlaySound("rare")
  end
  self.fairePurseFx = true
  self:MarkDirty()
  return true, n, extra
end

---------------------------------------------------------------- the payout at the reset
-- Quests.lua EnsureQuests calls this with the old list when a new day (key: that day, sday and lday: its
-- server and local days) or week (no key) starts: finished bounties nobody claimed are claimed with their
-- full rewards, then the Purse is given if all three were finished, its stamp on the card of the week it
-- was earned in. Unfinished ones lapse.
function TCF:FaireBountyPayout(list, key, sday, lday, wk)
  local db = self.db
  local f = self:FaireState()
  local c0, t0 = db.coinsEarned or 0, f.stats.earned
  local names, lapsed = {}, {}
  for _, quest in ipairs(list) do
    if type(quest) == "table" and not quest.claimed and TCF.QUEST_COUNTERS[quest.counter] and tonumber(quest.goal) then
      local ok, prog = pcall(self.QuestProgress, self, quest)
      if ok and prog >= quest.goal then
        local ok2, done = pcall(self.ClaimQuest, self, quest, true)
        if ok2 and done then names[#names + 1] = "|cffffd100" .. tostring(quest.name) .. "|r"
        elseif TCF.QUEST_DELIVERY and TCF.QUEST_DELIVERY[quest.counter] then lapsed[#lapsed + 1] = "|cffffd100" .. tostring(quest.name) .. "|r" end
      end
    end
  end
  -- (1.9.0) a delivery the cat held the goods for lapses: the reset never takes goods on its own
  if #lapsed > 0 then
    self:Print(string.format("%s lapsed at the reset: a delivery is paid only when you claim it and hand the goods over. The goods stay in your Bag.",
      andList(lapsed)), true)
  end
  local purse, _, extra = false, nil, nil
  if key then purse, _, extra = self:FairePurseCheck(list, key, true, sday, lday, wk) end
  if #names == 0 and not purse then return 0 end
  local b = self:FaireBountyState()
  b.paidOut = b.paidOut + #names
  local gotC, gotT = (db.coinsEarned or 0) - c0, f.stats.earned - t0
  local paid = {}
  if gotC > 0 then paid[#paid + 1] = coins(gotC) end
  if gotT > 0 then paid[#paid + 1] = tickets(gotT) end
  local what = key and "Silas paid out yesterday's finished quests" or "Your finished weekly quest was paid out at the reset"
  local said = #names > 0 and andList(names) or ""
  if purse then
    said = said .. (#names > 0 and ", plus " or "") .. "Silas's Purse with a Time-Lock Coffer and a punch card stamp"
      .. (extra and (" (the stamp gives " .. extra .. ")") or "")
  end
  self:Print(string.format("%s: %s. +%s.", what, said, #paid > 0 and andList(paid) or "nothing"), true)
  self:MarkDirty()
  return #names
end

---------------------------------------------------------------- rerolls
-- the free reroll of the day, then 100, 250, then 500 TapCoins each (1.9.0; the day by the server's clock, and
-- only a later day frees it or lowers the price again, so moving the computer's clock back and forth doesn't)
function TCF:BountyRerollCost()
  local b = self:FaireBountyState()
  if newDay(b.freeDay) then return 0 end
  local paid = newDay(b.paidDay) and 0 or b.paidN
  return F.REROLL_COSTS[min(paid + 1, #F.REROLL_COSTS)]
end

-- a bounty's goal tier (bounties from before 1.8.0 don't save it: from its goal, or its tickets)
local function questTier(quest)
  local t = tonumber(quest.tier)
  if t then return int(t, 1, #F.QUEST_TICKETS) end
  for _, tpl in ipairs(TCF.QUEST_TEMPLATES.daily) do
    if tpl[1] == quest.name then
      for i, g in ipairs(tpl[4]) do if g == quest.goal then return i end end
    end
  end
  local tk = tonumber(quest.tickets) or (quest.key == "pouch" and F.SOURCES.quest.n) or nil
  for i, v in ipairs(F.QUEST_TICKETS) do if v == tk then return i end end
  return 1
end
TCF.FaireBountyTier = questTier

-- can today's bounty i be rerolled? true, or false and why ("claimed", "done", "coins", "none")
function TCF:CanRerollBounty(i)
  local q = self.db.quests
  local quest = q and q.daily and q.daily[i]
  if type(quest) ~= "table" then return false, "none" end
  if quest.claimed then return false, "claimed" end
  local ok, prog = pcall(self.QuestProgress, self, quest)
  if ok and prog >= quest.goal then return false, "done" end
  local cost = self:BountyRerollCost()
  if cost > 0 and (self.db.coins or 0) < cost then return false, "coins" end
  return true
end

-- the templates a reroll of bounty i can become: not one of today's three, an idle one when it was the
-- only idle bounty (so one always fills while the cat fights), and one with the same goal tier when any has it
local function rerollChoices(self, q, i, tier)
  local skip = {}
  for _, x in ipairs(q.daily) do if type(x) == "table" and x.name then skip[x.name] = true end end
  local needIdle = TCF.QUEST_IDLE[q.daily[i].counter]
  if needIdle then
    for j, x in ipairs(q.daily) do
      if j ~= i and type(x) == "table" and TCF.QUEST_IDLE[x.counter] then needIdle = false end
    end
  end
  local T = TCF.QUEST_TEMPLATES.daily
  local pool = TCF.QuestDailyPool(self, self.db, skip)
  local function only(list, test)
    local out = {}
    for _, k in ipairs(list) do if test(T[k]) then out[#out + 1] = k end end
    return #out > 0 and out or list
  end
  if needIdle then pool = only(pool, function(tpl) return TCF.QUEST_IDLE[tpl[3]] end) end
  return only(pool, function(tpl) return #tpl[4] >= tier end)
end

-- Swaps today's unclaimed, unfinished bounty i for another with the same goal tier (so the same tickets).
-- The first reroll of the day is free, then 100, 250, then 500 TapCoins each. Returns true and the new bounty, or
-- false and why.
function TCF:RerollBounty(i)
  self:EnsureQuests()
  local ok, why = self:CanRerollBounty(i)
  if not ok then return false, why end
  local q = self.db.quests
  local old = q.daily[i]
  local tier = questTier(old)
  local choices = rerollChoices(self, q, i, tier)
  if #choices == 0 then return false, "none" end
  local cost = self:BountyRerollCost()
  if cost > 0 and not self:SpendCoins(cost) then return false, "coins" end
  local b = self:FaireBountyState()
  if cost == 0 then b.freeDay = serverDay()
  else
    if newDay(b.paidDay) then b.paidDay, b.paidN = serverDay(), 0 end
    b.paidN = b.paidN + 1
  end
  b.rerolls = b.rerolls + 1
  local tpl = TCF.QUEST_TEMPLATES.daily[choices[random(#choices)]]
  local nq = TCF.QuestMakeDaily(tpl, self.db, tier)
  -- the tier, and so the tickets, are kept even when the new bounty's goals stop short of it (an idle
  -- bounty has to stay idle, and every big template may already be on the board)
  nq.tier, nq.tickets = tier, F.QUEST_TICKETS[min(tier, #F.QUEST_TICKETS)]
  nq.rerolled = int(old.rerolled, 0) + 1
  q.daily[i] = nq
  self:Print(string.format("Quest rerolled (%s): |cffffd100%s|r is now |cffffd100%s|r. %s",
    cost > 0 and coins(cost) or "your free reroll today", tostring(old.name), nq.name, nq.desc), true)
  self:PlaySound("click")
  self.faireRerollFx = i
  self:MarkDirty()
  self:RefreshAll()
  return true, nq
end

---------------------------------------------------------------- a new day while the game is open
-- A session that runs past midnight pays out yesterday's bounties without the Quests page being opened.
if CreateFrame then
  local tick = CreateFrame("Frame")
  local acc = 0
  tick:SetScript("OnUpdate", function(_, e)
    acc = acc + e
    if acc < 30 then return end
    acc = 0
    local db = TCF.db
    -- only once the game is fully in (the account's cats and this character are known)
    if db and TCF.charKey and type(db.quests) == "table" and TCF.EnsureQuests and TCF:QuestDayDue() then
      TCF:EnsureQuests()
      TCF:RefreshAll()
    end
  end)
end

---------------------------------------------------------------- test boosts and resets
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  R("Faire", "fairecoffer", "Ripen coffer to Golden", function(self)
    local f = self:FaireState()
    if not f.coffer then f.coffer = {} end
    f.coffer.t = now() - F.COFFER_GOLDEN
  end, { all = true })
  R("Faire", "fairebounties", "Finish today's daily quests", function(self)
    self:EnsureQuests()
    for _, quest in ipairs(self.db.quests.daily) do
      if not quest.claimed and TCF.QUEST_COUNTERS[quest.counter] then
        quest.base = TCF.QUEST_COUNTERS[quest.counter](self.db) - quest.goal
        quest.char, quest.others = nil, nil
      end
    end
  end, { all = true })
  R("Faire", "fairepunch5", "Punch card to 5 stamps", function(self)
    local p = self:FairePunch()
    p.n = max(p.n, 5)
  end, { all = true })
  R("Faire", "faireweek", "New week (punch card, weekly quest)", function(self)
    self:FaireState().punch.week = ""
    if self.db.quests then self.db.quests.week = "" end
    self:EnsureQuests()
  end)
end
if TCF.RegisterTestDayReset then
  TCF.RegisterTestDayReset("fairebounties", function(self)
    local b = self:FaireBountyState()
    b.freeDay, b.purseDay, b.paidDay = "", "", ""
  end)
end
if TCF.RegisterTestWeekReset then
  TCF.RegisterTestWeekReset("fairepunch", function(self) self:FaireState().punch.week = "" end)
end
