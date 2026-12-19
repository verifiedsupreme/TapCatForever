# 1.9.1 weekly quest tiers and the title picker

Two requests from the developer. Looking at the weekly picker: "25000 tapping times is nothing lol" and "i can get
that in one session". Asked how the weekly targets should work, they chose "Tiers, pay more": each weekly quest has
three tiers and pays more at each tier you reach. And: "we need a way to change the cats title right now its just
static based on its level or something".

## For players
**Weekly quests have three tiers.** Every weekly quest now has three goals, and each one pays the moment you reach it:
30,000 TapCoins, 25 Prize Tickets and an Adventurer's Strongbox for tier 1, then 20,000, 25 tickets and another
Strongbox for tier 2, then 20,000, 50 tickets and a Heroic Cache for tier 3, up to 70,000 TapCoins in a week. Tier 1
is a good week for anyone; tier 3 is a real stretch. Tireless Tapper is 50,000, 100,000 and 250,000 taps, Adventurer's
Week 7, 20 and 36 hours of fighting (up to 6 hours a day count), Faire Regular Silas's Purse on 4, 6 and 7 days,
Master Artisan 20, 40 and 75 work orders, and Claim Foreman a crate and then two half crates. The picker shows all
three tiers of every quest, and the quest row shows which tier you are on ("Tier 2 of 3: 61,240 / 100,000 taps") over
a bar marked at each tier. A tier you reach but don't claim is paid at the weekly reset. If you picked your weekly
before the update, it keeps its progress and its old goal and pay as tier 1, and if you already claimed it, tiers 2
and 3 are still open this week.

**Choose your cat's title.** Click Change next to your cat's title in the window (or the title itself) to see every
title in the game, grouped by where it comes from: level titles, the Darkmoon Faire, profession sets, crafting guilds,
the Hall of Renown, the Monument and the Weekly Commissions. Pick any title you have earned and all your cats show it;
the ones you haven't earned yet are grey and say how to get them. Your level title is the first choice and stays the
default, and any level title one of your cats has reached can be picked too. Your party sees the title you choose.

(Short What's new lines: "Weekly quests have three tiers, and each tier pays when you reach it: up to 70,000 TapCoins,
100 Prize Tickets and a Heroic Cache." and "Choose your cat's title: click Change next to it in the window.")

## Weekly tiers

### The tiers (Quests.lua, TradeQuests.lua, MineTrade.lua)
| Weekly | Tier 1 | Tier 2 | Tier 3 | 1.9.0 |
|---|---|---|---|---|
| Tireless Tapper (`taps`) | 50,000 taps | 100,000 | 250,000 | 25,000 |
| Adventurer's Week (`advWeek`) | 7 hours | 20 hours | 36 hours | 6 hours (`advFight`) |
| Faire Regular (`purses`) | 4 days | 6 days | 7 days | 4 days |
| Master Artisan (`ordersFilled`) | 20 orders | 40 orders | 75 orders | 15 orders |
| Claim Foreman (`mineCrate`) | a crate | a half crate | a half crate | a crate |

| Pay (`TCF.WEEKLY_TIERS`) | TapCoins | Prize Tickets | Chest | In all |
|---|---|---|---|---|
| Tier 1 | 30,000 | 25 | Adventurer's Strongbox | 30,000, 25 tickets |
| Tier 2 | 20,000 | 25 | Adventurer's Strongbox | 50,000, 50 tickets |
| Tier 3 | 20,000 | 50 | Heroic Cache | 70,000, 100 tickets |

1.9.0 paid 50,000, 50 tickets and a Strongbox for one goal. No Faire multiplier, once per account, as before.

**How the goals were set.** Taps: the developer taps 25,000 in one session. Steady tapping at the sim's 5 a second
(the harness counts up to 20 a second and pays TapCoins on 10) is 18,000 an hour, so a session is about an hour and
a half. Tier 1 is two such sessions, or a casual player's half hour a day on 5 days (10,000 a day); tier 2 is about
14,000 a day all week (under an hour a day, a regular player); tier 3 is about 36,000 a day, two hours of tapping
every day, a stretch even for the developer. Hours: Adventure runs whenever the game is logged in, so the weekly
counts fight time on its own counter, `db.stats.advWeek`, at most `TCF.ADV_WEEK_DAY_CAP` (6 hours) a server day
(`TCF:QuestAdvWeekTick`, called from `AdvTick` next to `advFight`; only a later server day starts the day's count over,
`TCF.FaireNewDay`, so moving the clock back gives nothing). Tier 1 is the casual 1.5 hours on 5 days, tier 2 about 3
hours a day, tier 3 needs 6 days at the cap, so leaving the game running all day can't fill the week in two days.
Purses: 4 / 6 / 7 of the week's 7 or 8 Purse days. Orders: a board holds 3 (more with Guild Ties) and a filled one
comes back in 15 minutes, so materials set the pace: about 4 a play day for tier 1, 6 a day for tier 2, 11 a day
(two cats' boards) for tier 3. Crates: the second and third are half the Cut Stone, a quarter of the bars and no gem
(`TCF:MineCrate(L, k)`): three whole crates a week took Emeralds 3,676 columns from the mouth in
test_mine_balance.py's three-year check (limit 2,000); with the half crates the worst good is at 1,803.

### How a tiered weekly works
- `makeWeekly` gives the quest `goals` (the template's three), `pay` (a copy of `TCF.WEEKLY_TIERS`), `tiersDone` and
  `descFmt`; `quest.goal`, `desc`, `reward`, `tickets` and `key` are always the tier it works on (`TCF.QuestWeeklySetTier`),
  so everything that reads `QuestProgress(quest) >= quest.goal` (Claim, `QuestsReady`, the reset payout) works as before.
- `ClaimQuest` on a tiered weekly claims every tier reached at once (`claimTiers`): their TapCoins, tickets (source
  "weekly") and chests, one short line ("Tireless Tapper, tier 1 of 3. +30,000 TapCoins, 25 Prize Tickets, an
  Adventurer's Strongbox."), the Quest-Giver Cat roll once a week with the first tier, `questsDone` once. All three:
  `claimed`. A delivery (Claim Foreman) hands one crate over per claim and the foreman packs the next.
- At the reset `FaireBountyPayout` pays the reached tiers nobody claimed (never a delivery, which takes goods).
- `TCF:WeeklyTierState(quest)`: n, done, ready, work, prog and goal of the tier worked on, and `bar` (0 to n, a third
  of the bar per tier).
- Weekly templates now carry three goals. The picker's check (`WEEKLY_PICK_CHECK`) is on tier 1 (Faire Regular: 4
  Purse days left). `TCF.WEEKLY_EFFORT` texts describe tier 1.

### Saves from before
- A weekly picked under 1.9.0 (flat, one goal) becomes tiered at login: its tier 1 is the deal it was picked with (its
  goal, 50,000, its 50 tickets and Strongbox), already claimed if it was, so nothing done or paid is lost; tiers 2 and
  3 are the weekly's today. Adventurer's Week keeps counting on `advFight`, as it was picked. A claimed Claim Foreman
  gets its next crate. A weekly no longer offered stays one tier.
- A weekly rolled before 1.9.0 is first made the 1.9.0 way (`TCF.WEEKLY_V190_GOAL`: 25,000 taps, 6 hours, 4 Purses,
  15 orders; a delivery packs this week's crate) and then becomes tiered as above. One rolled and claimed before 1.9.0
  stays as it was.

### The picker and the row (UI_FaireBounties.lua, UI.lua)
- Each choice shows its three tiers side by side, "Tier 1: 50,000 taps" over "+30,000 [ticket]25 [chest]"; Pick sits on
  the name's line. The tooltip has the goal, each tier with what it pays in words, and the casual week's effort. The
  panel is as tall as its choices (4, or 5 with the mine's) and hides the Quests side's help line while it shows.
- The weekly row's bar is 300 wide, in thirds, with gold notches at the tier points and a faint line through it;
  "Tier 2 of 3: 61,240 / 100,000 taps", "Tier 3 of 3 reached, claim it", "Tier 2 of 3: 1 / 2 packed", "All 3 tiers
  done". The reward shows what Claim pays now (all waiting tiers: "Claim 2"), the next tier's pay, or, all done, what
  the week paid. The tooltip lists each tier as claimed, ready or to go. Unpicked: "5 to choose from, 3 tiers each"
  and "up to 70,000 [ticket]100".
- The chest texts name the weekly's tiers (Strongbox: tiers 1 and 2; Heroic Cache: tier 3).
- Test boosts (Quests): "Weekly: next tier" (`weeklytier`), "Adventurer's Week: fresh day" (`advweekday`); "Finish
  the weekly quest" now reaches every tier. New day resets the day's 6 hours (`advweek`); New week as before.

### Economy (tools/faire_balance.py, 8 weeks through the real code, Faire Regular picked)
The sim now claims each tier the evening it is reached and has a third profile, regular (6 days a week, about 2.5
hours of fighting and 10,000 taps a day).

| Profile | Tier reached | Weekly TapCoins | TapCoins a play day | A week | 1.9.0 week | Weekly tickets |
|---|---|---|---|---|---|---|
| Casual (5 days) | 1 | 30,000 | about 7,200 | about 36,000 | about 56,000 | 25 (was 50) |
| Regular (6 days) | 2 | 50,000 | about 9,760 | about 58,600 | about 58,600 | 50 |
| Heavy (7 days) | 3 | 70,000 | about 13,000 | about 91,000 | about 71,000 | 100 (was 50) |

A regular player's week is exactly 1.9.0's; a heavy week is 28% above 1.9.0's (test_faire_balance checks 20 to 30%).
A casual week is lower: tier 1 pays less than 1.9.0's 50,000 by design, and the casual sim fills its weekly with 5
Purses, one short of tier 2. Draws: casual 9.2 a play day (was about 9.5), heavy 14.1 a day (band 12.8 to 14.2), heavy
about 1.5 times casual. The heavy player also opens a Heroic Cache a week from tier 3. The Goldsmith's Exchange is
still outside the sim.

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
  button, default, clicks, locked rows, wheel and compact fit; boosts).
- Updated for tier 1 or the tiers: test_econ_weekly, test_econ_clock, test_econ_numbers (the tier pay and the day
  cap), test_faire_bounties, test_faire_ties, test_faire_balance (three profiles, 30,000 / 50,000 / 70,000 a week,
  the heavy week 20 to 30% above 1.9.0's), test_merge190 (Claim Foreman's three crates), test_mine_trade,
  test_mine_balance (three crates a week).
