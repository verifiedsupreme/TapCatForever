# 1.9.2 hotfix

## Fixes

- The big Change button next to your cat's title is now a small gold pencil. Click it, or the title itself, to choose your title.

## For the developer

- Title line: UI.lua's 60 px Change button is a 14 px pencil (Art/ui_edit.tga, made by tools/make_title_edit_art.py) 5 px after the title, dimmed until hovered, with a 3 px larger click area. A long title only steps down to the small font when it would not fit; every title in the game stays at the normal size. Tested in tools/tests/test_title_ui.py.
