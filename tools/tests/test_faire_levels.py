# 1.9.1: the Darkmoon Faire's deck levels (FaireData.lua, FaireLevels.lua, UI_Faire.lua, UI_FaireLevels.lua,
# UI_FaireBounties.lua, Leaderboard.lua). Professor Paleo's re-deal is the raise: a turned-in deck is Level 1,
# one Spare of each card raises it a level, to Level 100 (Eternal). Checked here:
# - the formulas: raising to Level L pays a Heroic Cache, min(1,250, 700 + 25 x L) TapCoins and 40 + 10 x L
#   Faire Tokens; a Wild Card costs Uncommon 30, Rare 80, Eight 250, Ace 600 x (1 + 0.1 x (L - 1))
# - the migration: a save's old re-deal count (redeals) starts each deck at 1 + its re-deals, once, and gives
#   that Collector Level's Deck Boxes and titles once
# - no token loop: a raise never pays back the Wild Cards it used, a Wild Card never becomes a Spare, and
#   Lhara can't buy one back
# - the day-one guard: a deck's raise pays TapCoins once a server day (a veteran's big pile), the Heroic Cache
#   and the tokens on every raise; the daily reset opens it again
# - Collector Level: the four levels added up, a Deck Box every 5, titles at 10, 25, 40, 60, 80, 100 and every
#   50 after, never given twice; the Leaderboard's eighth field and its board
# - the far end: Level 100 is Eternal, the last raise; its title takes the Gilded title's place; all four
#   Eternal is "the Eternal Collector"; Lhara's "keep what raises use" keeps nothing of an Eternal deck
# - editions: Gilded and Eternal only; the 2.0 ones are data and never named
# - the UI in the full and compact layouts: the Album rows (badge, Gilded frames, ready dots, "Ready to raise"
#   or what is missing with the Wild Cards' cost, the glow, the raise moment), Raise all ready, the raise
#   dialog with Wild Cards, Lhara's Wild Cards, the Ticket Booth's Professor Paleo card, the switch's glow
#   and the ticket strip (commas; 4 and 5 digit counts never run into "Deal for"); every line fits its width
# - plain player text: no exclamation marks or em dashes, no 2.0 edition names
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


# a generous width in pixels for 12 px text (tools/test_harness.py's est_width); 10 px text is 10/12 of it
def est_width(text, px=12):
    w = 0.0
    for ch in text:
        if ch in "il.,'|": w += 3.5
        elif ch in "fjrt ": w += 4.5
        elif ch in "mw": w += 10
        elif ch in "MW": w += 11.5
        elif ch.isupper(): w += 8.5
        elif ch.isdigit(): w += 7
        else: w += 6.8
    return w * px / 12


def plain(t):
    import re
    t = re.sub(r"\|c[0-9a-fA-F]{8}", "", t or "")
    t = t.replace("|r", "")
    return re.sub(r"\|T[^|]*\|t", "WW", t)


PRELUDE = r'''
  local T = TapCatForever
  local F = T.FAIRE
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  T:SetClass("WARRIOR")
  T:SetClass("MAGE")
  T.db.ui.testMode = true
  T.db.ui.sound = false
  geterrorhandler = function() return function(e) fails[#fails + 1] = "a step broke: " .. tostring(e) end end
  local function click(b) ck(b and b.scripts.OnClick, "a button with no click"); if b and b.scripts.OnClick then b.scripts.OnClick(b, "LeftButton") end end
  local function tipOf(o)
    local lines = {}
    local add, dbl = GameTooltip.AddLine, GameTooltip.AddDoubleLine
    GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
    GameTooltip.AddDoubleLine = function(_, a, b) lines[#lines + 1] = tostring(a) .. " " .. tostring(b) end
    local ok, err = pcall(o.scripts.OnEnter, o)
    GameTooltip.AddLine, GameTooltip.AddDoubleLine = add, dbl
    if not ok then fails[#fails + 1] = "a tooltip broke: " .. tostring(err) end
    return table.concat(lines, "\n")
  end
  -- every deck turned in at Level 1, every card Gilded, no Spares
  local function fresh()
    T.db.faire = nil
    T.db.titles = {}
    local f = T:FaireState()
    for _, c in ipairs(F.CARDS) do f.album[c.id] = 2 end
    for _, d in ipairs(F.DECKS) do f.decks[d.key] = time(); f.gilded[d.key] = time() end
    return f
  end
  local function spareAll(f, n) for _, c in ipairs(F.CARDS) do f.spares[c.id] = n end end
  local said = {}
  local realPrint = T.Print
  local function listen() said = {}; T.Print = function(self, msg, force) said[#said + 1] = msg; return realPrint(self, msg, force) end end
  local function stop() T.Print = realPrint end
'''


def check(seed, load_addon):
    fails = []

    def ck(c, m):
        if not c:
            fails.append(m)

    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)

    def run(code, label):
        r = lua.execute(PRELUDE + code + "\n return table.concat(fails, '\\n')")
        if r:
            fails.extend(label + ": " + x for x in r.split("\n"))

    # ---------------------------------------------------------------- the formulas
    run(r'''
      ck(T.FaireLevelCoins(2) == 750 and T.FaireLevelCoins(5) == 825 and T.FaireLevelCoins(21) == 1225 and T.FaireLevelCoins(22) == 1250
        and T.FaireLevelCoins(100) == 1250, "TapCoins: min(1,250, 700 + 25 x L): 750 at Level 2, 825 at 5, 1,250 from 22")
      ck(F.REDEAL_COINS == T.FaireLevelCoins(2), "Level 2 pays what the re-deal paid")
      for L = 2, 100 do ck(T.FaireLevelTokens(L) == 40 + 10 * L, "tokens 40 + 10 x L at " .. L) end
      ck(T.FaireWildPrice(5, 1) == 600 and T.FaireWildPrice(5, 4) == 780 and T.FaireWildPrice(4, 13) == 550
        and T.FaireWildPrice(2, 1) == 30 and T.FaireWildPrice(2, 2) == 33 and T.FaireWildPrice(3, 2) == 88 and T.FaireWildPrice(4, 2) == 275,
        "Wild Cards: 30, 80, 250, 600, a tenth more a level past 1 (the Ace 780 at Level 4, an Eight 550 at 13)")
      for L = 1, 99 do
        for r = 2, 5 do ck(T.FaireWildPrice(r, L) == math.floor(F.WILD_PRICE[r] * (1 + 0.1 * (L - 1)) + 1e-6), "Wild Card price " .. r .. " at " .. L) end
      end
      -- one deck's 8 cards: the Portals at Level 2 missing the Six, the Eight and the Ace: 88 + 275 + 660
      local f = fresh()
      f.levels.portals = 2
      spareAll(f, 1)
      f.spares.portals_6, f.spares.portals_8, f.spares.portals_a = nil, nil, nil
      local n = T:FaireRaiseNeeds("portals")
      ck(n.level == 2 and #n.missing == 3 and n.cost == 1023, "the Portals at Level 2 missing three: 1,023 tokens: " .. n.cost)
      ck(T.FaireMissingText(n.missing) == "Missing 3 cards", "missing three: " .. T.FaireMissingText(n.missing))
      f.spares.portals_6 = 1
      n = T:FaireRaiseNeeds("portals")
      ck(T.FaireMissingText(n.missing) == "Missing 8 and A", "missing two: " .. T.FaireMissingText(n.missing))
      f.spares.portals_8 = 1
      n = T:FaireRaiseNeeds("portals")
      ck(T.FaireMissingText(n.missing) == "Missing the Ace", "missing one: " .. T.FaireMissingText(n.missing))
    ''', "formulas")

    # ---------------------------------------------------------------- the raise, Wild Cards, no loop
    run(r'''
      local f = fresh()
      f.decks.warlords = nil
      ck(T:FaireDeckLevel("beasts") == 1 and T:FaireDeckLevel("warlords") == 0, "a turned-in deck is Level 1, one not turned in 0")
      local ok, why = T:FaireCanRaise("warlords", true)
      ck(not ok and why == "turnin", "a deck not turned in can't be raised: " .. tostring(why))
      ok, why = T:FaireCanRaise("beasts")
      ck(not ok and why == "spares", "a raise needs a Spare of each card: " .. tostring(why))
      spareAll(f, 1)
      f.spares.beasts_2 = 3
      local c0, t0, h0, d0 = T.db.coins, f.tokens, T:ChestsOf("heroic", "MAGE"), f.deckBoxes
      listen()
      local r = T:FaireRaise("beasts")
      stop()
      ck(r and r.to == 2 and T:FaireDeckLevel("beasts") == 2, "raised to Level 2")
      ck(T.db.coins == c0 + 750 and f.tokens == t0 + 60 and T:ChestsOf("heroic", "MAGE") == h0 + 1, "a Heroic Cache, 750 TapCoins and 60 tokens")
      ck(f.spares.beasts_2 == 2 and f.spares.beasts_a == nil and f.stats.raises == 1 and f.stats.wilds == 0, "one Spare of each taken")
      ck(said[1] and said[1]:find("Paleo raises Beasts to Level 2", 1, true) and said[1]:find("750 TapCoins", 1, true), "the notice: " .. tostring(said[1]))
      ck(T:FaireCollectorLevel() == 4, "Collector Level 1 + 1 + 1 + 1 (Warlords not turned in): " .. T:FaireCollectorLevel())
      ck(T.faireRaiseFx and T.faireRaiseFx.beasts, "the Album's raise moment is queued")
      -- Wild Cards: bought and used up by the raise
      ok, why = T:FaireCanRaise("beasts", true)
      ck(not ok and why == "tokens", "Wild Cards need the tokens: " .. tostring(why))
      local n = T:FaireRaiseNeeds("beasts")
      f.tokens = n.cost - 1
      ck(not T:FaireRaise("beasts", true), "one token short: no raise")
      f.tokens = n.cost + 5
      local sp0 = {}
      for _, c in ipairs(F.CARDS) do sp0[c.id] = f.spares[c.id] end
      local v0, vn0 = T:FaireSpareValue(0)
      r = T:FaireRaise("beasts", true)
      ck(r and r.to == 3 and r.wilds == 7 and r.wildTokens == n.cost, "raised with 7 Wild Cards for " .. n.cost)
      ck(f.tokens == 5 + T.FaireLevelTokens(3), "the Wild Cards cost their tokens, and the raise pays its own: " .. f.tokens)
      ck(f.stats.wilds == 7 and f.stats.raises == 2, "Wild Cards counted")
      for _, c in ipairs(F.DECK_BY_KEY.beasts.cards) do
        if c.id ~= "beasts_2" then ck(f.spares[c.id] == nil, "a Wild Card never becomes a Spare: " .. c.id) end
      end
      ck(f.spares.beasts_2 == 1, "the one real Spare is used")
      local v1, vn1 = T:FaireSpareValue(0)
      ck(vn1 == vn0 - 1 and v1 < v0, "Lhara has nothing more to buy after a Wild Card raise")
      ck(T:FaireSellSpares("beasts_a") == 0, "and can't buy a Wild Card back")
      -- no loop: a raise made all of Wild Cards always costs more tokens than it pays, at every level
      for L = 1, F.LEVEL_MAX - 1 do
        local cost = 0
        for _, c in ipairs(F.DECK_BY_KEY.beasts.cards) do cost = cost + T.FaireWildPrice(c.rarity, L) end
        ck(cost > T.FaireLevelTokens(L + 1) * 8, "Wild Cards for a whole raise at Level " .. L .. " cost far more than it pays")
      end
      -- tokens alone, raise after raise: they only run out
      for _, c in ipairs(F.DECK_BY_KEY.elementals.cards) do f.spares[c.id] = nil end
      f.tokens = 50000
      local last, steps = f.tokens, 0
      while T:FaireRaise("elementals", true, nil, true) do
        steps = steps + 1
        ck(f.tokens < last, "tokens only go down raising with Wild Cards")
        last = f.tokens
        if steps > 200 then break end
      end
      ck(steps > 3 and steps < 60, "tokens alone run out after some raises: " .. steps)
    ''', "raise")

    # ---------------------------------------------------------------- the migration
    run(r'''
      T.db.faire = nil
      T.db.titles = {}
      local f = { decks = { beasts = 1, elementals = 1, portals = 1 }, redeals = { beasts = 3, elementals = 5, portals = 0, warlords = 4, nope = 9 },
        album = {}, tokens = 0, deckBoxes = 1 }
      T.db.faire = f
      f = T:FaireState()
      ck(T:FaireDeckLevel("beasts") == 4 and T:FaireDeckLevel("elementals") == 6 and T:FaireDeckLevel("portals") == 1 and T:FaireDeckLevel("warlords") == 0,
        "a deck starts at 1 + its re-deals, a deck not turned in at 0")
      ck(f.redeals == nil, "the old count is gone once moved")
      ck(T:FaireCollectorLevel() == 11, "Collector Level 11")
      ck(f.deckBoxes == 3 and f.collectorPaid == 11, "the Deck Boxes at 5 and 10, once: " .. f.deckBoxes)
      ck(T.db.titles["the Card Collector"], "the title at 10")
      -- a second load gives nothing more
      T.faireChecked = nil
      f = T:FaireState()
      ck(f.deckBoxes == 3 and T:FaireDeckLevel("beasts") == 4, "loading again changes nothing")
      -- a broken save
      T.db.faire = { decks = { beasts = 1 }, levels = { beasts = "x", nope = 4, portals = 7 }, raiseDay = { beasts = 5, x = "y" }, collectorPaid = -3, redeals = "lots" }
      f = T:FaireState()
      ck(T:FaireDeckLevel("beasts") == 1 and f.levels.portals == nil and f.levels.nope == nil and next(f.raiseDay) == nil and f.collectorPaid == 1,
        "a broken save is cleaned")
      T.db.faire = { decks = { beasts = 1 }, levels = { beasts = 250 } }
      f = T:FaireState()
      ck(T:FaireDeckLevel("beasts") == F.LEVEL_MAX, "a level past the end is Level 100")
      ck(T.db.titles["Eternal Keeper of Beasts"] and not T.db.titles["the Eternal Collector"], "a deck put at Level 100 gets its Eternal title")
      T.db.titles = {}
      T.db.faire = { decks = { beasts = 1, elementals = 1, portals = 1, warlords = 1 }, redeals = { beasts = 99, elementals = 120, portals = 99, warlords = 99 } }
      T.faireChecked = nil
      f = T:FaireState()
      ck(T:FaireCollectorLevel() == 400 and T.db.titles["Eternal Stormcaller"] and T.db.titles["the Eternal Collector"], "re-deals to Level 100: the Eternal titles too")
    ''', "migration")

    # ---------------------------------------------------------------- the day-one guard
    run(r'''
      -- a veteran: four decks raised by re-deals, a big Spare pile and tokens with nothing to buy
      T.db.faire = nil
      T.db.titles = {}
      local f = fresh()
      f.redeals = { beasts = 13, elementals = 14, portals = 13, warlords = 12 }
      T.faireChecked = nil
      f = T:FaireState()
      ck(T:FaireCollectorLevel() == 56, "the veteran's Collector Level: " .. T:FaireCollectorLevel())
      spareAll(f, 6)
      f.tokens = 60000
      local c0, h0, t0 = T.db.coins, T:ChestsOf("heroic", "MAGE"), f.tokens
      listen()
      local list = T:FaireRaiseAll()
      stop()
      ck(#list == 24, "Raise all ready: six raises a deck from six Spares each: " .. #list)
      local paid, coins, tokens = 0, 0, 0
      for _, r in ipairs(list) do
        if r.coins > 0 then paid = paid + 1 end
        coins, tokens = coins + r.coins, tokens + r.tokens
        ck(r.wilds == 0, "Raise all ready uses no Wild Cards")
      end
      ck(paid == 4 and T.db.coins == c0 + coins and coins <= 4 * F.LEVEL_COINS_CAP, "TapCoins for one raise of each deck today: " .. paid .. ", " .. coins)
      ck(T:ChestsOf("heroic", "MAGE") == h0 + 24 and f.tokens == t0 + tokens, "a Heroic Cache and the tokens for every raise")
      ck(#said == 2 and said[1]:find("raises your decks 24 times", 1, true) and said[1]:find("More TapCoins tomorrow", 1, true), "one notice for the raises that says so: " .. tostring(said[1]))
      ck(said[2] and said[2]:find("^Collector Level 80: 5 Darkmoon Deck Boxes and 2 titles, the newest"), "and one for Collector Level 60 to 80: " .. tostring(said[2]))
      -- lowest level first
      ck(list[1].key == "warlords", "the lowest deck first")
      -- the rest of the day: the Cache and tokens, no TapCoins
      spareAll(f, 1)
      local c1 = T.db.coins
      local r = T:FaireRaise("beasts")
      ck(r and r.coins == 0 and r.held and T.db.coins == c1, "no more TapCoins for that deck today")
      -- the daily reset opens it again
      T:TestNewDay()
      spareAll(f, 1)
      c1 = T.db.coins
      r = T:FaireRaise("beasts")
      ck(r and r.coins == T.FaireLevelCoins(r.to) and T.db.coins == c1 + r.coins, "TapCoins again after the daily reset")
      -- a moved clock can't open it: the day is the server's, and only a later one counts (a day more than two
      -- ahead of the server's counts as none, as everywhere at the Faire: it can only come from a moved clock)
      f.raiseDay.portals = T.FaireServerDay()
      local realTime = time
      time = function(t) if t then return realTime(t) end return realTime() - 86400 end
      spareAll(f, 1)
      r = T:FaireRaise("portals")
      time = realTime
      ck(r and r.coins == 0, "moving the clock back pays nothing more")
      -- (the whole veteran pile with Wild Cards too: the day's TapCoins stay at four raises)
      spareAll(f, 0)
      f.tokens = 200000
      T:TestNewDay()
      local n, cc = 0, 0
      for _ = 1, 40 do
        local rr = T:FaireRaise("elementals", true, nil, true) or T:FaireRaise("warlords", true, nil, true)
        if not rr then break end
        n = n + 1
        if rr.coins > 0 then cc = cc + 1 end
      end
      ck(n >= 10 and cc == 2, "a day of Wild Card raises pays TapCoins once a deck: " .. n .. " raises, " .. cc .. " paid")
    ''', "day-one guard")

    # ---------------------------------------------------------------- Collector Level and the far end
    run(r'''
      local f = fresh()
      local boxes0 = f.deckBoxes
      -- raise one level at a time to Collector Level 400 and watch every milestone come once
      local gotBox, gotTitle = 0, {}
      for _ = 1, 400 do
        local best
        for _, d in ipairs(F.DECKS) do if T:FaireDeckLevel(d.key) < F.LEVEL_MAX and (not best or T:FaireDeckLevel(d.key) < T:FaireDeckLevel(best)) then best = d.key end end
        if not best then break end
        spareAll(f, 1)
        local r = T:FaireRaise(best, false, nil, true)
        if not r then break end
        gotBox = gotBox + (r.boxes or 0)
        for _, t in ipairs(r.titles or {}) do gotTitle[#gotTitle + 1] = t end
      end
      ck(T:FaireCollectorLevel() == 400, "Collector Level 400: " .. T:FaireCollectorLevel())
      ck(gotBox == 400 / 5 - 0 and f.deckBoxes == boxes0 + 80, "a Deck Box every 5 (80 in all, none at the start's 4): " .. gotBox)
      local want = { 10, 25, 40, 60, 80, 100, 150, 200, 250, 300, 350, 400 }
      ck(#gotTitle == #want, "a title at 10, 25, 40, 60, 80, 100 and every 50 after: " .. #gotTitle)
      for i, at in ipairs(want) do
        ck(F.COLLECTOR_TITLES[i].at == at and T.db.titles[F.COLLECTOR_TITLES[i].title], "the title at " .. at)
      end
      ck(T.FaireCollectorTitle(400) == F.ETERNAL_TITLE and T.db.titles["the Eternal Collector"], "all four Eternal: the Eternal Collector")
      for _, d in ipairs(F.DECKS) do
        ck(T:FaireDeckLevel(d.key) == 100 and T.db.titles["Eternal " .. d.title], "Eternal: " .. d.name)
        local ok, why = T:FaireCanRaise(d.key, true)
        ck(not ok and why == "eternal", "nothing past Eternal")
        ck(T:TitleHidden(F.GILDED_PREFIX .. d.title) and not T:TitleHidden("Eternal " .. d.title), "the Eternal title takes the Gilded one's place: " .. d.title)
      end
      local listed = table.concat(T:EarnedTitles(), "|")
      ck(not listed:find("Gilded", 1, true) and listed:find("Eternal Keeper of Beasts", 1, true), "the title list: " .. listed)
      -- nothing given twice
      local b = f.deckBoxes
      T.faireChecked = nil
      T:FaireState()
      ck(f.deckBoxes == b, "no Deck Box twice")
      -- Lhara: an Eternal deck's Spares all go, raises use none
      spareAll(f, 3)
      local t, n = T:FaireSpareValue("raise")
      local t2, n2 = T:FaireSpareValue(0)
      ck(n == n2 and t == t2, "keep what raises use: nothing of an Eternal deck")
      -- below Eternal: every full set is kept (a raise that is ready is never traded), and one of each card
      f.levels.beasts, f.levels.portals, f.levels.elementals = 10, 98, 50
      spareAll(f, 3)
      f.spares.elementals_a = nil
      local keepB = T.FaireRaiseKeep(T, f, F.CARD_BY_ID.beasts_2)
      local keepP = T.FaireRaiseKeep(T, f, F.CARD_BY_ID.portals_2)
      ck(keepB == 3 and keepP == 2, "three full sets kept, but no more than the levels left to Eternal: " .. keepB .. ", " .. keepP)
      T:FaireSellSpares(nil, nil, "raise")
      ck(T:FaireRaiseReady("beasts") and f.spares.beasts_a == 3 and f.spares.portals_a == 2, "Keep what raises use leaves the ready raises")
      ck(f.spares.elementals_2 == 1 and f.spares.elementals_a == nil and f.spares.warlords_2 == nil, "one of each card with no full set, none of an Eternal deck")
      f.levels.beasts, f.levels.portals, f.levels.elementals = 100, 100, 100
      spareAll(f, 0)
      ck(T:FaireRaiseNeeds("beasts").eternal and not T:FaireRaiseReady("beasts"), "an Eternal deck is never ready")
      -- the Leaderboard: the eighth field
      local x = T:LeaderboardOwnExtra()
      ck(x.fc and x.fc[1] == 400 and T.LeaderboardValidExtra(x), "our Collector Level goes with the extra fields")
      x.dig = nil
      local text = T.LeaderboardExtraText({ n = "Cara-Forever", xts = 1700000000, x = x })
      ck(text and text:find(";0%.0;400$"), "the eighth field after zeros for the mine: " .. tostring(text))
      local _, _, px = T.LeaderboardParseExtra(text)
      ck(px and px.fc and px.fc[1] == 400 and px.dig and px.dig[1] == 0, "read back")
      -- no one can be past 400: a bigger number is never read or kept
      local bad = { lv = x.lv, sk = x.sk, g = x.g, y = x.y, dig = { 0, 0 }, fc = { 401 } }
      ck(not T.LeaderboardValidExtra(bad), "a Collector Level past 400 is not valid")
      local _, _, py = T.LeaderboardParseExtra((text:gsub(";400$", ";999999")))
      ck(py and py.fc == nil and py.dig, "a Collector Level past 400 is not read: " .. tostring(py and py.fc and py.fc[1]))
      local _, _, old = T.LeaderboardParseExtra((text:gsub(";400$", "")))
      ck(old and old.fc == nil, "a seven-field message has none")
      local _, _, odd = T.LeaderboardParseExtra(text .. "x")
      ck(not odd or odd.fc == nil, "a broken eighth field is never read")
      local _, _, later = T.LeaderboardParseExtra(text .. ".5.6")
      ck(later and later.fc and later.fc[1] == 400, "more numbers from a later version are skipped")
      local found
      for _, pb in ipairs(T.LB_PROF_BOARDS) do if pb[1] == "collector" then found = pb end end
      ck(found and found[5], "a Collector Level board with its own tooltip")
      T.db.faire = nil
      x = T:LeaderboardOwnExtra()
      ck(x.fc == nil, "no Collector Level sent before a deck is turned in")
    ''', "collector")

    # ---------------------------------------------------------------- editions
    run(r'''
      ck(T.FaireEdition(1) == nil and T.FaireEdition(2).name == "Gilded" and T.FaireEdition(57).name == "Gilded" and T.FaireEdition(99).name == "Gilded"
        and T.FaireEdition(100).name == "Eternal", "1.9.1 shows Gilded and Eternal only")
      ck(T.FaireEdition(3, true).name == "Prismatic" and T.FaireEdition(5, true).name == "Starlit" and T.FaireEdition(8, true).name == "Moonlit"
        and T.FaireEdition(12, true).name == "Nightmare" and T.FaireEdition(16, true).name == "Eclipse", "the 2.0 editions are in the data")
      local later = 0
      for _, e in ipairs(F.EDITIONS) do if e.later then later = later + 1 end end
      ck(later == 5 and F.EDITIONS[#F.EDITIONS].final and F.EDITIONS[#F.EDITIONS].from == F.LEVEL_MAX, "five for 2.0, and Eternal at 100")
    ''', "editions")

    # ---------------------------------------------------------------- the UI, full and compact
    lua.execute(r'''
      _texts = {}
      local T = TapCatForever
      T:ToggleWindow()
    ''')
    run(r'''
      local win = T.window
      local function note(kind, width, text, px) _texts[#_texts + 1] = { kind = kind, w = width, text = tostring(text or ""), px = px or 10 } end
      for _, layout in ipairs({ "full", "compact" }) do
        win:SetCompact(layout == "compact")
        if layout == "full" then win:SetPaneShown(true) end
        BreakUpLargeNumbers = nil   -- (the real client's commas; the mock has none)
        local f = fresh()
        spareAll(f, 2)
        f.levels.beasts, f.levels.elementals, f.levels.portals, f.levels.warlords = 4, 7, 2, 13
        f.spares.beasts_a, f.spares.portals_6, f.spares.portals_8, f.spares.portals_a, f.spares.warlords_8 = nil, nil, nil, nil, nil
        f.tokens, f.tickets = 23480, 12345
        local v = T:ShowFaire("album")
        ck(v and v:IsShown() and v.view == "album", layout .. ": the Album shows")
        local ap = v.pages.album
        v:Update()
        local rows = ap.decks
        ck(rows[1].badge.shown and rows[1].badge.text.text == "Lv 4" and rows[1].edition.text == "Gilded", layout .. ": the level badge and edition: " .. tostring(rows[1].badge.text.text))
        ck(rows[1].status.text:find("Missing the Ace", 1, true) and rows[1].status.text:find("780", 1, true), layout .. ": what is missing and its Wild Card: " .. rows[1].status.text)
        ck(rows[2].status.text:find("Ready to raise", 1, true) and rows[2].ready and rows[2].glow.shown, layout .. ": a ready row says so and glows")
        ck(rows[3].status.text:find("Missing 3 cards", 1, true) and rows[3].status.text:find("1,023", 1, true), layout .. ": three missing and their cost with commas: " .. rows[3].status.text)
        ck(not rows[1].ready and not rows[1].glow.shown, layout .. ": a row with something missing doesn't glow")
        local dots = 0
        for i, d in ipairs(rows[1].dots) do
          ck(d.shown, "a dot under every card")
          if d._vc and d._vc[2] > 0.9 then dots = dots + 1 end
        end
        for _, mc in ipairs(rows[1].cards) do ck(mc.gilded, layout .. ": a raised deck's cards have Gilded frames") end
        ck(ap.headLevel.text:find("26", 1, true) and ap.clLabel.text == "Collector Level 26" and ap.clNext.text == "a Deck Box at 30", layout .. ": Collector Level 26: " .. tostring(ap.clNext.text))
        ck(ap.raiseAll.on and ap.raiseAll.shown, layout .. ": Raise all ready is on")
        for _, row in ipairs(rows) do
          for line in (row.status.text .. "\n"):gmatch("([^\n]*)\n") do note("Album status", 104, line) end
          for line in (row.count.text .. "\n"):gmatch("([^\n]*)\n") do note("Album count", 98, line) end
          note("Album edition", 58, row.edition.text)
          note("Album button", 70, row.btn.text, 12)
        end
        note("Album head", 360, ap.head.text, 12)
        note("Collector next", 176, ap.clNext.text)
        -- before a title: "a Deck Box and a title at 100" fits too; a 5 digit Wild Card cost fits the status column
        local lv0 = { f.levels.beasts, f.levels.elementals, f.levels.portals, f.levels.warlords }
        f.levels.beasts, f.levels.elementals, f.levels.portals, f.levels.warlords = 99, 44, 2, 2
        local sp0 = {}
        for _, c in ipairs(F.DECK_BY_KEY.beasts.cards) do sp0[c.id] = f.spares[c.id]; f.spares[c.id] = nil end
        v:Update()
        ck(ap.clNext.text == "a Deck Box and a title at 150", layout .. ": a title next: " .. ap.clNext.text)
        note("Collector next", 176, ap.clNext.text)
        f.levels.beasts, f.levels.elementals = 90, 2; v:Update()
        ck(ap.clNext.text == "a Deck Box and a title at 100", layout .. ": the title at 100 next: " .. ap.clNext.text)
        note("Collector next", 176, ap.clNext.text)
        f.levels.beasts = 99; v:Update()
        ck(rows[1].status.text:find("Missing 8 cards\n", 1, true) and rows[1].status.text:find("tokens", 1, true), layout .. ": eight missing at Level 99: " .. rows[1].status.text)
        for line in (rows[1].status.text .. "\n"):gmatch("([^\n]*)\n") do note("Album status (5 digits)", 104, line) end
        for _, c in ipairs(F.DECK_BY_KEY.beasts.cards) do f.spares[c.id] = sp0[c.id] end
        f.levels.beasts, f.levels.elementals, f.levels.portals, f.levels.warlords = lv0[1], lv0[2], lv0[3], lv0[4]
        v:Update()
        note("Raise all", 100, "Raise all ready")
        for line in (ap.prizeText.text .. "\n"):gmatch("([^\n]*)\n") do note("prizes", 120, line) end
        -- the strip: commas, and clear of "Deal for"
        ck(v.purse.text:find("12,345", 1, true) and v.purse.text:find("23,480", 1, true), layout .. ": the strip has commas: " .. v.purse.text)
        note("strip", v.purseRoom, v.purse.text, 12)
        f.tickets, f.tokens = 120, 85
        v:Update()
        ck(v.purse.text:find("Prize Tickets", 1, true) and v.purse.text:find("Faire Tokens", 1, true), layout .. ": small counts keep the long words: " .. v.purse.text)
        note("strip", v.purseRoom, v.purse.text, 12)
        f.tickets, f.tokens = 99999, 99999
        v:Update()
        note("strip", v.purseRoom, v.purse.text, 12)
        f.tokens = 23480
        -- the raise dialog, with Wild Cards
        click(rows[3].btn)
        local dlg = ap.dialog
        ck(dlg:IsShown() and dlg.key == "portals" and dlg.go.text == "Raise with 3 Wild Cards" and dlg.go.on, layout .. ": the dialog with three Wild Cards: " .. tostring(dlg.go.text))
        ck(dlg.head.text == "Raise Portals: Level 2 to Level 3", layout .. ": " .. dlg.head.text)
        local wild = 0
        for _, mc in ipairs(dlg.cards) do if mc.wild then wild = wild + 1; ck(mc.cap.text:find("Wild Card", 1, true), "a Wild Card's caption") end end
        ck(wild == 3, layout .. ": three cards stand in")
        for _, l in ipairs(dlg.lines) do if l.text.shown then note("dialog line", 386, l.text.text, 12) end end
        note("dialog head", 410, dlg.head.text, 12); note("dialog quote", 460, dlg.quote.text)
        note("dialog foot (2 lines)", 1000, dlg.foot.text)
        note("dialog button", 186, dlg.go.text, 12)
        for line in (dlg.bigCap.text .. "\n"):gmatch("([^\n]*)\n") do note("dialog card", 96, line) end
        -- the last raise, with its TapCoins paid today: every line still fits
        local lvB = f.levels.beasts
        f.levels.beasts, f.raiseDay.beasts = 99, T.FaireServerDay()
        T:FaireOpenRaise("beasts")
        ck(dlg.head.text == "Raise Beasts: Level 99 to Eternal", layout .. ": the last raise: " .. dlg.head.text)
        for _, l in ipairs(dlg.lines) do if l.text.shown then note("dialog line (Eternal)", 386, l.text.text, 12) end end
        note("dialog quote (Eternal)", 460, dlg.quote.text)
        ck(not dlg.foot.text:find("Each level pays", 1, true), layout .. ": no more TapCoins to come at Level 99: " .. dlg.foot.text)
        f.levels.beasts = 21
        T:FaireOpenRaise("beasts")
        ck(not dlg.foot.text:find("Each level pays", 1, true), layout .. ": raising to Level 22 pays the cap: " .. dlg.foot.text)
        f.levels.beasts = 20
        T:FaireOpenRaise("beasts")
        ck(dlg.foot.text:find("Each level pays 25 more TapCoins", 1, true), layout .. ": raising to Level 21 still says more TapCoins come: " .. dlg.foot.text)
        f.levels.beasts, f.raiseDay.beasts = lvB, nil
        T:FaireOpenRaise("portals")
        f.tokens = 1000
        dlg:Update()
        ck(not dlg.go.on and dlg.foot.text:find("you need 23 more", 1, true), layout .. ": not enough tokens: " .. dlg.foot.text)
        f.tokens = 23480
        dlg:Update()
        local t0, lv0 = f.tokens, T:FaireDeckLevel("portals")
        click(dlg.go)
        ck(T:FaireDeckLevel("portals") == lv0 + 1 and f.tokens == t0 - 1023 + T.FaireLevelTokens(3) and not dlg:IsShown(), layout .. ": raised with the Wild Cards")
        v:Update()
        ck(rows[3].flipT == 0 and rows[3].float.shown and rows[3].float.text == "Level 3", layout .. ": the raise moment starts")
        local mc8, lastW, minW = rows[3].cards[8], nil, 99
        local sw = mc8.SetWidth
        mc8.SetWidth = function(s, w) lastW, minW = w, math.min(minW, w); return sw(s, w) end
        for _ = 1, 120 do v.scripts.OnUpdate(v, 0.02) end
        mc8.SetWidth = sw
        ck(rows[3].flipT == -1 and not rows[3].float.shown and lastW == 32 and minW < 4, layout .. ": the cards flip and end back in place: " .. tostring(rows[3].flipT) .. " " .. tostring(lastW) .. " " .. tostring(minW))
        -- leaving the Album mid-flip ends the moment
        f.spares.portals_6, f.spares.portals_8, f.spares.portals_a = 1, 1, 1
        T:FaireRaise("portals"); v:Update()
        for _ = 1, 5 do v.scripts.OnUpdate(v, 0.02) end
        ck(rows[3].flipT > 0, layout .. ": mid-flip")
        v:SetView("odds")
        ck(rows[3].flipT == -1 and not rows[3].float.shown, layout .. ": leaving the Album ends the raise moment")
        v:SetView("album")
        -- Raise all ready
        local before = T:FaireCollectorLevel()
        click(ap.raiseAll)
        ck(T:FaireDeckLevel("elementals") >= 8 and T:FaireCollectorLevel() > before, layout .. ": Raise all ready")
        -- Lhara's Wild Cards
        local cp = v.pages.curios
        T:ShowFaire("curios")
        ck(cp.wild and cp.wild.shown and cp.section == "wild", layout .. ": with every card found, Lhara shows Wild Cards")
        for _, r in ipairs(cp.wild.rows) do note("Wild row", 290, r.need.text); note("Wild name", 126, r.name.text, 12) end
        local lvW = f.levels.warlords
        f.levels.warlords = 100; cp:Update()
        ck(not cp.wild.rows[4].btn.shown and cp.wild.rows[4].need.text:find("Eternal", 1, true) and cp.wild.rows[1].btn.shown, layout .. ": an Eternal deck's Wild Card row has no Raise button")
        f.levels.warlords = lvW; cp:Update()
        ck(cp.wild.rows[4].btn.shown, layout .. ": and it comes back")
        note("sell keep", 136, "Keep what raises use")
        for line in (cp.spText.text .. "\n"):gmatch("([^\n]*)\n") do note("Spares line", 266, line) end
        click(cp.wild.rows[1].btn)
        ck(v.view == "album" and ap.dialog:IsShown() and ap.dialog.key == "beasts", layout .. ": a Wild Card row opens Paleo's dialog")
        ap.dialog:Hide()
        f.album.warlords_2 = nil
        T:ShowFaire("curios")
        ck(cp.secMissing.shown and cp.secWild.shown, layout .. ": missing cards and Wild Cards: two tabs")
        click(cp.secMissing)
        ck(cp.section == "missing" and not cp.wild.shown and cp.missing[1].shown and cp.missing[1].card.id == "warlords_2", layout .. ": the missing cards tab")
        click(cp.secWild)
        ck(cp.section == "wild" and cp.wild.shown and not cp.missing[1].shown, layout .. ": the Wild Cards tab")
        f.album.warlords_2 = 2
        -- the Ticket Booth
        T:ShowFaire("booth")
        local bp = v.pages.booth
        ck(bp.paleoCard.shown and bp.paleoLevel.text:find("Collector Level", 1, true), layout .. ": the Booth's Professor Paleo card")
        note("Booth Paleo", 366, bp.paleoText.text)
        spareAll(f, 0)
        bp:Update()
        ck(bp.paleoText.text:find("to Level", 1, true) and bp.paleoText.text:find("tokens", 1, true), layout .. ": the next raise and its Wild Cards: " .. bp.paleoText.text)
        note("Booth Paleo", 366, bp.paleoText.text)
        spareAll(f, 1)
        bp:Update()
        ck(bp.paleoText.text:find("Paleo can raise your", 1, true) and bp.paleoBtn.text == "Raise", layout .. ": a ready deck: " .. bp.paleoText.text)
        note("Booth Paleo", 366, bp.paleoText.text)
        click(bp.paleoBtn)
        ck(v.view == "album" and ap.dialog:IsShown(), layout .. ": the Booth's Raise opens the dialog")
        ap.dialog:Hide()
        -- the switch's glow and what waits
        T:HideFaire()
        local any, list = T:FaireWaiting()
        local joined = table.concat(list, " | ")
        ck(any and T:FaireWaiting(true) and joined:find("Professor Paleo can raise your", 1, true), layout .. ": the switch's list says Paleo can raise: " .. joined)
        spareAll(f, 0)
        f.deckBoxes, f.tickets, f.readingDay = 0, 0, T.FaireServerDay()
        f.bannerSeen = T:FaireFortnight()
        T:FaireState().coffer = nil
        ck(not T:FaireWaiting(true), layout .. ": nothing waits without Spares")
      end
      win:SetCompact(false)
      BreakUpLargeNumbers = function(n) return tostring(n) end
    ''', "ui")
    texts = lua.eval("_texts")
    n = 0
    for i in range(1, len(texts) + 1):
        t = texts[i]
        n += 1
        w = est_width(plain(t.text), t.px)
        if t.kind.startswith("strip") or t.kind in ("Booth Paleo",):
            w = est_width(plain(t.text).replace("WW", ""), t.px) + plain(t.text).count("WW") * 16
        ck(w <= t.w, "%s fits: %.0f of %d px: %s" % (t.kind, w, t.w, plain(t.text)))

    # ---------------------------------------------------------------- plain text, test boosts
    run(r'''
      local bad = {}
      local function scan(s, where)
        s = tostring(s or "")
        if s:find("!", 1, true) or s:find("\226\128\148", 1, true) then bad[#bad + 1] = where .. ": " .. s end
        for _, e in ipairs(F.EDITIONS) do if e.later and s:find(e.name, 1, true) then bad[#bad + 1] = where .. " names a 2.0 edition: " .. s end end
      end
      local f = fresh()
      spareAll(f, 1)
      f.tokens = 999999
      BreakUpLargeNumbers = nil   -- (the real client's commas, so the notices are measured as they show)
      listen()
      T:FaireRaise("beasts"); T:FaireRaise("beasts", true); T:FaireRaiseAll()
      f.levels.portals = 99; spareAll(f, 1); T:FaireRaise("portals")
      local all = {}
      for _, s in ipairs(said) do all[#all + 1] = s end
      -- the longest ones: 8 Wild Cards on the Elementals at Level 98 after its TapCoins today, two decks at
      -- once, a veteran's Raise all ready (50 Spares of every card), and the last raises to all four Eternal
      local function keep() for _, s in ipairs(said) do all[#all + 1] = s end end
      listen()
      f.levels.elementals = 98; f.raiseDay.elementals = T.FaireServerDay(); spareAll(f, 0)
      T:FaireRaise("elementals", true)
      keep(); listen()
      T.db.faire = nil; f = fresh(); f.levels.elementals, f.levels.warlords = 97, 96
      for _, k in ipairs({ "elementals", "warlords" }) do for _, c in ipairs(F.DECK_BY_KEY[k].cards) do f.spares[c.id] = 1 end end
      T:FaireRaiseAll()
      keep(); listen()
      T.db.faire = nil; T.db.titles = {}; f = fresh(); spareAll(f, 50); f.tokens = 0
      T:FaireRaiseAll()
      keep(); listen()
      T.db.faire = nil; f = fresh(); spareAll(f, 1)
      for _, d in ipairs(F.DECKS) do f.levels[d.key] = 99 end
      T:FaireRaiseAll()
      keep()
      stop()
      _said = all
      BreakUpLargeNumbers = function(n) return tostring(n) end
      for _, s in ipairs(all) do scan(s, "notice") end
      local v = T:ShowFaire("album")
      local ap = v.pages.album
      for _, row in ipairs(ap.decks) do
        scan(tipOf(row.btn), "row tooltip"); scan(row.status.text, "row"); scan(row.count.text, "row"); scan(row.edition.text, "row")
        for _, mc in ipairs(row.cards) do scan(tipOf(mc), "card tooltip") end
      end
      ck(ap.decks[3].edition.text == "Eternal" and ap.decks[3].btn.text == "Eternal" and not ap.decks[3].btn.on, "an Eternal deck's row")
      scan(tipOf(ap.raiseAll), "Raise all"); scan(ap.clNext.text, "collector")
      T:FaireOpenRaise("beasts")
      scan(ap.dialog.quote.text, "dialog"); scan(ap.dialog.foot.text, "dialog"); scan(tipOf(ap.dialog.go), "dialog")
      for _, l in ipairs(ap.dialog.lines) do scan(l.text.text, "dialog") end
      T:FaireOpenRaise("portals")
      ck(not ap.dialog:IsShown(), "no dialog for an Eternal deck")
      T:ShowFaire("curios")
      local cp = v.pages.curios
      scan(tipOf(cp.sellKeep), "keep"); for _, r in ipairs(cp.wild.rows) do scan(r.need.text, "wild"); scan(tipOf(r), "wild") end
      T:ShowFaire("booth")
      scan(v.pages.booth.paleoText.text, "booth"); scan(tipOf(v.pages.booth.paleoCard), "booth")
      for _, b in ipairs(bad) do ck(false, b) end
      -- the boosts and the daily reset
      local keys = {}
      for _, b in ipairs(T.TEST_BOOSTS) do keys[b.key] = b end
      for _, k in ipairs({ "faireraiseready", "fairelevelup", "fairelevel10", "fairelevel99" }) do ck(keys[k] and keys[k].group == "Faire", "a test boost: " .. k) end
      T.db.faire = nil
      ck(T:TestBoost("fairelevel10") and T:FaireCollectorLevel() == 40 and T:FaireState().deckBoxes == 8, "boost: every deck to Level 10, with its Deck Boxes")
      ck(T:TestBoost("faireraiseready") and T:FaireRaiseReady("beasts"), "boost: ready to raise")
      ck(T:TestBoost("fairelevelup") and T:FaireDeckLevel("beasts") == 11, "boost: up a level")
      ck(T:TestBoost("fairelevel99") and T:FaireDeckLevel("warlords") == 99, "boost: Level 99")
      T.db.titles = {}
      ck(T:TestBoost("fairelevelup") and T:FaireDeckLevel("warlords") == 100 and T.db.titles["Eternal Warlord of the Faire"] and T.db.titles["the Eternal Collector"],
        "boost: up a level to 100 gives the Eternal titles, as a raise does")
      T:FaireState().raiseDay.beasts = T.FaireServerDay()
      T:TestNewDay()
      ck(next(T:FaireState().raiseDay) == nil, "New day: every deck's raise pays TapCoins again")
    ''', "text")
    # every raise notice fits a notice's two lines (Notices.lua: 342 px of 10 px text, at most 2 lines), so its
    # reward is never the part cut off
    said = lua.eval("_said")
    ns = [said[i] for i in range(1, len(said) + 1)]
    ck(len(ns) >= 10, "raise notices to measure: %d" % len(ns))
    ck(any("titles, the newest" in x for x in ns) and any(x.startswith("Eternal, the final edition: your Beasts, Elementals, Portals and Warlords") for x in ns)
       and any("TapCoins again tomorrow" in x for x in ns), "the veteran, four Eternal and held notices were measured: " + " | ".join(ns))
    for x in ns:
        w = est_width(plain(x), 10)
        ck(w <= 2 * 342 - 30, "a raise notice fits two lines: %.0f px: %s" % (w, plain(x)))
    for name in ("FaireLevels.lua", "UI_FaireLevels.lua"):
        src = open(os.path.join(ROOT, name), encoding="utf-8").read()
        ck("!" not in src.replace("~=", "") and "\u2014" not in src, "%s: no exclamation marks or em dashes" % name)
        ck("random(" not in src, "%s: never math.random" % name)
    toc = open(os.path.join(ROOT, "TapCatForever.toc")).read().split()
    ck(toc.index("Faire.lua") < toc.index("FaireLevels.lua") < toc.index("UI_Faire.lua") < toc.index("UI_FaireLevels.lua"), "the files load in order")

    # ---------------------------------------------------------------- the economy through the real code
    # a short run of tools/faire_balance.py (heavy, 120 days, fast): raises with Wild Cards happen, pay what the
    # formula says, and the tokens never go below nothing
    import importlib.util
    spec = importlib.util.spec_from_file_location("faire_balance", os.path.join(ROOT, "tools", "faire_balance.py"))
    fb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fb)
    l2 = load_addon()
    l2.execute("math.randomseed(%d)" % seed)
    r = fb.run(l2, "heavy", 120, "raise", True, seed % 97 + 1)
    ck(r["raises"] >= 4 and r["wilds"] >= 1, "heavy raises with Wild Cards in 120 days: %d raises, %d Wild Cards" % (r["raises"], r["wilds"]))
    ck(r["tokensLeft"] >= 0 and r["collector"] >= 4 + r["raises"] - 0, "tokens never below nothing, Collector Level counts every raise")
    per = r.get("c_raise", 0) / max(1, r["raises"] - r["held"])
    ck(750 <= per <= 1250, "a paid raise pays 750 to 1,250 TapCoins: %.0f" % per)

    if fails:
        raise AssertionError("faire levels:\n  " + "\n  ".join(fails))
    print("faire levels section (raise pays min(1,250, 700 + 25 x L) and 40 + 10 x L with a Heroic Cache, Wild Cards 30/80/250/600 + 10%% a level, "
          "the re-deal count moved once, no token loop, Wild Cards never Spares, one paid raise a deck a day, Collector Level's Deck Boxes and titles "
          "once, Eternal at 100, the Leaderboard field, the Album, dialog, Lhara, Booth and strip in full and compact, %d widths, plain text, boosts, "
          "a 120 day heavy run: %d raises, %d Wild Cards): all checks passed" % (n, r["raises"], r["wilds"]))
