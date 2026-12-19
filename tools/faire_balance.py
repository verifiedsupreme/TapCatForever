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
Gold and gear included); in TapCoins alone the prize table pays about 11 a draw, plus deck turn-ins.
(1.9.1) The weekly quest has three tiers, each claimed the evening it is reached: Faire Regular on 4 / 6 / 7 Purses
pays 30,000 / 50,000 / 70,000 TapCoins and 25 / 50 / 100 tickets in all. A third profile, regular, plays 6 days a
week (about 2.5 hours of fighting and 10,000 taps a day) and reaches tier 2, 1.9.0's 50,000; casual (5 days) reaches
tier 1 and heavy (7 days) tier 3. Measured (8 weeks): casual about 7,200 a playing day (36,000 a week, 1.9.0 about
56,000), regular about 9,760 (58,600 a week, as 1.9.0 paid it), heavy about 13,000 a day (91,000 a week, 1.9.0 about
71,000: 28% more), heavy draws about 14.1 a day.
Heavy with every weekly source (three Commissions, the Quartermaster's Deck Box) is about 13.5 draws a
day, about 1.4 times casual; the design's 12.3 counted 6 Commission tickets a day and no Quartermaster box.
"""
import os, sys

SIM = r'''
local profile, days = ...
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
local heavy = profile == "heavy"
-- (1.9.1) regular: a casual player who plays 6 days a week, taps 10,000 a day and fights about 2.5 hours a day
local regular = profile == "regular"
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
  T:EnsureQuests()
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
    -- (1.9.0) taps along while playing (casual about 5,000 a day, heavy about 15,000) and solo expeditions:
    -- casual one Scarlet Monastery trip a day, heavy both slots on Blackrock Depths twice a day
    tapping(heavy and 15000 or regular and 10000 or 5000)
    if heavy then
      for _ = 1, 2 do expedition("brd", 1); expedition("brd", 2) end
    else
      expedition("sm", 1)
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
    -- Tuesday 15:00 UTC): Faire Regular, the one every player can do, filled by four of the week's Purses
    T:EnsureQuests()
    if not db.quests.weekly[1] then T:PickWeekly("Faire Regular") end
    for i, q in ipairs(db.quests.daily) do
      finish(q)
      book(i < 3 and "bounties" or "bounty3", function() T:ClaimQuest(q) end)
    end
    -- (1.9.1) each tier of the weekly is claimed the evening it is reached (4, 6 and 7 Purses)
    local w = db.quests.weekly[1]
    if w and not w.claimed and T:QuestProgress(w) >= w.goal then book("weekly", function() T:ClaimQuest(w) end) end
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
  end
end

time, date, GetServerTime = realTime, realDate, realGST
-- the Purse's own share of the third bounty's claim
local purses = T:FaireBountyState().purses or 0
local out = { profile = profile, days = days, active = active, draws = draws, gear = gear, legendary = legendary, epic = epic, purses = purses, qmBoxes = qmBoxes }
for k, v in pairs(tk) do out["t_" .. k] = v end
for k, v in pairs(coins) do out["c_" .. k] = v end
return out
'''


def run(lua, profile, days):
    """Plays `days` days on a freshly loaded addon; returns a dict of totals."""
    r = lua.execute("return function(...) " + SIM + " end")(profile, days)
    return {k: r[k] for k in r.keys()}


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


def main():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import test_harness as H
    days = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 56
    for profile in ("casual", "regular", "heavy"):
        lua = H.load_addon()
        lua.execute("math.randomseed(12345)")
        print(summary(run(lua, profile, days)))


if __name__ == "__main__":
    main()
