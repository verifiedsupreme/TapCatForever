# 1.9.3: the glint combo makes clicks by hand faster

The developer: "lets also make the glint combo increase speed of by hand ... just by a bit each combo point".

## For players

- Every glint you click in a row makes your clicks by hand 3% faster, up to 24% at a combo of 8. It lasts as long as the combo, so missing a glint ends it.
- With a well upgraded tool (0.75s a click) a full combo clicks every 0.60s.
- Helpers, offline work and your other cats are the same as before.

## The rule (Workshop.lua, Professions.lua)

- Hand speed's meaning in the code: a shorter click cooldown (TCF:SpeedMult shortened it, 1.6; the Hand speed button has been hidden since 1.6 testing, and the tool sets the cooldown, TCF:ToolCooldown, 1.5s down to 0.75s at level 46).
- The combo does the same: TCF:HandCooldown(prof) = TCF:ToolCooldown(prof) / (1 + 0.03 x min(combo, 8)). So each point is 3% more clicks a second, and the cap is 24%. TCF.GLINT_SPEED = 0.03, TCF.GLINT_SPEED_POINTS = 8.
- The cap is the same combo (8) where rare finds stop getting likelier (min(3, 1 + 0.25 x combo)), so one number means "a full combo".
- TCF:GatherClick sets the cooldown with TCF:HandCooldown. The click that hits a glint still has the cooldown from before it; the click after it is faster.
- It ends with the combo: ws.combo goes to 0 when a glint is missed (TCF:WorkshopTick), and TCF:HandCooldown follows it. Like the rare find bonus, a combo kept when the page closes keeps its speed until a glint is missed.
- Only the family you play, live: another family, another cat's catch-up (TCF:WithTradeClass) and tradeQuiet get no speed (TCF:GlintSpeedPoints returns 0).
- Untouched: TCF:ToolCooldown and its 0.75s floor, spot cycles (TCF:OpCycleTime), helpers, offline work, TCF:GatherIncome, and what a click pays. Renown still counts once per click (1.7.13): the combo only lets more clicks happen, and each pays ToolGold x (1 + 2% x Renown) x its boosts, as before.

| Combo | Cooldown, new tool (1.5s) | Clicks a second | Cooldown, tool level 46 (0.75s) | Clicks a second |
|---|---|---|---|---|
| 0 | 1.50s | 0.67 | 0.75s | 1.33 |
| 1 | 1.46s | 0.69 | 0.73s | 1.37 |
| 2 | 1.42s | 0.71 | 0.71s | 1.41 |
| 4 | 1.34s | 0.75 | 0.67s | 1.49 |
| 6 | 1.27s | 0.79 | 0.64s | 1.57 |
| 8 and more | 1.21s | 0.83 | 0.60s | 1.65 |

## How long combos get (tools/glint_sim.py)

On the real code: 20 sessions of 30 minutes on the spots page, Warrior mining spots 1-6, a level 46 pickaxe, glints every 10 to 25 seconds (shorter with Glint Seeker), 2.5 seconds to click one. A player notices a glint with some chance and clicks it after a reaction time once the tool is ready.

| Player | Glints hit | Combo length: median / 90th percentile / longest | Best combo a session | Clicks at combo 8+ | Clicks a minute before / after | More clicks by hand |
|---|---|---|---|---|---|---|
| Casual: clicks 30% of the time, notices 75% of glints while clicking | 35% | 1 / 3 / 7 | 4 | 0% | 23.3 / 24.4 | about 5% |
| Regular: clicks all the time, notices 85% | 87% | 6 / 15 / 32 | 21 | 32% | 76.5 / 86.0 | about 12% |
| Heavy: notices 95%, Glint Seeker 1 | 96% | 12 / 47 / 113 | 53 | 70% | 76.5 / 89.7 | about 17% |
| Grinder: notices 99%, Glint Seeker 3 | 99% | 64 / 159 / 182 | 124 | 90% | 76.5 / 91.5 | about 20% |

- Combos are short for casual players and long for heavy clickers, who sit at the cap most of the time. Without a cap a heavy clicker's combo (often 20 to 50) would make clicks 60% to 150% faster; with it they get at most 24%, and about 17 to 20% more clicks by hand over a session. Casual players get about 5%. That keeps it "a bit".
- Tried: 2% a point up to 10 (regular +11%, heavy +16%, grinder +19%) and 3% up to 10 (regular +16%, heavy +24%, grinder +28%). 3% up to 8 feels each point (3%) and matches the rare finds' full combo.
- Faster clicks make glints a little easier to catch (the tool is ready sooner): the hit rates barely move (regular 87% before and after, heavy 95% to 96%).

## Where it shows (UI_Professions.lua)

The page is 560 wide in the full and narrow windows (narrow only folds the character pane away) and scaled as a whole in the compact one, so a line that fits one fits all three. Lines are checked at about 94 letters a line for the small font on 520 wide strings (as tools/tests/test_quiet_hand_tips.py measures).

- Spots page hint, while a combo runs: "Glint combo 5: rare finds are 125% likelier and you click 15% faster by hand. Click the next sparkling pickaxe in time to keep it going." (TCF.UI.GlintComboHint). Two lines at most, never longer than the hint a new cat sees there (the spot hint has room for two).
- Spots page hint without a combo: "By hand: 1.3 clicks a second, ..." uses the real cooldown (TCF:HandClicksPerSecond).
- The By hand button's Shift box: "One click every 0.65s. Your glint combo makes it 15% faster." The Help guide's "One click every" uses the real cooldown too.
- The tool upgrade's box, only while a combo runs (the upgrade itself promises nothing faster at the floor, tools/tests/test_renown_curve.py): "Your glint combo makes clicks by hand 15% faster for now: one click every 0.65s. It ends when you miss a glint."
- The By hand buttons' cooldown swirl shows the cooldown the click really set.
- Guild page: "Rare finds (clicks by hand only): ... Glint combo 5: clicks 15% faster. Best 12" while a combo runs, else "Best glint combo 12", with commas in big numbers. Two lines at most for every family with 4 digit counts. Its hover adds "Each glint in a row also makes clicks by hand 3% faster, up to 24% at a combo of 8. Missing a glint ends the combo." The hover now covers the whole line (it covered only the first line, and the combo part sits at the end, most often on the second).
- The hidden Hand speed button's box is unchanged: players never see it.
- A combo that gives no speed (a page drawn for another cat, or while tradeQuiet) says only what it does: "Glint combo 5: rare finds are 125% likelier. ..." and "Glint combo 5. Best 12", never "0% faster".
- The rare find counts on that Guild line have commas too (they had none before).

## Test boosts (Professions)

Glint combo 8, A glint on the first spot (10 seconds to click it), End the glint combo.

## Tests

tools/tests/test_glint_speed.py: the speed per point and the cap at tool levels 0, 20, 46 and 90; the click's real cooldown; glints building the combo with every point making the next click faster up to 8; a missed glint ending the combo and its speed; another family, tradeQuiet and another cat at the tool's speed; helpers, spot cycles, an hour online, an offline catch-up and the other cats exactly the same with a combo of 8 as with none; Renown once per click at Renown 0, 1,000 and 1,000,000 with and without glints, and a minute at the cap (about 99 clicks, each paying once); the text on the real page, the Shift box, the tool's box, the guild line and hover, and their fit; the test boosts.
