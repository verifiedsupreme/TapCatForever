-- TapCatForever: Boss Prep (1.7.17). Zone threats and protection wards for Adventure bosses.
--   * Threats: the bosses of some zones hit with one school of magic (TCF.ZONE_THREAT by zone key, and
--     TCF.BOSS_THREAT for real bosses that differ from their zone, such as Sapphiron's frost in
--     Naxxramas or Arcanist Doan's arcane in Scarlet Monastery). Only bosses have a threat; trash never does.
--   * Wards: a protection potion or a ward charm of the right school makes those bosses deal less damage:
--     TCF.WARD_CUT[1] (15%) for a plain potion, TCF.WARD_CUT[2] (25%) for a Greater potion or a charm.
--     In zones under level TCF.WARD_FULL_MIN every ward works like a plain one (at most 15%).
--     Wards have their own slot (TCF:ProfState().alch.ward), so they never replace the potion buff or
--     Well Fed. One ward at a time: a new one replaces the old.
--   * The Nature Protection Potions were already garden potions (Alchemy.lua). They stay in the potion
--     slot and keep their garden growth, and while one is your potion it also wards against nature
--     bosses. Oily Blackmouth and Liferoot now brew them too.
--   * Recipes: the guild Quartermasters sell them for Guild Marks (GuildMarks.lua): the protection
--     potions at Apprentice, the Greater ones at Expert and the ward charms at Artisan. A recipe is
--     learned by the cat that buys it.
--   * Ward charms are crafted by every crafting family from its spot 7 to 9 materials, in its own
--     Crafting list. They teach no skill and sell plain, like satchel supplies.
--   * Satchel: with the potion pocket open, the ward toggle next to it makes the cat use its best
--     matching ward by itself right before a boss with a threat (TCF:BossPrepSpawn, after SatchelSpawn).
-- Adventure.lua calls TCF:BossWardMult(run, m) in the enemy swing loop for bosses.
local ADDON, TCF = ...
local floor, min, max = math.floor, math.min, math.max

---------------------------------------------------------------- schools and threats
TCF.WARD_SCHOOL_ORDER = { "fire", "frost", "shadow", "nature", "arcane" }
TCF.WARD_SCHOOLS = {
  fire   = { name = "Fire",   icon = "Spell_Fire_Fire",            colour = "ffff7a3a" },
  frost  = { name = "Frost",  icon = "Spell_Frost_FrostBolt02",    colour = "ff7ac8ff" },
  shadow = { name = "Shadow", icon = "Spell_Shadow_ShadowBolt",    colour = "ffb07aff" },
  nature = { name = "Nature", icon = "Spell_Nature_NullifyPoison", colour = "ff7ae07a" },
  arcane = { name = "Arcane", icon = "Spell_Holy_MagicalSentry",   colour = "ffff9ef0" },
}
-- every boss of these zones (TCF.TIERS keys) has the zone's threat
TCF.ZONE_THREAT = {
  rfc = "fire", brd = "fire", brs = "fire", mc = "fire", ony = "fire", bwl = "fire",
  sfk = "shadow", scholo = "shadow", strat = "shadow", naxx = "shadow",
  wc = "nature", mara = "nature", zg = "nature", st = "nature",
}
-- real bosses with a threat of their own (over their zone's)
TCF.BOSS_THREAT = {
  ["Sapphiron"] = "frost", ["Kel'Thuzad"] = "frost",
  ["Ras Frostwhisper"] = "frost", ["Amnennar the Coldbringer"] = "frost", ["Hydrospawn"] = "frost",
  ["Mordresh Fire Eye"] = "fire",
  ["Arcanist Doan"] = "arcane", ["Prince Tortheldrin"] = "arcane", ["Immol'thar"] = "arcane",
  ["The Prophet Skeram"] = "arcane", ["Emperor Vek'lor"] = "arcane", ["Moam"] = "arcane",
  ["Alzzin the Wildshaper"] = "nature", ["C'Thun"] = "nature",
}
TCF.WARD_CUT = { 0.15, 0.25 }   -- a plain ward, a Greater potion or a charm
TCF.WARD_FULL_MIN = 45          -- zones from this minimum level let a ward work at full strength

local function tierOf(tier)
  if type(tier) == "table" then return tier end
  if type(tier) == "string" then
    for _, t in ipairs(TCF.TIERS or {}) do if t.key == tier then return t end end
    return nil
  end
  return TCF.TIERS and TCF.TIERS[tonumber(tier) or 0]
end

-- the school a boss hits with in a zone (tier: index, key or the tier table), or nil
function TCF.BossThreat(tier, bossName)
  if bossName and TCF.BOSS_THREAT[bossName] then return TCF.BOSS_THREAT[bossName] end
  local t = tierOf(tier)
  return t and TCF.ZONE_THREAT[t.key] or nil
end

-- a zone's threats in school order: { { school = "shadow", bosses = { names } }, ... }
function TCF.ZoneThreats(tier)
  local t = tierOf(tier)
  if not t then return {} end
  local by = {}
  for _, b in ipairs(t.bosses or {}) do
    local sc = TCF.BossThreat(t, b[1])
    if sc then
      by[sc] = by[sc] or {}
      table.insert(by[sc], b[1])
    end
  end
  -- the zone's own threat first, then the other schools in order
  local out = {}
  local own = TCF.ZONE_THREAT[t.key]
  if own and by[own] then out[1] = { school = own, bosses = by[own] } end
  for _, sc in ipairs(TCF.WARD_SCHOOL_ORDER) do
    if by[sc] and sc ~= own then out[#out + 1] = { school = sc, bosses = by[sc] } end
  end
  return out
end

-- "Fire", "Shadow and Frost"
function TCF.ZoneThreatText(tier)
  local names = {}
  for _, e in ipairs(TCF.ZoneThreats(tier)) do names[#names + 1] = TCF.WARD_SCHOOLS[e.school].name end
  if #names <= 1 then return names[1] end
  return table.concat(names, ", ", 1, #names - 1) .. " and " .. names[#names]
end

-- the most a ward can cut in a zone
function TCF.WardCap(tier)
  local t = tierOf(tier)
  if t and (t.min or 1) < TCF.WARD_FULL_MIN then return TCF.WARD_CUT[1] end
  return TCF.WARD_CUT[2]
end

---------------------------------------------------------------- the wards
-- protection potions (real Classic ones): key, name, icon, school, grade (1 plain, 2 Greater), Herbalism
-- skill, herbs, quality, the Quartermaster recipe that teaches it
TCF.WARD_POTIONS = {
  { "p_frostprot",  "Frost Protection Potion",          "INV_Potion_13", "frost",  1, 195, { wintersbite = 3, stranglekelp = 2 }, 2, "bp_potions" },
  { "p_fireprot",   "Fire Protection Potion",           "INV_Potion_16", "fire",   1, 205, { firebloom = 3, kingsblood = 2 }, 2, "bp_potions" },
  { "p_shadowprot", "Shadow Protection Potion",         "INV_Potion_44", "shadow", 1, 245, { ghostshroom = 2, fadeleaf = 3 }, 2, "bp_potions" },
  { "p_gfireprot",  "Greater Fire Protection Potion",   "INV_Potion_24", "fire",   2, 285, { firebloom = 4, dreamfoil = 2, wildvine = 1 }, 3, "bp_greater" },
  { "p_gfrostprot", "Greater Frost Protection Potion",  "INV_Potion_20", "frost",  2, 285, { wintersbite = 4, icecap = 2, wildvine = 1 }, 3, "bp_greater" },
  { "p_gshadowprot","Greater Shadow Protection Potion", "INV_Potion_23", "shadow", 2, 290, { ghostshroom = 3, fadeleaf = 3, lotus = 1 }, 3, "bp_greater" },
  { "p_garcaneprot","Greater Arcane Protection Potion", "INV_Potion_83", "arcane", 2, 290, { fadeleaf = 5, dreamfoil = 3, lotus = 1 }, 3, "bp_greater" },
}
TCF.WARD_POTION_MINUTES = 60
-- the garden's Nature Protection Potions (Alchemy.lua) ward against nature bosses from the potion slot
TCF.NATURE_POTION_GRADE = { p_nature = 1, p_gnature = 2 }
-- ward charms: key, name, icon, school
TCF.WARD_CHARMS = {
  { "w_charm_fire",   "Fire Ward Charm",   "Spell_Fire_FireArmor",             "fire" },
  { "w_charm_shadow", "Shadow Ward Charm", "Spell_Shadow_AntiShadow",          "shadow" },
  { "w_charm_nature", "Nature Ward Charm", "Spell_Nature_NatureResistanceTotem", "nature" },
}
-- an hour, like the potions (the Alchemy Lab doubles the potions, not the charms)
TCF.WARD_CHARM_MINUTES = 60
TCF.WARD_CHARM_SKILL = 275
-- each craft makes every charm from its own spot 7 to 9 materials (main one first). 5,000 of them,
-- about 28M to 37M Trade Gold: in line with the Greater potions' herbs (Fire about 42M, Shadow about
-- 86M), so a charm is another way to ward, not a cheap one that makes the Greater potions pointless
local CHARM_MATS = {
  blacksmithing = {
    fire = { obsidian = 3000, darkiron = 2000 }, shadow = { darkiron = 3000, elementium = 2000 }, nature = { elementium = 3000, obsidian = 2000 },
  },
  leatherworking = {
    fire = { coreleather = 3000, primalbat = 2000 }, shadow = { primalbat = 3000, coreleather = 2000 }, nature = { silithid = 3000, primalbat = 2000 },
  },
  tailoring = {
    fire = { ironweb = 3000, mooncloth = 2000 }, shadow = { wartorn = 3000, ironweb = 2000 }, nature = { mooncloth = 3000, wartorn = 2000 },
  },
}
TCF.WARD_CHARM_MATS = CHARM_MATS

TCF.WARD_BY_KEY = {}
TCF.WARD_RECIPES = {}
local function worthOf(mats)
  local w = 0
  for k, n in pairs(mats) do
    local m = TCF.MAT_BY_KEY[k]
    w = w + (m and m.value or 0) * n
  end
  return w
end

-- the potions: in Alchemy's POTION_BY_KEY (an item-like table), not in TCF.POTIONS, so the satchel's
-- potion pocket, commissions and supply crates (which list TCF.POTIONS) leave them out
for _, p in ipairs(TCF.WARD_POTIONS) do
  local it = { id = p[1], name = p[2], icon = p[3], kind = "ward", school = p[4], grade = p[5], value = TCF.WARD_CUT[p[5]],
    minutes = TCF.WARD_POTION_MINUTES, skill = p[6], mats = p[7], rarity = p[8], potion = true, ward = true, qm = p[9] }
  TCF.POTION_BY_KEY[p[1]] = it
  TCF.WARD_BY_KEY[p[1]] = it
  TCF.AddMat(p[1], p[2], p[3], floor(worthOf(p[7]) * 1.2), "herbalism")
end
for _, c in ipairs(TCF.WARD_CHARMS) do
  local it = { id = c[1], name = c[2], icon = c[3], kind = "ward", school = c[4], grade = 2, value = TCF.WARD_CUT[2],
    minutes = TCF.WARD_CHARM_MINUTES, skill = TCF.WARD_CHARM_SKILL, rarity = 4, charm = true, ward = true, qm = "bp_charms" }
  TCF.WARD_BY_KEY[c[1]] = it
end

-- recipes: the potions after the other potions in Herbalism's Crafting list, the nature potions'
-- fish recipes with them, the charms at the end of each craft's list
do
  local list = TCF.RECIPES.herbalism
  local at = #list + 1
  for i, r in ipairs(list) do if r.potion then at = i + 1 end end
  local add = {}
  for _, p in ipairs(TCF.WARD_POTIONS) do
    add[#add + 1] = { potion = p[1], mats = p[7], skill = p[6], teach = p[6], prof = "herbalism", qm = p[9], wardPotion = true }
  end
  -- Oily Blackmouth's oil and Liferoot: the Nature Protection Potions (no recipe to learn, they were known).
  -- The oil takes the place of a Purple Lotus or an Icecap and costs at least as much as the herb it
  -- replaces: the potions sell for what their herb recipe is worth (Alchemy.lua), so a cheaper recipe
  -- would brew Trade Gold out of fish.
  if TCF.POTION_BY_KEY.p_nature then
    add[#add + 1] = { potion = "p_nature", mats = { blackmouth = 120, liferoot = 3, purplelotus = 1 }, skill = 215, teach = 215, prof = "herbalism", fishOil = true }
  end
  if TCF.POTION_BY_KEY.p_gnature then
    add[#add + 1] = { potion = "p_gnature", mats = { blackmouth = 1300, liferoot = 3, icecap = 1, wildvine = 1 }, skill = 290, teach = 290, prof = "herbalism", fishOil = true }
  end
  table.sort(add, function(a, b) return a.skill < b.skill end)
  for i, r in ipairs(add) do
    table.insert(list, at + i - 1, r)
    TCF.WARD_RECIPES[#TCF.WARD_RECIPES + 1] = r
  end
  for craft, bySchool in pairs(CHARM_MATS) do
    local cl = TCF.RECIPES[craft]
    if cl then
      for _, c in ipairs(TCF.WARD_CHARMS) do
        local r = { ward = c[1], mats = bySchool[c[4]], skill = TCF.WARD_CHARM_SKILL, prof = craft, qm = "bp_charms" }
        cl[#cl + 1] = r
        TCF.WARD_RECIPES[#TCF.WARD_RECIPES + 1] = r
      end
    end
  end
  -- what a charm sells for: less than its cheapest recipe's materials (sold plain, like satchel
  -- supplies, so crafting and selling never makes Trade Gold out of nothing)
  for _, c in ipairs(TCF.WARD_CHARMS) do
    local worth
    for _, bySchool in pairs(CHARM_MATS) do
      local w = worthOf(bySchool[c[4]])
      if not worth or w < worth then worth = w end
    end
    TCF.AddMat(c[1], c[2], c[3], max(1, floor(worth * 0.9)), "supply")
  end
end

---------------------------------------------------------------- state
-- the ward slot of a cat (nil-safe; junk from a broken save is cleared)
local function wardSlot(self, class)
  local db = self.db
  if not db then return nil end
  local cd = db.classData and db.classData[class or self.tradeClass or db.class]
  local s = cd and type(cd.trade) == "table" and cd.trade
  if not s then return nil end
  if type(s.alch) ~= "table" then s.alch = {} end
  local w = s.alch.ward
  if w ~= nil then
    local it = type(w) == "table" and TCF.WARD_BY_KEY[w.key]
    local untilT = type(w) == "table" and tonumber(w["until"])
    if not it or not untilT or untilT ~= untilT then s.alch.ward = nil; return nil end
    w["until"], w.school, w.value = untilT, it.school, it.value
  end
  return s.alch.ward, s
end

-- the active ward of a cat, or nil
function TCF:WardActive(class)
  local w = wardSlot(self, class)
  if not w or w["until"] < time() then return nil end
  return w
end

-- how much less damage the bosses of a school deal to this cat in a zone (0 to 0.25)
function TCF:WardCut(school, tier, class)
  if not school then return 0 end
  local cut = 0
  local w = self:WardActive(class)
  if w and w.school == school then cut = TCF.WARD_CUT[TCF.WARD_BY_KEY[w.key].grade] or 0 end
  if school == "nature" and self.PotionActive then
    local b = self:PotionActive(class)
    local g = b and TCF.NATURE_POTION_GRADE[b.key]
    if g then cut = max(cut, TCF.WARD_CUT[g]) end
  end
  if tier == nil then
    local cd = self.db and self:CD(class)
    tier = cd and cd.adv and cd.adv.tier
  end
  return min(cut, TCF.WardCap(tier))
end

-- Adventure.lua: the damage multiplier for a boss's swing (1 for trash and bosses without a threat)
function TCF:BossWardMult(run, m)
  if not m or not m.boss then return 1 end
  local cd = self:CD(run and run.class)
  local tier = cd and cd.adv and cd.adv.tier
  if m.threat == nil then m.threat = TCF.BossThreat(tier, m.name) or false end
  if not m.threat then return 1 end
  return 1 - self:WardCut(m.threat, tier, run and run.class)
end

-- the threat of the boss of a stage, or nil
function TCF:StageThreat(tier, stage)
  local t = tierOf(tier)
  if not t or not stage or stage % 2 ~= 0 then return nil end
  local b = t.bosses[stage / 2]
  return b and TCF.BossThreat(t, b[1]) or nil, b and b[1]
end

-- "15% less damage from fire bosses"
function TCF.WardEffectText(it)
  local sc = TCF.WARD_SCHOOLS[it.school]
  return string.format("%d%% less damage from %s bosses", floor((it.value or 0) * 100 + 0.5), sc and sc.name:lower() or it.school)
end

---------------------------------------------------------------- using a ward
function TCF:WardMinutes(it)
  if it.charm then return it.minutes end
  -- potions: the Alchemy Lab makes them last twice as long, like every potion
  local g = self.GardenState and self:GardenState()
  return it.minutes * ((g and g.up and g.up.alchemylab) and 2 or 1)
end

-- drink a protection potion or use a charm: it replaces the ward you had (quiet: no chat line)
function TCF:UseWard(key, quiet)
  local it = TCF.WARD_BY_KEY[key]
  local _, s = wardSlot(self)
  if not it or not s then return false end
  if (s.mats[key] or 0) < 1 then return false, "You don't have one." end
  s.mats[key] = s.mats[key] - 1
  local mins = self:WardMinutes(it)
  s.alch.ward = { key = key, school = it.school, value = it.value, ["until"] = time() + mins * 60 }
  self.db.stats = self.db.stats or {}
  self.db.stats.wardsUsed = (self.db.stats.wardsUsed or 0) + 1
  if not quiet then
    self:Print(string.format("%s: %s for %s.", it.name, TCF.WardEffectText(it), TCF.FormatDuration(mins * 60)), true)
    if self.PlaySound then self:PlaySound("click") end
  end
  self:MarkDirty()
  if self.RefreshAll then self:RefreshAll() end
  return true
end

-- "Fire Protection Potion: 15% less damage from fire bosses (42m 10s left)", or nil
function TCF:WardLine(class)
  local w = self:WardActive(class)
  local it = w and TCF.WARD_BY_KEY[w.key]
  if not it then return nil end
  return string.format("%s: %s (%s left)", it.name, TCF.WardEffectText(it), TCF.FormatDuration(w["until"] - time()))
end

-- the potion line a new potion would replace (a ward replaces only the ward)
function TCF:PotionReplaces(it)
  if it and it.ward then return self:WardLine() end
  return self:PotionLine()
end

-- the best ward this cat has for a school in a zone: the most it would cut there, then the
-- cheapest of those (a plain potion in a low zone, where a Greater one would do no more)
function TCF:BestWardFor(school, tier)
  local s = self:ProfState()
  local cap = TCF.WardCap(tier)
  local best, bestCut, bestWorth
  for key, it in pairs(TCF.WARD_BY_KEY) do
    if it.school == school and (s.mats[key] or 0) >= 1 then
      local cut = min(it.value, cap)
      local worth = TCF.MAT_BY_KEY[key] and TCF.MAT_BY_KEY[key].value or 0
      if not best or cut > bestCut + 1e-9 or (math.abs(cut - bestCut) < 1e-9 and (worth < bestWorth or (worth == bestWorth and key < best))) then
        best, bestCut, bestWorth = key, cut, worth
      end
    end
  end
  return best
end

---------------------------------------------------------------- the satchel's ward toggle
function TCF:WardPocketOn()
  if not (self.SatchelState and self.SatchelPocketOpen and self:SatchelPocketOpen("potion")) then return false end
  return self:SatchelState().ward == true
end
function TCF:SetWardPocket(on)
  if not self.SatchelState then return false end
  self:SatchelState().ward = on and true or nil
  self:MarkDirty()
  return true
end

-- after SatchelSpawn (Adventure AdvSpawn): tag the bosses' threats, and with the toggle on use the
-- best ward for a boss with a threat the cat isn't warded against yet
function TCF:BossPrepSpawn(run)
  if not run or not run.pack then return end
  local cd = self:CD(run.class)
  local tier = cd and cd.adv and cd.adv.tier
  local boss
  for _, m in ipairs(run.pack) do
    if m.boss then
      if m.threat == nil then m.threat = TCF.BossThreat(tier, m.name) or false end
      if m.threat then boss = m end
    end
  end
  if not boss or not self:WardPocketOn() then return end
  if self:WardCut(boss.threat, tier) > 0 then return end
  local key = self:BestWardFor(boss.threat, tier)
  if not key then
    local b = self:SatchelState()
    if b.wardWarned ~= boss.threat then
      b.wardWarned = boss.threat
      if boss.threat == "nature" then
        -- the Nature Protection Potions are potion-slot potions: the toggle never drinks one over
        -- your potion, the potion pocket does
        self:AdvLog(string.format("|cffaaaaaaYour cat has no Nature Ward Charm for %s. A Nature Protection Potion in the potion pocket wards too.|r", boss.name))
      else
        self:AdvLog(string.format("|cffaaaaaaYour cat has no %s ward for %s.|r", TCF.WARD_SCHOOLS[boss.threat].name:lower(), boss.name))
      end
    end
    return
  end
  self:SatchelState().wardWarned = nil
  if self:UseWard(key, true) then
    local it = TCF.WARD_BY_KEY[key]
    self:AdvLog(string.format("Your cat %s %s before %s.", it.charm and "holds up a" or "drinks", it.name, boss.name))
  end
end

do
  local spawn = TCF.SatchelSpawn
  function TCF:SatchelSpawn(run)
    if spawn then spawn(self, run) end
    self:BossPrepSpawn(run)
  end
  -- the satchel's potion pocket holds potions for the potion buff only: a protection potion there
  -- would be drunk again every second (it never fills the potion buff)
  local state = TCF.SatchelState
  if state then
    function TCF:SatchelState(class)
      local b, s = state(self, class)
      if b.potion and TCF.WARD_BY_KEY[b.potion] then b.potion = nil end
      if b.ward ~= nil and b.ward ~= true then b.ward = nil end
      if b.wardWarned ~= nil and not TCF.WARD_SCHOOLS[b.wardWarned] then b.wardWarned = nil end
      return b, s
    end
  end
  local set = TCF.SatchelSet
  if set then
    function TCF:SatchelSet(pocket, key)
      if pocket == "potion" and key and TCF.WARD_BY_KEY[key] then return false end
      return set(self, pocket, key)
    end
  end
end

---------------------------------------------------------------- recipes: learning, crafting
TCF.BOSS_PREP_GOODS = {
  bp_potions = { name = "Formula: Protection Potions", icon = "INV_Scroll_06", rank = 2, marks = 1500,
    desc = "Teaches this cat to brew Fire, Frost and Shadow Protection Potions in Herbalism. Each one makes the bosses of its school deal 15% less damage for an hour." },
  bp_greater = { name = "Formula: Greater Protection Potions", icon = "INV_Scroll_05", rank = 4, marks = 4000,
    desc = "Teaches this cat to brew Greater Fire, Frost, Shadow and Arcane Protection Potions in Herbalism. Each one makes the bosses of its school deal 25% less damage for an hour (15% in zones under level 45)." },
  bp_charms = { name = "Pattern: Ward Charms", icon = "INV_Scroll_03", rank = 5, marks = 6000,
    desc = "Teaches this cat to craft Fire, Shadow and Nature Ward Charms from its spot 7 to 9 materials. A charm makes the bosses of its school deal 25% less damage for an hour (15% in zones under level 45)." },
}
-- for the Crafting list's cache: which of the Boss Prep recipes this cat knows
function TCF:WardListSig()
  return (self:WardRecipeKnown("bp_potions") and "p" or "") .. (self:WardRecipeKnown("bp_greater") and "g" or "")
    .. (self:WardRecipeKnown("bp_charms") and "c" or "")
end
function TCF:WardRecipeKnown(goodKey)
  if not goodKey then return true end
  return self.QuartermasterBought and self:QuartermasterBought(goodKey) > 0 or false
end
if TCF.RegisterQuartermasterGood then
  for _, key in ipairs({ "bp_potions", "bp_greater", "bp_charms" }) do
    local g = TCF.BOSS_PREP_GOODS[key]
    TCF.RegisterQuartermasterGood({
      key = key, name = g.name, icon = g.icon, kind = "recipe", limit = "cat", rank = g.rank, marks = g.marks, desc = g.desc,
      onBuy = function(self)
        self:Print(string.format("You learned %s. The recipes are in your Crafting list.", g.name:gsub("^%a+: ", "")), true)
      end,
    })
  end
end

do
  local recipeItem = TCF.RecipeItem
  function TCF:RecipeItem(r)
    if r and r.ward then return TCF.WARD_BY_KEY[r.ward] end
    return recipeItem(self, r)
  end
  local blocked = TCF.CraftBlocked
  function TCF:CraftBlocked(r)
    if r and r.qm and not self:WardRecipeKnown(r.qm) then
      local g = TCF.BOSS_PREP_GOODS[r.qm]
      return string.format("Learn %s from your guild's Quartermaster.", g and g.name or "it")
    end
    if r and r.ward then
      local fam = TCF.CRAFT_FAMILY[r.prof]
      if fam and fam ~= self:MainProf() then
        local p = TCF.PROF_BY_KEY[r.prof]
        return string.format("Only a %s cat makes this one.", p and p.name or r.prof)
      end
    end
    return blocked(self, r)
  end
  local craft = TCF.Craft
  function TCF:Craft(r)
    if not (r and r.ward) then return craft(self, r) end
    -- a ward charm: into this cat's Profession Bag. Charms teach no skill (like satchel supplies)
    if not self:CanCraft(r) then return false end
    local s = self:ProfState()
    for m, n in pairs(r.mats) do s.mats[m] = s.mats[m] - n end
    self.db.stats.crafted = (self.db.stats.crafted or 0) + 1
    s.mats[r.ward] = (s.mats[r.ward] or 0) + 1
    local it = TCF.WARD_BY_KEY[r.ward]
    if not self.tradeQuiet then
      self:Print(string.format("Made %s (you have %s). Use it before a boss, or let the satchel do it.", it.name, TCF.Commas(s.mats[r.ward])))
    end
    self:MarkDirty()
    return true
  end
  -- Craft all for charms: the chat line says where they went
  local craftAll = TCF.CraftAll
  function TCF:CraftAll(r)
    if not (r and r.ward) then return craftAll(self, r) end
    local want = self:CraftCount(r)
    local made, quiet = 0, self.tradeQuiet
    self.tradeQuiet = true
    local ok, err = pcall(function()
      for _ = 1, want do
        if not self:Craft(r) then break end
        made = made + 1
      end
    end)
    self.tradeQuiet = quiet
    if not ok then error(err, 0) end
    if made > 0 then
      self:Print(string.format("Crafted %d x %s (in your Profession Bag's Combat Kit).", made, TCF.WARD_BY_KEY[r.ward].name), true)
      self:MarkDirty()
      if self.RefreshAll then self:RefreshAll() end
    end
    return made
  end
  -- the Drink button and the satchel drink a protection potion into the ward slot
  local drink = TCF.DrinkPotion
  function TCF:DrinkPotion(key)
    if TCF.WARD_BY_KEY[key] then return self:UseWard(key) end
    return drink(self, key)
  end
  local minutes = TCF.PotionMinutes
  function TCF:PotionMinutes(it)
    if it and it.ward then return self:WardMinutes(it) end
    return minutes(self, it)
  end
  local effect = TCF.PotionEffectText
  function TCF.PotionEffectText(it, mins)
    if it and it.ward then
      return string.format("%s for %s", TCF.WardEffectText(it), TCF.FormatDuration((mins or it.minutes) * 60))
    end
    local text = effect(it, mins)
    if it and TCF.NATURE_POTION_GRADE[it.id] then text = text .. ", and a nature ward" end
    return text
  end
end

---------------------------------------------------------------- tooltips and the bag
function TCF:WardTooltip(tt, key, opts)
  local it = TCF.WARD_BY_KEY[key]
  if not it then return end
  local col = TCF.RARITY and TCF.RARITY[it.rarity] and TCF.RARITY[it.rarity].hex
  tt:AddLine(col and ("|c" .. col .. it.name .. "|r") or it.name, 1, 0.82, 0)
  tt:AddLine(string.format("%s: %s in Adventure for %s.", it.charm and "Use" or "Drink", TCF.WardEffectText(it), TCF.FormatDuration(self:WardMinutes(it) * 60)), 0.2, 1, 0.2, true)
  tt:AddLine("Only bosses whose zone or attacks match the school are affected. Trash packs never are. The Adventure page shows each zone's threat.", 0.8, 0.8, 0.8, true)
  if it.grade >= 2 then
    tt:AddLine(string.format("In zones under level %d it works like a plain ward (%d%%).", TCF.WARD_FULL_MIN, floor(TCF.WARD_CUT[1] * 100 + 0.5)), 0.8, 0.8, 0.8, true)
  end
  tt:AddLine("Wards have their own slot: one at a time, on top of your potion and Well Fed.", 0.8, 0.8, 0.8, true)
  local zones = {}
  for _, t in ipairs(TCF.TIERS or {}) do
    if not t.unreleased then   -- (1.9.0) not a zone that isn't out yet (TCF.TierHidden)
      for _, e in ipairs(TCF.ZoneThreats(t)) do if e.school == it.school then zones[#zones + 1] = t.name end end
    end
  end
  if #zones > 0 then tt:AddLine("Bosses it wards against: " .. table.concat(zones, ", ") .. ".", 0.6, 0.8, 1, true) end
  if not (opts and opts.noCount) then
    tt:AddLine(string.format("You have %s.", TCF.Commas(floor(self:ProfState().mats[key] or 0))), 1, 1, 1)
  end
end

do
  local matTab = TCF.MatTab
  if matTab then
    TCF.MatTab = function(key)
      local it = TCF.WARD_BY_KEY[key]
      if it and it.charm then return "bandages" end   -- the Combat Kit tab, with the satchel supplies
      return matTab(key)
    end
  end
  local uses = TCF.MatUses
  if uses then
    TCF.MatUses = function(self, key, ...)
      local out = uses(self, key, ...)
      if TCF.WARD_BY_KEY[key] then table.insert(out, 1, "warding against Adventure bosses") end
      return out
    end
  end
  local source = TCF.MatSource
  if source then
    TCF.MatSource = function(self, key, ...)
      local it = TCF.WARD_BY_KEY[key]
      if it and it.charm then
        return "Crafted with Blacksmithing, Leatherworking or Tailoring (a pattern from the guild Quartermaster)", "Crafted"
      end
      return source(self, key, ...)
    end
  end
end

---------------------------------------------------------------- test boosts (TestTools.lua)
TCF.BOSS_PREP_TEST_BOOSTS = {
  { "bp_learn", "Learn every ward recipe", function(self)
      local d = TCF.DepthState(self)
      if type(d.qm) ~= "table" then d.qm = {} end
      for key in pairs(TCF.BOSS_PREP_GOODS) do d.qm[key] = max(1, d.qm[key] or 0) end
    end, true },
  { "bp_wards", "+20 of every ward", function(self)
      local s = self:ProfState()
      for key in pairs(TCF.WARD_BY_KEY) do s.mats[key] = (s.mats[key] or 0) + 20 end
      s.mats.p_nature = (s.mats.p_nature or 0) + 20
      s.mats.p_gnature = (s.mats.p_gnature or 0) + 20
    end, true },
  { "bp_herbs", "+200 ward herbs and fish", function(self)
      local s = self:ProfState()
      for _, r in ipairs(TCF.WARD_RECIPES) do
        if r.potion then for k in pairs(r.mats) do s.mats[k] = (s.mats[k] or 0) + 200 end end
      end
    end, true },
  { "bp_satchel", "Potion pocket and ward toggle on", function(self)
      if not self.SatchelState then return false end
      self.db.satchelPockets = type(self.db.satchelPockets) == "table" and self.db.satchelPockets or {}
      self.db.satchelPockets.potion = true
      self:SetWardPocket(true)
    end, true },
  { "bp_wardnow", "Ward for this zone's next boss", function(self)
      local cd = self:CD()
      local tier = cd.adv.tier
      -- the next boss with a threat from this stage on (this stage counts), else the zone's own threat
      local school
      for st = max(1, floor(tonumber(cd.adv.stage) or 1)), (self.AdvStages and self:AdvStages(tier) or 0) do
        school = TCF:StageThreat(tier, st)
        if school then break end
      end
      if not school then
        local th = TCF.ZoneThreats(tier)[1]
        school = th and th.school
      end
      if not school then return false end
      local key
      for k, it in pairs(TCF.WARD_BY_KEY) do if it.school == school and (not key or it.grade > TCF.WARD_BY_KEY[key].grade) then key = k end end
      if not key then return false end
      local s = self:ProfState()
      s.mats[key] = (s.mats[key] or 0) + 1
      return self:UseWard(key)
    end },
  { "bp_wardoff", "Drop the active ward", function(self)
      local _, s = wardSlot(self)
      if not s then return false end
      s.alch.ward = nil
    end },
}
function TCF.RegisterBossPrepTestBoosts()
  if not TCF.RegisterTestBoost then return false end
  for _, b in ipairs(TCF.BOSS_PREP_TEST_BOOSTS) do
    TCF.RegisterTestBoost("Boss Prep", b[1], b[2], b[3], b[4] and { all = true } or nil)
  end
  return true
end
TCF.RegisterBossPrepTestBoosts()   -- again from UI_BossPrep.lua when TestTools.lua loads after this file
