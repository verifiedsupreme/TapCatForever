# Chess: the engine and the computer opponent

Chess.lua (rules) and ChessAI.lua (the computer) are pure Lua with no UI. The view (UI_Chess.lua,
TCF.UI.ChessView) and the rating code sit on top of the API below.

## API for the UI and the rating code

Rules (Chess.lua, `TCF.Chess`):

- `Chess.NewGame(fen)` a game from a FEN (the normal start when nil). Returns `nil, reason` for a bad FEN.
- `Chess.LoadGame(save)` a game from `{ fen = start FEN, moves = "e2e4 e7e5 ..." }` (UCI or SAN, a
  string or a list). Returns `nil, reason` if a move isn't legal, so a broken save or message can't
  load a wrong game.
- `game:Move(str)` plays a move given as UCI (`"e2e4"`, `"e7e8n"`) or SAN (`"Nf3"`, `"O-O"`, `"0-0"`,
  `"exd8=Q"`, `"e8Q"`). A pawn pushed to the last rank with no piece named becomes a queen. Returns the
  move record or `nil, reason` (not legal, or the game is over).
- Move records: `{ uci, san, from, to, promo, piece, color, capture, castle }` (`from`, `to` like
  `"e2"`, `promo` one of `"q" "r" "b" "n"`, `piece` one of `P N B R Q K`, `color` `"w"` or `"b"`).
- `game:LegalMoves()` every legal move as a record. `game:LegalFrom("e2")` the moves of one piece
  (quick, no SAN; for highlighting targets). `game:IsPromotion(from, to)` ask which piece?
- `game:Undo()` takes the last move back (returns its UCI).
- `game:Status()` `"play"` or how it ended: `"checkmate"` (second value: the winner `"w"`/`"b"`),
  `"stalemate"`, `"repetition"`, `"fifty"`, `"material"`. `game:IsOver()`.
- `game:Turn()` `"w"`/`"b"`, `game:InCheck()`, `game:KingSquare(color)`, `game:PieceAt("e4")`
  (`"wK"`, `"bP"`, ... or nil), `game:LastMove()`, `game:Ply()`, `game:MoveNumber()`.
- `game:History()` SAN list, `game:Moves()` UCI list, `game:MoveText()` `"1. e4 e5 2. Nf3"`,
  `game:FEN()`, `game:StartFEN()`, `game:Save()`, `game:Captured()` (`{ w = {"p", ...}, b = {...} }`).
- Messages: send moves as UCI (4 or 5 letters, from-to-promo). `Chess.ValidUCI(s)` checks the shape
  before anything else looks at it; `game:Move` checks that it is legal.
- `Chess.TEST_POSITIONS` named FENs for TestTools ("load a test position").

The computer (ChessAI.lua, `TCF.ChessAI`):

- `AI.LEVELS[1..8]` `{ name, rating, depth, time, noise, blunder, minTime }`. `rating` is the nominal
  rating of the level for the rating system (see the table below). `AI.Level(n)` clamps n to 1..8.
- `AI.Think(game, level, onDone, opts)` the easy way: thinks from a hidden frame's OnUpdate and calls
  `onDone(uci, job)` once, not before the level's `minTime` (so easy levels don't answer instantly).
  `AI.Cancel()` stops it (onDone is not called); a new `AI.Think` replaces the old one.
  `AI.Thinking()` is it thinking?
- `AI.Start(game, level, opts)` returns a job; call `job:Step()` once per frame (returns
  `done, uci`). `job.move` (nil only when there is no legal move), `job.info` (`depth`, `score`,
  `nodes`, `time`, `book`, `blunder`), `job:Cancel()`. `game` can be a Chess game or
  `{ fen = start FEN, moves = {...} }`, so the computer sees the whole game (it avoids or aims for
  repetitions knowing the history).
- `AI.NewSearcher()` a separate searcher (its own hash table) for computer against computer; pass it
  as `opts.searcher`. Otherwise one shared searcher is used, and starting a job cancels the one before.
- `opts`: `budgetMs` (8), `nodeSlice` (500), `time` and `depth` (override the level), `random(n)`,
  `cpuClock`, `wallClock`, `noBook`.
- `AI.Run(job)` runs a job to the end without giving the frame back: tools and tests only.

## Board

- 10x12 mailbox: squares 0..119, a1 = 21, h1 = 28, a8 = 91, h8 = 98. The two rows above and below
  and the columns either side hold `OFF` (7), so knight jumps and slides stop without bounds checks.
- Pieces 1..6 (pawn, knight, bishop, rook, queen, king), white positive, black negative, 0 empty.
- A move is one number: `from + 128 * to + 16384 * promo` (promo 2..5). Castling is the king moving
  two squares, en passant a pawn moving onto the en passant square, so no flags are needed.
- Make/unmake keep everything on stacks indexed by the move count (moved piece, captured piece and
  square, en passant, castling rights, half-move clock, hash key, evaluation sums), so unmake just copies
  back. The search makes no tables per node: moves go into one shared array, each ply after the last.
- Castling rights are a number 0..15; a table `CRU[rights * 120 + square]` gives the rights left after a
  move touches a square (WoW's plain Lua has `bit`, but the test Lua doesn't, and this is as quick).
- Hash keys are additive: the sum of one random 40-bit number per (piece, square), castling rights, en
  passant file and side to move. Sums stay under 2^53, so they are exact doubles; no XOR needed. A
  second key covers the pawns alone (the pawn table). The keys and the evaluation sums are checked
  against a fresh board after every move of random games in the tests.
- Legal moves: pseudo-legal moves are made, and a move that leaves the mover's king attacked is taken
  back. Castling checks the rights, that king and rook stand on their squares, empty squares between,
  and that the king isn't in check and doesn't pass or land on an attacked square.
- En passant: the square is only kept (in the key and in FEN) when an enemy pawn stands next to the pawn
  that moved two squares, so threefold repetition doesn't miss a repeat because of a capture nobody can
  make. A pinned en passant is caught by the legality check.

## Rules and endings

- Status order: no legal move (checkmate or stalemate) first, then dead material, the fifty-move rule
  (100 half moves) and threefold repetition. A mate on the hundredth half move is a mate.
- Threefold repetition and the fifty-move rule end the game at once (no claim needed: there is
  nobody to claim for in a casual game). Positions count as the same with the same side to move,
  castling rights and en passant chance.
- Dead material: no pawns, rooks or queens, and either at most one minor piece on the board, or only
  bishops that all stand on one colour. King and two knights against a king is not a draw by itself.
- SAN: piece letter, file or rank or both when two pieces of a kind can reach the square, `x`, `=Q`,
  `+` and `#`. The parser accepts SAN with or without `+`/`#`, `0-0` for `O-O`, `e8Q` for `e8=Q`, and
  UCI.

## Search

- Iterative deepening from depth 1 to the level's depth, stopping at its think time. The first depth
  always finishes (it takes a few milliseconds), so there is always a move. A depth that stops part way
  still counts if the previous best move was searched again and another move beat it.
- Alpha-beta, principal variation search (null windows after the first move), a check extension,
  null move pruning (reduction 2, not in check, not with only pawns), late move reductions for quiet
  moves late in the list (1 ply, 2 for very late moves at depth 5 and more).
- Move order: hash move, captures by most valuable victim then cheapest attacker, promotions, two
  killer moves per ply, history scores.
- Hash table: 16,384 entries in five arrays (about 1.3 MB, made once). Mate scores are stored relative
  to the node. A new level starts a new table generation (old entries are ignored, nothing is cleared).
- Quiescence: captures, en passant and queen promotions, with stand pat and delta pruning.
- Draws in the search: a position seen before since the last capture or pawn move scores 0, as does
  the fifty-move rule.

## Evaluation

- Material (100, 320, 330, 500, 900) and piece-square tables (the "simplified evaluation function"
  tables), a middle game and an end game set (king to the centre, pawns worth more as they advance), blended
  by the pieces left (knight and bishop 1, rook 2, queen 4, out of 24). The engine keeps both sums up to
  date as it moves.
- Pawn structure from a pawn table (4,096 entries keyed by the pawn key): doubled (-12 / -20),
  isolated (-12 / -15), passed pawns by rank (up to +60 / +120).
- Pawns in front of a king on its first two ranks, the bishop pair (+30), 10 for the side to move.
- Endings: a lone king is driven to the edge and the stronger king brought close (so the strong levels
  mate with queen or rook); without pawns a minor piece up is scored as nearly a draw, and with at most a
  minor piece each it is a draw.

## Never freezing the game

- The whole think runs in a coroutine. Every 32 positions the search checks the clock: after
  `AI.BUDGET_MS` (8 ms, `debugprofilestop`) it yields and the next frame's `Step` resumes it. Without
  `debugprofilestop` it yields every `AI.NODE_SLICE` (500) positions instead.
- The think time is counted in positions searched, `AI.NODES_PER_SECOND` (52,000) for each second of
  a level's think time: what the calibration games gave (60 frames a second, 8 ms each, about 53,000
  positions a second in the test Lua). The search checks it every 32 positions, so the same position
  gets the same search at any frame rate and on any computer; a slow computer only waits longer.
- Below 20 frames a second a frame gets a bigger slice (a quarter of the time between frames, at most
  `AI.MAX_BUDGET_MS`, 20 ms), so the wait stays short. `AI.WALL_CAP` (6) times the think time on the
  clock is a last stop for a very slow computer.
- `opts.fresh` starts a think with an empty hash table; with the same random numbers (`opts.random`) the
  same position then gives the same move. Rated games against the computer use it (ChessPlay.lua), so
  a /reload while the computer thinks can't reroll its move.
- Nothing in the search calls `pcall`, `table.sort` with a yield or other C functions that would stop a
  yield (Lua 5.1 can't yield across them). The root sorts its moves between depths, without yields.
- An error inside the coroutine ends the job with the first legal move, so a game never gets stuck.
- Measured in the tests (level 8, the Kiwipete position): 90% of frames under about 9 ms, none over 12 ms
  of Lua time with the 8 ms budget; 3 seconds of think time (156,000 positions) is about 190 frames at
  60 fps, and the same positions, depth and move at 10 and at 144 fps.

## Levels

| Level | Name | Rating | Measured (fit, one standard error) | Depth | Think time | Noise | Blunder |
|---|---|---|---|---|---|---|---|
| 1 | Kitten | 400 | 400 +- 136 | 1, no quiescence | 0.5 s | 300 | 20% |
| 2 | Curious cat | 650 | 640 +- 108 | 1 | 0.5 s | 150 | 8% |
| 3 | House cat | 975 | 965 +- 102 | 2 | 0.8 s | 70 | 3% |
| 4 | Alley cat | 1,300 | 1,295 +- 85 | 3 | 1.0 s | 35 | 1% |
| 5 | Barn cat | 1,575 | 1,571 +- 81 | 4 | 1.0 s | 10 | 0 |
| 6 | Lynx | 1,875 | 1,882 +- 96 | 6 | 1.0 s | 0 | 0 |
| 7 | Panther | 2,025 | 2,016 +- 70 | as deep as time allows | 2.0 s | 0 | 0 |
| 8 | Sabertooth | 2,075 | 2,081 +- 74 | as deep as time allows | 3.0 s | 0 | 0 |

The low levels finish their depth in a few milliseconds; they still wait `minTime` (0.6 to 0.8 s)
before the UI plays the move, so they don't answer instantly. Depth reached (measured, 60 fps, five
positions: the start, an Italian opening, a quiet middle game, Kiwipete, a rook ending): level 6
5 to 6 (its 1 second stops it before depth 6 in busy positions), level 7 and level 8 both 8, 6, 5,
5, 9. The extra second of level 8 often doesn't finish one more depth, which is why levels 7 and 8
are close (a depth that stops part way only counts when it found a better move).

- depth: the deepest search (64: as deep as the think time allows). noise: the move is picked at random
  among the moves at most this many centipawns worse than the best one (needs exact scores for every root
  move, so these levels search the root with full windows). blunder: the chance of a random legal move.
  Level 1 also skips the quiescence search, so it often doesn't see that a piece can be taken back.
- Every level plays from the small opening book for the first moves after the normal start, so games
  differ (8 first moves weighted towards 1. e4 and 1. d4, and a few common replies).
- The think time is counted in positions (see above), so the levels play at their rating at any frame
  rate and on any computer. (Before 1.10.0 it ran on the clock: at 10 frames a second level 8 searched
  a tenth of the positions it does at 144.)

## How the ratings were measured

124 games in the test Lua (lupa, Lua 5.1), each level with its own searcher, on a simulated 60 fps
clock: every frame the job gets its 8 ms of processor time (os.clock), then the clock moves on one
frame, so a level thinks exactly as it would in the game, whatever else the computer is doing.

- Opponents: the levels against each other (neighbours and two apart), and Stockfish 16 with
  `UCI_LimitStrength` at `UCI_Elo` 1320 (its lowest), 1500, 1700, 1900, 2100 and 2300, 200 ms a move,
  one thread. Colours alternate; every game starts from the normal position (the levels' opening book
  and Stockfish's own weakening make the games differ).
- Adjudication: a full strength Stockfish (depth 9) looks at every position from move 10; a side 7
  pawns or more ahead for 6 plies in a row wins. Otherwise the game ends by the rules, or as a draw
  after 240 plies. 111 games were adjudicated, 9 checkmates, 4 draws by the rules.
- Fit: a logistic (Elo) model by maximum likelihood with the Stockfish players fixed at their
  `UCI_Elo`, one virtual draw added to every pairing so a clean sweep stays finite; the standard error
  comes from the Fisher information. The tools are in `tools/chess/` (`match.py` plays games, needs Stockfish and lupa; `fit.py` fits), and every game with its moves is in `notes/chess/calibration_games.jsonl`.
- Results (score of the first named, out of the games): L1-L2 1/8, L2-L3 0/8, L3-L4 0/8, L4-L5
  1.5/8, L5-L6 0/6, L6-L7 2/5, L7-L8 3.5/7, L1-L3 0/4, L2-L4 0/4, L3-L5 0/4; Stockfish 1320 against
  L3 4/4, L4 4/6, L5 0/6, L6 0/2; Stockfish 1500 against L5 1/4, L6 1/4, L7 0/1, L8 1/6; Stockfish 1700
  against L6 0/2, L7 0/3, L8 0/6; Stockfish 1900 against L7 1/6, L8 1/4; Stockfish 2100 against L7
  2/2, L8 0/4; Stockfish 2300 against L8 2/2.
- The nominal ratings are the fit rounded to 25.

How far to trust them:

- The scale is Stockfish's `UCI_Elo`, which is tied to engine rating lists (CCRL 40/4), not to
  human ratings. Stockfish calibrated it at longer time controls; at 200 ms a move its weakened play is
  probably a little weaker than the number says, so levels 5 to 8 may be rated somewhat high against
  human players. Below 1320 the ratings hang on the games between the levels only.
- Each rating is good to about 70 to 140 points. Levels 7 and 8 are within their errors of each
  other (level 8 thinks 3 s, level 7 2 s; more time is worth something but not much at these depths);
  every other step is clear.
- The ratings hold at any frame rate and on any computer: the think is counted in positions, the same
  number the calibration games searched.
