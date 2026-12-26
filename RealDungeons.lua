-- TapCatForever: what finishing a real dungeon in WoW gives (1.7.12). A run is finished when its last
-- boss dies (1.7.17 hotfix: TCF.DUNGEON_FINAL_BOSSES below, Dungeons.lua).
-- Gear is earned inside TapCat (farm the bosses in Adventure); looks come from the real dungeons:
--  * the dungeon's cosmetic set (CosmeticSets.lua, a set whose zone is a dungeon), all six pieces at
--    once, the first time the cat you're playing finishes it
--  * the dungeon's companion cat (Companions.lua, a companion whose tier is the dungeon), once
--  * its real bosses' cosmetics (RealBosses.lua) and the rare run skins (Dungeons.lua), as before
-- A box pops up: "You completed Scarlet Monastery. Here's your reward", with the cat wearing the set.
-- A run is matched to its Adventure zone by the instance's map ID, then by its name. (1.8.x) WoW:
-- Forever's own dungeons (TCF.FOREVER_DUNGEONS below) have no Adventure zone but are places too: a
-- set naming one (foreverDungeon) is given the same way when its last boss dies.
local ADDON, TCF = ...

-- Classic map IDs (GetInstanceInfo's 8th value) -> Adventure tier key
TCF.INSTANCE_TIER = {
  [389] = "rfc", [43] = "wc", [36] = "dm", [33] = "sfk", [48] = "bfd", [34] = "stocks", [90] = "gnomer",
  [47] = "rfk", [189] = "sm", [129] = "rfd", [70] = "uld", [209] = "zf", [349] = "mara", [109] = "st",
  [230] = "brd", [229] = "brs", [429] = "dim", [289] = "scholo", [329] = "strat",
  [309] = "zg", [409] = "mc", [249] = "ony", [509] = "aq20", [469] = "bwl", [531] = "aq40", [533] = "naxx",
}
-- other names the game uses for a dungeon
local ALIASES = {
  ["the temple of atal'hakkar"] = "st", ["temple of atal'hakkar"] = "st", ["stormwind stockade"] = "stocks",
  ["deadmines"] = "dm", ["stockade"] = "stocks", ["gnomeregan"] = "gnomer",
}

local function tierByKey(key)
  for i, t in ipairs(TCF.TIERS or {}) do if t.key == key then return t, i end end
end
TCF.TierByKey = tierByKey

---------------------------------------------------------------- the last boss of each run
-- (1.7.17 hotfix) A real run counts as finished only when its last boss dies (Dungeons.lua). Each
-- boss: its English name, its NPC IDs (the number in its GUID, the same in every language) and its
-- Classic Era encounter IDs. Encounter IDs and their order: the game's DungeonEncounter table
-- (Classic Era, and WoW: Forever's where it has its own: 3584 for the Shade of Eranikus); NPC IDs:
-- Deadly Boss Mods' Classic modules (which list the same encounter IDs).
-- Places whose wings WoW runs as separate instances list one last boss per wing, and any of them
-- finishes a run there (each wing is a full run in WoW).
-- alt: other names the game uses for the boss (matched like its English name)
local function fb(name, npc, enc, wing, alt) return { name = name, npc = npc, enc = enc, wing = wing, alt = alt } end
TCF.DUNGEON_FINAL_BOSSES = {
  rfc    = { fb("Bazzalan", { 11519 }, { 2735 }) },
  wc     = { fb("Mutanus the Devourer", { 3654 }, { 592 }) },
  dm     = { fb("Edwin VanCleef", { 639 }, { 2747 }) },
  sfk    = { fb("Archmage Arugal", { 4275 }, { 2755 }) },
  bfd    = { fb("Aku'mai", { 4829 }, { 2767, 2910 }) },
  stocks = { fb("Bazil Thredd", { 1716 }, { 2760 }) },
  gnomer = { fb("Mekgineer Thermaplugg", { 7800 }, { 2772 }) },
  rfk    = { fb("Charlga Razorflank", { 4421 }, { 2778 }) },
  sm     = { fb("Bloodmage Thalnos", { 4543 }, { 2779 }, "in the Graveyard"), fb("Arcanist Doan", { 6487 }, { 447 }, "in the Library"),
             fb("Herod", { 3975 }, { 448 }, "in the Armory"), fb("High Inquisitor Whitemane", { 3977, 3976 }, { 450 }, "in the Cathedral") },
  rfd    = { fb("Amnennar the Coldbringer", { 7358 }, { 2785 }) },
  uld    = { fb("Archaedas", { 2748 }, { 554 }) },
  zf     = { fb("Chief Ukorz Sandscalp", { 7267, 7797 }, { 600 }) },
  mara   = { fb("Princess Theradras", { 12201 }, { 429 }) },
  st     = { fb("Shade of Eranikus", { 5709 }, { 493, 3584 }) },
  brd    = { fb("Emperor Dagran Thaurissan", { 9019 }, { 2790 }) },
  brs    = { fb("Overlord Wyrmthalak", { 9568 }, { 275 }, "in Lower Blackrock Spire"),
             fb("General Drakkisath", { 10363 }, { 3069 }, "in Upper Blackrock Spire") },
  dim    = { fb("Alzzin the Wildshaper", { 11492 }, { 346 }, "in Dire Maul East"), fb("Prince Tortheldrin", { 11486 }, { 361 }, "in Dire Maul West"),
             fb("King Gordok", { 11501 }, { 368 }, "in Dire Maul North") },
  scholo = { fb("Darkmaster Gandling", { 1853 }, { 2801 }) },
  strat  = { fb("Balnazzar", { 10812, 10813 }, { 478 }, "on the living side"), fb("Baron Rivendare", { 10440 }, { 484 }, "on the undead side") },
  zg     = { fb("Hakkar", { 14834 }, { 793 }) },
  mc     = { fb("Ragnaros", { 11502 }, { 672 }) },
  ony    = { fb("Onyxia", { 10184 }, { 1084 }) },
  aq20   = { fb("Ossirian the Unscarred", { 15339 }, { 723 }) },
  bwl    = { fb("Nefarian", { 11583 }, { 617 }) },
  aq40   = { fb("C'Thun", { 15589, 15727 }, { 717 }) },
  naxx   = { fb("Kel'Thuzad", { 15990 }, { 1114 }) },
}
---------------------------------------------------------------- WoW: Forever's own dungeons
-- (1.8.x) WoW: Forever's own dungeons have no Adventure zone, but each can have a cosmetic set of its
-- own (a set whose SET has foreverDungeon = "<key>", tools/sets/README.md), given whole for finishing
-- it, like the Classic dungeons' sets. Each: key, name, short (the Item Sets list's source column),
-- its map IDs (GetInstanceInfo's 8th value), level range and WoW zone, the bosses a set piece can
-- name (run order where known; optional and event bosses included) and its last boss: English name
-- (other names the game uses in alt), NPC IDs and encounter IDs. A run there is finished by its last
-- boss (matched like the Classic ones: encounter ID, the boss units' NPC IDs, the English name) or
-- by the group finder's completion. Sources: Forever's DungeonEncounter table, Method's guides,
-- Deadly Boss Mods. OrderIndex is not run order in several of them, so the last bosses are the ones
-- the guides name as final:
--  * Blackmaw Hold ends on Varrox Bleakhoof (3334), not the Unbound Spirit (3336, an event boss with
--    the highest OrderIndex, which 1.7.17 took for the last one)
--  * Krol'dok's last boss is Overlord Mugg in game, "Overseer Mugg" in the encounter table
--  * Alcaz Prison's last fight is Zarla Ober, who turns into Blazeroar (one encounter, 3409)
--  * Half-Pint Tavern (map 3002) is datamined and not out yet: only its encounter order is known, so
--    its last boss is a low-confidence guess. It is marked unreleased: a run there can still finish
--    on it, but nothing a player sees names it (no Real Dungeons row, no banner or chat hint about
--    its last boss, no set: its set waits on the fset/halfpint branch until the dungeon ships)
TCF.FOREVER_DUNGEONS = {
  { key = "thanes", name = "The Hall of Thanes", short = "Thanes", maps = { 3065 }, levels = "13-18", zone = "Dun Morogh",
    bosses = { "Faldrim Anvilmar", "Magmatus", "Plunder", "Durgen Dirgehammer" },
    last = fb("Durgen Dirgehammer", { 261319 }, { 3496 }) },
  { key = "lordaeron", name = "Ruins of Lordaeron", short = "Lordaeron", maps = { 2999 }, levels = "15-20", zone = "Tirisfal Glades",
    bosses = { "Witherfang", "The Baron", "Viktor the Vile", "The Abandoned", "Bjork", "Rath'mael" },
    last = fb("Rath'mael", { 250657 }, { 3354 }) },
  { key = "excav", name = "Excavation Site: Wetlands", short = "Excavation", maps = { 2998 }, levels = "24-29", zone = "Wetlands",
    bosses = { "Saltspine", "Shadetooth", "Highland Horror", "Relic Guardian" },
    last = fb("Relic Guardian", { 260326 }, { 3482 }) },
  { key = "dalaran", name = "City of Dalaran", short = "Dalaran", maps = { 2959 }, levels = "28-33", zone = "Alterac Mountains",
    bosses = { "Atrexis the Grave Knight", "Arcane Anomaly", "Arcanic Enigma", "Unstable Sentinel", "Fel Ancient", "Mana Devourer",
      "Lyn the Ignored", "Shade of the Archmage" },
    last = fb("Shade of the Archmage", { 246020 }, { 3303 }) },
  { key = "drowned", name = "The Drowned City", short = "Drowned", maps = { 2970 }, levels = "35-40", zone = "Stranglethorn Vale",
    bosses = { "Zul'Alai", "Var'Taka", "Primeval Elemental", "Captain Dreadrise", "Deathless Marrow", "Min'loth the Serpent" },
    last = fb("Min'loth the Serpent", { 260243 }, { 3479 }) },
  { key = "kroldok", name = "Krol'dok Stronghold", short = "Krol'dok", maps = { 3039 }, levels = "40-45", zone = "Riverglades",
    bosses = { "Slavecrusher Grox", "Twilight Commander Zarmok", "War Handler Ashka", "Nar'gurk", "Bossman Toof", "Overlord Mugg" },
    last = fb("Overlord Mugg", { 258968 }, { 3451 }, nil, { "Overseer Mugg" }) },
  { key = "alcaz", name = "Alcaz Prison", short = "Alcaz", maps = { 2994 }, levels = "48-53", zone = "Dustwallow Marsh",
    bosses = { "Tidemistress Ca'zass", "Overseer Wrex", "The Questioner", "Katerina the Cleaner", "Blazeroar" },
    last = fb("Blazeroar", { 255702 }, { 3409 }, nil, { "Zarla Ober" }) },
  { key = "blackmaw", name = "Blackmaw Hold", short = "Blackmaw", maps = { 2974 }, levels = "55-60", zone = "Azshara",
    bosses = { "Impaan the Imprisoner", "Bonesnout the Unbroken", "Withermaw", "Elder Shaman Bloodmane", "Clawbert", "Blackmaw Behemoth",
      "Unbound Spirit", "Varrox Bleakhoof" },
    last = fb("Varrox Bleakhoof", { 247234 }, { 3334 }) },
  { key = "shapers", name = "The Shaper's Terrace", short = "Shaper's", maps = { 3001 }, levels = "58-60", zone = "Un'Goro Crater",
    bosses = { "Titanosaur", "Izha'Rel", "Tor'Rel", "Thunderhoof", "Venomridge", "Direhorn Matriarch", "Cinder", "Snowtalon", "Bolt",
      "Vitrix", "Nanaya" },
    last = fb("Nanaya", { 261809 }, { 3502 }) },
  { key = "halfpint", name = "Half-Pint Tavern", short = "Half-Pint", maps = { 3002 }, unreleased = true,
    bosses = { "Deathulus", "Crushfist Bloodbreaker" },
    last = fb("Crushfist Bloodbreaker", {}, { 3371 }) },
}
TCF.FOREVER_DUNGEON_BY_KEY, TCF.FOREVER_DUNGEON_BY_MAP = {}, {}
for _, d in ipairs(TCF.FOREVER_DUNGEONS) do
  d.forever = true
  TCF.FOREVER_DUNGEON_BY_KEY[d.key] = d
  for _, m in ipairs(d.maps) do TCF.FOREVER_DUNGEON_BY_MAP[m] = d end
  -- its last boss is matched with the Classic ones (TCF:DungeonFinalBossKill below)
  TCF.DUNGEON_FINAL_BOSSES[d.key] = { d.last }
end
-- (1.7.17 hotfix, kept for older callers) map ID -> { last boss encounter ID, English name }
TCF.DUNGEON_OTHER_FINAL = {}
for _, d in ipairs(TCF.FOREVER_DUNGEONS) do
  for _, m in ipairs(d.maps) do TCF.DUNGEON_OTHER_FINAL[m] = { d.last.enc[1], d.last.name } end
end
-- The last boss of a Forever dungeon behind a won encounter ({ name, map, key }), or nil, by plain
-- encounter ID. mapId: the run's map ID (nil or -1 when hidden: then the encounter ID alone decides).
function TCF.DungeonOtherFinalKill(mapId, encounterID)
  if type(encounterID) ~= "number" or TCF.IsSecret(encounterID) then return nil end
  for _, d in ipairs(TCF.FOREVER_DUNGEONS) do
    for _, id in ipairs(d.last.enc) do
      if id == encounterID then
        local here = type(mapId) ~= "number" or mapId == -1
        for _, m in ipairs(d.maps) do if m == mapId then here = true end end
        if here then return { name = d.last.name, map = d.maps[1], key = d.key } end
      end
    end
  end
end

-- an Adventure tier or a Forever dungeon by its key (both have key and name; a Forever one has forever = true)
local function placeByKey(key)
  local t = tierByKey(key)
  if t then return t end
  return key and TCF.FOREVER_DUNGEON_BY_KEY[key]
end
TCF.RealDungeonPlace = placeByKey

local function normName(s) return (tostring(s):lower():gsub("[^%w]", "")) end
local FINAL_BY_ENC, FINAL_BY_NPC, FINAL_BY_NAME = {}, {}, {}
for key, list in pairs(TCF.DUNGEON_FINAL_BOSSES) do
  for _, b in ipairs(list) do
    b.tier = key
    for _, id in ipairs(b.enc) do FINAL_BY_ENC[id] = b end
    for _, id in ipairs(b.npc) do FINAL_BY_NPC[id] = b end
    FINAL_BY_NAME[normName(b.name)] = b
    for _, n in ipairs(b.alt or {}) do FINAL_BY_NAME[normName(n)] = b end
  end
end

-- The last boss behind a won encounter, or nil: by its encounter ID, then by the NPC IDs of the
-- units seen during it (npcs: { [npcID] = true }; works in every language), then by its English
-- name. tierKey: the run's place (nil when unknown: then any place's last boss counts). Secret
-- values are never compared: a secret ID or name is skipped. active: the encounter IDs started and
-- not ended yet ({ [id] = true }, RealBosses.lua): a last boss whose own encounter is still going
-- on was pulled together with this one (BRD's Emperor and Moira) and is not counted by its NPC ID.
function TCF:DungeonFinalBossKill(tierKey, encounterID, encounterName, npcs, active)
  local function fits(b) if b and (not tierKey or b.tier == tierKey) then return b end end
  local plainID = type(encounterID) == "number" and not TCF.IsSecret(encounterID)
  if plainID and FINAL_BY_ENC[encounterID] then
    return fits(FINAL_BY_ENC[encounterID])
  end
  local function stillFighting(b)
    for _, id in ipairs(b.enc) do
      if active and active[id] and not (plainID and id == encounterID) then return true end
    end
  end
  for npc in pairs(npcs or {}) do
    local b = fits(FINAL_BY_NPC[npc])
    if b and not stillFighting(b) then return b end
  end
  if type(encounterName) == "string" and not TCF.IsSecret(encounterName) then
    return fits(FINAL_BY_NAME[normName(encounterName)])
  end
end

-- "the last boss of The Deadmines (Edwin VanCleef)"; for a place with wings, each wing's last boss.
-- noWings: without the list of wings ("the last boss of a Scarlet Monastery wing"). nil for a place
-- with no known last boss, or (1.8.0) an unreleased Forever dungeon, whose last boss is only a guess.
function TCF.DungeonFinishText(tierKey, noWings)
  local list = tierKey and TCF.DUNGEON_FINAL_BOSSES[tierKey]
  local t = list and placeByKey(tierKey)
  if not t or t.unreleased then return nil end
  -- (1.9.0) a raid with one last boss: "Onyxia in Onyxia's Lair"
  if #list == 1 and t.raid then return string.format("%s in %s", list[1].name, t.name) end
  if #list == 1 then return string.format("the last boss of %s (%s)", t.name, list[1].name) end
  if noWings then return string.format("the last boss of a %s wing", t.name) end
  local parts = {}
  for i, b in ipairs(list) do parts[i] = b.name .. " " .. b.wing end
  local last = table.remove(parts)
  return string.format("the last boss of a %s wing (%s or %s)", t.name, table.concat(parts, ", "), last)
end

-- what finishes a run there, short: "Edwin VanCleef", or "a wing's last boss"
function TCF.DungeonFinishShort(tierKey)
  local list = tierKey and TCF.DUNGEON_FINAL_BOSSES[tierKey]
  if not list then return nil end
  local fd = TCF.FOREVER_DUNGEON_BY_KEY[tierKey]
  if fd and fd.unreleased then return nil end
  return #list == 1 and list[1].name or "a wing's last boss"
end

-- the place of a real run ({ id, name, type } from Dungeons.lua), or nil: its Adventure tier, or
-- (1.8.x) the WoW: Forever dungeon it is (TCF.FOREVER_DUNGEONS, forever = true, no tier index)
function TCF.RealDungeonTier(run)
  if not run then return nil end
  -- (1.7.17 hotfix) a run whose place was unknown takes it from the last boss it killed (Dungeons.lua)
  local key = (type(run.tierKey) == "string" and run.tierKey) or (type(run.id) == "number" and TCF.INSTANCE_TIER[run.id])
  if key then return tierByKey(key) or TCF.FOREVER_DUNGEON_BY_KEY[key] end
  local fd = type(run.id) == "number" and TCF.FOREVER_DUNGEON_BY_MAP[run.id]
  if fd then return fd end
  local name = type(run.name) == "string" and not TCF.IsSecret(run.name) and run.name:lower() or nil
  if not name then return nil end
  if ALIASES[name] then return tierByKey(ALIASES[name]) end
  for i, t in ipairs(TCF.TIERS or {}) do if t.name:lower() == name then return t, i end end
  -- a Forever dungeon by its name ("Excavation Site: Wetlands" before the Wetlands zone, "Dalaran")
  for _, d in ipairs(TCF.FOREVER_DUNGEONS) do
    local dn = d.name:lower()
    if dn == name or (#name >= 6 and (name:find(dn, 1, true) or dn:find(name, 1, true))) then return d end
  end
  -- "Scarlet Monastery Library", "Dire Maul - East"
  for i, t in ipairs(TCF.TIERS or {}) do
    local tn = t.name:lower()
    if #tn >= 6 and (name:find(tn, 1, true) or tn:find(name, 1, true)) then return t, i end
  end
end

-- everything a real dungeon gives: { tier, set (a COSMETIC_SETS def), companions = {}, bossItems = { { item, boss, chance } } }
-- (1.8.x) tierKey can be a Forever dungeon's key too (tier is then that dungeon: no companions)
function TCF:RealDungeonRewards(tierKey)
  local t = placeByKey(tierKey)
  if not t then return nil end
  local r = { tier = t, companions = {}, bossItems = {} }
  for _, def in ipairs(TCF.COSMETIC_SETS or {}) do
    if def.realDungeon == t.key then r.set = def end
  end
  if not t.raid and not t.forever then
    for _, c in ipairs(TCF.COMPANIONS or {}) do if c.tier == t.key then r.companions[#r.companions + 1] = c end end
  end
  for _, b in ipairs(TCF.REAL_BOSSES or {}) do
    if b.place == t.name then
      for _, w in ipairs(b.rewards) do
        local it = TCF.ITEMS[w.id]
        if it then r.bossItems[#r.bossItems + 1] = { item = it, boss = b.name, chance = w.chance } end
      end
    end
  end
  return r
end

-- every real dungeon (and Elwynn Forest's Hogger) with something to earn, in Adventure order, then
-- (1.8.x) WoW: Forever's own dungeons in level order
function TCF:RealDungeonList()
  local out = {}
  for _, t in ipairs(TCF.TIERS or {}) do
    local r = self:RealDungeonRewards(t.key)
    if r and (r.set or #r.companions > 0 or #r.bossItems > 0) then out[#out + 1] = r end
  end
  for _, d in ipairs(TCF.FOREVER_DUNGEONS) do
    -- (1.8.0) not an unreleased one (Half-Pint Tavern): nothing to earn there yet
    local r = not d.unreleased and self:RealDungeonRewards(d.key)
    if r and (r.set or #r.bossItems > 0) then out[#out + 1] = r end
  end
  return out
end

-- is this cosmetic earned in real WoW content (a dungeon set, a real boss's drop, a run skin)?
local realItems
function TCF:ItemFromRealDungeon(it)
  if not it then return false end
  if not realItems then
    realItems = {}
    for _, b in ipairs(TCF.REAL_BOSSES or {}) do for _, w in ipairs(b.rewards) do realItems[w.id] = true end end
  end
  if it.realDungeon or realItems[it.id] then return true end
  if it.source == "realboss" then return true end
  local g = it.get
  if g then for _, x in ipairs(g[1] and g or { g }) do if x.kind == "realdungeon" then return true end end end
  return false
end

-- Gives the run's dungeon set and companion to the cat you're playing; shows the reward box.
-- Returns true when anything was given. how: "boss" when the run's last boss just died (Dungeons.lua),
-- "lfg" for the group finder's completion. (1.9.0) A raid boss's set (realRaid, Onyxia's Brood) comes
-- only from that boss's own kill ("boss"), with the big-moment notice over the cat too.
function TCF:GrantRealDungeonReward(run, how)
  local t = TCF.RealDungeonTier(run)
  if not (t and self.db) then return false end
  local r = self:RealDungeonRewards(t.key)
  if not r then return false end
  local got = {}
  local reason = t.name .. " complete"
  local raidSet = r.set and r.set.realRaid
  if raidSet and how ~= "boss" then r.set = nil end
  if raidSet and r.set then reason = "In WoW: " .. (TCF.DungeonFinishText(t.key) or t.name) end
  if r.set then
    -- (1.9.2) the cat's kept set pieces (Core.lua TCF:InitOwned): an older version can't take them away
    local owner = self.db.classData and self.db.classData[self:OwnerClass()]
    local keep
    if type(owner) == "table" then
      if type(owner.setKeep) ~= "table" then owner.setKeep = {} end
      keep = owner.setKeep
    end
    for _, it in ipairs(r.set.items) do
      if not self.db.owned[it.id] then
        self.db.owned[it.id] = 1
        if self.NoteItemSource then self:NoteItemSource(it.id, reason) end
        got[#got + 1] = it
      end
      if keep then keep[it.id] = true end
    end
  end
  local comps = (self.CompanionEarnFromClear and not t.raid and not t.forever) and self:CompanionEarnFromClear(t.key, true, true) or {}
  if #got == 0 and #comps == 0 then
    -- (1.9.2) only in the log (and chat with that setting): on screen it read like the set unlocking again
    if r.set then self:Print(string.format("Nothing new from %s. This cat already has the whole %s set.", t.name, (r.set.name:gsub("^The ", "")))) end
    return false
  end
  local names = {}
  for _, it in ipairs(got) do names[#names + 1] = TCF.ItemLink(it) end
  for _, c in ipairs(comps) do names[#names + 1] = "|cffffd100" .. c.name .. "|r (companion)" end
  if raidSet and #got > 0 then
    -- (1.9.0) a raid boss's set: its own chat line and the big-moment notice (BossEffects.lua), its aura behind the cat
    local last = (TCF.DUNGEON_FINAL_BOSSES[t.key] or {})[1]
    self:Print(string.format("You defeated %s: %s", last and last.name or t.name, table.concat(names, ", ")), true)
    local aura
    for _, it in ipairs(r.set.items) do if it.slot == "effect" then aura = it end end
    if self.ShowEffectNotice and aura then
      self:ShowEffectNotice({ name = "the " .. r.set.name .. " set", art = aura.art, c1 = { 1, 1, 1 }, fxAnim = aura.fxAnim })
    end
  else
    self:Print(string.format("You completed %s: %s", t.name, table.concat(names, ", ")), true)
  end
  if self.PlaySound then self:PlaySound("ach") end
  if self.cat and self.cat.SetFaceFor then self.cat:SetFaceFor("sparkle", 3) end
  self:MarkDirty()
  if self.RefreshAll then self:RefreshAll() end
  self:ShowDungeonReward(t, r.set, got, comps)
  return true
end

---------------------------------------------------------------- the reward box
local function wearAll(self, items)
  for _, it in ipairs(items or {}) do
    if self.db.owned[it.id] and self:CanEquip(it) then
      if TCF.SLOT_BY_KEY[it.slot] and TCF.SLOT_BY_KEY[it.slot].look then self:LookOf()[it.slot] = it.id
      else self:GetLoadout()[it.slot] = it.id end
    end
  end
  if self.RefreshAll then self:RefreshAll() end
end

function TCF:ShowDungeonReward(t, set, items, comps)
  local U = TCF.UI
  local f = self.dungeonRewardWin
  if not f then
    f = CreateFrame("Frame", "TapCatForeverDungeonReward", UIParent, U.BT)
    f:SetSize(520, 330); f:SetPoint("CENTER", 0, 80)
    f:SetFrameStrata("DIALOG"); f:SetToplevel(true)
    f:EnableMouse(true); f:SetMovable(true); f:RegisterForDrag("LeftButton")
    f:SetScript("OnDragStart", f.StartMoving); f:SetScript("OnDragStop", f.StopMovingOrSizing)
    if f.SetBackdrop then f:SetBackdrop(U.BACKDROP_DIALOG) end
    if UISpecialFrames then tinsert(UISpecialFrames, "TapCatForeverDungeonReward") end
    local close = CreateFrame("Button", nil, f, "UIPanelCloseButton"); close:SetPoint("TOPRIGHT", -6, -6)
    f.title = U.Text(f, "GameFontNormalLarge", "", "CENTER"); f.title:SetPoint("TOP", 0, -20); f.title:SetWidth(480)
    f.sub = U.Text(f, "GameFontHighlight", "Here's your reward", "CENTER"); f.sub:SetPoint("TOP", f.title, "BOTTOM", 0, -6)
    -- the cat, wearing the set
    f.cat = TCF.CreateCat(f, 150, { preview = true })
    -- (1.9.1) feet where they were (its box ran 24..174 across, 70..220 down); a set piece that reaches
    -- past the cat's square is drawn smaller, under the title and clear of the reward rows
    f.cat.frame:SetPoint("BOTTOM", f, "TOPLEFT", 24 + 75, -220)
    f.cat.onLook = function(c) c:FitIn("Dungeon reward", 150, { top = 12, left = 12, right = 20, bottom = 30 }, "BOTTOM", false) end
    f.rows = {}
    for i = 1, 8 do
      local row = CreateFrame("Frame", nil, f); row:SetSize(300, 24)
      row:SetPoint("TOPLEFT", 196, -72 - (i - 1) * 26)
      row.icon = row:CreateTexture(nil, "ARTWORK"); row.icon:SetSize(22, 22); row.icon:SetPoint("LEFT")
      row.name = U.Text(row, "GameFontHighlight", "", "LEFT"); row.name:SetPoint("LEFT", row.icon, "RIGHT", 8, 0); row.name:SetWidth(266)
      f.rows[i] = row
    end
    f.note = U.Text(f, "GameFontDisableSmall", "", "LEFT"); f.note:SetPoint("BOTTOMLEFT", 24, 52); f.note:SetWidth(470)
    f.wear = U.Button(f, "Wear the set", 150, 26, function()
      wearAll(TCF, f.items); TCF:PlaySound("click"); f:Hide()
    end)
    f.wear:SetPoint("BOTTOMLEFT", 24, 18)
    f.ok = U.Button(f, "Close", 110, 26, function() f:Hide() end)
    f.ok:SetPoint("BOTTOMRIGHT", -24, 18)
    self.dungeonRewardWin = f
  end
  -- wear and preview the whole set the cat owns now (not only the pieces just given). (1.9.2) Only when
  -- this clear gave set pieces: a clear that gave only the companion shows the cat as it is.
  local wear = {}
  if set and #(items or {}) > 0 then
    for _, it in ipairs(set.items) do if self.db.owned[it.id] and self:CanEquip(it) then wear[#wear + 1] = it end end
  end
  f.items = wear
  f.title:SetText("You completed " .. t.name)
  -- (1.9.2) which cat got the set
  local cl = #(items or {}) > 0 and TCF.CLASS_BY_KEY and TCF.CLASS_BY_KEY[self:OwnerClass()]
  f.sub:SetText(cl and string.format("Here's your reward for your %s cat", cl.name) or "Here's your reward")
  local list = {}
  for _, it in ipairs(items or {}) do
    local col = TCF.RARITY[it.rarity] and TCF.RARITY[it.rarity].hex or "ffffffff"
    list[#list + 1] = { icon = TCF.Icon(it.icon), text = "|c" .. col .. it.name .. "|r" }
  end
  for _, c in ipairs(comps or {}) do
    list[#list + 1] = { icon = TCF.Icon("Ability_Mount_WhiteTiger"), text = "|cffffd100" .. c.name .. "|r  companion cat" }
  end
  for i, row in ipairs(f.rows) do
    local e = list[i]
    if e then row.icon:SetTexture(e.icon); row.name:SetText(e.text); row:Show() else row:Hide() end
  end
  -- the cat wearing what was just given
  local look = self:GetAppearance()
  for _, it in ipairs(wear) do look[it.slot] = it end
  f.cat:ApplyAppearance(look)
  f.wear:SetShown(#wear > 0)
  f.note:SetText(self:DungeonRewardNote(t, set, items, comps))
  f:Show()
  return f
end

-- (1.9.2) the reward box's note. Each cat earns a dungeon's set with its own clear, so the box says
-- which of your other cats already have the whole set (a clear on a new cat isn't the same set
-- unlocking again), and a clear that gave only the companion says this cat already has the set.
function TCF:DungeonRewardNote(t, set, items, comps)
  local setName = set and (set.name:gsub("^The ", ""))
  local finish = TCF.DungeonFinishText(t.key, true) or ("the last boss of " .. t.name)
  if set and #(items or {}) > 0 then
    local mine, others = self:OwnerClass(), {}
    for _, cl in ipairs(TCF.CLASSES) do
      local cd = cl.key ~= mine and self.db.classData[cl.key]
      local o = type(cd) == "table" and type(cd.owned) == "table" and cd.owned
      local all = o and true or false
      if o then for _, it in ipairs(set.items) do if not o[it.id] then all = false end end end
      if all then others[#others + 1] = cl.name end
    end
    if #others == 1 then
      return string.format("Your %s cat has this set too: each cat earns its own by defeating %s.", others[1], finish)
    elseif #others == 2 then
      return string.format("Your %s and %s cats have this set too: each cat earns its own by defeating %s.", others[1], others[2], finish)
    elseif #others > 2 then
      return string.format("%d of your other cats have this set too: each cat earns its own by defeating %s.", #others, finish)
    end
    return string.format("The %s set is cosmetic only. Defeat %s with another cat to give that cat the set too.", setName, finish)
  end
  if comps and #comps > 0 then
    local names = {}
    for i, c in ipairs(comps) do names[i] = c.name end
    local who = table.concat(names, " and ")
    local line = string.format("%s %s all your cats: choose %s in the Companion Cats window.", who, #names > 1 and "join" or "joins", #names > 1 and "them" or "it")
    local have = 0
    if set then for _, it in ipairs(set.items) do if self.db.owned[it.id] then have = have + 1 end end end
    if set and have == #set.items then
      line = line .. string.format(" This cat already has the %s set.", setName)
    end
    return line
  end
  return "Companion cats are shared by all your cats. Choose one in the Companion Cats window."
end

---------------------------------------------------------------- the Compendium's Real Dungeons page
-- One row per real dungeon: its name and progress, then an icon for everything it gives (the set's
-- pieces, its companion, its real bosses' drops). Last, the skins any real dungeon run can find.
local RD_ROWS, RD_H, RD_ICON = 16, 27, 22
function TCF:RefreshCompendiumReal(f, ctx)
  local view = f.realView
  if not view then
    local UI = TCF.UI
    view = CreateFrame("Frame", nil, f)
    view:SetPoint("TOPLEFT", 18, ctx.top); view:SetSize(ctx.width, RD_ROWS * RD_H)
    view.rows = {}
    for i = 1, RD_ROWS do
      local r = CreateFrame("Frame", nil, view); r:SetSize(ctx.width, RD_H - 2)
      r:SetPoint("TOPLEFT", 0, -(i - 1) * RD_H)
      r.bg = r:CreateTexture(nil, "BACKGROUND"); r.bg:SetAllPoints(); r.bg:SetColorTexture(0.25, 0.45, 0.8, i % 2 == 0 and 0.12 or 0.06)
      r.name = UI.Text(r, "GameFontNormal", nil, "LEFT"); r.name:SetPoint("LEFT", 6, 0); r.name:SetWidth(170)
      if r.name.SetWordWrap then r.name:SetWordWrap(false) end
      r.count = UI.Text(r, "GameFontHighlightSmall", nil, "RIGHT"); r.count:SetPoint("LEFT", 176, 0); r.count:SetWidth(34)
      -- (1.7.17 hotfix) hovering the name says which boss finishes a run there
      r:EnableMouse(true)
      r:SetScript("OnEnter", function(s)
        local how = s.tierKey and TCF.DungeonFinishText(s.tierKey)
        if not how then return end
        GameTooltip:SetOwner(s, "ANCHOR_RIGHT")
        GameTooltip:AddLine(s.tierName or "", 1, 0.82, 0)
        -- (1.8.x) a WoW: Forever dungeon: where it is and its levels
        local fd = TCF.FOREVER_DUNGEON_BY_KEY[s.tierKey]
        if fd then
          GameTooltip:AddLine(fd.zone and string.format("A WoW: Forever dungeon in %s, levels %s.", fd.zone, fd.levels or "?")
            or "A WoW: Forever dungeon.", 0.8, 0.8, 0.8, true)
        end
        GameTooltip:AddLine("In WoW: defeat " .. how .. " with TapCatForever on. Only the last boss finishes a run.", 1, 1, 1, true)
        -- (1.9.1) a raid: every boss there gives a Raider's Hoard once a week (Dungeons.lua)
        local t = TCF.TierByKey(s.tierKey)
        if t and t.raid then
          GameTooltip:AddLine("Every boss here also gives a Raider's Hoard, once a week for each boss on each character.", 0.64, 0.21, 0.93, true)
        end
        GameTooltip:Show()
      end)
      r:SetScript("OnLeave", function() GameTooltip:Hide() end)
      r.icons = {}
      for k = 1, 20 do
        local b = CreateFrame("Button", nil, r); b:SetSize(RD_ICON, RD_ICON)
        b:SetPoint("LEFT", 218 + (k - 1) * (RD_ICON + 4), 0)
        b.icon = b:CreateTexture(nil, "ARTWORK"); b.icon:SetAllPoints()
        b.check = b:CreateTexture(nil, "OVERLAY"); b.check:SetSize(12, 12); b.check:SetPoint("BOTTOMRIGHT", 3, -3)
        b.check:SetTexture("Interface\\Buttons\\UI-CheckBox-Check")
        b:SetScript("OnEnter", function(s)
          GameTooltip:SetOwner(s, "ANCHOR_RIGHT")
          if s.comp then
            TCF:CompanionTooltip(GameTooltip, s.comp)
          elseif s.item then
            TCF:ItemTooltip(GameTooltip, s.item, true)
            GameTooltip:AddLine(" ")
            GameTooltip:AddLine("Earned in real WoW dungeons", 0.45, 0.75, 1)
            for _, l in ipairs(TCF:HowToGet(s.item)) do GameTooltip:AddLine("- " .. l, 1, 1, 1, true) end
          end
          GameTooltip:Show()
        end)
        b:SetScript("OnLeave", function() GameTooltip:Hide() end)
        b:SetScript("OnClick", function(s)
          local it = s.item
          if it and IsShiftKeyDown and IsShiftKeyDown() and TCF.CompendiumPreview then TCF:CompendiumPreview(it); return end
          if it and TCF.db.owned[it.id] and TCF:CanEquip(it) and not TCF:IsEquipped(it) then TCF:Equip(it); TCF:PlaySound("click"); f:Refresh() end
        end)
        r.icons[k] = b
      end
      r:Hide()
      view.rows[i] = r
    end
    f.realView = view
  end
  view:Show()
  -- the rows: each dungeon, then "Any real dungeon" (the run skins)
  local rows = {}
  for _, rw in ipairs(self:RealDungeonList()) do
    local list = {}
    if rw.set then for _, it in ipairs(rw.set.items) do list[#list + 1] = { item = it } end end
    for _, c in ipairs(rw.companions) do list[#list + 1] = { comp = c } end
    for _, b in ipairs(rw.bossItems) do list[#list + 1] = { item = b.item } end
    rows[#rows + 1] = { name = rw.tier.name, key = rw.tier.key, list = list }
  end
  local any = {}
  for _, it in ipairs(TCF.ITEM_LIST) do
    local g = it.get
    if g and g.kind == "realdungeon" then any[#any + 1] = { item = it } end
  end
  if #any > 0 then rows[#rows + 1] = { name = "Any real dungeon", list = any } end
  local have, total, shown = 0, 0, {}
  for _, row in ipairs(rows) do
    local h = 0
    for _, e in ipairs(row.list) do
      e.owned = e.comp and self:CompanionOwned(e.comp.key) or (e.item and self.db.owned[e.item.id]) or false
      if e.owned then h = h + 1 end
    end
    row.have = h
    have, total = have + h, total + #row.list
    if ctx.passes(h == #row.list) then shown[#shown + 1] = row end
  end
  ctx.collected(have, total)
  local first = ctx.setPages(#shown, RD_ROWS)
  for i, r in ipairs(view.rows) do
    local row = shown[first + i]
    if row then
      r:Show()
      r.name:SetText(row.name)
      r.tierKey, r.tierName = row.key, row.name
      r.count:SetText((row.have == #row.list and "|cff40ff40" or "") .. row.have .. "/" .. #row.list .. (row.have == #row.list and "|r" or ""))
      for k, b in ipairs(r.icons) do
        local e = row.list[k]
        if e then
          b.item, b.comp = e.item, e.comp
          b.icon:SetTexture(e.item and TCF.Icon(e.item.icon) or TCF.Icon("Ability_Mount_WhiteTiger"))
          b.icon:SetDesaturated(not e.owned); b.icon:SetAlpha(e.owned and 1 or 0.5)
          b.check:SetShown(e.owned and true or false)
          b:Show()
        else
          b.item, b.comp = nil, nil
          b:Hide()
        end
      end
    else
      r:Hide()
    end
  end
  return #shown
end

---------------------------------------------------------------- test boosts (TestTools.lua, test mode only)
-- (1.9.0) Onyxia's Brood: a real Onyxia kill on this cat (the same grant, reward box and notice as in
-- Onyxia's Lair), and taking the set away again so the kill can be tried once more. (1.9.1) The kill
-- pays this week's Raider's Hoard from Onyxia too (Dungeons.lua), as the real one does.
if TCF.RegisterTestBoost then
  TCF.RegisterTestBoost("Real dungeons", "onyxiakill", "Onyxia's Brood and Raider's Hoard: a real Onyxia kill", function(self)
    local ony = { id = 249, name = "Onyxia's Lair", type = "raid" }
    local gave = self:GrantRealDungeonReward(ony, "boss")
    local paid = self.RaidHoardKill and self:RaidHoardKill(1084, "Onyxia", 1, ony, nil)
    return (gave or paid) and true or false
  end)
  TCF.RegisterTestBoost("Real dungeons", "onyxiaclear", "Onyxia's Brood: take the set away", function(self)
    local def = TCF.COSMETIC_SET_BY_KEY and TCF.COSMETIC_SET_BY_KEY.onyxia
    if not def then return false end
    -- (1.9.2) and from the cat's kept set pieces and its records of them, or the next login would give it back (Core.lua)
    local cd = self.db.classData[self:OwnerClass()]
    local keep = type(cd) == "table" and type(cd.setKeep) == "table" and cd.setKeep
    local src = type(cd) == "table" and type(cd.itemSources) == "table" and cd.itemSources
    for _, it in ipairs(def.items) do
      if self.IsEquipped and self:IsEquipped(it) and self.Unequip then self:Unequip(it.slot) end
      self.db.owned[it.id] = nil
      if keep then keep[it.id] = nil end
      if src then src[it.id] = nil end
    end
  end)
end
