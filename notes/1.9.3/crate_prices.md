# 1.9.3 crate prices

**Final (the developer's choice): the gentler step, Strongbox 900 and Heroic Cache 2,750 TapCoins; the Guild Supply Crate stays 2,500 Guild Marks.** The measurements below were made for 1,000 and 3,000; at 900 and 2,750 every "fewer chests a week" figure is about half as large (a casual week buys about a sixth fewer than 1.9.0, a regular one about a tenth fewer than 1.9.1).

The developer: "we should prob make crates a bit more expensive now that the quests are giving more". Asked which,
both: the Shop's chests and the Quartermaster's Guild Supply Crate. "A bit": a fair rise, not a shock.

## The new prices

| What | Where | 1.8.0 | 1.9.0 to 1.9.2 | 1.9.3 | Rise |
|---|---|---|---|---|---|
| Adventurer's Strongbox | Shop, Chests and the Featured banner | 450 TapCoins | 800 | **900** | +12.5% |
| Heroic Cache | Shop, Chests and the Featured banner | 1,600 TapCoins | 2,500 | **2,750** | +10% |
| Guild Supply Crate | Guild Quartermaster, any rank | 2,000 Guild Marks | 2,000 | **2,500** | +25% |

Unchanged: the Quartermaster's weekly Heroic Cache (600 Guild Marks, one a week for the account) and Darkmoon Deck
Box (800), every chest you earn (still free), what each chest and crate holds, and the chests that are never sold
(Dungeon Chest, Raider's Hoard, the old Cat Treat Pouch).

Why these numbers:
- A quarter more at most, the same step as the Strongbox, so it reads as "a bit", not 1.9.0's +78% / +56%.
- Round prices. The Heroic Cache stays about three Strongboxes' worth (2,750 against 3 x 900 = 2,700; it was 3.1).
- For the heavy player, whose week grew most, a week's TapCoins buys about as many chests as in 1.9.0 again
  (below). That is the one profile the weekly tiers made richer.
- A new player still gets a chest in minutes and buys one in under half an hour of tapping (below).

## Measured: TapCoins a week, then and now

`tools/faire_balance.py`'s sim (83df507's text, through the real code) played on the 1.9.0 release (cdd690a) and
on 1.9.1 (83df507), 13 weeks, seeds 1, 2 and 3, the developer's tap rates on both (casual 12,000 taps on 5 days,
regular 18,000 on 6, heavy 25,000 on 7), Faire Regular picked every week (the scripts are in the session scratchpad,
`prices/measure.py` and `prices/analyze.py`). Each week is the TapCoins earned in it, three-seed average:

| Profile | Week | 1.9.0 | 1.9.1 | Change | Weekly quest 1.9.0 / 1.9.1 |
|---|---|---|---|---|---|
| Casual | 1 | 57,547 | 51,380 | -11% | 50,000 / 40,000 (tier 1) |
| Casual | 4 | 57,738 | 50,389 | -13% | |
| Casual | 12 | 57,122 | 47,381 | -17% | |
| Regular | 1 | 60,857 | 65,341 | +7% | 50,000 / 50,000 (tier 2) |
| Regular | 4 | 61,095 | 61,004 | 0% | |
| Regular | 12 | 61,063 | 61,548 | +1% | |
| Heavy | 1 | 73,555 | 98,485 | +34% | 50,000 / 70,000 (tier 3) |
| Heavy | 4 | 73,663 | 95,691 | +30% | |
| Heavy | 12 | 73,661 | 95,489 | +30% | |

Week 1 is higher on 1.9.1 for everyone because the raised Faire prizes pay most while the Album's first copies
come in (casual draws: about 4,700 TapCoins in week 1, about 900 by week 12). The weekly quest is most of every week
(about 70% to 90%).

The sim leaves out level-ups (levels 2 to 60 pay 10,620 TapCoins, once for each class), work orders (about 12
TapCoins an order: about 300 a casual week, 1,000 a heavy one), real WoW bosses, TapCoins in chests, gear sales,
the Casino and the Goldsmith's Exchange (up to 5,000 a week). None of them changed in 1.9.1, so they move the
totals, not the comparison.

So "the quests are giving more" is true for the heavy player (+30% a week), about even for the regular player and
not for the casual one: 1.9.1's tier 1 pays 40,000 where 1.9.0's weekly paid 50,000 (notes/1.9.1/weekly_titles.md
chose that), so a casual week is about 15% smaller.

## What a week buys

A week's TapCoins (above) divided by the price, if every TapCoin went on one kind of chest:

| Profile | Week | Strongboxes 1.9.0 (800) | 1.9.1 at 800 | 1.9.3 at 1,000 | Heroic Caches 1.9.0 (2,500) | 1.9.1 at 2,500 | 1.9.3 at 3,000 |
|---|---|---|---|---|---|---|---|
| Casual | 1 | 72 | 64 | 51 | 23 | 21 | 17 |
| Casual | 4 | 72 | 63 | 50 | 23 | 20 | 17 |
| Casual | 12 | 71 | 59 | 47 | 23 | 19 | 16 |
| Regular | 1 | 76 | 82 | 65 | 24 | 26 | 22 |
| Regular | 4 | 76 | 76 | 61 | 24 | 24 | 20 |
| Regular | 12 | 76 | 77 | 62 | 24 | 25 | 21 |
| Heavy | 1 | 92 | 123 | 98 | 29 | 39 | 33 |
| Heavy | 4 | 92 | 120 | 96 | 29 | 38 | 32 |
| Heavy | 12 | 92 | 119 | 95 | 29 | 38 | 32 |

- Heavy: about 95 Strongboxes or 32 Heroic Caches a week at the new prices, against 92 and 29 in 1.9.0: back to
  1.9.0's (+4% and +8%) instead of 30% more.
- Regular: 20% fewer Strongboxes and 17% fewer Heroic Caches a week than now, since their week didn't grow.
- Casual: 20% fewer than now and about a third fewer than in 1.9.0, since their week shrank in 1.9.1 as well.
- Still cheap next to a week: a Strongbox is 1% to 2% of a week's TapCoins, a Heroic Cache 3% to 6%, so even a
  casual player can buy several a day.

## Free chests players already get

From the same sim, a week (three seeds, 13 weeks; the clock's every-5th Adventure drop, expeditions, the weekly tiers,
Commissions, deck turn-ins):

| Profile | Strongboxes | Heroic Caches |
|---|---|---|
| Casual | 6.5 (1.9.0: 6.5) | 0.4 (0.4) |
| Regular | 11.4 (10.4) | 0.8 (0.8) |
| Heavy | 37.5 (36.5) | 3.4 (2.3) |

On top: Professor Paleo's deck raises (a Heroic Cache each, about 27 a year casual and 46 to 53 heavy, measured in
notes/1.9.1/faire_levels.md), the Quartermaster's weekly Heroic Cache (600 Guild Marks), levels 5, 10, 15 ... (a
Strongbox, a Heroic Cache every 20th), class achievements, zone clears and the Discord thank you (3 Heroic Caches).
The heavy player already opens far more free chests than bought ones (a whole week's TapCoins is about 95 bought
Strongboxes against about 38 free ones a week), so the price mostly matters to the casual and regular player who
buys one now and then for its gear.

## A new player's first chest

A brand new account tapping at 5 a second through the real `T:Tap` (its TapCoins, XP, level-ups and tap
achievements) and the login treat, nothing else (`prices/newplayer.py`; the result is the same on every seed):
- The first free Strongbox comes at level 5, after about 2 minutes.
- 800 TapCoins after 14.4 minutes, **1,000 after 22.4 minutes**. A Shop Strongbox now takes 8 more minutes of
  tapping alone; the daily quests (TapCoins x3 since 1.9.0) and Adventure bring it sooner.
- 2,500 after 77 minutes, **3,000 after 100 minutes**. By then the cat is close to level 20, whose level-up
  gives a free Heroic Cache.

test_crate_prices checks the free Strongbox first and the Shop's price within the first half hour.

## Guild Marks

Every point of guild reputation a work order gives is one Guild Mark, and nothing about that changed in 1.9.1
(GuildMarks.lua, ProfDepth.lua and Commissions.lua have the same reputation numbers as 1.9.0). Measured through the
real order board, 3,000 orders each (`prices/marks.py`): about 60 marks an order early (first spot, no
specialization), 127 mid (third spot, a specialization, rare finds) and 173 late (every spot).

| Profile | Orders a week (the sim's play days) | Marks a week | Crates a week at 2,000 | At 2,500 |
|---|---|---|---|---|
| Casual (mid) | 25 (5 a day, 5 days) | about 3,200 | 1.6 | 1.3 |
| Regular (mid) | 42 (7 a day, 6 days) | about 5,300 | 2.7 | 2.1 |
| Heavy (late) | 84 (12 a day, 7 days) | about 14,500, plus Commissions (150 / 400 / 1,000 a part brought) | 7.3 | 5.8 |

What did change in 1.9.1 is Master Artisan: 1.9.0's goal was 15 work orders a week; 1.9.1's tiers are 20, 40 and
75 (up to 12 a day count). A player who picks it for its TapCoins now fills up to five times the orders, about 2,500
to 13,000 marks a week instead of about 1,900 to 2,600. The crate is the Quartermaster's one good you can buy without
end (the Enchanting formulas end at their last rank), so it is where those extra marks go once the one-time goods are
bought: the weekly Heroic Cache 600 and Deck Box 800, Formula: Protection Potions 1,500, the tabard 3,000 marks and
2,500 TapCoins, Formula: Greater Protection Potions 4,000, the Standing Order 5,000, Pattern: Ward Charms 6,000, the
banner 8,000, the two effects 12,000 each and the companion 40,000 marks and 150,000 TapCoins. Their prices stay.

The crate holds about half an hour of the cat's best spot and one lower spot (both grow with the spots it owns),
a 30% chance at a rare find and 15% at its daily material, which is unchanged: at 2,500 marks it is about 20 mid
orders' marks instead of 16.

## What else TapCoins buy

The Daily Wares (Rare 1,000, Epic 3,000, Legendary 12,500), Shop cat skins (3,600 to 30,000), ability ranks (about
72,000 to train one class fully), companions (50,000 to 1,000,000), Dye Vats (2,500, 40,000, 150,000), New Stock
(200 up to 3,200), bounty rerolls, the Quartermaster's TapCoin goods and the Casino. None of these change. A dearer
chest only makes chests a smaller share of a week; it doesn't crowd anything else out.

Next to the Daily Wares: the Strongbox now costs what a Rare item there does (1,000) and the Heroic Cache what an
Epic does (3,000); in 1.9.0 each chest was cheaper than its Ware. The Ware gives that rarity for certain but comes
once a server day (New Stock aside); the chest is the one you can keep buying, Rare or better 45% of the time
(Strongbox) or Epic or better 46% (Heroic Cache), and still holds gear for your level 90% of the time, which the
Wares don't.

## Checked

- Quests and achievements give chests, never a chest's TapCoin price, so the weekly tiers, daily quests, class
  achievements and Treasure Hunter / Loot Goblin (open 10 and 100 chests) are untouched.
- Lucky play (the Casino's 1,000 TapCoins of lucky odds a day) has nothing to do with chests and is untouched
  (test_casino_lucky passes).
- There is no buy-ten button for chests or crates: the Shop opens one chest a click, and the Quartermaster sells
  crates one a click ("Buy as many as you like"). test_crate_prices buys ten in a row of each and checks they cost
  exactly ten prices and the eleventh is refused.
- Where the prices show: Data.lua `TCF.CHESTS` cost and GuildMarks.lua `TCF.QM_PRICES.crate` are the only places
  they are set. The Shop's chest cards and the Featured banner (UI_Shop.lua) read `ch.cost`, and the
  Quartermaster's row, tooltip and refusal read `g.marks`, so all of them say 1,000, 3,000 and 2,500. No other player
  text states them. The 1.9.0 patch notes and What's new entries keep the 1.9.0 prices as history.

## Test boosts

- Cat: "TapCoins 1 short of a Strongbox" (`chestshort`) and "TapCoins for 1 Heroic Cache" (`chestheroic`), to see the
  Open buttons off and on at the prices.
- Guild Marks: "Marks for 1 supply crate" (`gmcrate`) and "Marks 1 short of a supply crate" (`gmcrateshort`).

## Tests

- New: tools/tests/test_crate_prices.py. The three prices and what stays (the weekly Heroic Cache 600, the Deck
  Box 800, only two chests sold); for each chest one TapCoin short buys nothing, exactly enough buys one, ten in a
  row cost exactly ten prices and the eleventh is refused, a chest from the bag is free; the never-sold chests can't
  be bought; the Shop's cards and banner show 1,000 and 3,000 and switch off and on at the prices and their Open
  buys at the new price; the crate one mark short is refused with "You need 2,500 Guild Marks (you have 2,499).",
  exactly enough buys it and gives materials and no TapCoins, ten cost 25,000 marks; the Quartermaster's row (red
  when short, gold and Buy on when not) and tooltip; the four boosts; a new account's free Strongbox comes first and
  the Shop's price within half an hour of tapping. It fails on 83df507 (the old prices).
- Updated: test_econ_numbers (Strongbox 1,000, Heroic Cache 3,000, a Strongbox for 1,000), test_heroic_cache (3,000),
  test_shop (the banner's price and what it takes), test_guildmarks (the crate 2,500; the older save now has 10,000
  reputation, so its quarter, 2,500 marks, still buys a crate right away).

## For the developer

The rise is the same for everyone, but 1.9.1's weekly tiers only made the heavy week bigger. At these prices a
heavy player's week buys about what it did in 1.9.0, a regular player's a fifth less and a casual player's about a
third less than in 1.9.0. If that is more than "a bit" for casual players, a gentler step is Strongbox 900 and
Heroic Cache 2,750 (+12.5% and +10%): heavy stays about 15% above 1.9.0, regular about 10% below now, casual
about 10% below now. Either is one line in Data.lua and test_crate_prices / test_econ_numbers / test_heroic_cache /
test_shop.
