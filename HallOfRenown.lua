-- TapCatForever: the Hall of Renown (1.7.17). Late cats hold thousands of Renown points that the
-- Renown shop (ProfDepth.lua, 1,850 points for every perk) can't use. The Hall gives them somewhere to go:
--   * Legacy perks: four perks with no top rank, each rank about 12% dearer than the last
--     (100 x 1.12^rank points). They open once every Renown shop perk is at its top rank, so they
--     only ever take the points nothing else can use.
--       Prosperity   +1% Trade Gold per rank (on top of Renown)
--       Deep Veins   +1% goods from the spots per rank
--       Lucky Paw    rare finds likelier, with diminishing returns (never more than +50%)
--       Swift Orders the order board refills 2% sooner per rank after an order is filled, never
--                    sooner than 10 minutes (more orders an hour, so more order TapCoins: on purpose,
--                    it is the one Legacy perk that pays a little TapCoin income for active players)
--   * Regalia (cosmetic only): the Tycoon's Crest effect in 12 ranks (bronze, silver, gold, emerald,
--     amethyst, then a rainbow crest), each rank grander than the last; Golden Paws (a tap effect)
--     and the Gilded Tool (the hand tool on the spots page turns gold).
--   * Milestones on this cat's highest Renown ever: 1,000 the title Tradesman, 2,500 Master Trader,
--     5,000 Merchant Baron, 10,000 the Gilded Tycoon Cat skin, 20,000 the Skyborne Ledger Cat companion.
--     Each is also a class achievement with a few TapCoins (ClassAchievements.lua pays them).
--   * The realm leaderboard shares the best Renown of any of your cats (Leaderboard.lua, L2).
-- Everything is per cat (its own trade: db.classData[class].trade.hall), like Renown itself.
-- Titles and companions are the account's, as always. Points only come from selling the business,
-- so nothing here can be bought with TapCoins or Trade Gold.
local ADDON, TCF = ...
local floor, min, max = math.floor, math.min, math.max

local function S(self) return self:ProfState() end
local function D(self) return TCF.DepthState(self) end
-- this cat's Hall: legacy ranks, crest rank, regalia owned, milestones reached
local function hall(self, s)
  s = s or S(self)
  local h = s.hall
  if type(h) ~= "table" then h = {}; s.hall = h end
  if type(h.legacy) ~= "table" then h.legacy = {} end
  if type(h.miles) ~= "table" then h.miles = {} end
  h.crest = max(0, floor(tonumber(h.crest) or 0))
  return h, s
end
TCF.HallState = hall

---------------------------------------------------------------- Legacy perks
TCF.HALL_LEGACY_BASE, TCF.HALL_LEGACY_GROWTH = 100, 1.12
TCF.HALL_ORDER_FLOOR, TCF.HALL_ORDER_STEP = 10 * 60, 0.98
TCF.HALL_LUCK_CAP, TCF.HALL_LUCK_STEP = 0.5, 0.97
TCF.HALL_LEGACY = {
  { key = "prosperity", name = "Prosperity",   icon = "INV_Misc_Coin_03",
    text = "Each rank adds 1% to this cat's Trade Gold, on top of Renown." },
  { key = "veins",      name = "Deep Veins",   icon = "INV_Ore_Mithril_02",
    text = "Each rank adds 1% to the goods this cat's spots gather." },
  { key = "luckypaw",   name = "Lucky Paw",    icon = "INV_Misc_Gem_Pearl_02",
    text = "Rare finds are a little likelier with each rank. Each rank adds a bit less than the last, up to 50% likelier." },
  { key = "swift",      name = "Swift Orders", icon = "INV_Misc_Note_01",
    text = "After you fill a work order, the order board refills 2% sooner per rank, down to 10 minutes." },
}
TCF.HALL_LEGACY_BY_KEY = {}
for _, p in ipairs(TCF.HALL_LEGACY) do TCF.HALL_LEGACY_BY_KEY[p.key] = p end

-- the highest Swift Orders rank that still helps (after it the 10-minute floor is reached)
TCF.HALL_SWIFT_MAX = (function()
  local r = 0
  while (TCF.ORDER_REFILL or 900) * TCF.HALL_ORDER_STEP ^ r > TCF.HALL_ORDER_FLOOR do r = r + 1 end
  return r
end)()

function TCF:HallLegacyRank(key)
  if not self.db then return 0 end
  return max(0, floor(tonumber(hall(self).legacy[key]) or 0))
end
-- the cost of the next rank (nil: Swift Orders is at its best)
function TCF.HallLegacyCostAt(rank)
  local c = TCF.HALL_LEGACY_BASE * TCF.HALL_LEGACY_GROWTH ^ rank
  return max(5, floor(c / 5 + 0.5) * 5)
end
function TCF:HallLegacyCost(key)
  local rank = self:HallLegacyRank(key)
  if key == "swift" and rank >= TCF.HALL_SWIFT_MAX then return nil end
  return TCF.HallLegacyCostAt(rank)
end
-- Legacy perks open once every Renown shop perk is at its top rank (a mini-game's side perk doesn't count)
function TCF:HallLegacyOpen()
  for _, p in ipairs(TCF.RENOWN_PERKS or {}) do
    if not p.side and self:RenownPerk(p.key) < #p.costs then return false end
  end
  return true
end
function TCF:BuyHallLegacy(key)
  local p = TCF.HALL_LEGACY_BY_KEY[key]
  if not p then return false end
  if not self:HallLegacyOpen() then return false, "Legacy perks open once every perk in the Renown shop is at its top rank." end
  local cost = self:HallLegacyCost(key)
  if not cost then return false, p.name .. " is already as fast as it gets." end
  local d = D(self)
  if (d.rp or 0) < cost then return false, string.format("You need %s Renown points.", TCF.Commas(cost)) end
  local h = hall(self)
  d.rp = d.rp - cost
  h.legacy[key] = self:HallLegacyRank(key) + 1
  self:Print(string.format("%s, rank %d: %s", p.name, h.legacy[key], self:HallLegacyEffect(key)), true)
  self:PlaySound("buy")
  self:MarkDirty()
  return true
end

function TCF:HallGoldMult() return 1 + 0.01 * self:HallLegacyRank("prosperity") end
function TCF:HallGoodsMult() return 1 + 0.01 * self:HallLegacyRank("veins") end
function TCF:HallLuckBonus(rank)
  rank = rank or self:HallLegacyRank("luckypaw")
  return TCF.HALL_LUCK_CAP * (1 - TCF.HALL_LUCK_STEP ^ rank)
end
-- seconds until the next work order after one is filled
function TCF:OrderRefill(rank)
  rank = rank or self:HallLegacyRank("swift")
  return max(TCF.HALL_ORDER_FLOOR, floor((TCF.ORDER_REFILL or 900) * TCF.HALL_ORDER_STEP ^ rank + 0.5))
end
local function mmss(sec) return string.format("%d:%02d", floor(sec / 60), sec % 60) end
-- what a perk does now, in a few words ("+12% Trade Gold")
function TCF:HallLegacyEffect(key, rank)
  rank = rank or self:HallLegacyRank(key)
  if key == "prosperity" then return string.format("+%d%% Trade Gold", rank)
  elseif key == "veins" then return string.format("+%d%% goods", rank)
  elseif key == "luckypaw" then return string.format("rare finds +%.1f%% likelier", self:HallLuckBonus(rank) * 100)
  elseif key == "swift" then return string.format("the board refills after %s", mmss(self:OrderRefill(rank))) end
  return ""
end

-- the perks reach the game through these (the base functions stay as they were)
local baseEarnGold = TCF.EarnGold
function TCF:EarnGold(n, plain)
  if not plain and self.db then
    local m = self:HallGoldMult()
    if m ~= 1 then n = (tonumber(n) or 0) * m end
  end
  return baseEarnGold(self, n, plain)
end
local baseMats = TCF.OpMatsPerCycle
function TCF:OpMatsPerCycle(prof, i) return baseMats(self, prof, i) * self:HallGoodsMult() end
local baseRare = TCF.RareFindChance
if baseRare then
  function TCF:RareFindChance(f, i) return baseRare(self, f, i) * (1 + self:HallLuckBonus()) end
end

---------------------------------------------------------------- Regalia
TCF.HALL_CREST_COSTS = { 500, 700, 1000, 1400, 1900, 2700, 3800, 5300, 7400, 10000, 14000, 20000 }
TCF.HALL_PAWS_COST, TCF.HALL_TOOL_COST = 3000, 5000
local ROMAN = { "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII" }
-- tint by rank: bronze, silver, gold, emerald, amethyst, then a rainbow crest
local TINTS = {
  { "Bronze",    { 0.90, 0.58, 0.30 }, 2 }, { "Bronze",    { 0.96, 0.64, 0.34 }, 2 },
  { "Silver",    { 0.80, 0.86, 0.96 }, 3 }, { "Silver",    { 0.88, 0.93, 1.00 }, 3 },
  { "Gold",      { 1.00, 0.80, 0.30 }, 4 }, { "Gold",      { 1.00, 0.86, 0.38 }, 4 },
  { "Emerald",   { 0.30, 1.00, 0.55 }, 4 }, { "Emerald",   { 0.38, 1.00, 0.62 }, 4 },
  { "Amethyst",  { 0.74, 0.44, 1.00 }, 5 }, { "Amethyst",  { 0.80, 0.52, 1.00 }, 5 },
  { "Amethyst",  { 0.86, 0.60, 1.00 }, 5 }, { "Prismatic", { 1.00, 1.00, 1.00 }, 5 },
}
TCF.HALL_CREST_TINTS = TINTS
function TCF.HallCrestId(rank) return "renown_crest_" .. rank end

local function addItem(it)
  if TCF.ITEMS[it.id] then return TCF.ITEMS[it.id] end
  it.price = TCF.RARITY[it.rarity].price
  if it.slot == "effect" then
    local fx = TCF.FX[it.art]
    it.fxLayer, it.fxAnim = fx.layer, fx.anim
  end
  TCF.ITEMS[it.id] = it
  TCF.ITEM_LIST[#TCF.ITEM_LIST + 1] = it
  return it
end

-- the crest's animated layers (CatAnim.lua), grander with each rank
local function glow(col, lo, hi, speed) return { kind = "pulse", sprite = "a_catglow", rect = { 0, 0, 512, 512 }, color = col, a = { lo, hi }, speed = speed or 1.8, blend = "ADD", at = "behind" } end
local FUR = { { 170, 300, 340, 440 }, { 160, 110, 350, 260 } }
local function crestLayers(rank, col, rainbow)
  local L = {}
  local function add(layer) if rainbow then layer.rainbow = true; layer.color = nil end; L[#L + 1] = layer end
  if rank >= 2 then add(glow(col, 0.12 + 0.02 * rank, 0.35 + 0.03 * rank, 1.6)) end
  if rank >= 3 then add({ kind = "glint", sprite = "a_spark", n = min(5, 1 + floor(rank / 3)), spots = FUR, size = { 22, 34 }, life = 0.7, gap = { 0.3, 1.6 }, color = col, blend = "ADD" }) end
  if rank >= 5 then add({ kind = "particles", sprite = "a_spark", n = min(7, rank - 2), box = { 140, 300, 372, 450 }, vx = { -10, 10 }, vy = { -75, -45 }, life = { 1.4, 2.2 }, size = { 12, 20 }, sway = 8, color = col, blend = "ADD", at = "front" }) end
  if rank >= 7 then add({ kind = "particles", sprite = "a_wisp", n = min(5, rank - 5), box = { 110, 200, 402, 440 }, vx = { -8, 8 }, vy = { -55, -30 }, life = { 1.8, 2.8 }, size = { 30, 46 }, sway = 10, color = col, alpha = 0.6, blend = "ADD", at = "behind" }) end
  if rank >= 9 then add({ kind = "glint", sprite = "a_spark", n = 3, spots = { { 180, 40, 340, 120 } }, size = { 18, 28 }, life = 0.7, gap = { 0.3, 1.4 }, color = col, blend = "ADD", at = "front" }) end
  if rank >= 11 then L[#L + 1] = { kind = "particles", sprite = "t_coin", n = rank - 8, box = { 90, 20, 422, 120 }, vx = { -14, 14 }, vy = { 50, 80 }, life = { 3.0, 4.2 }, size = { 16, 22 }, sway = 16, spin = { -1.5, 1.5 }, color = { 1, 0.85, 0.35 }, at = "front" } end
  return L
end

for rank, t in ipairs(TINTS) do
  local rainbow = rank == #TINTS
  local it = addItem({ id = TCF.HallCrestId(rank), slot = "effect", art = "fx_rays", name = string.format("Tycoon's Crest %s (%s)", ROMAN[rank], t[1]),
    rarity = t[3], c1 = t[2], icon = rank >= 9 and "INV_Crown_02" or "INV_Crown_01", source = "renown", crest = rank, rainbow = rainbow or nil })
  TCF.ITEM_ANIM[it.id] = crestLayers(rank, t[2], rainbow)
end
addItem({ id = "tap_goldenpaws", slot = "tap", art = "paw", name = "Golden Paws", rarity = 4, c1 = { 1, 0.80, 0.28 },
  icon = "INV_Misc_Coin_04", source = "renown", hallCost = TCF.HALL_PAWS_COST })

function TCF:HallCrestRank() return self.db and hall(self).crest or 0 end
function TCF:HallCrestCost() return TCF.HALL_CREST_COSTS[self:HallCrestRank() + 1] end

local function spend(self, cost)
  local d = D(self)
  if (d.rp or 0) < cost then return false end
  d.rp = d.rp - cost
  return true
end
-- gives a Hall cosmetic to this cat; it wears a new crest straight away when it wore an older one or none.
-- A cat that already has the item (its Hall data lost in a merge) keeps it as it is: no duplicate salvage.
local function give(self, it)
  if not self:Owned()[it.id] then self:GrantItem(it, "Hall of Renown") end
  if it.slot == "effect" then
    local cur = self:GetLoadout() and self:GetLoadout().effect
    local curIt = cur and TCF.ITEMS[cur]
    if not curIt or curIt.crest then self:Equip(it) end
  end
end
function TCF:BuyHallCrest()
  local cost = self:HallCrestCost()
  if not cost then return false, "Your Tycoon's Crest is at its top rank." end
  if not spend(self, cost) then return false, string.format("You need %s Renown points.", TCF.Commas(cost)) end
  local h = hall(self)
  h.crest = h.crest + 1
  give(self, TCF.ITEMS[TCF.HallCrestId(h.crest)])
  self:PlaySound("buy")
  self:MarkDirty(); self:RefreshAll()
  return true
end
function TCF:HallOwnsPaws() return self.db and self:Owned()["tap_goldenpaws"] and true or false end
function TCF:BuyHallPaws()
  if self:HallOwnsPaws() then return false, "This cat already has Golden Paws." end
  if not spend(self, TCF.HALL_PAWS_COST) then return false, string.format("You need %s Renown points.", TCF.Commas(TCF.HALL_PAWS_COST)) end
  hall(self).paws = true
  give(self, TCF.ITEMS.tap_goldenpaws)
  self:PlaySound("buy")
  self:MarkDirty(); self:RefreshAll()
  return true
end
function TCF:HallOwnsTool() return self.db and hall(self).tool and true or false end
function TCF:HallToolOn() return self:HallOwnsTool() and hall(self).toolOff ~= true end
function TCF:BuyHallTool()
  if self:HallOwnsTool() then return false, "This cat already has the Gilded Tool." end
  if not spend(self, TCF.HALL_TOOL_COST) then return false, string.format("You need %s Renown points.", TCF.Commas(TCF.HALL_TOOL_COST)) end
  local h = hall(self)
  h.tool, h.toolOff = true, nil
  self:Print("Gilded Tool: your hand tool shines gold on the spots page. Turn it off or on in the Hall of Renown.", true)
  self:PlaySound("buy")
  self:HallToolRefresh()
  self:MarkDirty(); self:RefreshAll()
  return true
end
function TCF:SetHallTool(on)
  if not self:HallOwnsTool() then return false end
  hall(self).toolOff = (not on) or nil
  self:HallToolRefresh()
  self:MarkDirty()
  return true
end
-- the spots page's tool buttons (UI_Professions.lua) call this with their icon texture. locked: the
-- spot can't be picked yet, so the button stays grey with no gold (nil keeps the last state)
local toolTex = setmetatable({}, { __mode = "k" })
function TCF:HallToolLook(tex, locked)
  if not tex then return end
  toolTex[tex] = true
  if locked ~= nil then tex.hallLocked = locked and true or nil end
  local gold = self:HallToolOn() and not tex.hallLocked
  if tex.SetDesaturated then tex:SetDesaturated((gold or tex.hallLocked) and true or false) end
  if gold then tex:SetVertexColor(1, 0.84, 0.36) else tex:SetVertexColor(1, 1, 1) end
end
function TCF:HallToolRefresh() for tex in pairs(toolTex) do self:HallToolLook(tex) end end
local baseToolName = TCF.ToolName
function TCF:ToolName(prof, lvl)
  local n = baseToolName(self, prof, lvl)
  if self.db and self:HallToolOn() then n = "Gilded " .. n end
  return n
end

---------------------------------------------------------------- Milestones
-- the Gilded Tycoon Cat: gold fur in a tycoon's waistcoat (pattern "ledger", HallOfRenownArt.lua)
addItem({ id = "skin_tycoon", slot = "skin", art = "cat_fur", name = "Gilded Tycoon Cat", rarity = 5, c1 = { 1.00, 0.80, 0.36 }, alpha = 1,
  overlay = { "pat_ledger", { 0.16, 0.42, 0.30 }, { 1.00, 0.86, 0.40 } }, eyes = { 0.30, 0.90, 0.55 }, icon = "INV_Misc_Coin_02",
  source = "skin", get = { kind = "renown", renown = 10000 } })
TCF.ITEM_ANIM.skin_tycoon = {
  { kind = "scroll", sprite = "a_shine", regions = { "body", "head", "paws" }, scale = 300, vx = 95, vy = 0, color = { 1, 0.88, 0.5 }, alpha = 0.55, blend = "ADD" },
  { kind = "glint", sprite = "a_spark", n = 3, spots = { { 290, 184, 318, 212 }, { 170, 354, 190, 374 }, { 246, 396, 266, 420 } }, size = { 18, 28 }, life = 0.7, gap = { 0.4, 1.6 }, color = { 1, 0.92, 0.6 }, blend = "ADD", at = "front" },
  { kind = "particles", sprite = "t_coin", n = 2, box = { 90, 20, 422, 120 }, vx = { -14, 14 }, vy = { 50, 80 }, life = { 3.0, 4.2 }, size = { 16, 22 }, sway = 16, spin = { -1.5, 1.5 }, color = { 1, 0.85, 0.35 }, at = "front" },
}

-- the Skyborne Ledger Cat: a Skyborne cat model (display 144908 in WoW: Forever's own data)
if TCF.COMPANIONS and not TCF.COMPANION_BY_KEY.skyledger then
  local c = { key = "skyledger", name = "Skyborne Ledger Cat", display = 144908, price = 0, rarity = 5,
    desc = "A Skyborne cat who keeps the books for the biggest businesses.", index = #TCF.COMPANIONS + 1, renown = 20000,
    earnText = "Earned when one of your cats reaches 20,000 Renown.", earnInfo = "|cffffd10020,000 Renown|r", earnBtn = "Hall of Renown" }
  TCF.COMPANIONS[#TCF.COMPANIONS + 1] = c
  TCF.COMPANION_BY_KEY[c.key] = c
end

TCF.HALL_MILESTONES = {
  { goal = 1000,  title = "Tradesman", ach = "c_renown1",  achName = "Tradesman",          coins = 20, chest = "pouch",  icon = "INV_Misc_Note_02" },
  { goal = 2500,  title = "Master Trader", ach = "c_renown2", achName = "Master Trader",   coins = 30, chest = "strong", icon = "INV_Misc_Coin_03" },
  { goal = 5000,  title = "Merchant Baron", ach = "c_renown3", achName = "Merchant Baron",  coins = 40, chest = "strong", icon = "INV_Crown_01" },
  { goal = 10000, skin = "skin_tycoon", ach = "c_renown4", achName = "Gilded Fortune",     coins = 50, chest = "heroic", icon = "INV_Misc_Coin_02" },
  { goal = 20000, companion = "skyledger", ach = "c_renown5", achName = "Keeper of the Ledger", coins = 60, chest = "heroic", icon = "INV_Crown_02" },
}
-- what a milestone gives, in a few words
function TCF.HallMilestoneReward(m)
  if m.title then return "the title " .. m.title end
  if m.skin then local it = TCF.ITEMS[m.skin]; return "the " .. (it and it.name or m.skin) .. " skin" end
  if m.companion then local c = TCF.COMPANION_BY_KEY[m.companion]; return (c and c.name or m.companion) .. ", a companion" end
  return ""
end

-- each milestone is also a class achievement (TapCoins and a chest for that class's cat)
if TCF.CLASS_ACHIEVEMENTS then
  for _, m in ipairs(TCF.HALL_MILESTONES) do
    if not TCF.CLASS_ACH_BY_ID[m.ach] then
      local a = { id = m.ach, name = m.achName, stat = "renownEver", goal = m.goal, coins = m.coins, chest = m.chest, icon = m.icon }
      TCF.CLASS_ACHIEVEMENTS[#TCF.CLASS_ACHIEVEMENTS + 1] = a
      TCF.CLASS_ACH_BY_ID[a.id] = a
    end
  end
  local baseStat = TCF.ClassStatRaw
  function TCF:ClassStatRaw(stat, class, cache)
    if stat == "renownEver" then
      local cd = self.db.classData[class or self.db.class]
      local s = type(cd) == "table" and type(cd.trade) == "table" and cd.trade
      return s and max(tonumber(s.renownEver) or 0, tonumber(s.renown) or 0) or 0
    end
    return baseStat(self, stat, class, cache)
  end
  local baseDesc = TCF.ClassAchDesc
  function TCF:ClassAchDesc(a, class)
    if a.stat == "renownEver" then
      local m
      for _, x in ipairs(TCF.HALL_MILESTONES) do if x.ach == a.id then m = x end end
      return string.format("Reach %s Renown with this cat. Reward in the Hall of Renown: %s.", TCF.Commas(a.goal), m and TCF.HallMilestoneReward(m) or "")
    end
    return baseDesc(self, a, class)
  end
end

-- a cat's highest Renown ever
local function renownEver(s) return max(tonumber(s.renownEver) or 0, tonumber(s.renown) or 0) end
function TCF:HallRenownEver(class)
  local cd = self.db and self.db.classData and self.db.classData[class or self.db.class]
  local s = type(cd) == "table" and type(cd.trade) == "table" and cd.trade
  return s and renownEver(s) or 0
end

-- gives class's cat every milestone its Renown has reached and it doesn't have yet. quiet (login):
-- nothing in chat here, the caller prints one summary line. Returns how many were given.
function TCF:HallCheckMilestones(class, quiet)
  local db = self.db
  class = class or db.class
  local cd = db and db.classData and db.classData[class]
  local s = type(cd) == "table" and type(cd.trade) == "table" and cd.trade
  if not s then return 0 end
  local ever = renownEver(s)
  if ever < TCF.HALL_MILESTONES[1].goal then return 0 end
  local h = hall(self, s)
  local n = 0
  local cl = TCF.CLASS_BY_KEY[class]
  for _, m in ipairs(TCF.HALL_MILESTONES) do
    if ever >= m.goal and not h.miles[m.goal] then
      h.miles[m.goal] = time()
      n = n + 1
      if m.title then self:EarnTitle(m.title, quiet) end
      if m.skin then
        local it = TCF.ITEMS[m.skin]
        local mine = self:Owned(class)
        if it and not mine[it.id] then
          if class == db.class and not quiet then
            self:WithOwner(class, self.GrantSkin, it.id, string.format("Hall of Renown (%s Renown)", TCF.Commas(m.goal)), true)
          else
            mine[it.id] = 1
            if self.NoteItemSource then self:NoteItemSource(it.id, string.format("Hall of Renown (%s Renown)", TCF.Commas(m.goal)), nil, nil, class) end
          end
        end
      end
      if m.companion and self.CompanionState then
        local cs = self:CompanionState()
        local c = TCF.COMPANION_BY_KEY[m.companion]
        if c and not cs.owned[c.key] then
          cs.owned[c.key] = time()
          local cur = self:CD()
          if cur and not (cur.companion and cs.owned[cur.companion]) then cur.companion = c.key end
          if not quiet then
            self:Print(string.format("Your %s cat reached %s Renown: |cffffd100%s|r joins you as a companion. Every one of your cats can choose it.",
              cl and cl.name or "", TCF.Commas(m.goal), c.name), true)
          end
          if self.CompanionNotify then self:CompanionNotify() end
        end
      end
      if not quiet then
        self:Print(string.format("Hall of Renown: your %s cat reached |cffffd100%s Renown|r and earned %s.", cl and cl.name or "", TCF.Commas(m.goal), TCF.HallMilestoneReward(m)), true)
        self:PlaySound("ach")
      end
    end
  end
  if n > 0 then self:MarkDirty() end
  return n
end
function TCF:HallCheckAll(quiet)
  if not (self.db and self.db.classData) then return 0 end
  local n = 0
  for _, cl in ipairs(TCF.CLASSES) do n = n + self:HallCheckMilestones(cl.key, quiet) end
  return n
end

-- selling the business is where Renown grows: check right after
local basePrestige = TCF.PrestigeTrade
function TCF:PrestigeTrade(...)
  local ok = basePrestige(self, ...)
  if ok then self:HallCheckMilestones(self.db.class) end
  return ok
end
-- and with every achievement check (cheap: a few numbers per cat), so nothing is ever missed
local baseCheck = TCF.CheckAchievements
function TCF:CheckAchievements(...)
  if baseCheck then baseCheck(self, ...) end
  if TCF.hallReady then self:HallCheckAll(false) end   -- (after the quiet check at login)
end

-- the best Renown of any of your cats (the realm leaderboard shares it)
function TCF:HallBestRenown()
  local best = 0
  for _, cl in ipairs(TCF.CLASSES) do best = max(best, self:HallRenownEver(cl.key)) end
  return best
end

-- existing saves: cats that already passed a milestone get it at login, with one line
local ev = CreateFrame("Frame")
ev:RegisterEvent("PLAYER_LOGIN")
ev:SetScript("OnEvent", function()
  local self = TCF
  if not self.db then return end
  TCF.hallReady = true
  local n = self:HallCheckAll(true)
  if n > 0 then
    self:Print(string.format("Hall of Renown: your cats reached %d Renown milestone%s already. See them in Professions, Renown, Hall of Renown.", n, n == 1 and "" or "s"), true)
  end
end)

-- how to get a Hall cosmetic (Compendium.lua TCF:HowToGet)
function TCF:HallHowToGet(it)
  if it.crest then
    return { string.format("Hall of Renown: rank %d of the Tycoon's Crest, %s Renown points (Professions, Renown)", it.crest, TCF.Commas(TCF.HALL_CREST_COSTS[it.crest])),
      "Each cat buys its own crest ranks with its own Renown points" }
  end
  if it.id == "tap_goldenpaws" then
    return { string.format("Hall of Renown: %s Renown points (Professions, Renown)", TCF.Commas(TCF.HALL_PAWS_COST)) }
  end
  return { "Hall of Renown (Professions, Renown)" }
end
function TCF.HallSkinLine(g)
  return string.format("Hall of Renown: reach %s Renown with a cat (its highest Renown counts)", TCF.Commas(g.renown or 0))
end

---------------------------------------------------------------- test boosts (TestTools.lua, test mode only)
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  R("Hall of Renown", "hallrp", "+10k Renown points", function(self)
    local d = D(self); d.rp = (d.rp or 0) + 10000
  end, { all = true })
  -- every Renown shop perk at its top rank, so the Legacy perks open
  R("Hall of Renown", "hallperks", "Renown shop maxed", function(self)
    local d = D(self)
    for _, p in ipairs(TCF.RENOWN_PERKS or {}) do d.perks[p.key] = #p.costs end
  end, { all = true })
  -- this cat's highest Renown ever reaches the last milestone: titles, the skin and the companion
  R("Hall of Renown", "hallmiles", "Every milestone", function(self)
    local s = S(self)
    local top = TCF.HALL_MILESTONES[#TCF.HALL_MILESTONES].goal
    s.renownEver = max(tonumber(s.renownEver) or 0, top)
    return self:HallCheckMilestones(self.db.class) > 0
  end, { all = true })
  R("Hall of Renown", "hallregalia", "Every Regalia", function(self)
    local h = hall(self)
    for r = h.crest + 1, #TCF.HALL_CREST_COSTS do
      h.crest = r
      give(self, TCF.ITEMS[TCF.HallCrestId(r)])
    end
    if not self:HallOwnsPaws() then h.paws = true; give(self, TCF.ITEMS.tap_goldenpaws) end
    h.tool = true
    self:HallToolRefresh()
  end, { all = true })
  R("Hall of Renown", "halllegacy", "Legacy perks +5", function(self)
    local h = hall(self)
    for _, p in ipairs(TCF.HALL_LEGACY) do
      local r = self:HallLegacyRank(p.key) + 5
      if p.key == "swift" then r = min(r, TCF.HALL_SWIFT_MAX) end
      h.legacy[p.key] = r
    end
  end)
end
