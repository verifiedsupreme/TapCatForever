# 1.9.3: Party Games

## For players
- The Casino tab now has two sides. Pick them on the sign at the top: Casino has Slots, Blackjack and Solitaire, and Party Games has Death roll and Rock paper scissors, each with its own button. Each side opens on the game you played there last.

## What changed
- UI_Casino.lua: a two-way switch on the sign (in place of "Just for fun"), like the Adventure tab's switch row: Casino and Party Games, 118 x 18 under the title. In the compact window the Casino is drawn at about half size, so the switch moves into the empty strip right of the sign as two 240 x 40 buttons with the huge font, and the sign keeps only its title.
- Each section has its own game buttons in the room the four had (x 9 to 338, 3 apart): Casino three, Party Games two. The header strip (bets and stats lines, 534 px from x 346) is unchanged and shows the game on screen (in Party Games, the game the arena shows).
- Rock paper scissors has its own button. Both party games still play in the one shared arena (UI_DeathRoll.lua, UI_RPS.lua, the same multiplayer code): the arena's view is still "deathroll", and its button picks the game through DR.ShowGame. The arena's own "Death roll / Rock paper scissors" switch is kept but hidden. As before, the game can't change while one is being played: the other game's button is greyed out until it ends (DR.CanShowGame), and opening Party Games shows the game being played.
- Remembered games: the Casino section's last game is db.casino.casinoGame, Party Games' is the arena's own saved game (db.deathRoll.game). db.casino.view is unchanged, so an old save that had Death roll open lands in Party Games (on rock paper scissors if that was the arena's game), and an older version reading a new save still opens the right page.
- The banner strip: the top of Party Games keeps a strip 22 high and 870 wide (cv.bannerSlot) between the header lines and the arena, which is 24 px shorter (432). When TCF.UI.InviteBanner(parent) exists it is called once with the strip (a banner placed nowhere fills it); without it the strip stays empty. The strip shows only in Party Games.
- Shortcuts: cv:SetView("rps") opens rock paper scissors, SetView("party") and SetView("casino") a section's last game; Solitaire's opener and an accepted death roll or rock paper scissors challenge land in the right section. The compact menu button says "Casino: Party Games" in that section, and the round Casino button's tooltip names both sides. There is no /tcf casino command to update.

## Tests
- tools/tests/test_casino_party.py (new): the switch, each section's buttons and lit game, the Rock paper scissors button and the stats line, remembered games, old saves, the other party game greyed out while one runs, the banner strip and InviteBanner (and one that fails), compact and its menu, shortcuts, plain texts.
- tools/tests/test_casino_layout.py: each section's game buttons fit, and the Party Games strip, arena and switch are placed right in the full, narrow and compact windows.
