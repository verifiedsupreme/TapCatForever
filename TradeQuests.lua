-- TapCatForever: Trade Quests (1.7.17). The professions on the quest board: counters for work orders,
-- crafts, fish, herbs, glints, dishes and bandages (Quests.lua's COUNTERS), daily quests for each and a
-- weekly "Master Artisan". A profession quest is only offered when one of the account's cats has that
-- trade (TCF:QuestCounterOpen, asked by TCF:EnsureQuests), so nobody gets a quest they can't do.
-- The counters only count what a player does by hand (the sous-chef's dishes, the gardener's harvests and
-- auto fishing's and Pip's catches don't), so a quest is something to do, not something that fills by itself.
-- Bandages are the one exception, on purpose: the cat uses them by itself when hurt in an Adventure fight
-- (FirstAid.lua, TCF:UseBandage), so Field Medic counts those while the game is open (never offline).
-- The Weekly Commissions are Commissions.lua.
local ADDON, TCF = ...

local COUNTERS = TCF.QUEST_COUNTERS

local function stat(db, key) return tonumber(db.stats and db.stats[key]) or 0 end

-- work orders filled by every cat (ProfDepth.lua keeps each cat's count in its trade's depth.filled)
COUNTERS.ordersFilled = function(db)
  local n = 0
  for _, cd in pairs(db.classData or {}) do
    local d = type(cd) == "table" and type(cd.trade) == "table" and cd.trade.depth
    if type(d) == "table" then n = n + (tonumber(d.filled) or 0) end
  end
  return n
end
-- (1.9.1) Master Artisan's: the same work orders, at most TCF.ORDERS_WEEK_DAY_CAP a server day (Quests.lua
-- TCF:QuestOrderTick, from TCF:FillOrder)
COUNTERS.ordersWeek = function(db) return stat(db, "ordersWeek") end
COUNTERS.crafted        = function(db) return stat(db, "crafted") end         -- Professions.lua TCF:Craft
COUNTERS.fishCaught     = function(db) return stat(db, "fishCaught") end      -- Fishing.lua, reeled in by hand
COUNTERS.herbsHarvested = function(db) return stat(db, "herbsHarvested") end  -- Herbalism.lua, plots picked by hand
COUNTERS.glints         = function(db) return stat(db, "glints") end          -- Workshop.lua, glints clicked
COUNTERS.dishesCooked   = function(db) return stat(db, "dishesCooked") end    -- Cooking.lua, cooked by hand
COUNTERS.bandagesUsed   = function(db) return stat(db, "bandagesUsed") end    -- FirstAid.lua, used in Adventure

-- name, description (%s = goal), counter, goals, coin reward per goal step, icon (same pay as the others)
local DAILY = {
  { "Rush Order",       "Fill %s work order(s) for your guild.",        "ordersFilled",   { 1, 2, 3 },  { 30, 50, 70 }, "INV_Scroll_03" },
  { "Busy Paws",        "Craft %s item(s) in any profession.",          "crafted",        { 3, 6, 10 }, { 25, 40, 60 }, "Trade_BlackSmithing" },
  { "Glint Hunter",     "Click %s glint(s) while gathering by hand.",   "glints",         { 5, 10 },    { 25, 45 },     "Spell_Holy_MagicalSentry" },
  { "Green Paws",       "Harvest %s garden plot(s) by hand.",           "herbsHarvested", { 10, 20 },   { 30, 50 },     "Trade_Herbalism" },
  { "Catch of the Day", "Reel in %s fish by hand.",                     "fishCaught",     { 10, 15 },   { 30, 50 },     "Trade_Fishing" },
  { "Kitchen Duty",     "Cook %s dish(es) by hand.",                    "dishesCooked",   { 5, 10 },    { 25, 45 },     "INV_Misc_Food_15" },
  { "Field Medic",      "Use %s bandage(s) in Adventure.",              "bandagesUsed",   { 15, 30 },   { 30, 50 },     "INV_Misc_Bandage_15" },
}
-- (1.9.0) a weekly's pay is the weekly tiers' (Quests.lua TCF.WEEKLY_TIERS), so its reward column is nil
-- (1.9.1) three tiers: 20 / 40 / 75 work orders (1.9.0: 15), counted on ordersWeek: at most 12 a server day, since
-- every crafting cat has its own board (3 orders, more with Guild Ties, a filled one back in 15 minutes) and a
-- full bank could otherwise fill tier 1 in one sitting. The materials are what take the time: about 5 orders a
-- play day reach tier 1 in 4 days, 7 a day tier 2 in 6, and tier 3 is 11 or 12 a day all week, two cats' boards.
local WEEKLY = {
  { "Master Artisan",   "Fill %s work orders this week.",               "ordersWeek",     { 20, 40, 75 }, nil,          "INV_Hammer_20" },
}
for _, t in ipairs(DAILY) do table.insert(TCF.QUEST_TEMPLATES.daily, t) end
for _, t in ipairs(WEEKLY) do table.insert(TCF.QUEST_TEMPLATES.weekly, t) end
TCF.TRADE_QUEST_DAILY, TCF.TRADE_QUEST_WEEKLY = DAILY, WEEKLY
if TCF.WEEKLY_EFFORT then TCF.WEEKLY_EFFORT["Master Artisan"] = "tier 1 is about 5 orders on 4 days" end

-- does any of the account's cats pass test(self, class)? (with every profession call on that cat)
local function anyCat(self, test)
  if not (self.db and self.TradeClasses and self.WithTradeClass) then return false end
  for _, cl in ipairs(TCF.TradeClasses(self)) do
    local ok, yes = pcall(self.WithTradeClass, self, cl, test)
    if ok and yes then return true end
  end
  return false
end
local function learned(key) return function(self) return self:ProfUnlocked(key) end end
local function ownsSpot(self)
  local s = self:ProfState()
  for _, op in ipairs(s.ops and s.ops[self:MainProf()] or {}) do if (op.n or 0) > 0 then return true end end
  return false
end

-- which profession counters can be quests right now (nil: always)
TCF.QUEST_COUNTER_OPEN = {
  ordersFilled   = function(self) return anyCat(self, function() return true end) end,
  -- (1.9.1) Master Artisan's day-capped count: open when work orders are
  ordersWeek     = function(self) local f = TCF.QUEST_COUNTER_OPEN.ordersFilled; return not f or f(self) end,
  glints         = function(self) return anyCat(self, ownsSpot) end,
  herbsHarvested = function(self) return anyCat(self, learned("herbalism")) end,
  fishCaught     = function(self) return anyCat(self, learned("fishing")) end,
  dishesCooked   = function(self) return anyCat(self, learned("cooking")) end,
  bandagesUsed   = function(self) return anyCat(self, learned("firstaid")) end,
}
function TCF:QuestCounterOpen(counter)
  local f = TCF.QUEST_COUNTER_OPEN[counter]
  if not f then return true end
  local ok, yes = pcall(f, self)
  return ok and yes and true or false
end

---------------------------------------------------------------- test boosts (TestTools.lua, test mode only)
-- the profession counters (the quests that count what a cat does in its trade)
local TRADE_COUNTER = {}
for _, t in ipairs(DAILY) do TRADE_COUNTER[t[3]] = true end
for _, t in ipairs(WEEKLY) do TRADE_COUNTER[t[3]] = true end
TCF.TRADE_QUEST_COUNTERS = TRADE_COUNTER

-- a quest from a template, as Quests.lua rolls them (its counter starts from now)
local function testQuest(self, tpl, tier, kind)
  tier = math.min(tier, #tpl[4])
  return { name = tpl[1], desc = string.format(tpl[2], TCF.Commas(tpl[4][tier])), counter = tpl[3],
    goal = tpl[4][tier], reward = tpl[5][tier], icon = tpl[6], base = COUNTERS[tpl[3]](self.db), claimed = false,
    key = kind == "weekly" and "strong" or "pouch", kind = kind }
end

if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  -- today's daily quests become trade quests (up to three your cats can do), and this week's weekly
  -- quest becomes Master Artisan (unless a tier of it is claimed), so each one can be tried straight away
  R("Trade Quests", "tqboard", "Trade quests up", function(self)
    if not self.EnsureQuests then return false end
    self:EnsureQuests()
    local q = self.db.quests
    local pool = {}
    for _, t in ipairs(DAILY) do if self:QuestCounterOpen(t[3]) then pool[#pool + 1] = t end end
    if #pool == 0 then return false end
    q.daily = {}
    for n = 1, math.min(3, #pool) do
      local tpl = table.remove(pool, math.random(#pool))
      q.daily[n] = testQuest(self, tpl, 1, "daily")
    end
    local w = q.weekly[1]
    if not (type(w) == "table" and (w.claimed or (tonumber(w.tiersDone) or 0) > 0)) then q.weekly = { TCF.QuestMakeWeekly(WEEKLY[1], self.db) } end
    return true
  end)
  -- every open trade quest (daily and weekly) is done and ready to claim
  R("Trade Quests", "tqdone", "Trade quests done", function(self)
    if not self.EnsureQuests then return false end
    self:EnsureQuests()
    local q, n = self.db.quests, 0
    for _, list in ipairs({ q.daily or {}, q.weekly or {} }) do
      for _, quest in ipairs(list) do
        if type(quest) == "table" and not quest.claimed and TRADE_COUNTER[quest.counter] and COUNTERS[quest.counter] then
          quest.base = COUNTERS[quest.counter](self.db) - (tonumber(quest.goal) or 0)
          quest.char, quest.others = nil, nil
          n = n + 1
        end
      end
    end
    return n > 0
  end, { all = true })
end
