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
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")

PRELUDE = r'''
_now = 1900000000 - 1900000000 % 86400 + 3600 * 17
time = function() return _now end
GetServerTime = function() return _now end
local T = TapCatForever
T.Print = function() end
T.db.class = "HUNTER"; T.tradeClass = nil
'''


def _bot(lua):
    lua.execute(PRELUDE)
    lua.execute(open(os.path.join(ROOT, "tools", "deepdelve_bot.lua"), encoding="utf-8").read())


def check(seed, load_addon):
    _week(seed, load_addon)
    _chamber(seed, load_addon)
    print("deepdelve pacing section (the bot's day 1 reaches the Flooded Deadmines and pays about design 9's day, Uldaman "
          "waits for day 3, week 1 is in Uldaman or the Cauldron, "
          "the daily limits hold, the drills dig less than play, a careful cat gets through Ragnaros's chamber): all checks passed")


def _week(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _bot(lua)
    r = lua.execute(r'''
  local T = TapCatForever
  local DD, PG, N = T.DD, T.PG, T.DD.N
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local st = T:DeepdelveState()
  local base = %d
  for day = 1, 7 do
    local n = day == 1 and 12 or 8
    local g0, dr0, c0 = st.lifeGlim, st.stats.drill or 0, T.db.coins or 0
    local first = 0
    for i = 1, n do
      local res, rep = DDBot.Dive({ skill = 0.8, seed = PG.Hash(base, day, i) })
      ck(res and res.runSecs > 0, "a dive on day " .. day)
      first = first + (rep and rep.firstCoins or 0)
      _now = _now + math.floor(res.runSecs) + 25
      DDBot.Shop(); DDBot.Strata(3); DDBot.Shop()
    end
    -- the day's limits
    ck(T:PGUsed("dd", "ore", "day") <= N.ORE_DAY, "ore into the Bag on day " .. day .. ": " .. T:PGUsed("dd", "ore", "day"))
    ck(T:PGUsed("dd", "rare", "day") <= 2, "rare finds on day " .. day)
    ck((T.db.coins or 0) - c0 - first <= 40, "repeatable TapCoins on day " .. day .. ": " .. ((T.db.coins or 0) - c0 - first))
    local active = st.lifeGlim - g0 - ((st.stats.drill or 0) - dr0)
    if day == 1 then
      ck(st.rec >= DD.BIOMES[3].top, "day 1 reaches the Flooded Deadmines: " .. st.rec)
      ck(active < 4000, "day 1's Glimmer is about design 9's, not 7,500: " .. active)
      ck(first <= 150, "day 1's biome firsts stop at the Silver Stream Mine: " .. first)
    end
    if day <= 2 then ck(st.rec < DD.BIOMES[5].top, "Uldaman waits for day 3, day " .. day .. ": " .. st.rec) end
    if day == 7 then
      ck(st.rec >= DD.BIOMES[5].top and st.rec < DD.BIOMES[7].top, "week 1 is in Uldaman or the Cauldron: " .. st.rec)
    end
    -- away: the drills
    local away = 86400 - (_now %% 86400) + 3600 * 17
    PG.MODULE.advance(T, away, true)
    _now = _now + away
    local d1 = st.stats.drill or 0
    T:DeepdelveCollect()
    local drill = (st.stats.drill or 0) - d1
    ck(drill < active, "the drills dig less than the day's play on day " .. day .. ": " .. drill .. " / " .. active)
    DDBot.Shop()
  end
  ck(st.rec < DD.BIOMES[DD.MC].top, "a week stays above the Molten Core: " .. st.rec)
  return table.concat(fails, "; ")
''' % seed)
    if r:
        raise AssertionError("deepdelve pacing week: " + r)


def _chamber(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _bot(lua)
    r = lua.execute(r'''
  local T = TapCatForever
  local DD, PG = T.DD, T.PG
  local st = T:DeepdelveState()
  st.up.pick, st.up.paws, st.up.brawl, st.up.fur, st.up.oil = 20, 10, 3, 0, 15
  local wins, shards = 0, 0
  local real = T.DeepdelveStart
  for k = 1, 8 do
    T.DeepdelveStart = function(self, o)
      local d = real(self, o)
      for _ = 1, 30 do d:Step(0.05) end
      d.mobs = {}
      d:Teleport(394, 7)
      d:SetCell(395, 7, 0)
      return d
    end
    local res = DDBot.Dive({ skill = 0.8, seed = PG.Hash(%d, "rag", k) })
    T.DeepdelveStart = real
    if res.rag and res.rag.cleared then wins = wins + 1 end
    shards = shards + (res.rag and res.rag.shards or 0)
    st.heat, st.heatSet = 0, nil
  end
  if wins < 2 then return "a careful cat with 3 paws finishes the chamber now and then: " .. wins .. " of 8" end
  if shards < 4 then return "the bot digs shards: " .. shards end
  return ""
''' % seed)
    if r:
        raise AssertionError("deepdelve pacing chamber: " + r)
