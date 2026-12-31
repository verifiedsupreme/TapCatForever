# 1.9.3: what is in this patch (feat/1.9.3)

Branch feat/1.9.3, made from fix/sol-ranks (e8a166f), with feat/party-games, feat/referrals,
feat/shears-speed, fix/craft-sets and feat/chess (715454d) merged in, in that order. The version number, the TOC bump, the
CHANGELOG and the in-game What's new text are written at release, when the developer says so.

## Features and their player lines

Each line is the one from that branch's notes (or, where a branch had none, written here in the same
style). The details are in the notes named after each.

1. **Solitaire leaderboard** (fix/sol-ranks, notes/1.9.3/solitaire.md)
   - Solitaire has its own leaderboard: open it from the table to see your realm's fastest wins in Easy, Classic and Hard, the best win streaks, levels and the Daily Deal.
   - Card ranks (A, 2 to 10, J, Q and K) on Solitaire and Blackjack cards are drawn sharp and even, so they are easier to read in the corner of a card.
   - Only Easy shows where a picked card can go (the green rings). Classic and Hard show the gold ring around the card you picked, and How to play says so.
2. **Leaderboards keep everyone** (fix/sol-ranks, notes/1.9.3/leaderboard.md)
   - The leaderboards keep everyone now: players no longer drop off after 30 days, and each realm's board holds up to 3,000 players instead of 500.
3. **Party Games** (feat/party-games, notes/1.9.3/party-games.md)
   - The Casino tab now has two sides. Pick them on the sign at the top: Casino has Slots, Blackjack and Solitaire, and Party Games has Death roll, Rock paper scissors and Chess, each with its own button. Each side opens on the game you played there last.
4. **Cat family** (feat/referrals, notes/referrals/design.md)
   - Cat family: invite your friends. Have a friend install TapCat, open Cat family and type your name, then group up once. You both get TapCoins, you get 10% more cat XP while you play together, and every invite adds a little to your own TapCoins from tapping (up to 10%). See everyone you invited, and who invited you, on the Leaderboard tab.
   - Where it shows: the Cat family button on the Leaderboard tab (on the board and on the join panel), one invite banner in the Party Games strip above the death roll and rock paper scissors table and the chess board, and one on Party expeditions. Each banner can be put away until tomorrow.
5. **Hand tools always get faster** (feat/shears-speed, notes/1.9.3/shears.md)
   - Upgrading your Shears, Pickaxe or Skinning Knife now always makes your clicks by hand faster. Clicks used to stop getting faster at level 46; now every level is a little faster than the one before, a bit less each time, toward 2.5 clicks a second. The upgrade button buys one level at a time again, and its box shows how fast you click now and at the next level.
6. **Glint combos multiply what you gather by hand** (fix/craft-sets, no notes file; step chosen from the balance check below)
   - A glint combo now also multiplies what each click by hand gathers: 5% more Trade Gold and goods for every glint in a row, up to 1.4 times as much at a combo of 8. Rare finds keep their own curve, up to 3 times as likely. The combo line, the guild line and the tool's box say how much.
7. **Crafting page arrows** (fix/craft-sets)
   - The arrows that turn the recipe pages sit at the right end of the crafting row, so they no longer slide under the Sets button.

8. **Chess** (feat/chess, notes/chess/game.md and notes/chess/engine.md)
   - Chess is here. Play the computer at eight levels, from Kitten to Sabertooth, or challenge a friend in your group (or anyone by name) to an untimed, 15-minute or 5-minute game. The chess Leaderboard ranks your realm by Chess rating and Vs computer rating, and has a board for each computer level where the fastest rated wins count: fewest moves first, then the quickest time. Open it from Party Games on the Casino tab, or with /tcf chess.
   - Where it lives: the third Party Games button (Death roll, Rock paper scissors, Chess), under the same invite banner strip as the other party games. Party Games opens on the game you played there last, chess included. /tcf chess and TCF:OpenChess() open Party Games on chess.
   - Leaderboards: the chess panel's Leaderboard page has the Chess rating and Vs computer rating boards and a board for each computer level (the L3 and L4 messages, the chess block at the end of Leaderboard.lua). They show whoever the realm board keeps, so with "Leaderboards keep everyone" a player's chess numbers stay for good; the only age rule is the chess one (chess numbers more than 4 hours older than the same row's own L1 go), and a player who takes themselves off gets no chess numbers back.
   - Achievements and title: Your Move, Sabertooth Tamer, Rising Star, Grandmaster Cat (and the title "Grandmaster Cat", Titles group "Chess", after Solitaire). One Chess rating per account.

## How the merges were put together

- Party Games and fix/sol-ranks: no overlap in the end (both kept: the switch and the banner strip, the sharp
  card ranks, the Solitaire leaderboard button and the compact row of seven buttons).
- Cat family and the leaderboard: fix/sol-ranks' no-expiry work is the one kept (3,000 players, MAX_REMOVED,
  RELAY_RECENT, test_lb_keep.py, faster scrolling, the opted-out channel fix). feat/referrals' own no-expiry change
  (a cap of 1,000) was left out of Leaderboard.lua and test_harness.py. Only the Cat family's parts were taken: the
  Cat family button and view on the Leaderboard tab and the line about Cat family in "What is shared". The board's
  note reads "Up to 3,000 players are kept, however long ago they played." The Cat family relays its F5 and F6 on
  the leaderboard's own routes (TCF.LeaderboardRoutes and the other helpers it reads are unchanged).
- One banner only: the death roll arena's own banner (UI_DeathRoll.lua, InviteBanner(scene, 360)) is gone, and the
  Party Games strip shows the banner once, for both party games. The Party expeditions banner is kept and is now
  built inside a pcall, like the Casino's, so a banner that fails can't break that page.
- Chess (feat/chess) and this branch:
  - Leaderboard.lua: this branch's board is the one kept (every player kept, 3,000 a realm, MAX_REMOVED,
    RELAY_RECENT, keepFirst, the Cat family relay helpers), with chess's block at the end and its 12 hook lines
    (notes/chess/game.md lists them): two needed a hand merge (the header paragraph next to the Solitaire field 10
    note, and LBC.carry in merge before this branch's fuller() test), the rest merged by themselves, including the
    budget raises SEND_BUDGET 40 and SENDER_MSGS 60 (test_harness.py's checks agree). The chess block uses no
    EXPIRE, fresh or MAX_ENTRIES, so keep-everyone needs nothing from it; test_chess_boards.py now checks that a row
    from 60 days ago keeps its chess numbers through prune, and that a relayed L3 or L4, or an own L3 older than the
    "take me off" note, never brings a removed player back.
  - UI_Casino.lua: the Casino / Party Games split is kept. Chess is the third Party Games button (98, 152 and 73 px
    wide, each as wide as its name needs, in the room the row has); the temporary fifth Casino button is gone, so the
    Casino has Slots, Blackjack and Solitaire. The chess box sits under the banner strip like the arena, 24 px
    shorter than the chess layout (432 high, 656 in the compact window, where chess still uses the tall 778 page as
    Solitaire does). Party Games remembers its last game in db.casino.partyGame (the arena or chess). A save on chess
    from the chess branch (casino.view "chess", or a casinoGame of "chess") opens Party Games on chess.
  - UI_Chess.lua: V:SetLayout(mode, room) draws the whole view smaller to fit a box shorter than its layout (0.947 in
    the full window, 0.965 compact), from the box's top left so the board keeps the left edge (centred, the profile
    column behind the page showed beside it); the compact New game panel is still centred across the box. Clicks
    follow (they read the board's effective scale). The board, the side, the setup and leaderboard panels and the
    promotion picker were rendered in both sizes and fit.
  - Titles.lua: both groups, Chess after Solitaire, then the Cat family.
  - /tcf chess: Compendium.lua's slash wrapper answered words it doesn't know with the usage line before Core.lua saw
    them, and "chess" wasn't in its list, so /tcf chess never opened the board on feat/chess either (its test passed
    because the view was already on chess). It is in the list and the usage line now.
- Hand tools and the glint combo: the tool's box keeps the new click speed lines (now and at the next level) and
  adds the combo's gathering line under the combo's speed line. test_glint_speed.py checks both together, also with a
  level 80 tool; test_renown_once.py counts the combo's multiplier.

## Balance check: faster tools and glint gathering together

`tools/trade_sim.py --renown --step 0.05 --days 30` (seed 12345), `--good` (3 h a day, clicking all of it, every
glint caught) and `--casual` (2 h a day, clicking 30% of it), on 1.9.2 (b916d80), with the faster tools only
(feat/shears-speed 4b6a482) and with both (this branch). The day a cat first reaches a Renown amount (between the
sales around it), and how many times as fast as 1.9.2:

Heavy clicker (`--good`):

| Renown | 1.9.2 | Faster tools only | Both (x1.25 a point, up to x3) | Proposal A: x1.03 a point, up to x1.24 | Proposal B: x1.05 a point, up to x1.4 |
|---|---|---|---|---|---|
| 100 | day 3.2 | 3.2 (1.0x) | 1.1 (3.0x) | 2.8 (1.2x) | 2.3 (1.4x) |
| 1,000 | day 7.4 | 7.1 (1.0x) | 3.2 (2.3x) | 6.2 (1.2x) | 6.1 (1.2x) |
| 10,000 | day 13.2 | 11.9 (1.1x) | 6.4 (2.1x) | 10.4 (1.3x) | 9.9 (1.3x) |
| 20,000 | day 15.2 | 13.6 (1.1x) | 7.4 (2.1x) | 12.0 (1.3x) | 11.5 (1.3x) |
| 40,000 | day 22.2 | 18.7 (1.2x) | 9.4 (2.4x) | 16.1 (1.4x) | 15.7 (1.4x) |
| 50,000 | day 25.7 | 20.7 (1.2x) | 10.6 (2.4x) | 18.3 (1.4x) | 17.4 (1.5x) |
| Renown on day 30 | 54,357 | 94,360 | 127,830 (day 17) | 65,673 | 96,898 |
| Clicks' share of all Trade Gold, day 30 | 57% | 68% | 89% (day 21) | 77% | 78% |

Casual player (`--casual`):

| Renown | 1.9.2 | Faster tools only | Both | Proposal B |
|---|---|---|---|---|
| 1,000 | day 14.6 | 14.6 (1.0x) | 11.0 (1.3x) | 13.9 (1.0x) |
| 10,000 | day 23.4 | 23.1 (1.0x) | 17.4 (1.3x) | 21.8 (1.1x) |
| 20,000 | day 26.8 | 26.5 (1.0x) | 19.9 (1.3x) | 25.4 (1.1x) |
| Renown on day 30 | 25,250 | 26,356 | 35,676 | 33,140 |
| Clicks' share of all Trade Gold, day 30 | 21% | 25% | 53% | 31% |

(Proposals A and B were run on a copy of this branch with only the gathering multiplier in Workshop.lua
TCF:WorkshopClick changed; A was run for the heavy clicker only. The 1.9.2 and faster-tools heavy runs match the
shears review's own runs sale for sale.)

Renown only moves at a sale, so the "Renown on day 30" row is lumpy and says little about pace: Proposal A's last
sale was on day 21 (32,446 to 65,673) and the faster tools' on day 30 (47,166 to 94,360), so A shows less on day 30
although it reaches every amount above sooner. Read the pace from the rows above it.

What it shows:

- The heavy clicker catches every glint, so its combo sits at 8 or more for nearly all of its 3 hours and every
  click pays 3 times as much. Its Renown comes 2.1 to 2.4 times as fast as on 1.9.2 (3 times as fast in the first
  days), against 1.0 to 1.2 times with the faster tools alone, and clicks by hand earn about 90% of its Trade Gold.
  That is well past the 1.6x line: hand clicking does replace idle play for this player.
- The casual player misses glints while not clicking, so its combo keeps ending; it gets about 1.3 times the pace
  of 1.9.2, and clicks go from about a fifth to about half of its Trade Gold.
- Offline time still pays idle only, and a click is still at most 10 seconds of the clicked spot's output before
  the multipliers, so nothing runs away without limit, but x3 on every click is too big a lever.

Decision: Proposal B was chosen (TCF.GLINT_GATHER_STEP 0.05, TCF.GLINT_GATHER_MAX 1.4). The proposal as written: keep rare finds on the x3 curve they always had, and give
gathering its own, gentler step. A: 3% more a glint, up to 24% at a combo of 8, the same steps as the combo's
click speed ("Each glint in a row makes clicks by hand 3% faster and gather 3% more, up to 24% at a combo of 8").
It measured 1.2 to 1.4 times the pace of 1.9.2 for the heavy clicker (the faster tools alone: 1.0 to 1.2), with
clicks about 77% of its Trade Gold. B (5% a glint, up to 1.4 times) measured 1.2 to 1.5 times and 78%, and 1.0
to 1.1 times for the casual player. Both stay under 1.6x through 50,000 Renown, though the lead grows slowly with
the tool levels a long run reaches.

Ready for the decision (the numbers are not changed): gathering has its own two constants in Workshop.lua,
TCF.GLINT_GATHER_STEP 0.25 and TCF.GLINT_GATHER_MAX 3, read by TCF.GlintGatherComboMult, TCF:GlintGatherMult and
TCF:WorkshopClick; rare finds keep TCF.GLINT_COMBO_STEP and TCF.GLINT_COMBO_MAX (TCF.GlintComboMult). Every text reads
the gather constants: the combo line (GlintComboHint), the guild line (GlintComboStat), the guild hover ("It also
multiplies what each click by hand gathers: 25% more a glint, up to 3 times as much at a combo of 8", the cap printed
with up to two decimals and its combo worked out by TCF.GlintGatherCapCombo), the Shift box and the tool's box.
test_glint_speed.py and test_renown_once.py read the constants too. Proposal B is the two-number edit 0.05 and 1.4:
tried once, the texts read x1.05, x1.25 and x1.4, "5% more a glint, up to 1.4 times as much at a combo of 8", a
click at combo 8 paid 1.4 times, and both tests passed; then set back to 0.25 and 3. Proposal A is 0.03 and 1.24
("up to 1.24 times as much at a combo of 8"). The player line of feature 6 above changes with them.

## Open items

- The version number is decided at release; the TOC still says 1.9.2, and the CHANGELOG, the What's new strip and
  the patch notes page are written then.
- The glint gathering step: decided, Proposal B (5% a glint, up to 1.4 times).
