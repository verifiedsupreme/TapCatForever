# 1.9.0: Zul'Gurub is out of the Adventure path (WoW: Forever doesn't have it yet). Its tier stays in
# TCF.TIERS marked advHidden = true (GearData.lua), so tier numbers and saves keep their meaning, and
# taking that one line out brings it back. Checks:
#   - the path: Stratholme's next zone is Molten Core (Auto-advance, the > buttons, Stage >, falling
#     back after losses, the status line and the page's next-zone label), Zul'Gurub can't be visited,
#     zone numbers, clear TapCoins, achievements and class achievements, the zones count the Leaderboard
#     and party share, party expedition places, the Swift Zulian Panther companion, test boosts
#   - loot: no chest, raid epic, boss roll, world roll, chest reel or Legendary pool ever gives Zul'Gurub
#     gear while it is hidden, for every class at level 60 with every zone passed
#   - saves: the 1.8.0 test build's save (tools/tests/fixtures/save_180test.lua) loads as it was; a hand
#     made cat sitting in Zul'Gurub moves to Molten Core's first stage with its progress kept (one that
#     hadn't cleared Stratholme goes back to it), its farming stops, its Zul'Gurub gear, companion and
#     achievement stay; cats in Molten Core and past it keep their place; a saved index on the hidden
#     tier never starts a fight there
#   - the switch: the same addon with "advHidden = true" taken off Zul'Gurub's row puts it back between
#     Stratholme and Molten Core, with its loot, companion, achievement and party place
# Once the flag is off for real (no row of GearData.lua has it), only the switch's checks run, against
# the addon as it is, so the harness stays green the day Zul'Gurub comes back.
import os, sys, shutil, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_deathroll as TD

FLAG = " advHidden = true,"


def run(lua, body, what):
    r = lua.execute(r'''
      local T = TapCatForever
      local bad = {}
      local function ck(c, m) if not c then bad[#bad + 1] = m end end
      local function idx(key) for i, t in ipairs(T.TIERS) do if t.key == key then return i end end end
      local ZG, STRAT, MC, NAXX = idx("zg"), idx("strat"), idx("mc"), idx("naxx")
      local function last(ti) return T.AdvStageCode(ti, T:AdvStages(ti)) end
      T.Print = function() end
    ''' + body + r'''
      return table.concat(bad, "; ")
    ''')
    if r:
        raise AssertionError("Adventure without Zul'Gurub, " + what + ": " + r)


def _flagged(load_addon):
    """the rows of GearData.lua with the flag, and the file's lines"""
    root = load_addon.__globals__["ROOT"]
    lines = open(os.path.join(root, "GearData.lua"), encoding="utf-8").read().splitlines(True)
    return [i for i, l in enumerate(lines) if FLAG in l], lines


def check(seed, load_addon):
    flagged, _ = _flagged(load_addon)
    if not flagged:
        # the switch has been flipped (Zul'Gurub is back in Adventure): only what must hold then
        lua = load_addon()
        lua.execute("math.randomseed(%d)" % seed)
        run(lua, SWITCH, "with Zul'Gurub back")
        print("Adventure with Zul'Gurub back (no tier flagged advHidden in GearData.lua): all checks passed")
        return
    _path(seed, load_addon)
    _loot(seed, load_addon)
    _saves(seed, load_addon)
    _switch(seed, load_addon)
    print("Adventure without Zul'Gurub (Stratholme leads to Molten Core by every route, zone numbers, coins, "
          "achievements, zone counts, party places and the panther skip it, no Zul'Gurub loot from any roll, "
          "saves in it move on with progress kept, the one-line switch brings it back): all checks passed")


PATH = r'''
  ck(ZG == 22 and STRAT == 21 and MC == 23, "the tiers keep their numbers")
  ck(T.TIERS[ZG].advHidden == true and T.TierHidden(ZG) and T.TierHidden("zg") and T.TierHidden(T.TIERS[ZG]), "Zul'Gurub is hidden")
  for i, t in ipairs(T.TIERS) do ck(i == ZG or not T.TierHidden(i), t.name .. " is shown") end
  -- its own flag, not the Forever dungeons' "unreleased" (a last boss that is only a guess): a real
  -- Zul'Gurub run still names Hakkar as its last boss
  ck(T.TIERS[ZG].unreleased == nil and (T.DungeonFinishText("zg") or ""):find("Hakkar", 1, true) and T.DungeonFinishShort("zg") == "Hakkar", "a real Zul'Gurub run names Hakkar: " .. tostring(T.DungeonFinishText("zg")))
  ck(T.AdvNextTier(STRAT) == MC and T.AdvPrevTier(MC) == STRAT and T.AdvNextTier(ZG) == MC and T.AdvPrevTier(ZG) == STRAT, "Stratholme and Molten Core are neighbours")
  -- (2.0) the path goes on past Naxxramas into the raids past it (RaidData.lua); its end is the last of those
  ck(T.AdvNextTier(#T.TIERS) == nil and T.AdvPrevTier(1) == nil, "the path's ends")
  ck(T.AdvNextTier(NAXX) == NAXX + 1 and T.TIERS[NAXX + 1].step == 1, "Naxxramas leads on to Tier 4")
  ck(T.AdvTierNumber(STRAT) == 21 and T.AdvTierNumber(MC) == 22 and T.AdvTierNumber(NAXX) == 27, "zone numbers skip it: " .. T.AdvTierNumber(MC) .. " " .. T.AdvTierNumber(NAXX))
  -- clear TapCoins go by tier, as in 1.8.0: hiding a zone doesn't change what the others pay
  ck(T:AdvClearCoins(STRAT) == 1200 and T:AdvClearCoins(MC) == 1300 and T:AdvClearCoins(NAXX) == 1550, "clear TapCoins as before: " .. T:AdvClearCoins(MC) .. " " .. T:AdvClearCoins(NAXX))

  -- a level 60 cat at Stratholme's final boss with Auto-advance on
  T:SetClass("WARRIOR")
  local cd = T:CD(); local adv = cd.adv
  cd.level = 60
  adv.tier, adv.stage, adv.best, adv.auto = STRAT, T:AdvStages(STRAT), last(STRAT) - 1, true
  ck(not T:AdvCanGoTo(MC, 1), "Molten Core waits for Stratholme's clear")
  T:AdvReset(); T.advRun.pack = {}
  T:AdvPackCleared()
  ck(adv.tier == MC and adv.stage == 1, "Auto-advance goes from Stratholme to Molten Core: " .. adv.tier .. "/" .. adv.stage)
  ck(T.advLog and T.advLog[1] == "Onward to Molten Core.", "the log says so: " .. tostring(T.advLog and T.advLog[1]))
  ck(adv.best == last(STRAT), "Stratholme cleared")
  for s = 1, T:AdvStages(ZG) do ck(not T:AdvCanGoTo(ZG, s), "Zul'Gurub stage " .. s .. " can't be visited") end
  ck(not T:AdvGoTo(ZG, 1) and adv.tier == MC, "going there does nothing")
  ck(T:AdvCanGoTo(MC, 1), "Molten Core is open")
  -- by hand: < Stage from Molten Core's first stage is Stratholme's last, Stage > comes back
  ck(T:AdvStep(-1) and adv.tier == STRAT and adv.stage == T:AdvStages(STRAT), "< Stage goes back to Stratholme")
  ck(T:AdvStep(1) and adv.tier == MC and adv.stage == 1, "Stage > goes on to Molten Core")
  -- the page's buttons and label
  T:CreateWindow(); T.window:Show()
  local win = T.window
  local page
  for i = 1, 16 do local p = win.parts.pages[i]; if p and p.advStatus then page = i end end
  ck(page, "the Adventure page")
  adv.tier, adv.stage = STRAT, 1
  local ok, err = pcall(function() win:SelectTab(page); win:Refresh() end)
  ck(ok, "the page draws: " .. tostring(err))
  -- every text shown just now (the mock keeps each frame and font string in _frames)
  local texts = {}
  for _, f in ipairs(_frames) do if f.shown and type(f.text) == "string" then texts[#texts + 1] = f.text end end
  local all = table.concat(texts, "\n")
  ck(all:find("Next: Molten Core is open", 1, true), "the label names Molten Core next")
  ck(not all:find("Zul'Gurub", 1, true), "the page never names Zul'Gurub")
  local st = T:AdvStatusText()
  adv.stage = T:AdvStages(STRAT)
  st = T:AdvStatusText()
  ck(st:find("Molten Core", 1, true) and not st:find("Zul'Gurub", 1, true), "the status line: " .. st)
  -- falling back after losing at Molten Core's first pack lands in Stratholme
  adv.tier, adv.stage, adv.auto = MC, 1, true
  T:AdvReset(); T.advRun.pack = { { name = "x", alive = true, hp = 1, max = 1 } }
  T:AdvDefeat()
  ck(adv.tier == STRAT and adv.stage == T:AdvStages(STRAT) - 1, "a loss at Molten Core's start falls back to Stratholme: " .. adv.tier)
  adv.tier, adv.stage, adv.auto = MC, 1, false
  T:AdvReset(); T.advRun.pack = {}; T.advRun.losses = 2
  T:AdvDefeat()
  ck(adv.tier == STRAT, "three losses without Auto-advance drop back to Stratholme too: " .. adv.tier)

  -- farming: no boss of Zul'Gurub
  adv.best = last(NAXX)
  ck(not T:AdvStartFarm(ZG, 1, nil), "no farming Zul'Gurub")

  -- achievements: zone counts skip it, its own one is off the list and never given by passing it
  local A = {}
  for _, a in ipairs(T.ACHIEVEMENTS) do A[a.id] = a end
  ck(A.adv12.goal == 22 and A.adv12.desc == "Clear 22 Adventure zones.", "Ragnaros Falls: " .. A.adv12.goal .. " " .. A.adv12.desc)
  ck(A.adv28.goal == 27 and A.adv1.goal == 1 and A.adv3.goal == 5 and A.adv6.goal == 11 and A.adv9.goal == 17, "the other zone goals")
  ck(T:AchievementHidden(A.skin_ach_zg) and not T:AchievementHidden(A.skin_ach_mc), "Pride of the Zandalari is off the list")
  for _, c in pairs(T.db.classData) do c.adv.best = 0 end
  adv.best = last(MC)
  ck(T:GetStat("advTier") == 22, "clearing Molten Core is 22 zones: " .. T:GetStat("advTier"))
  ck(T:GetStat("clear:zg") == 0 and T:GetStat("clear:mc") == 1, "passing Zul'Gurub doesn't clear it")
  T:CheckAchievements()
  ck(T.db.achievements.adv12 and not T.db.achievements.skin_ach_zg, "Ragnaros Falls earned, Pride of the Zandalari not")
  ck(not T:AnyCatOwns("skin_zulpanther"), "no Swift Zulian Panther skin")
  T.db.zonesCleared = T.db.zonesCleared or {}
  T.db.zonesCleared.zg = true
  ck(T:GetStat("clear:zg") == 1, "a real Zul'Gurub clear from before still counts")
  T.db.zonesCleared.zg = nil
  -- the achievements list
  win:SelectTab(win.TAB_ACH or 1)
  local listed = 0
  for _, a in ipairs(T.ACHIEVEMENTS) do if not T:AchievementHidden(a) then listed = listed + 1 end end
  ck(listed == #T.ACHIEVEMENTS - 1, "one achievement off the list")
  -- class achievements: six raids to clear, passing Zul'Gurub isn't one
  local raidAll
  for _, a in ipairs(T.CLASS_ACHIEVEMENTS) do if a.id == "c_raidall" then raidAll = a end end
  ck(T:ClassAchGoal(raidAll, "WARRIOR") == 6, "every raid is 6: " .. T:ClassAchGoal(raidAll, "WARRIOR"))
  adv.best = last(NAXX)
  ck(T:ClassStatRaw("raids", "WARRIOR") == 6, "all six raids cleared: " .. T:ClassStatRaw("raids", "WARRIOR"))
  -- the zones the Leaderboard and party share
  ck(T.DevZonesCleared("WARRIOR") == 27, "zones cleared to Naxxramas: " .. T.DevZonesCleared("WARRIOR"))
  adv.best = last(MC)
  ck(T.DevZonesCleared("WARRIOR") == 22, "zones cleared to Molten Core: " .. T.DevZonesCleared("WARRIOR"))
  adv.best = last(STRAT)
  ck(T.DevZonesCleared("WARRIOR") == 21, "zones cleared to Stratholme: " .. T.DevZonesCleared("WARRIOR"))
  -- raids and dungeons a chest picks from
  adv.best, adv.tier = last(MC), MC
  for _, ti in ipairs(T:RaidTiers("WARRIOR", true)) do ck(ti ~= ZG, "no Zul'Gurub in every raid") end
  for _, ti in ipairs(T:RaidTiers("WARRIOR")) do ck(ti ~= ZG, "no Zul'Gurub in the raids reached") end
  ck(T:RaidTiers("WARRIOR")[1] == MC and #T:RaidTiers("WARRIOR") == 1, "Molten Core is the raid reached")

  -- party expeditions: not a place to pick, but an invite naming it still reads
  for _, p in ipairs(T:GroupExpPlaces()) do ck(p.key ~= "zg", "no Zul'Gurub party place") end
  ck(T.GroupExpPlace("zg") ~= nil, "an older invite to Zul'Gurub still finds it")
  -- the Swift Zulian Panther companion: not listed, given, or counted until you have it
  local function listed(key) for _, c in ipairs(T:CompanionList()) do if c.key == key then return true end end end
  ck(not listed("zulpanther") and listed("firecat"), "the panther is off the companion list")
  T:TestCheat("companions")
  ck(not T:CompanionOwned("zulpanther") and T:CompanionOwned("firecat"), "All companions leaves it out")
  ck(#T:CompanionEarnFromClear(ZG) == 0, "passing Zul'Gurub doesn't give it")
  T:TestSet("advall")
  ck(not T:CompanionOwned("zulpanther"), "Adventure: all leaves it out")
  T:CompanionState().owned.zulpanther = 1
  ck(listed("zulpanther"), "a panther you have stays on the list")
  -- Boss Prep's ward tooltip, the Raider's Hoard tooltip and Hakkar's effect name no Zul'Gurub
  local lines = T:BossEffectSourceLines(T.ITEMS.fx_boss_nature)
  for _, l in ipairs(lines) do ck(not l:find("Hakkar", 1, true), "Verdant Wisps: " .. l) end
  -- what a Zul'Gurub piece says about where it comes from
  local how = table.concat(T:HowToGet(T.GEAR[19865]), "\n")
  ck(how:find("Zul'Gurub isn't in Adventure until WoW: Forever adds it", 1, true) and not how:find("Farm", 1, true), "Warblade of the Hakkari: " .. how)
  local skin = table.concat(T:HowToGet(T.ITEMS.skin_zulian), "\n")
  ck(skin:find("isn't in Adventure until", 1, true), "Swift Zulian Tiger: " .. skin)
  -- its two skins count toward "collected" (and Completionist) only when the cat has them, like a
  -- retired cosmetic; every other skin, a Molten Core one too, counts as before
  ck(T.ItemFromHiddenTier(T.ITEMS.skin_zulian) and T.ItemFromHiddenTier(T.ITEMS.skin_zulpanther), "the Zulian skins are from a hidden tier")
  local others = 0
  for _, it in ipairs(T.ITEM_LIST) do if it.id ~= "skin_zulian" and it.id ~= "skin_zulpanther" and T.ItemFromHiddenTier(it) then others = others + 1 end end
  ck(others == 0, "nothing else is: " .. others)
  local owned = T:Owned("WARRIOR")
  owned.skin_zulian, owned.skin_zulpanther = nil, nil
  local n0, total0 = T:CountOwned("WARRIOR")
  owned.skin_zulian = 1
  local n1, total1 = T:CountOwned("WARRIOR")
  ck(n1 == n0 + 1 and total1 == total0 + 1, "an owned Zulian skin counts: " .. n0 .. "/" .. total0 .. " " .. n1 .. "/" .. total1)
  owned.skin_zulian = nil
  local all = 0
  for _, it in ipairs(T.ITEM_LIST) do
    if it.source ~= "retired" and not T.ItemFromHiddenTier(it) then all = all + 1 end
  end
  for _, it in ipairs(T.ITEM_LIST) do
    if it.source ~= "retired" and not T.ItemFromHiddenTier(it) and not owned[it.id] then
      if it.source ~= "race" or (T:RaceItemForPlayer() and T:RaceItemForPlayer().id == it.id) then owned[it.id] = 1 end
    end
  end
  local n2, total2 = T:CountOwned("WARRIOR")
  ck(n2 == total2, "every cosmetic you can get is 100%: " .. n2 .. "/" .. total2)
  ck(T:GetStat("ownedPct") == 100, "Completionist in reach: " .. T:GetStat("ownedPct"))
'''


def _path(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d); TapCatForever.db.ui.testMode = true" % seed)
    run(lua, PATH, "the path")


LOOT = r'''
  local seen, n = {}, 0
  local function note(it, where)
    if it and T.GearFromHiddenTier(it) then seen[#seen + 1] = where .. ": " .. it.name end
    n = n + 1
  end
  ck(T:RollBossLoot(ZG, 1) == nil and T:RollBossLoot(ZG, 6) == nil, "no Zul'Gurub boss roll")
  for _, it in ipairs(T:Legendaries()) do note(it, "Legendary pool") end
  local grant = T.GrantGear
  T.GrantGear = function(self, it, ...) note(it, "granted"); return grant(self, it, ...) end
  for _, cl in ipairs(T.CLASSES) do
    T:SetClass(cl.key)
    local cd = T:CD()
    cd.level = 60
    cd.adv.best, cd.adv.tier, cd.adv.stage = last(NAXX), NAXX, 1
    for _, ti in ipairs(T:RaidTiers(cl.key, true)) do ck(ti ~= ZG, cl.key .. ": raid list") end
    for _, it in ipairs(T:RaidHoardPool(cl.key, true)) do note(it, "hoard pool") end
    for q = 2, 4 do for _, it in ipairs(T:ChestGearPool(cl.key, 60, q)) do note(it, "chest pool") end end
    for _, list in pairs(T:DungeonChestPool(cl.key, 60)) do for _, it in ipairs(list) do note(it, "dungeon pool") end end
    for _ = 1, 60 do note(T:RollRaidEpic(cl.key), "raid epic") end
    for _ = 1, 40 do note(T:RollWorldLoot(60, cl.key, { 30, 40, 30 }), "world roll") end
    for _ = 1, 10 do note(T:RollWorldLoot(60, cl.key, { 30, 40, 30 }, ZG), "world roll for the hidden tier") end
    for _, ch in ipairs(T.CHESTS) do
      for r = 2, 5 do for _ = 1, 4 do note(T:ChestGear(ch, r), ch.key .. " rarity " .. r) end end
      for _ = 1, 6 do pcall(T.OpenChestContents, T, ch, ch.key) end
    end
  end
  T.GrantGear = grant
  ck(#seen == 0, "Zul'Gurub gear came out: " .. table.concat(seen, ", ", 1, math.min(#seen, 5)))
  ck(n > 2000, "enough rolls: " .. n)
'''


def _loot(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    run(lua, LOOT, "loot")


# a hand-made 1.8.0 save: Gem's cats in Zul'Gurub (Mage, part way; Priest, Stratholme not cleared),
# Molten Core (Warrior) and past it (Rogue)
SETUP = r'''
  local cats = TapCatForeverDB.cats.classData
  local function codes(list) local t = {}; for _, c in ipairs(list) do t[c] = true end; return t end
  local mage = cats.MAGE
  mage.level = 60
  mage.adv = { tier = 22, stage = 5, best = 2204, auto = false, kills = 900, bossKills = 120, newStages = 3,
    cleared = codes({ 2102, 2104, 2112, 2202, 2204 }),
    farm = { tier = 22, stage = 4, boss = 2, name = "High Priest Thekal", kills = 7, prevAuto = true } }
  mage.bag = mage.bag or {}; mage.bag[19865] = 1; mage.bag[19866] = 1
  mage.gear = mage.gear or {}; mage.gear.MAINHAND = 19865
  local priest = cats.PRIEST
  priest.adv = { tier = 22, stage = 3, best = 2105, auto = true, kills = 0, bossKills = 0, newStages = 0, cleared = {} }
  local warrior = cats.WARRIOR
  warrior.level = 60
  warrior.adv = { tier = 23, stage = 7, best = 2306, auto = true, kills = 0, bossKills = 0, newStages = 0, cleared = codes({ 2302, 2304, 2306 }) }
  local rogue = cats.ROGUE
  rogue.level = 60
  rogue.adv = { tier = 26, stage = 2, best = 2612, auto = true, kills = 0, bossKills = 0, newStages = 0, cleared = {} }
  TapCatForeverDB.companions = TapCatForeverDB.companions or {}
  TapCatForeverDB.companions.owned = TapCatForeverDB.companions.owned or {}
  TapCatForeverDB.companions.owned.zulpanther = 1797000000
  TapCatForeverDB.achievements = TapCatForeverDB.achievements or {}
  TapCatForeverDB.achievements.skin_ach_zg = 1797000000
'''

SAVES = r'''
  local cats = T.db.classData
  local m = cats.MAGE.adv
  ck(m.tier == MC and m.stage == 1, "the Mage in Zul'Gurub moves to Molten Core's first stage: " .. m.tier .. "/" .. m.stage)
  ck(m.best == 2204 and m.cleared[2202] and m.cleared[2204] and m.cleared[2112] and m.kills == 900 and m.bossKills == 120, "its progress is kept")
  ck(m.farm == nil and m.auto == true, "its Zul'Gurub farming stops and Auto-advance comes back")
  ck(T:CD("MAGE") == cats.MAGE, "the Mage")
  T:SetClass("MAGE")
  ck(T:AdvCanGoTo(MC, 1) and not T:AdvCanGoTo(ZG, 5), "it can fight in Molten Core and not in Zul'Gurub")
  ck(T:Bag("MAGE")[19865] and T:Bag("MAGE")[19866] and cats.MAGE.gear.MAINHAND == 19865, "its Zul'Gurub gear stays")
  ck(T:CompanionOwned("zulpanther"), "the panther stays")
  local onList
  for _, c in ipairs(T:CompanionList()) do if c.key == "zulpanther" then onList = true end end
  ck(onList, "and stays on the list")
  ck(T.db.achievements.skin_ach_zg and not T:AchievementHidden(T.ACH_BY_ID and T.ACH_BY_ID.skin_ach_zg or { id = "skin_ach_zg", stat = "clear:zg" }), "the earned achievement stays and is listed")
  local p = cats.PRIEST.adv
  ck(p.tier == STRAT and p.stage == 1 and p.best == 2105, "a cat in Zul'Gurub that hadn't cleared Stratholme goes back to it: " .. p.tier)
  local w = cats.WARRIOR.adv
  ck(w.tier == MC and w.stage == 7 and w.best == 2306 and w.cleared[2306], "the Warrior in Molten Core keeps its place")
  local r = cats.ROGUE.adv
  ck(r.tier == 26 and r.stage == 2 and r.best == 2612, "the Rogue past it keeps its place")
  for _, cl in ipairs({ "DRUID", "HUNTER", "PALADIN", "SHAMAN", "WARLOCK" }) do
    local a = cats[cl] and cats[cl].adv
    ck(a and a.tier == 1 and a.stage == 1 and a.best == 0, cl .. " as it was")
  end
  -- fighting: an hour for the Mage, and a saved index put back on Zul'Gurub mid-session
  local errs = {}
  T:AdvStart()
  for i = 1, 3600 do
    local ok, e = pcall(T.AdvTick, T, 1)
    if not ok then errs[#errs + 1] = tostring(e) end
    ck(T:CD().adv.tier ~= ZG, "never fights in Zul'Gurub")
    if i == 1800 then T:CD().adv.tier, T:CD().adv.stage = ZG, 3; T.advRun.pack = nil; T.advRun.respawn = 0.1 end
  end
  ck(#errs == 0, "an hour of fighting: " .. (errs[1] or ""))
  T:CreateWindow(); T.window:Show()
  for i = 1, 16 do if T.window.parts.pages[i] then local ok, e = pcall(function() T.window:SelectTab(i); T.window:Refresh() end); ck(ok, "tab " .. i .. ": " .. tostring(e)) end end
  for _, cl in ipairs({ "WARRIOR", "ROGUE", "PRIEST" }) do
    T:SetClass(cl)
    local ok, e = pcall(function() T.window:Refresh(); return T:AdvStatusText() end)
    ck(ok, cl .. " page: " .. tostring(e))
  end
'''


def _boot(seed, load_addon, setup):
    path = os.path.join(HERE, "fixtures", "save_180test.lua")
    src = open(path).read()
    src = src[src.index("return "):]
    lua = load_addon(login=False)
    lua.execute("math.randomseed(%d)" % seed)
    lua.execute(TD.CLIENT)
    lua.execute('_charName = "Gem"; UnitClass = function() return "Mage", "MAGE" end')
    lua.execute("TapCatForeverDB = loadstring(%r)()" % src)
    if setup:
        lua.execute(setup)
    lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    lua.execute("TapCatForever.db.ui.testMode = true")
    return lua


def _saves(seed, load_addon):
    # the save as the 1.8.0 test build left it: every cat where it was
    lua = _boot(seed, load_addon, None)
    run(lua, r'''
      for cl, cd in pairs(T.db.classData) do
        ck(cd.adv.tier == 1 and cd.adv.stage == 1 and cd.adv.best == 0, cl .. ": the 1.8.0 save's cat stays at the start")
      end
    ''', "the 1.8.0 save")
    lua = _boot(seed, load_addon, SETUP)
    run(lua, SAVES, "a save in Zul'Gurub and Molten Core")


SWITCH = r'''
  ck(ZG == 22 and not T.TierHidden(ZG) and T.TIERS[ZG].advHidden == nil, "Zul'Gurub is back")
  ck(T.AdvNextTier(STRAT) == ZG and T.AdvNextTier(ZG) == MC and T.AdvPrevTier(MC) == ZG, "between Stratholme and Molten Core")
  ck(T.AdvTierNumber(MC) == 23 and T:AdvClearCoins(NAXX) == 1550, "zone numbers and coins as before")
  T:SetClass("WARRIOR")
  local cd = T:CD(); local adv = cd.adv
  cd.level = 60
  adv.tier, adv.stage, adv.best, adv.auto = STRAT, T:AdvStages(STRAT), last(STRAT) - 1, true
  T:AdvReset(); T.advRun.pack = {}
  T:AdvPackCleared()
  ck(adv.tier == ZG and adv.stage == 1, "Auto-advance goes from Stratholme to Zul'Gurub: " .. adv.tier)
  ck(T:AdvCanGoTo(ZG, 1) and not T:AdvCanGoTo(MC, 1), "Zul'Gurub open, Molten Core after it")
  local A = {}
  for _, a in ipairs(T.ACHIEVEMENTS) do A[a.id] = a end
  ck(A.adv12.goal == 23 and A.adv28.goal == 28 and not T:AchievementHidden(A.skin_ach_zg), "achievements as before")
  local raidAll
  for _, a in ipairs(T.CLASS_ACHIEVEMENTS) do if a.id == "c_raidall" then raidAll = a end end
  ck(T:ClassAchGoal(raidAll, "WARRIOR") == 7, "seven raids")
  adv.best = last(NAXX)
  local hasZG = false
  for _, ti in ipairs(T:RaidTiers("WARRIOR", true)) do if ti == ZG then hasZG = true end end
  ck(hasZG, "Zul'Gurub's epics in raid chests again")
  ck(T:RollBossLoot(ZG, 6) ~= nil, "Hakkar's loot rolls again")
  local placed = false
  for _, p in ipairs(T:GroupExpPlaces()) do if p.key == "zg" then placed = true end end
  ck(placed, "a party place again")
  local listed = false
  for _, c in ipairs(T:CompanionList()) do if c.key == "zulpanther" then listed = true end end
  ck(listed, "the panther on the list again")
  ck(T.DevZonesCleared("WARRIOR") == 28, "28 zones to share")
'''


def _switch(seed, load_addon):
    g = load_addon.__globals__
    root = g["ROOT"]
    flagged, lines = _flagged(load_addon)
    if len(flagged) != 1 or 'key = "zg"' not in lines[flagged[0]]:
        raise AssertionError("Adventure without Zul'Gurub, the switch: one flagged row, Zul'Gurub's: %r" % flagged)
    tmp = tempfile.mkdtemp(prefix="tcf_zg_")
    try:
        for name in os.listdir(root):
            if name != "GearData.lua":
                os.symlink(os.path.join(root, name), os.path.join(tmp, name))
        # the one-line switch: the flag off Zul'Gurub's row
        lines[flagged[0]] = lines[flagged[0]].replace(FLAG, "")
        open(os.path.join(tmp, "GearData.lua"), "w", encoding="utf-8").write("".join(lines))
        g["ROOT"] = tmp
        try:
            lua = load_addon()
        finally:
            g["ROOT"] = root
        lua.execute("math.randomseed(%d)" % seed)
        run(lua, SWITCH, "the switch")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
