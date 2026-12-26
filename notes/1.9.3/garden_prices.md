# 1.9.3 garden prices: the garden, First Aid and Cooking follow the cat's income

The developer: "the gardening is fucked on prices cause like the gardeners cost in the millions but we're
already in the billions by the time we get there."

## For players

- Plots, Bramble's ranks and the six garden upgrades cost a few minutes to a few hours of your cat's income, never
  less than the old price. The buttons show the price, and the tooltip says how much of your income it is ("about
  20 minutes of your cat's income").
- They stay when you sell your business, like Pip: plots, what grows in them, each plot's seed, the upgrades and
  Bramble's ranks. A sale still closes Herbalism until this run earns 1B Trade Gold again, and the garden waits
  until then. Anything you own now is kept.
- The field medic, the cloth contract and Steady Hands (First Aid), and the sous-chef and the Spice Rack (Cooking)
  work the same way: priced in your income, kept through a sale.
- Seeds cost and harvests pay seconds of your cat's income, so the garden pays about the same share of your gold all
  game long. A seed always costs less than one herb from it pays.
- Herbs sell in the Bag for a quarter of what their harvest paid, set when they were picked (like fish). Potions take
  1.2 times their herbs' price with them, dyes half. Rare herbs are priced when found too (Black Lotus is worth 1.33
  Icecaps, as before). Herbs, potions and dyes from before 1.9.3 sell at their old price.

## The problem (measured on 1.9.1, scratchpad garden/sim, the trade_sim --renown --fish model, seed 12345)

Herbalism opens when a run's Trade Gold reaches 1B. Players: casual 2 h a day clicking 30% of it, good 3 h a day
clicking all of it. "Income" is the full income: GatherIncome x FishGoldMult (Renown, Monument, Hall, town), what
Pip's prices use; it leaves out clicks (about 20% of all gold for the casual player, 55% for the good one).

| Profession | Player | Opens | Income then | +7 days | +30 days |
|---|---|---|---|---|---|
| Herbalism | casual | day 0.08 | 576M/h | 126B/h | 4.22Qa/h |
| Herbalism | good | day 0.04 | 589M/h | 770B/h | 50.9Qa/h |
| First Aid | casual | day 13 | 1.03T/h | 115T/h | 3.39Qa/h |
| First Aid | good | day 8 | 1.28T/h | 950T/h | 17.3Qa/h |
| Cooking | casual | day 26 | 745T/h | 2.18Qa/h | 64.3Qa/h |
| Cooking | good | day 15 | 780T/h | 3.97Qa/h | 144Qa/h |

The 1.9.1 prices in time of that income (casual / good):

| Price | First opening | +7 days | +30 days |
|---|---|---|---|
| Bramble Apprentice 500,000 | 3 s / 3 s | 0.01 s / 0.002 s | about 0 |
| Bramble Master 5B | 8.7 h / 8.5 h | 2.4 min / 23 s | 0.004 s / 0.0004 s |
| All 9 plots 590M | 62 min / 60 min | 17 s / 2.8 s | about 0 |
| Enchanted Soil 500M | 52 min / 51 min | 14 s / 2.3 s | about 0 |
| Whole garden 6.88B | 11.9 h / 11.7 h | 3.3 min / 32 s | 0.006 s / 0.0005 s |

- First Aid's three upgrades (38M) cost 0.13 s / 0.11 s of income when it opens; Cooking's two (13M) 0.00006 s.
- A sale took the whole garden (and First Aid's and Cooking's upgrades), so every run bought it again, for seconds of
  income late in the game.
- Garden pay was fixed, so it was 20% to 84% of all gold from about day 3 to day 10 and under 1% after day 20
  (casual: 8% day 2, 45% day 4, 84% day 7, 26% day 10, 10% day 14, 0.6% day 30; good: 18%, 53%, 11%, 1.9%, 1.7%,
  0.03%). It roughly doubled the casual player's Renown at day 30 (26,419 against 11,851 with no garden).

Variants measured (60 days each):

| Variant | What | Casual Renown day 30 / 60 | Good Renown day 30 / 60 |
|---|---|---|---|
| 1.9.1 | fixed prices, reset on sale | 26,419 / 52,966 | 61,217 / 123,480 |
| no garden | | 11,851 / | 45,073 / |
| A | income prices, kept, pay never under 1.9.1's | 36,326 / 72,696 | 84,591 / 169,203 |
| A2 (built) | income prices, kept, pay in seconds of income | 26,376 / 53,136 | 48,233 / 97,635 |
| B2 | income prices, reset on sale | 7,305 / | |

- B2 makes the garden a tax: each run's rebuy cost 4 to 14% of that run's gold and the garden paid back about 5%.
- A keeps the early garden at 20 to 60% of all gold and pays forever once kept: +37% Renown.
- A2: the whole garden is bought in runs 0 to 1 (days 1 to 2), about 12B, about 12 hours of income then. The garden is
  2 to 7% of all gold from day 2 on (casual: 5.2% day 30, 4.9% day 60; good: 3.2% and 2.9%). Seeds are 0.1 to 0.2%
  of each run's gold. Casual pace is unchanged; the good player loses today's early boost (about 20% behind at
  day 30) and stays above the no-garden pace. Total earned by day 60: casual 18.17Qi (17.02Qi on 1.9.1), good 191Qi
  (239Qi). Pip, for comparison: about 12.4 hours of income, pays 7 to 11%.
- A2 did not model Bag sales of herbs (with them, up to x1.25 on the garden's share) or key presses (GardenTap).

## The rules (built)

Every price: max(fixed 1.9.1 price, seconds x price income), whole Trade Gold.
Price income: max(full income now, 0.5 x the best full income since the part opened). The best is kept in the
part's own state (s.garden.bestInc, s.aid.bestInc, s.cook.bestInc), raised in that profession's tick, and kept through
a sale, so a sale never makes a price cheap (Fishing's rule for Pip).

| Item | Seconds | Fixed floor | Income where the time price takes over |
|---|---|---|---|
| Plot 4 | 60 | 60,000 | 3.6M/h |
| Plot 5 | 120 | 180,000 | 5.4M/h |
| Plot 6 | 240 | 540,000 | 8.1M/h |
| Plot 7 | 420 | 1.62M | 13.9M/h |
| Plot 8 | 600 | 4.86M | 29M/h |
| Plot 9 | 900 | 14.6M | 58M/h |
| Plot 10 | 1,200 | 43.7M | 131M/h |
| Plot 11 | 1,800 | 131M | 262M/h |
| Plot 12 | 2,700 | 394M | 525M/h |
| Bramble Apprentice | 300 | 500,000 | 6M/h |
| Bramble Journeyman | 1,200 | 5M | 15M/h |
| Bramble Expert | 3,600 | 50M | 50M/h |
| Bramble Artisan | 7,200 | 500M | 250M/h |
| Bramble Master | 14,400 | 5B | 1.25B/h |
| Rain Barrel | 120 | 100,000 | 3M/h |
| Compost | 900 | 2M | 8M/h |
| Alchemy Lab | 1,800 | 10M | 20M/h |
| Greenhouse | 3,600 | 20M | 20M/h |
| Moonwell | 5,400 | 200M | 133M/h |
| Enchanted Soil | 7,200 | 500M | 250M/h |
| Hire a Field Medic | 300 | 1M | 12M/h |
| Cloth Contract | 600 | 5M | 30M/h |
| Steady Hands | 1,200 | 20M | 60M/h |
| Hire a Sous-Chef | 600 | 3M | 18M/h |
| Spice Rack | 1,200 | 10M | 30M/h |

- The whole garden: plots 2.2 h, Bramble 7.4 h, upgrades 5.3 h, 14.9 h of income in all (1.9.1: 11.7 to 11.9 h at
  first opening, seconds later on). First Aid 35 minutes, Cooking 30 minutes.
- Kept through a sale: the garden (plots, crops, each plot's seed, upgrades, Bramble's ranks, the best income),
  First Aid's and Cooking's upgrades. First Aid's bandage queue and the sous-chef's next dish still start over.
- Seeds and herbs: a herb pays HerbPaySecs(seed) x GatherIncome (before Renown; EarnGold adds it), with GatherIncome
  never counted under 1,000 a second. HerbPaySecs = (0.08 / 450) x (0.5 + 0.5 x (index - 1) / 25) x grow seconds:
  Peacebloom 0.0053 s, Mageroyal 0.030, Kingsblood 0.141, Sungrass 0.51, Dreamfoil 1.15, Icecap 1.94. A seed costs
  HerbPaySecs x (1.9.1 seed price / 1.9.1 herb gold) x the full income (with Renown), so always under one herb's pay
  (Peacebloom seed 0.0040 s, Icecap 1.02 s). A full garden (12 plots, skill 300, Artisan, Greenhouse, speed x3.75,
  Icecap) pays about 8% of gathering income (the offline test measures 7.7% after seeds).
- Bag prices (Fishing.lua TCF:MatBankAdd): a harvest prices its herbs at 25% of their pay then (1.9.1's sd[6] / 4
  ratio). MatSaleValue sells Herbalism's priced goods (herbs, potions, dyes) at their own price with no fixed floor;
  fish and dishes keep the floor (1.9.1). Without this an early Icecap would sell for its fixed 37.5M, about 37 s of
  income on day 3, against 1.94 s of harvest pay.
- Potions and dyes carry their inputs' Bag price (Professions.lua TCF:Craft): a potion 1.2 times, a dye batch half,
  the same ratios as their fixed values (Alchemy.lua, Dyes.lua), so a brew from old herbs is worth what it was.
  A Crystal Vial's extra potion still never sells.
- The fixed values (TCF.AddMat) stay, since Alchemy, Dyes, Satchel, Gear and CompanionTreats price from them at load.
  Cloth and spices stay fixed (supplies with no Trade Gold of their own;
  bandages and dishes sell below their inputs, so nothing loops).

- Rare herbs (review): priced when found, TCF:RareHerbSalePrice = fixed value / the top seed's fixed value x the top
  seed's Bag price now (Black Lotus 1.33 Icecaps = 0.65 s of gathering income, Wildvine 0.065 s, Swiftthistle
  0.0026 s). Kept at the fixed 50M, a Black Lotus was worth more than the whole garden's harvests in the first days:
  a full Sungrass garden at 300K a second (about day 1 to 2) picked 92 in 22 hours, worth 19% of income against 6%
  for the harvests, and Sungrass beat Icecap. Priced, the same Black Lotus are worth 0.08% of income. Black Lotus
  from before 1.9.3 sell at the fixed value.
- Seeds cost whole Trade Gold (rounded up), like the other prices.
- Goods packed for a party invite (review): Provisions.lua takes their Bag prices with them and gives them back if
  the party doesn't set out. Before, the goods came back with no price, which was harmless for fish and dishes (they
  have the fixed floor) but would have turned cheap potions back into their fixed value. A hold saved before 1.9.3
  comes back as before.
- Picking by hand with Bramble (review): Bramble picks a ripe crop at the next tick (a quarter of a second), and he
  now stays through every sale, so a cat with Bramble could hardly pick a plot by hand again (Green Paws, the Trade
  Quest, counts only hand picking; before 1.9.3 each run started without him). With Bramble hired, the watering
  click that ripens a crop now picks it by hand. The plot's tooltip says so.

## Texts

- Upgrade buttons, Bramble's button, the plot to buy and the seed buttons show the price now (TCF.GoldStr).
- Tooltips: "Cost: 1.20B (about 20 minutes of your cat's income)" (TCF:IncomeCostText, left out for a cat earning
  under 1,000 a second), "It stays when you sell your business." / "Bought. It stays when you sell your business.",
  the seed's "A harvest pays X per herb" (with Renown) and "Seeds and harvests follow your cat's income."
- The Renown page: the garden is no longer in what a sale resets; "the garden, Pip, the medic and the sous-chef" are
  in what you keep. The Herbalism guide says the prices follow the income and the garden stays.
- The Bag tooltip of herbs, rare herbs, potions and dyes says what one sells for now (the priced ones first, with
  Renown) and that herbs are priced when they are picked; it used to show the fixed value.

## Test boosts (TestTools, group Garden)

- Garden: Bramble to the next rank
- Garden: every plot and upgrade
- Garden: prices at an income of 1T a second (sets the best income seen, so the garden, First Aid and Cooking price at 1T a second or more)
- Garden: no plots past 3, no upgrades, no Bramble, best income cleared

## Tests

tools/tests/test_garden_prices.py (prices, pay, keep, offline, text), tools/tests/test_herbalism.py (a sale keeps the
garden; digging up pays the seed's price now).

## Open questions

1. A2 cuts the early garden (day 3 to 10: from 20 to 84% of all gold to 2 to 7%). Casual Renown is unchanged by day
   30; the good player is about 20% behind 1.9.1. One knob softens it: TCF.HERB_TOP_SHARE (0.10 / 450 makes a full
   garden 10% of gathering income).
2. First Aid and Cooking are kept through a sale too; if they should keep resetting, halve their seconds.
3. Key presses water the garden (TCF:GardenTap, 0.3 x speed x 3 with the Rain Barrel a press, capped at 20 presses
   a second). The sims count none. At one press a second the garden grows about 1.9 times as fast, so a full garden
   pays about 15% of gathering income while you play; at 3 a second about 30%. Like Pip's hand fishing, playing pays
   more than being away. Left as it is.
