#!/usr/bin/env python3
"""Deepdelve's balance sim (1.8.0, design 8.4 and 9): a bot plays real dives on the real addon code (mocked
WoW API, see test_harness.py; the bot is tools/deepdelve_bot.lua), day after day. Not a pass or fail test.

  python3 tools/deepdelve_sim.py [--days N] [--skill S] [--dives N] [--first N] [--class CLASS] [--seed N]
                                 [--strata N] [--quiet]
      One cat (default a Hunter, Skinning family) plays --first dives on day 1 (default 12) and --dives a
      day after that (default 8, about 30 to 40 minutes), buys the cheapest upgrade or lift stop between
      dives, starts from its deepest stop, takes Deep Strata for --strata Stones or more (default 3), and
      is away the rest of the day while its Venture Co. drills dig (collected at the next login).
      It prints one line a day (record, Stratum, Heat, the day's Glimmer from play and from the drills
      (last night's cart, collected at login),
      the Pickaxe and the drill share, ore into the Bag, Trade Gold seconds, TapCoins, rare finds,
      knockouts) and then the first-reach day of each biome, the Deep Strata days and how much of each
      daily limit the cat used (600 ore blocks, 8,100 s of Trade Gold, 2 rare finds, 40 TapCoins).

      --try "lua" runs a what-if change to the rules first, e.g. --try "DD.UPGRADE_BY_KEY.pick.growth = 1.8".

  python3 tools/deepdelve_sim.py --limits [--days N]
      The section 11 limits check: the same cat at 8, 20 and 40 dives a day, and the drills at their
      1.8% share against a 30-minute day of diving.
"""
import os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_harness as th  # noqa: E402

PRELUDE = r'''
_now = 1900000000 - 1900000000 % 86400 + 3600 * 17
time = function() return _now end
GetServerTime = function() return _now end
local T = TapCatForever
T.Print = function() end
T.db.class = CLASS; T.tradeClass = nil
'''

DAY = r'''
  local T = TapCatForever
  local DD, PG = T.DD, T.PG
  local n, skill, minGain, seed = ...
  local st = T:DeepdelveState()
  local a = T:DeepdelveAccount()
  local g0, dr0 = st.lifeGlim, st.stats.drill or 0
  local out = { kos = 0, mins = 0, ore = 0, smelt = 0, secs = 0, coins = 0, firstCoins = 0, finds = 0, dives = 0,
                strata = 0, cleared = 0, chamber = 0 }
  local coins0 = T.db.coins or 0
  -- the login: last night's drill cart (its ore counts toward today's limit)
  local d1 = st.stats.drill or 0
  local h = T:DeepdelveCollect()
  out.drill = (st.stats.drill or 0) - d1
  if h then for _, o in ipairs(h.ore or {}) do out.ore = out.ore + (o.blocks or 0) end end
  DDBot.Shop()
  g0, dr0 = st.lifeGlim, st.stats.drill or 0
  for i = 1, n do
    local res, rep = DDBot.Dive({ skill = skill, seed = PG.Hash(seed, st.dives + 1) })
    out.dives = out.dives + 1
    _now = _now + math.floor(res.runSecs) + 25
    out.mins = out.mins + res.runSecs / 60
    if res.ko then out.kos = out.kos + 1 end
    if rep then
      for _, b in ipairs(rep.bag or {}) do if b.mat then out.ore = out.ore + (b.blocks or 0) end end
      out.smelt = out.smelt + (rep.smeltN or 0)
      out.secs = out.secs + (rep.paidSecs or 0)
      out.firstCoins = out.firstCoins + (rep.firstCoins or 0)
      out.finds = out.finds + #(rep.finds or {})
      if rep.rag then out.chamber = out.chamber + 1; if rep.rag.cleared then out.cleared = out.cleared + 1 end end
    end
    DDBot.Shop()
    if DDBot.Strata(minGain) then out.strata = out.strata + 1 end
    DDBot.Shop()
  end
  out.coins = (T.db.coins or 0) - coins0 - out.firstCoins
  out.active = st.lifeGlim - g0 - ((st.stats.drill or 0) - dr0)
  -- the rest of the day away: the drills dig, collected at the next login
  local away = 86400 - (_now % 86400) + 3600 * 17
  PG.MODULE.advance(T, away, true)
  _now = _now + away
  out.rec, out.runRec, out.S, out.stones, out.heat = st.rec, st.runRec, st.strata.n, st.strata.stones, st.heat or 0
  out.pick, out.oil, out.share, out.life = st.up.pick, st.up.oil, T:DeepdelveDrillShare(st), st.lifeGlim
  out.rate = st.bestRate or 0
  return out
'''


def new_cat(cls, seed):
    lua = th.load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    lua.execute(PRELUDE.replace("CLASS", '"%s"' % cls))
    lua.execute(open(os.path.join(HERE, "deepdelve_bot.lua"), encoding="utf-8").read())
    # --try "lua": a what-if change to the rules before the cat plays (e.g. --try "DD.N.OIL_STEP = 8")
    if TRY:
        lua.execute("local T = TapCatForever; local DD, N = T.DD, T.DD.N; " + TRY)
    return lua


def play(lua, days, first, per_day, skill, min_gain, seed, quiet=False):
    rows = []
    for day in range(1, days + 1):
        n = first if day == 1 else per_day
        o = lua.execute(DAY, n, skill, min_gain, seed)
        r = {k: o[k] for k in o.keys()}
        r["day"] = day
        rows.append(r)
        if not quiet:
            print("day %2d  rec %3d (run %3d)  S%-2d stones %-2d heat %-2d | play %10s  drills %9s  share %.2f%% | pick %2d oil %2d"
                  " | %3.0f min  ore %3d (+%3d smelted)  gold %5d s  coins %2d  finds %d  ko %d%s" % (
                      day, r["rec"], r["runRec"], r["S"], r["stones"], r["heat"], "{:,}".format(int(r["active"])),
                      "{:,}".format(int(r["drill"])), r["share"] * 100, r["pick"], r["oil"], r["mins"], r["ore"], r["smelt"],
                      r["secs"], r["coins"], r["finds"], r["kos"],
                      ("  chamber %d/%d" % (r["cleared"], r["chamber"])) if r["chamber"] else ""), flush=True)
    return rows


ORE_DAY = [600]
BIOMES = [("Elwynn Topsoil", 0), ("Fargodeep Copper Seams", 12), ("the Flooded Deadmines", 50), ("Silver Stream Mine", 95),
          ("Uldaman", 145), ("the Cauldron", 195), ("Blackrock Depths", 245), ("the Magma Halls", 300),
          ("the Molten Core", 345), ("Ragnaros's Chamber", 395)]


def summary(rows, per_day):
    print("\nfirst reach (by the all-time record):")
    for name, top in BIOMES[1:]:
        day = next((r["day"] for r in rows if r["rec"] >= top), None)
        print("  %-24s %s" % (name, ("day %d" % day) if day else "not yet"))
    strata = [r["day"] for r in rows if r["strata"]]
    print("Deep Strata on days: %s" % (", ".join(map(str, strata)) or "none"))
    cleared = next((r["day"] for r in rows if r["cleared"]), None)
    print("first finished finale: %s" % (("day %d" % cleared) if cleared else "not yet"))
    late = rows[1:] or rows
    def avg(k): return sum(r[k] for r in late) / len(late)
    def top(k): return max(r[k] for r in rows)
    print("daily limits used (days 2+: average, the most):")
    print("  ore blocks into the Bag  %5.0f  %5d  of %d" % (avg("ore"), top("ore"), ORE_DAY[0]))
    print("  Trade Gold seconds       %5.0f  %5d  of 8,100" % (avg("secs"), top("secs")))
    print("  rare finds               %5.1f  %5d  of 2" % (avg("finds"), top("finds")))
    print("  TapCoins (repeatable)    %5.1f  %5d  of 40" % (avg("coins"), top("coins")))
    print("  drills / play Glimmer    %4.0f%%  %4.0f%%" % (
        100 * sum(r["drill"] for r in late) / max(1, sum(r["active"] for r in late)),
        100 * max(r["drill"] / max(1, r["active"]) for r in late)))


def limits(days, skill, seed):
    print("== the limits of design section 11: %d days, skill %.1f ==" % (days, skill))
    for per_day in (8, 20, 40):
        lua = new_cat("HUNTER", seed)
        rows = play(lua, days, max(12, per_day), per_day, skill, 3, seed, quiet=True)
        late = rows[1:]
        fmt = ("%2d dives a day: ore into the Bag %4.0f a day (most %d, limit %d), smelted %4.0f; gold %5.0f s (limit 8,100);"
               " coins %4.1f (limit 40); finds %.1f (limit 2); record %d on day %d")
        print(fmt % (
                  per_day, sum(r["ore"] for r in late) / len(late), max(r["ore"] for r in late),
                  int(lua.eval("TapCatForever.DD.N.ORE_DAY")), sum(r["smelt"] for r in late) / len(late), sum(r["secs"] for r in late) / len(late),
                  sum(r["coins"] for r in late) / len(late), sum(r["finds"] for r in late) / len(late), rows[-1]["rec"], days))
    # the drills at their most (1.8%) against a 30-minute day of diving, at the bot's own best rate
    lua = new_cat("HUNTER", seed)
    rows = play(lua, days, 12, 8, skill, 99, seed, quiet=True)
    r = lua.execute(r'''
      local T = TapCatForever
      local st = T:DeepdelveState()
      local best = T:PGRef("dd")
      st.up.drill, st.up.track = 12, 3
      st.strata.perks.steady = 3
      local share = T:DeepdelveDrillShare(st)
      return best, share, 1440 * share * best
    ''')
    best, share, day_drill = r
    play_day = sum(x["active"] for x in rows[-3:]) / 3 / max(1, sum(x["mins"] for x in rows[-3:]) / 3) * 30
    print("drills at %.2f%%: %s Glimmer a day against %s for 30 minutes of diving (%.0f%%), best rate %s a minute" % (
        share * 100, "{:,}".format(int(day_drill)), "{:,}".format(int(play_day)), 100 * day_drill / max(1, play_day),
        "{:,}".format(int(best))))


TRY = None


def main():
    global TRY
    args = sys.argv[1:]
    def opt(name, default, cast=int):
        if name in args:
            i = args.index(name)
            return cast(args[i + 1])
        return default
    days, skill, seed = opt("--days", 30), opt("--skill", 0.8, float), opt("--seed", 4242)
    TRY = opt("--try", None, str)
    if "--limits" in args:
        limits(opt("--days", 21), skill, seed)
        return
    per_day, first, cls, min_gain = opt("--dives", 8), opt("--first", 12), opt("--class", "HUNTER", str), opt("--strata", 3)
    t0 = time.time()
    lua = new_cat(cls.upper(), seed)
    print("Deepdelve sim: a %s cat, skill %.1f, %d dives on day 1 and %d a day after, Deep Strata at %d Stones, %d days" % (
        cls.title(), skill, first, per_day, min_gain, days))
    ORE_DAY[0] = int(lua.eval("TapCatForever.DD.N.ORE_DAY"))
    rows = play(lua, days, first, per_day, skill, min_gain, seed, quiet="--quiet" in args)
    summary(rows, per_day)
    print("(%.0f s)" % (time.time() - t0))


if __name__ == "__main__":
    main()
