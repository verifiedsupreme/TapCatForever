-- TapCatForever: cosmetic slots added in 1.6 (shoulders, racial accessory) and the registry for
-- themed cosmetic sets. Each set is one generated file, Sets/<Name>.lua (tools/sets/<set>.py, see
-- tools/sets/README.md), that calls TCF.AddCosmeticSet with its drawings, items and animations.
-- Set pieces are cosmetic only: each is guaranteed from one Adventure boss until you own it
-- (TCF.BOSS_COSMETICS, read by Adventure.lua).
local ADDON, TCF = ...

---------------------------------------------------------------- slots
local function addSlot(def, after)
  if TCF.SLOT_BY_KEY[def.key] then return end
  local pos = #TCF.SLOTS + 1
  for i, s in ipairs(TCF.SLOTS) do if s.key == after then pos = i + 1 end end
  table.insert(TCF.SLOTS, pos, def)
  TCF.SLOT_BY_KEY[def.key] = def
end
-- shoulders: pauldrons drawn on both shoulders (real shoulder gear shows there too)
addSlot({ key = "shoulder", name = "Shoulders", icon = "INV_Shoulder_02" }, "back")
-- the racial heritage accessory has its own slot, so it can be worn together with an accessory
addSlot({ key = "race", name = "Racial", icon = "Achievement_Character_Orc_Male",
  desc = "Your race's accessory (tusks, horns, ears...). Worn together with an accessory. Hide it with \"Show racial accessory\" in Settings." }, "acc")
for _, it in ipairs(TCF.ITEM_LIST) do
  if it.source == "race" then it.slot = "race" end
end

-- saves from before 1.6 wore the racial piece in the accessory slot: move it to its own slot
function TCF:MigrateRaceSlot(db)
  for _, lo in pairs(db.loadouts or {}) do
    local it = lo.acc and TCF.ITEMS[lo.acc]
    if it and it.slot == "race" then
      lo.race = lo.race or lo.acc
      lo.acc = nil
    end
  end
end

---------------------------------------------------------------- cosmetic sets
TCF.COSMETIC_SETS = TCF.COSMETIC_SETS or {}
TCF.COSMETIC_SET_BY_KEY = TCF.COSMETIC_SET_BY_KEY or {}
TCF.BOSS_COSMETICS = TCF.BOSS_COSMETICS or {}   -- Adventure boss name -> { item id, ... }
TCF.VEC_ANIM = TCF.VEC_ANIM or {}

-- what the Compendium calls each slot in a set line
local PIECE_WORD = { head = "helm", shoulder = "shoulders", chest = "chest", back = "cape", main = "weapon", off = "off hand", effect = "aura" }

-- def = { key, name, zone (Adventure tier key) or foreverDungeon (a WoW: Forever dungeon's key, 1.8.x), vec = { [VEC key] = entry }, pieces = {
--   { id, slot, art, name, rarity, icon, boss, word, anim = { layers }, fx = { layer, anim } } } }
function TCF.AddCosmeticSet(def)
  -- loading a set again (a preview of a new build) replaces it
  local old = TCF.COSMETIC_SET_BY_KEY[def.key]
  if old then
    for _, it in ipairs(old.items) do
      TCF.ITEMS[it.id] = nil
      for i = #TCF.ITEM_LIST, 1, -1 do if TCF.ITEM_LIST[i] == it then table.remove(TCF.ITEM_LIST, i) end end
      for _, list in pairs(TCF.BOSS_COSMETICS) do
        for i = #list, 1, -1 do if list[i] == it.id then table.remove(list, i) end end
      end
    end
    for i = #TCF.COSMETIC_SETS, 1, -1 do if TCF.COSMETIC_SETS[i] == old then table.remove(TCF.COSMETIC_SETS, i) end end
  end
  for k, e in pairs(def.vec or {}) do TCF.VEC[k] = e end
  -- (1.7.12) a dungeon's set comes from finishing that real dungeon in WoW (RealDungeons.lua), all at
  -- once; only a raid's set (Molten Core) still drops from its Adventure bosses
  local tier
  for _, t in ipairs(TCF.TIERS or {}) do if t.key == def.zone then tier = t end end
  def.realDungeon = (tier and not tier.raid) and def.zone or nil
  -- (1.8.x) a WoW: Forever dungeon's set (RealDungeons.lua TCF.FOREVER_DUNGEONS): no Adventure zone, given
  -- whole for finishing that dungeon; its pieces name that dungeon's real bosses (only shown as flavour)
  if def.foreverDungeon then def.realDungeon = def.foreverDungeon end
  -- (1.9.0) a real raid boss's set (Onyxia's Brood): realRaid is the raid's tier key but the set has no
  -- Adventure zone, so its pieces never drop in Adventure; it is given whole only for killing that raid's
  -- last boss in WoW (RealDungeons.lua, the same last-boss check as the dungeons)
  if def.realRaid then def.zone = nil; def.realDungeon = def.realRaid end
  def.items = {}
  for _, p in ipairs(def.pieces) do
    assert(not TCF.ITEMS[p.id], "duplicate item " .. p.id)
    local it = { id = p.id, slot = p.slot, art = p.art, name = p.name, rarity = p.rarity, c1 = { 1, 1, 1 }, c2 = { 1, 1, 1 },
      icon = p.icon, source = "set", set = def.key, bossName = p.boss, word = p.word or PIECE_WORD[p.slot],
      craftSet = def.prof,    -- (1.7.0) a crafted set's piece: made by that profession (ProfSets.lua)
      chestSet = def.chest,   -- (1.7.12) a chest set's piece: chests drop it (Core.lua TCF:RollItem)
      faireSet = def.faire,   -- (1.8.0) a Faire set's piece: Sayge's Darkmoon Deck gives it (FaireContent.lua)
      giftSet = def.gift,     -- (2.0) a giveaway set's piece: only a TapCat Discord giveaway gives it (Gifts.lua)
      arts = p.arts,          -- (1.8.0) a tap effect with more than one sprite (CatVector.lua picks one per burst)
      realDungeon = def.realDungeon }   -- (1.7.12) given for finishing that real dungeon
    -- bossName, not boss: gear items use it.boss as a number (an index into a tier's bosses)
    it.price = TCF.RARITY[it.rarity].price
    if p.slot == "effect" then
      TCF.FX[p.art] = TCF.FX[p.art] or p.fx or { layer = "back", anim = "pulse" }
      it.fxLayer, it.fxAnim = TCF.FX[p.art].layer, TCF.FX[p.art].anim
    end
    TCF.ITEMS[it.id] = it
    TCF.ITEM_LIST[#TCF.ITEM_LIST + 1] = it
    if p.anim then TCF.VEC_ANIM[p.art] = p.anim end
    if p.boss and not def.realDungeon then
      local list = TCF.BOSS_COSMETICS[p.boss] or {}
      TCF.BOSS_COSMETICS[p.boss] = list
      list[#list + 1] = it.id
    end
    def.items[#def.items + 1] = it
  end
  TCF.COSMETIC_SETS[#TCF.COSMETIC_SETS + 1] = def
  TCF.COSMETIC_SET_BY_KEY[def.key] = def
  return def
end

-- (1.7.12) the chests that can drop a chest set of this rarity: "Cat Treat Pouches, Adventurer's Strongboxes and Heroic Caches"
function TCF:ChestSetSources(rarity)
  local names = {}
  for _, ch in ipairs(TCF.CHESTS or {}) do
    -- (1.8.0) not the Cat Treat Pouch, which no longer drops (old ones still can hold a piece)
    if not ch.gearOnly and not ch.legacy and ((ch.weights or {})[rarity] or 0) > 0 then names[#names + 1] = ch.plural or ch.name end
  end
  if #names == 0 then return "chests" end
  if #names == 1 then return names[1] end
  return table.concat(names, ", ", 1, #names - 1) .. " and " .. names[#names]
end

-- owned pieces and the size of a set
function TCF:CosmeticSetProgress(key)
  local def = TCF.COSMETIC_SET_BY_KEY[key]
  if not def then return 0, 0 end
  local n = 0
  for _, it in ipairs(def.items) do if self.db and self.db.owned[it.id] then n = n + 1 end end
  return n, #def.items
end

-- how-to-get lines for a set piece (Compendium and tooltips):
--   Adventure: Ragnaros in Molten Core always drops it until you own it
--   Molten Core set (2/6), cosmetic only: helm from Ragnaros, shoulders from Golemagg the Incinerator, ...
-- The first line only when Adventure.lua does not give its own line for TCF.BOSS_COSMETICS
-- (TCF:BossCosmeticSources), so a piece never lists its boss twice.
function TCF:CosmeticSetLines(it)
  local def = it and TCF.COSMETIC_SET_BY_KEY[it.set]
  if not def then return {} end
  local zone
  for _, t in ipairs(TCF.TIERS or {}) do if t.key == def.zone then zone = t.name end end
  local fd = def.foreverDungeon and TCF.FOREVER_DUNGEON_BY_KEY and TCF.FOREVER_DUNGEON_BY_KEY[def.foreverDungeon]
  if fd then zone = fd.name end
  local out = {}
  -- (1.8.0) the Darkmoon Carnival set: featured Epics from Sayge's Darkmoon Deck (FaireContent.lua)
  if def.faire and self.FaireSetLines then return self:FaireSetLines(it, def) end
  -- (2.0) the TapCat Discord Party set: only for winners of a TapCat Discord giveaway (Gifts.lua)
  if def.gift then
    local have, total = self:CosmeticSetProgress(def.key)
    out[1] = TCF.GIFT_HOW or "Win a TapCat Discord giveaway"
    local words = {}
    for _, p in ipairs(def.items) do
      words[#words + 1] = (self.db and self.db.owned[p.id] and "|cff40ff40" or "") .. p.word .. (self.db and self.db.owned[p.id] and "|r" or "")
    end
    out[2] = string.format("%s set (%d/%d), cosmetic only: %s. The whole set comes at once, for all your cats", def.name, have, total, table.concat(words, ", "))
    return out
  end
  if def.realDungeon then
    -- (1.7.12) the whole set at once, for finishing the real dungeon (RealDungeons.lua)
    local have, total = self:CosmeticSetProgress(def.key)
    -- (1.7.17 hotfix) only the last boss finishes a run
    out[1] = string.format("In WoW: defeat %s with TapCatForever on to get the whole set at once",
      TCF.DungeonFinishText and TCF.DungeonFinishText(def.realDungeon) or ("the last boss of " .. (zone or def.name)))
    local words = {}
    for _, p in ipairs(def.items) do
      words[#words + 1] = (self.db and self.db.owned[p.id] and "|cff40ff40" or "") .. p.word .. (self.db and self.db.owned[p.id] and "|r" or "")
    end
    out[2] = string.format("%s set (%d/%d), cosmetic only: %s", def.name, have, total, table.concat(words, ", "))
    return out
  end
  if def.chest then
    -- (1.7.12) a chest set: chests of its rarity drop its pieces
    local have, total = self:CosmeticSetProgress(def.key)
    out[1] = "Found in chests: " .. self:ChestSetSources(def.chest) .. " can drop it"
    local words = {}
    for _, p in ipairs(def.items) do
      words[#words + 1] = (self.db and self.db.owned[p.id] and "|cff40ff40" or "") .. p.word .. (self.db and self.db.owned[p.id] and "|r" or "")
    end
    out[2] = string.format("%s set (%d/%d), cosmetic only: %s", def.name, have, total, table.concat(words, ", "))
    return out
  end
  if it.bossName and not self.BossCosmeticSources then
    out[1] = string.format("Adventure: %s%s always drops it until you own it", it.bossName, zone and (" in " .. zone) or "")
  end
  local have, total = self:CosmeticSetProgress(def.key)
  if def.prof then
    -- (1.7.0) a crafted set: the recipe says what it takes (ProfSets.lua)
    if self.ProfSetLines then for _, l in ipairs(self:ProfSetLines(it)) do out[#out + 1] = l end end
    local words = {}
    for _, p in ipairs(def.items) do
      words[#words + 1] = (self.db and self.db.owned[p.id] and "|cff40ff40" or "") .. p.word .. (self.db and self.db.owned[p.id] and "|r" or "")
    end
    out[#out + 1] = string.format("%s set (%d/%d), cosmetic only: %s%s", def.name, have, total, table.concat(words, ", "),
      def.title and (". The whole set gives the title " .. def.title) or "")
    return out
  end
  local parts = {}
  for _, p in ipairs(def.items) do
    parts[#parts + 1] = (self.db and self.db.owned[p.id] and "|cff40ff40" or "") .. p.word .. " from " .. (p.bossName or "?")
      .. (self.db and self.db.owned[p.id] and "|r" or "")
  end
  out[#out + 1] = string.format("%s set (%d/%d), cosmetic only: %s", def.name, have, total, table.concat(parts, ", "))
  return out
end
