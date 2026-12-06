-- TapCatForever: Deepdelve's tools inside a dive (1.8.0, milestone M4). Frame-free, like Deepdelve.lua:
-- everything here is the dive object's rules; UI_DeepdelveKit.lua draws it.
--   upgrades: Blasting Powder (bombs with a 1.5 s fuse), Prospector's Instinct (Ore Sense blips past
--     the light every 4 s), the Gnomish Depth Gauge (hazard tells past the light)
--   the Mining cats' bonus (design 5.5): more ore, a real pickaxe, a better rare chance, a wider Ore Sense
--   the Dive Kit (design 5.4): 2 slots (3 for a Mining cat, one more with the Bigger Satchel perk) of
--     consumables from the cat's own stock (Ghost Mushroom Lamps, Field Bandages, a Packed Lunch,
--     Blackmouth Lantern Oil, a fortitude elixir), and the passives a cat's professions give (Rope
--     Ladders for Skinning, Lantern Wicks for Tailoring, the Fishing Hook)
--   rare nodes: at most one find a dive. When the dive rolls one, each open rare-bearing biome at or
--     below the start gets a node in a fixed cell (so a mine is the same in any reading order), its
--     tier rolled among those its depth allows; the first one dug is the find and the others crumble
-- Consumables are taken from the cat's Bag only when used (dive.onUse, set when a cat's dive starts),
-- and only while the Bag still holds them (dive.stockOf).
local ADDON, TCF = ...
local floor, min, max, abs, sqrt, ceil = math.floor, math.min, math.max, math.abs, math.sqrt, math.ceil

local DD, PG = TCF.DD, TCF.PG
local N = DD.N
local Dive = DD.Dive
local W, ROWS = DD.W, DD.ROWS
local B, BLOCKS = DD.B, DD.BLOCKS
local AIR = 0
local function idx(r, c) return r * W + c end
local function num(v, d) v = tonumber(v); if not v or v ~= v or v == math.huge or v == -math.huge then return d end return v end

---------------------------------------------------------------- numbers
N.BOMB_FUSE, N.BOMB_REACH, N.BOMB_BIG = 1.5, 3, 5      -- fuse seconds, cells from the cat, the level of radius 2
N.SENSE_EVERY, N.SENSE_MAX, N.SENSE_GEMS, N.SENSE_RARE = 4, 16, 3, 6
N.SENSE_SKILL = { 150, 300 }                            -- Mining skill: +1 and +2 cells of Ore Sense
N.KIT_SLOTS, N.KIT_SLOTS_MAX = 2, 4
N.LAMP_R, N.LAMPS, N.LAMPS_SKILLED, N.LAMP_SKILL = 3, 3, 5, 225
N.BANDAGE_USES, N.BANDAGE_PER = 2, 3
N.LUNCH, N.LUNCH_OIL, N.LUNCH_FISH, N.LUNCH_T, N.LUNCH_SWING = 2, 20, 30, 30, 1.15
N.BLACKMOUTH = 0.10
N.ROPE_LADDERS, N.ROPE_MORE, N.ROPE_SKILL = 3, 2, 150
N.WICK, N.WICK_RUNE, N.WICK_RUNE_SKILL, N.WICK_MOON = 0.15, 0.25, 250, 0.30
N.HOOK_PULLS, N.HOOK_GAP, N.HOOK_REACH, N.HOOK_GLIM = 3, 5, 3, 10
N.HOOK_FISH_DAY = 3                                     -- hooked fish a day, per account (then Glimmer)
N.MINING_ORE, N.MINING_RARE, N.MINING_PICK, N.MINING_PICK_MAX = 1.15, 1.25, 0.01, 0.5
N.RARE_CHANCE, N.RARE_BIOME = 1 / 3, 3                  -- a node in 1 of 3 dives; the Flooded Deadmines first
N.PAWS_MAX = 6

---------------------------------------------------------------- the Dive Kit's tools
-- prof: the profession the cat needs; mat: what one use takes from the Bag (bandages, dishes and elixirs
-- are picked from the stock when the kit is packed)
DD.KIT_TOOLS = {
  { key = "lamp", name = "Ghost Mushroom Lamps", prof = "herbalism", icon = "INV_Mushroom_08", mat = "ghostshroom",
    tip = "Click the lamp, then an open cell in your light: a Ghost Mushroom Lamp lights 3 cells around it for the rest of the dive. 1 Ghost Mushroom a lamp, 3 lamps a dive (5 at Herbalism 225)." },
  { key = "bandage", name = "Field Bandages", prof = "firstaid", icon = "INV_Misc_Bandage_12",
    tip = "Click to get back a paw (2 with Heavy Runecloth Bandages). Uses 3 of your best bandages at a time, twice a dive. Right-click the kit slot to set it to auto: then it fires on its own when your cat would be knocked out." },
  { key = "lunch", name = "Packed Lunch", prof = "cooking", icon = "INV_Misc_Food_15",
    tip = "Up to 2 of your dishes a dive. Click to eat one: 20 more seconds of oil (30 for a fish dish) and 15% faster swings for 30 seconds." },
  { key = "blackmouth", name = "Blackmouth Lantern Oil", prof = "fishing", icon = "INV_Misc_Fish_07", mat = "blackmouth",
    tip = "1 Oily Blackmouth goes into the lantern when the dive starts: 10% more oil." },
  { key = "elixir", name = "Fortitude Elixir", prof = "herbalism", icon = "INV_Potion_43",
    tip = "Your cheapest fortitude elixir at the start of a dive (an Elixir of Minor Fortitude first, a Flask of the Titans last, since each gives the same): one more stamina paw, up to 6." },
}
DD.KIT_BY_KEY = {}
for i, t in ipairs(DD.KIT_TOOLS) do t.index = i; DD.KIT_BY_KEY[t.key] = t end
-- the passives (no slot): who has them
DD.KIT_PASSIVES = {
  { key = "rope", name = "Rope Ladders", fam = "skinning", icon = "INV_Misc_Rope_01",
    tip = "Skinning: 3 more ladders a dive (5 at Skinning 150). A rope ladder is 2 cells tall, and falls of up to 6 rows are safe." },
  { key = "wick", name = "Lantern Wicks", fam = "cloth", icon = "INV_Fabric_Linen_01",
    tip = "Tailoring: 15% more lantern oil, 25% with a Runecloth Wick at Cloth Scavenging 250, 30% for a Mooncloth Tailor." },
  { key = "hook", name = "Fishing Hook", prof = "fishing", icon = "INV_Fishingpole_02",
    tip = "Fishing: in a dive, click the hook button, then water up to 3 cells from your cat to cast. Up to 3 casts a dive, 5 seconds apart, each a fish or some Glimmer. Your account lands up to 3 fish a day, then casts bring Glimmer." },
  { key = "prospector", name = "Prospector's Eye", fam = "mining", icon = "Trade_Mining",
    tip = "Mining: 15% more ore and a better rare node chance, your real Pickaxe digs harder (up to 50%), each ore block brings home a quarter of a cycle of your own vein, and Ore Sense reaches further at Mining 150 and 300." },
}
-- the hp elixirs, cheapest first (each gives the same paw, so a Flask of the Titans is kept for last);
-- dishes with fish in them
DD.KIT_ELIXIRS = { "p_fort", "p_fort2", "p_superdef", "p_titans" }
DD.FISH = { smallfish = true, longjaw = true, bristle = true, blackmouth = true, trout = true, rockscale = true,
            nightfin = true, sunscale = true, eel = true, whitescale = true, pinchy = true }
function DD.FishDish(key)
  local r = TCF.COOK_BY_KEY and TCF.COOK_BY_KEY[key]
  if not r then return false end
  for _, k in ipairs(r[4]) do if DD.FISH[k] then return true end end
  return false
end
-- the Fishing Hook's catch by biome
DD.HOOK_FISH = { "smallfish", "longjaw", "blackmouth", "trout", "rockscale", "nightfin", "eel", "eel", "eel", "eel" }

---------------------------------------------------------------- the cat's side
local function learned(self, prof)
  if prof == nil then return true end
  return self.ProfUnlocked and self:ProfUnlocked(prof) and true or false
end
local function skill(self, prof) return self.ProfSkill and (tonumber(self:ProfSkill(prof)) or 0) or 0 end
local function mats(self) local s = self.ProfState and self:ProfState(); return (s and s.mats) or {} end

function TCF:DeepdelveKitSlots()
  local st = self:DeepdelveState()
  local n = N.KIT_SLOTS + ((self:MainProf() == "mining") and 1 or 0) + (((st.strata.perks.satchel or 0) >= 1) and 1 or 0)
  return min(N.KIT_SLOTS_MAX, n)
end

-- one tool as the cat could pack it now: { learned, uses, key (the item used), n (items a use), heal,
-- list (dishes) }; uses 0 when the stock is empty
function TCF:DeepdelveKitTool(key)
  local t = DD.KIT_BY_KEY[key]
  if not t then return nil end
  local m = mats(self)
  local info = { tool = t, learned = learned(self, t.prof), uses = 0 }
  if not info.learned then return info end
  if key == "lamp" then
    local cap = skill(self, "herbalism") >= N.LAMP_SKILL and N.LAMPS_SKILLED or N.LAMPS
    info.max, info.key, info.n = cap, "ghostshroom", 1
    info.uses = min(cap, floor(m.ghostshroom or 0))
  elseif key == "bandage" then
    info.max, info.n = N.BANDAGE_USES, N.BANDAGE_PER
    for i = #TCF.BANDAGES, 1, -1 do
      local b = TCF.BANDAGES[i]
      if (m[b[1]] or 0) >= N.BANDAGE_PER then
        info.key, info.name, info.icon = b[1], b[2], b[3]
        info.heal = (b[1] == "b_heavyrunecloth") and 2 or 1
        info.uses = min(N.BANDAGE_USES, floor((m[b[1]] or 0) / N.BANDAGE_PER))
        break
      end
    end
  elseif key == "lunch" then
    info.max, info.n = N.LUNCH, 1
    -- fish dishes first (more oil), then the cheapest (lowest skill) of each kind, since every fish
    -- dish gives the same oil and every other dish the same
    local list, order = {}, {}
    for _, r in ipairs(TCF.COOK_RECIPES or {}) do order[#order + 1] = r end
    table.sort(order, function(a, b)
      local fa, fb = DD.FishDish(a[1]), DD.FishDish(b[1])
      if fa ~= fb then return fa end
      if a[5] ~= b[5] then return a[5] < b[5] end
      return a[1] < b[1]
    end)
    for _, r in ipairs(order) do
      local have = floor(m[r[1]] or 0)
      for _ = 1, min(have, N.LUNCH - #list) do list[#list + 1] = r[1] end
      if #list >= N.LUNCH then break end
    end
    info.list = list
    info.uses = #list
    if list[1] then local r = TCF.COOK_BY_KEY[list[1]]; info.name, info.icon = r[2], r[3] end
  elseif key == "blackmouth" then
    info.max, info.key, info.n = 1, "blackmouth", 1
    info.uses = (m.blackmouth or 0) >= 1 and 1 or 0
  elseif key == "elixir" then
    info.max, info.n = 1, 1
    for _, k in ipairs(DD.KIT_ELIXIRS) do
      if (m[k] or 0) >= 1 then
        local p = TCF.POTION_BY_KEY and TCF.POTION_BY_KEY[k]
        info.key, info.name, info.icon, info.uses = k, p and p.name or k, p and p.icon, 1
        break
      end
    end
  end
  return info
end

-- the passives this cat has, and their numbers
function TCF:DeepdelvePassive(key)
  local fam = self:MainProf()
  if key == "rope" then return fam == "skinning", skill(self, "skinning") >= N.ROPE_SKILL end
  if key == "wick" then
    if fam ~= "cloth" then return false, 0 end
    local spec = self.Spec and self:Spec("tailoring")
    if type(spec) == "table" and spec.key == "mooncloth" then return true, N.WICK_MOON end
    if skill(self, "cloth") >= N.WICK_RUNE_SKILL then return true, N.WICK_RUNE end
    return true, N.WICK
  end
  if key == "hook" then return learned(self, "fishing") end
  if key == "prospector" then return fam == "mining" end
  return false
end

-- the packed tools in slot order: the first DeepdelveKitSlots() learned tools of the cat's list
function TCF:DeepdelvePacked()
  local st = self:DeepdelveState()
  local slots, out, seen = self:DeepdelveKitSlots(), {}, {}
  for _, key in ipairs(st.kit) do
    if #out >= slots then break end
    local t = DD.KIT_BY_KEY[key]
    if t and not seen[key] and learned(self, t.prof) then seen[key] = true; out[#out + 1] = key end
  end
  return out, slots
end

-- packs or unpacks a tool (the Hub's kit panel); false when every slot is full or it isn't learned
function TCF:DeepdelveToggleKit(key)
  local t = DD.KIT_BY_KEY[key]
  if not t then return false end
  if not learned(self, t.prof) then return false end
  local st = self:DeepdelveState()
  local packed, slots = self:DeepdelvePacked()
  -- the list keeps only what is packed now (tools not learned, or past the slots, give up their place)
  local keep, was = {}, false
  for _, k in ipairs(packed) do
    if k == key then was = true else keep[#keep + 1] = k end
  end
  if not was then
    if #keep >= slots then return false end
    keep[#keep + 1] = key
  end
  st.kit = keep
  return true
end
function TCF:DeepdelveToggleAuto(key)
  local st = self:DeepdelveState()
  st.kitAuto[key] = not st.kitAuto[key]
  return st.kitAuto[key]
end

-- the fish the Fishing Hook may still land today, for the whole account (alts share it)
function TCF:DeepdelveHookFishLeft()
  return max(0, N.HOOK_FISH_DAY - self:PGUsed("dd", "hookFish", "day", "account"))
end

-- the kit a dive takes: the packed consumables with stock, and the passives
function TCF:DeepdelvePackKit()
  local st = self:DeepdelveState()
  local kit = {}
  local rope, more = self:DeepdelvePassive("rope")
  if rope then kit.rope, kit.ropeMore = true, more and true or nil end
  local wick, pct = self:DeepdelvePassive("wick")
  if wick then kit.wick = pct end
  if self:DeepdelvePassive("hook") then kit.hook, kit.hookFish = true, self:DeepdelveHookFishLeft() end
  for _, key in ipairs((self:DeepdelvePacked())) do
    local info = self:DeepdelveKitTool(key)
    if info and info.uses > 0 then
      if key == "lamp" then kit.lamp = info.uses
      elseif key == "bandage" then kit.bandage = { n = info.uses, key = info.key, per = info.n, heal = info.heal, auto = st.kitAuto.bandage and true or false }
      elseif key == "lunch" then kit.lunch = info.list
      elseif key == "blackmouth" then kit.blackmouth = true
      elseif key == "elixir" then kit.elixir = info.key end
    end
  end
  return kit
end

-- how many of key the dive's cat still has in its Bag
function TCF:DeepdelveStock(class, key)
  local function have(self) return max(0, floor(num(mats(self)[key], 0))) end
  if class and class ~= (self.tradeClass or self.db.class) then return self:WithTradeClass(class, have) or 0 end
  return have(self)
end

-- takes what a dive used from its cat's Bag
function TCF:DeepdelveSpend(class, key, n)
  local function spend(self)
    local m = mats(self)
    m[key] = max(0, (m[key] or 0) - (n or 1))
    if self.MarkDirty then self:MarkDirty() end
  end
  if class and class ~= (self.tradeClass or self.db.class) then return self:WithTradeClass(class, spend) end
  return spend(self)
end

-- "a", "a and b", "a, b and c"
local function listText(t)
  if #t <= 1 then return t[1] or "" end
  return table.concat(t, ", ", 1, #t - 1) .. " and " .. t[#t]
end
DD.ListText = listText

-- a chat line, once a cat, for the tools its professions open (one for the slot tools, one for the
-- passives, which are never packed); the names of both, slot tools first
function TCF:DeepdelveNewTools()
  local st = self:DeepdelveState()
  local new, packs, passives = {}, {}, {}
  for _, t in ipairs(DD.KIT_TOOLS) do
    if not st.seen[t.key] and learned(self, t.prof) and t.prof then
      st.seen[t.key] = true
      packs[#packs + 1] = t.name
      new[#new + 1] = t.name
    end
  end
  for _, p in ipairs(DD.KIT_PASSIVES) do
    if not st.seen[p.key] and p.prof and learned(self, p.prof) then
      st.seen[p.key] = true
      passives[#passives + 1] = p.name
      new[#new + 1] = p.name
    end
  end
  if not self.tradeQuiet and self.Print then
    if #packs > 0 then self:Print("Deepdelve: your cat can now pack " .. listText(packs) .. " in its Dive Kit.", true) end
    if #passives > 0 then
      self:Print("Deepdelve: your cat now has " .. listText(passives) .. " on every dive, with no kit slot needed.", true)
    end
  end
  return new
end

---------------------------------------------------------------- the loadout (upgrades, the Mining bonus, the kit)
-- Ore Sense's extra cells for a Mining cat (Prospector's Eye) at Mining 150 and 300
function TCF:DeepdelveSenseBonus()
  if self:MainProf() ~= "mining" then return 0 end
  local sk = skill(self, "mining")
  return (sk >= N.SENSE_SKILL[2] and 2) or (sk >= N.SENSE_SKILL[1] and 1) or 0
end
-- what the kit does to the lantern: Lantern Wicks and Blackmouth Lantern Oil
function DD.KitOilMult(kit)
  if type(kit) ~= "table" then return 1 end
  return 1 + num(kit.wick, 0) + (kit.blackmouth and N.BLACKMOUTH or 0)
end
table.insert(DD.LOADOUT_HOOKS, function(self, st, lo, kit)
  local up = st.up
  lo.bombs = up.powder or 0
  lo.bombR = (up.powder or 0) >= N.BOMB_BIG and 2 or 1
  lo.sense = up.sense or 0
  lo.gauge = up.gauge or 0
  local mining = self:MainProf() == "mining"
  if mining then
    lo.oreMult = N.MINING_ORE
    local tl = self.ToolLevel and (tonumber(self:ToolLevel("mining")) or 0) or 0
    lo.power = lo.power * (1 + min(N.MINING_PICK_MAX, N.MINING_PICK * tl))
    lo.senseBonus = self:DeepdelveSenseBonus()
  end
  -- a rare node: none once the day's 2 finds are in; sure once pity is due
  if self:PGRareLeft("dd") > 0 then
    lo.rareChance = N.RARE_CHANCE * (mining and N.MINING_RARE or 1)
    local pity, target = self:PGPity("dd")
    lo.rareSure = target > 0 and pity + 1 >= target
  end
  if type(kit) ~= "table" then return end
  lo.kit = kit
  if kit.rope then
    lo.rope = true
    lo.ladders = lo.ladders + N.ROPE_LADDERS + (kit.ropeMore and N.ROPE_MORE or 0)
  end
  lo.oil = lo.oil * DD.KitOilMult(kit)
  if kit.elixir then lo.paws = min(N.PAWS_MAX, lo.paws + 1) end
end)

-- a cat's dive spends the start-of-dive consumables at once, the rest as they are used
table.insert(DD.START_HOOKS, function(self, d, st, class)
  d.onUse = function(dive, key, n) TCF:DeepdelveSpend(dive.class, key, n) end
  d.stockOf = function(dive, key) return TCF:DeepdelveStock(dive.class, key) end
  local kit = d.lo.kit
  if kit.blackmouth then d:Spend("blackmouth", 1) end
  if kit.elixir then d:Spend(kit.elixir, 1) end
  self:DeepdelveNewTools()
end)

---------------------------------------------------------------- rare nodes
-- one node a rare-bearing open biome at or below the start (d.rarePlans, top to bottom; d.rarePlan is
-- the first), each with its tier rolled among the finds its own depth allows (60 / 30 / 10)
local function planRare(d)
  local lo = d.lo
  if lo.rareChance <= 0 then return end
  local rng = PG.NewRNG(PG.Hash(d.seed, "rare"))
  if not lo.rareSure and rng:Next() >= lo.rareChance then return end
  local sb = (lo.start >= DD.LIFT_FIRST and lo.start <= DD.LIFT_LAST) and lo.start or 1
  local plans = {}
  for b = max(N.RARE_BIOME, sb), DD.LAST_OPEN do
    local bio = DD.BIOMES[b]
    if bio and not bio.chamber then
      local br = PG.NewRNG(PG.Hash(d.seed, "rare", b))
      local list, total = {}, 0
      for _, nd in ipairs(DD.RARE_NODES) do
        if b >= nd.from then list[#list + 1] = nd; total = total + nd.w end
      end
      if total > 0 then
        local x, pick = br:Next() * total, list[#list]
        for _, nd in ipairs(list) do
          x = x - nd.w
          if x < 0 then pick = nd; break end
        end
        local top = bio.top + ((b == sb and sb > 1) and 4 or 2)
        local bot = min(bio.bottom - 1, top + 24)
        plans[#plans + 1] = { r = br:Int(top, bot), c = br:Int(2, W - 2), id = pick.id, biome = b }
      end
    end
  end
  if #plans == 0 then return end
  d.rarePlans, d.rarePlan = plans, plans[1]
end
-- laid on plain rock in its row (the nearest to the planned column) when that chunk is made; none once
-- the dive's find is dug
table.insert(DD.GEN_HOOKS, function(d, k, r0, r1)
  if not d.rarePlans or d.rareDug then return end
  for _, p in ipairs(d.rarePlans) do
    if p.r >= r0 and p.r <= r1 and not p.placed then
      for off = 0, W do
        if p.placed then break end
        for side = 1, (off == 0) and 1 or 2 do
          local c = (side == 1) and p.c + off or p.c - off
          if c >= 1 and c < W then
            local i = idx(p.r, c)
            local def = BLOCKS[d.cell[i]]
            if not (d.fixed and d.fixed[i]) and def and def.kind == "rock" and not def.loose and not def.sealed and not def.hazard and not def.worm then
              p.was = d.cell[i]
              d.cell[i] = p.id
              p.c, p.placed = c, true
              break
            end
          end
        end
      end
    end
  end
end)
-- the dive's one find: the other nodes crumble back into the rock they were laid on
function Dive:FoundRare(def, r, c)
  self.finds = self.finds or {}
  if self.rareDug then return end
  self.rareDug = true
  self.finds[#self.finds + 1] = def.find
  for _, p in ipairs(self.rarePlans or {}) do
    if p.placed and not (p.r == r and p.c == c) and p.was and self.cell[idx(p.r, p.c)] == p.id then
      self.cell[idx(p.r, p.c)] = p.was
      self.wver = self.wver + 1
    end
  end
  self:Emit("rare", { r = r, c = c, block = def.id, find = def.find })
end

---------------------------------------------------------------- a new dive
table.insert(DD.INIT_HOOKS, function(d)
  local lo, kit = d.lo, d.lo.kit
  d.bombs, d.fuses, d.lamps, d.blips = lo.bombs, {}, {}, {}
  d.senseT = 0.5
  d.lunchT, d.hookN, d.hookAt, d.fishN, d.hookGlim = 0, 0, -99, 0, 0
  d.kitLeft = { lamp = floor(num(kit.lamp, 0)), bandage = kit.bandage and floor(num(kit.bandage.n, 0)) or 0,
                lunch = type(kit.lunch) == "table" and #kit.lunch or 0 }
  d.used, d.fish, d.finds = {}, {}, {}
  planRare(d)
end)

function Dive:Spend(key, n)
  if not key then return end
  self.used[key] = (self.used[key] or 0) + (n or 1)
  if self.onUse then self.onUse(self, key, n or 1) end
end

---------------------------------------------------------------- using the kit
-- arms the lamp or a bomb: the next click on the mine places it (again: disarm)
function Dive:Arm(tool)
  if self.done then return nil end
  if self.tool == tool or tool == nil then self.tool = nil
  elseif tool == "lamp" and self.kitLeft.lamp > 0 then self.tool = "lamp"
  elseif tool == "bomb" and self.bombs > 0 then self.tool = "bomb"
  elseif tool == "hook" and self.lo.kit.hook and self.hookN < N.HOOK_PULLS then self.tool = "hook"
  else self:Emit("kitEmpty", { tool = tool }); return nil end
  self:Emit("arm", { tool = self.tool })
  return self.tool
end

-- the Bag still holds n of key (a dive's stock is counted when it is packed and taken when used, so
-- what was sold or spent since then is gone from the kit too)
function Dive:Stocked(key, n)
  if not self.stockOf then return true end
  return (tonumber(self.stockOf(self, key)) or 0) >= (n or 1)
end

function Dive:UseKit(kind, r, c)
  if self.done or self.paused or self.intro > 0 then return false end
  local kit, left = self.lo.kit, self.kitLeft
  if kind == "bandage" then
    local b = kit.bandage
    if b and left.bandage > 0 and not self:Stocked(b.key, b.per) then left.bandage = 0 end
    if not b or left.bandage <= 0 then self:Emit("kitEmpty", { tool = kind }); return false end
    if self.paws >= self.pawsMax then self:Emit("kitFull", { tool = kind }); return false end
    left.bandage = left.bandage - 1
    self.paws = min(self.pawsMax, self.paws + (b.heal or 1))
    self:Spend(b.key, b.per)
    self:Emit("bandage", { paws = self.paws, heal = b.heal or 1 })
    return true
  elseif kind == "lunch" then
    local list = kit.lunch
    if type(list) == "table" and left.lunch > 0 and not self:Stocked(list[#list - left.lunch + 1], 1) then left.lunch = 0 end
    if type(list) ~= "table" or left.lunch <= 0 then self:Emit("kitEmpty", { tool = kind }); return false end
    local key = list[#list - left.lunch + 1]
    left.lunch = left.lunch - 1
    local add = DD.FishDish(key) and N.LUNCH_FISH or N.LUNCH_OIL
    self.oil = self.oil + add
    if self.oil > self.oilMax then self.oilMax = self.oil end
    self.lunchT = N.LUNCH_T
    self:Spend(key, 1)
    self:Emit("lunch", { key = key, oil = add })
    return true
  elseif kind == "lamp" then
    if left.lamp > 0 and not self:Stocked("ghostshroom", 1) then left.lamp = 0 end
    if left.lamp <= 0 then self:Emit("kitEmpty", { tool = kind }); return false end
    r, c = floor(num(r, -1)), floor(num(c, -1))
    if r < 1 or r >= ROWS or c < 1 or c >= W or self:Cell(r, c) ~= AIR or self:LightAt(r, c) ~= "lit" then
      self:Emit("noLamp", { r = r, c = c }); return false
    end
    for _, lp in ipairs(self.lamps) do if lp.r == r and lp.c == c then self:Emit("noLamp", { r = r, c = c }); return false end end
    left.lamp = left.lamp - 1
    self.lamps[#self.lamps + 1] = { r = r, c = c }
    self:Spend("ghostshroom", 1)
    self:LampSee(r, c)
    self.wver = self.wver + 1
    self:Emit("lamp", { r = r, c = c, left = left.lamp })
    return true
  elseif kind == "bomb" then
    if self.bombs <= 0 then self:Emit("kitEmpty", { tool = kind }); return false end
    r, c = floor(num(r, -1)), floor(num(c, -1))
    local cat = self.cat
    if r < 1 or r >= ROWS or c < 1 or c >= W or max(abs(r - cat.r), abs(c - cat.c)) > N.BOMB_REACH then
      self:Emit("noBomb", { r = r, c = c }); return false
    end
    for _, f in ipairs(self.fuses) do if f.r == r and f.c == c then return false end end
    self.bombs = self.bombs - 1
    self.fuses[#self.fuses + 1] = { r = r, c = c, t = N.BOMB_FUSE }
    self:Emit("bomb", { r = r, c = c, fuse = N.BOMB_FUSE, left = self.bombs })
    return true
  elseif kind == "hook" then
    local ok, why = self:Cast(floor(num(r, -1)), floor(num(c, -1)))
    if not ok then self:Emit("noCast", { why = why }) end
    return ok
  end
  return false
end

-- a Field Bandage on "auto" saves the cat from a knockout (Dive:Hurt asks first)
function Dive:SaveFromKO()
  local b = self.lo.kit.bandage
  if not b or not b.auto or self.kitLeft.bandage <= 0 then return false end
  if not self:Stocked(b.key, b.per) then self.kitLeft.bandage = 0; return false end
  self.kitLeft.bandage = self.kitLeft.bandage - 1
  self.paws = min(self.pawsMax, b.heal or 1)
  self:Spend(b.key, b.per)
  self:Emit("bandage", { paws = self.paws, heal = b.heal or 1, auto = true })
  return true
end

-- the Fishing Hook: a cast into water near the cat (armed from its kit button, so a click into a
-- flooded tunnel still walks or digs). false and why: "none", "wait", "dry" or "far"
function Dive:Cast(r, c)
  if not self.lo.kit.hook or self.hookN >= N.HOOK_PULLS then return false, "none" end
  if self.t - self.hookAt < N.HOOK_GAP then return false, "wait" end
  if r < 0 or r >= ROWS or c < 0 or c >= W then return false, "dry" end
  local l = self.liq and self.liq[idx(r, c)]
  if not (l and l.k == "water") then return false, "dry" end
  local cat = self.cat
  if max(abs(r - cat.r), abs(c - cat.c)) > N.HOOK_REACH then return false, "far" end
  self.hookN, self.hookAt = self.hookN + 1, self.t
  local rng = PG.NewRNG(PG.Hash(self.seed, "hook", self.hookN))
  local b = DD.BiomeIndex(r)
  -- a fish while the account's day has some left, else Glimmer (an event's, so it stays out of the
  -- haul's base and the drill rate)
  if rng:Next() < 0.5 and self.fishN < floor(num(self.lo.kit.hookFish, 0)) then
    local fish = DD.HOOK_FISH[b] or "smallfish"
    self.fish[fish] = (self.fish[fish] or 0) + 1
    self.fishN = self.fishN + 1
    self:Emit("hook", { r = r, c = c, fish = fish })
  else
    local g = N.HOOK_GLIM * DD.BiomeValue(b)
    self.box.events = (self.box.events or 0) + g
    self.hookGlim = (self.hookGlim or 0) + g
    self:Emit("hook", { r = r, c = c, glim = g })
  end
  return true
end

local click = Dive.Click
function Dive:Click(c, r, held, queued)
  if not queued and not self.done and not self.paused and self.intro <= 0 then
    local cc, rr = floor(num(c, -1)), floor(num(r, -1))
    if self.tool then
      local tool = self.tool
      self.tool = nil
      self.holding = false
      return self:UseKit(tool, rr, cc)
    end
  end
  return click(self, c, r, held, queued)
end

---------------------------------------------------------------- light: lamps; swings: lunch; ladders: rope
function Dive:LampSee(r, c)
  local R = N.LAMP_R
  for rr = max(0, r - R), min(ROWS - 1, r + R) do
    for cc = max(0, c - R), min(W - 1, c + R) do
      if (rr - r) ^ 2 + (cc - c) ^ 2 <= R * R then self.seen[idx(rr, cc)] = true end
    end
  end
end
function Dive:LampAt(r, c)
  local R2 = N.LAMP_R * N.LAMP_R
  for _, lp in ipairs(self.lamps) do
    local dr, dc = r - lp.r, c - lp.c
    if dr * dr + dc * dc <= R2 then return true end
  end
  return false
end
local lightAt = Dive.LightAt
function Dive:LightAt(r, c)
  local l = lightAt(self, r, c)
  if l ~= "lit" and self.lamps and #self.lamps > 0 and self:LampAt(r, c) then return "lit" end
  return l
end

local swing = Dive.Swing
function Dive:Swing()
  local s = swing(self)
  if (self.lunchT or 0) > 0 then s = s / N.LUNCH_SWING end
  return s
end

-- a rope ladder is 2 cells tall: the cell above the new one gets a rung too
local climb = Dive.Climb
function Dive:Climb(r, c)
  local had, before = self.ladder[idx(r, c)], self.ladders
  local ok = climb(self, r, c)
  if ok and self.lo.rope and not had and self.ladders < before and r - 1 >= 1 then
    local i2 = idx(r - 1, c)
    if not self.ladder[i2] and self:Open(r - 1, c) then
      self.ladder[i2] = true
      self:Emit("ladder", { r = r - 1, c = c, left = self.ladders, rope = true })
    end
  end
  return ok
end

---------------------------------------------------------------- the Gnomish Depth Gauge
-- hazard tells and loose rock show this far: the light, plus a cell a level
function Dive:TellAt(r, c)
  local g = self.lo.gauge
  if g <= 0 then return false end
  local dr, dc = r - self.cat.r, c - self.cat.c
  return sqrt(dr * dr + dc * dc) <= self:LightRadius() + g
end
local describe = Dive.Describe
function Dive:Describe(r, c)
  if self.lo.gauge > 0 and r >= 0 and r < ROWS and c >= 0 and c < W and self:LightAt(r, c) ~= "lit" and self:TellAt(r, c) then
    local def = BLOCKS[self:Cell(r, c)]
    if def and def.kind == "rock" and (def.hazard or def.loose) and not (self.MobIn and self:MobIn(r, c)) then
      local line = "Depth Gauge: " .. def.name
      if def.loose then line = line .. ". Loose, it falls when the cell under it opens." end
      if def.tell then line = line .. ". " .. def.tell .. "." end
      return line
    end
  end
  return describe(self, r, c)
end

---------------------------------------------------------------- Ore Sense
function Dive:Sense()
  local L = self.lo.sense
  if L <= 0 then return 0 end
  local lr = self:LightRadius()
  local R = lr + 1 + L + self.lo.senseBonus
  local cr, cc = self.cat.r, self.cat.c
  local list = self.blips
  for k = #list, 1, -1 do list[k] = nil end
  for r = max(1, floor(cr - R)), min(ROWS - 1, ceil(cr + R)) do
    for c = 1, W - 1 do
      local dr, dc = r - cr, c - cc
      local dist = sqrt(dr * dr + dc * dc)
      if dist > lr and dist <= R then
        local def = BLOCKS[self:Cell(r, c)]
        -- (M5) geodes from L3 with the gems, relics from L6 with the rare nodes
        local rare = def and (def.find or def.kind == "relic")
        if def and (def.kind == "ore" or ((def.kind == "gem" or def.kind == "geode" or def.kind == "relic")
            and ((rare and L >= N.SENSE_RARE) or (not rare and L >= N.SENSE_GEMS)))) then
          list[#list + 1] = { r = r, c = c, id = def.id, dist = dist, rare = rare and true or nil }
        end
      end
    end
  end
  table.sort(list, function(a, b) if a.dist ~= b.dist then return a.dist < b.dist end return a.r * W + a.c < b.r * W + b.c end)
  for k = #list, N.SENSE_MAX + 1, -1 do list[k] = nil end
  self.blipAt = self.t
  self:Emit("sense", { n = #list })
  return #list
end

---------------------------------------------------------------- the kit's clock (after the mine's own)
local ULD_TOP = DD.BIOME_BY_KEY and DD.BIOME_BY_KEY.uldaman and DD.BIOME_BY_KEY.uldaman.top
local world = Dive.World
function Dive:World(dt)
  if world then world(self, dt) end
  if self.done then return end
  -- the speed-run line: a dive from the surface reaching Uldaman
  if not self.uldT and self.startRow == 0 and ULD_TOP and self.deep >= ULD_TOP then
    self.uldT = self.t
    self:Emit("uldaman", { t = self.t })
  end
  if self.lunchT > 0 then self.lunchT = max(0, self.lunchT - dt) end
  local fuses = self.fuses
  local k = 1
  while k <= #fuses do
    local f = fuses[k]
    f.t = f.t - dt
    if f.t <= 0 then
      table.remove(fuses, k)
      self:Blast(f.r, f.c, self.lo.bombR, "bomb")
      if self.done then return end
    else k = k + 1 end
  end
  if self.lo.sense > 0 then
    self.senseT = self.senseT - dt
    if self.senseT <= 0 then self.senseT = N.SENSE_EVERY; self:Sense() end
  end
end

---------------------------------------------------------------- what a dive brings home
local result = Dive.Result
function Dive:Result()
  local res = result(self)
  local finds, fish, used = {}, {}, {}
  for i, f in ipairs(self.finds or {}) do finds[i] = f end
  for k, n in pairs(self.fish or {}) do fish[k] = n end
  for k, n in pairs(self.used or {}) do used[k] = n end
  res.finds, res.fish, res.used = finds, fish, used
  res.hookGlim = self.hookGlim or 0
  res.rareBiome = self.rarePlan and self.rarePlan.biome or nil
  res.uldT = self.uldT
  return res
end
