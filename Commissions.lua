-- TapCatForever: the Weekly Commissions (1.7.17). Every Tuesday (the weekly quests' reset,
-- TCF.QuestWeekKey) the Guildhall posts up to three commissions, one per tier the account has reached:
--   Journeyman (a cat has reached the third spot), Master (the sixth spot) and Grand (the seventh spot,
--   the ones that open with Renown 100). A tier reached later in the week is posted then.
-- Reach is what a cat has opened for good (TCF:CommissionReach): selling the business doesn't lower it.
-- Each needs three parts: ore from a Mining cat, leather from a Skinning cat and cloth from a Tailoring cat.
-- A cat can only hand in its own materials (TCF:WithTradeClass, its own s.mats), so the account's cats work
-- together. A part also costs a shipping fee of about ten minutes of that cat's Trade Gold income, and pays
-- that cat guild reputation and Renown points on the spot. A cat of another family can still bring a part
-- by hiring a courier: TapCoins, and three times the materials of the same tiers from its own family. A
-- courier pays the reputation but no Renown points (only a cat of the part's own family earns those), so
-- TapCoins never buy Renown shop perks.
-- Master and Grand commissions also take an optional crate of provisions (dishes, bandages, potions) for an
-- extra Seal and a quarter more TapCoins. (1.9.0) Every tier can also take an optional Building materials
-- part (Cut Stone, Bricks, Glass and the tier's bars from the mine camp, MineTrade.lua) for the same again.
-- When the three parts are in, the account claims the reward: TapCoins, a chest, Commission Seals and (1.8.0,
-- FaireTies.lua) 20 / 40 / 60 Prize Tickets by tier. Seals
-- buy the Grand Artisan title and three companion cats found nowhere else (TCF.COMMISSION_SHOP).
-- Amounts grow with the best Renown of the family's cats (and never ask less than half an hour of that
-- family's best spot), so they stay worth doing late in the game. Everything here is per account
-- (db.commissions): one board a week, however many cats or characters.
local ADDON, TCF = ...
local floor, min, max, random = math.floor, math.min, math.max, math.random

TCF.COMMISSION_SEAL_ICON = "Spell_Holy_SealOfWisdom"
TCF.COMMISSION_ICON = "INV_Scroll_03"
TCF.COMMISSION_SHIP_SECONDS = 600       -- the shipping fee: ten minutes of the giving cat's Trade Gold income
TCF.COMMISSION_SHIP_MIN = 1000          -- ... and never less than this
TCF.COMMISSION_COURIER_MULT = 3         -- a courier needs three times the materials
TCF.COMMISSION_FLOOR_SECONDS = 1800     -- a part never asks less than half an hour of the family's best spot
TCF.COMMISSION_RENOWN_CAP = 900         -- Renown past this doesn't grow the amounts any more (x10)
TCF.COMMISSION_PROV_BONUS = 0.25        -- provisions: a quarter more TapCoins and one more Seal

-- reach: the account's furthest open spot that posts this tier (TCF:CommissionReach). Every commission of a
-- tier asks only for spots within reach (Darkshire, the Journeyman one at spot 3, is the first).
TCF.COMMISSION_TIERS = {
-- (1.9.0: coins 450 / 1,050 / 2,250, was 300 / 700 / 1,500; couriers 1,125 / 1,875 / 3,000, was 750 / 1,250 / 2,000,
-- so a courier still costs more than the base commission pays. With both optional parts in, provisions and the
-- mine's building materials, a Grand Commission pays 3,375, more than one courier; it is claimed once a week
-- and the lead decides whether the Grand courier goes up, notes/1.9.0/mine.md "Needs your OK")
  { key = "journeyman", name = "Journeyman Commission", reach = 3, coins = 450,  chest = "strong", seals = 1, rep = 150,  rp = 2,  courier = 1125 },
  { key = "master",     name = "Master Commission",     reach = 6, coins = 1050, chest = "heroic", seals = 2, rep = 400,  rp = 6,  courier = 1875,
    prov = { dish = 40, bandage = 40, potion = 8 } },
  { key = "grand",      name = "Grand Commission",      reach = 7, coins = 2250, chest = "raid",   seals = 3, rep = 1000, rp = 15, courier = 3000,
    prov = { dish = 150, bandage = 100, potion = 20 } },
}

-- the commissions: each family's part is { mats = { { spot tier, amount }, ... }, rare = n, daily = n }
-- (rare: any rare finds of that family; daily: any daily materials of that family's craft)
local function same(mats, rare, daily)
  local p = { mats = mats, rare = rare, daily = daily }
  return { mining = p, skinning = p, cloth = p }
end
TCF.COMMISSIONS = {
  -- Journeyman: the first four spots
  { tier = 1, name = "Stormwind Harbor Repairs", icon = "INV_Misc_Gear_01",
    desc = "The docks need nails, straps and sailcloth before the next ship comes in.",
    parts = same({ { 3, 150 }, { 4, 80 } }) },
  { tier = 1, name = "Crossroads Caravan", icon = "INV_Box_01",
    desc = "A caravan bound for the Barrens needs fittings, harness and canvas.",
    parts = same({ { 2, 250 }, { 4, 60 } }) },
  { tier = 1, name = "Darkshire Night Watch", icon = "INV_Misc_Book_06",
    desc = "The Night Watch wants lantern hooks, boots and warm cloaks for the long nights.",
    parts = same({ { 1, 400 }, { 3, 120 } }) },
  -- Master: spots five and six, and a rare find or two
  { tier = 2, name = "Everlook Trading Post", icon = "INV_Box_02",
    desc = "Everlook's goblins are rebuilding the trading post, and they pay well for quality.",
    parts = same({ { 4, 300 }, { 5, 150 } }, 1) },
  { tier = 2, name = "Thorium Point Outpost", icon = "INV_Hammer_09",
    desc = "The Thorium Brotherhood's outpost needs a new forge, bellows and awnings.",
    parts = same({ { 5, 200 }, { 6, 60 } }, 1) },
  { tier = 2, name = "Light's Hope Barricade", icon = "Spell_Holy_SealOfSalvation",
    desc = "The Argent Dawn is holding the line in the Plaguelands and needs a barricade built fast.",
    parts = same({ { 5, 150 }, { 6, 80 } }, 2) },
  -- Grand: the spots that open with Renown, rare finds and daily materials
  { tier = 3, name = "Thorium Brotherhood Siege Engine", icon = "INV_Ingot_Eternium",
    desc = "A siege engine for the assault on Blackrock. It needs the rarest goods of all three guilds.",
    parts = {
      mining   = { mats = { { 7, 40 }, { 9, 25 } }, rare = 2 },
      skinning = { mats = { { 8, 30 }, { 7, 25 } }, daily = 3 },
      cloth    = { mats = { { 7, 20 }, { 8, 30 }, { 9, 40 } } },
    } },
  { tier = 3, name = "Argent Dawn War Wagon", icon = "INV_Box_04",
    desc = "A war wagon to carry supplies to Light's Hope Chapel, built to last.",
    parts = {
      mining   = { mats = { { 6, 120 }, { 7, 50 } }, daily = 2 },
      skinning = { mats = { { 6, 120 }, { 7, 50 } }, rare = 1 },
      cloth    = { mats = { { 6, 100 }, { 7, 60 } }, daily = 2 },
    } },
  { tier = 3, name = "Cenarion Hold Ward Pylons", icon = "INV_Misc_Rune_06",
    desc = "Cenarion Hold is raising ward pylons against the silithid. Every guild has a share.",
    parts = {
      mining   = { mats = { { 8, 40 }, { 7, 30 } }, rare = 1, daily = 1 },
      skinning = { mats = { { 8, 40 }, { 7, 30 } }, rare = 1, daily = 1 },
      cloth    = { mats = { { 8, 40 }, { 7, 30 } }, rare = 1, daily = 1 },
    } },
}
for i, c in ipairs(TCF.COMMISSIONS) do
  c.index = i
  local top = 0
  for _, p in pairs(c.parts) do for _, m in ipairs(p.mats) do top = max(top, m[1]) end end
  c.top = top   -- the furthest spot it asks for
end

-- the Seal shop: the title and three companions found nowhere else
TCF.COMMISSION_SHOP = {
  { key = "title",        kind = "title", seals = 10, title = "Grand Artisan", icon = "INV_Shirt_GuildTabard_01",
    name = "Title: Grand Artisan", desc = "A title for an account whose cats build great things together." },
  { key = "commprowler",  kind = "companion", seals = 12, icon = "Ability_Druid_CatForm" },
  { key = "commforge",    kind = "companion", seals = 20, icon = "Ability_Mount_WhiteTiger" },
  { key = "commwarsaber", kind = "companion", seals = 30, icon = "Ability_Mount_WhiteTiger" },
}
TCF.COMMISSION_SHOP_BY_KEY = {}
for _, e in ipairs(TCF.COMMISSION_SHOP) do TCF.COMMISSION_SHOP_BY_KEY[e.key] = e end

-- the commission companions: bought with Seals only (price 0, no Adventure tier). Each display is a cat in
-- WoW: Forever's own data (tools/forever_cat_displays.txt) with a look no other companion has.
local COMPANIONS = {
  { "commprowler",  "Lodge Prowler",           145380, 3, "An old-style prowler that walks the Hide and Hunt Lodge's grounds." },
  { "commforge",    "Forge-Tempered Saber",    15290,  4, "Armored at the Thorium Brotherhood's forge, for a job well done." },
  { "commwarsaber", "Guildmaster's War Saber", 14332,  5, "The Guildhall's own war cat, given only to its finest artisans." },
}
if TCF.COMPANIONS and TCF.COMPANION_BY_KEY then
  for _, c in ipairs(COMPANIONS) do
    if not TCF.COMPANION_BY_KEY[c[1]] then
      local e = { key = c[1], name = c[2], display = c[3], price = 0, rarity = c[4], desc = c[5],
        seals = TCF.COMMISSION_SHOP_BY_KEY[c[1]].seals, index = #TCF.COMPANIONS + 1 }
      TCF.COMPANIONS[#TCF.COMPANIONS + 1] = e
      TCF.COMPANION_BY_KEY[e.key] = e
    end
  end
end
for _, e in ipairs(TCF.COMMISSION_SHOP) do
  local c = e.kind == "companion" and TCF.COMPANION_BY_KEY and TCF.COMPANION_BY_KEY[e.key]
  if c then e.name, e.desc = "Companion: " .. c.name, c.desc end
end

---------------------------------------------------------------- helpers
local FAMS = TCF.FAMILY_KEYS
local function famName(f) local F = TCF.FAMILIES[f]; return F and F.name or f end
TCF.COMMISSION_PART_NAMES = { mining = "Ore", skinning = "Leather", cloth = "Cloth" }

-- round a big amount to two figures (1,234 -> 1,200)
local function tidy(n)
  n = floor(n + 0.5)
  if n < 100 then return max(1, n) end
  local p = 10 ^ (floor(math.log10(n)) - 1)
  return floor(n / p + 0.5) * p
end

-- the account's cats with a trade, by family
local function catsOf(self, fam)
  local out = {}
  for _, cl in ipairs(TCF.TradeClasses(self)) do
    if not fam or self:MainProf(cl) == fam then out[#out + 1] = cl end
  end
  return out
end
TCF.CommissionCats = catsOf

-- rare finds and daily materials of a family (the pools a part can ask for)
local POOLS = {}
local function rarePool(fam)
  local key = "rare:" .. fam
  if not POOLS[key] then
    local t = {}
    for _, r in ipairs(TCF.RARE_FINDS and TCF.RARE_FINDS[fam] or {}) do t[#t + 1] = r.key end
    POOLS[key] = t
  end
  return POOLS[key]
end
local function dailyPool(fam)
  local key = "daily:" .. fam
  if not POOLS[key] then
    local t = {}
    local F = TCF.FAMILIES[fam]
    for _, sp in ipairs(F and TCF.SPECS and TCF.SPECS[F.craft] or {}) do t[#t + 1] = sp.daily end
    POOLS[key] = t
  end
  return POOLS[key]
end
local function provPool(kind)
  local key = "prov:" .. kind
  if not POOLS[key] then
    local t = {}
    local list = (kind == "dish" and TCF.COOK_RECIPES) or (kind == "bandage" and TCF.BANDAGES) or (kind == "potion" and TCF.POTIONS) or {}
    for _, r in ipairs(list) do t[#t + 1] = r[1] end
    POOLS[key] = t
  end
  return POOLS[key]
end
TCF.COMMISSION_PROV_NAMES = { dish = "dishes", bandage = "bandages", potion = "potions" }
TCF.COMMISSION_PROV_ICONS = { dish = "INV_Misc_Food_15", bandage = "INV_Misc_Bandage_15", potion = "INV_Potion_15" }

-- the furthest spot this cat has opened for good (its own family's spots). The ladder (SpotUnlocked) only
-- looks at the spots it owns now, and selling the business sets those back to none, so the best it ever
-- reached is remembered (s.commReach, also saved by TCF:PrestigeTrade just before a sale), and a later
-- spot that ever opened (s.spotsOpen, spots 7 to 9) counts too.
local function catReach(me)
  local s = me:ProfState()
  local f, top = me:MainProf(), 1
  for i = 1, me:SpotCount() do if me:SpotUnlocked(f, i) then top = i end end
  if type(s.spotsOpen) == "table" then
    for i, open in pairs(s.spotsOpen) do
      if open and type(i) == "number" and i <= me:SpotCount() then top = max(top, i) end
    end
  end
  top = max(top, tonumber(s.commReach) or 0)
  -- (the test tools can force every spot open for a while: that isn't remembered)
  local forced = me.TestForced and me:TestForced("spots")
  if forced == nil then s.commReach = top end
  return top
end
function TCF:CommissionRemember() return catReach(self) end

-- the furthest spot open on any of the account's cats
function TCF:CommissionReach()
  local best = 1
  for _, cl in ipairs(catsOf(self)) do
    local ok, r = pcall(self.WithTradeClass, self, cl, catReach)
    if ok and r then best = max(best, r) end
  end
  return best
end

-- how much a part asks for: grows with the family's best Renown, and at least half an hour of that
-- family's best spot of that tier; never more than three quarters of the bag's stack
local function familyScale(self, fam)
  local cats = catsOf(self, fam)
  if #cats == 0 then cats = catsOf(self) end
  local renown, perSec = 0, {}
  for _, cl in ipairs(cats) do
    pcall(self.WithTradeClass, self, cl, function(me)
      local s = me:ProfState()
      renown = max(renown, tonumber(s.renown) or 0)
      local f = me:MainProf()
      for i = 1, me:SpotCount() do
        local op = s.ops[f] and s.ops[f][i]
        if op and (op.n or 0) > 0 then
          local v = me:OpMatsPerCycle(f, i) / max(0.001, me:OpCycleTime(f, i))
          if v == v and v < 1e300 then perSec[i] = max(perSec[i] or 0, v) end
        end
      end
    end)
  end
  return 1 + 0.01 * min(TCF.COMMISSION_RENOWN_CAP, renown), perSec
end
local function bagShare(self)
  local cap = self.MatStackCap and self:MatStackCap() or math.huge
  if cap == math.huge then return math.huge end
  return max(10, floor(cap * 0.75 / 10) * 10)
end

local function rollOne(self, tpl, tierIdx)
  local cm = { tpl = tpl.index, tier = tierIdx, parts = {}, claimed = false }
  local cap = bagShare(self)
  for _, f in ipairs(FAMS) do
    local p = tpl.parts[f]
    local scale, perSec = familyScale(self, f)
    local mats = {}
    for _, m in ipairs(p.mats) do
      local n = max(m[2] * scale, (perSec[m[1]] or 0) * TCF.COMMISSION_FLOOR_SECONDS)
      mats[#mats + 1] = { m[1], min(cap, tidy(n)) }
    end
    cm.parts[f] = { mats = mats, rare = p.rare or 0, daily = p.daily or 0, done = false }
  end
  local T = TCF.COMMISSION_TIERS[tierIdx]
  if T.prov then
    cm.prov = {}
    for kind, n in pairs(T.prov) do cm.prov[kind] = { n = n, done = false } end
  end
  -- (1.9.0) the optional Building materials part, once the account's mine camp makes them (MineTrade.lua)
  if self.CommissionBuildFor then cm.build = self:CommissionBuildFor(tierIdx) end
  return cm
end

-- the commissions for a new week: one per tier the account has reached (skip: tiers already posted)
function TCF:RollCommissions(skip)
  local reach = self:CommissionReach()
  local list = {}
  for ti, T in ipairs(TCF.COMMISSION_TIERS) do
    if reach >= T.reach and not (skip and skip[ti]) then
      local pool = {}
      for _, c in ipairs(TCF.COMMISSIONS) do
        if c.tier == ti and c.top <= reach then pool[#pool + 1] = c end
      end
      -- (nothing within reach yet: the nearest one)
      if #pool == 0 then
        for _, c in ipairs(TCF.COMMISSIONS) do
          if c.tier == ti and (not pool[1] or c.top < pool[1].top) then pool[1] = c end
        end
      end
      if #pool > 0 then list[#list + 1] = rollOne(self, pool[random(#pool)], ti) end
    end
  end
  return list
end

-- account-wide state (nil-safe for older saves): this week's board, Seals, commissions done, Seal buys
function TCF:CommissionState()
  local db = self.db
  local c = db.commissions
  if type(c) ~= "table" then c = {}; db.commissions = c end
  c.seals = tonumber(c.seals) or 0
  c.sealsEver = tonumber(c.sealsEver) or c.seals
  c.done = tonumber(c.done) or 0
  c.bought = type(c.bought) == "table" and c.bought or {}
  if type(c.list) ~= "table" then c.list = {} end
  return c
end

-- this week's commissions (posted on the first look each week). noNew: don't look for a tier reached
-- since (the many small lookups while the board is open skip that; the board's own refresh does it)
function TCF:CommissionBoard(noNew)
  local c = self:CommissionState()
  -- (1.9.0) the realm's week on the server's clock, only forward; a board saved before 1.9.0 ("YYYYMMDD")
  -- keeps its week, so the patch doesn't post a new board halfway through one
  local wk = TCF.QuestWeekNew(c.week)
  if wk then
    c.week = wk
    c.list = self:RollCommissions()
  elseif type(c.week) ~= "number" then
    c.week = TCF.QuestWeekNum(c.week)
  end
  -- a commission whose template is gone (a later version changed the list) is dropped
  for i = #c.list, 1, -1 do
    local cm = c.list[i]
    if type(cm) ~= "table" or not TCF.COMMISSIONS[cm.tpl or 0] or type(cm.parts) ~= "table" then table.remove(c.list, i) end
  end
  -- (1.9.0) a commission posted before the mine camp could make its Building materials gets them now
  if not noNew and self.CommissionBuildAdd then
    for _, cm in ipairs(c.list) do self:CommissionBuildAdd(cm) end
  end
  -- a tier reached during the week is posted now (still one commission per tier a week)
  if not noNew and #c.list < #TCF.COMMISSION_TIERS then
    local have = {}
    for _, cm in ipairs(c.list) do have[tonumber(cm.tier) or 1] = true end
    for _, cm in ipairs(self:RollCommissions(have)) do
      local at = #c.list + 1
      for i, old in ipairs(c.list) do if (tonumber(old.tier) or 1) > cm.tier then at = i; break end end
      table.insert(c.list, at, cm)
    end
  end
  return c.list, c
end
function TCF:CommissionTemplate(cm) return TCF.COMMISSIONS[cm.tpl] end
function TCF:CommissionTier(cm) return TCF.COMMISSION_TIERS[cm.tier] or TCF.COMMISSION_TIERS[1] end
function TCF:CommissionSeals() return self:CommissionState().seals end

local function find(self, id)
  local list = self:CommissionBoard(true)
  local cm = list[id]
  return cm
end

---------------------------------------------------------------- what a part needs from a cat
-- giver: the class whose cat brings it. A cat of the part's family brings what the part asks; a cat of
-- another family is a courier: three times the same tiers of its own family, and the courier's TapCoins.
-- Returns a list of { key = mat key or nil, pool = list of keys or nil, n, name, icon, have } and whether
-- it is a courier.
function TCF:CommissionNeed(cm, fam, giver)
  local part = cm.parts[fam]
  if not part then return {}, false end
  giver = giver or self.db.class
  local gfam = self:MainProf(giver)
  local courier = gfam ~= fam
  local mult = courier and TCF.COMMISSION_COURIER_MULT or 1
  local out = {}
  local s = self:ProfState(giver)
  local cap = courier and self.MatStackCap and self:MatStackCap() or math.huge
  local F = TCF.FAMILIES[gfam]
  for _, m in ipairs(part.mats) do
    local op = F.ops[m[1]]
    if op then
      out[#out + 1] = { key = op[2], n = min(cap, m[2] * mult), name = op[3], icon = op[4], have = tonumber(s.mats[op[2]]) or 0 }
    end
  end
  local function pool(keys, n, name, icon)
    local have = 0
    for _, k in ipairs(keys) do have = have + (tonumber(s.mats[k]) or 0) end
    out[#out + 1] = { pool = keys, n = n * mult, name = name, icon = icon, have = have }
  end
  if (part.rare or 0) > 0 then
    local rf = TCF.RARE_FINDS and TCF.RARE_FINDS[gfam] and TCF.RARE_FINDS[gfam][1]
    pool(rarePool(gfam), part.rare, "rare finds", rf and rf.icon or "INV_Misc_Gem_06")
  end
  if (part.daily or 0) > 0 then
    local keys = dailyPool(gfam)
    local dm = TCF.DAILY_MATS and TCF.DAILY_MATS[keys[1] or ""]
    pool(keys, part.daily, "daily materials", dm and dm.icon or "INV_Fabric_MoonRag_Primal")
  end
  return out, courier
end

-- the shipping fee in the giving cat's Trade Gold
function TCF:CommissionShipFee(giver)
  local inc = 0
  pcall(self.WithTradeClass, self, giver or self.db.class, function(me) inc = me:GatherIncome(me:MainProf()) or 0 end)
  if inc ~= inc or inc < 0 then inc = 0 end
  return max(TCF.COMMISSION_SHIP_MIN, floor(inc * TCF.COMMISSION_SHIP_SECONDS))
end
function TCF:CommissionCourierFee(cm) return self:CommissionTier(cm).courier end

-- why this cat can't bring that part now (nil: it can)
function TCF:CommissionPartProblem(id, fam, giver)
  local cm = find(self, id)
  if not cm then return "That commission is gone." end
  local part = cm.parts[fam]
  if not part then return "Unknown part." end
  if part.done then return "That part is already in." end
  if cm.claimed then return "That commission is finished." end
  giver = giver or self.db.class
  local cd = self.db.classData[giver]
  if type(cd) ~= "table" or type(cd.trade) ~= "table" then return "That cat has no trade yet." end
  local need, courier = self:CommissionNeed(cm, fam, giver)
  if courier and (self.db.coins or 0) < self:CommissionCourierFee(cm) then
    return string.format("A courier costs %s TapCoins.", TCF.Commas(self:CommissionCourierFee(cm)))
  end
  for _, e in ipairs(need) do
    if e.have < e.n then return string.format("You need %s %s (you have %s).", TCF.Commas(e.n), e.name, TCF.Commas(e.have)) end
  end
  local fee = self:CommissionShipFee(giver)
  local gold = tonumber(self:ProfState(giver).gold) or 0
  if gold < fee then return string.format("The shipping fee is %s, and that cat has %s.", TCF.GoldStr(fee), TCF.GoldStr(gold)) end
  return nil
end

-- take n from a pool of keys, the biggest piles first
local function takePool(s, keys, n)
  local list = {}
  for _, k in ipairs(keys) do if (s.mats[k] or 0) > 0 then list[#list + 1] = k end end
  table.sort(list, function(a, b) return (s.mats[a] or 0) > (s.mats[b] or 0) end)
  for _, k in ipairs(list) do
    local t = min(n, s.mats[k])
    s.mats[k] = s.mats[k] - t
    n = n - t
    if n <= 0 then break end
  end
end

-- hand in a part from giver's cat (default: the cat you are playing)
function TCF:CommissionTurnIn(id, fam, giver)
  giver = giver or self.db.class
  local why = self:CommissionPartProblem(id, fam, giver)
  if why then return false, why end
  local cm = find(self, id)
  local need, courier = self:CommissionNeed(cm, fam, giver)
  local T = self:CommissionTier(cm)
  local fee = self:CommissionShipFee(giver)
  if courier and not self:SpendCoins(T.courier) then return false, "Not enough TapCoins." end
  self:WithTradeClass(giver, function(me)
    local s = me:ProfState()
    me:SpendGold(fee)
    for _, e in ipairs(need) do
      if e.key then s.mats[e.key] = (s.mats[e.key] or 0) - e.n else takePool(s, e.pool, e.n) end
    end
    -- this cat's own guild on the spot, and its Renown shop when it is of the part's own family
    me:AddGuildRep(me:CraftProf(), T.rep)
    if not courier then me:AddRenownPoints(T.rp) end
  end)
  local part = cm.parts[fam]
  part.done, part.by, part.courier = true, giver, courier or nil
  local cl = TCF.CLASS_BY_KEY and TCF.CLASS_BY_KEY[giver]
  local guild = TCF.GUILDS[TCF.FAMILIES[self:MainProf(giver)].craft]
  self:Print(string.format("%s: your %s cat %s the %s part. +%d %s reputation%s.",
    TCF.COMMISSIONS[cm.tpl].name, cl and cl.name or giver, courier and "sent a courier with" or "delivered",
    TCF.COMMISSION_PART_NAMES[fam]:lower(), T.rep, guild and guild.name or "guild",
    courier and "" or string.format(", +%d Renown points", T.rp)), true)
  if self:CommissionReady(id) then
    self:Print(string.format("%s is ready. Claim it on the commission board (Quests tab).", TCF.COMMISSIONS[cm.tpl].name), true)
  end
  self:PlaySound("loot")
  self:MarkDirty()
  if self.RefreshAll then self:RefreshAll() end
  return true
end

---------------------------------------------------------------- provisions (optional)
function TCF:CommissionProvHave(kind, giver)
  local s = self:ProfState(giver or self.db.class)
  local n = 0
  for _, k in ipairs(provPool(kind)) do n = n + (tonumber(s.mats[k]) or 0) end
  return n
end
-- the cat with the most of a kind of provisions
function TCF:CommissionProvGiver(kind)
  local best, bestN = self.db.class, -1
  for _, cl in ipairs(catsOf(self)) do
    local n = self:CommissionProvHave(kind, cl)
    if n > bestN or (n == bestN and cl == self.db.class) then best, bestN = cl, n end
  end
  return best, max(0, bestN)
end
function TCF:CommissionProvide(id, kind, giver)
  local cm = find(self, id)
  if not cm or not cm.prov or not cm.prov[kind] then return false, "This commission takes no provisions." end
  local e = cm.prov[kind]
  if e.done then return false, "Those provisions are already in." end
  if cm.claimed then return false, "That commission is finished." end
  giver = giver or (self:CommissionProvGiver(kind))
  local have = self:CommissionProvHave(kind, giver)
  if have < e.n then
    return false, string.format("You need %s %s on one cat (the most is %s).", TCF.Commas(e.n), TCF.COMMISSION_PROV_NAMES[kind], TCF.Commas(have))
  end
  takePool(self:ProfState(giver), provPool(kind), e.n)
  e.done, e.by = true, giver
  self:Print(string.format("%s: %s %s delivered.", TCF.COMMISSIONS[cm.tpl].name, TCF.Commas(e.n), TCF.COMMISSION_PROV_NAMES[kind]), true)
  self:PlaySound("loot")
  self:MarkDirty()
  if self.RefreshAll then self:RefreshAll() end
  return true
end
function TCF:CommissionProvDone(cm)
  if not cm.prov then return false end
  for _, e in pairs(cm.prov) do if not e.done then return false end end
  return true
end

---------------------------------------------------------------- the reward
function TCF:CommissionPartsIn(cm)
  local n = 0
  for _, f in ipairs(FAMS) do if cm.parts[f] and cm.parts[f].done then n = n + 1 end end
  return n
end
function TCF:CommissionReady(id)
  local cm = find(self, id)
  return cm and not cm.claimed and self:CommissionPartsIn(cm) == #FAMS or false
end
-- what claiming pays now: TapCoins, chest key, Seals, and (1.8.0) Prize Tickets (TCF.FaireCommissionTickets)
function TCF:CommissionReward(cm)
  local T = self:CommissionTier(cm)
  local coins, seals = T.coins, T.seals
  -- each optional part in (the provisions; (1.9.0) the Building materials) adds a Seal and a quarter of the TapCoins
  local bonus = 0
  if self:CommissionProvDone(cm) then bonus, seals = bonus + TCF.COMMISSION_PROV_BONUS, seals + 1 end
  if self.CommissionBuildDone and self:CommissionBuildDone(cm) then bonus, seals = bonus + (TCF.COMMISSION_BUILD_BONUS or 0.25), seals + 1 end
  if bonus > 0 then coins = floor(coins * (1 + bonus) + 0.5) end
  return coins, T.chest, seals, TCF.FaireCommissionTickets and TCF.FaireCommissionTickets(cm) or 0
end
function TCF:CommissionClaim(id)
  local cm = find(self, id)
  if not cm then return false, "That commission is gone." end
  if cm.claimed then return false, "Already claimed." end
  if self:CommissionPartsIn(cm) < #FAMS then return false, "All three parts must be in first." end
  local coins, chest, seals, tickets = self:CommissionReward(cm)
  local st = self:CommissionState()
  cm.claimed = true
  st.seals = st.seals + seals
  st.sealsEver = st.sealsEver + seals
  st.done = st.done + 1
  self.db.stats.commissions = (self.db.stats.commissions or 0) + 1
  self:AddCoins(coins)
  local name = TCF.COMMISSIONS[cm.tpl].name
  self:Print(string.format("Commission complete: |cffffd100%s|r. +%s TapCoins and %d Commission Seal%s.", name, TCF.Commas(coins), seals, seals == 1 and "" or "s"), true)
  if self.cat and self.cat.Celebrate then self.cat:Celebrate(name, 1, 0.82, 0.1, "Commission complete") end
  self:PlaySound("ach")
  if chest and TCF.CHEST_BY_KEY and TCF.CHEST_BY_KEY[chest] then self:AwardChest(chest, name) end
  if tickets > 0 and self.FaireCommissionPay then self:FaireCommissionPay(tickets, name) end   -- (1.8.0) FaireTies.lua
  self:MarkDirty()
  if self.RefreshAll then self:RefreshAll() end
  return true
end

---------------------------------------------------------------- the Seal shop
function TCF:CommissionShopOwned(key)
  local e = TCF.COMMISSION_SHOP_BY_KEY[key]
  if not e then return false end
  if e.kind == "title" then return type(self.db.titles) == "table" and self.db.titles[e.title] and true or false end
  return self.CompanionOwned and self:CompanionOwned(key) or false
end
function TCF:CommissionBuy(key)
  local e = TCF.COMMISSION_SHOP_BY_KEY[key]
  if not e then return false, "Unknown." end
  if self:CommissionShopOwned(key) then return false, "You already have it." end
  local st = self:CommissionState()
  if st.seals < e.seals then return false, string.format("It costs %d Commission Seals (you have %d).", e.seals, st.seals) end
  st.seals = st.seals - e.seals
  st.bought[key] = time and time() or true
  if e.kind == "title" then
    self:EarnTitle(e.title)
  else
    local cs = self:CompanionState()
    cs.owned[key] = time and time() or true
    local cd = self:CD()
    if cd and not cd.companion then cd.companion = key end
    local c = TCF.COMPANION_BY_KEY[key]
    self:Print(string.format("New companion: |cffffd100%s|r. Every one of your cats can choose it.", c and c.name or key), true)
    if self.CompanionNotify then self:CompanionNotify() end
  end
  self:PlaySound("buy")
  self:MarkDirty()
  return true
end

-- a short line for the Quests page: what's on the board this week
function TCF:CommissionSummary()
  local list, st = self:CommissionBoard()
  local ready, open = 0, 0
  for i, cm in ipairs(list) do
    if self:CommissionReady(i) then ready = ready + 1 elseif not cm.claimed then open = open + 1 end
  end
  return #list, open, ready, st.seals
end

---------------------------------------------------------------- test boosts
-- the test tools' Boosts page (TestTools.lua loads first, so they are registered right here).
-- { key, label, fn(self), part of the group's "All" button }; fn returns false when it didn't apply.
local function partsIn(self)
  local n = 0
  for _, cm in ipairs((self:CommissionBoard())) do
    if not cm.claimed then
      for _, f in ipairs(FAMS) do
        local part = cm.parts[f]
        if part and not part.done then part.done, part.by = true, self.db.class; n = n + 1 end
      end
    end
  end
  return n
end
local function provIn(self)
  local n = 0
  for _, cm in ipairs((self:CommissionBoard())) do
    if not cm.claimed and type(cm.prov) == "table" then
      for _, e in pairs(cm.prov) do
        if type(e) == "table" and not e.done then e.done, e.by = true, self.db.class; n = n + 1 end
      end
    end
  end
  return n
end
TCF.COMMISSION_TEST_BOOSTS = {
  { "commseals", "+10 Commission Seals", function(self)
      local st = self:CommissionState()
      st.seals, st.sealsEver = st.seals + 10, st.sealsEver + 10
    end, true },
  -- this cat counts as having reached its furthest spot, so all three tiers are posted this week
  { "commreach", "Post every tier", function(self)
      local s = self:ProfState()
      s.commReach = max(tonumber(s.commReach) or 0, self:SpotCount())
      return #(self:CommissionBoard()) > 0
    end, true },
  { "commweek", "New commission week", function(self)
      self:CommissionState().week = nil
      return #(self:CommissionBoard()) > 0
    end },
  { "commparts", "Parts in", function(self) return partsIn(self) > 0 end },
  { "commprov", "Provisions in", function(self) return provIn(self) > 0 end },
  -- every part and crate in, then every commission on the board claimed (TapCoins, chests and Seals)
  { "commclaim", "Complete the board", function(self)
      partsIn(self); provIn(self)
      local n = 0
      for i = 1, #(self:CommissionBoard(true)) do
        if self:CommissionReady(i) and self:CommissionClaim(i) then n = n + 1 end
      end
      return n > 0
    end },
  -- enough Seals for everything in the Seal shop not bought yet
  { "commshop", "Seals for the shop", function(self)
      local st, need = self:CommissionState(), 0
      for _, e in ipairs(TCF.COMMISSION_SHOP) do
        if not self:CommissionShopOwned(e.key) then need = need + e.seals end
      end
      if st.seals >= need then return false end
      st.sealsEver = st.sealsEver + (need - st.seals)
      st.seals = need
    end, true },
}
if TCF.RegisterTestBoost then
  for _, b in ipairs(TCF.COMMISSION_TEST_BOOSTS) do
    TCF.RegisterTestBoost("Commissions", b[1], b[2], b[3], b[4] and { all = true } or nil)
  end
  -- the weekly reset posts a new board (the Seals stay)
  TCF.RegisterTestWeekReset("commissions", function(self) self:CommissionState().week = nil end)
end
