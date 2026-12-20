# 1.9.1 the Quests tab's two sides

The developer's note: "the darkmoone faire doesnt really make sense for the quests that are for it. and like when
you click on darkmoone faire you cant get back to quests unless you exit darkmoone. maybe have its own quests on
that tab or something? also give a way to go back?" Of the three mockups, Design C was chosen: one Quests tab
with two sides. This is that design as built.

## For players
**The Quests tab has two sides.** A switch at the top of the Quests tab shows "Quests" (with how many are ready to
hand in) and "Darkmoon Faire" (with your Prize Tickets), and it stays there on both sides, so the way back is
always where you clicked to get in. The Faire half glows when something waits for you there: a Deck Box, a Ripe
or Golden coffer, Sayge's free Reading, 50 tickets or more, or a new banner. Clicking the Quests tab always brings
you back to your quests, and the ticket in the window's header opens the Faire and, clicked again, goes back.
Faire Bounties are called Daily Quests again: the same quests, the same TapCoins and Prize Tickets and the same
reroll. Silas's Purse, Yebb's Time-Lock Coffer, the Faire Week punch card, the Ticket Jar and Silas's old pouches
moved to the Faire's new first page, the Ticket Booth, and one line under your daily quests shows how far the
Purse is and takes you there. On the Professions tab, clicking the tab again while the Fargodeep Claim is open
takes you back to the Professions page, like its Back button.

(Short What's new line: "The Quests tab has two sides: your quests, and the Darkmoon Faire with its new Ticket
Booth. Faire Bounties are Daily Quests again. Clicking the Professions tab again leaves the Fargodeep Claim.")

## What changed
### The switch (UI_Faire.lua, `TCF.UI.FaireSwitch`)
- (As merged, after the Night Fair, faire_night.md; noted at the 1.9.1 review) The switch is now a 238 x 26 toggle pill.
  Its Quests half has a badge with the quests ready to hand in, shown on the Quests side (the Quests tab itself says
  "Quests (1)" on both sides), and the word steps a few px left while the badge shows. Your Prize Tickets sit in the
  ticket counter pill beside the switch on the Faire side, not on the switch. The lines below are how this branch first
  built it.
- A 536 x 32 panel at the top of the Quests page (`win.faireSwitch`), built on the page itself, so it shows on
  both sides. Its halves are `sw.quests` ("Quests", and "N ready" in green when quests are ready to hand in) and
  `sw.faire` ("Darkmoon Faire" and your tickets, short past 9,999). The side you are on is lit (red for Quests,
  purple for the Faire, a gold edge); the other is dim.
- The Faire half glows while you are on the Quests side and something waits at the Faire (`TCF:FaireWaiting()`):
  a Deck Box, a coffer that is Ripe or Golden, Sayge's free Reading, 50 tickets or more (a Spread of Five), or a
  banner the Table hasn't shown. Its tooltip lists what waits. While it glows the half keeps a purple fill, gold
  words and its ticket in colour with a pulsing gold edge, and a soft gold halo sits behind it on the switch (just
  6 px round the half), so it reads as "come here" rather than washed out. The header ticket keeps its own rule (50 tickets or
  a new banner), so it doesn't glow every day for the free Reading.
- The Faire side (`win.faireView`) now starts 38 px down the page, under the switch, instead of covering the page.
  The Quests side is its own frame (`win.questSide`, UI.lua) and hides while the Faire shows.

### The way there and back
- `win:ClickTab(i)` (UI.lua) is what the text tabs, the round icon tabs, the compact round buttons and the
  compact menu now call; it runs `win:OnTabClick(i, again)` before selecting the tab. `win:SelectTab` is
  unchanged, so code that selects a tab (the Leaderboard, loot toasts, the takeovers) behaves as before.
- The Quests tab clicked while the Faire shows goes to the Quests side (UI_Faire.lua wraps `OnTabClick`).
- The header ticket shows the Faire side, and a second click goes back. "Showing" means the window is open on the
  Quests tab with nothing over the page: with the compact character view or the page menu over it, the click
  shows the Faire rather than going back. Its tooltip says which a click does.
- Closing the window goes back to the Quests side for next time: a child frame of the window (`win.faireWatch`)
  does it in its OnHide, the same pattern as the News and Discord watches. The Faire page you were on is still
  remembered.
- Switching sides (either way, and leaving the tab from the Faire side) closes the weekly picker. The picker is
  now 536 wide, as wide as the switch above it, so the Quests side's headings no longer peek out at its sides.
- The compact menu reads "Quests" on both sides: the switch under it says which side you are on.
- Every other way in still works: the Compendium's "Open the Faire" (the Album), Silas's old-pouch window (Sayge's
  Table) and the Purse line's "Ticket Booth >".
- The red "Bounties" button in the sub tab row is gone, and so is the "Darkmoon Faire" button that sat on the
  Quests page (`win.faireQuestBtn`).

### The Fargodeep Claim's tab, for consistency (UI_Window.lua)
- Clicking the Professions tab while the Fargodeep Claim's takeover is open on it now goes back to the
  Professions page, as the sign's "Back to Professions" button does (`win:OnTabClick` closes the open takeover
  whose home tab was clicked again; the takeover's `canClose` is still asked). Clicking the tab from another tab
  shows the mine again, as before. In compact, when the character view covers the mine, the first click only
  brings the mine back; a second click closes it. Nothing else changed: the mine keeps the player where they
  were, as its Back button already did.

### The Quests side (UI.lua, UI_FaireBounties.lua)
- "Faire Bounties" is "Daily Quests" again in what players see: the heading ("new quests in 3h 12m"), the help line,
  the reroll button's tooltip ("Reroll this quest") and its refusals, the Purse's tooltip, the coffer's tooltip,
  the chat lines ("Quest rerolled", "Silas paid out yesterday's finished quests"), the Purse's celebration ("All
  three daily quests") and the Faire's ticket tooltip. The code and the save keep the bounty names
  (FaireBounties.lua, `db.faire.bounty`). The old 1.8.0 and 1.9.0 notes, the CHANGELOG and the held 1.9.0 What's
  new still say Faire Bounties; they describe those versions.
- Under the dailies one purple line (`win.purseLine`, `TCF.UI.PurseLine`): "Silas's Purse: 0 of 3. Finish all
  three for 20 more tickets." (the tickets are `F.PURSE_TICKETS`), "Silas's Purse: 3 of 3, given today. Back after
  the reset." once given, and, when Yebb's coffer is Ripe or Golden, "Yebb's coffer is Ripe. Open it at the Ticket
  Booth." in gold with a soft gold glow. The line is one line of 356 px with no word wrap, so every text stays
  within 60 characters (the test checks each state). "Ticket Booth >" opens the Booth. The
  Purse's swell and a rerolled quest's flash play on this line now.
- The layout: the switch (y -4 to -36), Daily Quests (-42), three rows (-64, -126, -188), the Purse line (-250),
  Weekly Quest (-284), the weekly row (-306), Weekly Commissions (-368), the help line at the bottom. The purple
  strip is gone, and with it the "Comes with the Purse" text that ran into the weekly heading.

### The Faire side (UI_Faire.lua, UI_FaireBounties.lua)
- Sub tabs: Ticket Booth (new, first), Sayge's Table, Odds, Album, Lhara's Curios, History, 86 px each, 90 apart.
- The Ticket Booth (`TCF.UI.TicketBooth`, the page `v.pages.booth`) is the Faire's first page and its default:
  - Silas's Purse: its three pips, "0 of 3" or "Given today", and what it pays.
  - Yebb's Time-Lock Coffer: the three brass gauges, when it turns Ripe or Golden, "Ripe at 4h, Golden at 8h" (from
    `F.COFFER_RIPE` and `F.COFFER_GOLDEN`) and its Open button (it asks first before Golden, as before).
  - The Faire Week punch card: the card with its stamps and prize marks, "0 of 7 stamps", the next prize, and an
    "Open a Deck Box" button while one waits ("A Deck Box at stamp 6" otherwise).
  - The Ticket Jar (moved off Sayge's Table): "N of 30 today" with a bar and the jar filling.
  - Silas's old pouches (moved off Sayge's Table): shown only while your cats hold some, with "Old pouches (N)".
  - A footnote: Prize Tickets also come from your daily quests, the weekly quest and Weekly Commissions.
  - The coffer's pop, the Purse's swell and a new stamp play here when the Booth shows (what happened while it
    was closed plays the next time it opens). One OnUpdate, nothing created while it plays.
- `db.ui.faireView` gains "booth"; the Booth, the default, is not stored ("table" now is). An older build reads
  "booth" as unknown and opens its Table. No quest or Faire data changed.
- Height: the switch costs 38 px of the Faire side, so every page was made to fit:
  - the top row is 6 px tighter (sub tabs at -6, tickets at -36, "Deal for" at -32; the pages start at 58, was 64)
  - Sayge's Table: the Ticket Jar line and the old pouches button moved to the Booth
  - Odds: rows 52 apart (was 54); the Spread and Deck Box footnote is a tooltip on the page's title and on the
    long-run line (with the long-run line in it too, read with `GetText`)
  - Album: deck rows 74 high and 78 apart (was 80 and 84), the prizes 28 px higher
  - Lhara's Curios: everything 10 to 24 px higher, the missing cards' rows 72 apart (was 76)
  - History: 14 rows 24 apart (was 26), so a page still holds 14

## Tests
- tools/tests/test_faire_sides.py (new): the switch on both sides, every way there and back (switch, text tab,
  round button, compact menu, header ticket twice, closing the window, leaving the tab, the weekly picker, the
  Compendium and Silas's links, a takeover's tab), the glow rule case by case, the Purse line's words and button,
  the Ticket Booth's buttons, and a layout sweep: every shown text, texture, button and panel on the Quests side,
  the switch, the weekly picker and all six Faire pages, placed from recorded points and sizes, stays inside the
  560 x 494 page with no panels overlapping, in the full, narrow, compact and compact-menu layouts.
- test_faire_view.py: the switch instead of the Quests button and the Bounties button, the Booth as the default
  page, the Odds footnote in its tooltip, the switch's glow in the garbage check.
- test_faire_bounties.py: the Purse line instead of the strip, the coffer and stamp pops played on the Booth, the
  reroll tooltip's new words.

## Pictures
The renders of the Quests side and every Faire page in the full, narrow and compact layouts were made with the
window renderer from the test harness (DejaVu stands in for WoW's font, so text runs a little wider than in game,
and the History rows, which cut long lines short in game, wrap in the renders).

## Left as they were
- The header ticket's glow rule (see the switch above).
- The Shop's Darkmoon card still draws cards without opening the Faire.
- Sayge's Table keeps its own "Open a Deck Box" draw button; the Booth's punch card has one too, next to where
  the Deck Box comes from.
- The developer asked whether the Faire could have its own quests. The Ticket Booth gathers the Faire's own goals
  (the Purse, the coffer, the punch card, the Jar) in one place, but there are no Faire-only quests: that would be
  new content with its own rewards, and is a question for the developer.
