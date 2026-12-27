# 1.9.1 ability ranks (Abilities.lua): "also as the cat levels up we should be able to get higher levels of
# their abilities". Like a class trainer, every ability gets new ranks every several levels, each bought with
# TapCoins once the cat reaches its level. notes/1.9.1/ability_ranks.md has the design and the numbers.
# Checks, each on a fresh copy of the addon:
#   data     rank 1 is exactly 1.9.0 (a frozen copy of every ability's numbers and learn price), rank levels
#            go up from the learn level to 60 at most, every rank changes a number for the better and never
#            the cooldown, the anchor ranks of the tables, how far the top rank goes, the price formula and
#            each class's totals, the drain heals, and plain text everywhere
#   train    learning is unchanged; training refuses (and spends nothing) when not learned, too low, short of
#            TapCoins (with the right line) or at the top; it trains one rank at a time for the exact price;
#            Train all takes the cheapest step each time, stops when the TapCoins run out, spends exactly
#            what it said, prints one line and never goes above the level
#   save     a 1.9.0 save loads with every learned ability at rank 1; an untrained cat's fights are the same
#            event for event as with the 1.9.0 Abilities.lua and Adventure.lua (tools/tests/fixtures);
#            junk ranks read safely; the abilities table holds only true; Reset your cats clears the ranks
#   combat   every kind uses its rank's numbers (nuke, dot, aoe, execute, heal, shield, buff, stun, the
#            passive damage and the ward), Drain Life heals 15% and Death Coil 10% at every rank, a rank
#            written straight into the save is used at once, the fight visuals and the ability bar's tooltip
#   ui       every class at levels 1, 24 and 60, with no TapCoins and with 10,000,000, full and compact: the
#            buttons, rank and next-rank texts, Train all (count, state, its Yes / No box), the tooltips,
#            and every text inside its space (string widths measured as in test_mine_camp.py)
#   levelup  the line after a level-up names exactly what opened at that level (the cat you play and a cat
#            an expedition levels), no line when nothing opened, a quiet notice (/tcf log, chat with "Notices in chat" on)
#   ach      Trained to the Whiskers: its goal per class, not earned one rank short, earned at the top
#            (single-rank abilities count once learned), credited at login with its chest in the class bag
#   boosts   the three Abilities boosts (test mode only), every rank for the level, New day and New week
#            leave ranks alone
# Run on its own:  python3 tools/tests/test_ability_ranks.py [seed]
import os, sys, math

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")

def ck(c, m):
    if not c: raise AssertionError("ability ranks: " + m)

# the 1.9.0 numbers (git show 8f0e281:Abilities.lua): class.key=level,kind,value,cd,dur
FROZEN_190 = """
WARRIOR.hs=1,nuke,1.6,6,0
WARRIOR.bs=4,buff,0.15,30,20
WARRIOR.rend=6,dot,1.5,12,9
WARRIOR.tc=8,aoe,0.9,10,0
WARRIOR.exe=24,execute,3.5,5,0
WARRIOR.sw=28,defense,0.6,60,8
WARRIOR.ww=36,aoe,1.6,10,0
WARRIOR.ms=40,nuke,2.5,8,0
WARRIOR.reck=50,buff,0.5,90,12
PALADIN.sor=1,passive,0.1,0,0
PALADIN.hl=4,heal,0.35,12,0
PALADIN.judge=6,nuke,1.8,8,0
PALADIN.hoj=8,stun,0,30,3
PALADIN.dev=10,ward,0.1,0,0
PALADIN.cons=20,aoe,1.2,8,0
PALADIN.ds=34,defense,1.0,120,6
PALADIN.bom=40,passive,0.15,0,0
PALADIN.hs=48,nuke,2.4,10,0
HUNTER.as=1,nuke,1.5,6,0
HUNTER.ss=4,dot,1.8,15,15
HUNTER.cs=8,stun,0,12,2
HUNTER.pet=10,passive,0.25,0,0
HUNTER.ms=18,aoe,1.2,10,0
HUNTER.aim=20,nuke,2.8,10,0
HUNTER.rf=26,buff,0.4,120,15
HUNTER.fd=30,heal,0.25,60,0
HUNTER.ts=40,passive,0.1,0,0
ROGUE.ss=1,nuke,1.5,4,0
ROGUE.evis=4,nuke,2.4,10,0
ROGUE.gouge=6,stun,0,15,3
ROGUE.evas=8,defense,0.5,60,10
ROGUE.snd=10,buff,0.2,25,20
ROGUE.rupt=20,dot,2.5,15,12
ROGUE.ks=30,stun,0,20,4
ROGUE.bf=30,aoe,1.2,12,0
ROGUE.ar=40,buff,0.6,120,12
PRIEST.smite=1,nuke,1.4,4,0
PRIEST.swp=4,dot,2.0,18,18
PRIEST.pws=6,shield,0.3,15,0
PRIEST.renew=8,heal,0.25,15,0
PRIEST.mb=10,nuke,2.0,8,0
PRIEST.if=12,ward,0.1,0,0
PRIEST.scream=14,stun,0,30,3
PRIEST.nova=20,aoe,1.0,8,0
PRIEST.sf=40,passive,0.2,0,0
SHAMAN.lb=1,nuke,1.6,5,0
SHAMAN.es=4,nuke,1.4,6,0
SHAMAN.hw=6,heal,0.35,12,0
SHAMAN.ls=8,ward,0.1,0,0
SHAMAN.fs=10,dot,1.8,12,12
SHAMAN.st=12,passive,0.15,0,0
SHAMAN.wf=30,buff,0.3,30,20
SHAMAN.cl=32,aoe,1.5,8,0
SHAMAN.storm=40,nuke,2.4,10,0
MAGE.fb=1,nuke,1.7,5,0
MAGE.fa=1,ward,0.1,0,0
MAGE.blast=6,nuke,1.3,4,0
MAGE.nova=10,stun,0,25,4
MAGE.ae=14,aoe,1.0,5,0
MAGE.bliz=20,aoe,2.0,12,0
MAGE.pyro=24,nuke,3.5,20,0
MAGE.block=30,defense,1.0,120,6
MAGE.barrier=40,shield,0.4,30,0
MAGE.ap=44,buff,0.3,90,15
WARLOCK.sb=1,nuke,1.7,5,0
WARLOCK.immo=1,dot,1.5,15,15
WARLOCK.corr=4,dot,2.0,18,18
WARLOCK.fear=8,stun,0,25,3
WARLOCK.vw=10,ward,0.15,0,0
WARLOCK.dl=14,drain,1.0,10,0
WARLOCK.rof=20,aoe,1.8,12,0
WARLOCK.burn=24,execute,3.0,8,0
WARLOCK.coil=42,drain,2.0,20,0
DRUID.wrath=1,nuke,1.5,4,0
DRUID.ht=1,heal,0.35,12,0
DRUID.mf=4,dot,1.6,12,12
DRUID.roots=8,stun,0,25,3
DRUID.rejuv=10,heal,0.2,10,0
DRUID.cat=20,passive,0.15,0,0
DRUID.fb=32,nuke,2.4,10,0
DRUID.hurr=40,aoe,2.0,15,0
DRUID.bark=44,defense,0.3,60,12
"""

def frozen_lua():
    rows = []
    for line in FROZEN_190.strip().splitlines():
        name, rest = line.split("=")
        cls, key = name.split(".")
        lv, kind, value, cd, dur = rest.split(",")
        lv = int(lv)
        cost = 15 if lv <= 1 else math.floor(10 + lv * lv * 0.5)   # 1.9.0's TCF.AbilityCost
        rows.append('{ %r, %r, %d, %r, %s, %s, %s, %d }' % (cls, key, lv, kind, value, cd, dur, cost))
    return "_FROZEN = { " + ", ".join(rows) + " }"

# shared by every Lua part: plain-text checks with real commas (the mock's BreakUpLargeNumbers adds none)
PRE = r'''
local T = TapCatForever
BreakUpLargeNumbers = nil
local fails = {}
local function ok(c, m) if not c then fails[#fails + 1] = tostring(m) end end
local function strip(s) return (tostring(s or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):gsub("|T.-|t", "")) end
local function plain(s, where)
  local t = strip(s)
  ok(not t:find("!", 1, true), "no exclamation mark: " .. where .. ": " .. t)
  ok(not t:find("\226\128\148", 1, true) and not t:find("\226\128\147", 1, true), "no dashes: " .. where .. ": " .. t)
  ok(not t:find("%d%d%d%d"), "numbers with commas: " .. where .. ": " .. t)
  ok(not t:find("{", 1, true), "a filled template: " .. where .. ": " .. t)
end
local function near(a, b) return type(a) == "number" and type(b) == "number" and math.abs(a - b) < 1e-6 end
-- (1.9.1) what was a chat line is a notice (Notices.lua): every one is in _notes, the ones put on screen in
-- _shown, and only "Notices in chat" copies them into _chat; the counters below count _notes
local function chatSince(n0) local t = {}; for i = n0 + 1, #_notes do t[#t + 1] = _notes[i] end; return t end
local function shownSince(n0) local t = {}; for i = n0 + 1, #_shown do t[#t + 1] = _shown[i] end; return t end
local function freshCat(class, level)
  local cd = T:CD(class)
  cd.level = level or 1
  cd.abilities = {}; cd.abilityRanks = {}
  return cd
end
'''

DATA = r'''
-- rank 1 is 1.9.0, for all 82 abilities
local n = 0
for _, f in ipairs(_FROZEN) do
  local cls, key, lv, kind, value, cd, dur, cost = unpack(f)
  local ab = T.AbilityByKey(cls, key)
  -- (2.0) the class pass changed some numbers on purpose (Abilities.lua TCF.CLASS_PASS, tools/tests/test_class_pass.py)
  local cp = T.CLASS_PASS and T.CLASS_PASS[cls] and T.CLASS_PASS[cls][key]
  if cp then
    value = cp.value or value * (cp.vmul or 1)
    cd, dur, kind = cp.cd or cd, cp.dur or dur, cp.kind or kind
  end
  n = n + 1
  ok(ab, "ability " .. cls .. " " .. key)
  if ab then
    local r1 = ab.ranks[1]
    ok(ab.level == lv and ab.kind == kind and near(ab.value, value) and ab.cd == cd and near(ab.dur, dur), "1.9.0 numbers kept: " .. cls .. " " .. key)
    ok(r1.level == lv and near(r1.value, value) and r1.cd == cd and near(r1.dur, dur), "rank 1 is 1.9.0: " .. cls .. " " .. key)
    ok(T.AbilityCost(lv) == cost and T.AbilityRankCost(ab, 1) == cost, "learning costs what it did: " .. cls .. " " .. key)
  end
end
local all = 0
for _, list in pairs(T.ABILITIES) do all = all + #list end
ok(n == 82 and all == 82, "82 abilities: " .. all)

-- rank levels, numbers and cooldowns
local DMG = { nuke = true, aoe = true, dot = true, execute = true, drain = true }
for _, cl in ipairs(T.CLASSES) do
  for _, ab in ipairs(T.ABILITIES[cl.key]) do
    local rs, where = ab.ranks, cl.key .. " " .. ab.key
    ok(rs[1].level == ab.level, "rank 1 at the learn level: " .. where)
    for r = 2, #rs do
      local a, b = rs[r - 1], rs[r]
      ok(b.level > a.level and b.level - a.level >= 3 and b.level <= 60, "rank levels go up, 3 or more apart, 60 at most: " .. where .. " " .. r)
      ok(b.cd == a.cd and b.cd == ab.cd, "the cooldown never changes: " .. where)
      ok(b.heal == a.heal, "the heal never changes: " .. where)
      local better = (b.value > a.value + 1e-9 and b.dur >= a.dur) or (b.dur > a.dur + 1e-9 and b.value >= a.value)
      ok(better, "each rank improves its number: " .. where .. " rank " .. r)
    end
    local top = rs[#rs]
    if #rs > 1 then
      if DMG[ab.kind] or ab.kind == "buff" then
        if ab.value > 0 then ok(top.value / rs[1].value <= 1.42 + 1e-9, "damage and buffs grow 42% at most: " .. where .. " " .. top.value / rs[1].value) end
      elseif ab.kind == "heal" or ab.kind == "shield" or ab.kind == "ward" or ab.kind == "passive" then
        -- one point a rank; 20% at most, except Seal of Righteousness (10% to 13% in its four ranks, as the tables have it)
        local cap = (cl.key == "PALADIN" and ab.key == "sor") and 1.3 or 1.2
        ok(top.value / rs[1].value <= cap + 1e-9, "heals, shields, wards and passives grow 20% at most: " .. where .. " " .. top.value / rs[1].value)
        for r = 2, #rs do ok(rs[r].value - rs[r - 1].value <= 0.02 + 1e-9, "a point or two a rank: " .. where) end
      end
    end
  end
end
-- anchors from the tables
local function R(c, k, r) local ab = T.AbilityByKey(c, k); return ab and ab.ranks[r] or {} end
ok(R("WARRIOR", "hs", 8).level == 56 and near(R("WARRIOR", "hs", 8).value, 2.2) and #T.AbilityByKey("WARRIOR", "hs").ranks == 8, "Heroic Strike rank 8: level 56, 220%")
ok(R("MAGE", "fb", 11).level == 60 and near(R("MAGE", "fb", 11).value, 2.4) and #T.AbilityByKey("MAGE", "fb").ranks == 11, "Fireball rank 11: level 60, 240%")
ok(near(R("PALADIN", "hl", 7).value, 0.41 * 0.65) and R("PALADIN", "hl", 7).level == 54, "Holy Light rank 7: 41% (x0.65 since the 2.0 class pass)")
ok(near(R("PALADIN", "hoj", 4).dur, 4.5) and R("PALADIN", "hoj", 4).level == 54, "Hammer of Justice rank 4: 4.5 sec")
ok(#T.AbilityByKey("PALADIN", "judge").ranks == 8 and R("PALADIN", "judge", 8).level == 58, "Judgement: 8 ranks, like Seal of Righteousness")
ok(near(R("ROGUE", "snd", 2).dur, 24) and near(R("ROGUE", "snd", 2).value, 0.2), "Slice and Dice rank 2 lasts 24 sec")
ok(near(R("PALADIN", "ds", 2).dur, 7) and near(R("WARLOCK", "fear", 3).dur, 4) and near(R("DRUID", "roots", 2).dur, 3.5) and near(R("ROGUE", "ks", 2).dur, 4.5), "durations at half classic's steps")
for _, k in ipairs({ { "ROGUE", "gouge" }, { "MAGE", "nova" }, { "PRIEST", "scream" }, { "HUNTER", "cs" }, { "WARRIOR", "sw" }, { "DRUID", "cat" }, { "WARLOCK", "vw" }, { "SHAMAN", "storm" } }) do
  ok(#T.AbilityByKey(k[1], k[2]).ranks == 1, "one rank: " .. k[2])
end

-- prices: the formula, spot prices, and each class's totals (to level 20 / 40 / all)
local function nice(x)
  if x < 100 then return math.floor(x / 5 + 0.5) * 5 end
  if x < 1000 then return math.floor(x / 10 + 0.5) * 10 end
  return math.floor(x / 50 + 0.5) * 50
end
local WANT = { WARRIOR = { 30, 72070, 2040, 20570 }, PALADIN = { 28, 72760, 1470, 19260 }, HUNTER = { 24, 61590, 1410, 11040 },
  ROGUE = { 21, 44070, 760, 11770 }, PRIEST = { 38, 80745, 2055, 21795 }, SHAMAN = { 35, 81115, 1635, 24765 },
  MAGE = { 37, 71445, 1715, 17295 }, WARLOCK = { 35, 88965, 2005, 23115 }, DRUID = { 32, 71965, 1055, 19665 } }
local grand = 0
for _, cl in ipairs(T.CLASSES) do
  local n, tot, to20, to40 = 0, 0, 0, 0
  for _, ab in ipairs(T.ABILITIES[cl.key]) do
    for r = 2, #ab.ranks do
      local L, P = ab.ranks[r].level, ab.ranks[r - 1].level
      local c = T.AbilityRankCost(ab, r)
      ok(c == nice(math.max(25, T.AbilityCost(L) * math.min(L - P, 10) / 3)), "the price formula: " .. cl.key .. " " .. ab.key .. " " .. r)
      n, tot = n + 1, tot + c
      if L <= 20 then to20 = to20 + c end
      if L <= 40 then to40 = to40 + c end
    end
  end
  local w = WANT[cl.key]
  ok(n == w[1] and tot == w[2] and to20 == w[3] and to40 == w[4], string.format("%s: %d ranks, %d TapCoins (%d to 20, %d to 40)", cl.key, n, tot, to20, to40))
  grand = grand + tot
end
ok(grand == 644725, "every class trained: " .. grand)
local function P(c, k, r) return T.AbilityRankCost(T.AbilityByKey(c, k), r) end
ok(P("WARRIOR", "hs", 2) == 100 and P("WARRIOR", "exe", 3) == 2150 and P("ROGUE", "snd", 2) == 2950 and P("ROGUE", "ss", 2) == 45
  and P("WARRIOR", "ms", 3) == 2950 and P("WARLOCK", "immo", 7) == 6050, "prices from the tables")

-- drains
local dl, coil = T.AbilityByKey("WARLOCK", "dl"), T.AbilityByKey("WARLOCK", "coil")
ok(near(dl.heal, 0.25) and near(coil.heal, 0.15), "drain heals: Drain Life 25%, Death Coil 15% (the 2.0 class pass; 15% and 10% before)")
for _, ab in ipairs({ dl, coil }) do for _, row in ipairs(ab.ranks) do ok(near(row.heal, ab.heal), "the same heal at every rank: " .. ab.key) end end

-- plain text: names, descs, every rank's numbers line, flavour and cooldown
for _, cl in ipairs(T.CLASSES) do
  for _, ab in ipairs(T.ABILITIES[cl.key]) do
    plain(ab.name, "name"); ok(not ab.desc:find("!", 1, true), "plain desc: " .. ab.desc)
    for r, row in ipairs(ab.ranks) do
      local t = T.AbilityText(ab, row)
      plain(t, cl.key .. " " .. ab.key .. " rank " .. r)
      ok(t ~= "" and t:find("%d"), "the numbers line has numbers: " .. ab.key .. ": " .. t)
    end
    if T.AbilityFlavour(ab) then plain(T.AbilityFlavour(ab), "flavour") end
    if T.AbilityCooldownText(ab) then plain(T.AbilityCooldownText(ab), "cooldown") end
  end
end
ok(T.AbilityText(T.AbilityByKey("WARRIOR", "hs"), R("WARRIOR", "hs", 3)) == "Deals 175% of your DPS.", "nuke text: " .. T.AbilityText(T.AbilityByKey("WARRIOR", "hs"), R("WARRIOR", "hs", 3)))
ok(T.AbilityText(T.AbilityByKey("WARRIOR", "tc"), R("WARRIOR", "tc", 1)) == "Deals 90% of your DPS to every enemy.", "aoe text")
ok(T.AbilityText(T.AbilityByKey("WARRIOR", "rend"), R("WARRIOR", "rend", 1)) == "Deals 150% of your DPS over 9 sec.", "dot text")
ok(T.AbilityText(T.AbilityByKey("WARRIOR", "exe"), R("WARRIOR", "exe", 1)) == "Deals 350% of your DPS to an enemy below 20% health.", "execute text")
ok(T.AbilityText(dl, dl.ranks[1]) == "Deals 100% of your DPS and heals 25% of max health.", "drain text: " .. T.AbilityText(dl, dl.ranks[1]))
ok(T.AbilityText(T.AbilityByKey("WARRIOR", "bs"), R("WARRIOR", "bs", 6)) == "+20% damage for 20 sec.", "buff template")
ok(T.AbilityText(T.AbilityByKey("PALADIN", "hoj"), R("PALADIN", "hoj", 2)) == "Stuns enemies for 3.5 sec.", "stun template")
ok(T.AbilityText(T.AbilityByKey("HUNTER", "pet"), R("HUNTER", "pet", 1)) == "Your pet fights too: +25% damage, takes 35% of hits.", "passive template")
ok(T.AbilityCooldownText(T.AbilityByKey("WARRIOR", "hs")) == "6 sec cooldown" and T.AbilityCooldownText(T.AbilityByKey("PALADIN", "sor")) == nil, "cooldown text")
return string.format("%d abilities, %d ranks to buy, %s TapCoins for all nine classes", n, 280, T.Commas(grand))
'''

TRAIN = r'''
T.db.ui.chat = false   -- every line here answers a click, so its notice shows on screen anyway
local W = "WARRIOR"
local cd = freshCat(W, 1)
T.db.coins = 1000
-- learning is unchanged
local n0, s0 = #_notes, #_shown
ok(T:LearnAbility(W, "hs") and T.db.coins == 985 and cd.abilities.hs == true and cd.abilityRanks.hs == nil and T:AbilityRank(W, "hs") == 1, "learning: 15 TapCoins, rank 1")
ok(chatSince(n0)[1] and chatSince(n0)[1]:find("Your Warrior cat learned |cffffd100Heroic Strike|r.", 1, true), "learn line")
ok(shownSince(s0)[1] and shownSince(s0)[1]:find("Your Warrior cat learned", 1, true), "the learn notice shows on screen")
-- refusals spend nothing
local c0 = T.db.coins
ok(not T:TrainAbility(W, "rend") and T.db.coins == c0, "not learned: no training")
ok(not T:TrainAbility(W, "hs") and T.db.coins == c0 and T:AbilityRank(W, "hs") == 1, "level 1: rank 2 waits for level 8")
cd.level = 60
T.db.coins = 50
n0 = #_notes
ok(not T:TrainAbility(W, "hs") and T.db.coins == 50 and T:AbilityRank(W, "hs") == 1, "short of TapCoins")
ok(chatSince(n0)[1] and chatSince(n0)[1]:find("You need 100 TapCoins to train Heroic Strike (Rank 2).", 1, true), "short line: " .. tostring(chatSince(n0)[1]))
cd.abilityRanks.hs = 8
T.db.coins = 1e6
ok(not T:TrainAbility(W, "hs") and T.db.coins == 1e6, "the highest rank: nothing more")
ok(T:AbilityNextRank(W, "hs") == nil, "no next rank at the top")
-- one rank at a time, the exact price, a notice on screen with "Notices in chat" off
cd.abilityRanks.hs = nil
n0, s0 = #_notes, #_shown
ok(T:TrainAbility(W, "hs") and T.db.coins == 1e6 - 100 and T:AbilityRank(W, "hs") == 2 and cd.abilityRanks.hs == 2, "rank 2 for 100")
ok(chatSince(n0)[1] and chatSince(n0)[1]:find("Your Warrior cat trained |cffffd100Heroic Strike (Rank 2)|r.", 1, true), "train line: " .. tostring(chatSince(n0)[1]))
ok(shownSince(s0)[1] and shownSince(s0)[1]:find("Your Warrior cat trained", 1, true), "the train notice shows on screen")
ok(T:TrainAbility(W, "hs") and T.db.coins == 1e6 - 100 - 370 and T:AbilityRank(W, "hs") == 3, "rank 3 for 370")
T.db.coins = 1e6
cd.abilities.exe = true
ok(T:TrainAbility(W, "exe") and T.db.coins == 1e6 - 1400 and T:TrainAbility(W, "exe") and T.db.coins == 1e6 - 3550 and T:AbilityRank(W, "exe") == 3, "Execute ranks 2 and 3: 1,400 and 2,150")
for k, v in pairs(cd.abilities) do ok(v == true, "the abilities table holds only true: " .. k) end

-- Train all: level 10 Warrior, nothing learned: 4 abilities and 2 ranks for 283
cd = freshCat(W, 10)
T.db.coins = 10000
ok(#T:AbilitySteps(W) == 6, "six steps at level 10: " .. #T:AbilitySteps(W))
local plan, total, learns, ranks = T:AbilityTrainPlan(W, T.db.coins)
local order = {}
for _, s in ipairs(plan) do order[#order + 1] = s.ab.key .. s.rank end
ok(table.concat(order, " ") == "hs1 bs1 rend1 tc1 rend2 hs2" and total == 283 and learns == 4 and ranks == 2, "cheapest first: " .. table.concat(order, " ") .. " " .. total)
n0 = #_notes
local a, b, spent = T:TrainAllAbilities(W)
local lines = chatSince(n0)
ok(a == 4 and b == 2 and spent == 283 and T.db.coins == 10000 - 283, "Train all spends exactly the plan: " .. tostring(spent))
ok(#lines == 1 and lines[1]:find("Your Warrior cat learned 4 abilities and trained 2 ranks for 283 TapCoins.", 1, true), "one line: " .. tostring(lines[1]) .. " (" .. #lines .. ")")
ok(T:AbilityRank(W, "hs") == 2 and T:AbilityRank(W, "rend") == 2 and T:AbilityRank(W, "tc") == 1 and T:AbilityRank(W, "exe") == 0, "nothing above level 10")
ok(#T:AbilitySteps(W) == 0 and select(1, T:TrainAllAbilities(W)) == 0 and T.db.coins == 10000 - 283, "nothing more to train at level 10")
-- the TapCoins run out: everything bought was the cheapest step at its time, and nothing left is affordable
for seedCoins = 1, 3 do
  cd = freshCat(W, 60)
  local budget = ({ 3000, 20000, 61234 })[seedCoins]
  T.db.coins = budget
  local before = {}
  for _, ab in ipairs(T.ABILITIES[W]) do before[ab.key] = 0 end
  local p = T:AbilityTrainPlan(W, budget)
  -- replay the plan: each step is the cheapest next step left at that point
  local at, left = {}, budget
  for _, ab in ipairs(T.ABILITIES[W]) do at[ab.key] = 0 end
  for i, s in ipairs(p) do
    for _, ab in ipairs(T.ABILITIES[W]) do
      local r = at[ab.key] + 1
      if ab.ranks[r] and ab.ranks[r].level <= 60 then
        local c = T.AbilityRankCost(ab, r)
        ok(c >= s.cost or c > left, "step " .. i .. " is the cheapest affordable one")
      end
    end
    ok(s.rank == at[s.ab.key] + 1, "ranks in order: " .. s.ab.key)
    at[s.ab.key] = s.rank; left = left - s.cost
  end
  local l, r, sp = T:TrainAllAbilities(W)
  ok(sp == budget - T.db.coins and T.db.coins >= 0 and l + r == #p, "spent what the plan said: " .. budget)
  for _, ab in ipairs(T.ABILITIES[W]) do
    local nr, _, c = T:AbilityNextRank(W, ab.key)
    ok(not nr or c > T.db.coins, "nothing left that the TapCoins buy: " .. ab.key)
  end
end
-- a cap on the spend (the TapCoins the Yes / No box named): the same plan as with only that many TapCoins
cd = freshCat(W, 60)
T.db.coins = 100000
local capPlan, capTotal = T:AbilityTrainPlan(W, 2830)
local l2, r2, sp2 = T:TrainAllAbilities(W, capTotal)
ok(sp2 == capTotal and T.db.coins == 100000 - capTotal and l2 + r2 == #capPlan, "Train all stops at the cap: " .. tostring(sp2) .. " of " .. capTotal)
cd = freshCat(W, 60)
T.db.coins = 100
local l3, r3, sp3 = T:TrainAllAbilities(W, 5000)
ok(sp3 <= 100 and T.db.coins == 100 - sp3, "the cap never lets it spend more than there is: " .. tostring(sp3))
ok(T.AbilityPlanText(1, 3) == "3 ranks and 1 ability" and T.AbilityPlanText(1, 3, true) == "Train 3 ranks and learn 1 ability" and T.AbilityPlanText(2, 0, true) == "Learn 2 abilities", "plan words")
return "learn, train, refusals and Train all"
'''

# a 1.9.0-shaped save: no abilityRanks anywhere
SAVE = r'''
local M = "MAGE"
local cd = freshCat(M, 20)
cd.abilities.fb, cd.abilities.fa, cd.abilities.blast = true, true, true
for _, c in pairs(T.db.classData) do c.abilityRanks = nil end
_save190 = _dbString()
return "ok"
'''

SAVE2 = r'''
local M = "MAGE"
local cd = T:CD(M)
ok(type(cd.abilityRanks) == "table" and next(cd.abilityRanks) == nil, "a 1.9.0 save gets an empty rank table")
ok(T:AbilityRank(M, "fb") == 1 and T:AbilityRank(M, "fa") == 1 and T:AbilityRank(M, "blast") == 1 and T:AbilityRank(M, "pyro") == 0, "learned abilities are rank 1")
for _, a in ipairs(T:AbilityLive(M)) do
  local ab = T.AbilityByKey(M, a.key)
  ok(a.value == ab.value and a.dur == ab.dur and a.cd == ab.cd, "rank 1 numbers in fights: " .. a.key)
end
-- junk ranks read safely
local W = "WARRIOR"
local w = freshCat(W, 60)
w.abilities.hs = true
local cases = { { "abc", 1 }, { "3", 3 }, { -5, 1 }, { 2.7, 2 }, { 99, 8 }, { {}, 1 }, { true, 1 }, { 0 / 0, 1 }, { math.huge, 8 }, { 0, 1 } }
for _, c in ipairs(cases) do
  w.abilityRanks.hs = c[1]
  ok(T:AbilityRank(W, "hs") == c[2], "junk rank " .. tostring(c[1]) .. " reads as " .. c[2] .. ": " .. T:AbilityRank(W, "hs"))
  ok(T:AbilityLive(W)[1].rank == c[2], "fights read it the same: " .. tostring(c[1]))
end
w.abilityRanks.rend = 5
ok(T:AbilityRank(W, "rend") == 0, "a rank for an ability not learned: not learned")
w.abilityRanks.zzz = 4; w.abilities.zzz = true
ok(T:AbilityRank(W, "zzz") == 0, "an unknown ability")
w.abilities.hs = "yes"
ok(T:AbilityRank(W, "hs") == 0, "only true counts as learned")
w.abilities.hs = true
w.abilityRanks = "junk"
ok(T:AbilityRank(W, "hs") == 1, "a junk rank table reads as rank 1")
T.db.coins = 1e6
ok(T:TrainAbility(W, "hs") and type(w.abilityRanks) == "table" and w.abilityRanks.hs == 2, "training mends a junk rank table")
-- Reset your cats clears the ranks with the rest
T:AbilityTrainForLevel(W)
ok(T:AbilityRank(W, "hs") == 8, "trained before the reset")
T:ResetProgress("cats")
_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")
for _, cl in ipairs(T.CLASSES) do
  local c = T:CD(cl.key)
  ok(type(c.abilityRanks) == "table" and next(c.abilityRanks) == nil and next(c.abilities) == nil, "reset: no ranks for " .. cl.key)
end
return "ok"
'''

# one fight, logged event by event (the fight code run on an untrained cat, or with the 1.9.0 files)
FIGHT = r'''
local cls, level, tierKey, secs, seed = ...
local T = TapCatForever
T.RefreshAll = function() end
local tierIdx
for i, t in ipairs(T.TIERS) do if t.key == tierKey then tierIdx = i end end
T:SetClass(cls)
local cd = T:CD(cls)
cd.level = level; cd.gear = {}
local bag = T:Bag(cls)
local q = level < 30 and 2 or (level < 60 and 3 or 4)
local function pickFor(slotKey)
  local cands = {}
  for _, it in ipairs(T.GEAR_LIST) do
    if it.q == q and it.req <= level and it.req >= level - 8 and T:GearUsable(it, cls) then
      for _, s in ipairs(T:GearTargetSlots(it, cls)) do if s == slotKey then cands[#cands + 1] = it end end
    end
  end
  table.sort(cands, function(a, b) if a.ilvl ~= b.ilvl then return a.ilvl < b.ilvl end return a.id < b.id end)
  return cands[math.max(1, math.floor(#cands * 0.5))]
end
for _, s in ipairs(T.GEAR_SLOTS) do
  local it = pickFor(s.key)
  if it then bag[it.id] = (bag[it.id] or 0) + 1
    if not (s.key == "OFFHAND" and cd.gear.MAINHAND and T.GEAR[cd.gear.MAINHAND].slot == "2H") then cd.gear[s.key] = it.id end end
end
cd.abilities = {}
for _, a in ipairs(T.ABILITIES[cls]) do if a.level <= level then cd.abilities[a.key] = true end end
local adv = cd.adv
adv.tier, adv.stage, adv.auto, adv.active, adv.best = tierIdx, 1, true, true, tierIdx * 100 + 99
adv.farm = nil
T.advRun = nil
local function ser(v)
  if type(v) == "number" then return string.format("%.4f", v) end
  if type(v) == "table" then
    local ks = {}
    for k in pairs(v) do ks[#ks + 1] = tostring(k) end
    table.sort(ks)
    local p = {}
    for _, k in ipairs(ks) do p[#p + 1] = k .. "=" .. tostring(v[k]) end
    return "{" .. table.concat(p, ",") .. "}"
  end
  return tostring(v)
end
local log, casts = {}, 0
local orig = T.AdvEvent
T.AdvEvent = function(self, kind, a, b, c)
  log[#log + 1] = kind .. " " .. ser(a) .. " " .. ser(b) .. " " .. ser(c)
  if kind == "ability" then casts = casts + 1 end
  return orig(self, kind, a, b, c)
end
math.randomseed(seed)
for i = 1, secs * 4 do _clock = _clock + 0.25; T:AdvTick(0.25) end
T.AdvEvent = orig
return table.concat(log, "\n"), casts
'''

COMBAT = r'''
local hits = {}
local orig = T.AdvEvent
T.AdvEvent = function(self, kind, a, b, c)
  if kind == "hit" or kind == "crit" or kind == "heal" then hits[#hits + 1] = { kind, a, b } end
  return orig(self, kind, a, b, c)
end
local function mob(hpPct) return { alive = true, hp = 1e9 * (hpPct or 1), max = 1e9, level = 60, name = "Dummy", swing = 0, dmg = 0 } end
local function setup(cls, learn, ranks, mobs)
  T:SetClass(cls)
  local cd = freshCat(cls, 60)
  for _, k in ipairs(learn) do cd.abilities[k] = true end
  for k, r in pairs(ranks or {}) do cd.abilityRanks[k] = r end
  T:AdvReset()
  local run = T.advRun
  run.stats = { dps = 100, crit = 0, hp = 1000, armor = 0 }
  run.catMax, run.catHP, run.t = 1000, 1000, 50
  run.pack = mobs or { mob() }
  run.target = 1
  hits = {}
  return run
end
local function hit(i) return hits[i] and hits[i][2] end
-- nuke
local run = setup("WARRIOR", { "hs" }, { hs = 5 })
T:AdvUseAbility(run)
ok(near(hit(1), 195) and #hits == 1, "Heroic Strike rank 5: 195% of DPS: " .. tostring(hit(1)))
-- dot
run = setup("WARRIOR", { "rend" }, { rend = 4 })
T:AdvUseAbility(run)
ok(run.dots.rend and near(run.dots.rend.perSec, 100 * 1.75 / 9) and near(run.dots.rend["until"], 59), "Rend rank 4 per second")
-- aoe
run = setup("WARRIOR", { "tc" }, { tc = 4 }, { mob(), mob() })
T:AdvUseAbility(run)
ok(#hits == 2 and near(hit(1), 110) and near(hit(2), 110), "Thunder Clap rank 4 hits both for 110%")
-- execute
run = setup("WARRIOR", { "exe" }, { exe = 3 }, { mob(0.1) })
T:AdvUseAbility(run)
ok(near(hit(1), 390), "Execute rank 3: 390%: " .. tostring(hit(1)))
-- heal
run = setup("PALADIN", { "hl" }, { hl = 7 })
run.catHP = 300
T:AdvUseAbility(run)
-- (2.0: the class pass's 65%, tools/tests/test_class_pass.py)
ok(near(run.catHP, 300 + 410 * 0.65) and hits[1] and hits[1][1] == "heal" and near(hits[1][2], 410 * 0.65), "Holy Light rank 7 heals 41% x0.65")
-- shield
run = setup("PRIEST", { "pws" }, { pws = 6 })
run.catHP = 500
T:AdvUseAbility(run)
ok(near(run.shield, 350 * 1.3), "Power Word: Shield rank 6 absorbs 35% x1.3: " .. tostring(run.shield))
-- buffs: value and length
run = setup("WARRIOR", { "bs" }, { bs = 6 }, { mob(), mob() })
T:AdvUseAbility(run)
ok(run.buffs.bs and near(run.buffs.bs.value, 0.2) and near(run.buffs.bs["until"], 70), "Battle Shout rank 6: +20% for 20 sec")
run = setup("ROGUE", { "snd" }, { snd = 2 }, { mob(), mob() })
T:AdvUseAbility(run)
ok(run.buffs.snd and near(run.buffs.snd.value, 0.2) and near(run.buffs.snd["until"], 74), "Slice and Dice rank 2 lasts 24 sec")
-- a buff already running keeps what it was cast with
T:CD("ROGUE").abilityRanks.snd = nil
T:AbilityLive("ROGUE")
ok(near(run.buffs.snd["until"], 74), "a running buff keeps its length")
-- stun
run = setup("PALADIN", { "hoj" }, { hoj = 4 }, { mob(), mob() })
T:AdvUseAbility(run)
ok(near(run.stunUntil, 54.5), "Hammer of Justice rank 4 stuns 4.5 sec: " .. tostring(run.stunUntil - 50))
-- the passive's damage
run = setup("PALADIN", { "sor", "judge" }, { sor = 4 })
T:AdvUseAbility(run)
ok(near(hit(1), 100 * 1.13 * 1.8), "Seal of Righteousness rank 4: +13% on Judgement rank 1: " .. tostring(hit(1)))
run = setup("PALADIN", { "sor", "judge" }, { sor = 4, judge = 8 })
T:AdvUseAbility(run)
ok(near(hit(1), 100 * 1.13 * 2.45), "and on Judgement rank 8: " .. tostring(hit(1)))
-- drains: the heal stays at every rank, the damage grows
-- (2.0: Drain Life heals 25%, Death Coil 15%)
for _, c in ipairs({ { "dl", 1, 100, 250 }, { "dl", 6, 125, 250 }, { "coil", 1, 200, 150 }, { "coil", 3, 220, 150 } }) do
  run = setup("WARLOCK", { c[1] }, { [c[1]] = c[2] })
  run.catHP = 300
  T:AdvUseAbility(run)
  ok(near(hit(1), c[3]) and near(run.catHP, 300 + c[4]), string.format("%s rank %d: %d%% and heals %d: %s %s", c[1], c[2], c[3], c[4], tostring(hit(1)), tostring(run.catHP)))
end
-- the ward: the same fight at rank 1 and rank 3 of Frost Armor, the hits taken 12% / 10% lower
local function hurtWith(rank)
  T:SetClass("MAGE")
  local cd = freshCat("MAGE", 60)
  cd.abilities.fa = true
  cd.abilityRanks.fa = rank
  cd.adv.active = true
  T:AdvReset()
  local r = T.advRun
  r.respawn = 0; r.level = 60
  local m = mob(); m.dmg = 100; m.swing = 10
  r.pack = { m }; r.target = 1
  local got
  local o2 = T.AdvEvent
  T.AdvEvent = function(self, kind, a, b, c) if kind == "hurt" and not got then got = a end return o2(self, kind, a, b, c) end
  math.randomseed(77)
  T:AdvTick(0.25)
  T.AdvEvent = o2
  return got
end
local h1, h3 = hurtWith(nil), hurtWith(3)
-- (2.0: Frost Armor x1.5, so 18% and 15%)
ok(h1 and h3 and near(h3 / h1, 0.82 / 0.85), "Frost Armor rank 3: 18% less damage taken than rank 1's 15%: " .. tostring(h1) .. " " .. tostring(h3))
-- a rank written straight into the save is used at once
local live = T:AbilityLive("WARRIOR")
local hs
for _, a in ipairs(live) do if a.key == "hs" then hs = a end end
local w = freshCat("WARRIOR", 60); w.abilities.hs = true
w.abilityRanks.hs = 3
ok(T:AbilityLive("WARRIOR")[1].value == 1.75 and T:AbilityLive("WARRIOR")[1].rank == 3, "rank 3 from the save")
w.abilityRanks.hs = 5
ok(T:AbilityLive("WARRIOR")[1].value == 1.95 and hs.value == 1.95, "rank 5 from the save, in the same table")
w.abilities.hs = nil
ok(T:AbilityLive("WARRIOR")[1].rank == 0, "not learned: rank 0")
T.AdvEvent = orig

-- the fight visuals: a stun lasts as long as the rank says
local FXC = T.AdvFX
local layer = CreateFrame("Frame")
layer.CreateTexture = function() local t = CreateFrame("Frame"); t.SetVertexColor = function() end; return t end
local fx = FXC.New(layer, CreateFrame("Frame"), {
  slotPos = function(i) if i and i >= 1 and i <= 3 then return 300 + i * 60, 100 end end,
  slotFrame = function(i) return { mode = "scene", placed = "k", IsShown = function() return true end, actor = { SetSpellVisualKit = function() end } } end,
  float = function() end, shake = function() end, anim = function() end, target = function() return 1 end, die = function() end,
})
local p = freshCat("PALADIN", 60); p.abilities.hoj = true
for _, c in ipairs({ { nil, 3 }, { 2, 3.5 }, { 4, 4.5 } }) do
  p.abilityRanks.hoj = c[1]
  for i = 1, 3 do fx.stun[i] = 0 end
  fx:Ability({ key = "hoj", kind = "stun", target = 1, class = "PALADIN" })
  ok(near(fx.stun[1], c[2]), "the stun shows for the rank's length: " .. tostring(fx.stun[1]) .. " for " .. c[2])
end

-- the ability bar's tooltip
T:SetClass("WARRIOR")
local wc = freshCat("WARRIOR", 60)
wc.abilities.hs, wc.abilities.sw = true, true
wc.abilityRanks.hs = 3
if not T.window then T:ToggleWindow() end
local win = T.window
win:SelectTab(2); win:Refresh()
local btns = T.UI.advAbilityButtons
local function tip(b)
  local lines = {}
  local add = GameTooltip.AddLine
  GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
  b.scripts.OnEnter(b)
  GameTooltip.AddLine = add
  return lines
end
local seen = {}
for _, b in ipairs(btns) do
  if b:IsShown() and b.a then
    local l = tip(b)
    seen[b.a.key] = table.concat(l, " | ")
    for _, line in ipairs(l) do plain(line, "bar tooltip") end
  end
end
ok(seen.hs and seen.hs:find("Heroic Strike | Rank 3 of 8 | Deals 175% of your DPS. | 6 sec cooldown | A strong attack.", 1, true), "Heroic Strike's tooltip: " .. tostring(seen.hs))
ok(seen.sw and seen.sw:find("Shield Wall | -60% damage taken for 8 sec. | 60 sec cooldown", 1, true) and not seen.sw:find("Rank", 1, true), "Shield Wall: one rank, no rank line: " .. tostring(seen.sw))
return "every kind at its rank"
'''

UI = r'''
T.db.ui.chat = true
-- string widths as in test_mine_camp.py: about 6.3 px a letter in the normal font, 5.0 in the small ones
local SMALL = { GameFontHighlightSmall = true, GameFontDisableSmall = true, GameFontNormalSmall = true }
local function width(s, font)
  local t = strip(s)
  local icons = 0
  for _ in tostring(s or ""):gmatch("|T.-|t") do icons = icons + 14 end
  return #t * (SMALL[font] and 5.0 or (font == "GameFontNormalLarge" and 8.4 or 6.3)) + icons
end
if not T.window then T:ToggleWindow() end
local win = T.window
local page = T.UI.abilitiesPage
local A = page.abil
-- the mock's buttons keep no enabled state: these do
local function track(b) b.enabled = true; b.SetEnabled = function(self, x) self.enabled = x and true or false end end
track(A.trainAll)
for _, r in ipairs(A.rows) do track(r.learn) end
local asked
StaticPopupDialogs = {}
StaticPopup_Show = function(name, text) asked = { name = name, text = text }; return asked end
local function tipLines(f)
  local lines = {}
  local add = GameTooltip.AddLine
  GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
  f.scripts.OnEnter(f)
  GameTooltip.AddLine = add
  return lines
end
local checked, accepted = 0, 0
local function checkPage(class, level, coins, layout)
  local where = class .. " " .. level .. " " .. coins .. " " .. layout
  win:SelectTab(3); win:Refresh()
  ok(width(A.sub:GetText(), "GameFontDisableSmall") <= 400, "the subtitle fits: " .. A.sub:GetText())
  local steps = T:AbilitySteps(class)
  local plan, total = T:AbilityTrainPlan(class, coins)
  ok(A.trainAll:GetText() == "Train all (" .. #steps .. ")", "Train all count: " .. where .. " " .. tostring(A.trainAll:GetText()))
  ok(width(A.trainAll:GetText(), "GameFontNormal") <= 110, "Train all fits")
  ok((A.trainAll.enabled ~= false) == (#plan > 0), "Train all is on when a step is affordable: " .. where)
  local tl = tipLines(A.trainAll)
  for _, l in ipairs(tl) do plain(l, "Train all tooltip") end
  if #plan > 0 then ok(tl[2]:find("cheapest first", 1, true) and tl[2]:find(T.Commas(total) .. " TapCoins.", 1, true), "Train all tooltip: " .. tostring(tl[2]))
  elseif #steps == 0 then
    local more = false
    for _, ab in ipairs(T.ABILITIES[class]) do if T:AbilityNextRank(class, ab.key) then more = true end end
    ok(tl[2] == (more and "Nothing new to learn or train at this level. New ranks come as your cat levels up." or "Every ability is at its highest rank."), "nothing to train: " .. tostring(tl[2]))
  else ok(tl[2]:find("You need", 1, true), "short: " .. tostring(tl[2])) end
  local list = T.ABILITIES[class]
  for i, r in ipairs(A.rows) do
    local ab = list[i]
    if not ab then ok(not r:IsShown(), "spare row hidden") else
      checked = checked + 1
      local rw = where .. " " .. ab.key
      local rank, n = T:AbilityRank(class, ab.key), #ab.ranks
      -- (1.9.1 review) the rank in its own small text after the name
      local title, rankT = r.name:GetText(), r.rank:GetText() or ""
      local name = title .. (rankT ~= "" and ("  " .. rankT) or "")
      local desc, kind, nxt, btn = r.desc:GetText(), r.kind:GetText(), r.next:GetText(), r.learn:GetText()
      for _, t in ipairs({ name, desc, kind, nxt }) do plain(t, rw) end
      -- the name line and its rank
      if rank == 0 then ok(strip(name) == ab.name .. "  (level " .. ab.level .. ")", "not learned: " .. strip(name))
      elseif n > 1 then ok(strip(name) == ab.name .. "  Rank " .. rank .. " of " .. n, "rank text: " .. strip(name))
      else ok(strip(name) == ab.name, "one rank: no rank text: " .. strip(name)) end
      ok(desc == T.AbilityText(ab, ab.ranks[math.max(1, rank)]), "the numbers of its rank: " .. rw)
      ok(strip(kind):find(T.ABILITY_KIND_TEXT[ab.kind], 1, true) == 1 and (ab.cd == 0 or strip(kind):find(ab.cd .. " sec cooldown", 1, true)), "kind and cooldown: " .. strip(kind))
      -- the next rank and the button
      local nr, nrow, cost, levelOk = T:AbilityNextRank(class, ab.key)
      local on = r.learn.enabled ~= false
      if rank == 0 then
        ok(strip(nxt) == "", "nothing under an unlearned one: " .. rw)
        if level >= ab.level then ok(strip(btn) == " " .. T.Commas(cost) and on == (coins >= cost), "learn price: " .. rw .. " " .. strip(btn))
        else ok(btn == "Level " .. ab.level and not on, "Level N: " .. rw) end
      elseif not nr then
        if n > 1 then ok(btn == "Max rank" and not on and strip(nxt) == "Highest rank", "Max rank: " .. rw)
        else ok(btn == "Known" and not on and strip(nxt) == "", "Known: " .. rw) end
      elseif levelOk then
        ok(strip(btn) == " " .. T.Commas(cost) and on == (coins >= cost) and strip(nxt) == "Rank " .. nr .. " ready", "train price: " .. rw .. " " .. strip(btn) .. " " .. strip(nxt))
        ok(nxt:find("|cff40ff40", 1, true) == 1, "ready is green")
      else
        ok(btn == "Level " .. nrow.level and not on and strip(nxt) == "Rank " .. nr .. " at level " .. nrow.level, "next rank waits: " .. rw .. " " .. strip(nxt))
      end
      -- every text inside its space (the row is 528 wide: the icon ends at 46, the right column at 416)
      ok(width(desc, "GameFontHighlightSmall") <= 270, "the numbers line fits: " .. rw .. " " .. desc)
      ok(width(nxt, "GameFontHighlightSmall") <= 112, "the next-rank text fits: " .. strip(nxt))
      ok(46 + width(title, "GameFontNormal") + (rankT ~= "" and 6 + width(rankT, "GameFontDisableSmall") or 0) + 8 <= 428 - width(kind, "GameFontDisableSmall") * 0.9,
        "the name and its rank clear the kind: " .. strip(name) .. " / " .. strip(kind))
      ok(width(btn, "GameFontNormal") <= 78, "the button text fits: " .. strip(btn))
      -- the tooltip
      local tl = tipLines(r)
      local all = table.concat(tl, " | ")
      for _, l in ipairs(tl) do plain(l, "row tooltip") end
      ok(tl[1] == ab.name, "tooltip name")
      if rank > 0 then ok(all:find("Now: " .. T.AbilityText(ab, ab.ranks[rank]), 1, true), "Now line: " .. all) end
      if nr == 1 then ok(all:find(string.format("Learn it at level %d: %s %s TapCoins.", ab.level, T.AbilityText(ab, ab.ranks[1]), T.Commas(cost)), 1, true), "learn line: " .. all)
      elseif nr then ok(all:find(string.format("Next: Rank %d at level %d: %s %s TapCoins.", nr, nrow.level, T.AbilityText(ab, nrow), T.Commas(cost)), 1, true), "Next line: " .. all)
      elseif n > 1 then ok(all:find("This is its highest rank.", 1, true), "top: " .. all) end
      if rank > 0 and n > 1 then ok(tl[2] == "Rank " .. rank .. " of " .. n, "tooltip rank: " .. all) end
    end
  end
end
for _, cl in ipairs(T.CLASSES) do
  T:SetClass(cl.key)
  for _, level in ipairs({ 1, 24, 60 }) do
    local cd = freshCat(cl.key, level)
    -- a mix: at 24, everything learned with every other ability at its highest rank for the level;
    -- at 60, the multi-rank ones split between rank 1, the middle and the top
    if level > 1 then
      for i, ab in ipairs(T.ABILITIES[cl.key]) do
        if ab.level <= level then
          cd.abilities[ab.key] = true
          local top = 1
          for r, row in ipairs(ab.ranks) do if row.level <= level then top = r end end
          local pick = (i % 3 == 0) and top or ((i % 3 == 1) and 1 or math.max(1, math.floor(top / 2)))
          if level == 24 and i % 2 == 0 then pick = top end
          if pick >= 2 then cd.abilityRanks[ab.key] = pick end
        end
      end
      if level == 24 then
        -- one learnable ability left to learn
        for _, ab in ipairs(T.ABILITIES[cl.key]) do if ab.level <= 24 and ab.level > 1 then cd.abilities[ab.key] = nil; cd.abilityRanks[ab.key] = nil; break end end
      end
    end
    for _, coins in ipairs({ 0, 10000000 }) do
      T.db.coins = coins
      for _, layout in ipairs({ "full", "compact" }) do
        win:SetCompact(layout == "compact")
        checkPage(cl.key, level, coins, layout)
      end
      win:SetCompact(false)
    end
  end
end
-- Train all's Yes / No box, then Yes: the plan bought for the TapCoins it said
T:SetClass("SHAMAN")
local cd = freshCat("SHAMAN", 24)
T.db.coins = 3000
win:SelectTab(3); win:Refresh()
local plan, total, learns, ranks = T:AbilityTrainPlan("SHAMAN", 3000)
asked = nil
A.trainAll.scripts.OnClick(A.trainAll)
ok(asked and asked.text == string.format("%s for %s TapCoins?", T.AbilityPlanText(learns, ranks, true), T.Commas(total)), "the question: " .. tostring(asked and asked.text))
plain(asked and asked.text, "the question")
ok(T.db.coins == 3000, "nothing bought before Yes")
StaticPopupDialogs.TAPCATFOREVER_FAIRE.OnAccept(asked, asked.data)
ok(T.db.coins == 3000 - total and total > 0, "Yes buys the plan: " .. total)
-- TapCoins that come in while the box is open buy nothing more than the question named
for _, class in ipairs({ "SHAMAN", "WARRIOR" }) do
  T:SetClass(class)
  freshCat(class, class == "WARRIOR" and 60 or 30)
  T.db.coins = 3000
  win:SelectTab(3); win:Refresh()
  local plan2, total2, l2, r2 = T:AbilityTrainPlan(class, 3000)
  local want = {}
  for _, st in ipairs(plan2) do want[st.ab.key] = st.rank end
  asked = nil
  A.trainAll.scripts.OnClick(A.trainAll)
  ok(asked and asked.text == string.format("%s for %s TapCoins?", T.AbilityPlanText(l2, r2, true), T.Commas(total2)), "the question: " .. tostring(asked and asked.text))
  T.db.coins = 3000 + 60000
  StaticPopupDialogs.TAPCATFOREVER_FAIRE.OnAccept(asked, asked.data)
  ok(T.db.coins == 63000 - total2, "TapCoins that came in buy nothing more: " .. class .. " spent " .. (63000 - T.db.coins) .. " of " .. total2)
  for _, ab in ipairs(T.ABILITIES[class]) do ok(T:AbilityRank(class, ab.key) == (want[ab.key] or 0), "exactly the plan: " .. class .. " " .. ab.key) end
  -- and fewer TapCoins than asked: it buys what they still allow, never going below zero
  freshCat(class, class == "WARRIOR" and 60 or 30)
  T.db.coins = 3000
  win:Refresh()
  asked = nil
  A.trainAll.scripts.OnClick(A.trainAll)
  T.db.coins = 500
  StaticPopupDialogs.TAPCATFOREVER_FAIRE.OnAccept(asked, asked.data)
  ok(T.db.coins >= 0 and T.db.coins < 500, "fewer TapCoins: buys less: " .. T.db.coins)
end
-- Train all's tooltip with nothing left: below 60 more ranks come later; at the top nothing does
T:SetClass("ROGUE")
freshCat("ROGUE", 40)
T:AbilityTrainForLevel("ROGUE")
T.db.coins = 10000000
win:Refresh()
local tl = tipLines(A.trainAll)
ok(A.trainAll:GetText() == "Train all (0)" and A.trainAll.enabled == false and tl[2] == "Nothing new to learn or train at this level. New ranks come as your cat levels up.", "level 40, all trained: " .. tostring(tl[2]))
freshCat("ROGUE", 60)
T:AbilityTrainForLevel("ROGUE")
win:Refresh()
tl = tipLines(A.trainAll)
ok(A.trainAll:GetText() == "Train all (0)" and A.trainAll.enabled == false and tl[2] == "Every ability is at its highest rank.", "level 60, all at the top: " .. tostring(tl[2]))
-- a row's button learns, then trains
T:SetClass("WARRIOR")
cd = freshCat("WARRIOR", 60)
T.db.coins = 100000
win:Refresh()
local row = A.rows[1]
row.learn.scripts.OnClick(row.learn)
ok(T:AbilityRank("WARRIOR", "hs") == 1, "the button learns")
win:Refresh()
row.learn.scripts.OnClick(row.learn)
ok(T:AbilityRank("WARRIOR", "hs") == 2 and T.db.coins == 100000 - 15 - 100, "then trains: " .. T.db.coins)
StaticPopupDialogs, StaticPopup_Show = nil, nil
return string.format("%d rows checked", checked)
'''

LEVELUP = r'''
T.db.ui.chat = true
local function notices(n0)
  local t = {}
  for _, l in ipairs(chatSince(n0)) do if l:find("can now", 1, true) then t[#t + 1] = l end end
  return t
end
T:SetClass("WARRIOR")
local cd = freshCat("WARRIOR", 15)
cd.abilities.hs, cd.abilities.bs, cd.abilities.rend, cd.abilities.tc = true, true, true, true
cd.abilityRanks.hs = 2
local n0 = #_notes
T:LevelUp("WARRIOR")
local l = notices(n0)
ok(cd.level == 16 and #l == 1 and l[1]:find("Your Warrior cat can now train Heroic Strike (Rank 3). Click Abilities at the top of the Adventure tab to train it.", 1, true), "level 16: " .. tostring(l[1]))
n0 = #_notes
T:LevelUp("WARRIOR")
ok(cd.level == 17 and #notices(n0) == 0, "level 17: nothing new, no line")
-- several at once, and one to learn (a cat that kept up with its training)
cd.level = 39
cd.abilities.exe = true
cd.abilityRanks.hs, cd.abilityRanks.rend, cd.abilityRanks.exe = 5, 4, 2
n0 = #_notes
T:LevelUp("WARRIOR")
l = notices(n0)
ok(#l == 1 and l[1]:find("Your Warrior cat can now train Heroic Strike (Rank 6), Rend (Rank 5) and Execute (Rank 3), and learn Mortal Strike. Click Abilities at the top of the Adventure tab to train and learn them.", 1, true), "level 40: " .. tostring(l[1]))
plain(l[1], "level-up line")
-- earlier ranks never trained: the page offers Rank 2 first, so the line says "up to"
cd = freshCat("WARRIOR", 55)
cd.abilities.hs, cd.abilities.exe = true, true
n0 = #_notes
T:LevelUp("WARRIOR")
l = notices(n0)
ok(#l == 1 and l[1]:find("Your Warrior cat can now train Heroic Strike (up to Rank 8) and Execute (up to Rank 5). Click Abilities at the top of the Adventure tab to train them.", 1, true), "level 56, untrained: " .. tostring(l[1]))
plain(l[1], "level-up line")
-- learning only
freshCat("WARRIOR", 23)
ok(T:AbilityLevelText("WARRIOR", 24) == "Your Warrior cat can now learn Execute. Click Abilities at the top of the Adventure tab to learn it.", "learning only: " .. tostring(T:AbilityLevelText("WARRIOR", 24)))
-- a cat an expedition levels (not the one you play)
local p = freshCat("PALADIN", 9)
p.abilities.sor, p.abilities.hl, p.abilities.judge, p.abilities.hoj = true, true, true, true
n0 = #_notes
T:AddClassXP("PALADIN", T.XPForLevel(9))
l = notices(n0)
ok(p.level == 10 and #l == 1 and l[1]:find("Your Paladin cat can now train Judgement (Rank 2) and learn Devotion Aura. Switch to your Paladin cat and click Abilities at the top of the Adventure tab to train and learn them.", 1, true), "an expedition's level: " .. tostring(l[1]))
-- (1.9.1) a quiet notice: in /tcf log, in chat only with "Notices in chat" on, never on screen
local s1, k1 = #_shown, #_chat
n0 = #_notes
local p1 = freshCat("PALADIN", 13)
p1.abilities.hl = true
T:LevelUp("PALADIN")
local inChat = 0
for i = k1 + 1, #_chat do if _chat[i]:find("can now", 1, true) then inChat = inChat + 1 end end
ok(#notices(n0) == 1 and inChat == 1, "Notices in chat on: in the log and in chat")
for i = s1 + 1, #_shown do ok(not _shown[i]:find("can now", 1, true), "not on screen: " .. _shown[i]) end
T.db.ui.chat = false
local p2 = freshCat("PALADIN", 13)
p2.abilities.hl = true
s1, k1 = #_shown, #_chat
n0 = #_notes
T:LevelUp("PALADIN")
ok(p2.level == 14 and #notices(n0) == 1, "Notices in chat off: still in /tcf log")
ok(#_chat == k1, "and nothing in chat: " .. tostring(_chat[#_chat]))
for i = s1 + 1, #_shown do ok(not _shown[i]:find("can now", 1, true), "not on screen: " .. _shown[i]) end
T.db.ui.chat = true
return "ok"
'''

ACH = r'''
local a = T.CLASS_ACH_BY_ID.c_ranks
ok(a and a.name == "Trained to the Whiskers" and a.coins == 5 and a.chest == "heroic" and a.stat == "ranks", "the achievement")
-- learning every ability isn't "Fully Trained" any more: same id, a new name
ok(T.CLASS_ACH_BY_ID.c_abil.name == "Every Trick in the Book", "c_abil's name: " .. T.CLASS_ACH_BY_ID.c_abil.name)
local pos = {}
for i, x in ipairs(T.CLASS_ACHIEVEMENTS) do pos[x.id] = i end
ok(pos.c_ranks == pos.c_abil + 1, "right after Every Trick in the Book")
for _, cl in ipairs(T.CLASSES) do
  ok(T:ClassAchGoal(a, cl.key) == #T.ABILITIES[cl.key], "goal: every ability of " .. cl.key)
  ok(T:ClassAchDesc(a, cl.key) == "Train every ability of this class to its highest rank.", "desc")
end
-- everything else already earned, so only this one can come
local function onlyThis(class)
  T.db.classAch[class] = {}
  for _, x in ipairs(T.CLASS_ACHIEVEMENTS) do if x.id ~= "c_ranks" then T.db.classAch[class][x.id] = 1 end end
end
T.db.classAch = T.db.classAch or {}
local M = "MAGE"
T:SetClass(M)
onlyThis(M)
local cd = freshCat(M, 60)
T:AbilityTrainForLevel(M)
cd.abilityRanks.fb = 10
ok(T:ClassStat("ranks", M) == #T.ABILITIES[M] - 1, "one short: " .. T:ClassStat("ranks", M))
T:CheckAchievements()
ok(not T:ClassAchEarned(M, "c_ranks"), "not earned one rank short")
cd.abilityRanks.fb = 11
local c0, h0 = T.db.coins, T:ChestsOf("heroic", M)
T:CheckAchievements()
ok(T:ClassAchEarned(M, "c_ranks") and T.db.coins == c0 + 5, "earned at the top: +5 TapCoins")
ok(T:ChestsOf("heroic", M) == h0 + 1, "a Heroic Cache in the Mage's bag")
-- single-rank abilities count once learned
local W = "WARRIOR"
local w = freshCat(W, 60)
w.abilities.sw = true
ok(T:ClassStat("ranks", W) == 1, "Shield Wall counts once learned")
w.abilities.hs = true
ok(T:ClassStat("ranks", W) == 1, "Heroic Strike at rank 1 doesn't")
w.abilityRanks.hs = 8
ok(T:ClassStat("ranks", W) == 2, "at rank 8 it does")
-- credited at login, for a cat you aren't playing, its chest in its own bag
onlyThis(W)
T:AbilityTrainForLevel(W)
local hw = T:ChestsOf("heroic", W)
_fire("PLAYER_LOGIN")
ok(T:ClassAchEarned(W, "c_ranks"), "credited at login")
ok(T:ChestsOf("heroic", W) == hw + 1, "its chest in the Warrior's bag: " .. (T:ChestsOf("heroic", W) - hw))
return "ok"
'''

BOOSTS = r'''
local keys = {}
for _, b in ipairs(T.TEST_BOOSTS) do keys[b.key] = b end
ok(keys.abilranksnow and keys.abilranks1 and keys.abilforget, "the three boosts")
ok(keys.abilranksnow.group == "Abilities" and keys.abilranksnow.all and not keys.abilranks1.all and not keys.abilforget.all, "group and All")
T:SetClass("WARRIOR")
local cd = freshCat("WARRIOR", 24)
T.db.ui.testMode = nil
ok(not T:TestBoost("abilranksnow") and next(cd.abilities) == nil, "test mode only")
T.db.ui.testMode = true
ok(T:TestBoost("abilranksnow"), "every rank for this level")
local want = { hs = 4, bs = 3, rend = 3, tc = 2, exe = 1, sw = 0, ww = 0, ms = 0, reck = 0 }
for k, r in pairs(want) do ok(T:AbilityRank("WARRIOR", k) == r, "level 24: " .. k .. " rank " .. r .. ": " .. T:AbilityRank("WARRIOR", k)) end
-- New day and New week leave ranks alone
T:TestNewDay(); T:TestNewWeek()
for k, r in pairs(want) do ok(T:AbilityRank("WARRIOR", k) == r, "after New day and New week: " .. k) end
ok(T:TestBoost("abilranks1"), "back to rank 1")
for k, r in pairs(want) do ok(T:AbilityRank("WARRIOR", k) == math.min(r, 1), "rank 1 kept learned: " .. k) end
ok(T:TestBoost("abilforget") and next(cd.abilities) == nil and next(cd.abilityRanks) == nil, "forget all")
T.db.ui.testMode = nil
return "ok"
'''

def lua_part(lua, code, name):
    src = PRE + "\nlocal __r = (function()\n" + code + "\nend)()\nreturn table.concat(fails, '\\n'), __r"
    fails, r = lua.execute(src)
    if fails:
        lines = fails.split("\n")
        raise AssertionError("ability ranks (%s): %d failed: %s" % (name, len(lines), " || ".join(lines[:12])))
    return r

def load_190(seed):
    """The addon with 1.9.0's Abilities.lua and Adventure.lua (tools/tests/fixtures), the rest as now."""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import test_harness as H
    subs = {"Abilities.lua": os.path.join(HERE, "fixtures", "Abilities_1_9_0.lua"),
            "Adventure.lua": os.path.join(HERE, "fixtures", "Adventure_1_9_0.lua")}
    lua = H.L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(H.MOCK)
    ns = lua.eval("{}")
    toc = open(os.path.join(ROOT, "TapCatForever.toc")).read().splitlines()
    for fn in [l.strip() for l in toc if l.strip().endswith(".lua")]:
        path = subs.get(fn, os.path.join(ROOT, fn.replace("\\", "/")))
        src = open(path, encoding="utf-8").read()
        chunk = lua.execute("return function(src, name) return assert(loadstring(src, name)) end")(src, "@" + fn)
        lua.execute("return function(f) setfenv(f, setmetatable({ os = false, io = false, require = false, loadfile = false, dofile = false }, { __index = _G, __newindex = _G })) end")(chunk)
        chunk("TapCatForever", ns)
    lua.execute('TapCatForever.MASTERWORK_CHANCE = 0')
    lua.execute('function TapCatForever:TestModeOn() return self.db and self.db.ui and self.db.ui.testMode and true or false end')
    lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    return lua

UNDO_CLASS_PASS = r'''
local T = TapCatForever
local ORIG = { WARLOCK = { vw = { value = 0.15 }, dl = { heal = 0.15 }, coil = { heal = 0.10 } },
  HUNTER = { fd = { value = 0.25, cd = 60 }, pet = { ward = false } }, ROGUE = { evas = { cd = 60, dur = 10, ward = false } },
  MAGE = { barrier = { cd = 30 } }, WARRIOR = { ms = { kind = "nuke", heal = false } },
  DRUID = { bark = { cd = 60, dur = 12, ward = false } } }
for class, list in pairs(T.CLASS_PASS or {}) do
  for key, ch in pairs(list) do
    local ab = T.AbilityByKey(class, key)
    local o = ORIG[class] and ORIG[class][key] or {}
    for _, row in ipairs(ab.ranks) do
      if ch.vmul then row.value = row.value / ch.vmul end
      if o.value then row.value = o.value end
      if o.heal ~= nil then row.heal = o.heal or nil end
      if o.cd then row.cd = o.cd end
      if o.dur then row.dur = o.dur end
    end
    local r1 = ab.ranks[1]
    ab.value, ab.heal, ab.cd, ab.dur = r1.value, r1.heal, r1.cd, r1.dur
    if o.kind then ab.kind = o.kind end
    if o.ward == false then ab.ward = nil end
  end
end
T.CLASS_DAMAGE = {}
if T.RAID then T.RAID.ARMOR_THROUGH = 0 end
T.RaidWeeklyRoll = nil   -- (2.0's weekly loot roll on a raid boss kill draws a random number of its own)
'''


def undo_class_pass(lua):
    lua.execute(UNDO_CLASS_PASS)
    return lua


def check(seed, load_addon):
    sys.path.insert(0, HERE)
    import test_deathroll as TD
    out = []
    # data
    lua = load_addon()
    lua.execute(frozen_lua())
    out.append(lua_part(lua, DATA, "data"))
    # train
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    out.append(lua_part(lua, TRAIN, "train"))
    # save: a 1.9.0-shaped save, loaded again
    S = load_addon()
    S.execute(TD.CLIENT)
    lua_part(S, SAVE, "save (writing)")
    old = S.eval("_save190")
    lua = load_addon(login=False)
    lua.execute(TD.CLIENT)
    lua.execute("TapCatForeverDB = loadstring(%r)()" % ("return " + old))
    lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    lua_part(lua, SAVE2, "save")
    # an untrained cat fights event for event as in 1.9.0
    fights = [("WARRIOR", 60, "mc"), ("PALADIN", 60, "mc"), ("HUNTER", 60, "mc"), ("ROGUE", 60, "mc"), ("PRIEST", 60, "mc"),
              ("SHAMAN", 60, "mc"), ("MAGE", 60, "mc"), ("WARLOCK", 60, "mc"), ("DRUID", 60, "mc"),
              ("WARLOCK", 30, "sm"), ("PALADIN", 36, "uld")]
    events = casts = 0
    for cls, lvl, tier in fights:
        logs = []
        # (2.0) the class pass changed level 60 fights on purpose (tools/tests/test_class_pass.py): it is taken
        # back out here, so this still shows that the ranks themselves change nothing for an untrained cat
        for loader in (lambda: undo_class_pass(load_addon()), lambda: undo_class_pass(load_190(seed))):
            l = loader()
            f = l.execute("return function(...) local f = assert(loadstring([==[" + FIGHT + "]==])); return f(...) end")
            text, n = f(cls, lvl, tier, 150, seed)
            logs.append((text, n))
        a, b = logs
        if a[0] != b[0]:
            la, lb = a[0].split("\n"), b[0].split("\n")
            i = next((k for k in range(min(len(la), len(lb))) if la[k] != lb[k]), min(len(la), len(lb)))
            raise AssertionError("ability ranks (save): %s level %d in %s differs from 1.9.0 at event %d: %r vs %r"
                                 % (cls, lvl, tier, i, la[i] if i < len(la) else None, lb[i] if i < len(lb) else None))
        ck(a[1] > 0, "%s casts abilities in the fight" % cls)
        events += len(a[0].split("\n")); casts += a[1]
    # combat
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    out.append(lua_part(lua, COMBAT, "combat"))
    # ui
    lua = load_addon()
    out.append(lua_part(lua, UI, "ui"))
    # level-up line
    lua = load_addon()
    lua_part(lua, LEVELUP, "levelup")
    # achievement
    lua = load_addon()
    lua_part(lua, ACH, "ach")
    # boosts
    lua = load_addon()
    lua_part(lua, BOOSTS, "boosts")
    print("ability ranks section (%s; train and Train all; a 1.9.0 save at rank 1 and %d fights, %d events and %d casts, the same as 1.9.0; "
          "%s; the Abilities page: %s; the level-up line; Trained to the Whiskers; the test boosts): all checks passed"
          % (out[0], len(fights), events, casts, out[2], out[3]))

if __name__ == "__main__":
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    os.chdir(ROOT)
    import test_harness
    check(int(sys.argv[1]) if len(sys.argv) > 1 else 1, test_harness.load_addon)
