# 2.0: the raids past Naxxramas, the data (RaidData.lua from tools/make_raid_gear.py). Checks:
#   - the ladder: Tier 4 to Tier 6.5, enemy levels 80, 83, 85, 88 (+2 and +3 in turn from Naxxramas's 78), item
#     levels 100, 108, 116, 124, stat budget x1.26 a tier over the top of Naxxramas's loot
#   - the zones: appended after Naxxramas (tier 29 on, so stage codes keep their meaning), 10 zones for the 8
#     raids (Karazhan and Black Temple in two wings), 45 bosses, at most 6 a zone, every boss and trash display
#     in ModelBoundsData.lua (the fitter's fallback sizes), art and lore pictures, level 60
#   - the loot: every boss has some; every piece is Epic, item level of its tier, required level 60, a real
#     slot and type, stats that parse; armour pieces have armour, weapons damage; percent stats at
#     Naxxramas's amounts; the stat budget of a tier's pieces about x1.26 a tier over Naxxramas's (medians,
#     casters and fighters apart); no id shared with GearData.lua's items
#   - tier tokens: each token's group, slot and tier; for every class in its group it becomes a real set piece
#     of that class and slot, made for it, at the token's tier; for a class outside the group nothing
#   - tier sets: every member is a set piece (boss -1, only from tokens), the sets are indexed (TCF.SET_OF),
#     their bonuses are text with no unread tokens ($), and wearing them works in TCF:CombatStats
#   - player text: names and bonus lines with no exclamation marks or long dashes
#   - the generator is kept in tools/ (tools/make_raid_gear.py) so it can be re-run for a later expansion
import os, re

LUA = r'''
local T = TapCatForever
local bad = {}
local function ck(c, m) if not c then bad[#bad + 1] = m end end
local L = T.RAID_LADDER
ck(L and #L == 4, "ladder has 4 tiers")
local want = { { 80, 100 }, { 83, 108 }, { 85, 116 }, { 88, 124 } }
for i, w in ipairs(want) do
  ck(L[i].diff == w[1], "tier " .. i .. " enemy level " .. tostring(L[i].diff))
  ck(L[i].ilvl == w[2], "tier " .. i .. " item level " .. tostring(L[i].ilvl))
  ck(math.abs(L[i].budget - 1.26 ^ i) < 0.001, "tier " .. i .. " budget")
end
local naxx
for i, t in ipairs(T.TIERS) do if t.key == "naxx" then naxx = i end end
ck(naxx == 28, "Naxxramas is tier 28")
local zones, bosses, keys = 0, 0, {}
for ti = naxx + 1, #T.TIERS do
  local t = T.TIERS[ti]
  zones = zones + 1
  bosses = bosses + #t.bosses
  keys[t.key] = true
  ck(t.raid and t.step and t.step >= 1 and t.step <= 4, t.key .. " is a raid with a step")
  ck(t.diff == L[t.step].diff and t.ilvl == L[t.step].ilvl, t.key .. " takes its tier's numbers")
  ck(#t.bosses >= 1 and #t.bosses <= 6, t.key .. " has 1 to 6 bosses")
  ck(t.min == 60 and t.max == 60, t.key .. " is level 60")
  ck(type(t.art) == "number" and t.art > 0 and type(t.lore) == "number", t.key .. " art")
  ck(#t.mobs >= 3, t.key .. " has trash")
  for _, b in ipairs(t.bosses) do ck(T.MODEL_BOUNDS[b[2]], "boss display " .. b[1] .. " " .. b[2] .. " in ModelBoundsData") end
  for _, m in ipairs(t.mobs) do ck(T.MODEL_BOUNDS[m[2]], "trash display " .. m[1] .. " " .. m[2] .. " in ModelBoundsData") end
  -- every boss drops something for somebody
  for bi = 1, #t.bosses do
    local n = #(T.BOSS_LOOT[ti] and T.BOSS_LOOT[ti][bi] or {})
    local tok = #(T.RAID_BOSS_TOKENS[ti] and T.RAID_BOSS_TOKENS[ti][bi] or {})
    ck(n + tok > 0, t.bosses[bi][1] .. " drops nothing")
  end
  ck(T.TierStep(ti) == t.step, "TierStep")
end
ck(zones == 10, "10 zones, got " .. zones)
ck(bosses == 45, "45 bosses, got " .. bosses)
for _, k in ipairs({ "kara1", "kara2", "gruul", "mag", "ssc", "tk", "hyjal", "bt1", "bt2", "swp" }) do ck(keys[k], "zone " .. k) end
ck(T.IsRaidLastZone(T.TIERS[naxx + 2]) and not T.IsRaidLastZone(T.TIERS[naxx + 1]), "Karazhan's last wing is its last zone")
ck(T.IsRaidLastZone(T.TIERS[naxx]), "Naxxramas is its own last zone")
-- items
local SLOTS = { HEAD=1, NECK=1, SHOULDER=1, BACK=1, CHEST=1, WRIST=1, WAIST=1, HANDS=1, LEGS=1, FEET=1, FINGER=1, TRINKET=1, ["1H"]=1, ["2H"]=1, MH=1, OH=1, HOLD=1, RANGED=1 }
local n, pieces = 0, 0
for _, it in ipairs(T.GEAR_LIST) do
  if it.raidGear then
    n = n + 1
    local s = T.GearStats(it)
    ck(it.q == 4, it.name .. " is Epic")
    ck(it.req == 60, it.name .. " needs level 60")
    ck(SLOTS[it.slot], it.name .. " slot " .. tostring(it.slot))
    ck(not it.retired, it.name .. " isn't retired")
    if it.setPiece then
      pieces = pieces + 1
      ck(it.cls and not it.cls:find(","), it.name .. " is made for one class")
    else
      local t = T.TIERS[it.tier]
      ck(t and t.step and it.ilvl == t.ilvl and it.raidStep == t.step, it.name .. " item level of its tier")
    end
    local armour = ({ cloth = 1, leather = 1, mail = 1, plate = 1, shield = 1 })[it.sub]
    if armour then ck((s.arm or 0) > 0, it.name .. " has armour") end
    if ({ ["1H"]=1, ["2H"]=1, MH=1 })[it.slot] or (it.slot == "RANGED") then ck((s.dps or 0) > 0 and (s.min or 0) > 0, it.name .. " has damage") end
    for _, k in ipairs({ "critr", "hitr", "def", "dodger" }) do
      if s[k] then ck(s[k] == 14 or s[k] == 28 or s[k] == 10 or s[k] == 16 or s[k] == 12, it.name .. " percent stat " .. k .. " at Naxxramas's amounts") end
    end
    ck(not it.name:find("!") and not it.name:find("\226\128\148"), it.name .. " name text")
    -- sale price: as if item level 92 at most
    local v = T:GearSellValue(it)
    ck(v <= 184, it.name .. " sells for " .. v)
  end
end
ck(n >= 500 and n <= 800, "raid items " .. n)
ck(pieces >= 150, "tier set pieces " .. pieces)
-- tokens
local classesOf = {}
for g, cl in pairs(T.RAID_TOKEN_GROUPS) do classesOf[g] = {}; for c in cl:gmatch("%u+") do classesOf[g][c] = true end end
local ntok = 0
for tid, tok in pairs(T.RAID_TOKENS) do
  ntok = ntok + 1
  local name, slot, group, tier, step = tok[1], tok[2], tok[3], tok[4], tok[5]
  ck(classesOf[group], name .. " group")
  for _, c in ipairs({ "WARRIOR", "PALADIN", "HUNTER", "ROGUE", "PRIEST", "SHAMAN", "MAGE", "WARLOCK", "DRUID" }) do
    T.db.classData[c].bag = {}
    local it = T:RaidTokenPiece(tid, c)
    if classesOf[group][c] then
      ck(it and it.setPiece and it.slot == slot and it.cls == c, name .. " gives " .. c .. " its set piece (" .. tostring(it and it.name) .. ")")
      ck(it and it.ilvl == L[step].ilvl, name .. " piece item level")
      ck(it and T.SET_OF[it.id], name .. " piece is in a set")
    else
      ck(it == nil, name .. " gives " .. c .. " nothing")
    end
  end
end
ck(ntok == 54, "54 tokens (Fallen, Vanquished, Forgotten), got " .. ntok)
-- sets
local nsets = 0
for si, set in ipairs(T.ITEM_SETS) do
  if set.raid then
    nsets = nsets + 1
    for _, id in ipairs(set.items) do
      ck(T.GEAR[id] and T.GEAR[id].setPiece and T.SET_OF[id] == si, set.name .. " member " .. id)
    end
    for _, b in ipairs(set.bonuses) do
      ck(type(b[2]) == "string" and not b[2]:find("%$") and not b[2]:find("!"), set.name .. " bonus text " .. tostring(b[2]))
      local line = T.SetBonusLine(b, true)
      ck(type(line) == "string", set.name .. " bonus line")
    end
  end
end
ck(nsets >= 27, "tier sets " .. nsets)
-- wearing a full set counts its pieces in CombatStats
T:SetClass("WARRIOR"); local cd = T:CD("WARRIOR"); cd.level = 60
local eq = T:GearEquipped("WARRIOR"); for k in pairs(eq) do eq[k] = nil end
local set
for si, s in ipairs(T.ITEM_SETS) do if s.raid and T.GEAR[s.items[1]].cls == "WARRIOR" then set = si; break end end
if set then
  for _, id in ipairs(T.ITEM_SETS[set].items) do
    local it = T.GEAR[id]
    T:Bag("WARRIOR")[id] = 1
    eq[T:GearTargetSlots(it, "WARRIOR")[1]] = id
  end
  local st = T:CombatStats("WARRIOR")
  ck(st.sets and st.sets[set] and st.sets[set] >= 5, "a worn tier set counts its pieces")
end
return table.concat(bad, "; ")
'''

# the stat budget of a tier's pieces over Naxxramas's, by medians of a slot worth 1 (armour slots)
W = dict(str=1, agi=1, sta=1, int=1, spi=1, ap=0.5, rap=0.4, sp=0.86, heal=0.45, mp5=2.5)
SH = dict(HEAD=1, CHEST=1, LEGS=1, SHOULDER=.75, HANDS=.75, WAIST=.75, FEET=.75, WRIST=.56, NECK=.56, BACK=.56, FINGER=.56, TRINKET=.56)
ROW = re.compile(r'^G\((\d+),"[^"]*","[^"]*",4,(\d+),\d+,"(\w+)","(\w+)","([^"]*)",(\d+),(-?\d+),', re.M)
# RaidData.lua's own short rows: id, name, icon, slot, type, stats, tier, boss[, classes] (item level from the zone)
RAID_ROW = re.compile(r'^G\((\d+),"(?:[^"\\]|\\.)*","[^"]*","(\w+)","(\w+)","([^"]*)",(\d+),(-?\d+)', re.M)


def raid_rows(text):
    return [(i, "0", slot, sub, st, tier, boss) for i, slot, sub, st, tier, boss in RAID_ROW.findall(text)]


def budgets(text, tiers, q=0.5):
    """each role's budget a slot worth 1: the median of the pieces (q: another quantile instead)"""
    import statistics
    out = {"caster": [], "phys": []}
    for iid, il, slot, sub, st, tier, boss in (ROW.findall(text) or raid_rows(text)):
        if int(tier) not in tiers or slot not in SH:
            continue
        s = {k: float(v) for k, v in re.findall(r"(\w+)=([\d.]+)", st)}
        if ("def" in s or "dodger" in s) and not ("critr" in s or "hitr" in s):
            continue
        pts = sum(s.get(k, 0) * w for k, w in W.items()) / SH[slot]
        npct = sum(1 for k in ("critr", "hitr", "def", "dodger") if k in s)
        caster = s.get("int", 0) + s.get("sp", 0) + s.get("heal", 0) + s.get("spi", 0) + 2 * s.get("mp5", 0) > s.get("str", 0) + s.get("agi", 0) + s.get("ap", 0) * 0.5
        if pts > 0:
            out["caster" if caster else "phys"].append(pts / max(0.6, 1 - 0.1 * npct))
    def quant(v):
        v = sorted(v)
        x = q * (len(v) - 1)
        i = int(x)
        return v[i] + (v[min(i + 1, len(v) - 1)] - v[i]) * (x - i)
    return {k: (statistics.median(v) if q == 0.5 else quant(v)) for k, v in out.items() if v}


def check(seed, load_addon):
    root = load_addon.__globals__["ROOT"]
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(LUA)
    if r:
        raise AssertionError("raid data: " + r)
    # the generator stays in tools/ and names its sources
    gen = open(os.path.join(root, "tools", "make_raid_gear.py"), encoding="utf-8").read()
    assert "LADDER" in gen and "BOSS_STAND_IN" in gen and "TBC_BUILD" in gen, "the raid data generator is in tools/"
    data = open(os.path.join(root, "RaidData.lua"), encoding="utf-8").read()
    gear = open(os.path.join(root, "GearData.lua"), encoding="utf-8").read()
    assert len(data) < 105 * 1024, "RaidData.lua is %d KB (about 95 wanted)" % (len(data) // 1024)
    assert len(raid_rows(data)) > 600, "RaidData.lua's item rows: %d" % len(raid_rows(data))
    ids = set(re.findall(r'^G\((\d+),', gear, re.M))
    shared = [i for i in re.findall(r'^G\((\d+),', data, re.M) if i in ids]
    assert not shared, "raid items share ids with GearData.lua: %s" % shared[:5]
    # budgets: each tier's pieces about 1.26^k over the top of Naxxramas's (its best tenth, the generator's
    # NAXX_Q: what a cat that cleared it wears), casters and fighters apart
    base = budgets(gear, {28}, 0.9)
    for step, tiers in ((1, {29, 30, 31, 32}), (2, {33, 34}), (3, {35, 36, 37}), (4, {38})):
        b = budgets(data, tiers)
        for role in ("caster", "phys"):
            ratio = b[role] / base[role]
            want = 1.26 ** step
            assert want * 0.8 <= ratio <= want * 1.25, "tier %d %s budget x%.2f (want about x%.2f)" % (step, role, ratio, want)
    print("raid data section: all checks passed")
