# 1.9.1: the welcome back card (WelcomeBack.lua). One card that gathers what happened while you were away:
# the daily treat, every cat's professions, the fishing buddy, the garden, expeditions that came home (and
# Repeat ones sent again), a companion's present, the Ticket Jar, chests, and rows other parts add with
# TCF:AwayAdd (auto fishing, the mine's diggers). It shows the first time the window opens after a login
# of 5 minutes or more away (or after the window was closed 2 hours while playing), never on its own at
# login, never twice for the same stretch. The old "While you were away" chat lines are gone.
# Run on its own:  python3 tools/tests/test_welcome_back.py [seed]
import os, sys

def ck(c, m):
    if not c: raise AssertionError("welcome back: " + m)

SETUP = r'''
  local T = TapCatForever
  T.db.welcomed = true
  if T.welcome then T.welcome:Hide() end
  -- two cats with helpers: the Mage (played) and the Warrior, both away 8 hours
  T:SetClass("WARRIOR")
  local w = T:ProfState()
  local wf = T:MainProf()
  w.ops[wf][1].n = 20; w.ops[wf][1].mgr = true
  T:SetClass("MAGE")
  local m = T:ProfState()
  local mf = T:MainProf()
  m.ops[mf][1].n = 20; m.ops[mf][1].mgr = true
  m.ops[mf][2].n = 5; m.ops[mf][2].mgr = true
  -- the Mage fishes too: a buddy whose every catch is a bottle (Prize Tickets for the Ticket Jar)
  m.renownEver = 60; m.lifetime = math.max(m.lifetime, 1e15); m.runEarned = m.lifetime
  m.fish = { spot = 1, buddy = 1, bp = 0 }
  T.FISH_ODDS.buddyTreasure = 1
  -- an expedition that came home while away, and one with Repeat on
  for _, c in ipairs({ "WARRIOR", "ROGUE", "MAGE", "PRIEST", "HUNTER", "DRUID" }) do local d = T:CD(c); d.level = math.max(d.level or 1, 20) end
  T.db.expeditions = { active = {} }
  assert(T:StartExpedition("elwynn", { "WARRIOR", "ROGUE", "MAGE" }))
  assert(T:StartExpedition("westfall", { "PRIEST", "HUNTER", "DRUID" }))
  local st = T.db.expeditions
  st.active[2].rep = true
  local away = 8 * 3600
  for _, ex in ipairs(st.active) do ex.start = time() - away; ex.finish = time() - away + 900 end
  -- 8 hours away: the game last ran then, every cat was last counted then, and a new day began
  T.db.awaySeen = time() - away
  m.last = time() - away; w.last = time() - away
  T.db.daily.last = ""
  T.db.away = nil
'''

def check(seed, load_addon):
    lua = load_addon()
    lua.execute("_seed = %d; math.randomseed(_seed)" % seed)
    # the game's own BreakUpLargeNumbers puts in the commas; the mock's doesn't, so TCF.Commas does it here
    lua.execute("BreakUpLargeNumbers = nil")
    lua.execute(SETUP)
    # 1. log in again 8 hours later: nothing in chat, nothing on screen, the card waits for the window
    r = lua.execute(r'''
      local T = TapCatForever
      local c0, s0 = #_chat, #_shown
      local wl0 = T:ProfState("WARRIOR").lifetime
      _fire("PLAYER_LOGIN")
      T.FISH_ODDS.buddyTreasure = 0.0015
      local a = T.db.away
      local rows = {}
      for k in pairs(a and a.rows or {}) do rows[#rows + 1] = k end
      table.sort(rows)
      return { chat = #_chat - c0, chatLast = _chat[#_chat], shown = #_shown - s0, shownLast = _shown[#_shown],
               due = a and a.due, rows = table.concat(rows, " "), card = TapCatForeverWelcomeBack ~= nil and TapCatForeverWelcomeBack:IsShown(),
               warrior = T:ProfState("WARRIOR").lifetime > wl0, active = #T.db.expeditions.active,
               repSent = T.db.expeditions.active[#T.db.expeditions.active] and T.db.expeditions.active[#T.db.expeditions.active].key }
    ''')
    ck(r.chat == 0, "nothing in chat at login: %s" % r.chatLast)
    ck(r.shown == 0, "nothing on screen at login: %s" % r.shownLast)
    ck(r.due, "the card is due")
    ck(not r.card, "never shown on its own at login")
    for k in ("daily", "professions", "fishing", "expeditions", "tickets"):
        ck(k in r.rows.split(), "a %s row: %s" % (k, r.rows))
    ck(r.warrior, "the Warrior's helpers worked while away too")
    ck(r.active == 2 and r.repSent == "westfall", "the Repeat trip went again at login, the other waits to be claimed (%d, %s)" % (r.active, r.repSent))
    # 2. the window opens: the card, with its rows in order, plain words and numbers with commas
    r = lua.execute(r'''
      local T = TapCatForever
      T:ToggleWindow()
      T.window.awayWatch.scripts.OnShow(T.window.awayWatch)
      local f = TapCatForeverWelcomeBack
      local out = { shown = f and f:IsShown(), title = f and f.title:GetText(), sub = f and f.sub:GetText(), rows = {}, texts = {}, btns = {} }
      for i, rf in ipairs(f and f.rows or {}) do
        if rf:IsShown() then
          out.rows[#out.rows + 1] = rf.name:GetText()
          out.texts[#out.texts + 1] = rf.text:GetText()
          out.btns[#out.btns + 1] = rf.btn:IsShown() and rf.btn:GetText() or "-"
        end
      end
      out.veil = f and f.veil:IsShown()
      out.scale = f and f.cardScale
      out.away = T.db.away == nil
      return out
    ''')
    lst = lambda t: [t[k] for k in range(1, len(t) + 1)]
    rows, texts, btns = lst(r.rows), lst(r.texts), lst(r.btns)
    ck(r.shown and r.title == "Welcome back" and r.veil, "the card shows over a dimmed window")
    ck("8 hours" in r.sub, "says how long: %s" % r.sub)
    ck(rows[0] == "Daily treat" and rows.index("Professions") < rows.index("Fishing buddy") < rows.index("Expeditions") < rows.index("Ticket Jar"),
       "rows in order: %r" % rows)
    by = dict(zip(rows, texts))
    ck("Trade Gold" in by["Professions"] and "Mage" in by["Professions"] and "Warrior" in by["Professions"], "every cat's Trade Gold: %s" % by["Professions"])
    ck(by["Fishing buddy"].startswith("Your fishing buddy found") and "Prize Tickets" in by["Fishing buddy"], "the fishing buddy: %s" % by["Fishing buddy"])
    ck("Scout Elwynn Forest is home" in by["Expeditions"] and "Westfall Bounty Hunt came home" in by["Expeditions"] and "set out again" in by["Expeditions"],
       "expeditions: %s" % by["Expeditions"])
    ck(by["Ticket Jar"].startswith("Your Ticket Jar filled up: "), "the Ticket Jar: %s" % by["Ticket Jar"])
    ck(by["Daily treat"].startswith("+") and "TapCoins" in by["Daily treat"] and "streak" in by["Daily treat"], "the daily treat: %s" % by["Daily treat"])
    ck(dict(zip(rows, btns))["Expeditions"] == "Claim", "Expeditions has a Claim button")
    for t in texts + [r.sub]:
        ck("!" not in t and "—" not in t, "plain words: %s" % t)
        import re
        for num in re.findall(r"(?<![\d.])\d{4,}(?![\d.])", re.sub(r"\|c[0-9a-fA-F]{8}", "", t)):
            raise AssertionError("welcome back: a number without commas: %s in %s" % (num, t))
    ck(r.away, "the stretch is over once the window opened")
    ck(r.scale > 1, "a little bigger in the wide window")
    # 3. never twice: close and open again
    r = lua.execute(r'''
      local T = TapCatForever
      local f = TapCatForeverWelcomeBack
      f.done.scripts.OnClick(f.done)
      local closed = not f:IsShown()
      T.window:Hide(); T.window.awayWatch.scripts.OnHide(T.window.awayWatch)
      T.window:Show(); local again = T:AwayWindowOpened()
      return { closed = closed, again = again, shown = f:IsShown() }
    ''')
    ck(r.closed and not r.again and not r.shown, "Close closes it, and it doesn't come back for the same stretch")
    # 4. a short stretch (a few minutes with the window closed) shows nothing and is forgotten;
    #    a /reload (a login seconds later) isn't due either
    r = lua.execute(r'''
      local T = TapCatForever
      T.window:Hide(); T.window.awayWatch.scripts.OnHide(T.window.awayWatch)
      T:AwardChest("strong", "Test")
      T.window:Show(); local shown = T:AwayWindowOpened()
      T.window:Hide(); T.window.awayWatch.scripts.OnHide(T.window.awayWatch)
      T.db.awaySeen = time() - 20
      _fire("PLAYER_LOGIN")
      local due = T.db.away and T.db.away.due
      T.window:Show(); local shown2 = T:AwayWindowOpened()
      return { shown = shown, due = due, shown2 = shown2, gone = T.db.away == nil }
    ''')
    ck(not r.shown and not r.due and not r.shown2 and r.gone, "a short stretch or a /reload shows no card")
    # 5. a long while with the window closed in play (2 hours or more): the card, with what changed since
    r = lua.execute(r'''
      local T = TapCatForever
      T.window:Hide(); T.window.awayWatch.scripts.OnHide(T.window.awayWatch)
      T.db.away.from = time() - 3 * 3600
      T:AwardChest("heroic", "Test")
      T:AwardChest("heroic", "Test")
      T.window:Show(); local shown = T:AwayWindowOpened()
      local f = TapCatForeverWelcomeBack
      local chests
      for _, rf in ipairs(f.rows) do if rf:IsShown() and rf.name:GetText() == "Chests" then chests = rf.text:GetText() end end
      if f:IsShown() then f:Hide() end
      return { shown = shown, chests = chests }
    ''')
    import re
    plain = re.sub(r"\|c[0-9a-fA-F]{8}|\|r", "", r.chests or "")
    ck(r.shown and "2 Heroic Caches" in plain, "a long stretch in play shows its chests: %s" % plain)
    # 6. one call feeds the card (auto fishing, the mine's diggers): rows add up, the window open says no,
    #    the order sits between the built-in rows, the button opens its place
    r = lua.execute(r'''
      local T = TapCatForever
      local refused = T:AwayAdd("autofish", { title = "Auto fishing" }, "Nothing.")
      T.window:Hide(); T.window.awayWatch.scripts.OnHide(T.window.awayWatch)
      local a1 = T:AwayAdd("autofish", { title = "Auto fishing", icon = "Trade_Fishing", order = 32, open = "professions", lead = "Your cat reeled in " },
        { { n = 1200, one = "fish", many = "fish" }, { n = 2500000, one = "Trade Gold", gold = true } })
      local a2 = T:AwayAdd("autofish", nil, { { n = 300, one = "fish", many = "fish" } })
      T:AwayAdd("minediggers", { title = "Your diggers", icon = "Trade_Mining", open = "mine", lead = "Your diggers brought up " },
        { { n = 1, one = "Copper Ore", many = "Copper Ore" }, { n = 3, one = "Rough Stone", many = "Rough Stone" } })
      T.db.away.due = true
      T.window:Show(); T:AwayWindowOpened()
      local f = TapCatForeverWelcomeBack
      local out = {}
      for _, rf in ipairs(f.rows) do if rf:IsShown() then out[rf.name:GetText()] = rf.text:GetText() end end
      local order = {}
      for _, rf in ipairs(f.rows) do if rf:IsShown() then order[#order + 1] = rf.name:GetText() end end
      -- the diggers' button opens the mine
      local opened
      local om = T.OpenMine
      T.OpenMine = function() opened = true end
      for _, rf in ipairs(f.rows) do if rf:IsShown() and rf.name:GetText() == "Your diggers" then rf.btn.scripts.OnClick(rf.btn) end end
      T.OpenMine = om
      return { refused = refused, a1 = a1, a2 = a2, fish = out["Auto fishing"], dig = out["Your diggers"], order = table.concat(order, "|"),
               opened = opened, closed = not f:IsShown() }
    ''')
    ck(r.refused is False and r.a1 and r.a2, "AwayAdd: refused while the window is open, taken while it is closed")
    ck(r.fish == "Your cat reeled in 1,500 fish and 2.5M Trade Gold." or r.fish.startswith("Your cat reeled in 1,500 fish and "), "amounts add up: %s" % r.fish)
    ck(r.dig == "Your diggers brought up 1 Copper Ore and 3 Rough Stone.", "the diggers' row: %s" % r.dig)
    ck(r.opened and r.closed, "a row's button closes the card and opens its place")
    # 7. the compact window: fewer rows, its own size; notices from the login catch-up join the card
    r = lua.execute(r'''
      local T = TapCatForever
      T.window:Hide(); T.window.awayWatch.scripts.OnHide(T.window.awayWatch)
      T.window:SetCompact(true)
      for i = 1, 9 do T:AwayAdd("extra" .. i, { title = "Extra " .. i, order = 80 + i }, "Line " .. i .. ".") end
      T.db.away.due = true
      T.window:Show(); T:AwayWindowOpened()
      local f = TapCatForeverWelcomeBack
      local n = 0
      for _, rf in ipairs(f.rows) do if rf:IsShown() then n = n + 1 end end
      local out = { n = n, more = f.more:GetText(), scale = f.cardScale }
      f:Hide(); T.window:SetCompact(false)
      -- a notice during the login catch-up waits for the card when it is due
      T.window:Hide(); T.window.awayWatch.scripts.OnHide(T.window.awayWatch)
      T.db.awaySeen = time() - 3600
      local ws = T.EnsureQuests
      -- and a row that counts a material itself (the diggers' ore) keeps it out of the Goods row
      local mat = T.FAMILIES[T:MainProf()].ops[1][2]
      local matName = T.MAT_BY_KEY[mat].name
      T:ProfState().last = time() - 3600
      T.EnsureQuests = function(self)
        ws(self); self:Print("A weekly quest line for the test.", true)
        self:AwayAdd("minediggers", { title = "Your diggers" }, { { n = 1e9, one = matName, key = mat } })
      end
      local s0 = #_shown
      _fire("PLAYER_LOGIN")
      T.EnsureQuests = ws
      out.heldShown = #_shown - s0
      out.news = T.db.away and T.db.away.rows.news and T.db.away.rows.news.lines[1]
      local goods = T.db.away and T.db.away.rows.goods
      out.goodsHasMat = false
      for _, p in ipairs(goods and goods.parts or {}) do if p.one == matName then out.goodsHasMat = true end end
      out.matName = matName
      return out
    ''')
    ck(r.n == 6 and "And " in r.more, "compact: 6 rows and a line for the rest (%d, %s)" % (r.n, r.more))
    ck(r.scale == 1, "compact: its own size")
    ck(r.heldShown == 0 and r.news == "A weekly quest line for the test.", "a login notice waits for the card (%d, %s)" % (r.heldShown, r.news))
    ck(not r.goodsHasMat, "goods a row counts itself stay out of the Goods row (%s)" % r.matName)
    # 8. a brand-new player: no card; the test boosts are there
    lua2 = load_addon(login=False)
    r = lua2.execute(r'''
      local T = TapCatForever
      _fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")
      local due = T.db.away and T.db.away.due
      local boosts = {}
      for _, b in ipairs(T.TEST_BOOSTS) do if b.group == "Welcome back" then boosts[#boosts + 1] = b.key end end
      table.sort(boosts)
      return { due = due, boosts = table.concat(boosts, " ") }
    ''')
    ck(not r.due, "a brand-new player gets no card")
    ck(r.boosts == "awaycard awaynow updateline", "test boosts: %s" % r.boosts)
    print("welcome back section (a login 8 hours later: nothing in chat or on screen, the card when the window opens with the daily treat, "
          "every cat's Trade Gold, the fishing buddy, expeditions home and a Repeat one sent again, the Ticket Jar; never twice; no card for a "
          "short stretch or a /reload; a long while with the window closed; AwayAdd for other parts; compact; login notices wait): all checks passed")

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(here, ".."))
    import test_harness
    check(int(sys.argv[1]) if len(sys.argv) > 1 else 1, test_harness.load_addon)
