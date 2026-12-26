-- TapCatForever: Dye Vats (1.7.17). Spare herbs, fish, rare finds and late materials brew into dyes
-- in Herbalism's Crafting list (like potions, a batch at a time, kept in the cat's materials). A dye
-- colours one cosmetic slot of the cat (head, chest, shoulders, back, both hands, accessory, pattern,
-- effect, tap effect): it shows on your cat everywhere and on your mini cat in your friends' party row.
--   * Dyes are saved per class cat: classData[class].dyes[slot] = { dye1, dye2 } (dye keys; dye2 only
--     with the Two-Tone Vat). They colour whatever the slot shows, a cosmetic or real armour.
--   * Applying uses up 1 of each dye (and, for a two-tone job, 1 daily material as a mordant). Washing
--     a dye out is free, so every new look uses more dye: a sink that never runs dry.
--   * The vats are bought once for the whole account with TapCoins (db.dyeVat = 1..3): Basic (one
--     colour per slot with a matching darker trim), Two-Tone (main and trim colours apart) and
--     Prismatic (brews Prismatic Dye and applies the special dyes, rainbow and glow).
--   * Hooks: Core.lua TCF:GetAppearance calls TCF:ApplyDyes; CatVector.lua animates rainbow and glow
--     dyes (Cat:DyeVecApply / Cat:DyeVecUpdate); Party.lua sends the dyes as "y=" while there is room
--     (TCF:DyePartyCode) and reads them back (TCF.DyeApplyCode); Professions.lua brews them
--     (TCF:DyeRecipeItem, TCF:DyeBlocked, TCF:DyeBrewed). UI_Dyes.lua draws the Dye Vat window.
-- Cosmetic only: dyes never change stats, and nothing about them pays TapCoins.
local ADDON, TCF = ...

local floor, min, max, sin = math.floor, math.min, math.max, math.sin

---------------------------------------------------------------- the vats (account-wide, TapCoins)
TCF.DYE_VATS = {
  { name = "Basic Dye Vat",     coins = 2500,  icon = "INV_Misc_Bowl_01",
    desc = "Apply dyes to your cat's cosmetic slots: one colour per slot, with a matching darker trim." },
  { name = "Two-Tone Dye Vat",  coins = 40000, icon = "INV_Misc_Bowl_01",
    desc = "Pick the main colour and the trim colour of a slot apart. A two-tone dye job also uses 1 daily material (such as Enchanted Leather or Shadowcloth) as a mordant." },
  { name = "Prismatic Dye Vat", coins = 150000, icon = "Trade_Alchemy",
    desc = "Brew Prismatic Dye and apply the special dyes: Prismatic, a slowly shifting rainbow, and Ghostshroom Glow, a soft pulsing light." },
}

---------------------------------------------------------------- the dyes
-- key, code (stable: the party message sends it), name, icon, colour, kind, makes (per brew),
-- mats, Herbalism skill; fam = only cats of that family can brew it; gold = Trade Gold per brew;
-- special = "rainbow" or "glow" (Prismatic Vat)
local function c(r, g, b) return { r, g, b } end
TCF.DYES = {
  -- herb dyes: any cat with a garden (Blackmouth Ink from Fishing)
  { key = "dye_white",  code = 1,  name = "Peacebloom White",     icon = "INV_Potion_83", color = c(0.96, 0.94, 0.88), kind = "herb", makes = 10, skill = 1,   mats = { peacebloom = 30 } },
  { key = "dye_violet", code = 2,  name = "Mageroyal Violet",     icon = "INV_Potion_44", color = c(0.58, 0.32, 0.86), kind = "herb", makes = 10, skill = 50,  mats = { mageroyal = 40 } },
  { key = "dye_ink",    code = 3,  name = "Blackmouth Ink",       icon = "INV_Potion_66", color = c(0.13, 0.13, 0.17), kind = "herb", makes = 10, skill = 60,  mats = { blackmouth = 200 } },
  { key = "dye_frost",  code = 4,  name = "Wintersbite Frost",    icon = "INV_Potion_15", color = c(0.62, 0.86, 1.00), kind = "herb", makes = 10, skill = 195, mats = { wintersbite = 400 } },
  { key = "dye_red",    code = 5,  name = "Firebloom Red",        icon = "INV_Potion_08", color = c(0.90, 0.16, 0.12), kind = "herb", makes = 10, skill = 205, mats = { firebloom = 400 } },
  { key = "dye_gold",   code = 6,  name = "Sungrass Gold",        icon = "INV_Potion_61", color = c(1.00, 0.80, 0.22), kind = "herb", makes = 10, skill = 210, mats = { sungrass = 150 } },
  { key = "dye_ghost",  code = 7,  name = "Ghostshroom Glow",     icon = "INV_Potion_95", color = c(0.50, 1.00, 0.62), kind = "herb", makes = 10, skill = 245, mats = { ghostshroom = 300 }, special = "glow" },
  -- gem dyes: a Workshop rare find makes 5 (the family that finds it)
  { key = "dye_lacquer", code = 8,  name = "Black Diamond Lacquer", icon = "INV_Misc_Gem_06",            color = c(0.10, 0.10, 0.14), kind = "gem", makes = 5, skill = 150, mats = { blackdiamond = 1 },  fam = "mining" },
  { key = "dye_ruby",    code = 9,  name = "Star Ruby Gloss",       icon = "INV_Misc_Gem_Ruby_02",       color = c(0.88, 0.08, 0.30), kind = "gem", makes = 5, skill = 150, mats = { starruby = 1 },      fam = "mining" },
  { key = "dye_ember",   code = 10, name = "Mountain Ember",        icon = "INV_Misc_Gem_Bloodstone_01", color = c(1.00, 0.42, 0.10), kind = "gem", makes = 5, skill = 150, mats = { bloodmountain = 1 }, fam = "mining" },
  { key = "dye_umber",   code = 11, name = "Warbear Umber",         icon = "INV_Misc_Gem_Topaz_01",      color = c(0.46, 0.29, 0.15), kind = "gem", makes = 5, skill = 150, mats = { warbear = 1 },       fam = "skinning" },
  { key = "dye_jet",     code = 12, name = "Dragonscale Jet",       icon = "INV_Misc_Gem_Amethyst_01",   color = c(0.22, 0.16, 0.30), kind = "gem", makes = 5, skill = 150, mats = { blackscale = 1 },    fam = "skinning" },
  { key = "dye_ivory",   code = 13, name = "Pristine Ivory",        icon = "INV_Misc_Gem_Pearl_01",      color = c(1.00, 0.95, 0.80), kind = "gem", makes = 5, skill = 150, mats = { pristinehide = 1 },  fam = "skinning" },
  { key = "dye_wisp",    code = 14, name = "Undeath Wisp Blue",     icon = "INV_Misc_Gem_Sapphire_01",   color = c(0.45, 0.70, 1.00), kind = "gem", makes = 5, skill = 150, mats = { essundeath = 1 },    fam = "cloth" },
  { key = "dye_fel",     code = 15, name = "Fel Rune Green",        icon = "INV_Potion_22",              color = c(0.45, 0.95, 0.12), kind = "gem", makes = 5, skill = 150, mats = { demonicrune = 1 },   fam = "cloth" },
  { key = "dye_pearl",   code = 16, name = "Righteous Orb Pearl",   icon = "INV_Misc_Gem_Pearl_04",      color = c(0.92, 0.90, 0.98), kind = "gem", makes = 5, skill = 150, mats = { righteousorb = 1 },  fam = "cloth" },
  -- late material dyes: the spot 7-9 materials no other recipe uses, plus Trade Gold for the fixing
  { key = "dye_obsidian", code = 17, name = "Obsidian Sheen",  icon = "INV_Potion_32",           color = c(0.20, 0.18, 0.30), kind = "tier", makes = 10, skill = 250, mats = { obsidian = 2000 },  gold = 2.5e8, fam = "mining" },
  { key = "dye_amber",    code = 18, name = "Carapace Amber",  icon = "INV_Misc_Gem_Topaz_02",   color = c(1.00, 0.66, 0.16), kind = "tier", makes = 10, skill = 250, mats = { silithid = 2000 },  gold = 2.5e8, fam = "skinning" },
  { key = "dye_teal",     code = 19, name = "Zandalari Teal",  icon = "INV_Potion_28",           color = c(0.10, 0.70, 0.66), kind = "tier", makes = 10, skill = 250, mats = { primalbat = 2000 }, gold = 2.5e8, fam = "skinning" },
  { key = "dye_silk",     code = 20, name = "Silkweb White",   icon = "INV_Misc_Gem_Pearl_02",   color = c(0.97, 0.97, 1.00), kind = "tier", makes = 10, skill = 250, mats = { ironweb = 2000 },   gold = 2.5e8, fam = "cloth" },
  { key = "dye_plague",   code = 21, name = "Plague Grey",     icon = "INV_Misc_Gem_Diamond_02", color = c(0.56, 0.60, 0.50), kind = "tier", makes = 10, skill = 250, mats = { wartorn = 2000 },   gold = 2.5e8, fam = "cloth" },
  -- (1.9.0) mineral dyes: goods dug in the mine or made at its camp (any cat with a garden)
  { key = "dye_ochre",    code = 23, name = "Clay Ochre",      icon = "INV_Misc_Dust_03",         color = c(0.78, 0.52, 0.24), kind = "mineral", makes = 10, skill = 25,  mats = { mn_clay = 30, mn_gravel = 10 } },
  { key = "dye_coal",     code = 24, name = "Coal Black",      icon = "INV_Misc_Orb_01",          color = c(0.09, 0.09, 0.10), kind = "mineral", makes = 10, skill = 75,  mats = { mn_coal = 20 } },
  { key = "dye_malachite", code = 25, name = "Malachite Green", icon = "INV_Misc_Gem_Emerald_03", color = c(0.16, 0.62, 0.40), kind = "mineral", makes = 10, skill = 100, mats = { mn_malachite = 3, mn_clay = 10 } },
  { key = "dye_sapphire", code = 26, name = "Sapphire Blue",   icon = "INV_Misc_Gem_Sapphire_02", color = c(0.16, 0.34, 0.92), kind = "mineral", makes = 10, skill = 225, mats = { mn_sapphire = 1 } },
  { key = "dye_goldleaf", code = 27, name = "Gold Leaf",       icon = "INV_Ingot_03",             color = c(1.00, 0.78, 0.28), kind = "mineral", makes = 10, skill = 175, mats = { mn_bar_gold = 2 } },
  { key = "dye_moonstone", code = 28, name = "Moonstone Silver", icon = "INV_Misc_Gem_Pearl_03",  color = c(0.78, 0.82, 0.90), kind = "mineral", makes = 10, skill = 125, mats = { mn_moonstone = 2 } },
  { key = "dye_citrine",  code = 29, name = "Citrine Lemon",   icon = "INV_Misc_Gem_Opal_01",     color = c(0.92, 0.92, 0.32), kind = "mineral", makes = 10, skill = 160, mats = { mn_citrine = 1 } },
  { key = "dye_arcane",   code = 30, name = "Arcane Lilac",    icon = "INV_Misc_Gem_Crystal_01",  color = c(0.80, 0.56, 1.00), kind = "mineral", makes = 10, skill = 240, mats = { mn_arcane = 1 } },
  { key = "dye_diamond",  code = 31, name = "Diamond Ice",     icon = "INV_Misc_Gem_Diamond_01",  color = c(0.80, 0.95, 0.98), kind = "mineral", makes = 10, skill = 250, mats = { mn_diamond = 1 } },
  { key = "dye_darkiron", code = 32, name = "Dark Iron Red",   icon = "INV_Ore_Mithril_01",       color = c(0.50, 0.16, 0.12), kind = "mineral", makes = 10, skill = 260, mats = { mn_darkiron = 10 } },
  -- Prismatic Dye: one of each of the family's rare finds and one daily material (recipes below)
  { key = "dye_prism", code = 22, name = "Prismatic Dye", icon = "INV_Misc_Gem_Variety_02", color = c(1.00, 0.70, 0.95), kind = "prism", makes = 5, skill = 275, special = "rainbow" },
}
TCF.DYE_BY_KEY, TCF.DYE_BY_CODE = {}, {}
TCF.DYE_HERB_SHARE = 0.5
local KIND_TEXT = { herb = "Herb dye", gem = "Gem dye", tier = "Rare dye", prism = "Prismatic dye", mineral = "Mineral dye" }
for _, d in ipairs(TCF.DYES) do
  d.id, d.rarity, d.dye = d.key, (d.kind == "prism" and 5) or (d.kind == "tier" and 4) or (d.kind == "gem" and 3) or 2, true
  d.kindText = KIND_TEXT[d.kind]
  TCF.DYE_BY_KEY[d.key], TCF.DYE_BY_CODE[d.code] = d, d
  -- what a dye sells for: half of what its materials are worth, so brewing never makes gold (1.9.2: a batch brewed
  -- from herbs with a Bag price takes half their price with it, Professions.lua TCF:Craft)
  local worth = 0
  for k, n in pairs(d.mats or {}) do
    local m = TCF.MAT_BY_KEY and TCF.MAT_BY_KEY[k]
    worth = worth + (m and m.value or 0) * n
  end
  TCF.AddMat(d.key, d.name, d.icon, floor(worth * TCF.DYE_HERB_SHARE / d.makes), "herbalism")
end

-- the cosmetic slots a dye can colour, in the Dye Vat's order, and their party message letters
TCF.DYE_SLOTS = { "head", "chest", "shoulder", "back", "main", "off", "acc", "pattern", "effect", "tap" }
local SLOT_LETTER = { head = "h", chest = "c", shoulder = "s", back = "b", main = "m", off = "o", acc = "a",
  pattern = "p", effect = "e", tap = "t" }
local LETTER_SLOT = {}
for k, v in pairs(SLOT_LETTER) do LETTER_SLOT[v] = k end
TCF.DYE_SLOT_OK = {}
for _, s in ipairs(TCF.DYE_SLOTS) do TCF.DYE_SLOT_OK[s] = true end

---------------------------------------------------------------- the recipes (Herbalism's Crafting list)
do
  local list = TCF.RECIPES.herbalism
  local brews = {}
  for _, d in ipairs(TCF.DYES) do
    if d.mats then
      local r = { dye = d.key, mats = d.mats, skill = d.skill, prof = "herbalism", fam = d.fam, gold = d.gold }
      list[#list + 1] = r; brews[#brews + 1] = r
    end
  end
  -- Prismatic Dye: one recipe per family and daily material; a cat sees the one for its own family
  -- and specialization (TCF:DyeRecipeItem)
  local dailiesOf = { mining = "blacksmithing", skinning = "leatherworking", cloth = "tailoring" }
  for _, fam in ipairs(TCF.FAMILY_KEYS) do
    local finds = TCF.RARE_FINDS and TCF.RARE_FINDS[fam] or {}
    local first = true
    for _, sp in ipairs(TCF.SPECS and TCF.SPECS[dailiesOf[fam]] or {}) do
      local mats = { [sp.daily] = 1 }
      for _, f in ipairs(finds) do mats[f.key] = 1 end
      local r = { dye = "dye_prism", mats = mats, skill = 275, prof = "herbalism", fam = fam, daily = sp.daily, firstDaily = first or nil }
      list[#list + 1] = r; brews[#brews + 1] = r
      first = false
    end
  end
  -- a dye teaches Herbalism only up to its own level: potions and harvests stay the way to train it
  for _, r in ipairs(brews) do r.teach = r.skill end
end

---------------------------------------------------------------- state
local function vatLevel(self)
  local db = self.db
  local v = db and tonumber(db.dyeVat) or 0
  if v ~= v then v = 0 end
  return max(0, min(#TCF.DYE_VATS, floor(v)))
end
function TCF:DyeVat() return vatLevel(self) end

-- a cat's dyes: slot -> { dye1, dye2 } (only valid entries are read)
function TCF:Dyes(class)
  local cd = self.db and self.db.classData and self.db.classData[class or self.db.class]
  if type(cd) ~= "table" then return {} end
  if type(cd.dyes) ~= "table" then cd.dyes = {} end
  return cd.dyes
end
local function dyeOf(entry, i)
  local k = type(entry) == "table" and entry[i]
  return type(k) == "string" and TCF.DYE_BY_KEY[k] or nil
end
-- the dyes on one slot (or nil): dye1, dye2
function TCF:SlotDyes(slot, class)
  local e = self:Dyes(class)[slot]
  local d1 = dyeOf(e, 1)
  if not d1 then return nil end
  local d2 = dyeOf(e, 2)
  if d2 == d1 then d2 = nil end
  return d1, d2
end

---------------------------------------------------------------- colours
local function shade(col)
  local lum = 0.3 * col[1] + 0.59 * col[2] + 0.11 * col[3]
  if lum < 0.22 then return { min(1, col[1] * 1.7 + 0.12), min(1, col[2] * 1.7 + 0.12), min(1, col[3] * 1.7 + 0.12) } end
  return { col[1] * 0.62, col[2] * 0.62, col[3] * 0.62 }
end
TCF.DyeShade = shade

-- a copy of a look item in dye colours. Cosmetics (TCF.ITEMS, which never go away) are cached, so the
-- same dye job is the same table; gear looks are made fresh by Gear.lua and copied fresh too.
local cache = {}
function TCF.DyedCopy(it, d1, d2)
  if type(it) ~= "table" or not d1 then return it end
  local key = d1.key .. ":" .. (d2 and d2.key or "")
  local byIt
  if type(it.id) == "string" and TCF.ITEMS[it.id] == it then
    byIt = cache[it.id]
    if not byIt then byIt = {}; cache[it.id] = byIt end
    if byIt[key] then return byIt[key] end
  end
  local out = {}
  for k, v in pairs(it) do out[k] = v end
  out.c1 = { d1.color[1], d1.color[2], d1.color[3] }
  out.c2 = d2 and { d2.color[1], d2.color[2], d2.color[3] } or shade(d1.color)
  out.dyed, out.dyeBase, out.dye1, out.dye2 = true, it, d1.key, d2 and d2.key or nil
  out.dyeAnimA = d1.special
  out.dyeAnimB = d2 and d2.special or (not d2 and d1.special) or nil
  -- effects and tap effects already know the rainbow flag (Cat.lua, CatVector.lua)
  if d1.special == "rainbow" then out.rainbow = true elseif it.rainbow then out.rainbow = nil end
  if byIt then byIt[key] = out end
  return out
end

-- the dye job the Dye Vat window is showing (slot, dye1, dye2), or nil
TCF.dyePreview = nil

-- Core.lua TCF:GetAppearance: the cat's dyed slots
function TCF:ApplyDyes(out, class)
  if type(out) ~= "table" or not self.db then return out end
  local dyes = self:Dyes(class)
  local pv = self.dyePreview
  for slot in pairs(TCF.DYE_SLOT_OK) do
    local it = out[slot]
    if type(it) == "table" and not it.dyed then
      local d1, d2
      if pv and pv.slot == slot then d1, d2 = pv.d1, pv.d2
      else d1, d2 = self:SlotDyes(slot, class) end
      if d1 then out[slot] = TCF.DyedCopy(it, d1, d2) end
    end
  end
  return out
end

---------------------------------------------------------------- brewing (Professions.lua hooks)
-- the dye a recipe makes, when this cat can see the recipe: its own family's gem and late dyes, and
-- the Prismatic Dye recipe for its specialization's daily material (the first one before it picks one)
function TCF:DyeRecipeItem(r)
  local d = TCF.DYE_BY_KEY[r.dye]
  if not d then return nil end
  if r.fam and self.MainProf and r.fam ~= self:MainProf() then return nil end
  if r.daily then
    local craft = self.CraftProf and self:CraftProf()
    local sp = self.Spec and craft and self:Spec(craft)
    if sp then
      if sp.daily ~= r.daily then return nil end
    elseif not r.firstDaily then
      return nil
    end
  end
  return d
end

-- why a dye recipe can't be brewed yet (after the skill check), or nil
function TCF:DyeBlocked(r)
  local d = TCF.DYE_BY_KEY[r.dye]
  if not d then return "This dye is not available." end
  if d.kind == "prism" and vatLevel(self) < 3 then return "Needs the Prismatic Dye Vat (Shop, Dyes)." end
  if r.gold then
    local s = self:ProfState()
    if (tonumber(s.gold) or 0) < r.gold then return string.format("Needs %s Trade Gold.", TCF.FormatBig(r.gold)) end
  end
end

-- Professions.lua TCF:Craft: the materials are used; the dyes go into this cat's materials
function TCF:DyeBrewed(r, s)
  local d = TCF.DYE_BY_KEY[r.dye]
  if not d then return false end
  if r.gold then s.gold = max(0, (tonumber(s.gold) or 0) - r.gold) end
  s.mats[d.key] = (s.mats[d.key] or 0) + d.makes
  self:ProfSkillUp("herbalism", r.teach or r.skill or 1)
  self.db.stats.dyesBrewed = (tonumber(self.db.stats.dyesBrewed) or 0) + d.makes
  self:Print(string.format("Brewed %d %s (you have %d). Apply dyes from the Appearance tab with the Dyes button.",
    d.makes, d.name, s.mats[d.key]))
  return true
end

-- the Crafting list's cache key: a class or specialization change shows other dye recipes
function TCF:DyeListSig()
  local craft = self.CraftProf and self:CraftProf()
  local sp = self.Spec and craft and self:Spec(craft)
  return tostring(self.db and self.db.class) .. ":" .. tostring(sp and sp.key)
end

---------------------------------------------------------------- buying a vat
function TCF:NextDyeVat()
  local lv = vatLevel(self)
  return TCF.DYE_VATS[lv + 1], lv + 1
end
function TCF:BuyDyeVat()
  local nxt, lv = self:NextDyeVat()
  if not nxt then return false, "You already have the Prismatic Dye Vat." end
  if (self.db.coins or 0) < nxt.coins then
    return false, string.format("The %s costs %s TapCoins.", nxt.name, TCF.Commas(nxt.coins))
  end
  if not self:SpendCoins(nxt.coins) then return false, "Not enough TapCoins." end
  self.db.dyeVat = lv
  self:Print(string.format("New: |cffffd100%s|r. %s", nxt.name, nxt.desc), true)
  self:PlaySound("buy")
  self:MarkDirty(); self:RefreshAll()
  return true
end

---------------------------------------------------------------- applying and washing out
-- the daily material a two-tone dye job would use (the one this cat has most of), or nil
function TCF:DyeMordant()
  local s = self:ProfState()
  local best, n = nil, 0
  for k in pairs(TCF.DAILY_MATS or {}) do
    local have = tonumber(s.mats[k]) or 0
    if have >= 1 and (have > n or (have == n and k < best)) then best, n = k, have end
  end
  return best
end

-- the look item a slot shows without its dye (nil: nothing to dye there; nil, true: a skin is worn and
-- hides the pattern, since the cat draws the skin's own markings instead)
function TCF:DyeSlotItem(slot)
  local look = self:GetAppearance()
  if slot == "pattern" and look.skin then return nil, true end
  local it = look[slot]
  if type(it) ~= "table" then return nil end
  return it.dyeBase or it
end

-- what a dye job needs: a list of { key, n } (dyes and the mordant), or nil and why not
function TCF:DyeCost(slot, k1, k2)
  if not TCF.DYE_SLOT_OK[slot] then return nil, "That slot can't be dyed." end
  local lv = vatLevel(self)
  if lv < 1 then return nil, "Buy a Basic Dye Vat in the Shop (Dyes) first." end
  local d1 = TCF.DYE_BY_KEY[k1 or ""]
  if not d1 then return nil, "Pick a dye." end
  local d2 = k2 and TCF.DYE_BY_KEY[k2] or nil
  if d2 == d1 then d2 = nil end
  if d2 and lv < 2 then return nil, "A trim colour needs the Two-Tone Dye Vat." end
  if (d1.special or (d2 and d2.special)) and lv < 3 then return nil, "Special dyes need the Prismatic Dye Vat." end
  local base, hidden = self:DyeSlotItem(slot)
  if not base then return nil, hidden and "Your skin hides the pattern." or "Your cat shows nothing in that slot." end
  if base.vec then return nil, "This piece keeps its own look and can't be dyed." end
  local c1, c2 = self:SlotDyes(slot)
  if c1 == d1 and c2 == d2 then return nil, "That slot already has these colours." end
  local cost = { { d1.key, 1 } }
  if d2 then
    cost[2] = { d2.key, 1 }
    local m = self:DyeMordant()
    cost[3] = { m or "mordant", 1 }
  end
  return cost
end

function TCF:CanApplyDye(slot, k1, k2)
  local cost, why = self:DyeCost(slot, k1, k2)
  if not cost then return false, why end
  local s = self:ProfState()
  for _, e in ipairs(cost) do
    if e[1] == "mordant" then return false, "A two-tone dye job needs 1 daily material (such as Enchanted Leather) as a mordant." end
    if (tonumber(s.mats[e[1]]) or 0) < e[2] then
      local d = TCF.DYE_BY_KEY[e[1]]
      return false, string.format("You have no %s left. Brew more in Herbalism's Crafting list.", d and d.name or e[1])
    end
  end
  return true, cost
end

function TCF:ApplyDye(slot, k1, k2)
  local ok, cost = self:CanApplyDye(slot, k1, k2)
  if not ok then return false, cost end
  local s = self:ProfState()
  local used = 0
  for _, e in ipairs(cost) do
    s.mats[e[1]] = s.mats[e[1]] - e[2]
    if TCF.DYE_BY_KEY[e[1]] then used = used + e[2] end
  end
  local d1 = TCF.DYE_BY_KEY[k1]
  local d2 = k2 and TCF.DYE_BY_KEY[k2] or nil
  if d2 == d1 then d2 = nil end
  self:Dyes()[slot] = { d1.key, d2 and d2.key or nil }
  self.db.stats.dyesUsed = (tonumber(self.db.stats.dyesUsed) or 0) + used
  local sl = TCF.SLOT_BY_KEY[slot]
  self:Print(string.format("Dyed %s: %s%s.", sl and sl.name or slot, d1.name, d2 and (" with " .. d2.name .. " trim") or ""), true)
  self:PlaySound("click")
  self:MarkDirty(); self:RefreshAll()
  return true
end

function TCF:WashDye(slot)
  local d = self:Dyes()
  if not d[slot] then return false, "That slot has no dye." end
  d[slot] = nil
  local sl = TCF.SLOT_BY_KEY[slot]
  self:Print(string.format("Washed the dye out of %s.", sl and sl.name or slot), true)
  self:PlaySound("click")
  self:MarkDirty(); self:RefreshAll()
  return true
end

---------------------------------------------------------------- text
-- a small square of the dye's colour, for chat and tooltips
function TCF.DyeSwatch(d, size)
  size = size or 12
  local col = d.color
  return string.format("|TInterface\\Buttons\\WHITE8X8:%d:%d:0:0:8:8:0:8:0:8:%d:%d:%d|t", size, size,
    floor(col[1] * 255 + 0.5), floor(col[2] * 255 + 0.5), floor(col[3] * 255 + 0.5))
end

-- the Crafting row's second line
function TCF.DyeInfoText(d)
  return string.format("|cffd38cffDye|r %s  |cffcccccc%d per brew, colours one slot (cosmetic only)|r", TCF.DyeSwatch(d, 10), d.makes)
end

local SPECIAL_TEXT = {
  rainbow = "Special: its colours slowly shift through the rainbow on your cat.",
  glow = "Special: it glows softly, pulsing brighter and dimmer.",
}
function TCF:DyeTooltip(tt, d)
  if not d then return end
  tt:AddLine("|c" .. TCF.RARITY[d.rarity].hex .. d.name .. "|r  " .. TCF.DyeSwatch(d, 14))
  tt:AddLine(d.kindText or "Dye", 0.83, 0.55, 1)
  tt:AddLine("Colours one cosmetic slot of your cat (a hat, a cape, a weapon, your pattern...). Open the Dye Vat with the Dyes button on the Appearance tab.", 1, 1, 1, true)
  if d.special then tt:AddLine(SPECIAL_TEXT[d.special], 0.5, 1, 0.8, true) end
  -- what it is brewed from, and which cats can brew it
  local from = {}
  for k, n in pairs(d.mats or {}) do
    local m = TCF.MAT_BY_KEY[k]
    from[#from + 1] = string.format("%s %s", TCF.FormatBig(n), m and m.name or k)
  end
  table.sort(from)
  if d.kind == "prism" then
    tt:AddLine("Brewed from one of each rare find of your cat's profession and 1 daily material.", 0.6, 0.8, 1, true)
  elseif #from > 0 then
    tt:AddLine("Brewed from " .. table.concat(from, ", ") .. (d.gold and (" and " .. TCF.FormatBig(d.gold) .. " Trade Gold") or "") .. ".", 0.6, 0.8, 1, true)
  end
  local fam = d.fam and TCF.FAMILIES[d.fam]
  if fam then
    local mine = self.MainProf and self:MainProf() == d.fam
    tt:AddLine(string.format("Only %s cats can brew it.", fam.name), mine and 0.6 or 1, mine and 0.6 or 0.5, mine and 0.6 or 0.3, true)
  end
  if d.special then tt:AddLine("Needs the Prismatic Dye Vat to apply.", 1, 0.82, 0, true) end
  tt:AddLine("Each dye job uses 1 dye. Washing a dye out is free.", 0.8, 0.8, 0.8, true)
  local have = self:ProfState().mats[d.key] or 0
  tt:AddLine(string.format("You have %d. Each brew makes %d.", have, d.makes), 1, 1, 1)
end

---------------------------------------------------------------- party (Party.lua hooks)
-- this cat's dyes as one short code ("h5:c5_9:p22"), at most room characters long (slots in the Dye
-- Vat's order; the ones that don't fit are left out)
function TCF:DyePartyCode(class, room)
  room = room or 255
  local parts, len = {}, 0
  for _, slot in ipairs(TCF.DYE_SLOTS) do
    local d1, d2 = self:SlotDyes(slot, class)
    if d1 then
      local p = SLOT_LETTER[slot] .. d1.code .. (d2 and ("_" .. d2.code) or "")
      local add = #p + (#parts > 0 and 1 or 0)
      if len + add <= room then parts[#parts + 1] = p; len = len + add end
    end
  end
  if #parts == 0 then return nil end
  return table.concat(parts, ":")
end

-- a friend's dye code onto the look built from their message (anything odd is skipped)
function TCF.DyeApplyCode(look, code)
  if type(look) ~= "table" or type(code) ~= "string" or #code > 120 then return look end
  local n = 0
  for part in code:gmatch("[^:]+") do
    n = n + 1
    if n > #TCF.DYE_SLOTS then break end
    local letter, a, b = part:match("^(%l)(%d+)_?(%d*)$")
    local slot = letter and LETTER_SLOT[letter]
    local d1 = a and TCF.DYE_BY_CODE[tonumber(a)]
    local d2 = b and b ~= "" and TCF.DYE_BY_CODE[tonumber(b)] or nil
    if d2 == d1 then d2 = nil end
    local it = slot and look[slot]
    if d1 and type(it) == "table" and not it.dyed then look[slot] = TCF.DyedCopy(it, d1, d2) end
  end
  return look
end

---------------------------------------------------------------- the cartoon cat: rainbow and glow
local Cat = TCF.CatClass
local function hsv(h)
  local i = floor(h * 6) % 6
  local f = h * 6 - floor(h * 6)
  local q = 1 - f
  if i == 0 then return 1, f, 0 elseif i == 1 then return q, 1, 0 elseif i == 2 then return 0, 1, f
  elseif i == 3 then return 0, q, 1 elseif i == 4 then return f, 0, 1 else return 1, 0, q end
end
local PIECE_SLOTS = { "head", "chest", "shoulder", "back", "acc", "main", "off" }
-- CatVector.lua Cat:VecApply: remember the textures of slots with an animated dye
if Cat then
  function Cat:DyeVecApply(look)
    local list = self.dyeAnim or {}
    for i = #list, 1, -1 do list[i] = nil end
    self.dyeAnim = list
    local vt = self.vt
    if not vt or not look then return end
    local function add(tex, mode, col, phase)
      if tex and mode then list[#list + 1] = { t = tex, mode = mode, c = col, ph = phase } end
    end
    for _, slot in ipairs(PIECE_SLOTS) do
      local it = look[slot]
      if type(it) == "table" and it.dyed and (it.dyeAnimA or it.dyeAnimB) then
        local prefix = slot
        if slot == "off" and vt.offw_a and vt.offw_a:IsShown() then prefix = "offw" end
        add(vt[prefix .. "_a"], it.dyeAnimA, it.c1, 0)
        add(vt[prefix .. "_b"], it.dyeAnimB, it.c2, 0.33)
      end
    end
    local pat = look.pattern
    if not look.skin and type(pat) == "table" and pat.dyed then
      for _, n in ipairs({ "patB", "patH", "patPL", "patPR" }) do add(vt[n], pat.dyeAnimA, pat.c1, 0) end
      for _, n in ipairs({ "patB2", "patH2" }) do add(vt[n], pat.dyeAnimB, pat.c2, 0.33) end
    end
    self.dyeT = self.dyeT or 0
    if #list > 0 then self:DyeVecUpdate(0) end
  end

  -- CatVector.lua Cat:VecUpdate: every frame, while the cartoon cat shows
  function Cat:DyeVecUpdate(elapsed)
    local list = self.dyeAnim
    if not list or #list == 0 then return end
    local t = (self.dyeT or 0) + (elapsed or 0)
    self.dyeT = t % 1000
    for _, e in ipairs(list) do
      local tex = e.t
      if tex and tex.IsShown and tex:IsShown() then
        if e.mode == "rainbow" then
          local r, g, b = hsv((t * 0.08 + e.ph) % 1)
          -- a soft cartoon rainbow: mixed with a little white
          tex:SetVertexColor(0.25 + 0.75 * r, 0.25 + 0.75 * g, 0.25 + 0.75 * b)
        elseif e.mode == "glow" then
          local k = 0.8 + 0.25 * sin(t * 2.4 + e.ph * 6)
          local col = e.c or { 1, 1, 1 }
          tex:SetVertexColor(min(1, col[1] * k + 0.05), min(1, col[2] * k + 0.05), min(1, col[3] * k + 0.05))
        end
      end
    end
  end
end

---------------------------------------------------------------- test boosts (TestTools.lua, test mode only)
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  R("Dyes", "dyevats", "Every Dye Vat", function(self)
    if vatLevel(self) >= #TCF.DYE_VATS then return false end
    self.db.dyeVat = #TCF.DYE_VATS
  end, { all = true })
  -- 20 of every dye, and 5 of each daily material for the two-tone mordant
  R("Dyes", "dyestack", "+20 of every dye", function(self)
    local s = self:ProfState()
    for _, d in ipairs(TCF.DYES) do s.mats[d.key] = (s.mats[d.key] or 0) + 20 end
    for k in pairs(TCF.DAILY_MATS or {}) do s.mats[k] = (s.mats[k] or 0) + 5 end
  end, { all = true })
  R("Dyes", "dyewash", "Wash out every dye", function(self)
    local cd = self.db.classData and self.db.classData[self.db.class]
    if type(cd) ~= "table" or type(cd.dyes) ~= "table" or next(cd.dyes) == nil then return false end
    cd.dyes = {}
  end)
  R("Dyes", "dyenovat", "No Dye Vat", function(self) self.db.dyeVat = nil end)
end
