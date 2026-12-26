-- TapCatForever: Guild Marks and the Guild Quartermasters (1.7.17).
-- Every point of guild reputation a work order gives (TCF:AddGuildRep, ProfDepth.lua) also gives one
-- Guild Mark of that guild, and marks keep coming after Grand Master, where reputation stops opening
-- anything. Each crafting guild (Thorium Brotherhood, The Silken Thread, The Hide and Hunt Lodge) has a
-- quartermaster who takes them, with goods that open by guild rank:
--   any rank      Guild Supply Crate: the gathering family's materials, a chance at a rare find or a daily material
--   Apprentice    the guild's tabard (chest cosmetic, every cat on the account) and one Heroic Cache a
--                 week (one a week for the whole account, whichever cat buys it)
--   Journeyman    one more work order on the board (this cat)
--   Expert        the guild's banner behind your cat (back effect, every cat)
--   Artisan       a pet effect and a tap effect in the guild's style (every cat)
--   Grand Master  the guild's companion cat (account-wide, like every companion)
-- Marks belong to each class's cat and its guild: classData[class].trade.depth.marks[craft], with
-- marksEver[craft] for the total ever earned. A save from before starts with a quarter of its
-- reputation as marks. What a cat bought is in depth.qm[key]; the account's weekly limits are in
-- db.guildQM.
--
-- API for other features:
--   TCF:GuildMarks(craft)                    marks this cat has for the guild (craft: blacksmithing,
--                                            leatherworking or tailoring; default: this cat's craft)
--   TCF:AddGuildMarks(craft, n)              give marks
--   TCF:SpendGuildMarks(craft, n)            take marks; false (and why) when there aren't enough
--   TCF.RegisterQuartermasterGood(def)       add goods to the quartermasters (see below)
--   TCF:QuartermasterBought(key, class)      how many of a good a cat has bought (0: none)
local ADDON, TCF = ...
local floor, max, min, random = math.floor, math.max, math.min, math.random

TCF.GUILD_MARK_SEED_SHARE = 0.25   -- a save from before starts with this share of its reputation

-- the guild's short key (art and item ids) and colours
TCF.GUILD_STYLE = {
  blacksmithing  = { key = "bs", short = "Thorium", colour = "ffff7a4a", c1 = { 0.78, 0.20, 0.12 }, c2 = { 0.17, 0.14, 0.15 } },
  tailoring      = { key = "tl", short = "Silken",  colour = "ffc9a8ff", c1 = { 0.48, 0.29, 0.77 }, c2 = { 0.85, 0.87, 0.90 } },
  leatherworking = { key = "lw", short = "Lodge",   colour = "ff9ad67a", c1 = { 0.25, 0.48, 0.23 }, c2 = { 0.48, 0.32, 0.19 } },
}

local function depth(self) return TCF.DepthState(self) end
local function craftOf(self, craft) return craft or self:CraftProf() end

---------------------------------------------------------------- marks
-- the marks of a guild (seeded once from older saves' reputation)
function TCF:GuildMarks(craft)
  craft = craftOf(self, craft)
  if not TCF.GUILDS[craft] or not self.db then return 0 end
  local d = depth(self)
  if type(d.marks) ~= "table" then d.marks = {} end
  if type(d.marksEver) ~= "table" then d.marksEver = {} end
  if d.marks[craft] == nil then
    local seed = floor((d.rep[craft] or 0) * TCF.GUILD_MARK_SEED_SHARE)
    d.marks[craft] = seed
    d.marksEver[craft] = max(d.marksEver[craft] or 0, seed)
  end
  return d.marks[craft]
end
function TCF:GuildMarksEver(craft)
  craft = craftOf(self, craft)
  self:GuildMarks(craft)
  return depth(self).marksEver[craft] or 0
end
function TCF:AddGuildMarks(craft, n)
  craft = craftOf(self, craft)
  n = floor(tonumber(n) or 0)
  if n <= 0 or not TCF.GUILDS[craft] then return 0 end
  self:GuildMarks(craft)
  local d = depth(self)
  d.marks[craft] = d.marks[craft] + n
  d.marksEver[craft] = (d.marksEver[craft] or 0) + n
  return n
end
function TCF:SpendGuildMarks(craft, n)
  craft = craftOf(self, craft)
  n = floor(tonumber(n) or 0)
  if not TCF.GUILDS[craft] then return false, "There is no guild for that." end
  if n < 0 then return false end
  local have = self:GuildMarks(craft)
  if have < n then return false, string.format("You need %s Guild Marks (you have %s).", TCF.Commas(n), TCF.Commas(have)) end
  depth(self).marks[craft] = have - n
  if self.MarkDirty then self:MarkDirty() end
  return true
end

-- every point of reputation is also a mark, past Grand Master too
do
  local addRep = TCF.AddGuildRep
  function TCF:AddGuildRep(craft, n)
    craft = craftOf(self, craft)
    self:GuildMarks(craft)   -- seed first, so the new reputation isn't counted twice
    addRep(self, craft, n)
    self:AddGuildMarks(craft, n)
  end
end

---------------------------------------------------------------- goods
TCF.QM_GOODS, TCF.QM_GOOD_BY_KEY = {}, {}
local KIND_ORDER = { supply = 1, chest = 2, perk = 3, recipe = 4, cosmetic = 5, companion = 6 }

-- a good's rank and price can change as it's bought (the Enchanting formulas teach one rank at a
-- time), so the shop sorts its list each time it's asked as well
local function sortGoods(list)
  table.sort(list or TCF.QM_GOODS, function(a, b)
    if a.rank ~= b.rank then return a.rank < b.rank end
    local ka, kb = KIND_ORDER[a.kind] or 4, KIND_ORDER[b.kind] or 4
    if ka ~= kb then return ka < kb end
    if a.marks ~= b.marks then return a.marks < b.marks end
    return a.key < b.key
  end)
end

-- Adds (or replaces) a quartermaster good. def:
--   key      unique string id (required)
--   name     what it's called (required); icon: a WoW icon name
--   marks    price in Guild Marks (required, at least 1); coins: TapCoins paid as well (default 0)
--   rank     the guild rank it opens at, 1 (Initiate) to 7 (Grand Master); default 1
--   craft    only this guild's quartermaster sells it (nil: every guild's)
--   kind     "supply", "chest", "perk", "recipe", "cosmetic" or "companion" (sorting and wording)
--   limit    "cat" (once per cat, the default), "account" (once for the whole account), "weekly" (once a
--            week for the whole account) or "repeat"
--   desc     one or two plain sentences for the tooltip: what it does and how it works
--   item     a cosmetic's item id (its tooltip shows the item; owned on any cat counts as bought)
--   owned    function(self, craft, def) -> true when it's already had (optional)
--   canBuy   function(self, craft, def) -> nil, or a reason it can't be bought now (optional)
--   onBuy    function(self, craft, def) gives it, after the price is paid (required; must not fail)
-- A recipe-like good (Enchanting formulas, Boss Prep wards) can leave owned out and check
-- TCF:QuartermasterBought(key) > 0 to know whether this cat has learned it.
function TCF.RegisterQuartermasterGood(def)
  assert(type(def) == "table" and type(def.key) == "string", "a quartermaster good needs a key")
  assert(type(def.name) == "string", "a quartermaster good needs a name")
  assert(type(def.onBuy) == "function", "a quartermaster good needs onBuy")
  def.marks = max(1, floor(tonumber(def.marks) or 0))
  def.coins = max(0, floor(tonumber(def.coins) or 0))
  def.rank = min(#TCF.GUILD_RANKS, max(1, floor(tonumber(def.rank) or 1)))
  def.limit = def.limit or "cat"
  def.kind = def.kind or "recipe"
  def.icon = def.icon or "INV_Misc_QuestionMark"
  local old = TCF.QM_GOOD_BY_KEY[def.key]
  if old then
    for i, g in ipairs(TCF.QM_GOODS) do if g == old then table.remove(TCF.QM_GOODS, i); break end end
  end
  TCF.QM_GOODS[#TCF.QM_GOODS + 1] = def
  TCF.QM_GOOD_BY_KEY[def.key] = def
  sortGoods()
  return def
end

-- the goods a guild's quartermaster has, in shop order
function TCF:QuartermasterGoods(craft)
  craft = craftOf(self, craft)
  local out = {}
  for _, g in ipairs(TCF.QM_GOODS) do
    if g.craft == nil or g.craft == craft then out[#out + 1] = g end
  end
  sortGoods(out)
  return out
end

-- weeks start on Tuesday, like WoW's weekly reset (US) and the weekly quests. (1.8.0) By the server's
-- clock where the game has one, so moving the computer's clock doesn't start another week.
local function weekKey(t)
  t = t or (GetServerTime and GetServerTime()) or time()
  local wday = tonumber(date("%w", t))
  return date("%Y%m%d", t - ((wday - 2) % 7) * 86400)
end
TCF.QuartermasterWeek = weekKey

local function account(self)
  local db = self.db
  if type(db.guildQM) ~= "table" then db.guildQM = {} end
  local a = db.guildQM
  a.weekly = type(a.weekly) == "table" and a.weekly or {}
  a.bought = type(a.bought) == "table" and a.bought or {}
  return a
end
local function catBought(self, class)
  local s = self:ProfState(class)
  if type(s.depth) ~= "table" then
    if class and class ~= self.db.class then return {} end
    depth(self)
  end
  local d = s.depth
  if type(d.qm) ~= "table" then d.qm = {} end
  return d.qm
end
function TCF:QuartermasterBought(key, class)
  if not self.db then return 0 end
  return catBought(self, class)[key] or 0
end
-- bought this week already (weekly goods, whole account). (1.8.0) Only a later week puts it on sale again,
-- so a clock moved back and forth can't buy a second one; a week more than one ahead can only come from an
-- older save written with a moved clock, and counts as none.
function TCF:QuartermasterThisWeek(key)
  local w = account(self).weekly[key]
  if type(w) ~= "string" then return false end
  local t = (GetServerTime and GetServerTime()) or time()
  return w >= weekKey(t) and w <= weekKey(t + 7 * 86400)
end

-- already had: nil, or a short word for why ("Owned", "Bought this week")
function TCF:QuartermasterHave(key, craft)
  local g = TCF.QM_GOOD_BY_KEY[key]
  if not g then return nil end
  craft = craftOf(self, craft)
  if g.owned and g.owned(self, craft, g) then return "Owned" end
  if g.limit == "cat" and self:QuartermasterBought(key) > 0 then return "Owned" end
  if g.limit == "account" and not g.owned and account(self).bought[key] then return "Owned" end
  if g.limit == "weekly" and self:QuartermasterThisWeek(key) then return "Bought this week" end
  return nil
end

-- why a good can't be bought now (nil: it can)
function TCF:QuartermasterProblem(key, craft)
  local g = TCF.QM_GOOD_BY_KEY[key]
  if not g then return "The quartermaster doesn't sell that." end
  craft = craftOf(self, craft)
  local guild = TCF.GUILDS[craft]
  if not guild then return "Only a crafting guild has a quartermaster." end
  if g.craft and g.craft ~= craft then
    return string.format("Only %s sells this.", TCF.GUILDS[g.craft] and TCF.GUILDS[g.craft].name or "another guild")
  end
  local have = self:QuartermasterHave(key, craft)
  if have == "Owned" then return "You already have " .. g.name .. "." end
  if have then return string.format("You bought %s this week. The next one is on sale after the weekly reset on Tuesday.", g.name) end
  local rank = self:GuildRank(craft)
  if rank < g.rank then
    return string.format("%s sells this to %s rank and up.", guild.name, TCF.GUILD_RANKS[g.rank].name)
  end
  if g.canBuy then
    local why = g.canBuy(self, craft, g)
    if why then return why end
  end
  local marks = self:GuildMarks(craft)
  if marks < g.marks then return string.format("You need %s Guild Marks (you have %s).", TCF.Commas(g.marks), TCF.Commas(marks)) end
  if g.coins > 0 and (self.db.coins or 0) < g.coins then return string.format("You need %s TapCoins as well.", TCF.Commas(g.coins)) end
  return nil
end

function TCF:BuyQuartermasterGood(key, craft)
  craft = craftOf(self, craft)
  local why = self:QuartermasterProblem(key, craft)
  if why then return false, why end
  local g = TCF.QM_GOOD_BY_KEY[key]
  if g.coins > 0 and not self:SpendCoins(g.coins) then return false, "Not enough TapCoins." end
  self:SpendGuildMarks(craft, g.marks)
  local qm = catBought(self)
  qm[key] = (qm[key] or 0) + 1
  local a = account(self)
  if g.limit == "account" then a.bought[key] = time() end
  if g.limit == "weekly" then a.weekly[key] = weekKey() end
  local d = depth(self)
  d.marksSpent = d.marksSpent or {}
  d.marksSpent[craft] = (d.marksSpent[craft] or 0) + g.marks
  g.onBuy(self, craft, g)
  if self.PlaySound then self:PlaySound("buy") end
  if self.MarkDirty then self:MarkDirty() end
  if self.RefreshAll then self:RefreshAll() end
  return true
end

-- the price as text: "3,000 Guild Marks and 2,500 TapCoins"
function TCF.QuartermasterPrice(g)
  local s = TCF.Commas(g.marks) .. " Guild Marks"
  if (g.coins or 0) > 0 then s = s .. " and " .. TCF.Commas(g.coins) .. " TapCoins" end
  return s
end

---------------------------------------------------------------- the guilds' cosmetics
local function c(r, g, b) return { r, g, b } end
-- an item made after Data.lua built the item table (the same fields as its add())
local function addItem(it)
  if TCF.ITEMS[it.id] then return TCF.ITEMS[it.id] end
  it.price = TCF.RARITY[it.rarity].price
  TCF.ITEMS[it.id] = it
  TCF.ITEM_LIST[#TCF.ITEM_LIST + 1] = it
  return it
end

-- per guild: tabard colours, banner, pet effect and tap effect (art from tools/make_guild_art.py)
local GUILD_GEAR = {
  blacksmithing = {
    tabard = { "Thorium Brotherhood Tabard", c(0.80, 0.20, 0.12), c(0.17, 0.14, 0.15) },
    banner = "Thorium Brotherhood Banner",
    pet = { "gm_anvil", "Anvil Sparks", "Trade_BlackSmithing", "Little anvils throwing sparks float up when you pet your cat." },
    tap = { "gm_hammer", "Hammer Clink", "INV_Hammer_20", "A smith's hammer clinks out of the paw on every tap." },
    companion = { "forgecoat", "Forgecoat Prowler" },
  },
  tailoring = {
    tabard = { "Silken Thread Tabard", c(0.48, 0.29, 0.77), c(0.85, 0.87, 0.90) },
    banner = "Silken Thread Banner",
    pet = { "gm_spool", "Tumbling Spools", "Trade_Tailoring", "Spools of violet thread tumble up when you pet your cat." },
    tap = { "gm_needle", "Quick Stitches", "INV_Fabric_Silk_02", "A silver needle and its thread fly from the paw on every tap." },
    companion = { "moonweave", "Moonweave Prowler" },
  },
  leatherworking = {
    tabard = { "Hide and Hunt Tabard", c(0.25, 0.48, 0.23), c(0.48, 0.32, 0.19) },
    banner = "Hide and Hunt Banner",
    pet = { "gm_tracks", "Lodge Tracks", "Trade_LeatherWorking", "Little muddy paw prints and leaves float up when you pet your cat." },
    tap = { "gm_arrowhead", "Flint Arrowheads", "INV_Misc_MonsterClaw_04", "Flint arrowheads fly from the paw on every tap." },
    companion = { "lodgestalker", "Lodge Stalker" },
  },
}
TCF.GUILD_GEAR = GUILD_GEAR

-- account-wide: a guild cosmetic bought by one cat goes to every cat on the account
local function giveEveryCat(self, id, reason)
  local it = TCF.ITEMS[id]
  if not it then return end
  local mine = self:OwnerClass()
  if not self:Owned(mine)[id] then self:GrantItem(it, reason) end
  for _, cl in ipairs(TCF.CLASSES) do
    local cd = self.db.classData[cl.key]
    if type(cd) == "table" and cl.key ~= mine then
      if type(cd.owned) ~= "table" then cd.owned = {} end
      if not cd.owned[id] then
        cd.owned[id] = 1
        if self.NoteItemSource then self:NoteItemSource(id, reason, nil, false, cl.key) end
      end
    end
  end
end
-- every guild cosmetic any cat has, on every cat (new cats get them too: at login and when the
-- quartermaster opens)
function TCF:GuildCosmeticSync()
  if not (self.db and self.db.classData) then return 0 end
  local n = 0
  for _, it in ipairs(TCF.ITEM_LIST) do
    if it.source == "guild" and self:AnyCatOwns(it.id) then
      for _, cl in ipairs(TCF.CLASSES) do
        local cd = self.db.classData[cl.key]
        if type(cd) == "table" then
          if type(cd.owned) ~= "table" then cd.owned = {} end
          if not cd.owned[it.id] then cd.owned[it.id] = 1; n = n + 1 end
        end
      end
    end
  end
  return n
end

local RANK_TABARD, RANK_HEROIC, RANK_SLOT, RANK_BANNER, RANK_FX, RANK_COMPANION = 2, 2, 3, 4, 5, 7
-- (1.9.3) the Guild Supply Crate is 2,500 Guild Marks (was 2,000; notes/1.9.3/crate_prices.md)
TCF.QM_PRICES = {
  crate = 2500, heroic = 600, slot = 5000, tabard = 3000, tabardCoins = 2500,
  banner = 8000, fx = 12000, companion = 40000, companionCoins = 150000,
}
local PR = TCF.QM_PRICES
TCF.GUILD_ORDER = { "blacksmithing", "tailoring", "leatherworking" }
TCF.GUILD_COMPANIONS = {}
for _, craft in ipairs(TCF.GUILD_ORDER) do TCF.GUILD_COMPANIONS[craft] = GUILD_GEAR[craft].companion[1] end

for _, craft in ipairs(TCF.GUILD_ORDER) do
  local gg = GUILD_GEAR[craft]
  local st = TCF.GUILD_STYLE[craft]
  local guild = TCF.GUILDS[craft]
  local tabard = addItem({ id = "gm_tabard_" .. st.key, slot = "chest", art = "chest_tabard", name = gg.tabard[1], rarity = 4,
    c1 = gg.tabard[2], c2 = gg.tabard[3], icon = "INV_Shirt_GuildTabard_01", source = "guild", guild = craft })
  local banner = addItem({ id = "gm_banner_" .. st.key, slot = "effect", art = "fx_gm_banner_" .. st.key, name = gg.banner, rarity = 4,
    c1 = c(1, 1, 1), icon = "INV_Banner_01", source = "guild", guild = craft, fxLayer = "back", fxAnim = "none" })
  local pet = addItem({ id = "gm_pet_" .. st.key, slot = "pet", art = gg.pet[1], name = gg.pet[2], rarity = 4,
    c1 = c(1, 1, 1), icon = gg.pet[3], source = "guild", guild = craft })
  local tap = addItem({ id = "gm_tap_" .. st.key, slot = "tap", art = gg.tap[1], name = gg.tap[2], rarity = 4,
    c1 = c(1, 1, 1), icon = gg.tap[3], source = "guild", guild = craft })
  local function cosmetic(it, rank, marks, coins, desc)
    it.qmKey = it.id
    TCF.RegisterQuartermasterGood({
      key = it.id, name = it.name, icon = it.icon, craft = craft, kind = "cosmetic", limit = "account", item = it.id,
      rank = rank, marks = marks, coins = coins, desc = desc,
      owned = function(self) return self:AnyCatOwns(it.id) ~= nil end,
      onBuy = function(self) giveEveryCat(self, it.id, guild.name .. " Quartermaster") end,
    })
  end
  cosmetic(tabard, RANK_TABARD, PR.tabard, PR.tabardCoins,
    string.format("A chest cosmetic in the colours of %s. Bought once, every cat on your account can wear it.", guild.name))
  cosmetic(banner, RANK_BANNER, PR.banner, 0,
    string.format("Two crossed banners of %s stand behind your cat. An effect: bought once, every cat on your account can show it.", guild.name))
  cosmetic(pet, RANK_FX, PR.fx, 0, gg.pet[4] .. " A pet effect: bought once, every cat on your account can pick it.")
  cosmetic(tap, RANK_FX, PR.fx, 0, gg.tap[4] .. " A tap effect: bought once, every cat on your account can pick it.")
  -- the guild's companion cat (Companions.lua lists it with guild = craft and price 0)
  local ckey = gg.companion[1]
  TCF.RegisterQuartermasterGood({
    key = "gm_comp_" .. st.key, name = gg.companion[2], icon = "Ability_Druid_CatForm", craft = craft, kind = "companion",
    limit = "account", rank = RANK_COMPANION, marks = PR.companion, coins = PR.companionCoins, companion = ckey,
    desc = string.format("A companion cat you can only get from %s. Your whole account owns it, and every cat can choose it.", guild.name),
    owned = function(self) return self.CompanionOwned and self:CompanionOwned(ckey) end,
    canBuy = function(self)
      if not (TCF.COMPANION_BY_KEY and TCF.COMPANION_BY_KEY[ckey]) then return "This companion isn't ready yet." end
      if self.CompanionMissing and self:CompanionMissing(ckey) then return "This cat's model isn't in your game version." end
    end,
    onBuy = function(self) self:GuildCompanionGive(ckey) end,
  })
end

-- gives a guild companion to the account (Companions.lua has it with guild = its craft)
function TCF:GuildCompanionGive(key)
  local comp = TCF.COMPANION_BY_KEY and TCF.COMPANION_BY_KEY[key]
  if not comp then return false end
  local s = self:CompanionState()
  if s.owned[key] then return false end
  s.owned[key] = time and time() or true
  local cd = self:CD()
  if cd and not (cd.companion and s.owned[cd.companion]) then cd.companion = key end
  self:Print(string.format("New companion: |cffffd100%s|r joins you from your guild. Every one of your cats can choose it.", comp.name), true)
  if self.CompanionNotify then self:CompanionNotify() end
  return true
end

---------------------------------------------------------------- supplies, the Heroic Cache, an order slot
-- what a Guild Supply Crate holds for this cat: about half an hour of the best spot it owns and of
-- one lower spot, a 30% chance at a rare find of its family (from spots it owns) and 15% at its
-- specialization's daily material. Returns { { key, n }, ... }.
TCF.QM_CRATE = { minutes = 30, rare = 0.30, daily = 0.15, least = 20 }
function TCF:GuildCrateRoll(craft)
  craft = craftOf(self, craft)
  local f = TCF.CRAFT_FAMILY[craft]
  local fam = f and TCF.FAMILIES[f]
  if not fam then return {} end
  local s = self:ProfState()
  local best = 0
  for i = 1, #((s.ops or {})[f] or {}) do if (s.ops[f][i].n or 0) > 0 then best = i end end
  local out = {}
  local function amount(i)
    if best == 0 then return TCF.QM_CRATE.least end
    local per = self:OpMatsPerCycle(f, i) * TCF.QM_CRATE.minutes * 60 / max(1, self:OpCycleTime(f, i))
    return max(TCF.QM_CRATE.least, floor(per / 10 + 0.5) * 10)
  end
  local top = max(1, best)
  out[#out + 1] = { fam.ops[top][2], amount(top) }
  if top > 1 then
    local low = random(1, top - 1)
    out[#out + 1] = { fam.ops[low][2], amount(low) }
  end
  if random() < TCF.QM_CRATE.rare then
    local pool, sum = {}, 0
    for _, r in ipairs(TCF.RARE_FINDS[f] or {}) do
      if (r.spot or 1) <= max(2, best) then pool[#pool + 1] = r; sum = sum + (r.w or 1) end
    end
    local roll = random() * sum
    for _, r in ipairs(pool) do
      roll = roll - (r.w or 1)
      if roll <= 0 then out[#out + 1] = { r.key, 1 }; break end
    end
  end
  local sp = self:Spec(craft)
  if sp and random() < TCF.QM_CRATE.daily then out[#out + 1] = { sp.daily, 1 } end
  return out
end

function TCF:OpenGuildCrate(craft)
  local s = self:ProfState()
  local parts = {}
  for _, e in ipairs(self:GuildCrateRoll(craft)) do
    s.mats[e[1]] = (s.mats[e[1]] or 0) + e[2]
    local m = TCF.MAT_BY_KEY[e[1]]
    parts[#parts + 1] = string.format("%s %s", TCF.Commas(e[2]), m and m.name or e[1])
  end
  self:Print("Guild Supply Crate: " .. table.concat(parts, ", ") .. ".", true)
  if self.MatBagTrim then self:MatBagTrim() end
  return parts
end

TCF.RegisterQuartermasterGood({
  key = "gm_crate", name = "Guild Supply Crate", icon = "INV_Box_02", kind = "supply", limit = "repeat",
  rank = 1, marks = PR.crate,
  desc = "A crate of the materials you gather (ore, leather or cloth): about half an hour of your best spot and of one lower spot, with a 30% chance at a rare find and a 15% chance at your daily material. Buy as many as you like.",
  onBuy = function(self, craft) self:OpenGuildCrate(craft) end,
})
TCF.RegisterQuartermasterGood({
  key = "gm_heroic", name = "Heroic Cache", icon = "INV_Box_01", kind = "chest", limit = "weekly",
  rank = RANK_HEROIC, marks = PR.heroic,
  desc = "One Heroic Cache for your Treasure Bag, the same chest the Shop sells. One a week for your whole account, whichever cat buys it. The week starts on Tuesday.",
  onBuy = function(self, craft)
    if self.AwardChest then self:AwardChest("heroic", TCF.GUILDS[craft].name .. " Quartermaster", true) end
  end,
})
TCF.RegisterQuartermasterGood({
  key = "gm_orderslot", name = "Standing Order", icon = "INV_Scroll_03", kind = "perk", limit = "cat",
  rank = RANK_SLOT, marks = PR.slot,
  desc = "One more work order on your guild's board, for good. Only this cat's board: each cat buys its own.",
  onBuy = function(self)
    self:Print("Standing Order: your guild's board now holds one more work order.", true)
  end,
})

-- one more order slot for a cat that bought the Standing Order
do
  local slots = TCF.OrderSlots
  function TCF:OrderSlots()
    return slots(self) + ((self:QuartermasterBought("gm_orderslot") > 0) and 1 or 0)
  end
end

---------------------------------------------------------------- where it comes from (Compendium, tooltips)
function TCF:GuildSourceLines(it)
  local out = {}
  local g = it and TCF.QM_GOOD_BY_KEY[it.qmKey or it.id]
  local guild = it and TCF.GUILDS[it.guild]
  if not (g and guild) then return out end
  out[#out + 1] = string.format("Guild Quartermaster: %s sells it at %s rank for %s", guild.name, TCF.GUILD_RANKS[g.rank].name, TCF.QuartermasterPrice(g))
  out[#out + 1] = "Fill work orders for your guild to earn Guild Marks. Bought once, every cat on your account has it"
  return out
end

---------------------------------------------------------------- test boosts (TestTools.lua, test mode only)
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  R("Guild Marks", "gmmarks", "+10k marks each", function(self)
    for _, craft in ipairs(TCF.GUILD_ORDER) do self:AddGuildMarks(craft, 10000) end
  end, { all = true })
  -- this cat is Grand Master in every guild, with the marks (and TapCoins) for every good each
  -- quartermaster sells that it doesn't have yet
  R("Guild Marks", "gmafford", "Goods affordable", function(self)
    local d = TCF.DepthState(self)
    local top = TCF.GUILD_RANKS[#TCF.GUILD_RANKS].rep
    local coins = 0
    for _, craft in ipairs(TCF.GUILD_ORDER) do
      if (d.rep[craft] or 0) < top then
        self:GuildMarks(craft)   -- (seeded first, so the new reputation isn't counted again)
        d.rep[craft] = top
      end
      local need = 0
      for _, g in ipairs(self:QuartermasterGoods(craft)) do
        if not self:QuartermasterHave(g.key, craft) then need = need + g.marks; coins = coins + g.coins end
      end
      local have = self:GuildMarks(craft)
      if have < need then self:AddGuildMarks(craft, need - have) end
    end
    if self.CheckGuildTitle then self:CheckGuildTitle(self:CraftProf()) end
    if (self.db.coins or 0) < coins then self.db.coins = coins end
  end, { all = true })
  -- (1.9.3) this cat's guild marks set to one Guild Supply Crate's price, or one mark short of it
  R("Guild Marks", "gmcrate", "Marks for 1 supply crate", function(self)
    local craft = self:CraftProf()
    if not TCF.GUILDS[craft] then return false end
    self:GuildMarks(craft)
    TCF.DepthState(self).marks[craft] = PR.crate
  end)
  R("Guild Marks", "gmcrateshort", "Marks 1 short of a supply crate", function(self)
    local craft = self:CraftProf()
    if not TCF.GUILDS[craft] then return false end
    self:GuildMarks(craft)
    TCF.DepthState(self).marks[craft] = PR.crate - 1
  end)
  R("Guild Marks", "gmweek", "Weekly goods back", function(self)
    local a = self.db.guildQM
    if type(a) ~= "table" then return false end
    a.weekly = {}
  end)
  -- the Heroic Cache and every other weekly good is for sale again after the weekly reset
  TCF.RegisterTestWeekReset("guildmarks", function(self)
    if type(self.db.guildQM) == "table" then self.db.guildQM.weekly = {} end
  end)
end

---------------------------------------------------------------- login
if CreateFrame then
  local ev = CreateFrame("Frame")
  ev:RegisterEvent("PLAYER_LOGIN")
  ev:SetScript("OnEvent", function() pcall(TCF.GuildCosmeticSync, TCF) end)
end
