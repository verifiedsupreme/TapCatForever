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
      local f0 = T:FaireState()
      local t0, j0 = f0.tickets or 0, f0.stats and f0.stats.jarCoins or 0
      _fire("PLAYER_LOGIN")
      local f1 = T:FaireState()
      local dTickets, dCoins = (f1.tickets or 0) - t0, (f1.stats and f1.stats.jarCoins or 0) - j0
      T.FISH_ODDS.buddyTreasure = 0.0015
      local a = T.db.away
      local rows = {}
      for k in pairs(a and a.rows or {}) do rows[#rows + 1] = k end
      table.sort(rows)
      return { chat = #_chat - c0, chatLast = _chat[#_chat], shown = #_shown - s0, shownLast = _shown[#_shown],
               due = a and a.due, rows = table.concat(rows, " "), card = TapCatForeverWelcomeBack ~= nil and TapCatForeverWelcomeBack:IsShown(),
               warrior = T:ProfState("WARRIOR").lifetime > wl0, active = #T.db.expeditions.active,
               dTickets = dTickets, dCoins = dCoins,
               repSent = T.db.expeditions.active[#T.db.expeditions.active] and T.db.expeditions.active[#T.db.expeditions.active].key }
    ''')
    ck(r.chat == 0, "nothing in chat at login: %s" % r.chatLast)
    ck(r.shown == 0, "nothing on screen at login: %s" % r.shownLast)
    ck(r.due, "the card is due")
    ck(not r.card, "never shown on its own at login")
    for k in ("daily", "professions", "autofish", "expeditions", "tickets"):
        ck(k in r.rows.split(), "a %s row: %s" % (k, r.rows))
    ck(r.warrior, "the Warrior's helpers worked while away too")
    dTickets, dCoins = r.dTickets, r.dCoins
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
    ck(rows[0] == "Daily treat" and rows.index("Professions") < rows.index("Fishing") < rows.index("Expeditions"),
       "rows in order: %r" % rows)
    by = dict(zip(rows, texts))
    ck("Trade Gold" in by["Professions"] and "Mage" in by["Professions"] and "Warrior" in by["Professions"], "every cat's Trade Gold: %s" % by["Professions"])
    # (1.9.1, with auto fishing) one Fishing row for your cat's auto fishing and Pip
    ck(by["Fishing"].startswith(("Your cat and Pip caught", "Pip caught", "Your cat caught")) and "fish" in by["Fishing"] and "Prize Tickets" in by["Fishing"], "fishing: %s" % by["Fishing"])
    ck("Scout Elwynn Forest is home" in by["Expeditions"] and "Westfall Bounty Hunt came home" in by["Expeditions"] and "set out again" in by["Expeditions"],
       "expeditions: %s" % by["Expeditions"])
    ck(by.get("Ticket Jar", "New in your Ticket Jar: ").startswith("New in your Ticket Jar: "), "the Ticket Jar: %s" % by.get("Prize Tickets"))
    # nothing counted twice: the fishing buddy's tickets and the Jar's TapCoins are in its own row only,
    # and the two rows add up to what really went into the Jar
    def amount(text, word):
        import re
        m = re.search(r"([\d,]+) " + word, re.sub(r"\|c[0-9a-fA-F]{8}|\|r", "", text or ""))
        return int(m.group(1).replace(",", "")) if m else 0
    tk = amount(by["Fishing"], "Prize Ticket") + amount(by.get("Prize Tickets"), "Prize Ticket")
    co = amount(by["Fishing"], "TapCoin") + amount(by.get("Prize Tickets"), "TapCoin")
    ck(tk == dTickets and co == dCoins, "the Ticket Jar counted once: %d of %d tickets, %d of %d TapCoins (%s | %s)"
       % (tk, dTickets, co, dCoins, by["Fishing"], by.get("Prize Tickets")))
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
      -- (1.9.1 review) a row with something to claim, last in order: it stays and a row that only tells goes instead
      T:AwayAdd("extraclaim", { title = "Claim me", order = 99, open = "expeditions", button = "Claim" }, "A party is home.")
      T.db.away.due = true
      T.window:Show(); T:AwayWindowOpened()
      local f = TapCatForeverWelcomeBack
      local n, claimShown = 0, false
      for _, rf in ipairs(f.rows) do if rf:IsShown() then n = n + 1; if rf.name:GetText() == "Claim me" then claimShown = true end end end
      local out = { n = n, more = f.more:GetText(), scale = f.cardScale, claimShown = claimShown }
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
    ck(r.n == 6 and r.more.startswith("More: ") and "/tcf log" not in r.more, "compact: 6 rows and a line for the rest (%d, %s)" % (r.n, r.more))
    ck(r.scale == 1, "compact: its own size")
    ck(r.claimShown and "Claim me" not in r.more, "compact: the row to claim stays on the card (%s)" % r.more)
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
    # 9. nothing counted twice: the fishing buddy's chests (Mr. Pinchy), a chest from a weekly quest during the
    #    catch-up, and Trade Gold another row reports with key = "gold" (auto fishing) are each said once
    lua3 = load_addon()
    lua3.execute("_seed = %d; math.randomseed(_seed)" % seed)
    lua3.execute(SETUP)
    r = lua3.execute(r"""
      local T = TapCatForever
      T.FISH_ODDS.buddyTreasure = 0; T.FISH_ODDS.buddyPinchy = 0.05
      local function chestsNow()
        local n = 0
        for _, cd in ipairs(T.CLASSES) do for _, ch in ipairs(T.CHESTS) do n = n + T:ChestsOf(ch.key, cd.key) end end
        return n
      end
      local c0, m0 = chestsNow(), T:ProfState("MAGE").lifetime
      local eq, g = T.EnsureQuests, 0
      T.EnsureQuests = function(self)
        eq(self)
        self:AwardChest("strong", "Weekly quest")
        local l0 = self:ProfState("MAGE").lifetime
        self:EarnGold(1e15)
        g = self:ProfState("MAGE").lifetime - l0
        self:AwayAdd("autofish", { title = "Auto fishing", lead = "Your cat reeled in " }, { { n = g, one = "Trade Gold", gold = true, key = "gold" } })
      end
      _fire("PLAYER_LOGIN")
      T.EnsureQuests = eq
      local a = T.db.away
      local names = {}
      for _, ch in ipairs(T.CHESTS) do names[ch.name] = true end
      local inRows, fishN = 0, 0
      for _, key in ipairs({ "chests", "autofish" }) do
        for _, p in ipairs(a.rows[key] and a.rows[key].parts or {}) do
          if names[p.one] then inRows = inRows + p.n; if key == "autofish" then fishN = fishN + p.n end end
        end
      end
      local news = a.rows.news and table.concat(a.rows.news.lines, " ") or ""
      local pr = a.rows.professions
      -- (1.9.1, with auto fishing) the Fishing row's own Trade Gold (Mr. Pinchy's wishes, the catches) is
      -- keyed too, and the row sums it with the test's amount: all of it stays out of Professions
      local rowGold = 0
      for _, p in ipairs(a.rows.autofish and a.rows.autofish.parts or {}) do if p.gold then rowGold = rowGold + p.n end end
      return { real = chestsNow() - c0, inRows = inRows, fishChests = fishN > 0, news = news, rowGold = rowGold,
               mageRow = pr and pr.byCat and pr.byCat.MAGE or 0, mageReal = T:ProfState("MAGE").lifetime - m0, g = g }
    """)
    ck(r.fishChests and r.real > 1 and r.inRows == r.real, "chests counted once: %d on the card, %d earned" % (r.inRows, r.real))
    ck("Weekly quest" not in r.news, "a chest's notice from the catch-up is left to the Chests row: %s" % r.news)
    ck(r.g > 0 and r.rowGold >= r.g and abs((r.mageRow + r.rowGold) - r.mageReal) <= max(1, r.mageReal * 1e-9),
       "Trade Gold another row reports stays out of Professions (%s + %s (%s of it the test's) vs %s)" % (r.mageRow, r.rowGold, r.g, r.mageReal))
    # 10. a full card (8 tall rows) fits the window; the rows it can't show are named; a popup over the window
    #     makes the card wait, and a What's new popup after it makes it step aside and come back
    r = lua3.execute(r"""
      local T = TapCatForever
      T.db.away = nil
      T:ToggleWindow(); T.window.awayWatch.scripts.OnShow(T.window.awayWatch)
      if TapCatForeverWelcomeBack then TapCatForeverWelcomeBack:Hide() end
      T.window:Hide(); T.window.awayWatch.scripts.OnHide(T.window.awayWatch)
      local long = "A long line that takes up most of the row, so that every one of these rows is as tall as it can be with four full lines of words in it, more or less."
      for i = 1, 10 do T:AwayAdd("tall" .. i, { title = "Tall " .. i, order = 100 + i, open = "professions" }, long) end
      T.db.away.due = true
      T.window:Show(); T:AwayWindowOpened()
      local f = TapCatForeverWelcomeBack
      local n = 0
      for _, rf in ipairs(f.rows) do if rf:IsShown() then n = n + 1 end end
      local out = { n = n, h = f.cardH * f.cardScale, room = (T.window.layoutH or 620) - 2 * T.AWAY_CARD_MARGIN, more = f.more:GetText(),
                    scale = f.cardScale }
      f:Hide()
      -- the Discord invite is up: the card waits, then shows
      T.window:Hide(); T.window.awayWatch.scripts.OnHide(T.window.awayWatch)
      T:AwayAdd("x", { title = "Something" }, "Something happened.")
      T.db.away.due = true
      T.discordWin = T.discordWin or CreateFrame("Frame")
      T.discordWin:Show()
      T.window:Show(); out.waited = T:AwayWindowOpened() and not f:IsShown()
      T.awayWaiter.scripts.OnUpdate(T.awayWaiter, 1); out.stillWaits = not f:IsShown()
      T.discordWin:Hide()
      T.awayWaiter.scripts.OnUpdate(T.awayWaiter, 1); out.after = f:IsShown()
      -- What's new comes up over it: the card steps aside and comes back when it closes
      T.newsPopup = T.newsPopup or CreateFrame("Frame")
      T.newsPopup:Show(); T:AwayYield()
      out.aside = not f:IsShown()
      T.newsPopup:Hide()
      T.awayWaiter:Show(); T.awayWaiter.scripts.OnUpdate(T.awayWaiter, 1); out.back = f:IsShown()
      f:Hide()
      -- the window closes while the card waits: it is kept for the next opening
      T.window:Hide(); T.window.awayWatch.scripts.OnHide(T.window.awayWatch)
      T:AwayAdd("y", { title = "Something else" }, "Something else happened.")
      T.db.away.due = true
      T.discordWin:Show()
      T.window:Show(); T:AwayWindowOpened()
      T.window:Hide(); T.window.awayWatch.scripts.OnHide(T.window.awayWatch)
      T.discordWin:Hide()
      out.kept = T.db.away ~= nil and T.db.away.due and T.db.away.rows.y ~= nil
      T.window:Show(); out.later = T:AwayWindowOpened() and f:IsShown()
      f:Hide()
      return out
    """)
    ck(r.h <= r.room + 0.5, "a full card fits the window: %.0f of %.0f (scale %.2f, %d rows)" % (r.h, r.room, r.scale, r.n))
    ck(r.more.startswith("More: ") and "Tall" in r.more, "the rows left off are named: %s" % r.more)
    ck(r.waited and r.stillWaits and r.after, "the card waits for the Discord invite")
    ck(r.aside and r.back, "the card steps aside for What's new and comes back")
    ck(r.kept and r.later, "a card that never showed is kept for the next opening")
    # 11. the heartbeat and the expedition timers wait for the login catch-up; an error in the catch-up's
    #     sums still ends it; the daily treat at a login with no card shows on screen; a row of Repeat
    #     trips that went again has nothing to claim
    lua4 = load_addon(login=False)
    r = lua4.execute(r"""
      local T = TapCatForever
      _fire("ADDON_LOADED", "TapCatForever")
      T.db.welcomed = true; T.db.taps = 100
      T.db.awaySeen = time() - 8 * 3600
      T.awayBeat.scripts.OnUpdate(T.awayBeat, 100)
      local out = { seenKept = T.db.awaySeen <= time() - 8 * 3600 + 1 }
      _fire("PLAYER_LOGIN")
      out.due = T.db.away and T.db.away.due
      out.ready = T.awayReady
      -- a /reload on a new day with an error in the sums: the catch-up still ends, the daily treat shows
      T.db.away = nil
      T.db.awaySeen = time() - 20
      T.db.daily.last = ""
      local cof = T.ChestsOf
      local s0 = #_shown
      T:AwayLoginBegin()
      T:CheckDaily()
      T.ChestsOf = function() error("test") end
      T:AwayLoginEnd()
      T.ChestsOf = cof
      out.capture = T.awayCapture == nil
      out.daily = false
      for i = s0 + 1, #_shown do if _shown[i]:find("Daily treat", 1, true) then out.daily = true end end
      out.dailyRow = T.db.away and T.db.away.rows.daily ~= nil
      local s1 = #_shown
      T:Print("A line after the catch-up.", true)
      out.after = #_shown == s1 + 1
      -- a Repeat trip that went again while you play, window closed: its row opens the page, no Claim
      for _, c in ipairs({ "WARRIOR", "ROGUE", "MAGE" }) do local d = T:CD(c); d.level = math.max(d.level or 1, 20) end
      T.db.expeditions = { active = {} }
      assert(T:StartExpedition("elwynn", { "WARRIOR", "ROGUE", "MAGE" }))
      T.db.expeditions.active[1].rep = true
      T.db.expeditions.active[1].finish = time() - 1
      T.db.away = nil
      if not T.window then T:CreateWindow() end
      T.window:Hide(); T.window.awayWatch.scripts.OnHide(T.window.awayWatch)
      T:ExpeditionsTick(false)
      local ex = T.db.away.rows.expeditions
      out.btn = ex and ex.button
      return out
    """)
    ck(r.seenKept and r.due and r.ready, "the heartbeat waits for the login catch-up (the card is still due)")
    ck(r.capture and r.after, "an error in the catch-up's sums still ends it, notices show after")
    ck(r.daily and not r.dailyRow, "the daily treat at a login with no card shows on screen, once")
    ck(r.btn == "Open", "a row of Repeat trips that went again has no Claim button (%s)" % r.btn)
    print("welcome back section (a login 8 hours later: nothing in chat or on screen, the card when the window opens with the daily treat, "
          "every cat's Trade Gold, the fishing buddy, expeditions home and a Repeat one sent again, the Ticket Jar; never twice; no card for a "
          "short stretch or a /reload; a long while with the window closed; AwayAdd for other parts; compact; login notices wait; nothing counted "
          "twice; a full card fits; it waits for other popups; the heartbeat waits for the login): all checks passed")

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(here, ".."))
    import test_harness
    check(int(sys.argv[1]) if len(sys.argv) > 1 else 1, test_harness.load_addon)
