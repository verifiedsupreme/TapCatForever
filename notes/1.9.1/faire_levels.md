# 1.9.1 Darkmoon Faire deck levels (the core)

The developer's note: the Faire decks fill up too fast, "it shouldnt ever ever stop", and "there should be like SOME
end to it at some point? but realistically no". Of the three designs (A deck levels, B new decks forever, C a Faire
Level), the developer chose A, "Deck levels", and "Core in 1.9.1". The design and its critique are in the workflow
journal (wf_2e1abe44-41b); where their numbers differ, the critique's are used here. This is the core as built. The
editions past Gilded (Prismatic, Starlit, Moonlit, Nightmare, Eclipse), their frames, looks and titles, come in 2.0.

## For players
**Your Darkmoon decks keep going.** A deck you turned in to Professor Paleo is now Level 1, and his re-deal is now a
raise: one Spare of each of the deck's 8 cards raises it a level, again and again, all the way to Level 100, where
it reaches its final edition, Eternal. Each raise pays a Heroic Cache, TapCoins (750 at Level 2 and 25 more each
level, up to 1,250) and Faire Tokens (60 at Level 2 and 10 more each level). Paleo pays the TapCoins for one raise
of each deck a day; the Heroic Cache and the tokens come with every raise. A card with no Spare yet? Lhara's Wild
Cards stand in for it, for Faire Tokens, right in the raise (Uncommon 30, Rare 80, Eight 250, Ace 600, a tenth more
for each level the deck has past 1). A Wild Card is used up by its raise. Every raised deck has Gilded frames, and
the Album shows each deck's level, a green dot under each card whose Spare is ready, and "Ready to raise" or what
is missing with the Wild Cards' cost; a ready deck glows, and "Raise all ready" raises everything your Spares allow.
Your four decks' levels added up are your Collector Level: a Darkmoon Deck Box every 5 levels, a title at 10, 25,
40, 60, 80 and 100 and every 50 after that, and a board of its own on the Leaderboard. All four decks Eternal makes
you "the Eternal Collector". Lhara's "keep one of each" is now "keep what raises use" (one of each card, and every
full set a deck has, so a raise that is ready is never traded away), and the Ticket Booth and the
Darkmoon Faire switch tell you when Paleo can raise a deck. If a deck of yours was already re-dealt and your save
counted it, it starts at 1 + its re-deals.

(Short What's new line: "Darkmoon decks have levels: Professor Paleo raises a turned-in deck with a Spare of each
card, all the way to Eternal at Level 100. Wild Cards from Lhara fill the gaps, and Collector Level adds them up.")

## What changed
### The rules (FaireLevels.lua, new; the numbers in FaireData.lua)
- `db.faire.levels[deck]`: a turned-in deck's level (missing means 1; a deck not turned in is 0). `TCF:FaireDeckLevel`,
  `TCF:FaireCollectorLevel` (the four added up).
- The raise: `TCF:FaireRaise(key, wild, class, quiet)` takes one Spare of each card; with `wild`, Wild Cards stand in
  for the missing ones, paid for in tokens and used up there. Raising to Level L pays a Heroic Cache (to the "Deal
  for" cat), `min(1,250, 700 + 25 x L)` TapCoins and `40 + 10 x L` Faire Tokens (`TCF.FaireLevelCoins`,
  `TCF.FaireLevelTokens`). Level 100 (`F.LEVEL_MAX`) is the last: "Eternal", the deck's title "Eternal <title>"
  (which hides its Gilded title through `TCF:TitleHidden`), and all four Eternal: "the Eternal Collector".
  `TCF:FaireRaiseNeeds(key)` says what a raise takes; `TCF:FaireCanRaise(key, wild)` says why not ("turnin",
  "eternal", "spares", "tokens"). `TCF:FaireRedeal` and `TCF:FaireCanRedeal` are kept as a raise with Spares alone.
- Wild Cards: `TCF.FaireWildPrice(rarity, L) = floor(F.WILD_PRICE[rarity] x (1 + 0.1 x (L - 1)))` for a deck at
  Level L now (30, 80, 250, 600). They are bought for one raise and used up by it: never a Spare, never sold back.
  No loop: a raise all of Wild Cards costs `1,180 x (0.9 + 0.1 x L)` tokens and pays `40 + 10 x (L + 1)`.
- `TCF:FaireRaiseAll()`: "Raise all ready", every deck its Spares alone can raise, lowest level first, again and
  again.
- Notices (`TCF.FaireRaiseNotices(list)`): one line for the raise or raises ("Paleo raises Beasts to Level 5: a
  Heroic Cache, 825 TapCoins and 90 Faire Tokens."; "Paleo raises your decks 24 times: ..." for more than two decks
  or when a deck's TapCoins were held), then the Eternal edition and the Collector Level's rewards each on a line of
  their own ("Collector Level 80: 5 Darkmoon Deck Boxes and 2 titles, the newest Keeper of the Album."). Each fits
  a notice's two lines (Notices.lua), so the reward is never the part cut off; a held raise only adds "TapCoins
  again tomorrow." and the dialog and tooltips say why.
- Collector Level (`F.COLLECTOR_*`): a Darkmoon Deck Box every 5; titles at 10 "the Card Collector", 25 "Darkmoon
  Collector", 40 "Sayge's Favourite", 60 "Paleo's Prized Pupil", 80 "Keeper of the Album", 100 "Grand Collector of
  the Faire", 150 "Master of the Darkmoon Deck", 200 "the Faire's Own", 250 "Silas's Honoured Guest", 300 "Legend
  of the Darkmoon Faire", 350 "Dealer of Destinies" and 400 "the Eternal Collector". `db.faire.collectorPaid` is
  the level given up to, so nothing is given twice.
- Editions: `F.EDITIONS` holds all seven (Gilded from 2, Prismatic 3, Starlit 5, Moonlit 8, Nightmare 12, Eclipse
  16, Eternal 100) and `F.EDITION_CYCLE = 4` for 2.0's numerals. The five marked `later` are never shown or named
  in 1.9.1: `TCF.FaireEdition(level)` skips them (`TCF.FaireEdition(level, true)` is the hook for 2.0).
- The migration: a save with `db.faire.redeals[deck]` (a re-deal count) starts each turned-in deck at 1 + its
  re-deals, once, removes the count and gives that Collector Level's Deck Boxes and titles. 1.9.0 never counted
  re-deals, so a 1.9.0 save starts every turned-in deck at Level 1.
- Lhara's "keep what raises use": `TCF:FaireSellSpares(nil, nil, "raise")` keeps, of each card whose deck can
  still be raised, every full set the deck has now (the fewest Spares of any of its 8 cards, no more than the levels
  left to 100) and at least one (`TCF.FaireRaiseKeep`); none of an Eternal deck's. So the button never trades away
  a raise that is ready.
- A level set any other way than a raise (an old re-deal count, a test boost) that reaches 100 gives the deck's
  Eternal title, and all four "the Eternal Collector", as a raise does.
- Save data: `levels`, `raiseDay[deck]` (the server day the deck's raise last paid TapCoins), `collectorPaid`,
  `stats.raises`, `stats.wilds`, all repaired on load (`TCF.FaireRepairLevels`, from Faire.lua's repair).

### The day-one guard
A 1.9.0 veteran comes to 1.9.1 with a big token pile (nothing was left to buy) and a pile of Spares. Measured
through the real code (a year of 1.9.0 play, re-deals as they came, Spares never sold, then the first day of
1.9.1 raising with Wild Cards while the tokens last): casual 1,050 Spares and about 8,000 tokens make 13 raises
on day one, heavy 2,000 Spares and about 18,500 tokens make 26 or 27 (the Spares alone raise nothing more: the
re-deals already used every Ace). Without a guard that is about 10,000 TapCoins (casual) and 23,000 (heavy) at once.
**Chosen: a deck's raise pays its TapCoins once a server day** (`raiseDay`, with the Faire's `newDay` rule, so a
moved clock or time zone never opens it); the Heroic Cache and the tokens come with every raise. Day one then pays
3,000 TapCoins (four decks at Level 2), plus 13 or 27 Heroic Caches, 3 or 6 Deck Boxes from Collector Level, and
the levels. Regular play almost never meets it: in two years of the sims below no paid raise was ever held back.
The raise dialog and the Album's tooltips say "Paleo pays TapCoins for one raise of each deck a day"; the notice
says "TapCoins again tomorrow". The New day test reset clears it.

What the guard does not hold back, as the spec asks: every raise's Heroic Cache and tokens, and the Collector
Level's Deck Boxes and titles. A veteran with a very big pile (a probe with 50 Spares of every card) gets 200
raises from one click of Raise all ready: 3,000 TapCoins, 200 Heroic Caches, about 61,000 Faire Tokens, 40 Deck
Boxes and 8 titles. Real 1.9.0 piles are far smaller (the re-deals already used every Ace; the measured veterans
above make 13 to 27 raises on day one), so this is left as it is. If day one should be smoother still, the
Heroic Caches can be held the same way as the TapCoins (`raiseDay`).

### The UI (UI_Faire.lua, UI_FaireLevels.lua new, UI_FaireBounties.lua)
- The Album row: the level badge ("Lv 4") and the edition (Gilded, Eternal) under the deck's name, "Next: Level
  5" and "7 of 8 Spares", Gilded frames for every card of a raised deck (`MiniCard:Set(..., gilded)`), a dot
  under each card (green: its Spare is ready), and right of the cards "Ready to raise" or what is missing with
  the Wild Cards' cost on two short lines ("Missing the Ace / Wild Card / 780 tokens", "Missing 8 cards / Wild
  Cards / 12,744 tokens"), the same form at any count. A deck its
  Spares can raise glows (a gold glow behind Raise and a pulsing gold edge). The cards are 32 wide, 35 apart.
- The raise moment: after a raise the row's cards flip one after another (0.32 s each, 0.06 s apart) and "Level
  N" rises from the badge (the view's one OnUpdate; no garbage).
- Collector Level: at the top right of the Album, and above the Faire prizes a bar to the next Deck Box ("a Deck
  Box and a title at 40"; the bar is 100 wide so that line has 176), with every milestone in its tooltip, and
  "Raise all ready". The prizes' count moved
  right of their icons.
- Professor Paleo's raise dialog (`TCF:FaireOpenRaise(key)`, Raise on a row): the deck's Ace, "Raise Portals:
  Level 2 to Level 3", its 8 cards with "Spare" or "Wild Card" and its price, what the level brings (the Heroic
  Cache, the TapCoins or "paid today", the tokens, a Collector Level reward, Gilded frames at Level 2, Eternal at
  100), the tokens you have and what the Wild Cards use ("Each level pays 25 more TapCoins, up to 1,250" only
  while a raise pays less than 1,250), and "Raise" or "Raise with 3 Wild Cards".
- Lhara's Curios: "Keep for raises" (it was "Keep what raises use"); with every card found, "Wild Cards for Professor Paleo's raises" lists
  each deck's level, what its next raise is missing and the Wild Cards' cost, with a Raise button to the dialog
  (two small tabs while some cards are missing too). An Eternal deck's row has no button.
- The Ticket Booth: a Professor Paleo card under the four cards: your Collector Level and "Paleo can raise your
  Elementals deck to Level 8" (Raise opens the dialog), a deck ready to turn in, or the next raise and its Wild
  Cards. With Silas's old pouches showing, the footnote makes room for it.
- `TCF:FaireWaiting` (the switch's glow and its list): a deck Paleo can take or raise with its Spares alone.
- The ticket strip: tickets and tokens with commas (`TCF.Commas`), its width kept clear of "Deal for", and the
  short words ("1,240 Tickets   23,480 Tokens") when the long ones wouldn't fit (`TCF.FaireStripText`).
- The Leaderboard (Leaderboard.lua, UI_Leaderboard.lua): an eighth L2 field, the Collector Level (`x.fc`), after a
  seventh (zeros when there are no mine numbers), sent once a deck is turned in; a "Collector Level" board, the
  13th in the Professions section (the boards' icons are 24 px, 26 apart, so the heading still fits). A Collector
  Level past 400 (four decks at Level 100) is never read or kept. The three privacy texts (the Leaderboard's join
  panel, the Settings checkbox's tooltip and the CurseForge page, from tools/make_curseforge.py) list "your Darkmoon
  Faire Collector Level"; the join panel's paragraphs now sit one under the other, so a longer one pushes the rest
  down instead of running into the next heading.
- Test boosts (Faire): "Every deck turned in, a Spare of every card", "Every deck up a level", "Every deck to
  Level 10", "Every deck to Level 99"; New day clears `raiseDay`.

## Numbers (tools/faire_balance.py --levels 730 1,2,3)
The balance sim now plays Professor Paleo too (`run(lua, profile, days, paleo, fast, seed)`): "redeal" is 1.9.0's
re-deal (Spares only, 750 TapCoins each), "raise" is deck levels, raising the lowest deck first with Wild Cards
whenever the tokens cover them and trading the Spares raises don't use. Two years, three seeds, through the real
code (fast: no taps or expeditions, which don't touch the Faire). TapCoins from Paleo, per playing day for casual:

| | Casual re-deals | Casual raises | Heavy re-deals | Heavy raises |
|---|---|---|---|---|
| TapCoins a day, year 1 | 17 to 20 | 68 to 75 | 37 to 45 | 125 to 134 |
| TapCoins a day, year 2 | 32 to 40 (37) | 100 to 103 (101) | 55 to 62 (58) | 146 to 158 (151) |
| Raises (year 1 + year 2) | 6 to 7 + 11 to 14 | 22 to 24 + 27 to 28 | 18 to 22 + 27 to 30 | 51 to 54 + 45 to 48 |
| Wild Cards in 2 years | none | 42 to 46 (about 31,000 tokens) | none | 76 to 91 (about 71,000 tokens) |
| Deck levels after 2 years | 4 to 10 | 12 to 15 | 9 to 20 | 24 to 28 |
| Collector Level after 2 years | 22 to 24 | 54 to 55 | 49 to 56 | 100 to 106 |
| Tokens left | about 28,000, nothing to buy | 200 to 500 | about 62,000, nothing to buy | 600 to 2,000 |

- Against the regular TapCoins before the weekly (tools/tests/test_faire_balance.py, 8 weeks: casual 1,491 a playing
  day, heavy 3,419 a day): year 2 is **+64 a casual playing day (+4.3%)** and **+94 a heavy day (+2.7%)**; year 1
  +54 (+3.6%) and +88 (+2.6%). With the weekly (casual 11,491, heavy 10,562) that is +0.6% and +0.9%. It stays
  bounded: TapCoins are capped at 1,250 a raise, and the raises are held by the Ace (any one Ace about once per
  745 draws) and the Wild Cards' rising price.
- Heroic Caches: one a raise, so about 27 a year casual (13 more than re-deals) and 46 to 53 heavy (19 to 32 more).
  At the shop's 2,500 that is about 32,000 and 50,000 TapCoins' worth a year, but they hold Rare and Epic gear for
  the cat's level, not TapCoins; under 2% of a heavy year.
- The token dead end is gone: tokens now buy Wild Cards and end the two years at a few hundred, not tens of
  thousands. Players reach Level 100 only after years: heavy is about Level 25 a deck after two years.
- tools/tests/test_faire_balance.py (8 weeks, no raises) is unchanged; tools/tests/test_faire_levels.py runs a short
  heavy raise run (120 days).

## Tests
- tools/tests/test_faire_levels.py (new): the formulas, the migration, the raise and Wild Cards, no token loop, Wild
  Cards never Spares, the day-one guard (Raise all ready on a veteran's pile pays four decks' TapCoins, every
  Cache and token; the New day reset; a moved clock), Collector Level's Deck Boxes and titles once up to 400, the
  Eternal end and its titles, the Leaderboard field, editions, the Album, dialog, Lhara, Booth, switch and strip in
  the full and compact layouts with 134 widths checked, the raise moment, plain text, the boosts, and a 120 day run.
  Also: every raise notice fits two notice lines (the longest: 8 Wild Cards on the Elementals at Level 98 after
  its TapCoins today, two decks at once, a veteran's 200 raises, all four to Eternal), keep what raises use keeps
  full sets, a Collector Level past 400 is refused, the dialog's foot line stops at the cap, an Eternal deck's Wild
  Card row has no button, and the boost and the migration to Level 100 give the Eternal titles.
- Updated: test_faire (the re-deal is a raise to Level 2: 750 TapCoins, 60 tokens), test_faire_view (Raise opens the
  dialog; keep what raises use), test_faire_sides (its full save has deck levels, and the raise dialog is swept in
  the four layouts: 32 pages fit), test_merge180_review (13 Professions boards), test_mine_trade (the mine's
  seventh field without the Collector Level after it).
