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

## Where it lives: the Party Games hook

The whole view is one call, so it can move to Party Games with one line:

    local chess = TCF.UI.ChessView(chessBox)   -- chessBox: 870 x 456 (full) or 870 x 680 (compact)

Then call `chess:SetLayout(mode)` when the window changes size, and `chess:Refresh()` when the tab
shows. Change `TCF:OpenChess()` (ChessPlay.lua) to select the Party Games tab instead of the Casino.
Nothing in ChessPlay.lua depends on the Casino.

## Saves: one rating per account

`TapCatForeverDB.chess` is not in `TCF.PER_CHARACTER`, so it is the account's. One player has one
Chess rating and one Vs computer rating whichever character they play. A rating per character would
let a player farm a fresh 1,200 on an alt.

- A game against a player is saved with its character (`net.char`) and only resumes on that
  character.
- The realm board numbers go out only from the character that finished the last rated game
  (`chess.who`), and the chess boards leave out the account's other characters (`ownAccount`), the
  same way Solitaire does.

## Ratings

- Elo starting at 1,200. K is 40 for the first 20 games, then 20.
- A change is `floor(K * (S - E) + 0.5)`.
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
otherwise as a WHISPER. Every field is checked.

- `C1;v;id;target;tc;col;r;n` challenge (tc 0, 15 or 5; col w, b or r).
- `C2;v;id;ans;col;r;n` answer: y (col is the challenger's colour), n (declined) or b (busy).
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
- `C5;v;id;ply;hash;cw;cb` where I am. Sent as the answer to every move, every 60 s while the other
  player is around, and for a resync.
- `C6;v;id;part;of;ply;moves` my whole move list, in parts of up to 36 UCI moves.

How problems are handled:

- A move that isn't legal, has a wrong hash or skips ahead is never played. The addon sends C5 and
  the move lists are compared with C6. At the first difference, the side that made that move wins.
- Unanswered moves and endings are sent again every 8 s.
- After a /reload the saved game comes back and sends C6 and C5 until the other side answers. A
  late message about a finished game gets the ending back (`chess.ended`).
- Each addon keeps its own player's clock and calls its own flag. A player who goes quiet for 5
  minutes on their turn can be claimed as a loss, or the game aborted if fewer than 2 moves were
  played.
- Bad messages are dropped without an error. Older clients ignore "C" messages, so a challenge to
  one runs out after 60 s.

## Realm board (Leaderboard.lua L3)

    L3;<Name-Realm>;<time>;<pr>.<pn>.<pb>;<cr>.<cn>;<w1..w8>;<f1..f8>

- The fields are: Chess rating, games and best; Vs computer rating and games; clean wins per level;
  fewest moves per level.
- It goes out after the player's L2 (own and relayed). It never adds a player, and the newest one
  wins.
- Old clients read only L1 and L2, so they skip it.
- Bounds (ChessPlay `CP.BoardOK`): a rating within 40 per game of 1,200, a best no lower than the
  rating, and whole, bounded counts.
- The boards are: Chess rating, Vs computer rating, and one per level (clean wins, ties broken by
  fewest moves). Each shows the top 10, your own row with its rank, and the number of players heard
  from.

## Test boosts (group "Chess")

- Ratings 1,850 (marked, never shared).
- A timed game against yourself (Mirror Cat).
- The next test position against the computer.
- Win the game on the board.
- Reset ratings and stats.
