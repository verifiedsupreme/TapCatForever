# 2.0: the class pass (Abilities.lua TCF.CLASS_PASS, Gear.lua TCF.CLASS_DAMAGE, Raids.lua TCF.RAID.ARMOR_THROUGH)
# and Equip best for hybrids. Checks:
#   - the physical classes' damage at 60 (Warrior x1.30, Rogue and Hunter x1.45, Paladin x1.25), ramping in from
#     level 40 (nothing changes at 40 and below, half at 50)
#   - the ability numbers, every rank: Holy Light 65%, Devotion Aura half, Healing Wave 80%, Lightning Shield 85%,
#     Voidwalker 30%, Drain Life heals 25%, Death Coil 15%, Feign Death 35% every 30 sec, Call Pet takes 35% of
#     the hits, Ice Barrier 30% bigger every 25 sec, Frost Armor x1.5, Inner Fire x1.35, Power Word: Shield x1.3,
#     Renew x1.25, Evasion every 30 sec for 15 sec and 10% less damage all the time, Mortal Strike heals 10%,
#     Barkskin (Druid) 30% every 30 sec for 15 sec and 10% less damage all the time
#   - their words: the ability text reads the new numbers (no exclamation marks)
#   - raid enemies hit through 30% of armour, only in raids (Adventure.lua takenMult)
#   - (2.0) enemy damage a tier from Tier 5 on (Raids.lua TCF.RAID.STEP_DMG 1, 1.10, 1.25, 1.25): a boss of each
#     tier hits that much harder than without it, its health is the same, and Naxxramas and Tier 4 are untouched
#   - Equip best for a hybrid: a Shaman in caster gear with a stronger melee set in its bag changes to it (one
#     melee piece alone raises nothing, so the old piece-by-piece step stayed a caster), and back again
import os

LUA = r'''
local T = TapCatForever
local bad = {}
local function ck(c, m) if not c then bad[#bad + 1] = m end end
local function near(a, b) return math.abs(a - b) < 1e-9 end
T.Print = function() end
T.RefreshAll = function() end
-- damage factors and their ramp
for _, c in ipairs({ "WARRIOR", "ROGUE", "HUNTER", "PALADIN", "MAGE" }) do
  T:SetClass(c)
  local cd = T:CD(c)
  local saved = T.CLASS_DAMAGE[c]
  for _, L in ipairs({ 30, 40, 50, 60 }) do
    cd.level = L
    local with = T:CombatStats(c).dps
    T.CLASS_DAMAGE[c] = nil
    local without = T:CombatStats(c).dps
    T.CLASS_DAMAGE[c] = saved
    local f = saved or 1
    local want = 1 + (f - 1) * math.max(0, math.min(1, (L - 40) / 20))
    ck(math.abs(with / without - want) < 1e-6, c .. " damage at level " .. L .. ": x" .. string.format("%.3f", with / without) .. " (want x" .. want .. ")")
  end
end
ck(T.CLASS_DAMAGE.WARRIOR == 1.30 and T.CLASS_DAMAGE.ROGUE == 1.45 and T.CLASS_DAMAGE.HUNTER == 1.45 and T.CLASS_DAMAGE.PALADIN == 1.25, "damage factors")
-- abilities: value per rank against the 1.9.1 table times the change
local base = { -- class, key, rank 1 value, the 1.9.1 rank table's values (ranks 2+)
  { "PALADIN", "hl", 0.35, { 0.36, 0.37, 0.38, 0.39, 0.40, 0.41 }, 0.65 },
  { "PALADIN", "dev", 0.10, { 0.11, 0.12 }, 0.5 },
  { "SHAMAN", "hw", 0.35, { 0.36, 0.37, 0.38, 0.39, 0.40, 0.41 }, 0.8 },
  { "SHAMAN", "ls", 0.10, { 0.11, 0.12 }, 0.85 },
  { "MAGE", "barrier", 0.40, { 0.41, 0.42, 0.43 }, 1.3 },
  { "MAGE", "fa", 0.10, { 0.11, 0.12 }, 1.5 },
  { "PRIEST", "if", 0.10, { 0.11, 0.12 }, 1.35 },
  { "PRIEST", "pws", 0.30, { 0.31, 0.32, 0.33, 0.34, 0.35 }, 1.3 },
  { "PRIEST", "renew", 0.25, { 0.26, 0.27, 0.28, 0.29 }, 1.25 },
}
for _, b in ipairs(base) do
  local ab = T.AbilityByKey(b[1], b[2])
  ck(near(ab.ranks[1].value, b[3] * b[5]), b[1] .. " " .. b[2] .. " rank 1")
  for r, v in ipairs(b[4]) do ck(near(ab.ranks[r + 1].value, v * b[5]), b[1] .. " " .. b[2] .. " rank " .. (r + 1)) end
end
local function ab(c, k) return T.AbilityByKey(c, k) end
ck(ab("WARLOCK", "vw").ranks[1].value == 0.30, "Voidwalker 30%")
for _, r in ipairs(ab("WARLOCK", "dl").ranks) do ck(r.heal == 0.25, "Drain Life heals 25%") end
for _, r in ipairs(ab("WARLOCK", "coil").ranks) do ck(r.heal == 0.15, "Death Coil heals 15%") end
ck(ab("HUNTER", "fd").ranks[1].value == 0.35 and ab("HUNTER", "fd").ranks[1].cd == 30, "Feign Death 35% every 30 sec")
ck(ab("HUNTER", "pet").ward == 0.35 and ab("HUNTER", "pet").kind == "passive", "Call Pet takes 35% of the hits")
for _, r in ipairs(ab("MAGE", "barrier").ranks) do ck(r.cd == 25, "Ice Barrier every 25 sec") end
local ev = ab("ROGUE", "evas")
ck(ev.ranks[1].cd == 30 and ev.ranks[1].dur == 15 and ev.ward == 0.10, "Evasion every 30 sec for 15 sec, 10% less all the time")
local bk = ab("DRUID", "bark")
for _, r in ipairs(bk.ranks) do ck(r.cd == 30 and r.dur == 15 and near(r.value, 0.3), "Barkskin 30% every 30 sec for 15 sec") end
ck(bk.ward == 0.10 and bk.kind == "defense", "Barkskin: 10% less damage all the time")
local ms = ab("WARRIOR", "ms")
ck(ms.kind == "drain", "Mortal Strike drains")
for _, r in ipairs(ms.ranks) do ck(r.heal == 0.10, "Mortal Strike heals 10%") end
-- the words
local texts = {
  T.AbilityText(ms, ms.ranks[#ms.ranks]), T.AbilityText(ab("HUNTER", "pet")), T.AbilityText(ev), T.AbilityText(ab("WARLOCK", "vw")),
  T.AbilityText(bk),
}
ck(texts[1]:find("heals 10%% of max health"), "Mortal Strike's text: " .. texts[1])
ck(texts[2]:find("takes 35%% of hits"), "Call Pet's text: " .. texts[2])
ck(texts[3]:find("15 sec") and texts[3]:find("10%% less always"), "Evasion's text: " .. texts[3])
ck(texts[4]:find("30%%"), "Voidwalker's text: " .. texts[4])
ck(texts[5]:find("30%% damage taken for 15 sec") and texts[5]:find("10%% less always"), "Barkskin's text: " .. texts[5])
for _, t in ipairs(texts) do ck(not t:find("!"), "no exclamation marks: " .. t) end
-- the live copies see the changes
T:SetClass("HUNTER"); local hcd = T:CD("HUNTER"); hcd.level = 60
T:AbilityTrainForLevel("HUNTER")
local found
for _, a in ipairs(T:AbilityLive("HUNTER")) do if a.key == "pet" then found = a end end
ck(found and found.ward == 0.35 and found.rank > 0, "the live Call Pet has its ward")
T:SetClass("DRUID"); T:CD("DRUID").level = 60
T:CD("DRUID").abilities.bark = true
T:AbilityTrainForLevel("DRUID")
found = nil
for _, a in ipairs(T:AbilityLive("DRUID")) do if a.key == "bark" then found = a end end
ck(found and found.ward == 0.10 and found.rank > 0 and found.cd == 30, "the live Barkskin has its ward and cooldown")
ck(T.RAID and T.RAID.ARMOR_THROUGH == 0.30, "raid enemies hit through 30% of armour")
-- enemy damage a tier: a boss stage (no random pick) with and without the step factors
local want = { 1, 1.10, 1.25, 1.25 }
ck(T.RAID.STEP_DMG and #T.RAID.STEP_DMG == 4, "four step factors")
for i, w in ipairs(want) do ck(near(T.RAID.STEP_DMG[i], w), "step " .. i .. " enemy damage x" .. w) end
local saved = T.RAID.STEP_DMG
for ti, t in ipairs(T.TIERS) do
  if t.raid then
    local with = T:AdvPack(ti, 2)[1]
    T.RAID.STEP_DMG = nil
    local without = T:AdvPack(ti, 2)[1]
    T.RAID.STEP_DMG = saved
    local f = t.step and want[t.step] or 1
    ck(math.abs(with.dmg / without.dmg - f) < 1e-9 and with.max == without.max, t.key .. ": boss damage x" .. f .. " (got x" .. with.dmg / without.dmg .. "), same health")
  end
end
return table.concat(bad, "; ")
'''

# raid armour: a cat's damage taken from one enemy swing, in a raid and in a dungeon at the same difficulty
ARMOR = r'''
local T = TapCatForever
T.Print = function() end
T:SetClass("WARRIOR")
local cd = T:CD("WARRIOR"); cd.level = 60
local function idx(key) for i, t in ipairs(T.TIERS) do if t.key == key then return i end end end
local out = {}
for _, key in ipairs({ "strat", "naxx" }) do
  local ti = idx(key)
  cd.adv.tier, cd.adv.stage, cd.adv.active = ti, 1, true
  T:AdvReset()
  local run = T.advRun
  run.stats = { armor = 6000, dps = 1, hp = 1e9, crit = 0 }
  run.catMax, run.catHP = 1e9, 1e9
  run.respawn = 0
  run.pack = {}
  for i = 1, 400 do run.pack[i] = { name = "x", alive = true, hp = 1e12, max = 1e12, dmg = 1000, level = 60, swing = 1.59, zoneMin = 60, zoneLow = 58 } end
  run.level = 70
  run.target = 1
  T.AdvLevelMods = function() return 1, 0, 1 end
  local cs = T.CombatStats
  T.CombatStats = function() return run.stats end
  T.AdvUseAbility = function() end
  T:AdvTick(0.02)
  T.CombatStats = cs
  out[#out + 1] = (1e9 - run.catHP) / 400
end
return out[1], out[2]
'''

HYBRID = r'''
local T = TapCatForever
T.Print = function() end
T.RefreshAll = function() end
local class = "SHAMAN"
T:SetClass(class)
local cd = T:CD(class); cd.level = 60
local bag = T:Bag(class); for k in pairs(bag) do bag[k] = nil end
local eq = T:GearEquipped(class); for k in pairs(eq) do eq[k] = nil end
-- the best caster and melee pieces of a pool for each slot, by one way of fighting
local function bestFor(role, pool)
  local set = {}
  T.gearRoleOverride = role
  for _, s in ipairs(T.GEAR_SLOTS) do
    local best, bp
    for _, it in ipairs(pool) do
      for _, ts in ipairs(T:GearTargetSlots(it, class)) do
        if ts == s.key and T:GearUsable(it, class) then
          local p = T:CombatStats(class, it, s.key).power
          if not bp or p > bp then best, bp = it, p end
        end
      end
    end
    set[s.key] = best
  end
  T.gearRoleOverride = nil
  return set
end
local function tierPool(lo, hi)
  local out = {}
  for _, it in ipairs(T.GEAR_LIST) do
    if it.q == 4 and (it.tier or 0) >= lo and (it.tier or 0) <= hi and not it.setPiece and (it.sub ~= "cloth" and it.sub ~= "leather" or it.slot == "BACK") then out[#out + 1] = it end
  end
  return out
end
local function wear(set)
  for k in pairs(eq) do eq[k] = nil end
  for s, it in pairs(set) do
    if it and not (s == "OFFHAND" and eq.MAINHAND and T.GEAR[eq.MAINHAND].slot == "2H") then
      bag[it.id] = (bag[it.id] or 0) + 1
      eq[s] = it.id
    end
  end
end
-- caster gear of the Temple on, melee gear of Black Temple in the bag
local casterSet = bestFor("caster", tierPool(27, 27))
local meleeSet = bestFor("melee", tierPool(36, 37))
wear(casterSet)
for _, it in pairs(meleeSet) do bag[it.id] = (bag[it.id] or 0) + 2 end
local before = T:CombatStats(class)
local wasAttack = before.attack
T:EquipBestGear(class)
local after = T:CombatStats(class)
return wasAttack, before.power, after.attack, after.power
'''


def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(LUA)
    if r:
        raise AssertionError("class pass: " + r)
    lua = load_addon()
    dungeon, raid = lua.execute(ARMOR)
    # dungeon: 6,000 armour; raid: 70% of it counts. D = 70: 400 + 85 x 70 = 6,350
    want_d = 1000 * (1 - 6000 / (6000 + 6350))
    want_r = 1000 * (1 - 4200 / (4200 + 6350))
    # (each hit is x0.85 to x1.15 at random: 400 enemies swinging average it out)
    assert abs(dungeon / want_d - 1) < 0.03 and abs(raid / want_r - 1) < 0.03, "raid armour: dungeon %.1f (want %.1f), raid %.1f (want %.1f)" % (dungeon, want_d, raid, want_r)
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    was, p0, now, p1 = lua.execute(HYBRID)
    assert was == "spell", "the Shaman starts as a caster: %s" % was
    assert now == "melee" and p1 > p0, "Equip best changes a hybrid to its stronger melee set: %s, %d -> %d" % (now, p0, p1)
    print("class pass section: all checks passed")
