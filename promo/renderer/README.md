# Window renderer (promo renders)

Draws TapCatForever's real window outside the game: the addon's own Lua runs in the test harness's
Lua 5.1 with the mocked WoW API (`tools/test_harness.py`), with `uimock.lua` on top of it, WoW widgets
that keep their layout. Every visible texture, text and line is then painted with PIL/numpy at twice
the size (`K = 2`), so the full window (920 x 620) comes out at 1872 x 1272 px with an 8 px margin,
the size of the 1.9.1 patch pictures' window screens.

What it draws:

- anchors, sizes, scales, strata, frame levels, draw layers, alpha, clipping, scroll frames, status
  bars, lines, masks, vertex colours, desaturation, ADD blending, rotation, tex coords and tiling;
- backdrops (the tooltip and dialog borders; the edge in the BORDER layer and the centre in BACKGROUND, as
  Blizzard's NineSliceUtil does, so a frame's own BACKGROUND texture covers the centre but not the edge), WoW's classic red panel buttons (UIPanelButtonTemplate,
  with their disabled, pushed and locked-highlight looks), close buttons, check buttons, input boxes;
- text with WoW's markup (`|c` colours, `|T` and `|A` inline pictures, `|n`), word wrap, `SetMaxLines`,
  `SetWordWrap(false)` cut with "...", justification, shadows and outlines. `GetStringWidth`,
  `GetStringHeight` and `GetNumLines` answer from the stand-in font, so the addon's own text fitting runs.

What it can't draw: 3D models (PlayerModel, ModelScene). The report lists any that are on screen, so
pick screens without them (the Mining veins show ore pictures; Skinning and Cloth spots show creatures).

Textures come from `Art/` for the addon's own, and the game's icons and UI textures are fetched once
into `cache/` (not in git): Gethe's wow-ui-textures (classic look) on GitHub, then wow.zamimg.com
for icons, then wago.tools' CASC mirror (any game file, BLP, decoded by Pillow). Atlases come from
wago.tools' UiTextureAtlas tables. Fonts are free stand-ins fetched from Google Fonts: Marcellus,
slightly emboldened, for Friz Quadrata (GameFont*), with Quattrocento Sans digits (Marcellus' own
figures are titling ones: 0 like O, 1 like I); PT Sans Narrow Bold for Arial Narrow (NumberFont*).

## Run

Needs Python 3 with `lupa`, `Pillow` and `numpy` (the harness's own needs) and network access the
first time (to fill `cache/`).

    cd promo/renderer
    python3 scenes.py                      # every shot, into ../renders
    python3 scenes.py <repo> <save> <out> prof guild   # some shots
    TCF_RENDER_CACHE=/some/dir python3 scenes.py         # keep the downloads elsewhere

The shots are the functions marked `@shot` in `scenes.py` (each one loads the save fresh):

| file | what |
| --- | --- |
| `1_professions.png` | Mining veins 1-6, helpers on every vein, Trade Gold in the header |
| `1_professions_compact.png` | the same in the compact window |
| `1_professions_fishing.png` | Fishing: auto fishing, Pip at level 5, Azshara |
| `2_guild.png`, `2_guild_compact.png` | the Thorium Brotherhood: rank, specialization, daily craft, work orders |
| `3_renown.png` | the Renown view with the Renown shop |
| `3_hall.png` | the Hall of Renown window on its own (1256 x 1004) |
| `4_monument.png`, `4_monument_compact.png` | the Tycoon's Monument at tier 15 (Gold statue) |

The window screens are 1872 x 1272, the compact ones 972 x 1328. Add one the
same way: open the window, set the page, `P.tick()`, `P.save(name, out)`; `root=` renders another
top-level frame (the Hall of Renown is its own window).

Each shot prints its problems: missing textures, 3D models on screen, text cut with "..." or wider
than its box. Look at every picture at full size anyway.

## The save

`saves/warrior_100d.lua` is what `sim.py` wrote: `tools/trade_sim.py`'s Renown player (the real addon
code and the game's own offline catch-up) playing a Warrior's Mining business for 100 days, 2 hours a
day, clicking by hand 30% of the time, fishing with Pip, pouring a quarter of its spare Trade Gold
into the Monument and selling whenever a sale doubles its Renown. Making it again takes a while
(about 7 minutes of one CPU, 20 or more on a busy machine):

    python3 sim.py ../.. saves/warrior_100d.lua --class WARRIOR --days 100 --casual --fish

`scenes.py` (ENRICH) then fills in what the trade simulation doesn't play: a level 57 cat with gear from
its chests, a few months of cosmetics with the Thane's set worn over the Gilded Tycoon Cat (its
10,000 Renown milestone) and the Merchant Baron title, Blacksmithing 262 as an Armorsmith, Artisan of
the Thorium Brotherhood with work orders on the board, a daily streak and TapCoins, two dungeon trinkets,
a few dozen rare finds (the simulation never spends them; a player turns most in), and in the Hall of
Renown a few cheap ranks of the other Legacy perks and the Crest's first two ranks (the simulation puts
every point into Prosperity). The Monument gets
the Trade Gold of a player who pours about a fifth of it rather than a twelfth, so it stands at tier 15
(Gold statue). The companion is put away (it is a 3D model).
The clock is the simulation's own (`_SIM_T0 + _SIM_CLOCK`), so no offline time passes at login.
