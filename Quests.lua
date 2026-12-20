-- TapCatForever: daily and weekly quests, the main way to earn TapCoins.
local ADDON, TCF = ...

local floor, random, max = math.floor, math.random, math.max

-- Counters that quests track. Each returns an ever-increasing number; a quest
-- stores the value when it was offered and counts progress from there.
local COUNTERS = {
  taps      = function(db) return db.taps end,
  kills     = function(db) local n = 0; for _, cd in pairs(db.classData) do n = n + cd.adv.kills end; return n end,
  bosses    = function(db) local n = 0; for _, cd in pairs(db.classData) do n = n + cd.adv.bossKills end; return n end,
  chests    = function(db) return db.stats.chests end,
  pets      = function(db) return db.stats.pets end,
  frenzies  = function(db) return db.stats.frenzies end,
  levels    = function(db) local n = 0; for _, cd in pairs(db.classData) do n = n + cd.level end; return n end,
  dungeons  = function(db) return db.stats.dungeons or 0 end,
  expeditions = function(db) return db.stats.expeditionsSent or 0 end,
  stages    = function(db) local n = 0; for _, cd in pairs(db.classData) do n = n + (cd.adv.newStages or 0) end; return n end,
  -- (1.8.0) seconds the cat you play has spent fighting in Adventure (Adventure.lua AdvTick)
  advFight  = function(db) return tonumber(db.stats.advFight) or 0 end,
  -- (1.9.0) days Silas's Purse was filled (FaireBounties.lua, the account's count, once a server day)
  purses    = function(db)
    local f = type(db.faire) == "table" and db.faire.bounty
    return type(f) == "table" and tonumber(f.purses) or 0
  end,
  -- (1.9.1) Adventurer's Week: fight time, at most TCF.ADV_WEEK_DAY_CAP a server day (TCF:QuestAdvWeekTick)
  advWeek   = function(db) return tonumber(db.stats.advWeek) or 0 end,
}
-- (1.8.0) Faire Bounties: counters that fill by themselves while the cat fights in Adventure, so one of
-- the three daily bounties always fills during a flight or a crafting queue. (Expeditions count only the
-- ones you send, so "Send Them Off" isn't one of these.)
TCF.QUEST_IDLE = { kills = true, bosses = true, stages = true, advFight = true, advWeek = true }
-- These counters read classData. Before 1.6.0 that belonged to the logged-in character, so
-- their progress was kept per character (see charProgress). Since 1.6.0 the cats are the
-- account's (AccountCats.lua): new quests count them like any other counter, and quests rolled
-- before keep the progress they had when the cats were merged (TCF.QuestCatRebase).
local CAT_COUNTER = { kills = true, bosses = true, levels = true, stages = true }
local PER_CHAR = {}

-- name, description (%s = goal), counter, goals, coin reward per goal step, icon, and optionally what the
-- goal is shown in (a divisor and its word: Battle Hardened counts seconds and shows minutes).
-- (1.8.0) Faire Bounties pay these TapCoins x3 since 1.9.0 (FaireData.lua F.BOUNTY_COIN_MULT, x2 in 1.8.0).
--
-- (1.9.0) Weekly quests: the player picks one each week from those they can do (TCF:WeeklyChoices, a
-- counter that TCF:QuestCounterOpen allows); until they pick, nothing counts, and a picked one stays for
-- the week. (1.9.1) Every weekly has three tiers (its three goals) and pays TCF.WEEKLY_TIERS when each is
-- reached (no Faire multiplier), once per account, with the Quest-Giver Cat roll at the first. A weekly's
-- reward column is unused (nil). To add one, it takes a weekly entry with three goals and a counter:
--   table.insert(TCF.QUEST_TEMPLATES.weekly, { "Name", "Do %s things this week.", "counter", { 5, 10, 20 }, nil, "icon" })
--   TCF.QUEST_COUNTERS.counter = function(db) return ever-increasing number end
-- and optionally TCF.QUEST_COUNTER_OPEN.counter = function(self) return can this account do it now end,
-- TCF.WEEKLY_EFFORT["Name"] (the picker's "about how long") and TCF.WEEKLY_PICK_CHECK.counter. The mine's
-- Claim Foreman (MineTrade.lua) is one, and a delivery too (TCF.QUEST_DELIVERY: a crate of goods that the
-- cat you play hands over when it is claimed; offered once the camp has a Mason's Bench and a Smelter and the
-- account has dug down to the Copper Seams).
TCF.QUEST_TEMPLATES = {
  daily = {
    { "Paws of Fury",        "Tap %s times.",                          "taps",     { 4000, 8000, 12000 }, { 30, 50, 75 }, "Ability_Druid_Dash" },
    { "Monster Hunter",      "Defeat %s enemies in Adventure.",         "kills",    { 20, 40, 70 },       { 25, 45, 70 },  "Ability_Hunter_Pet_Wolf" },
    { "Boss Bounty",         "Defeat %s Adventure bosses.",             "bosses",   { 6, 12 },            { 50, 90 },      "INV_Misc_Head_Dragon_01" },
    -- (1.8.0) Battle Hardened replaces Treasure Seeker (chests are rare now). A Treasure Seeker rolled
    -- before still finishes on its own counter (chests).
    { "Battle Hardened",     "Fight in Adventure for %s minutes.",      "advFight", { 1800, 3600 },       { 60, 110 },     "Ability_Warrior_SavageBlow", 60, "min" },
    { "Good Kitty",          "Pet your cat %s times.",                  "pets",     { 10, 20 },           { 15, 25 },      "INV_ValentinesCandy" },
    { "Frenzied Paws",       "Enter a Paw Frenzy %s times.",            "frenzies", { 2, 5 },             { 25, 45 },      "Ability_Druid_Berserk" },
    { "Growing Up",          "Gain %s level(s) on any class.",          "levels",   { 1, 2 },             { 35, 60 },      "Spell_Holy_SealOfMight" },
    { "Dungeon Run",         "Defeat the last boss of %s real dungeon(s) in WoW.", "dungeons", { 1 },                { 60 },          "INV_Misc_Key_03" },
    { "Send Them Off",       "Send %s expedition(s).",                  "expeditions", { 1, 2 },          { 30, 55 },      "INV_Misc_Map_01" },
    { "Into the Unknown",    "Clear %s new Adventure stage(s).",        "stages",   { 3, 6 },             { 30, 55 },      "INV_Misc_Map_01" },
  },
  -- (1.9.0) Adventurer's Week replaces Dungeon Delver (100 bosses) and Seasoned Adventurer (300 enemies),
  -- which filled within the first hour of play; fight time is the same effort at every level. Tireless
  -- Tapper was 100,000 taps. Master Artisan (15 work orders) is TradeQuests.lua's.
  weekly = {
    -- (1.9.1) three tiers each (TCF.WEEKLY_TIERS), set so each tier takes about as many of a player's days on
    -- every weekly (notes/1.9.1/weekly_titles.md): 50,000 / 100,000 / 160,000 taps (1.9.0: 25,000, one session
    -- for a heavy player; 160,000 is a 25,000 session on 6 or 7 days), 7 / 14 / 36 hours of fighting counted at
    -- most 6 hours a server day (advWeek; 1.9.0: 6 hours on advFight), the Purse on 4 / 6 / 7 days
    { "Tireless Tapper",     "Tap %s times this week.",                    "taps",     { 50000, 100000, 160000 },  nil, "Ability_Druid_Ravage" },
    { "Adventurer's Week",   "Fight in Adventure for %s hours this week.", "advWeek",  { 7 * 3600, 14 * 3600, 36 * 3600 }, nil, "Ability_Warrior_BattleShout", 3600, "hours" },
    { "Faire Regular",       "Fill Silas's Purse on %s days this week.",   "purses",   { 4, 6, 7 },      nil, "Interface\\AddOns\\TapCatForever\\Art\\faire\\purse" },
  },
}
-- (1.9.0) about how long each weekly takes, as the picker shows it (by name; a weekly without one shows none)
-- (1.9.1: for tier 1, the casual week; the tooltip has all three)
TCF.WEEKLY_EFFORT = {
  ["Tireless Tapper"] = "tier 1 is about half an hour of tapping on 5 days",
  ["Adventurer's Week"] = "tier 1 is about 1.5 hours logged in on 5 days",
  ["Faire Regular"] = "tier 1 is 4 play days",
}
TCF.QUEST_COUNTERS = COUNTERS
TCF.WEEKLY_QUEST_COINS = 50000   -- (1.9.0) every weekly quest, flat; since 1.9.1 only a weekly carried over from 1.9.0
-- (1.9.1) Weekly quests have three tiers, and each pays when it is reached (claimed by hand or at the reset):
-- 40,000 TapCoins, 25 Prize Tickets and a Strongbox, then 10,000, 25 and a Strongbox, then 20,000, 50 and a
-- Heroic Cache (in all 40,000 / 50,000 / 70,000 TapCoins and 25 / 50 / 100 tickets: a regular week's tier 2 is
-- 1.9.0's 50,000). A weekly template's goals are its three tier goals; a delivery's (the mine's Claim Foreman)
-- are crates, one handed over each tier.
TCF.WEEKLY_TIERS = {
  { coins = 40000, tickets = 25, chest = "strong" },
  { coins = 10000, tickets = 25, chest = "strong" },
  { coins = 20000, tickets = 50, chest = "heroic" },
}
-- the word a tier's goal is counted in, by counter (the picker's and the row's "50,000 taps")
TCF.WEEKLY_UNIT_WORD = { taps = "taps", advWeek = "hours", advFight = "hours", purses = "days", ordersFilled = "orders", ordersWeek = "orders", mineCrate = "crates" }
-- (1.9.1) Adventurer's Week counts fight time like advFight, but at most this much on one server day, so a
-- game left running all day and night doesn't fill the week by itself
TCF.ADV_WEEK_DAY_CAP = 6 * 3600
-- (1.9.1) Master Artisan counts work orders like ordersFilled, but at most this many on one server day, so an
-- account with many crafting cats and a full bank can't fill tier 1 in one sitting (TradeQuests.lua)
TCF.ORDERS_WEEK_DAY_CAP = 12
-- (1.9.1) the counter a weekly counted on in 1.9.0, by the counter it counts on now: a weekly picked under 1.9.0
-- moves to the new one with the progress it has (EnsureQuests)
TCF.WEEKLY_OLD_COUNTER = { advWeek = "advFight", ordersWeek = "ordersFilled" }
-- (1.9.1) the 1.9.0 goal of each weekly, for a weekly rolled before 1.9.0 that comes in now: it is made the
-- 1.9.0 way first (this goal and 50,000), and then becomes tiered as a 1.9.0 weekly does
TCF.WEEKLY_V190_GOAL = { ["Tireless Tapper"] = 25000, ["Adventurer's Week"] = 21600, ["Faire Regular"] = 4, ["Master Artisan"] = 15 }

-- (1.9.0) The quest week is the realm's week: it starts at the realm's weekly reset on the server's clock
-- (Monument.lua TCF.ExchangeWeekKey, the Goldsmith's Exchange's week, in server seconds), never the
-- computer's clock or time zone. A saved week only ever moves forward, to a week that starts at least half
-- a week after it (QuestWeekNew), so moving a clock back and forth can't start another week. The Weekly
-- Commissions (Commissions.lua) and the Faire Week punch card (FaireBounties.lua) use the same week.
-- A week saved before 1.9.0 is "YYYYMMDD", the Tuesday by the computer's calendar: it reads as that day's
-- midnight UTC (QuestWeekNum), which is within a day of the realm's reset, so the week that was running
-- when the patch came carries on instead of starting over.
local WEEK = 7 * 86400
TCF.QUEST_WEEK = WEEK
local function weekKey()
  if TCF.ExchangeWeekKey then return TCF.ExchangeWeekKey() end
  local r = TCF.EXCHANGE_FALLBACK_RESET or (5 * 86400 + 15 * 3600)
  local now = TCF.ProfNow and TCF.ProfNow() or time()
  return floor((now - r) / WEEK) * WEEK + r
end
TCF.QuestWeekKey = weekKey   -- (1.7.17) the Weekly Commissions (Commissions.lua) change on the same Tuesday

-- days from 1970-01-01 to a calendar day (no clock or time zone involved)
local function civilDays(y, m, d)
  if m <= 2 then y = y - 1 end
  local era = floor(y / 400)
  local yoe = y - era * 400
  local doy = floor((153 * (m > 2 and m - 3 or m + 9) + 2) / 5) + d - 1
  local doe = yoe * 365 + floor(yoe / 4) - floor(yoe / 100) + doy
  return era * 146097 + doe - 719468
end
TCF.CivilDays = civilDays

-- a saved week as server seconds: a number as it is, a "YYYYMMDD" from before 1.9.0 as that day's
-- midnight UTC; nil for none ("") or junk
local function weekNum(w)
  if type(w) == "number" then
    if w ~= w or w == math.huge or w == -math.huge then return nil end
    return w
  end
  local y, m, d = tostring(w or ""):match("^(%d%d%d%d)(%d%d)(%d%d)$")
  if not y then return nil end
  y, m, d = tonumber(y), tonumber(m), tonumber(d)
  if m < 1 or m > 12 or d < 1 or d > 31 then return nil end
  return civilDays(y, m, d) * 86400
end
TCF.QuestWeekNum = weekNum

-- The week a saved one moves on to: cur (default this week) when a later week has started, or when none
-- was saved, or when a "YYYYMMDD" saved before 1.9.0 is more than a week ahead of the server's (only a
-- save written with a moved computer clock has that); nil while it is still the same week (a start that
-- moved by hours, like the old Tuesday key against the realm's reset, is the same week). A week saved
-- since 1.9.0 never moves back.
function TCF.QuestWeekNew(saved, cur)
  cur = weekNum(cur or TCF.QuestWeekKey()) or weekKey()
  local w = weekNum(saved)
  if not w or cur >= w + WEEK / 2 or (type(saved) == "string" and w > cur + WEEK) then return cur end
  return nil
end
-- (1.9.0) when the saved week moves on (QuestWeekNew), in server seconds: the first realm reset at least
-- half a week after it (the week carried over from before 1.9.0 began hours before the realm's reset)
function TCF.QuestWeekEnd(saved)
  local n = weekKey() + WEEK
  local w = weekNum(saved)
  if w then while n < w + WEEK / 2 do n = n + WEEK end end
  return n
end
-- do two saved weeks name the same week?
function TCF.QuestSameWeek(a, b)
  local x, y = weekNum(a), weekNum(b)
  return (x and y and math.abs(x - y) < WEEK / 2) and true or false
end

local function makeQuest(tpl, db, tier)
  tier = math.min(tier, #tpl[4])
  local counter = tpl[3]
  local unit = tonumber(tpl[7])
  local mult = TCF.FAIRE and TCF.FAIRE.BOUNTY_COIN_MULT or 1   -- (1.8.0) Faire Bounties pay x2 (x3 since 1.9.0)
  local quest = {
    name = tpl[1], desc = string.format(tpl[2], TCF.Commas(unit and math.floor(tpl[4][tier] / unit) or tpl[4][tier])), counter = counter,
    goal = tpl[4][tier], reward = tpl[5][tier] * mult, icon = tpl[6], tier = tier,
    unit = unit, unitName = unit and tpl[8] or nil,
    base = COUNTERS[counter](db), claimed = false,
    char = PER_CHAR[counter] and TCF.charKey or nil,  -- whose counter "base" was read from
  }
  -- (1.9.0) a delivery quest gets its goods, goal and text now, so a reroll's chat line names the real ask
  local dv = TCF.QUEST_DELIVERY and TCF.QUEST_DELIVERY[counter]
  if dv and dv.setup then dv.setup(TCF, quest) end
  return quest
end
-- (1.9.0) a delivery quest (TCF.QUEST_DELIVERY[counter], MineTrade.lua): its progress is what the cat you
-- play holds of the goods it asks for, and claiming it takes them. It is set up when it is made (makeQuest),
-- and again when it is read if its goods are missing, so a quest made any other way gets its goods too.
local function delivery(self, quest)
  local dv = TCF.QUEST_DELIVERY and type(quest) == "table" and TCF.QUEST_DELIVERY[quest.counter]
  if dv and dv.setup then dv.setup(self, quest) end
  return dv
end

-- (1.9.1) a tiered weekly's tier k: its goal shown in its unit ("50,000"), and its text
local function goalShown(quest, g)
  local unit = tonumber(quest.unit)
  return TCF.Commas(unit and math.floor(g / unit) or g)
end
-- puts a tiered weekly on its next tier (tiersDone + 1): that tier's goal, text and pay. A delivery's goal is
-- its crate's lines (its setup sets them); its tier goals count crates.
local function setTier(quest)
  local k = math.min((tonumber(quest.tiersDone) or 0) + 1, #quest.goals)
  local pay = type(quest.pay) == "table" and quest.pay[k] or TCF.WEEKLY_TIERS[k] or TCF.WEEKLY_TIERS[1]
  quest.reward = tonumber(pay.coins) or 0
  quest.tickets = tonumber(pay.tickets)
  quest.key = pay.chest
  if not (TCF.QUEST_DELIVERY and TCF.QUEST_DELIVERY[quest.counter]) then
    quest.goal = quest.goals[k]
    if type(quest.descFmt) == "string" then quest.desc = string.format(quest.descFmt, goalShown(quest, quest.goal)) end
  end
end
TCF.QuestWeeklySetTier = setTier

-- (1.9.0) a picked weekly quest from template tpl; it counts from now (base), so nothing done before the pick
-- counts. A delivery weekly (the mine's Claim Foreman) gets its goods, goal and text now, as makeQuest does,
-- so the pick's chat line and the picker name the real crate.
-- (1.9.1) It has three tiers (goals: the template's three goals; pay: TCF.WEEKLY_TIERS) and starts on tier 1:
-- 30,000 TapCoins, 25 Prize Tickets and a Strongbox.
local function makeWeekly(tpl, db)
  local goals = {}
  for k = 1, #TCF.WEEKLY_TIERS do goals[k] = tonumber(tpl[4][math.min(k, #tpl[4])]) or 1 end
  local pay = {}
  for k, t in ipairs(TCF.WEEKLY_TIERS) do pay[k] = { coins = t.coins, tickets = t.tickets, chest = t.chest } end
  local unit = tonumber(tpl[7])
  local quest = {
    name = tpl[1], descFmt = tpl[2], counter = tpl[3], icon = tpl[6],
    goals = goals, pay = pay, tiersDone = 0, tier = 1,
    unit = unit, unitName = unit and tpl[8] or nil,
    base = COUNTERS[tpl[3]](db), claimed = false,
    kind = "weekly", picked = true, flat = true,
  }
  quest.goal = goals[1]
  quest.desc = string.format(tpl[2], goalShown(quest, goals[1]))
  setTier(quest)
  local dv = TCF.QUEST_DELIVERY and TCF.QUEST_DELIVERY[tpl[3]]
  if dv and dv.setup then dv.setup(TCF, quest) end
  return quest
end
TCF.QuestMakeWeekly = makeWeekly

-- (1.8.0) a new daily bounty from template tpl at goal tier "tier": its Prize Tickets come from the tier
-- (6, 8 or 10)
local function makeDaily(tpl, db, tier)
  local quest = makeQuest(tpl, db, tier)
  local tk = TCF.FAIRE and TCF.FAIRE.QUEST_TICKETS
  quest.tickets = tk and tk[math.min(quest.tier, #tk)] or nil
  quest.kind = "daily"
  return quest
end
TCF.QuestMakeDaily = makeDaily

-- the daily templates that can be offered now (indexes into TCF.QUEST_TEMPLATES.daily), leaving out
-- the names in skip
local function dailyPool(self, db, skip)
  local pool = {}
  -- "Growing Up" needs a cat that can still gain a level (levels stop at TCF.MAX_LEVEL)
  local canLevel = false
  for _, cd in pairs(db.classData) do if cd.level < (TCF.MAX_LEVEL or math.huge) then canLevel = true end end
  -- (1.8.0) "Into the Unknown" needs a cat with an Adventure stage it hasn't cleared yet
  local stagesLeft = true
  local tiers = TCF.TIERS and #TCF.TIERS or 0
  if tiers > 0 and TCF.AdvStageCode and TCF.AdvStages then
    local ok, last = pcall(function() return TCF.AdvStageCode(tiers, TCF:AdvStages(tiers)) end)
    if ok and type(last) == "number" then
      stagesLeft = false
      for _, cd in pairs(db.classData) do
        local best = type(cd) == "table" and type(cd.adv) == "table" and tonumber(cd.adv.best) or 0
        if best < last then stagesLeft = true end
      end
    end
  end
  for i, tpl in ipairs(TCF.QUEST_TEMPLATES.daily) do
    -- (1.7.17) a profession quest only for a trade one of the cats has (TradeQuests.lua)
    local open = not TCF.QuestCounterOpen or TCF:QuestCounterOpen(tpl[3])
    if (tpl[3] ~= "levels" or canLevel) and (tpl[3] ~= "stages" or stagesLeft) and open and not (skip and skip[tpl[1]]) then pool[#pool + 1] = i end
  end
  return pool
end
TCF.QuestDailyPool = dailyPool

-- "12 / 30 min" or "40 / 70"
function TCF.QuestProgressText(quest, prog)
  local dv = TCF.QUEST_DELIVERY and type(quest) == "table" and TCF.QUEST_DELIVERY[quest.counter]
  if dv and dv.text then return dv.text(quest, prog) end
  local unit = tonumber(quest.unit)
  if unit and unit > 0 then
    return string.format("%s / %s %s", TCF.Commas(math.floor(prog / unit)), TCF.Commas(math.floor(quest.goal / unit)), quest.unitName or "")
  end
  return TCF.Commas(prog) .. " / " .. TCF.Commas(quest.goal)
end

-- Progress on a per-character counter, summed over every character that worked on
-- the quest. Each character keeps its own starting value (the character that rolled
-- the quest uses quest.base); "bank" keeps what a character earned before a reset.
local function charProgress(quest, v)
  local key = TCF.charKey or "?"
  local e
  if quest.char == key then e = quest
  else
    quest.others = quest.others or {}
    e = quest.others[key]
    if not e then e = { base = v }; quest.others[key] = e end
  end
  if v < (e.last or e.base) then
    -- this character was reset: keep what it already earned, count on from here
    e.bank = (e.bank or 0) + max(0, (e.last or e.base) - e.base)
    e.base = v
  end
  e.last = v
  local function earned(o) return (o.bank or 0) + max(0, (o.last or o.base) - o.base) end
  local n = earned(e)
  if e ~= quest and quest.char then n = n + earned(quest) end
  for _, o in pairs(quest.others or {}) do if o ~= e then n = n + earned(o) end end
  return n
end

local function earned(o) return (o.bank or 0) + max(0, (o.last or o.base) - o.base) end
-- a cat counter over some cats (0 if their data is odd)
local CAT_FIELD = { kills = "kills", bosses = "bossKills", stages = "newStages" }
local function catCount(counter, classData)
  local n = 0
  for _, cd in pairs(classData or {}) do
    if type(cd) == "table" then
      if counter == "levels" then n = n + (tonumber(cd.level) or 1)
      elseif type(cd.adv) == "table" then n = n + (tonumber(cd.adv[CAT_FIELD[counter]]) or 0) end
    end
  end
  return n
end

-- (1.6.0) the progress of every open quest that counts the cats, read just before cats are
-- merged into the account's: quests rolled before 1.6.0 from what each character saved, later
-- ones from the account's cats (classData) as they are now. { [quest] = progress }
function TCF.QuestCatProgress(sv, classData)
  local q = type(sv) == "table" and rawget(sv, "quests")
  if type(q) ~= "table" then return nil end
  local out = {}
  for _, list in ipairs({ q.daily or {}, q.weekly or {} }) do
    for _, quest in ipairs(list) do
      if type(quest) == "table" and not quest.claimed and CAT_COUNTER[quest.counter] then
        local n
        if quest.char then
          n = earned(quest)
          for _, o in pairs(quest.others or {}) do n = n + earned(o) end
        else
          n = catCount(quest.counter, classData) - (quest.base or 0)
        end
        out[quest] = max(0, n)
      end
    end
  end
  return out
end
-- ... and counted on from the merged cats
function TCF.QuestCatRebase(sv, snap, classData)
  for quest, n in pairs(snap or {}) do
    quest.base = catCount(quest.counter, classData) - n
    quest.char, quest.others = nil, nil
  end
end

-- Record this character's current value on every open per-character quest.
local function saveCharProgress(db)
  local q = db.quests
  if not q then return end
  for _, list in ipairs({ q.daily or {}, q.weekly or {} }) do
    for _, quest in ipairs(list) do
      if not quest.claimed and quest.char and PER_CHAR[quest.counter] then charProgress(quest, COUNTERS[quest.counter](db)) end
    end
  end
end

-- Quests rolled before per-character tracking don't know which character their
-- base came from. Keep progress that looks like it belongs to this character and
-- start the rest over, so a quest rolled on another character can't finish at once.
local function migrateQuest(quest, db)
  if quest.char or quest.claimed or not PER_CHAR[quest.counter] then return end
  local v = COUNTERS[quest.counter](db)
  local d = v - quest.base
  if d < 0 or d > quest.goal * 3 then quest.base = v end
  quest.char = TCF.charKey
end

-- (1.8.0) the server's day the daily list was rolled on (rday; a list from before 1.8.0: its local day)
local function listDay(q)
  if type(q.rday) == "string" and q.rday ~= "" then return q.rday end
  return type(q.day) == "string" and q.day or ""
end
-- (1.8.0) a new daily list is due: only on a later day by the server's clock (TCF.FaireNewDay), so moving
-- the computer's clock back and forth never rolls another, and a clock running a little ahead waits for
-- the server's midnight (q.day "": the quests were reset)
function TCF:QuestDayDue()
  local q = self.db and self.db.quests
  if type(q) ~= "table" or type(q.day) ~= "string" or q.day == "" then return true end
  if TCF.FaireNewDay then return TCF.FaireNewDay(listDay(q)) ~= nil end
  return q.day ~= date("%Y%m%d")
end

-- A quest whose counter is gone (the 1.8.0 test build's mini-game and Deepdelve quests, taken out before
-- the release) can't be done: it gives its place to a new quest of the same kind, so the board never shows
-- it. A claimed one stays claimed (no second reward).
local function replaceGone(self, db, q)
  if type(q.daily) ~= "table" or type(q.weekly) ~= "table" then return end
  local names = {}
  -- (1.9.1) a daily whose name changed keeps its place and progress under the new name (TCF.QUEST_RENAMED)
  local renamed = TCF.QUEST_RENAMED
  for _, quest in ipairs(q.daily) do
    if type(quest) == "table" then
      if renamed and renamed[quest.name] then quest.name = renamed[quest.name] end
      names[tostring(quest.name)] = true
    end
  end
  for i, quest in ipairs(q.daily) do
    if type(quest) ~= "table" or not COUNTERS[quest.counter] then
      local pool = dailyPool(self, db, names)
      if #pool > 0 then
        local tpl = TCF.QUEST_TEMPLATES.daily[pool[random(#pool)]]
        local new = makeDaily(tpl, db, random(#tpl[4]))
        new.claimed = type(quest) == "table" and quest.claimed and true or false
        q.daily[i], names[new.name] = new, true
      end
    end
  end
  -- (1.9.0) an unclaimed weekly that can't be done any more is taken off, so the week's pick is open again;
  -- a claimed one stays (no second reward)
  for i = #q.weekly, 1, -1 do
    local quest = q.weekly[i]
    if type(quest) ~= "table" or (not COUNTERS[quest.counter] and not quest.claimed) then table.remove(q.weekly, i) end
  end
end

-- (1.9.0) the weekly quests the account can pick now (templates; an open counter: a profession weekly only
-- when a cat has that trade)
function TCF:WeeklyChoices()
  local out = {}
  for _, w in ipairs(TCF.QUEST_TEMPLATES.weekly) do
    if COUNTERS[w[3]] and type(w[4]) == "table" and tonumber(w[4][1]) and (not TCF.QuestCounterOpen or self:QuestCounterOpen(w[3])) then
      out[#out + 1] = w
    end
  end
  return out
end

-- (1.9.0) the server days left this week on which Silas's Purse can still be filled: every day from today to
-- the weekly reset, today only while its Purse isn't filled yet
function TCF:WeekPurseDaysLeft()
  local q = self.db and self.db.quests
  local now = TCF.ProfNow and TCF.ProfNow() or time()
  local stop = TCF.QuestWeekEnd(type(q) == "table" and q.week or nil)
  local seen, n = {}, 0
  local function add(t) local d = date("%Y%m%d", t); if not seen[d] then seen[d] = true; n = n + 1 end end
  for t = now, stop - 1, 3600 do add(t) end
  if stop > now then add(stop - 1) end
  if seen[date("%Y%m%d", now)] and self.FairePurseGiven and self:FairePurseGiven() then n = n - 1 end
  return max(0, n)
end
-- (1.9.0) why a weekly can't be picked now, or nil: one that can no longer be finished this week (Faire
-- Regular needs a Purse on as many days as its goal, and a pick counts only from then on)
TCF.WEEKLY_PICK_CHECK = {
  purses = function(self, goal)
    local n = self:WeekPurseDaysLeft()
    if n < goal then
      return string.format("Silas's Purse can only be filled on %d more day%s this week, and this quest needs %d. It can be picked after the weekly reset.", n, n == 1 and "" or "s", goal)
    end
  end,
}
function TCF:WeeklyPickBlock(tpl)
  local f = type(tpl) == "table" and TCF.WEEKLY_PICK_CHECK[tpl[3]]
  if not f then return nil end
  return f(self, tonumber(tpl[4] and tpl[4][1]) or 0)
end

-- this week's weekly quest (nil while none is picked)
function TCF:WeeklyQuest()
  self:EnsureQuests()
  local w = self.db.quests.weekly
  return type(w) == "table" and w[1] or nil
end

-- (1.9.0) picks this week's weekly quest by name. It counts from now and can't be changed until the weekly
-- reset. Returns true and the quest, or false and why.
function TCF:PickWeekly(name)
  self:EnsureQuests()
  local q = self.db.quests
  if q.weekly[1] then return false, "You already have this week's quest. You can pick a new one after the weekly reset." end
  local tpl
  for _, w in ipairs(self:WeeklyChoices()) do if w[1] == name then tpl = w end end
  if not tpl then return false, "That weekly quest can't be picked right now." end
  local why = self:WeeklyPickBlock(tpl)
  if why then return false, why end
  local quest = makeWeekly(tpl, self.db)
  q.weekly = { quest }
  self:Print(string.format("This week's quest: |cffffd100%s|r. %s That is tier 1 of %d. Claim each tier when you reach it.",
    quest.name, quest.desc, #quest.goals), true)
  self:PlaySound("click")
  self:MarkDirty()
  self:RefreshAll()
  return true, quest
end

function TCF:EnsureQuests()
  local db = self.db
  db.quests = db.quests or { day = "", week = "", daily = {}, weekly = {} }
  local q = db.quests
  local today = date("%Y%m%d")
  if self:QuestDayDue() then
    -- (1.8.0) yesterday's list is paid out below, after the new one is in place
    -- (the day is known by q.id, as TCF.FaireBountyDayKey reads it, so its Purse is never given twice)
    -- (sday: the server's day it was rolled on, and its local day, for the Purse and the punch card week)
    local old, oldDay, oldS, oldL, oldW = q.daily, "#" .. tostring(tonumber(q.id) or 0), q.sday, q.day, q.wk
    local rday = TCF.FaireServerDay and TCF.FaireServerDay() or today
    q.sday = q.day ~= "" and rday or nil   -- "": quests reset (test tools)
    q.rday = rday
    q.wk = weekKey()   -- (1.9.0) the quest week the list was rolled in: its Purse stamps that week's card
    q.day = today
    q.id = (tonumber(q.id) or 0) + 1   -- tells days apart (the test tools' "New day" keeps the date)
    q.daily = {}
    local pool = dailyPool(self, db)
    -- (1.8.0) one of the three always comes from the idle set (TCF.QUEST_IDLE)
    local picks, idle = {}, {}
    for k, i in ipairs(pool) do if TCF.QUEST_IDLE[TCF.QUEST_TEMPLATES.daily[i][3]] then idle[#idle + 1] = k end end
    if #idle > 0 then picks[1] = table.remove(pool, idle[random(#idle)]) end
    while #picks < 3 and #pool > 0 do picks[#picks + 1] = table.remove(pool, random(#pool)) end
    if #picks > 1 then local k = random(#picks); picks[1], picks[k] = picks[k], picks[1] end
    for n, pick in ipairs(picks) do
      local tpl = TCF.QUEST_TEMPLATES.daily[pick]
      -- (1.8.0) every daily bounty also gives Prize Tickets by its goal tier (6, 8 or 10) instead of a pouch
      q.daily[n] = makeDaily(tpl, db, random(#tpl[4]))
    end
    -- (1.8.0) finished bounties nobody claimed are paid out now, Silas's Purse too (FaireBounties.lua)
    if self.FaireBountyPayout and type(old) == "table" then
      local ok, err = pcall(self.FaireBountyPayout, self, old, oldDay, oldS, oldL, oldW)
      if not ok and geterrorhandler then geterrorhandler()(err) end
    end
  end
  local wk = TCF.QuestWeekNew(q.week)
  if not wk and type(q.week) ~= "number" then q.week = weekNum(q.week) end   -- (1.9.0) the old key carries over
  if wk then
    local oldWeek = q.weekly
    q.week = wk
    -- (1.9.0) the player picks the new week's quest (TCF:PickWeekly); until then there is none
    q.weekly = {}
    -- (1.8.0) a finished weekly quest nobody claimed is paid out now
    if self.FaireBountyPayout and type(oldWeek) == "table" then
      local ok, err = pcall(self.FaireBountyPayout, self, oldWeek)
      if not ok and geterrorhandler then geterrorhandler()(err) end
    end
  end
  if type(q.weekly) ~= "table" then q.weekly = {} end   -- (a junk save)
  replaceGone(self, db, q)
  -- (1.9.0) this week's weekly rolled before the picker (an older version) is this week's pick, and if it
  -- isn't claimed yet it pays the new flat amount (the reward was saved when it was rolled). An unclaimed
  -- one takes the goal and text of the weekly of the same name now (Tireless Tapper: 25,000 taps, was
  -- 100,000), counted from when it was rolled. One that is no longer offered (Dungeon Delver, Seasoned
  -- Adventurer) is taken off unless it is already done, so the week's pick opens (counting from the pick).
  for i = #q.weekly, 1, -1 do
    local quest = q.weekly[i]
    if type(quest) == "table" and not quest.flat then
      quest.flat, quest.kind = true, "weekly"
      if not quest.claimed then
        local tpl
        for _, w in ipairs(TCF.QUEST_TEMPLATES.weekly) do
          if w[1] == quest.name and (w[3] == quest.counter or TCF.WEEKLY_OLD_COUNTER[w[3]] == quest.counter) and type(w[4]) == "table" and tonumber(w[4][1]) then tpl = w end
        end
        if tpl then
          -- (1.9.1) made the 1.9.0 way (its 1.9.0 goal, TCF.WEEKLY_V190_GOAL, and 50,000), then made tiered below
          local unit = tonumber(tpl[7])
          local goal = TCF.WEEKLY_V190_GOAL[tpl[1]] or tonumber(tpl[4][1])
          quest.goal, quest.icon, quest.unit, quest.unitName = goal, tpl[6], unit, unit and tpl[8] or nil
          quest.desc = string.format(tpl[2], TCF.Commas(unit and math.floor(goal / unit) or goal))
          quest.tickets, quest.key = TCF.FAIRE and TCF.FAIRE.WEEKLY_TICKETS or quest.tickets, "strong"
          quest.reward = TCF.WEEKLY_QUEST_COINS
          -- (a delivery: this week's crate and the text that names it, as a pick packs it)
          local dv = TCF.QUEST_DELIVERY and TCF.QUEST_DELIVERY[tpl[3]]
          if dv then quest.deliver = nil; dv.setup(self, quest) end
        elseif tonumber(quest.goal) and COUNTERS[quest.counter] and tonumber(quest.base) and self:QuestProgress(quest) >= quest.goal then
          quest.reward = TCF.WEEKLY_QUEST_COINS   -- already done: paid as this week's
        else
          table.remove(q.weekly, i)
        end
      end
    end
  end
  -- (1.9.1) a weekly picked under 1.9.0 (flat, one goal) becomes tiered: its tier 1 is the deal it was picked
  -- with (its goal, and what it pays: 50,000 TapCoins, 50 Prize Tickets and a Strongbox), already claimed if it
  -- was, so nothing done or paid is lost; tiers 2 and 3 are the weekly's tiers now. Adventurer's Week and Master
  -- Artisan move to their day-capped counters (TCF.WEEKLY_OLD_COUNTER) with the progress they have, so the rest
  -- of the week counts the way a weekly picked now does. One whose weekly is no longer offered stays as it was
  -- (one tier), and so does one rolled and claimed before 1.9.0.
  for _, quest in ipairs(q.weekly) do
    -- (one claimed before 1.9.0, never picked, stays as it was: it paid the old way)
    if type(quest) == "table" and quest.flat and type(quest.goals) ~= "table" and tonumber(quest.goal) and (quest.picked or not quest.claimed) then
      local tpl
      for _, w in ipairs(TCF.QUEST_TEMPLATES.weekly) do
        if w[1] == quest.name and type(w[4]) == "table" and #w[4] >= #TCF.WEEKLY_TIERS then tpl = w end
      end
      if tpl then
        local dv = TCF.QUEST_DELIVERY and TCF.QUEST_DELIVERY[quest.counter]
        local goals = {}
        for k = 1, #TCF.WEEKLY_TIERS do goals[k] = tonumber(tpl[4][k]) or 1 end
        if not dv then goals[1] = math.min(goals[1], quest.goal) end
        local tk = TCF.QuestTickets(quest)
        local pay = { { coins = tonumber(quest.reward) or TCF.WEEKLY_QUEST_COINS, tickets = tk or 0,
          chest = quest.key ~= "pouch" and TCF.CHEST_BY_KEY[quest.key] and quest.key or nil } }
        for k = 2, #TCF.WEEKLY_TIERS do local t = TCF.WEEKLY_TIERS[k]; pay[k] = { coins = t.coins, tickets = t.tickets, chest = t.chest } end
        quest.goals, quest.pay, quest.descFmt = goals, pay, tpl[2]
        if TCF.WEEKLY_OLD_COUNTER[tpl[3]] == quest.counter and COUNTERS[tpl[3]] and COUNTERS[quest.counter] then
          local v = COUNTERS[quest.counter](db)
          local had = max(0, v - (tonumber(quest.base) or v))   -- (neither counter is kept per character)
          quest.counter, quest.base, quest.char, quest.others = tpl[3], COUNTERS[tpl[3]](db) - had, nil, nil
        end
        quest.tiersDone = quest.claimed and 1 or 0
        quest.claimed = false
        quest.tier = quest.tiersDone + 1
        quest.v191 = true
        if dv and quest.tiersDone > 0 then quest.deliver = nil; dv.setup(self, quest) end   -- (the next crate)
        setTier(quest)
      end
    end
  end
  if (q.v or 1) < 2 then
    for _, list in ipairs({ q.daily, q.weekly }) do
      for _, quest in ipairs(list) do migrateQuest(quest, db) end
    end
    q.v = 2
  end
  -- note this character's starting values now (EnsureQuests runs at login), so
  -- kills made before the quest list is next looked at still count
  saveCharProgress(db)
end

-- Save this character's progress so alts see it even if the Quests page was never
-- opened this session: on logout (which also fires on /reload, before saved data
-- is written) and every few seconds as a backstop for crashes and disconnects.
local saver = CreateFrame("Frame")
pcall(saver.RegisterEvent, saver, "PLAYER_LOGOUT") -- pcall: the test mock doesn't list this event
saver:SetScript("OnEvent", function()
  if TCF.db and TCF.charKey then saveCharProgress(TCF.db) end
end)
local saveAcc = 0
saver:SetScript("OnUpdate", function(_, elapsed)
  saveAcc = saveAcc + elapsed
  if saveAcc < 10 then return end
  saveAcc = 0
  if TCF.db and TCF.charKey then saveCharProgress(TCF.db) end
end)

-- what a counter quest has done since it was offered (not capped at its goal)
local function rawProgress(self, quest)
  if not COUNTERS[quest.counter] then return 0 end
  local v = COUNTERS[quest.counter](self.db)
  local n = (PER_CHAR[quest.counter] and quest.char) and charProgress(quest, v) or (v - (tonumber(quest.base) or v))
  return max(0, n)
end

function TCF:QuestProgress(quest)
  if not COUNTERS[quest.counter] then return 0 end   -- a counter that is gone (see replaceGone)
  local dv = delivery(self, quest)
  if dv then return math.min(quest.goal, max(0, dv.progress(self, quest))) end
  return math.min(quest.goal, rawProgress(self, quest))
end

-- (1.9.1) a weekly counter that counts at most cap on one server day: db.stats[key] grows by add, and
-- key .. "Today" holds what the server day key .. "Day" has counted (only a later server day starts it over,
-- TCF.FaireNewDay). check: read the day now (else the caller reads it now and then).
local function dayCapped(st, key, add, cap, check)
  local dayK, todayK = key .. "Day", key .. "Today"
  if check or type(st[dayK]) ~= "string" then
    local d
    if TCF.FaireNewDay then d = TCF.FaireNewDay(st[dayK])
    elseif st[dayK] ~= date("%Y%m%d") then d = date("%Y%m%d") end
    if d then st[dayK], st[todayK] = d, 0 end
  end
  local today = max(0, tonumber(st[todayK]) or 0)
  cap = cap or math.huge
  if today >= cap then return end
  add = math.min(add, cap - today)
  st[todayK] = today + add
  st[key] = (tonumber(st[key]) or 0) + add
end

-- (1.9.1) Adventurer's Week's counter (advWeek): the fight time of the cat you play, at most
-- TCF.ADV_WEEK_DAY_CAP on one server day (advWeekToday, on the day advWeekDay). The day is read at most every
-- 30 seconds of fighting.
local advDayCheck = 0
function TCF:QuestAdvWeekTick(dt)
  local st = self.db and self.db.stats
  if type(st) ~= "table" or not dt or dt <= 0 then return end
  advDayCheck = advDayCheck - dt
  local check = advDayCheck <= 0
  if check then advDayCheck = 30 end
  dayCapped(st, "advWeek", dt, TCF.ADV_WEEK_DAY_CAP, check)
end
-- (1.9.1) Master Artisan's counter (ordersWeek): a work order filled by any cat (ProfDepth.lua TCF:FillOrder),
-- at most TCF.ORDERS_WEEK_DAY_CAP on one server day (ordersWeekToday, on the day ordersWeekDay)
function TCF:QuestOrderTick()
  local st = self.db and self.db.stats
  if type(st) ~= "table" then return end
  dayCapped(st, "ordersWeek", 1, TCF.ORDERS_WEEK_DAY_CAP, true)
end

-- (1.9.1) is this a weekly with tiers?
function TCF.QuestTiered(quest)
  return type(quest) == "table" and type(quest.goals) == "table" and #quest.goals > 0 or false
end
-- (1.9.1) where a tiered weekly stands: n tiers, done (claimed), ready (reached, not claimed yet), work (the
-- tier it works on, n when all are done), prog and goal of that tier as the row shows them ("61,240 / 100,000",
-- counted from the start of the week; a delivery: the lines of this crate packed), and bar (0 to n: each tier a
-- third of the bar, so tier 1 shows even when tier 3 is five times bigger)
function TCF:WeeklyTierState(quest)
  if not TCF.QuestTiered(quest) then return nil end
  local goals, n = quest.goals, #quest.goals
  local done = math.min(n, max(0, floor(tonumber(quest.tiersDone) or 0)))
  local st = { n = n, done = done, ready = 0 }
  local dv = delivery(self, quest)
  if dv then
    local p = COUNTERS[quest.counter] and math.min(quest.goal, max(0, dv.progress(self, quest))) or 0
    local full = done < n and p >= quest.goal
    st.ready = full and 1 or 0
    st.work = math.min(n, done + 1)
    st.prog, st.goal = done >= n and quest.goal or p, quest.goal
    st.bar = done >= n and n or done + (quest.goal > 0 and p / quest.goal or 0)
    return st
  end
  local raw = math.min(goals[n], rawProgress(self, quest))
  local reached = 0
  for k = 1, n do if raw >= goals[k] then reached = k end end
  st.ready = max(0, reached - done)
  st.work = math.min(n, max(done, reached) + 1)
  st.prog, st.goal = raw, goals[st.work]
  local bar = 0
  for k = 1, n do
    local lo, hi = k > 1 and goals[k - 1] or 0, goals[k]
    if k <= done or raw >= hi then bar = bar + 1
    elseif raw > lo and hi > lo then bar = bar + (raw - lo) / (hi - lo) end
  end
  st.bar = max(bar, done)
  return st
end

-- (1.8.0) a quest's Prize Tickets: its own, or 8 for a daily quest saved with a Cat Treat Pouch
function TCF.QuestTickets(quest)
  if type(quest) ~= "table" then return nil end
  local n = tonumber(quest.tickets)
  if n and n > 0 then return math.floor(n) end
  if quest.key == "pouch" and TCF.FAIRE then return TCF.FAIRE.SOURCES.quest.n end
  return nil
end

-- quiet (1.8.0, the payout at the reset): no chat line, celebration, sound or refresh; the caller says
-- what was paid. Returns true when the quest was claimed.
-- (1.9.1) claims every tier of a tiered weekly that is reached (a delivery: hands this crate over, one tier),
-- paying each tier's TapCoins, Prize Tickets and chest; the quest moves on to its next tier, or is done
local function claimTiers(self, quest, quiet)
  local n = #quest.goals
  local done = math.min(n, max(0, floor(tonumber(quest.tiersDone) or 0)))
  if done >= n then quest.claimed = true; return end
  local dv = delivery(self, quest)
  local upto
  if dv then
    -- the payout at the reset never takes goods on its own
    if quiet or self:QuestProgress(quest) < quest.goal or not dv.take(self, quest) then return end
    upto = done + 1
  else
    local raw = rawProgress(self, quest)
    upto = done
    while upto < n and raw >= quest.goals[upto + 1] do upto = upto + 1 end
    if upto == done then return end
  end
  local coins, tickets, chests = 0, 0, {}
  for k = done + 1, upto do
    local pay = type(quest.pay) == "table" and quest.pay[k] or TCF.WEEKLY_TIERS[k] or {}
    coins = coins + (tonumber(pay.coins) or 0)
    tickets = tickets + (tonumber(pay.tickets) or 0)
    if pay.chest and TCF.CHEST_BY_KEY[pay.chest] then chests[#chests + 1] = pay.chest end
  end
  quest.tiersDone = upto
  quest.tier = math.min(n, upto + 1)
  if upto >= n then quest.claimed = true end
  self:AddCoins(coins)
  local extra = ""
  if tickets > 0 and self.AddTickets then
    self:AddTickets(tickets, "weekly")
    extra = ", " .. (TCF.FaireTicketsWord and TCF.FaireTicketsWord(tickets) or (tickets .. " Prize Tickets"))
  end
  for _, key in ipairs(chests) do extra = extra .. ", " .. TCF.WithArticle(TCF.CHEST_BY_KEY[key].name) end
  if done == 0 then self.db.stats.questsDone = (self.db.stats.questsDone or 0) + 1 end
  if not quiet then
    local which = upto > done + 1 and string.format("tiers %d to %d of %d", done + 1, upto, n) or string.format("tier %d of %d", upto, n)
    self:Print(string.format("|cffffd100%s|r, %s. +%s TapCoins%s.", quest.name, which, TCF.Commas(coins), extra), true)
    if self.cat then self.cat:Celebrate(quest.name, 1, 0.82, 0.1, upto >= n and "Weekly quest complete" or "Weekly tier reached") end
    self:PlaySound("ach")
  end
  for _, key in ipairs(chests) do self:AwardChest(key, quest.name) end
  -- the Quest-Giver Cat roll: once a week, with the first tier, as a 1.9.0 weekly rolled it once
  if done == 0 and self.RollSkinSource then
    self:RollSkinSource("quest", function(g) return g.quest == "weekly" end, "Weekly quest reward (" .. quest.name .. ")", true)
  end
  if not quest.claimed and dv then quest.deliver = nil; dv.setup(self, quest) end   -- the next crate
  setTier(quest)   -- (all done: it stays on its last tier)
  self:MarkDirty()
  if not quiet then self:RefreshAll() end
  return true
end

function TCF:ClaimQuest(quest, quiet)
  if quest.claimed or self:QuestProgress(quest) < quest.goal then return end
  if TCF.QuestTiered(quest) then return claimTiers(self, quest, quiet) end
  -- (1.9.0) a delivery hands its goods over now; the payout at the reset never takes goods on its own
  local dv = delivery(self, quest)
  if dv and (quiet or not dv.take(self, quest)) then return end
  quest.claimed = true
  self:AddCoins(quest.reward)
  local extra = ""
  local tickets = TCF.QuestTickets(quest)
  local chest = quest.key ~= "pouch" and quest.key and TCF.CHEST_BY_KEY[quest.key]
  if tickets and self.AddTickets then
    self:AddTickets(tickets, quest.kind == "weekly" and "weekly" or "quest")
    extra = " and " .. (TCF.FaireTicketsWord and TCF.FaireTicketsWord(tickets) or (tickets .. " Prize Tickets"))
  end
  if chest then extra = extra .. " and " .. TCF.WithArticle(chest.name) end
  self.db.stats.questsDone = (self.db.stats.questsDone or 0) + 1
  if not quiet then
    self:Print(string.format("Quest complete: |cffffd100%s|r. +%s TapCoins%s.", quest.name, TCF.Commas(quest.reward), extra), true)
    if self.cat then self.cat:Celebrate(quest.name, 1, 0.82, 0.1, "Quest complete") end
    self:PlaySound("ach")
  end
  if chest then self:AwardChest(quest.key, quest.name) end
  -- a few skins are rare quest rewards (quests rolled before this have no kind saved)
  local kind = quest.kind
  if not kind then
    kind = "daily"
    for _, w in ipairs(self.db.quests and self.db.quests.weekly or {}) do if w == quest then kind = "weekly" end end
  end
  if self.RollSkinSource then
    self:RollSkinSource("quest", function(g) return g.quest == kind end,
      (kind == "weekly" and "Weekly" or "Daily") .. " quest reward (" .. quest.name .. ")", true)
  end
  -- (1.8.0) all three bounties of the day claimed: Silas's Purse (FaireBounties.lua)
  if kind == "daily" and not quiet and self.FairePurseCheck then self:FairePurseCheck() end
  self:MarkDirty()
  if not quiet then self:RefreshAll() end
  return true
end

-- quests that are finished but not yet claimed
function TCF:QuestsReady()
  self:EnsureQuests()
  local n = 0
  for _, list in ipairs({ self.db.quests.daily, self.db.quests.weekly }) do
    for _, q in ipairs(list) do if not q.claimed and self:QuestProgress(q) >= q.goal then n = n + 1 end end
  end
  return n
end

---------------------------------------------------------------- test boosts (TestTools.lua, test mode only)
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  -- (1.9.0) this week's weekly quest is finished (the first choice is picked first when none is)
  R("Quests", "weeklydone", "Finish the weekly quest", function(self)
    self:EnsureQuests()
    local q = self.db.quests
    if not q.weekly[1] then
      local first = self:WeeklyChoices()[1]
      if not (first and self:PickWeekly(first[1])) then return false end
    end
    local quest = q.weekly[1]
    if quest.claimed or not COUNTERS[quest.counter] then return false end
    -- a delivery (the mine's Claim Foreman) is finished by holding its goods: the cat you play gets them
    -- (one crate: claim it, and the boost again for the next tier's)
    local dv = delivery(self, quest)
    if dv then
      if not dv.fill then return false end
      dv.fill(self, quest)
      return self:QuestProgress(quest) >= quest.goal
    end
    -- (1.9.1) a tiered weekly: every tier reached
    local goal = TCF.QuestTiered(quest) and quest.goals[#quest.goals] or quest.goal
    quest.base = COUNTERS[quest.counter](self.db) - goal
    quest.char, quest.others = nil, nil
  end, { all = true })
  -- (1.9.1) this week's weekly quest reaches its next tier (a delivery: the goods for this crate)
  R("Quests", "weeklytier", "Weekly: next tier", function(self)
    self:EnsureQuests()
    local q = self.db.quests
    if not q.weekly[1] then
      local first = self:WeeklyChoices()[1]
      if not (first and self:PickWeekly(first[1])) then return false end
    end
    local quest = q.weekly[1]
    if quest.claimed or not COUNTERS[quest.counter] or not TCF.QuestTiered(quest) then return false end
    local dv = delivery(self, quest)
    if dv then
      if not dv.fill then return false end
      dv.fill(self, quest)
      return self:QuestProgress(quest) >= quest.goal
    end
    local st = self:WeeklyTierState(quest)
    local k = math.min(st.n, st.done + st.ready + 1)
    quest.base = COUNTERS[quest.counter](self.db) - quest.goals[k]
    quest.char, quest.others = nil, nil
  end)
  -- (1.9.1) the hours Adventurer's Week and the orders Master Artisan can still count today start over
  -- (their daily caps)
  R("Quests", "advweekday", "Weekly: fresh day for hours and orders", function(self)
    self.db.stats.advWeekToday, self.db.stats.ordersWeekToday = 0, 0
  end)
  -- (1.9.0) this week's pick is taken back, so the picker shows again
  R("Quests", "weeklyrepick", "Pick the weekly again", function(self)
    self:EnsureQuests()
    if not self.db.quests.weekly[1] then return false end
    self.db.quests.weekly = {}
  end)
end

-- (1.9.1) the day caps of Adventurer's Week and Master Artisan start over with "New day"
if TCF.RegisterTestDayReset then
  TCF.RegisterTestDayReset("advweek", function(self)
    if self.db and self.db.stats then self.db.stats.advWeekToday, self.db.stats.ordersWeekToday = 0, 0 end
  end)
end
