-- TapCatForever: Expedition Provisions and Field Hauls (1.7.17).
--
-- Provisions: before a party sets out you can pack one supply crate, taken from the materials of the
-- cats that go (their own trades, TCF:ProfState(class)):
--   Field Kit        bandages of the trip's tier or better, and dishes: +6% chance of success (solo,
--                    never past the 97% cap) or x1.05 Power (party, counted before the invite goes out,
--                    so the shared roll stays the same on every client)
--   Hearty Picnic    dishes and potions: +25% XP for every cat that went
--   Lucky Charm Sack rare finds and daily materials: one extra chest roll on success (trips of 2 hours
--                    or more, at the trip's own chest chance)
-- The crate is bigger for longer trips (TCF.ProvisionScale). It is used up when the party sets out,
-- also if you call them back early. The crate picked for every solo trip stays home, with a chat line,
-- on a trip it can't help (a crate passed on its own still refuses the trip).
-- On a party expedition the goods are taken when your invite or answer goes out (the Field Kit's Power
-- goes with it), held in db.expeditions.provHold, and go back into the bags if it doesn't set out.
--
-- Field Hauls: every place has a haul list for each gathering family (TCF.FIELD_HAULS). On success
-- every cat that went brings home its own family's materials from that place (a Mining cat ore, a
-- Skinning cat leather, a Tailoring cat cloth), more for longer trips, with a small chance of a rare
-- find. They go into that cat's own bag; the bag's stack size sells any overflow (Bag.lua MatBagTrim).
--
-- State: db.expeditions.crateSolo and db.expeditions.crateParty (the crate picked for the next trip),
-- ex.crate on a solo trip, g.crate on a party trip, db.expeditions.provHold (goods held for a party
-- invite: { id, kind, place, len, takes = { { class, key, n } } }), db.stats.provisionsPacked and
-- db.stats.haulMats.
local ADDON, TCF = ...
local floor, min, max, random, ceil, sqrt = math.floor, math.min, math.max, math.random, math.ceil, math.sqrt

TCF.PROVISION_KIT_CHANCE = 0.06     -- solo: added after TCF:ExpeditionChance, still capped at 0.97
TCF.PROVISION_PARTY_POWER = 1.05    -- party: your Power, before the invite or answer is sent
TCF.PROVISION_PICNIC_XP = 0.25      -- +25% XP for each cat
TCF.PROVISION_SACK_MIN = 2 * 3600   -- the sack only goes on trips this long or longer
TCF.PROVISION_CHANCE_CAP = 0.97

-- parts: { kind of goods, how many on a 2 hour trip }
TCF.PROVISIONS = {
  { key = "kit", name = "Field Kit", icon = "INV_Misc_Bandage_12", fallback = "INV_Misc_Bandage_15",
    parts = { { "bandage", 20 }, { "dish", 5 } },
    effect = "+6% chance of success (never above 97%).",
    party = "+5% to your Power on a party expedition." },
  { key = "picnic", name = "Hearty Picnic", icon = "INV_Misc_Food_64", fallback = "INV_Misc_Food_15",
    parts = { { "dish", 10 }, { "potion", 2 } },
    effect = "+25% XP for every cat that went, even if the trip fails." },
  { key = "sack", name = "Lucky Charm Sack", icon = "INV_Misc_Bag_11", fallback = "INV_Misc_Bag_10_Blue",
    parts = { { "rare", 1 }, { "daily", 1 } },
    effect = "One extra bonus roll if the trip succeeds: the trip's own chest or Prize Tickets. Only for trips of 2 hours or more." },
}
TCF.PROVISION_BY_KEY = {}
for _, p in ipairs(TCF.PROVISIONS) do TCF.PROVISION_BY_KEY[p.key] = p end

-- what a crate does on a solo ("solo") or party ("party") trip
function TCF.ProvisionEffect(kind, mode)
  local p = TCF.PROVISION_BY_KEY[kind]
  if not p then return "" end
  return mode == "party" and p.party or p.effect
end

-- how much bigger the crate is than on a 2 hour trip: about 0.35 for 15 minutes, 2 for 8 hours, 3.5 for a day
function TCF.ProvisionScale(dur)
  return max(0.35, min(3.5, sqrt(max(0, dur or 0) / 7200)))
end

-- the lowest bandage (TCF.BANDAGES index) a trip takes, by the Power it needs: Linen for Elwynn and
-- Westfall, Wool for the Deadmines, Silk for Scarlet Monastery, Mageweave for Blackrock Depths and
-- Stratholme, Runecloth for the raids
function TCF.ProvisionBandageTier(rec)
  rec = rec or 0
  if rec < 1600 then return 1 elseif rec < 3400 then return 3 elseif rec < 5800 then return 5
  elseif rec < 7600 then return 7 end
  return 9
end

-- how many of each kind of goods a crate takes on a trip of dur seconds
function TCF.ProvisionNeeds(kind, dur)
  local p = TCF.PROVISION_BY_KEY[kind]
  if not p then return {} end
  local s = TCF.ProvisionScale(dur)
  local out = {}
  for _, part in ipairs(p.parts) do
    local what, n = part[1], part[2]
    if what == "rare" then out[#out + 1] = { what, max(1, floor(s + 1e-9)) }
    elseif what == "daily" then out[#out + 1] = { what, 1 }
    else out[#out + 1] = { what, ceil(n * s - 1e-9) } end
  end
  return out
end

-- the goods of one kind, in the order a crate takes them (the cheapest first; bandages from the trip's
-- tier up; rare finds and daily materials from the biggest pile)
local function byValue(a, b)
  local va, vb = TCF.MAT_BY_KEY[a] and TCF.MAT_BY_KEY[a].value or 0, TCF.MAT_BY_KEY[b] and TCF.MAT_BY_KEY[b].value or 0
  if va ~= vb then return va < vb end
  return a < b
end
local function goodsOf(what, rec)
  local list = {}
  if what == "bandage" then
    for i = TCF.ProvisionBandageTier(rec), #(TCF.BANDAGES or {}) do list[#list + 1] = TCF.BANDAGES[i][1] end
    return list, false
  elseif what == "dish" then
    for _, r in ipairs(TCF.COOK_RECIPES or {}) do list[#list + 1] = r[1] end
  elseif what == "potion" then
    for _, p in ipairs(TCF.POTIONS or {}) do list[#list + 1] = p[1] end
  elseif what == "rare" then
    for k in pairs(TCF.RARE_FIND_BY_KEY or {}) do list[#list + 1] = k end
    table.sort(list)
    return list, true
  elseif what == "daily" then
    for k in pairs(TCF.DAILY_MATS or {}) do list[#list + 1] = k end
    table.sort(list)
    return list, true
  end
  table.sort(list, byValue)
  return list, false
end

-- the words for a kind of goods
function TCF.ProvisionGoodsName(what, n, rec)
  local one = n == 1
  if what == "bandage" then
    local b = TCF.BANDAGES and TCF.BANDAGES[TCF.ProvisionBandageTier(rec)]
    return string.format("%d %s%s", n, one and "bandage" or "bandages", b and (" (" .. b[2] .. " or better)") or "")
  elseif what == "dish" then return string.format("%d %s", n, one and "dish" or "dishes")
  elseif what == "potion" then return string.format("%d %s", n, one and "potion" or "potions")
  elseif what == "rare" then return string.format("%d %s", n, one and "rare find" or "rare finds")
  elseif what == "daily" then return string.format("%d daily %s", n, one and "material" or "materials") end
  return tostring(n) .. " " .. what
end

-- the cats that can give goods (a cat with a trade of its own)
local function giverCats(self, members)
  local list = {}
  for _, c in ipairs(members or {}) do
    local cd = self.db and self.db.classData and self.db.classData[c]
    if TCF.CLASS_BY_KEY[c] and type(cd) == "table" then list[#list + 1] = c end
  end
  return list
end

-- What a crate of this kind would take from these cats on a trip of dur seconds that needs rec Power.
-- Returns plan = { kind, takes = { { class, key, n } }, needs } or nil, why (what is missing).
-- partial = true packs what there is instead (a party Field Kit whose Power was already sent).
function TCF:ProvisionPlan(kind, members, dur, rec, partial)
  if not TCF.PROVISION_BY_KEY[kind] then return nil, "There is no such crate." end
  local cats = giverCats(self, members)
  local plan = { kind = kind, takes = {}, needs = TCF.ProvisionNeeds(kind, dur) }
  local missing = {}
  for _, part in ipairs(plan.needs) do
    local what, need = part[1], part[2]
    local keys, biggest = goodsOf(what, rec)
    -- every pile of these goods the cats have
    local piles = {}
    for ki, key in ipairs(keys) do
      for ci, c in ipairs(cats) do
        local s = self:ProfState(c)
        local n = floor(tonumber(s.mats and s.mats[key]) or 0)
        if n > 0 then piles[#piles + 1] = { class = c, key = key, n = n, ki = ki, ci = ci } end
      end
    end
    if biggest then
      table.sort(piles, function(a, b)
        if a.n ~= b.n then return a.n > b.n end
        if a.ki ~= b.ki then return a.ki < b.ki end
        return a.ci < b.ci
      end)
    end
    local left = need
    for _, p in ipairs(piles) do
      if left <= 0 then break end
      local take = min(left, p.n)
      plan.takes[#plan.takes + 1] = { p.class, p.key, take }
      left = left - take
    end
    if left > 0 then missing[#missing + 1] = TCF.ProvisionGoodsName(what, left, rec) end
  end
  if #missing > 0 and not partial then
    return nil, "Your cats are missing " .. table.concat(missing, ", ") .. "."
  end
  return plan
end

-- takes the goods of a plan out of the cats' bags; returns how many went and what was taken
local function takeGoods(self, plan)
  local total, took = 0, {}
  for _, t in ipairs(plan.takes) do
    local s = self:ProfState(t[1])
    local have = floor(tonumber(s.mats[t[2]]) or 0)
    local n = min(have, t[3])
    if n > 0 then
      -- (1.9.2) the Bag prices go with the goods (Fishing.lua TCF:MatBankTake), so goods held for a party invite
      -- that come back keep them: herbs and potions have no fixed floor now, and would come back at the fixed value
      local v, pn = 0, 0
      if self.MatBankTake then v, pn = self:MatBankTake(t[2], n, s) end
      s.mats[t[2]] = have - n; total = total + n; took[#took + 1] = { t[1], t[2], n, v, pn }
    end
  end
  return total, took
end

local function countPacked(self)
  local st = self.db.stats
  st.provisionsPacked = (st.provisionsPacked or 0) + 1
end

-- takes the goods of a plan out of the cats' bags; returns how many goods went in
function TCF:ProvisionPack(plan)
  local total = takeGoods(self, plan)
  countPacked(self)
  return total
end

-- the crate picked for the next solo ("solo") or party ("party") trip, or nil
local function pickField(mode) return mode == "party" and "crateParty" or "crateSolo" end
function TCF:ProvisionPick(mode)
  local st = self.db and self.db.expeditions
  local k = st and st[pickField(mode)]
  return TCF.PROVISION_BY_KEY[k] and k or nil
end
function TCF:SetProvisionPick(mode, kind)
  self.db.expeditions = self.db.expeditions or { active = {} }
  self.db.expeditions[pickField(mode)] = TCF.PROVISION_BY_KEY[kind] and kind or nil
end

-- Can this crate do anything on this trip? Returns nil, or why not.
function TCF:ProvisionUseless(kind, members, dur, chance)
  if kind == "sack" and (dur or 0) < TCF.PROVISION_SACK_MIN then
    return "The Lucky Charm Sack only goes on trips of 2 hours or more."
  end
  if kind == "picnic" and not self:AnyCanLevel(members) then
    return "Your cats are all at the highest level, so a Hearty Picnic would not help."
  end
  if kind == "kit" and chance and chance >= TCF.PROVISION_CHANCE_CAP then
    return "This party's odds are already as high as they go, so a Field Kit would not help."
  end
  return nil
end

---------------------------------------------------------------- solo expeditions
-- the success chance a solo trip gets with a Field Kit (0 extra without one)
function TCF.ProvisionKitChance(chance)
  return min(TCF.PROVISION_CHANCE_CAP, max(chance, chance + TCF.PROVISION_KIT_CHANCE))
end

-- Expeditions.lua StartExpedition: packs the crate (kind) for this trip. Returns ok, why, crate, chance.
-- Nothing is taken when it fails, and the trip doesn't set out. picked = true: the crate picked for
-- every trip, which stays home (with a chat line) when it can't help on this one.
function TCF:ProvisionsForSolo(e, members, chance, kind, picked)
  if not kind then return true, nil, nil, chance end
  local p = TCF.PROVISION_BY_KEY[kind]
  if not p then return false, "There is no such crate." end
  local why = self:ProvisionUseless(kind, members, e.dur, chance)
  if why and picked then
    self:Print(string.format("Your cats go without a %s this time. %s", p.name, why), true)
    return true, nil, nil, chance
  end
  if why then return false, why .. " Choose another crate or none." end
  local plan, missing = self:ProvisionPlan(kind, members, e.dur, e.rec)
  if not plan then return false, string.format("Not enough supplies for a %s. %s", p.name, missing) end
  self:ProvisionPack(plan)
  if kind == "kit" then chance = TCF.ProvisionKitChance(chance) end
  return true, nil, kind, chance
end

-- the chance shown for a solo trip with these cats and the picked crate (and whether the kit counts)
function TCF:ProvisionSoloChance(e, members, chance)
  if self:ProvisionPick("solo") ~= "kit" then return chance, false end
  if chance >= TCF.PROVISION_CHANCE_CAP then return chance, false end
  if not self:ProvisionPlan("kit", members, e.dur, e.rec) then return chance, false end
  return TCF.ProvisionKitChance(chance), true
end

---------------------------------------------------------------- field hauls
-- Per place, per gathering family: the materials its cats bring home (shared equally), and on some
-- places the one rare find a cat of that family can find there. Solo expedition keys and the
-- Adventure dungeon and raid keys of party expeditions; any other place uses the solo trip nearest
-- below it in Power (TCF.FieldHaulKey).
TCF.FIELD_HAULS = {
  elwynn   = { mining = { "copper" },              skinning = { "lightleather" },  cloth = { "linen" } },
  westfall = { mining = { "tin" },                 skinning = { "lightleather" },  cloth = { "linen" } },
  dm       = { mining = { "copper" },              skinning = { "mediumleather" }, cloth = { "wool" } },
  sm       = { mining = { "iron" },                skinning = { "heavyleather" },  cloth = { "silk", "mageweave" } },
  brd      = { mining = { "darkiron" },            skinning = { "thickleather" },  cloth = { "runecloth" } },
  strat    = { mining = { "thorium" },             skinning = { "ruggedleather" }, cloth = { "runecloth", "felcloth" } },
  mc       = { mining = { "darkiron", "obsidian" }, skinning = { "coreleather" },  cloth = { "felcloth", "mooncloth" } },
  bwl      = { mining = { "elementium" },          skinning = { "primalbat" },     cloth = { "ironweb" },
               rare = { skinning = "blackscale" } },
  naxx     = { mining = { "elementium", "obsidian" }, skinning = { "silithid" },   cloth = { "wartorn", "ironweb" } },
  -- party places of their own
  brs      = { mining = { "darkiron" },            skinning = { "ruggedleather" }, cloth = { "ironweb" } },
  zg       = { mining = { "thorium" },             skinning = { "primalbat" },     cloth = { "mooncloth" } },
  aq20     = { mining = { "obsidian" },            skinning = { "silithid" },      cloth = { "mooncloth" } },
  aq40     = { mining = { "obsidian" },            skinning = { "silithid" },      cloth = { "mooncloth" } },
}
-- materials an hour for one cat, by the tier (spot 1-9) of the best material in its haul: lots of
-- copper, a few top-tier goods (spots 7-9 make far more for a cat that has them)
TCF.FIELD_HAUL_RATE = { 30, 25, 20, 16, 12, 8, 3, 2.5, 2 }
TCF.FIELD_HAUL_RARE = 0.02          -- chance of a rare find per hour away, at most 25%
TCF.FIELD_HAUL_RARE_MAX = 0.25

-- the spot (1-9) a material comes from, and its family
local spotOf
local function matSpot(key)
  if not spotOf then
    spotOf = {}
    for fam, f in pairs(TCF.FAMILIES or {}) do
      for i, o in ipairs(f.ops) do spotOf[o[2]] = { i, fam } end
    end
  end
  local x = spotOf[key]
  if x then return x[1], x[2] end
end

-- the haul list for a place (a solo expedition key or a party place key)
function TCF.FieldHaulKey(place)
  if TCF.FIELD_HAULS[place] then return place end
  local p = TCF.GroupExpPlace and TCF.GroupExpPlace(place)
  local rec = p and p.rec or (TCF.EXPEDITION_BY_KEY[place] and TCF.EXPEDITION_BY_KEY[place].rec)
  if not rec then return nil end
  local best
  for _, e in ipairs(TCF.EXPEDITIONS) do
    if e.rec <= rec and TCF.FIELD_HAULS[e.key] then best = e.key end
  end
  return best or "elwynn"
end

-- what a cat of family fam brings home from place in `hours` (before the 0.8-1.2 roll):
-- { { key, amount } }, the rare find's chance, and the rare finds it can be
function TCF.FieldHaulFor(place, fam, hours)
  local hk = TCF.FieldHaulKey(place)
  local h = hk and TCF.FIELD_HAULS[hk]
  local list = h and h[fam]
  if not list then return {}, 0, {} end
  local top = 1
  for _, key in ipairs(list) do top = max(top, matSpot(key) or 1) end
  local rate = TCF.FIELD_HAUL_RATE[top] or 1
  local out = {}
  for _, key in ipairs(list) do out[#out + 1] = { key, rate * hours / #list } end
  local rare = {}
  if h.rare and h.rare[fam] and TCF.RARE_FIND_BY_KEY[h.rare[fam]] then
    rare[1] = TCF.RARE_FIND_BY_KEY[h.rare[fam]]
  else
    for _, r in ipairs(TCF.RARE_FINDS and TCF.RARE_FINDS[fam] or {}) do if r.spot <= top then rare[#rare + 1] = r end end
  end
  local chance = #rare > 0 and min(TCF.FIELD_HAUL_RARE_MAX, TCF.FIELD_HAUL_RARE * hours) or 0
  return out, chance, rare
end

-- every material a place's haul can bring, for the tooltips (all families, or only these cats')
function TCF.FieldHaulMats(place, cats)
  local hk = TCF.FieldHaulKey(place)
  local h = hk and TCF.FIELD_HAULS[hk]
  if not h then return {} end
  local fams = {}
  if cats and #cats > 0 then
    for _, c in ipairs(cats) do fams[TCF:MainProf(c)] = true end
  else
    for _, f in ipairs(TCF.FAMILY_KEYS) do fams[f] = true end
  end
  local out, seen = {}, {}
  for _, f in ipairs(TCF.FAMILY_KEYS) do
    if fams[f] then
      for _, key in ipairs(h[f] or {}) do
        if not seen[key] then seen[key] = true; out[#out + 1] = key end
      end
    end
  end
  return out
end

-- Brings each cat's haul home into its own bag. scale: hours away times any reward multiplier.
-- Returns { [class] = { { key, n } } } and (1.9.1) gives one notice for the whole party (it was a line per cat).
function TCF:GiveFieldHaul(place, cats, hours, source)
  local got = {}
  local said = {}
  for _, c in ipairs(giverCats(self, cats)) do
    local fam = self:MainProf(c)
    local list, chance, rare = TCF.FieldHaulFor(place, fam, hours)
    local s = self:ProfState(c)
    local mine, parts = {}, {}
    for _, x in ipairs(list) do
      -- a 0.8 to 1.2 roll, and the part of one left over rounds up by chance
      local amt = x[2] * (0.8 + random() * 0.4)
      local n = floor(amt)
      if random() < amt - n then n = n + 1 end
      if n > 0 and TCF.MAT_BY_KEY[x[1]] then
        s.mats[x[1]] = (s.mats[x[1]] or 0) + n
        mine[#mine + 1] = { x[1], n }
        parts[#parts + 1] = string.format("%d %s", n, TCF.MAT_BY_KEY[x[1]].name)
      end
    end
    if chance > 0 and random() < chance then
      local total = 0
      for _, r in ipairs(rare) do total = total + (r.w or 1) end
      local roll, pick = random() * total, rare[#rare]
      for _, r in ipairs(rare) do
        roll = roll - (r.w or 1)
        if roll <= 0 then pick = r; break end
      end
      s.mats[pick.key] = (s.mats[pick.key] or 0) + 1
      mine[#mine + 1] = { pick.key, 1 }
      parts[#parts + 1] = "|cffa335ee1 " .. pick.name .. "|r"
    end
    if #mine > 0 then
      got[c] = mine
      local n = 0
      for _, x in ipairs(mine) do n = n + x[2] end
      self.db.stats.haulMats = (self.db.stats.haulMats or 0) + n
      local cl = TCF.CLASS_BY_KEY[c]
      said[#said + 1] = string.format("%s %s", cl and cl.name or c, table.concat(parts, ", "))
    end
  end
  if #said > 0 then
    self:Print(string.format("Field haul (%s): %s.", source or "expedition", table.concat(said, "; ")), true)
  end
  return got
end

---------------------------------------------------------------- claiming (solo)
-- Expeditions.lua ClaimExpedition, after the XP and the result: the picnic's XP for every cat, and on
-- success the sack's extra chest roll and the field haul.
function TCF:ProvisionsClaimSolo(ex, e, won, xp)
  if not ex or not e then return end
  if ex.crate == "picnic" and (xp or 0) > 0 then
    local bonus = floor(xp * TCF.PROVISION_PICNIC_XP)
    if bonus > 0 then
      for _, c in ipairs(ex.members) do self:AddClassXP(c, bonus) end
      if self:AnyCanLevel(ex.members) then
        self:Print(string.format("Your Hearty Picnic kept the party cheerful: +%d XP for each cat.", bonus), true)
      end
    end
  end
  if not won then return end
  if ex.crate == "sack" then
    local kind = e.chest[1] == "heroic" and "strong" or "pouch"
    if random() < TCF.ExpeditionBonusChance(e) then
      self:AwardChestOrTickets(kind, e.name, "expedition")
    else
      self:Print("Your Lucky Charm Sack's extra chest roll came up empty this time.", true)
    end
  end
  self:GiveFieldHaul(ex.key, ex.members, e.dur / 3600, e.name)
end

---------------------------------------------------------------- party expeditions
local function partyTrip(place, len)
  local GX = TCF.GX
  local L = GX and GX.LENGTHS and GX.LENGTHS[len]
  local p = TCF.GroupExpPlace and TCF.GroupExpPlace(place)
  if not L or not p then return nil end
  return L[1], p.rec
end

-- PartyExpeditions.lua (GroupExpPower, invite and answer): the crate these cats can take on this
-- party trip, or nil. say = true tells the player in chat when the picked crate can't go.
function TCF:ProvisionPartyCrate(cats, place, len, say)
  local kind = self:ProvisionPick("party")
  if not kind then return nil end
  local dur, rec = partyTrip(place, len)
  if not dur then return nil end
  local why = self:ProvisionUseless(kind, cats, dur)
  local plan, missing
  if not why then plan, missing = self:ProvisionPlan(kind, cats, dur, rec) end
  if plan then return kind end
  if say then
    self:Print(string.format("Your cats will go without a %s. %s", TCF.PROVISION_BY_KEY[kind].name, why or missing), true)
  end
  return nil
end

-- the goods held for a party invite or answer that hasn't set out yet, or nil
function TCF:ProvisionHold()
  local st = self.db and self.db.expeditions
  local h = st and st.provHold
  return type(h) == "table" and h or nil
end

-- the Power multiplier a Field Kit gives these cats on this party trip (the goods held for it once
-- the invite or answer went out, else what these cats could pack)
function TCF:ProvisionPartyPowerMult(cats, place, len)
  local h = self:ProvisionHold()
  if h and h.place == place and h.len == len then return h.kind == "kit" and TCF.PROVISION_PARTY_POWER or 1 end
  return self:ProvisionPartyCrate(cats, place, len) == "kit" and TCF.PROVISION_PARTY_POWER or 1
end

-- held goods go back into the cats' bags (say = true tells the player)
function TCF:ProvisionsPartyRelease(say)
  local h = self:ProvisionHold()
  if not h then return false end
  self.db.expeditions.provHold = nil
  for _, t in ipairs(type(h.takes) == "table" and h.takes or {}) do
    if TCF.CLASS_BY_KEY[t[1]] and TCF.MAT_BY_KEY[t[2]] and (tonumber(t[3]) or 0) > 0 then
      local s = self:ProfState(t[1])
      s.mats[t[2]] = (s.mats[t[2]] or 0) + floor(t[3])
      local pn = min(floor(tonumber(t[5]) or 0), floor(t[3]))
      if pn > 0 and self.MatBankAdd then self:MatBankAdd(t[2], tonumber(t[4]) or 0, pn, s) end   -- (1.9.2) with their Bag prices
    end
  end
  local p = TCF.PROVISION_BY_KEY[h.kind]
  if say and p then self:Print(string.format("The party expedition didn't set out, so the %s went back into your cats' bags.", p.name), true) end
  return true
end

-- PartyExpeditions.lua (invite and answer): the crate picked for the party is packed now and held
-- for the invite id, so the Power sent with it is paid for. Any earlier hold goes back first.
-- Returns the crate, or nil (say = true tells the player why it stays home).
function TCF:ProvisionsPartyHold(id, cats, place, len, say)
  self:ProvisionsPartyRelease(false)
  local kind = self:ProvisionPartyCrate(cats, place, len, say)
  if not kind then return nil end
  local dur, rec = partyTrip(place, len)
  local plan = dur and self:ProvisionPlan(kind, cats, dur, rec)
  if not plan then return nil end
  local _, took = takeGoods(self, plan)
  self.db.expeditions = self.db.expeditions or { active = {} }
  self.db.expeditions.provHold = { id = id, kind = kind, place = place, len = len, takes = took }
  return kind
end

-- PartyExpeditions.lua tick: goods held for an invite that is over (called off, nobody joined, no
-- start, or a reload) go back. live(id) says whether that invite can still set out.
function TCF:ProvisionsPartyHoldCheck(live)
  local h = self:ProvisionHold()
  if h and not live(h.id) then self:ProvisionsPartyRelease(true) end
end

-- PartyExpeditions.lua begin: the party set out, so the crate held for it is used up now
function TCF:ProvisionsPartyBegin(kind, place, len, cats, id)
  if not TCF.PROVISION_BY_KEY[kind] then return nil end
  local h = self:ProvisionHold()
  if not (h and h.id == id and h.kind == kind) then return nil end
  self.db.expeditions.provHold = nil
  countPacked(self)
  return kind
end

-- PartyExpeditions.lua GroupExpClaim: the picnic's XP, and on success the sack's extra chest roll and
-- the field haul (all on this client only: the shared roll is already done).
function TCF:ProvisionsClaimParty(g, won, xp)
  if not g then return end
  local mine = g.mine or {}
  if g.crate == "picnic" and (xp or 0) > 0 then
    local bonus = floor(xp * TCF.PROVISION_PICNIC_XP)
    if bonus > 0 then
      for _, c in ipairs(mine) do if TCF.CLASS_BY_KEY[c] then self:AddClassXP(c, bonus) end end
      if self:AnyCanLevel(mine) then
        self:Print(string.format("Your Hearty Picnic kept the party cheerful: +%d XP for each cat.", bonus), true)
      end
    end
  end
  if not won then return end
  local p = TCF.GroupExpPlace and TCF.GroupExpPlace(g.place)
  local name = p and p.name or "the party expedition"
  if g.crate == "sack" then
    local _, _, _, chance = TCF.GroupExpRewards(g.place, g.len, g.diff, #(g.players or {}))
    local main = TCF.GroupExpChests(g.place, g.diff)
    if random() < (chance or 0) then
      self:AwardChestOrTickets(main, "Party expedition: " .. name, "party", true, mine[1])
    else
      self:Print("Your Lucky Charm Sack's extra chest roll came up empty this time.", true)
    end
  end
  local L = TCF.GX.LENGTHS[g.len]
  local D = TCF.GX.DIFFS[g.diff]
  if L then self:GiveFieldHaul(g.place, mine, L[1] / 3600 * (D and D.reward or 1), name) end
end

---------------------------------------------------------------- test boosts (TestTools.lua, test mode only)
-- (UI_Provisions.lua adds "+50 crate goods" and "Expeditions home now" to the Expeditions group;
-- "+50 crate goods" piles 50 of each on, "Top up crate goods" here only fills up to one 24-hour crate)
-- every cat with a trade has the goods for each crate on the longest trip: topped up, never piled on
local function crateGoods(self)
  local need = {}
  for _, p in ipairs(TCF.PROVISIONS) do
    for _, part in ipairs(TCF.ProvisionNeeds(p.key, 24 * 3600)) do need[part[1]] = max(need[part[1]] or 0, part[2]) end
  end
  local cats = 0
  for _, cl in ipairs(TCF.CLASSES) do
    local cd = self.db.classData and self.db.classData[cl.key]
    if type(cd) == "table" then
      local s = self:ProfState(cl.key)
      for what, n in pairs(need) do
        -- the whole amount of every kind on its own (bandages: each tier, so any trip's tier has them)
        local keys = goodsOf(what, 0)
        for _, k in ipairs(keys) do
          if TCF.MAT_BY_KEY[k] and (s.mats[k] or 0) < n then s.mats[k] = n end
        end
      end
      cats = cats + 1
    end
  end
  return cats > 0
end
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  R("Provisions", "provcrates", "Top up crate goods", crateGoods, { all = true })
  for _, p in ipairs(TCF.PROVISIONS) do
    -- the crate picked for the next solo and party trips, with the goods for it
    R("Provisions", "provpick" .. p.key, "Pick: " .. (p.name:match("(%S+)$") or p.name), function(self)
      crateGoods(self)
      self:SetProvisionPick("solo", p.key)
      self:SetProvisionPick("party", p.key)
    end)
  end
  R("Provisions", "provnone", "Pick: no crate", function(self)
    self:SetProvisionPick("solo", nil)
    self:SetProvisionPick("party", nil)
  end)
  R("Provisions", "provrelease", "Held crate back", function(self) return self:ProvisionsPartyRelease(true) end)
end

-- the Profession Bag's "used for" line for goods a crate takes (Bag.lua TCF:MatUses), or nil
function TCF.ProvisionUseOf(key)
  if TCF.BANDAGE_BY_KEY and TCF.BANDAGE_BY_KEY[key] then return "a Field Kit for expeditions" end
  if TCF.COOK_BY_KEY and TCF.COOK_BY_KEY[key] then return "a Field Kit or Hearty Picnic for expeditions" end
  -- the picnic takes TCF.POTIONS only: Boss Prep's protection potions (TCF.WARD_BY_KEY) are in
  -- POTION_BY_KEY too, but no crate takes them
  if TCF.POTION_BY_KEY and TCF.POTION_BY_KEY[key] and not (TCF.WARD_BY_KEY and TCF.WARD_BY_KEY[key]) then
    return "a Hearty Picnic for expeditions"
  end
  if (TCF.RARE_FIND_BY_KEY and TCF.RARE_FIND_BY_KEY[key]) or (TCF.DAILY_MATS and TCF.DAILY_MATS[key]) then
    return "a Lucky Charm Sack for expeditions"
  end
  return nil
end
