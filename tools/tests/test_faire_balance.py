# 1.8.0 step 7: the Darkmoon Faire's balance against the design's numbers (rewards_design.md, "Numbers"),
# played through the real code (tools/faire_balance.py) on a moving clock for 8 weeks:
#   casual (1.5 h of fighting, 3 bounties, 1 expedition, 5 days a week): about 9.5 draws and (1.9.0, the
#     economy proposal) about 860 TapCoins a playing day from the Faire before the weekly quest (bounties x3,
#     the Purse 150, the coffer 75 / 100 / 100; the proposal's "about 55% of a casual play day's 1,500"), and
#     (1.9.1) 8,000 more from the weekly (Faire Regular picked, its tier 1 on 4 Purses: 40,000 a week over 5
#     playing days; 1.9.0 paid 50,000 for it). The design's
#     "250 from draws" valued a draw at 25 to 30 spendable; in TapCoins alone the prize table paid about 11 a
#     draw. Since 1.9.1's raised Faire prizes (a TapCoin prize 60 to 120, 10 tickets back, first copies 150
#     and 400) it pays about 25 a draw once the Album's first copies are in, and about 38 over these 8 weeks
#     of a new Album (first copies included), so that share is checked on its own and the daily bands are narrow
#   heavy (8 h of fighting, every bounty, expeditions, 9 fishing buddies, all three Weekly Commissions and
#     the Guild Quartermaster's weekly Deck Box): about 13.5 draws a day, about 1.4 times casual, with the
#     Ticket Jar capped at 30 and its overflow paid in TapCoins; (1.9.1) Faire Regular's tier 3 on 7 Purses,
#     70,000 a week, so a heavy week is about 27% above 1.9.0's (no more than 30%)
#   (1.9.1) regular (6 days a week): Faire Regular's tier 2 on 6 Purses, 50,000 a week, as 1.9.0 paid
#   (1.9.1) every other weekly the sim can play (Tireless Tapper, Adventurer's Week, Master Artisan) for two
#     weeks: each profile reaches the same tier on every weekly (casual 1, regular 2, heavy 3), so no weekly is
#     the easy one, and the week's TapCoins match Faire Regular's
# Nothing here buys tickets with TapCoins, and the long-run Legendary and Epic rates stay near the Odds panel.
import os
import importlib.util

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DAYS = 56
WEEK_DAYS = 15   # (1.9.1) the other weeklies: two finished weeks (the first pick is on day 1's evening)
TIER_OF = {"casual": 1, "regular": 2, "heavy": 3}
PAID = {1: 40000, 2: 50000, 3: 70000}
TICKETS = {1: 25, 2: 50, 3: 100}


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
    # (was about 620), the proposal's 55% of a casual play day's 1,500; about 1,155 with the raised Faire
    # prizes over a new Album's 8 weeks (draws about 385, was 115: first copies about 135 of that, once;
    # deck turn-ins about 50, was 25: one deck's turn-in at 2,000, was 1,000)
    OTHER = ("weekly", "taps", "treat", "expeditions")
    daily = coins(c, OTHER)
    ck(1000 <= daily <= 1250, "casual Faire TapCoins a day before the weekly (about 1,155, raised Faire prizes included): %.0f" % daily)
    # (1.9.0) the other TapCoins that repeat, through the real code: tapping at a TapCoin per 25 taps (casual
    # 5,000 taps, heavy 15,000), the login treat (50 + 10 a streak day; casual rests two days a week, so its
    # streak averages day 3), solo expeditions at 75% (casual a Scarlet Monastery trip, heavy 4 Blackrock Depths)
    # (1.9.1) taps by the developer's measure: heavy 25,000 a day (one session), casual 12,000
    ck(abs(c.get("c_taps", 0) - 480) <= 10 and abs(h.get("c_taps", 0) - 1000) <= 15, "taps: 480 / 1,000 a day: %.0f / %.0f" % (c.get("c_taps", 0), h.get("c_taps", 0)))
    ck(abs(c.get("c_treat", 0) - 80) <= 6 and 130 <= h.get("c_treat", 0) <= 150, "the login treat: about 80 / 142 a day: %.0f / %.0f" % (c.get("c_treat", 0), h.get("c_treat", 0)))
    ck(50 <= c.get("c_expeditions", 0) <= 80 and 400 <= h.get("c_expeditions", 0) <= 600, "solo expeditions: %.0f / %.0f a day" % (c.get("c_expeditions", 0), h.get("c_expeditions", 0)))
    # (1.9.1) a deck's first turn-in pays 2,000 TapCoins (was 1,000), more than its first copies (1,650)
    for p in ("casual", "heavy"):
        dk = res[p].get("c_decks", 0)
        ck(dk > 0 and dk % 2000 == 0, "%s: deck turn-ins pay 2,000 each: %d" % (p, dk))
    regC, regH = coins(c, ("weekly",)), coins(h, ("weekly",))
    # (1.9.1 merge) both 1.9.1 changes add up here: the raised Faire prizes (about +250 casual, +300 heavy) and the
    # developer's tap rates (casual 12,000 taps, +280; heavy 25,000, +400): casual about 1,770, heavy about 3,820
    ck(1650 <= regC <= 1900, "casual regular TapCoins a playing day (simulated sources): %.0f" % regC)
    ck(3500 <= regH <= 4050, "heavy regular TapCoins a day (simulated sources, no Exchange): %.0f" % regH)
    ck(abs(c.get("c_coffer", 0) - 100) < 5, "a Golden coffer pays 100 every playing morning: %.1f" % c.get("c_coffer", 0))
    # (1.9.1) the weekly quest, Faire Regular picked each week, each tier claimed when its Purses are in: casual
    # tier 1 (4 Purses, 40,000), regular tier 2 (6 Purses, 50,000 in all), heavy tier 3 (7 Purses, 70,000 in all)
    WEEKS = DAYS // 7
    for p in ("casual", "regular", "heavy"):
        r, t = res[p], TIER_OF[p]
        ck(len(r["weeks"]) == WEEKS - 1 and all(w[0] == t for w in r["weeks"]), "%s: Faire Regular's tier %d every finished week: %s" % (p, t, r["weeks"]))
        ck(abs(r.get("c_weekly", 0) - PAID[t] * WEEKS) <= 500, "%s: %d every week: %d" % (p, PAID[t], r.get("c_weekly", 0)))
        ck(TICKETS[t] * WEEKS <= r.get("t_weekly", 0) <= TICKETS[t] * WEEKS + 40, "%s: weekly tickets %d a week: %d" % (p, TICKETS[t], r.get("t_weekly", 0)))
    ck(abs(c.get("c_weekly", 0) - 8000) < 100, "40,000 a week is 8,000 a casual playing day: %.0f" % c.get("c_weekly", 0))
    # the week's TapCoins against 1.9.0's (the same sources, the weekly at 50,000): a regular week is where 1.9.0
    # put it, a heavy week about 27% above (never past 30%), a casual week about 17% below (tier 1 pays 40,000)
    now, old = {}, {}
    for p in ("casual", "regular", "heavy"):
        now[p], old[p] = fb.week_coins(res[p])
    ck(abs(now["regular"] / old["regular"] - 1) <= 0.02, "a regular week is 1.9.0's: %.0f against %.0f" % (now["regular"], old["regular"]))
    ck(1.2 <= now["heavy"] / old["heavy"] <= 1.3, "a heavy week is 20 to 30%% above 1.9.0's: %.0f against %.0f (%.2f)" % (now["heavy"], old["heavy"], now["heavy"] / old["heavy"]))
    ck(0.78 <= now["casual"] / old["casual"] <= 0.88, "a casual week is about 17%% below 1.9.0's: %.0f against %.0f (%.2f)" % (now["casual"], old["casual"], now["casual"] / old["casual"]))
    # (1.9.1) every other weekly: the same tier for each profile as Faire Regular, and the same weekly pay
    others = {}
    for weekly in fb.WEEKLIES[1:]:
        for p in ("casual", "regular", "heavy"):
            lua = load_addon()
            lua.execute("math.randomseed(%d)" % (seed % 2147483647))
            r = fb.run(lua, p, WEEK_DAYS, weekly=weekly)
            others[(weekly, p)] = r
            t = TIER_OF[p]
            ck(len(r["weeks"]) == 2 and all(w[0] == t for w in r["weeks"]), "%s, %s: tier %d every week: %s" % (weekly, p, t, r["weeks"]))
            # (an achievement the claim unlocks pays its own few TapCoins and tickets now and then)
            ck(all(abs(w[1] - PAID[t]) <= 500 and TICKETS[t] <= w[2] <= TICKETS[t] + 20 for w in r["weeks"]), "%s, %s: pays %d and %d tickets a week: %s" % (weekly, p, PAID[t], TICKETS[t], r["weeks"]))
    per_draw = c.get("c_draws", 0) / c["draws"]
    ck(30 <= per_draw <= 46, "draws pay about 38 TapCoins each over a new Album's 8 weeks: %.1f" % per_draw)
    ck(c.get("c_jar", 0) == 0, "a casual Jar never overflows: %.1f" % c.get("c_jar", 0))
    # heavy with every weekly source: about 13.5 draws a day, about 1.4x casual (was 4 to 8 times the pouches)
    # ((1.9.1) the weekly's 100 tickets a week are about 1.4 draws a day more)
    # ((1.9.1 merge) and the raised prizes' 10 tickets back, a little more again: 14.6 to 14.7 measured on
    # seeds 7, 99, 31337 and 123456; the top of the band is about 6% over that, as casual's is)
    ck(12.8 <= h["draws"] <= 15.5, "heavy draws a day: %.2f" % h["draws"])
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
        raise AssertionError("faire balance: " + "; ".join(fails) + "\n" + fb.summary(res["casual"]) + "\n" + fb.summary(res["regular"]) + "\n" + fb.summary(res["heavy"])
                             + "\n" + "\n".join(fb.weekly_line(r) for r in list(res.values()) + list(others.values())))
    print("faire balance section (8 weeks through the real code: casual %.1f draws and %.0f TapCoins a playing day (%.0f before the weekly), "
          "heavy %.1f draws and %.0f TapCoins a day (%.0f before the weekly), Jar cap and overflow, commissions, taps, treat, expeditions, long-run rates; "
          "weeks against 1.9.0: casual %+.0f%%, regular %+.0f%%, heavy %+.0f%%; Tireless Tapper, Adventurer's Week and Master Artisan reach the same tiers): all checks passed"
          % (c["draws"], coins(c), regC, h["draws"], coins(h), regH,
             100 * (now["casual"] / old["casual"] - 1), 100 * (now["regular"] / old["regular"] - 1), 100 * (now["heavy"] / old["heavy"] - 1)))
