# The computer chess opponent (ChessAI.lua): it always plays a legal move (every level, odd positions, one
# legal move, none), finds mate in 1 and mate in 2 at the middle levels, doesn't leave its queen to be
# taken in simple positions, opening variety, the time slicing (the coroutine gives the frame back within
# its budget, by debugprofilestop or by a node count, and stops at the level's think time counted in positions, so
# it plays the same at any frame rate; a seeded think repeats its move), the frame
# driver (AI.Think: one answer, not before the level's minimum time, Cancel), and the levels getting
# stronger (a short match between low and high levels).
# Run on its own:  python3 tools/tests/test_chess_ai.py [seed]
import os, sys, time

T = "TapCatForever"

def ck(c, m):
    if not c: raise AssertionError("chess AI: " + m)

LUA = r'''
_C, _AI = TapCatForever.Chess, TapCatForever.ChessAI
-- a random roll that never takes the blunder chance (so the mate tests test the search, not the dice)
function _noBlunder(n) if n == 1000 then return 1000 end return math.random(n) end
-- runs a job: one Step per frame, the clock moves on a 60th of a second per frame
function _think(game, level, opts)
  local job = _AI.Start(game, level, opts)
  local steps = 0
  while not job.done do
    job:Step()
    _clock = _clock + 1 / 60
    steps = steps + 1
    assert(steps < 200000, "job never finished")
  end
  return job.move, job, steps
end
-- is the side to move's best answer a mate in one?
local function mateInOne(g)
  for _, r in ipairs(g:LegalMoves()) do
    g:Move(r.uci)
    local st = g:Status()
    g:Undo()
    if st == "checkmate" then return true end
  end
  return false
end
function _isMate1(fen, uci)
  local g = _C.NewGame(fen)
  if not g:Move(uci) then return false end
  return g:Status() == "checkmate"
end
-- after uci, does every reply leave a mate in one (or is it mate already)?
function _isMate2(fen, uci)
  local g = _C.NewGame(fen)
  if not g:Move(uci) then return false end
  if g:Status() == "checkmate" then return true end
  if g:IsOver() then return false end
  for _, r in ipairs(g:LegalMoves()) do
    g:Move(r.uci)
    local ok = mateInOne(g)
    g:Undo()
    if not ok then return false end
  end
  return true
end
-- can the other side win this side's queen right away (taken by a cheaper piece, or taken with no way to take back)?
local VALUE = { P = 1, N = 3, B = 3, R = 5, Q = 9, K = 100 }
function _queenHangs(g, color)
  for _, r in ipairs(g:LegalMoves()) do
    if g:PieceAt(r.to) == color .. "Q" then
      if VALUE[r.piece] < 9 then return true, r.san end
      g:Move(r.uci)
      local back = false
      for _, r2 in ipairs(g:LegalMoves()) do if r2.to == r.to then back = true end end
      g:Undo()
      if not back then return true, r.san end
    end
  end
  return false
end
-- plays a game between two levels (separate searchers); returns the score for white and the end
function _match(lw, lb, maxPly, time)
  local g = _C.NewGame()
  local sw, sb = _AI.NewSearcher(), _AI.NewSearcher()
  while not g:IsOver() and g:Ply() < maxPly do
    local white = g:Turn() == "w"
    local mv = _think(g, white and lw or lb, { searcher = white and sw or sb, time = time })
    assert(mv and g:Move(mv), "illegal move " .. tostring(mv) .. " in " .. g:FEN())
  end
  local st, winner = g:Status()
  if winner == "w" then return 1, st, g:Ply() elseif winner == "b" then return 0, st, g:Ply() end
  return 0.5, st, g:Ply()
end
'''

def check(seed, load_addon):
    lua = load_addon()
    ev, ex = lua.eval, lua.execute
    ex("math.randomseed(%d)" % seed)
    ex(LUA)
    think = ev("function(fen, lv, opts) local m, job, steps = _think({ fen = fen }, lv, opts); return m, job, steps end")
    t0 = time.time()

    # ------------------------------------------------------------ always a legal move
    n = ex('''
      local count = 0
      for game = 1, 2 do
        local g = _C.NewGame()
        while not g:IsOver() and g:Ply() < 50 do
          local lv = (g:Ply() + game) % 8 + 1
          local mv = _think(g, lv, { time = 0.3 })
          assert(mv and g:Move(mv), "level " .. lv .. " played " .. tostring(mv) .. " in " .. g:FEN())
          count = count + 1
        end
      end
      -- one legal move: played at once; no legal move: nil
      local mv, job = _think({ fen = "k7/8/1Q6/8/8/8/8/K7 b - - 0 1" }, 8)
      assert(mv == nil, "stalemate: no move")
      mv, job = _think({ fen = "7k/6Q1/6K1/8/8/8/8/8 b - - 0 1" }, 8)
      assert(mv == nil and job.done, "checkmated: no move")
      mv, job = _think({ fen = "7k/8/8/8/8/8/6R1/K5R1 b - - 0 1" }, 8)
      assert(mv == "h8h7", "one legal move: " .. tostring(mv))
      assert(job.info.depth == 0, "one legal move needs no search")
      -- a game passed as a start FEN and moves (UCI or SAN), and a Chess game object
      mv = _think({ fen = _C.START_FEN, moves = "e2e4 e7e5 g1f3" }, 4)
      assert(_C.LoadGame({ moves = "e2e4 e7e5 g1f3 " .. mv }), "move after a move list")
      local g = _C.NewGame()
      g:Move("d4"); g:Move("d5")
      mv = _think(g, 5)
      assert(g:Move(mv), "move for a game object")
      count = count + 4
      return count''')
    ck(n > 50, "legal moves (%r)" % n)
    print("chess AI legal: %d moves by every level in two games and odd positions, all legal (%.1fs)" % (n, time.time() - t0))

    # ------------------------------------------------------------ mate in 1 and 2
    MATE1 = ["6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1",
             "r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4",
             "rnbqkbnr/pppp1ppp/8/4p3/6P1/5P2/PPPPP2P/RNBQKBNR b KQkq - 0 2",
             "6rk/6pp/8/6N1/8/8/8/6K1 w - - 0 1",
             "3r2k1/8/8/8/8/8/5PPP/6K1 b - - 0 1",
             "k7/8/1K6/8/8/8/7Q/8 w - - 0 1"]
    MATE2 = ["kbK5/pp6/1P6/8/8/8/8/R7 w - - 0 1",
             "r2qkb1r/pp2nppp/3p4/2pNN1B1/2BnP3/3P4/PPP2PPP/R2bK2R w KQkq - 1 1",
             "7k/8/8/8/8/8/R7/1R4K1 w - - 0 1",
             "7k/8/5K2/8/8/8/8/Q7 w - - 0 1"]
    found = []
    for lv in (4, 5, 6):
        for fen in MATE1:
            mv = think(fen, lv, ev("{ random = _noBlunder }"))[0]
            ck(ev("_isMate1")(fen, mv), "level %d misses mate in 1 in %s (played %s)" % (lv, fen, mv))
        found.append("level %d mate in 1: %d of %d" % (lv, len(MATE1), len(MATE1)))
    for lv in (5, 6, 7):
        for fen in MATE2:
            mv = think(fen, lv, ev("{ random = _noBlunder }"))[0]
            ck(ev("_isMate2")(fen, mv), "level %d misses mate in 2 in %s (played %s)" % (lv, fen, mv))
        found.append("level %d mate in 2: %d of %d" % (lv, len(MATE2), len(MATE2)))
    print("chess AI mates: " + "; ".join(found) + " (%.1fs)" % (time.time() - t0))

    # ------------------------------------------------------------ the queen
    QUEEN = [("k7/8/8/8/3p4/4Q3/8/4K3 w - - 0 1", "w"),
             ("rnb1kbnr/pppp1ppp/8/4p3/3qP3/5N2/PPPP1PPP/RNBQKB1R b KQkq - 0 1", "b"),
             ("rnbqkb1r/pppp1ppp/5n2/4p3/4P3/2N2Q2/PPPP1PPP/R1B1KBNR b KQkq - 0 1", "b"),
             ("r1bqkbnr/pppp1ppp/2n5/4p2Q/4P3/8/PPPP1PPP/RNB1KBNR b KQkq - 0 1", "b"),
             ("r1b1kbnr/pppp1ppp/2n5/4p1q1/4P3/3P1N2/PPP2PPP/RNBQKB1R b KQkq - 0 1", "b"),
             ("rnb1kbnr/ppp2ppp/8/3qp3/8/2N5/PPPP1PPP/R1BQKBNR b KQkq - 1 4", "b"),
             ("r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5Q2/PPPP1PPP/RNB1K1NR w KQkq - 2 3", "w")]
    checked = 0
    for lv in (4, 5, 6):
        for fen, color in QUEEN:
            for k in range(2):
                mv = think(fen, lv, ev("{ random = _noBlunder }"))[0]
                hangs = ev("function(f, m, c) local g = _C.NewGame(f); assert(g:Move(m)); return _queenHangs(g, c) end")(fen, mv, color)
                hangs = hangs[0] if isinstance(hangs, tuple) else hangs
                ck(not hangs, "level %d leaves its queen to be taken after %s in %s" % (lv, mv, fen))
                checked += 1
    print("chess AI queen: levels 4 to 6 keep the queen safe in %d tries over %d positions (%.1fs)" % (checked, len(QUEEN), time.time() - t0))

    # ------------------------------------------------------------ opening variety
    firsts = ex('''
      local seen, n = {}, 0
      for i = 1, 24 do
        local mv = _think({}, 8)
        if not seen[mv] then seen[mv] = true; n = n + 1 end
      end
      local replies = {}
      for i = 1, 12 do replies[_think({ moves = "e2e4" }, 6)] = true end
      local r = 0
      for _ in pairs(replies) do r = r + 1 end
      return n * 100 + r''')
    ck(firsts // 100 >= 3 and firsts % 100 >= 2, "opening variety: %d first moves, %d replies to e4" % (firsts // 100, firsts % 100))
    print("chess AI openings: %d different first moves in 24 games, %d replies to 1. e4 in 12" % (firsts // 100, firsts % 100))

    # ------------------------------------------------------------ time slicing
    r = ex('''
      debugprofilestop = function() return os.clock() * 1000 end
      local KIWI = "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"
      local job = _AI.Start({ fen = KIWI }, 8)
      local times, t0 = {}, _clock
      local suspended = false
      while not job.done do
        local c = os.clock()
        job:Step()
        times[#times + 1] = (os.clock() - c) * 1000
        if not job.done and coroutine.status(job.co) == "suspended" then suspended = true end
        _clock = _clock + 1 / 60
      end
      local wall = _clock - t0
      table.sort(times)
      local out = { steps = #times, max = times[#times], p90 = times[math.floor(#times * 0.9)], wall = wall,
                    depth = job.info.depth, nodes = job.info.nodes, move = job.move, suspended = suspended }
      -- a custom budget
      local job2 = _AI.Start({ fen = KIWI }, 8, { budgetMs = 3, time = 0.5 })
      local t2 = {}
      while not job2.done do
        local c = os.clock()
        job2:Step()
        t2[#t2 + 1] = (os.clock() - c) * 1000
        _clock = _clock + 1 / 60
      end
      table.sort(t2)
      out.p90b = t2[math.floor(#t2 * 0.9)]
      -- without debugprofilestop: a node count per frame
      debugprofilestop = nil
      local job3 = _AI.Start({ fen = KIWI }, 8)
      local last, most, steps3 = 0, 0, 0
      while not job3.done do
        job3:Step()
        local d = (job3.info.nodes or 0) - last
        last = job3.info.nodes or 0
        if d > most then most = d end
        steps3 = steps3 + 1
        _clock = _clock + 1 / 60
      end
      out.mostNodes, out.steps3 = most, steps3
      debugprofilestop = function() return os.clock() * 1000 end
      -- the same think at 10 and at 144 frames a second (a fresh searcher each): the same positions, depth and move
      local function at(fps)
        local j = _AI.Start({ fen = KIWI }, 8, { searcher = _AI.NewSearcher(), noBook = true })
        local w0 = _clock
        while not j.done do j:Step(); _clock = _clock + 1 / fps end
        return j.info.nodes, j.info.depth, j.move, _clock - w0
      end
      out.n10, out.d10, out.m10, out.w10 = at(10)
      out.n144, out.d144, out.m144, out.w144 = at(144)
      -- a rated game's think: the same seeded random numbers and an empty hash table give the same move again
      local function seeded(seed) local s = seed; return function(n) s = (s * 16807) % 2147483647; return math.floor(s / 2147483647 * n) + 1 end end
      local g = _C.NewGame(); g:Move("e2e4"); g:Move("e7e5"); g:Move("g1f3")
      local picks = {}
      for i = 1, 3 do
        local j = _AI.Start(g, 2, { random = seeded(12345), fresh = true })
        while not j.done do j:Step(); _clock = _clock + 1 / 60 end
        picks[i] = j.move
      end
      out.same = picks[1] == picks[2] and picks[2] == picks[3]
      return out''')
    r = dict(r)
    ck(r["suspended"] and r["steps"] >= 60, "the search gives the frame back many times: %r" % r)
    ck(r["p90"] <= 11 and r["max"] <= 30, "frames stay near the 8 ms budget: %r" % r)
    ck(r["p90b"] <= 5, "a 3 ms budget: %r" % r)
    limit = ev("math.floor(_AI.LEVELS[8].time * _AI.NODES_PER_SECOND)")
    ck(abs(r["nodes"] - limit) <= 64, "level 8 stops at its think time in positions (%d): %r" % (limit, r))
    ck(r["wall"] <= ev("_AI.LEVELS[8].time * _AI.WALL_CAP") + 0.1, "and never past its cap on the clock: %r" % r)
    ck(r["n10"] == r["n144"] and r["d10"] == r["d144"] and r["m10"] == r["m144"],
       "the same strength at 10 and 144 frames a second: %r" % {k: r[k] for k in ("n10", "d10", "m10", "w10", "n144", "d144", "m144", "w144")})
    ck(r["w10"] <= ev("_AI.LEVELS[8].time * _AI.WALL_CAP") + 0.2, "a low frame rate gets bigger slices, inside the cap: %r" % r["w10"])
    ck(r["same"], "a seeded think with an empty hash table picks the same move again (a rated game can't be rerolled)")
    ck(r["mostNodes"] <= ev("_AI.NODE_SLICE") + 130, "node-count slices: at most %d positions a frame (%r)" % (ev("_AI.NODE_SLICE"), r))
    ck(r["depth"] >= 3 and ev("function(m) return _isMate1 ~= nil and _C.NewGame('r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1'):Move(m) ~= nil end")(r["move"]), "a legal move from the sliced search: %r" % r)
    print("chess AI time slicing: level 8 on Kiwipete took %d frames over %.2f s, frame time 90%% under %.1f ms (max %.1f), depth %d, %s positions; "
          "3 ms budget 90%% under %.1f ms; node slices at most %d positions; 10 fps: %.1f s, 144 fps: %.1f s, both %s positions, depth %d" % (
          r["steps"], r["wall"], r["p90"], r["max"], r["depth"], "{:,}".format(int(r["nodes"])), r["p90b"], r["mostNodes"], r["w10"], r["w144"],
          "{:,}".format(int(r["n10"])), r["d10"]))

    # ------------------------------------------------------------ the frame driver
    d = ex('''
      local g = _C.NewGame()
      local calls, got, at = 0, nil, nil
      local start = _clock
      _AI.Think(g, 3, function(mv, job) calls = calls + 1; got = mv; at = _clock end)
      assert(_AI.Thinking(), "thinking")
      for i = 1, 400 do _update(1 / 30) end
      local out = { calls = calls, legal = got and g:Move(got) ~= nil, waited = at and (at - start) or -1, thinking = _AI.Thinking() }
      -- cancel: no answer
      local calls2 = 0
      _AI.Think(g, 8, function() calls2 = calls2 + 1 end)
      _update(1 / 30)
      _AI.Cancel()
      for i = 1, 200 do _update(1 / 30) end
      out.cancelled = calls2 == 0 and not _AI.Thinking()
      -- a new Think replaces the old one: only the new one answers
      local a, b = 0, 0
      _AI.Think(g, 8, function() a = a + 1 end)
      _update(1 / 30)
      _AI.Think(g, 2, function() b = b + 1 end)
      for i = 1, 400 do _update(1 / 30) end
      out.replaced = a == 0 and b == 1
      return out''')
    d = dict(d)
    ck(d["calls"] == 1 and d["legal"] and not d["thinking"], "AI.Think answers once with a legal move: %r" % d)
    ck(d["waited"] >= ev("_AI.LEVELS[3].minTime") - 1e-6, "not before the level's minimum time: %r" % d)
    ck(d["cancelled"] and d["replaced"], "Cancel and replace: %r" % d)
    print("chess AI frame driver: one answer after %.2f s, Cancel and a new Think stop the old one" % d["waited"])

    # ------------------------------------------------------------ stronger levels win
    res = []
    total = 0
    for weak, strong in ((1, 5), (2, 6)):
        for k in range(2):
            if k == 0: sc, st, ply = ev("_match")(strong, weak, 240, None); s = sc
            else: sc, st, ply = ev("_match")(weak, strong, 240, None); s = 1 - sc
            total += s
            res.append("level %d against level %d: %s (%s, %d plies)" % (strong, weak, {1: "won", 0.5: "draw", 0: "lost"}[s], st, ply))
    ck(total >= 3.5, "the higher levels should win: %s" % "; ".join(res))
    print("chess AI levels: " + "; ".join(res) + " (%.1fs)" % (time.time() - t0))
    print("chess AI section (legal moves, mates, queen safety, openings, time slicing, frame driver, levels): all checks passed")

if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    import test_harness
    check(int(sys.argv[1]) if len(sys.argv) > 1 else 1, test_harness.load_addon)
