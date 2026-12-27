# Chess: the games, the board, the ratings (1.10.0)

The rules are Chess.lua and the computer is ChessAI.lua (see engine.md). This patch adds:

- ChessPlay.lua: games against the computer and against players, ratings, stats, achievements, the title,
  the realm board numbers and the test boosts.
- UI_Chess.lua: the board, `TCF.UI.ChessView(parent)`.
- The Casino's fifth game button, "Chess" (UI_Casino.lua). (Merged into feat/1.9.3: chess is now Party Games'
  third button, under the banner strip; how, in notes/1.9.3/README.md, "How the merges were put together".)
- `/tcf chess` and `TCF:OpenChess()`.
- The L3 and L4 messages on the realm leaderboard and the chess boards (Leaderboard.lua, the chess block at the end).

## Player line for the patch notes

Chess is here. Play the computer at eight levels, from Kitten to Sabertooth, or challenge a friend
in your group (or anyone by name) to an untimed, 15-minute or 5-minute game. The chess Leaderboard
ranks your realm by Chess rating and Vs computer rating, and has a board for each computer level
where the fastest rated wins count: fewest moves first, then the quickest time. Open it from the
Casino or with /tcf chess. (With Party Games: "Open it from Party Games on the Casino tab, or with /tcf chess.")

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
- Stats for each kind: wins, losses, draws, best, streak and best streak, and the rated games' own
  won, lost and drawn (`rw`, `rl`, `rd`, which add up to the rating's games; the computer's `w`, `l`, `d`
  also count unrated games). For each level: wins, losses, draws, clean wins (no Undo or Hint, any
  game: the Sabertooth Tamer achievement), the fewest moves in a clean win, and for the leaderboard the
  rated games (`rg`), the fair wins (`fw`) and the best fair win's moves and seconds (`bm`, `bs`).

## Achievements and title

| Name | Coins | How |
|---|---|---|
| Your Move | 25 | Win against the computer |
| Sabertooth Tamer | 200 | Beat level 8 without Undo or Hint |
| Rising Star | 100 | Reach a 1,500 Chess rating |
| Grandmaster Cat | 250 | Reach a 1,800 Chess rating, plus the title "Grandmaster Cat" (Titles group "Chess") |

Test-boosted ratings (the `boost` flag) never earn the title and never go on the realm board.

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

## The chess Leaderboard (UI_Chess.lua, Leaderboard.lua L3 and L4)

The "Leaderboard" button (it was "Ratings") opens the panel's Leaderboard page. Two rows of buttons
pick the board: "Chess rating" and "Vs computer rating", then "Level" 1 to 8 (the tooltip names the
level). The panel is scaled up in the compact window, so the same rows fit both sizes. The 11 rows,
the column heads and the lines under them are made once and filled on a refresh; nothing runs per
frame.

- Rating boards: rank, player, the rating (a "?" under 20 rated games), won, lost, drawn (blank for a
  player whose addon sent no won, lost and drawn). Ties in rating share a place (shown in order of
  more games).
- Level boards: players who have beaten that level in a fair rated game, ranked by fewest moves to
  win, then fastest time (your own thinking time), then most fair wins against it. Moves, time and
  wins show. The same moves, time and wins share a place.
- The top 10, then, when you are lower, "Your place" and your own row with its place.
- Not joined (the Leaderboard tab's opt-in): only your own row and the join line. Joined: the realm
  rows (the account's other characters left out, as chess is the account's) and "Heard from N players".
- Nothing about the boards depends on a player's age on the board: the boards show whoever
  Leaderboard.lua keeps, and a row's chess numbers stay with it however old. The one exception is
  measured on the player's own clock, never ours: chess numbers more than 4 hours older than the
  row's own L1 go (and an L3 that old isn't taken). An own L3 goes out at least hourly while its
  player is online, so that player has been online since without sending chess numbers: another
  character of the account plays chess now (the account shows once, on the character that played
  last) or the numbers were never theirs (a made-up relay). A player who stops playing keeps their
  numbers for good.
- Under the board: your own line (the rating and its rated results, or your games against the level
  and your best rated win), and how the board works.

### A fair record (ChessPlay.lua `fairRecord`)

A win goes on a level board only when it is all of these:

- rated, against the computer, ended by your checkmate (`Game:Status()` agrees);
- started with New game and finished in this session (`cur.live`): a game brought back from the save
  after a /reload still counts for the rating, but not as a record (its moves and time weren't all
  seen). A game put aside in this session (a game with a player in between) comes back live: the save
  carries this session's mark (`sess`, new after every /reload), your thinking time so far (`my`) and
  when it started (`myAt`), so the time away counts as thinking time when it was your move;
- with the seeded think (`cur.seed`), no Undo and no Hint;
- never a test game (`boost`, the "win the game" boost) or a test position (`fromTest`);
- inside the bounds below.

Your thinking time runs from the computer's move (or the start, as White) to your move, and is
rounded up to whole seconds. A level keeps its best record (fewest moves, then fewest seconds), the
number of fair wins and the number of rated games. A new best shows on the result banner.

### Bounds (ChessPlay.lua `CP.BoardOK`, `CP.RecordOK`, `CP.ResultsOK`)

Checked on send (`TCF:ChessLeaderStats`: a part that fails is left out, the rest still goes), on read
(the L3 and L4 parsers and `merge4`, which checks an L4 together with its L3) and on load
(`TCF:ChessData`, and `LBC.prune` for the saved rows):

- A rating within 40 a game of 1,200 and between 100 and 3,500; a best no lower than the rating.
- Won + lost + drawn = the rating's games. One game moves a rating at most 36 (a win, K 40 against a
  400-point gap), 16 either way (a draw), and a loss takes off at most 36, so a rating (and the best)
  is at most 1,200 + 36 x won + 16 x drawn and at least 1,200 - 36 x lost - 16 x drawn.
- A record: at least the moves of the shortest possible mate (2 as Black, 3 as White; 2 when the
  colour isn't known, as on the realm board), at most 600 moves, between 1 second and 10 minutes a
  move on average, and at most a day in all. Moves and time are 0 together when there is no win.
- Fair wins never above the games against that level, all the games against the levels never above
  the Vs computer games, and all fair wins never above the rated wins against the computer.
- Whole numbers only, digits only in a message (never "nan", "inf" or "1e9").

### The messages

    L3;<Name-Realm>;<time>;<pr>.<pn>.<pb>;<cr>.<cn>;<w1..w8>;<f1..f8>[;<pw>.<pl>.<pd>.<cw>.<cl>.<cd>]
    L4;<Name-Realm>;<time>;<s1..s8>;<g1..g8>

- L3: Chess rating, games, best; Vs computer rating, games; per level the fair wins and the record's
  moves (these two fields were "clean wins" and "fewest moves" in the first L3; same bounds); then the
  new field 7: won, lost and drawn rated games of each rating.
- L4: per level the record's seconds and the rated games. Its time is its L3's: it joins only the row
  whose chess numbers have that exact time, once, and only when the two pass the bounds together.
- Both stay within 250 characters (a longer one isn't sent; with the longest names the L3 drops
  field 7 first).
- Our own go out after our L2 when the numbers changed, an hour went by, or our own summaries stopped
  for 20 minutes or more (we left the board and joined again, or had no route: the others may have
  taken our row off, chess numbers and all), from the character that finished the last rated game.
  Another player's go out with their L1 whenever it is relayed.
- Newest wins, except that a player's own L3 or L4 (heard from them, not passed on) always takes the
  place of one passed on by someone else (`ch.d` and `ch.sd` mark the player's own), so a made-up
  relay with the same or a newer time can't keep their real numbers or times out. Chess numbers more
  than 4 hours older than the row's L1 go (above).
- The L3 is on the main budget (40 messages in 10 minutes sent, 60 read from one sender). The L4 has
  its own: it goes out 3 s or more after its L3, at most 14 in 10 minutes, and a reader takes at most
  20 L4s from one sender in 10 minutes, apart from the L1, L2 and L3 limits.
- Old clients, both ways: before 1.10.0 neither is read (1.9.2 drops unknown kinds before any
  limit). The first L3 never left this branch, so no released client has it; it is still covered: the
  first L3 reader takes the new L3 (field 7 is a later field it skips) and drops the L4 before any limit. A first-L3 sender's rows show here on
  the rating boards without won, lost and drawn, and on no level board (a level board needs the L4).

### Which parts of Leaderboard.lua are chess (for the merge with fix/sol-ranks)

Everything chess is one block at the end of the file, "chess (1.10.0): the L3 and L4 messages and the
boards" (constants, texts, parsers, merges, the L4 queue and limits, the reader, `TCF:LeaderboardChess`).
The rest of the file only calls it through the table `LBC`. These are the lines outside the block:

1. The header comment: the one "(1.10.0) chess" paragraph pointing at the block.
2. `local LBC = {}` right after `optedIn`.
3. `prune`: the one line `LBC.prune(e, t + SKEW)`.
4. `merge`: the line `if cur and cur.ch then LBC.carry(copy, cur) end` (a newer L1 keeps the row's
   chess numbers unless they are 4 hours older than it).
5. `enqueue`: the `chess, chess4` parameters and the two `chess` lines (`l4 = chess4`).
6. `pump`: the line `if item.l4 then LBC.queue4(item.l4) end`.
7. `relay`: `chess, chess4 = LBC.relayTexts(b.e[k])` and passing them to `enqueue`.
8. `sendOwn`: `local chess, chess4 = LBC.ownTexts(e, t)` and passing them to `enqueue`.
9. `onAddon` and `onAddonInner`: "L3;" and "L4;" in the two kind lists, the `senderOk` line (an L4
   uses `LBC.senderOk4`), and the `elseif kind == "L3;" or kind == "L4;"` branch calling `LBC.read`.
10. The OnUpdate: `LBC.pump(t)` after `pump(t)`.
11. `TCF.LeaderboardTest.reset`: `if LBC.reset then LBC.reset() end`.
12. The budgets raised for the L3 in 1.10.0: `SEND_BUDGET` 40 (was 30) and `SENDER_MSGS` 60 (was 40).

The block uses no `EXPIRE`, `fresh` or `MAX_ENTRIES`, so the merge's keep-every-player board changes
don't touch it. Its only age rule (`CHESS_STALE`, 4 hours) compares a row's chess time with the same
row's L1 time, both from the player's own clock. `TCF:LeaderboardChess` doesn't check each row's
bounds again (every row passed them in `merge3`, `merge4` or `LBC.prune`) and works out display names
for the rows shown only: about 20 ms for 3,000 rows in the test runner.

## What is self-reported (by design)

There is no server, so a player's rating in a challenge and on the realm board is what their addon
says. The checks keep it plausible (a rating at most 40 a game from 1,200, a best no lower than the
rating) and the 400-point cap limits what a made-up rating is worth, but a player who sets up wins
against a friend or an alt on another account can still climb. Rows on the realm board can be passed
on for anyone, as with every other board. These are the same limits every board in the addon has.
The level records are the same: the addon only records a fair game and every reader checks the
bounds (no mate faster than the shortest one, no move faster than a second on average, wins within
games), but a changed addon could still send a made-up record inside them. The bounds don't know how
hard each level is to mate quickly (a 2-move win against level 8 passes them). A made-up relay can put
numbers on another player's row until that player's own L3 comes (at least hourly while they are
online), or, for a player who doesn't play chess, until they are online again four hours or more later.

## The computer's strength

Each level's think time is counted in positions searched (ChessAI.lua `AI.NODES_PER_SECOND`, 52,000
for each second), not on the clock, so the computer plays the same at 10 or 144 frames a second and
on a slow or a fast computer; a slow one only waits longer. In a rated game its random numbers come
from the game's seed and the move number (and the levels that pick at random start from an empty
hash table), so a /reload while it thinks gives the same move.

## Test boosts (group "Chess")

- Ratings 1,850 (marked, never shared).
- Sample players on the chess Leaderboard, for this session only (`CP.samples`, made by
  `CP.MakeSamples`): 14 players on every board, two sharing a level 1 record. They count as realm rows
  (so they show only while you have joined), are never in the save and never in a message, and are
  gone after a /reload.
- A timed game against yourself (Mirror Cat).
- The next test position against the computer.
- Win the game on the board.
- Reset ratings and stats.
