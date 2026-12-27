-- TapCatForever: chess rules (pure Lua, no UI). The board, legal moves, check, mate and every draw,
-- SAN for the move list, UCI ("e2e4", "e7e8q") as the compact move for messages and saves, FEN in and
-- out. The computer opponent (ChessAI.lua) searches with the same engine. notes/chess/engine.md
-- explains the board and the search; tools/tests/test_chess_rules.py checks it (perft counts).
--
-- Two layers:
--   * Chess.NewEngine(evalTables): one fast board (10x12 mailbox, integer moves, make/unmake with
--     stacks, no tables made per move). ChessAI.lua searches on its own engine.
--   * Chess.NewGame(fen): a game for the UI and the rating code: legal moves as plain records, Move by
--     UCI or SAN, Undo, Status (checkmate, stalemate, threefold repetition, fifty moves, dead
--     material), the SAN and UCI move lists, Save and Chess.LoadGame.
--
-- Board: squares 0..119, a1 = 21, h1 = 28, a8 = 91, h8 = 98; the two rows above and below and the
-- columns on each side are off the board (OFF). Pieces: 1 pawn, 2 knight, 3 bishop, 4 rook, 5 queen,
-- 6 king, white positive, black negative, 0 empty. A move is one number:
-- from + 128 * to + 16384 * promo (promo 2..5, 0 for none). Castling is the king moving two squares,
-- en passant a pawn moving onto the en passant square.
--
-- The en passant square is only kept (in FEN too) when an enemy pawn stands next to the pawn that just
-- moved two squares, so positions that only differ by a capture nobody can make count as the same
-- position for threefold repetition.
local ADDON, TCF = ...
TCF = TCF or {}
local floor, tonumber, tostring, type = math.floor, tonumber, tostring, type
local concat, sbyte, schar, sfind, ssub, slower, supper = table.concat, string.byte, string.char, string.find, string.sub, string.lower, string.upper

local Chess = {}
TCF.Chess = Chess

local OFF = 7
Chess.OFF = OFF
local START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
Chess.START_FEN = START_FEN

---------------------------------------------------------------- squares
local SQNAME, NAMESQ, SQUARES = {}, {}, {}
local SQ64 = {}      -- mailbox square -> 1..64 (a1 = 1, h8 = 64)
for r = 0, 7 do
  for f = 0, 7 do
    local sq = 21 + f + 10 * r
    local name = schar(97 + f) .. (r + 1)
    SQNAME[sq], NAMESQ[name] = name, sq
    SQUARES[#SQUARES + 1] = sq
    SQ64[sq] = r * 8 + f + 1
  end
end
Chess.SQNAME, Chess.NAMESQ, Chess.SQUARES, Chess.SQ64 = SQNAME, NAMESQ, SQUARES, SQ64
function Chess.Square(file, rank) return 21 + (file - 1) + 10 * (rank - 1) end    -- file, rank 1..8
function Chess.FileRank(sq) return sq % 10, floor(sq / 10) - 1 end                -- 1..8, 1..8

local KNIGHT = { -21, -19, -12, -8, 8, 12, 19, 21 }
local KING = { -11, -10, -9, -1, 1, 9, 10, 11 }
local DIAG = { -11, -9, 9, 11 }
local ORTH = { -10, -1, 1, 10 }

local LETTER = { "P", "N", "B", "R", "Q", "K" }
local FROM_LETTER = { P = 1, N = 2, B = 3, R = 4, Q = 5, K = 6 }
local PROMO_LETTER = { [2] = "n", [3] = "b", [4] = "r", [5] = "q" }
local PROMO_TYPE = { n = 2, b = 3, r = 4, q = 5 }
Chess.LETTER = LETTER

-- castling rights: 1 white king side, 2 white queen side, 4 black king side, 8 black queen side.
-- CRU[cr * 120 + sq]: the rights left after a move from or to sq (no bit operations in plain Lua).
local CR_WK, CR_WQ, CR_BK, CR_BQ, CRU = {}, {}, {}, {}, {}
for cr = 0, 15 do
  CR_WK[cr], CR_WQ[cr] = cr % 2 == 1, floor(cr / 2) % 2 == 1
  CR_BK[cr], CR_BQ[cr] = floor(cr / 4) % 2 == 1, floor(cr / 8) % 2 == 1
  for sq = 0, 119 do
    local wk, wq, bk, bq = CR_WK[cr], CR_WQ[cr], CR_BK[cr], CR_BQ[cr]
    if sq == 25 then wk, wq = false, false end
    if sq == 95 then bk, bq = false, false end
    if sq == 28 then wk = false end
    if sq == 21 then wq = false end
    if sq == 98 then bk = false end
    if sq == 91 then bq = false end
    CRU[cr * 120 + sq] = (wk and 1 or 0) + (wq and 2 or 0) + (bk and 4 or 0) + (bq and 8 or 0)
  end
end

---------------------------------------------------------------- hash keys
-- Additive keys: the key is the sum of one random 40-bit number per (piece, square), plus castling,
-- en passant file and side to move. Sums stay below 2^53, so they are exact (no bit operations needed).
local ZP, ZCR, ZEP = {}, {}, {}
local ZSIDE
do
  local seed = 20261227
  local function rnd()                       -- Park-Miller, exact in doubles
    seed = (seed * 16807) % 2147483647
    return seed
  end
  local function r40() return (rnd() % 1048576) * 1048576 + rnd() % 1048576 end
  for i = 0, 13 * 120 - 1 do ZP[i] = r40() end
  for cr = 0, 15 do ZCR[cr] = r40() end
  for f = 1, 8 do ZEP[f] = r40() end
  ZSIDE = r40()
end

local ZERO = setmetatable({}, { __index = function() return 0 end })
Chess.PHASE = { [-6] = 0, [-5] = 4, [-4] = 2, [-3] = 1, [-2] = 1, [-1] = 0, [0] = 0, 0, 1, 1, 2, 4, 0 }

---------------------------------------------------------------- the engine
-- evalTables (optional): { mg = flat, eg = flat } with flat[(piece + 6) * 120 + sq] the value of a piece
-- on a square from white's side (black pieces negative). The engine keeps their sums up to date as it
-- moves (E.mgeg()). Without tables the sums stay 0.
function Chess.NewEngine(evalTables)
  local MG = evalTables and evalTables.mg or ZERO
  local EG = evalTables and evalTables.eg or ZERO
  local PH = Chess.PHASE

  local b = {}
  for i = 0, 119 do b[i] = OFF end
  for _, sq in ipairs(SQUARES) do b[sq] = 0 end
  local side, ep, cr, half, full = 1, 0, 0, 0, 1
  local kW, kB = 0, 0
  local key, mg, eg, phase = 0, 0, 0, 0
  local pk = 0            -- the key of the pawns alone (the search's pawn table)
  local cnt = {}          -- cnt[piece + 7], piece -6..6
  for i = 1, 13 do cnt[i] = 0 end
  local hN = 0            -- moves made since the position was loaded
  local hMove, hPiece, hCap, hCapSq, hEp, hCr, hHalf, hFull, hKey, hMg, hEg, hPh = {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {}
  local hPk = {}
  local posKey = {}       -- posKey[i]: the key after i moves (posKey[0]: the loaded position)

  local E = { board = b, cnt = cnt }

  local function clear()
    for _, sq in ipairs(SQUARES) do b[sq] = 0 end
    for i = 1, 13 do cnt[i] = 0 end
    side, ep, cr, half, full, kW, kB, key, mg, eg, phase, hN, pk = 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0
  end

  local function put(sq, p)
    b[sq] = p
    local i = (p + 6) * 120 + sq
    key, mg, eg, phase = key + ZP[i], mg + MG[i], eg + EG[i], phase + PH[p]
    cnt[p + 7] = cnt[p + 7] + 1
    if p == 6 then kW = sq elseif p == -6 then kB = sq elseif p == 1 or p == -1 then pk = pk + ZP[i] end
  end

  -- is sq attacked by side `by` (1 white, -1 black)?
  local function attacked(sq, by)
    if by == 1 then
      if b[sq - 9] == 1 or b[sq - 11] == 1 then return true end
    else
      if b[sq + 9] == -1 or b[sq + 11] == -1 then return true end
    end
    local n, k = 2 * by, 6 * by
    for i = 1, 8 do
      if b[sq + KNIGHT[i]] == n then return true end
      if b[sq + KING[i]] == k then return true end
    end
    local bb, rr, qq = 3 * by, 4 * by, 5 * by
    for i = 1, 4 do
      local d = DIAG[i]
      local t = sq + d
      local x = b[t]
      while x == 0 do t = t + d; x = b[t] end
      if x == bb or x == qq then return true end
      d = ORTH[i]
      t = sq + d
      x = b[t]
      while x == 0 do t = t + d; x = b[t] end
      if x == rr or x == qq then return true end
    end
    return false
  end
  E.attacked = attacked

  local function inCheck() return attacked(side == 1 and kW or kB, -side) end
  E.inCheck = inCheck

  -- pseudo-legal moves appended to ml after index n; returns the new last index.
  -- caps: captures, en passant and queen promotions only (for the quiescence search).
  local function gen(ml, n, caps)
    local s = side
    for si = 1, 64 do
      local sq = SQUARES[si]
      local p = b[sq] * s
      if p > 0 then
        if p == 1 then
          local fwd = sq + 10 * s
          local promoting = (s == 1 and sq >= 81) or (s == -1 and sq <= 38)
          for c = fwd - 1, fwd + 1, 2 do
            local x = b[c]
            if x ~= OFF and x * s < 0 then
              if promoting then
                n = n + 1; ml[n] = sq + 128 * c + 81920
                if not caps then
                  n = n + 1; ml[n] = sq + 128 * c + 65536
                  n = n + 1; ml[n] = sq + 128 * c + 49152
                  n = n + 1; ml[n] = sq + 128 * c + 32768
                end
              else
                n = n + 1; ml[n] = sq + 128 * c
              end
            elseif c == ep and ep ~= 0 then
              n = n + 1; ml[n] = sq + 128 * c
            end
          end
          if b[fwd] == 0 then
            if promoting then
              n = n + 1; ml[n] = sq + 128 * fwd + 81920
              if not caps then
                n = n + 1; ml[n] = sq + 128 * fwd + 65536
                n = n + 1; ml[n] = sq + 128 * fwd + 49152
                n = n + 1; ml[n] = sq + 128 * fwd + 32768
              end
            elseif not caps then
              n = n + 1; ml[n] = sq + 128 * fwd
              if (s == 1 and sq <= 38) or (s == -1 and sq >= 81) then
                local f2 = fwd + 10 * s
                if b[f2] == 0 then n = n + 1; ml[n] = sq + 128 * f2 end
              end
            end
          end
        elseif p == 2 or p == 6 then
          local offs = p == 2 and KNIGHT or KING
          for i = 1, 8 do
            local to = sq + offs[i]
            local x = b[to]
            if x == 0 then
              if not caps then n = n + 1; ml[n] = sq + 128 * to end
            elseif x ~= OFF and x * s < 0 then
              n = n + 1; ml[n] = sq + 128 * to
            end
          end
          if p == 6 and not caps then
            if s == 1 then
              if sq == 25 then
                if CR_WK[cr] and b[26] == 0 and b[27] == 0 and b[28] == 4
                  and not attacked(25, -1) and not attacked(26, -1) and not attacked(27, -1) then
                  n = n + 1; ml[n] = 25 + 128 * 27
                end
                if CR_WQ[cr] and b[24] == 0 and b[23] == 0 and b[22] == 0 and b[21] == 4
                  and not attacked(25, -1) and not attacked(24, -1) and not attacked(23, -1) then
                  n = n + 1; ml[n] = 25 + 128 * 23
                end
              end
            elseif sq == 95 then
              if CR_BK[cr] and b[96] == 0 and b[97] == 0 and b[98] == -4
                and not attacked(95, 1) and not attacked(96, 1) and not attacked(97, 1) then
                n = n + 1; ml[n] = 95 + 128 * 97
              end
              if CR_BQ[cr] and b[94] == 0 and b[93] == 0 and b[92] == 0 and b[91] == -4
                and not attacked(95, 1) and not attacked(94, 1) and not attacked(93, 1) then
                n = n + 1; ml[n] = 95 + 128 * 93
              end
            end
          end
        else
          local d1, d2 = 1, 4
          local dirs = p == 4 and ORTH or DIAG
          if p == 5 then d2 = 8; dirs = KING end
          for i = d1, d2 do
            local d = dirs[i]
            local to = sq + d
            local x = b[to]
            while x == 0 do
              if not caps then n = n + 1; ml[n] = sq + 128 * to end
              to = to + d
              x = b[to]
            end
            if x ~= OFF and x * s < 0 then n = n + 1; ml[n] = sq + 128 * to end
          end
        end
      end
    end
    return n
  end
  E.gen = gen

  local unmake
  -- makes a pseudo-legal move; returns false (and takes it back) if it leaves the mover in check
  local function make(m)
    local from = m % 128
    local r = (m - from) / 128
    local to = r % 128
    local promo = (r - to) / 128
    local p = b[from]
    local cap = b[to]
    local h = hN + 1
    hN = h
    hMove[h], hPiece[h], hCap[h], hCapSq[h], hEp[h], hCr[h] = m, p, cap, to, ep, cr
    hHalf[h], hFull[h], hKey[h], hMg[h], hEg[h], hPh[h] = half, full, key, mg, eg, phase
    hPk[h] = pk
    local k, g, e = key, mg, eg
    if ep ~= 0 then k = k - ZEP[ep % 10] end
    local np = p
    if promo ~= 0 then
      np = p > 0 and promo or -promo
      phase = phase + PH[np]
      cnt[p + 7] = cnt[p + 7] - 1
      cnt[np + 7] = cnt[np + 7] + 1
    end
    local fi, ti = (p + 6) * 120 + from, (np + 6) * 120 + to
    k, g, e = k - ZP[fi] + ZP[ti], g - MG[fi] + MG[ti], e - EG[fi] + EG[ti]
    b[from] = 0
    b[to] = np
    half = half + 1
    if cap ~= 0 then
      local ci = (cap + 6) * 120 + to
      k, g, e = k - ZP[ci], g - MG[ci], e - EG[ci]
      phase = phase - PH[cap]
      cnt[cap + 7] = cnt[cap + 7] - 1
      half = 0
      if cap == 1 or cap == -1 then pk = pk - ZP[ci] end
    end
    local newEp = 0
    if p == 1 or p == -1 then
      half = 0
      pk = pk - ZP[fi]
      if np == p then pk = pk + ZP[ti] end
      if to == ep and ep ~= 0 then
        local cs = to - 10 * p
        local cp = b[cs]
        b[cs] = 0
        local ci = (cp + 6) * 120 + cs
        k, g, e = k - ZP[ci], g - MG[ci], e - EG[ci]
        cnt[cp + 7] = cnt[cp + 7] - 1
        pk = pk - ZP[ci]
        hCap[h], hCapSq[h] = cp, cs
      elseif to - from == 20 * p then
        if b[to - 1] == -p or b[to + 1] == -p then newEp = from + 10 * p end
      end
    elseif p == 6 then
      kW = to
      if to - from == 2 then
        b[28], b[26] = 0, 4
        k, g, e = k - ZP[1200 + 28] + ZP[1200 + 26], g - MG[1200 + 28] + MG[1200 + 26], e - EG[1200 + 28] + EG[1200 + 26]
      elseif from - to == 2 then
        b[21], b[24] = 0, 4
        k, g, e = k - ZP[1200 + 21] + ZP[1200 + 24], g - MG[1200 + 21] + MG[1200 + 24], e - EG[1200 + 21] + EG[1200 + 24]
      end
    elseif p == -6 then
      kB = to
      if to - from == 2 then
        b[98], b[96] = 0, -4
        k, g, e = k - ZP[240 + 98] + ZP[240 + 96], g - MG[240 + 98] + MG[240 + 96], e - EG[240 + 98] + EG[240 + 96]
      elseif from - to == 2 then
        b[91], b[94] = 0, -4
        k, g, e = k - ZP[240 + 91] + ZP[240 + 94], g - MG[240 + 91] + MG[240 + 94], e - EG[240 + 91] + EG[240 + 94]
      end
    end
    local ncr = CRU[CRU[cr * 120 + from] * 120 + to]
    if ncr ~= cr then k = k - ZCR[cr] + ZCR[ncr]; cr = ncr end
    if newEp ~= 0 then k = k + ZEP[newEp % 10] end
    ep = newEp
    if side == 1 then side = -1; k = k + ZSIDE else side = 1; k = k - ZSIDE; full = full + 1 end
    key, mg, eg = k, g, e
    posKey[h] = k
    if attacked(side == 1 and kB or kW, side) then unmake(); return false end
    -- the en passant square only counts when the capture is legal (not when the taking pawn is pinned), so
    -- the same position always has the same key (threefold repetition)
    if newEp ~= 0 then
      local okEp = false
      for d = -1, 1, 2 do
        if not okEp and b[to + d] == side and make((to + d) + 128 * newEp) then unmake(); okEp = true end
      end
      if not okEp then key = key - ZEP[newEp % 10]; posKey[h] = key; ep = 0 end
    end
    return true
  end
  E.make = make

  unmake = function()
    local h = hN
    local m = hMove[h]
    local from = m % 128
    local to = ((m - from) / 128) % 128
    local p = hPiece[h]
    local cap = hCap[h]
    local np = b[to]
    if np ~= p then cnt[np + 7] = cnt[np + 7] - 1; cnt[p + 7] = cnt[p + 7] + 1 end
    b[from] = p
    b[to] = 0
    b[hCapSq[h]] = cap
    if cap ~= 0 then cnt[cap + 7] = cnt[cap + 7] + 1 end
    if p == 6 then
      kW = from
      if to - from == 2 then b[26], b[28] = 0, 4 elseif from - to == 2 then b[24], b[21] = 0, 4 end
    elseif p == -6 then
      kB = from
      if to - from == 2 then b[96], b[98] = 0, -4 elseif from - to == 2 then b[94], b[91] = 0, -4 end
    end
    ep, cr, half, full, key, mg, eg, phase = hEp[h], hCr[h], hHalf[h], hFull[h], hKey[h], hMg[h], hEg[h], hPh[h]
    pk = hPk[h]
    side = -side
    hN = h - 1
  end
  E.unmake = unmake

  -- a pass, for the search's null move (never while in check)
  function E.makeNull()
    local h = hN + 1
    hN = h
    hMove[h], hPiece[h], hCap[h], hCapSq[h], hEp[h], hCr[h] = 0, 0, 0, 0, ep, cr
    hHalf[h], hFull[h], hKey[h], hMg[h], hEg[h], hPh[h] = half, full, key, mg, eg, phase
    hPk[h] = pk
    local k = key
    if ep ~= 0 then k = k - ZEP[ep % 10]; ep = 0 end
    if side == 1 then side = -1; k = k + ZSIDE else side = 1; k = k - ZSIDE end
    key = k
    half = 0
    posKey[h] = k
  end
  function E.unmakeNull()
    local h = hN
    ep, cr, half, full, key, mg, eg, phase = hEp[h], hCr[h], hHalf[h], hFull[h], hKey[h], hMg[h], hEg[h], hPh[h]
    side = -side
    hN = h - 1
  end

  function E.side() return side end
  function E.key() return key end
  function E.half() return half end
  function E.ep() return ep end
  function E.castling() return cr end
  function E.kings() return kW, kB end
  function E.mgeg() return mg, eg, phase end
  function E.pawnKey() return pk end
  function E.ply() return hN end
  function E.lastMove() return hN > 0 and hMove[hN] or nil end

  -- has this position been seen before since the last pawn move or capture (the search's draw test)?
  function E.isRepeat()
    local stop = hN - half
    if stop < 0 then stop = 0 end
    for i = hN - 2, stop, -2 do
      if posKey[i] == key then return true end
    end
    return false
  end
  -- how many times this position has stood on the board (threefold repetition)
  function E.repeats()
    local n = 1
    local stop = hN - half
    if stop < 0 then stop = 0 end
    for i = hN - 2, stop, -2 do
      if posKey[i] == key then n = n + 1 end
    end
    return n
  end

  -- dead position: no pawns, rooks or queens, and either at most one minor piece or only bishops that
  -- all stand on squares of one colour
  function E.insufficient()
    if cnt[8] + cnt[6] + cnt[11] + cnt[3] + cnt[12] + cnt[2] > 0 then return false end
    local wn, bn, wb, bb = cnt[9], cnt[5], cnt[10], cnt[4]
    if wn + bn + wb + bb <= 1 then return true end
    if wn + bn > 0 then return false end
    local light, dark = false, false
    for si = 1, 64 do
      local sq = SQUARES[si]
      local x = b[sq]
      if x == 3 or x == -3 then
        if (sq % 10 + floor(sq / 10)) % 2 == 0 then dark = true else light = true end
      end
    end
    return not (light and dark)
  end

  local scratch = {}
  -- legal moves as numbers (a new table, for the game layer; the search uses gen/make directly)
  function E.legal(out)
    out = out or {}
    local n = gen(scratch, 0, false)
    local c = 0
    for i = 1, n do
      local m = scratch[i]
      if make(m) then unmake(); c = c + 1; out[c] = m end
    end
    for i = c + 1, #out do out[i] = nil end
    return out
  end

  local pml = {}
  local function perft(d, top)
    local n = gen(pml, top, false)
    local count = 0
    for i = top + 1, n do
      if make(pml[i]) then
        if d <= 1 then count = count + 1 else count = count + perft(d - 1, n) end
        unmake()
      end
    end
    return count
  end
  function E.perft(d)
    if d <= 0 then return 1 end
    return perft(d, 0)
  end

  ---------------------------------------------------------------- FEN
  function E.setFEN(fen)
    if type(fen) ~= "string" then return false, "no FEN" end
    local placement, stm, castle, eps, hm, fm = fen:match("^%s*(%S+)%s+([wb])%s+(%S+)%s+(%S+)%s*(%d*)%s*(%d*)%s*$")
    if not placement then return false, "bad FEN" end
    clear()
    local rank, file = 7, 0
    local kings = { [6] = 0, [-6] = 0 }
    for i = 1, #placement do
      local ch = ssub(placement, i, i)
      if ch == "/" then
        if file ~= 8 then clear(); return false, "bad rank" end
        rank, file = rank - 1, 0
        if rank < 0 then clear(); return false, "too many ranks" end
      elseif ch:match("%d") then
        file = file + tonumber(ch)
        if file > 8 then clear(); return false, "bad rank" end
      else
        local t = FROM_LETTER[supper(ch)]
        if not t or file > 7 then clear(); return false, "bad piece" end
        local p = ch == supper(ch) and t or -t
        if (t == 1) and (rank == 0 or rank == 7) then clear(); return false, "pawn on the first or last rank" end
        put(21 + file + 10 * rank, p)
        if t == 6 then kings[p] = kings[p] + 1 end
        file = file + 1
      end
    end
    if rank ~= 0 or file ~= 8 then clear(); return false, "bad board" end
    if kings[6] ~= 1 or kings[-6] ~= 1 then clear(); return false, "needs one king each" end
    side = stm == "w" and 1 or -1
    local c = 0
    if castle ~= "-" then
      for i = 1, #castle do
        local ch = ssub(castle, i, i)
        if ch == "K" and b[25] == 6 and b[28] == 4 then c = c + (c % 2 >= 1 and 0 or 1)
        elseif ch == "Q" and b[25] == 6 and b[21] == 4 then c = c + (CR_WQ[c] and 0 or 2)
        elseif ch == "k" and b[95] == -6 and b[98] == -4 then c = c + (CR_BK[c] and 0 or 4)
        elseif ch == "q" and b[95] == -6 and b[91] == -4 then c = c + (CR_BQ[c] and 0 or 8)
        elseif not ("KQkq"):find(ch, 1, true) then clear(); return false, "bad castling" end
      end
    end
    cr = c
    key = key + ZCR[cr]
    if eps ~= "-" then
      local sq = NAMESQ[eps]
      if not sq then clear(); return false, "bad en passant square" end
      -- keep it only if a pawn of the side to move can take there
      local pawnSq = sq - 10 * side
      if (side == 1 and floor(sq / 10) == 7 or side == -1 and floor(sq / 10) == 4)
        and b[pawnSq] == -side and b[sq] == 0 and (b[pawnSq - 1] == side or b[pawnSq + 1] == side) then
        ep = sq
        key = key + ZEP[ep % 10]
      end
    end
    if side == -1 then key = key + ZSIDE end
    half = tonumber(hm) or 0
    full = tonumber(fm) or 1
    if full < 1 then full = 1 end
    hN = 0
    posKey[0] = key
    -- the side that just moved can't be in check
    if attacked(side == 1 and kB or kW, side) then clear(); return false, "the side not to move is in check" end
    if ep ~= 0 then
      -- (as after a move: only an en passant capture that is legal keeps the square)
      local okEp, pawnSq = false, ep - 10 * side
      for d = -1, 1, 2 do
        if not okEp and b[pawnSq + d] == side and make((pawnSq + d) + 128 * ep) then unmake(); okEp = true end
      end
      if not okEp then key = key - ZEP[ep % 10]; ep = 0; posKey[0] = key end
    end
    return true
  end

  function E.getFEN()
    local rows = {}
    for rank = 7, 0, -1 do
      local row, empty = {}, 0
      for file = 0, 7 do
        local p = b[21 + file + 10 * rank]
        if p == 0 then
          empty = empty + 1
        else
          if empty > 0 then row[#row + 1] = tostring(empty); empty = 0 end
          local l = LETTER[p > 0 and p or -p]
          row[#row + 1] = p > 0 and l or slower(l)
        end
      end
      if empty > 0 then row[#row + 1] = tostring(empty) end
      rows[#rows + 1] = concat(row)
    end
    local c = (CR_WK[cr] and "K" or "") .. (CR_WQ[cr] and "Q" or "") .. (CR_BK[cr] and "k" or "") .. (CR_BQ[cr] and "q" or "")
    return concat(rows, "/") .. " " .. (side == 1 and "w" or "b") .. " " .. (c == "" and "-" or c) .. " "
      .. (ep ~= 0 and SQNAME[ep] or "-") .. " " .. half .. " " .. full
  end

  E.setFEN(START_FEN)
  return E
end

---------------------------------------------------------------- moves as text
local function decode(m)
  local from = m % 128
  local r = (m - from) / 128
  local to = r % 128
  return from, to, (r - to) / 128
end
Chess.Decode = decode
function Chess.Encode(from, to, promo) return from + 128 * to + 16384 * (promo or 0) end

function Chess.ToUCI(m)
  local from, to, promo = decode(m)
  return SQNAME[from] .. SQNAME[to] .. (PROMO_LETTER[promo] or "")
end

-- a well-formed UCI move string ("e2e4", "e7e8q"); doesn't say whether it is legal
function Chess.ValidUCI(s)
  return type(s) == "string" and s:match("^[a-h][1-8][a-h][1-8][qrbn]?$") ~= nil
end

-- the SAN of legal move m in the engine's current position (legal: that position's legal list)
local function san(E, m, legal)
  local b = E.board
  local from, to, promo = decode(m)
  local p = b[from]
  local t = p > 0 and p or -p
  local s
  if t == 6 and to - from == 2 then s = "O-O"
  elseif t == 6 and from - to == 2 then s = "O-O-O"
  else
    local capture = b[to] ~= 0 or (t == 1 and to == E.ep() and E.ep() ~= 0)
    if t == 1 then
      s = (capture and (ssub(SQNAME[from], 1, 1) .. "x") or "") .. SQNAME[to] .. (promo ~= 0 and ("=" .. LETTER[promo]) or "")
    else
      local sameFile, sameRank, other = false, false, false
      for i = 1, #legal do
        local o = legal[i]
        if o ~= m then
          local of, ot = decode(o)
          if ot == to and b[of] == p then
            other = true
            if of % 10 == from % 10 then sameFile = true end
            if floor(of / 10) == floor(from / 10) then sameRank = true end
          end
        end
      end
      local dis = ""
      if other then
        if not sameFile then dis = ssub(SQNAME[from], 1, 1)
        elseif not sameRank then dis = ssub(SQNAME[from], 2, 2)
        else dis = SQNAME[from] end
      end
      s = LETTER[t] .. dis .. (capture and "x" or "") .. SQNAME[to]
    end
  end
  E.make(m)
  if E.inCheck() then
    local any = #E.legal() > 0
    s = s .. (any and "+" or "#")
  end
  E.unmake()
  return s
end
Chess.SAN = san

local function bare(s) return (s:gsub("[+#!?]", ""):gsub("0", "O")) end

-- finds the legal move a SAN or UCI string names (nil if none)
local function parseMove(E, str, legal)
  if type(str) ~= "string" then return nil end
  str = str:match("^%s*(.-)%s*$")
  if Chess.ValidUCI(slower(str)) and #str >= 4 then
    local l = slower(str)
    for i = 1, #legal do
      if Chess.ToUCI(legal[i]) == l then return legal[i] end
    end
    -- a pawn reaching the last rank with no promotion letter becomes a queen
    if #l == 4 then
      for i = 1, #legal do
        if Chess.ToUCI(legal[i]) == l .. "q" then return legal[i] end
      end
    end
  end
  local want = bare(str)
  -- "e8Q" / "exd8q" without "="
  want = want:gsub("([1-8])([QRBNqrbn])$", function(r, l) return r .. "=" .. supper(l) end)
  -- only moves to the square the SAN names (or castling) need their SAN worked out
  local target = NAMESQ[want:match("([a-h][1-8])=?[QRBN]?$") or ""]
  local castle = want == "O-O" or want == "O-O-O"
  if not target and not castle then return nil end
  for i = 1, #legal do
    local m = legal[i]
    local from, to = decode(m)
    local p = E.board[from]
    if (castle and (p == 6 or p == -6) and (to - from == 2 or from - to == 2)) or to == target then
      local s = bare(san(E, m, legal))
      -- a pawn reaching the last rank with no piece named ("a8") becomes a queen
      if s == want or (m >= 81920 and s:gsub("=Q$", "") == want) then return m end
    end
  end
  return nil
end
Chess.ParseMove = parseMove

---------------------------------------------------------------- the game layer
local Game = {}
Game.__index = Game
Chess.Game = Game

-- a new game from fen (the starting position if nil); nil, reason if the FEN is bad
function Chess.NewGame(fen)
  local E = Chess.NewEngine()
  local ok, err = E.setFEN(fen or START_FEN)
  if not ok then return nil, err end
  local g = setmetatable({ E = E, startFEN = E.getFEN(), moves = {}, sans = {}, legalCache = nil }, Game)
  return g
end

-- a game from a save ({ fen = start FEN, moves = "e2e4 e7e5 ..." } or a moves table); nil, reason if
-- the save is broken (a move that isn't legal)
function Chess.LoadGame(save)
  if type(save) ~= "table" then return nil, "no save" end
  local g, err = Chess.NewGame(save.fen)
  if not g then return nil, err end
  local list = save.moves
  if type(list) == "string" then
    local t = {}
    for w in list:gmatch("%S+") do t[#t + 1] = w end
    list = t
  end
  if type(list) == "table" then
    for i = 1, #list do
      if not g:Move(list[i]) then return nil, "bad move " .. tostring(list[i]) end
    end
  end
  return g
end

function Game:legalNums()
  if not self.legalCache then self.legalCache = self.E.legal() end
  return self.legalCache
end

local function record(E, m, legal)
  local from, to, promo = decode(m)
  local b = E.board
  local p = b[from]
  local t = p > 0 and p or -p
  return {
    uci = Chess.ToUCI(m), san = san(E, m, legal), from = SQNAME[from], to = SQNAME[to],
    promo = PROMO_LETTER[promo], piece = LETTER[t], color = p > 0 and "w" or "b",
    capture = b[to] ~= 0 or (t == 1 and to == E.ep() and E.ep() ~= 0),
    castle = t == 6 and (to - from == 2 or from - to == 2) or nil, m = m,
  }
end

-- every legal move: { uci, san, from, to, promo, piece, color, capture, castle }
function Game:LegalMoves()
  local legal = self:legalNums()
  local out = {}
  for i = 1, #legal do out[i] = record(self.E, legal[i], legal) end
  return out
end

-- the legal moves of the piece on square sq ("e2"), for highlighting targets (no SAN, quick)
function Game:LegalFrom(sqName)
  local sq = NAMESQ[sqName]
  local out = {}
  if not sq then return out end
  local legal = self:legalNums()
  for i = 1, #legal do
    local from, to, promo = decode(legal[i])
    if from == sq then out[#out + 1] = { uci = Chess.ToUCI(legal[i]), from = sqName, to = SQNAME[to], promo = PROMO_LETTER[promo] } end
  end
  return out
end

-- is a move from -> to a promotion (the UI asks which piece)?
function Game:IsPromotion(fromName, toName)
  for _, mv in ipairs(self:LegalFrom(fromName)) do
    if mv.to == toName and mv.promo then return true end
  end
  return false
end

-- plays a move given as UCI ("e2e4", "e7e8n") or SAN ("Nf3", "O-O", "exd8=Q"); returns the move
-- record, or nil and a reason (an illegal move, or the game is over)
function Game:Move(str)
  if self:Status() ~= "play" then return nil, "the game is over" end
  local legal = self:legalNums()
  local m = parseMove(self.E, str, legal)
  if not m then return nil, "not a legal move" end
  local rec = record(self.E, m, legal)
  self.E.make(m)
  self.moves[#self.moves + 1] = rec.uci
  self.sans[#self.sans + 1] = rec.san
  self.legalCache, self.statusCache = nil, nil
  self.last = rec
  return rec
end

-- takes the last move back; returns its UCI or nil
function Game:Undo()
  local n = #self.moves
  if n == 0 then return nil end
  self.E.unmake()
  local u = self.moves[n]
  self.moves[n], self.sans[n] = nil, nil
  self.legalCache, self.statusCache = nil, nil
  self.last = nil
  if n > 1 then
    local from, to = self.moves[n - 1]:sub(1, 2), self.moves[n - 1]:sub(3, 4)
    self.last = { uci = self.moves[n - 1], san = self.sans[n - 1], from = from, to = to }
  end
  return u
end

-- "play", or how it ended: "checkmate", "stalemate", "repetition" (threefold), "fifty" (fifty moves
-- each without a pawn move or capture), "material" (nobody can mate). Second value: the winner "w"/"b"
-- after a checkmate (nil for draws).
function Game:Status()
  if self.statusCache then return self.statusCache[1], self.statusCache[2] end
  local E = self.E
  local st, winner
  if #self:legalNums() == 0 then
    if E.inCheck() then st, winner = "checkmate", E.side() == 1 and "b" or "w" else st = "stalemate" end
  elseif E.insufficient() then st = "material"
  elseif E.half() >= 100 then st = "fifty"
  elseif E.repeats() >= 3 then st = "repetition"
  else st = "play" end
  self.statusCache = { st, winner }
  return st, winner
end
function Game:IsOver() return self:Status() ~= "play" end

function Game:Turn() return self.E.side() == 1 and "w" or "b" end
function Game:InCheck() return self.E.inCheck() end
function Game:FEN() return self.E.getFEN() end
function Game:StartFEN() return self.startFEN end
function Game:Moves() return self.moves end          -- UCI list (don't change it)
function Game:History() return self.sans end         -- SAN list (don't change it)
function Game:LastMove() return self.last end
function Game:Ply() return #self.moves end
function Game:MoveNumber() return floor(#self.moves / 2) + 1 end   -- the move being played now
function Game:MovesPlayed() return floor((#self.moves + 1) / 2) end   -- full moves made (a win as Black in 2 moves: 2)

-- can this side still checkmate by any series of legal moves? (Running out of time against a side that can't is
-- a draw.) No with a lone king; no with one knight, or bishops all on one colour, when the other side has only
-- its king (or only bishops on that same colour). Anything else can, if the other side helps.
function Game:CanMate(color)
  local E = self.E
  local b, cnt = E.board, E.cnt
  local s = color == "w" and 1 or -1
  local P, N, B, R, Q = cnt[s + 7], cnt[2 * s + 7], cnt[3 * s + 7], cnt[4 * s + 7], cnt[5 * s + 7]
  if P + R + Q > 0 then return true end
  if N + B == 0 then return false end
  if N >= 2 or (N >= 1 and B >= 1) then return true end
  local oP, oN, oB, oR, oQ = cnt[-s + 7], cnt[-2 * s + 7], cnt[-3 * s + 7], cnt[-4 * s + 7], cnt[-5 * s + 7]
  if oP + oN + oR + oQ > 0 then return true end
  if N == 1 then return oB > 0 end
  -- bishops only (any number, both sides): a dead position only when they all stand on one colour
  local light, dark = false, false
  for r = 0, 7 do
    for f = 0, 7 do
      local x = b[21 + f + 10 * r]
      if x == 3 or x == -3 then
        if (f + r) % 2 == 0 then dark = true else light = true end
      end
    end
  end
  return light and dark
end

-- the piece on a square: "wK", "bp"-style codes as color .. letter ("w" / "b" and P N B R Q K), or nil
function Game:PieceAt(sqName)
  local sq = type(sqName) == "number" and sqName or NAMESQ[sqName]
  local p = sq and self.E.board[sq]
  if not p or p == 0 or p == OFF then return nil end
  return (p > 0 and "w" or "b") .. LETTER[p > 0 and p or -p]
end

-- the square of a king ("e1"), for drawing check
function Game:KingSquare(color)
  local kW, kB = self.E.kings()
  return SQNAME[color == "w" and kW or kB]
end

-- the save: start FEN and the moves (UCI, space separated)
function Game:Save()
  return { fen = self.startFEN, moves = concat(self.moves, " ") }
end

-- the move list as numbered SAN text: "1. e4 e5 2. Nf3"
function Game:MoveText()
  local out = {}
  local white = sfind(self.startFEN, " w ", 1, true) ~= nil
  local num = tonumber(self.startFEN:match("(%d+)%s*$")) or 1
  local i = 1
  if not white and #self.sans > 0 then out[1] = num .. "... " .. self.sans[1]; i = 2; num = num + 1 end
  while i <= #self.sans do
    local s = num .. ". " .. self.sans[i]
    if self.sans[i + 1] then s = s .. " " .. self.sans[i + 1] end
    out[#out + 1] = s
    i, num = i + 2, num + 1
  end
  return concat(out, " ")
end

-- material taken so far, by the side that took it: { w = { "p", "n", ... }, b = { ... } }, by
-- comparing the board with a full set (promotions can make it look odd; it is only for show)
-- (the pieces missing against the game's start position, so a game from a test position starts with none)
function Game:Captured()
  local start = self.startCnt
  if not start then
    start = {}
    local g0 = Chess.NewGame(self:StartFEN())
    local c0 = g0 and g0.E.cnt
    for t = 1, 5 do start[t + 7] = c0 and c0[t + 7] or ({ 8, 2, 2, 2, 1 })[t]; start[-t + 7] = c0 and c0[-t + 7] or ({ 8, 2, 2, 2, 1 })[t] end
    self.startCnt = start
  end
  local cnt = self.E.cnt
  local out = { w = {}, b = {} }
  for t = 5, 1, -1 do
    for _ = 1, start[-t + 7] - cnt[-t + 7] do out.w[#out.w + 1] = slower(LETTER[t]) end
    for _ = 1, start[t + 7] - cnt[t + 7] do out.b[#out.b + 1] = LETTER[t] end
  end
  return out
end

-- positions for trying things quickly (TestTools "load a test position"); all legal, the side to move
-- is the one that can show the rule
Chess.TEST_POSITIONS = {
  { name = "Mate in one", fen = "6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1" },
  { name = "Castling both ways", fen = "r3k2r/pppq1ppp/2npbn2/4p3/4P3/2NPBN2/PPPQ1PPP/R3K2R w KQkq - 0 1" },
  { name = "En passant", fen = "4k3/8/8/2pP4/8/8/8/4K3 w - c6 0 1" },
  { name = "Promotion", fen = "1n5k/P7/8/8/8/8/8/K7 w - - 0 1" },
  { name = "Stalemate trap", fen = "k7/8/8/2Q5/8/8/8/7K w - - 0 1" },
  { name = "Fifty moves soon", fen = "8/8/8/4k3/8/8/4K3/R7 w - - 96 80" },
  { name = "King and queen against king", fen = "8/8/8/4k3/8/8/8/3QK3 w - - 0 1" },
  { name = "Busy middle game", fen = "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1" },
}
