# 2.0: the raid loot rules (Raids.lua, AdventureRewards.lua, Adventure.lua, Core.lua). Checks:
#   - the gate: the ladder step a cat has opened (0 before Naxxramas is cleared, Tier 4 with its clear, each
#     next tier with the clear of the tier before's last zone), and Adventure's path into Karazhan
#   - first kills, every raid (Classic's too): a boss that isn't the raid's last gives no gear, a Raider's Hoard
#     about 1 in 5 times, else 5 Prize Tickets; a wing's last boss is not the raid's last; the raid's last boss
#     gives one piece of smart loot; clearing a first wing gives TapCoins and no Hoard, the last wing a Hoard;
#     a new raid zone's first clear pays 1,000 TapCoins, another class 250 (db.raidsCleared)
#   - weekly loot: each boss's first kill of the realm week rolls 25%, plus 15% for each miss in a row (100% at
#     5 misses); a hit gives a piece and resets the misses; a boss rolls once a week; the misses carry over
#     the reset; a boss with nothing left for the class doesn't roll; Classic raids roll too
#   - smart loot: only the class's own armour type (cloaks for all), never a piece the cat has; a tier token
#     becomes the class's set piece (half of a token boss's loot; a hybrid's for the way it fights now); a piece
#     made for another class doesn't end the misses in a row
#   - the Raider's Hoard clock: 8 hours then 2 more past Naxxramas, Classic raids keep 3 + 1; a Hoard holds gear
#     of the tier it came from (Classic raids' and old saves' Hoards: Classic gear)
#   - Heroic Caches and Strongboxes at 60: raid epics from the tier before the cat's current one (Classic's
#     while it is in Tier 4), a Legendary roll's raid epic the same
#   - repeat kills in the new tiers: a piece 1 kill in 5,000 (shared by the boss's pieces)
#   - gear sale: raid gear sells as if item level 92 at most
#   - test tools: the raid boosts and the weekly reset
LUA = r'''
local T = TapCatForever
local bad = {}
local function ck(c, m) if not c then bad[#bad + 1] = m end end
T.Print = function() end
T.RefreshAll = function() end
T.ShowLootReveal = nil
local function idx(key) for i, t in ipairs(T.TIERS) do if t.key == key then return i end end end
local NAXX, KARA1, KARA2, GRUUL, MAG, SSC, TK, BT2, SWP, MC = idx("naxx"), idx("kara1"), idx("kara2"), idx("gruul"), idx("mag"), idx("ssc"), idx("tk"), idx("bt2"), idx("swp"), idx("mc")
local function last(ti) return T.AdvStageCode(ti, T:AdvStages(ti)) end
T:SetClass("WARRIOR")
local cd = T:CD("WARRIOR")
cd.level = 60
local adv = cd.adv

-- the gate
adv.best = last(NAXX) - 1
ck(T:RaidStepOpen() == 0, "no tier open before Naxxramas is cleared")
ck(not T:AdvCanGoTo(KARA1, 1), "Karazhan closed before Naxxramas is cleared")
adv.best = last(NAXX)
ck(T:RaidStepOpen() == 1, "Tier 4 opens with Naxxramas's clear")
ck(T:AdvCanGoTo(KARA1, 1), "Karazhan open after Naxxramas")
ck(not T:AdvCanGoTo(SSC, 1), "Serpentshrine closed in Tier 4")
adv.best = last(MAG)
ck(T:RaidStepOpen() == 2, "Tier 5 opens with Magtheridon's Lair's clear")
ck(T:AdvCanGoTo(SSC, 1), "Serpentshrine open")
adv.best = last(BT2)
ck(T:RaidStepOpen() == 4, "Tier 6.5 opens with Black Temple's clear")
ck(T.AdvNextTier(NAXX) == KARA1, "Naxxramas leads to Karazhan")
ck(T:AdvAutoLevel(KARA1) == 60, "Auto-advance goes at level 60")

-- first kills: record the chests and tickets
local chests, clearChests = {}, {}
local realAward, realTickets = T.AwardChest, T.AwardChestOrTickets
T.AwardChest = function(self, key, src) chests[#chests + 1] = key; clearChests[#clearChests + 1] = tostring(src) .. ":" .. key end
T.AwardChestOrTickets = function(self, key, src, kind) chests[#chests + 1] = key; return key end
local function firstKill(ti, bi, n)
  local hoard, tickets, gear = 0, 0, 0
  local t = T.TIERS[ti]
  for i = 1, n do
    chests = {}
    T:Bag("WARRIOR")
    local before = 0
    for _, c in pairs(T:Bag("WARRIOR")) do before = before + c end
    local m = { name = t.bosses[bi][1], boss = bi, final = bi == #t.bosses }
    T:AdvFirstKillReward(ti, m)
    local after = 0
    for _, c in pairs(T:Bag("WARRIOR")) do after = after + c end
    gear = gear + (after - before)
    for _, k in ipairs(chests) do if k == "raid" then hoard = hoard + 1 elseif k == "pouch" then tickets = tickets + 1 end end
    cd.bag = {}
  end
  return hoard, tickets, gear
end
for _, case in ipairs({ { KARA1, 1 }, { KARA1, 6 }, { MC, 1 }, { SSC, 3 } }) do
  local h, tk, g = firstKill(case[1], case[2], 600)
  local name = T.TIERS[case[1]].bosses[case[2]][1]
  ck(g == 0, name .. " (not the raid's last boss) gives no gear on its first kill: " .. g)
  ck(h + tk == 600, name .. " gives a Hoard or Prize Tickets every time")
  ck(h > 600 * 0.14 and h < 600 * 0.26, name .. " gives a Raider's Hoard about 1 in 5 times: " .. h)
end
for _, case in ipairs({ { KARA2, 6 }, { MC, #T.TIERS[MC].bosses }, { SWP, 6 } }) do
  local h, tk, g = firstKill(case[1], case[2], 50)
  local name = T.TIERS[case[1]].bosses[case[2]][1]
  ck(g == 50, name .. " (the raid's last boss) gives one piece each first kill: " .. g)
  ck(h == 0 and tk == 0, name .. " first kill gives no chest itself (the clear does)")
end
ck(T:AdvFirstKillText(KARA1, true) == T.ADV_FIRST.raid.text, "a first wing's last boss isn't the raid's last")
ck(T:AdvFirstKillText(KARA2, true) == T.ADV_FIRST_FINAL_RAID_TEXT, "Karazhan's last boss")

-- zone clears (TCF:AdvMobKilled): coins and the Hoard
T.db.raidsCleared = nil
local function clear(ti)
  chests, clearChests = {}, {}
  adv.tier, adv.stage = ti, T:AdvStages(ti)
  adv.cleared = adv.cleared or {}
  adv.cleared[last(ti)] = nil
  local c0 = T.db.coins or 0
  local pack = T:AdvPack(ti, adv.stage)
  T:AdvMobKilled(pack[1])
  -- the clear's own Hoard (a boss's first kill may give one of its own: 20%)
  local hoard = false
  for _, k in ipairs(clearChests) do if k == T.TIERS[ti].name .. " cleared:raid" then hoard = true end end
  return (T.db.coins or 0) - c0, hoard
end
local coins, hoard = clear(KARA1)
ck(coins == 1000 and not hoard, "Karazhan's first wing: 1,000 TapCoins and no Hoard (" .. coins .. ", " .. tostring(hoard) .. ")")
coins, hoard = clear(KARA2)
ck(coins == 1000 and hoard, "Karazhan's last wing: 1,000 TapCoins and a Hoard (" .. coins .. ", " .. tostring(hoard) .. ")")
ck(T.db.raidsCleared and T.db.raidsCleared.kara1 and T.db.raidsCleared.kara2, "db.raidsCleared keeps the zones")
T:SetClass("MAGE"); T:CD("MAGE").level = 60
local mcd = T:CD("MAGE")
mcd.adv.best = last(NAXX)
adv = mcd.adv
coins = clear(KARA1)
ck(coins == 250, "another class's first clear: 250 TapCoins (" .. coins .. ")")
T:SetClass("WARRIOR"); adv = cd.adv
T.AwardChest, T.AwardChestOrTickets = realAward, realTickets

-- weekly loot
local week = 1000
T.QuestWeekKey = function() return week end
cd.raidWeek = nil   -- (the zone clears above already rolled their last bosses this week)
local rw = T:RaidWeek()
ck(rw.misses == 0 and next(rw.rolled) == nil, "weekly state starts empty")
local function rate(misses, n)
  local hits = 0
  for i = 1, n do
    cd.bag = {}
    rw = T:RaidWeek()
    rw.rolled = {}
    rw.misses = misses
    local pack = T:AdvPack(KARA1, 2)
    local got = T:RaidWeeklyRoll(KARA1, pack[1])
    if got then
      hits = hits + 1
      if T:GearSuits(got, "WARRIOR") then ck(rw.misses == 0, "a hit resets the misses")
      else ck(rw.misses == misses, "a piece made for another class doesn't end the misses in a row") end
    else
      ck(rw.misses == misses + 1, "a miss adds one")
    end
  end
  return hits / n
end
local r0, r2, r5 = rate(0, 800), rate(2, 400), rate(5, 50)
ck(r0 > 0.20 and r0 < 0.30, "weekly roll about 25%: " .. r0)
ck(r2 > 0.48 and r2 < 0.62, "two misses in a row: about 55%: " .. r2)
ck(r5 == 1, "five misses: a sure piece: " .. r5)
-- once a week, the misses carry over the reset
cd.bag = {}
rw = T:RaidWeek(); rw.rolled = {}; rw.misses = 3
local p = T:AdvPack(KARA1, 4)
T:RaidWeeklyRoll(KARA1, p[1])
local m1 = rw.misses
ck(T:RaidWeeklyRolled(KARA1, 2), "the boss is marked rolled this week")
ck(T:RaidWeeklyRoll(KARA1, p[1]) == nil and rw.misses == m1, "a second kill the same week doesn't roll")
week = week + 7 * 86400
rw = T:RaidWeek()
ck(not T:RaidWeeklyRolled(KARA1, 2), "a new week rolls again")
ck(rw.misses == m1, "the misses in a row carry over the reset")
-- smart loot
local wrong, owned = 0, 0
local plate = { cloth = 1, leather = 1, mail = 1 }
for ti = KARA1, SWP do
  for bi = 1, #T.TIERS[ti].bosses do
    for _, e in ipairs(T:RaidBossLoot(ti, bi, "WARRIOR")) do
      local it = e[1]
      if plate[it.sub] and it.slot ~= "BACK" then wrong = wrong + 1 end
      if not T:GearUsable(it, "WARRIOR") then wrong = wrong + 1 end
    end
  end
end
ck(wrong == 0, "smart loot: only plate and what a Warrior can use (" .. wrong .. " wrong)")
local list = T:RaidBossLoot(KARA2, 6, "WARRIOR")
local tokenPiece
for _, e in ipairs(list) do if e[3] then tokenPiece = e[1] end end
ck(tokenPiece and tokenPiece.setPiece and tokenPiece.cls == "WARRIOR" and tokenPiece.slot == "HEAD", "Prince Malchezaar's token becomes a Warrior helm")
local tokW, allW = 0, 0
for _, e in ipairs(list) do allW = allW + e[2]; if e[3] then tokW = tokW + e[2] end end
ck(math.abs(tokW / allW - 0.5) < 1e-6, "a token boss's set piece is half of its loot for the class: " .. tokW / allW)
-- a hybrid gets the set piece of the way it fights now, not the other one once it has that
T:SetClass("DRUID"); T:CD("DRUID").level = 60
local dl = T:RaidBossLoot(KARA2, 6, "DRUID")
local dPiece
for _, e in ipairs(dl) do if e[3] then dPiece = e[1] end end
ck(dPiece and dPiece.setPiece and dPiece.cls == "DRUID", "Prince's token becomes a Druid helm")
if dPiece then
  T:Bag("DRUID")[dPiece.id] = 1
  local again
  for _, e in ipairs(T:RaidBossLoot(KARA2, 6, "DRUID")) do if e[3] then again = e[1] end end
  ck(not again, "the Druid that has its helm isn't handed the other role's: " .. tostring(again and again.name))
  T:Bag("DRUID")[dPiece.id] = nil
end
T:SetClass("WARRIOR")
if tokenPiece then
  T:Bag("WARRIOR")[tokenPiece.id] = 1
  for _, e in ipairs(T:RaidBossLoot(KARA2, 6, "WARRIOR")) do ck(e[1].id ~= tokenPiece.id, "a piece the cat has isn't offered again") end
end
-- nothing left: no roll and no miss
local bag = T:Bag("WARRIOR")
for _, e in ipairs(T:RaidBossLoot(GRUUL, 1, "WARRIOR")) do bag[e[1].id] = 1 end
for i = 1, 5 do for _, e in ipairs(T:RaidBossLoot(GRUUL, 1, "WARRIOR")) do bag[e[1].id] = 1 end end
ck(#T:RaidBossLoot(GRUUL, 1, "WARRIOR") == 0, "everything owned")
rw = T:RaidWeek(); local mm = rw.misses
ck(T:RaidWeeklyRoll(GRUUL, T:AdvPack(GRUUL, 2)[1]) == nil and rw.misses == mm, "nothing left: no roll, no miss")
-- Classic raids roll too
cd.bag = {}
rw.rolled = {}; rw.misses = 5
local mcp = T:AdvPack(MC, 2)
local got = T:RaidWeeklyRoll(MC, mcp[1])
ck(got and got.tier == MC, "Molten Core's weekly roll gives its loot")

-- the Raider's Hoard clock and contents
local lo, ramp = T.RaidHoardClock(T.TIERS[KARA1])
ck(lo == 8 * 3600 and ramp == 2 * 3600, "Hoard clock past Naxxramas: 8 + 2 hours")
lo, ramp = T.RaidHoardClock(T.TIERS[NAXX])
ck(lo == 3 * 3600 and ramp == 3600, "Classic raids keep 3 + 1 hours")
adv.tier = KARA1
adv.chestClock = 9 * 3600
local c = T:AdvChestChances(KARA1)
ck(math.abs(c - 0.5) < 1e-6, "an hour into the ramp: 50% (" .. c .. ")")
adv.best = last(MAG)   -- Tier 5 open
cd.bag = {}
-- a Hoard holds gear of the tier it came from: one from Molten Core (or any Hoard not from the new tiers, such as
-- one already in the bag before 2.0) holds Classic gear even with Tier 5 open; Magtheridon's holds Tier 4's
T.AwardChest = realAward
T.Print, T.RefreshAll, T.PlayChestReel, T.ShowLootReveal = function() end, function() end, nil, nil
local function inSet(list) local o = {}; for _, ti in ipairs(list) do o[ti] = true end; return o end
cd.raidHoards = nil
T.openHoardStep, T.lastHoardStep = nil, nil
local classic = inSet(T:RaidTiers("WARRIOR"))
ck(classic[MC] and classic[NAXX] and not classic[KARA1] and not classic[SSC], "a Classic Hoard (or an old save's) rolls from the Classic raids, Tier 5 open")
T:AwardRaidHoard(MC, "Molten Core cleared")
ck(not cd.raidHoards or not next(cd.raidHoards), "a Hoard from Molten Core isn't a new tier's")
T:AwardRaidHoard(MAG, "Magtheridon's Lair cleared")
T:AwardRaidHoard(SSC, "Serpentshrine Cavern cleared")
ck(cd.raidHoards[1] == 1 and cd.raidHoards[2] == 1, "Magtheridon's and Serpentshrine's Hoards keep their tiers")
local inStep = inSet(T:RaidTiers("WARRIOR"))
ck(inStep[SSC] and inStep[TK] and not inStep[KARA1] and not inStep[NAXX], "the next Hoard opened is Serpentshrine's (Tier 5)")
local seen = {}
T.db.keys = T.db.keys
local function openOne()
  local before = {}
  for id, c in pairs(T:Bag("WARRIOR")) do before[id] = c end
  T:OpenChest("raid", true)
  for id, c in pairs(T:Bag("WARRIOR")) do if c > (before[id] or 0) then return T.GEAR[id] end end
end
local hoards = T:ChestsOf("raid", "WARRIOR")
ck(hoards >= 3, "three Hoards in the bag: " .. hoards)
-- (the Hoards left after these three are Classic ones too)
for i = 1, hoards - 3 do T:TakeChest("raid", "WARRIOR") end
local e1, e2, e3 = openOne(), openOne(), openOne()
ck(e1 and T.TIERS[e1.tier].step == 2, "Serpentshrine's Hoard holds Tier 5 gear: " .. tostring(e1 and e1.name))
ck(e2 and T.TIERS[e2.tier].step == 1, "Magtheridon's Hoard holds Tier 4 gear: " .. tostring(e2 and e2.name))
ck(e3 and not T.TIERS[e3.tier].step and T.TIERS[e3.tier].raid, "Molten Core's Hoard holds Classic raid gear: " .. tostring(e3 and e3.name))
ck(not next(cd.raidHoards), "no recorded Hoards left")
-- a recorded Hoard that left the bag some other way is forgotten
T:AwardRaidHoard(SSC, "x"); T:TakeChest("raid", "WARRIOR")
T.lastHoardStep = nil
ck(T:RaidHoardTake("WARRIOR") == 0 and not next(cd.raidHoards), "a recorded Hoard no longer in the bag is forgotten")
T.lastHoardStep = nil

-- Heroic Caches and Strongboxes at 60: the tier before the current one
local function poolSteps()
  local seen = {}
  for _, it in ipairs(T:ChestGearPool("WARRIOR", 60, 4)) do
    local t = T.TIERS[it.tier or 0]
    seen[t and t.step or 0] = true
  end
  return seen
end
adv.best = last(NAXX)   -- Tier 4
local s = poolSteps()
ck(s[0] and not s[1] and not s[2], "in Tier 4: Classic epics only")
adv.best = last(TK)      -- Tier 6 open
s = poolSteps()
ck(s[2] and not s[1] and not s[3], "in Tier 6: Tier 5 epics")
local allT = T:RaidTiers("WARRIOR", true)
local okAll = true
for _, ti in ipairs(allT) do if T.TIERS[ti].step ~= 2 then okAll = false end end
ck(#allT > 0 and okAll, "a Legendary roll's raid epic in Tier 6: Tier 5")

-- repeat kills: 1 in 5,000 a kill, shared by the pieces
cd.bag = {}
local ft, total = T:AdvFarmTable(KARA2, 6, "WARRIOR")
ck(#ft > 0, "Prince has repeat loot")
ck(math.abs(total - 1 / 5000) < 1e-9, "a repeat kill drops a piece 1 time in 5,000: " .. total)
local sum = 0
for _, e in ipairs(ft) do sum = sum + e[2]; ck(e[2] > 0 and e[2] < 1 / 5000, "each piece a share of it") end
ck(math.abs(sum - 1 / 5000) < 1e-9, "the shares add up")
local cft = T:AdvFarmTable(NAXX, 6, "WARRIOR")
ck(#cft > 0, "Classic farm table unchanged")

-- sale price
local naxxEpic = T.BOSS_LOOT[NAXX][6][1]
ck(T:GearSellValue(naxxEpic) == 2 * math.floor(naxxEpic.ilvl * 1.0), "Naxxramas gear sells as before")
local kp = T.BOSS_LOOT[KARA1][1][1]
ck(T:GearSellValue(kp) == 184, "Tier 4 gear sells as item level 92 (" .. T:GearSellValue(kp) .. ")")

-- test tools
local have = {}
for _, b in ipairs(T.TEST_BOOSTS) do have[b.key] = true end
for _, k in ipairs({ "raidst4", "raidst5", "raidst6", "raidst65", "raidsgear", "raidsweek", "raidsluck", "raidshoard" }) do ck(have[k], "boost " .. k) end
ck(T.TEST_WEEK_RESETS.raids, "the weekly reset is registered")
rw = T:RaidWeek(); rw.rolled[123] = true
T.TEST_WEEK_RESETS.raids(T)
ck(next(T:RaidWeek().rolled) == nil, "the test week reset clears the rolls")
return table.concat(bad, "; ")
'''


def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(LUA)
    if r:
        raise AssertionError("raid loot: " + r)
    print("raid loot section: all checks passed")
