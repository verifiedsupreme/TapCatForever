# 1.9.1 fishing: auto fishing, and fishing by hand worth doing

## For players

- **Auto fishing.** Once your cat has learned Fishing it fishes by itself: a catch every minute, on any tab and while you're away (up to 24 hours, like the other professions). It is on from the start, with a big switch under the dock. Each catch pays Trade Gold right away (a share of what the fish pays by hand, so it grows with your business) and the fish goes in your Bag. When you come back, one line in chat says what your cat and Pip caught and found.
- **Pip, the Fishing Buddy.** The fishing buddy is now Pip, and he fishes on his own line beside your cat. Hiring and upgrading him costs a few minutes to a few hours of your cat's income plus some fish, and at Nat Pagle's Apprentice he catches a fish every 30 seconds. He now keeps his level when you sell your business. If you hired him before, he keeps his level.
- **Fishing by hand pays far more.** Click the big Cast button, then Reel in as the bobber splashes. Every catch pays seconds of your cat's income, and bites come quicker (1.5 to 4 seconds). Reel in while the gold ring shows for a Perfect: half again the pay, twice the skill and better odds of rare catches. Catches in a row build a streak, up to +30% a catch. Now and then a big one bites: click Reel in 3 times for 5 times the pay. While you fish by hand, auto fishing rests, and it turns back on when you leave the dock or after 30 seconds without a cast.
- **Catches that only come by hand.** Deviate Fish (anywhere), Winter Squid (Feralas and Azshara), and the very rare Old Ironjaw (from Stranglethorn Vale) and Old Crafty (Azshara). Your first Old Ironjaw and Old Crafty are mounted on the dock post, and two of each with 400 Stonescale Eel make Nat Pagle's Extreme Angler FC-5000, a fishing pole cosmetic at Fishing 300. Two new dishes: Savory Deviate Delight (Cooking 85, rare catches +50% for an hour) and Grilled Squid (Cooking 240, Adventure damage +12% for an hour). All the new fish are companion treats.
- **Riggle's Fishing Contest.** Once a day for your account: reel in 20 Speckled Tastyfish by hand (about 1 fish in 4 is one while the contest is on, so about 6 minutes) for 60 TapCoins and 10 Prize Tickets. On Sundays it is the Stranglethorn Fishing Extravaganza: 40 fish for 150 TapCoins and 25 Prize Tickets. Your first win brings the Weather-Beaten Fishing Hat, your 5th a Tastyfish Bobber, and your 15th the title "the Angler".
- **Fish in the Bag** sell for a small share of what they pay by hand, and each fish's price is set when you catch it. Fish you caught before 1.9.1 sell at their old price.
- **Messages in a Bottle** you reel in still pay 10 Prize Tickets twice a day. After that they go to your Ticket Jar, and once the Jar is full for the day they pay nothing more (auto fishing's and Pip's still pay 20 TapCoins, like every idle reward). Mr. Pinchy bites 1 in 400 casts by hand (was 1 in 250), because casts are quicker now: an hour at the dock finds about as many as before.

## What was built (Fishing.lua, UI_Professions.lua)

The design (scratchpad fish/ mockup and model) was built as written, with these changes, each for a reason the code gave:

| Design | Built | Why |
|---|---|---|
| Pip's prices "in seconds of the cat's income" | seconds of income with Renown, the Monument and the Hall of Renown (TCF:FishFullIncome) | Catches pay GatherIncome seconds through EarnGold, which adds those multipliers, so both sides are seconds of the income that really comes in. GatherIncome alone would make Pip about 100 times cheaper at high Renown. |
| The first Old Ironjaw and Old Crafty are mounted | mounting is a flag; the fish still goes in the Bag | Otherwise the FC-5000 needs 3 of each (one on the post, two for the recipe); at Azshara Old Crafty is about 1 in 1,500 hand casts. |
| no pay given for the new catches | Speckled Tastyfish and Deviate Fish 12 s, Winter Squid 16 s, Old Ironjaw 30 s, Old Crafty 34 s | They replace a fish catch, so they pay about a fish. |
| Big one: 5 times the pay | 5 times the spot's better fish, no Perfect on top, no rare roll | As model2.py counted it (5x in place of the Perfect factor). |
| Mr. Pinchy's Bag price | 5% of 200 s, so 10 s | He needs some price; his wish is the real reward. |
| (dock sell buttons) | clicking Mr. Pinchy, Old Ironjaw, Old Crafty, Deviate Fish, Winter Squid or Speckled Tastyfish on the dock never sells 10 of them | Rare, or the only way to cook a dish or win the contest; the Bag still sells them. |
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

### After the review

| Found | Changed |
|---|---|
| Hand fishing doubled 1.9.0's TapCoins and Strongboxes an hour (bottles past the 2 a day pay 20 TapCoins each once the Jar is full; Mr. Pinchy kept 1 in 250 with quicker casts and Perfect odds) | Those bottles still go to the Jar but pay nothing once it is full; Mr. Pinchy 1 in 400 by hand. Measured below. |
| The Perfect window was about 0.5 s (the ticker's count is 0, then 0.25), longer at a low frame rate; sharp players with luck went over 8.4x | The mini-game keeps real time: the splash is stamped with GetTime and a reel compares the clock, the bite wait and the splash's end too. A reel after the splash has ended is a miss even if the ticker hasn't noticed. The dock's gold ring uses the same age. |
| Fish priced at today's income grew in value while kept | The price is set when the fish is caught (s.matBank); older fish sell at their 1.9.0 price; dishes keep their fish's price |
| Free auto fishing for every cat raised the idle TapCoins and Strongboxes per cat | Auto and Pip odds lowered to 1 in 3,000 (Pinchy) and 1 in 1,000 (bottles), so a cat with Pip at level 5 finds what 1.9.0's buddy at level 5 did |
| The sous-chef turned fish into dishes worth their old fixed price | A dish takes its fish's Bag prices with it |
| "Pip, Nat Pagle's Apprentice" over Pip's head ran into your cat | It reads "Pip, level 5", centred over him; the full title stays on his row and in his tooltip |
| Switching auto fishing on with a line in the water flipped back within a tick | The click holds until your next cast (TCF.fishAutoKeep) |
| Bait was used on big ones, and a contest Tastyfish could replace a baited fish | The contest roll comes first; a big one or a Tastyfish uses no bait |
| One click sold 10 of the rare cooking fish | Deviate Fish, Winter Squid and Speckled Tastyfish join Mr. Pinchy and the trophies: no sale by a click on the dock |
| Two lines after being away showed the same Trade Gold | The professions line says "in all, fishing included" after the fishing line |
| The dock's OnUpdate set textures and texts every frame | It only sets what changed |
| Old buddy levels become Pip for free | Kept as designed; open question 5 |
| A tall hat on your cat, such as a wizard hat, went behind the auto fishing box at the top left of the scene | The box sits at the bottom left, over the dock's legs, so nothing on the scene covers your cat's or Pip's hat |

### The numbers in the code

- Reel-in pay (seconds of income, before Renown): Smallfish 8, Longjaw 10, Bristle Whisker 9.5, Blackmouth 12, Mithril Head Trout 11, Rockscale Cod 14, Nightfin 12.5, Sunscale 15.5, Stonescale Eel 13.5, Whitescale 17, Old Boot 0.5.
- Auto catch (your cat every 60 s, Pip 120/90/60/45/30 s): 15% of that. Bag price: 5%, set when the fish is caught (below).
- Timing, in real time (GetTime): bite 1.5 to 4 s, splash 1.2 s, Perfect within 0.45 s (x1.5 pay, x1.5 rare odds, two skill rolls). Streak +3% a catch up to +30%; a miss, reeling too soon or 30 s without a cast ends it. Big one 1 in 30 casts, 3 clicks in 1.5 s, x5. Bait is not used on a big one or a contest Tastyfish.
- Odds by hand: Mr. Pinchy 1/400, Message in a Bottle 1/90 (10 tickets twice a day, then the Jar, and nothing once the Jar is full), Angler's Finds 1/150 (Deviate 55, Winter Squid 25 from Feralas, Old Ironjaw 10 from Stranglethorn Vale, Old Crafty 10 in Azshara), junk 4%. Food luck applies.
- Odds for auto and Pip: Mr. Pinchy 1/3,000, bottles 1/1,000 (3 tickets for the Jar, 20 TapCoins once it is full), junk 8%, no finds, no contest fish, a quarter of the skill-ups, no food luck. With Pip at level 5 that is 4,320 catches a day, so 1.44 Pinchies and 4.3 bottles a day: what 1.9.0's buddy at level 5 found in its 2,880.
- Pip: 120, 900, 3,600, 10,800 and 28,800 s of income, and 20 Smallfish, 100 Blackmouth, 200 Rockscale Cod, 300 Sunscale and 400 Whitescale. Never less than half the best income since learning Fishing (s.fish.bestInc).
- Contest: 20 Tastyfish (Sunday 40), 60 TapCoins and 10 Prize Tickets (Sunday 150 and 25), paid directly; while the goal is unmet 1 hand-caught fish in 4 is a Tastyfish. Wins: 1 hat, 5 bobber, 15 title.
- The Bag price: each catch adds 5% of its reel-in pay at that moment's income to s.matBank[key] = { n, v } (per cat). Selling sells the priced fish first, at their average (never under the fixed value), and the rest at the fixed MAT value, as in 1.9.0 (fish caught before 1.9.1, fish from anything else). Fish used for anything else (cooking, Pip, recipes, treats) leave the rest at the same average. Cooking moves the fish's prices into the dish (TCF:CookKnown), so a dish sells for at least what its fish would have.
- Saved: s.fish (per cat): spot, buddy, bp, ap, auto, bestInc, day (today's auto tally), hand (today's hand tally), trophies, baits, v191. s.matBank (per cat): the Bag prices above. db.fishContest (account): d, n, goal, won, sunday, wins, bobber. Stats: fishCaught (hand only, as before, for Catch of the Day), fishAuto, fishPerfect, fishBestStreak, contestWins.

### Measured in the real code

Hand fishing, re-measured after the review with the game's real timing: `python3 fixrev/hand.py 240` (scratchpad fixrev/; 4 hours a profile at each spot). The 4-a-second ticker fires every 16 frames at 60 fps (0.267 s, Core.lua drops the remainder) and always passes 0.25; the mini-game now keeps real time (GetTime), and the player reacts from the tick that shows the splash. Profiles: reaction 0.35 to 1.3 s, 6% slow, 1.5 s to recast (relaxed); 0.2 to 0.9 s, 3%, 0.8 s (typical); 0.15 to 0.5 s, 1%, 0.4 s (sharp). In x income (Trade Gold a second fishing over the cat's income a second, Renown and all), so the same at every stage. Fish are not sold.

| Spot | Relaxed (9.5/min, 12% Perfect) | Typical (13.6/min, 35%) | Sharp (16.4/min, 82%) | Sharp, Feast and Elixir luck |
|---|---|---|---|---|
| Goldshire Pond | 2.00x | 3.41x | 5.03x | 5.39x |
| Westfall Coast | 2.31x | 4.00x | 5.76x | 5.82x |
| Stranglethorn Vale | 2.70x | 4.72x | 6.68x | 6.63x |
| Feralas | 2.87x | 5.10x | 7.60x | 7.52x |
| Azshara | 3.23x | 5.64x | 7.84x | 8.21x |

Every case is under the 8.4x of gathering clicks (1.9.0 notes) and under the measured 7.7x to 13.6x. Mr. Pinchy's wish makes 4 hours noisy by about 0.2x. Today's hand fishing pays about 0.0001x for the fish (design section 1), 0.14x with Mr. Pinchy's wish.

Before the review's fixes (the same script on the first build): the Perfect check read the ticker's count, which is 0 and then 0.25 for the first two ticks of the splash, so the window was about 0.53 s, not 0.45. Typical players got 45% Perfect, sharp ones 97%, and sharp with luck reached 8.67x at Azshara (8.24x without), over the ceiling. The first build's own measure191.py stepped the mini-game by 0.05 s, so it missed this. A cast's wait for the bite also counts real time now, so a recast can't get a head start on the ticker.

A script that reels by itself (an OnUpdate bot; the addon's functions are reachable from a macro) gets about 20.6 catches a minute and 97% Perfect: 6.6x at the Pond and 10.6x at Azshara, 11.2x with luck. The addon can't tell a script from a click; gathering clicks have the same weakness.

TapCoins and chests from hand fishing (fixrev/coins.py: 10 hours at Azshara, today's two full bottles used, the Ticket Jar full, real timing):

| Player | 1.9.0 | 1.9.1 first build | 1.9.1 now |
|---|---|---|---|
| Typical, no luck | 154 TapCoins, 0.8 chests, 2.6 Pinchy an hour | 242, 0.9, 3.3 | 20, 0.8, 2.4 |
| Sharp, no luck | 162, 1.3, 3.1 | 365, 1.8, 5.5 | 30, 0.7, 2.8 |
| Typical, Feast and Elixir luck | 669, 4.3, 11.0 | 1,100, 4.8, 14.9 | 75, 3.3, 8.8 |
| Sharp, Feast and Elixir luck | 765, 5.0, 11.6 | 1,596, 8.6, 25.7 | 112, 5.6, 15.2 |

Chests are the Adventurer's Strongboxes from Mr. Pinchy's wish (1 in 3 wishes; another 1 in 3 is 25 TapCoins). Almost all of 1.9.0's TapCoins an hour were bottles past the 2 a day turning into 20 TapCoins each once the Jar was full: those now pay nothing, so a long session at the dock pays Trade Gold, not TapCoins. Mr. Pinchy at 1 in 400 keeps his rate an hour close to 1.9.0's (sharp players with luck find about a third more, because Perfect reels and luck multiply).

Auto fishing and Pip, TapCoins and chests a day for one cat at Azshara (fixrev/autocoins.py, 30 days, the Jar full): 1.9.0's buddy at level 5 88 TapCoins and 0.40 chests; the first 1.9.1 build 129 and 0.73 (cat and Pip at level 5) and 42 and 0.30 (cat alone); now 84 and 0.47, and 28 and 0.20. So a cat with Pip at level 5 finds what a 1.9.0 cat with its buddy at level 5 did, and the free auto fishing adds about a third of that for every cat that has learned Fishing.

Auto fishing, share of income (the first build's measure191.py in scratchpad fish/, three days at each spot and level, so Mr. Pinchy's 600-second wish averages out a little):

| Spot | Cat alone | Pip L1 | L2 | L3 | L4 | L5 | Cat + Pip L5 | Same, fish sold |
|---|---|---|---|---|---|---|---|---|
| Goldshire Pond | 2.3% | 1.5% | 1.4% | 2.6% | 3.0% | 4.4% | 7.2% | 9.3% |
| Westfall Coast | 3.2% | 1.2% | 1.6% | 2.5% | 3.3% | 5.2% | 7.9% | 10.4% |
| Stranglethorn Vale | 2.9% | 1.5% | 1.9% | 2.9% | 3.8% | 6.0% | 8.9% | 11.7% |
| Feralas | 3.4% | 1.6% | 2.2% | 3.2% | 4.8% | 7.2% | 10.1% | 13.4% |
| Azshara | 3.8% | 1.7% | 2.6% | 3.5% | 4.9% | 7.7% | 11.2% | 14.7% |

The design's model said 2.2% to 3.7% for the cat alone and 6.7% to 11.0% with Pip at level 5 (8.8% to 14.5% sold). After the review's lower auto odds for Mr. Pinchy (his wish is part of auto's pay), fixrev/auto.py (10 days) gives: Goldshire Pond 2.14% for the cat alone and 6.32% with Pip at level 5 (8.41% sold), Azshara 3.61% and 10.98% (14.52% sold); an hour online at Azshara 3.63%. Typical hand fishing at Azshara (5.64x) is about 51 times auto with Pip at level 5.

Skill 1 to 300 (five runs each, always at the best open spot): by hand with 35% Perfect 448 to 545 catches (about 35 to 40 minutes at 13.6 a minute; the design said 650 without Perfect's second roll); auto fishing alone 2,330 to 2,777 catches, so about 1.8 days with the cat alone and about 14 hours with Pip at level 5.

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
- Bag.lua, Professions.lua: SellMatStack, MatBagTrim and SellMat sell through TCF:MatSaleTake (the price set at the catch). Professions.lua: the "While you were away your professions earned" line says "in all, fishing included" when the fishing line came first.
- Faire.lua, FaireData.lua, FairePouches.lua: hand-reeled bottles past the 2 a day pay no Jar overflow TapCoins (AddTickets' noCoins).
- Cooking.lua: Savory Deviate Delight (85) and Grilled Squid (240). Their neighbours teach as before. A cooked dish takes its fish's Bag prices with it.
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
3. The Bag price at 5% of the reel-in pay, set when the fish is caught. The first build priced every fish in the Bag at today's income, which made a pile of fish a store of value that grew with the business: holding every fish for 90 days and selling just before a sale was worth 62 hours of income in one click for the good player (3.1% of all earned, against 1.3% selling as caught), and a 1.9.0 save's fish pile became hours to days of income at once. Now each fish keeps the price of its catch, fish from before 1.9.1 sell at their old fixed price, and a dish keeps its fish's price. The alternative was fixed fish prices (fish then pay almost nothing in the Bag).
4. TapCoins. The contest's 60 a day and 150 on Sundays is about +5% of a casual day's TapCoins. Hand-reeled bottles past the 2 a day no longer turn into 20 TapCoins each once the Ticket Jar is full; in 1.9.0 that was about 130 TapCoins an hour of hand fishing (600 with Feast and Elixir luck), so anyone who farmed it loses it. If that feels harsh, a small amount (say 5 TapCoins a bottle) would still keep a long session from beating a playing day. Auto fishing's bottles still pay 20 once the Jar is full: a cat with Pip at level 5 makes 84 TapCoins and 0.47 Strongboxes a day like 1.9.0's buddy at level 5, and every cat that learned Fishing gets about 28 TapCoins and 0.2 Strongboxes a day from free auto fishing.
5. Old buddy levels: a 1.9.0 save keeps its buddy's level as Pip's, through sales too. In 1.9.0 the buddy cost 2M to 2.5B Trade Gold (under a second of income once Fishing opens), so most players with Fishing open will have Pip at level 5 for free; a new player pays about 44,000 seconds of income with Renown (about 12 hours) and 1,020 fish. The design chose this on purpose (no refund either way). The other option is to cap old saves at level 2 and say so in What's new.
6. Achievements for 100 Perfect reels and a first contest win: the stats are there if wanted.
