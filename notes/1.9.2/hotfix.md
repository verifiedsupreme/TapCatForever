# 1.9.2 hotfix

## Fixes

- The big Change button next to your cat's title is now a small gold pencil. Click it, or the title itself, to choose your title.
- Party members on 1.9.2 now see your cat's title, even when your cat wears a lot of cosmetics. A new title reaches them within a few seconds.
- A friend's title shows in their party cat's tooltip and at the top of their profile, which now updates while it is open. When a friend's version sends no title, their level title shows.
- Death roll and rock paper scissors show each cat's title under its name, yours too.

## For the developer

- Title line: UI.lua's 60 px Change button is a 14 px pencil (Art/ui_edit.tga, made by tools/make_title_edit_art.py) 5 px after the title, dimmed until hovered, with a 3 px larger click area. A long title only steps down to the small font when it would not fit; every title in the game stays at the normal size. Tested in tools/tests/test_title_ui.py.
- Party titles: the title only travelled as k= in the party message while it fitted 240 bytes, after the look, so a dressed cat's title never went out, and a U1 without k= wiped the title a friend had. Now an H1 or U1 sent without k= is followed at once by "K1;k=<title>,z=<tag>" (under 60 bytes; older versions skip it), a U1 without k= keeps the known title, and a title change is sent like a look change. New TCF.PartyTitle(m) (their title, else their level title) is used in the party row tooltip, the profile and the death roll / RPS arena. The profile's cat sits 6 px lower so tall looks clear the title line (test_cat_clip), and its room below is 34 px (was 40) so it keeps 6 px clear of the gear row. A K1 the game throttles is sent again with the next update. Friends still on 1.8.0 to 1.9.1 with a dressed cat send no K1, so they show their level title until they update.
