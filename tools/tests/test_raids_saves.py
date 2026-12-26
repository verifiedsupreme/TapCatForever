# 2.0: old saves and the raids past Naxxramas. A save from before 2.0 (the 1.8.0 test build's save,
# tools/tests/fixtures/save_180test.lua, with a Warrior made to stand in Naxxramas the way a 1.9.x cat does:
# Naxxramas cleared, first kills taken, farming Kel'Thuzad, a chest clock running; a Mage part way through the
# Temple). Checks:
#   - it loads; nothing moves: the Warrior stays in Naxxramas with its best stage, cleared stages and farming,
#     the Mage in the Temple; the new fields start empty (cd.raidWeek, db.raidsCleared)
#   - stage codes keep their meaning: the new zones are tiers 29 on, Naxxramas is still 28
#   - the Warrior may walk into Karazhan (Tier 4 opens with Naxxramas's clear), Auto-advance takes it there
#     after a Naxxramas run; the Mage can't
#   - first kills taken before 2.0 stay taken (no second first-kill reward), and the next kill of a Naxxramas
#     boss rolls this week's loot
#   - the Adventure page and its lines work in every new zone (status, zone summary, the window refresh)
#   - "Clear every Adventure raid" keeps the Classic raids as its goal
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_deathroll as TD

SETUP = r'''
local db = TapCatForeverDB
db.classData = db.classData or {}
local function cat(cl, tier, best, level)
  local cd = db.classData[cl] or {}
  db.classData[cl] = cd
  cd.level = level or 60
  cd.xp = 0
  cd.adv = cd.adv or {}
  local a = cd.adv
  a.tier, a.stage, a.best, a.auto, a.active = tier, 1, best, true, false
  a.kills, a.bossKills = 5000, 400
  a.cleared = {}
  for t = 1, math.floor(best / 100) do for s = 2, 12, 2 do if t * 100 + s <= best then a.cleared[t * 100 + s] = true end end end
  a.chestClock = 7200
  return cd
end
local w = cat("WARRIOR", 28, 2812)
w.adv.stage = 12
w.adv.farm = { tier = 28, stage = 12, boss = 6, name = "Kel'Thuzad", kills = 12, prevAuto = true }
w.adv.auto = false
cat("MAGE", 27, 2707)
db.zonesCleared = db.zonesCleared or {}
db.zonesCleared.naxx = true
'''

LUA = r'''
local T = TapCatForever
local bad = {}
local function ck(c, m) if not c then bad[#bad + 1] = m end end
T.Print = function() end
local function idx(key) for i, t in ipairs(T.TIERS) do if t.key == key then return i end end end
local NAXX, KARA1, SWP = idx("naxx"), idx("kara1"), idx("swp")
ck(NAXX == 28 and KARA1 == 29 and SWP == 38, "stage codes keep their meaning (Naxxramas 28, Karazhan 29)")
local w, m = T.db.classData.WARRIOR, T.db.classData.MAGE
ck(w.adv.tier == NAXX and w.adv.best == 2812 and w.adv.stage == 12, "the Warrior stays in Naxxramas")
ck(w.adv.farm and w.adv.farm.boss == 6, "its farming stays")
ck(w.adv.cleared[2812], "its first kills stay taken")
ck(m.adv.tier == 27 and m.adv.best == 2707, "the Mage stays in the Temple")
ck(w.raidWeek == nil and m.raidWeek == nil and T.db.raidsCleared == nil, "the new fields start empty")
ck(T:RaidStepOpen("WARRIOR") == 1 and T:RaidStepOpen("MAGE") == 0, "Tier 4 open for the Warrior only")
T:SetClass("MAGE")
ck(not T:AdvCanGoTo(KARA1, 1), "the Mage can't go to Karazhan")
T:SetClass("WARRIOR")
ck(T:AdvCanGoTo(KARA1, 1), "the Warrior can go to Karazhan")
-- a Naxxramas boss kill: no second first-kill reward, a weekly roll
local cd = T:CD()
local adv = cd.adv
local firstKills = 0
local fk = T.AdvFirstKillReward
T.AdvFirstKillReward = function(...) firstKills = firstKills + 1; return fk(...) end
adv.tier, adv.stage = NAXX, 12
local pack = T:AdvPack(NAXX, 12)
T:AdvMobKilled(pack[1])
T.AdvFirstKillReward = fk
ck(firstKills == 0, "a first kill taken before 2.0 isn't given again")
ck(type(cd.raidWeek) == "table" and cd.raidWeek.rolled[T.AdvStageCode(NAXX, 12)], "the kill rolled this week's loot")
-- Auto-advance from Naxxramas to Karazhan
adv.farm = nil
adv.auto = true
adv.tier, adv.stage = NAXX, T:AdvStages(NAXX)
T:AdvReset(); T.advRun.pack = {}
T:AdvPackCleared()
ck(adv.tier == KARA1 and adv.stage == 1, "Auto-advance goes on to Karazhan: " .. tostring(adv.tier))
-- every new zone on the page
for ti = KARA1, SWP do
  adv.tier, adv.stage = ti, 1
  adv.best = math.max(adv.best, T.AdvStageCode(ti, 1))
  local ok, e = pcall(function()
    local lines = T:AdvZoneSummary(ti)
    local s = T:AdvStatusText()
    T:AdvReset(); T:AdvSpawn()
    for i = 1, 40 do T:AdvTick(0.25) end
    if T.window and T.window.Refresh then T.window:Refresh() end
    return #lines > 0 and s
  end)
  ck(ok and e, T.TIERS[ti].name .. " on the Adventure page: " .. tostring(e))
end
-- class achievements: "every raid" is still the Classic ones
local n = 0
for _, t in ipairs(T.TIERS) do if t.raid and not t.advHidden and not t.step then n = n + 1 end end
local goal
for _, a in ipairs(T.CLASS_ACHIEVEMENTS or {}) do if a.stat == "raids" and a.goal == "all" then goal = T:ClassAchGoal(a, "WARRIOR") end end
ck(goal == nil or goal == n, "every Adventure raid is still " .. n .. " (" .. tostring(goal) .. ")")
return table.concat(bad, "; ")
'''


def check(seed, load_addon):
    path = os.path.join(HERE, "fixtures", "save_180test.lua")
    src = open(path).read()
    src = src[src.index("return "):]
    lua = load_addon(login=False)
    lua.execute("math.randomseed(%d)" % seed)
    lua.execute(TD.CLIENT)
    lua.execute('_charName = "Gem"; UnitClass = function() return "Mage", "MAGE" end')
    lua.execute("TapCatForeverDB = loadstring(%r)()" % src)
    lua.execute(SETUP)
    lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    if lua.eval("TapCatForever.CreateWindow ~= nil"):
        lua.execute("pcall(function() TapCatForever:CreateWindow() end)")
    r = lua.execute(LUA)
    if r:
        raise AssertionError("raid saves: " + r)
    print("raid saves section: all checks passed")
