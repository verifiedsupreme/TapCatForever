# 1.9.1 Fishing (Fishing.lua, the dock in UI_Professions.lua): auto fishing (your cat, every minute, also
# offline, resting while you fish by hand), Pip the Fishing Buddy (hours of income and fish, kept through a
# sale), pay in seconds of income, the hand mini-game (Perfect, streaks, big ones, Angler's Finds), the Bag
# price, old saves, Riggle's Fishing Contest, the test boosts and the dock page.
# Four parts: auto, hand, saves, contest (and the page). notes/1.9.1/fishing.md has the design.

SETUP = r'''
  T = TapCatForever
  fails = {}
  function ck(c, m) if not c then fails[#fails + 1] = m end end
  T.db.ui.chat = true
  ps = T:ProfState()
  ps.lifetime, ps.runEarned = 1e17, 1e17          -- Fishing learned
  ps.ops.mining[1].n, ps.ops.mining[4].n = 100, 20   -- some income
  INC = T:GatherIncome()
  MULT = T:FishGoldMult()
  function near(a, b) return math.abs(a - b) <= math.max(1e-6, math.abs(b) * 1e-9) end
  -- (1.9.1) what was a chat line is a notice (Notices.lua): every one is in _notes, the ones on screen in _shown
  function chatSince(n, pat)
    local out = {}
    for i = n + 1, #_notes do if not pat or tostring(_notes[i]):find(pat, 1, true) then out[#out + 1] = _notes[i] end end
    return out
  end
  function shownSince(n, pat)
    local out = {}
    for i = n + 1, #_shown do if not pat or tostring(_shown[i]):find(pat, 1, true) then out[#out + 1] = _shown[i] end end
    return out
  end
  -- (1.9.1) the Fishing row of the welcome back card (WelcomeBack.lua), as the card writes it
  function fishRow()
    local r = T.db.away and T.db.away.rows and T.db.away.rows.autofish
    return r and T.AwayRowText(r), r
  end
  -- rare and junk odds off, for exact pay
  function quiet()
    local o = T.FISH_ODDS
    local keep = { o.pinchy, o.treasure, o.find, o.buddyPinchy, o.buddyTreasure, T.FISH_JUNK.hand, T.FISH_JUNK.auto, T.FISH_BIG_CHANCE }
    o.pinchy, o.treasure, o.find, o.buddyPinchy, o.buddyTreasure, T.FISH_JUNK.hand, T.FISH_JUNK.auto, T.FISH_BIG_CHANCE = 0, 0, 0, 0, 0, 0, 0, 0
    return function()
      o.pinchy, o.treasure, o.find, o.buddyPinchy, o.buddyTreasure, T.FISH_JUNK.hand, T.FISH_JUNK.auto, T.FISH_BIG_CHANCE = unpack(keep)
    end
  end
'''

AUTO = r'''
  local f = T:FishState()
  ck(INC > 1000 and T:FishIncome() == INC, "the test cat has an income: " .. INC)
  ck(f.v191 and T:FishAutoChosen() and T:FishAutoOn() and f.buddy == 0, "auto fishing is on from the start, no Pip yet")
  local restore = quiet()
  -- ten minutes away: ten catches by your cat, each 15% of its reel-in pay in seconds of income
  local g0, n0, c0, st0 = ps.gold, (T.db.stats.fishAuto or 0), #_notes, T.db.stats.fishCaught or 0
  T.db.away = nil
  T.FishAdvance(T, 600, true)
  local got = ps.gold - g0
  local lo, hi = 10 * 0.15 * 8 * INC * MULT, 10 * 0.15 * 10 * INC * MULT
  ck(got >= lo * 0.999 and got <= hi * 1.001, string.format("10 auto catches at the Pond pay 15%% of 8 to 10 seconds each: %.4g (%.4g to %.4g)", got, lo, hi))
  ck(T.db.stats.fishAuto == n0 + 10 and (T.db.stats.fishCaught or 0) == st0, "auto catches count as fishAuto, never as fish reeled in by hand")
  -- (1.9.1) the window closed: on the welcome back card's Fishing row, no notice and nothing in chat
  local row = fishRow()
  ck(row and row:find("Your cat caught 10 fish", 1, true) and row:find("Trade Gold", 1, true), "on the welcome back card after being away: " .. tostring(row))
  ck(#chatSince(c0, "While you were away") == 0 and #chatSince(c0, "caught") == 0, "no notice for it: " .. tostring(_notes[#_notes]))
  ck(not tostring(row):find("!", 1, true), "no exclamation marks")
  local t = T:FishAutoTally()
  ck(t.n == 10 and near(t.gold, got), "today's tally: 10 fish and their Trade Gold")
  -- Pip at level 5 beside the cat: 30 seconds a catch, the same pay
  f.buddy = 5; f.bp = 0; f.ap = 0
  c0 = #_notes
  T.db.away = nil
  T.FishAdvance(T, 600, true)
  row = fishRow()
  ck(row and row:find("Your cat and Pip caught 30 fish", 1, true) and #chatSince(c0, "caught") == 0, "your cat and Pip: " .. tostring(row))
  ck(T:FishAutoTally().n == 40, "the tally counts both")
  -- with the window open the card can't take it: one notice on screen instead (Pip only)
  T:SetFishAuto(false)
  T:ToggleWindow()
  local s0 = #_shown
  c0 = #_notes
  T.db.away = nil
  T.FishAdvance(T, 600, true)
  local wline = shownSince(s0, "While you were away")
  ck(#wline == 1 and wline[1]:find("Pip caught 20 fish", 1, true) and #chatSince(c0, "While you were away") == 1 and not fishRow(),
    "the window open: one notice: " .. tostring(wline[1]))
  T:ToggleWindow()
  T:SetFishAuto(true)
  f.bp, f.ap = 0, 0
  -- a cat you aren't playing fishes quietly
  c0 = #_notes
  T.db.away = nil
  T.tradeQuiet = true; T.FishAdvance(T, 600, true); T.tradeQuiet = nil
  ck(#_notes == c0 and not fishRow(), "no lines for a cat you aren't playing")
  -- turned off: only Pip fishes
  T:SetFishAuto(false)
  ck(not T:FishAutoOn() and f.auto == false, "auto fishing can be turned off")
  local a0 = T:FishAutoTally().n
  T.FishAdvance(T, 600, true)
  ck(T:FishAutoTally().n == a0 + 20, "with auto fishing off only Pip fishes: " .. (T:FishAutoTally().n - a0))
  T:SetFishAuto(true)
  -- online: casting by hand rests auto fishing until 30 seconds after the last cast; Pip goes on
  f.ap, f.bp = 0, 0
  T:FishCast()
  ck(T:FishHandPaused() and not T:FishAutoOn(), "a cast rests auto fishing")
  T.FishAdvance(T, 10, false)
  ck(f.ap == 0 and f.bp == 10, "resting: the cat's line waits, Pip's goes on")
  T.fishRun.state = "result"
  for _ = 1, 29 do T.FishAdvance(T, 1, false) end
  ck(T:FishHandPaused(), "still resting 29 seconds after the cast")
  T.FishAdvance(T, 1.5, false)
  ck(not T:FishHandPaused() and T:FishAutoOn(), "back on 30 seconds after the last cast")
  T:FishCast(); ck(T:FishHandPaused(), "resting again")
  T:FishLeaveDock()
  ck(not T:FishHandPaused() and T.fishRun.state == nil, "leaving the dock: auto fishing back on, the cast pulled in")
  -- the switch turns it back on from a rest
  T:FishCast(); T:SetFishAuto(true)
  ck(T:FishAutoOn(), "the switch turns auto fishing back on")
  -- switched on with the line still in the water: it stays on (the ticker doesn't undo the click); the bite
  -- is set late so the 2 seconds below always find the bobber waiting (a bite comes 1.5 to 4 seconds in)
  T.fishRun.biteAt = 99
  f.ap = 0
  T.FishAdvance(T, 1, false); T.FishAdvance(T, 1, false)
  ck(T:FishAutoOn() and T.fishRun.state == "waiting" and f.ap == 2, "switched on during a cast, it stays on and fishes")
  T:FishLeaveDock(); T:FishCast()
  ck(not T:FishAutoOn(), "the next cast rests it again")
  T:FishLeaveDock()
  -- coming back (1.9.1): no lines; the card's Fishing row says what was caught, with the Trade Gold keyed so
  -- the Professions row (every cat's Trade Gold, worked out from a snapshot) doesn't count it again
  ps.last = T.ProfNow() - 600
  c0 = #_notes
  T.db.away = nil
  T:ProfessionsTick(true, 0)
  line = chatSince(c0, "While you were away")
  row = fishRow()
  ck(#line == 0 and row and row:find("caught", 1, true) and row:find("Trade Gold", 1, true), "on the card, not in lines: " .. tostring(row) .. " | " .. table.concat(line, " | "))
  -- auto catches: no Angler's Finds, no contest fish, a quarter of the skill-ups
  restore()
  local finds0 = (ps.mats.deviate or 0) + (ps.mats.wintersquid or 0) + (ps.mats.ironjaw or 0) + (ps.mats.crafty or 0) + (ps.mats.tastyfish or 0)
  local base = T.ProfSkillUp
  local calls = 0
  T.ProfSkillUp = function(self, ...) calls = calls + 1 end
  for _ = 1, 2000 do T:CatchFish("auto", {}) end
  T.ProfSkillUp = base
  local finds1 = (ps.mats.deviate or 0) + (ps.mats.wintersquid or 0) + (ps.mats.ironjaw or 0) + (ps.mats.crafty or 0) + (ps.mats.tastyfish or 0)
  ck(finds1 == finds0, "auto fishing never brings a hand-only catch")
  ck(calls > 380 and calls < 620, "auto catches roll a skill-up a quarter of the time: " .. calls)
  -- (int-191) a day away with Pip at his best and the Jar nearly full: the whole Fishing row fits the card's
  -- five lines, its last part (the TapCoins of the full Jar, said on no other row) included
  local keepBuddy, keepOdds = f.buddy, T.FISH_ODDS.buddyTreasure
  f.buddy, f.ap, f.bp = #T.BUDDY_LEVELS, 0, 0
  T.FISH_ODDS.buddyTreasure = 0.005   -- (a few more bottles than usual, so the day surely finds some)
  T:FaireJar(); T:FaireState().jar.n = T.FAIRE.JAR_CAP - 3
  T.db.away = nil
  T.FishAdvance(T, 86400, true)
  local _, frow = fishRow()
  local det = frow and T.AwayRowDetail(frow) or ""
  local plainDet = det:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):gsub("|T.-|t", " ")
  ck(plainDet:find("3 Prize Tickets for your Ticket Jar and ", 1, true) and plainDet:find(" TapCoins from your full Ticket Jar.$"),
    "a day away, Jar nearly full: the tickets, then the Jar's TapCoins last: " .. plainDet)
  ck(T.AWAY_MAX_LINES == 5 and T.AwayDetailLines(det) <= T.AWAY_MAX_LINES and #plainDet <= T.AWAY_MAX_LINES * 50,
    "the full row fits five lines of the card (about 55 letters a line): " .. #plainDet .. " letters")
  f.buddy, f.ap, f.bp = keepBuddy, 0, 0
  T.FISH_ODDS.buddyTreasure = keepOdds
  T:FaireState().jar.n = 0
  T.db.away = nil
  -- Pip's price: hours of income and fish
  f.buddy, f.bestInc = 0, nil
  local nx = T:BuddyNext()
  ck(nx.level == 1 and nx.fish == "smallfish" and nx.n == 20 and near(nx.gold, 120 * T:FishFullIncome()), "Pip level 1: 2 minutes of income and 20 smallfish")
  ps.mats.smallfish = 5; ps.gold = nx.gold * 2
  ck(not T:BuyBuddy() and f.buddy == 0, "no Pip without the fish")
  ps.mats.smallfish = 25
  local gold0 = ps.gold
  ck(T:BuyBuddy() and f.buddy == 1 and ps.mats.smallfish == 5 and near(ps.gold, gold0 - nx.gold), "Pip hired: the gold and 20 smallfish spent")
  local L = T.BUDDY_LEVELS
  ck(L[1].every == 120 and L[2].every == 90 and L[3].every == 60 and L[4].every == 45 and L[5].every == 30, "Pip's speeds")
  ck(L[2].secs == 900 and L[3].secs == 3600 and L[4].secs == 10800 and L[5].secs == 28800, "Pip's prices in seconds of income")
  -- never cheaper than half the best income since learning Fishing
  f.bestInc = T:FishFullIncome() * 10
  ck(near(T:BuddyNext().gold, 900 * T:FishFullIncome() * 5), "after a big drop in income Pip's price stays at half the best")
  f.bestInc = nil
  -- a sale keeps Pip; only his next catch starts over
  f.buddy, f.bp = 4, 33
  ck(T:PrestigeTrade(), "the business sells")
  local f2 = T:FishState()
  ck(f2.buddy == 4 and f2.bp == 0, "Pip keeps his level through a sale")
  ps.runEarned = 1e17
  ck(T:ProfUnlocked("fishing"), "Fishing open again for the next parts")
'''

HAND = r'''
  local f = T:FishState()
  f.buddy, f.spot = 0, 1
  ps.ops.mining[1].n = 100
  INC = T:GatherIncome(); MULT = T:FishGoldMult()
  local restore = quiet()
  -- the timing
  for _ = 1, 50 do
    T.fishRun = nil; T:FishCast()
    local b = T.fishRun.biteAt
    ck(b >= 1.5 and b <= 4, "bites come after 1.5 to 4 seconds: " .. b)
  end
  T.fishRun = nil; T:FishCast(); T.fishRun.big = false
  T.fishRun.t = T.fishRun.biteAt; T:FishUpdate(0.01)
  ck(T.fishRun.state == "bite", "the splash")
  T:FishUpdate(1.25)
  ck(T.fishRun.state == "result" and T.fishRun.kind == "miss", "1.2 seconds to reel in")
  -- a Perfect reel pays 1.5 times, a plain one 1 time; the streak adds 3% a catch
  local function cast(biteT)
    T:FishCast(); T.fishRun.big = false; T.fishRun.state = "bite"; T.fishRun.biteT = biteT or 0.8
    local g0 = ps.gold
    T:FishReel()
    return ps.gold - g0, T.fishRun
  end
  T.fishStreak = 0
  local g, run = cast(0.3)
  local secs = T.FISH_PAY[run.key]
  ck(run.perfect and near(g, secs * 1.5 * INC * MULT), "Perfect: 1.5 times the pay: " .. g)
  g, run = cast(0.8)
  secs = T.FISH_PAY[run.key]
  ck(not run.perfect and near(g, secs * 1.03 * INC * MULT), "the second in a row: +3%: " .. g / (secs * INC * MULT))
  for _ = 1, 15 do cast(0.8) end
  g, run = cast(0.8)
  ck(near(g, T.FISH_PAY[run.key] * 1.30 * INC * MULT), "the streak stops at +30%")
  ck(T:FishStreak() >= 18 and (T.db.stats.fishBestStreak or 0) >= 18, "the best streak is kept")
  -- too soon ends it; so does a fish that gets away; 30 seconds without a cast too
  T:FishCast(); T:FishReel()
  ck(T.fishRun.kind == "miss" and T:FishStreak() == 0, "too soon ends the streak")
  cast(); cast()
  T:FishCast(); T.fishRun.big = false; T.fishRun.state = "bite"; T.fishRun.biteT = 0; T:FishUpdate(1.3)
  ck(T:FishStreak() == 0, "a fish that gets away ends the streak")
  cast(); cast()
  for _ = 1, 31 do T:FishUpdate(1) end
  ck(T:FishStreak() == 0, "30 seconds idle ends the streak")
  -- a big one: three clicks in 1.5 seconds for 5 times the spot's better fish; if it gets away the streak stays
  cast(); cast()
  local s0 = T:FishStreak()
  T.fishNextBig = true; T:FishCast(); T.fishRun.state = "bite"; T.fishRun.biteT = 0
  local gb = ps.gold
  T:FishReel(); T:FishReel()
  ck(T.fishRun.state == "bite" and ps.gold == gb, "two clicks: still on the line")
  T:FishReel()
  local bonus = math.min(0.3, 0.03 * s0)
  ck(T.fishRun.big and T.fishRun.key == "longjaw" and near(ps.gold - gb, 10 * 5 * (1 + bonus) * INC * MULT), "a big one: 5 times the better fish: " .. (ps.gold - gb) / (10 * INC * MULT))
  local s1 = T:FishStreak()
  T.fishNextBig = true; T:FishCast(); T.fishRun.state = "bite"; T.fishRun.biteT = 0; T:FishReel()
  T:FishUpdate(1.6)
  ck(T.fishRun.kind == "escape" and T:FishStreak() == s1, "the big one got away, the streak stays")
  -- real time decides, not the 4-a-second ticker: a reel 0.5 seconds into the splash is not Perfect even when
  -- the ticker has only counted 0.25; a slow ticker never stretches the splash; the wait is real time too
  local function bite()
    T.fishRun = nil; T:FishCast(); T.fishRun.big = false; T.fishRun.biteAt = 0
    T:FishUpdate(0.25)
    return T.fishRun
  end
  local r = bite()
  ck(r.state == "bite" and r.biteStamp == _clock, "the splash is stamped with the clock")
  _clock = _clock + 0.3
  T:FishReel()
  ck(r.state == "result" and r.perfect, "0.3 seconds in: Perfect")
  r = bite()
  _clock = _clock + 0.25; T:FishUpdate(0.25); _clock = _clock + 0.25
  ck(r.biteT == 0.25 and T:FishBiteAge(r) == 0.5, "the ticker counted 0.25, the clock 0.5")
  T:FishReel()
  ck(r.state == "result" and r.kind ~= "miss" and not r.perfect, "0.5 seconds in: a catch, not Perfect")
  r = bite()
  _clock = _clock + 1.3
  T:FishReel()
  ck(r.kind == "miss" and T:FishStreak() == 0, "1.3 seconds in, even before the ticker noticed: it got away")
  T.fishRun = nil; T:FishCast(); T.fishRun.biteAt = 3
  _clock = _clock + 0.05; T:FishUpdate(0.25)
  ck(math.abs(T.fishRun.t - 0.05) < 1e-9 and T.fishRun.state == "waiting", "the wait counts real time: " .. T.fishRun.t)
  T.fishRun = nil
  -- bait: a big one and a contest Tastyfish don't use it
  f.baits = { worm = 3 }
  T.fishNextBig = true; T:FishCast(); T.fishRun.state = "bite"; T.fishRun.biteT = 0
  T:FishReel(); T:FishReel(); T:FishReel()
  ck(T.fishRun.big and f.baits.worm == 3, "a big one keeps the bait")
  local share = T.FISH_CONTEST.share
  T.FISH_CONTEST.share = 1
  T.db.fishContest = nil
  local _, kind = T:CatchFish(false)
  ck(kind == "contest" and f.baits.worm == 3, "a contest Tastyfish keeps the bait")
  T.FISH_CONTEST.share = 0
  T:CatchFish(false)
  T.FISH_CONTEST.share = share
  ck(f.baits.worm == 2, "a plain cast uses one")
  f.baits = nil
  T.db.fishContest = nil
  -- a bottle you reel in past the 2 a day goes to the Jar, and once the Jar is full it pays nothing more;
  -- auto fishing's still pay 20 TapCoins like every idle reward
  local fs = T:FaireState(); fs.bottles.day = T.FaireServerDay(); fs.bottles.n = 2
  T:FaireJar(); fs.jar.n = 30
  local coins0 = T.db.coins or 0
  local bg, bc, btext = T:FairePouch("bottle", "Message in a Bottle", false, true)
  ck(bg == 0 and bc == 0 and (T.db.coins or 0) == coins0 and btext:find("full", 1, true), "a hand bottle past the 2 a day, Jar full: nothing (" .. btext .. ")")
  bg, bc = T:FairePouch("buddy", "Message in a Bottle", false, true)
  ck(bg == 0 and bc == 20, "an auto bottle, Jar full: 20 TapCoins")
  fs.jar.n = 0
  for _ = 1, 300 do T.fishRun = nil; T:FishCast() end
  T.fishRun = nil
  -- hand catches count for Catch of the Day; Perfect rolls skill twice
  local base = T.ProfSkillUp
  local calls = 0
  T.ProfSkillUp = function(self, ...) calls = calls + 1 end
  local c0 = T.db.stats.fishCaught or 0
  for _ = 1, 10 do cast(0.2) end
  for _ = 1, 10 do cast(0.9) end
  T.ProfSkillUp = base
  ck(calls == 30, "Perfect rolls a skill-up twice, a plain catch once: " .. calls)
  ck((T.db.stats.fishCaught or 0) == c0 + 20, "every hand catch counts for Catch of the Day")
  restore()
  -- the odds: junk 4% by hand, 8% auto; Pinchy 1 in 400 by hand (an hour finds about as many as in 1.9.0),
  -- bottles 1 in 90; auto and Pip 1 in 3,000 and 1 in 1,000 (the cat and Pip at level 5 find what 1.9.0's
  -- buddy at level 5 did); Angler's Finds 1 in 150
  ck(T.FISH_JUNK.hand == 0.04 and T.FISH_JUNK.auto == 0.08, "junk")
  ck(T.FISH_ODDS.pinchy == 0.0025 and T.FISH_ODDS.treasure == 0.011 and math.abs(T.FISH_ODDS.find - 1 / 150) < 1e-12, "hand odds")
  ck(math.abs(T.FISH_ODDS.buddyPinchy - 1 / 3000) < 1e-12 and T.FISH_ODDS.buddyTreasure == 0.001, "auto and Pip odds")
  ck(math.abs(4320 * T.FISH_ODDS.buddyPinchy - 2880 * 0.0005) < 1e-9 and math.abs(4320 * T.FISH_ODDS.buddyTreasure - 2880 * 0.0015) < 1e-9,
    "the cat and Pip at level 5 find as many a day as 1.9.0's buddy at level 5")
  -- Angler's Finds by spot; the first Old Ironjaw and Old Crafty go on the dock post
  local o = T.FISH_ODDS
  local op, ot, of = o.pinchy, o.treasure, o.find
  o.pinchy, o.treasure, o.find = 0, 0, 1
  local seen = {}
  f.spot = 1
  for _ = 1, 200 do local _, kind, key = T:CatchFish(false); seen[key] = (seen[key] or 0) + 1; ck(kind == "find", "a find") end
  ck(seen.deviate == 200, "Goldshire Pond: only Deviate Fish")
  ps.skill.fishing = 300; f.spot = 5; seen = {}
  c0 = #_notes
  for _ = 1, 600 do local _, _, key = T:CatchFish(false); seen[key] = (seen[key] or 0) + 1 end
  ck(seen.deviate and seen.wintersquid and seen.ironjaw and seen.crafty, "Azshara: all four")
  ck(seen.deviate > seen.wintersquid and seen.wintersquid > seen.crafty, "Deviate Fish most often, Old Crafty least")
  ck(f.trophies and f.trophies.ironjaw and f.trophies.crafty and #chatSince(c0, "mounts it on the dock post") == 2, "two trophies, one line each")
  ck(ps.mats.ironjaw >= 2 and ps.mats.crafty >= 2, "the trophy fish are in the Bag too")
  for _ = 1, 50 do local _, _, key = T:CatchFish("auto", {}); ck(not T.FISH_HAND_ONLY[key or ""], "no finds for auto fishing") end
  o.pinchy, o.treasure, o.find = op, ot, of
  -- the FC-5000: two of each trophy fish and 400 Stonescale Eel, Fishing 300
  local rec
  for _, r in ipairs(T.RECIPES.fishing) do if r.item == "craft_fc5000" then rec = r end end
  ck(rec and rec.mats.ironjaw == 2 and rec.mats.crafty == 2 and rec.mats.eel == 400 and rec.skill == 300 and T.ITEMS.craft_fc5000, "Nat Pagle's Extreme Angler FC-5000")
  ck(T.ITEMS.craft_fc5000.art == "wpn_fishpole" and T.ITEMS.fish_hat.art == "head_featcap", "the two cosmetics draw with existing art")
  -- the new dishes
  local dd, sq = T.COOK_BY_KEY.d_deviate, T.COOK_BY_KEY.d_squid
  ck(dd and dd[5] == 85 and dd[6] == "fishing" and dd[7] == 0.5 and dd[8] == 60, "Savory Deviate Delight: Cooking 85, rare catches +50% for an hour")
  ck(sq and sq[5] == 240 and sq[6] == "dmg" and sq[7] == 0.12 and sq[8] == 60, "Grilled Squid: Cooking 240, Adventure damage +12% for an hour")
  ck(T.COOK_BY_KEY.d_stew.teach == 75 and T.COOK_BY_KEY.d_egg.teach == 120 and T.COOK_BY_KEY.d_omelet.teach == 225 and T.COOK_BY_KEY.d_salmon.teach == 250,
    "the neighbouring dishes teach as before")
  -- the Bag price: 5% of the reel-in pay at the income when the fish was caught; the fixed value stays for the
  -- things priced from it, and for fish that came before 1.9.1 or from anything else
  ck(T.MAT_BY_KEY.whitescale.value == 7e6 and T.MAT_BY_KEY.smallfish.value == 2e3, "the fixed values are unchanged")
  ck(T:MatSaleValue("copper", 3) == 3 * T.MAT_BY_KEY.copper.value, "anything else sells at its value")
  ps.matBank = nil
  -- (a business big enough that 0.85 seconds of income is more than a Whitescale's fixed 7 million, as it is
  -- long before Fishing opens; a price never goes under the fixed value)
  local keepOps = {}
  for i, op in ipairs(ps.ops.mining) do keepOps[i] = op.n; op.n = 200 end
  local INC = T:GatherIncome()
  ck(17 * 0.05 * INC > 7e6, "a big business: " .. INC)
  ps.mats.whitescale = 100   -- from 1.9.0: no price yet
  ck(T:MatSaleValue("whitescale", 1) == 7e6, "an old Whitescale sells at its 1.9.0 value, no windfall")
  ps.skill.fishing = 300; f.spot = 5
  local restore2 = quiet()
  for _ = 1, 10 do T:CatchFish(false, nil, { big = true }) end   -- (a big one is always the spot's best fish)
  restore2()
  ck(ps.mats.whitescale == 110 and ps.matBank.whitescale.n == 10, "ten caught now have a price")
  ck(near(T:MatSaleValue("whitescale", 1), 17 * 0.05 * INC), "a Whitescale caught now sells for 0.85 seconds of income")
  -- the income grows tenfold: the fish keep the price they were caught at, so keeping them never pays more
  for _, op in ipairs(ps.ops.mining) do op.n = 2000 end
  local inc2 = T:GatherIncome()
  ck(inc2 > INC * 2, "the income grew")
  ck(near(T:MatSaleValue("whitescale", 10), 10 * 17 * 0.05 * INC), "kept fish sell at the price they were caught at")
  local g0 = ps.gold
  T:SellMat("whitescale", 10)
  ck(near(ps.gold - g0, 10 * 17 * 0.05 * INC * MULT), "selling 10 from the dock (the priced ones first)")
  ck(ps.matBank.whitescale == nil and ps.mats.whitescale == 100, "the priced ones are sold")
  g0 = ps.gold
  T:SellMatStack("whitescale")
  ck(near(ps.gold - g0, 100 * 7e6 * MULT) and (ps.mats.whitescale or 0) == 0, "the old ones sell at the fixed value")
  -- fish used for something else: the rest keep their average price
  restore2 = quiet()
  for _ = 1, 10 do T:CatchFish(false, nil, { big = true }) end
  restore2()
  ck(near(T:MatSaleValue("whitescale", 1), 17 * 0.05 * inc2), "caught at the new income")
  ps.mats.whitescale = 4
  ck(near(T:MatSaleValue("whitescale", 4), 4 * 17 * 0.05 * inc2) and ps.matBank.whitescale.n == 4, "six used elsewhere, four keep their price")
  for i, op in ipairs(ps.ops.mining) do op.n = keepOps[i] end
  local cap = T:MatStackCap()
  if cap < math.huge then
    ps.bagKeep = ps.bagKeep or {}; ps.bagKeep.eel = nil; ps.matBank.eel = nil
    ps.mats.eel = cap
    T:MatBankAdd("eel", 7 * 1e8, 7)
    ps.mats.eel = cap + 7; g0 = ps.gold
    T:MatBagTrim()
    ck(near(ps.gold - g0, 7 * 1e8 * MULT) and ps.matBank.eel == nil, "the Bag's trim sells the priced fish first: " .. (ps.gold - g0))
  end
  -- a dish takes its fish's price with it (the sous-chef never turns fish into something worth less)
  local ck_ = T:CookState()
  local dish
  for _, r in ipairs(T.COOK_RECIPES or {}) do
    local only = #r[4] == 1 and T.FISH_PAY[r[4][1]]
    if only and not dish then dish = r end
  end
  if not dish then
    for _, r in ipairs(T.COOK_RECIPES or {}) do
      local fishy = false
      for _, k in ipairs(r[4]) do if T.FISH_PAY[k] then fishy = k end end
      if fishy and not dish then dish = r end
    end
  end
  ck(dish ~= nil, "a fish dish to cook")
  if dish then
    ck_.known[dish[1]] = true
    ps.matBank = {}
    local carried = 0
    for _, k in ipairs(dish[4]) do ps.mats[k] = 0 end
    for _, k in ipairs(dish[4]) do
      ps.mats[k] = ps.mats[k] + 1
      if T.FISH_PAY[k] then T:MatBankAdd(k, 5e9, 1); carried = carried + 5e9 end
    end
    ps.mats[dish[1]] = 0
    ck(T:CookKnown(dish[1], true), "cooked " .. dish[1])
    ck(ps.mats[dish[1]] == 1 and near(T:MatSaleValue(dish[1], 1), math.max(carried, T.MAT_BY_KEY[dish[1]].value)), "the dish sells for its fish's price: " .. T:MatSaleValue(dish[1], 1))
    for _, k in ipairs(dish[4]) do ck(ps.matBank[k] == nil, "the fish's price left with it") end
    ps.mats[dish[1]] = 0
  end
  -- no income at all: the floor, never NaN or nothing
  local gi = T.GatherIncome
  T.GatherIncome = function() return 0 end
  ck(T:FishIncome() == T.FISH_INCOME_FLOOR and T:FishPay("smallfish") == 8 * T.FISH_INCOME_FLOOR, "income floor")
  T.GatherIncome = function() return 0 / 0 end
  ck(T:FishIncome() == T.FISH_INCOME_FLOOR, "a broken income counts as the floor")
  T.GatherIncome = gi
'''

SAVES = r'''
  -- a 1.9.0 save: spot, Pip's level and bait kept, auto fishing on
  ps.fish = { spot = 3, buddy = 4, bp = 50, baits = { worm = 12 } }
  local f = T:FishState()
  ck(f.v191 and f.spot == 3 and f.buddy == 4 and f.bp == 50 and f.baits.worm == 12 and T:FishAutoChosen(), "an old save keeps its spot, buddy and bait, and fishes by itself")
  ps.fish = { spot = "x", buddy = 99, bp = -5, auto = "yes" }
  f = T:FishState()
  ck(f.spot == 1 and f.buddy == 5 and f.bp == 0 and f.auto == nil, "a broken save is repaired")
  ps.fish = { spot = 2, buddy = 1, bp = 0, auto = false, v191 = true }
  ck(not T:FishAutoChosen(), "auto fishing turned off stays off")
  ps.fish = nil
  f = T:FishState()
  ck(f.buddy == 0 and f.spot == 1 and T:FishAutoChosen(), "a new cat")
  -- the treats
  local TB = T.TREAT_BY_KEY
  ck(TB.tastyfish and TB.deviate and TB.wintersquid and TB.ironjaw.rare and TB.crafty.rare, "the new catches are treats")
  -- an old 20,000 Whitescale pile sells at its 1.9.0 value (no windfall from a pile caught before 1.9.1)
  ps.mats.whitescale = 20000
  if type(ps.matBank) == "table" then ps.matBank.whitescale = nil end
  ck(T:MatSaleValue("whitescale", 20000) == 20000 * 7e6, "an old pile sells at its fixed value")
  ps.mats.whitescale = 0
  -- material sources
  ck(T:MatSource("tastyfish"):find("Contest", 1, true) and T:MatSource("crafty"):find("Azshara", 1, true), "where the new fish come from")
  -- the test boosts and the day reset
  local keys = {}
  for _, b in ipairs(T.TEST_BOOSTS) do keys[b.key] = b end
  for _, k in ipairs({ "fishhour", "fishpip", "fishskill", "fishcontest", "fishbig", "fishreset" }) do ck(keys[k] and keys[k].group == "Fishing", "boost " .. k) end
  ck(T.TEST_DAY_RESETS.fishing, "the daily reset")
  T.db.ui.testMode = true
  ps.fish = nil
  ck(T:TestBoost("fishpip") and T:FishState().buddy == 1, "boost: Pip to the next level")
  local a0 = T:FishAutoTally().n
  ck(T:TestBoost("fishhour") and T:FishAutoTally().n >= a0 + 60 + 30, "boost: an hour of auto fishing and Pip")
  ck(T:TestBoost("fishbig") and T.fishNextBig, "boost: the next cast is a big one")
  T.fishNextBig = nil
  ck(T:TestBoost("fishreset") and T:FishState().buddy == 0 and T:FishAutoTally().n == 0, "boost: fishing reset")
  T.db.ui.testMode = nil
'''

CONTEST = r'''
  T.db.fishContest = nil
  local sunday = T.FishSunday()
  local c = T:FishContest()
  ck(c.goal == (sunday and 40 or 20) and c.n == 0 and not c.won and c.wins == 0, "today's contest: " .. c.goal)
  -- Speckled Tastyfish: about one hand-caught fish in four while the goal is unmet; never by auto fishing
  local f = T:FishState(); f.spot = 1
  local restore = quiet()
  for _ = 1, 300 do T:CatchFish("auto", {}) end
  ck(T:FishContest().n == 0, "auto fishing never counts")
  local coins0, tickets0, jar0 = T.db.coins, T:FaireTickets(), select(1, T:FaireJar())
  local c0 = #_notes
  local n, tasty = 0, 0
  while not T:FishContest().won and n < 2000 do
    n = n + 1
    local _, kind = T:CatchFish(false)
    if kind == "contest" then tasty = tasty + 1 end
  end
  c = T:FishContest()
  ck(c.won and tasty == c.goal and c.wins == 1, "the goal reached by hand: " .. tasty .. " in " .. n)
  ck(n > c.goal * 2 and n < c.goal * 8, "about one fish in four: " .. n)
  local prize = sunday and T.FISH_CONTEST.sunday or T.FISH_CONTEST
  ck(T.db.coins >= coins0 + prize.coins and T:FaireTickets() == tickets0 + prize.tickets and select(1, T:FaireJar()) == jar0,
    "the prize is paid straight away, not into the Jar")
  ck(T.db.owned.fish_hat, "the first win: the Weather-Beaten Fishing Hat")
  local win = chatSince(c0, "You won")
  ck(#win == 1 and not win[1]:find("!", 1, true), "one plain line: " .. tostring(win[1]))
  -- won today: no more Tastyfish until tomorrow
  local t0 = ps.mats.tastyfish or 0
  for _ = 1, 200 do T:CatchFish(false) end
  ck((ps.mats.tastyfish or 0) == t0, "no more Speckled Tastyfish today")
  ck(not T:FishContestWin(), "one prize a day")
  restore()
  -- the next days (the test tools' New day starts one over): 5 wins the bobber, 15 the title
  T.db.ui.testMode = true
  for d = 2, 15 do
    T:TestNewDay()
    ck(not T:FishContest().won, "a new day, a new contest " .. d)
    T:FishContestWin()
    if d == 5 then ck(T:FishTastyBobber(), "5 wins: the Tastyfish Bobber") end
    if d == 4 then ck(not T:FishTastyBobber(), "no bobber before 5 wins") end
  end
  ck(T:FishContest().wins == 15 and T.db.titles["the Angler"] and (T.db.stats.contestWins or 0) == 15, "15 wins: the title the Angler")
  -- the server's Sunday: the Stranglethorn Fishing Extravaganza
  local sun = T.FishSunday
  T.FishSunday = function() return true end
  T:TestNewDay()
  c = T:FishContest()
  ck(c.goal == 40 and c.coins == 150 and c.tickets == 25 and c.name == "Stranglethorn Fishing Extravaganza", "Sunday: 40 fish, 150 TapCoins, 25 Prize Tickets")
  T.FishSunday = function() return false end
  T:TestNewDay()
  c = T:FishContest()
  ck(c.goal == 20 and c.coins == 60 and c.tickets == 10 and c.name == "Riggle's Fishing Contest", "other days: 20 fish, 60 TapCoins, 10 Prize Tickets")
  T.FishSunday = sun
  T.db.ui.testMode = nil
  -- a day already started never starts over by moving the clock back
  T.db.fishContest.won = true
  local d = T.db.fishContest.d
  T.db.fishContest.d = tostring(tonumber(d) + 1)
  ck(T:FishContest().won, "a day ahead (a moved clock) doesn't start a new contest")
'''

PAGE = r'''
  ps.runEarned = 1e17
  local f = T:FishState(); f.buddy = 2; f.spot = 1
  T.fishRun = nil; T.fishHandLeft = 0
  local first = #_frames + 1
  local page = CreateFrame("Frame")
  local refresh = T.UI.Builders.professions(page, { profSel = "fishing", profView = "main", Refresh = function() end })
  local function step(n) for _ = 1, n do for i = first, #_frames do local fr = _frames[i]; if fr.scripts.OnUpdate and fr.shown then fr.scripts.OnUpdate(fr, 0.2) end end end end
  local function find(kind, text)
    for i = first, #_frames do local fr = _frames[i]; if fr.kind == kind and fr.text == text then return fr end end
  end
  local function shown(text) local fr = find("FontString", text); return fr and fr.shown end
  refresh(); step(2)
  ck(shown("Auto fish: |cff40ff40On|r"), "the switch says On")
  ck(shown("Pip, Seasoned Angler") and shown("Pip, level 2"), "Pip's level over his head (short, clear of your cat) and his name on his row")
  ck(shown("Riggle's Fishing Contest") or shown("Stranglethorn Fishing Extravaganza"), "the contest row")
  local castBtn = find("Button", "Cast")
  ck(castBtn and castBtn.scripts.OnClick, "one big Cast button")
  castBtn.scripts.OnClick(castBtn); step(1)
  ck(castBtn.text == "Reel in" and T.fishRun.state == "waiting", "after a cast it says Reel in")
  refresh(); step(1)
  ck(shown("Auto fish: |cffaaaaaaOff|r"), "casting turns the switch to Off")
  T.fishRun.big = false; T.fishRun.state = "bite"; T.fishRun.biteT = 0.1
  castBtn.scripts.OnClick(castBtn); step(1)
  ck(T.fishRun.state == "result" and T.fishRun.perfect and castBtn.text == "Cast", "a quick reel: Perfect, and the button says Cast again")
  ck(shown("|cffffd100Perfect|r"), "Perfect floats up from the bobber")
  local dockView
  for i = first, #_frames do local fr = _frames[i]; if fr.scripts.OnHide then dockView = dockView or fr end end
  ck(dockView, "the dock knows when you leave it")
  if dockView then dockView.scripts.OnHide(dockView) end
  refresh(); step(1)
  ck(not T:FishHandPaused() and shown("Auto fish: |cff40ff40On|r"), "leaving the dock: On again")
  local catch = 0
  for i = first, #_frames do local fr = _frames[i]; if fr.kind == "Button" and fr.key and T.FISH_PAY[fr.key] then catch = catch + 1 end end
  ck(catch >= 17, "17 catches under the spots: " .. catch)
  -- a click sells 10 of a plain fish, never the rare ones, the cooking finds or the contest's Tastyfish
  local seenKey = {}   -- (the dock's catch icons come first; the Kitchen's ingredients later)
  for i = first, #_frames do
    local fr = _frames[i]
    if fr.kind == "Button" and fr.key and T.FISH_PAY[fr.key] and fr.scripts.OnClick and not seenKey[fr.key] then
      seenKey[fr.key] = true
      ps.mats[fr.key] = 20
      fr.scripts.OnClick(fr)
      local kept = ({ pinchy = 1, ironjaw = 1, crafty = 1, deviate = 1, wintersquid = 1, tastyfish = 1 })[fr.key]
      ck(ps.mats[fr.key] == (kept and 20 or 10), "a click on " .. fr.key .. (kept and " keeps it" or " sells 10"))
      ps.mats[fr.key] = 0
    end
  end
  T.fishRun = nil
'''


def check(seed, load_addon):
    for name, part in (("auto", AUTO), ("hand", HAND), ("saves", SAVES), ("contest", CONTEST), ("page", PAGE)):
        lua = load_addon()
        lua.execute("math.randomseed(%d)" % seed)
        r = lua.execute(SETUP + part + '\n  return table.concat(fails, "; ")')
        assert r == "", "fishing 1.9.1 (%s): %s" % (name, r)
    print("fishing 1.9.1 section (auto fishing every minute, also offline, resting while you fish by hand, the welcome back card's Fishing row after being away (a notice with the window open); "
          "Pip's prices in hours of income and fish, kept through a sale; pay in seconds of income; Perfect, streaks, big ones, "
          "Angler's Finds and trophies; the Bag price; old saves; Riggle's Fishing Contest and its rewards; test boosts; the dock page): all checks passed")
