#!/usr/bin/env python3
"""Professions economy simulations, run on the real addon code (mocked WoW API, see test_harness.py).

  python3 tools/trade_sim.py [hours]
      The idle tycoon of the current class's family (the test cat is a Mage: Tailoring cloth spots):
      1 key press/second, greedy buying every 5 s, for `hours` of online play (default 12).

  python3 tools/trade_sim.py --parity [hours_online_per_day] [days]
      Plays the same player (same random numbers) once as a Warrior (Mining), a Rogue (Skinning)
      and a Mage (Tailoring), online N hours a day and idle the rest, and compares Trade Gold,
      lifetime gold, spots and materials. They must be identical (exit code 1 if not).

  python3 tools/trade_sim.py --craft [hours_online_per_day ...] [--days N] [--attentive] [--grinder]
      How long a normal player takes to level Blacksmithing, Leatherworking and Tailoring 1 -> 300.
      The player is online N hours a day (default 1, 2 and 4) and idle the rest (helpers keep working
      offline; a daily login collects the full day, the cap is 24 h).
      Casual player (default): looks at the Professions window every 15 minutes while online; then it
      buys everything affordable (upgrades, helpers, spots), restarts spots without a helper and
      crafts. It clicks the hand tool 20% of the online time.
      --attentive: buys every 5 s and clicks the tool whenever it is ready (the best case).
      Crafting: always the gear recipe with the best skill-up chance, and among those the cheapest in
      hours of production; it also crafts after each idle stretch. Crafted gear is sold once a day
      (Trade Gold). The skill-up chances are the real ones (TCF.SkillUpChance): grey recipes (50+
      below its skill) never give a point since 1.6. --grinder also crafts grey recipes when they are
      cheaper per expected skill point, using the grey chance measured from the real TCF:ProfSkillUp
      (0 since 1.6, so it changes nothing now).
      No prestige is modelled (a prestige resets the spots, so a player who sells the business
      levels more slowly) and nothing else spends the materials (cosmetics, First Aid, Cooking).

  python3 tools/trade_sim.py --speed [hours_online_per_day] [days] [--nospots] [--clicker] [--nospeed]
      The long game with selling (1.6): one cat online N hours a day (default 2) for D days (default
      42), idle the rest, buying greedily every 5 s, and selling the business at the end of a day
      whenever the sale would at least double its Renown. Hand speed levels are bought when one
      costs at most a quarter of the Trade Gold in hand. Prints, per week, Trade Gold earned in
      total, Renown, sales, hand speed and the spots owned, and the day each hand speed level, each
      later spot (7-9), each profession unlock and the materials for each Tailoring and First Aid
      cosmetic (all gathered cloth kept, nothing else spends it) was reached. --nospots plays without spots 7-9
      (the 1.5 economy) to compare. --clicker clicks the tool as fast as its cooldown allows for the
      whole online time (an upper bound: nobody clicks for 2 hours straight). --nospeed never buys
      hand speed.

  python3 tools/trade_sim.py --renown [--good | --casual] [--hours H] [--days D] [--click C] [--k K] [--step S] [--trace]
                            [--monument SHARE] [--montrace] [--fish]
      (1.8.0) How fast Renown grows for one cat that plays the whole business: the hand tool clicked
      whenever it is ready on the spot that pays most per click (a glint or rich spot first, the
      stash when one turns up, never during a patrol), the next hand tool upgrade (TCF:ToolUpgrade:
      one level since 1.9.3; 1.8.0 to 1.9.2 jumped to the next level that added something) bought whenever it costs at most a
      fifth of the Trade Gold in hand, upgrades, helpers and spots bought every 5 s, every Renown
      shop perk and Prosperity bought after each sale, and the business sold (checked every 5
      minutes) whenever the sale gives at least K times its Renown (default 1: it doubles). The
      Monument: after the first sale, every 5 s a quarter (SHARE, default 0.25; 0 for none) of the
      Trade Gold earned since the last look, out of what is left after buying, and all of the Trade
      Gold in hand before each sale. Offline time is the game's own login catch-up (24 h cap).
      --good (default): 3 h online a day, clicking all of it, 30 days. --casual: 2 h a day,
      clicking 30% of it. Prints Renown, Trade Gold earned, sales, tool level, spots and Monument
      tier on days 1, 2, 3, 5, 7, 10, 14, 21, 25, 30, 45, 60, 90, 120, 150, 180, 240, 300 and 365,
      the day Cooking's 50Qa is first earned in total and first earned in one run, the day each
      Monument look's tier is reached and the TapCoins its tiers paid. --montrace prints a line a
      day (MON day, earned in total, poured, tier, tiers paid). About 3 to 5 minutes for 30 good
      days, 4 s a day after that.
      The investigation behind 1.8.0's Renown fix used this model (hand tool clicks were most of
      the Trade Gold, so a balance run without them is far too slow).
      (1.9.1) Auto fishing is on in every run (the cat fishes by itself once Fishing is learned).
      --fish: the player also fishes at the best open spot, hires and upgrades Pip the Fishing Buddy
      whenever it can (checked with the other buying), and sells the fish Pip doesn't need next. Prints
      what auto fishing and Pip paid (and the fish sold) as a share of all Trade Gold earned, and the
      day each Pip level was bought. Fishing by hand is not played (see notes/1.9.1/fishing.md).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_harness as H

# ---------------------------------------------------------------- the original tycoon run
SIM = r'''
local TCF = TapCatForever
local hours = ...
local ps = TCF:ProfState()
local fam = TCF:MainProf()
for k = 1, 4 do _clock = _clock + 2; TCF:GatherClick(fam, 1) end
TCF:BuyOp(fam, 1, 1)
local marks, out = { 0.5, 1, 2, 4, 8, 12, 24, 48 }, {}
local mi = 1
local t = 0
local unlockAt = {}
while t < hours * 3600 do
  for k = 1, 20 do TCF:ProfTap(); _clock = _clock + 0.25; TCF:ProfAdvance(0.25) end  -- 5 seconds
  t = t + 5
  TCF:GatherClick(fam, 1)
  for i = 1, 6 do TCF:RunOp(fam, i) end
  for _, u in ipairs(TCF.UPGRADES[fam]) do if not ps.upgrades[u.id] and u.cost <= ps.gold then TCF:BuyUpgrade(u.id) end end
  for i = 1, 6 do TCF:HireForeman(fam, i) end
  for i = 6, 1, -1 do TCF:BuyOp(fam, i, "max") end
  for _, p in ipairs(TCF.PROFESSIONS) do
    if p.renown > 0 and not unlockAt[p.key] and TCF:RenownOnReset() >= p.renown then unlockAt[p.key] = t / 3600 end
  end
  if t >= marks[mi] * 3600 then
    local o = ps.ops[fam]
    local m = TCF.FAMILIES[fam].ops
    out[#out + 1] = string.format("%5.1fh lifetime %-9s %s %d/%d/%d/%d/%d/%d  renown-on-reset %d  %s %d %s %d",
      marks[mi], TCF.FormatBig(ps.lifetime), fam, o[1].n, o[2].n, o[3].n, o[4].n, o[5].n, o[6].n, TCF:RenownOnReset(),
      m[5][2], ps.mats[m[5][2]] or 0, m[6][2], ps.mats[m[6][2]] or 0)
    mi = mi + 1
    if not marks[mi] then break end
  end
end
for k, v in pairs(unlockAt) do out[#out + 1] = string.format("first sale would unlock %s after %.1fh", k, v) end
return table.concat(out, "\n")
'''

# ---------------------------------------------------------------- shared player model
PLAYER = r'''
local TCF = TapCatForever
local P = {}
_SIMP = P
-- quiet and fast: no chat lines, sounds, loot notices or window refreshes in a simulation
TCF.Print = function() end
TCF.PlaySound = function() end
TCF.RefreshAll = function() end
TCF.ShowLootReveal = function() end
TCF.MarkDirty = function() end

function P.start(class, seed)
  TCF:SetClass(class)
  TCF:CD().trade = nil   -- a fresh trade for this class's cat
  P.s = TCF:ProfState()
  P.fam, P.craft = TCF:MainProf(), TCF:CraftProf()
  P.ops = P.s.ops[P.fam]
  math.randomseed(seed or 1)
  P.t = 0          -- real seconds since the start
  P.online = 0     -- online seconds since the start
end

local function allAutomated()
  if P.clicker then return false end   -- a clicker plays second by second
  for i = 1, #P.ops do local o = P.ops[i]; if o.n > 0 and not o.mgr then return false end end
  return P.ops[1].n > 0
end

-- greedy buying, as tools/trade_sim.py always did: upgrades, helpers, then spots (best first).
-- (1.8.0) Hand tool levels too, whenever one costs at most a fifth of the Trade Gold in hand: the
-- hand tool is a big part of the income, and a balance run without it is far too slow.
local function buy()
  local s, fam = P.s, P.fam
  for _, u in ipairs(TCF.UPGRADES[fam]) do if not s.upgrades[u.id] and u.cost <= s.gold then TCF:BuyUpgrade(u.id) end end
  for i = 1, #P.ops do if not P.ops[i].mgr and P.ops[i].n > 0 then TCF:HireForeman(fam, i) end end
  for guard = 1, 200 do
    if TCF:ToolUpgradeCost(fam) <= 0.2 * s.gold then TCF:UpgradeTool(fam) else break end
  end
  for i = #P.ops, 1, -1 do TCF:BuyOp(fam, i, "max") end
end

-- (1.8.0) the spot whose click pays most now (the first spot works from the start)
local function bestSpot()
  local best, bestGold = 1, -1
  for i = 1, #P.ops do
    if i == 1 or P.ops[i].n > 0 then
      local g = TCF:ToolGold(P.fam, i)
      if g > bestGold then best, bestGold = i, g end
    end
  end
  return best
end
P.bestSpot = bestSpot

-- online play for `sec` seconds. every = how often (seconds) the player looks at the Professions
-- window: buys, restarts spots without a helper and runs onCheck() (crafting). click = share of
-- the online time the tool is clicked whenever it is ready (an attentive player 1, a casual one less).
function P.play(sec, onCheck, every, click)
  local fam = P.fam
  every, click = every or 5, click or 1
  local done, nextCheck = 0, 0
  while done < sec do
    local dt = allAutomated() and 5 or 1
    _clock = _clock + dt
    if click >= 1 or (done % 100) < click * 100 then
      -- the tool on the spot that pays most per click
      local best = bestSpot()
      TCF:GatherClick(fam, best)
      -- P.clicker: clicks as fast as the cooldown allows (several clicks in one step)
      if P.clicker then
        local extra = math.floor(dt / TCF:ToolCooldown(fam)) - 1
        for _ = 1, extra do TCF.toolNext[fam] = 0; TCF:GatherClick(fam, best) end
      end
    end
    local check = done >= nextCheck
    if check or every <= 5 then
      for i = 1, #P.ops do local o = P.ops[i]; if o.n > 0 and not o.mgr and not o.run then TCF:RunOp(fam, i) end end
    end
    TCF:ProfAdvance(dt)
    done = done + dt; P.t = P.t + dt; P.online = P.online + dt
    if check then
      nextCheck = nextCheck + every
      buy()
      if onCheck then onCheck() end
    end
  end
end

-- idle for `sec` seconds: what a login after that time gives (helpers only, 24 h cap)
function P.idle(sec)
  TCF:ProfAdvance(math.min(sec, TCF.PROF_OFFLINE_CAP), true)
  P.t = P.t + sec
end
'''

PARITY = r'''
local P = _SIMP
local TCF = TapCatForever
local class, online, days = ...
P.start(class, 4242)
for d = 1, days do
  P.play(online * 3600, nil, 5, 1)
  P.idle((24 - online) * 3600)
end
local s = P.s
local mats = {}
for i, o in ipairs(TCF.FAMILIES[P.fam].ops) do mats[i] = string.format("%d", s.mats[o[2]] or 0) end
local n = {}
for i = 1, 6 do n[i] = P.ops[i].n end
return P.fam, s.gold, s.lifetime, TCF:GatherIncome(P.fam), table.concat(n, "/"), table.concat(mats, "/")
'''

CRAFT = r'''
local P = _SIMP
local TCF = TapCatForever
local class, online, maxDays, grinder, every, click = ...
P.start(class, 99)
local s, craft = P.s, P.craft
-- the skill-up chance of a grey recipe, measured from the real TCF:ProfSkillUp
local ups, N = 0, 4000
for k = 1, N do s.skill[craft] = 200; if TCF:ProfSkillUp(craft, 1) then ups = ups + 1 end end
s.skill[craft] = nil
local grey = ups / N
local recipes = {}
for _, r in ipairs(TCF.RECIPES[craft]) do if r.gear then recipes[#recipes + 1] = r end end
local tierOf = {}
for i, o in ipairs(TCF.FAMILIES[P.fam].ops) do tierOf[o[2]] = i end
local function chance(skill, need)
  local c = TCF.SkillUpChance(skill, need)   -- the real curve (Professions.lua)
  if c == 0 and grinder then return grey end
  return c
end
local function matRate(tier)   -- materials a second from that spot (helper or not)
  local i = tier
  if P.ops[i].n < 1 then return 1e-6 end
  return TCF:OpMatsPerCycle(P.fam, i) / TCF:OpCycleTime(P.fam, i)
end
local crafts, goldBack, marks, firstGear = 0, 0, {}, nil
local MARKS = { 25, 75, 125, 175, 230, 275, 300 }
local function note()
  local sk = TCF:ProfSkill(craft)
  for _, m in ipairs(MARKS) do if sk >= m and not marks[m] then marks[m] = { P.t, P.online } end end
end
local function craftAll()
  for guard = 1, 5000 do
    local sk = TCF:ProfSkill(craft)
    if sk >= 300 then return end
    local best, bestKey
    for _, r in ipairs(recipes) do
      if r.skill <= sk then
        local ch = chance(sk, r.skill)
        if ch > 0 and TCF:CanCraft(r) then
          local cost = 0
          for m, n in pairs(r.mats) do cost = cost + n / matRate(tierOf[m]) end
          -- normal player: best chance first, then cheapest; grinder: cheapest per expected point
          local key = grinder and (cost / ch) or (-ch * 1e15 + cost)
          if not bestKey or key < bestKey then best, bestKey = r, key end
        end
      end
    end
    if not best then return end
    TCF:Craft(best)
    crafts = crafts + 1
    if not firstGear then firstGear = { P.t, P.online } end
    note()
  end
end
local function sellCrafted()
  for id, n in pairs(TCF:Bag()) do
    local it = TCF.GEAR[id]
    if it and it.crafted then local _, g = TCF:SellGear(id, true); goldBack = goldBack + (g or 0) end
  end
end
local day = 0
while day < maxDays and TCF:ProfSkill(craft) < 300 do
  day = day + 1
  P.play(online * 3600, craftAll, every, click)
  craftAll(); sellCrafted()
  P.idle((24 - online) * 3600)
  craftAll()
end
sellCrafted()
local out = {}
local function when(m)
  if not m then return "not reached" end
  local t, on = m[1], m[2]
  local real = t < 2 * 3600 and string.format("%.0f min", t / 60) or t < 48 * 3600 and string.format("%.1f h", t / 3600) or string.format("day %.1f", t / 86400)
  return string.format("%-10s (%.1f h online)", real, on / 3600)
end
out[#out + 1] = string.format("  first gear crafted: %s", when(firstGear))
for _, m in ipairs(MARKS) do out[#out + 1] = string.format("  skill %3d: %s", m, when(marks[m])) end
out[#out + 1] = string.format("  %d crafts, skill %d after %d days; grey skill-up chance measured %.1f%%; crafted gear sold for %s Trade Gold",
  crafts, TCF:ProfSkill(craft), day, grey * 100, TCF.FormatBig(goldBack))
return table.concat(out, "\n"), marks[300] and marks[300][1] or -1
'''

SPEED = r'''
local P = _SIMP
local TCF = TapCatForever
local online, days, nospots, clicker, nospeed = ...
P.start("MAGE", 777)
P.clicker = clicker
local s, fam = P.s, P.fam
if nospots then TCF.PROF_SPOTS_CAP = 6 end
local hit, out = {}, {}
local function mark(k) if not hit[k] then hit[k] = P.t / 86400 end end
local function speedBuy()
  while not nospeed do
    local c = TCF:SpeedCost(fam)
    if not c or c > s.gold * 0.25 then return end
    TCF:UpgradeSpeed(fam)
    mark("hand speed " .. TCF:SpeedLevel(fam))
  end
end
local function spotsLine()
  local n = {}
  for i = 1, #P.ops do n[#n + 1] = P.ops[i].n end
  return table.concat(n, "/")
end
local sales = 0
for d = 1, days do
  P.play(online * 3600, speedBuy, 5, 1)
  speedBuy()
  for i = 7, #P.ops do if P.ops[i].n > 0 then mark("spot " .. i) end end
  -- when the materials gathered so far (nothing else spends them here) would pay for a cosmetic
  for _, key in ipairs({ P.craft, "firstaid" }) do
    for _, r in ipairs(TCF.RECIPES[key]) do
      if r.cosmetic then
        local ok = true
        for m, n in pairs(r.mats) do if (s.mats[m] or 0) < n then ok = false end end
        if ok then mark("materials for " .. TCF.ITEMS[r.item].name .. " (" .. key .. ")") end
      end
    end
  end
  for _, p in ipairs(TCF.PROFESSIONS) do if p.gold > 0 and s.lifetime >= p.gold then mark(p.name) end end
  -- sell when it at least doubles the Renown
  local gain = TCF:RenownOnReset()
  if gain >= 5 and gain >= s.renown then TCF:PrestigeTrade(); sales = sales + 1 end
  P.idle((24 - online) * 3600)
  if d % 7 == 0 then
    out[#out + 1] = string.format("  week %d: earned %s, Renown %d, %d sales, hand speed %d (%.2fs, %.1f clicks/s), spots %s",
      d / 7, TCF.FormatBig(s.lifetime), s.renown, sales, TCF:SpeedLevel(fam), TCF:ToolCooldown(fam), TCF:ClicksPerSecond(fam), spotsLine())
  end
end
local keys = {}
for k, v in pairs(hit) do keys[#keys + 1] = k end
table.sort(keys, function(a, b) return hit[a] < hit[b] end)
for _, k in ipairs(keys) do out[#out + 1] = string.format("  day %5.1f  %s", hit[k], k) end
return table.concat(out, "\n")
'''

RENOWN = r'''
local P = _SIMP
local TCF = TapCatForever
local hours, days, K, click, step, trace, monShare, monTrace, fish = ...
-- quiet and fast (P.start does the rest)
TCF.ShowLootReveal = function() end
TCF.AwardChest = function() end
TCF.glitchForce = false   -- the 1.6 patch secret stays out of a balance run
-- the clocks: GetTime() is the harness's _clock; time() and GetServerTime() follow it
local T0 = 1700000000
time = function() return math.floor(T0 + _clock) end
GetServerTime = function() return math.floor(T0 + _clock) end
P.start("MAGE", 12345)
local s, fam, ops = P.s, P.fam, P.ops
local NSPOT = TCF:SpotCount()
local visible = {}
for i = 1, NSPOT do visible[i] = i end
local stats = { clicks = 0, clickGold = 0, glints = 0, rich = 0, stash = 0, sales = 0 }
local simT, lastSale, cg0 = 0, 0, 0
local cookTotal, cookRun
local PERKS = { "sharptools", "glints", "keeneye", "helpers", "orders", "rested", "masterwork" }

-- (1.9.1) fishing: what auto fishing and Pip paid, and (--fish) the fish sold and Pip's levels
local fishGold, fishSold, pipDay = 0, 0, {}
if TCF.CatchFish then
  local baseCatch = TCF.CatchFish
  TCF.CatchFish = function(self, who, ...)
    local ps = self:ProfState()
    local l0 = ps.lifetime
    local a, b, c, d = baseCatch(self, who, ...)
    if who then fishGold = fishGold + (ps.lifetime - l0) end
    return a, b, c, d
  end
end
local function tendFishing()
  if not (fish and TCF.FishState and TCF:ProfUnlocked("fishing")) then return end
  for i = #TCF.FISHING_SPOTS, 1, -1 do if TCF:SetFishingSpot(i) then break end end
  local nx = TCF:BuddyNext()
  if nx and TCF:BuyBuddy() then pipDay[nx.level] = simT end
  nx = TCF:BuddyNext()
  for _, sp in ipairs(TCF.FISHING_SPOTS) do
    for _, k in ipairs(sp.fish) do
      local keep = (nx and nx.fish == k) and nx.n or 0
      local n = math.floor((s.mats[k] or 0) - keep)
      if n > 0 then local l0 = s.lifetime; TCF:SellMat(k, n); fishSold = fishSold + (s.lifetime - l0) end
    end
  end
end
local monLife = 0
local function buyAll()
  tendFishing()
  for _, u in ipairs(TCF.UPGRADES[fam]) do if not s.upgrades[u.id] and u.cost <= s.gold then TCF:BuyUpgrade(u.id) end end
  for i = 1, NSPOT do if ops[i].n > 0 and not ops[i].mgr then TCF:HireForeman(fam, i) end end
  for guard = 1, 200 do
    if TCF:ToolUpgradeCost(fam) <= 0.2 * s.gold then TCF:UpgradeTool(fam) else break end
  end
  for i = NSPOT, 1, -1 do TCF:BuyOp(fam, i, "max") end
  -- (1.8.0) the Monument: a share of the Trade Gold earned since the last look (at most what is left
  -- after everything else was bought), once the business has been sold once (a new player needs
  -- every coin for its first spots)
  local earned = s.lifetime - monLife
  monLife = s.lifetime
  if monShare > 0 and (s.renown or 0) > 0 and TCF.MonumentPour and s.gold >= 1 and earned > 0 then
    pcall(TCF.MonumentPour, TCF, math.min(s.gold, earned * monShare))
  end
end
local MONLOOK, monDay = { 1, 5, 10, 15, 20, 25, 30 }, {}
local function noteMonument()
  if not TCF.MonumentTier then return end
  local t = TCF:MonumentTier()
  for _, L in ipairs(MONLOOK) do if not monDay[L] and t >= L then monDay[L] = simT end end
end
local function buyPerks()
  if TCF.BuyRenownPerk then for _, k in ipairs(PERKS) do while TCF:BuyRenownPerk(k) do end end end
  if TCF.BuyHallLegacy and TCF.HallLegacyOpen and TCF:HallLegacyOpen() then
    for guard = 1, 1000 do if not TCF:BuyHallLegacy("prosperity") then break end end
  end
end
local function noteCooking()
  local need = TCF.PROF_BY_KEY.cooking.gold
  if not cookTotal and s.lifetime >= need then cookTotal = simT end
  if not cookRun and (s.runEarned or 0) >= need then cookRun = simT end
end
local function maybeSell()
  local gain = TCF:RenownOnReset()
  if gain < 5 or gain < K * s.renown then return false end
  if TCF.MonumentPour and s.gold >= 1 then pcall(TCF.MonumentPour, TCF, "all") end
  local R0, run0, tl = s.renown, s.runEarned or 0, TCF:ToolLevel(fam)
  if not TCF:PrestigeTrade() then return false end
  stats.sales = stats.sales + 1
  if trace then
    print(string.format("  sale day %.2f: Renown %s -> %s, run %s in %.1f h, tool %d, %.0f%% of the run from clicks",
      simT / 86400, TCF.Commas(R0), TCF.Commas(s.renown), TCF.FormatBig(run0), (simT - lastSale) / 3600, tl,
      100 * (stats.clickGold - cg0) / math.max(1, run0)))
  end
  lastSale, cg0 = simT, stats.clickGold
  buyPerks()
  return true
end

local function online(sec)
  local done, nextBuy, nextSell, nextPick = 0, 0, 0, 0
  local best, stashDone = 1, nil
  while done < sec do
    _clock = _clock + step
    done = done + step; simT = simT + step
    TCF:WorkshopTick(visible, _clock)
    local ev = TCF:WorkshopEvent()
    if ev and ev.kind == "stash" and stashDone ~= ev then
      stashDone = ev
      for k = 1, TCF.STASH_CLICKS do TCF:WorkshopRowClick(fam, ev.i, _clock) end
      stats.stash = stats.stash + 1
    end
    local hiding = ev and ev.kind == "patrol"
    local clicking = click >= 1 or (done % 600) < click * 600 or ops[1].n < 1
    if not hiding and clicking and TCF:ToolReadyIn(fam) <= 0 then
      local target = best
      local gl = TCF:WorkshopGlint()
      if gl and gl.fam == fam and _clock < gl.ends then target = gl.i; stats.glints = stats.glints + 1
      elseif ev and ev.kind == "rich" and _clock < ev.ends then target = ev.i; stats.rich = stats.rich + 1 end
      TCF:WorkshopRowClick(fam, target, _clock)
      local l0 = s.lifetime
      if TCF:GatherClick(fam, target) then stats.clicks = stats.clicks + 1; stats.clickGold = stats.clickGold + (s.lifetime - l0) end
    end
    for i = 1, NSPOT do local o = ops[i]; if o.n > 0 and not o.mgr and not o.run then TCF:RunOp(fam, i) end end
    TCF:ProfAdvance(step)
    if done >= nextBuy then nextBuy = nextBuy + 5; buyAll() end
    if done >= nextPick then nextPick = nextPick + 5; best = P.bestSpot() end
    if done >= nextSell then
      nextSell = nextSell + 300
      noteCooking(); noteMonument()
      if maybeSell() then buyAll(); best = P.bestSpot() end
    end
  end
end
local function offline(sec)
  _clock = _clock + sec
  simT = simT + sec
  TCF:ProfessionsTick(true)   -- the game's own login catch-up (24 h cap)
  noteCooking(); noteMonument()
end

local out = {}
local MARK = { [1] = true, [2] = true, [3] = true, [5] = true, [7] = true, [10] = true, [14] = true, [21] = true, [25] = true, [30] = true,
  [45] = true, [60] = true, [90] = true, [120] = true, [150] = true, [180] = true, [240] = true, [300] = true, [365] = true }
local function spots() local n = {} for i = 1, NSPOT do n[i] = ops[i].n end return table.concat(n, "/") end
for d = 1, days do
  online(hours * 3600)
  offline((24 - hours) * 3600)
  if monTrace and TCF.MonumentState then
    local m = TCF:MonumentState()
    print(string.format("MON %d %.6g %.6g %d %d", d, s.lifetime, m.poured, m.tier, m.paid))
  end
  if MARK[d] or d == days then
    out[#out + 1] = string.format("  day %2d  Renown %10s  earned %9s  next sale %9s  sales %3d  tool %3d (%.1fs a click)  spots %s  Monument %d  Prosperity %d  clicks %.0f%% of the gold",
      d, TCF.Commas(s.renown), TCF.FormatBig(s.lifetime), TCF.FormatBig(TCF:RenownOnReset()), stats.sales, TCF:ToolLevel(fam), TCF:ToolSeconds(fam),
      spots(), TCF.MonumentTier and TCF:MonumentTier() or 0, TCF.HallLegacyRank and TCF:HallLegacyRank("prosperity") or 0,
      100 * stats.clickGold / math.max(1, s.lifetime))
    if trace then print(out[#out]) end
  end
end
local function day(t) return t and string.format("day %.1f", t / 86400) or "not reached" end
if TCF.CatchFish then
  local lv = {}
  for i = 1, #(TCF.BUDDY_LEVELS or {}) do lv[i] = string.format("%d %s", i, day(pipDay[i])) end
  out[#out + 1] = string.format("  Auto fishing%s paid %s (%.1f%% of all earned)%s%s", fish and " and Pip" or "", TCF.FormatBig(fishGold),
    100 * fishGold / math.max(1, s.lifetime), fish and string.format(", the fish sold %s (%.1f%%)", TCF.FormatBig(fishSold), 100 * fishSold / math.max(1, s.lifetime)) or "",
    fish and (", Pip level " .. table.concat(lv, ", level ")) or "")
end
out[#out + 1] = string.format("  Cooking (%s): earned in total %s, earned in one run %s", TCF.FormatBig(TCF.PROF_BY_KEY.cooking.gold), day(cookTotal), day(cookRun))
out[#out + 1] = string.format("  %d clicks by hand (%d on glints, %d on rich spots), %d stashes", stats.clicks, stats.glints, stats.rich, stats.stash)
if TCF.MonumentState then
  local m, parts = TCF:MonumentState(), {}
  for _, L in ipairs(MONLOOK) do parts[#parts + 1] = string.format("%d %s", L, day(monDay[L])) end
  local coins = 0
  for n = 1, m.paid do coins = coins + TCF.MonumentTierCoins(n) end
  out[#out + 1] = string.format("  Monument (%.0f%% of the spare Trade Gold, all of it before a sale): tier %s", monShare * 100, table.concat(parts, ", tier "))
  out[#out + 1] = string.format("  Monument: tier %d, %s Trade Gold poured (%.0f%% of all earned), %s TapCoins from its tiers (%.1f a day)",
    m.tier, TCF.FormatBig(m.poured), 100 * m.poured / math.max(1, s.lifetime), TCF.Commas(coins), coins / days)
end
return table.concat(out, "\n")
'''

CLASS_OF = {"blacksmithing": "WARRIOR", "leatherworking": "ROGUE", "tailoring": "MAGE"}


def run_parity(argv):
    nums = [float(a) for a in argv if not a.startswith("--")]
    online = nums[0] if nums else 2.0
    days = int(nums[1]) if len(nums) > 1 else 3
    lua = H.load_addon()
    lua.execute(PLAYER)
    f = lua.execute("return function(...) local f = assert(loadstring([==[" + PARITY + "]==])); return f(...) end")
    rows = []
    for cls in ("WARRIOR", "ROGUE", "MAGE"):
        rows.append(f(cls, online, days))
    print("Same player, %.1f h online a day for %d days (idle the rest):" % (online, days))
    for fam, gold, life, inc, n, mats in rows:
        print("  %-8s Trade Gold %.6g  lifetime %.6g  income %.6g/s  spots %s  materials %s" % (fam, gold, life, inc, n, mats))
    same = all(r[1:] == rows[0][1:] for r in rows)
    print("identical across families:", "yes" if same else "NO")
    return 0 if same else 1


def run_craft(argv):
    grinder = "--grinder" in argv
    # casual (default): looks at the window every 15 minutes, clicks the tool 20% of the time
    every, click, style = (5, 1, "attentive") if "--attentive" in argv else (900, 0.2, "casual")
    days = 120
    if "--days" in argv:
        days = int(argv[argv.index("--days") + 1])
    nums = []
    skip = False
    for i, a in enumerate(argv):
        if skip:
            skip = False
            continue
        if a == "--days":
            skip = True
            continue
        if not a.startswith("--"):
            nums.append(float(a))
    onlines = nums or [1.0, 2.0, 4.0]
    lua = H.load_addon()
    lua.execute(PLAYER)
    f = lua.execute("return function(...) local f = assert(loadstring([==[" + CRAFT + "]==])); return f(...) end")
    for online in onlines:
        for craft, cls in CLASS_OF.items():
            text, t300 = f(cls, online, days, grinder, every, click)
            print("%s (%s cat), %s player online %.1f h a day%s:" % (craft, cls.title(), style, online, ", grinding grey recipes" if grinder else ""))
            print(text)
            sys.stdout.flush()
    return 0


def run_speed(argv):
    nums = [float(a) for a in argv if not a.startswith("--")]
    online = nums[0] if nums else 2.0
    days = int(nums[1]) if len(nums) > 1 else 42
    nospots = "--nospots" in argv
    lua = H.load_addon()
    lua.execute(PLAYER)
    f = lua.execute("return function(...) local f = assert(loadstring([==[" + SPEED + "]==])); return f(...) end")
    print("One cat, %.1f h online a day for %d days, selling when it doubles its Renown%s%s%s:" % (online, days,
          ", spots 1-6 only" if nospots else "", ", clicking nonstop" if "--clicker" in argv else "", ", no hand speed" if "--nospeed" in argv else ""))
    print(f(online, days, nospots, "--clicker" in argv, "--nospeed" in argv))
    return 0


def run_renown(argv):
    def opt(name, default, conv=float):
        return conv(argv[argv.index(name) + 1]) if name in argv else default
    casual = "--casual" in argv
    hours = opt("--hours", 2.0 if casual else 3.0)
    days = opt("--days", 30, int)
    click = opt("--click", 0.3 if casual else 1.0)
    k = opt("--k", 1.0)
    step = opt("--step", 0.25)
    mon = opt("--monument", 0.25)
    lua = H.load_addon()
    lua.execute(PLAYER)
    f = lua.execute("return function(...) local f = assert(loadstring([==[" + RENOWN + "]==])); return f(...) end")
    print("Renown pace (%s player): one cat, %.1f h online a day for %d days, clicking %.0f%% of it, selling when a sale gives %.2f x its Renown:"
          % ("casual" if casual else "good", hours, days, click * 100, k))
    sys.stdout.flush()
    print(f(hours, days, k, click, step, "--trace" in argv, mon, "--montrace" in argv, "--fish" in argv))
    return 0


def main():
    argv = sys.argv[1:]
    if "--renown" in argv:
        return run_renown([a for a in argv if a != "--renown"])
    if "--speed" in argv:
        return run_speed([a for a in argv if a != "--speed"])
    if "--parity" in argv:
        return run_parity([a for a in argv if a != "--parity"])
    if "--craft" in argv:
        return run_craft([a for a in argv if a != "--craft"])
    lua = H.load_addon()
    f = lua.execute("return function(...) local f = assert(loadstring([==[" + SIM + "]==])); return f(...) end")
    print(f(float(argv[0]) if argv else 12))
    return 0


if __name__ == "__main__":
    sys.exit(main())
