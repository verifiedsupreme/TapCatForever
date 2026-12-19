# 1.9.1 weekly quest tiers and the title picker

Two requests from the developer. Looking at the weekly picker: "25000 tapping times is nothing lol" and "i can get
that in one session". Asked how the weekly targets should work, they chose "Tiers, pay more": each weekly quest has
three tiers and pays more at each tier you reach. And: "we need a way to change the cats title right now its just
static based on its level or something".

## For players
**Weekly quests have three tiers.** Every weekly quest now has three goals, and each one pays when you reach it and
claim it: 40,000 TapCoins, 25 Prize Tickets and an Adventurer's Strongbox for tier 1, then 10,000, 25 tickets and
another Strongbox for tier 2, then 20,000, 50 tickets and a Heroic Cache for tier 3, up to 70,000 TapCoins in a week.
Tier 1 is a good week for anyone; tier 3 is a real stretch. Tireless Tapper is 50,000, 100,000 and 160,000 taps,
Adventurer's Week 7, 14 and 36 hours of fighting (up to 6 hours a day count), Faire Regular Silas's Purse on 4, 6 and 7
days, Master Artisan 20, 40 and 75 work orders (up to 12 a day count), and Claim Foreman a crate and then two half
crates. Every quest asks about as much of your week, so pick the one you enjoy. The picker shows all three tiers of
every quest, and the quest row shows which tier you are on ("Tier 2 of 3: 61,240 / 100,000 taps") over a bar marked at
each tier. A tier you reach but don't claim is paid at the weekly reset (Claim Foreman's crates need you to hand them
over). If you picked your weekly before the update, it keeps its progress and its old goal and pay as tier 1, and if
you already claimed it, tiers 2 and 3 are still open this week.

**Choose your cat's title.** Click Change next to your cat's title in the window (or the title itself) to see every
title in the game, grouped by where it comes from: level titles, the Darkmoon Faire, profession sets, crafting guilds, fishing,
the Hall of Renown, the Monument and the Weekly Commissions. Pick any title you have earned and all your cats show it;
the ones you haven't earned yet are grey and say how to get them. Your level title is the first choice and stays the
default, and any level title one of your cats has reached can be picked too. Your party sees the title you choose.

(Short What's new lines: "Weekly quests have three tiers, and you claim each one when you reach it: up to 70,000 TapCoins,
100 Prize Tickets and a Heroic Cache." and "Choose your cat's title: click Change next to it in the window.")

## Weekly tiers

### The tiers (Quests.lua, TradeQuests.lua, MineTrade.lua)
| Weekly | Tier 1 | Tier 2 | Tier 3 | 1.9.0 |
|---|---|---|---|---|
| Tireless Tapper (`taps`) | 50,000 taps | 100,000 | 160,000 | 25,000 |
| Adventurer's Week (`advWeek`, 6 hours a server day at most) | 7 hours | 14 hours | 36 hours | 6 hours (`advFight`) |
| Faire Regular (`purses`) | 4 days | 6 days | 7 days | 4 days |
| Master Artisan (`ordersWeek`, 12 orders a server day at most) | 20 orders | 40 orders | 75 orders | 15 orders (`ordersFilled`) |
| Claim Foreman (`mineCrate`) | a crate | a half crate | a half crate | a crate |

| Pay (`TCF.WEEKLY_TIERS`) | TapCoins | Prize Tickets | Chest | In all |
|---|---|---|---|---|
| Tier 1 | 40,000 | 25 | Adventurer's Strongbox | 40,000, 25 tickets |
| Tier 2 | 10,000 | 25 | Adventurer's Strongbox | 50,000, 50 tickets |
| Tier 3 | 20,000 | 50 | Heroic Cache | 70,000, 100 tickets |

1.9.0 paid 50,000, 50 tickets and a Strongbox for one goal. No Faire multiplier, once per account, as before. Tier 1
is below 1.9.0's 50,000 as asked; a regular week's tier 2 is exactly 1.9.0's 50,000. (The first build paid 30,000 /
20,000 / 20,000, which took a casual week 36% below 1.9.0's; 40,000 / 10,000 / 20,000 keeps regular and heavy weeks
where they were and halves the casual drop.)

**How the goals were set: the same week on every weekly.** Each tier is set so the same player reaches it on every
weekly, counted in the days of their week. The profiles (tools/faire_balance.py) say what a play day does:

| Profile | Play days | Taps a day | Fighting a day | Work orders a day | Faire Regular |
|---|---|---|---|---|---|
| Casual | 5 | 12,000 (about 40 minutes) | 1.5 hours | 5 | 5 Purses |
| Regular | 6 | 18,000 (about an hour) | 2.5 hours | 7 | 6 Purses |
| Heavy | 7 | 25,000 (one session) | 8 hours (6 count) | 12 | 7 Purses |

- Taps: the developer taps 25,000 in one session; at a steady 5 a second (the harness counts up to 20 a second and pays
  TapCoins on 10) that is about 1.4 hours, so the heavy day is one such session. Tier 1, 50,000, is two of those
  sessions, never one; a casual player gets it on the 5th play day. Tier 2, 100,000, is the regular player's 6th day.
  Tier 3, 160,000, is the heavy player's session on 6 or 7 days (the first build's 250,000 needed 10 sessions a week
  and the heavy sim never got there).
- Hours: Adventure runs whenever the game is logged in, so the weekly counts fight time on its own counter,
  `db.stats.advWeek`, at most `TCF.ADV_WEEK_DAY_CAP` (6 hours) a server day (`TCF:QuestAdvWeekTick`, called from
  `AdvTick` next to `advFight`; only a later server day starts the day's count over, `TCF.FaireNewDay`, so moving the
  clock back gives nothing). Tier 1 is the casual 1.5 hours on 5 days, tier 2 the regular 2.5 hours on 6 (the first
  build's 20 hours needed 3.3 a day), and tier 3 needs 6 days at the cap, so leaving the game running can't fill it.
- Purses: 4 / 6 / 7, as the developer suggested: one Purse a play day, so the profile's play days.
- Orders: every crafting cat has its own board (3 orders, more with Guild Ties, a filled one back in 15 minutes), so an
  account with several crafting cats and a full bank could fill 20 orders in one sitting. Master Artisan now counts on
  `ordersWeek`: work orders filled (`TCF:QuestOrderTick` from `TCF:FillOrder`), at most `TCF.ORDERS_WEEK_DAY_CAP` (12) a
  server day, so tier 1 takes two days or more. Materials still set the pace below the cap: 5 a play day reach tier 1
  in 4 days, 7 a day tier 2 on the 6th, and tier 3 is 11 or 12 a day all week, two cats' boards. Rush Order (the daily)
  still counts `ordersFilled`.
- Crates: the second and third are half the Cut Stone, a quarter of the bars and no gem (`TCF:MineCrate(L, k)`): three
  whole crates a week took Emeralds 3,676 columns from the mouth in test_mine_balance.py's three-year check (limit
  2,000); with the half crates the worst good is at 1,803. Claim Foreman is paced by the mine, not by the play day, so
  the sim leaves it out.

Measured (tools/faire_balance.py, every weekly the sim can play, seeds 12345, 11 and 9876): each profile reaches the
same tier on Faire Regular, Tireless Tapper, Adventurer's Week and Master Artisan, every finished week: casual 1, regular
2, heavy 3. Before this change the first build was only even on Faire Regular: with Tireless Tapper a casual player got
nothing, and regular and heavy players stopped at tier 1; with Adventurer's Week the regular player missed tier 2.

### How a tiered weekly works
- `makeWeekly` gives the quest `goals` (the template's three), `pay` (a copy of `TCF.WEEKLY_TIERS`), `tiersDone` and
  `descFmt`; `quest.goal`, `desc`, `reward`, `tickets` and `key` are always the tier it works on (`TCF.QuestWeeklySetTier`),
  so everything that reads `QuestProgress(quest) >= quest.goal` (Claim, `QuestsReady`, the reset payout) works as before.
- `ClaimQuest` on a tiered weekly claims every tier reached at once (`claimTiers`): their TapCoins, tickets (source
  "weekly") and chests, one short line ("Tireless Tapper, tier 1 of 3. +40,000 TapCoins, 25 Prize Tickets, an
  Adventurer's Strongbox."), the Quest-Giver Cat roll once a week with the first tier, `questsDone` once. All three:
  `claimed`. A delivery (Claim Foreman) hands one crate over per claim and the foreman packs the next.
- At the reset `FaireBountyPayout` pays the reached tiers nobody claimed (never a delivery, which takes goods).
- `TCF:WeeklyTierState(quest)`: n, done, ready, work, prog and goal of the tier worked on, and `bar` (0 to n, a third
  of the bar per tier).
- Weekly templates now carry three goals. The picker's check (`WEEKLY_PICK_CHECK`) is on tier 1 (Faire Regular: 4
  Purse days left). `TCF.WEEKLY_EFFORT` texts describe tier 1. A day-capped counter (`advWeek`, `ordersWeek`) keeps
  `<key>Day` and `<key>Today` in `db.stats` (`dayCapped` in Quests.lua).

### Saves from before
- A weekly picked under 1.9.0 (flat, one goal) becomes tiered at login: its tier 1 is the deal it was picked with (its
  goal, 50,000, its 50 tickets and Strongbox), already claimed if it was, so nothing done or paid is lost; tiers 2 and
  3 are the weekly's today. Adventurer's Week and Master Artisan move to their day-capped counters (`advWeek`,
  `ordersWeek`, from `TCF.WEEKLY_OLD_COUNTER`) with the progress they had, so the rest of the week counts as a weekly
  picked now does (the first build kept them on the uncapped counters, so a game left running could fill 36 hours in
  that week). A claimed Claim Foreman gets its next crate. A weekly no longer offered stays one tier.
- A weekly rolled before 1.9.0 is first made the 1.9.0 way (`TCF.WEEKLY_V190_GOAL`: 25,000 taps, 6 hours, 4 Purses,
  15 orders; a delivery packs this week's crate) and then becomes tiered as above. One rolled and claimed before 1.9.0
  stays as it was.

### The picker and the row (UI_FaireBounties.lua, UI.lua)
- Each choice shows its three tiers side by side, "Tier 1: 50,000 taps" over "+40,000 [ticket]25 [chest]"; Pick sits on
  the name's line. The tooltip has the goal, each tier with what it pays in words, "Claim each tier when you reach it.
  One you leave is paid at the weekly reset." (Claim Foreman: "Claim each crate when it is packed."), and the casual
  week's effort. The
  panel is as tall as its choices (4, or 5 with the mine's) and hides the Quests side's help line while it shows.
- The weekly row's bar is 300 wide, in thirds, with gold notches at the tier points and a faint line through it;
  "Tier 2 of 3: 61,240 / 100,000 taps", "Tier 3 of 3 reached, claim it", "Tier 2 of 3: 1 / 2 packed", "All 3 tiers
  done". The reward shows what Claim pays now (all waiting tiers: "Claim 2"), the next tier's pay, or, all done, what
  the week paid; it never wraps (`SetWordWrap(false)`), so two chest icons stay on the line in the compact row. The
  tooltip lists each tier as claimed, ready or to go. Unpicked: "5 to choose from, 3 tiers each" and "up to 70,000
  [ticket]100".
- The chest texts name the weekly's tiers (Strongbox: tiers 1 and 2; Heroic Cache: tier 3).
- Test boosts (Quests): "Weekly: next tier" (`weeklytier`), "Weekly: fresh day for hours and orders" (`advweekday`);
  "Finish the weekly quest" now reaches every tier. New day resets the day's 6 hours and 12 orders (`advweek`); New
  week as before.

### Economy (tools/faire_balance.py, 8 weeks through the real code)
The sim claims each tier when it is reached (the morning's taps, fighting and orders, the evening's Purse), books the
reset's payout as the weekly, writes down each finished week's tier, and has a third profile, regular. Its tap rates
are the developer's (above; 1.9.0's sim tapped 5,000 / 15,000 a day). It plays Faire Regular for 8 weeks, then every
other weekly it can play for three weeks (`python3 tools/faire_balance.py`); test_faire_balance checks two weeks of each.

| Profile | Tier on every weekly | Weekly TapCoins | TapCoins a play day | A week | 1.9.0 week | Weekly tickets |
|---|---|---|---|---|---|---|
| Casual (5 days) | 1 | 40,000 | about 9,460 | about 47,300 | about 57,300 (17% less) | 25 (was 50) |
| Regular (6 days) | 2 | 50,000 | about 10,080 | about 60,500 | about 60,500 (the same) | 50 |
| Heavy (7 days) | 3 | 70,000 | about 13,450 | about 94,300 | about 74,300 (27% more) | 100 (was 50) |

The 1.9.0 week is the same sources with 1.9.0's 50,000 weekly, which every profile reached. A regular player's week is
exactly 1.9.0's on every weekly; a heavy week is 27% above (test_faire_balance checks 20 to 30%). A casual week is
lower because tier 1 pays less than 1.9.0's 50,000, as the request asked: 10,000 a week, about 17% of the week (the
first build's 30,000 took 20,000, about 36%). For the developer to decide: raising tier 1 to 45,000 with tier 2 at
5,000 more would take the casual drop to about 9% without changing regular or heavy weeks, but tier 2 would then add
little for its effort. Draws: casual 9.2 a play day, heavy 14.1 a day (band 12.8 to 14.6: the weekly's 100 tickets
are about 1.4 draws a day), heavy about 1.5 times casual. The heavy player also opens a Heroic Cache a week from tier
3. The Goldsmith's Exchange is still outside the sim.

### After the 1.9.1 merge (int-191, with the raised Faire prizes and Faire deck levels)
The sim now plays both 1.9.1 changes at once (tools/faire_balance.py, `run(lua, profile, days, paleo, fast, seed,
weekly)`; `weekly` moved to a keyword after Faire levels' `paleo`, `fast` and `seed`). Seed 7, 8 weeks of Faire
Regular and two of each other weekly: every profile still reaches the same tier on every weekly (casual 1, regular
2, heavy 3), a casual week is 48,858 TapCoins (1.9.0's sources with its 50,000 weekly: 58,858, 17% less), a regular
week 62,159 (+0%), a heavy week 96,770 (76,770, +26%). Before the weekly: casual about 1,770 TapCoins a playing day
from the simulated sources (the raised prizes about +250 and the tap rates +280 over 1.9.0's), heavy about 3,820 a
day; heavy draws 14.6 a day, casual 9.6. test_faire_balance's bands for those three numbers were widened to hold
both changes (casual 1,650 to 1,900, heavy 3,500 to 4,050, heavy draws up to 15.0); the week checks are unchanged.
The weekly picker opens at y 44, just under the Night Fair's switch (238 x 26 at y 15), which test_faire_sides checks.

## The title picker

### Where the title is kept (unchanged)
Titles are the account's (`db.titles`, `TCF:EarnTitle`), and so is the choice: `db.titleSel`, the title every cat
shows, as 1.7.0 stored it. Nil is each cat's own level title, the default. New: a level title can be chosen once any of
the account's cats has reached its level, and `TCF:GetTitle()` reads the choice through `TCF:TitleEarned` (a hidden
or retired title, or a level title nobody reached, falls back to the level title).

### Titles.lua
- `TCF:TitleCatalog()`: the groups in order, each title with how to earn it and whether it is earned: Level titles
  (`TCF.TITLES`), Darkmoon Faire (the four deck titles, the Fortune-Teller, the four Gilded ones, of the Darkmoon),
  Profession sets (`COSMETIC_SETS` titles; of the Darkmoon is listed once, with the Faire), Crafting guilds (Grand Master
  of each), Hall of Renown (Tradesman, Master Trader, Merchant Baron), Monument (Tycoon, Trade Prince, Magnate), Weekly
  Commissions (Grand Artisan), and Other titles for anything else earned. Retired titles never show; empty groups are
  left out. There are no achievement or mine titles in the game today, so neither has a group.
- (After the 1.9.1 merge, with Faire deck levels and fishing) the Darkmoon Faire group also lists the four Eternal deck
  titles ("Raise your Beasts deck to Level 100.") and the twelve Collector Level titles, `F.COLLECTOR_TITLES` ("Reach
  Collector Level 40, your four decks' levels added up."; the Eternal Collector is one of them). A deck's Gilded title
  is left out once its Eternal title is earned, as FaireLevels.lua's `TitleHidden` hides it. A new Fishing group, after
  Crafting guilds, lists Riggle's Fishing Contest title, the Angler ("Win Riggle's Fishing Contest 15 times."). So every
  title `TCF:EarnTitle` can give is in the catalog (test_title_picker checks the list), and `TCF.TitleFromWire` gives
  the party back their apostrophes ("Sayges Favourite" is Sayge's Favourite again).
- `TCF:SetTitle(t)` (nil or "": the level title; refuses one not earned), `TCF:ShownTitle(class)`,
  `TCF.LevelTitleLevel(t)`, `TCF.TitleFromWire(s)`.
- Test boosts (Titles): "Every title" (all but the level titles) and "Level title again". Titles have no daily or
  weekly limits, so no resets.

### Where the title shows
- The window's level line ("Level 23  the Fortune-Teller"; a long title steps down a font size so Change stays in the
  column), the compact strip, the class buttons' tooltips (`TCF:ShownTitle`), the screen cat's tooltip and the
  `/tcf stats` line (`TCF:GetTitle`).
- Party cats: the party message carries the chosen title (k=, letters and digits); a 1.9.1 reader gives it back its
  own spelling from the catalog (`TCF.TitleFromWire`: "the Fortune Teller" shows as "the Fortune-Teller"), so the
  party cat's profile shows it right. Older readers show it as before.
- The screen cat's own lines show its level and class, taps and TapCoins, not a title (its tooltip has the title), and
  the realm leaderboard carries no titles, so there is nothing more to change there.

### The picker (UI_Titles.lua, UI.lua)
- A Change button after the title in the character column (in the compact layout, the character view the strip opens),
  and the title itself, open it; both have a tooltip that says so. It replaces 1.7.0's hidden click that cycled the
  earned titles (`TCF:CycleTitle` is kept for older callers).
- A panel over the window (a child of it, solid, above the page): "Your cat's title", what your cats show now and how
  many titles you have. The first line is "Level title" (the default, "Whisker Knight now, grows with each cat's
  level"), then each group's heading with how many of its titles you have, then its titles: a round button, the name
  (white, gold with "shown" when chosen, grey when locked) with "earned" in green, and how to earn it under the name.
  Click an earned one to show it on all your cats. The mouse wheel scrolls; a gold thumb shows where you are. It is
  520 wide and up to 480 tall, less in the compact window.
- The New title line says to choose it with Change; the Hall of Renown and Seal shop tooltips say the same.

## Tests
- New: test_weekly_tiers (the tier goals and pay, tier by tier and several at once, the reset, one Quest-Giver roll,
  Adventurer's Week's 6 hours a server day and the clock, Faire Regular and Master Artisan, 1.9.0 weeklies carried
  over claimed and not, the picker's tiers, the row's text, bar, notches, Claim 2 and Done, the boosts),
  test_title_picker (the catalog has every title the game gives, once, in order; earned, chosen, hidden and retired;
  every cat shows the account's choice; the window, compact strip, party message and profile; the picker's Change
  button, default, clicks, locked rows, wheel, opens at the chosen title, compact fit; boosts).
- Updated for tier 1 or the tiers: test_econ_weekly, test_econ_clock, test_econ_numbers (the tier pay and both day
  caps), test_faire_bounties, test_faire_ties, test_faire_balance (three profiles, 40,000 / 50,000 / 70,000 a week,
  every weekly the sim plays reaching the same tier, the regular week at 1.9.0's, the heavy week 20 to 30% above and
  the casual about 17% below), test_merge190 (Claim Foreman's three crates), test_mine_trade, test_mine_balance (three
  crates a week). test_weekly_tiers also checks Master Artisan's 12 orders a server day and that 1.9.0's Adventurer's
  Week and Master Artisan move to the capped counters with their progress.
