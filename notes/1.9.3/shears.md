# 1.9.3: hand tool upgrades always make clicks faster (feat/shears-speed)

## For the patch notes

- Upgrading your Shears, Pickaxe or Skinning Knife now always makes your clicks by hand faster. Clicks used to stop getting faster at level 46; now every level is a little faster than the one before, a bit less each time, toward 2.5 clicks a second. The upgrade button buys one level at a time again, and its box shows how fast you click now and at the next level.

## What changed

The developer: "make the shears upgrades still increase speed always ... you could make it slower overall
increase but still you could increase the max speed some too ... think about when people have lots and
lots of money, they've been tapping a while and they're upgrading shears a lot."

- Click cooldown (Professions.lua `TCF:ToolCooldown`), one system for every hand tool family (Shears,
  Pickaxe, Skinning Knife):
  - up to level 46: unchanged, `max(0.75, 1.5 x 0.985^level)` (`TCF.TOOL_CD_BASE` 1.5,
    `TCF.TOOL_CD_SHRINK` 0.985, `TCF.TOOL_CD_KNEE` 46, `TCF.TOOL_CD_KNEE_SECONDS` 0.75);
  - from level 46: `TOP + (0.75 - TOP) x FADE^(level - 46)` with `TCF.TOOL_CD_TOP` = 0.40 s and
    `TCF.TOOL_CD_FADE` = 0.9725.
  - Smooth at 46: the last step before it (45 to 46) is 0.0098 s, the first after it (46 to 47) 0.0096 s,
    and every later step is 2.75% smaller than the one before. Nobody is slower at any level (checked
    for every level 0 to 400); every level is strictly faster than the one before.
  - FADE was picked so the first step past 46 continues the old curve's last step
    (0.35 x (1 - FADE) = 0.0098 x FADE gives 0.97265; rounded to 0.9725, so the step shrinks a hair
    at 46 instead of growing).
- Every level adds something now, so `TCF:ToolUpgrade(prof [, lvl])` is always one level for that
  level's price (`lvl + 1, TCF:ToolCost(prof, lvl)`); the 1.8.0 jump to the next roll is gone.
  `TCF:ToolLevelAdds` says `faster` at every level; pay (to level 22) and rolls (every 15 levels) are as
  before. `TCF:ToolUpgradeAdds(prof [, noPay])` lists what the level adds ("makes each click worth more,
  makes clicks a little faster and adds a roll for cloth"); noPay leaves the pay out where the tooltip
  says it in its own words.
- A cat sitting on a level the old jumps skipped (for example 52, bought before 1.8.0) keeps it, clicks at
  the new speed for 52 at once, and its next upgrade is 53.
- Glint combo (1.9.2, Workshop.lua `TCF:GlintSpeedMult`, 3% a point up to 8) still divides the tool's
  cooldown in `TCF:HandCooldown`. The fastest real click is 0.40 / 1.24 = 0.32 s (3.1 clicks a second),
  never reached: a level 200 tool with a full combo is 0.33 s. Each click is a real mouse click on a By
  hand button; `TCF:GatherClick` refuses a click before the cooldown ends, so nothing clicks every frame.
  The removed 1.6 Hand speed floor was 0.25 s; this stays well above it.

## Before and after (seconds per click, clicks a second)

| Tool level | Before | | After | | After, full glint combo | | Step from the level before | Price of the level |
|---|---|---|---|---|---|---|---|---|
| 0 | 1.500 s | 0.67 | 1.500 s | 0.67 | 1.210 s | 0.83 | | |
| 20 | 1.109 s | 0.90 | 1.109 s | 0.90 | 0.894 s | 1.12 | 1.5% | 103.33K |
| 46 | 0.750 s | 1.33 | 0.750 s | 1.33 | 0.605 s | 1.65 | 1.3% | 9.18B |
| 60 | 0.750 s | 1.33 | 0.637 s | 1.57 | 0.514 s | 1.95 | 1.1% | 4.24T |
| 70 | 0.750 s | 1.33 | 0.579 s | 1.73 | 0.467 s | 2.14 | 0.9% | 339.49T |
| 80 | 0.750 s | 1.33 | 0.536 s | 1.87 | 0.432 s | 2.32 | 0.7% | 27.17Qa |
| 90 | 0.750 s | 1.33 | 0.503 s | 1.99 | 0.405 s | 2.47 | 0.6% | 2.18Qi |
| 100 | 0.750 s | 1.33 | 0.478 s | 2.09 | 0.385 s | 2.60 | 0.5% | 174.09Qi |
| 110 | 0.750 s | 1.33 | 0.459 s | 2.18 | 0.370 s | 2.70 | 0.4% | 13.93Sx |
| 150 | 0.750 s | 1.33 | 0.419 s | 2.39 | 0.338 s | 2.96 | 0.1% | 571.96Oc |
| 200 | 0.750 s | 1.33 | 0.405 s | 2.47 | 0.326 s | 3.06 | 0.03% | far out of reach |

(The price is `TCF:ToolCost(level - 1)`, 25 x 1.55^(level - 1) Trade Gold: each level costs 55% more than
the one before, so a cat needs about 1.55 times the Trade Gold for every level it climbs.)

## Which levels rich, long-time players reach (tools/trade_sim.py --renown)

The tool goes back to level 0 with every sale of the business, so the level a cat reaches is set by the
Trade Gold of one run. The good player of `trade_sim.py --renown --good` (3 h online a day clicking all of
it, buys the next level whenever it costs at most a fifth of the Trade Gold in hand, every perk,
Prosperity and the Monument, a sale whenever it doubles Renown) is the richest model we have; the casual
player reaches lower levels.

Both runs: `python3 tools/trade_sim.py --renown --good --days 365 --trace` (seed 12345, step 0.25 s), once
on 1.9.2 (b916d80, before) and once on this branch (after), stopped after day 62 and day 46 (about an hour
each). Every sale, with the tool level the cat had reached when it sold:

| Sale (before) | Renown | Run's Trade Gold | Tool |  | Sale (after) | Renown | Run's Trade Gold | Tool |
|---|---|---|---|---|---|---|---|---|
| day 7.0 | 311 to 633 | 30.4T | 46 | | day 7.0 | 311 to 633 | 30.5T | 51 |
| day 12.0 | 2,561 to 5,192 | 2.04Qa | 60 | | day 12.0 | 2,555 to 5,211 | 2.06Qa | 65 |
| day 16.0 | 11,331 to 22,770 | 39.0Qa | 60 | | day 15.0 | 10,475 to 21,018 | 33.2Qa | 70 |
| day 24.0 | 22,770 to 46,064 | 668.6Qa | 75 | | day 20.1 | 21,018 to 42,060 | 456.6Qa | 77 |
| day 32.1 | 46,064 to 92,165 | 10.8Qi | 75 | | day 26.1 | 42,060 to 84,290 | 7.58Qi | 83 |
| day 62.0 | 92,165 to 185,068 | 176.2Qi (a 30 day run) | 75 | | day 46.0 | 84,290 to 168,610 | 121.2Qi (a 20 day run) | 86 |

- Before, the good player sat at level 75 from day 24 on: levels 76 to 90 were only sold together, for
  about 2.8 times level 90's price, and that never fitted in a fifth of the Trade Gold in hand.
- After, it buys one level at a time and its tool follows the run's Trade Gold: about
  level = log base 1.55 of the run's Trade Gold, minus 17, give or take 2 (about 60 at 0.4Qa, 70 at
  30Qa, 80 at 3Qi, 86 in the 120Qi run). Each level costs 55% more, so a run with 16 times the Trade
  Gold (what doubling Renown past 25,000 takes) buys about 6 more levels.
- Past 100,000 Renown a run takes weeks to months: the day 62 run took 30 days, and the next one (to
  about 350,000 Renown) needs 16 times the Trade Gold at about twice the income, so about 8 times as long,
  most of a year.
  So a rich, long-time player's tool sits around 75 to 90 in the first two months and reaches the low
  90s after a year. Level 100 needs about 60,000 times the Trade Gold of a level 75 run and level 110
  about 5 million times: nobody gets there.
- The casual player (2 h a day, clicking 30% of it) sells for less and reaches lower levels.
- In that range (75 to 95) a purchase comes every time the run's Trade Gold grows by 55%, from hours
  apart early in a run to days apart late in a long one, and each makes clicks 0.5% to 0.8% faster
  (0.56 s to 0.49 s a click, 1.80 to 2.04 a second; 2.23 to 2.53 with a full glint combo).
- The after run was a few days ahead from day 13 (the doubling sales fell earlier). The sim at this
  step lets a click happen only on a quarter second, so the faster cooldowns below 0.75 s barely count
  in it; the finer run in Income below shows the real lead is bigger.

## Why 0.40 s (2.5 clicks a second) at the top

- In the levels long-time players buy (about 60 to 95) the click goes from 0.64 s to 0.49 s (1.6 to 2.0
  clicks a second): every level is 0.5% to 1.1% faster, the cooldown shown with two decimals changes every
  one or two levels up to level 74, every three up to 88 and every four or five up to 110, and the tool's
  box (three or four decimals where two look the same, plus the percent) always shows the step.
- 2.5 a second is only approached far above what anyone reaches (level 150 is 2.39, level 200 is 2.47),
  so the top is a safety limit rather than a goal; with a full glint combo it is 3.1 clicks a second,
  a comfortable pace for a mouse click and nowhere near a click a frame.
- A lower top (0.36 s, 2.8 a second) with the same smooth start would be only 0.013 s faster at level 90
  but 3.4 clicks a second with a combo; a higher one (0.50 s, 2 a second) would leave levels past 90
  with steps of 0.3% or less (0.55 s at level 90).

## Income

Clicks by hand were 52% to 62% of the good player's Trade Gold in 1.9.2 runs. With the cooldown bound
the click rate rises by 0.75 / cooldown: about 18% at level 60, 35% at 75 and 49% at 90 (87% at most,
at the top, which nobody reaches). What a click pays is untouched: at most 10 seconds of the clicked
spot's own output (`TCF.PICK_MAX_SECONDS`), so a click is always a share of what the spots earn idle and
pays nothing without them. Helpers, spot cycles and offline work are untouched too.

### Second look (review): the sim with a 0.05 s step

`--step 0.25` lets a click happen only on a quarter second, so a cooldown of 0.51 to 0.75 s still
clicks every 0.75 s there and the first estimate above (+10% to +27% income) was too low. The review
reran both versions with a 0.05 s step, which counts every cooldown to a twentieth of a second:
`python3 tools/trade_sim.py --renown --good --days 60 --step 0.05 --trace` and the same with
`--casual --days 30`, once on 1.9.2 (b916d80, before) and once on this branch (after). The runs were
stopped after day 27 (good) and day 28 (casual).

While the hand tool is clicked, what it earns a second against all idle income (the real code, every
upgrade bought, the best spot, no glint or rich spot; `ToolGold / HandCooldown / GatherIncome`):

| Spots owned (1 to 9) | Level 46 (both) | Level 60 | Level 75 | Level 90 | Level 400 (the top) |
|---|---|---|---|---|---|
| 166/83/75/71/62/47/19/0/0 (day 7) | 5.5x | 6.5x | 7.5x | 8.3x | 10.4x |
| 288/141/133/125/114/104/74/47/0 (day 10) | 6.0x | 7.1x | 8.1x | 9.0x | 11.3x |
| 400/250/230/.../90 (late, all nine) | 3.8x | 4.5x | 5.1x | 5.7x | 7.1x |

Before, every level from 46 on stayed at the level 46 figure.

Good player (3 h a day, clicking all of it):

| | Before | After |
|---|---|---|
| Sale to about 25,000 Renown | day 16.05 (27,063), tool 60 | day 14.03 (23,579), tool 71 |
| Sale to about 50,000 Renown | day 27.00 (54,357), a 263 h run, tool 75 | day 20.09 (47,166), a 146 h run, tool 77 |
| Next sale | | day 27.01 (94,360), a 166 h run, tool 84 |
| Clicks' share of all Trade Gold, day 21 / 25 | 56% / 55% | 64% / 68% |
| Clicks' share of that last run | 54% | 71% |

Casual player (2 h a day, clicking 30% of it):

| | Before | After |
|---|---|---|
| Renown, day 21 / 24 / 28 | 5,557 / 11,693 / 25,250 | 5,829 / 12,585 / 26,356 |
| Tool at the day 24 sale | 60 | 71 |
| Clicks' share of all Trade Gold, day 25 | 25% | 30% |

- The levels: with the finer step the good player's tool is 71 at the day 14 sale, 77 at day 20 and
  84 at day 27, in line with the step 0.25 run's 70, 77 and 83 above, so the level range of the
  earlier section (75 to 90 in the first two months, the low 90s after a year) stands. Before, it sat
  at 75 from day 21 on.
- No runaway: the click's extra pay is a bounded factor (1.35 at level 75, 1.49 at level 90, never more
  than 1.87), it grows only as the spots' idle output grows, and offline time still pays only idle.
  Renown still needs 16 times the Trade Gold for each doubling past 25,000.
- But it is a real speed-up for the heaviest clicker, bigger than the first estimate: about a week
  ahead at 50,000 Renown (day 20 instead of day 27), a whole doubling ahead by day 27, and clicks go
  from a bit over half to about two thirds of its Trade Gold. A casual player gains about 4% to 8%
  Renown at the same day.
- If that is more than wanted, the lever is the step at level 46, not the top: keeping the curve
  smooth there fixes the first steps at about 1.3% a level, so the top changes little where players
  are (top 0.50 s: x1.29 at level 75 instead of x1.35, x1.37 at 90 instead of x1.49, but steps of 0.3%
  and less past 90). A smaller step from 46 on (a bend in the curve) would cut it further.

## Where the speed shows

- The tool's box on the spots page (UI_Professions.lua): what the next level adds ("This level makes
  clicks a little faster", "It also makes clicks a little faster" under the pay line below level 22),
  then "Clicks now: one every 0.54s (1.87 a second). At level 81: one every 0.53s (1.88 a second), 0.7%
  faster." (more decimals where two look the same, for the seconds and, since the review, for the clicks
  a second too: from about level 108 two decimals of clicks a second look the same; `TCF.ToolFasterPct`
  keeps small percents readable),
  then "Every level makes clicks a little faster, a little less each time, and every 15 levels adds
  another roll for cloth." The 1.8.0 "Upgrade to Lv 60" label, "levels 51 to 59 add nothing" and "as
  short as a tool makes it" are gone. The glint combo line is as before.
- The spots page line always says "By hand: 1.9 clicks a second, faster with a better shears." (the "as
  fast as a shears makes them" form is gone: there is no fastest tool now).
- The By hand Shift box and the Help guide use `TCF:HandCooldown` as before ("One click every 0.54s").
- The button always reads "Upgrade Shears  <price>" (Pickaxe, Knife) and takes exactly that price.

## Callers checked

Only Professions.lua and UI_Professions.lua use the tool level, `ToolUpgrade` or the cooldown: no
achievement, quest, Trade Quest, tutorial hint, Workshop rule, Leaderboard field or test boost reads a tool
level (tests set `s.tools` directly). `tools/trade_sim.py`'s buyers loop `UpgradeTool` while the next
level costs at most a fifth of the Trade Gold in hand, which now buys one level at a time.

## Tests

- New tools/tests/test_tool_speed.py: the constants; levels 0 to 46 exactly the old curve; every level 0
  to 400 never slower than before, strictly faster than the level before, above the top; the formula past
  46; smooth at 46 and 2.75% smaller steps after it; the top speed (2.5 a second, level 200 within 2%);
  visible steps in levels 47 to 110; all three families; one level per upgrade; an old save on level 52;
  the glint combo on top (never under 0.32 s, about 31 clicks in 10 s at the top with a full combo); the
  tool's box at levels 10, 14, 80, 89 and 160 and the step shown at twelve levels (the seconds and,
  since the review, the clicks a second); the spots page line.
- tools/tests/test_tool_levels.py rewritten for one level per upgrade (what each level adds, the price,
  a buyer, the button at eight levels, too poor).
- Changed: test_renown_curve (the tooltip from level 50 is level 51), test_glint_speed (level 46's page
  line and box), test_prof (level 46 for the 0.75 s click count, the page line at levels 46 and 150).
