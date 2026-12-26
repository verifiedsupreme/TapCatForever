# 1.9.1: the welcome back card (WelcomeBack.lua). One card that gathers what happened while you were away:
# the daily treat, every cat's professions, the fishing buddy, the garden, expeditions that came home (and
# Repeat ones sent again), a companion's present, the Ticket Jar, chests, and rows other parts add with
# TCF:AwayAdd (auto fishing, the mine's diggers). It shows the first time the window opens after a login
# of 5 minutes or more away (or after the window was closed 2 hours while playing), never on its own at
# login, never twice for the same stretch. The old "While you were away" chat lines are gone.
# (1.9.2) One small card: "Welcome back", how long you were away, a few merged lines (TCF:AwaySummary) and
# one button, Collect, that claims what is safe to claim (expeditions home, the party's, the diggers' cart, a
# companion's present, ripe garden plots) once and closes the card. The X claims nothing. A row that needs a
# choice gets one grey line. No card when there is nothing worth saying.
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
    # 2. the window opens: the small card, a few merged lines in plain words with commas, one button
    r = lua.execute(r"""
      local T = TapCatForever
      T:ToggleWindow()
      -- the buttons the card makes: only the X and Collect, none on a line
      local cf, btns = CreateFrame, 0
      CreateFrame = function(kind, ...) if kind == "Button" then btns = btns + 1 end; return cf(kind, ...) end
      local okShow, errShow = pcall(T.window.awayWatch.scripts.OnShow, T.window.awayWatch)
      CreateFrame = cf
      assert(okShow, errShow)
      local f = TapCatForeverWelcomeBack
      local out = { shown = f and f:IsShown(), title = f and f.title:GetText(), sub = f and f.sub:GetText(), keys = {}, texts = {} }
      for i, lf in ipairs(f and f.lines or {}) do
        if lf:IsShown() then out.keys[#out.keys + 1] = lf.key; out.texts[#out.texts + 1] = lf.text:GetText() end
        if lf.btn then btns = btns + 1 end
      end
      out.btns = btns
      out.rows = f.rows == nil
      out.label = f.collect:GetText()
      out.veil = f and f.veil:IsShown()
      out.scale = f and f.cardScale
      out.away = T.db.away == nil
      local a = f.stretch
      out.fishRow = a.rows.autofish and T.AwayRowText(a.rows.autofish)
      out.ticketRow = a.rows.tickets and T.AwayRowText(a.rows.tickets)
      out.ready = T:ExpeditionsReady()
      out.coins = T.db.coins
      return out
    """)
    lst = lambda t: [t[k] for k in range(1, len(t) + 1)]
    keys, texts = lst(r["keys"]), lst(r["texts"])
    ck(r.shown and r.title == "Welcome back" and r.veil, "the card shows over a dimmed window")
    ck(r.sub == "You were away for 8 hours.", "says how long, short: %s" % r.sub)
    ck(3 <= len(texts) <= 6, "a few lines: %r" % texts)
    ck(keys[0] == "earned" and keys.index("expeditions") < keys.index("new"), "the most important first: %r" % keys)
    by = dict(zip(keys, texts))
    import re
    plainLen = lambda t: len(re.sub(r"\|T.*?\|t|\|c[0-9a-fA-F]{8}|\|r", "", t))
    ck(by["earned"].startswith("Your cats earned ") and "Trade Gold" in by["earned"] and " goods." in by["earned"] and plainLen(by["earned"]) < 70,
       "every cat's Trade Gold and goods, merged: %s" % by["earned"])
    ck(by["expeditions"] == "2 expeditions came home, and 1 set out again.", "expeditions in one line: %s" % by["expeditions"])
    ck(by["autofish"].startswith(("Your cat and Pip caught", "Pip caught", "Your cat caught")) and "fish" in by["autofish"]
       and "Trade Gold" not in by["autofish"] and "Prize Ticket" not in by["autofish"], "fishing, its gold and tickets said elsewhere: %s" % by["autofish"])
    ck(by["daily"].startswith("Daily treat: +") and "TapCoins" in by["daily"] and "streak" in by["daily"], "the daily treat: %s" % by["daily"])
    ck(r.btns == 2 and r.rows and r.label == "Collect", "one button, Collect (and the X): %d buttons, %s" % (r.btns, r.label))
    # nothing counted twice: the rows add up to what really went into the Jar, and the card's one line says it all
    import re
    def amount(text, word):
        m = re.search(r"([\d,]+) " + word, re.sub(r"\|c[0-9a-fA-F]{8}|\|r", "", text or ""))
        return int(m.group(1).replace(",", "")) if m else 0
    tk = amount(r.fishRow, "Prize Ticket") + amount(r.ticketRow, "Prize Ticket")
    co = amount(r.fishRow, "TapCoin") + amount(r.ticketRow, "TapCoin")
    ck(tk == dTickets and co == dCoins, "the Ticket Jar counted once: %d of %d tickets, %d of %d TapCoins (%s | %s)"
       % (tk, dTickets, co, dCoins, r.fishRow, r.ticketRow))
    ck(dTickets == 0 or amount(by.get("new"), "Prize Ticket") == dTickets, "the card's line says every ticket once: %s (%d)" % (by.get("new"), dTickets))
    for t in texts + [r.sub]:
        ck("!" not in t and "\u2014" not in t, "plain words: %s" % t)
        for num in re.findall(r"(?<![\d.])\d{4,}(?![\d.])", re.sub(r"\|c[0-9a-fA-F]{8}", "", t)):
            raise AssertionError("welcome back: a number without commas: %s in %s" % (num, t))
    ck(r.away, "the stretch is over once the window opened")
    ck(r.scale > 1, "a little bigger in the wide window")
    ck(r.ready == 1, "a party home to claim (%d)" % r.ready)
    # 3. the X closes it and claims nothing; never twice: close and open again
    r = lua.execute(r"""
      local T = TapCatForever
      local f = TapCatForeverWelcomeBack
      local c0, r0 = T.db.coins, T:ExpeditionsReady()
      f.close.scripts.OnClick(f.close)
      local closed = not f:IsShown()
      local nothing = T.db.coins == c0 and T:ExpeditionsReady() == r0 and not T:AwayCollect()
      T.window:Hide(); T.window.awayWatch.scripts.OnHide(T.window.awayWatch)
      T.window:Show(); local again = T:AwayWindowOpened()
      return { closed = closed, nothing = nothing, again = again, shown = f:IsShown() }
    """)
    ck(r.closed and r.nothing, "the X closes the card and claims nothing")
    ck(not r.again and not r.shown, "it doesn't come back for the same stretch")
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
      for _, lf in ipairs(f.lines) do if lf:IsShown() and lf.key == "new" then chests = lf.text:GetText() end end
      if f:IsShown() then f:Hide() end
      return { shown = shown, chests = chests }
    ''')
    import re
    plain = re.sub(r"\|c[0-9a-fA-F]{8}|\|r", "", r.chests or "")
    ck(r.shown and plain == "You got 2 Heroic Caches.", "a long stretch in play shows its chests: %s" % plain)
    # 6. one call feeds the card (auto fishing, the mine's diggers): rows add up, the window open says no;
    #    the card merges them into its lines; with nothing to claim its one button says OK; an empty row is
    #    nothing worth saying, so no card
    r = lua.execute(r"""
      local T = TapCatForever
      local refused = T:AwayAdd("autofish", { title = "Auto fishing" }, "Nothing.")
      T.window:Hide(); T.window.awayWatch.scripts.OnHide(T.window.awayWatch)
      local a1 = T:AwayAdd("autofish", { title = "Auto fishing", icon = "Trade_Fishing", order = 32, open = "professions", lead = "Your cat reeled in " },
        { { n = 1200, one = "fish", many = "fish" }, { n = 2500000, one = "Trade Gold", gold = true } })
      local a2 = T:AwayAdd("autofish", nil, { { n = 300, one = "fish", many = "fish" } })
      T:AwayAdd("minediggers", { title = "Your diggers", icon = "Trade_Mining", open = "mine", lead = "Your diggers brought up " },
        { { n = 1, one = "Copper Ore", many = "Copper Ore" }, { n = 3, one = "Rough Stone", many = "Rough Stone" } })
      local fishRow, digRow = T.AwayRowText(T.db.away.rows.autofish), T.AwayRowText(T.db.away.rows.minediggers)
      T.db.away.due = true
      local cart, exs = T.db.mine, T.db.expeditions.active
      T.db.mine = nil   -- (no goods in the cart and no party home: nothing for Collect)
      T.db.expeditions.active = {}
      T.window:Show(); T:AwayWindowOpened()
      local f = TapCatForeverWelcomeBack
      local out = {}
      for _, lf in ipairs(f.lines) do if lf:IsShown() then out[lf.key] = lf.text:GetText() end end
      local label = f.collect:GetText()
      f.collect.scripts.OnClick(f.collect)
      local closed = not f:IsShown()
      -- a row with nothing in it: no card
      T.window:Hide(); T.window.awayWatch.scripts.OnHide(T.window.awayWatch)
      T:AwayAdd("empty", { title = "Empty" }, {})
      T.db.away.due = true
      T.window:Show()
      local emptyShown = T:AwayWindowOpened() or f:IsShown()
      T.db.mine, T.db.expeditions.active = cart, exs
      return { refused = refused, a1 = a1, a2 = a2, fishRow = fishRow, digRow = digRow, fish = out.autofish, earned = out.earned,
               dig = out.minediggers, label = label, closed = closed, emptyShown = emptyShown }
    """)
    ck(r.refused is False and r.a1 and r.a2, "AwayAdd: refused while the window is open, taken while it is closed")
    ck(r.fishRow.startswith("Your cat reeled in 1,500 fish and "), "amounts add up: %s" % r.fishRow)
    ck(r.digRow == "Your diggers brought up 1 Copper Ore and 3 Rough Stone.", "the diggers' row: %s" % r.digRow)
    ck(r.fish == "Your cat reeled in 1,500 fish." and r.earned.startswith("Your cat earned 2.5"), "the card merges the catch's gold into one line: %s | %s" % (r.fish, r.earned))
    ck(r.dig == "Your diggers hauled 4 goods to their cart.", "the diggers' line: %s" % r.dig)
    ck(r.label == "OK" and r.closed, "nothing to claim: the one button says OK and closes the card (%s)" % r.label)
    ck(not r.emptyShown, "nothing worth saying: no card")
    # 7. the compact window: fewer rows, its own size; notices from the login catch-up join the card
    r = lua.execute(r'''
      local T = TapCatForever
      T.window:Hide(); T.window.awayWatch.scripts.OnHide(T.window.awayWatch)
      T.window:SetCompact(true)
      for i = 1, 9 do T:AwayAdd("extra" .. i, { title = "Extra " .. i, order = 80 + i }, "Line " .. i .. ".") end
      -- (1.9.1 review) a line about something Collect claims, last in order: it stays and a line that only tells goes instead
      local took = 0
      T.AWAY_COLLECT[#T.AWAY_COLLECT + 1] = { key = "extraclaim", can = function() return took == 0 end,
        take = function() took = took + 1; return "the test's crate" end }
      T:AwayAdd("extraclaim", { title = "Claim me", order = 99, open = "expeditions", button = "Claim" }, "A crate is ready.")
      -- (1.9.2) what needs a choice is never claimed: one grey line says so
      T:AwayAdd("crates", { title = "Crates", order = 70, wait = "Claim Foreman's crates wait at Gilly's." }, "Two crates came in.")
      T:AwayAdd("choose", { title = "The test's choice", order = 71, button = "Claim" }, "Pick one.")
      T.db.away.due = true
      T.window:Show(); T:AwayWindowOpened()
      local f = TapCatForeverWelcomeBack
      local n, claimShown = 0, false
      for _, lf in ipairs(f.lines) do if lf:IsShown() then n = n + 1; if lf.key == "extraclaim" then claimShown = true end end end
      local C = T.WIN_COMPACT
      -- (1.9.2 review) the lines with no room on the card go in the log
      local logged, inLog = 0, {}
      for _, m in ipairs(T.noticeLog) do inLog[m] = true end
      for i = 1, 9 do if inLog["Line " .. i .. "."] then logged = logged + 1 end end
      local out = { n = n, logged = logged, scale = f.cardScale, claimShown = claimShown, wait = f.wait:GetText(), label = f.collect:GetText(),
                    h = f.cardH * f.cardScale, room = C.H - 2 * T.AWAY_CARD_MARGIN, w = T.AWAY_CARD_W * f.cardScale, roomW = C.W - 2 * T.AWAY_CARD_MARGIN }
      -- Collect: the safe thing once, the card closes, a second Collect does nothing
      f.collect.scripts.OnClick(f.collect)
      out.took1, out.closed = took, not f:IsShown()
      out.again = T:AwayCollect()
      f.collect.scripts.OnClick(f.collect)
      out.took2 = took
      table.remove(T.AWAY_COLLECT)
      T.window:SetCompact(false)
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
    ck(r.n == 5, "compact: 5 lines at most (%d)" % r.n)
    ck(r.logged >= 6, "the lines with no room go in the log (%d of the 9 extras)" % r.logged)
    ck(r.scale == 1 and r.h <= r.room and r.w <= r.roomW, "compact: its own size, and it fits (%.0f of %.0f high, %.0f of %.0f wide)" % (r.h, r.room, r.w, r.roomW))
    ck(r.claimShown and r.label == "Collect", "compact: the line Collect claims stays on the card (%s)" % r.label)
    ck(r.wait == "Claim Foreman's crates wait at Gilly's. The test's choice waits for you.", "what needs a choice: one grey line: %s" % r.wait)
    ck(r.took1 == 1 and r.closed and not r.again and r.took2 == 1, "Collect claims it once and closes the card")
    ck(r.heldShown == 0 and r.news == "A weekly quest line for the test.", "a login notice waits for the card (%d, %s)" % (r.heldShown, r.news))
    ck(not r.goodsHasMat, "goods a row counts itself stay out of the Goods row (%s)" % r.matName)
    # 7b. (1.9.2 review) the TapCoins a full Ticket Jar paid instead are said too (alone, they are worth a card)
    r = lua.execute(r'''
      local T = TapCatForever
      local a = { from = time() - 3 * 3600, rows = {} }
      a.rows.tickets = { key = "tickets", title = "Prize Tickets", order = 60, lead = "You got ", lines = {},
        parts = { { n = 1500, one = "TapCoin from your full Ticket Jar", many = "TapCoins from your full Ticket Jar", kind = "jarcoins" } } }
      local l1 = T:AwaySummary(a)
      table.insert(a.rows.tickets.parts, 1, { n = 1, one = "Prize Ticket", many = "Prize Tickets", kind = "tickets" })
      local l2 = T:AwaySummary(a)
      return { one = l1[1] and l1[1].text, two = l2[1] and l2[1].text, n = #l1 }
    ''')
    ck(r.n == 1 and r.one == "You got 1,500 TapCoins from your full Ticket Jar.", "the Jar's TapCoins: %s" % r.one)
    ck(r.two == "You got a Prize Ticket and 1,500 TapCoins from your full Ticket Jar.", "tickets and the Jar's TapCoins: %s" % r.two)
    # 7c. (1.9.2 merge review) a card from 1.9.1 that was due but not seen yet: its parts have no kind, and its
    #     chests, tickets and the fishing catch's chests still show (once each), not as fish
    r = lua.execute(r'''
      local T = TapCatForever
      local a = { from = time() - 3 * 3600, due = true, rows = {} }
      a.rows.chests = { key = "chests", title = "Chests", order = 50, lines = {}, button = "Bag", open = "bag",
        parts = { { n = 2, one = "Adventurer's Strongbox", many = "Adventurer's Strongboxes" } } }
      a.rows.tickets = { key = "tickets", title = "Prize Tickets", order = 60, lines = {},
        parts = { { n = 3, one = "Prize Ticket", many = "Prize Tickets" } } }
      a.rows.autofish = { key = "autofish", title = "Fishing", order = 32, lines = {}, lead = "Your cat caught ",
        parts = { { n = 40, one = "fish", many = "fish" }, { n = 1, one = "Heroic Cache", many = "Heroic Caches" } } }
      local lines = T:AwaySummary(a)
      local out = {}
      for _, l in ipairs(lines) do out[#out + 1] = (l.text:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")) end
      return { all = table.concat(out, " / ") }
    ''')
    ck("You got 3 new chests and 3 Prize Tickets." in r.all and "Your cat caught 40 fish." in r.all,
       "a 1.9.1 card's chests and tickets: %s" % r.all)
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
    # 9b. Collect claims exactly what is safe, once: the party home, the party expedition, the diggers' cart, a
    #     companion's present, ripe garden plots; one notice says it; a Repeat trip under way and a growing
    #     plot are left; a second Collect does nothing
    r = lua3.execute(r"""
      local T = TapCatForever
      local partyN, giftN, digN = 0, 0, 0
      local keep = { T.GroupExpReady, T.GroupExpClaim, T.Companion, T.CompanionGiftProblem, T.ClaimCompanionGift, T.MineDigTake, T.ProfUnlocked, T.db.mine }
      -- (stand-ins: a party expedition needs other players, a present a companion with hearts, the cart a mine)
      T:AwayAdd("party", { title = "Party expedition", icon = "INV_Misc_GroupNeedMore", open = "partyexp", button = "Claim" }, "Your party expedition is back from Somewhere.")
      T.GroupExpReady = function() return partyN == 0 end
      T.GroupExpClaim = function() partyN = partyN + 1; return true end
      T.Companion = function() return { key = "testcat", name = "Whiskers" } end
      T.CompanionGiftProblem = function() if giftN > 0 then return "Whiskers already brought you a present today." end end
      T.ClaimCompanionGift = function() giftN = giftN + 1; return true, "3 Prize Tickets" end
      T:AwayAdd("minediggers", { title = "Your diggers", icon = "Trade_Mining", open = "mine", lead = "Your diggers brought up " }, { { n = 7, one = "Copper Ore", many = "Copper Ore" } })
      T.db.mine = { dig = { haul = { copper = 7 } } }
      T.MineDigTake = function(self)
        digN = digN + 1
        local n = 0
        for k, v in pairs(self.db.mine.dig.haul) do n = n + v; self.db.mine.dig.haul[k] = nil end
        return n, 1
      end
      local pu = T.ProfUnlocked
      T.ProfUnlocked = function(self, p) if p == "herbalism" then return true end return pu(self, p) end
      local g = T.GardenState(T)
      local sd = T.SEEDS[1]
      g.gl = 0; g.n = 3; g.plots = { { seed = sd[1], grown = sd[4] }, { seed = sd[1], grown = sd[4] }, { seed = sd[1], grown = 0 } }
      local herbs0 = T:ProfState().mats[sd[1]] or 0
      local st = T.db.expeditions
      local out = { ready0 = T:ExpeditionsReady(), active0 = #st.active }
      T:ToggleWindow(); T.window.awayWatch.scripts.OnShow(T.window.awayWatch)
      local f = TapCatForeverWelcomeBack
      out.shown = f:IsShown()
      out.label = f.collect:GetText()
      local lines = {}
      for _, lf in ipairs(f.lines) do if lf:IsShown() then lines[#lines + 1] = lf.key .. ": " .. lf.text:GetText() end end
      out.lines = table.concat(lines, " | ")
      local s0 = #_shown
      f.collect.scripts.OnClick(f.collect)
      out.closed = not f:IsShown()
      out.notices = #_shown - s0
      out.notice = _shown[#_shown]
      out.ready1, out.active1 = T:ExpeditionsReady(), #st.active
      out.rep = st.active[1] and st.active[1].rep and st.active[1].finish > time()
      out.partyN, out.giftN, out.digN = partyN, giftN, digN
      out.plots = (g.plots[1] == nil and g.plots[2] == nil and g.plots[3] ~= nil) and true or false
      out.herbs = (T:ProfState().mats[sd[1]] or 0) - herbs0
      -- again: nothing more
      out.again = T:AwayCollect()
      out.partyN2, out.giftN2, out.digN2 = partyN, giftN, digN
      T.GroupExpReady, T.GroupExpClaim, T.Companion, T.CompanionGiftProblem, T.ClaimCompanionGift, T.MineDigTake, T.ProfUnlocked, T.db.mine = unpack(keep, 1, 8)
      T.window:Hide(); T.window.awayWatch.scripts.OnHide(T.window.awayWatch)
      return out
    """)
    ck(r.shown and r.label == "Collect", "the card, with Collect (%s)" % r.label)
    for want in ("expeditions: 3 expeditions came home, and 1 set out again.", "minediggers: Your diggers hauled 7 goods to their cart.",
                 "companion: Whiskers has a present for you.", "garden: 2 garden plots are ready to pick."):
        ck(want in r.lines, "the card says %r: %s" % (want, r.lines))
    ck(r.closed, "Collect closes the card")
    ck(r.ready0 == 1 and r.ready1 == 0 and r.active0 == 2 and r.active1 == 1 and r.rep, "the party home is claimed, the Repeat trip under way stays (%d/%d, %d/%d)"
       % (r.ready0, r.ready1, r.active0, r.active1))
    ck(r.partyN == 1 and r.giftN == 1 and r.digN == 1 and r.plots and r.herbs > 0, "the party expedition, the present, the cart and the 2 ripe plots, once each (%d %d %d, %s, %d herbs)"
       % (r.partyN, r.giftN, r.digN, r.plots, r.herbs))
    # (1.9.2 review) the notice says when the trip failed and what the present was (their own lines go to the log)
    ck(r.notices == 1 and re.match(r"Collected an expedition( \(it failed\))?, your party expedition, 7 goods from the diggers' cart, "
                                   r"Whiskers' present \(3 Prize Tickets\) and 2 garden plots", r.notice or ""),
       "one notice says it: %s (%d)" % (r.notice, r.notices))
    ck("!" not in r.notice and "\u2014" not in r.notice, "plain words: %s" % r.notice)
    ck(not r.again and r.partyN2 == 1 and r.giftN2 == 1 and r.digN2 == 1, "a second Collect claims nothing")
    # 10. a full card (10 tall rows) fits the window with 6 lines at most; a popup over the window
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
      for _, lf in ipairs(f.lines) do if lf:IsShown() then n = n + 1 end end
      local out = { n = n, h = f.cardH * f.cardScale, room = (T.window.layoutH or 620) - 2 * T.AWAY_CARD_MARGIN, scale = f.cardScale }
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
    ck(r.n == 6 and r.h <= r.room + 0.5 and r.scale > 1, "a full card fits the window: %.0f of %.0f (scale %.2f, %d lines)" % (r.h, r.room, r.scale, r.n))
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
          "twice; a full card fits; it waits for other popups; the heartbeat waits for the login; 1.9.2: a few merged lines and one "
          "button, Collect claims the safe things once, the X claims nothing, a grey line for what needs a choice, no card with "
          "nothing to say): all checks passed")

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(here, ".."))
    import test_harness
    check(int(sys.argv[1]) if len(sys.argv) > 1 else 1, test_harness.load_addon)
