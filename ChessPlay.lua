-- TapCatForever: chess games (1.10.0). The rules are Chess.lua, the computer ChessAI.lua, the board UI_Chess.lua.
-- This file runs the games: against the computer (eight levels, rated or not, Undo and Hint in unrated games),
-- against another player who has the addon (a challenge, accept or decline, moves as addon messages, clocks,
-- resign, draw offers, resync after a /reload or a disconnect, a win claimed from a player who went away), the
-- ratings, the stats, the achievements, the title and the test boosts.
--
-- Saves (account-wide, TapCatForeverDB.chess; one rating per account, see notes/chess/game.md):
--   pvp, cpu    { r, n, w, l, d, rw, rl, rd, best, streak, bestStreak, boost }   Chess rating (players) and Vs
--                                                                     computer rating (rw, rl, rd: the rated games' results)
--   levels[1..8] { w, l, d, clean, fewest, rg, fw, bm, bs }        each computer level (clean: a win without Undo or Hint;
--                                                                     rg rated games, fw fair wins, bm and bs the moves and
--                                                                     seconds of the best fair win: the realm board's record)
--   opts        { level, color, rated, tc, pcolor, board, invites }   the last choices (invites: who may challenge you,
--                                                                     "all", "known" (group, friends, guild) or "off")
--   cpuGame     { fen, moves, color, level, rated, undos, hints, seed, at, sess, my, myAt } the game against the
--                                                                     computer on the board (sess, my, myAt: see SESSION)
--                                                                     (seed: its random numbers in a rated game)
--   net         { id, char, opp, ... }                                a game against a player (resumed after a /reload,
--                                                                     only on the character that played it; while it
--                                                                     runs, the account's other characters can't start
--                                                                     one, but can resign it: one rating, one game)
--   ended       { [id] = { k, why, ply, at, m } }                     the last games against players and how they ended
--                                                                     (to answer a late resync; m: the moves, for a game
--                                                                     the board ended)
--   who         the character that last finished a rated game (the realm board's chess numbers go out from it)
--
-- Ratings: Elo from 1,200. K = 40 for the first 20 games, then 20. A change is rounded to a whole point
-- (floor(x + 0.5)). As in FIDE's rules a rating gap counts as at most 400 points. In a game against a player both addons exchange their ratings and game counts when the game
-- starts (in the challenge and the answer) and both work out both players' changes from those numbers, so the
-- two screens show the same changes. Rated games against the computer change the Vs computer rating against the
-- level's rating (ChessAI.lua AI.LEVELS[n].rating). Under 20 games a rating is provisional and shows a "?".
--
-- Protocol (prefix "TapCatFvr", v = 1; to a player in your group on the group channel, else as a WHISPER; every
-- field checked, older versions ignore letters they don't know, so a challenge to one just runs out):
--   C1;v;id;target;tc;col;r;n        challenge: tc 0 (untimed), 15 or 5 minutes each; col w, b or r (the colour the
--                                    challenger wants, r random); r, n: the challenger's Chess rating and games
--   C2;v;id;ans;col;r;n              answer: y (col: the challenger's colour), n declined, b busy
--   C3;v;id;ply;uci;hash;clk         a move: ply = the number of moves after it, uci like e7e8q, hash = 8 hex digits
--                                    of the position after it (CP.Hash of the FEN), clk = the mover's clock left in
--                                    tenths of a second (0 when untimed)
--   C4;v;id;kind;ply[;of]            r resign, d draw offer, n draw declined, a draw agreed, w win claimed (you were
--                                    away 5 minutes, or took 10 minutes for a move in an untimed game), x aborted,
--                                    t I ran out of time, o no such game, k got it (of: the kind it answers)
--   C5;v;id;ply;hash;cw;cb           where I am (an answer to every move, a check every minute, a resync)
--   C6;v;id;part;of;ply;moves        my whole move list, in parts of up to 36 moves joined by "."
-- Every number is a whole number in its range (a clock 0 to 36,000 tenths). A move that isn't legal, a hash that
-- doesn't match or a ply that skips ahead is never played: the addon says where it is (C5) and the two lists are
-- compared (C6). A list is only taken when it is ours plus one move of theirs: a player's own moves are never
-- changed by the other side, and a move both sides have played is never taken back. A move or an ending that
-- isn't answered is sent again.
-- What the other side says is checked against what this side knows: a claimed win only counts when it is our
-- move and we have been away (or took too long), an abort only before move 2, "no such game" only aborts before
-- move 2 (later it is a resync), a draw agreed only while our offer stands (an offer stands until the other
-- player moves or says no, so a move and an answer that cross still agree), their clock never goes up by more
-- than the time a message takes, and running out of time against a side that can't checkmate is a draw.
local ADDON, TCF = ...
local floor, min, max, random, abs = math.floor, math.min, math.max, math.random, math.abs
local Chess, AI = TCF.Chess, TCF.ChessAI
TCF.ChessPlay = TCF.ChessPlay or {}
local CP = TCF.ChessPlay

local PREFIX = "TapCatFvr"
local VER = "1"
CP.START_RATING = 1200
CP.PROVISIONAL = 20          -- games before a rating is settled (and K goes from 40 to 20)
CP.K_NEW, CP.K_SETTLED = 40, 20
CP.MIN_RATING, CP.MAX_RATING = 100, 3500
CP.INVITE_TIME = 60          -- a challenge waits this long for an answer
CP.GONE_TIME = 300           -- a player not heard from for this long on their turn can be claimed (5 minutes)
CP.ABORT_PLIES = 2           -- a game with fewer moves than this is aborted instead (no rating change)
CP.FLAG_GRACE = 15           -- a timed game: their clock this far past 0 with no word from them can be claimed
CP.MAX_PLIES = 600            -- a game against a player that reaches this many moves is a draw (both lists fit the sync)
CP.MOVE_LIMIT = 600           -- untimed: a player who takes this long over a move can be claimed (10 minutes)
CP.CLAIM_SLACK = 60           -- a claim is accepted when our own count is this close (messages take time)
CP.CLOCK_LAG = 3              -- their clock may stand this much above our count of it (the time a message takes)
CP.MAX_CLOCK10 = 36000        -- a clock in a message: tenths of a second, at most an hour
CP.INVITE_GAP = 60            -- a challenge from outside your group, friends and guild pops up at most this often
CP.TIME_CONTROLS = { { key = 0, name = "Untimed" }, { key = 15, name = "15 minutes" }, { key = 5, name = "5 minutes" } }
local RESEND = 8             -- a move or an ending not answered goes again after this long
local RESEND_TRIES = 8
local KEEPALIVE = 60         -- while a game runs, "where I am" this often (so a player who went away shows)
local KEEPALIVE_QUIET = 150  -- not heard from them for this long: no more keepalives (a whisper to someone offline
                             -- shows a line in chat)
local RESUME_TRIES, RESUME_GAP = 3, 15
local SYNC_GAP = 3           -- at most one resync message of each kind this often
local CHALLENGE_GAP = 3
local MUTE_AFTER_NO = 20
local MUTE_AFTER_EXPIRED = 120
local MUTE_AGAIN = 600       -- a second no (or a challenge left to run out) from the same player within this long
local IN_WINDOW, IN_MAX = 10, 40
local CHUNK = 36             -- moves per C6 part
local MAX_ENDED = 12

CP.TEST_OPP = "Mirror Cat"

local function isSecret(v) return TCF.IsSecret and TCF.IsSecret(v) end
local function now() return GetTime and GetTime() or 0 end
local function serverNow()
  local t
  if GetServerTime then local ok, v = pcall(GetServerTime); if ok and type(v) == "number" and not isSecret(v) then t = v end end
  if not t and time then local ok, v = pcall(time); if ok then t = v end end
  return floor(t or 0)
end
local function clamp(v, lo, hi, def)
  v = tonumber(v)
  if not v or v ~= v then return def end
  return max(lo, min(hi, v))
end
-- a whole number from a message: digits only (never "nan", "inf" or "1e9"), inside lo..hi; nil otherwise
local function int(s, lo, hi)
  if type(s) ~= "string" or #s > 9 or not s:match("^%d+$") then return nil end
  local v = tonumber(s)
  if not v or v < lo or v > hi then return nil end
  return v
end
CP.Int = int
-- a finite number for the save (a broken value never reaches TapCatForeverDB)
local function finite(v, def)
  if type(v) ~= "number" or v ~= v or v == math.huge or v == -math.huge then return def end
  return v
end

---------------------------------------------------------------- the hash of a position (32-bit FNV-1a, as RPS.lua's)
local function xor8(a, b)
  local r, p = 0, 1
  for _ = 1, 8 do
    local x, y = a % 2, b % 2
    if x ~= y then r = r + p end
    a, b, p = (a - x) / 2, (b - y) / 2, p * 2
  end
  return r
end
function CP.Hash(s)
  local h = 2166136261
  for i = 1, #s do
    local lo = h % 256
    h = h - lo + xor8(lo, s:byte(i))
    h = ((h % 256) * 16777216 + h * 403) % 4294967296
  end
  return string.format("%08x", h)
end
local function posHash(g) return CP.Hash(g:FEN()) end
CP.PosHash = posHash

---------------------------------------------------------------- ratings
function CP.KFactor(games) return (tonumber(games) or 0) < CP.PROVISIONAL and CP.K_NEW or CP.K_SETTLED end
function CP.Expected(ra, rb) return 1 / (1 + 10 ^ (max(-400, min(400, rb - ra)) / 400)) end
-- the change of a player rated ra with na games, against rb, for a score of 1 (win), 0.5 (draw) or 0 (loss)
function CP.Change(ra, na, rb, score)
  return floor(CP.KFactor(na) * (score - CP.Expected(ra, rb)) + 0.5)
end
function CP.Provisional(rec) return (tonumber(rec and rec.n) or 0) < CP.PROVISIONAL end
-- "1,234" or "1,234?" while provisional
function CP.RatingText(r, n)
  return TCF.Commas(floor(tonumber(r) or CP.START_RATING)) .. ((tonumber(n) or 0) < CP.PROVISIONAL and "?" or "")
end
-- is this rating possible after n games (each game moves it at most 40)? The realm board checks every number.
function CP.RatingOK(r, n)
  r, n = tonumber(r), tonumber(n)
  if not r or not n or r ~= floor(r) or n ~= floor(n) or n < 0 or n > 999999 then return false end
  if r < CP.MIN_RATING or r > CP.MAX_RATING then return false end
  return abs(r - CP.START_RATING) <= CP.K_NEW * n
end

-- (Leaderboard.lua) the chess numbers of a realm board row, every value inside what a real game history can give:
--   pr, pn, pb      Chess rating, rated games, best (a rating at most 40 a game from 1,200, a best no lower)
--   cr, cn          Vs computer rating and rated games
--   w[1..8], f[1..8] for each computer level: fair wins (rated, played start to finish in one sitting, no Undo or
--                   Hint, never a test game) and the fewest moves of one (0 for none)
--   (optional, L3 field 7) pw, pl, pd, cw, cl, cd: won, lost and drawn rated games of each rating; they add up to
--                   its games, and the rating can't be further from 1,200 than its wins and draws allow (a win
--                   moves it at most CP.WIN_MAX, a draw CP.DRAW_MAX, a loss takes off at most CP.WIN_MAX)
--   (optional, L4) s[1..8], g[1..8]: the time of that fewest-moves win (your own thinking time, seconds) and the
--                   rated games against the level; fair wins never above the games, the games never above cn
-- A record: a win needs at least the moves of the shortest possible mate (2 as Black, 3 as White, so 2 when the
-- colour isn't known) and between CP.REC_MIN_SECS and CP.REC_MAX_SECS a move on average (at most CP.REC_MAX_TOTAL).
CP.MATE_MOVES = { w = 3, b = 2 }
CP.MIN_MATE_MOVES = 2
CP.REC_MIN_SECS, CP.REC_MAX_SECS, CP.REC_MAX_TOTAL = 1, 600, 86400
CP.MAX_LEVEL_GAMES = 99999
-- the most one game can move a rating (K 40, the gap counted as at most 400): +36 a win, 16 either way a draw
CP.WIN_MAX = CP.Change(0, 0, 400, 1)
CP.DRAW_MAX = CP.Change(0, 0, 400, 0.5)
local function whole(v, hi) return type(v) == "number" and v == floor(v) and v >= 0 and v <= hi end
CP.Whole = whole
-- is this a possible fewest-moves win: moves (your own) and secs (your thinking time); color "w" / "b" or nil
function CP.RecordOK(moves, secs, color)
  if not whole(moves, CP.MAX_PLIES) or not whole(secs, CP.REC_MAX_TOTAL) then return false end
  if moves < (CP.MATE_MOVES[color] or CP.MIN_MATE_MOVES) then return false end
  return secs >= moves * CP.REC_MIN_SECS and secs <= moves * CP.REC_MAX_SECS
end
-- won, lost, drawn of a rating (r, n games, best b): they add up to n, and r and b are within reach of them
local function resultsOK(r, n, b, w, l, d)
  if not (whole(w, 999999) and whole(l, 999999) and whole(d, 999999)) or w + l + d ~= n then return false end
  local top = CP.START_RATING + CP.WIN_MAX * w + CP.DRAW_MAX * d
  local low = max(CP.MIN_RATING, CP.START_RATING - CP.WIN_MAX * l - CP.DRAW_MAX * d)
  return r <= top and r >= low and (b == nil or b <= top)
end
CP.ResultsOK = resultsOK
function CP.BoardOK(ch)
  if type(ch) ~= "table" or type(ch.w) ~= "table" or type(ch.f) ~= "table" then return false end
  if not (CP.RatingOK(ch.pr, ch.pn) and CP.RatingOK(ch.cr, ch.cn)) then return false end
  local pb = tonumber(ch.pb)
  if not pb or pb ~= floor(pb) or pb < ch.pr or pb > CP.MAX_RATING or abs(pb - CP.START_RATING) > CP.K_NEW * ch.pn then return false end
  local fair = 0
  for i = 1, 8 do
    local w, f = ch.w[i], ch.f[i]
    if not whole(w, 99999) or not whole(f, CP.MAX_PLIES) then return false end
    if (w == 0) ~= (f == 0) or (w > 0 and f < CP.MIN_MATE_MOVES) then return false end
    fair = fair + w
  end
  -- won, lost and drawn (field 7 of the L3)
  if ch.pw ~= nil or ch.cw ~= nil then
    if not resultsOK(ch.pr, ch.pn, pb, ch.pw, ch.pl, ch.pd) or not resultsOK(ch.cr, ch.cn, nil, ch.cw, ch.cl, ch.cd) then return false end
    if fair > ch.cw then return false end   -- (fair wins are rated wins)
  end
  -- the time of each record and the games against each level (the L4)
  if ch.s ~= nil or ch.g ~= nil then
    if type(ch.s) ~= "table" or type(ch.g) ~= "table" then return false end
    local games = 0
    for i = 1, 8 do
      local w, f, s, g = ch.w[i], ch.f[i], ch.s[i], ch.g[i]
      if not whole(g, CP.MAX_LEVEL_GAMES) or not whole(s, CP.REC_MAX_TOTAL) or w > g then return false end
      if w == 0 then if s ~= 0 then return false end
      elseif not CP.RecordOK(f, s) then return false end
      games = games + g
    end
    if games > ch.cn then return false end
  end
  return true
end

local function newRec() return { r = CP.START_RATING, n = 0, w = 0, l = 0, d = 0, rw = 0, rl = 0, rd = 0, best = CP.START_RATING, streak = 0, bestStreak = 0 } end
local function fixRec(x)
  if type(x) ~= "table" then x = newRec() end
  x.r = floor(clamp(x.r, CP.MIN_RATING, CP.MAX_RATING, CP.START_RATING))
  -- (rw, rl, rd: the rated games' results, which add up to n; a save from before them takes w, l, d when those do)
  if x.rw == nil and x.rl == nil and x.rd == nil and (tonumber(x.w) or 0) + (tonumber(x.l) or 0) + (tonumber(x.d) or 0) == (tonumber(x.n) or 0) then
    x.rw, x.rl, x.rd = x.w, x.l, x.d
  end
  for _, k in ipairs({ "n", "w", "l", "d", "rw", "rl", "rd", "streak", "bestStreak" }) do x[k] = floor(clamp(x[k], 0, 999999, 0)) end
  x.best = floor(clamp(x.best, CP.MIN_RATING, CP.MAX_RATING, x.r))
  if x.best < x.r then x.best = x.r end
  x.boost = x.boost and true or nil
  return x
end

function TCF:ChessData()
  local db = self.db
  local c = db.chess
  if type(c) ~= "table" then c = {}; db.chess = c end
  if CP.checked == c then return c end
  c.v = 1
  c.pvp, c.cpu = fixRec(c.pvp), fixRec(c.cpu)
  if type(c.levels) ~= "table" then c.levels = {} end
  for i = 1, #AI.LEVELS do
    local l = c.levels[i]
    if type(l) ~= "table" then l = {}; c.levels[i] = l end
    for _, k in ipairs({ "w", "l", "d", "clean", "rg", "fw" }) do l[k] = floor(clamp(l[k], 0, 999999, 0)) end
    l.fewest = l.fewest and floor(clamp(l.fewest, 1, 9999, 0)) or nil
    if l.fewest == 0 then l.fewest = nil end
    -- (the realm board's record against the level: fw fair wins, bm and bs the moves and seconds of the best)
    l.bm = l.bm and floor(clamp(l.bm, 0, CP.MAX_PLIES, 0)) or nil
    l.bs = l.bs and floor(clamp(l.bs, 0, CP.REC_MAX_TOTAL, 0)) or nil
    if l.fw > l.rg then l.fw = l.rg end
    if l.fw == 0 or not (l.bm and l.bs and CP.RecordOK(l.bm, l.bs)) then l.fw, l.bm, l.bs = 0, nil, nil end
  end
  if type(c.opts) ~= "table" then c.opts = {} end
  local o = c.opts
  o.level = floor(clamp(o.level, 1, #AI.LEVELS, 3))
  if o.color ~= "w" and o.color ~= "b" and o.color ~= "r" then o.color = "w" end
  if o.pcolor ~= "w" and o.pcolor ~= "b" and o.pcolor ~= "r" then o.pcolor = "r" end
  o.rated = o.rated and true or false
  if o.tc ~= 0 and o.tc ~= 5 and o.tc ~= 15 then o.tc = 0 end
  if o.board ~= "pvp" and o.board ~= "cpu" and not (type(o.board) == "number" and AI.LEVELS[o.board]) then o.board = "pvp" end
  if o.invites ~= "all" and o.invites ~= "known" and o.invites ~= "off" then o.invites = "all" end
  if type(c.ended) ~= "table" then c.ended = {} end
  CP.checked = c
  return c
end

-- the provisional mark, the rating and the games of "pvp" or "cpu"
function TCF:ChessRating(kind)
  local r = self:ChessData()[kind == "cpu" and "cpu" or "pvp"]
  return r.r, r.n, CP.Provisional(r)
end

local function notify(ev, ...)
  local fn = CP.OnChange
  if fn then pcall(fn, ev, ...) end
  if TCF.MarkDirty then TCF:MarkDirty() end
end
CP.Notify = notify

-- a result into a rating record: change (or nil for an unrated game), score 1 / 0.5 / 0
local function record(rec, change, score)
  if change then
    rec.r = max(CP.MIN_RATING, min(CP.MAX_RATING, rec.r + change)); rec.n = rec.n + 1
    if score == 1 then rec.rw = rec.rw + 1 elseif score == 0 then rec.rl = rec.rl + 1 else rec.rd = rec.rd + 1 end
  end
  if score == 1 then
    rec.w = rec.w + 1; rec.streak = rec.streak + 1
    if rec.streak > rec.bestStreak then rec.bestStreak = rec.streak end
  elseif score == 0 then rec.l = rec.l + 1; rec.streak = 0
  else rec.d = rec.d + 1; rec.streak = 0 end
  if rec.r > rec.best then rec.best = rec.r end
end

CP.TITLE_GM = "Grandmaster Cat"
TCF.CHESS_TITLES = { { title = CP.TITLE_GM, how = "Reach a chess rating of 1,800 against other players." } }
local function afterRating(kindRec)
  local c = TCF:ChessData()
  if c.pvp.best >= 1800 and TCF.EarnTitle and not c.pvp.boost then TCF:EarnTitle(CP.TITLE_GM) end
  if TCF.CheckAchievements then pcall(TCF.CheckAchievements, TCF) end
  if TCF.LeaderboardDirty then pcall(TCF.LeaderboardDirty) end
end

---------------------------------------------------------------- the game on the board
-- CP.cur: the game on screen. kind "cpu" (the computer), "pvp" (a player, CP.net) or "self" (a test game against
-- yourself). g: the Chess game, color: your colour, over/result/reason once it ended.
CP.cur, CP.net = nil, nil

local function myTurn(cur)
  if not cur or not cur.g or cur.over then return false end
  if cur.kind == "self" then return true end
  return cur.g:Turn() == cur.color
end
CP.MyTurn = myTurn

local REASON_TEXT = {
  checkmate = "by checkmate", resign = "by resignation", time = "on time", gone = "because the other player went away",
  stalemate = "by stalemate", repetition = "by threefold repetition", fifty = "by the fifty-move rule",
  material = "as nobody can checkmate", agreed = "by agreement", abort = "",
  slow = "as a move took more than 10 minutes", timedraw = "on time, with no pieces left that could checkmate",
  length = "as the game reached 300 moves", lost = "",
}
CP.REASON_TEXT = REASON_TEXT

---------------------------------------------------------------- against the computer
-- this session (a new number after every /reload): a saved game with it was put aside in this session (a game with a
-- player in between) and comes back as it was, still a possible record (cur.live) with your thinking time running on
local SESSION = string.format("%d.%d", random(1, 1073741823), floor(((GetTime and GetTime()) or 0) * 1000) % 1000000007)
local function cpuSave()
  local c = TCF:ChessData()
  local cur = CP.cur
  if cur and cur.kind == "cpu" and not cur.over then
    local s = cur.g:Save()
    c.cpuGame = { fen = s.fen, moves = s.moves, color = cur.color, level = cur.level, rated = cur.rated or nil,
                  undos = cur.undos, hints = cur.hints, seed = cur.seed, at = serverNow(),
                  sess = cur.live and SESSION or nil, my = cur.live and cur.myTime or nil, myAt = cur.live and cur.myAt or nil }
  elseif not (cur and cur.kind == "cpu") then
    -- (another kind of game on screen: the computer game stays saved)
  else
    c.cpuGame = nil
  end
end
CP.CpuSave = cpuSave

local function levelNum(n) local _, i = AI.Level(n); return i end
CP.LevelNum = levelNum
local function levelInfo(n) return (AI.Level(n)) end

-- a level record (the realm board): only a rated checkmate of the computer in a game started and finished in this
-- session's normal flow (cur.live: not brought back from a save after a /reload), with the seeded think, no Undo or Hint, never a
-- test game or position, and inside the bounds (CP.RecordOK). Returns your moves and your thinking time, or nil.
local function fairRecord(cur, result, reason)
  if result ~= "win" or reason ~= "checkmate" then return nil end
  if not (cur.rated and cur.live and cur.seed) or cur.boost or cur.fromTest then return nil end
  if (cur.undos or 0) ~= 0 or (cur.hints or 0) ~= 0 then return nil end
  local st, winner = cur.g:Status()
  if st ~= "checkmate" or winner ~= cur.color then return nil end
  local mv = cur.g:MovesPlayed()
  local secs = math.ceil(max(0, finite(cur.myTime, 0)))
  if not CP.RecordOK(mv, secs, cur.color) then return nil end
  return mv, secs
end
CP.FairRecord = fairRecord

local thinkFor   -- forward
local function endCpu(cur, result, reason)
  if cur.over then return end
  AI.Cancel()
  cur.over, cur.result, cur.reason = true, result, reason
  cur.hint = nil
  local c = TCF:ChessData()
  c.cpuGame = nil
  local score = result == "win" and 1 or result == "loss" and 0 or 0.5
  local lv = levelInfo(cur.level)
  local lr = c.levels[cur.level]
  if cur.rated then
    local change = CP.Change(c.cpu.r, c.cpu.n, lv.rating, score)
    cur.change = change
    cur.before = c.cpu.r
    record(c.cpu, change, score)
    if cur.boost then c.cpu.boost = true end
    if not cur.boost then c.who = TCF.charKey end
  else
    record(c.cpu, nil, score)   -- (unrated: the wins and losses count, the rating and its games stay)
  end
  if lr then
    if cur.rated then lr.rg = lr.rg + 1 end
    if score == 1 then
      local mv, secs = fairRecord(cur, result, reason)
      if mv then
        lr.fw = lr.fw + 1
        if not lr.bm or mv < lr.bm or (mv == lr.bm and secs < lr.bs) then lr.bm, lr.bs = mv, secs; cur.best = { moves = mv, secs = secs } end
      end
      lr.w = lr.w + 1
      if (cur.undos or 0) == 0 and (cur.hints or 0) == 0 and not cur.boost and not cur.fromTest then
        lr.clean = lr.clean + 1
        local mv = cur.g:MovesPlayed()
        if not lr.fewest or mv < lr.fewest then lr.fewest = mv end
        if not cur.rated then c.who = c.who or TCF.charKey end
      end
    elseif score == 0 then lr.l = lr.l + 1 else lr.d = lr.d + 1 end
  end
  afterRating()
  if TCF.PlaySound then TCF:PlaySound(result == "win" and "level" or "click") end
  notify("end", "cpu", result, reason)
end

-- the board's own ending after a move (mate, stalemate, the draw rules), for the computer game
local function cpuCheckEnd(cur)
  local st, winner = cur.g:Status()
  if st == "play" then return false end
  if st == "checkmate" then endCpu(cur, winner == cur.color and "win" or "loss", "checkmate")
  else endCpu(cur, "draw", st) end
  return true
end

-- the computer's random numbers in a rated game: from the game's seed and the move number, so a /reload while
-- it thinks gives the same move (and an empty hash table for the levels that pick at random)
local function seeded(seed)
  local s = floor(seed) % 2147483647
  if s <= 0 then s = s + 2147483646 end
  return function(n)
    s = (s * 16807) % 2147483647
    return floor(s / 2147483647 * n) + 1
  end
end
CP.Seeded = seeded
local function thinkOpts(cur)
  if not cur.rated then return nil end
  cur.seed = cur.seed or random(1, 1073741823)
  local lv = levelInfo(cur.level)
  return { random = seeded(cur.seed + cur.g:Ply() * 7919), fresh = ((lv.noise or 0) > 0 or (lv.blunder or 0) > 0) or nil }
end
CP.ThinkOpts = thinkOpts

thinkFor = function(cur)
  if not cur or cur.over or cur.kind ~= "cpu" or cur.g:Turn() == cur.color then return end
  cur.thinking = true
  local id = {}
  cur.thinkId = id
  notify("think", true)
  AI.Think(cur.g, cur.level, function(uci)
    if CP.cur ~= cur or cur.thinkId ~= id or cur.over then return end
    cur.thinking = false
    local rec = uci and cur.g:Move(uci)
    if not rec then
      -- (never: the computer always has a move while the game is on) a draw rather than a stuck board
      endCpu(cur, "draw", "material")
      return
    end
    cur.myAt = now()   -- (your thinking time starts)
    cpuSave()
    notify("move", rec, "cpu")
    cpuCheckEnd(cur)
  end, thinkOpts(cur))
end
CP.ThinkFor = thinkFor

-- a new game against the computer: level 1..8, color "w" / "b" / "r", rated true or false. opts.fen: a start
-- position (TestTools); opts.boost: a test game (never on the realm board)
function TCF:ChessNewCpu(level, color, rated, opts)
  if not self.db then return false end
  local c = self:ChessData()
  if CP.net and CP.net.state ~= "over" and CP.net.state ~= "invited" and CP.net.state ~= "asking" then
    return false, "Finish your game with " .. CP.ShortName(CP.net.opp) .. " first."
  end
  local cur = CP.cur
  if cur and cur.kind == "cpu" and not cur.over and cur.rated and cur.g:Ply() >= 2 then
    return false, "Resign this rated game first. Rated games count to the end."
  end
  local saved = CP.SavedCpu and CP.SavedCpu()
  if saved and saved.rated and not (opts and opts.fen) then
    return false, "Finish your rated game against " .. levelInfo(saved.level).name .. " first."
  end
  level = levelNum(tonumber(level) or c.opts.level)
  if color ~= "w" and color ~= "b" and color ~= "r" then color = c.opts.color end
  c.opts.level, c.opts.color, c.opts.rated = level, color, rated and true or false
  if color == "r" then color = random(2) == 1 and "w" or "b" end
  local g, err = Chess.NewGame(opts and opts.fen)
  if not g then return false, err end
  AI.Cancel()
  CP.cur = { kind = "cpu", g = g, color = color, level = level, rated = (rated and not (opts and opts.fen)) and true or nil,
             undos = 0, hints = 0, boost = opts and opts.boost or nil, fromTest = (opts and opts.fen) and true or nil,
             seed = random(1, 1073741823), live = true, myTime = 0 }
  if g:Turn() == color then CP.cur.myAt = now() end
  cpuSave()
  notify("start", "cpu")
  thinkFor(CP.cur)
  return true
end

-- the saved game against the computer back on the board (after a /reload); true when there was one
local function cpuRestore()
  local c = TCF:ChessData()
  local s = c.cpuGame
  if type(s) ~= "table" then return false end
  local g = Chess.LoadGame({ fen = s.fen, moves = s.moves })
  if not g or g:IsOver() then c.cpuGame = nil; return false end
  CP.cur = { kind = "cpu", g = g, color = (s.color == "b") and "b" or "w", level = levelNum(tonumber(s.level) or 3),
             rated = s.rated and true or nil, undos = floor(clamp(s.undos, 0, 9999, 0)), hints = floor(clamp(s.hints, 0, 9999, 0)),
             seed = floor(clamp(s.seed, 1, 1073741823, random(1, 1073741823))) }
  if s.sess == SESSION and type(s.my) == "number" then
    -- (put aside in this session: still live, and the time away counts as your thinking time when it was your move)
    local cur = CP.cur
    cur.live, cur.myTime = true, max(0, finite(s.my, 0))
    if g:Turn() == cur.color then cur.myAt = finite(s.myAt, now()) end
  end
  return true
end
CP.CpuRestore = cpuRestore

-- the saved game against the computer back on the board (after a game with a player)
function TCF:ChessResumeCpu()
  if CP.net and CP.net.state == "play" then return false, "Finish your game with " .. CP.ShortName(CP.net.opp) .. " first." end
  local cur = CP.cur
  if cur and cur.kind == "cpu" and not cur.over then return true end
  if not cpuRestore() then return false end
  notify("start", "cpu")
  thinkFor(CP.cur)
  return true
end
function CP.SavedCpu()
  local s = TCF:ChessData().cpuGame
  local cur = CP.cur
  if type(s) ~= "table" or (cur and cur.kind == "cpu" and not cur.over) then return nil end
  return s
end

-- takes back your last move (and the computer's answer): unrated games against the computer only
function TCF:ChessUndo()
  local cur = CP.cur
  if not cur or cur.kind ~= "cpu" then return false end
  if cur.rated then return false, "Rated games have no Undo." end
  if cur.over then return false end
  local g = cur.g
  if g:Ply() == 0 then return false end
  AI.Cancel(); cur.thinking = false
  -- back to the last position where it was your move
  if g:Turn() == cur.color then g:Undo() end
  if g:Ply() > 0 and g:Turn() ~= cur.color then g:Undo() end
  if g:Turn() ~= cur.color then
    -- (the computer made the first move: it plays it again)
    cur.undos = cur.undos + 1; cur.hint = nil
    cpuSave(); notify("undo"); thinkFor(cur)
    return true
  end
  cur.undos = cur.undos + 1
  cur.hint = nil
  cpuSave()
  notify("undo")
  return true
end

-- a hint for your move (unrated games against the computer): thinks like level 5 for a moment, then
-- CP.cur.hint = { from, to } and notify("hint")
CP.HINT_LEVEL = { name = "Hint", rating = 0, depth = 4, time = 0.6, noise = 0, blunder = 0, minTime = 0 }
function TCF:ChessHint()
  local cur = CP.cur
  if not cur or cur.kind ~= "cpu" or cur.over then return false end
  if cur.rated then return false, "Rated games have no Hint." end
  if cur.g:Turn() ~= cur.color or cur.thinking then return false end
  cur.hints = cur.hints + 1
  cur.hinting = true
  cpuSave()
  notify("think", "hint")
  AI.Think(cur.g, CP.HINT_LEVEL, function(uci)
    if CP.cur ~= cur or cur.over then return end
    cur.hinting = false
    if uci then cur.hint = { from = uci:sub(1, 2), to = uci:sub(3, 4), uci = uci } end
    notify("hint", cur.hint)
  end)
  return true
end

---------------------------------------------------------------- moves (every kind of game)
-- your move (UCI); returns the move record or nil and why
function TCF:ChessMove(uci)
  local cur = CP.cur
  if not cur or cur.over then return nil, "The game is over." end
  if type(uci) ~= "string" or not Chess.ValidUCI(uci) then return nil, "That isn't a move." end
  if not myTurn(cur) then return nil, "It isn't your move." end
  if cur.kind == "pvp" then return CP.NetMove(uci) end
  if cur.kind == "self" then return CP.SelfMove(uci) end
  if cur.thinking or cur.hinting then
    if cur.hinting then AI.Cancel(); cur.hinting = false else return nil, "The computer is thinking." end
  end
  local rec, why = cur.g:Move(uci)
  if not rec then return nil, why end
  cur.hint = nil
  if cur.myAt then cur.myTime = (cur.myTime or 0) + max(0, now() - cur.myAt); cur.myAt = nil end
  cpuSave()
  notify("move", rec, "me")
  if not cpuCheckEnd(cur) then thinkFor(cur) end
  return rec
end

-- resign the game on the board
function TCF:ChessResign()
  local cur = CP.cur
  if not cur or cur.over then return false end
  if cur.kind == "cpu" then endCpu(cur, "loss", "resign"); return true end
  return CP.NetResign()
end

---------------------------------------------------------------- against a player
local function base(name)
  if type(name) ~= "string" or isSecret(name) or name == "" then return nil end
  local b = name:match("^([^%-]+)")
  return b and b:gsub("%s", ""):lower() or nil
end
CP.Base = base
function CP.ShortName(full)
  if type(full) ~= "string" or isSecret(full) then return "Your friend" end
  return full:match("^([^%-]+)") or full
end
local function isMe(sender)
  if TCF.DR and TCF.DR.IsMe then return TCF.DR.IsMe(sender) end
  if TCF.PartyIsMe then return TCF.PartyIsMe(sender) end
  return false
end
local function inGroup()
  if not IsInGroup then return false end
  local ok, g = pcall(IsInGroup)
  return ok and g and true or false
end
local function member(name)
  if TCF.DR and TCF.DR.Member then return TCF.DR.Member(name) end
end
local function groupChat()
  local home = LE_PARTY_CATEGORY_HOME and IsInGroup and IsInGroup(LE_PARTY_CATEGORY_HOME)
  local inst = LE_PARTY_CATEGORY_INSTANCE and IsInGroup and IsInGroup(LE_PARTY_CATEGORY_INSTANCE)
  if inst and not home then return "INSTANCE_CHAT" end
  if IsInRaid and IsInRaid() then return "RAID" end
  return "PARTY"
end
-- a name a player typed: letters (and one space inside, as WoW: Forever allows), maybe "-Realm"
function CP.ValidName(s)
  if type(s) ~= "string" or isSecret(s) then return false end
  s = s:gsub("^%s+", ""):gsub("%s+$", "")
  if #s < 2 or #s > 60 or s:find("[;|:,%c]") then return false end
  local n, r = s:match("^([^%-]+)%-?(.*)$")
  if not n or #n < 2 or #n > 48 or n:find("%s%s") then return false end
  if not n:find("^[%a\128-\255 ]+$") then return false end
  if r ~= "" and not r:find("^[^%s]+$") then return false end
  return true, s
end

local sentLog = {}   -- (tests read CP.sentLog)
CP.sentLog = sentLog
-- one message to the opponent of d: the group channel when they are in your group, else a whisper
local function rawSend(text, d, forceWhisper)
  local api = C_ChatInfo and C_ChatInfo.SendAddonMessage
  if not api or not d then return false end
  local m = not forceWhisper and member(d.opp)
  local ch, target
  if m and not m.missing and inGroup() then ch = groupChat() else ch, target = "WHISPER", d.opp end
  if ch == "WHISPER" and (type(target) ~= "string" or target == "") then return false end
  local ok, res = pcall(api, PREFIX, text, ch, target)
  local sent = ok and (res == nil or res == true or res == 0 or
    (Enum and Enum.SendAddonMessageResult and res == Enum.SendAddonMessageResult.Success)) and true or false
  if sent then
    d.sentAt = now()
    sentLog[#sentLog + 1] = text
    if #sentLog > 40 then table.remove(sentLog, 1) end
  end
  return sent
end
local function send(d, kind, ...)
  if not d or d.test then return true end
  return rawSend(table.concat({ kind, VER, d.id, ... }, ";"), d)
end
CP.Send = send

local function newId() return string.format("%06x", random(0, 0xffffff)) end
local function clk10(s) return floor(max(0, min(CP.MAX_CLOCK10 / 10, finite(s, 0))) * 10 + 0.5) end

-- a move list (UCI) as C6 parts of up to CHUNK moves
local function sendList(d, list)
  local parts = max(1, math.ceil(#list / CHUNK))
  for p = 1, parts do
    local chunk = {}
    for i = (p - 1) * CHUNK + 1, min(#list, p * CHUNK) do chunk[#chunk + 1] = list[i] end
    send(d, "C6", p, parts, #list, table.concat(chunk, "."))
  end
end

-- a new turn: its start (for the move limit and for a claim against us) and the longest silence in it
local function newTurn(d, t)
  d.turnStart = t
  d.maxQuiet = 0
end

-- the net game's save (resumed after a /reload on the character that played it)
local function netSave(d)
  local c = TCF:ChessData()
  if not d or d.test or d.state ~= "play" then
    -- (another character's saved game stays until it is finished there or resigned)
    if not (type(c.net) == "table" and c.net.char and TCF.charKey and c.net.char ~= TCF.charKey) then c.net = nil end
    return
  end
  local s = d.g:Save()
  local t = now()
  local cw, cb = finite(d.clock and d.clock.w, 0), finite(d.clock and d.clock.b, 0)
  -- the clock of the side to move, as it is right now
  if d.tc > 0 and d.g:Ply() >= 2 and d.turnAt then
    local side = d.g:Turn()
    if side == "w" then cw = max(0, cw - (t - d.turnAt)) else cb = max(0, cb - (t - d.turnAt)) end
  end
  local srv = serverNow()
  c.net = { id = d.id, char = TCF.charKey, opp = d.opp, role = d.role, color = d.color, tc = d.tc, fen = s.fen, moves = s.moves,
            cw = max(0, min(3600, cw)), cb = max(0, min(3600, cb)), myR = d.myR, myN = d.myN, oppR = d.oppR, oppN = d.oppN,
            drawOffer = d.drawOffer, at = srv, ts = srv - floor(max(0, t - (d.turnStart or t))) }
end
CP.NetSave = netSave

-- (a board ending: the moves are kept, so a player who missed the last move gets it later)
local BOARD_END = { checkmate = true, stalemate = true, repetition = true, fifty = true, material = true, length = true }
local function addEnded(id, k, ply, why, tell, moves)
  local c = TCF:ChessData()
  c.ended[id] = { k = k, why = why, ply = ply or 0, at = serverNow(), tell = tell, m = moves }
  local n, oldK, oldAt = 0, nil, nil
  for key, e in pairs(c.ended) do
    n = n + 1
    local at = type(e) == "table" and tonumber(e.at) or -1
    if not oldAt or at < oldAt then oldK, oldAt = key, at end
  end
  if n > MAX_ENDED and oldK then c.ended[oldK] = nil end
end

-- the opponent's clock and yours as they run now (seconds), for the screen
function CP.Clocks(d)
  d = d or CP.cur
  if not d or not d.clock then return nil end
  local w, b = d.clock.w, d.clock.b
  if not d.over and d.tc > 0 and d.g:Ply() >= 2 and d.turnAt then
    local e = now() - d.turnAt
    if d.g:Turn() == "w" then w = w - e else b = b - e end
  end
  return max(0, w), max(0, b), w, b
end

-- "flagged" ran out of time: a loss for that side, or a draw when the other side can't checkmate. Returns the
-- result for you and the reason.
local function flagResult(d, flagged)
  local other = flagged == "w" and "b" or "w"
  if d.g and not d.g:CanMate(other) then return "draw", "timedraw" end
  return flagged == d.color and "loss" or "win", "time"
end
CP.FlagResult = flagResult

-- the game ends: result "win" / "loss" / "draw" / "abort" for you; reason; tell: the C4 kind to send (and send
-- again until it is answered)
local function netFinish(d, result, reason, tell)
  if d.state == "over" or d.over then return end
  d.state, d.over, d.result, d.reason = "over", true, result, reason
  d.endedAt = now()
  d.needAck = nil
  local c = TCF:ChessData()
  if not d.test then c.net = nil end
  local ply = d.g and d.g:Ply() or 0
  if tell then
    d.pending = { kind = tell, ply = ply, at = now(), tries = 1 }
    send(d, "C4", tell, ply)
  end
  if result ~= "abort" and d.g then
    local score = result == "win" and 1 or result == "loss" and 0 or 0.5
    local mine = CP.Change(d.myR, d.myN, d.oppR, score)
    local theirs = CP.Change(d.oppR, d.oppN, d.myR, 1 - score)
    d.change = { me = mine, opp = theirs }
    if not d.test then
      d.before = c.pvp.r
      record(c.pvp, mine, score)
      c.who = TCF.charKey
      afterRating()
    end
  end
  if not d.test then
    local k = result == "win" and "W" or result == "loss" and "L" or result == "draw" and "D" or "X"
    local moves = (BOARD_END[reason] and d.g) and d.g:Save().moves or nil
    -- (how a late player hears it: what we sent, else what fits the result)
    local how = tell or (k == "W" and "w" or k == "L" and "r" or k == "D" and "a" or "x")
    addEnded(d.id, k, ply, reason, how, moves)
  end
  if TCF.PlaySound then TCF:PlaySound(result == "win" and "level" or "click") end
  notify("end", "pvp", result, reason)
end
CP.NetFinish = netFinish

-- the board's own ending after a move
local function netCheckEnd(d)
  local st, winner = d.g:Status()
  if st == "play" then
    if d.g:Ply() >= CP.MAX_PLIES then netFinish(d, "draw", "length"); return true end
    return false
  end
  if st == "checkmate" then netFinish(d, winner == d.color and "win" or "loss", "checkmate")
  else netFinish(d, "draw", st) end
  return true
end

local function syncSend(d, kind)
  local t = now()
  d.syncAt = d.syncAt or {}
  if t - (d.syncAt[kind] or -1e9) < SYNC_GAP then return false end
  d.syncAt[kind] = t
  if kind == "C5" then
    local w, b = CP.Clocks(d)
    send(d, "C5", d.g:Ply(), posHash(d.g), clk10(w or 0), clk10(b or 0))
  else
    sendList(d, d.g:Moves())
  end
  return true
end
CP.SyncSend = syncSend

local function startPlay(d, myColor)
  local cur = CP.cur
  if cur and cur.kind == "cpu" and not cur.over then AI.Cancel(); cur.thinking, cur.hinting = false, false end
  d.color = myColor
  d.g = d.g or Chess.NewGame()
  d.state = "play"
  local secs = (d.tc or 0) * 60
  d.clock = { w = secs, b = secs }
  local t = now()
  d.turnAt, d.heardAt, d.keepAt = t, t, t
  newTurn(d, t)
  CP.cur = d
  d.kind = d.test and "self" or "pvp"
  netSave(d)
  if not d.test then
    -- the challenger says it heard the yes (the other side sends its yes again until it hears from us)
    if d.role == "out" then syncSend(d, "C5") else d.needAck = { at = t, tries = 1 } end
  end
  if TCF.PlaySound then TCF:PlaySound("click") end
  notify("start", "pvp")
end

-- another character of this account has a game against a player going (saved on that character)
local function elsewhere()
  if not TCF.db then return nil end
  local s = TCF:ChessData().net
  if type(s) == "table" and s.char and TCF.charKey and s.char ~= TCF.charKey and not (CP.net and CP.net.state ~= "over") then return s end
end
CP.Elsewhere = elsewhere
local function charName(key) return type(key) == "string" and (key:match("^([^%-]+)") or key) or "another character" end
function CP.ElsewhereText()
  local s = elsewhere()
  if not s then return nil end
  return string.format("Your game with %s is on %s. Finish it there, or resign it here.", CP.ShortName(s.opp), charName(s.char))
end

local function busy()
  local d = CP.net
  return (d ~= nil and d.state ~= "over") or elsewhere() ~= nil
end
CP.Busy = busy

-- resign the game another character of the account has going (one rating, one game at a time). The other
-- player claims it when that character doesn't answer, and both screens show the same changes.
function TCF:ChessResignElsewhere()
  local s = elsewhere()
  if not s then return false end
  local c = self:ChessData()
  local myR = floor(clamp(s.myR, CP.MIN_RATING, CP.MAX_RATING, CP.START_RATING))
  local myN = floor(clamp(s.myN, 0, 999999, 0))
  local oppR = floor(clamp(s.oppR, CP.MIN_RATING, CP.MAX_RATING, CP.START_RATING))
  local change = CP.Change(myR, myN, oppR, 0)
  local ply = 0
  if type(s.moves) == "string" then for _ in s.moves:gmatch("%S+") do ply = ply + 1 end end
  c.net = nil
  if ply >= CP.ABORT_PLIES then
    record(c.pvp, change, 0)
    c.who = TCF.charKey
    afterRating()
  else change = nil end
  if type(s.id) == "string" then addEnded(s.id, change and "L" or "X", ply, change and "resign" or "abort", change and "r" or "x") end
  notify("state", "resigned")
  return true, change
end

-- challenge a player by name (a group member's name as TCF:PartyMembers gives it, or a name typed in):
-- tc 0, 5 or 15 (minutes each), col "w" / "b" / "r" (the colour you want)
function TCF:ChessChallenge(name, tc, col)
  if not self.db then return false end
  local c = self:ChessData()
  if elsewhere() then return false, CP.ElsewhereText() end
  if busy() then return false, "You already have a chess game with a player going." end
  tc = tonumber(tc) or 0
  if tc ~= 0 and tc ~= 5 and tc ~= 15 then return false, "Pick a time: untimed, 15 minutes or 5 minutes." end
  if col ~= "w" and col ~= "b" and col ~= "r" then col = "r" end
  if InCombatLockdown and InCombatLockdown() then return false, "Chess games can't start in combat." end
  local m = member(name)
  local full, target
  if m then
    full = m.sender or m.name
    target = (TCF.DR and TCF.DR.TargetName and TCF.DR.TargetName(m)) or m.name
  else
    local ok, clean = CP.ValidName(name)
    if not ok then return false, "Type a character's name, like Bob or Bob-Realm." end
    full, target = clean, clean
  end
  if isMe(full) then return false, "That's you. Pick another player." end
  -- (a game against the computer on the board goes on while you wait; it pauses if the challenge is accepted)
  c.opts.tc, c.opts.pcolor = tc, col
  local d = { id = newId(), role = "out", opp = full, oppBase = base(full), state = "asking", tc = tc, want = col,
              expires = now() + CP.INVITE_TIME, myR = c.pvp.r, myN = c.pvp.n }
  CP.net = d
  send(d, "C1", target, tc, col, d.myR, d.myN)
  notify("state", "asking")
  return true
end

function TCF:ChessWithdraw()
  local d = CP.net
  if not d or d.state ~= "asking" then return false end
  send(d, "C4", "x", 0)
  d.state, d.over, d.result = "over", true, "withdrawn"
  notify("state", "withdrawn")
  return true
end

-- a player who keeps asking: muted for a while (longer the second time)
local muted, muteLog = {}, {}
local function mute(b, secs)
  b = b or ""
  local t = now()
  if muteLog[b] and t - muteLog[b] < MUTE_AGAIN then secs = MUTE_AGAIN end
  muteLog[b] = t
  muted[b] = t + secs
end

-- answer the challenge you were sent
function TCF:ChessAnswer(accept)
  local d = CP.net
  if not d or d.state ~= "invited" then return false end
  if not accept then
    send(d, "C2", "n", "", "", "")
    mute(d.oppBase, MUTE_AFTER_NO)
    d.state, d.over, d.result = "over", true, "declined"
    notify("state", "declined")
    return true
  end
  local c = self:ChessData()
  d.myR, d.myN = c.pvp.r, c.pvp.n
  local theirs = d.want
  if theirs == "r" then theirs = random(2) == 1 and "w" or "b" end
  d.theirCol = theirs
  send(d, "C2", "y", theirs, d.myR, d.myN)
  startPlay(d, theirs == "w" and "b" or "w")
  return true
end

-- my move in a game against a player
function CP.NetMove(uci)
  local d = CP.net
  if not d or d.state ~= "play" or d ~= CP.cur then return nil, "No game is running." end
  local g = d.g
  local plyBefore = g:Ply()
  local rec, why = g:Move(uci)
  if not rec then return nil, why end
  local t = now()
  local side = rec.color
  if d.tc > 0 and plyBefore >= 2 then d.clock[side] = max(0, d.clock[side] - (t - d.turnAt)) end
  d.turnAt = t
  newTurn(d, t)
  if d.drawOffer == "opp" then d.drawOffer = nil end   -- (a move says no to their offer; my own offer stands)
  local ply = g:Ply()
  d.unacked = { ply = ply, at = t, tries = 1 }
  send(d, "C3", ply, rec.uci, posHash(g), d.tc > 0 and clk10(d.clock[side]) or 0)
  netSave(d)
  notify("move", rec, "me")
  netCheckEnd(d)
  return rec
end

function CP.NetResign()
  local d = CP.net
  if not d or d.state ~= "play" then return false end
  if d.test then netFinish(d, "loss", "resign"); return true end
  netFinish(d, "loss", "resign", "r")
  return true
end

function TCF:ChessOfferDraw()
  local d = CP.net
  if not d or d.state ~= "play" or d ~= CP.cur then return false end
  if d.drawOffer == "opp" then return TCF:ChessAnswerDraw(true) end
  if d.drawOffer == "me" then return false, "You already offered a draw." end
  if d.test then d.drawOffer = "opp"; notify("draw", "opp"); return true end
  d.drawOffer = "me"
  send(d, "C4", "d", d.g:Ply())
  netSave(d)
  notify("draw", "me")
  return true
end

function TCF:ChessAnswerDraw(yes)
  local d = CP.net
  if not d or d.state ~= "play" or d.drawOffer ~= "opp" then return false end
  if yes then
    if d.test then netFinish(d, "draw", "agreed") else netFinish(d, "draw", "agreed", "a") end
  else
    d.drawOffer = nil
    send(d, "C4", "n", d.g:Ply())
    netSave(d)
    notify("draw", nil)
  end
  return true
end

-- the other player is gone (CP.GONE_TIME without a word on their turn), took CP.MOVE_LIMIT over a move in an
-- untimed game, or their clock ran out and they said nothing: claim the win, or abort a game that has barely started
function CP.CanClaim(d)
  d = d or CP.net
  if not d or d.state ~= "play" or d.test then return false end
  if d.g:Turn() == d.color then return false end
  local t = now()
  local early = d.g:Ply() < CP.ABORT_PLIES
  if t - (d.heardAt or t) >= CP.GONE_TIME then return true, early and "abort" or "gone" end
  if d.tc == 0 and t - (d.turnStart or t) >= CP.MOVE_LIMIT then return true, early and "abort" or "slow" end
  if d.tc > 0 then
    local _, _, w, b = CP.Clocks(d)
    local left = d.color == "w" and b or w
    if left <= -CP.FLAG_GRACE then return true, "time" end
  end
  return false
end
-- seconds until a claim (for the screen), or nil
function CP.ClaimIn(d)
  d = d or CP.net
  if not d or d.state ~= "play" or d.test or d.g:Turn() == d.color then return nil end
  local t = now()
  local left = CP.GONE_TIME - (t - (d.heardAt or t))
  if d.tc == 0 then left = min(left, CP.MOVE_LIMIT - (t - (d.turnStart or t))) end
  return max(0, left)
end
function TCF:ChessClaim()
  local d = CP.net
  local ok, how = CP.CanClaim(d)
  if not ok then return false end
  if how == "abort" then netFinish(d, "abort", "abort", "x")
  elseif how == "time" then
    local res, why = flagResult(d, d.color == "w" and "b" or "w")
    netFinish(d, res, why, "w")
  else netFinish(d, "win", how, "w") end
  return true
end
-- abort a game with fewer than 2 moves (either player)
function TCF:ChessAbort()
  local d = CP.net
  if not d or d.state ~= "play" or d.g:Ply() >= CP.ABORT_PLIES then return false end
  netFinish(d, "abort", "abort", d.test and nil or "x")
  return true
end

---------------------------------------------------------------- the test game against yourself (TestTools)
function TCF:ChessSelfGame(tc)
  if busy() then return false, "A game with a player is running." end
  local d = { id = "000000", role = "out", opp = CP.TEST_OPP, oppBase = "mirrorcat", state = "asking", tc = tonumber(tc) or 5,
              test = true, myR = self:ChessData().pvp.r, myN = self:ChessData().pvp.n, oppR = 1500, oppN = 30 }
  CP.net = d
  startPlay(d, "w")
  return true
end
function CP.SelfMove(uci)
  local d = CP.net
  if not d or not d.test or d.state ~= "play" then return nil end
  local plyBefore = d.g:Ply()
  local rec, why = d.g:Move(uci)
  if not rec then return nil, why end
  local t = now()
  if d.tc > 0 and plyBefore >= 2 then d.clock[rec.color] = max(0, d.clock[rec.color] - (t - d.turnAt)) end
  d.turnAt = t
  newTurn(d, t)
  d.drawOffer = nil
  notify("move", rec, "me")
  local st, winner = d.g:Status()
  if st ~= "play" then
    netFinish(d, st == "checkmate" and (winner == "w" and "win" or "loss") or "draw", st)
  end
  return rec
end

---------------------------------------------------------------- incoming messages
local inLog = {}
local function allow(sender)
  local b = base(sender) or "?"
  local t = now()
  local s = inLog[b]
  if not s then s = { n = 0, at = t }; inLog[b] = s end
  if t - s.at > IN_WINDOW then s.n, s.at = 0, t end
  s.n = s.n + 1
  return s.n <= IN_MAX, s
end

local function oppOf(sender)
  local d = CP.net
  if d and d.oppBase == base(sender) then return d end
end

-- on your ignore list
local function ignored(name)
  local short = CP.ShortName(name)
  for _, fn in ipairs({ C_FriendList and C_FriendList.IsIgnored, IsIgnored }) do
    if type(fn) == "function" then
      for _, n in ipairs({ name, short }) do
        local ok, r = pcall(fn, n)
        if ok and r then return true end
      end
    end
  end
  return false
end
-- in your group, a friend, or in your guild
local function known(name)
  if member(name) then return true end
  local short = CP.ShortName(name)
  local fi = C_FriendList and C_FriendList.GetFriendInfo
  if type(fi) == "function" then
    local ok, info = pcall(fi, short)
    if ok and info then return true end
  end
  if IsInGuild and GetNumGuildMembers and GetGuildRosterInfo then
    local ok, g = pcall(IsInGuild)
    if ok and g then
      local okN, n = pcall(GetNumGuildMembers)
      local b = base(name)
      for i = 1, min(1000, okN and tonumber(n) or 0) do
        local okR, nm = pcall(GetGuildRosterInfo, i)
        if okR and base(nm) == b then return true end
      end
    end
  end
  return false
end
CP.Known = known

local strangerAt = -1e9
local function onChallenge(sender, id, target, tc, col, r, n, s)
  if not isMe(target) then return end
  tc, r, n = int(tc, 0, 15), int(r, CP.MIN_RATING, CP.MAX_RATING), int(n, 0, 999999)
  if tc ~= 0 and tc ~= 5 and tc ~= 15 then return end
  if col ~= "w" and col ~= "b" and col ~= "r" then return end
  if not CP.RatingOK(r, n) then return end
  local t = now()
  if s.lastC1 and t - s.lastC1 < CHALLENGE_GAP then return end
  s.lastC1 = t
  if ignored(sender) then return end   -- (no answer and no popup for a player you ignore)
  local b = base(sender)
  local tmp = { id = id, opp = sender, oppBase = b }
  local d = CP.net
  if busy() or (InCombatLockdown and InCombatLockdown()) then
    if not (d and d.id == id) then send(tmp, "C2", "b", "", "", "") end
    return
  end
  if muted[b] and t < muted[b] then return end
  muted[b] = nil
  -- your choice of who may challenge you (New game, Player: Everyone, Friends and guild, Nobody)
  local who = TCF:ChessData().opts.invites
  local friend = known(sender)
  if who == "off" or (who == "known" and not friend) then send(tmp, "C2", "f", "", "", ""); return end
  -- a stranger's challenge pops up at most once a minute (whoever sends it)
  if not friend then
    if t - strangerAt < CP.INVITE_GAP then send(tmp, "C2", "b", "", "", ""); return end
    strangerAt = t
  end
  CP.net = { id = id, role = "in", opp = sender, oppBase = b, state = "invited", tc = tc, want = col,
             oppR = r, oppN = n, expires = t + CP.INVITE_TIME }
  if TCF.PlaySound then TCF:PlaySound("click") end
  notify("invite", CP.net)
end

local function onAnswer(d, ans, col, r, n)
  if d.state == "play" then
    if ans == "y" and d.role == "out" then syncSend(d, "C5") end   -- (our first word was lost: again)
    return
  end
  if d.state == "over" then
    -- a yes after the challenge ran out or was withdrawn: called off, so the other side isn't left waiting
    if ans == "y" and not d.g and d.role == "out" then send(d, "C4", "x", 0) end
    return
  end
  if d.state ~= "asking" then return end
  if ans == "y" then
    r, n = int(r, CP.MIN_RATING, CP.MAX_RATING), int(n, 0, 999999)
    if (col ~= "w" and col ~= "b") or not CP.RatingOK(r, n) then return end
    if d.want ~= "r" and col ~= d.want then return end
    d.oppR, d.oppN = r, n
    startPlay(d, col)
  elseif ans == "n" or ans == "b" or ans == "f" then
    d.state, d.over, d.result = "over", true, ans == "n" and "declined" or ans == "f" and "closed" or "busy"
    notify("state", d.result)
  end
end

-- C3: their move
local function onMove(d, ply, uci, hash, clk)
  local g = d.g
  local mine = g:Ply()
  if d.state ~= "play" then
    if ply <= mine then syncSend(d, "C5") end   -- (over: the last move came again; say we have it)
    return
  end
  if ply == mine + 1 and g:Turn() ~= d.color then
    local t = now()
    -- their clock as we count it: what they send can't be more than that (and the time a message takes)
    local side = g:Turn()
    local ours = d.clock[side]
    if d.tc > 0 and mine >= 2 then ours = ours - (t - d.turnAt) end
    local rec = g:Move(uci)
    if not rec then syncSend(d, "C5"); return end
    if posHash(g) ~= hash then g:Undo(); syncSend(d, "C5"); return end
    if d.tc > 0 then d.clock[side] = max(0, min(clk / 10, max(0, ours) + CP.CLOCK_LAG)) end
    d.turnAt = t
    newTurn(d, t)
    if d.drawOffer == "me" then d.drawOffer = nil end   -- (their move says no to my offer; theirs stands)
    d.unacked = nil
    d.syncAt = nil
    d.syncFails = nil
    syncSend(d, "C5")
    netSave(d)
    if TCF.PlaySound then TCF:PlaySound("click") end
    notify("move", rec, "opp")
    netCheckEnd(d)
  elseif ply <= mine then
    if g:Moves()[ply] == uci then syncSend(d, "C5") else syncSend(d, "C6") end
  else
    syncSend(d, "C5")   -- they are ahead of us: they fill us in
  end
end

-- C5: where they are
local function onWhere(d, ply, hash, cw, cb)
  local g = d.g
  local mine = g:Ply()
  if ply == mine and hash == posHash(g) then
    if d.unacked and d.unacked.ply <= ply then d.unacked = nil end
    d.resumeTries = nil
    d.syncFails = nil
    -- their own clock is theirs to say, but never more than we count
    if d.tc > 0 and d.state == "play" then
      local side = d.color == "w" and "b" or "w"
      local v = (side == "w" and cw or cb) / 10
      if g:Ply() >= 2 and g:Turn() == side then
        local t = now()
        local ours = d.clock[side] - (t - d.turnAt)
        d.clock[side] = min(v, ours); d.turnAt = t
      elseif g:Turn() ~= side then
        d.clock[side] = min(v, d.clock[side])
      end
    end
    return
  end
  if d.state ~= "play" then
    if ply < mine then syncSend(d, "C6") end   -- (a player who missed our last move: it goes to them)
    return
  end
  if ply < mine then syncSend(d, "C6")
  elseif ply > mine then syncSend(d, "C5")
  else syncSend(d, "C6") end
end

-- which colour makes move k of this game
local function moverOf(g, k)
  local first = (g:StartFEN() or ""):match(" ([wb]) ") or "w"
  if k % 2 == 1 then return first end
  return first == "w" and "b" or "w"
end
-- C6: their whole move list. Only taken when it is ours plus one move of theirs (a move we missed): a move both
-- sides have stays, and our own moves are ours alone.
local function adoptList(d, list)
  local g = d.g
  local mineList = g:Moves()
  local k = 1
  while k <= #list and k <= #mineList and list[k] == mineList[k] do k = k + 1 end
  if k > #list and k > #mineList then return "same" end
  if k > #list then return "behind" end            -- theirs is a start of ours: they are behind
  if k <= #mineList then return "mine" end         -- the lists differ: ours stays
  if #list ~= #mineList + 1 or moverOf(g, k) == d.color then return "mine" end
  if not g:Move(list[k]) then return "bad" end
  return "took"
end
CP.AdoptList = adoptList
local function onList(d, part, of, total, text)
  if d.state ~= "play" then
    -- (over: a player behind us gets our moves, so the board ending reaches them)
    if total < d.g:Ply() then syncSend(d, "C6") else syncSend(d, "C5") end
    return
  end
  if part > of then return end
  local moves = {}
  if text ~= "" then
    for u in (text .. "."):gmatch("([^%.]*)%.") do
      if not Chess.ValidUCI(u) then return end
      moves[#moves + 1] = u
    end
  end
  if #moves > CHUNK then return end
  local inb = d.inList
  if not inb or inb.of ~= of or inb.total ~= total then inb = { of = of, total = total, parts = {}, got = 0 }; d.inList = inb end
  if not inb.parts[part] then inb.got = inb.got + 1 end
  inb.parts[part] = moves
  if inb.got < of then return end
  d.inList = nil
  local list = {}
  for p = 1, of do for _, u in ipairs(inb.parts[p]) do list[#list + 1] = u end end
  if #list ~= total then return end
  local res = adoptList(d, list)
  d.resumeTries = nil
  if res == "took" then
    local t = now()
    d.turnAt = t
    newTurn(d, t)
    d.unacked = nil
    if d.drawOffer == "me" then d.drawOffer = nil end
    d.syncFails = nil
    netSave(d)
    notify("sync", "took")
    syncSend(d, "C5")
    netCheckEnd(d)
  elseif res == "same" then
    d.syncFails = nil
    syncSend(d, "C5")
  else
    -- (they are behind, or their list would change ours: ours goes to them, a few times at most, so two lists
    -- that can't agree don't talk forever)
    d.syncFails = (d.syncFails or 0) + 1
    if d.syncFails <= 4 then syncSend(d, "C6"); syncSend(d, "C5") end
  end
end

-- C4: an ending, a draw offer or an answer. Endings that would cost us are only taken when our own side agrees.
local function onKind(d, kind, ply, of)
  if kind == "k" then
    if d.pending and d.pending.kind == of then d.pending = nil end
    return
  end
  if d.state == "asking" or d.state == "invited" then
    if kind == "x" then d.state, d.over, d.result = "over", true, "withdrawn"; notify("state", "withdrawn") end
    return
  end
  if d.state ~= "play" then
    if d.over then send(d, "C4", "k", ply, kind) end   -- (they didn't hear our answer)
    return
  end
  local g = d.g
  local mine = g:Ply()
  local myMove = g:Turn() == d.color
  if kind == "d" then
    -- an offer made at this position, or just before their own move (an offer stands through the offerer's move)
    if d.drawOffer ~= "me" and (ply == mine or (ply == mine - 1 and myMove)) then d.drawOffer = "opp"; netSave(d); notify("draw", "opp") end
    return
  elseif kind == "n" then
    if d.drawOffer == "me" then d.drawOffer = nil; netSave(d); notify("draw", "declined") end
    return
  end
  if kind == "r" then netFinish(d, "win", "resign")
  elseif kind == "a" then
    if d.drawOffer ~= "me" then syncSend(d, "C5"); return end
    netFinish(d, "draw", "agreed")
  elseif kind == "t" then
    local res, why = flagResult(d, d.color == "w" and "b" or "w")
    netFinish(d, res, why)
  elseif kind == "x" or kind == "o" then
    if mine < CP.ABORT_PLIES then netFinish(d, "abort", kind == "o" and "lost" or "abort")
    elseif kind == "o" then
      -- they don't have this game any more (a lost save): our moves go to them; if they never answer with a
      -- move, the game can be claimed like any other
      d.oppLost = now()
      syncSend(d, "C6"); syncSend(d, "C5")
      return
    else syncSend(d, "C5"); return end
  elseif kind == "w" then
    -- a claim against us: only when it is our move and our side agrees (our clock ran out, we were away or out
    -- of touch for about 5 minutes on this move, or took about 10 minutes over it in an untimed game)
    if not myMove then syncSend(d, "C5"); return end
    local t = now()
    local res, why
    if d.tc > 0 then
      local _, _, w, b = CP.Clocks(d)
      if (d.color == "w" and w or b) <= 0 then res, why = flagResult(d, d.color) end
    end
    if not res then
      local quiet = max(d.maxQuiet or 0, t - (d.prevHeard or t))
      if quiet >= CP.GONE_TIME - CP.CLAIM_SLACK then res, why = "loss", "gone"
      elseif d.tc == 0 and t - (d.turnStart or t) >= CP.MOVE_LIMIT - CP.CLAIM_SLACK then res, why = "loss", "slow" end
    end
    if not res then syncSend(d, "C5"); return end
    netFinish(d, res, why)
  else return end
  send(d, "C4", "k", ply, kind)
end

-- a message about a game we finished: say how it ended (a late resync from a player who was away). A game the
-- board ended sends its moves (the late player's board finds the same ending); otherwise the ending we told.
local function answerEnded(sender, id)
  local c = TCF:ChessData()
  local e = c.ended[id]
  local tmp = { id = id, opp = sender, oppBase = base(sender) }
  if type(e) ~= "table" then send(tmp, "C4", "o", 0); return end
  if type(e.m) == "string" and e.m ~= "" then
    local list = {}
    for u in e.m:gmatch("%S+") do list[#list + 1] = u end
    sendList(tmp, list)
    return
  end
  local k = type(e.tell) == "string" and e.tell:match("^[rawxt]$") and e.tell
    or (e.k == "W" and "w" or e.k == "L" and "r" or e.k == "D" and "a" or "x")
  send(tmp, "C4", k, floor(clamp(e.ply, 0, CP.MAX_PLIES, 0)))
end

local function onAddon(prefix, text, channel, sender)
  if isSecret(prefix) or prefix ~= PREFIX then return end
  if isSecret(text) or type(text) ~= "string" or text:sub(1, 1) ~= "C" or #text > 255 then return end
  if isSecret(channel) or (channel ~= "PARTY" and channel ~= "RAID" and channel ~= "INSTANCE_CHAT" and channel ~= "WHISPER") then return end
  if isSecret(sender) or type(sender) ~= "string" or sender == "" or #sender > 80 or isMe(sender) then return end
  local kind, ver, id, rest = text:match("^(C%d);(%d+);(%x%x%x%x%x%x);(.*)$")
  if not kind or ver ~= VER then return end
  local f = {}
  for v in (rest .. ";"):gmatch("([^;]*);") do f[#f + 1] = v; if #f > 6 then return end end
  local ok, s = allow(sender)
  if not ok then return end
  if kind == "C1" then
    if #f == 5 then onChallenge(sender, id, f[1], f[2], f[3], f[4], f[5], s) end
    return
  end
  local d = oppOf(sender)
  if not d or d.id ~= id then
    -- a game we no longer have (finished while they were away)
    if (kind == "C5" or kind == "C6" or kind == "C3") and TCF:ChessData().ended[id] then
      s.endedAt = s.endedAt or -1e9
      if now() - s.endedAt >= SYNC_GAP then s.endedAt = now(); answerEnded(sender, id) end
    elseif (kind == "C5" or kind == "C6") and channel == "WHISPER" then
      -- an id we never had: say so (once in a while), so their game doesn't wait for nothing
      s.unknownAt = s.unknownAt or -1e9
      if now() - s.unknownAt >= 30 and (not d or d.state == "over") then
        s.unknownAt = now(); send({ id = id, opp = sender }, "C4", "o", 0)
      end
    end
    return
  end
  -- (heard from them: the silence before this counts toward a claim against us; "no such game" isn't a sign of life)
  local isLost = kind == "C4" and f[1] == "o"
  if d.state ~= "over" and not isLost then
    local t = now()
    d.prevHeard = d.heardAt
    if d.state == "play" and d.heardAt and t - d.heardAt > (d.maxQuiet or 0) then d.maxQuiet = t - d.heardAt end
    d.heardAt = t
    if kind ~= "C2" then d.needAck = nil end
  end
  if d.opp ~= sender and channel == "WHISPER" then d.opp = sender end   -- (the name as the game sends it)
  if kind == "C2" then
    if d.role == "out" and #f == 4 then onAnswer(d, f[1], f[2], f[3], f[4]) end
    return
  end
  if not d.g and kind ~= "C4" then return end
  if kind == "C4" then
    local k = f[1]
    local p = int(f[2], 0, CP.MAX_PLIES)
    if (#f == 2 or #f == 3) and k and k:match("^[rdnawxtok]$") and p then onKind(d, k, p, f[3]) end
    return
  end
  local ply = int(f[1], 0, CP.MAX_PLIES)
  if not ply then return end
  if kind == "C3" then
    local clk = int(f[4], 0, CP.MAX_CLOCK10)
    if #f == 4 and ply >= 1 and Chess.ValidUCI(f[2]) and f[3]:match("^%x%x%x%x%x%x%x%x$") and clk then
      onMove(d, ply, f[2], f[3], clk)
    end
  elseif kind == "C5" then
    local cw, cb = int(f[3], 0, CP.MAX_CLOCK10), int(f[4], 0, CP.MAX_CLOCK10)
    if #f == 4 and f[2]:match("^%x%x%x%x%x%x%x%x$") and cw and cb then onWhere(d, ply, f[2], cw, cb) end
  elseif kind == "C6" then
    local of, total = int(f[2], 1, 20), int(f[3], 0, CP.MAX_PLIES)
    if #f == 4 and of and total and ply >= 1 and #f[4] <= 220 then onList(d, ply, of, total, f[4]) end
  end
end
CP.OnAddon = onAddon

---------------------------------------------------------------- timers
local function tick()
  local d = CP.net
  if not d then return end
  local t = now()
  if d.state == "asking" and t >= d.expires then
    d.state, d.over, d.result = "over", true, "noanswer"
    notify("state", "noanswer")
    return
  elseif d.state == "invited" and t >= d.expires then
    send(d, "C2", "n", "", "", "")
    mute(d.oppBase, MUTE_AFTER_EXPIRED)
    d.state, d.over, d.result = "over", true, "expired"
    notify("state", "expired")
    return
  end
  if d.test then
    if d.state == "play" and d.tc > 0 then
      local w, b = CP.Clocks(d)
      local side = d.g:Turn()
      if (side == "w" and w or b) <= 0 then
        local res, why = flagResult(d, side)   -- (the test game is played from White's side)
        netFinish(d, res, why)
      end
    end
    return
  end
  if d.state == "play" then
    -- my clock ran out on my turn: I lose (or draw, when they can't checkmate), and they hear it
    if d.tc > 0 and d.g:Turn() == d.color and d.g:Ply() >= 2 then
      local w, b = CP.Clocks(d)
      if (d.color == "w" and w or b) <= 0 then
        local res, why = flagResult(d, d.color)
        netFinish(d, res, why, "t"); return
      end
    end
    -- my yes not heard yet (nothing from the challenger since): again
    local a = d.needAck
    if a and t - a.at >= RESEND then
      if a.tries >= RESEND_TRIES or not d.theirCol then d.needAck = nil
      else a.tries, a.at = a.tries + 1, t; send(d, "C2", "y", d.theirCol, d.myR, d.myN) end
    end
    -- my last move not answered: again
    local u = d.unacked
    if u and t - u.at >= RESEND then
      if u.tries >= RESEND_TRIES or u.ply ~= d.g:Ply() then d.unacked = nil
      else
        u.tries, u.at = u.tries + 1, t
        local list = d.g:Moves()
        local side = d.color
        send(d, "C3", u.ply, list[u.ply], posHash(d.g), d.tc > 0 and clk10(d.clock[side]) or 0)
      end
    end
    -- back after a /reload: my move list, a few times until they answer
    if d.resumeTries and t >= (d.resumeAt or 0) then
      if d.resumeTries >= RESUME_TRIES then d.resumeTries = nil
      else
        d.resumeTries, d.resumeAt = d.resumeTries + 1, t + RESUME_GAP
        d.syncAt = nil
        syncSend(d, "C6"); syncSend(d, "C5")
      end
    end
    -- where I am, now and then (so a player who goes away shows). The player to move keeps saying it (they are
    -- thinking, not gone); the one waiting only while they hear the other.
    if t - (d.keepAt or 0) >= KEEPALIVE then
      d.keepAt = t
      local quiet = t - (d.heardAt or 0)
      local myMove = d.g:Turn() == d.color
      if quiet < KEEPALIVE_QUIET or (myMove and quiet < CP.MOVE_LIMIT + KEEPALIVE) then d.syncAt = nil; syncSend(d, "C5") end
    end
  elseif d.state == "over" then
    local p = d.pending
    if p and t - p.at >= RESEND then
      if p.tries >= RESEND_TRIES then d.pending = nil
      else p.tries, p.at = p.tries + 1, t; send(d, "C4", p.kind, p.ply) end
    end
    -- the final move not answered yet: again (a board ending has no C4)
    local u = d.unacked
    if u and t - u.at >= RESEND and d.g then
      if u.tries >= RESEND_TRIES then d.unacked = nil
      else
        u.tries, u.at = u.tries + 1, t
        local list = d.g:Moves()
        send(d, "C3", u.ply, list[u.ply], posHash(d.g), d.tc > 0 and clk10(d.clock[d.color]) or 0)
      end
    end
  end
end
CP.Tick = tick

---------------------------------------------------------------- login: the saved games come back
local function netRestore()
  local c = TCF:ChessData()
  local s = c.net
  if type(s) ~= "table" then return false end
  if s.char and TCF.charKey and s.char ~= TCF.charKey then return false end   -- (another character's game)
  if type(s.id) ~= "string" or not s.id:match("^%x%x%x%x%x%x$") or not CP.ValidName(s.opp) then c.net = nil; return false end
  local g = Chess.LoadGame({ fen = s.fen, moves = s.moves })
  if not g or g:IsOver() then c.net = nil; return false end
  local tc = (s.tc == 5 or s.tc == 15) and s.tc or 0
  local d = { id = s.id, role = s.role == "in" and "in" or "out", opp = s.opp, oppBase = base(s.opp), state = "play", tc = tc,
              color = s.color == "b" and "b" or "w", g = g, kind = "pvp",
              myR = floor(clamp(s.myR, CP.MIN_RATING, CP.MAX_RATING, CP.START_RATING)), myN = floor(clamp(s.myN, 0, 999999, 0)),
              oppR = floor(clamp(s.oppR, CP.MIN_RATING, CP.MAX_RATING, CP.START_RATING)), oppN = floor(clamp(s.oppN, 0, 999999, 0)),
              clock = { w = clamp(s.cw, 0, 3600, tc * 60), b = clamp(s.cb, 0, 3600, tc * 60) },
              drawOffer = (s.drawOffer == "me" or s.drawOffer == "opp") and s.drawOffer or nil }
  -- the time away counts on the clock of whoever was to move (each addon keeps its own player's clock)
  local srv = serverNow()
  local at = clamp(s.at, 0, srv, srv)
  local away = max(0, srv - at)
  if tc > 0 and g:Ply() >= 2 and g:Turn() == d.color then d.clock[d.color] = max(0, d.clock[d.color] - away) end
  local t = now()
  d.turnAt, d.heardAt, d.keepAt = t, t, t
  -- the move started this long ago (server time), and we were away this long (a claim against us then holds)
  newTurn(d, t - max(0, srv - clamp(s.ts, 0, srv, srv)))
  d.maxQuiet = away
  d.resumeTries, d.resumeAt = 0, t + 2
  CP.net, CP.cur = d, d
  return true
end
CP.NetRestore = netRestore

local restored = false
local function restore()
  if restored or not TCF.db then return end
  restored = true
  TCF:ChessData()
  local hadNet = netRestore()
  local hadCpu = not hadNet and cpuRestore()
  if hadNet then
    notify("start", "resume")
  elseif hadCpu then
    notify("start", "cpu")
    thinkFor(CP.cur)
  end
end
CP.Restore = restore

local ev = CreateFrame("Frame")
CP.frame = ev
for _, e in ipairs({ "CHAT_MSG_ADDON", "PLAYER_LOGIN", "PLAYER_LOGOUT" }) do pcall(ev.RegisterEvent, ev, e) end
ev:SetScript("OnEvent", function(_, event, a1, a2, a3, a4)
  if not TCF.db then return end
  if event == "PLAYER_LOGOUT" then
    -- (the save's time is the time you left, so the time away counts right when you come back)
    if restored and CP.net and CP.net.state == "play" then netSave(CP.net) end
    return
  end
  if not restored then restore() end
  if event == "CHAT_MSG_ADDON" then onAddon(a1, a2, a3, a4) end
end)
local acc = 0
ev:SetScript("OnUpdate", function(_, elapsed)
  acc = acc + elapsed
  if acc < 0.2 then return end
  acc = 0
  if not TCF.db then return end
  if not restored then restore() end
  tick()
end)
if C_ChatInfo and C_ChatInfo.RegisterAddonMessagePrefix then pcall(C_ChatInfo.RegisterAddonMessagePrefix, PREFIX) end

---------------------------------------------------------------- the realm board's chess numbers (Leaderboard.lua L3 and L4)
-- The chess numbers of the account (CP.BoardOK has the fields): both ratings with their won, lost and drawn rated
-- games, and for each computer level the fair wins, the best record (fewest moves, then fastest) and the rated
-- games. nil when there is nothing to share or a test boost touched the ratings; here is false when another
-- character of the account finished the last rated game (it shares them: the account shows once). The numbers are
-- checked before they go: a part that fails the bounds (an old save) is left out, and nothing goes when the rest fails.
function TCF:ChessLeaderStats()
  if not self.db then return nil end
  local c = self:ChessData()
  if c.pvp.boost or c.cpu.boost then return nil end
  local any = c.pvp.n > 0 or c.cpu.n > 0
  local w, f, s, g = {}, {}, {}, {}
  for i = 1, #AI.LEVELS do
    local l = c.levels[i]
    w[i] = l.fw
    f[i] = l.fw > 0 and l.bm or 0
    s[i] = l.fw > 0 and l.bs or 0
    g[i] = l.rg
    if w[i] > 0 then any = true end
  end
  if not any then return nil end
  local here = not c.who or not TCF.charKey or c.who == TCF.charKey
  local ch = { pr = c.pvp.r, pn = c.pvp.n, pb = max(c.pvp.best, c.pvp.r), cr = c.cpu.r, cn = c.cpu.n, w = w, f = f,
    pw = c.pvp.rw, pl = c.pvp.rl, pd = c.pvp.rd, cw = c.cpu.rw, cl = c.cpu.rl, cd = c.cpu.rd, s = s, g = g }
  if CP.BoardOK(ch) then return ch, here end
  -- (a part that fails is left out: won, lost and drawn, then the level times and games, then both)
  local function try(wld, l4)
    ch.pw, ch.pl, ch.pd, ch.cw, ch.cl, ch.cd = nil, nil, nil, nil, nil, nil
    if wld then ch.pw, ch.pl, ch.pd, ch.cw, ch.cl, ch.cd = c.pvp.rw, c.pvp.rl, c.pvp.rd, c.cpu.rw, c.cpu.rl, c.cpu.rd end
    ch.s, ch.g = nil, nil
    if l4 then ch.s, ch.g = s, g end
    return CP.BoardOK(ch)
  end
  if try(false, true) or try(true, false) or try(false, false) then return ch, here end
  for i = 1, #AI.LEVELS do w[i], f[i] = 0, 0 end
  if CP.BoardOK(ch) then return ch, here end
  return nil
end

-- (TestTools) sample players for the chess boards: this session only, kept here (never in the save, never sent)
CP.samples = nil
local SAMPLE_NAMES = { "Mewlissa", "Purrcival", "Tabitha", "Sir Pounce", "Clawdia", "Biscuit", "Shadowpaw", "Marmalade",
  "Nibbles", "Juniper", "Socks", "Whiskerton", "Pip", "Cinderpaw" }
function CP.MakeSamples(seed)
  local rnd = seeded(seed or 4242)
  local realm = (TCF.LeaderboardRealm and TCF.LeaderboardRealm()) or "Forever"
  local out = {}
  for k, nm in ipairs(SAMPLE_NAMES) do
    local function rating(games, skill)
      local w = floor(games * skill + 0.5)
      local d = floor((games - w) * 0.15)
      local l = games - w - d
      local r = CP.START_RATING + floor((w - l) * 9 + rnd(60)) - 30
      r = max(CP.START_RATING - CP.WIN_MAX * l - CP.DRAW_MAX * d, min(CP.START_RATING + CP.WIN_MAX * w + CP.DRAW_MAX * d, r))
      r = max(CP.START_RATING - CP.K_NEW * games, min(CP.START_RATING + CP.K_NEW * games, r))
      return max(CP.MIN_RATING, r), w, l, d
    end
    local skill = 0.25 + rnd(60) / 100
    local pn = (k == 3 or k == 9) and 0 or rnd(140) + 2
    local cn = 40 + rnd(80)
    local pr, pw, pl, pd = rating(pn, skill)
    local cr, cw, cl, cd = rating(cn, skill)
    if k == 2 then pr, pw, pl, pd = rating(pn, 0.25 + 0.6) end
    local ch = { pr = pr, pn = pn, pb = pr + rnd(40), cr = cr, cn = cn, pw = pw, pl = pl, pd = pd, cw = cw, cl = cl, cd = cd,
      w = {}, f = {}, s = {}, g = {} }
    if ch.pb > CP.START_RATING + CP.WIN_MAX * pw + CP.DRAW_MAX * pd or abs(ch.pb - CP.START_RATING) > CP.K_NEW * pn then ch.pb = pr end
    local left, wleft = cn, cw
    for i = 1, 8 do
      local g = (i == 8) and left or min(left, floor(cn / 8) + rnd(4) - 2)
      if g < 0 then g = 0 end
      left = left - g
      local w = (i <= 1 + floor(skill * 9) and g > 0) and min(g, wleft, rnd(3)) or 0   -- (the strong ones beat more levels)
      wleft = wleft - w
      local moves = w > 0 and (14 + i * 3 + rnd(20)) or 0
      ch.g[i], ch.w[i], ch.f[i], ch.s[i] = g, w, moves, w > 0 and moves * (6 + rnd(14)) or 0
    end
    -- two players share a record against level 1 (they share the place)
    if k == 5 or k == 6 then ch.w[1], ch.f[1], ch.s[1] = max(1, min(ch.g[1], ch.w[1])), 17, 191 end
    if ch.g[1] == 0 then ch.w[1], ch.f[1], ch.s[1] = 0, 0, 0 end
    if CP.BoardOK(ch) then out[#out + 1] = { n = nm .. "-" .. realm, ch = ch } end
  end
  return out
end

---------------------------------------------------------------- achievements (account-wide)
CP.ACHIEVEMENTS = {
  { id = "chess_win", name = "Your Move", stat = "chess:cpuWins", goal = 1, coins = 25, icon = "Ability_Hunter_Pet_Cat", desc = "Win a game of chess against the computer." },
  { id = "chess_l8", name = "Sabertooth Tamer", stat = "chess:l8", goal = 1, coins = 200, icon = "Ability_Druid_Rake", desc = "Beat Sabertooth, the level 8 computer, without Undo or Hint." },
  { id = "chess_1500", name = "Rising Star", stat = "chess:pvpBest", goal = 1500, coins = 100, icon = "Ability_Warrior_BattleShout", desc = "Reach a chess rating of 1,500 against other players." },
  { id = "chess_1800", name = "Grandmaster Cat", stat = "chess:pvpBest", goal = 1800, coins = 250, icon = "INV_Crown_01", desc = "Reach a chess rating of 1,800 against other players. Title: Grandmaster Cat." },
}
do
  if TCF.ACHIEVEMENTS then
    for _, a in ipairs(CP.ACHIEVEMENTS) do
      local dup = false
      for _, x in ipairs(TCF.ACHIEVEMENTS) do if x.id == a.id then dup = true end end
      if not dup then table.insert(TCF.ACHIEVEMENTS, a) end
    end
  end
  local getStat = TCF.GetStat
  if getStat then
    function TCF:GetStat(stat)
      if type(stat) == "string" and stat:sub(1, 6) == "chess:" then
        if not self.db then return 0 end
        local c = self:ChessData()
        local k = stat:sub(7)
        if k == "cpuWins" then local n = 0; for i = 1, #AI.LEVELS do n = n + c.levels[i].w end; return n end
        if k == "l8" then return c.levels[#AI.LEVELS].clean end
        if k == "pvpBest" then return c.pvp.boost and 0 or c.pvp.best end
        return 0
      end
      return getStat(self, stat)
    end
  end
end

---------------------------------------------------------------- opening the board
function TCF:OpenChess()
  if not self.window and self.ToggleWindow then self:ToggleWindow() end
  local win = self.window
  if not win then return end
  if not win:IsShown() then win:Show() end
  -- (Party Games: the lead's merge points this at the Party Games tab)
  if win.SelectTab and win.TAB_CASINO then win:SelectTab(win.TAB_CASINO) end
  if self.casinoView and self.casinoView.SetView then self.casinoView:SetView("chess") end
end

---------------------------------------------------------------- test boosts (TestTools.lua, test mode only)
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  -- both ratings at 1,850 with 30 games (marked: never on the realm board, no title)
  R("Chess", "chessrating", "Chess: ratings 1,850 (30 games)", function(self)
    local c = self:ChessData()
    for _, k in ipairs({ "pvp", "cpu" }) do
      local r = c[k]
      r.r, r.n, r.boost = 1850, max(r.n, 30), true
      r.w = max(r.w, 18); r.l = max(r.l, 9); r.d = max(r.d, 3)
      if r.best < 1850 then r.best = 1850 end
    end
    notify("state", "boost")
  end)
  R("Chess", "chessself", "Chess: a timed game against yourself", function(self)
    local ok = self:ChessSelfGame(5)
    if ok then self:OpenChess() end
    return ok
  end)
  local pos = 0
  R("Chess", "chesspos", "Chess: next test position (vs computer)", function(self)
    pos = pos % #Chess.TEST_POSITIONS + 1
    local p = Chess.TEST_POSITIONS[pos]
    local ok = self:ChessNewCpu(self:ChessData().opts.level, "w", false, { fen = p.fen, boost = true })
    if ok then self:Print("Test: chess position " .. p.name .. ".", true); self:OpenChess() end
    return ok
  end)
  R("Chess", "chessfinish", "Chess: win the game on the board", function(self)
    local cur = CP.cur
    if not cur or cur.over then return false end
    if cur.kind == "cpu" then cur.boost = true; endCpu(cur, "win", "resign")
    elseif cur.kind == "self" then netFinish(cur, "win", "resign")
    else return false end
  end)
  -- sample players on the chess boards, for this session only (never saved or sent)
  R("Chess", "chesssamples", "Chess: sample players on the leaderboard (this session)", function(self)
    CP.samples = CP.MakeSamples(floor(GetTime and GetTime() * 1000 or 4242) % 100000 + 1)
    if TCF.LeaderboardOptedIn and not TCF.LeaderboardOptedIn() then
      self:Print("Test: the sample players show once you join the realm leaderboard.", true)
    end
    notify("state", "samples")
  end)
  R("Chess", "chessreset", "Chess: ratings and stats back to new", function(self)
    local c = self:ChessData()
    c.pvp, c.cpu, c.levels, c.who = newRec(), newRec(), {}, nil
    CP.checked = nil
    self:ChessData()
    notify("state", "boost")
  end)
end
