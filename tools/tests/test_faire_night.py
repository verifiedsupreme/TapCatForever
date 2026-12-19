# 1.9.1: the Cozy Night Fair (UI_FaireNight.lua, UI_Faire.lua, UI_FaireBounties.lua, FaireReveal.lua). The Faire
# side as a warm night at the fair, with fewer buttons. Checked here:
# - one Deal button: "Deal N cards" deals every card the tickets cover (N = tickets / 10, up to 100 a click), its
#   cost under it; under 10 tickets it is grey and says "10 tickets for a card"; the old Draw a card, Spread of
#   Five and Deal everything buttons are gone (and their words with them)
# - three pages in a bottom bar (Sayge's Table, Ticket Booth, Album) with badges for what waits on each, and where
#   everything moved: the Odds on the Promise's "?", Lhara's Curios on the Booth's stall and the token counter,
#   the History on the Album's Lately strip, Professor Paleo's raise on the Album's rows, "Deal for" and Dark
#   Fortunes in the class bubble's picker, the featured banner as the star prize, the tickets and tokens as
#   counters (the ticket's + goes to the Booth), the Quests | Darkmoon Faire switch as a pill
# - Sayge's free Reading is an orb only while it is ready, a Deck Box an orb only while one waits, with its count
# - Sayge's Promise is 10 lanterns for the nearest guarantee, with all three counts in the tooltip
# - Sayge is your grey cat with a turban worn over the cat's own drawing, above the eyes
# - the reveal at night: the tent, Sayge, the chips (new, Spares, the best rarity) and Collect; a Haul keeps the
#   plain dialog; quick reveals still turn everything over at once
# - every page and popup fits the 560 x 494 page in the full, narrow and compact layouts, the night panels of a
#   page never overlap, and nothing moving makes garbage
# - the art is power-of-two TGA and small; the notes have a For players paragraph; no exclamation marks
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

PRELUDE = r'''
  local T = TapCatForever
  local F = T.FAIRE
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  T.db.ui.testMode = true
  T.db.ui.sound = false
  BreakUpLargeNumbers = nil   -- (the real client's commas; the mock has none)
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
  local function skipReveal()
    local r = T.FaireRevealFrame
    if r and r.shown then r:SkipToEnd(); r:Hide(); if r.scripts.OnHide then r.scripts.OnHide(r) end end
  end
'''

# frames remember their parent, points and size (the mock forgets them), so the layout can be measured
RECORDER = r'''
  local realCreateFrame = CreateFrame
  local install
  local function region(kind, parent, maker, font, layer)
    local o = maker(parent)
    o._parent, o._region, o._font, o._layer = parent, kind, font, layer
    install(o)
    return o
  end
  install = function(f)
    f._pts = {}
    f.SetSize = function(s, w, h) s._w, s._h = w, h end
    f.SetWidth = function(s, w) s._w = w end
    f.SetHeight = function(s, h) s._h = h end
    f.ClearAllPoints = function(s) s._pts = {} end
    f.SetPoint = function(s, ...) s._pts[#s._pts + 1] = { ... } end
    f.SetAllPoints = function(s, rel) s._pts = { { "TOPLEFT", rel or false, "TOPLEFT", 0, 0 }, { "BOTTOMRIGHT", rel or false, "BOTTOMRIGHT", 0, 0 } } end
    f.SetBlendMode = function(s, m) s._blend = m end
    f.SetFont = function(s, file, size, flags) s._ffile, s._fsize = file, size end
    local ct, cf = f.CreateTexture, f.CreateFontString
    f.CreateTexture = function(s, name, layer) return region("Texture", s, function(p) return ct(p) end, nil, layer) end
    f.CreateFontString = function(s, name, layer, font) return region("FontString", s, function(p) return cf(p) end, font, layer) end
  end
  CreateFrame = function(kind, name, parent, template)
    local f = realCreateFrame(kind, name, parent, template)
    f._parent, f._kind = parent, kind
    install(f)
    return f
  end
'''


def tga_head(path):
    with open(path, "rb") as fh:
        h = fh.read(18)
    return h[12] | (h[13] << 8), h[14] | (h[15] << 8), h[2]


def check(seed, load_addon):
    fails = []

    def ck(c, m):
        if not c:
            fails.append(m)

    lua = load_addon(login=False)
    lua.execute("math.randomseed(%d)" % seed)
    lua.execute(RECORDER)
    lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    lua.execute("TapCatForever:SetClass('WARRIOR'); TapCatForever:SetClass('MAGE'); TapCatForever:ToggleWindow(); TapCatForever.window:SelectTab(TapCatForever.window.TAB_QUESTS)")

    def run(code, label):
        r = lua.execute(PRELUDE + code + "\n return table.concat(fails, '\\n')")
        if r:
            fails.extend(label + ": " + x for x in r.split("\n"))

    # ---------------------------------------------------------------- one Deal button
    run(r'''
      local win = T.window
      local f = T:FaireState()
      local v = T:ShowFaire("table")
      local d = v.pages.table.draws
      ck(d.deal and d.btn.one == nil and d.btn.spread == nil, "one Deal button, no Draw a card or Spread of Five")
      local cost = F.TICKETS_PER_DRAW
      for _, c in ipairs({ { 0, false, "10 tickets for a card" }, { 9, false, "10 tickets for a card" }, { 10, true, "Deal 1 card" },
                           { 137, true, "Deal 13 cards" }, { 999, true, "Deal 99 cards" }, { 1000, true, "Deal 100 cards" }, { 54321, true, "Deal 100 cards" } }) do
        f.tickets = c[1]
        v:Update()
        ck(d.deal.on == c[2] and d.deal.text == c[3], string.format("%d tickets: %s, got %s", c[1], c[3], tostring(d.deal.text)))
        ck(T.FaireDealCount() == math.min(F.DEAL_MAX, math.floor(c[1] / cost)), "the count is tickets / 10, up to 100")
      end
      f.tickets = 137
      v:Update()
      ck(d.deal.sub.text == "130 tickets", "the cost under it: " .. tostring(d.deal.sub.text))
      f.tickets = 5000
      v:Update()
      ck(d.deal.sub.text == "1,000 of 5,000 tickets", "the cost has commas, and says when it spends part of the tickets: " .. tostring(d.deal.sub.text))
      f.tickets = 1009
      v:Update()
      ck(d.deal.sub.text == "1,000 tickets", "exactly 100 cards' worth: just the cost: " .. tostring(d.deal.sub.text))
      -- a click deals them all, in one reveal
      f.tickets = 137
      local draws, spent = f.stats.draws, f.stats.spent
      click(d.deal)
      local r = T.FaireRevealFrame
      ck(f.stats.draws == draws + 13 and f.stats.spent == spent + 130 and r and r.shown and #r.list == 13, "Deal 13 cards deals 13 cards for 130 tickets")
      skipReveal()
      -- under 10 tickets a click does nothing
      f.tickets = 7
      v:Update()
      draws = f.stats.draws
      click(d.deal)
      ck(f.stats.draws == draws and f.tickets == 7, "a grey Deal does nothing")
      -- the old buttons' words are nowhere on the Faire side
      local said = {}
      for _, o in ipairs(_frames) do if type(o.text) == "string" then said[#said + 1] = o.text end end
      local all = table.concat(said, "\n")
      ck(not all:find("Draw a card", 1, true) and not all:find("Spread of Five", 1, true) and not all:find("Deal everything", 1, true), "no Draw a card, Spread of Five or Deal everything anywhere")
      ck(tipOf(d.deal):find("up to " .. F.DEAL_MAX .. " a click", 1, true), "its tooltip says up to 100 a click")
    ''', "deal")

    # ---------------------------------------------------------------- three pages, and where everything moved
    run(r'''
      local win = T.window
      local f = T:FaireState()
      local v = T:ShowFaire("table")
      ck(#v.tabs == 3 and v.tabs[1].key == "table" and v.tabs[2].key == "booth" and v.tabs[3].key == "album", "three pages in the bottom bar")
      ck(#T.FAIRE_TABS == 3 and #T.FAIRE_VIEWS == 6, "three pages and three popups")
      for _, b in ipairs(v.tabs) do
        click(b)
        ck(v.view == b.key and v.pages[b.key]:IsShown() and b.lit:IsShown(), "the " .. b.key .. " page and its lit tab")
      end
      -- badges: the Reading and Deck Boxes on the Table, a ripe coffer on the Booth, a ready deck on the Album
      v:SetView("album")
      f.deckBoxes, f.readingDay = 2, ""
      f.coffer = { t = time() - F.COFFER_RIPE - 5 }
      v:Update()
      ck(v.tabs[1].badge:IsShown() and v.tabs[1].badge.text.text == "3", "the Table's badge: 2 Deck Boxes and the Reading")
      ck(v.tabs[2].badge:IsShown() and v.tabs[2].badge.text.text == "1", "the Booth's badge: a ripe coffer")
      ck(not v.tabs[3].badge:IsShown(), "no badge on the page you are on")
      f.deckBoxes, f.coffer = 0, nil
      f.readingDay = T.FaireServerDay()
      v:SetView("table"); v:Update()
      ck(not v.tabs[1].badge:IsShown() and not v.tabs[2].badge:IsShown(), "nothing waits, no badges")
      -- the Odds: the Promise's "?" (its tooltip, and a click opens the odds popup over the Table)
      local m = v.pages.table.pity
      ck(tipOf(m.help):find("Next card", 1, true), "the ? has the next card's odds")
      click(m.help)
      ck(v.view == "odds" and v.tab == "table" and v.pages.odds:IsShown(), "the ? opens the Odds")
      click(v.pages.odds.popup.close)
      ck(v.view == "table", "and closes back to the Table")
      -- Lhara's Curios: the Booth's stall and the token counter
      v:SetView("booth")
      click(v.pages.booth.shop)
      ck(v.view == "curios" and v.tab == "booth", "the Booth's stall opens Lhara's Curios")
      v:SetView("table")
      click(v.tokenPill)
      ck(v.view == "curios", "and so does the token counter")
      -- the ticket counter's + goes to the Booth
      click(v.ticketPill.plus)
      ck(v.view == "booth", "the ticket's + goes to the Ticket Booth")
      -- the History: the Album's Lately strip
      T:FaireDraw(1); skipReveal()
      v:SetView("album")
      local la = v.pages.album.lately
      ck(la.tiles[1]:IsShown() and la.tiles[1].res == f.history[#f.history], "Lately shows your newest card")
      click(la.all)
      ck(v.view == "history" and v.tab == "album", "See all opens the History")
      -- Professor Paleo's raise on the Album's rows
      local deck = F.DECKS[1]
      for _, c in ipairs(deck.cards) do f.album[c.id] = 2; f.spares[c.id] = 1 end
      f.decks[deck.key] = true; f.levels[deck.key] = 1
      v:SetView("album")
      local row = v.pages.album.decks[1]
      ck(row.btn:IsShown() and row.btn.text == "Raise to 2" and row.btn.kind == "amber", "a ready deck: Raise to 2 on its row")
      click(row.btn)
      ck(v.pages.album.dialog:IsShown(), "Raise opens Professor Paleo")
      v.pages.album.dialog:Hide()
      f.spares[deck.cards[8].id] = nil
      v:Update()
      ck(row.fill:IsShown() and row.fill.text:find("Fill for", 1, true) and row.status.text == "1 spare short", "a Spare short: Fill for N tokens: " .. tostring(row.fill.text))
      ck(v.pages.booth.paleoCard == nil, "no Professor Paleo card on the Booth")
      -- Deal for and Dark Fortunes: the class bubble
      v:SetView("table")
      ck(v.classBubble:IsShown() and #v.dealBtns == #T.CLASSES, "one class bubble")
      click(v.classBubble)
      ck(v.picker:IsShown() and v.picker.fortunes:IsShown(), "the bubble opens the picker with the Dark Fortunes")
      click(v.classBubble)
      ck(not v.picker:IsShown(), "a second click closes it")
      -- the star prize: the Legendary and its two Epics, the next banner in the tooltip
      local st = v.pages.table.banner
      local bn = T:FaireBanner()
      ck(st.leg == bn.legendary and st.ep[1].prize == bn.epics[1] and st.ep[2].prize == bn.epics[2], "the star prize")
      local nb = T:FaireBanner(1)
      ck(tipOf(st):find(nb.legendary.name, 1, true), "the next banner is in its tooltip")
      -- the counters and the switch pill
      f.tickets, f.tokens = 1234, 56789
      v:Update()
      ck(v.ticketPill.value.text == "1,234" and v.tokenPill.value.text == "56,789", "two counters with commas")
      local sw = win.faireSwitch
      ck(sw.pill and sw.faire.lit and sw.faire.lamp:IsShown() and not sw.quests.lamp:IsShown(), "the switch is a pill, the Faire half lit")
    ''', "pages")

    # ---------------------------------------------------------------- the orbs and the lanterns
    run(r'''
      local f = T:FaireState()
      local v = T:ShowFaire("table")
      local d = v.pages.table.draws
      f.readingDay = ""
      v:Update()
      ck(d.reading:IsShown(), "the Reading's gift orb while it is ready")
      click(d.reading)
      skipReveal()
      v:Update()
      ck(not d.reading:IsShown(), "and gone once it is done")
      f.deckBoxes = 0; v:Update()
      ck(not d.box:IsShown(), "no Deck Box, no orb")
      f.deckBoxes = 3; v:Update()
      ck(d.box:IsShown() and d.box.badge.text.text == "3", "a Deck Box orb with its count")
      click(d.box); skipReveal(); v:Update()
      ck(f.deckBoxes == 2 and d.box.badge.text.text == "2", "opening one counts down")
      f.deckBoxes = 0
      -- the lanterns
      local m = v.pages.table.pity
      ck(#m.lan == 10, "10 lanterns")
      for _, c in ipairs({ { 0, 0, "e", 0 }, { 0, 15, "e", 5 }, { 0, 29, "e", 9 }, { 80, 3, "l", 8 }, { 88, 0, "l", 9 } }) do
        f.pity.l, f.pity.e = c[1], c[2]
        v:Update()
        local lit = 0
        for _, g in ipairs(m.glows) do if g.on then lit = lit + 1 end end
        ck(m.key == c[3] and m.lit == c[4] and lit == c[4], string.format("pity %d/%d: %s with %d lit (got %s, %d)", c[1], c[2], c[3], c[4], tostring(m.key), m.lit or -1))
      end
      local tip = tipOf(m)
      ck(tip:find("Legendary: 88 of " .. F.LEG_HARD, 1, true) and tip:find("Epic or better: 0 of " .. F.EPIC_HARD, 1, true) and tip:find("Rare or better:", 1, true),
        "the meter's tooltip has all three: " .. tip)
      f.pity.l, f.pity.e = 0, 0
    ''', "orbs")

    # ---------------------------------------------------------------- Sayge
    run(r'''
      local v = T:ShowFaire("table")
      local sg = v.pages.table.stage.sayge
      ck(sg and sg.cat and sg.turban, "Sayge: the cat and the turban over it")
      ck(sg.cat.look and sg.cat.look.fur and sg.cat.look.fur.id == "fur_silver", "Sayge is the grey cat")
      -- the turban sits over the top of the head, its brim above the eyes (the face clear): on the cat drawing the
      -- eyes are in the head's middle band, below 55% of its height
      local e = T.VEC and T.VEC["cat:head_t"]
      ck(e, "the cat's head drawing")
      if e then
        local s = sg.cat.size / 512
        local p = sg.turban._pts[1]
        local bottom = -(p[5])       -- the turban's bottom, down from the cat's top
        ck(p[1] == "BOTTOM" and p[2] == sg.cat.frame, "the turban is worn on the cat's own frame")
        ck(bottom <= (e[3] + e[5] * 0.55) * s, string.format("the turban's brim (%.0f) stays above the eyes (%.0f)", bottom, (e[3] + e[5] * 0.55) * s))
        ck(bottom > (e[3] + e[5] * 0.2) * s, "and sits on the head, not floating over it")
        ck(sg.over._parent == sg and sg.turban._parent == sg.over, "worn on its own frame over the cat drawing")
      end
    ''', "sayge")

    # ---------------------------------------------------------------- (review) badges, old saved pages, the Booth
    run(r'''
      local v = T:ShowFaire("table")
      local f = T:FaireState()
      local bx = v.pages.table.draws.box
      f.deckBoxes = 3; v:Update()
      local w1 = bx.badge._w
      f.deckBoxes = 12; v:Update()
      ck(bx.badge.text.text == "12" and bx.badge._w > w1, "a two-digit count widens its badge: " .. tostring(bx.badge._w) .. " " .. tostring(w1))
      f.deckBoxes = 140; v:Update()
      ck(bx.badge.text.text == "99+", "past 99 the badge says 99+: " .. tostring(bx.badge.text.text))
      f.deckBoxes = 0; v:Update()
      ck(not bx.badge.shown, "no Deck Box, no badge")
      -- a page saved by the build before (a popup now) opens the page it belongs to
      for old, page in pairs({ curios = "booth", history = "album", odds = "table", booth = "booth", album = "album", nonsense = "table" }) do
        T:HideFaire()
        T.db.ui.faireView = old
        v.view = nil   -- (as at login: the page comes from the save)
        local vv = T:ShowFaire()
        ck(vv.tab == page and vv.view == page, string.format("a saved %s opens %s, got %s", old, page, tostring(vv.view)))
      end
      -- the Booth: no coffer, no Open; the punch card's stars are its stamps
      T:ShowFaire("booth")
      local bp = v.pages.booth
      f.coffer = nil; bp:Update()
      ck(not bp.openCoffer.shown, "no coffer: no Open button")
      f.coffer = { t = time() - 3600 }; bp:Update()
      ck(bp.openCoffer.shown and bp.openCoffer.on, "a coffer: its Open button")
      T:ShowFaire("table")
    ''', "badges")

    # ---------------------------------------------------------------- the reveal at night
    run(r'''
      local f = T:FaireState()
      f.tickets = 1e6
      T:FaireDraw(13)
      local r = T.FaireRevealFrame
      ck(r.nightOn and r.night.shown and r.night.front.shown, "a deal plays in Sayge's tent")
      ck(r.night.sayge and r.night.sayge.turban, "Sayge watches")
      r:SkipToEnd()
      local chips = 0
      for _, c in ipairs(r.night.chips) do if c.shown then chips = chips + 1 end end
      ck(chips >= 1 and r.collect.shown and r.collect.kind == "amber", "the chips and the Collect lantern: " .. chips)
      local best = r.cards[13]
      ck(best.slotS > r.cards[1].slotS and best.slotY > r.cards[1].slotY, "the best card large, over the arc")
      -- (review) the words never go under a card, the arc's cards show no words, the chips stay clear of
      -- Collect, and a big deal gets the best card large at the top with the rest in rows under it
      local function fits(label)
        local lowest = 0
        for i = 1, r.used do
          local c = r.cards[i]
          local fromTop = r.sh / 2 - (c.slotY or c.y) + c.h * (c.slotS or c.s) / 2
          lowest = math.max(lowest, fromTop)
        end
        local wordsTop = r.nightPH - (60 + r.nightWords)
        ck(58 + lowest + 8 <= wordsTop + 0.5, string.format("%s: the words (from %.0f) stay under the lowest card (%.0f)", label, wordsTop, 58 + lowest))
        ck(58 + lowest <= r.nightPH - 124 + 0.5, label .. ": the cards stay over Sayge's head")
        local right = 0
        for _, c in ipairs(r.night.chips) do
          if c.shown then
            local pt = c._pts[#c._pts]
            right = math.max(right, pt[4] + c.w)
          end
        end
        ck(right <= 720 - 22 - 138 - 4, label .. ": the chips end clear of Collect: " .. right)
      end
      fits("13 cards")
      ck(best.style == "big" and best.short and best.name.shown and best.name.text == (best.item.deck and best.item.deck.name or best.name.text), "the best card is the big card, its deck on its scroll")
      for j = 1, 12 do ck(r.cards[j].quiet and not r.cards[j].name.shown, "the arc's card " .. j .. " shows no words") end
      ck(r.night.bestName.shown and r.night.bestName.text == best.item.name and r.night.bestRar.shown, "the best card's name and rarity under it")
      for _, c in ipairs(r.night.chips) do
        if c.shown then ck(not c.text.text:find("Spare", 1, true), "the chips say spares in small letters: " .. c.text.text) end
      end
      skipReveal()
      f.pity.l = F.LEG_HARD - 1
      T:FaireDraw(100)
      ck(r.mode == "grid" and r.bestCard == r.cards[100] and r.bestCard.style == "big", "100 cards: the best card large")
      for i = 1, 99 do
        local c = r.cards[i]
        if c.style ~= "tile" or c.slotY >= r.bestCard.slotY then ck(false, "100 cards: small card " .. i .. " under the best one"); break end
      end
      r:SkipToEnd()
      fits("100 cards")
      ck(r.bestCard.item.r == 5, "the Legendary is the best card")
      ck(r.nightPH + 2 * 10 + 16 <= 768, "100 cards fit a 768 screen: " .. r.nightPH)
      skipReveal()
      T:FaireDraw(16)
      local lastRow = 0
      for i = 1, 15 do lastRow = math.max(lastRow, r.cards[i].row) end
      ck(lastRow == 1, "16 cards: one row of 15 under the best card")
      r:SkipToEnd(); fits("16 cards")
      skipReveal()
      -- quick reveals: everything turns over at once
      T.db.ui.chestAnim = false
      T:FaireDraw(8)
      ck(r.quick and r.mode == "spread", "quick reveal")
      for _ = 1, 40 do r.scripts.OnUpdate(r, 0.05) end
      ck(r.done, "quick: done within two seconds")
      for j = 1, 8 do ck(r.cards[j].faceUp, "quick: card " .. j .. " face up") end
      T.db.ui.chestAnim = nil
      r:Hide(); r.scripts.OnHide(r)
      -- a Haul from the Treasure Bag keeps the plain dialog
      T:PlayFaireReveal({ { T.ITEMS.fur_silver, false } }, "haul", 1)
      ck(not r.nightOn and not r.night.shown, "a Haul is not in the tent")
      r:SkipToEnd(); r:Hide(); r.scripts.OnHide(r)
    ''', "reveal")



    # ---------------------------------------------------------------- nothing moving makes garbage (a runtime of its own,
    # with no recorder: the recorder's points are tables of their own)
    glua = load_addon()
    glua.execute("math.randomseed(%d)" % seed)
    r = glua.execute(PRELUDE + "T:SetClass('WARRIOR'); T:SetClass('MAGE'); T:ToggleWindow()\n" + r'''
      local win = T.window
      local v = T:ShowFaire("table")
      local f = T:FaireState()
      f.readingDay, f.deckBoxes, f.tickets = "", 2, 500
      v:Update()
      local function deep(n) local a, b, c, d, e, g, h, i, j, l, m, o, p, q, r = 1; if n > 0 then return deep(n - 1) + a end return 0 end
      local out = {}
      for _, k in ipairs({ "table", "booth", "album" }) do
        v:SetView(k)
        local bp = v.pages.booth
        local function step()
          v.scripts.OnUpdate(v, 0.02)
          if k == "booth" and bp.scripts.OnUpdate then bp.scripts.OnUpdate(bp, 0.02) end
          win.faireSwitch.faire.scripts.OnUpdate(win.faireSwitch.faire, 0.02)
        end
        for _ = 1, 30 do step() end
        collectgarbage("collect"); collectgarbage("stop"); deep(40)
        local k0 = collectgarbage("count")
        for _ = 1, 200 do step() end
        local kb = collectgarbage("count") - k0
        collectgarbage("restart")
        -- (the Booth reads the coffer once a second and writes its words only when the minute changes)
        ck(kb < 0.5, string.format("%s: no garbage each frame: %.2f KB", k, kb))
        out[#out + 1] = string.format("%.2f", kb)
      end
      local f2 = T:FaireState()
      f2.tickets = 1e6
      T:FaireDraw(5)
      local r = T.FaireRevealFrame
      -- the motes move without making garbage
      T:FaireDraw(5)
      local function deep(n) local a, b, c, d, e, g, h, i, j, l, m, o, p, q, rr = 1; if n > 0 then return deep(n - 1) + a end return 0 end
      for _ = 1, 30 do r.scripts.OnUpdate(r, 0.02) end
      r:SkipToEnd()
      collectgarbage("collect"); collectgarbage("stop"); deep(40)
      local k0 = collectgarbage("count")
      for _ = 1, 200 do r.scripts.OnUpdate(r, 0.02) end
      local kb = collectgarbage("count") - k0
      collectgarbage("restart")
      ck(kb < 0.5, string.format("the tent's motes make no garbage: %.2f KB", kb))
      r:Hide(); r.scripts.OnHide(r)
      _garbage = table.concat(out, "/")
      return table.concat(fails, "\n")
    ''')
    if r:
        fails.extend("garbage: " + x for x in r.split("\n"))
    garbage = glua.eval("_garbage")

    # ---------------------------------------------------------------- fitting the page in every layout
    fit = lua.execute(PRELUDE + r'''
      local win = T.window
      local PW, PH, EDGE = 560, 494, 2
      local qt
      for i, n in ipairs(win.tabNames) do if n == "Quests" then qt = i end end
      local page = win.parts.pages[qt]
      local v = win.faireView
      local function frac(p)
        p = p:upper()
        return p:find("LEFT") and 0 or p:find("RIGHT") and 1 or 0.5, p:find("TOP") and 1 or p:find("BOTTOM") and 0 or 0.5
      end
      local rects
      local function rect(o)
        if o == page then return 0, -PH, PW, 0 end
        if rects[o] then return unpack(rects[o]) end
        rects[o] = { 0, 0, 0, 0 }
        local xs, ys = {}, {}
        for _, p in ipairs(o._pts or {}) do
          local point, rel, rp, x, y = p[1], p[2], p[3], p[4], p[5]
          if type(rel) == "number" then point, rel, rp, x, y = point, nil, point, rel, rp
          elseif type(rp) == "number" then x, y, rp = rp, x, point end
          rp = rp or point
          if rel == nil or rel == false then rel = o._parent end
          local l, b, r, t = 0, -PH, PW, 0
          if rel and rel ~= UIParent then l, b, r, t = rect(rel) end
          local hx, vy = frac(rp)
          local ph, pv = frac(point)
          xs[ph] = l + (r - l) * hx + (x or 0)
          ys[pv] = b + (t - b) * vy + (y or 0)
        end
        local w, h = o._w or 0, o._h or 0
        local l, r, b, t
        if xs[0] and xs[1] then l, r = xs[0], xs[1] elseif xs[0] then l, r = xs[0], xs[0] + w
        elseif xs[1] then l, r = xs[1] - w, xs[1] elseif xs[0.5] then l, r = xs[0.5] - w / 2, xs[0.5] + w / 2 else l, r = 0, w end
        if ys[0] and ys[1] then b, t = ys[0], ys[1] elseif ys[1] then b, t = ys[1] - h, ys[1]
        elseif ys[0] then b, t = ys[0], ys[0] + h elseif ys[0.5] then b, t = ys[0.5] - h / 2, ys[0.5] + h / 2 else b, t = -h, 0 end
        rects[o] = { l, b, r, t }
        return l, b, r, t
      end
      local function visible(o, root)
        local x = o
        while x and x ~= root do if not x.shown then return false end; x = x._parent end
        return x == root and root.shown
      end
      local out, n = {}, 0
      local function sweep(root, label)
        rects = {}
        local panels = {}
        for _, o in ipairs(_frames) do
          local up, inside = o._parent, false
          while up do if up == root then inside = true; break end; up = up._parent end
          -- the night's own pieces: plush panels, lantern buttons, orbs, pills and the words on them (Sayge's cat
          -- drawing is left out: it is the cat's own art, held inside the tent)
          if inside and visible(o, root) and (o.night or o.parts or o._kind == "Button" or (o._region == "FontString" and o.text and o.text ~= "" and o._w)) then
            n = n + 1
            local l, b, r, t = rect(o)
            if b < -PH + EDGE - 0.5 or t > -EDGE + 0.5 or l < EDGE - 0.5 or r > PW - EDGE + 0.5 then
              out[#out + 1] = string.format("%s: %s at (%.0f,%.0f)-(%.0f,%.0f) leaves the page", label, tostring(o._kind or o._region), l, b, r, t)
            end
            if o.night and not o.over and o._parent == root then panels[#panels + 1] = { l, b, r, t } end
          end
        end
        for i = 1, #panels do
          for j = i + 1, #panels do
            local a, c = panels[i], panels[j]
            if a[1] < c[3] - 0.5 and c[1] < a[3] - 0.5 and a[2] < c[4] - 0.5 and c[2] < a[4] - 0.5 then
              out[#out + 1] = string.format("%s: two night panels overlap (%.0f,%.0f) and (%.0f,%.0f)", label, a[1], a[4], c[1], c[4])
            end
          end
        end
      end
      for _, k in ipairs({ "faire1000", "fairetokens", "fairebox", "fairespares", "fairefortunes", "fairepouches", "fairejar27" }) do T:TestBoost(k) end
      T:TestBoost("fairelevel10")
      T:FaireState().spares.beasts_a = nil
      T:FaireDraw(20); local r = T.FaireRevealFrame; if r then r:SkipToEnd(); r:Hide() end
      T:FaireState().coffer = { t = time() - 3600 }
      T:FaireState().readingDay = ""
      local modes = { { "full", function() win:SetCompact(false); win:SetPaneShown(true) end },
                      { "narrow", function() win:SetCompact(false); win:SetPaneShown(false) end },
                      { "compact", function() win:SetCompact(true) end } }
      for _, m in ipairs(modes) do
        m[2]()
        win:SelectTab(qt)
        for _, k in ipairs(T.FAIRE_VIEWS) do
          T:ShowFaire(k)
          sweep(v.pages[k], m[1] .. " " .. k)
          sweep(v, m[1] .. " " .. k .. " (the whole side)")
        end
        T:ShowFaire("table"); v:TogglePicker()
        sweep(v.pages.table, m[1] .. " picker")
        v.picker:Hide()
        T:FaireOpenRaise("beasts")
        sweep(v.pages.album, m[1] .. " raise dialog")
        v.pages.album.dialog:Hide()
        -- compact: the bottom bar's short names
        if m[1] == "compact" then ck(v.tabs[1].label.text == "Table" and v.tabs[2].label.text == "Booth", "compact: the short names") end
      end
      win:SetCompact(false); win:SetPaneShown(true)
      ck(n > 500, "the sweep measured enough: " .. n)
      for _, x in ipairs(out) do fails[#fails + 1] = x end
      _fitN = n
      return table.concat(fails, "\n")
    ''')
    if fit:
        fails.extend("fit: " + x for x in fit.split("\n")[:40])

    # ---------------------------------------------------------------- the art, the source and the notes
    art = os.path.join(ROOT, "Art", "faire")
    names = [n for n in os.listdir(art) if n.startswith("n_") and n.endswith(".tga")]
    ck(len(names) >= 12 and len(names) <= 20, "a reasonable count of night textures: %d" % len(names))
    total = 0
    for n in names:
        w, h, kind = tga_head(os.path.join(art, n))
        ck(w & (w - 1) == 0 and h & (h - 1) == 0 and kind in (2, 10), "%s: a power-of-two TGA (%dx%d)" % (n, w, h))
        total += w * h * 4
    ck(total <= 2 * 1024 * 1024, "the night art is small in memory: %d KB" % (total // 1024))
    src = open(os.path.join(ROOT, "UI_Faire.lua"), encoding="utf-8").read() + open(os.path.join(ROOT, "UI_FaireNight.lua"), encoding="utf-8").read()
    import re
    fonts = set(re.findall(r'"(Fonts\\\\[A-Z_]+\.TTF)"', src))
    ck(fonts <= {"Fonts\\\\FRIZQT__.TTF", "Fonts\\\\MORPHEUS.TTF", "Fonts\\\\SKURRI.TTF", "Fonts\\\\ARIALN.TTF"}, "only the client's own fonts: %s" % fonts)
    for name in ("UI_FaireNight.lua", "UI_Faire.lua", "UI_FaireBounties.lua", "FaireReveal.lua"):
        s = open(os.path.join(ROOT, name), encoding="utf-8").read()
        ck("!" not in s.replace("~=", "") and "\u2014" not in s, name + ": no exclamation marks or em dashes")
    toc = open(os.path.join(ROOT, "TapCatForever.toc")).read().split()
    ck(toc.index("UI.lua") < toc.index("UI_FaireNight.lua") < toc.index("UI_FaireBounties.lua") < toc.index("FaireReveal.lua") < toc.index("UI_Faire.lua"),
       "UI_FaireNight.lua loads before everything that uses it")
    notes = os.path.join(ROOT, "notes", "1.9.1", "faire_night.md")
    ck(os.path.exists(notes), "notes/1.9.1/faire_night.md")
    if os.path.exists(notes):
        txt = open(notes, encoding="utf-8").read()
        ck("For players" in txt and "!" not in txt and "\u2014" not in txt, "the notes: a For players paragraph, plain text")

    assert not fails, "faire night:\n  " + "\n  ".join(fails[:60])
    print("faire night section (one Deal button deals all, three pages and their badges, where everything moved, the orbs, the"
          " lanterns, Sayge in a turban, the reveal in the tent, garbage %s KB, %d things fit in three layouts, %d night textures):"
          " all checks passed" % (garbage, lua.eval("_fitN"), len(names)))
