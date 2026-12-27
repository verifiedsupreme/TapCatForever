# (1.9.2) The Casino's text has room in a wider font. A player's screenshot showed the slots' result line
# ("One cat. You win 10,0..." in 1.9.1) cut off by the Lucky Respin button beside it, the Spin button close to the
# card's edge, and the stats line at the top running out of its 534 px (its last words wrapped under the game).
# Their font is wider than the default: here every text is measured at about 1.25x the default widths
# (0.575 x the font size a letter, every letter as wide as the widest; the screenshot's font measured about
# 0.51), with the widest numbers (bets up to 40,000 and wins up to 100x on lucky odds, and bets in the billions,
# as a bet can be half your TapCoins), in the full, narrow and compact windows:
#   - slots: the result line and the line under it fit the column (384 px) and never touch the Lucky Respin
#     button or its note, Spin, the bet row or the pay table; Spin and the bet row stay 12 px or more inside
#     the dark card; a pair ("Two yarn balls") on a 10,000 bet says what comes back (20,000 for the 10,000 bet)
#   - the top bar: the bets line and the stats line fit their 534 px on one line each, the screenshot's numbers
#     whole, the biggest numbers in a shorter form
#   - blackjack, death roll and rock paper scissors: no text runs under a button or another text, nothing runs
#     out of the game's area, the longest blackjack result fits the table
#   - the pays and odds are 1.9.2's (any pair pays 2x, 98.5% back on the house's odds)
#   - (1.9.3) Party Games: the invite banner's strip between the header lines and the arena, the arena inside the
#     page; the Casino / Party Games switch on the sign (full) or beside it (compact), each name inside its button
#   - (1.9.2) Solitaire's two header lines fit the same 534 px (whole at everyday numbers, shorter at the
#     biggest), and the game buttons (1.9.3: each section's, three each with Chess in Party Games) keep their names
#     inside them and end before the bar
# Placements come from tools/tests/test_cat_clip.py's recorder (GEOM): the mock frames don't keep them.
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

WIDE = 0.575   # a letter's width over the font size: about 1.25x the default font's 0.46

PATCH_OLD = "local cw, lines, long = size * 0.55, 0, 0"
PATCH_NEW = "local cw, lines, long = size * (_geomCW or 0.55), 0, 0"
HOOK_OLD = "  o.SetFontObject = function(s, f)"
HOOK_NEW = ("  o.SetWordWrap = function(s, v) s.gNoWrap = (not v) or nil end\n"
            "  o.GetUnboundedStringWidth = function(s) return _geomTextW(s) end\n" + HOOK_OLD)

LUA = r'''
local T = TapCatForever
-- the client groups thousands (40,000); the mock's BreakUpLargeNumbers doesn't, so the addon's own does here
BreakUpLargeNumbers = nil
local FONT = { GameFontNormalHuge = 20, GameFontNormalLarge = 16, GameFontHighlightLarge = 16, GameFontNormalSmall = 10,
  GameFontHighlightSmall = 10, GameFontDisableSmall = 10, GameFontNormal = 12, GameFontHighlight = 12, GameFontDisable = 12 }
local function plain(t)
  return (tostring(t or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):gsub("|T.-|t", "WW"))
end
-- a text's width on one line, at _geomCW of its font size a letter (the widest line of several)
function _geomTextW(o)
  local size, long = FONT[o.gFont or ""] or 12, 0
  for line in (plain(o.text) .. "\n"):gmatch("(.-)\n") do long = math.max(long, #line * size * _geomCW) end
  return long
end
_fails = {}
local function bad(m) _fails[#_fails + 1] = m end
_bad = bad

-- where o is inside base, in base's own units (x right, y down from its top left): l, t, r, b
local function rel(o, base)
  local l, b, r, t = _geom.rect(o)
  local bl, bb, br, bt = _geom.rect(base)
  if not (l and bl) then return nil end
  local k = (br - bl) / (base.gW or (br - bl))
  return (l - bl) / k, (bt - t) / k, (r - bl) / k, (bt - b) / k
end
_rel = rel
local function visible(o, stop)
  local f = o
  while f and f ~= stop do if f.shown == false then return false end; f = f.gParent end
  return f == stop
end
local function name(o)
  if o.gKind == "Button" then return "[" .. plain(o.text) .. "]" end
  return '"' .. plain(o.text):sub(1, 48) .. '"'
end
_name = name
-- every text and button shown in box: none runs under another or out of box (frames holding each other aside)
function _scan(tag, box)
  local items = {}
  local _, _, bw, bh = rel(box, box)
  for _, o in ipairs(_geom.all) do
    if (o.gKind == "FontString" and plain(o.text) ~= "" or o.gKind == "Button") and o ~= box and visible(o, box) then
      local l, t, r, b = rel(o, box)
      if l and r - l > 1 and b - t > 1 then items[#items + 1] = { o = o, l = l, t = t, r = r, b = b } end
    end
  end
  for i, a in ipairs(items) do
    if a.l < -0.5 or a.r > bw + 0.5 or a.t < -0.5 or a.b > bh + 0.5 then
      bad(string.format("%s: %s runs out of the area (%.0f..%.0f, %.0f..%.0f)", tag, name(a.o), a.l, a.r, a.t, a.b))
    end
    for j = i + 1, #items do
      local c = items[j]
      local nested = false
      for _, p in ipairs({ { a.o, c.o }, { c.o, a.o } }) do
        local f = p[1]; while f do if f == p[2] then nested = true end; f = f.gParent end
      end
      if not nested and a.l < c.r - 0.5 and c.l < a.r - 0.5 and a.t < c.b - 0.5 and c.t < a.b - 0.5 then
        bad(string.format("%s: %s (%.0f..%.0f, %.0f..%.0f) runs into %s (%.0f..%.0f, %.0f..%.0f)", tag, name(a.o), a.l, a.r, a.t, a.b,
          name(c.o), c.l, c.r, c.t, c.b))
      end
    end
  end
  return #items
end
-- a text's width on one line fits room
function _fits(tag, fs, room)
  local w = _geomTextW(fs)
  if w > room + 0.01 then bad(string.format("%s: %q is %.0f px wide, the room is %d", tag, plain(fs.text), w, room)) end
  return w
end
'''


def check(seed, load_addon):
    import test_cat_clip
    geom = test_cat_clip.GEOM
    assert PATCH_OLD in geom and HOOK_OLD in geom, "casino layout: test_cat_clip's GEOM changed, update the patches here"
    geom = geom.replace(PATCH_OLD, PATCH_NEW).replace(HOOK_OLD, HOOK_NEW)
    lua = load_addon(login=False)
    lua.execute(geom)
    lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    lua.execute("math.randomseed(%d); _geomCW = %r" % (seed, WIDE))
    lua.execute(LUA)
    ev, ex = lua.eval, lua.execute
    fails = []

    def ck(c, m):
        if not c: fails.append(m)

    def n(x):   # a number as the addon writes it: 40,000
        return ev("TapCatForever.Commas(%d)" % x)

    # the pays and odds are 1.9.2's (98.5% back on the house's odds; 1.9.1 paid back 97.0%)
    ck(abs(ev("(TapCatForever:SlotsExactRTP())") - 0.985) < 0.0005, "slots payback %.4f" % ev("(TapCatForever:SlotsExactRTP())"))
    pays = ev("(function(T) local o = {} for _, s in ipairs(T.SLOT_ORDER) do o[#o + 1] = T.SLOT_PAY3[s] end "
              "return table.concat(o, ',') .. '/' .. T.SLOT_PAY_TWO_CATS .. '/' .. T.SLOT_PAY_PAIR .. '/' .. T.CASINO_LUCKY.slots_pay end)(TapCatForever)")
    ck(pays == "100,30,15,12,10,5,3/6/2/1.1", "slots pays: %s" % pays)

    ex("""
      T = TapCatForever; C = T:CasinoData()
      T.db.coins = 80000; C.bet = 40000
      T:ToggleWindow(); T.window:SelectTab(T.window.TAB_CASINO)
      cv = T.casinoView; cv:SetView("slots"); S = cv.slots
      L = T.CASINO_SLOTS_LAYOUT
    """)
    ck(ev("S.resultSub ~= nil and type(S.ShowResult) == 'function'"), "the slots' result has its line under it")

    # what each spin says (win on a 10,000 bet, two yarn balls: 20,000 back)
    ex("""
      _say = {}
      local function say(res) S:ShowResult(res); return T.UI and (S.result.text or "") .. " | " .. (S.resultSub.text or "") end
      _say.one = say({ win = 20000, bet = 10000, mult = 2, kind = "pair", symbols = { "yarn", "paw", "yarn" } })
      _say.lucky = say({ win = 20250, bet = 10000, mult = 2, kind = "pair", symbols = { "fish", "cat", "fish" } })
      _say.none = say({ win = 0, bet = 10000, mult = 0, symbols = { "fish", "paw", "gem" } })
      _say.cats = say({ win = 4000000, bet = 40000, mult = 100, kind = "three", symbols = { "cat", "cat", "cat" } })
    """)
    say = ev("_say")
    ck(say["one"] == "|cffffd100Two yarn balls. You win %s TapCoins|r | Pays 2x: %s back for your %s bet" % (n(10000), n(20000), n(10000)),
       "two yarn balls on a 10,000 bet: %r" % say["one"])
    ck(say["lucky"] == "|cffffd100Two fish. You win %s TapCoins|r | Pays 2x, more on lucky odds: %s back for your %s bet" % (n(10250), n(20250), n(10000)),
       "two fish on lucky odds: %r" % say["lucky"])
    ck("No win this time." in say["none"] and say["none"].endswith(" | "), "no win: %r" % say["none"])
    ck("Three cats. You win %s TapCoins" % n(3960000) in say["cats"] and "Pays 100x: %s back for your %s bet" % (n(4000000), n(40000)) in say["cats"],
       "three cats on a 40,000 bet: %r" % say["cats"])

    # the slots in every window layout, with and without Lucky Respin, at the widest results
    ex(r"""
      local WIDEST = {
        { win = 201250, bet = 40000, mult = 5, kind = "three", symbols = { "yarn", "yarn", "yarn" } },      -- the longest result line
        { win = 4025000, bet = 40000, mult = 100, kind = "three", symbols = { "cat", "cat", "cat" } },     -- the longest line under it
        { win = 4000000, bet = 40000, mult = 100, kind = "three", symbols = { "cat", "cat", "cat" } },
        { win = 20000, bet = 10000, mult = 2, kind = "pair", symbols = { "yarn", "paw", "yarn" } },
        { win = 0, bet = 40000, mult = 0, symbols = { "fish", "paw", "gem" } },
        -- a bet can be half your TapCoins: bets in the billions
        { win = 10000001250, bet = 2000000000, mult = 5, kind = "three", symbols = { "yarn", "yarn", "yarn" } },
        { win = 200000250000, bet = 2000000000, mult = 100, kind = "three", symbols = { "cat", "cat", "cat" } },
      }
      _slotsRuns = 0
      local box = cv.slotsBox
      local function card(tag, o, margin)
        local l, t, r, b = _rel(o, box)
        if not l then _bad(tag .. ": " .. _name(o) .. " isn't placed"); return end
        if l < 458 + margin or r > 866 - margin or t < 6 + margin or b > 450 - margin then
          _bad(string.format("%s: %s (%.0f..%.0f, %.0f..%.0f) is less than %d px inside the card", tag, _name(o), l, r, t, b, margin))
        end
      end
      for _, layout in ipairs({ "full", "narrow", "compact" }) do
        local u = T.db.ui
        u.winCompact = layout == "compact" or nil
        u.winPaneHidden = layout == "narrow" or nil
        T.window:ApplyLayout(); cv:SetView("slots")
        for _, owned in ipairs({ false, "lucky", "tomorrow" }) do
          C.respin = owned and 1 or nil
          if T.CasinoLuck then local l = T:CasinoLuck(); l.net, l.used = 0, owned == "tomorrow" and 1e9 or 0 end
          T.db.coins = 200000; cv:Refresh(true)
          for i, res in ipairs(WIDEST) do
            local tag = string.format("slots (%s, Lucky Respin %s, result %d)", layout, tostring(owned), i)
            S:ShowResult(res)
            _fits(tag, S.result, L.textW); _fits(tag, S.resultSub, L.textW)
            _scan(tag, box)
            card(tag, S.spinBtn, 12); card(tag, S.bet, 12); card(tag, S.result, 8)
            if (S.resultSub.text or "") ~= "" then card(tag, S.resultSub, 8) end
            card(tag, owned and S.respinNote or S.respinBtn, 12)
            for _, q in ipairs(S.bet.quick) do card(tag, q, 12) end
            _slotsRuns = _slotsRuns + 1
          end
          -- the bet box at the widest bets
          for _, b in ipairs({ 40000, 99990, 125500, 4250000, 123450000 }) do
            T.db.coins = b * 2; C.bet = b; cv:Refresh(true)
            _fits("the bet box at " .. b, S.bet.val, 100)
          end
        end
      end
      T.db.ui.winCompact, T.db.ui.winPaneHidden = nil, nil; T.window:ApplyLayout()
      C.respin = nil; T.db.coins = 80000; C.bet = 40000; cv:Refresh(true)
    """)
    ck(ev("_slotsRuns") == 63, "slots layouts checked: %d" % ev("_slotsRuns"))

    # the top bar: the screenshot's numbers, then the biggest
    ex(r"""
      _bar = {}
      local function stats(played, wagered, won, biggest)
        for _, k in ipairs({ "slots", "total" }) do C[k].played, C[k].wagered, C[k].won, C[k].biggest = played, wagered, won, biggest end
      end
      local CASES = {
        { "the screenshot", 81640 * 2, { 18, 81640, 61880, 10000 }, true },
        { "the screenshot, lucky play back tomorrow", 81640 * 2, { 18, 81640, 61880, 10000 }, false },
        { "five-figure numbers", 80000, { 12345, 99990, 99990, 99990 }, true },
        { "big numbers", 2469135780, { 1234567, 987654321, 912345678, 123456789 }, true },
        { "a loss", 19, { 99999, 99999999, 0, 0 }, false },
      }
      for _, layout in ipairs({ "full", "compact" }) do
        T.db.ui.winCompact = layout == "compact" or nil; T.window:ApplyLayout()
        for _, view in ipairs({ "slots", "blackjack", "deathroll" }) do
          cv:SetView(view)
          for _, cs in ipairs(CASES) do
            T.db.coins = cs[2]; stats(unpack(cs[3]))
            for _, k in ipairs({ "blackjack", "deathroll", "rps" }) do C[k].played, C[k].wagered, C[k].won, C[k].biggest = unpack(cs[3]) end
            if T.CasinoLuck then local l = T:CasinoLuck(); l.net, l.used = 0, cs[4] and 0 or 1e9 end
            cv:Refresh(true)
            local tag = string.format("top bar (%s, %s, %s)", layout, view, cs[1])
            _fits(tag, cv.limits, cv.barW); _fits(tag, cv.stats, cv.barW)
            if not cv.limits.gNoWrap or not cv.stats.gNoWrap then _bad(tag .. ": the bar's lines can wrap") end
            local l, t, r, b = _rel(cv.stats, cv)
            if not l or r > 888 - 8 then _bad(string.format("%s: the stats line ends at %s", tag, tostring(r))) end
            if layout == "full" and view == "slots" then _bar[cs[1]] = { cv.limits.text, cv.stats.text } end
          end
        end
      end
      T.db.ui.winCompact = nil; T.window:ApplyLayout(); cv:SetView("slots")
    """)
    # (1.9.2) Solitaire's two header lines (not a bet: its level, streak and Daily Deal, then the mode's numbers) fit
    # the same 534 px, whole at everyday numbers and shorter at the biggest; each section's game buttons keep their
    # names inside them and end before the bar
    ex(r"""
      _sol = {}
      local s = T:SolData()
      local realInfo = T.SolDailyInfo
      local CASES = {
        { "a new player", "easy", 1, { played = 0, won = 0, best = 0, bestT = 0, bestM = 0, streak = 0 }, nil },
        { "everyday numbers", "classic", 23, { played = 412, won = 187, best = 9, bestT = 245, bestM = 98, streak = 4 },
          { tier = "medium", played = false, won = false, streak = 12 } },
        { "the Daily Deal, playing", "daily", 50, { played = 365, won = 300, best = 99, bestT = 3725, bestM = 104, streak = 0 },
          { tier = "expert", played = true, won = false, streak = 365 } },
        { "the biggest numbers", "hard", 50, { played = 99999, won = 99999, best = 9999, bestT = 35999, bestM = 999, streak = 9999 },
          { tier = "expert", played = false, won = false, streak = 9999 } },
      }
      for _, layout in ipairs({ "full", "compact" }) do
        T.db.ui.winCompact = layout == "compact" or nil; T.window:ApplyLayout()
        cv:SetView("solitaire")
        for _, cs in ipairs(CASES) do
          s.mode, s.level = cs[2], cs[3]
          local key = cs[2]
          for k, v in pairs(cs[4]) do s.stats[key][k] = v end
          local over = cs[5]
          T.SolDailyInfo = function(self)
            local i = realInfo(self)
            if over then i.seed = i.seed or 1; for k, v in pairs(over) do i[k] = v end end
            return i
          end
          cv:Refresh(true)
          local tag = string.format("Solitaire header (%s, %s)", layout, cs[1])
          _fits(tag, cv.limits, cv.barW); _fits(tag, cv.stats, cv.barW)
          if not cv.limits.gNoWrap or not cv.stats.gNoWrap then _bad(tag .. ": the lines can wrap") end
          local l, t, r, b = _rel(cv.stats, cv)
          if not l or r > 888 - 8 then _bad(string.format("%s: the stats line ends at %s", tag, tostring(r))) end
          local f1, f2 = T:SolHeader(1)
          if layout == "full" then _sol[cs[1]] = { cv.limits.text, cv.stats.text, f1, f2 } end
        end
        -- (1.9.3) the game buttons of each section (Casino: three, Party Games: three with Chess), each name inside
        -- its button, side by side, before the bar starts
        for _, list in ipairs({ { "slots", "blackjack", "solitaire" }, { "deathroll", "rps", "chess" } }) do
        local prev
        for _, k in ipairs(list) do
          local btn = cv.viewBtns[k]
          local l, t, r, b = _rel(btn, cv)
          if not l then _bad("game button " .. k .. " isn't placed")
          else
            local fs = { gFont = "GameFontNormal", text = btn.text }
            if _geomTextW(fs) > (r - l) - 8 then _bad(string.format("the %s button's name (%.0f px) is wider than the button (%.0f)", k, _geomTextW(fs), r - l)) end
            local bl = _rel(cv.limits, cv)
            if bl and r > bl - 4 then _bad(string.format("the %s button (ends at %.0f) runs into the bar (from %.0f)", k, r, bl)) end
            if prev and l < prev + 2 then _bad(string.format("the %s button runs into the one before it", k)) end
            prev = r
          end
        end
        end
      end
      T.SolDailyInfo = realInfo
      T.db.ui.winCompact = nil; T.window:ApplyLayout(); cv:SetView("slots")
    """)
    sol = ev("_sol")
    # (whole: every word, at most closer together)
    for k in ("a new player", "everyday numbers", "the Daily Deal, playing"):
        ck(" ".join(sol[k][1].split()) == " ".join(sol[k][3].split()) and " ".join(sol[k][2].split()) == " ".join(sol[k][4].split()),
           "Solitaire's header whole at %s: %r" % (k, [sol[k][1], sol[k][2]]))
    ck(sol["everyday numbers"][1] == "Solitaire level 23   Win streak 4   |cff40ff40Today's Daily Deal: Medium, not played yet|r"
       and sol["everyday numbers"][2] == "Classic: Played 412   Won 187 (45%)   Best streak 9   Best time 4:05   Fewest moves 98",
       "Solitaire's header: %r" % [sol["everyday numbers"][1], sol["everyday numbers"][2]])
    ck("Daily streak 365" in sol["the Daily Deal, playing"][1] and sol["the Daily Deal, playing"][2].startswith("Daily Deal: Played 365"),
       "the Daily Deal's header: %r" % [sol["the Daily Deal, playing"][1], sol["the Daily Deal, playing"][2]])
    big = sol["the biggest numbers"]
    ck(big[2] != big[4] and "Played %s" % n(99999) in big[2] and "Best streak %s" % n(9999) in big[2] and "Fewest moves 999" in big[2], "Solitaire's biggest numbers, shorter: %r" % big[2])
    ck(not any("!" in x or "\u2014" in x for v in sol.values() for x in v.values()), "Solitaire's header is plain text")

    bar = ev("_bar")
    shot = bar["the screenshot"]
    ck(shot[2] == "Played 18   Total bet %s   Paid back %s   Net |cffff6060-%s|r   Biggest win %s" % (n(81640), n(61880), n(19760), n(10000)),
       "the screenshot's stats, whole: %r" % shot[2])
    ck(shot[1] == "Bets: 10 to %s TapCoins |cff999999(at most half your TapCoins)|r   |cff40ff40Lucky play left today: %s|r" % (n(80000), n(2500)),
       "the bets line with lucky play: %r" % shot[1])
    ck(bar["the screenshot, lucky play back tomorrow"][1].endswith("Lucky play: back tomorrow|r"),
       "lucky play back tomorrow, whole: %r" % bar["the screenshot, lucky play back tomorrow"][1])
    big = bar["big numbers"]
    ck("Lucky play left today" in big[1] and "Bets: 10 to" in big[1], "big numbers, the bets line: %r" % big[1])
    ck("Played %s " % n(1234567) in big[2] and "Total bet 987.65M" in big[2] and "Biggest win 123.46M" in big[2], "big numbers in short: %r" % big[2])
    ck("You need at least 20 TapCoins" in bar["a loss"][1], "too few TapCoins: %r" % bar["a loss"][1])
    # the stats tooltip and the other callers keep the whole line, lucky play at its end
    ck(ev("T:CasinoStatsLine('slots')").endswith("Lucky play: back tomorrow|r") or "Lucky play left today" in ev("T:CasinoStatsLine('slots')"),
       "the whole stats line: %r" % ev("T:CasinoStatsLine('slots')"))

    # blackjack: a hand in play and its result, the longest result
    ex(r"""
      for k, v in pairs({ played = 0, wagered = 0, won = 0, biggest = 0 }) do C.blackjack[k] = v end
      cv:SetView("blackjack"); local B = cv.bj
      T.db.coins = 200000; C.bet = 40000; C.bj = nil
      T.bjTestStack = { 8, 9, 8, 7 }; B:Deal(); T.bjTestStack = nil
      for k = 1, 60 do _update(0.05) end
      _scan("blackjack, a hand in play", cv.bjBox)
      B:Action("stand"); for k = 1, 80 do _update(0.05) end
      _scan("blackjack, the result", cv.bjBox)
      local st = { pay = 160000, staked = 80000, hands = { { result = "push", tieWin = true }, { result = "win" } } }
      local long = T.BJResultText(st)
      _bjLong = long
      for _, t in ipairs({ long, "Dealer busts. Hand 1: blackjack, hand 2: blackjack. You win 160,000 TapCoins" }) do
        -- the view's own setter: a hand that ends shows st.text
        local real = T.BJState
        T.BJState = function() return { id = -1, text = t, pay = 1, staked = 0, hands = {}, dealer = {}, phase = "done", bet = 1 } end
        B:ShowResult(true)
        T.BJState = real
        _fits("blackjack result " .. t, B.result, 830)
        _scan("blackjack result " .. t, cv.bjBox)
      end
    """)
    ck("Hand 1: push, hand 2: win. Lucky odds: the tie goes to you" in ev("_bjLong"), "the long blackjack result: %r" % ev("_bjLong"))

    # death roll and rock paper scissors, against the house and with a friend
    ex(r"""
      cv:SetView("deathroll")
      local v = T.DR.UI.views[1]
      for _, game in ipairs({ "dr", "rps" }) do
        for _, mode in ipairs({ "house", "friend" }) do
          v:SetGame(game); v:SetMode(mode); v:Refresh(true)
          _scan(game .. " (" .. mode .. ")", cv.deathroll)
        end
      end
      -- games played to the end at a 40,000 bet: the win and loss lines wrap between the cats, clear of the buttons
      T.db.coins = 2000000; C.bet = 40000
      T.db.deathRoll.howSeen = { dr = true, rps = true }
      v:SetGame("dr"); v:SetMode("house"); v:Refresh(true)
      _drEnds = 0
      for g = 1, 4 do
        for step = 1, 40 do
          v:Action(); for k = 1, 30 do _update(0.1) end; v:Refresh(true)
          _scan("death roll game " .. g .. ", " .. tostring(v.status.text):sub(1, 60), cv.deathroll)
          if tostring(v.action.text) == "Play again" then _drEnds = _drEnds + 1; break end
        end
      end
      v:SetGame("rps"); v:Refresh(true)
      for i = 1, 9 do
        v:Pick(({ "rock", "paper", "scissors" })[i % 3 + 1]); for k = 1, 40 do _update(0.1) end; v:Refresh(true)
        _scan("rock paper scissors round " .. i .. ", " .. tostring(v.status.text):sub(1, 60), cv.deathroll)
      end
      v:SetGame("dr"); v:SetMode("house"); v:Refresh(true)
      cv:SetView("slots")
    """)

    ck(ev("_drEnds") >= 3, "death roll games played to the end: %d" % ev("_drEnds"))

    # (1.9.3) the Party Games section: the banner's strip (22 high, the games' width) between the header lines and the
    # arena, the arena under it and inside the page; the Casino / Party Games switch under the sign's title on the
    # sign (full), or beside the sign as two bigger buttons (compact), the two never touching
    ex(r"""
      _party = 0
      for _, layout in ipairs({ "full", "narrow", "compact" }) do
        local u = T.db.ui
        u.winCompact = layout == "compact" or nil
        u.winPaneHidden = layout == "narrow" or nil
        T.window:ApplyLayout(); cv:SetView("party")
        local tag = "Party Games (" .. layout .. ")"
        local sl, st, sr, sb = _rel(cv.bannerSlot, cv)
        local dl, dt, dr, db = _rel(cv.deathroll, cv)
        local _, _, _, lb = _rel(cv.stats, cv)
        if not (sl and dl and lb) then _bad(tag .. ": the strip, the arena or the stats line isn't placed")
        else
          if math.abs((sb - st) - 22) > 0.5 or math.abs((sr - sl) - 870) > 0.5 then _bad(string.format("%s: the banner strip is %.0f x %.0f", tag, sr - sl, sb - st)) end
          if st < lb - 0.5 then _bad(string.format("%s: the banner strip (from %.0f) runs into the stats line (to %.0f)", tag, st, lb)) end
          if dt < sb + 1.5 then _bad(string.format("%s: the arena (from %.0f) runs into the banner strip (to %.0f)", tag, dt, sb)) end
          if db > 494 - 4 or math.abs(dl - sl) > 0.5 or math.abs(dr - sr) > 0.5 then _bad(string.format("%s: the arena (%.0f..%.0f, %.0f..%.0f) isn't under the strip, inside the page", tag, dl, dr, dt, db)) end
        end
        if not cv.bannerSlot:IsShown() then _bad(tag .. ": the banner strip is hidden") end
        local gl, gt, gr, gb = _rel(cv.sign, cv)
        local al, at, ar, ab = _rel(cv.sectionBtns.casino, cv)
        local pl, pt, pr, pb = _rel(cv.sectionBtns.party, cv)
        if not (gl and al and pl) then _bad(tag .. ": the sign or the switch isn't placed")
        else
          if ar > pl - 2 then _bad(string.format("%s: the switch's buttons touch (%.0f, %.0f)", tag, ar, pl)) end
          if layout == "compact" then
            if al < gr + 4 or pr > 888 - 4 or at < gt or pb > gb then _bad(string.format("%s: the switch (%.0f..%.0f, %.0f..%.0f) isn't beside the sign (%.0f..%.0f, %.0f..%.0f)", tag, al, pr, at, pb, gl, gr, gt, gb)) end
          else
            if al < gl + 8 or pr > gr - 8 or at < gt + 20 or pb > gb - 8 then _bad(string.format("%s: the switch (%.0f..%.0f, %.0f..%.0f) isn't on the sign (%.0f..%.0f, %.0f..%.0f)", tag, al, pr, at, pb, gl, gr, gt, gb)) end
          end
          for _, b in ipairs({ cv.sectionBtns.casino, cv.sectionBtns.party }) do
            local fs = { gFont = layout == "compact" and "GameFontNormalHuge" or "GameFontNormal", text = b.text }
            local l, t, r = _rel(b, cv)
            if _geomTextW(fs) > (r - l) - 8 then _bad(string.format("%s: the %s button's name (%.0f px) is wider than the button (%.0f)", tag, tostring(b.text), _geomTextW(fs), r - l)) end
          end
        end
        _scan(tag .. ", the arena", cv.deathroll)
        _party = _party + 1
      end
      T.db.ui.winCompact, T.db.ui.winPaneHidden = nil, nil; T.window:ApplyLayout(); cv:SetView("slots")
    """)
    ck(ev("_party") == 3, "Party Games layouts checked: %d" % ev("_party"))

    # the Boosts page: the widest results one after another, and Lucky Respin taken away again
    ex(r"""
      local keys = {}
      for _, b in ipairs(T.TEST_BOOSTS) do keys[b.key] = b end
      _boost = {}
      C.respin = 1
      for i = 1, 3 do keys.slotswide.fn(T); _boost[i] = S.result.text .. " | " .. S.resultSub.text end
      keys.norespin.fn(T); cv:Refresh(true)
      _boost.respin = S.respinBtn:IsShown() and not S.respinNote:IsShown()
    """)
    boost = ev("_boost")
    ck("Three yarn balls" in boost[1] and "Three cats" in boost[2] and "Two yarn balls" in boost[3] and "Pays 2x: %s back" % n(20000) in boost[3],
       "the widest results boost: %r" % [boost[1], boost[2], boost[3]])
    ck(boost["respin"], "No Lucky Respin brings the button back")

    bad = list(ev("_fails").values())
    for m in bad[:25]: fails.append(m)
    if len(bad) > 25: fails.append("... and %d more" % (len(bad) - 25))
    assert not fails, "casino layout: " + "; ".join(fails)
    print("casino layout section: all checks passed (slots %d layouts x results, the top bar, Solitaire's header and each section's game buttons, blackjack, death roll, rock paper scissors, the Party Games strip and switch at %.2f of the font size a letter)"
          % (ev("_slotsRuns"), WIDE))


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(HERE, ".."))
    import test_harness
    check(int(os.environ.get("TCF_SEED", "1")), test_harness.load_addon)
