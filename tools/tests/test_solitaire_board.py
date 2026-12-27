# Solitaire's realm boards (1.9.3, UI_Solitaire.lua's Leaderboard tab, Leaderboard.lua TCF:LeaderboardSolBoard and field
# 10, Solitaire.lua s.bests). The view: the side board's Leaderboard button and the compact row's open the
# Collection on its Leaderboard tab, in both window sizes; the six boards (today's Daily Deal, fastest Easy, Classic
# and Hard, best win streak, Solitaire level) each in order and formatted (m:ss, plain numbers with commas), the top
# 10, your own row, your place under the list when you are further down (or how to get on the board), how many
# players the board heard from, the rows made once and reused, everything fitting the panel in both sizes, plain
# text. Ties share a place and go by name (your own row gets no edge). Not sharing: only your own row (no place), the
# realm's players stay hidden as on the Leaderboard tab, one line says how to join, and nothing is sent; a new record
# goes out soon after joining. The data: field 10 round trip, a 1.9.2 client (its real Leaderboard.lua from b599ffb)
# reads a new message and skips field 10, a 1.9.2 message read by this version has no bests, every bound refused
# (sender and reader, the streak and the Classic and Hard records against field 9's wins), the full copy of an L2 a
# 1.9.2 client passed on without field 10 taken, a bad saved field 10 dropped on its own, an edited save's impossible
# record dropped, only fair wins write records (a test boost, a game that didn't replay or a game seen in an earlier
# session never does), Hint and Undo add their seconds, the clean win streak, the account's other characters don't
# send it, and the test boost's sample players are never saved, sent or passed on.
# Run on its own:  python3 /tmp/.../run_one.py <repo> <seed> solitaire_board
import importlib.util, os, subprocess, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")


def _harness():
    m = sys.modules.get("__main__")
    if m is not None and hasattr(m, "LB_CLIENT") and hasattr(m, "est_width"):
        return m
    h = importlib.util.spec_from_file_location("th_board", os.path.join(ROOT, "tools", "test_harness.py"))
    mod = importlib.util.module_from_spec(h); h.loader.exec_module(mod)
    return mod


PRE = r'''
local T = TapCatForever
local S = T.Sol
local fails = {}
local function ck(c, m) if not c then fails[#fails + 1] = tostring(m) end end
local function plainText(s) return type(s) ~= "string" or (not s:find("!") and not s:find("\226\128\148")) end
local function open(compact)
  if compact then T.db.ui.winCompact = true; T.db.ui.compactMenu = true end
  if not T.window or not T.window:IsShown() then T:ToggleWindow() end
  local win = T.window
  win:SelectTab(win.TAB_CASINO)
  if win.ApplyLayout then win:ApplyLayout() end
  T.casinoView:SetView("solitaire")
  return win, T.casinoView, T.solView
end
-- n seconds of the realm clock from srv: the own-name probe (N1) echoes back as the game does; the leaderboard's
-- messages are returned
local function pump(n, srv)
  local got = {}
  for i = 1, n do
    _tick(1, srv + i - 1)
    for _, m in ipairs(_takeOut()) do
      if m[2]:sub(1, 3) == "N1;" then _deliver(m[1], m[2], "Ziggu-Forever", m[3] ~= "CHANNEL" and m[3] or nil)
      elseif ({ ["L1;"] = 1, ["L2;"] = 1, ["R1;"] = 1, ["X1;"] = 1 })[m[2]:sub(1, 3)] then got[#got + 1] = m[2] end
    end
  end
  return got
end
local function txt(fs) return fs and fs.text or fs and fs.GetText and fs:GetText() or "" end
-- a fair won game of a mode, as SolWin sees it: the moves and clock of a real game
local function fairWin(key, secs, moves, more)
  local s = T:SolData()
  local g = { seed = 1073741999, draw = S.MODES[key].draw, mv = string.rep("SWa", moves), t = secs, undo = 0, hint = 0, fin = 0, rd = 0,
    started = true, moved = true, t0 = GetServerTime() - secs }
  for k, v in pairs(more or {}) do g[k] = v end
  s.games[key] = g
  S.live[key] = S.Solved(g.seed, g.draw)
  S.live[key].rec = g
  S.live[key].mv = {}
  return T:SolWin(key)
end
'''


def run(lua, body):
    r = lua.execute(PRE + body + "\nreturn table.concat(fails, '\\n')")
    if r:
        raise AssertionError("solitaire boards:\n" + r)


def check(seed, load_addon):
    H = _harness()
    _view(load_addon, H)
    _optout(load_addon, H)
    _data(load_addon, H)
    _records(load_addon)
    print("solitaire boards section (the Leaderboard tab of the Solitaire table from the side board and the compact row, six "
          "boards in order and formatted, the top 10, your own row, your place further down, players heard from, rows made once, "
          "both sizes fit, plain text, not sharing: others' boards and how to join, nothing sent; field 10 round trip, a 1.9.2 "
          "client both ways, bounds, an edited save, only fair wins, the clean win streak, one character sends, sample players "
          "never saved or sent): all checks passed")


# ---------------------------------------------------------------- the view
def _view(load_addon, H):
    lua = load_addon()
    lua.execute('GetServerTime = function() return 20813 * 86400 + 6 * 3600 end')
    run(lua, r'''
      T.db.ui.testMode = true
      T.db.ui.shareDev = true
      local s = T:SolData()
      s.level = 17; s.cnt.gameWins = 640
      s.bests.classic = { s = 171, m = 112 }; s.bests.run = 9
      ck(T:TestBoost("solboard"), "the sample players boost runs")
      ck(#(T.LeaderboardSolFakes() or {}) == 24, "24 sample players")
      local win, cv, V = open(false)
      ck(V.lbBtn and V.lbBtn:IsShown(), "the side board has a Leaderboard button")
      V.lbBtn.scripts.OnClick(V.lbBtn)
      ck(V.collOpen and V.collTab == "board" and V.boardView:IsShown(), "it opens the Collection on its Leaderboard tab")
      ck(not V.backsView:IsShown() and not V.tableView:IsShown() and not V.statsView:IsShown(), "and only that tab")
      ck(txt(V.collTitle) == "Solitaire", "the panel's title: " .. txt(V.collTitle))
      ck(V.collTabs.board and txt(V.collTabs.board) == "Leaderboard", "a Leaderboard tab next to the others")
      -- the six boards, each in order and formatted
      local rowsBefore = V.boardRows
      local rowRefs = {}
      for i, r in ipairs(V.boardRows) do rowRefs[i] = r end
      local want = { daily = "Today's Daily Deal", easy = "Fastest win: Easy", classic = "Fastest win: Classic", hard = "Fastest win: Hard",
        streak = "Best win streak: Classic and Hard", level = "Solitaire level" }
      ck(#V.boardBtns == 6, "six board buttons")
      for _, b in ipairs(V.boardBtns) do
        b.scripts.OnClick(b)
        local kind = b.key
        ck(V.boardKind == kind and txt(V.boardHead) == want[kind], kind .. ": the heading " .. txt(V.boardHead))
        local list = V.boardList
        local asc = T.LB_SOL_KINDS[kind].asc
        for i = 2, #list do
          local a, c = list[i - 1], list[i]
          local okOrder = asc and (a.val < c.val or (a.val == c.val and (a.sub or 0) <= (c.sub or 0)))
            or (not asc and (a.val > c.val or (a.val == c.val and (a.sub or 0) >= (c.sub or 0))))
          ck(okOrder, kind .. ": in order at " .. i .. " (" .. a.val .. ", " .. c.val .. ")")
          local tie = a.val == c.val and (kind == "streak" or (a.sub or 0) == (c.sub or 0))
          ck(c.rank == (tie and a.rank or i), kind .. ": places count up, a tie shares one (" .. i .. ": " .. c.rank .. ")")
        end
        local shown = 0
        for i, row in ipairs(V.boardRows) do
          if row:IsShown() and list[i] then
            shown = shown + 1
            ck(txt(row.rank) == tostring(list[i].rank), kind .. ": rank " .. txt(row.rank))
            local v = txt(row.val)
            if asc then ck(v:match("^%d+:%d%d$") and v == T.SolClock(list[i].val), kind .. ": a time as m:ss: " .. v)
            else ck(v == T.Commas(list[i].val), kind .. ": a plain number: " .. v) end
            ck(not txt(row.name):find("%-"), kind .. ": a short name on your realm: " .. txt(row.name))
          end
        end
        ck(shown == math.min(10, #list), kind .. ": the top 10 show: " .. shown .. " of " .. #list)
        for _, fs in ipairs({ V.boardHead, V.boardDesc, V.boardYou, V.boardHeard, V.boardJoin }) do ck(plainText(txt(fs)), kind .. ": plain text: " .. txt(fs)) end
        ck(txt(V.boardHeard):find("^Heard from 24 players on your realm so far%."), kind .. ": players heard from: " .. txt(V.boardHeard))
        ck(txt(V.boardJoin) == "", kind .. ": no join line when sharing")
      end
      -- your own row: Classic, in the top 10, highlighted (your name), nothing under the list
      V.boardKind = "classic"; V:RefreshBoard()
      local me
      for _, r in ipairs(V.boardList) do if r.self then me = r end end
      ck(me and me.val == 171 and me.sub == 112, "my Classic row")
      ck(me and me.rank <= 10 and txt(V.boardRows[me.rank].name) == me.short, "my row in the top 10 shows my name")
      ck(txt(V.boardYou) == "", "nothing under the list when I am in the top 10: " .. txt(V.boardYou))
      -- further down: the win streak board puts me 11th (sample streaks reach 16; Marmalade ties my 9, and I am Kittyhawk, so I go first by name)
      V.boardKind = "streak"; V:RefreshBoard()
      me = nil
      for _, r in ipairs(V.boardList) do if r.self then me = r end end
      ck(me and me.rank == 11, "my streak is below the top 10: " .. tostring(me and me.rank))
      local nib
      for _, r in ipairs(V.boardList) do if r.short == "Marmalade" then nib = r end end
      local dump = {}
      for _, r in ipairs(V.boardList) do dump[#dump + 1] = r.rank .. ":" .. r.short .. "=" .. r.val end
      ck(nib and nib.val == 9 and nib.rank == 11, "a tie shares the place: " .. table.concat(dump, " "))
      ck(me.short == "Kittyhawk" and V.boardList[11] == me and V.boardList[12] == nib, "and goes by name, mine no different")
      ck(me and txt(V.boardYou) == string.format("Your place: %d of %d, 9 wins in a row", me.rank, #V.boardList), "my place under the list: " .. txt(V.boardYou))
      for i = 1, 10 do ck(not V.boardList[i].self, "not in the top 10 rows") end
      -- no value on a board: how to get on it
      V.boardKind = "hard"; V:RefreshBoard()
      ck(txt(V.boardYou) == "Win a game of Hard to get on this board.", "how to get on Hard: " .. txt(V.boardYou))
      ck(txt(V.boardDesc):find("A Hint adds 15 seconds and an Undo 5"), "the fastest wins say what Hint and Undo cost: " .. txt(V.boardDesc))
      V.boardKind = "daily"; V:RefreshBoard()
      ck(txt(V.boardYou) == "Win today's Daily Deal on your first try to get on this board.", "and on the Daily Deal: " .. txt(V.boardYou))
      -- the level board: mine is always there, ties to more wins
      V.boardKind = "level"; V:RefreshBoard()
      me = nil
      for _, r in ipairs(V.boardList) do if r.self then me = r end end
      ck(me and me.val == 17 and me.sub == 640, "my level row")
      -- a level 1 player who never won isn't on the level board (as field 9), and is told how to get on it
      local lv, gw = s.level, s.cnt.gameWins
      s.level, s.cnt.gameWins = 1, 0
      V:RefreshBoard()
      me = nil
      for _, r in ipairs(V.boardList) do if r.self then me = r end end
      ck(not me and txt(V.boardYou) == "Win a game of Classic or Hard to get on this board.", "no level row before a win: " .. txt(V.boardYou))
      s.level, s.cnt.gameWins = lv, gw
      V:RefreshBoard()
      -- rows were made once: the same frames after every board
      ck(V.boardRows == rowsBefore and #V.boardRows == 10, "the same row list")
      for i, r in ipairs(V.boardRows) do ck(rowRefs[i] == r, "row " .. i .. " reused") end
      ck(not (V.boardView.scripts and V.boardView.scripts.OnUpdate), "no OnUpdate on the board")
      -- an empty board: one line, no rows
      T.LeaderboardSolFakes(false)
      V.boardKind = "hard"; V:RefreshBoard()
      ck(txt(V.boardRows[1].name) == "No one on this board yet." and not V.boardRows[2]:IsShown(), "an empty board says so")
      ck(txt(V.boardHeard):find("^Heard from no players"), "heard from no one: " .. txt(V.boardHeard))
      -- the sample players again, and the compact window: its own Leaderboard button
      T:TestBoost("solboard")
      V:ShowCollection(false)
      win, cv, V = open(true)
      ck(V.mode == "compact", "the compact table")
      ck(V.cbtns.board and V.cbtns.board:IsShown(), "the compact row has a Leaderboard button")
      V.cbtns.board.scripts.OnClick(V.cbtns.board)
      ck(V.collOpen and V.collTab == "board" and V.boardView:IsShown(), "it opens the Leaderboard tab")
      V.boardKind = "streak"; V:RefreshBoard()
      ck(txt(V.boardYou):find("^Your place: "), "compact: my place too")
      V:ShowCollection(false)
      -- the Collection button still opens the tab it was on, and Card backs by default for a new view
      V:ShowCollection(true)
      ck(V.collTab == "board", "the Collection remembers its tab")
      T.LeaderboardSolFakes(false)
    ''')
    # everything fits the panel, in both sizes: buttons in the row, the rows above the notes, the notes inside, and the
    # longest texts in their room (est_width: a generous width of GameFontNormal, scaled to the size used)
    lay = lua.eval("TapCatForever.SOL_BOARD_LAY")
    boards = lua.eval("TapCatForever.SOL_BOARDS")
    def w(text, size): return H.est_width(text) * size / 12.0
    PW = 854
    heard = "Heard from 1,000 players on your realm so far. The boards fill as players with TapCatForever meet you in a party, raid or guild."
    join = "You are not on these boards yet. To join, turn on Share my cat's progress in Settings > Help and info, or join from the Leaderboard tab."
    for mode, PH in (("full", 440), ("compact", 664)):
        L = lay[mode]
        n = len(list(boards.values()))
        ck(n * (L.btnW + 6) - 6 <= PW - 20, "%s: the six board buttons fit the panel" % mode)
        for bd in boards.values():
            ck(w(bd[2], L.btnFont or 12) <= L.btnW - 10, "%s: %r fits its button" % (mode, bd[2]))
            ck(w(bd[3], L.head) <= L.w, "%s: heading %r fits" % (mode, bd[3]))
            ck(w(bd[4], L.desc) <= PW - (PW - L.w) // 2 - 20, "%s: description %r fits one line" % (mode, bd[4]))
        ck(L.btnY + L.btnH < L.headY, "%s: the buttons above the heading" % mode)
        ck(L.descY + L.desc + 4 <= L.colY and L.colY + L.col + 2 <= L.rowY, "%s: heading, description, column names in turn" % mode)
        rows_end = L.rowY + 10 * L.rowH
        ck(rows_end + L.you + 4 <= L.heardY, "%s: my place fits between the rows and the notes" % mode)
        lines = 1 if w(heard, L.heard) <= PW - 40 else 2
        jl = 1 if w(join, L.heard) <= PW - 40 else 2
        bottom = L.heardY + lines * (L.heard + 3) + 6 + jl * (L.heard + 3)
        ck(bottom <= PH - 10, "%s: the notes end inside the panel (%d of %d)" % (mode, bottom, PH))
        ck(L.nameX + w("Frostwhisker-Forever", L.row) <= L.valR - 130, "%s: a long name fits its column" % mode)
    # the compact button row: seven buttons inside the 870 px box, each word inside its button
    row = lua.eval("TapCatForever.SOL_COMPACT_ROW")
    total = 0
    for it in row.values():
        total += it[3] + 6
        ck(w(it[2], 20) <= it[3] - 10, "compact: %r fits its %d px button" % (it[2], it[3]))
        ck(lua.eval("TapCatForever.solView.cbtns.%s.text" % it[1]) == it[2], "compact: the %s button" % it[1])
    ck(len(list(row.values())) == 7 and total - 6 <= 870 - 20, "compact: the seven buttons fit the row: %d" % (total - 6))


def ck(c, m):
    if not c:
        raise AssertionError("solitaire boards: " + m)


# ---------------------------------------------------------------- not sharing
def _optout(load_addon, H):
    lua = load_addon(login=False)
    lua.execute(H.LB_CLIENT)
    lua.execute('_charName = "Ziggu"; _srv = 20813 * 86400 + 7200; _fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    lua.execute('TapCatForever.db.class = "MAGE"')
    run(lua, r'''
      -- what this account heard while it shared before stays saved, but isn't shown while not sharing: only my own
      -- row (no place), and how to join
      local b = T.LeaderboardBoard(true)
      local x = { lv = { 1, 1, 1, 1, 1, 1, 1, 1, 1 }, g = 1, sk = { 1, 1, 1, 1, 1, 1, 1 }, sol = { 9, 40, 0, 0, 0 }, solb = { 0, 0, 200, 120, 0, 0, 4 } }
      b.e["alpha-forever"] = { n = "Alpha-Forever", c = "MAGE", l = 20, t = 10, a = 1, z = 1, v = "2.0.0", ts = _srv, d = true, x = x, xts = _srv }
      _optIn(false)
      local s = T:SolData()
      s.bests.classic = { s = 150, m = 100 }; s.cnt.gameWins = 5
      local win, cv, V = open(false)
      V:ShowCollection(true, "board")
      V.boardKind = "classic"; V:RefreshBoard()
      local names = {}
      for _, r in ipairs(V.boardList) do names[#names + 1] = r.self and "me" or r.n end
      ck(#V.boardList == 1 and V.boardList[1].self, "only my row: " .. table.concat(names, ","))
      ck(select(2, T:LeaderboardSolBoard("classic")) == 0, "heard from no one while not sharing")
      ck(txt(V.boardRows[1].name) == "You (not shared)", "my row says it isn't shared: " .. txt(V.boardRows[1].name))
      ck(txt(V.boardRows[1].rank) == "" and not V.boardRows[2]:IsShown(), "no place for it, no other rows")
      ck(txt(V.boardYou) == "" and txt(V.boardHeard) == "", "no place line, no heard line: " .. txt(V.boardYou) .. "|" .. txt(V.boardHeard))
      ck(txt(V.boardJoin):find("^Join to see your realm's players here") and txt(V.boardJoin):find("Share my cat's progress in Settings > Help and info")
        and txt(V.boardJoin):find("Leaderboard tab"), "how to join: " .. txt(V.boardJoin))
      ck(plainText(txt(V.boardJoin)), "plain text")
      -- nothing of mine on a board: one line that the realm shows once I join
      V.boardKind = "hard"; V:RefreshBoard()
      ck(#V.boardList == 0 and txt(V.boardRows[1].name) == "Your realm's players show here once you join.", "an empty board while not sharing: " .. txt(V.boardRows[1].name))
      -- the sample players are the realm's too: hidden while not sharing
      T.db.ui.testMode = true
      T:TestBoost("solboard")
      ck(#T:LeaderboardSolBoard("classic") == 1, "no sample players while not sharing")
      T.LeaderboardSolFakes(false)
      T.db.ui.testMode = false
      -- nothing goes out: not my summary, not field 10, even after a fair win and a long while
      _takeOut()
      fairWin("hard", 300, 90)
      local out = pump(1800, _srv)
      ck(#out == 0, "nothing is sent while not sharing: " .. table.concat(out, " | "))
      -- joining: then my field 10 goes out with my summary
      _optIn(true)
      local sent
      local all = pump(300, _srv + 1800)
      for _, m in ipairs(all) do if m:find("^L2;Ziggu%-Forever;") then sent = m end end
      ck(sent and sent:find(";0%.0%.150%.100%.300%.90%.1$"), "after joining my bests go out as field 10: " .. tostring(sent))
      -- the realm's players show again
      V:ShowCollection(true, "board"); V.boardKind = "classic"; V:RefreshBoard()
      ck(#V.boardList == 2 and txt(V.boardRows[1].rank) == "1" and txt(V.boardHeard):find("^Heard from 1 player "), "joined: the realm again: " .. txt(V.boardHeard))
      -- a new record goes out soon (a big change), not only with the regular summary 12 to 15 minutes on
      fairWin("hard", 250, 90)
      sent = nil
      for _, m in ipairs(pump(420, _srv + 2100)) do if m:find("^L2;Ziggu%-Forever;") then sent = m end end
      ck(sent and sent:find(";0%.0%.150%.100%.250%.90%.2$"), "a new record goes out within a few minutes: " .. tostring(sent))
    ''')


# ---------------------------------------------------------------- the message
def _old_leaderboard():
    try:
        return subprocess.check_output(["git", "-C", ROOT, "show", "b599ffb:Leaderboard.lua"], stderr=subprocess.DEVNULL).decode("utf-8")
    except Exception:
        return None


def _data(load_addon, H):
    lua = load_addon(login=False)
    lua.execute(H.LB_CLIENT)
    lua.execute('_charName = "Ziggu"; _srv = 20813 * 86400 + 7200; _fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    lua.execute('TapCatForever.db.class = "MAGE"')
    lua.execute("_optIn(true)")
    old = _old_leaderboard()
    if old:
        # the real 1.9.2 Leaderboard.lua, in a namespace of its own over this one (its reads fall through to this addon)
        lua.globals()._oldsrc = old
        lua.execute('''local ns = setmetatable({}, { __index = TapCatForever })
          local f = assert(loadstring(_oldsrc, "@Leaderboard-1.9.2.lua"))
          f("TapCatForever", ns)
          _old = ns''')
    else:
        print("solitaire boards: git history not found, the 1.9.2 client is checked by cutting the message instead")
    run(lua, r'''
      local D = math.floor(_srv / 86400)
      local base = { lv = { 1, 1, 1, 1, 1, 1, 1, 1, 1 }, g = 1000, sk = { 1, 1, 1, 1, 1, 1, 1 }, sol = { 12, 87, D, 134, 118 } }
      local function with(solb) local x = {}; for k, v in pairs(base) do x[k] = v end; x.solb = solb; return x end
      -- round trip
      local e = { n = "Ziggu-Forever", xts = _srv, x = with({ 133, 90, 171, 112, 300, 90, 9 }) }
      local text = T.LeaderboardExtraText(e)
      ck(text and text:match(";12%.87%." .. D .. "%.134%.118;133%.90%.171%.112%.300%.90%.9$") and #text <= 250, "field 10 after field 9: " .. tostring(text))
      local n, ts, x = T.LeaderboardParseExtra(text)
      ck(n == "Ziggu-Forever" and x and x.sol and x.solb and x.solb[3] == 171 and x.solb[7] == 9, "read back")
      ck(T.LeaderboardParseExtra(text .. ".5.5") ~= nil and select(3, T.LeaderboardParseExtra(text .. ".5.5")).solb[7] == 9, "more numbers from a later version are skipped")
      ck(select(3, T.LeaderboardParseExtra(text .. ";1.2.3")).solb ~= nil, "a later field 11 is skipped")
      -- without bests, no field 10 (the 1.9.2 message as it was)
      local plain = T.LeaderboardExtraText({ n = "Ziggu-Forever", xts = _srv, x = with(nil) })
      ck(plain:match(";12%.87%." .. D .. "%.134%.118$"), "no bests, no field 10: " .. plain)
      -- a 1.9.2 client reads the new message and skips field 10; this version reads a 1.9.2 message without bests
      if _old then
        local on, ots, ox = _old.LeaderboardParseExtra(text)
        ck(on == "Ziggu-Forever" and ox and ox.sol and ox.sol[4] == 134 and ox.solb == nil, "the 1.9.2 parser reads field 9 and skips field 10")
        local oldText = _old.LeaderboardExtraText({ n = "Ziggu-Forever", xts = _srv, x = with({ 133, 90, 171, 112, 300, 90, 9 }) })
        ck(oldText == plain, "a 1.9.2 client sends no field 10: " .. tostring(oldText))
        local _, _, nx = T.LeaderboardParseExtra(oldText)
        ck(nx and nx.sol and nx.sol[5] == 118 and nx.solb == nil, "and this version reads its message, without bests")
      else
        local _, _, x9 = T.LeaderboardParseExtra(plain)
        ck(x9 and x9.sol and x9.solb == nil, "a message without field 10 has no bests")
      end
      -- bounds: every number of field 10 checked by the reader (the whole field goes, the rest stays)
      local bad = {
        { "under 30 seconds", { 29, 90, 0, 0, 0, 0, 1 } },
        { "fewer than 76 moves on Draw 1", { 120, 75, 0, 0, 0, 0, 1 } },
        { "fewer than 60 moves on Draw 3", { 0, 0, 0, 0, 120, 59, 1 } },
        { "faster than a quarter second a move", { 0, 0, 40, 300, 0, 0, 1 } },
        { "more moves than a game keeps", { 0, 0, 9000, 2501, 0, 0, 1 } },
        { "slower than a day", { 0, 0, 86401, 100, 0, 0, 1 } },
        { "a time without moves", { 0, 0, 200, 0, 0, 0, 1 } },
        { "a streak past 100,000", { 0, 0, 0, 0, 0, 0, 100001 } },
      }
      for _, c in ipairs(bad) do
        local tx = plain .. ";" .. table.concat(c[2], ".")
        local _, _, bx = T.LeaderboardParseExtra(tx)
        ck(bx and bx.sol and bx.solb == nil, "refused: " .. c[1])
        ck(not T.LeaderboardValidSolB(c[2]), "and by the store's check: " .. c[1])
      end
      ck(T.LeaderboardValidSolB({ 0, 0, 0, 0, 60, 60, 0 }), "60 moves on Draw 3 is fine")
      -- against field 9's wins (Classic and Hard): the streak can't pass them, and each Classic or Hard record is a win
      local head = "L2;Bravo-Forever;" .. _srv .. ";1.1.1.1.1.1.1.1.1;1000;1.1.1.1.1.1.1;0.0.0.0.0;0.0;0;"
      local function solbOf(t) local _, _, xx = T.LeaderboardParseExtra(t); return xx and xx.sol and xx.solb end
      ck(not solbOf(head .. "7.1.0.0.0;0.0.0.0.0.0.99999"), "a streak past the wins is refused")
      ck(not solbOf(head .. "7.0.0.0.0;0.0.31.76.31.60.0"), "Classic and Hard records with no wins are refused")
      ck(not solbOf(head .. "7.1.0.0.0;0.0.200.90.400.70.0"), "a Classic and a Hard record need two wins")
      ck(solbOf(head .. "7.2.0.0.0;0.0.200.90.400.70.2"), "two wins: both records and a streak of 2")
      ck(solbOf(head .. "7.0.0.0.0;133.90.0.0.0.0.0"), "an Easy record needs no Classic or Hard win")
      ck(not T.LeaderboardValidSolB({ 0, 0, 0, 0, 0, 0, 5 }, 4) and T.LeaderboardValidSolB({ 0, 0, 0, 0, 0, 0, 4 }, 4), "the store's check too")
      ck(select(3, T.LeaderboardParseExtra(plain .. ";1.2.x")) and select(3, T.LeaderboardParseExtra(plain .. ";1.2.x")).solb == nil, "letters: no bests")
      -- field 10 never travels without field 9: the reader takes it only after a ninth it could read
      local noSol = T.LeaderboardExtraText({ n = "Ziggu-Forever", xts = _srv, x = { lv = base.lv, g = 1, sk = base.sk, solb = { 133, 90, 0, 0, 0, 0, 0 } } })
      ck(not (noSol or ""):find("133%.90"), "no field 10 without field 9: " .. tostring(noSol))
      local bad9 = plain:gsub("12%.87%.", "99.87.") .. ";133.90.0.0.0.0.2"
      local _, _, b9 = T.LeaderboardParseExtra(bad9)
      ck(b9 and b9.sol == nil and b9.solb == nil, "a refused field 9 takes field 10 with it")
      -- a real L2 from a player on the board: their bests go on the Classic board
      local b = T.LeaderboardBoard(true)
      b.e["bravo-forever"] = { n = "Bravo-Forever", c = "MAGE", l = 20, t = 10, a = 1, z = 1, v = "2.0.0", ts = _srv, d = true }
      _deliver(_prefix, "L2;Bravo-Forever;" .. _srv .. ";1.1.1.1.1.1.1.1.1;1000;1.1.1.1.1.1.1;0.0.0.0.0;0.0;0;7.20.0.0.0;0.0.163.101.0.0.5", "Bravo-Forever")
      ck(b.e["bravo-forever"].x and b.e["bravo-forever"].x.solb and b.e["bravo-forever"].x.solb[3] == 163, "a real L2's field 10 is kept")
      local list = T:LeaderboardSolBoard("classic")
      ck(list[1] and list[1].n == "Bravo-Forever" and list[1].val == 163 and list[1].sub == 101, "on the Classic board")
      local st = T:LeaderboardSolBoard("streak")
      ck(st[1] and st[1].val == 5, "and the win streak board")
      ck(#T:LeaderboardSolBoard("hard") == 0, "not on Hard (0.0 is none)")
      _deliver(_prefix, "L2;Bravo-Forever;" .. (_srv + 1) .. ";1.1.1.1.1.1.1.1.1;1000;1.1.1.1.1.1.1;0.0.0.0.0;0.0;0;7.20.0.0.0;0.0.10.101.0.0.5", "Bravo-Forever")
      ck(b.e["bravo-forever"].x.sol and b.e["bravo-forever"].x.solb == nil, "an impossible field 10 in a newer L2: no bests, field 9 kept")
      -- the saved board is checked again at load: an edited field 10 goes, on its own (field 9 and the rest stay)
      b.e["bravo-forever"].x.solb = { 0, 0, 5, 300, 0, 0, 1 }
      T.LeaderboardTest.prune(b, _srv)
      local bx = b.e["bravo-forever"].x
      ck(bx and bx.solb == nil and bx.sol and bx.sol[1] == 7 and bx.g == 1000, "an edited saved field 10 is dropped, and only it")
      bx.solb = { 0, 0, 200, 120, 0, 0, 21 }
      T.LeaderboardTest.prune(b, _srv)
      ck(bx.solb == nil and bx.sol, "a saved streak past the wins too")
      -- a 1.9.2 client passes on a newer player's L2 without field 10 (same time): the full copy still gets in
      b.e["echo-forever"] = { n = "Echo-Forever", c = "MAGE", l = 20, t = 10, a = 1, z = 1, v = "2.0.0", ts = _srv, d = true }
      local eh = "L2;Echo-Forever;" .. (_srv + 2) .. ";1.1.1.1.1.1.1.1.1;1000;1.1.1.1.1.1.1;0.0.0.0.0;0.0;0;7.20.0.0.0"
      _deliver(_prefix, eh, "Charlie-Forever")
      ck(b.e["echo-forever"].xts == _srv + 2 and b.e["echo-forever"].x.solb == nil, "the cut copy first")
      _deliver(_prefix, eh .. ";0.0.163.101.0.0.5", "Echo-Forever")
      ck(b.e["echo-forever"].x.solb and b.e["echo-forever"].x.solb[3] == 163, "then the full one with the same time")
      _deliver(_prefix, eh, "Charlie-Forever")
      ck(b.e["echo-forever"].x.solb, "and a cut copy again doesn't take the bests away")
      -- ties share a place and go by name; my own row gets no edge (and whoever was heard from first gets none)
      local s0 = T:SolData()
      s0.cnt.gameWins = math.max(s0.cnt.gameWins, 10); s0.bests.run = 5; s0.bests.classic = { s = 163, m = 101 }
      b.e["alpha-forever"] = { n = "Alpha-Forever", c = "MAGE", l = 20, t = 10, a = 1, z = 1, v = "2.0.0", ts = _srv - 5000, d = true,
        x = { lv = base.lv, g = 1, sk = base.sk, sol = { 7, 20, 0, 0, 0 }, solb = { 0, 0, 163, 101, 0, 0, 5 } }, xts = _srv - 5000 }
      for _, k in ipairs({ "streak", "classic" }) do
        local l = T:LeaderboardSolBoard(k)
        local got = {}
        for _, r in ipairs(l) do got[#got + 1] = r.rank .. ":" .. r.short .. (r.self and "(me)" or "") end
        got = table.concat(got, " ")
        ck(got == "1:Alpha 1:Echo 1:Ziggu(me)", k .. ": three tied share 1st, by name: " .. got)
      end
      b.e["alpha-forever"].x.solb = { 0, 0, 163, 120, 0, 0, 5 }
      local l = T:LeaderboardSolBoard("classic")
      ck(l[3] and l[3].short == "Alpha" and l[3].rank == 3, "the same time with more moves: a place further down")
      b.e["alpha-forever"], b.e["echo-forever"] = nil, nil
      -- the account's other characters: field 10 only with field 9, from the one that sends it
      local s = T:SolData()
      s.level = 5; s.bests.classic = { s = 171, m = 112 }; s.cnt.gameWins = 10; s.bests.run = 3
      s.who = T.charKey
      local own = T:LeaderboardOwnExtra()
      ck(own.sol and own.solb and own.solb[3] == 171 and own.solb[7] == 3, "my own field 10")
      local mine = T.LeaderboardExtraText({ n = "Ziggu-Forever", xts = _srv, x = own })
      ck(mine and mine:find(";0%.0%.171%.112%.0%.0%.3$"), "sent after field 9: " .. tostring(mine))
      local realKey = T.charKey
      T.charKey = "Altcat-Forever"
      own = T:LeaderboardOwnExtra()
      local alt = T.LeaderboardExtraText({ n = "Altcat-Forever", xts = _srv, x = own })
      ck(own.solHome and not (alt or ""):find("171%.112"), "another character of the account sends no field 10: " .. tostring(alt))
      local list2 = T:LeaderboardSolBoard("classic")
      local seen = false
      for _, r in ipairs(list2) do if r.self and r.val == 171 then seen = true end end
      ck(seen, "but my own row still shows there")
      T.charKey = realKey
      -- the sample players: never saved, never sent, never passed on
      T.db.ui.testMode = true
      ck(T:TestBoost("solboard"), "the sample players")
      ck(#T:LeaderboardSolBoard("classic") > 20, "they show on the boards")
      local function scan(t, seen)
        seen = seen or {}
        if seen[t] then return false end
        seen[t] = true
        for k, v in pairs(t) do
          if type(k) == "string" and k:find("Whiskerton") then return true end
          if type(v) == "string" and v:find("Whiskerton") then return true end
          if type(v) == "table" and scan(v, seen) then return true end
        end
        return false
      end
      ck(not scan(TapCatForeverDB), "not in the saved variables")
      _takeOut()
      local msgs = pump(1500, _srv + 10)
      ck(#msgs > 0, "the summary went out meanwhile")
      for _, m in ipairs(msgs) do
        ck(not m:find("Whiskerton") and not m:find("Mittensa"), "never in a message: " .. m)
      end
      ck(T:TestBoost("solboard") and T.LeaderboardSolFakes() == nil, "the boost again clears them")
    ''')


# ---------------------------------------------------------------- the save's records
def _records(load_addon):
    lua = load_addon()
    lua.execute('GetServerTime = function() return 20813 * 86400 + 6 * 3600 end')
    run(lua, r'''
      local s = T:SolData()
      -- a fair win writes the record, a slower one doesn't, a faster one does; the time is the longer of the clock
      -- and the seconds since the first move
      local out = fairWin("classic", 200, 120)
      ck(out and out.best and s.bests.classic and s.bests.classic.s == 200 and s.bests.classic.m == 120, "a fair win writes my Classic record")
      fairWin("classic", 260, 100)
      ck(s.bests.classic.s == 200, "a slower win doesn't")
      fairWin("classic", 180, 130)
      ck(s.bests.classic.s == 180 and s.bests.classic.m == 130, "a faster one does")
      ck(s.bests.run == 3 and s.bests.runNow == 3, "three fair wins in a row: " .. s.bests.run)
      -- a game that didn't replay: no record, and the clean streak starts over
      local g = { seed = 1073741999, draw = 1, mv = string.rep("SWa", 100), t = 90, undo = 0, hint = 0, fin = 0, rd = 0, started = true, moved = true, void = true }
      s.games.classic = g; S.live.classic = S.Solved(g.seed, 1); S.live.classic.rec = g; S.live.classic.mv = {}
      T:SolWin("classic")
      ck(s.bests.classic.s == 180 and s.bests.runNow == 0 and s.bests.run == 3, "an edited game writes nothing and ends the clean streak")
      -- a test boost: no record, no streak
      T.db.ui.testMode = true
      T:SolSetMode("hard")
      local before = s.bests.hard
      ck(T:TestBoost("solwin"), "the win boost")
      ck(s.bests.hard == before and s.bests.runNow == 0, "a boosted win never posts")
      -- an unfinished game left: the clean streak starts over
      fairWin("hard", 400, 90)
      ck(s.bests.runNow == 1 and s.bests.hard and s.bests.hard.s == 400, "Hard counts")
      local ng = T:SolNewGame("hard")
      T:SolMove("hard", "SWa")
      T:SolNewGame("hard")
      ck(s.bests.runNow == 0 and s.bests.run == 3, "a game left unfinished ends it")
      -- Easy keeps its own record and never touches the streak
      fairWin("easy", 120, 85)
      ck(s.bests.easy and s.bests.easy.s == 120 and s.bests.runNow == 0, "Easy: a record, no streak")
      -- an impossible move count for a time: no record
      fairWin("easy", 40, 400)
      ck(s.bests.easy.s == 120, "faster than a quarter second a move: no record")
      -- Hint and Undo add their seconds, as on the Daily Deal: 60 s with 2 hints and 3 undos is 105 s
      out = fairWin("easy", 60, 85, { hint = 2, undo = 3 })
      ck(out.rec == 105 and s.bests.easy.s == 105, "Hint and Undo add to the record: " .. tostring(out.rec) .. ", " .. s.bests.easy.s)
      out = fairWin("easy", 100, 85, { hint = 1 })
      ck(s.bests.easy.s == 105, "a slower time once a hint is added isn't a record: " .. s.bests.easy.s)
      -- a game seen in an earlier session (saved with no move yet: it may have been played through and closed
      -- without saving) never sets a fastest win; its first move marks it
      T:SolNewGame("classic")
      local gc = s.games.classic
      S.dealtHere.classic = nil   -- (a reload: the deal is from the session before)
      T:SolMove("classic", "SWa")
      ck(gc.late == true, "the first move of a game dealt before marks it")
      local runBefore = s.bests.runNow
      fairWin("classic", 100, 120, { late = true })
      ck(s.bests.classic.s == 180 and s.bests.runNow == runBefore + 1, "a late game: no record, but the streak counts")
      T:SolNewGame("classic")
      T:SolMove("classic", "SWa")
      ck(not s.games.classic.late, "a game dealt in this session isn't late")
      -- an edited save: impossible records go at the next load, the streak can't pass the wins
      s.bests.classic = { s = 12, m = 80 }
      s.bests.hard = { s = 300, m = 40 }
      s.bests.run = 99999
      S.Recheck(); s = T:SolData()
      ck(s.bests.classic == nil and s.bests.hard == nil, "impossible records are dropped")
      ck(s.bests.run <= s.cnt.gameWins, "the streak is at most the wins: " .. s.bests.run .. " of " .. s.cnt.gameWins)
      ck(T:SolBests()[1] == 105 and T:SolBests()[3] == 0, "what is sent: Easy kept, Classic gone")
      -- records with no Classic or Hard win to stand on go too
      s.bests.classic = { s = 200, m = 120 }; s.bests.hard = { s = 400, m = 80 }
      s.cnt.gameWins = 1
      S.Recheck(); s = T:SolData()
      ck(s.bests.classic and s.bests.hard == nil, "one win: one record kept")
      s.cnt.gameWins = 0
      S.Recheck(); s = T:SolData()
      ck(s.bests.classic == nil and s.bests.run == 0, "no win: no Classic or Hard record, no streak")
    ''')
