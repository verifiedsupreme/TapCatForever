# 1.8.0 review fixes: the Faire plays fair with the clock and shows what really happened.
# - Daily limits go by the server's day and only a later day starts them over: Sayge's free Reading, the
#   Ticket Jar, hand-reeled bottles and the Quartermaster's weekly Deck Box can't be had again by moving
#   the computer's clock back and forth (the bounty list and Silas's Purse are in test_faire_bounties.py).
#   Older saves with a day far in the future count as none.
# - Sayge's "also saw" cards hold what a real draw would (the featured 50/50, the Epic split), not always
#   the featured Legendary, and they land quietly (no burst on a card that isn't yours).
# - A full Gilded deck or the Carnival set is never named in chat before the card lands: the reveal shows
#   it when the card lands (or at the end when skipped), and the summary names it.
# - The coffer's Open asks first unless it is Golden.
# - (1.9.1) a deal of up to 15 cards uses the Spread's cards, the best one large and the rest in an arc; a bigger deal's grid panel is
#   as tall as its rows and scales down on a short screen; grid tiles mark new and Gilded cards.
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

HEAD = r'''
  local T = TapCatForever
  local F = T.FAIRE
  local db = T.db
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local realTime, realDate, realGST = time, date, GetServerTime
  local clock = realTime({ year = 2033, month = 6, day = 8, hour = 12 })
  local srv = clock
  local function setClock(t) clock = t; time = function() return clock end end
  local function useServer(on) GetServerTime = on and function() return srv end or nil end
  date = function(f, t) return realDate(f, t or clock) end
  local function restore() time, date, GetServerTime = realTime, realDate, realGST end
'''


def check(seed, load_addon):
    fails = []

    def run(lua, code):
        r = lua.execute(HEAD + code + "\n  restore()\n  return table.concat(fails, '\\n')")
        if r:
            fails.extend(r.split("\n"))

    lua = load_addon()
    lua.execute("math.randomseed(%d)" % (seed % 2147483647))
    lua.execute("TapCatForever:SetClass('MAGE'); TapCatForever.db.ui.chat = true; TapCatForever.db.ui.testMode = true")

    # ---------------------------------------------------------------- the clock
    run(lua, r'''
      local play = T.PlayFaireReveal
      T.PlayFaireReveal = nil
      local f = T:FaireState()
      f.tickets = 0
      setClock(clock); useServer(true)
      local D = 86400

      -- Sayge's Reading: once a server day, whatever the computer's clock says
      f.readingDay = ""
      ck(T:FaireReading() ~= nil, "the day's Reading")
      local draws = f.stats.draws
      for k = 1, 10 do
        setClock(srv + (k % 2 == 1 and D or 0))
        ck(not T:FaireReadingReady() and T:FaireReading() == nil, "no Reading from moving the clock (" .. k .. ")")
      end
      ck(f.stats.draws == draws, "ten clock switches gave no free draws: " .. (f.stats.draws - draws))
      srv = srv + D
      ck(T:FaireReadingReady() and T:FaireReading() ~= nil, "the server's next day brings the next Reading")
      -- without a server clock (never in game) only a later day counts: forward gives one, back gives none
      useServer(false)
      setClock(srv + D)
      ck(T:FaireReading() ~= nil, "a clock moved forward: that day's Reading")
      setClock(srv)
      ck(T:FaireReading() == nil, "and back again: none")
      setClock(srv + D)
      ck(T:FaireReading() == nil, "and forward to the same day: none")
      useServer(true)
      -- an older save written with a clock far ahead isn't stuck
      f.readingDay = "20991231"
      ck(T:FaireReadingReady(), "a Reading day far in the future counts as none")
      f.readingDay = "junk"
      ck(T:FaireReadingReady(), "a junk Reading day counts as none")

      -- the Ticket Jar: 30 a server day for the whole account
      f.jar.day, f.jar.n = "", 0
      T:AddTickets(30, "adventure", true)
      ck(T:FaireJar() == 30, "the Jar is full")
      for k = 1, 6 do
        setClock(srv + (k % 2 == 1 and D or -D))
        local g, c = T:AddTickets(3, "adventure", true)
        ck(g == 0 and c == F.JAR_OVERFLOW_COINS and T:FaireJar() == 30, "a moved clock doesn't empty the Jar (" .. k .. ")")
      end
      srv = srv + D
      ck(T:FaireJar() == 0, "the server's next day empties it")
      f.jar.day, f.jar.n = "20991231", 30
      ck(T:FaireJar() == 0, "a Jar day far in the future counts as none")

      -- hand-reeled bottles: two in full a server day, then the buddy's share
      f.bottles.day, f.bottles.n = "", 0
      local full = F.SOURCES.bottle.n
      ck(T:FairePouch("bottle", "Test", false, true) == full and T:FairePouch("bottle", "Test", false, true) == full, "two bottles in full")
      for k = 1, 4 do
        setClock(srv + (k % 2 == 1 and D or -D))
        ck(T:FairePouch("bottle", "Test", false, true) < full, "a moved clock doesn't bring full bottles back (" .. k .. ")")
      end
      srv = srv + D
      ck(T:FairePouch("bottle", "Test", false, true) == full, "the server's next day does")

      -- the Quartermaster's weekly Deck Box: one a server week
      db.guildQM = { weekly = { gm_deckbox = T.QuartermasterWeek() }, bought = {} }
      ck(T:QuartermasterThisWeek("gm_deckbox"), "bought this week")
      for k = 1, 4 do
        setClock(srv + (k % 2 == 1 and 7 * D or -7 * D))
        ck(T:QuartermasterThisWeek("gm_deckbox"), "a moved clock doesn't put it on sale again (" .. k .. ")")
      end
      srv = srv + 7 * D
      ck(not T:QuartermasterThisWeek("gm_deckbox"), "the server's next week does")
      -- without a server clock only a later week counts: forward a week, buy, back: still bought
      useServer(false)
      setClock(srv + 7 * D)
      db.guildQM.weekly.gm_deckbox = T.QuartermasterWeek()
      setClock(srv)
      ck(T:QuartermasterThisWeek("gm_deckbox"), "a week bought ahead still counts when the clock goes back")
      db.guildQM.weekly.gm_deckbox = "20991231"
      ck(not T:QuartermasterThisWeek("gm_deckbox"), "a week far in the future counts as none")
      T.PlayFaireReveal = play
    ''')

    # ---------------------------------------------------------------- what Sayge also saw
    run(lua, r'''
      local play = T.PlayFaireReveal
      T.PlayFaireReveal = nil
      T.db.faire = nil
      local f = T:FaireState()
      local banner = T:FaireBanner()
      local legPrize, legAce, epicFeat, epicEight, epicChest, other = 0, 0, 0, 0, 0, 0
      local featIds = { [banner.epics[1].id] = true, [banner.epics[2].id] = true }
      for i = 1, 400 do
        f.readingDay = ""
        f.pity.l, f.pity.e, f.pity.guar = 85, 29, nil   -- the grey cards are rolled at these odds: mostly Legendary
        local out = T:FaireReading()
        for k = 2, 3 do
          local s = out[k]
          ck(s.seen and s.k == "seen", "a grey card")
          if s.r == 5 then
            if s.prize then ck(s.prize == banner.legendary.id, "a grey featured Legendary is this fortnight's"); legPrize = legPrize + 1
            else ck(s.card and F.CARD_BY_ID[s.card].rarity == 5, "a grey Legendary that isn't featured is an Ace"); legAce = legAce + 1 end
          elseif s.r == 4 then
            if s.prize then ck(featIds[s.prize], "a grey featured Epic"); epicFeat = epicFeat + 1
            elseif s.card then ck(F.CARD_BY_ID[s.card].rarity == 4, "a grey Eight"); epicEight = epicEight + 1
            else ck(s.chest, "a grey Prize Chest"); epicChest = epicChest + 1 end
          else other = other + 1 end
        end
      end
      local legs = legPrize + legAce
      ck(legs > 300, "at Legendary pity 85 the grey cards are mostly Legendary: " .. legs)
      ck(legPrize > legs * 0.35 and legPrize < legs * 0.65, "the featured 50/50 for grey Legendaries: " .. legPrize .. " of " .. legs)
      -- with the featured prize promised, a grey Legendary is the featured one, as a real draw would be
      local promised = 0
      for i = 1, 60 do
        f.readingDay = ""
        f.pity.l, f.pity.guar = 85, true
        local out = T:FaireReading()
        for k = 2, 3 do if out[k].r == 5 then ck(out[k].prize == banner.legendary.id, "promised: featured"); promised = promised + 1 end end
      end
      ck(promised > 0, "some promised grey Legendaries")
      -- Epics: featured, Eights and the chest all turn up
      local e2 = { feat = 0, eight = 0, chest = 0 }
      for i = 1, 300 do
        f.readingDay = ""
        f.pity.l, f.pity.e, f.pity.guar = 0, 29, nil
        local out = T:FaireReading()
        for k = 2, 3 do
          local s = out[k]
          if s.r == 4 then
            if s.prize then e2.feat = e2.feat + 1 elseif s.card then e2.eight = e2.eight + 1 elseif s.chest then e2.chest = e2.chest + 1 end
          end
        end
      end
      ck(e2.feat > 0 and e2.eight > 0 and e2.chest > 0, string.format("grey Epics are featured, Eights or the chest: %d / %d / %d", e2.feat, e2.eight, e2.chest))
      ck(T:FaireResultName({ k = "seen", r = 4, seen = true, chest = true }) == "Darkmoon Prize Chest", "a grey chest has its name")
      T.PlayFaireReveal = play

      -- the grey cards land quietly: no burst, even for a grey Legendary
      local fr
      local yours = { r = 1, k = "coins", n = 5, t = time(), src = "reading" }
      local s1 = { r = 5, k = "seen", seen = true, prize = banner.legendary.id }
      local s2 = { r = 4, k = "seen", seen = true, card = F.CARDS_BY_RARITY[4][1].id }
      fr = T:PlayFaireReveal({ yours, s1, s2 }, "reading")
      local emits = 0
      local emit = fr.burst.Emit
      fr.burst.Emit = function(...) emits = emits + 1; return emit(...) end
      fr:Pick(1)
      for _ = 1, 600 do if fr.done then break end; fr.scripts.OnUpdate(fr, 0.02) end
      fr.burst.Emit = emit
      ck(fr.done, "the Reading's reveal ends")
      ck(emits == 0, "no burst for the grey cards: " .. emits)
      ck(fr.summary:GetText():find("Sayge also saw", 1, true), "the grey cards are named in the summary")
      fr:Hide(); if fr.scripts.OnHide then fr.scripts.OnHide(fr) end
    ''')

    # ---------------------------------------------------------------- a Gilded deck and the Carnival set
    run(lua, r'''
      T.db.faire = nil
      local f = T:FaireState()
      f.tickets = 1e6
      db.titles = {}
      local d = F.DECK_BY_KEY.warlords
      for _, c in ipairs(d.cards) do f.album[c.id] = 2 end
      local miss = d.cards[1]
      f.album[miss.id] = 1
      local title = F.GILDED_PREFIX .. d.title
      local fr, hit, spoiled = nil, nil, false
      for i = 1, 3000 do
        local c0 = #_chat
        local out = T:FaireDraw(1)
        fr = T.FaireRevealFrame
        for k = c0 + 1, #_chat do if tostring(_chat[k]):find(title, 1, true) then spoiled = true end end
        if out[1].title then hit = out[1]; break end
        fr:SkipToEnd()
      end
      ck(hit and hit.halo and hit.title == title and db.titles[title], "a draw finished the Gilded deck")
      ck(not spoiled, "the chat doesn't name the Gilded title before the card turns over")
      ck(fr and not fr.done and not fr.mile.shown, "nothing shown before the flip")
      local c1 = #_chat
      for _ = 1, 2000 do if fr.done then break end; if fr.hs.ph == "wait" then fr:Click() end; fr.scripts.OnUpdate(fr, 0.02) end
      ck(fr.done and fr.mile.shown and tostring(fr.mile:GetText()):find(title, 1, true), "the reveal names it when the card lands: " .. tostring(fr.mile:GetText()))
      ck(tostring(fr.mile:GetText()):find("Tarot Halo of Warlords", 1, true), "and the Tarot Halo")
      local said = false
      for k = c1 + 1, #_chat do if tostring(_chat[k]):find(title, 1, true) then said = true end end
      ck(said, "the chat summary names it after the reveal")
      ck(not tostring(fr.mile:GetText()):find("!", 1, true), "plain words")
      fr:Hide(); if fr.scripts.OnHide then fr.scripts.OnHide(fr) end

      -- skipped past: the words still come at the end
      for _, c in ipairs(F.DECK_BY_KEY.beasts.cards) do f.album[c.id] = 2 end
      f.album[F.DECK_BY_KEY.beasts.cards[1].id] = 1
      f.gilded.beasts = nil
      local t2 = F.GILDED_PREFIX .. F.DECK_BY_KEY.beasts.title
      db.titles[t2] = nil
      local got
      for i = 1, 400 do
        local out = T:FaireDraw(20)
        fr = T.FaireRevealFrame
        for _, x in ipairs(out) do if x.title == t2 then got = true end end
        if got then break end
        fr:SkipToEnd()
      end
      ck(got, "a 20-card deal finished the Beasts deck")
      fr:SkipToEnd()
      ck(fr.mile.shown and tostring(fr.mile:GetText()):find(t2, 1, true), "skipped: the words come at the end")
      ck(tostring(fr.summary:GetText()):find(t2, 1, true), "the deal's summary names it: " .. tostring(fr.summary:GetText()))
      fr:Hide(); if fr.scripts.OnHide then fr.scripts.OnHide(fr) end

      -- the Carnival set finished by a buy from Lhara says so once
      f.shift = (f.shift or 0) + 6
      local _, pastEpics = T:FairePastPrizes()
      local epic = pastEpics[1]
      if epic then
        for _, p in ipairs(F.CARNIVAL) do f.prizes[p.id] = 1 end
        f.prizes[epic.id] = nil
        db.titles[F.CARNIVAL_TITLE] = nil
        f.tokens = 1e6
        local c2 = #_chat
        ck(T:FaireBuy("prize", epic.id), "bought the last Carnival piece")
        local n = 0
        for k = c2 + 1, #_chat do if tostring(_chat[k]):find("Darkmoon Carnival set is complete", 1, true) then n = n + 1 end end
        ck(n == 1 and db.titles[F.CARNIVAL_TITLE], "the Carnival set's title is named once: " .. n)
      else
        ck(false, "a past Carnival Epic to buy")
      end
      ck(T:FaireMilestoneText({ k = "seen", title = "x" }) == nil, "a grey card finishes nothing")
    ''')

    # ---------------------------------------------------------------- the coffer asks first
    run(lua, r'''
      T:ToggleWindow()
      local win = T.window
      win:SelectTab(7)
      win:RefreshQuests()
      local open
      for _, fr in ipairs(_frames) do if fr.GetText and fr:GetText() == "Open" and fr.scripts and fr.scripts.OnClick then open = fr end end
      ck(open, "the coffer's Open button")
      local asked
      StaticPopupDialogs = {}
      StaticPopup_Show = function(name, text) asked = { name = name, text = text }; return asked end
      local f = T:FaireState()
      f.coffer = { t = time() - 3600 }
      local c0 = db.coins
      if open then open.scripts.OnClick(open) end
      ck(asked and f.coffer and db.coins == c0, "an Unripe coffer asks first")
      local tx = asked and asked.text or ""
      ck(tx:find("Unripe", 1, true) and tx:find("75 TapCoins", 1, true) and tx:find("Golden", 1, true) and tx:find("7h 00m", 1, true), "it says what waiting pays: " .. tx)
      ck(not tx:find("!", 1, true), "plain words")
      if asked then StaticPopupDialogs[asked.name].OnAccept(asked, asked.data) end
      ck(not f.coffer and db.coins == c0 + 75, "Yes opens it")
      asked = nil
      f.coffer = { t = time() - 5 * 3600 }
      if open then open.scripts.OnClick(open) end
      ck(asked and asked.text:find("Ripe", 1, true) and asked.text:find("3h 00m", 1, true), "a Ripe coffer asks too: " .. tostring(asked and asked.text))
      asked = nil
      f.coffer = { t = time() - 9 * 3600 }
      c0 = db.coins
      if open then open.scripts.OnClick(open) end
      ck(not asked and not f.coffer and db.coins == c0 + 100, "a Golden coffer opens at once")
      StaticPopupDialogs, StaticPopup_Show = nil, nil
    ''')

    # ---------------------------------------------------------------- small and big deals
    run(lua, r'''
      T.db.faire = nil
      local f = T:FaireState()
      f.tickets = 1e6
      local sizes, scale = {}, nil
      local out = T:FaireDraw(8)
      local fr = T.FaireRevealFrame
      fr.SetSize = function(s, w, h) sizes[#sizes + 1] = { w, h } end
      fr.SetScale = function(s, k) scale = k end
      ck(fr.mode == "spread" and fr.used == 8 and fr.cards[1].style == "mid", "8 cards: the Spread's cards")
      ck(fr.title:GetText() == "Sayge turns your cards" and fr.sub:GetText() == "8 cards dealt", "its title: " .. tostring(fr.title:GetText()))
      -- (1.9.1) the best card (turned over last) large in the middle, the other seven in an arc under it
      local top, bottom = 0, 0
      for j = 1, 8 do if fr.cards[j].slotY > 0 then top = top + 1 else bottom = bottom + 1 end end
      ck(top == 1 and bottom == 7 and fr.cards[8].slotS > fr.cards[1].slotS, "the best card large, the rest in an arc: " .. top .. " " .. bottom)
      local lastX = -1e9
      for j = 1, 7 do ck(fr.cards[j].slotX > lastX, "the arc runs left to right"); lastX = fr.cards[j].slotX end
      ck(math.abs(fr.cards[1].slotY - fr.cards[7].slotY) < 1 and fr.cards[4].slotY > fr.cards[1].slotY, "the arc rises in the middle")
      for _ = 1, 3000 do if fr.done then break end; fr.scripts.OnUpdate(fr, 0.02) end
      ck(fr.done and fr.summary:GetText():find("8 cards:", 1, true), "it plays out: " .. tostring(fr.summary:GetText()))
      for j = 1, 8 do ck(fr.cards[j].faceUp, "card " .. j .. " face up") end
      fr:SkipToEnd()
      -- a 30-card deal: three rows of tiles in a panel sized to them (16 cards and up)
      local realH = UIParent.GetHeight
      UIParent.GetHeight = function() return 768 end
      T:FaireDraw(30)
      ck(fr.mode == "grid" and fr.used == 30, "30 cards: the grid")
      local h30 = sizes[#sizes][2]
      ck(h30 < 500 and scale == 1, "a short grid panel: " .. h30)
      fr:SkipToEnd()
      local newTile, newStrip = false, true
      for i = 1, fr.used do
        local c = fr.cards[i]
        if c.item.tag == "new" then newTile = true; if not c.ribbon.shown then newStrip = false end end
        if c.item.tag == "spare" and c.ribbon.shown then newStrip = false end
      end
      ck(not newTile or newStrip, "a new tile shows its green strip, a Spare none")
      T:FaireDraw(100)
      local h100 = sizes[#sizes][2]
      ck(h100 > h30 and h100 + 2 * 10 + 16 <= 768 and scale == 1, "100 cards: a taller panel that fits a 768 screen: " .. h100)
      fr:SkipToEnd()
      -- a high UI scale: the panel scales down to fit
      UIParent.GetHeight = function() return 668 / 1.15 end
      T:FaireDraw(100)
      ck(scale and scale < 1 and (h100 + 20) * scale <= 668 / 1.15, "a short screen scales the panel: " .. tostring(scale))
      fr:SkipToEnd()
      UIParent.GetHeight = realH
      fr:Hide(); if fr.scripts.OnHide then fr.scripts.OnHide(fr) end
    ''')

    assert not fails, "faire fair play:\n  " + "\n  ".join(fails[:40])
    print("faire fair play section (server days for the Reading, Jar, bottles and weekly Deck Box; honest grey cards that land quietly;"
          " Gilded and Carnival named when the card lands; the coffer asks first; small deals in an arc, grids sized to fit): all checks passed")
