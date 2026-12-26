-- TapCatForever: the Artisan's Forge (1.7.17): Enchanting, Disenchanting and Guild Reforging.
-- Crafters don't compete with raid loot here, they make it better.
--
-- Enchanting: every cat can put one lasting enchant on each of eight gear slots (main hand, off hand,
-- ranged, chest, cloak, bracers, gloves and boots), like Crusader on the weapon or Major Health on the
-- chest. An enchant belongs to the slot, not the item: it stays when you swap in a new drop, and it
-- works while something is in that slot. Each enchant has ranks named after the real Classic
-- enchants. Rank N needs:
--   * the rank N formulas, sold by every guild's Quartermaster for Guild Marks (one good, "Enchanting
--     Formulas", that teaches the next rank each time; rank N opens at guild rank N),
--   * the cat at level 10 x N (a cat's enchants count only up to its level, always),
--   * Trade Gold: about 15 to 40 minutes of what the cat's spots earn (more for higher ranks),
--   * Classic enchanting materials (dust, essences, shards and at the top a Nexus Crystal), which
--     come from disenchanting spare gear, and the cat's own ore, leather or cloth: tiers 4 to 6 for
--     ranks 1 to 3, and the raid tiers (7 to 9) for ranks 4 to 6, by slot (weapons take the top
--     tier, chest, gloves and boots... see ENCHANT_GROUP).
-- All the enchants together are worth about one good blue item (tools/tests/test_enchanting.py
-- measures it). Removing an enchant is free; a new one (or a new rank) costs the new one in full.
-- Saved per cat: classData[class].gearEnchant[slot] = { key = line key, rank = n }.
--
-- Disenchanting: a spare found item (Uncommon, Rare or Epic, not crafted, not one you wear) turns into
-- the Classic materials of its item level: Strange, Soul, Vision, Dream or Illusion Dust, Greater
-- Magic, Astral, Mystic, Nether or Eternal Essence, Glimmering, Glowing, Radiant or Brilliant Shards,
-- and from level 56 epics the Nexus Crystal. The materials go into the cat's Profession Bag.
--
-- Guild Reforging: the guild's forge reworks a found Uncommon, Rare or Epic item once: about 10% more
-- stats and 2 more item levels. TCF.ReforgedGear(baseId) makes it, built like ProfDepth.lua's
-- MasterworkGear: id SUFFIX_ID_BASE + baseId * 100 + 98, it.base = baseId, it.reforged = true. It
-- sells for its plain item's price (so reforging never makes TapCoins), counts as the plain item for
-- item sets and the Compendium, and needs a guild rank (Expert for Uncommon, Master for Rare, Grand
-- Master for Epic). The cost: a rare find of your own gathering as the catalyst (the commonest for
-- Uncommon items, the rarest for Epics), 2 to 8 of your guild's daily materials, Guild Marks and a
-- TapCoin forge fee (150, 400 or 1,200).
local ADDON, TCF = ...
local floor, max, min, random = math.floor, math.max, math.min, math.random

TCF.ENCHANT_MAX_RANK = 6
TCF.ENCHANT_LEVEL_PER_RANK = 10

---------------------------------------------------------------- Classic enchanting materials
-- tier: by the item level they come from (TCF.DISENCHANT_TIERS)
TCF.ENCHANT_MATS = {
  { key = "strangedust",    name = "Strange Dust",            icon = "INV_Enchant_DustStrange" },
  { key = "souldust",       name = "Soul Dust",               icon = "INV_Enchant_DustSoul" },
  { key = "visiondust",     name = "Vision Dust",             icon = "INV_Enchant_DustVision" },
  { key = "dreamdust",      name = "Dream Dust",              icon = "INV_Enchant_DustDream" },
  { key = "illusiondust",   name = "Illusion Dust",           icon = "INV_Enchant_DustIllusion" },
  { key = "magicess",       name = "Greater Magic Essence",   icon = "INV_Enchant_EssenceMagicLarge" },
  { key = "astraless",      name = "Greater Astral Essence",  icon = "INV_Enchant_EssenceAstralLarge" },
  { key = "mysticess",      name = "Greater Mystic Essence",  icon = "INV_Enchant_EssenceMysticalLarge" },
  { key = "netheress",      name = "Greater Nether Essence",  icon = "INV_Enchant_EssenceNetherLarge" },
  { key = "eternaless",     name = "Greater Eternal Essence", icon = "INV_Enchant_EssenceEternalLarge" },
  { key = "glimmershard",   name = "Small Glimmering Shard",  icon = "INV_Enchant_ShardGlimmeringSmall" },
  { key = "lglimmershard",  name = "Large Glimmering Shard",  icon = "INV_Enchant_ShardGlimmeringLarge" },
  { key = "glowshard",      name = "Large Glowing Shard",     icon = "INV_Enchant_ShardGlowingLarge" },
  { key = "radiantshard",   name = "Large Radiant Shard",     icon = "INV_Enchant_ShardRadientLarge" },
  { key = "brilliantshard", name = "Large Brilliant Shard",   icon = "INV_Enchant_ShardBrilliantLarge" },
  { key = "nexus",          name = "Nexus Crystal",           icon = "INV_Enchant_ShardNexusLarge" },
}
TCF.ENCHANT_MAT_BY_KEY = {}
for _, m in ipairs(TCF.ENCHANT_MATS) do
  TCF.ENCHANT_MAT_BY_KEY[m.key] = m
  TCF.AddMat(m.key, m.name, m.icon, 0, "enchanting")
end

-- a material's name for n of it: shards, essences and crystals take an s (dust, ore, leather and cloth don't)
function TCF.MatPluralName(key, n)
  local m = TCF.MAT_BY_KEY[key]
  local name = m and m.name or tostring(key)
  if n ~= 1 and (name:find("Shard$") or name:find("Essence$") or name:find("Crystal$")) then name = name .. "s" end
  return name
end
-- "2 Large Glowing Shards", "1 Nexus Crystal", "30 Mithril Ore"
function TCF.MatCountText(key, n)
  return TCF.Commas(n) .. " " .. TCF.MatPluralName(key, n)
end

-- what disenchanting gives, by item level (Classic's table, a little simplified)
TCF.DISENCHANT_TIERS = {
  { ilvl = 20,  dust = "strangedust",  ess = "magicess",   shard = "glimmershard" },
  { ilvl = 30,  dust = "souldust",     ess = "astraless",  shard = "lglimmershard" },
  { ilvl = 40,  dust = "visiondust",   ess = "mysticess",  shard = "glowshard" },
  { ilvl = 50,  dust = "dreamdust",    ess = "netheress",  shard = "radiantshard" },
  { ilvl = 999, dust = "illusiondust", ess = "eternaless", shard = "brilliantshard" },
}
TCF.NEXUS_ILVL = 56
function TCF.DisenchantTier(ilvl)
  for i, t in ipairs(TCF.DISENCHANT_TIERS) do if (ilvl or 0) <= t.ilvl then return t, i end end
  local n = #TCF.DISENCHANT_TIERS
  return TCF.DISENCHANT_TIERS[n], n
end

---------------------------------------------------------------- the enchants
-- slots that take an enchant, in the Forge's order; group: which raid tier of the cat's own
-- materials its ranks 4 to 6 take (weapon: tier 9, body: tier 7, trim: tier 8)
TCF.ENCHANT_SLOTS = { "MAINHAND", "OFFHAND", "RANGED", "CHEST", "BACK", "WRIST", "HANDS", "FEET" }
TCF.ENCHANT_GROUP = { MAINHAND = "weapon", OFFHAND = "weapon", RANGED = "weapon", CHEST = "body", FEET = "body",
  BACK = "trim", WRIST = "trim", HANDS = "trim" }
local GROUP_TIER = { weapon = 9, body = 7, trim = 8 }

local function S(t) return t end
-- every line: key, slot, prefix (the Classic name's first part), icon, what it's for, and its ranks:
-- ranks[n] = { name, stats, glow } (a rank can be missing: that line has nothing new at that rank)
-- glow: a KEYWORD_TINT word (Gear.lua) the weapon shines with
TCF.ENCHANTS = {
  { key = "striking", slot = "MAINHAND", prefix = "Enchant Weapon", icon = "Spell_Holy_SealOfMight", role = "Attack power for fighters",
    ranks = {
      { "Minor Striking",    S{ ap = 2 } },
      { "Lesser Striking",   S{ ap = 4 } },
      { "Striking",          S{ ap = 7 } },
      { "Greater Striking",  S{ ap = 9 } },
      { "Superior Striking", S{ ap = 12 } },
      { "Crusader",          S{ str = 6, ap = 3 }, "holy" },
    } },
  { key = "fiery", slot = "MAINHAND", prefix = "Enchant Weapon", icon = "Spell_Fire_FlameTounge", role = "Agility for rogues, hunters and druids",
    ranks = {
      { "Minor Beastslayer",  S{ agi = 1 } },
      { "Lesser Beastslayer", S{ agi = 2 } },
      { "Demonslaying",       S{ agi = 3 }, "shadow" },
      { "Icy Chill",          S{ agi = 5 }, "frost" },
      { "Fiery Weapon",       S{ agi = 6 }, "fire" },
      { "Agility",            S{ agi = 8 }, "wild" },
    } },
  { key = "spellpower", slot = "MAINHAND", prefix = "Enchant Weapon", icon = "Spell_Holy_MagicalSentry", role = "Spell power and Intellect for casters",
    ranks = {
      { "Lesser Intellect",  S{ int = 2 } },
      { "Major Intellect",   S{ int = 3, sp = 1 } },
      { "Winter's Might",    S{ sp = 3 }, "frost" },
      { "Mighty Intellect",  S{ int = 4, sp = 2 }, "arcane" },
      { "Healing Power",     S{ sp = 4, heal = 8 }, "holy" },
      { "Spell Power",       S{ sp = 7 }, "arcane" },
    } },
  { key = "shield", slot = "OFFHAND", prefix = "Enchant Shield", icon = "Spell_Holy_DevotionAura", role = "Stamina and armor for whatever is in your off hand",
    ranks = {
      { "Minor Stamina",     S{ sta = 1 } },
      { "Lesser Protection", S{ sta = 1, arm = 20 } },
      { "Lesser Stamina",    S{ sta = 3 } },
      { "Stamina",           S{ sta = 4, arm = 10 } },
      { "Lesser Block",      S{ sta = 4, arm = 40 } },
      { "Greater Stamina",   S{ sta = 7 } },
    } },
  { key = "scope", slot = "RANGED", icon = "INV_Misc_Spyglass_02", role = "Ranged attack power: only hunters shoot with it",
    ranks = {
      { "Crude Scope",    S{ rap = 3 } },
      { "Standard Scope", S{ rap = 5 } },
      { "Accurate Scope", S{ rap = 8 } },
      { "Deadly Scope",   S{ rap = 10 } },
      { "Sniper Scope",   S{ rap = 13 } },
      { "Biznicks 247x128 Accurascope", S{ rap = 15 } },
    } },
  { key = "health", slot = "CHEST", prefix = "Enchant Chest", icon = "Spell_Holy_GreaterHeal", role = "Stamina for every cat",
    ranks = {
      { "Minor Health",    S{ sta = 2 } },
      { "Lesser Health",   S{ sta = 3 } },
      { "Health",          S{ sta = 5 } },
      { "Greater Health",  S{ sta = 7 } },
      { "Superior Health", S{ sta = 9 } },
      { "Major Health",    S{ sta = 11 } },
    } },
  { key = "stats", slot = "CHEST", prefix = "Enchant Chest", icon = "Spell_Holy_MindVision", role = "A little of every main stat",
    ranks = {
      [1] = { "Minor Stats",   S{ str = 1, agi = 1, sta = 1, int = 1, spi = 1 } },
      [3] = { "Lesser Stats",  S{ str = 2, agi = 2, sta = 2, int = 2, spi = 2 } },
      [5] = { "Stats",         S{ str = 3, agi = 3, sta = 3, int = 3, spi = 3 } },
      [6] = { "Greater Stats", S{ str = 4, agi = 4, sta = 4, int = 4, spi = 4 } },
    } },
  { key = "protection", slot = "BACK", prefix = "Enchant Cloak", icon = "Spell_Holy_PowerWordShield", role = "Armor for every cat",
    ranks = {
      { "Minor Protection",  S{ arm = 10 } },
      { "Lesser Protection", S{ arm = 20 } },
      { "Defense",           S{ arm = 30 } },
      { "Greater Defense",   S{ arm = 50 } },
      { "Superior Defense",  S{ arm = 70 } },
    } },
  { key = "strength", slot = "WRIST", prefix = "Enchant Bracer", icon = "Spell_Nature_Strength", role = "Strength for warriors, paladins and shamans",
    ranks = {
      { "Minor Strength",    S{ str = 1 } },
      { "Lesser Strength",   S{ str = 2 } },
      { "Strength",          S{ str = 4 } },
      { "Greater Strength",  S{ str = 5 } },
      { "Superior Strength", S{ str = 7 } },
    } },
  { key = "intellect", slot = "WRIST", prefix = "Enchant Bracer", icon = "Spell_Holy_MagicalSentry", role = "Intellect for casters and healers",
    ranks = {
      { "Minor Spirit",      S{ spi = 1 } },
      { "Lesser Intellect",  S{ int = 2 } },
      { "Intellect",         S{ int = 4 } },
      { "Greater Intellect", S{ int = 5 } },
      { "Healing",           S{ int = 3, heal = 12 } },
      { "Mana Regeneration", S{ int = 5, mp5 = 3 } },
    } },
  { key = "glovestr", slot = "HANDS", prefix = "Enchant Gloves", icon = "INV_Gauntlets_04", role = "Strength for warriors, paladins and shamans",
    ranks = {
      [3] = { "Strength",         S{ str = 4 } },
      [5] = { "Greater Strength", S{ str = 6 } },
    } },
  { key = "gloveagi", slot = "HANDS", prefix = "Enchant Gloves", icon = "Ability_Rogue_Sprint", role = "Agility for rogues, hunters and druids",
    ranks = {
      [3] = { "Agility",          S{ agi = 4 } },
      [5] = { "Greater Agility",  S{ agi = 6 } },
      [6] = { "Superior Agility", S{ agi = 8 } },
    } },
  { key = "bootsta", slot = "FEET", prefix = "Enchant Boots", icon = "INV_Boots_05", role = "Stamina for every cat",
    ranks = {
      [1] = { "Minor Stamina",   S{ sta = 1 } },
      [2] = { "Lesser Stamina",  S{ sta = 3 } },
      [3] = { "Stamina",         S{ sta = 5 } },
      [5] = { "Greater Stamina", S{ sta = 7 } },
    } },
  { key = "bootagi", slot = "FEET", prefix = "Enchant Boots", icon = "Ability_Rogue_Sprint", role = "Agility for rogues, hunters and druids",
    ranks = {
      [1] = { "Minor Agility",   S{ agi = 1 } },
      [2] = { "Lesser Agility",  S{ agi = 3 } },
      [4] = { "Agility",         S{ agi = 5 } },
      [6] = { "Greater Agility", S{ agi = 7 } },
    } },
}
TCF.ENCHANT_BY_KEY = {}
TCF.ENCHANTS_FOR_SLOT = {}
for _, e in ipairs(TCF.ENCHANTS) do
  TCF.ENCHANT_BY_KEY[e.key] = e
  TCF.ENCHANTS_FOR_SLOT[e.slot] = TCF.ENCHANTS_FOR_SLOT[e.slot] or {}
  table.insert(TCF.ENCHANTS_FOR_SLOT[e.slot], e)
  e.top = 0
  for r = 1, TCF.ENCHANT_MAX_RANK do
    local d = e.ranks[r]
    if d then
      e.top = r
      d.name, d.stats, d.glow, d.rank = d[1], d[2], d[3], r
      d.full = e.prefix and (e.prefix .. " - " .. d.name) or d.name
    end
  end
end

-- the rank a line really gives at rank n: n itself, or the best one below it (nil: none yet)
function TCF.EnchantRankData(e, n)
  if type(e) == "string" then e = TCF.ENCHANT_BY_KEY[e] end
  if not e then return nil end
  for r = min(n or 0, e.top), 1, -1 do
    if e.ranks[r] then return e.ranks[r], r end
  end
  return nil
end

-- "+7 Stamina, +40 Armor"
local STAT_WORD = { str = "Strength", agi = "Agility", sta = "Stamina", int = "Intellect", spi = "Spirit", arm = "Armor",
  ap = "Attack Power", rap = "Ranged Attack Power", sp = "Spell Power", heal = "Healing", hit = "% Hit", mp5 = "Mana every 5 sec" }
local STAT_ORDER = { "str", "agi", "sta", "int", "spi", "ap", "rap", "sp", "heal", "hit", "mp5", "arm" }
function TCF.EnchantStatText(stats)
  local parts = {}
  for _, k in ipairs(STAT_ORDER) do
    local v = stats and stats[k]
    if v then parts[#parts + 1] = (k == "hit") and string.format("+%d%% Hit", v) or string.format("+%d %s", v, STAT_WORD[k]) end
  end
  return table.concat(parts, ", ")
end

---------------------------------------------------------------- state (per cat)
local function validEntry(slot, e)
  if type(e) ~= "table" then return nil end
  local line = TCF.ENCHANT_BY_KEY[e.key]
  local r = tonumber(e.rank)
  if not (line and line.slot == slot and r) then return nil end
  r = floor(r)
  if r < 1 then return nil end
  r = min(r, line.top)
  if not line.ranks[r] then
    local _, best = TCF.EnchantRankData(line, r)
    if not best then return nil end
    r = best
  end
  return { key = line.key, rank = r }
end

-- this class's enchants, cleaned of anything an older or broken save left (slot -> { key, rank })
function TCF:EnchantState(class)
  local cd = self.db and self.db.classData and self.db.classData[class or self.db.class]
  if type(cd) ~= "table" then return {} end
  local t = cd.gearEnchant
  if type(t) ~= "table" then t = {}; cd.gearEnchant = t end
  for slot, e in pairs(t) do
    local ok = TCF.ENCHANT_GROUP[slot] and validEntry(slot, e)
    if not ok then t[slot] = nil
    elseif ok.key ~= e.key or ok.rank ~= e.rank then t[slot] = ok end
  end
  return t
end

-- the highest rank this cat's level allows
function TCF:EnchantLevelRank(class)
  local cd = self:CD(class)
  local L = min(60, tonumber(cd and cd.level) or 1)
  return min(TCF.ENCHANT_MAX_RANK, floor(L / TCF.ENCHANT_LEVEL_PER_RANK))
end

-- the enchant on a slot as it works now: line, rank data, rank (rank capped by the cat's level);
-- nil when the slot has none
function TCF:SlotEnchant(slot, class)
  local e = self:EnchantState(class)[slot]
  if not e then return nil end
  local line = TCF.ENCHANT_BY_KEY[e.key]
  local d, r = TCF.EnchantRankData(line, min(e.rank, self:EnchantLevelRank(class)))
  return line, d, r, e.rank
end

-- CombatStats hook (Gear.lua): each enchanted slot that has an item in it (with the comparison's
-- item in its slot, and the slot a two-hander empties left out) adds its stats to t
function TCF.EnchantStatTotals(self, class, eq, overrideItem, overrideSlot, cleared, t)
  local cd = self.db and self.db.classData and self.db.classData[class]
  local list = cd and cd.gearEnchant
  if type(list) ~= "table" or next(list) == nil then return end
  local cap = self:EnchantLevelRank(class)
  if cap < 1 then return end
  for slot, e in pairs(list) do
    local filled
    if slot == cleared then filled = false
    elseif slot == overrideSlot then filled = overrideItem ~= nil
    else filled = eq[slot] ~= nil and TCF.GEAR[eq[slot]] ~= nil end
    if filled and type(e) == "table" then
      local line = TCF.ENCHANT_BY_KEY[e.key]
      local d = line and line.slot == slot and TCF.EnchantRankData(line, min(tonumber(e.rank) or 0, cap))
      if d then for k, v in pairs(d.stats) do if t[k] then t[k] = t[k] + v end end end
    end
  end
end

---------------------------------------------------------------- formulas (Guild Quartermasters)
TCF.FORMULA_KEY = "ench_formula"
TCF.FORMULA_MARKS = { 300, 800, 1500, 3000, 6000, 10000 }
TCF.FORMULA_GUILD_RANK = { 1, 2, 3, 4, 5, 6 }   -- Initiate ... Master

function TCF:EnchantFormulaRank(class)
  if not self.db then return 0 end
  return min(TCF.ENCHANT_MAX_RANK, max(0, floor(tonumber(self:QuartermasterBought(TCF.FORMULA_KEY, class)) or 0)))
end
-- the highest rank this cat can put on now: formulas known and its level
function TCF:EnchantRankCap(class)
  return min(self:EnchantFormulaRank(class), self:EnchantLevelRank(class))
end

do
  -- one good that teaches the next rank each time it's bought; its name, price and guild rank follow
  -- the cat you're playing (a metatable reads them when the Quartermaster asks)
  local def = TCF.RegisterQuartermasterGood({
    key = TCF.FORMULA_KEY, name = "Enchanting Formulas", icon = "Trade_Engraving", kind = "recipe", limit = "repeat",
    rank = 1, marks = TCF.FORMULA_MARKS[1],
    desc = "Teaches the next rank of every enchant.",
    owned = function(self) return self:EnchantFormulaRank() >= TCF.ENCHANT_MAX_RANK end,
    onBuy = function(self)
      local r = self:EnchantFormulaRank()
      self:Print(string.format("You learned the rank %d enchanting formulas. Open the Forge from the Gear page to use them.", r), true)
    end,
  })
  local function nextRank() return min(TCF.ENCHANT_MAX_RANK, TCF:EnchantFormulaRank() + 1) end
  local dyn = {
    name = function() return string.format("Enchanting Formulas: Rank %d", nextRank()) end,
    marks = function() return TCF.FORMULA_MARKS[nextRank()] end,
    rank = function() return TCF.FORMULA_GUILD_RANK[nextRank()] end,
    desc = function()
      local r = nextRank()
      return string.format("Teaches the rank %d enchants for every slot. Your cat can use them from level %d. Use them in the Forge on the Gear page. Every guild's Quartermaster sells them, one rank at a time.",
        r, r * TCF.ENCHANT_LEVEL_PER_RANK)
    end,
  }
  for k in pairs(dyn) do rawset(def, k, nil) end
  setmetatable(def, { __index = function(_, k)
    local f = dyn[k]
    if f then
      local ok, v = pcall(f)
      if ok and v ~= nil then return v end
      return ({ name = "Enchanting Formulas", marks = TCF.FORMULA_MARKS[1], rank = 1, desc = "Teaches the next rank of every enchant." })[k]
    end
  end })
end

---------------------------------------------------------------- enchanting: costs
-- the cat's own gathered material of spot i (ore, leather or cloth)
local function familyMat(self, class, i)
  local f = TCF.FAMILIES[self:MainProf(class)]
  return f and f.ops[i] and f.ops[i][2]
end

-- Classic enchanting materials by rank
TCF.ENCHANT_RANK_MATS = {
  { { "strangedust", 4 }, { "magicess", 1 } },
  { { "souldust", 4 }, { "astraless", 1 } },
  { { "visiondust", 4 }, { "mysticess", 1 }, { "glowshard", 1 } },
  { { "dreamdust", 4 }, { "netheress", 2 }, { "radiantshard", 1 } },
  { { "illusiondust", 6 }, { "eternaless", 2 }, { "brilliantshard", 1 } },
  { { "illusiondust", 8 }, { "eternaless", 4 }, { "brilliantshard", 2 }, { "nexus", 1 } },
}
TCF.ENCHANT_RANK_SHARD = { "glimmershard", "lglimmershard", "glowshard", "radiantshard", "brilliantshard", "brilliantshard" }
TCF.ENCHANT_GOLD_MINUTES = function(r) return 10 + 5 * r end
TCF.ENCHANT_GOLD_FLOOR = function(r) return 5000 * 4 ^ (r - 1) end

-- what putting rank r of a line on a slot costs this cat: { gold = n, mats = { { key, n }, ... } }
function TCF:EnchantCost(slot, r, class)
  r = max(1, min(TCF.ENCHANT_MAX_RANK, floor(tonumber(r) or 1)))
  local group = TCF.ENCHANT_GROUP[slot] or "trim"
  local mats = {}
  for _, m in ipairs(TCF.ENCHANT_RANK_MATS[r]) do
    local n = m[2]
    -- weapon enchants take half again as much dust
    if group == "weapon" and m[1]:find("dust", 1, true) then n = math.ceil(n * 1.5) end
    mats[#mats + 1] = { m[1], n }
  end
  -- and one more shard of the rank's tier
  if group == "weapon" then
    local shard, found = TCF.ENCHANT_RANK_SHARD[r], false
    for _, m in ipairs(mats) do if m[1] == shard then m[2] = m[2] + 1; found = true end end
    if not found then mats[#mats + 1] = { shard, 1 } end
  end
  -- the cat's own ore, leather or cloth: tiers 4-6 for ranks 1-3, the raid tiers for ranks 4-6
  if r <= 3 then
    local k = familyMat(self, class, r + 3)
    if k then mats[#mats + 1] = { k, 30 * r } end
  else
    local tier = GROUP_TIER[group]
    local k = familyMat(self, class, tier)
    if k then mats[#mats + 1] = { k, ({ 20, 40, 80 })[r - 3] } end
    if r >= 5 then
      local k2 = familyMat(self, class, tier == 9 and 8 or tier == 8 and 7 or 8)
      if k2 then mats[#mats + 1] = { k2, r == 5 and 20 or 40 } end
    end
  end
  -- Trade Gold: minutes of what the cat's spots earn, never less than a floor
  local inc = 0
  if self.GatherIncome then
    if class and class ~= self.db.class and self.WithTradeClass then
      self:WithTradeClass(class, function() inc = self:GatherIncome() end)
    else
      inc = self:GatherIncome()
    end
  end
  local gold = max((tonumber(inc) or 0) * 60 * TCF.ENCHANT_GOLD_MINUTES(r), TCF.ENCHANT_GOLD_FLOOR(r))
  if gold ~= gold or gold == math.huge then gold = TCF.ENCHANT_GOLD_FLOOR(r) end
  return { gold = floor(gold), mats = mats }
end

-- "4 Strange Dust, 1 Greater Magic Essence, 30 Mithril Ore and 5,000 Trade Gold" (colour: red when short)
function TCF:EnchantCostText(cost, colour)
  local s = self:ProfState()
  local parts = {}
  for _, m in ipairs(cost.mats) do
    local short = colour and (s.mats[m[1]] or 0) < m[2]
    parts[#parts + 1] = (short and "|cffff5050" or "") .. TCF.MatCountText(m[1], m[2]) .. (short and "|r" or "")
  end
  local shortGold = colour and (s.gold or 0) < cost.gold
  parts[#parts + 1] = (shortGold and "|cffff5050" or "") .. TCF.FormatBig(cost.gold) .. " Trade Gold" .. (shortGold and "|r" or "")
  if #parts == 1 then return parts[1] end
  return table.concat(parts, ", ", 1, #parts - 1) .. " and " .. parts[#parts]
end

-- the best rank of a line this cat can put on now (nil: none)
function TCF:EnchantBestRank(key, class)
  local line = TCF.ENCHANT_BY_KEY[key]
  if not line then return nil end
  local _, r = TCF.EnchantRankData(line, self:EnchantRankCap(class))
  return r
end

-- why a line can't go on a slot at rank r now (nil: it can); r defaults to the best rank
function TCF:EnchantProblem(slot, key, r)
  local line = TCF.ENCHANT_BY_KEY[key]
  if not line or line.slot ~= slot then return "That enchant doesn't go on this slot." end
  local known = self:EnchantFormulaRank()
  if known < 1 then return "Learn the enchanting formulas first. Every guild's Quartermaster sells them for Guild Marks." end
  local first
  for i = 1, line.top do if line.ranks[i] then first = i; break end end
  r = r or self:EnchantBestRank(key)
  if not r then
    if first and first > known then return string.format("This enchant starts at rank %d. Learn the rank %d formulas first.", first, first) end
    return string.format("This enchant starts at rank %d, for cats of level %d and up.", first or 1, (first or 1) * TCF.ENCHANT_LEVEL_PER_RANK)
  end
  if not line.ranks[r] then return "That rank doesn't exist." end
  if r > known then return string.format("You need the rank %d formulas.", r) end
  if r > self:EnchantLevelRank() then return string.format("Rank %d needs a level %d cat.", r, r * TCF.ENCHANT_LEVEL_PER_RANK) end
  local cur = self:EnchantState()[slot]
  if cur and cur.key == key and cur.rank >= r then return "This slot already has that enchant." end
  local cost = self:EnchantCost(slot, r)
  local s = self:ProfState()
  for _, m in ipairs(cost.mats) do
    if (s.mats[m[1]] or 0) < m[2] then
      return string.format("You need %s (you have %s).", TCF.MatCountText(m[1], m[2]), TCF.Commas(floor(s.mats[m[1]] or 0)))
    end
  end
  if (s.gold or 0) < cost.gold then return string.format("You need %s Trade Gold.", TCF.FormatBig(cost.gold)) end
  return nil
end

-- puts an enchant on a slot (the best rank this cat can use unless r is given)
function TCF:ApplyEnchant(slot, key, r)
  r = r or self:EnchantBestRank(key)
  local why = self:EnchantProblem(slot, key, r)
  if why then return false, why end
  local cost = self:EnchantCost(slot, r)
  if not self:SpendGold(cost.gold) then return false, "Not enough Trade Gold." end
  local s = self:ProfState()
  for _, m in ipairs(cost.mats) do s.mats[m[1]] = (s.mats[m[1]] or 0) - m[2] end
  local state = self:EnchantState()
  state[slot] = { key = key, rank = r }
  local d = self:DepthState()
  d.enchants = (d.enchants or 0) + 1
  local data = TCF.ENCHANT_BY_KEY[key].ranks[r]
  local sl = TCF.GEAR_SLOT_BY_KEY[slot]
  self:Print(string.format("Enchanted your %s: |cff1eff00%s|r (%s).", sl and sl.name:lower() or slot, data.full, TCF.EnchantStatText(data.stats)), true)
  if self.PlaySound then self:PlaySound("buy") end
  self:MarkDirty()
  if self.RefreshAll then self:RefreshAll() end
  return true
end

-- takes an enchant off a slot (free; nothing comes back)
function TCF:RemoveEnchant(slot)
  local state = self:EnchantState()
  if not state[slot] then return false end
  state[slot] = nil
  self:MarkDirty()
  if self.RefreshAll then self:RefreshAll() end
  return true
end

-- Power the enchants add to this cat right now
function TCF:EnchantPower(class)
  class = class or self.db.class
  local cd = self:CD(class)
  local saved = cd.gearEnchant
  cd.gearEnchant = nil
  local without = self:CombatStats(class).power
  cd.gearEnchant = saved
  return self:CombatStats(class).power - without
end

---------------------------------------------------------------- the weapon's glow (Gear.lua's KEYWORD_TINT)
do
  local appearance = TCF.GearAppearance
  if appearance then
    function TCF:GearAppearance(class, override, ...)
      local out = appearance(self, class, override, ...)
      -- a party friend's cat (Party.lua draws it through a proxy with the friend's own gear): enchants
      -- aren't sent over the party protocol, so it must not take this cat's glow
      if self.GearEquipped ~= TCF.GearEquipped then return out end
      class = class or self.db.class
      local m = out and out.main
      local eq = self:GearEquipped(class)
      if m and eq.MAINHAND and m.id == "gear:" .. eq.MAINHAND then
        local _, d = self:SlotEnchant("MAINHAND", class)
        local tint = d and d.glow and TCF.KeywordTint and TCF.KeywordTint(d.glow)
        if tint then m.c2 = tint; m.enchanted = d.name end
      end
      return out
    end
  end
end

---------------------------------------------------------------- disenchanting
local function equippedCount(self, id, class)
  local n = 0
  for _, v in pairs(self:GearEquipped(class)) do if v == id then n = n + 1 end end
  return n
end

-- why an item can't be disenchanted (nil: it can)
function TCF:DisenchantProblem(id)
  local it = TCF.GEAR[id]
  if not it then return "There is no such item." end
  if it.crafted then return "Crafted gear can't be disenchanted. Sell it for Trade Gold instead." end
  if it.reforged then return "Reforged gear can't be disenchanted." end
  if (it.q or 0) < 2 or (it.q or 0) > 4 then return "Only Uncommon, Rare and Epic items can be disenchanted." end
  if (self:Bag()[id] or 0) - equippedCount(self, id) < 1 then return "You need a spare copy, one your cat isn't wearing." end
  return nil
end

-- what disenchanting an item gives: { { key, n }, ... } (random, like Classic)
function TCF.DisenchantRoll(it)
  local t, ti = TCF.DisenchantTier(it.ilvl)
  local q = it.q or 2
  if q >= 4 then
    if (it.ilvl or 0) >= TCF.NEXUS_ILVL then return { { "nexus", random() < 0.25 and 2 or 1 } } end
    return { { t.shard, random(2, 4) } }
  elseif q == 3 then
    if (it.ilvl or 0) >= TCF.NEXUS_ILVL and random() < 0.05 then return { { "nexus", 1 } } end
    return { { t.shard, 1 } }
  end
  local r = random()
  if r < 0.75 then return { { t.dust, random(1, 2) + (ti >= 4 and 1 or 0) } } end
  if r < 0.95 then return { { t.ess, random(1, 2) } } end
  return { { t.shard, 1 } }
end

local function disenchantOne(self, id)
  local it = TCF.GEAR[id]
  local bag = self:Bag()
  bag[id] = bag[id] - 1
  if bag[id] <= 0 then bag[id] = nil end
  local s = self:ProfState()
  local got = TCF.DisenchantRoll(it)
  for _, g in ipairs(got) do s.mats[g[1]] = (s.mats[g[1]] or 0) + g[2] end
  local d = self:DepthState()
  d.disenchanted = (d.disenchanted or 0) + 1
  return got
end
local function gotText(list)
  local parts = {}
  for _, g in ipairs(list) do
    parts[#parts + 1] = TCF.MatCountText(g[1], g[2])
  end
  return table.concat(parts, ", ")
end

function TCF:Disenchant(id)
  local why = self:DisenchantProblem(id)
  if why then return false, why end
  local it = TCF.GEAR[id]
  local got = disenchantOne(self, id)
  self:Print(string.format("Disenchanted %s: %s.", TCF.GearLink(it), gotText(got)), true)
  if self.PlaySound then self:PlaySound("loot") end
  if self.MatBagTrim then self:MatBagTrim() end
  self:MarkDirty()
  if self.RefreshAll then self:RefreshAll() end
  return true, got
end

-- the junk (Gear.lua TCF:JunkGear) that can be disenchanted: { [id] = copies }, count and
-- { all = Sell junk's everything-not-worn mode, later = copies of gear for later levels in it }.
-- (1.9.3) It follows Sell junk's list in both modes: once Equip best has nothing left to put on,
-- that is everything the cat isn't wearing (Legendaries can't be disenchanted anyway).
function TCF:DisenchantableJunk()
  local junk, _, _, _, info = self:JunkGear()
  local out, n, later = {}, 0, 0
  local level = self:CD().level or 1
  for id, c in pairs(junk) do
    local it = TCF.GEAR[id]
    if it and not it.crafted and not it.reforged and (it.q or 0) >= 2 and (it.q or 0) <= 4 then
      out[id] = c; n = n + c
      if (it.req or 0) > level and self:GearUsable(it, self.db.class) and not self:IsStarterWeapon(it, self.db.class) then later = later + c end
    end
  end
  return out, n, { all = info and info.all or false, later = later, class = self.db.class }
end

-- disenchants every piece of junk that can be: returns copies and the materials (key -> n).
-- (1.9.3) list and info, when given, are what the Forge's first click said (TCF:DisenchantableJunk):
-- only that goes, and never a worn copy or an item that can't be disenchanted.
function TCF:DisenchantJunk(list, info)
  local junk = list
  if not junk then
    local j, _, ji = self:DisenchantableJunk()
    junk, info = j, ji
  end
  info = info or {}
  if info.class and info.class ~= self.db.class then return 0, {} end   -- made for another class's bag
  local total, n = {}, 0
  for id, want in pairs(junk) do
    for _ = 1, want do
      if self:DisenchantProblem(id) then break end
      for _, g in ipairs(disenchantOne(self, id)) do total[g[1]] = (total[g[1]] or 0) + g[2] end
      n = n + 1
    end
  end
  if n == 0 then return 0, {} end
  local got = {}
  for k, v in pairs(total) do got[#got + 1] = { k, v } end
  table.sort(got, function(a, b) return a[1] < b[1] end)
  local what = TCF.Commas(n) .. (n == 1 and " item" or " items")
  if info.all then
    self:Print(string.format("Disenchanted %s your cat wasn't wearing: %s.", what, gotText(got)), true)
  else
    self:Print(string.format("Disenchanted %s of junk: %s.", what, gotText(got)), true)
  end
  if self.PlaySound then self:PlaySound("loot") end
  if self.MatBagTrim then self:MatBagTrim() end
  self:MarkDirty()
  if self.RefreshAll then self:RefreshAll() end
  return n, total
end

---------------------------------------------------------------- Guild Reforging
TCF.REFORGE_SUFFIX = 98
TCF.REFORGE = {
  [2] = { rank = 4, find = 1, daily = 2, marks = 1500,  coins = 150 },    -- Uncommon: Expert
  [3] = { rank = 6, find = 2, daily = 4, marks = 4000,  coins = 400 },    -- Rare: Master
  [4] = { rank = 7, find = 3, daily = 8, marks = 10000, coins = 1200 },   -- Epic: Grand Master
}

-- the Reforged version of a found item (made when first needed; nil for an item that can't have one)
function TCF.ReforgedGear(baseId)
  baseId = tonumber(baseId)
  if not baseId then return nil end
  local id = TCF.SUFFIX_ID_BASE + baseId * 100 + TCF.REFORGE_SUFFIX
  if TCF.GEAR[id] then return TCF.GEAR[id] end
  local b = TCF.GEAR[baseId]
  if not b or b.crafted or b.suffix or b.reforged or b.custom or baseId >= TCF.CUSTOM_ID_BASE then return nil end
  local parts = {}
  for k, v in (b.statStr or ""):gmatch("(%a+)=([%d%.]+)") do
    v = tonumber(v)
    if k ~= "spd" then
      if v >= 5 or v == floor(v) then v = max(v + 1, floor(v * 1.10 + 0.5)) else v = floor(v * 11 + 0.5) / 10 end
    end
    parts[#parts + 1] = k .. "=" .. v
  end
  local it = { id = id, name = "Reforged " .. b.name, icon = b.icon, q = b.q, ilvl = (b.ilvl or 1) + 2, req = b.req or 1,
    slot = b.slot, sub = b.sub, statStr = table.concat(parts, ","), tier = b.tier or 0, boss = b.boss or 0, dc = 0,
    cls = b.cls, flavor = b.flavor, base = baseId, suffix = TCF.REFORGE_SUFFIX, reforged = true }
  -- never loot: it isn't in any loot pool or the gear list, only in TCF.GEAR
  TCF.GEAR[id] = it
  -- counts as its plain item for item sets (ItemSets.lua)
  if TCF.SET_OF and TCF.SET_OF[baseId] then TCF.SET_OF[id] = TCF.SET_OF[baseId] end
  return it
end

-- the rare find a Reforge takes: the cat's own gathering's, by the item's quality
function TCF:ReforgeCatalyst(q)
  local def = TCF.REFORGE[q]
  local list = TCF.RARE_FINDS and TCF.RARE_FINDS[self:MainProf()]
  return def and list and list[def.find] and list[def.find].key
end
-- the guild's daily materials (any of its specializations'), most first
function TCF:ReforgeDailyMats()
  local s = self:ProfState()
  local out = {}
  for _, sp in ipairs((TCF.SPECS or {})[self:CraftProf()] or {}) do out[#out + 1] = sp.daily end
  table.sort(out, function(a, b) return (s.mats[a] or 0) > (s.mats[b] or 0) end)
  return out
end
local function dailyHave(self)
  local s, n = self:ProfState(), 0
  for _, k in ipairs(self:ReforgeDailyMats()) do n = n + floor(s.mats[k] or 0) end
  return n
end

-- why an item can't be reforged (nil: it can)
function TCF:ReforgeProblem(id)
  local it = TCF.GEAR[id]
  if not it then return "There is no such item." end
  if it.reforged then return "This item is already reforged. Each item can be reforged once." end
  if it.crafted then return "Crafted gear can't be reforged. Your crafts can come out as a Masterwork instead." end
  if it.suffix then return "Items with a random bonus (like \"of the Monkey\") can't be reforged." end
  if it.custom or it.placeholder or it.retired or id >= TCF.CUSTOM_ID_BASE then return "This item can't be reforged." end
  local def = TCF.REFORGE[it.q or 0]
  if not def then return "Only Uncommon, Rare and Epic items you found can be reforged." end
  if (self:Bag()[id] or 0) < 1 then return "You don't have this item." end
  local craft = self:CraftProf()
  local guild = TCF.GUILDS[craft]
  if not guild then return "Only a crafting guild has a forge." end
  if self:GuildRank(craft) < def.rank then
    return string.format("%s reforges %s items for %s rank and up.", guild.name, TCF.RARITY[it.q].name or "these", TCF.GUILD_RANKS[def.rank].name)
  end
  if not TCF.ReforgedGear(id) then return "This item can't be reforged." end
  local cat = self:ReforgeCatalyst(it.q)
  local s = self:ProfState()
  if not cat or (s.mats[cat] or 0) < 1 then
    local m = cat and TCF.MAT_BY_KEY[cat]
    return string.format("You need 1 %s as the catalyst.", m and m.name or "rare find")
  end
  if dailyHave(self) < def.daily then return string.format("You need %d of your guild's daily materials (you have %d).", def.daily, dailyHave(self)) end
  local marks = self:GuildMarks(craft)
  if marks < def.marks then return string.format("You need %s Guild Marks (you have %s).", TCF.Commas(def.marks), TCF.Commas(marks)) end
  if (self.db.coins or 0) < def.coins then return string.format("The forge fee is %s TapCoins.", TCF.Commas(def.coins)) end
  return nil
end

-- the price as text, red where the cat is short (it: the item)
function TCF:ReforgeCostText(it, colour)
  local def = TCF.REFORGE[it.q or 0]
  if not def then return "" end
  local s = self:ProfState()
  local cat = self:ReforgeCatalyst(it.q)
  local m = cat and TCF.MAT_BY_KEY[cat]
  local function c(short, text) return (colour and short) and ("|cffff5050" .. text .. "|r") or text end
  local craft = self:CraftProf()
  local dailyName = "daily materials"
  return table.concat({
    c((s.mats[cat or ""] or 0) < 1, "1 " .. (m and m.name or "rare find")),
    c(dailyHave(self) < def.daily, def.daily .. " " .. dailyName),
    c(self:GuildMarks(craft) < def.marks, TCF.Commas(def.marks) .. " Guild Marks"),
  }, ", ") .. " and " .. c((self.db.coins or 0) < def.coins, TCF.Commas(def.coins) .. " TapCoins")
end

-- reforges one copy (the worn one first, so the cat is stronger right away)
function TCF:Reforge(id)
  local why = self:ReforgeProblem(id)
  if why then return false, why end
  local it = TCF.GEAR[id]
  local def = TCF.REFORGE[it.q]
  local rf = TCF.ReforgedGear(id)
  if not self:SpendCoins(def.coins) then return false, "Not enough TapCoins." end
  local craft = self:CraftProf()
  self:SpendGuildMarks(craft, def.marks)
  local s = self:ProfState()
  local cat = self:ReforgeCatalyst(it.q)
  s.mats[cat] = s.mats[cat] - 1
  local need = def.daily
  for _, k in ipairs(self:ReforgeDailyMats()) do
    local take = min(need, floor(s.mats[k] or 0))
    if take > 0 then s.mats[k] = s.mats[k] - take; need = need - take end
    if need <= 0 then break end
  end
  local bag = self:Bag()
  bag[id] = bag[id] - 1
  if bag[id] <= 0 then bag[id] = nil end
  bag[rf.id] = (bag[rf.id] or 0) + 1
  -- a worn copy is swapped in place
  local eq = self:GearEquipped()
  for _, sl in ipairs(TCF.GEAR_SLOTS) do
    if eq[sl.key] == id then eq[sl.key] = rf.id; break end
  end
  local d = self:DepthState()
  d.reforged = (d.reforged or 0) + 1
  self.db.stats.reforged = (tonumber(self.db.stats.reforged) or 0) + 1
  self:Print(string.format("%s reforged your item: %s.", TCF.GUILDS[craft].name, TCF.GearLink(rf)), true)
  if self.PlaySound then self:PlaySound("rare") end
  self:MarkDirty()
  if self.RefreshAll then self:RefreshAll() end
  return true, rf
end

-- every item in this cat's bag the forge could take (whether or not it can pay), best first
function TCF:ReforgeCandidates()
  local out = {}
  for id, n in pairs(self:Bag()) do
    local it = TCF.GEAR[id]
    if it and n > 0 and TCF.REFORGE[it.q or 0] and not it.reforged and not it.crafted and not it.suffix
      and not it.custom and not it.placeholder and not it.retired and id < TCF.CUSTOM_ID_BASE then
      out[#out + 1] = it
    end
  end
  table.sort(out, function(a, b)
    if a.q ~= b.q then return a.q > b.q end
    if a.ilvl ~= b.ilvl then return a.ilvl > b.ilvl end
    return a.name < b.name
  end)
  return out
end

-- reforged items every cat on the account has (bag), for the Forge's count
function TCF:ReforgedCount()
  local n = 0
  for _, cd in pairs(self.db.classData or {}) do
    if type(cd) == "table" and type(cd.bag) == "table" then
      for id, c in pairs(cd.bag) do
        local g = TCF.GEAR[id]
        if g and g.reforged and type(c) == "number" and c > 0 then n = n + c end
      end
    end
  end
  return n
end

-- Compendium and item sets (one line in their ownedGear): a reforged item counts as its plain item
function TCF.ReforgedBasesInto(set)
  local add = {}
  for id in pairs(set) do
    local g = TCF.GEAR[id]
    if g and g.reforged and g.base then add[#add + 1] = g.base end
  end
  for _, b in ipairs(add) do set[b] = true end
  return set
end

---------------------------------------------------------------- sell value, item sets, tooltips
do
  local sellValue = TCF.GearSellValue
  function TCF:GearSellValue(it, ...)
    if it and it.reforged and it.base and TCF.GEAR[it.base] then return sellValue(self, TCF.GEAR[it.base], ...) end
    return sellValue(self, it, ...)
  end
  -- a reforged piece is its plain piece in the set's list of members
  local worn = TCF.SetPiecesWorn
  if worn then
    function TCF:SetPiecesWorn(si, class, eq)
      local n, seen = worn(self, si, class, eq)
      local add = {}
      for id in pairs(seen) do
        local g = TCF.GEAR[id]
        if g and g.reforged and g.base then add[#add + 1] = g.base end
      end
      for _, b in ipairs(add) do seen[b] = true end
      return n, seen
    end
  end
  local tip = TCF.GearTooltip
  if tip then
    function TCF:GearTooltip(tt, it, class, ...)
      tip(self, tt, it, class, ...)
      if it and it.reforged then
        tt:AddLine("Reforged by your guild: about 10% more stats and 2 more item levels than the plain item. It sells for the same as the plain item.", 0.4, 1, 0.8, true)
      end
    end
  end
end

---------------------------------------------------------------- materials: where from, what for
do
  -- every material an enchant can take, with the lowest rank that takes it
  local USES = {}
  local function note(k, r) if not USES[k] or USES[k] > r then USES[k] = r end end
  for r, list in ipairs(TCF.ENCHANT_RANK_MATS) do for _, m in ipairs(list) do note(m[1], r) end end
  for r, k in ipairs(TCF.ENCHANT_RANK_SHARD) do note(k, r) end
  for _, f in pairs(TCF.FAMILIES) do
    for r = 1, TCF.ENCHANT_MAX_RANK do
      if r <= 3 then note(f.ops[r + 3][2], r)
      else for _, tier in ipairs({ 7, 8, 9 }) do if f.ops[tier] then note(f.ops[tier][2], 4) end end end
    end
  end
  TCF.ENCHANT_MAT_USES = USES
  local used = TCF.MatUsedInRecipe
  if used then
    TCF.MatUsedInRecipe = function(key, ...)
      if USES[key] then return true end
      return used(key, ...)
    end
  end
  local uses = TCF.MatUses
  if uses then
    TCF.MatUses = function(self, key, ...)
      local out = uses(self, key, ...)
      if USES[key] then out[#out + 1] = string.format("Enchanting (rank %d and up)", USES[key]) end
      local rf
      for q, def in pairs(TCF.REFORGE) do
        for _, list in pairs(TCF.RARE_FINDS or {}) do if list[def.find] and list[def.find].key == key then rf = true end end
      end
      if TCF.DAILY_MATS and TCF.DAILY_MATS[key] then rf = true end
      if rf then out[#out + 1] = "Guild Reforging" end
      return out
    end
  end
  local source = TCF.MatSource
  if source then
    TCF.MatSource = function(self, key, ...)
      if TCF.ENCHANT_MAT_BY_KEY[key] then
        return "Disenchanting spare Uncommon, Rare and Epic gear (the Forge, on the Gear page)", "Disenchanting"
      end
      return source(self, key, ...)
    end
  end
  local matTab = TCF.MatTab
  if matTab then
    TCF.MatTab = function(key, ...)
      if TCF.ENCHANT_MAT_BY_KEY[key] then return "rare" end
      return matTab(key, ...)
    end
  end
end

---------------------------------------------------------------- saves
-- Masterwork and Reforged items are made when first needed; a save that has them makes them again
-- at load, and every cat's enchants are cleaned of anything broken.
function TCF:RestoreForgedGear()
  if not (self.db and type(self.db.classData) == "table") then return 0 end
  local n = 0
  local function restore(id)
    id = tonumber(id)
    if not id or id < TCF.SUFFIX_ID_BASE or TCF.GEAR[id] then return end
    local suffix = id % 100
    local base = floor((id - TCF.SUFFIX_ID_BASE) / 100)
    if suffix == TCF.REFORGE_SUFFIX and TCF.ReforgedGear(base) then n = n + 1
    elseif suffix == TCF.MASTERWORK_SUFFIX and TCF.MasterworkGear and TCF.GEAR[base] and TCF.GEAR[base].crafted
      and TCF.MasterworkGear(base) then n = n + 1 end
  end
  for cls, cd in pairs(self.db.classData) do
    if type(cd) == "table" then
      if type(cd.bag) == "table" then for id in pairs(cd.bag) do restore(id) end end
      if type(cd.gear) == "table" then for _, id in pairs(cd.gear) do restore(id) end end
      if cd.gearEnchant ~= nil then self:EnchantState(cls) end
    end
  end
  return n
end
do
  local init = TCF.InitDB
  if init then
    function TCF:InitDB(...)
      local a, b, c = init(self, ...)
      pcall(self.RestoreForgedGear, self)
      return a, b, c
    end
  end
end
