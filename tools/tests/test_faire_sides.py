# 1.9.1: the Quests tab's two sides (UI_Faire.lua, UI_FaireBounties.lua, UI.lua). A two-way switch at the top
# of the Quests tab, on both sides: "Quests" (with how many are ready) and "Darkmoon Faire" (with your tickets).
# The Faire side sits under the switch. Checked here:
# - the switch: built on the page itself (not on either side), always shown, the side you are on lit, its labels
#   (1.9.1: a toggle pill at the top left; the Quests half has a badge for quests ready to hand in)
# - the way there and back: the switch's halves, the Quests tab (text tab, compact round button, compact menu),
#   the header ticket (a second click goes back), closing the window, leaving the tab, the weekly picker closing
#   when you switch sides, the compact menu's label, the Compendium's and Silas's ways into the Faire, and a
#   takeover (the Fargodeep Claim) closing when its own tab is clicked again
# - the glow: the Faire half glows for a Deck Box, a Ripe or Golden coffer, Sayge's free Reading, 50 tickets or
#   a new banner, and for nothing else (an Unripe coffer, 49 tickets)
# - the Purse line under the daily quests: its words from FaireData's numbers, the coffer taking its place
#   when ready, its button to the Ticket Booth
# - the Ticket Booth: the Purse, the coffer and its Open button, the punch card and its Deck Box button, the
#   Ticket Jar (moved off Sayge's Table) and Silas's old pouches
# - every Faire page and the Quests side fit the page (nothing past its bottom or sides, no panels on top of
#   each other) in the full, narrow and compact layouts, with the frames' points and sizes recorded
# - player text: "Daily Quests", no "Faire Bounties", no exclamation marks or em dashes
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

# frames and their textures and font strings remember their parent, points and size (the mock forgets them)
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
    f.SetScale = function(s, v) s._scale = v end
    f.GetScale = function(s) return s._scale or 1 end
    f.SetBlendMode = function(s, m) s._blend = m end
    f.SetColorTexture = function(s, r, g, b, a) s._color = { r, g, b, a } end
    f.SetFontObject = function(s, fo) s._font = fo end
    f.SetWordWrap = function(s, v) s._wrap = v end
    f.SetBackdrop = function(s, b) s._backdrop = b end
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

PRELUDE = r'''
  local T = TapCatForever
  local F = T.FAIRE
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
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
  local win = T.window
  local qt
  for i, n in ipairs(win.tabNames) do if n == "Quests" then qt = i end end
  local sw, v = win.faireSwitch, win.faireView
  -- the side the player sees
  local function side()
    if v:IsShown() and win.faireOn and not win.questSide:IsShown() then return "faire" end
    if not v:IsShown() and not win.faireOn and win.questSide:IsShown() then return "quests" end
    return "mixed"
  end
  local function nothingWaits()
    local f = T:FaireState()
    f.tickets, f.deckBoxes, f.coffer = 0, 0, nil
    f.readingDay = T.FaireServerDay()
    f.bannerSeen = T:FaireFortnight()
  end
'''


def check(seed, load_addon):
    fails = []
    lua = load_addon(login=False)
    lua.execute("math.randomseed(%d)" % seed)
    lua.execute(RECORDER)
    lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    lua.execute("TapCatForever:SetClass('WARRIOR'); TapCatForever:SetClass('MAGE'); TapCatForever:ToggleWindow(); TapCatForever.window:SelectTab(TapCatForever.window.TAB_QUESTS)")

    def run(code, label):
        r = lua.execute(PRELUDE + code + "\n return table.concat(fails, '\\n')")
        if r:
            fails.extend(label + ": " + x for x in r.split("\n"))

    # ---------------------------------------------------------------- the switch
    run(r'''
      ck(sw and sw.quests and sw.faire and v, "the switch and the Faire side are built")
      ck(sw._parent == win.parts.pages[qt] and v._parent == win.parts.pages[qt], "both on the Quests page itself")
      ck(sw._parent ~= win.questSide and sw._parent ~= v, "the switch is on neither side, so both show it")
      ck(win.faireQuestBtn == nil and win.bountyStrip == nil, "the old Darkmoon Faire button and the purple strip are gone")
      ck(side() == "quests" and sw:IsShown(), "the Quests tab opens on the Quests side")
      sw:Update()
      ck(sw.quests.lit and not sw.faire.lit, "the Quests half is lit on the Quests side")
      local f = T:FaireState()
      f.tickets = 137
      sw:Update()
      ck(sw.faire.label.text == "Darkmoon Faire" and sw.quests.label.text == "Quests", "the halves' names: " .. tostring(sw.faire.label.text))
      ck(not sw.quests.badge:IsShown(), "no ready quests, no badge")
      local q = T.db.quests.daily[1]
      q.base = T.QUEST_COUNTERS[q.counter](T.db) - q.goal; q.char, q.others = nil, nil
      sw:Update()
      ck(sw.quests.badge:IsShown() and sw.quests.badge.text.text == "1", "a quest ready to hand in: a badge")
      f.tickets = 0
      click(sw.faire)
      ck(side() == "faire" and sw:IsShown() and sw.faire.lit and not sw.quests.lit, "the Faire half opens the Faire side, and the switch stays")
      ck(v.view == "table" and v.pages.table:IsShown(), "on Sayge's Table first")
      -- (1.9.1) the night fills the page and the switch sits over its top left, beside the two counters
      local pt = v._pts[1]
      ck(pt and pt[1] == "TOPLEFT" and pt[2] == 0 and pt[3] == 0, "the Faire side fills the page")
      local sp = sw._pts[1]
      ck(sp and sp[1] == "TOPLEFT" and (sw._w or 0) <= 250 and v.ticketPill._pts[1][2] >= sp[2] + sw._w, "the switch is a pill at the top left, the counters beside it")
      click(sw.faire)
      ck(side() == "faire", "the lit half again does nothing")
      click(sw.quests)
      ck(side() == "quests" and sw.quests.lit, "the Quests half goes back")
      local qtip, ftip = tipOf(sw.quests), tipOf(sw.faire)
      ck(qtip:find("daily quests", 1, true) and ftip:find("Darkmoon Faire", 1, true), "the halves' tooltips")
      -- (1.9.1) the bottom bar: three pages, Sayge's Table first
      local keys = {}
      for _, b in ipairs(v.tabs) do keys[#keys + 1] = b.key end
      ck(table.concat(keys, ",") == "table,booth,album", "the bottom bar: " .. table.concat(keys, ","))
      ck(v.tabs[1].label.text == "Sayge's Table" and v.backBtn == nil, "Sayge's Table first")
    ''', "switch")

    # ---------------------------------------------------------------- the way there and back
    run(r'''
      local tabBtn = win.tabButtons[qt]
      T:ShowFaire("odds")
      click(tabBtn)
      ck(side() == "quests" and win.tab == qt, "the Quests tab, clicked on the Faire side, shows the Quests side")
      click(tabBtn)
      ck(side() == "quests", "and again stays there")
      -- the header ticket: the Faire side, then back
      local hb = win.faireButton
      click(hb)
      ck(side() == "faire" and v.view == "odds", "the header ticket shows the Faire side, on the last page")
      ck(tipOf(hb):find("go back to your quests", 1, true), "its tooltip says a click goes back")
      click(hb)
      ck(side() == "quests", "a second click goes back to the Quests side")
      ck(tipOf(hb):find("Click to open the Faire", 1, true), "and its tooltip says it opens the Faire")
      win:SelectTab(1)
      click(hb)
      ck(win.tab == qt and side() == "faire", "the header ticket from another tab")
      -- leaving the tab and coming back
      click(win.tabButtons[1])
      ck(not win.faireOn and not v:IsShown(), "leaving the tab leaves the Faire")
      click(tabBtn)
      ck(side() == "quests", "the Quests tab comes back on the Quests side")
      -- closing the window
      T:ShowFaire("album")
      ck(win.faireWatch and win.faireWatch._parent == win, "a watch on the window")
      win:Hide(); win.faireWatch.scripts.OnHide(win.faireWatch)
      win:Show()
      ck(side() == "quests" and win.tab == qt, "closing the window: the Quests side next time")
      ck(T.db.ui.faireView == "album", "the Faire page is still remembered")
      T:ShowFaire()
      ck(v.view == "album", "and opens next time")
      T:HideFaire()
      -- the weekly picker closes when the side changes
      local pk = win.weeklyPicker
      ck(pk and pk.panel, "the weekly picker")
      pk:Open()
      ck(pk.panel:IsShown(), "the picker opens")
      click(sw.faire)
      ck(not pk.panel:IsShown() and side() == "faire", "switching to the Faire closes the picker")
      click(sw.quests)
      ck(not pk.panel:IsShown(), "and it stays closed on the way back")
      pk:Open()
      T:ShowFaire()
      win:SelectTab(1); win:Refresh()
      ck(not pk.panel:IsShown(), "closed when the tab is left from the Faire side")
      win:SelectTab(qt)
      pk:Open(); click(win.faireButton)
      ck(not pk.panel:IsShown(), "and by the header ticket")
      T:HideFaire()
      -- the compact layout: round buttons, then the menu
      win:SetCompact(true)
      win:SelectTab(qt)
      T:ShowFaire("table")
      click(win.roundTabs[qt])
      ck(side() == "quests", "compact: the round Quests button shows the Quests side")
      T.db.ui.compactMenu = true
      win:ApplyLayout()
      T:ShowFaire("table")
      ck(win.compactMenuButton.text.text == "Quests", "the compact menu reads Quests on the Faire side: " .. tostring(win.compactMenuButton.text.text))
      click(win.compactMenuButton)
      ck(win.menuOpen, "the menu opens")
      click(win.roundTabs[qt])
      ck(not win.menuOpen and side() == "quests", "Quests in the menu shows the Quests side")
      ck(win.compactMenuButton.text.text == "Quests", "and the menu still reads Quests")
      -- the character view over the page, then the header ticket
      win:ShowCharacterView(true)
      click(win.faireButton)
      ck(not win.compactChar and side() == "faire", "the header ticket over the character view opens the Faire")
      win:ShowCharacterView(true)
      click(win.faireButton)
      ck(not win.compactChar and side() == "faire", "and again: the Faire was hidden, so it shows rather than going back")
      T.db.ui.compactMenu = nil
      win:SetCompact(false)
      T:HideFaire()
      -- the other ways in still work
      T:ToggleCompendium()
      local cf = T.compendium
      cf.cat = "faire"; cf:Refresh()
      click(cf.faireView.open)
      ck(not cf:IsShown() and side() == "faire" and v.view == "album", "the Compendium's Open the Faire")
      T:HideFaire()
      T:ShowPouchTrade()
      click(T.pouchTrade.faireBtn)
      ck(side() == "faire" and v.view == "table", "Silas's old-pouch window opens Sayge's Table")
      T:HideFaire()
      -- a takeover (the Fargodeep Claim's kind of view) closes when its own tab is clicked again
      local MK = T.UI.MK
      local opened, closed = 0, 0
      local tv = MK.Takeover(win, { key = "sidestest", title = "Test", onOpen = function() opened = opened + 1 end, onClose = function() closed = closed + 1 end })
      win:SelectTab(1)
      tv:Open()
      ck(tv.open and win.tab == win.TAB_PROFESSIONS and win:Takeover() == tv, "the takeover opens on its home tab")
      click(win.tabButtons[1])
      ck(tv.open and closed == 0 and win.tab == 1, "another tab leaves it open")
      click(win.tabButtons[win.TAB_PROFESSIONS])
      ck(tv.open and closed == 0 and win:Takeover() == tv, "coming back to its tab shows it again")
      click(win.tabButtons[win.TAB_PROFESSIONS])
      ck(not tv.open and closed == 1 and win.parts.pages[win.TAB_PROFESSIONS]:IsShown(), "its tab clicked again goes back to the Professions page")
      tv:Open()
      win:SetCompact(true)
      win:ShowCharacterView(true)
      click(win.roundTabs[win.TAB_PROFESSIONS])
      ck(tv.open and not win.compactChar, "compact: over the character view the click only brings it back")
      click(win.roundTabs[win.TAB_PROFESSIONS])
      ck(not tv.open, "and a second click closes it")
      win:SetCompact(false)
      win:SelectTab(qt)
    ''', "navigation")

    # ---------------------------------------------------------------- the glow
    run(r'''
      local f = T:FaireState()
      win:SelectTab(qt); T:HideFaire()
      nothingWaits()
      local function glowing() sw:Update(); return sw.faire.glowing and sw.faire.glow:IsShown() and true or false end
      ck(not glowing() and not T:FaireWaiting(), "nothing waits, no glow")
      local cases = {
        { "a Deck Box", function() f.deckBoxes = 1 end },
        { "a Ripe coffer", function() f.coffer = { t = time() - F.COFFER_RIPE - 5 } end },
        { "a Golden coffer", function() f.coffer = { t = time() - F.COFFER_GOLDEN - 5 } end },
        { "the free Reading", function() f.readingDay = "" end },
        { "50 tickets", function() f.tickets = F.SPREAD * F.TICKETS_PER_DRAW end },
        { "a new banner", function() f.bannerSeen = nil end },
      }
      for _, c in ipairs(cases) do
        nothingWaits()
        c[2]()
        local any, list = T:FaireWaiting()
        ck(any and #list == 1 and glowing(), "the Faire half glows for " .. c[1])
        local tip = tipOf(sw.faire)
        ck(tip:find("Waiting for you", 1, true) and tip:find(list[1], 1, true), "its tooltip names " .. c[1])
        T:ShowFaire("odds")
        ck(not glowing(), "no glow while you're on the Faire side: " .. c[1])
        T:HideFaire()
      end
      for _, c in ipairs({ { "an Unripe coffer", function() f.coffer = { t = time() - 60 } end },
                           { "49 tickets", function() f.tickets = F.SPREAD * F.TICKETS_PER_DRAW - 1 end } }) do
        nothingWaits()
        c[2]()
        ck(not glowing(), "no glow for " .. c[1])
      end
      nothingWaits()
      f.deckBoxes, f.tickets = 2, 500
      local _, list = T:FaireWaiting()
      ck(#list == 2 and glowing(), "two things wait")
      -- a glowing Faire half has gold words; a quiet one lavender (the lit pill is the side you are on)
      do
        local fh = sw.faire
        local tc
        local L = fh.label.SetTextColor
        fh.label.SetTextColor = function(_, r, g, b) tc = { r, g, b } end
        sw:Update()
        ck(tc and tc[1] == 1 and tc[2] > 0.8 and tc[3] < 0.6 and not fh.lamp:IsShown(), "a glowing Faire half has gold words")
        nothingWaits(); sw:Update()
        ck(tc and tc[1] < 0.8 and tc[3] > 0.8, "a quiet Faire half on the Quests side is lavender")
        fh.label.SetTextColor = L
        f.deckBoxes, f.tickets = 2, 500
        sw:Update()
      end
      -- the glow moves without making garbage
      local function deep(n) local a, b, c, d, e, g, h, i, j, l, m, o, p, q, r = 1; if n > 0 then return deep(n - 1) + a end return 0 end
      for _ = 1, 30 do sw.faire.scripts.OnUpdate(sw.faire, 0.02) end
      collectgarbage("collect"); collectgarbage("stop"); deep(40)
      local k0 = collectgarbage("count")
      for _ = 1, 200 do sw.faire.scripts.OnUpdate(sw.faire, 0.02); win.purseLine.scripts.OnUpdate(win.purseLine, 0.02) end
      local kb = collectgarbage("count") - k0
      collectgarbage("restart")
      ck(kb < 0.5, string.format("no garbage from the switch's glow and the Purse line: %.2f KB", kb))
      nothingWaits()
    ''', "glow")

    # ---------------------------------------------------------------- the Purse line
    run(r'''
      local f = T:FaireState()
      local db = T.db
      win:SelectTab(qt); T:HideFaire()
      nothingWaits()
      db.quests.day = ""; T:EnsureQuests()
      local pl = win.purseLine
      ck(pl and pl._parent == win.questSide, "the Purse line is on the Quests side")
      win:RefreshQuests()
      local want = string.format("Silas's Purse: 0 of 3. Finish all three for %d more tickets.", F.PURSE_TICKETS)
      ck(pl.text.text == want, "the line: " .. tostring(pl.text.text))
      -- one line of 356 px with no word wrap: every state's words fit in 60 characters (the 0 of 3 line)
      local nStates = 0
      local function fits(what)
        local plain = (pl.text.text or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")
        nStates = nStates + 1
        ck(#plain <= 60, string.format("the Purse line fits on its one line (%s): %d characters: %s", what, #plain, plain))
      end
      fits("fresh")
      local function finish(q) q.base = T.QUEST_COUNTERS[q.counter](db) - q.goal; q.char, q.others = nil, nil end
      local q1 = db.quests.daily[1]
      finish(q1); T:ClaimQuest(q1)
      win:RefreshQuests()
      ck(pl.text.text:find("1 of 3", 1, true), "one claimed: " .. tostring(pl.text.text))
      fits("one claimed")
      for i = 2, 3 do local q = db.quests.daily[i]; finish(q); T:ClaimQuest(q) end
      win:RefreshQuests()
      ck(T:FairePurseGiven() and pl.text.text:find("given today", 1, true), "the Purse given: " .. tostring(pl.text.text))
      fits("given")
      ck(not T.fairePurseFx, "the Purse's swell plays on the line")
      f.coffer = { t = time() - F.COFFER_RIPE - 5 }
      win:RefreshQuests()
      ck(pl.text.text:find("Ripe", 1, true) and pl.text.text:find("Open it at the Ticket Booth", 1, true), "a Ripe coffer takes the line: " .. tostring(pl.text.text))
      fits("Ripe")
      f.coffer = { t = time() - F.COFFER_GOLDEN - 5 }
      win:RefreshQuests()
      ck(pl.text.text:find("Golden", 1, true), "a Golden one too")
      fits("Golden")
      ck(nStates == 5, "five Purse line states measured: " .. nStates)
      f.coffer = { t = time() - 60 }
      win:RefreshQuests()
      ck(pl.text.text:find("given today", 1, true), "an Unripe coffer doesn't")
      local tip = tipOf(pl)
      ck(tip:find("Silas's Purse", 1, true) and tip:find(T.Commas(F.PURSE_COINS), 1, true) and tip:find("daily quests", 1, true), "the line's tooltip")
      click(pl.go)
      ck(side() == "faire" and v.view == "booth", "Ticket Booth > opens the Ticket Booth")
      ck(pl.go.text == "Ticket Booth >", "the button's name")
      T:HideFaire()
      nothingWaits()
    ''', "purse line")

    # ---------------------------------------------------------------- the Ticket Booth
    run(r'''
      local f = T:FaireState()
      local db = T.db
      nothingWaits()
      local bp = v.pages.booth
      T:ShowFaire("booth")
      ck(bp:IsShown() and bp.purseCard and bp.cofferCard and bp.punchCard and bp.jarCard and bp.oldCard and bp.curiosCard, "the Booth's stalls")
      ck(v.pages.table.foot == nil and v.pages.table.old == nil, "the Ticket Jar line and the old pouches left Sayge's Table")
      -- the coffer and its Open button
      f.coffer = nil; v:Update()
      ck(not bp.openCoffer.on, "no coffer, no Open")
      f.coffer = { t = time() - F.COFFER_GOLDEN - 5 }; v:Update()
      ck(bp.openCoffer.on, "a coffer can be opened")
      local c0 = db.coinsEarned or 0
      click(bp.openCoffer)
      ck(f.coffer == nil and (db.coinsEarned or 0) == c0 + F.COFFER_GRADES[3].coins, "Open: a Golden coffer pays at once")
      -- the punch card and the Deck Box
      f.deckBoxes = 0; v:Update()
      ck(not bp.deckBox:IsShown(), "no Deck Box, no button")
      f.deckBoxes = 2; v:Update()
      ck(bp.deckBox:IsShown(), "a Deck Box waits")
      local h0 = #f.history
      click(bp.deckBox)
      ck(f.deckBoxes == 1 and #f.history == h0 + 1 and f.history[#f.history].r >= 4, "the Booth's Deck Box opens one, Epic or better")
      -- the Ticket Jar
      T:TestBoost("fairejar27"); v:Update()
      local jn, cap = T:FaireJar()
      ck(bp.jarText.text == string.format("%d of %d today", jn, cap) and bp.jarBar.value == jn and bp.jarBar.max == cap, "the Ticket Jar: " .. tostring(bp.jarText.text))
      ck(tipOf(bp.jarCard):find("Ticket Jar", 1, true), "its tooltip")
      -- Silas's old pouches
      v:Update()
      local hadOld = T:FaireOldPouches() > 0
      ck(bp.oldCard:IsShown() == hadOld, "the old pouches card shows only with old pouches")
      T:TestBoost("fairepouches"); v:Update()
      ck(bp.oldCard:IsShown() and bp.old.text:find(T.Commas(T:FaireOldPouches()), 1, true), "old pouches: " .. tostring(bp.old.text))
      click(bp.old)
      ck(T.pouchTrade and T.pouchTrade:IsShown(), "the button opens Silas's offer")
      T.pouchTrade:Hide()
      -- every tooltip reads plainly, and the words are the quests' again
      local all = {}
      local function under(o)
        local x = o
        while x do
          if x == v or x == sw or x == win.questSide or x == win.faireButton then return true end
          x = x._parent
        end
      end
      local function read()
        for _, o in ipairs(_frames) do
          if under(o) then
            if o.scripts and o.scripts.OnEnter and o.shown then all[#all + 1] = tipOf(o) end
            if type(o.text) == "string" then all[#all + 1] = o.text end
          end
        end
      end
      for _, k in ipairs(T.FAIRE_VIEWS) do T:ShowFaire(k); read() end
      db.quests.day = ""; T:EnsureQuests()
      T:HideFaire(); win:RefreshQuests(); read()
      local s = table.concat(all, "\n")
      -- ("Boss Bounty" is a daily quest's own name)
      ck(not s:find("Faire Bount", 1, true) and not s:find("bounties", 1, true) and not s:find("bounty", 1, true), "no bounties in what players see")
      ck(not s:find("!", 1, true) and not s:find("\226\128\148", 1, true), "no exclamation marks or em dashes")
      ck(s:find("Daily Quests", 1, true) and s:find("Reroll this quest", 1, true), "Daily Quests again")
      nothingWaits()
    ''', "booth")

    # ---------------------------------------------------------------- fitting the page
    # Every shown thing on the Faire side's pages and on the Quests side, placed from the recorded points and
    # sizes (font strings by their text: about 5.5 px a letter at 10 pt, wrapped at their width), must sit
    # inside the 560 x 494 page (2 px in for its border), and no two panels of one page may overlap.
    fit = lua.execute(PRELUDE + r'''
      local PW, PH, EDGE = 560, 494, 2
      local page = win.parts.pages[qt]
      local SIZE = { GameFontNormal = 12, GameFontNormalLarge = 16, GameFontHighlight = 12, GameFontHighlightSmall = 10,
        GameFontNormalSmall = 10, GameFontDisableSmall = 10, GameFontDisable = 12, GameFontDisableLarge = 16,
        NumberFontNormal = 12, NumberFontNormalSmall = 10, GameFontHighlightLarge = 16, GameFontNormalHuge = 20 }
      local function plain(t) return (tostring(t):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):gsub("|T[^|]*|t", "WW")) end
      local function textH(o, w)
        local px = SIZE[o._font] or 12
        local lines = 0
        for line in (plain(o.text) .. "\n"):gmatch("([^\n]*)\n") do
          local chars = #line
          if w and w > 0 and o._wrap ~= false then lines = lines + math.max(1, math.ceil(chars * px * 0.55 / w)) else lines = lines + 1 end
        end
        return lines * px * 1.2, (w and w > 0) and w or #plain(o.text) * px * 0.55
      end
      local function frac(p)
        p = p:upper()
        local h = p:find("LEFT") and 0 or p:find("RIGHT") and 1 or 0.5
        local vv = p:find("TOP") and 1 or p:find("BOTTOM") and 0 or 0.5
        return h, vv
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
        if o._region == "FontString" and o.text and o.text ~= "" then
          local th, tw = textH(o, (xs[0] and xs[1]) and (xs[1] - xs[0]) or o._w)
          if h < 1 then h = th end
          if w < 1 then w = tw end
        end
        local l, r, b, t
        if xs[0] and xs[1] then l, r = xs[0], xs[1] elseif xs[0] then l, r = xs[0], xs[0] + w
        elseif xs[1] then l, r = xs[1] - w, xs[1] elseif xs[0.5] then l, r = xs[0.5] - w / 2, xs[0.5] + w / 2 else l, r = 0, w end
        if ys[0] and ys[1] then b, t = ys[0], ys[1] elseif ys[1] then b, t = ys[1] - h, ys[1]
        elseif ys[0] then b, t = ys[0], ys[0] + h elseif ys[0.5] then b, t = ys[0.5] - h / 2, ys[0.5] + h / 2 else b, t = -h, 0 end
        rects[o] = { l, b, r, t }
        return l, b, r, t
      end
      -- shown, and every parent up to the root shown
      local function visible(o, root)
        local x = o
        while x and x ~= root do
          if not x.shown then return false end
          x = x._parent
        end
        return x == root and root.shown
      end
      local out = {}
      local function sweep(root, label)
        rects = {}
        local panels, n = {}, 0
        for _, o in ipairs(_frames) do
          local up = o._parent
          local inside = false
          while up do if up == root then inside = true; break end; up = up._parent end
          if inside and visible(o, root) and not o._blend and not (o._layer == "HIGHLIGHT") then
            -- what can be seen: text, a texture with a picture or a colour, a button, a bar, a panel
            -- (plain frames that only hold others or catch the mouse are left out)
            local hasText = o._region == "FontString" and o.text and o.text ~= ""
            local seen = hasText or (o._region == "Texture" and (o.tex or o._color)) or o._backdrop or o.night
              or o._kind == "Button" or o._kind == "StatusBar" or o._kind == "CheckButton"
            if seen then
              n = n + 1
              local l, b, r, t = rect(o)
              if b < -PH + EDGE - 0.5 then out[#out + 1] = string.format("%s: something ends %.0f px below the page (%s %s)", label, -PH + EDGE - b, tostring(o._region or o._kind), plain(o.text or ""):sub(1, 40)) end
              if o._region ~= "FontString" and (l < EDGE - 0.5 or r > PW - EDGE + 0.5) then out[#out + 1] = string.format("%s: something reaches past the page's side (%.0f to %.0f)", label, l, r) end
              if o._region == "FontString" and o._w and (l < EDGE - 0.5 or l + o._w > PW - EDGE + 0.5) then out[#out + 1] = string.format("%s: a text runs past the page's side: %s", label, plain(o.text):sub(1, 40)) end
              if (o._backdrop or o.night) and o._parent == root then panels[#panels + 1] = { o, l, b, r, t } end
            end
          end
        end
        for i = 1, #panels do
          for j = i + 1, #panels do
            local a, c = panels[i], panels[j]
            -- (left, bottom, right, top): they overlap when each starts before the other ends, both ways
            if a[2] < c[4] - 0.5 and c[2] < a[4] - 0.5 and a[3] < c[5] - 0.5 and c[3] < a[5] - 0.5 then
              out[#out + 1] = string.format("%s: two panels overlap (%.0f,%.0f) and (%.0f,%.0f)", label, a[2], a[5], c[2], c[5])
            end
          end
        end
        return n
      end
      local counts = {}
      local modes = { { "full", function() win:SetCompact(false); win:SetPaneShown(true) end },
                      { "narrow", function() win:SetCompact(false); win:SetPaneShown(false) end },
                      { "compact", function() T.db.ui.compactMenu = nil; win:SetCompact(true) end },
                      { "compact menu", function() T.db.ui.compactMenu = true; win:SetCompact(true) end } }
      -- a full save, so every card, list and button has something in it
      for _, k in ipairs({ "faire1000", "fairetokens", "fairebox", "fairespares", "fairefortunes", "fairelegpity", "fairepouches", "fairejar27" }) do T:TestBoost(k) end
      -- (1.9.1) deck levels: every deck turned in and raised, some Spares missing, so the Album rows show their
      -- badges, ready dots, Wild Card costs and glow, and Lhara lists Wild Cards (test_faire_levels.py)
      T:TestBoost("fairelevel10")
      T:FaireState().spares.beasts_a, T:FaireState().spares.portals_8 = nil, nil
      T:FaireState().tokens = 23480
      T:FaireDraw(30)
      T:FaireState().coffer = { t = time() - 3600 }
      for _, m in ipairs(modes) do
        m[2]()
        win:SelectTab(qt)
        -- the page is 560 x 494 in every layout: the window shows it whole (compact: scaled, above the bottom line)
        local mode = win.layoutMode
        if mode == "compact" then
          local C = T.WIN_COMPACT
          ck(math.abs((C.PAGE_Y - C.PAGE_BOTTOM) - PH * C.S) < 1e-6 and -C.PAGE_BOTTOM + 8 <= C.H, m[1] .. ": the page fits the compact window")
          ck(math.abs((win.parts.right._scale or 1) - C.S) < 1e-6, m[1] .. ": the pages are scaled as one")
        else
          local rp = win.parts.right._pts[1]
          ck(rp and -rp[5] + PH <= (win._h or 620) - 8, m[1] .. ": the page fits the window: " .. tostring(rp and rp[5]))
        end
        T:HideFaire()
        counts[#counts + 1] = sweep(win.questSide, m[1] .. " Quests side")
        sweep(sw, m[1] .. " switch")
        for _, k in ipairs(T.FAIRE_VIEWS) do
          T:ShowFaire(k)
          counts[#counts + 1] = sweep(v.pages[k], m[1] .. " " .. k)
          sweep(v, m[1] .. " " .. k .. " (with its top row)")
        end
        -- (1.9.1) Professor Paleo's raise dialog over the Album, with a Wild Card in it
        T:FaireOpenRaise("beasts")
        counts[#counts + 1] = sweep(v.pages.album.dialog, m[1] .. " raise dialog")
        v.pages.album.dialog:Hide()
        T:HideFaire()
        -- the weekly picker over the Quests side
        win.weeklyPicker:Open()
        sweep(win.weeklyPicker.panel, m[1] .. " weekly picker")
        win.weeklyPicker.panel:Hide()
      end
      T.db.ui.compactMenu = nil; win:SetCompact(false); win:SetPaneShown(true)
      -- the Quests side's own order: the switch, the header, the dailies, the Purse line, the weekly, the commissions, the help
      rects = {}
      local _, swB = rect(sw)
      local _, _, _, headT = rect(win.questRows[1])
      local plB, _, _, plT = select(2, rect(win.purseLine)), nil, nil, select(4, rect(win.purseLine))
      local _, r3B = rect(win.questRows[3])
      local _, _, _, wT = rect(win.questRows[4])
      ck(headT < swB and plT < r3B and wT < plB, "the Quests side runs top to bottom without overlaps")
      -- (1.9.1 merge) in each quest row the description has room: it ends above the bar, and above the weekly's tier
      -- notches over the bar (with a picked weekly in tiers)
      if not T.db.quests.weekly[1] then T:PickWeekly("Tireless Tapper") end
      win:RefreshQuests()
      for _, m2 in ipairs(modes) do
        m2[2](); win:SelectTab(qt); T:HideFaire(); win:RefreshQuests()
        rects = {}
        for i, row in ipairs(win.questRows) do
          if row.shown and row.desc.text and row.desc.text ~= "" then
            local _, dB = rect(row.desc)
            local _, _, _, barT = rect(row.bar)
            local _, nB, _, nT = rect(row.name)
            local markT = barT
            for _, mk in ipairs(row.tierMarks or {}) do
              if mk.shown then local _, _, _, t = rect(mk); markT = math.max(markT, t) end
            end
            ck(dB > markT + 0.5, string.format("%s: quest row %d's description (to %.1f) clears the bar and its notches (from %.1f)", m2[1], i, dB, markT))
            ck(i ~= 4 or (row.tierMarks and row.tierMarks[1].shown), m2[1] .. ": the weekly row shows its tier notches here")
          end
        end
      end
      win:SetCompact(false); win:SetPaneShown(true); win:SelectTab(qt); T:HideFaire()
      -- (1.9.1) the weekly picker opens under the switch, never over it
      win.weeklyPicker:Open()
      local _, pkB, _, pkT = rect(win.weeklyPicker.panel)
      local nChoices = #T:WeeklyChoices()
      win.weeklyPicker.panel:Hide()
      ck(pkT < swB, "the weekly picker starts under the switch: " .. tostring(pkT) .. " " .. tostring(swB))
      -- (1.9.1 merge) with four choices it ends over the Weekly Commissions heading, never through it
      if win.commPanel and nChoices <= 4 then
        local _, _, _, cnT = rect(win.commPanel.name)
        ck(pkB >= cnT, "the weekly picker ends over the Weekly Commissions heading: " .. tostring(pkB) .. " " .. tostring(cnT))
      end
      -- (1.9.1) the Faire side's pages start under the switch (the view itself fills the page, under it)
      local _, _, _, tt = rect(v.pages.table)
      ck(tt <= swB, "the Faire side's pages start under the switch")
      for _, c in ipairs(counts) do if c < 5 then out[#out + 1] = "a sweep found too little to check: " .. c end end
      for _, m in ipairs(out) do fails[#fails + 1] = m end
      _fitCount = #counts
      return table.concat(fails, "\n")
    ''')
    if fit:
        fails.extend("fit: " + x for x in fit.split("\n"))

    # the source: plain text, and the notes for the developer
    for name in ("UI_Faire.lua", "UI_FaireBounties.lua", "FaireBounties.lua"):
        src = open(os.path.join(ROOT, name), encoding="utf-8").read()
        if "!" in src.replace("~=", "") or "—" in src:
            fails.append(name + ": no exclamation marks or em dashes")
    ui = open(os.path.join(ROOT, "UI.lua"), encoding="utf-8").read()
    if '"Faire Bounties"' in ui or "new bounties in" in ui:
        fails.append("UI.lua: the Quests side says Daily Quests")
    notes = os.path.join(ROOT, "notes", "1.9.1", "faire_sides.md")
    if os.path.exists(notes):
        txt = open(notes, encoding="utf-8").read()
        if "!" in txt or "—" in txt:
            fails.append("the notes: no exclamation marks or em dashes")
        if "For players" not in txt:
            fails.append("the notes have a For players paragraph")
    else:
        fails.append("notes/1.9.1/faire_sides.md")

    assert not fails, "faire sides:\n  " + "\n  ".join(fails[:60])
    print("faire sides section (the switch on both sides, the way there and back in every layout, the takeover's tab, the glow rule,"
          " the Purse line, the Ticket Booth, %d pages fit in four layouts, plain text): all checks passed" % lua.eval("_fitCount"))
