# Deepdelve's pacing (1.8.0, design 8.4 and 9, milestone M8): the balance bot (tools/deepdelve_bot.lua, the
# one tools/deepdelve_sim.py runs) plays a new Hunter cat with skill 0.8 on the real rules, 12 dives on day 1
# and 8 a day after, buying upgrades and lift stops between dives, the drills digging while it is away.
# - design 8.4: day 1 reaches the Flooded Deadmines (row 50 or more), and Uldaman (row 145) waits for day 3;
#   day 1 pays about design 9's day (a few thousand Glimmer, not 7,500; biome firsts down to the Silver
#   Stream Mine at most)
# - week 1 (design 9: Uldaman, the first glimpses of the Cauldron) is past Uldaman's top and not yet in
#   Blackrock Depths; it does not reach the Molten Core (weeks away), nor Ragnaros's chamber
# - every day stays inside its limits: 600 ore blocks into the Bag a cat, 8,100 paid seconds of Trade Gold,
#   2 rare finds, 40 repeatable TapCoins an account, and the drills dig less than the day's play
# - the bot plays Ragnaros's chamber: with a deep-game kit (Brawler's Paws 3) and 3 paws it finishes some
#   finales out of a handful, so a careful player can get through at Heat 0
#
# The checks on chance are made on enough play to hold for a correct build (fix/flaky-180). "Uldaman waits
# for day 3" is about the steady player, not every mine: over 400 cats one in ten peeks into Uldaman's top
# rows at the end of day 2 (day 2's record: mean 134, sd 8.3, 145 to 166 for the 42 that got there; 343
# more reach it on day 3, the last 15 on day 4), so one cat's day 2 can't decide it. COHORT cats play days
# 1 to 3 instead: their mean day 2 record must be above Uldaman (sd of a mean of 10 cats about 2.7, so a
# correct build misses it fewer than once in 10,000; a balance that brings the mean cat there on day 2 fails)
# and their mean day 3 record in it (mean 156, sd 6.3 a cat).
# The chamber: the bot finished 71% of 9,600 chamber dives and dug 1.4 Sulfuron shards a dive. A harness
# seed's 8 dives (PG.Hash(seed, "rag", k)) were seeds 31 apart, and the Park-Miller RNG is linear: each
# draw of the bot's, the chamber's and the dive's RNG steps by a fixed amount from one dive to the next (the
# bot's first draw is 0.992 to 0.994 in all 8), so the 8 dives were not 8 chances (wins varied 1.5 times as
# much as independent dives would) and fell to 1 or 2 wins in 17 of 400 seeds.
# Now CHAMBER_DIVES dives on PG.Hash(k, "rag", CHAMBER_SEED) (the varying part first, so the seeds are far
# apart) must finish 4 and dig 6 shards (over 600 such runs of 16: 6 to 15 wins, 8 shards or more; a
# correct build misses either fewer than once in 10,000; a chamber that can't be finished, or digs no shards,
# fails). Day 1's Glimmer over 2,000 cats: mean 2,470, sd 410, 3,910 at the 99.9th percentile and 4,027 at
# most, so its bound is 5,000, halfway between design 9's day and the 7,500 the design's numbers paid (it was
# 4,000, which harness seed 418 went over by 27). The cohort and the chamber play fixed seeds, so they give
# the same result on every run; the week's cat still plays the harness seed's mines.
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")

COHORT, COHORT_SEED = 10, 1800001
CHAMBER_DIVES, CHAMBER_SEED = 16, 1800002

PRELUDE = r'''
_now = 1900000000 - 1900000000 % 86400 + 3600 * 17
time = function() return _now end
GetServerTime = function() return _now end
local T = TapCatForever
T.Print = function() end
T.db.class = "HUNTER"; T.tradeClass = nil
'''

# one day of the bot's play (12 dives on day 1, 8 after) and the night away after it, as the week and the
# cohort play it. PacingDay(base, day) -> the day's biome-first TapCoins and a list of the dives that failed;
# PacingNight() -> the Glimmer the drills dug while the cat was away
DAY = r'''
local T = TapCatForever
local PG = T.PG
function PacingDay(base, day)
  local first, bad = 0, {}
  for i = 1, day == 1 and 12 or 8 do
    local res, rep = DDBot.Dive({ skill = 0.8, seed = PG.Hash(base, day, i) })
    if not (res and res.runSecs > 0) then bad[#bad + 1] = i; res = { runSecs = 60 } end
    first = first + (rep and rep.firstCoins or 0)
    _now = _now + math.floor(res.runSecs) + 25
    DDBot.Shop(); DDBot.Strata(3); DDBot.Shop()
  end
  return first, bad
end
function PacingNight()
  local st = T:DeepdelveState()
  local away = 86400 - (_now % 86400) + 3600 * 17
  PG.MODULE.advance(T, away, true)
  _now = _now + away
  local d1 = st.stats.drill or 0
  T:DeepdelveCollect()
  local drill = (st.stats.drill or 0) - d1
  DDBot.Shop()
  return drill
end
'''


def _bot(lua, seed):
    lua.execute("math.randomseed(%d)" % (seed % 2147483647))
    lua.execute(PRELUDE)
    lua.execute(open(os.path.join(ROOT, "tools", "deepdelve_bot.lua"), encoding="utf-8").read())
    lua.execute(DAY)


def check(seed, load_addon):
    _week(seed, load_addon)
    _cohort(load_addon)
    _chamber(load_addon)
    print("deepdelve pacing section (the bot's day 1 reaches the Flooded Deadmines and pays about design 9's day, Uldaman "
          "waits for day 3, week 1 is in Uldaman or the Cauldron, "
          "the daily limits hold, the drills dig less than play, a careful cat gets through Ragnaros's chamber): all checks passed")


def _week(seed, load_addon):
    lua = load_addon()
    _bot(lua, seed)
    r = lua.execute(r'''
  local T = TapCatForever
  local DD, PG, N = T.DD, T.PG, T.DD.N
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local st = T:DeepdelveState()
  local base = %d
  for day = 1, 7 do
    local g0, dr0, c0 = st.lifeGlim, st.stats.drill or 0, T.db.coins or 0
    local first, bad = PacingDay(base, day)
    for _, i in ipairs(bad) do ck(false, "a dive on day " .. day .. ": " .. i) end
    -- the day's limits
    ck(T:PGUsed("dd", "ore", "day") <= N.ORE_DAY, "ore into the Bag on day " .. day .. ": " .. T:PGUsed("dd", "ore", "day"))
    ck(T:PGUsed("dd", "rare", "day") <= 2, "rare finds on day " .. day)
    ck((T.db.coins or 0) - c0 - first <= 40, "repeatable TapCoins on day " .. day .. ": " .. ((T.db.coins or 0) - c0 - first))
    local active = st.lifeGlim - g0 - ((st.stats.drill or 0) - dr0)
    if day == 1 then
      ck(st.rec >= DD.BIOMES[3].top, "day 1 reaches the Flooded Deadmines: " .. st.rec)
      ck(active < 5000, "day 1's Glimmer is about design 9's, not 7,500: " .. active)
      ck(first <= 150, "day 1's biome firsts stop at the Silver Stream Mine: " .. first)
      ck(st.rec < DD.BIOMES[5].top, "Uldaman waits for day 3, day 1: " .. st.rec)
    end
    if day == 7 then
      ck(st.rec >= DD.BIOMES[5].top and st.rec < DD.BIOMES[7].top, "week 1 is in Uldaman or the Cauldron: " .. st.rec)
    end
    -- away: the drills
    local drill = PacingNight()
    ck(drill < active, "the drills dig less than the day's play on day " .. day .. ": " .. drill .. " / " .. active)
  end
  ck(st.rec < DD.BIOMES[DD.MC].top, "a week stays above the Molten Core: " .. st.rec)
  return table.concat(fails, "; ")
''' % seed)
    if r:
        raise AssertionError("deepdelve pacing week: " + r)


# COHORT new cats, each on its own fixed mines, play days 1 to 3: Uldaman comes on day 3 for the steady player
def _cohort(load_addon):
    recs = []
    for c in range(1, COHORT + 1):
        lua = load_addon()
        base = (COHORT_SEED * 7919 + c * 104729) % 2147483647
        _bot(lua, base)
        r = lua.execute(r'''
  local T = TapCatForever
  local st = T:DeepdelveState()
  local out = {}
  for day = 1, 3 do
    local _, bad = PacingDay(%d, day)
    if #bad > 0 then return "a dive on day " .. day .. ": " .. bad[1] end
    out[day] = st.rec
    PacingNight()
  end
  return table.concat(out, ",")
''' % base)
        if "," not in r:
            raise AssertionError("deepdelve pacing cohort: cat %d: %s" % (c, r))
        recs.append([int(x) for x in r.split(",")])
    lua = load_addon()
    top = int(lua.execute("return TapCatForever.DD.BIOMES[5].top"))
    day2 = sum(x[1] for x in recs) / len(recs)
    day3 = sum(x[2] for x in recs) / len(recs)
    fails = []
    # fixed seeds, so this is the same every run: the real build has 1 of 10 cats in Uldaman on day 2 and a
    # mean of 134.5; a Pickaxe only a little too cheap (37 x 1.44^L) puts 5 of 10 there, a mean of 142.6
    early = sum(1 for x in recs if x[1] >= top)
    if day2 >= top - 5 or early > 3:
        fails.append("Uldaman waits for day 3, the mean day 2 record of %d cats: %.1f, %d of them in Uldaman (%s)"
                     % (COHORT, day2, early, "/".join(str(x[1]) for x in recs)))
    if day3 < top:
        fails.append("Uldaman comes on day 3, the mean day 3 record of %d cats: %.1f (%s)"
                     % (COHORT, day3, "/".join(str(x[2]) for x in recs)))
    if fails:
        raise AssertionError("deepdelve pacing cohort: " + "; ".join(fails))


def _chamber(load_addon):
    lua = load_addon()
    _bot(lua, CHAMBER_SEED)
    r = lua.execute(r'''
  local T = TapCatForever
  local DD, PG = T.DD, T.PG
  local st = T:DeepdelveState()
  st.up.pick, st.up.paws, st.up.brawl, st.up.fur, st.up.oil = 20, 10, 3, 0, 15
  local wins, shards = 0, 0
  local real = T.DeepdelveStart
  -- the dive's number first: PG.Hash(seed, "rag", k) gives seeds 31 apart, whose RNGs draw in lockstep
  for k = 1, %d do
    T.DeepdelveStart = function(self, o)
      local d = real(self, o)
      for _ = 1, 30 do d:Step(0.05) end
      d.mobs = {}
      d:Teleport(394, 7)
      d:SetCell(395, 7, 0)
      return d
    end
    local res = DDBot.Dive({ skill = 0.8, seed = PG.Hash(k, "rag", %d) })
    T.DeepdelveStart = real
    if res.rag and res.rag.cleared then wins = wins + 1 end
    shards = shards + (res.rag and res.rag.shards or 0)
    st.heat, st.heatSet = 0, nil
  end
  local fails = {}
  if wins < 4 then fails[#fails + 1] = "a careful cat with 3 paws finishes the chamber now and then: " .. wins .. " of %d" end
  if shards < 6 then fails[#fails + 1] = "the bot digs shards: " .. shards .. " in %d dives" end
  return table.concat(fails, "; ")
''' % (CHAMBER_DIVES, CHAMBER_SEED, CHAMBER_DIVES, CHAMBER_DIVES))
    if r:
        raise AssertionError("deepdelve pacing chamber: " + r)
