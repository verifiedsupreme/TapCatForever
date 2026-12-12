# TapCoin economy: proposal for approval

You asked for three things: weekly quests that are really worth doing (about 50k), higher prices on a few things, and bigger TapCoin payouts so players feel richer. This page gives every change as a number for you to approve or strike out. Nothing in the code has changed yet.

All "today" numbers are for 1.8.0 (the remove-games branch). Live v1.7.16 pays half on daily bounties and the weekly quest (400 instead of 800), and it has no Darkmoon Faire (Purse, Coffer, draws), no Weekly Commissions and no Goldsmith's Exchange at all, so live players will notice even bigger jumps: most of the "today" column below is itself new in 1.8.0.

Two kinds of player are used throughout:
- **Casual**: about 1.5 hours a day, 5 days a week. Does the three bounties, a little Adventure, taps along, and sends an expedition now and then.
- **Active**: 3-4 hours every day. Keeps both expedition slots busy, does all three Weekly Commissions and uses the Goldsmith's Exchange.

---

## 1. Where TapCoins come from today

| | Casual, per play day | Active, per day |
|---|---|---|
| Income that repeats (not counting the weekly quest) | **~1,000** | **~2,800** |
| Weekly quest (800 a week) | ~160 | ~115 |
| One-time income in the first months (achievements, level-ups, first zone clears, Monument tiers) | ~400 | ~1,000 |
| **Total early on** | **~1,550** | **~3,900** |

**Casual player's top sources:** the three daily bounties (~310), Sayge's deck draws (~110), tapping (~100), Silas's Purse (100), the Time-Lock Coffer (~75), solo expeditions (~50) and the daily login treat (~30). The Darkmoon Faire (bounties, Purse, Coffer, draws, Professor Paleo) is about 60% of what a casual player earns.

**Active player's top sources:** the Goldsmith's Exchange (460-714, capped at 5,000 a week), solo expeditions (250-500), Weekly Commissions (~357), daily bounties (~300), tapping (~300), selling the business (~150 in the first month) and deck draws (~140).

**One problem:** the Casino's lucky odds let anyone win from the house at about +15% per death roll or rock paper scissors bet (55% to win, paid 2.1x) until they are **50,000 ahead that day**. That is about 18-50 times a normal day. Two things make it worse than the cap suggests: the cap is only checked when a bet is placed, so the last bet can be as big as half your TapCoins and overshoot it by that much (Casino.lua:104, DeathRoll.lua:429, RPS.lua:164); and "that day" is the computer's clock (Casino.lua:95), so moving the clock gives a fresh day of lucky odds. Unless it is fixed, higher prices just send everyone to the Casino. Section 3 fixes this.

---

## 2. Weekly quests: 50,000 TapCoins

### What exists today
There is exactly one weekly quest per account. It is picked at random each Tuesday from these four:

| Weekly quest | Goal | Pays today (1.8.0) | Live v1.7.16 |
|---|---|---|---|
| Tireless Tapper | 100,000 taps | 800 | 400 |
| Dungeon Delver | 100 Adventure bosses | 800 | 400 |
| Seasoned Adventurer | 300 Adventure enemies | 700 | 350 |
| Master Artisan (only if a cat has a trade) | 15 work orders | 800 | not in live |

It also gives a free Strongbox, 50 Prize Tickets and a roll for the rare Quest-Giver Cat skin. At 800, the weekly is only about 13% of a casual player's week. It barely registers.

### Proposal
**Every weekly quest pays a flat 50,000 TapCoins.** The Strongbox, 50 tickets and the skin roll stay. The weekly stops using the Faire's x2 bounty multiplier, so the 50,000 is exactly 50,000.

| Weekly quest | Goal now | Proposed goal | Pays | What a casual player does |
|---|---|---|---|---|
| Tireless Tapper | 100,000 taps | **25,000 taps** | **50,000** | Taps along while playing. At about one press a second, that is roughly 4-5 play days. 100,000 took a casual player about 18 days, which made it impossible in a week. |
| Dungeon Delver | 100 Adventure bosses | 100 (no change, but see the note below) | **50,000** | About an hour of Adventure: the balance sim's Auto-advance run gets about 100 boss kills an hour. It fills by itself on the first play day. |
| Seasoned Adventurer | 300 enemies | 300 (no change, but see the note below) | **50,000** | 15-40 minutes of Adventure, which runs by itself whenever the player is logged in (the sim: about 470 kills an hour on Auto-advance while levelling, 1,200-1,500 an hour at a zone's own level). It fills by itself on the first play day. |
| Master Artisan (only if a cat has a trade) | 15 work orders | 15 (no change) | **50,000** | About 4 days of filling orders |
| **New: Faire Regular** | n/a | **Fill Silas's Purse on 4 days this week** (all three bounties claimed) | **50,000** | Do the three dailies on 4 days. This is the one every player can always do. |

**Recommended rule change: the player picks one each Tuesday.** With 50,000 riding on it, a random pick that hands a casual player Tireless Tapper during a busy week would feel unfair. On Tuesday the player chooses one of the weekly quests they can do (Master Artisan only shows when a cat has a trade), and only that one pays. The simpler fallback is to keep the random pick and allow one free weekly reroll. The Faire Regular quest needs no new counter: Silas's Purse already keeps an account-wide count that only goes up (FaireBounties.lua:259, `purses`), which is the kind of counter the quest system uses, and Purse days already follow the server's clock. It is the safest "anyone can finish this" choice.

**Note on effort (needs your call).** Adventure runs on its own whenever the player is logged in (Core.lua:1995), so Dungeon Delver and Seasoned Adventurer are done within the first hour of the week, while Tireless Tapper (25,000 taps, about 7 hours of key presses) and Faire Regular take about 4 play days. If players pick, almost everyone will pick an Adventure one, and the 50,000 becomes "be logged in for an hour". To make every choice about 4 casual play days, either raise the Adventure goals a lot (kill and boss rates differ several times between levels, so one number fits nobody well) or replace both with one fight-time quest, "Fight in Adventure for 6 hours this week", on the existing `advFight` counter that the Battle Hardened daily already uses (the same effort at every level). Confirm with the sim.

All goals should be confirmed with one run of the balance sim before shipping.

### Must fix before a 50,000 weekly ships: the week follows the computer's clock
The quest week is worked out from `time()` and `date()`, the computer's clock (Quests.lua:59-65), and a new weekly is rolled whenever the stored week differs from it in either direction (Quests.lua:306-318); a finished one is paid out on the spot. Moving the clock forward or back and reloading gives a fresh weekly each time, and the Adventure ones finish in under an hour. At 800 that was a small leak; at 50,000 it is about 50,000 an hour. The Goldsmith's Exchange already does this right: its week comes from the realm's weekly reset on the server's clock and only ever moves forward (Monument.lua:229-250). The weekly quest needs the same, and so do the Weekly Commissions (Commissions.lua:309) and the Faire Week punch card (Faire.lua:281, 304), which use the same week key. This is required, not optional. When the key changes, the saved one (a "YYYYMMDD" Tuesday string today) must be carried over to the new format, so the first login after the patch doesn't count as a new week and reset this week's weekly and Commissions halfway through.

**Already in the game and kept:** a finished weekly that nobody claims is paid automatically at the Tuesday reset, so a casual player who forgets still gets it.

### Once per account (recommended), not per character
The weekly is already once per account: it lives in the account's saved quests, and the cats have been account-wide since 1.6.0. **Keep it that way.** If it were per character, every alt would collect 50,000 a week. With up to about 50 characters on an account, that is millions a week and the whole economy breaks. Per character would also reward logging in alts rather than playing. Commissions, the Exchange, bounties and level-up rewards are all per account for the same reason.

---

## 3. Pay out more

The aim is that players see more coins **often**, through bigger taps, bigger daily treats and bigger bounty payouts, without any one source swamping the rest. The weekly quest is the one intended exception.

| Source | Now | Proposed | Change per day, casual | Change per day, active |
|---|---|---|---|---|
| Tapping | 1 coin per 50 taps | **1 coin per 25 taps** (the 10-taps-a-second limit stays) | +100 (100 → 200) | +300 (300 → 600) |
| Daily login treat | 15 + 3 per streak day (18-45) | **50 + 10 per streak day (60-150)** | +55 (25 → 80; the streak restarts after the 2 rest days, so it averages day 3) | +105 (45 → 150) |
| Daily bounties | the template's coins x2 (30-220, ~100 each) | **x3 (45-330, ~150 each)** | +155 (310 → 465) | +150 (300 → 450) |
| Silas's Purse | 100 | **150** | +50 | +50 |
| Time-Lock Coffer | 50 / 75 / 75 | **75 / 100 / 100** | +25 | +25 |
| Solo expeditions | success pays 50% of the trip's coins, failure 10% | **75% / 15%** (x1.5) | +25 (50 → 75) | +185 (375 → 560) |
| Party expeditions | 10 an hour | **15 an hour** | 0 | +10 |
| Weekly Commissions | 300 / 700 / 1,500 | **450 / 1,050 / 2,250** (x1.5; the courier goes up too, section 4) | +10 | +179 (357 → 536) |
| Real WoW dungeon and raid bosses | 5 / 10 per boss | **15 / 30** | +30 (15 → 45) | +80 (40 → 120) |
| Work orders | 25 / 20 / 10 per order type | **50 / 40 / 20** | +20 | +90 |
| Coins inside chests | Strongbox 3-8 or 80-150, and so on | **double every range** | +15 | +40 |
| Selling found gear | ilvl x 0.05 to x 3 by quality | **double** | +10 | +35 |
| Ticket Jar overflow | 10 per event once the Jar is full | **20** | 0 | +80 |
| Level-ups (once per class and level) | 10 + 2 x level (130 at 60) | **25 + 5 x level (325 at 60)** | +60 while levelling | +150 while levelling |
| **Casino lucky odds** | until you are 50,000 ahead of the house that day (checked only when a bet is placed; the day is the computer's clock) | **1,000 a day, for real: lucky odds pay only on the part of a bet that fits under what is left of the 1,000 (the rest of the bet plays at house odds), and the day comes from the server's clock** | caps a 50,000-a-day exploit | same |

**Left as they are:** account and class achievements, first zone clears, Monument tiers, selling the business, Sayge's draws and Professor Paleo (both are limited by Prize Tickets, and the Faire's ticket balance is tuned), duplicate salvage values, and the **Goldsmith's Exchange at 5,000 a week**.

### New totals

| | Today (1.8.0) | Proposed |
|---|---|---|
| Casual, regular income per play day | ~1,000 | **~1,500** (+50%) |
| Casual, weekly quest | 800 | **50,000** |
| **Casual, a normal week (5 play days)** | **~5,800** | **~57,500** |
| Active, regular income per day | ~2,800 | **~4,150** (+47%) |
| Active, weekly quest | 800 | **50,000** |
| **Active, a normal week** | **~20,500** | **~79,000** |

One-time income on top (achievements, first clears, levelling) stays about the same, except level-ups, which pay about 2.5 times as much.

### Sanity checks
- **Faire:** about 55% of casual regular income, down from about 60%. Bounties are still the biggest daily source, but tapping, the login treat and expeditions catch up.
- **Exchange:** 5,000 a week was the biggest single weekly source. It becomes a nice extra for late-game players, about 14% of an active player's regular income. Don't raise it.
- **Casino:** with lucky odds capped at 1,000 a day, the Casino is worth less than a casual day's regular income, but only with both parts of the fix in section 3. Just lowering the number to 1,000 does not do it: someone saving 500,000 for a companion could still place one lucky 250,000 bet a day, worth about +39,000 on average, and moving the computer's clock would still bring lucky odds back. Above the cap, house odds (1.9x) make it a real sink, and bigger balances mean bigger bets, so the sink grows with income.
- **Biggest non-weekly source for an active player:** tapping and the Exchange (~600 each), then expeditions (~560) and Commissions (~536). Nothing dwarfs the rest.
- **The weekly is deliberately huge.** It is about 85% of a casual player's week and about 63% of an active player's week. That is what "really worth it" means at 50,000. It also explains the price choices in section 4.

---

## 4. Up the price on a few things

How to read it: a casual player now earns about **1,500 a play day** and about **57,500 a week** with the weekly. Prices were chosen so that a repeatable item is a decision rather than a reflex, and so that big items take one to several weeklies. Cheap starter items stay cheap.

| Item | Now | Proposed | Why |
|---|---|---|---|
| Daily Wares: Rare cosmetic | 500 | **1,000** | Was bought on sight. Now about two-thirds of a casual day. |
| Daily Wares: Epic cosmetic | 1,500 | **3,000** | About 2 casual days without the weekly |
| Daily Wares: Legendary cosmetic | 5,000 | **12,500** | Would be pocket change after a weekly. Salvage stays 1,000. |
| Shop cat skins: Rare (9 skins) | 1,800-2,500 | **3,600-5,000** (x2) | About 2-3 casual days each |
| Shop cat skins: Epic/Legendary (7 skins) | 6,000-12,000 | **15,000-30,000** (x2.5) | The top skin is about half a weekly. All 7 cost about 146,000 per cat (was 58,500). The Skin of the Day 20% off scales with it. |
| Adventurer's Strongbox | 450 | **800** | A repeatable sink that was far too cheap (an active player could open 6 a day) |
| Heroic Cache | 1,600 | **2,500** | The main repeatable sink. It stays affordable daily for active players (about 1.6 a day). |
| Shop "New Stock" reroll | 50, 100, 200, 400, 800, then 1,600 | **200, 400, 800, 1,600, then 3,200** | The first rerolls were nearly free |
| Daily bounty reroll | first free, then 100 each | **first free, then 100, 250, 500 (stays at 500)** | Bounties now pay ~150, so a flat 100 swap is a no-brainer |
| Dye Vat: Two-Tone | 20,000 | **40,000** | A save-up, about 5 weeks of casual regular income or most of a weekly |
| Dye Vat: Prismatic | 75,000 | **150,000** | A save-up, about 3 weeklies |
| Weekly Commission courier | 750 / 1,250 / 2,000 | **1,125 / 1,875 / 3,000** | Keeps the courier costing more than the commission pays, as designed |
| Satchel Quartermaster refill | 50 | **200** | A token fee nobody noticed |

### Kept cheap on purpose (starter items)
Daily Wares Common (60) and Uncommon (180), the Common/Uncommon shop skins (300-800), the racial heritage piece (600), the Basic Dye Vat (2,500), the first Profession Bags, class abilities and the Battle Satchel pockets. These are what a new player buys in the first days, and alts buy the skins again for each cat.

### Left alone on purpose
- **Companion cats (50,000-1,000,000), Companion Stroll (250,000) and beds.** With a 50,000 weekly they turn into a natural "spend your weekly" ladder: a house cat is one weekly, a tiger or lion 3-7 weeklies, and the top cats 8-20 weeklies. Today the top tier is out of reach (about 3 years for a casual player at ~5,800 a week); after this change it is about 4 months. That is the long chase it was meant to be. All 50 companions still total 14.6 million.
- **Lucky Respin (100,000).** It only works while lucky odds last, and that window shrinks to 1,000 a day. See the risks.

### Things players already bought
Nothing is taken away and nothing is charged again. Once-per-account items (Dye Vats, companions, the Stroll) and skins a cat already owns stay owned. The new price only applies to items not yet bought, so an alt's cat pays the new skin price. Repeatable buys (chests, rerolls, refills, couriers) simply cost more from the patch on. The old companion refund table has its own fixed amounts, so it is not affected.

---

## 5. Existing balances: do nothing (recommended)

**Recommendation: no change to anyone's balance and no one-time bonus.**
- Prices only rise on items not yet bought, so existing coins are not devalued against anything a player owns.
- Saved coins were earned under the old rates. A catch-up gift would add inflation on day one, right when the new prices start to matter.
- The new income shows up within days through bigger taps, bigger dailies and the login treat, and the first 50,000 weekly arrives within a week. That is a better "wow" than a flat gift.
- Some balances are large because of Casino lucky-odds farming. A bonus scaled to anything would reward that.

**One fix belongs here.** A quest's reward is saved when the quest is created. Without a fix, this week's weekly would still pay 800 after the patch. **At login, raise an unclaimed current weekly to 50,000.** Anyone who already claimed this week's weekly gets the new amount next Tuesday. Releasing on or just after a Tuesday reset keeps this edge case small. Daily bounties refresh every day, so they sort themselves out.

---

## 6. Risks

1. **Old prices inflate.** Everything not raised in section 4 gets relatively cheaper: Common/Uncommon cosmetics and skins, abilities, bags, beds and companions. That is intended for starters. Companions become a weeks-long goal instead of a years-long one, so expect a burst of companion purchases. If that feels too fast, raise only the top tier (400,000-1,000,000) later.
2. **The weekly dominates.** At about 85% of a casual week, missing it feels bad. Picking the quest, goals a casual player can finish in about 4 play days, the always-available Faire Regular, and the existing auto-pay at reset all soften this. Watch for players who only log in for the weekly.
3. **The Exchange cap against the new income.** 5,000 a week stays. It goes from the biggest weekly source to an extra, so late-game players may pile up Trade Gold with less to turn it into. That is acceptable. Don't raise the cap to compensate, or the Exchange becomes a second weekly.
4. **Achievements that count coins earned.** Pocket Change (1k), Fat Coin Purse (10k) and Goblin Tycoon (100k, pays 5,000) will all be reached within about 2 weeks, since the weekly counts toward coins earned. Big Spender (spend 5k) is trivial. If you want new tiers (1 million, 10 million earned), give them a title or cosmetic rather than coins, so the faucet doesn't grow. Casino winnings are already kept out of coins earned and spent, so the Casino can't farm these.
5. **Leaderboard.** The shared leaderboard does not send TapCoins at all (it shares taps, levels, achievement count, zones, Trade Gold and Monument numbers), so nothing there jumps. New coin achievements would add to everyone's achievement count the same way. The developer view shows each player's coins, so expect those numbers to look about 10 times bigger.
6. **Casino lucky-odds cut.** Without the two code fixes in section 3 (lucky odds only up to what is left of the daily 1,000, and the server's day), the cut does not hold: bigger balances from the weekly mean bigger half-stack lucky bets. Players who bought Lucky Respin for 100,000 lose most of its value, since it only works during lucky odds. Either accept that (it still works within the daily 1,000) or offer owners a 100,000 refund and retire it. Your call. Death roll and rock paper scissors between players are transfers, so bigger balances only mean bigger stakes between friends.
7. **Level-up rewards aren't retroactive.** They are paid once per class and level, so players whose cats are already 60 see none of the raise. That fits "do nothing to balances".
8. **Tests and sims to update.** The faire_balance sim's target of about 700 TapCoins a casual play day, weekly-claim tests that expect 800, and the harness rule that chest coins stay under 10% of a day. That rule gets easier, since income grows as much as chest coins. Also any test that pins shop, chest or reroll prices.
9. **Repeatable sinks still grow with income.** The Heroic Cache, Strongbox and rerolls cost more but stay buyable every day. A player swimming in weeklies has the Heroic Cache, top skins for all 9 cats (about 146,000 each) and companions to spend on, so coins shouldn't pile up with nothing to buy.
