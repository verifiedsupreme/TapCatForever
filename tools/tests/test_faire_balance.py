# 1.8.0 step 7: the Darkmoon Faire's balance against the design's numbers (rewards_design.md, "Numbers"),
# played through the real code (tools/faire_balance.py) on a moving clock for 8 weeks:
#   casual (1.5 h of fighting, 3 bounties, 1 expedition, 5 days a week): about 9 draws and about 700
#     TapCoins a playing day (bounties, Purse, coffer and draws; the weekly quest on top)
#   heavy (8 h of fighting, every bounty, expeditions, 9 fishing buddies, two Weekly Commissions): about
#     12 draws a day, about 1.3 times casual, with the Ticket Jar capped at 30 and its overflow paid in TapCoins
# Nothing here buys tickets with TapCoins, and the long-run Legendary and Epic rates stay near the Odds panel.
import os
import importlib.util

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DAYS = 56


def _sim():
    p = os.path.join(ROOT, "tools", "faire_balance.py")
    spec = importlib.util.spec_from_file_location("faire_balance", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def check(seed, load_addon):
    fb = _sim()
    fails = []

    def ck(c, m):
        if not c:
            fails.append(m)

    res = {}
    for profile in ("casual", "heavy"):
        lua = load_addon()
        lua.execute("math.randomseed(%d)" % (seed % 2147483647))
        res[profile] = fb.run(lua, profile, DAYS)
    c, h = fb.per_day(res["casual"]), fb.per_day(res["heavy"])

    def coins(p, skip=()):
        return sum(v for k, v in p.items() if k.startswith("c_") and k[2:] not in skip)

    # casual: about 9 draws a playing day (8.2 bought + Sayge's Reading)
    ck(8.5 <= c["draws"] <= 10.5, "casual draws a day: %.2f" % c["draws"])
    ck(abs(c.get("t_jar", 0) - 14) <= 3, "casual Ticket Jar about 14 a day: %.1f" % c.get("t_jar", 0))
    ck(abs(c.get("t_coffer", 0) - 10) <= 0.5, "a Golden coffer every morning: %.1f" % c.get("t_coffer", 0))
    # TapCoins: about 700 a playing day from bounties, the Purse, the coffer and draws (the weekly on top)
    daily = coins(c, ("weekly",))
    ck(550 <= daily <= 850, "casual TapCoins a day before the weekly: %.0f" % daily)
    ck(600 <= coins(c) <= 950, "casual TapCoins a day with the weekly: %.0f" % coins(c))
    ck(c.get("c_jar", 0) == 0, "a casual Jar never overflows: %.1f" % c.get("c_jar", 0))
    # heavy: about 12 draws a day, about 1.3x casual (was 4 to 8 times the pouches)
    ck(11.3 <= h["draws"] <= 13.6, "heavy draws a day: %.2f" % h["draws"])
    ratio = h["draws"] / c["draws"]
    ck(1.1 <= ratio <= 1.6, "heavy gets about 1.3x the draws: %.2f" % ratio)
    ck(abs(h.get("t_jar", 0) - 30) < 0.01, "the heavy Jar is capped at 30 a day: %.2f" % h.get("t_jar", 0))
    ck(100 <= h.get("c_jar", 0) <= 200, "about 15 overflow drops at 10 TapCoins: %.0f" % h.get("c_jar", 0))
    ck(abs(h.get("t_commission", 0) - 60 / 7) < 0.01, "a Journeyman and a Master commission: 60 tickets a week: %.2f" % h.get("t_commission", 0))
    # long-run rates near the Odds panel (1 in 62, Epic or better 1 in 16): wide, 8 weeks is a small sample
    for p in ("casual", "heavy"):
        r = res[p]
        ck(r["legendary"] >= 1 and 25 <= r["draws"] / r["legendary"] <= 140, "%s Legendary rate: %d in %d" % (p, r["legendary"], r["draws"]))
        ck(9 <= r["draws"] / max(1, r["epic"]) <= 24, "%s Epic or better rate: %d in %d" % (p, r["epic"], r["draws"]))
    # the money side never turns into tickets
    for p in ("casual", "heavy"):
        for k, v in res[p].items():
            if k.startswith("t_") and k[2:] not in ("bounties", "bounty3", "coffer", "jar", "weekly", "commission", "bottle", "draws", "decks"):
                ck(False, "an unexpected ticket source: " + k)
        ck(res[p].get("t_decks", 0) == 0, "deck turn-ins pay no tickets")

    if fails:
        raise AssertionError("faire balance: " + "; ".join(fails) + "\n" + fb.summary(res["casual"]) + "\n" + fb.summary(res["heavy"]))
    print("faire balance section (8 weeks through the real code: casual %.1f draws and %.0f TapCoins a playing day, heavy %.1f draws a day, Jar cap and overflow, commissions, long-run rates): all checks passed"
          % (c["draws"], coins(c, ("weekly",)), h["draws"]))
