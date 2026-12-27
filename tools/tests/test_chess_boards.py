# The chess leaderboard (1.10.0): the Chess rating and Vs computer rating boards and one board for each computer
# level, inside the chess view's Leaderboard panel (UI_Chess.lua), shared on the realm in the L3 message and its L4
# (Leaderboard.lua, the chess block) from ChessPlay.lua's numbers.
#   bounds:   CP.BoardOK and CP.RecordOK (a win needs the moves of the shortest mate, 1 s to 10 minutes a move, won +
#             lost + drawn = games, ratings within reach of the results, fair wins never above games played), checked
#             on send (TCF:ChessLeaderStats), on read (the L3 and L4 parsers and merges) and on load (ChessData, prune)
#   records:  only a rated checkmate in a game started and finished in this session (no Undo or Hint, the seeded think,
#             never a test boost or position, never a game brought back from a save after a reload, never too fast;
#             a game put aside for a game with a player comes back live)
#   boards:   the order (rating; fewest moves, then fastest, then most wins), equal numbers share a place, your row
#             and its place when it is below the top 10, no time-based dropping, privacy (not joined: only your row)
#   messages: two clients in a party: the L3 (field 7) and its L4 go out and join on the other side; an old reader
#             (the first L3 parser) still takes the new L3; an old L3 shows without won, lost and drawn and on no level
#             board; an L4 joins only its own L3, once, inside the bounds, on its own read limit
#             a player's own L3 and L4 take the place of ones passed on; chess numbers hours older than the player's
#             L1 go; our own L3 goes again after our summaries stopped for a while; (1.9.3 merge) a 60-day-old row
#             keeps its chess numbers through prune, and a player who took themselves off gets no chess numbers back
#   UI:       the switcher (two rating buttons and eight level buttons), the columns, "Your place", both window sizes,
#             the rows made once
#   samples:  the TestTools boost adds sample players for the session only: never in the save, never in a message
# Run on its own:  python3 /path/to/run_one.py <repo> <seed> test_chess_boards
import sys

def ck(c, m):
    if not c: raise AssertionError(m)

SER = r'''
function _ser(v, seen)
  local t = type(v)
  if t == "string" then return string.format("%q", v) end
  if t == "number" or t == "boolean" then return tostring(v) end
  if t ~= "table" then return "nil" end
  seen = seen or {}
  if seen[v] then return "{}" end
  seen[v] = true
  local parts = {}
  for k, x in next, v do
    local tk = type(k)
    if (tk == "string" or tk == "number") and type(x) ~= "function" then parts[#parts + 1] = "[" .. _ser(k, seen) .. "]=" .. _ser(x, seen) end
  end
  return "{" .. table.concat(parts, ",") .. "}"
end
'''

# the first L3 reader (822c480, Leaderboard.lua parseChess and ChessPlay.lua CP.BoardOK), as an old client has it
OLD = r'''
local floor, abs = math.floor, math.abs
local CP = TapCatForever.ChessPlay
local validName = TapCatForever.LeaderboardValidName
local function RatingOK(r, n)
  r, n = tonumber(r), tonumber(n)
  if not r or not n or r ~= floor(r) or n ~= floor(n) or n < 0 or n > 999999 then return false end
  if r < CP.MIN_RATING or r > CP.MAX_RATING then return false end
  return abs(r - CP.START_RATING) <= CP.K_NEW * n
end
local function validChess(ch)
  if type(ch) ~= "table" or type(ch.w) ~= "table" or type(ch.f) ~= "table" then return false end
  if not (RatingOK(ch.pr, ch.pn) and RatingOK(ch.cr, ch.cn)) then return false end
  local pb = tonumber(ch.pb)
  if not pb or pb ~= floor(pb) or pb < ch.pr or pb > CP.MAX_RATING or abs(pb - CP.START_RATING) > CP.K_NEW * ch.pn then return false end
  for i = 1, 8 do
    local w, f = ch.w[i], ch.f[i]
    if type(w) ~= "number" or type(f) ~= "number" or w ~= floor(w) or f ~= floor(f) or w < 0 or w > 99999 or f < 0 or f > CP.MAX_PLIES then return false end
    if w == 0 and f > 0 then return false end
  end
  return true
end
function _oldParse(text)
  if type(text) ~= "string" or #text > 255 then return nil end
  local n, ts, p, c, w, f = text:match("^L3;([^;|]+);(%d+);([%d%.]+);([%d%.]+);([%d%.]+);([%d%.]+)")
  if not n or not validName(n) then return nil end
  local function nums(sx, k)
    local out = {}
    for v in sx:gmatch("[^%.]+") do out[#out + 1] = tonumber(v) end
    if #out < k then return nil end
    for i = 1, k do if type(out[i]) ~= "number" then return nil end end
    return out
  end
  local pl, cl, wl, fl = nums(p, 3), nums(c, 2), nums(w, 8), nums(f, 8)
  ts = tonumber(ts)
  if not (pl and cl and wl and fl and ts and ts > 0) then return nil end
  local ch = { pr = pl[1], pn = pl[2], pb = pl[3], cr = cl[1], cn = cl[2], w = {}, f = {} }
  for i = 1, 8 do ch.w[i], ch.f[i] = wl[i], fl[i] end
  if not validChess(ch) then return nil end
  return n, ts, ch
end
_OLD_KINDS = { ["L1;"] = true, ["L2;"] = true, ["L3;"] = true, ["R1;"] = true, ["X1;"] = true }
'''

PRE = r'''
local T = TapCatForever
local CP = T.ChessPlay
local fails = {}
local function ck(c, m) if not c then fails[#fails + 1] = tostring(m) end end
local function mk()
  return { pr = 1300, pn = 10, pb = 1320, cr = 1250, cn = 12, pw = 6, pl = 3, pd = 1, cw = 7, cl = 4, cd = 1,
    w = { 2, 1, 0, 0, 0, 0, 0, 0 }, f = { 20, 25, 0, 0, 0, 0, 0, 0 }, s = { 200, 300, 0, 0, 0, 0, 0, 0 }, g = { 5, 4, 3, 0, 0, 0, 0, 0 } }
end
'''

def run(lua, body, what):
    r = lua.execute(PRE + body + "\nreturn table.concat(fails, '\\n')")
    if r: raise AssertionError(what + ":\n" + r)

def check(seed, load_addon):
    _bounds(load_addon)
    _records(load_addon)
    _boards(load_addon)
    _messages(seed, load_addon)
    _ui(load_addon)
    _samples(load_addon)
    print("chess boards section: all checks passed")

# ---------------------------------------------------------------------------- the bounds
def _bounds(load_addon):
    lua = load_addon()
    run(lua, r'''
ck(CP.WIN_MAX == 36 and CP.DRAW_MAX == 16, "a game moves a rating at most 36 (win) or 16 (draw): " .. CP.WIN_MAX .. " " .. CP.DRAW_MAX)
ck(CP.BoardOK(mk()), "the sample numbers pass")
-- a record: the shortest mate (2 moves as Black, 3 as White, 2 when the colour isn't known), 1 s to 10 minutes a move
ck(CP.RecordOK(2, 2, "b") and CP.RecordOK(2, 2) and not CP.RecordOK(2, 9, "w") and CP.RecordOK(3, 9, "w"), "the shortest mate")
ck(not CP.RecordOK(1, 5) and not CP.RecordOK(0, 0), "fewer moves than any mate")
ck(not CP.RecordOK(3, 2) and CP.RecordOK(3, 3), "under a second a move")
ck(not CP.RecordOK(3, 3 * 600 + 1) and CP.RecordOK(3, 1800), "over 10 minutes a move")
ck(not CP.RecordOK(200, 86401) and not CP.RecordOK(2.5, 10) and not CP.RecordOK(-2, 10) and not CP.RecordOK(2, 0 / 0), "whole, bounded numbers")
local bad = {
  { "won + lost + drawn above the games", function(c) c.pw = 7 end },
  { "won + lost + drawn below the games", function(c) c.pl = 2 end },
  { "a rating above what the wins allow", function(c) c.pw, c.pl, c.pd = 1, 9, 0; c.pr, c.pb = 1260, 1260 end },
  { "a rating below what the losses allow", function(c) c.pw, c.pl, c.pd = 9, 1, 0; c.pr = 1140; c.pb = 1320 end },
  { "a best above what the wins allow", function(c) c.pb = 1500 end },
  { "more fair wins than rated wins", function(c) c.cw, c.cl, c.cd = 2, 9, 1 end },
  { "wins above the games against a level", function(c) c.g[1] = 1 end },
  { "more games against the levels than rated games", function(c) c.g[3] = 4 end },
  { "a time without a win", function(c) c.s[4] = 30 end },
  { "a win too fast for its moves", function(c) c.s[1] = 19 end },
  { "a win too slow for its moves", function(c) c.s[1] = 20 * 600 + 1 end },
  { "a win in one move", function(c) c.f[1], c.s[1] = 1, 30 end },
  { "moves without a win", function(c) c.f[5] = 22 end },
  { "a win without moves", function(c) c.w[5], c.g[5], c.g[3] = 1, 1, 2 end },
  { "a broken number", function(c) c.s[2] = 0 / 0 end },
  { "a fraction", function(c) c.g[2] = 4.5 end },
  { "a rating too far from 1,200 for its games", function(c) c.pr, c.pb, c.pw, c.pl, c.pd = 1900, 1900, 10, 0, 0 end },
}
for _, b in ipairs(bad) do local c = mk(); b[2](c); ck(not CP.BoardOK(c), "refused: " .. b[1]) end
-- each optional part on its own
local c = mk(); c.s, c.g = nil, nil; ck(CP.BoardOK(c), "without the L4 part")
c.pw, c.pl, c.pd, c.cw, c.cl, c.cd = nil, nil, nil, nil, nil, nil; ck(CP.BoardOK(c), "without field 7 either (the first L3)")
local c = mk(); c.s = nil; ck(not CP.BoardOK(c), "half an L4 part")
-- the messages check the same: a made-up L3 or L4 is refused on read
local t3, t4 = T.LeaderboardChessTexts("Ann-Forever", mk(), 1000)
ck(t3 == "L3;Ann-Forever;1000;1300.10.1320;1250.12;2.1.0.0.0.0.0.0;20.25.0.0.0.0.0.0;6.3.1.7.4.1", "the L3: " .. tostring(t3))
ck(t4 == "L4;Ann-Forever;1000;200.300.0.0.0.0.0.0;5.4.3.0.0.0.0.0", "the L4: " .. tostring(t4))
local n, ts, ch = T.LeaderboardParseChess(t3)
ck(n == "Ann-Forever" and ts == 1000 and ch.pw == 6 and ch.cd == 1 and ch.f[2] == 25, "the L3 reads back")
ck(T.LeaderboardParseChess(t3 .. ";9.9") ~= nil and T.LeaderboardParseChess(t3 .. ".5.5") ~= nil, "later numbers and fields are skipped")
ck(T.LeaderboardParseChess((t3:gsub(";6%.3%.1%.7", ";6.3.2.7"))) == nil, "won + lost + drawn wrong: refused on read")
ck(T.LeaderboardParseChess((t3:gsub(";6%.3%.1%.7%.4%.1$", ";6.3.1"))) ~= nil, "a field 7 that isn't ours is skipped")
ck(T.LeaderboardParseChess((t3:gsub(";20%.25%.", ";1.25."))) == nil, "a win in one move: refused on read")
ck(T.LeaderboardParseChess((t3:gsub("1250%.12", "1250%.1e3"))) == nil and T.LeaderboardParseChess((t3:gsub("1300%.10", "1300.."))) == nil, "only digits")
local n4, ts4, s, g = T.LeaderboardParseChess4(t4)
ck(n4 == "Ann-Forever" and ts4 == 1000 and s[2] == 300 and g[3] == 3, "the L4 reads back")
ck(T.LeaderboardParseChess4("L4;Ann-Forever;1000;200.300.0.0.0.0.0;5.4.3.0.0.0.0.0") == nil, "an L4 with 7 times")
ck(T.LeaderboardParseChess4("L4;Ann|x-Forever;1000;200.300.0.0.0.0.0.0;5.4.3.0.0.0.0.0") == nil, "a bad name")
-- the longest name still fits in 250 characters (or the message isn't sent)
local long = string.rep("a", 48) .. "-" .. string.rep("b", 48)
local c = mk(); c.pn, c.pw = 999999, 999995; c.cn, c.cw = 999999, 999994
local a, b = T.LeaderboardChessTexts(long, c, 1800000000)
ck((a == nil or #a <= 250) and (b == nil or #b <= 250), "within 250 characters")
''', "bounds")
    print("chess boards: bounds checks passed")

# ---------------------------------------------------------------------------- fair records only
def _records(load_addon):
    lua = load_addon()
    run(lua, r'''
local c = T:ChessData()
local FOOL = { "f2f3", "e7e5", "g2g4", "d8h4" }              -- Black mates in 2
local QUICK = { "e2e4", "f7f6", "d2d4", "g7g5", "d1h5" }    -- White mates in 3
local function play(level, color, rated, moves, time, prep)
  local ok, err = T:ChessNewCpu(level, color, rated)
  if not ok then ck(false, "new game: " .. tostring(err)); return nil end
  local cur = CP.cur
  T.ChessAI.Cancel(); cur.thinking = false
  for i = 1, #moves - 1 do assert(cur.g:Move(moves[i]), moves[i]) end
  cur.myTime, cur.myAt = time, nil
  if prep then prep(cur) end
  local rec, why = T:ChessMove(moves[#moves])
  ck(rec and cur.over and cur.result == "win", "the mate is played: " .. tostring(why))
  return cur
end
local L1, L2 = c.levels[1], c.levels[2]
local cur = play(1, "b", true, FOOL, 9.2)
ck(L1.fw == 1 and L1.bm == 2 and L1.bs == 10 and L1.rg == 1, "a rated mate in 2: the record (2 moves, 10 s): " .. tostring(L1.bm) .. " " .. tostring(L1.bs))
ck(cur.best and cur.best.moves == 2 and cur.best.secs == 10, "a new best on the banner")
ck(c.cpu.rw == 1 and c.cpu.n == 1 and c.cpu.rl == 0, "the rated results")
cur = play(2, "w", true, QUICK, 12)
ck(L2.fw == 1 and L2.bm == 3 and L2.bs == 12, "a rated mate in 3 as White")
cur = play(1, "b", true, FOOL, 20)
ck(L1.fw == 2 and L1.bm == 2 and L1.bs == 10 and not cur.best, "a slower win: one more win, the record stays")
cur = play(1, "b", true, FOOL, 6)
ck(L1.fw == 3 and L1.bs == 6 and cur.best, "a faster one with the same moves: the new record")
-- nothing else makes a record
local function same(what) ck(L1.fw == 3 and L1.bm == 2 and L1.bs == 6, what .. ": no record (" .. L1.fw .. ")") end
local clean0 = L1.clean
cur = play(1, "b", false, FOOL, 30); same("an unrated win")
ck(L1.clean == clean0 + 1 and L1.rg == 3, "an unrated win: a clean win for the achievement, not a rated game")
local rg0, rw0 = L1.rg, c.cpu.rw
cur = play(1, "b", true, FOOL, 1); same("a win too fast (1 s for 2 moves)")
ck(L1.rg == rg0 + 1 and c.cpu.rw == rw0 + 1, "it is still a rated win")
cur = play(1, "b", true, FOOL, 10, function(x) x.undos = 1 end); same("a rated game with an Undo")
cur = play(1, "b", true, FOOL, 10, function(x) x.hints = 1 end); same("a rated game with a Hint")
cur = play(1, "b", true, FOOL, 10, function(x) x.seed = nil end); same("a game without the seeded think")
cur = play(1, "b", true, FOOL, 10, function(x) x.boost = true end); same("a test game")
c.cpu.boost = nil
-- brought back from the save (a /reload): rated, but not played start to finish in one sitting
ck(T:ChessNewCpu(1, "b", true), "a rated game")
T.ChessAI.Cancel(); CP.cur.thinking = false
for i = 1, 3 do CP.cur.g:Move(FOOL[i]) end
CP.cur.myTime, CP.cur.myAt = 4, GetTime() - 3
CP.CpuSave()
CP.cur = nil
-- put aside in this session (a game with a player in between): it comes back live, the time away still counts
ck(CP.CpuRestore() and CP.cur.rated and CP.cur.live and CP.cur.myTime == 4 and CP.cur.myAt and CP.cur.myAt <= GetTime() - 3,
  "put aside in this session: back live, your time running on")
CP.cur = nil
-- after a /reload the save has an earlier session's mark
T:ChessData().cpuGame.sess = "an earlier session"
ck(CP.CpuRestore() and CP.cur.rated and not CP.cur.live, "the saved game comes back, not live")
CP.cur.myTime = 10
rw0 = c.cpu.rw
ck(T:ChessMove("d8h4") and CP.cur.over, "mate after the reload")
same("a game brought back from the save")
ck(c.cpu.rw == rw0 + 1, "it still counts as a rated win")
-- the test boost that wins the game on the board
T.db.ui.testMode = true
ck(T:ChessNewCpu(1, "b", true), "a rated game")
T.ChessAI.Cancel(); CP.cur.thinking = false
ck(T:TestBoost("chessfinish"), "the win boost")
same("the win boost")
ck(T:ChessLeaderStats() == nil, "a boosted rating is never shared")
c.cpu.boost = nil
-- a test position is never rated
local okp, errp = T:ChessNewCpu(1, "w", true, { fen = "k7/8/1K6/8/8/8/7Q/8 w - - 0 1" })
ck(okp and not CP.cur.rated and CP.cur.fromTest, "a test position is never rated: " .. tostring(errp))
T.ChessAI.Cancel(); CP.cur.thinking = false; T:ChessResign()
-- what goes on the realm board
local ch, here = T:ChessLeaderStats()
ck(ch and here and CP.BoardOK(ch), "the account's numbers pass the bounds")
ck(ch.w[1] == 3 and ch.f[1] == 2 and ch.s[1] == 6 and ch.w[2] == 1 and ch.f[2] == 3 and ch.s[2] == 12, "fair wins, moves and times")
ck(ch.g[1] == c.levels[1].rg and ch.cw == c.cpu.rw and ch.cw + ch.cl + ch.cd == ch.cn, "games and results")
-- the save checked on load: a broken record goes, wins never above the games
local l4 = c.levels[4]; l4.fw, l4.rg, l4.bm, l4.bs = 1, 1, 1, 5
local l5 = c.levels[5]; l5.fw, l5.rg, l5.bm, l5.bs = 4, 2, 30, 300
local l6 = c.levels[6]; l6.fw, l6.rg, l6.bm, l6.bs = 1, 1, 20, 5
c.cpu.n, c.cpu.rl = c.cpu.n + 4, c.cpu.rl + 4   -- (the four games added above: rated losses)
c.pvp.rw, c.pvp.rl, c.pvp.rd, c.pvp.w, c.pvp.l, c.pvp.d, c.pvp.n = nil, nil, nil, 3, 2, 1, 6
CP.checked = nil; T:ChessData()
ck(l4.fw == 0 and l4.bm == nil, "a record in one move goes on load")
ck(l5.fw == 2 and l5.bm == 30, "fair wins above the games: cut to the games")
ck(l6.fw == 0 and l6.bs == nil, "a record too fast goes on load")
ck(c.pvp.rw == 3 and c.pvp.rl == 2 and c.pvp.rd == 1, "a save from before the rated results takes won, lost, drawn when they add up")
-- a part of the numbers that fails is left out on send, the rest still goes
c.cpu.rw = c.cpu.rw + 5
local ch2 = T:ChessLeaderStats()
ck(ch2 and ch2.cw == nil and ch2.s and CP.BoardOK(ch2), "won, lost and drawn that don't add up are left out on send: " .. tostring(ch2 and ch2.cw) .. " " .. tostring(ch2 and ch2.s) .. " " .. (ch2 and (ch2.cn .. "/" .. table.concat(ch2.g, ".") .. "/" .. table.concat(ch2.w, ".") .. "/" .. table.concat(ch2.f, ".") .. "/" .. table.concat(ch2.s or {}, ".")) or ""))
c.cpu.rw = c.cpu.rw - 5
''', "records")
    print("chess boards: fair-record checks passed")

# ---------------------------------------------------------------------------- order, ties, your row, privacy
def _boards(load_addon):
    lua = load_addon()
    run(lua, r'''
T.db.ui.shareDev = true
local c = T:ChessData()
c.pvp.r, c.pvp.n, c.pvp.best, c.pvp.rw, c.pvp.rl, c.pvp.rd, c.pvp.w, c.pvp.l, c.pvp.d = 1450, 30, 1460, 20, 8, 2, 20, 8, 2
c.cpu.r, c.cpu.n, c.cpu.best, c.cpu.rw, c.cpu.rl, c.cpu.rd = 1210, 10, 1240, 5, 4, 1
local l3 = c.levels[3]; l3.rg, l3.fw, l3.bm, l3.bs = 6, 2, 20, 300
local b = T.LeaderboardBoard(true)
local st = T.LeaderboardServerNow()
local function player(nm, ch, l4, age)
  local n = nm .. "-Forever"
  local k = n:lower()
  b.e[k] = { n = n, c = "MAGE", l = 10, t = 100, a = 1, z = 1, v = "1.10.0", ts = st - (age or 60), d = true }
  local s, g = ch.s, ch.g
  ch.s, ch.g = nil, nil
  assert(T.LeaderboardMergeChess(b, k, ch, st - (age or 50), st), nm)
  if l4 then assert(T.LeaderboardMergeChess4(b, k, s, g, st - (age or 50), st), nm .. " L4") end
end
local function ch(pr, pn, pw, pl, pd, lvl3)
  local x = { pr = pr, pn = pn, pb = pr, cr = 1200, cn = 6, pw = pw, pl = pl, pd = pd, cw = 3, cl = 2, cd = 1,
    w = { 0, 0, 0, 0, 0, 0, 0, 0 }, f = { 0, 0, 0, 0, 0, 0, 0, 0 }, s = { 0, 0, 0, 0, 0, 0, 0, 0 }, g = { 0, 0, 6, 0, 0, 0, 0, 0 } }
  if lvl3 then x.w[3], x.f[3], x.s[3] = lvl3[3] or 1, lvl3[1], lvl3[2] end
  return x
end
player("Ann", ch(1500, 20, 12, 6, 2, { 20, 300, 1 }), true)
player("Ben", ch(1500, 25, 14, 9, 2, { 20, 300, 3 }), true)        -- the same rating as Ann: the same place
player("Cid", ch(1400, 20, 10, 8, 2, { 20, 250, 1 }), true)
player("Dot", ch(1300, 20, 9, 9, 2, { 18, 900, 1 }), true)
player("Eve", ch(1250, 20, 8, 10, 2, { 20, 300, 1 }), true)        -- the same record as Ann: the same place
player("Fay", ch(1600, 20, 14, 4, 2, { 30, 100, 2 }), false)       -- no L4 yet: rating boards only
player("Gus", ch(1350, 20, 10, 8, 2), true, 40 * 86400)            -- heard from 40 days ago: still shown
local old = ch(1700, 20, 15, 3, 2); old.pw, old.pl, old.pd, old.cw, old.cl, old.cd = nil, nil, nil, nil, nil, nil
player("Hal", old, false)                                          -- the first L3: no won, lost, drawn
player("Ivy", ch(1800, 20, 16, 2, 2, { 2, 9, 1 }), true)          -- another character of this account
T.db.ui.lbShared = { ["ivy-forever"] = true }
-- the Chess rating board
local rows, own, heard, joined, total = T:LeaderboardChess("pvp")
local names, ranks = {}, {}
for i, r in ipairs(rows) do names[i] = r.name; ranks[i] = r.rank end
local list = table.concat(names, ",")
ck(list == "Hal,Fay,Ben,Ann,Kittyhawk,Cid,Gus,Dot,Eve", "the Chess rating order (a tie: more games first): " .. list)
ck(table.concat(ranks, ",") == "1,2,3,3,5,6,7,8,9", "equal ratings share a place: " .. table.concat(ranks, ","))
ck(own and own.self and own.rank == 5 and own.r == 1450 and own.w == 20 and own.l == 8 and own.d == 2, "your row and place")
ck(rows[1].w == nil and rows[4].w == 12 and rows[4].l == 6 and rows[4].d == 2, "won, lost, drawn (none from the first L3)")
ck(heard == 8 and joined and total == 9, "heard from 8 (your other character left out): " .. heard)
-- a level board: fewest moves, then fastest, then most wins
rows, own = T:LeaderboardChess(3)
names, ranks = {}, {}
for i, r in ipairs(rows) do names[i] = r.name; ranks[i] = r.rank end
list = table.concat(names, ",")
ck(list == "Dot,Cid,Ben,Kittyhawk,Ann,Eve", "level 3: fewest moves, fastest, most wins: " .. list)
ck(table.concat(ranks, ",") == "1,2,3,4,5,5", "the same record shares a place: " .. table.concat(ranks, ","))
ck(rows[1].moves == 18 and rows[1].secs == 900 and rows[1].wins == 1 and rows[3].wins == 3, "moves, time and wins")
ck(own and own.rank == 4 and own.moves == 20 and own.secs == 300 and own.wins == 2, "your record on the level board")
rows = T:LeaderboardChess(5)
ck(#rows == 0, "nobody beat level 5")
-- your place below the top 10
for i = 1, 12 do player("Top" .. string.char(96 + i), ch(1460 + i * 10, 20, 12 + i % 3, 6, 2 - i % 3)) end
rows, own, heard, joined, total = T:LeaderboardChess("pvp")
ck(#rows == 10 and own.rank > 10 and total > 10, "top 10, and your row with its place: " .. tostring(own.rank))
for _, r in ipairs(rows) do ck(not r.self, "you are not in the top 10 rows") end
-- not joined: only your own row, nobody else's
T.db.ui.shareDev = false
rows, own, heard, joined = T:LeaderboardChess("pvp")
ck(#rows == 1 and rows[1].self and own.rank == 1 and heard == 0 and not joined, "not joined: only your row")
rows = T:LeaderboardChess(3)
ck(#rows == 1 and rows[1].self, "not joined: your own level record only")
ck(select(1, T:LeaderboardChess("nope")) and #T:LeaderboardChess(9) == 0, "an unknown board is empty")
''', "boards")
    print("chess boards: order, ties, your row and privacy checks passed")

# ---------------------------------------------------------------------------- the messages, old and new clients
def _messages(seed, load_addon):
    LB_CLIENT = sys.modules["__main__"].LB_CLIENT
    srv = [1800000000]
    clients = []
    def make(name):
        lua = load_addon(login=False)
        lua.execute(LB_CLIENT)
        lua.execute(SER)
        lua.execute(OLD)
        lua.execute('function JoinTemporaryChannel() _joins = _joins + 1 end; _group = {}; '
                    'function GetNumGroupMembers() return 2 end; function IsInRaid() return false end')
        lua.execute("math.randomseed(%d)" % ((seed + sum(map(ord, name))) % 2147483647))
        lua.execute('_charName = "%s"; _srv = %d' % (name, srv[0]))
        lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
        lua.execute('TapCatForever.db.class = "MAGE"; TapCatForever.db.taps = %d' % (1000 + len(name)))
        lua.execute("_optIn(true)")
        clients.append((name, lua))
        return lua
    A = make("Partya")
    B = make("Partyb")
    # A plays chess (fair records against levels 1 and 3) and has the sample players on (they must never go out)
    A.execute(r'''local c = TapCatForever:ChessData()
      c.pvp.r, c.pvp.n, c.pvp.best, c.pvp.rw, c.pvp.rl, c.pvp.rd = 1290, 8, 1310, 5, 2, 1
      c.cpu.r, c.cpu.n, c.cpu.best, c.cpu.rw, c.cpu.rl, c.cpu.rd = 1260, 9, 1270, 6, 3, 0
      local l1, l3 = c.levels[1], c.levels[3]
      l1.rg, l1.fw, l1.bm, l1.bs = 4, 3, 11, 95
      l3.rg, l3.fw, l3.bm, l3.bs = 5, 1, 24, 410
      TapCatForever.ChessPlay.samples = TapCatForever.ChessPlay.MakeSamples(99)''')
    samples = [A.eval("TapCatForever.ChessPlay.samples[%d].n" % i).split("-")[0] for i in range(1, A.eval("#TapCatForever.ChessPlay.samples") + 1)]
    ck(len(samples) >= 10, "sample players made: %d" % len(samples))
    A.execute('_fire("GROUP_ROSTER_UPDATE")'); B.execute('_fire("GROUP_ROSTER_UPDATE")')
    sent = []
    for _ in range(150):
        for name, lua in clients: lua.globals()._tick(1, srv[0])
        srv[0] += 1
        for name, lua in clients:
            out = lua.globals()._takeOut()
            for i in range(1, len(out) + 1):
                p, msg, ch = out[i][1], out[i][2], out[i][3]
                if ch != "PARTY": continue
                sent.append((name, msg))
                for other, olua in clients: olua.globals()._deliver(p, msg, name + "-Forever", "PARTY", "")
    a3 = [m for (n, m) in sent if n == "Partya" and m.startswith("L3;")]
    a4 = [m for (n, m) in sent if n == "Partya" and m.startswith("L4;")]
    ck(a3 and a4, "A sent its L3 and L4: %r %r" % (a3[:1], a4[:1]))
    l3, l4 = a3[0], a4[0]
    ck(all(len(m) <= 250 for (n, m) in sent), "every message within 250 characters")
    ck(l3.split(";")[2] == l4.split(";")[2], "the L4 has its L3's time")
    order = [m[:3] for (n, m) in sent if n == "Partya"]
    ck(order.index("L4;") > order.index("L3;") > order.index("L2;") > order.index("L1;"), "L1, L2, L3, then the L4: %r" % order[:6])
    ck(l3.endswith(";5.2.1.6.3.0") and ";3.0.1.0.0.0.0.0;11.0.24.0.0.0.0.0" in l3, "the L3 with fair wins, moves and field 7: %r" % l3)
    ck(l4.endswith(";95.0.410.0.0.0.0.0;4.0.5.0.0.0.0.0"), "the L4 with times and games: %r" % l4)
    for (n, m) in sent:
        for s in samples: ck(s not in m, "a sample player in a message: %r" % m)
    # B has A's numbers, both parts joined
    ch = B.eval('_entry("partya-forever").ch')
    ck(ch and ch.pw == 5 and ch.cw == 6 and ch.s and ch.s[1] == 95 and ch.g[3] == 5, "B joined A's L3 and L4")
    rows = B.eval('TapCatForever:LeaderboardChess(1)')[0]
    ck(any(rows[i].name == "Partya" and rows[i].moves == 11 and rows[i].secs == 95 for i in range(1, len(rows) + 1)), "A on B's level 1 board")
    # an old reader (the first L3) still takes the new L3, and has no L4 to read
    n, ts, och = B.eval('_oldParse(%r)' % l3)
    ck(n == "Partya-Forever" and och.w[1] == 3 and och.f[3] == 24 and och.pr == 1290, "the first L3 reader takes the new L3")
    ck(B.eval('_oldParse(%r)' % l4) is None and not B.eval('_OLD_KINDS[%r]' % l4[:3]), "an old reader skips the L4")
    # a new reader and an L3 from a first-L3 client: rating boards without won, lost, drawn; no level board
    st = srv[0]
    B.execute(r'''local st = %d
      _deliver("TapCatFvr", "L1;Oldie-Forever;MAGE;12;500;2;3;1.10.0;" .. st, "Oldie-Forever", "PARTY", "")
      _deliver("TapCatFvr", "L3;Oldie-Forever;" .. st .. ";1340.12.1350;1250.5;2.0.0.0.0.0.0.0;30.0.0.0.0.0.0.0", "Oldie-Forever", "PARTY", "")''' % st)
    e = B.eval('_entry("oldie-forever")')
    ck(e and e.ch and e.ch.pr == 1340 and e.ch.pw is None and e.ch.s is None, "the first L3 read")
    rows = B.eval('TapCatForever:LeaderboardChess("pvp")')[0]
    old = [rows[i] for i in range(1, len(rows) + 1) if rows[i].name == "Oldie"]
    ck(old and old[0].w is None and old[0].r == 1340, "on the Chess rating board without won, lost, drawn")
    rows = B.eval('TapCatForever:LeaderboardChess(1)')[0]
    ck(not any(rows[i].name == "Oldie" for i in range(1, len(rows) + 1)), "and on no level board (no L4)")
    # an L4 joins only its own L3, once, inside the bounds
    def deliver(lua, msg, sender): lua.globals()._deliver("TapCatFvr", msg, sender, "PARTY", "")
    deliver(B, "L4;Oldie-Forever;%d;0.0.0.0.0.0.0.0;0.0.0.0.0.0.0.0" % (st + 5), "Oldie-Forever")
    ck(B.eval('_entry("oldie-forever").ch.s') is None, "an L4 with another time is not joined")
    deliver(B, "L4;Oldie-Forever;%d;100.0.0.0.0.0.0.0;1.0.0.0.0.0.0.0" % st, "Oldie-Forever")
    ck(B.eval('_entry("oldie-forever").ch.s') is None, "an L4 with more wins than games is refused")
    deliver(B, "L4;Oldie-Forever;%d;100.0.0.0.0.0.0.0;3.0.0.0.0.0.0.0" % st, "Oldie-Forever")
    ck(B.eval('_entry("oldie-forever").ch.s[1]') == 100, "a matching L4 inside the bounds joins")
    deliver(B, "L4;Oldie-Forever;%d;200.0.0.0.0.0.0.0;3.0.0.0.0.0.0.0" % st, "Oldie-Forever")
    ck(B.eval('_entry("oldie-forever").ch.s[1]') == 100, "a second L4 for the same L3 changes nothing")
    deliver(B, "L4;Nobody-Forever;%d;100.0.0.0.0.0.0.0;3.0.0.0.0.0.0.0" % st, "Nobody-Forever")
    ck(B.eval('_entry("nobody-forever")') is None, "an L4 never adds a player")
    # the L4 has its own read limit: one sender's L4s run out, its L3 still gets in
    for i in range(30): deliver(B, "L4;Oldie-Forever;%d;100.0.0.0.0.0.0.0;3.0.0.0.0.0.0.0" % st, "Oldie-Forever")
    reads = B.eval('#TapCatForever.LeaderboardChessTest.read4["oldie-forever"]')
    ck(reads == B.eval("TapCatForever.LB_L4_READ"), "at most %d L4s read from one sender: %r" % (B.eval("TapCatForever.LB_L4_READ"), reads))
    deliver(B, "L3;Oldie-Forever;%d;1350.13.1350;1250.5;2.0.0.0.0.0.0.0;30.0.0.0.0.0.0.0" % (st + 1), "Oldie-Forever")
    ck(B.eval('_entry("oldie-forever").ch.pr') == 1350, "its L3 still read (the L1, L2, L3 limits are apart)")
    # made-up relays: Mallo passes on numbers for Patty. The newest passed on is taken, but Patty's own always takes
    # its place (L3 and L4), and a passed-on copy can't then push hers out with the same time
    old = st - 6 * 3600
    L3P = "L3;Patty-Forever;%d;%s;1250.5;1.0.0.0.0.0.0.0;10.0.0.0.0.0.0.0"
    deliver(B, "L1;Patty-Forever;MAGE;12;500;2;3;1.10.0;%d" % old, "Patty-Forever")
    deliver(B, L3P % (old, "1300.10.1300"), "Patty-Forever")
    ck(B.eval('_entry("patty-forever").ch.pr') == 1300 and B.eval('_entry("patty-forever").ch.d'), "Patty's own L3")
    deliver(B, L3P % (old + 300, "1500.10.1500"), "Mallo-Forever")
    ck(B.eval('_entry("patty-forever").ch.pr') == 1500 and not B.eval('_entry("patty-forever").ch.d'), "a newer one passed on is taken")
    deliver(B, L3P % (old + 60, "1310.11.1310"), "Patty-Forever")
    ck(B.eval('_entry("patty-forever").ch.pr') == 1310, "Patty's own takes the place of the one passed on, whatever its time")
    deliver(B, L3P % (old + 60, "1490.11.1490"), "Mallo-Forever")
    ck(B.eval('_entry("patty-forever").ch.pr') == 1310, "a passed-on copy with the same time can't push hers out")
    deliver(B, "L4;Patty-Forever;%d;6000.0.0.0.0.0.0.0;3.0.0.0.0.0.0.0" % (old + 60), "Mallo-Forever")
    ck(B.eval('_entry("patty-forever").ch.s[1]') == 6000, "an L4 passed on joins")
    deliver(B, "L4;Patty-Forever;%d;50.0.0.0.0.0.0.0;3.0.0.0.0.0.0.0" % (old + 60), "Patty-Forever")
    ck(B.eval('_entry("patty-forever").ch.s[1]') == 50, "Patty's own L4 takes its place")
    deliver(B, "L4;Patty-Forever;%d;6000.0.0.0.0.0.0.0;3.0.0.0.0.0.0.0" % (old + 60), "Mallo-Forever")
    ck(B.eval('_entry("patty-forever").ch.s[1]') == 50, "and stays")
    # Patty online again hours later without chess numbers (another character plays chess now, or the numbers were
    # never hers): they go with her new L1, and an L3 that old isn't taken again
    deliver(B, "L1;Patty-Forever;MAGE;12;600;2;3;1.10.0;%d" % st, "Patty-Forever")
    ck(B.eval('_entry("patty-forever").ch') is None, "chess numbers hours older than the player's L1 go")
    deliver(B, L3P % (old + 90, "1320.12.1320"), "Mallo-Forever")
    ck(B.eval('_entry("patty-forever").ch') is None, "an L3 hours older than the player's L1 isn't taken")
    deliver(B, L3P % (st - 3 * 3600, "1320.12.1320"), "Mallo-Forever")
    ck(B.eval('_entry("patty-forever").ch.pr') == 1320, "one from within the last hours still is")
    # (1.9.3 merge: the leaderboards keep everyone) a row heard from 60 days ago keeps its chess numbers through prune
    # (the 4-hour rule compares the row's own L1 and L3 times only), and a player who took themselves off stays off:
    # their chess numbers never come back from a relay, an old L3 of their own, or an L4
    long_ago = st - 60 * 86400
    deliver(B, "L1;Vera-Forever;MAGE;12;500;2;3;1.10.0;%d" % long_ago, "Vera-Forever")
    deliver(B, "L3;Vera-Forever;%d;1300.10.1300;1250.5;1.0.0.0.0.0.0.0;10.0.0.0.0.0.0.0" % long_ago, "Vera-Forever")
    ck(B.eval('_entry("vera-forever").ch.pr') == 1300, "a row from 60 days ago takes its own L3")
    B.execute('TapCatForever.LeaderboardTest.prune(TapCatForever.LeaderboardBoard(false), TapCatForever.LeaderboardServerNow())')
    ck(B.eval('_entry("vera-forever")') is not None and B.eval('_entry("vera-forever").ch.pr') == 1300, "prune keeps the 60-day-old row and its chess numbers")
    rows = B.eval('TapCatForever:LeaderboardChess("pvp")')[0]
    ck(any(rows[i].name == "Vera" for i in range(1, len(rows) + 1)), "and the Chess rating board shows it")
    deliver(B, "R1;%d" % (st - 100), "Vera-Forever")
    ck(B.eval('_entry("vera-forever")') is None, "Vera takes herself off: her row goes, chess numbers and all")
    deliver(B, "L3;Vera-Forever;%d;1400.11.1400;1250.5;1.0.0.0.0.0.0.0;10.0.0.0.0.0.0.0" % (st - 50), "Mallo-Forever")
    deliver(B, "L4;Vera-Forever;%d;100.0.0.0.0.0.0.0;3.0.0.0.0.0.0.0" % (st - 50), "Mallo-Forever")
    deliver(B, "L3;Vera-Forever;%d;1400.11.1400;1250.5;1.0.0.0.0.0.0.0;10.0.0.0.0.0.0.0" % (st - 200), "Vera-Forever")
    ck(B.eval('_entry("vera-forever")') is None, "no relayed L3 or L4, and no own L3 older than the note, brings her back")
    rows = B.eval('TapCatForever:LeaderboardChess("pvp")')[0]
    ck(not any(rows[i].name == "Vera" for i in range(1, len(rows) + 1)), "and no chess board shows her")
    # our own L3 goes when the numbers change or an hour went by, and again after our summaries stopped for a while
    # (left the board and joined again: the others took our row off, chess numbers and all)
    r = A.eval(r'''(function()
      local T = TapCatForever; local O = T.LeaderboardChessTest.ownTexts; local e = T:LeaderboardOwnEntry()
      local t0 = GetTime() + 100000
      return { O(e, t0) ~= nil, O(e, t0 + 600) == nil, O(e, t0 + 1200) == nil, O(e, t0 + 1200 + 1300) ~= nil }
    end)()''')
    ck(r[1] and r[2] and r[3] and r[4], "own L3: after a quiet spell, not again while unchanged, again after the next quiet spell: %r" % [r[i] for i in range(1, 5)])
    # nothing from the sample players in A's save
    db = A.eval("_ser(TapCatForeverDB)")
    for s in samples: ck(s not in db, "a sample player in the save: %s" % s)
    print("chess boards: message checks passed (L3 field 7, L4, old and new readers, limits)")

# ---------------------------------------------------------------------------- the panel in both window sizes
UI = r'''
local function press(b) b.scripts.OnClick(b, "LeftButton") end
if %(compact)s then T.db.ui.winCompact = true; T.db.ui.compactMenu = true end
T:ToggleWindow(); local win = T.window
win:SelectTab(win.TAB_CASINO)
if win.ApplyLayout then win:ApplyLayout() end
T.casinoView:SetView("chess")
local V = T.chessView
ck(V.mode == (%(compact)s and "compact" or "full"), "the layout")
T.db.ui.shareDev = true
local c = T:ChessData()
c.pvp.r, c.pvp.n, c.pvp.best, c.pvp.rw, c.pvp.rl, c.pvp.rd = 1104, 12, 1210, 4, 7, 1
c.cpu.r, c.cpu.n, c.cpu.best, c.cpu.rw, c.cpu.rl, c.cpu.rd = 1210, 10, 1240, 5, 4, 1
local l3 = c.levels[3]; l3.rg, l3.fw, l3.bm, l3.bs, l3.w, l3.l = 6, 2, 22, 305, 2, 4
CP.samples = CP.MakeSamples(77)
-- the bar's button reads Leaderboard and opens the panel
local bar = V.mode == "compact" and V.barCompact or V.barFull
ck(bar.B.ratings:GetText() == "Leaderboard" and V.setup.tabs.ratings:GetText() == "Leaderboard", "the button reads Leaderboard")
V.setupOpen = false; V.closedOnce = true; V:Refresh()
press(bar.B.ratings)
local p = V.setup.pages.ratings
ck(V.setup:IsShown() and p:IsShown(), "the Leaderboard panel opens")
ck(#p.kinds == 2 and #p.levels == 8, "two rating buttons and eight level buttons")
if %(compact)s then
  local s
  local set = V.setup.SetScale
  V.setup.SetScale = function(f, v) s = v; if set then return set(f, v) end end
  V:SetLayout("compact")
  V.setup.SetScale = set
  ck(s and s > 1.4 and 402 * s <= 870 and 456 * s <= 680, "the panel scaled to fit the compact view: " .. tostring(s))
end
local rows1, name1 = p.rows, p.rows[1].name
-- the Chess rating board: your place below the top 10
press(p.kinds[1])
ck(c.opts.board == "pvp" and p.title:GetText():find("Chess rating"), "Chess rating")
ck(p.hd[1]:GetText() == "Rating" and p.hd[2]:GetText() == "Won" and p.hd[4]:GetText() == "Drawn", "the rating columns")
ck(p.place:IsShown() and p.rows[11].name:GetText():find("(you)", 1, true), "Your place and your row under the top 10")
ck(p.rows[11].rank:GetText() + 0 > 10, "your place: " .. tostring(p.rows[11].rank:GetText()))
ck(p.rows[11].c[2]:GetText() == "4" and p.rows[11].c[3]:GetText() == "7" and p.rows[11].c[4]:GetText() == "1", "your won, lost, drawn")
ck(p.rows[11].c[1]:GetText():find("^1,?104%%?$"), "provisional: " .. tostring(p.rows[11].c[1]:GetText()))
ck(p.rows[1].rank:GetText() == "1" and p.rows[1].name:GetText() ~= "", "the top row")
-- Vs computer rating
press(p.kinds[2])
ck(c.opts.board == "cpu" and p.title:GetText():find("Vs computer rating"), "Vs computer rating")
-- level 3: moves, time, wins
press(p.levels[3])
ck(c.opts.board == 3 and p.title:GetText():find("House cat"), "level 3's board: " .. tostring(p.title:GetText()))
ck(p.hd[1]:GetText() == "Moves" and p.hd[2]:GetText() == "Time" and p.hd[3]:GetText() == "Wins", "the level columns")
local mine
for i = 1, 11 do if p.rows[i].name:GetText():find("(you)", 1, true) then mine = p.rows[i] end end
ck(mine and mine.c[1]:GetText() == "22" and mine.c[2]:GetText() == "5:05" and mine.c[3]:GetText() == "2", "your record: 22 moves, 5:05, 2 wins")
ck(p.stats1:GetText():find("Best rated win: 22 moves in 5:05", 1, true), "your best under the board: " .. tostring(p.stats1:GetText()))
-- not joined: your row and the join line; a level nobody beat
T.db.ui.shareDev = false
press(p.levels[8])
ck(c.opts.board == 8 and p.empty:IsShown() and p.empty:GetText() == "You haven't beaten Sabertooth in a rated game yet.",
  "not joined, the board only knows you: " .. tostring(p.empty:GetText()))
ck(p.stats1:GetText():find("haven't played Sabertooth"), "you haven't played it")
press(p.kinds[1])
ck(p.heard:GetText():find("Join the realm leaderboard"), "not joined: the join line")
ck(p.rows[1].name:GetText():find("(you)", 1, true) and p.rows[2].name:GetText() == "" and not p.place:IsShown(), "not joined: only your row")
-- the rows are made once and reused, and nothing on the page runs every frame
ck(p.rows == rows1 and p.rows[1].name == name1, "the same rows")
ck(not (p.scripts and p.scripts.OnUpdate) and not (V.setup.scripts and V.setup.scripts.OnUpdate), "no OnUpdate on the panel")
for _, t in ipairs({ p.title:GetText(), p.stats1:GetText(), p.stats2:GetText(), p.heard:GetText(), p.empty:GetText() or "" }) do
  ck(not t:find("!") and not t:find("\226\128\148") and not t:lower():find("test"), "plain player text: " .. t)
end
'''

def _ui(load_addon):
    for compact in (False, True):
        lua = load_addon()
        run(lua, UI % {"compact": "true" if compact else "false"}, "ui " + ("compact" if compact else "full"))
    print("chess boards: the panel in both window sizes checks passed")

# ---------------------------------------------------------------------------- sample players (TestTools)
def _samples(load_addon):
    lua = load_addon()
    lua.execute(SER)
    run(lua, r'''
local b
for _, e in ipairs(T.TEST_BOOSTS) do if e.key == "chesssamples" then b = e end end
ck(b and b.group == "Chess", "the sample boost is registered")
T.db.ui.testMode = true
T.db.ui.shareDev = true
ck(T:TestBoost("chesssamples"), "the boost runs")
ck(CP.samples and #CP.samples >= 10, "sample players")
for _, sm in ipairs(CP.samples) do ck(CP.BoardOK(sm.ch), "a sample passes the bounds: " .. sm.n) end
local rows, own, heard, joined, total = T:LeaderboardChess("cpu")
local n = 0
for _, r in ipairs(rows) do if r.sample then n = n + 1 end end
ck(#rows == 10 and n == 10 and heard >= 10, "the samples fill the board")
rows = T:LeaderboardChess(1)
ck(#rows >= 5, "and the level boards")
local board = T.LeaderboardBoard(true)
for _, sm in ipairs(CP.samples) do ck(board.e[sm.n:lower()] == nil, "never on the saved board: " .. sm.n) end
local db = _ser(TapCatForeverDB)
for _, sm in ipairs(CP.samples) do ck(not db:find(sm.n:match("^[^%-]+"), 1, true), "never in the save: " .. sm.n) end
T.db.ui.shareDev = false
rows = T:LeaderboardChess("cpu")
ck(#rows == 0, "not joined: the samples don't show either")
''', "samples")
    # after a reload the samples are gone
    db = lua.eval("_ser(TapCatForeverDB)")
    lua2 = load_addon(login=False)
    lua2.execute("TapCatForeverDB = loadstring(%r)()" % ("return " + db))
    lua2.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    ck(lua2.eval("TapCatForever.ChessPlay.samples") is None, "the samples are gone after a reload")
    print("chess boards: sample player checks passed (this session only, never saved or sent)")
