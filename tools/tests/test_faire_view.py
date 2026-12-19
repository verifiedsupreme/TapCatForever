# 1.8.0: the Faire view (UI_Faire.lua). Sayge's table on the Quests tab's Darkmoon Faire side (1.9.1: under the
# Quests / Darkmoon Faire switch; the switch itself, the way back and the Ticket Booth are test_faire_sides.py), opened
# from the switch or the header's ticket: the banner, the draw buttons, "Deal for", Sayge's Promise (the pity meter),
# Dark Fortunes, the Odds page, the Album with Professor Paleo, Lhara's Curios and the History. Checked here:
# it builds and opens both ways and closes when you leave the Quests tab; every page draws on a new, a full
# and a broken save; the Odds page shows the very numbers the deck rolls; the pity bars follow the counters;
# every button does what it says and spends what it says; the header ticket glows at 50 tickets and for a
# banner the Table hasn't shown; the view's one OnUpdate makes no garbage; the Compendium's Darkmoon page and
# the "Open the Faire" button on Silas's offer; the layout (the Compendium row fits, Lhara pages every missed prize,
# "Deal for" packs its icons, compact mode shows the view); and the text rules (no exclamation marks, no em dashes) on
# every label and tooltip line.
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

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
  -- every tooltip line an object shows, as one string
  local function tipOf(o)
    local lines = {}
    local add, dbl = GameTooltip.AddLine, GameTooltip.AddDoubleLine
    GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
    GameTooltip.AddDoubleLine = function(_, a, b) lines[#lines + 1] = tostring(a) .. " " .. tostring(b) end
    local ok, err = pcall(o.scripts.OnEnter, o)
    GameTooltip.AddLine, GameTooltip.AddDoubleLine = add, dbl
    if not ok then fails[#fails + 1] = "a tooltip broke: " .. tostring(err) end
    return table.concat(lines, "\n"), #lines
  end
'''


def check(seed, load_addon):
    fails = []

    def ck(c, m):
        if not c:
            fails.append(m)

    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(PRELUDE + r'''
      local f = T:FaireState()
      T:ToggleWindow()
      local win = T.window
      ck(win and win.faireView and win.faireButton and win.faireSwitch, "the view, the header ticket and the switch are built")
      local v = win.faireView
      local hereHeader = false
      for _, b in ipairs(win.headerExtras or {}) do if b == win.faireButton or b.frame == win.faireButton then hereHeader = true end end
      ck(hereHeader, "the header ticket is placed with the other header buttons")
      ck(not v:IsShown(), "the view starts closed")

      -- opening: the switch's Darkmoon Faire half, then the header ticket from another tab
      click(win.faireSwitch.faire)
      local qt
      for i, n in ipairs(win.tabNames) do if n == "Quests" then qt = i end end
      ck(v:IsShown() and win.faireOn and win.tab == qt and v.view == "booth", "the switch opens the Faire on the Ticket Booth")
      win:SelectTab(1); win:RefreshLight()
      ck(not v:IsShown() and not win.faireOn, "leaving the Quests tab closes the view")
      click(win.faireButton)
      ck(v:IsShown() and win.tab == qt, "the header ticket opens the Faire from any tab")
      ck(v.backBtn == nil, "no Bounties button in the sub tab row")
      click(win.faireSwitch.quests)
      ck(not v:IsShown() and not win.faireOn, "the switch's Quests half goes back to the Quests side")
      T:ShowFaire("odds")
      ck(v:IsShown() and v.view == "odds" and v.pages.odds:IsShown() and not v.pages.table:IsShown(), "ShowFaire opens a chosen page")
      ck(T.db.ui.faireView == "odds", "the last page is remembered")
      for _, b in ipairs(v.tabs) do click(b); ck(v.view == b.key and v.pages[b.key]:IsShown(), "the " .. b.key .. " tab") end
      click(v.tabs[1])
      ck(v.tabs[1].key == "booth" and T.db.ui.faireView == nil, "the Ticket Booth is the first page, the default, and isn't stored")
      click(v.tabs[2])
      ck(T.db.ui.faireView == "table", "the Table is stored")

      -- every page on a new save, a full one and a broken one
      local function all(label)
        for _, k in ipairs(T.FAIRE_VIEWS) do
          local ok, err = pcall(v.SetView, v, k)
          ck(ok, label .. ": the " .. k .. " page broke: " .. tostring(err))
        end
        v:SetView("table")
      end
      all("new save")
      T.db.faire = { tickets = "x", bannerSeen = "soon", pity = { l = 900 }, history = { 3, "x" }, album = { nope = 2 } }
      T.db.ui.faireView = 42
      ck(T:FaireState().bannerSeen == nil, "a broken bannerSeen is cleaned")
      v.view = nil
      T:HideFaire(); T:ShowFaire()
      ck(v.view == "booth" and T.db.ui.faireView == nil, "a broken stored page opens the Ticket Booth")
      all("broken save")
      T.db.faire = nil
      f = T:FaireState()
      f.bannerSeen = 2.5
      T.db.faire = nil
      f = T:FaireState()
      for _, k in ipairs({ "faire1000", "fairetokens", "fairebox", "fairegilded", "fairespares", "fairefortunes", "fairelegpity" }) do T:TestBoost(k) end
      all("full save")
      for _ = 1, 3 do T:TestBoost("fairebanner"); all("banner shifted") end
      T.db.faire = nil
      f = T:FaireState()
      v:SetView("table")

      -- the Odds page shows the numbers the deck rolls, for any pity
      local op = v.pages.odds
      for _, l in ipairs({ 0, 40, 74, 80, 85, F.LEG_HARD - 1 }) do
        for _, e in ipairs({ 0, F.EPIC_HARD - 1 }) do
          f.pity.l, f.pity.e, f.pity.r = l, e, 0
          v:SetView("odds")
          local o = T:FaireOdds()
          for _, row in ipairs(op.rows) do
            ck(row.now.text == T.FairePct(o.odds[row.r]), string.format("odds page %s at pity %d/%d: %s vs %s", T.RARITY[row.r].name, l, e, tostring(row.now.text), T.FairePct(o.odds[row.r])))
          end
          ck(op.line.text == o.line and op.long.text == o.longrun, "the odds page's lines are the deck's")
        end
      end
      ck(op.rows[1].r == 5 and op.rows[5].r == 1, "Legendary first")
      ck(op.rules.text:find("no hidden bonus", 1, true), "a Spread has no hidden bonus, and the page says so")
      ck(tipOf(op.rulesHot):find("no hidden bonus", 1, true), "in the tooltip on the page's title (1.9.1)")
      -- the tooltip reads the long-run line with GetText (a real FontString has no .text field)
      do
        local gt, field = op.long.GetText, op.long.text
        op.long.text = nil
        op.long.GetText = function() return "the long-run line, read with GetText" end
        local tip = tipOf(op.rulesHot)
        op.long.GetText, op.long.text = gt, field
        ck(tip:find("the long-run line, read with GetText", 1, true), "the Odds tooltip shows the long-run line: " .. tip)
      end

      -- Sayge's Promise: the bars follow the counters
      f.pity.l, f.pity.e, f.pity.r = 85, 12, 4
      v:SetView("table")
      local bars = v.pages.table.pity.bars
      ck(bars[1].value == 85 and bars[1].max == F.LEG_HARD and bars[2].value == 12 and bars[2].max == F.EPIC_HARD and bars[3].value == 4 and bars[3].max == F.RARE_EVERY, "the pity bars match the counters")
      ck(bars[1].txt.text:find("85 of " .. F.LEG_HARD, 1, true) and bars[1].txt.text:find(T.FairePct(T:FaireOdds().odds[5]), 1, true), "the Legendary bar shows the next draw's chance")
      ck(v.pages.table.pity.line.text == T:FaireOdds().line, "the pity line is the deck's")
      f.pity.l, f.pity.e, f.pity.r = 0, 0, 0

      -- the draw buttons spend what they say
      local d = v.pages.table.draws
      local cost = F.TICKETS_PER_DRAW
      f.tickets = F.SPREAD * cost - 1
      v:Update()
      ck(d.btn.one.on and not d.btn.spread.on and d.btn.all.on, "one draw on, the Spread off with 49 tickets")
      -- (a card can pay tickets back, so what was spent is read from the stats)
      local draws0, sp0 = f.stats.draws, f.stats.spent
      click(d.btn.one)
      ck(f.stats.spent == sp0 + cost and f.stats.draws == draws0 + 1, "a single draw costs " .. cost)
      f.tickets = F.SPREAD * cost
      v:Update()
      ck(d.btn.spread.on, "the Spread is on with 50")
      click(d.btn.spread)
      ck(f.stats.spent == sp0 + cost + F.SPREAD * cost and f.stats.draws == draws0 + 1 + F.SPREAD, "a Spread costs " .. F.SPREAD * cost)
      f.tickets = 0
      v:Update()
      ck(not d.btn.one.on and not d.btn.spread.on and not d.btn.all.on, "no tickets, no draws")
      local h0 = #f.history
      click(d.btn.one)
      ck(f.tickets == 0 and #f.history == h0, "a draw without tickets does nothing")
      f.tickets = 3 * cost
      sp0 = f.stats.spent
      click(d.btn.all)
      ck(f.stats.spent == sp0 + 3 * cost and f.stats.draws == draws0 + 1 + F.SPREAD + 3, "Deal everything with 3 draws' worth")
      local big = math.min(F.DEAL_MAX, 20)
      f.tickets = big * cost + 7
      local spent0 = f.stats.spent
      click(d.btn.all)
      ck(f.stats.spent == spent0 + big * cost and f.stats.draws == draws0 + 4 + F.SPREAD + big, "Deal everything deals all the tickets cover")
      -- the Reading, once a day
      v:Update()
      ck(d.btn.reading.on and d.cap.reading.text == "Free today", "the Reading is ready")
      local n0 = f.stats.draws
      click(d.btn.reading)
      v:Update()
      ck(f.stats.draws == n0 + 1 and f.stats.spent == spent0 + big * cost and not d.btn.reading.on and d.cap.reading.text == "Back tomorrow", "the Reading is free, once")
      click(d.btn.reading)
      ck(f.stats.draws == n0 + 1, "no second Reading today")
      T:TestBoost("newday")
      v:Update()
      ck(d.btn.reading.on, "the Reading is back after the daily reset")
      -- Deck Boxes
      f.deckBoxes = 2
      v:Update()
      ck(d.btn.box.on and d.cap.box.text == "2 waiting", "a Deck Box waits")
      click(d.btn.box)
      ck(f.deckBoxes == 1 and f.history[#f.history].r >= 4, "a Deck Box opens, Epic or better")
      f.deckBoxes = 0
      v:Update()
      ck(not d.btn.box.on, "no Deck Box, no button")

      -- Deal for
      local warrior
      for _, b in ipairs(v.dealBtns) do if b.class == "WARRIOR" then warrior = b end end
      ck(warrior and warrior:IsShown(), "the Warrior cat can be dealt for")
      for _, b in ipairs(v.dealBtns) do if not T.db.classData[b.class] then ck(not b:IsShown(), "no icon for a cat you don't have: " .. b.class) end end
      click(warrior)
      ck(T:FaireDealFor() == "WARRIOR" and warrior.sel.shown, "Deal for: the Warrior")
      ck(v.pages.table.fortunes.title.text:find("Warrior", 1, true), "Dark Fortunes follow the chosen cat")
      for _, b in ipairs(v.dealBtns) do if b.class == "MAGE" then click(b) end end
      ck(T:FaireDealFor() == "MAGE" and f.dealFor == nil, "back to the Mage")

      -- History: newest first, in pages
      v:SetView("history")
      local hp = v.pages.history
      ck(#f.history > 14, "enough history to page")
      ck(hp.rows[1].text.text == T:FaireResultText(f.history[#f.history]), "the newest draw is first")
      click(hp.nextB)
      ck(hp.page == 2 and hp.rows[1].text.text == T:FaireResultText(f.history[#f.history - 14]), "page two")
      hp.scripts.OnMouseWheel(hp, 1)
      ck(hp.page == 1, "the mouse wheel pages back")
      ck(hp.head.text:find(T.Commas(f.stats.draws) .. " draws", 1, true), "History counts your draws")

      -- the Album and Professor Paleo
      v:SetView("album")
      local ap = v.pages.album
      local deck = F.DECKS[1]
      for _, c in ipairs(deck.cards) do f.album[c.id] = 1 end
      v:Update()
      local row = ap.decks[1]
      ck(row.btn.text == "Turn in" and row.btn.on, "a full deck can be turned in")
      click(row.btn)
      ck(f.decks[deck.key], "turned in")
      for _, c in ipairs(deck.cards) do f.spares[c.id] = 1; f.album[c.id] = 2 end
      v:Update()
      -- (1.9.1) the re-deal is Professor Paleo's raise: Raise opens his dialog, and its button raises the deck
      ck(row.btn.text == "Raise" and row.btn.on and row.status.text:find("Ready to raise", 1, true), "then it can be raised")
      local tk = f.tokens
      click(row.btn)
      local dlg = ap.dialog
      ck(dlg:IsShown() and dlg.key == deck.key and dlg.go.on and dlg.go.text == "Raise", "Raise opens Paleo's dialog")
      click(dlg.go)
      ck(f.tokens == tk + T.FaireLevelTokens(2) and next(f.spares) == nil and T:FaireDeckLevel(deck.key) == 2, "raised for one Spare of each card")
      ck(not dlg:IsShown(), "the dialog closes")
      v:Update()
      ck(row.btn.on and not row.ready and row.status.text:find("Missing 8 cards", 1, true), "no Spares: the row says what is missing and the Wild Cards' cost")
      for _, mc in ipairs(row.cards) do ck(mc.gilded, "Gilded cards show their foil: " .. mc.card.id) end

      -- Lhara's Curios
      v:SetView("curios")
      local cp = v.pages.curios
      f.tokens = 100000
      v:Update()
      local mc = cp.missing[1]
      local want = mc.card
      ck(want and (f.album[want.id] or 0) == 0, "a missing card is offered")
      local price = T:FairePrice("card", want.id)
      click(mc)
      ck((f.album[want.id] or 0) == 1 and f.tokens == 100000 - price, "bought a missing card")
      ck(cp.missing[1].card ~= want, "the bought card leaves the list")
      local bk = cp.backs[2]
      tk = f.tokens
      click(bk)
      ck(f.backs[bk.back.key] and f.back == bk.back.key and f.tokens == tk - F.BACK_PRICE, "bought a card back")
      click(cp.backs[1])
      ck(f.back == cp.backs[1].back.key and f.tokens == tk - F.BACK_PRICE, "an owned back is used for free")
      local c1, c2 = F.CARDS[1], F.CARDS[2]
      f.album[c1.id], f.album[c2.id] = 2, 2
      f.spares[c1.id], f.spares[c2.id] = 3, 1
      v:Update()
      ck(cp.sellAll.on and cp.sellKeep.on, "Spares can be traded")
      tk = f.tokens
      click(cp.sellKeep)
      ck(f.spares[c1.id] == 1 and f.spares[c2.id] == 1 and f.tokens == tk + 2 * F.SPARE_TOKENS[c1.rarity], "trade Spares, keep what raises use (one of each)")
      v:Update()
      ck(not cp.sellKeep.on and cp.sellAll.on, "nothing more to trade while keeping one")
      click(cp.sellAll)
      ck(next(f.spares) == nil and f.tokens == tk + 3 * F.SPARE_TOKENS[c1.rarity] + F.SPARE_TOKENS[c2.rarity], "trade every Spare")
      for _ = 1, 4 do T:TestBoost("fairebanner") end
      v:Update()
      local pz = cp.past[1].prize
      ck(pz, "a missed featured prize comes to Lhara")
      if pz then
        tk = f.tokens
        local pp = T:FairePrice("prize", pz.id)
        click(cp.past[1])
        ck(f.prizes[pz.id] and f.tokens == tk - pp, "bought a missed featured prize")
      end
      f.tokens = 0
      v:Update()
      local tk0 = f.tokens
      click(cp.missing[1])
      ck(f.tokens == tk0 and (f.album[cp.missing[1].card.id] or 0) == 0, "no tokens, no card")

      -- the header ticket: 50 tickets, or a banner the Table hasn't shown
      T.db.faire = nil
      f = T:FaireState()
      T:ShowFaire("table")
      local hb = win.faireButton
      f.tickets = F.SPREAD * F.TICKETS_PER_DRAW - 1
      hb:Update()
      ck(not hb.glowing, "no glow with 49 tickets and the banner seen")
      ck(hb.count.text == T.Commas(f.tickets), "the ticket shows your tickets")
      f.tickets = F.SPREAD * F.TICKETS_PER_DRAW
      hb:Update()
      ck(hb.glowing, "a glow at 50 tickets")
      f.tickets = 0
      T:HideFaire()
      T:TestBoost("fairebanner")
      hb:Update()
      ck(hb.glowing and T:FaireBannerNew(), "a new banner makes the ticket glow")
      T:ShowFaire("odds")
      hb:Update()
      ck(hb.glowing, "the Odds page doesn't count as seeing the banner")
      T:ShowFaire("table")
      hb:Update()
      ck(not hb.glowing and not T:FaireBannerNew(), "the Table shows the banner, and the glow stops")
      T:HideFaire()
      T:TestBoost("faireview")
      hb:Update()
      ck(hb.glowing, "the test boost shows the glow again")
      local tip = tipOf(hb)
      ck(tip:find("New banner", 1, true) and tip:find("Prize Tickets", 1, true), "the ticket's tooltip tells about the new banner")

      -- the banner shows this fortnight's featured prizes
      T:ShowFaire("table")
      local bn = T:FaireBanner()
      local ban = v.pages.table.banner
      ck(ban.legName.text and ban.legName.text:find(bn.legendary.name, 1, true), "the banner shows the featured Legendary")
      ck(ban.foot.text:find("New banner in", 1, true), "the banner says when it changes")
      return table.concat(fails, "\n")
    ''')
    if r:
        fails.extend(r.split("\n"))

    # no garbage each frame from the view's one OnUpdate and the ticket's glow
    r = lua.execute(PRELUDE + r'''
      local win = T.window
      T:TestBoost("fairegilded")
      local v = T:ShowFaire("album")
      local fr = { v, win.faireButton, win.faireSwitch.faire }
      win.faireButton.glowing, win.faireSwitch.faire.glowing = true, true
      local gilded = 0
      for _, c in ipairs(v.minis) do if c.gilded and c:IsShown() then gilded = gilded + 1 end end
      ck(gilded >= 32, "the Album's Gilded cards shine: " .. gilded)
      local function run(n) for _ = 1, n do for _, x in ipairs(fr) do x.scripts.OnUpdate(x, 0.02) end end end
      local function deep(n) local a, b, c, d, e, g, h, i, j, l, m, o, p, q, r = 1; if n > 0 then return deep(n - 1) + a end return 0 end
      local function settle() collectgarbage("collect"); collectgarbage("stop"); deep(40) end
      run(30)
      settle()
      local k0 = collectgarbage("count")
      run(200)
      local albumKB = collectgarbage("count") - k0
      collectgarbage("restart")
      v:SetView("table")
      run(30)
      settle()
      k0 = collectgarbage("count")
      run(200)
      local tableKB = collectgarbage("count") - k0
      collectgarbage("restart")
      ck(albumKB < 0.5 and tableKB < 0.5, string.format("no garbage each frame: album %.2f KB, table %.2f KB", albumKB, tableKB))
      _garbage = string.format("%.2f/%.2f KB", albumKB, tableKB)
      return table.concat(fails, "\n")
    ''')
    if r:
        fails.extend(r.split("\n"))
    garbage = lua.eval("_garbage")

    # the Compendium's Darkmoon page, and Silas's offer
    r = lua.execute(PRELUDE + r'''
      local f = T:FaireState()
      local c1 = F.CARDS[1]
      f.album[c1.id] = 2
      T:ToggleCompendium()
      local cf = T.compendium
      ck(cf, "the Compendium opens")
      cf.cat = "faire"; cf:Refresh()
      local pg = cf.faireView
      ck(pg and pg:IsShown(), "the Darkmoon page shows")
      if pg then
        local seen = 0
        for _, row in ipairs(pg.rows) do
          for _, mc in ipairs(row.cards) do
            seen = seen + 1
            ck(mc.chance.text == T.FairePct(T:FaireCardChance(mc.card.id)), "the card's chance on the Darkmoon page: " .. mc.card.id)
          end
        end
        ck(seen == #F.CARDS, "every card on the Darkmoon page")
        ck(pg.rows[1].cards[1].gilded, "a Gilded card shows its foil")
        cf.cat = "skin"; cf:Refresh()
        ck(not pg:IsShown(), "another category hides the Darkmoon page")
      end
      T:ShowPouchTrade()
      local pt = T.pouchTrade
      ck(pt and pt.faireBtn, "Silas's offer has a way to the Faire")
      if pt and pt.faireBtn then
        pt.faireBtn.scripts.OnClick(pt.faireBtn)
        ck(T.window and T.window.faireView:IsShown() and T.window.faireView.view == "table", "the button opens the Table")
      end
      return table.concat(fails, "\n")
    ''')
    if r:
        fails.extend(r.split("\n"))

    # layout and reachability: the mock frames keep no points or sizes, so these record them
    r = lua.execute(PRELUDE + r'''
      local function record(o)
        o.SetPoint = function(s, ...) s.pt = { ... } end
        o.SetSize = function(s, w, h) s.w, s.h = w, h end
        o.ClearAllPoints = function(s) s.pt = nil end
        return o
      end
      -- the Compendium's category row fits inside the window (W 800, an 18 px margin each side)
      local cf0 = T.compendium
      if cf0 then cf0:Hide() end
      local cfOld = CreateFrame
      CreateFrame = function(...) return record(cfOld(...)) end
      local cf = T:CreateCompendium()
      cf.cat = "faire"; cf:Refresh()   -- (the Darkmoon page is built on its first draw)
      CreateFrame = cfOld
      ck(cf.catBtns and #cf.catBtns >= 10, "the Compendium keeps its category buttons")
      local right, lastX = 0, -1
      for _, b in ipairs(cf.catBtns or {}) do
        local x = b.pt and b.pt[2] or 0
        ck(x > lastX, "the category buttons run left to right: " .. tostring(b.key))
        lastX = x
        right = math.max(right, x + (b.w or 0))
        -- a rough check that each name fits its button (about 5.5 px a letter plus the button's edges)
        ck(#(b.text or "") * 5.5 + 14 <= (b.w or 0), "the category name fits its button: " .. tostring(b.text))
      end
      ck(right > 0 and right <= 800 - 18, "the category row ends inside the Compendium: " .. right)

      -- the Darkmoon page honours All / Owned / Missing, packed with no gaps
      local f = T:FaireState()
      for i = 1, 5 do f.album[F.CARDS[i].id] = 1 end
      cf:Show()
      cf.cat = "faire"
      local function shownCards()
        local n, ok = 0, true
        for _, row in ipairs(cf.faireView.rows) do
          local k = 0
          for _, mc in ipairs(row.cards) do
            if mc:IsShown() then
              k = k + 1; n = n + 1
              if not (mc.pt and mc.pt[2] == 140 + (k - 1) * 76 and mc.pt[3] == row.y) then ok = false end
              if not mc.chance:IsShown() then ok = false end
            elseif mc.chance:IsShown() then ok = false end
          end
        end
        return n, ok
      end
      local have = 0
      for _, c in ipairs(F.CARDS) do if (f.album[c.id] or 0) > 0 then have = have + 1 end end
      cf.filter = "all"; cf:Refresh()
      local n, packed = shownCards()
      ck(n == #F.CARDS and packed, "All shows every card")
      cf.filter = "owned"; cf:Refresh()
      n, packed = shownCards()
      ck(n == have and packed, "Owned shows only the cards you have, packed left: " .. n .. " of " .. have)
      cf.filter = "missing"; cf:Refresh()
      n, packed = shownCards()
      ck(n == #F.CARDS - have and packed, "Missing shows only the cards you're missing")
      cf.filter = "all"; cf:Refresh()

      -- "Open the Faire" closes the Compendium, which sits above the main window
      local pg = cf.faireView
      pg.open.scripts.OnClick(pg.open)
      ck(not cf:IsShown(), "Open the Faire closes the Compendium")
      ck(T.window.faireView:IsShown() and T.window.faireView.view == "album", "and opens the Album")
      T:HideFaire()

      -- "Deal for": the cats you have sit together at the right, the label next to the leftmost
      local win = T.window
      local v = win.faireView
      for _, b in ipairs(v.dealBtns) do record(b) end
      record(v.dealLabel)
      local allCats = T.db.classData
      T.db.classData = { WARRIOR = allCats.WARRIOR, MAGE = allCats.MAGE }
      v:UpdateTop()
      T.db.classData = allCats
      local xs, left = {}, nil
      for i = #v.dealBtns, 1, -1 do
        local b = v.dealBtns[i]
        if b:IsShown() then xs[#xs + 1] = b.pt and b.pt[2]; left = b end
      end
      ck(#xs == 2 and xs[1] == -12 and xs[2] == -34, "two cats, two icons side by side: " .. table.concat(xs, ","))
      ck(v.dealLabel.pt and v.dealLabel.pt[2] == left and v.dealLabel:IsShown(), "Deal for sits next to the leftmost icon")

      -- Lhara's missed prizes: every one the rotation can leave behind can be reached and bought
      local saved = {}
      for i, p in ipairs(F.FEATURED) do saved[i] = p.later; p.later = nil end
      f.tokens = 100000
      for _ = 1, 16 do T:TestBoost("fairebanner") end
      local legs, epics = T:FairePastPrizes()
      local most = (#F.FEATURED - 1) + (#F.CARNIVAL - 2)
      ck(#legs + #epics == most, "with every Legendary live, " .. most .. " prizes can be missed: " .. (#legs + #epics))
      T:ShowFaire("curios")
      local cp = v.pages.curios
      local calls, pp = 0, T.FairePastPrizes
      T.FairePastPrizes = function(...) calls = calls + 1; return pp(...) end
      cp:Update()
      T.FairePastPrizes = pp
      ck(calls == 1, "Lhara's page builds the missed list once per update: " .. calls)
      local seenP, count = {}, 0
      cp.pastPage = 1; cp:Update()
      for _ = 1, 5 do
        for _, b in ipairs(cp.past) do
          if b:IsShown() and b.prize and not seenP[b.prize.id] then
            seenP[b.prize.id] = true; count = count + 1
            local want = b.prize.rarity == 5 and F.PAST_LEGENDARY_PRICE or F.PAST_EPIC_PRICE
            ck(T:FairePrice("prize", b.prize.id) == want and b.price.text:find(tostring(want), 1, true), "the shown price is Lhara's price: " .. b.prize.id)
          end
        end
        if cp.pastNext:IsShown() then cp.pastNext.scripts.OnClick(cp.pastNext) end
      end
      ck(count == most, "every missed prize can be reached by paging: " .. count .. " of " .. most)
      ck(cp.pastNext:IsShown() == (most > #cp.past), "the pager shows when the list is longer than a page")
      local lastB
      for _, b in ipairs(cp.past) do if b:IsShown() then lastB = b end end
      if lastB then
        local id = lastB.prize.id
        lastB.scripts.OnClick(lastB)
        ck(f.prizes[id], "a prize on the last page can be bought")
      end
      for i, p in ipairs(F.FEATURED) do p.later = saved[i] end
      T:HideFaire()

      -- compact: the Faire shows even with the character view or the page menu over the Quests page
      if win.SetCompact then
        win:SetCompact(true)
        local qt
        for i, nm in ipairs(win.tabNames) do if nm == "Quests" then qt = i end end
        win:SelectTab(qt)
        win:ShowCharacterView(true)
        local had = win.compactChar
        T:ShowFaire("table")
        ck(had and not win.compactChar, "ShowFaire closes the character view")
        ck(v:IsShown() and win.tab == qt, "and the Faire shows")
        T:HideFaire()
        win.menuOpen = true
        T:ShowFaire("table")
        ck(not win.menuOpen and v:IsShown(), "ShowFaire closes the compact page menu")
        T:HideFaire()
        win:SetCompact(false)
      end
      return table.concat(fails, "\n")
    ''')
    if r:
        fails.extend(r.split("\n"))

    # the text rules on everything the view shows: a second view built here so its objects are known,
    # every page drawn on a full save, then every label and tooltip line read
    r = lua.execute(PRELUDE + r'''
      local win = T.window
      for _, k in ipairs({ "faire1000", "fairetokens", "fairebox", "fairespares", "fairefortunes", "fairelegpity" }) do T:TestBoost(k) end
      for _ = 1, 5 do T:TestBoost("fairebanner") end
      local f = T:FaireState()
      for i = 1, 30 do f.album[F.CARDS[i].id] = nil end
      T:FaireDraw(30)
      local qp
      for i, n in ipairs(win.tabNames) do if n == "Quests" then qp = win.parts.pages[i] end end
      local n0 = #_frames
      local v = T.UI.FaireView(qp, win)
      local hb = T.UI.FaireHeaderButton(win)
      local n1 = #_frames
      v:Show()
      local texts, tips, lines = 0, 0, 0
      local bad = {}
      local function sweep(s, where)
        if type(s) ~= "string" then return end
        if s:find("!", 1, true) or s:find("\226\128\148", 1, true) or s:find("\226\128\147", 1, true) then bad[#bad + 1] = where .. ": " .. s end
      end
      for _, k in ipairs(T.FAIRE_VIEWS) do
        v:SetView(k)
        hb:Update()
        for i = n0 + 1, n1 do
          local o = _frames[i]
          if o.text then texts = texts + 1; sweep(o.text, k .. " label") end
          if o.scripts.OnEnter and o.shown then
            local t, nl = tipOf(o)
            tips, lines = tips + 1, lines + nl
            sweep(t, k .. " tooltip")
          end
        end
      end
      ck(#bad == 0, "no exclamation marks or em dashes:\n    " .. table.concat(bad, "\n    "))
      ck(texts > 200 and tips > 60 and lines > 150, string.format("the sweep read enough: %d labels, %d tooltips, %d lines", texts, tips, lines))
      _sweep = string.format("%d labels, %d tooltips, %d lines", texts, tips, lines)
      return table.concat(fails, "\n")
    ''')
    if r:
        fails.extend(r.split("\n"))
    sweep = lua.eval("_sweep")

    # the source: no exclamation marks or em dashes in the Faire's files, and the new art is a power of two
    for name in ("UI_Faire.lua", "Faire.lua", "FaireData.lua", "FairePouches.lua", "FaireBounties.lua",
                 "UI_FairePouches.lua", "UI_FaireBounties.lua", "FaireReveal.lua"):
        src = open(os.path.join(ROOT, name), encoding="utf-8").read()
        ck("!" not in src.replace("~=", "") and "—" not in src and "–" not in src, name + ": no exclamation marks or dashes")
    notes = open(os.path.join(ROOT, "notes", "1.7.17", "faire.md"), encoding="utf-8").read()
    ck("!" not in notes and "—" not in notes, "the notes: no exclamation marks or em dashes")
    toc = open(os.path.join(ROOT, "TapCatForever.toc")).read().split()
    ck(toc.index("FaireReveal.lua") < toc.index("UI_Faire.lua") < toc.index("Compendium.lua"), "UI_Faire.lua loads after the reveal")
    for name in ("banner_goldshire", "banner_mulgore", "meter"):
        path = os.path.join(ROOT, "Art", "faire", name + ".tga")
        ck(os.path.exists(path), "art: " + name)
        if os.path.exists(path):
            with open(path, "rb") as fh:
                head = fh.read(18)
            w, h = head[12] | (head[13] << 8), head[14] | (head[15] << 8)
            ck(w & (w - 1) == 0 and h & (h - 1) == 0, "%s is a power of two: %dx%d" % (name, w, h))

    assert not fails, "faire view section:\n  " + "\n  ".join(fails)
    print("faire view section (opens from the switch and the header ticket, closes off the tab, every page on new, full and"
          " broken saves, the Odds page is the deck's odds, the pity bars, draw buttons, the Reading, Deck Boxes, Deal for,"
          " History, Paleo, Lhara, the ticket's glow, the Compendium page, Silas's link, garbage %s, text sweep %s):"
          " all checks passed" % (garbage, sweep))
