# Chess rules (Chess.lua): perft move counts for the start position and the standard tricky positions
# (Kiwipete and positions 3 to 6 from the chess programming wiki), the hash and the evaluation sums kept
# right through make and unmake, checkmate, stalemate, threefold repetition (castling rights count),
# the fifty-move rule, dead material, castling through or out of check, en passant (pinned too),
# promotion to all four pieces, SAN (disambiguation, check, mate), SAN and FEN round trips, saves, bad FENs.
# Run on its own:  python3 tools/tests/test_chess_rules.py [seed]
import os, random, sys, time

T = "TapCatForever"

def ck(c, m):
    if not c: raise AssertionError("chess rules: " + m)

PERFT = [
    ("start", "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1", [20, 400, 8902, 197281]),
    ("Kiwipete", "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1", [48, 2039, 97862]),
    ("position 3", "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1", [14, 191, 2812, 43238]),
    ("position 4", "r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1", [6, 264, 9467]),
    ("position 4 mirrored", "r2q1rk1/pP1p2pp/Q4n2/bbp1p3/Np6/1B3NBn/pPPP1PPP/R3K2R b KQ - 0 1", [6, 264, 9467]),
    ("position 5", "rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8", [44, 1486, 62379]),
    ("position 6", "r4rk1/1pp1qppp/p1np1n2/2b1p1B1/2B1P1b1/P1NP1N2/1PP1QPPP/R4RK1 w - - 0 10", [46, 2079, 89890]),
]

def check(seed, load_addon):
    lua = load_addon()
    ev, ex = lua.eval, lua.execute
    ex("_C = %s.Chess; _AI = %s.ChessAI" % (T, T))
    newg = ev("function(f) local g, err = _C.NewGame(f); return g or err end")
    def game(fen=None, moves=()):
        g = newg(fen)
        ck(not isinstance(g, str), "game from %r: %s" % (fen, g))
        for m in moves:
            ck(move(g, m) is not None, "move %s (%s)" % (m, fen))
        return g
    def move(g, m):
        r = g.Move(g, m)
        return r[0] if isinstance(r, tuple) else r
    def status(g):
        s = g.Status(g)
        return s if isinstance(s, tuple) else (s, None)
    def legal(g):
        return sorted(r.uci for r in g.LegalMoves(g).values())
    def sans(g):
        return sorted(r.san for r in g.LegalMoves(g).values())

    # ------------------------------------------------------------ perft
    perft = ev("function(f, d) local E = _C.NewEngine(); assert(E.setFEN(f)); return E.perft(d) end")
    results = []
    t0 = time.time()
    for name, fen, counts in PERFT:
        for d, want in enumerate(counts, 1):
            got = perft(fen, d)
            ck(got == want, "perft %s depth %d: %d, wanted %d" % (name, d, got, want))
        results.append("%s %s" % (name, "/".join("{:,}".format(c) for c in counts)))
    print("chess perft (%.1fs): %s" % (time.time() - t0, "; ".join(results)))

    # ------------------------------------------------------------ keys and eval sums through make/unmake
    ok = ex('''
      local fens = { _C.START_FEN, "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",
        "r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1", "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1" }
      math.randomseed(%d)
      local E, F = _C.NewEngine(_AI.EVAL), _C.NewEngine(_AI.EVAL)
      local checked = 0
      for _, fen in ipairs(fens) do
        for game = 1, 6 do
          assert(E.setFEN(fen))
          local k0, mg0, eg0 = E.key(), E.mgeg()
          local made = 0
          for ply = 1, 80 do
            local l = E.legal()
            if #l == 0 then break end
            assert(E.make(l[math.random(#l)]))
            made = made + 1
            assert(F.setFEN(E.getFEN()))
            local a, b, c = E.mgeg()
            local x, y, z = F.mgeg()
            if F.key() ~= E.key() or a ~= x or b ~= y or c ~= z or F.pawnKey() ~= E.pawnKey() then
              error("key or sums differ after " .. ply .. " moves: " .. E.getFEN())
            end
            checked = checked + 1
          end
          for i = 1, made do E.unmake() end
          local mg1, eg1 = E.mgeg()
          assert(E.key() == k0 and mg1 == mg0 and eg1 == eg0, "unmake all: key or sums")
          assert(E.getFEN() == (function() F.setFEN(fen); return F.getFEN() end)(), "unmake all: " .. E.getFEN())
        end
      end
      return checked''' % seed)
    ck(ok and ok > 1000, "random games checked against fresh boards (%r)" % ok)
    print("chess keys: hash, pawn key and evaluation sums match a fresh board after %d random moves, and unmake puts every game back" % ok)

    # ------------------------------------------------------------ checkmate, stalemate
    g = game(None, ["f2f3", "e7e5", "g2g4", "d8h4"])
    ck(status(g) == ("checkmate", "b"), "fool's mate: %r" % (status(g),))
    ck(g.History(g)[4] == "Qh4#", "mate is written with #: %r" % g.History(g)[4])
    ck(move(g, "a2a3") is None, "no moves after the game is over")
    g = game(None, ["e4", "e5", "Bc4", "Nc6", "Qh5", "Nf6", "Qxf7#"])
    ck(status(g) == ("checkmate", "w"), "scholar's mate by SAN: %r" % (status(g),))
    g = game("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1")
    ck(status(g) == ("stalemate", None), "stalemate position")
    g = game("k7/8/8/2Q5/8/8/8/7K w - - 0 1", ["Qb6"])
    ck(status(g)[0] == "stalemate" and not g.InCheck(g), "a move into stalemate")
    g = game("6k1/5ppp/8/8/8/8/8/R5K1 w - - 99 60", ["Ra8"])
    ck(status(g) == ("checkmate", "w"), "mate on the hundredth half move is mate, not fifty moves")

    # ------------------------------------------------------------ repetition
    g = game()
    shuffle = ["g1f3", "g8f6", "f3g1", "f6g8"] * 2
    for i, m in enumerate(shuffle):
        ck(status(g)[0] == "play", "still playing before move %d" % (i + 1))
        move(g, m)
    ck(status(g)[0] == "repetition", "the start position three times: %r" % (status(g),))
    g = game(None, ["e2e4", "e7e5"])
    kings = ["e1e2", "e8e7", "e2e1", "e7e8"] * 2 + ["e1e2", "e8e7"]
    for i, m in enumerate(kings):
        move(g, m)
        if i < len(kings) - 1: ck(status(g)[0] == "play", "kings walking, ply %d: no repetition yet (castling rights differ)" % (i + 3))
    ck(status(g)[0] == "repetition", "kings walking: third time with the same rights")
    g = game("4k3/8/8/8/8/8/8/R3K3 w - - 0 1", ["Ra2", "Kd8", "Ra1", "Ke8", "Ra2", "Kd8", "Ra1"])
    ck(status(g)[0] == "play", "position after Ra1 appears twice with black to move only")
    move(g, "Ke8")
    ck(status(g)[0] == "repetition", "third time (the first came from the FEN)")
    ck(g.Undo(g) == "d8e8" and status(g)[0] == "play", "undo leaves the repetition")

    # ------------------------------------------------------------ fifty moves
    g = game("8/8/8/4k3/8/8/4K3/R7 w - - 98 80", ["Ra2"])
    ck(status(g)[0] == "play", "99 half moves: still playing")
    move(g, "Kd5")
    ck(status(g)[0] == "fifty", "100 half moves without a pawn move or capture: %r" % (status(g),))
    g = game("8/8/8/4k3/8/8/4K3/R7 w - - 98 80", ["Ra2", "Kd5"])
    ck(g.FEN(g).endswith(" 100 81"), "FEN counts the half moves and full moves: %s" % g.FEN(g))
    g = game("8/8/8/3pk3/8/8/4K2P/8 w - - 99 80", ["h3"])
    ck(status(g)[0] == "play" and g.FEN(g).split()[4] == "0", "a pawn move resets the count")

    # ------------------------------------------------------------ dead material
    for fen, want in [("8/8/4k3/8/8/4K3/8/8 w - - 0 1", "material"), ("8/8/4k3/8/8/4KB2/8/8 w - - 0 1", "material"),
                      ("8/8/4k3/8/8/4KN2/8/8 b - - 0 1", "material"), ("8/8/2b1k3/8/8/4KB2/8/8 w - - 0 1", "material"),
                      ("8/8/3bk3/8/8/4KB2/8/8 w - - 0 1", "play"), ("8/8/4k3/8/8/3NKN2/8/8 w - - 0 1", "play"),
                      ("8/8/4k3/8/8/4KP2/8/8 w - - 0 1", "play"), ("8/8/4k3/8/8/4KR2/8/8 w - - 0 1", "play"),
                      ("8/8/4kn2/8/8/4KB2/8/8 w - - 0 1", "play")]:
        ck(status(game(fen))[0] == want, "material %s: %r, wanted %s" % (fen, status(game(fen)), want))
    g = game("8/8/4k3/8/8/4K3/4r3/8 w - - 0 1", ["Kxe2"])
    ck(status(g)[0] == "material", "taking the last piece leaves dead material")

    # ------------------------------------------------------------ castling
    base = "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1"
    ck("e1g1" in legal(game(base)) and "e1c1" in legal(game(base)), "both castles")
    ck("O-O" in sans(game(base)) and "O-O-O" in sans(game(base)), "castling SAN")
    ck("e1g1" not in legal(game("r3k2r/8/8/8/8/8/8/R3K2R w Qkq - 0 1")), "no king-side right, no O-O")
    ck("e1g1" not in legal(game("r3k2r/8/8/8/8/5r2/8/R3K2R w KQkq - 0 1")), "no castling through an attacked f1")
    ck("e1g1" not in legal(game("r3k2r/8/8/8/8/6r1/8/R3K2R w KQkq - 0 1")), "no castling into an attacked g1")
    ck("e1g1" not in legal(game("r3k2r/8/8/8/8/4r3/8/R3K2R w KQkq - 0 1")), "no castling out of check")
    ck("e1c1" in legal(game("r3k2r/8/8/8/8/1r6/8/R3K2R w KQkq - 0 1")), "queen side: b1 may be attacked")
    ck("e1c1" not in legal(game("r3k2r/8/8/8/8/8/8/RN2K2R w KQkq - 0 1")), "no castling with a piece in the way (b1)")
    ck("e1c1" not in legal(game("r3k2r/8/8/8/8/3r4/8/R3K2R w KQkq - 0 1")), "no castling through an attacked d1")
    g = game(base, ["e1g1"])
    ck(g.PieceAt(g, "f1") == "wR" and g.PieceAt(g, "g1") == "wK" and g.PieceAt(g, "h1") is None, "O-O moves the rook")
    ck(g.FEN(g).split()[2] == "kq", "castling takes white's rights: %s" % g.FEN(g))
    g = game(base, ["a1a8"])
    ck(g.FEN(g).split()[2] == "Kk", "a rook taking a rook takes both queen-side rights: %s" % g.FEN(g))
    g = game(base, ["h1h2", "h8h7", "h2h1", "h7h8"])
    ck(g.FEN(g).split()[2] == "Qq" and "e1g1" not in legal(g), "a rook that moved and came back can't castle")
    ck(g.Undo(g) and g.Undo(g) and g.Undo(g) and g.Undo(g) and "e1g1" in legal(g), "undo gives the rights back")
    g = game("r3k2r/8/8/8/8/8/8/R3K2R b KQkq - 0 1", ["e8c8"])
    ck(g.PieceAt(g, "d8") == "bR" and g.History(g)[0 + 1] == "O-O-O", "black O-O-O")

    # ------------------------------------------------------------ en passant
    g = game("4k3/8/8/8/1p6/8/P7/4K3 w - - 0 1", ["a2a4"])
    ck(g.FEN(g).split()[3] == "a3", "the en passant square is kept when a pawn can take: %s" % g.FEN(g))
    ck("b4a3" in legal(g), "en passant is legal")
    r = move(g, "bxa3")
    ck(r and r.san == "bxa3" and g.PieceAt(g, "a4") is None and g.PieceAt(g, "a3") == "bP", "en passant takes the pawn")
    g = game("4k3/8/8/8/1p6/8/P7/4K3 w - - 0 1", ["a2a4", "e8d8", "e1d1"])
    ck("b4a3" not in legal(g), "en passant only right away")
    g = game("4k3/8/8/8/8/8/P7/4K3 w - - 0 1", ["a2a4"])
    ck(g.FEN(g).split()[3] == "-", "no en passant square when no pawn can take")
    g = game("8/8/8/KPp4r/8/8/8/7k w - c6 0 1")
    ck("b5c6" not in legal(g), "en passant that opens the king's rank is illegal")
    g = game("8/8/8/1Pp5/8/8/8/K6k w - c6 0 1")
    ck("b5c6" in legal(g) and g.FEN(g).split()[3] == "c6", "en passant from a FEN")

    # ------------------------------------------------------------ promotion
    g = game("1n6/P7/8/8/8/7k/8/7K w - - 0 1")
    mv = legal(g)
    for p in "qrbn":
        ck("a7a8" + p in mv and "a7b8" + p in mv, "promotion to %s (push and capture)" % p)
    s = sans(g)
    ck("a8=Q" in s and "axb8=N" in s and "a8=R" in s and "a8=B" in s, "promotion SAN: %r" % s)
    g = game("1n6/P7/8/8/8/7k/8/7K w - - 0 1", ["a7a8n"])
    ck(g.PieceAt(g, "a8") == "wN", "under-promotion to a knight")
    g = game("7k/P7/8/8/8/8/8/K7 w - - 0 1", ["a8"])
    ck(g.PieceAt(g, "a8") == "wQ" and g.History(g)[1] == "a8=Q+", "a bare push to the last rank becomes a queen, with check: %r" % g.History(g)[1])
    g = game("7k/P7/8/8/8/8/8/K7 w - - 0 1", ["a7a8"])
    ck(g.PieceAt(g, "a8") == "wQ", "UCI without a letter promotes to a queen")
    g = game("1n6/P7/8/8/8/7k/8/7K w - - 0 1")
    ck(g.IsPromotion(g, "a7", "b8") and g.IsPromotion(g, "a7", "a8") and not g.IsPromotion(g, "h1", "g1"), "IsPromotion")

    # ------------------------------------------------------------ SAN
    s = sans(game("4k3/8/8/8/8/5N2/8/1N2K3 w - - 0 1"))
    ck("Nbd2" in s and "Nfd2" in s and "Nh4" in s, "file disambiguation: %r" % s)
    s = sans(game("4k3/8/8/R7/8/8/8/R3K3 w - - 0 1"))
    ck("R1a3" in s and "R5a3" in s and "Rb1" in s, "rank disambiguation: %r" % s)
    s = sans(game("7k/8/8/8/Q1Q5/8/Q7/4K3 w - - 0 1"))
    ck("Qa4b3" in s and "Qcb3" in s and "Q2b3" in s, "file and rank: %r" % s)
    g = game("4k3/8/8/8/8/8/8/R3K3 w - - 0 1", ["Ra8+"])
    ck(g.History(g)[1] == "Ra8+", "check sign")
    g = game("r3k3/8/8/8/8/8/8/R3K3 w - - 0 1", ["Rxa8+"])
    ck(g.History(g)[1] == "Rxa8+", "capture with check")
    for alias in ("0-0", "O-O", "e1g1", "O-O+"):
        g = game(base)
        r = move(g, alias)
        ck(r and r.uci == "e1g1" and r.castle, "castling as %s" % alias)
    g = game()
    ck(move(g, "e5") is None and move(g, "Ke2") is None and move(g, "e2e5") is None and move(g, "zz") is None, "illegal moves refused")
    ck(move(g, "Nf3") and move(g, "e7e5") and g.MoveText(g) == "1. Nf3 e5", "move text: %r" % g.MoveText(g))
    g = game("4k3/8/8/8/8/8/8/R3K3 b - - 0 12", ["Kd7", "Ra7+"])
    ck(g.MoveText(g) == "12... Kd7 13. Ra7+", "move text from a black start: %r" % g.MoveText(g))

    # ------------------------------------------------------------ SAN and FEN round trips, saves
    n = ex('''
      math.randomseed(%d)
      local count = 0
      for game = 1, 8 do
        local g = _C.NewGame()
        local list = {}
        while not g:IsOver() and g:Ply() < 160 do
          local l = g:LegalMoves()
          local pick = l[math.random(#l)]
          -- every legal move's SAN finds that move again
          local nums = g:legalNums()
          for _, r in ipairs(l) do
            assert(_C.ParseMove(g.E, r.san, nums) == r.m, "SAN round trip " .. r.san .. " in " .. g:FEN())
            assert(_C.ParseMove(g.E, r.uci, nums) == r.m, "UCI round trip " .. r.uci .. " in " .. g:FEN())
            count = count + 1
          end
          assert(g:Move(pick.uci))
          local fen = g:FEN()
          local h = assert(_C.NewGame(fen))
          assert(h:FEN() == fen, "FEN round trip " .. fen)
        end
        local saved = g:Save()
        local h = assert(_C.LoadGame(saved))
        assert(h:FEN() == g:FEN() and h:MoveText() == g:MoveText() and h:Status() == g:Status(), "save and load")
        local h2 = assert(_C.LoadGame({ fen = saved.fen, moves = g:History() }))
        assert(h2:FEN() == g:FEN(), "load from SAN")
      end
      return count''' % (seed + 1))
    ck(n > 2000, "SAN round trips: %r" % n)
    for _, fen, _c in PERFT:
        g = game(fen)
        ck(g.FEN(g) == fen, "FEN round trip %s -> %s" % (fen, g.FEN(g)))
    ck(ev('_C.ToUCI(_C.Encode(_C.NAMESQ.e7, _C.NAMESQ.e8, 5))') == "e7e8q", "UCI encoding")
    ck(ev('_C.ValidUCI("e7e8q")') and not ev('_C.ValidUCI("e7e9")') and not ev('_C.ValidUCI("e7e8k")'), "ValidUCI")
    ck(ev('(_C.LoadGame({ moves = "e2e4 e7e5 e1e3" }))') is None, "a save with an illegal move doesn't load")

    # ------------------------------------------------------------ bad FENs
    for bad in ["", "hello", "8/8/8 w - - 0 1", "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR x KQkq - 0 1",
                "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBN w KQkq - 0 1", "4k3/8/8/8/8/8/8/4KK2 w - - 0 1",
                "4k3/8/8/8/8/8/8/8 w - - 0 1", "P3k3/8/8/8/8/8/8/4K3 w - - 0 1", "4k3/8/8/8/8/8/8/4K2r b - - 0 1",
                "4k3/9/8/8/8/8/8/4K3 w - - 0 1", "4k3/8/8/8/8/8/8/4K3 w - z9 0 1", "4k3/8/8/8/8/8/8/4K3/8 w - - 0 1"]:
        ck(ev("function(f) return (_C.NewGame(f)) end")(bad) is None, "bad FEN refused: %r" % bad)
    g = game("4k3/8/8/8/8/8/8/R3K3 w KQkq - 0 1")
    ck(g.FEN(g).split()[2] == "Q", "castling rights only where king and rook stand: %s" % g.FEN(g))

    # ------------------------------------------------------------ (review) moves played, en passant under a pin, who can still mate
    ck(ev('(function() local g = _C.NewGame(); for _, u in ipairs({"f2f3","e7e5","g2g4","d8h4"}) do g:Move(u) end; return g:MovesPlayed() end)()') == 2,
       "Fool's mate is a win as Black in 2 moves")
    ck(ev('(function() local g = _C.NewGame(); for _, u in ipairs({"e2e4","e7e5","f1c4","b8c6","d1h5","g8f6","h5f7"}) do g:Move(u) end; return g:MovesPlayed() end)()') == 4,
       "Scholar's mate is a win as White in 4 moves")
    # the black e4 pawn is pinned to its king by the rook on e1: after d2d4 it can't take, so no en passant square
    fen = ev('(function() local g = _C.NewGame("4k3/8/8/8/4p3/8/3P4/4RK2 w - - 0 1"); g:Move("d2d4"); return g:FEN() end)()')
    ck(fen.split()[3] == "-", "a pinned pawn can't take en passant: no square in the FEN (%s)" % fen)
    fen = ev('(function() local g = _C.NewGame("4k3/8/8/8/4p3/8/3P4/5K2 w - - 0 1"); g:Move("d2d4"); return g:FEN() end)()')
    ck(fen.split()[3] == "d3", "a free pawn can: d3 kept (%s)" % fen)
    ck(ev('_C.NewGame("8/8/8/K1pP3r/8/8/8/7k w - c6 0 1"):FEN()').split()[3] == "-", "a FEN's en passant square under a horizontal pin is dropped")
    # the same position with and without an en passant square nobody can use counts as the same (threefold repetition)
    rep = ev('''(function()
      local g = _C.NewGame("n3k3/8/8/8/4p3/8/3P4/4RK2 w - - 0 1")
      for _, u in ipairs({ "d2d4", "a8b6", "e1e2", "b6a8", "e2e1", "a8b6", "e1e2", "b6a8", "e2e1" }) do assert(g:Move(u), u) end
      return (g:Status())
    end)()''')
    ck(rep == "repetition", "a repetition isn't held back by an en passant square nobody can use: %s" % rep)
    for fen, color, want in [("8/8/8/8/8/8/8/K1k5 w - - 0 1", "w", False), ("k7/8/8/8/8/8/8/KQ6 w - - 0 1", "w", True),
                             ("8/8/8/8/8/8/8/KNk5 w - - 0 1", "w", False), ("8/8/8/8/8/8/p7/KNk5 w - - 0 1", "w", True),
                             ("8/8/8/8/8/8/8/KBk5 w - - 0 1", "w", False), ("8/8/8/8/8/8/8/KBkb4 w - - 0 1", "w", False),
                             ("8/8/8/8/8/8/8/KBk1b3 w - - 0 1", "w", True), ("8/8/8/8/8/8/8/KNNk4 w - - 0 1", "w", True),
                             ("k7/8/8/8/8/8/8/KQ6 w - - 0 1", "b", False)]:
        ck(ev('function(f, c) return _C.NewGame(f):CanMate(c) end')(fen, color) == want, "CanMate %s %s: %s" % (fen, color, want))
    print("chess rules section (perft, keys, mate, stalemate, repetition, fifty moves, material, castling, en passant, promotion, SAN, FEN, saves): all checks passed")

if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    import test_harness
    check(int(sys.argv[1]) if len(sys.argv) > 1 else 1, test_harness.load_addon)
