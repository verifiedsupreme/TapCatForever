# 1.9.1 Casino odds: a bit better for the player

Branch fix/casino-odds (from int-191 cb4c9af).

The developer: "lets make the win rate for the gambling a bit better too".

## For players

- The Casino pays more. Death roll and rock paper scissors against the house cat pay 1.94 times your bet on a win (was 1.9). In the Lucky Paws slots three paws pay 4x (was 3x) and three yarn balls 7x (was 5x), so the machine pays back 97.0% (was 95.5%). Blackjack keeps its rules: with good play it already pays back about 99.4%, the most of any game.
- Lucky play is 2,500 TapCoins a day (was 1,000). The part of a bet that fits in it still plays at lucky odds, and those pay as before.
- Every game still keeps a small house edge, so over many games the house wins a little. Games with friends are unchanged.

## The developer's decisions

1. "lets make the win rate for the gambling a bit better too".

Calls made here where the brief left a choice:

- **Better pay, not more wins.** Death roll and rock paper scissors stay a coin flip (you win exactly half the games against the house cat) and pay more on a win, 1.94x: 97% back. A higher win chance would need a weighted roll or a house cat that picks badly, which players can't see or check; a pay they can read is plainer.
- **Slots: the pay table, not the reels.** Paws 3x to 4x and yarn balls 5x to 7x add exactly 117 of 8,000 stop combinations' worth, so the machine pays back 97.000% exactly. The reels are the same, so a line still comes up on 29.1% of spins and the odds on hover are unchanged; the rarer a line, the more it pays (paw 4, yarn 7, fish 10, coin 15 ...). The other ways to 97% were worse: paws alone at 5x would pay the same as the rarer yarn balls, and two cats at 6x would be 98.2%.
- **Blackjack: unchanged.** With the best play (basic strategy for these rules) it already pays back about 99.4%, the most of any game. The dealer already stands on soft 17 (the rule better for the player) and blackjack pays 3 to 2; the other changes toward the player (surrender, a suited blackjack bonus, five cards without busting winning) either do little for most players or take good play close to or over 100%, where the Casino stops being a sink. Its lucky part gets the bigger daily lucky play like every game.
- **Lucky odds' own pays stay** (2.1x on death roll and rock paper scissors, 10% more on slots, Lucky Respin 15%, blackjack ties and 2 to 1). Their returns are 105% to 125%, above 100% as before; only the daily amount grows, 1,000 to 2,500.

## Return to player, before and after

What a TapCoin bet comes back as over many games. House odds: a bet with no lucky play left. Lucky: the part of a bet that plays at lucky odds, all of the bet lucky.

| Game | House odds before | House odds after | Lucky part before | Lucky part after |
|---|---|---|---|---|
| Death roll | 95.0% (1.9x, a coin flip) | **97.0%** (1.94x) | 115.4% (55.0% won x 2.1) | 115.4% |
| Rock paper scissors, best of 1 | 95.0% | **97.0%** | 115.5% (55% x 2.1) | 115.5% |
| Rock paper scissors, best of 3 | 95.0% | **97.0%** | 120.7% (57.5% x 2.1) | 120.7% |
| Rock paper scissors, best of 5 | 95.0% | **97.0%** | 124.6% (59.3% x 2.1) | 124.6% |
| Slots | 95.54% | **97.00%** | 105.1% | 106.7% |
| Slots with Lucky Respin | 95.54% | **97.00%** | 116.3% | 118.0% |
| Blackjack, best play | 99.4% (99.43% through the real code, 1.6 million hands) | 99.4% (unchanged) | 111.5% | 111.5% |
| Blackjack, simple play (hit to 17, never double or split) | 94.3% (94.2% through the real code, 2 million hands) | 94.3% (unchanged) | 106.4% | 106.4% |

How each was worked out:
- Death roll: exact, by the rolls. Who rolls first is a coin flip, so you win exactly 1/2 of the games at house odds (1,000 start: the first roller wins 49.99990%). Lucky: each of your rolls is the higher of two 27% of the time; worked out roll by roll from every start (100, 1,000 and 10,000: 54.96% won each).
- Rock paper scissors: exact. Ties replay, so 1/2 at house odds; lucky rounds are won 55% of the time (ties aside), so best of 3 wins 0.55² x (3 - 2 x 0.55) = 57.5% and best of 5 59.3%.
- Rounding: a win pays round(1.94 x bet) to the nearest TapCoin (with a lucky part, the whole win, 2.1 x the lucky part plus 1.94 x the rest, is rounded once), so the house keeps exactly 3% on bets that are a multiple of 50, and between 2% (a bet of 25) and 5% (a bet of 10) on small ones (was 5% on multiples of 10, 3.3% to 6.3% on others). Never under 2%.
- Slots: exact, every one of the 8,000 stop combinations (TCF:SlotsExactRTP, checked again in Python by test_casino): 7,760 / 8,000 = 97.000% (was 7,643, 95.54%). 300,000 spins through the real code: 97.5% (± 1.4%), a line on 29.2% of spins. Lucky: 1.1 x 97% = 106.7%; with Lucky Respin a spin that pays nothing (70.9% of spins) spins again 15% of the time, so 1.1 x 97% x (1 + 0.15 x 0.709) = 118.0%.
- Blackjack: the best play worked out exactly for an endless shoe with these rules (dealer stands on soft 17 and checks for blackjack under an ace or a 10, blackjack 3 to 2, double any two cards and after a split, split once, split aces one card each): 0.57% kept by the house per starting bet. Through the real code with the basic strategy in test_casino.py (six decks): two runs of 300,000 hands (`python3 tools/tests/test_casino.py --sim`) gave 0.38% and 0.50% kept by the house, and two runs of 500,000 hands in the review gave 0.58% and 0.73%; all 1.6 million together give 0.57% (± 0.1%), 99.43% back, the same as the endless shoe. The simple play is 94.3% for an endless shoe, and four runs of 500,000 hands through the real code gave 94.17%, 94.31%, 94.17% and 94.14% (94.20% ± 0.1% together). Lucky part: ties win and blackjack 2 to 1, played the best way for those odds.

## The economy

A day of an active Casino player (notes/1.9.0/economy.md: a casual player makes about 11,200 TapCoins a playing day with the weekly, a heavy one about 10,170 a day). Expected TapCoins won (+) or lost (-) a day, playing lucky play first and then house odds, by how much is bet in the day:

| Game | 2,500 bet a day, before / after | 10,000 a day, before / after | 50,000 a day, before / after |
|---|---|---|---|
| Death roll | +79 / **+385** | -296 / **+160** | -2,296 / **-1,040** |
| Rock paper scissors, best of 1 | +80 / **+388** | -295 / **+163** | -2,295 / **-1,038** |
| Rock paper scissors, best of 5 | +171 / **+614** | -204 / **+389** | -2,204 / **-811** |
| Slots | -16 / **+167** | -351 / **-58** | -2,136 / **-1,258** |
| Slots with Lucky Respin | +96 / **+451** | -239 / **+226** | -2,024 / **-974** |
| Blackjack, best play | +107 / **+288** | +64 / **+245** | -164 / **+17** |
| Blackjack, simple play | -21 / **+160** | -447 / **-265** | -2,716 / **-2,535** |

Measured through the real code (Casino.lua, DeathRoll.lua, RPS.lua; 300 days of 25 bets of 100, after): death roll +385 a day (± 62), rock paper scissors +385 (best of 1) and +626 (best of 5), slots with Lucky Respin +360 (± 229), blackjack with basic strategy +276 (± 72).

What it means:
- **The most a day's lucky play is worth** went from about 50 to 250 TapCoins to about 170 to 610, by game (slots without Lucky Respin the least, best of 5 rock paper scissors the most), 1.5% to 6% of a playing day's income. It can't be stacked: the lucky parts of a day's bets, doubles and splits included, add up to at most 2,500, win or lose, on the server's day (as 1.9.0).
- **The Casino is still a sink** for anyone who bets a lot: past lucky play every TapCoin bet loses 3 on average (slots, death roll, rock paper scissors). A death roll player breaks even at about 15,300 TapCoins bet a day (was about 4,100); above that the Casino takes TapCoins out, and the more they bet the more it takes: 1,040 a day at 50,000 bet (was 2,296). The exception is blackjack with best play: it loses only 0.57% at house odds, so its lucky play (+288) keeps such a player ahead on average up to about 53,000 TapCoins bet a day (was about 21,000). See the open question below.
- **No game is above 100% at house odds**: 97.0% for three games and 99.4% for blackjack's best play.
- **No way round the cap.** Betting more than the lucky part never pays more on average: in death roll, rock paper scissors (best of 1, 3 or 5) and slots with Lucky Respin, a day's expected gain is highest when each bet is exactly the lucky play left (death roll: +385 at 2,500, +290 at a 5,000 bet, +53 at 12,500), because the bigger the house part of a bet, the less its lucky part shifts the odds. Blackjack doubles and splits take their own lucky part from what is left (test_casino_lucky), and a Lucky Respin is only within lucky play, scaled by the lucky part of the bet. Duels between players don't count and are unchanged.

## For the developer

- DeathRoll.lua `DR.PAY_NUM, DR.PAY_DEN = 194, 100` (was 19, 10); RPS.lua `R.PAY_NUM, R.PAY_DEN = 194, 100`. `TCF.CASINO_LUCKY.pay_num = 210` (was 21; it is over the same denominator, now 100, so still 2.1x).
- Casino.lua `TCF.CASINO_LUCKY_CAP = 2500` (was 1000). `TCF.SLOT_PAY3.paw = 4`, `yarn = 7` (were 3 and 5).
- `TCF:CasinoHousePayText(game)` and `TCF:CasinoLuckyPayClause(game)` now work the "1.94" and "2.1" out of the pays of the game they are given (`TCF.DR` or `TCF.RPS`, so the two can be tuned apart), so the How to play steps and notes of death roll and rock paper scissors can't drift from the code. Every other text that states odds already read the code: the slots' "How it works" tooltip (pay table, 1 in N and "pays back about 97.0%"), the lucky lines (`TCF:CasinoLuckyText()` names `TCF.CASINO_LUCKY_CAP`), the stats line. Blackjack's rules text is unchanged (its rules are). No Compendium or Help page states Casino odds.
- `DR.Payout` and `R.Payout` round the whole win once. Before, the lucky part and the house part were rounded on their own, so a bet of 30 with 5 TapCoins of lucky play left paid 11 + 49 = 60 instead of 59.
- A game saved mid-play before the update (a death roll, a rock paper scissors tie) pays the new rate when it ends.
- Tests: test_casino (the pay table, 97.0% exactly, the same 29.1% hit rate), test_casino_lucky (2,500 a day in all four games, the 250,000 death roll paying 5,250 + 480,150, a day of big death rolls never above 2,750 from lucky play, the "2.1 times" lucky line), test_deathroll and test_rps (1.94x, the exact edge by bet, at least 2%, "1.94 times" in How to play, a win with a small lucky part rounded once, and rock paper scissors' text reading its own pay), test_econ_numbers (the 1.9.1 Casino numbers), test_testboosts (New day gives back the whole cap).
- Not changed: party death roll and rock paper scissors (even, no fee), blackjack rules, Lucky Respin's price, the bet limits.

## Open for the developer

- **Blackjack and the sink.** Lucky play at 2,500 makes a best-play blackjack player come out ahead on average up to about 53,000 TapCoins bet a day (+288 at 2,500, +245 at 10,000, +17 at 50,000; was ahead up to about 21,000). The other games turn into a sink at about 8,000 (slots) to 23,000 (best of 5 rock paper scissors) a day. Left as it is here because the brief asked for better odds, not worse, and every rule change for the house is small: the dealer hitting soft 17 takes about 0.2% off best play (about 99.2% back) and only moves that player's break-even to about 40,000 a day. If blackjack should be a sink at normal volumes, the cleaner lever is a smaller lucky part for blackjack (its lucky part pays 111.5%), not its house rules. Your call.
- **Card counting (older, not from this change).** The six-deck shoe is only reshuffled with a quarter left, the cards dealt are on screen (and the shoe's counts are in the saved file after a /reload), and bets go from 10 to half your TapCoins. With a house edge of only about 0.6%, a player counting cards with a big bet spread could beat it. A new shoe every hand (or every few hands) would end that; it changes how the game feels, so it is left for a later build.
