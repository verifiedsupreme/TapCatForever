# 1.8.0: Sayge's Promise says where its count starts again. A Legendary sets the Legendary counter to 0 and
# every later card in the same deal counts again, so a 100-card deal with a Legendary at card 57 leaves the
# counter at 43. The deck remembers where the last Legendary and the last Epic or better landed
# (f.pity.lastLeg / lastEpic = { at, of, t }), and Sayge's Promise (its line and, 1.9.1, the lantern meter's one
# tooltip with all three counts) and the
# line under the deal say so. Checked here: the counter is n - k after a Legendary at card k of n (forced
# rolls, and real rolls replayed); the panel line, the tooltips and the deal's line say it; nothing is said
# when the Legendary was the deal's last card, once another card is drawn, or after a test boost moves the
# counter; a Reading and a Deck Box are card 1 of 1; junk in the save is repaired; the words fit the panel.
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


# GameFontNormal (12 px): a rough, generous width in pixels (tools/test_harness.py's est_width)
def est_width(text):
    w = 0.0
    for ch in text:
        if ch in "il.,'|": w += 3.5
        elif ch in "fjrt ": w += 4.5
        elif ch in "mw": w += 10
        elif ch in "MW": w += 11.5
        elif ch.isupper(): w += 8.5
        elif ch.isdigit(): w += 7
        else: w += 6.8
    return w

PRELUDE = r'''
  local T = TapCatForever
  local F = T.FAIRE
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  T:SetClass("MAGE")
  T.db.ui.testMode = true
  T.db.ui.sound = false
  geterrorhandler = function() return function(e) fails[#fails + 1] = "a step broke: " .. tostring(e) end end
  local function tipOf(o)
    local lines = {}
    local add = GameTooltip.AddLine
    GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
    local ok, err = pcall(o.scripts.OnEnter, o)
    GameTooltip.AddLine = add
    if not ok then fails[#fails + 1] = "a tooltip broke: " .. tostring(err) end
    return table.concat(lines, "\n")
  end
  -- the rarity of each card in the next deal: plan[i] for card i (the stream is still read as usual)
  local realRoll = T.FaireRollRarity
  local plan, k = nil, 0
  T.FaireRollRarity = function(o, u)
    k = k + 1
    if plan then return plan[k] or 1 end
    return realRoll(o, u)
  end
  local function deal(n, p)
    plan, k = p, 0
    local out = T:FaireDraw(n)
    plan = nil
    return out
  end
  -- every 5th card a Rare (so the Rare counter stays sensible), the rest Common, then the given rarities
  local function planOf(n, at)
    local p = {}
    for i = 1, n do p[i] = i % 5 == 0 and 3 or 1 end
    for i, r in pairs(at) do p[i] = r end
    return p
  end
  T:ToggleWindow()
  local v = T.window.faireView
  T:ShowFaire("table")
  local pz = v.pages.table.pity
  local function panel() v:Update(); return pz.line.text end
  local rf = function() return T.FaireRevealFrame end
  local function revealLine() local f = rf(); if f and f.shown then f:SkipToEnd() end; return f and f.odds:GetText() or "" end
'''


def check(seed, load_addon):
    fails = []

    def ck(c, m):
        if not c:
            fails.append(m)

    lua = load_addon()
    lua.execute("math.randomseed(%d)" % (seed % 2147483647))
    r = lua.execute(PRELUDE + r'''
      local f = T:FaireState()
      f.tickets = 1e6
      _texts = {}

      -- a 100-card deal: Legendary at card 57, Epics at 80 and 95
      deal(100, planOf(100, { [57] = 5, [80] = 4, [95] = 4 }))
      ck(f.pity.l == 43 and f.pity.e == 5, "the counters after the deal: " .. f.pity.l .. ", " .. f.pity.e)
      ck(f.pity.lastLeg and f.pity.lastLeg.at == 57 and f.pity.lastLeg.of == 100 and type(f.pity.lastLeg.t) == "number", "the last Legendary is remembered")
      ck(f.pity.lastEpic and f.pity.lastEpic.at == 95 and f.pity.lastEpic.of == 100, "the last Epic or better is remembered")
      local o = T:FaireOdds()
      local leg = "Your last Legendary was card 57 of a 100-card deal, so the 43 cards after it already count toward the next one."
      local epic = "Your last Epic or better was card 95 of a 100-card deal, so the 5 cards after it already count toward the next one."
      ck(o.legSince == leg, "the Legendary words: " .. tostring(o.legSince))
      ck(o.epicSince == epic, "the Epic words: " .. tostring(o.epicSince))
      ck(o.line:find("Next draw: Legendary", 1, true) and not o.line:find("Your last", 1, true), "the Odds page's line is unchanged")
      local line = panel()
      ck(line == leg .. " " .. o.featured, "the panel says where the count starts again: " .. tostring(line))
      _texts[#_texts + 1] = line
      -- (1.9.1) the lantern meter's one tooltip (on the meter and on its "?") has all three counts and both lines
      local tip = tipOf(pz.help)
      ck(tip == tipOf(pz), "the meter and its ? show the same tooltip")
      ck(tip:find(leg, 1, true) and tip:find("Legendary: 43 of " .. F.LEG_HARD, 1, true), "the meter's tooltip, Legendary: " .. tip)
      ck(tip:find(epic, 1, true) and tip:find("Epic or better: 5 of " .. F.EPIC_HARD, 1, true), "the meter's tooltip, Epic: " .. tip)
      local rl = revealLine()
      ck(rl:find("^Sayge's Promise starts again from your Legendary: 43 cards since%. Epic or better within 25 draws, your next Legendary"), "the line under the deal: " .. rl)
      _texts[#_texts + 1] = rl

      -- one more card: the last deal had no Legendary, so nothing more is said
      deal(1, { 1 })
      ck(f.pity.l == 44, "one more card counts")
      ck(T:FaireOdds().legSince == nil and T:FaireOdds().epicSince == nil and panel() == T:FaireOdds().line, "after another card the panel shows the usual line")
      ck(not tipOf(pz.help):find("Your last", 1, true), "and the tooltip says nothing more")

      -- a Legendary as the deal's last card: the counter is 0 and nothing is said
      deal(5, planOf(5, { [5] = 5 }))
      ck(f.pity.l == 0 and f.pity.e == 0 and f.pity.lastLeg.at == 5 and f.pity.lastLeg.of == 5, "a Legendary last: the counter is 0")
      o = T:FaireOdds()
      ck(o.legSince == nil and o.epicSince == nil and panel() == o.line and o.dealLine == o.line, "nothing to say when the Legendary was the last card")
      ck(not tipOf(pz.help):find("Your last", 1, true), "no tooltip words either")
      ck(revealLine() == o.line, "the line under that deal is the usual one")

      -- an Epic part way through: the Epic tooltip and a few words under the deal, the panel line as usual
      deal(10, planOf(10, { [4] = 4 }))
      o = T:FaireOdds()
      ck(f.pity.e == 6 and o.legSince == nil and panel() == o.line, "an Epic alone leaves the panel line alone")
      ck(o.epicSince == "Your last Epic or better was card 4 of a 10-card deal, so the 6 cards after it already count toward the next one.", "Epic words: " .. tostring(o.epicSince))
      rl = revealLine()
      ck(rl:find("Epic or better within 24 draws (6 cards since your last one), your next Legendary", 1, true), "the Epic words under the deal: " .. rl)
      _texts[#_texts + 1] = rl

      -- one card after it: singular words
      deal(100, planOf(100, { [99] = 5 }))
      o = T:FaireOdds()
      ck(f.pity.l == 1 and o.legSince == "Your last Legendary was card 99 of a 100-card deal, so the card after it already counts toward the next one.", "one card after: " .. tostring(o.legSince))
      ck(revealLine():find("^Sayge's Promise starts again from your Legendary: 1 card since%."), "one card since")
      f.pity.guar = true
      _texts[#_texts + 1] = panel()
      f.pity.guar = nil
      _texts[#_texts + 1] = panel()

      -- a Legendary early in a deal: the cards after it reach the climb, so the line under the deal keeps
      -- the next draw's raised Legendary chance (the reveal has no meter to show it)
      deal(100, planOf(100, { [20] = 5, [45] = 4, [70] = 4, [95] = 4 }))
      o = T:FaireOdds()
      ck(f.pity.l == 80 and o.legSince and o.legSince:find("card 20 of a 100-card deal", 1, true), "a Legendary at card 20: " .. f.pity.l)
      rl = revealLine()
      ck(rl:find("^Next draw: Legendary 60%.5%% %(80 cards since your last one%), Epic or better within 25 draws, your next Legendary"), "the raised chance under the deal: " .. rl)
      ck(o.dealLine == rl, "the reveal shows dealLine")
      _texts[#_texts + 1] = rl
      deal(100, planOf(100, { [12] = 5, [40] = 4, [70] = 4, [95] = 4 }))
      rl = revealLine()
      ck(f.pity.l == 88 and rl:find("^Next draw: Legendary 100%.0%% %(88 cards since your last one%)"), "a sure Legendary next stays under the deal: " .. rl)
      _texts[#_texts + 1] = rl

      -- a test boost moves the counter: the words go (they'd no longer be true)
      ck(T:TestBoost("fairelegpity") and f.pity.l == 85 and T:FaireOdds().legSince == nil, "the Legendary pity boost still works and clears the words")
      deal(100, planOf(100, { [30] = 4 }))
      ck(T:TestBoost("faireepicpity") and f.pity.e == 29 and T:FaireOdds().epicSince == nil, "the Epic pity boost still works and clears the words")

      -- a Reading and a Deck Box are card 1 of 1
      T:FaireAddDeckBox(1)
      plan, k = { 5 }, 0
      T:FaireOpenDeckBox()
      plan = nil
      ck(f.pity.lastLeg.at == 1 and f.pity.lastLeg.of == 1 and f.pity.lastEpic.of == 1 and f.pity.l == 0, "a Deck Box Legendary is card 1 of 1")
      ck(T:FaireOdds().legSince == nil, "and needs no words")
      local s = rf(); if s and s.shown then s:SkipToEnd() end
      f.readingDay = ""
      plan, k = { 4, 1, 1 }, 0
      local rd = T:FaireReading()
      plan = nil
      ck(rd and rd[1].r == 4 and f.pity.lastEpic.at == 1 and f.pity.lastEpic.of == 1 and f.pity.e == 0, "a Reading's Epic is card 1 of 1")
      s = rf(); if s and s.shown then s:SkipToEnd() end

      -- real rolls, replayed: the counter is always the cards after the last Legendary
      for trial = 1, 12 do
        f.pity.l, f.pity.e, f.pity.r = F.LEG_HARD - 20 - trial * 5, 0, 0
        local out = deal(100)
        local K
        for i, res in ipairs(out) do if res.r == 5 then K = i end end
        ck(K and f.pity.l == 100 - K and f.pity.lastLeg.at == K and f.pity.lastLeg.of == 100, "replay " .. trial .. ": Legendary at " .. tostring(K) .. ", counter " .. f.pity.l)
        o = T:FaireOdds()
        if K and K < 100 then
          ck(o.legSince and o.legSince:find(string.format("card %d of a 100-card deal", K), 1, true), "replay " .. trial .. ": the words")
        else
          ck(o.legSince == nil, "replay " .. trial .. ": no words for a last card")
        end
        local E
        for i, res in ipairs(out) do if res.r >= 4 then E = i end end
        ck(f.pity.e == 100 - E and f.pity.lastEpic.at == E, "replay " .. trial .. ": the Epic counter")
        s = rf(); if s and s.shown then s:SkipToEnd() end
      end

      -- junk in the save is repaired
      for _, junk in ipairs({ "x", 5, { at = "a" }, { at = 500, of = 900, t = "y" }, { at = 0 / 0, of = 3 }, { at = 7, of = 2 } }) do
        T.db.faire.pity.lastLeg, T.db.faire.pity.lastEpic = junk, junk
        T.faireChecked = nil
        local ok, err = pcall(function()
          local g = T:FaireState()
          local function good(x) return x == nil or (type(x) == "table" and x.at >= 1 and x.at <= x.of and x.of <= F.DEAL_MAX and x.t >= 0) end
          ck(good(g.pity.lastLeg) and good(g.pity.lastEpic), "junk repaired: " .. tostring(junk))
          T:FaireOdds()
          T.FaireSinceText(g.pity, "l"); T.FaireSinceText(g.pity, "e", true)
        end)
        ck(ok, "junk broke something: " .. tostring(err))
      end
      return table.concat(fails, "\n")
    ''')
    if r:
        fails.extend(r.split("\n"))

    # the words fit: the panel's line is 512 px wide with room for two lines (GameFontHighlightSmall, about
    # 10/12 of est_width's 12 px), the line under a deal two lines of the grid's 420 px
    texts = lua.eval("_texts")
    for i in range(1, len(texts) + 1):
        t = texts[i]
        if t.startswith("Your last"):
            ck(est_width(t) * 10 / 12 <= 2 * 512, "the panel line fits two lines: %d px: %s" % (est_width(t) * 10 / 12, t))
        else:
            ck(est_width(t) * 10 / 12 <= 2 * 420, "the deal line fits two lines: %d px: %s" % (est_width(t) * 10 / 12, t))
        ck("!" not in t and "—" not in t and "test" not in t.lower(), "the text rules: " + t)

    assert not fails, "faire promise section:\n  " + "\n  ".join(fails)
    print("faire promise section (a Legendary at card k of n leaves n - k, the panel line, the tooltips and the deal's line"
          " say so, nothing for a last card or once more is drawn, Reading and Deck Box, boosts, replays, junk, widths): all checks passed")
