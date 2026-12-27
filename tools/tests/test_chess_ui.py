# The chess board (1.10.0, UI_Chess.lua, UI_Casino.lua): Party Games' third game in the full and the compact
# window. Click a piece then a square, or drag it; the legal-move dots and rings; a click on an illegal square or
# the other side's piece does nothing; the last move and check light up; the computer answers; the promotion
# picker; Flip turns the board (and the clicks with it); the move list; Undo and Hint only in unrated games; the
# New game panel (level, colour, rated, Start), the rating board and the player page; a timed game against
# yourself shows its clocks; the challenge notice over the screen cat; /tcf chess; both window sizes.
# Run on its own:  python3 /path/to/run_one.py <repo> <seed> test_chess_ui
PRE = r'''
local T = TapCatForever
local CP = T.ChessPlay
local fails = {}
local function ck(c, m) if not c then fails[#fails + 1] = tostring(m) end end
local function open(compact)
  if compact then T.db.ui.winCompact = true; T.db.ui.compactMenu = true end
  T:ToggleWindow(); local win = T.window
  win:SelectTab(win.TAB_CASINO)
  if win.ApplyLayout then win:ApplyLayout() end
  T.casinoView:SetView("chess")
  return win, T.casinoView, T.chessView
end
local function frames(n, dt) for _ = 1, n do _update(dt or 0.05) end end
local function at(V, sq) local x, y = V:SqXY(sq); return x + 27, y + 27 end
local function click(V, sq) local x, y = at(V, sq); V:Press(x, y, "LeftButton"); V:Release(x, y) end
local function drag(V, a, b)
  local x, y = at(V, a); local x2, y2 = at(V, b)
  V:Press(x, y, "LeftButton"); V:Move((x + x2) / 2, (y + y2) / 2); V:Move(x2, y2); V:Release(x2, y2)
end
-- the computer's answer (the driver runs on frames)
local function answer() for _ = 1, 400 do if not (CP.cur and CP.cur.thinking) then return true end; _update(0.05) end; return false end
local function shown(t) local n = 0; for _, x in ipairs(t) do if x:IsShown() then n = n + 1 end end; return n end
local function press(b) b.scripts.OnClick(b, "LeftButton") end
local function bar(V) return V.mode == "compact" and V.barCompact or V.barFull end
local function side(V) return V.mode == "compact" and V.sideCompact or V.sideFull end
'''

def run(lua, body, what):
    r = lua.execute(PRE + body + "\nreturn table.concat(fails, '\\n')")
    if r: raise AssertionError(what + ":\n" + r)

def check(seed, load_addon):
    for compact in (False, True):
        lua = load_addon()
        lua.execute("math.randomseed(%d)" % seed)
        run(lua, BODY % {"compact": "true" if compact else "false"}, "compact" if compact else "full")
    lua = load_addon()
    run(lua, OTHER, "panels")

BODY = r'''
local win, cv, V = open(%(compact)s)
ck(V and V.root:IsVisible(), "the chess view shows")
ck(cv:Height() == (%(compact)s and 778 or 554), "the Casino's height for chess")
ck(V.mode == (%(compact)s and "compact" or "full"), "the layout follows the window")
ck(side(V):IsShown() or V.setupOpen, "the side for this layout")
ck(V.setupOpen and V.setup:IsShown(), "no game yet: the New game panel opens by itself")
-- start through the panel: level 1, white, unrated
T:ChessData().opts.level = 1; T:ChessData().opts.color = "w"; T:ChessData().opts.rated = false
press(V.setup.pages.cpu.start)
ck(CP.cur and CP.cur.kind == "cpu" and CP.cur.level == 1 and CP.cur.color == "w", "Start: a game against level 1 as white")
ck(not V.setup:IsShown() and side(V):IsShown(), "the panel closes, the side shows")
local g = CP.cur.g
-- click then click
click(V, "e2")
ck(V.sel == "e2" and V.selTex:IsShown(), "e2 selected")
ck(shown(V.dots) == 2 and shown(V.rings) == 0, "two dots for the pawn (e3, e4)")
click(V, "e4")
ck(g:Ply() == 1 and g:PieceAt("e4") == "wP", "e2-e4 played by clicks")
ck(V.lastA:IsShown() and V.lastB:IsShown(), "the last move lit")
ck(answer() and g:Ply() == 2, "the computer answered")
ck(side(V).rows[1].w:GetText() == "e4" and side(V).rows[1].b:GetText() ~= "", "the move list: 1. e4 ...")
-- the other side's piece, an empty square, an illegal square: nothing
local fen = g:FEN()
click(V, "e7"); ck(V.sel == nil and g:FEN() == fen, "black's piece can't be picked")
click(V, "e5"); ck(V.sel == nil, "an empty square picks nothing")
click(V, "b1"); ck(V.sel == "b1" and shown(V.dots) + shown(V.rings) == 2, "the knight: two squares")
click(V, "b4"); ck(g:FEN() == fen and V.sel == nil, "an illegal square: no move")
click(V, "g1"); click(V, "g1"); ck(V.sel == nil, "a second click puts the piece down")
-- drag
drag(V, "g1", "f3")
ck(g:PieceAt("f3") == "wN" and g:Ply() == 3, "g1-f3 by dragging")
ck(not V.dragTex:IsShown(), "the dragged piece is put down")
answer()
-- a drag to an illegal square slides back
fen = g:FEN()
drag(V, "f3", "f6"); ck(g:FEN() == fen, "a drop on an illegal square changes nothing")
-- Undo and Hint (unrated)
ck(bar(V).B.undo:IsShown() and (bar(V).B.undo.chessOn ~= false) and (bar(V).B.hint.chessOn ~= false), "Undo and Hint in an unrated game")
local ply = g:Ply()
press(bar(V).B.undo)
ck(CP.cur.g:Ply() == ply - 2, "Undo takes back your move and the answer")
press(bar(V).B.hint)
for _ = 1, 200 do if CP.cur.hint then break end; _update(0.05) end
ck(CP.cur.hint and V.hintA:IsShown() and V.hintB:IsShown(), "Hint shows a move")
ck(CP.cur.hints == 1, "the hint is counted")
-- flip: the board turns and so do the clicks
press(bar(V).B.flip)
ck(V.flip, "flipped")
local x, y = V:SqXY("a1")
ck(x >= 390 and y < 60, "a1 is at the top right when flipped")
ck(V:SqAt(x + 27, y + 27) == "a1", "a click there is a1")
ck(V.files[1]:GetText() == "h" and V.ranks[1]:GetText() == "1", "the labels turned too")
g = CP.cur.g
click(V, "d2"); click(V, "d4")
ck(g:PieceAt("d4") == "wP", "a move on the flipped board")
answer()
press(bar(V).B.flip)
ck(not V.flip, "flipped back")
-- the promotion picker
T:ChessNewCpu(1, "w", false, { fen = "1n5k/P7/8/8/8/8/8/K7 w - - 0 1" })
T.ChessAI.Cancel(); CP.cur.thinking = false
frames(2)
g = CP.cur.g
click(V, "a7")
ck(V.sel == "a7" and shown(V.dots) == 1 and shown(V.rings) == 1, "a7: one move forward, one capture (a promotion is one mark)")
click(V, "a8")
ck(V.promo:IsShown() and g:Ply() == 0, "the picker opens, no move yet")
ck(V.promo.btns[1].kind == "q", "the queen first")
V:Press(5, 5, "LeftButton")
ck(not V.promo:IsShown() and g:Ply() == 0, "a click elsewhere closes it")
drag(V, "a7", "b8")
ck(V.promo:IsShown(), "dragging to the last rank opens it too")
V:Promote("n")
ck(g:PieceAt("b8") == "wN" and g:Ply() == 1, "promoted to a knight (with a capture)")
ck(side(V).rows[1].w:GetText() == "axb8=N", "the move list says axb8=N: " .. tostring(side(V).rows[1].w:GetText()))
answer()
-- check is lit
T:ChessNewCpu(1, "w", false, { fen = "4k3/8/8/8/8/8/8/R3K3 w - - 0 1" })
T.ChessAI.Cancel(); CP.cur.thinking = false
click(V, "a1"); click(V, "a8")
ck(V.checkTex:IsShown(), "the king in check is lit")
T.ChessAI.Cancel(); CP.cur.thinking = false
-- a rated game: no Undo or Hint, New game is locked after 2 moves
ck(T:ChessResign() ~= nil, "resign the test game")
frames(2)
ck(V.banner:IsShown() and V.banner.title:GetText() == "You lose", "the result banner")
local ok = T:ChessNewCpu(2, "w", true)
ck(ok and CP.cur.rated, "a rated game")
frames(2)
ck(not bar(V).B.undo:IsShown() and not bar(V).B.hint:IsShown(), "no Undo or Hint when rated")
ck(T:ChessUndo() == false and T:ChessHint() == false, "and the calls refuse")
click(V, "e2"); click(V, "e4"); answer()
ck(not (bar(V).B.new.chessOn ~= false), "New game locked in a rated game")
-- the buttons fit their layout
for _, k in ipairs(V:ButtonList()) do
  local b = bar(V).B[k]
  local l, r, top, bot = b:GetLeft(), b:GetRight(), b:GetTop(), b:GetBottom()
  local rl, rr, rt, rb = V.root:GetLeft(), V.root:GetRight(), V.root:GetTop(), V.root:GetBottom()
  if l and rl then ck(l >= rl - 1 and r <= rr + 1 and bot >= rb - 1 and top <= rt + 1, "button " .. k .. " inside the view") end
end
T:ChessResign()
-- a timed game against yourself (test tool): the clocks
ck(T:ChessSelfGame(5), "a game against yourself")
frames(2)
ck(side(V).me.clock:IsShown() and side(V).opp.clock:IsShown(), "both clocks")
ck(side(V).me.clock:GetText() == "5:00", "5:00 on the clock: " .. tostring(side(V).me.clock:GetText()))
click(V, "e2"); click(V, "e4")
ck(CP.cur.g:Ply() == 1, "you play white")
click(V, "e7"); click(V, "e5")
ck(CP.cur.g:Ply() == 2, "and black (both sides are yours)")
frames(40, 0.25)
ck(side(V).me.clock:GetText() == "4:50", "white's clock runs after the second move: " .. tostring(side(V).me.clock:GetText()))
T:ChessResign(); frames(2)
'''

OTHER = r'''
local win, cv, V = open(false)
-- the panels
V:OpenSetup("ratings")
ck(V.setup:IsShown() and V.setup.pages.ratings:IsShown(), "the leaderboard")
T.db.ui.shareDev = false
V:RefreshSetup()
ck(V.setup.pages.ratings.heard:GetText():find("Leaderboard"), "not shared: asks to join the leaderboard")
T:ChessData().opts.board = 5; V:RefreshSetup()
ck(V.setup.pages.ratings.title:GetText():find("Barn cat"), "level 5's board")
press(V.setup.pages.ratings.levels[6])
ck(T:ChessData().opts.board == 6, "level 6's button")
V:OpenSetup("player")
ck(V.setup.pages.player:IsShown() and V.setup.pages.player.none:IsShown(), "nobody in the group: type a name")
ck(not (V.setup.pages.player.go.chessOn ~= false), "no name: no challenge")
V.nameBox:SetText("Bob")
V:RefreshSetup()
ck(V.setup.pages.player.go.chessOn ~= false, "a name: Challenge")
press(V.setup.pages.player.go)
ck(CP.net and CP.net.state == "asking", "the challenge went out")
ck(V.setup.pages.player.state:GetText():find("Waiting for Bob"), "waiting for Bob")
press(V.setup.pages.player.withdraw)
ck(CP.net.state == "over", "withdrawn")
-- an invite: the notice over the screen cat, Accept opens the board
_fire("CHAT_MSG_ADDON", "TapCatFvr", "C1;1;abc123;Kittyhawk;5;w;1250;4", "WHISPER", "Zed-Forever", "", 0, 0, "", 0)
local p = _G.TapCatForeverChessPrompt
ck(CP.net and CP.net.state == "invited" and p and p:IsShown(), "the challenge notice shows")
ck(p and p.text:GetText():find("Zed challenges you to chess"), "it says who")
press(p.yes)
ck(CP.net.state == "play" and CP.cur == CP.net and CP.net.color == "b", "accepted: you play black")
ck(not p:IsShown(), "the notice goes")
ck(V:Flipped(), "black plays from the top: the board is turned")
ck(V:ButtonList()[1] == "resign" and V:ButtonList()[2] == "draw", "Resign and Offer draw against a player")
T:ChessResign()
-- /tcf chess opens it
win:SelectTab(win.TAB_GEAR or 1)
T.casinoView:SetView("slots")
SlashCmdList.TAPCATFOREVER("chess")
ck(T.casinoView.view == "chess" and T.casinoView:Section() == "party" and V.root:IsVisible(), "/tcf chess opens the board, in Party Games")
'''
