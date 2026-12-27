#!/usr/bin/env python3
"""Raid walls through the real addon code (2.0): a level 60 cat with the best of a gear pool runs a raid zone by
hand, Auto-advance off, stage by stage (the way tools/balance.py's walls did for Classic). Used by
tools/tests/test_raid_walls.py and for notes/2.0/raids.md.

  python3 tools/raid_walls.py tiers [--frac 1.0] [--seeds 1,2] [--max 2700] [--steps 1,2] [--behind 1] [CLASS ...]
      every Burning Crusade tier with the gear of the raids before it (Tier 4 with Classic's up to Naxxramas,
      Tier 5 with that and Tier 4's...): each zone's first clear in minutes, deaths on the way, the tier's total
      (--behind 1: without the tier just before's gear, Tier 5 with Classic's only: that should not clear)
  python3 tools/raid_walls.py naxx [--frac 1.0] [--seeds 1,2,3] [--farm 1200] [--root DIR] [CLASS ...]
      Naxxramas with Temple of Ahn'Qiraj gear: first clear, then boss kills and defeats in --farm seconds
      (--root another checkout, such as a copy of the code before the class pass, to compare)

The gear pool: Uncommon and Rare gear from level 50 to 60, and the Epics of the raids given; frac < 1 keeps a
random part of it (an unlucky player). The best 6 of each slot go in the bag, then Equip best. Every ability at
the highest rank level 60 allows.
"""
import os, sys, json, importlib.util

WALL = r'''
local class, raids, frac, seed, zones, firstMax, farmSecs, stopOnFail = ...
math.randomseed(seed)
local T = TapCatForever
T.RefreshAll = function() end
T.Print = function() end
T:SetClass(class)
local cd = T:CD(class)
cd.level = 60
local bag = T:Bag(class)
for k in pairs(bag) do bag[k] = nil end
local eq = T:GearEquipped(class)
for k in pairs(eq) do eq[k] = nil end
local allow = {}
for i = 1, #raids do allow[raids[i]] = true end
local pool = {}
local function add(it)
  if not it.retired and not it.setPiece and (it.req or 0) <= 60 and (it.req or 0) >= 50 and T:GearUsable(it, class) and math.random() < frac then pool[#pool + 1] = it end
end
for _, it in ipairs(T.GEAR_LIST) do
  local t = it.tier and it.tier > 0 and T.TIERS[it.tier]
  if it.crafted then
  elseif t and t.raid then
    -- (the new tiers' loot is smart loot: only the class's own armour type, Raids.lua)
    local own = not t.step or not ({ cloth = 1, leather = 2, mail = 3, plate = 4 })[it.sub] or it.slot == "BACK"
      or ({ cloth = 1, leather = 2, mail = 3, plate = 4 })[it.sub] == T.CLASS_RULES[class].armor
    if allow[it.tier] and it.q == 4 and not t.advHidden and own then add(it) end
  elseif (it.q == 2 or it.q == 3) and not it.raidGear then
    add(it)
  end
end
-- the tier set pieces the raids' tokens give this class (as if each token had dropped)
for _, ti in ipairs(raids) do
  for _, toks in pairs(T.RAID_BOSS_TOKENS and T.RAID_BOSS_TOKENS[ti] or {}) do
    for _, tid in ipairs(toks) do
      local tok = T.RAID_TOKENS[tid]
      local bySlot = T.RAID_TOKEN_PIECES[tok[5]] and T.RAID_TOKEN_PIECES[tok[5]][tok[2]]
      local ids = bySlot and bySlot[tok[3]] and bySlot[tok[3]][class]
      for _, id in ipairs(ids or {}) do if math.random() < frac then pool[#pool + 1] = T.GEAR[id] end end
    end
  end
end
local bySlot = {}
for _, it in ipairs(pool) do
  for _, s in ipairs(T:GearTargetSlots(it, class)) do
    bySlot[s] = bySlot[s] or {}
    -- a hybrid keeps the best 6 of each of its two ways of fighting (Gear.lua TCF.gearRoleOverride)
    local p = { T:CombatStats(class, it, s).power }
    if T.CLASS_RULES[class].role == "hybrid" then
      for i, role in ipairs({ "caster", "melee" }) do
        T.gearRoleOverride = role
        p[i] = T:CombatStats(class, it, s).power
        T.gearRoleOverride = nil
      end
    end
    table.insert(bySlot[s], { it, p })
  end
end
for s, list in pairs(bySlot) do
  for k = 1, #(list[1] and list[1][2] or {}) do
    table.sort(list, function(a, b) return a[2][k] > b[2][k] end)
    for i = 1, math.min(6, #list) do bag[list[i][1].id] = 2 end
  end
end
T:EquipBestGear(class)
cd.abilities = {}
cd.abilityRanks = {}
for _, a in ipairs(T.ABILITIES[class]) do if a.level <= 60 then cd.abilities[a.key] = true end end
T:AbilityTrainForLevel(class)
local st = T:CombatStats(class)
-- (sim speed) the cat's own stats change only with gear, level and abilities here
local _csRaw = T.CombatStats
local _cs
T.CombatStats = function(self, c, oi, os_)
  if oi or os_ or (c and c ~= class) then return _csRaw(self, c, oi, os_) end
  if not _cs then _cs = _csRaw(self, c) end
  return _cs
end
local _alRaw = T.AbilityLive
local _al
T.AbilityLive = function(self, c)
  if c and c ~= class then return _alRaw(self, c) end
  _al = _al or _alRaw(self, c)
  return _al
end
T.IsOnExpedition = function() return false end
T.cat = nil
local ilvl, n = 0, 0
for _, id in pairs(eq) do local it = T.GEAR[id]; if it then ilvl = ilvl + it.ilvl; n = n + 1 end end
local out = { dps = st.dps, hp = st.hp, armor = st.armor, ilvl = n > 0 and ilvl / n or 0, power = st.power, crit = st.crit, hit = st.hit }
local adv = cd.adv
for zi = 1, #zones do
  local ti = zones[zi]
  local nst = T:AdvStages(ti)
  -- (stopOnFail) a zone before this one wasn't cleared: the tier isn't, so the rest isn't run
  if stopOnFail and zi > 1 and out[zi - 1].first < 0 then
    out[zi] = { first = -1, deaths = 0, stage = 0, stages = nst, boss = 0, farmDeaths = 0 }
  else
    adv.tier, adv.stage, adv.auto, adv.active = ti, 1, false, true
    adv.best = math.max(adv.best or 0, ti * 100 + nst)
    adv.cleared = {}
    adv.farm = nil
    T.advRun = nil
    local deaths, bossKills, firstAt, maxStage, t = 0, 0, nil, 0, 0
    local od, opc, okill = T.AdvDefeat, T.AdvPackCleared, T.AdvMobKilled
    -- (a cat that loses 3 times in a row on a zone's first stage drops back to the zone before; here it stays in
    -- this zone and starts it again, so a wall reads as not cleared instead of leaving the zone)
    T.AdvDefeat = function(self)
      deaths = deaths + 1
      local r = od(self)
      if adv.tier ~= ti then adv.tier, adv.stage = ti, 1 end
      return r
    end
    T.AdvMobKilled = function(self, m)
      if m.boss then bossKills = bossKills + 1 end
      return okill(self, m)
    end
    T.AdvPackCleared = function(self)
      local s = adv.stage
      if s > maxStage then maxStage = s end
      opc(self)
      if s >= nst and not firstAt then firstAt = t end
      adv.stage = s % nst + 1
    end
    while t < firstMax and not firstAt do t = t + 0.25; _clock = _clock + 0.25; T:AdvTick(0.25) end
    local deathsFirst = deaths
    local b0, d0 = bossKills, deaths
    if farmSecs > 0 then
      adv.stage = 1; T.advRun = nil
      local t1 = t
      while t < t1 + farmSecs do t = t + 0.25; _clock = _clock + 0.25; T:AdvTick(0.25) end
    end
    T.AdvDefeat, T.AdvPackCleared, T.AdvMobKilled = od, opc, okill
    out[zi] = { first = firstAt or -1, deaths = deathsFirst, stage = maxStage, stages = nst, boss = bossKills - b0, farmDeaths = deaths - d0 }
  end
end
return out
'''

CLASSES = ["WARRIOR", "PALADIN", "HUNTER", "ROGUE", "PRIEST", "SHAMAN", "MAGE", "WARLOCK", "DRUID"]


def harness(root):
    spec = importlib.util.spec_from_file_location("tcf_harness_" + str(abs(hash(root))), os.path.join(root, "tools", "test_harness.py"))
    H = importlib.util.module_from_spec(spec)
    cwd = os.getcwd()
    spec.loader.exec_module(H)
    os.chdir(cwd)
    return H


def tier_keys(lua):
    T = lua.eval("TapCatForever.TIERS")
    return {T[i].key: i for i in range(1, len(T) + 1)}, T


def run(load, cls, raids, zones, frac, seed, first_max, farm, stop_on_fail=False):
    """one cat through the zones (stop_on_fail: once a zone isn't cleared within first_max, the zones after it
    aren't run and read as not cleared)"""
    lua = load()
    lua.execute("_clock = _clock or 1000")
    f = lua.execute("return function(...) local f = assert(loadstring([==[" + WALL + "]==])); return f(...) end")
    r = f(cls, lua.table_from(raids), frac, seed, lua.table_from(zones), first_max, farm, stop_on_fail)
    out = {k: r[k] for k in ("dps", "hp", "armor", "ilvl", "power", "crit", "hit")}
    out["zones"] = [{k: r[i + 1][k] for k in ("first", "deaths", "stage", "stages", "boss", "farmDeaths")} for i in range(len(zones))]
    return out


def tier_plan(lua, behind=0):
    """[(step, label, [zone tier numbers], [gear raid tier numbers])] for each ladder step (behind: leave out the
    gear of that many tiers just before, to check a tier can't be cleared with older gear)"""
    keys, T = tier_keys(lua)
    L = lua.eval("TapCatForever.RAID_LADDER")
    steps = []
    for s in range(1, len(L) + 1):
        zones = [i for i in range(1, len(T) + 1) if T[i].step == s]
        steps.append((s, L[s].name, zones))
    # the gear a cat brings: every Classic raid's epics and every tier's before this one (a player keeps the best
    # of what it found; the tier just before gives most of it)
    classic = [keys[k] for k in ("mc", "ony", "aq20", "bwl", "aq40", "naxx")]
    plan, before = [], [list(classic)]
    for s, name, zones in steps:
        gear = [ti for part in before[:max(1, len(before) - behind)] for ti in part] if behind else [ti for part in before for ti in part]
        plan.append((s, name, zones, gear))
        before.append(zones)
    return plan


def tiers_main(args, root):
    H = harness(root)
    frac, seeds, first_max, classes = float(args.get("frac", 1.0)), args["seeds"], float(args.get("max", 2700)), args["classes"]
    lua = H.load_addon()
    plan = tier_plan(lua, int(args.get("behind", 0)))
    res = []
    only = [int(x) for x in str(args.get("steps", "")).split(",") if x]
    for cls in classes:
        for s, name, zones, gear in plan:
            if only and s not in only:
                continue
            for seed in seeds:
                r = run(H.load_addon, cls, gear, zones, frac, seed, first_max, 0)
                tot = sum(z["first"] for z in r["zones"]) if all(z["first"] >= 0 for z in r["zones"]) else -1
                r.update(cls=cls, step=s, tier=name, seed=seed, total=tot)
                res.append(r)
                print("%-8s %-9s seed %d  ilvl %5.1f dps %7.0f hp %6.0f  total %s  zones %s" % (
                    cls, name, seed, r["ilvl"], r["dps"], r["hp"], ("%.1f min" % (tot / 60)) if tot >= 0 else "NOT CLEARED",
                    " ".join(("%.1f" % (z["first"] / 60) if z["first"] >= 0 else "x(%d/%d)" % (z["stage"], z["stages"])) + "/%dd" % z["deaths"] for z in r["zones"])), flush=True)
    return res


def naxx_main(args, root):
    H = harness(root)
    frac, seeds, farm, classes = float(args.get("frac", 1.0)), args["seeds"], float(args.get("farm", 1200)), args["classes"]
    lua = H.load_addon()
    keys, _ = tier_keys(lua)
    gear = [keys[k] for k in ("mc", "ony", "aq20", "bwl", "aq40")]
    res = []
    for cls in classes:
        for seed in seeds:
            r = run(H.load_addon, cls, gear, [keys["naxx"]], frac, seed, float(args.get("max", 2700)), farm)
            z = r["zones"][0]
            r.update(cls=cls, seed=seed)
            res.append(r)
            print("%-8s seed %d  dps %6.0f hp %6.0f  first %s  boss kills %d  defeats %d" % (
                cls, seed, r["dps"], r["hp"], ("%.1f min" % (z["first"] / 60)) if z["first"] >= 0 else "not cleared", z["boss"], z["farmDeaths"]), flush=True)
    return res


def parse(argv):
    a = {"seeds": [1], "classes": []}
    i = 0
    while i < len(argv):
        x = argv[i]
        if x.startswith("--"):
            k, v = x[2:], argv[i + 1]
            a[k] = [int(s) for s in v.split(",")] if k == "seeds" else v
            i += 2
        else:
            a["classes"].append(x.upper()); i += 1
    a["classes"] = a["classes"] or CLASSES
    return a


if __name__ == "__main__":
    mode, args = sys.argv[1], parse(sys.argv[2:])
    root = os.path.abspath(args.get("root", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
    res = tiers_main(args, root) if mode == "tiers" else naxx_main(args, root)
    if "out" in args:
        json.dump(res, open(args["out"], "w"), indent=1)
