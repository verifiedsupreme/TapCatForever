-- TapCatForever: the Fargodeep Claim's goods in the other professions (1.9.0, milestone M4, design 7.2).
-- About fifteen recipes put mine goods to work outside the mine. Each is skill-gated, sits in its
-- profession's own Crafting list (TCF.RECIPES) and wears a pick badge there (TCF.RecipeUsesMine):
--   Blacksmithing    Heavy and Solid Sharpening Stones from mine stone (the same Satchel supplies) and the
--                    Miner's Lamp Helm (a cosmetic with a glowing lamp, Data.lua and CosmeticFX.lua)
--   Leatherworking   the Salted Armor Kit: the Heavy Armor Kit with Rock Salt in place of a third of the leather
--   Tailoring        Moonstone Spellthread (Silken Spellthread with Lesser Moonstones in place of silk) and the
--                    Gem-Studded Hat (a cosmetic)
--   Herbalism        Crystal Vials (the next 10 brews make one more potion each, kept out of the plain sale
--                    like mine-made supplies), Transmute: Iron to Gold, and
--                    Potting Soil for a garden plot (its next 5 harvests give one more herb each, Herbalism.lua)
--   Dye Vats         ten mineral dyes (Dyes.lua: Clay Ochre, Coal Black, Malachite Green, Sapphire Blue, Gold Leaf; M5: Moonstone Silver,
--                    Citrine Lemon, Arcane Lilac, Diamond Ice, Dark Iron Red)
--   Fishing          Earthworm Bait and the Shiny Bauble: a share of the casts you reel in by hand bring the
--                    spot's best fish (Fishing.lua)
--   Cooking          Rock Salt counts as Mild Spices, and two salted dishes (Cooking.lua)
-- None of them pays TapCoins or adds power beyond what the profession already gives: the supplies are the
-- same Satchel supplies, the cosmetics are looks only.
-- Hooks: Professions.lua (TCF:RecipeItem, TCF:CraftBlocked, TCF:Craft, TCF:CraftAll) for the "mineUse"
-- recipes below; UI_Professions.lua draws their rows (TCF.UI.MineUseRecipeRow) and the badge.
local ADDON, TCF = ...
local MN = TCF.MINE
local floor, min, max, random = math.floor, math.min, math.max, math.random

---------------------------------------------------------------- the badge
-- does a recipe take anything from the mine? (worked out once per recipe)
function TCF.RecipeUsesMine(r)
  if type(r) ~= "table" then return false end
  if r.mineBadge == nil then
    local yes = false
    for k in pairs(type(r.mats) == "table" and r.mats or {}) do
      local m = TCF.MAT_BY_KEY[k]
      if m and m.prof == "mine" then yes = true end
    end
    r.mineBadge = yes
  end
  return r.mineBadge
end
-- the same for a dish (Cooking.lua's rows: { key, name, icon, ingredients, ... })
function TCF.DishUsesMine(r)
  if type(r) ~= "table" or type(r[4]) ~= "table" then return false end
  for _, k in ipairs(r[4]) do
    local m = TCF.MAT_BY_KEY[k]
    if m and m.prof == "mine" then return true end
  end
  return false
end
TCF.MINE_BADGE_ICON = "INV_Pick_02"
-- (M5 review) a recipe's materials in its need line: the mine goods first, then by key (UI_Professions.lua),
-- so a long line ("130/130 Heavy Leather, 200/200 Light Leather, ...") never cuts off the mine good
function TCF.MatOrderMineFirst(a, b)
  local ma, mb = TCF.MAT_BY_KEY[a], TCF.MAT_BY_KEY[b]
  local xa, xb = ma and ma.prof == "mine" or false, mb and mb.prof == "mine" or false
  if xa ~= xb then return xa end
  return a < b
end

---------------------------------------------------------------- supplies and cosmetics
-- the same Satchel supplies (Satchel.lua), made with mine goods. title: the recipe's own name in the list
local SUPPLIES = {
  -- (M5) about 15 minutes of digging each at the rate tools/mine_sim.py measures with the pick of that layer
  { supply = "s_stone1",  skill = 125, title = "Heavy Sharpening Stone (from mine stone)", mats = { mn_heavy = 300, mn_bar_iron = 40 } },
  { supply = "s_stone2",  skill = 200, title = "Solid Sharpening Stone (from mine stone)", mats = { mn_solid = 300, mn_bar_mithril = 40 } },
  { supply = "s_kit1",    skill = 125, title = "Salted Armor Kit",
    mats = { lightleather = 200, mediumleather = 200, heavyleather = 130, mn_salt = 25 } },
  { supply = "s_thread1", skill = 125, title = "Moonstone Spellthread", mats = { linen = 300, wool = 300, silk = 100, mn_moonstone = 2 } },
}
TCF.MINE_SUPPLY_RECIPES = {}
for _, e in ipairs(SUPPLIES) do
  local sp = TCF.SUPPLY_BY_KEY and TCF.SUPPLY_BY_KEY[e.supply]
  local list = sp and TCF.RECIPES[sp.craft]
  if list then
    local r = { supply = e.supply, skill = e.skill, n = 1, mats = e.mats, prof = sp.craft, title = e.title, mineSupply = true }
    list[#list + 1] = r
    TCF.MINE_SUPPLY_RECIPES[#TCF.MINE_SUPPLY_RECIPES + 1] = r
  end
end
-- A mine-made supply is the same item as the plain one, but the plain sale prices a supply from the ore,
-- leather or cloth of its plain recipe (Satchel.lua: 126,000 Trade Gold for a Solid Sharpening Stone), far
-- more than its mine goods sell for in the mine's own sale. So each cat counts the supplies it made from mine
-- goods (its trade's mineMade[supply]): the plain sale (TCF:SellMat, TCF:SellMatStack, the stack trim) sells
-- only the others, and the satchel loads the mine-made ones first.
-- how many of a supply in a cat's Bag (s: its trade) were made from mine goods, never more than it holds
function TCF:MineMadeHeld(key, s)
  s = s or self:ProfState()
  local t = type(s.mineMade) == "table" and s.mineMade
  if not t then return 0 end
  local n = tonumber(t[key])
  if n and n == n then n = floor(min(n, floor(tonumber(s.mats[key]) or 0))) end
  if not n or n ~= n or n <= 0 then t[key] = nil; return 0 end
  t[key] = n
  return n
end
-- counts n more of a good in a cat's Bag as made from mine goods (after they were added to the Bag)
function TCF:MineMadeAdd(key, s, n)
  s = s or self:ProfState()
  local k = self:MineMadeHeld(key, s) + (n or 1)
  if type(s.mineMade) ~= "table" then s.mineMade = {} end
  s.mineMade[key] = k
  self:MineMadeHeld(key, s)
end
-- how many of a material the plain sale may sell from a cat's Bag. (M5 review) The extra potion a Crystal
-- Vial gives is counted the same way: a potion sells for 1.2 times its herbs, so a sold vial potion would
-- turn 2 Glass into Trade Gold far past what mine goods earn.
function TCF:MatSellCount(key, s)
  s = s or self:ProfState()
  local have = tonumber(s.mats[key]) or 0
  if TCF.SUPPLY_BY_KEY[key] or (TCF.POTION_BY_KEY and TCF.POTION_BY_KEY[key]) then return max(0, floor(have) - self:MineMadeHeld(key, s)) end
  return have
end
-- the satchel is about to take one supply from the Bag: a mine-made one when there is one
function TCF:MineMadeUsed(key, s)
  local n = self:MineMadeHeld(key, s)
  if n > 0 then s.mineMade[key] = n > 1 and n - 1 or nil end
end
-- the plain sale found only mine-made supplies to sell
function TCF:MineMadeNoSale(key)
  local pot = TCF.POTION_BY_KEY and TCF.POTION_BY_KEY[key]
  if pot then
    self:Print(string.format("Your %s came from Crystal Vials, so they don't sell. Drink them instead.", pot.name), true)
    return
  end
  local sp = TCF.SUPPLY_BY_KEY[key]
  self:Print(string.format("Your %s were made from mine goods, so they don't sell. Pack them in the satchel instead.",
    sp and sp.name or "supplies"), true)
end
do
  local crafted = TCF.SupplyCrafted
  if crafted then
    function TCF:SupplyCrafted(r, s)
      crafted(self, r, s)
      if r.mineSupply then self:MineMadeAdd(r.supply, s, r.n or 1) end
    end
  end
  local tip = TCF.SupplyTooltip
  if tip then
    function TCF:SupplyTooltip(tt, key, opts)
      tip(self, tt, key, opts)
      local n = self:MineMadeHeld(key)
      if n > 0 and not (opts and opts.noCount) then
        tt:AddLine(string.format("%s of them were made from mine goods. Those are for the satchel and don't sell.", TCF.Commas(n)), 0.85, 0.7, 0.45, true)
      end
    end
  end
end
-- cosmetics (Data.lua's craft list). Added after Professions.lua scaled the other cosmetic recipes up, so
-- these amounts are the ones the design asks for.
local COSMETICS = {
  { item = "craft_mn_lamphelm", prof = "blacksmithing", skill = 175, mats = { mn_bar_steel = 20, mn_glass = 4, mn_citrine = 1 } },
  { item = "craft_mn_gemhat",   prof = "tailoring",     skill = 150, mats = { silk = 300, mn_tigerseye = 2, mn_mossagate = 2, mn_jade = 2 } },
}
for _, e in ipairs(COSMETICS) do
  local list = TCF.RECIPES[e.prof]
  if list and TCF.ITEMS[e.item] then
    list[#list + 1] = { item = e.item, prof = e.prof, skill = e.skill, mats = e.mats, cosmetic = true }
  end
end

---------------------------------------------------------------- uses: vials, transmute, soil, bait
-- rows the Crafting list shows like items: id, name, icon, rarity, about. Each recipe is { mineUse = key }.
TCF.MINE_USES = {
  { id = "mu_vials",     name = "Crystal Vials", icon = "INV_Drink_06", rarity = 2, prof = "herbalism", skill = 50,
    mats = { mn_glass = 2 }, about = "Your next 10 brews each make one more potion. That one is for drinking: it doesn't sell.", vials = 10 },
  { id = "mu_transmute", name = "Transmute: Iron to Gold", icon = "INV_Ingot_03", rarity = 3, prof = "herbalism", skill = 170,
    mats = { mn_bar_iron = 1, goldthorn = 1 }, about = "Turns an Iron Bar into a Gold Bar, for the camp or the Dye Vat.", makes = "mn_bar_gold" },
  { id = "mu_soil",      name = "Potting Soil", icon = "INV_Misc_Dust_01", rarity = 2, prof = "herbalism", skill = 25,
    mats = { mn_soil = 1 }, about = "Goes on the plot with the least soil: its next 5 harvests each give one more herb.", soil = 5 },
  { id = "mu_worms",     name = "Earthworm Bait", icon = "INV_Misc_MonsterTail_03", rarity = 1, prof = "fishing", skill = 1,
    mats = { mn_worm = 5 }, about = "For your next 20 casts reeled in by hand: a 15% chance of the spot's best fish.", bait = "worm", casts = 20 },
  { id = "mu_bauble",    name = "Shiny Bauble", icon = "INV_Misc_Orb_03", rarity = 2, prof = "fishing", skill = 100,
    mats = { mn_bar_tin = 1, mn_malachite = 1 }, about = "For your next 40 casts reeled in by hand: a 25% chance of the spot's best fish.", bait = "bauble", casts = 40 },
}
TCF.MINE_USE_BY_KEY = {}
-- bait: the better one is used first; chance: of the spot's best fish on a cast reeled in with it
TCF.MINE_BAITS = { { key = "bauble", chance = 0.25 }, { key = "worm", chance = 0.15 } }
for _, u in ipairs(TCF.MINE_USES) do
  u.mineUse = true
  TCF.MINE_USE_BY_KEY[u.id] = u
  local list = TCF.RECIPES[u.prof]
  if list then list[#list + 1] = { mineUse = u.id, prof = u.prof, skill = u.skill, mats = u.mats } end
end

-- the plot the next Potting Soil goes on: the one with the fewest soiled harvests left (the first on a tie)
function TCF:MineSoilPlot()
  local g = self.GardenState and self:GardenState()
  if not g then return nil end
  local best, bestN
  for i = 1, tonumber(g.n) or 0 do
    local n = type(g.soil) == "table" and tonumber(g.soil[i]) or 0
    if not bestN or n < bestN then best, bestN = i, n end
  end
  return best, bestN or 0
end

-- why a use can't be made now (after the skill check), or nil
function TCF:MineUseBlocked(r)
  local u = TCF.MINE_USE_BY_KEY[r.mineUse]
  if not u then return "This recipe is not available." end
  if u.soil and not self:MineSoilPlot() then return "You have no garden plot yet." end
end

local function bagOf(s) return s.mats end
-- what a crafted use does (Professions.lua TCF:Craft has taken the goods already)
function TCF:MineUseCrafted(r, s)
  local u = TCF.MINE_USE_BY_KEY[r.mineUse]
  if not u then return end
  local mats = bagOf(s)
  local line
  if u.vials then
    local a = self.AlchemyState and self:AlchemyState() or {}
    a.vials = max(0, floor(tonumber(a.vials) or 0)) + u.vials
    line = string.format("Crystal Vials ready: your next %d brews each make one more potion.", a.vials)
  elseif u.makes then
    mats[u.makes] = (mats[u.makes] or 0) + 1
    line = string.format("Transmuted an Iron Bar into a Gold Bar (you have %s).", TCF.Commas(floor(mats[u.makes])))
  elseif u.soil then
    local g = self:GardenState()
    local i = self:MineSoilPlot()
    if type(g.soil) ~= "table" then g.soil = {} end
    g.soil[i] = max(0, floor(tonumber(g.soil[i]) or 0)) + u.soil
    line = string.format("Fresh soil on plot %d: its next %d harvests each give one more herb.", i, g.soil[i])
  elseif u.bait then
    local f = self.FishState and self:FishState()
    if f then
      if type(f.baits) ~= "table" then f.baits = {} end
      f.baits[u.bait] = max(0, floor(tonumber(f.baits[u.bait]) or 0)) + u.casts
      line = string.format("%s on: %d casts with it.", u.name, f.baits[u.bait])
    end
  end
  if line and not self.tradeQuiet then self:Print(line) end
end

-- "Made Crystal Vials 3 times" (Make all's one line)
function TCF:MineUseSummary(r, made)
  local u = TCF.MINE_USE_BY_KEY[r.mineUse]
  local name = u and u.name or "it"
  if u and u.makes then return string.format("Transmuted %d Iron Bar%s into Gold Bars", made, made == 1 and "" or "s") end
  return string.format("Made %s %d time%s", name, made, made == 1 and "" or "s")
end

-- Crystal Vials: one more potion from this brew, while any are left (Professions.lua TCF:Craft)
function TCF:MineVialBrew(s)
  local a = type(s) == "table" and type(s.alch) == "table" and s.alch
  local n = a and floor(tonumber(a.vials) or 0) or 0
  if n <= 0 then return 0 end
  a.vials = n - 1
  return 1
end
function TCF:MineVialsLeft()
  local a = self.AlchemyState and self:AlchemyState()
  return a and max(0, floor(tonumber(a.vials) or 0)) or 0
end

-- bait: a cast reeled in by hand uses one cast of the best bait on; with its chance, a fish becomes the
-- spot's best fish (the last one the spot lists). Junk and treasure use the cast too.
function TCF:FishBaitCast(f, spot, key, kind)
  local b = type(f) == "table" and type(f.baits) == "table" and f.baits
  if not b then return key end
  for _, bt in ipairs(TCF.MINE_BAITS) do
    local n = floor(tonumber(b[bt.key]) or 0)
    if n > 0 then
      b[bt.key] = n > 1 and n - 1 or nil
      if kind == "fish" and spot and type(spot.fish) == "table" and random() < bt.chance then
        return spot.fish[#spot.fish]   -- (TCF:CatchFish puts the fish in the Bag after this)
      end
      return key
    end
  end
  return key
end
-- the casts of bait left: total, and the best bait's name
function TCF:FishBaitLeft()
  local f = self.FishState and self:FishState()
  local b = f and type(f.baits) == "table" and f.baits
  if not b then return 0 end
  local n, best = 0, nil
  for _, bt in ipairs(TCF.MINE_BAITS) do
    local c = floor(tonumber(b[bt.key]) or 0)
    if c > 0 then n = n + c; best = best or bt.key end
  end
  local u = best and TCF.MINE_USE_BY_KEY[best == "worm" and "mu_worms" or "mu_bauble"]
  return n, u and u.name or nil
end

-- the tooltip of a use's recipe (UI_Professions.lua)
function TCF:MineUseTooltip(tt, r)
  local u = TCF.MINE_USE_BY_KEY[r.mineUse]
  if not u then return end
  local col = TCF.RARITY and TCF.RARITY[u.rarity] and TCF.RARITY[u.rarity].hex
  tt:AddLine(col and ("|c" .. col .. u.name .. "|r") or u.name, 1, 0.82, 0)
  tt:AddLine(u.about, 0.2, 1, 0.2, true)
  if u.vials then
    tt:AddLine(string.format("Vials ready now: %d brews.", self:MineVialsLeft()), 1, 1, 1)
  elseif u.soil then
    local i, n = self:MineSoilPlot()
    if i then tt:AddLine(string.format("Next goes on plot %d (%d soiled harvests left there).", i, n), 1, 1, 1) end
  elseif u.bait then
    local n, name = self:FishBaitLeft()
    tt:AddLine(n > 0 and string.format("Bait on now: %d casts (%s first).", n, name) or "No bait on now.", 1, 1, 1)
  end
  tt:AddLine("Made with goods from the mine.", 0.8, 0.8, 0.8, true)
end
-- the short line under a use's name in the Crafting list
function TCF.MineUseInfo(u)
  if u.vials then return "Alchemy: +1 potion from each of the next 10 brews" end
  if u.makes then return "Alchemy: 1 Iron Bar into 1 Gold Bar" end
  if u.soil then return "Garden: +1 herb from a plot's next 5 harvests" end
  if u.bait then return string.format("Bait: %d casts, %d%% chance of the best fish", u.casts, u.bait == "worm" and 15 or 25) end
  return ""
end

---------------------------------------------------------------- test boosts (TestTools.lua, test mode only)
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  -- every mine recipe can be made: the skills they need, and the goods from outside the mine they take
  R("Mine", "mineuseskills", "Mine: skills for the mine recipes", function(self)
    local s = self:ProfState()
    for _, list in pairs(TCF.RECIPES) do
      for _, r in ipairs(list) do
        if TCF.RecipeUsesMine(r) and r.prof and r.skill then
          s.skill[r.prof] = max(tonumber(s.skill[r.prof]) or 1, r.skill)
          for k, n in pairs(r.mats) do
            local m = TCF.MAT_BY_KEY[k]
            if m and m.prof ~= "mine" then s.mats[k] = max(s.mats[k] or 0, n * 5) end
          end
        end
      end
    end
    s.skill.cooking = max(tonumber(s.skill.cooking) or 1, 160)
  end, { all = true })
  -- every cat's supplies count as made the plain way again (they sell at the plain price)
  R("Mine", "minemadereset", "Mine: forget which supplies were made from mine goods", function(self)
    local n = 0
    local list = TCF.TradeClasses and TCF.TradeClasses(self) or { self.db.class }
    for _, cl in ipairs(list) do
      local s = self:ProfState(cl)
      if s.mineMade ~= nil then s.mineMade = nil; n = n + 1 end
    end
    return n > 0
  end)
  -- vials, soil and bait used up again
  R("Mine", "mineusereset", "Mine: no vials, soil or bait left", function(self)
    local a = self.AlchemyState and self:AlchemyState()
    if a then a.vials = nil end
    local g = self.GardenState and self:GardenState()
    if g then g.soil = nil end
    local f = self.FishState and self:FishState()
    if f then f.baits = nil end
  end)
end
