# 2.0: the tier walls through the real code (tools/raid_walls.py, the class pass on). A level 60 cat with the best
# of a gear pool runs each zone by hand. Checks:
#   - every class clears every Burning Crusade tier with the gear of the raids before it (Tier 4 with Classic's up
#     to Naxxramas, Tier 5 with that and Tier 4's...): of seeds 1 and 2, at least one clears every zone of the
#     tier, each zone's first clear within 45 minutes and the whole tier within 30
#   - the class pass at Naxxramas with Temple of Ahn'Qiraj gear: every class clears it, and the boss kills in 20
#     minutes of farming are within 3x of each other (before the pass: 5 to 66, and the Hunter never cleared)
# notes/2.0/raids.md has the full tables (seeds 1 to 3) and how to run them.
import os, sys, importlib.util

ZONE_MAX, TIER_MAX = 45 * 60, 30 * 60


def check(seed, load_addon):
    root = load_addon.__globals__["ROOT"]
    spec = importlib.util.spec_from_file_location("raid_walls", os.path.join(root, "tools", "raid_walls.py"))
    RW = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(RW)
    lua = load_addon()
    plan = RW.tier_plan(lua)
    keys, _ = RW.tier_keys(lua)
    bad = []
    table = []
    for cls in RW.CLASSES:
        row = [cls]
        for step, name, zones, gear in plan:
            best = None
            for s in (1, 2):
                r = RW.run(load_addon, cls, gear, zones, 1.0, s, ZONE_MAX, 0)
                firsts = [z["first"] for z in r["zones"]]
                if all(0 <= f <= ZONE_MAX for f in firsts):
                    tot = sum(firsts)
                    best = tot if best is None else min(best, tot)
            row.append("%.1f" % (best / 60) if best is not None else "x")
            if best is None or best > TIER_MAX:
                bad.append("%s %s: %s" % (cls, name, "not cleared" if best is None else "%.1f min" % (best / 60)))
        table.append(" ".join(row))
    # the class pass at Naxxramas with Temple gear
    gear = [keys[k] for k in ("mc", "ony", "aq20", "bwl", "aq40")]
    kills = {}
    for cls in RW.CLASSES:
        r = RW.run(load_addon, cls, gear, [keys["naxx"]], 1.0, 1, 2700, 1200)
        z = r["zones"][0]
        if z["first"] < 0:
            bad.append("%s doesn't clear Naxxramas with Temple gear" % cls)
        kills[cls] = z["boss"]
    lo, hi = min(kills.values()), max(kills.values())
    if hi > 3 * max(1, lo):
        bad.append("Naxxramas boss kills spread %d to %d" % (lo, hi))
    if bad:
        raise AssertionError("raid walls: " + "; ".join(bad) + "\n" + "\n".join(table))
    print("raid walls (best of seeds 1 and 2, minutes, Tier 4 to 6.5):", "; ".join(table))
    print("raid walls: Naxxramas boss kills in 20 minutes", kills)
    print("raid walls section: all checks passed")
