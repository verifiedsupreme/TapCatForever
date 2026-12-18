# 1.9.1 ability ranks

The developer asked: "also as the cat levels up we should be able to get higher levels of their abilities", and chose
"Buy ranks at levels": like a classic WoW class trainer, each ability gets new ranks every several levels, each bought
with TapCoins once the cat reaches that level, with stronger numbers each rank. It ships in 1.9.1, after 1.9.0.

## For players
- **Train your abilities.** As your cat levels up, its abilities get new ranks, like at a class trainer. Each rank
  hits harder, heals more or lasts longer. Learn an ability as before, then train its next rank on the Abilities
  page for TapCoins once your cat reaches that rank's level.
- **The Abilities page** shows each ability's rank (Rank 3 of 8), the numbers of that rank, its cooldown, and what
  comes next: "Rank 4 at level 24", "Rank 4 ready" or "Highest rank". Point at a row to see the rank you have now and
  the next one with its price.
- **Train all** (top right) learns and trains everything your TapCoins allow right now, cheapest first. It tells you
  what it will buy and asks first, and never spends more than it said.
- **When your cat levels up**, a line in chat says which new ranks and abilities it can train (with chat messages on).
- **In Adventure** your cat always fights with the highest rank you trained.
- **Nothing changes until you train.** Every ability you already learned starts at Rank 1, exactly as strong as before.
- **A new class achievement:** Trained to the Whiskers, for training every ability of a class to its highest rank.
  It gives 5 TapCoins and a Heroic Cache. The achievement for learning every ability is now called Every Trick in
  the Book (it was Fully Trained). Anyone who earned it keeps it.

Suggested What's new line: "Your cats can now train higher ranks of their abilities as they level, like a class
trainer. Each rank hits harder or lasts longer."

## How it works (developer notes)

### Save data
- `cd.abilities[key] = true` still means learned (rank 1), exactly as in 1.9.0.
- `cd.abilityRanks[key] = n` holds ranks 2 and up only. Core.lua InitDB makes it a table when it isn't one.
- Reading a rank (`TCF:AbilityRank`): 0 when the ability isn't learned (only `true` counts), else
  `clamp(floor(tonumber(stored) or 1), 1, #ab.ranks)`. Strings, negatives, fractions, NaN, ranks above the data and
  ranks for unknown or unlearned abilities all read safely. Training mends a rank table that isn't a table.
- A 1.9.0 save needs no migration, and a 1.9.1 save still loads in 1.9.0 (the extra table is ignored). Every
  `== true` reader (Every Trick in the Book, the account cat merge, the tests) stays right.
- The account cat merge (AccountCats.lua, pre-1.6 saves only) keeps the highest rank of each ability.
- Reset your cats clears the ranks with the rest of the cat (it resets the cats' data).
- Old saves start at Rank 1 with no care package: nothing is lost, the zone tuning assumes rank 1, 1.9.0's income
  trains a level 60 cat in about a week, and a page full of new ranks to train is the feature's first moment.
- Ranks never drop when a cat's level drops (only test tools lower levels). Training always needs the level.

### Data (Abilities.lua)
- `RANKS[class][key] = { { level, value, dur }, ... }` lists ranks 2 and up. At load each ability gets
  `ab.ranks[1..n]` = `{ level, value, dur, cd, heal }`, rank 1 from the ability itself. `TCF.ABILITIES` keeps the
  rank 1 numbers, so anything reading it directly sees 1.9.0.
- Rank levels follow the classic trainer ranks: rank 1 at the game's own learn level, later classic ranks kept when
  at least 3 levels after the one before, book-only ranks (AQ librams and tomes) left out. Abilities whose classic
  ranks only change what the game doesn't model (Gouge, Frost Nova, Psychic Scream, Concussive Shot) and classic
  single-rank spells have one rank.
- Damage kinds (nuke, aoe, dot, execute, drain) and buffs: `v1 x (1 + 0.40 x (rankLevel - learnLevel) / 59)`,
  rounded to 0.05 (damage) or a whole percent (buffs). A full-span spell reaches x1.4, Execute x1.2 to x1.3.
- Heals, shields, wards and passives: one point a rank (Holy Light 35% to 41%, auras 10% to 12%, Seal of
  Righteousness 10% to 13%), every other classic rank where needed so every rank changes its shown number.
- Durations change only where classic changed them, at half classic's step: Hammer of Justice 3 to 4.5 sec, Fear and
  Entangling Roots 3 to 4 sec, Kidney Shot 4 to 4.5 sec, Divine Shield 6 to 7 sec, Slice and Dice 20 to 24 sec.
- Cooldowns never change.
- Judgement follows the classic Seal of Righteousness ranks (6, 10, 18, 26, 34, 42, 50, 58): in classic, Judgement's
  damage follows the seal's rank, and without it paladins have almost nothing to train for damage.
- Drain Life and Death Coil have their own `heal` (15% and 10%), the same at every rank. Adventure used to infer the
  heal from the damage (`value >= 2 and 0.1 or 0.15`), which a rank of Drain Life at 200% or more would have broken.
- Each desc with a number in it is a template now (`"+{pct}% damage for {dur} sec."`). Damage abilities keep their
  flavour desc and get a numbers line by kind (`TCF.AbilityText`): "Deals 190% of your DPS.", "Deals 90% of your DPS
  to every enemy.", "Deals 150% of your DPS over 9 sec.", "Deals 350% of your DPS to an enemy below 20% health.",
  "Deals 100% of your DPS and heals 15% of max health." Drain Life's flavour lost its number ("Steals the target's
  life.").

### Prices
- Learning (rank 1) is `TCF.AbilityCost(level)`, unchanged, as 1.9.0 promised.
- A rank costs a third of what learning an ability of its level costs, for each level since the rank before (10 at
  most), at least 25, rounded to 5 under 100, to 10 under 1,000, else to 50:
  `TCF.AbilityRankCost(ab, r) = nice(max(25, AbilityCost(L_r) x min(L_r - L_(r-1), 10) / 3))`.
  A typical 8-level step costs 75 at level 6, 160 at 10, 560 at 20, 1,250 at 30, 2,150 at 40, 3,350 at 50 and 4,850
  at 60. Paying per level of step means a rank costs about what it adds (numbers grow per level), and the 10-level
  cap keeps one-off big steps (Slice and Dice 10 to 42) from costing 7,000 or more.
- Training a class fully: 44,070 (Rogue) to 88,965 (Warlock), 71,636 on average, 644,725 for all nine, in 280 ranks.
  Up to level 20 it is 760 to 2,055 per class (under a play day), up to level 40 11,040 to 24,765. The rest, levels
  41 to 60, is about a week of casual income (56,000 a week in 1.9.0).
- A cat that is already level 60 sees all its ranks at once, at the same prices as a cat reaching each level.

### API
- `TCF.AbilityByKey(class, key)`, `TCF:AbilityRank(class, key)`, `TCF:AbilityRankRow(class, key[, r])`,
  `TCF.AbilityRankCost(ab, r)`, `TCF:AbilityNextRank(class, key)` (rank, row, price, and whether the level allows it;
  rank 1 when not learned; nil at the top).
- `TCF:TrainAbility(class, key)`: needs the ability learned, a next rank, the level and the TapCoins. Short of
  TapCoins it says "You need 2,150 TapCoins to train Execute (Rank 3)." On success: "Your Warrior cat trained
  Execute (Rank 3).", the achievement sound, then MarkDirty and RefreshAll. Both lines show with chat messages off
  (they answer a click). Learning's short line now has commas too.
- `TCF:AbilitySteps(class)`: every step the level allows now, learning included (the Train all count).
- `TCF:AbilityTrainPlan(class, coins)` and `TCF:TrainAllAbilities(class[, maxCoins])`: the cheapest next step each
  time (an ability's ranks in order, learning first) until none is affordable, then one line: "Your Warrior cat
  learned 4 abilities and trained 2 ranks for 283 TapCoins." `maxCoins` caps the spend: the page's Yes passes the
  total its question named, so TapCoins that come in while the box is open (taps, Adventure) buy nothing more. With
  the same cat the capped plan is exactly the one the question showed; with fewer TapCoins it buys what they allow.
- `TCF:AbilityLive(class)`: the class's abilities as Adventure uses them, copies with the trained rank's value, dur,
  cd and heal and `.rank` (0 when not learned). Made once per class; every call checks each rank against the save,
  so a rank written straight into the save (tests, tools) is used at once.
- `TCF:AbilityTrainForLevel(class)`: learns and trains everything the level allows, free (the test boost and
  `tools/balance.py --ranks`). A rank already higher stays.
- `TCF:AbilityLevelText(class, level)` and `TCF:AbilityLevelNotice`: the line after a level-up (called from Core.lua
  `TCF:LevelUp`), for the cat you play and for cats an expedition levels, only when something opens at exactly that
  level. It is a normal chat message, so it follows the chat setting: "Your Warrior cat can now train Heroic Strike
  (Rank 6), Rend (Rank 5) and Execute (Rank 3), and learn Mortal Strike. Open the Abilities page to train and learn
  them." Ranks are trained one at a time, so a rank that opens while earlier ones are still untrained reads "Heroic
  Strike (up to Rank 8)" (the page offers Rank 2 first). For a cat you aren't playing (an expedition levelled it)
  the end is "Switch to your Paladin cat and open the Abilities page to ...", since the page shows the cat you play.
  The page's Train all count is the lasting reminder (there is no tab badge system to reuse).

### Where ranks are used
- Adventure.lua: `dmgMult` (passives), `takenMult` (wards) and `AdvUseAbility` read `TCF:AbilityLive`; drains heal
  by `choice.heal`. A buff already running keeps the value and length it was cast with.
- AdventureFX.lua: `FX:Ability` takes `dur` from `AbilityLive`, so a longer stun shows longer.
- UI_Adventure.lua: the ability bar lists `AbilityLive`; its tooltip shows the name, "Rank 3 of 8" (not for
  single-rank abilities), the numbers line, the cooldown and the flavour. The stats line still counts learned
  abilities. UI_AdventureInfo.lua's help says "learned abilities (at the highest rank you trained)".
- Not changed: expeditions, party expeditions, Power, Equip best and the Gear page (Power never counted abilities),
  the Leaderboard and party sharing (no protocol change), the Compendium and Quests.

### Abilities page (UI_Abilities.lua)
- Title on the left, "Train all (N)" at the top right (120 wide). N is every step the level allows now, learning
  included; the button is on when at least one step is affordable. Its tooltip says what it buys ("Learns and trains
  everything your TapCoins allow right now, cheapest first: 3 ranks and 1 ability for 2,710 TapCoins."), and a click
  asks first with the Faire's Yes / No box (`TCF.UI.FaireConfirm`): "Train 3 ranks and learn 1 ability for 2,710
  TapCoins?"
- Each of the 10 rows (the Mage has 10): "Heroic Strike  Rank 3 of 8" (no rank text for one-rank abilities, "(level
  24)" when not learned), the numbers line of the rank it has, the kind and cooldown at the top right ("Attack, 6 sec
  cooldown"), the next rank at the bottom right ("Rank 4 at level 24" grey, "Rank 4 ready" green, "Highest rank"
  grey, nothing when not learned), and one button: the price (off when short of TapCoins), "Level N", "Max rank" or
  "Known".
- The row tooltip: name, rank, flavour, "Now: Deals 175% of your DPS.", "Next: Rank 4 at level 24: Deals 185% of
  your DPS. 790 TapCoins." (or "Learn it at level 24: ..."), "This is its highest rank." at the top, and the
  cooldown.
- The compact view scales this same 560 x 494 page by 0.78, so the full layout is the one that must fit.
- Changed from the design because its layout didn't fit its own space (measured with the harness's string widths,
  about 5 px a letter in the small fonts): the cooldown moved from the numbers line to the kind line at the top
  right ("Deals 350% of your DPS to an enemy below 20% health." plus "  5 sec cooldown" needs about 330 px, the
  design gave it 260); the numbers line is 270 wide and the next-rank text 100 wide (the design had 260 and 120,
  "Rank 10 at level 58" needs about 95); and the subtitle is shorter, "Your cat uses these on its own in Adventure,
  at the highest rank you trained.", which fits its 400 (the design's sentence needs about 460).

### Achievements
- `c_abil` ("Learn every ability of this class.") works as before, but its name is now Every Trick in the Book
  instead of Fully Trained: next to a goal for every highest rank, a cat at rank 1 everywhere isn't fully trained.
  Only the shown name changed; the id, the goal and the reward are the same, and anyone who earned it keeps it.
- New, right after it: Trained to the Whiskers ("Train every ability of this class to its highest rank."), stat
  `ranks` (learned abilities at their top rank; one-rank abilities count once learned), goal every ability of the
  class, 5 TapCoins and a Heroic Cache (like Top of the Class: it needs level 60 and about 72,000 TapCoins; the
  cache is the reward). The login check credits saves like the others; nobody has it at patch time.
- The design gave it 40 TapCoins, but the class total was already 795 before it, and test_party_classach keeps the
  class achievements at 800 TapCoins or less ("TapCoins stay scarce"). With 5 the total is exactly 800 and the cap
  stays as the developer set it. If 40 is wanted, the cap has to go to 835 or more.

### Test tools
Abilities.lua registers its boosts at load in the "Abilities" group (TestTools.lua's `TCF.RegisterTestBoost`;
Abilities.lua loads after TestTools.lua):
- "Abilities: every rank for this level" (in the group's All): learns every ability the level allows and trains each
  to the highest rank the level allows, free.
- "Abilities: back to rank 1": clears the ranks, keeps what was learned.
- "Abilities: forget all": clears abilities and ranks, for testing a new cat.

Nothing in this system is daily or weekly, so there is no New day or New week reset to register. That was
considered, and the test checks that New day and New week leave ranks alone.

### Tests
- tools/tests/test_ability_ranks.py:
  - data: rank 1 against a frozen copy of the 1.9.0 numbers and learn prices for all 82 abilities; rank levels; every
    rank improves its number and never the cooldown; the anchors of the tables; top rank against rank 1 (damage and
    buffs at most x1.42, heals, shields, wards and passives at most x1.2 and a point or two a rank, Seal of
    Righteousness x1.3 as its table has it); the price formula, spot prices and every class's totals; drain heals;
    plain text everywhere (no exclamation marks or dashes, commas in numbers, every template filled).
  - train: learning unchanged; training refuses with nothing spent (not learned, too low, short with the right line,
    at the top); exact prices one rank at a time; Train all cheapest first, exact spend, one line, stops when the
    TapCoins run out, never above the level.
  - save: a 1.9.0-shaped save loads at rank 1; an untrained cat's fights (all nine classes in Molten Core at 60, a
    level 30 Warlock and a level 36 Paladin) are the same event for event as with the 1.9.0 Abilities.lua and
    Adventure.lua (tools/tests/fixtures/Abilities_1_9_0.lua and Adventure_1_9_0.lua, git show 8f0e281); junk ranks;
    the abilities table holds only true; Reset your cats clears the ranks.
  - combat: nuke, dot, aoe, execute, heal, shield, buff (value and length), stun, the passive and the ward at their
    rank; Drain Life 15% and Death Coil 10% at every rank; a rank written into the save is used at once; the fight
    visuals' stun length; the ability bar's tooltip.
  - ui: every class at levels 1, 24 and 60, with 0 and 10,000,000 TapCoins, full and compact: buttons, rank and
    next-rank texts, Train all (count, state, tooltip, its Yes / No box, then Yes), the row tooltips, and every text
    inside its space. Yes buys exactly the plan the question named when 60,000 TapCoins arrive while the box is open,
    and less when TapCoins were spent meanwhile. Train all's tooltip with nothing left: "New ranks come as your cat
    levels up" below the top, "Every ability is at its highest rank." when nothing more can come.
  - levelup, ach and boosts as above.
- tools/test_harness.py: after learning every ability, every class trains every rank with Train all.
- test_account_cats: the merge keeps the highest rank. test_party_classach: unchanged, its 800 TapCoins cap holds.
- tools/balance.py `--ranks`: PROG, FIXED and SIM train every rank the level allows; without it the cats fight at
  rank 1, as in 1.9.0.

### Balance
Measured with the real 1.9.1 code (TCF:AbilityTrainForLevel against nothing trained): each Adventure zone at its
Auto-advance level with typical median gear of the right quality (q2 under 30, q3 from 30), raids at level 60 with
typical epic gear, 10 minutes each, seeds 1 and 2. Change in kills, then defeats before and after.

| Class | Levels 1-29 | Levels 30-56 | Raids |
|---|---|---|---|
| Warrior | +1.4% (356 > 354) | +7.1% (7 > 2) | +12.6% (77 > 70) |
| Paladin | +2.2% (135 > 129) | +5.7% | +10.7% (19 > 5) |
| Hunter | +2.3% (295 > 291) | +7.0% (8 > 3) | +12.1% (68 > 61) |
| Rogue | +4.2% (279 > 271) | +9.6% | +13.0% (41 > 35) |
| Priest | +2.1% (186 > 180) | +8.2% | +10.9% (16 > 7) |
| Shaman | +2.0% (118 > 112) | +8.3% | +14.5% (29 > 12) |
| Mage | +0.9% (329 > 318) | +9.1% (1 > 0) | +11.5% (38 > 29) |
| Warlock | +2.7% (219 > 213) | +5.6% | +12.1% (29 > 19) |
| Druid | +3.2% (136 > 119) | +6.5% | +10.2% (17 > 3) |

This matches the design's sim (scratchpad sim.py, which set the numbers on the abilities directly, four seeds):
early zones +1-4%, mid levels +5-10%, raids +10-15%. Naxxramas with typical epics is the biggest shift: boss kills
in 20 minutes go Paladin 1 > 13, Shaman 0 > 15, Warlock 2 > 11, Mage 6 > 17, Druid 8 > 20, Priest 16 > 25, while the
Warrior, Hunter and Rogue still kill none there (a gap from before ranks). Molten Core and Blackwing Lair kill rates
rise about 7-21% and no zone is skipped.

Naxxramas is not the only raid that can flip, though. A fully trained cat jumps past whichever raid is walling it
at its gear, not only Naxxramas. `tools/balance.py SHAMAN` with and without `--ranks` (same gear in both): Ahn'Qiraj
(40) with weaker epics (dps 172) goes from a 404 sec clear with 5 defeats to 180 sec with none, and Naxxramas from 252
sec with 3 defeats to 172 sec with 1, while Molten Core goes 150 to 126 sec and Blackwing Lair 108 to 92 sec. A
reviewer's run of the same tool saw Ahn'Qiraj go from 1,276 sec and 27 defeats to 170 sec and none. So a cat stuck at
a raid's gear wall can train its way past it, whichever raid that is. This bears on the growth decision below
(0.40 or 0.30).

The lever if the Naxxramas shift is too much is one number, the 0.40 damage growth (0.30 gives raids about +8-11% in
the design's sim). Raising raid health would punish cats that haven't trained. `tools/balance.py --ranks` runs the
older balance modes with every rank the level allows.

Settings the design tried and turned down: +50% growth with stun durations at classic values (paladin Naxxramas
deaths 26 to 0, heal classes stopped dying in raids), and +25% for heals (heal classes unkillable in raids).

Decisions the developer confirmed or may revisit: the growth curve (+40% at full span for damage, about +17% for
heals and auras, half-classic stun steps), the price formula (about 72,000 per class, keeping the classic class
spread; to flatten it, scale each class to about 72,000), old saves at rank 1 with no care package (the cheapest
gift would be free ranks up to level 20 per cat, about 1,000-2,000 each, through CarePackage.lua; not recommended),
Judgement following Seal of Righteousness, and Trained to the Whiskers with 5 TapCoins (the design said 40; see
Achievements) and a Heroic Cache.

## Rank tables (from the addon's data)

R# = rank, L = level needed. The number is a multiple of DPS (x), or a % (heal and shield: of max health; buff and passive: more damage; ward and defense: less damage taken), or seconds. The price after the comma is the TapCoins to train that rank; rank 1 is learned at the 1.9.0 price (TCF.AbilityCost).

### Warrior: 30 ranks to buy, 72,070 TapCoins in all (2,040 to level 20, 20,570 to level 40)

| Ability | Ranks | Rank, level, number, price |
|---|---|---|
| Heroic Strike (nuke) | 8 | R1 L1 x1.6; R2 L8 x1.7, 100; R3 L16 x1.75, 370; R4 L24 x1.85, 790; R5 L32 x1.95, 1,400; R6 L40 x2, 2,150; R7 L48 x2.1, 3,100; R8 L56 x2.2, 4,200 |
| Battle Shout (buff) | 6 | R1 L4 15% for 20s; R2 L12 16% for 20s, 220; R3 L22 17% for 20s, 840; R4 L32 18% for 20s, 1,750; R5 L42 19% for 20s, 2,950; R6 L52 20% for 20s, 4,550 |
| Rend (dot) | 7 | R1 L6 x1.5; R2 L10 x1.55, 80; R3 L20 x1.65, 700; R4 L30 x1.75, 1,550; R5 L40 x1.85, 2,700; R6 L50 x1.95, 4,200; R7 L60 x2.05, 6,050 |
| Thunder Clap (aoe) | 6 | R1 L8 x0.9; R2 L18 x0.95, 570; R3 L28 x1, 1,350; R4 L38 x1.1, 2,450; R5 L48 x1.15, 3,850; R6 L58 x1.2, 5,650 |
| Execute (execute) | 5 | R1 L24 x3.5; R2 L32 x3.7, 1,400; R3 L40 x3.9, 2,150; R4 L48 x4.05, 3,100; R5 L56 x4.25, 4,200 |
| Shield Wall (defense) | 1 | R1 L28 60% for 8s, unchanged |
| Whirlwind (aoe) | 1 | R1 L36 x1.6, unchanged |
| Mortal Strike (nuke) | 4 | R1 L40 x2.5; R2 L48 x2.65, 3,100; R3 L54 x2.75, 2,950; R4 L60 x2.85, 3,600 |
| Recklessness (buff) | 1 | R1 L50 50% for 12s, unchanged |

### Paladin: 28 ranks to buy, 72,760 TapCoins in all (1,470 to level 20, 19,260 to level 40)

| Ability | Ranks | Rank, level, number, price |
|---|---|---|
| Seal of Righteousness (passive) | 4 | R1 L1 10%; R2 L18 11%, 570; R3 L34 12%, 1,950; R4 L50 13%, 4,200 |
| Holy Light (heal) | 7 | R1 L4 35%; R2 L14 36%, 360; R3 L22 37%, 670; R4 L30 38%, 1,250; R5 L38 39%, 1,950; R6 L46 40%, 2,850; R7 L54 41%, 3,900 |
| Judgement (nuke) | 8 | R1 L6 x1.8; R2 L10 x1.85, 80; R3 L18 x1.95, 460; R4 L26 x2.05, 930; R5 L34 x2.15, 1,550; R6 L42 x2.25, 2,400; R7 L50 x2.35, 3,350; R8 L58 x2.45, 4,500 |
| Hammer of Justice (stun) | 4 | R1 L8 3s; R2 L24 3.5s, 990; R3 L40 4s, 2,700; R4 L54 4.5s, 4,900 |
| Devotion Aura (ward) | 3 | R1 L10 10%; R2 L30 11%, 1,550; R3 L50 12%, 4,200 |
| Consecration (aoe) | 5 | R1 L20 x1.2; R2 L30 x1.3, 1,550; R3 L40 x1.35, 2,700; R4 L50 x1.45, 4,200; R5 L60 x1.55, 6,050 |
| Divine Shield (defense) | 2 | R1 L34 6s; R2 L50 7s, 4,200 |
| Blessing of Might (passive) | 2 | R1 L40 15%; R2 L52 16%, 4,550 |
| Holy Shock (nuke) | 2 | R1 L48 x2.4; R2 L56 x2.55, 4,200 |

### Hunter: 24 ranks to buy, 61,590 TapCoins in all (1,410 to level 20, 11,040 to level 40)

| Ability | Ranks | Rank, level, number, price |
|---|---|---|
| Arcane Shot (nuke) | 8 | R1 L1 x1.5; R2 L12 x1.6, 270; R3 L20 x1.7, 560; R4 L28 x1.75, 1,050; R5 L36 x1.85, 1,750; R6 L44 x1.95, 2,600; R7 L52 x2, 3,650; R8 L60 x2.1, 4,850 |
| Serpent Sting (dot) | 8 | R1 L4 x1.8; R2 L10 x1.85, 120; R3 L18 x1.95, 460; R4 L26 x2.05, 930; R5 L34 x2.15, 1,550; R6 L42 x2.25, 2,400; R7 L50 x2.35, 3,350; R8 L58 x2.45, 4,500 |
| Concussive Shot (stun) | 1 | R1 L8 2s, unchanged |
| Call Pet (passive) | 1 | R1 L10 25%, unchanged |
| Multi-Shot (aoe) | 4 | R1 L18 x1.2; R2 L30 x1.3, 1,550; R3 L42 x1.4, 2,950; R4 L54 x1.5, 4,900 |
| Aimed Shot (nuke) | 6 | R1 L20 x2.8; R2 L28 x2.95, 1,050; R3 L36 x3.1, 1,750; R4 L44 x3.25, 2,600; R5 L52 x3.4, 3,650; R6 L60 x3.55, 4,850 |
| Rapid Fire (buff) | 1 | R1 L26 40% for 15s, unchanged |
| Feign Death (heal) | 1 | R1 L30 25%, unchanged |
| Trueshot Aura (passive) | 3 | R1 L40 10%; R2 L50 11%, 4,200; R3 L60 12%, 6,050 |

### Rogue: 21 ranks to buy, 44,070 TapCoins in all (760 to level 20, 11,770 to level 40)

| Ability | Ranks | Rank, level, number, price |
|---|---|---|
| Sinister Strike (nuke) | 8 | R1 L1 x1.5; R2 L6 x1.55, 45; R3 L14 x1.65, 290; R4 L22 x1.7, 670; R5 L30 x1.8, 1,250; R6 L38 x1.9, 1,950; R7 L46 x1.95, 2,850; R8 L54 x2.05, 3,900 |
| Eviscerate (nuke) | 8 | R1 L4 x2.4; R2 L8 x2.45, 55; R3 L16 x2.6, 370; R4 L24 x2.75, 790; R5 L32 x2.85, 1,400; R6 L40 x3, 2,150; R7 L48 x3.1, 3,100; R8 L56 x3.25, 4,200 |
| Gouge (stun) | 1 | R1 L6 3s, unchanged |
| Evasion (defense) | 1 | R1 L8 50% for 10s, unchanged |
| Slice and Dice (buff) | 2 | R1 L10 20% for 20s; R2 L42 20% for 24s, 2,950 |
| Rupture (dot) | 6 | R1 L20 x2.5; R2 L28 x2.65, 1,050; R3 L36 x2.75, 1,750; R4 L44 x2.9, 2,600; R5 L52 x3.05, 3,650; R6 L60 x3.2, 4,850 |
| Kidney Shot (stun) | 2 | R1 L30 4s; R2 L50 4.5s, 4,200 |
| Blade Flurry (aoe) | 1 | R1 L30 x1.2, unchanged |
| Adrenaline Rush (buff) | 1 | R1 L40 60% for 12s, unchanged |

### Priest: 38 ranks to buy, 80,745 TapCoins in all (2,055 to level 20, 21,795 to level 40)

| Ability | Ranks | Rank, level, number, price |
|---|---|---|
| Smite (nuke) | 8 | R1 L1 x1.4; R2 L6 x1.45, 45; R3 L14 x1.5, 290; R4 L22 x1.6, 670; R5 L30 x1.7, 1,250; R6 L38 x1.75, 1,950; R7 L46 x1.85, 2,850; R8 L54 x1.9, 3,900 |
| Shadow Word: Pain (dot) | 8 | R1 L4 x2; R2 L10 x2.1, 120; R3 L18 x2.2, 460; R4 L26 x2.3, 930; R5 L34 x2.4, 1,550; R6 L42 x2.5, 2,400; R7 L50 x2.6, 3,350; R8 L58 x2.75, 4,500 |
| Power Word: Shield (shield) | 6 | R1 L6 30%; R2 L12 31%, 160; R3 L24 32%, 990; R4 L36 33%, 2,200; R5 L48 34%, 3,850; R6 L60 35%, 6,050 |
| Renew (heal) | 5 | R1 L8 25%; R2 L20 26%, 700; R3 L32 27%, 1,750; R4 L44 28%, 3,250; R5 L56 29%, 5,250 |
| Mind Blast (nuke) | 9 | R1 L10 x2; R2 L16 x2.1, 280; R3 L22 x2.15, 500; R4 L28 x2.25, 800; R5 L34 x2.35, 1,200; R6 L40 x2.4, 1,600; R7 L46 x2.5, 2,150; R8 L52 x2.55, 2,700; R9 L58 x2.65, 3,400 |
| Inner Fire (ward) | 3 | R1 L12 10%; R2 L30 11%, 1,550; R3 L50 12%, 4,200 |
| Psychic Scream (stun) | 1 | R1 L14 3s, unchanged |
| Holy Nova (aoe) | 6 | R1 L20 x1; R2 L28 x1.05, 1,050; R3 L36 x1.1, 1,750; R4 L44 x1.15, 2,600; R5 L52 x1.2, 3,650; R6 L60 x1.25, 4,850 |
| Shadowform (passive) | 1 | R1 L40 20%, unchanged |

### Shaman: 35 ranks to buy, 81,115 TapCoins in all (1,635 to level 20, 24,765 to level 40)

| Ability | Ranks | Rank, level, number, price |
|---|---|---|
| Lightning Bolt (nuke) | 10 | R1 L1 x1.6; R2 L8 x1.7, 100; R3 L14 x1.75, 220; R4 L20 x1.8, 420; R5 L26 x1.85, 700; R6 L32 x1.95, 1,050; R7 L38 x2, 1,450; R8 L44 x2.05, 1,950; R9 L50 x2.15, 2,500; R10 L56 x2.2, 3,150 |
| Earth Shock (nuke) | 7 | R1 L4 x1.4; R2 L8 x1.45, 55; R3 L14 x1.5, 220; R4 L24 x1.6, 990; R5 L36 x1.7, 2,200; R6 L48 x1.8, 3,850; R7 L60 x1.95, 6,050 |
| Healing Wave (heal) | 7 | R1 L6 35%; R2 L12 36%, 160; R3 L24 37%, 990; R4 L32 38%, 1,400; R5 L40 39%, 2,150; R6 L48 40%, 3,100; R7 L56 41%, 4,200 |
| Lightning Shield (ward) | 3 | R1 L8 10%; R2 L32 11%, 1,750; R3 L56 12%, 5,250 |
| Flame Shock (dot) | 5 | R1 L10 x1.8; R2 L18 x1.9, 460; R3 L28 x2, 1,350; R4 L40 x2.15, 2,700; R5 L52 x2.3, 4,550 |
| Searing Totem (passive) | 3 | R1 L12 15%; R2 L30 16%, 1,550; R3 L50 17%, 4,200 |
| Windfury Weapon (buff) | 4 | R1 L30 30% for 20s; R2 L40 32% for 20s, 2,700; R3 L50 34% for 20s, 4,200; R4 L60 36% for 20s, 6,050 |
| Chain Lightning (aoe) | 4 | R1 L32 x1.5; R2 L40 x1.6, 2,150; R3 L48 x1.65, 3,100; R4 L56 x1.75, 4,200 |
| Stormstrike (nuke) | 1 | R1 L40 x2.4, unchanged |

### Mage: 37 ranks to buy, 71,445 TapCoins in all (1,715 to level 20, 17,295 to level 40)

| Ability | Ranks | Rank, level, number, price |
|---|---|---|
| Fireball (nuke) | 11 | R1 L1 x1.7; R2 L6 x1.75, 45; R3 L12 x1.85, 160; R4 L18 x1.9, 340; R5 L24 x1.95, 600; R6 L30 x2.05, 920; R7 L36 x2.1, 1,300; R8 L42 x2.15, 1,800; R9 L48 x2.25, 2,300; R10 L54 x2.3, 2,950; R11 L60 x2.4, 3,600 |
| Frost Armor (ward) | 3 | R1 L1 10%; R2 L10 11%, 180; R3 L20 12%, 700 |
| Fire Blast (nuke) | 7 | R1 L6 x1.3; R2 L14 x1.35, 290; R3 L22 x1.45, 670; R4 L30 x1.5, 1,250; R5 L38 x1.6, 1,950; R6 L46 x1.65, 2,850; R7 L54 x1.7, 3,900 |
| Frost Nova (stun) | 1 | R1 L10 4s, unchanged |
| Arcane Explosion (aoe) | 6 | R1 L14 x1; R2 L22 x1.05, 670; R3 L30 x1.1, 1,250; R4 L38 x1.15, 1,950; R5 L46 x1.2, 2,850; R6 L54 x1.25, 3,900 |
| Blizzard (aoe) | 6 | R1 L20 x2; R2 L28 x2.1, 1,050; R3 L36 x2.2, 1,750; R4 L44 x2.35, 2,600; R5 L52 x2.45, 3,650; R6 L60 x2.55, 4,850 |
| Pyroblast (nuke) | 7 | R1 L24 x3.5; R2 L30 x3.65, 920; R3 L36 x3.8, 1,300; R4 L42 x3.95, 1,800; R5 L48 x4.05, 2,300; R6 L54 x4.2, 2,950; R7 L60 x4.35, 3,600 |
| Ice Block (defense) | 1 | R1 L30 6s, unchanged |
| Ice Barrier (shield) | 4 | R1 L40 40%; R2 L46 41%, 2,150; R3 L52 42%, 2,700; R4 L58 43%, 3,400 |
| Arcane Power (buff) | 1 | R1 L44 30% for 15s, unchanged |

### Warlock: 35 ranks to buy, 88,965 TapCoins in all (2,005 to level 20, 23,115 to level 40)

| Ability | Ranks | Rank, level, number, price |
|---|---|---|
| Shadow Bolt (nuke) | 9 | R1 L1 x1.7; R2 L6 x1.75, 45; R3 L12 x1.85, 160; R4 L20 x1.9, 560; R5 L28 x2, 1,050; R6 L36 x2.1, 1,750; R7 L44 x2.2, 2,600; R8 L52 x2.3, 3,650; R9 L60 x2.4, 4,850 |
| Immolate (dot) | 7 | R1 L1 x1.5; R2 L10 x1.6, 180; R3 L20 x1.7, 700; R4 L30 x1.8, 1,550; R5 L40 x1.9, 2,700; R6 L50 x2, 4,200; R7 L60 x2.1, 6,050 |
| Corruption (dot) | 6 | R1 L4 x2; R2 L14 x2.15, 360; R3 L24 x2.25, 990; R4 L34 x2.4, 1,950; R5 L44 x2.55, 3,250; R6 L54 x2.7, 4,900 |
| Fear (stun) | 3 | R1 L8 3s; R2 L32 3.5s, 1,750; R3 L56 4s, 5,250 |
| Summon Voidwalker (ward) | 1 | R1 L10 15%, unchanged |
| Drain Life (drain) | 6 | R1 L14 x1; R2 L22 x1.05, 670; R3 L30 x1.1, 1,250; R4 L38 x1.15, 1,950; R5 L46 x1.2, 2,850; R6 L54 x1.25, 3,900 |
| Rain of Fire (aoe) | 4 | R1 L20 x1.8; R2 L34 x1.95, 1,950; R3 L46 x2.1, 3,550; R4 L58 x2.25, 5,650 |
| Shadowburn (execute) | 5 | R1 L24 x3; R2 L32 x3.15, 1,400; R3 L40 x3.35, 2,150; R4 L48 x3.5, 3,100; R5 L56 x3.65, 4,200 |
| Death Coil (drain) | 3 | R1 L42 x2; R2 L50 x2.1, 3,350; R3 L58 x2.2, 4,500 |

### Druid: 32 ranks to buy, 71,965 TapCoins in all (1,055 to level 20, 19,665 to level 40)

| Ability | Ranks | Rank, level, number, price |
|---|---|---|
| Wrath (nuke) | 8 | R1 L1 x1.5; R2 L6 x1.55, 45; R3 L14 x1.65, 290; R4 L22 x1.7, 670; R5 L30 x1.8, 1,250; R6 L38 x1.9, 1,950; R7 L46 x1.95, 2,850; R8 L54 x2.05, 3,900 |
| Healing Touch (heal) | 7 | R1 L1 35%; R2 L8 36%, 100; R3 L14 37%, 220; R4 L26 38%, 1,150; R5 L38 39%, 2,450; R6 L50 40%, 4,200; R7 L60 41%, 6,050 |
| Moonfire (dot) | 10 | R1 L4 x1.6; R2 L10 x1.65, 120; R3 L16 x1.75, 280; R4 L22 x1.8, 500; R5 L28 x1.85, 800; R6 L34 x1.95, 1,200; R7 L40 x2, 1,600; R8 L46 x2.05, 2,150; R9 L52 x2.1, 2,700; R10 L58 x2.2, 3,400 |
| Entangling Roots (stun) | 3 | R1 L8 3s; R2 L28 3.5s, 1,350; R3 L48 4s, 3,850 |
| Rejuvenation (heal) | 4 | R1 L10 20%; R2 L22 21%, 840; R3 L40 22%, 2,700; R4 L58 23%, 5,650 |
| Cat Form (passive) | 1 | R1 L20 15%, unchanged |
| Ferocious Bite (nuke) | 4 | R1 L32 x2.4; R2 L40 x2.55, 2,150; R3 L48 x2.65, 3,100; R4 L56 x2.8, 4,200 |
| Hurricane (aoe) | 3 | R1 L40 x2; R2 L50 x2.15, 4,200; R3 L60 x2.25, 6,050 |
| Barkskin (defense) | 1 | R1 L44 30% for 12s, unchanged |
