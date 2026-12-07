# 1.8.0 Cross-Pollination, the Herbalism mini-game, and the Grove, its incremental layer (GroveData.lua,
# GroveBed.lua, Grove.lua, GroveArt.lua, UI_Grove.lua, UI_GroveHub.lua) and its hooks (the kit's
# function-valued charge interval and overflow charges, the garden's growth and harvest hooks, the
# Professions page card under the garden, the garden's Bless button, the Compendium's source lines).
# Data: 5 beds with growable flowers, 12 hybrids (9 secret, 3 triples) whose flowers grow in their bed,
# 14 upgrades and their prices, Grove Mastery ranks, every texture on disk.
# The bed: a bot that flies like a quick player reaches an S on every bed with the upgrades, the same
# seed gives the same bed, a lazy bee gets a low grade, wasps knock off pollen, golden pollen never fades.
# Rules: who plays (Herbalism) and the one free practice round; Fresh rounds pay seconds of the cat's own
# income through ONE EarnGold (at most 3,600 a day per cat), Nectar x2, Blessed Seeds (12 a day, hold one per plot),
# reputation (the mini-games' shared 250 a day per cat), TapCoins (1 an A or S, 5 for the day's first S, 15 a day per account),
# 3 skill-up rolls; practice pays Nectar and rolls from 30 a day; hybrids go into the journal, Swiftthistle,
# Wildvine and Black Lotus with their caps (per cat and per account) and the lotus pity; Hybrid Lore.
# The Grove: upgrades, the hive (warm, cold, the Cellar), its auto rounds from overflow charges, Swarm
# (gain, minimum, keeps, resets), Grove Mastery (perks, titles, items, TapCoins once per account),
# milestones, the garden's growth and Blessed Seeds, a sale giving blessings back, merge, repair of broken
# saves, the Trade Quest counter, the Apiarist perk, test boosts.
# UI: the card under the garden (Fresh rounds, Nectar, the hive), the Grove readout beside Renown, the takeover and its four tabs, flying the bee with the cursor, the result card,
# buying, the Swarm card, the locked card and the free round, no new textures once warm, the garden's
# Bless button. Plain text: no exclamation marks or em dashes in player-facing strings and the notes.
import os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")


def check(seed, load_addon):
    _data(seed, load_addon)
    _bed(seed, load_addon)
    _rules(seed, load_addon)
    _finds(seed, load_addon)
    _review(seed, load_addon)
    _final(seed, load_addon)
    _grove(seed, load_addon)
    _garden(seed, load_addon)
    _ui(seed, load_addon)
    _cats(seed, load_addon)
    _board(seed, load_addon)
    _text()
    print("cross-pollination section (beds, hybrids, upgrades, art; a bot to S on every bed; who plays and the "
          "free round, Fresh gold in income seconds with Renown once, Nectar, seeds, reputation, TapCoins, skill, "
          "caps per cat and per account; hybrids, Swiftthistle, Wildvine, Black Lotus and pity, lore; upgrades, "
          "hive warm, cold and Cellar, auto rounds, Swarm, Mastery, milestones; garden growth and blessings, "
          "merge, repair, quests, perk, boosts; the leaderboard's Grove Mastery field and board; the garden's card, takeover, flying, tabs, locked card, pools, "
          "Bless button; plain text): all checks passed")


PRELUDE = r'''
  local T = TapCatForever
  local PG, GV = T.PG, T.GV
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local function near(a, b, eps) return math.abs((a or 0) - (b or 0)) <= (eps or 1e-6) * math.max(1, math.abs(b or 0)) end
  _now = 1900000000 - 1900000000 % 86400 + 3600
  time = function() return _now end
  GetServerTime = function() return _now end
  T:SetClass("MAGE")
  local realUnlocked = T.ProfUnlocked
  local herbOpen = true
  T.ProfUnlocked = function(self, p) if p == "herbalism" then return herbOpen end return realUnlocked(self, p) end
  local function setHerb(on) herbOpen = on end
  local function learn(skill) T:ProfState().skill.herbalism = skill or 1 end
  -- a quick player: flies to the best flower, re-thinking every 0.15 s, the mouse at 900 units a second
  local function FLY(bed, lazy)
    local cx, cy = GV.START_X, GV.START_Y
    local tgt
    local tick = 0
    while not bed:Done() and tick < 5000 do
      tick = tick + 1
      local bee = bed.bee
      if not bed.started then
        tgt = { GV.START_X, GV.START_Y }
        if bed.hover == "start" and bed.hoverFrac >= 1 then bed:Begin() end
      elseif tick % (lazy and 60 or 5) == 0 or not tgt then
        local best, bd
        for i, f in ipairs(bed.flowers) do
          local k = bed:Action(f)
          if k then
            local d = (bee.x - f.x) ^ 2 + (bee.y - f.y) ^ 2
            local pri = (k == "collect" or k == "collect_hybrid") and 1 or 0
            if k == "collect_gold" then pri = -1 end
            if not best or pri < best[2] or (pri == best[2] and d < bd) then best, bd = { i, pri }, d end
          end
        end
        if best then tgt = { bed.flowers[best[1]].x, bed.flowers[best[1]].y } end
      end
      if tgt then
        local tx, ty = tgt[1], tgt[2]
        for _, w in ipairs(bed.wasps) do
          local dd = (bee.x - w.x) ^ 2 + (bee.y - w.y) ^ 2
          if dd < 55 * 55 then local k = 70 / math.sqrt(dd + 1); tx, ty = tx + (bee.x - w.x) * k, ty + (bee.y - w.y) * k end
        end
        local dx, dy = tx - cx, ty - cy
        local dd = math.sqrt(dx * dx + dy * dy)
        local mv = 900 / 30
        if dd > mv then cx, cy = cx + dx / dd * mv, cy + dy / dd * mv else cx, cy = tx, ty end
        bed:SetCursor(cx, cy)
      end
      bed:Step(1 / 30)
      bed.events = {}
    end
    return bed:Result()
  end
  -- a finished round with the numbers given (pol, crosses = { {a, b [, c]} }, golden, lost, full)
  local function FAKE(o)
    o = o or {}
    local r, why = T:GroveNewRound({ bed = o.bed, seed = 7 })
    if not r then return nil, why end
    T:GroveBegin(r)
    local b = r.bedObj
    local s = b.stats
    s.pol = o.pol or 0; s.polVal = o.polVal or s.pol; s.golden = o.golden or 0; s.lost = o.lost or 0
    for _, c in ipairs(o.crosses or {}) do b.crosses[#b.crosses + 1] = { a = c[1], b = c[2], c = c[3] }; s.crossN = s.crossN + 1 end
    b.t = (o.full == false) and 10 or GV.ROUND_SECS
    b.over = true
    return T:GroveFinish(r), r
  end
  local function grade(pol) local res = FAKE({ pol = pol }); return res and res.grade.key end
'''


def _run(lua, body, what):
    r = lua.execute(PRELUDE + body + "\n  return table.concat(fails, '; ')")
    if r:
        raise AssertionError("cross-pollination %s: %s" % (what, r))


def _data(seed, load_addon):
    lua = load_addon()
    _run(lua, r'''
  ck(#GV.BEDS == 5, "5 beds")
  local prevRun, prevMult = -1, 0
  for i, b in ipairs(GV.BEDS) do
    ck(b.key and b.name and b.about and b.par and b.par > 0, "bed fields " .. i)
    ck(b.run > prevRun and b.mult > prevMult, "beds grow in order " .. i); prevRun, prevMult = b.run, b.mult
    ck(GV.BED_BY_KEY[b.key] == b, "bed by key " .. b.key)
    local can = 0
    for _, h in ipairs(b.herbs) do
      local sd = T.SEED_BY_KEY[h]
      ck(sd, "a seed for " .. h)
      if sd and sd[7] <= b.skill then can = can + 1 end
    end
    ck(can >= 2, "at least two flowers grow at the bed's own skill " .. b.key)
    ck(#b.herbs >= 3, "room for a third flower " .. b.key)
  end
  ck(#GV.HYBRIDS == 12 and GV.SECRETS == 9, "12 hybrids, 9 secret")
  local seen, triples = {}, 0
  for _, h in ipairs(GV.HYBRIDS) do
    local id = GV.PairKey(h.herbs[1], h.herbs[2], h.herbs[3])
    ck(not seen[id], "one hybrid a pairing " .. h.key); seen[id] = true
    local bed = GV.BEDS[h.bed]
    local inBed = {}
    for _, k in ipairs(bed.herbs) do inBed[k] = true end
    for _, k in ipairs(h.herbs) do ck(inBed[k], h.key .. ": " .. k .. " grows in " .. bed.key) end
    ck(GV.HybridFor(h.herbs[2], h.herbs[1], h.herbs[3]) == h, "either order " .. h.key)
    if h.triple then triples = triples + 1; ck(#h.herbs == 3, "a triple has 3 flowers") end
    if h.herb then ck(T.RARE_BY_KEY[h.herb], "herb " .. h.herb) end
  end
  ck(triples == 3, "3 triples")
  -- a known cross past Elwynn is playable the moment its bed opens (Wildvine at Un'Goro needs Purple Lotus, 215)
  for _, h in ipairs(GV.HYBRIDS) do
    local bed = GV.BEDS[h.bed]
    if h.known and h.bed > 1 then
      for _, k in ipairs(h.herbs) do ck(T.SEED_BY_KEY[k][7] <= bed.skill, h.key .. ": " .. k .. " grows at " .. bed.key .. "'s skill " .. bed.skill) end
    end
    -- the two flowers a bed grows on its own at its opening skill are no secret pairing (a find is a pick)
    local first = {}
    for _, k in ipairs(bed.herbs) do if #first < 2 and T.SEED_BY_KEY[k][7] <= bed.skill then first[#first + 1] = k end end
    local hd = GV.HybridFor(first[1], first[2])
    ck(not hd or hd.known, "a bed's default pair is no secret: " .. bed.key .. " " .. tostring(hd and hd.key))
  end
  ck(GV.BEDS[GV.SWARM_BED].key == "felwood", "a Swarm opens with Felwood")
  ck(#GV.UPGRADES == 14, "14 upgrades")
  ck(GV.Cost("wings", 0) == 15 and GV.Cost("wings", 1) == 24 and GV.Cost("hive", 0) == 500 and GV.Cost("hive", 1) == nil, "costs")
  ck(GV.Cost("golden", 1) == 160000 and GV.Cost("meadow", 2) == nil, "costs past one level")
  for _, u in ipairs(GV.UPGRADES) do ck(u.name and u.text and u.icon, "upgrade fields " .. u.key) end
  ck(GV.MasteryRank(0) == 0 and GV.MasteryRank(10) == 1 and GV.MasteryRank(39) == 1 and GV.MasteryRank(40) == 2
    and GV.MasteryRank(4000) == 20 and GV.MasteryRank(1e9) == 20, "Mastery ranks: 10 x rank squared")
  for _, s in ipairs(GV.JOURNAL_STEPS) do if s.item then ck(T.ITEMS[s.item], "journal item " .. s.item) end end
  for _, id in ipairs({ "head_grove_crown", "head_grove_moon", "fx_grove_pollen", "fx_grove_gold", "fx_grove_swarm", "acc_grove_bee" }) do
    local it = T.ITEMS[id]
    ck(it and it.source == "grove" and T.ITEM_SOURCE_LINES.grove(T, it)[1], "item " .. id)
  end
  ck(T.VEC and T.VEC["cos:grove_crown:f"] and T.VEC["cos:grove_moon:f"] and T.VEC["cos:grove_bee:f"], "the cosmetics' drawings")
  ck(GV.GRADES[1].key == "S" and GV.GRADES[1].min == 0.9, "grades")
''', "data")
    art = os.path.join(ROOT, "Art")
    need = ["grove/bed_" + b for b in ("elwynn", "stv", "ungoro", "felwood", "moonglade")]
    need += ["grove/" + n for n in ("bee1", "bee2", "wasp1", "wasp2", "hornet1", "hornet2", "petals", "center", "leaves",
                                    "smokepot", "hive", "seed", "honey", "jelly", "seal", "plague", "startflower", "load", "gust",
                                    "mon_hive", "mon_wreath")]
    need += ["fx_grove_pollen", "fx_grove_swarm", "grove_crown", "grove_moon", "grove_bee",
             "v/k_grove_crown_f", "v/k_grove_moon_f", "v/k_grove_bee_f"]
    missing = [n for n in need if not os.path.exists(os.path.join(art, n + ".tga"))]
    if missing:
        raise AssertionError("cross-pollination art missing: " + ", ".join(missing))


def _bed(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local MAX = { wings = 10, sweet = 5, bigger = 3, magnet = 2, comb = 5, waggle = 3, hive = 1, smoke = 2, meadow = 2, golden = 2 }
  for bi, b in ipairs(GV.BEDS) do
    local sum, base, sMax = 0, 0, 0
    for s = 1, 6 do
      local sp = { b.herbs[1], b.herbs[2], b.herbs[3] }
      local r = FLY(GV.NewBed({ bed = b, species = sp, seed = s * 101 + bi, up = MAX }))
      sum = sum + r.score
      if r.score >= 0.9 then sMax = sMax + 1 end
      local r0 = FLY(GV.NewBed({ bed = b, species = { b.herbs[1], b.herbs[2] }, seed = s * 101 + bi }))
      base = base + r0.score
    end
    ck(sMax >= 4, b.key .. ": a quick player gets an S with the upgrades (" .. sMax .. " of 6)")
    ck(base / 6 >= 0.5 and base / 6 < 1.0, b.key .. ": without upgrades a quick player is between B and S on average: " .. base / 6)
    ck(sum / 6 > base / 6, b.key .. ": upgrades help")
  end
  -- rotting Plaguebloom and the smoke pot are never placed on a flower (or in its reach)
  local badP, badS, nP, nS = 0, 0, 0, 0
  for s = 1, 300 do
    for _, b in ipairs(GV.BEDS) do
      if (b.plague or 0) > 0 or s % 5 == 0 then
        local bed = GV.NewBed({ bed = b, species = { b.herbs[1], b.herbs[2], b.herbs[3] }, seed = s * 31 + 7, up = { smoke = 2, magnet = s % 2, meadow = 1 } })
        for _, q in ipairs(bed.plague) do
          nP = nP + 1
          for _, f in ipairs(bed.flowers) do if (q.x - f.x) ^ 2 + (q.y - f.y) ^ 2 < (q.r + GV.FLOWER_R) ^ 2 then badP = badP + 1; break end end
        end
        if bed.smoke then
          nS = nS + 1
          for _, f in ipairs(bed.flowers) do if (bed.smoke.x - f.x) ^ 2 + (bed.smoke.y - f.y) ^ 2 < (bed.reach + 30) ^ 2 then badS = badS + 1; break end end
        end
      end
    end
  end
  ck(nP > 100 and badP == 0, "no Plaguebloom on a flower: " .. badP .. " of " .. nP)
  ck(nS > 100 and badS <= nS * 0.02, "the smoke pot clear of the flowers' reach: " .. badS .. " of " .. nS)
  -- the same seed gives the same bed; a lazy bee does worse; the clock
  local b1 = GV.NewBed({ bed = GV.BEDS[1], seed = 42 })
  local b2 = GV.NewBed({ bed = GV.BEDS[1], seed = 42 })
  local same = #b1.flowers == #b2.flowers
  for i, f in ipairs(b1.flowers) do same = same and f.x == b2.flowers[i].x and f.y == b2.flowers[i].y and f.sp == b2.flowers[i].sp end
  ck(same, "the same seed, the same bed")
  local quick = FLY(GV.NewBed({ bed = GV.BEDS[1], seed = 9 }))
  local lazy = FLY(GV.NewBed({ bed = GV.BEDS[1], seed = 9 }), true)
  ck(lazy.score < quick.score, "a lazy bee does worse " .. lazy.score .. " " .. quick.score)
  ck(quick.full and near(quick.secs, GV.ROUND_SECS), "45 seconds")
  -- nothing happens before the start daisy; hovering it for 0.6 s starts the round
  local b = GV.NewBed({ bed = GV.BEDS[1], seed = 3 })
  b:SetCursor(20, 380)
  for _ = 1, 60 do b:Step(1 / 30) end
  ck(not b.started and b.t == 0, "waits for the start daisy")
  -- every species starts with two glowing flowers, a crossing count, two loads more with Bigger Bumblebee
  local c = { 0, 0 }
  for _, f in ipairs(b.flowers) do if f.state == "glow" then c[f.sp] = c[f.sp] + 1 end end
  ck(c[1] >= 2 and c[2] >= 2, "two glowing flowers of each colour")
  ck(b.crossLeft == 2 and b.cap == 3, "2 crosses, 3 loads")
  local bb = GV.NewBed({ bed = GV.BEDS[1], seed = 3, species = { "peacebloom", "silverleaf", "earthroot" }, up = { bigger = 3, meadow = 2 } })
  ck(bb.cap == 6 and bb.crossLeft == 4 and bb.triple and #bb.flowers == 8, "6 loads, 4 crosses, triples, 8 flowers")
  -- actions: collect, pollinate, cross, fading, a wasp's sting, golden pollen
  b:Begin()
  local f1, f2, g1
  for _, f in ipairs(b.flowers) do
    if f.sp == 1 and f.state == "glow" then if not f1 then f1 = f elseif not f2 then f2 = f end end
    if f.sp == 2 and f.state == "glow" and not g1 then g1 = f end
  end
  ck(b:Action(f1) == "collect", "collect first")
  local fi1, fi2, gi1
  for i, f in ipairs(b.flowers) do if f == f1 then fi1 = i elseif f == f2 then fi2 = i elseif f == g1 then gi1 = i end end
  b.loads = {}
  b:Do(fi1, "collect")
  ck(#b.loads == 1 and f1.state == "rest", "a collected flower rests")
  ck(b:Action(f2) == "pol", "same colour: pollinate")
  ck(b:Action(g1) == "cross", "another colour: cross")
  b:Do(gi1, "cross")
  ck(b.stats.crossN == 1 and b.crossLeft == 1 and #b.crosses == 1, "a cross is counted")
  b.loads = { { sp = 1, age = 0, life = b.life } }
  for _ = 1, math.ceil(b.life * 30) + 2 do b:Step(1 / 30) end
  ck(b.stats.faded >= 1, "pollen fades")
  b.loads = { { sp = 1, age = 0, life = 99, golden = true }, { sp = 1, age = 0, life = 99 } }
  local w = b.wasps[1]
  w.x, w.y = b.bee.x, b.bee.y
  b.bee.inv = 0
  b:Step(1 / 30)
  ck(b.stats.lost == 1 and #b.loads == 1 and b.loads[1].golden, "a wasp knocks off the newest load")
  ck(b.bee.inv > 0, "a moment safe after a sting")
  ck(GV.Score({ par = 20 }, { pol = 20, helper = 0, crossN = 0, golden = 0, lost = 0 }) == 1, "score: pollinations over par")
  ck(GV.Score({ par = 20 }, { pol = 30, helper = 0, crossN = 4, golden = 2, lost = 0 }) == 1.2, "score capped at 1.2")
''', "bed")


def _rules(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  -- a cat without Herbalism: one free practice round, nothing paid
  setHerb(false)
  ck(not T:GroveOpen(), "closed without Herbalism")
  local res = FAKE({ pol = 40 })
  ck(res and res.free and res.nectar == 0 and (res.gold or 0) == 0, "the free round pays nothing")
  ck(T:GroveState().freeTry and T:GroveState().nectar == 0, "the free round is used")
  ck(not T:GroveNewRound(), "only one free round")
  ck(not T:GroveBuy("wings"), "buys nothing")
  -- Herbalism open: Fresh rounds pay seconds of the cat's own income, one EarnGold each
  setHerb(true); learn(1)
  T.GroveIncome = function() return 1000 end
  local calls = {}
  local realEarn = T.EarnGold
  T.EarnGold = function(self, n) calls[#calls + 1] = n; return realEarn(self, n) end
  local n, mx = T:PGCharges("grove")
  ck(n == 4 and mx == 4, "4 Fresh rounds")
  local st = T:GroveState()
  local craft = T:CraftProf()
  local rep0 = T:GuildRep(craft)
  local coins0 = T.db.coins
  res = FAKE({ pol = 30 })
  ck(res.fresh and res.grade.key == "S", "a Fresh S")
  ck(#calls == 1 and near(calls[1], 320 * 1000), "one EarnGold of 320 s of income: " .. tostring(calls[1]))
  ck(res.seeds == 3 and st.pouch == 3, "3 Blessed Seeds")
  ck(T:GroveSeedHold() == 3, "a 3-plot garden: the pouch holds 3")
  ck(T:GuildRep(craft) - rep0 == 20, "20 reputation with the cat's craft guild")
  ck(res.coins == 11 and T.db.coins - coins0 == 11, "1 TapCoin, 5 for the first S of the day, 5 for the account's first S ever: " .. (T.db.coins - coins0))
  local nectarS = res.nectar
  ck(nectarS == math.floor(30 * 2 * 2 + 0.5), "Nectar: 30 pollinations x2 (S) x2 (Fresh): " .. nectarS)
  ck(T.db.stats.grovePollinations == 30, "the quest counter")
  ck(#st.rates == 1 and near(st.rates[1], 60 / 45), "a full round sets the hand rate")
  ck(st.lastHand == _now and st.rounds == 1, "the round is counted")
  -- grades
  calls = {}
  ck(grade(22) == "A" and grade(16) == "B" and grade(5) == "C", "grades A, B and C")
  ck(near(calls[1], 220 * 1000) and near(calls[2], 120 * 1000) and near(calls[3], 60 * 1000), "220, 120 and 60 seconds")
  -- practice: Nectar, no gold, no coins, rolls from a daily pool
  st.useFresh = false
  calls = {}
  coins0 = T.db.coins
  local seeds0 = st.pouch
  res = FAKE({ pol = 30 })
  ck(not res.fresh and #calls == 0 and T.db.coins == coins0 and st.pouch == seeds0, "practice: no gold, coins or seeds")
  ck(res.nectar * 2 == nectarS, "practice: half the Nectar")
  ck(T:PGCharges("grove") == 0, "all 4 Fresh rounds used: " .. T:PGCharges("grove"))
  ck(T:PGUsed("grove", "practiceRolls", "day") == 3, "3 rolls from the practice pool")
  st.useFresh = true
  -- with no charge left the round is practice
  res = FAKE({ pol = 30 })
  ck(not res.fresh, "no charges: practice")
  -- the pouch never holds more seeds than the garden has plots
  ck(st.pouch == 3 and T:PGUsed("grove", "seeds", "day") == 3, "a 3-plot cat's pouch stops at 3: " .. st.pouch)
  T:GardenState().n = 12
  ck(T:GroveSeedHold() == 12, "12 plots: the pouch holds 12")
  -- the daily gold cap: 3,600 income seconds a day per cat
  T:PGAddCharges("grove", 20)
  calls = {}
  for _ = 1, 14 do FAKE({ pol = 30 }) end
  local secs = 0
  for _, c in ipairs(calls) do secs = secs + c / 1000 end
  ck(near(secs + 320 + 220 + 120 + 60, 3600, 1e-3), "3,600 seconds a day: " .. secs)
  ck(T.db.coins - coins0 <= 15, "TapCoins: 15 a day")
  ck(T:PGUsed("grove", "coins", "day", "account") == 15, "the account's coin cap is full")
  ck(T:PGUsed(nil, "rep", "day", "catshared") == 250 and T:PGRepLeft() == 0, "250 reputation a day (the mini-games' shared cap)")
  ck(T:PGRep(20) == 0, "no other mini-game can pay reputation past it today")
  ck(st.pouch == 12 and T:PGUsed("grove", "seeds", "day") == 12, "12 seeds a day, hold 12")
  -- another cat on the account: its own gold and seeds, the account's coins stay capped
  T:SetClass("PRIEST"); learn(1)
  T:GroveState().useFresh = true
  local c1 = T.db.coins
  calls = {}
  res = FAKE({ pol = 30 })
  ck(res.fresh and #calls == 1 and T.db.coins == c1, "a second cat: gold, but no more coins today")
  -- a new day: caps start over; a broken round never pays twice
  _now = _now + 86400
  T:SetClass("MAGE")
  T:PGAddCharges("grove", 1)
  local r2 = T:GroveNewRound({ seed = 1 })
  T:GroveBegin(r2); r2.bedObj.stats.pol = 30; r2.bedObj.t = GV.ROUND_SECS; r2.bedObj.over = true
  calls = {}
  local a = T:GroveFinish(r2)
  local b = T:GroveFinish(r2)
  ck(a == b and #calls == 1, "finishing twice pays once")
  -- an unfinished round (the window closed) counts as it stands, no rate
  local nRates = #T:GroveState().rates
  res = FAKE({ pol = 10, full = false })
  ck(#T:GroveState().rates == nRates, "a short round sets no rate")
  -- skill-up rolls on Fresh rounds, at the round's flowers' teach level
  local s = T:ProfState()
  s.skill.herbalism = 1
  T:PGAddCharges("grove", 5)
  for _ = 1, 5 do FAKE({ pol = 30 }) end
  ck(s.skill.herbalism > 1, "Herbalism skill from Fresh rounds " .. s.skill.herbalism)
  T.EarnGold = realEarn
  T.GroveIncome = nil
''', "rules")


def _finds(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  learn(300)
  local st = T:GroveState()
  local s = T:ProfState()
  T:PGAddCharges("grove", 60)
  -- the journal: a pairing found for the first time, on any round by hand
  st.useFresh = false
  local res = FAKE({ pol = 10, crosses = { { "peacebloom", "silverleaf" } } })
  ck(#res.found == 0 and T:GroveJournal() == 0, "a new cat's default pair (Peacebloom and Silverleaf) finds nothing")
  res = FAKE({ pol = 10, crosses = { { "mageroyal", "silverleaf" }, { "peacebloom", "briarthorn" } } })
  ck(st.journal.moonpetal and #res.found == 1, "Moonpetal Lily found by a practice round")
  ck(T:GroveJournal() == 1, "journal 1 of 12")
  res = FAKE({ pol = 10, crosses = { { "silverleaf", "mageroyal" } } })
  ck(#res.found == 0, "only once")
  st.useFresh = true
  -- Swiftthistle: every cross on a Fresh round, 5 a day
  local sw0 = s.mats.swiftthistle or 0
  for _ = 1, 4 do FAKE({ pol = 10, crosses = { { "mageroyal", "briarthorn" }, { "briarthorn", "mageroyal" } } }) end
  ck((s.mats.swiftthistle or 0) - sw0 == 5, "5 Swiftthistle a day: " .. ((s.mats.swiftthistle or 0) - sw0))
  -- Wildvine: 25% a Fresh round with the cross, 2 a day
  local v0 = s.mats.wildvine or 0
  for _ = 1, 40 do FAKE({ pol = 10, bed = 1, crosses = { { "firebloom", "purplelotus" } } }) end
  ck((s.mats.wildvine or 0) - v0 == 2, "2 Wildvine a day")
  -- Black Lotus: only an A or S, 4% a try, sure at 25, 1 a day per cat, 3 per account
  _now = _now + 86400
  T:PGAddCharges("grove", 60)
  local L0 = s.mats.lotus or 0
  st.pity = 0
  res = FAKE({ pol = 5, crosses = { { "sungrass", "dreamfoil" } } })
  ck(res.grade.key ~= "A" and res.grade.key ~= "S" and st.pity == 0, "no lotus try below A")
  -- a try below the sure one: a lotus (pity back to 0) or one more miss
  st.pity = 10
  res = FAKE({ pol = 30, crosses = { { "sungrass", "dreamfoil" } } })
  ck((res.lotus and st.pity == 0) or (not res.lotus and st.pity == 11), "an A or S tries: " .. st.pity)
  if res.lotus then _now = _now + 86400; T:PGAddCharges("grove", 30); L0 = s.mats.lotus end
  st.pity = 24
  res = FAKE({ pol = 30, crosses = { { "sungrass", "dreamfoil" } } })
  ck(res.lotus and (s.mats.lotus or 0) == L0 + 1 and st.pity == 0, "the 25th try is sure")
  st.pity = 24
  res = FAKE({ pol = 30, crosses = { { "sungrass", "dreamfoil" } } })
  ck(not res.lotus and st.pity == 24, "1 a day per cat (no try at all after it)")
  -- the account: 3 a day across cats
  for _, cl in ipairs({ "PRIEST", "WARLOCK", "DRUID" }) do
    T:SetClass(cl); learn(300)
    local cs = T:GroveState(); cs.pity = 24
    T:PGAddCharges("grove", 2)
    FAKE({ pol = 30, crosses = { { "sungrass", "dreamfoil" } } })
  end
  ck(T:PGUsed("grove", "lotus", "day", "account") == 3, "3 Black Lotus a day per account: " .. T:PGUsed("grove", "lotus", "day", "account"))
  -- Hybrid Lore: one flower of a secret pairing, the lowest bed first, never lost to a Swarm
  T:SetClass("MAGE")
  st.nectar = 1e9
  local ok, h = T:GroveBuy("lore")
  ck(ok and h and not h.known and not st.journal[h.key] and st.lore[h.key] == h.herbs[1] and h.bed == 1 and not h.triple, "lore shows a flower " .. tostring(h and h.key))
  for _ = 1, 20 do T:GroveBuy("lore") end
  local n = 0
  for _ in pairs(st.lore) do n = n + 1 end
  ck(n + 1 == GV.SECRETS and not T:GroveBuy("lore"), "lore for every secret not found: " .. n)
''', "finds")


def _review(seed, load_addon):
    # review fixes: the account's first-S TapCoins wait for room under the day's cap; only a whole round
    # warms the hive; a Swarm that shortens the Fresh interval leaves the charge in progress as it was;
    # the chain shows only with Waggle Dance (the bed's result says so)
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  setHerb(true); learn(1)
  T.GroveIncome = function() return 1000 end
  local st = T:GroveState()
  -- the day's 15 TapCoins are all used: the first S pays nothing now, and the 5 wait
  T:PGTake("grove", "coins", 15, 15, "day", "account")
  local c0 = T.db.coins
  local res = FAKE({ pol = 30 })
  ck(res.fresh and res.grade.key == "S" and T.db.coins == c0 and (res.coins or 0) == 0, "a full cap: no TapCoins now")
  ck(not T:PGHasOnce("grove", "firstS", "account"), "the account's first-S bonus is still owed")
  -- a round that day still finds no room
  FAKE({ pol = 30 })
  ck(T.db.coins == c0 and not T:PGHasOnce("grove", "firstS", "account"), "still owed while the cap is full")
  -- the next day: 1 + 5 for the day's first S, and the 5 owed
  _now = _now + 86400
  c0 = T.db.coins
  res = FAKE({ pol = 30 })
  ck(res.coins == 11 and T.db.coins - c0 == 11, "the next day pays the owed 5 too: " .. tostring(res.coins))
  ck(T:PGHasOnce("grove", "firstS", "account"), "paid once")
  c0 = T.db.coins
  res = FAKE({ pol = 30 })
  ck(res.coins == 1 and T.db.coins - c0 == 1, "never twice: " .. tostring(res.coins))
  -- the hive warms only for a whole round by hand
  st.lastHand = nil
  st.useFresh = false
  FAKE({ pol = 3, full = false })
  ck(st.lastHand == nil, "a round closed early does not warm the hive")
  FAKE({ pol = 30 })
  ck(st.lastHand == _now, "a whole round does")
  st.useFresh = true
  -- a Swarm to Grove Mastery 10: the charge in progress keeps the old 3 hours
  local ch = st.pg.ch
  T:PGCharges("grove")
  ch.n, ch.over, ch.t = 0, nil, _now - 3600
  st.ever, st.run = 4e6, 4e6
  GV.ApplySwarm(T, st, 1000)
  ck(T:GroveMastery() == 10 and PG.ChargeEvery(T, "grove") == 9900, "rank 10: 2 h 45 min")
  local n, _, nextIn = T:PGCharges("grove")
  ck(n == 0 and near(nextIn, GV.FRESH_EVERY - 3600), "the charge in progress is due as before: " .. tostring(nextIn))
  _now = _now + (GV.FRESH_EVERY - 3600)
  n, _, nextIn = T:PGCharges("grove")
  ck(n == 1 and near(nextIn, 9900), "then one every 2 h 45 min: " .. tostring(n) .. " " .. tostring(nextIn))
  -- the chain counts only with Waggle Dance
  local r0 = T:GroveNewRound({ seed = 3 })
  ck(r0 and r0.bedObj:Result().comboCap == 0, "no Waggle Dance: no combo")
  st.up.waggle = 1
  local r1 = T:GroveNewRound({ seed = 3 })
  ck(r1 and r1.bedObj:Result().comboCap > 0, "Waggle Dance: a combo")
''', "review fixes")


def _grove(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  learn(300)
  T.GroveIncome = function() return 1000 end
  local st = T:GroveState()
  -- upgrades
  ck(not T:GroveBuy("wings"), "no Nectar, no buy")
  st.nectar = 1000
  ck(T:GroveBuy("wings") and st.nectar == 985 and st.up.wings == 1, "buy Busy Wings")
  ck(not T:GroveBuy("hive"), "the Bee Hive needs the blueprint")
  ck(not T:GroveBuy("workers"), "workers need the hive")
  -- the hive blueprint at 100 Nectar ever
  st.ever = 100
  T:PGCheckMilestones("grove")
  ck(st.hiveSeen and T:GroveBuy("hive"), "the blueprint, then the hive")
  ck(T:GroveBuy("workers") and st.up.workers == 1, "workers")
  -- beds open with Nectar this run and skill
  ck(T:GroveBedOpen(1) and not T:GroveBedOpen(2), "Stranglethorn needs Nectar")
  st.run = 2500
  learn(100)
  ck(not T:GroveBedOpen(2), "and Herbalism 125")
  learn(300)
  ck(T:GroveBedOpen(2), "Stranglethorn")
  st.run = 1e9
  ck(T:GroveBedOpen(4) and not T:GroveBedOpen(5), "Moonglade needs Grove Mastery 3")
  -- the hive: no rate before a full round by hand; warm for 6 h, then 15%, stops after the Cellar
  ck(T:GroveHiveRate() == 0, "no rate before a round")
  st.rates = { 10 }
  st.lastHand = _now
  local rate = T:GroveHiveRate()
  ck(rate > 0 and rate <= 10 * 0.025, "a share of the hand rate, capped: " .. rate)
  st.honey, st.idleT = 0, 0
  _now = _now + 3600
  GV.HiveAdvance(T, st, 3600)
  ck(near(st.honey, rate * 3600), "warm: full rate")
  _now = _now + 6 * 3600
  st.honey = 0
  GV.HiveAdvance(T, st, 6 * 3600)
  -- 5 h of it within 6 h of the last round, then 1 h cold
  ck(near(st.honey, rate * (5 * 3600 + 0.15 * 3600)), "cold after 6 h: " .. st.honey / rate)
  st.honey = 0
  GV.HiveAdvance(T, st, 8 * 3600)
  ck(near(st.idleT, 8 * 3600) and st.honey > 0 and st.honey < rate * 8 * 3600 * 0.15 + 1, "the Cellar holds 8 h")
  local h0 = st.honey
  GV.HiveAdvance(T, st, 3600)
  ck(st.honey == h0, "nothing after the Cellar")
  T:GroveTouch()
  ck(st.idleT == 0, "a visit opens the Cellar again")
  local nect = st.nectar
  local got = T:GroveCollect()
  ck(got == math.floor(h0) and st.nectar == nect + got, "collect")
  -- auto rounds: only charges past the most, 60 income seconds each, through the daily cap
  local n, mx = T:PGCharges("grove")
  ck(n == mx, "full")
  st.pg.ch.over = nil   -- (the hours above went by without the module's tick)
  local calls = {}
  local realEarn = T.EarnGold
  T.EarnGold = function(self, x) calls[#calls + 1] = x; return realEarn(self, x) end
  _now = _now + 3 * 3 * 3600 + 10
  T:PGCharges("grove")
  ck(st.pg.ch.over == 3, "3 charges past the most: " .. tostring(st.pg.ch.over))
  local done = GV.AutoRounds(T, st)
  ck(done == 3 and #calls == 3 and near(calls[1], 60 * 1000), "3 auto rounds of 60 s")
  ck(st.pg.ch.over == nil and st.autoRounds == 3, "counted")
  ck(T:PGCharges("grove") == mx, "the stored charges stay")
  -- a week away counts at most a day of them (8 at one every 3 hours), never 56
  _now = _now + 7 * 86400
  T:PGCharges("grove")
  ck(st.pg.ch.over == 8, "a week away: 8 auto rounds, not 56: " .. tostring(st.pg.ch.over))
  calls = {}
  ck(GV.AutoRounds(T, st) == 8 and #calls == 8, "8 auto rounds paid")
  ck(T:PGPayLeft("grove") > 0, "the day's gold cap is not eaten by the time away")
  _now = _now + 86400
  -- no hive: an overflow is simply lost
  st.up.hive = nil
  _now = _now + 3 * 3600 + 5
  T:PGCharges("grove")
  ck(GV.AutoRounds(T, st) == 0 and st.pg.ch.over == nil, "no hive, no auto rounds")
  st.up.hive = 1
  -- the module runs both for an open cat (and never makes a table for a cat that never played)
  T:SetClass("PALADIN")
  local ps = T:ProfState()
  GV.MODULE.advance(T, 60, true)
  ck(ps.grove == nil, "no table for a cat that never played")
  T:SetClass("MAGE")
  T.EarnGold = realEarn
  -- Swarm: needs 1M Nectar this run and 10 Royal Jelly
  st.run, st.ever = 5e5, 5e5
  ck(not T:GroveSwarm(), "a Swarm needs 1M this run")
  st.run, st.ever = 1e6, 1e6
  ck(T:GroveSwarmGain() == 10, "1M ever: 10 Royal Jelly")
  -- a Swarm opens with Felwood: 1M Nectar made in Un'Goro below Herbalism 250 is not enough
  learn(249)
  local okF, whyF = T:GroveSwarm()
  ck(not okF and tostring(whyF):find("Felwood, at Herbalism 250", 1, true) and st.rj == 0, "a Swarm needs Felwood's Herbalism: " .. tostring(whyF))
  learn(300)
  st.up.lore, st.up.cellar, st.up.meadow = 2, 3, 2
  st.lore.gravemoss = "silverleaf"
  st.journal.moonpetal = true
  st.pouch = 4
  st.bed = 4   -- Felwood, open with 1M this run
  ck(T:GroveBedOpen(4), "Felwood is open before the Swarm")
  local gain = T:GroveSwarm()
  ck(gain == 10 and st.rj == 10 and st.swarms == 1, "a Swarm: +10")
  ck(st.bed == T:GroveBestBed() and T:GroveBedOpen(st.bed), "after a Swarm the picked bed is an open one: " .. st.bed)
  ck(st.nectar == 0 and st.run == 0 and st.ever == 1e6 and st.honey == 0 and #st.rates == 0, "the run starts over")
  ck(st.up.lore == 2 and st.up.hive == 1 and st.up.meadow == nil and st.up.cellar == nil, "keeps lore, rank 1 gives the hive")
  ck(st.journal.moonpetal and st.lore.gravemoss and st.pouch == 4, "keeps the journal, lore and seeds")
  ck(T:GroveMastery() == 1 and T:PGAccount("grove").rankPaid == 1, "Grove Mastery 1, paid")
  ck(near(GV.NectarOf(T, st, GV.BEDS[1], { polVal = 10, crosses = {} }, GV.GRADES[4]), 10 * 1.2), "+2% Nectar a Royal Jelly")
  st.run = 1e6
  local okS, whyS = T:GroveSwarm()
  ck(not okS and whyS:find("at least 10 Royal Jelly") and not whyS:find("^gain$"), "a Swarm needs 10 more Royal Jelly than you hold, said in words: " .. tostring(whyS))
  -- the second run: 7 Royal Jelly would be due, but a Swarm gives 10 or more
  st.run, st.ever = 1.2e6, 3e6
  ck(T:GroveSwarmGain() == 7, "3M ever with 10 held: 7 due")
  okS, whyS = T:GroveSwarm()
  ck(not okS and whyS:find("4.00M", 1, true) and st.rj == 10, "under 10: no Swarm, and when the next 10 come: " .. tostring(whyS))
  st.run, st.ever = 1e6, 1e6
  ck(T:GroveSwarmNext() == 4e6, "the next 10 at 4M ever")
  -- Grove Mastery: titles, items, a shorter Fresh clock, one more charge, TapCoins once per account
  local coins = T.db.coins
  local chat0 = #_chat
  st.rj = 1000; GV.MasteryRewards(T, st)
  local said = false
  for i = chat0 + 1, #_chat do if tostring(_chat[i]):find("beehive") then said = true end end
  ck(said, "rank 10 says the beehive is on the Monument")
  ck(T:GroveMastery() == 10 and T:Owned()["fx_grove_swarm"] == nil, "rank 10")
  ck(T.db.coins - coins == 10 * (2 + 3 + 4 + 5 + 6 + 7 + 8 + 9 + 10), "TapCoins for ranks 2 to 10: " .. (T.db.coins - coins))
  ck(PG.ChargeEvery(T, "grove") == 9900, "2 h 45 min at rank 10")
  st.rj = 4000; GV.MasteryRewards(T, st)
  ck(T:Owned()["fx_grove_swarm"] and T:Owned()["fx_grove_gold"] and select(2, T:PGCharges("grove")) == 5, "rank 20: effects and a 5th charge")
  -- the Tycoon's Monument: a beehive at the account's Grove Mastery 10, a flower wreath at 20
  ck(#GV.MONUMENT_DECOR == 2 and #T.MONUMENT_DECOR >= 2, "two Monument decorations")
  ck(T:MonumentDecorOn(GV.MONUMENT_DECOR[1]) and T:MonumentDecorOn(GV.MONUMENT_DECOR[2]), "rank 20: the beehive and the wreath")
  local acctR = T:PGAccount("grove").rankPaid
  T:PGAccount("grove").rankPaid = 12
  ck(T:MonumentDecorOn(GV.MONUMENT_DECOR[1]) and not T:MonumentDecorOn(GV.MONUMENT_DECOR[2]), "rank 12: only the beehive")
  T:PGAccount("grove").rankPaid = acctR
  ck(GV.MONUMENT_DECOR[1].art:find("mon_hive$") and GV.MONUMENT_DECOR[2].art:find("mon_wreath$"), "the Monument art")
  ck(PG.ChargeEvery(T, "grove") == 9000, "2 h 30 min at rank 18")
  T:SetClass("PRIEST"); learn(300)
  local c2 = T.db.coins
  local pst = T:GroveState(); pst.rj = 4000; GV.MasteryRewards(T, pst)
  ck(T.db.coins == c2, "rank coins once per account")
  T:SetClass("MAGE")
  -- milestones: journal items and the title, 10,000 pollinations
  for i, h in ipairs(GV.HYBRIDS) do if i <= 12 then st.journal[h.key] = true end end
  T:PGCheckMilestones("grove")
  ck(T:Owned()["head_grove_crown"] and T:Owned()["head_grove_moon"] and T:Owned()["fx_grove_pollen"], "journal cosmetics")
  st.pols = 10000; T:PGCheckMilestones("grove")
  ck(T:Owned()["acc_grove_bee"], "the tiny bumblebee")
  -- repair: broken values
  local ps2 = T:ProfState()
  ps2.grove = { nectar = "x", rj = -3, up = { wings = "7", bogus = 3, sweet = 99 }, rates = { 1, "a", -2 }, journal = { moonpetal = 1, nope = true },
    lore = { swift = "mageroyal", gravemoss = "nope" }, blessed = { [1] = true, [99] = true, x = true }, pick = { elwynn = { "peacebloom", "linen" }, nope = {} },
    bed = 99, pouch = 400, lastHand = "soon", pg = "junk" }
  local rs = T:GroveState()
  ck(rs.nectar == 0 and rs.rj == 0 and rs.up.wings == 7 and rs.up.bogus == nil and rs.up.sweet == 5, "repaired numbers and upgrades")
  ck(#rs.rates == 1 and rs.journal.moonpetal == true and rs.journal.nope == nil, "rates and journal")
  ck(rs.lore.swift == nil and rs.lore.gravemoss == nil, "lore: no known or bad entries")
  ck(rs.blessed[1] and not rs.blessed[99] and not rs.blessed.x, "blessings")
  ck(#rs.pick.elwynn == 1 and rs.pick.nope == nil and rs.bed == #GV.BEDS and rs.pouch == 12 and rs.lastHand == nil, "picks, bed, pouch, clock")
  ck(T:GroveNewRound(), "plays after a repair")
  ps2.grove = nil
  ck(T:GroveState().nectar == 0, "a missing table is made")
  -- merge (two cats of one class in an old save)
  local a = GV.Defaults(); a.nectar, a.rj = 500, 20; a.journal.swift = true; a.up.wings = 4
  local b = GV.Defaults(); b.nectar = 100; b.journal.vine = true; b.up.wings = 2
  GV.def.merge(a, b)
  ck(b.nectar == 500 and b.rj == 20 and b.journal.swift and b.journal.vine and b.up.wings == 4, "merge keeps the best of both")
  -- the quest counter, the Apiarist perk, the boosts
  ck(T.QUEST_COUNTERS.grovePollinations(T.db) == (T.db.stats.grovePollinations or 0), "counter")
  local found = false
  for _, t in ipairs(T.QUEST_TEMPLATES.daily) do if t[3] == "grovePollinations" then found = true end end
  ck(found, "Busy Bee")
  ck(T.RENOWN_PERK_BY_KEY.apiarist and T.RENOWN_PERK_BY_KEY.apiarist.side, "the Apiarist perk")
  T:RenownPerk("apiarist")
  local d = T:ProfState().depth; d.perks.apiarist = 2
  ck(select(2, T:PGCharges("grove")) == 6, "Apiarist 2: two more charges " .. select(2, T:PGCharges("grove")))
  d.perks.apiarist = nil
  local keys = {}
  for _, bst in ipairs(T.TEST_BOOSTS or {}) do if bst.key:sub(1, 6) == "grove_" then keys[bst.key] = bst end end
  for _, k in ipairs({ "grove_nectar", "grove_unlock", "grove_maxup", "grove_journal", "grove_seeds", "grove_rj", "grove_honey",
                       "grove_pity", "grove_free", "grove_swarm", "grove_charges", "grove_daily", "grove_open" }) do
    ck(keys[k], "boost " .. k)
    if keys[k] and k ~= "grove_open" then local ok, err = pcall(keys[k].fn, T); ck(ok, "boost runs " .. k .. " " .. tostring(err)) end
  end
  ck(T.TEST_DAY_RESETS and T.TEST_DAY_RESETS.grove, "New day")
  T.GroveIncome = nil
''', "grove")


def _garden(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  learn(300)
  local g = T:GardenState()
  local s = T:ProfState()
  -- journal growth: +2.5% for every 3 entries, into the garden's speed
  local sp0 = T:GardenSpeed()
  local st = T:GroveState()
  for i = 1, 6 do st.journal[GV.HYBRIDS[i].key] = true end
  ck(near(T:GardenSpeed(), sp0 * 1.05), "6 entries: +5% growth " .. T:GardenSpeed() / sp0)
  for _, h in ipairs(GV.HYBRIDS) do st.journal[h.key] = true end
  ck(near(T:GardenSpeed(), sp0 * 1.10), "12 entries: +10%")
  -- a Blessed Seed: +1 herb at the next harvest, once
  st.pouch = 2
  ck(not T:GroveBless(0) and not T:GroveBless(99), "only a plot you own")
  ck(T:GroveBless(1) and st.pouch == 1 and T:GroveBlessed(1), "bless plot 1")
  ck(not T:GroveBless(1), "once a plot")
  s.gold = 1e12
  T:PlotClick(1, "peacebloom"); T:PlotClick(2, "peacebloom")
  local p1, p2 = g.plots[1], g.plots[2]
  p1.grown, p2.grown = 1e9, 1e9
  local m0 = s.mats.peacebloom or 0
  T:PlotClick(2)
  local plain = (s.mats.peacebloom or 0) - m0
  m0 = s.mats.peacebloom or 0
  T:PlotClick(1)
  local blessed = (s.mats.peacebloom or 0) - m0
  ck(plain >= 1 and blessed == plain + 1, "a blessed harvest: one more herb " .. plain .. " " .. blessed)
  ck(not T:GroveBlessed(1) and st.blessUsed == 1, "the blessing is used up")
  -- the rare chance: +5 points, at most 30%, never for Black Lotus
  local extra, add, cap = GV.HarvestHook(T, 3, T.SEED_BY_KEY.peacebloom)
  ck(extra == 0 and add == 0, "an unblessed plot: nothing")
  st.blessed[3] = true
  extra, add, cap = GV.HarvestHook(T, 3, T.SEED_BY_KEY.mageroyal)
  ck(extra == 1 and add == 0.05 and cap == 0.30, "a rare herb: +5 points, at most 30%")
  st.blessed[3] = true
  extra, add = GV.HarvestHook(T, 3, T.SEED_BY_KEY.sungrass)
  ck(T.SEED_BY_KEY.sungrass.rare[1] == "lotus" and extra == 1 and add == 0, "no Black Lotus chance from a blessing")
  -- selling the business: blessings on plots that go away come back to the pouch
  st.blessed = { [1] = true, [9] = true }
  st.pouch = 0
  GV.MODULE.reset(T, { grove = st, garden = { n = 3 } })
  ck(st.blessed[1] and not st.blessed[9] and st.pouch == 1, "a sale gives back the lost plots' blessings")
''', "garden")


def _cats(seed, load_addon):
    # a round belongs to the cat it was made for: switching cats with the view open never lets one cat
    # play (or be paid for) another cat's round
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  learn(300)
  -- the logic: another cat's round is never begun, and a begun one is finished for its own cat
  local pr = T:GroveNewRound({ seed = 1 })
  ck(pr.cls == "MAGE", "a round knows its cat")
  T:SetClass("PRIEST"); learn(300)
  ck(T:GroveBegin(pr) == false and not pr.begun, "another cat's round is not begun")
  T:SetClass("MAGE")
  local UI = T.UI.GV
  T:CreateWindow()
  local win = T.window
  win:Show()
  win:SelectTab(win.TAB_PROFESSIONS)
  local mst = T:GroveState()
  mst.run, mst.bed, mst.up.wings = 1e5, 2, 3
  UI.Open("play")
  UI.view.help:Hide()
  local S = UI.S
  ck(S.round and S.round.bed.key == GV.BEDS[2].key and S.round.cls == "MAGE", "the Mage's round on its second bed")
  -- (a) the player picks the Priest and comes back: the Mage's waiting round is not the Priest's
  T:SetClass("PRIEST")
  local pst = T:GroveState()
  ck(pst ~= mst, "each cat has its own Grove")
  local pch = T:PGCharges("grove")
  UI.CursorOverride = function() return GV.START_X, GV.START_Y end
  for _ = 1, 90 do UI.Step(1 / 60) end
  UI.CursorOverride = nil
  local r = S.round
  ck(r.cls == "PRIEST" and r.bed.key == GV.BEDS[1].key and (r.bedObj.up.wings or 0) == 0,
    "the Priest plays its own bed with its own upgrades: " .. tostring(r.cls) .. " " .. tostring(r.bed.key))
  ck(r.begun and r.fresh and T:PGCharges("grove") == pch - 1, "with its own Fresh charge")
  -- the Priest's round is finished for the Priest when the player goes back to the Mage
  r.bedObj.stats.pol, r.bedObj.stats.polVal = 10, 10
  T:SetClass("MAGE")
  UI.Step(1 / 60)
  ck(r.done and r.res and r.res.nectar > 0 and pst.nectar == r.res.nectar and mst.nectar == 0, "the Priest's round paid the Priest")
  ck(S.round ~= r and S.round.cls == "MAGE" and not S.round.begun and not S.result:IsShown(), "the Mage gets its own round")
  -- (b) the Mage begins a Fresh round and the player switches to the Priest mid-round
  local mch = T:PGCharges("grove")
  UI.CursorOverride = function() return GV.START_X, GV.START_Y end
  for _ = 1, 90 do UI.Step(1 / 60) end
  UI.CursorOverride = nil
  local mr = S.round
  ck(mr.begun and mr.fresh and mr.cls == "MAGE" and T:PGCharges("grove") == mch - 1, "the Mage's Fresh round, its own charge")
  mr.bedObj.stats.pol, mr.bedObj.stats.polVal = 20, 20
  T:SetClass("PRIEST")
  local pN, pCh = pst.nectar, T:PGCharges("grove")
  local pGold = T:ProfState().gold
  local said
  local realPrint = T.Print
  T.Print = function(_, m) said = m end
  UI.Refresh()
  T.Print = realPrint
  ck(mr.done and mr.res and mr.res.fresh and mr.res.nectar > 0, "finished as it stood")
  ck(mst.nectar == mr.res.nectar and pst.nectar == pN, "the Mage's Nectar went to the Mage: " .. mst.nectar .. " " .. pst.nectar)
  ck(T:PGCharges("grove") == pCh and T:ProfState().gold == pGold, "the Priest gets nothing and keeps its charges")
  ck(said and said:find("Mage", 1, true) and not said:find("!", 1, true), "the player is told: " .. tostring(said))
  ck(S.round ~= mr and S.round.cls == "PRIEST" and not S.round.begun, "the Priest's own round waits")
  -- closing the view with another cat's begun round finishes it for that cat too
  UI.CursorOverride = function() return GV.START_X, GV.START_Y end
  for _ = 1, 90 do UI.Step(1 / 60) end
  UI.CursorOverride = nil
  local pr2 = S.round
  ck(pr2.begun and pr2.cls == "PRIEST", "the Priest begins")
  pr2.bedObj.stats.pol, pr2.bedObj.stats.polVal = 5, 5
  local mN, pN2 = mst.nectar, pst.nectar
  T.db.class = "MAGE"
  UI.view:Close()
  ck(pr2.done and mst.nectar == mN and pst.nectar > pN2, "closing pays the Priest, not the Mage")
''', "switching cats")


def _ui(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  learn(300)
  local UI = T.UI.GV
  T:CreateWindow()
  local win = T.window
  win:Show()
  win:SelectTab(win.TAB_PROFESSIONS)
  win:Refresh()
  local page = win.parts.pages[win.TAB_PROFESSIONS]
  ck(not page.groveBtn and not page.gamesBtn, "no header button")
  ck(page.headerRefresh, "the header refresh")
  -- the card under the garden
  win.profSel, win.profView = "herbalism", "main"
  win:Refresh()
  local card = page.gameCards and page.gameCards.grove
  ck(card and card:IsShown() and page.gameCard == card and card.mode == "play", "the card under the garden")
  ck(card and card.status:GetText():find("of 4 Fresh rounds ready", 1, true) and card.glow:IsShown(), "Fresh rounds ready, glowing: " .. tostring(card and card.status:GetText()))
  -- the Grove beside the Renown line: hidden until the cat has made Nectar
  ck(page.groveInfo and not page.groveInfo:IsShown(), "no Grove readout before any Nectar")
  ck(card.note:GetText() == "", "no Nectar on the card before any Nectar")
  local gst = T:GroveState()
  gst.nectar, gst.ever = 1234, 1234
  win:Refresh()
  local gtext = page.groveInfo.text:GetText() or ""
  ck(page.groveInfo:IsShown() and (gtext:find("1,234", 1, true) or gtext:find("1.23K", 1, true)),
    "the Grove readout beside Renown: " .. tostring(page.groveInfo.text:GetText()))
  gst.rj = 1000
  win:Refresh()
  ck(page.groveInfo.text:GetText():find("Mastery 10", 1, true), "and Grove Mastery")
  -- it shows only as much as fits between the skill bar and the Renown text (5 units a letter here)
  local renownW = 60
  page.renownText.GetStringWidth = function() return renownW end
  page.groveInfo.text.GetStringWidth = function(fs) return 5 * #((fs:GetText() or ""):gsub("|T.-|t", "xx")) end
  win:Refresh()
  gtext = page.groveInfo.text:GetText() or ""
  ck(page.groveInfo:IsShown() and (gtext:find("1,234", 1, true) or gtext:find("1.23K", 1, true)) and gtext:find("|t 10", 1, true) and not gtext:find("Mastery", 1, true), "a narrower gap: the short form: " .. gtext)
  renownW = 160
  win:Refresh()
  ck(not page.groveInfo:IsShown(), "no room beside a long Renown line: hidden")
  -- the card always has the short form: the Nectar and the Mastery
  ck(card.note:GetText() == "Nectar 1.2K, Grove Mastery 10", "Nectar and Mastery on the card: " .. tostring(card.note:GetText()))
  ck(UI.ShortCount(950) == "950" and UI.ShortCount(12345) == "12K" and UI.ShortCount(3.46e6) == "3.4M" and UI.ShortCount(1.25e9) == "1.2B", "short counts")
  -- the card's tooltip has both
  local tipped = false
  GameTooltip.AddLine = function(_, t) if tostring(t):find("Grove Mastery 10", 1, true) then tipped = true end end
  card.scripts.OnEnter(card)
  GameTooltip.AddLine = nil
  ck(tipped, "the card's tooltip has Nectar and Grove Mastery")
  -- the hive's Nectar waiting, and the Bless mode hint
  gst.up.hive, gst.honey = 1, 5000
  win:Refresh()
  ck(card.note:GetText() == "Hive: 5.0K Nectar waiting", "the hive on the card: " .. tostring(card.note:GetText()))
  gst.up.hive, gst.honey = 0, 0
  page.renownText.GetStringWidth = nil
  page.groveInfo.text.GetStringWidth = nil
  win:Refresh()
  ck(page.groveInfo:IsShown(), "unmeasured: shown")
  -- only on the Herbalism tab: the other professions' headers have no Grove readout
  win.profSel = "cooking"; win:Refresh()
  ck(not page.groveInfo:IsShown(), "no Grove readout on the Cooking tab")
  win.profSel = "herbalism"; win:Refresh()
  ck(page.groveInfo:IsShown(), "back on the Herbalism tab: shown")
  -- the Monument shows the beehive at the account's Grove Mastery 10
  T:PGAccount("grove").rankPaid = 10
  page.monumentBtn.scripts.OnClick(page.monumentBtn)
  local function decorShown(suffix)
    for _, f in ipairs(_frames) do
      if f.kind == "Texture" and type(f.tex) == "string" and f.tex:find(suffix .. "$") and f.shown then return true end
    end
    return false
  end
  ck(decorShown("mon_hive") and not decorShown("mon_wreath"), "the Monument's beehive at rank 10, no wreath yet")
  T:PGAccount("grove").rankPaid = 20
  win:Refresh()
  ck(decorShown("mon_wreath"), "the wreath at rank 20")
  page.monumentFrame:Hide()
  T:PGAccount("grove").rankPaid = 0
  gst.nectar, gst.ever, gst.rj = 0, 0, 0
  win:Refresh()
  card.play.scripts.OnClick(card.play)
  local S = UI.S
  ck(UI.view and UI.view:IsShown() and win:Takeover() == UI.view, "opens as a takeover")
  ck(UI.view.help:IsShown(), "the help card the first time")
  UI.view.help:Hide()
  ck(S and S.round and not S.round.begun, "a round is ready")
  local function flyUI(lazy)
    local bed = S.round.bedObj
    local n = 0
    while not S.round.done and n < 60 * 60 do
      n = n + 1
      local tx, ty = GV.START_X, GV.START_Y
      if S.round.begun and (lazy or true) then
        local best, bd
        for i, f in ipairs(bed.flowers) do
          local k = bed:Action(f)
          if k then
            local d = (bed.bee.x - f.x) ^ 2 + (bed.bee.y - f.y) ^ 2
            local pri = (k == "collect" or k == "collect_hybrid") and 1 or 0
            if not best or pri < best[2] or (pri == best[2] and d < bd) then best, bd = { i, pri }, d end
          end
        end
        if best then tx, ty = bed.flowers[best[1]].x, bed.flowers[best[1]].y end
        if lazy then tx, ty = 20, 380 end
      end
      UI.CursorOverride = function() return tx, ty end
      UI.Step(1 / 60); UI.Render(1 / 60)
    end
    UI.CursorOverride = nil
  end
  flyUI()
  ck(S.round.done and S.res and S.res.fresh and (S.res.grade.key == "S" or S.res.grade.key == "A"), "a Fresh round by the cursor: " .. tostring(S.res and S.res.grade.key))
  ck(S.result:IsShown() and S.result.lines[1]:GetText():find("Nectar"), "the result card")
  ck(#S.result.lines >= 10, "room for the reward lines")
  local many = { grade = S.res.grade, bed = S.res.bed, lines = {} }
  for i = 1, 16 do many.lines[i] = { text = "line " .. i } end
  UI.ShowResult(many)
  ck(S.result.lines[#S.result.lines]:GetText():find("more"), "more lines than slots: the last one says so")
  UI.ShowResult(S.res)
  -- the next round: no new textures once warm
  S.result.again.scripts.OnClick(S.result.again)
  local made = 0
  local function count(f)
    local real = f.CreateTexture
    f.CreateTexture = function(...) made = made + 1; return real(...) end
  end
  count(S.field); count(S.page)
  for _, f in ipairs(S.fl) do count(f.root) end
  flyUI()
  ck(S.round.done and made == 0 and S.parts.made <= S.parts.max, "no new textures on a second round: " .. made .. " " .. S.parts.made)
  S.result:Hide()
  -- the Waggle Dance meter over the bee: shown while a chain can still grow
  T:GroveState().up.waggle = 1
  UI.NewRound()
  local wb = S.round.bedObj
  ck(wb.comboCap > 0 and not S.combo.bg:IsShown(), "no chain meter before a chain")
  wb.started, wb.t = true, 5
  wb.stats.chain, wb.stats.lastPol = 3, 4.5
  UI.Render(0)
  ck(S.combo.bg:IsShown() and S.combo.fill:IsShown() and (S.combo.text:GetText() or ""):find("+10%", 1, true), "the chain meter: " .. tostring(S.combo.text:GetText()))
  wb.t = 6.2
  UI.Render(0)
  ck(not S.combo.bg:IsShown() and not S.combo.text:IsShown(), "the chain meter hides when the chain runs out")
  T:GroveState().up.waggle = nil
  UI.NewRound()
  -- a round half-flown is finished when the view closes
  UI.NewRound()
  local r = S.round
  UI.CursorOverride = function() return GV.START_X, GV.START_Y end
  for _ = 1, 60 do UI.Step(1 / 60) end
  UI.CursorOverride = nil
  ck(r.begun and not r.done, "begun")
  local said = {}
  local realPrint0 = T.Print
  T.Print = function(_, m) said[#said + 1] = m end
  UI.view:Close()
  T.Print = realPrint0
  ck(r.done and not UI.view:IsShown(), "closing finishes the round")
  ck(said[1] and said[1]:find("Grade", 1, true) and said[1]:find("Nectar", 1, true), "leaving with Back says what the round paid: " .. tostring(said[1]))
  -- its result card is still there when the view opens again (no new round over it)
  UI.Open("play")
  ck(S.round == r and S.res == r.res and S.result:IsShown(), "the card waits after Back")
  UI.Open("play")
  S.result.again.scripts.OnClick(S.result.again)
  ck(S.round ~= r and not S.round.done, "Play again makes a new round")
  UI.view:Close()
  -- the play page hides with a round in flight (another main-window tab, the window closed): the round is
  -- finished as it stands, paid, and said in chat; a hidden round is no visit to the hive
  UI.Open("play")
  UI.NewRound()
  r = S.round
  UI.CursorOverride = function() return GV.START_X, GV.START_Y end
  for _ = 1, 60 do UI.Step(1 / 60) end
  UI.CursorOverride = nil
  ck(r.begun and not r.done and GV.active == r and GV.Watching(), "begun again, and watched")
  local printed = {}
  local realPrint = T.Print
  T.Print = function(_, m) printed[#printed + 1] = m end
  local gst = T:GroveState()
  UI.view:Hide()
  ck(not GV.Watching(), "a hidden view is not watched")
  gst.idleT = 500
  GV.MODULE.advance(T, 1, false)
  ck(gst.idleT >= 500, "a round in a hidden window is no visit to the hive: " .. gst.idleT)
  S.page.scripts.OnHide(S.page)
  T.Print = realPrint
  ck(r.done and GV.active == nil and S.res and S.result:IsShown(), "hiding the play page finishes the round, its card waits")
  ck(printed[1] and printed[1]:find("finished as it stood", 1, true), "and says so: " .. tostring(printed[1]))
  ck(not UI.FinishHidden(), "nothing more to finish")
  UI.view:Show()
  UI.view:Close()
  -- the side panel: beds and flowers
  UI.Open("play")
  local st = T:GroveState()
  S.side.beds[2].scripts.OnClick(S.side.beds[2])
  ck(st.bed == 1, "a closed bed can't be picked")
  st.run = 1e5
  S.side.beds[2].scripts.OnClick(S.side.beds[2])
  ck(st.bed == 2 and S.round.bed.key == "stv", "Stranglethorn picked: a new round there")
  local before = S.round.species[1]
  S.side.sp[1].scripts.OnClick(S.side.sp[1], "LeftButton")
  ck(S.round.species[1] ~= before, "the next flower")
  ck(S.side.pairs:GetText() ~= "", "pairing hints")
  st.useFresh = true
  S.side.fresh.scripts.OnClick(S.side.fresh)
  ck(st.useFresh == false, "save Fresh rounds")
  S.side.fresh.scripts.OnClick(S.side.fresh)
  -- the tabs
  st.nectar = 1e6
  for _, tab in ipairs({ "grove", "journal", "swarm", "play" }) do
    local ok, err = pcall(UI.SelectTab, tab)
    ck(ok, "tab " .. tab .. " " .. tostring(err))
  end
  local P = UI.Hub.P
  UI.SelectTab("grove")
  local wings = P.grove.cards[1]
  ck(wings.u.key == "wings" and wings.buy:GetText() == "15", "Busy Wings for 15 Nectar: " .. tostring(wings.buy:GetText()))
  wings.buy.scripts.OnClick(wings.buy)
  ck(st.up.wings == 1, "bought from the Grove tab")
  -- an upgrade bought in the Grove tab reaches the round waiting on the Play tab
  local cap0 = S.round.bedObj.cap
  local bigger
  for _, c in ipairs(P.grove.cards) do if c.u.key == "bigger" then bigger = c end end
  bigger.buy.scripts.OnClick(bigger.buy)
  ck(st.up.bigger == 1, "Bigger Bumblebee bought")
  UI.SelectTab("play")
  ck(not S.round.begun and S.round.bedObj.cap == cap0 + 1, "the waiting round has the new upgrade: " .. S.round.bedObj.cap)
  local waiting = S.round
  UI.SelectTab("grove"); UI.SelectTab("play")
  ck(S.round == waiting, "nothing changed: the same round waits")
  -- the help card has this cat's own numbers
  UI.Help()
  ck(UI.view.help.text:GetText():find("carries 4 loads", 1, true), "the help card counts Bigger Bumblebee")
  UI.view.help:Hide()
  -- the HUD only sets its texts when they change
  local sets = 0
  local realSet = S.hud.right.SetText
  S.hud.right.SetText = function(...) sets = sets + 1; return realSet(...) end
  UI.RefreshHud(); UI.RefreshHud(); UI.RefreshHud()
  ck(sets <= 1, "the HUD text is set once while nothing changes: " .. sets)
  S.hud.right.SetText = realSet
  ck(S.hud.right:GetText():find("crosses left", 1, true), "crosses left: " .. tostring(S.hud.right:GetText()))
  -- the help card can't be opened over a round in flight
  local hr = S.round
  hr.begun = true
  local helpBtn
  for _, f in ipairs(_frames) do if f.kind == "Button" and f.GetText and f:GetText() == "How it works" then helpBtn = f end end
  if helpBtn then helpBtn.scripts.OnClick(helpBtn) end
  ck(helpBtn and not UI.view.help:IsShown(), "no help card mid-round")
  hr.begun = false
  UI.SelectTab("grove")
  UI.SelectTab("journal")
  ck(P.journal.title:GetText():find("of 12"), "the journal title")
  UI.SelectTab("swarm")
  -- a gain under 10 Royal Jelly: the button waits and says when the next 10 come
  st.rj, st.run, st.ever = 10, 1.2e6, 3e6
  local swarmOn
  P.swarm.btn.SetEnabled = function(_, v) swarmOn = v and true or false end
  UI.SelectTab("swarm")
  ck(swarmOn == false and P.swarm.gain:GetText():find("not yet") and not P.swarm.gain:GetText():find("+7", 1, true), "under 10: no Swarm offered: " .. tostring(P.swarm.gain:GetText()))
  ck(P.swarm.why:GetText():find("at least 10"), "says why: " .. tostring(P.swarm.why:GetText()))
  st.rj = 0
  -- 17 waiting but too little Nectar this run: it says how many wait, not the next threshold
  st.run, st.ever = 5e5, 3e6
  UI.SelectTab("swarm")
  ck(swarmOn == false and P.swarm.gain:GetText():find("+17 Royal Jelly waiting", 1, true), "waiting Royal Jelly: " .. tostring(P.swarm.gain:GetText()))
  st.run, st.ever = 2e6, 2e6
  -- the Play tab nudges toward the Swarm, and shows the run's Nectar
  UI.SelectTab("play")
  ck(S.side.info:GetText():find("Swarm now", 1, true), "the Play tab says a Swarm is ready: " .. tostring(S.side.info:GetText()))
  ck(S.side.run:GetText():find("this run", 1, true), "Nectar this run")
  UI.SelectTab("swarm")
  ck(swarmOn == true, "14 due: the Swarm button is on")
  P.swarm.btn.scripts.OnClick(P.swarm.btn)
  ck(P.swarm.confirm:IsShown() and P.swarm.confirm.text:GetText():find("14 Royal Jelly"), "the confirm card: " .. tostring(P.swarm.confirm.text:GetText()))
  local yes = P.swarm.confirm.yes
  yes.scripts.OnClick(yes)
  ck(st.rj == 14 and st.swarms == 1, "swarmed from the card " .. st.rj)
  ck(st.bed == T:GroveBestBed() and S.round.bedIdx == st.bed, "after the Swarm the side panel's bed is the open one")
  UI.SelectTab("play")
  ck(S.side.bedName:GetText():find(GV.BEDS[st.bed].name, 1, true), "the side panel names the bed being played")
  UI.view:Close()
  -- the garden's Bless button
  win:SelectTab(win.TAB_PROFESSIONS)
  win.profSel, win.profView = "herbalism", "main"
  win:Refresh()
  local gd = UI.garden
  ck(gd and gd.btn, "the Bless button")
  if gd then
    st.pouch = 0
    win:Refresh()
    ck(not gd.btn:IsShown(), "hidden with no seeds")
    st.pouch = 2
    win:Refresh()
    ck(gd.btn:IsShown() and gd.btn:GetText():find("2"), "shown with seeds")
    gd.btn.scripts.OnClick(gd.btn)
    ck(gd.mode, "Bless mode")
    T:ProfState().gold = 1e12
    ck(T.UI.GroveBlessClick(1, "LeftButton") and T:GroveBlessed(1) and st.pouch == 1, "a click blesses the plot")
    win:Refresh()
    ck(gd.plots[1].groveMark:IsShown(), "the blessed mark")
    ck(T.UI.GroveBlessClick(2, "RightButton") and not gd.mode, "right-click leaves Bless mode")
    ck(not T.UI.GroveBlessClick(2, "LeftButton"), "a normal click again")
    -- the blessed plot's tooltip: a rare herb's chance, but never Black Lotus's
    local tipLines = {}
    local tt = { AddLine = function(_, t) tipLines[#tipLines + 1] = tostring(t) end }
    local g = T:GardenState()
    g.plots[1] = g.plots[1] or {}
    g.plots[1].seed = "purplelotus"
    T.UI.GrovePlotTip(tt, 1)
    ck(#tipLines == 1 and tipLines[1]:find("rare herb", 1, true), "a blessed plot's tip: " .. tostring(tipLines[1]))
    tipLines = {}
    g.plots[1].seed = "sungrass"
    T.UI.GrovePlotTip(tt, 1)
    ck(#tipLines == 1 and tipLines[1]:find("never changes the Black Lotus", 1, true), "a Lotus herb's blessed tip: " .. tostring(tipLines[1]))
  end
  -- a cat without Herbalism: the locked card and the free round
  setHerb(false)
  T:SetClass("WARRIOR")
  win:Refresh()
  win.profSel, win.profView = "herbalism", "main"
  win:Refresh()
  local pcard = page.gameCards.grove
  ck(pcard:IsShown() and pcard.mode == "practice" and pcard.desc:GetText() == "Cross-Pollination opens with Herbalism. Until then you can try one practice round.", "the free round on Herbalism's locked card")
  UI.Open("play")
  ck(S.locked:IsShown(), "the locked card")
  S.locked.try.scripts.OnClick(S.locked.try)
  ck(S.round and S.round.free, "the free round")
  flyUI()
  ck(S.round.done and S.res.nectar == 0 and S.res.free, "nothing paid")
  UI.view:Close()
  win:Refresh()
  ck(not pcard:IsShown() and not page.gameCard, "no offer once the free round is used")
  UI.Open("play")
  ck(S.locked:IsShown() and not S.locked.try:IsShown(), "the locked card, no free round")
  UI.view:Close()
''', "ui")


def _final(seed, load_addon):
    # final review: the Grove's Trade Gold ignores food and potion buffs; Waggle Dance only lifts the
    # pollination term of the expected rate; Hybrid Lore shows a flower not already shown; milestones
    # reach the result card; flowers keep clear of the start daisy; practice says it pays skill
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  setHerb(true); learn(300)
  local st = T:GroveState()
  -- a dish and a potion before a round don't raise its pay
  local realGather = T.GatherIncome
  local realFood = T.FoodBuff
  local buff = 1
  T.FoodBuff = function(self, kind, ...) if kind == "mining" then return buff end return realFood(self, kind, ...) end
  T.GatherIncome = function(self) return 100 * self:FoodBuff("mining") end
  local base = T:GroveIncome()
  buff = 1.5 * 1.15
  ck(near(T:GroveIncome(), base) and base >= 100, "food and potions don't lift the Grove's income: " .. T:GroveIncome() .. " vs " .. base)
  T.FoodBuff, T.GatherIncome = realFood, realGather
  -- Waggle Dance: only the pollination term grows
  st.up.waggle = nil
  local r0 = T:GroveCurrentRate(st)
  st.up.waggle = 3
  local r3 = T:GroveCurrentRate(st)
  ck(r3 > r0 and r3 < r0 * 1.5, "Waggle Dance lifts the pollinations only: " .. r0 .. " " .. r3)
  st.up.waggle = nil
  -- Hybrid Lore: two pairings with Silverleaf show two different flowers
  st.nectar = 1e9
  local _, h1 = T:GroveBuy("lore")
  local _, h2 = T:GroveBuy("lore")
  ck(h1 and h2 and st.lore[h1.key] ~= st.lore[h2.key], "lore never shows the same flower twice: " .. tostring(h1 and st.lore[h1.key]) .. " " .. tostring(h2 and st.lore[h2.key]))
  -- a milestone in a round shows on its card, right under the Nectar
  st.ever = 0
  local res = FAKE({ pol = 30 })
  local hive
  for i, l in ipairs(res.lines) do if l.text:find("Bee Hive blueprint", 1, true) then hive = i end end
  ck(hive == 2, "the hive blueprint on the card: " .. tostring(hive))
  -- a practice round says it pays a little skill
  st.useFresh = false
  res = FAKE({ pol = 30 })
  local prac
  for _, l in ipairs(res.lines) do if l.text:find("Practice round", 1, true) then prac = l.text end end
  ck(prac and prac:find("a little skill", 1, true) and not prac:find("Nectar only", 1, true), "practice: " .. tostring(prac))
  st.useFresh = true
  -- Felwood's milestone says the Swarm is ready
  local fel
  for _, m in ipairs(GV.def.milestones or {}) do if m.key == "bed4" then fel = m end end
  ck(fel and fel.card:find("Swarm", 1, true), "Felwood's card names the Swarm")
  -- flowers never sit on the start daisy
  local worst = 1e9
  for i = 1, 300 do
    for bi = 1, #GV.BEDS do
      local b = GV.NewBed({ bed = GV.BEDS[bi], seed = i * 7 + bi, species = { GV.BEDS[bi].herbs[1], GV.BEDS[bi].herbs[2], GV.BEDS[bi].herbs[3] } })
      for _, f in ipairs(b.flowers) do
        local d = math.sqrt((f.x - GV.START_X) ^ 2 + (f.y - GV.START_Y) ^ 2)
        if d < worst then worst = d end
      end
    end
  end
  ck(worst >= 50, "flowers keep clear of the start daisy: " .. worst)
''', "final")


def _board(seed, load_addon):
    lua = load_addon()
    _run(lua, r'''
  -- no Grove Mastery yet: the L2 is exactly as before
  local x = T:LeaderboardOwnExtra()
  ck(x.m == nil, "no mini-game numbers without a rank")
  local e = { n = "Ziggu-Forever", xts = 1800000000, x = x }
  local plain = T.LeaderboardExtraText(e)
  ck(plain and not plain:find(";m", 1, true), "an L2 without the field: " .. tostring(plain))
  -- the account's best Grove Mastery goes out as gm
  T:PGAccount("grove").rankPaid = 7
  x = T:LeaderboardOwnExtra()
  ck(x.m and x.m.gm == 7 and T.LeaderboardValidExtra(x), "own extra carries gm 7")
  e.x = x
  local text = T.LeaderboardExtraText(e)
  ck(text and text:find(";mgm=7$"), "the L2 ends with the mini-games' field: " .. tostring(text))
  local n, ts, px = T.LeaderboardParseExtra(text)
  ck(px and px.m and px.m.gm == 7 and T.LeaderboardValidExtra(px), "gm reads back")
  if x.y then ck(px and px.y and px.y[1] == x.y[1], "the Tycoon field still reads back") end
  -- without Tycoon numbers the sixth field is empty, and older readers skip both
  local noY = T.LeaderboardExtraText({ n = "Zed-Forever", xts = 1800000000, x = { lv = x.lv, g = 5, sk = x.sk, m = { gm = 3, dd = 12 } } })
  ck(noY and noY:find(";;mdd=12,gm=3$"), "an empty sixth field, keys sorted: " .. tostring(noY))
  local _, _, nx = T.LeaderboardParseExtra(noY or "")
  ck(nx and nx.y == nil and nx.m and nx.m.gm == 3 and nx.m.dd == 12, "both numbers read back, no Tycoon field")
  local old = "L2;Zed-Forever;1800000000;1.2.3.4.5.6.7.8.9;12345;1.2.3.4.5.6.7"
  local _, _, ox = T.LeaderboardParseExtra(old)
  ck(ox and ox.m == nil, "an older L2 has none")
  local _, _, jx = T.LeaderboardParseExtra(old .. ";;mGM=3")
  ck(jx and jx.m == nil, "junk in the field is skipped, the rest still counts")
  ck(not T.LeaderboardValidExtra({ lv = x.lv, sk = x.sk, g = 1, m = { gm = -1 } }), "a negative number is refused")
  ck(not T.LeaderboardValidExtra({ lv = x.lv, sk = x.sk, g = 1, m = { ["Bad Key"] = 1 } }), "a bad key is refused")
  ck(not T.LeaderboardValidExtra({ lv = x.lv, sk = x.sk, g = 1, m = 5 }), "a field that isn't a list is refused")
  local long = T.LeaderboardExtraText({ n = string.rep("A", 40) .. "-" .. string.rep("B", 39), xts = 99999999999,
    x = { lv = { 200, 200, 200, 200, 200, 200, 200, 200, 200 }, g = 9.9e99, sk = { 999, 999, 999, 999, 999, 999, 999 },
          y = { 999999999, 999999999, 999999999, 99, 999 }, m = { gm = 20 } } })
  ck(long and #long <= 250 and long:find("gm=20", 1, true), "the longest L2 still carries gm: " .. tostring(long and #long))
  -- the Grove Mastery board in the Professions section
  local gb = T.LB_GAME_BOARD and T.LB_GAME_BOARD.gm
  local found = false
  for _, pb in ipairs(T.LB_PROF_BOARDS) do if pb == gb then found = true end end
  ck(gb and found and gb.fmt(12) == "Rank 12" and gb[5] and gb.col, "a Grove Mastery board")
  ck(T.LeaderboardAddGameStat({ key = "gm", fn = function() return 1 end }) == nil, "a key is added once")
  T.db.ui = T.db.ui or {}
  T.db.ui.shareDev = true
  local list = T:LeaderboardSection("prof", "gm")
  ck(#list >= 1 and list[#list].self and list[#list].val == 7, "your own row on the Grove Mastery board")
''', "leaderboard")


def _text():
    bad = []
    for fn in ("GroveData.lua", "GroveBed.lua", "Grove.lua", "UI_Grove.lua", "UI_GroveHub.lua"):
        src = open(os.path.join(ROOT, fn), encoding="utf-8").read()
        for m in re.finditer(r'"((?:[^"\\]|\\.)*)"', src):
            s = m.group(1)
            if "—" in s or ("!" in s and " " in s and not s.startswith("^")):
                bad.append("%s: %s" % (fn, s))
        if "—" in src:
            bad.append(fn + ": an em dash")
    notes = open(os.path.join(ROOT, "notes", "1.7.17", "crosspollination.md"), encoding="utf-8").read()
    if "!" in notes or "—" in notes:
        bad.append("notes")
    lines = [l for l in notes.splitlines() if l.strip()]
    if not (lines[0].startswith("**") and 2 <= len(lines) - 1 <= 6 and all(l.startswith("- ") for l in lines[1:])):
        bad.append("notes: a bold heading and 2 to 6 bullets")
    if bad:
        raise AssertionError("cross-pollination text: " + "; ".join(bad))
