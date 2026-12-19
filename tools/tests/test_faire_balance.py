# 1.8.0 step 7: the Darkmoon Faire's balance against the design's numbers (rewards_design.md, "Numbers"),
# played through the real code (tools/faire_balance.py) on a moving clock for 8 weeks:
#   casual (1.5 h of fighting, 3 bounties, 1 expedition, 5 days a week): about 9.5 draws and (1.9.0, the
#     economy proposal) about 860 TapCoins a playing day from the Faire before the weekly quest (bounties x3,
#     the Purse 150, the coffer 75 / 100 / 100; the proposal's "about 55% of a casual play day's 1,500"), and
#     (1.9.1) 6,000 more from the weekly (Faire Regular picked, its tier 1 on 4 Purses: 30,000 a week over 5
#     playing days; 1.9.0 paid 50,000 for it). The design's
#     "250 from draws" valued a draw at 25 to 30 spendable; in TapCoins alone the prize table pays about 11 a
#     draw, so that share is checked on its own (8 to 15 a draw) and the daily bands are narrow
#   heavy (8 h of fighting, every bounty, expeditions, 9 fishing buddies, all three Weekly Commissions and
#     the Guild Quartermaster's weekly Deck Box): about 13.5 draws a day, about 1.4 times casual, with the
#     Ticket Jar capped at 30 and its overflow paid in TapCoins; (1.9.1) Faire Regular's tier 3 on 7 Purses,
#     70,000 a week, so a heavy week is about 28% above 1.9.0's (no more than 30%)
#   (1.9.1) regular (6 days a week): Faire Regular's tier 2 on 6 Purses, 50,000 a week, as 1.9.0 paid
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
    for profile in ("casual", "regular", "heavy"):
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
    # TapCoins (1.9.0): about 860 a playing day from bounties, the Purse, the coffer, deck turn-ins and draws
    # (was about 620), the proposal's 55% of a casual play day's 1,500
    OTHER = ("weekly", "taps", "treat", "expeditions")
    daily = coins(c, OTHER)
    ck(780 <= daily <= 940, "casual Faire TapCoins a day before the weekly (about 825 by the proposal): %.0f" % daily)
    # (1.9.0) the other TapCoins that repeat, through the real code: tapping at a TapCoin per 25 taps (casual
    # 5,000 taps, heavy 15,000), the login treat (50 + 10 a streak day; casual rests two days a week, so its
    # streak averages day 3), solo expeditions at 75% (casual a Scarlet Monastery trip, heavy 4 Blackrock Depths)
    ck(abs(c.get("c_taps", 0) - 200) <= 5 and abs(h.get("c_taps", 0) - 600) <= 10, "taps: 200 / 600 a day: %.0f / %.0f" % (c.get("c_taps", 0), h.get("c_taps", 0)))
    ck(abs(c.get("c_treat", 0) - 80) <= 6 and 130 <= h.get("c_treat", 0) <= 150, "the login treat: about 80 / 142 a day: %.0f / %.0f" % (c.get("c_treat", 0), h.get("c_treat", 0)))
    ck(50 <= c.get("c_expeditions", 0) <= 80 and 400 <= h.get("c_expeditions", 0) <= 600, "solo expeditions: %.0f / %.0f a day" % (c.get("c_expeditions", 0), h.get("c_expeditions", 0)))
    regC, regH = coins(c, ("weekly",)), coins(h, ("weekly",))
    ck(1100 <= regC <= 1350, "casual regular TapCoins a playing day (simulated sources): %.0f" % regC)
    ck(2800 <= regH <= 3300, "heavy regular TapCoins a day (simulated sources, no Exchange): %.0f" % regH)
    ck(abs(c.get("c_coffer", 0) - 100) < 5, "a Golden coffer pays 100 every playing morning: %.1f" % c.get("c_coffer", 0))
    # (1.9.1) the weekly quest, Faire Regular picked each week, each tier claimed when its Purses are in: casual
    # tier 1 (4 Purses, 30,000), regular tier 2 (6 Purses, 50,000 in all), heavy tier 3 (7 Purses, 70,000 in all)
    WEEKS = DAYS // 7
    ck(res["casual"].get("c_weekly", 0) == 30000 * WEEKS, "casual: Faire Regular's tier 1, 30,000 every week: %d" % res["casual"].get("c_weekly", 0))
    ck(res["regular"].get("c_weekly", 0) == 50000 * WEEKS, "regular: tiers 1 and 2, 50,000 every week (1.9.0's): %d" % res["regular"].get("c_weekly", 0))
    ck(res["heavy"].get("c_weekly", 0) == 70000 * WEEKS, "heavy: all three tiers, 70,000 every week: %d" % res["heavy"].get("c_weekly", 0))
    ck(res["casual"].get("t_weekly", 0) == 25 * WEEKS and res["regular"].get("t_weekly", 0) == 50 * WEEKS and res["heavy"].get("t_weekly", 0) == 100 * WEEKS,
       "weekly tickets 25 / 50 / 100 a week: %d / %d / %d" % (res["casual"].get("t_weekly", 0), res["regular"].get("t_weekly", 0), res["heavy"].get("t_weekly", 0)))
    ck(abs(c.get("c_weekly", 0) - 6000) < 1, "30,000 a week is 6,000 a casual playing day: %.0f" % c.get("c_weekly", 0))
    ck(coins(c, ("weekly",)) + 5900 <= coins(c) <= coins(c, ("weekly",)) + 6100, "casual TapCoins a day with the weekly: %.0f" % coins(c))
    # a heavy week against 1.9.0's (the same sources, the weekly at 50,000): about 28% more, never past 30%
    heavyWeek, heavyOld = coins(h) * 7, regH * 7 + 50000
    ck(1.2 <= heavyWeek / heavyOld <= 1.3, "a heavy week is 20 to 30%% above 1.9.0's: %.0f against %.0f (%.2f)" % (heavyWeek, heavyOld, heavyWeek / heavyOld))
    r = fb.per_day(res["regular"])
    ck(abs(r.get("c_weekly", 0) * 6 - 50000) < 1, "a regular week's weekly is 1.9.0's 50,000: %.0f" % (r.get("c_weekly", 0) * 6))
    per_draw = c.get("c_draws", 0) / c["draws"]
    ck(8 <= per_draw <= 15, "draws pay about 11 TapCoins each by the prize table: %.1f" % per_draw)
    ck(c.get("c_jar", 0) == 0, "a casual Jar never overflows: %.1f" % c.get("c_jar", 0))
    # heavy with every weekly source: about 13.5 draws a day, about 1.4x casual (was 4 to 8 times the pouches)
    ck(12.8 <= h["draws"] <= 14.2, "heavy draws a day: %.2f" % h["draws"])
    ratio = h["draws"] / c["draws"]
    ck(1.25 <= ratio <= 1.6, "heavy gets about 1.4x the draws: %.2f" % ratio)
    ck(abs(h.get("t_jar", 0) - 30) < 0.01, "the heavy Jar is capped at 30 a day: %.2f" % h.get("t_jar", 0))
    ck(200 <= h.get("c_jar", 0) <= 400, "about 15 overflow drops at 20 TapCoins (1.9.0): %.0f" % h.get("c_jar", 0))
    ck(abs(h.get("c_commission", 0) - (450 + 1050 + 2250) / 7) < 1, "the three Commissions pay 450 + 1,050 + 2,250 a week: %.0f" % h.get("c_commission", 0))
    ck(abs(h.get("t_commission", 0) - 120 / 7) < 0.01, "a Journeyman, a Master and a Grand commission: 120 tickets a week: %.2f" % h.get("t_commission", 0))
    ck(res["heavy"]["qmBoxes"] == DAYS // 7, "the Quartermaster's Deck Box once a week: %d" % res["heavy"]["qmBoxes"])
    ck(h.get("t_qm", 0) == 0 and h.get("c_qm", 0) == 0, "the Quartermaster's box pays no tickets or TapCoins itself")
    ck(res["casual"]["qmBoxes"] == 0, "the casual player never buys one")
    # long-run rates near the Odds panel (1 in 62, Epic or better 1 in 16): wide, 8 weeks is a small sample
    for p in ("casual", "heavy"):
        r = res[p]
        ck(r["legendary"] >= 1 and 25 <= r["draws"] / r["legendary"] <= 140, "%s Legendary rate: %d in %d" % (p, r["legendary"], r["draws"]))
        ck(9 <= r["draws"] / max(1, r["epic"]) <= 24, "%s Epic or better rate: %d in %d" % (p, r["epic"], r["draws"]))
    # the money side never turns into tickets
    for p in ("casual", "heavy"):
        for k, v in res[p].items():
            if k.startswith("t_") and k[2:] not in ("bounties", "bounty3", "coffer", "jar", "weekly", "commission", "bottle", "draws", "decks", "qm", "expeditions", "taps", "treat"):
                ck(False, "an unexpected ticket source: " + k)
        ck(res[p].get("t_decks", 0) == 0, "deck turn-ins pay no tickets")

    if fails:
        raise AssertionError("faire balance: " + "; ".join(fails) + "\n" + fb.summary(res["casual"]) + "\n" + fb.summary(res["regular"]) + "\n" + fb.summary(res["heavy"]))
    print("faire balance section (8 weeks through the real code: casual %.1f draws and %.0f TapCoins a playing day (%.0f before the weekly), "
          "heavy %.1f draws and %.0f TapCoins a day (%.0f before the weekly), Jar cap and overflow, commissions, taps, treat, expeditions, long-run rates): all checks passed"
          % (c["draws"], coins(c), regC, h["draws"], coins(h), regH))
