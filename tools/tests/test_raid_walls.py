# 2.0: the tier walls through the real code (tools/raid_walls.py, the class pass on). A level 60 cat with the best
# of a gear pool runs each zone by hand. Checks:
#   - every class clears every Burning Crusade tier with the gear of the raids before it (Tier 4 with Classic's up
#     to Naxxramas, Tier 5 with that and Tier 4's...): seed 1 (seed 2 when seed 1 misses), each zone's first clear
#     within 45 minutes and the whole tier within 20
#   - the Druid is in the pack at Tier 4 (within 2x of the fastest class; before its Barkskin change it took 11 to
#     14 minutes against the Shaman's 4.5), and is the fastest class at no tier
#   - with half the gear pool (seed 1, seed 2 when seed 1 misses: a random half of every piece, a cat that cleared
#     the tier before without its best of everything), every class clears every tier, each zone and the tier
#     within 45 minutes
#   - Tier 5 needs Tier 4's gear: with Naxxramas's (tools/raid_walls.py --behind 1) at most 4 classes of 9 clear it
#     within 45 minutes on seed 1 (seeds 1 to 12: 2 or 3; before 2.0's enemy damage a tier, Raids.lua
#     TCF.RAID.STEP_DMG, 3 or 4). Tier 6 with Tier 4's gear and Sunwell with Tier 5's are run and printed, not
#     checked: there half the tier before's pool is no stronger than the whole pool of two tiers back for some
#     classes, so a wall that stops the second stops the first (notes/2.0/raids.md section 6). The step factors
#     themselves are checked in test_class_pass.
#   - the class pass at Naxxramas with Temple of Ahn'Qiraj gear: every class clears it, and the boss kills in 20
#     minutes of farming are within 3x of each other (before the pass: 5 to 66, and the Hunter never cleared)
# The seeds are fixed (not the harness seed) so the check reads the same every run; each limit was set with room to
# spare against seeds 1 to 12. notes/2.0/raids.md has the full tables and how to run them.
import os, importlib.util

ZONE_MAX, TIER_MAX, HALF_TIER_MAX, BEHIND_MAX = 45 * 60, 20 * 60, 45 * 60, 45 * 60
DRUID_PACK = 2.0                        # the Druid's Tier 4 time within this many times the fastest class's
BEHIND_CLEARS = {2: 4}                 # ladder step: at most this many classes clear it with two tiers back's gear


def check(seed, load_addon):
    root = load_addon.__globals__["ROOT"]
    spec = importlib.util.spec_from_file_location("raid_walls", os.path.join(root, "tools", "raid_walls.py"))
    RW = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(RW)
    lua = load_addon()
    plan = RW.tier_plan(lua)
    keys, _ = RW.tier_keys(lua)
    bad = []

    def tier_time(cls, zones, gear, frac, tier_max):
        """seconds to the tier's first clear with seed 1, else seed 2 (None: neither clears it in time)"""
        for s in (1, 2):
            r = RW.run(load_addon, cls, gear, zones, frac, s, ZONE_MAX, 0, True)
            firsts = [z["first"] for z in r["zones"]]
            if all(0 <= f <= ZONE_MAX for f in firsts) and sum(firsts) <= tier_max:
                return sum(firsts)
        return None

    # the gear of the raids before the tier (full pool)
    full = {}
    table = []
    for cls in RW.CLASSES:
        row = [cls]
        for step, name, zones, gear in plan:
            t = tier_time(cls, zones, gear, 1.0, TIER_MAX)
            full[(cls, step)] = t
            row.append("%.1f" % (t / 60) if t is not None else "x")
            if t is None:
                bad.append("%s %s: not cleared within %d minutes" % (cls, name, TIER_MAX // 60))
        table.append(" ".join(row))
    # the Druid in the pack at Tier 4, and the fastest class at no tier
    for step, name, zones, gear in plan:
        times = {c: full[(c, step)] for c in RW.CLASSES if full[(c, step)] is not None}
        if "DRUID" not in times or len(times) < 2:
            continue
        others = min(t for c, t in times.items() if c != "DRUID")
        if step == 1 and times["DRUID"] > DRUID_PACK * min(others, times["DRUID"]):
            bad.append("Druid %s %.1f min, %.2fx the fastest class (%.1f)" % (name, times["DRUID"] / 60, times["DRUID"] / others, others / 60))
        if times["DRUID"] < others:
            bad.append("Druid is the fastest class at %s" % name)
    # (review) a cat arrives at a tier with much less than the best of everything before it: half the gear pool
    half = []
    for cls in RW.CLASSES:
        row = [cls]
        for step, name, zones, gear in plan:
            t = tier_time(cls, zones, gear, 0.5, HALF_TIER_MAX)
            row.append("%.1f" % (t / 60) if t is not None else "x")
            if t is None:
                bad.append("%s %s with half the gear: not cleared within %d minutes" % (cls, name, HALF_TIER_MAX // 60))
        half.append(" ".join(row))
    # each tier needs the tier before's gear: with two tiers back's, most classes don't clear it within 45 minutes
    behind = {}
    for step, name, zones, gear in RW.tier_plan(lua, 1):
        if step < 2:
            continue
        cleared = []
        for cls in RW.CLASSES:
            r = RW.run(load_addon, cls, gear, zones, 1.0, 1, BEHIND_MAX, 0, True)
            firsts = [z["first"] for z in r["zones"]]
            if all(f >= 0 for f in firsts) and sum(firsts) <= BEHIND_MAX:
                cleared.append("%s %.1f" % (cls, sum(firsts) / 60))
        behind[name] = cleared
        if step in BEHIND_CLEARS and len(cleared) > BEHIND_CLEARS[step]:
            bad.append("%s clears with two tiers back's gear for %d classes (at most %d): %s" % (name, len(cleared), BEHIND_CLEARS[step], ", ".join(cleared)))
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
        raise AssertionError("raid walls: " + "; ".join(bad) + "\n" + "\n".join(table) + "\nhalf the gear:\n" + "\n".join(half)
                             + "\ntwo tiers back, cleared within 45 minutes: " + repr(behind))
    print("raid walls (seed 1, minutes, Tier 4 to 6.5):", "; ".join(table))
    print("raid walls with half the gear (seed 1):", "; ".join(half))
    print("raid walls with two tiers back's gear, cleared within 45 minutes:", behind)
    print("raid walls: Naxxramas boss kills in 20 minutes", kills)
    print("raid walls section: all checks passed")
