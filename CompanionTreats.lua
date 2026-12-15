-- TapCatForever: Companion Treats and Fondness (1.7.17). Feed your companion cats the fish your cats
-- catch and the dishes they cook. Fondness is the account's, kept for each companion (every one of
-- your cats feeds the same friends), and it fills 10 hearts:
--   2 hearts  a name tag under it on Companion Stroll (you can rename it)
--   4 hearts  a trick on Companion Stroll (a roar, a hop, a playful pounce)
--   6 hearts  a soft happy glow under it on Companion Stroll
--   8 hearts  a present once a day: Prize Tickets for the Ticket Jar, a rare find from the spots opened, or herbs
--             (at most TCF.COMPANION_GIFTS_PER_DAY presents a day for the whole account)
--  10 hearts  Best Friends, with a gold heart on its card (two account achievements count them)
-- Each companion has a hidden favourite treat that gives double fondness; the Catnip Elixir (a new
-- Herbalism potion, from Wintersbite, Ghost Mushroom and Firebloom) doubles it too for an hour.
-- Companion Beds (TapCoins, one-time, for the account) give the companion somewhere to nap on Stroll.
-- Nothing here touches combat: fondness, tags, tricks, glow and beds are looks; the presents are capped.
-- Data: TCF.db.companions (Companions.lua's TCF:CompanionState()) gets fond, favFound, tags, tagsOff,
-- giftDay, giftN, giftGot, beds and bed. Everything is nil-safe for older saves.
-- The window panel and the walker's looks are in UI_CompanionTreats.lua.
local ADDON, TCF = ...
local floor, min, max, random = math.floor, math.min, math.max, math.random

-- fondness needed for each heart (rising), about 60,000 for all ten
TCF.FONDNESS_HEARTS = { 500, 1500, 3500, 6500, 11000, 17000, 25000, 35000, 47000, 60000 }
TCF.FONDNESS_MAX = TCF.FONDNESS_HEARTS[#TCF.FONDNESS_HEARTS]
TCF.COMPANION_GIFTS_PER_DAY = 3      -- presents a day for the whole account, however many friends you have
TCF.COMPANION_TAG_LEN = 24
TCF.FONDNESS_UNLOCKS = {
  [2] = "a name tag under it on Companion Stroll",
  [4] = "a trick on Companion Stroll",
  [6] = "a soft happy glow under it on Companion Stroll",
  [8] = "a present for you once a day",
  [10] = "Best Friends, with a gold heart on its card",
}
-- the hearts each unlock needs
TCF.FONDNESS_NEED = { tag = 2, trick = 4, glow = 6, gift = 8, best = 10 }

---------------------------------------------------------------- treats
-- fish by how far out they're caught (1 to 10), dishes by the skill they need (5 to 50), the Feast 200,
-- Mr. Pinchy himself 1,000. An Old Boot is not a treat. (1.9.1) The hand-only catches: Speckled Tastyfish
-- 12, Deviate Fish 15, Winter Squid 25, Old Ironjaw and Old Crafty 300.
local FISH_ORDER = { "smallfish", "longjaw", "bristle", "blackmouth", "trout", "rockscale", "nightfin", "sunscale", "eel", "whitescale" }
TCF.TREATS, TCF.TREAT_BY_KEY = {}, {}
local function addTreat(key, fond, kind)
  if not (TCF.MAT_BY_KEY and TCF.MAT_BY_KEY[key]) or TCF.TREAT_BY_KEY[key] then return end
  local t = { key = key, fond = fond, kind = kind }
  TCF.TREATS[#TCF.TREATS + 1] = t
  TCF.TREAT_BY_KEY[key] = t
end
for i, k in ipairs(FISH_ORDER) do addTreat(k, i, "fish") end
for _, r in ipairs(TCF.COOK_RECIPES or {}) do
  local f
  if r[1] == "d_feast" then f = 200
  else f = max(5, min(50, floor((5 + 45 * (r[5] - 1) / 274) / 5 + 0.5) * 5)) end
  addTreat(r[1], f, "dish")
end
addTreat("pinchy", 1000, "pinchy")
-- (1.9.1) the catches that only come by hand (Fishing.lua); the two old trophy fish are rare
addTreat("tastyfish", 12, "fish"); addTreat("deviate", 15, "fish"); addTreat("wintersquid", 25, "fish")
addTreat("ironjaw", 300, "fish"); addTreat("crafty", 300, "fish")
-- treats new in 1.9.1 are never a favourite, so every companion keeps the favourite it had
local NEW_191 = { tastyfish = true, deviate = true, wintersquid = true, ironjaw = true, crafty = true, d_deviate = true, d_squid = true }
-- rare treats (the Feast, Mr. Pinchy, anything Professions keeps for crafting): the Treats panel asks
-- before it feeds one, and feeds only one a click
for _, t in ipairs(TCF.TREATS) do
  if t.kind == "pinchy" or t.key == "d_feast" or (TCF.COSMETIC_MAT_KEEP and TCF.COSMETIC_MAT_KEEP[t.key]) then t.rare = true end
end

-- each companion's favourite (double fondness). A few are chosen by hand; the rest follow the key.
local FAV_BY_HAND = {
  siamese = "d_soup", orange = "smallfish", silver = "longjaw", blacktabby = "d_stew", bombay = "nightfin",
  calico = "d_omelet", snowcub = "whitescale", lion = "d_raptor", stvtiger = "trout", alleycat = "d_wolf",
  embercat = "d_chili", firecat = "d_chili", atalai = "d_cod", bigglesworth = "d_mightfish", winterspring = "d_salmon",
  spectral = "eel",
}
local FAV_POOL = {}
for _, t in ipairs(TCF.TREATS) do if t.kind ~= "pinchy" and t.key ~= "d_feast" and not NEW_191[t.key] then FAV_POOL[#FAV_POOL + 1] = t.key end end
function TCF.CompanionFavourite(key)
  if not key then return nil end
  local hand = FAV_BY_HAND[key]
  if hand and TCF.TREAT_BY_KEY[hand] then return hand end
  if #FAV_POOL == 0 then return nil end
  local h = 7
  for i = 1, #key do h = (h * 31 + key:byte(i)) % 2147483647 end
  return FAV_POOL[h % #FAV_POOL + 1]
end

---------------------------------------------------------------- the Catnip Elixir (Herbalism)
-- A potion like the others (one potion buff at a time): it gives Herbalism's three herbs that had no
-- recipe a use. Its buff kind "fondness" only doubles treats.
do
  local row = { "p_catnip", "Catnip Elixir", "INV_Potion_17", "fondness", 1.0, 60, 245, { wintersbite = 3, ghostshroom = 2, firebloom = 2 }, 3 }
  if TCF.BUFF_TEXT then TCF.BUFF_TEXT.fondness = "companion fondness from treats" end
  if TCF.POTIONS and TCF.POTION_BY_KEY and not TCF.POTION_BY_KEY[row[1]] then
    local at = #TCF.POTIONS + 1
    for i, p in ipairs(TCF.POTIONS) do if p[7] > row[7] then at = i; break end end
    table.insert(TCF.POTIONS, at, row)
    TCF.POTION_BY_KEY[row[1]] = { id = row[1], name = row[2], icon = row[3], kind = row[4], value = row[5], minutes = row[6],
      skill = row[7], mats = row[8], rarity = row[9], potion = true }
    local worth = 0
    for k, n in pairs(row[8]) do
      local m = TCF.MAT_BY_KEY and TCF.MAT_BY_KEY[k]
      worth = worth + (m and m.value or 0) * n
    end
    TCF.AddMat(row[1], row[2], row[3], floor(worth * 1.2), "herbalism")
    local list = TCF.RECIPES and TCF.RECIPES.herbalism
    if list then
      local pos = #list + 1
      for i, r in ipairs(list) do if r.potion and r.skill > row[7] then pos = i; break end end
      table.insert(list, pos, { potion = row[1], mats = row[8], skill = row[7], prof = "herbalism" })
      local brews = {}
      for _, r in ipairs(list) do if r.potion then brews[#brews + 1] = r end end
      TCF.SetTeachLevels(brews, function(r) return r.skill end, function(r, t) r.teach = t end)
    end
  end
end

---------------------------------------------------------------- Companion Beds (TapCoins)
TCF.COMPANION_BEDS = {
  { key = "wicker", name = "Wicker Basket",       price = 25000,  art = "comp_bed_wicker", desc = "A cosy woven basket with a gingham blanket." },
  { key = "silk",   name = "Silk Cushion",        price = 60000,  art = "comp_bed_silk",   desc = "A plump violet cushion with golden tassels." },
  { key = "anvil",  name = "Ironforge Anvil Bed", price = 100000, art = "comp_bed_anvil",  desc = "A warm anvil from the Great Forge, with a red velvet cushion on top." },
}
TCF.COMPANION_BED_BY_KEY = {}
for _, b in ipairs(TCF.COMPANION_BEDS) do TCF.COMPANION_BED_BY_KEY[b.key] = b end

---------------------------------------------------------------- state
local function FS(self)
  local s = self:CompanionState()
  for _, k in ipairs({ "fond", "favFound", "tags", "giftGot", "beds" }) do
    if type(s[k]) ~= "table" then s[k] = {} end
  end
  return s
end
TCF.CompanionTreatState = FS
local function today() return date("%Y%m%d") end

function TCF:CompanionFondness(key)
  if not (self.db and key) then return 0 end
  return max(0, tonumber(FS(self).fond[key]) or 0)
end

-- hearts for a fondness amount, and where this heart started and the next one is (nil at 10)
function TCF.FondnessHearts(f)
  f = tonumber(f) or 0
  local h = 0
  for i, need in ipairs(TCF.FONDNESS_HEARTS) do if f >= need then h = i end end
  return h, (h > 0 and TCF.FONDNESS_HEARTS[h] or 0), TCF.FONDNESS_HEARTS[h + 1]
end
function TCF:CompanionHearts(key) return (TCF.FondnessHearts(self:CompanionFondness(key))) end

-- companions at 10 hearts (the achievements' stat)
function TCF:CompanionBestFriends()
  local n = 0
  for key, f in pairs(FS(self).fond) do
    if TCF.COMPANION_BY_KEY[key] and (tonumber(f) or 0) >= TCF.FONDNESS_MAX then n = n + 1 end
  end
  return n
end

function TCF:CatnipActive() return self.PotionBuff and self:PotionBuff("fondness") > 1 or false end

-- fondness one treat gives a companion now (favourite and Catnip each double it), and the multiplier.
-- known: count the favourite only once it has been found (what the player is shown)
function TCF:TreatGain(treatKey, compKey, known)
  local t = TCF.TREAT_BY_KEY[treatKey]
  if not t then return 0, 1 end
  local m = 1
  if compKey and TCF.CompanionFavourite(compKey) == treatKey and not (known and not self:CompanionFavouriteKnown(compKey)) then m = m * 2 end
  if self:CatnipActive() then m = m * 2 end
  return t.fond * m, m
end

-- the treats the cat you're playing has, in treat order: { treat, count }
function TCF:TreatsOnHand()
  local mats = self:ProfState().mats
  local out = {}
  for _, t in ipairs(TCF.TREATS) do
    local n = floor(tonumber(mats[t.key]) or 0)
    if n > 0 then out[#out + 1] = { treat = t, count = n } end
  end
  return out
end

-- how many favourites have been found (a small collection), out of the companions there are
function TCF:CompanionFavouritesFound()
  local n = 0
  for key in pairs(FS(self).favFound) do if TCF.COMPANION_BY_KEY[key] then n = n + 1 end end
  return n, #self:CompanionList()   -- (1.9.0) not one that isn't out yet (TCF:CompanionHidden)
end
function TCF:CompanionFavouriteKnown(key) return FS(self).favFound[key] and true or false end

-- Feed n of a treat (from the cat you're playing) to a companion (default: the one with your cat).
-- Never feeds more than it takes to fill the last heart. Returns ok, fondness gained (or why not), fed.
function TCF:FeedCompanion(treatKey, n, compKey)
  local c = compKey and TCF.COMPANION_BY_KEY[compKey] or (not compKey and self:Companion())
  if not c then return false, "Choose a companion for your cat first. Treats go to the companion with your cat." end
  if not self:CompanionOwned(c.key) then return false, "You don't have " .. c.name .. " yet." end
  if treatKey == "boot" then return false, c.name .. " sniffs the Old Boot and walks away. Cats don't eat boots." end
  local t = TCF.TREAT_BY_KEY[treatKey]
  local m = TCF.MAT_BY_KEY[treatKey]
  if not t then return false, "That isn't a treat. Companions eat fish, cooked dishes and Mr. Pinchy." end
  local st, ps = FS(self), self:ProfState()
  local have = floor(tonumber(ps.mats[treatKey]) or 0)
  if have < 1 then return false, "You have no " .. (m and m.name or treatKey) .. "." end
  local f = self:CompanionFondness(c.key)
  if f >= TCF.FONDNESS_MAX then return false, c.name .. " is already your best friend. Treats can go to another companion now." end
  local gain, mult = self:TreatGain(treatKey, c.key)
  n = max(1, floor(tonumber(n) or 1))
  n = min(n, have, math.ceil((TCF.FONDNESS_MAX - f) / gain))
  ps.mats[treatKey] = have - n
  local before = TCF.FondnessHearts(f)
  local got = min(TCF.FONDNESS_MAX - f, gain * n)
  f = f + got
  st.fond[c.key] = f
  local stats = self.db.stats
  if type(stats) == "table" then stats.treatsGiven = (tonumber(stats.treatsGiven) or 0) + n end
  local name = m and m.name or treatKey
  if TCF.CompanionFavourite(c.key) == treatKey and not st.favFound[c.key] then
    st.favFound[c.key] = treatKey
    local found, total = self:CompanionFavouritesFound()
    self:Print(string.format("%s loves %s. A favourite treat gives double fondness. Favourites found: %d of %d.",
      c.name, name, found, total), true)
  end
  local after = TCF.FondnessHearts(f)
  if after > before then
    local unlocked = {}
    for h = before + 1, after do if TCF.FONDNESS_UNLOCKS[h] then unlocked[#unlocked + 1] = TCF.FONDNESS_UNLOCKS[h] end end
    if after >= 10 then
      self:Print(string.format("|cffffd100%s|r and your cats are Best Friends now: 10 hearts.", c.name), true)
      if self.cat and self.cat.Celebrate then self.cat:Celebrate(c.name, 1, 0.82, 0.1, "Best Friends") end
      self:PlaySound("ach")
    else
      self:Print(string.format("%s now has %d %s.%s", c.name, after, after == 1 and "heart" or "hearts",
        #unlocked > 0 and (" New: " .. table.concat(unlocked, ", ") .. ".") or ""), true)
    end
    if self.CheckAchievements then self:CheckAchievements() end
  end
  TCF.companionTreatPop = GetTime and GetTime() or 0     -- a heart pops over the walking companion
  if after == before then self:PlaySound("click") end
  self:MarkDirty()
  self:CompanionNotify()
  return true, got, n
end

---------------------------------------------------------------- presents
function TCF:CompanionGiftsLeft()
  local st = FS(self)
  if st.giftDay ~= today() then return TCF.COMPANION_GIFTS_PER_DAY end
  return max(0, TCF.COMPANION_GIFTS_PER_DAY - (tonumber(st.giftN) or 0))
end

-- why a companion's present can't be opened now (nil: it can)
function TCF:CompanionGiftProblem(key)
  local c = key and TCF.COMPANION_BY_KEY[key]
  if not (c and self:CompanionOwned(key)) then return "Choose a companion for your cat first." end
  if self:CompanionHearts(key) < TCF.FONDNESS_NEED.gift then
    return string.format("%s brings presents at %d hearts.", c.name, TCF.FONDNESS_NEED.gift)
  end
  if FS(self).giftGot[key] == today() then return c.name .. " already brought you a present today. Another one comes tomorrow." end
  if self:CompanionGiftsLeft() <= 0 then
    return string.format("Your companions brought %d presents today, the most for one day. More come tomorrow.", TCF.COMPANION_GIFTS_PER_DAY)
  end
  return nil
end

-- the herbs a present can hold: those this cat can grow (always Peacebloom at least)
local function giftHerb(self)
  local skill = self.ProfSkill and self:ProfSkill("herbalism") or 1
  local list = {}
  for _, sd in ipairs(TCF.SEEDS or {}) do if sd[7] <= skill then list[#list + 1] = sd end end
  if #list == 0 then return nil end
  return list[random(#list)]
end

-- open the present of the companion with your cat (or key). Returns ok, what it was (or why not).
function TCF:ClaimCompanionGift(key)
  local c = self:Companion()
  key = key or (c and c.key)
  local why = self:CompanionGiftProblem(key)
  if why then return false, why end
  c = TCF.COMPANION_BY_KEY[key]
  local st, ps = FS(self), self:ProfState()
  local day = today()
  if st.giftDay ~= day then st.giftDay, st.giftN = day, 0 end
  st.giftN = (tonumber(st.giftN) or 0) + 1
  st.giftGot[key] = day
  local source = c.name .. "'s present"
  local r = random()
  local what
  -- the rare finds of the furthest spot this cat has opened (better ones at later spots, as in the Workshop)
  local finds
  if TCF.RareFindsAt and self.SpotUnlocked then
    local fam, top = self:MainProf(), 0
    for i = 1, self:SpotCount() do if self:SpotUnlocked(fam, i) then top = i end end
    finds = TCF.RareFindsAt(fam, top)
    if #finds == 0 then finds = nil end
  end
  local herb = giftHerb(self)
  if r < 0.30 or not (finds or herb) then
    -- (1.8.0) Prize Tickets for the Ticket Jar instead of a Cat Treat Pouch (FairePouches.lua)
    local _, _, _, short = self:FairePouch("present", source, true)
    what = short
  elseif r < 0.65 and finds and #finds > 0 then
    local total = 0
    for _, f in ipairs(finds) do total = total + f.w end
    local x, pick = random() * total, finds[#finds]
    for _, f in ipairs(finds) do x = x - f.w; if x <= 0 then pick = f; break end end
    ps.mats[pick.key] = (ps.mats[pick.key] or 0) + 1
    what = "|cffa335ee" .. pick.name .. "|r"
    self:Print(string.format("%s: %s brings you a rare find, %s.", source, c.name, what), true)
    self:PlaySound("rare")
  else
    herb = herb or TCF.SEEDS[1]
    local n = 8 + random(0, 7)
    ps.mats[herb[1]] = (ps.mats[herb[1]] or 0) + n
    what = string.format("%d %s", n, herb[2])
    self:Print(string.format("%s: %s brings you %s from somebody's garden.", source, c.name, what), true)
    self:PlaySound("loot")
  end
  self:MarkDirty()
  self:CompanionNotify()
  return true, what
end

---------------------------------------------------------------- name tags
-- the name shown under the walking companion (its own name until you give it one)
function TCF:CompanionTag(key)
  local c = key and TCF.COMPANION_BY_KEY[key]
  if not c then return nil end
  local t = FS(self).tags[key]
  if type(t) == "string" and t ~= "" then return t end
  return c.name
end
function TCF:CompanionTagsShown() return not FS(self).tagsOff end
function TCF:SetCompanionTagsShown(on)
  FS(self).tagsOff = (not on) or nil
  self:CompanionNotify()
end

-- plain text only (no colour codes or links), at most COMPANION_TAG_LEN letters (UTF-8 letters, as the
-- name box counts them, so a name in another alphabet is never cut short or cut through a letter)
function TCF.CleanCompanionTag(text)
  text = tostring(text or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):gsub("|", ""):gsub("[%c]", ""):gsub("^%s+", ""):gsub("%s+$", ""):gsub("%s+", " ")
  local letters = {}
  for ch in text:gmatch("[\1-\127\192-\255][\128-\191]*") do
    if #letters >= TCF.COMPANION_TAG_LEN then break end
    letters[#letters + 1] = ch
  end
  text = table.concat(letters)
  -- a letter whose last bytes are missing is dropped
  local lead = text:match("([\192-\255][\128-\191]*)$")
  if lead then
    local b = lead:byte(1)
    local need = b >= 240 and 4 or b >= 224 and 3 or 2
    if #lead < need then text = text:sub(1, #text - #lead) end
  end
  return (text:gsub("%s+$", ""))
end

function TCF:SetCompanionTag(key, text)
  local c = key and TCF.COMPANION_BY_KEY[key]
  if not (c and self:CompanionOwned(key)) then return false, "You don't have that companion." end
  if self:CompanionHearts(key) < TCF.FONDNESS_NEED.tag then
    return false, string.format("%s gets a name tag at %d hearts.", c.name, TCF.FONDNESS_NEED.tag)
  end
  text = TCF.CleanCompanionTag(text)
  FS(self).tags[key] = text ~= "" and text or nil
  self:CompanionNotify()
  return true, self:CompanionTag(key)
end

---------------------------------------------------------------- beds
function TCF:CompanionBedOwned(key) return FS(self).beds[key] and true or false end
-- the bed your companions nap in (nil: none chosen)
function TCF:CompanionBed()
  local st = FS(self)
  local b = st.bed and TCF.COMPANION_BED_BY_KEY[st.bed]
  if b and st.beds[b.key] then return b end
  return nil
end
function TCF:CompanionBedProblem(key)
  local b = TCF.COMPANION_BED_BY_KEY[key]
  if not b then return "Unknown bed." end
  if self:CompanionBedOwned(key) then return "You already have the " .. b.name .. "." end
  if not self:CompanionWalkOwned() then return "Beds are for Companion Stroll naps. Get Companion Stroll first." end
  if (self.db.coins or 0) < b.price then return string.format("The %s costs %s TapCoins.", b.name, TCF.Commas(b.price)) end
  return nil
end
function TCF:BuyCompanionBed(key)
  local why = self:CompanionBedProblem(key)
  if why then return false, why end
  local b = TCF.COMPANION_BED_BY_KEY[key]
  if not self:SpendCoins(b.price) then return false, "Not enough TapCoins." end
  local st = FS(self)
  st.beds[key] = time and time() or true
  st.bed = key
  self:Print(string.format("New companion bed: |cffffd100%s|r. Your companion naps in it on Companion Stroll.", b.name), true)
  self:PlaySound("buy")
  self:CompanionNotify()
  return true
end
function TCF:SetCompanionBed(key)
  local st = FS(self)
  if key ~= nil and not st.beds[key] then return false end
  st.bed = key
  self:CompanionNotify()
  return true
end

---------------------------------------------------------------- tricks on Companion Stroll
-- WoW animation ids (AnimationData); a model without one plays its stand instead
TCF.COMPANION_TRICKS = {
  { id = 55, name = "a big roar" },
  { id = 37, name = "a happy hop" },
  { id = 16, name = "a playful pounce" },
}
-- UI_Companions.lua's walker asks this when it rests (r: its random roll). Returns an animation and
-- how long to hold it, or nil for its usual stand, sit or nap. A bed makes naps a little more likely.
function TCF:CompanionIdlePick(c, r)
  if not (c and self.db) then return nil end
  r = r or random()
  local sleep = TCF.COMPANION_ANIM and TCF.COMPANION_ANIM.sleep or 100
  if self:CompanionBed() and r >= 0.18 and r < 0.28 then return sleep, 10 + random() * 8 end
  if self:CompanionHearts(c.key) >= TCF.FONDNESS_NEED.trick and r >= 0.55 and r < 0.72 then
    local t = TCF.COMPANION_TRICKS[random(#TCF.COMPANION_TRICKS)]
    return t.id, 1.5 + random()
  end
  return nil
end

---------------------------------------------------------------- achievements
do
  local function add(a)
    for _, x in ipairs(TCF.ACHIEVEMENTS or {}) do if x.id == a.id then return end end
    table.insert(TCF.ACHIEVEMENTS, a)
  end
  if TCF.ACHIEVEMENTS then
    add({ id = "comp_bff1", name = "Best of Friends", stat = "companionBestFriends", goal = 1, coins = 1000,
      icon = "INV_ValentinesCandy", desc = "Reach 10 hearts with a companion cat by feeding it treats." })
    add({ id = "comp_bff5", name = "Cat Whisperer", stat = "companionBestFriends", goal = 5, coins = 5000,
      icon = "Ability_Hunter_BeastSoothe", desc = "Reach 10 hearts with 5 companion cats." })
  end
  local getStat = TCF.GetStat
  if getStat then
    function TCF:GetStat(stat)
      if stat == "companionBestFriends" then return self:CompanionBestFriends() end
      return getStat(self, stat)
    end
  end
end

-- any change to companions shows on the walker at once (UI_CompanionTreats.lua looks at this)
TCF.companionTreatVer = 0
local companionNotify = TCF.CompanionNotify
function TCF:CompanionNotify(...)
  TCF.companionTreatVer = (TCF.companionTreatVer or 0) + 1
  return companionNotify(self, ...)
end

---------------------------------------------------------------- tooltip lines (the window, the Compendium)
local companionTooltip = TCF.CompanionTooltip
function TCF:CompanionTooltip(tt, c)
  companionTooltip(self, tt, c)
  if not (c and self:CompanionOwned(c.key)) then return end
  local f = self:CompanionFondness(c.key)
  local h, _, nxt = TCF.FondnessHearts(f)
  if h >= 10 then
    tt:AddLine("Best Friends: 10 hearts", 1, 0.82, 0.1)
  else
    tt:AddLine(string.format("Fondness: %d of 10 hearts (%s / %s)", h, TCF.Commas(floor(f)), TCF.Commas(nxt)), 1, 0.55, 0.7)
  end
  local fav = TCF.CompanionFavourite(c.key)
  local m = fav and TCF.MAT_BY_KEY[fav]
  if self:CompanionFavouriteKnown(c.key) and m then
    tt:AddLine("Favourite treat: " .. m.name .. " (double fondness)", 1, 0.55, 0.7, true)
  else
    tt:AddLine("Favourite treat: not found yet. It gives double fondness.", 0.7, 0.7, 0.7, true)
  end
end

---------------------------------------------------------------- test boosts (TestTools.lua, test mode only)
-- the present limits start over: every companion can bring one again today
local function giftsReset(self)
  local st = FS(self)
  st.giftDay, st.giftN, st.giftGot = nil, nil, {}
end
-- every companion you own gets at least this much fondness (and its favourite is found)
local function fondAll(self, f)
  local st, n = FS(self), 0
  for _, c in ipairs(TCF.COMPANIONS or {}) do
    if self:CompanionOwned(c.key) then
      if (tonumber(st.fond[c.key]) or 0) < f then st.fond[c.key] = f end
      st.favFound[c.key] = st.favFound[c.key] or TCF.CompanionFavourite(c.key)
      n = n + 1
    end
  end
  if n > 0 then
    if self.CheckAchievements then self:CheckAchievements() end
    self:CompanionNotify()
  end
  return n > 0
end
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  R("Companion Treats", "ctfondmax", "Fondness max", function(self) return fondAll(self, TCF.FONDNESS_MAX) end, { all = true })
  -- presents open at 8 hearts, with room left to feed treats to the last heart
  R("Companion Treats", "ctfond8", "Fondness 8 hearts", function(self) return fondAll(self, TCF.FONDNESS_HEARTS[8]) end)
  R("Companion Treats", "cttreats", "+20 of every treat", function(self)
    local mats = self:ProfState().mats
    for _, t in ipairs(TCF.TREATS) do mats[t.key] = (mats[t.key] or 0) + 20 end
  end, { all = true })
  R("Companion Treats", "ctcatnip", "+5 Catnip Elixir", function(self)
    if not TCF.MAT_BY_KEY.p_catnip then return false end
    local mats = self:ProfState().mats
    mats.p_catnip = (mats.p_catnip or 0) + 5
  end, { all = true })
  R("Companion Treats", "ctgifts", "Presents again", function(self) giftsReset(self) end, { all = true })
  R("Companion Treats", "ctbeds", "Companion beds", function(self)
    local st = FS(self)
    for _, b in ipairs(TCF.COMPANION_BEDS) do st.beds[b.key] = st.beds[b.key] or time() end
    st.bed = st.bed or TCF.COMPANION_BEDS[1].key
    self:CompanionNotify()
  end, { all = true })
  R("Companion Treats", "ctfond0", "Fondness to 0", function(self)
    local st = FS(self)
    st.fond, st.favFound = {}, {}
    self:CompanionNotify()
  end)
  -- presents are a daily limit (TCF.COMPANION_GIFTS_PER_DAY for the account)
  TCF.RegisterTestDayReset("companiongifts", giftsReset)
end
