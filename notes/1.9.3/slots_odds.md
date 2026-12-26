# 1.9.3 Lucky Paws slots: more spins win

Branch feat/slots-odds (from main 83df507, 1.9.1).

The developer: "my slots stats are fucking horrendous....we need to increase the win rate so people actually want to do the slots". Their stats after 18 spins: total bet 81,640, paid back 61,880, net -19,760, biggest win 10,000.

## For players

- Any two alike on the line now pay 2x your bet, anywhere on the line: two paws, two fish, two gems and so on. A line comes up on 38 of every 100 spins (was 29), and every one of them pays back more than you bet.
- Two cats pay 6x (was 5x). A single cat no longer pays on its own; a pair of anything does.
- Three of a kind pay 100x (cats), 30x (gems), 15x (bells), 12x (coins), 10x (fish), 5x (yarn balls) and 3x (paws). The reels are new, so each line comes up at its own odds; hover "How it works" for them.
- The machine pays back 98.5% of what is bet on the house's usual odds (was 97.0%), so the house still keeps a small edge. Lucky play and Lucky Respin work as before.

## Why this design

The developer's 18 spins were not bad luck. With 1.9.1's machine, half of all 18-spin sessions pay back 76% or less, as theirs did (50.9%, worked out exactly), even though the machine pays back 97% over many spins. The reason is where the payback sits: 36% of it was in three of a kinds that come up on 2% of spins, so most sessions lose and a few win big. Making more spins win means moving payback from rare lines to common ones.

There is a hard limit on how often a spin can win. At 98.5% back, if half of the spins paid something, the average win would be about 2x, so either nearly every win is 2x and there are no bigger ones, or some "wins" pay less than 2x (1x is the bet back, which isn't a win in TapCoins). The three ways compared:

| | Today (1.9.1) | A, chosen: pairs pay | B: pairs pay, one cat gives the bet back | C: today's rules, new numbers |
|---|---|---|---|---|
| Rules | 3 alike, two cats 5x, one cat 2x | 3 alike, two cats 6x, two alike 2x | 3 alike, two cats 3x, two alike 2x, one cat 1x | 3 alike, two cats, one cat 1x, more cats |
| Pays back (house odds) | 97.000% | **98.500%** | 98.500% | 98.5% |
| A spin pays something | 29.1% | **38.0%** | 51.1% | 33% to 38% |
| A spin pays more than the bet | 29.1% | **38.0%** | 32.7% | 6% to 7% |
| Your bet back (1x) | none | none | 18.4% | 27% to 31% |
| 5x or more | 1 in 24 | 1 in 33 | 1 in 108 | 1 in 16 to 20 |
| 10x or more | 1 in 90 | 1 in 125 | 1 in 160 | 1 in 50 to 80 |
| Three cats (100x) | 1 in 1,000 | 1 in 2,000 | 1 in 2,000 | 1 in 450 to 670 |
| 20 spins: median net, ahead | -5 bets, 26.9% | **-2 bets, 32.5%** | -2 bets, 31.2% | -6 to -7 bets, 21% to 32% |
| 100 spins: median net, ahead | -14 bets, 32.6% | **-7 bets, 34.1%** | -7 bets, 31.5% | -12 to -22 bets, 30% to 38% |
| Pay table rows | 9 | 9 | 10 (or the 1x in a note) | 9 |

- **A (chosen).** Every line that comes up pays more than the bet, on 38% of spins, a third more often than today, and the bad sessions are much rarer: a 20-spin session's median is 2 bets down (was 5), 41% end even or ahead (was 30%), and only 5.5% lose more than half their bets (was 17.3%). It keeps a nice win every few dozen spins (two cats 6x, 1 in 54; 5x or more 1 in 33) and the jackpot (three cats 100x, 1 in 2,000). It needs no new idea on the screen beyond "two alike pay" and fits today's nine pay table rows.
- **B** reaches the 45% to 55% hit rate only by counting "your bet back" as a hit: fewer spins pay more than the bet (32.7%) than in A, nice wins are rare (5x or more 1 in 108), two cats drop to 3x, and its sessions are no better than A's (100 spins: ahead 31.5% against 34.1%). It also needs a tenth pay table row or a note, and a result line for a spin that wins nothing ("One cat. You win 0 TapCoins"). Not worth it.
- **C** keeps today's rules: to get near half the spins paying, one cat has to drop to 1x and cats go on more stops, so almost all the new "wins" are the bet back and only 6% to 7% of spins pay more than the bet (a search over reels and pays). It feels worse than today.

Also tried and dropped: pairs only side by side (fewer pairs, so the pays had to shrink: 20 spins median -4 bets), and the 1.9.1 pays with a pair rule on today's reels (127% to 137% back; the reels have to change).

## Return to player, before and after

All exact, every one of the 8,000 stop combinations (the same count `TCF:SlotsExactRTP()` makes), and checked with 1,000,000 random spins of the real strips: 98.75% back (plus or minus 0.28%), a line on 38.01% of spins.

| | Before | After |
|---|---|---|
| House odds | 97.000% (7,760 / 8,000) | **98.500%** (7,880 / 8,000) |
| Lucky (all of the bet lucky, wins pay 10% more) | 106.7% | 108.35% |
| Lucky with Lucky Respin (a spin that pays nothing spins again 15% of the time) | 118.0% | 118.4% (62% of spins pay nothing, was 70.9%) |

Lucky play and Lucky Respin stay under 125%: lucky play goes up 1.65 points with the house odds, and Lucky Respin barely moves because fewer spins pay nothing.

## The chosen machine

Reels (20 stops each; only the middle row counts, so the order is only for looks; no symbol sits next to itself, the ends included):

```lua
TCF.SLOT_REELS = {
  { "fish", "yarn", "bell", "gem", "coin", "yarn", "paw", "fish", "bell", "yarn", "paw", "coin", "cat", "yarn", "bell", "fish", "cat", "yarn", "coin", "paw" },
  { "bell", "yarn", "fish", "gem", "yarn", "bell", "paw", "yarn", "fish", "cat", "bell", "yarn", "gem", "paw", "yarn", "bell", "fish", "yarn", "cat", "coin" },
  { "cat", "coin", "paw", "gem", "yarn", "paw", "coin", "fish", "paw", "coin", "gem", "bell", "paw", "coin", "gem", "paw", "fish", "coin", "paw", "fish" },
}
TCF.SLOT_PAY3 = { cat = 100, gem = 30, bell = 15, coin = 12, fish = 10, yarn = 5, paw = 3 }
TCF.SLOT_PAY_TWO_CATS, TCF.SLOT_PAY_PAIR = 6, 2   -- TCF.SLOT_PAY_ONE_CAT goes
```

Stops per reel (cat, gem, bell, coin, fish, yarn, paw): reel 1 2, 1, 3, 3, 3, 5, 3; reel 2 2, 2, 4, 1, 3, 6, 2; reel 3 1, 3, 1, 5, 3, 1, 6. Each reel leans on different symbols (reel 2 on yarn and bells, reel 3 on paws and coins), which keeps pairs to about a third of spins; with reels that each have about the same mix, pairs come up on about 36% of spins and pay back about 72% on their own, too much to leave room for anything else.

How a line pays (the best one only, they don't add): three alike, the table; two cats anywhere, 6x; any other two alike anywhere, 2x (two paws and a cat is a pair of paws, 2x); else nothing.

| Line | Pays | Stop combinations | 1 in | Share of the payback |
|---|---|---|---|---|
| Three cats | 100x | 4 | 2,000 | 5.0% |
| Three gems | 30x | 6 | 1,333 | 2.3% |
| Three bells | 15x | 12 | 667 | 2.3% |
| Three coins | 12x | 15 | 533 | 2.3% |
| Three fish | 10x | 27 | 296 | 3.4% |
| Three yarn balls | 5x | 30 | 267 | 1.9% |
| Three paws | 3x | 36 | 222 | 1.4% |
| Two cats | 6x | 148 | 54 | 11.1% |
| Two alike (not cats) | 2x | 2,762 | 3 | 69.1% |
| Nothing | | 4,960 | | |

The rarer a three of a kind, the more it pays (every one has its own odds). Spread: 2x on about 1 spin in 3, 5x or more 1 in 33, 10x or more 1 in 125, 25x or more 1 in 800, 100x 1 in 2,000. Standard deviation 2.80 bets a spin (was 3.98).

## Sessions, before and after

At one bet a spin; net in bets. Exact (the whole distribution of a session's payback), and a Monte Carlo of 200,000 sessions gave the same medians and chances to 0.1 points.

| | 20 spins before | 20 spins after | 100 spins before | 100 spins after |
|---|---|---|---|---|
| Median net | -5 bets (-25%) | **-2 bets (-10%)** | -14 bets (-14%) | **-7 bets (-7%)** |
| Middle half of sessions | -10 to +1 | -6 to +2 | -29 to +9 | -18 to +6 |
| Ahead | 26.9% | **32.5%** | 32.6% | **34.1%** |
| Even or ahead | 29.9% | **40.9%** | 33.6% | **36.1%** |
| Lose more than half the bets | 17.3% | **5.5%** | 2.0% | 0.0% |

The developer's session (18 spins, about 4,500 a spin, 75.8% back): 50.9% of 18-spin sessions did that badly or worse before, 31.9% after. A typical 20-spin session at 4,500 a spin goes from about 22,500 down to about 9,000 down.

Over very long play the chance to be ahead can't grow much: the house keeps 1.5%, and the smoother the machine, the more surely that shows. What changes is how a normal session feels: more wins, smaller losses, far fewer wipeouts.

## The economy

A day of slots, lucky play first, then house odds (same method as notes/1.9.1/casino_odds.md):

| TapCoins bet a day | Before | After | With Lucky Respin, before | After |
|---|---|---|---|---|
| 2,500 | +167 | +209 | +451 | +461 |
| 10,000 | -58 | +96 | +226 | +348 |
| 50,000 | -1,258 | -504 | -974 | -252 |

- Still a sink: past lucky play every 1,000 TapCoins bet loses 15 on average (was 30). The break-even point moves from about 8,100 to about 16,400 TapCoins bet a day (with Lucky Respin from about 17,500 to about 33,200), still under blackjack's best play (about 53,000).
- No game is above 100% at house odds: slots 98.5%, death roll and rock paper scissors 97.0%, blackjack's best play 99.4%.

## What was built (branch feat/slots-odds)

Casino.lua:
- `TCF.SLOT_REELS` and `TCF.SLOT_PAY3` as above, `TCF.SLOT_PAY_TWO_CATS = 6`, new `TCF.SLOT_PAY_PAIR = 2`; `TCF.SLOT_PAY_ONE_CAT` is gone.
- `TCF.SlotsPay(a, b, c)`: three alike, `TCF.SLOT_PAY3[a], "three"`; two cats, `TCF.SLOT_PAY_TWO_CATS, "twocats"`; any other two alike, `TCF.SLOT_PAY_PAIR, "pair", symbol` (the paired symbol is a third value); else `0, nil`. `TCF:SlotsExactRTP()` gives 0.985 and 0.38 exactly.
- New `TCF.SLOT_PLURAL` and two helpers for the result: `TCF.SlotsLineName(res)` ("Three gems", "Two cats", "Two yarn balls", nil for no line) and `TCF.SlotsLineReel(res, r)` (true when reel r shows a symbol of the winning line, so it bounces).
- `TCF:SlotsSpin` is unchanged: the Lucky Respin still only re-spins a spin that pays nothing, the lucky part pays `floor(mult * lp * 1.1 + 0.5)`, three cats still count for "Three Cats in a Row" (now 1 in 2,000, was 1 in 1,000), and `TCF.SLOT_BIG_WIN = 10` still marks the big celebration.
- The header comment and the block above the reels say 98.5% and the new odds.

UI_Casino.lua (only the pay table and its texts, so it merges with fix/slots-text):
- Pay table row 9 is any pair: two gold marks and a grey one, `2x  any pair`. Row 8 is two cats at 6x. Still nine rows.
- The note under the table: "Pairs pay anywhere on the line." How it works: "Three of a kind on the middle line wins, and any two alike on it pay 2x. Hover here for the odds."
- The odds on hover: "Two alike 2x (1 in 3)" in place of "One cat".

After merging fix/slots-text (left out here on purpose, because that branch moved these lines into its new `S:ShowResult` and a change here would conflict):
- notes/1.9.3/changes.md: both branches add it, so the merge stops there (add/add). Keep both branches' lines under "## Changes" and fix/slots-text's "## Fixes".
- In `S:ShowResult`, the line's name: `local what = TCF.SlotsLineName(res) or "A win"` in place of the `res.kind == "three" and ... or "One cat"` expression, so a pair reads "Two yarn balls. You win 5,000 TapCoins". Until then, a pair's result line on this branch alone says "One cat".
- In `S:Land`, the reels that bounce: `if TCF.SlotsLineReel(res, r) then` in place of `if res.kind == "three" or res.symbols[r] == "cat" then`.
- tools/tests/test_casino_layout.py: it pins the 1.9.1 pays (`100,40,25,15,10,7,4/5/2/1.1`, reading `SLOT_PAY_ONE_CAT`) and 97.0%, and its results use a "One cat" win. With these pays: `100,30,15,12,10,5,3/6/2/1.1` (reading `SLOT_PAY_PAIR`), 98.5%, and a pair (for example two yarn balls) in place of one cat.

Tests on this branch:
- test_casino: every pay, pairs anywhere with their symbol, one cat alone pays nothing, the line names and bouncing reels for chosen stops (three cats `{ 13, 10, 1 }`, two cats `{ 13, 10, 2 }`, three gems `{ 4, 4, 4 }`, three yarn balls `{ 2, 2, 5 }`, two yarn balls `{ 2, 1, 5 }`, nothing `{ 1, 2, 3 }`), 98.5% and 38.0% exactly (in Python and in Lua), the count of every kind of line in the table above, no symbol next to itself, and the pay table, its note, How it works and the odds on hover.
- test_casino_lucky: two cats on a half lucky 1,000 spin pay 3,000 + 3,300; a line on about 38% of lucky spins, 41.5% with Lucky Respin.
- test_casino_reveal: the same checks at the new stops.
- test_econ_numbers: 98.5%, 38.0%, the pays, the lucky odds (108.35%, 118.43%) and the day numbers in The economy.

## Open for the developer

- **One cat.** A single cat paid 2x on about a quarter of spins and no longer pays; players who knew that will notice. Keeping it at 2x as well as pairs: the search found no reels with three cats 1 in 1,000 to 2,000 that stay under 100% back. Keeping it at 1x (your bet back) is option B above.
- **Bigger top end.** Gems drop from 40x to 30x and get rarer, and three cats go from 1 in 1,000 to 1 in 2,000, to fund the pairs. If the jackpot should stay 1 in 1,000, three cats at 100x 1 in 1,000 costs 5 points of payback, taken from the pairs; the best such machine found (cats on 2 stops of every reel) has a 20-spin median of 3 bets down, 30.5% ahead, and 100 spins 11 bets down, 30.0% ahead.
