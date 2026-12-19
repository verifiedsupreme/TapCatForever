#!/usr/bin/env python3
"""
The Darkmoon Faire's daily numbers, from the real addon code (1.8.0 design, "Numbers").

  python3 tools/faire_balance.py [DAYS]        (also: python3 tools/balance.py --faire [DAYS])

Plays a casual and a heavy account day by day on a moving clock and prints, per day, the Prize Tickets
from each source, the draws (Sayge's Reading and Deck Boxes included) and the TapCoins from each source.
  casual: 1.5 h of Adventure fighting (about 4.5 clock drops), the three bounties and Silas's Purse, the
          coffer opened Golden the next morning, one expedition (2 Jar tickets a day on average), the
          weekly quest, Sayge's Reading; plays 5 days a week (two of the punch card's rewards a week)
  heavy:  8 h of fighting (24 clock drops), all bounties every day, expeditions and 9 fishing buddies
          (the Jar fills, the rest pays TapCoins), the weekly quest, all three Weekly Commissions
          (Journeyman, Master and Grand), the Guild Quartermaster's weekly Deck Box, a hand-reeled bottle a week
Tickets are spent on draws every evening; finished decks are turned in, as a player would.
Design targets (rewards_design.md): casual about 9 draws and 700 TapCoins an active day, heavy about 12
draws a day. tools/tests/test_faire_balance.py checks these bands.
Measured (8 weeks, 1.8.0): casual about 9.5 draws and about 620 TapCoins a playing day before the weekly
quest, about 780 with it. (1.9.0, the economy proposal: bounties x3, the Purse 150, the coffer 75 / 100 / 100,
the Jar's overflow 20, Commissions 450 / 1,050 / 2,250, and a weekly quest of 50,000 that the player picks:
about 860 a playing day before the weekly, about 10,860 with it; heavy Commissions about 536 a day.) The design's "about 250 from draws" valued a draw at 25 to 30 spendable (tokens, Trade
Gold and gear included); in TapCoins alone the prize table paid about 11 a draw, plus deck turn-ins. (1.9.1,
the raised Faire prizes: a TapCoin prize 60 to 120, 10 tickets back, first copies 150 and 400: about 25 a
draw once the Album's first copies are in, about 38 over 8 weeks of a new Album; deck turn-ins 2,000 (was
1,000); casual about 1,490 and heavy about 3,405 regular TapCoins a day before the weekly at 1.9.0's tap rates,
see notes/1.9.0/economy.md, the 1.9.1 parts. The sim doesn't re-deal unless asked: --levels, below.)
(1.9.1) The weekly quest has three tiers, each claimed when it is reached: 40,000 / 50,000 / 70,000 TapCoins and
25 / 50 / 100 tickets in all. A third profile, regular, plays 6 days a week. What a play day does for the weekly
quests, by profile: taps casual 12,000 / regular 18,000 / heavy 25,000 (the developer's "25,000 in one session"
is the heavy day, about 1.4 hours at 5 a second), Adventure fighting 1.5 / 2.5 / 8 hours, work orders 5 / 7 / 12.
Each profile reaches the same tier on every weekly the sim plays (casual 1, regular 2, heavy 3), and the second
part of the output shows it for Tireless Tapper, Adventurer's Week and Master Artisan (22 days, three finished
weeks). Measured on the weekly-tiers branch, before the raised Faire prizes were merged with it (8 weeks, Faire
Regular): casual about 9,460 a playing day (47,300 a week, 1.9.0 about 57,300: 17% less), regular about 10,080
(60,500 a week, as 1.9.0 paid it), heavy about 13,500 a day (94,300 a week, 1.9.0 about 74,300: 27% more), heavy
draws about 14.1 a day. (The weeks with both are in notes/1.9.1/weekly_titles.md, after the 1.9.1 merge.)
Heavy with every weekly source (three Commissions, the Quartermaster's Deck Box) is about 13.5 draws a
day, about 1.4 times casual; the design's 12.3 counted 6 Commission tickets a day and no Quartermaster box.
"""
import os, sys

SIM = r'''
local profile, days, paleo, fast, seedx, weekly = ...
paleo = paleo or "none"   -- (1.9.1) "none": turn-ins only; "redeal": 1.9.0's re-deal (Spares only, 750 flat); "raise": deck levels
weekly = weekly or "Faire Regular"   -- (1.9.1) the weekly quest picked each week
local T = TapCatForever
local F = T.FAIRE
local db = T.db
T:SetClass("MAGE")
T:CD().level = 30
db.ui.chat = false

local realTime, realDate, realGST = time, date, GetServerTime
-- Tuesday 5 January 2027, 08:00 local: a quest week starts
local clock = realTime({ year = 2027, month = 1, day = 5, hour = 8 })
time = function(t) if t then return realTime(t) end return clock end
date = function(fmt, t) return realDate(fmt, t or clock) end
GetServerTime = function() return clock end

local f = T:FaireState()
f.tickets, f.tokens, f.deckBoxes = 0, 0, 0
if seedx then f.seed = T.FaireHashSeed("s" .. seedx); f.seedRead = T.FaireHashSeed("r" .. seedx); f.seedBox = T.FaireHashSeed("b" .. seedx) end
T:FaireState().coffer = nil

local tk, coins = {}, {}
local function addTo(t, k, n) t[k] = (t[k] or 0) + n end
-- runs fn and books the tickets and TapCoins it gave under key k
local function book(k, fn)
  local t0, c0 = f.tickets, db.coins
  fn()
  addTo(tk, k, f.tickets - t0)
  addTo(coins, k, db.coins - c0)
end

local function finish(q) q.base = T.QUEST_COUNTERS[q.counter](db) - q.goal; q.char, q.others = nil, nil end

-- (1.9.0) the other TapCoins that repeat, through the real code: tapping (n taps at 5 a second, under the
-- 10-a-second cap; the cat at the top level and lucky finds left out, so only the taps' own TapCoins
-- count), the login treat, and solo expeditions (a strong party: 90% success)
local function tapping(n)
  local cd = T:CD()
  local lvl, gi = cd.level, T.GrantItem
  cd.level, T.GrantItem = T.MAX_LEVEL, function() end
  book("taps", function() for _ = 1, n do T:Tap(); _clock = _clock + 0.2 end end)
  cd.level, T.GrantItem = lvl, gi
end
local CATS = {}
for _, cl in ipairs(T.CLASSES) do CATS[#CATS + 1] = cl.key end
for _, k in ipairs(CATS) do T:CD(k).level = T.MAX_LEVEL end   -- (no level-up TapCoins from the trips' XP)
T:CD().level = 30
local function expedition(key, slot)
  local members = { CATS[3 * slot - 2], CATS[3 * slot - 1], CATS[3 * slot] }
  local lvl = T:CD().level
  T:CD().level = T.MAX_LEVEL
  if T:StartExpedition(key, members) then
    local st = db.expeditions
    local ex = st.active[#st.active]
    ex.chance = 0.9
    local back = clock
    clock = ex.finish + 1
    book("expeditions", function() T:ClaimExpedition(#st.active) end)
    clock = back
  end
  T:CD().level = lvl
end

local draws, gear, active = 0, 0, 0
local raises, wilds, wildTokens, held, y1 = 0, 0, 0, 0, nil
local heavy = profile == "heavy"
-- (1.9.1) regular: plays 6 days a week, between casual and heavy (see the profiles below)
local regular = profile == "regular"
-- (1.9.1) what a play day does for the weekly quests, by profile: taps (the developer's "25,000 in one session"
-- is the heavy day; at 5 a second that is about 1.4 hours, casual 12,000 about 40 minutes, regular 18,000
-- about an hour), hours of Adventure fighting (Adventure runs while logged in) and work orders filled
local TAPS = heavy and 25000 or regular and 18000 or 12000
local FIGHT_H = heavy and 8 or regular and 2.5 or 1.5
local ORDERS = heavy and 12 or regular and 7 or 5
if weekly == "Master Artisan" then T.QUEST_COUNTER_OPEN.ordersWeek = function() return true end end
-- (1.9.1) the weekly quest's TapCoins and tickets, and each finished week (from one reset to the next): the
-- tiers it reached and what it paid
local weeks, wkC, wkT = {}, 0, 0
local function weeklyBook(fn)
  local c0, t0 = db.coins, f.tickets
  book("weekly", fn)
  wkC, wkT = wkC + db.coins - c0, wkT + f.tickets - t0
end
-- the quests' day and week start over when due; the reset pays a weekly's tiers that were reached but not
-- claimed (booked as the weekly), and a week that ends is written down
local function ensure()
  local w0 = db.quests and db.quests.weekly and db.quests.weekly[1]
  weeklyBook(function() T:EnsureQuests() end)
  if w0 and db.quests.weekly[1] ~= w0 then
    weeks[#weeks + 1] = string.format("%d:%d:%d", tonumber(w0.tiersDone) or (w0.claimed and 1 or 0), wkC, wkT)
    wkC, wkT = 0, 0
  end
end
-- the weekly's tiers that are reached are claimed
local function claimWeekly()
  local w = db.quests.weekly[1]
  if w and not w.claimed and T:QuestProgress(w) >= w.goal then weeklyBook(function() T:ClaimQuest(w) end) end
end
local qmBoxes = 0
if heavy then
  -- a tailor at the Apprentice rank with plenty of Guild Marks: the Quartermaster's Deck Box every week
  T.CraftProf = function() return "tailoring" end
  local d = T.DepthState(T)
  d.rep.tailoring = 300
  T:GuildMarks("tailoring")
end
local legendary, epic = 0, 0
local function counted(list)
  for _, r in ipairs(list or {}) do
    draws = draws + 1
    if r.r == 5 then legendary = legendary + 1 end
    if r.r >= 4 then epic = epic + 1 end
    if r.k == "gear" then gear = gear + 1 end
  end
end

for day = 1, days do
  local dow = (day - 1) % 7          -- 0 = Tuesday
  local plays = heavy or dow < (regular and 6 or 5)     -- casual: 5 days a week, regular 6
  clock = realTime({ year = 2027, month = 1, day = 4 + day, hour = 8 })
  ensure()
  if plays then
    active = active + 1
    -- the morning: the login treat, last night's coffer (Golden by now) and Sayge's Reading
    book("treat", function() T:CheckDaily() end)
    book("coffer", function() if T:FaireCoffer() then T:FaireOpenCoffer() end end)
    book("draws", function()
      local r = T:FaireReading()
      counted(r and { r[1] })   -- the two cards Sayge also saw aren't yours
    end)
    -- the day: Adventure's clock and the other idle sources fill the Jar
    local drops = heavy and 24 or regular and 7 or (day % 2 == 0 and 4 or 5)
    for _ = 1, drops do book("jar", function() T:FaireClockDrop({ name = "Hogger" }) end) end
    local exp = heavy and 3 or (day % 3 ~= 0 and 1 or 0)
    for _ = 1, exp do book("jar", function() T:FairePouch("expedition", "Expedition", nil, true) end) end
    -- (1.9.0) taps along while playing ((1.9.1) TAPS: casual 12,000, regular 18,000, heavy 25,000) and solo
    -- expeditions: casual one Scarlet Monastery trip a day, heavy both slots on Blackrock Depths twice a day
    -- (fast: the long runs of Professor Paleo's raises leave out the taps, fighting, orders and expeditions, which
    -- don't touch the Faire; Faire Regular's tiers still come with the Purses)
    if not fast then
      tapping(TAPS)
      -- (1.9.1) Adventure's fight time for Adventurer's Week (a minute at a time, at most 6 hours a server day)
      -- and work orders for Master Artisan (at most 12 a server day), through the real counters
      for _ = 1, math.floor(FIGHT_H * 60) do T:QuestAdvWeekTick(60) end
      for _ = 1, ORDERS do T:QuestOrderTick() end
    end
    -- the weekly's tiers reached today are claimed (the week's first morning still belongs to the week before)
    claimWeekly()
    if not fast then
      if heavy then
        for _ = 1, 2 do expedition("brd", 1); expedition("brd", 2) end
      else
        expedition("sm", 1)
      end
    end
    if heavy then
      for _ = 1, 3 do book("jar", function() T:FairePouch("buddy", "Fishing buddy", nil, true) end) end
      if dow == 3 then book("bottle", function() T:FairePouch("bottle", "Message in a Bottle", nil, true) end) end
      if dow == 0 then
        T.DepthState(T).marks.tailoring = 5000
        book("qm", function() if T:BuyQuartermasterGood("gm_deckbox", "tailoring") then qmBoxes = qmBoxes + 1 end end)
      end
    end
    -- the evening: the bounties (the third one brings Silas's Purse, a coffer and a stamp)
    clock = clock + 13 * 3600
    -- (1.9.0) the week's quest is picked on its first evening (the week starts at the realm's reset, here
    -- Tuesday 15:00 UTC): Faire Regular, the one every player can do, unless the run asks for another
    ensure()
    if not db.quests.weekly[1] then T:PickWeekly(weekly) end
    for i, q in ipairs(db.quests.daily) do
      finish(q)
      book(i < 3 and "bounties" or "bounty3", function() T:ClaimQuest(q) end)
    end
    -- (1.9.1) each tier of the weekly is claimed when it is reached (Faire Regular: the evening of its 4th,
    -- 6th and 7th Purse)
    claimWeekly()
    if heavy and dow == 4 then
      -- a Journeyman, a Master and a Grand commission, every part in
      local st = T:CommissionState()
      st.week = T.QuestWeekKey()
      st.list = {}
      for tier = 1, 3 do
        for i, c in ipairs(T.COMMISSIONS) do
          if c.tier == tier and #st.list < tier then
            st.list[#st.list + 1] = { tpl = i, tier = tier, claimed = false,
              parts = { mining = { done = true, by = "MAGE" }, skinning = { done = true, by = "MAGE" }, cloth = { done = true, by = "MAGE" } } }
          end
        end
      end
      for i = 1, #st.list do book("commission", function() T:CommissionClaim(i) end) end
    end
    -- spend everything: Deck Boxes, then every 10 tickets on a draw; turn in finished decks
    book("draws", function()
      while f.deckBoxes > 0 do counted(T:FaireOpenDeckBox()) end
      while f.tickets >= F.TICKETS_PER_DRAW do counted(T:FaireDraw(math.min(F.DEAL_MAX, math.floor(f.tickets / F.TICKETS_PER_DRAW)))) end
    end)
    book("decks", function() for _, d in ipairs(F.DECKS) do T:FaireTurnIn(d.key) end end)
    -- (1.9.1) Professor Paleo, as a player would: "redeal" re-deals whatever the Spares allow and is paid as 1.9.0
    -- paid (750 TapCoins); "raise" raises the lowest deck first, with Lhara's Wild Cards whenever the tokens cover
    -- them, then trades the Spares raises don't use. Both keep one Spare of each card.
    if paleo == "redeal" then
      for _, d in ipairs(F.DECKS) do
        while T:FaireRaiseReady(d.key) do
          local c0 = db.coins
          if not T:FaireRaise(d.key, false, nil, true) then break end
          db.coins = c0
          book("raise", function() T:AddCoins(750) end)
          raises = raises + 1
        end
      end
      T:FaireSellSpares(nil, nil, 1)
    elseif paleo == "raise" then
      for _ = 1, 400 do
        local best
        for _, d in ipairs(F.DECKS) do
          local ok = T:FaireCanRaise(d.key, true)
          if ok and (not best or T:FaireDeckLevel(d.key) < T:FaireDeckLevel(best)) then best = d.key end
        end
        if not best then break end
        local n = T:FaireRaiseNeeds(best)
        local r
        book("raise", function() r = T:FaireRaise(best, true, nil, true) end)
        if not r then break end
        raises, wilds, wildTokens = raises + 1, wilds + r.wilds, wildTokens + r.wildTokens
        if r.coins == 0 then held = held + 1 end
      end
      T:FaireSellSpares(nil, nil, "raise")
    end
  end
  if day == 365 then
    y1 = { raise = coins.raise or 0, raises = raises, active = active, wilds = wilds }
  end
end

time, date, GetServerTime = realTime, realDate, realGST
-- the Purse's own share of the third bounty's claim
local purses = T:FaireBountyState().purses or 0
local out = { profile = profile, days = days, active = active, draws = draws, gear = gear, legendary = legendary, epic = epic, purses = purses, qmBoxes = qmBoxes,
  raises = raises, wilds = wilds, wildTokens = wildTokens, held = held, tokensLeft = f.tokens, collector = T:FaireCollectorLevel(), boxesLeft = f.deckBoxes,
  weekly = weekly, weeks = table.concat(weeks, ","), weekTaps = TAPS }
if y1 then out.y1raise, out.y1raises, out.y1active, out.y1wilds = y1.raise, y1.raises, y1.active, y1.wilds end
for _, d in ipairs(F.DECKS) do out["lv_" .. d.key] = T:FaireDeckLevel(d.key) end
for k, v in pairs(tk) do out["t_" .. k] = v end
for k, v in pairs(coins) do out["c_" .. k] = v end
return out
'''


WEEKLIES = ("Faire Regular", "Tireless Tapper", "Adventurer's Week", "Master Artisan")
PLAY_DAYS = {"casual": 5, "regular": 6, "heavy": 7}
V190_WEEKLY = 50000   # every 1.9.0 weekly paid 50,000, and every profile reached its 1.9.0 goal


def run(lua, profile, days, paleo="none", fast=False, seed=None, weekly="Faire Regular"):
    """Plays `days` days on a freshly loaded addon with `weekly` picked each week; returns a dict of totals.
    (1.9.1) paleo: "none" (deck turn-ins only), "redeal" (1.9.0's re-deal, 750 TapCoins each) or "raise" (deck
    levels with Wild Cards); fast leaves out the taps, fighting, orders and expeditions; seed gives the deck its
    own seed. weeks: each finished week (reset to reset) as (tiers reached, weekly TapCoins, weekly tickets)."""
    r = lua.execute("return function(...) " + SIM + " end")(profile, days, paleo, fast, seed, weekly)
    out = {k: r[k] for k in r.keys()}
    out["weeks"] = [tuple(int(x) for x in w.split(":")) for w in (out.get("weeks") or "").split(",") if w]
    return out


def week_coins(res):
    """A week's TapCoins for the profile: the other sources a play day times its play days, plus the weekly
    quest's average over finished weeks; and the same week as 1.9.0 paid it (its weekly 50,000)."""
    p = per_day(res)
    other = sum(v for k, v in p.items() if k.startswith("c_") and k != "c_weekly")
    if res["profile"] == "heavy":
        other_week = other * 7
    else:
        other_week = other * PLAY_DAYS[res["profile"]]
    wk = res["weeks"]
    weekly = sum(w[1] for w in wk) / len(wk) if wk else 0
    return other_week + weekly, other_week + V190_WEEKLY


def per_day(res):
    """Per active day for the casual profile (it rests two days a week), per day for heavy."""
    d = res["active"] if res["profile"] != "heavy" else res["days"]
    out = {}
    for k, v in res.items():
        if isinstance(v, (int, float)) and k not in ("days", "active"):
            out[k] = v / d
    return out


def summary(res):
    p = per_day(res)
    tix = {k[2:]: v for k, v in p.items() if k.startswith("t_")}
    cn = {k[2:]: v for k, v in p.items() if k.startswith("c_")}
    lines = ["%s: %d days (%d active)" % (res["profile"], res["days"], res["active"])
             + (", %d Quartermaster Deck Boxes" % res["qmBoxes"] if res.get("qmBoxes") else ""),
             "  tickets a day: " + ", ".join("%s %.1f" % kv for kv in sorted(tix.items())) + "  (spent on draws: %.1f)" % -tix.get("draws", 0),
             "  draws a day: %.2f (Legendary 1 in %.0f, Epic or better 1 in %.1f), gear from draws %.2f a day" % (
                 p["draws"], res["draws"] / max(1, res["legendary"]), res["draws"] / max(1, res["epic"]), p["gear"]),
             "  TapCoins a day: " + ", ".join("%s %.0f" % kv for kv in sorted(cn.items())) + "  total %.0f" % sum(cn.values())]
    return "\n".join(lines)


def _levels_one(args):
    profile, paleo, days, seed = args
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import test_harness as H
    lua = H.load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    return (profile, paleo, seed, run(lua, profile, days, paleo, True, seed))


def levels(days=730, seeds=(1, 2, 3)):
    """(1.9.1) Professor Paleo's raises against 1.9.0's re-deals, through the real code for `days` days (fast:
    no taps or expeditions), casual and heavy, each seed. Prints the TapCoins a day from Paleo in year 1 and
    year 2 (per playing day for casual), raises a year, Wild Cards, levels and Collector Level."""
    from multiprocessing import Pool
    jobs = [(p, m, days, sd) for p in ("casual", "heavy") for m in ("redeal", "raise") for sd in seeds]
    with Pool(min(len(jobs), os.cpu_count() or 2)) as pool:
        res = pool.map(_levels_one, jobs)
    out = {}
    for profile, paleo, seed, r in res:
        if r.get("y1active") is None:   # (a run shorter than a year: all of it is year 1)
            r["y1active"], r["y1raise"], r["y1raises"] = r["active"], r.get("c_raise", 0), r["raises"]
        y1d = r["y1active"] if profile == "casual" else min(days, 365)
        y2d = (r["active"] - r["y1active"]) if profile == "casual" else days - 365
        y1c, tot = r["y1raise"], r.get("c_raise", 0)
        row = {"y1_day": y1c / max(1, y1d), "y2_day": (tot - y1c) / max(1, y2d), "y1_raises": r.get("y1raises", 0),
               "y2_raises": r["raises"] - r.get("y1raises", 0), "wilds": r["wilds"], "wildTokens": r["wildTokens"],
               "held": r["held"], "collector": r["collector"], "tokens": r["tokensLeft"],
               "levels": [r["lv_" + k] for k in ("beasts", "elementals", "portals", "warlords")]}
        out.setdefault((profile, paleo), []).append(row)
        print("%-6s %-6s seed %d: Paleo TapCoins a %s day %.0f (year 1) %.0f (year 2), raises %d + %d, Wild Cards %d (%s tokens), unpaid TapCoins %d, levels %s, Collector %d, tokens left %d" % (
            profile, paleo, seed, "playing" if profile == "casual" else "", row["y1_day"], row["y2_day"], row["y1_raises"], row["y2_raises"],
            row["wilds"], "{:,}".format(row["wildTokens"]), row["held"], row["levels"], row["collector"], row["tokens"]))
    for profile in ("casual", "heavy"):
        a, b = out.get((profile, "redeal"), []), out.get((profile, "raise"), [])
        if a and b:
            ma = sum(x["y2_day"] for x in a) / len(a)
            mb = sum(x["y2_day"] for x in b) / len(b)
            print("%s year 2: re-deals %.0f, raises %.0f TapCoins a day: %+.0f" % (profile, ma, mb, mb - ma))
    return out


def weekly_line(res):
    tiers = sorted(set(w[0] for w in res["weeks"]))
    now, old = week_coins(res)
    return "  %-18s %-8s tier %s in %d finished weeks, weekly %6.0f a week; week in all %6.0f (1.9.0: %6.0f, %+.0f%%)" % (
        res["weekly"], res["profile"], "/".join(str(t) for t in tiers) or "-", len(res["weeks"]),
        sum(w[1] for w in res["weeks"]) / max(1, len(res["weeks"])), now, old, 100 * (now / old - 1))


def main():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import test_harness as H
    if len(sys.argv) > 1 and sys.argv[1] == "--levels":
        days = int(sys.argv[2]) if len(sys.argv) > 2 else 730
        seeds = tuple(int(x) for x in sys.argv[3].split(",")) if len(sys.argv) > 3 else (1, 2, 3)
        levels(days, seeds)
        return
    days = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 56
    for profile in ("casual", "regular", "heavy"):
        lua = H.load_addon()
        lua.execute("math.randomseed(12345)")
        res = run(lua, profile, days)
        print(summary(res))
        print(weekly_line(res))
    # (1.9.1) every weekly the sim can play, for every profile: the tier each reaches and the week's TapCoins
    print("each weekly (%d days):" % min(days, 22))
    for weekly in WEEKLIES[1:]:
        for profile in ("casual", "regular", "heavy"):
            lua = H.load_addon()
            lua.execute("math.randomseed(12345)")
            print(weekly_line(run(lua, profile, min(days, 22), weekly)))


if __name__ == "__main__":
    main()
