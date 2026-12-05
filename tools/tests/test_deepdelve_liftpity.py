# Deepdelve review fixes (1.8.0):
# - rare-find pity needs a real dive: a dive started at a Mine Lift stop and ended at once with Head Up
#   (nothing dug, 0 s) adds no pity, nor does one shorter than the Trade Gold minimum (N.GOLD_MIN_SECS) or
#   one that never digs below its lift stop; a dive that digs down from the stop for long enough still does,
#   and so does a long dive from the surface
# - the Records tab's first-reach date is the realm (UTC) day itself: a player west of UTC (TZ set to
#   America/New_York here) sees the day the cat got there, not the day before
import os, time

TZ_WEST = "America/New_York"


def check(seed, load_addon):
    _pity(seed, load_addon)
    _date(seed, load_addon)
    print("deepdelve lift pity and first-reach date section (no pity for a 0 s lift dive, a short dive or no row "
          "dug below the stop, pity for a real dive; the first-reach date in UTC west of UTC): all checks passed")


PRELUDE = r'''
  local T = TapCatForever
  local DD, PG, N = T.DD, T.PG, T.DD.N
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  _now = 1900000000 - 1900000000 % 86400 + 3600
  time = function() return _now end
  GetServerTime = function() return _now end
  T.Print = function() end
  T.db.ui = T.db.ui or {}; T.db.ui.testMode = true
  T.db.class = "WARRIOR"; T.tradeClass = nil
'''


def _run(lua, body, what):
    r = lua.execute(PRELUDE + body + "\n  return table.concat(fails, '; ')")
    if r:
        raise AssertionError("deepdelve lift pity %s: %s" % (what, r))


def _pity(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  table.insert(DD.INIT_HOOKS, function(d) d.SpawnMob = function() end; d.MobsTick = function() end end)
  local st = T:DeepdelveState()
  -- the Flooded Deadmines stop, the first that holds rare nodes: bought and reached
  local stop = N.RARE_BIOME
  ck(stop >= DD.LIFT_FIRST and stop <= DD.LIFT_OPEN, "the Flooded Deadmines has a lift stop")
  st.rec, st.runRec = DD.BIOMES[stop].top + 50, DD.BIOMES[stop].top + 50
  st.lifts[stop] = true
  ck(T:DeepdelveCanStartAt(stop), "a dive can start at the stop")
  st.pg.pity = 0
  -- start at the stop, Head Up at once: nothing dug, 0 s
  local lo = T:DeepdelveLoadout(stop)
  ck(lo and lo.start == stop, "the dive starts at the lift stop: " .. tostring(lo and lo.start))
  local d = DD.NewDive(12345, lo)
  local res = d:HeadUp()
  ck(res and res.biome >= N.RARE_BIOME and res.runSecs < N.GOLD_MIN_SECS, "a 0 s lift dive in a rare-bearing biome")
  for i = 1, 11 do
    d = DD.NewDive(12345 + i, T:DeepdelveLoadout(stop))
    T:DeepdelveBank(d:HeadUp())
  end
  ck(st.pg.pity == 0, "eleven 0 s lift dives add no pity: " .. st.pg.pity)
  ck(not T:DeepdelveLoadout(stop).rareSure, "and the next node is not sure")
  -- a banked result as a dive would give it
  local top = DD.BIOMES[stop].top
  local function fake(t)
    local r = { kind = "headup", ko = false, koFactor = 1, deep = top, startRow = top, biome = stop, glim = 0, ore = {},
                oreBlocks = 0, gems = {}, blocks = 0, runSecs = 120, rate = 0, kobolds = 0, finds = {}, fish = {}, used = {} }
    for k, v in pairs(t) do r[k] = v end
    return r
  end
  -- long enough, but no row dug below the stop
  T:DeepdelveBank(fake({ runSecs = 300 }))
  ck(st.pg.pity == 0, "a long lift dive that digs nothing down adds no pity: " .. st.pg.pity)
  -- dug down, but too short
  T:DeepdelveBank(fake({ deep = top + 3, runSecs = N.GOLD_MIN_SECS - 1 }))
  ck(st.pg.pity == 0, "a short dive adds no pity: " .. st.pg.pity)
  -- a real dive from the stop: dug down and long enough
  T:DeepdelveBank(fake({ deep = top + 3, runSecs = N.GOLD_MIN_SECS }))
  ck(st.pg.pity == 1, "a real lift dive adds pity: " .. st.pg.pity)
  -- a long dive from the surface down to the Deadmines
  T:DeepdelveBank(fake({ deep = DD.BIOMES[N.RARE_BIOME].top + 1, startRow = 0, biome = N.RARE_BIOME, runSecs = 200 }))
  ck(st.pg.pity == 2, "a dive from the surface adds pity: " .. st.pg.pity)
''', "pity")


def _date(seed, load_addon):
    old = os.environ.get("TZ")
    os.environ["TZ"] = TZ_WEST
    time.tzset()
    try:
        lua = load_addon()
        lua.execute("math.randomseed(%d)" % seed)
        _run(lua, r'''
  local UD = T.UI.DD
  -- 5 Dec 2026 is UTC day 20427: midnight UTC is the evening of 4 Dec in New York
  local day = math.floor(os.time({ year = 2026, month = 12, day = 5, hour = 12 }) / 86400)
  ck(os.date("%d", day * 86400) == "04", "the test clock is west of UTC: " .. os.date("%d %b %Y %H:%M", day * 86400))
  ck(UD.DayText(day) == "5 Dec 2026", "the first-reach date is the realm day: " .. UD.DayText(day))
  ck(UD.DayText(PG.Day(_now)) == os.date("!%d %b %Y", _now):gsub("^0", ""), "today's realm day")
  ck(UD.DayText(nil) == "" and UD.DayText("junk") == "", "no date for junk")
''', "date")
    finally:
        if old is None:
            os.environ.pop("TZ", None)
        else:
            os.environ["TZ"] = old
        time.tzset()
