-- TapCatForever: the Battle Satchel (1.7.17). Each cat packs a satchel for Adventure with three
-- pockets: a dish, a potion and a crafted combat supply.
--   * Dish and potion: while the cat fights, it eats its dish when the Well Fed buff has run out and
--     drinks its potion when the potion buff has run out (Cooking.lua TCF:EatDish, Alchemy.lua
--     TCF:DrinkPotion). The one-buff-per-type rule is unchanged, so nothing stacks.
--   * Supplies: sharpening stones and weightstones (Blacksmithing), armor kits (Leatherworking) and
--     spellthread (Tailoring), crafted in each craft's Crafting list (TCF.RECIPES, r.supply). Loading
--     one gives TCF.SATCHEL_CHARGES charges and every pack the cat meets uses one (TCF:SatchelSpawn,
--     from Adventure.lua AdvSpawn). Only one supply works at a time, and it works at most at the tier
--     the zone and the cat's level allow (TCF:SupplyCap), so it never carries a cat past its gear.
--   * Pockets open with TapCoins for the whole account: the first is free, then 2,500 and 10,000.
--   * Quartermaster refill: for TCF.SATCHEL_REFILL_COINS TapCoins the satchel re-crafts the chosen
--     supply from the cat's own materials when it runs out.
-- Save data: per cat in its trade (TCF:ProfState().satchel = { dish, potion, supply, charges = {}, refill }),
-- pockets for the account in TCF.db.satchelPockets = { dish = true, potion = true, supply = true }.
local ADDON, TCF = ...
local floor, min, max = math.floor, math.min, math.max

TCF.SATCHEL_POCKETS = {
  { key = "dish",   name = "Dish pocket",   icon = "INV_Misc_Food_15" },
  { key = "potion", name = "Potion pocket", icon = "INV_Potion_15" },
  { key = "supply", name = "Supply pocket", icon = "INV_Stone_SharpeningStone_05" },
}
TCF.SATCHEL_POCKET_BY_KEY = {}
for _, p in ipairs(TCF.SATCHEL_POCKETS) do TCF.SATCHEL_POCKET_BY_KEY[p.key] = p end
-- what the 1st, 2nd and 3rd pocket you open cost (TapCoins, once, for all your cats)
TCF.SATCHEL_POCKET_COINS = { 0, 2500, 10000 }
TCF.SATCHEL_CHARGES = 25          -- one supply is good for this many packs
TCF.SATCHEL_REFILL_COINS = 200    -- the Quartermaster refill fee (1.9.0, was 50)
TCF.SATCHEL_REFILL_MAKES = 10     -- a refill crafts until it has made at least this many supplies

---------------------------------------------------------------- supplies
-- What a supply line does at tiers 1-3: dmg = more damage, taken = less damage taken.
TCF.SUPPLY_LINES = {
  stone  = { dmg = { 0.04, 0.07, 0.10 } },
  kit    = { taken = { 0.05, 0.08, 0.12 } },
  thread = { dmg = { 0.02, 0.035, 0.05 }, taken = { 0.025, 0.04, 0.06 } },
}
-- the supplies: key, name, icon, craft, line, tier
TCF.SUPPLIES = {
  { key = "s_stone1",  name = "Heavy Sharpening Stone", icon = "INV_Stone_SharpeningStone_03", craft = "blacksmithing",  line = "stone",  tier = 1 },
  { key = "s_stone2",  name = "Solid Sharpening Stone", icon = "INV_Stone_SharpeningStone_04", craft = "blacksmithing",  line = "stone",  tier = 2 },
  { key = "s_stone3",  name = "Dense Sharpening Stone", icon = "INV_Stone_SharpeningStone_05", craft = "blacksmithing",  line = "stone",  tier = 3 },
  { key = "s_weight3", name = "Dense Weightstone",      icon = "INV_Stone_WeightStone_05",     craft = "blacksmithing",  line = "stone",  tier = 3 },
  { key = "s_kit1",    name = "Heavy Armor Kit",        icon = "INV_Misc_ArmorKit_16",         craft = "leatherworking", line = "kit",    tier = 1 },
  { key = "s_kit2",    name = "Thick Armor Kit",        icon = "INV_Misc_ArmorKit_07",         craft = "leatherworking", line = "kit",    tier = 2 },
  { key = "s_kit3",    name = "Rugged Armor Kit",       icon = "INV_Misc_ArmorKit_09",         craft = "leatherworking", line = "kit",    tier = 3 },
  { key = "s_thread1", name = "Silken Spellthread",     icon = "INV_Fabric_Silk_02",           craft = "tailoring",      line = "thread", tier = 1 },
  { key = "s_thread2", name = "Runic Spellthread",      icon = "Spell_Shadow_AntiMagicShell",  craft = "tailoring",      line = "thread", tier = 2 },
  { key = "s_thread3", name = "Arcane Spellthread",     icon = "INV_Fabric_Spellfire",         craft = "tailoring",      line = "thread", tier = 3 },
}
-- recipes: supply, skill, makes, materials. The tier 3 ones take one of the craft's daily materials
-- (ProfDepth.lua TCF.DAILY_MATS) and make a batch, so a daily craft goes a long way. Tiers 1 and 2
-- cost a real share of a gear craft at their skill (about 800 materials against 800-2,400 at 125,
-- and 1,000 against 3,600-6,600 at 200), so an always-on buff is a choice, not free. Supplies teach
-- no skill (Professions.lua TCF:Craft), so they are never a cheap way to level a craft.
local RECIPES = {
  { "s_stone1",  125, 1,  { copper = 300, tin = 300, iron = 200 } },
  { "s_stone2",  200, 1,  { mithril = 600, iron = 400 } },
  { "s_stone3",  250, 20, { thorium = 30, arcane = 3, arcanite = 1 } },
  { "s_weight3", 250, 20, { thorium = 30, arcane = 3, enchthorium = 1 } },
  { "s_kit1",    125, 1,  { lightleather = 300, mediumleather = 300, heavyleather = 200 } },
  { "s_kit2",    200, 1,  { thickleather = 600, heavyleather = 400 } },
  { "s_kit3",    250, 20, { ruggedleather = 30, devilsaur = 3, curedhide = 1 } },
  { "s_kit3",    250, 20, { ruggedleather = 30, devilsaur = 3, enchleather = 1 } },
  { "s_thread1", 125, 1,  { linen = 300, wool = 300, silk = 200 } },
  { "s_thread2", 200, 1,  { mageweave = 600, runecloth = 400 } },
  { "s_thread3", 250, 20, { runecloth = 30, felcloth = 3, spellcloth = 1 } },
  { "s_thread3", 250, 20, { runecloth = 30, felcloth = 3, primalmooncloth = 1 } },
  { "s_thread3", 250, 20, { runecloth = 30, felcloth = 3, shadowcloth = 1 } },
}
TCF.SUPPLY_BY_KEY = {}
for _, sp in ipairs(TCF.SUPPLIES) do
  sp.id, sp.supply = sp.key, true
  sp.rarity = sp.tier + 1   -- green, blue, purple
  TCF.SUPPLY_BY_KEY[sp.key] = sp
end
TCF.SUPPLY_RECIPES = {}
do
  for _, e in ipairs(RECIPES) do
    local sp = TCF.SUPPLY_BY_KEY[e[1]]
    local r = { supply = e[1], skill = e[2], n = e[3], mats = e[4], prof = sp.craft }
    TCF.SUPPLY_RECIPES[#TCF.SUPPLY_RECIPES + 1] = r
    local list = TCF.RECIPES[sp.craft]
    if list then list[#list + 1] = r end
    -- what one sells for: the gathered materials it took (daily materials are worth nothing). It
    -- sells without the Renown bonus like those materials (Professions.lua PLAIN_SALE), so crafting
    -- and selling never makes Trade Gold out of nothing, at any Renown
    if not TCF.MAT_BY_KEY[e[1]] then
      local worth = 0
      for k, n in pairs(e[4]) do
        local m = TCF.MAT_BY_KEY[k]
        worth = worth + (m and m.value or 0) * n
      end
      TCF.AddMat(e[1], sp.name, sp.icon, max(1, floor(worth / e[3])), "supply")
    end
  end
end

-- what a supply does at a tier: damage bonus, damage taken cut (fractions)
function TCF.SupplyEffect(key, tier)
  local sp = TCF.SUPPLY_BY_KEY[key]
  local line = sp and TCF.SUPPLY_LINES[sp.line]
  if not line then return 0, 0 end
  tier = max(1, min(tier or sp.tier, sp.tier))
  return line.dmg and line.dmg[tier] or 0, line.taken and line.taken[tier] or 0
end

-- "+7% damage", "-8% damage taken", "+3.5% damage and -4% damage taken"
local function pct(v)
  local p = v * 100
  if math.abs(p - floor(p + 0.5)) < 0.01 then return tostring(floor(p + 0.5)) end
  return string.format("%.1f", p)
end
function TCF.SupplyEffectText(key, tier)
  local d, t = TCF.SupplyEffect(key, tier)
  local parts = {}
  if d > 0 then parts[#parts + 1] = "+" .. pct(d) .. "% damage" end
  if t > 0 then parts[#parts + 1] = "-" .. pct(t) .. "% damage taken" end
  return table.concat(parts, " and ")
end

-- The highest supply tier that works for a zone (TCF.TIERS index) and a cat level: tier 1 in zones
-- and for cats under level 25, tier 2 under level 45, tier 3 from 45 (and in raids).
TCF.SUPPLY_TIER_LEVELS = { 25, 45 }
local function tierForLevel(lv)
  lv = tonumber(lv) or 1
  if lv < TCF.SUPPLY_TIER_LEVELS[1] then return 1 end
  if lv < TCF.SUPPLY_TIER_LEVELS[2] then return 2 end
  return 3
end
function TCF:SupplyCap(zone, level)
  local t = zone and TCF.TIERS and TCF.TIERS[min(zone, #TCF.TIERS)]
  return min(tierForLevel(t and t.min or 1), tierForLevel(level))
end

---------------------------------------------------------------- state
-- what each pocket can hold: the table of its kind
local POCKET_KINDS = { dish = "COOK_BY_KEY", potion = "POTION_BY_KEY", supply = "SUPPLY_BY_KEY" }
local function account(self)
  local db = self.db
  if type(db.satchelPockets) ~= "table" then db.satchelPockets = {} end
  return db.satchelPockets
end
-- a cat's satchel (nil-safe for older saves); class: default the current cat
function TCF:SatchelState(class)
  local s = self:ProfState(class)
  local b = s.satchel
  if type(b) ~= "table" then b = {}; s.satchel = b end
  if type(b.charges) ~= "table" then b.charges = {} end
  -- each pocket holds only its own kind (a hand-edited save could put a potion in the dish pocket)
  for k, tname in pairs(POCKET_KINDS) do
    local v, list = b[k], TCF[tname]
    if v ~= nil and (type(v) ~= "string" or not (list and list[v])) then b[k] = nil end
  end
  for k, n in pairs(b.charges) do
    n = tonumber(n)
    if not TCF.SUPPLY_BY_KEY[k] or not n or n ~= n or n <= 0 then b.charges[k] = nil else b.charges[k] = floor(min(n, 1e6)) end
  end
  return b, s
end

function TCF:SatchelPocketOpen(key) return account(self)[key] == true end
function TCF:SatchelPocketsOpen()
  local n, acc = 0, account(self)
  for _, p in ipairs(TCF.SATCHEL_POCKETS) do if acc[p.key] == true then n = n + 1 end end
  return n
end
-- what opening the next pocket costs (nil when all are open)
function TCF:SatchelNextPocketCost()
  return TCF.SATCHEL_POCKET_COINS[self:SatchelPocketsOpen() + 1]
end
function TCF:OpenSatchelPocket(key)
  local p = TCF.SATCHEL_POCKET_BY_KEY[key]
  if not p then return false end
  if self:SatchelPocketOpen(key) then return false, "That pocket is already open." end
  local cost = self:SatchelNextPocketCost() or 0
  if cost > 0 then
    if (self.db.coins or 0) < cost then return false, string.format("Opening it costs %s TapCoins.", TCF.Commas(cost)) end
    self:SpendCoins(cost)
  end
  account(self)[key] = true
  self:Print(string.format("Your satchel has a new %s, for all your cats.", p.name:lower()), true)
  self:PlaySound("buy")
  self:MarkDirty()
  return true
end

-- the choices for a pocket: what this cat has of it, in list order
function TCF:SatchelChoices(pocket)
  local s = self:ProfState()
  local out = {}
  local function add(k) if (s.mats[k] or 0) >= 1 then out[#out + 1] = k end end
  if pocket == "dish" then
    for _, r in ipairs(TCF.COOK_RECIPES or {}) do add(r[1]) end
  elseif pocket == "potion" then
    for _, p in ipairs(TCF.POTIONS or {}) do add(p[1]) end
  elseif pocket == "supply" then
    local b = self:SatchelState()
    for _, sp in ipairs(TCF.SUPPLIES) do
      if (s.mats[sp.key] or 0) >= 1 or (b.charges[sp.key] or 0) > 0 then out[#out + 1] = sp.key end
    end
  end
  return out
end

-- put something in a pocket (key nil: empty it)
function TCF:SatchelSet(pocket, key)
  if not TCF.SATCHEL_POCKET_BY_KEY[pocket] then return false end
  local b = self:SatchelState()
  if key ~= nil then
    local list = TCF[POCKET_KINDS[pocket]]
    if not (list and list[key]) then return false end
  end
  b[pocket] = key
  if pocket == "supply" then b.warned = nil end
  self:MarkDirty()
  return true
end
-- the next choice after the current one (an empty pocket after the last)
function TCF:SatchelCycle(pocket, dir)
  local list = self:SatchelChoices(pocket)
  local cur = self:SatchelState()[pocket]
  local idx = 0
  for i, k in ipairs(list) do if k == cur then idx = i end end
  idx = idx + (dir or 1)
  if idx > #list then idx = 0 elseif idx < 0 then idx = #list end
  return self:SatchelSet(pocket, list[idx])
end

function TCF:SatchelSetRefill(on)
  self:SatchelState().refill = on and true or nil
  self:MarkDirty()
end

-- the name, icon and amount of what a pocket holds
function TCF.SatchelItem(key)
  if not key then return nil end
  local it = (TCF.COOK_BY_KEY and TCF.COOK_BY_KEY[key]) and { name = TCF.COOK_BY_KEY[key][2], icon = TCF.COOK_BY_KEY[key][3] }
    or (TCF.POTION_BY_KEY and TCF.POTION_BY_KEY[key]) or TCF.SUPPLY_BY_KEY[key]
  return it
end

---------------------------------------------------------------- crafting and refills
-- Professions.lua TCF:Craft: a supply recipe made its batch
function TCF:SupplyCrafted(r, s)
  local n = r.n or 1
  s.mats[r.supply] = (s.mats[r.supply] or 0) + n
  local sp = TCF.SUPPLY_BY_KEY[r.supply]
  if not self.tradeQuiet then
    self:Print(string.format("Made %d %s (you have %s). Pack it in the satchel on the Adventure page.", n,
      sp and sp.name or r.supply, TCF.Commas(s.mats[r.supply])))
  end
end

-- the first recipe for a supply this cat can make now
local function craftableRecipe(self, key)
  for _, r in ipairs(TCF.SUPPLY_RECIPES) do
    if r.supply == key and self:CanCraft(r) then return r end
  end
end
TCF.SatchelRefillRecipe = craftableRecipe

-- Quartermaster refill: pay the fee and craft the chosen supply from this cat's own materials.
-- Returns how many supplies it made (0: nothing made and nothing paid).
function TCF:SatchelRefill(key)
  local b = self:SatchelState()
  key = key or b.supply
  if not key or not TCF.SUPPLY_BY_KEY[key] then return 0, "Choose a supply first." end
  if (self.db.coins or 0) < TCF.SATCHEL_REFILL_COINS then return 0, string.format("A refill costs %d TapCoins.", TCF.SATCHEL_REFILL_COINS) end
  local r = craftableRecipe(self, key)
  if not r then return 0, "You don't have the materials (or the skill) to make it." end
  local s = self:ProfState()
  local had = s.mats[key] or 0
  local quiet = self.tradeQuiet
  self.tradeQuiet = true
  local ok, err = pcall(function()
    local guard = 0
    while (s.mats[key] or 0) - had < TCF.SATCHEL_REFILL_MAKES and guard < TCF.SATCHEL_REFILL_MAKES do
      guard = guard + 1
      if not self:Craft(r) then
        r = craftableRecipe(self, key)
        if not r or not self:Craft(r) then break end
      end
    end
  end)
  self.tradeQuiet = quiet
  if not ok then error(err, 0) end
  local made = (s.mats[key] or 0) - had
  if made <= 0 then return 0, "You don't have the materials to make it." end
  self:SpendCoins(TCF.SATCHEL_REFILL_COINS)
  self.db.stats.satchelRefills = (self.db.stats.satchelRefills or 0) + 1
  self:MarkDirty()
  return made
end

---------------------------------------------------------------- Adventure
-- AdvSpawn: the supply for this pack (one charge), or none
local function bestOther(self, b, s)
  local best
  for _, sp in ipairs(TCF.SUPPLIES) do
    if ((b.charges[sp.key] or 0) > 0 or (s.mats[sp.key] or 0) >= 1) and (not best or sp.tier > best.tier) then best = sp end
  end
  return best and best.key
end
function TCF:SatchelSpawn(run)
  if not run then return end
  run.supply, run.supplyDmg, run.supplyTaken = nil, nil, nil
  if not self:SatchelPocketOpen("supply") then return end
  local b, s = self:SatchelState()
  local key = b.supply
  if not key or not TCF.SUPPLY_BY_KEY[key] then return end
  if (b.charges[key] or 0) <= 0 then
    if (s.mats[key] or 0) < 1 and b.refill then
      local made = self:SatchelRefill(key)
      if made > 0 then
        local sp = TCF.SUPPLY_BY_KEY[key]
        self:AdvLog(string.format("|cffffd100Quartermaster:|r %d %s made for %d TapCoins.", made, sp.name, TCF.SATCHEL_REFILL_COINS))
      end
    end
    if (s.mats[key] or 0) < 1 then
      -- out of the chosen one: the best other supply this cat has
      local other = bestOther(self, b, s)
      if not other then
        if b.warned ~= key then
          b.warned = key
          self:AdvLog(string.format("|cffaaaaaaYour satchel is out of %s.|r", TCF.SUPPLY_BY_KEY[key].name))
        end
        return
      end
      key = other
    end
    if (b.charges[key] or 0) <= 0 then
      if self.MineMadeUsed then self:MineMadeUsed(key, s) end   -- (1.9.0) a mine-made one first (MineUses.lua)
      s.mats[key] = s.mats[key] - 1
      b.charges[key] = TCF.SATCHEL_CHARGES
    end
  end
  b.warned = nil
  b.charges[key] = b.charges[key] - 1
  if b.charges[key] <= 0 then b.charges[key] = nil end
  local adv = self:CD() and self:CD().adv
  local cap = self:SupplyCap(adv and adv.tier or 1, self:CD() and self:CD().level or 1)
  local tier = min(TCF.SUPPLY_BY_KEY[key].tier, cap)
  local d, t = TCF.SupplyEffect(key, tier)
  run.supply = { key = key, tier = tier }
  run.supplyDmg = d > 0 and d or nil
  run.supplyTaken = t > 0 and t or nil
end

-- AdvTick: eat and drink from the satchel when a buff has run out (checked once a second)
function TCF:SatchelTick(run)
  if not run or (run.satchelNext or 0) > (run.t or 0) then return end
  run.satchelNext = (run.t or 0) + 1
  local open = account(self)
  if not open.dish and not open.potion then return end
  local b, s = self:SatchelState()
  if open.dish and b.dish and (s.mats[b.dish] or 0) >= 1 then
    local fed = type(s.cook) == "table" and s.cook.buff
    if not fed or (tonumber(fed["until"]) or 0) < time() then
      if self:EatDish(b.dish) then
        local r = TCF.COOK_BY_KEY[b.dish]
        self:AdvLog("Your cat eats " .. (r and r[2] or "a dish") .. " from its satchel.")
      end
    end
  end
  if open.potion and b.potion and (s.mats[b.potion] or 0) >= 1 and not self:PotionActive() then
    if self:DrinkPotion(b.potion) then
      local it = TCF.POTION_BY_KEY[b.potion]
      self:AdvLog("Your cat drinks " .. (it and it.name or "a potion") .. " from its satchel.")
    end
  end
end

-- one line for the Adventure page: what the satchel does right now
function TCF:SatchelSummary()
  local run = self.advRun
  local sup = run and run.supply
  if not sup then return nil end
  local sp = TCF.SUPPLY_BY_KEY[sup.key]
  return sp and string.format("%s: %s", sp.name, TCF.SupplyEffectText(sup.key, sup.tier))
end

---------------------------------------------------------------- tooltips and the bag
function TCF:SupplyTooltip(tt, key, opts)
  local sp = TCF.SUPPLY_BY_KEY[key]
  if not sp then return end
  local col = TCF.RARITY and TCF.RARITY[sp.rarity] and TCF.RARITY[sp.rarity].hex
  tt:AddLine(col and ("|c" .. col .. sp.name .. "|r") or sp.name, 1, 0.82, 0)
  tt:AddLine(string.format("Satchel supply: %s in Adventure for %d packs.", TCF.SupplyEffectText(key), TCF.SATCHEL_CHARGES), 0.2, 1, 0.2, true)
  local lv = TCF.SUPPLY_TIER_LEVELS
  if sp.tier > 1 then
    tt:AddLine(string.format("Full strength in zones from level %d with a cat of level %d or more. Lower down it works like a weaker supply, so it never carries a cat past its gear.",
      lv[sp.tier - 1], lv[sp.tier - 1]), 0.8, 0.8, 0.8, true)
  end
  tt:AddLine("Only one supply works at a time. Pack it in the satchel's supply pocket on the Adventure page.", 0.8, 0.8, 0.8, true)
  if not (opts and opts.noCount) then
    local s = self:ProfState()
    local b = self:SatchelState()
    tt:AddLine(string.format("You have %s, plus %d charges loaded.", TCF.Commas(floor(s.mats[key] or 0)), b.charges[key] or 0), 1, 1, 1)
  end
end

-- supplies sit with the bandages in the Profession Bag (its tab is the combat kit now)
do
  local matTab = TCF.MatTab
  if matTab then
    TCF.MatTab = function(key)
      if TCF.SUPPLY_BY_KEY[key] then return "bandages" end
      return matTab(key)
    end
  end
  for _, tb in ipairs(TCF.BAG_TABS or {}) do if tb.key == "bandages" then tb.name = "Combat Kit" end end
  -- what it's used for (the Bag and Compendium tooltips would say "not used by anything" otherwise)
  local uses = TCF.MatUses
  if uses then
    TCF.MatUses = function(self, key, ...)
      local out = uses(self, key, ...)
      if TCF.SUPPLY_BY_KEY[key] then table.insert(out, 1, "the satchel's supply pocket (Adventure)") end
      return out
    end
  end
  local source = TCF.MatSource
  if source then
    TCF.MatSource = function(self, key, ...)
      local sp = TCF.SUPPLY_BY_KEY[key]
      if sp then
        local p = TCF.PROF_BY_KEY[sp.craft]
        local name = p and p.name or sp.craft
        return string.format("Crafted with %s (a satchel supply for Adventure)", name), name
      end
      return source(self, key, ...)
    end
  end
end

---------------------------------------------------------------- test boosts (TestTools.lua, test mode only)
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  -- the best thing of a kind this cat has (the list's last one it holds)
  local function best(s, keys)
    local pick
    for _, k in ipairs(keys) do if (s.mats[k] or 0) >= 1 then pick = k end end
    return pick
  end
  R("Satchel", "satpockets", "Every pocket open", function(self)
    local acc = self.db.satchelPockets
    if type(acc) ~= "table" then acc = {}; self.db.satchelPockets = acc end
    for _, p in ipairs(TCF.SATCHEL_POCKETS) do acc[p.key] = true end
  end, { all = true })
  -- 20 of every dish, potion and supply in this cat's bag, and the best of each packed
  R("Satchel", "satstock", "+20 satchel goods", function(self)
    local s = self:ProfState()
    local dishes, potions, supplies = {}, {}, {}
    for _, r in ipairs(TCF.COOK_RECIPES or {}) do dishes[#dishes + 1] = r[1] end
    for _, p in ipairs(TCF.POTIONS or {}) do potions[#potions + 1] = p[1] end
    for _, sp in ipairs(TCF.SUPPLIES) do supplies[#supplies + 1] = sp.key end
    for _, list in ipairs({ dishes, potions, supplies }) do
      for _, k in ipairs(list) do if TCF.MAT_BY_KEY[k] then s.mats[k] = (s.mats[k] or 0) + 20 end end
    end
    local b = self:SatchelState()
    b.dish = b.dish or best(s, dishes)
    b.potion = b.potion or best(s, potions)
    b.supply = b.supply or best(s, supplies)
  end, { all = true })
  -- every supply loaded with a full set of charges
  R("Satchel", "satcharges", "Charges full", function(self)
    local b = self:SatchelState()
    for _, sp in ipairs(TCF.SUPPLIES) do b.charges[sp.key] = TCF.SATCHEL_CHARGES end
    b.warned = nil
  end, { all = true })
  R("Satchel", "satrefill", "Auto refill on", function(self) self:SatchelSetRefill(true) end)
  -- back to a satchel with no pockets, nothing packed and no charges (to try opening them again)
  R("Satchel", "satempty", "Empty the satchel", function(self)
    self.db.satchelPockets = {}
    local b = self:SatchelState()
    b.dish, b.potion, b.supply, b.refill, b.warned = nil, nil, nil, nil, nil
    b.charges = {}
  end)
end
