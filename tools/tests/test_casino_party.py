# (1.9.3) The Casino tab has two sections, picked by a switch on its sign: Casino (Slots, Blackjack, Solitaire)
# and Party Games (Death roll, Rock paper scissors, Chess). Checked here:
#   - the switch: each section shows only its own game buttons, the section shown is lit, the game shown is lit
#   - rock paper scissors has its own button: it opens the shared arena on that game (and Death roll on the death
#     roll); the header's stats line follows the game on screen
#   - each section remembers its last game (the Casino's in db.casino.casinoGame, the arena's in db.deathRoll.game)
#   - old saves: a save that had Death roll open lands in Party Games (on rock paper scissors if that was the
#     arena's game), one on Blackjack lands on Blackjack and comes back to it from Party Games
#   - a party game the arena can't show now (the other one is being played) can't be picked, and comes back after
#   - the strip for the invite banner shows only in Party Games; TCF.UI.InviteBanner is called with it when it
#     exists, and a banner that fails breaks nothing
#   - the compact window: the switch moves beside the sign as bigger buttons and still works; the compact menu
#     says "Casino: Party Games"
#   - shortcuts land on the right game: Solitaire's own opener, the death roll's opener (an accepted challenge),
#     SetView("rps"), SetView("party") and SetView("casino")
#   - the in-arena game switch stays hidden, and the new texts are plain (no exclamation marks or em dashes)
#   - chess (the merge of feat/chess): Party Games' third button opens the chess view under the banner strip
#     (the arena hidden), Party Games comes back on it, the arena's buttons leave it, it can be picked while a death
#     roll runs, TCF:OpenChess() and /tcf chess open Party Games on it, a save on chess (db.casino.view, or a
#     db.casino.casinoGame of "chess") opens Party Games on it, and its box fits under the strip in both window sizes
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

HOOKS = r'''
T = TapCatForever
-- the mock's buttons don't keep these: record them
function _watch(b)
  b.LockHighlight = function(s) s._lit = true end
  b.UnlockHighlight = function(s) s._lit = false end
  b.SetEnabled = function(s, v) s._on = v and true or false end
  b.SetSize = function(s, w, h) s._w, s._h = w, h end
end
function _open(compact, menu)
  T.db.ui.winCompact = compact or nil
  T.db.ui.compactMenu = menu or nil
  T:ToggleWindow(); T.window:SelectTab(T.window.TAB_CASINO)
  if T.window.ApplyLayout then T.window:ApplyLayout() end
  cv = T.casinoView
  for _, b in pairs(cv.viewBtns) do _watch(b) end
  for _, b in pairs(cv.sectionBtns) do _watch(b) end
  for i = 1, 5 do _update(0.1) end
  cv:Refresh(true)
end
function _click(b) b.scripts.OnClick(b) end
-- a button's tooltip, as one text
function _tip(b)
  local lines = {}
  local add = GameTooltip.AddLine
  GameTooltip.AddLine = function(_, l) lines[#lines + 1] = tostring(l) end
  if b.scripts.OnEnter then b.scripts.OnEnter(b) end
  GameTooltip.AddLine = add
  return table.concat(lines, "\n")
end
-- what is on screen: the section, the view, the arena's game, the lit buttons, the shown game buttons
function _state()
  local o = { section = cv:Section(), view = cv.view, game = T.DR.ViewGame(), lit = {}, shown = {}, secLit = {} }
  for k, b in pairs(cv.viewBtns) do
    if b._lit then o.lit[#o.lit + 1] = k end
    if b:IsShown() then o.shown[#o.shown + 1] = k end
  end
  for k, b in pairs(cv.sectionBtns) do if b._lit then o.secLit[#o.secLit + 1] = k end end
  table.sort(o.lit); table.sort(o.shown); table.sort(o.secLit)
  o.lit, o.shown, o.secLit = table.concat(o.lit, ","), table.concat(o.shown, ","), table.concat(o.secLit, ",")
  o.banner = cv.bannerSlot:IsShown() and true or false
  o.stats = cv.stats.text
  return o
end
'''


def _invites(seed, load_addon, ck):
    """Bob has the window open; Alice (in his party) challenges him. The arena and the Party Games buttons follow
    the challenge, and accepting from the prompt above the screen cat opens Party Games on that game."""
    import random
    import test_rps as TR
    net = TR.RNet(load_addon, seed, random.Random(seed))
    net.add("Alice", 5000); B = net.add("Bob", 5000)
    net.group(["Alice", "Bob"])
    B.execute(HOOKS)
    B.execute("""
      T.db.deathRoll = T.db.deathRoll or {}; T.db.deathRoll.howSeen = { dr = true, rps = true }
      local c = T:CasinoData(); c.rps.played = 7; c.deathroll.played = 3
      _open(); cv:OpenGame("deathroll"); for i = 1, 4 do _update(0.25) end
    """)
    ex, ev = B.execute, B.eval
    # a rock paper scissors challenge while Bob watches the death roll
    net.ex("Alice", 'TapCatForever:RPSChallenge("Bob", 100)'); net.pump(1)
    ex("for i = 1, 4 do _update(0.25) end")
    s = ev("_state()")
    ck(s.section == "party" and s.game == "rps" and s.lit == "rps", "a challenge brings up rock paper scissors in the arena, its button lit: %s %s" % (s.game, s.lit))
    ck(s.stats == ev("T:CasinoStatsLine('rps', 1)"), "the stats line follows: %r" % s.stats)
    ck(ev("cv.viewBtns.deathroll._on") is False, "Death roll can't be picked while the challenge waits")
    tip = ev("_tip(cv.viewBtns.deathroll)")
    ck("Answer the rock paper scissors challenge first." in tip, "its tooltip says why: %r" % tip)
    # Bob looks at the slots, then accepts from the prompt above the screen cat
    ex('_click(cv.sectionBtns.casino); for i = 1, 2 do _update(0.25) end')
    ck(ev("cv:Section()") == "casino", "Bob goes to the Casino section")
    ck(ev("TapCatForeverDeathRollPrompt:IsShown()"), "the prompt is above the screen cat")
    ex("_click(TapCatForeverDeathRollPrompt.yes)"); net.pump(1)
    ex("for i = 1, 4 do _update(0.25) end")
    s = ev("_state()")
    ck(s.section == "party" and s.view == "deathroll" and s.game == "rps" and s.lit == "rps" and s.banner,
       "accepting opens Party Games on rock paper scissors: %s %s %s %s" % (s.section, s.view, s.game, s.lit))
    ck(ev("TapCatForever.RPS.duel.state") == "picking", "and the game is on: %s" % ev("TapCatForever.RPS.duel.state"))
    # they play it out (paper beats rock), then a death roll challenge while the arena is on rock paper scissors
    net.ex("Alice", 'TapCatForever:RPSPick("rock")'); ex('T:RPSPick("paper")'); net.pump(3)
    ex("for i = 1, 60 do _update(0.25) end")
    ck(ev("T.RPS.duel.state") == "over" and ev("cv.viewBtns.deathroll._on") is True,
       "after the game Death roll can be picked again: %s" % ev("T.RPS.duel.state"))
    net.ex("Alice", 'TapCatForever:DeathRollChallenge("Bob", 100, 1000)'); net.pump(1)
    ex("for i = 1, 4 do _update(0.25) end")
    s = ev("_state()")
    ck(s.game == "deathroll" and s.lit == "deathroll", "a death roll challenge brings up the death roll: %s %s" % (s.game, s.lit))
    tip = ev("_tip(cv.viewBtns.rps)")
    ck("Answer the death roll challenge first." in tip, "Rock paper scissors' tooltip says why: %r" % tip)


def check(seed, load_addon):
    fails = []

    def ck(c, m):
        if not c: fails.append(m)

    def fresh(pre=""):
        lua = load_addon()
        lua.execute("math.randomseed(%d)" % seed)
        lua.execute(HOOKS)
        lua.execute("T.db.coins = 500000; T.db.deathRoll = T.db.deathRoll or {}; T.db.deathRoll.howSeen = { dr = true, rps = true }")
        if pre: lua.execute(pre)
        return lua

    # ---------------------------------------------------------------- a new player: the Casino section on Slots
    lua = fresh()
    ex, ev = lua.execute, lua.eval
    ex("_open()")
    s = ev("_state()")
    ck(s.section == "casino" and s.view == "slots", "a new player starts on the Casino section's Slots: %s %s" % (s.section, s.view))
    ck(s.shown == "blackjack,slots,solitaire", "the Casino section shows its three games only: %s" % s.shown)
    ck(s.lit == "slots" and s.secLit == "casino", "Slots and the Casino switch are lit: %s / %s" % (s.lit, s.secLit))
    ck(not s.banner, "no banner strip in the Casino section")
    ck(not ev("cv.deathroll:IsShown()"), "the arena is hidden in the Casino section")
    # the arena's own game switch stays hidden (the section's buttons pick the game)
    ck(not ev("T.DR.UI.views[1].gameDR:IsShown()") and not ev("T.DR.UI.views[1].gameRPS:IsShown()"), "the arena's own switch is hidden")

    # ---------------------------------------------------------------- the switch, the rock paper scissors button
    ex("_click(cv.sectionBtns.party)")
    s = ev("_state()")
    ck(s.section == "party" and s.view == "deathroll" and s.game == "deathroll", "Party Games opens the arena on the death roll: %s %s %s" % (s.section, s.view, s.game))
    ck(s.shown == "chess,deathroll,rps", "Party Games shows its three games only: %s" % s.shown)
    ck(s.lit == "deathroll" and s.secLit == "party", "Death roll and the Party Games switch are lit: %s / %s" % (s.lit, s.secLit))
    ck(s.banner, "the banner strip shows in Party Games")
    ck(ev("cv.deathroll:IsShown()") and not ev("cv.slotsBox:IsShown()"), "the arena shows, the slots don't")
    ck(s.stats == ev("T:CasinoStatsLine('deathroll', 1)"), "the stats line is the death roll's: %r" % s.stats)
    ck(ev("T.db.casino.view") == "deathroll", "the save has the arena open")
    ex("_click(cv.viewBtns.rps)")
    s = ev("_state()")
    ck(s.section == "party" and s.game == "rps" and s.lit == "rps", "the Rock paper scissors button opens the arena on it: %s %s" % (s.game, s.lit))
    ck(ev("T.DR.UI.views[1].bgName") == "mountain", "the arena is on the mountaintop: %s" % ev("T.DR.UI.views[1].bgName"))
    ck(s.stats == ev("T:CasinoStatsLine('rps', 1)"), "the stats line is rock paper scissors': %r" % s.stats)
    ck(ev("T.db.deathRoll.game") == "rps", "the arena's game is saved")
    ex("_click(cv.viewBtns.deathroll)")
    s = ev("_state()")
    ck(s.game == "deathroll" and s.lit == "deathroll" and ev("T.DR.UI.views[1].bgName") == "tavern", "Death roll goes back to the tavern: %s %s" % (s.game, s.lit))
    ex("_click(cv.viewBtns.rps)")

    # ---------------------------------------------------------------- each section remembers its last game
    ex("_click(cv.sectionBtns.casino)")
    s = ev("_state()")
    ck(s.section == "casino" and s.view == "slots" and s.lit == "slots", "back to the Casino: Slots, its last game: %s %s" % (s.view, s.lit))
    ex("_click(cv.viewBtns.solitaire)")
    ck(ev("T.db.casino.casinoGame") == "solitaire", "the Casino's last game is saved: %s" % ev("T.db.casino.casinoGame"))
    ex("_click(cv.sectionBtns.party)")
    s = ev("_state()")
    ck(s.section == "party" and s.game == "rps" and s.lit == "rps", "Party Games comes back on rock paper scissors: %s %s" % (s.game, s.lit))
    ex("_click(cv.sectionBtns.casino)")
    s = ev("_state()")
    ck(s.view == "solitaire" and s.lit == "solitaire", "the Casino comes back on Solitaire: %s" % s.view)
    # clicking the section shown again keeps its game
    ex("_click(cv.sectionBtns.casino)")
    ck(ev("cv.view") == "solitaire", "the Casino switch again keeps Solitaire")

    # ---------------------------------------------------------------- shortcuts
    ex("cv:SetView('rps')")
    s = ev("_state()")
    ck(s.section == "party" and s.game == "rps", "SetView('rps') opens rock paper scissors: %s %s" % (s.section, s.game))
    ex("cv:SetView('casino')")
    ck(ev("cv.view") == "solitaire", "SetView('casino') opens the Casino's last game: %s" % ev("cv.view"))
    ex("cv:SetView('party')")
    ck(ev("cv:Section()") == "party", "SetView('party') opens Party Games")
    ex("T:SolOpen()")
    s = ev("_state()")
    ck(s.section == "casino" and s.view == "solitaire" and s.shown == "blackjack,slots,solitaire", "Solitaire's opener lands on Solitaire in the Casino: %s %s" % (s.view, s.shown))
    ex("T.window:Hide(); T.DR.OpenView()")
    s = ev("_state()")
    ck(ev("T.window:IsShown()") and s.section == "party" and s.view == "deathroll", "the death roll's opener (an accepted challenge) lands in Party Games: %s %s" % (s.section, s.view))
    ex("cv:SetView('nonsense')")
    ck(ev("cv.view") == "slots" and ev("cv:Section()") == "casino", "an unknown view falls back to Slots")

    # ---------------------------------------------------------------- a game being played: the other can't be picked
    ex("""
      cv:OpenGame("deathroll"); for i = 1, 3 do _update(0.25) end
      _ok = T:DeathRollSoloStart(100, 100)
      for i = 1, 3 do _update(0.25) end
      cv:Refresh(true)
    """)
    ck(ev("_ok"), "a death roll against the house starts")
    ck(ev("cv.viewBtns.rps._on") is False and ev("cv.viewBtns.deathroll._on") is True,
       "while it runs, Rock paper scissors can't be picked: %r %r" % (ev("cv.viewBtns.rps._on"), ev("cv.viewBtns.deathroll._on")))
    tip = ev("_tip(cv.viewBtns.rps)")
    ck("Finish your death roll first." in tip, "its tooltip says why: %r" % tip)
    ck("Finish" not in ev("_tip(cv.viewBtns.deathroll)"), "the death roll's own button has no such line")
    ex("_click(cv.viewBtns.rps)")
    ck(ev("T.DR.ViewGame()") == "deathroll", "a click on it still shows the death roll being played")
    # from the Casino section too: Party Games comes back on the game being played
    ex("_click(cv.sectionBtns.casino); _click(cv.sectionBtns.party)")
    ck(ev("T.DR.ViewGame()") == "deathroll", "Party Games comes back on the death roll being played")
    ex("""
      for i = 1, 400 do
        local g, running = T:DeathRollSolo()
        if not running then break end
        T:DeathRollSoloRoll(); for k = 1, 12 do _update(0.25) end
      end
      for k = 1, 40 do _update(0.25) end
      cv:Refresh(true)
    """)
    ck(not ev("select(2, T:DeathRollSolo())"), "the death roll ended")
    ck(ev("cv.viewBtns.rps._on") is True, "after it, Rock paper scissors can be picked again")
    ex("_click(cv.viewBtns.rps)")
    ck(ev("T.DR.ViewGame()") == "rps", "and opens")

    # ---------------------------------------------------------------- the compact window and its menu
    ex("T.window:Hide(); _open(true, true); cv:SetView('party'); T.window:RefreshMenuButton()")
    ck(ev("cv.sectionBtns.casino._w") == 240 and ev("cv.sectionBtns.party._h") == 40,
       "compact: the switch is two bigger buttons (%s x %s)" % (ev("cv.sectionBtns.casino._w"), ev("cv.sectionBtns.party._h")))
    ck(ev("T.window.compactMenuButton.text.text") == "Casino: Party Games", "the compact menu says %r" % ev("T.window.compactMenuButton.text.text"))
    ex("_click(cv.sectionBtns.casino)")
    s = ev("_state()")
    ck(s.section == "casino" and ev("T.window.compactMenuButton.text.text") == "Casino", "compact: the switch works, the menu says %r" % ev("T.window.compactMenuButton.text.text"))
    ex("_click(cv.sectionBtns.party)")
    ck(ev("_state()").game == "rps", "compact: Party Games on its last game")
    ex("T.db.ui.winCompact = nil; T.db.ui.compactMenu = nil; T.window:ApplyLayout()")
    ck(ev("cv.sectionBtns.casino._w") == 118 and ev("cv.sectionBtns.party._h") == 18, "the full window: the switch on the sign again")

    # ---------------------------------------------------------------- old saves
    cases = [
        ("Death roll open, on rock paper scissors", "T.db.casino.view = 'deathroll'; T.db.casino.casinoGame = nil; T.db.deathRoll.game = 'rps'", "party", "rps", "slots"),
        ("Death roll open", "T.db.casino.view = 'deathroll'; T.db.casino.casinoGame = nil; T.db.deathRoll.game = 'dr'", "party", "deathroll", "slots"),
        ("Blackjack open", "T.db.casino.view = 'blackjack'; T.db.casino.casinoGame = nil", "casino", "blackjack", "blackjack"),
        ("Solitaire open", "T.db.casino.view = 'solitaire'; T.db.casino.casinoGame = nil", "casino", "solitaire", "solitaire"),
        ("a broken view", "T.db.casino.view = 'roulette'; T.db.casino.casinoGame = 'party'", "casino", "slots", "slots"),
    ]
    for tag, pre, sec, game, back in cases:
        lua = fresh("T:CasinoData(); " + pre)
        ex, ev = lua.execute, lua.eval
        ex("_open()")
        s = ev("_state()")
        shown = s.game if s.section == "party" else s.view
        ck(s.section == sec and shown == game and s.lit == game, "an old save with %s lands on %s %s: %s %s (lit %s)" % (tag, sec, game, s.section, shown, s.lit))
        ex("_click(cv.sectionBtns.party); _click(cv.sectionBtns.casino)")
        ck(ev("cv.view") == back, "an old save with %s: the Casino section comes back on %s: %s" % (tag, back, ev("cv.view")))

    # ---------------------------------------------------------------- the invite banner's strip
    lua = fresh("""
      _calls = {}
      TapCatForever.UI.InviteBanner = function(parent, width)
        _calls[#_calls + 1] = parent
        -- (other pages have a banner of their own: Party expeditions, feat/referrals; only the Casino's is counted)
        if parent == TapCatForever.casinoView.bannerSlot then _width = width end
        local f = CreateFrame("Frame", nil, parent); f.GetNumPoints = function() return 0 end
        f.SetAllPoints = function(s, p) s._fill = p end
        return f
      end
    """)
    ex, ev = lua.execute, lua.eval
    ex("_open()")
    ck(ev("(function() local n = 0; for _, p in ipairs(_calls) do if p == cv.bannerSlot then n = n + 1 end end; return n end)()") == 1,
       "TCF.UI.InviteBanner is called once with the strip")
    ck(ev("_width") == 870, "and the strip's width (870): %r" % ev("_width"))
    ck(ev("cv.banner ~= nil and cv.banner._fill == cv.bannerSlot"), "a banner placed nowhere fills the strip")
    ck(not ev("cv.bannerSlot:IsShown()"), "the strip is hidden in the Casino section")
    ex("cv:SetView('party')")
    ck(ev("cv.bannerSlot:IsShown()"), "and shows in Party Games")
    lua = fresh("TapCatForever.UI.InviteBanner = function() error('no banner today') end")
    ex, ev = lua.execute, lua.eval
    ex("_open(); cv:SetView('party'); _click(cv.viewBtns.rps)")
    ck(ev("T.DR.ViewGame()") == "rps" and ev("cv.banner") is None, "a banner that fails breaks nothing")

    # ---------------------------------------------------------------- chess, Party Games' third game
    lua = fresh()
    ex, ev = lua.execute, lua.eval
    ex("_open(); _click(cv.sectionBtns.party); _click(cv.viewBtns.chess); for i = 1, 3 do _update(0.1) end")
    s = ev("_state()")
    ck(s.section == "party" and s.view == "chess" and s.lit == "chess" and s.secLit == "party" and s.banner,
       "the Chess button opens chess in Party Games, lit, under the banner strip: %s %s %s %s %s" % (s.section, s.view, s.lit, s.secLit, s.banner))
    ck(s.shown == "chess,deathroll,rps", "Party Games' three buttons stay: %s" % s.shown)
    ck(ev("cv.chessBox:IsShown()") and not ev("cv.deathroll:IsShown()") and ev("T.chessView.root:IsVisible()"), "the chess view shows, the arena doesn't")
    ck(s.stats.startswith("Against players:") and ev("cv.limits.text").startswith("Chess rating"), "the two lines are the ratings: %r" % ev("cv.limits.text"))
    ck(ev("T.db.casino.view") == "chess" and ev("T.db.casino.partyGame") == "chess", "the save has chess open")
    ex("_click(cv.sectionBtns.casino)")
    ck(ev("cv.view") == "slots" and not ev("cv.bannerSlot:IsShown()"), "the Casino section: Slots, no strip")
    ex("_click(cv.sectionBtns.party)")
    ck(ev("cv.view") == "chess" and ev("_state()").lit == "chess", "Party Games comes back on chess")
    ex("_click(cv.viewBtns.rps)")
    s = ev("_state()")
    ck(s.view == "deathroll" and s.game == "rps" and s.lit == "rps" and not ev("cv.chessBox:IsShown()"), "Rock paper scissors leaves chess for the arena: %s %s" % (s.view, s.lit))
    ex("_click(cv.sectionBtns.casino); _click(cv.sectionBtns.party)")
    ck(ev("cv.view") == "deathroll" and ev("_state()").lit == "rps", "and Party Games then comes back on the arena")
    # a death roll being played: chess can still be picked, and the arena keeps the game
    ex("""
      cv:OpenGame("deathroll"); for i = 1, 3 do _update(0.25) end
      _ok = T:DeathRollSoloStart(100, 100)
      for i = 1, 3 do _update(0.25) end
      cv:Refresh(true)
    """)
    ck(ev("_ok") and ev("cv.viewBtns.chess._on") is not False, "chess can be picked while a death roll runs")
    ex("_click(cv.viewBtns.chess)")
    ck(ev("cv.view") == "chess" and ev("select(2, T:DeathRollSolo())"), "chess opens, the death roll waits")
    ex("_click(cv.viewBtns.deathroll)")
    ck(ev("cv.view") == "deathroll" and ev("T.DR.ViewGame()") == "deathroll", "back to the death roll being played")
    # the openers
    ex("_click(cv.sectionBtns.casino); T.window:Hide(); T:OpenChess()")
    s = ev("_state()")
    ck(ev("T.window:IsShown()") and s.section == "party" and s.view == "chess" and s.lit == "chess" and s.banner, "TCF:OpenChess() opens Party Games on chess: %s %s" % (s.section, s.view))
    ex("cv:SetView('slots'); SlashCmdList.TAPCATFOREVER('chess')")
    ck(ev("cv.view") == "chess" and ev("cv:Section()") == "party", "/tcf chess opens Party Games on chess")
    ck("Play the computer" in ev("_tip(cv.viewBtns.chess)") and "chess" in ev("_tip(cv.sectionBtns.party)"), "the tooltips name chess")
    ck("chess" in ev("T.WIN_TAB_ICONS.Casino[2]"), "the compact menu's Casino line names chess: %r" % ev("T.WIN_TAB_ICONS.Casino[2]"))
    # the box under the strip, in both window sizes: the strip ends at 54, the box starts at 56 and ends inside the page
    for compact in (False, True):
        ex("T.window:Hide(); _open(%s, %s); cv:SetView('chess'); for i = 1, 3 do _update(0.1) end" % (("true", "true") if compact else ("nil", "nil")))
        tag = "compact" if compact else "full"
        want = 656 if compact else 432
        ck(ev("T.chessView.room") == want, "%s: the chess box is %d high: %r" % (tag, want, ev("T.chessView.room")))
        ck(ev("T.chessView.mode") == tag, "%s: the chess view's layout: %s" % (tag, ev("T.chessView.mode")))
        fit = ev("T.chessView.fit")
        H = 680 if compact else 456
        ck(abs(fit * H - want) < 0.01, "%s: the chess view is drawn to fit the box (%.3f)" % (tag, fit))
        ck(ev("cv:Height()") == (778 if compact else 554), "%s: the page's height %s" % (tag, ev("cv:Height()")))
        ck(32 + 22 + 2 + want <= ev("cv:Height()") - 60, "%s: the box ends inside the page" % tag)
    ex("T.db.ui.winCompact = nil; T.db.ui.compactMenu = nil; T.window:ApplyLayout()")
    # saves on chess
    for tag, pre in (("chess open", "T.db.casino.view = 'chess'; T.db.casino.casinoGame = nil"),
                     ("a Casino game of chess", "T.db.casino.view = 'slots'; T.db.casino.casinoGame = 'chess'")):
        lua = fresh("T:CasinoData(); " + pre)
        ex, ev = lua.execute, lua.eval
        ex("_open()")
        s = ev("_state()")
        ck(s.section == "party" and s.view == "chess" and s.lit == "chess" and s.banner, "a save with %s opens Party Games on chess: %s %s %s" % (tag, s.section, s.view, s.lit))
        ex("_click(cv.sectionBtns.casino)")
        ck(ev("cv.view") == "slots" and ev("T.db.casino.casinoGame") == "slots", "a save with %s: the Casino section on Slots: %s" % (tag, ev("cv.view")))
        ex("_click(cv.sectionBtns.party)")
        ck(ev("cv.view") == "chess", "a save with %s: Party Games comes back on chess" % tag)

    # ---------------------------------------------------------------- challenges from another player
    _invites(seed, load_addon, ck)

    # ---------------------------------------------------------------- plain texts
    texts = ev("""(function()
      local o = {}
      for _, b in pairs(cv.viewBtns) do o[#o + 1] = tostring(b.text) end
      for _, b in pairs(cv.sectionBtns) do o[#o + 1] = tostring(b.text) end
      for _, b in pairs(cv.sectionBtns) do o[#o + 1] = _tip(b) end
      for _, b in pairs(cv.viewBtns) do o[#o + 1] = _tip(b) end
      for _, g in ipairs({ "deathroll", "rps" }) do o[#o + 1] = T.DR.ShowGameWhy and tostring(T.DR.ShowGameWhy(g)) or "" end
      return table.concat(o, "\\n")
    end)()""")
    ck("Party Games" in texts and "Rock paper scissors" in texts and "Death roll" in texts and "Chess" in texts, "the labels: %r" % texts)
    ck("!" not in texts and "\u2014" not in texts, "plain texts: %r" % texts)

    assert not fails, "casino party games: " + "; ".join(fails)
    print("casino party games section (the Casino / Party Games switch, each section's game buttons, the Rock paper scissors button, "
          "each section's last game, old saves, a game being played, the invite banner's strip, compact and its menu, shortcuts, chess): all checks passed")


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(HERE, ".."))
    import test_harness
    check(int(os.environ.get("TCF_SEED", "1")), test_harness.load_addon)
