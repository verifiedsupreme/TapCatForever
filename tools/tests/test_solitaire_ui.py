# Solitaire's table (1.9.2, UI_Solitaire.lua, UI_Casino.lua, UI_Window.lua, Compendium.lua): the Casino's fourth
# game in the full and the compact window. Every column fits its table (the longest a game can make, squeezed),
# the compact Casino fits its page; click to pick up and click to place (gold and green rings), the stock, a
# double click and a right click send a card home, drag and drop, a drop on the felt slides back; the clock
# starts after the deal, runs only while the table shows, stops behind the pause cover after 90 seconds without
# a click and while the Collection is open; the compact chooser; a frame of the clock makes no garbage; a win
# shows the banner and the bounce, and a click ends it; blackjack's cards wear the chosen back; the Compendium's
# card backs honour All, Owned and Missing; the Casino's other games still have their two lines. (1.9.2 merge
# review) The window's cards (Welcome back, What's new, the title picker) and the compact menu sit over every layer
# of the table (its hit frame took their clicks, its pause cover and Collection drew over them), and the clock waits
# while one of those cards covers the table.
# Run on its own:  python3 tools/tests/test_solitaire_ui.py [seed]
import os, sys

PRE = r'''
local T = TapCatForever
local S = T.Sol
local fails = {}
local function ck(c, m) if not c then fails[#fails + 1] = tostring(m) end end
GetServerTime = function() return 20813 * 86400 + 3600 end
local function open(compact)
  if compact then T.db.ui.winCompact = true; T.db.ui.compactMenu = true end
  T:ToggleWindow(); local win = T.window
  win:SelectTab(win.TAB_CASINO)
  if win.ApplyLayout then win:ApplyLayout() end
  T.casinoView:SetView("solitaire")
  return win, T.casinoView, T.solView
end
-- the rectangle of pile p's card n from the top (n = 0: the pile itself)
local function rect(V, p, n)
  for i = #V.rects, 1, -1 do local r = V.rects[i]; if r.p == p and (r.n or 0) == n then return r end end
end
local function clickAt(V, x, y, button) V:Press(x, y, button or "LeftButton"); if button ~= "RightButton" then V:Release(x, y) end end
local function clickCard(V, p, n, button) local r = rect(V, p, n); if not r then return false end; clickAt(V, r.x + 8, r.y + 4, button); return true end
local function clickPile(V, p) local x, y, w, h = V:PileBox(p); clickAt(V, x + w / 2, y + h / 2) end
-- a move the player can make by hand from the board (tableau or waste to a column or home): from, n, to
local function findMove(V)
  for _, p in ipairs({ S.WASTE, 1, 2, 3, 4, 5, 6, 7 }) do
    local cards = V:PileCards(p)
    for n = #cards, 1, -1 do
      local t = V:Targets(p, n)
      if #t > 0 then return p, n, t[1] end
    end
  end
end
local function frames(n, dt) for _ = 1, n do _update(dt or 0.05) end end
'''


def run(lua, body):
    r = lua.execute(PRE + body + "\nreturn table.concat(fails, '\\n')")
    if r:
        raise AssertionError("solitaire table:\n" + r)


def check(seed, load_addon):
    _fits(load_addon)
    _play(load_addon)
    _clock(load_addon)
    _compact(load_addon)
    _others(load_addon)
    _review(load_addon)
    _cover(load_addon)
    print("solitaire table section (columns fit both tables at their longest, the compact Casino fits its page, click and place with "
          "rings, the stock, double click, right click, drag and a miss that slides back, the clock after the deal and only while "
          "shown, the pause cover after 90 seconds and with the Collection open, the compact chooser, no garbage on a clock frame, "
          "the win banner and bounce, blackjack wears the chosen back, the Compendium's card backs, the compact chooser restarts the Daily "
          "Deal, a drag cut short by the window goes back, New game during Finish wins first, Play again on a won Daily Deal, the "
          "Draw 3 fan's suits, the first try's clock with the window closed, the window's cards and the compact menu over the table and "
          "its clock waiting under them): all checks passed")


def _fits(load_addon):
    lua = load_addon()
    run(lua, r'''
      local L = T.SOL_LAYOUTS
      local CW, CH = 72, 101
      for mode, lay in pairs(L) do
        local scale = lay.scale
        -- the seventh column and the last foundation end inside the card layer, and the layer inside the box
        local right = T.SolPileXY(lay, 7) + CW
        ck(right <= lay.w and T.SolPileXY(lay, 14) + CW <= lay.w, mode .. ": the piles fit the table: " .. right)
        local boxH = T.SOL_BOX_H[mode] - (mode == "compact" and 98 or 0)
        ck(lay.bottom * scale <= boxH and lay.w * scale <= (mode == "full" and 624 or 870), mode .. ": the card layer fits its box")
        -- every column a game can make (6 face-down cards and up to 13 face up) ends above the bottom
        for nd = 0, 6 do
          for nu = 1, 13 do
            local ds, us = T.SolColSteps(lay, nd, nu)
            local bottom = lay.tabY + nd * ds + (nu - 1) * us + CH
            ck(bottom <= lay.bottom + 0.01, mode .. ": a column of " .. nd .. " down and " .. nu .. " up ends at " .. bottom)
            ck(us >= 12, mode .. ": face-up cards keep 12 units: " .. us)
            -- the step a column of the usual length uses shows a card's corner rank
            if nd + nu <= (mode == "compact" and 10 or 12) then ck(us >= lay.minUp - 0.01, mode .. ": " .. nd .. "/" .. nu .. " keeps the corner: " .. us) end
          end
        end
      end
      -- the compact Casino: 888 x 778 for Solitaire, inside the compact page (494 tall at 438 / 560) at 438 / 888,
      -- with the 2 px top margin UI_Window.lua keeps
      local win, cv, V = open(false)
      ck(cv:Height("compact") == 778 and cv:Height("full") == 554, "the Casino's heights")
      ck(2 + 778 * 438 / 888 <= 494 * 438 / 560, "778 Casino units fit the compact page")
      ck(32 + T.SOL_BOX_H.compact <= cv:Height("compact") - 60 and 32 + T.SOL_BOX_H.full <= 554 - 60, "the table fits under the game buttons")
      cv:SetView("slots")
      ck(cv:Height("compact") == 554, "the other games keep 554")
    ''')


def _play(load_addon):
    lua = load_addon()
    run(lua, r'''
      local win, cv, V = open(false)
      ck(V and V.box:IsShown(), "the Solitaire table shows")
      local l1, l2 = cv.limits.text, cv.stats.text
      ck(l1 and l1:find("Solitaire level 1") and l1:find("Daily Deal") and l2 and l2:find("Easy: Played 0"), "the two lines: " .. tostring(l1) .. " / " .. tostring(l2))
      ck(not (l1 .. l2):find("!") and not (l1 .. l2):find("\226\128\148"), "plain text")
      V:NewGame("classic"); V:SkipAnims()
      local g = V:Rec()
      ck(g.started, "the clock may run once the deal is over")
      -- click and place, the stock when nothing moves
      local made = 0
      for _ = 1, 40 do
        local p, n, to = findMove(V)
        if p then
          local before = #g.mv
          ck(clickCard(V, p, n), "the card to pick")
          ck(V.sel and V.sel.p == p and V.sel.n == n, "the card is picked: " .. p .. " " .. n)
          ck(V.ringsShown == 1, "Classic: the gold ring only, no green ring where it can go: " .. tostring(V.ringsShown))
          clickPile(V, to)
          ck(#g.mv == before + 3 and not V.sel, "placed: " .. p .. " to " .. to)
          made = made + 1
          V:SkipAnims()
          if made >= 3 then break end
        else
          local before = #g.mv
          clickCard(V, S.STOCK, 0)
          ck(#g.mv == before + 3, "a click on the stock draws or turns the waste over")
          V:SkipAnims()
        end
      end
      ck(made >= 1, "moves by hand: " .. made)
      -- (1.9.3) only Easy rings where the picked cards can go; the corner ranks are drawn textures, tinted
      V:NewGame("easy"); V:SkipAnims()
      local eg = V:Rec()
      local ringed = false
      for _ = 1, 40 do
        local p, n, to = findMove(V)
        if p then
          ck(clickCard(V, p, n), "Easy: the card to pick")
          ck(V.ringsShown >= 2, "Easy: a gold ring and a green one: " .. tostring(V.ringsShown))
          ringed = true
          clickPile(V, to); V:SkipAnims()
          break
        else
          clickCard(V, S.STOCK, 0); V:SkipAnims()
        end
      end
      ck(ringed, "Easy: a move to ring")
      local seen = 0
      for code = 1, 52 do
        local c = V.cards[code]
        if c.up and c.code then
          local r = T.BJCard(c.code)
          local tx = c.rank.tex
          ck(type(tx) == "string" and tx:find("rank_" .. T.BJ_RANKS[r], 1, true), "the rank is its texture: " .. tostring(tx))
          seen = seen + 1
        end
      end
      ck(seen >= 7, "face-up cards checked: " .. seen)
      V:NewGame("classic"); V:SkipAnims(); g = V:Rec()   -- (back to Classic for the checks below)
      -- clicking the same card twice soon after sends it (home or to its best column); a slow second click puts it down
      local function sendable()
        for _, p in ipairs({ S.WASTE, 1, 2, 3, 4, 5, 6, 7 }) do
          local cards = V:PileCards(p)
          if #cards > 0 and S.SendTo(V.st, p, 1) then return p end
        end
      end
      local tries = 0
      while not sendable() and tries < 40 do clickCard(V, S.STOCK, 0); V:SkipAnims(); tries = tries + 1 end
      local p = sendable()
      ck(p, "a card that can go somewhere")
      if p then
        local before = #g.mv
        clickCard(V, p, 1); _clock = _clock + 0.6; clickCard(V, p, 1)
        ck(#g.mv == before and not V.sel, "a slow second click puts the card down")
        clickCard(V, p, 1); _clock = _clock + 0.1; clickCard(V, p, 1)
        ck(#g.mv == before + 3, "a double click sends it")
        V:SkipAnims()
      end
      tries = 0
      while not sendable() and tries < 40 do clickCard(V, S.STOCK, 0); V:SkipAnims(); tries = tries + 1 end
      p = sendable()
      if p then
        local before = #g.mv
        clickCard(V, p, 1, "RightButton")
        ck(#g.mv == before + 3, "a right click sends it")
        V:SkipAnims()
      end
      -- drag and drop, and a drop on the felt that slides back
      tries = 0
      local fp, fn, to = findMove(V)
      while not fp and tries < 40 do clickCard(V, S.STOCK, 0); V:SkipAnims(); fp, fn, to = findMove(V); tries = tries + 1 end
      if fp then
        local r = rect(V, fp, fn)
        local before = #g.mv
        V:Press(r.x + 8, r.y + 4, "LeftButton")
        V:Move(r.x + 300, 430)
        ck(V.drag and V.drag.p == fp, "a drag starts after a few pixels")
        V:Release(r.x + 300, 430)
        ck(#g.mv == before and not V.drag and V.anims > 0, "a drop on the felt slides back")
        V:SkipAnims()
        local x, y = V:PileBox(to)
        V:Press(r.x + 8, r.y + 4, "LeftButton")
        V:Move(x + 8, y + 4)
        V:Release(x + 8, y + 4)
        ck(#g.mv == before + 3, "a drop on a legal pile moves the cards")
        V:SkipAnims()
      end
      -- Hint and Undo buttons
      V:Action("hint")
      ck(V.hint or V.msgText, "a hint, or a message that nothing helps")
      local n0 = #g.mv
      V:Action("undo")
      ck(#g.mv == n0 - 3, "Undo")
      -- a win: the banner and the bounce; a click ends the bounce
      V:NewGame("easy"); V:SkipAnims()
      local won, _, plan = S.GreedyFrom(S.Copy(V.st), 4000)
      ck(won, "the Easy deal is won by the plain player")
      for i = 1, #plan do V:DoMove(plan[i]) end
      ck(V:Rec().won and V.banner:IsShown() and V.bouncing, "the win banner and the bouncing cards")
      V:Press(300, 300, "LeftButton")
      ck(not V.bouncing, "a click ends the bounce")
      ck(not tostring(V.banner.sub.text):find("!"), "plain banner text")
    ''')


def _clock(load_addon):
    lua = load_addon()
    run(lua, r'''
      local win, cv, V = open(false)
      V:NewGame("classic")
      local g = V:Rec()
      ck(not g.started and g.t == 0, "no clock during the deal")
      frames(4, 0.05)
      ck(g.t == 0, "still none while the cards fly")
      frames(40, 0.05)
      ck(g.started and g.t > 0 and g.t < 2, "the clock runs after the deal: " .. g.t)
      -- the Collection stops it
      V:ShowCollection(true)
      local t0 = g.t
      frames(20, 0.1)
      ck(g.t == t0, "the clock waits while the Collection is open")
      V:ShowCollection(false)
      frames(10, 0.1)
      ck(g.t > t0, "and runs again")
      -- 90 seconds without a click: the pause cover
      V.lastInput = GetTime() - 91
      frames(2, 0.05)
      ck(V.paused and V.cover:IsShown(), "the pause cover after 90 seconds")
      local t1 = g.t
      frames(20, 0.5)
      ck(g.t == t1, "the clock waits behind the cover")
      V:Press(100, 100, "LeftButton")
      ck(not V.paused and not V.cover:IsShown(), "a click goes on")
      -- hidden: another game shown
      cv:SetView("slots")
      local t2 = g.t
      frames(30, 0.5)
      ck(g.t == t2, "the clock waits while the table is hidden")
      cv:SetView("solitaire")
      ck(V.box:IsShown(), "back")
      -- no garbage on a clock frame (one that doesn't change the second shown)
      frames(2, 0.05)
      g.t = math.floor(g.t) + 0.01
      V.lastInput = GetTime()
      collectgarbage("collect"); collectgarbage("stop")
      local k0 = collectgarbage("count")
      for _ = 1, 50 do V.OnUpdate(nil, 0.01) end
      local used = (collectgarbage("count") - k0) * 1024
      collectgarbage("restart")
      ck(used < 64, "50 clock frames make no garbage: " .. used .. " bytes")
      -- the saved time and moves come back with a reload
      local mv, t = g.mv, g.t
      S.Recheck()
      local st, g2 = T:SolState("classic")
      ck(g2.mv == mv and g2.t == t, "the game and its time are kept")
    ''')


def _compact(load_addon):
    lua = load_addon()
    run(lua, r'''
      local win, cv, V = open(true)
      ck(V.mode == "compact", "the compact table: " .. tostring(V.mode))
      ck(V.bottom:IsShown() and not V.side:IsShown(), "the button row instead of the side board")
      ck(V.layer and T.SOL_LAYOUTS.compact.scale == 1.5, "the cards at 1.5 times")
      V:Action("new")
      ck(V.chooser:IsShown(), "New game opens the chooser")
      V.chBtns.hard.scripts.OnClick(V.chBtns.hard)
      ck(not V.chooser:IsShown() and V.key == "hard" and V:Rec().draw == 3, "the chooser deals Hard")
      V:Action("new")
      V.chBtns.daily.scripts.OnClick(V.chBtns.daily)
      ck(V.key == "daily", "and the Daily Deal")
      V:SkipAnims()
      V:RefreshClock()
      ck(V.status.text and V.status.text:find("Daily Deal") and V.status.text:find("moves"), "the status line: " .. tostring(V.status.text))
      -- back to the full window
      T.db.ui.winCompact = false
      win:ApplyLayout()
      ck(V.mode == "full" and V.side:IsShown() and not V.bottom:IsShown(), "the full table again")
    ''')


def _others(load_addon):
    lua = load_addon()
    run(lua, r'''
      local s = T:SolData()
      s.backs.tabby = 1
      T:SolChoose("back", "tabby")
      local win, cv, V = open(false)
      ck(V.cards[1].backPath == T.SolBackArt("tabby") or V.cards[V.st.stock[#V.st.stock]].backPath == T.SolBackArt("tabby"), "the table's cards wear the chosen back")
      cv:SetView("blackjack")
      ck(cv.limits.text and cv.limits.text:find("Bets"), "blackjack keeps its two lines: " .. tostring(cv.limits.text))
      T.db.coins = 1000000
      cv.bj:Deal(); frames(60, 0.05)
      local n, worn = 0, 0
      for _, f in ipairs(_frames) do
        if f.backPath and f.SetBack and not f.sol then n = n + 1; if f.backPath == T.SolBackArt("tabby") then worn = worn + 1 end end
      end
      ck(n > 0 and worn == n, "blackjack's cards wear it: " .. worn .. " of " .. n)
      -- the Compendium: Cards, then Card backs
      T:ToggleCompendium()
      local cf = T.compendium
      cf.cat = "faire"; cf.cardSub = "backs"; cf:Refresh()
      local pg = cf.solBacksView
      ck(pg and pg:IsShown() and (not cf.faireView or not cf.faireView:IsShown()), "the card backs page shows")
      local function shown() local k = 0; for _, c in ipairs(pg.cells) do if c:IsShown() then k = k + 1 end end; return k end
      cf.filter = "all"; cf:Refresh(); ck(shown() == #T.SOL_BACKS, "All: every back")
      local owned = T:SolOwnedCount()
      cf.filter = "owned"; cf:Refresh(); ck(shown() == owned, "Owned: " .. shown() .. " of " .. owned)
      cf.filter = "missing"; cf:Refresh(); ck(shown() == #T.SOL_BACKS - owned, "Missing")
      cf.filter = "all"; cf:Refresh()
      local yarn
      for _, c in ipairs(pg.cells) do if c.entry.key == "baize" then yarn = c end end
      yarn.scripts.OnClick(yarn)
      ck(s.back == "baize", "a click on an owned back uses it")
      cf.cardSub = "darkmoon"; cf:Refresh()
      ck(not pg:IsShown() and cf.faireView and cf.faireView:IsShown(), "Darkmoon cards again")
    ''')


# the 1.9.2 review: the compact chooser restarts the Daily Deal and shows its lines; a drag cut short by the window
# closing puts the cards back; New game while Finish plays finishes and wins first (no loss); the Daily Deal box
# offers Play again once today's is won; a covered card of the Draw 3 fan shows its suit under the rank; the first
# try's clock catches up after the window was closed; the Casino's stats line falls back to a short one
def _review(load_addon):
    lua = load_addon()
    run(lua, r'''
      local win, cv, V = open(true)
      V:PlayDaily(); V:SkipAnims()
      for _ = 1, 3 do V:DoMove(S.DRAW) end
      local tries = T:SolDailyInfo().tries
      V:Action("new")
      ck(V.chooser:IsShown() and V.chBtns.daily.text == "Restart the Daily Deal", "the chooser offers a restart: " .. tostring(V.chBtns.daily.text))
      ck((V.chInfo[1].text or ""):find("Daily Deal") and (V.chInfo[3].text or ""):find("New deal in"), "and the Daily Deal's lines: " .. tostring(V.chInfo[1].text) .. " / " .. tostring(V.chInfo[3].text))
      ck(not table.concat({ V.chInfo[1].text or "", V.chInfo[2].text or "", V.chInfo[3].text or "" }):find("!"), "plain text")
      V.chBtns.daily.scripts.OnClick(V.chBtns.daily)
      ck(V.key == "daily" and V:Rec().mv == "" and T:SolDailyInfo().tries == tries + 1, "Restart deals the Daily Deal again")
      ck(V.chelp and V.chelp:IsShown(), "a how to play button in the compact row")
      T.db.ui.winCompact = false
      win:ApplyLayout()
    ''')
    lua = load_addon()
    run(lua, r'''
      local win, cv, V = open(false)
      V:NewGame("classic"); V:SkipAnims()
      local g = V:Rec()
      -- a drag cut short by the window closing: the cards go back to their pile
      local fp, fn, to = findMove(V)
      local tries = 0
      while not fp and tries < 40 do clickCard(V, S.STOCK, 0); V:SkipAnims(); fp, fn, to = findMove(V); tries = tries + 1 end
      if fp then
        local r = rect(V, fp, fn)
        V:Press(r.x + 8, r.y + 4, "LeftButton")
        V:Move(r.x + 200, 400)
        ck(V.drag, "a drag")
        local c = V.drag.cards[1]
        V:Hidden(); V:Refresh(false)   -- (what the window closing and opening again does: the box's OnHide and OnShow)
        V:SkipAnims()
        ck(not V.drag and math.abs(c.x - c.tx) < 1 and math.abs(c.y - c.ty) < 1 and math.abs(c.x - r.x) < 1, "the dragged card is back: " .. c.x .. "," .. c.y .. " vs " .. r.x .. "," .. r.y)
      end
      -- New game while Finish plays: the game is won, not lost
      V:NewGame("classic"); V:SkipAnims()
      local st = V.st
      for i = 1, 7 do st.tab[i] = { down = {}, up = {} } end
      st.stock, st.waste, st.f = {}, {}, { 10, 10, 10, 10 }
      st.tab[1].up = { 13, 25 }; st.tab[2].up = { 26, 12 }; st.tab[3].up = { 39, 51 }; st.tab[4].up = { 52, 38 }
      st.tab[5].up = { 11 }; st.tab[6].up = { 24 }; st.tab[7].up = { 37, 50 }
      local s = T:SolData()
      local played, won = s.stats.classic.played, s.stats.classic.won
      V:Action("finish")
      ck(V.finishing, "Finish plays")
      frames(3, 0.09)
      V:Action("new")
      ck(not V.finishing and s.stats.classic.won == won + 1 and s.stats.classic.played == played + 1, "New game during Finish: the game is won first")
      ck(V.banner:IsShown(), "and the win shows")
      -- the Daily Deal box after today's is won: Play again
      V:PlayDaily(); V:SkipAnims()
      local d = s.daily
      d.won[T:SolDailyInfo().D] = true
      V:RefreshInfo()
      local b = V.dailyBox.play
      ck(b.text == "Play again", "Play again once today's is won: " .. tostring(b.text))
      b.scripts.OnClick(b)
      ck(V.key == "daily" and V:Rec().mv == "", "and it deals it again")
      -- the Draw 3 fan: covered cards show their suit under the rank
      V:NewGame("hard"); V:SkipAnims()
      V:DoMove(S.DRAW); V:SkipAnims()
      local w = V.st.waste
      ck(#w == 3, "three cards in the fan")
      ck(V.cards[w[1]].suitLeft and V.cards[w[2]].suitLeft and not V.cards[w[3]].suitLeft, "suits under the rank on the covered cards")
      -- the Daily Deal's first try: the clock catches up after the window was closed
      T.db.solitaire.games.daily = nil
      for k, fn in pairs(T.TEST_DAY_RESETS) do if k == "solitaire_daily" then fn(T) end end
      V:PlayDaily(); frames(40, 0.05)
      V:DoMove(S.DRAW)
      local now = GetServerTime()
      cv:SetView("slots")
      GetServerTime = function() return now + 300 end
      cv:SetView("solitaire")
      frames(2, 0.05)
      ck(V:Rec().t >= 300, "the first try's clock kept going: " .. V:Rec().t)
      V:Pause()
      ck((V.coverSub.text or ""):find("keeps going"), "the pause cover says so")
    ''')


def _cover(load_addon):
    # (1.9.2 merge review) frame levels: the mock keeps none, so frames made from here on keep theirs (a new frame
    # one over its parent, as the game does) and remember their parent
    lua = load_addon()
    run(lua, r"""
      local made = {}
      local origCF = CreateFrame
      CreateFrame = function(kind, name, parent, ...)
        local f = origCF(kind, name, parent, ...)
        f._parent = parent
        f._lvl = ((parent and parent._lvl) or 0) + 1
        f.SetFrameLevel = function(self, l) self._lvl = l end
        f.GetFrameLevel = function(self) return self._lvl end
        made[#made + 1] = f
        return f
      end
      local function under(f, top)
        local p = f
        for _ = 1, 40 do if not p then return false end; if p == top then return true end; p = p._parent end
        return false
      end
      local function tableTop(cv)
        local m = 0
        for _, f in ipairs(made) do if f ~= cv and under(f, cv) and f._lvl > m then m = f._lvl end end
        return m
      end
      for _, compact in ipairs({ false, true }) do
        local win, cv, V = open(compact)
        V:NewGame("classic"); frames(40, 0.05)
        -- every layer made: the Collection, the compact chooser, the pause cover, the banner
        V:ShowCollection(true); V:ShowCollection(false)
        if compact then V:Action("new"); V.chooser:Hide() end
        local top = tableTop(cv)
        local tag = compact and "compact" or "full"
        ck(top > win._lvl + 60, tag .. ": the table's layers are over the Casino: " .. top)
        -- the Welcome back card and its veil
        local a = { from = time() - 8 * 3600, due = true, rows = {} }
        T.awayFilling = true
        T:AwayAdd("daily", { title = "Daily treat", icon = "INV_Misc_Food_15" }, { { n = 50, one = "TapCoin", many = "TapCoins" } })
        T.awayFilling = nil
        ck(T:ShowWelcomeBack(T.db.away), tag .. ": the Welcome back card shows")
        local wb = T.welcomeBack
        ck(wb and wb._lvl and wb.veil._lvl and wb.veil._lvl > top and wb._lvl > wb.veil._lvl,
          string.format("%s: the Welcome back card (%s, its veil %s) over the table (%s)", tag, tostring(wb and wb._lvl), tostring(wb and wb.veil._lvl), top))
        -- its clock waits under the card, and goes on when it closes (no pause cover for the time it was up)
        local g = V:Rec()
        local t0 = g.t
        frames(20, 0.5)
        ck(g.t == t0, tag .. ": the clock waits under the Welcome back card: " .. t0 .. " -> " .. g.t)
        V.lastInput = GetTime() - 200
        frames(2, 0.05)
        ck(not V.paused, tag .. ": no pause cover while the card is up")
        wb:Hide()
        frames(10, 0.1)
        ck(g.t > t0 and not V.paused, tag .. ": the clock goes on after the card: " .. g.t)
        -- What's new
        if T.NEWS_POPUPS and next(T.NEWS_POPUPS) then
          local ver = next(T.NEWS_POPUPS)
          T:ShowNewsPopup({ version = ver })
          local np = T.newsPopup
          if np then
            if T.FitNewsPopup then T:FitNewsPopup() end
            ck(np._lvl and np._lvl > top and np.veil and np.veil._lvl > top, tag .. ": What's new over the table: " .. tostring(np._lvl))
            np:Hide()
          end
        end
        -- the title picker
        if T.OpenTitlePicker then
          T:OpenTitlePicker()
          local tp = win.titlePicker
          ck(tp and tp._lvl > top and tp.veil._lvl > top and tp._lvl > (wb._lvl or 0), tag .. ": the title picker over the table and the cards: " .. tostring(tp and tp._lvl))
          if tp then tp:Hide() end
        end
        -- the compact menu
        if compact then
          win.menuOpen = true; win:ApplyLayout()
          ck(win.compactTabs._lvl > top and win.compactTabs._lvl < wb._lvl, "compact: the open menu over the table (" .. tostring(win.compactTabs._lvl) .. ", the table " .. top .. ") and under the cards")
          win.menuOpen = nil; win:ApplyLayout()
        end
        T:ToggleWindow()
        T.db.ui.winCompact = nil; T.db.ui.compactMenu = nil
      end
      CreateFrame = origCF
    """)
