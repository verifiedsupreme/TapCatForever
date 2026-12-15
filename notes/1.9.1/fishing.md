# 1.9.1 fishing: auto fishing, and fishing by hand worth doing

## For players

- **Auto fishing.** Once your cat has learned Fishing it fishes by itself: a catch every minute, on any tab and while you're away (up to 24 hours, like the other professions). It is on from the start, with a big switch under the dock. Each catch pays Trade Gold right away (a share of what the fish pays by hand, so it grows with your business) and the fish goes in your Bag. When you come back, one line in chat says what your cat and Pip caught and found.
- **Pip, the Fishing Buddy.** The fishing buddy is now Pip, and he fishes on his own line beside your cat. Hiring and upgrading him costs a few minutes to a few hours of your cat's income plus some fish, and at Nat Pagle's Apprentice he catches a fish every 30 seconds. He now keeps his level when you sell your business. If you hired him before, he keeps his level.
- **Fishing by hand pays far more.** Click the big Cast button, then Reel in as the bobber splashes. Every catch pays seconds of your cat's income, and bites come quicker (1.5 to 4 seconds). Reel in while the gold ring shows for a Perfect: half again the pay, twice the skill and better odds of rare catches. Catches in a row build a streak, up to +30% a catch. Now and then a big one bites: click Reel in 3 times for 5 times the pay. While you fish by hand, auto fishing rests, and it turns back on when you leave the dock or after 30 seconds without a cast.
- **Catches that only come by hand.** Deviate Fish (anywhere), Winter Squid (Feralas and Azshara), and the very rare Old Ironjaw (from Stranglethorn Vale) and Old Crafty (Azshara). Your first Old Ironjaw and Old Crafty are mounted on the dock post, and two of each with 400 Stonescale Eel make Nat Pagle's Extreme Angler FC-5000, a fishing pole cosmetic at Fishing 300. Two new dishes: Savory Deviate Delight (Cooking 85, rare catches +50% for an hour) and Grilled Squid (Cooking 240, Adventure damage +12% for an hour). All the new fish are companion treats.
- **Riggle's Fishing Contest.** Once a day for your account: reel in 20 Speckled Tastyfish by hand (about 1 fish in 4 is one while the contest is on, so about 6 minutes) for 60 TapCoins and 10 Prize Tickets. On Sundays it is the Stranglethorn Fishing Extravaganza: 40 fish for 150 TapCoins and 25 Prize Tickets. Your first win brings the Weather-Beaten Fishing Hat, your 5th a Tastyfish Bobber, and your 15th the title "the Angler".
- **Fish in the Bag** sell for a small share of what they pay by hand, so the price grows with your business too.

## What was built (Fishing.lua, UI_Professions.lua)

The design (scratchpad fish/ mockup and model) was built as written, with these changes, each for a reason the code gave:

| Design | Built | Why |
|---|---|---|
| Pip's prices "in seconds of the cat's income" | seconds of income with Renown, the Monument and the Hall of Renown (TCF:FishFullIncome) | Catches pay GatherIncome seconds through EarnGold, which adds those multipliers, so both sides are seconds of the income that really comes in. GatherIncome alone would make Pip about 100 times cheaper at high Renown. |
| The first Old Ironjaw and Old Crafty are mounted | mounting is a flag; the fish still goes in the Bag | Otherwise the FC-5000 needs 3 of each (one on the post, two for the recipe); at Azshara Old Crafty is about 1 in 1,500 hand casts. |
| no pay given for the new catches | Speckled Tastyfish and Deviate Fish 12 s, Winter Squid 16 s, Old Ironjaw 30 s, Old Crafty 34 s | They replace a fish catch, so they pay about a fish. |
| Big one: 5 times the pay | 5 times the spot's better fish, no Perfect on top, no rare roll | As model2.py counted it (5x in place of the Perfect factor). |
| Mr. Pinchy's Bag price | 5% of 200 s, so 10 s | He needs some price; his wish is the real reward. |
| (dock sell buttons) | clicking Mr. Pinchy, Old Ironjaw or Old Crafty on the dock no longer sells 10 of them | They are rare recipe fish; the Bag still sells them. |
| FC-5000: 400 Stonescale Eel | 400 exactly | The recipe is added after Professions.lua's 1.6 cosmetic multiplier, which would have made it 16,000. |
| Auto turns Off when you cast | s.fish.auto is the player's choice (saved, default on); the rest while fishing by hand is not saved | So a reload or the offline catch-up never finds auto fishing switched off by a cast. The switch shows Off while it rests, and clicking it turns it back on. |
| The contest by server day | a new contest only on a later server day (Faire.lua's FaireNewDay), Sunday by the server's clock | The same rule as every other daily reward since 1.9.0: moving a clock or time zone gives nothing. |
| Offline line "721.0T" | FormatBig, so "721.00T" | The game's own number format. |
| (offline catch-up) | the loop guard is 5,000 catches a call (was 2,000) | 24 hours of Pip at 30 s is 2,880 catches; the old guard would have cut it short. |
| (Kitchen) | ingredients 12 to a row, dishes 14 px apart from 114 on one line each, the upgrades still at 384 | 23 ingredients and 17 dishes did not fit the 1.9.0 layout (15 dishes 17 apart from 128). |
| Scene 246 tall | 220 tall, the top of the sky cut (texcoords), so the dock and the cats keep their places | Room for the switch, Pip's row and the contest under it. |
| Two optional achievements | not added | Optional; the stats they would count (fishPerfect, contestWins) are kept, so they can come later. |
| Leaderboard | unchanged | It only shows the best Fishing skill. |

Fishing still opens after each sale only when this run's Trade Gold reaches 1Qa (open question 1 below), so auto fishing and Pip pause until then; Pip keeps his level.

### The numbers in the code

- Reel-in pay (seconds of income, before Renown): Smallfish 8, Longjaw 10, Bristle Whisker 9.5, Blackmouth 12, Mithril Head Trout 11, Rockscale Cod 14, Nightfin 12.5, Sunscale 15.5, Stonescale Eel 13.5, Whitescale 17, Old Boot 0.5.
- Auto catch (your cat every 60 s, Pip 120/90/60/45/30 s): 15% of that. Bag price: 5%.
- Timing: bite 1.5 to 4 s, splash 1.2 s, Perfect within 0.45 s (x1.5 pay, x1.5 rare odds, two skill rolls). Streak +3% a catch up to +30%; a miss, reeling too soon or 30 s without a cast ends it. Big one 1 in 30 casts, 3 clicks in 1.5 s, x5.
- Odds by hand: Mr. Pinchy 1/250, Message in a Bottle 1/90 (10 tickets twice a day, then the Jar), Angler's Finds 1/150 (Deviate 55, Winter Squid 25 from Feralas, Old Ironjaw 10 from Stranglethorn Vale, Old Crafty 10 in Azshara), junk 4%. Food luck applies.
- Odds for auto and Pip: Mr. Pinchy 1/2,000, bottles 1/667 (3 tickets for the Jar), junk 8%, no finds, no contest fish, a quarter of the skill-ups, no food luck.
- Pip: 120, 900, 3,600, 10,800 and 28,800 s of income, and 20 Smallfish, 100 Blackmouth, 200 Rockscale Cod, 300 Sunscale and 400 Whitescale. Never less than half the best income since learning Fishing (s.fish.bestInc).
- Contest: 20 Tastyfish (Sunday 40), 60 TapCoins and 10 Prize Tickets (Sunday 150 and 25), paid directly; while the goal is unmet 1 hand-caught fish in 4 is a Tastyfish. Wins: 1 hat, 5 bobber, 15 title.
- Saved: s.fish (per cat): spot, buddy, bp, ap, auto, bestInc, day (today's auto tally), hand (today's hand tally), trophies, baits, v191. db.fishContest (account): d, n, goal, won, sunday, wins, bobber. Stats: fishCaught (hand only, as before, for Catch of the Day), fishAuto, fishPerfect, fishBestStreak, contestWins.

### Measured in the real code

`python3 measure191.py 60` (scratchpad fish/): a hand bot an hour at each spot with three profiles, and three days of auto fishing at each spot. In x income (Trade Gold a second fishing over the cat's income a second, Renown and all), so the same at every stage.

Hand fishing (catches a minute, share Perfect):

| Spot | Relaxed (8.3/min, 10%) | Typical (12.2/min, 34%) | Sharp (14.5/min, 82%) |
|---|---|---|---|
| Goldshire Pond | 1.92x | 2.96x | 4.82x |
| Westfall Coast | 2.21x | 3.87x | 5.19x |
| Stranglethorn Vale | 2.63x | 4.14x | 5.85x |
| Feralas | 2.66x | 4.94x | 6.32x |
| Azshara | 2.98x | 4.82x | 7.06x |

Selling the fish adds about 0.1x. Every case is under the 8.4x of gathering clicks (1.9.0 notes) and under the measured 7.7x to 13.6x. Today's hand fishing pays about 0.0001x for the fish (design section 1), 0.14x with Mr. Pinchy's wish.

Auto fishing, share of income (three days, so Mr. Pinchy's 600-second wish averages out a little):

| Spot | Cat alone | Pip L1 | L2 | L3 | L4 | L5 | Cat + Pip L5 | Same, fish sold |
|---|---|---|---|---|---|---|---|---|
| Goldshire Pond | 2.3% | 1.5% | 1.4% | 2.6% | 3.0% | 4.4% | 7.2% | 9.3% |
| Westfall Coast | 3.2% | 1.2% | 1.6% | 2.5% | 3.3% | 5.2% | 7.9% | 10.4% |
| Stranglethorn Vale | 2.9% | 1.5% | 1.9% | 2.9% | 3.8% | 6.0% | 8.9% | 11.7% |
| Feralas | 3.4% | 1.6% | 2.2% | 3.2% | 4.8% | 7.2% | 10.1% | 13.4% |
| Azshara | 3.8% | 1.7% | 2.6% | 3.5% | 4.9% | 7.7% | 11.2% | 14.7% |

The design's model said 2.2% to 3.7% for the cat alone and 6.7% to 11.0% with Pip at level 5 (8.8% to 14.5% sold). Typical hand fishing at Azshara (4.82x) is about 43 times auto with Pip at level 5.

Skill 1 to 300 (five runs each, always at the best open spot): by hand with 35% Perfect 448 to 545 catches (about 40 minutes at 12.2 a minute; the design said 650 without Perfect's second roll); auto fishing alone 2,330 to 2,777 catches, so about 1.8 days with the cat alone and about 14 hours with Pip at level 5.

Renown, re-measured in the real code: `python3 tools/trade_sim.py --renown [--good | --casual] --days 90 --fish` (new in 1.9.1: the bot fishes at the best open spot, hires and upgrades Pip whenever it can and sells the fish Pip doesn't need next; it doesn't fish by hand), against the same run on 1.9.0 (no fishing: the old buddy was never worth buying):

| Player | Renown day 30 / 60 / 90, 1.9.0 | 1.9.1 | Earned by day 90, 1.9.0 / 1.9.1 | Fishing's share of all earned (auto and Pip + fish sold) | Pip levels 1 to 5 | Cooking in one run |
|---|---|---|---|---|---|---|
| Good (3 h a day, all clicks) | 44,754 / 89,525 / 179,057 | 45,073 / 180,613 / 180,613 | 608.88Qi / 691.79Qi (+13.6%) | 4.2% + 1.3% | days 13.0, 14.1, 16.0, 17.0, 18.0 | day 18.1, both |
| Casual (2 h a day, 30% clicks) | 11,593 / 50,054 / 100,968 | 11,851 / 51,173 / 102,413 | 76.74Qi / 99.39Qi (+29.5%) | 7.5% + 2.3% | days 22.1, 25.0, 26.0, 27.0, 28.0 | day 33.0 / day 30.0 |

Renown at day 90 is +0.9% (good) and +1.4% (casual). As the design predicted, the good player's 15th sale (a doubling) comes before day 60 (day 60: 180,613 against 89,525), then nothing more by day 90, so the day 90 Renown is about the same. The casual player reaches Cooking in one run 3 days sooner (the design said 1). Fishing's share is under the design's 11% upper bound because Fishing is closed after each sale until 1Qa is earned again, and early on Pip is still low.

Fish supply: the cat alone 1,440 catches a day from the start (the old Buddy L1 gave 720), with Pip L5 4,320 (the old maximum 2,880), about 92% fish. The sous-chef uses at most 4,320 ingredients a day.

## Files

- Fishing.lua: rewritten (pay, auto fishing, Pip, the mini-game, Angler's Finds and trophies, the contest, the hat and the FC-5000, the offline line, the test boosts and the daily reset).
- UI_Professions.lua: the dock (in its own block: the page builder is near Lua's 200 locals), the Help text, the Bag tooltip's fish price, the Kitchen layout and its two new ingredients.
- Bag.lua, Professions.lua: SellMatStack, MatBagTrim and SellMat sell through TCF:MatSaleValue.
- Cooking.lua: Savory Deviate Delight (85) and Grilled Squid (240). Their neighbours teach as before.
- CompanionTreats.lua: the five new fish as treats; new treats are never a companion's favourite, so nobody's favourite changed (checked against 1.9.0 for all companions).
- Compendium.lua (the hat's "how to get it"), MatLibrary.lua (where the new fish come from), Workshop.lua (the rare drops text), FaireData.lua and FairePouches.lua, UI_AdventureInfo.lua, TradeQuests.lua (wording).
- Art: Art/ui_ring.tga (the Perfect ring, tinted gold) and Art/ui_bobber_fish.tga (the Tastyfish Bobber), from tools/make_art.py ui_fish_bits(); ArtData.lua bounds. The hat and the FC-5000 reuse head_featcap and wpn_fishpole with their own colours. The trophies show the fish icons in a small wooden frame on the post. Icons: Speckled Tastyfish INV_Misc_Fish_09, Deviate Fish INV_Misc_Fish_10, Winter Squid INV_Misc_Fish_13, Old Ironjaw INV_Misc_Fish_32, Old Crafty INV_Misc_Fish_31, the hat INV_Helmet_31 (all in the 1.12 icon set; worth a look in the 1.15 client).

## Test tools

Boosts (group Fishing): an hour of auto fishing and Pip (in "All"), Pip to the next level, Fishing skill 300 (in "All"), today's contest won, the next cast is a big one, no Pip and tallies cleared. New day: the contest and both daily tallies start over.

## Tests

- tools/tests/test_fishing_191.py: auto, hand, saves, contest and the dock page (five fresh loads).
- Updated: test_companiontreats.py (33 treats, the new ones, no new favourites), test_raredrops.py (bottles and Angler's Finds), tools/test_harness.py (Pip's name on the dock, buying Pip with fish), test_merge180_review.py (the Kitchen's 17 dishes, 14 apart from 114).
- tools/trade_sim.py: --renown --fish (Renown with auto fishing and Pip, above).

## Open questions for the developer

1. Should Fishing stay learned through sales? Today it closes after each sale until 1Qa is earned again (minutes to about 2.5 hours online), and auto fishing and Pip pause with it. Pip keeps his level either way.
2. Is about 11% of income (14.7% with the fish sold) the right share for auto fishing with Pip at level 5? A lower option is 10% of the reel-in pay (about 7.5%).
3. The Bag price at 5% of the reel-in pay, against the old fixed fish prices.
4. The contest's TapCoins: 60 a day and 150 on Sundays is about +5% of a casual day's TapCoins.
5. Achievements for 100 Perfect reels and a first contest win: the stats are there if wanted.
