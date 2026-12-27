# Chess: the games, the board, the ratings (1.10.0)

The rules are Chess.lua and the computer is ChessAI.lua (see engine.md). This patch adds:

- ChessPlay.lua: games against the computer and against players, ratings, stats, achievements, the title,
  the realm board numbers and the test boosts.
- UI_Chess.lua: the board, `TCF.UI.ChessView(parent)`.
- The Casino's fifth game button, "Chess" (UI_Casino.lua).
- `/tcf chess` and `TCF:OpenChess()`.
- An L3 block on the realm leaderboard (Leaderboard.lua).

## Player line for the patch notes

Chess is here. Play the computer at eight levels, from Kitten to Sabertooth, or challenge a friend
in your group (or anyone by name) to an untimed, 15-minute or 5-minute game. Your Chess rating and
your Vs computer rating show on a realm rating board, which also ranks wins against each computer
level. Open it from the Casino or with /tcf chess.

## Where it lives: moving chess to Party Games

The whole view is one call, so the board itself moves with one line in the Party Games builder:

    local chess = TCF.UI.ChessView(chessBox)   -- chessBox: 870 x 456 (full) or 870 x 680 (compact)

Nothing in ChessPlay.lua or UI_Chess.lua depends on the Casino. The full move, at the merge with
feat/party-games:

1. In the Party Games builder, make `chessBox` (870 x 456, or 870 x 680 in the compact window), call
   the line above, keep the view (`pg.chess = chess`), call `chess:SetLayout(mode)` when the window
   changes size and `chess:Refresh()` when the tab or the chess view shows. Give Party Games a
   "Chess" button next to Death roll and Rock paper scissors.
2. In the Party Games tab's height, treat chess as a tall view in the compact window (what the
   Casino's `TALL` table does now: 778 high there, the box 680).
3. In UI_Casino.lua take chess out again: the `{ "chess", "Chess", 50 }` entry in `VIEWS`, `chessBox`
   and `cv.chessBox`, the `TCF.UI.ChessView` block, `chess = true` in `TALL`, the `chessBox:SetHeight`
   and `SetLayout` lines in the placing code, `chess = chessBox` in `boxes`, the chess branch of
   `cv:Refresh` (the two rating lines) and the chess branch of the stats tooltip. A saved
   `casino.view == "chess"` then falls back to Slots by itself.
4. The Casino's game button row conflicts with feat/party-games (both change `VIEWS` and the button
   widths): keep that branch's row and drop the chess entry. The widths here (48, 71, 78, 71, 50 on a
   3 px gap) were only to fit five buttons.
5. Change `TCF:OpenChess()` (ChessPlay.lua, "opening the board") to select the Party Games tab and
   its chess view instead of `win.TAB_CASINO` and `casinoView:SetView("chess")`.
6. tools/tests/test_casino_layout.py checks five Casino game buttons; it goes back to four (or
   whatever feat/party-games has), and test_chess_ui.py opens the board through `TCF:OpenChess()`,
   so it follows step 5.

## Saves: one rating per account

`TapCatForeverDB.chess` is not in `TCF.PER_CHARACTER`, so it is the account's. One player has one
Chess rating and one Vs computer rating whichever character they play. A rating per character would
let a player farm a fresh 1,200 on an alt.

- A game against a player is saved with its character (`net.char`) and only resumes on that
  character. While it runs the account has a game going: the other characters can't challenge or
  accept anyone (a challenge to them hears "busy"), and the chess view tells them where the game is
  ("Your game with Alice is on Bob. Finish it there, or resign it here.") with a "Resign it" button
  (`TCF:ChessResignElsewhere()`: a loss from the saved ratings, the same change the other player
  sees when they claim the game). One rating, one game.
- PLAYER_LOGOUT saves the game once more, so the time away is counted from when you left.
- The realm board numbers go out only from the character that finished the last rated game
  (`chess.who`), and the chess boards leave out the account's other characters (`ownAccount`), the
  same way Solitaire does.

## Ratings

- Elo starting at 1,200. K is 40 for the first 20 games, then 20.
- A change is `floor(K * (S - E) + 0.5)`. As in FIDE's rules a rating gap counts as at most 400
  points in E, so a made-up high rating can't hand out more than K x 0.91 a win.
- Under 20 games the rating shows a "?".
- Against a player, both addons swap ratings and game counts in the challenge and the answer, and
  each works out both changes from the same numbers, so both screens show the same changes. When
  both players have the same K, the changes are equal and opposite.
- Rated games against the computer move the Vs computer rating against the level's rating
  (AI.LEVELS: Kitten 400 up to Sabertooth 2,075). Unrated games have Undo and Hint. Rated games have
  neither, and New game is locked once 2 moves are played.
- Every game against a player is rated, except an abort (fewer than 2 moves).
- Stats for each kind: wins, losses, draws, best, streak and best streak. For each level: wins,
  losses, draws, clean wins (no Undo or Hint) and the fewest moves in a clean win.

## Achievements and title

| Name | Coins | How |
|---|---|---|
| Your Move | 25 | Win against the computer |
| Sabertooth Tamer | 200 | Beat level 8 without Undo or Hint |
| Rising Star | 100 | Reach a 1,500 Chess rating |
| Grandmaster Cat | 250 | Reach a 1,800 Chess rating, plus the title "Grandmaster Cat" (Titles group "Chess") |

Test-boosted ratings (the `boost` flag) never earn the title and never go on the board.

## Protocol

Prefix `TapCatFvr`, version 1. Messages go on the group channel when the opponent is in your group,
otherwise as a WHISPER. Every field is checked: numbers are digits only, in their range (a clock 0 to
36,000 tenths, a ply 0 to 600), so "nan", "inf" or "1e999" never get in.

- `C1;v;id;target;tc;col;r;n` challenge (tc 0, 15 or 5; col w, b or r).
- `C2;v;id;ans;col;r;n` answer: y (col is the challenger's colour), n (declined), b (busy) or
  f (not taking challenges). A y is sent again every 8 s until the challenger is heard from (the
  challenger answers its arrival with a C5); a y that comes after the challenge ran out gets an x.
- `C3;v;id;ply;uci;hash;clk` a move. ply is the number of moves after it. hash is 8 hex digits of
  FNV-1a over the FEN after the move. clk is the mover's clock in tenths.
- `C4;v;id;kind;ply[;of]` one of:
  - r: resign
  - d / n / a: draw offered / declined / agreed
  - w: win claimed
  - x: aborted
  - t: out of time
  - o: no such game
  - k: acknowledged
- `C5;v;id;ply;hash;cw;cb` where I am. Sent as the answer to every move, and every 60 s: by the
  player to move always (they are thinking, not gone, for up to 11 minutes without a word back), by
  the player waiting while they hear the other.
- `C6;v;id;part;of;ply;moves` my whole move list, in parts of up to 36 UCI moves.

What the other side says is checked against what this side knows:

- A claimed win (w) counts only when it is our move and our side agrees: our clock ran out, we were
  away or out of touch for about 5 minutes on this move (the longest silence in the move, or the time
  away across a /reload), or (untimed) we took about 10 minutes over it. Otherwise it is answered with
  C5 and the game goes on.
- An abort (x) counts only before move 2. "No such game" (o) aborts only before move 2; later it is a
  resync (our list goes to them) and the game can still be claimed if they never move.
- A draw agreed (a) counts only while our offer stands. An offer stands until the other player moves
  or says no; the offerer's own move doesn't take it back (as in FIDE's rules). So a yes and a move
  that cross still give a draw on both screens.
- A move list (C6) is taken only when it is ours plus one move of theirs (the move we missed). Our own
  moves are never changed by the other side and a move both have is never taken back. Two lists that
  can't agree stop answering each other after a few tries.
- Their clock: a move's clk can't be more than our count of their clock plus 3 s (the time a message
  takes), and a C5 never puts it up.
- Running out of time against a side that can't checkmate by any series of moves (a lone king, a
  knight, or bishops on one colour against a bare king) is a draw (`Game:CanMate`), on both screens.
- A game that reaches 600 moves (300 each) is a draw on both screens, so a move list always fits the
  sync.

Claims and endings:

- A player not heard from for 5 minutes on their move can be claimed (a loss, or an abort before
  move 2). In an untimed game a player who takes 10 minutes over one move can be claimed even while
  their addon keeps talking, so a game can't be held up by a player who just leaves it open.
- In a timed game each addon keeps its own player's clock and calls its own flag; 15 s past zero with
  no word, the other side can claim it.
- Unanswered moves and endings are sent again every 8 s.
- After a /reload the saved game comes back and sends C6 and C5 until the other side answers. A
  player who finished the game answers a late message: a game the board ended (checkmate, stalemate,
  repetition, fifty moves, material, move limit) sends its moves (kept in `chess.ended[id].m`), so the
  late board finds the same ending; anything else sends the ending it told (`tell`).
- Bad messages are dropped without an error. Older clients ignore "C" messages, so a challenge to
  one runs out after 60 s.

Who may challenge you (New game, Player: "Challenges from"): Everyone, Friends and guild (your group,
friends and guild), or Nobody. A player on your ignore list never can, and gets no answer. From
anyone outside your group, friends and guild one challenge pops up a minute at most (others hear
busy). A player you say no to (or leave to run out) is muted for 20 s (120 s), and for 10 minutes if
it happens again within 10 minutes.

## Realm board (Leaderboard.lua L3)

    L3;<Name-Realm>;<time>;<pr>.<pn>.<pb>;<cr>.<cn>;<w1..w8>;<f1..f8>

- The fields are: Chess rating, games and best; Vs computer rating and games; clean wins per level;
  fewest moves per level.
- It goes out after the player's L2: our own only when the chess numbers changed (or an hour went
  by), another player's only while it is less than 3 days old. It never adds a player, and the newest
  one wins.
- An L1, its L2 and its L3 are three messages, so the send budget is 40 messages in 10 minutes (it
  was 30) and a reader takes up to 60 from one sender in 10 minutes (it was 40).
- Old clients read only L1 and L2, so they skip it.
- Bounds (ChessPlay `CP.BoardOK`): a rating within 40 per game of 1,200, a best no lower than the
  rating, and whole, bounded counts.
- The boards are: Chess rating, Vs computer rating, and one per level (clean wins, ties broken by
  fewest moves). Each shows the top 10, your own row with its rank, and the number of players heard
  from.

## What is self-reported (by design)

There is no server, so a player's rating in a challenge and on the realm board is what their addon
says. The checks keep it plausible (a rating at most 40 a game from 1,200, a best no lower than the
rating) and the 400-point cap limits what a made-up rating is worth, but a player who sets up wins
against a friend or an alt on another account can still climb. Rows on the realm board can be passed
on for anyone, as with every other board. These are the same limits every board in the addon has.

## The computer's strength

Each level's think time is counted in positions searched (ChessAI.lua `AI.NODES_PER_SECOND`, 52,000
for each second), not on the clock, so the computer plays the same at 10 or 144 frames a second and
on a slow or a fast computer; a slow one only waits longer. In a rated game its random numbers come
from the game's seed and the move number (and the levels that pick at random start from an empty
hash table), so a /reload while it thinks gives the same move.

## Test boosts (group "Chess")

- Ratings 1,850 (marked, never shared).
- A timed game against yourself (Mirror Cat).
- The next test position against the computer.
- Win the game on the board.
- Reset ratings and stats.
