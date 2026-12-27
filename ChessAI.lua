-- TapCatForever: the computer chess opponent (pure Lua, no UI). Alpha-beta search with iterative
-- deepening, a small hash table, killer moves and history for move order (captures first, best
-- victim and cheapest attacker first), null move and late move reductions, a quiescence search on
-- captures, and an evaluation of material plus piece-square tables (middle game and end game blended
-- by the pieces left), the bishop pair and a "drive the lone king to the edge" term so it can finish
-- won endings. notes/chess/engine.md explains it and how the level ratings were measured.
--
-- It never freezes the game: the search runs in a coroutine and gives the frame back after about
-- AI.BUDGET_MS milliseconds (debugprofilestop; without it, after AI.NODE_SLICE positions). The UI calls
-- job:Step() once per frame (or uses AI.Think, which does that from its own OnUpdate). Each level has
-- a think time in seconds, but it is counted in positions searched (AI.NODES_PER_SECOND for each
-- second), not on the clock: the computer plays at the same strength at any frame rate and on any
-- computer (a slow one just waits a little longer). At a low frame rate a frame gets a bigger slice (up
-- to AI.MAX_BUDGET_MS), and AI.WALL_CAP times the think time on the clock is a last stop.
--
-- API for the UI and the rating code:
--   AI.LEVELS[1..8]                { name, rating, depth, time, noise, blunder, minTime }
--   AI.Start(game, level, opts)    -> job. game: a Chess game (Chess.NewGame) or { fen = start FEN,
--                                   moves = { "e2e4", ... } or "e2e4 e7e5" }. Starting a job cancels
--                                   the one before it (same searcher).
--   job:Step()                     -> done, uci. Thinks for one frame's budget.
--   job.done, job.move (UCI or nil if there is no legal move), job.info { depth, score, nodes, time, book }
--   job:Cancel()
--   AI.Think(game, level, onDone, opts) -> job; steps the job from a hidden frame's OnUpdate and calls
--                                   onDone(uci, job) when it is done (after the level's minTime).
--   AI.Cancel()                    stops AI.Think's job (onDone is not called).
--   AI.NewSearcher()               a separate searcher (its own hash table), for AI against AI.
-- opts (all optional): searcher, budgetMs, nodeSlice, cpuClock (ms), wallClock (s), random(n),
--   time (override the level's think time), nodes (override the positions it may search), depth
--   (override its depth), noBook, fresh (start with an empty hash table: the same position, the same
--   random numbers and the same think give the same move, so a rated game can't be replayed by a /reload).
local ADDON, TCF = ...
local Chess = TCF.Chess
local floor, abs = math.floor, math.abs
local coroutine = coroutine
local cocreate, coresume, costatus, coyield = coroutine.create, coroutine.resume, coroutine.status, coroutine.yield

local AI = {}
TCF.ChessAI = AI

AI.BUDGET_MS = 8        -- per frame
AI.MAX_BUDGET_MS = 20   -- per frame at a low frame rate (a quarter of the frame, at most this)
AI.NODE_SLICE = 500     -- per frame when there is no debugprofilestop
-- positions searched for each second of think time: what the calibration games gave (60 frames a
-- second, 8 ms each, in the test Lua: about 53,000 a second, notes/chess/engine.md)
AI.NODES_PER_SECOND = 52000
AI.WALL_CAP = 6         -- a think never takes longer than this many times its think time on the clock
local CHECK_EVERY = 32  -- nodes between clock checks

-- The levels. rating: the nominal rating the rating system uses for the computer at this level
-- (measured, see notes/chess/engine.md). depth: deepest search; time: think time in seconds;
-- noise: picks at random among moves at most this many centipawns worse than its best; blunder: the
-- chance of a random move; minTime: the UI waits at least this long before playing the move.
AI.LEVELS = {
  { name = "Kitten",       rating = 400,   depth = 1,  time = 0.5, noise = 300, blunder = 0.20, minTime = 0.6, noQuiesce = true },
  { name = "Curious cat",  rating = 650,   depth = 1,  time = 0.5, noise = 150, blunder = 0.08, minTime = 0.6 },
  { name = "House cat",    rating = 975,   depth = 2,  time = 0.8, noise = 70,  blunder = 0.03, minTime = 0.7 },
  { name = "Alley cat",    rating = 1300,  depth = 3,  time = 1.0, noise = 35,  blunder = 0.01, minTime = 0.8 },
  { name = "Barn cat",     rating = 1575,  depth = 4,  time = 1.0, noise = 10,  blunder = 0,    minTime = 0.8 },
  { name = "Lynx",         rating = 1875,  depth = 6,  time = 1.0, noise = 0,   blunder = 0,    minTime = 0.8 },
  { name = "Panther",      rating = 2025,  depth = 64, time = 2.0, noise = 0,   blunder = 0,    minTime = 0.8 },
  { name = "Sabertooth",   rating = 2075,  depth = 64, time = 3.0, noise = 0,   blunder = 0,    minTime = 0.8 },
}
function AI.Level(n)
  n = tonumber(n) or 1
  if n < 1 then n = 1 elseif n > #AI.LEVELS then n = #AI.LEVELS end
  return AI.LEVELS[floor(n)], floor(n)
end

---------------------------------------------------------------- evaluation tables
local VAL = { 100, 320, 330, 500, 900, 0 }
AI.VALUES = VAL
-- rank 8 first, from white's side (black uses the mirror)
local PST_MG = {
  { 0, 0, 0, 0, 0, 0, 0, 0,  50, 50, 50, 50, 50, 50, 50, 50,  10, 10, 20, 30, 30, 20, 10, 10,  5, 5, 10, 25, 25, 10, 5, 5,
    0, 0, 0, 20, 20, 0, 0, 0,  5, -5, -10, 0, 0, -10, -5, 5,  5, 10, 10, -20, -20, 10, 10, 5,  0, 0, 0, 0, 0, 0, 0, 0 },
  { -50, -40, -30, -30, -30, -30, -40, -50,  -40, -20, 0, 0, 0, 0, -20, -40,  -30, 0, 10, 15, 15, 10, 0, -30,
    -30, 5, 15, 20, 20, 15, 5, -30,  -30, 0, 15, 20, 20, 15, 0, -30,  -30, 5, 10, 15, 15, 10, 5, -30,
    -40, -20, 0, 5, 5, 0, -20, -40,  -50, -40, -30, -30, -30, -30, -40, -50 },
  { -20, -10, -10, -10, -10, -10, -10, -20,  -10, 0, 0, 0, 0, 0, 0, -10,  -10, 0, 5, 10, 10, 5, 0, -10,
    -10, 5, 5, 10, 10, 5, 5, -10,  -10, 0, 10, 10, 10, 10, 0, -10,  -10, 10, 10, 10, 10, 10, 10, -10,
    -10, 5, 0, 0, 0, 0, 5, -10,  -20, -10, -10, -10, -10, -10, -10, -20 },
  { 0, 0, 0, 0, 0, 0, 0, 0,  5, 10, 10, 10, 10, 10, 10, 5,  -5, 0, 0, 0, 0, 0, 0, -5,  -5, 0, 0, 0, 0, 0, 0, -5,
    -5, 0, 0, 0, 0, 0, 0, -5,  -5, 0, 0, 0, 0, 0, 0, -5,  -5, 0, 0, 0, 0, 0, 0, -5,  0, 0, 0, 5, 5, 0, 0, 0 },
  { -20, -10, -10, -5, -5, -10, -10, -20,  -10, 0, 0, 0, 0, 0, 0, -10,  -10, 0, 5, 5, 5, 5, 0, -10,  -5, 0, 5, 5, 5, 5, 0, -5,
    0, 0, 5, 5, 5, 5, 0, -5,  -10, 5, 5, 5, 5, 5, 0, -10,  -10, 0, 5, 0, 0, 0, 0, -10,  -20, -10, -10, -5, -5, -10, -10, -20 },
  { -30, -40, -40, -50, -50, -40, -40, -30,  -30, -40, -40, -50, -50, -40, -40, -30,  -30, -40, -40, -50, -50, -40, -40, -30,
    -30, -40, -40, -50, -50, -40, -40, -30,  -20, -30, -30, -40, -40, -30, -30, -20,  -10, -20, -20, -20, -20, -20, -20, -10,
    20, 20, 0, 0, 0, 0, 20, 20,  20, 30, 10, 0, 0, 10, 30, 20 },
}
local PST_EG = {
  { 0, 0, 0, 0, 0, 0, 0, 0,  90, 90, 90, 90, 90, 90, 90, 90,  50, 50, 50, 50, 50, 50, 50, 50,  30, 30, 30, 30, 30, 30, 30, 30,
    15, 15, 15, 15, 15, 15, 15, 15,  5, 5, 5, 5, 5, 5, 5, 5,  0, 0, 0, 0, 0, 0, 0, 0,  0, 0, 0, 0, 0, 0, 0, 0 },
  PST_MG[2], PST_MG[3],
  { 0, 0, 0, 0, 0, 0, 0, 0,  5, 5, 5, 5, 5, 5, 5, 5,  0, 0, 0, 0, 0, 0, 0, 0,  0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0,  0, 0, 0, 0, 0, 0, 0, 0,  0, 0, 0, 0, 0, 0, 0, 0,  0, 0, 0, 0, 0, 0, 0, 0 },
  PST_MG[5],
  { -50, -40, -30, -20, -20, -30, -40, -50,  -30, -20, -10, 0, 0, -10, -20, -30,  -30, -10, 20, 30, 30, 20, -10, -30,
    -30, -10, 30, 40, 40, 30, -10, -30,  -30, -10, 30, 40, 40, 30, -10, -30,  -30, -10, 20, 30, 30, 20, -10, -30,
    -30, -30, 0, 0, 0, 0, -30, -30,  -50, -30, -30, -30, -30, -30, -30, -50 },
}
local EG_VAL = { 110, 300, 320, 520, 920, 0 }
local EVAL = { mg = {}, eg = {} }
for i = 0, 13 * 120 - 1 do EVAL.mg[i], EVAL.eg[i] = 0, 0 end
for t = 1, 6 do
  for r = 0, 7 do
    for f = 0, 7 do
      local sq = 21 + f + 10 * r
      local wi, bi = (7 - r) * 8 + f + 1, r * 8 + f + 1
      EVAL.mg[(t + 6) * 120 + sq] = VAL[t] + PST_MG[t][wi]
      EVAL.eg[(t + 6) * 120 + sq] = EG_VAL[t] + PST_EG[t][wi]
      EVAL.mg[(-t + 6) * 120 + sq] = -(VAL[t] + PST_MG[t][bi])
      EVAL.eg[(-t + 6) * 120 + sq] = -(EG_VAL[t] + PST_EG[t][bi])
    end
  end
end
AI.EVAL = EVAL

-- centre distance (0 in the middle four squares, 6 in the corners) and king distance, for mating a lone king
-- passed pawn bonus by rank (0 = first rank)
local PASS_MG = { [0] = 0, 5, 10, 15, 25, 40, 60, 0 }
local PASS_EG = { [0] = 0, 10, 15, 30, 50, 80, 120, 0 }
local SQUARES = Chess.SQUARES
local CMD, FILE, RANK = {}, {}, {}
for r = 0, 7 do
  for f = 0, 7 do
    local sq = 21 + f + 10 * r
    CMD[sq] = (f < 4 and 3 - f or f - 4) + (r < 4 and 3 - r or r - 4)
    FILE[sq], RANK[sq] = f, r
  end
end

---------------------------------------------------------------- a small opening book (variety)
-- keyed by the UCI moves played from the normal start; picks one at random (repeats weigh more)
AI.BOOK = {
  [""] = { "e2e4", "e2e4", "e2e4", "d2d4", "d2d4", "d2d4", "c2c4", "g1f3" },
  ["e2e4"] = { "e7e5", "e7e5", "c7c5", "c7c5", "e7e6", "c7c6" },
  ["d2d4"] = { "d7d5", "d7d5", "g8f6", "g8f6", "e7e6" },
  ["c2c4"] = { "e7e5", "g8f6", "c7c5", "e7e6" },
  ["g1f3"] = { "d7d5", "g8f6", "c7c5" },
  ["e2e4 e7e5"] = { "g1f3", "g1f3", "g1f3", "f1c4", "b1c3" },
  ["e2e4 c7c5"] = { "g1f3", "g1f3", "b1c3", "c2c3" },
  ["e2e4 e7e6"] = { "d2d4" },
  ["e2e4 c7c6"] = { "d2d4" },
  ["d2d4 d7d5"] = { "c2c4", "c2c4", "g1f3", "c1f4" },
  ["d2d4 g8f6"] = { "c2c4", "c2c4", "g1f3" },
  ["d2d4 e7e6"] = { "c2c4", "g1f3" },
  ["c2c4 e7e5"] = { "b1c3", "g2g3" },
  ["c2c4 g8f6"] = { "b1c3", "g1f3" },
  ["g1f3 d7d5"] = { "d2d4", "g2g3" },
  ["g1f3 g8f6"] = { "c2c4", "d2d4" },
  ["e2e4 e7e5 g1f3"] = { "b8c6", "b8c6", "g8f6" },
  ["e2e4 e7e5 f1c4"] = { "g8f6", "b8c6" },
  ["e2e4 e7e5 b1c3"] = { "g8f6", "b8c6" },
  ["e2e4 c7c5 g1f3"] = { "d7d6", "b8c6", "e7e6" },
  ["e2e4 c7c5 b1c3"] = { "b8c6" },
  ["e2e4 e7e6 d2d4"] = { "d7d5" },
  ["e2e4 c7c6 d2d4"] = { "d7d5" },
  ["d2d4 d7d5 c2c4"] = { "e7e6", "c7c6", "d5c4" },
  ["d2d4 d7d5 g1f3"] = { "g8f6" },
  ["d2d4 g8f6 c2c4"] = { "e7e6", "g7g6" },
  ["e2e4 e7e5 g1f3 b8c6"] = { "f1b5", "f1c4", "d2d4" },
}

---------------------------------------------------------------- the searcher
local MATE, INF = 30000, 32000
local MATE_NEAR = MATE - 500
local EXACT, LOWER, UPPER = 0, 1, 2
local MAXPLY = 64

function AI.NewSearcher(ttBits)
  local S = {}
  local E = Chess.NewEngine(EVAL)
  S.E = E
  local b, cnt = E.board, E.cnt
  local gen, make, unmake, makeNull, unmakeNull = E.gen, E.make, E.unmake, E.makeNull, E.unmakeNull
  local inCheck, isRepeat, sidef, keyf, halff, mgeg, kings, epf = E.inCheck, E.isRepeat, E.side, E.key, E.half, E.mgeg, E.kings, E.ep
  local pawnKeyf = E.pawnKey

  local ml, ms = {}, {}
  local K1, K2, HIST = {}, {}, {}
  local TTN = 2 ^ (ttBits or 14)
  local ttK, ttDF, ttS, ttM, ttG = {}, {}, {}, {}, {}
  for i = 1, TTN do ttK[i], ttDF[i], ttS[i], ttM[i], ttG[i] = 0, 0, 0, 0, 0 end
  local ttGen = 0

  local nodes, nextCheck, stopped = 0, CHECK_EVERY, false
  local cpuClock, wallClock, budget, nodeSlice, sliceStart, sliceNodes, deadline = nil, nil, 8, 500, 0, 0, 0
  local nodeBase, nodeLimit, lastWall, baseBudget = 0, 1e12, nil, 8
  local noQuiesce = false
  local canStop = false   -- the first depth always finishes (it is quick), so there is always a move

  local function tick()
    nextCheck = nodes + CHECK_EVERY
    if canStop and nodes - nodeBase >= nodeLimit then stopped = true; return end
    local over
    if cpuClock then over = cpuClock() - sliceStart >= budget
    else over = nodes - sliceNodes >= nodeSlice end
    if over then
      coyield()
      if cpuClock then sliceStart = cpuClock() end
      sliceNodes = nodes
      if canStop and wallClock() >= deadline then stopped = true end
    end
  end
  -- the frame's slice: AI.BUDGET_MS, more when frames come slowly (under 20 a second: a quarter of the time
  -- between them, at most AI.MAX_BUDGET_MS)
  local function sliceBudget()
    local w = wallClock()
    local b = baseBudget
    if lastWall and w - lastWall > 0.05 then
      local q = (w - lastWall) * 250
      if q > b then b = math.min(q, math.max(AI.MAX_BUDGET_MS, baseBudget)) end
    end
    lastWall = w
    return b
  end

  -- the pawn table: doubled, isolated and passed pawns, worked out once per pawn layout
  local PKN = 4096
  local pkK, pkMg, pkEg = {}, {}, {}
  for i = 1, PKN do pkK[i], pkMg[i], pkEg[i] = -1, 0, 0 end
  local wCnt, bCnt, wMin, bMax = {}, {}, {}, {}
  local function pawnEval(pk, pi)
    for f = -1, 8 do wCnt[f], bCnt[f], wMin[f], bMax[f] = 0, 0, 8, -1 end
    for si = 1, 64 do
      local sq = SQUARES[si]
      local x = b[sq]
      if x == 1 then
        local f, r = FILE[sq], RANK[sq]
        wCnt[f] = wCnt[f] + 1
        if r < wMin[f] then wMin[f] = r end
      elseif x == -1 then
        local f, r = FILE[sq], RANK[sq]
        bCnt[f] = bCnt[f] + 1
        if r > bMax[f] then bMax[f] = r end
      end
    end
    local g, e = 0, 0
    for f = 0, 7 do
      local wc, bc = wCnt[f], bCnt[f]
      if wc > 1 then g, e = g - 12 * (wc - 1), e - 20 * (wc - 1) end
      if bc > 1 then g, e = g + 12 * (bc - 1), e + 20 * (bc - 1) end
      if wc > 0 and wCnt[f - 1] == 0 and wCnt[f + 1] == 0 then g, e = g - 12 * wc, e - 15 * wc end
      if bc > 0 and bCnt[f - 1] == 0 and bCnt[f + 1] == 0 then g, e = g + 12 * bc, e + 15 * bc end
    end
    for si = 1, 64 do
      local sq = SQUARES[si]
      local x = b[sq]
      if x == 1 then
        local f, r = FILE[sq], RANK[sq]
        if bMax[f - 1] <= r and bMax[f] <= r and bMax[f + 1] <= r then g, e = g + PASS_MG[r], e + PASS_EG[r] end
      elseif x == -1 then
        local f, r = FILE[sq], RANK[sq]
        if wMin[f - 1] >= r and wMin[f] >= r and wMin[f + 1] >= r then g, e = g - PASS_MG[7 - r], e - PASS_EG[7 - r] end
      end
    end
    pkK[pi], pkMg[pi], pkEg[pi] = pk, g, e
  end

  local function evaluate()
    local g, e, ph = mgeg()
    local pk = pawnKeyf()
    local pi = pk % PKN + 1
    if pkK[pi] ~= pk then pawnEval(pk, pi) end
    g, e = g + pkMg[pi], e + pkEg[pi]
    -- pawns in front of a castled king
    local kW, kB = kings()
    if RANK[kW] <= 1 then
      g = g + ((b[kW + 9] == 1) and 12 or 0) + ((b[kW + 10] == 1) and 15 or 0) + ((b[kW + 11] == 1) and 12 or 0)
            + ((b[kW + 19] == 1) and 5 or 0) + ((b[kW + 20] == 1) and 6 or 0) + ((b[kW + 21] == 1) and 5 or 0)
    end
    if RANK[kB] >= 6 then
      g = g - ((b[kB - 9] == -1) and 12 or 0) - ((b[kB - 10] == -1) and 15 or 0) - ((b[kB - 11] == -1) and 12 or 0)
            - ((b[kB - 19] == -1) and 5 or 0) - ((b[kB - 20] == -1) and 6 or 0) - ((b[kB - 21] == -1) and 5 or 0)
    end
    if ph > 24 then ph = 24 end
    local s = (g * ph + e * (24 - ph)) / 24
    if cnt[10] >= 2 then s = s + 30 end
    if cnt[4] >= 2 then s = s - 30 end
    local wPawns, bPawns = cnt[8], cnt[6]
    local wMat = cnt[9] * 320 + cnt[10] * 330 + cnt[11] * 500 + cnt[12] * 900
    local bMat = cnt[5] * 320 + cnt[4] * 330 + cnt[3] * 500 + cnt[2] * 900
    if wPawns + bPawns == 0 then
      -- without pawns, a minor piece more isn't enough to win
      if wMat - bMat < 400 and bMat - wMat < 400 then s = s / 8 end
      if wMat < 400 and bMat < 400 then return 0 end
    end
    if bMat + bPawns == 0 and wMat >= 500 then
      s = s + 200 + 10 * CMD[kB] + 4 * (14 - abs(FILE[kW] - FILE[kB]) - abs(RANK[kW] - RANK[kB]))
    elseif wMat + wPawns == 0 and bMat >= 500 then
      s = s - 200 - 10 * CMD[kW] - 4 * (14 - abs(FILE[kW] - FILE[kB]) - abs(RANK[kW] - RANK[kB]))
    end
    s = floor(s + 0.5)
    if sidef() == 1 then return s + 10 end
    return 10 - s
  end
  S.evaluate = evaluate

  local function scoreMoves(first, last, ttMove, ply)
    local k1, k2 = K1[ply], K2[ply]
    local ep = epf()
    for i = first, last do
      local m = ml[i]
      if m == ttMove then
        ms[i] = 2000000
      else
        local from = m % 128
        local r = (m - from) / 128
        local to = r % 128
        local promo = (r - to) / 128
        local victim = b[to]
        local att = b[from]
        if att < 0 then att = -att end
        if victim ~= 0 then
          if victim < 0 then victim = -victim end
          ms[i] = 1000000 + VAL[victim] * 10 - att + promo * 1000
        elseif promo ~= 0 then
          ms[i] = 900000 + promo
        elseif att == 1 and to == ep and ep ~= 0 then
          ms[i] = 1000999
        elseif m == k1 then
          ms[i] = 800000
        elseif m == k2 then
          ms[i] = 700000
        else
          ms[i] = HIST[(b[from] + 6) * 120 + to] or 0
        end
      end
    end
  end

  local function pick(i, last)
    local best, bi = ms[i], i
    for j = i + 1, last do
      if ms[j] > best then best, bi = ms[j], j end
    end
    if bi ~= i then
      ml[i], ml[bi] = ml[bi], ml[i]
      ms[i], ms[bi] = ms[bi], ms[i]
    end
    return ml[i]
  end

  local function qsearch(alpha, beta, ply, top)
    nodes = nodes + 1
    if nodes >= nextCheck then tick() end
    if stopped then return 0 end
    local stand = evaluate()
    if noQuiesce then return stand end
    if stand >= beta then return stand end
    if stand > alpha then alpha = stand end
    if ply >= MAXPLY then return stand end
    local n = gen(ml, top, true)
    scoreMoves(top + 1, n, 0, ply)
    for i = top + 1, n do
      local m = pick(i, n)
      -- a capture that can't bring the score back near alpha isn't worth looking at
      local to = ((m - m % 128) / 128) % 128
      local v = b[to]
      if v < 0 then v = -v end
      if v == 0 or stand + VAL[v] + 200 >= alpha or m >= 16384 then
        if make(m) then
          local sc = -qsearch(-beta, -alpha, ply + 1, n)
          unmake()
          if stopped then return 0 end
          if sc > alpha then
            if sc >= beta then return sc end
            alpha = sc
          end
        end
      end
    end
    return alpha
  end

  local search
  search = function(depth, alpha, beta, ply, top, nullOk)
    local chk = inCheck()
    if chk then depth = depth + 1 end
    if depth <= 0 then return qsearch(alpha, beta, ply, top) end
    nodes = nodes + 1
    if nodes >= nextCheck then tick() end
    if stopped then return 0 end
    if halff() >= 100 or isRepeat() then return 0 end
    if ply >= MAXPLY then return evaluate() end
    local key = keyf()
    local idx = key % TTN + 1
    local ttMove = 0
    if ttG[idx] == ttGen and ttK[idx] == key then
      ttMove = ttM[idx]
      local df = ttDF[idx]
      local f = df % 4
      if (df - f) / 4 >= depth then
        local s = ttS[idx]
        if s > MATE_NEAR then s = s - ply elseif s < -MATE_NEAR then s = s + ply end
        if f == EXACT or (f == LOWER and s >= beta) or (f == UPPER and s <= alpha) then return s end
      end
    end
    local s = sidef()
    if nullOk and not chk and depth >= 3 and beta < MATE_NEAR and beta > -MATE_NEAR then
      local pieces = s == 1 and (cnt[9] + cnt[10] + cnt[11] + cnt[12]) or (cnt[5] + cnt[4] + cnt[3] + cnt[2])
      if pieces > 0 and evaluate() >= beta then
        makeNull()
        local sc = -search(depth - 3, -beta, -beta + 1, ply + 1, top, false)
        unmakeNull()
        if stopped then return 0 end
        if sc >= beta then return beta end
      end
    end
    local n = gen(ml, top, false)
    scoreMoves(top + 1, n, ttMove, ply)
    local best, bestMove, legal = -INF, 0, 0
    local origAlpha = alpha
    for i = top + 1, n do
      local m = pick(i, n)
      if make(m) then
        legal = legal + 1
        local sc
        if legal == 1 then
          sc = -search(depth - 1, -beta, -alpha, ply + 1, n, true)
        else
          local red = 0
          if legal > 3 and depth >= 3 and not chk and ms[i] < 700000 and not inCheck() then
            red = (legal > 10 and depth >= 5) and 2 or 1
          end
          sc = -search(depth - 1 - red, -alpha - 1, -alpha, ply + 1, n, true)
          if not stopped and sc > alpha and (red > 0 or sc < beta) then
            sc = -search(depth - 1, -beta, -alpha, ply + 1, n, true)
          end
        end
        unmake()
        if stopped then return 0 end
        if sc > best then
          best, bestMove = sc, m
          if sc > alpha then
            alpha = sc
            if sc >= beta then
              if ms[i] < 900000 then
                if K1[ply] ~= m then K2[ply] = K1[ply]; K1[ply] = m end
                local from = m % 128
                local hi = (b[from] + 6) * 120 + ((m - from) / 128) % 128
                local h = (HIST[hi] or 0) + depth * depth
                if h > 600000 then h = 600000 end
                HIST[hi] = h
              end
              break
            end
          end
        end
      end
    end
    if legal == 0 then
      if chk then return -MATE + ply end
      return 0
    end
    local f = best <= origAlpha and UPPER or (best >= beta and LOWER or EXACT)
    local st = best
    if st > MATE_NEAR then st = st + ply elseif st < -MATE_NEAR then st = st - ply end
    ttK[idx], ttDF[idx], ttS[idx], ttM[idx], ttG[idx] = key, depth * 4 + f, st, bestMove, ttGen
    return best
  end

  -- the whole think, run inside the coroutine
  local function think(job)
    local lv = job.level
    local rnd = job.random
    E.setFEN(job.fen)
    for i = 1, #job.moves do
      local m = Chess.ParseMove(E, job.moves[i], E.legal())
      if not m then job.error = "bad move " .. tostring(job.moves[i]); return end
      make(m)
      if i % 20 == 0 then
        nodes = nodes + CHECK_EVERY * 4
        tick()
        if stopped then return end
      end
    end
    nodeBase = nodes   -- (the moves replayed above don't count toward the think)
    local root = E.legal()
    if #root == 0 then return end
    job.move = Chess.ToUCI(root[1])
    if #root == 1 then job.info.depth = 0; return end
    -- opening book
    if not job.noBook and job.fen == Chess.START_FEN and #job.moves < 6 then
      local list = AI.BOOK[table.concat(job.moves, " ")]
      if list then
        local u = list[rnd(#list)]
        for i = 1, #root do
          if Chess.ToUCI(root[i]) == u then job.move = u; job.info.book = true; return end
        end
      end
    end
    if lv.blunder and lv.blunder > 0 and rnd(1000) <= lv.blunder * 1000 then
      job.move = Chess.ToUCI(root[rnd(#root)])
      job.info.blunder = true
      return
    end
    for k in next, HIST do HIST[k] = nil end
    for k in next, K1 do K1[k] = nil end
    for k in next, K2 do K2[k] = nil end
    noQuiesce = lv.noQuiesce and true or false
    local noise = lv.noise or 0
    local scores = {}
    local best = root[1]
    local maxDepth = job.depth or lv.depth or 64
    for depth = 1, maxDepth do
      local alpha = -INF
      local bestThis, completed = nil, 0
      local cur = {}
      for i = 1, #root do
        local m = root[i]
        make(m)
        local sc
        if noise > 0 then
          sc = -search(depth - 1, -INF, INF, 1, 0, true)
        elseif i == 1 then
          sc = -search(depth - 1, -INF, -alpha, 1, 0, true)
        else
          sc = -search(depth - 1, -alpha - 1, -alpha, 1, 0, true)
          if not stopped and sc > alpha then sc = -search(depth - 1, -INF, -alpha, 1, 0, true) end
        end
        unmake()
        if stopped then break end
        completed = completed + 1
        cur[m] = sc
        if sc > alpha then alpha, bestThis = sc, m end
      end
      if stopped then
        -- a part-done depth still counts if the old best move was searched again and something beat it
        if completed > 0 and bestThis and noise == 0 then best = bestThis end
        break
      end
      best = bestThis or best
      scores = cur
      canStop = true
      job.info.depth, job.info.score = depth, alpha
      -- best move first next time, the rest by score
      table.sort(root, function(x, y)
        if x == best then return y ~= best end
        if y == best then return false end
        return (scores[x] or -INF) > (scores[y] or -INF)
      end)
      if alpha > MATE_NEAR or alpha < -MATE_NEAR then break end
      -- not worth starting a depth we can't finish
      if nodes - nodeBase > nodeLimit * 0.55 then break end
    end
    if noise > 0 and job.info.depth then
      local top = scores[best] or -INF
      local cands = {}
      for i = 1, #root do
        local sc = scores[root[i]]
        if sc and sc >= top - noise then cands[#cands + 1] = root[i] end
      end
      if #cands > 0 then best = cands[rnd(#cands)] end
    end
    job.move = Chess.ToUCI(best)
  end

  local current
  function S.start(job)
    if current and current ~= job then current.cancelled = true; current.done = true end
    current = job
    cpuClock, wallClock = job.cpuClock, job.wallClock
    budget, nodeSlice, baseBudget, lastWall = job.budgetMs, job.nodeSlice, job.budgetMs, nil
    if job.level ~= S.lastLevel or job.fresh then ttGen = ttGen + 1; S.lastLevel = job.level end
    nodes, nextCheck, stopped, sliceNodes, canStop, nodeBase = 0, CHECK_EVERY, false, 0, false, 0
    nodeLimit = job.nodeLimit
    deadline = wallClock() + job.time * AI.WALL_CAP
    job.co = cocreate(function() think(job) end)
  end
  function S.resume(job)
    if job ~= current then return false end
    if cpuClock then sliceStart = cpuClock() end
    budget = sliceBudget()
    sliceNodes = nodes
    if canStop and (wallClock() >= deadline or nodes - nodeBase >= nodeLimit) then stopped = true end
    local ok, err = coresume(job.co)
    if not ok then job.error = err end
    job.info.nodes = nodes
    return costatus(job.co) == "dead"
  end
  function S.stop(job)
    if job == current then stopped = true; current = nil end
  end
  return S
end

---------------------------------------------------------------- jobs
local Job = {}
Job.__index = Job

local defaultSearcher
local function getSearcher()
  if not defaultSearcher then defaultSearcher = AI.NewSearcher() end
  return defaultSearcher
end

local function now() return GetTime and GetTime() or 0 end
local function profileClock()
  if type(debugprofilestop) == "function" then return debugprofilestop end
  return nil
end
local function defaultRandom(n) return math.random(n) end

function AI.Start(game, level, opts)
  opts = opts or {}
  local lv = type(level) == "table" and level or AI.Level(level)
  local fen, moves
  if type(game) == "table" and game.StartFEN then
    fen, moves = game:StartFEN(), game:Moves()
  elseif type(game) == "table" then
    fen, moves = game.fen or Chess.START_FEN, game.moves or {}
  else
    fen, moves = Chess.START_FEN, {}
  end
  if type(moves) == "string" then
    local t = {}
    for w in moves:gmatch("%S+") do t[#t + 1] = w end
    moves = t
  end
  local copy = {}
  for i = 1, #moves do copy[i] = moves[i] end
  local job = setmetatable({
    level = lv, fen = fen, moves = copy, info = {}, done = false,
    searcher = opts.searcher or getSearcher(),
    budgetMs = opts.budgetMs or AI.BUDGET_MS, nodeSlice = opts.nodeSlice or AI.NODE_SLICE,
    cpuClock = opts.cpuClock or (opts.cpuClock == nil and profileClock()) or nil,
    wallClock = opts.wallClock or now, random = opts.random or defaultRandom,
    time = opts.time or lv.time or 1, depth = opts.depth, noBook = opts.noBook or lv.noBook,
    fresh = opts.fresh and true or nil,
  }, Job)
  job.nodeLimit = opts.nodes or floor(job.time * AI.NODES_PER_SECOND)
  if opts.cpuClock == false then job.cpuClock = nil end
  job.started = job.wallClock()
  job.searcher.start(job)
  return job
end

-- thinks for one frame's budget; returns done, uci
function Job:Step()
  if self.done then return true, self.move end
  local finished = self.searcher.resume(self)
  if finished then
    self.done = true
    self.info.time = self.wallClock() - self.started
    if self.error then
      -- never leave the game stuck: fall back to the first legal move
      local g = Chess.LoadGame({ fen = self.fen, moves = self.moves })
      local legal = g and g:LegalMoves()
      self.move = legal and legal[1] and legal[1].uci or nil
    end
  end
  return self.done, self.move
end

function Job:Cancel()
  if not self.done then self.cancelled = true; self.done = true; self.searcher.stop(self) end
end

---------------------------------------------------------------- frame driver
local driver, driverJob, driverDone, driverMin
function AI.Think(game, level, onDone, opts)
  AI.Cancel()
  local job = AI.Start(game, level, opts)
  driverJob, driverDone = job, onDone
  driverMin = job.started + (job.level.minTime or 0)
  if not driver then
    driver = CreateFrame("Frame")
    driver:SetScript("OnUpdate", function(self)
      local j = driverJob
      if not j then self:Hide(); return end
      if j.cancelled then driverJob = nil; self:Hide(); return end
      if not j.done then j:Step() end
      if j.done and j.wallClock() >= driverMin then
        driverJob = nil
        self:Hide()
        local cb = driverDone
        driverDone = nil
        if cb and not j.cancelled then cb(j.move, j) end
      end
    end)
  end
  driver:Show()
  return job
end

function AI.Cancel()
  if driverJob then driverJob:Cancel() end
  driverJob, driverDone = nil, nil
  if driver then driver:Hide() end
end

function AI.Thinking() return driverJob ~= nil end

-- runs a job to the end at once (tests and tools only: this does not give the frame back)
function AI.Run(job)
  local guard = 0
  while not job.done do
    job:Step()
    guard = guard + 1
    if guard > 1e7 then break end
  end
  return job.move, job
end
